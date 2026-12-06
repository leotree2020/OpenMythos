#!/usr/bin/env python3
"""METRIX-E2 revision (Owner message metrix/e2/tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md, part A item 5):
the compute estimate recomputed with the check schedule of item 1 and the S_max of item 2; upper bound and expected
value per segment; H by the rule of item 5; the disk suggestion. Replaces, for the frozen protocol, the authoring
estimate audit/e2_compute_estimate.py (kept unchanged as the record of the draft).

Rules used (protocol 6.2, 5.2 after the revision):
  stage 1 (F and A): a check at q in {12, 24, ...} while a < 0.50, then every 3 steps (a_0 >= 0.50: every 3 steps from
    step 3); S_max 180. Upper bound: every 3 steps from step 3 (the worst case of the a_0 reading) -> 60 checks.
  stages 2 and 3: a check every 3 steps from step 3, no coarse check; S_max F-seq 150, F-rep4 300, F-rep1 180,
    A-seq 150, F-cons stage 3 150 -> S_max / 3 checks.
  Z: 30 steps, checks at steps 12, 24 and 30 (protocol 8, unchanged) -> 3 checks.
H rule (item 5): the smallest multiple of 0.5 h such that upper <= 0.875 x H, and also upper <= 0.875 x H with t_chk
replaced by 1.15 x 15.93 s (checked with both 1.15 x 15.93 and 1.15 x the measured 15.932718 s). Owner limit: H <= 12 h.

Pure arithmetic on CPU. Inputs (both committed):
  metrix/e1-v1b/results/preflight_record.json  preflight.measured_seconds (v1b measured constants, NVIDIA A100)
  metrix/e2/audit/e2_selfcheck_values.json      rag.kappa_rag_over_plain
Usage: python -I -B metrix/e2/audit/e2_compute_estimate_rev.py
"""
import json
import math
from fractions import Fraction
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
PREFLIGHT = REPO / "metrix" / "e1-v1b" / "results" / "preflight_record.json"
SELFCHECK = Path(__file__).resolve().parent / "e2_selfcheck_values.json"

SEEDS = 3
S_MAX = {"F-stage1": 180, "F-seq": 150, "F-rep4": 300, "F-rep1": 180, "F-cons": 150, "A-stage1": 180, "A-seq": 150}
STAGE = {"F-stage1": 1, "A-stage1": 1, "F-seq": 2, "F-rep4": 2, "F-rep1": 2, "A-seq": 2, "F-cons": 3}
FINE = 3
Z_STEPS, Z_CHECKS = 30, 3
TEST_RATIO = 1.26
RAG_TEST_QA_RATIO = 1.5
CKPT_GB = 6.88
FRACTION_H = Fraction(7, 8)
T_CHK_FACTOR = 1.15
T_CHK_STATED = 15.93                 # the value written in the Owner message (item 5)
H_OWNER_LIMIT = 12.0
SB1_STEPS = {"F-stage1": 78, "A-stage1": 60, "F-seq": 54, "F-rep4": 126, "A-seq": 42}

# expected step and check counts per training run (SB1 seed 707 steps, metrix/sandbox/sb1/results/sb1_result.json,
# read with the revised check rule)
EXPECTED = {
    "F-stage1": (78, 17, "SB1 F stage 1 reached at step 78; stage-1 rule: checks 12, 24, 36 (a >= 0.50 first at 36), "
                         "then 39..78 every 3 -> 3 + 14 = 17"),
    "F-seq": (54, 18, "SB1 F-seq stage 2 reached at step 54; stage-2 rule: checks 3..54 every 3 -> 18"),
    "F-rep4": (126, 42, "SB1 F-replay (4 + 4) stage 2 reached at step 126 -> 42 checks"),
    "F-rep1": (63, 21, "no SB1 run; assumption: reached when it has read as many batch-2 sentences as F-seq "
                       "(54 x 8 = 432; 432 / 7 = 61.7 -> next check step 63) -> 21 checks"),
    "F-cons": (78, 26, "no SB1 run; assumption: stage 3 takes as many steps as F stage 1 (78) -> 26 checks"),
    "A-stage1": (60, 11, "SB1 A stage 1 reached at step 60; stage-1 rule: checks 12, 24, 36 (a >= 0.50 first at 36), "
                         "then 39..60 every 3 -> 3 + 8 = 11"),
    "A-seq": (42, 14, "SB1 A-seq stage 2 reached at step 42 -> 14 checks"),
}


def max_checks(kind):
    """Upper bound of the checks of one training run. Stage 1: every 3 steps from step 3 is the worst case (a_0 >= 0.50;
    with a_0 < 0.50 the count is 1 + (S_max - 12) / 3 or fewer); stages 2 and 3: every 3 steps from step 3."""
    s = S_MAX[kind]
    assert s % FINE == 0
    if STAGE[kind] == 1:
        assert s % 12 == 0
    return s // FINE


def segment_terms(steps, checks, z_checks=Z_CHECKS):
    seg = {}
    seg["1 data, preflight, N, RAG"] = {"G": 1, "load": 1, "ev": 1, "rag_dev": 1}
    seg["2 F stage 1 x3 + Z x3"] = {"load": SEEDS, "F": SEEDS * steps["F-stage1"] + SEEDS * Z_STEPS,
                                     "chk": SEEDS * checks["F-stage1"] + SEEDS * z_checks, "save": SEEDS,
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


def total_hours(seg, c, kappa):
    return sum(seconds(t, c, kappa) for t in seg.values()) / 3600


def h_for(hours):
    return math.ceil(hours / float(FRACTION_H) * 2) / 2


def main():
    c = dict(json.loads(PREFLIGHT.read_text(encoding="utf-8"))["preflight"]["measured_seconds"])
    kappa = float(json.loads(SELFCHECK.read_text(encoding="utf-8"))["rag"]["kappa_rag_over_plain"])
    print("METRIX-E2 compute estimate after the revision (not a result). Constants: v1b preflight measured seconds")
    print("(%s: preflight.measured_seconds):" % PREFLIGHT.relative_to(REPO))
    for k in ("t_F", "t_A", "t_chk", "t_ev", "t_load", "t_save", "t_reload", "G"):
        print("  %-9s %.6f" % (k, c[k]))
    print("  kappa     %.6f" % kappa)
    print("  TEST evaluation = %.2f x t_ev; RAG evaluation = kappa x t_ev (DEV), %.1f x kappa x t_ev (TEST)"
          % (TEST_RATIO, RAG_TEST_QA_RATIO))
    print()
    print("Formula (hours): E = [ G + n_load*t_load + n_reload*t_reload + n_save*t_save + n_F*t_F + n_A*t_A")
    print("                      + n_chk*t_chk + n_ev*t_ev + n_rag_dev*kappa*t_ev + n_test*1.26*t_ev")
    print("                      + n_rag_test*1.5*kappa*t_ev ] / 3600")

    print()
    print("S_max and the SB1 steps (item 2: the limits are at least 2.3 x the SB1 steps):")
    for k, v in SB1_STEPS.items():
        print("  %-9s S_max %3d  SB1 %3d  ratio %.3f" % (k, S_MAX[k], v, S_MAX[k] / v))
    print("  F-rep1    S_max 180  (no SB1 run)")
    print("  F-cons    S_max 150  (stage 3; no SB1 run)")

    up_steps = dict(S_MAX)
    up_checks = {k: max_checks(k) for k in S_MAX}
    ex_steps = {k: v[0] for k, v in EXPECTED.items()}
    ex_checks = {k: v[1] for k, v in EXPECTED.items()}
    print()
    print("Per training run (upper: to S_max, a check every 3 steps from step 3; Z 30 steps, 3 checks):")
    for k in S_MAX:
        print("  %-9s stage %d  upper %3d steps, %3d checks | expected %3d steps, %2d checks  (%s)" % (
            k, STAGE[k], up_steps[k], up_checks[k], ex_steps[k], ex_checks[k], EXPECTED[k][2]))

    up = segment_terms(up_steps, up_checks)
    ex = segment_terms(ex_steps, ex_checks)
    total_terms = {}
    for t in up.values():
        for k, n in t.items():
            total_terms[k] = total_terms.get(k, 0) + n
    ex_terms = {}
    for t in ex.values():
        for k, n in t.items():
            ex_terms[k] = ex_terms.get(k, 0) + n
    print()
    print("Upper-bound counts (whole formal run incl. TEST):", json.dumps(total_terms, sort_keys=True))
    print("Expected counts (whole formal run incl. TEST):   ", json.dumps(ex_terms, sort_keys=True))
    print()
    print("%-40s %14s %14s" % ("segment", "upper (h)", "expected (h)"))
    tu = te = 0.0
    for name in up:
        su, se = seconds(up[name], c, kappa) / 3600, seconds(ex[name], c, kappa) / 3600
        tu, te = tu + su, te + se
        print("%-40s %14.3f %14.3f   upper terms %s" % (name, su, se, json.dumps(up[name], sort_keys=True)))
    print("%-40s %14.3f %14.3f" % ("total (H counts all of these)", tu, te))
    print("share of the checks in the upper bound: %.1f%%"
          % (100 * total_terms["chk"] * c["t_chk"] / 3600 / tu))

    print()
    print("H (item 5): smallest multiple of 0.5 h with upper <= 0.875 x H, also with t_chk = 1.15 x 15.93 s")
    h1 = h_for(tu)
    print("  condition 1: upper %.4f h / 0.875 = %.4f h -> smallest H %.1f h" % (tu, tu / float(FRACTION_H), h1))
    worst = 0.0
    for label, t in (("1.15 x 15.93", T_CHK_FACTOR * T_CHK_STATED), ("1.15 x %.6f" % c["t_chk"], T_CHK_FACTOR * c["t_chk"])):
        c2 = dict(c, t_chk=t)
        u2 = total_hours(up, c2, kappa)
        worst = max(worst, u2)
        print("  condition 2 (t_chk = %s = %.6f s): upper %.4f h / 0.875 = %.4f h -> smallest H %.1f h"
              % (label, t, u2, u2 / float(FRACTION_H), h_for(u2)))
    h = max(h1, h_for(worst))
    bound = float(FRACTION_H) * h
    print("  H = %.1f h (Owner limit %.1f h: %s)" % (h, H_OWNER_LIMIT, "within" if h <= H_OWNER_LIMIT else "EXCEEDED"))
    print("  ST7 = %.1f h; ST11 bound 0.875 x %.1f = %.4f h" % (h, h, bound))
    print("  margin of the upper bound at the measured t_chk: %.4f h; at 1.15 x t_chk: %.4f h" % (bound - tu, bound - worst))
    other = tu * 3600 - total_terms["chk"] * c["t_chk"]
    t_edge = (bound * 3600 - other) / total_terms["chk"]
    print("  with the other constants as measured in v1b, the upper bound reaches the ST11 bound at t_chk = %.4f s "
          "(%.3f x the v1b %.4f s)" % (t_edge, t_edge / c["t_chk"], c["t_chk"]))

    print()
    print("Sensitivity (information only, not used for H): Z checked every 3 steps (10 checks per seed instead of 3):")
    up_z = segment_terms(up_steps, up_checks, z_checks=10)
    uz = total_hours(up_z, c, kappa)
    uz2 = total_hours(up_z, dict(c, t_chk=T_CHK_FACTOR * c["t_chk"]), kappa)
    print("  upper %.4f h (<= %.4f: %s); with 1.15 x t_chk %.4f h (<= %.4f: %s)" % (
        uz, bound, uz <= bound, uz2, bound, uz2 <= bound))

    trial = {"load": 5, "F": 7 * 12, "A": 2 * 12, "chk": 16, "save": 3, "reload": 7, "ev": 3, "rag_dev": 1, "test": 1}
    print()
    print("GPU trial (segment T, seed 909, unchanged: checks at steps 6 and 12; not counted in H; limit 0.5 h): "
          "terms %s -> %.3f h" % (json.dumps(trial, sort_keys=True), seconds(trial, c, kappa) / 3600))

    formal_ckpt = 7 * SEEDS
    n_ckpt = formal_ckpt + 1 + 3
    gb = n_ckpt * CKPT_GB
    disk = math.ceil(gb * 1.2 / 50) * 50
    print()
    print("Disk: full FP32 checkpoints %d formal (F stage 1, F-seq, F-rep4, F-rep1, F-cons, A stage 1, A-seq; 3 each)"
          " + 1 preflight + 3 trial = %d x %.2f GB = %.1f GB; suggestion >= %d GB (x 1.2, rounded up to 50 GB);"
          " the revision does not change the number of checkpoints" % (formal_ckpt, n_ckpt, CKPT_GB, gb, disk))
    print("RESULT: DONE")


if __name__ == "__main__":
    main()
