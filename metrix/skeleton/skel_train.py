"""SANDBOX：不是证据

The training of the module of SKEL-1 (metrix/skeleton/OWNER_MESSAGE.md part A2): DIRECT's recipe with only the
module's parameters trained. Nothing here is tunable except what module_config.json fixes (the LoRA learning rate
multiple); every other number is read from the frozen E2B contract (contract_e2.load), and check_plan compares the
plan with it.

Recipe = DIRECT (E2B's F-rep4; sb16_train.DIRECT_STAGES / DIRECT_PARTS), with E2B's frozen check and stop rule:
  stage 1  E2B's F-stage1: 8 batch-1 sentences per step from the seed's stream 'stage1'; target Acq1; S_max 160;
           starts from N with the zero module (B = 0) hung on; a_0 = N's Acq1 (E2B's N DEV record);
  stage 2  E2B's F-rep4.stage2: 4 batch-2 sentences (stream 'stage2') + 4 batch-1 replay sentences (stream 'replay')
           per step; target Acq2; S_max 200; starts from the module at the end of stage 1; a new optimizer and its
           own warmup (as E2B); a_0 = the Acq2 of stage 1's end-point check. a_0 >= 4/5: 0 steps (E2B protocol 6.3
           item 5; the caller's case).
  checks   E2B's CheckSchedule with contract.checks unchanged: a coarse check (both batches) every 6 steps; after the
           first coarse check with the target >= T (2/5 in stage 1, 1/5 in stage 2) a check of the target batch at
           every step; the first of those with the target >= 4/5 is s*: the other batch is scored at s* and the stage
           stops (REACHED); a coarse check with the target >= 4/5 stops there (COARSE_JUMP); S_max without one:
           NEVER. train.checks_after_step is E2B's own code for this.
  config   E2B's frozen F through train.stage_spec / make_optimizer / lr_at: AdamW (the contract's betas and eps),
           weight decay F's (on the 2-D parameters: A and B are 2-D), warmup 30 steps per stage, gradient clipping
           1.0 over the module's gradient, token-weighted cross entropy over the step's 8 sentences
           (train.token_ce), bf16 autocast with float32 module tensors. The learning rate is NOT F's: it is
           module_config.json's learning_rate_multiple_of_F (10) x F's frozen learning rate -- an unverified default.

What is trained: the module's A and B only (list(module.parameters())). N is frozen by LoraModule.attach
(requires_grad False on every parameter of N; no parameter of N is in the optimizer). Guards of a stage: no
parameter of N requires a gradient, and after the stage no parameter of N has a new in-place version (as SB9's GROW
guard); E2B's event guard around every check (the random streams, every module tensor and optimizer state tensor
unchanged by a check).

The step (train_stage_module): the body of metrix_e2b.train.train_stage's step loop for method F, statement for
statement, with `params` = the module's parameters and the forward pass through N with the module hung on.
"""
import dataclasses
import sys
import time
from fractions import Fraction
from pathlib import Path

import torch

_HERE = Path(__file__).resolve().parent
_SANDBOX = _HERE.parent / "sandbox"
for _p in (_HERE, _SANDBOX / "sb16", _SANDBOX / "sb6"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import sb6_data as SDD                       # noqa: E402  (puts sb4, sb3 and metrix/e2b/src on sys.path)
import sb3_train as TR                       # noqa: E402
import sb16_train as CT                      # noqa: E402  (DIRECT's stages and parts; its check_plan)
import skel_module as SM                     # noqa: E402
from metrix_e2b import streams as SS         # noqa: E402
from metrix_e2b import train as T            # noqa: E402
from metrix_e2b.errors import ImplementationFail  # noqa: E402

SD = SDD.SD
SEEDS = CT.SEEDS
STAGES = dict(CT.DIRECT_STAGES)              # {1: "F-stage1", 2: "F-rep4.stage2"}
PARTS = dict(CT.DIRECT_PARTS)                # {1: (("stage1", 8),), 2: (("stage2", 4), ("replay", 4))}
STAGE_NAME = {1: "MODULE.stage1", 2: "MODULE.stage2"}
S_MAX = {1: 160, 2: 200}                     # E2B's frozen S_max of the two stages (checked by check_plan)
STEP_KIND = "step_M8"
REACHED, COARSE_JUMP, NEVER = T.REACHED, T.COARSE_JUMP, T.NEVER
ZERO_STEPS = TR.ZERO_STEPS


LR_MULTIPLE = 10                             # SKEL-1 (OWNER_MESSAGE.md A2); SKEL-1b's file has 3 (run_skel.CONFIGS)


def check_plan(contract, cfg, lr_multiple=LR_MULTIPLE):
    """The plan against the frozen contract: DIRECT's two stages are E2B's F-stage1 and F-rep4.stage2
    (sb16_train.check_plan); E2B's check rule is coarse 6 / per step / T 2/5 and 1/5 / stop 4/5; the stages' S_max
    are 160 and 200; the module's learning rate is `lr_multiple` x F's (the multiple the task of the configuration
    file fixes: 10 for SKEL-1, the default; any other value in the file is refused)."""
    CT.check_plan(contract)
    ch = contract.checks
    if (ch.coarse, ch.fine, ch.stop_level, ch.threshold[1], ch.threshold[2]) != (
            6, 1, Fraction(4, 5), Fraction(2, 5), Fraction(1, 5)):
        raise ImplementationFail("the frozen check rule %r is not E2B's coarse 6 / per step / 0.40, 0.20 / 0.80" % (
            ch,))
    for n in (1, 2):
        st = contract.stages[STAGES[n]]
        if (st.s_max, tuple(st.parts)) != (S_MAX[n], PARTS[n]):
            raise ImplementationFail("%s %r is not the module's stage %d" % (STAGES[n], st, n))
    if module_lr(contract, cfg) != cfg.lr_multiple * contract.lr["F"] or cfg.lr_multiple != lr_multiple:
        raise ImplementationFail("the module's learning rate is not %s x F's" % lr_multiple)
    return True


def module_lr(contract, cfg):
    """The module's peak learning rate: cfg.lr_multiple x E2B's frozen F learning rate (unverified default)."""
    return cfg.lr_multiple * contract.lr["F"]


def stage_spec(contract, number, seed, cfg, run=None, steps=None):
    """The StageSpec of the module's stage `number` for `seed`: E2B's stage (parts, target, S_max, weight decay,
    streams of the seed) with the module's learning rate; `steps` replaces S_max (tests)."""
    base = T.stage_spec(contract, STAGES[number], seed, run=run or "MODULE-s%d-%d" % (number, seed))
    spec = dataclasses.replace(base, stage=STAGE_NAME[number], learning_rate=module_lr(contract, cfg))
    return spec if steps is None else dataclasses.replace(spec, steps=steps)


def sentences(parts, steps):
    return CT.sentences(parts, steps)


def train_stage_module(base, module, seqs, spec, contract, mode, device, a0, on_event, checks=True, op=TR.timed,
                       log_fn=None, streams_n=None, progress=None):
    """Train `module` (attached to `base`) in place for one stage (module docstring). `seqs`: train.encode_batches;
    `a0`: the start value of the target (exact); `on_event(event)`: E2B's check / stop events (event["model"] is the
    base with the module hung on); `checks` False: no schedule, all spec.steps steps (tests). `op(kind, what)`: the
    timed-operation wrapper (sb4_limits.operation; default no limit). Returns a dict (steps_run, log, checks,
    events, outcome, s_star, stop_step, switch_step, fact_tokens, wall_seconds, trainable, base_parameters)."""
    tr = contract.v1b.training
    if not mode.smoke and torch.device(device).type != "cuda":
        raise ImplementationFail("%s mode trains only on the GPU" % mode.name)
    if spec.method != "F":
        raise ImplementationFail("%s: the module is trained with configuration F's recipe" % spec.run)
    if SM.attached_module(base) is not module:
        raise ImplementationFail("%s: the module is not attached to the base model" % spec.run)
    if checks and a0 is not None and a0 >= contract.checks.stop_level:
        raise ImplementationFail("%s: a_0 >= 4/5 trains 0 steps (the caller's case)" % spec.run)
    n_rows = streams_n or contract.streams.rows
    for k in ("batch1", "batch2"):
        if len(seqs[k]) != n_rows:
            raise ImplementationFail("%s: %s has %d training sentences, expected %d" % (spec.run, k, len(seqs[k]),
                                                                                      n_rows))
    streams = SS.StageStreams(spec.seed, spec.parts, contract.streams.purposes, n_rows)
    sched = T.CheckSchedule(contract.checks, spec.number, spec.steps, a0) if checks else None
    if progress is not None:
        progress.update(schedule=sched, trained=0)
    base_params = list(base.parameters())
    if any(p.requires_grad for p in base_params):
        raise ImplementationFail("%s: a parameter of the base model requires a gradient" % spec.run)
    base_versions = [p._version for p in base_params]
    module.requires_grad_(True)
    params = list(module.parameters())
    res = {"steps_run": 0, "log": [], "checks": [], "events": [], "outcome": None, "s_star": None,
           "stop_step": None, "switch_step": None, "fact_tokens": 0, "wall_seconds": 0.0,
           "trainable": sum(p.numel() for p in params), "base_parameters": T.count_parameters(base)}
    opt = T.make_optimizer(params, tr, spec.learning_rate, spec.weight_decay)
    base.train()
    dev_type = torch.device(device).type
    T._sync(device)
    t0 = time.perf_counter()
    paused = [0.0]

    def event(kind, s, **extra):
        """train.train_stage's event guard, on the module's parameters."""
        p0 = time.perf_counter()
        before = T._rng_state(device)
        T.release_gradients(params, device)
        versions = T._versions(params, opt)
        base.eval()
        with torch.no_grad():
            out = on_event(dict(extra, kind=kind, spec=spec, step=s, model=base))
        base.train()
        if dev_type == "cuda":
            torch.cuda.empty_cache()
        if not T._same_rng(before, T._rng_state(device)):
            raise ImplementationFail("%s: the %s event at step %d changed a random stream" % (spec.run, kind, s))
        if T._versions(params, opt) != versions:
            raise ImplementationFail("%s: the %s event at step %d changed a module tensor or the optimizer state" % (
                spec.run, kind, s))
        T._sync(device)
        sec = time.perf_counter() - p0
        paused[0] += sec
        record = dict(extra, kind=kind, step=s)
        record.update(out or {})
        record["event_seconds"] = sec
        return record

    for s in range(1, spec.steps + 1):
        with op(STEP_KIND, "%s step %d" % (spec.run, s)) as t:
            # ---- the body of metrix_e2b.train.train_stage's step loop (method F); params = the module's
            lr = T.lr_at(s, spec.learning_rate, contract.warmup)
            for g in opt.param_groups:
                g["lr"] = lr
            rows = streams.step(s)
            ids, mask = T.pad_right([seqs[b][i] for b, i in rows], tr.endoftext_id, device)
            with torch.autocast(device_type=dev_type, dtype=torch.bfloat16):
                logits = base(input_ids=ids, attention_mask=mask).logits
            ce = T.token_ce(logits, ids, mask)
            loss = ce
            entry = {"step": s, "lr": lr, "rows": [[b, i] for b, i in rows], "fact_tokens": int(mask.sum())}
            entry["ce"] = T._finite(ce.item(), "CE", spec, s)
            entry["loss"] = T._finite(loss.item(), "loss", spec, s)
            opt.zero_grad(set_to_none=True)
            loss.backward()
            gn = torch.nn.utils.clip_grad_norm_(params, tr.grad_clip_norm)
            entry["grad_norm"] = T._finite(float(gn), "gradient norm", spec, s)
            opt.step()
            T._sync(device)
            logits = ce = loss = None
            # ---- end of the step body
            if progress is not None:
                progress["trained"] = s
        entry["step_seconds"] = t["seconds"]
        for k in ("memory", "real_seconds"):
            if k in t:
                entry[k] = t[k]
        entry["seconds"] = time.perf_counter() - t0 - paused[0]
        res["fact_tokens"] += entry["fact_tokens"]
        res["log"].append(entry)
        res["steps_run"] = s
        if log_fn is not None:
            log_fn(entry)
        if sched is not None and T.checks_after_step(sched, spec, s, event, res["checks"], res["events"]):
            break
    res["wall_seconds"] = time.perf_counter() - t0 - paused[0]
    if sched is not None:
        if not sched.stopped:
            raise ImplementationFail("%s: training ended at step %d without its stop" % (spec.run, res["steps_run"]))
        res.update(switch_step=sched.switch_step, s_star=sched.s_star, outcome=sched.outcome)
    res["stop_step"] = res["steps_run"]
    T.release_gradients(params, device)
    module.requires_grad_(False)
    base.eval()
    if any(p.requires_grad for p in base_params) or [p._version for p in base_params] != base_versions:
        raise ImplementationFail("%s: a parameter of the base model was written during the stage" % spec.run)
    return res
