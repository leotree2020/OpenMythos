# ib_r2_3: round-2 item 3, no code path of the round-2 change generates, reads or counts a TEST (data-auditor, E1-V1
# IMPLEMENTATION stage B, first work commit, round 2). Static only: the Executor's files are read as git blobs and
# parsed with `ast`; nothing is imported or run, no TEST file is opened.
#  1. the added / removed lines of src/ and tests/ between the two trees, scanned for TEST names and file access.
#  2. per changed module: functions added / removed / changed (code without docstrings); module-level changes.
#  3. every call, attribute and string constant inside the added or changed functions, flagged for file access and
#     TEST names.
#  4. the TEST refusals still in place: evaluate.evaluate_model's first statement; PENDING interpretations make
#     pending_problem() non-None and leakage uses it.
#  5. test_st12.py: the change is the module docstring only (MINOR-2 of round 1), and its text.
import ast
import difflib
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ib_r2_lib as L  # noqa: E402

check = L.Checker()
TEST_RE = re.compile(r"test_qa|general_test|d2_test|eval_sets|test\.parquet|TEST_FILES|TEST_SOURCE|d1_test|split\s*=\s*['\"]test|['\"]test['\"]|testgate|run_test_part|build_d[12]_test|TestAuthorization", re.I)
IO_RE = re.compile(r"\bopen\(|read_bytes|read_text|write_bytes|write_text|torch\.load|torch\.save|iterdir|\.glob\(|listdir|parquet|pyarrow|shutil|os\.symlink|unlink|Path\(")

L.out("== 1. added / removed lines of src/ and tests/ (git diff %s %s)" % (L.TREE_R1[:12], L.TREE_R2[:12]))
d = L.git("diff", "-U0", L.TREE_R1, L.TREE_R2, "--", L.P + "src", L.P + "tests").decode("utf-8")
cur, added, removed = None, [], []
for line in d.splitlines():
    if line.startswith("+++ b/"):
        cur = line[6:]
    elif line.startswith("+") and not line.startswith("+++"):
        added.append((cur, line[1:]))
    elif line.startswith("-") and not line.startswith("---"):
        removed.append((cur, line[1:]))
L.out("added lines %d, removed lines %d" % (len(added), len(removed)))
for kind, rows in (("+", added), ("-", removed)):
    for f, text in rows:
        tags = []
        if TEST_RE.search(text):
            tags.append("TEST-name")
        if IO_RE.search(text):
            tags.append("file-access")
        if tags:
            L.out("  %s %-40s [%s] %s" % (kind, f.replace(L.P, ""), ",".join(tags), text.strip()))
test_hits = [(f, t) for f, t in added if TEST_RE.search(t)]
L.out("added lines with a TEST name:", len(test_hits))
check(all(f == L.TESTS + "test_st12.py" or f == L.SRC + "interpretations.py" for f, _ in test_hits),
      "added lines naming a TEST source are only in test_st12.py (docstring) or interpretations.py (V1-I17 text)")
io_hits = [(f, t) for f, t in added if IO_RE.search(t)]
check(all(f in (L.TESTS + "test_train.py", L.SRC + "train.py") for f, _ in io_hits),
      "added lines with file access are only in train.py / test_train.py (checkpoint save; tmp_path; torch.load of the saved checkpoint)")

L.out("== 2. changed modules: functions added / removed / changed (code without docstrings)")
FILES = [L.SRC + "train.py", L.SRC + "iso.py", L.SRC + "interpretations.py", L.TESTS + "test_train.py", L.TESTS + "test_st12.py"]
new_or_changed = {}
for f in FILES:
    t1, t2 = L.module_ast(L.TREE_R1, f), L.module_ast(L.TREE_R2, f)
    top1 = {n.name: n for n in t1.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    top2 = {n.name: n for n in t2.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    add = sorted(set(top2) - set(top1))
    rem = sorted(set(top1) - set(top2))
    chg = sorted(n for n in set(top1) & set(top2) if L.code_without_docstring(top1[n]) != L.code_without_docstring(top2[n]))
    mod1 = [ast.unparse(n) for n in t1.body if not isinstance(n, (ast.FunctionDef, ast.ClassDef))]
    mod2 = [ast.unparse(n) for n in t2.body if not isinstance(n, (ast.FunctionDef, ast.ClassDef))]
    modchg = [x for x in difflib.unified_diff(mod1, mod2, lineterm="", n=0) if x[:1] in "+-" and x[:3] not in ("+++", "---")]
    L.out("-- %s: added %s, removed %s, code changed %s, module-level statements changed %d" % (
        f.replace(L.P, ""), add, rem, chg, len(modchg)))
    for x in modchg:
        L.out("     module-level %s" % (x[:300] + (" ..." if len(x) > 300 else "")))
    for n in add + chg:
        new_or_changed[(f, n)] = top2[n]
check(sorted((f.replace(L.P, ""), n) for f, n in new_or_changed) == [
    ("src/metrix_e1v1/train.py", "dose_point_handler"), ("src/metrix_e1v1/train.py", "save_checkpoint"),
    ("tests/test_train.py", "test_3_dose_point_handler_saves_in_place_by_6_7"),
    ("tests/test_train.py", "test_full_checkpoint_stores_the_tied_embedding_once")],
    "new or changed functions: train.dose_point_handler, train.save_checkpoint, and the two new tests in test_train.py")

L.out("== 3. calls, attributes and strings inside the new or changed functions")
for (f, n), node in sorted(new_or_changed.items(), key=lambda kv: kv[0]):
    calls = sorted({ast.unparse(c.func) for c in ast.walk(node) if isinstance(c, ast.Call)})
    strs = sorted({c.value for c in ast.walk(node) if isinstance(c, ast.Constant) and isinstance(c.value, str)
                   and c is not (node.body[0].value if isinstance(node.body[0], ast.Expr) else None)})
    names = sorted({c.id for c in ast.walk(node) if isinstance(c, ast.Name)})
    L.out("-- %s :: %s" % (f.replace(L.P, ""), n))
    L.out("   calls:  ", calls)
    L.out("   names:  ", names)
    L.out("   strings:", [s if len(s) < 90 else s[:90] + "..." for s in strs])
    flagged = [c for c in calls if IO_RE.search(c + "(")] + [s for s in strs if TEST_RE.search(s)] + [x for x in names if TEST_RE.search(x)]
    L.out("   flagged:", flagged)
    if n == "dose_point_handler":
        check(not flagged, "dose_point_handler: no file access of its own and no TEST name (evaluate and acquisition are given by the caller)")
    if n == "save_checkpoint":
        check(set(c for c in calls if IO_RE.search(c + "(")) == {"Path", "torch.save"} and not [s for s in strs if TEST_RE.search(s)],
              "save_checkpoint: file access only Path(ckpt_dir) and torch.save of the checkpoint; no TEST name")
        check(L.code_without_docstring(node).count("model.state_dict()") == 1 and "sd = model.state_dict()" in ast.unparse(node),
              "save_checkpoint: the round-2 change is `sd = model.state_dict()` (no data read)")
    if n == "test_3_dose_point_handler_saves_in_place_by_6_7":
        check("evaluate=lambda m: {'stub': True}" in ast.unparse(node) and "ckpt_dir=tmp_path" in ast.unparse(node)
              and not [s for s in strs if TEST_RE.search(s)],
              "test_3_dose_point_handler...: evaluation is a stub, checkpoints go to tmp_path, data are the data_rows fixture; no TEST name")
        check(set(c for c in calls if IO_RE.search(c + "(")) == {"tmp_path.iterdir"}, "  its only file access: tmp_path.iterdir()")
    if n == "test_full_checkpoint_stores_the_tied_embedding_once":
        check(set(c for c in calls if IO_RE.search(c + "(")) == {"torch.load"} and "torch.load(info['path']" in ast.unparse(node)
              and not [s for s in strs if TEST_RE.search(s)],
              "test_full_checkpoint...: its only file access is torch.load of the checkpoint it just wrote to tmp_path; no TEST name")
L.out("the data_rows fixture (conftest.py, unchanged blob) is the set of generated non-TEST files:")
conf = L.module_ast(L.TREE_R2, L.TESTS + "conftest.py")
dr = [n for n in conf.body if isinstance(n, ast.FunctionDef) and n.name == "data_rows"][0]
for line in L.code_without_docstring(dr).splitlines():
    L.out("   | " + line)
dhash = L.blob(L.TREE_R2, L.TESTS + "test_data_hashes.py").decode("utf-8")
check("assert not any((generated[\"dir\"] / n).exists() for n in D.TEST_FILES)" in dhash,
      "test_data_hashes.py (unchanged) asserts that no TEST file is among the generated files")

L.out("== 4. TEST refusals still in place (unchanged modules, read)")
ev = L.module_ast(L.TREE_R2, L.SRC + "evaluate.py")
em = [n for n in ev.body if isinstance(n, ast.FunctionDef) and n.name == "evaluate_model"][0]
first = em.body[1] if isinstance(em.body[0], ast.Expr) else em.body[0]
L.out("evaluate_model first statement:", ast.unparse(first).replace("\n", " "))
check(isinstance(first, ast.If) and ast.unparse(first.test) == "split != 'dev'" and isinstance(first.body[0], ast.Raise),
      "evaluate.evaluate_model refuses every split except 'dev' before anything else")
lk = L.blob(L.TREE_R2, L.SRC + "leakage.py").decode("utf-8")
uses = [ln.strip() for ln in lk.splitlines() if "pending_problem" in ln]
L.out("leakage.py lines using pending_problem:", uses)
va = [n for n in ast.parse(lk).body if isinstance(n, ast.FunctionDef) and n.name == "verify_authorization"]
va_src = L.code_without_docstring(va[0]) if va else ""
for line in va_src.splitlines():
    L.out("   | " + line)
check(bool(uses) and "problem = INT.pending_problem()\n    if problem:\n        raise ImplementationFail('TEST path refused: %s' % problem)" in va_src
      and va_src.rstrip().endswith("raise ImplementationFail(STAGE_A_REFUSAL)"),
      "leakage.verify_authorization (unchanged) refuses while an interpretation is PENDING (V1-I7..I17), and otherwise still refuses (STAGE_A_REFUSAL)")
trn = L.blob(L.TREE_R2, L.SRC + "train.py").decode("utf-8")
check(not TEST_RE.search(trn), "train.py (round 2) names no TEST file, split or gate")

L.out("== 5. test_st12.py: module docstring only")
s1, s2 = L.module_ast(L.TREE_R1, L.TESTS + "test_st12.py"), L.module_ast(L.TREE_R2, L.TESTS + "test_st12.py")
check(L.strip_docstrings(s1) == L.strip_docstrings(s2), "test_st12.py: ASTs without docstrings equal (no code change)")
for x in difflib.unified_diff(ast.get_docstring(s1, clean=False).splitlines(), ast.get_docstring(s2, clean=False).splitlines(), lineterm="", n=0):
    L.out("   " + x)
doc2 = ast.get_docstring(s2, clean=False)
check("reads eval_sets.jsonl line by line, decodes its DEV rows and matches the\n    test rows on their row-prefix bytes only, counting them" in doc2,
      "the docstring now states the row-prefix match and count of eval_sets.jsonl (round-1 MINOR-2)")
ref = "reports/impl/IMPL_B_REPORT.md"
present = bool(L.git("ls-tree", "--name-only", L.TREE_R2, L.P + ref).strip())
L.out("observation: %s (named by the docstring) in the round-2 tree: %s" % (ref, present))

sys.exit(check.result())
