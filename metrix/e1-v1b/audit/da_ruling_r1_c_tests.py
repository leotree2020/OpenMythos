"""data-auditor, implementation ruling patch, round 1, item C: the test records.

C(1) reports/impl_ruling/pytest.txt: the summary line and exit code at its end; its write-tree header against TREE in
     src, tests, run_v1b.py (git diff --name-status <write-tree> TREE -- those paths: empty); the number of tests
     against the previous full run (reports/impl/wc2_pytest.txt) and the number of test functions (ast) in HEAD / TREE.
C(2) reports/impl_ruling/old_tests_on_new_code.txt: the old test files (blob ids / sha256 == HEAD's) on the new
     interpretations.py (sha256 == TREE's); the tests that failed; the second run's write-tree against TREE. Then the
     differences between HEAD and TREE of the three synced test files, by ast: per test function code changed (docstring
     removed before the comparison), docstring-only changed, added, removed; module docstrings. The functions whose
     code changed (a rename counted with its old name) must be exactly the failing tests, one to one.
Read-only. data-auditor; independent; standard library only; no TEST."""
import ast
import os
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from da_ruling_r1_lib import (header, run, show, git_blob, rev_parse, sha, Tally, TREE, HEAD_COMMIT, E, REC,  # noqa: E402
                              OLDTESTS_CLONE)

header("da_ruling_r1_c_tests.py")
T = Tally()
CODE = [E + "src", E + "tests", E + "run_v1b.py"]
SYNCED = [E + "tests/test_damage_data.py", E + "tests/test_testgate.py", E + "tests/test_run_v1b.py"]

# ============================================================================================ C(1)
print("== C(1): pytest.txt ==")
pt = git_blob(TREE, REC + "pytest.txt").decode("utf-8")
tail = pt.rstrip("\n").split("\n")[-3:]
print("  last lines:\n    " + "\n    ".join(tail))
m = re.fullmatch(r"(\d+) passed in [\d.]+s \(\d+:\d+:\d+\)", tail[-2])
T.ok(m is not None and tail[-1] == "exit=0", "summary '%s' (only 'passed': no failed, error, skipped, xfail) and exit=0" % tail[-2])
n_now = int(m.group(1)) if m else None
cmd = re.findall(r"^\$ env METRIX_INPUTS_DIR=\S+ \S+ -m pytest (.*)$", pt, flags=re.M)
print("  pytest command arguments: %s" % cmd)
T.ok(cmd == [". -q -p no:cacheprovider"], "the whole suite ('.' from metrix/e1-v1b), one run")
wt = re.findall(r"^\$ git write-tree\n([0-9a-f]{40})$", pt, flags=re.M)
hd = re.findall(r"^\$ git rev-parse HEAD\n([0-9a-f]{40})$", pt, flags=re.M)
print("  header: HEAD %s; write-tree %s" % (hd, wt))
T.ok(hd == [HEAD_COMMIT] and len(wt) == 1, "pytest.txt: HEAD f05fe70, one write-tree")
r = run(["git", "diff", "--name-status", wt[0], TREE, "--"] + CODE)
show("git diff --name-status %s %s -- %s" % (wt[0], TREE, " ".join(CODE)), r.stdout)
T.ok(not r.stdout.strip(), "the tested tree equals TREE in src, tests, run_v1b.py")
unst = pt.split("$ git diff --stat -- metrix/e1-v1b/src metrix/e1-v1b/tests metrix/e1-v1b/run_v1b.py\n")[1].split("\n")[0]
T.ok(unst == "exit=0", "the recorded `git diff --stat` (working tree vs index) of the code paths is empty: the tests ran on "
     "the staged content")
prev = git_blob(TREE, E + "reports/impl/wc2_pytest.txt").decode("utf-8")
pm = re.findall(r"^(\d+) passed in", prev, flags=re.M)
pw = re.findall(r"^\$ git write-tree\n([0-9a-f]{40})$", prev, flags=re.M)
print("  previous full run reports/impl/wc2_pytest.txt: %s passed; write-tree %s" % (pm, pw))
if pw:
    r = run(["git", "cat-file", "-t", pw[-1]], check=False)
    print("  git cat-file -t %s -> rc %d %s" % (pw[-1], r.returncode, (r.stdout + r.stderr).decode().strip()))
    if r.returncode != 0:
        T.note("the write-tree %s of reports/impl/wc2_pytest.txt is not in this repository's object store (written in "
               "another session); the comparison below uses work commit 2 (1675c13, 'as reviewed tree e197efb0') and the "
               "Executor's record reviews/tree-e197efb038ef/tested_vs_reviewed_tree.txt (0ab13994 == e197efb0 in tests). "
               "This cross-check of the test count is the auditor's own addition, not an instruction item." % pw[-1][:12])
    for ref in ("1675c13af84b0c1c6e48d02861456675c4d2c282",):     # e197efb0 (a tree) is not in this object store either
        r = run(["git", "diff", "--name-status", ref, HEAD_COMMIT, "--", E + "tests"], check=False)
        show("git diff --name-status %s %s -- %stests" % (ref, HEAD_COMMIT, E), r.stdout + r.stderr)
        T.ok(r.returncode == 0 and not r.stdout.strip(), "HEAD's tests == the tests of %s" % ref[:12])


def test_funcs(rev):
    out = {}
    for p in run(["git", "ls-tree", "--name-only", rev, E + "tests/"]).stdout.decode().split():
        if os.path.basename(p).startswith("test_") and p.endswith(".py"):
            mod = ast.parse(git_blob(rev, p).decode("utf-8"))
            for n in mod.body:
                if isinstance(n, ast.FunctionDef) and n.name.startswith("test_"):
                    out["%s::%s" % (os.path.basename(p), n.name)] = n
                elif isinstance(n, ast.ClassDef) and n.name.startswith("Test"):
                    for k in n.body:
                        if isinstance(k, ast.FunctionDef) and k.name.startswith("test_"):
                            out["%s::%s::%s" % (os.path.basename(p), n.name, k.name)] = k
    return out


fh, ft = test_funcs(HEAD_COMMIT), test_funcs(TREE)
par = lambda fs: sum(1 for f in fs.values() if any("parametrize" in ast.unparse(d) for d in f.decorator_list))  # noqa: E731
print("  test functions (ast): HEAD %d (%d parametrized), TREE %d (%d parametrized)" % (len(fh), par(fh), len(ft), par(ft)))
T.ok(len(fh) == len(ft) and par(fh) == par(ft), "the same number of test functions in HEAD and TREE (one renamed, none added "
     "or removed)")
T.ok(pm and int(pm[-1]) == n_now, "collected and passed now (%s) == the previous full run on HEAD's tests (%s)" % (n_now, pm))
print()

# ============================================================================================ C(2)
print("== C(2): old_tests_on_new_code.txt ==")
ot = git_blob(TREE, REC + "old_tests_on_new_code.txt").decode("utf-8")
sha_lines = dict((p, h) for h, p in re.findall(r"^([0-9a-f]{64})  (\S+)$", ot, flags=re.M))
blob_ids = re.findall(r"^\$ git -C \S+ rev-parse HEAD:(\S+) HEAD:(\S+)\n([0-9a-f]{40})\n([0-9a-f]{40})$", ot, flags=re.M)
print("  sha256 lines: %s" % sha_lines)
print("  blob ids: %s" % blob_ids)
ip = OLDTESTS_CLONE + "/" + E + "src/metrix_e1v1b/interpretations.py"
T.ok(sha_lines.get(ip) == sha(git_blob(TREE, E + "src/metrix_e1v1b/interpretations.py")),
     "the old-tests clone's interpretations.py == TREE's (sha256 %s)" % sha_lines.get(ip))
for name in ("test_damage_data.py", "test_testgate.py"):
    p = E + "tests/" + name
    T.ok(sha_lines.get(OLDTESTS_CLONE + "/" + p) == sha(git_blob(HEAD_COMMIT, p)),
         "old %s == HEAD's (sha256 %s)" % (name, sha(git_blob(HEAD_COMMIT, p))))
if blob_ids:
    p1, p2, b1, b2 = blob_ids[0]
    T.ok(b1 == rev_parse(HEAD_COMMIT + ":" + p1) and b2 == rev_parse(HEAD_COMMIT + ":" + p2),
         "recorded blob ids of the old tests == HEAD's (%s, %s)" % (b1[:12], b2[:12]))
st = re.findall(r"^\$ git -C \S+ status --short\n(.*?)exit=0$", ot, flags=re.M | re.S)
print("  old-tests clone status (recorded): %s" % st)
T.ok(st == [" M metrix/e1-v1b/src/metrix_e1v1b/interpretations.py\n"], "only interpretations.py modified in the old-tests clone")
if os.path.isdir(OLDTESTS_CLONE):
    cur = {p: open(os.path.join(OLDTESTS_CLONE, p), "rb").read() for p in
           (E + "src/metrix_e1v1b/interpretations.py", E + "tests/test_damage_data.py", E + "tests/test_testgate.py")}
    T.ok(rev_parse("HEAD", OLDTESTS_CLONE) == HEAD_COMMIT and
         cur[E + "src/metrix_e1v1b/interpretations.py"] == git_blob(TREE, E + "src/metrix_e1v1b/interpretations.py") and
         cur[E + "tests/test_damage_data.py"] == git_blob(HEAD_COMMIT, E + "tests/test_damage_data.py") and
         cur[E + "tests/test_testgate.py"] == git_blob(HEAD_COMMIT, E + "tests/test_testgate.py"),
         "now (file reads): the old-tests clone is at f05fe70 with TREE's interpretations.py and HEAD's two test files")
runs = re.findall(r"^(=+ short test summary info =+\n.*?)?^(\d+ failed, )?(\d+) passed in [\d.]+s\nexit=(\d)$", ot, flags=re.M | re.S)
failed = re.findall(r"^FAILED tests/(\S+?)::(\S+)", ot, flags=re.M)
summ = re.findall(r"^((?:\d+ failed, )?\d+ passed) in [\d.]+s\nexit=(\d)$", ot, flags=re.M)
print("  run summaries: %s" % summ)
print("  FAILED (old tests on the new interpretations.py): %s" % failed)
T.ok(summ == [("3 failed, 24 passed", "1"), ("27 passed", "0")], "old tests on new code: 3 failed, 24 passed; after the sync: "
     "27 passed (same 27 tests)")
wt2 = re.findall(r"^write-tree ([0-9a-f]{40})$", ot, flags=re.M)
r = run(["git", "diff", "--name-status", wt2[0], TREE, "--"] + CODE)
show("git diff --name-status %s %s -- %s" % (wt2[0], TREE, " ".join(CODE)), r.stdout)
T.ok(not r.stdout.strip(), "the post-sync run's write-tree == TREE in src, tests, run_v1b.py")
for fn, test in failed:
    blk = ot.split("_ %s _" % test)[1].split("\n_")[0] if ("_ %s _" % test) in ot else ""
    why = [ln.strip() for ln in blk.split("\n") if ln.startswith(">")]
    print("  %s::%s fails at: %s" % (fn, test, why))
print()

print("== C(2): HEAD -> TREE differences of the three synced test files (ast) ==")


def split_doc(f):
    doc = ast.get_docstring(f, clean=False)
    g = ast.parse(ast.unparse(f)).body[0]
    if doc is not None:
        g.body = g.body[1:] or [ast.Pass()]
    return doc, ast.dump(g, include_attributes=False).replace("name='%s'" % f.name, "name='<fn>'", 1)


changed_code, doc_only, added, removed, moddoc = [], [], [], [], []
for p in SYNCED:
    mh, mt = ast.parse(git_blob(HEAD_COMMIT, p).decode()), ast.parse(git_blob(TREE, p).decode())
    base = os.path.basename(p)
    if ast.get_docstring(mh, clean=False) != ast.get_docstring(mt, clean=False):
        moddoc.append(base)
    fh_ = {n.name: n for n in mh.body if isinstance(n, ast.FunctionDef)}
    ft_ = {n.name: n for n in mt.body if isinstance(n, ast.FunctionDef)}
    other_h = [ast.dump(n) for n in mh.body if not isinstance(n, ast.FunctionDef) and not
               (isinstance(n, ast.Expr) and isinstance(getattr(n, "value", None), ast.Constant) and n is mh.body[0])]
    other_t = [ast.dump(n) for n in mt.body if not isinstance(n, ast.FunctionDef) and not
               (isinstance(n, ast.Expr) and isinstance(getattr(n, "value", None), ast.Constant) and n is mt.body[0])]
    T.ok(other_h == other_t and list(fh_) == [k for k in fh_] and
         [k for k in fh_ if k in ft_] == [k for k in ft_ if k in fh_],
         "%s: imports and other top-level statements unchanged; function order kept" % base)
    for k in fh_:
        if k not in ft_:
            removed.append((base, k))
    for k in ft_:
        if k not in fh_:
            added.append((base, k))
        else:
            dh, ch = split_doc(fh_[k])
            dt, ct = split_doc(ft_[k])
            if ch != ct:
                changed_code.append((base, k))
            elif dh != dt:
                doc_only.append((base, k))
print("  module docstring changed: %s" % moddoc)
print("  functions removed: %s" % removed)
print("  functions added: %s" % added)
print("  functions whose code changed: %s" % changed_code)
print("  functions whose docstring only changed: %s" % doc_only)
# a removed + added pair in the same file is a rename: compare the added one with the failing old one
renames = []
for (b1, k1) in removed:
    for (b2, k2) in added:
        if b1 == b2:
            renames.append((b1, k1, k2))
print("  renames (removed -> added, same file): %s" % renames)
code_set = sorted([(b, k) for b, k in changed_code] + [(b, k1) for b, k1, _ in renames])
fail_set = sorted((f, t) for f, t in failed)
T.ok(code_set == fail_set and len(renames) == len(removed) == len(added) == 1,
     "the tests whose code changed (rename counted by its old name) == the 3 tests that fail with the old files on the new "
     "interpretations.py, one to one: %s" % code_set)
T.ok(sorted(doc_only) == [("test_damage_data.py", "test_test_builders_refuse_in_the_current_state"),
                          ("test_run_v1b.py", "test_14_on_a_real_smoke_output")] and moddoc == ["test_testgate.py"],
     "the other changes are docstrings only (two function docstrings, the module docstring of test_testgate.py)")
for b, k in changed_code + [(b, k2) for b, _, k2 in renames]:
    p = E + "tests/" + b
    for rev, lab in ((HEAD_COMMIT, "HEAD"), (TREE, "TREE")):
        mod = ast.parse(git_blob(rev, p).decode())
        fns = [n for n in mod.body if isinstance(n, ast.FunctionDef) and n.name in (k,) + tuple(x[1] for x in renames if x[2] == k)]
        for f in fns:
            body = f.body[1:] if ast.get_docstring(f) is not None else f.body
            print("  --- %s %s::%s (code without docstring):" % (lab, b, f.name))
            print("\n".join("      " + ln for st_ in body for ln in ast.unparse(st_).split("\n")))
T.summary()
