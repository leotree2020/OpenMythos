# Item 3 (data-auditor, E1-V1 IMPLEMENTATION stage A, round 2): static reading of the Executor's staged code
# (git index, tree 7c1b3441...) -- nothing of the Executor is imported or executed, no TEST path is run.
# (0) the review diff is the real tree diff 6f7972fd -> 7c1b3441; which src modules changed;
# (1) the round-1 TEST-path checks repeated on the new tree (call sites, first statements, verify_authorization);
# (2) what the report of run_test_part can contain once section 10 step 10 opens the path: the flow of the three
#     TEST row lists (test_qa, general_test, d2_test) through run_test_part, _damage_checks, l6_part, l8_part and
#     _report, and the keys of every dict that reaches the report.
import ast
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from ia_r2_lib import git, sha, REVIEW_DIR, TREE_R1, TREE_R2, round1_script_shas  # noqa: E402
from ia_lib import sha_file  # noqa: E402
from ia_5_testpaths import staged, call_name, src_of, MODS, SRC, TEST_FUNCS  # noqa: E402

problems = []


def verdict(label, ok):
    if not ok:
        problems.append(label)
    return ok


def funcs_of(text):
    return {n.name: n for n in ast.walk(ast.parse(text)) if isinstance(n, ast.FunctionDef)}


def body_wo_doc(fn):
    return [b for b in fn.body if not (isinstance(b, ast.Expr) and isinstance(b.value, ast.Constant))]


def names_loaded(node):
    return {n.id for n in ast.walk(node) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)}


def only_inside_len(node, tainted):
    """True if every load of a tainted name in `node` lies inside a call len(...)."""
    inside = set()
    for c in ast.walk(node):
        if isinstance(c, ast.Call) and isinstance(c.func, ast.Name) and c.func.id == "len":
            inside |= {id(n) for n in ast.walk(c)}
    return all(id(n) in inside for n in ast.walk(node)
               if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and n.id in tainted)


def under_if_not(fn, target_key, flag):
    """Locations of assignments detail[<target_key>] = ... and whether each lies in an `if not <flag>:` body."""
    out = []

    def visit(node, guarded):
        for child in ast.iter_child_nodes(node):
            g = guarded
            if isinstance(node, ast.If) and child in node.body and isinstance(node.test, ast.UnaryOp) and \
                    isinstance(node.test.op, ast.Not) and isinstance(node.test.operand, ast.Name) and node.test.operand.id == flag:
                g = True
            if isinstance(child, ast.Assign):
                for t in child.targets:
                    if isinstance(t, ast.Subscript) and isinstance(t.slice, ast.Constant) and t.slice.value == target_key:
                        out.append((child.lineno, g))
            visit(child, g)
    visit(fn, False)
    return out


def main():
    tree = git("write-tree", text=True).strip()
    print(f"git index tree {tree} (review object {TREE_R2}) -> {verdict('tree', tree == TREE_R2)}")
    rec = round1_script_shas()
    for name in ("ia_lib.py", "ia_5_testpaths.py"):
        now = sha_file(os.path.join(HERE, name))
        print(f"  auditor helper {name:17s} now {now} round 1 {rec.get(name)} -> {verdict(name, now == rec.get(name))}")

    # ------------------------------------------------------------------ (0) the diff
    print(f"\n== (0) review_fixes_round2.diff vs git diff {TREE_R1[:8]} {TREE_R2[:8]}")
    real = git("diff", TREE_R1, TREE_R2)
    with open(os.path.join(REVIEW_DIR, "review_fixes_round2.diff"), "rb") as f:
        given = f.read()
    print(f"  sha256 real {sha(real)}  given {sha(given)}  identical {verdict('diff', real == given)}")
    print("  changed paths: " + ", ".join(git("diff", "--name-only", TREE_R1, TREE_R2, text=True).split()))
    def blobs(tree_id):
        out = {}
        for line in git("ls-tree", "-r", tree_id, "metrix/e1-v1/src", text=True).splitlines():
            meta, path = line.split("\t", 1)
            out[path] = meta.split()[2]
        return out
    rev1, rev2 = blobs(TREE_R1), blobs(TREE_R2)
    for p in sorted(set(rev1) | set(rev2)):
        print(f"  {p:52s} {rev1.get(p, '-')[:12]} -> {rev2.get(p, '-')[:12]}  {'same' if rev1.get(p) == rev2.get(p) else 'CHANGED'}")
    unchanged_expected = ["data", "names", "damage_data", "frozen"]
    ok = all(rev1.get(SRC % m) == rev2.get(SRC % m) for m in unchanged_expected)
    print(f"  data.py, names.py, damage_data.py, frozen.py unchanged: {verdict('unchanged modules', ok)}")

    # ------------------------------------------------------------------ (1) round-1 checks on the new tree
    texts = {m: staged(SRC % m) for m in MODS}
    F = {m: funcs_of(t) for m, t in texts.items()}
    print("\n== (1) TEST paths in the new tree")
    for m, f in (("damage_data", "build_d1_test"), ("damage_data", "build_d2_test"), ("leakage", "run_test_part")):
        first = body_wo_doc(F[m][f])[0]
        ok = isinstance(first, ast.Expr) and isinstance(first.value, ast.Call) and call_name(first.value) == "verify_authorization"
        print(f"  {m}.{f}: first statement `{src_of(texts[m], first)}` is verify_authorization: {verdict('first ' + f, ok)}")
    va = F["leakage"]["verify_authorization"]
    for b in body_wo_doc(va):
        print(f"  verify_authorization line {b.lineno} {type(b).__name__}: {src_of(texts['leakage'], b)[:140]}")
    rets = [n for n in ast.walk(va) if isinstance(n, ast.Return)]
    print(f"  verify_authorization: last statement unconditional raise {verdict('va raise', isinstance(va.body[-1], ast.Raise))}; "
          f"return statements {len(rets)} -> {verdict('va return', not rets)}")
    refs = []
    for m, t in texts.items():
        for fn in F[m].values():
            if fn.name in TEST_FUNCS:
                continue
            for n in ast.walk(fn):
                nm = n.id if isinstance(n, ast.Name) else n.attr if isinstance(n, ast.Attribute) else None
                if nm in TEST_FUNCS:
                    refs.append((m, fn.name, n.lineno, nm))
        mod = ast.parse(t)
        for node in mod.body:
            if not isinstance(node, (ast.FunctionDef, ast.ClassDef)):
                for n in ast.walk(node):
                    nm = n.id if isinstance(n, ast.Name) else n.attr if isinstance(n, ast.Attribute) else None
                    if nm in TEST_FUNCS:
                        refs.append((m, "<module>", n.lineno, nm))
    print(f"  references (call or not) to build_d1_test / build_d2_test / run_test_part outside their definitions in the "
          f"staged src modules: {refs} -> {verdict('refs', not refs)}")
    wrapper = staged("metrix/e1-v1/src/metrix/e1_v1/check_leakage.py")
    print(f"  metrix/e1_v1/check_leakage.py mentions run_test_part: {'run_test_part' in wrapper}; "
          f"leakage.main calls: {sorted({call_name(c) for c in ast.walk(F['leakage']['main']) if isinstance(c, ast.Call)} - {None})}")
    dn = [n for n in ast.parse(texts["leakage"]).body if isinstance(n, ast.Assign) and
          any(isinstance(t, ast.Name) and t.id == "DATA_NAMES" for t in n.targets)]
    dnv = ast.literal_eval(dn[0].value)
    print(f"  leakage.DATA_NAMES (files load_data opens) {dnv}; TEST names among them: "
          f"{[x for x in dnv if 'test' in x]} -> {verdict('DATA_NAMES', not [x for x in dnv if 'test' in x])}")
    print("  call sites of the generic readers / TEST builders / verify_authorization:")
    for m, t in texts.items():
        for fn in F[m].values():
            for c in [n for n in ast.walk(fn) if isinstance(n, ast.Call)]:
                if call_name(c) in {"_rows_of_split", "_read_items", "parquet_rows", "count_rows", "verify_authorization",
                                    "read_table", "ParquetFile", "read_metadata"} | TEST_FUNCS:
                    print(f"    {m}.{fn.name}:{c.lineno}  {src_of(t, c)[:150]}")
    print("  calls of the TEST paths in the staged tests (read only, not run):")
    for tf in ("test_damage_data", "test_leakage", "conftest", "test_data_hashes", "test_st12", "test_approvals", "test_environment"):
        tt = staged("metrix/e1-v1/tests/%s.py" % tf)
        for fn in [n for n in ast.walk(ast.parse(tt)) if isinstance(n, ast.FunctionDef)]:
            for c in [n for n in ast.walk(fn) if isinstance(n, ast.Call)]:
                if call_name(c) in TEST_FUNCS:
                    args = [a.arg for a in fn.args.args]
                    print(f"    {tf}.{fn.name}({', '.join(args)}):{c.lineno}  {src_of(tt, c)[:120]}")

    # ------------------------------------------------------------------ (2) the TEST-part report
    L = texts["leakage"]
    FL = F["leakage"]
    print("\n== (2) run_test_part: statements")
    rtp = FL["run_test_part"]
    print(f"  parameters {[a.arg for a in rtp.args.args]}")
    for b in body_wo_doc(rtp):
        print(f"  line {b.lineno}: {src_of(L, b)[:170]}")
    tainted = {"test_qa", "general_test", "d2_test"}
    print(f"  flow of the TEST row lists {sorted(tainted)} (every statement that loads one of them or a name derived from them):")
    for b in body_wo_doc(rtp):
        used = names_loaded(b) & tainted
        if not used:
            continue
        new = set()
        if isinstance(b, ast.Assign):
            for t in b.targets:
                new |= {n.id for n in ast.walk(t) if isinstance(n, ast.Name)}
        print(f"    line {b.lineno}: loads {sorted(used)}; binds {sorted(new)}; only inside len(): {only_inside_len(b, tainted)}")
        if isinstance(b, ast.Assign) and isinstance(b.value, ast.ListComp):
            tainted |= new
    later_underscore = [n.lineno for n in ast.walk(rtp) if isinstance(n, ast.Name) and n.id == "_" and isinstance(n.ctx, ast.Load)]
    sh = [b for b in body_wo_doc(rtp) if isinstance(b, ast.Assign) and isinstance(b.value, ast.Call)
          and call_name(b.value) == "substring_hits"]
    tgt = sh[0].targets[0] if sh else None
    ok = bool(sh) and isinstance(tgt, ast.Tuple) and [getattr(e, "id", None) for e in tgt.elts] == ["total", "_"] and not later_underscore
    print(f"  L4: substring_hits(...) result unpacked to (total, _), `_` never read: {verdict('L4 found dropped', ok)}; "
          f"name `found` used in run_test_part: {'found' in names_loaded(rtp)}")
    l4 = [d for d in ast.walk(rtp) if isinstance(d, ast.Dict) and any(isinstance(k, ast.Constant) and k.value == "part" for k in d.keys)
          and any(isinstance(v, ast.Constant) and v.value == "TEST" for v in d.values)]
    keys4 = [k.value for k in l4[0].keys] if l4 else None
    vals4 = [src_of(L, v) for v in l4[0].values] if l4 else None
    want4 = ['"TEST"', 'len(questions)']
    print(f"  L4 detail dict keys {keys4} values {vals4} -> {verdict('L4 detail', keys4 == ['part', 'questions'] and vals4 == want4)}")
    dc = [c for c in ast.walk(rtp) if isinstance(c, ast.Call) and call_name(c) == "_damage_checks"]
    kw = {k.arg: k.value for k in dc[0].keywords} if dc else {}
    ok = bool(dc) and isinstance(kw.get("counts_only"), ast.Constant) and kw["counts_only"].value is True
    print(f"  `{src_of(L, dc[0]) if dc else None}` passes counts_only=True: {verdict('counts_only=True', ok)}")
    rt = [c for c in ast.walk(rtp) if isinstance(c, ast.Call) and call_name(c) == "_report"]
    print(f"  report: `{src_of(L, rt[0])}`; TEST_CHECKS = "
          f"{[ast.literal_eval(n.value) for n in ast.parse(L).body if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') == 'TEST_CHECKS'][0]}")
    fc = [c for c in ast.walk(rtp) if isinstance(c, ast.Call) and call_name(c) == "_fact_checks"]
    print(f"  L3a / L3b / L5: `{src_of(L, fc[0])}` (arguments r, data only; no TEST row list) -> "
          f"{verdict('fact checks args', not (names_loaded(fc[0]) & tainted))}")

    print("\n== (2) _damage_checks: how counts_only reaches l6_part / l8_part")
    dmc = FL["_damage_checks"]
    pidx = {"l6_part": [a.arg for a in FL["l6_part"].args.args].index("counts_only"),
            "l8_part": [a.arg for a in FL["l8_part"].args.args].index("counts_only")}
    print(f"  parameter position of counts_only: {pidx}")
    for c in [n for n in ast.walk(dmc) if isinstance(n, ast.Call) and call_name(n) in pidx]:
        nm = call_name(c)
        kwv = {k.arg: k.value for k in c.keywords}
        arg = kwv.get("counts_only") or (c.args[pidx[nm]] if len(c.args) > pidx[nm] else None)
        ok = isinstance(arg, ast.Name) and arg.id == "counts_only"
        print(f"  line {c.lineno} `{src_of(L, c)}` -> counts_only forwarded: {verdict('forward ' + nm + str(c.lineno), ok)}")
    ret = [b for b in body_wo_doc(dmc) if isinstance(b, ast.Return)][0]
    print(f"  return: {src_of(L, ret)}")

    for fname, key in (("l6_part", "examples"), ("l8_part", "units_hit")):
        fn = FL[fname]
        print(f"\n== (2) {fname}")
        for b in body_wo_doc(fn):
            print(f"  line {b.lineno}: {src_of(L, b)[:160]}")
        init = [b for b in ast.walk(fn) if isinstance(b, ast.Assign) and isinstance(b.value, ast.Dict)
                and any(getattr(t, "id", None) == "detail" for t in b.targets)]
        ik = [k.value for k in init[0].value.keys] if init else None
        iv = [src_of(L, v) for v in init[0].value.values] if init else None
        print(f"  initial detail {dict(zip(ik, iv)) if init else None} -> {verdict(fname + ' init', ik == ['units'] and iv == ['len(unit_texts)'])}")
        locs = under_if_not(fn, key, "counts_only")
        print(f"  assignments detail[{key!r}]: {locs} (line, inside `if not counts_only:`) -> {verdict(fname + ' guard', locs and all(g for _, g in locs))}")
        others = [(b.lineno, b.targets[0].slice.value, src_of(L, b.value)) for b in ast.walk(fn) if isinstance(b, ast.Assign)
                  and isinstance(b.targets[0], ast.Subscript) and isinstance(b.targets[0].slice, ast.Constant)
                  and b.targets[0].slice.value != key]
        print(f"  other detail keys: {others} -> {verdict(fname + ' others', all(s.startswith('len(') for _, _, s in others))}")
        r = [b for b in body_wo_doc(fn) if isinstance(b, ast.Return)][0]
        print(f"  return {src_of(L, r)}")

    print("\n== (2) _report and side effects")
    rp = FL["_report"]
    for b in body_wo_doc(rp):
        print(f"  line {b.lineno}: {src_of(L, b)[:170]}")
    for fname in ("run_test_part", "_damage_checks", "l6_part", "l8_part", "_report", "_fact_checks", "substring_hits",
                  "shared_ngrams", "ngram_set", "word_ngrams"):
        fn = FL[fname]
        side = sorted({call_name(c) for c in ast.walk(fn) if isinstance(c, ast.Call)} &
                      {"print", "open", "write", "write_text", "write_bytes", "dump", "info", "warning", "debug", "log"})
        raises = [src_of(L, r)[:110] for r in ast.walk(fn) if isinstance(r, ast.Raise)]
        print(f"  {fname:15s} output / file calls {side}; raise statements {raises}")
        if side:
            problems.append("side effects " + fname)

    print(f"\nRESULT: {'PASS' if not problems else 'FAIL'}; problems: {problems}")
    sys.exit(0 if not problems else 1)


if __name__ == "__main__":
    main()
