"""METRIX E2 trial memory patch, part A item 2 (Owner message metrix/e2/tasks/E2_TRIAL_MEMORY_PATCH_OWNER_MESSAGE.md):
the per-batch batch_token_load (batch size x longest sequence) of every evaluation part of the GPU trial, for E2 and
for v1b, on the CPU from the non-TEST data each one's own code generates (every generated file checked against its
frozen reference hash by the generator, ST12). No model, no weights, no GPU, no TEST: the MMLU test parquet is neither
downloaded nor opened (E2-I13; for v1b the generator's check of that one input is replaced by a no-op here, the
other inputs are checked as in v1b).

  python diag_batch_load.py <repository root> <inputs directory> [e2 | v1b | both] [<json output>]

(e2 and v1b are run in separate processes for the record: each imports its own project's package.)

Sequences: the id lists the evaluation batches, in its order, built with each project's own functions
(evaluate.part_sequences for qa / d1 / d2, evaluate._cb_unit for cb, the learned DEV-QA questions for the check,
rag.rag_questions + evaluate._qa_unit for RAG); batches: evaluate._chunks with evaluate.part_batch_sizes(64).
bytes = load x vocabulary x 4 (one float32 logits tensor of the batch: (batch, longest, vocabulary)).
"""
import json
import sys
from pathlib import Path

REPO, INPUTS = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
VOCAB = 151936
SKIP = ("d2_test_source",)


def shape(loads):
    """The shape of a sequence of loads: monotone non-decreasing or not; the number of new maxima (a batch larger
    than every earlier batch of the part) and their positions; the number of strict increases from one batch to the
    next."""
    highs, top = [], -1
    for i, x in enumerate(loads):
        if x > top:
            highs.append(i)
            top = x
    ups = sum(1 for a, b in zip(loads, loads[1:]) if b > a)
    return {"batches": len(loads), "max": max(loads), "argmax": loads.index(max(loads)), "min": min(loads),
            "first": loads[0], "last": loads[-1],
            "monotone_non_decreasing": all(b >= a for a, b in zip(loads, loads[1:])),
            "strict_increases": ups, "new_maxima": len(highs), "new_maxima_at": highs,
            "max_logits_bytes": max(loads) * VOCAB * 4,
            "sum_of_new_maxima_logits_bytes": sum(loads[i] for i in highs) * VOCAB * 4}


def chunk_stats(E, seqs, bs):
    chunks = list(E._chunks(list(seqs), bs))
    loads = [len(c) * max(len(s) for s in c) for c in chunks]
    longest = [max(len(s) for s in c) for c in chunks]
    if max(loads) != E.batch_token_load(seqs, bs):
        raise SystemExit("batch_token_load disagrees with the per-batch loads")
    return {"batch_size": bs, "sequences": len(seqs), "longest_per_batch": longest, "loads": loads,
            "shape": shape(loads)}


def e2_parts():
    sys.path.insert(0, str(REPO / "metrix" / "e2" / "src"))
    from metrix_e2 import contract_e2 as CE, damage_data as DD, data as D, evaluate as E, frozen_e2 as FE
    from metrix_e2 import rag as RG
    from metrix_e2 import frozen as FZ
    fz = FE.load()
    c = CE.load(fz)
    files, _ = D.generate(fz, INPUTS, SKIP)
    rows = {n: (json.loads(b) if n.endswith(".json") else FZ.parse_jsonl(b)) for n, b in files.items()}
    p, dp = D.params(fz), DD.damage_params(fz.v1b)
    tok = D.load_qwen_tokenizer(p, D.check_inputs(fz.v1b, p, dp, INPUTS, SKIP)[0])
    ev = c.v1b.evaluation
    bs = E.part_batch_sizes(E.BATCH_SIZE)
    facts, cands = rows["facts.jsonl"], rows["candidates.json"]
    answer = {f["fact_id"]: f["answer"] for f in facts}
    out = {}
    for part in ("qa", "d1", "d2"):
        out["full DEV evaluation / " + part] = chunk_stats(E, E.part_sequences(tok, rows, "dev", part, ev), bs[part])
    tt = E.train_templates(fz.v1b.templates)
    cb = [ids for f in facts if f["exposure"] == "learned"
          for ids, _ in E._cb_unit(tok, f, tt[f["relation"]], cands[f["fact_id"]], f["answer"])["inputs"]]
    out["N only (step 2 t_ev, step 3) / cb"] = chunk_stats(E, cb, bs["cb"])
    learned = {f["fact_id"] for f in facts if f["exposure"] == "learned"}
    chk = [ids for q in rows["dev_qa.jsonl"] if q["fact_id"] in learned
           for ids, _ in E._qa_unit(tok, q, cands[q["fact_id"]], answer[q["fact_id"]], ev)["inputs"]]
    out["check / qa (learned)"] = chunk_stats(E, chk, bs["qa"])
    qs, _ = RG.rag_questions(RG.Library(rows["train_F.jsonl"], c.rag), rows["dev_qa.jsonl"])
    rag = [ids for q in qs for ids, _ in E._qa_unit(tok, q, cands[q["fact_id"]], answer[q["fact_id"]], ev)["inputs"]]
    out["RAG DEV evaluation / qa"] = chunk_stats(E, rag, bs["qa"])
    meta = {"dev_qa_rows": len(rows["dev_qa.jsonl"]), "facts": len(facts),
            "exposure_counts": {k: sum(1 for f in facts if f["exposure"] == k) for k in sorted({f["exposure"] for f in facts})},
            "dev_qa_order": [[q["fact_id"], q["template_id"]] for q in rows["dev_qa.jsonl"][:3]] + ["..."]}
    return out, meta


def v1b_parts():
    sys.path.insert(0, str(REPO / "metrix" / "e1-v1b" / "src"))
    from metrix_e1v1b import contract as CT, damage_data as DD, data as D, evaluate as E, frozen as FZ
    real = D.check_inputs

    def check_inputs_without_d2_test(fz, p, dp, inputs_dir):
        """v1b check_inputs with the MMLU test parquet neither hashed nor opened (E2-I13); every other input hashed."""
        paths = D.input_paths(p, dp, inputs_dir)
        paths["eval_sets"] = fz.repo_root / dp.d1_source
        return paths, {k: (None if k in SKIP else fz.check_file(v, k)) for k, v in paths.items()}
    D.check_inputs = check_inputs_without_d2_test
    try:
        fz = FZ.load()
        files, _ = D.generate(fz, INPUTS)
    finally:
        D.check_inputs = real
    rows = {n: (json.loads(b) if n.endswith(".json") else FZ.parse_jsonl(b)) for n, b in files.items()}
    c = CT.load(fz)
    p = D.params(fz)
    tok = D.load_qwen_tokenizer(p, check_inputs_without_d2_test(fz, p, DD.damage_params(fz), INPUTS)[0])
    ev = c.evaluation
    bs = E.part_batch_sizes(E.BATCH_SIZE)
    facts, cands = rows["facts.jsonl"], rows["candidates.json"]
    answer = {f["fact_id"]: f["answer"] for f in facts}
    out = {}
    for part in ("qa", "d1", "d2"):
        out["full DEV evaluation / " + part] = chunk_stats(E, E.part_sequences(tok, rows, "dev", part, ev), bs[part])
    tt = E.train_templates(fz.templates)
    cb = [ids for f in facts if f["exposure"] == "learned"
          for ids, _ in E._cb_unit(tok, f, tt[f["relation"]], cands[f["fact_id"]], f["answer"])["inputs"]]
    out["full DEV evaluation / cb"] = chunk_stats(E, cb, bs["cb"])
    learned = {f["fact_id"] for f in facts if f["exposure"] == "learned"}
    chk = [ids for q in rows["dev_qa.jsonl"] if q["fact_id"] in learned
           for ids, _ in E._qa_unit(tok, q, cands[q["fact_id"]], answer[q["fact_id"]], ev)["inputs"]]
    out["check / qa (learned)"] = chunk_stats(E, chk, bs["qa"])
    meta = {"dev_qa_rows": len(rows["dev_qa.jsonl"]), "facts": len(facts),
            "exposure_counts": {k: sum(1 for f in facts if f["exposure"] == k) for k in sorted({f["exposure"] for f in facts})},
            "dev_qa_order": [[q["fact_id"], q["template_id"]] for q in rows["dev_qa.jsonl"][:3]] + ["..."]}
    return out, meta


def main():
    which = sys.argv[3] if len(sys.argv) > 3 else "both"
    res = {}
    if which in ("both", "e2"):
        res["E2"] = e2_parts()
    if which in ("both", "v1b"):
        res["v1b"] = v1b_parts()
    for proj, (parts, meta) in res.items():
        print("=== %s  (DEV-QA rows %d, facts %d, exposure %s)" % (proj, meta["dev_qa_rows"], meta["facts"],
                                                                 json.dumps(meta["exposure_counts"])))
        for name, s in parts.items():
            sh = s["shape"]
            print("--- %s %s: batch size %d, %d sequences, %d batches; max load %d (batch %d; logits %.2f GB); "
                  "monotone non-decreasing %s; strict increases %d; new maxima %d at %s; first %d, last %d, min %d"
                  % (proj, name, s["batch_size"], s["sequences"], sh["batches"], sh["max"], sh["argmax"],
                     sh["max_logits_bytes"] / 1e9, sh["monotone_non_decreasing"], sh["strict_increases"],
                     sh["new_maxima"], sh["new_maxima_at"], sh["first"], sh["last"], sh["min"]))
            print("    loads   %s" % s["loads"])
            print("    longest %s" % s["longest_per_batch"])
    if len(sys.argv) > 4:
        with open(sys.argv[4], "w") as f:
            json.dump({k: v[0] for k, v in res.items()}, f, indent=1, sort_keys=True)


if __name__ == "__main__":
    main()
