"""Data of METRIX E2, everything except TEST (E2 protocol 2, 4.2 DEV rows, 12 step 1).

Copied from metrix/e1-v1b/src/metrix_e1v1b/data.py (commit b76a77d) and rewritten for E2 (SUBMISSION_NOTE.md). E2
protocol 2.1: the v1b generators (v1 2.1-2.5) with DATA_SEED 20261206, fact_id prefix E2 and the accepted set
pre-seeded with the 320 Pilot strings and then the 640 V1 strings (the Pilot and V1 facts are regenerated and checked
against their frozen content hashes, ST12); no train_S, train_Y (2.1 change 4). 2.3: the two batches. 2.4: the
non-TEST files facts.jsonl, train_F.jsonl, dev_qa.jsonl, candidates.json, anchor_text.jsonl, general_dev.jsonl (the
v1b D1 DEV, regenerated with the v1 7.2 rules and the V1 strings; 4.2) and d2_dev.jsonl (the E2 D2 DEV rule of 4.2,
damage_e2.build_d2_dev). Every generated file is checked against its reference hash as soon as it exists (ST12).
Auxiliary files (not protocol files; their content hashes are frozen values): pilot_facts.jsonl, v1_facts.jsonl (the
pre-seed and the V1 strings of L7, L8 and the TEST step) and v1_d2_dev.jsonl (the V1 D2 DEV, whose rows and prompts the
E2 D2 DEV and TEST exclude; its canonical sha256 is the v1b reference of d2_dev.jsonl).

All values of the v1b generators are read from the v1b frozen manifests (fz.v1b); the E2 changes from the E2 manifests.
TEST (test_qa.jsonl, general_test.jsonl, d2_test.jsonl) is not generated here (test_data.py, protocol 12 step 10).
"""
import argparse
import dataclasses
import json
import platform
import sys
from dataclasses import dataclass
from pathlib import Path

from . import damage_data as DD
from . import damage_e2 as DE
from . import frozen as FZ
from . import frozen_e2 as FE
from . import names as NM
from ._cli import run_guarded
from .errors import ImplementationFail, ST12Error

DATA_FILES = FE.GENERATED_FILES                       # protocol 2.4, non-TEST
PILOT_FACTS_FILE = FZ.PILOT_FACTS_FILE                # auxiliary: the regenerated Pilot facts
V1_FACTS_FILE = "v1_facts.jsonl"                      # auxiliary: the regenerated V1 facts
V1_D2_DEV_FILE = "v1_d2_dev.jsonl"                    # auxiliary: the V1 (= v1b) D2 DEV
AUX_FILES = (PILOT_FACTS_FILE, V1_FACTS_FILE, V1_D2_DEV_FILE)
OUTPUT_FILES = DATA_FILES + AUX_FILES
TEST_FILES = FE.TEST_FILES


@dataclass(frozen=True)
class Params:
    """The section 2 values the generators use besides the names (names.NameParams), from the frozen manifests."""
    names: NM.NameParams         # E2 facts (the V1 rules with the E2 DATA_SEED and prefix, protocol 2.1)
    v1_names: NM.NameParams      # V1 facts (v1b manifests)
    pilot_names: NM.NameParams   # the Pilot facts (Pilot freeze-commit manifests)
    pilot_commit: str
    candidate_seed: int
    candidate_way: int
    pool_min: int
    endoftext_id: int
    y_ratio_bounds: tuple
    anchor_source: tuple         # (repo, revision, filename); its sha256 is checked through PROTOCOL_FROZEN
    anchor_n_docs: int
    anchor_min_chars: int
    anchor_max_tokens: int
    qwen: tuple                  # (repo, revision)
    qwen_files: tuple
    dev_per_fact: int


def params(fz):
    """The generator values: those of the v1b view (fz.v1b) with the E2 names of protocol 2.1 (DATA_SEED and fact_id
    prefix from the E2 manifests)."""
    p = _v1b_params(fz.v1b)
    dm = fz.data_manifest
    seed = dm["name_generation"]["data_seed"]
    if seed != dm["seeds"]["DATA_SEED"]:
        raise ImplementationFail("E2 name_generation.data_seed %d differs from seeds.DATA_SEED %d" % (seed, dm["seeds"]["DATA_SEED"]))
    prefix = NM.match(r"(E2)-<L\|U>-<relation>-<nat\|rnd>-<two-digit index starting at 01>", dm["facts"]["fact_id_format"],
                      "facts.fact_id_format").group(1)
    e2 = dataclasses.replace(p.v1_names, data_seed=seed, fact_prefix=prefix)
    return dataclasses.replace(p, names=e2)


def _v1b_params(fz):
    dm, sm = fz.data_manifest, fz.split_manifest
    names = NM.name_params(dm, sm)
    pilot_commit, pdm, psm = fz.pilot_frozen()
    pilot = NM.name_params(pdm, psm)
    seed = int(NM.match(r"regenerated with the Pilot rules of metrix/e1-pilot/METRIX_E1_PROTOCOL\.md 2\.2 and DATA_SEED (\d+)",
                        dm["name_generation"]["preseed"]["pilot_facts"], "name_generation.preseed.pilot_facts").group(1))
    seed2 = int(NM.match(r"DATA_SEED of E1-PILOT \((\d+)\), same purposes \(to regenerate the Pilot strings\)",
                         dm["seeds"]["purposes"]["pilot_names"], "seeds.purposes.pilot_names").group(1))
    if not seed == seed2 == pilot.data_seed:
        raise ImplementationFail("Pilot DATA_SEED: V1 manifest %d / %d, Pilot freeze-commit manifest %d" % (seed, seed2, pilot.data_seed))
    if pdm["anchor_text"]["decoded_texts_canonical_sha256"] != fz.hashes["anchor_texts"]:
        raise ImplementationFail("the Pilot anchor texts are not the V1 ones (protocol 2.6: the same 512 documents)")
    cand = sm["candidates"]
    pool_min = int(NM.match(r"a distractor pool with fewer than (\d+) answers: IMPLEMENTATION_FAIL; no synthetic distractors "
                            r"are generated \(protocol 2\.5; supplement b, Task Order V1\.2\)", cand["pool_too_small"],
                            "candidates.pool_too_small").group(1))
    eot = int(NM.match(r"raw statement text followed by <\|endoftext\|> \(id (\d+)\); no chat template, no system prompt",
                       dm["model"]["input_convention"]["training"], "model.input_convention.training").group(1))
    lo, hi = NM.match(r"Y tokens / F tokens over one pass, each sequence = text ids \+ 1 <\|endoftext\|>; must lie in "
                      r"\[([0-9.]+), ([0-9.]+)\], otherwise IMPLEMENTATION_FAIL \(Pilot 2\.6\)", dm["y_ratio"]["rule"],
                      "y_ratio.rule").groups()
    at = dm["anchor_text"]
    a_repo, a_rev, a_file = NM.match(r"([\w.-]+/[\w.-]+)@([0-9a-f]{40}), (\S+) \(sha256 [0-9a-f]{64}\)",
                                     at["source"], "anchor_text.source").groups()
    a_n, a_chars = (int(x) for x in NM.match(r"first (\d+) documents in file order with at least (\d+) characters",
                                             at["selection"], "anchor_text.selection").groups())
    dev_n = int(NM.match(r"(\d+) questions per fact \(learned and unread\), DEV templates", sm["splits"]["DEV"],
                         "splits.DEV").group(1))
    tok = dm["model"]["tokenizer"]
    return Params(
        names=names, v1_names=names, pilot_names=pilot, pilot_commit=pilot_commit, candidate_seed=fz.seeds["CANDIDATE_SEED"],
        candidate_way=cand["way"], pool_min=pool_min, endoftext_id=eot, y_ratio_bounds=(float(lo), float(hi)),
        anchor_source=(a_repo, a_rev, a_file), anchor_n_docs=a_n, anchor_min_chars=a_chars,
        anchor_max_tokens=at["truncate_to_model_tokens"], qwen=(tok["repo"], tok["revision"]),
        qwen_files=tuple(tok["files_sha256"]), dev_per_fact=dev_n)


# ------------------------------------------------------------------------------------------------------ inputs (0)

def input_paths(p, dp, inputs_dir):
    """Layout of the downloaded inputs under inputs_dir (outside the repository). eval_sets.jsonl is in the
    repository (check_inputs)."""
    d = Path(inputs_dir)
    out = {"qwen:%s" % name: d / "qwen_tokenizer" / name for name in p.qwen_files}
    out["parcae_tokenizer"] = d / "parcae_tokenizer" / "tokenizer.json"
    out["anchor_parquet"] = d / "anchor_source" / p.anchor_source[2]
    out["d2_dev_source"] = d / "d2_source" / dp.d2_dev_file
    out["d2_test_source"] = d / "d2_source" / dp.d2_test_file
    return out


def fetch_inputs(fz, inputs_dir):
    """Download the pinned non-model inputs: the four tokenizer files of the model revision (no weight file is
    requested), the parcae tokenizer.json, the anchor parquet, the two D2 source parquets of the selected dataset.
    Each file is then checked against its frozen sha256 (the D2 TEST parquet is only hashed as a whole file)."""
    from huggingface_hub import hf_hub_download
    p, dp = params(fz), DD.damage_params(fz.v1b)
    paths = input_paths(p, dp, inputs_dir)
    d = Path(inputs_dir)
    for name in p.qwen_files:
        hf_hub_download(p.qwen[0], name, revision=p.qwen[1], local_dir=d / "qwen_tokenizer")
    hf_hub_download(dp.parcae[0], "tokenizer.json", revision=dp.parcae[1], local_dir=d / "parcae_tokenizer")
    hf_hub_download(p.anchor_source[0], p.anchor_source[2], revision=p.anchor_source[1], repo_type="dataset",
                    local_dir=d / "anchor_source")
    for f in (dp.d2_dev_file, dp.d2_test_file):
        hf_hub_download(dp.d2_repo, f, revision=dp.d2_revision, repo_type="dataset", local_dir=d / "d2_source")
    return {key: fz.check_file(path, key) for key, path in paths.items()}


# E2-I13: the inputs the CPU smoke test and the scenario tests may run without (smoke mode only; formal refuses).
SMOKE_SKIPPABLE_INPUTS = ("d2_test_source",)


def check_skip(skip, smoke):
    """The input keys check_inputs may leave unchecked: none in formal mode; in smoke mode a subset of
    SMOKE_SKIPPABLE_INPUTS (E2-I13)."""
    skip = tuple(skip or ())
    if skip and not smoke:
        raise ImplementationFail("formal mode checks every input (no skip of %s)" % (skip,))
    bad = [k for k in skip if k not in SMOKE_SKIPPABLE_INPUTS]
    if bad:
        raise ImplementationFail("input keys %s cannot be skipped (only %s, smoke only)" % (bad, SMOKE_SKIPPABLE_INPUTS))
    return skip


def check_inputs(fz, p, dp, inputs_dir, skip=()):
    """ST12 range (1) for the input files: the file-byte sha256 of every input of PROTOCOL_FROZEN (tokenizer files,
    parcae tokenizer, anchor parquet, eval_sets.jsonl, the D2 DEV and TEST parquets) and the D2 TEST parquet's
    footer row count against the manifest. `skip` (smoke only, E2-I13; check_skip): input keys not checked and not
    opened; their hash is None. Returns ({key: path}, {key: sha256})."""
    paths = input_paths(p, dp, inputs_dir)
    paths["eval_sets"] = fz.repo_root / dp.d1_source   # the D1 source is in the repository
    if sorted(paths) != sorted(FZ.INPUT_KEYS):
        raise ImplementationFail("input layout %s differs from the PROTOCOL_FROZEN inputs %s" % (sorted(paths), sorted(FZ.INPUT_KEYS)))
    hashes = {key: (None if key in skip else fz.check_file(path, key)) for key, path in paths.items()}
    if "d2_test_source" not in skip:
        n = DD.parquet_rows(paths["d2_test_source"])
        if n != dp.d2_test_rows:
            raise ST12Error("D2 TEST source has %d rows (file footer), the manifest says %d" % (n, dp.d2_test_rows))
    return paths, hashes


def load_qwen_tokenizer(p, paths):
    """The protocol tokenizer from the four checked files only (offline)."""
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(str(paths["qwen:tokenizer.json"].parent), local_files_only=True)
    if tok.convert_tokens_to_ids("<|endoftext|>") != p.endoftext_id:
        raise ST12Error("tokenizer: <|endoftext|> has id %r, the protocol says %d" % (
            tok.convert_tokens_to_ids("<|endoftext|>"), p.endoftext_id))
    return tok


def load_parcae_tokenizer(paths):
    from tokenizers import Tokenizer
    return Tokenizer.from_file(str(paths["parcae_tokenizer"]))


# ---------------------------------------------------------------------------------------------- anchor text (2.6)

def build_anchor(p, tok, parquet_path):
    """First anchor_n_docs documents in file order with at least anchor_min_chars characters; each cut to its first
    anchor_max_tokens ids of the protocol tokenizer; text = decode of those ids (default arguments).
    Rows: {"doc": i, "source_row": row index in the parquet file, "ids": [...], "text": "..."}."""
    import pyarrow.parquet as pq
    rows, seen = [], 0
    for batch in pq.ParquetFile(str(parquet_path)).iter_batches(columns=["text"], batch_size=256):
        for text in batch.column(0).to_pylist():
            seen += 1
            if isinstance(text, str) and len(text) >= p.anchor_min_chars:
                ids = tok.encode(text, add_special_tokens=False)[:p.anchor_max_tokens]
                rows.append({"doc": len(rows), "source_row": seen - 1, "ids": ids, "text": tok.decode(ids)})
                if len(rows) == p.anchor_n_docs:
                    return rows
    raise ImplementationFail("anchor parquet has only %d documents with at least %d characters" % (len(rows), p.anchor_min_chars))


# ------------------------------------------------------------------------------------------------- texts (2.3-2.6)

def templates_by(fz):
    """{(relation, kind): [template rows in manifest order]}"""
    out = {}
    for t in fz.templates:
        out.setdefault((t["relation"], t["kind"]), []).append(t)
    return out


def fill(template, fact):
    return template["text"].replace("{E}", fact["entity"]).replace("{A}", fact["answer"])


def _one_template(tpl, rel, kind):
    rows = tpl.get((rel, kind), [])
    if len(rows) != 1:
        raise ImplementationFail("expected one %s template for %s, found %d" % (kind, rel, len(rows)))
    return rows[0]


def build_train_F(tpl, facts):
    """2.3: one TRAIN statement per learned fact, fact order. Rows {"fact_id", "template_id", "text"}."""
    out = []
    for f in facts:
        if f["exposure"] == "learned":
            t = _one_template(tpl, f["relation"], "TRAIN")
            out.append({"fact_id": f["fact_id"], "template_id": t["template_id"], "text": fill(t, f)})
    return out


def build_dev_qa(p, tpl, facts):
    """2.3: DEV questions, every fact (learned and unread) x the DEV templates of its relation, fact order then
    template order. Rows {"fact_id", "template_id", "question"}."""
    out = []
    for f in facts:
        ts = tpl.get((f["relation"], "DEV"), [])
        if len(ts) != p.dev_per_fact:
            raise ImplementationFail("%s: %d DEV templates, the manifest says %d" % (f["relation"], len(ts), p.dev_per_fact))
        for t in ts:
            out.append({"fact_id": f["fact_id"], "template_id": t["template_id"], "question": fill(t, f)})
    return out


def build_candidates(p, facts):
    """2.5 (Pilot 2.5 detail 5): pool = the answers of the other facts with the same relation, stratum and exposure,
    fact order; r = rng_rule(CANDIDATE_SEED, 'cand:<fact_id>'); c = [answer] + r.sample(pool, 3); r.shuffle(c)."""
    out = {}
    for f in facts:
        pool = [g["answer"] for g in facts
                if g is not f and (g["relation"], g["stratum"], g["exposure"]) == (f["relation"], f["stratum"], f["exposure"])]
        if len(pool) < p.pool_min:
            raise ImplementationFail("distractor pool of %s has %d answers (< %d)" % (f["fact_id"], len(pool), p.pool_min))
        r = FZ.rng_rule(p.candidate_seed, "cand:%s" % f["fact_id"])
        c = [f["answer"]] + r.sample(pool, p.candidate_way - 1)
        r.shuffle(c)
        out[f["fact_id"]] = c
    return out


def check_exposure(facts, cands, corpora):
    """2.5 exposure matching: every candidate of a learned fact occurs exactly once (case-insensitive substring) in
    each training corpus (E2: train_F only, SPLIT_MANIFEST.json candidates.exposure_matching); every candidate of an
    unread fact occurs zero times. A violation
    means the generated data do not have the property the protocol states -> IMPLEMENTATION_FAIL."""
    by_id = {f["fact_id"]: f for f in facts}
    bad = []
    for name, rows in corpora.items():
        low = "\n".join(r["text"] for r in rows).lower()
        for fid, cs in cands.items():
            want = 1 if by_id[fid]["exposure"] == "learned" else 0
            for c in cs:
                k = low.count(c.lower())
                if k != want:
                    bad.append("%s: candidate %r of %s occurs %d times (want %d)" % (name, c, fid, k, want))
    if bad:
        raise ImplementationFail("exposure matching (2.5) violated: %s" % "; ".join(bad[:10]))


# -------------------------------------------------------------------------------------------- batches (2.3)

def split_batches(facts, strata):
    """Protocol 2.3: the learned facts in facts.jsonl order; within each stratum alternately to batch 1 and batch 2,
    the first learned fact of the stratum to batch 1; each list in facts.jsonl order."""
    learned = [f for f in facts if f["exposure"] == "learned"]
    b1, b2 = set(), set()
    for st in strata:
        ids = [f["fact_id"] for f in learned if f["stratum"] == st]
        b1.update(ids[0::2])
        b2.update(ids[1::2])
    return {"batch1": [f["fact_id"] for f in learned if f["fact_id"] in b1],
            "batch2": [f["fact_id"] for f in learned if f["fact_id"] in b2]}


def batches(fz, facts):
    """The two batches of the facts against SPLIT_MANIFEST.json batches (lists and sha256; ST12). Returns
    {"batch1": [...], "batch2": [...]}."""
    got = split_batches(facts, tuple(fz.data_manifest["facts"]["strata"]))
    b = fz.split_manifest["batches"]
    for name in ("batch1", "batch2"):
        sha = FZ.sha256_hex(FZ.canonical_bytes(got[name]))
        if got[name] != b[name] or sha != b["%s_sha256" % name]:
            raise ST12Error("%s: the split of the facts (sha256 %s) differs from SPLIT_MANIFEST.json batches" % (name, sha))
        if len(got[name]) != b["count_per_batch"]:
            raise ST12Error("%s has %d facts, the manifest says %d" % (name, len(got[name]), b["count_per_batch"]))
    return got


def batch_rows(train_F, batch_ids):
    """Protocol 2.3: batch b's training sentences = the train_F rows whose fact is in batch b, in train_F order; the
    index in the returned list is the stream row number of protocol 5.3."""
    ids = set(batch_ids)
    return [r for r in train_F if r["fact_id"] in ids]


# ------------------------------------------------------------------------------------------- all files (2.4)

def _checked(fz, name, rows):
    """ST12 as soon as a generated file exists: its canonical sha256 against the reference hash. Returns the bytes."""
    blob = FZ.canonical_bytes(rows) if name.endswith(".json") else FZ.jsonl_bytes(rows)
    fz.check_generated(name, FZ.sha256_hex(blob))
    return blob


def _content(stated, rows, what):
    got = FZ.sha256_hex(FZ.canonical_bytes(rows))
    if got != stated:
        raise ST12Error("%s: canonical sha256 %s, frozen value %s" % (what, got, stated))
    return got


def generate(fz, inputs_dir, skip=()):
    """Build the 7 non-TEST files of protocol 2.4 and the 3 auxiliary files in memory, checking every frozen hash as
    soon as its content exists (ST12). `skip`: check_inputs (smoke only). Returns ({file name: bytes}, info)."""
    v1b = fz.v1b
    p, dp = params(fz), DD.damage_params(v1b)
    libraries, lock = FZ.check_library_versions(v1b.data_manifest)
    paths, input_hashes = check_inputs(v1b, p, dp, inputs_dir, skip)
    tok = load_qwen_tokenizer(p, paths)
    letters = DD.check_letter_tokens(dp, tok)
    dm = fz.data_manifest
    files = {}
    anchor = build_anchor(p, tok, paths["anchor_parquet"])
    anchor_texts = [r["text"] for r in anchor]
    _content(dm["anchor_text"]["decoded_texts_canonical_sha256"], anchor_texts, "anchor texts")
    v1b.check_content("anchor_texts", FZ.sha256_hex(FZ.canonical_bytes(anchor_texts)))
    files["anchor_text.jsonl"] = _checked(fz, "anchor_text.jsonl", anchor)
    pre = dm["name_generation"]["preseed"]
    pilot, pilot_log = NM.NameGenerator(p.pilot_names, tok, anchor_texts).build()
    _content(pre["pilot_facts_canonical_sha256"], pilot, "Pilot facts (pre-seed)")
    v1, v1_log = NM.NameGenerator(p.v1_names, tok, anchor_texts).build(preseed=NM.strings_of(pilot))
    _content(pre["v1_facts_canonical_sha256"], v1, "V1 facts (pre-seed)")
    preseed = NM.strings_of(pilot) + NM.strings_of(v1)
    facts, name_log = NM.NameGenerator(p.names, tok, anchor_texts).build(preseed=preseed)
    _content(dm["facts_canonical_sha256"], facts, "E2 facts")
    files["facts.jsonl"] = _checked(fz, "facts.jsonl", facts)
    split = batches(fz, facts)
    tpl = templates_by(v1b)
    train_F = build_train_F(tpl, facts)
    files["train_F.jsonl"] = _checked(fz, "train_F.jsonl", train_F)
    dev_qa = build_dev_qa(p, tpl, facts)
    files["dev_qa.jsonl"] = _checked(fz, "dev_qa.jsonl", dev_qa)
    cands = build_candidates(p, facts)
    files["candidates.json"] = _checked(fz, "candidates.json", cands)
    check_exposure(facts, cands, {"train_F": train_F})
    v1_strings = NM.strings_of(v1)
    ptok = load_parcae_tokenizer(paths)
    general, d1_info = DD.build_d1_dev(dp, tok, ptok, paths["eval_sets"], anchor, v1_strings)
    files["general_dev.jsonl"] = _checked(fz, "general_dev.jsonl", general)
    v1_d2, _ = DD.build_d2_dev(dp, paths["d2_dev_source"], anchor, v1_strings)
    v1b.check_generated("d2_dev.jsonl", FZ.sha256_hex(FZ.jsonl_bytes(v1_d2)))
    d2_dev, d2_info = DE.build_d2_dev(fz, dp, paths["d2_dev_source"], anchor, NM.strings_of(facts), v1_d2)
    files["d2_dev.jsonl"] = _checked(fz, "d2_dev.jsonl", d2_dev)
    files[PILOT_FACTS_FILE] = FZ.jsonl_bytes(pilot)
    files[V1_FACTS_FILE] = FZ.jsonl_bytes(v1)
    files[V1_D2_DEV_FILE] = FZ.jsonl_bytes(v1_d2)
    files = {name: files[name] for name in OUTPUT_FILES}
    counts = DD.count_rows(paths["eval_sets"])
    info = {"python": platform.python_version(), "libraries": libraries, "lock_named_by_manifest": lock,
            "input_sha256": input_hashes, "d2_letter_ids": letters, "pilot_commit": p.pilot_commit,
            "pilot_name_log": pilot_log, "v1_name_log": v1_log, "name_log": name_log, "preseed_strings": len(preseed),
            "batches": {k: {"facts": len(v), "sha256": FZ.sha256_hex(FZ.canonical_bytes(v))} for k, v in split.items()},
            "d1_dev": d1_info, "d2_dev": d2_info,
            "eval_sets_rows_by_domain_split": {"%s/%s" % k: v for k, v in sorted(counts.items())},
            "rows": {name: (len(json.loads(b)) if name.endswith(".json") else len(FZ.parse_jsonl(b)))
                     for name, b in files.items()}}
    return files, info


def write(files, out_dir):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    present = [n for n in TEST_FILES if (out / n).exists()]
    if present:
        raise ImplementationFail("output directory %s holds TEST files %s; data generation does not touch TEST" % (out, present))
    for name, blob in files.items():
        (out / name).write_bytes(blob)


def file_hashes(data_dir):
    """byte_sha256 and canonical_sha256 of each output file, read back from disk."""
    d = Path(data_dir)
    return {name: {"byte_sha256": FZ.file_sha256(d / name), "canonical_sha256": FZ.canonical_file_sha256(d / name)}
            for name in OUTPUT_FILES}


def check_aux(fz, data_dir):
    """ST12 for the auxiliary files: content hashes of the Pilot and V1 facts (E2 DATA_MANIFEST pre-seed values) and
    the V1 D2 DEV (the v1b reference of d2_dev.jsonl)."""
    d = Path(data_dir)
    pre = fz.data_manifest["name_generation"]["preseed"]
    try:
        out = {"aux:pilot_facts": _content(pre["pilot_facts_canonical_sha256"], FZ.read_jsonl(d / PILOT_FACTS_FILE),
                                           "Pilot facts"),
               "aux:v1_facts": _content(pre["v1_facts_canonical_sha256"], FZ.read_jsonl(d / V1_FACTS_FILE), "V1 facts"),
               "aux:v1_d2_dev": fz.v1b.check_generated("d2_dev.jsonl", FZ.canonical_file_sha256(d / V1_D2_DEV_FILE))}
    except (OSError, ValueError) as e:
        raise ST12Error("cannot read the auxiliary data in %s: %r" % (data_dir, e)) from e
    return out


def verify(fz, inputs_dir, data_dir, skip=()):
    """ST12 at the start of a step: the input files against their frozen file-byte hashes, and the data directory
    against the reference and content hashes. Raises ST12Error on any difference. `skip`: check_inputs (smoke only)."""
    p, dp = params(fz), DD.damage_params(fz.v1b)
    check_inputs(fz.v1b, p, dp, inputs_dir, skip)
    out = fz.check_data_dir(data_dir)
    out.update(check_aux(fz, data_dir))
    return out


def load(data_dir):
    """The non-TEST files and the auxiliary files of a data directory (no TEST file is opened)."""
    d = Path(data_dir)
    out = {name.rsplit(".", 1)[0]: FZ.read_jsonl(d / name) for name in OUTPUT_FILES if name.endswith(".jsonl")}
    out["candidates"] = json.loads((d / "candidates.json").read_text(encoding="utf-8"))
    return out


# --------------------------------------------------------------------------------------------------------- command

def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m metrix_e2b.data")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a1 = sub.add_parser("fetch")
    a1.add_argument("--inputs", required=True)
    a2 = sub.add_parser("generate")
    a2.add_argument("--inputs", required=True)
    a2.add_argument("--out", required=True)
    a3 = sub.add_parser("verify")
    a3.add_argument("--inputs", required=True)
    a3.add_argument("--data", required=True)
    a = ap.parse_args(argv)
    fz = FE.load()
    print("frozen: E2 PROTOCOL_FROZEN %s, freeze commit %s; v1b freeze commit %s (ST12 (2))" % (
        fz.record.version, fz.record.commit, fz.v1b.record.commit))
    if a.cmd == "fetch":
        for key, sha in fetch_inputs(fz, a.inputs).items():
            print("%-28s sha256 %s = frozen" % (key, sha))
    elif a.cmd == "generate":
        files, info = generate(fz, a.inputs)
        write(files, a.out)
        print(json.dumps({k: info[k] for k in ("python", "libraries", "input_sha256", "batches", "d1_dev", "d2_dev",
                                               "rows")}, sort_keys=True))
        for key, sha in verify(fz, a.inputs, a.out).items():
            print("frozen %-24s %s = reference (read back from %s)" % (key, sha, a.out))
    else:
        for key, sha in verify(fz, a.inputs, a.data).items():
            print("frozen %-24s %s = reference" % (key, sha))
    print("RESULT: PASS")
    sys.exit(0)


if __name__ == "__main__":
    run_guarded(main)
