# ib_4: TEST isolation, by reading code only (nothing of the Executor is imported or run; no TEST path is run).
# Scope: every file of metrix/e1-v1/tests/ and the src modules added or changed by the review tree
# 6e4ff30388060905943e23aec83fdcf0c6bceb16 relative to HEAD 75361f67. Read from the review tree (git cat-file).
#   1. which files the commit changes; data generation modules unchanged (blob ids equal);
#   2. per file, every line that touches files or TEST names (AST: calls of open / read / write / copy / symlink /
#      unlink / parquet / jsonl readers / the data-layer entry points; string constants naming TEST files, TEST
#      sources or the split "test");
#   3. test_st12.py (Review Gate ruling on stage A, item 4): how the two TEST sources (eval_sets.jsonl in mini_repo,
#      the D2 TEST parquet in inputs_copy) are placed and tampered; every flip() target;
#   4. evaluate.evaluate_model refuses split != "dev" as its first statement; iso / stats / gate_d have no file I/O.
import ast
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ib_lib as L  # noqa: E402

ok = True


def check(cond, what):
    global ok
    L.out(("OK   " if cond else "FAIL ") + what)
    ok = ok and bool(cond)


def tree_text(rel):
    return L.blob(L.TREE, "metrix/e1-v1/" + rel).decode("utf-8")


L.out("== 1. files of the commit (git diff --cached --name-status HEAD, under metrix/e1-v1/src and tests)")
st = L.git("diff", "--cached", "--name-status", "HEAD").decode().splitlines()
changed = [x for x in st if "metrix/e1-v1/src/" in x or "metrix/e1-v1/tests/" in x]
for x in changed:
    L.out("  " + x)
outside = [x for x in st if not x.split("\t")[-1].startswith("metrix/e1-v1/")]
check(not outside, "no staged change outside metrix/e1-v1/ (%d staged entries)" % len(st))
for mod in ("data.py", "names.py", "damage_data.py", "leakage.py", "frozen.py", "errors.py", "_cli.py"):
    a = L.git("rev-parse", "HEAD:metrix/e1-v1/src/metrix_e1v1/" + mod).decode().strip()
    b = L.git("rev-parse", L.TREE + ":metrix/e1-v1/src/metrix_e1v1/" + mod).decode().strip()
    check(a == b, "src/metrix_e1v1/%-16s unchanged by the commit (blob %s)" % (mod, b[:12]))

L.out("== 2. file access and TEST names (AST), per file")
test_files = sorted(x.split()[-1] for x in L.git("ls-tree", "-r", "--name-only", L.TREE, "metrix/e1-v1/tests/").decode().split()
                    if x.endswith(".py"))
src_changed = sorted(x.split("\t")[-1] for x in changed if "/src/" in x and x.endswith(".py"))
FILE_CALLS = {"open", "read_bytes", "read_text", "write_bytes", "write_text", "copyfile", "copytree", "copy", "symlink",
              "unlink", "rmtree", "read_table", "ParquetFile", "parquet_rows", "read_jsonl", "parse_jsonl", "load_data",
              "check_inputs", "verify", "generate", "fetch_inputs", "input_paths", "build_d1_test", "build_d2_test",
              "run_test_part", "verify_authorization", "build_d1_dev", "build_d2_dev", "count_rows", "_rows_of_split",
              "_read_items", "flip", "artificial_source", "evaluate_model", "check_file", "file_sha256", "load", "save",
              "torch.load", "torch.save", "mkdir", "iterdir", "glob", "listdir", "Path"}
TEST_WORDS = ("test_qa", "general_test", "d2_test", "eval_sets", "d1_source", "TEST_FILES", "test.parquet",
              "test-00000", "d1_test", "d2_test_source")


def callee(node):
    f = node.func
    if isinstance(f, ast.Name):
        return f.id
    if isinstance(f, ast.Attribute):
        if isinstance(f.value, ast.Name) and f.value.id == "torch":
            return "torch." + f.attr
        return f.attr
    return None


def scan(rel):
    text = tree_text(rel.replace("metrix/e1-v1/", ""))
    tree = ast.parse(text)
    lines = text.split("\n")
    hits = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and callee(node) in FILE_CALLS:
            hits.setdefault(node.lineno, set()).add("call:" + callee(node))
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            v = node.value
            words = [w for w in TEST_WORDS if w in v]
            if words or v == "test":
                for ln in range(node.lineno, getattr(node, "end_lineno", node.lineno) + 1):
                    if any(w in lines[ln - 1] for w in words) or (v == "test" and ('"test"' in lines[ln - 1] or "'test'" in lines[ln - 1])):
                        hits.setdefault(ln, set()).add("str:" + (",".join(words) if words else "test"))
                        break
        if isinstance(node, (ast.Name, ast.Attribute)):
            nm = node.id if isinstance(node, ast.Name) else node.attr
            if nm in ("TEST_FILES", "TEST_SOURCE_KEYS", "d1_source", "d2_test_file", "d1_test_split", "d2_test_rows"):
                hits.setdefault(node.lineno, set()).add("name:" + nm)
    return text, lines, hits


for rel in test_files + src_changed:
    text, lines, hits = scan(rel)
    L.out("-- %s (%d lines, %d flagged lines)" % (rel.replace("metrix/e1-v1/", ""), len(lines), len(hits)))
    for ln in sorted(hits):
        L.out("   %4d [%s] %s" % (ln, " ".join(sorted(hits[ln])), lines[ln - 1].strip()[:150]))

L.out("== 3. test_st12.py and the two TEST sources (Review Gate ruling on stage A, item 4)")
t = tree_text("tests/test_st12.py")
tt = ast.parse(t)
funcs = {n.name: n for n in ast.walk(tt) if isinstance(n, ast.FunctionDef)}


def src_of(name):
    return ast.get_source_segment(t, funcs[name])


mr = src_of("mini_repo")
check("os.symlink(fz.repo_root / ev, root / ev)" in mr and "copyfile" not in mr,
      "mini_repo: eval_sets.jsonl (D1 TEST rows) is a symlink to the original, not copied")
ic = src_of("inputs_copy")
check("if key in TEST_SOURCE_KEYS:\n            os.symlink(path, target)" in ic, "inputs_copy: the D2 TEST parquet (TEST_SOURCE_KEYS) is a symlink, not copied")
check('TEST_SOURCE_KEYS = ("d2_test_source",)' in t, "TEST_SOURCE_KEYS = ('d2_test_source',)")
ar = src_of("artificial_source")
check(ar.index("assert path.is_symlink()") < ar.index("path.unlink()") < ar.index("shutil.copyfile(stand_in, path)") < ar.index("flip(path)"),
      "artificial_source: asserts a symlink, unlinks it (the TEST source is not opened), copies the non-TEST stand-in, then flips")
L.out("every call of flip() / artificial_source() in test_st12.py:")
for n in ast.walk(tt):
    if isinstance(n, ast.Call) and callee(n) in ("flip", "artificial_source"):
        L.out("   %4d %s" % (n.lineno, ast.get_source_segment(t, n)))
tes = src_of("test_eval_sets_one_byte")
check("artificial_source(root / dp.d1_source, fz.repo_root / FZ.SPLIT_MANIFEST_REL)" in tes and "flip(" not in tes,
      "test_eval_sets_one_byte: eval_sets.jsonl replaced by SPLIT_MANIFEST.json bytes, never flipped in place")
tif = src_of("test_input_file_one_byte")
check("if key in TEST_SOURCE_KEYS:\n        artificial_source(paths[key], paths[\"d2_dev_source\"])" in tif,
      "test_input_file_one_byte: the D2 TEST parquet replaced by the DEV parquet bytes (one byte changed)")
check("TEST_SOURCE_KEYS" in tif and tif.count("flip(paths[key])") == 1, "test_input_file_one_byte: flip only in the else branch (non-TEST keys)")
L.out("tampering that remains on real-input copies: flip() on copied non-TEST inputs (inputs_copy), on the data copy, "
      "and on tokenizer_config.json of inputs_copy; the five frozen files inside the mini repository")
L.out("operations on the TEST sources that remain (through symlinks or the original paths): data.check_inputs -> "
      "frozen.check_file (whole-file sha256) and damage_data.parquet_rows (pyarrow footer metadata.num_rows):")
dd = tree_text("src/metrix_e1v1/damage_data.py")
dtree = ast.parse(dd)
for n in ast.walk(dtree):
    if isinstance(n, ast.FunctionDef) and n.name == "parquet_rows":
        seg = ast.get_source_segment(dd, n)
        L.out("   " + seg.replace("\n", "\n   "))
        check("metadata.num_rows" in seg and "read_table" not in seg, "parquet_rows reads only the footer metadata")

L.out("== 4. the new modules")
ev = tree_text("src/metrix_e1v1/evaluate.py")
et = ast.parse(ev)
em = [n for n in ast.walk(et) if isinstance(n, ast.FunctionDef) and n.name == "evaluate_model"][0]
body = [s for s in em.body if not (isinstance(s, ast.Expr) and isinstance(getattr(s, "value", None), ast.Constant))]
first = ast.get_source_segment(ev, body[0])
L.out("evaluate_model first statement:\n   " + first.replace("\n", "\n   "))
check(first.startswith('if split != "dev":') and "raise ImplementationFail" in first,
      "evaluate.evaluate_model: the first statement refuses every split except 'dev' (before smoke_subset or any data access)")
for mod in ("iso.py", "stats.py", "gate_d.py"):
    s = tree_text("src/metrix_e1v1/" + mod)
    calls = sorted({callee(n) for n in ast.walk(ast.parse(s)) if isinstance(n, ast.Call)} & {
        "open", "read_bytes", "read_text", "write_bytes", "write_text", "read_table", "ParquetFile", "read_jsonl",
        "parse_jsonl", "torch.load", "torch.save", "Path", "copyfile", "listdir", "glob"})
    imports = sorted({a.name for n in ast.walk(ast.parse(s)) if isinstance(n, (ast.Import, ast.ImportFrom))
                      for a in n.names} | {n.module for n in ast.walk(ast.parse(s)) if isinstance(n, ast.ImportFrom) and n.module})
    check(not calls, "%-10s no file I/O call (found: %s); imports %s" % (mod, calls, imports))

L.out("RESULT:", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
