"""data-auditor, E2B implementation-ruling patch, round 1: shared helpers (written by the data-auditor; nothing of the
Executor's code is imported, called or copied). Git is read through the git command line; Python sources are read
as text and parsed with the standard library's ast; a small AST evaluator written here reads the module-level
constants of interpretations.py / interpretations_v1b.py without importing them.

Run directly, it prints the environment of this audit (host, python, HEAD, write-tree) and a self-check of the
evaluator on a literal example.
"""
import ast
import hashlib
import io
import os
import platform
import socket
import subprocess
import sys
import tokenize

ROOT = "/home/user/OpenMythos"
REVIEWED_TREE = "604bb9a33a2531252cae117a5b95e19c8bc15d90"
HEAD_EXPECTED = "dd23a4ec1a9c3d1068b02e9213eff8a7bbde8f35"
BASE = "45b50f6a73ce397ba0dcb554d62f0936b8359e79"
FREEZE = "89c64b089e7917541cfb36f6dc6daad5dfad1f1d"
FROZEN_MARK = "c97a87e2337c29aba19e254612f5462a8d43fae8"
SCRATCH = "/tmp/claude-0/s/616624999877/scratchpad/da_ruling_r1"
E2B = "metrix/e2b"
INTERP = E2B + "/src/metrix_e2b/interpretations.py"
INTERP_V1B = E2B + "/src/metrix_e2b/interpretations_v1b.py"
TESTGATE = E2B + "/tests/test_testgate.py"
RULING_MSG = E2B + "/tasks/E2B_IMPL_RULING_OWNER_MESSAGE.md"


def sh(args, cwd=ROOT, show=True, check=True, binary=False):
    """Run a command; print '$ cmd', its raw output and exit code when show is set. Returns stdout (str or bytes)."""
    p = subprocess.run(args, cwd=cwd, capture_output=True, text=not binary)
    if show:
        print("$ " + " ".join(args))
        out = p.stdout if not binary else ("<%d bytes>" % len(p.stdout))
        if out:
            print(out.rstrip("\n") if isinstance(out, str) else out)
        if p.stderr:
            err = p.stderr if isinstance(p.stderr, str) else p.stderr.decode("utf-8", "replace")
            print("[stderr] " + err.rstrip("\n"))
        print("exit=%d" % p.returncode)
    if check and p.returncode != 0:
        raise SystemExit("command failed: %s" % " ".join(args))
    return p.stdout


def git(*args, cwd=ROOT, show=False, check=True, binary=False):
    return sh(["git", *args], cwd=cwd, show=show, check=check, binary=binary)


def blob_bytes(rev, path, cwd=ROOT):
    return git("cat-file", "blob", "%s:%s" % (rev, path), cwd=cwd, binary=True)


def blob_id(rev, path, cwd=ROOT):
    p = subprocess.run(["git", "rev-parse", "--verify", "-q", "%s:%s" % (rev, path)], cwd=cwd, capture_output=True,
                       text=True)
    return p.stdout.strip() if p.returncode == 0 else None


def sha256(b):
    return hashlib.sha256(b).hexdigest()


def comments(src):
    """Every comment token of a Python source, in order."""
    return [t.string for t in tokenize.generate_tokens(io.StringIO(src).readline) if t.type == tokenize.COMMENT]


class Verdicts:
    """Collects the one-line results of a script; prints the list at the end."""

    def __init__(self):
        self.items = []

    def add(self, name, ok, detail=""):
        self.items.append((name, bool(ok), detail))
        print("[%s] %s%s" % ("一致" if ok else "不一致", name, (" -- " + detail) if detail else ""))

    def summary(self, label):
        print()
        print("==== %s: summary ====" % label)
        for name, ok, detail in self.items:
            print("  %s  %s" % ("一致  " if ok else "不一致", name))
        bad = [n for n, ok, _ in self.items if not ok]
        print("%s: %s (%d checks, %d inconsistent)" % (label, "一致" if not bad else "不一致", len(self.items), len(bad)))
        return not bad


# ------------------------------------------------------------------------------------------ AST evaluator

class Unsupported(Exception):
    pass


class ModuleRef:
    def __init__(self, env):
        self.env = env


class FuncRef:
    def __init__(self, env, node):
        self.env, self.node = env, node


class _Return(Exception):
    def __init__(self, value):
        self.value = value


class ModuleEval:
    """Evaluates the module-level assignments of a Python source text without importing or executing it as Python:
    literals, names, attribute access on a bound sibling module, + and % on str/tuple, dict(...), tuple(...), dict
    displays (with ** unpacking), subscripts, generator expressions, and calls of module-level functions made only of
    assignments, if/else on comparisons, and return. Top-level expression statements other than the docstring (e.g. a
    validation call) are listed in `skipped` and not evaluated. Anything else raises Unsupported."""

    def __init__(self, src, siblings=None):
        self.src = src
        self.tree = ast.parse(src)
        self.vars = {}
        self.siblings = siblings or {}
        self.skipped = []
        self.order = []
        body = self.tree.body
        start = 1 if (body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant)
                      and isinstance(body[0].value.value, str)) else 0
        self.docstring = body[0].value.value if start else None
        for node in body[start:]:
            self._top(node)

    def _top(self, node):
        if isinstance(node, ast.ImportFrom):
            for a in node.names:
                name = a.asname or a.name
                if a.name not in self.siblings:
                    raise Unsupported("import of %s" % a.name)
                self.vars[name] = ModuleRef(self.siblings[a.name])
                self.order.append(("import", name))
        elif isinstance(node, ast.Assign):
            value = self.ev(node.value, {})
            for t in node.targets:
                if not isinstance(t, ast.Name):
                    raise Unsupported("assignment target at line %d" % node.lineno)
                self.vars[t.id] = value
                self.order.append(("assign", t.id))
        elif isinstance(node, ast.FunctionDef):
            self.vars[node.name] = FuncRef(self, node)
            self.order.append(("def", node.name))
        elif isinstance(node, ast.Expr):
            self.skipped.append(ast.unparse(node))
            self.order.append(("expr", ast.unparse(node)))
        else:
            raise Unsupported("%s at line %d" % (type(node).__name__, node.lineno))

    def lookup(self, name, scope):
        if name in scope:
            return scope[name]
        if name in self.vars:
            return self.vars[name]
        if name in ("dict", "tuple", "list"):
            return name
        raise Unsupported("name %s" % name)

    def ev(self, n, scope):
        if isinstance(n, ast.Constant):
            return n.value
        if isinstance(n, ast.Name):
            return self.lookup(n.id, scope)
        if isinstance(n, ast.Attribute):
            base = self.ev(n.value, scope)
            if isinstance(base, ModuleRef):
                return base.env.vars[n.attr]
            raise Unsupported("attribute %s" % n.attr)
        if isinstance(n, ast.BinOp):
            left, right = self.ev(n.left, scope), self.ev(n.right, scope)
            if isinstance(n.op, ast.Add) and type(left) is type(right) and isinstance(left, (str, tuple, list)):
                return left + right
            if isinstance(n.op, ast.Mod) and isinstance(left, str):
                return left % right
            raise Unsupported("binop %s" % type(n.op).__name__)
        if isinstance(n, ast.Tuple):
            return tuple(self.ev(e, scope) for e in n.elts)
        if isinstance(n, ast.List):
            return [self.ev(e, scope) for e in n.elts]
        if isinstance(n, ast.Dict):
            out = {}
            for k, v in zip(n.keys, n.values):
                if k is None:
                    out.update(self.ev(v, scope))
                else:
                    out[self.ev(k, scope)] = self.ev(v, scope)
            return out
        if isinstance(n, ast.Subscript):
            return self.ev(n.value, scope)[self.ev(n.slice, scope)]
        if isinstance(n, ast.GeneratorExp):
            if len(n.generators) != 1 or n.generators[0].ifs or not isinstance(n.generators[0].target, ast.Name):
                raise Unsupported("generator form")
            g = n.generators[0]
            res = []
            for item in self.ev(g.iter, scope):
                inner = dict(scope)
                inner[g.target.id] = item
                res.append(self.ev(n.elt, inner))
            return res
        if isinstance(n, ast.Call):
            f = self.ev(n.func, scope)
            args = [self.ev(a, scope) for a in n.args]
            kwargs = {}
            for kw in n.keywords:
                if kw.arg is None:
                    kwargs.update(self.ev(kw.value, scope))
                else:
                    kwargs[kw.arg] = self.ev(kw.value, scope)
            if f == "dict":
                return dict(*args, **kwargs)
            if f == "tuple":
                return tuple(*args)
            if f == "list":
                return list(*args)
            if isinstance(f, FuncRef):
                return f.env.call(f.node, args, kwargs)
            raise Unsupported("call")
        if isinstance(n, ast.Compare) and len(n.ops) == 1:
            a, b = self.ev(n.left, scope), self.ev(n.comparators[0], scope)
            op = n.ops[0]
            if isinstance(op, ast.Is):
                return a is b
            if isinstance(op, ast.IsNot):
                return a is not b
            if isinstance(op, ast.Eq):
                return a == b
            if isinstance(op, ast.NotEq):
                return a != b
            raise Unsupported("compare")
        raise Unsupported("%s at line %s" % (type(n).__name__, getattr(n, "lineno", "?")))

    def call(self, fn, args, kwargs):
        a = fn.args
        if a.vararg or a.kwarg or a.kwonlyargs or a.posonlyargs:
            raise Unsupported("signature of %s" % fn.name)
        names = [x.arg for x in a.args]
        defaults = dict(zip(names[len(names) - len(a.defaults):], [self.ev(d, {}) for d in a.defaults]))
        scope = {}
        for i, nm in enumerate(names):
            if i < len(args):
                scope[nm] = args[i]
            elif nm in kwargs:
                scope[nm] = kwargs[nm]
            elif nm in defaults:
                scope[nm] = defaults[nm]
            else:
                raise Unsupported("missing argument %s" % nm)
        try:
            self._block(fn.body, scope)
        except _Return as r:
            return r.value
        return None

    def _block(self, body, scope):
        for st in body:
            if isinstance(st, ast.Expr) and isinstance(st.value, ast.Constant):
                continue
            if isinstance(st, ast.Assign):
                v = self.ev(st.value, scope)
                for t in st.targets:
                    if isinstance(t, ast.Name):
                        scope[t.id] = v
                    elif isinstance(t, ast.Subscript):
                        self.ev(t.value, scope)[self.ev(t.slice, scope)] = v
                    else:
                        raise Unsupported("target")
            elif isinstance(st, ast.If):
                self._block(st.body if self.ev(st.test, scope) else st.orelse, scope)
            elif isinstance(st, ast.Return):
                raise _Return(self.ev(st.value, scope) if st.value is not None else None)
            else:
                raise Unsupported("%s in function" % type(st).__name__)


def load_interpretations(rev):
    """(v1b env, interpretations env) of the two modules at a revision (a commit or a tree), read as text."""
    v1b = ModuleEval(blob_bytes(rev, INTERP_V1B).decode("utf-8"))
    main = ModuleEval(blob_bytes(rev, INTERP).decode("utf-8"), siblings={"interpretations_v1b": v1b})
    return v1b, main


def my_pending(env, v1b):
    """The ids of every entry of env's ENTRIES whose status (missing counts as PENDING) equals the PENDING marker of
    the v1b module -- the auditor's own reading of 'not yet ruled'."""
    marker = v1b.vars["PENDING"]
    return [e["id"] for e in env.vars["ENTRIES"] if e.get("status", marker) == marker]


if __name__ == "__main__":
    print("data-auditor helper self-check")
    print("host:", socket.gethostname(), "| platform:", platform.platform(), "| python:", sys.version.split()[0])
    print("cwd for git:", ROOT)
    sh(["git", "rev-parse", "HEAD"])
    sh(["git", "write-tree"])
    m = ModuleEval('"""d"""\nA = "x"\nB = A + "y"\n\ndef f(i, n=None):\n    o = {"k": "v %s" % i}\n'
                   '    if n is not None:\n        o["n"] = n\n    return o\n\nC = (dict({"a": 1}, b=B), f("1"), f("2", "z"))\n')
    print("evaluator example C =", m.vars["C"])
    assert m.vars["C"] == ({"a": 1, "b": "xy"}, {"k": "v 1"}, {"k": "v 2", "n": "z"})
    print("evaluator self-check: OK")
