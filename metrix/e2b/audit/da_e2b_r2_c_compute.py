"""data-auditor, METRIX-E2B staged tree round 2, R3: original-message item 7 / ruling items 1-4 (protocol 13, 15,
header, 11.2 ST7 / ST11; ARM_SPACE.json compute and gpu), recomputed with my own code.

Constants: t_coarse = max of the SB2 coarse checks, t_fine = mean of the SB2 target-batch checks (sb2_result.json,
SANDBOX, the measured basis); the others = metrix/e2/results/preflight_record.json preflight.measured_seconds.
kappa = RAG / plain input tokens of ARM_SPACE references.RAG.authoring_retrieval_dev (also equal to the E2 frozen value).
Counts (my reading of protocol 5, 6, 7, 8, 9, 12, 13): every training run trains to S_max with a per-step check at
every step from step 1 (U1) and one other-batch scoring; Z 30 F steps and 3 coarse checks per seed; loads, reloads,
saves and evaluations per segment as listed in build_plan() below.
H: smallest multiple of 0.5 h with upper <= 0.875 H, also with both check times x 1.15.
Expected: the new rule replayed on the SB2 records (F stage 1: seeds 707, 808, 909; other stages one SB2 run x 3).

Run: python3 -I -B /home/user/OpenMythos/metrix/e2b/audit/da_e2b_r2_c_compute.py
"""
import json
import math
import statistics
import sys
from fractions import Fraction as Fr

sys.path.insert(0, "/home/user/OpenMythos/metrix/e2b/audit")
import da_e2b_r2_lib as L  # noqa: E402

SEEDS = 3
KEYS = ["G", "load", "reload", "save", "F", "A", "coarse", "fine", "ev", "rag_dev", "test", "rag_test"]
SEGS = ["1", "2", "3", "4", "5", "6", "7", "8", "TEST"]


def zero():
    return {k: 0 for k in KEYS}


def build_plan(steps, coarse, fine):
    """Per-segment counts. steps[stage] = training steps per seed (list of 3, one per seed), coarse[stage] / fine[stage]
    = check counts per seed (lists); fine includes the other-batch scoring."""
    seg = {s: zero() for s in SEGS}
    s1 = seg["1"]
    s1["G"] += 1; s1["load"] += 1; s1["ev"] += 1; s1["rag_dev"] += 1           # preflight; N load + full DEV; RAG DEV
    s2 = seg["2"]
    for i in range(SEEDS):                                                       # F stage 1: fresh load, train, save, eval
        s2["load"] += 1; s2["F"] += steps["F-stage1"][i]; s2["coarse"] += coarse["F-stage1"][i]; s2["fine"] += fine["F-stage1"][i]
        s2["save"] += 1; s2["ev"] += 1
        s2["reload"] += 1; s2["F"] += 30; s2["coarse"] += 3                       # Z: reload, 30 steps lr 0, checks 6/12/18
    for sg, st in (("3", "F-seq.stage2"), ("4", "F-rep4.stage2"), ("5", "F-rep1.stage2"), ("6", "F-cons.stage3")):
        for i in range(SEEDS):
            x = seg[sg]
            x["reload"] += 1; x["F"] += steps[st][i]; x["coarse"] += coarse[st][i]; x["fine"] += fine[st][i]
            x["save"] += 1; x["ev"] += 1
    s7 = seg["7"]
    for i in range(SEEDS):                                                       # A-seq: model + 2 base copies, 2 stages
        s7["load"] += 3
        for st in ("A-stage1", "A-seq.stage2"):
            s7["A"] += steps[st][i]; s7["coarse"] += coarse[st][i]; s7["fine"] += fine[st][i]; s7["save"] += 1; s7["ev"] += 1
        s7["reload"] += 1
    t = seg["TEST"]
    t["load"] += 1; t["reload"] += 21; t["test"] += 22; t["rag_test"] += 1     # N + 21 checkpoints; RAG TEST
    return seg


def seconds(cnt, c, fc=1.0, ff=1.0):
    k = c["kappa"]
    return (cnt["G"] * c["G"] + cnt["load"] * c["t_load"] + cnt["reload"] * c["t_reload"] + cnt["save"] * c["t_save"]
            + cnt["F"] * c["t_F"] + cnt["A"] * c["t_A"] + cnt["coarse"] * c["t_coarse"] * fc + cnt["fine"] * c["t_fine"] * ff
            + cnt["ev"] * c["t_ev"] + cnt["rag_dev"] * k * c["t_ev"] + cnt["test"] * 1.26 * c["t_ev"]
            + cnt["rag_test"] * 1.5 * k * c["t_ev"])


def total(seg):
    t = zero()
    for x in seg.values():
        for k in KEYS:
            t[k] += x[k]
    return t


def H_of(up, up115):
    h = 0.5
    while not (up <= 0.875 * h + 1e-12 and up115 <= 0.875 * h + 1e-12):
        h += 0.5
    return h


def main():
    L.header("R3 (data-auditor, E2B r2): original message item 7 / ruling items 1-4 / protocol 13, 15 / ARM_SPACE compute, gpu")
    prot = L.tree_text("metrix/e2b/METRIX_E2B_PROTOCOL.md").decode()
    arm = json.loads(L.tree_text("metrix/e2b/ARM_SPACE.json"))
    exe = L.exec_stdout()
    sb2, runs = L.sb2_runs()

    # ---------------------------------------------------------------- constants
    print("== constants (seconds) ==")
    pf = L.load(L.PREFLIGHT)["preflight"]["measured_seconds"]
    secs = {"check_full": [], "check_target": [], "check_other": []}
    for r in runs:
        for ch in r["checks"]:
            secs[ch["kind"]].append(ch["seconds"])
    rag = arm["references"]["RAG"]["authoring_retrieval_dev"]
    kappa = rag["rag_input_tokens_dev"] / rag["plain_input_tokens_dev"]
    e2arm = json.loads(L.e2_text("metrix/e2/ARM_SPACE.json"))
    c = {"G": pf["G"], "t_F": pf["t_F"], "t_A": pf["t_A"], "t_ev": pf["t_ev"], "t_load": pf["t_load"],
         "t_save": pf["t_save"], "t_reload": pf["t_reload"], "t_coarse": max(secs["check_full"]),
         "t_fine": statistics.fmean(secs["check_target"]), "kappa": float(f"{kappa:.6f}")}
    for k, v in c.items():
        print(f"  {k:<9} {v!r}")
    print(f"  kappa = {rag['rag_input_tokens_dev']} / {rag['plain_input_tokens_dev']} = {kappa:.8f}; ARM_SPACE kappa_rag {arm['compute']['kappa_rag']}; E2 frozen {e2arm['compute']['kappa_rag']}")
    L.cmp("kappa (6 decimals) == ARM_SPACE compute.kappa_rag == E2 frozen", (f"{kappa:.6f}", arm["compute"]["kappa_rag"]), ("2.759685", e2arm["compute"]["kappa_rag"]), "ARM_SPACE / E2")
    print("  ARM_SPACE.json compute.constants_seconds against the source records, at the JSON value's own number of decimals:")
    cs = arm["compute"]["constants_seconds"]
    for k in ("t_F", "t_A", "t_coarse", "t_fine", "t_ev", "t_load", "t_save", "t_reload", "G"):
        jv = cs[k]
        dec = len(repr(jv).split(".")[1]) if "." in repr(jv) else 0
        mine = round(c[k], dec)
        L.cmp(f"compute.constants_seconds.{k} ({dec} decimals; source {c[k]!r})", mine, jv, "ARM_SPACE")
    print(f"  t_fine at the 5 decimals of t_ev, t_load, t_save, t_reload, G, t_coarse: record {round(c['t_fine'], 5)}, JSON {cs['t_fine']:.5f}")
    if round(c["t_fine"], 5) != cs["t_fine"]:
        L.NOTES.append(f"ARM_SPACE compute.constants_seconds.t_fine {cs['t_fine']} equals the SB2 mean {c['t_fine']!r} at 3 decimals only "
                       f"(at the 5 decimals of the neighbouring constants it is {round(c['t_fine'], 5)}); counted as equal above")
    L.has("13 other constants", prot, f"t_F {c['t_F']:.4f}、t_A {c['t_A']:.4f}、t_ev {c['t_ev']:.4f}(完整评测)、t_load {c['t_load']:.4f}、t_save {c['t_save']:.4f}、t_reload {c['t_reload']:.4f}、G {c['G']:.4f}")
    L.has("13 kappa", prot, f"κ = {kappa:.4f}(第 8 节)")
    print()

    # ---------------------------------------------------------------- U1
    print("== upper bound U1 ==")
    smax = L.SMAX
    st_list = ["F-stage1", "F-seq.stage2", "F-rep4.stage2", "F-rep1.stage2", "F-cons.stage3", "A-stage1", "A-seq.stage2"]
    steps = {s: [smax[s]] * SEEDS for s in st_list}
    coarse = {s: [0] * SEEDS for s in st_list}
    fine = {s: [smax[s] + 1] * SEEDS for s in st_list}       # per-step at 1..S_max, + 1 other-batch scoring
    # the per-stage maximum of the check seconds over the possible schedules (U1 is the largest)
    for s in st_list:
        u1 = smax[s] * c["t_fine"]
        alt = c["t_coarse"] + (smax[s] - 6) * c["t_fine"]
        coarse_only = (smax[s] // 6) * c["t_coarse"]
        if not (u1 >= alt and u1 >= coarse_only):
            L.FAILS.append(f"U1 not the largest for {s}")
    print(f"  U1 >= (coarse at 6, per-step 7..S_max) and >= (coarse only) for every stage: {not any('U1 not' in f for f in L.FAILS)}")
    seg_u = build_plan(steps, coarse, fine)
    tot_u = total(seg_u)
    print(f"  counts {json.dumps(tot_u, sort_keys=True)}")
    per_step = SEEDS * sum(smax[s] for s in st_list)
    print(f"  n_fine = {per_step} per-step checks + {SEEDS * len(st_list)} other-batch scorings = {tot_u['fine']}")
    L.cmp("U1 counts", tot_u, {k: arm["compute"]["upper_counts"][k] for k in KEYS}, "ARM_SPACE compute.upper_counts")
    L.has("13 U1 counts", prot, f"n_load {tot_u['load']}(N 1、F 阶段 1 3、A 9(模型与两个阶段的 base 副本)、TEST 的 N 1)、n_reload {tot_u['reload']}(段 2–7 共 18、TEST 21)、n_save {tot_u['save']}、n_F {tot_u['F']:,}、n_A {tot_u['A']:,}、n_coarse {tot_u['coarse']}、n_fine {tot_u['fine']:,}({per_step:,} 次逐步检查与 {SEEDS * len(st_list)} 次另一批的打分)、n_ev {tot_u['ev']}、n_rag_dev {tot_u['rag_dev']}、n_test {tot_u['test']}(N 与 21 个 checkpoint)、n_rag_test {tot_u['rag_test']}")
    L.has("Executor stdout U1 counts", exe, "upper U1 counts " + json.dumps(tot_u, sort_keys=True), "Executor stdout")

    hours = {}
    for name, fc in (("upper", 1.0), ("upper115", 1.15)):
        hours[name] = {s: seconds(seg_u[s], c, fc, fc) / 3600 for s in SEGS}
        hours[name]["total"] = sum(hours[name][s] for s in SEGS)
    # ---------------------------------------------------------------- expected (SB2 replay)
    print()
    print("== expected: the E2B rule replayed on the SB2 records (+1 other-batch scoring per stage) ==")
    exp_runs = {}
    for r in runs:
        st = r["stage"]
        known = L.sb2_target_by_step(r)
        br = L.replay(r["a0"], L.T[L.STAGE_NO[st]], smax[st], known)
        if len(br) != 1 or br[0]["outcome"] != "REACHED":
            L.FAILS.append(f"{r['run']}: replay not a single REACHED branch: {br}")
            continue
        b = br[0]
        s_end = b["s_star"] if b["s_star"] is not None else b["s_star_candidates"][-1]   # SB2's crossing step if unrecorded
        nps = s_end - b["switch"]
        exp_runs[r["run"]] = (st, b["switch"], b["coarse"], nps, s_end, b["s_star"] is None)
        print(f"  {st:<14} {r['run']:<14} switch {b['switch']:>3}  coarse {b['coarse']}  per-step {nps:>3}  steps {s_end:>3}" +
              ("  (s* not recorded; SB2's crossing step taken, as the protocol)" if b["s_star"] is None else ""))
    pick = {"F-stage1": ["F-stage1-707", "F-stage1-808", "F-stage1-909"]}
    for st in st_list[1:]:
        rn = [k for k, v in exp_runs.items() if v[0] == st]
        pick[st] = rn * 3
    e_steps = {s: [exp_runs[r][4] for r in pick[s]] for s in st_list}
    e_coarse = {s: [exp_runs[r][2] for r in pick[s]] for s in st_list}
    e_fine = {s: [exp_runs[r][3] + 1 for r in pick[s]] for s in st_list}
    seg_e = build_plan(e_steps, e_coarse, e_fine)
    tot_e = total(seg_e)
    print(f"  expected counts {json.dumps(tot_e, sort_keys=True)}")
    L.has("Executor stdout expected counts", exe, "expected counts " + json.dumps(tot_e, sort_keys=True), "Executor stdout")
    hours["expected"] = {s: seconds(seg_e[s], c) / 3600 for s in SEGS}
    hours["expected"]["total"] = sum(hours["expected"][s] for s in SEGS)
    sw = {r: (v[1], v[4]) for r, v in exp_runs.items()}
    L.cmp("switch and steps (707, 808, 909 F stage 1)", (sw["F-stage1-707"], sw["F-stage1-808"], sw["F-stage1-909"]), ((30, 75), (30, 67), (30, 65)), "protocol 13 expected")
    L.cmp("switch and steps (A stage 1, F-seq, A-seq, F-rep1, F-rep4, F-cons)",
          (sw["A-stage1-707"], sw["F-seq-707"], sw["A-seq-707"], sw["F-rep1-707"], sw["F-rep4-707"], sw["F-cons-707"]),
          ((24, 52), (30, 48), (30, 48), (30, 55), (36, 69), (0, 12)), "protocol 13 expected")
    L.has("13 expected basis", prot, "F 阶段 1 用 SB2 的三个种子(707、808、909:都在第 30 步的粗检转逐步,s\\* 75、67、65),其余阶段用 SB2 的一个运行 × 3(A 阶段 1:第 24 步转,52 步;F-seq:第 30 步转,48 步;A-seq:第 30 步转,48 步;F-rep1:第 30 步转,55 步;F-rep4:第 36 步转,69 步;F-cons:a_0 ≥ T,从第 1 步起,12 步)")
    L.has("JSON expected_basis", arm["compute"]["expected_basis"], "F stage 1 seeds 707, 808, 909 switch at 30, s* 75, 67, 65; A stage 1 switch 24, 52; F-seq switch 30, 48; A-seq switch 30, 48; F-rep1 switch 30, 55; F-rep4 switch 36, 69; F-cons a0 >= T, 12", "ARM_SPACE expected_basis")

    # ---------------------------------------------------------------- segment table
    print()
    print("== segment hours ==")
    print(f"  {'segment':<6} {'upper':>8} {'x1.15':>8} {'expected':>9}")
    for s in SEGS + ["total"]:
        print(f"  {s:<6} {hours['upper'][s]:>8.4f} {hours['upper115'][s]:>8.4f} {hours['expected'][s]:>9.4f}")
    for name, key in (("upper", "upper_hours"), ("upper115", "upper_hours_checks_x_1_15"), ("expected", "expected_hours")):
        mine = {s: round(hours[name][s], 3) for s in SEGS + ["total"]}
        L.cmp(f"ARM_SPACE compute.{key} (3 decimals)", mine, arm["compute"][key], "ARM_SPACE")
    labels = {"1": "段 1(预检 G、N、RAG)", "2": "段 2(F 阶段 1 × 3 + Z × 3)", "3": "段 3(F-seq)", "4": "段 4(F-rep4)",
              "5": "段 5(F-rep1)", "6": "段 6(F-cons)", "7": "段 7(A-seq)", "TEST": "TEST(Owner 批准之后)"}
    for s, lab in labels.items():
        L.has(f"13 table row {s}", prot, f"| {lab} | {hours['upper'][s]:.3f} | {hours['upper115'][s]:.3f} | {hours['expected'][s]:.3f} |")
    L.has("13 table total", prot, f"| 合计(计入 H) | **{hours['upper']['total']:.3f}** | **{hours['upper115']['total']:.3f}** | **{hours['expected']['total']:.3f}** |")

    # ---------------------------------------------------------------- share, per-stage contribution
    chk = (tot_u["coarse"] * c["t_coarse"] + tot_u["fine"] * c["t_fine"]) / 3600
    share = chk / hours["upper"]["total"]
    print(f"  checks in the upper bound {chk:.4f} h = {100 * share:.1f}%")
    contrib = {}
    tstep = {"F": c["t_F"], "A": c["t_A"]}
    for s in st_list:
        m = "A" if s.startswith("A") else "F"
        a = SEEDS * (smax[s] * tstep[m] + (smax[s] + 1) * c["t_fine"]) / 3600
        b = SEEDS * (smax[s] * tstep[m] + (smax[s] + 1) * c["t_fine"] * 1.15) / 3600
        contrib[s] = (a, b)
        print(f"  contribution {s:<14} S_max {smax[s]:>3}: {a:.3f} h (x1.15 {b:.3f} h)")
    order = ["F-stage1", "A-stage1", "F-seq.stage2", "A-seq.stage2", "F-rep1.stage2", "F-rep4.stage2", "F-cons.stage3"]
    L.has("13 share and contributions", prot, f"上限中学习量检查占 {100 * share:.1f}%。各阶段(3 个种子)对上限的贡献:F 阶段 1 {contrib['F-stage1'][0]:.3f} 小时、A 阶段 1 {contrib['A-stage1'][0]:.3f}、F-seq {contrib['F-seq.stage2'][0]:.3f}、A-seq {contrib['A-seq.stage2'][0]:.3f}、F-rep1 {contrib['F-rep1.stage2'][0]:.3f}、F-rep4 {contrib['F-rep4.stage2'][0]:.3f}、F-cons {contrib['F-cons.stage3'][0]:.3f}(两种检查 × 1.15 时 " + "、".join(f"{contrib[s][1]:.3f}" for s in order) + ")")

    # ---------------------------------------------------------------- H, margin, factor
    print()
    print("== H, ST11 bound, margin ==")
    up, up115, ex = hours["upper"]["total"], hours["upper115"]["total"], hours["expected"]["total"]
    H = H_of(up, up115)
    h1 = math.ceil(up / 0.875 / 0.5 - 1e-12) * 0.5
    h2 = math.ceil(up115 / 0.875 / 0.5 - 1e-12) * 0.5
    bound = 0.875 * H
    m115, mmeas = bound - up115, bound - up
    nonchk = up - chk
    f = (bound - nonchk) / chk
    print(f"  upper {up:.4f} h / 0.875 = {up / 0.875:.4f} -> {h1}; x1.15 {up115:.4f} h / 0.875 = {up115 / 0.875:.4f} -> {h2}; H = {H} (<= 12: {H <= 12.0})")
    print(f"  ST11 bound {bound:.4f} h; margin x1.15 {m115:.4f} h = {m115 * 3600:.1f} s; margin measured {mmeas:.4f} h; factor {f:.4f} (t_coarse {c['t_coarse'] * f:.2f} s, t_fine {c['t_fine'] * f:.2f} s); expected {ex:.4f} h")
    L.cmp("H, ST7, ST11 bound", (H, H, bound), (12.0, arm["gpu"]["H_hours"], 10.5), "ruling item 4 / ARM_SPACE gpu.H_hours")
    L.cmp("H <= 12 (F-rep1 130 not needed)", H <= 12.0, True, "ruling item 4")
    L.cmp("margin (x1.15, measured), factor (3 decimals)", (round(m115, 3), round(mmeas, 3), round(f, 3)),
          (arm["compute"]["margin_hours"]["checks_x_1_15"], arm["compute"]["margin_hours"]["measured"], arm["compute"]["check_time_factor_reaching_the_ST11_bound"]), "ARM_SPACE compute")
    print(f"  margin x1.15 at full precision {m115!r} h -> 3 decimals {m115:.3f}; 4 decimals {m115:.4f}; 4 then 3 decimals {round(round(m115, 4), 3)} (double rounding)")
    i = prot.find("两种检查各乘 1.15 时的上限 = ")
    print(f"  protocol 13 text at the margin: «{prot[i:i + 60]}»; 10.500 - 10.081 = {10.5 - 10.081:.3f}")
    j = prot.find("余量 0.4")
    print(f"  protocol 15 text at the margin: «{prot[j:j + 14]}»; ARM_SPACE compute.margin_hours {arm['compute']['margin_hours']}")
    L.has("13 H", prot, f"上限 {up:.3f} 小时 / 0.875 = {up / 0.875:.3f} → {h1};两种检查 × 1.15 时上限 {up115:.3f} 小时 / 0.875 = {up115 / 0.875:.3f} → {h2}。**H = {H} 小时**")
    L.has("13 margin (full, round 2)", prot, f"0.875 × H − 两种检查各乘 1.15 时的上限 = {bound:.3f} − {up115:.3f} = {m115:.3f} 小时({m115 * 3600:,.0f} 秒)")
    L.has("13 margin (rest)", prot, f"小时({m115 * 3600:,.0f} 秒);按实测常数为 {mmeas:.3f} 小时;其它常数如上时,两种检查的耗时同为 {f:.3f} 倍(t_coarse {c['t_coarse'] * f:.2f} 秒、t_fine {c['t_fine'] * f:.2f} 秒)时上限达到界限")
    p13 = prot[i + len("两种检查各乘 1.15 时的上限 = 10.500 − 10.081 = "):].split(" ")[0]
    p15 = prot[j + len("余量 "):].split(" ")[0]
    L.cmp("margin figure in protocol 13 and 15 (3 decimals)", (f"{m115:.3f}", f"{m115:.3f}"), (p13, p15), "protocol 13 / 15")
    L.has("13 ST7/ST11", prot, f"ST7 = {H} 小时;ST11 界限 = 0.875 × {H} = {bound} 小时")
    L.has("header", prot, f"H = {H} 小时(ST7 = {H} 小时;ST11 界限 = 0.875 × {H} = {bound} 小时")
    L.has("11.2 ST7 / ST11", prot, f"ST7:上限为 H = {H} 小时(第 13、15 节)。ST11:界限为 0.875 × H = {bound} 小时")
    L.has("15 row 1 (full, round 2)", prot, f"**H = {H} 小时**;ST7 = {H} 小时;ST11 界限 {bound} 小时(第 13 节:上限 {up:.3f} 小时,两种检查 × 1.15 时 {up115:.3f} 小时,预期 {ex:.3f} 小时;余量 {m115:.3f} 小时)")
    L.has("JSON H_rule", arm["compute"]["H_rule"], f"{up:.3f} / 0.875 = {up / 0.875:.3f} -> {h1}; with both x 1.15 upper {up115:.3f} h / 0.875 = {up115 / 0.875:.3f} -> {h2}; H = {H} h", "ARM_SPACE H_rule")
    L.cmp("ARM_SPACE stop_codes ST7 / ST11, gpu.ST11_bound", (arm["stop_codes"]["ST7"], arm["stop_codes"]["ST11"].split(" (")[0], arm["gpu"]["ST11_bound"]),
          (f"cumulative GPU time > H = {H} h", f"preflight estimate > 0.875 x H = {bound} h", f"0.875 x H = {bound} h"), "ARM_SPACE")
    L.has("Executor stdout H", exe, f"H = {H} h; ST7 = {H} h; ST11 bound = 0.875 x H = {bound:.4f} h", "Executor stdout")
    L.has("Executor stdout margin", exe, f"= {bound:.4f} - {up115:.4f} = {m115:.4f} h ({m115 * 3600:.0f} s); with the measured check times: {mmeas:.4f} h", "Executor stdout")

    # with the ARM_SPACE (rounded) constants instead of the records: effect on every hour figure
    c2 = dict(c)
    for k in ("t_F", "t_A", "t_coarse", "t_fine", "t_ev", "t_load", "t_save", "t_reload", "G"):
        c2[k] = cs[k]
    u2 = sum(seconds(seg_u[s], c2) for s in SEGS) / 3600
    u2b = sum(seconds(seg_u[s], c2, 1.15, 1.15) for s in SEGS) / 3600
    print(f"  (with the ARM_SPACE constants_seconds values instead: upper {u2:.4f} h, x1.15 {u2b:.4f} h; same at 3 decimals: {round(u2, 3) == round(up, 3) and round(u2b, 3) == round(up115, 3)})")

    # ---------------------------------------------------------------- P1, trial, disk
    print()
    print("== P1 effect, segment T, disk ==")
    mt, mo, mf = statistics.fmean(secs["check_target"]), statistics.fmean(secs["check_other"]), statistics.fmean(secs["check_full"])
    inf = mt + mo
    p1 = 21 * c["t_fine"]
    print(f"  inferred coarse as two groups {mt:.4f} + {mo:.4f} = {inf:.4f} s ({100 * (inf / mf - 1):+.1f}% vs mixed mean {mf:.4f}; {100 * (inf / c['t_coarse'] - 1):+.1f}% vs t_coarse); other-batch scorings 21 x t_fine = {p1:.1f} s = {p1 / 3600:.4f} h")
    L.has("13 P1", prot, f"P1 下为两组各 240 问,按 SB2 单独打一批的平均耗时推算为 {mt:.2f} + {mo:.2f} = {inf:.2f} 秒(比交错成批的平均多 {100 * (inf / mf - 1):.1f}%,比 t_coarse 少 {100 * (1 - inf / c['t_coarse']):.1f}%)")
    L.has("13 P1 total", prot, f"正式运行至多 21 次,按 t_fine 共 {p1:.1f} 秒({p1 / 3600:.3f} 小时)")
    L.has("JSON p1_effect", arm["compute"]["p1_effect"], f"about {mt:.2f} + {mo:.2f} = {inf:.2f} s (mixed 480 mean {mf:.2f} s, max {c['t_coarse']:.2f} s; t_coarse kept at {c['t_coarse']:.2f} s); per-step checks unchanged; at most 21 other-batch scorings, {p1:.1f} s = {p1 / 3600:.3f} h", "ARM_SPACE p1_effect")
    trial = {"load": 5, "F": 7 * 12, "A": 2 * 12, "coarse": 8 * 2, "fine": 7 * 5, "save": 3, "reload": 7, "ev": 3, "rag": 1, "testpath": 1}
    tsec = (trial["load"] * c["t_load"] + trial["F"] * c["t_F"] + trial["A"] * c["t_A"] + trial["coarse"] * c["t_coarse"]
            + trial["fine"] * c["t_fine"] + trial["save"] * c["t_save"] + trial["reload"] * c["t_reload"] + trial["ev"] * c["t_ev"]
            + trial["rag"] * c["kappa"] * c["t_ev"] + trial["testpath"] * 1.26 * c["t_ev"])
    e2content = tsec - trial["fine"] * c["t_fine"]
    gs = L.load(L.TRIAL)["gpu_seconds"]
    tm = gs + 35 * c["t_fine"]
    print(f"  segment T by the constants {json.dumps(trial)}: {tsec:.1f} s = {tsec / 3600:.4f} h (E2 content without the 35 per-step checks {e2content / 3600:.4f} h; TEST code path at 1.26 t_ev as in E2 13)")
    print(f"  E2 trial measured gpu_seconds {gs:.1f} + 35 x t_fine = {tm:.1f} s = {tm / 3600:.4f} h")
    L.cmp("trial hours (constants, E2 measured)", (round(tsec / 3600, 3), round(tm / 3600, 3)), (arm["compute"]["trial_hours"], arm["compute"]["trial_hours_from_e2_measured"]), "ARM_SPACE compute")
    L.has("13 trial", prot, f"按上面的常数估计 {tsec / 3600:.3f} 小时(5 次加载、84 个 F 步与 24 个 A 步、16 次粗检、35 次逐步检查、3 次保存、7 次重载、3 次完整评测、1 次 RAG DEV 评测、1 次 TEST 代码路径评测);以 METRIX-E2 试跑的实测 {gs:,.1f} 秒")
    L.has("13 trial measured", prot, f"加 35 × t_fine 为 {tm / 3600:.3f} 小时")
    L.has("Executor stdout trial", exe, f"segment T (not in H; limit 0.5 h): E2 content {e2content / 3600:.3f} h; with the per-step target-batch checks forced at steps 7-11 in the 7 trained parts that check (35 per-step checks; ruling item 5 d) {tsec / 3600:.3f} h", "Executor stdout")
    ck = 21 + 1 + 3
    gb = ck * 6.88
    sug = math.ceil(gb * 1.2 / 50) * 50
    print(f"  disk: {ck} checkpoints x 6.88 GB = {gb:.1f} GB; x 1.2 = {gb * 1.2:.1f} -> {sug} GB")
    L.cmp("disk", (ck, round(gb, 1), sug), (arm["compute"]["disk"]["checkpoints"], arm["compute"]["disk"]["total_gb"], arm["compute"]["disk"]["suggestion_gb"]), "ARM_SPACE compute.disk")
    L.has("13 disk", prot, f"最多 {ck} 个:正式运行 21 个(F 阶段 1、F-seq、F-rep4、F-rep1、F-cons、A 阶段 1、A-seq 各 3)、预检 1 个、试跑 3 个,共 {gb:.1f} GB;建议租用 **≥ {sug} GB**")


if __name__ == "__main__":
    L.run_main(main)
