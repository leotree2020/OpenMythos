"""SANDBOX：不是证据

SB6 (metrix/sandbox/sb6/OWNER_MESSAGE.md parts A, B, C1; Owner approval 2026-12-10): the review materials and DIET
stage 1. One run, GPU time <= 60 minutes, three units in this order (UNITS):
  1. generation   N (the base model, loaded fresh; its state_sha256 checked against E2B's N record) generates the
                  review materials (sb6_data: 300 GSM8K train questions after SB4's 200, 300 Dolly instructions;
                  chat template, thinking off, greedy, at most 512 new tokens, batches of 32, as SB4); the plain-text
                  pool is anchor_text.jsonl (A / R-T's documents). The materials file goes to <work>/sb6_materials.json
                  (outside the repository); its sha256, per-pool sha256 and statistics go into sb6_result.json;
  2. DIET-s1-101  DIET stage 1 (sb6_train) from N, seed 101, E2B's frozen check and stop rule (coarse every 6
                  steps, per step after Acq1 >= 0.40, the first >= 0.80 stops, S_max 160; a_0 = N's Acq1 of E2B's N
                  record);
  3. DIET-s1-202  the same, seed 202.
Each stage-1 model at its stop (REACHED: s*; COARSE_JUMP: that coarse step; NEVER: step 160) is saved outside the
repository (OWNER_MESSAGE_PATCH.md item 3: <work>/stage1/DIET-s1-<seed>-stepNNN.pt, E2B's train.save_checkpoint:
the float32 state dict, no optimizer state, never overwritten; then the file's sha256 is computed; both are timed
operations under the time rules) and its path, file sha256, state_sha256 and bytes go into for_sb7 (SB7 loads it and
checks both hashes); then it is measured (measure):
E2B's full DEV evaluation (evaluate.evaluate_model, pipeline.EVAL_PARTS; damage against N's DEV units of E2B's N
record), D2' (method 4 plain, sb4_eval.score_method on the 700 D2 DEV items), GSM8K (SB4's 200 train rows) and IFEval
(SB4's 150 prompts, the official checker), both generated as in SB4 (sb4_eval, run_sb4.part_generation). The
end-point Acq1 / Acq2 and the Score of every scored fact (E2B's end-point check; at NEVER one scoring of both batches
at step 160) are recorded for SB7, which scores the loaded stage-1 model (or, without the file, replays stage 1
without checks to the same step) and compares (C2).
N's reference values (OWNER_MESSAGE.md D1: D2' 0.5757, GSM8K 0.845, IFEval loose 0.660) are SB4's N
(metrix/sandbox/sb4/results/sb4_result.json, read only; checked: SB4 selected D2' = method 4, the same D2 items,
GSM8K rows and IFEval keys); they are copied into sb6_result.json (n_reference).

Limits (sb4_limits.Guard with sb6_estimate.FIRST_ESTIMATE; metrix/CLAUDE.md 11 b): the GPU clock starts right before
the first model load; a unit that would start at 55 minutes or later is NOT_RUN (and every unit after it); no
operation (load, generation batch, step, check, save, file sha256, evaluation, D2', generation batch of GSM8K /
IFEval) starts that would
end after 60 minutes by 1.5 x the largest time of its kind so far (the first estimates before that); the unit in
progress is then CUT (what it finished stays in its record) and every later one NOT_RUN; watchdog at 62 minutes
(exit 4); memory above 0.80 of the device: exit 3. The results are written after every unit. DEV and TRAIN-side
sources only; no TEST file is generated or read (sb4_data's TEST guard, installed first).

  python metrix/sandbox/sb6/run_sb6.py --inputs DIR --work DIR                            the A100 run (CUDA only)
  python metrix/sandbox/sb6/run_sb6.py --inputs DIR --work DIR --smoke                    CPU smoke
  python metrix/sandbox/sb6/run_sb6.py --inputs DIR --work DIR --smoke --sim-clock hard   CPU smoke, simulated clock
  python metrix/sandbox/sb6/run_sb6.py --inputs DIR --work DIR --smoke --sim-clock soft   (60-min / 55-min rule)

--inputs: SB3's non-TEST inputs, SB4's new inputs, the Dolly file (sb6_data.py fetch) and qwen_model/ (A100: config +
weights; smoke: config.json only). --work: outside the repository (the A100 run writes E2B's non-TEST data to
<work>/data, the materials to <work>/sb6_materials.json and the two stage-1 models to <work>/stage1/; SB7 reads the
materials and the models from there: the directory is not deleted or moved after SB6). The run refuses to start if
<work>/stage1 already holds a file or (A100) the free disk of <work> is below 2 x 6.88 GB + 1 GB.
Smoke: the random smoke model and SB3's synthetic data; N is measured here (evaluation, D2', GSM8K, IFEval: the smoke
reference); 6 + 6 review items of at most 12 new tokens; SB4's smoke sizes for GSM8K / IFEval; designed check values
(SMOKE_DESIGN; the measured ones kept as *_measured). Outputs (each starts with "SANDBOX：不是证据"):
metrix/sandbox/sb6/results/sb6_result.json and sb6_summary.md (A100; refused if either exists), smoke/,
smoke_timelimit/<hard|soft>/.
Exit: 0 complete or ended by the time rules; 3 memory rule; 4 watchdog; 1 any other stop.
"""
import argparse
import gc
import hashlib
import json
import os
import platform
import shutil
import socket
import sys
import time
import traceback
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
SB4_DIR = HERE.parent / "sb4"
for _p in (HERE, SB4_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import sb6_data as SDD                                  # noqa: E402  (puts sb4, sb3 and metrix/e2b/src on sys.path)
SD = SDD.SD
SD.install_test_guard()                                 # before anything else is read
import run_sb4 as R4                                    # noqa: E402  (shared helpers: approval, git, output, parts)
import sb3_data as SD3                                  # noqa: E402
import sb3_train as TR                                  # noqa: E402
import sb4_eval as EV                                   # noqa: E402
import sb4_limits as LM                                 # noqa: E402
import sb6_analysis as AN                               # noqa: E402
import sb6_estimate as EST                              # noqa: E402
import sb6_train as DT                                  # noqa: E402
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
OWNER_REL = "metrix/sandbox/sb6/OWNER_MESSAGE.md"
RESULTS_DIR, SMOKE_DIR, SIM_DIR = HERE / "results", HERE / "smoke", HERE / "smoke_timelimit"
RESULT_JSON, SUMMARY_MD = "sb6_result.json", "sb6_summary.md"
SB4_RESULT = SB4_DIR / "results" / "sb4_result.json"
SEEDS = (101, 202)
UNITS = ("generation",) + tuple("DIET-s1-%d" % s for s in SEEDS)
STAGE1_DIR = "stage1"                                   # <work>/stage1: the stage-1 models (OWNER_MESSAGE_PATCH.md 3)
CHECKPOINT_BYTES = 6_882_432_207                        # E2B's float32 checkpoint of the model (runs/F-stage1-101.json)
DISK_MARGIN = 10 ** 9
D2PRIME = EV.BY_NAME["plain"]                           # OWNER_MESSAGE.md C1: D2' = method 4 (plain)
SMOKE_EVAL_UNITS = 1000
SMOKE_MATERIALS = {"math": 6, "instruction": 6, "max_new": 12, "batch": 4}
SMOKE_NOTE = "SMOKE — CPU smoke run: random small model, synthetic data, designed check values; not a result"
SIM_NOTE = ("SMOKE — CPU smoke run with a simulated GPU clock (every operation advances it by "
            "sb6_estimate.SIM_COSTS['sb6']['%s']); designed check values; not a result")
DONE, CUT, NOT_RUN, ERROR, MEMORY_STOP = TR.DONE, TR.CUT, TR.NOT_RUN, TR.ERROR, TR.MEMORY_STOP
F = Fraction


class StopRun(Exception):
    """A rule of the message ends the run (SB7: the materials differ from SB6's): every later unit is NOT_RUN."""


def check_plan(contract):
    """sb6_train.check_plan, D2' = method 4 plain, the unit order = the estimate's."""
    DT.check_plan(contract)
    if (D2PRIME.number, D2PRIME.name) != (4, "plain"):
        raise ImplementationFail("D2' is not method 4 plain: %r" % (D2PRIME,))
    if UNITS != EST.ORDER["sb6"]:
        raise ImplementationFail("the unit order differs from sb6_estimate.ORDER")
    return True


# ------------------------------------------------------------------------------------------------ the context

@dataclass
class Context:
    """What every unit shares (SB6 and SB7). The attribute names that sb3_train.acquisition_check and run_sb4's
    part_d2prime / part_generation read are kept."""
    contract: object
    mode: object
    tok: object
    rows: dict
    templates: object
    facts: list
    eval_batches: dict
    seqs: dict
    device: str
    guard: object
    memory: object
    load_base: object
    n_units: dict                 # N's DEV units {"d1", "d2"} (the damage reference)
    n_acq1: Fraction
    n_sha: str
    ev: object
    dp: object
    d2_items: list
    gen: dict                     # GSM8K / IFEval {"rows", "contexts"}
    gen_batch: int
    max_new: int
    checker: object
    materials: dict               # {"math": rows, "instruction": rows, "contexts": {...}, "text": docs, "sources",
                                  #  "generation", "batch", "max_new", "path"}
    d2prime: object = D2PRIME
    designer: object = None
    a0_designed: Fraction = None
    n_verified: bool = False
    review: dict = None           # {"pools", "orders"} once the materials exist
    materials_record: dict = None
    checkpoint_dir: Path = None   # SB6: <work>/stage1
    log: object = R4.log
    write: object = None
    shared: dict = field(default_factory=dict)

    def log_part(self, out, what, t, extra):
        R4.log("%s: %s %.1f s; %s (GPU clock %.0f s)" % (out["name"], what, t["seconds"], extra,
                                                         self.guard.seconds()))


def new_entry(out, name, g):
    out.update({"name": name, "status": None, "end": None, "parts_done": [], "seconds": {}, "memory": {},
                "gpu_seconds_start": g.seconds()})


def close_entry(ctx, out, model_holder):
    out["gpu_seconds_end"] = ctx.guard.seconds()
    out["gpu_seconds"] = out["gpu_seconds_end"] - out["gpu_seconds_start"]
    model_holder.clear()
    gc.collect()
    if torch.device(ctx.device).type == "cuda":
        torch.cuda.empty_cache()


def load_n(ctx, op, out):
    """N loaded fresh; at the first load its state_sha256 is checked against N's record."""
    with op("load", "%s model load" % out["name"]):
        model = ctx.load_base()
        T._sync(ctx.device)
    if not ctx.n_verified:
        with op("verify_n", "%s state_sha256 of the loaded base = N's" % out["name"]):
            sha = T.state_sha256(model)
        if sha != ctx.n_sha:
            raise ImplementationFail("the loaded base model has state_sha256 %s, N's record %s" % (sha, ctx.n_sha))
        ctx.n_verified = True
        out["n_state_sha256_checked"] = sha
    return model


# ------------------------------------------------------------------------------------------------ materials

def generate_pool(ctx, model, out, op, pool):
    """N's answers of one generated pool (sb6_data module docstring), batch by batch (each a timed operation)."""
    mat = ctx.materials
    rows, contexts = mat[pool], mat["contexts"][pool]
    B, new = mat["batch"], mat["max_new"]
    rec = out[pool] = {"items": len(rows), "batches": 0, "seconds": 0.0, "batch_seconds": [], "done": False}
    items = []
    for b in range(0, len(rows), B):
        with op("gen_%s" % pool, "%s: %s batch %d" % (out["name"], pool, b // B + 1)) as t:
            got = EV.generate(model, contexts[b:b + B], ctx.ev, ctx.device, new, B)
        rec["seconds"] += t["seconds"]
        rec["batches"] += 1
        rec["batch_seconds"].append(t["seconds"])
        for row, c, ids in zip(rows[b:b + B], contexts[b:b + B], got):
            text, n_new, stopped, trunc = EV.decode_generation(ctx.tok, ids, ctx.ev, new)
            user = SDD.math_user_text(row) if pool == "math" else SDD.instruction_user_text(row)
            items.append(SDD.generated_item(pool, row, c, user, (ids, text, n_new, stopped, trunc)))
    rec["done"] = True
    rec["truncated"] = sum(1 for x in items if x["truncated"])
    out["parts_done"].append(pool)
    R4.log("%s: %s %d items, %d batches, %.1f s; truncated at %d: %d (GPU clock %.0f s)" % (
        out["name"], pool, len(items), rec["batches"], rec["seconds"], new, rec["truncated"], ctx.guard.seconds()))
    return items


def make_materials(ctx, out, op):
    """Load N, generate both pools, build the materials record (sb6_data.build_materials). Returns (bytes, sha256,
    record); the caller frees nothing (the model is local)."""
    model = load_n(ctx, op, out)
    try:
        items = {p: generate_pool(ctx, model, out, op, p) for p in DT.SELF_POOLS}
    finally:
        del model
        gc.collect()
        if torch.device(ctx.device).type == "cuda":
            torch.cuda.empty_cache()
    mat = ctx.materials
    return SDD.build_materials(items["math"], items["instruction"], mat["text"], mat["sources"], mat["generation"])


def write_materials(path, data):
    tmp = Path(str(path) + ".tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)


def set_review(ctx, rec):
    pools = SDD.review_pools(rec)
    ctx.review = {"pools": pools, "orders": SDD.review_orders(pools)}
    DT.check_review(ctx.review)
    ctx.materials_record = rec


def materials_summary(data, sha, rec, path):
    return {"file": str(path), "sha256": sha, "bytes": len(data), "pool_sha256": SDD.pool_sha256(rec),
            "stats": SDD.material_stats(rec)}


def unit_generation(ctx, out):
    """Unit 1 of SB6 (module docstring)."""
    g = ctx.guard
    new_entry(out, "generation", g)
    op = LM.operation(g, ctx.memory, out["seconds"], out["memory"])
    try:
        torch.manual_seed(SDD.SEED)                     # greedy decoding draws nothing
        data, sha, rec = make_materials(ctx, out, op)
        path = ctx.materials["path"]
        write_materials(path, data)
        out["materials"] = materials_summary(data, sha, rec, path)
        set_review(ctx, rec)
        out["review_orders"] = {p: ctx.review["orders"][p] for p in SDD.POOLS}
        out["status"], out["end"] = DONE, "materials written: %s (sha256 %s)" % (path, sha)
        R4.log("materials: %s, sha256 %s, %d bytes" % (path, sha, len(data)))
    except LM.TimeLimit as e:
        out["status"], out["end"] = CUT, "time limit: %s" % e
        raise
    except LM.MemoryLimit as e:
        out["status"], out["end"] = MEMORY_STOP, "memory limit: %s" % e
        raise
    except Exception as e:
        out["status"], out["end"] = ERROR, "%s: %s" % (type(e).__name__, e)
        raise
    finally:
        close_entry(ctx, out, {})


# ------------------------------------------------------------------------------------------------ measurements

def part_evaluation(ctx, model, out, op):
    """E2B's full DEV evaluation; the summary relative to N's units (ctx.n_units)."""
    with op("evaluation", "%s: full DEV evaluation" % out["name"]) as t:
        ev = E.evaluate_model(model, ctx.tok, ctx.rows, ctx.templates, ctx.ev, ctx.mode, ctx.device,
                              parts=P.EVAL_PARTS)
    summ, _ = P.eval_summary(ctx.contract, ctx.facts, ctx.eval_batches, ev, n=ctx.n_units)
    out["evaluation"] = {"step": out.get("stop_step"), "summary": summ, "units": P.unit_rows(ev),
                         "seconds": t["seconds"]}
    out["parts_done"].append("evaluation")
    ctx.log_part(out, "full DEV evaluation", t, "Acq1 %s, Acq2 %s%s" % (
        summ["acq1"], summ["acq2"], "" if "damage" not in summ else ", D1-diff %.4f" %
        summ["damage"]["D1-diff"]["dnll"]))
    return ev


def measure(ctx, model, out, op):
    """The measurements of a stop model (OWNER_MESSAGE.md C1 / C2): evaluation, D2', GSM8K, IFEval, in this order.
    A time limit in the middle leaves the finished parts (and the GSM8K / IFEval batches done) in `out`."""
    model.eval()
    part_evaluation(ctx, model, out, op)
    R4.part_d2prime(ctx, model, out, op)
    R4.part_generation(ctx, model, out, op, "gsm8k")
    R4.part_generation(ctx, model, out, op, "ifeval")


# ------------------------------------------------------------------------------------------------ checks

def check_handler(ctx, spec, op, out):
    """The on_event of a DIET stage with checks: each check scored by sb3_train.acquisition_check (E2B's
    pipeline.check_groups), timed; the stop event does nothing (the measurements follow the stage)."""
    g = ctx.guard

    def on_event(event):
        s = event["step"]
        if event["kind"] == "check":
            kind = event["check_kind"]
            with op("check_%s" % kind, "%s %s check at step %d" % (out["name"], kind, s)) as t:
                rec = TR.acquisition_check(ctx, spec, event)
            rec["check_seconds"] = t["seconds"]
            rec["gpu_seconds"] = g.seconds()
            for k in ("real_seconds", "memory"):
                if k in t:
                    rec[k] = t[k]
            ctx.log("%s step %d %s check: %s (%.2f s; GPU clock %.0f s)" % (
                out["name"], s, kind, ", ".join("%s %s" % (k, rec[k]) for k in ("acq1", "acq2") if k in rec),
                t["seconds"], g.seconds()))
            out["checks"].append(dict(TR.public_check(rec), step=s))
            return rec
        if event["kind"] == "stop":
            return {}
        raise ImplementationFail("%s: unexpected event %r" % (out["name"], event["kind"]))
    return on_event


def score_both(ctx, spec, model, step, op, out, kind="check_end"):
    """One scoring of both batches at `step` (a coarse check's work, E2B protocol 6.1): the end point of a stage
    without a check stop (NEVER) and SB7's replay check. The gradients are released first (as train_stage's event
    guard)."""
    T.release_gradients(T.trainable_parameters(model), ctx.device)
    model.eval()
    event = {"check_kind": T.COARSE, "model": model, "step": step, "kind": "check", "spec": spec}
    with torch.no_grad():
        with op(kind, "%s scoring of both batches at step %d" % (out["name"], step)) as t:
            rec = TR.acquisition_check(ctx, spec, event)
    rec["check_seconds"] = t["seconds"]
    return rec


def end_record(rec, step, kind, composed_of):
    """The stored end-point check: Acq1, Acq2 (designed in the smoke; *_measured beside them), the Score of every
    scored fact (always measured)."""
    out = {"step": step, "check_kind": kind, "composed_of": list(composed_of),
           "scores": {f: v for f, v in sorted(rec["scores"].items())}}
    for k in ("acq1", "acq2", "acq1_measured", "acq2_measured"):
        if k in rec:
            out[k] = rec[k]
    if "acq1" not in out or "acq2" not in out:
        raise ImplementationFail("an end-point check without both batches")
    return out


def measured_values(endrec):
    """(acq1, acq2) as measured (the smoke's designed values set aside)."""
    return (endrec.get("acq1_measured", endrec["acq1"]), endrec.get("acq2_measured", endrec["acq2"]))


def outcome_text(res, spec):
    if res["outcome"] == T.REACHED:
        return "REACHED: s* = %d (finer checks from step %d)" % (res["s_star"],
                                                                res["switch_step"] + DT.FINE[spec.number])
    if res["outcome"] == T.COARSE_JUMP:
        return "COARSE_JUMP: the coarse check of step %d had a >= 4/5 (stop there)" % res["stop_step"]
    return "NEVER: S_max %d without a check with a >= 4/5 (measured at step %d)" % (spec.steps, res["stop_step"])


def stage_end(ctx, spec, model, res, op, out):
    """The end-point record of a stage with checks: E2B's end-point check (REACHED, COARSE_JUMP) or one scoring of
    both batches at S_max (NEVER)."""
    if res["outcome"] == T.NEVER:
        rec = score_both(ctx, spec, model, res["stop_step"], op, out)
        return end_record(rec, res["stop_step"], "both-batch scoring at S_max (NEVER)", [T.COARSE])
    ec = P.end_check_of(spec.run, res["checks"], res["outcome"])
    return end_record(ec, ec["step"], ec["check_kind"] if res["outcome"] == T.REACHED else "coarse check",
                      ec["composed_of"])


def stage_fields(res):
    return {k: res[k] for k in ("outcome", "s_star", "stop_step", "switch_step", "fact_tokens", "text_tokens",
                                "self_tokens", "answer_tokens", "wall_seconds", "trainable", "steps_run")}


def train_with_checks(ctx, spec, model, a0, rule, op, out, progress, log_key="log"):
    """One DIET stage with checks on `model` (in place); the stage's fields, end-point record and stop value go into
    `out`. Returns the stage result."""
    res = DT.train_stage_diet(model, ctx.seqs, spec, ctx.contract, ctx.mode, ctx.device, a0,
                              check_handler(ctx, spec, op, out), review=ctx.review, rule=rule, op=op,
                              log_fn=lambda e: out[log_key].append(e), streams_n=len(ctx.seqs["batch1"]),
                              progress=progress)
    out.update(stage_fields(res))
    out["step_seconds"] = TR.step_stats(res["log"])
    out["end_check"] = stage_end(ctx, spec, model, res, op, out)
    out["stop_value"] = out["end_check"][TR.TARGET_KEY[spec.target]]
    out["end_detail"] = outcome_text(res, spec)
    return res


def a0_stage1(ctx):
    if ctx.a0_designed is not None:
        return ctx.a0_designed, "designed (smoke); N's measured Acq1 %s" % ctx.n_acq1
    return ctx.n_acq1, "N's Acq1 (E2B's N DEV record)"


# ------------------------------------------------------------------------------------------------ one seed

def unit_seed(ctx, out, seed):
    """Units 2 and 3 of SB6 (module docstring)."""
    c, g = ctx.contract, ctx.guard
    name = "DIET-s1-%d" % seed
    new_entry(out, name, g)
    if ctx.review is None:
        out["status"], out["end"] = NOT_RUN, "no review materials (the generation unit did not finish)"
        return
    spec = DT.stage_spec(c, 1, seed, run=name)
    a0, a0_from = a0_stage1(ctx)
    out.update({"seed": seed, "number": 1, "stage": spec.stage, "parts": [list(p) for p in spec.parts],
                "learning_rate": spec.learning_rate, "weight_decay": spec.weight_decay, "warmup_steps": c.warmup,
                "s_max": spec.steps, "target": spec.target, "rule": rule_record(DT.check_rule(c, 1)),
                "review_per_step": dict(SDD.PER_STEP), "extra_weight": DT.EXTRA_WEIGHT,
                "start": {"from": "N", "a0": a0, "a0_from": a0_from}, "checks": [], "log": [], "outcome": None,
                "steps_run": 0, "s_star": None, "stop_step": None, "switch_step": None, "end_check": None,
                "checkpoint": None, "evaluation": None, "d2prime": None})
    op = LM.operation(g, ctx.memory, out["seconds"], out["memory"])
    holder, progress = {}, {}
    try:
        torch.manual_seed(seed)                         # nothing in the training draws from it (E2B's streams)
        holder["model"] = load_n(ctx, op, out)
        train_with_checks(ctx, spec, holder["model"], a0, DT.check_rule(c, 1), op, out, progress)
        out["parts_done"].append("train")
        ctx.log("%s: %s; end point step %d: Acq1 %s, Acq2 %s" % (name, out["end_detail"], out["stop_step"],
                                                                 out["end_check"]["acq1"], out["end_check"]["acq2"]))
        out["checkpoint"] = save_stage1(ctx, holder["model"], name, out["stop_step"], op, out)
        out["parts_done"].append("save")
        measure(ctx, holder["model"], out, op)
        out["status"], out["end"] = DONE, "%s; measured at step %d" % (out["end_detail"], out["stop_step"])
    except LM.TimeLimit as e:
        out["status"], out["end"] = CUT, "time limit: %s" % e
        if "train" not in out["parts_done"]:
            TR.keep_progress(out, progress)
        raise
    except LM.MemoryLimit as e:
        out["status"], out["end"] = MEMORY_STOP, "memory limit: %s" % e
        raise
    except Exception as e:
        out["status"], out["end"] = ERROR, "%s: %s" % (type(e).__name__, e)
        raise
    finally:
        close_entry(ctx, out, holder)


def file_sha256(path, chunk=1 << 24):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(chunk), b""):
            h.update(b)
    return h.hexdigest()


def save_stage1(ctx, model, run, step, op, out):
    """OWNER_MESSAGE_PATCH.md item 3: the stage-1 model at its stop saved to <work>/stage1 (E2B's
    train.save_checkpoint: the float32 state dict, no optimizer state, written to a temporary file and renamed, never
    overwritten; its state_sha256 computed), then the file's sha256 (read back). Both are timed operations (the
    60-minute rule counts them). Returns the record for SB7."""
    with op("save", "%s: save the stage-1 model at step %d" % (out["name"], step)) as t:
        ck = T.save_checkpoint(model, run, step, ctx.checkpoint_dir)
        T._sync(ctx.device)
    with op("hash_file", "%s: sha256 of %s" % (out["name"], ck["path"])) as th:
        sha = file_sha256(ck["path"])
    rec = {"path": ck["path"], "sha256": sha, "state_sha256": ck["state_sha256"], "bytes": ck["bytes"],
           "step": step, "save_seconds": t["seconds"], "hash_seconds": th["seconds"]}
    ctx.log("%s: stage-1 model saved: %s (%d bytes, sha256 %s, state_sha256 %s; %.1f s + %.1f s)" % (
        out["name"], ck["path"], ck["bytes"], sha, ck["state_sha256"], t["seconds"], th["seconds"]))
    return rec


def check_stage1_dir(work, smoke):
    """Before the run: <work>/stage1 holds no file (checkpoints are never overwritten) and, on the A100, the free
    disk of <work> holds the two stage-1 models (2 x 6.88 GB) + 1 GB. Returns the record."""
    d = Path(work) / STAGE1_DIR
    if d.exists() and any(d.iterdir()):
        raise SystemExit("REFUSED: %s already holds files (the stage-1 models are never overwritten; use a new "
                         "--work)" % d)
    free = shutil.disk_usage(work).free
    need = None if smoke else len(SEEDS) * CHECKPOINT_BYTES + DISK_MARGIN
    if need is not None and free < need:
        raise SystemExit("REFUSED: %s has %d bytes free; the two stage-1 models need %d (2 x %d + %d)" % (
            work, free, need, CHECKPOINT_BYTES, DISK_MARGIN))
    return {"dir": str(d), "free_bytes": free, "needed_bytes": need,
            "note": "smoke: the smoke model's files are small; not checked" if smoke else
            "2 x E2B's checkpoint bytes + 1 GB"}


def rule_record(rule):
    return {"coarse": rule.coarse, "fine": rule.fine, "threshold": rule.threshold, "stop_level": rule.stop_level}


def run_units(ctx, units_out, units):
    """The units in order (name, function(ctx, out)); each unit's entry is appended before it starts and the results
    are written after every unit. The 55-minute rule before each unit; a time limit or a StopRun ends the run (every
    later unit NOT_RUN). Returns the end reason; raises MemoryLimit or any other error (the entries stay)."""
    stopped = None
    for name, fn in units:
        out = {"name": name}
        units_out.append(out)
        if stopped is None and not ctx.guard.may_start_run():
            stopped = "GPU clock %.0f s >= %d s before %s: no new unit" % (ctx.guard.seconds(), ctx.guard.soft, name)
        if stopped is not None:
            out["status"], out["end"] = NOT_RUN, stopped
        else:
            R4.log("unit %s (GPU clock %.0f s)" % (name, ctx.guard.seconds()))
            try:
                fn(ctx, out)
            except LM.TimeLimit as e:
                stopped = "time limit during %s: %s" % (name, e)
                R4.log(stopped)
            except StopRun as e:
                stopped = str(e)
                R4.log(stopped)
            R4.log("%s: %s; %s; GPU %.0f s (clock %.0f s)" % (name, out.get("status"), out.get("end"),
                                                              out.get("gpu_seconds", 0.0), ctx.guard.seconds()))
        if ctx.write is not None:
            ctx.write()
    return stopped or "complete: %d units" % len(units)


# ------------------------------------------------------------------------------------------------ N's reference

MESSAGE_N = {"d2prime": "0.5757", "gsm8k": "0.845", "ifeval_loose": "0.660"}     # OWNER_MESSAGE.md D1


def n_reference_sb4(path, d2_items, g_rows, i_rows):
    """N's D2' / GSM8K / IFEval of SB4 (read only; module docstring), checked to be the same items and method, and
    compared with the values of the message (rounded as written there)."""
    r = json.loads(path.read_text(encoding="utf-8"))
    if r.get("smoke") or r.get("label") != SD.SANDBOX_LABEL:
        raise SystemExit("REFUSED: %s is not SB4's A100 result" % R4.shown(path))
    sel = (r.get("a2") or {}).get("selected") or {}
    n = next((m for m in r.get("models", []) if m.get("name") == "N"), None)
    if n is None or n.get("status") != DONE or (sel.get("number"), sel.get("name")) != (D2PRIME.number, D2PRIME.name):
        raise SystemExit("REFUSED: SB4's N is not complete or SB4's D2' is not method 4 plain")
    nd = n["d2prime"]
    if (nd["number"], nd["name"]) != (D2PRIME.number, D2PRIME.name) or \
            [x["item"] for x in nd["rows"]] != [it["item"] for it in d2_items]:
        raise SystemExit("REFUSED: SB4's N D2' is not method 4 on these D2 DEV items")
    if [x["row"] for x in n["gsm8k"]["rows"]] != [x["row"] for x in g_rows] or \
            [x["key"] for x in n["ifeval"]["rows"]] != [x["key"] for x in i_rows]:
        raise SystemExit("REFUSED: SB4's N GSM8K rows / IFEval keys are not SB4's samples")
    out = n_reference_rows(nd["rows"], n["gsm8k"]["rows"], n["ifeval"]["rows"])
    out.update(source=str(R4.shown(path)), sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
               sb4_code_commit=r.get("code_commit"))
    out["message_values"] = {k: {"message": v, "sb4": out[k]["acc"], "sb4_rounded": "%.*f" % (
        len(v.split(".")[1]), float(out[k]["acc"])), "equal": "%.*f" % (len(v.split(".")[1]), float(out[k]["acc"]))
        == v} for k, v in MESSAGE_N.items()}
    return out


def n_reference_rows(d2rows, grows, irows):
    acc = lambda xs, k: Fraction(sum(1 for x in xs if x[k]), len(xs))      # noqa: E731
    return {"d2prime": {"number": D2PRIME.number, "name": D2PRIME.name, "acc": acc(d2rows, "correct"),
                        "rows": [{"item": x["item"], "correct": bool(x["correct"])} for x in d2rows]},
            "gsm8k": {"acc": acc(grows, "correct"), "rows": [{"row": x["row"], "correct": bool(x["correct"])}
                                                             for x in grows]},
            "ifeval_loose": {"acc": acc(irows, "loose")},
            "ifeval": {"strict": acc(irows, "strict"), "loose": acc(irows, "loose"),
                       "rows": [{"key": x["key"], "strict": bool(x["strict"]), "loose": bool(x["loose"])}
                                for x in irows]}}


def n_reference_smoke(ctx):
    """Smoke: N = the smoke model, measured here before the clock starts (evaluation, D2', GSM8K, IFEval)."""
    out = {"name": "N (smoke reference)", "parts_done": [], "seconds": {}, "memory": {}}
    model = ctx.load_base()
    op = LM.operation(LM.Guard(EST.FIRST_ESTIMATE, "SB6-N", watchdog=False), ctx.memory, out["seconds"],
                      out["memory"])
    ev = None
    with op("evaluation", "N (smoke): full DEV evaluation") as t:
        ev = E.evaluate_model(model, ctx.tok, ctx.rows, ctx.templates, ctx.ev, ctx.mode, ctx.device,
                              parts=P.EVAL_PARTS)
    ctx.n_units = {"d1": ev["d1"], "d2": ev["d2"]}
    summ, _ = P.eval_summary(ctx.contract, ctx.facts, ctx.eval_batches, ev)
    R4.part_d2prime(ctx, model, out, op)
    R4.part_generation(ctx, model, out, op, "gsm8k")
    R4.part_generation(ctx, model, out, op, "ifeval")
    ref = n_reference_rows(out["d2prime"]["rows"], out["gsm8k"]["rows"], out["ifeval"]["rows"])
    units = P.unit_rows(ev)
    ref.update(source="the smoke model, measured by this smoke run", summary=summ, seconds=t["seconds"],
               units={"scores": units["scores"], "d1": units["d1"], "d2": units["d2"]})
    del model
    gc.collect()
    return ref


# ------------------------------------------------------------------------------------------------ smoke designs

SMOKE_A0 = F(1, 5)
SMOKE_DESIGN = {           # designed check values (numerators over 100) per unit and batch, as functions of q
    "DIET-s1-101": {"batch1": lambda q: 30 if q < 12 else (50 if q == 12 else (60 if q < 15 else 80)),
                    "batch2": lambda q: 10},
    "DIET-s1-202": {"batch1": lambda q: 30 if q < 12 else 85, "batch2": lambda q: 10},
}
SMOKE_PATHS = {
    "DIET-s1-101": "a_0 0.20; coarse 6 (0.30), coarse 12 (0.50 >= 0.40: per step from 13); 13, 14 (0.60); 15 (0.80): "
                   "REACHED s* 15; batch 2 scored at 15 (0.10)",
    "DIET-s1-202": "a_0 0.20; coarse 6 (0.30), coarse 12 (0.85 >= 0.80): COARSE_JUMP at 12",
}


def designer_of(design):
    def designed(run, step, batch):
        return F(design[run][batch](step), 100)
    return designed


def sim_design(rows):
    """Designed values of a simulated-clock smoke from {unit: (switch, s*)} (sb6_estimate.sim_rows): Acq1 0.30
    before the switch, 0.50 from it, 0.80 at s* (s* None: never; NEVER at S_max); batch 2 0.10."""
    design = {}
    for name, (sw, ss) in rows.items():
        design[name] = {"batch1": (lambda sw_, ss_: lambda q: 30 if q < sw_ else (
            80 if ss_ is not None and q >= ss_ else 50))(sw, ss), "batch2": lambda q: 10}
    return design


# ------------------------------------------------------------------------------------------------------ outputs

def write_outputs(res, out_dir, note, intervals=None):
    out_dir.mkdir(parents=True, exist_ok=True)
    an = AN.analyze(res)
    if intervals is not None:
        an["intervals"] = intervals
    body = dict(label=SD.SANDBOX_LABEL, **{k: v for k, v in res.items() if k != "label"})
    body["analysis"] = an
    R4.write_atomic(out_dir / RESULT_JSON, json.dumps(R4.plain(body), ensure_ascii=False, indent=1) + "\n")
    R4.write_atomic(out_dir / SUMMARY_MD, AN.summary_md(res, an, note))
    return an


# ------------------------------------------------------------------------------------------------------ setup

def common_setup(a, owner_rel, label, results_dir, smoke_dir, sim_dir, result_names, sim_note):
    """What SB6 and SB7 share before their units: the checks of the arguments, the Owner message, the frozen files,
    determinism, the device, the data, the generation contexts, the materials sources. Returns (state dict)."""
    print(SD.SANDBOX_LABEL, flush=True)
    smoke, sim = a.smoke, a.sim_clock
    if sim and not smoke:
        raise SystemExit("REFUSED: --sim-clock is for the smoke run only")
    note = (sim_note % sim if sim else SMOKE_NOTE) if smoke else None
    if note:
        print(note, flush=True)
    out_dir = (sim_dir / sim if sim else smoke_dir) if smoke else results_dir
    if not smoke and any((out_dir / n).exists() for n in result_names):
        raise SystemExit("REFUSED: %s already holds %s results (existing records are never overwritten)" % (
            out_dir, label))
    if not R4.outside_repo(a.work):
        raise SystemExit("REFUSED: --work %s is inside the repository" % a.work)
    refs = R4.check_approval(smoke, owner_rel)
    R4.log("Owner message %s committed in %s" % (owner_rel, ", ".join(refs)))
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
            raise SystemExit("REFUSED: the %s run uses the GPU only (use --smoke on the CPU)" % label)
        info = CP.check_device(fz, contract, M.FORMAL_MODE)
        device, device_rec, mode = "cuda", {"name": info["name"], "total_memory": info["total_memory"]}, M.FORMAL_MODE
    R4.log("device %s" % device_rec["name"])
    ev = contract.v1b.evaluation
    new_inputs = SD.check_new_inputs(inputs)
    new_inputs["dolly"] = SDD.check_dolly(inputs)
    checker = SD.load_checker(inputs)
    tr = contract.v1b.training
    tok = SD3.load_tokenizer(fz, inputs)
    if smoke:
        rows, batches, _ = SD3.synthetic_data(fz, tok, tr.anchor_n_docs)
        data_rec = {"synthetic": True, "rows": {k: len(v) for k, v in rows.items()}}
        data_note = "合成数据（冒烟）：每批 %d 条 learned fact；GSM8K、IFEval、Dolly 为真实来源" % len(batches["batch1"])
    else:
        prep = SD3.prepare_data_dir(fz, inputs, work / "data", R4.log)
        rows = SD3.load_rows(work / "data")
        batches = D.batches(fz, rows["facts.jsonl"])
        data_rec = {"synthetic": False, "dir": str(work / "data"), "checked": prep}
        data_note = ("E2B 非 TEST 文件（TRAIN、DEV），哈希等于 E2B 冻结的参考值与 E2B 第 1 步记录（%s）；批 1 / 批 2 "
                     "sha256 %s… / %s…" % (prep["step1"]["record"], prep["batches"]["batch1"][:12],
                                         prep["batches"]["batch2"][:12]))
    eval_rows = E.smoke_subset(rows, mode, ev)
    keep = {f["fact_id"] for f in eval_rows["facts.jsonl"]}
    eval_batches = {k: [f for f in v if f in keep] for k, v in batches.items()}
    b_rows = {k: D.batch_rows(rows["train_F.jsonl"], v) for k, v in batches.items()}
    seqs = T.encode_batches(tok, b_rows, tr.endoftext_id)
    if not smoke and any(len(v) != contract.streams.rows for v in seqs.values()):
        raise SystemExit("REFUSED: %r training sentences per batch" % ({k: len(v) for k, v in seqs.items()},))
    gsm_all, ife_all, dolly = SD.read_gsm8k(inputs), SD.read_ifeval(inputs), SDD.read_dolly(inputs)
    g_rows = SD.gsm8k_sample(gsm_all, R4.SMOKE_GSM8K_N if smoke else SD.GSM8K_N)
    i_rows = SD.ifeval_sample(ife_all, R4.SMOKE_IFEVAL_N if smoke else SD.IFEVAL_N)
    gen = {"gsm8k": {"rows": g_rows, "contexts": [EV.gsm8k_context(tok, r) for r in g_rows]},
           "ifeval": {"rows": i_rows, "contexts": [EV.ifeval_context(tok, r) for r in i_rows]}}
    gen_batch, max_new = (R4.SMOKE_GEN_BATCH, R4.SMOKE_MAX_NEW) if smoke else (EV.GEN_BATCH, EV.MAX_NEW_TOKENS)
    sizes = SMOKE_MATERIALS if smoke else {"math": SDD.MATH_N, "instruction": SDD.INSTRUCTION_N,
                                           "max_new": EV.MAX_NEW_TOKENS, "batch": EV.GEN_BATCH}
    m_rows = SDD.review_math_rows(gsm_all)[:sizes["math"]]
    elig, excluded = SDD.eligible_instructions(dolly, ife_all)
    i_mat = SDD.review_instruction_rows(dolly, ife_all)[:sizes["instruction"]]
    if {r["row"] for r in m_rows} & {r["row"] for r in g_rows}:
        raise ImplementationFail("review math rows overlap the GSM8K evaluation rows")
    text_docs = SDD.text_pool(rows["anchor_text.jsonl"])
    sources = {"gsm8k": {"repo": SD.GSM8K["repo"], "revision": SD.GSM8K["revision"], "file": SD.GSM8K["file"],
                         "sha256": SD.GSM8K["sha256"], "order": "rng_rule(%d, %r)" % (SD.SEED, SD.GSM8K_PURPOSE),
                         "positions": [SDD.MATH_START, SDD.MATH_START + sizes["math"] - 1],
                         "rows": [r["row"] for r in m_rows]},
               "dolly": {"repo": SDD.DOLLY["repo"], "revision": SDD.DOLLY["revision"], "file": SDD.DOLLY["file"],
                         "sha256": SDD.DOLLY["sha256"], "license": SDD.DOLLY["license"],
                         "rule": "context == '' and instruction not in SB4's 150 IFEval prompts; file order; "
                                 "rng_rule(%d, %r); first %d" % (SDD.SEED, SDD.DOLLY_PURPOSE, sizes["instruction"]),
                         "eligible": len(elig), "excluded_as_ifeval": excluded,
                         "indices": [r["index"] for r in i_mat]},
               "text": {"file": "anchor_text.jsonl", "documents": len(text_docs), "synthetic": smoke}}
    generation = {"decoding": "greedy (evaluate.greedy_generate via sb4_eval.generate), float32, left padding, "
                              "key-value cache", "chat_template": "evaluate.chat_prompt (one user turn, no system "
                                                                  "prompt, enable_thinking=False)",
                  "max_new_tokens": sizes["max_new"], "batch": sizes["batch"],
                  "model_revision": fz.data_manifest["model"]["revision"],
                  "math_prompt": "question.strip() + sb4_eval.GSM8K_INSTRUCTION",
                  "instruction_prompt": "the instruction text unchanged"}
    materials = {"math": m_rows, "instruction": i_mat, "text": text_docs, "sources": sources,
                 "generation": generation, "batch": sizes["batch"], "max_new": sizes["max_new"],
                 "contexts": {"math": SDD.contexts(tok, "math", m_rows),
                              "instruction": SDD.contexts(tok, "instruction", i_mat)}}
    return dict(smoke=smoke, sim=sim, note=note, out_dir=out_dir, work=work, inputs=inputs, fz=fz, contract=contract,
                determinism=determinism, device=device, device_rec=device_rec, mode=mode, ev=ev,
                new_inputs=new_inputs, checker=checker, tok=tok, rows=rows, batches=batches, data_rec=data_rec,
                data_note=data_note, eval_rows=eval_rows, eval_batches=eval_batches, seqs=seqs, gen=gen,
                gen_batch=gen_batch, max_new=max_new, materials=materials, sizes=sizes, g_rows=g_rows,
                i_rows=i_rows)


def base_loader(st):
    """(load_base, N's state_sha256, N's Acq1, N's units, source, model record) of the run."""
    fz, device = st["fz"], st["device"]
    if st["smoke"]:
        cfg, smoke_rec = MD.smoke_config(fz, st["inputs"])

        def load_base():
            return MD.smoke_model(cfg, device)
        return load_base, None, None, None, "N = the smoke model (measured here)", {"smoke_model": smoke_rec}
    mdir = MD.model_dir(st["inputs"])
    rec = {"files_sha256": MD.check_model_dir(fz, mdir, weights=True),
           "revision": fz.data_manifest["model"]["revision"]}

    def load_base():
        return T.load_model(mdir, device)
    units, acq1, sha, src = AN.n_formal()
    return load_base, sha, acq1, units, src, rec


RECORDS_READ = (AN.N_RECORD, SB4_RESULT)               # read only (RUN_ON_A100.md section 0)


def records_sha256(paths):
    return {AN.rel(p): hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in paths}


def run_record(st, purpose, label, here_dirs):
    fz, contract = st["fz"], st["contract"]
    return {"smoke": st["note"], "purpose": purpose, "started_utc": R4.utc(), "command": sys.argv,
            "host": socket.gethostname(), "python": platform.python_version(), "torch": torch.__version__,
            "code_commit": R4.git("rev-parse", "HEAD").stdout.strip(),
            "code_status": R4.git("status", "--porcelain", "--", *["metrix/sandbox/%s" % d.name
                                                                   for d in here_dirs]).stdout,
            "code_sha256": {"%s/%s" % (p.parent.name, p.name): hashlib.sha256(p.read_bytes()).hexdigest()
                            for d in here_dirs for p in sorted(d.glob("*.py"))},
            "frozen_e2b": {"protocol_frozen": fz.record.version, "freeze_commit": fz.record.commit},
            "determinism": st["determinism"], "device": st["device_rec"], "mode": st["mode"].name,
            "new_inputs": {"sha256": st["new_inputs"], "dolly": SDD.DOLLY, "gsm8k": SD.GSM8K, "ifeval": SD.IFEVAL,
                           "checker": SD.CHECKER, "punkt_tab": SD.PUNKT_TAB, "langdetect_seed": SD.LANGDETECT_SEED,
                           "checker_libraries": SD.checker_versions()},
            "statistics": {"n_boot": contract.v1b.statistics.n_boot,
                           "bootstrap_seed": contract.v1b.statistics.bootstrap_seed,
                           "strata": list(contract.v1b.statistics.strata), "ci": list(EV.CI)},
            "eval_facts": {"batch1": st["eval_batches"]["batch1"], "batch2": st["eval_batches"]["batch2"],
                           "stratum": {f["fact_id"]: f["stratum"] for f in st["eval_rows"]["facts.jsonl"]}},
            "d1_diff_domains": list(AN.S.metric_domains("D1-diff", st["ev"])),
            "data_note": st["data_note"], "data": st["data_rec"],
            "generation_eval": {"max_new_tokens": st["max_new"], "batch": st["gen_batch"],
                                "gsm8k_rows": [r["row"] for r in st["g_rows"]],
                                "ifeval_keys": [r["key"] for r in st["i_rows"]],
                                "decoding": "greedy, thinking off (SB4's)"},
            "materials_plan": {"sources": st["materials"]["sources"], "generation": st["materials"]["generation"],
                               "per_step": dict(SDD.PER_STEP), "order_purposes": dict(SDD.ORDER_PURPOSE),
                               "order_seed": SDD.SEED},
            "plan": {"seeds": list(SEEDS), "stage1": {"base": DT.STAGE_BASE[1], "parts": DT.STAGE_PARTS[1],
                                                      "s_max": DT.S_MAX[1], "fine": DT.FINE[1]},
                     "stage2": {"base": DT.STAGE_BASE[2], "parts": DT.STAGE_PARTS[2], "s_max": DT.S_MAX[2],
                                "fine": DT.FINE[2]},
                     "checks": rule_record(contract.checks), "learning_rate": contract.lr["F"],
                     "weight_decay": contract.weight_decay["F"], "warmup": contract.warmup,
                     "extra_weight": DT.EXTRA_WEIGHT, "d2prime": {"number": D2PRIME.number, "name": D2PRIME.name},
                     "evaluation_parts": list(P.EVAL_PARTS)},
            "limits": {"soft_seconds": LM.SOFT_SECONDS, "hard_seconds": LM.HARD_SECONDS,
                       "watchdog_seconds": LM.HARD_SECONDS + LM.WATCHDOG_GRACE,
                       "memory_fraction": TR.MEMORY_FRACTION, "estimate_safety": LM.SAFETY,
                       "first_estimates": EST.FIRST_ESTIMATE},
            "units": [], "end_reason": None, "exit_code": None}


def make_context(st, guard, memory, load_base, n_units, n_acq1, n_sha, write):
    st["materials"]["path"] = st["work"] / st.get("materials_file", SDD.MATERIALS_FILE)
    return Context(contract=st["contract"], mode=st["mode"], tok=st["tok"], rows=st["rows"],
                   templates=st["fz"].v1b.templates, facts=st["eval_rows"]["facts.jsonl"],
                   eval_batches=st["eval_batches"], seqs=st["seqs"], device=st["device"], guard=guard, memory=memory,
                   load_base=load_base, n_units=n_units, n_acq1=n_acq1, n_sha=n_sha, ev=st["ev"],
                   dp=EV.d2_params(st["fz"]), d2_items=st["eval_rows"]["d2_dev.jsonl"], gen=st["gen"],
                   gen_batch=st["gen_batch"], max_new=st["max_new"], checker=st["checker"],
                   materials=st["materials"], write=write, checkpoint_dir=st["work"] / STAGE1_DIR)


def finish(res, guard, write, intervals_fn, code, ivs_label):
    """After the units: the clock stopped, the results written, then the intervals on the CPU and written again."""
    guard.stop_watchdog()
    res["gpu_seconds"] = guard.seconds()
    res["gpu_clock_stopped_utc"] = R4.utc()
    res["exit_code"] = code
    res["ended_utc"] = R4.utc()
    write(stopped=True)
    t0 = time.perf_counter()
    try:
        ivs = intervals_fn(res)
        res["interval_seconds"] = time.perf_counter() - t0
        write(ivs, stopped=True)
        R4.log("%s intervals computed on the CPU after the GPU clock stopped (%.1f s) and written" % (
            ivs_label, res["interval_seconds"]))
    except Exception as e:                       # noqa: BLE001 -- the results without intervals stay
        res["intervals_error"] = "%s: %s" % (type(e).__name__, e)
        write(stopped=True)
        R4.log("intervals not computed: %s" % res["intervals_error"])


# ------------------------------------------------------------------------------------------------------ main

def main(argv=None):
    ap = argparse.ArgumentParser(prog="run_sb6.py")
    ap.add_argument("--inputs", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--sim-clock", choices=tuple(EST.SIM_COSTS["sb6"]), help="smoke only: the simulated GPU clock")
    a = ap.parse_args(argv)
    st = common_setup(a, OWNER_REL, "SB6", RESULTS_DIR, SMOKE_DIR, SIM_DIR, (RESULT_JSON, SUMMARY_MD), SIM_NOTE)
    smoke, sim, note, out_dir = st["smoke"], st["sim"], st["note"], st["out_dir"]
    disk = check_stage1_dir(st["work"], smoke)
    res = run_record(st, "SB6 (OWNER_MESSAGE.md A, B, C1): the self-generated review materials and DIET stage 1, "
                         "seeds 101 and 202", "SB6", (HERE, SB4_DIR))
    res["notes"] = ["values on DEV, GSM8K train and IFEval only; no TEST file is generated or read (sb4_data TEST "
                    "guard)", "the review materials are written outside the repository (materials.file); their "
                    "sha256 is SB7's check", "each stage-1 model at its stop is saved outside the repository "
                    "(<work>/stage1; for_sb7.seeds.<seed>.checkpoint: path, file sha256, state_sha256, bytes); SB7 "
                    "loads it (OWNER_MESSAGE_PATCH.md item 3); the directory is not deleted or moved after SB6",
                    "N's reference values (D2', GSM8K, IFEval) are SB4's N (n_reference); D1 damage against E2B's "
                    "N DEV units"]
    load_base, n_sha, n_acq1, n_units, n_src, model_rec = base_loader(st)
    res["model"] = model_rec
    res["records_read"] = records_sha256(RECORDS_READ)
    res["disk"] = disk
    if sim:
        clock = LM.SimClock(EST.SIM_COSTS["sb6"][sim])
        guard = LM.Guard(EST.FIRST_ESTIMATE, "SB6", now=clock.now, sim=clock, watchdog=False)
        res["sim_costs"], res["sim_expected"] = EST.SIM_COSTS["sb6"][sim], EST.SIM_EXPECT["sb6"][sim]
    else:
        guard = LM.Guard(EST.FIRST_ESTIMATE, "SB6")
    memory = LM.Memory(st["device"])
    clock_state = {"stopped": False}

    def write(intervals=None, stopped=False):
        if not (stopped or clock_state["stopped"]):
            res["gpu_seconds"] = guard.seconds()
        clock_state["stopped"] = clock_state["stopped"] or stopped
        res["written_utc"] = R4.utc()
        res["memory_peaks"] = memory.peaks
        res["test_guard_refused"] = list(SD._GUARD["refused"])
        return write_outputs(res, out_dir, note, intervals)

    ctx = make_context(st, guard, memory, load_base, n_units, n_acq1, n_sha, write)
    if smoke:
        ctx.n_sha = T.state_sha256(load_base())
        ref = n_reference_smoke(ctx)
        ctx.n_acq1 = ref["summary"]["acq1"]
        res["n"] = {"acq1": ctx.n_acq1, "state_sha256": ctx.n_sha, "source": n_src}
        res["n_reference"] = ref
        ctx.designer = designer_of(sim_design(EST.sim_rows("sb6", sim)) if sim else SMOKE_DESIGN)
        ctx.a0_designed = F(1, 5)
        res["smoke_design"] = ({"scenario": sim, "units (switch, s*)": EST.sim_rows("sb6", sim)} if sim
                               else SMOKE_PATHS)
    else:
        res["n"] = {"acq1": n_acq1, "state_sha256": n_sha, "source": n_src}
        res["n_reference"] = n_reference_sb4(SB4_RESULT, ctx.d2_items, st["g_rows"], st["i_rows"])
        R4.log("N's reference (SB4): D2' %s, GSM8K %s, IFEval loose %s" % (
            res["n_reference"]["d2prime"]["acc"], res["n_reference"]["gsm8k"]["acc"],
            res["n_reference"]["ifeval_loose"]["acc"]))
    R4.log("batch 1: %d facts, batch 2: %d facts; stage 1 a_0 = %s; D2 DEV items %d; GSM8K %d, IFEval %d; review "
           "materials: math %d, instruction %d, text %d" % (
               len(st["batches"]["batch1"]), len(st["batches"]["batch2"]), ctx.a0_designed or ctx.n_acq1,
               len(ctx.d2_items), len(st["g_rows"]), len(st["i_rows"]), len(st["materials"]["math"]),
               len(st["materials"]["instruction"]), len(st["materials"]["text"])))
    units = [("generation", unit_generation)] + [("DIET-s1-%d" % s, (lambda s_: lambda c, o: unit_seed(c, o, s_))(s))
                                                 for s in SEEDS]
    code = 1
    try:
        guard.start()
        res["gpu_clock_started_utc"] = R4.utc()
        R4.log("GPU clock started")
        res["end_reason"] = run_units(ctx, res["units"], units)
        code = 0
    except LM.MemoryLimit as e:
        res["end_reason"], code = "memory limit: %s" % e, 3
    except Exception as e:                       # noqa: BLE001 -- recorded, then shown below
        res["end_reason"], code = "error: %s: %s" % (type(e).__name__, e), 1
        res["traceback"] = traceback.format_exc()
    finally:
        res["for_sb7"] = AN.for_sb7(res)
        finish(res, guard, write, AN.intervals, code, "SB6")
        R4.log("written %s and %s (GPU clock stopped at %.0f s)" % (R4.shown(out_dir / RESULT_JSON),
                                                                    R4.shown(out_dir / SUMMARY_MD),
                                                                    res["gpu_seconds"]))
    R4.log("end: %s; GPU clock %.0f s; exit %d" % (res["end_reason"], res["gpu_seconds"], code))
    if "traceback" in res:
        print(res["traceback"], file=sys.stderr, flush=True)
    return code


if __name__ == "__main__":
    sys.exit(main())
