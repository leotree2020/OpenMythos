# ic_0: the review object. HEAD, the staged tree (git write-tree; only to read the tree id), working tree = index,
# the changed paths, and the Executor's code diff file compared byte for byte with the auditor's own
# `git diff --cached` of the same paths. Read-only git (GIT_OPTIONAL_LOCKS=0). Standard library only.
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ic_lib as L  # noqa: E402

c = L.Checker()
head = L.git("rev-parse", "HEAD").decode().strip()
branch = L.git("rev-parse", "--abbrev-ref", "HEAD").decode().strip()
tree = L.git("write-tree").decode().strip()
L.out("HEAD %s on %s; git write-tree %s" % (head, branch, tree))
c(head.startswith(L.HEAD_SHORT) and branch == L.BRANCH, "HEAD is %s on %s" % (L.HEAD_SHORT, L.BRANCH))
c(tree == L.TREE, "the staged tree is the review tree %s" % L.TREE)
wt = L.git("diff", "--name-only", check=False).decode().split()
c(wt == [], "working tree = index for tracked files (git diff --name-only empty; %d paths)" % len(wt))
ns = L.git("diff", "--cached", "--name-status", "HEAD").decode().splitlines()
L.out("changed paths HEAD -> staged tree (%d):" % len(ns))
for ln in ns:
    L.out("  " + ln)
c(all(ln.split("\t")[1].startswith("metrix/e1-v1/") for ln in ns), "every change lies under metrix/e1-v1/")
c(not any(ln.split("\t")[1].startswith("metrix/e1-v1/audit/") for ln in ns), "no staged change under audit/")
code_paths = sorted(ln.split("\t")[1] for ln in ns if ln.split("\t")[1].startswith(("metrix/e1-v1/src/", "metrix/e1-v1/tests/"))
                    or ln.split("\t")[1] == "metrix/e1-v1/reports/impl/PROVENANCE.md")
mine = L.git("diff", "--cached", "HEAD", "--", *code_paths)
rv = os.path.join(L.V1, "reviews", "tree-%s" % L.TREE, "review_input_round1_code.diff")
theirs = open(rv, "rb").read()
L.out("auditor's diff of %d paths: %d bytes sha256 %s; Executor's review_input_round1_code.diff: %d bytes sha256 %s" % (
    len(code_paths), len(mine), L.sha(mine), len(theirs), L.sha(theirs)))
c(mine == theirs, "the Executor's code diff is byte-for-byte the staged diff of src/, tests/ and PROVENANCE.md")
listing = open(os.path.join(L.V1, "reviews", "tree-%s" % L.TREE, "tree_round1.txt"), encoding="utf-8").read().split()
ls = L.git("ls-tree", "-r", "--name-only", L.TREE, "--", "metrix/e1-v1/").decode().split()
excl = [p for p in ls if p.startswith(("metrix/e1-v1/reviews/", "metrix/e1-v1/audit/stdout/"))]
L.out("tree_round1.txt: %d paths; ls-tree of the review tree under metrix/e1-v1/: %d paths, of which %d under reviews/ "
      "or audit/stdout/" % (len(listing), len(ls), len(excl)))
c(sorted(listing) == sorted(set(ls) - set(excl)),
  "tree_round1.txt lists exactly the review tree's files under metrix/e1-v1/ other than reviews/ and audit/stdout/")
src_changed = [p for p in code_paths if p.startswith("metrix/e1-v1/src/")]
L.out("source files changed: %s" % [p.rsplit("/", 1)[1] for p in src_changed])
sys.exit(c.result())
