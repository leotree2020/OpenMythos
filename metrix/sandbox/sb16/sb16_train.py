"""SANDBOX：不是证据

The two procedures of SB16 / SB17 (metrix/sandbox/sb16/OWNER_MESSAGE.md part A; SB17 imports this module): their
stages, their streams, the training step and CONS's check and stop rule. Nothing here is tunable: every number comes
from the frozen E2B contract (contract_e2.load) or from the Owner message, and check_plan compares the two.

Configuration (both procedures): E2B's frozen F (ARM_SPACE.json configs.F and training_contract through
metrix_e2b.train.stage_spec / make_optimizer / lr_at: learning rate, warmup 30 steps, weight decay, AdamW, gradient
clipping, token-weighted cross entropy over the step's sentences, bf16 autocast with float32 master weights).

DIRECT (A1; the control; SB16): E2B's F-rep4 as it is. Stage 1 = F-stage1 (parts (("stage1", 8),): 8 batch-1
sentences per step); stage 2 = F-rep4.stage2 (parts (("stage2", 4), ("replay", 4)): 4 batch-2 sentences + 4 batch-1
sentences per step), a new optimizer and its own warmup at the start of each stage (E2B). SB16 replays both stages
without checks to the stop steps of E2B's DEV run records (direct_specs).

CONS (A2; SB17): from N, one stage. Each step 12 sentences = 6 batch-1 sentences + 6 batch-2 sentences, in this
order (CONS_PARTS = (("stage1", 6), ("stage2", 6))). The two streams are E2B's own streams of the seed
(metrix_e2b.streams.Stream; DATA_MANIFEST.json seeds.purposes stream_rule), taken 6 at a time instead of 8 or 4:
  batch 1: purpose 'e2:stage1:order:<k>' (the stream DIRECT's stage 1 takes 8 at a time);
  batch 2: purpose 'e2:stage2:order:<k>' (the stream DIRECT's stage 2 takes 4 at a time).
A stream over the 120 training sentences of a batch is the permutations P_k = rng_rule(seed, purpose with <k> =
k).shuffle(list(range(120))), k = 1, 2, ..., joined; step s takes its positions 6 (s - 1) .. 6 s - 1. So each batch
is shuffled by its fixed seed and purpose and taken round after round (20 steps a round; round k has its own
permutation P_k, as every E2B stream), 300 steps = 15 rounds. One new optimizer, one warmup (steps 1..30).

CONS's checks (A2; ConsSchedule = E2B's CheckSchedule reading min(Acq1, Acq2), with the every-step interval replaced
by 3): every check scores BOTH batches (E2B's coarse check: pipeline.check_groups(COARSE)). Coarse checks at steps 6,
12, 18, ...; after the first coarse check with 2/5 <= min(Acq1, Acq2) < 4/5 a check every 3 steps from that step on
(never back); the first check with Acq1 >= 4/5 and Acq2 >= 4/5 (min >= 4/5) stops: REACHED (a 3-step check; s*) or
COARSE_JUMP (a coarse check; stop there). S_max 300: without such a check the end point is step 300 (NEVER); step 300
is on both grids (300 = 6 x 50; a switch step q is a multiple of 6, so 300 - q is a multiple of 3), so its check IS
the end point's scoring of both batches. a_0 = min(N's Acq1, N's Acq2) (E2B's N DEV record; a_0 >= 2/5 would start
the 3-step checks at step 3, E2B protocol 6.2; N's is 11/48).

The step (train_f): the body of metrix_e2b.train.train_stage's step loop for method F, statement for statement
(test_sb16.py checks it against train_stage step by step: state_sha256 after every step, ce, gradient norm, rows),
with each step inside a timed operation (the 60-minute rule) and the event guard of train_stage around every check.
"""
import dataclasses
import sys
import time
from fractions import Fraction
from pathlib import Path

import torch

_HERE = Path(__file__).resolve().parent
_SB6 = _HERE.parent / "sb6"
for _p in (_HERE, _SB6):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import sb6_data as SDD                       # noqa: E402  (puts sb4, sb3 and metrix/e2b/src on sys.path)
import sb3_train as TR                       # noqa: E402
from metrix_e2b import streams as SS         # noqa: E402
from metrix_e2b import train as T            # noqa: E402
from metrix_e2b.errors import ImplementationFail  # noqa: E402

SD = SDD.SD
SEEDS = (101, 202)
# DIRECT (A1)
DIRECT_STAGES = {1: "F-stage1", 2: "F-rep4.stage2"}
DIRECT_PARTS = {1: (("stage1", 8),), 2: (("stage2", 4), ("replay", 4))}
DIRECT_ARM = "F-rep4"
# CONS (A2)
CONS_STAGE = "CONS"
CONS_BASE = "F-stage1"                       # the E2B stage whose configuration (F) and start (N) CONS takes
CONS_PARTS = (("stage1", 6), ("stage2", 6))
CONS_PER_STEP = 12
CONS_S_MAX = 300
CONS_COARSE = 6
CONS_FINE = 3
CONS_THRESHOLD = Fraction(2, 5)              # min(Acq1, Acq2) >= 0.40: a check every 3 steps
CONS_STOP = Fraction(4, 5)                   # Acq1 >= 0.80 and Acq2 >= 0.80
CONS_NUMBER = 1                              # the E2B stage number whose threshold T is 2/5 (contract.checks.threshold)
STEP_KIND = {"DIRECT": "step_F8", "CONS": "step_F12"}
CHECK_KIND = "check_coarse"                  # every CONS check is a both-batch scoring (E2B's coarse check)
REACHED, COARSE_JUMP, NEVER = T.REACHED, T.COARSE_JUMP, T.NEVER


def check_plan(contract):
    """The plan against the frozen contract and the message: DIRECT's two stages are E2B's F-stage1 and
    F-rep4.stage2 (method F, their parts); CONS's two streams exist, 6 divides the rows of a batch, and E2B's check
    rule has coarse 6, T = 2/5 for stage number 1 and the stop level 4/5 (the message's 0.40 and 0.80)."""
    for n, key in DIRECT_STAGES.items():
        st = contract.stages[key]
        if (st.number, st.method, tuple(st.parts)) != (n, "F", DIRECT_PARTS[n]):
            raise ImplementationFail("%s %r is not DIRECT's stage %d" % (key, st, n))
    if contract.stages[DIRECT_STAGES[1]].target != "Acq1" or contract.stages[DIRECT_STAGES[2]].target != "Acq2":
        raise ImplementationFail("DIRECT's stages do not have the targets Acq1, Acq2")
    ch = contract.checks
    if (ch.coarse, ch.threshold[CONS_NUMBER], ch.stop_level) != (CONS_COARSE, CONS_THRESHOLD, CONS_STOP):
        raise ImplementationFail("the frozen check rule %r is not the message's (6, 0.40, 0.80)" % (ch,))
    base = contract.stages[CONS_BASE]
    if (base.number, base.method) != (CONS_NUMBER, "F"):
        raise ImplementationFail("%s %r is not configuration F, stage number 1" % (CONS_BASE, base))
    for key, m in CONS_PARTS:
        if key not in contract.streams.purposes or contract.streams.rows % m:
            raise ImplementationFail("CONS stream %r: no purpose, or %d does not divide %d rows" % (
                key, m, contract.streams.rows))
    if [SS.STREAM_BATCH[k] for k, _ in CONS_PARTS] != ["batch1", "batch2"] or \
            sum(m for _, m in CONS_PARTS) != CONS_PER_STEP or [m for _, m in CONS_PARTS] != [6, 6]:
        raise ImplementationFail("CONS's parts are not 6 batch-1 + 6 batch-2 sentences")
    if CONS_S_MAX % CONS_COARSE or CONS_COARSE % CONS_FINE:
        raise ImplementationFail("step %d is not on both check grids" % CONS_S_MAX)
    return True


def direct_specs(contract, seed, stop1, stop2):
    """The two StageSpecs of DIRECT's replay for `seed`: E2B's F-stage1 and F-rep4.stage2 (T.stage_spec) with the
    step counts replaced by E2B's stop steps (no checks: nothing else of the spec is read)."""
    s1 = T.stage_spec(contract, DIRECT_STAGES[1], seed, run="DIRECT-s1-%d" % seed)
    s2 = T.stage_spec(contract, DIRECT_STAGES[2], seed, run="DIRECT-s2-%d" % seed)
    for st, n in ((stop1, 1), (stop2, 2)):
        if not isinstance(st, int) or not 1 <= st <= contract.stages[DIRECT_STAGES[n]].s_max:
            raise ImplementationFail("DIRECT stage %d: stop step %r is not within its S_max" % (n, st))
    return dataclasses.replace(s1, steps=stop1), dataclasses.replace(s2, steps=stop2)


def cons_spec(contract, seed, run=None, steps=None):
    """The StageSpec of CONS for `seed`: configuration F (E2B's F-stage1 spec: learning rate, weight decay) with
    CONS's parts and S_max; no single target batch (every check scores both)."""
    base = T.stage_spec(contract, CONS_BASE, seed, run=run or "CONS-%d" % seed)
    return dataclasses.replace(base, stage=CONS_STAGE, parts=CONS_PARTS, target=None, steps=steps or CONS_S_MAX)


def cons_rule(contract):
    """E2B's frozen check rule with the every-step interval replaced by 3 (module docstring)."""
    return dataclasses.replace(contract.checks, fine=CONS_FINE)


def cons_schedule(contract, a0, s_max=CONS_S_MAX):
    """E2B's CheckSchedule for CONS: it reads min(Acq1, Acq2) (the caller records that value); T = 2/5."""
    return T.CheckSchedule(cons_rule(contract), CONS_NUMBER, s_max, a0)


def cons_value(rec):
    """The value the schedule reads from a both-batch check record: min(Acq1, Acq2) (exact)."""
    a1, a2 = rec.get("acq1"), rec.get("acq2")
    if type(a1) is not Fraction or type(a2) is not Fraction:
        raise ImplementationFail("a CONS check without both exact values: %r, %r" % (a1, a2))
    return min(a1, a2)


def cons_rows(contract, seed, step, n_rows=None):
    """[(batch, row), ...]: the 12 sentences of CONS step `step` for `seed` (6 batch-1, then 6 batch-2)."""
    return SS.StageStreams(seed, CONS_PARTS, contract.streams.purposes, n_rows or contract.streams.rows).step(step)


def sentences(parts, steps):
    """{"steps", "per_step", "sentences", "batch1", "batch2"}: the training sentences of `steps` steps of a stage."""
    per = {"batch1": 0, "batch2": 0}
    for key, m in parts:
        per[SS.STREAM_BATCH[key]] += m
    n = sum(per.values())
    return {"steps": steps, "per_step": n, "sentences": steps * n, "batch1": steps * per["batch1"],
            "batch2": steps * per["batch2"]}


# ------------------------------------------------------------------------------------------------ the stage

def train_f(model, seqs, spec, contract, mode, device, sched=None, on_check=None, op=TR.timed, step_kind="step_F8",
            log_fn=None, streams_n=None, progress=None):
    """Train `model` in place for one stage of configuration F (module docstring). `seqs`: train.encode_batches;
    `sched` None: no check, all spec.steps steps (DIRECT's replay); `sched` a cons_schedule: CONS, `on_check(event)`
    scores both batches at each check step and returns the record with exact "acq1" and "acq2". `op(kind, what)`: the
    timed-operation wrapper (sb4_limits.operation; default no limit). Returns a dict (steps_run, log, checks, outcome,
    s_star, stop_step, switch_step, fact_tokens, wall_seconds, trainable)."""
    tr = contract.v1b.training
    if not mode.smoke and torch.device(device).type != "cuda":
        raise ImplementationFail("%s mode trains only on the GPU" % mode.name)
    if spec.method != "F":
        raise ImplementationFail("%s: SB16 / SB17 train configuration F only" % spec.run)
    if (sched is None) != (on_check is None):
        raise ImplementationFail("%s: a schedule and its check handler come together" % spec.run)
    n_rows = streams_n or contract.streams.rows
    for k in ("batch1", "batch2"):
        if len(seqs[k]) != n_rows:
            raise ImplementationFail("%s: %s has %d training sentences, expected %d" % (spec.run, k, len(seqs[k]),
                                                                                      n_rows))
    streams = SS.StageStreams(spec.seed, spec.parts, contract.streams.purposes, n_rows)
    if progress is not None:
        progress.update(schedule=sched, trained=0)
    model.requires_grad_(True)
    params = T.trainable_parameters(model)
    res = {"steps_run": 0, "log": [], "checks": [], "outcome": None, "s_star": None, "stop_step": None,
           "switch_step": None, "fact_tokens": 0, "wall_seconds": 0.0, "trainable": T.count_parameters(model, True)}
    opt = T.make_optimizer(params, tr, spec.learning_rate, spec.weight_decay)
    model.train()
    dev_type = torch.device(device).type
    T._sync(device)
    t0 = time.perf_counter()
    paused = [0.0]

    def event(s, kind):
        """train.train_stage's event guard around one check."""
        p0 = time.perf_counter()
        before = T._rng_state(device)
        T.release_gradients(params, device)
        versions = T._versions(params, opt)
        model.eval()
        with torch.no_grad():
            out = on_check({"kind": "check", "check_kind": kind, "spec": spec, "step": s, "model": model})
        model.train()
        if dev_type == "cuda":
            torch.cuda.empty_cache()
        if not T._same_rng(before, T._rng_state(device)):
            raise ImplementationFail("%s: the check at step %d changed a random stream" % (spec.run, s))
        if T._versions(params, opt) != versions:
            raise ImplementationFail("%s: the check at step %d changed a parameter or the optimizer state" % (
                spec.run, s))
        T._sync(device)
        sec = time.perf_counter() - p0
        paused[0] += sec
        out["event_seconds"] = sec
        return out

    for s in range(1, spec.steps + 1):
        with op(step_kind, "%s step %d" % (spec.run, s)) as t:
            # ---- the body of metrix_e2b.train.train_stage's step loop (method F)
            lr = T.lr_at(s, spec.learning_rate, contract.warmup)
            for g in opt.param_groups:
                g["lr"] = lr
            rows = streams.step(s)
            ids, mask = T.pad_right([seqs[b][i] for b, i in rows], tr.endoftext_id, device)
            with torch.autocast(device_type=dev_type, dtype=torch.bfloat16):
                logits = model(input_ids=ids, attention_mask=mask).logits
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
        if sched is not None:
            kind = sched.kind(s)
            if kind is not None:
                rec = event(s, kind)
                sched.record(s, kind, cons_value(rec))
                rec["step"], rec["switch_step_after"] = s, sched.switch_step
                res["checks"].append(rec)
            sched.after_step(s)
            if sched.stopped:
                break
    res["wall_seconds"] = time.perf_counter() - t0 - paused[0]
    if sched is not None:
        if not sched.stopped:
            raise ImplementationFail("%s: training ended at step %d without its stop" % (spec.run, res["steps_run"]))
        res.update(switch_step=sched.switch_step, s_star=sched.s_star, outcome=sched.outcome)
        if not res["checks"] or res["checks"][-1]["step"] != res["steps_run"]:
            raise ImplementationFail("%s: the stop step %d has no both-batch check" % (spec.run, res["steps_run"]))
    res["stop_step"] = res["steps_run"]
    model.eval()
    return res
