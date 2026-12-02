#!/usr/bin/env python3
"""data-auditor, stage D patch (staged tree fcd54380), round 1: the review object and the drill clone. Adapted from the
auditor's own ic2r2_0_object.py (stage C patch, round 2): constants, paths and the raw-output names changed.

Independent of the Executor's code; read-only git commands (git write-tree writes only a tree object; the index is
unchanged). Shows: HEAD, branch, the staged tree, that the working tree equals the index for tracked files, the files
changed since HEAD, that the tree the tests and the smoke ran on (ab3919e9..., the 'git write-tree' lines of
t2_smoke.txt before and after the smoke) differs from the review tree only in raw outputs, that the smoke report
committed in the review tree is byte-identical to the drill clone's, and that the committed bundle
reports/impl/d/smoke/smoke_repo.bundle (sha256 as stated in t2_smoke.txt and the request) has the clone's HEAD.
Usage: id_0_object.py <repo root> <clone root> <bare repository path the clone was made from>
"""
import hashlib
import json
import os
import re
import subprocess
import sys

REVIEW_TREE = "fcd54380d458c996694a2fe3fc44205e7bb73230"
EXPECTED_HEAD = "fc5d050162b3a1ca014530c9dca4bab635b133c0"
TESTED_TREE = "ab3919e9f6dbb3e1838b29a5e27d75bfb6033366"
SMOKE_HEAD = "cfc53a36c836618b201ee68b7a79a77d74f00e4a"
DD = "metrix/e1-v1/reports/impl/d/"
RAW_OUTPUTS = {DD + x for x in ("provenance_check.txt", "provenance_diffs.txt", "smoke/smoke_repo.bundle",
                                "smoke/smoke_report.json", "t1_pytest.txt", "t2_smoke.txt")}
BUNDLE_SHA256 = "e6794fe25443c1906b278edbdbf86bdf8c59749caf7d2c6ab022e00c90a6f723"   # the request; t2_smoke.txt
REPORT_SHA256 = "b29396e6120cc01ae778a7b2d3305b5e6b0fab79e1fc57a283a06fef99651d33"   # t2_smoke.txt, sha256sum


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
    print("\nfiles changed from HEAD %s to the review tree %s (git diff --cached --name-status):" % (head[:8],
                                                                                                    REVIEW_TREE[:8]))
    print(git(repo, "diff", "--cached", "--name-status")[1].rstrip())
    out = git(repo, "diff", "--name-status", TESTED_TREE, REVIEW_TREE)[1]
    print("\ndiff tested tree %s -> review tree %s:" % (TESTED_TREE[:8], REVIEW_TREE[:8]))
    print(out.rstrip())
    changed = {ln.split("\t", 1)[1] for ln in out.splitlines() if ln.strip()}
    other = sorted(changed - RAW_OUTPUTS)
    print("paths other than the raw outputs of reports/impl/d/ that differ:", other or "none")
    bad += ["tested tree differs in %s" % other] if other else []

    print("\nthe tree the smoke ran on (t2_smoke.txt's own 'git write-tree' lines, before and after the smoke)")
    t2 = open(repo + "/" + DD + "t2_smoke.txt", encoding="utf-8").read()
    trees = re.findall(r"^\$ git write-tree\n(\S+)\nexit=(\d+)", t2, re.M)
    ok = len(trees) == 2 and all(t == TESTED_TREE and e == "0" for t, e in trees)
    print("  t2_smoke.txt: %s %s" % (trees, "OK" if ok else "MISMATCH"))
    bad += [] if ok else ["t2 write-tree"]
    m = re.search(r"^RESULT: (\w+)\nexit=(\d+)", t2, re.M)
    print("  t2_smoke.txt: smoke's last line RESULT: %s, exit %s" % (m.group(1) if m else None, m.group(2) if m else None))
    bad += [] if (m and m.group(1) == "PASS" and m.group(2) == "0") else ["smoke result"]
    st = re.search(r"^\$ git status --short --untracked-files=no\n(.*?)^exit=0", t2, re.M | re.S)
    lines = st.group(1).splitlines() if st else []
    code_mod = [ln for ln in lines if ln[1:2] not in (" ",) and ("/src/" in ln or "run_v1.py" in ln or "/tests/" in ln)]
    print("  t2 'git status --short --untracked-files=no' before the smoke: %d paths; code paths modified in the working "
          "tree but not staged: %s" % (len(lines), code_mod or "none"))
    bad += ["unstaged code at smoke time %s" % code_mod] if code_mod else []
    t1 = open(repo + "/" + DD + "t1_pytest.txt", encoding="utf-8").read()
    t1trees = re.findall(r"^\$ git write-tree\n(\S+)\nexit=(\d+)", t1, re.M)
    summ = [ln for ln in t1.splitlines() if re.search(r"\d+ passed", ln)]
    print("  t1_pytest.txt: write-tree %s; summary %s" % (t1trees, summ[-1:] or "-"))

    _, blob, _ = git(repo, "cat-file", "-p", "%s:%ssmoke/smoke_report.json" % (REVIEW_TREE, DD), binary=True)
    a = hashlib.sha256(blob).hexdigest()
    with open(clone + "/metrix/e1-v1/smoke/smoke_report.json", "rb") as f:
        b = hashlib.sha256(f.read()).hexdigest()
    ok = a == b == REPORT_SHA256
    print("\nsmoke_report.json sha256: review tree reports/impl/d/smoke/ %s, drill clone %s, stated %s: %s" % (
        a, b, REPORT_SHA256[:16], "OK" if ok else "MISMATCH"))
    bad += [] if ok else ["smoke_report"]
    ch = git(clone, "rev-parse", "HEAD")[1].strip()
    with open(repo + "/" + DD + "smoke/smoke_repo.bundle", "rb") as f:
        bs = hashlib.sha256(f.read()).hexdigest()
    print("committed bundle reports/impl/d/smoke/smoke_repo.bundle sha256 %s (stated %s) %s" % (
        bs, BUNDLE_SHA256, "OK" if bs == BUNDLE_SHA256 else "MISMATCH"))
    bad += [] if bs == BUNDLE_SHA256 else ["bundle sha256"]
    heads = git(repo, "bundle", "list-heads", repo + "/" + DD + "smoke/smoke_repo.bundle")[1]
    print("committed bundle heads:\n  " + "\n  ".join(heads.strip().splitlines()))
    bh = {ln.split()[0] for ln in heads.splitlines() if ln.strip()}
    print("drill clone HEAD %s (request: %s); equal to every bundle head: %s" % (ch, SMOKE_HEAD, bh == {ch}))
    bad += [] if (bh == {ch} and ch == SMOKE_HEAD) else ["bundle heads / clone HEAD"]
    print("drill clone commits on the branch:", git(clone, "rev-list", "--count", "HEAD")[1].strip())
    url = git(clone, "remote", "get-url", "origin")[1].strip()
    print("drill clone origin:", url, "| the new bare repository:", url == bare)
    bad += [] if url == bare else ["clone origin"]
    print("drill clone branches:", " | ".join(x.strip() for x in git(clone, "branch", "-a")[1].splitlines()))
    print("drill clone working tree clean:", git(clone, "status", "--porcelain")[1] == "")
    d = clone + "/metrix/e1-v1/results"
    for x in sorted(os.listdir(d)):
        if x.startswith("experiment_record_"):
            env = json.load(open(os.path.join(d, x), encoding="utf-8"))["environment"]["git"]
            print("  the clone's %s environment.git: head %s, dirty %s, status_porcelain %r" % (
                x, env.get("head"), env.get("dirty"), env.get("status_porcelain")))
    print("RESULT:", "PASS" if not bad else "FAIL %s" % bad)
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))
