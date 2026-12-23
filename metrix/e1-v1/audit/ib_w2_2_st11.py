# ib_w2_2: the ST11 preflight estimate (protocol v1 section 12; DOSE_SPACE training_contract.gpu_hours_limit and
# st11_bound), implemented by the data-auditor: the terms and constants are parsed from the formula line of the frozen
# protocol (freeze commit), computed exactly with fractions.Fraction from the decimal strings of the formula and of the
# measured timings of the Executor's reports/impl/b/cases2/st11_case.json, and compared with that file's terms,
# estimate_hours, bound_hours and exceeds. Floats |diff| <= 1e-12 for the hours; the per-term seconds are compared with
# the exact value (|diff| <= 1e-9 s, shown with the actual difference).
import os
import re
import sys
from fractions import Fraction

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ib_w2_lib as L  # noqa: E402

c = L.Checker()
proto = L.frozen_protocol_text()
lines = [ln for ln in proto.splitlines() if ln.strip().startswith("E = [")]
L.out("== formula line(s) of the frozen protocol starting with 'E = ['")
for ln in lines:
    L.out("  " + ln.strip())
c(len(lines) == 1, "exactly one formula line")
m = re.fullmatch(r"E = \[ (.+) \] / (\d+)", lines[0].strip())
c(m is not None, "formula has the form 'E = [ ... ] / <n>'")
body, divisor = m.group(1), int(m.group(2))
c(divisor == 3600, "divisor 3600 (seconds -> hours)")
terms = []
for part in body.split(" + "):
    part = part.strip()
    t1 = re.fullmatch(r"([A-Za-z_]+)", part)
    t2 = re.fullmatch(r"(\d+(?:\.\d+)?)·([A-Za-z_]+)", part)
    t3 = re.fullmatch(r"(\d+(?:\.\d+)?) × (\d+(?:\.\d+)?)·([A-Za-z_]+)", part)
    if t1:
        terms.append((Fraction(1), t1.group(1), part))
    elif t2:
        terms.append((Fraction(t2.group(1)), t2.group(2), part))
    elif t3:
        terms.append((Fraction(t3.group(1)) * Fraction(t3.group(2)), t3.group(3), part))
    else:
        c(False, "unparsed term %r" % part)
L.out("parsed terms (coefficient exact, quantity):")
for k, q, txt in terms:
    L.out("  %-22s -> %s x %s" % (txt, k, q))
c(len(terms) == 11, "11 terms")

# protocol 12 text: what each constant counts (cross-check of the constants with the stated counts)
c("26 次 base 加载" in proto and "107 次 DEV 评测" in proto and "45 次完整保存" in proto and "61 次重载" in proto
  and "46 次完整 TEST 评测" in proto and "9 次只有事实 QA 的 TEST 评测" in proto and "曲线每种方法 3 × 960 步" in proto
  and "3150 步 = S、Y 6 × 330 + Z0 3 × 60 + P+ 3 × 330" in proto, "protocol 12 explains 26, 3 x 960, 3150, 107, 45, 61, 46, 9")
c(6 * 330 + 3 * 60 + 3 * 330 == 3150 and 3 * 960 == 2880, "3150 = 6 x 330 + 3 x 60 + 3 x 330; 2880 = 3 x 960")
ds = L.frozen_json("DOSE_SPACE.json")
c(ds["counts"]["dev_evaluations"] == 107, "DOSE_SPACE counts.dev_evaluations = 107 (= the t_ev coefficient)")

# bound 0.875 x H
H = ds["training_contract"]["gpu_hours_limit"]
mb = re.search(r"E 不乘安全系数;E > ([0-9.]+) × H → ST11", proto)
mh = re.search(r"\*\*GPU 累计时间上限 H = (\d+) 小时\*\*", proto)
c(mb is not None and mh is not None, "protocol 12: 'E > <f> × H → ST11' and 'H = <n> 小时' found")
frac = Fraction(mb.group(1))
c(int(mh.group(1)) == H, "H = %s hours (protocol 12 = DOSE_SPACE gpu_hours_limit)" % H)
c(ds["training_contract"]["st11_bound"].startswith("%s * gpu_hours_limit = %s hours" % (mb.group(1), "%g" % float(frac * H))),
  "DOSE_SPACE st11_bound: '%s'" % ds["training_contract"]["st11_bound"][:48])
bound = frac * H
L.out("bound = %s x %s = %s hours" % (frac, H, bound))

case = L.case2("st11_case.json")
meas = case["measured"]
L.out("measured (Executor case):", meas)
c(set(meas) == {q for _, q, _ in terms}, "measured covers exactly the formula's quantities %s" % sorted({q for _, q, _ in terms}))
seconds = [(k, q, k * Fraction(repr(float(meas[q])))) for k, q, _ in terms]
E = sum(x for _, _, x in seconds) / divisor
L.out("auditor: E = %s / %d = %s h = %.15f h; bound %.15f h; E > bound: %s" % (
    sum(x for _, _, x in seconds), divisor, E, float(E), float(bound), E > bound))
L.out("Executor: E = %.15f h; bound %.15f h; exceeds %s" % (case["estimate_hours"], case["bound_hours"], case["exceeds"]))
c(len(case["terms"]) == len(seconds), "Executor lists %d terms" % len(case["terms"]))
for (k, q, s), (ek, eq_, es) in zip(seconds, case["terms"]):
    d_k, d_s = abs(float(k) - ek), abs(float(s) - es)
    c(q == eq_ and d_k <= 1e-12 and d_s <= 1e-9,
      "term %-9s coef %-6s (Executor %r, |d| %.1e)  seconds %-9s (Executor %r, |d| %.1e)" % (q, k, ek, d_k, float(s), es, d_s))
c(abs(float(E) - case["estimate_hours"]) <= L.TOL, "E: |auditor - Executor| = %.3e <= 1e-12" % abs(float(E) - case["estimate_hours"]))
c(abs(float(bound) - case["bound_hours"]) <= L.TOL and float(bound) == 7.875, "bound 7.875 h equal")
c((E > bound) == case["exceeds"], "exceeds equal (%s)" % case["exceeds"])
# protocol 12 says the pieces sum to the plan figure when the authoring timings are used (report only)
L.out("note: with these case timings E = %.6f h < 7.875 h; ST11 would not stop" % float(E))
sys.exit(c.result())
