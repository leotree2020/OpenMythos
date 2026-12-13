"""SANDBOX：不是证据

GPU-time and memory estimate of SB18 (metrix/sandbox/sb18/OWNER_MESSAGE.md parts B4, E1; metrix/CLAUDE.md section 12
items 1, 3, 6): the GPU seconds of every operation of run_sb18.py, each value marked 实测 (measured: the record it
comes from), 推算 (derived: the basis) or 假设 (an assumption), the sum per unit, and a replay of the time rules
(sb4_estimate.simulate: no unit starts at 55 minutes or later; no operation starts that would end after 60 minutes by
1.5 x the largest time of its kind so far, FIRST_ESTIMATE before that). It also answers B4: does the generation plus
the two seeds fit into one run of 60 minutes, or does the generation have to be a run of its own (SB18G).

The units (ORDER): generation, PARA-101, PARA-202.
Measured (A100 80GB PCIe; read only):
- generation: SB6's generation unit (metrix/sandbox/sb6/results/sb6_result.json units[0]): 20 batches of 32 prompts,
  chat template, thinking off, greedy, at most 512 new tokens -- the same code path and settings as SB18's 8 batches
  (240 prompts). A batch runs until its last sequence stops or reaches 512 tokens, so a batch's time is bounded by
  the 512-token case SB6 measured (154 of its 300 instruction answers reached 512).
- everything else: sb16_estimate.measured (E2B's DEV run records, SB4, SB6, SB7), as SB17.
Derived / assumed:
- PARA's step: SB17's basis (the message E1): EXPECTED = F-rep4 stage 2's measured mean (8 sentences); SLOW / LATEST
  = its largest step x 12 / 8. A kept paraphrase has at most 40 words, a training sentence about 10: from the second
  round on (step 21) a step holds longer sentences than CONS's (推算: not measured; the steps are under 2% of the
  run and the run's Guard measures them).
- PARA's checks, schedule and stop: the same assumptions as SB17's CONS (sb16_estimate.cons_schedules; 假设: there
  is no PARA run and no CONS run yet): EXPECTED switch at step 36, stop at step 90 / 87; SLOW both x 1.5; LATEST no
  stop (NEVER at 300); WORST (reported) the 3-step checks from step 6 and no stop.
Memory (实测 peaks, rule line 0.80 x 85.1 GB): the generation is SB6's measured path (16.6 GB); PARA's step is 12
sentences of at most 40 words (推算: below DIET's measured step, which held 12 fact sentences, 2 documents of 128
tokens and 4 self-answer items of up to several hundred tokens: 40.2 GB).

  python metrix/sandbox/sb18/sb18_estimate.py
"""
import math
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
for _p in (HERE, HERE.parent / "sb16", HERE.parent / "sb6"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import sb16_estimate as EST16               # noqa: E402  (puts sb6, sb4, sb3 and metrix/e2b/src on sys.path)
import sb4_estimate as EST4                 # noqa: E402
import sb4_eval as EV                       # noqa: E402

SD = EST16.SD
SEEDS = EST16.SEEDS
CASES = EST16.CASES
ORDER = ("generation",) + tuple("PARA-%d" % s for s in SEEDS)
FACTS = 240                                 # both batches (contract.streams.rows x 2; run_sb18.check_plan)
GEN_BATCHES = math.ceil(FACTS / EV.GEN_BATCH)
S_MAX, COARSE, FINE, PER_STEP = EST16.S_MAX, EST16.COARSE, EST16.FINE, EST16.PER_STEP
FIRST_ESTIMATE = dict(EST16.FIRST_ESTIMATE, gen_para=300.0)

# Simulated-clock smokes: SB17's costs and designed schedules; the smoke generates SMOKE_GEN_BATCHES batches.
SMOKE_FACTS, SMOKE_GEN_BATCH, SMOKE_GEN_MAX_NEW = 40, 4, 12
SMOKE_GEN_BATCHES = math.ceil(SMOKE_FACTS / SMOKE_GEN_BATCH)
SIM_COSTS = {k: dict(v, gen_para=6.0) for k, v in EST16.SIM_COSTS["sb17"].items()}
SIM_ROWS = {"PARA-%d" % s: EST16.SIM_ROWS["sb17"]["CONS-%d" % s] for s in SEEDS}      # (switch or None, stop step)
SIM_EXPECT = {"hard": {"generation": "DONE", "PARA-101": "DONE", "PARA-202": "CUT"},
              "soft": {"generation": "DONE", "PARA-101": "DONE", "PARA-202": "NOT_RUN"}}


def measured():
    """sb16_estimate.measured plus SB6's generation batches (seconds per batch of 32 at <= 512 new tokens)."""
    m, src = EST16.measured()
    u = EST4.load_json(EST16.SB6_RESULT)["units"][0]
    if u.get("name") != "generation" or u.get("status") != "DONE":
        raise SystemExit("REFUSED: %s units[0] is not SB6's finished generation unit" % EST16.rel(EST16.SB6_RESULT))
    secs = [s for p in ("math", "instruction") for s in u[p]["batch_seconds"]]
    m["gen_para"] = {"mean": statistics.fmean(secs), "max": max(secs), "n": len(secs)}
    src["gen_para"] = "%s units[0].{math,instruction}.batch_seconds (batches of 32, <= 512 new tokens)" % \
        EST16.rel(EST16.SB6_RESULT)
    return m, src


def seconds_of(case, m):
    sec = EST16.seconds_of(case, m)
    sec["gen_para"] = (m["gen_para"]["mean" if case == "EXPECTED" else "max"], "实测 (SB6)")
    return sec


def generation_ops(sec, batches=GEN_BATCHES):
    return [("load",) + sec["load"], ("verify_n",) + sec["verify_n"]] + [("gen_para",) + sec["gen_para"]] * batches


def run_ops(case, m, sched=None, s_max=S_MAX, generation=True):
    """{unit: [(kind, seconds, basis)]} in run_sb18.py's order of operations. generation False: the two seeds alone
    (the generation as a run of its own; N is then verified at PARA-101's load)."""
    sec = seconds_of("SLOW" if case == "WORST" else case, m)
    sched = sched or EST16.cons_schedules(case)
    ops = {"generation": generation_ops(sec) if generation else []}
    for i, seed in enumerate(SEEDS):
        sw, stop = sched[seed]
        o = [("load",) + sec["load"]] + ([("verify_n",) + sec["verify_n"]] if i == 0 and not generation else [])
        o += EST16.cons_ops(sec, sw, None if stop is not None and stop > s_max else stop, s_max)
        ops["PARA-%d" % seed] = o + EST16.measure_ops(sec)
    return ops


def simulate(ops):
    return EST4.simulate(ops, first=FIRST_ESTIMATE, order=ORDER)


def fits(case, m, **kw):
    res, _ = simulate(run_ops(case, m, **kw))
    return all(r["status"] == "DONE" for r in res)


def latest_common_stop(m, generation, switch=36):
    """The largest stop step S (the same for both seeds, the 3-step checks from `switch`, SLOW's costs) with which
    both seeds finish under the time rules; None if none."""
    for stop in range(S_MAX, switch, -FINE):
        if (stop - switch) % FINE:
            continue
        sched = {s: (switch, None if stop == S_MAX else stop) for s in SEEDS}
        if fits("SLOW", m, sched=sched, generation=generation):
            return stop
    return None


def sim_ops(name):
    """The operations of a simulated-clock smoke (the smoke's counts; constant costs per kind)."""
    c = SIM_COSTS[name]
    meas = [("evaluation", c["evaluation"]), ("d2prime", c["d2prime"])] + \
        [("gen_gsm8k", c["gen_gsm8k"])] * EST16.SMOKE_COUNTS["gsm8k"] + \
        [("gen_ifeval", c["gen_ifeval"])] * EST16.SMOKE_COUNTS["ifeval"]
    ops = {"generation": [("load", c["load"]), ("verify_n", c["verify_n"])] +
           [("gen_para", c["gen_para"])] * SMOKE_GEN_BATCHES}
    for unit, (sw, stop) in SIM_ROWS.items():
        o = [("load", c["load"])]
        checks = set(EST16.cons_checks(sw, stop))
        for q in range(1, stop + 1):
            o.append(("step_F12", c["step_F12"]))
            if q in checks:
                o.append(("check_coarse", c["check_coarse"]))
        ops[unit] = o + meas
    return ops


def decision(m):
    """B4: {"in_one_run": bool, "why", "latest_stop": {"with_generation", "seeds_alone"}}. The generation stays in
    the run when the planning cases EXPECTED and SLOW finish with it."""
    ok = {case: fits(case, m) for case in CASES}
    alone = {case: fits(case, m, generation=False) for case in CASES}
    return {"in_one_run": ok["EXPECTED"] and ok["SLOW"], "fits_with_generation": ok, "fits_seeds_alone": alone,
            "latest_stop": {"with_generation": latest_common_stop(m, True),
                            "seeds_alone": latest_common_stop(m, False)}}


def report(m):
    for case in CASES + ("WORST",):
        sched = EST16.cons_schedules(case)
        ops = run_ops(case, m, sched)
        res, end = simulate(ops)
        print("\n== SB18 %s ==" % case)
        print("  schedule [假设] (switch step, stop step; None = NEVER at %d): %s" % (S_MAX, "; ".join(
            "seed %d %s: %d steps, %d sentences, %d checks" % (
                s, v, v[1] or S_MAX, (v[1] or S_MAX) * PER_STEP, len(EST16.cons_checks(*v)))
            for s, v in sched.items())))
        total = 0.0
        for unit in ORDER:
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
            res2, end2 = simulate(run_ops(case, m, sched, generation=False))
            print("  would not finish: %s. With the generation as a run of its own (SB18G) the two seeds alone: %s; "
                  "clock %.1f min" % (", ".join(r["model"] for r in res if r["status"] != "DONE"), "; ".join(
                      "%s %s" % (r["model"], r["status"]) for r in res2 if r["model"] != "generation"), end2 / 60))


def main(argv=None):
    SD.install_test_guard()
    print(SD.SANDBOX_LABEL)
    m, src = measured()
    print("实测 (measured):")
    for k in sorted(m):
        if k != "memory":
            print("  %-13s %s  <- %s" % (k, ", ".join("%s %.4g" % (x, v) for x, v in m[k].items()), src[k]))
    print("generation: %d facts, %d batches of %d prompts, at most %d new tokens" % (
        FACTS, GEN_BATCHES, EV.GEN_BATCH, EV.MAX_NEW_TOKENS))
    report(m)
    d = decision(m)
    print("\n== B4: the generation inside the run, or a run of its own (SB18G) ==")
    print("  both seeds finish with the generation in the run: %s" % ", ".join(
        "%s %s" % (c, "yes" if d["fits_with_generation"][c] else "NO") for c in CASES))
    print("  both seeds finish as a run without the generation: %s" % ", ".join(
        "%s %s" % (c, "yes" if d["fits_seeds_alone"][c] else "NO") for c in CASES))
    print("  the latest common stop step with which both seeds still finish (SLOW's costs, the 3-step checks from "
          "step 36) [推算 from 实测 costs]: %s with the generation in the run; %s for the two seeds alone" % (
              d["latest_stop"]["with_generation"], d["latest_stop"]["seeds_alone"]))
    print("  decision: %s" % ("ONE RUN (generation, PARA-101, PARA-202): EXPECTED and SLOW finish; no SB18G"
                              if d["in_one_run"] else "SB18G NEEDED: the generation as a run of its own"))
    mem, gb = m["memory"], 1e9
    pk = mem["peaks"]
    print("\n== memory [实测 peaks of SB6 / SB7, max_memory_reserved; rule line 0.80 x %.1f GB = %.1f GB] ==" % (
        mem["total"] / gb, 0.8 * mem["total"] / gb))
    print("  %s" % "; ".join("%s %.1f GB" % (k, pk[k] / gb) for k in sorted(pk) if pk[k]))
    print("  the generation of the paraphrases [实测 path: SB6's gen_math / gen_instruction] %.1f GB; PARA's step of "
          "12 sentences of at most 40 words [推算]: at most DIET's measured step peak %.1f GB" % (
              max(pk["gen_math"], pk["gen_instruction"]) / gb, pk["step_DIET"] / gb))
    for name in SIM_COSTS:
        res, end = simulate(sim_ops(name))
        got = {r["model"]: r["status"] for r in res}
        print("simulated-clock smoke '%s': %s; clock %.1f min; designed outcome %s" % (
            name, "; ".join("%s %s%s" % (r["model"], r["status"], "" if not r["stop"] else " (%s)" % r["stop"])
                            for r in res), end / 60, "met" if got == SIM_EXPECT[name] else "NOT MET %s" %
            SIM_EXPECT[name]))
    print("RESULT: DONE")
    return 0


if __name__ == "__main__":
    sys.exit(main())
