# Data-auditor helpers for E1-V1 IMPLEMENTATION stage B, SECOND work commit, round 1 (prefix ib_w2_).
# Review object: git index tree 3b02b42fc769f4030a4b712c98052049cf60b60e (HEAD 31e6595b1a47a1cf839db78990168cc427e0bd55).
# Written by the data-auditor from the frozen protocol text (metrix/e1-v1/METRIX_E1V1_PROTOCOL.md) and the four frozen
# JSON files, read from the freeze commit 9a19e70e1bc16130368caa00bd1bf6fbc126bc8c. Nothing of metrix/e1-v1/src,
# metrix/e1-v1/tests, metrix/e1-v1/reports or metrix/e1-pilot is imported, called or copied: Executor files are only
# read as bytes from git blobs of the review tree (case files are parsed with json; source files with the standard
# library `ast` / text search where their structure is checked). No tokenizer, no model; no TEST generated, read or
# counted.
import ast
import hashlib
import json
import math
import os
import random
import re
import statistics
import subprocess

AUDIT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(AUDIT, "..", "..", ".."))
V1 = os.path.join(REPO, "metrix", "e1-v1")
STDOUT = os.path.join(AUDIT, "stdout", "impl_b")
TMP = os.path.join(AUDIT, "tmp_impl_b_w2")

FREEZE = "9a19e70e1bc16130368caa00bd1bf6fbc126bc8c"
HEAD = "31e6595b1a47a1cf839db78990168cc427e0bd55"
TREE = "3b02b42fc769f4030a4b712c98052049cf60b60e"
P = "metrix/e1-v1/"
SRC = P + "src/metrix_e1v1/"
TESTS = P + "tests/"
CASES2 = P + "reports/impl/b/cases2/"
FROZEN_FILES = ["METRIX_E1V1_PROTOCOL.md", "DATA_MANIFEST.json", "SPLIT_MANIFEST.json", "DOSE_SPACE.json",
                "DAMAGE_MANIFEST.json"]
TOL = 1e-12


def git(*args):
    return subprocess.run(["git", "-C", REPO] + list(args), capture_output=True, check=True).stdout


def blob(rev, path):
    """Bytes of `path` (repository-relative) in commit or tree `rev`."""
    return git("cat-file", "blob", "%s:%s" % (rev, path))


def tree_paths(rev, prefix):
    return [p for p in git("ls-tree", "-r", "--name-only", rev, "--", prefix).decode().splitlines()]


def frozen_json(name):
    return json.loads(blob(FREEZE, P + name).decode("utf-8"))


def frozen_protocol_text():
    return blob(FREEZE, P + "METRIX_E1V1_PROTOCOL.md").decode("utf-8")


def case2(name):
    """A case file of the review tree (ib_w2_0 checks that the working tree holds the same bytes)."""
    return json.loads(blob(TREE, CASES2 + name).decode("utf-8"))


def src_text(name):
    return blob(TREE, SRC + name).decode("utf-8")


def src_ast(name):
    return ast.parse(src_text(name))


def sha(b):
    return hashlib.sha256(b).hexdigest()


def file_sha(path):
    with open(path, "rb") as f:
        return sha(f.read())


# ------------------------------------------------------------------------------------- protocol 0: rng_rule

def rng_rule(seed, purpose):
    return random.Random(int.from_bytes(hashlib.sha256(("%s:%s" % (seed, purpose)).encode("utf-8")).digest()[:8], "big"))


def bootstrap_seed():
    """BOOTSTRAP_SEED from the frozen protocol text (section 0) and DAMAGE_MANIFEST statistics.seed; both must agree."""
    m = re.search(r"`BOOTSTRAP_SEED = (\d+)`", frozen_protocol_text())
    m2 = re.fullmatch(r"BOOTSTRAP_SEED = (\d+)", frozen_json("DAMAGE_MANIFEST.json")["statistics"]["seed"])
    if not m or not m2 or m.group(1) != m2.group(1):
        raise SystemExit("BOOTSTRAP_SEED not found or inconsistent")
    return int(m.group(1))


# ------------------------------------------------------------------------- B11 percentile, sample SD (own code)

def percentile_b11(sorted_vals, p):
    """Linear interpolation at position (B - 1) * p / 100 of the sorted values (interpretation B11)."""
    pos = (len(sorted_vals) - 1) * p / 100
    k = int(math.floor(pos))
    frac = pos - k
    if k + 1 >= len(sorted_vals):
        return sorted_vals[-1]
    return sorted_vals[k] * (1 - frac) + sorted_vals[k + 1] * frac


def stdev_sample(vals):
    return statistics.stdev(vals)


# ------------------------------------------------------------------------------------------------ AST helpers

def functions(tree):
    """{name: FunctionDef} of every function in the module (first definition of a name)."""
    out_ = {}
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            out_.setdefault(node.name, node)
    return out_


def calls_in(node):
    """Ordered list of (lineno, dotted callee) of every call inside `node`."""
    res = []
    for n in ast.walk(node):
        if isinstance(n, ast.Call):
            res.append((n.lineno, dotted(n.func)))
    return sorted(res)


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
