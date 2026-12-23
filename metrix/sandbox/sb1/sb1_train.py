"""SANDBOX：不是证据

SB1 training (metrix/sandbox/sb1/OWNER_MESSAGE.md, part 二 items 2-7): the check schedule of the two stages, the
three arms, the time and memory limits.

One arm (seed 707; F-seq, F-replay, A-seq in this order):
  the base model loaded afresh (no checkpoint is written or read);
  stage 1: batch 1's training sentences only, a fresh optimizer with warmup, until Acq1 >= 0.80 (first check) or 240
           steps; then a full DEV evaluation;
  stage 2: a fresh optimizer (warmup again, every other hyperparameter unchanged), batch 2's sentences (F-replay: each
           batch of 8 = 4 sentences of batch 2 + 4 of batch 1), until Acq2 >= 0.80 (first check; then a full DEV
           evaluation) or 240 steps (then that one full DEV evaluation stands for both later moments); after the first
           Acq2 >= 0.80, 60 more steps, then a full DEV evaluation.
  checks: a < 0.50 (a = Acq of the stage's target batch) every 12 steps, from the first check with a >= 0.50 every 6
          steps (the v1b two-stage rule with these intervals: it stays fine-grained even if a falls back); within the 60
          steps after reaching 0.80 every 12 steps. Every check computes Acq1 and Acq2 together (one scoring of the
          DEV-QA questions of the 240 learned facts, as the v1b check, split by batch).

The training step, the losses (token-weighted CE; A: + lambda KL(p_base || p_theta) on the anchor documents of the v1b
anchor schedule, the base copy being N for both stages), the optimizer (AdamW, weight decay on 2-D parameters), the
learning-rate schedule (linear warmup over the contract's warmup steps, then constant), bfloat16 autocast, gradient
clipping, the sentence encoding and the guard around every check and evaluation (gradients released and the device
cache emptied before; random streams, parameters and optimizer state unchanged) are those of metrix_e1v1b.train; the
values come from the v1b contract (methods F and A). Orders: train.pass_batches with rng_rule(707, purpose), purposes
'sb1:stage1:order:<k>', 'sb1:stage2:order:<k>' (stage 2 of every arm, F-replay slicing the same permutation by 4) and
'sb1:replay:batch1:<k>' (F-replay's batch-1 sentences, one permutation per cycle through the 120 sentences). The anchor
schedule restarts with the step numbers of each stage.

Limits: the GPU clock starts right before the first model load. Above 55 minutes no new arm and no new full evaluation
starts (the run ends normally with what it has); no step, check or evaluation starts that would end after 60 minutes
by the largest time measured so far for its kind (x 1.5; a conservative default before the first measurement).
max_memory_reserved above 0.80 of the device's memory at any check point (after every step, check and evaluation):
stop, results written.
"""
import gc
import math
import time
from dataclasses import dataclass, field
from fractions import Fraction

import torch

import sb1_data as SD   # noqa: F401  (puts the v1b package on sys.path)
from metrix_e1v1b import evaluate as E
from metrix_e1v1b import stats as S
from metrix_e1v1b import train as T

SEED = 707
ARMS = (("F-seq", "F", False), ("F-replay", "F", True), ("A-seq", "A", False))
SWITCH = Fraction(1, 2)
STOP_LEVEL = Fraction(4, 5)
SOFT_SECONDS = 55 * 60
HARD_SECONDS = 60 * 60
MEMORY_FRACTION = Fraction(4, 5)
SAFETY = 1.5
DEFAULT_ESTIMATE = {"load": 120.0, "step": 10.0, "check": 120.0, "eval": 600.0}


@dataclass(frozen=True)
class Plan:
    """The step numbers of one SB1 run. Formal: the values of OWNER_MESSAGE.md part 二 item 3 and the v1b contract
    (batch 8, warmup 30 steps). Smoke: shortened (part 二 item 9: the steps may be shortened)."""
    s_max: int
    coarse: int
    fine: int
    post_steps: int
    post_interval: int
    batch: int
    warmup: int
    eval_batch_size: int


def formal_plan(contract):
    return Plan(s_max=240, coarse=12, fine=6, post_steps=60, post_interval=12, batch=contract.methods["F"].batch,
                warmup=contract.training.warmup_steps, eval_batch_size=E.BATCH_SIZE)


SMOKE_PLAN = Plan(s_max=24, coarse=4, fine=2, post_steps=8, post_interval=4, batch=8, warmup=3, eval_batch_size=16)


# ------------------------------------------------------------------------------------------------ check schedule

class StageSchedule:
    """The check steps of one stage, decided from the check values of its target batch (exact fractions)."""

    def __init__(self, plan, post):
        self.plan, self.post = plan, post
        self.q0 = None          # first check with a >= 0.50
        self.reach = None       # first check with a >= 0.80
        self.checks = []

    @property
    def max_steps(self):
        return self.plan.s_max + (self.plan.post_steps if self.post else 0)

    def is_check(self, q):
        p = self.plan
        if self.reach is not None:
            return self.post and self.reach < q <= self.reach + p.post_steps and (q - self.reach) % p.post_interval == 0
        if q < 1 or q > p.s_max:
            return False
        if self.q0 is None:
            return q % p.coarse == 0
        return q > self.q0 and (q - self.q0) % p.fine == 0

    def record(self, q, a):
        """Register the target batch's value at check step q; returns True when this check first reaches 0.80."""
        if type(a) is not Fraction:
            raise TypeError("check values are exact fractions")
        if not self.is_check(q) or self.done:
            raise ValueError("step %d is not a check step of this stage" % q)
        self.checks.append((q, a))
        if self.reach is None:
            if self.q0 is None and a >= SWITCH:
                self.q0 = q
            if a >= STOP_LEVEL:
                self.reach = q
                return True
        return False

    @property
    def done(self):
        if not self.checks:
            return False
        q, _ = self.checks[-1]
        if self.reach is None:
            return q >= self.plan.s_max
        return q >= self.reach + (self.plan.post_steps if self.post else 0)


# ---------------------------------------------------------------------------------------------- limits

class TimeLimit(Exception):
    pass


class MemoryLimit(Exception):
    pass


class Guard:
    """The GPU clock (seconds since start(); `now` injectable for tests) and the memory rule. `memory` returns the
    current max_memory_reserved and the device's total memory (None on the CPU)."""

    def __init__(self, now=time.monotonic, memory=None, soft=SOFT_SECONDS, hard=HARD_SECONDS):
        self.now, self.soft, self.hard = now, soft, hard
        self.t0 = None
        self.memory = memory if memory is not None else cuda_memory
        self.largest = {}
        self.peak_reserved = 0
        self.total_memory = None

    def start(self):
        if self.t0 is None:
            self.t0 = self.now()

    def seconds(self):
        return 0.0 if self.t0 is None else self.now() - self.t0

    def observe(self, kind, seconds):
        self.largest[kind] = max(self.largest.get(kind, 0.0), seconds)

    def estimate(self, kind):
        return SAFETY * self.largest[kind] if kind in self.largest else DEFAULT_ESTIMATE[kind]

    def may_start(self, kind, what):
        """Before an arm (kind 'load'), a full evaluation ('eval'), a check ('check') or a step ('step')."""
        t = self.seconds()
        if kind in ("load", "eval") and t > self.soft:
            raise TimeLimit("%s not started: GPU clock %.0f s > %d s" % (what, t, self.soft))
        if t + self.estimate(kind) > self.hard:
            raise TimeLimit("%s not started: GPU clock %.0f s + %.0f s (estimate) > %d s" % (
                what, t, self.estimate(kind), self.hard))

    def check_memory(self, what):
        got = self.memory()
        if got is None:
            return
        reserved, total = got
        self.total_memory = total
        self.peak_reserved = max(self.peak_reserved, reserved)
        if reserved > MEMORY_FRACTION * total:
            raise MemoryLimit("%s: max_memory_reserved %d > 0.80 x %d" % (what, reserved, total))


def cuda_memory():
    if not torch.cuda.is_available() or not torch.cuda.is_initialized():
        return None
    return int(torch.cuda.max_memory_reserved()), int(torch.cuda.get_device_properties(0).total_memory)


def memory_peaks(device):
    if torch.device(device).type != "cuda":
        return None
    torch.cuda.synchronize(device)
    return {"max_memory_allocated": int(torch.cuda.max_memory_allocated(device)),
            "max_memory_reserved": int(torch.cuda.max_memory_reserved(device))}


def reset_peaks(device):
    if torch.device(device).type == "cuda":
        torch.cuda.synchronize(device)
        torch.cuda.reset_peak_memory_stats(device)


def sync(device):
    if torch.device(device).type == "cuda":
        torch.cuda.synchronize(device)


# ------------------------------------------------------------------------------------------------- orders

def stage_order(n_rows, batch, passes, purpose):
    """[(step, pass, row indices)] from train.schedule (one permutation per pass, consecutive slices)."""
    return T.schedule(n_rows, batch, SEED, passes, purpose)


def replay_order(n2, n1, batch, steps):
    """F-replay stage 2: per step (batch // 2 indices into batch 2's rows, batch // 2 into batch 1's rows). Batch 2:
    the permutations of 'sb1:stage2:order:<k>' sliced by batch // 2; batch 1: the permutations of
    'sb1:replay:batch1:<k>' (one per cycle) sliced by batch // 2."""
    half = batch // 2
    if 2 * half != batch:
        raise ValueError("the replay batch must be even")
    b2 = stage_order(n2, half, -(-steps * half // n2), "sb1:stage2:order:<k>")
    b1 = stage_order(n1, half, -(-steps * half // n1), "sb1:replay:batch1:<k>")
    return [(s, b2[s - 1][1], b2[s - 1][2], b1[s - 1][2]) for s in range(1, steps + 1)]


# ------------------------------------------------------------------------------------------------- one arm

@dataclass
class ArmContext:
    """What every arm shares: contract, plan, tokenizer, data rows, the two batches, device, guard, the base-model
    loader, the evaluation mode of metrix_e1v1b, N's evaluation, the smoke designer (None in formal runs), log."""
    contract: object
    plan: Plan
    tok: object
    rows: dict
    batches: dict
    device: str
    guard: Guard
    load_base: object
    eval_mode: object
    templates: list
    n_eval: object = None
    n_fs: object = None
    designer: object = None
    summarize: object = None
    log: object = print
    learned_questions: list = field(default_factory=list)


def acq_by_batch(qa_rows, batches):
    """Acq1, Acq2: the v1b Acq (mean over the batch's facts of the fact Score on its DEV-QA questions; exact)."""
    sc = S.fact_scores(qa_rows)
    return S.acc(sc, batches["batch1"]), S.acc(sc, batches["batch2"])


def run_arm(ctx, name, code, replay, out):
    """Run one arm, filling `out` (the arm's result dict) as it goes, so that a stop leaves what was done. Raises
    TimeLimit / MemoryLimit (out["ended"] set) or any error."""
    c, plan, dev, g = ctx.contract, ctx.plan, ctx.device, ctx.guard
    m, tr = c.methods[code], c.training
    out.update({"arm": name, "code": code, "replay": replay, "seed": SEED, "learning_rate": m.learning_rate,
                "weight_decay": m.weight_decay, "anchor_lambda": m.anchor_lambda, "batch": plan.batch,
                "warmup_steps": plan.warmup, "checks": [], "evaluations": [], "stages": {}, "ended": None})
    out["gpu_seconds_start"] = g.seconds()
    model = base = params = None
    stage1_acq1 = []
    try:
        g.may_start("load", "arm %s" % name)
        reset_peaks(dev)
        torch.manual_seed(SEED)
        t_load = time.perf_counter()
        model = ctx.load_base()
        g.observe("load", time.perf_counter() - t_load)
        g.check_memory("%s base model load" % name)
        model.requires_grad_(True)
        params = T.trainable_parameters(model)
        base = T.make_base_copy(model) if code == "A" else None
        anchors = [r["ids"] for r in ctx.rows["anchor_text.jsonl"]] if code == "A" else None
        if anchors is not None and len(anchors) != tr.anchor_n_docs:
            raise ValueError("%d anchor documents, the contract %d" % (len(anchors), tr.anchor_n_docs))
        train_F = ctx.rows["train_F.jsonl"]
        seqs = {b: T.encode_corpus(ctx.tok, SD.batch_rows(train_F, ctx.batches[b]), tr.endoftext_id)
                for b in ("batch1", "batch2")}
        for b in ("batch1", "batch2"):
            if len(seqs[b]) != len(ctx.batches[b]):
                raise ValueError("%s: %d training sentences for %d facts" % (b, len(seqs[b]), len(ctx.batches[b])))
        for stage in (1, 2):
            target = "batch1" if stage == 1 else "batch2"
            sched = StageSchedule(plan, post=stage == 2)
            steps = sched.max_steps
            if stage == 2 and replay:
                order = [(s, k, ("batch2", i2), ("batch1", i1))
                         for s, k, i2, i1 in replay_order(len(seqs["batch2"]), len(seqs["batch1"]), plan.batch, steps)]
            else:
                spp = len(seqs[target]) // plan.batch
                order = [(s, k, (target, idx)) for s, k, idx in
                         stage_order(len(seqs[target]), plan.batch, -(-steps // spp), "sb1:stage%d:order:<k>" % stage)]
            opt = T.make_optimizer(params, tr, m.learning_rate, m.weight_decay)
            st = {"steps": 0, "train_seconds": 0.0, "fact_tokens": 0, "anchor_tokens": 0, "check_seconds": 0.0,
                  "eval_seconds": 0.0, "reached_step": None, "q0": None, "stop_reason": None, "log": []}
            out["stages"][str(stage)] = st
            model.train()
            t_stage = time.perf_counter()

            def event(fn, kind, s):
                before = T._rng_state(dev)
                T.release_gradients(params, dev)
                versions = T._versions(params, opt)
                model.eval()
                t0 = time.perf_counter()
                with torch.no_grad():
                    res = fn()
                sync(dev)
                sec = time.perf_counter() - t0
                model.train()
                if torch.device(dev).type == "cuda":
                    torch.cuda.empty_cache()
                if not T._same_rng(before, T._rng_state(dev)) or T._versions(params, opt) != versions:
                    raise RuntimeError("%s: the %s at stage %d step %d changed a random stream, a parameter or the "
                                       "optimizer state" % (name, kind, stage, s))
                g.observe(kind, sec)
                g.check_memory("%s %s stage %d step %d" % (name, kind, stage, s))
                return res, sec

            def full_eval(s, moments):
                g.may_start("eval", "%s full DEV evaluation at stage %d step %d" % (name, stage, s))
                ev, sec = event(lambda: E.evaluate_model(model, ctx.tok, ctx.rows, ctx.templates, c.evaluation,
                                                         ctx.eval_mode, dev, split="dev", parts=E.DEV_PARTS,
                                                         batch_size=plan.eval_batch_size),
                                "eval", s)
                st["eval_seconds"] += sec
                a1, a2 = acq_by_batch(ev["qa"], ctx.batches)
                summary = ctx.summarize(ev)
                out["evaluations"].append({"moments": moments, "stage": stage, "step": s, "seconds": sec,
                                           "acq1_full_evaluation": a1, "acq2_full_evaluation": a2,
                                           "gpu_seconds": g.seconds(), "summary": summary})
                ctx.log("%s: full DEV evaluation (%s) at stage %d step %d in %.1f s; D1-diff %.5f, D2 %s" % (
                    name, "+".join(moments), stage, s, sec, summary["damage"]["D1-diff"]["dnll"],
                    summary["damage"]["D2"]["damage"]))

            for item in order:
                s, k = item[0], item[1]
                if s > steps:
                    break
                g.may_start("step", "%s stage %d step %d" % (name, stage, s))
                s0 = time.perf_counter()
                lr = T.lr_at(s, m.learning_rate, plan.warmup)
                for grp in opt.param_groups:
                    grp["lr"] = lr
                batch = [seqs[b][i] for b, idx in item[2:] for i in idx]
                ids, mask = T.pad_right(batch, tr.endoftext_id, dev)
                dev_type = torch.device(dev).type
                with torch.autocast(device_type=dev_type, dtype=torch.bfloat16):
                    logits = model(input_ids=ids, attention_mask=mask).logits
                ce = T.token_ce(logits, ids, mask)
                loss = ce
                entry = {"step": s, "pass": k, "lr": lr, "fact_tokens": int(mask.sum())}
                if base is not None:
                    docs = T.anchor_docs(s, tr)
                    a_ids, a_mask = T.pad_right([anchors[d] for d in docs], tr.endoftext_id, dev)
                    with torch.no_grad(), torch.autocast(device_type=dev_type, dtype=torch.bfloat16):
                        lb = base(input_ids=a_ids, attention_mask=a_mask).logits
                    with torch.autocast(device_type=dev_type, dtype=torch.bfloat16):
                        lt = model(input_ids=a_ids, attention_mask=a_mask).logits
                    kl = T.anchor_kl(lt, lb, a_mask)
                    loss = ce + m.anchor_lambda * kl
                    entry["kl"] = float(kl.item())
                    entry["anchor_tokens"] = int(a_mask.sum())
                    st["anchor_tokens"] += entry["anchor_tokens"]
                    lb = lt = kl = None
                entry["ce"], entry["loss"] = float(ce.item()), float(loss.item())
                opt.zero_grad(set_to_none=True)
                loss.backward()
                entry["grad_norm"] = float(torch.nn.utils.clip_grad_norm_(params, tr.grad_clip_norm))
                bad = [key for key in ("ce", "loss", "grad_norm", "kl") if key in entry and not math.isfinite(entry[key])]
                if bad:
                    raise T.NonFinite("%s stage %d step %d: non-finite %s" % (name, stage, s, bad))
                opt.step()
                sync(dev)
                logits = ce = loss = None
                sec = time.perf_counter() - s0
                g.observe("step", sec)
                g.check_memory("%s stage %d step %d" % (name, stage, s))
                entry["seconds"] = sec
                st["log"].append(entry)
                st["steps"], st["train_seconds"] = s, st["train_seconds"] + sec
                st["fact_tokens"] += entry["fact_tokens"]
                if not sched.is_check(s):
                    continue
                g.may_start("check", "%s check at stage %d step %d" % (name, stage, s))
                qa, sec = event(lambda: E.score_qa(model, ctx.tok, ctx.learned_questions, ctx.rows["candidates.json"],
                                                   ctx.rows["facts.jsonl"], c.evaluation, dev,
                                                   E.part_batch_sizes(plan.eval_batch_size)["qa"]), "check", s)
                st["check_seconds"] += sec
                a1, a2 = acq_by_batch(qa, ctx.batches)
                rec = {"stage": stage, "step": s, "acq1": a1, "acq2": a2, "seconds": sec, "gpu_seconds": g.seconds()}
                if ctx.designer is not None:
                    rec.update(acq1_measured=a1, acq2_measured=a2)
                    rec["acq1"], rec["acq2"] = ctx.designer(name, stage, s, stage1_acq1)
                    rec["designed"] = "SMOKE: designed check values (not measured); the measured ones are *_measured"
                out["checks"].append(rec)
                reached = sched.record(s, rec["acq1"] if stage == 1 else rec["acq2"])
                if stage == 1:
                    stage1_acq1[:] = [rec["acq1"]]
                ctx.log("%s stage %d step %d: Acq1 %s, Acq2 %s (check %.1f s; GPU clock %.0f s)" % (
                    name, stage, s, rec["acq1"], rec["acq2"], sec, g.seconds()))
                if reached and stage == 2:
                    st["reached_step"] = s
                    full_eval(s, ["stage2_reach"])
                if sched.done:
                    break
            if not sched.done:
                raise RuntimeError("%s stage %d ended at step %d without its stop" % (name, stage, st["steps"]))
            st["q0"] = sched.q0
            if stage == 1:
                st["reached_step"] = sched.reach
                st["stop_reason"] = "Acq1 >= 0.80" if sched.reach is not None else "240 steps"
                full_eval(st["steps"], ["stage1_end"])
            elif sched.reach is None:
                st["stop_reason"] = "240 steps without Acq2 >= 0.80"
                full_eval(st["steps"], ["stage2_reach", "stage2_end"])
            else:
                st["stop_reason"] = "Acq2 >= 0.80 at step %d + %d steps" % (sched.reach, plan.post_steps)
                full_eval(st["steps"], ["stage2_end"])
            st["stage_seconds"] = time.perf_counter() - t_stage
            del opt
        out["ended"] = "complete"
    except TimeLimit as e:
        out["ended"] = "time limit: %s" % e
        raise
    except MemoryLimit as e:
        out["ended"] = "memory limit: %s" % e
        raise
    except Exception as e:
        out["ended"] = "error: %s: %s" % (type(e).__name__, e)
        raise
    finally:
        out["memory"] = memory_peaks(dev)
        out["gpu_seconds_end"] = g.seconds()
        out["gpu_seconds"] = out["gpu_seconds_end"] - out["gpu_seconds_start"]
        del model, base, params
        gc.collect()
        if torch.device(dev).type == "cuda":
            torch.cuda.empty_cache()
    return out
