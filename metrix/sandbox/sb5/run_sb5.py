"""SANDBOX：不是证据

SB5 (metrix/sandbox/sb5/OWNER_MESSAGE.md part B, Owner approval 2026-12-09): R-T's retention and a second seed. The
recipe R-T of SB3 (F's configuration; per step 8 fact sentences + 4 plain-text documents, cross-entropy, weight 1.0;
sb3_train.RECIPES["R-T"]) with E2B's frozen check and stop rule, five runs in this order (RUNS):
  1. R-T-s1-101       stage 1, seed 101, NO checks: trained to step 90 (SB3 R-T-s1's s*), then one scoring of both
                      batches (the work of a coarse check: Acq1 and Acq2 at step 90; Acq2 is the a_0 of the stage 2
                      runs that start here, Acq1 their stage-1 value for the retention) and an in-memory snapshot;
  2. R-T-s2-101       stage 2 (F-seq's stream: batch 2, no replay), seed 101, from run 1's snapshot, with checks;
  3. R-T-s1-202       stage 1, seed 202, with checks (a_0 = N's Acq1, E2B's N DEV record);
  4. R-T-s2-202       stage 2, seed 202, from run 3's stop model;
  5. R-T-rep4-s2-101  stage 2 with replay (F-rep4's stream: 4 batch-2 + 4 batch-1 sentences per step, E2B's
                      F-rep4.stage2), seed 101, from run 1's snapshot (+ R-T's 4 plain-text documents per step).
Every run with checks stops by E2B's rule (coarse every 6 steps, per-step from the threshold, the first >= 4/5) and
gets E2B's full DEV evaluation at its stop and, if metrix/sandbox/sb4/results/sb4_result.json selected a D2', the D2'
scoring (sb4_eval.score_method) of the same model. One run, GPU time <= 60 minutes (sb4_limits.Guard with
SB5_FIRST_ESTIMATE: no run starts at 55 minutes or later; no operation starts that would end after 60 minutes by the
x 1.5 rule; the run in progress is then CUT and every later one NOT_RUN; watchdog at 62 minutes, exit 4; memory above
0.80 of the device: exit 3). DEV only. An exploratory sandbox run (metrix/CLAUDE.md section 11 b): no protocol, no
Gate, not evidence.

  python metrix/sandbox/sb5/run_sb5.py --inputs DIR --work DIR                            the A100 run (CUDA only)
  python metrix/sandbox/sb5/run_sb5.py --inputs DIR --work DIR --smoke                    CPU smoke
  python metrix/sandbox/sb5/run_sb5.py --inputs DIR --work DIR --smoke --sim-clock hard   CPU smoke, simulated clock
  python metrix/sandbox/sb5/run_sb5.py --inputs DIR --work DIR --smoke --sim-clock soft   (60-min / 55-min rule)

--inputs: SB3's non-TEST inputs and qwen_model/ (A100: config + weights; smoke: config.json only). --work: outside the
repository; the A100 run writes E2B's generated non-TEST data to <work>/data (sb3_data.prepare_data_dir).
Order: the TEST guard first; the Owner message committed (A100: also in origin/metrix-e2); E2B's frozen files and
contract, the plan checked (check_plan); determinism as E2B; A100: E2B's device check; the data; D2' from SB4's result
(absent or none selected: no D2', recorded); the GPU clock starts; the runs (sb3_train.run_all with run_stage below);
the results are written after every run.
Smoke: the random smoke model and SB3's synthetic data; N evaluated here (the damage reference); the check values are
designed (SMOKE_DESIGN; the measured ones are kept as *_measured) so that every path is taken; D2' from SB4's smoke
output (sb4/smoke/sb4_result.json). Outputs (both start with "SANDBOX：不是证据"): metrix/sandbox/sb5/results/
sb5_result.json and sb5_summary.md (A100; refused if either exists), smoke/, smoke_timelimit/<hard|soft>/.
Exit: 0 complete or ended by the time rules; 3 memory rule; 4 watchdog; 1 any other stop.
"""
import argparse
import dataclasses
import gc
import hashlib
import json
import platform
import socket
import statistics
import sys
import traceback
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
SB4_DIR = HERE.parent / "sb4"
for _p in (HERE, SB4_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import sb4_data as SD                                   # noqa: E402  (puts sb3 and metrix/e2b/src on sys.path)
SD.install_test_guard()                                 # before anything else is read
import run_sb4 as R4                                    # noqa: E402  (shared helpers: approval, git, output)
import sb3_data as SD3                                  # noqa: E402
import sb3_train as TR                                  # noqa: E402
import sb4_eval as EV                                   # noqa: E402
import sb4_limits as LM                                 # noqa: E402
import sb5_analysis as AN                               # noqa: E402
import sb5_estimate as EST                              # noqa: E402
import torch                                            # noqa: E402
from metrix_e2b import compute as CP                    # noqa: E402
from metrix_e2b import contract_e2 as CE                # noqa: E402
from metrix_e2b import data as D                        # noqa: E402
from metrix_e2b import evaluate as E                    # noqa: E402
from metrix_e2b import frozen_e2 as FE                  # noqa: E402
from metrix_e2b import mode as M                        # noqa: E402
from metrix_e2b import models as MD                     # noqa: E402
from metrix_e2b import pipeline as P                    # noqa: E402
from metrix_e2b import train as T                       # noqa: E402
from metrix_e2b.errors import ImplementationFail        # noqa: E402

REPO = SD.REPO_ROOT
OWNER_REL = "metrix/sandbox/sb5/OWNER_MESSAGE.md"
RESULTS_DIR, SMOKE_DIR, SIM_DIR = HERE / "results", HERE / "smoke", HERE / "smoke_timelimit"
RESULT_JSON, SUMMARY_MD = "sb5_result.json", "sb5_summary.md"
SB4_RESULT = {False: SB4_DIR / "results" / "sb4_result.json", True: SB4_DIR / "smoke" / "sb4_result.json"}
SMOKE_EVAL_UNITS = 1000                    # smoke: every synthetic unit is evaluated (evaluate.smoke_subset)
SMOKE_NOTE = "SMOKE — CPU smoke run: random small model, synthetic data, designed check values; not a result"
SIM_NOTE = ("SMOKE — CPU smoke run with a simulated GPU clock (every operation advances it by "
            "sb5_estimate.SIM_COSTS['%s']); designed check values; not a result")
DONE, CUT, NOT_RUN, ERROR, MEMORY_STOP = TR.DONE, TR.CUT, TR.NOT_RUN, TR.ERROR, TR.MEMORY_STOP
RECIPE = TR.RECIPES["R-T"]
STAGE1_STEPS = 90                          # run 1: SB3 R-T-s1's s* (checked in check_plan)
TARGET_KEY = TR.TARGET_KEY
F = Fraction


@dataclass(frozen=True)
class Sb5Run:
    name: str
    number: int             # stage 1 or 2
    seed: int
    stage_key: str          # the E2B stage whose stream, S_max and target the run takes
    start: str = None       # stage 2: the run whose snapshot it starts from
    checks: bool = True
    steps: int = None       # without checks: the steps trained
    recipe: str = "R-T"     # sb3_train.run_all reads it


RUNS = (Sb5Run("R-T-s1-101", 1, 101, "F-stage1", checks=False, steps=STAGE1_STEPS),
        Sb5Run("R-T-s2-101", 2, 101, "F-seq.stage2", start="R-T-s1-101"),
        Sb5Run("R-T-s1-202", 1, 202, "F-stage1"),
        Sb5Run("R-T-s2-202", 2, 202, "F-seq.stage2", start="R-T-s1-202"),
        Sb5Run("R-T-rep4-s2-101", 2, 101, "F-rep4.stage2", start="R-T-s1-101"))
STAGE_PARTS = {"F-stage1": (("stage1", 8),), "F-seq.stage2": (("stage2", 8),),
               "F-rep4.stage2": (("stage2", 4), ("replay", 4))}


def check_plan(contract, runs=RUNS):
    """The plan against the frozen contract and OWNER_MESSAGE.md part B: E2B's check rule (coarse 6, thresholds 2/5 and
    1/5, stop 4/5), the stages' streams (stage 1 = batch 1; F-seq = batch 2; F-rep4 = 4 batch-2 + 4 batch-1) and S_max
    (sb5_estimate.S_MAX), F's configuration = R-T's, R-T = SB3's recipe (4 texts, no QA item, CE weight 1.0), run 1's
    90 steps = SB3 R-T-s1's s*, every stage 2 starts from an earlier stage 1 of the same seed, the order = the
    estimate's."""
    ch = contract.checks
    if (ch.coarse, ch.fine, ch.stop_level) != (TR.MESSAGE_COARSE, 1, TR.MESSAGE_STOP) or any(
            ch.threshold[n] != TR.MESSAGE_THRESHOLD[n] for n in TR.MESSAGE_THRESHOLD):
        raise ImplementationFail("the frozen check rule %r is not E2B's of the message" % (ch,))
    if (RECIPE.config, RECIPE.text, RECIPE.qa, RECIPE.extra, TR.EXTRA_WEIGHT) != ("F", 4, 0, "ce", 1.0):
        raise ImplementationFail("R-T is not SB3's recipe: %r" % (RECIPE,))
    if tuple(r.name for r in runs) != EST.ORDER and runs is RUNS:
        raise ImplementationFail("the run order differs from sb5_estimate.ORDER")
    sb3_rt = AN.sb3_run("R-T-s1")
    for i, r in enumerate(runs):
        st = contract.stages[r.stage_key]
        if st.number != r.number or st.method != RECIPE.config or tuple(st.parts) != STAGE_PARTS[r.stage_key] or \
                st.s_max != EST.S_MAX[r.stage_key]:
            raise ImplementationFail("%s: stage %s (%r) is not the plan's" % (r.name, r.stage_key, st))
        if (r.number == 1) != (r.start is None):
            raise ImplementationFail("%s: stage %d with start %r" % (r.name, r.number, r.start))
        if not r.checks:
            if r.number != 1 or r.steps != STAGE1_STEPS or r.steps != sb3_rt["s_star"] or r.seed != sb3_rt["seed"] \
                    or not 0 < r.steps <= st.s_max:
                raise ImplementationFail("%s: %r steps without checks (SB3 R-T-s1: s* %s, seed %s)" % (
                    r.name, r.steps, sb3_rt["s_star"], sb3_rt["seed"]))
        elif r.steps is not None:
            raise ImplementationFail("%s: a run with checks trains to its stop" % r.name)
        if r.start is not None:
            up = next((x for x in runs[:i] if x.name == r.start), None)
            if up is None or up.number != 1 or up.seed != r.seed:
                raise ImplementationFail("%s cannot start from %s" % (r.name, r.start))
    if len({r.name for r in runs}) != len(runs):
        raise ImplementationFail("run names repeat")
    return True


# ------------------------------------------------------------------------------------------------ the context

@dataclass
class Context(TR.Context):
    """sb3_train.Context plus SB5's: the D2' method (or None), its items and parameters, the evaluation contract."""
    d2prime: object = None
    d2_items: list = None
    dp: object = None
    ev: object = None


def run_stage(ctx, r, out, start=None):
    """Train run `r` from N or from `start` (a stage-1 snapshot: {"state", "run", "step", "end_check", "evaluation"}),
    filling `out`. Returns the snapshot of a stage 1 that has an end point, else None. Raises TimeLimit, MemoryLimit or
    any error (out keeps what was done). sb3_train.run_stage with the seed, the stage and the checks of `r`."""
    c, dev, g = ctx.contract, ctx.device, ctx.guard
    spec = T.stage_spec(c, r.stage_key, r.seed, run=r.name)
    if not r.checks:
        spec = dataclasses.replace(spec, steps=r.steps)
    if start is None:
        a0 = ctx.a0_designed if ctx.a0_designed is not None else ctx.n_acq1
        a0_from = ("designed (smoke); N's measured Acq1 %s" % ctx.n_acq1) if ctx.a0_designed is not None else \
            "N's Acq1 (%s)" % ctx.n_source
    else:
        a0 = start["end_check"][TARGET_KEY[spec.target]]
        a0_from = "the end-point %s of %s (step %d)" % (start["end_check"].get("check_kind"), start["run"],
                                                        start["step"])
    out.update({"run": r.name, "recipe": RECIPE.name, "number": r.number, "stage_key": r.stage_key, "seed": r.seed,
                "config": RECIPE.config, "checks_on": r.checks,
                "extras": {"text_documents_per_step": RECIPE.text, "qa_items_per_step": RECIPE.qa,
                           "extra_loss": RECIPE.extra, "extra_weight": TR.EXTRA_WEIGHT},
                "learning_rate": spec.learning_rate, "weight_decay": spec.weight_decay, "warmup_steps": c.warmup,
                "s_max": c.stages[r.stage_key].s_max, "steps_planned": spec.steps,
                "parts": [list(p) for p in spec.parts], "target": spec.target,
                "start": {"from": "N" if start is None else start["run"],
                          "step": None if start is None else start["step"],
                          "a0": a0 if r.checks else None, "a0_from": a0_from if r.checks else
                          "no checks (OWNER_MESSAGE.md B2 (1))"},
                "status": None, "end": None, "outcome": None, "steps_run": 0, "s_star": None, "stop_step": None,
                "switch_step": None, "stop_value": None, "end_check": None, "checks": [], "log": [], "seconds": {},
                "memory": {}, "evaluation": None, "d2prime": None, "snapshot": None, "gpu_seconds_start": g.seconds()})
    op = LM.operation(g, ctx.memory, out["seconds"], out["memory"])
    model = None
    holder, evaluations, progress = {}, {}, {}
    try:
        if start is not None and a0 >= c.checks.stop_level:
            # E2B protocol 6.3 item 5: 0 steps; the end is the start model (its evaluation and D2' are the start's;
            # run 1 has none: then only its both-batch scoring)
            ev0 = start["evaluation"]
            out.update(status=DONE, outcome=TR.ZERO_STEPS, s_star=0, stop_step=0, stop_value=a0,
                       end="a_0 = %s >= 4/5: 0 steps; the end is %s step %d" % (a0, start["run"], start["step"]),
                       end_check=dict(start["end_check"], step=0, note="the start model's (%s)" % start["run"]),
                       evaluation=None if ev0 is None else dict(ev0, note="the start model's evaluation (%s)" %
                                                                 start["run"]),
                       d2prime=None if start.get("d2prime") is None else dict(
                           start["d2prime"], note="the start model's D2' (%s)" % start["run"]))
            return None
        torch.manual_seed(r.seed)                       # nothing in the training draws from it (E2B's streams)
        with op("load", "%s model load" % r.name):
            model = ctx.load_base()
            T._sync(dev)
        if not ctx.n_verified:
            with op("verify_n", "%s state_sha256 of the loaded base = N's" % r.name):
                sha = T.state_sha256(model)
            if sha != ctx.n_sha:
                raise ImplementationFail("the loaded base model has state_sha256 %s, N's record %s" % (sha, ctx.n_sha))
            ctx.n_verified = True
            out["start"]["n_state_sha256_checked"] = sha
        if start is not None:
            with op("restore", "%s restore of %s step %d" % (r.name, start["run"], start["step"])):
                model.load_state_dict(start["state"], strict=True)
                T._sync(dev)
            if ctx.verify_snapshots:
                out["start"]["state_sha256"] = T.state_sha256(model)
                if out["start"]["state_sha256"] != start.get("state_sha256"):
                    raise ImplementationFail("%s: the restored model differs from %s step %d" % (
                        r.name, start["run"], start["step"]))

        def measure_stop(m, s):
            """The full DEV evaluation and D2' of the stop model (inside the stop event: the model is at step s). A
            time limit after the evaluation has finished (its D2' not started, or the clock past 60 minutes after
            it): the run is CUT as the rules say, and its finished evaluation is kept in the record."""
            try:
                with op("evaluation", "%s full DEV evaluation at step %d" % (r.name, s)) as t:
                    evaluations[s] = E.evaluate_model(m, ctx.tok, ctx.rows, ctx.templates, c.v1b.evaluation,
                                                      ctx.mode, dev, parts=P.EVAL_PARTS)
                rec = {"evaluation_seconds": t["seconds"]}
                if ctx.d2prime is not None:
                    mt = ctx.d2prime
                    with op("d2prime", "%s D2' (method %d %s) at step %d" % (r.name, mt.number, mt.name, s)) as t2:
                        rows = EV.score_method(m, ctx.tok, ctx.d2_items, mt, ctx.ev, ctx.dp, dev)
                    out["d2prime"] = {"number": mt.number, "name": mt.name, "step": s, "seconds": t2["seconds"],
                                      "acc": F(sum(1 for x in rows if x["correct"]), len(rows)),
                                      "letter_mass_median": statistics.median(x["letter_mass"] for x in rows),
                                      "rows": [R4.compact(x) for x in rows]}
                    rec["d2prime_seconds"] = t2["seconds"]
                return rec
            except LM.TimeLimit as e:
                if s in evaluations:
                    summ, _ = P.eval_summary(c, ctx.facts, ctx.eval_batches, evaluations[s], n=ctx.n_eval)
                    out["evaluation"] = {"step": s, "summary": summ, "units": P.unit_rows(evaluations[s]),
                                         "note": "kept: the evaluation finished; the run was then CUT (%s)" % e}
                raise

        def snapshot(m, s):
            with op("snapshot", "%s snapshot at step %d" % (r.name, s)) as t:
                holder["state"] = TR.snapshot_state(m)
                T._sync(dev)
            if ctx.verify_snapshots:
                holder["state_sha256"] = T.state_sha256(m)
            return t["seconds"]

        def on_event(event):
            s = event["step"]
            if event["kind"] == "check":
                kind = event["check_kind"]
                with op("check_%s" % kind, "%s %s check at step %d" % (r.name, kind, s)) as t:
                    rec = TR.acquisition_check(ctx, spec, event)
                rec["check_seconds"] = t["seconds"]
                rec["gpu_seconds"] = g.seconds()
                for k in ("real_seconds", "memory"):
                    if k in t:
                        rec[k] = t[k]
                ctx.log("%s step %d %s check: %s (%.2f s; GPU clock %.0f s)" % (
                    r.name, s, kind, ", ".join("%s %s" % (k, rec[k]) for k in ("acq1", "acq2") if k in rec),
                    t["seconds"], g.seconds()))
                out["checks"].append(dict(TR.public_check(rec), step=s))
                return rec
            if event["kind"] == "stop":
                rec = measure_stop(event["model"], s)
                if r.number == 1:
                    rec["snapshot_seconds"] = snapshot(event["model"], s)
                ctx.log("%s: full DEV evaluation at step %d (%.1f s)%s%s" % (
                    r.name, s, rec["evaluation_seconds"], "" if ctx.d2prime is None else ", D2'",
                    " and snapshot" if r.number == 1 else ""))
                return rec
            raise ImplementationFail("%s: unexpected event %r" % (r.name, event["kind"]))

        res = TR.train_stage_sb3(model, ctx.seqs, spec, c, ctx.mode, dev, a0 if r.checks else None, on_event, RECIPE,
                                 docs=ctx.anchors, qa=None, base=None, checks=r.checks, op=op,
                                 log_fn=lambda e: out["log"].append(e), streams_n=len(ctx.seqs["batch1"]),
                                 progress=progress)
        out["steps_run"] = res["steps_run"]
        out.update({k: res[k] for k in ("outcome", "s_star", "stop_step", "switch_step", "fact_tokens",
                                        "text_tokens", "wall_seconds", "trainable")})
        out["step_seconds"] = TR.step_stats(res["log"])
        snap = None
        if not r.checks:
            # OWNER_MESSAGE.md B2 (1): no checks; one scoring of both batches at the last step (a coarse check's
            # work, E2B protocol 6.1), then the snapshot
            s = res["steps_run"]
            event = {"check_kind": T.COARSE, "model": model, "step": s, "kind": "check", "spec": spec}
            T.release_gradients(T.trainable_parameters(model), dev)     # as train_stage's event guard
            model.eval()
            with torch.no_grad():
                with op("check_end", "%s scoring of both batches at step %d" % (r.name, s)) as t:
                    rec = TR.acquisition_check(ctx, spec, event)
            end = {k: rec[k] for k in ("acq1", "acq2") if k in rec}
            out["end_check"] = dict(TR.public_check(rec), step=s, check_kind="both batches (no checks)",
                                    check_seconds=t["seconds"])
            out["outcome"], out["stop_step"] = "STEPS_DONE", s
            ctx.log("%s: %d steps without checks; both batches at step %d: %s (%.2f s)" % (
                r.name, s, s, ", ".join("%s %s" % kv for kv in end.items()), t["seconds"]))
            snapshot(model, s)
            snap = {"state": holder.pop("state"), "run": r.name, "step": s,
                    "end_check": dict(end, check_kind="both-batch scoring"), "evaluation": None, "d2prime": None}
            out["snapshot"] = {"step": s, "seconds": out["seconds"].get("snapshot")}
            if ctx.verify_snapshots:
                snap["state_sha256"] = out["snapshot"]["state_sha256"] = holder.pop("state_sha256")
            out["status"], out["end"] = DONE, "%d steps without checks (OWNER_MESSAGE.md B2 (1)); snapshot" % s
            return snap
        end_check = P.end_check_of(r.name, res["checks"], res["outcome"])
        if end_check is not None:
            out["end_check"] = {k: end_check[k] for k in ("step", "check_kind", "composed_of", "acq1", "acq2")}
            out["stop_value"] = end_check[TARGET_KEY[spec.target]]
            ev = evaluations[res["stop_step"]]
            summ, _ = P.eval_summary(c, ctx.facts, ctx.eval_batches, ev, n=ctx.n_eval)
            out["evaluation"] = {"step": res["stop_step"], "summary": summ, "units": P.unit_rows(ev),
                                 "check_values": {"acq1": end_check["acq1"], "acq2": end_check["acq2"]}}
            if r.number == 1:
                snap = {"state": holder.pop("state"), "run": r.name, "step": res["stop_step"],
                        "end_check": {"acq1": end_check["acq1"], "acq2": end_check["acq2"],
                                      "check_kind": "end-point check"},
                        "evaluation": out["evaluation"], "d2prime": out["d2prime"]}
                out["snapshot"] = {"step": res["stop_step"], "seconds": out["seconds"].get("snapshot")}
                if ctx.verify_snapshots:
                    snap["state_sha256"] = out["snapshot"]["state_sha256"] = holder.pop("state_sha256")
        out["status"] = DONE
        if res["outcome"] == T.REACHED:
            out["end"] = "REACHED: s* = %d (per-step checks from step %d)" % (res["s_star"], res["switch_step"] + 1)
        elif res["outcome"] == T.COARSE_JUMP:
            out["end"] = "COARSE_JUMP: the coarse check of step %d had a >= 4/5 (stop there)" % res["stop_step"]
        else:
            out["end"] = "NEVER: S_max %d without a check with a >= 4/5 (no evaluation, no snapshot)" % spec.steps
        return snap
    except LM.TimeLimit as e:
        out["status"], out["end"] = CUT, "time limit: %s" % e
        TR.keep_progress(out, progress)
        raise
    except LM.MemoryLimit as e:
        out["status"], out["end"] = MEMORY_STOP, "memory limit: %s" % e
        TR.keep_progress(out, progress)
        raise
    except Exception as e:
        out["status"], out["end"] = ERROR, "%s: %s" % (type(e).__name__, e)
        TR.keep_progress(out, progress)
        raise
    finally:
        out["gpu_seconds_end"] = g.seconds()
        out["gpu_seconds"] = out["gpu_seconds_end"] - out["gpu_seconds_start"]
        holder.clear()
        evaluations.clear()
        del model
        gc.collect()
        if torch.device(dev).type == "cuda":
            torch.cuda.empty_cache()


# ------------------------------------------------------------------------------------------------ SB4's result

def from_sb4(path, smoke, d2_items):
    """SB4's result (OWNER_MESSAGE.md B3): (the D2' method SB4 selected, a sb4_eval.METHODS entry, or None; the D2'
    record; SB4's values for the analysis). No D2' when the file is absent, is a smoke file in the A100 run (or the
    reverse), or SB4 selected no method. SB4's values: N's D2' accuracy (the damage reference; only when SB4 scored
    these items) and R-T's (seed 101, 90 steps, no checks) evaluation for the stage-1 table and the reproducibility."""
    src = {"source": str(R4.shown(path))}
    if not path.exists():
        return None, dict(src, status="absent: no D2'"), dict(src, status="absent")
    r = json.loads(path.read_text(encoding="utf-8"))
    src.update(sb4_code_commit=r.get("code_commit"), sb4_smoke=bool(r.get("smoke")), sb4_end=r.get("end_reason"),
               sb4_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    if bool(r.get("smoke")) != smoke:
        why = "REFUSED: a %s result in the %s run" % ("smoke" if r.get("smoke") else "A100", "smoke" if smoke else "A100")
        return None, dict(src, status=why + ": no D2'"), dict(src, status=why)
    models = {m.get("name"): m for m in r.get("models", [])}
    nd = (models.get("N") or {}).get("d2prime") or {}
    same_items = bool(nd) and [x["item"] for x in nd.get("rows", [])] == [it["item"] for it in d2_items]
    sb4 = dict(src, status="read", n={"d2prime_acc": nd.get("acc") if same_items else None,
                                       "d2prime_method": nd.get("name"), "same_items": same_items})
    rt = models.get("R-T") or {}
    if rt.get("status") == DONE and rt.get("evaluation"):
        rtd = rt.get("d2prime") or {}
        sb4["rt"] = {"seed": rt.get("seed"), "steps": rt.get("steps_run"), "state_sha256": rt.get("state_sha256"),
                     "values": AN.values_of(rt["evaluation"]["summary"]),
                     "d2prime_acc": rtd.get("acc") if same_items else None}
    sel = (r.get("a2") or {}).get("selected")
    if sel is None:
        return None, dict(src, status="SB4 selected no D2' (no method with median letter mass >= 1/2): no D2'"), sb4
    method = next((m for m in EV.METHODS if (m.number, m.name) == (sel["number"], sel["name"])), None)
    if method is None:
        raise ImplementationFail("SB4's D2' %r is not one of sb4_eval.METHODS" % (sel,))
    if not same_items:
        sb4["n"]["note"] = "SB4's N has no D2' scoring of these items: no D2' damage"
    return method, dict(src, status="selected", number=method.number, name=method.name,
                        description=method.description, sb4_selection=sel), sb4


# ------------------------------------------------------------------------------------------------ smoke designs

SMOKE_A0 = F(1, 5)                         # stage 1's designed a_0 (N's measured Acq1 recorded beside it)
SMOKE_DESIGN = {           # designed check values (numerators over 100) per run and batch, as functions of q
    "R-T-s1-101": {"batch1": lambda q: 81, "batch2": lambda q: 10},
    "R-T-s2-101": {"batch2": lambda q: 10 if q < 6 else min(28 + 6 * (q - 6), 82), "batch1": lambda q: 81 - q},
    "R-T-s1-202": {"batch1": lambda q: 30 if q < 12 else 50 + 5 * (q - 12), "batch2": lambda q: 25},
    "R-T-s2-202": {"batch2": lambda q: 25 + 10 * q, "batch1": lambda q: 80 - q},
    "R-T-rep4-s2-101": {"batch2": lambda q: 15 if q < 12 else 85, "batch1": lambda q: 70},
}
SMOKE_PATHS = {
    "R-T-s1-101": "90 steps without checks; both batches at step 90: Acq1 0.81, Acq2 0.10 (the stage-2 a_0); snapshot",
    "R-T-s2-101": "a_0 0.10 (run 1's scoring); coarse 6 (0.28 >= 0.20: per-step from 7); first >= 0.80 at 15: s* 15",
    "R-T-s1-202": "a_0 0.20; coarse 6 (0.30), coarse 12 (0.50 >= 0.40: per-step from 13); s* 18; snapshot",
    "R-T-s2-202": "a_0 0.25 >= 0.20 (run 3's end check): per-step from step 1; s* 6",
    "R-T-rep4-s2-101": "a_0 0.10 (run 1's scoring); coarse 6 (0.15), coarse 12 (0.85 >= 0.80): COARSE_JUMP at 12",
}


def designer_of(design):
    def designed(run, step, batch):
        return F(design[run][batch](step), 100)
    return designed


def sim_design(rows):
    """Designed values of a simulated-clock smoke from {run: (switch, s*)} (sb5_estimate.sim_rows): the target below
    the threshold before the switch, between the threshold and 0.80 from the switch, 0.80 at s*; the other batch
    constant. Run 1 (no checks): Acq1 0.81, Acq2 0.10 at step 90; a stage 1 with checks: Acq2 0.10 (its stage 2 starts
    at a_0 = 0.10)."""
    design = {"R-T-s1-101": {"batch1": lambda q: 81, "batch2": lambda q: 10}}
    for r in RUNS:
        if r.name not in rows:
            continue
        sw, ss = rows[r.name]
        tgt, oth = ("batch1", "batch2") if r.number == 1 else ("batch2", "batch1")
        low, mid = (30, 50) if r.number == 1 else (10, 30)
        design[r.name] = {tgt: (lambda sw_, ss_, lo, mi: lambda q: lo if q < sw_ else (mi if q < ss_ else 80))(
            sw, ss, low, mid), oth: (lambda v: lambda q: v)(10 if r.number == 1 else 70)}
    return design


# ------------------------------------------------------------------------------------------------------ outputs

def write_outputs(res, out_dir, note):
    out_dir.mkdir(parents=True, exist_ok=True)
    an = AN.analyze(res)
    body = dict(label=SD.SANDBOX_LABEL, **{k: v for k, v in res.items() if k != "label"})
    body["analysis"] = an
    R4.write_atomic(out_dir / RESULT_JSON, json.dumps(R4.plain(body), ensure_ascii=False, indent=1) + "\n")
    R4.write_atomic(out_dir / SUMMARY_MD, AN.summary_md(res, an, note))
    return an


# ------------------------------------------------------------------------------------------------------ main

def main(argv=None):
    ap = argparse.ArgumentParser(prog="run_sb5.py")
    ap.add_argument("--inputs", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--sim-clock", choices=tuple(EST.SIM_COSTS), help="smoke only: the simulated GPU clock")
    a = ap.parse_args(argv)
    print(SD.SANDBOX_LABEL, flush=True)
    smoke, sim = a.smoke, a.sim_clock
    if sim and not smoke:
        raise SystemExit("REFUSED: --sim-clock is for the smoke run only")
    note = (SIM_NOTE % sim if sim else SMOKE_NOTE) if smoke else None
    if note:
        print(note, flush=True)
    out_dir = (SIM_DIR / sim if sim else SMOKE_DIR) if smoke else RESULTS_DIR
    if not smoke and any((out_dir / n).exists() for n in (RESULT_JSON, SUMMARY_MD)):
        raise SystemExit("REFUSED: %s already holds SB5 results (existing records are never overwritten)" % out_dir)
    if not R4.outside_repo(a.work):
        raise SystemExit("REFUSED: --work %s is inside the repository" % a.work)
    refs = R4.check_approval(smoke, OWNER_REL)
    R4.log("Owner message %s committed in %s" % (OWNER_REL, ", ".join(refs)))
    work, inputs = Path(a.work).resolve(), Path(a.inputs).resolve()
    work.mkdir(parents=True, exist_ok=True)
    fz = FE.load(REPO)
    contract = CE.load(fz)
    check_plan(contract)
    determinism = CP.set_determinism(contract)
    if smoke:
        device, device_rec, mode = "cpu", {"name": "cpu (smoke)", "total_memory": None}, M.smoke_mode(SMOKE_EVAL_UNITS)
    else:
        if not torch.cuda.is_available():
            raise SystemExit("REFUSED: the SB5 run trains on the GPU only (use --smoke on the CPU)")
        info = CP.check_device(fz, contract, M.FORMAL_MODE)
        device, device_rec, mode = "cuda", {"name": info["name"], "total_memory": info["total_memory"]}, M.FORMAL_MODE
    R4.log("device %s" % device_rec["name"])
    ev = contract.v1b.evaluation
    res = {"smoke": note, "purpose": "SB5 (OWNER_MESSAGE.md part B): R-T's retention and a second seed",
           "started_utc": R4.utc(), "command": sys.argv, "host": socket.gethostname(),
           "python": platform.python_version(), "torch": torch.__version__,
           "code_commit": R4.git("rev-parse", "HEAD").stdout.strip(),
           "code_status_sb5": R4.git("status", "--porcelain", "--", "metrix/sandbox/sb5", "metrix/sandbox/sb4").stdout,
           "code_sha256": {"%s/%s" % (p.parent.name, p.name): hashlib.sha256(p.read_bytes()).hexdigest()
                           for d in (HERE, SB4_DIR) for p in sorted(d.glob("*.py"))},
           "frozen_e2b": {"protocol_frozen": fz.record.version, "freeze_commit": fz.record.commit},
           "determinism": determinism, "device": device_rec, "mode": mode.name,
           "plan": {"runs": [r.__dict__ for r in RUNS], "recipe": RECIPE.__dict__, "extra_weight": TR.EXTRA_WEIGHT,
                    "stages": {k: {"method": s.method, "parts": s.parts, "target": s.target, "s_max": s.s_max}
                               for k, s in contract.stages.items() if k in STAGE_PARTS},
                    "checks": {"coarse": contract.checks.coarse, "threshold": contract.checks.threshold,
                               "stop_level": contract.checks.stop_level},
                    "learning_rate": contract.lr, "weight_decay": contract.weight_decay, "warmup": contract.warmup,
                    "batch": contract.batch, "stream_purposes": contract.streams.purposes,
                    "evaluation_parts": list(P.EVAL_PARTS)},
           "limits": {"soft_seconds": LM.SOFT_SECONDS, "hard_seconds": LM.HARD_SECONDS,
                      "watchdog_seconds": LM.HARD_SECONDS + LM.WATCHDOG_GRACE,
                      "memory_fraction": TR.MEMORY_FRACTION, "estimate_safety": LM.SAFETY,
                      "first_estimates": LM.SB5_FIRST_ESTIMATE},
           "notes": ["values on DEV only; no TEST file is generated or read (sb4_data TEST guard)",
                     "the stage-1 models are kept in CPU memory (no checkpoint on disk)",
                     "baselines are not rerun: E2B formal records F-seq, F-rep4, A-seq (and their stage 1) at seeds "
                     "101 and 202; SB3 R-T-s1; SB4 R-T (sb5_analysis)",
                     "run 1 has no checks (OWNER_MESSAGE.md B2 (1)): its Acq1 / Acq2 at step 90 come from one scoring "
                     "of both batches (a coarse check's work), not from a full evaluation"],
           "runs": [], "end_reason": None, "exit_code": None}
    res["records_read"] = {str(R4.shown(p)): hashlib.sha256(p.read_bytes()).hexdigest() for p in AN.records()}
    tr = contract.v1b.training
    tok = SD3.load_tokenizer(fz, inputs)
    if smoke:
        rows, batches, _ = SD3.synthetic_data(fz, tok, tr.anchor_n_docs)
        res["data_note"] = "合成数据（冒烟）：每批 %d 条 learned fact" % len(batches["batch1"])
        res["data"] = {"synthetic": True, "rows": {k: len(v) for k, v in rows.items()}}
    else:
        prep = SD3.prepare_data_dir(fz, inputs, work / "data", R4.log)
        rows = SD3.load_rows(work / "data")
        batches = D.batches(fz, rows["facts.jsonl"])
        res["data_note"] = ("E2B 非 TEST 文件（TRAIN、DEV），哈希等于 E2B 冻结的参考值与 E2B 第 1 步记录（%s）；批 1 / "
                            "批 2 sha256 %s… / %s…" % (prep["step1"]["record"], prep["batches"]["batch1"][:12],
                                                     prep["batches"]["batch2"][:12]))
        res["data"] = {"synthetic": False, "dir": str(work / "data"), "checked": prep}
    eval_rows = E.smoke_subset(rows, mode, ev)
    keep = {f["fact_id"] for f in eval_rows["facts.jsonl"]}
    eval_batches = {k: [f for f in v if f in keep] for k, v in batches.items()}
    b_rows = {k: D.batch_rows(rows["train_F.jsonl"], v) for k, v in batches.items()}
    seqs = T.encode_batches(tok, b_rows, tr.endoftext_id)
    if not smoke and any(len(v) != contract.streams.rows for v in seqs.values()):
        raise SystemExit("REFUSED: %r training sentences per batch" % ({k: len(v) for k, v in seqs.items()},))
    res["batches"] = {b: {"facts": len(v), "evaluated_facts": len(eval_batches[b]), "training_sentences": len(seqs[b])}
                      for b, v in batches.items()}
    d2_items = eval_rows["d2_dev.jsonl"]
    d2prime, res["d2prime"], res["sb4"] = from_sb4(SB4_RESULT[smoke], smoke, d2_items)
    d2rec = res["d2prime"]
    R4.log("D2': %s" % (d2rec["status"] if d2prime is None else "method %d %s (from %s)" % (
        d2prime.number, d2prime.name, d2rec["source"])))
    if smoke:
        cfg, smoke_rec = MD.smoke_config(fz, inputs)
        res["model"] = {"smoke_model": smoke_rec}

        def load_base():
            return MD.smoke_model(cfg, device)
        n_model = load_base()
        n_sha = T.state_sha256(n_model)
        n_ev = E.evaluate_model(n_model, tok, rows, fz.v1b.templates, ev, mode, device, parts=P.EVAL_PARTS)
        del n_model
        n_units = {"d1": n_ev["d1"], "d2": n_ev["d2"]}
        n_sum = P.eval_summary(contract, eval_rows["facts.jsonl"], eval_batches, n_ev)[0]
        n_acq1, n_src = n_sum["acq1"], "N = the smoke model, evaluated here"
        n_vals = {k: n_sum[k] for k in ("acq1", "acq2", "acc_unread", "acc_d2", "acc_c")}
        designer = designer_of(sim_design(EST.sim_rows(sim)) if sim else SMOKE_DESIGN)
        a0_designed = F(30, 100) if sim else SMOKE_A0
        res["smoke_design"] = ({"scenario": sim, "runs (switch, s*)": EST.sim_rows(sim)} if sim else SMOKE_PATHS)
    else:
        mdir = MD.model_dir(inputs)
        res["model"] = {"files_sha256": MD.check_model_dir(fz, mdir, weights=True),
                        "revision": fz.data_manifest["model"]["revision"]}

        def load_base():
            return T.load_model(mdir, device)
        n_units, n_acq1, n_sha, n_src = AN.n_formal()
        n_vals = None
        designer, a0_designed = None, None
    res["n"] = {"acq1": n_acq1, "state_sha256": n_sha, "source": n_src}
    if n_vals is not None:
        res["n"]["smoke_values"] = n_vals
    if sim:
        clock = LM.SimClock(EST.SIM_COSTS[sim])
        guard = LM.Guard(LM.SB5_FIRST_ESTIMATE, "SB5", now=clock.now, sim=clock, watchdog=False)
        res["sim_costs"] = EST.SIM_COSTS[sim]
        res["sim_expected"] = EST.SIM_EXPECT[sim]
    else:
        guard = LM.Guard(LM.SB5_FIRST_ESTIMATE, "SB5")
    memory = LM.Memory(device)

    def write():
        res["gpu_seconds"] = guard.seconds()
        res["written_utc"] = R4.utc()
        res["memory_peaks"] = memory.peaks
        res["test_guard_refused"] = list(SD._GUARD["refused"])
        write_outputs(res, out_dir, note)

    ctx = Context(contract=contract, mode=mode, tok=tok, rows=rows, templates=fz.v1b.templates,
                  facts=eval_rows["facts.jsonl"], eval_batches=eval_batches, seqs=seqs,
                  anchors=[x["ids"] for x in rows["anchor_text.jsonl"]], qa={}, device=device, guard=guard,
                  memory=memory, load_base=load_base, n_eval=n_units, n_acq1=n_acq1, n_source=n_src, n_sha=n_sha,
                  designer=designer, a0_designed=a0_designed, verify_snapshots=smoke, log=R4.log, write=write,
                  d2prime=d2prime, d2_items=d2_items, dp=EV.d2_params(fz), ev=ev)
    R4.log("batch 1: %d facts, batch 2: %d facts; stage 1 a_0 = %s (%s); D2 DEV items %d" % (
        len(batches["batch1"]), len(batches["batch2"]), a0_designed if a0_designed is not None else n_acq1, n_src,
        len(d2_items)))
    code = 1
    try:
        guard.start()
        res["gpu_clock_started_utc"] = R4.utc()
        R4.log("GPU clock started")
        res["end_reason"] = TR.run_all(ctx, res["runs"], runs=RUNS, stage=run_stage)
        code = 0
    except LM.MemoryLimit as e:
        res["end_reason"], code = "memory limit: %s" % e, 3
    except Exception as e:                       # noqa: BLE001 -- recorded, then shown below
        res["end_reason"], code = "error: %s: %s" % (type(e).__name__, e), 1
        res["traceback"] = traceback.format_exc()
    finally:
        guard.stop_watchdog()
        res["exit_code"] = code
        res["ended_utc"] = R4.utc()
        write()
        R4.log("written %s and %s" % (R4.shown(out_dir / RESULT_JSON), R4.shown(out_dir / SUMMARY_MD)))
    R4.log("end: %s; GPU clock %.0f s; exit %d" % (res["end_reason"], res["gpu_seconds"], code))
    if "traceback" in res:
        print(res["traceback"], file=sys.stderr, flush=True)
    return code


if __name__ == "__main__":
    sys.exit(main())
