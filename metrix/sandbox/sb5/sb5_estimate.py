"""SANDBOX：不是证据

SB5 GPU-time estimate (metrix/sandbox/sb5/OWNER_MESSAGE.md part C item 1; metrix/CLAUDE.md section 12 items 1, 3, 6):
the GPU seconds of every operation of run_sb5.py in three cases, each value marked 实测 (measured; the record it comes
from) or 推算 (derived; the basis), the sum per run, and a replay of the run's time rules (sb4_estimate.simulate: no
run starts at 55 minutes or later; no operation starts that would end after 60 minutes by 1.5 x the largest time of
its kind so far, the first estimates of sb4_limits.SB5_FIRST_ESTIMATE before that) that shows what would not finish.

Measured (A100 80GB PCIe; E2B formal and SB3 records, read only): the R-T training step (SB3 R-T-s1, 90 steps), the
coarse / per-step / other-batch scorings of the E2B check rule (every check of SB3's five runs), the full DEV evaluation,
the model load, state_sha256 of the loaded model (N's check), the snapshot and the restore (SB3), all through
sb4_estimate.measured where SB4 uses them too.
Derived (推算):
- the schedule of each run (the switch to per-step checks and s*): no R-T stage 2, no R-T at seed 202 and no R-T with
  replay has been run. EXPECTED takes the nearest measured schedule: stage 1 seed 202 = SB3 R-T-s1 (R-T, seed 101);
  stage 2 seed 101 / 202 = E2B F-seq-101 / F-seq-202 (F's sequential stage 2: R-T's facts and learning rate are F's);
  R-T + replay = E2B F-rep4-101 (the same stream). SLOW: switch and s* x 1.5 (switch rounded up to a coarse step), as
  SB3's estimate; LATEST: s* = S_max (the longest run that still stops; F-stage1 160, F-seq 120, F-rep4 200) with the
  same switch. Run 1 has no checks: 90 steps, one both-batch scoring (a coarse check's work) and the snapshot.
- the step of every run: R-T's measured step (stage 2 and the replay run train 8 fact sentences and the same 4 plain
  texts per step: the same work); checks and evaluation: the measured means (as SB3's estimate);
- D2' (only when SB4 selected one): sb4_estimate's 推算 of the largest candidate (chat-only, 700 items; the method is
  known only after SB4).
The 55-minute and x 1.5 rules are replayed on these values; a stage 2 whose stage 1 did not stop is NOT_RUN anyway.

  python metrix/sandbox/sb5/sb5_estimate.py
"""
import argparse
import math
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "sb4"))

import sb4_data as SD                       # noqa: E402  (puts sb3 and metrix/e2b/src on sys.path)
import sb4_estimate as EST4                 # noqa: E402
import sb4_limits as LM                     # noqa: E402

RUNS_DIR = SD.E2B_RESULTS / "runs"
SB3_RESULT = SD.SB3_DIR / "results" / "sb3_result.json"
COARSE = 6
S_MAX = {"F-stage1": 160, "F-seq.stage2": 120, "F-rep4.stage2": 200}
RUN1_STEPS = 90
CASES = ("EXPECTED", "SLOW", "LATEST")
# (run, stage key, number, the record whose (switch, s*) is EXPECTED's: (file, run) or None for run 1)
PLAN = (("R-T-s1-101", "F-stage1", 1, None),
        ("R-T-s2-101", "F-seq.stage2", 2, ("e2b", "F-seq-101")),
        ("R-T-s1-202", "F-stage1", 1, ("sb3", "R-T-s1")),
        ("R-T-s2-202", "F-seq.stage2", 2, ("e2b", "F-seq-202")),
        ("R-T-rep4-s2-101", "F-rep4.stage2", 2, ("e2b", "F-rep4-101")))
ORDER = tuple(p[0] for p in PLAN)
D2PRIME_TOKENS = max(v[0] for k, v in EST4.D2_TOKENS.items() if k != "F1")   # chat-only, 700 items

# Simulated-clock smoke (run_sb5.py --smoke --sim-clock): every operation advances the clock by these seconds, the
# schedules of SIM_ROWS; the designed outcomes are SIM_EXPECT (checked by sb5_estimate and the tests).
SIM_COSTS = {"hard": {"load": 5.0, "verify_n": 14.0, "restore": 4.0, "snapshot": 4.0, "step_R-T": 0.7,
                      "check_coarse": 16.0, "check_fine": 8.0, "check_other": 8.0, "check_end": 16.0,
                      "evaluation": 116.0, "d2prime": 121.0}}
SIM_COSTS["soft"] = dict(SIM_COSTS["hard"])
SIM_ROWS = {"hard": None,                   # LATEST's schedules (sim_rows)
            "soft": {"R-T-s2-101": (30, 120), "R-T-s1-202": (36, 160), "R-T-s2-202": (30, 64),
                     "R-T-rep4-s2-101": (36, 66)}}
SIM_EXPECT = {"hard": {"R-T-s1-101": "DONE", "R-T-s2-101": "DONE", "R-T-s1-202": "DONE", "R-T-s2-202": "CUT",
                       "R-T-rep4-s2-101": "NOT_RUN"},
              "soft": {"R-T-s1-101": "DONE", "R-T-s2-101": "DONE", "R-T-s1-202": "DONE", "R-T-s2-202": "DONE",
                       "R-T-rep4-s2-101": "NOT_RUN"}}


def rel(p):
    return EST4.rel(p)


def schedule_of(src):
    """(switch, s*) of a measured run: an E2B formal record or an SB3 run."""
    kind, name = src
    if kind == "e2b":
        st = EST4.load_json(RUNS_DIR / ("%s.json" % name))["stop"]
        return st["switch_step"], st["s_star"]
    run = next(r for r in EST4.load_json(SB3_RESULT)["runs"] if r["run"] == name)
    return run["switch_step"], run["s_star"]


def scenario_rows(case):
    """{run: (switch, s*)} of a case (推算; module docstring). Run 1: no checks."""
    out = {}
    for run, key, number, src in PLAN:
        if src is None:
            continue
        sw, ss = schedule_of(src)
        if case == "SLOW":
            sw = min(int(math.ceil(1.5 * sw / COARSE)) * COARSE, S_MAX[key] - COARSE)
            ss = min(int(math.ceil(1.5 * ss)), S_MAX[key])
        elif case == "LATEST":
            ss = S_MAX[key]
        out[run] = (sw, ss)
    return out


def measured():
    """sb4_estimate.measured plus SB3's checks, snapshot and restore (seconds; mean and max) and their sources."""
    m, src = EST4.measured()
    sb3 = EST4.load_json(SB3_RESULT)
    checks = [c for r in sb3["runs"] for c in r.get("checks", [])]
    for kind in ("coarse", "fine", "other"):
        v = [c["check_seconds"] for c in checks if c["check_kind"] == kind]
        m["check_%s" % kind] = {"mean": statistics.fmean(v), "max": max(v), "n": len(v)}
        src["check_%s" % kind] = "%s checks of kind %s (%d)" % (rel(SB3_RESULT), kind, len(v))
    for kind in ("snapshot", "restore"):
        v = [r["seconds"][kind] for r in sb3["runs"] if r.get("seconds", {}).get(kind)]
        m[kind] = {"mean": statistics.fmean(v), "max": max(v), "n": len(v)}
        src[kind] = "%s seconds.%s (%d runs)" % (rel(SB3_RESULT), kind, len(v))
    m["check_end"] = dict(m["check_coarse"])
    src["check_end"] = src["check_coarse"] + " (run 1's both-batch scoring is a coarse check's work)"
    return m, src


def checks_after(q, sw, ss):
    """The check kinds after step q of a run with switch sw and stop s* (E2B protocol 6.1 / 6.2)."""
    out = []
    if q <= sw and q % COARSE == 0:
        out.append("check_coarse")
    if q > sw:
        out.append("check_fine")
    if q == ss:
        out.append("check_other")
    return out


def run_ops(case, m, rows, d2prime=True):
    """{run: [(kind, seconds, basis)]} in run_sb5.py's order of operations."""
    sec = {k: m[k]["max"] if k == "load" else m[k]["mean"] for k in m}
    d2p = EST4.scoring_seconds(D2PRIME_TOKENS, case, m)
    meas, der = "实测", "推算"
    ops = {}
    first = True
    for run, key, number, _ in PLAN:
        o = [("load", sec["load"], meas)]
        if first:
            o.append(("verify_n", sec["verify_n"], meas))
            first = False
        if number == 2:
            o.append(("restore", sec["restore"], meas))
        if run == ORDER[0]:
            o += [("step_R-T", sec["step_R-T"], meas)] * RUN1_STEPS
            o += [("check_end", sec["check_end"], meas), ("snapshot", sec["snapshot"], meas)]
            ops[run] = o
            continue
        sw, ss = rows[run]
        for q in range(1, ss + 1):
            o.append(("step_R-T", sec["step_R-T"], meas))
            o += [(k, sec[k], meas) for k in checks_after(q, sw, ss)]
        o.append(("evaluation", sec["evaluation"], meas))
        if d2prime:
            o.append(("d2prime", d2p, der + (" (FP32 FLOPs)" if case != "LATEST" else
                                              " (the measured evaluation, by tokens: an upper side)")))
        if number == 1:
            o.append(("snapshot", sec["snapshot"], meas))
        ops[run] = o
    return ops


def sim_rows(name):
    return scenario_rows("LATEST") if SIM_ROWS[name] is None else dict(SIM_ROWS[name])


def sim_ops(name, d2prime=True):
    """The operations of a simulated-clock smoke (constant costs per kind)."""
    costs = SIM_COSTS[name]
    m = {k: {"mean": v, "max": v} for k, v in costs.items()}
    ops = run_ops("EXPECTED", m, sim_rows(name), d2prime=False)
    if d2prime:
        for run, o in ops.items():
            if run != ORDER[0]:
                i = next(j for j, x in enumerate(o) if x[0] == "evaluation")
                o.insert(i + 1, ("d2prime", costs["d2prime"], "sim"))
    return ops


def simulate(ops):
    return EST4.simulate(ops, first=LM.SB5_FIRST_ESTIMATE, order=ORDER)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="sb5_estimate.py")
    ap.parse_args(argv)
    SD.install_test_guard()
    print(SD.SANDBOX_LABEL)
    m, src = measured()
    print("实测 (measured):")
    for k in sorted(m):
        print("  %-13s %s  <- %s" % (k, ", ".join("%s %.3f" % (x, v) for x, v in m[k].items() if x != "n"), src[k]))
    print("D2' (if SB4 selects one): the largest candidate, chat-only, %d padded tokens over 700 items (sb4_estimate."
          "D2_TOKENS)" % D2PRIME_TOKENS)
    for case in CASES:
        rows = scenario_rows(case)
        ops = run_ops(case, m, rows)
        res, end = simulate(ops)
        print("\n== %s ==" % case)
        srcs = {p[0]: p[3] for p in PLAN}
        print("  schedules (switch, s*) [推算]: %s" % "; ".join(
            "%s (%d, %d)%s" % (r, sw, ss, " <- %s %s" % srcs[r] if case == "EXPECTED" else "")
            for r, (sw, ss) in rows.items()))
        total = 0.0
        for run in ORDER:
            by = {}
            for kind, sec, basis in ops[run]:
                b = by.setdefault(kind, [0, 0.0, basis])
                b[0] += 1
                b[1] += sec
            s = sum(v[1] for v in by.values())
            total += s
            print("  %-16s %5.1f min: %s" % (run, s / 60, "; ".join(
                "%s x%d %.1f s [%s]" % (k, v[0], v[1], v[2]) for k, v in by.items())))
        print("  sum of every operation: %.1f min (without D2': %.1f min)" % (
            total / 60, (total - sum(sec for o in ops.values() for k, sec, _ in o if k == "d2prime")) / 60))
        print("  replay of the time rules: %s; clock at the end %.1f min" % (
            "; ".join("%s %s%s" % (r["model"], r["status"], "" if r["stop"] is None else " (%s)" % r["stop"])
                      for r in res), end / 60))
        nd = [r["model"] for r in res if r["status"] != "DONE"]
        if nd:
            print("  would not finish: %s (SB5 has no item count to lower; the runs above finish in this case)" %
                  ", ".join(nd))
        res2, end2 = simulate(run_ops(case, m, rows, d2prime=False))
        print("  without D2' (SB4 selects none): %s; clock at the end %.1f min" % (
            "; ".join("%s %s" % (r["model"], r["status"]) for r in res2), end2 / 60))
    print("\n== memory ==")
    print("  GPU: no new path: the training step, the checks and the evaluation are SB3's measured R-T operations "
          "(step 38.3 GB, evaluation 48.5 GB allocated, %s memory_peaks); D2' is SB4's scoring (sb4_estimate: at "
          "most about 33.6 GB [推算])." % rel(SB3_RESULT))
    print("  CPU: the snapshots of run 1 (kept until run 5) and run 3 (until run 4): 2 x about 6.9 GB float32 state "
          "dicts [推算: %d parameters x 4 bytes]." % EST4.PARAMS)
    for name in SIM_COSTS:
        res, end = simulate(sim_ops(name))
        got = {r["model"]: r["status"] for r in res}
        print("\nsimulated-clock smoke '%s': %s; clock %.1f min; designed outcome %s: %s" % (
            name, "; ".join("%s %s" % kv for kv in got.items()), end / 60, SIM_EXPECT[name],
            "met" if got == SIM_EXPECT[name] else "NOT MET"))
    print("RESULT: DONE")
    return 0


if __name__ == "__main__":
    sys.exit(main())
