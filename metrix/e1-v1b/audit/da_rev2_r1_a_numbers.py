#!/usr/bin/env python3
"""data-auditor, E1-V1B revision 2, round 1, part A (revision-2 item 2: the numbers for H = 12 h).

Recompute, from metrix/e1-v1/results/preflight_record.json: preflight.measured_seconds and the constants of the
ST11 formula in protocol section 12 (audited tree 93958045), with exact rational arithmetic:
  E(t_chk = 25 s), E(30 s); for H = 10.5 h and H = 12 h the exact t_chk at which E equals the ST11 bound
  0.875 x H, the value rounded down to 0.01 s, and E(that value) <= bound, E(that value + 0.01) > bound.
Compare item by item with protocol sections 12, 13, 15, the file header, TARGET_SPACE.json (gpu, pending,
owner_decisions) and the Executor output reports/authoring/compute_estimate_v1b.txt (OWNER H part).
Scan the protocol and TARGET_SPACE.json for upward-rounded t_chk bounds of the kind '<= 25.37 s'.

Written by the data-auditor; no Executor code is imported, called or copied. Standard library only.
"""
import datetime
import json
import math
import platform
import re
import socket
import subprocess
from decimal import Decimal, getcontext
from fractions import Fraction as Fr

ROOT = "/home/user/OpenMythos"
TREE = "939580450907214d3410f4102ea0b4aedae53ab2"
BASE = "c7ef183d459115f63b9abfd068cd7cb4e3d5ef33"
PROBLEMS, NOTES = [], []
getcontext().prec = 60


def git(*args):
    return subprocess.run(["git", "-C", ROOT] + list(args), check=True, capture_output=True).stdout


def blob(path, rev=TREE):
    return git("cat-file", "-p", "%s:%s" % (rev, path)).decode("utf-8")


def check(label, claimed, mine):
    ok = claimed == mine
    print("  CHECK %-92s claimed=%-26s auditor=%-26s %s" % (label, claimed, mine, "OK" if ok else "MISMATCH"))
    if not ok:
        PROBLEMS.append((label, claimed, mine))
    return ok


def dec(x, digits=15):
    """exact Fraction -> decimal string truncated (toward zero) to `digits` decimals."""
    s = 1 if x >= 0 else -1
    x = abs(x)
    q = (x.numerator * 10 ** digits) // x.denominator
    ip, fp = divmod(q, 10 ** digits)
    return ("-" if s < 0 else "") + "%d.%0*d" % (ip, digits, fp)


def is_truncation(stated, x):
    """True when the decimal string `stated` (digits only, '…'/'...' removed) is a prefix of the exact expansion
    of x, i.e. the stated digits are a truncation (no upward rounding)."""
    d = len(stated.split(".")[1]) if "." in stated else 0
    return dec(x, d) == stated


def floor_to(x, step):
    return Fr(math.floor(x / step)) * step


print("# data-auditor da_rev2_r1_a_numbers.py; host %s; %s; Python %s" % (
    socket.gethostname(), datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    platform.python_version()))
print("# environment: Claude Code cloud container (CPU only, no GPU); audited tree %s; base %s" % (TREE, BASE))
print()
proto = blob("metrix/e1-v1b/METRIX_E1V1B_PROTOCOL.md")
ts_text = blob("metrix/e1-v1b/TARGET_SPACE.json")
ts = json.loads(ts_text)
ex = blob("metrix/e1-v1b/reports/authoring/compute_estimate_v1b.txt")
lines = proto.split("\n")

# =============================================================================================
print("=== A1. inputs ===")
pf_tree = blob("metrix/e1-v1/results/preflight_record.json")
pf_base = blob("metrix/e1-v1/results/preflight_record.json", BASE)
pf_wt = open(ROOT + "/metrix/e1-v1/results/preflight_record.json", encoding="utf-8").read()
print("  preflight_record.json identical in tree / c7ef183 / working tree: %s / %s" % (pf_tree == pf_base, pf_tree == pf_wt))
ms_lit = json.loads(pf_tree, parse_float=str)["preflight"]["measured_seconds"]       # JSON number literals as text
ms_flt = json.loads(pf_tree)["preflight"]["measured_seconds"]
M = {k: Fr(v) for k, v in ms_lit.items()}                                            # exact decimal values
MB = {k: Fr(v) for k, v in ms_flt.items()}                                           # exact binary64 values
for k in ("G", "t_F", "t_L", "t_A", "t_ev", "t_load", "t_save", "t_reload"):
    print("  %-9s JSON literal %-22s (repr of the binary64 value equal to the literal: %s)" % (k, ms_lit[k], repr(ms_flt[k]) == ms_lit[k]))
# formula constants from the protocol text (section 12)
fl = [l for l in lines if l.strip().startswith("E = [ G +")]
print("  section 12 formula lines found: %d" % len(fl))
print("    %s" % fl[0].strip())
m = re.search(r"E = \[ G \+ (\d+)·t_load \+ (\d+)·t_F \+ (\d+)·t_L \+ (\d+)·t_A \+ (\d+)·t_chk \+ (\d+)·t_ev \+ (\d+)·t_save"
              r" \+ (\d+)·t_reload \+ (\d+) × ([\d.]+)·t_ev \+ (\d+) × ([\d.]+)·t_ev \] / 3600", fl[0])
K = dict(zip(["t_load", "t_F", "t_L", "t_A", "t_chk", "t_ev", "t_save", "t_reload"], [int(x) for x in m.groups()[:8]]))
n_full, r_full, n_fact, r_fact = int(m.group(9)), Fr(m.group(10)), int(m.group(11)), Fr(m.group(12))
print("  constants: %s; %d x %s t_ev; %d x %s t_ev" % (K, n_full, r_full, n_fact, r_fact))
mt = re.search(r"G \+ (\d+) t_load \+ (\d+) t_F \+ (\d+) t_L \+ (\d+) t_A \+ (\d+) t_chk \+ (\d+) t_ev \+ (\d+) t_save \+ (\d+) t_reload"
               r" \+ (\d+) \* ([\d.]+) t_ev \+ (\d+) \* ([\d.]+) t_ev\] / 3600", ts["gpu"]["st11_estimate"])
check("TARGET_SPACE gpu.st11_estimate constants = section 12 constants",
      [int(x) for x in mt.groups()[:9]] + [mt.group(10), int(mt.group(11)), mt.group(12)],
      list(K.values()) + [n_full, m.group(10), n_fact, m.group(12)])
g3 = "G 取 v1 的 G 加预检中 3 次检查" in proto
print("  section 12 'estimate values': '(v1 的耗时常数;G 取 v1 的 G 加预检中 3 次检查;...)' present: %s" % g3)
print("  -> planning G = v1 G + 3 t_chk (preflight: one check per method after step 20, protocol section 10 step 2); t_chk coefficient %d + 3 = %d"
      % (K["t_chk"], K["t_chk"] + 3))
if not g3:
    PROBLEMS.append("section 12 'G = v1 G + 3 checks' sentence not found")
KCHK = K["t_chk"] + 3


def const_part(ms):
    return (ms["G"] + K["t_load"] * ms["t_load"] + K["t_F"] * ms["t_F"] + K["t_L"] * ms["t_L"] + K["t_A"] * ms["t_A"]
            + K["t_ev"] * ms["t_ev"] + K["t_save"] * ms["t_save"] + K["t_reload"] * ms["t_reload"]
            + n_full * r_full * ms["t_ev"] + n_fact * r_fact * ms["t_ev"])


C, CB = const_part(M), const_part(MB)


def E(t, c=None):
    """E in hours (exact)."""
    return ((C if c is None else c) + KCHK * Fr(t)) / 3600


print("  constant part (seconds, exact from the JSON literals): %s = %s" % (C, dec(C, 12)))
print()

# =============================================================================================
print("=== A2. H and the ST11 bound in the audited tree ===")
H = Fr(12)
B12 = Fr("0.875") * H                    # hours
B105 = Fr("0.875") * Fr("10.5")
print("  H = 12 h (Owner); ST7 = %s h; ST11 bound = 0.875 x 12 = %s h = %s s" % (H, dec(B12, 4), B12 * 3600))
print("  revision-1 suggestion H = 10.5 h; its ST11 bound 0.875 x 10.5 = %s h = %s s" % (dec(B105, 4), B105 * 3600))
print()

# =============================================================================================
print("=== A3. exact values ===")
e25, e30 = E(25), E(30)
print("  E(25 s) = %s h  (exact %s)" % (dec(e25, 12), e25))
print("  E(30 s) = %s h  (exact %s)" % (dec(e30, 12), e30))
print("  E(25 s) <= 10.5 h: %s (margin %s h); E(30 s) <= 10.5 h: %s (margin %s h)" % (e25 <= B12, dec(B12 - e25, 10), e30 <= B12, dec(B12 - e30, 10)))
res = {}
for lab, Bh in (("H = 12 h", B12), ("H = 10.5 h", B105)):
    ts_ = (Bh * 3600 - C) / KCHK
    fl_ = floor_to(ts_, Fr(1, 100))
    res[lab] = (ts_, fl_)
    print("  %-10s: t_chk with E = bound exactly = %s s = %s... s" % (lab, ts_, dec(ts_, 15)))
    print("              numerator %d, denominator %d (lowest terms), denominator / %d = %s"
          % (ts_.numerator, ts_.denominator, KCHK, Fr(ts_.denominator, KCHK)))
    print("              rounded down to 0.01 s: %s s; E(%s) = %s h <= bound %s: %s; E(%s) = %s h > bound: %s"
          % (dec(fl_, 2), dec(fl_, 2), dec(E(fl_), 9), dec(Bh, 4), E(fl_) <= Bh, dec(fl_ + Fr(1, 100), 2),
             dec(E(fl_ + Fr(1, 100)), 9), E(fl_ + Fr(1, 100)) > Bh))
    print("              E(exact value) == bound: %s; margin over the planning value 25 s: %s s" % (E(ts_) == Bh, dec(ts_ - 25, 6)))
    if not (E(fl_) <= Bh and E(fl_ + Fr(1, 100)) > Bh and E(ts_) == Bh):
        PROBLEMS.append("A3 rounding property " + lab)
# binary64 reading of the same measurements (sensitivity of the exact value to the reading of the JSON numbers)
tsb = (B12 * 3600 - CB) / KCHK
print("  sensitivity: reading the measurements as exact binary64 values instead of the decimal literals gives")
print("    t_chk(H = 12 h) = %s... s (difference %.3e s); rounded down to 0.01 s: %s" % (
    dec(tsb, 15), float(tsb - res["H = 12 h"][0]), dec(floor_to(tsb, Fr(1, 100)), 2)))
# revision-1 rule for the suggestion (record)
hs = Fr(math.ceil(e25 / Fr("0.875") / Fr(1, 2))) / 2
print("  revision-1 rule (record): E(25)/0.875 = %s h -> rounded up to 0.5 h: %s h" % (dec(e25 / Fr("0.875"), 4), dec(hs, 1)))
print()

# =============================================================================================
print("=== A4. comparison with the protocol (sections header, 10, 12, 13, 15) ===")
t12, f12 = res["H = 12 h"]
t105, f105 = res["H = 10.5 h"]
hdet = [l for l in lines if l.startswith("- **H 的确定**")][0]
hlim = [l for l in lines if l.startswith("- **GPU 累计时间上限 H")][0]
mfr = re.search(r"精确值为 (\d+) / (\d+) 秒 = ([\d.]+)…秒,向下舍入到 0\.01 秒为 \*\*([\d.]+) 秒\*\*\(E\(([\d.]+) 秒\) = ([\d.]+)… 小时 ≤ 10\.5 小时;"
                r"E\(([\d.]+) 秒\) = ([\d.]+)… 小时 > 10\.5 小时", hdet)
check("section 12 'H 的确定': exact t_chk (H = 12 h) as a fraction (value)", Fr(int(mfr.group(1)), int(mfr.group(2))), t12)
check("section 12 'H 的确定': stated numerator and denominator are the lowest-terms pair", (int(mfr.group(1)), int(mfr.group(2))),
      (t12.numerator, t12.denominator))
check("section 12 'H 的确定': decimal '30.998408912…' is a truncation of the exact value", is_truncation(mfr.group(3), t12), True)
check("section 12 'H 的确定': rounded down to 0.01 s", mfr.group(4), dec(f12, 2))
check("section 12 'H 的确定': E(30.99) argument", mfr.group(5), dec(f12, 2))
check("section 12 'H 的确定': E(30.99) digits are a truncation", is_truncation(mfr.group(6), E(f12)), True)
check("section 12 'H 的确定': E(31.00) argument", mfr.group(7), dec(f12 + Fr(1, 100), 2))
check("section 12 'H 的确定': E(31.00) digits are a truncation", is_truncation(mfr.group(8), E(f12 + Fr(1, 100))), True)
m105 = re.search(r"使 E 等于界限的 t_chk 为 ([\d.]+) 秒\(向下舍入到 0\.01 秒为 ([\d.]+) 秒\),只比规划值 25 秒多约 ([\d.]+) 秒", hdet)
check("section 12 'H 的确定': H = 10.5 h t_chk '25.3667' is a truncation of the exact value", is_truncation(m105.group(1), t105), True)
check("section 12 'H 的确定': H = 10.5 h rounded down to 0.01 s", m105.group(2), dec(f105, 2))
check("section 12 'H 的确定': margin 'about 0.37 s' = margin rounded to 2 decimals", m105.group(3), "%.2f" % float(t105 - 25))
NOTES.append("'约 0.37 秒' is the margin (0.366704... s) rounded half-up to 2 decimals, written as 'about' and taken from the "
             "Owner's text (part 1 item 2); it is not a t_chk bound and states no direction; the bound itself is given as 25.3667 / 25.36 (truncated)")
mm = re.search(r"10\.5 小时\(E = ([\d.]+) 小时,E / 0\.875 = ([\d.]+) 小时;ST11 界限 ([\d.]+) 小时\)", hdet)
check("section 12 'H 的确定': revision-1 E(25) (3 decimals, rounded)", mm.group(1), "%.3f" % float(e25))
check("section 12 'H 的确定': revision-1 E/0.875 (2 decimals)", mm.group(2), "%.2f" % float(e25 / Fr("0.875")))
check("section 12 'H 的确定': revision-1 bound 9.1875 h", Fr(mm.group(3)), B105)
check("section 12 'H 的确定': revision-1 rule gives 10.5 h", "给出 10.5 小时" in hdet, hs == Fr("10.5"))
m2 = re.search(r"t_chk = 25 秒的 E 为 ([\d.]+) 小时,t_chk = 30 秒的 E 为 ([\d.]+) 小时,都在界限之内", hdet)
check("section 12 'H 的确定': E(25) = 9.102 (3 decimals)", m2.group(1), "%.3f" % float(e25))
check("section 12 'H 的确定': E(30) = 10.267 (3 decimals)", m2.group(2), "%.3f" % float(e30))
check("section 12 'H 的确定': both within the bound", e25 <= B12 and e30 <= B12, True)
check("section 12 'H 的确定': Owner H = 12 h, bound 10.5 h", "Owner 定 **H = 12 小时**(ST11 界限 10.5 小时" in hdet, True)
mh = re.search(r"H = 12 小时\*\*.*?ST7 = 12 小时;ST11 的界限 = 0\.875 × 12 = 10\.5 小时.*?t_chk 的余量只有约 ([\d.]+) 秒;H = 12 小时时 t_chk = 30 秒的 E\(([\d.]+) 小时\)仍在界限之内", hlim)
check("section 12 'GPU 累计时间上限 H = 12 小时': ST7 12 h, bound 0.875 x 12 = 10.5 h, margin ~0.37 s, E(30) 10.267", (mh is not None) and (mh.group(1), mh.group(2)), ("%.2f" % float(t105 - 25), "%.3f" % float(e30)))
check("section 12 'GPU 累计时间上限 H': 10.5 = 0.875 x 12", Fr("0.875") * 12, Fr("10.5"))
tbl = {r.strip().split("|")[1].strip(): [c.strip().replace("*", "") for c in r.strip().split("|")[2:5]] for r in lines
       if re.match(r"^\| \**(15|20\.13|25|30) 秒", r.strip())}
print("  section 12 estimate table rows found: %s" % sorted(tbl))
for k, t in (("15 秒", 15), ("25 秒(规划值)", 25), ("30 秒", 30)):
    row = tbl[[x for x in tbl if x.replace("*", "").startswith(k.split("(")[0])][0]]
    check("section 12 table %s: E (2 decimals)" % k, row[0], "%.2f 小时" % float(E(t)))
    check("section 12 table %s: min H (rounded up to 0.5 h)" % k, row[2], "%.1f 小时" % (math.ceil(E(t) / Fr("0.875") / Fr(1, 2)) / 2))
st7 = [l for l in lines if l.startswith("- ST7(第 6 项)")][0]
st11 = [l for l in lines if l.startswith("- ST11(第 6 项)")][0]
check("section 13 ST7 replacement", "替换为:「- ST7:上限为 H = 12 小时(第 12 节;Owner 决定,第 15 节第 1 项)。」" in st7, True)
check("section 13 ST11 replacement", "替换为:「- ST11:界限为 0.875 × H = 0.875 × 12 = 10.5 小时,估算按本版第 12 节的公式(含 t_chk;正式运行以预检实测值代入)。」" in st11, True)
cb = [l for l in lines if l.startswith("**算力边界**")][0]
check("section 10 compute boundary: H = 12 h", "累计 GPU 时间 ≤ H = 12 小时" in cb, True)
hdr = [l for l in lines if l.startswith("| 待决字段 |")][0]
check("file header 'pending fields': none; H = 12 h, ST7 12 h, bound 10.5 h, t_chk 25 s",
      hdr.startswith("| 待决字段 | 无。") and "H = 12 小时(ST7 = 12 小时,ST11 界限 = 0.875 × 12 = 10.5 小时)" in hdr and "t_chk 的规划值 25 秒" in hdr, True)
s15 = proto.split("## 15. ")[1].split("\n## 16.")[0]
r1 = [l for l in s15.split("\n") if l.startswith("| 1 |")][0]
r2 = [l for l in s15.split("\n") if l.startswith("| 2 |")][0]
check("section 15 row 1 decided value", r1.split("|")[3].strip().startswith("**H = 12 小时**:ST7 = 12 小时;ST11 界限 = 0.875 × 12 = 10.5 小时"), True)
check("section 15 row 2 decided value", r2.split("|")[3].strip().startswith("**25 秒**;正式运行以预检实测值代入 ST11"), True)
check("section 15 heading and 'pending' words", ("## 15. 原待决字段的已定值" in proto, "Owner 待决" in proto, "PENDING" in proto), (True, False, False))
print()

# =============================================================================================
print("=== A5. comparison with TARGET_SPACE.json (gpu, pending, owner_decisions) ===")
g = ts["gpu"]
check("gpu.gpu_hours_limit", g["gpu_hours_limit"], 12)
check("gpu.gpu_hours_limit_status starts with DECIDED", g["gpu_hours_limit_status"].startswith("DECIDED by the Owner, 2026-12-05"), True)
check("gpu.st7", g["st7"], "H = 12 hours")
check("gpu.st11_bound", g["st11_bound"], "0.875 * H = 0.875 * 12 = 10.5 hours")
mtb = re.search(r"E equals 10\.5 h at t_chk = (\d+)/(\d+) s = ([\d.]+)\.\.\. s \(exact\), ([\d.]+) s rounded down to 0\.01 s; "
                r"E = ([\d.]+) h at t_chk = 25 s and ([\d.]+) h at 30 s", g["st11_t_chk_at_bound"])
check("gpu.st11_t_chk_at_bound exact fraction", Fr(int(mtb.group(1)), int(mtb.group(2))), t12)
check("gpu.st11_t_chk_at_bound decimal is a truncation", is_truncation(mtb.group(3), t12), True)
check("gpu.st11_t_chk_at_bound rounded down", mtb.group(4), dec(f12, 2))
check("gpu.st11_t_chk_at_bound E(25), E(30) (3 decimals)", (mtb.group(5), mtb.group(6)), ("%.3f" % float(e25), "%.3f" % float(e30)))
check("gpu.estimate_hours t_chk_25.0 / t_chk_30.0", (g["estimate_hours"]["t_chk_25.0"], g["estimate_hours"]["t_chk_30.0"]),
      (round(float(e25), 3), round(float(e30), 3)))
mrule = re.search(r"E equals the ST11 bound ([\d.]+) h at t_chk = ([\d.]+) s", g["gpu_hours_limit_rule"])
check("gpu.gpu_hours_limit_rule (record): bound 9.1875 and t_chk 25.3667 truncation", (Fr(mrule.group(1)), is_truncation(mrule.group(2), t105)), (B105, True))
check("gpu.gpu_hours_limit_suggested (record)", g["gpu_hours_limit_suggested"], float(hs))
check("gpu.t_chk_planning_value_seconds", g["t_chk_planning_value_seconds"], 25.0)
check("gpu.t_chk_status starts with DECIDED", g["t_chk_status"].startswith("DECIDED (revision 2 item 2"), True)
check("gpu keys no longer contain *_suggested_seconds / PENDING", ("t_chk_planning_value_suggested_seconds" in g, "PENDING" in json.dumps(g)), (False, False))
check("pending == []", ts["pending"], [])
od = {d["field"]: d for d in ts["owner_decisions"]}
check("owner_decisions fields", sorted(od), ["gpu.gpu_hours_limit (H)", "gpu.t_chk_planning_value_seconds"])
dH, dT = od["gpu.gpu_hours_limit (H)"], od["gpu.t_chk_planning_value_seconds"]
check("owner_decisions H: value, unit, st7, st11_bound", (dH["value"], dH["unit"], dH["st7"], dH["st11_bound"]), (12, "hours", "12 hours", "10.5 hours"))
check("owner_decisions t_chk: value, unit", (dT["value"], dT["unit"]), (25.0, "seconds"))
check("owner_decisions dated 2026-12-05 by the Owner", (dH["decided"].startswith("Owner, 2026-12-05"), dT["decided"].startswith("Owner, 2026-12-05")), (True, True))
mrs = re.search(r"margin is only about ([\d.]+) s; with H = 12 h, E at t_chk = 30 s \(([\d.]+) h\) is still within", g["gpu_hours_limit_reason"])
check("gpu.gpu_hours_limit_reason numbers", (mrs.group(1), mrs.group(2)), ("%.2f" % float(t105 - 25), "%.3f" % float(e30)))
print()

# =============================================================================================
print("=== A6. comparison with the Executor output compute_estimate_v1b.txt (OWNER H part) ===")
oh = ex.split("OWNER H")[1].split("\nEXPECTED")[0]
for l in ("OWNER H" + oh).split("\n"):
    print("    | " + l)
mo = re.search(r"H = 12 h; ST7 = 12 h; ST11 bound = 0\.875 x 12 = 10\.5 h = (\d+) s", oh)
check("Executor bound in seconds", Fr(mo.group(1)), B12 * 3600)
m25 = re.search(r"t_chk = 25 s: E = ([\d.]+)\.\.\. h; E <= bound: (\w+) \(margin ([\d.]+)\.\.\. h\)", oh)
m30 = re.search(r"t_chk = 30 s: E = ([\d.]+)\.\.\. h; E <= bound: (\w+) \(margin ([\d.]+)\.\.\. h\)", oh)
check("Executor E(25) digits truncation; within; margin truncation", (is_truncation(m25.group(1), e25), m25.group(2), is_truncation(m25.group(3), B12 - e25)), (True, "True", True))
check("Executor E(30) digits truncation; within; margin truncation", (is_truncation(m30.group(1), e30), m30.group(2), is_truncation(m30.group(3), B12 - e30)), (True, "True", True))
mx = re.search(r"\(exact; other constants as in v1\): (\d+)/(\d+) s = ([\d.]+)\.\.\. s", oh)
check("Executor exact t_chk (value)", Fr(int(mx.group(1)), int(mx.group(2))), t12)
check("Executor exact t_chk decimal truncation", is_truncation(mx.group(3), t12), True)
mr = re.search(r"rounded down to 0\.01 s: ([\d.]+) s; E\(([\d.]+) s\) = ([\d.]+)\.\.\. h <= 10\.5 h: (\w+); E\(([\d.]+) s\) = ([\d.]+)\.\.\. h > 10\.5 h: (\w+)", oh)
check("Executor rounded-down value", mr.group(1), dec(f12, 2))
check("Executor E(30.99) truncation and <= bound", (mr.group(2), is_truncation(mr.group(3), E(f12)), mr.group(4)), (dec(f12, 2), True, "True"))
check("Executor E(31.00) truncation and > bound", (mr.group(5), is_truncation(mr.group(6), E(f12 + Fr(1, 100))), mr.group(7)), (dec(f12 + Fr(1, 100), 2), True, "True"))
m10 = re.search(r"for H = 10\.5 h \(revision 1 suggestion\): ([\d.]+)\.\.\. s \(truncated\), margin over 25 s: ([\d.]+)\.\.\. s", oh)
check("Executor H = 10.5 h t_chk truncation; margin truncation", (is_truncation(m10.group(1), t105), is_truncation(m10.group(2), t105 - 25)), (True, True))
msg = re.search(r"E equals the bound at t_chk = ([\d.]+) s \(exact, other constants as in v1; rounded down to 0\.01 s: ([\d.]+) s\), a margin of ([\d.]+) s", ex)
check("Executor 'suggested H' line: 25.3667 truncation, 25.36 floor, 0.3667 truncation",
      (is_truncation(msg.group(1), t105), msg.group(2), is_truncation(msg.group(3), t105 - 25)), (True, dec(f105, 2), True))
NOTES.append("Executor output 'suggested H' line calls 25.3667 s '(exact, ...)'; the exact value is %s...; the 4-decimal figure is a "
             "truncation (safe direction); wording only, in a report file, not in the protocol" % dec(t105, 9))
print()

# =============================================================================================
print("=== A7. scan for upward-rounded (direction-unsafe) t_chk bounds in the protocol and TARGET_SPACE.json ===")
s17_start = proto.index("## 17. ")
hits = []
for pat in (r"25\.37", r"t_chk\s*(?:≤|<=)\s*[\d.]+", r"(?:≤|<=)\s*25\.\d+\s*(?:秒|s\b)", r"(?:≤|<=)\s*3[01]\.\d+\s*(?:秒|s\b)",
            r"holds off", r"不触发"):
    for src, text in (("protocol", proto), ("TARGET_SPACE", ts_text)):
        for mt_ in re.finditer(pat, text):
            ln = text.count("\n", 0, mt_.start()) + 1
            near = text[max(0, mt_.start() - 80): mt_.end() + 80]
            about = ("t_chk" in near) or ("ST11" in near)
            where = ("section 17" if (src == "protocol" and mt_.start() > s17_start) else "body" if src == "protocol" else "json")
            hits.append((src, ln, mt_.group(0), where, "about t_chk/ST11" if about else "not about t_chk/ST11: " + near.replace("\n", " ")[60:130]))
for h in hits:
    print("  hit %-12s line %4d  %-24r  %-10s %s" % h)
bad = [h for h in hits if h[3] != "section 17" and h[4] == "about t_chk/ST11"]
print("  hits outside the section-17 change log: %d" % len(bad))
if bad:
    PROBLEMS.append("A7 upward-rounded bound wording outside section 17: %s" % bad)
# every t_chk value written with a bound meaning (E equals the bound) must not exceed the exact value
cand = []
for src, text in (("protocol", proto[:s17_start]), ("TARGET_SPACE", ts_text)):
    for mt_ in re.finditer(r"(\d{2}\.\d+)(?:…|\.\.\.)?\s*(?:秒|s\b)", text):
        v = mt_.group(1)
        if v.startswith(("25.3", "30.9", "31.0")):
            ctx = text[max(0, mt_.start() - 60): mt_.end() + 10].replace("\n", " ")
            cand.append((src, v, ctx))
for src, v, ctx in cand:
    x = Fr(v)
    rel = "H = 10.5 h" if v.startswith("25.3") else "H = 12 h"
    exact = res[rel][0]
    role = ("t_chk at/below the bound" if x <= exact else "t_chk ABOVE the exact bound")
    if v == "31.00":
        role = "the first 0.01 s step above the bound (E(31.00) > bound stated)" if x > exact else role
    print("  %-12s %-14s vs exact %s (%s): %s   [...%s]" % (src, v, dec(exact, 6), rel, role, ctx[-90:]))
    if x > exact and v != "31.00":
        PROBLEMS.append("A7 value above the exact bound: %s %s" % (src, v))
s17_25 = [l for l in proto[s17_start:].split("\n") if "25.37" in l]
print("  section 17 lines containing '25.37': %d (they quote the deleted sentence: %s)" % (
    len(s17_25), all("删去“t_chk ≤ 25.37 秒时 ST11 不触发”" in l for l in s17_25)))
print()

print("notes: ")
for n in NOTES:
    print("  - " + n)
print("problems (mismatches): %d" % len(PROBLEMS))
for p in PROBLEMS:
    print("  MISMATCH %s" % (p,))
print("RESULT: %s" % ("PASS (every number of revision-2 item 2 recomputed and equal; no upward-rounded bound outside section 17)" if not PROBLEMS else "MISMATCH"))
