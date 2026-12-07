"""SANDBOX：不是证据

SB2 GPU time estimate (推算 / an estimate, not a measurement; metrix/CLAUDE.md section 12 item 6). Standard library
only.

Per run: the operations of sb2_train.run_stage in the expected scenario (SCENARIO: the switch step c0 = first coarse
check with a >= 0.70, the first a >= 0.80, the end = first a >= 0.92 or S_max), each at the planning cost of COSTS:
  load (+ restore for stages 2, 3) + end x t_step + (coarse checks up to c0) x t_full + 1 x t_target (the switch
  rescoring) + (end - c0) x t_target [+ t_other + t_snapshot for a run a later run starts from].
Then the runs in order with the 55 / 60-minute rules: a run that would start at >= 55 min is NOT_RUN; a run that would
end after 60 min is CUT there (the script's guard stops a little earlier: before each operation it adds 1.5 x the
largest time measured for that kind) and every later run is NOT_RUN.

The same SCENARIO and COSTS drive the simulated-clock smoke (run_sb2.py --smoke --sim-clock), which runs the real guard
of sb2_train.py on them.
"""
import sys

SANDBOX_LABEL = "SANDBOX：不是证据"
SOFT, HARD = 55 * 60, 60 * 60
COARSE = 6

# seconds per operation (planning values)
COSTS = {"load": 5.5, "restore": 10.0, "snapshot": 10.0, "step_F": 0.239, "step_A": 0.349, "check_full": 14.8,
         "check_target": 7.4, "check_other": 7.4}
COST_BASIS = {
    "check_full": "推算: 14.8 s for the 480 learned DEV questions, the value of the SB2 message (E2 formal checks "
                  "measured about 14.9-15.0 s per check, metrix/e2/results/runs/F-stage1-*.json)",
    "check_target": "推算: about half of check_full (240 questions), as the message says",
    "check_other": "推算: as check_target",
    "step_F": "measured in E2 (t_F mean 0.236-0.239 s per F step, E2 runs); the larger value",
    "step_A": "measured in E2 (t_A 0.349 s, metrix/e2/ARM_SPACE.json compute constants)",
    "load": "measured in E2 (t_load 2.3-5.5 s); the larger value",
    "restore": "推算, not measured: load_state_dict of a CPU copy (about 6.8 GB float32) onto the GPU; E2's reload "
               "from disk took about 20 s, a CPU copy is expected to be faster",
    "snapshot": "推算, not measured: copying the state dict to CPU memory (about 6.8 GB)",
}
SNAPSHOT_RUNS = ("F-stage1-707", "F-seq-707", "A-stage1-707")

# run, method, stage number, S_max, c0 (0: per-step from step 1), first >= 0.80, end, reaches 0.92, basis
SCENARIO = (
    ("F-stage1-707", "F", 1, 180, 66, 72, 132, True,
     "c0: E2 formal F stage 1 would switch at 60 (seed 101: 0.717 at 60) and 66 (seed 202: 0.6625 at 60, 0.783 at "
     "66) with checks every 6 (metrix/e2/results/runs/F-stage1-101.json, -202.json); SB1 stage 1: 0.717 at 66. "
     "End 132: assumed (no run measured 0.92 in stage 1)"),
    ("F-seq-707", "F", 2, 150, 48, 54, 114, True,
     "SB1 F-seq stage 2 (metrix/sandbox/sb1/results/sb1_result.json): 0.742 at 48, 0.838 at 54, 0.917 at 102, 0.921 "
     "at 114 (other batches than E2's)"),
    ("F-cons-707", "F", 3, 150, 6, 12, 72, True,
     "assumed: a_0 = Acq1 at F-seq's first 0.80 (SB1: 0.604), batch 1 relearned within one coarse interval; end 72 "
     "assumed"),
    ("F-rep4-707", "F", 2, 300, 84, 126, 300, False,
     "SB1 F-replay stage 2 (4 + 4 rows per step, as F-rep4): 0.70 at 84, 0.817 at 126, 0.79-0.82 up to 186: never "
     "0.92 -> S_max 300"),
    ("F-rep1-707", "F", 2, 180, 54, 60, 132, True,
     "assumed: between F-seq (8 + 0) and F-rep4 (4 + 4)"),
    ("F-stage1-808", "F", 1, 180, 66, 72, 132, True, "assumed: as seed 707"),
    ("A-stage1-707", "A", 1, 180, 54, 60, 120, True,
     "SB1 A stage 1: 0.7125 at 54, 0.842 at 60; end 120 assumed"),
    ("A-seq-707", "A", 2, 150, 36, 42, 90, True,
     "SB1 A-seq stage 2: 0.733 at 36, 0.808 at 42, 0.896-0.913 at 54-78, 0.921 at 90"),
)


def run_seconds(row, costs=COSTS):
    """{term: seconds} of one run of the scenario."""
    name, method, number, s_max, c0, f80, end, _, _ = row
    coarse = c0 // COARSE if c0 else 0
    out = {"load": costs["load"], "restore": costs["restore"] if number > 1 else 0.0,
           "steps": end * costs["step_%s" % method], "coarse_checks": coarse * costs["check_full"],
           "switch_rescore": costs["check_target"] if c0 else 0.0,
           "per_step_checks": (end - c0) * costs["check_target"],
           "snapshot": costs["check_other"] + costs["snapshot"] if name in SNAPSHOT_RUNS else 0.0}
    out["total"] = sum(out.values())
    out["counts"] = {"steps": end, "coarse_checks": coarse, "per_step_checks": end - c0}
    return out


def schedule(scenario=SCENARIO, costs=COSTS):
    """[(run, status, start minute, end minute, run minutes)] with the 55 / 60-minute rules."""
    t, out, stopped = 0.0, [], False
    for row in scenario:
        sec = run_seconds(row, costs)["total"]
        if stopped or t >= SOFT:
            out.append((row[0], "NOT_RUN", None, None, sec / 60))
            stopped = True
            continue
        if t + sec > HARD:
            out.append((row[0], "CUT", t / 60, HARD / 60, sec / 60))
            t, stopped = HARD, True
            continue
        out.append((row[0], "DONE", t / 60, (t + sec) / 60, sec / 60))
        t += sec
    return out


def main():
    print(SANDBOX_LABEL)
    print("SB2 GPU time estimate (推算; COSTS below; SCENARIO = expected switch / 0.80 / end steps)")
    for k, v in COSTS.items():
        print("  %-13s %7.3f s  %s" % (k, v, COST_BASIS[k]))
    print()
    print("%-14s %5s %5s %5s %6s | %6s %6s %6s %6s %6s %6s | %7s" % (
        "run", "c0", "0.80", "end", "0.92", "load+", "steps", "coarse", "switch", "step-c", "snap", "minutes"))
    for row in SCENARIO:
        r = run_seconds(row)
        print("%-14s %5d %5d %5d %6s | %6.1f %6.1f %6.1f %6.1f %6.1f %6.1f | %7.2f" % (
            row[0], row[4], row[5], row[6], "yes" if row[7] else "never", r["load"] + r["restore"], r["steps"],
            r["coarse_checks"], r["switch_rescore"], r["per_step_checks"], r["snapshot"], r["total"] / 60))
    total = sum(run_seconds(row)["total"] for row in SCENARIO)
    print("all eight runs: %.1f min (no limit)" % (total / 60))
    print()
    print("with the 55 / 60-minute rules:")
    for name, status, t0, t1, m in schedule():
        print("  %-14s %-8s %s  (run alone %.1f min)" % (
            name, status, "—" if t0 is None else "%5.1f -> %5.1f min" % (t0, t1), m))
    print()
    for row in SCENARIO:
        print("basis %-14s %s" % (row[0], row[8]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
