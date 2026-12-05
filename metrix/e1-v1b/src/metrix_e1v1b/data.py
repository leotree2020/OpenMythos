"""Data of METRIX E1-V1, everything except TEST (protocol v1 section 10 step 1).

Protocol v1 section 2 (2.1 facts, 2.2 names, 2.3-2.4 texts and templates, 2.5 candidates, 2.6 S, Y and the anchor
text, 2.7 Pilot disjointness, 2.8 files), section 7.2 (D1 DEV, D2 DEV; damage_data.py), section 13 ST12 (the inputs and
the generated data against the frozen hashes). TEST (test_qa.jsonl, general_test.jsonl, d2_test.jsonl) is not
generated here (section 10 step 10).

Generation order (step 1): anchor text -> Pilot facts (the Pilot rules, interpretation V1-I3) -> V1 facts (the anchor
rule; the accepted set pre-seeded with the 320 Pilot strings) -> train_F, train_S, train_Y, dev_qa, candidates -> D1
DEV, D2 DEV. Every frozen hash is checked as soon as its content exists (ST12). Before generating, the library
versions of protocol section 0 are checked (frozen.check_library_versions, ST8) and every input file against its
frozen file-byte hash (ST12; the D2 TEST parquet and eval_sets.jsonl are only hashed as whole files, protocol 0).

All numbers and strings of the protocol are read from the frozen manifests through metrix_e1v1b.frozen; where the
manifest states a number inside a sentence, the sentence is matched in full and the number taken from it.

Commands (each prints RESULT: PASS / RESULT: FAIL; exit 0 only on PASS):
  python -m metrix_e1v1b.data fetch    --inputs DIR              download the pinned tokenizer files and source files
  python -m metrix_e1v1b.data generate --inputs DIR --out DIR    write the 9 non-TEST files of 2.8 (+ pilot_facts.jsonl)
  python -m metrix_e1v1b.data verify   --inputs DIR --data DIR   ST12 check of the inputs and an existing data directory

Ported from metrix/e1-pilot/src/metrix_e1/data.py (PROVENANCE.md).
"""
import argparse
import json
import platform
import sys
from dataclasses import dataclass
from pathlib import Path

from . import damage_data as DD
from . import frozen as FZ
from . import names as NM
from ._cli import run_guarded
from .errors import ImplementationFail, ST12Error

DATA_FILES = FZ.GENERATED_FILES                       # protocol 2.8, non-TEST
OUTPUT_FILES = DATA_FILES + (FZ.PILOT_FACTS_FILE,)    # + the auxiliary Pilot facts (V1-I3)
TEST_FILES = ("test_qa.jsonl", "general_test.jsonl", "d2_test.jsonl")


@dataclass(frozen=True)
class Params:
    """The section 2 values the generators use besides the names (names.NameParams), from the frozen manifests."""
    names: NM.NameParams         # V1 facts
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
        names=names, pilot_names=pilot, pilot_commit=pilot_commit, candidate_seed=fz.seeds["CANDIDATE_SEED"],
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
    p, dp = params(fz), DD.damage_params(fz)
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


def check_inputs(fz, p, dp, inputs_dir):
    """ST12 range (1) for the input files: the file-byte sha256 of every input of PROTOCOL_FROZEN (tokenizer files,
    parcae tokenizer, anchor parquet, eval_sets.jsonl, the D2 DEV and TEST parquets) and the D2 TEST parquet's
    footer row count against the manifest. Returns ({key: path}, {key: sha256})."""
    paths = input_paths(p, dp, inputs_dir)
    paths["eval_sets"] = fz.repo_root / dp.d1_source
    if sorted(paths) != sorted(FZ.INPUT_KEYS):
        raise ImplementationFail("input layout %s differs from the PROTOCOL_FROZEN inputs %s" % (sorted(paths), sorted(FZ.INPUT_KEYS)))
    hashes = {key: fz.check_file(path, key) for key, path in paths.items()}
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


def build_train_S(p, tpl, facts):
    """2.6 S (Pilot 2.6 detail 4): per cell one generator rng_rule(DATA_SEED, 's-permutation:<relation>:<stratum>');
    each attempt shuffles list(range(n)) once; an attempt with a fixed point is redrawn with the same generator."""
    cells, out, attempts = {}, [], {}
    for f in facts:
        if f["exposure"] == "learned":
            cells.setdefault((f["relation"], f["stratum"]), []).append(f)
    for (rel, st), group in cells.items():          # insertion order = fact order = cell order of 2.2
        r = FZ.rng_rule(p.names.data_seed, "s-permutation:%s:%s" % (rel, st))
        n = 0
        while True:
            perm = list(range(len(group)))
            r.shuffle(perm)
            n += 1
            if all(perm[i] != i for i in range(len(perm))):
                break
        attempts["%s/%s" % (rel, st)] = n
        t = _one_template(tpl, rel, "TRAIN")
        for i, f in enumerate(group):
            g = group[perm[i]]
            out.append({"fact_id": f["fact_id"], "answer_fact_id": g["fact_id"],
                        "text": t["text"].replace("{E}", f["entity"]).replace("{A}", g["answer"])})
    return out, attempts


def build_train_Y(tpl, facts):
    """2.6 Y: per learned fact one Y_ENTITY and one Y_ANSWER sentence, separate sequences, fact order, entity first.
    Rows {"fact_id", "template_id", "kind", "text"}."""
    out = []
    for f in facts:
        if f["exposure"] == "learned":
            for kind in ("Y_ENTITY", "Y_ANSWER"):
                t = _one_template(tpl, f["relation"], kind)
                out.append({"fact_id": f["fact_id"], "template_id": t["template_id"], "kind": kind, "text": fill(t, f)})
    return out


def y_ratio(p, tok, train_F, train_Y):
    """2.6: Y tokens / F tokens over one pass, each sequence = text ids + 1 <|endoftext|> (DATA_MANIFEST.json
    y_ratio.rule). Outside the frozen interval -> IMPLEMENTATION_FAIL. The ratio without the <|endoftext|> of each
    sequence is reported next to it (report only)."""
    def n(rows):
        return sum(len(tok.encode(r["text"], add_special_tokens=False)) for r in rows)
    f_txt, y_txt = n(train_F), n(train_Y)
    f_tok, y_tok = f_txt + len(train_F), y_txt + len(train_Y)
    ratio = y_tok / f_tok
    lo, hi = p.y_ratio_bounds
    if not lo <= ratio <= hi:
        raise ImplementationFail("Y / F token ratio %.4f outside [%s, %s] (F %d, Y %d tokens)" % (ratio, lo, hi, f_tok, y_tok))
    return {"F_tokens": f_tok, "Y_tokens": y_tok, "ratio": ratio, "F_tokens_without_endoftext": f_txt,
            "Y_tokens_without_endoftext": y_txt, "ratio_without_endoftext": y_txt / f_txt, "bounds": [lo, hi]}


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
    each training corpus of F (= L, A), S and Y; every candidate of an unread fact occurs zero times. A violation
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


# ------------------------------------------------------------------------------------------------ all files (2.8)

def _checked(fz, name, blob):
    """ST12 as soon as a generated file exists: its canonical SHA-256 against the reference hash."""
    rows = FZ.parse_jsonl(blob) if name.endswith(".jsonl") else json.loads(blob)
    canon = FZ.jsonl_bytes(rows) if name.endswith(".jsonl") else FZ.canonical_bytes(rows)
    fz.check_generated(name, FZ.sha256_hex(canon))
    return blob


def generate(fz, inputs_dir):
    """Build the 9 non-TEST files of 2.8 and the auxiliary Pilot facts in memory, checking every frozen hash as soon
    as its content exists (ST12). Returns ({file name: bytes}, info). Files are written in canonical form, so their
    byte_sha256 equals their canonical_sha256."""
    p, dp = params(fz), DD.damage_params(fz)
    libraries, lock = FZ.check_library_versions(fz.data_manifest)
    paths, input_hashes = check_inputs(fz, p, dp, inputs_dir)
    tok = load_qwen_tokenizer(p, paths)
    letters = DD.check_letter_tokens(dp, tok)
    files = {}
    anchor = build_anchor(p, tok, paths["anchor_parquet"])
    anchor_texts = [r["text"] for r in anchor]
    fz.check_content("anchor_texts", FZ.sha256_hex(FZ.canonical_bytes(anchor_texts)))
    files["anchor_text.jsonl"] = _checked(fz, "anchor_text.jsonl", FZ.jsonl_bytes(anchor))
    pilot, pilot_log = NM.NameGenerator(p.pilot_names, tok, anchor_texts).build()
    fz.check_content("pilot_facts", FZ.sha256_hex(FZ.canonical_bytes(pilot)))
    facts, name_log = NM.NameGenerator(p.names, tok, anchor_texts).build(preseed=NM.strings_of(pilot))
    fz.check_content("facts", FZ.sha256_hex(FZ.canonical_bytes(facts)))
    files["facts.jsonl"] = _checked(fz, "facts.jsonl", FZ.jsonl_bytes(facts))
    tpl = templates_by(fz)
    train_F = build_train_F(tpl, facts)
    files["train_F.jsonl"] = _checked(fz, "train_F.jsonl", FZ.jsonl_bytes(train_F))
    train_S, s_attempts = build_train_S(p, tpl, facts)
    files["train_S.jsonl"] = _checked(fz, "train_S.jsonl", FZ.jsonl_bytes(train_S))
    train_Y = build_train_Y(tpl, facts)
    files["train_Y.jsonl"] = _checked(fz, "train_Y.jsonl", FZ.jsonl_bytes(train_Y))
    ratio = y_ratio(p, tok, train_F, train_Y)
    dev_qa = build_dev_qa(p, tpl, facts)
    files["dev_qa.jsonl"] = _checked(fz, "dev_qa.jsonl", FZ.jsonl_bytes(dev_qa))
    cands = build_candidates(p, facts)
    files["candidates.json"] = _checked(fz, "candidates.json", FZ.canonical_bytes(cands))
    check_exposure(facts, cands, {"train_F": train_F, "train_S": train_S, "train_Y": train_Y})
    v1_strings = NM.strings_of(facts)
    general, d1_info = DD.build_d1_dev(dp, tok, load_parcae_tokenizer(paths), paths["eval_sets"], anchor, v1_strings)
    files["general_dev.jsonl"] = _checked(fz, "general_dev.jsonl", FZ.jsonl_bytes(general))
    d2_dev, d2_info = DD.build_d2_dev(dp, paths["d2_dev_source"], anchor, v1_strings)
    files["d2_dev.jsonl"] = _checked(fz, "d2_dev.jsonl", FZ.jsonl_bytes(d2_dev))
    files[FZ.PILOT_FACTS_FILE] = FZ.jsonl_bytes(pilot)
    files = {name: files[name] for name in OUTPUT_FILES}
    counts = DD.count_rows(paths["eval_sets"])
    info = {"python": platform.python_version(), "libraries": libraries, "lock_named_by_manifest": lock,
            "input_sha256": input_hashes, "d2_letter_ids": letters, "pilot_commit": p.pilot_commit,
            "pilot_name_log": pilot_log, "name_log": name_log, "s_attempts": s_attempts, "y_ratio": ratio,
            "d1_dev": d1_info, "d2_dev": d2_info,
            "eval_sets_rows_by_domain_split": {"%s/%s" % k: v for k, v in sorted(counts.items())},
            "d1_test_rows_after_skip": {d: counts[(d, dp.d1_test_split)] - dp.d1_test_skip for d in dp.d1_domains},
            "d2_test_source_rows_footer": dp.d2_test_rows,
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
    """byte_sha256 and canonical_sha256 (protocol section 0) of each output file, read back from disk."""
    d = Path(data_dir)
    return {name: {"byte_sha256": FZ.file_sha256(d / name), "canonical_sha256": FZ.canonical_file_sha256(d / name)}
            for name in OUTPUT_FILES}


def verify(fz, inputs_dir, data_dir):
    """ST12 at the start of a step (protocol section 13): the input files against their frozen file-byte hashes, and
    the data directory against the reference and content hashes (frozen.Frozen.check_data_dir). Every non-TEST file
    of 2.8 has a reference hash, so no regeneration is needed. Raises ST12Error on any difference."""
    p, dp = params(fz), DD.damage_params(fz)
    check_inputs(fz, p, dp, inputs_dir)
    return fz.check_data_dir(data_dir)


# --------------------------------------------------------------------------------------------------------- command

def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m metrix_e1v1b.data")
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
    fz = FZ.load()
    print("frozen: PROTOCOL_FROZEN %s, freeze commit %s; five frozen files match by git cat-file and in the working tree"
          % (fz.record.version, fz.record.commit))
    if a.cmd == "fetch":
        for key, sha in fetch_inputs(fz, a.inputs).items():
            print("%-28s sha256 %s = frozen" % (key, sha))
    elif a.cmd == "generate":
        files, info = generate(fz, a.inputs)
        write(files, a.out)
        print("python %s; libraries %s (protocol section 0: torch, transformers of %s)" % (
            info["python"], json.dumps(info["libraries"]), info["lock_named_by_manifest"]))
        for key, sha in info["input_sha256"].items():
            print("input %-26s sha256 %s = PROTOCOL_FROZEN" % (key, sha))
        print("D2 TEST source rows (parquet footer only): %d" % info["d2_test_source_rows_footer"])
        print("D2 letter token ids:", json.dumps(info["d2_letter_ids"]))
        print("Pilot facts regenerated from the Pilot freeze commit %s; draws per cell: %s" % (
            info["pilot_commit"], json.dumps(info["pilot_name_log"])))
        print("V1 name generation per cell:", json.dumps(info["name_log"]))
        print("S derangement attempts per cell:", json.dumps(info["s_attempts"]))
        yr = info["y_ratio"]
        print("Y / F token ratio: F %(F_tokens)d, Y %(Y_tokens)d, ratio %(ratio).4f" % yr)
        print("Y / F token ratio without <|endoftext|> (report only): F %(F_tokens_without_endoftext)d, Y "
              "%(Y_tokens_without_endoftext)d, ratio %(ratio_without_endoftext).4f" % yr)
        print("eval_sets.jsonl rows by domain/split (row prefix only):", json.dumps(info["eval_sets_rows_by_domain_split"]))
        print("D1 DEV: rows decoded and parsed %(parsed_rows)d; kept %(kept)s; excluded %(excluded)s" % info["d1_dev"])
        print("D1 TEST rows available per domain after the skip (row-prefix counts only):", json.dumps(info["d1_test_rows_after_skip"]))
        print("D2 DEV: items %(items)d; rows visited %(rows_visited)d; excluded %(excluded)s" % info["d2_dev"])
        for name, h in file_hashes(a.out).items():
            print("%-18s rows %4d  byte_sha256 %s  canonical_sha256 %s" % (name, info["rows"][name], h["byte_sha256"], h["canonical_sha256"]))
        for key, sha in fz.check_data_dir(a.out).items():
            print("frozen %-24s %s = PROTOCOL_FROZEN (read back from %s)" % (key, sha, a.out))
    else:
        for key, sha in verify(fz, a.inputs, a.data).items():
            print("frozen %-24s %s = PROTOCOL_FROZEN" % (key, sha))
    print("RESULT: PASS")
    sys.exit(0)


if __name__ == "__main__":
    run_guarded(main)
