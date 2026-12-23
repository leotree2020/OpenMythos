"""SANDBOX：不是证据

SB3 data (metrix/sandbox/sb3/OWNER_MESSAGE.md, part A items 1-5): the E2B non-TEST files (TRAIN and DEV; two batches
of 120 learned facts), generated with the E2B rules and checked against the E2B reference hashes and E2B step 1's
hashes; the question-answer items (问答项) of the recipes M-KL and R-TQ from the MMLU dev split; the smoke run's
synthetic data.

- fetch_nontest: downloads only non-TEST inputs: the E2B inputs without the MMLU test parquet (the four Qwen tokenizer
  files, the parcae tokenizer, the anchor parquet, the MMLU validation parquet of D2 DEV), each checked against its
  frozen file sha256, and the MMLU dev parquet (new for SB3; its sha256 is fixed here, MMLU_DEV). SB3 never
  downloads, hashes or opens the MMLU test parquet or any TEST file.
- generate_nontest / prepare_data_dir: the 7 non-TEST files and the 3 auxiliary files, built by the metrix_e2b
  functions in the order of metrix_e2b.data.generate, each checked against its reference hash as soon as it exists;
  then checked from disk against the E2B frozen reference hashes and the hashes E2B step 1 recorded
  (metrix/e2b/results/step1_record.json). The only differences from data.generate: the D2 TEST source is not in the
  input layout (data.check_inputs hashes it and reads its footer; here its path is not even formed) and the
  report-only row counts of eval_sets.jsonl (damage_data.count_rows) are not taken.
- qa_items: the question-answer items. Source: the MMLU dev split (cais/mmlu, the frozen revision of D2, file
  all/dev-00000-of-00001.parquet, 5 questions per subject), which no D2 set uses (D2 DEV of v1b and E2B: the validation
  split; D2 TEST: the test split; metrix/e2b/DAMAGE_MANIFEST.json, metrix/e1-v1b/DAMAGE_MANIFEST.json). Every row in
  file order; excluded: not exactly 4 options or an answer outside A-D, and a prompt equal to a D2 DEV prompt (the
  E2B D2 DEV d2_dev.jsonl and the V1 D2 DEV v1_d2_dev.jsonl; only DEV is compared, no TEST is read). The prompt is the
  D2 scoring prompt (damage_data.d2_prompt); the training sequence is the D2 scoring context (evaluate.d2_context:
  chat(prompt) + 'The answer is') followed by the single token of ' ' + the correct letter, so that the position
  that predicts the answer letter is a scored position. Order: rng_rule(101, QA_ORDER_PURPOSE).shuffle over the
  items, then cycled: step s of a stage uses order positions 4 (s - 1) + i (mod n), i = 0..3.
- synthetic_data: smoke only (CPU): made-up facts with the v1b templates, candidates and DEV questions built by the
  metrix_e2b functions, made-up anchor documents, D1 windows and D2 items. Needs only the Qwen tokenizer files.

The E2B package (metrix/e2b/src/metrix_e2b) is imported and only called; nothing under metrix/e2b/ is written
(importing this module first turns off Python's bytecode cache, so no __pycache__ file is written there either).
"""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True               # no bytecode cache is written into metrix/e2b/src (read-only for SB3)
SB3_DIR = Path(__file__).resolve().parent
REPO_ROOT = SB3_DIR.parents[2]
E2B_SRC = REPO_ROOT / "metrix" / "e2b" / "src"
if str(E2B_SRC) not in sys.path:
    sys.path.insert(0, str(E2B_SRC))

from metrix_e2b import damage_data as DD     # noqa: E402
from metrix_e2b import damage_e2 as DE       # noqa: E402
from metrix_e2b import data as D             # noqa: E402
from metrix_e2b import evaluate as E         # noqa: E402
from metrix_e2b import frozen as FZ          # noqa: E402
from metrix_e2b import frozen_e2 as FE       # noqa: E402
from metrix_e2b import names as NM           # noqa: E402
from metrix_e2b.errors import ImplementationFail  # noqa: E402

SANDBOX_LABEL = "SANDBOX：不是证据"
STEP1_RECORD = REPO_ROOT / "metrix" / "e2b" / "results" / "step1_record.json"
NOT_USED_INPUT = "d2_test_source"            # the MMLU test parquet: not downloaded, not hashed, never opened
DATA_FILES = FE.GENERATED_FILES              # the 7 non-TEST files of E2B protocol 2.4
SB3_FILES = DATA_FILES + (D.V1_D2_DEV_FILE,)  # what SB3 reads from the data directory
# The MMLU dev split (new SB3 input; not a TEST file): the frozen D2 repository and revision, this file, its sha256 (the
# Hub's LFS oid at that revision, checked after the download) and its row count (57 subjects x 5).
MMLU_DEV = {"file": "all/dev-00000-of-00001.parquet", "bytes": 76504,
            "sha256": "2b19bde1ed8ca6b482fb283abc90e8e0d9d228947029c0b91795d64b28b3bc3f", "rows": 285}
QA_DIR = "qa_source"                         # <inputs>/qa_source/all/dev-00000-of-00001.parquet
QA_SEED = 101                                # the SB3 seed (OWNER_MESSAGE.md part A)
QA_ORDER_PURPOSE = "sb3:qa:mmlu-dev:order"
QA_PER_STEP = 4


# ------------------------------------------------------------------------------------------------ TEST guard
# OWNER_MESSAGE.md: no SB3 script opens a TEST file, the TEST detail directory of the E2B results or the TEST result
# file. The guard (a Python audit hook, installed first by every SB3 entry point and by test_sb3.py) refuses, with
# PermissionError, every open() and directory listing of: a file named as an E2B TEST file (frozen_e2.TEST_FILES), a
# split file of the MMLU test split (TEST_GUARD_PARQUET), anything inside a TEST detail directory (TEST_GUARD_DIR),
# the TEST result and marker files (TEST_GUARD_NAMES), metrix/e2b/audit/ and anything in it, and any file under
# metrix/e2b/results/ that is not one of RESULTS_ALLOWED (the N DEV record, the step-1 record, the DEV run records of
# the E2B baselines and of the time estimate). The names are written in the block below only.
# --- TEST guard names (the only TEST file names in the SB3 sources; test_sb3.py allows them in this block only)
TEST_GUARD_NAMES = ("test_evaluation_result.json", "test_evaluation_marker.json")
TEST_GUARD_DIR = "test_details"
TEST_GUARD_PARQUET = ("test-", ".parquet")
# --- end of the TEST guard names
E2B_RESULTS = REPO_ROOT / "metrix" / "e2b" / "results"
E2B_AUDIT = REPO_ROOT / "metrix" / "e2b" / "audit"
RESULTS_ALLOWED = frozenset(["n_dev_record.json", "step1_record.json"] + [
    "runs/%s-%d.json" % (k, s) for k in ("F-stage1", "A-stage1", "F-seq", "A-seq") for s in (101, 202, 303)])
_GUARD = {"installed": False, "refused": []}


def is_test_path(path):
    """True for a path the TEST guard refuses (see above)."""
    import os
    p = Path(os.fsdecode(path))
    name = p.name
    if name in FE.TEST_FILES or name in TEST_GUARD_NAMES or TEST_GUARD_DIR in p.parts:
        return True
    if name.startswith(TEST_GUARD_PARQUET[0]) and name.endswith(TEST_GUARD_PARQUET[1]):
        return True
    rp = Path(os.path.abspath(p))
    if rp == E2B_AUDIT or E2B_AUDIT in rp.parents:
        return True
    if E2B_RESULTS in rp.parents:
        return str(rp.relative_to(E2B_RESULTS)) not in RESULTS_ALLOWED
    return False


def _audit(event, args):
    if event in ("open", "os.listdir", "os.scandir") and args and isinstance(args[0], (str, bytes, Path)):
        if is_test_path(args[0]):
            _GUARD["refused"].append(str(args[0]))
            raise PermissionError("SB3 TEST guard: %s is not opened (OWNER_MESSAGE.md: no TEST file)" % (args[0],))


def install_test_guard():
    """Install the audit hook once per process (it cannot be removed). Returns True."""
    if not _GUARD["installed"]:
        sys.addaudithook(_audit)
        _GUARD["installed"] = True
    return True


# ------------------------------------------------------------------------------------------------ inputs

def nontest_input_paths(fz, inputs_dir):
    """metrix_e2b.data.input_paths without the D2 TEST source, plus eval_sets.jsonl (in the repository)."""
    p, dp = D.params(fz), DD.damage_params(fz.v1b)
    paths = {k: v for k, v in D.input_paths(p, dp, inputs_dir).items() if k != NOT_USED_INPUT}
    paths["eval_sets"] = fz.repo_root / dp.d1_source
    expect = sorted(k for k in FZ.INPUT_KEYS if k != NOT_USED_INPUT)
    if sorted(paths) != expect:
        raise ImplementationFail("SB3 input layout %s differs from the E2B inputs without %s: %s" % (
            sorted(paths), NOT_USED_INPUT, expect))
    return paths


def qa_source_path(inputs_dir):
    return Path(inputs_dir) / QA_DIR / MMLU_DEV["file"]


def check_qa_source(path):
    """The MMLU dev parquet against its fixed sha256 and size. Returns the sha256."""
    p = Path(path)
    if not p.is_file():
        raise ImplementationFail("the MMLU dev parquet %s is missing (sb3_data.py fetch)" % p)
    got = FZ.file_sha256(p)
    if got != MMLU_DEV["sha256"] or p.stat().st_size != MMLU_DEV["bytes"]:
        raise ImplementationFail("%s: sha256 %s, %d bytes; SB3 fixes %s, %d bytes" % (
            p, got, p.stat().st_size, MMLU_DEV["sha256"], MMLU_DEV["bytes"]))
    return got


def check_nontest_inputs(fz, inputs_dir):
    """File-byte sha256 of every non-TEST input against its frozen value (the E2B inputs are v1b's) and the MMLU dev
    parquet against MMLU_DEV. Returns ({key: path}, {key: sha256})."""
    paths = nontest_input_paths(fz, inputs_dir)
    hashes = {key: fz.check_file(path, key) for key, path in paths.items()}
    paths["qa_source"] = qa_source_path(inputs_dir)
    hashes["qa_source"] = check_qa_source(paths["qa_source"])
    return paths, hashes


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
    hf_hub_download(dp.d2_repo, MMLU_DEV["file"], revision=dp.d2_revision, repo_type="dataset", local_dir=d / QA_DIR)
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
    """metrix_e2b.data.generate without the TEST source and without count_rows (module docstring). Returns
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
    D._content(dm["facts_canonical_sha256"], facts, "E2B facts")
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
    """The hashes E2B step 1 recorded: {"file:<name>": sha256} of the 7 non-TEST files and {batch: sha256}."""
    rec = json.loads(Path(path).read_text(encoding="utf-8"))
    if rec.get("kind") != "step1" or rec.get("mode") != "formal":
        raise ImplementationFail("%s is not E2B's formal step-1 record" % path)
    files = {k: v for k, v in rec["content_hashes"].items() if k.startswith("file:")}
    if sorted(files) != sorted("file:%s" % n for n in DATA_FILES):
        raise ImplementationFail("%s content_hashes lists %s" % (path, sorted(files)))
    return files, {b: rec["batches"][b]["sha256"] for b in ("batch1", "batch2")}


def check_against_step1(file_hashes, batch_hashes, path=STEP1_RECORD):
    """The hashes of this run against E2B step 1 (any difference: ImplementationFail). Returns the comparison."""
    want_files, want_batches = step1_hashes(path)
    got = {k: file_hashes.get(k) for k in want_files}
    bad = [k for k in want_files if got[k] != want_files[k]]
    bad += [b for b in want_batches if batch_hashes.get(b) != want_batches[b]]
    if bad:
        raise ImplementationFail("SB3 data differ from E2B step 1 (%s) in %s" % (Path(path).name, bad))
    return {"record": str(Path(path).relative_to(REPO_ROOT)), "files": want_files, "batches": want_batches,
            "equal": True}


def prepare_data_dir(fz, inputs_dir, data_dir, log):
    """The E2B non-TEST data in data_dir (generated and written if the directory holds none; otherwise read), then
    checked from disk (module docstring). Returns {"reference": {...}, "step1": {...}, "batches": {...},
    "input_sha256": {...}}."""
    d = Path(data_dir)
    present = [n for n in D.OUTPUT_FILES if (d / n).exists()]
    if len(present) != len(D.OUTPUT_FILES):
        if present:
            raise ImplementationFail("%s holds only some data files %s; use an empty --work" % (d, present))
        files, info = generate_nontest(fz, inputs_dir)
        D.write(files, d)
        hashes = info["input_sha256"]
    else:
        log("data: %s already holds the %d files; checking them" % (d, len(present)))
        hashes = check_nontest_inputs(fz, inputs_dir)[1]
    for key, sha in hashes.items():
        log("input %-24s sha256 %s = %s" % (key, sha, "SB3 fixed value" if key == "qa_source" else "frozen value"))
    log("input %s: not used (SB3 downloads, hashes and opens no TEST file)" % NOT_USED_INPUT)
    ref = fz.check_data_dir(d)
    ref.update(D.check_aux(fz, d))
    facts = FZ.read_jsonl(d / "facts.jsonl")
    split = D.batches(fz, facts)
    bh = {b: FZ.sha256_hex(FZ.canonical_bytes(v)) for b, v in split.items()}
    s1 = check_against_step1({k: v for k, v in ref.items() if k.startswith("file:")}, bh)
    return {"reference": ref, "step1": s1, "batches": bh, "input_sha256": hashes}


def load_rows(data_dir, names=SB3_FILES):
    """{file name: rows} of the data files SB3 reads (candidates.json as its object)."""
    out = {}
    for name in names:
        raw = (Path(data_dir) / name).read_bytes()
        out[name] = json.loads(raw) if name.endswith(".json") else FZ.parse_jsonl(raw)
    return out


# ------------------------------------------------------------------------------------------------ QA items

def read_mmlu_dev(path):
    """The rows of the MMLU dev parquet (checked against MMLU_DEV first), file order."""
    import pyarrow.parquet as pq
    check_qa_source(path)
    rows = pq.read_table(str(path), columns=["question", "subject", "choices", "answer"]).to_pylist()
    if len(rows) != MMLU_DEV["rows"]:
        raise ImplementationFail("%s has %d rows, SB3 fixes %d" % (path, len(rows), MMLU_DEV["rows"]))
    return rows


def build_qa_items(dp, source_rows, dev_prompt_sets):
    """The question-answer items (module docstring) from the MMLU dev rows. `dev_prompt_sets`: {name: set of D2 DEV
    prompts} (the E2B D2 DEV and the V1 D2 DEV). Rows {"qa", "source_row", "subject", "prompt", "answer"}; info with
    the counts of every exclusion and of the prompts equal to each DEV set."""
    out, excluded = [], {"not_4_choices_or_answer": 0}
    equal = {name: 0 for name in dev_prompt_sets}
    for name in dev_prompt_sets:
        excluded["prompt_equal_to_%s_prompt" % name] = 0
    for i, r in enumerate(source_rows):
        a = r["answer"]
        if not isinstance(r["choices"], list) or len(r["choices"]) != len(dp.d2_letters) or type(a) is not int \
                or not 0 <= a < len(dp.d2_letters):
            excluded["not_4_choices_or_answer"] += 1
            continue
        p = DD.d2_prompt(dp, r["question"], r["choices"])
        hits = [name for name, prompts in dev_prompt_sets.items() if p in prompts]
        for name in hits:
            equal[name] += 1
        if hits:
            excluded["prompt_equal_to_%s_prompt" % hits[0]] += 1
            continue
        out.append({"qa": len(out), "source_row": i, "subject": r["subject"], "prompt": p, "answer": dp.d2_letters[a]})
    prompts = [x["prompt"] for x in out]
    info = {"source_rows": len(source_rows), "items": len(out), "excluded": excluded,
            "equal_prompts_per_dev_set": equal, "dev_set_sizes": {k: len(v) for k, v in dev_prompt_sets.items()},
            "duplicate_prompts_within_items": len(prompts) - len(set(prompts)),
            "subjects": len({x["subject"] for x in out}),
            "items_canonical_sha256": FZ.sha256_hex(FZ.jsonl_bytes(out))}
    return out, info


def qa_order(n, seed=QA_SEED, purpose=QA_ORDER_PURPOSE):
    """rng_rule(seed, purpose).shuffle(list(range(n)))."""
    order = list(range(n))
    FZ.rng_rule(seed, purpose).shuffle(order)
    return order


def qa_step(order, s, per_step=QA_PER_STEP):
    """The item indices of step s (from 1, within a stage): order positions per_step (s - 1) + i (mod n)."""
    if s < 1:
        raise ValueError("steps are numbered from 1")
    n = len(order)
    return [order[(per_step * (s - 1) + i) % n] for i in range(per_step)]


def qa_sequences(tok, ev, items):
    """The training sequence of every item: d2_context(prompt) (chat(prompt) + 'The answer is'; the D2 scoring input)
    + [the token of ' ' + the correct letter]. Returns [{"ids", "context_len", "letter_id"}]."""
    E.check_d2_letters(tok, ev)
    out = []
    for it in items:
        ctx = E.d2_context(tok, it["prompt"], ev)
        lid = ev.d2_letter_ids[ev.d2_letters.index(it["answer"])]
        out.append({"ids": ctx + [lid], "context_len": len(ctx), "letter_id": lid})
    return out


def prepare_qa(fz, tok, ev, inputs_dir, rows):
    """The QA items of the A100 run: the MMLU dev rows, the exclusions against the two D2 DEV files of the data
    directory (`rows`: load_rows), the order and the sequences. Returns {"items", "order", "seqs", "info"}."""
    dp = DD.damage_params(fz.v1b)
    src = read_mmlu_dev(qa_source_path(inputs_dir))
    dev_sets = {"e2b_d2_dev": {x["prompt"] for x in rows["d2_dev.jsonl"]},
                "v1_d2_dev": {x["prompt"] for x in rows[D.V1_D2_DEV_FILE]}}
    items, info = build_qa_items(dp, src, dev_sets)
    seqs = qa_sequences(tok, ev, items)
    order = qa_order(len(items))
    info.update({"source": "%s@%s %s" % (dp.d2_repo, dp.d2_revision, MMLU_DEV["file"]),
                 "source_sha256": MMLU_DEV["sha256"], "order_rule": "rng_rule(%d, %r).shuffle(list(range(%d))), "
                 "step s uses positions 4 (s - 1) + i mod %d, i = 0..3 (within a stage)" % (
                     QA_SEED, QA_ORDER_PURPOSE, len(items), len(items)),
                 "order": order, "sequence_tokens": summary_lengths([len(x["ids"]) for x in seqs])})
    return {"items": items, "order": order, "seqs": seqs, "info": info}


def summary_lengths(lengths):
    s = sorted(lengths)
    if not s:
        return {"n": 0}
    return {"n": len(s), "min": s[0], "median": s[len(s) // 2], "mean": sum(s) / len(s), "max": s[-1]}


# --------------------------------------------------------------------------------------------- smoke synthetic

SMOKE_LEARNED_PER_CELL = 5         # the distractor pool of a fact needs 4 others of its cell (pool_min, build_candidates)
SMOKE_UNREAD_PER_CELL = 5
SMOKE_STRATA = ("natural", "random")
SMOKE_DOMAINS = ("books", "c4", "fineweb", "wikitext")
SMOKE_D2_ITEMS = 6
SMOKE_QA_ITEMS = 9


def synthetic_data(fz, tok, n_anchor_docs):
    """Smoke only: {file name: rows} in the layout of the SB3 files; made-up facts (relations of the frozen manifest x
    2 strata x 5 learned + 5 unread), the v1b templates, n_anchor_docs made-up anchor documents (the anchor schedule
    indexes 512 documents), 2 made-up D1 windows per domain, SMOKE_D2_ITEMS made-up D2 DEV items and SMOKE_QA_ITEMS
    made-up MMLU-like rows (the QA source of the smoke). Returns (rows, batches, qa_source_rows)."""
    p = D.params(fz)
    relations = fz.data_manifest["facts"]["relations"]
    facts = []
    for rel in relations:
        for st, short in zip(SMOKE_STRATA, ("nat", "rnd")):
            for exp, code, n in (("learned", "L", SMOKE_LEARNED_PER_CELL), ("unread", "U", SMOKE_UNREAD_PER_CELL)):
                for i in range(1, n + 1):
                    tag = "%s%s%s%d" % (rel[:3].title(), short.title(), code, i)
                    facts.append({"fact_id": "SB3SMOKE-%s-%s-%s-%02d" % (code, rel, short, i), "exposure": exp,
                                  "relation": rel, "stratum": st, "entity": "Smokeland%s" % tag,
                                  "answer": "Smokeval%s" % tag})
    tpl = D.templates_by(fz.v1b)
    anchors = []
    for i in range(n_anchor_docs):
        ids = tok.encode("Smoke anchor document %d about rivers, towns and the long roads between them." % i,
                         add_special_tokens=False)
        anchors.append({"doc": i, "source_row": i, "ids": ids, "text": tok.decode(ids)})
    windows = []
    for dom in SMOKE_DOMAINS:
        for j in range(2):
            ids = tok.encode("A smoke window %d of %s with a few plain words in it." % (j, dom), add_special_tokens=False)
            windows.append({"domain": dom, "doc_id": "%s-dev-%03d" % (dom, j), "ids": ids})
    d2 = []
    for k in range(SMOKE_D2_ITEMS):
        prompt = ("Answer the following multiple choice question with the letter of the correct option.\n\n"
                  "Smoke question %d?\nA. one\nB. two\nC. three\nD. four" % k)
        d2.append({"item": k, "source_row": k, "subject": "smoke", "prompt": prompt, "answer": "ABCD"[k % 4]})
    qa_rows = [{"question": "Smoke training question %d about rivers?" % k, "subject": "smoke_%d" % (k % 3),
                "choices": ["north", "south", "east", "west"], "answer": k % 4} for k in range(SMOKE_QA_ITEMS)]
    qa_rows.append({"question": "Smoke question 0?", "subject": "smoke", "choices": ["one", "two", "three", "four"],
                    "answer": 0})               # equal to the D2 DEV prompt of item 0: excluded (smoke of the rule)
    rows = {"facts.jsonl": facts, "train_F.jsonl": D.build_train_F(tpl, facts),
            "dev_qa.jsonl": D.build_dev_qa(p, tpl, facts), "candidates.json": D.build_candidates(p, facts),
            "anchor_text.jsonl": anchors, "general_dev.jsonl": windows, "d2_dev.jsonl": d2, D.V1_D2_DEV_FILE: []}
    split = D.split_batches(facts, SMOKE_STRATA)
    return rows, split, qa_rows


def prepare_qa_smoke(fz, tok, ev, rows, qa_rows):
    """The QA items of the smoke: build_qa_items over the made-up rows with the same exclusions."""
    dp = DD.damage_params(fz.v1b)
    dev_sets = {"e2b_d2_dev": {x["prompt"] for x in rows["d2_dev.jsonl"]},
                "v1_d2_dev": {x["prompt"] for x in rows[D.V1_D2_DEV_FILE]}}
    items, info = build_qa_items(dp, qa_rows, dev_sets)
    seqs = qa_sequences(tok, ev, items)
    order = qa_order(len(items))
    info.update({"source": "made-up rows (smoke)", "order": order,
                 "sequence_tokens": summary_lengths([len(x["ids"]) for x in seqs])})
    return {"items": items, "order": order, "seqs": seqs, "info": info}


# ------------------------------------------------------------------------------------------------------ command

def main(argv=None):
    """python metrix/sandbox/sb3/sb3_data.py fetch --inputs DIR      the non-TEST inputs (no TEST file)
       python metrix/sandbox/sb3/sb3_data.py prepare --inputs DIR --data DIR   generate + check + QA items (CPU)"""
    import argparse
    from metrix_e2b import contract_e2 as CE
    ap = argparse.ArgumentParser(prog="sb3_data.py")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a1 = sub.add_parser("fetch")
    a1.add_argument("--inputs", required=True)
    a2 = sub.add_parser("prepare")
    a2.add_argument("--inputs", required=True)
    a2.add_argument("--data", required=True)
    a = ap.parse_args(argv)
    install_test_guard()
    print(SANDBOX_LABEL, flush=True)
    fz = FE.load(REPO_ROOT)
    print("frozen: E2B PROTOCOL_FROZEN %s, freeze commit %s" % (fz.record.version, fz.record.commit), flush=True)
    if a.cmd == "fetch":
        for key, sha in fetch_nontest(fz, a.inputs).items():
            print("%-28s sha256 %s = %s" % (key, sha, "SB3 fixed value" if key == "qa_source" else "frozen"),
                  flush=True)
        print("not downloaded: %s (SB3 reads no TEST)" % NOT_USED_INPUT, flush=True)
    else:
        out = prepare_data_dir(fz, a.inputs, a.data, lambda m: print(m, flush=True))
        for key, sha in out["reference"].items():
            print("data %-26s %s = E2B reference" % (key, sha), flush=True)
        for key, sha in out["step1"]["files"].items():
            print("step1 %-25s %s = this run" % (key, sha), flush=True)
        for b, sha in out["batches"].items():
            print("step1 %-25s %s = this run" % (b, sha), flush=True)
        contract = CE.load(fz)
        tok = load_tokenizer(fz, a.inputs)
        qa = prepare_qa(fz, tok, contract.v1b.evaluation, a.inputs, load_rows(a.data))
        info = {k: v for k, v in qa["info"].items() if k != "order"}
        print("QA items: %s" % json.dumps(info, ensure_ascii=False, sort_keys=True), flush=True)
        print("QA order (first 12 of %d): %s" % (len(qa["order"]), qa["order"][:12]), flush=True)
    print("RESULT: PASS", flush=True)


if __name__ == "__main__":
    main()
