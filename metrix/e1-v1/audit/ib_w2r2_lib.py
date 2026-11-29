# Data-auditor helpers for E1-V1 IMPLEMENTATION stage B, SECOND work commit, round 2 (prefix ib_w2r2_).
# Review object: git index tree 884f7d8b5e712a3238b3684691d1cba053b41caf (HEAD 31e6595b1a47a1cf839db78990168cc427e0bd55);
# round-1 tree 3b02b42fc769f4030a4b712c98052049cf60b60e.
# Written by the data-auditor. Frozen facts come from the protocol text and the four frozen JSON files of the freeze
# commit 9a19e70e1bc16130368caa00bd1bf6fbc126bc8c. Nothing of metrix/e1-v1/src, metrix/e1-v1/tests,
# metrix/e1-v1/reports or metrix/e1-pilot is imported, called, run or copied: Executor files are read only as bytes of
# git blobs (source and test files are parsed with the standard library `ast` or searched as text; case files are only
# hashed). No tokenizer, no model; no TEST generated, read or counted. Standard library only.
import ast
import hashlib
import json
import os
import re
import subprocess

AUDIT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(AUDIT, "..", "..", ".."))
V1 = os.path.join(REPO, "metrix", "e1-v1")
STDOUT = os.path.join(AUDIT, "stdout", "impl_b")

FREEZE = "9a19e70e1bc16130368caa00bd1bf6fbc126bc8c"
HEAD = "31e6595b1a47a1cf839db78990168cc427e0bd55"
TREE = "884f7d8b5e712a3238b3684691d1cba053b41caf"        # round 2 (this review)
TREE_R1 = "3b02b42fc769f4030a4b712c98052049cf60b60e"     # round 1
P = "metrix/e1-v1/"
SRC = P + "src/metrix_e1v1/"
TESTS = P + "tests/"
CASES2 = P + "reports/impl/b/cases2/"
CASE_FILES = ["gate_m_cases.json", "st11_case.json", "reported_values.json"]
FROZEN_FILES = ["METRIX_E1V1_PROTOCOL.md", "DATA_MANIFEST.json", "SPLIT_MANIFEST.json", "DOSE_SPACE.json",
                "DAMAGE_MANIFEST.json"]
REVIEW_DIR = P + "reviews/tree-%s/" % TREE


def git(*args, check=True):
    return subprocess.run(["git", "-C", REPO] + list(args), capture_output=True, check=check).stdout


def blob(rev, path):
    """Bytes of `path` (repository-relative) in commit or tree `rev`; None if absent."""
    r = subprocess.run(["git", "-C", REPO, "cat-file", "blob", "%s:%s" % (rev, path)], capture_output=True)
    return r.stdout if r.returncode == 0 else None


def blob_id(rev, path):
    """(mode, type, object id) of `path` in tree/commit `rev` from git ls-tree, or None."""
    line = git("ls-tree", rev, "--", path).decode().strip()
    if not line:
        return None
    meta, _ = line.split("\t", 1)
    return tuple(meta.split())


def tree_paths(rev, prefix):
    return git("ls-tree", "-r", "--name-only", rev, "--", prefix).decode().splitlines()


def sha(b):
    return hashlib.sha256(b).hexdigest()


def work_bytes(path):
    p = os.path.join(REPO, path)
    if not os.path.isfile(p):
        return None
    with open(p, "rb") as f:
        return f.read()


def frozen_json(name):
    return json.loads(blob(FREEZE, P + name).decode("utf-8"))


def frozen_protocol_text():
    return blob(FREEZE, P + "METRIX_E1V1_PROTOCOL.md").decode("utf-8")


def src_text(name, rev=TREE):
    return blob(rev, SRC + name).decode("utf-8")


def test_text(name, rev=TREE):
    return blob(rev, TESTS + name).decode("utf-8")


# ------------------------------------------------------------------------------------------------ AST helpers

def functions(tree):
    """{name: FunctionDef} of every function in the module (first definition of a name)."""
    res = {}
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            res.setdefault(node.name, node)
    return res


def module_assigns(tree):
    """{name: value node} of the module-level simple assignments."""
    res = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            res[node.targets[0].id] = node.value
    return res


def dotted(f):
    if isinstance(f, ast.Name):
        return f.id
    if isinstance(f, ast.Attribute):
        return dotted(f.value) + "." + f.attr
    if isinstance(f, ast.Call):
        return dotted(f.func) + "()"
    if isinstance(f, ast.Subscript):
        return dotted(f.value) + "[]"
    return type(f).__name__


def calls_in(node):
    """Ordered list of (lineno, dotted callee) of every call inside `node`."""
    return sorted((n.lineno, dotted(n.func)) for n in ast.walk(node) if isinstance(n, ast.Call))


def strings_in(node):
    return [n.value for n in ast.walk(node) if isinstance(n, ast.Constant) and isinstance(n.value, str)]


class Checker:
    def __init__(self):
        self.ok = True
        self.n_ok = 0
        self.n_fail = 0

    def __call__(self, cond, what):
        out(("OK   " if cond else "FAIL ") + what)
        if cond:
            self.n_ok += 1
        else:
            self.n_fail += 1
        self.ok = self.ok and bool(cond)
        return bool(cond)

    def result(self):
        out("checks: %d OK, %d FAIL" % (self.n_ok, self.n_fail))
        out("RESULT:", "PASS" if self.ok else "FAIL")
        return 0 if self.ok else 1


def out(*a):
    print(*a, flush=True)
