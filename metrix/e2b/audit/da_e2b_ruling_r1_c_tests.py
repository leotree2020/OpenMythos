"""data-auditor, E2B implementation-ruling patch, round 1, item R3: tests/test_testgate.py at work commit 1 (45b50f6)
and in the staged tree, function by function (ast). Only the parts tied to the two current-state tests may change
(each changed assertion and descriptive text listed); every other function identical; the number of tests unchanged.
Also: the other test files of metrix/e2b/tests/ have the same blobs.
"""
import ast
import difflib
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import da_e2b_ruling_r1_lib as L  # noqa: E402

V = L.Verdicts()
T, B = L.REVIEWED_TREE, L.BASE
CUR = ["test_current_state_refuses_every_test_path", "test_current_state_commands_refuse_and_write_nothing"]
print("# R3 -- tests/test_testgate.py at 45b50f6 vs the staged tree %s. Host vm (CPU only)." % T)
print()
L.sh(["git", "write-tree"])
L.sh(["git", "diff", "--stat", B, T, "--", L.E2B + "/tests"])
L.sh(["git", "diff", B, T, "--", L.TESTGATE])
osrc, nsrc = L.blob_bytes(B, L.TESTGATE).decode(), L.blob_bytes(T, L.TESTGATE).decode()
ot, nt = ast.parse(osrc), ast.parse(nsrc)

# other test files
ls_b = L.git("ls-tree", "-r", B, "--", L.E2B + "/tests").splitlines()
ls_t = L.git("ls-tree", "-r", T, "--", L.E2B + "/tests").splitlines()
other_b = sorted(x for x in ls_b if not x.endswith("\t" + L.TESTGATE))
other_t = sorted(x for x in ls_t if not x.endswith("\t" + L.TESTGATE))
V.add("every other file under tests/ has the same path and blob (%d files)" % len(other_t), other_b == other_t)


def units(tree):
    """Every function (nested ones by qualified name) -> its node."""
    u = {}

    def walk(node, prefix):
        for c in ast.iter_child_nodes(node):
            if isinstance(c, (ast.FunctionDef, ast.AsyncFunctionDef)):
                u[prefix + c.name] = c
                walk(c, prefix + c.name + ".")
            elif isinstance(c, ast.ClassDef):
                walk(c, prefix + c.name + ".")
            else:
                walk(c, prefix)
    walk(tree, "")
    return u


uo, un = units(ot), units(nt)
print()
print("## 1. functions")
print("functions at 45b50f6: %d, staged: %d" % (len(uo), len(un)))
same = sorted(k for k in uo if k in un and ast.dump(uo[k]) == ast.dump(un[k]))
changed = sorted(k for k in uo if k in un and ast.dump(uo[k]) != ast.dump(un[k]))
added = sorted(k for k in un if k not in uo)
removed = sorted(k for k in uo if k not in un)
print("identical (AST incl. decorators and docstrings): %d" % len(same))
print("changed:", changed)
print("added:", added, "removed:", removed)
V.add("no function added or removed", not added and not removed)
V.add("the only changed function is test_current_state_refuses_every_test_path", changed == [CUR[0]], repr(changed))
V.add("test_current_state_commands_refuse_and_write_nothing identical", CUR[1] in same)
segs_same = all(ast.get_source_segment(osrc, uo[k]) == ast.get_source_segment(nsrc, un[k]) for k in same)
V.add("every unchanged function is also identical as source text (comments inside included)", segs_same)
tests_o = [n.name for n in ot.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name.startswith("test")]
tests_n = [n.name for n in nt.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name.startswith("test")]
deco_o = {n.name: ast.dump(ast.Module(body=[], type_ignores=[])) if not n.decorator_list else
          [ast.dump(d) for d in n.decorator_list] for n in ot.body if isinstance(n, ast.FunctionDef)}
deco_n = {n.name: ast.dump(ast.Module(body=[], type_ignores=[])) if not n.decorator_list else
          [ast.dump(d) for d in n.decorator_list] for n in nt.body if isinstance(n, ast.FunctionDef)}
print("test functions: 45b50f6 %d, staged %d" % (len(tests_o), len(tests_n)))
V.add("number of test functions unchanged and same names in the same order (%d)" % len(tests_n), tests_o == tests_n)
V.add("decorators (parametrisation, fixtures) of every function unchanged", deco_o == deco_n)

print()
print("## 2. the changed function, statement by statement")
fo, fn = uo[CUR[0]], un[CUR[0]]
V.add("%s: signature unchanged" % CUR[0], ast.dump(fo.args) == ast.dump(fn.args))
do, dn = ast.get_docstring(fo, clean=False), ast.get_docstring(fn, clean=False)
print("docstring old:\n    " + do)
print("docstring new:\n    " + dn)
so = [ast.unparse(s) for s in fo.body[1:]]
sn = [ast.unparse(s) for s in fn.body[1:]]
sm = difflib.SequenceMatcher(a=so, b=sn, autojunk=False)
edits = []
for tag, i1, i2, j1, j2 in sm.get_opcodes():
    if tag == "equal":
        continue
    edits.append((tag, so[i1:i2], sn[j1:j2]))
    print("  %s" % tag)
    for x in so[i1:i2]:
        print("    - " + x)
    for x in sn[j1:j2]:
        print("    + " + x)
print("statements: old %d, new %d, unchanged %d" % (len(so), len(sn), sum(i2 - i1 for t, i1, i2, _, _ in
                                                                         sm.get_opcodes() if t == "equal")))
EXPECTED = [("replace",
             ["assert INT.pending() == PENDING_E2B",
              "assert INT.pending_problem() == 'interpretations not yet ruled by Review Gate: ' + ', '.join(PENDING_E2B)",
              "pend = 'TEST path refused: interpretations not yet ruled by Review Gate: E2B-I1, '"],
             ["assert INT.pending() == []",
              "assert INT.pending_problem() is None",
              "pend = 'TEST path refused: '"])]
V.add("the only statement changes: pending() == PENDING_E2B -> == []; pending_problem() == '<reason>' -> is None; "
      "pend (the expected refusal prefix) 'TEST path refused: interpretations not yet ruled ...: E2B-I1, ' -> "
      "'TEST path refused: '", edits == EXPECTED)
rest_same = [s for t, i1, i2, _, _ in sm.get_opcodes() if t == "equal" for s in so[i1:i2]]
print("unchanged statements of the function (the refusal checks themselves):")
for s in rest_same:
    print("    = " + s.replace("\n", "\n      "))
V.add("the four refusal checks (authorize, verify_authorization, verify, build_test_qa) are kept unchanged",
      len(rest_same) == 5 and sum("pytest.raises" in s for s in rest_same) == 4
      and any(s.startswith("a = LK.TestAuthorization(") for s in rest_same))

print()
print("## 3. module level outside the functions")
mo = [n for n in ot.body if not isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
mn = [n for n in nt.body if not isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
mo_d = [ast.dump(n) for n in mo[1:]]
mn_d = [ast.dump(n) for n in mn[1:]]
gone = [ast.unparse(n) for n in mo[1:] if ast.dump(n) not in mn_d]
new_ = [ast.unparse(n) for n in mn[1:] if ast.dump(n) not in mo_d]
print("module-level statements removed:", gone)
print("module-level statements added:", new_)
V.add("module level: only the constant PENDING_E2B removed, nothing added",
      gone == ["PENDING_E2B = ['E2B-I1', 'E2B-I2', 'E2B-I3', 'E2B-I4', 'E2B-I5', 'E2B-I6']"] and not new_)
users = sorted({f for f, n in uo.items() for x in ast.walk(n) if isinstance(x, ast.Name) and x.id == "PENDING_E2B"})
V.add("PENDING_E2B was used only by %s at 45b50f6" % CUR[0], users == [CUR[0]], repr(users))
V.add("PENDING_E2B no longer referenced in the staged file",
      not any(isinstance(x, ast.Name) and x.id == "PENDING_E2B" for x in ast.walk(nt)))
odoc, ndoc = ast.get_docstring(ot, clean=False), ast.get_docstring(nt, clean=False)
print("module docstring diff:")
dd = list(difflib.unified_diff(odoc.splitlines(), ndoc.splitlines(), lineterm="", n=0))
for line in dd:
    print("   " + line)
hunks = [x for x in dd if x.startswith("@@")]
V.add("module docstring: one changed passage (the current-state paragraph)", len(hunks) == 1 and
      "In the current state" in "\n".join(x for x in dd if x.startswith("+")), repr(hunks))
oc, nc = L.comments(osrc), L.comments(nsrc)
V.add("comments unchanged", oc == nc, "%d comments" % len(nc))
print()
print("## 4. the expectation changes follow from the state change (auditor's reading of the staged module)")
v1b_n, new = L.load_interpretations(T)
mp = L.my_pending(new, v1b_n)
print("auditor's PENDING list of the staged interpretations.py:", mp)
V.add("new expectation pending() == [] matches the auditor's PENDING list", mp == [])
# pending_problem's source (staged): open_ids = pending(); if open_ids: return <reason>; return None
pp = [n for n in ast.parse(new.src).body if isinstance(n, ast.FunctionDef) and n.name == "pending_problem"][0]
body = [s for s in pp.body if not (isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant))]
print("pending_problem body:", [ast.unparse(s).replace("\n", " / ") for s in body])
shape = (len(body) == 3 and ast.unparse(body[0]) == "open_ids = pending()" and isinstance(body[1], ast.If)
         and ast.unparse(body[1].test) == "open_ids" and isinstance(body[2], ast.Return)
         and isinstance(body[2].value, ast.Constant) and body[2].value.value is None)
V.add("new expectation pending_problem() is None follows from its source (returns None when pending() is empty)", shape)
print()
ok = V.summary("R3")
