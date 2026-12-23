"""Part A (Task Order part 1 item 2a; protocol v1b section 13 ST12 (2)): the five v1b frozen files read from the freeze
commit cad9de8 and the v1 protocol from the v1 freeze commit 9a19e70 with git cat-file; raw-byte sha256 against the
working tree, the audited tree and PROTOCOL_FROZEN; then a static reading of src/metrix_e1v1b/frozen.py (audited tree)
to confirm that it checks exactly these six files from these two commits (code positions listed).
data-auditor; independent; standard library only."""
import json
import os
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from da_impl_wc1_r1_lib import (ROOT, TREE, FREEZE, V1_FREEZE, V1B, git_blob, git_text, sha, header, Tally,  # noqa: E402
                                clone_dirs, repo_json)

header("da_impl_wc1_r1_a_frozen.py")
T = Tally()
FIVE = [V1B + "/METRIX_E1V1B_PROTOCOL.md", V1B + "/DATA_MANIFEST.json", V1B + "/SPLIT_MANIFEST.json",
        V1B + "/DAMAGE_MANIFEST.json", V1B + "/TARGET_SPACE.json"]
V1P = "metrix/e1-v1/METRIX_E1V1_PROTOCOL.md"

print("== A1. commits")
for c in (FREEZE, V1_FREEZE):
    typ = os_t = __import__("subprocess").run(["git", "-C", ROOT, "cat-file", "-t", c], capture_output=True).stdout.decode().strip()
    T.eq("git cat-file -t %s" % c, typ, "commit")
print()

print("== A2. PROTOCOL_FROZEN (working tree; and the audited tree's copy)")
pf_wt = open(os.path.join(ROOT, V1B, "PROTOCOL_FROZEN"), "rb").read()
pf_tree = git_blob(TREE, V1B + "/PROTOCOL_FROZEN")
T.eq("PROTOCOL_FROZEN working tree == audited tree blob", pf_wt == pf_tree, True)
print("  PROTOCOL_FROZEN sha256 %s" % sha(pf_wt))
pf = pf_wt.decode("utf-8")
lines = pf.split("\n")
listed = {}
for ln in lines:
    m = re.fullmatch(r"([0-9a-f]{64})  (metrix/\S+)", ln)
    if m:
        listed.setdefault(m.group(2), []).append(m.group(1))
print("  hash lines in PROTOCOL_FROZEN:")
for p, v in listed.items():
    print("    %s  %s" % (" ".join(v), p))
T.eq("PROTOCOL_FROZEN hash-line paths == the five v1b files + the v1 protocol", sorted(listed), sorted(FIVE + [V1P]))
T.true("each listed once", all(len(v) == 1 for v in listed.values()))
fc = re.findall(r"\| 冻结提交\(完整 hash\) \| `([0-9a-f]{40})` \|", pf)
T.eq("PROTOCOL_FROZEN freeze commit row", fc, [FREEZE])
v1c = sorted(set(re.findall(r"v1 冻结提交 `([0-9a-f]{40})`", pf)))
T.eq("PROTOCOL_FROZEN v1 freeze commit", v1c, [V1_FREEZE])
print()

print("== A3. raw-byte sha256: freeze-commit blob vs PROTOCOL_FROZEN vs working tree vs audited tree")
for p in FIVE:
    b = git_blob(FREEZE, p)
    wt = open(os.path.join(ROOT, p), "rb").read()
    tr = git_blob(TREE, p)
    print("  %s" % p)
    print("    git cat-file blob %s:%s | sha256 = %s" % (FREEZE[:8], p, sha(b)))
    T.eq("    vs PROTOCOL_FROZEN", sha(b), listed[p][0])
    T.eq("    working tree bytes == freeze blob (sha256 %s)" % sha(wt), wt == b, True)
    T.eq("    audited tree %s blob == freeze blob" % TREE[:8], tr == b, True)
b = git_blob(V1_FREEZE, V1P)
wt = open(os.path.join(ROOT, V1P), "rb").read()
print("  %s" % V1P)
print("    git cat-file blob %s:%s | sha256 = %s" % (V1_FREEZE[:8], V1P, sha(b)))
T.eq("    vs PROTOCOL_FROZEN", sha(b), listed[V1P][0])
T.eq("    working tree bytes == v1 freeze blob (sha256 %s)" % sha(wt), wt == b, True)
T.eq("    audited tree blob == v1 freeze blob", git_blob(TREE, V1P) == b, True)
print()

print("== A4. the three copied JSON == the v1 files at the v1 freeze commit; TARGET_SPACE origin.revised_protocol")
for n in ("DATA_MANIFEST.json", "SPLIT_MANIFEST.json", "DAMAGE_MANIFEST.json"):
    T.eq("  %s (v1b freeze) == metrix/e1-v1/%s (v1 freeze), sha256 %s" % (n, n, sha(git_blob(FREEZE, V1B + "/" + n))),
         git_blob(FREEZE, V1B + "/" + n) == git_blob(V1_FREEZE, "metrix/e1-v1/" + n), True, width=110)
ts = json.loads(git_blob(FREEZE, V1B + "/TARGET_SPACE.json"))
T.eq("  TARGET_SPACE origin.revised_protocol", ts["origin"]["revised_protocol"],
     "%s, frozen commit %s, sha256 %s" % (V1P, V1_FREEZE, sha(git_blob(V1_FREEZE, V1P))), width=50)
T.eq("  TARGET_SPACE version / status", (ts["version"], ts["status"]), ("v1b", "PROTOCOL_FROZEN"), width=50)
print()

print("== A5. the smoke run read the same frozen files (smoke step 1 record, environment.protocol_frozen)")
d = clone_dirs()
for repo, path in ((d["smoke"], V1B + "/results/step1_record.json"), (d["trial"], V1B + "/gpu_trial/trial_record.json")):
    rec = repo_json(repo, path)
    env = rec["environment"]["protocol_frozen"]
    T.eq("  %s: commit" % path.split("/")[-1], env["commit"], FREEZE, width=50)
    T.eq("  %s: file_sha256 (5 files)" % path.split("/")[-1], env["file_sha256"], {p: listed[p][0] for p in FIVE},
         width=50)
    T.eq("  %s: PROTOCOL_FROZEN_sha256" % path.split("/")[-1], env["PROTOCOL_FROZEN_sha256"], sha(pf_wt), width=50)
for name, repo in sorted(d.items()):
    for p in FIVE:
        T.eq("  smoke repo %s HEAD:%s == freeze blob" % (name, p.split("/")[-1]),
             git_blob("HEAD", p, repo) == git_blob(FREEZE, p), True, width=70)
    T.eq("  smoke repo %s HEAD:PROTOCOL_FROZEN == working tree" % name,
         git_blob("HEAD", V1B + "/PROTOCOL_FROZEN", repo) == pf_wt, True, width=70)
print("  note: the smoke Run loads the frozen files from the main repository (pipeline.py Run.__init__: FZ.load(self.root),")
print("        self.root = the repository root); the smoke repository only receives the records and copies of the files")
print()

print("== A6. static reading of src/metrix_e1v1b/frozen.py in the audited tree (code positions)")
src = git_text(TREE, V1B + "/src/metrix_e1v1b/frozen.py")
sl = src.split("\n")


def where(pattern, expect=None):
    hits = [(i + 1, ln.strip()) for i, ln in enumerate(sl) if re.search(pattern, ln)]
    for i, ln in hits:
        print("    frozen.py:%d  %s" % (i, ln[:150]))
    if expect is not None:
        T.eq("    occurrences of /%s/" % pattern, len(hits), expect, width=90)
    return hits


print("  constants (the six files):")
where(r'^V1B_REL = "metrix/e1-v1b"', 1)
where(r'^V1_REL = "metrix/e1-v1"', 1)
where(r'^PROTOCOL_REL = V1B_REL \+ "/METRIX_E1V1B_PROTOCOL.md"', 1)
where(r'^(DATA|SPLIT|DAMAGE)_MANIFEST_REL = V1B_REL \+ "/(DATA|SPLIT|DAMAGE)_MANIFEST.json"', 3)
where(r'^TARGET_SPACE_REL = V1B_REL \+ "/TARGET_SPACE.json"', 1)
where(r'^FROZEN_FILES = \(PROTOCOL_REL, DATA_MANIFEST_REL, SPLIT_MANIFEST_REL, DAMAGE_MANIFEST_REL, TARGET_SPACE_REL\)', 1)
where(r'^V1_PROTOCOL_REL = V1_REL \+ "/METRIX_E1V1_PROTOCOL.md"', 1)
where(r'^PROTOCOL_FROZEN_REL = V1B_REL \+ "/PROTOCOL_FROZEN"', 1)
print("  PROTOCOL_FROZEN parsing (the two commits and the six hashes come from PROTOCOL_FROZEN):")
where(r"冻结提交\\\(完整 hash\\\)", 1)
where(r"if sorted\(files\) != sorted\(FROZEN_FILES\):", 1)
where(r"v1_sha = _one\(v1_protocol", 1)
where(r"v1 冻结提交 `\(\[0-9a-f\]\{40\}\)`", 1)
print("  load(): git cat-file from the two commits, sha256 vs PROTOCOL_FROZEN, byte comparison with the working tree:")
where(r"for rel in FROZEN_FILES:", 2)
where(r"b = git_blob\(root, record\.commit, rel\)", 1)
where(r"if got != record\.file_sha256\[rel\]:", 1)
where(r"v1_blob = git_blob\(root, record\.v1_commit, V1_PROTOCOL_REL\)", 1)
where(r"if sha256_hex\(v1_blob\) != record\.v1_protocol_sha256:", 1)
where(r"_working_tree_equal\(root, rel, blobs\[rel\], record\.commit\)", 1)
where(r"_working_tree_equal\(root, V1_PROTOCOL_REL, v1_blob, record\.v1_commit\)", 1)
where(r"if wt != blob:", 1)
where(r'\["git", "-C", str\(repo_root\), "cat-file", "blob"', 1)
where(r"if _revised_protocol\(ts\) != \(V1_PROTOCOL_REL, record\.v1_commit, record\.v1_protocol_sha256\):", 1)
where(r"git_blob\(root, record\.v1_commit, \"%s/%s\" % \(V1_REL, name\)\) != blobs\[rel\]", 1)
print("  what load() compares (derived from the parsed PROTOCOL_FROZEN of the working tree):")
print("    record.commit    = %s (PROTOCOL_FROZEN row)  == cad9de8: %s" % (fc[0], fc[0] == FREEZE))
print("    record.v1_commit = %s (PROTOCOL_FROZEN)      == 9a19e70: %s" % (v1c[0], v1c[0] == V1_FREEZE))
print("  note: the two commit hashes are not literals of frozen.py; they are read from PROTOCOL_FROZEN (working tree)")
print("        and cross-checked: v1 commit and v1 protocol sha256 against TARGET_SPACE.json origin.revised_protocol at")
print("        the freeze commit; the five sha256 against the blobs of that commit. A PROTOCOL_FROZEN edited to name")
print("        another commit is deliberate tampering (outside the IMPL_C1_RULING scope; MINOR at most).")
# any other commit literal in frozen.py?
lits = sorted(set(re.findall(r"\b[0-9a-f]{40}\b", src)))
print("  40-hex literals in frozen.py: %s" % lits)
T.eq("  frozen.py has no hard-coded commit other than the v1 freeze commit (docstring/regex mentions only)",
     all(x == V1_FREEZE for x in lits), True, width=100)
# who calls load(): every step of the pipeline
pipe = git_text(TREE, V1B + "/src/metrix_e1v1b/pipeline.py")
calls = [(i + 1, ln.strip()) for i, ln in enumerate(pipe.split("\n")) if "FZ.load(" in ln]
print("  pipeline.py calls of FZ.load(): %s" % calls)
T.true("  pipeline.py calls FZ.load()", len(calls) >= 1)
smoke_log = git_text(TREE, V1B + "/reports/impl/wc1_smoke.txt")
n_st12 = len(re.findall(r": ST12 passed", smoke_log))
print("  wc1_smoke.txt lines 'ST12 passed': %d (steps 1, 2, 3, 4, 5, 6, 7, 7a, 8-F, 8-A, 8-L, 9)" % n_st12)
T.eq("  'ST12 passed' before every step of segments 1-7 (12 lines)", n_st12, 12, width=100)

T.summary("PART A")
