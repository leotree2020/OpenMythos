#!/usr/bin/env python3
"""data-auditor round 1 (METRIX-E1-V1B draft), item D (and the numbers of item A/B
as quoted in the draft): build the strings the draft should contain from the
auditor's own recomputation (da_r1_curves_stdout.txt) and check that each one
occurs in METRIX_E1V1B_PROTOCOL.md. Full-width punctuation is mapped to ASCII
before matching. Written from scratch.

Usage: python3 -I metrix/e1-v1b/audit/da_r1_draft_numbers.py   (repo root)
"""
import os
import re

ROOT = os.getcwd()
out = open(os.path.join(ROOT, "metrix/e1-v1b/audit/da_r1_curves_stdout.txt"), encoding="utf-8").read()
draft = open(os.path.join(ROOT, "metrix/e1-v1b/METRIX_E1V1B_PROTOCOL.md"), encoding="utf-8").read()
FW = str.maketrans({"（": "(", "）": ")", "，": ",", "；": ";", "：": ":", "、": "、"})
D = draft.translate(FW)


def g(pat):
    m = re.search(pat, out, re.M)
    if not m:
        raise SystemExit(f"pattern not found in auditor stdout: {pat}")
    return m.groups()


mr = {k: g(rf"^\s+{k} MAX RISE (\S+) \(([-0-9/]+)\) seed (\d+) pass (\d+)->(\d+) gap (\d+) steps; per3 of that interval (\S+)") for k in "FLA"}
mp = {k: g(rf"^\s+{k} MAX PER3 (\S+) \(([-0-9/]+)\) seed (\d+) pass (\d+)->(\d+) gap (\d+) steps") for k in "FLA"}
dr = {k: g(rf"^\s+{k} DROPS: (\d+) of (\d+) intervals; largest drop -(\S+) ") for k in "FLA"}
ov = g(r"^OVERALL 0\.05 - max per3 = (\S+) \(([-0-9/]+)\); ratio 0\.05 / max per3 = (\S+)")
ovm = g(r"^OVERALL max per3 over F, L, A: (\S+) \(([-0-9/]+)\) method (\w)")
fa = {k: g(rf"^{k} first pass with Acq >= 0\.90: \{{101: (\w+), 202: (\w+), 303: (\w+)\}}") for k in "FAL"}
lmax = [g(rf"^L-seed{s}: max Acq within 32 passes (\S+) .*>= 0\.70 within 16 passes: (\w+)") for s in (101, 202, 303)]
nacq = g(r"^N: recomputed Acq ([-0-9/]+) = (\S+);")
below = re.findall(r"^\s+(L)-seed(\d+) pass (\d+): (\S+) \(", out, re.M)
nb = g(r"^dose points \(all 90\) with Acq < N's Acq \S+: (\d+)")
d2 = {k: g(rf"^summary {k}: points \d+; max-letter share min \S+ max (\S+) .*points with max share >= 0\.5: (\d+)") for k in "NFLA"}

claims = []
for k in "FA":
    v = mr[k]
    claims.append((f"V.1 {k} max rise", f"{k} {v[0]}({v[1]};种子 {v[2]},第 {v[3]}→{v[4]} 遍,{v[5]} 步,"))
    claims.append((f"V.1 {k} per3 of that interval", f"每 3 步 {v[6]})"))
    claims.append((f"self-check table {k}", f"{k}:{v[0]}({v[1]}),{v[5]} 步,{v[6]}"))
v = mr["L"]
claims.append(("V.1 L max rise", f"L {v[0]}({v[1]};种子 {v[2]},第 {v[3]}→{v[4]} 遍,{v[5]} 步,每 3 步 {v[6]};"))
claims.append(("self-check table L", f"L:{v[0]}({v[1]}),{v[5]} 步,{v[6]}"))
p = mp["L"]
claims.append(("V.1 L max per3", f"L 每 3 步的平均上升量最大为 {p[0]},种子 {p[2]},第 {p[3]}→{p[4]} 遍,{p[5]} 步"))
claims.append(("self-check table L max per3", f"L 每 3 步平均上升量的最大值 {p[0]},在 {p[5]} 步的区间上"))
claims.append(("V.1 overall margin", f"余量 {ov[0]}(0.05 是该速率的 {float(ov[2]):.2f} 倍)"))
claims.append(("self-check overall", f"三种方法每 3 步平均上升量的最大值 {ovm[0]}({ovm[2]}),超调容差 0.05 的余量 {ov[0]}({float(ov[2]):.2f} 倍)"))
claims.append(("V.1 drops", f"F 的 {dr['F'][1]} 个区间中 {dr['F'][0]} 个下降,最大降幅 {dr['F'][2]};L {dr['L'][0]} 个,{dr['L'][2]};A {dr['A'][0]} 个,{dr['A'][2]}"))
claims.append(("self-check drops", f"下降区间 F {dr['F'][0]}/27、L {dr['L'][0]}/27、A {dr['A'][0]}/27"))
claims.append(("V.2 F first >= 0.90", f"F 三个种子为 {fa['F'][0]}、{fa['F'][1]}、{fa['F'][2]}"))
claims.append(("V.2 A first >= 0.90", f"A 三个种子为 {fa['A'][0]}、{fa['A'][1]}、{fa['A'][2]}"))
claims.append(("V.2 L none", "三个种子在 32 遍内都没有达到" if set(fa["L"]) == {"None"} else "L REACHED (mismatch)"))
claims.append(("self-check A first", f"种子 101:{fa['A'][0]};种子 202:{fa['A'][1]};种子 303:{fa['A'][2]}"))
claims.append(("V.3 L max Acq", f"三个种子 32 遍内的最大 Acq 为 {lmax[0][0]}、{lmax[1][0]}、{lmax[2][0]}"))
claims.append(("V.3 no L seed >= 0.70 within 16", "16 遍内没有种子越过 0.70" if all(x[1] == "False" for x in lmax) else "MISMATCH"))
claims.append(("V.3 N Acq", f"N 的 {nacq[1]}({nacq[0]}"))
claims.append(("V.3 count below N", ("有两个剂量点低于 N" if nb[0] == "2" else f"有 {nb[0]} 个剂量点低于 N")))
claims.append(("V.3 the points below N", "、".join(f"种子 {s} 第 {p} 遍 {a}" for _, s, p, a in below)))
claims.append(("V.4 N max share", f"N 预测最多的字母占 {d2['N'][0]}"))
claims.append(("V.4 counts >= 0.5", f"F 的 30 个剂量点中 {d2['F'][1]} 个、A 中 {d2['A'][1]} 个、L 中 {d2['L'][1]} 个的最多字母占比 ≥ 0.5"))
claims.append(("V.4 max shares", f"最高 F {d2['F'][0]}、A {d2['A'][0]}、L {d2['L'][0]}"))

bad = 0
for name, s in claims:
    ok = s.translate(FW) in D
    bad += not ok
    print(f"{'OK ' if ok else 'BAD'} {name}: expected in draft :: {s}")
print(f"claims {len(claims)}; not found {bad}")
print("NOTE: A's maximum rise 0.2771 (133/480) is attained by two intervals in the auditor's recomputation:",
      re.findall(r"^\s+A MAX RISE \S+ \(\S+\) seed (\d+) pass (\d+)->(\d+)", out, re.M))
print("RESULT:", "OK" if bad == 0 else "PROBLEMS FOUND")
