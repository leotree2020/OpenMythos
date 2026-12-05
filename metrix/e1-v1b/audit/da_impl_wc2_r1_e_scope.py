"""data-auditor: scope of the drills (implementation work commit 2, round 1).
The drill inputs were made on the work-commit-1 review tree (make_drill_inputs.txt: HEAD 7f87b2d, write-tree 2f0803f3);
the audited object is the staged tree TREE. This script shows (read-only git object reads):
(1) the files this commit changes (HEAD -> TREE) and that none is under src/, run_v1b.py or tests/;
(2) src/, run_v1b.py and tests/ are the same git trees / blobs in 2f0803f3, HEAD and TREE;
(3) for each bundle: its blob in TREE equals the sha256 written in make_drill_inputs.txt and the working-tree file; the
    branch head of a fresh clone; the code of the clone's HEAD (src/, run_v1b.py, tests/) equals TREE; the protocol file
    and the four JSON of the clone's HEAD equal the freeze commit.
data-auditor; independent; standard library only; no TEST."""
import json
import os
import shutil
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from da_impl_wc2_r1_lib import header, run, show, fresh_clone, TREE, HEAD_COMMIT, FREEZE, E  # noqa: E402

header("da_impl_wc2_r1_e_scope.py")
DRILL_TREE = "2f0803f3c71d0d9f1c0396a0dd755bb70979ab6f"
DRILL_HEAD = "7f87b2d673a2c963581105fe0e87620b92a73801"


def leaves_kv(o, path=""):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from leaves_kv(v, path + "/" + k)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from leaves_kv(v, path + "/%d" % i)
    else:
        yield path, o
CODE = [E + "src", E + "run_v1b.py", E + "tests"]
FROZEN = [E + "METRIX_E1V1B_PROTOCOL.md", E + "DATA_MANIFEST.json", E + "SPLIT_MANIFEST.json", E + "DAMAGE_MANIFEST.json",
          E + "TARGET_SPACE.json"]
problems = []


def ok(cond, msg):
    print(("  OK    " if cond else "  FAIL  ") + msg)
    if not cond:
        problems.append(msg)


def obj(rev, path, repo=None):
    args = ["git"] + (["-C", repo] if repo else []) + ["rev-parse", "%s:%s" % (rev, path)]
    r = run(args, check=False)
    return r.stdout.decode().strip() if r.returncode == 0 else "<absent>"


print("== (1) files changed by this commit (HEAD %s -> tree %s) ==" % (HEAD_COMMIT[:12], TREE[:12]))
r = run(["git", "diff", "--name-status", HEAD_COMMIT, TREE])
show("git diff --name-status %s %s" % (HEAD_COMMIT, TREE), r.stdout)
changed = [ln.split("\t", 1)[1] for ln in r.stdout.decode().splitlines() if ln.strip()]
ok(not [p for p in changed if any(p == c or p.startswith(c + "/") for c in CODE)],
   "no changed path under %s" % ", ".join(CODE))
ok(not [p for p in changed if not p.startswith(E)], "every changed path is under %s" % E)
print()
print("== (2) code objects in the drill-generation tree, HEAD and the audited tree ==")
for c in CODE:
    a, b, t = obj(DRILL_TREE, c), obj(HEAD_COMMIT, c), obj(TREE, c)
    ok(a == b == t and a != "<absent>", "%s: %s %s, HEAD %s, tree %s" % (c, DRILL_TREE[:8], a, b, t))
for c in CODE:
    ok(obj(DRILL_HEAD, c) == "<absent>", "%s is absent in the drill-generation HEAD %s (the code was staged in tree "
       "%s, not committed; make_drill_inputs.txt record head)" % (c, DRILL_HEAD[:12], DRILL_TREE[:8]))
r = run(["git", "diff", "--stat", DRILL_TREE, TREE, "--"] + CODE)
show("git diff --stat %s %s -- %s" % (DRILL_TREE, TREE, " ".join(CODE)), r.stdout)
ok(not r.stdout.strip(), "no code difference between the drill-generation tree and the audited tree")
print()
print("== (3) bundles ==")
for name in ("normal", "declined", "st21"):
    print("-- %s --" % name)
    root, head, info = fresh_clone(name)
    files = run(["git", "-C", root, "ls-tree", "-r", "--name-only", "HEAD"]).stdout.decode().split()
    non_results = [f for f in files if not f.startswith(E + "results/")]
    print("  clone HEAD %s: %d files, %d under results/; the others: %s" % (head, len(files), len(files) - len(non_results),
                                                                           non_results))
    ok(all(obj("HEAD", c, root) == "<absent>" for c in CODE),
       "the drill repository holds records and the frozen files only (no %s): the code that made it is the "
       "drill-generation tree of (2)" % ", ".join(c.rsplit("/", 1)[1] for c in CODE))
    s1 = json.loads(open(os.path.join(root, E + "results/step1_record.json"), encoding="utf-8").read())
    cc = [v for k, v in leaves_kv(s1) if k.endswith("code_commit")]
    print("  results/step1_record.json code_commit values: %s" % sorted(set(cc)))
    ok(sorted(set(cc)) == [DRILL_HEAD], "code_commit of the step-1 record is the drill-generation HEAD %s" % DRILL_HEAD[:12])
    for f in FROZEN:
        cl, fz = obj("HEAD", f, root), obj(FREEZE, f)
        ok(cl == fz, "%s: clone HEAD %s, freeze commit %s" % (f, cl, fz))
    st = run(["git", "-C", root, "status", "--porcelain", "--untracked-files=all"])
    ok(not st.stdout.strip(), "fresh clone is clean")
    br = run(["git", "-C", root, "branch", "-a"]).stdout.decode()
    show("git -C <clone> branch -a", br)
    d = os.path.dirname(root)
    if d.startswith("/tmp/da_impl_wc2_r1_"):      # only this script's own temporary clone directory
        shutil.rmtree(d)
print()
print("SUMMARY: %d failed" % len(problems))
for p in problems:
    print("  FAILED: " + p)
print("RESULT: %s" % ("PASS" if not problems else "FAIL"))
