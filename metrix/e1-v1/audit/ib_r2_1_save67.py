# ib_r2_1: round-2 item 1, the in-place saving of protocol v1 section 6.7 (data-auditor, E1-V1 IMPLEMENTATION stage B,
# first work commit, round 2).
#  A. The auditor's own 6.7 rule (two independent formulations written from the protocol text: the literal "set" form
#     and a streaming form that only ever sees a_1..a_j), plus "F at d0 always" (6.7 另外总是保存), applied to the three
#     acquisition curves of tests/test_train.py::test_3_dose_point_handler_saves_in_place_by_6_7 (read from the
#     round-2 tree blob with `ast`, not imported), with the ladder and d0 of tests/conftest.py::small_contract (read the
#     same way). The auditor's saved passes are compared with the test's expected values.
#  B. Prefix invariance of the auditor's rule; agreement of the two formulations on the auditor's own random curves;
#     every qualified bracket end saved.
#  C. The streaming form against the Executor's saved sets of round 1 (reports/impl/b/cases/iso_cases.json, produced
#     by iso.should_save, whose code is unchanged in round 2: checked here).
#  D. Reading (not running) train.dose_point_handler, train.save_reasons, train.train_run (the call site) and
#     iso.should_save / iso.crossed_at in the round-2 tree: printed, with structural checks.
# Exact rationals throughout (protocol 6.4 2a).
import ast
import json
import os
import random
import sys
from fractions import Fraction

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ib_r2_lib as L  # noqa: E402

check = L.Checker()

L.out("== 0. frozen values")
ds = L.frozen_json("DOSE_SPACE.json")
proto = L.frozen_protocol_text()
TARGETS = (Fraction("0.70"), Fraction("0.80"), Fraction("0.90"))
TAU = Fraction("0.10")
check([Fraction(repr(x)) for x in ds["iso"]["targets"]] == list(TARGETS) and Fraction(repr(ds["iso"]["tau_dev"])) == TAU,
      "DOSE_SPACE iso.targets %s, tau_dev %s = Fraction('0.70'), ('0.80'), ('0.90'); Fraction('0.10')" % (ds["iso"]["targets"], ds["iso"]["tau_dev"]))
RULE_67 = ("每个剂量点评测之后:若存在一个比较点 t,使 t 在该点之前尚未被越过(没有 i < j 满足 a_{i−1} < t ≤ a_i),且 |a_j − t| ≤ 0.10,"
           "则保存该剂量点的 checkpoint 并计算 `state_sha256`;否则不保存。")
check(RULE_67 in proto, "protocol 6.7 states the rule (quoted in this script)")
ALWAYS_67 = "另外总是保存:F 在 d0 的 3 个 checkpoint(G0.8、T1)、S 与 Y 的最终 checkpoint、P+ 的最终 checkpoint、Z0 的最终 checkpoint。"
check(ALWAYS_67 in proto, "protocol 6.7 states the always-saved checkpoints (quoted in this script)")
L.out("DOSE_SPACE checkpoint_retention.rule:", ds["checkpoint_retention"]["rule"])
L.out("DOSE_SPACE checkpoint_retention.always_saved:", ds["checkpoint_retention"]["always_saved"])
check(ds["checkpoint_retention"]["always_saved"][0] == "F at d0 (3 seeds)", "always_saved[0] = 'F at d0 (3 seeds)'; no curve method other than F is always saved")


# ------------------------------------------------------------------------------------- the auditor's 6.7 rule

def crossing_at(a, i, t):
    """Does the curve cross t from below at dose point i (1-based, i >= 2): a_{i-1} < t <= a_i."""
    return i >= 2 and a[i - 2] < t <= a[i - 1]


def reasons_set(a, j):
    """Formulation 1 (literal): the targets t with no i < j crossing t, and |a_j - t| <= 0.10. Uses a[0..j-1] only."""
    return [t for t in TARGETS if not any(crossing_at(a, i, t) for i in range(2, j)) and abs(a[j - 1] - t) <= TAU]


def streaming(values):
    """Formulation 2: a streaming decision. The curve is fed one value at a time; the decision at point j is made before
    point j + 1 exists. State: the set of targets crossed so far."""
    crossed, prev, out = set(), None, []
    for j, aj in enumerate(values, 1):
        reasons = [t for t in TARGETS if t not in crossed and abs(aj - t) <= TAU]
        out.append(reasons)
        for t in TARGETS:                          # the crossing at j counts for points after j ("i < j")
            if prev is not None and prev < t <= aj:
                crossed.add(t)
        prev = aj
    return out


def saved_passes(method, a, passes, d0):
    """Dose points saved for a curve method: 6.7, plus F at d0 (always). Returns [(pass, [reasons])] of saved points."""
    res = []
    for j, (k, r) in enumerate(zip(passes, streaming(a)), 1):
        rs = ["6.7 t=%s" % t for t in r]
        if method == "F" and k == d0:
            rs.append("always: F at d0")
        if rs:
            res.append((k, rs))
    return res


def bracket(a, t):
    """6.4 rules 1-2: (lo, hi) 1-based of the qualified bracket, or None (NOT_REACHED)."""
    for j in range(2, len(a) + 1):
        if a[j - 2] < t <= a[j - 1]:
            return (j - 1, j) if (t - a[j - 2] <= TAU and a[j - 1] - t <= TAU) else None
    return None


# ------------------------------------------------------- A. the test's cases, read from the round-2 tree with ast
L.out("== A. tests/test_train.py::test_3_dose_point_handler_saves_in_place_by_6_7 (round-2 tree, read with ast)")
tt = L.module_ast(L.TREE_R2, L.TESTS + "test_train.py")
fn = L.functions(tt)["test_3_dose_point_handler_saves_in_place_by_6_7"]
dec = [d for d in fn.decorator_list if isinstance(d, ast.Call) and ast.unparse(d.func) == "pytest.mark.parametrize"]
check(len(dec) == 1, "one pytest.mark.parametrize decorator")
argnames = ast.literal_eval(dec[0].args[0])
cases = ast.literal_eval(dec[0].args[1])
L.out("parametrize names:", repr(argnames))
for c in cases:
    L.out("  case:", c)
check(argnames == "method, acqs, want" and [c[0] for c in cases] == ["L", "F", "A"],
      "three cases L, F, A")
check([c[1] for c in cases] == [["0.55", "0.65", "0.75", "0.95"], ["0.10", "0.20", "0.30", "0.40"], ["0.85", "0.86", "0.92", "0.99"]],
      "the curves are those of the instruction (L 0.55 0.65 0.75 0.95; F 0.10 0.20 0.30 0.40; A 0.85 0.86 0.92 0.99)")
sc_calls = [n for n in ast.walk(fn) if isinstance(n, ast.Call) and ast.unparse(n.func) == "small_contract"]
check(len(sc_calls) == 1, "one small_contract call")
kw = {k.arg: ast.literal_eval(k.value) for k in sc_calls[0].keywords}
L.out("small_contract keywords:", kw)
check(kw == {"passes": 4, "ladder": (1, 2, 3, 4)}, "small_contract(contract, passes=4, ladder=(1, 2, 3, 4))")
conf = L.module_ast(L.TREE_R2, L.TESTS + "conftest.py")
sc = L.functions(conf)["small_contract"]
sc_src = ast.unparse(sc)
d0_kw = [k for n in ast.walk(sc) if isinstance(n, ast.Call) for k in n.keywords if k.arg == "d0"]
check(len(d0_kw) == 1 and ast.unparse(d0_kw[0].value) == "ladder[len(ladder) // 2]",
      "conftest.small_contract sets d0 = ladder[len(ladder) // 2] (expression read: %s)" % (ast.unparse(d0_kw[0].value) if d0_kw else None))
pass_kw = [k for n in ast.walk(sc) if isinstance(n, ast.Call) for k in n.keywords if k.arg == "passes"]
L.out("small_contract keyword arguments named 'passes':", [ast.unparse(k.value) for k in pass_kw])
check(sorted(ast.unparse(k.value) for k in pass_kw) == ["passes", "tuple(ladder)"],
      "small_contract: methods F, L, A get passes=passes; dose.passes = tuple(ladder)")
check("for m in ('F', 'L', 'A')" in sc_src, "small_contract changes F, L, A only")
ladder = kw["ladder"]
d0 = ladder[len(ladder) // 2]
L.out("ladder", ladder, "-> d0 =", d0, "(the 3rd dose point)")
check(d0 == 3, "d0 = 3 passes = the 3rd dose point")
# the targets and tau of small_contract are those of the frozen contract (dataclasses.replace keeps them)
check("targets" not in sc_src and "tau_dev" not in sc_src, "small_contract does not change targets or tau_dev")

for method, acqs, want in cases:
    a = [Fraction(x) for x in acqs]
    mine = saved_passes(method, a, ladder, d0)
    lit = [(j, reasons_set(a, j)) for j in range(1, len(a) + 1)]
    L.out("-- %s  a = %s" % (method, [str(x) for x in a]))
    for (j, rs), stream_rs in zip(lit, streaming(a)):
        L.out("   dose point j=%d (pass %d) a_j=%-5s 6.7 targets (literal) %-14s (streaming) %-14s%s" % (
            j, ladder[j - 1], a[j - 1], [str(t) for t in rs], [str(t) for t in stream_rs],
            "  + always: F at d0" if method == "F" and ladder[j - 1] == d0 else ""))
    check(all(rs == st for (j, rs), st in zip(lit, streaming(a))), "%s: the two formulations agree at every dose point" % method)
    got = [k for k, _ in mine]
    L.out("   auditor saved passes:", got, " reasons:", mine)
    L.out("   test expected want:  ", want)
    check(got == want, "%s: the auditor's saved passes %s = the test's expected value %s" % (method, got, want))
    for t in TARGETS:
        b = bracket(a, t)
        L.out("   t=%s bracket %s" % (t, "NOT_REACHED" if b is None else "lo=%d hi=%d (passes %d, %d)" % (b[0], b[1], ladder[b[0] - 1], ladder[b[1] - 1])))
        if b is not None:
            check({ladder[b[0] - 1], ladder[b[1] - 1]} <= set(got), "%s: both ends of the t=%s bracket are saved" % (method, t))

# ------------------------------------------------------------------------------- B. properties of the auditor's rule
L.out("== B. properties of the auditor's rule (auditor's own random curves)")
r = random.Random(202611292)
n_seq = n_prefix = n_brackets = bad_formul = bad_prefix = bad_ends = 0
for _ in range(20000):
    n = r.choice([4, 10])
    den = r.choice([240, 100, 20, 10])
    kind = r.randrange(3)
    if kind == 0:
        v = sorted(r.randint(0, den) for _ in range(n))
    elif kind == 1:
        v = [r.randint(0, den) for _ in range(n)]
    else:
        v = [min(den, max(0, x + r.randint(-den // 5, den // 5))) for x in sorted(r.randint(0, den) for _ in range(n))]
    a = [Fraction(x, den) for x in v]
    n_seq += 1
    st = streaming(a)
    if any(reasons_set(a, j) != st[j - 1] for j in range(1, n + 1)):
        bad_formul += 1
    # prefix invariance: the decisions at 1..j do not depend on a_{j+1}..a_n
    j = r.randint(1, n)
    b = a[:j] + [Fraction(r.randint(0, den), den) for _ in range(n - j)]
    n_prefix += 1
    if streaming(b)[:j] != st[:j] or [reasons_set(b, i) for i in range(1, j + 1)] != st[:j]:
        bad_prefix += 1
    saved = {jj for jj in range(1, n + 1) if st[jj - 1]}
    for t in TARGETS:
        br = bracket(a, t)
        if br is not None:
            n_brackets += 1
            bad_ends += not set(br) <= saved
check(bad_formul == 0, "literal and streaming formulations agree on %d curves (lengths 4 and 10)" % n_seq)
check(bad_prefix == 0, "prefix invariance on %d curves: decisions at 1..j unchanged when a_{j+1}.. are redrawn" % n_prefix)
check(bad_ends == 0, "%d qualified brackets, ends not saved: %d" % (n_brackets, bad_ends))

# --------------------------------------------- C. streaming form vs the Executor's saved sets of round 1 (unchanged)
L.out("== C. the streaming form against the Executor's 300 saved sets (iso_cases.json, by iso.should_save)")
iso_cases = json.loads(L.blob(L.TREE_R2, L.CASES + "iso_cases.json").decode("utf-8"))
mism = 0
for c in iso_cases:
    a = [Fraction(x) for x in c["acq"]]
    if [j for j, rs in enumerate(streaming(a), 1) if rs] != c["saved"]:
        mism += 1
check(len(iso_cases) == 300 and mism == 0, "300 sequences, saved sets equal: mismatches %d" % mism)
cases_py = L.blob(L.TREE_R2, L.P + "reports/impl/b/cases.py").decode("utf-8")
check('e["saved"] = [j for j in range(1, len(sq) + 1) if ISO.should_save(sq, j, c.dose.targets, c.dose.tau_dev)]' in cases_py,
      "cases.py (read) fills 'saved' with iso.should_save(sq, j, ...) for j = 1..10")
iso1, iso2 = L.module_ast(L.TREE_R1, L.SRC + "iso.py"), L.module_ast(L.TREE_R2, L.SRC + "iso.py")
f1, f2 = L.functions(iso1), L.functions(iso2)
for name in ("should_save", "crossed_at", "bracket", "_exact"):
    check(ast.unparse(f1[name]) == ast.unparse(f2[name]), "iso.%s: code identical in the round-1 and round-2 trees" % name)
check(L.strip_docstrings(iso1) == L.strip_docstrings(iso2), "iso.py: the round-2 change is docstring only (ASTs without docstrings equal)")

# ------------------------------------------------------------------- D. reading the production path (not run)
L.out("== D. the production path in the round-2 tree (read, not run)")
tr2 = L.module_ast(L.TREE_R2, L.SRC + "train.py")
tf = L.functions(tr2)
for name in ("save_reasons", "dose_point_handler"):
    L.out("---- train.%s (ast.unparse of the round-2 blob)" % name)
    for line in ast.unparse(tf[name]).splitlines():
        L.out("   | " + line)
L.out("---- iso.should_save, iso.crossed_at (ast.unparse of the round-2 blob)")
for name in ("crossed_at", "should_save"):
    for line in ast.unparse(f2[name]).splitlines():
        L.out("   | " + line)

h = tf["handle"]
stmts = [ast.unparse(s) for s in h.body]
L.out("handle(event) statements in order:")
for s in stmts:
    L.out("   - " + s.replace("\n", " "))
check(stmts[0] == "ev = evaluate(event['model'])" and stmts[1] == "a = Fraction(acquisition(ev))" and stmts[2] == "j = event['dose_index']",
      "handle: evaluate the model of this dose point, then its Acq, then the dose index")
ifj = h.body[3]
check(isinstance(ifj, ast.If) and ast.unparse(ifj.test) == "j is not None" and ast.unparse(ifj.body[0]) == "acqs.append(a)"
      and "if len(acqs) != j:" in ast.unparse(ifj),
      "handle: a curve point appends a_j and requires len(acqs) == j (a_1..a_j exactly, in order)")
check(stmts[4] == "reasons = save_reasons(spec, contract, event['pass'], j, acqs)",
      "handle: the 6.7 decision is save_reasons(spec, contract, pass, j, acqs) with acqs = a_1..a_j at this moment")
check("if reasons else None" in stmts[5] and stmts[5].startswith("ck = save_checkpoint(event['model'], spec, event['pass'], ckpt_dir"),
      "handle: save_checkpoint of this model at this pass iff reasons is non-empty; no other save")
check(stmts[6] == "return {'evaluation': ev, 'acq': str(a), 'save_reasons': reasons, 'checkpoint': ck}", "handle returns the record")
calls_in_handler = sorted({ast.unparse(n.func) for n in ast.walk(tf["dose_point_handler"]) if isinstance(n, ast.Call)})
L.out("calls in dose_point_handler:", calls_in_handler)
check(set(calls_in_handler) == {"evaluate", "Fraction", "acquisition", "acqs.append", "len", "ImplementationFail",
                                "save_reasons", "save_checkpoint", "str"},
      "dose_point_handler calls nothing else (no file read, no lookahead)")
sr = ast.unparse(tf["save_reasons"])
check("ISO.should_save(acqs, j, contract.dose.targets, contract.dose.tau_dev)" in sr, "save_reasons: curves use iso.should_save(acqs, j, targets, tau_dev)")
check("if spec.method == 'F' and k == contract.dose.d0:" in sr and "out.append('always: F at d0')" in sr, "save_reasons: F at d0 always")
check("out.append('always: %s final' % spec.method)" in sr and "if contract.methods[spec.method].curve:" in sr,
      "save_reasons: a control (not a curve) is always saved at its last pass")
ss = ast.unparse(f2["should_save"])
check("a = _exact(acqs[:j])" in ss and "c = crossed_at(a[:j - 1], t)" in ss and "if c is None and abs(a[j - 1] - t) <= Fraction(tau_dev):" in ss,
      "should_save: uses a_1..a_j only; 'not crossed before j' = no crossing within a_1..a_{j-1}; |a_j - t| <= tau_DEV")
ca = ast.unparse(f2["crossed_at"])
check("for j in range(2, len(a) + 1):" in ca and "if a[j - 2] < t <= a[j - 1]:" in ca, "crossed_at: a_{j-1} < t <= a_j for j >= 2")
trun = ast.unparse(tf["train_run"])
check("if k in points and s == last_of_pass[k]:" in trun and "out = on_dose_point({'spec': spec, 'pass': k, 'dose_index': points[k], 'step': s, 'model': model, 'accounting': acct})" in trun,
      "train_run: on_dose_point is called inside the step loop right after the last step of pass k (later passes not yet trained)")
check("record.update(out or {})" in trun, "train_run: the handler's record (with 'checkpoint') is stored in RunResult.dose_points")
dp = ast.unparse(tf["dose_points"])
check("return {k: j for j, k in enumerate(contract.dose.passes, 1)}" in dp, "dose_points: curve dose index j = position of pass k in dose.passes (1-based)")
check(all(isinstance(n, ast.FunctionDef) for n in [tf["dose_point_handler"]]) and
      not any(isinstance(n, ast.Call) and ast.unparse(n.func) == "dose_point_handler" for n in ast.walk(tr2)),
      "observation: dose_point_handler has no caller inside train.py (the caller is the stage-C entry; the test drives it)")

# ------------------------------------------------------- E. observation: exactness of the Acq given to the handler
L.out("== E. observation: how the handler takes the Acq (protocol 6.4 2a: exact rationals)")
handle_src = ast.unparse(h)
check("a = Fraction(acquisition(ev))" in handle_src and "isinstance" not in handle_src,
      "handle converts acquisition(ev) with Fraction(...) and has no type check of its own")
ex = ast.unparse(f2["_exact"])
check("if not isinstance(v, (int, Fraction)):" in ex, "iso._exact (inside should_save) rejects a float, but it receives the already converted Fraction")
L.out("auditor arithmetic: Fraction(0.7) =", Fraction(0.7), "<", "Fraction('0.70'):", Fraction(0.7) < Fraction("0.70"))
L.out("auditor arithmetic: |Fraction(0.8) - Fraction('0.70')| =", abs(Fraction(0.8) - Fraction("0.70")), "> Fraction('0.10'):",
      abs(Fraction(0.8) - Fraction("0.70")) > TAU)
a_exact, a_float = [Fraction("0.80")], [Fraction(0.8)]
L.out("auditor rule at j=1, a_1 = 0.80: exact input ->", [str(t) for t in reasons_set(a_exact, 1)],
      "; the same value passed as the float 0.8 ->", [str(t) for t in reasons_set(a_float, 1)])
L.out("(stats.acc returns a Fraction, so the formal path gives exact values; a float would be converted silently. MINOR, see report.)")

sys.exit(check.result())
