#!/usr/bin/env python3
"""data-auditor, stage D patch (staged tree fcd54380), round 1, request item 4 (b): the drill clone's
results/preflight_record.json (the smoke's step 2 on the CPU) against ruling item 4 / V1-I34 read for the CPU: for F, L
and A preflight.runs.<m>.in_training_evaluation = {steps: null, evaluation: null, after_step: 20 (protocol 10 step 2),
seconds: a positive number}; preflight.memory_check = {total_memory: null, fraction: "4/5", measured: false, bound_bytes:
null, methods: {}, over: []}; no "stopped"; the run's 20 steps; the evaluation time is not inside the per-step timing
(protocol 12: t_F, t_L, t_A are the mean of steps 2-20); the smoke log's line "preflight memory of the in-training
evaluation ...: not measured on cpu". Nothing of the Executor's code is used.
Usage: id_4b_preflight_record.py <clone root> <repo root>
"""
import json
import os
import re
import sys


def main(clone, repo):
    bad, n = [], 0

    def check(cond, what):
        nonlocal n
        n += 1
        print(("  OK   " if cond else "  FAIL ") + what)
        if not cond:
            bad.append(what)

    rec = json.load(open(os.path.join(clone, "metrix/e1-v1/results/preflight_record.json"), encoding="utf-8"))
    p = rec["preflight"]
    print("preflight record: kind %r, mode %r, label %r" % (rec.get("kind"), p.get("mode"), p.get("label")))
    for m in ("F", "L", "A"):
        r = p["runs"][m]
        ite = r.get("in_training_evaluation")
        print("  %s: steps %s, per_step_seconds %d values, mean of steps 2-20 %.6f, in_training_evaluation %s" % (
            m, r["steps"], len(r["per_step_seconds"]), r["mean_seconds_steps_2_on"], ite))
        check(isinstance(ite, dict) and sorted(ite) == ["after_step", "evaluation", "seconds", "steps"],
              "%s: in_training_evaluation has exactly steps, evaluation, after_step, seconds" % m)
        check(ite.get("after_step") == 20 == r["steps"], "%s: after_step = 20 = the run's steps" % m)
        check(isinstance(ite.get("seconds"), float) and ite["seconds"] > 0, "%s: seconds %r is positive" % (
            m, ite.get("seconds")))
        check(ite.get("steps") is None and ite.get("evaluation") is None, "%s: steps and evaluation are null (CPU: not "
                                                                         "measured)" % m)
        ps = r["per_step_seconds"]
        check(len(ps) == 20 and max(ps[1:]) < ite["seconds"]
              and abs(r["mean_seconds_steps_2_on"] - sum(ps[1:]) / len(ps[1:])) < 1e-12,
              "%s: per-step seconds of steps 2-20 (max %.4f s, step 20 %.4f s) are all below the evaluation's %.4f s "
              "(the evaluation is not timed as a step); their mean = the recorded mean" % (m, max(ps[1:]), ps[-1],
                                                                                         ite["seconds"]))
    mc = p.get("memory_check")
    print("  memory_check:", mc)
    check(mc == {"total_memory": None, "fraction": "4/5", "measured": False, "bound_bytes": None, "methods": {},
                 "over": []}, "memory_check = {total_memory null, fraction 4/5, measured false, bound_bytes null, "
                              "methods {}, over []}")
    check("stopped" not in p, "no 'stopped' in the preflight record")
    print("  measured_seconds:", p.get("measured_seconds"))
    t2 = open(os.path.join(repo, "metrix/e1-v1/reports/impl/d/t2_smoke.txt"), encoding="utf-8").read()
    ln = [x for x in t2.splitlines() if "preflight memory of the in-training evaluation" in x]
    print("  smoke log:", ln)
    check(len(ln) == 1 and ln[0].endswith("(Review Gate ruling 2026-12-02 item 4): not measured on cpu"),
          "the smoke log has one line 'preflight memory of the in-training evaluation (...): not measured on cpu'")
    m = re.search(r"preflight \(smoke\): .* t_ev ([\d.]+) s", t2)
    print("  smoke log t_ev (N's evaluation, outside the training loop): %s s" % (m.group(1) if m else None))
    print("\nRESULT item 4 (b): %d checks, %d failures %s" % (n, len(bad), bad or ""))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
