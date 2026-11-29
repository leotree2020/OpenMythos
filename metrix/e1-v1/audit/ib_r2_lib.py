# Data-auditor helpers for E1-V1 IMPLEMENTATION stage B, first work commit, round 2 (the last round, Task Order 9).
# Review object: git index tree 08ecca00538a53479dbb45f6418e7090d7718003 (HEAD 75361f67f619326124639a4e2d2ec5a62ea77410);
# round-1 tree 6e4ff30388060905943e23aec83fdcf0c6bceb16.
# Written by the data-auditor from the frozen protocol text (metrix/e1-v1/METRIX_E1V1_PROTOCOL.md) and the frozen JSON
# files. Nothing of metrix/e1-v1/src, metrix/e1-v1/tests, metrix/e1-v1/reports or metrix/e1-pilot is imported, called
# or copied: Executor files are only read as bytes from git blobs (and parsed with the standard library `ast` where
# their structure is checked). No tokenizer and no model is loaded in round 2. No TEST is generated, read or counted.
import ast
import hashlib
import json
import os
import subprocess

AUDIT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(AUDIT, "..", "..", ".."))
V1 = os.path.join(REPO, "metrix", "e1-v1")
STDOUT = os.path.join(AUDIT, "stdout", "impl_b")

FREEZE = "9a19e70e1bc16130368caa00bd1bf6fbc126bc8c"
HEAD = "75361f67f619326124639a4e2d2ec5a62ea77410"
TREE_R1 = "6e4ff30388060905943e23aec83fdcf0c6bceb16"
TREE_R2 = "08ecca00538a53479dbb45f6418e7090d7718003"
P = "metrix/e1-v1/"
SRC = P + "src/metrix_e1v1/"
TESTS = P + "tests/"
CASES = P + "reports/impl/b/cases/"
FROZEN_FILES = ["METRIX_E1V1_PROTOCOL.md", "DATA_MANIFEST.json", "SPLIT_MANIFEST.json", "DOSE_SPACE.json",
                "DAMAGE_MANIFEST.json"]


def git(*args):
    return subprocess.run(["git", "-C", REPO] + list(args), capture_output=True, check=True).stdout


def blob(rev, path):
    """Bytes of `path` (repository-relative) in commit or tree `rev`."""
    return git("cat-file", "blob", "%s:%s" % (rev, path))


def blob_id(rev, path):
    return git("rev-parse", "%s:%s" % (rev, path)).decode().strip()


def frozen_json(name):
    return json.loads(blob(FREEZE, P + name).decode("utf-8"))


def frozen_protocol_text():
    return blob(FREEZE, P + "METRIX_E1V1_PROTOCOL.md").decode("utf-8")


def sha(b):
    return hashlib.sha256(b).hexdigest()


def file_sha(path):
    with open(path, "rb") as f:
        return sha(f.read())


def module_ast(rev, path):
    return ast.parse(blob(rev, path).decode("utf-8"))


def functions(tree):
    """{name: FunctionDef} of the module's top-level functions and of functions nested one level (closures)."""
    out = {}
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            out.setdefault(node.name, node)
    return out


def strip_docstrings(tree):
    """A copy of the module AST without docstrings (module, class and function docstrings)."""
    tree = ast.parse(ast.unparse(tree))
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            b = node.body
            if b and isinstance(b[0], ast.Expr) and isinstance(b[0].value, ast.Constant) and isinstance(b[0].value.value, str):
                node.body = b[1:] or [ast.Pass()]
    return ast.dump(tree)


def code_without_docstring(fn):
    """ast.unparse of a function with its docstring removed (for comparing code across trees)."""
    fn = ast.parse(ast.unparse(fn)).body[0]
    b = fn.body
    if b and isinstance(b[0], ast.Expr) and isinstance(b[0].value, ast.Constant) and isinstance(b[0].value.value, str):
        fn.body = b[1:] or [ast.Pass()]
    return ast.unparse(fn)


class Checker:
    def __init__(self):
        self.ok = True

    def __call__(self, cond, what):
        out(("OK   " if cond else "FAIL ") + what)
        self.ok = self.ok and bool(cond)
        return bool(cond)

    def result(self):
        out("RESULT:", "PASS" if self.ok else "FAIL")
        return 0 if self.ok else 1


def out(*a):
    print(*a, flush=True)
