"""METRIX-E1-V1B protocol draft: GPU-time estimate (Task Order part 3 item 6) and GPU-trial time (item 7).

Inputs (committed E1-V1 rerun records only; CPU, standard library, no model weights, no TEST):
  metrix/e1-v1/results/preflight_record.json      measured t_F, t_L, t_A, t_ev, t_load, t_save, t_reload, G
  metrix/e1-v1/results/runs/*.json                cross-checks (per-step wall, in-training evaluation, save seconds)
  metrix/e1-v1/results/command_output/gpu_clock.json   total GPU seconds of the v1 rerun (for reference)
  metrix/e1-v1/reports/authoring/compute_estimate.txt  V1 DEV workload tokens (QA, closed-book, D1, D2, D2 padding)

The learning-quantity check (480 learned DEV questions x 4 candidates) has no measured time in v1; its estimate
t_chk is the share of the learned DEV-QA tokens in the DEV-evaluation workload (the token model of the v1 authoring
estimate) times the measured t_ev. The ST11 formula of the V1B protocol (section 12) uses upper-bound counts.

Usage (from the repository root): python3 -I metrix/e1-v1b/reports/authoring/compute_estimate_v1b.py
"""
import glob
import json
import math
import re
import sys
from fractions import Fraction

V1 = "metrix/e1-v1"
S_MAX = 480                     # steps (16 passes), Task Order part 3 item 2d
C = 3                           # check interval
CHECKS_PER_RUN = S_MAX // C     # 160
TEST_FULL_RATIO, TEST_FACT_RATIO = 1.26, 0.53   # v1 protocol section 12 (fixed constants of the ST11 formula)
SAFETY = 1.3                    # Task Order part 3 item 6: suggested H >= 1.3 x estimate, rounded up to 0.5 h
T_CHK_PLAN = 25.0               # suggested planning value of t_chk (pending field; reason printed below)


def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def ceil_half(h):
    return math.ceil(h * 2) / 2


def main():
    pf = load(V1 + "/results/preflight_record.json")["preflight"]["measured_seconds"]
    print("# METRIX-E1-V1B GPU-time estimate (protocol section 12; Task Order part 3 items 6, 7)")
    print("MEASURED (v1 rerun, metrix/e1-v1/results/preflight_record.json: preflight.measured_seconds; NVIDIA A100-SXM4-80GB)")
    for k in ("G", "t_F", "t_L", "t_A", "t_ev", "t_load", "t_save", "t_reload"):
        print("  %-8s %10.4f s" % (k, pf[k]))

    # cross-checks from the 21 run records
    per_step, ev, save = {}, [], []
    for p in sorted(glob.glob(V1 + "/results/runs/*.json")):
        r = load(p)
        if r["method"] in ("F", "L", "A"):
            per_step.setdefault(r["method"], []).append(r["accounting"]["wall_seconds"] / r["steps_run"])
        ev += [d["evaluation_seconds"] for d in r.get("dose_points", [])]
        save += [c["seconds"] for c in r.get("checkpoints", [])]
    print("CROSS-CHECK (metrix/e1-v1/results/runs/*.json)")
    for m in ("F", "L", "A"):
        v = per_step[m]
        print("  %s wall seconds per step over the 3 curve runs (incl. logging): %s" % (m, ["%.4f" % x for x in v]))
    print("  in-training DEV evaluations: n %d, mean %.2f s, min %.2f, max %.2f" % (len(ev), sum(ev) / len(ev), min(ev), max(ev)))
    print("  checkpoint saves (incl. state_sha256): n %d, mean %.2f s, max %.2f" % (len(save), sum(save) / len(save), max(save)))
    clock = load(V1 + "/results/command_output/gpu_clock.json")
    total = sum(b - a for a, b in clock["segments"])
    print("  v1 rerun total GPU seconds (gpu_clock.json): %.1f s = %.3f h (steps 2-9; for reference)" % (total, total / 3600))

    # t_chk estimate from the v1 token model
    txt = open(V1 + "/reports/authoring/compute_estimate.txt", encoding="utf-8").read()
    m = re.search(r"V1 DEV workload tokens: QA (\d+), closed-book (\d+), D1 (\d+), D2 (\d+) \(x ([\d.]+) padding\)", txt)
    qa, cb, d1, d2, pad = int(m.group(1)), int(m.group(2)), int(m.group(3)), int(m.group(4)), float(m.group(5))
    qa_learned = qa * Fraction(480, 640)
    workload = qa + cb + d1 + d2 * pad
    share = float(qa_learned) / workload
    t_chk = share * pf["t_ev"]
    share_nopad = float(qa_learned) / (qa + cb + d1 + d2)
    print("t_chk ESTIMATE (no v1 measurement)")
    print("  v1 DEV workload tokens (compute_estimate.txt): QA %d (640 q x 4), closed-book %d, D1 %d, D2 %d x padding %.1f"
          % (qa, cb, d1, d2, pad))
    print("  learned DEV-QA tokens ~ QA x 480/640 = %.0f (learned and unread questions use the same templates)" % float(qa_learned))
    print("  share = %.0f / %.0f = %.4f; t_chk = share x t_ev = %.2f s" % (float(qa_learned), workload, share, t_chk))
    print("  (without the D2 padding factor: share %.4f, t_chk %.2f s)" % (share_nopad, share_nopad * pf["t_ev"]))
    mp = re.search(r"DEV evaluation without EM ([\d.]+) s", txt)
    mt = re.search(r"Pilot DEV scoring tokens ~ (\d+) \((\d+) QA x ([\d.]+) \+", txt)
    pilot_ev, pilot_tok, pilot_qa_n, pilot_qa_mean = float(mp.group(1)), int(mt.group(1)), int(mt.group(2)), float(mt.group(3))
    pilot_qa_sec = pilot_ev * pilot_qa_n * pilot_qa_mean / pilot_tok
    pilot_based = pilot_qa_sec * float(qa_learned) / (pilot_qa_n * pilot_qa_mean)
    print("  cross-check (E1-PILOT, compute_estimate.txt): DEV evaluation without EM %.2f s over %d tokens, of which QA"
          " %d x %.3f -> QA part %.2f s; scaled to %.0f learned tokens: %.2f s" % (pilot_ev, pilot_tok, pilot_qa_n,
                                                                              pilot_qa_mean, pilot_qa_sec,
                                                                              float(qa_learned), pilot_based))
    print("  planning value suggested for the Owner's decision: t_chk = %.1f s (the largest of the three estimates, %.2f s,"
          " rounded up with an allowance for per-check fixed costs that do not scale with tokens)"
          % (T_CHK_PLAN, max(t_chk, share_nopad * pf["t_ev"], pilot_based)))

    # counts (upper bounds; protocol V1B section 12)
    runs_main = 9
    counts = {
        "t_load": 1 + 3 + 3 + 3 + 6 + 2 + runs_main + 3 + 1,   # N, Z0, P+, F@d0, S/Y, L selection, main, A base copies, TEST N
        "t_F": 3 * 60 + 3 * 330 + 3 * 330 + 6 * 330 + 3 * S_MAX,  # Z0, P+, F@d0, S/Y, main F (<= 480 each)
        "t_L": 2 * S_MAX + 3 * S_MAX,                             # L selection (2 candidates), main L
        "t_A": 3 * S_MAX,                                         # main A
        "t_chk": (2 + runs_main) * CHECKS_PER_RUN,                # every 3 steps up to 480
        "t_ev": 1 + 3 + 3 + 1 + 3 + 6 + 3 + 3 * runs_main,      # N, Z0, P+, G-D4, F@d0, S/Y, G0.8, s_t (<= 3 per main run)
        "t_save": 15 + 3 * runs_main,                             # F@d0, S, Y, P+, Z0 (3 each) + s_t checkpoints
        "t_reload": 3 + 1 + 3 + 9 + 3 * runs_main,                # G-D1, G-D4, G0.8, TEST F@d0/S/Y, TEST s_t
        "test_full": 1 + 3 * runs_main,                           # N + s_t checkpoints (x 1.26 t_ev)
        "test_fact": 9,                                           # F@d0, S, Y (x 0.53 t_ev)
    }
    print("COUNTS (upper bounds: every main and L-selection run to S_max = %d steps, 3 s_t checkpoints per main run,"
          " all comparable)" % S_MAX)
    for k, v in counts.items():
        print("  %-10s %d" % (k, v))

    def estimate(t_chk_value, G, cnt=counts):
        """Terms and total seconds of E; G = preflight GPU seconds (v1 G plus the three V1B preflight checks)."""
        terms = [("G", 1, G), ("t_load", cnt["t_load"], pf["t_load"]), ("t_F", cnt["t_F"], pf["t_F"]),
                 ("t_L", cnt["t_L"], pf["t_L"]), ("t_A", cnt["t_A"], pf["t_A"]), ("t_chk", cnt["t_chk"], t_chk_value),
                 ("t_ev", cnt["t_ev"], pf["t_ev"]), ("t_save", cnt["t_save"], pf["t_save"]),
                 ("t_reload", cnt["t_reload"], pf["t_reload"]),
                 ("1.26 t_ev", cnt["test_full"], TEST_FULL_RATIO * pf["t_ev"]),
                 ("0.53 t_ev", cnt["test_fact"], TEST_FACT_RATIO * pf["t_ev"])]
        return terms, sum(n * v for _, n, v in terms)

    base = estimate(0.0, G=pf["G"])[1]
    for label, tc in (("token-share estimate", t_chk), ("suggested planning value", T_CHK_PLAN)):
        terms, sec = estimate(tc, G=pf["G"] + 3 * tc)
        print("ESTIMATE E with t_chk = %.2f s (%s; upper bound; G = v1 G + 3 t_chk for the three preflight checks)"
              % (tc, label))
        for name, n, v in terms:
            print("  %8.2f x %-9s %8.3f s = %10.1f s (%5.1f%%)" % (n, name, v, n * v, 100 * n * v / sec))
        E = sec / 3600
        H = ceil_half(SAFETY * E)
        tc_max = (0.875 * H * 3600 - base) / (counts["t_chk"] + 3)
        print("  E = %.1f s = %.3f h; 1.3 x E = %.3f h; suggested H (1.3 x E rounded up to 0.5 h) = %.1f h;"
              " ST11 bound 0.875 H = %.4f h" % (sec, E, SAFETY * E, H, 0.875 * H))
        print("  share of the learning-quantity checks in E: %.1f%%; with H = %.1f h, ST11 holds off for measured"
              " t_chk <= %.1f s (other constants as in v1)" % (100 * counts["t_chk"] * tc / sec, H, tc_max))
    print("SENSITIVITY to t_chk (the other constants as measured in v1)")
    for tc in (15.0, t_chk, 25.0, 30.0, 40.0):
        _, s = estimate(tc, G=pf["G"] + 3 * tc)
        e = s / 3600
        print("  t_chk %5.1f s: E %.3f h; 1.3 x E rounded up to 0.5 h: %.1f h" % (tc, e, ceil_half(SAFETY * e)))

    # informational scenario from the v1 curves (not used in any threshold)
    steps_f = []
    for s in (101, 202, 303):
        for mth in ("F", "A"):
            r = load("%s/results/runs/%s-seed%d.json" % (V1, mth, s))
            first = next((d["step"] for d in r["dose_points"] if Fraction(d["acq"]) >= Fraction("0.90")), None)
            steps_f.append((mth, s, first if first is not None and first <= S_MAX else S_MAX))
    sc = dict(counts)
    stop_f = sum(x[2] for x in steps_f if x[0] == "F")
    stop_a = sum(x[2] for x in steps_f if x[0] == "A")
    sc["t_F"] = counts["t_F"] - 3 * S_MAX + stop_f
    sc["t_A"] = stop_a
    sc["t_chk"] = (stop_f + stop_a) // C + 5 * CHECKS_PER_RUN    # L main 3 + L selection 2 assumed to S_max
    _, s2 = estimate(t_chk, G=pf["G"] + 3 * t_chk, cnt=sc)
    _, s3 = estimate(T_CHK_PLAN, G=pf["G"] + 3 * T_CHK_PLAN, cnt=sc)
    print("SCENARIO (information only): F and A stop at the first v1 dose point with Acq >= 0.90 (else 480): %s;"
          % steps_f)
    print("  L (main and selection) to 480; checks %d; E %.3f h (t_chk %.2f s), %.3f h (t_chk %.1f s)"
          % (sc["t_chk"], s2 / 3600, t_chk, s3 / 3600, T_CHK_PLAN))

    # GPU trial (item 7): not part of H; cap 0.5 h
    trial = (5 * pf["t_load"]                       # F, L 1e-4, L 3e-4, A, A's base copy
             + 12 * (pf["t_F"] + 2 * pf["t_L"] + pf["t_A"])
             + 16 * T_CHK_PLAN                           # 4 runs x 4 checks
             + 4 * (pf["t_save"] + pf["t_ev"])      # forced save + full DEV evaluation in each run
             + pf["t_reload"] + TEST_FULL_RATIO * pf["t_ev"])   # one TEST code path with DEV inputs
    print("GPU TRIAL (item 7; separate from H; cap 0.5 h): estimate %.1f s = %.3f h" % (trial, trial / 3600))
    print("DISK (upper bound): full FP32 checkpoints 15 always-saved + 18 s_t of F and A = 33 x 6.88 GB = %.0f GB;"
          " L adapters 9 x ~0.14 GB; preflight 1 and trial 2 full checkpoints: %.0f GB in all"
          % (33 * 6.88, 36 * 6.88 + 11 * 0.14))
    print("RESULT: DONE")
    return 0


if __name__ == "__main__":
    sys.exit(main())
