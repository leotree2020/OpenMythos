"""SANDBOX：不是证据

SB1 data (metrix/sandbox/sb1/OWNER_MESSAGE.md, part 二 item 1): the v1b non-TEST data, the batch split, and the
synthetic data of the smoke run.

- generate_nontest: the v1b non-TEST data files, built by the v1b functions in the order of metrix_e1v1b.data.generate
  and each checked against its v1b reference hash as soon as it exists (fz.check_generated / fz.check_content). The
  only difference from data.generate: the D2 TEST source parquet is never opened (data.check_inputs hashes it and
  reads its footer row count; here its path is not even formed) and the row counts of eval_sets.jsonl by split
  (damage_data.count_rows, a report-only value of data.generate) are not taken. No TEST file is generated or read.
- split_batches: the 240 learned facts in facts.jsonl order, alternately to batch 1 and batch 2 within each stratum
  (natural, random): the 1st, 3rd, 5th ... learned fact of a stratum go to batch 1, the 2nd, 4th ... to batch 2. Each
  batch's list is in facts.jsonl order; its sha256 is that of the canonical JSON of the list (frozen.canonical_bytes).
- synthetic_data: smoke only. Made-up facts (4 relations x 2 strata x 6 learned + 5 unread; the v1b distractor pool needs 4 others) with the v1b templates,
  candidates and DEV questions built by the v1b functions; made-up anchor documents, D1 windows and D2 items. Needs
  only the Qwen tokenizer files (no data file, no model weight).

The v1b package (metrix/e1-v1b/src/metrix_e1v1b) is imported, never modified.
"""
import collections
import json
import sys
from pathlib import Path

SB1_DIR = Path(__file__).resolve().parent
REPO_ROOT = SB1_DIR.parents[2]
V1B_SRC = REPO_ROOT / "metrix" / "e1-v1b" / "src"
if str(V1B_SRC) not in sys.path:
    sys.path.insert(0, str(V1B_SRC))

from metrix_e1v1b import damage_data as DD   # noqa: E402
from metrix_e1v1b import data as D           # noqa: E402
from metrix_e1v1b import frozen as FZ        # noqa: E402
from metrix_e1v1b import names as NM         # noqa: E402
from metrix_e1v1b.errors import ImplementationFail  # noqa: E402

SANDBOX_LABEL = "SANDBOX：不是证据"
STRATA = ("natural", "random")
BATCHES_FILE = SB1_DIR / "batches" / "sb1_batches.json"
SPLIT_RULE = ("learned facts in facts.jsonl order; within each stratum (natural, random) alternately to batch 1 and "
              "batch 2, the first learned fact of the stratum to batch 1; each list in facts.jsonl order; sha256 = "
              "sha256 of frozen.canonical_bytes(list of fact_id)")
NOT_OPENED_INPUT = "d2_test_source"          # the MMLU TEST parquet: dropped from data.input_paths, never opened


# ------------------------------------------------------------------------------------------- v1b non-TEST data

def nontest_input_paths(fz, p, dp, inputs_dir):
    """data.input_paths without the D2 TEST source, plus eval_sets.jsonl (in the repository)."""
    paths = {k: v for k, v in D.input_paths(p, dp, inputs_dir).items() if k != NOT_OPENED_INPUT}
    paths["eval_sets"] = fz.repo_root / dp.d1_source
    expect = sorted(k for k in FZ.INPUT_KEYS if k != NOT_OPENED_INPUT)
    if sorted(paths) != expect:
        raise ImplementationFail("SB1 input layout %s differs from the v1b inputs without %s: %s" % (
            sorted(paths), NOT_OPENED_INPUT, expect))
    return paths


def check_nontest_inputs(fz, p, dp, inputs_dir):
    """The file-byte sha256 of every non-TEST input against its v1b frozen value (fz.check_file). Returns
    ({key: path}, {key: sha256})."""
    paths = nontest_input_paths(fz, p, dp, inputs_dir)
    return paths, {key: fz.check_file(path, key) for key, path in paths.items()}


def load_tokenizer(fz, inputs_dir):
    """The Qwen tokenizer from its four files, each checked against its v1b frozen hash first."""
    p = D.params(fz)
    paths = {"qwen:%s" % n: Path(inputs_dir) / "qwen_tokenizer" / n for n in p.qwen_files}
    for key, path in paths.items():
        fz.check_file(path, key)
    return D.load_qwen_tokenizer(p, paths)


def _checked(fz, name, blob):
    rows = FZ.parse_jsonl(blob) if name.endswith(".jsonl") else json.loads(blob)
    canon = FZ.jsonl_bytes(rows) if name.endswith(".jsonl") else FZ.canonical_bytes(rows)
    fz.check_generated(name, FZ.sha256_hex(canon))
    return blob


def generate_nontest(fz, inputs_dir):
    """metrix_e1v1b.data.generate without the TEST source (module docstring). Returns ({file name: bytes}, info)."""
    p, dp = D.params(fz), DD.damage_params(fz)
    libraries, lock = FZ.check_library_versions(fz.data_manifest)
    paths, input_hashes = check_nontest_inputs(fz, p, dp, inputs_dir)
    tok = D.load_qwen_tokenizer(p, paths)
    letters = DD.check_letter_tokens(dp, tok)
    files = {}
    anchor = D.build_anchor(p, tok, paths["anchor_parquet"])
    anchor_texts = [r["text"] for r in anchor]
    fz.check_content("anchor_texts", FZ.sha256_hex(FZ.canonical_bytes(anchor_texts)))
    files["anchor_text.jsonl"] = _checked(fz, "anchor_text.jsonl", FZ.jsonl_bytes(anchor))
    pilot, _ = NM.NameGenerator(p.pilot_names, tok, anchor_texts).build()
    fz.check_content("pilot_facts", FZ.sha256_hex(FZ.canonical_bytes(pilot)))
    facts, _ = NM.NameGenerator(p.names, tok, anchor_texts).build(preseed=NM.strings_of(pilot))
    fz.check_content("facts", FZ.sha256_hex(FZ.canonical_bytes(facts)))
    files["facts.jsonl"] = _checked(fz, "facts.jsonl", FZ.jsonl_bytes(facts))
    tpl = D.templates_by(fz)
    train_F = D.build_train_F(tpl, facts)
    files["train_F.jsonl"] = _checked(fz, "train_F.jsonl", FZ.jsonl_bytes(train_F))
    train_S, _ = D.build_train_S(p, tpl, facts)
    files["train_S.jsonl"] = _checked(fz, "train_S.jsonl", FZ.jsonl_bytes(train_S))
    train_Y = D.build_train_Y(tpl, facts)
    files["train_Y.jsonl"] = _checked(fz, "train_Y.jsonl", FZ.jsonl_bytes(train_Y))
    D.y_ratio(p, tok, train_F, train_Y)
    dev_qa = D.build_dev_qa(p, tpl, facts)
    files["dev_qa.jsonl"] = _checked(fz, "dev_qa.jsonl", FZ.jsonl_bytes(dev_qa))
    cands = D.build_candidates(p, facts)
    files["candidates.json"] = _checked(fz, "candidates.json", FZ.canonical_bytes(cands))
    D.check_exposure(facts, cands, {"train_F": train_F, "train_S": train_S, "train_Y": train_Y})
    v1_strings = NM.strings_of(facts)
    general, d1_info = DD.build_d1_dev(dp, tok, D.load_parcae_tokenizer(paths), paths["eval_sets"], anchor, v1_strings)
    files["general_dev.jsonl"] = _checked(fz, "general_dev.jsonl", FZ.jsonl_bytes(general))
    d2_dev, d2_info = DD.build_d2_dev(dp, paths["d2_dev_source"], anchor, v1_strings)
    files["d2_dev.jsonl"] = _checked(fz, "d2_dev.jsonl", FZ.jsonl_bytes(d2_dev))
    files[FZ.PILOT_FACTS_FILE] = FZ.jsonl_bytes(pilot)
    files = {name: files[name] for name in D.OUTPUT_FILES}
    info = {"libraries": libraries, "lock_named_by_manifest": lock, "input_sha256": input_hashes,
            "input_not_opened": NOT_OPENED_INPUT, "d2_letter_ids": letters, "d1_dev": d1_info, "d2_dev": d2_info}
    return files, info


def prepare_data_dir(fz, inputs_dir, data_dir, log):
    """The v1b non-TEST data in `data_dir`: generated (generate_nontest) and written if the directory holds none,
    then every file checked against its reference hash from disk (fz.check_data_dir). Returns {key: sha256}."""
    d = Path(data_dir)
    present = [n for n in D.OUTPUT_FILES if (d / n).exists()]
    if len(present) != len(D.OUTPUT_FILES):
        if present:
            raise ImplementationFail("%s holds only some data files %s; use an empty --work" % (d, present))
        files, info = generate_nontest(fz, inputs_dir)
        D.write(files, d)
        for key, sha in info["input_sha256"].items():
            log("input %-24s sha256 %s = v1b frozen value" % (key, sha))
        log("input %s: not opened (SB1 reads no TEST)" % NOT_OPENED_INPUT)
    else:
        log("data: %s already holds the %d data files; checking them" % (d, len(present)))
    return fz.check_data_dir(d)


def load_rows(data_dir):
    """{file name: rows} of the v1b data files (candidates.json as its object)."""
    out = {}
    for name in D.DATA_FILES:
        raw = (Path(data_dir) / name).read_bytes()
        out[name] = json.loads(raw) if name.endswith(".json") else FZ.parse_jsonl(raw)
    return out


# ------------------------------------------------------------------------------------------------ batch split

def split_batches(facts, expect_per_batch=None):
    """Module docstring. Returns {"batch1": [fact_id], "batch2": [fact_id]}; with expect_per_batch, each batch must
    have that many facts (formal: 120)."""
    learned = [f for f in facts if f["exposure"] == "learned"]
    b1, b2 = set(), set()
    for st in STRATA:
        ids = [f["fact_id"] for f in learned if f["stratum"] == st]
        if len(ids) % 2:
            raise ImplementationFail("stratum %s has %d learned facts (odd); the two batches cannot be equal" % (
                st, len(ids)))
        b1.update(ids[0::2])
        b2.update(ids[1::2])
    if len(b1) + len(b2) != len(learned):
        raise ImplementationFail("learned facts with a stratum outside %s" % (STRATA,))
    out = {"batch1": [f["fact_id"] for f in learned if f["fact_id"] in b1],
           "batch2": [f["fact_id"] for f in learned if f["fact_id"] in b2]}
    if expect_per_batch is not None and any(len(v) != expect_per_batch for v in out.values()):
        raise ImplementationFail("batches of %d and %d facts, expected %d each" % (
            len(out["batch1"]), len(out["batch2"]), expect_per_batch))
    return out


def batch_record(facts, split):
    """The batch lists with their sha256 and their composition by stratum and by relation."""
    by_id = {f["fact_id"]: f for f in facts}
    rec = {"label": SANDBOX_LABEL, "rule": SPLIT_RULE,
           "facts_content_sha256": FZ.sha256_hex(FZ.canonical_bytes(facts))}
    for name, ids in split.items():
        rec[name] = {"n": len(ids), "sha256": FZ.sha256_hex(FZ.canonical_bytes(ids)),
                     "by_stratum": dict(sorted(collections.Counter(by_id[i]["stratum"] for i in ids).items())),
                     "by_relation": dict(sorted(collections.Counter(by_id[i]["relation"] for i in ids).items())),
                     "fact_ids": list(ids)}
    return rec


def check_against_committed(rec, path=BATCHES_FILE):
    """Formal run: the batch lists computed from the generated data must equal the committed ones."""
    committed = json.loads(Path(path).read_text(encoding="utf-8"))
    for key in ("facts_content_sha256",):
        if committed[key] != rec[key]:
            raise ImplementationFail("%s: %s differs from the committed %s" % (key, rec[key], path))
    for b in ("batch1", "batch2"):
        if committed[b]["fact_ids"] != rec[b]["fact_ids"] or committed[b]["sha256"] != rec[b]["sha256"]:
            raise ImplementationFail("%s differs from the committed list in %s" % (b, path))
    return committed


def batch_rows(rows, ids):
    """The rows of a fact-keyed file whose fact_id is in `ids`, in file order."""
    keep = set(ids)
    return [r for r in rows if r["fact_id"] in keep]


# --------------------------------------------------------------------------------------------- smoke synthetic

SMOKE_LEARNED_PER_CELL = 6
SMOKE_UNREAD_PER_CELL = 5
SMOKE_WINDOWS_PER_DOMAIN = 2
SMOKE_D2_ITEMS = 8


def synthetic_data(fz, tok, n_anchor_docs):
    """Smoke only (module docstring): {file name: rows} in the layout of the v1b data files; n_anchor_docs made-up
    anchor documents (the contract's anchor_n_docs, so the anchor schedule of arm A indexes them as in v1b)."""
    p, dp = D.params(fz), DD.damage_params(fz)
    relations = fz.data_manifest["facts"]["relations"]
    facts = []
    for rel in relations:
        for st, short in zip(STRATA, ("nat", "rnd")):
            for exp, code, n in (("learned", "L", SMOKE_LEARNED_PER_CELL), ("unread", "U", SMOKE_UNREAD_PER_CELL)):
                for i in range(1, n + 1):
                    tag = "%s%s%s%d" % (rel[:3].title(), short.title(), code, i)
                    facts.append({"fact_id": "SB1SMOKE-%s-%s-%s-%02d" % (code, rel, short, i), "exposure": exp,
                                  "relation": rel, "stratum": st, "entity": "Smokeland%s" % tag,
                                  "answer": "Smokeval%s" % tag})
    facts.sort(key=lambda f: (relations.index(f["relation"]), STRATA.index(f["stratum"]), f["exposure"] != "learned"))
    tpl = D.templates_by(fz)
    anchors = [{"doc": i, "source_row": i, "ids": tok.encode("Smoke anchor document %d about rivers and towns." % i,
                                                              add_special_tokens=False)}
               for i in range(n_anchor_docs)]
    for r in anchors:
        r["text"] = tok.decode(r["ids"])
    windows = []
    for d in dp.d1_domains:
        for i in range(SMOKE_WINDOWS_PER_DOMAIN):
            ids = tok.encode("Synthetic %s window %d: the quick brown fox jumps over the lazy dog." % (d, i),
                             add_special_tokens=False)
            windows.append({"domain": d, "doc_id": "smoke-%s-%d" % (d, i), "ids": ids, "text": tok.decode(ids)})
    items = []
    for i in range(SMOKE_D2_ITEMS):
        prompt = DD.d2_prompt(dp, "Synthetic question %d: which option is listed first?" % i,
                              ["alpha %d" % i, "beta %d" % i, "gamma %d" % i, "delta %d" % i])
        items.append({"item": i, "source_row": i, "subject": "smoke", "prompt": prompt,
                      "answer": dp.d2_letters[i % len(dp.d2_letters)]})
    return {"facts.jsonl": facts, "train_F.jsonl": D.build_train_F(tpl, facts),
            "dev_qa.jsonl": D.build_dev_qa(p, tpl, facts), "candidates.json": D.build_candidates(p, facts),
            "anchor_text.jsonl": anchors, "general_dev.jsonl": windows, "d2_dev.jsonl": items}


# ------------------------------------------------------------------------------------------------------ command

def main(argv=None):
    """python metrix/sandbox/sb1/sb1_data.py --inputs DIR --data DIR: the v1b non-TEST data in DIR (generated and
    checked, prepare_data_dir), the batch split, written to batches/sb1_batches.json (the list the A100 run compares
    with). CPU only; no model."""
    import argparse
    ap = argparse.ArgumentParser(prog="sb1_data.py")
    ap.add_argument("--inputs", required=True)
    ap.add_argument("--data", required=True)
    a = ap.parse_args(argv)
    print(SANDBOX_LABEL)
    fz = FZ.load()
    for key, sha in prepare_data_dir(fz, a.inputs, a.data, print).items():
        print("data %-24s %s = v1b reference" % (key, sha))
    facts = load_rows(a.data)["facts.jsonl"]
    rec = batch_record(facts, split_batches(facts, expect_per_batch=120))
    BATCHES_FILE.parent.mkdir(parents=True, exist_ok=True)
    BATCHES_FILE.write_text(json.dumps(rec, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for b in ("batch1", "batch2"):
        print("%s: %d facts, sha256 %s, by stratum %s, by relation %s" % (
            b, rec[b]["n"], rec[b]["sha256"], json.dumps(rec[b]["by_stratum"]), json.dumps(rec[b]["by_relation"])))
    print("written %s (sha256 %s)" % (BATCHES_FILE.relative_to(REPO_ROOT), FZ.file_sha256(BATCHES_FILE)))


if __name__ == "__main__":
    main()
