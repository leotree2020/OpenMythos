# ib_r2_0: the review object of round 2 and item 4 of the round-2 instruction (data-auditor, E1-V1 IMPLEMENTATION
# stage B, first work commit, round 2).
#  1. HEAD, index = tree 08ecca00 entry by entry (git ls-files -s vs git ls-tree -r; nothing is written), no unstaged
#     change of a tracked file.
#  2. review_fixes_round2.diff = git diff <round-1 tree> <round-2 tree> byte for byte; changed paths.
#  3. the five frozen files in the round-2 tree = the freeze blobs = PROTOCOL_FROZEN.
#  4. the three case files (inputs of round-1 items 1-3) have the same blob in both trees and in the working tree, and
#     the sha256 printed in round 1 (ib_0_inputs.txt section 5).
#  5. blobs of the modules read in this round, same / changed between the trees.
#  6. the round-1 audit scripts and stdout are unchanged since round 1 (sha256 of ib_run_log.txt).
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ib_r2_lib as L  # noqa: E402

check = L.Checker()

L.out("== 1. review object")
head = L.git("rev-parse", "HEAD").decode().strip()
branch = L.git("rev-parse", "--abbrev-ref", "HEAD").decode().strip()
L.out("HEAD", head, "branch", branch)
check(head == L.HEAD and branch == "metrix-e1-v1-protocol-v1", "HEAD = %s on metrix-e1-v1-protocol-v1" % L.HEAD)
tree_entries = sorted(" ".join(x.split()[2:]) for x in L.git("ls-tree", "-r", L.TREE_R2).decode().splitlines())
index_entries = sorted(x.split()[1] + " " + x.split("\t", 1)[1] for x in L.git("ls-files", "-s").decode().splitlines())
check(tree_entries == index_entries, "index (git ls-files -s) equals tree %s entry by entry (%d entries)" % (L.TREE_R2, len(tree_entries)))
unstaged = L.git("diff", "--name-only").decode().split()
check(not unstaged, "no unstaged change of a tracked file (git diff --name-only empty)")

L.out("== 2. the round-2 change set")
rel = L.P + "reviews/tree-%s/review_fixes_round2.diff" % L.TREE_R2
diff_file = open(os.path.join(L.REPO, rel), "rb").read()
diff_git = L.git("diff", L.TREE_R1, L.TREE_R2)
L.out("%s: %d bytes, sha256 %s" % (rel, len(diff_file), L.sha(diff_file)))
L.out("git diff %s %s: %d bytes, sha256 %s" % (L.TREE_R1, L.TREE_R2, len(diff_git), L.sha(diff_git)))
check(diff_file == diff_git, "review_fixes_round2.diff = git diff of the two trees, byte for byte")
ns = L.git("diff", "--name-status", L.TREE_R1, L.TREE_R2).decode().splitlines()
for line in ns:
    L.out("  " + line)
check(all(line.split("\t", 1)[1].startswith(L.P) for line in ns), "every changed path is under metrix/e1-v1/ (%d paths)" % len(ns))
changed = {line.split("\t", 1)[1] for line in ns}
code_changed = sorted(p for p in changed if p.startswith(L.P + "src/") or p.startswith(L.P + "tests/"))
L.out("changed code paths:", code_changed)
check(code_changed == [L.SRC + "interpretations.py", L.SRC + "iso.py", L.SRC + "train.py", L.TESTS + "test_st12.py",
                       L.TESTS + "test_train.py"], "the code changes are exactly interpretations.py, iso.py, train.py, test_st12.py, test_train.py")

L.out("== 3. frozen files")
pf = L.blob(L.TREE_R2, L.P + "PROTOCOL_FROZEN").decode("utf-8")
check(("`%s`" % L.FREEZE) in pf, "PROTOCOL_FROZEN (round-2 tree) names the freeze commit %s" % L.FREEZE)
for name in L.FROZEN_FILES:
    fb = L.blob(L.FREEZE, L.P + name)
    tb = L.blob(L.TREE_R2, L.P + name)
    listed = re.search(r"([0-9a-f]{64})  metrix/e1-v1/%s" % re.escape(name), pf)
    check(listed and listed.group(1) == L.sha(fb) and tb == fb,
          "%-24s round-2 tree blob = freeze blob, sha256 %s = PROTOCOL_FROZEN" % (name, L.sha(fb)))

L.out("== 4. the three case files (inputs of round-1 items 1-3)")
ROUND1_SHA = {"d2_contexts.json": "259d00b36168c873a79cc463e4460c0c5fbee3ce2c2076642f2c1e25ec262fd8",
              "iso_cases.json": "f7575acef6338ad8369cf57881b2c6738b8a759f377a6fa126983c0e05a3852a",
              "bootstrap_cases.json": "d799c6cf8c1e527262cb4b6a577816f01ea86b4f10353efdf6e01ffbaa425c80"}
r1_out = open(os.path.join(L.STDOUT, "ib_0_inputs.txt"), encoding="utf-8").read()
for name, s1 in ROUND1_SHA.items():
    path = L.CASES + name
    b1, b2 = L.blob_id(L.TREE_R1, path), L.blob_id(L.TREE_R2, path)
    wt = open(os.path.join(L.REPO, path), "rb").read()
    s2 = L.sha(L.blob(L.TREE_R2, path))
    L.out("  %-22s blob round 1 %s | blob round 2 %s | sha256 round 2 %s" % (name, b1, b2, s2))
    check(b1 == b2, "%-22s same blob in tree %s and tree %s" % (name, L.TREE_R1[:12], L.TREE_R2[:12]))
    check(s2 == s1 and ("%s sha256 %s" % (name.ljust(22), s1)) in r1_out,
          "%-22s sha256 = the value of round 1 (ib_0_inputs.txt section 5)" % name)
    check(L.sha(wt) == s2, "%-22s working tree bytes = round-2 tree blob" % name)
check(L.blob_id(L.TREE_R1, L.P + "reports/impl/b/cases.py") == L.blob_id(L.TREE_R2, L.P + "reports/impl/b/cases.py"),
      "reports/impl/b/cases.py (the Executor's generator of the case files) has the same blob in both trees")

L.out("== 5. blobs of the modules read in this round")
for f in ["src/metrix_e1v1/train.py", "src/metrix_e1v1/iso.py", "src/metrix_e1v1/interpretations.py",
          "tests/test_train.py", "tests/test_st12.py", "tests/conftest.py", "src/metrix_e1v1/evaluate.py",
          "src/metrix_e1v1/stats.py", "src/metrix_e1v1/contract.py", "src/metrix_e1v1/mode.py",
          "src/metrix_e1v1/gate_d.py", "src/metrix_e1v1/data.py", "src/metrix_e1v1/damage_data.py",
          "src/metrix_e1v1/leakage.py", "src/metrix_e1v1/frozen.py", "src/metrix_e1v1/names.py"]:
    b1, b2 = L.blob_id(L.TREE_R1, L.P + f), L.blob_id(L.TREE_R2, L.P + f)
    L.out("  %-36s %s  round 1 %s  round 2 %s" % (f, "same   " if b1 == b2 else "CHANGED", b1[:12], b2[:12]))

L.out("== 6. round-1 audit files unchanged since round 1 (sha256 listed in stdout/impl_b/ib_run_log.txt)")
log = open(os.path.join(L.STDOUT, "ib_run_log.txt"), encoding="utf-8").read()
listed = re.findall(r"^([0-9a-f]{64})  (metrix/e1-v1/audit/\S+)$", log, re.M)
check(len(listed) == 13, "ib_run_log.txt lists 13 sha256 (6 scripts, 7 outputs)")
for s, p in listed:
    check(L.file_sha(os.path.join(L.REPO, p)) == s, "%-52s sha256 unchanged" % p)

sys.exit(check.result())
