"""data-auditor, METRIX-E2B staged tree round 2, R1: the numbers of original-message item 4 (protocol section S
and 5.2; ruling items 2 and 3), recomputed with my own code from sb2_result.json, sb1_result.json and the METRIX-E2
run records, then searched verbatim in the staged protocol, ARM_SPACE.json and the Executor's stdout.

Run (repository root not needed):
  python3 -I -B /home/user/OpenMythos/metrix/e2b/audit/da_e2b_r2_a_basis.py
"""
import json
import math
import statistics
import sys
from fractions import Fraction as Fr

sys.path.insert(0, "/home/user/OpenMythos/metrix/e2b/audit")
import da_e2b_r2_lib as L  # noqa: E402  (my own helper module)

PROT = "metrix/e2b/METRIX_E2B_PROTOCOL.md"


def rises(seq, gap):
    """All (s0, a0, s1, a1, a1 - a0) with s1 - s0 == gap over a list of (step, a) in step order."""
    out = []
    for i, (s0, x0) in enumerate(seq):
        for s1, x1 in seq[i + 1:]:
            if s1 - s0 == gap:
                out.append((s0, x0, s1, x1, x1 - x0))
    return out


def main():
    L.header("R1 (data-auditor, E2B r2): original message item 4 / protocol S and 5.2 / ruling items 2, 3")
    prot = L.tree_text(PROT).decode()
    arm = json.loads(L.tree_text("metrix/e2b/ARM_SPACE.json"))
    exe = L.exec_stdout()
    sb2, runs = L.sb2_runs()

    # ---------------------------------------------------------------- 1. SB2 6-step rises between coarse checks
    print("== 1. SB2: rise of a between adjacent coarse checks (6 steps; a_0 -> step 6 included) ==")
    best = {}
    for r in runs:
        st = L.STAGE_NO[r["stage"]]
        seq = [(0, r["a0"])] + L.sb2_coarse(r)
        for s0, x0, s1, x1, d in rises(seq, 6):
            if st not in best or d > best[st][0]:
                best[st] = (d, r["run"], s0, x0, s1, x1)
        print(f"  {r['run']:<14} stage {st} a0 {L.f4(r['a0'])} coarse: " +
              " ".join(f"{s}:{L.f4(a)}" for s, a in seq[1:]))
    for st in (1, 2, 3):
        d, rn, s0, x0, s1, x1 = best[st]
        print(f"  stage {st}: largest 6-step coarse rise {L.f4(d)} = {L.fr240(d)} ({rn}, step {s0} -> {s1}: {L.f4(x0)} -> {L.f4(x1)})")
    d1, d2 = best[1][0], best[2][0]
    L.cmp("stage 1 largest coarse rise", (L.f4(d1), L.fr240(d1), best[1][1], best[1][2], best[1][4]),
          ("0.1875", "45/240", "F-stage1-707", 30, 36), "protocol S")
    L.cmp("stage 2 largest coarse rise", (L.f4(d2), L.fr240(d2), best[2][1], best[2][2], best[2][4]),
          ("0.3125", "75/240", "A-seq-707", 24, 30), "protocol S")
    f_cons = [r for r in runs if r["stage"] == "F-cons.stage3"]
    print(f"  stage 3 runs: {[r['run'] for r in f_cons]}; a0 {L.f4(f_cons[0]['a0'])} >= T {L.T[3]}: {f_cons[0]['a0'] >= L.T[3]}")
    t1, t2 = L.T[1], L.T[2]
    print(f"  T stage 1 + stage-1 max = {L.f4(t1 + d1)} < 0.80: {t1 + d1 < L.STOP}; T stage 2 + stage-2 max = {L.f4(t2 + d2)} < 0.80: {t2 + d2 < L.STOP}")
    # information: also 6-step rises between any two target checks (per-step zone included)
    anyb = {}
    for r in runs:
        st = L.STAGE_NO[r["stage"]]
        m = L.sb2_target_by_step(r)
        seq = [(0, r["a0"])] + sorted(m.items())
        for s0, x0, s1, x1, d in rises(seq, 6):
            if st not in anyb or d > anyb[st][0]:
                anyb[st] = (d, r["run"], s0, s1)
    print("  (information) largest rise between any two target values 6 steps apart, per-step zone included: " +
          "; ".join(f"stage {k} {L.f4(v[0])} ({v[1]} {v[2]}->{v[3]})" for k, v in sorted(anyb.items())))
    for k in (1, 2):
        if anyb[k][0] > best[k][0]:
            L.NOTES.append(f"stage {k}: a 6-step rise inside the per-step zone exceeds the coarse maximum")
    S = prot
    L.has("S row 1 values", S, "SB2 阶段 1 最大 0.1875 = 45/240(F-stage1-707 第 30 → 36 步,0.4083 → 0.5958);阶段 2 最大 0.3125 = 75/240(A-seq-707 第 24 → 30 步,0.1708 → 0.4833);阶段 3 只有一个运行(F-cons-707,a_0 = 0.6375 ≥ T)")
    L.has("S row 1 use", S, f"阶段 1 T = 0.40,0.40 + {L.f4(d1)} = {L.f4(t1 + d1)} < 0.80;阶段 2、3 T = 0.20,0.20 + {L.f4(d2)} = {L.f4(t2 + d2)} < 0.80")
    L.has("Executor stdout stage 1", exe, f"stage 1: {L.f4(d1)} (F-stage1-707, step 30 -> 36: 0.4083 -> 0.5958 = 45/240)", "Executor stdout")
    L.has("Executor stdout stage 2", exe, f"stages 2 and 3: {L.f4(d2)} (A-seq-707, step 24 -> 30: 0.1708 -> 0.4833 = 75/240)", "Executor stdout")

    # ---------------------------------------------------------------- 2. SB1 12-step rises
    print()
    print("== 2. SB1 (v1b data): rises between two checks exactly 12 steps apart ==")
    sb1, arms, n1, n2 = L.sb1_arms()
    print(f"  SB1 N: Acq1 {n1} = {L.f4(n1)} (stage-1 a0), Acq2 {n2} = {L.f4(n2)}")
    same = arms["F-seq"]["checks"][1] == arms["F-replay"]["checks"][1]
    print(f"  SB1 F-replay stage 1 checks identical to F-seq stage 1 checks: {same} -> counted once")
    L.cmp("F-replay stage 1 == F-seq stage 1", same, True, "protocol S (counted once)")
    st_best = {}
    for name in ("F-seq", "F-replay", "A-seq"):
        c1 = arms[name]["checks"][1]
        c2 = arms[name]["checks"][2]
        a02 = c1[-1][2]   # stage-2 a0 = Acq2 of the stage-1 end check
        seq1 = [(0, n1)] + [(s, a1) for s, a1, _ in c1]
        seq2 = [(0, a02)] + [(s, a2) for s, _, a2 in c2]
        for st, seq in ((1, seq1), (2, seq2)):
            rs = rises(seq, 12)
            print(f"  SB1 {name:<9} stage {st} (a0 {L.f4(seq[0][1])}): " + " ".join(f"{a}->{b}:{float(d):+.4f}" for a, _, b, _, d in rs))
            if name == "F-replay" and st == 1:
                continue
            fam = "F" if name != "A-seq" else "A"
            for s0, x0, s1, x1, d in rs:
                for key in ((st, "all"), (st, fam)):
                    if key not in st_best or d > st_best[key][0]:
                        st_best[key] = (d, name, s0, x0, s1, x1)
    for key in ((1, "all"), (1, "F"), (1, "A"), (2, "all")):
        d, nm, s0, x0, s1, x1 = st_best[key]
        print(f"  stage {key[0]} ({key[1]}): largest 12-step rise {L.f4(d)} = {L.fr240(d)} ({nm} step {s0} -> {s1}: {L.f4(x0)} -> {L.f4(x1)})")
    s1max = st_best[(1, "all")]
    s2max = st_best[(2, "all")]
    L.cmp("SB1 stage 1 largest 12-step rise", (L.f4(s1max[0]), L.fr240(s1max[0]), s1max[1], s1max[2], s1max[4]),
          ("0.1708", "41/240", "A-seq", 48, 60), "protocol S")
    L.cmp("SB1 stage 1 F largest 12-step rise", (L.f4(st_best[(1, 'F')][0]), st_best[(1, 'F')][2], st_best[(1, 'F')][4]),
          ("0.1250", 24, 36), "protocol S")
    L.cmp("SB1 stage 2 largest 12-step rise", (L.f4(s2max[0]), L.fr240(s2max[0]), s2max[1], s2max[2], s2max[4]),
          ("0.5125", "123/240", "A-seq", 24, 36), "protocol S / ruling item 2")
    v40 = t1 + s1max[0]
    print(f"  0.40 + SB1 stage-1 max = {L.f4(v40)}; >= 0.80 (ruling item 2: stop and report): {v40 >= L.STOP}")
    L.cmp("0.40 + SB1 stage-1 max < 0.80", v40 < L.STOP, True, "ruling item 2 condition")
    print(f"  0.20 + SB1 stage-2 max = {L.f4(t2 + s2max[0])} < 0.80: {t2 + s2max[0] < L.STOP}")
    L.has("S row 2 values", S, f"SB1 阶段 1 最大 {L.f4(s1max[0])} = {L.fr240(s1max[0])}(A-seq 第 48 → 60 步,{L.f4(s1max[3])} → {L.f4(s1max[5])};F 最大 {L.f4(st_best[(1, 'F')][0])},第 24 → 36 步;")
    L.has("S row 2 stage 2", S, f"阶段 2 最大 {L.f4(s2max[0])} = {L.fr240(s2max[0])}(A-seq 第 24 → 36 步,{L.f4(s2max[3])} → {L.f4(s2max[5])})")
    L.has("S row 2 use", S, f"0.40 + {L.f4(s1max[0])} = {L.f4(v40)} < 0.80(裁决消息 A 部分第 2 项:≥ 0.80 则停下报告;不成立);0.20 + {L.f4(s2max[0])} = {L.f4(t2 + s2max[0])} < 0.80")
    L.has("Executor stdout SB1 stage 1", exe, "SB1 stage 1, largest 12-step rise: 0.1708 = 41/240 (SB1 A-seq stage 1, step 48 -> 60: 0.6708 -> 0.8417)", "Executor stdout")
    L.has("Executor stdout SB1 stage 2", exe, "SB1 stage 2, largest 12-step rise: 0.5125 = 123/240 (SB1 A-seq stage 2, step 24 -> 36: 0.2208 -> 0.7333)", "Executor stdout")
    # the Executor lists stage-2 rises from step 12 only (stage-2 a0 -> 12 omitted): show that the maximum is unaffected
    a0r = [(nm, arms[nm]["checks"][2][0][2] - arms[nm]["checks"][1][-1][2]) for nm in ("F-seq", "F-replay", "A-seq")]
    print("  stage-2 a0 -> step 12 (not listed in the Executor's stdout): " + ", ".join(f"{nm} {float(d):+.4f}" for nm, d in a0r) +
          f"; all below the stage-2 maximum: {all(d < s2max[0] for _, d in a0r)}")

    # ---------------------------------------------------------------- 3. per-step rises
    print()
    print("== 3. SB2 per-step zone: rises between adjacent steps (Delta1) and over 3 steps (Delta3) ==")
    D1, D3 = [], []
    for r in runs:
        ps = sorted((c["step"], c["a"]) for c in r["checks"] if c["kind"] == "check_target")
        steps = [s for s, _ in ps]
        if steps != list(range(steps[0], steps[-1] + 1)):
            L.FAILS.append(f"{r['run']}: per-step zone not contiguous")
        vals = [a for _, a in ps]
        dd1 = [vals[i + 1] - vals[i] for i in range(len(vals) - 1)]
        dd3 = [vals[i + 3] - vals[i] for i in range(len(vals) - 3)]
        D1 += dd1
        D3 += dd3
        print(f"  {r['run']:<14} per-step steps {steps[0]}..{steps[-1]} ({len(vals)} values): n Delta1 {len(dd1)}, max {L.fr240(max(dd1))}, min {L.fr240(min(dd1))}; n Delta3 {len(dd3)}, max {L.fr240(max(dd3))}")
    s = sorted(D1)
    n = len(s)
    p_nearest = s[math.ceil(0.95 * n) - 1]
    h = (n - 1) * 0.95
    p_linear = s[int(math.floor(h))] + (s[int(math.ceil(h))] - s[int(math.floor(h))]) * Fr(h - math.floor(h)).limit_denominator(1000)
    p_lower, p_higher = s[int(math.floor(h))], s[int(math.ceil(h))]
    qs = statistics.quantiles([float(x) for x in s], n=20, method="inclusive")[-1]
    print(f"  Delta1: n {n}, max {L.fr240(max(D1))} = {L.f4(max(D1))}, min {L.fr240(min(D1))}; 95th percentile: nearest-rank {L.fr240(p_nearest)} = {L.f4(p_nearest)}, "
          f"linear (numpy default) {L.f4(p_linear)}, lower {L.fr240(p_lower)}, higher {L.fr240(p_higher)}, statistics.quantiles inclusive {qs:.4f}")
    print(f"  Delta3: n {len(D3)}, max {L.fr240(max(D3))} = {L.f4(max(D3))}")
    L.cmp("Delta1 n, max", (n, L.fr240(max(D1)), L.f4(max(D1))), (143, "13/240", "0.0542"), "protocol S")
    L.cmp("Delta1 p95 (every definition)", sorted({L.f4(p_nearest), L.f4(p_linear), L.f4(p_lower), L.f4(p_higher), f"{qs:.4f}"}), ["0.0292"], "protocol S")
    L.cmp("Delta3 n, max", (len(D3), L.fr240(max(D3)), L.f4(max(D3))), (125, "19/240", "0.0792"), "protocol S")
    L.has("S row 3", S, f"SB2 逐步区 {n} 个:最大 {L.fr240(max(D1))} = {L.f4(max(D1))},第 95 百分位 {L.f4(p_nearest)};3 步的上升 Δ3 最大 {L.fr240(max(D3))} = {L.f4(max(D3))}({len(D3)} 个)")
    pooled = sb2["analysis"]["pooled"]["all"]
    L.cmp("SB2 record analysis.pooled.all (delta1 n/max/p95, delta3 n/max)",
          (pooled["delta1"]["n"], pooled["delta1"]["max"], pooled["delta1"]["p95"], pooled["delta3"]["n"], pooled["delta3"]["max"]),
          (n, str(max(D1)), str(p_nearest), len(D3), str(max(D3))), "mine (record cross-check)")

    # ---------------------------------------------------------------- 4. first a >= 0.80
    print()
    print("== 4. first check with a >= 0.80 (per stage); SB2 per-step stop values ==")
    first = {}
    per_step_vals = []
    for r in runs:
        rows = []
        for c in sorted(r["checks"], key=lambda c: (c["step"], c["kind"] != "check_full")):
            if c["a"] is not None:
                rows.append(c)
        f = next(c for c in rows if c["a"] >= L.STOP)
        at = "coarse" if f["kind"] == "check_full" else "per_step"
        first[r["run"]] = (r["stage"], f["step"], f["a"], at)
        rec = r["rec_first"]
        L.cmp(f"SB2 {r['run']} first >= 0.80 (step, a, at) vs SB2 record first_080", (f["step"], str(f["a"]), at),
              (rec["step"], rec["a"], rec["at"]), "sb2_result.json")
        if at == "per_step":
            per_step_vals.append(f["a"])
    lo, hi = min(per_step_vals), max(per_step_vals)
    print(f"  SB2 runs whose first a >= 0.80 is a per-step check: {len(per_step_vals)}; values {L.f4(lo)}..{L.f4(hi)}")
    L.cmp("SB2 per-step first values: count, min, max", (len(per_step_vals), L.f4(lo), L.f4(hi)), (7, "0.8000", "0.8208"), "protocol S")
    L.has("S row 4", S, f"SB2 7 个运行:{L.f4(lo)}–{L.f4(hi)}")
    e2first = {}
    for nm in ("F-stage1-101", "F-stage1-202"):
        d, cs = L.e2_formal(nm)
        f = next((s, a1) for s, a1, _ in cs if a1 >= L.STOP)
        e2first[nm] = f
        print(f"  E2 formal {nm}: first check with Acq1 >= 0.80 at step {f[0]} ({L.f4(f[1])}); record stop {d['stop']['status']}/{d['stop']['reason']} s* {d['stop']['s_star']}")
    groups = {"stage 1": [], "F-seq": [], "A-seq": [], "F-rep1": [], "F-rep4": [], "F-cons": []}
    gmap = {"F-stage1": "stage 1", "A-stage1": "stage 1", "F-seq.stage2": "F-seq", "A-seq.stage2": "A-seq",
            "F-rep1.stage2": "F-rep1", "F-rep4.stage2": "F-rep4", "F-cons.stage3": "F-cons"}
    for rn, (stage, step, a, at) in first.items():
        groups[gmap[stage]].append((step, "SB2 " + rn))
    for nm, (step, a) in e2first.items():
        groups["stage 1"].append((step, "E2 " + nm))
    smax_g = {"stage 1": 160, "F-seq": 120, "A-seq": 120, "F-rep1": 150, "F-rep4": 200, "F-cons": 60}
    mx = {}
    for g, lst in groups.items():
        m = max(lst)
        mx[g] = m[0]
        print(f"  {g:<8} E2-data runs {len(lst)}: max {m[0]} ({m[1]}); all {sorted(x for x, _ in lst)}; S_max {smax_g[g]} >= 2 x {m[0]} = {2 * m[0]}: {smax_g[g] >= 2 * m[0]}")
        L.cmp(f"S_max {g} >= 2 x max", smax_g[g] >= 2 * m[0], True, "ruling item 3")
    L.cmp("E2-data maxima (stage 1, F-seq, A-seq, F-rep1, F-rep4, F-cons)", tuple(mx[g] for g in groups),
          (75, 48, 48, 55, 69, 12), "ruling item 3 / protocol S")
    L.cmp("stage-1 runs on the E2 data", len(groups["stage 1"]), 6, "protocol S (6 个运行)")
    # SB1 reference
    sb1first = {}
    for name, st, key in (("F-seq", 1, 1), ("A-seq", 1, 1), ("F-seq", 2, 2), ("A-seq", 2, 2), ("F-replay", 2, 2)):
        cs = arms[name]["checks"][st]
        f = next((s, (a1 if key == 1 else a2)) for s, a1, a2 in cs if (a1 if key == 1 else a2) >= L.STOP)
        sb1first[(name, st)] = f
        L.cmp(f"SB1 {name} stage {st} first >= 0.80 vs record reached_step", f[0], arms[name]["stages"][str(st)]["reached_step"], "sb1_result.json")
    ref = (sb1first[("F-seq", 1)][0], sb1first[("A-seq", 1)][0], sb1first[("F-seq", 2)][0], sb1first[("A-seq", 2)][0], sb1first[("F-replay", 2)][0])
    L.cmp("SB1 reference (stage 1 F, stage 1 A, F-seq, A-seq, F-replay)", ref, (78, 60, 54, 42, 126), "protocol S / ruling item 3")
    ratio = Fr(200, ref[4])
    print(f"  F-rep4 cap 200 / SB1 F-replay {ref[4]} = {float(ratio):.4f} -> {float(ratio):.2f}")
    L.cmp("200 / 126 (3 decimals, 2 decimals)", (f"{float(ratio):.3f}", f"{float(ratio):.2f}"), ("1.587", "1.59"), "protocol S")
    L.has("S row 5", S, "阶段 1(F 与 A,6 个运行)最大 75(SB2 F-stage1-707;其余 SB2 F 67、65,A 52,E2 正式 66、69);F-seq 48;A-seq 48;F-rep1 55;F-rep4 69;F-cons 12(各 1 个运行,SB2)")
    L.has("S row 5 use", S, "阶段 1 160 ≥ 150;F-seq 120 ≥ 96;A-seq 120 ≥ 96;F-rep1 150 ≥ 110;F-rep4 200 ≥ 138;F-cons 的阶段 3 60 ≥ 24")
    L.has("S row 6", S, "SB1:阶段 1 78(F)、60(A);F-seq 54;A-seq 42;F-replay(每批 4 + 4,对应 F-rep4)126")
    L.has("S row 6 use", S, "F-rep4 的上限 200 是 SB1 该值的 1.59 倍(200 / 126 = 1.587)")
    # stage caps in 5.2 and ARM_SPACE
    for k, v in L.SMAX.items():
        L.cmp(f"ARM_SPACE stages.{k}.S_max", arm["stages"][k]["S_max"], v, "ruling item 3")
    for txt in ("到 Acq1 ≥ 0.80 的第一次检查即停,S_max = 160", "到 Acq2 ≥ 0.80 即停,S_max = 120 | — | 阶段 2 的停止点",
                "到 Acq2 ≥ 0.80 即停,S_max = 200", "到 Acq2 ≥ 0.80 即停,S_max = 150", "到 Acq1 ≥ 0.80 即停,S_max = 60",
                "A;只用批 1;到 Acq1 ≥ 0.80 即停,S_max = 160", "A;只用批 2;到 Acq2 ≥ 0.80 即停,S_max = 120"):
        L.has("5.2 table cap", S, txt)

    # ---------------------------------------------------------------- 5. check times
    print()
    print("== 5. SB2 check seconds ==")
    secs = {"check_full": [], "check_target": [], "check_other": []}
    for r in runs:
        for c in r["checks"]:
            secs[c["kind"]].append(c["seconds"])
    st5 = {}
    for k, v in secs.items():
        st5[k] = (len(v), statistics.fmean(v), max(v))
        print(f"  {k:<13} n {len(v):>3}  mean {statistics.fmean(v):.6f}  max {max(v):.6f}")
    rec = sb2["analysis"]["check_seconds"]
    for k in secs:
        L.cmp(f"{k} vs SB2 record analysis.check_seconds", (st5[k][0], round(st5[k][1], 9), round(st5[k][2], 9)),
              (rec[k]["n"], round(rec[k]["mean"], 9), round(rec[k]["max"], 9)), "sb2_result.json")
    cf, ct, co = st5["check_full"], st5["check_target"], st5["check_other"]
    L.has("S row 7", S, f"SB2:粗检(480 问,两批交错成批){cf[0]} 次,平均 {cf[1]:.2f}、最大 {cf[2]:.2f};目标批单独打分(240 问){ct[0]} 次,平均 {ct[1]:.2f}、最大 {ct[2]:.2f};另一批单独打分(240 问){co[0]} 次,平均 {co[1]:.2f}、最大 {co[2]:.2f}")
    L.has("S row 7 use", S, f"t_coarse = {cf[2]:.2f}(最大值),t_fine = {ct[1]:.2f}(平均值;另一批的一次打分也按 t_fine 计)")
    L.has("13 constants", S, f"粗检 t_coarse {cf[2]:.4f}(SB2 {cf[0]} 次粗检的最大值);逐步检查 t_fine {ct[1]:.4f}(SB2 {ct[0]} 次目标批单独打分的平均值;另一批的一次打分也按 t_fine 计,SB2 的 {co[0]} 次平均 {co[1]:.2f} 秒)")
    L.has("Executor stdout coarse", exe, f"coarse (480, mixed)        n  {cf[0]}  mean {cf[1]:.4f}  max {cf[2]:.4f}", "Executor stdout")
    L.has("Executor stdout target", exe, f"target batch alone (240)   n {ct[0]}  mean {ct[1]:.4f}  max {ct[2]:.4f}", "Executor stdout")
    L.has("Executor stdout other", exe, f"other batch alone (240)    n   {co[0]}  mean {co[1]:.4f}  max {co[2]:.4f}", "Executor stdout")

    # ---------------------------------------------------------------- 6. memory
    print()
    print("== 6. memory ==")
    mp = sb2["memory_peaks"]
    tot = sb2["device"]["total_memory"]
    mxr = max(v["max_memory_reserved"] for v in mp.values())
    kinds = sorted(k for k, v in mp.items() if v["max_memory_reserved"] == mxr)
    for k, v in mp.items():
        print(f"  SB2 memory_peaks {k:<13} max_memory_reserved {v['max_memory_reserved']:>15,}")
    # cross-check: the per-run memory records do not exceed the top-level peaks
    per_run = max(m["max_memory_reserved"] for r in sb2["runs"] for m in r["memory"].values())
    print(f"  per-run memory maximum {per_run:,}; top-level maximum {mxr:,} at {kinds}; device total {tot:,}; ratio {mxr / tot:.4f}")
    L.cmp("SB2 max reserved, kinds", (mxr, kinds), (47861202944, ["check_full", "step_A"]), "protocol S (粗检与 A 的训练步)")
    L.cmp("per-run max <= top-level max", per_run <= mxr, True, "consistency")
    sb1mem = sb1["gpu_peak_reserved_seen"]
    sb1a = arms["A-seq"]["memory"]["max_memory_reserved"]
    print(f"  SB1 gpu_peak_reserved_seen {sb1mem:,}; SB1 A-seq arm max_memory_reserved {sb1a:,}")
    L.has("S memory row", S, f"SB2 `max_memory_reserved` 最大 {mxr:,} 字节(粗检与 A 的训练步;目标批单独打分 {mp['check_target']['max_memory_reserved']:,};另一批单独打分 {mp['check_other']['max_memory_reserved']:,};`sb2_result.json: memory_peaks`;设备总显存 {tot:,} 字节,{mxr / tot:.2f});SB1 A-seq {sb1a:,} 字节")
    L.has("13 hardware", S, f"SB2 最大 `max_memory_reserved` {mxr:,} 字节,{tot / 1e9:.1f} GB 中的 {mxr / tot:.2f}")
    L.cmp("SB1 A-seq == SB1 peak seen", sb1a, sb1mem, "sb1_result.json")

    # ---------------------------------------------------------------- 7. forgetting, a0, batch 2 after stage 1
    print()
    print("== 7. forgetting at the first a >= 0.80 of stage 2; N's a_0; batch 2 after stage 1 ==")
    fs1 = arms["F-seq"]["checks"]
    sb1_f = fs1[1][-1][1] - next(a1 for s, a1, a2 in fs1[2] if a2 >= L.STOP)
    as1 = arms["A-seq"]["checks"]
    sb1_a = as1[1][-1][1] - next(a1 for s, a1, a2 in as1[2] if a2 >= L.STOP)
    rn = {r["run"]: r for r in runs}

    def acq1_at(run, step):
        vals = {c["acq1"] for c in rn[run]["checks"] if c["step"] == step and c["acq1"] is not None}
        assert len(vals) == 1, (run, step, vals)
        return vals.pop()
    sb2_f = acq1_at("F-stage1-707", first["F-stage1-707"][1]) - acq1_at("F-seq-707", first["F-seq-707"][1])
    sb2_a = acq1_at("A-stage1-707", first["A-stage1-707"][1]) - acq1_at("A-seq-707", first["A-seq-707"][1])
    print(f"  F-seq: SB1 {L.f4(sb1_f)} (stage-2 step {sb1first[('F-seq', 2)][0]}), SB2 {L.f4(sb2_f)} (step {first['F-seq-707'][1]}, {first['F-seq-707'][3]}); "
          f"A-seq: SB1 {L.f4(sb1_a)}, SB2 {L.f4(sb2_a)}")
    L.cmp("forgetting F-seq SB1, SB2; A-seq SB1, SB2", tuple(L.f4(x) for x in (sb1_f, sb2_f, sb1_a, sb2_a)),
          ("0.2167", "0.1750", "0.2458", "0.4125"), "protocol S")
    L.has("S forgetting row", S, f"SB1 {L.f4(sb1_f)}(第 54 步;v1b 数据)、SB2 {L.f4(sb2_f)}(第 48 步的粗检);A-seq:SB1 {L.f4(sb1_a)}、SB2 {L.f4(sb2_a)}")
    nd = L.load(L.NDEV)
    a0 = Fr(nd["summary"]["acq1"])
    print(f"  N's Acq1 (metrix/e2/results/n_dev_record.json summary.acq1) {a0} = {L.f4(a0)}; needed to 0.80: {L.f4(L.STOP - a0)} = {L.fr240(L.STOP - a0)}")
    L.cmp("N's a_0 and the rise needed", (str(a0), L.f4(a0), L.f4(L.STOP - a0)), ("11/48", "0.2292", "0.5708"), "protocol S / 11.4")
    L.has("S a_0 row", S, f"N 的 Acq1 = {a0} = {L.f4(a0)}(METRIX-E2 正式运行段 1,`metrix/e2/results/n_dev_record.json`)")
    L.has("S a_0 use", S, f"第一次粗检需上升 {L.f4(L.STOP - a0)} 才到 0.80")
    sbf = fs1[1][-1][2]
    sba = as1[1][-1][2]
    print(f"  SB1 stage-1 end Acq2: F {L.f4(sbf)}, A {L.f4(sba)}; SB1 N Acq2 {L.f4(n2)}")
    L.has("S batch-2 row", S, f"SB1:阶段 1 终点的 Acq2 F {float(sbf):.3f}、A {L.f4(sba)},N {L.f4(n2)}")
    # E2 formal row
    d101, c101 = L.e2_formal("F-stage1-101")
    d202, c202 = L.e2_formal("F-stage1-202")
    v202 = {s: a1 for s, a1, _ in c202}
    L.has("S E2 formal row", S, f"F 阶段 1 种子 101(REACHED,第 66 步 {L.f4(dict((s, a) for s, a, _ in c101)[66])})与 202(第 66 步 {L.f4(v202[66])}、第 69 步 {L.f4(v202[69])},OVERSHOOT → ST23)")
    L.cmp("E2 formal statuses (101, 202)", (d101["stop"]["status"], d202["stop"]["status"], d202["stop"]["reason"]),
          ("REACHED", "NOT_REACHED", "OVERSHOOT"), "protocol S")

    # ---------------------------------------------------------------- 8. ARM_SPACE basis and fine_threshold
    print()
    print("== 8. ARM_SPACE.json acquisition_check ==")
    ac = arm["acquisition_check"]
    L.cmp("fine_threshold", ac["fine_threshold"], {"stage1": "2/5", "stage2": "1/5", "stage3": "1/5"}, "ruling item 2")
    L.cmp("coarse_interval_steps", ac["coarse_interval_steps"], {"stage1": 6, "stage2": 6, "stage3": 6}, "original item 1a")
    L.cmp("fine_interval_steps, stop_level", (ac["fine_interval_steps"], ac["stop_level"]), (1, "4/5"), "original items 1b, 2")
    L.has("basis", ac["basis"], f"largest 6-step rise between coarse checks (SB2) {L.f4(d1)} (stage 1) and {L.f4(d2)} (stage 2): 0.40 + {L.f4(d1)} = {L.f4(t1 + d1)} < 0.80, 0.20 + {L.f4(d2)} = {L.f4(t2 + d2)} < 0.80; SB1 (other data) 12-step rises: stage 1 at most {L.f4(s1max[0])} (0.40 + {L.f4(s1max[0])} = {L.f4(v40)} < 0.80), stage 2 at most {L.f4(s2max[0])} (0.20 + {L.f4(s2max[0])} = {L.f4(t2 + s2max[0])} < 0.80); per-step rises (SB2) at most {L.fr240(max(D1))}; first per-step values >= 0.80 in SB2 {L.f4(lo)}-{L.f4(hi)}", "ARM_SPACE acquisition_check.basis")
    L.has("T in 6.2", S, "**T:阶段 1 为 2/5 = 0.40(a ≥ 96/240);阶段 2、3 为 1/5 = 0.20(a ≥ 48/240)**")
    L.cmp("T as multiples of 1/240", (int(L.T[1] * 240), int(L.T[2] * 240)), (96, 48), "protocol 6.2")

    # ---------------------------------------------------------------- 9. the same numbers elsewhere in the protocol / JSON
    print()
    print("== 9. the same T, S_max and check steps elsewhere (Non-claims, 5.2 text, 8, 15, 17; ARM_SPACE references.Z) ==")
    last = {k: (v // 6) * 6 for k, v in L.SMAX.items()}
    print(f"  last coarse step <= S_max: {last}; S_max not multiples of 6: {sorted({v for v in L.SMAX.values() if v % 6})}")
    L.cmp("S_max values that are not multiples of 6 and their last coarse step", sorted({(v, (v // 6) * 6) for v in L.SMAX.values() if v % 6}), [(160, 156), (200, 198)], "protocol 5.2")
    L.has("5.2 text", S, "160、200 不是 6 的倍数,粗检区内最后一次粗检在第 156、198 步")
    L.has("Non-claims", S, "目标批的 a ≥ T(阶段 1 为 0.40,阶段 2、3 为 0.20)之后每步逐步检查")
    L.has("15", S, "转逐步的门槛 T 阶段 1 为 0.40(96/240)、阶段 2、3 为 0.20(48/240)")
    L.has("15 S_max", S, "S_max:阶段 1 为 160(F 与 A),阶段 2 为 F-seq 120、F-rep4 200、F-rep1 150、A-seq 120,F-cons 的阶段 3 为 60")
    L.has("15 Z", S, "Z 的 30 步(第 6、12、18 步粗检)")
    L.has("17", S, "转逐步的门槛 T 阶段 1 为 0.40、阶段 2、3 为 0.20")
    L.has("17 caps", S, "步数上限 160 / 120 / 120 / 150 / 200 / 60")
    L.has("17 Z, H", S, "Z 的检查步 6、12、18;E1 覆盖逐步检查;预检分别实测两种检查;算力按 U1 重算,H = 12.0 小时")
    L.has("8 Z", S, "在第 6、12、18 步(与第 6.2 节的粗检步一致)各做一次粗检")
    L.cmp("ARM_SPACE references.Z.checks", arm["references"]["Z"]["checks"], [6, 12, 18], "protocol 8")
    pl = sb2["plan"]
    seeds = sorted({(r["stage"], r["seed"]) for r in runs})
    L.cmp("SB2 plan: coarse, switch, steps after 0.80, device, F-stage1 seeds, other seeds",
          (pl["coarse"], pl["switch"], pl["steps_after_first_level"], sb2["device"]["name"],
           sorted(sd for st, sd in seeds if st == "F-stage1"), sorted({sd for st, sd in seeds if st != "F-stage1"})),
          (6, "7/10", 12, "NVIDIA A100 80GB PCIe", [707, 808, 909], [707]), "protocol S row SB2")
    L.has("S row SB2", S, "种子 707(各阶段各一个运行)、808 与 909(F 阶段 1);A100 80GB PCIe;从第 6 步起每 6 步粗检(480 问,两批交错成批),目标批 a ≥ 0.70 之后每步只对目标批的 240 问打分,第一次 a ≥ 0.80 之后再训练 12 步")
    sp = sb1["plan"]
    L.cmp("SB1 plan: coarse, fine, post steps, seeds", (sp["coarse"], sp["fine"], sp["post_steps"], sorted({a["seed"] for a in L.load(L.SB1)["arms"]})),
          (12, 6, 60, [707]), "protocol S row SB1")
    L.has("S row SB1", S, "种子 707;a < 0.50 时每 12 步、之后每 6 步检查;到达后另训练 60 步")
    steps101 = [s_ for s_, _, _ in c101]
    steps202 = [s_ for s_, _, _ in c202]
    L.cmp("E2 formal check steps: every 12, then every 3 from q0", (steps101[:3], d101["stop"]["q0"], all(b - a == 3 for a, b in zip(steps101[2:], steps101[3:])),
                                                                     steps202[:4], d202["stop"]["q0"], all(b - a == 3 for a, b in zip(steps202[3:], steps202[4:]))),
          ([12, 24, 36], 36, True, [12, 24, 36, 48], 48, True), "protocol S row METRIX-E2 (每 12 步检查,a ≥ 0.50 之后每 3 步)")


if __name__ == "__main__":
    L.run_main(main)
