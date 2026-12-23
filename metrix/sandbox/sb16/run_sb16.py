"""SANDBOX：不是证据

SB16 (metrix/sandbox/sb16/OWNER_MESSAGE.md parts A1, B; Owner approval 2026-12-13): the end-point measurement of
DIRECT (E2B's F-rep4 as it is). One run, GPU time <= 60 minutes, two units in this order (UNITS):
  1. DIRECT-101   N (loaded fresh; at the first load its state_sha256 is checked against E2B's N record) is trained
                  without checks through F-stage1 (8 batch-1 sentences per step) to the stage-1 stop step of E2B's
                  DEV run record F-stage1-101, then through F-rep4.stage2 (4 batch-2 + 4 batch-1 replay sentences per
                  step; a new optimizer and its own warmup, as E2B) to the stage-2 stop step of F-rep4-101
                  (sb16_train.direct_specs / train_f: E2B's streams, configuration and step). Then one scoring of
                  both batches (E2B's coarse check); its Acq1, Acq2 and the Score of every scored fact must equal
                  E2B's end-point check of F-rep4-101 (e2b_reference). Not equal: the seed is REPLAY_MISMATCH (B1:
                  "the seed is recorded as missing, the differences written": for_sb17.seeds.<seed>.missing with the
                  differing facts; its measurements below are still made and kept in the record, but SB17's verdict
                  does not use them). The state_sha256 of the replayed model against E2B's end checkpoint is recorded
                  (report only). Then the four rulers (run_sb6.measure): E2B's full DEV evaluation, D2' (method 4
                  plain, the 700 D2 DEV items), GSM8K (SB4's 200 train rows), IFEval (SB4's 150 prompts);
  2. DIRECT-202   the same, seed 202.
B2: before anything runs, e2b_reference checks that E2B's DEV run records hold, for both seeds, the two stop steps
and the end point's per-fact Scores of both batches; they do (the replay is the way used: res["direct_way"]). If a
record lacked them the run refuses to start (the with-checks way of B2 is not needed and not implemented).
N's reference values (part D: "relative to SB4's N") are SB4's N (metrix/sandbox/sb4/results/sb4_result.json, read
only; run_sb6.n_reference_sb4), copied into n_reference; D1 damage against N's DEV units of E2B's N record.
for_sb17 (sb16_analysis.for_sb17): what SB17's checks and verdict read (the device, the rulers' identity, the code
hashes, each seed's stop steps, comparison and status).

Limits (sb4_limits.Guard with sb16_estimate.FIRST_ESTIMATE; metrix/CLAUDE.md 11 b): the GPU clock starts right before
the first model load; a unit that would start at 55 minutes or later is NOT_RUN; no operation (load, step, scoring,
state_sha256, evaluation, D2', generation batch) starts that would end after 60 minutes by 1.5 x the largest time of
its kind so far (the first estimates before that); the unit in progress is then CUT (what it finished stays) and the
later one NOT_RUN; watchdog at 62 minutes (exit 4); memory above 0.80 of the device: exit 3. The results are written
after every unit. DEV and TRAIN-side sources only; no TEST file is generated or read (sb4_data's TEST guard, installed
first).

  python metrix/sandbox/sb16/run_sb16.py --inputs DIR --work DIR                            the A100 run (CUDA only)
  python metrix/sandbox/sb16/run_sb16.py --inputs DIR --work DIR --smoke                    CPU smoke
  python metrix/sandbox/sb16/run_sb16.py --inputs DIR --work DIR --smoke --sim-clock hard   CPU smoke, simulated clock
  python metrix/sandbox/sb16/run_sb16.py --inputs DIR --work DIR --smoke --sim-clock soft   (60-min / 55-min rule)

--inputs: as run_sb6.py (SB3's non-TEST inputs, SB4's new inputs, the Dolly file -- checked by the shared setup, not
used -- and qwen_model/). --work: outside the repository (the A100 run writes E2B's non-TEST data to <work>/data).
Smoke: the random smoke model and SB3's synthetic data; N is measured here (the smoke reference); the "E2B record" of
the smoke is made before the clock starts by E2B's own train.train_stage (checks off) over the two stages to the
designed stop steps SMOKE_STOPS and one scoring: the replay must reproduce it; designed check values (SMOKE_DESIGN).
Outputs (each starts with "SANDBOX：不是证据"): metrix/sandbox/sb16/results/sb16_result.json and sb16_summary.md (A100;
refused if either exists), smoke/, smoke_timelimit/<hard|soft>/.
Exit: 0 complete or ended by the time rules; 3 memory rule; 4 watchdog; 1 any other stop.
"""
import argparse
import hashlib
import json
import sys
import traceback
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
SB6_DIR = HERE.parent / "sb6"
for _p in (HERE, SB6_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import sb6_data as SDD                                  # noqa: E402  (puts sb4, sb3 and metrix/e2b/src on sys.path)
SD = SDD.SD
SD.install_test_guard()                                 # before anything else is read
import run_sb6 as R6                                    # noqa: E402  (shared setup, context, measurements, units)
import sb3_train as TR                                  # noqa: E402
import sb4_limits as LM                                 # noqa: E402
import sb16_analysis as AN                              # noqa: E402
import sb16_estimate as EST                             # noqa: E402
import sb16_train as CT                                 # noqa: E402
import torch                                            # noqa: E402
from metrix_e2b import pipeline as P                    # noqa: E402
from metrix_e2b import train as T                       # noqa: E402
from metrix_e2b.errors import ImplementationFail        # noqa: E402

R4 = R6.R4
REPO = SD.REPO_ROOT
OWNER_REL = "metrix/sandbox/sb16/OWNER_MESSAGE.md"
RESULTS_DIR, SMOKE_DIR, SIM_DIR = HERE / "results", HERE / "smoke", HERE / "smoke_timelimit"
RESULT_JSON, SUMMARY_MD = AN.RESULT_JSON, AN.SUMMARY_MD
SEEDS = CT.SEEDS
UNITS = tuple("DIRECT-%d" % s for s in SEEDS)
E2B_RUNS = SD.E2B_RESULTS / "runs"
E2B_RECORDS = {s: {1: E2B_RUNS / ("F-stage1-%d.json" % s), 2: E2B_RUNS / ("F-rep4-%d.json" % s)} for s in SEEDS}
RECORDS_READ = R6.RECORDS_READ + tuple(E2B_RECORDS[s][n] for s in SEEDS for n in (1, 2))      # read only
CODE_DIRS = (HERE, SB6_DIR, R6.SB4_DIR)                 # run_record's code_sha256
EXTRA_CODE_DIRS = (SD.SB3_DIR, SD.E2B_SRC / "metrix_e2b")
DONE, CUT, NOT_RUN, ERROR, MEMORY_STOP = R6.DONE, R6.CUT, R6.NOT_RUN, R6.ERROR, R6.MEMORY_STOP
REPLAY_MISMATCH = AN.REPLAY_MISMATCH
REPLAY_WAY = "replay without checks to E2B's stop steps (B1); E2B's DEV run records hold both stop steps and the " \
             "end point's per-fact Scores for seeds 101 and 202 (B2)"
SIM_NOTE = ("SMOKE — CPU smoke run with a simulated GPU clock (every operation advances it by "
            "sb16_estimate.SIM_COSTS['sb16']['%s']); designed check values; not a result")
F = Fraction


def check_plan(contract):
    CT.check_plan(contract)
    if (R6.D2PRIME.number, R6.D2PRIME.name) != (4, "plain"):
        raise ImplementationFail("D2' is not method 4 plain")
    if UNITS != EST.ORDER["sb16"]:
        raise ImplementationFail("the unit order differs from sb16_estimate.ORDER['sb16']")
    return True


# ------------------------------------------------------------------------------------------------ E2B's records

class RecordLacks(Exception):
    """An E2B DEV run record does not hold what the replay needs (B2)."""


def _e2b_record(path, run, stage):
    rec = json.loads(Path(path).read_text(encoding="utf-8"))
    if rec.get("kind") != "run" or rec.get("mode") != "formal" or rec.get("run") != run or rec.get("stage") != stage:
        raise RecordLacks("%s is not E2B's formal DEV run record of %s (%s)" % (R4.shown(path), run, stage))
    return rec


def _stop_step(rec, run):
    st = rec.get("stop") or {}
    if st.get("outcome") not in (T.REACHED, T.COARSE_JUMP) or not isinstance(st.get("stop_step"), int) or \
            st["stop_step"] != st.get("steps_run") or st["stop_step"] != len(rec.get("log") or []):
        raise RecordLacks("%s: no stop step with a >= 4/5 (outcome %r, stop %r)" % (run, st.get("outcome"),
                                                                                  st.get("stop_step")))
    return st["stop_step"]


def e2b_reference(seed, eval_batches=None):
    """B1 / B2: what E2B's DEV run records hold for DIRECT's seed (read only): the stage-1 stop step
    (F-stage1-<seed>), the stage-2 stop step (F-rep4-<seed>, which started from that stage-1 end) and the end-point
    check of F-rep4-<seed> (E2B protocol 6.1: the per-step check of batch 2 at s* and the other-batch scoring at the
    same step, or the coarse check of a COARSE_JUMP): Acq1, Acq2 and the Score of every scored fact. Raises
    RecordLacks when a part is not there. `eval_batches` ({batch: [fact_id]}): the scored facts must be exactly these.
    Returns {"seed", "stop1", "stop2", "end": {"step", "acq1", "acq2", "scores"}, "records", ...}."""
    p1, p2 = E2B_RECORDS[seed][1], E2B_RECORDS[seed][2]
    r1 = _e2b_record(p1, "F-stage1-%d" % seed, CT.DIRECT_STAGES[1])
    r2 = _e2b_record(p2, "F-rep4-%d" % seed, CT.DIRECT_STAGES[2])
    if r1.get("seed") != seed or r2.get("seed") != seed:
        raise RecordLacks("seed %d: the records are of seeds %r, %r" % (seed, r1.get("seed"), r2.get("seed")))
    stop1, stop2 = _stop_step(r1, r1["run"]), _stop_step(r2, r2["run"])
    start = r2.get("start") or {}
    if start.get("start_run") != r1["run"] or start.get("from") != "%s@%d" % (r1["run"], stop1) or \
            start.get("state_sha256") != (r1.get("end") or {}).get("state_sha256"):
        raise RecordLacks("%s did not start from the end of %s at step %d" % (r2["run"], r1["run"], stop1))
    for r, n in ((r1, 1), (r2, 2)):
        if [tuple(p) for p in r.get("parts") or []] != list(CT.DIRECT_PARTS[n]) or r.get("method") != "F":
            raise RecordLacks("%s: parts %r are not DIRECT's stage %d" % (r["run"], r.get("parts"), n))
    checks = r2.get("checks") or []
    outcome = r2["stop"]["outcome"]
    used = checks[-1:] if outcome == T.COARSE_JUMP else checks[-2:]
    kinds = [c.get("check_kind") for c in used]
    if kinds != ([T.COARSE] if outcome == T.COARSE_JUMP else [T.FINE, T.OTHER]) or \
            any(c.get("step") != stop2 for c in used):
        raise RecordLacks("%s: no end-point check at step %d (%r)" % (r2["run"], stop2, kinds))
    scores, acq = {}, {}
    for c in used:
        if not isinstance(c.get("scores"), dict) or not c["scores"]:
            raise RecordLacks("%s: the %s check at step %d has no per-fact Scores" % (r2["run"], c["check_kind"],
                                                                                    stop2))
        scores.update({f: F(v) for f, v in c["scores"].items()})
        for k in ("acq1", "acq2"):
            if k in c:
                acq[k] = F(c[k])
    ec = r2["stop"].get("end_check") or {}
    if set(acq) != {"acq1", "acq2"} or any(F(ec.get(k, -1)) != acq[k] for k in acq) or ec.get("step") != stop2:
        raise RecordLacks("%s: the end-point check does not give both Acq1 and Acq2 at step %d" % (r2["run"], stop2))
    if eval_batches is not None:
        want = set(eval_batches["batch1"]) | set(eval_batches["batch2"])
        if set(scores) != want:
            raise RecordLacks("%s: the end-point Scores cover %d facts, the DEV learned facts are %d (%d not "
                              "common)" % (r2["run"], len(scores), len(want), len(set(scores) ^ want)))
    ev = (r2.get("evaluation") or {}).get("summary") or {}
    return {"seed": seed, "stop1": stop1, "stop2": stop2, "outcome1": r1["stop"]["outcome"], "outcome2": outcome,
            "end": {"step": stop2, "acq1": acq["acq1"], "acq2": acq["acq2"], "scores": dict(sorted(scores.items())),
                    "composed_of": kinds},
            "state_sha256": (r2.get("end") or {}).get("state_sha256"), "device_name": r2.get("device_name"),
            "full_evaluation": {"acq1": ev.get("acq1"), "acq2": ev.get("acq2"),
                                "d1_diff": ((ev.get("damage") or {}).get("D1-diff") or {}).get("dnll")},
            "records": {str(R4.shown(p)): hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in (p1, p2)}}


def references_formal(eval_batches):
    """B2 for both seeds. Returns ({seed: reference}, the lacks [(seed, why)])."""
    refs, lacks = {}, []
    for seed in SEEDS:
        try:
            refs[seed] = e2b_reference(seed, eval_batches)
        except (RecordLacks, OSError, KeyError, ValueError) as e:
            lacks.append((seed, "%s: %s" % (type(e).__name__, e)))
    return refs, lacks


# ------------------------------------------------------------------------------------------------ the replay

def replay_compare(end, want):
    """SB16's scoring of both batches after the replay against E2B's end-point check: the measured Acq1, Acq2 and
    every fact's Score. Returns the record ("equal": all equal; "differences": the differing facts with both
    Scores)."""
    got_a = R6.measured_values(end)
    got_s = {f: F(v) for f, v in end["scores"].items()}
    want_s = {f: F(v) for f, v in want["scores"].items()}
    differ = sorted(f for f in set(got_s) | set(want_s) if got_s.get(f) != want_s.get(f))
    out = {"step": end["step"], "e2b_step": want["step"], "acq1": F(got_a[0]), "acq2": F(got_a[1]),
           "e2b_acq1": F(want["acq1"]), "e2b_acq2": F(want["acq2"]), "facts": len(got_s), "e2b_facts": len(want_s),
           "differing_facts": differ,
           "differences": {f: {"replay": got_s.get(f), "e2b": want_s.get(f)} for f in differ}}
    out["equal"] = (end["step"] == want["step"] and out["acq1"] == out["e2b_acq1"] and
                    out["acq2"] == out["e2b_acq2"] and not differ)
    return out


def replay(ctx, op, out, ref, holder, progress):
    """From N: stage 1 then stage 2 without checks to E2B's stop steps (module docstring). The stage records go into
    out["stages"]; returns (model, stage-2 spec)."""
    c = ctx.contract
    spec1, spec2 = CT.direct_specs(c, out["seed"], ref["stop1"], ref["stop2"])
    holder["model"] = model = R6.load_n(ctx, op, out)
    for n, spec in ((1, spec1), (2, spec2)):
        rec = {"run": spec.run, "stage": spec.stage, "parts": [list(p) for p in spec.parts], "steps": spec.steps,
               "learning_rate": spec.learning_rate, "weight_decay": spec.weight_decay, "warmup_steps": c.warmup,
               "log": [], "steps_run": 0}
        out["stages"].append(rec)
        res = CT.train_f(model, ctx.seqs, spec, c, ctx.mode, ctx.device, op=op, step_kind=CT.STEP_KIND["DIRECT"],
                         log_fn=lambda e, r=rec: r["log"].append(e), streams_n=len(ctx.seqs["batch1"]),
                         progress=progress[n])
        rec.update(steps_run=res["steps_run"], fact_tokens=res["fact_tokens"], wall_seconds=res["wall_seconds"],
                   trainable=res["trainable"], step_seconds=TR.step_stats(res["log"]),
                   sentences=CT.sentences(spec.parts, res["steps_run"]))
        if res["steps_run"] != spec.steps:
            raise ImplementationFail("%s: the replay ran %d steps, E2B's stop is step %d" % (
                spec.run, res["steps_run"], spec.steps))
        ctx.log("%s: %s replayed %d steps without checks (%.1f s; GPU clock %.0f s)" % (
            out["name"], spec.stage, res["steps_run"], res["wall_seconds"], ctx.guard.seconds()))
    return model, spec2


def unit_seed(ctx, out, seed):
    """Units 1 and 2 (module docstring)."""
    g = ctx.guard
    name = "DIRECT-%d" % seed
    R6.new_entry(out, name, g)
    ref = ctx.shared["references"][seed]
    out.update({"seed": seed, "arm": CT.DIRECT_ARM, "way": "replay",
                "e2b": {k: ref[k] for k in ("stop1", "stop2", "outcome1", "outcome2", "state_sha256", "device_name",
                                            "full_evaluation", "records")},
                "e2b_end_check": {k: ref["end"][k] for k in ("step", "acq1", "acq2", "composed_of")},
                "stages": [], "steps_run": 0, "stop_step": ref["stop2"], "end_check": None, "compare": None,
                "state_sha256": None, "evaluation": None, "d2prime": None})
    op = LM.operation(g, ctx.memory, out["seconds"], out["memory"])
    holder, progress = {}, {1: {}, 2: {}}
    try:
        torch.manual_seed(seed)                         # nothing in the training draws from it (E2B's streams)
        model, spec2 = replay(ctx, op, out, ref, holder, progress)
        out["steps_run"] = sum(s["steps_run"] for s in out["stages"])
        out["parts_done"].append("train")
        rec = R6.score_both(ctx, spec2, model, ref["stop2"], op, out)
        out["end_check"] = end = R6.end_record(rec, ref["stop2"], "replay: scoring of both batches", [T.COARSE])
        out["compare"] = cmp = replay_compare(end, ref["end"])
        out["parts_done"].append("compare")
        ctx.log("%s: after %d + %d steps: Acq1 %s, Acq2 %s (E2B: %s, %s); %d facts, %d differ: %s" % (
            name, ref["stop1"], ref["stop2"], cmp["acq1"], cmp["acq2"], cmp["e2b_acq1"], cmp["e2b_acq2"],
            cmp["facts"], len(cmp["differing_facts"]), "EQUAL" if cmp["equal"] else "NOT EQUAL"))
        with op("state_sha", "%s state_sha256 of the replayed model" % name):
            sha = T.state_sha256(model)
        out["state_sha256"] = {"replay": sha, "e2b": ref["state_sha256"], "equal": sha == ref["state_sha256"],
                               "note": "report only: the comparison of B1 is the scoring's"}
        R6.measure(ctx, model, out, op)
        if cmp["equal"]:
            out["status"], out["end"] = DONE, "replay equal to E2B's end-point check; measured at %d + %d steps" % (
                ref["stop1"], ref["stop2"])
        else:
            out["status"] = REPLAY_MISMATCH
            out["end"] = ("the replay's scoring differs from E2B's end-point check (Acq1 %s vs %s, Acq2 %s vs %s, "
                          "%d facts differ): the seed is missing for the verdict; its measurements are kept" % (
                              cmp["acq1"], cmp["e2b_acq1"], cmp["acq2"], cmp["e2b_acq2"],
                              len(cmp["differing_facts"])))
    except LM.TimeLimit as e:
        out["status"], out["end"] = CUT, "time limit: %s" % e
        if "train" not in out["parts_done"]:
            for n, st in enumerate(out["stages"], 1):
                st["steps_run"] = progress[n].get("trained", st["steps_run"])
            out["steps_run"] = sum(s["steps_run"] for s in out["stages"])
        raise
    except LM.MemoryLimit as e:
        out["status"], out["end"] = MEMORY_STOP, "memory limit: %s" % e
        raise
    except Exception as e:
        out["status"], out["end"] = ERROR, "%s: %s" % (type(e).__name__, e)
        raise
    finally:
        R6.close_entry(ctx, out, holder)


# ------------------------------------------------------------------------------------------------ smoke

SMOKE_STOPS = {101: (9, 7), 202: (8, 6)}     # the designed stop steps (stage 1, stage 2) of the smoke "E2B record"
SMOKE_DESIGN = {"DIRECT-s2-%d" % s: {"batch1": lambda q: 85, "batch2": lambda q: 80} for s in SEEDS}
SMOKE_PATHS = {"DIRECT-%d" % s: "the smoke reference (E2B's train.train_stage, checks off, %d + %d steps, one "
                                "scoring) made before the clock; the replay must reproduce its Scores; designed "
                                "Acq1 0.85, Acq2 0.80" % SMOKE_STOPS[s] for s in SEEDS}


def smoke_reference(ctx, seed):
    """Smoke only: the stand-in of E2B's DEV record, made by E2B's own train.train_stage (checks off) over F-stage1
    and F-rep4.stage2 to SMOKE_STOPS and one scoring of both batches (before the GPU clock starts)."""
    c = ctx.contract
    stop1, stop2 = SMOKE_STOPS[seed]
    spec1, spec2 = CT.direct_specs(c, seed, stop1, stop2)
    model = ctx.load_base()
    for spec in (spec1, spec2):
        T.train_stage(model, ctx.seqs, spec, c, ctx.mode, ctx.device, None, None, checks=False,
                      streams_n=len(ctx.seqs["batch1"]))
    rec = R6.score_both(ctx, spec2, model, stop2, TR.timed, {"name": "smoke reference %d" % seed})
    end = R6.end_record(rec, stop2, "smoke reference", [T.COARSE])
    a1, a2 = R6.measured_values(end)
    return {"seed": seed, "stop1": stop1, "stop2": stop2, "outcome1": "designed (smoke)",
            "outcome2": "designed (smoke)", "end": {"step": stop2, "acq1": a1, "acq2": a2, "scores": end["scores"],
                                                     "composed_of": [T.COARSE]},
            "state_sha256": T.state_sha256(model), "device_name": "cpu (smoke)", "full_evaluation": None,
            "records": {"smoke": "metrix_e2b.train.train_stage (checks off) on the smoke model, this run"}}


# ------------------------------------------------------------------------------------------------ shared pieces

def ruler_identity(st, ctx, nref):
    """What "the same rulers" means between SB16 and SB17 (C2): the evaluated facts, the D2 DEV items and D2' method,
    the GSM8K rows, the IFEval keys, the generation settings, the inputs' sha256 and N's reference."""
    def sha(x):
        return hashlib.sha256(json.dumps(R4.plain(x), sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
    return {"evaluation_parts": list(P.EVAL_PARTS), "eval_facts_sha256": sha(ctx.eval_batches),
            "eval_facts": {k: len(v) for k, v in ctx.eval_batches.items()},
            "d2_items_sha256": sha([it["item"] for it in ctx.d2_items]), "d2_items": len(ctx.d2_items),
            "d2prime": {"number": ctx.d2prime.number, "name": ctx.d2prime.name},
            "gsm8k_rows_sha256": sha([r["row"] for r in st["g_rows"]]), "gsm8k_rows": len(st["g_rows"]),
            "ifeval_keys_sha256": sha([r["key"] for r in st["i_rows"]]), "ifeval_keys": len(st["i_rows"]),
            "max_new_tokens": st["max_new"], "gen_batch": st["gen_batch"], "inputs_sha256": st["new_inputs"],
            "n_reference": {k: nref[k]["acc"] for k in ("d2prime", "gsm8k", "ifeval_loose")},
            "n_reference_sha256": nref.get("sha256")}


def code_sha256_extra():
    """The sha256 of the sb3 and metrix_e2b sources both runs import (beside run_record's sb16 / sb6 / sb4 ones); the
    sandbox's own test files (test_sb*.py) are not code the runs use."""
    return {"%s/%s" % (d.name, p.name): hashlib.sha256(p.read_bytes()).hexdigest()
            for d in EXTRA_CODE_DIRS for p in sorted(d.glob("*.py")) if not p.name.startswith("test_sb")}


def plan_record(contract):
    return {"seeds": list(SEEDS), "configuration": "E2B F (frozen): learning rate %s, weight decay %s, warmup %d" % (
        contract.lr["F"], contract.weight_decay["F"], contract.warmup),
        "direct": {"arm": CT.DIRECT_ARM, "stages": dict(CT.DIRECT_STAGES),
                   "parts": {n: [list(p) for p in v] for n, v in CT.DIRECT_PARTS.items()}},
        "cons": {"parts": [list(p) for p in CT.CONS_PARTS], "per_step": CT.CONS_PER_STEP, "s_max": CT.CONS_S_MAX,
                 "coarse": CT.CONS_COARSE, "fine": CT.CONS_FINE, "threshold": CT.CONS_THRESHOLD,
                 "stop": CT.CONS_STOP, "reads": "min(Acq1, Acq2); every check scores both batches"},
        "d2prime": {"number": R6.D2PRIME.number, "name": R6.D2PRIME.name}, "evaluation_parts": list(P.EVAL_PARTS)}


def start_record(st, purpose, label, code_dirs, first_estimate):
    """run_sb6.run_record with this task's plan, code hashes and first estimates (SB6's DIET plan removed)."""
    res = R6.run_record(st, purpose, label, code_dirs)
    res.pop("materials_plan", None)
    res["code_sha256"].update(code_sha256_extra())
    res["plan"] = plan_record(st["contract"])
    res["limits"]["first_estimates"] = dict(first_estimate)
    return res


# ------------------------------------------------------------------------------------------------ main

def main(argv=None):
    ap = argparse.ArgumentParser(prog="run_sb16.py")
    ap.add_argument("--inputs", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--sim-clock", choices=tuple(EST.SIM_COSTS["sb16"]), help="smoke only: the simulated GPU clock")
    a = ap.parse_args(argv)
    st = R6.common_setup(a, OWNER_REL, "SB16", RESULTS_DIR, SMOKE_DIR, SIM_DIR, (RESULT_JSON, SUMMARY_MD), SIM_NOTE)
    check_plan(st["contract"])
    smoke, sim, note, out_dir = st["smoke"], st["sim"], st["note"], st["out_dir"]
    res = start_record(st, "SB16 (OWNER_MESSAGE.md A1, B): DIRECT = E2B's F-rep4 replayed without checks to E2B's "
                           "stop steps, seeds 101 and 202; its four rulers at the end point", "SB16", CODE_DIRS,
                       EST.FIRST_ESTIMATE)
    res["notes"] = ["values on DEV, GSM8K train and IFEval only; no TEST file is generated or read (sb4_data TEST "
                    "guard)", "N's reference values (D2', GSM8K, IFEval) are SB4's N (n_reference); D1 damage against "
                    "E2B's N DEV units", "a seed whose replay does not reproduce E2B's end-point check is "
                    "REPLAY_MISMATCH: missing for SB17's verdict (its measurements are kept in the record)",
                    "SB17's verdict (OWNER_MESSAGE.md D) reads this file as committed (for_sb17 and the units)"]
    res["direct_way"] = REPLAY_WAY
    load_base, n_sha, n_acq1, n_units, n_src, model_rec = R6.base_loader(st)
    res["model"] = model_rec
    res["records_read"] = R6.records_sha256(RECORDS_READ)
    if sim:
        clock = LM.SimClock(EST.SIM_COSTS["sb16"][sim])
        guard = LM.Guard(EST.FIRST_ESTIMATE, "SB16", now=clock.now, sim=clock, watchdog=False)
        res["sim_costs"], res["sim_expected"] = EST.SIM_COSTS["sb16"][sim], EST.SIM_EXPECT["sb16"][sim]
    else:
        guard = LM.Guard(EST.FIRST_ESTIMATE, "SB16")
    memory = LM.Memory(st["device"])
    clock_state = {"stopped": False}

    def write(intervals=None, stopped=False):
        if not (stopped or clock_state["stopped"]):
            res["gpu_seconds"] = guard.seconds()
        clock_state["stopped"] = clock_state["stopped"] or stopped
        res["written_utc"] = R4.utc()
        res["memory_peaks"] = memory.peaks
        res["test_guard_refused"] = list(SD._GUARD["refused"])
        res["for_sb17"] = AN.for_sb17(res)
        return AN.write_outputs(res, out_dir, note, intervals)

    ctx = R6.make_context(st, guard, memory, load_base, n_units, n_acq1, n_sha, write)
    if smoke:
        ctx.n_sha = T.state_sha256(load_base())
        ref = R6.n_reference_smoke(ctx)
        ctx.n_acq1 = ref["summary"]["acq1"]
        res["n"] = {"acq1": ctx.n_acq1, "acq2": ref["summary"]["acq2"], "state_sha256": ctx.n_sha, "source": n_src}
        res["n_reference"] = ref
        ctx.designer = R6.designer_of(SMOKE_DESIGN)
        refs = {s: smoke_reference(ctx, s) for s in SEEDS}
        res["smoke_design"] = dict(SMOKE_PATHS, scenario=sim)
    else:
        refs, lacks = references_formal(st["eval_batches"])
        if lacks:
            raise SystemExit("REFUSED: E2B's DEV run records lack what the replay needs (B2): %s. The with-checks "
                             "way of B2 is not implemented: report to the Owner" % "; ".join(
                                 "seed %d: %s" % x for x in lacks))
        res["n"] = {"acq1": n_acq1, "state_sha256": n_sha, "source": n_src}
        res["n_reference"] = R6.n_reference_sb4(R6.SB4_RESULT, ctx.d2_items, st["g_rows"], st["i_rows"])
    ctx.shared["references"] = refs
    res["rulers"] = ruler_identity(st, ctx, res["n_reference"])
    R4.log("DIRECT (%s): %s" % (REPLAY_WAY, "; ".join(
        "seed %d: stage 1 to step %d, stage 2 to step %d, E2B end point Acq1 %s, Acq2 %s (%d facts)" % (
            s, r["stop1"], r["stop2"], r["end"]["acq1"], r["end"]["acq2"], len(r["end"]["scores"]))
        for s, r in refs.items())))
    units = [("DIRECT-%d" % s, (lambda s_: lambda c, o: unit_seed(c, o, s_))(s)) for s in SEEDS]
    code = 1
    try:
        guard.start()
        res["gpu_clock_started_utc"] = R4.utc()
        R4.log("GPU clock started")
        res["end_reason"] = R6.run_units(ctx, res["units"], units)
        code = 0
    except LM.MemoryLimit as e:
        res["end_reason"], code = "memory limit: %s" % e, 3
    except Exception as e:                       # noqa: BLE001 -- recorded, then shown below
        res["end_reason"], code = "error: %s: %s" % (type(e).__name__, e), 1
        res["traceback"] = traceback.format_exc()
    finally:
        R6.finish(res, guard, write, AN.intervals, code, "SB16")
        R4.log("written %s and %s (GPU clock stopped at %.0f s)" % (R4.shown(out_dir / RESULT_JSON),
                                                                    R4.shown(out_dir / SUMMARY_MD),
                                                                    res["gpu_seconds"]))
    R4.log("end: %s; GPU clock %.0f s; exit %d" % (res["end_reason"], res["gpu_seconds"], code))
    if "traceback" in res:
        print(res["traceback"], file=sys.stderr, flush=True)
    return code


if __name__ == "__main__":
    sys.exit(main())
