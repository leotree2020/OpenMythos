#!/usr/bin/env python3
"""data-auditor, stage C patch (staged tree 536eec00), round 1: the review object (copied from ic_w2r2_0_object.py;
constants and paths changed, (h) added).

Independent of the Executor's code; read-only git commands (git write-tree writes only a tree object; the index is
unchanged). Shows: HEAD, branch, the staged tree, that the working tree equals the index for tracked files, the files
changed since HEAD, that the tree the tests and the smoke ran on (t1_pytest.txt: git write-tree 9859fc86...; the
smoke's own 'git write-tree' in t2_smoke.txt failed on an index.lock, see (h)) differs from the review tree only in
the raw outputs, that the smoke report committed in this tree is byte-identical to the drill clone's, and that the
committed bundle reports/impl/c2/smoke/smoke_repo.bundle (sha256 as stated) has the clone's HEAD.
Usage: ic2_0_object.py <repo root> <clone root> <bare repository path the clone was made from>
"""
import hashlib
import subprocess
import sys

REVIEW_TREE = "536eec00ffc31b4893f67818be1824249325da5a"
EXPECTED_HEAD = "5a6ac2b13e66aec0d52f752b8d3dc97af8a8174e"
SMOKE_TREE = "9859fc867f9682426bd85d764845f06c48e422df"
C2 = "metrix/e1-v1/reports/impl/c2/"
SMOKE_OUTPUTS = {C2 + x for x in ("provenance_check.txt", "provenance_diffs.txt", "smoke/smoke_repo.bundle",
                                  "smoke/smoke_report.json", "t1_pytest.txt", "t2_smoke.txt",
                                  "t3_tested_tree_vs_reviewed_tree.txt")}
BUNDLE_SHA256 = "4c0377cf4c45d94f48e3671a9baf52731666c334464c15f3114a85f254b28f06"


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
    print("\nfiles changed from HEAD %s to the review tree %s (git diff --cached --name-status):" % (head[:8], REVIEW_TREE[:8]))
    print(git(repo, "diff", "--cached", "--name-status")[1].rstrip())
    out = git(repo, "diff", "--name-status", SMOKE_TREE, REVIEW_TREE)[1]
    print("\ndiff tested tree %s (t1_pytest.txt git write-tree) -> review tree %s:" % (SMOKE_TREE[:8], REVIEW_TREE[:8]))
    print(out.rstrip())
    changed = {ln.split("\t", 1)[1] for ln in out.splitlines() if ln.strip()}
    other = sorted(changed - SMOKE_OUTPUTS)
    print("paths other than the smoke outputs that differ:", other)
    bad += ["smoke tree differs in %s" % other] if other else []
    _, blob, _ = git(repo, "cat-file", "-p", "%s:%ssmoke/smoke_report.json" % (REVIEW_TREE, C2), binary=True)
    a = hashlib.sha256(blob).hexdigest()
    with open(clone + "/metrix/e1-v1/smoke/smoke_report.json", "rb") as f:
        b = hashlib.sha256(f.read()).hexdigest()
    print("\nsmoke_report.json sha256: review tree reports/impl/c2/smoke/ %s, drill clone %s %s" % (a, b, "OK" if a == b else "MISMATCH"))
    bad += [] if a == b else ["smoke_report"]
    ch = git(clone, "rev-parse", "HEAD")[1].strip()
    with open(repo + "/" + C2 + "smoke/smoke_repo.bundle", "rb") as f:
        bs = hashlib.sha256(f.read()).hexdigest()
    print("committed bundle reports/impl/c2/smoke/smoke_repo.bundle sha256 %s (stated %s) %s" % (
        bs, BUNDLE_SHA256, "OK" if bs == BUNDLE_SHA256 else "MISMATCH"))
    bad += [] if bs == BUNDLE_SHA256 else ["bundle sha256"]
    heads = git(repo, "bundle", "list-heads", repo + "/" + C2 + "smoke/smoke_repo.bundle")[1]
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
    print("\n(h) the tree the smoke ran on: lines of the raw outputs (the smoke's own git write-tree failed)")
    for rel in ("t1_pytest.txt", "t2_smoke.txt"):
        lines = open(repo + "/" + C2 + rel, encoding="utf-8").read().splitlines()
        i = next(k for k, ln in enumerate(lines) if ln.startswith("$ git write-tree"))
        print("  %s: %s | %s" % (rel, lines[0][-29:], " / ".join(lines[i:i + 3])[:300]))
        j = next(k for k, ln in enumerate(lines) if ln.startswith("$ git status --short --untracked-files=no"))
        st = []
        for ln in lines[j + 1:]:
            if ln.startswith("exit="):
                break
            st.append(ln)
        print("    git status --short --untracked-files=no (%d paths): %s" % (len(st), " | ".join(st)))
        if rel == "t1_pytest.txt":
            st1 = st
        else:
            same = st == st1
            print("  the staged paths listed by t1 and t2 (both started 14:08:32 UTC) are the same: %s" % same)
            bad += [] if same else ["t1/t2 staged paths differ"]
    import json
    import os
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
