"""SANDBOX：不是证据

SB2 data (metrix/sandbox/sb2/OWNER_MESSAGE.md, part B item 1): the E2 non-TEST files (TRAIN and DEV; two batches of
120 learned facts), generated with the E2 rules and checked against the hashes of E2 step 1; the smoke run's synthetic
data.

- fetch_nontest: downloads only the non-TEST inputs of E2 (the four Qwen tokenizer files, the parcae tokenizer, the
  anchor parquet, the MMLU validation parquet of D2 DEV), each checked against its frozen file sha256. It is
  metrix_e2.data.fetch_inputs without the MMLU test parquet: SB2 never downloads, hashes or opens that file.
- generate_nontest: the 7 non-TEST files and the 3 auxiliary files, built by the metrix_e2 functions in the order of
  metrix_e2.data.generate, each checked against its reference hash as soon as it exists. The only differences from
  data.generate: the D2 TEST source is not in the input layout (data.check_inputs hashes it and reads its footer row
  count; here its path is not even formed) and the report-only row counts of eval_sets.jsonl by split
  (damage_data.count_rows) are not taken. D1 DEV is built by damage_data.build_d1_dev as in E2 (it decodes only the
  rows whose row prefix says split 'dev'). No TEST file is generated, read or written.
- prepare_data_dir: the files written to <work>/data, read back and checked against (a) the reference hashes of the
  frozen E2 DATA_MANIFEST.json (frozen_e2.E2Frozen.check_data_dir, data.check_aux) and (b) the hashes that E2 step 1
  recorded (metrix/e2/results/step1_record.json content_hashes and batches); any difference stops the run.
- synthetic_data: smoke only (CPU): made-up facts with the v1b templates (E2 keeps them), candidates and DEV questions
  built by the metrix_e2 functions, made-up anchor documents. Needs only the Qwen tokenizer files.

The E2 package (metrix/e2/src/metrix_e2) is imported and only called; nothing under metrix/e2/ is written (importing
this module first turns off Python's bytecode cache, so no __pycache__ file is written there either).
"""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True               # no bytecode cache is written into metrix/e2/src (read-only for SB2)
SB2_DIR = Path(__file__).resolve().parent
REPO_ROOT = SB2_DIR.parents[2]
E2_SRC = REPO_ROOT / "metrix" / "e2" / "src"
if str(E2_SRC) not in sys.path:
    sys.path.insert(0, str(E2_SRC))

from metrix_e2 import damage_data as DD      # noqa: E402
from metrix_e2 import damage_e2 as DE        # noqa: E402
from metrix_e2 import data as D              # noqa: E402
from metrix_e2 import frozen as FZ           # noqa: E402
from metrix_e2 import frozen_e2 as FE        # noqa: E402
from metrix_e2 import names as NM            # noqa: E402
from metrix_e2.errors import ImplementationFail  # noqa: E402

SANDBOX_LABEL = "SANDBOX：不是证据"
STEP1_RECORD = REPO_ROOT / "metrix" / "e2" / "results" / "step1_record.json"
NOT_USED_INPUT = "d2_test_source"            # the MMLU test parquet: not downloaded, not hashed, never opened
DATA_FILES = FE.GENERATED_FILES              # the 7 non-TEST files of E2 protocol 2.4
SB2_FILES = ("facts.jsonl", "train_F.jsonl", "dev_qa.jsonl", "candidates.json", "anchor_text.jsonl")  # what SB2 reads


# ------------------------------------------------------------------------------------------------ inputs

def nontest_input_paths(fz, inputs_dir):
    """metrix_e2.data.input_paths without the D2 TEST source, plus eval_sets.jsonl (in the repository)."""
    p, dp = D.params(fz), DD.damage_params(fz.v1b)
    paths = {k: v for k, v in D.input_paths(p, dp, inputs_dir).items() if k != NOT_USED_INPUT}
    paths["eval_sets"] = fz.repo_root / dp.d1_source
    expect = sorted(k for k in FZ.INPUT_KEYS if k != NOT_USED_INPUT)
    if sorted(paths) != expect:
        raise ImplementationFail("SB2 input layout %s differs from the E2 inputs without %s: %s" % (
            sorted(paths), NOT_USED_INPUT, expect))
    return paths


def check_nontest_inputs(fz, inputs_dir):
    """File-byte sha256 of every non-TEST input against its frozen value (the inputs are v1b's, E2 protocol 0).
    Returns ({key: path}, {key: sha256})."""
    paths = nontest_input_paths(fz, inputs_dir)
    return paths, {key: fz.check_file(path, key) for key, path in paths.items()}


def fetch_nontest(fz, inputs_dir):
    """Download the non-TEST inputs (module docstring) into inputs_dir and check them. Returns {key: sha256}."""
    from huggingface_hub import hf_hub_download
    p, dp = D.params(fz), DD.damage_params(fz.v1b)
    d = Path(inputs_dir)
    for name in p.qwen_files:
        hf_hub_download(p.qwen[0], name, revision=p.qwen[1], local_dir=d / "qwen_tokenizer")
    hf_hub_download(dp.parcae[0], "tokenizer.json", revision=dp.parcae[1], local_dir=d / "parcae_tokenizer")
    hf_hub_download(p.anchor_source[0], p.anchor_source[2], revision=p.anchor_source[1], repo_type="dataset",
                    local_dir=d / "anchor_source")
    hf_hub_download(dp.d2_repo, dp.d2_dev_file, revision=dp.d2_revision, repo_type="dataset",
                    local_dir=d / "d2_source")
    return check_nontest_inputs(fz, inputs_dir)[1]


def load_tokenizer(fz, inputs_dir):
    """The Qwen tokenizer from its four files, each checked against its frozen hash first."""
    p = D.params(fz)
    paths = {"qwen:%s" % n: Path(inputs_dir) / "qwen_tokenizer" / n for n in p.qwen_files}
    for key, path in paths.items():
        fz.check_file(path, key)
    return D.load_qwen_tokenizer(p, paths)


# ------------------------------------------------------------------------------------------------ generation

def generate_nontest(fz, inputs_dir):
    """metrix_e2.data.generate without the TEST source and without count_rows (module docstring). Returns
    ({file name: bytes}, info)."""
    v1b = fz.v1b
    p, dp = D.params(fz), DD.damage_params(v1b)
    libraries, lock = FZ.check_library_versions(v1b.data_manifest)
    paths, input_hashes = check_nontest_inputs(fz, inputs_dir)
    tok = D.load_qwen_tokenizer(p, paths)
    letters = DD.check_letter_tokens(dp, tok)
    dm = fz.data_manifest
    files = {}
    anchor = D.build_anchor(p, tok, paths["anchor_parquet"])
    anchor_texts = [r["text"] for r in anchor]
    D._content(dm["anchor_text"]["decoded_texts_canonical_sha256"], anchor_texts, "anchor texts")
    v1b.check_content("anchor_texts", FZ.sha256_hex(FZ.canonical_bytes(anchor_texts)))
    files["anchor_text.jsonl"] = D._checked(fz, "anchor_text.jsonl", anchor)
    pre = dm["name_generation"]["preseed"]
    pilot, _ = NM.NameGenerator(p.pilot_names, tok, anchor_texts).build()
    D._content(pre["pilot_facts_canonical_sha256"], pilot, "Pilot facts (pre-seed)")
    v1, _ = NM.NameGenerator(p.v1_names, tok, anchor_texts).build(preseed=NM.strings_of(pilot))
    D._content(pre["v1_facts_canonical_sha256"], v1, "V1 facts (pre-seed)")
    preseed = NM.strings_of(pilot) + NM.strings_of(v1)
    facts, _ = NM.NameGenerator(p.names, tok, anchor_texts).build(preseed=preseed)
    D._content(dm["facts_canonical_sha256"], facts, "E2 facts")
    files["facts.jsonl"] = D._checked(fz, "facts.jsonl", facts)
    split = D.batches(fz, facts)
    tpl = D.templates_by(v1b)
    train_F = D.build_train_F(tpl, facts)
    files["train_F.jsonl"] = D._checked(fz, "train_F.jsonl", train_F)
    dev_qa = D.build_dev_qa(p, tpl, facts)
    files["dev_qa.jsonl"] = D._checked(fz, "dev_qa.jsonl", dev_qa)
    cands = D.build_candidates(p, facts)
    files["candidates.json"] = D._checked(fz, "candidates.json", cands)
    D.check_exposure(facts, cands, {"train_F": train_F})
    v1_strings = NM.strings_of(v1)
    ptok = D.load_parcae_tokenizer(paths)
    general, d1_info = DD.build_d1_dev(dp, tok, ptok, paths["eval_sets"], anchor, v1_strings)
    files["general_dev.jsonl"] = D._checked(fz, "general_dev.jsonl", general)
    v1_d2, _ = DD.build_d2_dev(dp, paths["d2_dev_source"], anchor, v1_strings)
    v1b.check_generated("d2_dev.jsonl", FZ.sha256_hex(FZ.jsonl_bytes(v1_d2)))
    d2_dev, d2_info = DE.build_d2_dev(fz, dp, paths["d2_dev_source"], anchor, NM.strings_of(facts), v1_d2)
    files["d2_dev.jsonl"] = D._checked(fz, "d2_dev.jsonl", d2_dev)
    files[D.PILOT_FACTS_FILE] = FZ.jsonl_bytes(pilot)
    files[D.V1_FACTS_FILE] = FZ.jsonl_bytes(v1)
    files[D.V1_D2_DEV_FILE] = FZ.jsonl_bytes(v1_d2)
    files = {name: files[name] for name in D.OUTPUT_FILES}
    info = {"libraries": libraries, "lock_named_by_manifest": lock, "input_sha256": input_hashes,
            "input_not_used": NOT_USED_INPUT, "d2_letter_ids": letters, "d1_dev": d1_info, "d2_dev": d2_info,
            "batches": {k: {"facts": len(v), "sha256": FZ.sha256_hex(FZ.canonical_bytes(v))} for k, v in split.items()}}
    return files, info


def step1_hashes(path=STEP1_RECORD):
    """The hashes E2 step 1 recorded: {"file:<name>": sha256} of the 7 non-TEST files and {batch: sha256}."""
    rec = json.loads(Path(path).read_text(encoding="utf-8"))
    files = {k: v for k, v in rec["content_hashes"].items() if k.startswith("file:")}
    if sorted(files) != sorted("file:%s" % n for n in DATA_FILES):
        raise ImplementationFail("%s content_hashes lists %s" % (path, sorted(files)))
    return files, {b: rec["batches"][b]["sha256"] for b in ("batch1", "batch2")}


def check_against_step1(file_hashes, batch_hashes, path=STEP1_RECORD):
    """The hashes of this run against E2 step 1 (any difference: ImplementationFail). Returns the comparison."""
    want_files, want_batches = step1_hashes(path)
    got = {k: file_hashes.get(k) for k in want_files}
    bad = [k for k in want_files if got[k] != want_files[k]]
    bad += [b for b in want_batches if batch_hashes.get(b) != want_batches[b]]
    if bad:
        raise ImplementationFail("SB2 data differ from E2 step 1 (%s) in %s" % (Path(path).name, bad))
    return {"record": str(Path(path).relative_to(REPO_ROOT)), "files": want_files, "batches": want_batches,
            "equal": True}


def prepare_data_dir(fz, inputs_dir, data_dir, log):
    """The E2 non-TEST data in data_dir (generated and written if the directory holds none; otherwise read), then
    checked from disk (module docstring). Returns {"reference": {...}, "step1": {...}, "batches": {...}}."""
    d = Path(data_dir)
    present = [n for n in D.OUTPUT_FILES if (d / n).exists()]
    if len(present) != len(D.OUTPUT_FILES):
        if present:
            raise ImplementationFail("%s holds only some data files %s; use an empty --work" % (d, present))
        files, info = generate_nontest(fz, inputs_dir)
        D.write(files, d)
        for key, sha in info["input_sha256"].items():
            log("input %-24s sha256 %s = frozen value" % (key, sha))
        log("input %s: not used (SB2 downloads, hashes and opens no TEST file)" % NOT_USED_INPUT)
    else:
        log("data: %s already holds the %d files; checking them" % (d, len(present)))
    ref = fz.check_data_dir(d)
    ref.update(D.check_aux(fz, d))
    facts = FZ.read_jsonl(d / "facts.jsonl")
    split = D.batches(fz, facts)
    bh = {b: FZ.sha256_hex(FZ.canonical_bytes(v)) for b, v in split.items()}
    s1 = check_against_step1({k: v for k, v in ref.items() if k.startswith("file:")}, bh)
    return {"reference": ref, "step1": s1, "batches": bh}


def load_rows(data_dir, names=SB2_FILES):
    """{file name: rows} of the data files SB2 reads (candidates.json as its object)."""
    out = {}
    for name in names:
        raw = (Path(data_dir) / name).read_bytes()
        out[name] = json.loads(raw) if name.endswith(".json") else FZ.parse_jsonl(raw)
    return out


def batch_questions(dev_qa, batches):
    """{"batch1": [DEV-QA rows of batch 1's facts], "batch2": [...]} in dev_qa.jsonl order; "learned": both."""
    sets = {b: set(ids) for b, ids in batches.items()}
    out = {b: [q for q in dev_qa if q["fact_id"] in ids] for b, ids in sets.items()}
    keep = set(batches["batch1"]) | set(batches["batch2"])
    out["learned"] = [q for q in dev_qa if q["fact_id"] in keep]
    return out


# --------------------------------------------------------------------------------------------- smoke synthetic

SMOKE_LEARNED_PER_CELL = 5         # the distractor pool of a fact needs 4 others of its cell (E2 pool_min, data.build_candidates)
SMOKE_UNREAD_PER_CELL = 5
SMOKE_STRATA = ("natural", "random")


def synthetic_data(fz, tok, n_anchor_docs):
    """Smoke only: {file name: rows} in the layout of the SB2 files; made-up facts (relations of the frozen manifest x
    2 strata x 5 learned + 5 unread), the v1b templates, n_anchor_docs made-up anchor documents (the anchor schedule of
    arm A indexes 512 documents). Returns (rows, batches)."""
    p = D.params(fz)
    relations = fz.data_manifest["facts"]["relations"]
    facts = []
    for rel in relations:
        for st, short in zip(SMOKE_STRATA, ("nat", "rnd")):
            for exp, code, n in (("learned", "L", SMOKE_LEARNED_PER_CELL), ("unread", "U", SMOKE_UNREAD_PER_CELL)):
                for i in range(1, n + 1):
                    tag = "%s%s%s%d" % (rel[:3].title(), short.title(), code, i)
                    facts.append({"fact_id": "SB2SMOKE-%s-%s-%s-%02d" % (code, rel, short, i), "exposure": exp,
                                  "relation": rel, "stratum": st, "entity": "Smokeland%s" % tag,
                                  "answer": "Smokeval%s" % tag})
    tpl = D.templates_by(fz.v1b)
    anchors = []
    for i in range(n_anchor_docs):
        ids = tok.encode("Smoke anchor document %d about rivers and towns." % i, add_special_tokens=False)
        anchors.append({"doc": i, "source_row": i, "ids": ids, "text": tok.decode(ids)})
    rows = {"facts.jsonl": facts, "train_F.jsonl": D.build_train_F(tpl, facts),
            "dev_qa.jsonl": D.build_dev_qa(p, tpl, facts), "candidates.json": D.build_candidates(p, facts),
            "anchor_text.jsonl": anchors}
    split = D.split_batches(facts, SMOKE_STRATA)
    return rows, split


# ------------------------------------------------------------------------------------------------------ command

def main(argv=None):
    """python metrix/sandbox/sb2/sb2_data.py fetch --inputs DIR      the non-TEST inputs (no TEST file)
       python metrix/sandbox/sb2/sb2_data.py prepare --inputs DIR --data DIR   generate + check (CPU; no model)"""
    import argparse
    ap = argparse.ArgumentParser(prog="sb2_data.py")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a1 = sub.add_parser("fetch")
    a1.add_argument("--inputs", required=True)
    a2 = sub.add_parser("prepare")
    a2.add_argument("--inputs", required=True)
    a2.add_argument("--data", required=True)
    a = ap.parse_args(argv)
    print(SANDBOX_LABEL, flush=True)
    fz = FE.load(REPO_ROOT)
    print("frozen: E2 PROTOCOL_FROZEN %s, freeze commit %s" % (fz.record.version, fz.record.commit), flush=True)
    if a.cmd == "fetch":
        for key, sha in fetch_nontest(fz, a.inputs).items():
            print("%-28s sha256 %s = frozen" % (key, sha), flush=True)
        print("not downloaded: %s (SB2 reads no TEST)" % NOT_USED_INPUT, flush=True)
    else:
        out = prepare_data_dir(fz, a.inputs, a.data, lambda m: print(m, flush=True))
        for key, sha in out["reference"].items():
            print("data %-26s %s = E2 reference" % (key, sha), flush=True)
        for key, sha in out["step1"]["files"].items():
            print("step1 %-25s %s = this run" % (key, sha), flush=True)
        for b, sha in out["batches"].items():
            print("step1 %-25s %s = this run" % (b, sha), flush=True)
    print("RESULT: PASS", flush=True)


if __name__ == "__main__":
    main()
