"""SANDBOX：不是证据

SB1 GPU time per arm from the v1b measured constants (OWNER_MESSAGE.md part 五). Reads the committed v1b records
(metrix/e1-v1b/results/preflight_record.json and results/runs/{F,A}-seed*.json); standard library only.

  python3 metrix/sandbox/sb1/estimate_gpu_time.py

Constants: t_load, t_ev (the preflight's full DEV evaluation, without a checkpoint save: SB1 saves none), t_F and t_A
(per step, preflight steps 2-20), t_chk (mean of every check of the v1b main F and A runs: the same 480 questions x 4
candidates as an SB1 check). Each case counts, per arm: one model load, the steps, the checks of the SB1 schedule
(coarse 12 until 0.50, fine 6, every 12 in the 60 steps after 0.80) and 3 full DEV evaluations; plus N once (load +
evaluation). Scenarios (assumptions, not measurements):
  expected: stage 1 reaches 0.50 at step 60 and 0.80 at step 84 (v1b F / A needed 4.4-4.8 passes of 30 steps; a
            batch of 120 facts makes a pass 15 steps; the 30-step warmup covers 2 passes); stage 2 likewise for F-seq
            and A-seq; F-replay's stage 2 sees batch 2 at half the rate per step: 0.50 at step 120, 0.80 at step 168.
  cap:      every stage to its cap with the most checks (0.50 at step 12, 0.80 never in stage 1, reached only at
            step 240 in stage 2, + 60 steps): the per-arm upper bound; the 55 / 60-minute limit of run_sb1.py cuts
            the run before the three arms could all take it.
"""
import json
import statistics
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
V1B = REPO / "metrix" / "e1-v1b" / "results"


def checks(q0, reach, post, s_max=240, coarse=12, fine=6, post_steps=60, post_every=12):
    """(steps, number of checks) of one stage."""
    n = q0 // coarse                                 # coarse checks up to q0
    last = reach if reach is not None else s_max
    n += (last - q0) // fine
    steps = last
    if post and reach is not None:
        n += post_steps // post_every
        steps += post_steps
    return steps, n


def main():
    print("SANDBOX：不是证据")
    pre = json.loads((V1B / "preflight_record.json").read_text())["preflight"]["measured_seconds"]
    chk = []
    for m in ("F", "A"):
        for s in (101, 202, 303):
            chk += [c["event_seconds"] for c in json.loads((V1B / "runs" / ("%s-seed%d.json" % (m, s))).read_text())["checks"]]
    c = {"t_load": pre["t_load"], "t_ev": pre["t_ev"], "t_F": pre["t_F"], "t_A": pre["t_A"],
         "t_chk": statistics.mean(chk)}
    print("v1b constants (seconds): %s; t_chk = mean of %d checks (max %.2f)" % (
        json.dumps({k: round(v, 4) for k, v in c.items()}), len(chk), max(chk)))
    cases = {
        "expected": {"F-seq": ((60, 84, False), (60, 84, True)), "F-replay": ((60, 84, False), (120, 168, True)),
                     "A-seq": ((60, 84, False), (60, 84, True))},
        "cap": {a: ((12, None, False), (12, 240, True)) for a in ("F-seq", "F-replay", "A-seq")},
    }
    n_sec = c["t_load"] + c["t_ev"]
    for case, arms in cases.items():
        total = n_sec
        print("\n[%s] N: load + full DEV evaluation = %.0f s" % (case, n_sec))
        for arm, stages in arms.items():
            t_step = c["t_A"] if arm.startswith("A") else c["t_F"]
            steps = nchk = 0
            for q0, reach, post in stages:
                s, n = checks(q0, reach, post)
                steps, nchk = steps + s, nchk + n
            sec = c["t_load"] + steps * t_step + nchk * c["t_chk"] + 3 * c["t_ev"]
            total += sec
            print("  %-8s steps %3d x %.4f = %5.0f s; checks %2d x %.2f = %5.0f s; 3 evaluations = %4.0f s; load %.0f s;"
                  " arm %5.0f s = %4.1f min" % (arm, steps, t_step, steps * t_step, nchk, c["t_chk"], nchk * c["t_chk"],
                                                 3 * c["t_ev"], c["t_load"], sec, sec / 60))
        print("  total %.0f s = %.1f min%s" % (total, total / 60, " (above the 55-minute limit: run_sb1.py stops "
                                                                   "starting arms and evaluations at 55 min)"
                                               if total > 55 * 60 else ""))


if __name__ == "__main__":
    main()
