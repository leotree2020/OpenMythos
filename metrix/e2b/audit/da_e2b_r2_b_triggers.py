"""data-auditor, METRIX-E2B staged tree round 2, R2: original-message item 5 (protocol 11.4; ARM_SPACE.json
stop_codes.trigger_estimates) recomputed with my own code from sb2_result.json, sb1_result.json, the METRIX-E2 run
records (F-stage1-101/202, Z-101), the METRIX-E2 GPU trial record (redo_01) and v1b gate0_record.json values.G0.8.

Rules used (from the staged protocol 6.2 / 6.3, written here independently):
  coarse zone: a coarse check every 6 steps while a_0 and every earlier coarse value are < T;
  COARSE_JUMP needs a coarse value >= 4/5 right after a value < T, i.e. a 6-step rise >= 192/240 - (240T - 1)/240;
  T = 2/5 (stage 1), 1/5 (stages 2, 3), exact.
Zero triggers in n independent runs: one-sided 95% upper bound 1 - 0.05^(1/n).

Run: python3 -I -B /home/user/OpenMythos/metrix/e2b/audit/da_e2b_r2_b_triggers.py
"""
import json
import sys
from fractions import Fraction as Fr

sys.path.insert(0, "/home/user/OpenMythos/metrix/e2b/audit")
import da_e2b_r2_lib as L  # noqa: E402


def coarse_zone_intervals(seq, t):
    """Intervals (s0, x0, s1, x1, rise) between consecutive entries of seq = [(0, a0), (6, x6), ...] that start in the
    coarse zone: x0 < t and every earlier entry < t (the zone ends at the first entry >= t)."""
    out = []
    for i in range(len(seq) - 1):
        if any(x >= t for _, x in seq[:i + 1]):
            break
        (s0, x0), (s1, x1) = seq[i], seq[i + 1]
        out.append((s0, x0, s1, x1, x1 - x0))
    return out


def ub(n):
    return 1 - 0.05 ** (1 / n)


def main():
    L.header("R2 (data-auditor, E2B r2): original message item 5 / protocol 11.4 / ARM_SPACE stop_codes.trigger_estimates")
    prot = L.tree_text("metrix/e2b/METRIX_E2B_PROTOCOL.md").decode()
    arm = json.loads(L.tree_text("metrix/e2b/ARM_SPACE.json"))
    te = arm["stop_codes"]["trigger_estimates"]
    exe = L.exec_stdout()
    sb2, runs = L.sb2_runs()
    sb1, arms, n1, n2 = L.sb1_arms()

    # thresholds
    need = {}
    for st in (1, 2):
        t = L.T[st]
        below = t * 240 - 1
        need[st] = L.STOP - below / 240
        print(f"stage {st}: T = {t} = {int(t * 240)}/240; a coarse value < T is <= {int(below)}/240; COARSE_JUMP needs a 6-step rise >= {L.fr240(need[st])} = {L.f4(need[st])}")
    L.cmp("needed rises (stage 1, stage 2)", (L.fr240(need[1]), L.f4(need[1]), L.fr240(need[2]), L.f4(need[2])),
          ("97/240", "0.4042", "145/240", "0.6042"), "protocol 11.4")
    print()

    # ---------------------------------------------------------------- SB2 6-step rises from below T
    print("== SB2 coarse-zone 6-step rises from below T (a_0 -> step 6 included) ==")
    pools = {1: [], 2: [], "F-seq": []}
    for r in runs:
        st = L.STAGE_NO[r["stage"]]
        if st == 3:
            print(f"  {r['run']}: stage 3, a0 {L.f4(r['a0'])} >= T {L.T[3]}: per-step from step 1, no coarse zone")
            continue
        seq = [(0, r["a0"])] + L.sb2_coarse(r)
        iv = coarse_zone_intervals(seq, L.T[st])
        pools[st] += [(d, r["run"], s0, s1, x0, x1) for s0, x0, s1, x1, d in iv]
        if r["stage"] == "F-seq.stage2":
            pools["F-seq"] += [(d, r["run"], s0, s1, x0, x1) for s0, x0, s1, x1, d in iv]
        print(f"  {r['run']:<14} stage {st}: {len(iv)} intervals: " + " ".join(f"{s0}->{s1}:{float(d):+.4f}" for s0, x0, s1, x1, d in iv))
    res = {}
    for k in (1, 2, "F-seq"):
        m = max(pools[k])
        res[k] = (len(pools[k]), m)
        st = 1 if k == 1 else 2
        print(f"  {str(k):<6}: {len(pools[k])} intervals, largest {L.f4(m[0])} = {L.fr240(m[0])} ({m[1]} {m[2]} -> {m[3]}: {L.f4(m[4])} -> {L.f4(m[5])}); needed / largest = {float(need[st] / m[0]):.4f}")
    L.cmp("stage 1: n, max, run, steps, needed/max", (res[1][0], L.f4(res[1][1][0]), res[1][1][1], res[1][1][2], res[1][1][3], f"{float(need[1] / res[1][1][0]):.2f}"),
          (19, "0.1000", "F-stage1-909", 24, 30, "4.04"), "protocol 11.4 ST23")
    L.cmp("stage 2: n, max, run, steps, needed/max", (res[2][0], L.f4(res[2][1][0]), res[2][1][1], res[2][1][2], res[2][1][3], f"{float(need[2] / res[2][1][0]):.2f}"),
          (21, "0.3125", "A-seq-707", 24, 30, "1.93"), "protocol 11.4 ST26")
    L.cmp("F-seq own: n, max, needed/max", (res["F-seq"][0], L.f4(res["F-seq"][1][0]), f"{float(need[2] / res['F-seq'][1][0]):.2f}"),
          (5, "0.1083", "5.58"), "protocol 11.4 ST26")

    # ---------------------------------------------------------------- 12-step rises from below T (intermediate 6-step value unrecorded)
    print()
    print("== 12-step rises from below T in the coarse zone where the 6-step value between is not recorded ==")
    print("   (METRIX-E2 formal: checks at 12, 24, 36 before a >= 0.50; SB1: every 12 steps before a >= 0.50)")
    sup = {1: [], 2: []}
    for nm in ("F-stage1-101", "F-stage1-202"):
        d, cs = L.e2_formal(nm)
        seq = [(0, Fr(d["start"]["a0"]))] + [(s, a1) for s, a1, _ in cs if s % 12 == 0 and s <= 36]
        iv = coarse_zone_intervals(seq, L.T[1])
        sup[1] += [(dd, "E2 formal " + nm, s0, s1) for s0, x0, s1, x1, dd in iv if s1 - s0 == 12]
        print(f"  E2 formal {nm:<13} stage 1: " + " ".join(f"{s0}->{s1}:{L.f4(x0)}->{L.f4(x1)}({float(dd):+.4f})" for s0, x0, s1, x1, dd in iv))
    for name in ("F-seq", "A-seq", "F-replay"):
        c1 = arms[name]["checks"][1]
        c2 = arms[name]["checks"][2]
        for st, seq in ((1, [(0, n1)] + [(s, a1) for s, a1, _ in c1]), (2, [(0, c1[-1][2])] + [(s, a2) for s, _, a2 in c2])):
            if name == "F-replay" and st == 1:
                continue      # the same training as SB1 F-seq stage 1
            iv = [x for x in coarse_zone_intervals(seq, L.T[st]) if x[2] - x[0] == 12]
            fam = "SB1 " + ("F" if name == "F-seq" and st == 1 else name)
            sup[st] += [(dd, fam, s0, s1) for s0, x0, s1, x1, dd in iv]
            print(f"  SB1 {name:<9} stage {st}: " + " ".join(f"{s0}->{s1}:{L.f4(x0)}->{L.f4(x1)}({float(dd):+.4f})" for s0, x0, s1, x1, dd in iv))
    m1 = max(sup[1])
    sb1a = max(x for x in sup[1] if x[1] == "SB1 A-seq")
    fseq2 = max(x for x in sup[2] if x[1] == "SB1 F-seq")
    print(f"  stage 1 largest 12-step from below T: {L.f4(m1[0])} ({m1[1]} {m1[2]} -> {m1[3]}); needed / it = {float(need[1] / m1[0]):.4f}; SB1 A {L.f4(sb1a[0])}")
    print(f"  stage 2 F-seq (SB1) largest 12-step from below T: {L.f4(fseq2[0])} ({fseq2[2]} -> {fseq2[3]}); needed / it = {float(need[2] / fseq2[0]):.4f}")
    L.cmp("stage-1 12-step: max, source, steps, needed/max, SB1 A", (L.f4(m1[0]), m1[1], m1[2], m1[3], f"{float(need[1] / m1[0]):.2f}", L.f4(sb1a[0])),
          ("0.1958", "E2 formal F-stage1-101", 24, 36, "2.06", "0.1583"), "protocol 11.4 ST23")
    L.cmp("F-seq 12-step (SB1): max, needed/max", (L.f4(fseq2[0]), f"{float(need[2] / fseq2[0]):.2f}"), ("0.4542", "1.33"), "protocol 11.4 ST26")
    nd = L.load(L.NDEV)
    a0 = Fr(nd["summary"]["acq1"])
    a0s2 = [r["a0"] for r in runs if L.STAGE_NO[r["stage"]] == 2]
    print(f"  first coarse check from a_0: stage 1 a_0 {a0} = {L.f4(a0)} needs +{L.f4(L.STOP - a0)}; stage 2 a_0 (SB2) {sorted(set(str(x) for x in a0s2))}, F-seq {L.f4(min(a0s2))} needs +{L.f4(L.STOP - min(a0s2))}")

    # ---------------------------------------------------------------- NEVER
    print()
    print("== NEVER: first step with a >= 0.80 against S_max ==")
    first_e2 = {}
    for r in runs:
        m = L.sb2_target_by_step(r)
        first_e2.setdefault(r["stage"], []).append(min(s for s, a in m.items() if a >= L.STOP))
    for nm in ("F-stage1-101", "F-stage1-202"):
        d, cs = L.e2_formal(nm)
        first_e2["F-stage1"].append(min(s for s, a1, _ in cs if a1 >= L.STOP))
    f1 = max(first_e2["F-stage1"] + first_e2["A-stage1"])
    fs = max(first_e2["F-seq.stage2"])
    sb1_f1 = next(s for s, a1, _ in arms["F-seq"]["checks"][1] if a1 >= L.STOP)
    sb1_fs = next(s for s, _, a2 in arms["F-seq"]["checks"][2] if a2 >= L.STOP)
    n_runs1 = len(first_e2["F-stage1"]) + len(first_e2["A-stage1"])
    print(f"  stage 1: E2-data runs {n_runs1} (F {len(first_e2['F-stage1'])}, A {len(first_e2['A-stage1'])}); largest {f1}; 160/{f1} = {160 / f1:.4f}; SB1 F {sb1_f1}: 160/{sb1_f1} = {160 / sb1_f1:.4f}")
    print(f"  F-seq:   largest {fs}; 120/{fs} = {120 / fs:.4f}; SB1 {sb1_fs}: 120/{sb1_fs} = {120 / sb1_fs:.4f}")
    L.cmp("NEVER ST23: largest, ratio, SB1, ratio", (f1, f"{160 / f1:.2f}", sb1_f1, f"{160 / sb1_f1:.2f}"), (75, "2.13", 78, "2.05"), "protocol 11.4 ST23")
    L.cmp("NEVER ST26: largest, ratio, SB1, ratio", (fs, f"{120 / fs:.2f}", sb1_fs, f"{120 / sb1_fs:.2f}"), (48, "2.50", 54, "2.22"), "protocol 11.4 ST26")
    L.cmp("stage-1 runs on the E2 data (F, A)", (len(first_e2["F-stage1"]), len(first_e2["A-stage1"])), (5, 1), "protocol 11.4 (F 5 runs: SB2 3, E2 formal 2)")

    # ---------------------------------------------------------------- ST25
    print()
    print("== ST25: F-seq forgetting (Acq1 at the stage-1 end check minus Acq1 at the F-seq first a >= 0.80) ==")
    fs1 = arms["F-seq"]["checks"]
    sb1_fg = fs1[1][-1][1] - next(a1 for s, a1, a2 in fs1[2] if a2 >= L.STOP)
    rn = {r["run"]: r for r in runs}
    end1 = next(c["acq1"] for c in rn["F-stage1-707"]["checks"] if c["step"] == 75 and c["kind"] == "check_target")
    fseq_first = min(s for s, a in L.sb2_target_by_step(rn["F-seq-707"]).items() if a >= L.STOP)
    fseq_acq1 = next(c["acq1"] for c in rn["F-seq-707"]["checks"] if c["step"] == fseq_first and c["kind"] == "check_full")
    sb2_fg = end1 - fseq_acq1
    small = min(sb1_fg, sb2_fg)
    print(f"  SB1 {L.f4(sb1_fg)}; SB2 {L.f4(end1)} - {L.f4(fseq_acq1)} (F-seq-707 step {fseq_first}) = {L.f4(sb2_fg)}; smallest {L.f4(small)}; 0.10 / smallest = {float(Fr(1, 10) / small):.4f}")
    L.cmp("ST25: SB1, SB2, n, 0.10/smallest", (L.f4(sb1_fg), L.f4(sb2_fg), 2, f"{float(Fr(1, 10) / small):.2f}"), ("0.2167", "0.1750", 2, "0.57"), "protocol 11.4 ST25")

    # ---------------------------------------------------------------- ST24
    print()
    print("== ST24: same-path comparisons ==")
    z, _ = L.e2_formal("Z-101")
    zi = z["z"]["i"]
    zii = z["z"]["ii"]
    pq = [sum(1 for q in c["z_compare"]["per_question"] if not q["equal"]) for c in z["checks"]]
    nq = [len(c["z_compare"]["per_question"]) for c in z["checks"]]
    print(f"  E2 formal Z-101: (i) holds {zi['holds']} tensors {zi['tensors']} unequal {len(zi['unequal'])}; (ii) steps {[e['step'] for e in zii]} "
          f"max|diff| {[e['max_abs_diff'] for e in zii]} unequal {[e['unequal'] for e in zii]} questions {[e['questions'] for e in zii]}; "
          f"per_question entries {nq}, not equal {pq}")
    tr = L.load(L.TRIAL)["equality"]["Z"]
    print(f"  E2 GPU trial (redo_01) Z: holds {tr['holds']}; (i) {tr['i']}; (ii) {tr['ii']}")
    g08 = L.load(L.GATE0_V1B)["values"]["G0.8"]["checkpoints"]
    print("  v1b G0.8: " + "; ".join(f"{k}: max_score_diff {v['max_score_diff']} max_nll_diff {v['max_nll_diff']} max_d2_diff {v['max_d2_diff']}" for k, v in sorted(g08.items())))
    ncmp = len(zii) + len(tr["ii"]) + len(g08)
    trig = sum(1 for e in zii if e["unequal"] or e["max_abs_diff"] != 0) + sum(1 for e in tr["ii"] if e["unequal"]) + \
        sum(1 for v in g08.values() if v["max_score_diff"] != 0)
    print(f"  comparisons {ncmp}, triggers {trig}")
    L.cmp("ST24: comparisons, triggers, Z-101 checks x questions, trial checks", (ncmp, trig, len(zii), zii[0]["questions"], len(tr["ii"])),
          (8, 0, 3, 480, 2), "protocol 11.4 ST24")

    # ---------------------------------------------------------------- upper bounds
    print()
    print("== zero triggers in n runs: 1 - 0.05^(1/n) ==")
    for n in (1, 2, 3, 4, 5, 6, 8, 58, 59):
        print(f"  n {n:>2}: {ub(n):.4f}")
    n59 = next(n for n in range(1, 1000) if ub(n) <= 0.05)
    L.cmp("bounds n = 1, 2, 3, 5, 6 (2 decimals); smallest n with bound <= 0.05",
          (tuple(f"{ub(n):.2f}" for n in (1, 2, 3, 5, 6)), n59), (("0.95", "0.78", "0.63", "0.45", "0.39"), 59), "protocol 11.4")

    # ---------------------------------------------------------------- strings in the protocol, ARM_SPACE and the Executor stdout
    print()
    print("== the numbers above, searched verbatim ==")
    P = prot
    L.has("method", P, f"n = 1、2、3、5、6 时为 {ub(1):.2f}、{ub(2):.2f}、{ub(3):.2f}、{ub(5):.2f}、{ub(6):.2f};要得到 ≤ 5% 的上界需要 n ≥ {n59}")
    r1, r2, rf = res[1][1], res[2][1], res["F-seq"][1]
    L.has("ST23 condition", P, f"(a) COARSE_JUMP:粗检区内(a_0 与此前各次粗检都 < 0.40)一次 6 步上升 ≥ {L.fr240(need[1])} = {L.f4(need[1])}(从 ≤ 95/240 到 ≥ 192/240);(b) NEVER:160 步内没有 a ≥ 0.80")
    L.has("ST23 measured", P, f"(a) SB2 阶段 1 从 < T 起的 6 步上升(含 a_0 到第 6 步){res[1][0]} 个,最大 {L.f4(r1[0])}({r1[1]} 第 {r1[2]} → {r1[3]} 步);两个 6 步之和的上界(12 步上升,从 < T 起):E2 正式 F-stage1-101 {L.f4(m1[0])}(第 {m1[2]} → {m1[3]} 步)、SB1 A {L.f4(sb1a[0])};第一次粗检从 a_0 = {L.f4(a0)} 起需上升 {L.f4(L.STOP - a0)}。(b) 第一次检查到 a ≥ 0.80 的步数最大 {f1}(同一份数据,{n_runs1} 个运行);SB1 {sb1_f1}")
    L.has("ST23 estimate", P, f"样本:F 阶段 1 在同一份数据上 5 个运行(SB2 3、E2 正式 2),另一份数据 1 个(SB1),0 次触发,不能给出 ≤ 5% 的上界(n = 6 时 {ub(6):.2f})。触发所需的量:(a) 为实测 6 步最大值的 {float(need[1] / r1[0]):.2f} 倍、12 步最大值的 {float(need[1] / m1[0]):.2f} 倍;(b) 为 {160 / f1:.2f} 倍(SB1 {160 / sb1_f1:.2f} 倍)")
    L.has("ST24 measured", P, f"同一打分路径的比较:E2 正式 Z-101 {len(zii)} 次检查 × {zii[0]['questions']} 问,最大差 0.0;E2 试跑 Z {len(tr['ii'])} 次检查,0 不等;v1b G0.8 {len(g08)} 个 checkpoint,最大差 0.0")
    L.has("ST24 estimate", P, f"样本 {ncmp} 次比较,0 次触发,不能给出上界(门槛为 0,倍数不适用)")
    L.has("ST25 measured", P, f"F-seq:SB1 {L.f4(sb1_fg)}(v1b 数据,第 54 步)、SB2 {L.f4(sb2_fg)}(第 48 步的粗检;本协议下 SB2 的 s\\* 在第 31–48 步之间,更早到达时遗忘可能更小),n = 2;补充(A-seq,不属 ST25):SB1 0.2458、SB2 0.4125")
    L.has("ST25 estimate", P, f"样本 2 个,0 次触发,不能给出上界(n = 2 时 {ub(2):.2f})。触发需要平均遗忘量低于实测最小值 {L.f4(small)} 的 {float(Fr(1, 10) / small):.2f} 倍")
    L.has("ST26 condition", P, f"(a) COARSE_JUMP:阶段 2 粗检区内(a_0 与此前各次粗检都 < 0.20)一次 6 步上升 ≥ {L.fr240(need[2])} = {L.f4(need[2])}(从 ≤ 47/240 到 ≥ 192/240);(b) NEVER:120 步内没有 Acq2 ≥ 0.80")
    L.has("ST26 measured", P, f"(a) SB2 阶段 2 从 < T 起的 6 步上升 {res[2][0]} 个,最大 {L.f4(r2[0])}({r2[1]} 第 {r2[2]} → {r2[3]} 步);F-seq 自己 {res['F-seq'][0]} 个,最大 {L.f4(rf[0])};两个 6 步之和的上界(SB1 12 步上升,从 < T 起)F-seq {L.f4(fseq2[0])};(b) 第一次检查到 a ≥ 0.80 的步数最大 {fs}(同一份数据);SB1 {sb1_fs}")
    L.has("ST26 estimate", P, f"样本 2 个(F-seq:SB2、SB1),0 次触发,不能给出上界。触发所需的量:(a) 为实测 6 步最大值的 {float(need[2] / r2[0]):.2f} 倍(F-seq 自己的 {float(need[2] / rf[0]):.2f} 倍)、SB1 12 步上升的 {float(need[2] / fseq2[0]):.2f} 倍;(b) 为 {120 / fs:.2f} 倍(SB1 {120 / sb1_fs:.2f} 倍)")
    J = "ARM_SPACE trigger_estimates"
    L.has("JSON method", te["method"], f"<= 5% needs n >= {n59}", J)
    L.has("JSON ST23", te["ST23"], f"COARSE_JUMP needs a 6-step rise >= {L.fr240(need[1])} from below T = 0.40 (measured at most {L.f4(r1[0])}, SB2, {res[1][0]} intervals; 12-step at most {L.f4(m1[0])}): {float(need[1] / r1[0]):.2f} x; NEVER needs no a >= 0.80 in 160 steps (largest first step {f1} on the E2 data, {sb1_f1} SB1): {160 / f1:.2f} x; n = 6 runs, 0 triggers, no upper bound <= 5% ({ub(6):.2f})", J)
    L.has("JSON ST24", te["ST24"], f"{ncmp} same-path comparisons (E2 formal Z-101, E2 trial Z, v1b G0.8), 0 triggers", J)
    L.has("JSON ST25", te["ST25"], f"F-seq forgetting SB1 {L.f4(sb1_fg)}, SB2 {L.f4(sb2_fg)} (n = 2), 0 triggers, no upper bound; a mean < 0.10 is {float(Fr(1, 10) / small):.2f} x the smallest", J)
    L.has("JSON ST26", te["ST26"], f"COARSE_JUMP needs a 6-step rise >= {L.fr240(need[2])} from below T = 0.20 (measured at most {L.f4(r2[0])}, SB2 A-seq; F-seq {L.f4(rf[0])}; SB1 12-step {L.f4(fseq2[0])}): {float(need[2] / r2[0]):.2f} x; NEVER needs no Acq2 >= 0.80 in 120 steps (largest {fs}, SB1 {sb1_fs}): {120 / fs:.2f} x; n = 2, 0 triggers, no upper bound", J)
    E = "Executor stdout"
    L.has("stdout stage 1", exe, f"SB2 stage 1: {res[1][0]} intervals starting below T (a0 to step 6 included), largest rise {L.f4(r1[0])} ({r1[1]}, {r1[2]} -> {r1[3]}: {L.f4(r1[4])} -> {L.f4(r1[5])}); needed / largest = {float(need[1] / r1[0]):.2f}", E)
    L.has("stdout stage 2", exe, f"SB2 stage 2: {res[2][0]} intervals starting below T (a0 to step 6 included), largest rise {L.f4(r2[0])} ({r2[1]}, {r2[2]} -> {r2[3]}: {L.f4(r2[4])} -> {L.f4(r2[5])}); needed / largest = {float(need[2] / r2[0]):.2f}", E)
    L.has("stdout F-seq", exe, f"SB2 F-seq only: {res['F-seq'][0]} intervals, largest rise from below T {L.f4(rf[0])} ({rf[2]} -> {rf[3]}) -> needed / largest = {float(need[2] / rf[0]):.2f}", E)
    L.has("stdout NEVER", exe, f"stage 1  S_max 160; largest first step on the E2 data {f1} ({160 / f1:.2f} x), with SB1 {sb1_f1} ({160 / sb1_f1:.2f} x)", E)
    L.has("stdout n >= 59", exe, f"an upper bound <= 0.05 needs n >= {n59}", E)

    # ---------------------------------------------------------------- round 2: the rewritten ST24 cell (code-reviewer r1 MAJOR-2)
    print()
    print("== round 2: the rewritten last cell of the ST24 row, against protocol 6.1 / 12 (segment T, segment 1 step 2) and the E2 trial record ==")
    row = next(l_ for l_ in P.split("\n") if l_.startswith("| ST24(Z 的条件不满足) |"))
    cells = [c_.strip() for c_ in row.strip().strip("|").split(" | ")]
    print(f"  ST24 row: {len(cells)} cells; last cell: «{cells[-1]}»")
    L.cmp("ST24 row has 4 cells", len(cells), 4, "protocol 11.4 table")
    L.has("ST24 estimate keeps the sample sentence", cells[-1], f"样本 {ncmp} 次比较,0 次触发,不能给出上界(门槛为 0,倍数不适用)。", "ST24 last cell")
    old_claim = "两批各自成组的打分在 GPU 上的相等性由段 T 的 Z 部分(第 6、12 步)先行核对"
    print(f"  round-1 wording still in the protocol: {P.count(old_claim)} occurrence(s)")
    L.cmp("round-1 ST24 wording absent from the protocol", P.count(old_claim), 0, "round-2 fix")
    segT = next(l_ for l_ in P.split("\n") if l_.startswith("- **段 T(GPU 试跑"))
    seg1 = next(l_ for l_ in P.split("\n") if l_.startswith("- **段 1**(第 1–3 步)"))
    pre = seg1[seg1.index("2. 预检"):seg1.index("3. N 的完整")]
    s61 = P[P.index("### 6.1 Acq1 与 Acq2"):P.index("### 6.2 ")]
    claims = [
        ("Z part of segment T checks at steps 6 and 12 only (coarse)", "段 T 的 Z 部分(第 6、12 步的粗检)", "Z 只在第 6、12 步粗检", segT),
        ("F stage 1 in segment T trains 12 steps, checks at 6 and 12", "试跑中 F 阶段 1 的终点是第 12 步的粗检", "F 阶段 1 训练 12 步(第 6、12 步检查;第 12 步强制保存 + 完整 DEV 评测)", segT),
        ("the checks at 6 and 12 in the trained parts are coarse checks, two groups", "(两批各一组,第 12 节段 T)", "都在第 6、12 步粗检(两批各一组)", segT),
        ("forced per-step checks only at steps 7-11 (not at the end step 12)", "所以比较的是粗检对粗检", "并在第 7–11 步强制做目标批的逐步检查", segT),
        ("end-point check = s* per-step check + other-batch scoring (6.1)", "阶段 1 终点由 s\\* 的逐步检查与另一批的打分组成时", "s\\* 的逐步检查与这次打分合成该阶段的**终点检查**", s61),
    ]
    for lab, in_cell, in_src, src in claims:
        L.has(f"ST24 cell: {lab}", cells[-1], in_cell, "ST24 last cell")
        L.has(f"source text: {lab}", src, in_src, "protocol 6.1 / 12")
    n_other_T, n_other_pre = segT.count("另一批"), pre.count("另一批")
    print(f"  '另一批' in segment T text: {n_other_T}; in segment 1 step 2 (preflight) text: {n_other_pre} (ST24 cell: 另一批的打分在试跑与预检中都不执行)")
    L.has("ST24 cell: other-batch scoring not run in trial / preflight", cells[-1], "另一批的打分在试跑与预检中都不执行", "ST24 last cell")
    L.cmp("other-batch scoring named in segment T / preflight text", (n_other_T, n_other_pre), (0, 0), "protocol 12 (consistent with the ST24 cell)")
    L.has("ST24 cell: first GPU comparison with an s* end point is segment 2 (ST24)", cells[-1], "在 GPU 上第一次比较是段 2 的正式运行(不等即 ST24)", "ST24 last cell")
    L.has("segment 2 runs F stage 1 then Z per seed", P, "每个种子先阶段 1(ST23),再 Z(ST24)", "protocol 12 segment 2")
    trial = L.load(L.TRIAL)
    zsteps = [e["step"] for e in trial["equality"]["Z"]["ii"]]
    fsteps = [c_["step"] for c_ in trial["runs"]["trial-F-stage1"]["checks"]]
    print(f"  E2 trial record (redo_01): Z comparison steps {zsteps}; trial-F-stage1 check steps {fsteps} (end step {trial['runs']['trial-F-stage1']['steps_run']})")
    L.cmp("E2 trial: Z compared at 6, 12; F stage 1 checked at 6, 12, trained 12", (zsteps, fsteps, trial["runs"]["trial-F-stage1"]["steps_run"]), ([6, 12], [6, 12], 12), "ST24 cell (段 T 第 6、12 步)")
    ch = L.tree_text("metrix/e2b/reports/E2B_CHANGES.md").decode()
    print(f"  E2B_CHANGES.md: new ST24 row present {ch.count(row)} time(s); round-1 wording present {ch.count(old_claim)} time(s)")
    L.cmp("E2B_CHANGES.md carries the new ST24 row (part 1, 1.40) and not the old wording", (ch.count(row) >= 1, ch.count(old_claim)), (True, 0), "E2B_CHANGES.md")
    L.has("ARM_SPACE trigger_estimates.ST24 (unchanged; no segment-T claim)", te["ST24"], "no tolerance; 8 same-path comparisons (E2 formal Z-101, E2 trial Z, v1b G0.8), 0 triggers, no upper bound; per-batch groups make both sides the same computation", J)


if __name__ == "__main__":
    L.run_main(main)
