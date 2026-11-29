#!/usr/bin/env python3
"""data-auditor, stage C patch (staged tree fa25b15c), round 2: the review object (copied from ic2_0_object.py, round 1;
constants and paths changed; (h) now reads the round-2 raw outputs, whose own 'git write-tree' lines all succeeded).

Independent of the Executor's code; read-only git commands (git write-tree writes only a tree object; the index is
unchanged). Shows: HEAD, branch, the staged tree, that the working tree equals the index for tracked files, the files
changed since HEAD and since the round-1 review tree, that the tree the PROVENANCE check, the tests and the smoke ran on
(054ef07c..., the 'git write-tree' lines of provenance_check_r2.txt, t4_pytest_r2.txt and t5_smoke_r2.txt, before and
after the smoke) differs from the review tree only in raw outputs, that the smoke report committed in this tree is
byte-identical to the drill clone's, and that the committed bundle reports/impl/c2/smoke_r2/smoke_repo.bundle (sha256
as stated in t5_smoke_r2.txt) has the clone's HEAD.
Usage: ic2r2_0_object.py <repo root> <clone root> <bare repository path the clone was made from>
"""
import hashlib
import json
import os
import re
import subprocess
import sys

REVIEW_TREE = "fa25b15c3ede26cd058fabe42ef5518d4ef0e964"
ROUND1_TREE = "536eec00ffc31b4893f67818be1824249325da5a"
EXPECTED_HEAD = "5a6ac2b13e66aec0d52f752b8d3dc97af8a8174e"
TESTED_TREE = "054ef07c5e5efcb423304a52ef0b4924587c7db8"
C2 = "metrix/e1-v1/reports/impl/c2/"
RAW_OUTPUTS = {C2 + x for x in ("provenance_check_r2.txt", "provenance_diffs.txt", "provenance_diffs_r1.txt",
                                "smoke_r2/smoke_repo.bundle", "smoke_r2/smoke_report.json", "t4_pytest_r2.txt",
                                "t5_smoke_r2.txt")}
BUNDLE_SHA256 = "f70e2b4312a9cb693e26cd9373121c00a4bbcebef11551eebd54110936bec4d2"   # t5_smoke_r2.txt, sha256sum
REPORT_SHA256 = "e0f7339eb23c28450ef5ef931b7d6772aec2fbefc74c201a039a23c4664aad4d"   # t5_smoke_r2.txt, sha256sum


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
    print("\nfiles changed from the round-1 review tree %s to the round-2 review tree %s:" % (ROUND1_TREE[:8],
                                                                                              REVIEW_TREE[:8]))
    print(git(repo, "diff", "--stat=160", ROUND1_TREE, REVIEW_TREE)[1].rstrip())
    out = git(repo, "diff", "--name-status", TESTED_TREE, REVIEW_TREE)[1]
    print("\ndiff tested tree %s -> review tree %s:" % (TESTED_TREE[:8], REVIEW_TREE[:8]))
    print(out.rstrip())
    changed = {ln.split("\t", 1)[1] for ln in out.splitlines() if ln.strip()}
    other = sorted(changed - RAW_OUTPUTS)
    print("paths other than the 7 raw outputs of round 2 that differ:", other)
    bad += ["tested tree differs in %s" % other] if other else []

    print("\n(h) the tree the PROVENANCE check, the tests and the smoke ran on (their own 'git write-tree' lines)")
    for rel in ("provenance_check_r2.txt", "t4_pytest_r2.txt", "t5_smoke_r2.txt"):
        text = open(repo + "/" + C2 + rel, encoding="utf-8").read()
        trees = re.findall(r"^\$ git write-tree\n(\S+)\nexit=(\d+)", text, re.M)
        ok = bool(trees) and all(t == TESTED_TREE and e == "0" for t, e in trees)
        print("  %-24s %s: %s %s" % (rel, text.splitlines()[0][-29:], trees, "OK" if ok else "MISMATCH"))
        bad += [] if ok else ["%s write-tree" % rel]
    t5 = open(repo + "/" + C2 + "t5_smoke_r2.txt", encoding="utf-8").read()
    m = re.search(r"^RESULT: (\w+)\nexit=(\d+)", t5, re.M)
    print("  t5_smoke_r2.txt: smoke's last line RESULT: %s, exit %s" % (m.group(1) if m else None,
                                                                       m.group(2) if m else None))
    bad += [] if (m and m.group(1) == "PASS" and m.group(2) == "0") else ["smoke result"]
    st = re.search(r"^\$ git status --short --untracked-files=no\n(.*?)^exit=0", t5, re.M | re.S)
    lines = st.group(1).splitlines() if st else []
    code_mod = [ln for ln in lines if ln[1:2] not in (" ",) and ("/src/" in ln or "run_v1.py" in ln or "/tests/" in ln)]
    print("  t5 'git status --short --untracked-files=no' before the smoke: %d paths; code paths modified in the working "
          "tree but not staged: %s" % (len(lines), code_mod or "none"))
    bad += ["unstaged code at smoke time %s" % code_mod] if code_mod else []

    _, blob, _ = git(repo, "cat-file", "-p", "%s:%ssmoke_r2/smoke_report.json" % (REVIEW_TREE, C2), binary=True)
    a = hashlib.sha256(blob).hexdigest()
    with open(clone + "/metrix/e1-v1/smoke/smoke_report.json", "rb") as f:
        b = hashlib.sha256(f.read()).hexdigest()
    ok = a == b == REPORT_SHA256
    print("\nsmoke_report.json sha256: review tree reports/impl/c2/smoke_r2/ %s, drill clone %s, stated %s: %s" % (
        a, b, REPORT_SHA256[:16], "OK" if ok else "MISMATCH"))
    bad += [] if ok else ["smoke_report"]
    ch = git(clone, "rev-parse", "HEAD")[1].strip()
    with open(repo + "/" + C2 + "smoke_r2/smoke_repo.bundle", "rb") as f:
        bs = hashlib.sha256(f.read()).hexdigest()
    print("committed bundle reports/impl/c2/smoke_r2/smoke_repo.bundle sha256 %s (stated %s) %s" % (
        bs, BUNDLE_SHA256, "OK" if bs == BUNDLE_SHA256 else "MISMATCH"))
    bad += [] if bs == BUNDLE_SHA256 else ["bundle sha256"]
    heads = git(repo, "bundle", "list-heads", repo + "/" + C2 + "smoke_r2/smoke_repo.bundle")[1]
    print("committed bundle heads:\n  " + "\n  ".join(heads.strip().splitlines()))
    bh = {ln.split()[0] for ln in heads.splitlines() if ln.strip()}
    print("drill clone HEAD %s; equal to every bundle head: %s" % (ch, bh == {ch}))
    bad += [] if bh == {ch} else ["bundle heads"]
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
