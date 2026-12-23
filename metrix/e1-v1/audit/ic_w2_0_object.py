#!/usr/bin/env python3
"""data-auditor, stage C second work commit, round 1: the review object.

Independent of the Executor's code (nothing imported or called from metrix/e1-v1/src or tests). Read-only git
commands. Shows: HEAD, branch, the staged tree (git write-tree writes only an object, the index is unchanged), that the
working tree equals the index for tracked files, that the tree the smoke ran on (t6_smoke.txt: git write-tree
5d0a8585...) differs from the review tree only in the four smoke output files, and that the smoke report committed in
this tree is byte-identical to the one in the drill clone.
"""
import hashlib
import os
import subprocess
import sys

REPO = "/home/user/OpenMythos"
REVIEW_TREE = "c4d8c691ec7c169354f25f673e29fa2de1d716b2"
EXPECTED_HEAD = "5ebe3190afff765aaa8d4a582473095cd8bddc2a"
SMOKE_TREE = "5d0a8585c974531f844ed46bb3f4c64984adfefb"
CLONE = os.path.join(REPO, "metrix/e1-v1/audit/tmp_drill_clone")


def git(*args, cwd=REPO):
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    return r.returncode, r.stdout, r.stderr


def main():
    bad = []
    rc, head, _ = git("rev-parse", "HEAD")
    head = head.strip()
    print("HEAD", head, "expected", EXPECTED_HEAD, "OK" if head == EXPECTED_HEAD else "MISMATCH")
    bad += [] if head == EXPECTED_HEAD else ["HEAD"]
    rc, br, _ = git("branch", "--show-current")
    print("branch", br.strip())
    rc, tree, _ = git("write-tree")
    tree = tree.strip()
    print("staged tree (git write-tree)", tree, "expected", REVIEW_TREE, "OK" if tree == REVIEW_TREE else "MISMATCH")
    bad += [] if tree == REVIEW_TREE else ["tree"]
    rc, _, _ = git("diff", "--quiet")
    print("working tree == index for tracked files:", rc == 0)
    bad += [] if rc == 0 else ["worktree"]
    rc, out, _ = git("diff", "--name-status", SMOKE_TREE, REVIEW_TREE)
    print("diff smoke-run tree %s -> review tree %s:" % (SMOKE_TREE[:8], REVIEW_TREE[:8]))
    print(out.rstrip())
    changed = [ln.split("\t", 1)[1] for ln in out.splitlines() if ln.strip()]
    allowed = {"metrix/e1-v1/reports/impl/c/smoke/smoke_repo.bundle", "metrix/e1-v1/reports/impl/c/smoke/smoke_report.json",
               "metrix/e1-v1/reports/impl/c/t5_wc2_pytest.txt", "metrix/e1-v1/reports/impl/c/t6_smoke.txt"}
    code_changed = [p for p in changed if p not in allowed]
    print("paths other than the 4 smoke outputs that differ:", code_changed)
    bad += ["smoke tree differs in code"] if code_changed else []
    rc, out, _ = git("cat-file", "-p", "%s:metrix/e1-v1/reports/impl/c/smoke/smoke_report.json" % REVIEW_TREE)
    a = hashlib.sha256(out.encode("utf-8")).hexdigest()
    with open(os.path.join(CLONE, "metrix/e1-v1/smoke/smoke_report.json"), "rb") as f:
        b = hashlib.sha256(f.read()).hexdigest()
    print("smoke_report.json sha256 in review tree", a)
    print("smoke_report.json sha256 in drill clone", b, "OK" if a == b else "MISMATCH")
    bad += [] if a == b else ["smoke_report"]
    rc, out, _ = git("rev-parse", "HEAD", cwd=CLONE)
    print("drill clone HEAD", out.strip())
    rc, out, _ = git("remote", "-v", cwd=CLONE)
    print("drill clone remote:", out.splitlines()[0] if out else "")
    rc, out, _ = git("branch", "-a", cwd=CLONE)
    print("drill clone branches:", " | ".join(x.strip() for x in out.splitlines()))
    print("RESULT:", "PASS" if not bad else "FAIL %s" % bad)
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
