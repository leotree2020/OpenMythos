"""SANDBOX：不是证据

SB2 training (metrix/sandbox/sb2/OWNER_MESSAGE.md: the preparation task, part B items 2-5, as revised by the script
revision task, part A items 1 and 2): the nine runs, their check schedule, the start models of stages 2 and 3, the time
and memory limits.

Runs (preparation task B4 and revision A2; in this order; RUNS): F stage 1 seed 707; F-seq stage 2 (707); F-cons stage
3 (707, from F-seq); F-rep4 stage 2 (707); F-rep1 stage 2 (707); F stage 1 seed 808; A stage 1 (707); A-seq stage 2
(707); F stage 1 seed 909. A stage-2 run starts from the model of its stage-1 run at that run's first check with
a >= 0.80; F-cons stage 3 from F-seq's. Those models are kept in CPU memory (a copy of the state dict; snapshot /
restore below), not written to disk; a run whose start run has no such model (cut, not run, or never >= 0.80) is
NOT_RUN.

One run trains one E2 stage (contract_e2.Stage: method, parts, target, S_max; learning rate, weight decay, lambda from
the frozen ARM_SPACE.json via contract_e2.load) with the E2 training step: the body of metrix_e2.train.train_stage
(lr_at warmup, the streams of streams.StageStreams with seed 707, 808 or 909 and the E2 stream purposes, token-weighted
CE, arm A's anchor KL to N's frozen copy, AdamW with a new optimizer per stage, gradient clipping, bfloat16 autocast),
copied statement for statement into run_stage because the E2 function fixes its own check schedule; test_sb2.py checks
that both give the same state_sha256 after the same steps. The guard around every check is E2's (gradients released and
the device cache emptied before; random streams, parameters and optimizer state unchanged after, else
ImplementationFail).

Check schedule (preparation task B3 with the stop rule of revision A1; Schedule), a = the stage's target (Acq1 in
stages 1 and 3, Acq2 in stage 2):
  coarse: every 6 steps, the 480 learned DEV-QA questions scored once (Acq1 and Acq2);
  from the first coarse check with a >= 0.70: the target batch's 240 questions are scored again at that step (the
  start of the per-step series) and then after every step (only those 240);
  the stage ends AFTER (12) steps after the first check with a >= 0.80 (each of those 12 steps checked; a falling back
  below 0.80 changes nothing), or at S_max, whichever comes first (S_max as in the preparation task);
  start value a_0 >= 0.70 (stages 2, 3): per-step checks from step 1; a_0 >= 0.80: the first a >= 0.80 is the start
  (step 0) and the stage trains 12 steps, each checked.
  At the first check with a >= 0.80 of a run that a later run starts from, the other batch's 240 questions are scored
  (the later stage's a_0) and the model is copied to CPU memory.
Stage 1's a_0 is N's Acq1 on DEV from the E2 record (metrix/e2/results/n_dev_record.json summary; read only).

Limits (part B item 5): the GPU clock starts right before the first model load. A run that would start at 55 minutes
or later is NOT_RUN (and every run after it). No load, restore, step, check or snapshot starts that would end after
60 minutes by the largest time measured so far for its kind (x 1.5; a conservative default before the first
measurement); the run in progress is then CUT and every later run NOT_RUN. After every operation the clock is read
again: over 60 minutes -> the same stop. A watchdog thread ends the process (exit 4) at 60 minutes + 2 minutes if the
main thread has not stopped by then (a hang); the results written up to then stay. Memory: max_memory_reserved of every
step and every check (peaks reset before each) above 0.80 of the device memory -> stop (exit 3).
"""
import contextlib
import gc
import os
import sys
import threading
import time
from dataclasses import dataclass
from fractions import Fraction

import torch

import sb2_data as SD                       # noqa: F401  (puts metrix/e2/src on sys.path)
from metrix_e2 import evaluate as E
from metrix_e2 import stats as S
from metrix_e2 import streams as SS
from metrix_e2 import train as T
from metrix_e2.errors import ImplementationFail

COARSE = 6
SWITCH = Fraction(7, 10)
SNAP = Fraction(4, 5)
AFTER = 12                                  # revision A1: steps trained (and checked) after the first a >= 0.80
SOFT_SECONDS = 55 * 60
HARD_SECONDS = 60 * 60
WATCHDOG_GRACE = 120
WATCHDOG_EXIT = 4
MEMORY_FRACTION = Fraction(4, 5)
SAFETY = 1.5
DEFAULT_ESTIMATE = {"load": 120.0, "restore": 120.0, "snapshot": 120.0, "step_F": 10.0, "step_A": 10.0,
                    "check_full": 120.0, "check_target": 90.0, "check_other": 90.0}
# OWNER_MESSAGE.md part B item 3: the step limits; checked equal to the frozen ARM_SPACE.json S_max
MESSAGE_S_MAX = {"F-stage1": 180, "A-stage1": 180, "F-seq.stage2": 150, "F-rep4.stage2": 300, "F-rep1.stage2": 180,
                 "A-seq.stage2": 150, "F-cons.stage3": 150}
TARGET_BATCH = {"Acq1": "batch1", "Acq2": "batch2"}
OTHER_BATCH = {"batch1": "batch2", "batch2": "batch1"}
DONE, CUT, NOT_RUN = "DONE", "CUT", "NOT_RUN"


@dataclass(frozen=True)
class RunDef:
    name: str
    stage: str              # contract_e2 stage key
    seed: int
    start: str = None       # the run whose first a >= 0.80 model this run starts from (None: N)


RUNS = (RunDef("F-stage1-707", "F-stage1", 707),
        RunDef("F-seq-707", "F-seq.stage2", 707, "F-stage1-707"),
        RunDef("F-cons-707", "F-cons.stage3", 707, "F-seq-707"),
        RunDef("F-rep4-707", "F-rep4.stage2", 707, "F-stage1-707"),
        RunDef("F-rep1-707", "F-rep1.stage2", 707, "F-stage1-707"),
        RunDef("F-stage1-808", "F-stage1", 808),
        RunDef("A-stage1-707", "A-stage1", 707),
        RunDef("A-seq-707", "A-seq.stage2", 707, "A-stage1-707"),
        RunDef("F-stage1-909", "F-stage1", 909))
SEEDS = (707, 808, 909)


def snapshot_runs(runs=RUNS):
    """The runs a later run starts from (their first a >= 0.80 model is kept)."""
    return {r.start for r in runs if r.start}


def check_plan(contract, runs=RUNS):
    """The run list against the frozen contract: every stage exists, S_max = the message's value, the seeds are not
    the formal ones, every start run comes earlier and has the stage before."""
    names = [r.name for r in runs]
    for i, r in enumerate(runs):
        st = contract.stages[r.stage]
        if st.s_max != MESSAGE_S_MAX[r.stage]:
            raise ImplementationFail("%s: S_max %d in ARM_SPACE.json, %d in the message" % (
                r.stage, st.s_max, MESSAGE_S_MAX[r.stage]))
        if st.s_max % COARSE:
            raise ImplementationFail("%s: S_max %d is not a coarse check step" % (r.stage, st.s_max))
        if r.seed in contract.seeds or r.seed not in SEEDS:
            raise ImplementationFail("%s: seed %d (SB2 uses %s, not the formal %s)" % (r.name, r.seed, SEEDS,
                                                                                       contract.seeds))
        if (st.number == 1) != (r.start is None):
            raise ImplementationFail("%s: stage %d with start %r" % (r.name, st.number, r.start))
        if r.start is not None:
            if r.start not in names[:i]:
                raise ImplementationFail("%s starts from %s, which does not run before it" % (r.name, r.start))
            up = contract.stages[next(x.stage for x in runs if x.name == r.start)]
            if up.number != st.number - 1 or up.method != st.method:
                raise ImplementationFail("%s (stage %d %s) cannot start from %s" % (r.name, st.number, st.method,
                                                                                   r.start))
    return True


# ------------------------------------------------------------------------------------------------ check schedule

class Schedule:
    """The SB2 checks of one stage (module docstring) for the target value a (exact fractions). `end`: None while the
    stage runs, then 'after' (AFTER steps after the first a >= 0.80) or 's_max'."""

    def __init__(self, s_max, a0, coarse=COARSE, after=AFTER):
        if type(a0) is not Fraction:
            raise ImplementationFail("a_0 must be exact (got %r)" % (a0,))
        if s_max % coarse:
            raise ImplementationFail("S_max %d is not a coarse check step" % s_max)
        if after < 1:
            raise ImplementationFail("%d steps after the first a >= 0.80" % after)
        self.s_max, self.coarse, self.after, self.a0 = s_max, coarse, after, a0
        self.values = []                                       # (q, a, kind) in check order
        self.switch = 0 if a0 >= SWITCH else None              # per-step checks after this step
        self.first_snap = 0 if a0 >= SNAP else None
        self.end = None
        self.done = False

    def stop_step(self):
        """The last step of the stage as far as known: first a >= 0.80 + AFTER (at most S_max), else S_max."""
        return self.s_max if self.first_snap is None else min(self.first_snap + self.after, self.s_max)

    def kind(self, q):
        """'coarse', 'step' or None (no check after step q)."""
        if self.done or q < 1 or q > self.s_max:
            return None
        if self.switch is not None:
            return "step"
        return "coarse" if q % self.coarse == 0 else None

    def record(self, q, a):
        """Record the target value of the check after step q; returns the events of this check among 'switch'
        (first a >= 0.70 at a coarse check), 'snap' (first a >= 0.80), 'after' (AFTER steps after the first a >= 0.80:
        the stage ends), 's_max' (S_max reached first: the stage ends)."""
        k = self.kind(q)
        if k is None:
            raise ImplementationFail("step %d is not a check step" % q)
        if type(a) is not Fraction:
            raise ImplementationFail("check value %r at step %d is not exact" % (a, q))
        self.values.append((q, a, k))
        events = []
        if self.switch is None and a >= SWITCH:
            self.switch = q
            events.append("switch")
        if self.first_snap is None and a >= SNAP:
            self.first_snap = q
            events.append("snap")
        if self.first_snap is not None and q >= self.first_snap + self.after:
            self.end, self.done = "after", True
            events.append("after")
        elif q >= self.s_max:
            self.end, self.done = "s_max", True
            events.append("s_max")
        return events


# ---------------------------------------------------------------------------------------------- limits

class TimeLimit(Exception):
    pass


class MemoryLimit(Exception):
    pass


class SimClock:
    """Smoke only (--sim-clock): a clock that advances by a fixed number of seconds per operation kind (the planning
    values of estimate_gpu_time.py), so that the 55 / 60-minute rules run on the CPU."""

    def __init__(self, costs):
        self.costs, self.t = dict(costs), 0.0

    def now(self):
        return self.t

    def advance(self, kind):
        self.t += self.costs[kind]
        return self.costs[kind]


class Guard:
    """The GPU clock and the time rules (module docstring). `now`: the clock (time.monotonic; SimClock.now in the
    simulated smoke)."""

    def __init__(self, now=time.monotonic, soft=SOFT_SECONDS, hard=HARD_SECONDS, sim=None, watchdog=True,
                 exit_fn=os._exit, grace=WATCHDOG_GRACE):
        self.now, self.soft, self.hard, self.sim = now, soft, hard, sim
        self.t0 = None
        self.largest = {}
        self.watchdog_on, self.exit_fn, self.grace = watchdog, exit_fn, grace
        self._timer = None

    def start(self):
        if self.t0 is not None:
            return
        self.t0 = self.now()
        if self.watchdog_on:
            self._timer = threading.Timer(self.hard + self.grace, self._expire)
            self._timer.daemon = True
            self._timer.start()

    def _expire(self):
        print("[SB2 watchdog] GPU clock past %d s + %d s: the process ends now (exit %d); the results written so far "
              "stay" % (self.hard, self.grace, WATCHDOG_EXIT), file=sys.stderr, flush=True)
        self.exit_fn(WATCHDOG_EXIT)

    def stop_watchdog(self):
        if self._timer is not None:
            self._timer.cancel()
            self._timer = None

    def seconds(self):
        return 0.0 if self.t0 is None else self.now() - self.t0

    def observe(self, kind, seconds):
        self.largest[kind] = max(self.largest.get(kind, 0.0), seconds)

    def estimate(self, kind):
        return SAFETY * self.largest[kind] if kind in self.largest else DEFAULT_ESTIMATE[kind]

    def may_start_run(self):
        """False when the clock is at 55 minutes or later (no new run)."""
        return self.seconds() < self.soft

    def may_start(self, kind, what):
        t = self.seconds()
        if t + self.estimate(kind) > self.hard:
            raise TimeLimit("%s not started: GPU clock %.1f s + %.1f s (estimate for %s) > %d s" % (
                what, t, self.estimate(kind), kind, self.hard))

    @contextlib.contextmanager
    def op(self, kind, what):
        """One timed operation: refused when it would end after 60 minutes; its seconds (simulated ones with a
        SimClock) are observed; the clock is read again after it. Yields a dict that receives "seconds"."""
        self.may_start(kind, what)
        rec = {}
        t0 = time.perf_counter()
        yield rec
        real = time.perf_counter() - t0
        sec = self.sim.advance(kind) if self.sim is not None else real
        rec["seconds"] = sec
        if self.sim is not None:
            rec["real_seconds"] = real
        self.observe(kind, sec)
        if self.seconds() > self.hard:
            raise TimeLimit("%s ended at GPU clock %.1f s > %d s (hard stop)" % (what, self.seconds(), self.hard))


class Memory:
    """Peaks per operation kind (CUDA peak counters reset before each operation) and the 0.80 rule; nothing on the
    CPU."""

    def __init__(self, device, fraction=MEMORY_FRACTION):
        self.device, self.fraction = device, fraction
        self.cuda = torch.device(device).type == "cuda"
        self.total = int(torch.cuda.get_device_properties(device).total_memory) if self.cuda else None
        self.peaks = {}

    def begin(self):
        if self.cuda:
            torch.cuda.synchronize(self.device)
            torch.cuda.reset_peak_memory_stats(self.device)

    def end(self, kind, what, run_peaks=None):
        if not self.cuda:
            return None
        torch.cuda.synchronize(self.device)
        got = {"max_memory_allocated": int(torch.cuda.max_memory_allocated(self.device)),
               "max_memory_reserved": int(torch.cuda.max_memory_reserved(self.device))}
        for d in (self.peaks, run_peaks):
            if d is not None:
                cur = d.setdefault(kind, {"max_memory_allocated": 0, "max_memory_reserved": 0})
                for k, v in got.items():
                    cur[k] = max(cur[k], v)
        if got["max_memory_reserved"] > self.fraction * self.total:
            raise MemoryLimit("%s: max_memory_reserved %d > 0.80 x %d" % (what, got["max_memory_reserved"],
                                                                          self.total))
        return got


# ------------------------------------------------------------------------------------------------ the runs

@dataclass
class Context:
    """What every run shares. `questions`: {"learned": the 480 (smoke: fewer) learned DEV-QA rows, "batch1",
    "batch2": each batch's}; `seqs`: train.encode_batches of the two batches; `anchors`: the anchor id lists;
    `n_values`: N's Acq1 / Acq2 on DEV (stage 1's a_0); `designer`: smoke only, (run, step, batch) -> Fraction."""
    contract: object
    tok: object
    rows: dict
    batches: dict
    questions: dict
    seqs: dict
    anchors: list
    device: str
    guard: Guard
    memory: Memory
    load_base: object
    n_values: dict
    n_source: str
    qa_batch_size: int
    designer: object = None
    verify_snapshots: bool = False
    log: object = print
    write: object = None


def snapshot_state(model):
    """A CPU copy of the state dict; a tensor shared by two names (the tied embedding and lm_head) copied once."""
    out, seen = {}, {}
    for name, t in model.state_dict().items():
        key = (t.data_ptr(), t.dtype, tuple(t.shape), tuple(t.stride()), t.storage_offset())
        if key not in seen:
            seen[key] = t.detach().to("cpu", copy=True)
        out[name] = seen[key]
    return out


def _score(ctx, model, part):
    """{batch: Acc over the batch's facts} from one scoring of ctx.questions[part] (evaluate.score_qa: float32, no
    autocast, the evaluation batch size of E2), and the rows."""
    E.release_device_cache(ctx.device)
    rows = E.score_qa(model, ctx.tok, ctx.questions[part], ctx.rows["candidates.json"], ctx.rows["facts.jsonl"],
                      ctx.contract.v1b.evaluation, ctx.device, ctx.qa_batch_size)
    sc = S.fact_scores(rows)
    batches = ("batch1", "batch2") if part == "learned" else (part,)
    return {b: S.acc(sc, ctx.batches[b]) for b in batches}, rows


def _compare_rows(full_rows, target_rows):
    """The target batch's questions scored within the 480 and alone: judgments that differ, largest score
    difference."""
    full = {(r["fact_id"], r["template_id"]): r for r in full_rows}
    differ, gap = 0, 0.0
    for r in target_rows:
        f = full[(r["fact_id"], r["template_id"])]
        differ += f["correct"] != r["correct"]
        gap = max(gap, max(abs(x - y) for x, y in zip(f["scores"], r["scores"])))
    return {"questions": len(target_rows), "judgments_differ": differ, "max_abs_score_difference": gap}


def run_stage(ctx, rd, out, start=None, keep_snapshot=False):
    """Train run `rd` (one stage) from N or from `start` = {"state", "values", "run", "step"} (the CPU copy and the
    batch values of the start model), filling `out` as it goes. Returns the snapshot {"state", "values", "run", "step"}
    of the first a >= 0.80 when keep_snapshot (None if never). Raises TimeLimit, MemoryLimit or any error."""
    c, dev, g, mem = ctx.contract, ctx.device, ctx.guard, ctx.memory
    tr = c.v1b.training
    spec = T.stage_spec(c, rd.stage, rd.seed, run=rd.name)
    target = TARGET_BATCH[spec.target]
    other = OTHER_BATCH[target]
    n_rows = len(ctx.seqs["batch1"])
    if len(ctx.seqs["batch2"]) != n_rows:
        raise ImplementationFail("the batches have %d and %d training sentences" % (n_rows, len(ctx.seqs["batch2"])))
    if start is None:
        a0, a0_from = ctx.n_values[target], "N (%s)" % ctx.n_source
    else:
        a0, a0_from = start["values"][target], "%s step %d" % (start["run"], start["step"])
    sched = Schedule(spec.steps, a0)
    out.update({"run": rd.name, "stage": rd.stage, "number": spec.number, "method": spec.method, "seed": rd.seed,
                "target": spec.target, "target_batch": target, "parts": [list(p) for p in spec.parts],
                "s_max": spec.steps, "learning_rate": spec.learning_rate, "weight_decay": spec.weight_decay,
                "anchor_lambda": c.anchor_lambda if spec.method == "A" else None, "warmup_steps": c.warmup,
                "rows_per_batch": n_rows,
                "start": {"from": "N" if start is None else start["run"],
                          "step": None if start is None else start["step"], "a0": a0, "a0_from": a0_from},
                "status": None, "end": None, "steps_run": 0, "switch_step": sched.switch, "first_080": None,
                "after_080": None, "after_steps": AFTER, "snapshot": None, "switch_rescore": None, "checks": [],
                "log": [], "seconds": {}, "memory": {}, "gpu_seconds_start": g.seconds()})
    secs = out["seconds"]

    def add(kind, sec):
        secs[kind] = secs.get(kind, 0.0) + sec

    model = base = params = opt = None
    snap = None
    try:
        torch.manual_seed(rd.seed)
        mem.begin()
        with g.op("load", "%s model load" % rd.name) as t:
            model = ctx.load_base()
            base = T.make_base_copy(model) if spec.method == "A" else None
            T._sync(dev)
        add("load", t["seconds"])
        mem.end("load", "%s model load" % rd.name, out["memory"])
        if start is not None:
            mem.begin()
            with g.op("restore", "%s restore of %s step %d" % (rd.name, start["run"], start["step"])) as t:
                model.load_state_dict(start["state"], strict=True)
                T._sync(dev)
            add("restore", t["seconds"])
            mem.end("restore", "%s restore" % rd.name, out["memory"])
            if ctx.verify_snapshots:
                out["start"]["state_sha256"] = T.state_sha256(model)
                if out["start"]["state_sha256"] != start.get("state_sha256"):
                    raise ImplementationFail("%s: the restored model differs from %s step %d" % (
                        rd.name, start["run"], start["step"]))
        if sched.first_snap == 0:
            out["first_080"] = {"step": 0, "a": a0, "at": "start"}
            if keep_snapshot:
                if start is None:
                    raise ImplementationFail("%s: N's a_0 >= 0.80 in a stage 1" % rd.name)
                snap = dict(start, run=rd.name, step=0)
                out["snapshot"] = {"step": 0, "values": snap["values"], "seconds": 0.0, "note": "the start model"}
        anchors = ctx.anchors if spec.method == "A" else None
        if anchors is not None and len(anchors) != tr.anchor_n_docs:
            raise ImplementationFail("%d anchor documents, the protocol %d" % (len(anchors), tr.anchor_n_docs))
        model.requires_grad_(True)
        params = T.trainable_parameters(model)
        streams = SS.StageStreams(rd.seed, spec.parts, c.streams.purposes, n_rows)
        opt = T.make_optimizer(params, tr, spec.learning_rate, spec.weight_decay)
        model.train()
        dev_type = torch.device(dev).type
        step_kind = "step_%s" % spec.method

        def event(fn, kind, s):
            """E2's guard around an event (train.train_stage.event)."""
            before = T._rng_state(dev)
            T.release_gradients(params, dev)
            versions = T._versions(params, opt)
            model.eval()
            with torch.no_grad():
                res = fn()
            model.train()
            if dev_type == "cuda":
                torch.cuda.empty_cache()
            if not T._same_rng(before, T._rng_state(dev)):
                raise ImplementationFail("%s: the %s at step %d changed a random stream" % (rd.name, kind, s))
            if T._versions(params, opt) != versions:
                raise ImplementationFail("%s: the %s at step %d changed a parameter or the optimizer state" % (
                    rd.name, kind, s))
            T._sync(dev)
            return res

        def check(kind, part, s):
            what = "%s %s at step %d" % (rd.name, kind, s)
            mem.begin()
            with g.op(kind, what) as t:
                values, rows = event(lambda: _score(ctx, model, part), kind, s)
            add(kind, t["seconds"])
            mem.end(kind, what, out["memory"])
            rec = {"step": s, "kind": kind, "seconds": t["seconds"], "gpu_seconds": g.seconds()}
            if "real_seconds" in t:
                rec["real_seconds"] = t["real_seconds"]
            for b, v in values.items():
                rec["acq%s" % b[-1]] = v
            if ctx.designer is not None:
                for b in values:
                    rec["acq%s_measured" % b[-1]] = values[b]
                    rec["acq%s" % b[-1]] = ctx.designer(rd.name, s, b)
                rec["designed"] = "SMOKE: designed check values; the measured ones are *_measured"
            out["checks"].append(rec)
            return rec, rows

        for s in range(1, spec.steps + 1):
            what = "%s step %d" % (rd.name, s)
            mem.begin()
            with g.op(step_kind, what) as t:
                # ---- the body of metrix_e2.train.train_stage's step loop (E2, statement for statement)
                lr = T.lr_at(s, spec.learning_rate, c.warmup)
                for grp in opt.param_groups:
                    grp["lr"] = lr
                rows = streams.step(s)
                ids, mask = T.pad_right([ctx.seqs[b][i] for b, i in rows], tr.endoftext_id, dev)
                with torch.autocast(device_type=dev_type, dtype=torch.bfloat16):
                    logits = model(input_ids=ids, attention_mask=mask).logits
                ce = T.token_ce(logits, ids, mask)
                loss = ce
                entry = {"step": s, "lr": lr, "rows": [[b, i] for b, i in rows], "fact_tokens": int(mask.sum())}
                if base is not None:
                    docs = T.anchor_docs(s, tr)
                    a_ids, a_mask = T.pad_right([anchors[d] for d in docs], tr.endoftext_id, dev)
                    with torch.no_grad(), torch.autocast(device_type=dev_type, dtype=torch.bfloat16):
                        lb = base(input_ids=a_ids, attention_mask=a_mask).logits
                    with torch.autocast(device_type=dev_type, dtype=torch.bfloat16):
                        lt = model(input_ids=a_ids, attention_mask=a_mask).logits
                    kl = T.anchor_kl(lt, lb, a_mask)
                    loss = ce + c.anchor_lambda * kl
                    entry.update({"anchor_docs": docs, "anchor_tokens": int(a_mask.sum()),
                                  "kl": T._finite(kl.item(), "KL", spec, s)})
                entry["ce"] = T._finite(ce.item(), "CE", spec, s)
                entry["loss"] = T._finite(loss.item(), "loss", spec, s)
                opt.zero_grad(set_to_none=True)
                loss.backward()
                gn = torch.nn.utils.clip_grad_norm_(params, tr.grad_clip_norm)
                entry["grad_norm"] = T._finite(float(gn), "gradient norm", spec, s)
                opt.step()
                T._sync(dev)
                logits = ce = loss = lb = lt = kl = None
                # ---- end of the E2 step body
            entry["seconds"] = t["seconds"]
            add(step_kind, t["seconds"])
            mem.end(step_kind, what, out["memory"])
            out["log"].append(entry)
            out["steps_run"] = s
            kind = sched.kind(s)
            if kind is None:
                continue
            if kind == "coarse":
                rec, full_rows = check("check_full", "learned", s)
            else:
                rec, full_rows = check("check_target", target, s)
            a = rec["acq%s" % target[-1]]
            rec["zone"] = "per_step" if kind == "step" else "coarse"
            events = sched.record(s, a)
            rec["events"] = events
            if "switch" in events:
                out["switch_step"] = s
                rt, t_rows = check("check_target", target, s)
                rt["zone"], rt["events"] = "per_step", ["switch_rescore"]
                out["switch_rescore"] = dict(_compare_rows(full_rows, t_rows), step=s,
                                             a_within_480=a, a_alone=rt["acq%s" % target[-1]])
                ctx.log("%s: a = %s >= 0.70 at the coarse check of step %d; per-step checks of %s from here" % (
                    rd.name, a, s, target))
            if "snap" in events:
                out["first_080"] = {"step": s, "a": a, "at": rec["zone"]}
                if keep_snapshot:
                    ro, _ = check("check_other", other, s)
                    ro["zone"], ro["events"] = rec["zone"], ["other_batch_at_first_080"]
                    values = {target: a, other: ro["acq%s" % other[-1]]}
                    mem.begin()
                    with g.op("snapshot", "%s snapshot at step %d" % (rd.name, s)) as t:
                        state = event(lambda: snapshot_state(model), "snapshot", s)
                    mem.end("snapshot", "%s snapshot" % rd.name, out["memory"])
                    add("snapshot", t["seconds"])
                    snap = {"state": state, "values": values, "run": rd.name, "step": s}
                    out["snapshot"] = {"step": s, "values": values, "seconds": t["seconds"]}
                    if ctx.verify_snapshots:
                        snap["state_sha256"] = out["snapshot"]["state_sha256"] = T.state_sha256(model)
            if "after" in events:
                out["after_080"] = {"step": s, "a": a, "first_080_step": sched.first_snap}
            ctx.log("%s step %d: %s = %s (%s, %.2f s; GPU clock %.0f s)%s" % (
                rd.name, s, spec.target, a, rec["kind"], rec["seconds"], g.seconds(),
                (" " + ",".join(events)) if events else ""))
            if sched.done:
                break
        if not sched.done:
            raise ImplementationFail("%s ended at step %d without its stop" % (rd.name, out["steps_run"]))
        out["status"] = DONE
        if sched.end == "after":
            out["end"] = "%d steps after the first a >= 0.80 (step %d): step %d" % (AFTER, sched.first_snap, s)
        elif sched.first_snap is not None:
            out["end"] = "S_max %d, %d steps after the first a >= 0.80 (step %d)" % (
                spec.steps, spec.steps - sched.first_snap, sched.first_snap)
        else:
            out["end"] = "S_max %d without a >= 0.80" % spec.steps
        return snap
    except TimeLimit as e:
        out["status"], out["end"] = CUT, "time limit: %s" % e
        raise
    except MemoryLimit as e:
        out["status"], out["end"] = "MEMORY_STOP", "memory limit: %s" % e
        raise
    except Exception as e:
        out["status"], out["end"] = "ERROR", "%s: %s" % (type(e).__name__, e)
        raise
    finally:
        out["gpu_seconds_end"] = g.seconds()
        out["gpu_seconds"] = out["gpu_seconds_end"] - out["gpu_seconds_start"]
        out["schedule"] = {"switch": sched.switch, "first_080": sched.first_snap, "stop_step": sched.stop_step(),
                           "end": sched.end}
        del model, base, params, opt
        gc.collect()
        if torch.device(dev).type == "cuda":
            torch.cuda.empty_cache()


def run_all(ctx, runs_out, runs=RUNS):
    """The runs in order (module docstring); each run's entry is appended to runs_out before it starts and the
    results are written (ctx.write) after every run. Returns the end reason; raises MemoryLimit or any error (the
    entries stay)."""
    keep = snapshot_runs(runs)
    snaps, last_use = {}, {}
    for i, r in enumerate(runs):
        if r.start:
            last_use[r.start] = i
    stopped = None
    try:
        for i, r in enumerate(runs):
            out = {"run": r.name, "stage": r.stage, "seed": r.seed, "start": {"from": r.start or "N"}}
            runs_out.append(out)
            if stopped is None and not ctx.guard.may_start_run():
                stopped = "GPU clock %.0f s >= %d s before %s: no new run" % (
                    ctx.guard.seconds(), ctx.guard.soft, r.name)
            if stopped is not None:
                out["status"], out["end"] = NOT_RUN, stopped
            elif r.start and r.start not in snaps:
                out["status"] = NOT_RUN
                out["end"] = "its start run %s has no model with a >= 0.80 (cut, not run or never reached)" % r.start
            else:
                ctx.log("run %d/%d %s (GPU clock %.0f s)" % (i + 1, len(runs), r.name, ctx.guard.seconds()))
                try:
                    snap = run_stage(ctx, r, out, start=snaps.get(r.start), keep_snapshot=r.name in keep)
                    if snap is not None:
                        snaps[r.name] = snap
                    ctx.log("%s: %s; %s; GPU %.0f s (clock %.0f s)" % (r.name, out["status"], out.get("end"),
                                                                       out["gpu_seconds"], ctx.guard.seconds()))
                except TimeLimit as e:
                    stopped = "time limit during %s: %s" % (r.name, e)
                    ctx.log(stopped)
            for name in [n for n in snaps if last_use.get(n, -1) <= i]:
                del snaps[name]                      # no later run starts from it
                gc.collect()
            if ctx.write is not None:
                ctx.write()
    finally:
        snaps.clear()
        gc.collect()
    return stopped or "complete: %d runs" % len(runs)
