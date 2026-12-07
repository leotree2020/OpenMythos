#!/usr/bin/env python3
"""METRIX-E2B (Owner message metrix/e2b/tasks/E2B_THREE_IN_ONE_OWNER_MESSAGE.md, part A item 7): the compute estimate
with the check rule of item 1 and the S_max of item 3; upper bound and expected value per segment and per stage; H by
the rule of item 7; if H > 12 h (stop point 1): the contribution of each stage to the upper bound and how far one
S_max (or a combination) would have to be lowered to bring H back to 12 h. Pure arithmetic on CPU.

Constants (item 7): coarse check (480 questions) = the maximum of the SB2 coarse checks; target-batch check (240) =
the mean of the SB2 target-batch checks; all others from the E2 formal preflight record. kappa and the TEST ratios as
in E2 (protocol 13).
Inputs (committed): metrix/e2/results/preflight_record.json (preflight.measured_seconds);
  metrix/sandbox/sb2/results/sb2_result.json (runs[].checks[].seconds by kind; SANDBOX, not evidence);
  metrix/e2/audit/e2_selfcheck_values.json (rag.kappa_rag_over_plain).
Usage: python -I -B metrix/e2b/audit/e2b_compute_estimate.py
"""
import json
import math
from fractions import Fraction as Fr
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
PREFLIGHT = REPO / "metrix/e2/results/preflight_record.json"
SB2 = REPO / "metrix/sandbox/sb2/results/sb2_result.json"
SELFCHECK = REPO / "metrix/e2/audit/e2_selfcheck_values.json"

SEEDS = 3
S_MAX = {"F-stage1": 160, "A-stage1": 160, "F-seq": 120, "A-seq": 120, "F-rep1": 150, "F-rep4": 260, "F-cons": 100}
STAGE = {"F-stage1": 1, "A-stage1": 1, "F-seq": 2, "F-rep4": 2, "F-rep1": 2, "A-seq": 2, "F-cons": 3}
METHOD = {"F-stage1": "F", "F-seq": "F", "F-rep4": "F", "F-rep1": "F", "F-cons": "F", "A-stage1": "A", "A-seq": "A"}
MAX_FIRST = {"F-stage1": 78, "A-stage1": 78, "F-seq": 54, "A-seq": 48, "F-rep1": 55, "F-rep4": 126, "F-cons": 12}
T = {1: Fr(1, 2), 2: Fr(3, 10), 3: Fr(3, 10)}
STOP = Fr(4, 5)
COARSE = 6
Z_STEPS, Z_COARSE = 30, 3            # Z: 30 steps, checks at 6, 12, 18 on 480 questions (item 6)
TEST_RATIO = 1.26
RAG_TEST_QA_RATIO = 1.5
CKPT_GB = 6.88
FRACTION_H = 0.875
FACTOR = 1.15
H_OWNER_LIMIT = 12.0
SB2_KIND = {"F-stage1": "F-stage1", "A-stage1": "A-stage1", "F-seq.stage2": "F-seq", "A-seq.stage2": "A-seq",
            "F-rep1.stage2": "F-rep1", "F-rep4.stage2": "F-rep4", "F-cons.stage3": "F-cons"}


def constants():
    c = dict(json.loads(PREFLIGHT.read_text(encoding="utf-8"))["preflight"]["measured_seconds"])
    sb2 = json.loads(SB2.read_text(encoding="utf-8"))
    full = [ch["seconds"] for r in sb2["runs"] for ch in r["checks"] if ch["kind"] == "check_full"]
    tgt = [ch["seconds"] for r in sb2["runs"] for ch in r["checks"] if ch["kind"] == "check_target"]
    oth = [ch["seconds"] for r in sb2["runs"] for ch in r["checks"] if ch["kind"] == "check_other"]
    c["t_coarse"] = max(full)
    c["t_fine"] = sum(tgt) / len(tgt)
    info = {"coarse": (len(full), sum(full) / len(full), max(full)), "target": (len(tgt), sum(tgt) / len(tgt), max(tgt)),
            "other": (len(oth), sum(oth) / len(oth), max(oth))}
    kappa = float(json.loads(SELFCHECK.read_text(encoding="utf-8"))["rag"]["kappa_rag_over_plain"])
    return c, kappa, info, sb2


def run_terms(kind, steps, coarse, fine, other=0):
    m = METHOD[kind]
    return {m: steps, "coarse": coarse, "fine": fine + other}


def upper_run(kind, s_max, reading):
    """U1 (literal 'earliest possible switch'): T <= a0 is possible at every stage start (item 1c), so the per-step
    zone can start at step 1: S_max per-step checks, no coarse check (the largest count: a coarse check at 6 and then
    per-step from 7 gives 1 x 16.43 + (S_max - 6) x 8.08 s, less). U2 (information): the starting values recorded in
    E2 and SB2 (stage 1: N's Acq1 11/48 < 0.50; stage 2: about 0.02 < 0.30; stage 3: about 0.64 >= 0.30): stages 1
    and 2 switch at the earliest at the first coarse check (step 6): 1 coarse + (S_max - 6) per-step; stage 3: S_max
    per-step."""
    if reading == "U1" or STAGE[kind] == 3:
        return run_terms(kind, s_max, 0, s_max)
    return run_terms(kind, s_max, 1, s_max - COARSE)


def expected_runs(sb2):
    """New rule replayed on the SB2 records: coarse checks until the first coarse check with a >= T (or none if
    a0 >= T), then per step to the SB2 first a >= 0.80 (F-seq-707 and A-seq-707: step 48, the coarse check where SB2
    saw 0.80 crossed; the true first step is not known and is <= 48)."""
    out = {}
    for r in sb2["runs"]:
        kind = SB2_KIND[r["stage"]]
        tk = "acq1" if r["target"] == "Acq1" else "acq2"
        t = T[STAGE[kind]]
        a0 = Fr(r["start"]["a0"])
        if a0 >= t:
            sw, nco = 0, 0
        else:
            nco = 0
            for ch in r["checks"]:
                if ch["kind"] != "check_full":
                    continue
                nco += 1
                if Fr(ch[tk]) >= t:
                    sw = ch["step"]
                    break
        s_star = r["first_080"]["step"]
        out.setdefault(kind, []).append({"run": r["run"], "steps": s_star, "coarse": nco, "fine": s_star - sw,
                                         "switch": sw})
    return out


def segments(per_run, z=True):
    """per_run: kind -> list of 3 term dicts (one per seed). The fixed costs per segment are those of E2 (protocol 13;
    n_load 14, n_reload 39, n_save 21, n_ev 22, TEST: N and 21 checkpoints)."""
    def add(dst, src):
        for k, v in src.items():
            dst[k] = dst.get(k, 0) + v
    seg = {"1 data, preflight, N, RAG": {"G": 1, "load": 1, "ev": 1, "rag_dev": 1}}
    s2 = {"load": SEEDS, "save": SEEDS, "ev": SEEDS, "reload": SEEDS}
    for t in per_run["F-stage1"]:
        add(s2, t)
    if z:
        add(s2, {"F": SEEDS * Z_STEPS, "coarse": SEEDS * Z_COARSE})
    seg["2 F stage 1 x3 + Z x3"] = s2
    for i, kind in ((3, "F-seq"), (4, "F-rep4"), (5, "F-rep1"), (6, "F-cons")):
        s = {"reload": SEEDS, "save": SEEDS, "ev": SEEDS}
        for t in per_run[kind]:
            add(s, t)
        seg["%d %s x3" % (i, kind)] = s
    s7 = {"load": SEEDS * 3, "reload": SEEDS, "save": 2 * SEEDS, "ev": 2 * SEEDS}
    for kind in ("A-stage1", "A-seq"):
        for t in per_run[kind]:
            add(s7, t)
    seg["7 A-seq x3 (A stage 1 + stage 2)"] = s7
    seg["8 selection freeze record"] = {}
    seg["TEST (after the Owner's approval)"] = {"load": 1, "reload": 21, "test": 22, "rag_test": 1}
    return seg


def seconds(terms, c, kappa, factor=1.0):
    unit = {"G": c["G"], "load": c["t_load"], "reload": c["t_reload"], "save": c["t_save"], "F": c["t_F"],
            "A": c["t_A"], "coarse": factor * c["t_coarse"], "fine": factor * c["t_fine"], "ev": c["t_ev"],
            "rag_dev": kappa * c["t_ev"], "test": TEST_RATIO * c["t_ev"],
            "rag_test": RAG_TEST_QA_RATIO * kappa * c["t_ev"]}
    return sum(n * unit[k] for k, n in terms.items())


def hours(seg, c, kappa, factor=1.0):
    return sum(seconds(t, c, kappa, factor) for t in seg.values()) / 3600


def h_for(x):
    return math.ceil(x / FRACTION_H * 2) / 2


def h_of(seg, c, kappa):
    u, u2 = hours(seg, c, kappa), hours(seg, c, kappa, FACTOR)
    return u, u2, max(h_for(u), h_for(u2))


def totals(seg):
    out = {}
    for t in seg.values():
        for k, v in t.items():
            out[k] = out.get(k, 0) + v
    return out


def upper_seg(s_max, reading="U1", other=0):
    per = {k: [dict(upper_run(k, s_max[k], reading), **({"fine": upper_run(k, s_max[k], reading)["fine"] + other}))
               for _ in range(SEEDS)] for k in s_max}
    return segments(per)


def main():
    c, kappa, info, sb2 = constants()
    print("METRIX-E2B compute estimate (item 7 of part A; not a result). Constants:")
    print("  E2 formal preflight (%s: preflight.measured_seconds):" % PREFLIGHT.relative_to(REPO))
    for k in ("G", "t_F", "t_A", "t_ev", "t_load", "t_save", "t_reload"):
        print("    %-8s %.6f" % (k, c[k]))
    print("  SB2 (%s; SANDBOX, the measured basis):" % SB2.relative_to(REPO))
    for k, (n, mean, mx) in info.items():
        print("    %-7s checks n %3d  mean %.4f  max %.4f" % (k, n, mean, mx))
    print("    t_coarse = max of the coarse checks = %.4f s (item 7: 16.43); t_fine = mean of the target-batch checks"
          " = %.4f s (item 7: 8.08)" % (c["t_coarse"], c["t_fine"]))
    print("  kappa %.6f (E2 selfcheck); TEST evaluation %.2f x t_ev; RAG kappa x t_ev (DEV), %.1f x kappa x t_ev (TEST)"
          % (kappa, TEST_RATIO, RAG_TEST_QA_RATIO))
    print()
    print("Formula (hours): E = [ G + n_load t_load + n_reload t_reload + n_save t_save + n_F t_F + n_A t_A")
    print("   + n_coarse t_coarse + n_fine t_fine + n_ev t_ev + n_rag_dev kappa t_ev + n_test 1.26 t_ev")
    print("   + n_rag_test 1.5 kappa t_ev ] / 3600   (E2 protocol 13 with t_chk split into the two kinds of check)")

    print()
    print("S_max (item 3) and the largest first step with a >= 0.80 in SB1, SB2 and the E2 formal run (item 4):")
    for k in S_MAX:
        print("  %-9s S_max %3d  largest %3d  ratio %.3f  (>= 2: %s)" % (k, S_MAX[k], MAX_FIRST[k],
                                                                       S_MAX[k] / MAX_FIRST[k], S_MAX[k] >= 2 * MAX_FIRST[k]))

    res = {}
    for reading in ("U1", "U2"):
        seg = upper_seg(S_MAX, reading)
        u, u2, h = h_of(seg, c, kappa)
        res[reading] = (seg, u, u2, h)
    ex = expected_runs(sb2)
    ex_per = {}
    print()
    print("Expected per training run (SB2 steps, new rule):")
    for k in S_MAX:
        lst = ex[k]
        for e in lst:
            print("  %-9s %-14s switch %3d  coarse %2d  per-step %3d  steps %3d" % (
                k, e["run"], e["switch"], e["coarse"], e["fine"], e["steps"]))
        if len(lst) == SEEDS:
            chosen = lst
        else:
            chosen = [lst[0]] * SEEDS
        ex_per[k] = [run_terms(k, e["steps"], e["coarse"], e["fine"]) for e in chosen]
    print("  (F stage 1: the three SB2 seeds 707, 808, 909 stand for the three formal seeds; the other stages: the one"
          " SB2 run x 3)")
    ex_seg = segments(ex_per)
    e_h = hours(ex_seg, c, kappa)

    print()
    for reading in ("U1", "U2"):
        seg, u, u2, h = res[reading]
        print("Upper bound %s: counts %s" % (reading, json.dumps(totals(seg), sort_keys=True)))
    print("Expected:       counts %s" % json.dumps(totals(ex_seg), sort_keys=True))
    print()
    seg1 = res["U1"][0]
    seg2 = res["U2"][0]
    print("%-36s %10s %10s %10s" % ("segment (hours)", "upper U1", "upper U2", "expected"))
    for name in seg1:
        print("%-36s %10.3f %10.3f %10.3f" % (name, seconds(seg1[name], c, kappa) / 3600,
                                              seconds(seg2[name], c, kappa) / 3600,
                                              seconds(ex_seg[name], c, kappa) / 3600))
    print("%-36s %10.3f %10.3f %10.3f" % ("total (H counts all of these)", res["U1"][1], res["U2"][1], e_h))
    tt = totals(seg1)
    print("share of the checks in upper U1: %.1f%%" % (100 * (tt["coarse"] * c["t_coarse"] + tt["fine"] * c["t_fine"])
                                                      / 3600 / res["U1"][1]))

    print()
    print("H (item 7): smallest multiple of 0.5 h with upper <= 0.875 H, also with both check times x 1.15")
    for reading in ("U1", "U2"):
        _seg, u, u2, h = res[reading]
        print("  %s: upper %.4f h / 0.875 = %.4f -> %.1f; with checks x 1.15 upper %.4f h / 0.875 = %.4f -> %.1f;"
              " H = %.1f h (Owner limit %.1f h: %s)" % (reading, u, u / FRACTION_H, h_for(u), u2, u2 / FRACTION_H,
                                                        h_for(u2), h, H_OWNER_LIMIT,
                                                        "within" if h <= H_OWNER_LIMIT else "EXCEEDED -> stop point 1"))
    print("  expected %.4f h (information; not used for H or ST11)" % e_h)

    # ------------------------------------------------------------------ contributions and reductions
    print()
    print("Contribution of each stage to upper U1 (3 seeds; training steps + checks; hours; and with checks x 1.15):")
    unit = {}
    for k in S_MAX:
        t = run_terms(k, S_MAX[k], 0, S_MAX[k])
        a = SEEDS * seconds(t, c, kappa) / 3600
        b = SEEDS * seconds(t, c, kappa, FACTOR) / 3600
        unit[k] = SEEDS * (c["t_" + METHOD[k]] + FACTOR * c["t_fine"])
        print("  %-9s S_max %3d  %.3f h  (x1.15: %.3f h)  one step of S_max (3 seeds, x1.15 checks) = %.2f s"
              % (k, S_MAX[k], a, b, unit[k]))
    fixed = hours({kk: v for kk, v in seg1.items()}, c, kappa, FACTOR)
    limit_h = FRACTION_H * H_OWNER_LIMIT
    excess = (res["U1"][2] - limit_h) * 3600
    print("  U1 with checks x 1.15 = %.4f h; for H <= %.1f h it must be <= 0.875 x %.1f = %.4f h: excess %.1f s"
          % (res["U1"][2], H_OWNER_LIMIT, H_OWNER_LIMIT, limit_h, excess))
    print()
    print("Lowering one S_max alone (U1; the other S_max as in item 3); 'floor' = 2 x the largest first step (item 4):")
    for k in ("F-stage1", "F-seq", "F-rep4", "F-rep1", "F-cons", "A-seq"):
        keys = ("F-stage1", "A-stage1") if k == "F-stage1" else (k,)
        per_step = sum(unit[kk] for kk in keys)
        need = math.ceil(excess / per_step)
        new = S_MAX[k] - need
        floor = 2 * MAX_FIRST[k]
        sm = dict(S_MAX)
        for kk in keys:
            sm[kk] = new
        _s, u, u2, h = (None,) + h_of(upper_seg(sm, "U1"), c, kappa)
        print("  %-22s %3d -> %3d (-%d)  floor %3d  %s  -> upper %.4f h, x1.15 %.4f h, H %.1f h"
              % ("stage 1 (F and A)" if k == "F-stage1" else k, S_MAX[k], new, need, floor,
                 "above the floor" if new >= floor else "BELOW the floor", u, u2, h))
    print()
    print("Combinations (U1):")
    combos = [
        ("all S_max at the floor 2 x largest first step", {"F-stage1": 156, "A-stage1": 156, "F-seq": 108, "A-seq": 96,
                                                          "F-rep1": 110, "F-rep4": 252, "F-cons": 24}),
        ("F-rep1 110 and F-cons 60", dict(S_MAX, **{"F-rep1": 110, "F-cons": 60})),
        ("F-rep1 110 and A-seq 100", dict(S_MAX, **{"F-rep1": 110, "A-seq": 100})),
        ("F-cons 50", dict(S_MAX, **{"F-cons": 50})),
    ]
    for label, sm in combos:
        _s, u, u2, h = (None,) + h_of(upper_seg(sm, "U1"), c, kappa)
        print("  %-48s %s -> upper %.4f h, x1.15 %.4f h, H %.1f h" % (
            label, json.dumps({k: sm[k] for k in S_MAX}), u, u2, h))

    # ------------------------------------------------------------------ the proposal of the stop report
    print()
    print("Proposal of the stop report (scoring the non-target batch once at s*, 240 questions, t_fine):")
    for reading in ("U1",):
        seg = upper_seg(S_MAX, reading, other=1)
        u, u2, h = h_of(seg, c, kappa)
        print("  %s + 21 other-batch scorings: upper %.4f h, x1.15 %.4f h, H %.1f h" % (reading, u, u2, h))
    ex_per_o = {k: [dict(t, fine=t["fine"] + 1) for t in v] for k, v in ex_per.items()}
    print("  expected + 21 other-batch scorings: %.4f h" % hours(segments(ex_per_o), c, kappa))
    u2o = h_of(upper_seg(S_MAX, "U1", other=1), c, kappa)[1]
    exo = (u2o - limit_h) * 3600
    print("  excess over 0.875 x 12 h with the proposal: %.1f s" % exo)
    for label, sm in (("F-cons alone", None), ("F-rep1 110 and F-cons", "F-rep1")):
        base = dict(S_MAX)
        if sm:
            base["F-rep1"] = 110
        rest = (h_of(upper_seg(base, "U1", other=1), c, kappa)[1] - limit_h) * 3600
        need = max(0, math.ceil(rest / unit["F-cons"]))
        base["F-cons"] = S_MAX["F-cons"] - need
        u, u2, h = h_of(upper_seg(base, "U1", other=1), c, kappa)
        print("  %-24s F-rep1 %d, F-cons %d (floor 24) -> upper %.4f h, x1.15 %.4f h, H %.1f h"
              % (label, base["F-rep1"], base["F-cons"], u, u2, h))

    # ------------------------------------------------------------------ trial and disk
    print()
    e2_trial = {"load": 5, "F": 7 * 12, "A": 2 * 12, "coarse": 16, "save": 3, "reload": 7, "ev": 3, "rag_dev": 1,
                "test": 1}
    new_trial = dict(e2_trial, fine=7 * 5)
    print("GPU trial (segment T; not counted in H; limit 0.5 h): E2 content (16 checks at steps 6 and 12) %.3f h;"
          " with per-step target-batch checks at steps 7-11 in the 7 trained parts that check (35 per-step checks)"
          " %.3f h; E2's measured trial (redo_01) 0.301 h + 35 x t_fine = %.3f h"
          % (seconds(e2_trial, c, kappa) / 3600, seconds(new_trial, c, kappa) / 3600,
             (1082.083349943161 + 35 * c["t_fine"]) / 3600))
    n_ckpt = 7 * SEEDS + 1 + 3
    gb = n_ckpt * CKPT_GB
    print("Disk: %d full FP32 checkpoints (21 formal, 1 preflight, 3 trial) x %.2f GB = %.1f GB; suggestion >= %d GB"
          " (x 1.2, rounded up to 50 GB); unchanged from E2" % (n_ckpt, CKPT_GB, gb, math.ceil(gb * 1.2 / 50) * 50))
    print("RESULT: DONE")


if __name__ == "__main__":
    main()
