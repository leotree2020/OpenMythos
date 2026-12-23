"""SANDBOX：不是证据

SB2 GPU time estimate under the stop rule of the script revision task (metrix/sandbox/sb2/OWNER_MESSAGE.md, part A
items 1, 2 and 4): every stage ends 12 steps after the first a >= 0.80 of its target batch (each of those steps
checked) or at its S_max; nine runs. Every number below is marked 实测 (measured on the A100 in an earlier run, with
its source file) or 推算 (derived or assumed); the run totals combine both and are 推算 (metrix/CLAUDE.md section 12
item 6). Standard library only.

Per run: the operations of sb2_train.run_stage for the scenario row (c0 = the first coarse check with a >= 0.70,
f80 = the first a >= 0.80, end = min(f80 + 12, S_max), or S_max when a never reaches 0.80), each at the cost of COSTS:
  load (+ restore for stages 2, 3) + end x t_step + (c0 / 6 coarse checks) x t_full + 1 x t_target (the target
  rescored alone at the switch step) + (end - c0) x t_target [+ t_other + t_snapshot for a run a later run starts
  from: F-stage1-707, F-seq-707, A-stage1-707].
Then the runs in order with the 55 / 60-minute rules: a run that would start at >= 55 min is NOT_RUN; a run that would
end after 60 min is CUT there (the script's guard stops a little earlier: before each operation it adds 1.5 x the
largest time measured for that kind) and every later run is NOT_RUN.

Two scenarios: SCENARIO (expected; c0 and f80 from the measured E2 and SB1 runs named in each row) and SLOW (as
SCENARIO, but F-rep4 never reaches 0.80 before its S_max 300: SB1's F-replay, the same 4 + 4 rows per step, stayed
at 0.79-0.82 from step 126 to 186). The simulated-clock smoke (run_sb2.py --smoke --sim-clock) follows SLOW (SIM),
so that the real guard of sb2_train.py meets the time rules on the CPU.
"""
import sys

SANDBOX_LABEL = "SANDBOX：不是证据"
SOFT, HARD = 55 * 60, 60 * 60
COARSE = 6
AFTER = 12                                  # sb2_train.AFTER (test_sb2.py checks they are equal)
MEASURED, DERIVED = "实测", "推算"

# seconds per operation
COSTS = {"load": 5.52, "restore": 10.0, "snapshot": 10.0, "step_F": 0.2415, "step_A": 0.3534, "check_full": 15.13,
         "check_target": 7.565, "check_other": 7.565}
COST_BASIS = {
    "load": (MEASURED, "t_load 5.52 s, metrix/e2/ARM_SPACE.json compute.constants_seconds (v1b preflight); E2 "
                       "preflight 5.26 s (metrix/e2/results/preflight_record.json); the larger"),
    "restore": (DERIVED, "not measured: load_state_dict of the CPU copy (about 6.8 GB float32) onto the GPU; E2's "
                         "reload from disk measured 20.16 s (preflight_record.json t_reload), a CPU copy is expected "
                         "to be faster"),
    "snapshot": (DERIVED, "not measured: copying the state dict to CPU memory (about 6.8 GB)"),
    "step_F": (MEASURED, "mean step_seconds of E2's formal F stage 1: 0.2415 s (seed 101, 66 steps), 0.2390 s "
                         "(seed 202, 69 steps), metrix/e2/results/runs/F-stage1-*.json; the larger"),
    "step_A": (MEASURED, "t_A 0.3534 s, E2 preflight (preflight_record.json measured_seconds; steps 2 on)"),
    "check_full": (MEASURED, "the largest of the 24 E2 formal F stage 1 checks, which score the same 480 learned DEV "
                             "questions once: 14.84-15.13 s (event_seconds, metrix/e2/results/runs/F-stage1-*.json); "
                             "E2 preflight t_chk 14.77 s (F), 14.56 s (A)"),
    "check_target": (DERIVED, "half of check_full (240 of the 480 questions); not measured"),
    "check_other": (DERIVED, "as check_target"),
}
SNAPSHOT_RUNS = ("F-stage1-707", "F-seq-707", "A-stage1-707")

# run, method, stage number, S_max, c0 (0: per-step from step 1), f80 (None: never >= 0.80 before S_max), basis.
# c0 and f80 are 推算 for SB2 (other seeds or other batches than the runs they come from); the basis names the
# measured runs. Checks of those runs were every 3, 6 or 12 steps, so the per-step f80 can be earlier.
SCENARIO = (
    ("F-stage1-707", "F", 1, 180, 66, 72,
     "实测 E2 formal F stage 1 (metrix/e2/results/runs/F-stage1-101.json, -202.json; checks every 3 steps from a >= "
     "1/2): seed 101 0.675 at 57, 0.717 at 60, 0.763 at 63, 0.821 at 66; seed 202 0.663 at 60, 0.704 at 63, 0.783 at "
     "66, 0.871 at 69; SB1 stage 1 (checks every 6): 0.717 at 66, 0.762 at 72, 0.821 at 78. 推算: c0 66, f80 72"),
    ("F-seq-707", "F", 2, 150, 48, 54,
     "实测 SB1 F-seq stage 2 (metrix/sandbox/sb1/results/sb1_result.json; checks every 6, other batches than E2's): "
     "0.567 at 36, 0.650 at 42, 0.742 at 48, 0.838 at 54. 推算: c0 48, f80 54"),
    ("F-cons-707", "F", 3, 150, 6, 12,
     "no measured stage 3. 推算: a_0 = Acq1 at F-seq's first 0.80 (SB1: 0.604 at F-seq stage 2 step 54), batch 1 "
     "relearned within one coarse interval: c0 6, f80 12"),
    ("F-rep4-707", "F", 2, 300, 84, 126,
     "实测 SB1 F-replay stage 2 (4 + 4 rows per step, as F-rep4; checks every 6): 0.621 at 78, 0.700 at 84, 0.750 at "
     "90, 0.767 at 96, 0.746 at 102, 0.771 at 120, 0.817 at 126, then 0.787-0.817 to 186. 推算: c0 84, f80 126"),
    ("F-rep1-707", "F", 2, 180, 54, 60,
     "no measured run with 7 + 1 rows. 推算: between F-seq (8 + 0) and F-rep4 (4 + 4), near F-seq: c0 54, f80 60"),
    ("F-stage1-808", "F", 1, 180, 66, 72, "推算: as F-stage1-707 (the same measured runs)"),
    ("A-stage1-707", "A", 1, 180, 54, 60,
     "实测 SB1 A stage 1 (checks every 6): 0.671 at 48, 0.713 at 54, 0.842 at 60. 推算: c0 54, f80 60"),
    ("A-seq-707", "A", 2, 150, 36, 42,
     "实测 SB1 A-seq stage 2 (checks every 6): 0.221 at 24, 0.733 at 36, 0.808 at 42. 推算: c0 36, f80 42"),
    ("F-stage1-909", "F", 1, 180, 66, 72, "推算: as F-stage1-707 (the same measured runs)"),
)
SLOW = tuple(r[:5] + (None, "推算 (slow case): a stays below 0.80 to S_max 300 (SB1 F-replay: 0.787-0.817 from 126 "
                            "to 186)") if r[0] == "F-rep4-707" else r for r in SCENARIO)
SIM = SLOW                                   # the scenario of the simulated-clock smoke


def end_step(row):
    """The last step of the run: min(f80 + AFTER, S_max), or S_max when f80 is None."""
    s_max, f80 = row[3], row[5]
    return s_max if f80 is None else min(f80 + AFTER, s_max)


def run_seconds(row, costs=COSTS):
    """{term: seconds} of one run of a scenario, with "counts" and "total"."""
    name, method, number, s_max, c0, f80, _ = row
    end = end_step(row)
    coarse = c0 // COARSE if c0 else 0
    out = {"load": costs["load"], "restore": costs["restore"] if number > 1 else 0.0,
           "steps": end * costs["step_%s" % method], "coarse_checks": coarse * costs["check_full"],
           "switch_rescore": costs["check_target"] if c0 else 0.0,
           "per_step_checks": (end - c0) * costs["check_target"],
           "snapshot": costs["check_other"] + costs["snapshot"] if name in SNAPSHOT_RUNS and f80 is not None else 0.0}
    out["total"] = sum(out.values())
    out["counts"] = {"end": end, "steps": end, "coarse_checks": coarse, "per_step_checks": end - c0}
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


def print_scenario(title, scenario):
    print(title)
    print("%-14s %4s %5s %4s | %7s %7s %7s %7s %8s %7s | %7s" % (
        "run", "c0", "f80", "end", "load+", "steps", "coarse", "switch", "per-step", "snap", "minutes"))
    print("%-14s %4s %5s %4s | %7s %7s %7s %7s %8s %7s | %7s" % (
        "(basis)", DERIVED, DERIVED, DERIVED, "*1", "*2", "*2", DERIVED, DERIVED, DERIVED, DERIVED))
    for row in scenario:
        r = run_seconds(row)
        print("%-14s %4d %5s %4d | %7.1f %7.1f %7.1f %7.1f %8.1f %7.1f | %7.2f" % (
            row[0], row[4], "never" if row[5] is None else row[5], r["counts"]["end"], r["load"] + r["restore"],
            r["steps"], r["coarse_checks"], r["switch_rescore"], r["per_step_checks"], r["snapshot"],
            r["total"] / 60))
    total = sum(run_seconds(row)["total"] for row in scenario)
    print("all nine runs: %.1f min (推算; without the 55 / 60-minute rules)" % (total / 60))
    print("with the 55 / 60-minute rules:")
    for name, status, t0, t1, m in schedule(scenario):
        print("  %-14s %-8s %s  (run alone %.1f min)" % (
            name, status, "—" if t0 is None else "%5.1f -> %5.1f min" % (t0, t1), m))
    lost = [name for name, status, _, _, _ in schedule(scenario) if status != "DONE"]
    print("runs not finished: %s" % (", ".join(lost) if lost else "none"))
    print()


def main():
    print(SANDBOX_LABEL)
    print("SB2 GPU time estimate, stop rule: 12 steps after the first a >= 0.80 or S_max (OWNER_MESSAGE.md, script "
          "revision task A1); nine runs (A2)")
    print("costs (seconds per operation):")
    for k, v in COSTS.items():
        print("  %-13s %7.4f s  %s: %s" % (k, v, COST_BASIS[k][0], COST_BASIS[k][1]))
    print("columns: c0, f80, end: step counts, 推算 (basis lines below); load+ = load (实测) + restore (推算); "
          "*1: 实测 for stage 1, 实测 + 推算 for stages 2, 3; *2: 推算 count x 实测 cost; switch, per-step, snap: "
          "推算 cost (per-step: 推算 count x 推算 cost); minutes: 推算")
    print()
    print_scenario("SCENARIO (expected):", SCENARIO)
    print_scenario("SLOW (F-rep4 never reaches 0.80 before S_max 300; the simulated-clock smoke follows this one):",
                   SLOW)
    for row in SCENARIO:
        print("basis %-14s %s" % (row[0], row[6]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
