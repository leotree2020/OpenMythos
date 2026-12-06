"""data-auditor round 1, item G: GPU-time formula of protocol 13 recomputed from the protocol text, the v1b
preflight constants (metrix/e1-v1b/results/preflight_record.json) and the SB1 check records
(metrix/sandbox/sb1/results/sb1_result.json, read with the E2 check rule). kappa is taken from my own RAG
recomputation (da_r1_h_rag.py) when its output exists, and the Executor's kappa is also shown.
Run:
  /tmp/claude-0/s/640774189447/scratchpad/venv/bin/python -B metrix/e2/audit/da_r1_g_compute.py
"""
import json
import math
import os
from fractions import Fraction as Fr

REPO = "/home/user/OpenMythos"
FAILS = []


def expect(label, got, want, tol=None):
    ok = (abs(got - want) <= tol) if tol is not None else got == want
    if not ok:
        FAILS.append(label)
    print(f"  {label:<60} {got}  {'== protocol/Executor' if ok else 'MISMATCH; protocol/Executor: ' + str(want)}")


def checks_upper(s_max, coarse=12, fine=3):
    # protocol 6.2 worst case: first check (q = 12) already a >= 0.50, then every 3 steps to S_max
    return (s_max - coarse) // fine + 1


def checks_e2_rule(q0, s_star, coarse=12, fine=3):
    assert q0 % coarse == 0 and (s_star - q0) % fine == 0
    return q0 // coarse + (s_star - q0) // fine


def sb1_read(arm, stage, target):
    """q0 = first coarse check (multiple of 12) with a >= 1/2; s* = first check with a >= 4/5 (E2 rule 6.2/6.3)."""
    d = json.load(open(f"{REPO}/metrix/sandbox/sb1/results/sb1_result.json", encoding="utf-8"))
    a = next(x for x in d["arms"] if x["arm"] == arm)
    ch = [(c["step"], Fr(c[target])) for c in a["checks"] if c["stage"] == stage]
    q0 = next(q for q, v in ch if q % 12 == 0 and v >= Fr(1, 2))
    # make sure every coarse check before q0 is below 1/2 and present
    assert all(v < Fr(1, 2) for q, v in ch if q < q0) and [q for q, _ in ch if q < q0] == list(range(12, q0, 12))
    s = next(q for q, v in ch if v >= Fr(4, 5))
    return q0, s, dict(ch)


def main():
    pf = json.load(open(f"{REPO}/metrix/e1-v1b/results/preflight_record.json", encoding="utf-8"))["preflight"]["measured_seconds"]
    C = {k: pf[k] for k in ("t_F", "t_A", "t_chk", "t_ev", "t_load", "t_save", "t_reload", "G")}
    arm_all = json.load(open(f"{REPO}/metrix/e2/ARM_SPACE.json", encoding="utf-8"))
    arm = arm_all["compute"]
    print("== G0. constants (v1b preflight_record.json preflight.measured_seconds) vs ARM_SPACE.compute.constants_seconds")
    for k, v in C.items():
        expect(k, v, arm["constants_seconds"][k])
    kappa_exec = float(arm["kappa_rag"])
    kp = "/home/user/OpenMythos/metrix/e2/audit/da_r1_h_rag_values.json"
    kappa_mine = json.load(open(kp))["kappa_variant_full_inputs"] if os.path.exists(kp) else None
    print(f"  kappa: Executor {kappa_exec}; mine (da_r1_h_rag.py) {kappa_mine}")
    kappa = kappa_exec
    t = C

    def hours(n):
        s = (n.get("G", 0) * t["G"] + n.get("load", 0) * t["t_load"] + n.get("reload", 0) * t["t_reload"]
             + n.get("save", 0) * t["t_save"] + n.get("F", 0) * t["t_F"] + n.get("A", 0) * t["t_A"]
             + n.get("chk", 0) * t["t_chk"] + n.get("ev", 0) * t["t_ev"] + n.get("rag_dev", 0) * kappa * t["t_ev"]
             + n.get("test", 0) * 1.26 * t["t_ev"] + n.get("rag_test", 0) * 1.5 * kappa * t["t_ev"])
        return s / 3600

    print("\n== G1. checks per run under protocol 6.2 (upper bound) and S_max of protocol 5.2")
    c240, c360 = checks_upper(240), checks_upper(360)
    expect("checks to S_max 240", c240, 77)
    expect("checks to S_max 360", c360, 117)
    expect("S_max multiples of 12 and 3", all(s % 12 == 0 and s % 3 == 0 for s in (240, 360)), True)
    zchk = len([q for q in (12, 24) if q <= 30]) + 1  # Z: protocol 6.2 checks at 12, 24 plus the step-30 check
    expect("Z checks (12, 24, 30)", zchk, 3)

    # ---------------- upper counts per segment (own derivation from protocol 12/13)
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
    print("\n== G2. upper-bound counts (own) vs ARM_SPACE.compute.upper_counts")
    for k in ("G", "load", "reload", "save", "F", "A", "chk", "ev", "rag_dev", "test", "rag_test"):
        expect(f"n_{k}", tot.get(k, 0), arm["upper_counts"][k])

    # ---------------- expected counts from SB1 (E2 rule)
    print("\n== G3. SB1 records read with the E2 check rule (q0: first multiple-of-12 check with a >= 1/2; s*: first a >= 4/5)")
    sb = {}
    for name, (sarm, stage, target) in {"F-stage1": ("F-seq", 1, "acq1"), "F-seq": ("F-seq", 2, "acq2"),
                                         "F-rep4": ("F-replay", 2, "acq2"), "A-stage1": ("A-seq", 1, "acq1"),
                                         "A-seq": ("A-seq", 2, "acq2")}.items():
        q0, s, ch = sb1_read(sarm, stage, target)
        n = checks_e2_rule(q0, s)
        sb[name] = (s, n, q0)
        print(f"  {name:<9} (SB1 {sarm} stage {stage}, {target}): q0 {q0}, s* {s} (a = {ch[s]} = {float(ch[s]):.4f}), "
              f"checks under the E2 rule {n}")
    expect("F-stage1 (steps, checks)", sb["F-stage1"][:2], (78, 17))
    expect("F-seq (steps, checks)", sb["F-seq"][:2], (54, 9))
    expect("F-rep4 (steps, checks)", sb["F-rep4"][:2], (126, 30))
    expect("A-stage1 (steps, checks)", sb["A-stage1"][:2], (60, 11))
    expect("A-seq (steps, checks)", sb["A-seq"][:2], (42, 5))
    # F-rep1 assumption: as many batch-2 sentences as F-seq (54 x 8), next E2 check step after q0 36
    need = 54 * 8 / 7
    q = 36
    while q < need:
        q += 3
    expect("F-rep1 assumed (steps, checks) [as many batch-2 sentences as F-seq]", (q, checks_e2_rule(36, q)), (63, 12))
    print("  F-cons assumed = F stage 1 (78, 17) (protocol 13)")
    print("  note: the E2 rule checks every 3 steps where SB1 checked every 6, so s* under E2 can be 3 steps earlier;"
          " the expected values are a reading, not a prediction")
    fs, fc = sb["F-stage1"][:2]
    E = {
        "1": U["1"],
        "2": {"F": 3 * fs + 3 * 30, "chk": 3 * fc + 3 * zchk, "ev": 3, "load": 3, "reload": 3, "save": 3},
        "3": {"F": 3 * sb["F-seq"][0], "chk": 3 * sb["F-seq"][1], "ev": 3, "reload": 3, "save": 3},
        "4": {"F": 3 * sb["F-rep4"][0], "chk": 3 * sb["F-rep4"][1], "ev": 3, "reload": 3, "save": 3},
        "5": {"F": 3 * 63, "chk": 3 * 12, "ev": 3, "reload": 3, "save": 3},
        "6": {"F": 3 * 78, "chk": 3 * 17, "ev": 3, "reload": 3, "save": 3},
        "7": {"A": 3 * (sb["A-stage1"][0] + sb["A-seq"][0]), "chk": 3 * (sb["A-stage1"][1] + sb["A-seq"][1]),
              "ev": 6, "load": 9, "reload": 3, "save": 6},
        "8": {},
        "TEST": U["TEST"],
    }
    print("\n== G4. hours per segment (upper / expected), own formula evaluation vs protocol 13 table / ARM_SPACE")
    up_tot = ex_tot = 0.0
    for seg in U:
        u, e = hours(U[seg]), hours(E[seg])
        up_tot += u
        ex_tot += e
        ok_u = round(u, 3) == arm["upper_hours"][seg]
        ok_e = round(e, 3) == arm["expected_hours"][seg]
        if not (ok_u and ok_e):
            FAILS.append("segment " + seg)
        print(f"  segment {seg:<5} upper {u:7.4f} h (Executor {arm['upper_hours'][seg]}) {'ok' if ok_u else 'DIFF'} | "
              f"expected {e:7.4f} h (Executor {arm['expected_hours'][seg]}) {'ok' if ok_e else 'DIFF'}")
    expect("upper total (3 d.p.)", round(up_tot, 3), arm["upper_hours"]["total"])
    expect("expected total (3 d.p.)", round(ex_tot, 3), arm["expected_hours"]["total"])
    share = tot["chk"] * t["t_chk"] / (up_tot * 3600)
    expect("share of the checks in the upper bound (%, 1 d.p.)", round(100 * share, 1), 73.1)
    H = math.ceil(up_tot / 0.875 / 0.5) * 0.5
    expect("H suggestion (smallest 0.5 h multiple with upper <= 0.875 H)", H, arm_all["gpu"]["H_suggestion_hours"])
    print(f"    upper / 0.875 = {up_tot / 0.875:.4f} h")
    expect("ST11 bound 0.875 H", 0.875 * H, 10.9375)
    expect("ST11 margin (h, 3 d.p.)", round(0.875 * H - up_tot, 3), 0.367)
    tchk_be = (0.875 * H * 3600 - (up_tot * 3600 - tot["chk"] * t["t_chk"])) / tot["chk"]
    expect("t_chk at which the upper bound reaches 0.875 H (s, 2 d.p.)", round(tchk_be, 2), 16.69)
    print(f"  Review Gate rough estimate 3.5-4.5 h; expected total {ex_tot:.3f} h inside: {3.5 <= ex_tot <= 4.5}")

    print("\n== G5. GPU trial (segment T, protocol 12), own count from the segment-T text")
    T = {"load": 1 + 1 + 2 + 1, "F": 12 + 12 + 4 * 12 + 12, "A": 12 + 12, "chk": 2 + 4 * 2 + 2 + 2 + 2,
         "save": 3, "reload": 4 + 1 + 1 + 1, "ev": 3, "rag_dev": 1, "test": 1}
    print("  terms:", T)
    expect("trial hours (3 d.p.)", round(hours(T), 3), arm["trial_hours"])
    print("  trial limit 0.5 h; estimate below limit:", hours(T) < 0.5)

    print("\n== G6. disk")
    pf_all = json.load(open(f"{REPO}/metrix/e1-v1b/results/preflight_record.json", encoding="utf-8"))["preflight"]
    gb = pf_all["checkpoint"]["bytes"] / 1e9
    print(f"  v1b checkpoint bytes {pf_all['checkpoint']['bytes']} = {gb:.3f} GB")
    n_ckpt = 21 + 1 + 3
    total_gb = round(n_ckpt * 6.88, 1)
    sugg = math.ceil(total_gb * 1.2 / 50) * 50
    expect("checkpoints (21 formal + 1 preflight + 3 trial)", n_ckpt, arm["disk"]["checkpoints"])
    expect("total GB (x 6.88)", total_gb, arm["disk"]["total_gb"])
    expect("suggestion GB (x 1.2, up to 50)", sugg, arm["disk"]["suggestion_gb"])

    print("\n== G7. sensitivity to the definition of kappa (my RAG recomputation, da_r1_h_rag_values.json)")
    if os.path.exists(kp):
        hv = json.load(open(kp))
        tk = hv["tokens"]
        for name, kv in (("full inputs summed over 4 candidates (= Executor's)", tk["full_rag"] / tk["full_plain"]),
                         ("context chat(q) + 'The answer is' only", tk["ctx_rag"] / tk["ctx_plain"]),
                         ("chat(q) only", tk["chat_rag"] / tk["chat_plain"])):
            kappa = kv
            up2 = sum(hours(U[s_]) for s_ in U)
            ex2 = sum(hours(E[s_]) for s_ in E)
            print(f"  kappa {kv:.6f} ({name}): upper {up2:.4f} h, expected {ex2:.4f} h, "
                  f"H rule -> {math.ceil(up2 / 0.875 / 0.5) * 0.5} h")
        kappa = kappa_exec
    print("\n== G8. protocol section S table values vs sb1_result.json (SANDBOX record; comparison only)")
    sbr = json.load(open(f"{REPO}/metrix/sandbox/sb1/results/sb1_result.json", encoding="utf-8"))
    arms = {a["arm"]: a for a in sbr["arms"]}

    def chk(armname, stage, step, key):
        return Fr(next(c[key] for c in arms[armname]["checks"] if c["stage"] == stage and c["step"] == step))
    expect("SB1 plan: coarse / fine interval", (sbr["plan"]["coarse"], sbr["plan"]["fine"]), (12, 6))
    expect("F stage-1 Acq1 at 78 (4 d.p.)", round(float(chk("F-seq", 1, 78, "acq1")), 4), 0.8208)
    expect("A stage-1 Acq1 at 60 (4 d.p.)", round(float(chk("A-seq", 1, 60, "acq1")), 4), 0.8417)
    expect("A-seq stage-2 Acq2 at 24 -> 36 (2 d.p.)", (round(float(chk("A-seq", 2, 24, "acq2")), 2), round(float(chk("A-seq", 2, 36, "acq2")), 2)), (0.22, 0.73))
    expect("F-seq Acq1 at stage-2 reach (54) (4 d.p.)", round(float(chk("F-seq", 2, 54, "acq1")), 4), 0.6042)
    expect("F-seq forgetting (3 d.p.)", round(float(chk("F-seq", 2, 54, "acq1") - chk("F-seq", 1, 78, "acq1")), 3), -0.217)
    expect("A-seq Acq1 at stage-2 reach (42) (4 d.p.)", round(float(chk("A-seq", 2, 42, "acq1")), 4), 0.5958)
    expect("A-seq forgetting (3 d.p.)", round(float(chk("A-seq", 2, 42, "acq1") - chk("A-seq", 1, 60, "acq1")), 3), -0.246)
    expect("replay Acq1 at stage-2 reach (126)", float(chk("F-replay", 2, 126, "acq1")), 0.825)
    expect("stage-1-end Acq2 F / A (4 d.p.)", (round(float(chk("F-seq", 1, 78, "acq2")), 4), round(float(chk("A-seq", 1, 60, "acq2")), 4)), (0.025, 0.0167))
    expect("N Acq2 (4 d.p.)", round(float(Fr(sbr["n_evaluation"]["acq2"])), 4), 0.2125)
    expect("GPU seconds F-seq / F-replay / A-seq (rounded)", tuple(round(arms[a]["gpu_seconds"]) for a in ("F-seq", "F-replay", "A-seq")), (739, 925, 679))
    expect("max max_memory_reserved (A-seq)", max(a["memory"]["max_memory_reserved"] for a in sbr["arms"]), 57023660032)
    print(f"    (57023660032 / 85094825984 total memory of the v1b preflight device = {57023660032 / 85094825984:.3f})")
    print("\nITEM G RESULT:", "ALL EQUAL" if not FAILS else "MISMATCHES: " + ", ".join(FAILS))


if __name__ == "__main__":
    main()
