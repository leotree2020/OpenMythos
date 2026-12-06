"""data-auditor, METRIX-E2 trial memory patch, work commit (staged tree 33f2fb46), round 1, item B:
the numerical path is unchanged -- a syntax-tree comparison of every .py file of metrix/e2/src/metrix_e2/ between the
work commit a35dff12 (the base; the trial code a102bd42 is checked to have the same metrix/e2/src tree) and the staged
tree 33f2fb46.

Method (standard library only; the compared code is parsed with ast, never imported or executed):
 1. For each file: ast.parse of the blob text at both trees (git cat-file); docstrings removed (the first statement of
    a module, class or function body when it is a string constant); comments are not in the syntax tree.
 2. Statement-level diff: every statement is flattened to (context path, statement header) where the header is
    ast.dump of the statement with its nested statement lists emptied; difflib.SequenceMatcher over the two sequences
    gives the hunks; every hunk is printed (ast.unparse of the headers, with line numbers).
 3. Classification of every statement of every hunk:
      (i)   a `del` statement whose targets are names (deleting tensor references);
      (ii)  an expression statement calling release_device_cache(...) or torch.cuda.empty_cache();
      (iii) a statement or header touched by the memory_reserved erasure (step 4), or the old-side counterpart of a
            hunk whose new side is all (i)/(ii)/(iii);
      OTHER otherwise (= not consistent with the patch's declared scope).
 4. Erasure proof: in both trees remove (i) and (ii); in both trees apply the memory_reserved erasure rules R-a..R-h
    below (each application is logged with its line); then ast.dump of the two trees must be equal, file by file.
      R-a  remove a function parameter named reserved_at_start / steps_reserved0 (default must be None)
      R-b  remove a call argument that is the name reserved0 / reserved_at_start / steps_reserved0 or start["..."]
      R-c  `reserved0 = X.memory_reserved(...)` -> removed; `<reserved name or start[...]> = call` -> `call`;
           `reserved0 = call if c else None` -> `if c: call`; `start = {...: <reserved names>}` -> removed
      R-d  `return [int(]X.memory_reserved(...)[)]` -> removed, and then a final `return None` of that function
      R-e  a dict key "memory_reserved_at_start" -> removed
      R-f  `if reserved_at_start is not None: <x>["memory_reserved_at_start"] = ...` -> removed
      R-g  `out = {dict}` immediately followed by `return out` -> `return {dict}` (only in a function where R-d/R-f
           applied)
      R-h  a module-level function named memory_reserved whose body reads torch.cuda.memory_reserved -> removed
 5. For the del statements added in the staged tree: every deleted name is (a) bound again before any read within
    the enclosing loop (first occurrence in the loop, in source order, is a store) and (b) not read after the loop in
    the function -- so the deletion cannot change a value (a read of a deleted name would raise, not change numbers).

Run:  /usr/bin/env python3 -I -B /home/user/OpenMythos/metrix/e2/audit/da_trialmem_r1_b_astdiff.py
Does not import, call or copy any Executor code. CPU only; no model; no TEST data.
"""
import ast
import copy
import difflib
import platform
import socket
import subprocess

REPO = "/home/user/OpenMythos"
BASE = "a35dff127e331082aecaf957008715ab0a61f3e9"
TRIAL_CODE = "a102bd4282886a900bbc1d0a0fc9f6ee170c576e"
TREE = "33f2fb4699b39115e15fea97589f1394bff79929"
HEAD = "8455baea39ad25fd18aa6694de034770941da672"
PKG = "metrix/e2/src/metrix_e2"
RES_NAMES = {"reserved0", "reserved_at_start", "steps_reserved0"}
RES_PARAMS = {"reserved_at_start", "steps_reserved0"}
RES_KEY = "memory_reserved_at_start"
FAILS = []


def git(*args):
    return subprocess.run(["git", "-C", REPO, *args], capture_output=True, check=True).stdout.decode()


def check(label, ok, detail=""):
    if not ok:
        FAILS.append(label)
    print(f"  [{'ok' if ok else 'FAIL'}] {label}{(' -- ' + detail) if detail else ''}")


# ------------------------------------------------------------------------------------------------ parsing

def strip_docstrings(tree):
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            b = node.body
            if b and isinstance(b[0], ast.Expr) and isinstance(b[0].value, ast.Constant) and \
                    isinstance(b[0].value.value, str):
                node.body = b[1:] or [ast.Pass()]
    return tree


def parse(commit, path):
    return strip_docstrings(ast.parse(git("cat-file", "blob", f"{commit}:{path}"), filename=path))


BODY_FIELDS = ("body", "orelse", "finalbody", "handlers")


def header(stmt):
    h = copy.copy(stmt)
    for f in BODY_FIELDS:
        if hasattr(h, f):
            setattr(h, f, [])
    return h


def label(stmt):
    h = header(stmt)
    if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return "def " + stmt.name
    if isinstance(stmt, ast.ClassDef):
        return "class " + stmt.name
    try:
        txt = ast.unparse(h).split("\n")[0]
    except Exception:          # noqa: BLE001
        txt = type(stmt).__name__
    return txt[:60]


def flatten(body, path=()):
    out = []
    for st in body:
        out.append((path, ast.dump(header(st)), st))
        lab = label(st)
        for f in BODY_FIELDS:
            sub = getattr(st, f, None)
            if not sub:
                continue
            if f == "handlers":
                for hnd in sub:
                    out.extend(flatten(hnd.body, path + (lab, "except " + (ast.unparse(hnd.type) if hnd.type else ""))))
            else:
                out.extend(flatten(sub, path + (lab, f)))
    return out


def show(st):
    try:
        txt = ast.unparse(header(st))
    except Exception:          # noqa: BLE001
        txt = ast.dump(header(st))
    return " | ".join(x.strip() for x in txt.split("\n") if x.strip())


# ------------------------------------------------------------------------------------------------ (i), (ii)

def is_del_names(st):
    return isinstance(st, ast.Delete) and all(isinstance(t, ast.Name) for t in st.targets)


def is_release(st):
    if not (isinstance(st, ast.Expr) and isinstance(st.value, ast.Call)):
        return False
    f = st.value.func
    if isinstance(f, ast.Name) and f.id == "release_device_cache":
        return True
    if isinstance(f, ast.Attribute) and f.attr == "release_device_cache":
        return True
    return isinstance(f, ast.Attribute) and f.attr == "empty_cache" and ast.unparse(f) == "torch.cuda.empty_cache"


class StripIII(ast.NodeTransformer):
    """Remove (i) and (ii) statements everywhere."""

    def generic_visit(self, node):
        super().generic_visit(node)
        for f in BODY_FIELDS:
            b = getattr(node, f, None)
            if isinstance(b, list) and b and isinstance(b[0], ast.stmt):
                nb = [s for s in b if not (is_del_names(s) or is_release(s))]
                setattr(node, f, nb or [ast.Pass()])
        return node


# ------------------------------------------------------------------------------------------------ (iii)

def is_mem_reserved_call(e):
    if isinstance(e, ast.Call) and isinstance(e.func, ast.Name) and e.func.id == "int" and len(e.args) == 1:
        e = e.args[0]
    return isinstance(e, ast.Call) and isinstance(e.func, ast.Attribute) and e.func.attr == "memory_reserved"


def is_res_arg(e):
    if isinstance(e, ast.Name) and e.id in RES_NAMES:
        return True
    return isinstance(e, ast.Subscript) and isinstance(e.value, ast.Name) and e.value.id == "start" and \
        isinstance(e.slice, ast.Constant) and isinstance(e.slice.value, str)


def is_res_target(t):
    return (isinstance(t, ast.Name) and t.id in RES_NAMES) or is_res_arg(t)


class EraseReserved(ast.NodeTransformer):
    def __init__(self, tag, log):
        self.tag, self.log, self.fn = tag, log, []

    def note(self, rule, node, what, end=None):
        lo = getattr(node, "lineno", None)
        hi = end if end is not None else getattr(node, "end_lineno", lo)
        self.log.append((self.tag, rule, (lo, hi), ".".join(self.fn) or "<module>", what))

    def visit_Module(self, node):
        keep = []
        for st in node.body:
            if isinstance(st, ast.FunctionDef) and st.name == "memory_reserved" and \
                    "torch.cuda.memory_reserved" in ast.unparse(st):
                self.note("R-h", st, "def memory_reserved(...) removed")
                continue
            keep.append(st)
        node.body = keep
        return self.generic_visit(node)

    def visit_FunctionDef(self, node):
        self.fn.append(node.name)
        a = node.args
        n_pos = len(a.args)
        defaults = [None] * (n_pos - len(a.defaults)) + list(a.defaults)
        keep_args, keep_def = [], []
        for arg, d in zip(a.args, defaults):
            if arg.arg in RES_PARAMS:
                if not (isinstance(d, ast.Constant) and d.value is None):
                    self.note("R-a?", node, f"parameter {arg.arg} without default None (NOT erased)")
                    keep_args.append(arg)
                    keep_def.append(d)
                    continue
                self.note("R-a", arg, f"parameter {arg.arg}=None removed from def {node.name}")
                continue
            keep_args.append(arg)
            keep_def.append(d)
        a.args = keep_args
        a.defaults = [d for d in keep_def if d is not None]
        node.body = self.stmts(node.body, node)
        self.generic_visit(node)
        node.body = self.fold(node.body, node)
        self.fn.pop()
        return node

    def stmts(self, body, fn):
        out = []
        for st in body:
            if isinstance(st, ast.Assign) and len(st.targets) == 1 and is_res_target(st.targets[0]):
                v = st.value
                if is_mem_reserved_call(v):
                    self.note("R-c", st, f"`{ast.unparse(st)}` removed")
                    continue
                if isinstance(v, ast.Call):
                    self.note("R-c", st, f"`{ast.unparse(st)}` -> `{ast.unparse(v)}`")
                    out.append(ast.copy_location(ast.Expr(value=v), st))
                    continue
                if isinstance(v, ast.IfExp) and isinstance(v.body, ast.Call) and \
                        isinstance(v.orelse, ast.Constant) and v.orelse.value is None:
                    new = ast.copy_location(ast.If(test=v.test, body=[ast.Expr(value=v.body)], orelse=[]), st)
                    self.note("R-c", st, f"`{ast.unparse(st)}` -> `{ast.unparse(new)}`")
                    out.append(new)
                    continue
            if isinstance(st, ast.Assign) and len(st.targets) == 1 and isinstance(st.targets[0], ast.Name) and \
                    st.targets[0].id == "start" and isinstance(st.value, ast.Dict) and \
                    all(is_res_arg(x) for x in st.value.values):
                self.note("R-c", st, f"`{ast.unparse(st)}` removed")
                continue
            if isinstance(st, ast.Return) and st.value is not None and is_mem_reserved_call(st.value):
                self.note("R-d", st, f"`{ast.unparse(st)}` removed")
                self.fired.add(id(fn))
                continue
            if isinstance(st, ast.If) and isinstance(st.test, ast.Compare) and isinstance(st.test.left, ast.Name) and \
                    st.test.left.id in RES_NAMES and len(st.test.ops) == 1 and isinstance(st.test.ops[0], ast.IsNot) \
                    and all(isinstance(b, ast.Assign) and isinstance(b.targets[0], ast.Subscript) and
                            isinstance(b.targets[0].slice, ast.Constant) and b.targets[0].slice.value == RES_KEY
                            for b in st.body) and not st.orelse:
                self.note("R-f", st, f"`{show(st)}` + body `{ast.unparse(st.body[0])}` removed")
                self.fired.add(id(fn))
                continue
            for f in ("body", "orelse", "finalbody"):
                if isinstance(st, (ast.If, ast.For, ast.While, ast.With, ast.Try)) and getattr(st, f, None):
                    setattr(st, f, self.stmts(getattr(st, f), fn))
            if isinstance(st, ast.Try):
                for hnd in st.handlers:
                    hnd.body = self.stmts(hnd.body, fn)
            out.append(st)
        if out and id(fn) in self.fired and isinstance(fn, ast.FunctionDef) and body is fn.body and \
                isinstance(out[-1], ast.Return) and isinstance(out[-1].value, ast.Constant) and \
                out[-1].value.value is None:
            self.note("R-d", out[-1], "final `return None` removed (the function's value return was erased)")
            out = out[:-1]
        return out or [ast.Pass()]

    def fold(self, body, fn):
        if id(fn) not in self.fired:
            return body
        out = []
        i = 0
        while i < len(body):
            st = body[i]
            nx = body[i + 1] if i + 1 < len(body) else None
            if isinstance(st, ast.Assign) and len(st.targets) == 1 and isinstance(st.targets[0], ast.Name) and \
                    isinstance(st.value, ast.Dict) and isinstance(nx, ast.Return) and isinstance(nx.value, ast.Name) \
                    and nx.value.id == st.targets[0].id:
                new = ast.copy_location(ast.Return(value=st.value), st)
                self.note("R-g", st, f"`{st.targets[0].id} = {{...}}; return {st.targets[0].id}` -> `return {{...}}`",
                          end=nx.end_lineno)
                out.append(new)
                i += 2
                continue
            out.append(st)
            i += 1
        return out

    def visit_Call(self, node):
        self.generic_visit(node)
        keep = []
        for a in node.args:
            if is_res_arg(a):
                self.note("R-b", node, f"argument `{ast.unparse(a)}` removed from call {ast.unparse(node.func)}(...)")
                continue
            keep.append(a)
        node.args = keep
        kw = []
        for k in node.keywords:
            if is_res_arg(k.value):
                self.note("R-b", node, f"keyword `{k.arg}={ast.unparse(k.value)}` removed from {ast.unparse(node.func)}")
                continue
            kw.append(k)
        node.keywords = kw
        return node

    def visit_Dict(self, node):
        self.generic_visit(node)
        keys, vals = [], []
        for k, v in zip(node.keys, node.values):
            if isinstance(k, ast.Constant) and k.value == RES_KEY:
                self.note("R-e", node, f"dict key \"{RES_KEY}\": {ast.unparse(v)} removed", end=v.end_lineno)
                continue
            keys.append(k)
            vals.append(v)
        node.keys, node.values = keys, vals
        return node


def erase(tree, tag, log):
    t = StripIII().visit(copy.deepcopy(tree))
    e = EraseReserved(tag, log)
    e.fired = set()
    t = e.visit(t)
    return ast.fix_missing_locations(t)


# ------------------------------------------------------------------------------------------------ del safety

def del_safety(tree, path):
    """For every del statement inside a for loop: deleted names are stored before being read in the loop and are not
    read after the loop in the enclosing function."""
    res = []
    for fn in [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]:
        for loop in [n for n in ast.walk(fn) if isinstance(n, ast.For)]:
            for d in [n for n in ast.walk(loop) if is_del_names(n)]:
                # the innermost loop that contains d
                inner = [lp for lp in ast.walk(loop) if isinstance(lp, ast.For) and d in ast.walk(lp)]
                if inner[-1] is not loop:
                    continue
                for t in d.targets:
                    occ = sorted([(n.lineno, n.col_offset, type(n.ctx).__name__) for n in ast.walk(loop)
                                  if isinstance(n, ast.Name) and n.id == t.id], key=lambda x: (x[0], x[1]))
                    first = occ[0][2]
                    after = [n.lineno for n in ast.walk(fn) if isinstance(n, ast.Name) and n.id == t.id and
                             isinstance(n.ctx, ast.Load) and n.lineno > loop.end_lineno]
                    res.append((path, fn.name, loop.lineno, d.lineno, t.id, first, after))
    return res


def main():
    print("data-auditor trial memory patch r1, item B; host", socket.gethostname(), "(Claude Code cloud container, "
          "CPU only); python", platform.python_version(), "; standard library only (ast, difflib)")
    print("HEAD", git("rev-parse", "HEAD").strip())
    print()
    print("=== B0. trees")
    t_base = git("rev-parse", f"{BASE}:metrix/e2/src").strip()
    t_trial = git("rev-parse", f"{TRIAL_CODE}:metrix/e2/src").strip()
    t_new = git("rev-parse", f"{TREE}:metrix/e2/src").strip()
    r_base = git("rev-parse", f"{BASE}:metrix/e2/run_e2.py").strip()
    r_new = git("rev-parse", f"{TREE}:metrix/e2/run_e2.py").strip()
    r_trial = git("rev-parse", f"{TRIAL_CODE}:metrix/e2/run_e2.py").strip()
    print(f"  metrix/e2/src: a35dff1 {t_base}; a102bd4 (trial code) {t_trial}; staged {t_new}")
    print(f"  metrix/e2/run_e2.py: a35dff1 {r_base}; a102bd4 {r_trial}; staged {r_new}")
    check("a102bd4 (the code of the GPU trial) has the same metrix/e2/src tree as a35dff1", t_base == t_trial)
    check("a102bd4 has the same run_e2.py blob as a35dff1", r_base == r_trial)
    check("run_e2.py unchanged a35dff1 -> staged tree", r_base == r_new)
    tr = git("show", "-s", "--format=%H", TRIAL_CODE).strip()
    rec = __import__("json").loads(git("cat-file", "blob", f"{HEAD}:metrix/e2/gpu_trial/trial_record.json"))
    check("the trial record's code_commit is a102bd4", rec["code_commit"] == tr, rec["code_commit"])
    print("  git diff --stat a35dff1 staged -- metrix/e2/src metrix/e2/run_e2.py:")
    print("    " + git("diff", "--stat", BASE, TREE, "--", "metrix/e2/src", "metrix/e2/run_e2.py").replace("\n", "\n    "))
    files_base = sorted(x for x in git("ls-tree", "-r", "--name-only", BASE, PKG).split() if x.endswith(".py"))
    files_new = sorted(x for x in git("ls-tree", "-r", "--name-only", TREE, PKG).split() if x.endswith(".py"))
    check(f"same set of .py files ({len(files_new)}) in {PKG} at a35dff1 and at the staged tree",
          files_base == files_new, str(sorted(set(files_base) ^ set(files_new))))
    print()
    print("=== B1. statement-level syntax-tree diff (docstrings removed; comments are not in the tree)")
    all_hunks, all_log = [], []
    proof = {}
    dels_new = []
    for path in files_new:
        old, new = parse(BASE, path), parse(TREE, path)
        if ast.dump(old) == ast.dump(new):
            print(f"  {path}: syntax trees equal")
            proof[path] = True
            continue
        fo, fn = flatten(old.body), flatten(new.body)
        ko = [(p, h) for p, h, _ in fo]
        kn = [(p, h) for p, h, _ in fn]
        sm = difflib.SequenceMatcher(None, ko, kn, autojunk=False)
        hunks = [op for op in sm.get_opcodes() if op[0] != "equal"]
        print(f"  {path}: {len(hunks)} hunks")
        log = []
        eo, en = erase(old, "old", log), erase(new, "new", log)
        proof[path] = ast.dump(eo) == ast.dump(en)
        all_log.extend((path,) + x for x in log)
        new_iii = [x[2] for x in log if x[0] == "new" and x[2][0] is not None]
        for tag, i1, i2, j1, j2 in hunks:
            o_st = [fo[i][2] for i in range(i1, i2)]
            n_st = [fn[j][2] for j in range(j1, j2)]
            ctx = " > ".join(x for x in (fn[j1][0] if j1 < len(fn) and n_st else fo[i1][0]) if x not in
                             ("body", "orelse"))

            def cat(st):
                if is_del_names(st):
                    return "(i)"
                if is_release(st):
                    return "(ii)"
                if isinstance(st, (ast.FunctionDef, ast.If, ast.For, ast.While, ast.With, ast.Try, ast.ClassDef)):
                    lo = st.lineno
                    hi = (st.body[0].lineno - 1) if st.body and hasattr(st.body[0], "lineno") else st.lineno
                    hi = max(hi, lo)
                else:
                    lo, hi = st.lineno, st.end_lineno
                if any(a <= hi and lo <= b for a, b in new_iii):
                    return "(iii)"
                return None

            n_cat = [cat(s) for s in n_st]
            o_cat = []
            for s in o_st:
                c = "(i)" if is_del_names(s) else "(ii)" if is_release(s) else None
                if c is None and n_st and all(x is not None for x in n_cat):
                    c = "(iii) counterpart" if "(iii)" in n_cat else "/".join(sorted(set(n_cat))) + " counterpart"
                o_cat.append(c)
            all_hunks.append((path, tag, ctx, o_st, o_cat, n_st, n_cat))
            print(f"    - {tag:<7} in {ctx or '<module>'}")
            for s, c in zip(o_st, o_cat):
                print(f"        a35dff1 L{s.lineno:<5} {c or 'OTHER':<18} - {show(s)[:150]}")
            for s, c in zip(n_st, n_cat):
                print(f"        staged  L{s.lineno:<5} {c or 'OTHER':<18} + {show(s)[:150]}")
        dels_new.extend(del_safety(new, path))
    print()
    print("=== B2. the memory_reserved erasure log (rule, tree, line, function, what)")
    for path, tag, rule, ln, fn, what in all_log:
        print(f"  {path.split('/')[-1]:<12} {tag:<4} {rule:<5} L{ln[0]}-{ln[1]:<5} {fn:<34} {what[:150]}")
    bad_rules = [x for x in all_log if x[2].endswith("?")]
    check("no erasure rule met an unexpected form", not bad_rules, str(bad_rules))
    check("the erasure rules fired on the staged tree only (the base tree has nothing to erase)",
          all(x[1] == "new" for x in all_log))
    print()
    print("=== B3. erasure proof: after removing (i), (ii) and the memory_reserved recording, the trees are equal")
    for path in files_new:
        check(f"{path}: ast.dump equal after erasure", proof[path])
    print()
    print("=== B4. classification of every hunk statement")
    n_stmt = sum(len(h[3]) + len(h[5]) for h in all_hunks)
    other = [(h[0], h[2], show(s)) for h in all_hunks for s, c in list(zip(h[3], h[4])) + list(zip(h[5], h[6]))
             if c is None]
    counts = {}
    for h in all_hunks:
        for c in h[4] + h[6]:
            counts[c or "OTHER"] = counts.get(c or "OTHER", 0) + 1
    print(f"  hunks {len(all_hunks)}; statements in hunks {n_stmt}; by category {dict(sorted(counts.items()))}")
    check("every hunk statement is (i), (ii) or (iii) (no OTHER)", not other, str(other)[:400])
    print()
    print("=== B5. del statements inside loops of the staged tree: deleted names cannot carry a value forward")
    base_dels = set()
    for path in files_new:
        for x in del_safety(parse(BASE, path), path):
            base_dels.add((x[0], x[1], x[4]))
    for path, fn, loop_ln, del_ln, name, first, after in dels_new:
        new_flag = "new" if (path, fn, name) not in base_dels else "old"
        ok = first == "Store" and not after
        print(f"  {path.split('/')[-1]:<12} {fn:<22} loop L{loop_ln:<5} del L{del_ln:<5} {name:<8} ({new_flag}) "
              f"first occurrence in the loop: {first}; reads after the loop: {after}")
        if new_flag == "new":
            check(f"{fn}: `{name}` stored before read in the loop and not read after it", ok)
    print()
    print("=== B6. readers of the memory dicts in the staged tree (the decisions must read max_memory_reserved only; "
          "memory_reserved_at_start must be read by nothing)")
    keys = ("max_memory_allocated", "max_memory_reserved", RES_KEY)
    reads_new_key = []
    for path in files_new:
        tree = parse(TREE, path)
        for fn in [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]:
            for n in ast.walk(fn):
                k = None
                if isinstance(n, ast.Subscript) and isinstance(n.ctx, ast.Load) and isinstance(n.slice, ast.Constant):
                    k = n.slice.value
                elif isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "get" and \
                        n.args and isinstance(n.args[0], ast.Constant):
                    k = n.args[0].value
                if k in keys:
                    print(f"  {path.split('/')[-1]:<12} L{n.lineno:<5} {fn.name:<26} reads [{k!r}]: "
                          f"{ast.unparse(n)[:110]}")
                    if k == RES_KEY:
                        reads_new_key.append((path, n.lineno))
            if fn.name in ("preflight_memory_check", "trial_memory_check"):
                print(f"  -- {path.split('/')[-1]} def {fn.name} (docstring removed):")
                for line in ast.unparse(fn).split("\n"):
                    print("       " + line)
    check("no code reads memory_reserved_at_start (record field only)", not reads_new_key, str(reads_new_key))
    old_c, new_c = parse(BASE, PKG + "/compute.py"), parse(TREE, PKG + "/compute.py")
    for name in ("preflight_memory_check", "trial_memory_check"):
        a = [ast.dump(n) for n in ast.walk(old_c) if isinstance(n, ast.FunctionDef) and n.name == name]
        b = [ast.dump(n) for n in ast.walk(new_c) if isinstance(n, ast.FunctionDef) and n.name == name]
        check(f"compute.{name}: syntax tree unchanged a35dff1 -> staged", len(a) == 1 and a == b)
    print()
    print(f"failures {len(FAILS)}: {FAILS}")
    print("RESULT:", "CONSISTENT" if not FAILS else "INCONSISTENT")


if __name__ == "__main__":
    main()
