# ib_r2_2: round-2 item 2, interpretation V1-I17 against iso.freeze_content (data-auditor, E1-V1 IMPLEMENTATION
# stage B, first work commit, round 2). Read from the round-2 tree blobs with `ast`; nothing of the Executor is
# imported or run.
#  1. V1-I17 as registered (interpretations.ENTRIES, resolved from the AST): fields, status, the protocol phrases it
#     cites are in the frozen protocol; the ids V1-I1..V1-I17 and their statuses.
#  2. iso.freeze_content: every write into the TEST list `want` sits under `if x["status"] == COMPARABLE`; the status
#     comes from iso_points -> method_status (all seeds BRACKETED); the list is keyed (method, seed, dose index), i.e.
#     deduplicated, and sorted method / seed / dose; the round-2 change of iso.py is docstring only.
#  3. The auditor's own model of the V1-I17 list on the auditor's own curves (3 methods x 3 seeds x 10 points), with the
#     count of checkpoints that V1-I17 leaves out compared with "every bracketed seed" (illustration of the scope).
import ast
import os
import random
import sys
from fractions import Fraction

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ib_r2_lib as L  # noqa: E402

check = L.Checker()
proto = L.frozen_protocol_text()
ds = L.frozen_json("DOSE_SPACE.json")

L.out("== 1. V1-I17 in interpretations.py (round-2 tree, AST)")
it = L.module_ast(L.TREE_R2, L.SRC + "interpretations.py")
consts = {}
for node in it.body:
    if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) and \
            isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
        consts[node.targets[0].id] = node.value.value
L.out("module string constants:", consts)


def lit(node):
    """literal_eval with the module's string constants substituted for names."""
    if isinstance(node, ast.Name):
        return consts[node.id]
    if isinstance(node, ast.Dict):
        return {lit(k): lit(v) for k, v in zip(node.keys, node.values)}
    if isinstance(node, (ast.Tuple, ast.List)):
        return [lit(e) for e in node.elts]
    return ast.literal_eval(node)


entries_node = [n for n in it.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", None) == "ENTRIES"]
check(len(entries_node) == 1, "one ENTRIES assignment")
entries = lit(entries_node[0].value)
ids = [e["id"] for e in entries]
L.out("ids:", ids)
check(ids == ["V1-I%d" % i for i in range(1, 18)], "ids V1-I1 .. V1-I17, in order, unique")
for e in entries:
    L.out("  %-6s stage %s status %s" % (e["id"], e["stage"], e["status"]))
check(all(e["status"] == consts["ACCEPTED_A"] for e in entries[:6]) and all(e["status"] == consts["PENDING"] for e in entries[6:]),
      "V1-I1..I6 ACCEPTED (stage A); V1-I7..I17 PENDING_REVIEW_GATE (stage B)")
it1 = L.module_ast(L.TREE_R1, L.SRC + "interpretations.py")
en1 = [n for n in it1.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", None) == "ENTRIES"]
entries_r1 = lit(en1[0].value)
check(len(entries_r1) == 16 and entries[:16] == entries_r1 and len(entries) == 17,
      "ENTRIES: round 1 had V1-I1..I16; round 2 = the same 16 entries unchanged + V1-I17 appended")
check(L.strip_docstrings(ast.Module(body=[n for n in it1.body if not (isinstance(n, ast.Assign) and getattr(n.targets[0], "id", None) == "ENTRIES")], type_ignores=[]))
      == L.strip_docstrings(ast.Module(body=[n for n in it.body if not (isinstance(n, ast.Assign) and getattr(n.targets[0], "id", None) == "ENTRIES")], type_ignores=[])),
      "interpretations.py: everything other than ENTRIES is unchanged (pending(), pending_problem(), as_records())")
e17 = entries[16]
for k in ("id", "status", "stage", "where", "protocol", "text"):
    L.out("V1-I17 %-8s %s" % (k, e17[k]))
check(e17["status"] == consts["PENDING"] and e17["stage"] == "B" and e17["where"] == "iso.freeze_content",
      "V1-I17: PENDING, stage B, where iso.freeze_content")
pend_fn = [n for n in it.body if isinstance(n, ast.FunctionDef) and n.name == "pending"]
check(pend_fn and "e.get('status', PENDING) == PENDING" in ast.unparse(pend_fn[0]),
      "pending() lists every PENDING entry (so V1-I17 keeps every TEST path refusing until ruled)")
for phrase, where in [("对每个可比较的 (X, t)", "6.5"), ("TEST 要评测的全部 checkpoint 清单", "6.8"),
                      ("3 个种子都不是 NOT_REACHED,方法 X 在 t 才可比较;否则 X 在 t 记为 NOT_REACHED,不参与 t 的任何比较", "6.4 rule 4")]:
    check(phrase in proto and (phrase in e17["protocol"] or where == "6.4 rule 4"),
          "protocol %s contains '%s'%s" % (where, phrase, " (cited in V1-I17.protocol)" if phrase in e17["protocol"] else ""))
check("6.4 rule 4" in e17["protocol"] and "9.3" in e17["protocol"], "V1-I17.protocol also cites 6.4 rule 4 and 9.3")
L.out("DOSE_SPACE iso.method_rule:", ds["iso"]["method_rule"])
check(ds["iso"]["method_rule"].startswith("a method is comparable at t only if all 3 seeds are bracketed"),
      "DOSE_SPACE iso.method_rule = 'all 3 seeds are bracketed' (V1-I17 says the same)")
check("(all 3 seeds bracketed)" in e17["text"] and "When a method is NOT_REACHED at t, the checkpoints of its bracketed seeds are not evaluated on TEST" in e17["text"],
      "V1-I17 text: comparable = all 3 seeds bracketed; a NOT_REACHED method's bracketed seeds are not on the TEST list")

L.out("== 2. iso.freeze_content and iso.method_status (round-2 tree, AST)")
iso2 = L.module_ast(L.TREE_R2, L.SRC + "iso.py")
iso1 = L.module_ast(L.TREE_R1, L.SRC + "iso.py")
f2, f1 = L.functions(iso2), L.functions(iso1)
check(L.strip_docstrings(iso1) == L.strip_docstrings(iso2), "iso.py: round-2 change is docstring only")
fc = f2["freeze_content"]
for line in ast.unparse(fc).splitlines():
    L.out("   | " + line)
check("Only comparable (method, t) contribute to the TEST\n    list (interpretation V1-I17)." in (ast.get_docstring(fc, clean=False) or ""),
      "freeze_content docstring cites V1-I17")


def parents(tree):
    par = {}
    for p in ast.walk(tree):
        for c in ast.iter_child_nodes(p):
            par[c] = p
    return par


par = parents(fc)
writes = [n for n in ast.walk(fc) if isinstance(n, ast.Subscript) and isinstance(n.ctx, ast.Store)
          and isinstance(n.value, ast.Name) and n.value.id == "want"]
L.out("writes into want:", [ast.unparse(w) for w in writes])
guards = []
for w in writes:
    p, g = w, []
    while p in par:
        p = par[p]
        if isinstance(p, ast.If):
            g.append(ast.unparse(p.test))
    guards.append(g)
L.out("enclosing if-tests of each write:", guards)
check(len(writes) == 1 and guards[0] == ["x['status'] == COMPARABLE"],
      "the only write into the TEST list is under `if x['status'] == COMPARABLE` (no other condition, no other write)")
check(ast.unparse(writes[0]) == "want[m, s, e[side]['dose_index']]",
      "the TEST list is keyed (method, seed, dose index): deduplicated across t")
calls_on_want = [ast.unparse(n) for n in ast.walk(fc) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                 and isinstance(n.func.value, ast.Name) and n.func.value.id == "want"]
L.out("method calls on want:", calls_on_want)
check(all(c == "want.items()" for c in calls_on_want), "no other mutation of want (the only method call on it is the read want.items())")
src_fc = ast.unparse(fc)
check("sorted(want.items(), key=lambda kv: (order[kv[0][0]],) + kv[0][1:])" in src_fc and "order = {m: i for i, m in enumerate(points)}" in src_fc,
      "the list is ordered by method (order of points), seed, dose index")
check("for side in ('lo', 'hi'):" in src_fc, "both bracket ends (lo, hi) of each seed")
ms = ast.unparse(f2["method_status"])
L.out("   | " + ms.replace("\n", "\n   | "))
check("return COMPARABLE if per_seed and all((b['status'] == BRACKETED for b in per_seed.values())) else NOT_REACHED" in ms,
      "method_status: COMPARABLE iff at least one seed and every seed given is BRACKETED")
ip = ast.unparse(f2["iso_points"])
check("out[m][t_label(t)] = {'seeds': b, 'status': method_status(b)}" in ip, "iso_points: the per-(method, t) status is method_status of its seeds")
check("3" not in ms and "len(" not in ms and "len(" not in ip,
      "observation: neither method_status nor iso_points checks that a method has exactly 3 seeds (see MINOR in the report)")

L.out("== 3. the auditor's model of the V1-I17 TEST list (own curves; illustration)")
TARGETS = (Fraction("0.70"), Fraction("0.80"), Fraction("0.90"))
TAU = Fraction("0.10")


def bracket(a, t):
    for j in range(2, len(a) + 1):
        if a[j - 2] < t <= a[j - 1]:
            return (j - 1, j) if (t - a[j - 2] <= TAU and a[j - 1] - t <= TAU) else None
    return None


def lists(curves):
    v17, every = set(), set()
    for m, seeds in curves.items():
        for t in TARGETS:
            b = {s: bracket(a, t) for s, a in seeds.items()}
            for s, br in b.items():
                if br is not None:
                    every |= {(m, s, br[0]), (m, s, br[1])}
            if len(b) == 3 and all(br is not None for br in b.values()):
                for s, br in b.items():
                    v17 |= {(m, s, br[0]), (m, s, br[1])}
    return v17, every


r = random.Random(2026112917)
tot17 = totev = n_sets = with_excl = 0
for _ in range(2000):
    curves = {}
    for m in ("F", "L", "A"):
        curves[m] = {}
        for s in (101, 202, 303):
            x, v = r.randint(60, 150), []
            for _ in range(10):                      # own smooth-ish monotone curves in steps of 1/240
                v.append(min(240, x))
                x += r.randint(0, 30)
            curves[m][s] = [Fraction(x, 240) for x in v]
    v17, every = lists(curves)
    assert v17 <= every
    n_sets += 1
    tot17 += len(v17)
    totev += len(every)
    with_excl += len(every - v17) > 0
L.out("auditor model on %d own curve sets: V1-I17 list %d checkpoints in total, 'every bracketed seed' %d; sets where V1-I17 leaves something out: %d" % (
    n_sets, tot17, totev, with_excl))
check(tot17 <= totev, "the V1-I17 list is a subset of the 'every bracketed seed' list (by construction)")

sys.exit(check.result())
