#!/usr/bin/env python3
"""METRIX-E2 protocol authoring: Task Order V1.0 part 四 item 5 (the numbers of part 三 item 12): GPU-time formula,
upper bound and expected value per segment, the GPU trial, the suggested H and the suggested disk.

Pure arithmetic on CPU. Inputs (both committed):
  metrix/e1-v1b/results/preflight_record.json  preflight.measured_seconds (v1b measured constants, NVIDIA A100)
  metrix/e2/audit/e2_selfcheck_values.json      rag.kappa_rag_over_plain (RAG / plain QA input tokens on E2 DEV)
Usage: python -I -B metrix/e2/audit/e2_compute_estimate.py
"""
import json
import math
from fractions import Fraction
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
PREFLIGHT = REPO / "metrix" / "e1-v1b" / "results" / "preflight_record.json"
SELFCHECK = Path(__file__).resolve().parent / "e2_selfcheck_values.json"

SEEDS = 3
S_MAX = {"F-stage1": 240, "F-seq": 240, "F-rep4": 360, "F-rep1": 240, "F-cons": 240, "A-stage1": 240, "A-seq": 240}
COARSE, FINE = 12, 3
Z_STEPS, Z_CHECKS = 30, 3            # Z: checks at steps 12, 24 (schedule) and 30 (end)
TEST_RATIO = 1.26                    # full TEST evaluation / full DEV evaluation (v1 section 12, v1b unchanged)
RAG_TEST_QA_RATIO = 1.5              # TEST-QA questions / DEV-QA questions (960 / 640)
CKPT_GB = 6.88                       # one full FP32 checkpoint (v1b section 12)
FRACTION_H = Fraction(7, 8)          # ST11 bound = 0.875 x H

# expected step and check counts per training run (SB1 seed 707, metrix/sandbox/sb1/results/sb1_result.json, read
# with the E2 check rule: coarse every 12 steps while the target batch's a < 0.50, then every 3 steps)
EXPECTED = {
    "F-stage1": (78, 17, "SB1 F stage 1: a >= 0.50 first at step 36, Acq1 >= 0.80 first at step 78"),
    "F-seq": (54, 9, "SB1 F-seq stage 2: a >= 0.50 first at 36, Acq2 >= 0.80 first at 54"),
    "F-rep4": (126, 30, "SB1 F-replay (4 + 4) stage 2: a >= 0.50 first at 48, Acq2 >= 0.80 first at 126"),
    "F-rep1": (63, 12, "no SB1 run; assumption: reached when it has read as many batch-2 sentences as F-seq "
                       "(54 x 8 = 432; 432 / 7 = 61.7 -> next check step 63), a >= 0.50 first at 36"),
    "F-cons": (78, 26, "no SB1 run; assumption: stage 3 takes as many steps as F stage 1 (78); SB1's F-seq end Acq1 "
                       "29/48 >= 0.50, so a check every 3 steps from step 3 (protocol 6.2): 26 checks"),
    "A-stage1": (60, 11, "SB1 A stage 1: a >= 0.50 first at 36, Acq1 >= 0.80 first at 60"),
    "A-seq": (42, 5, "SB1 A-seq stage 2: a >= 0.50 first at 36, Acq2 >= 0.80 first at 42"),
}


def max_checks(s_max):
    """Upper bound of the checks of one training run: the stage starts with a_0 >= 0.50 (protocol 6.2), so a check
    every 3 steps from step 3 to S_max: S_max / 3 (more than 1 + (S_max - 12) / 3 when the first check is at step 12)."""
    assert s_max % FINE == 0 and s_max % COARSE == 0
    return s_max // FINE


def segment_terms(steps, checks):
    """GPU terms per segment: {segment: {term: count}}. steps / checks: {run kind: per-run value}."""
    seg = {}
    seg["1 data, preflight, N, RAG"] = {"G": 1, "load": 1, "ev": 1, "rag_dev": 1}
    seg["2 F stage 1 x3 + Z x3"] = {"load": SEEDS, "F": SEEDS * steps["F-stage1"] + SEEDS * Z_STEPS,
                                     "chk": SEEDS * checks["F-stage1"] + SEEDS * Z_CHECKS, "save": SEEDS,
                                     "ev": SEEDS, "reload": SEEDS}
    for i, kind in ((3, "F-seq"), (4, "F-rep4"), (5, "F-rep1"), (6, "F-cons")):
        seg["%d %s x3" % (i, kind)] = {"reload": SEEDS, "F": SEEDS * steps[kind], "chk": SEEDS * checks[kind],
                                       "save": SEEDS, "ev": SEEDS}
    seg["7 A-seq x3 (A stage 1 + stage 2)"] = {
        "load": SEEDS * 3, "reload": SEEDS, "A": SEEDS * (steps["A-stage1"] + steps["A-seq"]),
        "chk": SEEDS * (checks["A-stage1"] + checks["A-seq"]), "save": 2 * SEEDS, "ev": 2 * SEEDS}
    seg["8 selection freeze record"] = {}
    seg["TEST (after the Owner's approval)"] = {"load": 1, "reload": 21, "test": 22, "rag_test": 1}
    return seg


def seconds(terms, c, kappa):
    unit = {"G": c["G"], "load": c["t_load"], "reload": c["t_reload"], "save": c["t_save"], "F": c["t_F"],
            "A": c["t_A"], "chk": c["t_chk"], "ev": c["t_ev"], "rag_dev": kappa * c["t_ev"],
            "test": TEST_RATIO * c["t_ev"], "rag_test": RAG_TEST_QA_RATIO * kappa * c["t_ev"]}
    return sum(n * unit[k] for k, n in terms.items())


def main():
    pre = json.loads(PREFLIGHT.read_text(encoding="utf-8"))
    c = pre["preflight"]["measured_seconds"]
    kappa = float(json.loads(SELFCHECK.read_text(encoding="utf-8"))["rag"]["kappa_rag_over_plain"])
    print("METRIX-E2 compute estimate (authoring; not a result). Constants: v1b preflight measured seconds")
    print("(%s: preflight.measured_seconds):" % PREFLIGHT.relative_to(REPO))
    for k in ("t_F", "t_A", "t_chk", "t_ev", "t_load", "t_save", "t_reload", "G"):
        print("  %-9s %.6f" % (k, c[k]))
    print("  kappa     %.6f  (RAG / plain QA input tokens on E2 DEV, e2_selfcheck_values.json)" % kappa)
    print("  TEST evaluation = %.2f x t_ev; RAG evaluation = kappa x t_ev (DEV), %.1f x kappa x t_ev (TEST)"
          % (TEST_RATIO, RAG_TEST_QA_RATIO))
    print()
    print("Formula (hours): E = [ G + n_load*t_load + n_reload*t_reload + n_save*t_save + n_F*t_F + n_A*t_A")
    print("                      + n_chk*t_chk + n_ev*t_ev + n_rag_dev*kappa*t_ev + n_test*1.26*t_ev")
    print("                      + n_rag_test*1.5*kappa*t_ev ] / 3600")

    up_steps = dict(S_MAX)
    up_checks = {k: max_checks(v) for k, v in S_MAX.items()}
    ex_steps = {k: v[0] for k, v in EXPECTED.items()}
    ex_checks = {k: v[1] for k, v in EXPECTED.items()}
    print()
    print("Per training run (upper bound: to S_max, a check every 3 steps from step 3):")
    for k in S_MAX:
        print("  %-9s upper %3d steps, %3d checks | expected %3d steps, %2d checks  (%s)" % (
            k, up_steps[k], up_checks[k], ex_steps[k], ex_checks[k], EXPECTED[k][2]))

    up = segment_terms(up_steps, up_checks)
    ex = segment_terms(ex_steps, ex_checks)
    total_terms = {}
    for t in up.values():
        for k, n in t.items():
            total_terms[k] = total_terms.get(k, 0) + n
    print()
    print("Upper-bound counts (whole formal run incl. TEST):", json.dumps(total_terms, sort_keys=True))
    print()
    print("%-40s %14s %14s" % ("segment", "upper (h)", "expected (h)"))
    tu = te = 0.0
    seg_out = {}
    for name in up:
        su, se = seconds(up[name], c, kappa) / 3600, seconds(ex[name], c, kappa) / 3600
        tu, te = tu + su, te + se
        seg_out[name] = (su, se)
        print("%-40s %14.3f %14.3f   upper terms %s" % (name, su, se, json.dumps(up[name], sort_keys=True)))
    print("%-40s %14.3f %14.3f" % ("total (H counts all of these)", tu, te))
    chk_share = seconds({"chk": total_terms["chk"]}, c, kappa) / 3600 / tu
    print("share of the checks in the upper bound: %.1f%%" % (100 * chk_share))

    h = math.ceil(tu / float(FRACTION_H) * 2) / 2
    print()
    print("H suggestion (smallest multiple of 0.5 h with upper <= 0.875 x H): upper %.4f h / 0.875 = %.4f h -> H = %.1f h"
          % (tu, tu / float(FRACTION_H), h))
    print("  ST11 bound at this H: 0.875 x %.1f = %.4f h; margin %.4f h" % (h, float(FRACTION_H) * h,
                                                                         float(FRACTION_H) * h - tu))
    other = tu * 3600 - total_terms["chk"] * c["t_chk"]
    t_chk_edge = (float(FRACTION_H) * h * 3600 - other) / total_terms["chk"]
    print("  with the other constants as measured in v1b, the upper bound reaches the ST11 bound at t_chk = %.4f s "
          "(v1b measured %.4f s)" % (t_chk_edge, c["t_chk"]))
    print("  Review Gate rough estimate (Task Order 三.12): expected about 3.5-4.5 h; this script: expected %.2f h" % te)

    trial = {"load": 5, "F": 7 * 12, "A": 2 * 12, "chk": 16, "save": 3, "reload": 7, "ev": 3, "rag_dev": 1, "test": 1}
    ts = seconds(trial, c, kappa) / 3600
    print()
    print("GPU trial (segment T, seed 909; not counted in H; limit 0.5 h): terms %s -> %.3f h" % (
        json.dumps(trial, sort_keys=True), ts))

    formal_ckpt = 7 * SEEDS
    n_ckpt = formal_ckpt + 1 + 3
    gb = n_ckpt * CKPT_GB
    disk = math.ceil(gb * 1.2 / 50) * 50
    print()
    print("Disk: full FP32 checkpoints %d formal (F stage 1, F-seq, F-rep4, F-rep1, F-cons, A stage 1, A-seq; 3 each)"
          " + 1 preflight + 3 trial = %d x %.2f GB = %.1f GB; suggestion >= %d GB (x 1.2, rounded up to 50 GB)"
          % (formal_ckpt, n_ckpt, CKPT_GB, gb, disk))
    print("RESULT: DONE")


if __name__ == "__main__":
    main()
