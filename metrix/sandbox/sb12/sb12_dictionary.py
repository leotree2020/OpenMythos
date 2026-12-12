"""SANDBOX：不是证据

The GROW2 dictionary of the real TRAIN files and A3's records that need no model (metrix/sandbox/sb12/OWNER_MESSAGE.md
A2, A3, G), on the CPU with the tokenizer only: no model weights are loaded, nothing is trained, no TEST file is
generated or read (sb4_data's TEST guard is installed by grow2_run).

  python metrix/sandbox/sb12/sb12_dictionary.py --inputs DIR --work DIR [--json FILE]

--inputs: SB3's non-TEST inputs, SB4's inputs and qwen_model/config.json + tokenizer (as the runs'); --work: a
directory outside the repository (E2B's non-TEST data files are generated into <work>/data and checked against E2B's
frozen hashes: sb3_data.prepare_data_dir, as the A100 runs do).
It runs the runs' own code: grow_run's data steps, grow2_run.add_dictionary (which stops with REFUSED and the count if
a fact keeps no dictionary key: part G) and grow2.trigger_rates on the texts the runs use (the D1 DEV evaluation
windows, the 200 GSM8K and the 150 IFEval prompts). Prints the record; --json writes it (first key: the label).
Exit 0 with "RESULT: DONE"; the refusal exits non-zero.
"""
import argparse
import json
import sys
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import grow2_run as GR2                                 # noqa: E402  (installs the TEST guard first)
import grow2 as G2                                      # noqa: E402
import sb12_analysis as AN                              # noqa: E402
import sb12_estimate as EST                             # noqa: E402

GR = GR2.GR
SD, SD3, FE, CE, D, T, R4, E, M, EV = GR.SD, GR.SD3, GR.FE, GR.CE, GR.D, GR.T, GR.R4, GR.E, GR.M, GR.EV


def state(inputs, work):
    """The data part of grow_run.setup for the A100 run (the real files), without a device."""
    fz = FE.load(GR.REPO)
    contract = CE.load(fz)
    tr, ev = contract.v1b.training, contract.v1b.evaluation
    tok = SD3.load_tokenizer(fz, inputs)
    prep = SD3.prepare_data_dir(fz, inputs, work / "data", R4.log)
    rows = SD3.load_rows(work / "data")
    batches = D.batches(fz, rows["facts.jsonl"])
    b_rows = {k: D.batch_rows(rows["train_F.jsonl"], v) for k, v in batches.items()}
    seqs = T.encode_batches(tok, b_rows, tr.endoftext_id)
    if any(len(v) != contract.streams.rows for v in seqs.values()):
        raise SystemExit("REFUSED: %r training sentences per batch" % ({k: len(v) for k, v in seqs.items()},))
    g_rows = SD.gsm8k_sample(SD.read_gsm8k(inputs), SD.GSM8K_N)
    i_rows = SD.ifeval_sample(SD.read_ifeval(inputs), SD.IFEVAL_N)
    gen = {"gsm8k": {"contexts": [EV.gsm8k_context(tok, r) for r in g_rows]},
           "ifeval": {"contexts": [EV.ifeval_context(tok, r) for r in i_rows]}}
    return dict(smoke=False, fz=fz, contract=contract, inputs=inputs, tok=tok, rows=rows, batches=batches, seqs=seqs,
                gen=gen, ev=ev, mode=M.FORMAL_MODE, prep=prep)


def main(argv=None):
    print(SD.SANDBOX_LABEL, flush=True)
    ap = argparse.ArgumentParser(prog="sb12_dictionary.py")
    ap.add_argument("--inputs", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--json", help="write the record here")
    a = ap.parse_args(argv)
    if not R4.outside_repo(a.work):
        raise SystemExit("REFUSED: --work %s is inside the repository" % a.work)
    work = Path(a.work).resolve()
    work.mkdir(parents=True, exist_ok=True)
    st = state(Path(a.inputs).resolve(), work)
    rec = GR2.add_dictionary(st)                        # REFUSED here if a fact keeps no key (part G)
    ctx = SimpleNamespace(rows=st["rows"], mode=st["mode"], ev=st["ev"], gen=st["gen"])
    trigger = GR2.trigger_record(ctx, st)
    tx = GR2.texts(ctx)
    out = {"label": SD.SANDBOX_LABEL, "what": "the GROW2 dictionary of the real TRAIN files (CPU, tokenizer only)",
           "data": {"batches_sha256": st["prep"]["batches"], "step1_record": st["prep"]["step1"]["record"]},
           "model_layers": st["n_layers"], "dictionary": rec, "trigger": trigger,
           "texts": {k: {"sequences": len(v), "tokens": sum(len(s) for s in v)} for k, v in tx.items()},
           "table_bytes": {"stage%d" % n: {"per_layer": G2.table_bytes(1, EST.HIDDEN, len(st["dict"][n])),
                                           "all_layers": G2.table_bytes(st["n_layers"], EST.HIDDEN,
                                                                        len(st["dict"][n]))} for n in (1, 2)},
           "test_guard_refused": list(SD._GUARD["refused"])}
    print()
    print("\n".join(AN.dictionary_lines(rec, trigger)))
    print()
    for k in ("stage1", "stage2"):
        s = rec[k]
        print("%s: keys %d (bigrams %d, trigrams %d); candidates %d; excluded (a) %d, (b) %d, both %d, either %d; "
              "facts without a key: %d; dictionary sha256 %s" % (
                  k, s["keys"]["all"], s["keys"]["bigrams"], s["keys"]["trigrams"], s["candidates"]["all"],
                  s["excluded_a_anchor"], s["excluded_b_common"], s["excluded_by_both"], s["excluded"],
                  len(s["zero_key_facts"]), s["dictionary_sha256"]))
        for b, v in s["by_batch"].items():
            print("  %s: keys per fact %s; without the n-grams ending at the final <|endoftext|> %s" % (
                b, AN._dist(v["keys_per_fact"]), AN._dist(v["trainable_keys_per_fact"])))
        for name, t in trigger[k].items():
            print("  trigger %s: %d of %d positions = %.6f (bigram hits %d, trigram hits %d; %d sequences)" % (
                name, t["hits"], t["positions"], t["rate"], t["bigram_hits"], t["trigram_hits"], t["sequences"]))
    print("tables (float32, hidden %d): stage 1 %d bytes per layer, stage 2 %d bytes per layer; %d layers: %d / %d "
          "bytes" % (EST.HIDDEN, out["table_bytes"]["stage1"]["per_layer"], out["table_bytes"]["stage2"]["per_layer"],
                     st["n_layers"], out["table_bytes"]["stage1"]["all_layers"],
                     out["table_bytes"]["stage2"]["all_layers"]))
    keys = {n: len(st["dict"][n]) for n in (1, 2)}
    print("sb12_estimate.DICT_KEYS %s: %s" % (EST.DICT_KEYS, "equal" if keys == EST.DICT_KEYS else
                                              "DIFFERENT from %s" % keys))
    print("TEST guard refused: %s" % (out["test_guard_refused"] or "nothing"))
    if a.json:
        AN.write_atomic(Path(a.json), json.dumps(AN.AN6._plain(out), ensure_ascii=False, indent=1) + "\n")
        print("written %s" % a.json)
    ok = keys == EST.DICT_KEYS
    print("RESULT: %s" % ("DONE" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
