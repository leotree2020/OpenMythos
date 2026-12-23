# ib_w2_0: the review object. The git index tree must be 3b02b42f..., HEAD 31e6595b...; the working-tree bytes of the
# files this audit reads (the three case files, the source and test files of the second work commit, the four frozen
# JSON files and the protocol) must equal the blobs of the review tree, and the frozen files must equal the freeze
# commit's bytes and the sha256 values written in PROTOCOL_FROZEN.
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ib_w2_lib as L  # noqa: E402

c = L.Checker()
L.out("== review object")
head = L.git("rev-parse", "HEAD").decode().strip()
tree = L.git("write-tree").decode().strip()
branch = L.git("rev-parse", "--abbrev-ref", "HEAD").decode().strip()
L.out("HEAD", head, "| branch", branch, "| git write-tree", tree)
c(head == L.HEAD, "HEAD = %s" % L.HEAD)
c(tree == L.TREE, "index tree = %s" % L.TREE)
c(branch == "metrix-e1-v1-protocol-v1", "branch metrix-e1-v1-protocol-v1")

L.out("== working tree bytes = review-tree blobs (files read by ib_w2_1..4)")
paths = L.tree_paths(L.TREE, L.CASES2) + L.tree_paths(L.TREE, L.SRC) + L.tree_paths(L.TREE, L.TESTS)
paths = [p for p in paths if p.endswith((".py", ".json"))]
same = 0
for p in paths:
    b = L.blob(L.TREE, p)
    with open(os.path.join(L.REPO, p), "rb") as f:
        w = f.read()
    if b == w:
        same += 1
    else:
        L.out("  DIFFERS:", p)
L.out("files compared: %d, identical: %d" % (len(paths), same))
c(same == len(paths) and len(paths) > 0, "every case / src / test file in the working tree equals its review-tree blob")

L.out("== frozen files (freeze commit %s) and PROTOCOL_FROZEN" % L.FREEZE)
pf = L.blob(L.TREE, L.P + "PROTOCOL_FROZEN").decode("utf-8")
listed = dict((m.group(2), m.group(1)) for m in re.finditer(r"^([0-9a-f]{64})  (metrix/e1-v1/\S+)$", pf, re.M))
c(L.FREEZE in pf, "PROTOCOL_FROZEN names the freeze commit %s" % L.FREEZE)
for name in L.FROZEN_FILES:
    p = L.P + name
    fb = L.blob(L.FREEZE, p)
    tb = L.blob(L.TREE, p)
    with open(os.path.join(L.REPO, p), "rb") as f:
        wb = f.read()
    L.out("  %-26s freeze %s  tree %s  work %s  PROTOCOL_FROZEN %s" % (name, L.sha(fb)[:16], L.sha(tb)[:16], L.sha(wb)[:16],
                                                                      listed.get(p, "-")[:16]))
    c(fb == tb == wb and L.sha(fb) == listed.get(p), "%s: freeze = review tree = working tree = PROTOCOL_FROZEN sha256" % name)

L.out("== the review diff file covers the staged changes")
diff_path = os.path.join(L.V1, "reviews", "tree-%s" % L.TREE, "review_input_round1.diff")
with open(diff_path, "rb") as f:
    diff = f.read()
staged = L.git("diff", "--cached", "--binary", "--full-index").decode("utf-8", "replace")
staged_names = L.git("diff", "--cached", "--name-only").decode().split()
diff_names = re.findall(r"^diff --git a/(\S+) b/", diff.decode("utf-8", "replace"), re.M)
L.out("staged paths %d; paths in review_input_round1.diff %d" % (len(staged_names), len(diff_names)))
c(sorted(staged_names) == sorted(diff_names), "review_input_round1.diff lists exactly the staged paths")
sys.exit(c.result())
