"""Part A (round 2): the scope of the change between the round-1 tree TREE_R1 (4f87f084) and the round-2 tree TREE
(2f0803f3).

A1  `git diff --name-status TREE_R1 TREE` (printed raw) == the instruction's list of changed files (13 entries).
A2  independent of `git diff`: `git ls-tree -r` of both trees, every path compared by blob id (added / removed /
    changed) -> must equal A1.
A3  the five frozen v1b files and the v1 protocol: sha256 of `git cat-file blob` in TREE_R1, TREE and the freeze
    commit (cad9de8e; v1 protocol: 9a19e70e) are equal; the 14 data-related code files of src/metrix_e1v1b/ have the
    same sha256 in TREE_R1 and TREE.
A4  the tested tree 83e4e92f (recorded in wc1_pytest.txt / wc1_smoke.txt / wc1_fix_r1_tests_on_old_code.txt) differs
    from TREE only in the six record files; src/, tests/, run_v1b.py are equal in the two trees (the pytest and
    smoke runs exercised the reviewed code). The sha256 of the four files printed in wc1_fix_r1_tests_on_old_code.txt
    (first: round-1 code + new tests; second: fixed code) equal the blobs of TREE_R1 / TREE.
A5  review_input_r1_to_r2.diff after its one-line header comment == `git diff TREE_R1 TREE` (text form), and the
    file's sha256 == the value in tested_vs_reviewed_tree.txt.
data-auditor; independent (no Executor code imported, called or copied); standard library only. Reads with git
cat-file / ls-tree / diff only (no command that changes the working tree or the index).
"""
import hashlib
import os
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from da_impl_wc1_r2_lib import (ROOT, TREE, TREE_R1, HEAD_COMMIT, FREEZE, V1_FREEZE, V1B, run, git_blob, sha, header, Tally)  # noqa: E402

header("da_impl_wc1_r2_a_scope.py")
T = Tally()
TESTED = "83e4e92fda76e89da1ceead773155be5a30b6941"

print("== A1. $ git diff --name-status %s %s" % (TREE_R1, TREE))
raw = run(["git", "diff", "--name-status", TREE_R1, TREE]).decode()
print(raw.rstrip("\n"))
got = sorted(tuple(ln.split("\t")) for ln in raw.strip().split("\n"))
EXPECTED = sorted([
    ("M", V1B + "/SUBMISSION_NOTE.md"),                                      # (4)
    ("A", V1B + "/reports/impl/wc1_fix_r1_tests_on_old_code.txt"),           # (3)
    ("M", V1B + "/reports/impl/wc1_pytest.txt"),                             # (5)
    ("M", V1B + "/reports/impl/wc1_smoke.txt"),                              # (5)
    ("M", V1B + "/reports/impl/wc1_smoke/gpu_trial_smoke_repo.bundle"),      # (5)
    ("M", V1B + "/reports/impl/wc1_smoke/smoke_repo.bundle"),                # (5)
    ("M", V1B + "/reports/impl/wc1_smoke/smoke_report.json"),                # (5)
    ("M", V1B + "/reports/impl/wc1_submission_note.txt"),                    # (4) the stdout of the note generator
    ("M", V1B + "/src/metrix_e1v1b/interpretations.py"),                     # (3) V1B-I16, V1B-I18
    ("M", V1B + "/src/metrix_e1v1b/pipeline.py"),                            # (2)
    ("M", V1B + "/src/metrix_e1v1b/termination.py"),                         # (1)
    ("M", V1B + "/tests/test_gpu_trial.py"),                                 # (3) new test
    ("M", V1B + "/tests/test_termination.py"),                               # (3) new test
])
print()
T.eq("changed files == the instruction's list (13: items (1)-(5))", got, EXPECTED, width=90)
print()


def ls_tree(tree):
    out = {}
    for ln in run(["git", "ls-tree", "-r", tree]).decode().split("\n"):
        if ln:
            meta, path = ln.split("\t", 1)
            mode, typ, oid = meta.split()
            out[path] = (mode, typ, oid)
    return out


print("== A2. independent: git ls-tree -r of both trees, compared path by path")
a, b = ls_tree(TREE_R1), ls_tree(TREE)
print("  paths: %s %d, %s %d" % (TREE_R1[:8], len(a), TREE[:8], len(b)))
mine = sorted([("A", p) for p in b if p not in a] + [("D", p) for p in a if p not in b]
              + [("M", p) for p in a if p in b and a[p] != b[p]])
for x in mine:
    print("  %s %s" % x)
T.eq("ls-tree comparison == git diff --name-status", mine, got, width=90)
outside = [p for _, p in mine if not p.startswith(V1B + "/")]
T.eq("no change outside metrix/e1-v1b/", outside, [], width=90)
print()

print("== A3. frozen files, the v1 protocol and the data-related code: sha256 of git cat-file blob")
FROZEN5 = ["METRIX_E1V1B_PROTOCOL.md", "DATA_MANIFEST.json", "SPLIT_MANIFEST.json", "DAMAGE_MANIFEST.json",
           "TARGET_SPACE.json"]
for f in FROZEN5:
    p = V1B + "/" + f
    h = [sha(git_blob(t, p)) for t in (FREEZE, TREE_R1, TREE)]
    print("  %-28s freeze %s  r1 %s  r2 %s" % (f, h[0][:16], h[1][:16], h[2][:16]))
    T.eq("    %s: freeze == round-1 tree == round-2 tree" % f, (h[1], h[2]), (h[0], h[0]), width=86)
v1p = "metrix/e1-v1/METRIX_E1V1_PROTOCOL.md"
h = [sha(git_blob(t, v1p)) for t in (V1_FREEZE, TREE_R1, TREE)]
print("  %-28s v1 freeze %s  r1 %s  r2 %s" % ("METRIX_E1V1_PROTOCOL.md", h[0][:16], h[1][:16], h[2][:16]))
T.eq("    v1 protocol: v1 freeze == round-1 tree == round-2 tree", (h[1], h[2]), (h[0], h[0]), width=86)
# PROTOCOL_FROZEN is not in the freeze commit (it names that commit): compared with HEAD instead
pf = [sha(git_blob(t, V1B + "/PROTOCOL_FROZEN")) for t in (HEAD_COMMIT, TREE_R1, TREE)]
print("  %-28s HEAD %s  r1 %s  r2 %s" % ("PROTOCOL_FROZEN", pf[0][:16], pf[1][:16], pf[2][:16]))
T.eq("    PROTOCOL_FROZEN: HEAD == round-1 tree == round-2 tree", (pf[1], pf[2]), (pf[0], pf[0]), width=86)
DATA_CODE = ["data.py", "damage_data.py", "leakage.py", "evaluate.py", "iso.py", "train.py", "stats.py", "gate.py",
             "gate_d.py", "compute.py", "contract.py", "frozen.py", "testgate.py", "test_data.py"]
for f in DATA_CODE:
    p = V1B + "/src/metrix_e1v1b/" + f
    h1, h2 = sha(git_blob(TREE_R1, p)), sha(git_blob(TREE, p))
    T.eq("  src/metrix_e1v1b/%-16s r1 %s  r2 %s" % (f, h1[:16], h2[:16]), h2, h1, width=86)
other = sorted(p for p in b if p.startswith(V1B + "/src/") and p not in [x for _, x in mine]
               and os.path.basename(p) not in DATA_CODE)
print("  the other unchanged src files (not in the 14 above): %d (%s)" % (len(other), ", ".join(
    p[len(V1B) + 5:] for p in other)))
print()

print("== A4. the tested tree %s vs the reviewed tree (pytest / smoke ran on it)" % TESTED)
r = run(["git", "diff", "--name-status", TESTED, TREE]).decode()
print("  $ git diff --name-status %s %s" % (TESTED[:8], TREE[:8]))
print("\n".join("  " + x for x in r.strip().split("\n")))
T.eq("only the six record files differ", sorted(tuple(x.split("\t")) for x in r.strip().split("\n")), sorted([
    ("A", V1B + "/reports/impl/wc1_fix_r1_tests_on_old_code.txt"), ("M", V1B + "/reports/impl/wc1_pytest.txt"),
    ("M", V1B + "/reports/impl/wc1_smoke.txt"), ("M", V1B + "/reports/impl/wc1_smoke/gpu_trial_smoke_repo.bundle"),
    ("M", V1B + "/reports/impl/wc1_smoke/smoke_repo.bundle"), ("M", V1B + "/reports/impl/wc1_smoke/smoke_report.json")]),
    width=90)
c = ls_tree(TESTED)
code = [p for p in b if p.startswith((V1B + "/src/", V1B + "/tests/")) or p == V1B + "/run_v1b.py"]
T.eq("src/, tests/, run_v1b.py: blob ids equal in the tested and the reviewed tree (%d files)" % len(code),
     [p for p in code if c.get(p) != b[p]], [], width=90)
for rec in ("wc1_pytest.txt", "wc1_smoke.txt", "wc1_fix_r1_tests_on_old_code.txt"):
    txt = git_blob(TREE, V1B + "/reports/impl/" + rec).decode()
    m = re.search(r"\$ git write-tree\n([0-9a-f]{40})\n", txt)
    T.eq("%s records write-tree %s" % (rec, TESTED[:8]), m.group(1) if m else None, TESTED, width=90)
txt = git_blob(TREE, V1B + "/reports/impl/wc1_fix_r1_tests_on_old_code.txt").decode()
blocks = re.findall(r"\$ sha256sum [^\n]*\n((?:[0-9a-f]{64}  [^\n]*\n){4})", txt)
names = ["src/metrix_e1v1b/pipeline.py", "src/metrix_e1v1b/termination.py", "tests/test_termination.py",
         "tests/test_gpu_trial.py"]
T.eq("wc1_fix_r1_tests_on_old_code.txt: two sha256 blocks of four files", len(blocks), 2, width=90)
for k, (blk, trees) in enumerate(zip(blocks, ([TREE_R1, TREE_R1, TREE, TREE], [TREE] * 4))):
    rec = {ln.split("  ")[1].split("/metrix/e1-v1b/")[1]: ln.split("  ")[0] for ln in blk.strip().split("\n")}
    for n, t in zip(names, trees):
        T.eq("  block %d: %s == blob of %s" % (k + 1, n, t[:8]), rec[n], sha(git_blob(t, V1B + "/" + n)), width=86)
m = re.findall(r"^(FF|\.\.) +\[100%\]\n|(\d+ failed|\d+ passed) in", txt, re.M)
print("  results recorded: %s" % [x for x in re.findall(r"(\d+ (?:failed|passed)) in [0-9.]+s", txt)])
T.eq("old code: 2 failed; fixed code: 2 passed", re.findall(r"(\d+ (?:failed|passed)) in [0-9.]+s", txt),
     ["2 failed", "2 passed"], width=90)
pyt = git_blob(TREE, V1B + "/reports/impl/wc1_pytest.txt").decode()
print("  wc1_pytest.txt summary: %s" % re.findall(r"\d+ passed[^\n]*", pyt))
T.true("wc1_pytest.txt: '421 passed', no 'failed' / 'error' in a summary line",
       re.search(r"^421 passed in ", pyt, re.M) is not None and not re.search(r"^\d+ (failed|error)", pyt, re.M), width=90)
tests_new = [p for p in ("tests/test_termination.py", "tests/test_gpu_trial.py")]
cnt = {p: len(re.findall(r"^def test_", git_blob(TREE, V1B + "/" + p).decode(), re.M))
       - len(re.findall(r"^def test_", git_blob(TREE_R1, V1B + "/" + p).decode(), re.M)) for p in tests_new}
T.eq("new test functions: +1 in test_termination.py, +1 in test_gpu_trial.py", cnt,
     {"tests/test_termination.py": 1, "tests/test_gpu_trial.py": 1}, width=90)
print()

print("== A5. review_input_r1_to_r2.diff")
df = open(os.path.join(ROOT, V1B, "reviews/tree-2f0803f3c71d/review_input_r1_to_r2.diff"), "rb").read()
mine_diff = run(["git", "diff", TREE_R1, TREE])
tv = open(os.path.join(ROOT, V1B, "reviews/tree-2f0803f3c71d/tested_vs_reviewed_tree.txt"), encoding="utf-8").read()
rec = re.search(r"\n([0-9a-f]{64})  metrix/e1-v1b/reviews/tree-2f0803f3c71d/review_input_r1_to_r2.diff", tv)
print("  file sha256 %s; recorded %s; git diff %s..%s sha256 %s" % (
    sha(df), rec.group(1) if rec else None, TREE_R1[:8], TREE[:8], sha(mine_diff)))
first, rest = df.split(b"\n", 1)
print("  first line of the file (a header comment): %s" % first.decode("utf-8")[:150])
T.true("first line is a '# ' header comment naming both trees", first.startswith(b"# ") and TREE.encode() in first
       and TREE_R1.encode() in first, width=90)
T.eq("the file after its header line == git diff TREE_R1 TREE (bytes)", sha(rest), sha(mine_diff), width=90)
T.eq("sha256 == tested_vs_reviewed_tree.txt", sha(df), rec.group(1) if rec else None, width=90)

T.summary("PART A")
