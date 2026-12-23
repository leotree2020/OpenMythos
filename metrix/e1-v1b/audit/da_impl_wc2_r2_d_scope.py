"""data-auditor, implementation work commit 2, round 2, part D (scope of the round-2 diff) and the provenance of the
regenerated drill inputs. Read-only git object reads of this repository; the bundles are cloned into new /tmp
directories.

D1  git diff --name-status R1_TREE TREE: every changed path belongs to one of the three changes named in the
    instruction ((1) the BLOCKER fix, (2) code-reviewer MAJOR 1 / 2, (3) the regenerated drill inputs, the full test
    record and the regenerated SUBMISSION_NOTE); nothing else changed.
D2  the five frozen v1b files and the v1 protocol file (the file lines of PROTOCOL_FROZEN), and data.py, damage_data.py,
    leakage.py, evaluate.py, iso.py, train.py, stats.py, gate.py, gate_d.py, compute.py, contract.py, frozen.py,
    testgate.py, test_data.py, pipeline.py, stops.py: sha256 of the git blobs in R1_TREE and TREE (and, for the frozen
    files, at the freeze commit / v1 freeze commit and in PROTOCOL_FROZEN).
D3  the code that made the drill inputs: the write-tree of make_drill_inputs.txt (0ab13994) against TREE for src/,
    run_v1b.py, tests/ and make_drill_inputs.py; the sha256 list in make_drill_inputs.txt against the blobs of TREE.
D4  each round-2 bundle: blob sha256 == make_drill_inputs.txt; fresh clone holds the records and the frozen files only;
    frozen files == freeze commit; code_commit of the records and the recorded git status (provenance).
data-auditor; independent; standard library only; no TEST."""
import json
import os
import re
import shutil
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from da_impl_wc2_r2_lib import header, run, show, fresh_clone, git_blob, sha, TREE, R1_TREE, HEAD_COMMIT, FREEZE, E, DRILL_LOG  # noqa: E402

header("da_impl_wc2_r2_d_scope.py")
PROBLEMS, NOTES = [], []
N = [0]


def ok(cond, msg):
    N[0] += 1
    print(("  OK    " if cond else "  FAIL  ") + msg)
    if not cond:
        PROBLEMS.append(msg)
    return cond


def note(msg):
    print("  NOTE  " + msg)
    NOTES.append(msg)


# ============================================================================================ D1
print("== D1: git diff --name-status %s %s ==" % (R1_TREE, TREE))
r = run(["git", "diff", "--name-status", R1_TREE, TREE])
show("git diff --name-status %s %s" % (R1_TREE, TREE), r.stdout)
changed = {}
for ln in r.stdout.decode().splitlines():
    st, p = ln.split("\t", 1)
    changed[p] = st
EXPECTED = {
    # (1) the data-auditor round-1 BLOCKER: test_load_precheck
    E + "src/metrix_e1v1b/record.py": ("M", "(1) record.ADDED_FIELDS, test_load_problems"),
    E + "src/metrix_e1v1b/termination.py": ("M", "(1) termination.test_load_precheck_problems"),
    E + "src/metrix_e1v1b/synthetic.py": ("M", "(1) synthetic_test_load in the smoke's ST10 record"),
    E + "src/metrix_e1v1b/interpretations.py": ("M", "(1) V1B-I19 text"),
    E + "tests/test_termination.py": ("M", "(1) the new test test_14_..."),
    E + "reports/impl/wc2_fix_r1_tests_on_old_code.txt": ("A", "(1) the new test on the round-1 and the fixed code"),
    # (2) code-reviewer MAJOR 1 (Owner's paste path) and MAJOR 2 (SUBMISSION_NOTE rows; files under reviews/, untracked)
    E + "RUNBOOK_A100_V1B.md": ("M", "(2) section 3.0 one line, four groups, variable block sha256 line"),
    E + "scripts/owner_setup_a100.sh": ("M", "(2) usage text, four ASCII command groups"),
    E + "reports/impl/setup_dryrun.txt": ("M", "(2) re-recorded dry run (A, D6a, D6c, D6d, D6e) on a pseudo-terminal"),
    E + "reports/impl/setup_dryrun.sh": ("M", "(2) the dry-run driver"),
    E + "reports/impl/paste_pty.py": ("A", "(2) the pseudo-terminal paste tool of the dry run"),
    E + "reports/impl/owner_paste_ascii.py": ("A", "(2) the ASCII check of the Owner's paste text"),
    E + "reports/impl/d6e_round1_owner_setup_a100.sh.txt": ("A", "(2) D6e input: the round-1 script text"),
    # (3) the regenerated drill inputs, the full test record and the regenerated note
    E + "reports/impl/drills/normal.bundle": ("M", "(3) drill input"),
    E + "reports/impl/drills/declined.bundle": ("M", "(3) drill input"),
    E + "reports/impl/drills/st21.bundle": ("M", "(3) drill input"),
    E + "reports/impl/drills/normal_smoke_stdout.txt": ("M", "(3) drill input record"),
    E + "reports/impl/drills/make_drill_inputs.txt": ("M", "(3) drill input record and the Executor's self-check"),
    E + "reports/impl/wc2_pytest.txt": ("A", "(3) the full test suite"),
    E + "SUBMISSION_NOTE.md": ("M", "(3) regenerated note"),
    E + "reports/impl/wc2_submission_note.txt": ("M", "(3) the note's generation record"),
}
for p, st in sorted(changed.items()):
    exp = EXPECTED.get(p)
    ok(exp is not None and exp[0] == st, "%s %s -> %s" % (st, p, exp[1] if exp else "NOT one of the named changes"))
for p in sorted(set(EXPECTED) - set(changed)):
    ok(False, "named change %s not in the diff" % p)
print("  changed paths: %d; named: %d" % (len(changed), len(EXPECTED)))
ok(all(p.startswith(E) for p in changed), "every changed path is under %s" % E)
ok(not [p for p in changed if p.startswith(E + "audit/")], "no path under audit/ changed by the Executor")
src_changed = sorted(p for p in changed if p.startswith(E + "src/") or p.startswith(E + "tests/") or p.endswith("run_v1b.py"))
print("  code paths changed: %s" % src_changed)
print()

# ============================================================================================ D2
print("== D2: byte equality of the frozen files and of the named modules in %s and %s ==" % (R1_TREE[:12], TREE[:12]))
pf = git_blob(TREE, E + "PROTOCOL_FROZEN").decode("utf-8")
frozen = re.findall(r"^([0-9a-f]{64})  (metrix/\S+)$", pf, flags=re.M)
v1_freeze = re.findall(r"v1 冻结提交 `([0-9a-f]{40})`", pf)
print("  PROTOCOL_FROZEN file lines: %s; v1 freeze commit %s" % ([p for _, p in frozen], v1_freeze))
ok(len(frozen) == 6 and sum(p.startswith(E) for _, p in frozen) == 5 and
   [p for _, p in frozen if not p.startswith(E)] == ["metrix/e1-v1/METRIX_E1V1_PROTOCOL.md"],
   "five frozen v1b files and the v1 protocol file")
for h, p in frozen:
    a, b = git_blob(R1_TREE, p), git_blob(TREE, p)
    fzrev = FREEZE if p.startswith(E) else v1_freeze[0]
    c = git_blob(fzrev, p)
    ok(a == b == c and sha(b) == h, "%s: sha256 %s (round-1 tree) %s (round-2 tree) %s (freeze %s); PROTOCOL_FROZEN %s" % (
        p, sha(a)[:16], sha(b)[:16], sha(c)[:16], fzrev[:8], h[:16]))
for p in ("PROTOCOL_FROZEN", "LABEL.txt"):
    rc1 = run(["git", "cat-file", "-e", "%s:%s%s" % (R1_TREE, E, p)], check=False).returncode
    rc2 = run(["git", "cat-file", "-e", "%s:%s%s" % (TREE, E, p)], check=False).returncode
    if rc1 == 0 and rc2 == 0:
        ok(git_blob(R1_TREE, E + p) == git_blob(TREE, E + p), "%s%s byte-equal in both trees" % (E, p))
MODS = ("data.py", "damage_data.py", "leakage.py", "evaluate.py", "iso.py", "train.py", "stats.py", "gate.py", "gate_d.py",
        "compute.py", "contract.py", "frozen.py", "testgate.py", "test_data.py", "pipeline.py", "stops.py")
for m in MODS:
    p = E + "src/metrix_e1v1b/" + m
    a, b = git_blob(R1_TREE, p), git_blob(TREE, p)
    ok(a == b, "%s: %s (round 1) %s (round 2)" % (p, sha(a), sha(b)))
others = sorted(set(os.path.basename(x) for x in run(["git", "ls-tree", "--name-only", TREE, E + "src/metrix_e1v1b/"]).stdout.decode().split())
                - set(MODS))
print("  the other modules (not in the instruction's list): %s" % others)
for m in others:
    p = E + "src/metrix_e1v1b/" + m
    a, b = git_blob(R1_TREE, p), git_blob(TREE, p)
    print("    %-20s %s" % (m, "same" if a == b else "changed (%s -> %s)" % (sha(a)[:12], sha(b)[:12])))
for p in (E + "run_v1b.py", E + "requirements.lock", E + ".gitignore"):
    a, b = git_blob(R1_TREE, p), git_blob(TREE, p)
    ok(a == b, "%s byte-equal in both trees" % p)
print()

# ============================================================================================ D3
print("== D3: the code that made the drill inputs ==")
log = git_blob(TREE, DRILL_LOG).decode("utf-8")
wt = re.findall(r"^\$ git write-tree\n([0-9a-f]{40})$", log, flags=re.M)
hd = re.findall(r"^\$ git rev-parse HEAD\n([0-9a-f]{40})$", log, flags=re.M)
print("  %s: write-tree %s; HEAD %s" % (DRILL_LOG, wt, hd))
ok(len(set(wt)) == 1 and hd and hd[0] == HEAD_COMMIT, "one write-tree in the record; HEAD == %s" % HEAD_COMMIT[:12])
dtree = wt[0]
ok(run(["git", "cat-file", "-t", dtree], check=False).stdout.decode().strip() == "tree", "tree %s exists in this repository" % dtree)
paths = [E + "src", E + "run_v1b.py", E + "tests", E + "reports/impl/drills/make_drill_inputs.py"]
r = run(["git", "diff", "--name-status", dtree, TREE, "--"] + paths)
show("git diff --name-status %s %s -- %s" % (dtree, TREE, " ".join(paths)), r.stdout)
ok(not r.stdout.strip(), "src/, run_v1b.py, tests/ and make_drill_inputs.py are the same in the drill-generation tree and TREE")
blocks = [b for b in log.split("$ sha256sum metrix/e1-v1b/reports/impl/drills/make_drill_inputs.py")[1:]]
ok(len(blocks) == 2, "two sha256 lists of the code in the record (before and after the drills)")
for k, blk in enumerate(blocks):
    lines = re.findall(r"^([0-9a-f]{64})  (\S+)$", blk.split("exit=")[0], flags=re.M)
    bad = [(p, h) for h, p in lines if sha(git_blob(TREE, p)) != h]
    n_src = len(run(["git", "ls-tree", "--name-only", TREE, E + "src/metrix_e1v1b/"]).stdout.decode().split())
    listed = sorted(p for _, p in lines)
    want = sorted([E + "reports/impl/drills/make_drill_inputs.py", E + "run_v1b.py"] +
                  run(["git", "ls-tree", "--name-only", TREE, E + "src/metrix_e1v1b/"]).stdout.decode().split())
    ok(listed == want and not bad, "sha256 list %d: %d files (make_drill_inputs.py, run_v1b.py and all %d src modules), "
       "all equal to the blobs of TREE; unequal: %s" % (k + 1, len(lines), n_src, bad))
print()

# ============================================================================================ D4
print("== D4: the bundles ==")
CODE = [E + "src", E + "run_v1b.py", E + "tests"]
FROZEN5 = [p for _, p in frozen if p.startswith(E)]
for name in ("normal", "declined", "st21"):
    print("-- %s --" % name)
    root, head, info = fresh_clone(name)
    ok(info["blob_ok"], "bundle blob == working-tree file == sha256 in make_drill_inputs.txt")
    ex = [json.loads(ln) for ln in log.split("\n") if ln.startswith('{"drill": "%s"' % name)]
    ok(len(ex) == 1 and ex[0]["head"] == head == ex[0]["remote_head"], "bundle head %s == Executor's head / remote head" % head)
    files = run(["git", "-C", root, "ls-tree", "-r", "--name-only", "HEAD"]).stdout.decode().split()
    non_rec = [f for f in files if not (f.startswith(E + "results/") or f.startswith(E + "gpu_trial/") or f.startswith(E + "smoke/")
                                        or f.startswith(E + "approvals/") or f.startswith(E + "audit/"))]
    print("  clone HEAD %s: %d files; outside results/, gpu_trial/, smoke/, approvals/, audit/: %s" % (head, len(files), non_rec))
    ok(all(run(["git", "-C", root, "cat-file", "-e", "HEAD:" + c], check=False).returncode != 0 for c in CODE),
       "no %s in the drill repository (records and frozen files only)" % ", ".join(CODE))
    for f in FROZEN5:
        ok(git_blob("HEAD", f, root) == git_blob(FREEZE, f), "%s: clone HEAD == freeze commit" % f)
    st = run(["git", "-C", root, "status", "--porcelain", "--untracked-files=all"]).stdout.decode()
    ok(not st.strip(), "fresh clone is clean")
    s1 = json.loads(open(os.path.join(root, E + "results/step1_record.json"), encoding="utf-8").read())
    cc = sorted({v for k, v in s1.items() if k == "code_commit"} | {s1.get("environment", {}).get("git", {}).get("head")})
    stp = s1.get("environment", {}).get("git", {}).get("status_porcelain", "")
    print("  step1_record.json code_commit / environment.git.head: %s" % cc)
    print("  step1_record.json environment.git.status_porcelain (code lines): %s" % [
        ln for ln in stp.split("\n") if "/src/" in ln or "/tests/" in ln or "run_v1b.py" in ln])
    ok(cc == [HEAD_COMMIT], "code_commit is HEAD %s (work commit 1)" % HEAD_COMMIT[:12])
    mod = sorted(ln[3:] for ln in stp.split("\n") if ln[:2] in ("M ", "A ", "MM", "AM") and "/src/" in ln)
    print("  src files staged (not committed) when the drill ran: %s" % mod)
    diff_head = run(["git", "diff", "--name-only", HEAD_COMMIT, dtree, "--", E + "src"]).stdout.decode().split()
    ok(sorted(diff_head) == mod, "they are exactly the src files where the drill-generation tree differs from HEAD: %s" % diff_head)
    d = os.path.dirname(root)
    if d.startswith("/tmp/da_impl_wc2_r2_"):
        shutil.rmtree(d)
note("as in round 1 (MINOR 3), code_commit of the drill records (%s) is not the code that made them: the code was the "
     "staged tree %s (src/record.py, synthetic.py, termination.py, interpretations.py differ from that commit); the "
     "recorded git status names those files, and make_drill_inputs.txt holds the write-tree. Drill inputs only; the "
     "formal run requires committed code." % (HEAD_COMMIT[:12], dtree[:12]))
print()
print("SUMMARY: %d checks, %d failed" % (N[0], len(PROBLEMS)))
for p in PROBLEMS:
    print("  FAILED: " + p)
for n in NOTES:
    print("  NOTE: " + n)
print("RESULT: %s" % ("PASS" if not PROBLEMS else "FAIL"))
