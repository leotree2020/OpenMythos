# ib_w2r2_2 (item 2): exactness of the TEST acquisition and matching (protocol 6.4 2a, 6.5).
# (a) own decision rule of protocol 6.5 (|Acq_TEST(X) - Acq_TEST(F)| > tau_TEST -> MATCH_FAILED, strict), applied to the
#     numbers of tests/test_iso.py::test_test_matching_refuses_floats with exact rationals and with floats;
# (b) the expectations written in that test (ast), compared with (a);
# (c) read-only analysis (ast) of iso._exact, iso.acq_test, iso.match_status, gate.test_match, gate.gate_m, the source
#     of tau_TEST (contract) and of the TEST accuracies (stats.fact_scores / acc, evaluate.judge): can a float still
#     enter the decision?
import ast
import decimal
import os
import re
import sys
from fractions import Fraction

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ib_w2r2_lib as L  # noqa: E402

c = L.Checker()
proto = L.frozen_protocol_text()
iso_js = L.frozen_json("DOSE_SPACE.json")["iso"]


def judge(x, f, tau):
    """Protocol 6.5 (own code): MATCH_FAILED iff |x - f| > tau (strict)."""
    return "MATCH_FAILED" if abs(x - f) > tau else "MATCHED"


L.out("== (a) own judgment, protocol 6.5 with tau_TEST from the frozen files")
m = re.search(r'`Fraction\("0\.05"\)`', proto)
c(m is not None and iso_js["tau_test"] == 0.05, "protocol 6.4 2a writes tau_TEST as Fraction(\"0.05\"); DOSE_SPACE iso.tau_test = 0.05")
tau = Fraction("0.05")
x_e, f_e = Fraction("0.75"), Fraction("0.70")
L.out("exact: Acq_TEST(X) = %s, Acq_TEST(F) = %s, |diff| = %s, tau = %s -> %s" % (x_e, f_e, abs(x_e - f_e), tau,
                                                                              judge(x_e, f_e, tau)))
c(judge(x_e, f_e, tau) == "MATCHED", "exact rationals: |0.75 - 0.70| = 1/20 is not > 1/20 -> MATCHED")
fd = abs(0.75 - 0.70)
L.out("float arithmetic: |0.75 - 0.70| = %r (exactly %s); float 0.05 = %s -> %s" % (
    fd, decimal.Decimal(fd), decimal.Decimal(0.05), "MATCH_FAILED" if fd > 0.05 else "MATCHED"))
c(fd > 0.05, "IEEE doubles: |0.75 - 0.70| > 0.05 -> MATCH_FAILED")
fr = Fraction(0.75) - Fraction(0.7)
L.out("Fraction of the floats: Fraction(0.75) - Fraction(0.7) = %s = %s" % (fr, decimal.Decimal(fr.numerator) / fr.denominator))
c(judge(Fraction(0.75), Fraction(0.7), tau) == "MATCH_FAILED", "Fraction(float) inputs against Fraction(\"0.05\") -> MATCH_FAILED")
c(judge(Fraction(0.75), Fraction(0.7), Fraction(0.05)) == "MATCH_FAILED", "Fraction(float) inputs against Fraction(0.05) -> MATCH_FAILED")
# the acq_test example of the test: lo 0.6 (float), hi 0.8, w 1/2
w = Fraction(1, 2)
acq_e = (1 - w) * Fraction("0.6") + w * Fraction("0.8")
acq_f = (1 - w) * Fraction(0.6) + w * Fraction("0.8")
L.out("acq_test example: exact (1-w)*0.6 + w*0.8 = %s; with the float 0.6: %s (differs by %s)" % (
    acq_e, decimal.Decimal(acq_f.numerator) / acq_f.denominator, acq_e - acq_f))
c(acq_e == Fraction(7, 10) and acq_f != acq_e, "acq_test: the float 0.6 makes the TEST acquisition inexact")
c(judge(acq_e, Fraction("0.75"), tau) == "MATCHED" and judge(acq_f, Fraction("0.75"), tau) == "MATCH_FAILED",
  "against F = 0.75: exact acquisition MATCHED, float-derived acquisition MATCH_FAILED (a float flips the match)")

L.out("== (b) the expectations of tests/test_iso.py::test_test_matching_refuses_floats (ast)")
tt = ast.parse(L.test_text("test_iso.py"))
fn = L.functions(tt).get("test_test_matching_refuses_floats")
c(fn is not None, "the test exists in the review tree")
body = [ast.unparse(s) for s in fn.body]
for s in body:
    L.out("   ", s.replace("\n", " | "))
want = ["assert ISO.match_status(Fr('0.75'), Fr('0.70'), Fr('0.05')) == ISO.MATCHED",
        "assert Fr(0.75) - Fr(0.7) > Fr('0.05')"]
c([s for s in body if s.startswith("assert")] == want, "asserts: exact -> MATCHED; Fr(0.75) - Fr(0.7) > Fr('0.05')")
raises = [s for s in body if s.startswith("with pytest.raises")]
c(len(raises) == 2 and all("pytest.raises(TypeError, match='not exact')" in s for s in raises),
  "two pytest.raises(TypeError, match='not exact') blocks")
c("ISO.match_status(0.75, Fr('0.70'), Fr('0.05'))" in raises[0] and "ISO.acq_test(0.6, Fr('0.8'), Fr(1, 2))" in raises[1],
  "the refused calls pass the floats 0.75 (match_status) and 0.6 (acq_test)")
c(judge(x_e, f_e, tau) == "MATCHED" and fr > tau,
  "auditor = test: exact MATCHED (assert 1), float difference > tau (assert 2); a float would judge MATCH_FAILED")

L.out("== (c) read-only: iso._exact, acq_test, match_status")
it = ast.parse(L.src_text("iso.py"))
F = L.functions(it)
ex = F["_exact"]
L.out("   _exact:", ast.unparse(ex).replace("\n", " | "))
isinst = [n for n in ast.walk(ex) if isinstance(n, ast.Call) and L.dotted(n.func) == "isinstance"]
types = [ast.unparse(e) for e in isinst[0].args[1].elts] if isinst and isinstance(isinst[0].args[1], ast.Tuple) else None
checked_name = ast.unparse(isinst[0].args[0]) if isinst else None
loop = [n for n in ex.body if isinstance(n, ast.For)]
loop_vars = ast.unparse(loop[0].target) if loop else None
c(types == ["int", "Fraction"], "_exact accepts only instances of (int, Fraction): %s" % types)
c(checked_name == "v" and loop_vars == "(v, x)" and "zip(values, out)" in ast.unparse(loop[0].iter),
  "the type test is on the caller's original value v (not on its Fraction conversion)")
raise_ = [n for n in ast.walk(ex) if isinstance(n, ast.Raise)]
c(raise_ and L.dotted(raise_[0].exc.func) == "TypeError" and any("not exact" in s for s in L.strings_in(raise_[0])),
  "a non-exact value raises TypeError('... not exact ...')")
T = {"int": int, "Fraction": Fraction}
acc_types = tuple(T[t] for t in types)


class SubFloat(float):          # stands for numpy.float64 and other float subclasses
    pass


samples = [("float 0.75", 0.75, False), ("float subclass", SubFloat(0.75), False), ("str '0.75'", "0.75", False),
           ("Decimal('0.75')", decimal.Decimal("0.75"), False), ("int 1", 1, True), ("bool True", True, True),
           ("Fraction('3/4')", Fraction(3, 4), True), ("Fraction(0.7) (made from a float)", Fraction(0.7), True)]
for label, v, expect in samples:
    got = isinstance(v, acc_types)
    L.out("   accepted by the (int, Fraction) test: %-36s %s" % (label, got))
    c(got == expect, "%s %s" % (label, "accepted" if expect else "refused"))
for name, params, unpack in (("acq_test", ["test_acc_lo", "test_acc_hi", "w"], ["lo", "hi", "w"]),
                             ("match_status", ["acq_x", "acq_f", "tau_test"], ["x", "f", "tau"])):
    fnode = F[name]
    args = [a.arg for a in fnode.args.args]
    first = [s for s in fnode.body if not (isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant))][0]
    L.out("   %s%s: %s" % (name, tuple(args), ast.unparse(first)))
    ok_first = (isinstance(first, ast.Assign) and isinstance(first.value, ast.Call) and L.dotted(first.value.func) == "_exact"
                and [ast.unparse(e) for e in first.value.args[0].elts] == params
                and [ast.unparse(e) for e in first.targets[0].elts] == unpack)
    c(args == params and ok_first, "%s: first statement passes all of %s through _exact" % (name, params))
    rest = fnode.body[fnode.body.index(first) + 1:]
    used = {n.id for s in rest for n in ast.walk(s) if isinstance(n, ast.Name)}
    raw = sorted(set(params) - set(unpack) & used)
    c(not raw and not [n for s in rest for n in ast.walk(s) if isinstance(n, ast.Call) and L.dotted(n.func) in ("Fraction", "float")],
      "%s: after _exact only the exact names %s are used; no Fraction()/float() conversion" % (name, unpack))
    L.out("   %s returns: %s" % (name, ast.unparse(rest[-1])))
for name in ("bracket", "should_save"):
    c(any(L.dotted(n.func) == "_exact" for n in ast.walk(F[name]) if isinstance(n, ast.Call)),
      "%s (DEV acquisitions, source of w) goes through _exact" % name)
c("w = (t - lo) / (hi - lo)" in ast.unparse(F["bracket"]), "bracket: w = (t - lo) / (hi - lo) of exact values (a Fraction)")
fc = ast.unparse(F["_jsonable"])
c("out['w'] = str(b['w'])" in fc and "out['w_float'] = float(b['w'])" in fc,
  "freeze record JSON holds w as str and w_float as float: either one passed back to acq_test is refused by _exact")

L.out("== (c) read-only: gate.test_match and gate.gate_m")
gt = ast.parse(L.src_text("gate.py"))
G = L.functions(gt)
tm = ast.unparse(G["test_match"])
L.out("   " + tm.replace("\n", "\n   "))
c("ISO.acq_test(test_acc[x][s][p['seeds'][s]['lo']], test_acc[x][s][p['seeds'][s]['hi']], p['seeds'][s]['w'])" in tm,
  "test_match: Acq_TEST per seed by ISO.acq_test(TEST Acc lo, TEST Acc hi, the DEV w of the bracket)")
c("sum(vals, Fraction(0)) / len(vals)" in tm, "test_match: seed mean as sum(vals, Fraction(0)) / len(vals) (exact)")
c("ISO.match_status(out[x, tl]['acq_test'], out['F', tl]['acq_test'], contract.dose.tau_test)" in tm,
  "test_match: ISO.match_status(Acq_TEST(X), Acq_TEST(F), contract.dose.tau_test)")
c(not [n for n in ast.walk(G["test_match"]) if isinstance(n, ast.Call) and L.dotted(n.func) == "float"],
  "test_match: no float() anywhere")
gm = ast.unparse(G["gate_m"])
c("if (split == cmp_c.primary_split) != (match is not None):" in gm and "raise ValueError(" in gm,
  "gate_m: raises unless match is given exactly on the primary split")
uses = sorted(set(re.findall(r"match\[[^\]]*\]\[[^\]]*\]", gm)))
c(uses == ["match[x, tl]['status']"], "gate_m reads only match[(x, t)]['status'] (it does not recompute): %s" % uses)
ct = L.src_text("contract.py")
c('primary_split="TEST"' in ct, "contract: Comparisons(primary_split=\"TEST\")")
cta = ast.parse(ct)
exact_fn = ast.unparse(L.functions(cta)["exact"])
dose_fn = ast.unparse(L.functions(cta)["_dose"])
c("return Fraction(repr(x)) if isinstance(x, float) else Fraction(x)" in exact_fn,
  "contract.exact: a JSON float becomes Fraction(repr(x)) (0.05 -> Fraction('0.05'))")
c("tau_test=exact(iso['tau_test'])" in dose_fn, "contract._dose: tau_test = exact(DOSE_SPACE iso.tau_test)")
c(Fraction(repr(iso_js["tau_test"])) == Fraction(1, 20), "own: Fraction(repr(0.05)) = 1/20 (the frozen tau_TEST, exact)")
callers = []
for p in L.tree_paths(L.TREE, L.SRC):
    if p.endswith(".py"):
        for i, line in enumerate(L.blob(L.TREE, p).decode("utf-8").splitlines(), 1):
            if re.search(r"\b(acq_test|match_status|test_match)\(", line) and not re.match(r"\s*def ", line):
                callers.append("%s:%d" % (p.rsplit("/", 1)[1], i))
L.out("   call sites of acq_test / match_status / test_match in src:", callers)
c(sorted(callers) == ["gate.py:306", "gate.py:312"], "only gate.test_match calls acq_test and match_status; nothing in "
  "src calls test_match yet (the stage-C driver)")

L.out("== (c) read-only: where the TEST accuracies come from")
st = ast.parse(L.src_text("stats.py"))
S = L.functions(st)
c("return {f: Fraction(num[f], den[f]) for f in num}" in ast.unparse(S["fact_scores"]) and
  "(1 if r[key] else 0)" in ast.unparse(S["fact_scores"]),
  "stats.fact_scores: Score(f) = Fraction(correct count, question count) of integer counts")
c("sum((Fraction(scores[f]) for f in fact_ids), Fraction(0)) / len(fact_ids)" in ast.unparse(S["acc"]),
  "stats.acc: exact mean of the Scores (note: Fraction(scores[f]) also takes a float score without refusing it)")
ev = ast.unparse(L.functions(ast.parse(L.src_text("evaluate.py")))["judge"])
c("'correct': scores[answer_index] > max(others)" in ev, "evaluate.judge: correct is a bool (no float reaches Score)")
sys.exit(c.result())
