"""data-auditor, METRIX-E2 trial memory patch, work commit (staged tree 33f2fb46), round 1, item C:
every batch releases the device cache exactly once -- static analysis (ast, standard library) of the staged code
metrix/e2/src/metrix_e2/*.py and metrix/e2/run_e2.py (blob text read with git cat-file; nothing is imported or run).

 C1. Every model forward call in the package: calls with an input_ids / inputs_embeds keyword, calls of a local name
     or parameter (a callable passed in: model, base, fn, on_event, ...), calls of an attribute named model / base /
     forward / generate / __call__; each is located (module, function, innermost loops). Forward calls outside
     train.py must lie inside the batch loop of sequence_logprobs, next_token_logprobs or greedy_generate.
 C2. The three batch loops (the outermost for loop of each function, which holds the function's forward calls):
     the last statement of the loop body is release_device_cache(device); release_device_cache is called exactly
     once anywhere inside the loop; no break / continue / return of the batch loop itself precedes it (a break of an
     inner loop is allowed); the statement before it is a `del` of the batch's tensors. release_device_cache itself:
     only torch.cuda.empty_cache() under a CUDA device test.
 C3. Call graph (over-approximated: a call `E.f` / `RG.f` / `T.f` ... resolves to module f; `self.f`, `r.f`,
     `self.r.f`, `tr.f`, `parts.f` to every class method named f in the package; a bare name to the module function
     or the imported function; nested functions and lambdas count as part of their enclosing function). From the
     roots _score_parts, acquisition_check, evaluate_model, trial_test_code_path, rag.evaluate, pipeline
     preflight_probe, Run.evaluate, Run.acquisition_check, pipeline.test_evaluate: the set of reachable functions
     that contain a forward call must be exactly {sequence_logprobs, next_token_logprobs, greedy_generate}; and per
     part of _score_parts (qa, cb, d1, d2, em, S mapping), for the check and for RAG, the chain to the loop function.
     Also: no function reachable from these roots that is not one of the three loop functions receives the model and
     calls it; every use of the `model` name in the reachable functions is printed (pass-through, .eval(), forward).

Run:  /usr/bin/env python3 -I -B /home/user/OpenMythos/metrix/e2/audit/da_trialmem_r1_c_release.py
Does not import, call or copy any Executor code. CPU only; no model; no TEST data.
"""
import ast
import platform
import socket
import subprocess
from collections import defaultdict, deque

REPO = "/home/user/OpenMythos"
TREE = "33f2fb4699b39115e15fea97589f1394bff79929"
PKG = "metrix/e2/src/metrix_e2"
LOOP_FNS = ("sequence_logprobs", "next_token_logprobs", "greedy_generate")
FAILS = []


def git(*args):
    return subprocess.run(["git", "-C", REPO, *args], capture_output=True, check=True).stdout.decode()


def check(label, ok, detail=""):
    if not ok:
        FAILS.append(label)
    print(f"  [{'ok' if ok else 'FAIL'}] {label}{(' -- ' + detail) if detail else ''}")


def load():
    mods = {}
    for p in sorted(git("ls-tree", "-r", "--name-only", TREE, PKG).split()):
        if p.endswith(".py"):
            mods[p.split("/")[-1][:-3]] = ast.parse(git("cat-file", "blob", f"{TREE}:{p}"), filename=p)
    mods["run_e2"] = ast.parse(git("cat-file", "blob", f"{TREE}:metrix/e2/run_e2.py"), filename="run_e2.py")
    return mods


def parents(tree):
    par = {}
    for n in ast.walk(tree):
        for c in ast.iter_child_nodes(n):
            par[c] = n
    return par


def top_functions(mod_name, tree):
    """{qualname: FunctionDef} for module functions and class methods (nested defs belong to their parent)."""
    out = {}
    for st in tree.body:
        if isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef)):
            out[f"{mod_name}.{st.name}"] = st
        elif isinstance(st, ast.ClassDef):
            for m in st.body:
                if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    out[f"{mod_name}.{st.name}.{m.name}"] = m
    return out


def module_aliases(tree, mods):
    """alias -> module name for `from . import x as A` / `import x` and name -> module.func for `from .x import f`."""
    mod_alias, name_alias = {}, {}
    for n in ast.walk(tree):
        if isinstance(n, ast.ImportFrom) and n.level >= 1:
            for a in n.names:
                if n.module is None and a.name in mods:
                    mod_alias[a.asname or a.name] = a.name
                elif n.module in mods:
                    name_alias[a.asname or a.name] = f"{n.module}.{a.name}"
        elif isinstance(n, ast.ImportFrom) and n.module and n.module.startswith("metrix_e2"):
            sub = n.module.split(".")[1] if "." in n.module else None
            for a in n.names:
                if sub is None and a.name in mods:
                    mod_alias[a.asname or a.name] = a.name
                elif sub in mods:
                    name_alias[a.asname or a.name] = f"{sub}.{a.name}"
    return mod_alias, name_alias


def is_forward_call(call, local_names, package_names):
    kws = {k.arg for k in call.keywords}
    if kws & {"input_ids", "inputs_embeds"}:
        return "keyword input_ids"
    f = call.func
    if isinstance(f, ast.Attribute) and f.attr in ("model", "base", "forward", "generate", "__call__"):
        if f.attr in package_names:
            return "EXCLUDED: ." + f.attr + " is a package function/method"
        return "attribute ." + f.attr
    if isinstance(f, ast.Name) and f.id in local_names and f.id in ("model", "base", "m", "zm", "ref", "net"):
        return "local callable " + f.id
    return None


def local_names(fn):
    names = set()
    for n in ast.walk(fn):
        if isinstance(n, ast.arg):
            names.add(n.arg)
        elif isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
            names.add(n.id)
    return names


def enclosing(node, par, kinds):
    out = []
    while node in par:
        node = par[node]
        if isinstance(node, kinds):
            out.append(node)
    return out


def main():
    print("data-auditor trial memory patch r1, item C; host", socket.gethostname(), "(Claude Code cloud container, "
          "CPU only); python", platform.python_version(), "; standard library only (ast)")
    print("HEAD", git("rev-parse", "HEAD").strip(), "; staged tree", TREE,
          "; metrix/e2/src tree", git("rev-parse", f"{TREE}:metrix/e2/src").strip())
    mods = load()
    pars = {m: parents(t) for m, t in mods.items()}
    funcs = {}
    for m, t in mods.items():
        funcs.update(top_functions(m, t))
    owner = {}                       # node -> top-level qualname
    for q, fn in funcs.items():
        for n in ast.walk(fn):
            owner.setdefault(n, q)

    print()
    print("=== C1. model forward calls and calls of local callables in the package and run_e2.py")
    package_names = {q.split(".")[-1] for q in funcs}
    forwards, excluded = [], []
    dyn = defaultdict(set)
    for m, t in mods.items():
        for q, fn in [(q, f) for q, f in funcs.items() if q.startswith(m + ".")]:
            loc = local_names(fn)
            for n in ast.walk(fn):
                if not isinstance(n, ast.Call):
                    continue
                kind = is_forward_call(n, loc, package_names)
                if isinstance(n.func, ast.Name) and n.func.id in loc:
                    dyn[q].add(n.func.id)
                if kind and kind.startswith("EXCLUDED"):
                    excluded.append((m, q, n.lineno, kind, ast.unparse(n)[:90]))
                    continue
                if kind:
                    loops = [lp for lp in enclosing(n, pars[m], (ast.For, ast.While))]
                    forwards.append((m, q, n.lineno, kind, ast.unparse(n)[:90], loops))
    for m, q, ln, kind, txt, loops in forwards:
        print(f"  {m + '.py':<12} L{ln:<5} {q:<34} {kind:<20} loops {[lp.lineno for lp in loops]}  {txt}")
    print("  attribute calls named base / generate that resolve to package code (pipeline.Trial.base = a base "
          "load, data.generate = data generation; not model forwards):")
    for m, q, ln, kind, txt in excluded:
        print(f"    {m + '.py':<12} L{ln:<5} {q:<34} {txt}")
    print("  calls of local names (callables passed in or bound locally), per function:")
    for q in sorted(dyn):
        print(f"    {q:<40} {sorted(dyn[q])}")
    model_like = {(q, x) for q, s in dyn.items() for x in s if x in ("model", "base", "m", "zm", "ref", "net")}
    print("  local callables with a model-like name:", sorted(model_like))
    eval_fwd = [f for f in forwards if f[0] != "train"]
    train_fwd = [f for f in forwards if f[0] == "train"]
    check("every forward call outside train.py is in evaluate.sequence_logprobs / next_token_logprobs / "
          "greedy_generate", all(f[0] == "evaluate" and f[1].split(".")[-1] in LOOP_FNS for f in eval_fwd),
          str([(f[0], f[1], f[2]) for f in eval_fwd]))
    print(f"  forward calls in train.py (training steps, not evaluation): {[(f[1], f[2]) for f in train_fwd]}")

    print()
    print("=== C2. the three batch loops")
    ev = mods["evaluate"]
    par = pars["evaluate"]
    for name in LOOP_FNS:
        fn = funcs[f"evaluate.{name}"]
        fw = [f for f in forwards if f[1] == f"evaluate.{name}"]
        outer = [lp for lp in ast.walk(fn) if isinstance(lp, ast.For) and
                 not any(isinstance(a, (ast.For, ast.While)) for a in enclosing(lp, par, (ast.For, ast.While))
                         if a in list(ast.walk(fn)))]
        check(f"{name}: one outermost for loop", len(outer) == 1, str([lp.lineno for lp in outer]))
        loop = outer[0]
        print(f"  {name}: batch loop L{loop.lineno}: `for {ast.unparse(loop.target)} in {ast.unparse(loop.iter)}`")
        check(f"{name}: all {len(fw)} forward call(s) inside the batch loop",
              all(loop.lineno <= f[2] <= loop.end_lineno for f in fw) and len(fw) >= 1,
              str([f[2] for f in fw]))
        last = loop.body[-1]
        is_rel = isinstance(last, ast.Expr) and isinstance(last.value, ast.Call) and \
            isinstance(last.value.func, ast.Name) and last.value.func.id == "release_device_cache" and \
            [ast.unparse(a) for a in last.value.args] == ["device"] and not last.value.keywords
        check(f"{name}: last statement of the loop body is release_device_cache(device) (L{last.lineno})", is_rel,
              ast.unparse(last))
        rel = [n for n in ast.walk(loop) if isinstance(n, ast.Call) and
               ((isinstance(n.func, ast.Name) and n.func.id == "release_device_cache") or
                (isinstance(n.func, ast.Attribute) and n.func.attr in ("release_device_cache", "empty_cache")))]
        check(f"{name}: exactly one release call inside the loop (nested blocks included)", len(rel) == 1,
              str([n.lineno for n in rel]))
        prev = loop.body[-2]
        check(f"{name}: the statement before it is a del of names (L{prev.lineno}: {ast.unparse(prev)})",
              isinstance(prev, ast.Delete) and all(isinstance(t, ast.Name) for t in prev.targets))
        jumps = []
        for n in ast.walk(loop):
            if isinstance(n, (ast.Break, ast.Continue)):
                inner = enclosing(n, par, (ast.For, ast.While))
                if inner and inner[0] is loop:
                    jumps.append((type(n).__name__, n.lineno))
            if isinstance(n, (ast.Return, ast.Yield, ast.YieldFrom)):
                jumps.append((type(n).__name__, n.lineno))
        check(f"{name}: no break / continue / return / yield of the batch loop", not jumps, str(jumps))
        inner_breaks = [n.lineno for n in ast.walk(loop) if isinstance(n, ast.Break)]
        if inner_breaks:
            print(f"    (break statements of inner loops only: lines {inner_breaks})")
    rdc = funcs["evaluate.release_device_cache"]
    body = [s for s in rdc.body if not (isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant))]
    print("  def release_device_cache (docstring removed):")
    import copy
    shown = copy.deepcopy(rdc)
    shown.body = body
    for line in ast.unparse(shown).split("\n"):
        print("      " + line)
    ok = len(body) == 1 and isinstance(body[0], ast.If) and not body[0].orelse and \
        ast.unparse(body[0].test) == "torch.device(device).type == 'cuda'" and \
        [ast.unparse(s) for s in body[0].body] == ["torch.cuda.empty_cache()"]
    check("release_device_cache: only torch.cuda.empty_cache() when the device is CUDA (nothing on the CPU)", ok)

    print()
    print("=== C3. call graph from the evaluation roots")
    aliases = {m: module_aliases(t, mods) for m, t in mods.items()}
    methods = defaultdict(set)
    for q in funcs:
        parts = q.split(".")
        if len(parts) == 3:
            methods[parts[2]].add(q)
    edges = defaultdict(set)
    for q, fn in funcs.items():
        m = q.split(".")[0]
        mod_alias, name_alias = aliases[m]
        for n in ast.walk(fn):
            if not isinstance(n, ast.Call):
                continue
            f = n.func
            if isinstance(f, ast.Name):
                if f"{m}.{f.id}" in funcs:
                    edges[q].add(f"{m}.{f.id}")
                elif f.id in name_alias and name_alias[f.id] in funcs:
                    edges[q].add(name_alias[f.id])
                elif f.id in methods and any(x.startswith(m + ".") for x in methods[f.id]):
                    pass
            elif isinstance(f, ast.Attribute):
                v = f.value
                if isinstance(v, ast.Name) and v.id in mod_alias:
                    tgt = f"{mod_alias[v.id]}.{f.attr}"
                    if tgt in funcs:
                        edges[q].add(tgt)
                    for c in [x for x in funcs if x.startswith(f"{mod_alias[v.id]}.") and x.count(".") == 2 and
                              x.split(".")[1] == f.attr]:
                        edges[q].add(c)            # constructor-like Module.Class(...) is not a call of methods
                elif (isinstance(v, ast.Name) and v.id in ("self", "r", "tr", "parts", "run")) or \
                        (isinstance(v, ast.Attribute) and isinstance(v.value, ast.Name) and v.value.id == "self"):
                    for c in methods.get(f.attr, ()):
                        edges[q].add(c)
    # constructors: Class(...) -> Class.__init__
    roots = ["evaluate._score_parts", "evaluate.acquisition_check", "evaluate.evaluate_model",
             "evaluate.trial_test_code_path", "rag.evaluate", "pipeline.preflight_probe", "pipeline.Run.evaluate",
             "pipeline.Run.acquisition_check", "pipeline.test_evaluate"]
    fwd_fns = {f[1] for f in forwards}
    for root in roots:
        check(f"root {root} exists", root in funcs)
        seen, dq, via = {root}, deque([root]), {root: None}
        while dq:
            x = dq.popleft()
            for y in sorted(edges.get(x, ())):
                if y not in seen:
                    seen.add(y)
                    via[y] = x
                    dq.append(y)
        hit = sorted(seen & fwd_fns)
        chains = []
        for h in hit:
            c, ch = h, []
            while c is not None:
                ch.append(c.split(".", 1)[1])
                c = via[c]
            chains.append(" <- ".join(ch))
        print(f"  {root}: {len(seen)} reachable functions; with a forward call: {hit}")
        for c in chains:
            print(f"      {c}")
        check(f"{root}: the reachable forward calls are only in the three batch-loop functions",
              set(hit) <= {f"evaluate.{x}" for x in LOOP_FNS} and hit != [], str(hit))
    print("  per part of _score_parts, the check and RAG (direct callees, then the chain to a loop function):")
    sp = funcs["evaluate._score_parts"]
    for st in sp.body:
        if isinstance(st, ast.If):
            calls = sorted({ast.unparse(n.func) for n in ast.walk(st) if isinstance(n, ast.Call)})
            print(f"    if {ast.unparse(st.test)}: calls {calls}")
    for fn, want in (("score_qa", "sequence_logprobs"), ("score_cb", "sequence_logprobs"),
                     ("general_nll", "sequence_logprobs"), ("score_d2", "next_token_logprobs"),
                     ("em", "greedy_generate"), ("score_s_mapping", "sequence_logprobs"),
                     ("_scored_rows", "sequence_logprobs")):
        q = f"evaluate.{fn}"
        seen, dq = {q}, deque([q])
        while dq:
            x = dq.popleft()
            for y in edges.get(x, ()):
                if y not in seen:
                    seen.add(y)
                    dq.append(y)
        hit = sorted(seen & fwd_fns)
        check(f"{fn}: reaches the model only through {want}", hit == [f"evaluate.{want}"], str(hit))
    for q, want in (("evaluate.acquisition_check", "evaluate.score_qa"), ("rag.evaluate", "evaluate.score_qa"),
                    ("evaluate.trial_test_code_path", "evaluate._score_parts"),
                    ("evaluate.evaluate_model", "evaluate._score_parts")):
        check(f"{q} calls {want}", want in edges[q], str(sorted(edges[q]))[:200])
    print("  every use of the name `model` in the reachable evaluation functions (evaluate.py, rag.py):")
    for q, fn in funcs.items():
        if not (q.startswith("evaluate.") or q.startswith("rag.")):
            continue
        uses = []
        for n in ast.walk(fn):
            if isinstance(n, ast.Name) and n.id == "model" and isinstance(n.ctx, ast.Load):
                p = pars[q.split(".")[0]].get(n)
                if isinstance(p, ast.Call) and p.func is n:
                    uses.append(("forward", n.lineno))
                elif isinstance(p, ast.Attribute):
                    uses.append(("." + p.attr, n.lineno))
                elif isinstance(p, ast.Call):
                    uses.append(("argument of " + ast.unparse(p.func), n.lineno))
                elif isinstance(p, ast.keyword):
                    uses.append(("keyword " + str(p.arg), n.lineno))
                else:
                    uses.append((type(p).__name__, n.lineno))
        if uses:
            print(f"    {q:<34} {uses}")
            bad = [u for u in uses if u[0] == "forward" and q.split(".")[-1] not in LOOP_FNS] + \
                  [u for u in uses if u[0].startswith(".") and u[0] not in (".eval",)]
            check(f"{q}: `model` is only passed on, .eval() or (in a loop function) called", not bad, str(bad))
    print()
    print(f"failures {len(FAILS)}: {FAILS}")
    print("RESULT:", "CONSISTENT" if not FAILS else "INCONSISTENT")


if __name__ == "__main__":
    main()
