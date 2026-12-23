# Item 5 (data-auditor, E1-V1 IMPLEMENTATION stage A, round 1): static reading of the Executor's staged code
# (git index, tree 6f7972fd...) for TEST paths. The modules are parsed with ast from `git show :<path>`; nothing
# of the Executor is imported or executed. Printed: every function of damage_data.py, leakage.py, data.py, frozen.py,
# names.py that mentions a TEST source, TEST file or TEST builder; the call sites of the generic readers
# (_rows_of_split, _read_items) and of the TEST builders; the first statement of every TEST builder; whether
# verify_authorization ends in an unconditional raise; and the parquet / eval_sets accesses.
import ast
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ia_lib import REPO  # noqa: E402

MODS = ["damage_data", "leakage", "data", "frozen", "names", "approvals", "interpretations", "_cli", "errors"]
SRC = "metrix/e1-v1/src/metrix_e1v1/%s.py"
TEST_FUNCS = {"build_d1_test", "build_d2_test", "run_test_part"}


def staged(path):
    return subprocess.run(["git", "-C", REPO, "show", ":" + path], capture_output=True, check=True).stdout.decode("utf-8")


def call_name(node):
    f = node.func
    if isinstance(f, ast.Name):
        return f.id
    if isinstance(f, ast.Attribute):
        return f.attr
    return None


def src_of(text, node):
    return ast.get_source_segment(text, node).replace("\n", " ")


def main():
    tree_id = subprocess.run(["git", "-C", REPO, "write-tree"], capture_output=True, check=True, text=True).stdout.strip()
    print(f"git index tree {tree_id} (expected 6f7972fd1747ff0754032df3ca998c93d6d88263)")
    calls = []
    funcs = {}
    for m in MODS:
        text = staged(SRC % m)
        tree = ast.parse(text)
        for fn in [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]:
            funcs[(m, fn.name)] = (fn, text)
            for c in [n for n in ast.walk(fn) if isinstance(n, ast.Call)]:
                calls.append((m, fn.name, call_name(c), src_of(text, c), c.lineno))
        # module-level calls
        for node in tree.body:
            if not isinstance(node, (ast.FunctionDef, ast.ClassDef)):
                for c in [n for n in ast.walk(node) if isinstance(n, ast.Call)]:
                    calls.append((m, "<module>", call_name(c), src_of(text, c), c.lineno))

    print("\n== call sites of the generic readers and the TEST builders (module.function:line  call)")
    for m, f, name, s, ln in calls:
        if name in TEST_FUNCS or name in ("_rows_of_split", "_read_items", "parquet_rows", "count_rows", "read_table",
                                          "ParquetFile", "read_metadata", "iter_batches", "build_d1_dev", "build_d2_dev",
                                          "verify_authorization"):
            print(f"  {m}.{f}:{ln}  {s[:160]}")

    print("\n== first statement (after the docstring) of each TEST builder")
    for (m, f), (fn, text) in sorted(funcs.items()):
        if f in TEST_FUNCS:
            body = [b for b in fn.body if not (isinstance(b, ast.Expr) and isinstance(getattr(b, "value", None), ast.Constant))]
            print(f"  {m}.{f}: {src_of(text, body[0])}")

    print("\n== verify_authorization: statements in order")
    fn, text = funcs[("leakage", "verify_authorization")]
    for b in fn.body:
        if isinstance(b, ast.Expr) and isinstance(b.value, ast.Constant):
            continue
        kind = type(b).__name__
        print(f"  line {b.lineno} {kind}: {src_of(text, b)[:150]}")
    last = fn.body[-1]
    print(f"  last statement is an unconditional raise: {isinstance(last, ast.Raise)}")

    print("\n== who calls the TEST builders (outside their own definitions)")
    callers = [(m, f, ln, s) for m, f, name, s, ln in calls if name in TEST_FUNCS]
    for m, f, ln, s in callers:
        print(f"  {m}.{f}:{ln}  {s[:160]}")
    if not callers:
        print("  none in the staged src modules")

    print("\n== arguments of the generic readers at each call site")
    for m, f, name, s, ln in calls:
        if name in ("_rows_of_split", "_read_items", "parquet_rows"):
            print(f"  {m}.{f}:{ln}  {s[:160]}")

    print("\n== command-line entry points (argparse sub-commands / main)")
    for m in ("data", "leakage"):
        text = staged(SRC % m)
        for line_no, line in enumerate(text.splitlines(), 1):
            if "add_parser(" in line or "a.cmd ==" in line or line.startswith("def main"):
                print(f"  {m}:{line_no}  {line.strip()}")
    wrapper = staged("metrix/e1-v1/src/metrix/e1_v1/check_leakage.py")
    print("  metrix/e1_v1/check_leakage.py:", " | ".join(l.strip() for l in wrapper.splitlines() if l.strip() and not l.startswith("#")))

    print("\n== string constants naming TEST files or TEST sources in the staged modules")
    for m in MODS:
        text = staged(SRC % m)
        for node in ast.walk(ast.parse(text)):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and len(node.value) < 80 and \
                    any(k in node.value for k in ("test_qa", "general_test", "d2_test", "test-00000", "test_source", "'test'")):
                print(f"  {m}:{node.lineno}  {node.value!r}")


if __name__ == "__main__":
    main()
