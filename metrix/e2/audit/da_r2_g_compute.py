"""data-auditor round 2, item G': Task Order 三.12 recomputed under the revised check rule (protocol 6.2 "阶段开始时的
a" and 6.3 item 5), from the protocol text, the v1b preflight constants (metrix/e1-v1b/results/preflight_record.json)
and the SB1 record (metrix/sandbox/sb1/results/sb1_result.json, SANDBOX, used only as the protocol uses it).
Compared with ARM_SPACE.json compute (staged tree), audit/e2_compute_estimate_stdout.txt (staged tree; the script
itself is neither read nor run) and the numbers written in protocol sections 6.2, 13 and 15.
kappa: my own round-1 recomputation (da_r1_h_rag_values.json).
Run from the repository root:
  /tmp/claude-0/s/640774189447/scratchpad/venv/bin/python -B metrix/e2/audit/da_r2_g_compute.py
"""
import itertools
import json
import math
import re
from fractions import Fraction as Fr

import da_r2_common as C

K = C.Checker("Executor/protocol")
HALF, STOP = Fr(1, 2), Fr(4, 5)


# ------------------------------------------------------------------------------------------ the check rule (6.2/6.3)
def check_steps(a0, a_at, s_max):
    """Check steps of one stage under protocol 6.2 / 6.3, written from the text.
    a0: the start value (exact); a_at(q): the check value at step q. Returns (checks, stop step, status)."""
    if a0 >= STOP:                                   # 6.3 item 5: trains 0 steps, no check
        return [], 0, "REACHED (start)"
    out = []
    fine = a0 >= HALF                                # 6.2: a0 >= 0.50 -> every 3 steps from q = 3
    q = 3 if fine else 12
    while q <= s_max:
        out.append(q)
        a = a_at(q)
        if a >= STOP:
            return out, q, "REACHED" if a - STOP <= Fr(1, 20) else "OVERSHOOT"
        if not fine and a >= HALF:
            fine = True
        q = q + 3 if fine else q + 12
    return out, s_max, "NEVER"


def max_checks_bruteforce(s_max):
    """Maximum number of checks over every case of the rule: a0 class x first coarse step with a >= 0.50 x first
    check with a >= 0.80 (a step function of q is enough: only the two crossing steps matter)."""
    best, arg = 0, None
    cands = [None] + list(range(3, s_max + 1, 3))
    for a0, q_half, q_stop in itertools.product((Fr(0), Fr(1, 2), Fr(4, 5)), cands, cands):
        if q_half is not None and q_stop is not None and q_stop < q_half:
            continue

        def a_at(q, qh=q_half, qs=q_stop):
            if qs is not None and q >= qs:
                return Fr(4, 5)
            if qh is not None and q >= qh:
                return Fr(1, 2)
            return Fr(0)
        n = len(check_steps(a0, a_at, s_max)[0])
        if n > best:
            best, arg = n, (a0, q_half, q_stop)
    return best, arg


def main():
    arm_all = json.loads(C.blob(C.NEW, "metrix/e2/ARM_SPACE.json"))
    arm = arm_all["compute"]
    proto = C.blob(C.NEW, "metrix/e2/METRIX_E2_PROTOCOL.md").decode("utf-8")
    est = C.blob(C.NEW, "metrix/e2/audit/e2_compute_estimate_stdout.txt").decode("utf-8")
    pf = json.load(open(f"{C.REPO}/metrix/e1-v1b/results/preflight_record.json", encoding="utf-8"))["preflight"]
    sbr = json.load(open(f"{C.REPO}/metrix/sandbox/sb1/results/sb1_result.json", encoding="utf-8"))
    kappa_mine = json.load(open(f"{C.REPO}/metrix/e2/audit/da_r1_h_rag_values.json", encoding="utf-8"))["kappa_variant_full_inputs"]

    # ----------------------------------------------------------------------------------- G'0 constants
    print("== G'0. constants: v1b preflight_record.json preflight.measured_seconds vs ARM_SPACE compute.constants_seconds")
    t = {k: pf["measured_seconds"][k] for k in ("t_F", "t_A", "t_chk", "t_ev", "t_load", "t_save", "t_reload", "G")}
    for k, v in t.items():
        K.cmp(k, v, arm["constants_seconds"][k])
    K.cmp("kappa (my round-1 RAG recomputation, 6 d.p.) vs ARM_SPACE kappa_rag", round(kappa_mine, 6), arm["kappa_rag"])
    kappa = kappa_mine

    def hours(n):
        s = (n.get("G", 0) * t["G"] + n.get("load", 0) * t["t_load"] + n.get("reload", 0) * t["t_reload"]
             + n.get("save", 0) * t["t_save"] + n.get("F", 0) * t["t_F"] + n.get("A", 0) * t["t_A"]
             + n.get("chk", 0) * t["t_chk"] + n.get("ev", 0) * t["t_ev"] + n.get("rag_dev", 0) * kappa * t["t_ev"]
             + n.get("test", 0) * 1.26 * t["t_ev"] + n.get("rag_test", 0) * 1.5 * kappa * t["t_ev"])
        return s / 3600

    # ----------------------------------------------------------------------------------- G'1 the rule
    print("\n== G'1. checks per run under the revised rule (protocol 6.2 incl. a_0; 6.3 item 5)")
    up = {}
    for s_max in (240, 360):
        best, arg = max_checks_bruteforce(s_max)
        up[s_max] = best
        print(f"  S_max {s_max}: maximum over all cases {best} (attained e.g. at a0 {arg[0]}, first a >= 1/2 at {arg[1]}, "
              f"first a >= 4/5 at {arg[2]})")
        K.cmp(f"  maximum == S_max / 3 for S_max {s_max}", best, s_max // 3)
        c_fine = len(check_steps(Fr(1, 2), lambda q: Fr(1, 2), s_max)[0])
        c_q12 = len(check_steps(Fr(0), lambda q: Fr(1, 2), s_max)[0])
        c_never = len(check_steps(Fr(0), lambda q: Fr(0), s_max)[0])
        c_start = len(check_steps(Fr(4, 5), lambda q: Fr(1), s_max)[0])
        print(f"    a0 >= 1/2 to S_max: {c_fine}; a0 < 1/2 and a >= 1/2 at q = 12 (round-1 worst case): {c_q12} "
              f"(= 1 + (S_max - 12)/3 = {1 + (s_max - 12) // 3}); a never >= 1/2: {c_never}; a0 >= 4/5: {c_start}")
    K.cmp("S_max values are multiples of 12 and of 3", all(s % 12 == 0 and s % 3 == 0 for s in (240, 360)), True)
    z_explicit = arm_all["references"]["Z"]["checks"]
    K.cmp("Z check steps (ARM_SPACE references.Z.checks)", z_explicit, [12, 24, 30])
    K.cmp("protocol 8 Z text: checks at 12, 24 and 30", "在第 12、24 步(第 6.2 节的检查步)与第 30 步各做一次检查" in proto, True)
    zchk = len(z_explicit)
    z_if_62 = len(check_steps(Fr(1, 2), lambda q: Fr(1, 2), 30)[0])
    z_if_62_low = len(check_steps(Fr(0), lambda q: Fr(0), 30)[0]) + 1
    print(f"  Z (lr 0, a stays a0 = Acq2 of the stage-1 end check): explicit list -> {zchk} checks; the 6.2 steps within"
          f" 30 would be 12, 24 (+ the step-30 check = {z_if_62_low}) when a0 < 1/2, but 3, 6, ..., 30 ({z_if_62}) when a0 >= 1/2"
          f" (see G'7)")

    # ----------------------------------------------------------------------------------- G'2 upper counts
    c240, c360 = up[240], up[360]
    U = {
        "1": {"G": 1, "load": 1, "ev": 1, "rag_dev": 1},
        "2": {"F": 3 * 240 + 3 * 30, "chk": 3 * c240 + 3 * zchk, "ev": 3, "load": 3, "reload": 3, "save": 3},
        "3": {"F": 3 * 240, "chk": 3 * c240, "ev": 3, "reload": 3, "save": 3},
        "4": {"F": 3 * 360, "chk": 3 * c360, "ev": 3, "reload": 3, "save": 3},
        "5": {"F": 3 * 240, "chk": 3 * c240, "ev": 3, "reload": 3, "save": 3},
        "6": {"F": 3 * 240, "chk": 3 * c240, "ev": 3, "reload": 3, "save": 3},
        "7": {"A": 3 * 240 * 2, "chk": 3 * c240 * 2, "ev": 6, "load": 9, "reload": 3, "save": 6},
        "8": {},
        "TEST": {"load": 1, "reload": 21, "test": 22, "rag_test": 1},
    }
    tot = {}
    for seg in U.values():
        for k, v in seg.items():
            tot[k] = tot.get(k, 0) + v
    print("\n== G'2. upper-bound counts (own derivation from protocol 12/13) vs ARM_SPACE compute.upper_counts")
    for k in ("G", "load", "reload", "save", "F", "A", "chk", "ev", "rag_dev", "test", "rag_test"):
        K.cmp(f"n_{k}", tot.get(k, 0), arm["upper_counts"][k])
    print("  chk by segment:", {s: U[s].get("chk", 0) for s in U})

    # ----------------------------------------------------------------------------------- G'3 expected (SB1)
    print("\n== G'3. expected counts: SB1 records read with the revised rule (a_0 from the records named in 6.2)")
    arms = {a["arm"]: a for a in sbr["arms"]}

    def ck(armname, stage):
        return {c["step"]: (Fr(c["acq1"]), Fr(c["acq2"])) for c in arms[armname]["checks"] if c["stage"] == stage}
    n_acq1 = Fr(sbr["n_evaluation"]["acq1"])
    runs = {}
    specs = {"F-stage1": ("F-seq", 1, 0, n_acq1, "N's Acq1"),
             "F-seq": ("F-seq", 2, 1, ck("F-seq", 1)[78][1], "Acq2 of the F stage-1 end check (step 78)"),
             "F-rep4": ("F-replay", 2, 1, ck("F-replay", 1)[78][1], "Acq2 of the F stage-1 end check (step 78)"),
             "A-stage1": ("A-seq", 1, 0, n_acq1, "N's Acq1"),
             "A-seq": ("A-seq", 2, 1, ck("A-seq", 1)[60][1], "Acq2 of the A stage-1 end check (step 60)")}
    for name, (sarm, stage, ti, a0, a0_src) in specs.items():
        ch = ck(sarm, stage)
        steps = sorted(ch)

        def a_at(q, ch=ch, steps=steps, ti=ti):
            # SB1 checked every 12 / 6 steps; at an E2 step between two SB1 checks use the last SB1 value before it
            # (a reading of the record, as in round 1; the step where the rule stops is then an SB1 check step)
            prev = [s for s in steps if s <= q]
            return ch[prev[-1]][ti] if prev else Fr(0)
        chks, s_star, status = check_steps(a0, a_at, 360 if name == "F-rep4" else 240)
        runs[name] = (s_star, len(chks))
        print(f"  {name:<9} a0 = {a0} ({float(a0):.4f}; {a0_src}) {'>= 1/2' if a0 >= HALF else '< 1/2'}; s* {s_star} "
              f"(a = {ch[s_star][ti]}), checks {len(chks)} ({status}); first checks {chks[:5]}")
    K.cmp("F-stage1 (steps, checks)", runs["F-stage1"], (78, 17))
    K.cmp("F-seq (steps, checks)", runs["F-seq"], (54, 9))
    K.cmp("F-rep4 (steps, checks)", runs["F-rep4"], (126, 30))
    K.cmp("A-stage1 (steps, checks)", runs["A-stage1"], (60, 11))
    K.cmp("A-seq (steps, checks)", runs["A-seq"], (42, 5))
    # F-rep1: assumption of protocol 13 (as many batch-2 sentences as F-seq, a >= 1/2 first at 36 as in F-seq)
    need = Fr(54 * 8, 7)
    q = 36
    while q < need:
        q += 3
    rep1 = (q, len(check_steps(Fr(0), lambda x: Fr(0) if x < 36 else (HALF if x < q else STOP), 240)[0]))
    print(f"  F-rep1    assumption: 54 x 8 / 7 = {float(need):.2f} -> next check step after q0 36: {q}; a0 < 1/2 (as F-seq)")
    K.cmp("F-rep1 assumed (steps, checks)", rep1, (63, 12))
    # F-cons: a0 = Acq1 of the F-seq end-point check (protocol 6.2); SB1: F-seq stage 2 s* 54
    fseq_end = runs["F-seq"][0]
    a0_cons = ck("F-seq", 2)[fseq_end][0]
    print(f"  F-cons    a0 = Acq1 of the SB1 F-seq end-point check (stage 2, step {fseq_end}) = {a0_cons} = "
          f"{a0_cons.numerator * (240 // a0_cons.denominator)}/240 = {float(a0_cons):.4f}; >= 1/2 {a0_cons >= HALF}; "
          f">= 4/5 {a0_cons >= STOP}")
    K.cmp("SB1 F-seq end-point Acq1 (protocol 6.2 / 13: 29/48)", a0_cons, Fr(29, 48))
    cons = (78, len(check_steps(a0_cons, lambda x: HALF if x < 78 else STOP, 240)[0]))
    K.cmp("F-cons assumed (steps = F stage 1's 78, checks under the rule)", cons, (78, 26))
    other_a0 = {"N Acq1": n_acq1, "F stage-1 end Acq2": ck("F-seq", 1)[78][1], "A stage-1 end Acq2": ck("A-seq", 1)[60][1]}
    K.cmp("only F-cons has a0 >= 1/2 in SB1 (protocol 6.2): other a0 all < 1/2", all(v < HALF for v in other_a0.values()), True)
    print("    other a0 in SB1:", {k: str(v) for k, v in other_a0.items()})
    E = {
        "1": U["1"],
        "2": {"F": 3 * runs["F-stage1"][0] + 3 * 30, "chk": 3 * runs["F-stage1"][1] + 3 * zchk, "ev": 3, "load": 3, "reload": 3, "save": 3},
        "3": {"F": 3 * runs["F-seq"][0], "chk": 3 * runs["F-seq"][1], "ev": 3, "reload": 3, "save": 3},
        "4": {"F": 3 * runs["F-rep4"][0], "chk": 3 * runs["F-rep4"][1], "ev": 3, "reload": 3, "save": 3},
        "5": {"F": 3 * rep1[0], "chk": 3 * rep1[1], "ev": 3, "reload": 3, "save": 3},
        "6": {"F": 3 * cons[0], "chk": 3 * cons[1], "ev": 3, "reload": 3, "save": 3},
        "7": {"A": 3 * (runs["A-stage1"][0] + runs["A-seq"][0]), "chk": 3 * (runs["A-stage1"][1] + runs["A-seq"][1]),
              "ev": 6, "load": 9, "reload": 3, "save": 6},
        "8": {},
        "TEST": U["TEST"],
    }

    # ----------------------------------------------------------------------------------- G'4 hours
    print("\n== G'4. hours per segment (own evaluation of the protocol 13 formula) vs ARM_SPACE compute")
    up_tot = ex_tot = 0.0
    seg_up, seg_ex = {}, {}
    for seg in U:
        u, e = hours(U[seg]), hours(E[seg])
        seg_up[seg], seg_ex[seg] = u, e
        up_tot += u
        ex_tot += e
        ok_u = round(u, 3) == arm["upper_hours"][seg]
        ok_e = round(e, 3) == arm["expected_hours"][seg]
        if not (ok_u and ok_e):
            K.fails.append("segment " + seg)
        print(f"  segment {seg:<5} upper {u:7.4f} h (ARM_SPACE {arm['upper_hours'][seg]}) {'ok' if ok_u else 'DIFF'} | "
              f"expected {e:7.4f} h (ARM_SPACE {arm['expected_hours'][seg]}) {'ok' if ok_e else 'DIFF'}")
    K.cmp("upper total (3 d.p.)", round(up_tot, 3), arm["upper_hours"]["total"])
    K.cmp("expected total (3 d.p.)", round(ex_tot, 3), arm["expected_hours"]["total"])
    print(f"    upper total {up_tot:.6f} h; expected total {ex_tot:.6f} h")
    share = tot["chk"] * t["t_chk"] / (up_tot * 3600)
    H = math.ceil(up_tot / 0.875 / 0.5) * 0.5
    bound = 0.875 * H
    margin = bound - up_tot
    tchk_be = (bound * 3600 - (up_tot * 3600 - tot["chk"] * t["t_chk"])) / tot["chk"]
    print(f"    checks share {100 * share:.3f}%; upper / 0.875 = {up_tot / 0.875:.4f} h -> H {H}; ST11 bound {bound}; "
          f"margin {margin:.4f} h; t_chk at the bound {tchk_be:.4f} s ({100 * (tchk_be / t['t_chk'] - 1):.3f}% above v1b)")
    K.cmp("H suggestion vs ARM_SPACE gpu.H_suggestion_hours", H, arm_all["gpu"]["H_suggestion_hours"])
    K.cmp("ST11 margin (3 d.p.) vs ARM_SPACE ST11_margin_hours_at_H_12_5", round(margin, 3), arm["ST11_margin_hours_at_H_12_5"])
    K.cmp("t_chk at the ST11 bound (3 d.p.) vs ARM_SPACE", round(tchk_be, 3), arm["t_chk_reaching_the_ST11_bound_seconds"])
    K.cmp("ARM_SPACE H_rule text", arm["H_rule"],
          f"smallest multiple of 0.5 h with upper <= 0.875 x H: {up_tot:.3f} / 0.875 = {up_tot / 0.875:.3f} -> {H} h")
    K.cmp("ARM_SPACE upper_rule numbers (S_max/3: 80, 120; Z 30 steps 3 checks)",
          re.findall(r"\d+", arm["upper_rule"]), ["0", "0", "50", "3", "3", "3", str(c240), "240", str(c360), "360", "30", str(zchk)])
    K.cmp("ARM_SPACE expected_basis numbers (F-rep1 63/12, F-cons 78/26, 0.50)",
          re.findall(r"\d+(?:\.\d+)?", arm["expected_basis"]), ["1", "13", "1", str(rep1[0]), str(rep1[1]), str(cons[0]), str(cons[1]), "0", "0.50", "1"])
    trial = {"load": 1 + 1 + 2 + 1, "F": 12 + 12 + 4 * 12 + 12, "A": 12 + 12, "chk": 2 + 4 * 2 + 2 + 2 + 2,
             "save": 3, "reload": 4 + 1 + 1 + 1, "ev": 3, "rag_dev": 1, "test": 1}
    th = hours(trial)
    K.cmp("GPU trial hours (3 d.p.; segment T explicit checks at 6, 12)", round(th, 3), arm["trial_hours"])
    n_ckpt = 21 + 1 + 3
    gb = round(n_ckpt * 6.88, 1)
    sugg = math.ceil(gb * 1.2 / 50) * 50
    K.cmp("disk (checkpoints, GB each, total GB, suggestion GB)", (n_ckpt, 6.88, gb, sugg),
          (arm["disk"]["checkpoints"], arm["disk"]["gb_each"], arm["disk"]["total_gb"], arm["disk"]["suggestion_gb"]))
    print(f"    v1b checkpoint bytes {pf['checkpoint']['bytes']} = {pf['checkpoint']['bytes'] / 1e9:.3f} GB")

    # ----------------------------------------------------------------------------------- G'5 Executor stdout
    print("\n== G'5. audit/e2_compute_estimate_stdout.txt (staged tree) vs my values")
    names = {"F-stage1": 240, "F-seq": 240, "F-rep4": 360, "F-rep1": 240, "F-cons": 240, "A-stage1": 240, "A-seq": 240}
    exp_runs = dict(runs, **{"F-rep1": rep1, "F-cons": cons})
    for nm, smax in names.items():
        m = re.search(rf"^  {re.escape(nm)}\s+upper\s+(\d+) steps,\s+(\d+) checks \| expected\s+(\d+) steps,\s+(\d+) checks", est, re.M)
        K.cmp(f"run line {nm} (upper steps, checks | expected steps, checks)", tuple(int(x) for x in m.groups()) if m else None,
              (smax, smax // 3, exp_runs[nm][0], exp_runs[nm][1]))
    m = re.search(r"Upper-bound counts \(whole formal run incl\. TEST\): (\{.*\})", est)
    K.cmp("upper-bound counts JSON", json.loads(m.group(1)) if m else None, {k: tot.get(k, 0) for k in
          ("A", "F", "G", "chk", "ev", "load", "rag_dev", "rag_test", "reload", "save", "test")})
    seg_re = {"1": r"^1 data", "2": r"^2 F stage", "3": r"^3 F-seq", "4": r"^4 F-rep4", "5": r"^5 F-rep1", "6": r"^6 F-cons",
              "7": r"^7 A-seq", "8": r"^8 selection", "TEST": r"^TEST \(after", "total": r"^total \(H"}
    for seg, rx in seg_re.items():
        m = re.search(rx + r".*?\s(\d+\.\d{3})\s+(\d+\.\d{3})", est, re.M)
        mine = (round(up_tot, 3), round(ex_tot, 3)) if seg == "total" else (round(seg_up[seg], 3), round(seg_ex[seg], 3))
        K.cmp(f"segment line {seg} (upper, expected)", (float(m.group(1)), float(m.group(2))) if m else None, mine)
        if seg in U:
            mt = re.search(rx + r".*upper terms (\{.*\})", est, re.M)
            K.cmp(f"segment line {seg} upper terms", json.loads(mt.group(1)) if mt else None, {k: v for k, v in U[seg].items()})
    K.cmp("share of the checks line (1 d.p.)", re.search(r"share of the checks in the upper bound: ([\d.]+)%", est).group(1), f"{100 * share:.1f}")
    m = re.search(r"upper ([\d.]+) h / 0\.875 = ([\d.]+) h -> H = ([\d.]+) h", est)
    K.cmp("H line (upper 4 d.p., /0.875 4 d.p., H)", m.groups(), (f"{up_tot:.4f}", f"{up_tot / 0.875:.4f}", f"{H}"))
    m = re.search(r"ST11 bound at this H: 0\.875 x 12\.5 = ([\d.]+) h; margin ([\d.]+) h", est)
    K.cmp("ST11 line (bound, margin 4 d.p.)", m.groups(), (f"{bound}", f"{margin:.4f}"))
    m = re.search(r"reaches the ST11 bound at t_chk = ([\d.]+) s \(v1b measured ([\d.]+) s\)", est)
    K.cmp("t_chk line (4 d.p.)", m.groups(), (f"{tchk_be:.4f}", f"{t['t_chk']:.4f}"))
    K.cmp("expected (2 d.p.) line", re.search(r"this script: expected ([\d.]+) h", est).group(1), f"{ex_tot:.2f}")
    m = re.search(r"GPU trial .*terms (\{.*\}) -> ([\d.]+) h", est)
    K.cmp("trial line (terms, hours)", (json.loads(m.group(1)), m.group(2)), (trial, f"{th:.3f}"))
    m = re.search(r"= (\d+) x ([\d.]+) GB = ([\d.]+) GB; suggestion >= (\d+) GB", est)
    K.cmp("disk line", m.groups(), (str(n_ckpt), "6.88", f"{gb}", str(sugg)))

    # ----------------------------------------------------------------------------------- G'6 protocol text
    print("\n== G'6. numbers written in protocol 6.2, 13 and 15 (staged tree) vs my values")
    s13 = proto[proto.index("## 13."):proto.index("## 14.")]
    s15 = proto[proto.index("## 15."):proto.index("## 16.")]
    s62 = proto[proto.index("### 6.2"):proto.index("### 6.3")]
    must = {
        "13 upper: S_max/3, 80 / 120": "每次的检查次数 S_max/3,S_max = 240 时 80、360 时 120;Z 30 步 3 次检查",
        "13 upper counts": (f"n_load {tot['load']}(N 1、F 阶段 1 3、A 9(模型与两个阶段的 base 副本)、TEST 的 N 1)、n_reload {tot['reload']}(段 2–7 共 18、TEST 21)、"
                            f"n_save {tot['save']}、n_F {tot['F']}、n_A {tot['A']}、n_chk {tot['chk']}、n_ev {tot['ev']}、n_rag_dev {tot['rag_dev']}、"
                            f"n_test {tot['test']}(N 与 21 个 checkpoint)、n_rag_test {tot['rag_test']}"),
        "13 expected runs": (f"F 阶段 1 {runs['F-stage1'][0]} 步 {runs['F-stage1'][1]} 次;F-seq {runs['F-seq'][0]} 步 {runs['F-seq'][1]} 次;"
                             f"F-rep4 {runs['F-rep4'][0]} 步 {runs['F-rep4'][1]} 次;A 阶段 1 {runs['A-stage1'][0]} 步 {runs['A-stage1'][1]} 次;"
                             f"A-seq {runs['A-seq'][0]} 步 {runs['A-seq'][1]} 次"),
        "13 F-rep1 / F-cons": (f"分别假定 {rep1[0]} 步 {rep1[1]} 次(读到与 F-seq 相同数量的批 2 句子)与 {cons[0]} 步 {cons[1]} 次"
                               f"(步数同 F 阶段 1;SB1 中 F-seq 终点的 Acq1 为 {a0_cons} ≥ 0.50,按第 6.2 节从第 3 步起每 3 步检查)"),
        "13 share": f"上限中学习量检查占 {100 * share:.1f}%",
        "13 expected 2 d.p.": f"预期值 {ex_tot:.2f} 小时在 Review Gate 粗算的 3.5–4.5 小时之内",
        "13 H": f"{up_tot:.3f} / 0.875 = {up_tot / 0.875:.3f} → **H = {H} 小时**(ST11 界限 {bound} 小时,余量 {margin:.3f} 小时)",
        "13 t_chk": f"上限达到界限的 t_chk 为 {tchk_be:.2f} 秒(v1b 实测 {t['t_chk']:.2f} 秒,高 {100 * (tchk_be / t['t_chk'] - 1):.1f}% 即达到)",
        "13 trial": f"估计 {th:.3f} 小时(5 次加载、84 个 F 步与 24 个 A 步、16 次检查、3 次保存、7 次重载、3 次完整评测、1 次 RAG DEV 评测、1 次 TEST 代码路径评测)",
        "13 disk": f"最多 {n_ckpt} 个:正式运行 21 个(F 阶段 1、F-seq、F-rep4、F-rep1、F-cons、A 阶段 1、A-seq 各 3)、预检 1 个、试跑 3 个,共 {gb} GB;建议租用 **≥ {sugg} GB**",
        "13 constants": "t_F 0.2075、t_A 0.3490、t_chk 15.9327、t_ev 122.3338(完整评测)、t_load 5.5233、t_save 18.9085、t_reload 20.5857、G 689.56",
        "13 kappa": f"κ = {kappa:.4f}(第 8 节)",
        "15 row 1": f"上限估算 {up_tot:.3f} 小时;预期 {ex_tot:.3f} 小时(第 13 节) | **{H} 小时**(第 13 节的规则;Task Order 三.12);该值下 ST11 的余量只有 {margin:.3f} 小时",
        "15 item 5": f"第 13 节:H = {H} 小时时 ST11 的余量只有 {margin:.3f} 小时",
        "6.2 a_0 rule": "a_0 ≥ 0.50 时该阶段从一开始就每 3 步检查(q = 3, 6, 9, …);否则如上从 q = 12 开始",
        "6.2 SB1 29/48": f"SB1 中 F-seq 终点的 Acq1 为 {a0_cons}",
    }
    where = {"6.2": s62, "13": s13, "15": s15}
    for label, frag in must.items():
        K.cmp(f"[{label}]", frag in where[label.split()[0]], True, width=40)
        if frag not in where[label.split()[0]]:
            print("      expected fragment:", frag)
    rows = re.findall(r"^  \| 段 ?([^|(]*?)(?:\(.*?\))? \| ([\d.*]+) \| ([\d.*]+) \|$", s13, re.M)
    print("  section 13 table rows:", rows)
    order = ["1", "2", "3", "4", "5", "6", "7", "8"]
    tab = {}
    for name, u, e in rows:
        tab[name.strip()] = (u.strip("*"), e.strip("*"))
    for seg in order:
        want = ("0", "0") if seg == "8" else (f"{seg_up[seg]:.3f}", f"{seg_ex[seg]:.3f}")
        K.cmp(f"section 13 table, segment {seg}", tab.get(seg), want, width=40)
    m = re.search(r"\| TEST\(Owner 批准之后\) \| ([\d.]+) \| ([\d.]+) \|", s13)
    K.cmp("section 13 table, TEST", m.groups() if m else None, (f"{seg_up['TEST']:.3f}", f"{seg_ex['TEST']:.3f}"), width=40)
    m = re.search(r"\| 合计\(计入 H\) \| \*\*([\d.]+)\*\* \| \*\*([\d.]+)\*\* \|", s13)
    K.cmp("section 13 table, total", m.groups() if m else None, (f"{up_tot:.3f}", f"{ex_tot:.3f}"), width=40)

    # ----------------------------------------------------------------------------------- G'7 sensitivity (report)
    print("\n== G'7. report only (no Executor value): the Z checks if protocol 6.2's a_0 rule were applied to Z")
    tot_z = dict(tot, chk=tot["chk"] + 3 * (z_if_62 - zchk))
    up_z = up_tot + 3 * (z_if_62 - zchk) * t["t_chk"] / 3600
    print(f"  Z with a0 >= 1/2 under 6.2: {z_if_62} checks per seed -> n_chk {tot_z['chk']}, upper {up_z:.4f} h, "
          f"0.875 x 12.5 = 10.9375 exceeded: {up_z > 10.9375}; H rule -> {math.ceil(up_z / 0.875 / 0.5) * 0.5} h")
    print("  (the protocol and ARM_SPACE fix Z's checks at 12, 24, 30 and the condition (ii) speaks of three checks;"
          " the numbers above use 3, as the Executor does)")
    K.result("G'")


if __name__ == "__main__":
    main()
