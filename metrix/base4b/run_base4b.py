"""SANDBOX：不是证据

base4b (metrix/base4b/OWNER_MESSAGE.md parts B, C, D as changed by OWNER_MESSAGE_2.md; README.md): can
Qwen/Qwen3-4B be trained with all parameters on one A100 80GB by E2B's F-rep4 recipe, and where do the rulers start
on the untrained 4B. One command, one 60-minute GPU clock that starts when the command starts (setup and download
included), seven segments in this order (all three recipes are run, none waits for another to fail):

  recipe_A      4B loaded fresh (metrix_e2b.train.load_model: float32, eager attention). Stage 1 = E2B's F-stage1
                and stage 2 = E2B's F-rep4.stage2 by SB16's train_f (the step SKEL-2 replays), seed 101, 10 steps
                each, no Acq scoring, no stop rule. Recorded per stage: the seconds, loss, learning rate and
                gradient norm of every step, max_memory_allocated and max_memory_reserved (the largest over the
                stage's steps; the counters are reset before every step). An out-of-memory error ends the stage
                (and the recipe) and is recorded, not raised. After stage 1 the weights are copied to the CPU.
  replay_A      only when recipe A passes (base4b_logic.recipe_passes): 4B loaded fresh again, stage 1's 10 steps
                again, every parameter tensor compared bit for bit with the CPU copy of the first run
                (base4b_logic.compare_states): REPLAY_SAME or REPLAY_DIFF with the number of differing tensors and
                the largest difference. Nothing is repaired. The CPU copy is dropped afterwards.
  recipe_B      recipe A plus model.gradient_checkpointing_enable() plus bitsandbytes' AdamW8bit in place of
                torch's AdamW (the same parameter groups and numbers). The same records.
  replay_B      as replay_A, for recipe B.
  recipe_C      recipe A with torch.optim.AdamW(foreach=False) (the same class, groups and numbers; the update runs
                tensor by tensor). The same records.
  replay_C      as replay_A, for recipe C.
  n_baseline    only when at least one recipe is TRAINABLE: 4B loaded fresh, not trained; its state_sha256; E2B's
                full DEV evaluation (evaluate.evaluate_model, pipeline.EVAL_PARTS; the summary of N itself: Acq1,
                Acq2, the D1 levels with D1-diff's NLL, Acc_D2), D2' (SB4's method 4 plain, run_sb4.part_d2prime),
                GSM8K 200 and IFEval 150 (run_sb4.part_generation) -- the code and the fixed item sets and seeds
                SKEL-1 / SB16 measure with -- written to results/n_baseline.json with the differences to the 1.7B
                N baseline.

Before anything touches CUDA (main, for --preflight and for the run alike): E2B's determinism settings
(set_determinism_first: compute.set_determinism with the frozen contract -- CUBLAS_WORKSPACE_CONFIG, deterministic
algorithms, TF32 off). gpu_record, the first CUDA call, refuses to run before that. (The first A100 run of
2026-12-23 stopped in the shared setup with "CUDA already initialised without CUBLAS_WORKSPACE_CONFIG=:4096:8":
gpu_record had initialised CUDA before run_sb6.common_setup set the variable; metrix/skeleton/OWNER_MESSAGE_3.md
part F moves the settings here.)

Before the clock: the checks of D2 (checks_before: branch head, GPU name, the revision line of metrix/CLAUDE.md,
no earlier results, bitsandbytes). Inside the clock, before the first segment: the shared setup of the SB runs
(run_sb6.common_setup: Owner message committed, E2B's frozen files, determinism, device, the non-TEST data and its
hashes, the tokenizer, the GSM8K / IFEval samples), the download of the 4B files at the revision of part A, their
sha256 (results/manifest.json; compared with what base_select recorded for the same revision on 2026-12-21) and the
check that 4B's tokenizer files are byte for byte E2B's (so the training sentences and every evaluation input are
tokenized by the tokenizer the E2B code loads).

Time (D1): a segment does not start at 55 minutes or later (NOT_RUN); at 60 minutes the process ends (exit 3).
After every segment results/trainability.json and results/manifest.json (and results/n_baseline.json once it
exists) are written, added by their paths, committed and pushed (plain push to metrix-e2). A segment in progress is
RUNNING in the file on disk. Existing results are never overwritten: a second run is refused.

  python metrix/base4b/run_base4b.py --inputs DIR --work DIR --preflight     the checks of D2, nothing else
  python metrix/base4b/run_base4b.py --inputs DIR --work DIR                 the run (CUDA only)

Exit: 0 the segments ended (whatever the verdict); 2 a check does not hold (STOP: ...); 3 the 60-minute stop;
1 any other stop (REFUSED: ... of the shared setup, an error outside a segment).

Written and tested on the CPU with fake models (test_base4b.py); nothing here has run on a GPU or with the 4B
files before the day of the run.
"""
import argparse
import contextlib
import gc
import hashlib
import json
import socket
import sys
import time
import traceback
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
SANDBOX = HERE.parent / "sandbox"
for _p in (HERE, SANDBOX / "sb16", SANDBOX / "sb6"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import sb6_data as SDD                                  # noqa: E402  (puts sb4, sb3 and metrix/e2b/src on sys.path)
SD = SDD.SD
SD.install_test_guard()                                 # before anything else is read
import base4b_logic as L                                # noqa: E402
import run_sb6 as R6                                    # noqa: E402  (shared setup, context, SB4's N reference)
import sb16_train as CT                                 # noqa: E402  (DIRECT's stages and step: train_f)
import torch                                            # noqa: E402
from metrix_e2b import compute as CP                    # noqa: E402
from metrix_e2b import contract_e2 as CE                # noqa: E402
from metrix_e2b import data as D                        # noqa: E402
from metrix_e2b import evaluate as E                    # noqa: E402
from metrix_e2b import frozen_e2 as FE                  # noqa: E402
from metrix_e2b import pipeline as P                    # noqa: E402
from metrix_e2b import train as T                       # noqa: E402

R4, EV = R6.R4, R6.EV
REPO = SD.REPO_ROOT
BRANCH = "metrix-e2"
OWNER_REL = "metrix/base4b/OWNER_MESSAGE.md"
OWNER_REL_2 = "metrix/base4b/OWNER_MESSAGE_2.md"       # all three recipes are run
RULES_FILE = REPO / "metrix" / "CLAUDE.md"
BASE_SELECT_MANIFEST = REPO / "metrix" / "specialist" / "base_select" / "results" / "manifest.json"
RESULTS_DIR = HERE / "results"
TRAIN_JSON, BASELINE_JSON, MANIFEST_JSON = "trainability.json", "n_baseline.json", "manifest.json"
RESULT_NAMES = (TRAIN_JSON, BASELINE_JSON, MANIFEST_JSON)
CODE_FILES = ("run_base4b.py", "base4b_logic.py", "requirements_base4b.lock")
TOKENIZER_DIR = "qwen_tokenizer"                        # <inputs>/qwen_tokenizer: E2B's tokenizer files (sb3 fetch)


# ------------------------------------------------------------------------------------------------ the recipes

def check_plan(contract):
    """The numbers written in base4b_logic.RECIPE_COMMON against E2B's frozen contract; DIRECT's stages (SB16)."""
    CT.check_plan(contract)
    tr, c = contract.v1b.training, L.RECIPE_COMMON
    got = {"learning_rate_peak": contract.lr["F"], "warmup_steps": contract.warmup,
           "weight_decay": contract.weight_decay["F"], "betas": list(tr.betas), "eps": tr.eps,
           "grad_clip_norm": tr.grad_clip_norm,
           "stage1_parts": [list(p) for p in contract.stages[CT.DIRECT_STAGES[1]].parts],
           "stage2_parts": [list(p) for p in contract.stages[CT.DIRECT_STAGES[2]].parts]}
    want = {"learning_rate_peak": c["learning_rate_peak"], "warmup_steps": c["warmup_steps"],
            "weight_decay": c["weight_decay"], "betas": c["betas"], "eps": c["eps"],
            "grad_clip_norm": c["grad_clip_norm"], "stage1_parts": c["stage1"]["parts"],
            "stage2_parts": c["stage2"]["parts"]}
    if got != want or (c["stage1"]["e2b_stage"], c["stage2"]["e2b_stage"]) != (CT.DIRECT_STAGES[1],
                                                                               CT.DIRECT_STAGES[2]):
        raise L.Stop("the recipe written in base4b_logic differs from E2B's frozen contract: %r vs %r" % (want, got))
    if tr.endoftext_id != 151643 or sum(m for _, m in contract.stages[CT.DIRECT_STAGES[2]].parts) != 8:
        raise L.Stop("endoftext id or the sentences per step are not the recipe's")
    return got


def make_optimizer_8bit(params, tr, peak_lr, weight_decay):
    """Recipe B's optimizer: train.make_optimizer with torch.optim.AdamW replaced by bitsandbytes' AdamW8bit (the
    same two groups, lr, betas, eps, weight decay)."""
    from bitsandbytes.optim import AdamW8bit
    groups = [{"params": [p for p in params if p.ndim == 2], "weight_decay": weight_decay},
              {"params": [p for p in params if p.ndim != 2], "weight_decay": 0.0}]
    return AdamW8bit(groups, lr=peak_lr, betas=tr.betas, eps=tr.eps)


def make_optimizer_single(params, tr, peak_lr, weight_decay):
    """Recipe C's optimizer: train.make_optimizer with foreach=False (the same class, groups, lr, betas, eps, weight
    decay)."""
    groups = [{"params": [p for p in params if p.ndim == 2], "weight_decay": weight_decay},
              {"params": [p for p in params if p.ndim != 2], "weight_decay": 0.0}]
    return torch.optim.AdamW(groups, lr=peak_lr, betas=tr.betas, eps=tr.eps, foreach=False)


def enable_checkpointing(model):
    model.gradient_checkpointing_enable()
    if getattr(model, "is_gradient_checkpointing", None) is not True:
        raise L.Stop("gradient checkpointing is not on after gradient_checkpointing_enable()")


@contextlib.contextmanager
def recipe_optimizer(env, key):
    """Recipe A: train.make_optimizer as it is. Recipes B and C: train_f's call of train.make_optimizer goes to the
    recipe's optimizer for the length of the stage."""
    kind = L.RECIPES[key]["optimizer_kind"]
    if kind == "adamw":
        yield
        return
    old = T.make_optimizer
    T.make_optimizer = {"adamw8bit": env.make_8bit, "adamw_foreach_false": env.make_single}[kind]
    try:
        yield
    finally:
        T.make_optimizer = old


def is_oom(e):
    return isinstance(e, torch.OutOfMemoryError) or (isinstance(e, RuntimeError) and "out of memory" in str(e).lower())


def release(device):
    gc.collect()
    if torch.device(device).type == "cuda":
        torch.cuda.empty_cache()


@dataclass
class Env:
    """What the segments share. `load_base()`: a fresh 4B; `baseline(env, model, rec, op)`: the N baseline's
    measurements (measure_n; the tests give a fake); `write(res)` writes the result files; `commit(segment)` adds,
    commits and pushes them."""
    contract: object
    seqs: dict
    mode: object
    device: str
    clock: object
    load_base: object
    write: object
    commit: object
    baseline: object = None
    make_8bit: object = make_optimizer_8bit
    make_single: object = make_optimizer_single
    checkpointing: object = enable_checkpointing
    expected_parameters: int = None
    operation: object = L.operation       # op(kind, what) factory: seconds and memory of one operation
    log: object = R4.log


def train_stage(env, key, model, number, st, seconds, peaks):
    """One stage of a recipe into the stage record `st` (base4b_logic.new_stage). OOM is recorded, not raised."""
    spec = CT.direct_specs(env.contract, L.SEED, L.STEPS, L.STEPS)[number - 1]
    kind = "step_%s_stage%d" % (key, number)
    op = env.operation(env.clock, env.device, seconds, peaks)
    st.update(run=spec.run, e2b_stage=spec.stage, parts=[list(p) for p in spec.parts], learning_rate=[],
              grad_norm=[], fact_tokens=[])

    def log_fn(entry):
        st["steps_run"] = entry["step"]
        st["step_seconds"].append(entry["step_seconds"])
        st["loss"].append(entry["loss"])
        st["learning_rate"].append(entry["lr"])
        st["grad_norm"].append(entry["grad_norm"])
        st["fact_tokens"].append(entry["fact_tokens"])

    oom = None
    try:
        with recipe_optimizer(env, key):
            CT.train_f(model, env.seqs, spec, env.contract, env.mode, env.device, op=op, step_kind=kind,
                       log_fn=log_fn, streams_n=len(env.seqs["batch1"]))
    except Exception as e:                       # noqa: BLE001 -- only OOM is kept here
        if not is_oom(e):
            st["error"] = "%s: %s" % (type(e).__name__, str(e)[:400])
            raise
        oom = str(e)[:400]
    if oom is not None:                          # outside the except block: the failed step's frames are gone
        st["oom"], st["oom_message"] = True, oom
    for p in model.parameters():
        p.grad = None
    release(env.device)
    pk = peaks.get(kind)
    if pk is not None:
        st["max_memory_allocated_bytes"], st["max_memory_reserved_bytes"] = (pk["max_memory_allocated"],
                                                                            pk["max_memory_reserved"])
        st["max_memory_allocated_gb"], st["max_memory_reserved_gb"] = L.gb(pk["max_memory_allocated"]), L.gb(
            pk["max_memory_reserved"])
    if st["step_seconds"]:
        s = sorted(st["step_seconds"])
        st["step_seconds_max"], st["step_seconds_mean"], st["step_seconds_median"] = (
            s[-1], sum(s) / len(s), (s[(len(s) - 1) // 2] + s[len(s) // 2]) / 2)
    env.log("recipe %s stage %d: %d of %d steps%s; slowest step %s s; max_memory_allocated %s GB, max_memory_reserved "
            "%s GB (GPU clock %.0f s)" % (key, number, st["steps_run"], L.STEPS, " (OOM)" if st["oom"] else "",
                                         "%.2f" % max(st["step_seconds"]) if st["step_seconds"] else "-",
                                         st["max_memory_allocated_gb"], st["max_memory_reserved_gb"],
                                         env.clock.elapsed()))


def load_for(env, key, rec, op):
    """A fresh 4B for recipe `key` (its parameter count checked; recipe B: gradient checkpointing on)."""
    with op("load", "recipe %s model load" % key):
        model = env.load_base()
    rec["parameters"] = T.count_parameters(model)
    if env.expected_parameters is not None and rec["parameters"] != env.expected_parameters:
        raise L.Stop("the loaded model has %d parameters, base_select recorded %d" % (rec["parameters"],
                                                                                     env.expected_parameters))
    dtypes = sorted({str(p.dtype) for p in model.parameters()})
    if dtypes != ["torch.float32"]:
        raise L.Stop("parameter dtypes %s, expected float32 only" % dtypes)
    if L.RECIPES[key]["gradient_checkpointing"]:
        env.checkpointing(model)
    rec["gradient_checkpointing"] = bool(L.RECIPES[key]["gradient_checkpointing"])
    torch.manual_seed(L.SEED)                    # nothing in the training draws from it (E2B's streams)
    return model


def segment_recipe(env, key, rec, holder):
    """Segments recipe_A / recipe_B / recipe_C (module docstring). holder[key] = the CPU copy of the weights after stage 1."""
    rec.update(stages=[], seconds={}, memory_peaks={})
    op = env.operation(env.clock, env.device, rec["seconds"], rec["memory_peaks"])
    model = None
    try:
        model = load_for(env, key, rec, op)
        for n in (1, 2):
            st = L.new_stage(n)
            rec["stages"].append(st)
            train_stage(env, key, model, n, st, rec["seconds"], rec["memory_peaks"])
            if not L.stage_complete(st):
                break
            if n == 1:
                with op("snapshot", "recipe %s: CPU copy of the weights after stage 1" % key):
                    holder[key] = L.snapshot(model)
        if any(st["oom"] for st in rec["stages"]):
            rec["status"], rec["why"] = L.OOM, "out of memory in stage %d" % rec["stages"][-1]["stage"]
        else:
            rec["status"], rec["why"] = L.DONE, "both stages ran %d steps" % L.STEPS
        ok, fails = L.recipe_passes(rec)
        rec["passes"], rec["not_passing"] = ok, fails
    finally:
        model = None
        release(env.device)


def segment_replay(env, key, rec, holder, first):
    """Segment replay_<key> (module docstring); `first`: the recipe's own record."""
    rec.update(recipe=key, stages=[], seconds={}, memory_peaks={})
    op = env.operation(env.clock, env.device, rec["seconds"], rec["memory_peaks"])
    model = None
    try:
        model = load_for(env, key, rec, op)
        st = L.new_stage(1)
        rec["stages"].append(st)
        train_stage(env, key, model, 1, st, rec["seconds"], rec["memory_peaks"])
        if not L.stage_complete(st):
            rec["status"], rec["why"] = (L.OOM if st["oom"] else L.ERROR), "the second run of stage 1 did not complete"
            return
        with op("compare", "bit-for-bit comparison of the two runs' weights"):
            cmp = L.compare_states(holder[key], dict(model.named_parameters()))
        rec.update(cmp)
        rec["loss_equal_to_first_run"] = st["loss"] == first["stages"][0]["loss"]
        rec["status"], rec["why"] = L.DONE, cmp["mark"]
        env.log("replay check of recipe %s: %s (%d of %d tensors differ, %d values, largest difference %s; the loss "
                "sequences are %s)" % (key, cmp["mark"], cmp["differing_tensors"], cmp["tensors"],
                                      cmp["differing_values"], cmp["max_abs_difference"],
                                      "equal" if rec["loss_equal_to_first_run"] else "not equal"))
    finally:
        model = None
        release(env.device)


def segment_baseline(env, rec):
    """Segment n_baseline (module docstring): the measurements are env.baseline's."""
    rec.update(seconds={}, memory_peaks={})
    op = env.operation(env.clock, env.device, rec["seconds"], rec["memory_peaks"])
    model = None
    try:
        model = load_for(env, "A", rec, op)      # the untrained model as recipe A loads it; no checkpointing
        rec.update(env.baseline(env, model, rec, op))
        rec["status"], rec["why"] = L.DONE, "written to results/%s" % BASELINE_JSON
    finally:
        model = None
        release(env.device)


def run_segments(env, res):
    """The seven segments in order (module docstring). Returns the final verdict record."""
    segs = res["segments"]
    holder = {}

    def start(name):
        if not env.clock.may_start_segment():
            segs[name].update(status=L.NOT_RUN, why="GPU clock %.0f s >= %d s: no new segment" % (
                env.clock.elapsed(), L.SOFT_SECONDS))
            return False
        segs[name].update(status=L.RUNNING, why="started at GPU clock %.0f s" % env.clock.elapsed(),
                          clock_start_seconds=env.clock.elapsed())
        env.write(res)
        env.log("segment %s (GPU clock %.0f s)" % (name, env.clock.elapsed()))
        return True

    def run(name, fn):
        try:
            fn()
        except L.Stop:
            segs[name].update(status=L.ERROR, why="stopped by a check (see the output)")
            env.write(res)
            raise
        except Exception as e:                   # noqa: BLE001 -- recorded; the later segments decide by the records
            segs[name].update(status=L.ERROR, why="%s: %s" % (type(e).__name__, str(e)[:400]),
                              traceback=traceback.format_exc())
        segs[name]["clock_end_seconds"] = env.clock.elapsed()
        env.write(res)
        env.commit(name)
        env.log("segment %s: %s; %s (GPU clock %.0f s); committed and pushed" % (
            name, segs[name]["status"], segs[name]["why"], env.clock.elapsed()))

    for key in L.RECIPE_KEYS:
        name, rname = L.SEG[key], L.REPLAY_SEG[key]
        rec = segs[name]
        if start(name):
            run(name, lambda: segment_recipe(env, key, rec, holder))
        if key == "A":
            trig, why = L.trigger_b(rec)
            res["recipe_b_trigger"] = {"holds": trig, "reasons": why, "decides": "nothing (recorded only)",
                                       "rule": "the first message's condition for recipe B: a stage of recipe A "
                                               "ended in OOM or had max_memory_reserved > 76 GB; since "
                                               "OWNER_MESSAGE_2.md recipes B and C run whatever it says"}
        if not (rec["status"] == L.DONE and L.recipe_passes(rec)[0]):
            segs[rname].update(status=L.NOT_RUN, recipe=key,
                               why="recipe %s (%s) does not pass: nothing to run again" % (key, rec["status"]))
        elif start(rname):
            run(rname, lambda: segment_replay(env, key, segs[rname], holder, rec))
        holder.pop(key, None)
        gc.collect()
    v = L.verdict({k: segs[L.SEG[k]] for k in L.RECIPE_KEYS}, {k: segs[L.REPLAY_SEG[k]] for k in L.RECIPE_KEYS})
    if not v["trainable"]:
        segs[L.SEG_BASELINE].update(status=L.NOT_RUN, why="the verdict is %s: the N baseline runs only after a "
                                                          "TRAINABLE recipe" % v["word"])
    elif start(L.SEG_BASELINE):
        run(L.SEG_BASELINE, lambda: segment_baseline(env, segs[L.SEG_BASELINE]))
    return env.write(res)


# ------------------------------------------------------------------------------------------------ the N baseline

def measure_n(ctx, n17, model_rec):
    """The baseline function of the A100 run: E2B's evaluation code on the untrained model (module docstring).
    `ctx`: run_sb6.Context; `n17`: SB4's N reference of the 1.7B (run_sb6.n_reference_sb4)."""
    def baseline(env, model, rec, op):
        model.eval()
        with op("state_sha", "N (4B) state_sha256"):
            sha = T.state_sha256(model)
        with op("evaluation", "N (4B): full DEV evaluation") as t:
            ev = E.evaluate_model(model, ctx.tok, ctx.rows, ctx.templates, ctx.ev, ctx.mode, ctx.device,
                                  parts=P.EVAL_PARTS)
        summ, _ = P.eval_summary(ctx.contract, ctx.facts, ctx.eval_batches, ev)     # N itself: levels, no damage
        env.log("N (4B): full DEV evaluation %.1f s; Acq1 %s, Acq2 %s, D1-diff NLL %.4f (GPU clock %.0f s)" % (
            t["seconds"], summ["acq1"], summ["acq2"], summ["levels"]["D1-diff"], env.clock.elapsed()))
        m = {"name": "N (Qwen3-4B)", "parts_done": []}
        R4.part_d2prime(ctx, model, m, op)
        R4.part_generation(ctx, model, m, op, "gsm8k")
        R4.part_generation(ctx, model, m, op, "ifeval")
        ife = EV.ifeval_summary(m["ifeval"]["rows"])
        rulers = {"acq1": summ["acq1"], "acq2": summ["acq2"], "d1_diff_reference_nll": summ["levels"]["D1-diff"],
                  "acc_d2": summ["acc_d2"], "d2prime": m["d2prime"]["acc"],
                  "gsm8k": Fraction(sum(1 for r in m["gsm8k"]["rows"] if r["correct"]), len(m["gsm8k"]["rows"])),
                  "ifeval_loose": ife["loose"], "ifeval_strict": ife["strict"]}
        n4 = {k: float(rulers[k]) for k in L.N_17B_MESSAGE}
        exact = {k: float(n17[k]["acc"]) for k in L.N_17B_MESSAGE}
        doc = {"label": L.LABEL, "what": "N baseline of the untrained model: E2B's evaluation code, E2B's fixed item "
                                         "sets and seeds (DEV only); one run, no training",
               "model": model_rec, "state_sha256": sha, "rulers": rulers,
               "rulers_float": {k: float(v) for k, v in rulers.items()},
               "differences_4b_minus_1.7b": L.baseline_differences(n4, exact),
               "qwen3_1.7b_reference": {"message": dict(L.N_17B_MESSAGE), "sb4_record": {
                   k: n17[k]["acc"] for k in L.N_17B_MESSAGE}, "sb4_source": n17.get("source"),
                   "sb4_sha256": n17.get("sha256"), "message_equals_sb4_rounded": {
                       k: v["equal"] for k, v in n17.get("message_values", {}).items()}},
               "noise_lines": dict(L.NOISE_LINES), "noise_lines_note": L.NOISE_NOTE,
               "d2prime_method": {"number": m["d2prime"]["number"], "name": m["d2prime"]["name"],
                                  "letter_mass_median": m["d2prime"]["letter_mass_median"],
                                  "note": "SB4 chose method 4 for the 1.7B (median letter mass >= 0.5); the median "
                                          "on the 4B is recorded here, the method is not chosen again"},
               "items": {"gsm8k": len(m["gsm8k"]["rows"]), "ifeval": len(m["ifeval"]["rows"]),
                         "d2prime": len(m["d2prime"]["rows"]), "max_new_tokens": ctx.max_new,
                         "generation_batch": ctx.gen_batch, "evaluation_parts": list(P.EVAL_PARTS)},
               "summary": summ, "units": P.unit_rows(ev), "d2prime": m["d2prime"], "gsm8k": m["gsm8k"],
               "ifeval": m["ifeval"], "seconds": rec["seconds"], "memory_peaks": rec["memory_peaks"],
               "gpu_clock_seconds": env.clock.elapsed(), "written_utc": R4.utc()}
        RESULTS_DIR.mkdir(parents=True, exist_ok=True)
        R4.write_atomic(RESULTS_DIR / BASELINE_JSON, L.dump(R4.plain(doc)))
        return {"file": "metrix/base4b/results/%s" % BASELINE_JSON, "state_sha256": sha,
                "rulers": R4.plain(rulers), "rulers_float": doc["rulers_float"],
                "differences_4b_minus_1.7b": doc["differences_4b_minus_1.7b"]}
    return baseline


# ------------------------------------------------------------------------------------------------ the checks (D2)

def git(*args):
    r = R4.git(*args)
    if r.returncode != 0:
        raise L.Stop("git %s failed: %s" % (" ".join(args), (r.stdout + r.stderr).strip()))
    return r.stdout.strip()


DETERMINISM = {}                                        # {"settings": ...} once set_determinism_first has run


def set_determinism_first(contract=None):
    """E2B's determinism settings (compute.set_determinism: CUBLAS_WORKSPACE_CONFIG as frozen, deterministic
    algorithms, TF32 off) before any CUDA operation of this process: called first in main, and refused once CUDA is
    initialised. run_sb6.common_setup sets the same values again later (then a repetition)."""
    if torch.cuda.is_initialized():
        raise L.Stop("CUDA is already initialised: the determinism settings must come before any CUDA operation")
    contract = CE.load(FE.load(REPO)) if contract is None else contract
    DETERMINISM["settings"] = CP.set_determinism(contract)
    return DETERMINISM["settings"]


def gpu_record():
    if "settings" not in DETERMINISM:
        raise L.Stop("gpu_record before the determinism settings (set_determinism_first runs first)")
    if not torch.cuda.is_available():
        raise L.Stop("no CUDA device")
    name = torch.cuda.get_device_name(0)
    if "A100" not in name or "80GB" not in name:
        raise L.Stop("GPU name %r does not contain 'A100' and '80GB'" % name)
    return {"name": name, "total_memory": torch.cuda.get_device_properties(0).total_memory,
            "same_as_base_select": name == base_select_record().get("gpu", {}).get("name")}


def base_select_record():
    return json.loads(BASE_SELECT_MANIFEST.read_text(encoding="utf-8"))


def reference_model():
    """What base_select recorded for the 4B on the day of its run (read only): revision, files, parameters."""
    m = base_select_record()["models"][L.MODEL_KEY]
    if m["hf_name"] != L.MODEL_REPO or m["revision"] != L.MODEL_REVISION:
        raise L.Stop("base_select's manifest has %s @ %s, part A fixes %s" % (m["hf_name"], m["revision"],
                                                                             L.RULES_LINE))
    return m


def check_rules_line(text=None):
    text = RULES_FILE.read_text(encoding="utf-8") if text is None else text
    if text.count(L.RULES_LINE) != 1:
        raise L.Stop("metrix/CLAUDE.md does not hold exactly one line with %r (part A)" % L.RULES_LINE)
    return L.RULES_LINE


def check_bitsandbytes():
    import bitsandbytes
    from bitsandbytes.optim import AdamW8bit    # noqa: F401
    if bitsandbytes.__version__ != L.BITSANDBYTES_VERSION:
        raise L.Stop("bitsandbytes %s is installed, requirements_base4b.lock pins %s" % (
            bitsandbytes.__version__, L.BITSANDBYTES_VERSION))
    return bitsandbytes.__version__


def checks_before(work):
    """D2, before the clock: prints every checked value; any check that does not hold raises Stop."""
    if not R4.outside_repo(work):
        raise L.Stop("--work %s is inside the repository" % work)
    if git("branch", "--show-current") != BRANCH:
        raise L.Stop("not on branch %s" % BRANCH)
    git("fetch", "origin", BRANCH)
    head = git("rev-parse", "HEAD")
    if head != git("rev-parse", "origin/" + BRANCH):
        raise L.Stop("HEAD differs from origin/%s" % BRANCH)
    dirty = git("status", "--porcelain", "--", "metrix")
    if dirty:
        raise L.Stop("uncommitted changes under metrix/:\n%s" % dirty)
    print("branch %s head %s (= origin/%s)" % (BRANCH, head, BRANCH))
    print("metrix/CLAUDE.md holds: %s" % check_rules_line())
    ref = reference_model()
    print("base_select recorded %s @ %s: %d files, %d parameters" % (ref["hf_name"], ref["revision"],
                                                                    len(ref["files"]), ref["actual_parameters"]))
    have = [n for n in RESULT_NAMES if (RESULTS_DIR / n).exists()]
    if have:
        raise L.Stop("results already exist (%s): existing records are never overwritten" % ", ".join(have))
    print("results already there: none")
    gpu = gpu_record()
    print("GPU %(name)s, %(total_memory)d bytes (the same name as base_select's run: %(same_as_base_select)s)" % gpu)
    bnb = check_bitsandbytes()
    print("bitsandbytes %s (AdamW8bit imported)" % bnb)
    return {"head": head, "gpu": gpu, "bitsandbytes": bnb, "reference": ref}


# ------------------------------------------------------------------------------------------------ the 4B files

def model_dir(inputs):
    return Path(inputs) / "base4b" / L.MODEL_KEY


def list_files(d):
    """[{"path", "bytes", "sha256"}] of every file under `d` outside .cache, sorted by path (base_select's list)."""
    files = sorted(p for p in Path(d).rglob("*") if p.is_file() and ".cache" not in p.parts)
    return [{"path": str(p.relative_to(d)), "bytes": p.stat().st_size, "sha256": SD.file_sha256(p)} for p in files]


def check_files(d, listed, reference, tok_dir, tok_names):
    """The downloaded files against (i) base_select's record of the same revision (path, bytes, sha256 of every
    file), (ii) the download metadata (each file's first line is the revision of part A), (iii) E2B's tokenizer
    files in <inputs>/qwen_tokenizer (the same sha256). Returns the record; raises Stop on any difference."""
    d = Path(d)
    if not any(f["path"].endswith(".safetensors") for f in listed):
        raise L.Stop("no safetensors file in %s" % d)
    if listed != reference["files"]:
        a, b = {f["path"]: f for f in listed}, {f["path"]: f for f in reference["files"]}
        diff = sorted(p for p in set(a) | set(b) if a.get(p) != b.get(p))
        raise L.Stop("the downloaded files differ from base_select's record of revision %s: %s" % (
            L.MODEL_REVISION, ", ".join(diff)))
    for f in listed:
        meta = d / ".cache" / "huggingface" / "download" / ("%s.metadata" % f["path"])
        try:
            got = meta.read_text(encoding="utf-8").split("\n")[0].strip()
        except OSError as e:
            raise L.Stop("%s: no download metadata %s (%r)" % (f["path"], meta, e)) from e
        if got != L.MODEL_REVISION:
            raise L.Stop("%s was downloaded from revision %r, part A fixes %s" % (f["path"], got, L.MODEL_REVISION))
    by = {f["path"]: f["sha256"] for f in listed}
    tok = {}
    for name in tok_names:
        e2b = SD.file_sha256(Path(tok_dir) / name)
        tok[name] = {"qwen3_4b": by.get(name), "e2b_tokenizer": e2b, "equal": by.get(name) == e2b}
    if not all(v["equal"] for v in tok.values()):
        raise L.Stop("4B's tokenizer files are not E2B's: %s (E2B's evaluation and training inputs cannot be used "
                     "as they are)" % ", ".join(n for n, v in tok.items() if not v["equal"]))
    return {"equal_to_base_select_record": True, "downloaded_from_revision": L.MODEL_REVISION,
            "tokenizer_files_equal_e2b": tok}


def fetch_model(inputs):
    from huggingface_hub import snapshot_download
    d = model_dir(inputs)
    snapshot_download(L.MODEL_REPO, revision=L.MODEL_REVISION, local_dir=str(d),
                      allow_patterns=L.DOWNLOAD_PATTERNS)
    return d


# ------------------------------------------------------------------------------------------------ output

def new_result(extra):
    res = {"label": L.LABEL, "verdict": None, "verdict_record": None,
           "lines": {"steps_per_stage": L.STEPS, "max_memory_reserved_limit_gb": L.RESERVED_LIMIT_BYTES / L.GB,
                     "gb": "10^9 bytes", "stage2_step_seconds_limit": L.STAGE2_STEP_LIMIT_S,
                     "stage2_step_seconds_statistic": "the slowest of the 10 steps",
                     "no_new_segment_after_seconds": L.SOFT_SECONDS, "hard_stop_seconds": L.HARD_SECONDS,
                     "text": "per recipe: both stages complete, max_memory_reserved <= 76 GB in both, every "
                             "stage-2 step <= 20 s and bit-for-bit equal weights in the second run of stage 1: "
                             "TRAINABLE_A, TRAINABLE_B or TRAINABLE_C; otherwise NOT_TRAINABLE. The run's word: the "
                             "TRAINABLE words joined by '+', or NOT_TRAINABLE"},
           "recipes": {k: dict(v) for k, v in L.RECIPES.items()}, "recipe_b_trigger": None,
           "segments": {}}
    for k in L.RECIPE_KEYS:
        res["segments"][L.SEG[k]] = L.new_recipe(k)
        res["segments"][L.REPLAY_SEG[k]] = {"status": L.NOT_RUN, "recipe": k, "why": "not reached"}
    res["segments"][L.SEG_BASELINE] = {"status": L.NOT_RUN, "why": "not reached"}
    res.update(extra)
    return res


def writer(clock, manifest, results_dir=None):
    """write(res): the verdict from the records, then trainability.json and manifest.json (atomic)."""
    def write(res):
        out = RESULTS_DIR if results_dir is None else Path(results_dir)
        segs = res["segments"]
        v = L.verdict({k: segs[L.SEG[k]] for k in L.RECIPE_KEYS}, {k: segs[L.REPLAY_SEG[k]] for k in L.RECIPE_KEYS})
        res["verdict"], res["verdict_record"] = v["word"], v
        res["gpu_clock_seconds"], res["written_utc"] = clock.elapsed(), R4.utc()
        res["test_guard_refused"] = list(SD._GUARD["refused"])
        manifest["clock"] = {"start_unix": clock.start, "elapsed_seconds": round(clock.elapsed(), 1),
                             "no_new_segment_after_seconds": L.SOFT_SECONDS, "hard_stop_seconds": L.HARD_SECONDS}
        manifest["segments"] = {k: s["status"] for k, s in segs.items()}
        manifest["verdict"] = v["word"]
        out.mkdir(parents=True, exist_ok=True)
        R4.write_atomic(out / TRAIN_JSON, L.dump(R4.plain(res)))
        R4.write_atomic(out / MANIFEST_JSON, L.dump(R4.plain(manifest)))
        return v
    return write


def commit_and_push(segment):
    """D1: the result files by their paths, committed and pushed (plain push; never forced, no tags)."""
    paths = [RESULTS_DIR / n for n in RESULT_NAMES if (RESULTS_DIR / n).exists()]
    git("add", "--", *[str(p) for p in paths])
    git("commit", "-m", "metrix base4b: %s on the A100 (SANDBOX: not evidence)" % segment)
    git("push", "origin", BRANCH)


# ------------------------------------------------------------------------------------------------ main

def cmd_run(a):
    pre = checks_before(a.work)
    clock = L.Clock(Path(a.work).resolve() / "clock.json")
    if not clock.may_start_segment():
        raise L.Stop("the GPU clock of %s is at %.0f s: nothing is started" % (clock.path, clock.elapsed()))
    L.start_watchdog(clock)
    R4.log("GPU clock started (%s); hard stop at %d s" % (clock.path, L.HARD_SECONDS))
    ns = argparse.Namespace(inputs=a.inputs, work=a.work, smoke=False, sim_clock=None)
    st = R6.common_setup(ns, OWNER_REL, "base4b", RESULTS_DIR, RESULTS_DIR, None, RESULT_NAMES, "%s")
    contract, fz = st["contract"], st["fz"]
    R4.log("Owner message %s committed in %s" % (OWNER_REL_2, ", ".join(R4.check_approval(False, OWNER_REL_2))))
    plan = check_plan(contract)
    t0 = time.time()
    mdir = fetch_model(st["inputs"])
    t1 = time.time()
    listed = list_files(mdir)
    t2 = time.time()
    checked = check_files(mdir, listed, pre["reference"], st["inputs"] / TOKENIZER_DIR, D.params(fz).qwen_files)
    R4.log("4B files: %d files downloaded in %.1f s, sha256 in %.1f s; equal to base_select's record; tokenizer "
           "files equal to E2B's (GPU clock %.0f s)" % (len(listed), t1 - t0, t2 - t1, clock.elapsed()))
    model_rec = {"repo": L.MODEL_REPO, "revision": L.MODEL_REVISION, "dir": str(mdir),
                 "parameters": pre["reference"]["actual_parameters"]}
    import transformers
    manifest = {"label": L.LABEL, "model": model_rec, "files": listed, "files_checked": checked,
                "seconds": {"download": round(t1 - t0, 3), "sha256": round(t2 - t1, 3)},
                "rules_line": L.RULES_LINE, "run_commit": pre["head"], "branch": BRANCH,
                "hostname": socket.gethostname(), "gpu": pre["gpu"], "device": st["device_rec"],
                "torch": torch.__version__, "transformers": transformers.__version__,
                "bitsandbytes": pre["bitsandbytes"], "python": sys.version.split()[0],
                "determinism": st["determinism"], "command": sys.argv,
                "code_sha256": {n: hashlib.sha256((HERE / n).read_bytes()).hexdigest() for n in CODE_FILES},
                "records_read": R6.records_sha256((BASE_SELECT_MANIFEST, R6.SB4_RESULT)),
                "data": st["data_rec"], "data_note": st["data_note"], "new_inputs_sha256": st["new_inputs"],
                "frozen_e2b": {"protocol_frozen": fz.record.version, "freeze_commit": fz.record.commit}}

    def load_base():
        return T.load_model(mdir, st["device"])

    ctx = R6.make_context(st, clock, None, load_base, None, None, None, None)
    n17 = R6.n_reference_sb4(R6.SB4_RESULT, ctx.d2_items, st["g_rows"], st["i_rows"])
    env = Env(contract=contract, seqs=st["seqs"], mode=st["mode"], device=st["device"], clock=clock,
              load_base=load_base, write=writer(clock, manifest), commit=commit_and_push,
              baseline=measure_n(ctx, n17, model_rec), expected_parameters=pre["reference"]["actual_parameters"])
    res = new_result({"started_utc": R4.utc(), "model": model_rec, "run_commit": pre["head"],
                      "device": st["device_rec"], "hostname": socket.gethostname(), "plan_from_contract": plan,
                      "train_sentences": {k: len(v) for k, v in st["seqs"].items()},
                      "data_note": st["data_note"]})
    v = run_segments(env, res)
    R4.log("verdict: %s%s%s" % (v["word"], "" if not v["reasons"] else " (%s)" % "; ".join(v["reasons"]),
                                "" if not v["incomplete"] else " [not measured: %s]" % "; ".join(v["incomplete"])))
    print("RESULT: DONE")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="run_base4b.py")
    ap.add_argument("--inputs", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--preflight", action="store_true")
    a = ap.parse_args(argv)
    print(L.LABEL, flush=True)
    try:
        det = set_determinism_first()                # before checks_before -> gpu_record, the first CUDA call
        print("determinism set before any CUDA operation: %s=%s" % (CP.DETERMINISM_ENV, det[CP.DETERMINISM_ENV]))
        if a.preflight:
            checks_before(a.work)
            print("RESULT: PASS")
            return 0
        return cmd_run(a)
    except L.Stop as e:
        print("STOP: %s" % e)
        print("RESULT: STOPPED")
        return 2


if __name__ == "__main__":
    sys.exit(main())
