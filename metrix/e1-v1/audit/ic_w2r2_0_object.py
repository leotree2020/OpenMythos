#!/usr/bin/env python3
"""data-auditor, stage C second work commit, round 2: the review object.

Independent of the Executor's code; read-only git commands (git write-tree writes only a tree object; the index is
unchanged). Shows: HEAD, branch, the staged tree, that the working tree equals the index for tracked files, the files
changed since the round-1 tree, that the tree the round-2 smoke ran on (t8_smoke_r2.txt: git write-tree 3e44b9a9...)
differs from the review tree only in the smoke outputs, that the smoke report committed in this tree is byte-identical
to the drill clone's, and that the committed bundle reports/impl/c/smoke_r2/smoke_repo.bundle has the clone's HEAD.
Usage: ic_w2r2_0_object.py <repo root> <clone root> <bare repository path the clone was made from>
"""
import hashlib
import subprocess
import sys

REVIEW_TREE = "036691bc48097aa8587a57154f09bbb65e4d0296"
ROUND1_TREE = "c4d8c691ec7c169354f25f673e29fa2de1d716b2"
EXPECTED_HEAD = "5ebe3190afff765aaa8d4a582473095cd8bddc2a"
SMOKE_TREE = "3e44b9a949e780b3aea63057c0c3913f9ade73fd"
SMOKE_OUTPUTS = {"metrix/e1-v1/reports/impl/c/smoke_r2/smoke_repo.bundle", "metrix/e1-v1/reports/impl/c/smoke_r2/smoke_report.json",
                 "metrix/e1-v1/reports/impl/c/t7_wc2r2_pytest.txt", "metrix/e1-v1/reports/impl/c/t8_smoke_r2.txt",
                 "metrix/e1-v1/reports/impl/c/t9_wc2r2_new_tests_on_round1_code.txt"}


def git(cwd, *args, binary=False):
    r = subprocess.run(["git", "-C", cwd, *args], capture_output=True, text=not binary)
    return r.returncode, r.stdout, r.stderr


def main(repo, clone, bare):
    bad = []
    _, head, _ = git(repo, "rev-parse", "HEAD")
    head = head.strip()
    print("HEAD", head, "expected", EXPECTED_HEAD, "OK" if head == EXPECTED_HEAD else "MISMATCH")
    bad += [] if head == EXPECTED_HEAD else ["HEAD"]
    print("branch", git(repo, "branch", "--show-current")[1].strip())
    tree = git(repo, "write-tree")[1].strip()
    print("staged tree (git write-tree)", tree, "expected", REVIEW_TREE, "OK" if tree == REVIEW_TREE else "MISMATCH")
    bad += [] if tree == REVIEW_TREE else ["tree"]
    rc = git(repo, "diff", "--quiet")[0]
    print("working tree == index for tracked files:", rc == 0)
    bad += [] if rc == 0 else ["worktree"]
    print("\nfiles changed from the round-1 tree %s to the review tree %s:" % (ROUND1_TREE[:8], REVIEW_TREE[:8]))
    print(git(repo, "diff", "--name-status", ROUND1_TREE, REVIEW_TREE)[1].rstrip())
    out = git(repo, "diff", "--name-status", SMOKE_TREE, REVIEW_TREE)[1]
    print("\ndiff smoke-run tree %s -> review tree %s:" % (SMOKE_TREE[:8], REVIEW_TREE[:8]))
    print(out.rstrip())
    changed = {ln.split("\t", 1)[1] for ln in out.splitlines() if ln.strip()}
    other = sorted(changed - SMOKE_OUTPUTS)
    print("paths other than the smoke outputs that differ:", other)
    bad += ["smoke tree differs in %s" % other] if other else []
    _, blob, _ = git(repo, "cat-file", "-p", "%s:metrix/e1-v1/reports/impl/c/smoke_r2/smoke_report.json" % REVIEW_TREE, binary=True)
    a = hashlib.sha256(blob).hexdigest()
    with open(clone + "/metrix/e1-v1/smoke/smoke_report.json", "rb") as f:
        b = hashlib.sha256(f.read()).hexdigest()
    print("\nsmoke_report.json sha256: review tree smoke_r2/ %s, drill clone %s %s" % (a, b, "OK" if a == b else "MISMATCH"))
    bad += [] if a == b else ["smoke_report"]
    ch = git(clone, "rev-parse", "HEAD")[1].strip()
    heads = git(repo, "bundle", "list-heads", repo + "/metrix/e1-v1/reports/impl/c/smoke_r2/smoke_repo.bundle")[1]
    print("committed bundle smoke_r2/smoke_repo.bundle heads:\n  " + "\n  ".join(heads.strip().splitlines()))
    bh = {ln.split()[0] for ln in heads.splitlines() if ln.strip()}
    print("drill clone HEAD %s; equal to every bundle head: %s" % (ch, bh == {ch}))
    bad += [] if bh == {ch} else ["bundle heads"]
    print("drill clone commits on the branch:", git(clone, "rev-list", "--count", "HEAD")[1].strip())
    url = git(clone, "remote", "get-url", "origin")[1].strip()
    print("drill clone origin:", url, "| the new bare repository:", url == bare)
    bad += [] if url == bare else ["clone origin"]
    print("drill clone branches:", " | ".join(x.strip() for x in git(clone, "branch", "-a")[1].splitlines()))
    print("drill clone working tree clean:", git(clone, "status", "--porcelain")[1] == "")
    print("RESULT:", "PASS" if not bad else "FAIL %s" % bad)
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))
