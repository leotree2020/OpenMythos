"""METRIX-E1-V1B protocol draft, self-check of Task Order part 4, items 1 and 2 (Executor's script).

Reads only committed E1-V1 rerun records (no model weights, no TEST, CPU only, standard library only):
  metrix/e1-v1/results/runs/{F,L,A}-seed{101,202,303}.json   (the 9 curves, 10 dose points each = 90 Acq)
  metrix/e1-v1/results/n_dev_record.json                     (N on DEV; only for the supplementary D2 part)

Prints:
  A. the 90 Acq values (exact, from dose_points[*].acq), each re-derived from the per-fact Scores of the 240
     learned facts (units.scores) and from the step / pass fields;
  B. item 1: per method, the rise of Acq between adjacent dose points, the step gap, and the rise per 3 steps
     (rise * 3 / step gap); the per-method maximum rise and the per-method maximum per-3-step rise; the margin of
     the overshoot tolerance 0.05 over these; the largest drops (non-monotonic intervals);
  C. item 2: the first pass with Acq >= 0.90 (and >= 0.70, >= 0.80) per (method, seed); whether it is within
     S_max = 480 steps (16 passes);
  D. supplementary (basis of the D2c diagnostic, protocol V1B section "v1 的 DEV 结果在本版设计中的使用"): the share
     of the most predicted D2 letter, Acc_D2 and the letter-centred accuracy Acc_c of N and of the 90 dose points.

Usage (from the repository root): python3 -I metrix/e1-v1b/audit/v1_curves_selfcheck.py
"""
import json
import math
import sys
from fractions import Fraction

RUNS_DIR = "metrix/e1-v1/results/runs"
N_DEV = "metrix/e1-v1/results/n_dev_record.json"
METHODS = ("F", "L", "A")
SEEDS = (101, 202, 303)
TARGETS = (Fraction("0.70"), Fraction("0.80"), Fraction("0.90"))
CHECK_INTERVAL = 3          # c (Task Order part 3 item 2a)
OVERSHOOT_TOL = Fraction("0.05")
S_MAX_STEPS = 480           # Task Order part 3 item 2d
STEPS_PER_PASS = 30


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def f4(x):
    return "%.4f" % float(x)


def learned_acq(scores):
    """Acc(DEV-QA, learned) = mean over the 240 learned facts of Score (exact)."""
    vals = [Fraction(v) for k, v in scores.items() if k.startswith("E1V1-L-")]
    if len(vals) != 240:
        raise SystemExit("expected 240 learned facts, got %d" % len(vals))
    return sum(vals, Fraction(0)) / len(vals)


def main():
    curves = {}
    d2_units = {}
    print("# METRIX-E1-V1B self-check of Task Order part 4 items 1-2 (inputs: committed E1-V1 rerun records)")
    print("## A. the 90 Acq values")
    problems = 0
    for m in METHODS:
        for s in SEEDS:
            rec = load("%s/%s-seed%d.json" % (RUNS_DIR, m, s))
            pts = []
            for dp in rec["dose_points"]:
                a = Fraction(dp["acq"])
                a2 = learned_acq(dp["units"]["scores"])
                ok = (a == a2 == Fraction(dp["summary"]["acq"]) and dp["step"] == STEPS_PER_PASS * dp["pass"])
                problems += 0 if ok else 1
                pts.append((dp["pass"], dp["step"], a))
                d2_units[(m, s, dp["pass"])] = dp["units"]["d2"]
            curves[(m, s)] = pts
            print("%s-seed%d passes %s" % (m, s, [p for p, _, _ in pts]))
            print("   Acq exact %s" % [str(a) for _, _, a in pts])
            print("   Acq float %s" % [f4(a) for _, _, a in pts])
    n_points = sum(len(v) for v in curves.values())
    print("points %d; mismatches between acq field, summary.acq, recomputed mean of learned Scores, step = 30*pass: %d"
          % (n_points, problems))
    if n_points != 90 or problems:
        print("RESULT: FAIL")
        return 1

    print()
    print("## B. item 1: rise between adjacent dose points (rise = a_j - a_{j-1}; per-3-step rise = rise * 3 / gap)")
    overall_max3 = None
    for m in METHODS:
        rows = []
        for s in SEEDS:
            pts = curves[(m, s)]
            for (k0, s0, a0), (k1, s1, a1) in zip(pts, pts[1:]):
                gap = s1 - s0
                rise = a1 - a0
                rows.append((m, s, k0, k1, gap, rise, rise * CHECK_INTERVAL / gap))
        print("method %s: %d intervals" % (m, len(rows)))
        for (_, s, k0, k1, gap, rise, r3) in rows:
            print("   seed %d passes %2d->%2d steps %3d->%3d gap %3d rise %+.4f (%s) per-3-step %+.4f"
                  % (s, k0, k1, k0 * STEPS_PER_PASS, k1 * STEPS_PER_PASS, gap, float(rise), rise, float(r3)))
        mx = max(rows, key=lambda r: r[5])
        mx3 = max(rows, key=lambda r: r[6])
        mn = min(rows, key=lambda r: r[5])
        n_down = sum(1 for r in rows if r[5] < 0)
        print("   MAX RISE %s: %.4f (%s), seed %d, passes %d->%d, step gap %d, per-3-step average %.4f"
              % (m, float(mx[5]), mx[5], mx[1], mx[2], mx[3], mx[4], float(mx[6])))
        print("   MAX PER-3-STEP RISE %s: %.4f, seed %d, passes %d->%d, step gap %d (rise %.4f)"
              % (m, float(mx3[6]), mx3[1], mx3[2], mx3[3], mx3[4], float(mx3[5])))
        print("   LARGEST DROP %s: %.4f, seed %d, passes %d->%d, step gap %d; intervals with a drop: %d of %d"
              % (m, float(mn[5]), mn[1], mn[2], mn[3], mn[4], n_down, len(rows)))
        print("   tolerance 0.05 minus max per-3-step rise: %.4f; ratio 0.05 / max per-3-step rise: %.2f"
              % (float(OVERSHOOT_TOL - mx3[6]), float(OVERSHOOT_TOL / mx3[6])))
        if overall_max3 is None or mx3[6] > overall_max3[6]:
            overall_max3 = mx3
    print("OVERALL MAX PER-3-STEP RISE: %.4f (method %s, seed %d, passes %d->%d, gap %d); margin to 0.05: %.4f"
          % (float(overall_max3[6]), overall_max3[0], overall_max3[1], overall_max3[2], overall_max3[3],
             overall_max3[4], float(OVERSHOOT_TOL - overall_max3[6])))
    print("smallest step gap between adjacent v1 dose points: %d steps (no v1 data at %d-step spacing)"
          % (min(b[1] - a[1] for v in curves.values() for a, b in zip(v, v[1:])), CHECK_INTERVAL))
    print("Acq resolution: 1/480 = %.6f (Score per fact in {0, 1/2, 1}, 240 learned facts)" % (1 / 480))
    print("LIMITATION: these are averages over gaps of >= 30 steps; the largest rise within any 3 steps (which bounds")
    print("  the overshoot Acq(s_t) - t) cannot be determined from v1 data; the curves are not monotonic (drops above),")
    print("  so Acq between dose points can move up and down by more than the averaged rate.")

    print()
    print("## C. item 2: first pass with Acq >= t (S_max = %d steps = %d passes)" % (S_MAX_STEPS, S_MAX_STEPS // STEPS_PER_PASS))
    for m in METHODS:
        for s in SEEDS:
            out = []
            for t in TARGETS:
                first = next((k for k, _, a in curves[(m, s)] if a >= t), None)
                within = first is not None and first * STEPS_PER_PASS <= S_MAX_STEPS
                out.append("t=%s first pass %s (%s)" % (f4(t)[:4], first if first is not None else "none in 32",
                                                       "within 16" if within else "NOT within 16"))
            print("%s-seed%d: %s" % (m, s, "; ".join(out)))
    a_first = {s: next((k for k, _, a in curves[("A", s)] if a >= TARGETS[2]), None) for s in SEEDS}
    a_in = [s for s in SEEDS if a_first[s] is not None and a_first[s] * STEPS_PER_PASS <= S_MAX_STEPS]
    print("A seeds with Acq >= 0.90 within 16 passes in v1: %s of 3 (%s); first passes %s"
          % (len(a_in), a_in, a_first))

    print()
    print("## D. supplementary: D2 letter shares and letter-centred accuracy (basis of D2c; report only)")
    n = load(N_DEV)
    rows = [("N", None, None, n["units"]["d2"])] + [(m, s, k, d2_units[(m, s, k)]) for (m, s, k) in sorted(
        d2_units, key=lambda x: (METHODS.index(x[0]), x[1], x[2]))]
    by_method = {}
    for m, s, k, units in rows:
        nI = len(units)
        mu = [math.fsum(u["scores"][l] for u in units) / nI for l in range(4)]
        share = [sum(1 for u in units if u["prediction"] == l) / nI for l in range(4)]
        acc = sum(1 for u in units if u["correct"]) / nI
        acc_c = 0
        for u in units:
            c = [u["scores"][l] - mu[l] for l in range(4)]
            a = u["answer_index"]
            acc_c += 1 if c[a] > max(c[l] for l in range(4) if l != a) else 0
        acc_c /= nI
        label = "N" if m == "N" else "%s-seed%d@%d" % (m, s, k)
        print("%-16s letter shares A/B/C/D %s max %.3f Acc_D2 %.4f Acc_c %.4f"
              % (label, ["%.3f" % x for x in share], max(share), acc, acc_c))
        by_method.setdefault(m, []).append((max(share), acc, acc_c))
    for m in ("N",) + METHODS:
        v = by_method[m]
        print("summary %s: dose points %d; max-letter share min %.3f max %.3f; points with max share >= 0.5: %d"
              % (m, len(v), min(x[0] for x in v), max(x[0] for x in v), sum(1 for x in v if x[0] >= 0.5)))
    print("RESULT: DONE")
    return 0


if __name__ == "__main__":
    sys.exit(main())
