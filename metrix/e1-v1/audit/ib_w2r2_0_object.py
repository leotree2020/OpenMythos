# ib_w2r2_0: the review object of round 2. HEAD 31e6595b..., git index tree 884f7d8b...; working tree = index for the
# files read here; review_fixes_round2.diff = git diff <round-1 tree> <round-2 tree> byte for byte; the frozen files
# equal the freeze commit and PROTOCOL_FROZEN; the sha256 list in t7_round1_fixes.txt (Part B repeated, the 263-test
# run) equals the blobs of this tree, i.e. the Executor's test run was on the reviewed bytes.
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ib_w2r2_lib as L  # noqa: E402

c = L.Checker()
L.out("== review object")
head = L.git("rev-parse", "HEAD").decode().strip()
tree = L.git("write-tree").decode().strip()
branch = L.git("rev-parse", "--abbrev-ref", "HEAD").decode().strip()
L.out("HEAD", head, "| branch", branch, "| git write-tree", tree)
c(head == L.HEAD, "HEAD = %s" % L.HEAD)
c(tree == L.TREE, "index tree = %s" % L.TREE)
c(branch == "metrix-e1-v1-protocol-v1", "branch metrix-e1-v1-protocol-v1")
unstaged = L.git("diff", "--name-only").decode().split()
L.out("tracked files whose working-tree bytes differ from the index:", unstaged or "none")
c(not unstaged, "working tree = index for every tracked file")

L.out("== working-tree bytes = review-tree blobs (src, tests, cases2)")
paths = L.tree_paths(L.TREE, L.SRC) + L.tree_paths(L.TREE, L.TESTS) + L.tree_paths(L.TREE, L.CASES2)
paths = [p for p in paths if p.endswith((".py", ".json"))]
same = sum(1 for p in paths if L.blob(L.TREE, p) == L.work_bytes(p))
L.out("files compared: %d, identical: %d" % (len(paths), same))
c(same == len(paths) > 0, "every src / test / cases2 file of the review tree equals the working tree")

L.out("== review_fixes_round2.diff = git diff %s %s" % (L.TREE_R1[:12], L.TREE[:12]))
fixes = L.work_bytes(L.REVIEW_DIR + "review_fixes_round2.diff")
mine = L.git("diff", L.TREE_R1, L.TREE)
L.out("review_fixes_round2.diff sha256 %s, %d bytes; recomputed sha256 %s, %d bytes" % (
    L.sha(fixes), len(fixes), L.sha(mine), len(mine)))
c(fixes == mine, "review_fixes_round2.diff is byte-identical to the recomputed tree diff")
changed = L.git("diff", "--name-only", L.TREE_R1, L.TREE).decode().split()
L.out("paths changed between the round-1 and round-2 trees (%d):" % len(changed))
for p in changed:
    L.out("  ", p)
c(not [p for p in changed if not p.startswith(L.P)], "every changed path is under metrix/e1-v1/")
c(not [p for p in changed if p.startswith(L.P + "audit/")], "no audit/ path in the review tree diff")

L.out("== review_input_round2.diff lists exactly the staged paths (HEAD -> index)")
inp = L.work_bytes(L.REVIEW_DIR + "review_input_round2.diff").decode("utf-8", "replace")
in_names = re.findall(r"^diff --git a/(\S+) b/", inp, re.M)
staged = L.git("diff", "--cached", "--name-only").decode().split()
L.out("staged paths %d; paths in review_input_round2.diff %d" % (len(staged), len(in_names)))
c(sorted(staged) == sorted(in_names), "review_input_round2.diff lists exactly the staged paths")

L.out("== frozen files (freeze commit %s) and PROTOCOL_FROZEN" % L.FREEZE)
pf = L.blob(L.TREE, L.P + "PROTOCOL_FROZEN").decode("utf-8")
listed = dict((m.group(2), m.group(1)) for m in re.finditer(r"^([0-9a-f]{64})  (metrix/e1-v1/\S+)$", pf, re.M))
c(L.FREEZE in pf, "PROTOCOL_FROZEN names the freeze commit")
for name in L.FROZEN_FILES:
    p = L.P + name
    fb, tb, wb = L.blob(L.FREEZE, p), L.blob(L.TREE, p), L.work_bytes(p)
    c(fb == tb == wb and L.sha(fb) == listed.get(p), "%-26s freeze = review tree = working tree = PROTOCOL_FROZEN %s"
      % (name, L.sha(fb)[:16]))

L.out("== the Executor's 263-test run (t7_round1_fixes.txt, Part B repeated) was on these bytes")
t7 = L.blob(L.TREE, L.P + "reports/impl/b/t7_round1_fixes.txt").decode("utf-8")
rep = t7.split("## Part B, repeated", 1)[1].split("## Part D", 1)[0]
listed_t7 = dict((m.group(2), m.group(1)) for m in re.finditer(r"^([0-9a-f]{64})  (metrix/e1-v1/\S+\.py)$", rep, re.M))
tree_py = [p for p in L.tree_paths(L.TREE, L.P + "src") + L.tree_paths(L.TREE, L.TESTS) if p.endswith(".py")]
bad = [p for p in tree_py if listed_t7.get(p) != L.sha(L.blob(L.TREE, p))]
extra = sorted(set(listed_t7) - set(tree_py))
L.out("t7 lists %d .py files; review tree has %d .py files under src/ and tests/; mismatches %s; extra %s" % (
    len(listed_t7), len(tree_py), bad or "none", extra or "none"))
c(not bad and not extra, "every src / tests .py sha256 in t7 Part B (repeated) equals the review-tree blob")
summ = re.findall(r"^=+ (\d+) passed in [^=]+=+$", rep, re.M)
L.out("t7 Part B (repeated) summary line(s):", summ)
c(summ == ["263"], "t7 Part B (repeated): 263 passed, no failure or error line")
c("96 errors" in t7.split("## Part B, repeated", 1)[0], "t7 keeps the first Part B run (96 errors, no METRIX_INPUTS_DIR) "
  "unedited, as its note says (reported, not hidden)")
sys.exit(c.result())
