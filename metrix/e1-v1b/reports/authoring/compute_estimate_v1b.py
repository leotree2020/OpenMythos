"""METRIX-E1-V1B protocol, revisions 1 and 2: GPU-time estimate and the v1 numbers behind the revised design.

Revision 1 (Review Gate, tasks/E1V1B_REVIEW_GATE_REVISION_1.md part 1): comparison points t in {0.70, 0.80};
stop at the first check with a_q >= 0.80, else after the check at S_max = 240 steps; two-stage checks (every 15
steps until the first a_q >= 0.50 at step q0, then every 3 steps); at most 2 s_t per run.
Revision 2 (tasks/E1V1B_REVISION_2_AND_FREEZE_OWNER_MESSAGE.md part 1 item 2): the Owner set H = 12 h (ST7 = 12 h,
ST11 bound = 0.875 x 12 = 10.5 h); the t_chk bounds below are computed exactly (fractions) and rounded down to 0.01 s.

Printed sections:
  MEASURED / CROSS-CHECK   v1 rerun timing constants (item 7: unchanged constants)
  t_chk ESTIMATE           unchanged token-share estimate of one learning-quantity check (planning value 25 s)
  V1 CURVES                F and A, 6 seeds: Acq at steps 30, 60, 90, 120, 180 (items 3, 4, 6); the largest rise
                           between adjacent v1 dose points per 15 steps (item 4); intervals of s_0.70, s_0.80, q0
                           and the stop step implied by the v1 records (item 6)
  COUNTS / ESTIMATE        upper-bound constants of the ST11 formula and E for t_chk = 15, 20.13, 25, 30 s; the
                           suggested H (smallest H with E <= 0.875 H at t_chk = 25 s, rounded up to 0.5 h) (item 7)
  OWNER H                  revision 2 item 2: H = 12 h; E(25 s) and E(30 s) against the bound 10.5 h; the exact t_chk
                           at which E equals the bound, rounded down to 0.01 s (other constants as in v1)
  EXPECTED                 reference value from the v1 records, per segment of protocol section 10 (items 7, 11h)
  GPU TRIAL / DISK         trial time (cap 0.5 h per trial, not in H); disk upper bound and suggestion

Inputs (committed E1-V1 rerun records only; CPU, standard library, no model weights, no TEST):
  metrix/e1-v1/results/preflight_record.json      measured t_F, t_L, t_A, t_ev, t_load, t_save, t_reload, G
  metrix/e1-v1/results/runs/*.json                dose-point Acq (exact fractions) and cross-checks
  metrix/e1-v1/results/command_output/gpu_clock.json   total GPU seconds of the v1 rerun (for reference)
  metrix/e1-v1/reports/authoring/compute_estimate.txt  V1 DEV workload tokens (QA, closed-book, D1, D2, D2 padding)

Usage (from the repository root): python3 -I metrix/e1-v1b/reports/authoring/compute_estimate_v1b.py
"""
import glob
import json
import math
import re
import sys
from fractions import Fraction

V1 = "metrix/e1-v1"
S_MAX = 240                     # steps (8 passes), revision 1 item 3
COARSE = 15                     # coarse check interval, revision 1 item 4
FINE = 3                        # fine check interval, revision 1 item 4
SWITCH = Fraction("0.50")       # first a_q >= 0.50 switches to fine checks, revision 1 item 4
TARGETS = (Fraction("0.70"), Fraction("0.80"))   # revision 1 item 1
STOP_T = Fraction("0.80")       # stop at the first a_q >= 0.80, revision 1 item 2
TOL = Fraction("0.05")          # overshoot tolerance (protocol 6.4)
SEEDS = (101, 202, 303)
TEST_FULL_RATIO, TEST_FACT_RATIO = 1.26, 0.53   # v1 protocol section 12 (fixed constants of the ST11 formula)
ST11_FRACTION = 0.875           # ST11 bound = 0.875 H
T_CHK_PLAN = 25.0               # planning value of t_chk (pending field, unchanged by revision 1)
T_CHK_TABLE = (15.0, None, 25.0, 30.0)   # None = the token-share estimate (20.13 s); revision 1 item 7
H_OWNER = 12                    # GPU-hours limit H set by the Owner, revision 2 item 2 (ST7 = H, ST11 bound = 0.875 H)
GB_FULL, GB_ADAPTER = 6.88, 0.14


def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def ceil_half(h):
    return math.ceil(h * 2) / 2


def floor_cent(x):
    """Largest multiple of 1/100 not above the Fraction x (rounding down to 0.01)."""
    return Fraction(math.floor(x * 100), 100)


def trunc_digits(x, n):
    """Decimal text of the non-negative Fraction x with n digits after the point, truncated (never rounded up)."""
    k = math.floor(x * 10 ** n)
    return "%d.%0*d" % (k // 10 ** n, n, k % 10 ** n)


def checks_in_run(q0, stop):
    """Checks of one run: coarse at 15, 30, ..., q0 (q0 = first coarse check with a_q >= 0.50), then fine at
    q0 + 3, q0 + 6, ..., stop. If the run never switches, q0 = None and the coarse checks run to stop."""
    if q0 is None:
        return stop // COARSE
    return q0 // COARSE + (stop - q0) // FINE


def main():
    pf = load(V1 + "/results/preflight_record.json")["preflight"]["measured_seconds"]
    print("# METRIX-E1-V1B GPU-time estimate, revisions 1 and 2 (protocol sections V, 12; revision 1 items 3, 4, 6, 7,"
          " 11h; revision 2 item 2)")
    print("MEASURED (v1 rerun, metrix/e1-v1/results/preflight_record.json: preflight.measured_seconds; NVIDIA A100-SXM4-80GB)")
    for k in ("G", "t_F", "t_L", "t_A", "t_ev", "t_load", "t_save", "t_reload"):
        print("  %-8s %10.4f s" % (k, pf[k]))

    # cross-checks from the 21 run records
    per_step, ev, save, runs = {}, [], [], {}
    for p in sorted(glob.glob(V1 + "/results/runs/*.json")):
        r = load(p)
        runs[(r["method"], r["seed"])] = r
        if r["method"] in ("F", "L", "A"):
            per_step.setdefault(r["method"], []).append(r["accounting"]["wall_seconds"] / r["steps_run"])
        ev += [d["evaluation_seconds"] for d in r.get("dose_points", [])]
        save += [c["seconds"] for c in r.get("checkpoints", [])]
    print("CROSS-CHECK (metrix/e1-v1/results/runs/*.json)")
    for m in ("F", "L", "A"):
        print("  %s wall seconds per step over the 3 curve runs (incl. logging): %s"
              % (m, ["%.4f" % x for x in per_step[m]]))
    print("  in-training DEV evaluations: n %d, mean %.2f s, min %.2f, max %.2f" % (len(ev), sum(ev) / len(ev), min(ev), max(ev)))
    print("  checkpoint saves (incl. state_sha256): n %d, mean %.2f s, max %.2f" % (len(save), sum(save) / len(save), max(save)))
    clock = load(V1 + "/results/command_output/gpu_clock.json")
    total = sum(b - a for a, b in clock["segments"])
    print("  v1 rerun total GPU seconds (gpu_clock.json): %.1f s = %.3f h (steps 2-9; for reference)" % (total, total / 3600))

    # t_chk estimate from the v1 token model (unchanged by revision 1)
    with open(V1 + "/reports/authoring/compute_estimate.txt", encoding="utf-8") as f:
        txt = f.read()
    mw = re.search(r"V1 DEV workload tokens: QA (\d+), closed-book (\d+), D1 (\d+), D2 (\d+) \(x ([\d.]+) padding\)", txt)
    qa, cb, d1, d2, pad = int(mw.group(1)), int(mw.group(2)), int(mw.group(3)), int(mw.group(4)), float(mw.group(5))
    qa_learned = qa * Fraction(480, 640)
    workload = qa + cb + d1 + d2 * pad
    share = float(qa_learned) / workload
    t_chk_token = share * pf["t_ev"]
    share_nopad = float(qa_learned) / (qa + cb + d1 + d2)
    print("t_chk ESTIMATE (no v1 measurement; unchanged by revision 1)")
    print("  v1 DEV workload tokens (compute_estimate.txt): QA %d (640 q x 4), closed-book %d, D1 %d, D2 %d x padding %.1f"
          % (qa, cb, d1, d2, pad))
    print("  learned DEV-QA tokens ~ QA x 480/640 = %.0f (learned and unread questions use the same templates)" % float(qa_learned))
    print("  share = %.0f / %.0f = %.4f; t_chk = share x t_ev = %.2f s" % (float(qa_learned), workload, share, t_chk_token))
    print("  (without the D2 padding factor: share %.4f, t_chk %.2f s)" % (share_nopad, share_nopad * pf["t_ev"]))
    mp = re.search(r"DEV evaluation without EM ([\d.]+) s", txt)
    mt = re.search(r"Pilot DEV scoring tokens ~ (\d+) \((\d+) QA x ([\d.]+) \+", txt)
    pilot_ev, pilot_tok, pilot_qa_n, pilot_qa_mean = float(mp.group(1)), int(mt.group(1)), int(mt.group(2)), float(mt.group(3))
    pilot_qa_sec = pilot_ev * pilot_qa_n * pilot_qa_mean / pilot_tok
    pilot_based = pilot_qa_sec * float(qa_learned) / (pilot_qa_n * pilot_qa_mean)
    print("  cross-check (E1-PILOT, compute_estimate.txt): DEV evaluation without EM %.2f s over %d tokens, of which QA"
          " %d x %.3f -> QA part %.2f s; scaled to %.0f learned tokens: %.2f s"
          % (pilot_ev, pilot_tok, pilot_qa_n, pilot_qa_mean, pilot_qa_sec, float(qa_learned), pilot_based))
    print("  planning value: t_chk = %.1f s (the largest of the three estimates, %.2f s, rounded up with an allowance"
          " for per-check fixed costs)" % (T_CHK_PLAN, max(t_chk_token, share_nopad * pf["t_ev"], pilot_based)))

    # ---- V1 CURVES: items 3, 4, 6 -------------------------------------------------------------------------
    print("V1 CURVES (metrix/e1-v1/results/runs/{F,A}-seed{101,202,303}.json: dose_points[].step, .acq; exact)")
    acq = {}
    for m in ("F", "A"):
        for s in SEEDS:
            r = runs[(m, s)]
            pts = [(d["step"], Fraction(d["acq"])) for d in r["dose_points"]]
            assert all(d["step"] == 30 * d["pass"] for d in r["dose_points"])
            acq[(m, s)] = pts
    show = (30, 60, 90, 120, 180)
    print("  run         " + "  ".join("step %3d       " % q for q in show))
    for (m, s), pts in acq.items():
        d = dict(pts)
        print("  %s-seed%d  " % (m, s) + "  ".join("%-7s %.4f" % (d[q], float(d[q])) for q in show))
    at180 = [(k, dict(v)[180]) for k, v in acq.items()]
    print("  item 3: Acq at step 180 >= 0.80 for all six: %s; minimum %s = %.4f (%s-seed%d)"
          % (all(a >= STOP_T for _, a in at180), min(a for _, a in at180), float(min(a for _, a in at180)),
             *min(at180, key=lambda x: x[1])[0]))

    # item 4: the largest rise between adjacent dose points, per 15 steps
    rates = {}      # method -> list of (rise per 15 steps, rise, seed, step from, step to) over all adjacent intervals
    for (m, s), pts in acq.items():
        for (q1, a1), (q2, a2) in zip(pts, pts[1:]):
            rates.setdefault(m, []).append(((a2 - a1) * COARSE / (q2 - q1), a2 - a1, s, q1, q2))
    need = TARGETS[0] + TOL - SWITCH     # from a_q < 0.50 to a_q > 0.70 + 0.05 needs a rise > 0.25
    top = max(r[0] for m in rates for r in rates[m])
    for m in ("F", "A"):
        mx = max(r[0] for r in rates[m])
        ties = [r for r in rates[m] if r[0] == mx]
        print("  item 4: largest rise per 15 steps between adjacent dose points, %s: %s = %.4f; attained at %s"
              % (m, mx, float(mx), "; ".join("seed %d steps %d->%d (gap %d, rise %s = %.4f)"
                                            % (s, q1, q2, q2 - q1, rise, float(rise)) for _, rise, s, q1, q2 in ties)))
    print("  item 4: from a_q < 0.50, one coarse check passes 0.70 + 0.05 only with a rise > %s = %.2f in 15 steps;"
          " margin over the largest v1 rate per 15 steps (%.4f): %.4f; ratio %.2f (= the fine-stage ratio 0.05 / per-3-step,"
          " since 0.25 / 15 = 0.05 / 3)" % (need, float(need), float(top), float(need - top), float(need / top)))

    # item 6: intervals implied by the v1 records (checks at steps 30, 60, 90, 120, 180 coincide with v1 dose points)
    print("  item 6: intervals implied by the v1 records (a check at every multiple of 15 up to the switch and at every"
          " multiple of 3 after it, so steps 30, 60, 90, 120, 180 are check steps until the stop; v1 dose points between"
          " them are unobserved and the curves are not monotone, so the intervals hold if no unobserved check in between"
          " already crossed the level)")
    expected_runs = {}
    for (m, s), pts in acq.items():
        pts = [(q, a) for q, a in pts if q <= 180]
        iv = {}
        for t in TARGETS:
            hi = next(q for q, a in pts if a >= t)
            lo = max(q for q, a in pts if q < hi)
            iv[t] = (lo, hi, dict(pts)[hi])
        sw_hi = next(q for q, a in pts if a >= SWITCH)
        sw_lo = max(q for q, a in pts if q < sw_hi) + COARSE
        stop_lo, stop_hi = iv[STOP_T][0] + FINE, iv[STOP_T][1]
        assert stop_lo > sw_hi      # in all six runs the earliest possible stop lies after the latest possible switch
        ch_hi = checks_in_run(sw_lo, stop_hi)          # earliest switch, latest stop: the most checks
        ch_lo = checks_in_run(sw_hi, stop_lo)          # latest switch, earliest stop: the fewest checks
        expected_runs[(m, s)] = (stop_hi, ch_hi)
        print("    %s-seed%d: s_0.70 in (%d, %d] (Acq at %d: %.4f); s_0.80 in (%d, %d] (Acq at %d: %.4f); q0 in [%d, %d];"
              " stop in [%d, %d]; checks %d..%d"
              % (m, s, iv[TARGETS[0]][0], iv[TARGETS[0]][1], iv[TARGETS[0]][1], float(iv[TARGETS[0]][2]),
                 iv[STOP_T][0], iv[STOP_T][1], iv[STOP_T][1], float(iv[STOP_T][2]), sw_lo, sw_hi, stop_lo, stop_hi,
                 ch_lo, ch_hi))

    # ---- COUNTS / ESTIMATE: item 7 --------------------------------------------------------------------------
    chk_max = checks_in_run(COARSE, S_MAX)
    print("COUNTS (upper bounds: every main and L-selection run switches to fine checks after the coarse check at step 15"
          " and trains to S_max = %d; 2 s_t per main run; all 18 s_t checkpoints in the TEST list)" % S_MAX)
    print("  checks per run: 1 + (%d - %d) / %d = %d (coarse at 15; fine at 18, 21, ..., %d)"
          % (S_MAX, COARSE, FINE, chk_max, S_MAX))
    runs_main, runs_lsel, st_per_run = 9, 2, 2
    counts = {
        "t_load": 1 + 3 + 3 + 3 + 6 + runs_lsel + runs_main + 3 + 1,   # N, Z0, P+, F@d0, S/Y, L sel, main, A base, TEST N
        "t_F": 3 * 60 + 3 * 330 + 3 * 330 + 6 * 330 + 3 * S_MAX,       # Z0, P+, F@d0, S/Y, main F
        "t_L": runs_lsel * S_MAX + 3 * S_MAX,                           # L selection, main L
        "t_A": 3 * S_MAX,                                               # main A
        "t_chk": (runs_main + runs_lsel) * chk_max,
        "t_ev": 1 + 3 + 3 + 1 + 3 + 6 + 3 + st_per_run * runs_main,   # N, Z0, P+, G-D4, F@d0, S/Y, G0.8, s_t
        "t_save": 15 + st_per_run * runs_main,                          # F@d0, S, Y, P+, Z0 (3 each) + s_t
        "t_reload": 3 + 1 + 3 + 9 + st_per_run * runs_main,            # G-D1, G-D4, G0.8, TEST F@d0/S/Y, TEST s_t
        "test_full": 1 + st_per_run * runs_main,                        # N + s_t checkpoints (x 1.26 t_ev)
        "test_fact": 9,                                                 # F@d0, S, Y (x 0.53 t_ev)
    }
    print("  t_load %d = N 1 + Z0 3 + P+ 3 + F@d0 3 + S/Y 6 + L selection 2 + main 9 + A base copies 3 + TEST N 1" % counts["t_load"])
    print("  t_F %d = Z0 3x60 + P+ 3x330 + F@d0 3x330 + S/Y 6x330 + main F 3x%d" % (counts["t_F"], S_MAX))
    print("  t_L %d = L selection 2x%d + main L 3x%d; t_A %d = main A 3x%d" % (counts["t_L"], S_MAX, S_MAX, counts["t_A"], S_MAX))
    print("  t_chk %d = (main 9 + L selection 2) x %d" % (counts["t_chk"], chk_max))
    print("  t_ev %d = N 1 + Z0 3 + P+ 3 + G-D4 1 + F@d0 3 + S/Y 6 + G0.8 3 + s_t 9x2" % counts["t_ev"])
    print("  t_save %d = F@d0, S, Y, P+, Z0 3 each (15) + s_t 18; t_reload %d = G-D1 3 + G-D4 1 + G0.8 3 + TEST F@d0/S/Y 9"
          " + s_t 18" % (counts["t_save"], counts["t_reload"]))
    print("  TEST: %d full (N + 18 s_t) x 1.26 t_ev; %d fact-only (F@d0, S, Y) x 0.53 t_ev" % (counts["test_full"], counts["test_fact"]))

    def estimate(t_chk_value, cnt):
        """Terms and total seconds of E; G = v1 G plus the three V1B preflight checks (3 t_chk)."""
        terms = [("G", 1, pf["G"] + 3 * t_chk_value), ("t_load", cnt["t_load"], pf["t_load"]),
                 ("t_F", cnt["t_F"], pf["t_F"]), ("t_L", cnt["t_L"], pf["t_L"]), ("t_A", cnt["t_A"], pf["t_A"]),
                 ("t_chk", cnt["t_chk"], t_chk_value), ("t_ev", cnt["t_ev"], pf["t_ev"]),
                 ("t_save", cnt["t_save"], pf["t_save"]), ("t_reload", cnt["t_reload"], pf["t_reload"]),
                 ("1.26 t_ev", cnt["test_full"], TEST_FULL_RATIO * pf["t_ev"]),
                 ("0.53 t_ev", cnt["test_fact"], TEST_FACT_RATIO * pf["t_ev"])]
        return terms, sum(n * v for _, n, v in terms)

    def min_h(e_hours):
        return ceil_half(e_hours / ST11_FRACTION)

    print("ESTIMATE E (upper bound; the formula of protocol section 12)")
    for tc in T_CHK_TABLE:
        label = "token-share estimate" if tc is None else ("planning value" if tc == T_CHK_PLAN else "sensitivity")
        tc = t_chk_token if tc is None else tc
        terms, sec = estimate(tc, counts)
        print("  t_chk = %.2f s (%s): E = %.1f s = %.3f h; checks %.1f%% of E; smallest H with E <= 0.875 H,"
              " rounded up to 0.5 h: %.1f h" % (tc, label, sec, sec / 3600, 100 * counts["t_chk"] * tc / sec, min_h(sec / 3600)))
    terms, sec = estimate(T_CHK_PLAN, counts)
    print("  terms at t_chk = %.1f s:" % T_CHK_PLAN)
    for name, n, v in terms:
        print("    %8.2f x %-9s %9.3f s = %9.1f s (%5.1f%%)" % (n, name, v, n * v, 100 * n * v / sec))
    E25 = sec / 3600
    H = min_h(E25)

    # exact arithmetic for the t_chk bounds (revision 2 item 2): every constant as the Fraction of its decimal text
    def exact_terms_without_t_chk(cnt):
        q = lambda v: Fraction(repr(v))
        return (q(pf["G"]) + cnt["t_load"] * q(pf["t_load"]) + cnt["t_F"] * q(pf["t_F"]) + cnt["t_L"] * q(pf["t_L"])
                + cnt["t_A"] * q(pf["t_A"]) + cnt["t_ev"] * q(pf["t_ev"]) + cnt["t_save"] * q(pf["t_save"])
                + cnt["t_reload"] * q(pf["t_reload"]) + cnt["test_full"] * Fraction("1.26") * q(pf["t_ev"])
                + cnt["test_fact"] * Fraction("0.53") * q(pf["t_ev"]))
    base_exact = exact_terms_without_t_chk(counts)
    n_chk = counts["t_chk"] + 3     # checks in the formula plus the three preflight checks inside G

    def t_chk_at_bound(h):
        """Exact t_chk (seconds) at which E equals the ST11 bound 0.875 h; E grows with t_chk."""
        return (Fraction(ST11_FRACTION).limit_denominator(1000) * h * 3600 - base_exact) / n_chk

    tc_105 = t_chk_at_bound(Fraction(H).limit_denominator(2))
    print("  suggested H = smallest H with E(25 s) = %.3f h <= 0.875 H, rounded up to 0.5 h: %.1f h (E / 0.875 = %.3f h);"
          " ST11 bound 0.875 H = %.4f h; with this H, E equals the bound at t_chk = %.4f s (exact, other constants as in"
          " v1; rounded down to 0.01 s: %.2f s), a margin of %.4f s over the planning value %.0f s"
          % (E25, H, E25 / ST11_FRACTION, ST11_FRACTION * H, float(tc_105), float(floor_cent(tc_105)),
             float(tc_105 - Fraction(repr(T_CHK_PLAN))), T_CHK_PLAN))

    # ---- OWNER H: revision 2 item 2 ----------------------------------------------------------------------------
    bound_h = Fraction("0.875") * H_OWNER
    print("OWNER H (revision 2 item 2): H = %d h; ST7 = %d h; ST11 bound = 0.875 x %d = %s h = %d s"
          % (H_OWNER, H_OWNER, H_OWNER, float(bound_h), int(bound_h * 3600)))
    for tc in (T_CHK_PLAN, 30.0):
        e = (base_exact + n_chk * Fraction(repr(tc))) / 3600
        print("  t_chk = %.0f s: E = %s... h; E <= bound: %s (margin %s... h) (digits truncated)"
              % (tc, trunc_digits(e, 4), e <= bound_h, trunc_digits(bound_h - e, 4)))
    tc12 = t_chk_at_bound(Fraction(H_OWNER))
    tc12_dn = floor_cent(tc12)
    e_dn = (base_exact + n_chk * tc12_dn) / 3600
    e_up = (base_exact + n_chk * (tc12_dn + Fraction(1, 100))) / 3600
    print("  t_chk at which E equals the bound (exact; other constants as in v1): %s s = %s... s (digits truncated)"
          % (tc12, trunc_digits(tc12, 9)))
    print("  rounded down to 0.01 s: %.2f s; E(%.2f s) = %s... h <= %s h: %s; E(%.2f s) = %s... h > %s h: %s"
          " (digits truncated)" % (float(tc12_dn), float(tc12_dn), trunc_digits(e_dn, 6), float(bound_h), e_dn <= bound_h,
                                   float(tc12_dn + Fraction(1, 100)), trunc_digits(e_up, 6), float(bound_h), e_up > bound_h))
    print("  t_chk at which E equals the bound for H = %.1f h (revision 1 suggestion): %s... s (truncated), margin over"
          " %.0f s: %s... s (truncated)" % (H, trunc_digits(tc_105, 6), T_CHK_PLAN,
                                           trunc_digits(tc_105 - Fraction(repr(T_CHK_PLAN)), 4)))
    assert abs(float(base_exact + n_chk * Fraction(repr(T_CHK_PLAN))) - sec) < 1e-6   # exact and float sums agree

    # ---- EXPECTED: items 7 and 11h ---------------------------------------------------------------------------
    # F and A: stop at the upper end of the item-6 interval of s_0.80 (first v1 dose point with Acq >= 0.80), switch to
    # fine checks at the earliest step the v1 records allow (the coarse check after the last dose point with Acq < 0.50):
    # the most checks within the intervals. L selection and main L: to S_max. Other counts as in the upper bound.
    def segments(t_chk_value, l_checks_per_run, use_expected):
        """GPU seconds per segment of protocol section 10 (segment T separately); TEST = steps 10-11."""
        pfv = pf
        if use_expected:
            f_steps = sum(expected_runs[("F", s)][0] for s in SEEDS)
            a_steps = sum(expected_runs[("A", s)][0] for s in SEEDS)
            f_chk = sum(expected_runs[("F", s)][1] for s in SEEDS)
            a_chk = sum(expected_runs[("A", s)][1] for s in SEEDS)
        else:
            f_steps = a_steps = 3 * S_MAX
            f_chk = a_chk = 3 * chk_max
        st = st_per_run * 3       # s_t per method (upper bound, also in the expected value)
        seg = {
            "1 (steps 1-5)": pfv["G"] + 3 * t_chk_value + 7 * pfv["t_load"] + (3 * 60 + 3 * 330) * pfv["t_F"]
            + 8 * pfv["t_ev"] + 6 * pfv["t_save"] + 4 * pfv["t_reload"],
            "2 (steps 6-7)": 9 * pfv["t_load"] + 9 * 330 * pfv["t_F"] + 12 * pfv["t_ev"] + 9 * pfv["t_save"]
            + 3 * pfv["t_reload"],
            "3 (step 7a)": 2 * pfv["t_load"] + 2 * S_MAX * pfv["t_L"] + 2 * l_checks_per_run * t_chk_value,
            "4 (main F)": 3 * pfv["t_load"] + f_steps * pfv["t_F"] + f_chk * t_chk_value
            + st * (pfv["t_ev"] + pfv["t_save"]),
            "5 (main A)": 6 * pfv["t_load"] + a_steps * pfv["t_A"] + a_chk * t_chk_value
            + st * (pfv["t_ev"] + pfv["t_save"]),
            "6 (main L)": 3 * pfv["t_load"] + 3 * S_MAX * pfv["t_L"] + 3 * l_checks_per_run * t_chk_value
            + st * (pfv["t_ev"] + pfv["t_save"]),
            "7 (step 9)": 0.0,      # no GPU term in the ST11 formula (CPU computation from committed records)
            "TEST (steps 10-11)": pfv["t_load"] + 27 * pfv["t_reload"] + counts["test_full"] * TEST_FULL_RATIO * pfv["t_ev"]
            + counts["test_fact"] * TEST_FACT_RATIO * pfv["t_ev"],
        }
        return seg, {"f_steps": f_steps, "a_steps": a_steps, "f_chk": f_chk, "a_chk": a_chk}

    seg_up, _ = segments(T_CHK_PLAN, chk_max, False)
    assert abs(sum(seg_up.values()) - sec) < 1e-6, (sum(seg_up.values()), sec)
    l_coarse_only = checks_in_run(None, S_MAX)
    print("EXPECTED (reference only, in no threshold; t_chk = %.1f s): F and A stop at the upper end of the item-6"
          " interval of s_0.80 and switch to fine checks at the earliest step the v1 records allow (the most checks"
          " within the intervals); L selection and main L train to S_max; s_t, saves, reloads and the TEST list as in"
          " the upper bound" % T_CHK_PLAN)
    for (m, s), (stop, ch) in expected_runs.items():
        print("  %s-seed%d: stop at %d, checks %d" % (m, s, stop, ch))
    variants = (("L checks at the upper bound (%d per run)" % chk_max, chk_max),
                ("L coarse checks only (%d per run: 15, 30, ..., %d; L never reaches 0.50)" % (l_coarse_only, S_MAX),
                 l_coarse_only))
    exp = []
    for label, lc in variants:
        seg, info = segments(T_CHK_PLAN, lc, True)
        exp.append(seg)
        print("  variant: %s: F steps %d, checks %d; A steps %d, checks %d; E_expected = %.1f s = %.3f h"
              % (label, info["f_steps"], info["f_chk"], info["a_steps"], info["a_chk"], sum(seg.values()),
                 sum(seg.values()) / 3600))
    print("  per segment (hours; t_chk = %.1f s): segment | upper bound | expected (L checks upper) | expected (L coarse only)"
          % T_CHK_PLAN)
    for k in seg_up:
        print("    %-20s %7.3f %7.3f %7.3f" % (k, seg_up[k] / 3600, exp[0][k] / 3600, exp[1][k] / 3600))
    print("    %-20s %7.3f %7.3f %7.3f" % ("total", sum(seg_up.values()) / 3600, sum(exp[0].values()) / 3600,
                                         sum(exp[1].values()) / 3600))

    # ---- GPU TRIAL / DISK --------------------------------------------------------------------------------------
    trial = (5 * pf["t_load"]                       # F, L 1e-4, L 3e-4, A, A's base copy
             + 12 * (pf["t_F"] + 2 * pf["t_L"] + pf["t_A"])
             + 16 * T_CHK_PLAN                      # 4 runs x 4 checks (steps 3, 6, 9, 12)
             + 4 * (pf["t_save"] + pf["t_ev"])      # forced save + full DEV evaluation in each run
             + pf["t_reload"] + TEST_FULL_RATIO * pf["t_ev"])   # one TEST code path with DEV inputs
    print("GPU TRIAL (segment T; not in H; cap 0.5 h per trial): estimate %.1f s = %.3f h" % (trial, trial / 3600))
    full = 15 + 2 * 6 + 1 + 2       # always saved; s_t of F and A (6 runs x 2); preflight 1; trial F and A
    adapters = 2 * 3 + 2            # s_t of main L (3 runs x 2); trial L 1e-4 and 3e-4
    disk = full * GB_FULL + adapters * GB_ADAPTER
    print("DISK (upper bound): full FP32 checkpoints %d (always saved 15 + s_t of F and A 12 + preflight 1 + trial 2)"
          " x %.2f GB = %.1f GB; L adapters %d (s_t of main L 6 + trial 2) x %.2f GB = %.1f GB; total %.1f GB;"
          " suggestion = 1.2 x total rounded up to 50 GB: %d GB"
          % (full, GB_FULL, full * GB_FULL, adapters, GB_ADAPTER, adapters * GB_ADAPTER, disk,
             math.ceil(1.2 * disk / 50) * 50))
    print("RESULT: DONE")
    return 0


if __name__ == "__main__":
    sys.exit(main())
