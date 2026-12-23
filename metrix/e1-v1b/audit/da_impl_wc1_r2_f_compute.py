"""Part F (Task item F; v1b protocol sections 10 step 2, 12, 13 ST11): the ST11 formula and its constants.

F1  static: the formula line of the frozen protocol (cad9de8), parsed by the auditor; its constants against the
    instruction's list (31, 4860, 1200, 720, 836, 38, 33, 34, 19 x 1.26, 9 x 0.53) and against the protocol's own
    breakdown bullets; TARGET_SPACE gpu (H, st11_bound, st11_estimate) and counts; contract.py (_compute: the parse and
    the hard-coded want-list) and compute.py (st11_estimate) read as text from the audited tree.
F2  E with the planning constants (v1 rerun preflight measured_seconds; G = G_v1 + 3 t_chk; t_chk = 25 s) = 9.102 h,
    against reports/authoring/compute_estimate_v1b.txt, the protocol table and TARGET_SPACE estimate_hours; the exact
    t_chk at the bound.
F3  the smoke preflight record (results/preflight_record.json of the smoke bundle): t_X = mean of per_step_seconds[1:],
    t_chk = max of the three checks, t_save = the checkpoint's seconds, the terms, E, the bound, 'exceeds'.

data-auditor; independent (no Executor code imported, called or copied); standard library only.
"""
import json
import os
import re
import sys
from fractions import Fraction as Fr

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from da_impl_wc1_r2_lib import (TREE, FREEZE, V1B, header, git_text, Tally, clone_dirs, repo_json)  # noqa: E402

header("da_impl_wc1_r2_f_compute.py")
T = Tally()
proto = git_text(FREEZE, V1B + "/METRIX_E1V1B_PROTOCOL.md")
ts = json.loads(git_text(FREEZE, V1B + "/TARGET_SPACE.json"))
ts_tree = json.loads(git_text(TREE, V1B + "/TARGET_SPACE.json"))
T.eq("TARGET_SPACE.json in the audited tree == freeze blob", ts_tree, ts)

# ------------------------------------------------------------------------------------------------ F1
print("== F1. the frozen formula and its constants")
lines = [ln for ln in proto.split("\n") if ln.startswith("  E = [ ")]
T.eq("protocol: exactly one formula line '  E = [ '", len(lines), 1)
line = lines[0].strip()
print("  protocol line: %s" % line)
body = re.fullmatch(r"E = \[ (.+) \] / 3600", line).group(1)
terms = []
for part in body.split(" + "):
    m = re.fullmatch(r"(?:(\d+) × )?(?:([0-9.]+)·)?(t_[A-Za-z]+|G)", part)
    terms.append((Fr(m.group(1) or 1) * Fr(m.group(2) or 1), m.group(3)))
print("  auditor's parse: %s" % [(str(k), q) for k, q in terms])
INSTR = [(Fr(1), "G"), (Fr(31), "t_load"), (Fr(4860), "t_F"), (Fr(1200), "t_L"), (Fr(720), "t_A"), (Fr(836), "t_chk"),
         (Fr(38), "t_ev"), (Fr(33), "t_save"), (Fr(34), "t_reload"), (19 * Fr("1.26"), "t_ev"), (9 * Fr("0.53"), "t_ev")]
T.eq("formula terms == instruction list (31, 4860, 1200, 720, 836, 38, 33, 34, 19x1.26, 9x0.53)", terms, INSTR, width=96)
hline = [ln for ln in proto.split("\n") if ln.startswith("- **GPU 累计时间上限 H")][0]
T.true("protocol 12: 'ST7 = 12 小时;ST11 的界限 = 0.875 × 12 = 10.5 小时'", "ST7 = 12 小时;ST11 的界限 = 0.875 × 12 = 10.5 小时" in hline, width=96)
T.true("protocol 12: 'E 不乘安全系数;E > 0.875 × H → ST11'", "  E 不乘安全系数;E > 0.875 × H → ST11。" in proto, width=96)
st11_row = [ln for ln in proto.split("\n") if ln.startswith("- ST11(第 6 项)")][0]
T.true("protocol 13 ST11: '界限为 0.875 × H = 0.875 × 12 = 10.5 小时'", "界限为 0.875 × H = 0.875 × 12 = 10.5 小时" in st11_row, width=96)
bound = Fr("0.875") * 12
T.eq("bound 0.875 x 12 (exact)", bound, Fr(21, 2))
# the protocol's breakdown bullets: the auditor sums the parts written in the protocol
BREAK = [
    ("31 次 base 加载:N 1、Z0 3、P+ 3、F@d0 3、S/Y 6、L 选择 2、主实验 9、A 的 base 副本 3、TEST 的 N 1", 31, 1 + 3 + 3 + 3 + 6 + 2 + 9 + 3 + 1),
    ("4860 步按 t_F:Z0 3 × 60 + P+ 3 × 330 + F@d0 3 × 330 + S、Y 6 × 330 + 主实验 F 3 × 240", 4860, 3 * 60 + 3 * 330 + 3 * 330 + 6 * 330 + 3 * 240),
    ("1200 步按 t_L:L 选择 2 × 240 + 主实验 L 3 × 240", 1200, 2 * 240 + 3 * 240),
    ("720 步按 t_A:主实验 A 3 × 240", 720, 3 * 240),
    ("836 次学习量检查:(主实验 9 + L 选择 2)× 76;每次训练的检查次数上限 76 = 1 + (240 − 15) / 3", 836, (9 + 2) * (1 + (240 - 15) // 3)),
    ("38 次完整 DEV 评测:N 1、Z0 3、P+ 3、G-D4 1、F@d0 3、S/Y 6、G0.8 3、s_t 18(9 × 2)", 38, 1 + 3 + 3 + 1 + 3 + 6 + 3 + 9 * 2),
    ("33 次保存:F@d0、S、Y、P+、Z0 各 3(15)与 s_t 18", 33, 5 * 3 + 18),
    ("34 次重载:G-D1 3、G-D4 1、G0.8 3、TEST 的 F@d0、S、Y 9 与 s_t 18", 34, 3 + 1 + 3 + 9 + 18),
    ("19 次完整 TEST 评测(N 与 TEST 清单中最多 18 个 s_t checkpoint,各按 1.26 × t_ev)与 9 次只有事实 QA 的 TEST 评测(F@d0、S、Y,各按 0.53 × t_ev", 19, 1 + 18),
]
for text, n, s in BREAK:
    T.true("protocol bullet present: %s..." % text[:44], text in proto, width=96)
    T.eq("  %d == the sum of its parts (%d)" % (n, s), n, s, width=96)
T.eq("fine checks per run: len([15] + range(18, 241, 3)) == 76", len([15] + list(range(18, 241, 3))), 76, width=96)
# TARGET_SPACE
g = ts["gpu"]
T.eq("TARGET_SPACE gpu.gpu_hours_limit / st7", (g["gpu_hours_limit"], g["st7"]), (12, "H = 12 hours"), width=96)
T.eq("TARGET_SPACE gpu.st11_bound", g["st11_bound"], "0.875 * H = 0.875 * 12 = 10.5 hours", width=96)
ts_terms = re.fullmatch(r"E = \[(.+)\] / 3600 hours, with the preflight measurements \(protocol section 12\)",
                        g["st11_estimate"]).group(1)
mine_ts = []
for part in ts_terms.split(" + "):
    m = re.fullmatch(r"(?:(\d+) (?:\* ([0-9.]+) )?)?(t_[A-Za-z]+|G)", part.strip())
    mine_ts.append((Fr(m.group(1) or 1) * Fr(m.group(2) or 1), m.group(3)))
T.eq("TARGET_SPACE gpu.st11_estimate terms == protocol formula", mine_ts, terms, width=96)
c = ts["counts"]
T.eq("TARGET_SPACE counts: checks/run 76, checks 836, DEV evals 38, TEST list 18",
     (c["checks_per_run_upper_bound"], c["learning_quantity_checks_upper_bound"], c["full_dev_evaluations_upper_bound"],
      c["test_list_checkpoints_upper_bound"]), (76, 836, 38, 18), width=96)
# contract.py and compute.py, read as text (not imported)
csrc = git_text(TREE, V1B + "/src/metrix_e1v1b/contract.py")
k = csrc.index("def _compute(")
cfun = csrc[k:csrc.index("\ndef ", k + 1)]
wl = re.search(r"want = \[(.+?)\]\n", cfun, re.S).group(1)
pairs = re.findall(r"\((float\(\d+ \* Fraction\(\"[0-9.]+\"\)\)|[0-9.]+), \"(t_[A-Za-z]+|G)\"\)", wl)
want = []
for a, q in pairs:
    m = re.fullmatch(r"float\((\d+) \* Fraction\(\"([0-9.]+)\"\)\)", a)
    want.append((Fr(m.group(1)) * Fr(m.group(2)) if m else Fr(a), q))
print("  contract.py line %d: want-list %s" % (csrc[:k].count("\n") + 1 + cfun[:cfun.index("want = [")].count("\n"),
                                            [(str(a), q) for a, q in want]))
T.eq("contract._compute hard-coded want-list == protocol formula (as exact values)", want, terms, width=96)
T.true("contract._compute reads the formula from the protocol line '  E = [ '", 'protocol_line(v1b_text, "  E = [ ")' in cfun, width=96)
T.true("contract._compute: coefficient = Fraction(n) * Fraction(r), kept as float(coef)",
       "coef = Fraction(m.group(1) or 1) * Fraction(m.group(2) or 1)" in cfun and "terms.append((float(coef), m.group(3)))" in cfun, width=96)
T.true("contract._compute: terms == want else ImplementationFail (_eq)", '_eq(terms, want, "ST11 formula' in cfun, width=96)
T.true("contract._compute: TARGET_SPACE st11_estimate matched by regex", '"gpu.st11_estimate")' in cfun, width=96)
T.true("contract._compute: 38 t_ev and 836 t_chk vs TARGET_SPACE counts",
       '(float(dev_ev), "t_ev") in terms and (float(checks), "t_chk") in terms' in cfun, width=96)
T.true("contract._compute: bound = fraction x H checked; H from TARGET_SPACE gpu_hours_limit",
       '_eq(float(frac) * h, float(bound), "ST11 bound = fraction x H")' in cfun and 'h = float(gpu["gpu_hours_limit"])' in cfun, width=96)
psrc = git_text(TREE, V1B + "/src/metrix_e1v1b/compute.py")
k = psrc.index("def st11_estimate(")
pfun = psrc[k:psrc.index("\ndef ", k + 1)]
T.true("compute.st11_estimate: terms = coefficient x measured, E = sum / 3600",
       "terms = [[k, q, k * float(measured[q])] for k, q in contract.compute.st11_terms]" in pfun
       and "e = sum(x for _, _, x in terms) / 3600.0" in pfun, width=96)
T.true("compute.st11_estimate: bound = st11_fraction x gpu_hours_limit; exceeds = E > bound",
       "bound = contract.compute.st11_fraction * contract.compute.gpu_hours_limit" in pfun and '"exceeds": e > bound' in pfun, width=96)
T.true("compute.st11_estimate: a missing measured quantity raises", "raise ValueError(\"ST11 estimate needs %s\" % missing)" in pfun, width=96)
k = psrc.index("def step_seconds(")
sfun = psrc[k:psrc.index("\ndef ", k + 1)]
T.true("compute.step_seconds: per-step from cumulative seconds; t_X = mean of steps 2..n",
       "per_step = [t[0]] + [b - a for a, b in zip(t, t[1:])]" in sfun and "sum(per_step[1:]) / len(per_step[1:])" in sfun, width=96)
print()

# ------------------------------------------------------------------------------------------------ F2
print("== F2. E with the planning constants (v1 rerun preflight; G = G_v1 + 3 t_chk; t_chk = 25 s)")
v1p = json.loads(git_text(TREE, "metrix/e1-v1/results/preflight_record.json"))["preflight"]["measured_seconds"]
est = git_text(TREE, V1B + "/reports/authoring/compute_estimate_v1b.txt")
print("  metrix/e1-v1/results/preflight_record.json preflight.measured_seconds: %s" % v1p)
T.true("protocol 12: 'G 取 v1 的 G 加预检中 3 次检查'", "G 取 v1 的 G 加预检中 3 次检查" in proto, width=96)


def e_seconds(tc, exact=False):
    q = (lambda v: Fr(repr(v))) if exact else (lambda v: v)
    m = {kk: q(vv) for kk, vv in v1p.items()}
    m["t_chk"] = Fr(tc) if exact else float(tc)
    m["G"] = m["G"] + 3 * m["t_chk"]
    return sum((kk if exact else float(kk)) * m[qq] for kk, qq in terms), m


# the "20.13 s" row of compute_estimate_v1b.txt is the token-share estimate itself (share x t_ev, unrounded; the label
# shows it to 0.01 s): recomputed from the token counts of the v1 authoring record
v1txt = git_text(TREE, "metrix/e1-v1/reports/authoring/compute_estimate.txt")
mw = re.search(r"V1 DEV workload tokens: QA (\d+), closed-book (\d+), D1 (\d+), D2 (\d+) \(x ([\d.]+) padding\)", v1txt)
qa, cb, d1, d2 = (int(mw.group(i)) for i in range(1, 5))
pad = Fr(mw.group(5))
share = Fr(qa * 480, 640) / (qa + cb + d1 + d2 * pad)
t_chk_token = float(share) * v1p["t_ev"]
print("  token-share t_chk: v1 tokens QA %d, closed-book %d, D1 %d, D2 %d x %s; learned QA %s; share %.6f; t_chk = share x t_ev = %.6f s"
      % (qa, cb, d1, d2, pad, Fr(qa * 480, 640), float(share), t_chk_token))
T.eq("token-share t_chk to 0.01 s == 20.13 (compute_estimate_v1b.txt, protocol 12)", "%.2f" % t_chk_token, "20.13", width=96)
T.true("compute_estimate_v1b.txt: 't_chk = share x t_ev = 20.13 s'", "t_chk = share x t_ev = 20.13 s" in est, width=96)
for tc, lab in ((15, "15.00"), (t_chk_token, "20.13"), (25, "25.00"), (30, "30.00")):
    e, _ = e_seconds(float(tc))
    ex, _ = e_seconds(Fr(repr(float(tc))), exact=True)
    want_line = re.search(r"t_chk = %s s \([^)]*\): E = ([0-9.]+) s = ([0-9.]+) h" % re.escape(lab), est)
    print("  t_chk %-6s (%.6f s): auditor E = %.6f s = %.6f h (exact from the decimals %.9f h); compute_estimate_v1b.txt: %s s = %s h" % (
        lab, float(tc), e, e / 3600, float(ex / 3600), want_line.group(1), want_line.group(2)))
    T.eq("  t_chk %s: E (s, 0.1) and E (h, 0.001) vs compute_estimate_v1b.txt" % lab,
         ("%.1f" % e, "%.3f" % (e / 3600)), (want_line.group(1), want_line.group(2)), width=96)
    T.eq("  t_chk %s: TARGET_SPACE gpu.estimate_hours" % lab, round(e / 3600, 3),
         g["estimate_hours"]["t_chk_%s" % {"15.00": "15.0", "20.13": "20.13", "25.00": "25.0", "30.00": "30.0"}[lab]], width=96)
e25, m25 = e_seconds(25.0)
T.eq("E(25 s) in hours, 3 decimals == 9.102 (instruction, protocol 12 'H 的确定')", "%.3f" % (e25 / 3600), "9.102", width=96)
T.true("E(25 s) = %.6f h <= 10.5 h" % (e25 / 3600), e25 / 3600 <= 10.5, width=96)
print("  terms at t_chk = 25 s (auditor):")
rows = []
for kk, qq in terms:
    rows.append((kk, qq, m25[qq], float(kk) * m25[qq]))
    print("    %8.2f x %-8s %10.3f s = %9.1f s" % (float(kk), qq, m25[qq], float(kk) * m25[qq]))
est_terms = re.findall(r"^\s+([0-9.]+) x (G|t_[a-zA-Z]+|1\.26 t_ev|0\.53 t_ev)\s+([0-9.]+) s =\s+([0-9.]+) s", est, re.M)
# straightforward comparison of the printed term table
mine_tab = []
for kk, qq in terms:
    if kk in (19 * Fr("1.26"), 9 * Fr("0.53")) and qq == "t_ev":
        n, r = (19, Fr("1.26")) if kk == 19 * Fr("1.26") else (9, Fr("0.53"))
        mine_tab.append(("%.2f" % n, "%s t_ev" % ("1.26" if n == 19 else "0.53"), "%.3f" % (float(r) * m25["t_ev"]), "%.1f" % (n * float(r) * m25["t_ev"])))
    else:
        mine_tab.append(("%.2f" % float(kk), qq, "%.3f" % m25[qq], "%.1f" % (float(kk) * m25[qq])))
T.eq("  compute_estimate_v1b.txt 'terms at t_chk = 25.0 s' table == auditor (printed precision)", mine_tab,
     [tuple(x) for x in est_terms], width=96)
# exact t_chk at the bound (H = 12) and for H = 10.5
ex0, _ = e_seconds(0, exact=True)
n_chk = sum(kk for kk, qq in terms if qq == "t_chk") + 3
tc_b = (bound * 3600 - ex0) / n_chk
print("  exact t_chk at E = 10.5 h: %s = %.9f s (coefficient of t_chk %s = 836 + 3 in G)" % (tc_b, float(tc_b), n_chk))
T.eq("  exact t_chk at the bound vs compute_estimate_v1b.txt / TARGET_SPACE st11_t_chk_at_bound",
     str(tc_b), re.search(r"t_chk at which E equals the bound \(exact; other constants as in v1\): (\d+/\d+) s", est).group(1), width=96)
T.true("  TARGET_SPACE st11_t_chk_at_bound contains %s" % tc_b, str(tc_b) in g["st11_t_chk_at_bound"], width=96)
down = Fr(int(tc_b * 100), 100)
e_dn, _ = e_seconds(down, exact=True)
e_up, _ = e_seconds(down + Fr(1, 100), exact=True)
T.eq("  rounded down to 0.01 s", str(float(down)), "30.99", width=96)
T.eq("  E(30.99 s) <= 10.5 h and E(31.00 s) > 10.5 h", (e_dn / 3600 <= bound, e_up / 3600 > bound), (True, True), width=96)
T.eq("  E(30.99 s), E(31.00 s) to 6 decimals (truncated) vs compute_estimate_v1b.txt",
     ("%.6f" % (int(e_dn / 3600 * 10 ** 6) / 10 ** 6), "%.6f" % (int(e_up / 3600 * 10 ** 6) / 10 ** 6)),
     re.search(r"E\(30\.99 s\) = ([0-9.]+)\.\.\. h <= 10\.5 h: True; E\(31\.00 s\) = ([0-9.]+)\.\.\. h", est).groups(), width=96)
tc_105 = (Fr("0.875") * Fr(21, 2) * 3600 - ex0) / n_chk
T.eq("  H = 10.5 h (revision 1 suggestion): t_chk at the bound 9.1875 h, 6 decimals truncated",
     "%.6f" % (int(tc_105 * 10 ** 6) / 10 ** 6), re.search(r"for H = 10\.5 h \(revision 1 suggestion\): ([0-9.]+)\.\.\. s", est).group(1), width=96)
for tc, h in ((15, "6.77"), (Fr("20.13"), "7.97"), (25, "9.10"), (30, "10.27")):
    e, _ = e_seconds(float(tc))
    T.eq("  protocol 12 table: t_chk %s -> E %s h" % (float(tc), h), "%.2f" % (e / 3600), h, width=96)
print()

# ------------------------------------------------------------------------------------------------ F3
print("== F3. the smoke preflight record recomputed")
d = clone_dirs()
pr = repo_json(d["smoke"], V1B + "/results/preflight_record.json")
p = pr["preflight"]
ms = p["measured_seconds"]
T.eq("record label / mode", (pr["label"], pr["mode"], p["mode"]), ("SMOKE — NOT A RESULT", "smoke", "smoke"), width=96)
for meth in ("F", "L", "A"):
    ps = p["runs"][meth]["per_step_seconds"]
    mean = sum(ps[1:]) / len(ps[1:])
    T.eq("t_%s = mean(per_step_seconds[1:]) over %d steps (steps 2..20)" % (meth, len(ps) - 1), mean, ms["t_%s" % meth], width=96)
    T.eq("runs.%s.mean_seconds_steps_2_on == measured t_%s" % (meth, meth), p["runs"][meth]["mean_seconds_steps_2_on"], ms["t_%s" % meth], width=96)
    T.eq("runs.%s: 20 steps, check after step 20, event seconds == t_chk.%s" % (meth, meth),
         (p["runs"][meth]["steps"], len(ps), p["runs"][meth]["check"]["after_step"], p["runs"][meth]["check"]["event_seconds"]),
         (20, 20, 20, p["t_chk"][meth]), width=96)
    T.eq("runs.%s.learning_rate (F 3e-5, L 1e-4 = preflight L rate, A 1e-4)" % meth, p["runs"][meth]["learning_rate"],
         {"F": 3e-05, "L": 0.0001, "A": 0.0001}[meth], width=96)
T.eq("t_chk = max of the three check seconds", max(p["t_chk"][x] for x in ("F", "L", "A")), ms["t_chk"], width=96)
T.eq("t_chk.max == measured t_chk", p["t_chk"]["max"], ms["t_chk"], width=96)
T.eq("t_save == preflight checkpoint seconds", p["checkpoint"]["seconds"], ms["t_save"], width=96)
T.eq("measured quantities = the nine of the formula", sorted(ms), sorted({qq for _, qq in terms}), width=96)
T.eq("G = 0.0 in smoke (no GPU clock: r.clock is None in smoke)", ms["G"], 0.0, width=96)
T.eq("estimate.measured == measured_seconds", p["estimate"]["measured"], ms, width=96)
mine_terms = [[float(kk), qq, float(kk) * float(ms[qq])] for kk, qq in terms]
T.eq("estimate.terms == auditor's [coefficient, quantity, coefficient x measured] (floats, formula order)",
     mine_terms, p["estimate"]["terms"], width=96)
e_f = sum(x for _, _, x in mine_terms) / 3600.0
e_x = sum(kk * Fr(repr(ms[qq])) for kk, qq in terms) / 3600
print("  auditor: E = %r h (float, formula order); exact from the recorded decimals %.15f h" % (e_f, float(e_x)))
T.eq("estimate_hours == auditor's E (float)", (p["estimate_hours"], p["estimate"]["estimate_hours"]), (e_f, e_f), width=96)
T.true("|estimate_hours - exact| < 1e-12 h", abs(Fr(repr(p["estimate_hours"])) - e_x) < Fr(1, 10 ** 12), width=96)
T.eq("bound_hours / st11_bound_hours == 10.5; exceeds == (E > 10.5) == False; st11 'within bound'",
     (p["estimate"]["bound_hours"], p["st11_bound_hours"], p["estimate"]["exceeds"], p["st11"]),
     (10.5, 10.5, e_f > 10.5, "within bound"), width=96)
log = git_text(TREE, V1B + "/reports/impl/wc1_smoke.txt")
ll = [x for x in log.split("\n") if "preflight (smoke):" in x]
print("  wc1_smoke.txt: %s" % ll)
T.eq("wc1_smoke.txt preflight line E = %.3f h" % e_f, len(ll) == 1 and ("E = %.3f h (ST11 bound 10.5 h)" % e_f) in ll[0], True, width=96)
T.eq("preflight checkpoint: F seed 101 step 20", (p["checkpoint"]["method"], p["checkpoint"]["seed"], p["checkpoint"]["step"]),
     ("F", 101, 20), width=96)
T.summary("PART F")
