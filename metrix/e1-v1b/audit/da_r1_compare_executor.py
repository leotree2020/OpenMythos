#!/usr/bin/env python3
"""data-auditor round 1 (METRIX-E1-V1B draft): compare the auditor's stdout
(da_r1_curves_stdout.txt) with the Executor's self-check OUTPUT text
(v1_curves_selfcheck.txt) value by value. Only the two text outputs are parsed;
no Executor code is imported, called or copied.

Usage: python3 -I metrix/e1-v1b/audit/da_r1_compare_executor.py   (repo root)
"""
import os
import re
from fractions import Fraction as Fr

ROOT = os.getcwd()
MINE = os.path.join(ROOT, "metrix/e1-v1b/audit/da_r1_curves_stdout.txt")
EXEC = os.path.join(ROOT, "metrix/e1-v1b/audit/v1_curves_selfcheck.txt")

mine = open(MINE, encoding="utf-8").read().splitlines()
exe = open(EXEC, encoding="utf-8").read().splitlines()
diffs = []


def cmp(label, a, b):
    ok = a == b
    if not ok:
        diffs.append((label, a, b))
    return ok


# ---- 90 Acq exact values ----
def acq_lists(lines, run_re):
    out = {}
    cur = None
    for ln in lines:
        m = re.match(run_re, ln)
        if m:
            cur = m.group(1)
            continue
        m = re.match(r"\s+Acq exact (\[.*\])", ln)
        if m and cur:
            out[cur] = [Fr(x) for x in re.findall(r"'([-0-9/]+)'", m.group(1))]
            cur = None
    return out


ma = acq_lists(mine, r"^([FLA]-seed\d+): file sha256")
ea = acq_lists(exe, r"^([FLA]-seed\d+) passes")
n_acq = 0
for k in sorted(set(ma) | set(ea)):
    a, b = ma.get(k), ea.get(k)
    if a is not None and b is not None:
        for i, (x, y) in enumerate(zip(a, b)):
            n_acq += 1
            cmp(f"Acq {k}[{i}]", x, y)
        cmp(f"Acq count {k}", len(a), len(b))
    else:
        cmp(f"run present {k}", a is not None, b is not None)
print(f"A0: Acq values compared {n_acq}; runs auditor {len(ma)}, Executor {len(ea)}")

# ---- intervals: rise exact per (method, seed, p0, p1) ----
def intervals(lines, method_re, line_re):
    out = {}
    meth = None
    for ln in lines:
        m = re.match(method_re, ln)
        if m:
            meth = m.group(1)
            continue
        m = re.match(line_re, ln)
        if m and meth:
            seed, p0, p1, gap, rise = m.group(1), int(m.group(2)), int(m.group(3)), int(m.group(4)), Fr(m.group(5))
            out[(meth, seed, p0, p1)] = (gap, rise)
    return out


mi = intervals(mine, r"^method ([FLA]):", r"^\s+seed (\d+) pass\s+(\d+)->\s*(\d+) gap\s+(\d+) rise\s+\S+ \(([-0-9/]+)\)")
ei = intervals(exe, r"^method ([FLA]):", r"^\s+seed (\d+) passes\s+(\d+)->\s*(\d+) steps\s+\d+->\s*\d+ gap\s+(\d+) rise\s+\S+ \(([-0-9/]+)\)")
for k in sorted(set(mi) | set(ei)):
    cmp(f"interval {k}", mi.get(k), ei.get(k))
print(f"A: intervals compared {len(set(mi) | set(ei))}; auditor {len(mi)}, Executor {len(ei)}")

# ---- per-method summary lines ----
def grab(lines, pat):
    return [re.search(pat, ln).groups() for ln in lines if re.search(pat, ln)]


for meth in "FLA":
    m_maxrise = grab(mine, rf"^\s+{meth} MAX RISE (\S+) \(([-0-9/]+)\) seed (\d+) pass (\d+)->(\d+) gap (\d+) steps; per3 of that interval (\S+)")
    e_maxrise = grab(exe, rf"^\s+MAX RISE {meth}: (\S+) \(([-0-9/]+)\), seed (\d+), passes (\d+)->(\d+), step gap (\d+), per-3-step average (\S+)")
    print(f"{meth} max rise: auditor {m_maxrise}; Executor {e_maxrise}")
    cmp(f"{meth} max rise value", {x[1] for x in m_maxrise}, {x[1] for x in e_maxrise})
    cmp(f"{meth} Executor max-rise interval is among the auditor's tied maxima",
        all(e[2:6] in [x[2:6] for x in m_maxrise] for e in e_maxrise), True)
    m_maxp3 = grab(mine, rf"^\s+{meth} MAX PER3 (\S+) \(([-0-9/]+)\) seed (\d+) pass (\d+)->(\d+) gap (\d+) steps")
    e_maxp3 = grab(exe, rf"^\s+MAX PER-3-STEP RISE {meth}: (\S+), seed (\d+), passes (\d+)->(\d+), step gap (\d+)")
    print(f"{meth} max per3: auditor {m_maxp3}; Executor {e_maxp3}")
    cmp(f"{meth} max per3 value (4 dp)", {x[0] for x in m_maxp3}, {x[0] for x in e_maxp3})
    cmp(f"{meth} Executor max-per3 interval is among the auditor's tied maxima",
        all(e[1:5] in [x[2:6] for x in m_maxp3] for e in e_maxp3), True)
    m_drop = grab(mine, rf"^\s+{meth} DROPS: (\d+) of (\d+) intervals; largest drop (\S+) \(([-0-9/]+)\) at seed (\d+) pass (\d+)->(\d+) gap (\d+)")
    e_drop = grab(exe, rf"^\s+LARGEST DROP {meth}: (\S+), seed (\d+), passes (\d+)->(\d+), step gap (\d+); intervals with a drop: (\d+) of (\d+)")
    print(f"{meth} drops: auditor {m_drop}; Executor {e_drop}")
    if m_drop and e_drop:
        md, ed = m_drop[0], e_drop[0]
        cmp(f"{meth} drop count", (md[0], md[1]), (ed[5], ed[6]))
        cmp(f"{meth} largest drop (4 dp) and location", (md[2], md[4], md[5], md[6], md[7]), (ed[0], ed[1], ed[2], ed[3], ed[4]))
    else:
        cmp(f"{meth} drop lines present", bool(m_drop), bool(e_drop))
    m_tol = grab(mine, rf"^\s+{meth} 0\.05 - max per3 = (\S+); 0\.05 / max per3 = (\S+)")
    e_tol = grab(exe, rf"^\s+tolerance 0\.05 minus max per-3-step rise: (\S+); ratio 0\.05 / max per-3-step rise: (\S+)")
    print(f"{meth} margin: auditor {m_tol}")
m_over = grab(mine, r"^OVERALL max per3 over F, L, A: (\S+) \(([-0-9/]+)\) method (\w) seed (\d+) pass (\d+)->(\d+) gap (\d+)")
e_over = grab(exe, r"^OVERALL MAX PER-3-STEP RISE: (\S+) \(method (\w), seed (\d+), passes (\d+)->(\d+), gap (\d+)\); margin to 0\.05: (\S+)")
m_marg = grab(mine, r"^OVERALL 0\.05 - max per3 = (\S+) \(([-0-9/]+)\); ratio 0\.05 / max per3 = (\S+)")
print(f"overall: auditor {m_over} {m_marg}; Executor {e_over}")
cmp("overall max per3", (m_over[0][0], m_over[0][2], m_over[0][3], m_over[0][4], m_over[0][5], m_over[0][6]),
    (e_over[0][0], e_over[0][1], e_over[0][2], e_over[0][3], e_over[0][4], e_over[0][5]))
cmp("overall margin to 0.05", m_marg[0][0], e_over[0][6])
# Executor's per-method tolerance lines appear in method order F, L, A
e_tols = grab(exe, r"^\s+tolerance 0\.05 minus max per-3-step rise: (\S+); ratio 0\.05 / max per-3-step rise: (\S+)")
m_tols = [grab(mine, rf"^\s+{meth} 0\.05 - max per3 = (\S+); 0\.05 / max per3 = (\S+)")[0] for meth in "FLA"]
for meth, mt, et in zip("FLA", m_tols, e_tols):
    cmp(f"{meth} margin (4 dp) and ratio (2 dp)", (mt[0], f"{float(mt[1]):.2f}"), (et[0], et[1]))

# ---- first passes ----
def firsts(lines, pat_run, pat_item):
    out = {}
    for ln in lines:
        m = re.match(pat_run, ln)
        if not m:
            continue
        run = m.group(1)
        for it in re.finditer(pat_item, ln):
            out[(run, it.group(1))] = it.group(2)
    return out


mf = firsts(mine, r"^([FLA]-seed\d+): t=", r"t=(0\.\d\d): (?:pass (\d+)|none)")
ef = firsts(exe, r"^([FLA]-seed\d+): t=", r"t=(0\.\d\d) first pass (\d+|none)")
mf = {k: (v if v is not None else "none") for k, v in mf.items()}
for k in sorted(set(mf) | set(ef)):
    cmp(f"first pass {k}", mf.get(k), ef.get(k))
print(f"B: first passes compared {len(set(mf) | set(ef))}")

# ---- D2 ----
def d2(lines, pat):
    out = {}
    for ln in lines:
        m = re.match(pat, ln)
        if m:
            out[m.group(1)] = (tuple(re.findall(r"'([0-9.]+)'", m.group(2))), m.group(3), m.group(4), m.group(5))
    return out


md2 = d2(mine, r"^(N|[FLA]-seed\d+@\d+)\s+shares (\[.*?\]) max (\S+) Acc_D2 (\S+) Acc_c (\S+)")
ed2 = d2(exe, r"^(N|[FLA]-seed\d+@\d+)\s+letter shares A/B/C/D (\[.*?\]) max (\S+) Acc_D2 (\S+) Acc_c (\S+)")
for k in sorted(set(md2) | set(ed2)):
    cmp(f"D2 {k}", md2.get(k), ed2.get(k))
print(f"D: D2 rows compared {len(set(md2) | set(ed2))}; auditor {len(md2)}, Executor {len(ed2)}")
ms = grab(mine, r"^summary (\w): points (\d+); max-letter share min (\S+) max (\S+) .*points with max share >= 0\.5: (\d+)")
es = grab(exe, r"^summary (\w): dose points (\d+); max-letter share min (\S+) max (\S+); points with max share >= 0\.5: (\d+)")
cmp("D2 summaries", sorted(ms), sorted(es))
print(f"D2 summaries: auditor {ms}; Executor {es}")

print()
print(f"DIFFERENCES: {len(diffs)}")
for d in diffs:
    print("   ", d)
print("RESULT:", "IDENTICAL" if not diffs else "DIFFERENT")
