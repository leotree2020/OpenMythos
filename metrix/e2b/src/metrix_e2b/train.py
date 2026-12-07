"""Training of METRIX E2B: one stage of one arm and seed (protocol 5, 6, 7, 8 Z; 12 segment T; v1b 11).

A stage (contract_e2.Stage; ARM_SPACE.json stages) trains from a start model with a new optimizer (empty state) and its
own warmup (lr(s) = peak s / 30 for s <= 30, then peak; s = the optimizer step within the stage, from 1); each step takes
8 sequences from the stage's streams (streams.py: batch-2 / main part first, replay part after; token-weighted CE over
all 8, v1b B4); arm A adds lambda KL(p_N || p_theta) on 4 anchor documents (4 s + i) mod 512, i = 0..3, with N as the
base in both stages (the caller passes N's frozen copy). The rest of the v1b training contract is unchanged (AdamW,
gradient clipping 1.0, bf16 autocast with float32 master weights and optimizer state, weight decay on 2-D parameters
(B7), no gradient accumulation).

Checks (E2B protocol 6.1-6.3; CheckSchedule): after the optimizer update of a check step q the caller's on_event
("check", with check_kind) scores the learned DEV questions, each batch as its own group, and returns the values:
COARSE (both groups; {"acq1", "acq2"}), FINE (the target batch's group; its value), OTHER (the other batch's group,
once after the FINE check at s*; no decision). The schedule reads only the target (Acq1 in stages 1 and 3, Acq2 in
stage 2): coarse checks at q = 6, 12, 18, ...; after the first coarse check with T <= a < 4/5 (T: 2/5 in stage 1, 1/5
in stages 2 and 3; exact) a FINE check at every step from the next one, never back; a_0 >= T (and < 4/5): FINE checks
from step 1. s* = the first FINE check with a >= 4/5: then the OTHER scoring, "stop" (the caller saves the checkpoint
and runs the full DEV evaluation, in place) and the stage ends, REACHED (no overshoot limit). A coarse check with
a >= 4/5: "stop" (save and full evaluation as usual), the stage ends, COARSE_JUMP (NOT_REACHED). Training up to S_max
without a check with a >= 4/5: NEVER (no checkpoint, no full evaluation; no extra check at S_max). A start value
a_0 >= 4/5 is handled by the caller (0 steps; protocol 6.3 item 5). Fixed checks (Z: coarse at 6, 12, 18 of 30 steps;
the GPU trial: coarse at 6 and 12, forced FINE at 7-11 of 12 steps) decide nothing and the stage runs all its steps;
"forced" (GPU trial) after the last step. Preflight (mode.timing_only): the first preflight_steps steps, then a
COARSE and a FINE "check" (both kinds timed, protocol 12 step 2) and "preflight" (the in-training full evaluation's
memory, V1-I34).

Around every event: the gradients of the last step released and the device cache emptied; the random states and the
identity and in-place version of every parameter and optimizer state tensor must be unchanged after it, else
IMPLEMENTATION_FAIL (v1b 6.3; protocol 6.1: a check changes no parameter, gradient used later, optimizer state or random
stream). A non-finite loss, KL or gradient norm: NonFinite (ST6).

Copied from metrix/e2/src/metrix_e2/train.py (commit 45a0c52; SUBMISSION_NOTE.md) and changed for E2B only in the
check schedule and the stops (CheckSchedule, StageSpec without tau_os and with forced_fine, stage_spec, z_spec, the
check and stop part of train_stage, StageResult.switch_step); E2's copy note: copied from
metrix/e1-v1b/src/metrix_e1v1b/train.py (commit b76a77d) and rewritten for E2: the tensor, loss, optimizer, hashing,
event-guard, checkpoint (full float32 state dict) and model-loading code are v1b's (LoRA and the v1b run plan removed).
"""
import copy
import hashlib
import math
import os
import time
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path

import torch

from . import streams as SS
from .errors import ImplementationFail, ProtocolStop

ANCHOR_FILE = "anchor_text.jsonl"
REACHED, NEVER, COARSE_JUMP = "REACHED", "NEVER", "COARSE_JUMP"
COARSE, FINE, OTHER = "coarse", "fine", "other"          # the three scorings of protocol 6.1


class NonFinite(ProtocolStop):
    """Protocol 13 ST6 with section 11: a non-finite value in a training run or an evaluation stops that run; every
    curve and control is a used run, so the status is IMPLEMENTATION_FAIL."""

    def __init__(self, message, values=()):
        super().__init__("ST6", "IMPLEMENTATION_FAIL", message)
        self.values = list(values)



# ------------------------------------------------------------------------------------------ tensors and losses

def lr_at(step, peak, warmup_steps):
    """Protocol 0 / 11 (replaces B2): lr(s) = peak * s / warmup for s <= warmup, peak afterwards."""
    if step < 1:
        raise ValueError("steps are numbered from 1 (B1)")
    return peak * step / warmup_steps if step <= warmup_steps else peak


def anchor_docs(step, tr):
    """B1: documents (mul * s + i) mod n, i = 0..i_max, for step s."""
    mul, mod, imax = tr.anchor_schedule
    return [(mul * step + i) % mod for i in range(imax + 1)]


def encode_corpus(tok, rows, endoftext_id):
    """Training input (protocol 0): statement ids (no special tokens added) followed by <|endoftext|>."""
    return [tok.encode(r["text"], add_special_tokens=False) + [endoftext_id] for r in rows]


def pad_right(seqs, pad_id, device):
    n = max(len(s) for s in seqs)
    ids = torch.full((len(seqs), n), pad_id, dtype=torch.long)
    mask = torch.zeros((len(seqs), n), dtype=torch.long)
    for i, s in enumerate(seqs):
        ids[i, :len(s)] = torch.tensor(s, dtype=torch.long)
        mask[i, :len(s)] = 1
    return ids.to(device), mask.to(device)


def token_ce(logits, input_ids, attention_mask):
    """B4: token-weighted cross entropy over every non-padding target position (t >= 2); float32."""
    logp = torch.log_softmax(logits[:, :-1].float(), dim=-1)
    tgt = input_ids[:, 1:]
    m = attention_mask[:, 1:].to(logp.dtype)
    nll = -logp.gather(-1, tgt.unsqueeze(-1)).squeeze(-1)
    return (nll * m).sum() / m.sum()


def anchor_kl(logits_theta, logits_base, attention_mask):
    """Protocol 4 (Pilot section 4), arm A: [sum_x sum_{t=2..n_x} KL(p_base || p_theta)] / [sum_x (n_x - 1)],
    float32 log_softmax (B6)."""
    lt = torch.log_softmax(logits_theta[:, :-1].float(), dim=-1)
    lb = torch.log_softmax(logits_base[:, :-1].float(), dim=-1)
    kl_pos = (lb.exp() * (lb - lt)).sum(-1)
    m = attention_mask[:, 1:].to(kl_pos.dtype)
    return (kl_pos * m).sum() / m.sum()


def trainable_parameters(model):
    return [p for p in model.parameters() if p.requires_grad]


def count_parameters(model, trainable_only=False):
    """Number of scalars (parameters() lists a tied embedding / lm_head once)."""
    return sum(p.numel() for p in model.parameters() if p.requires_grad or not trainable_only)


def make_optimizer(params, tr, peak_lr, weight_decay):
    """AdamW (betas, eps of the contract); weight decay only on 2-D parameters (B7)."""
    groups = [{"params": [p for p in params if p.ndim == 2], "weight_decay": weight_decay},
              {"params": [p for p in params if p.ndim != 2], "weight_decay": 0.0}]
    return torch.optim.AdamW(groups, lr=peak_lr, betas=tr.betas, eps=tr.eps)


def state_sha256(module):
    """B25: SHA-256 over the state dict (sorted names; name, dtype, shape and the raw bytes of each tensor)."""
    h = hashlib.sha256()
    sd = module.state_dict()
    for name in sorted(sd):
        t = sd[name].detach().to("cpu").contiguous()
        h.update(name.encode("utf-8") + b"\0" + str(t.dtype).encode() + b"\0" + str(tuple(t.shape)).encode() + b"\0")
        h.update(t.reshape(-1).view(torch.uint8).numpy().tobytes())
    return h.hexdigest()


def make_base_copy(model):
    """Arm A's frozen base copy: a deep copy of the model before training, no trainable parameter, eval mode."""
    base = copy.deepcopy(model)
    base.requires_grad_(False)
    base.eval()
    if count_parameters(base, trainable_only=True):
        raise ImplementationFail("the base copy has trainable parameters")
    return base


def _finite(x, what, spec, step):
    if not math.isfinite(x):
        raise NonFinite("%s: %s is %r at step %d" % (spec.run, what, x, step), [x])
    return x


def _sync(device):
    if torch.device(device).type == "cuda":
        torch.cuda.synchronize(device)


def _rng_state(device):
    st = {"cpu": torch.get_rng_state()}
    if torch.device(device).type == "cuda":
        st["cuda"] = torch.cuda.get_rng_state(device)
    return st


def _same_rng(a, b):
    return a.keys() == b.keys() and all(torch.equal(a[k], b[k]) for k in a)


def release_gradients(params, device):
    """Review Gate ruling 2026-12-02, item 3b (v1 stage D; kept, Task Order 1.2b): before an evaluation inside the
    training loop, the gradients of the last step are set to None (the next step sets them to None before its backward
    pass anyway, so they are never read again) and the device cache is released (torch.cuda.empty_cache). The
    parameters, the optimizer state and the random streams are not touched."""
    for p in params:
        p.grad = None
    if torch.device(device).type == "cuda":
        torch.cuda.empty_cache()


def _versions(params, opt):
    """The identity and in-place version counter of every trainable parameter and every optimizer state tensor: an
    in-place change of any of them during an evaluation changes this (checked around every event)."""
    out = [(id(p), p._version) for p in params]
    for p in params:
        for k, t in sorted(opt.state.get(p, {}).items()):
            if torch.is_tensor(t):
                out.append((id(p), k, id(t), t._version))
    return out


def _memory_start(device):
    """Reset the CUDA peak counters before a step; returns memory_reserved at the reset (trial memory patch, part B
    item 3), None on the CPU."""
    if torch.device(device).type == "cuda":
        torch.cuda.synchronize(device)
        torch.cuda.reset_peak_memory_stats(device)
        return int(torch.cuda.memory_reserved(device))
    return None


def _memory_end(device, reserved_at_start=None):
    if torch.device(device).type != "cuda":
        return None
    torch.cuda.synchronize(device)
    return {"max_memory_allocated": int(torch.cuda.max_memory_allocated(device)),
            "max_memory_reserved": int(torch.cuda.max_memory_reserved(device)),
            "memory_reserved_at_start": reserved_at_start}


# ------------------------------------------------------------------------------------------------ the stage

@dataclass(frozen=True)
class StageSpec:
    """One stage to train. `stage`: the contract_e2.Stage key (or "Z" for the negative control, whose stream and steps
    are F-seq stage 2's with learning rate 0, protocol 8). `fixed_checks`: the coarse check steps of Z and of the GPU
    trial (no stop decision); `forced_fine`: the GPU trial's forced FINE check steps (protocol 12 segment T)."""
    run: str                    # record name, e.g. F-stage1-101, F-seq-101, Z-101, trial:F-stage1
    stage: str
    number: int                 # 1, 2, 3
    method: str                 # F or A
    seed: int                   # the TRAIN seed of the streams (TRIAL_SEED in the GPU trial)
    parts: tuple                # ((stream key, rows per step), ...)
    target: str                 # Acq1, Acq2, or None (Z)
    steps: int                  # S_max (Z: 30; trial: 12)
    learning_rate: float
    weight_decay: float
    fixed_checks: tuple = None  # Z: 6, 12, 18; trial: 6, 12 (coarse)
    forced_fine: tuple = None   # trial: 7-11 (FINE, target batch)
    forced_end: bool = False    # GPU trial: save + full DEV evaluation after the last step


def stage_spec(contract, key, seed, run=None):
    """The StageSpec of a contract stage for `seed`."""
    st = contract.stages[key]
    return StageSpec(run=run or "%s-%d" % (key, seed), stage=key, number=st.number, method=st.method, seed=seed,
                     parts=st.parts, target=st.target, steps=st.s_max, learning_rate=contract.lr[st.method],
                     weight_decay=contract.weight_decay[st.method])


def z_spec(contract, seed, run=None):
    """Protocol 8 Z: F-seq stage 2's stream and procedure, learning rate 0, z.steps steps, coarse checks at z.checks."""
    st = contract.stages["F-seq.stage2"]
    return StageSpec(run=run or "Z-%d" % seed, stage="Z", number=2, method="F", seed=seed, parts=st.parts, target=None,
                     steps=contract.z.steps, learning_rate=contract.z.learning_rate,
                     weight_decay=contract.weight_decay["F"], fixed_checks=tuple(contract.z.checks))


class CheckSchedule:
    """E2B protocol 6.2 and 6.3 for one stage (module docstring). `a0`: the start value of the target (protocol 6.2;
    exact). `switch_step`: the coarse check step after which a FINE check follows every step (0: from step 1, a_0 >= T;
    None: still in the coarse zone). With `fixed` (coarse steps) and `forced` (FINE steps) the checks are at those steps,
    nothing is decided and the stage runs all its steps."""

    def __init__(self, checks, number, s_max, a0, fixed=None, forced=None):
        self.c, self.number, self.s_max, self.fixed, self.forced = checks, number, s_max, fixed, tuple(forced or ())
        self.threshold = checks.threshold[number]
        if fixed is None and type(a0) is not Fraction:
            raise ImplementationFail("stage %d: the start value a_0 must be exact (got %r)" % (number, a0))
        if fixed is None and a0 >= checks.stop_level:
            raise ImplementationFail("stage %d: a_0 = %s >= 4/5 trains 0 steps (protocol 6.3 item 5; the caller's "
                                     "case)" % (number, a0))
        self.switch_step = 0 if (fixed is None and a0 >= self.threshold) else None
        self.checks = []                # (q, kind, a)
        self.stopped = False
        self.s_star = None
        self.outcome = None
        if fixed is not None and set(fixed) & set(self.forced):
            raise ImplementationFail("a step is both a fixed coarse check and a forced FINE check")

    def kind(self, q):
        """COARSE, FINE or None: the check of step q (protocol 6.2)."""
        if self.fixed is not None:
            return COARSE if q in self.fixed else (FINE if q in self.forced else None)
        if self.stopped or q < 1 or q > self.s_max:
            return None
        if self.switch_step is None:
            return COARSE if q % self.c.coarse == 0 else None
        return FINE if q > self.switch_step and (q - self.switch_step) % self.c.fine == 0 else None

    def record(self, q, kind, a):
        """Record the check value a of the target at step q (exact) and decide (protocol 6.2, 6.3)."""
        if self.stopped or kind not in (COARSE, FINE) or kind != self.kind(q):
            raise ImplementationFail("check %r at step %d is not a check of the schedule" % (kind, q))
        if self.checks and q <= self.checks[-1][0]:
            raise ImplementationFail("check at step %d after the check at step %d" % (q, self.checks[-1][0]))
        self.checks.append((q, kind, a))
        if self.fixed is not None:
            return
        if type(a) is not Fraction:
            raise ImplementationFail("check value %r at step %d is not exact (v1b 6.4 rule 9)" % (a, q))
        if kind == COARSE:
            if a >= self.c.stop_level:
                self.outcome, self.stopped = COARSE_JUMP, True
            elif a >= self.threshold:
                self.switch_step = q
        elif a >= self.c.stop_level:
            self.s_star, self.outcome, self.stopped = q, REACHED, True

    def after_step(self, s):
        """After step s and its check: the end of training at S_max without a check with a >= 4/5 is NEVER (protocol
        6.3 item 2; no extra check at S_max)."""
        if self.fixed is None and not self.stopped and s >= self.s_max:
            self.outcome, self.stopped = NEVER, True


def checks_after_step(sched, spec, s, event, checks, events):
    """The checks after training step s (E2B protocol 6.1-6.3), shared by train_stage and the scenario replay of the
    tests: the check of the schedule at s (COARSE or FINE; `event` scores it and returns its record), its decision, and
    after a stop: the other-batch scoring at s* (REACHED; P1) and the "stop" event (REACHED or COARSE_JUMP: save and
    full DEV evaluation by the caller). Returns True when the stage has stopped (REACHED, COARSE_JUMP or NEVER)."""
    kind = sched.kind(s)
    if kind is not None:
        rec = event("check", s, check_kind=kind)
        sched.record(s, kind, target_value(spec, rec) if spec.target is not None else None)
        rec["switch_step_after"] = sched.switch_step
        checks.append(rec)
    sched.after_step(s)
    if not sched.stopped:
        return False
    if sched.outcome == REACHED:
        checks.append(event("check", s, check_kind=OTHER))
    if sched.outcome in (REACHED, COARSE_JUMP):
        events.append(event("stop", s, outcome=sched.outcome))
    return True


def target_value(spec, values):
    """The check value the schedule reads: Acq1 in stages 1 and 3, Acq2 in stage 2 (a COARSE or FINE check's record
    holds the target's value under this key)."""
    key = {"Acq1": "acq1", "Acq2": "acq2"}[spec.target]
    a = values.get(key)
    if type(a) is not Fraction:
        raise ImplementationFail("%s: the check returned no exact %s: %r" % (spec.run, spec.target, a))
    return a


@dataclass
class StageResult:
    spec: StageSpec
    mode: str
    a0: object
    steps_run: int = 0
    trainable: int = 0
    params_forward: int = 0
    warmup_steps: int = 0
    log: list = field(default_factory=list)          # one dict per step (rows, lr, losses, seconds)
    checks: list = field(default_factory=list)       # one dict per check
    events: list = field(default_factory=list)       # stop / forced / preflight events
    switch_step: int = None                          # protocol 6.2: 0 (from step 1), a coarse check step, or None
    s_star: int = None
    outcome: str = None
    stop_step: int = None
    base_sha256_before: str = None                   # A: N's frozen copy
    base_sha256_after: str = None
    fact_tokens: int = 0
    anchor_tokens: int = 0
    wall_seconds: float = 0.0
    notes: list = field(default_factory=list)


def encode_batches(tok, batch_rows, endoftext_id):
    """{"batch1": [ids], "batch2": [ids]}: each batch's training sentences (train_F rows of the batch in train_F
    order; protocol 2.3) as training sequences."""
    return {k: encode_corpus(tok, rows, endoftext_id) for k, rows in batch_rows.items()}


def train_stage(model, seqs, spec, contract, mode, device, a0, on_event, base=None, anchors=None, step_memory=False,
                log_fn=None, checks=True, streams_n=None):
    """Train `model` in place for one stage (module docstring). `seqs`: encode_batches(); `a0`: the start value of
    the target (exact; None for a fixed schedule); `base`, `anchors`: arm A (N's frozen copy; the anchor id lists).
    `checks` False: no check at all (the second run of the equality check E1). Every check event carries check_kind
    (COARSE, FINE, OTHER); every check record keeps it. Returns StageResult."""
    tr = contract.v1b.training
    if not mode.smoke and torch.device(device).type != "cuda":
        raise ImplementationFail("%s mode trains only on the GPU (protocol 0)" % mode.name)
    if spec.method == "A" and (base is None or anchors is None):
        raise ImplementationFail("%s: arm A needs N's frozen copy and the anchor documents" % spec.run)
    if spec.method != "A" and base is not None:
        raise ImplementationFail("%s: only arm A has a base copy" % spec.run)
    if a0 is not None and a0 >= contract.checks.stop_level and spec.fixed_checks is None:
        raise ImplementationFail("%s: a_0 >= 4/5 trains 0 steps (protocol 6.3 item 5; the caller's case)" % spec.run)
    if spec.forced_end and spec.fixed_checks is None:
        raise ImplementationFail("%s: a forced end belongs to a fixed schedule (the GPU trial)" % spec.run)
    n_rows = streams_n or contract.streams.rows
    for k in ("batch1", "batch2"):
        if len(seqs[k]) != n_rows:
            raise ImplementationFail("%s: %s has %d training sentences, the protocol %d" % (spec.run, k, len(seqs[k]), n_rows))
    streams = SS.StageStreams(spec.seed, spec.parts, contract.streams.purposes, n_rows)
    sched = None
    if checks and not mode.timing_only:
        sched = CheckSchedule(contract.checks, spec.number, spec.steps, a0, fixed=spec.fixed_checks,
                              forced=spec.forced_fine)
    steps = mode.preflight_steps if mode.timing_only else spec.steps
    model.requires_grad_(True)
    params = trainable_parameters(model)
    result = StageResult(spec=spec, mode=mode.name, a0=a0, trainable=count_parameters(model, True),
                         params_forward=count_parameters(model), warmup_steps=contract.warmup)
    if base is not None:
        result.base_sha256_before = state_sha256(base)
        if len(anchors) != tr.anchor_n_docs:
            raise ImplementationFail("anchor_text.jsonl has %d documents, the protocol %d" % (len(anchors), tr.anchor_n_docs))
    opt = make_optimizer(params, tr, spec.learning_rate, spec.weight_decay)
    model.train()
    dev_type = torch.device(device).type
    _sync(device)
    t0 = time.perf_counter()
    paused = [0.0]

    def event(kind, s, **extra):
        p0 = time.perf_counter()
        before = _rng_state(device)
        release_gradients(params, device)
        versions = _versions(params, opt)
        model.eval()
        with torch.no_grad():
            out = on_event(dict(extra, kind=kind, spec=spec, step=s, model=model))
        model.train()
        if dev_type == "cuda":
            torch.cuda.empty_cache()
        if not _same_rng(before, _rng_state(device)):
            raise ImplementationFail("%s: the %s event at step %d changed a random stream (protocol 6.1)" % (
                spec.run, kind, s))
        if _versions(params, opt) != versions:
            raise ImplementationFail("%s: the %s event at step %d changed a parameter or the optimizer state "
                                     "(protocol 6.1)" % (spec.run, kind, s))
        _sync(device)
        sec = time.perf_counter() - p0
        paused[0] += sec
        record = dict(extra, kind=kind, step=s)
        record.update(out or {})
        record["event_seconds"] = sec
        return record

    for s in range(1, steps + 1):
        reserved0 = _memory_start(device) if step_memory else None
        s0 = time.perf_counter()
        lr = lr_at(s, spec.learning_rate, contract.warmup)
        for g in opt.param_groups:
            g["lr"] = lr
        rows = streams.step(s)
        ids, mask = pad_right([seqs[b][i] for b, i in rows], tr.endoftext_id, device)
        with torch.autocast(device_type=dev_type, dtype=torch.bfloat16):
            logits = model(input_ids=ids, attention_mask=mask).logits
        ce = token_ce(logits, ids, mask)
        loss = ce
        entry = {"step": s, "lr": lr, "rows": [[b, i] for b, i in rows], "fact_tokens": int(mask.sum())}
        if base is not None:
            docs = anchor_docs(s, tr)
            a_ids, a_mask = pad_right([anchors[d] for d in docs], tr.endoftext_id, device)
            with torch.no_grad(), torch.autocast(device_type=dev_type, dtype=torch.bfloat16):
                lb = base(input_ids=a_ids, attention_mask=a_mask).logits
            with torch.autocast(device_type=dev_type, dtype=torch.bfloat16):
                lt = model(input_ids=a_ids, attention_mask=a_mask).logits
            kl = anchor_kl(lt, lb, a_mask)
            loss = ce + contract.anchor_lambda * kl
            entry.update({"anchor_docs": docs, "anchor_tokens": int(a_mask.sum()), "kl": _finite(kl.item(), "KL", spec, s)})
            result.anchor_tokens += entry["anchor_tokens"]
        entry["ce"] = _finite(ce.item(), "CE", spec, s)
        entry["loss"] = _finite(loss.item(), "loss", spec, s)
        opt.zero_grad(set_to_none=True)
        loss.backward()
        gn = torch.nn.utils.clip_grad_norm_(params, tr.grad_clip_norm)
        entry["grad_norm"] = _finite(float(gn), "gradient norm", spec, s)
        opt.step()
        _sync(device)
        logits = ce = loss = lb = lt = kl = None
        entry["step_seconds"] = time.perf_counter() - s0
        entry["seconds"] = time.perf_counter() - t0 - paused[0]
        if step_memory:
            entry["memory"] = _memory_end(device, reserved0)
        result.fact_tokens += entry["fact_tokens"]
        result.log.append(entry)
        result.steps_run = s
        result.wall_seconds = entry["seconds"]
        if log_fn is not None:
            log_fn(entry)
        if mode.timing_only:
            if s == steps:
                result.checks.append(event("check", s, check_kind=COARSE))
                result.checks.append(event("check", s, check_kind=FINE))
                result.events.append(event("preflight", s))
            continue
        if sched is not None and checks_after_step(sched, spec, s, event, result.checks, result.events):
            break
        if sched is not None and spec.forced_end and s == steps:
            result.events.append(event("forced", s))
    result.wall_seconds = time.perf_counter() - t0 - paused[0]
    if sched is not None:
        if spec.fixed_checks is None:
            if not sched.stopped:
                raise ImplementationFail("%s: training ended at step %d without the stop of protocol 6.3" % (
                    spec.run, result.steps_run))
            result.switch_step = sched.switch_step
            result.s_star, result.outcome, result.stop_step = sched.s_star, sched.outcome, result.steps_run
        else:
            if result.steps_run != spec.steps:
                raise ImplementationFail("%s: a fixed schedule runs all %d steps (ran %d)" % (
                    spec.run, spec.steps, result.steps_run))
            result.stop_step = result.steps_run
    else:
        result.stop_step = result.steps_run
    model.eval()
    if base is not None:
        result.base_sha256_after = state_sha256(base)
        if result.base_sha256_after != result.base_sha256_before:
            raise ImplementationFail("%s: N's frozen copy changed during training" % spec.run)
    return result


def draws(spec, contract, stop_step, streams_n=None):
    """Protocol 5.3: {batch-1 row: times drawn by the replay stream in steps 1..stop_step} (F-rep4, F-rep1)."""
    st = SS.StageStreams(spec.seed, spec.parts, contract.streams.purposes, streams_n or contract.streams.rows)
    return st.draws("replay", stop_step)


# ------------------------------------------------------------------------------------------------- checkpoints

def checkpoint_name(run, step):
    return "%s-step%03d" % (run, step)


def save_checkpoint(model, run, step, ckpt_dir, disk_check=None):
    """Save the full float32 state dict of `run` at `step` (protocol 5.1: only where 6.3 says; no optimizer state).
    Written to a temporary file and renamed; ST18 (disk_check) before. Returns {name, path, run, step, state_sha256,
    bytes, seconds}. Nothing is deleted or overwritten."""
    if disk_check is not None:
        disk_check(ckpt_dir)
    d = Path(ckpt_dir)
    d.mkdir(parents=True, exist_ok=True)
    name = checkpoint_name(run, step)
    path = d / ("%s.pt" % name)
    if path.exists():
        raise ImplementationFail("checkpoint %s exists; checkpoints are not overwritten" % path)
    t0 = time.perf_counter()
    sd = model.state_dict()
    if any(t.dtype != torch.float32 for t in sd.values() if t.is_floating_point()):
        raise ImplementationFail("a full checkpoint is float32 (v1b 6.7)")
    tmp = path.with_suffix(".pt.tmp")
    torch.save({"kind": "full", "state_dict": sd}, tmp)
    os.replace(tmp, path)
    return {"name": name, "path": str(path), "run": run, "step": step, "state_sha256": state_sha256(model),
            "bytes": path.stat().st_size, "seconds": time.perf_counter() - t0}


def reload_checkpoint(path, load_base):
    """Rebuild the model of a checkpoint: load_base() returns a fresh base model (N); the state dict is loaded
    (strict). Returns (model in eval mode, state_sha256)."""
    payload = torch.load(path, map_location="cpu", weights_only=True)
    if payload.get("kind") != "full":
        raise ImplementationFail("%s: unknown checkpoint kind %r" % (path, payload.get("kind")))
    model = load_base()
    model.load_state_dict(payload["state_dict"], strict=True)
    model.eval()
    return model, state_sha256(model)


def tensors_equal(model_a, model_b):
    """Protocol 8 Z (i): every parameter tensor of the two models numerically equal (torch.equal; -0.0 == +0.0).
    Returns the names that differ."""
    sa, sb = model_a.state_dict(), model_b.state_dict()
    if sorted(sa) != sorted(sb):
        return sorted(set(sa) ^ set(sb))
    return [n for n in sorted(sa) if not torch.equal(sa[n].detach().cpu(), sb[n].detach().cpu())]


# ------------------------------------------------------------------------------------------- model loading

def load_model(model_dir, device):
    """The pinned model in float32 from a local snapshot directory (formal mode, on the A100; stage C);
    attn_implementation='eager' (B21)."""
    from transformers import AutoModelForCausalLM
    m = AutoModelForCausalLM.from_pretrained(str(model_dir), dtype=torch.float32, attn_implementation="eager",
                                             local_files_only=True)
    return m.to(device).eval()
