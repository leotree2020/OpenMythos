"""Part B (Task Order part 1 item 2a; protocol section 2; ST12 (1)): canonical sha256 of every non-TEST file the smoke
wrote to <work>/data (and to the two <work>/gpu_trial/data directories), recomputed by the auditor with the
normalization rule of SPLIT_MANIFEST.json / DATA_MANIFEST.json 'hashing', against the frozen reference hashes
(manifest at the freeze commit and PROTOCOL_FROZEN), the smoke step 1 record, and the v1 formal run's
metrix/e1-v1/results/step1_record.json; content hashes (facts, Pilot facts, anchor texts, template set); input files
(file-byte sha256; TEST sources not opened); no TEST file in data/, in the <work> directories or in any commit of the
two smoke repositories.
data-auditor; independent; standard library only. No TEST file is opened, parsed or counted."""
import json
import os
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from da_impl_wc1_r2_lib import (ROOT, TREE, FREEZE, V1B, SMOKE_WORK, TRIAL_WORK, INPUTS, GENERATED, TEST_FILES,  # noqa
                                git_blob, git_text, sha, sha_file, canon, read_jsonl, canonical_sha_of_file, header,
                                Tally, clone_dirs, repo_json, repo_paths_all_commits)

header("da_impl_wc1_r2_b_data.py")
T = Tally()
dm = json.loads(git_blob(FREEZE, V1B + "/DATA_MANIFEST.json"))
sm = json.loads(git_blob(FREEZE, V1B + "/SPLIT_MANIFEST.json"))
dam = json.loads(git_blob(FREEZE, V1B + "/DAMAGE_MANIFEST.json"))
pf = open(os.path.join(ROOT, V1B, "PROTOCOL_FROZEN"), encoding="utf-8").read()

print("== B0. the normalization rule (freeze-commit manifests)")
for name, h in (("DATA_MANIFEST", dm["hashing"]), ("SPLIT_MANIFEST", sm["hashing"])):
    print("  %s hashing.serialization: %s" % (name, h["serialization"]))
    print("  %s hashing.jsonl: %s" % (name, h["jsonl"]))
    print("  %s hashing.canonical_sha256: %s" % (name, h["canonical_sha256"]))
T.eq("serialization rule implemented by the auditor (json.dumps sort_keys, ensure_ascii False, (',', ':'), allow_nan False)",
     dm["hashing"]["serialization"], "json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(',', ':'), allow_nan=False)", width=110)
T.eq("jsonl rule implemented by the auditor", dm["hashing"]["jsonl"], "one canonical object per line, joined by '\\n', one final '\\n'", width=110)
print()

# reference values: the manifest field and the PROTOCOL_FROZEN row (four-column table: label | hash | type | source)
rows = {}
for ln in pf.split("\n"):
    m = re.fullmatch(r"\| (.+?) \| `([0-9a-f]{64})` \| (.+?) \| `([^`]+)` \|", ln)
    if m:
        rows[m.group(4)] = (m.group(1), m.group(2), m.group(3))
ref = {}
print("== B1. reference hashes of the nine generated non-TEST files: DATA_MANIFEST.json files[...] vs PROTOCOL_FROZEN")
for f in GENERATED:
    man = dm["files"][f]["reference_canonical_sha256"]
    src = 'DATA_MANIFEST.json: files["%s"].reference_canonical_sha256' % f
    T.eq("%-18s manifest %s vs PROTOCOL_FROZEN" % (f, man), rows[src][1], man, width=105)
    ref[f] = man
for f in TEST_FILES:
    T.eq("%-18s manifest reference hash (TEST: none)" % f, dm["files"][f]["reference_canonical_sha256"], None, width=105)
print()

v1s1 = json.load(open(os.path.join(ROOT, "metrix/e1-v1/results/step1_record.json"), encoding="utf-8"))
d = clone_dirs()
s1 = repo_json(d["smoke"], V1B + "/results/step1_record.json")
trial_rec = repo_json(d["trial"], V1B + "/gpu_trial/trial_record.json")
smoke_trial_rec = repo_json(d["smoke"], V1B + "/gpu_trial/trial_record.json")

print("== B2. canonical sha256 recomputed by the auditor for the smoke <work>/data and both <work>/gpu_trial/data")
dirs = {"smoke data": SMOKE_WORK + "/data", "smoke gpu_trial/data": SMOKE_WORK + "/gpu_trial/data",
        "trial gpu_trial/data": TRIAL_WORK + "/gpu_trial/data"}
mine = {}
for lab, dd in dirs.items():
    print(" %s = %s" % (lab, dd))
    for f in GENERATED:
        p = os.path.join(dd, f)
        c, b = canonical_sha_of_file(p), sha_file(p)
        mine[(lab, f)] = (c, b)
        T.eq("  %-18s canonical %s (byte %s) vs reference" % (f, c[:16], b[:16]), c, ref[f], width=100)
print()

print("== B3. against the smoke step 1 record (files[...].canonical_sha256 / byte_sha256, content_hashes) and the trial records")
for f in GENERATED:
    c, b = mine[("smoke data", f)]
    T.eq("step1_record files[%s] (canonical, byte)" % f, (c, b),
         (s1["files"][f]["canonical_sha256"], s1["files"][f]["byte_sha256"]), width=80)
    T.eq("step1_record content_hashes[file:%s]" % f, c, s1["content_hashes"]["file:%s" % f], width=80)
for lab, rec in (("trial gpu_trial/data", trial_rec), ("smoke gpu_trial/data", smoke_trial_rec)):
    for f in GENERATED:
        c, b = mine[(lab, f)]
        T.eq("%s record data_hashes.files[%s]" % (lab.split()[0], f), (c, b),
             (rec["data_hashes"]["files"][f]["canonical_sha256"], rec["data_hashes"]["files"][f]["byte_sha256"]), width=80)
print()

print("== B4. against the v1 formal run (metrix/e1-v1/results/step1_record.json files[...]; v1b keeps v1's data)")
for f in GENERATED:
    c, b = mine[("smoke data", f)]
    T.eq("v1 step1_record files[%s] (canonical, byte)" % f, (c, b),
         (v1s1["files"][f]["canonical_sha256"], v1s1["files"][f]["byte_sha256"]), width=80)
extra = sorted(set(v1s1["files"]) - set(GENERATED))
print("  v1 step1_record files not in the nine: %s" % extra)
for f in extra:
    p = os.path.join(SMOKE_WORK, "data", f)
    if os.path.isfile(p):
        T.eq("v1 step1_record files[%s] (canonical) vs smoke data" % f, canonical_sha_of_file(p),
             v1s1["files"][f]["canonical_sha256"], width=80)
print()

print("== B5. content hashes (v1 2.2 comparison method; anchor_text.decoded_texts_hash_rule; template_freeze)")
facts = read_jsonl(SMOKE_WORK + "/data/facts.jsonl")
pilot = read_jsonl(SMOKE_WORK + "/data/pilot_facts.jsonl")
anchor = read_jsonl(SMOKE_WORK + "/data/anchor_text.jsonl")


def norm_t(text):
    t = text.replace("{E}", "<ENTITY>").replace("{A}", "<ANSWER>").lower()
    t = re.sub(r"[^a-z0-9<> ]", " ", t)
    return " ".join(t.split())


hs = []
for t in sm["templates"]:
    n = norm_t(t["text"])
    h = sha(n.encode("utf-8"))
    T.true("template %-18s normalized form and normalized_sha256 reproduce" % t["template_id"],
           n == t["normalized"] and h == t["normalized_sha256"], width=80)
    hs.append(h)
content = {"facts": sha(canon(facts)), "pilot_facts": sha(canon(pilot)),
           "anchor_texts": sha(canon([r["text"] for r in anchor])),
           "template_set": sha("\n".join(sorted(hs)).encode("utf-8"))}
srcs = {"facts": "DATA_MANIFEST.json: name_generation.expected_facts_canonical_sha256",
        "pilot_facts": "DATA_MANIFEST.json: name_generation.preseed.pilot_facts_canonical_sha256",
        "anchor_texts": "DATA_MANIFEST.json: anchor_text.decoded_texts_canonical_sha256",
        "template_set": "SPLIT_MANIFEST.json: template_freeze.template_set_sha256"}
for k, v in content.items():
    T.eq("content %-12s %s vs PROTOCOL_FROZEN" % (k, v[:16]), v, rows[srcs[k]][1], width=80)
    if k != "template_set":
        T.eq("content %-12s vs smoke step1_record content_hashes" % k, v, s1["content_hashes"][k], width=80)
T.eq("templates: 32", len(sm["templates"]), 32, width=80)
T.eq("candidate_mapping_sha256 == candidates.json reference", sm["candidates"]["candidate_mapping_sha256"],
     ref["candidates.json"], width=80)
print()

print("== B6. input files (file-byte sha256; inputs %s; the D2 TEST source parquet is not opened)" % INPUTS)
inp = {"qwen_tokenizer/tokenizer.json": "DATA_MANIFEST.json: model.tokenizer.files_sha256.tokenizer.json",
       "qwen_tokenizer/tokenizer_config.json": "DATA_MANIFEST.json: model.tokenizer.files_sha256.tokenizer_config.json",
       "qwen_tokenizer/vocab.json": "DATA_MANIFEST.json: model.tokenizer.files_sha256.vocab.json",
       "qwen_tokenizer/merges.txt": "DATA_MANIFEST.json: model.tokenizer.files_sha256.merges.txt",
       "anchor_source/data/sample-100BT/train/shard_00000.parquet": "DATA_MANIFEST.json: anchor_text.source",
       "parcae_tokenizer/tokenizer.json": "DAMAGE_MANIFEST.json: d1.decode_tokenizer_json_sha256",
       "d2_source/all/validation-00000-of-00001.parquet": "DAMAGE_MANIFEST.json: d2.datasets.{d2}.dev_source.sha256"}
for rel, src in inp.items():
    src = src.replace("{d2}", dam["d2"]["selected"])
    p = os.path.join(INPUTS, rel)
    T.eq("%-60s" % rel, sha_file(p), rows[src][1], width=60)
print("  D1 source research/mini_mythos/stage1/results/r1/eval_sets.jsonl (file-byte hash only)")
T.eq("eval_sets.jsonl", sha_file(os.path.join(ROOT, "research/mini_mythos/stage1/results/r1/eval_sets.jsonl")),
     rows["DAMAGE_MANIFEST.json: d1.source_file_sha256"][1], width=60)
qm = sorted(os.listdir(INPUTS + "/qwen_model"))
print("  inputs/qwen_model contains %s (no weight file)" % qm)
T.true("no weight file (*.safetensors, *.bin, *.pt) anywhere under inputs",
       not [os.path.join(a, f) for a, _, fs in os.walk(INPUTS) for f in fs
            if f.endswith((".safetensors", ".bin", ".pt", ".pth", ".gguf"))], width=80)
print()

print("== B7. no TEST file: <work>/data, both <work> directories, all commits of both smoke repositories")
lst = sorted(os.listdir(SMOKE_WORK + "/data"))
print("  smoke <work>/data: %s" % lst)
T.eq("smoke <work>/data = the nine + pilot_facts.jsonl + LABEL.txt", sorted(lst),
     sorted(list(GENERATED) + ["pilot_facts.jsonl", "LABEL.txt"]), width=80)
for w in (SMOKE_WORK, TRIAL_WORK):
    allf = [os.path.relpath(os.path.join(a, f), w) for a, _, fs in os.walk(w) for f in fs if "/.git/" not in os.path.join(a, f) + "/"]
    allf = [x for x in allf if "/.git/" not in "/" + x and not x.startswith("smoke_remote/")]
    tf = [x for x in allf if os.path.basename(x) in TEST_FILES or re.search(r"(^|/)(test_qa|general_test|d2_test)", x)]
    print("  %s: %d files (outside .git and the bare remote); TEST data files: %s" % (w, len(allf), tf))
    T.eq("no TEST data file under %s" % w.split("/")[-1], tf, [], width=80)
for name, repo in sorted(d.items()):
    revs, paths = repo_paths_all_commits(repo)
    tf = [p for p in paths if os.path.basename(p) in TEST_FILES]
    testish = [p for p in paths if "test" in p.lower()]
    print("  smoke repository %s: %d commits, %d distinct paths; TEST data files %s" % (name, len(revs), len(paths), tf))
    print("    paths containing 'test' (TEST-stage records of the synthetic smoke stage, not TEST data): %d" % len(testish))
    for p in testish:
        b = git_blob("HEAD", p, repo)
        lab = [x for x in (b"SYNTHETIC", b"SMOKE") if x in b]
        print("      %s  (%d bytes; labels %s)" % (p, len(b), [x.decode() for x in lab]))
        T.true("      %s labelled SYNTHETIC or SMOKE" % p.split("/")[-1], bool(lab), width=70)
    T.eq("no TEST data file in any commit of %s" % name, tf, [], width=80)
    for p in paths:
        if p.endswith(".jsonl"):
            print("    a .jsonl path in the repository: %s" % p)
    T.eq("no .jsonl data file committed in %s" % name, [p for p in paths if p.endswith(".jsonl")], [], width=80)

T.summary("PART B")
