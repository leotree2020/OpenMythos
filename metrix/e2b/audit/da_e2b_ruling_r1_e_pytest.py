"""data-auditor, E2B implementation-ruling patch, round 1, item R5: the test evidence
metrix/e2b/reports/ruling/ruling_pytest.txt (read from the staged tree). The write-tree it records has the same
subtree objects as the reviewed tree for metrix/e2b/src, metrix/e2b/tests and metrix/e2b/run_e2b.py; pyflakes exit 0
with no output; pytest 70 passed, 0 failed; the two current-state tests PASSED; the collected test ids match the
test functions the auditor finds (ast) in the staged tests. The tests are not run here (Executor code is not run).
"""
import ast
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import da_e2b_ruling_r1_lib as L  # noqa: E402

V = L.Verdicts()
T = L.REVIEWED_TREE
EV = L.E2B + "/reports/ruling/ruling_pytest.txt"
print("# R5 -- test evidence %s (staged blob). Host vm (CPU only)." % EV)
print()
L.sh(["git", "write-tree"])
L.sh(["git", "rev-parse", "%s:%s" % (T, EV)])
text = L.blob_bytes(T, EV).decode("utf-8")
with open(os.path.join(L.ROOT, EV), "rb") as f:
    V.add("working-tree file = staged blob", f.read() == text.encode("utf-8"))
lines = text.splitlines()
print("lines in the evidence file: %d" % len(lines))


def after(cmd_prefix):
    """The output lines of the first recorded command starting with cmd_prefix, up to its 'exit=' line."""
    for i, line in enumerate(lines):
        if line.startswith("$ ") and cmd_prefix in line:
            out = []
            for x in lines[i + 1:]:
                if x.startswith("exit="):
                    return line, out, x
                out.append(x)
    return None, None, None


cmd, out, ex = after("git rev-parse HEAD")
print(cmd, out, ex)
V.add("recorded HEAD = dd23a4e", out == [L.HEAD_EXPECTED] and ex == "exit=0")
cmd, out, ex = after("git write-tree")
print(cmd, out, ex)
rec_tree = out[0] if out else None
V.add("a write-tree is recorded", rec_tree is not None and re.fullmatch(r"[0-9a-f]{40}", rec_tree or ""), rec_tree)
L.sh(["git", "cat-file", "-t", rec_tree])
for sub in (L.E2B + "/src", L.E2B + "/tests", L.E2B + "/run_e2b.py", L.E2B + "/.gitignore"):
    a, b = L.blob_id(rec_tree, sub), L.blob_id(T, sub)
    print("  %-26s recorded tree %s | reviewed tree %s" % (sub, a, b))
    V.add("%s: subtree/blob of the recorded tree = of the reviewed tree" % sub, a is not None and a == b)
L.sh(["git", "diff", "--stat", rec_tree, T])
cmd, out, ex = after("git diff --stat -- metrix/e2b/src")
print(cmd, out, ex)
V.add("recorded working-tree vs index diff over the code: empty, exit 0", out == [] and ex == "exit=0")

cmd, out, ex = after("-m pyflakes")
print(cmd, "| output lines:", out, "|", ex)
V.add("pyflakes over src, run_e2b.py, tests (and reports/impl): no output, exit=0",
      out == [] and ex == "exit=0" and all(p in cmd for p in ("metrix/e2b/src", "metrix/e2b/run_e2b.py", "metrix/e2b/tests")))

cmd, out, ex = after("-m pytest")
print(cmd, "| exit line:", ex)
V.add("pytest run over metrix/e2b/tests, exit=0", cmd is not None and cmd.rstrip().endswith("metrix/e2b/tests")
      and ex == "exit=0")
collected = [x for x in out if x.startswith("collecting ... collected")]
print(collected)
V.add("collected 70 items", collected == ["collecting ... collected 70 items"])
res = []
for x in out:
    # node ids may contain spaces (parametrised ids): the status word is the one before the trailing '[ nn%]'
    m = re.match(r"^(metrix/e2b/tests/\S+?\.py)::(.+?) (PASSED|FAILED|ERROR|SKIPPED|XFAIL|XPASS)\s+\[\s*\d+%\]\s*$", x)
    if m:
        res.append((m.group(1), m.group(2), m.group(3)))
counts = {}
for _, _, s in res:
    counts[s] = counts.get(s, 0) + 1
print("per-test result lines:", len(res), counts)
V.add("70 result lines, all PASSED (0 FAILED / ERROR / SKIPPED / XFAIL)", len(res) == 70 and counts == {"PASSED": 70})
summary = [x for x in out if re.match(r"^=+ .* in [\d.]+s", x)]
print("summary line:", summary)
V.add("final summary '70 passed' with no failed / error", len(summary) == 1 and re.search(r"=+ 70 passed in ", summary[0])
      and not re.search(r"failed|error", summary[0]))
for name in ("test_current_state_refuses_every_test_path", "test_current_state_commands_refuse_and_write_nothing"):
    hit = [r for r in res if r[0].endswith("test_testgate.py") and r[1] == name]
    V.add("%s PASSED" % name, len(hit) == 1 and hit[0][2] == "PASSED", repr(hit))

print()
print("## the collected ids against the test functions of the staged tests (ast)")
tests_dir = L.E2B + "/tests"
files = [x.split("\t")[1] for x in L.git("ls-tree", "-r", T, "--", tests_dir).splitlines()]
mine = {}
for p in files:
    if not (p.split("/")[-1].startswith("test_") and p.endswith(".py")):
        continue
    t = ast.parse(L.blob_bytes(T, p).decode("utf-8"))
    for n in t.body:
        if isinstance(n, ast.FunctionDef) and n.name.startswith("test"):
            k = 1
            for d in n.decorator_list:
                if (isinstance(d, ast.Call) and ast.unparse(d.func).endswith("parametrize") and len(d.args) >= 2
                        and isinstance(d.args[1], (ast.List, ast.Tuple))):
                    k *= len(d.args[1].elts)
            mine[(p, n.name)] = k
        elif isinstance(n, ast.ClassDef) and n.name.startswith("Test"):
            for m in n.body:
                if isinstance(m, ast.FunctionDef) and m.name.startswith("test"):
                    mine[(p, n.name + "::" + m.name)] = 1
coll = {}
for p, nid, _ in res:
    base = nid.split("[")[0]
    coll[(p, base)] = coll.get((p, base), 0) + 1
print("test functions found by ast: %d (expanded by literal parametrize lists: %d); collected ids: %d over %d functions"
      % (len(mine), sum(mine.values()), len(res), len(coll)))
for k in sorted(set(mine) | set(coll)):
    if mine.get(k) != coll.get(k):
        print("  differs: %s ast %s collected %s" % (k, mine.get(k), coll.get(k)))
V.add("the collected test ids = the auditor's test functions with their parametrisations (70)",
      mine == coll and sum(mine.values()) == 70)
print()
ok = V.summary("R5")
