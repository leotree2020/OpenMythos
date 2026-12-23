"""SANDBOX：不是证据

GPU-time and memory estimate of SB16 and SB17 (metrix/sandbox/sb16/OWNER_MESSAGE.md part E1; metrix/CLAUDE.md section
12 items 1, 3, 6): the GPU seconds of every operation of run_sb16.py / run_sb17.py, each value marked 实测 (measured:
the record it comes from) or 推算 (derived: the basis) or 假设 (an assumption), the sum per unit, and a replay of the
time rules (sb4_estimate.simulate: no unit starts at 55 minutes or later; no operation starts that would end after 60
minutes by 1.5 x the largest time of its kind so far, FIRST_ESTIMATE before that) that shows what would not finish
and, where something would not finish, which single item reduced to what would let everything finish (a suggestion
only; the runs change nothing).

Measured (A100 80GB PCIe; read only):
- E2B's DEV run records metrix/e2b/results/runs/<F-stage1|F-rep4>-<101|202>.json: the stop steps of DIRECT (stage 1,
  stage 2), the F step of 8 sentences (log[].step_seconds: F-stage1 and F-rep4 stage 2), the coarse check (both
  batches scored: checks[].event_seconds of kind coarse);
- SB6 / SB7 (metrix/sandbox/sb6/results/sb6_result.json, sb7/results/sb7_result.json; the four measured DIET models):
  the model load, state_sha256 of the loaded N (verify_n), E2B's full DEV evaluation, D2' (method 4 plain), the
  GSM8K 200 / IFEval 150 generation per batch of 32, the both-batch scoring outside a stage (check_end), the memory
  peaks of every kind;
- SB4 (metrix/sandbox/sb4/results/sb4_result.json): state_sha256 of a trained model (seconds.state_sha of F, A, R-T).
Derived (推算) and assumed (假设):
- SB16 has no assumption about steps: DIRECT's replay runs exactly E2B's stop steps (65 + 66 and 67 + 63).
- CONS's step of 12 sentences: the message says to use F-rep4 stage 2's measured step (8 sentences: EXPECTED = its
  mean). SLOW / LATEST: its largest step x 12 / 8 (推算: 12 sentences instead of 8).
- CONS's checks: every check scores both batches = E2B's coarse check (实测).
- CONS's schedule (switch step, stop step) is an ASSUMPTION (假设; no CONS run exists). EXPECTED: the 3-step checks
  start at step 36 (F-rep4 stage 2's switch in E2B, both seeds) and the stop comes at the first check step at or
  after the step where CONS has trained as many sentences as DIRECT did in both stages ((stop1 + stop2) x 8 / 12).
  SLOW: both x 1.5 (the switch rounded up to a coarse step). LATEST: no stop (NEVER at step 300) with EXPECTED's
  switch. WORST (reported, not a planning case): the 3-step checks from step 6 and no stop (the most checks
  possible).
Memory (实测 peaks, against the rule line 0.80 x 85.1 GB = 68.1 GB): the F step of 8 sentences is below DIET's
measured step (12 fact sentences + 2 documents + 4 self-answer items: 40.2 GB reserved); CONS's step is 12 fact
sentences of about 20 tokens (推算: at most DIET's step peak, which held the same 12 sentences plus the review
items); the checks, the evaluation, D2' and the generation are the measured paths of SB6 / SB7.

  python metrix/sandbox/sb16/sb16_estimate.py [--run sb16|sb17|both]
"""
import argparse
import math
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
for _p in (HERE, HERE.parent / "sb6"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import sb6_data as SDD                      # noqa: E402  (puts sb4, sb3 and metrix/e2b/src on sys.path)
import sb4_estimate as EST4                 # noqa: E402
import sb4_eval as EV                       # noqa: E402

SD = SDD.SD
SANDBOX = SD.REPO_ROOT / "metrix" / "sandbox"
SB4_RESULT = SANDBOX / "sb4" / "results" / "sb4_result.json"
SB6_RESULT = SANDBOX / "sb6" / "results" / "sb6_result.json"
SB7_RESULT = SANDBOX / "sb7" / "results" / "sb7_result.json"
E2B_RUNS = SD.E2B_RESULTS / "runs"
SEEDS = (101, 202)
CASES = ("EXPECTED", "SLOW", "LATEST")
ORDER = {"sb16": ("DIRECT-101", "DIRECT-202"), "sb17": ("CONS-101", "CONS-202")}
COARSE, FINE, S_MAX, PER_STEP = 6, 3, 300, 12        # CONS (sb16_train: CONS_COARSE, CONS_FINE, CONS_S_MAX)
EVAL_BATCHES = {"gsm8k": math.ceil(SD.GSM8K_N / EV.GEN_BATCH), "ifeval": math.ceil(SD.IFEVAL_N / EV.GEN_BATCH)}

# First estimates (seconds) before an operation kind has been measured once in the run (conservative; SB4 / SB6's).
FIRST_ESTIMATE = {"load": 120.0, "verify_n": 120.0, "step_F8": 10.0, "step_F12": 10.0, "check_coarse": 120.0,
                  "check_end": 120.0, "state_sha": 120.0, "evaluation": 400.0, "d2prime": 150.0, "gen_gsm8k": 300.0,
                  "gen_ifeval": 300.0}

# Simulated-clock smokes (--smoke --sim-clock): every operation of the smoke advances the clock by these seconds; the
# smoke's operation counts (SMOKE_COUNTS) and designed schedules (SIM_ROWS); the designed outcomes SIM_EXPECT.
_SIM = {"load": 5.0, "verify_n": 37.0, "step_F8": 1.0, "step_F12": 1.0, "check_coarse": 16.0, "check_end": 16.0,
        "state_sha": 37.0, "evaluation": 114.0, "d2prime": 68.0, "gen_gsm8k": 240.0, "gen_ifeval": 240.0}
SIM_COSTS = {r: {"hard": dict(_SIM), "soft": dict(_SIM, gen_gsm8k=255.0, gen_ifeval=255.0)} for r in ORDER}
SIM_ROWS = {"sb16": {"DIRECT-101": (9, 7), "DIRECT-202": (8, 6)},            # (stage-1 steps, stage-2 steps)
            "sb17": {"CONS-101": (12, 18), "CONS-202": (None, 12)}}          # (switch or None, stop step)
SIM_EXPECT = {"sb16": {"hard": {"DIRECT-101": "DONE", "DIRECT-202": "CUT"},
                       "soft": {"DIRECT-101": "DONE", "DIRECT-202": "NOT_RUN"}},
              "sb17": {"hard": {"CONS-101": "DONE", "CONS-202": "CUT"},
                       "soft": {"CONS-101": "DONE", "CONS-202": "NOT_RUN"}}}
SMOKE_COUNTS = {"gsm8k": 7, "ifeval": 5}


def rel(p):
    return EST4.rel(p)


def _stats(v):
    v = list(v)
    return {"mean": statistics.fmean(v), "max": max(v), "n": len(v)}


def e2b_run(kind, seed):
    return EST4.load_json(E2B_RUNS / ("%s-%d.json" % (kind, seed)))


def direct_stops():
    """{seed: (stage-1 stop step, stage-2 stop step)} of E2B's DEV run records (实测)."""
    return {s: (e2b_run("F-stage1", s)["stop"]["stop_step"], e2b_run("F-rep4", s)["stop"]["stop_step"])
            for s in SEEDS}


def measured():
    """The measured values (seconds; mean, max, n), the memory peaks and their sources (module docstring)."""
    m, src = {}, {}
    s1 = [e2b_run("F-stage1", s) for s in SEEDS]
    s2 = [e2b_run("F-rep4", s) for s in SEEDS]
    m["step_stage1"] = _stats(e["step_seconds"] for r in s1 for e in r["log"])
    m["step_rep4"] = _stats(e["step_seconds"] for r in s2 for e in r["log"])
    src["step_stage1"] = "%s/F-stage1-<101|202>.json log[].step_seconds (8 sentences)" % rel(E2B_RUNS)
    src["step_rep4"] = "%s/F-rep4-<101|202>.json log[].step_seconds (stage 2, 8 sentences)" % rel(E2B_RUNS)
    m["check_coarse"] = _stats(c["event_seconds"] for r in s1 + s2 for c in r["checks"]
                               if c["check_kind"] == "coarse")
    src["check_coarse"] = "%s/<F-stage1|F-rep4>-<101|202>.json checks[] of kind coarse (both batches scored)" % \
        rel(E2B_RUNS)
    r6, r7 = EST4.load_json(SB6_RESULT), EST4.load_json(SB7_RESULT)
    seeds = [u for r in (r6, r7) for u in r["units"] if u.get("evaluation")]
    for kind in ("evaluation", "d2prime"):
        m[kind] = _stats(u["seconds"][kind] for u in seeds)
        src[kind] = "%s, %s units[].seconds.%s (%d models)" % (rel(SB6_RESULT), rel(SB7_RESULT), kind, len(seeds))
    for part in ("gsm8k", "ifeval"):
        m["gen_%s" % part] = _stats(u[part]["seconds"] / u[part]["batches"] for u in seeds)
        src["gen_%s" % part] = "%s, %s units[].%s seconds / batches (%d batches of 32 per model)" % (
            rel(SB6_RESULT), rel(SB7_RESULT), part, EVAL_BATCHES[part])
    m["load"] = _stats(u["seconds"]["load"] for u in r6["units"] if "load" in u["seconds"])
    src["load"] = "%s units[].seconds.load" % rel(SB6_RESULT)
    m["verify_n"] = _stats(u["seconds"]["verify_n"] for u in r6["units"] if "verify_n" in u["seconds"])
    src["verify_n"] = "%s units[].seconds.verify_n (state_sha256 of the loaded N)" % rel(SB6_RESULT)
    m["check_end"] = _stats(u["seconds"]["check_end"] for u in r7["units"] if "check_end" in u["seconds"])
    src["check_end"] = "%s units[].seconds.check_end (one scoring of both batches outside a stage)" % rel(SB7_RESULT)
    r4 = EST4.load_json(SB4_RESULT)
    m["state_sha"] = _stats(mo["seconds"]["state_sha"] for mo in r4["models"] if "state_sha" in mo["seconds"])
    src["state_sha"] = "%s models[].seconds.state_sha (state_sha256 of a trained model)" % rel(SB4_RESULT)
    pk = {}
    for r in (r6, r7):
        for k, v in r["memory_peaks"].items():
            pk[k] = max(pk.get(k, 0), v["max_memory_reserved"])
    m["memory"] = {"total": r6["device"]["total_memory"], "peaks": pk}
    src["memory"] = "%s, %s memory_peaks (max_memory_reserved)" % (rel(SB6_RESULT), rel(SB7_RESULT))
    return m, src


# ------------------------------------------------------------------------------------------------ the operations

def seconds_of(case, m):
    """{kind: (seconds, basis)} of every operation kind in `case`."""
    pick = "mean" if case == "EXPECTED" else "max"
    sec = {k: (m[k][pick], "实测") for k in ("load", "check_coarse", "check_end", "evaluation", "d2prime",
                                             "gen_gsm8k", "gen_ifeval", "state_sha")}
    sec["verify_n"] = (m["verify_n"]["mean"], "实测") if case == "EXPECTED" else (
        m["state_sha"]["max"], "实测 (SB4 state_sha: the same operation, the largest)")
    sec["step_F8"] = (max(m["step_stage1"][pick], m["step_rep4"][pick]), "实测")
    sec["step_F12"] = (m["step_rep4"]["mean"], "实测 (F-rep4 stage 2, 8 sentences; the message's basis)") \
        if case == "EXPECTED" else (m["step_rep4"]["max"] * PER_STEP / 8, "推算 (F-rep4 stage 2 max x 12 / 8)")
    return sec


def measure_ops(sec, gsm8k_n=SD.GSM8K_N, ifeval_n=SD.IFEVAL_N):
    gb, ib = math.ceil(gsm8k_n / EV.GEN_BATCH), math.ceil(ifeval_n / EV.GEN_BATCH)
    return ([("evaluation",) + sec["evaluation"], ("d2prime",) + sec["d2prime"]] +
            [("gen_gsm8k",) + sec["gen_gsm8k"]] * gb + [("gen_ifeval",) + sec["gen_ifeval"]] * ib)


def on_grid(sw, s):
    """The first 3-step check step at or after s (checks at sw + 3, sw + 6, ...)."""
    return sw + FINE * max(1, math.ceil((s - sw) / FINE))


def cons_schedules(case):
    """{seed: (switch step or None, stop step or None)} (假设; module docstring). None stop: NEVER at S_max."""
    out = {}
    for seed, (st1, st2) in direct_stops().items():
        sw = e2b_run("F-rep4", seed)["stop"]["switch_step"]
        same = math.ceil((st1 + st2) * 8 / PER_STEP)
        if case == "EXPECTED":
            out[seed] = (sw, on_grid(sw, same))
        elif case == "SLOW":
            sw = math.ceil(1.5 * sw / COARSE) * COARSE
            out[seed] = (sw, min(on_grid(sw, math.ceil(1.5 * same)), S_MAX))
        elif case == "LATEST":
            out[seed] = (sw, None)
        else:                                   # WORST
            out[seed] = (COARSE, None)
    return out


def cons_checks(sw, stop, s_max=S_MAX):
    """The check steps of a CONS run: coarse at 6, 12, ... up to the switch `sw` (None: never switched), then every
    3 steps; to `stop` (None: s_max)."""
    end = stop or s_max
    return [q for q in range(1, end + 1) if (q % COARSE == 0 and (sw is None or q <= sw)) or
            (sw is not None and q > sw and (q - sw) % FINE == 0)]


def cons_ops(sec, sw, stop, s_max=S_MAX):
    checks = set(cons_checks(sw, stop, s_max))
    o = []
    for q in range(1, (stop or s_max) + 1):
        o.append(("step_F12",) + sec["step_F12"])
        if q in checks:
            o.append(("check_coarse",) + sec["check_coarse"])
    return o


def run_ops(run, case, m, sched=None, s_max=S_MAX, **meas):
    """{unit: [(kind, seconds, basis)]} in the run's order of operations."""
    sec = seconds_of("SLOW" if case == "WORST" else case, m)
    ops = {}
    stops = direct_stops()
    sched = sched or cons_schedules(case)
    for i, (seed, unit) in enumerate(zip(SEEDS, ORDER[run])):
        o = [("load",) + sec["load"]] + ([("verify_n",) + sec["verify_n"]] if i == 0 else [])
        if run == "sb16":
            o += [("step_F8",) + sec["step_F8"]] * sum(stops[seed])
            o += [("check_end",) + sec["check_end"], ("state_sha",) + sec["state_sha"]]
        else:
            sw, stop = sched[seed]
            o += cons_ops(sec, sw, None if stop is not None and stop > s_max else stop, s_max)
        ops[unit] = o + measure_ops(sec, **meas)
    return ops


def simulate(ops, run):
    return EST4.simulate(ops, first=FIRST_ESTIMATE, order=ORDER[run])


def _fits(run, case, m, **kw):
    res, _ = simulate(run_ops(run, case, m, **kw), run)
    return all(r["status"] == "DONE" for r in res)


def _counts(n):
    return [n] + list(range((n - 1) // EV.GEN_BATCH * EV.GEN_BATCH, -1, -EV.GEN_BATCH))


def suggest(run, case, m):
    """Where a unit would not finish: which single item, reduced to what, lets both units finish under the time rules
    (a suggestion only; nothing is changed). Text."""
    out = []
    if run == "sb17":
        cap = next((x for x in range(S_MAX, 0, -COARSE) if _fits(run, case, m, s_max=x)), None)
        if cap is not None:
            out.append("CONS step cap %d -> %d (a seed that has not reached 0.80 / 0.80 by then ends there)" % (
                S_MAX, cap))
    g = next((x for x in _counts(SD.GSM8K_N) if _fits(run, case, m, gsm8k_n=x)), None)
    if g is not None:
        out.append("GSM8K %d -> %d items" % (SD.GSM8K_N, g))
    f = next((x for x in _counts(SD.IFEVAL_N) if _fits(run, case, m, ifeval_n=x)), None)
    if f is not None:
        out.append("IFEval %d -> %d items" % (SD.IFEVAL_N, f))
    if not out:
        out.append("no single item suffices")
    out.append("run seed 202 as a run of its own (its own 60 minutes)")
    return "; or ".join(out)


def sim_ops(run, name):
    """The operations of a simulated-clock smoke (the smoke's counts; constant costs per kind)."""
    c = SIM_COSTS[run][name]
    meas = [("evaluation", c["evaluation"]), ("d2prime", c["d2prime"])] + \
        [("gen_gsm8k", c["gen_gsm8k"])] * SMOKE_COUNTS["gsm8k"] + [("gen_ifeval", c["gen_ifeval"])] * \
        SMOKE_COUNTS["ifeval"]
    ops = {}
    for i, (unit, row) in enumerate(SIM_ROWS[run].items()):
        o = [("load", c["load"])] + ([("verify_n", c["verify_n"])] if i == 0 else [])
        if run == "sb16":
            o += [("step_F8", c["step_F8"])] * sum(row) + [("check_end", c["check_end"]),
                                                          ("state_sha", c["state_sha"])]
        else:
            sw, stop = row
            checks = set(cons_checks(sw, stop))
            for q in range(1, stop + 1):
                o.append(("step_F12", c["step_F12"]))
                if q in checks:
                    o.append(("check_coarse", c["check_coarse"]))
        ops[unit] = o + meas
    return ops


# ------------------------------------------------------------------------------------------------------ report

def report(run, m):
    print("\n######## %s ########" % run.upper())
    stops = direct_stops()
    for case in (CASES if run == "sb17" else CASES[:2]) + (("WORST",) if run == "sb17" else ()):
        sched = cons_schedules(case)
        ops = run_ops(run, case, m, sched)
        res, end = simulate(ops, run)
        print("\n== %s %s ==" % (run.upper(), case))
        if run == "sb16":
            print("  steps [实测: E2B's stop steps]: %s" % "; ".join(
                "seed %d stage 1 %d + stage 2 %d = %d steps, %d sentences" % (s, a, b, a + b, (a + b) * 8)
                for s, (a, b) in stops.items()))
        else:
            print("  schedule [假设] (switch step, stop step; None = NEVER at %d): %s" % (S_MAX, "; ".join(
                "seed %d %s: %d steps, %d sentences, %d checks" % (
                    s, v, v[1] or S_MAX, (v[1] or S_MAX) * PER_STEP, len(cons_checks(*v)))
                for s, v in sched.items())))
        total = 0.0
        for unit in ORDER[run]:
            by = {}
            for kind, sec, basis in ops[unit]:
                b = by.setdefault(kind, [0, 0.0, basis])
                b[0] += 1
                b[1] += sec
            s = sum(v[1] for v in by.values())
            total += s
            print("  %-11s %5.1f min: %s" % (unit, s / 60, "; ".join(
                "%s x%d %.1f s [%s]" % (k, v[0], v[1], v[2]) for k, v in by.items())))
        print("  sum of every operation: %.1f min" % (total / 60))
        print("  replay of the time rules: %s; clock at the end %.1f min" % (
            "; ".join("%s %s%s" % (r["model"], r["status"], "" if r["stop"] is None else " (%s)" % r["stop"])
                      for r in res), end / 60))
        if any(r["status"] != "DONE" for r in res):
            print("  would not finish: %s. Suggestion (not applied; any ONE of): %s" % (
                ", ".join(r["model"] for r in res if r["status"] != "DONE"), suggest(run, case, m)))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="sb16_estimate.py")
    ap.add_argument("--run", choices=("sb16", "sb17", "both"), default="both")
    a = ap.parse_args(argv)
    SD.install_test_guard()
    print(SD.SANDBOX_LABEL)
    m, src = measured()
    print("实测 (measured):")
    for k in sorted(m):
        if k != "memory":
            print("  %-13s %s  <- %s" % (k, ", ".join("%s %.4g" % (x, v) for x, v in m[k].items()), src[k]))
    for run in (("sb16", "sb17") if a.run == "both" else (a.run,)):
        report(run, m)
    mem, gb = m["memory"], 1e9
    pk = mem["peaks"]
    print("\n== memory [实测 peaks of SB6 / SB7, max_memory_reserved; rule line 0.80 x %.1f GB = %.1f GB] ==" % (
        mem["total"] / gb, 0.8 * mem["total"] / gb))
    print("  %s" % "; ".join("%s %.1f GB" % (k, pk[k] / gb) for k in sorted(pk) if pk[k]))
    print("  the F step of 8 sentences (SB16) and CONS's step of 12 sentences (SB17) [推算]: at most DIET's measured "
          "step peak %.1f GB (the same 12 fact sentences plus 2 documents and 4 self-answer items)" % (
              pk["step_DIET"] / gb))
    for run in ORDER:
        for name in SIM_COSTS[run]:
            res, end = simulate(sim_ops(run, name), run)
            got = {r["model"]: r["status"] for r in res}
            print("simulated-clock smoke %s '%s': %s; clock %.1f min; designed outcome %s" % (
                run, name, "; ".join("%s %s%s" % (r["model"], r["status"], "" if not r["stop"] else " (%s)" %
                                                   r["stop"]) for r in res), end / 60,
                "met" if got == SIM_EXPECT[run][name] else "NOT MET %s" % SIM_EXPECT[run][name]))
    print("RESULT: DONE")
    return 0


if __name__ == "__main__":
    sys.exit(main())
