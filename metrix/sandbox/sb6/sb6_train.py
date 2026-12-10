"""SANDBOX：不是证据

The DIET recipe of SB6 / SB7 (metrix/sandbox/sb6/OWNER_MESSAGE.md part B; SB7 imports this module): its stages, its
training step and its check rules.

Recipe (part B): configuration F of ARM_SPACE.json (learning rate, weight decay, warmup read from the frozen contract:
contract_e2.load; T.stage_spec). Per step:
  stage 1  8 batch-1 fact sentences (E2B's F-stage1 stream of the seed: parts (("stage1", 8),), S_max 160)
           + 6 review items: 2 plain-text documents, 2 math self-answers, 2 instruction self-answers
           (sb6_data.PER_STEP; each pool in its fixed shuffled order, taken cyclically: sb6_data.review_step);
  stage 2  8 batch-2 fact sentences + 4 batch-1 fact sentences (parts (("stage2", 8), ("replay", 4)): the batch-2
           part is E2B's stage-2 stream of the seed taken 8 at a time, as F-seq; the batch-1 part is E2B's replay
           stream taken 4 at a time, the old sentences of F-rep4 (E2B's F-rep4.stage2 takes the same replay stream 4
           per step); S_max 200 = F-rep4.stage2's) + the same 6 review items.
Loss = fact loss + EXTRA_WEIGHT (1.0) x (the mean of the 6 items' losses). Fact loss: train.token_ce over the step's 8
or 12 sentences (the token mean, as F). Plain text: the token-mean cross entropy of the document (positions t >= 2;
sb3_train.sequence_ce, as R-T). Self-answer (math, instruction): the sequence is the prompt ids followed by N's answer
ids (sb6_data.review_pools); its loss is the mean cross entropy over the answer tokens only (answer_ce: the targets
ids[start:], predicted from positions start - 1 .. L - 2; no prompt position enters the loss).

The step (train_stage_diet): the body of metrix_e2b.train.train_stage's step loop, statement for statement, with the
review items added as SB3 added its extras (metrix/sandbox/sb3/sb3_train.py train_stage_sb3). Phase 1 is one graph:
the fact forward pass (its own autocast region, as E2B), the 2 plain-text documents (theta's pass, padded together, as
R-T), one backward pass of ce + EXTRA_WEIGHT * (the sum of the 2 document losses) / 6. Phase 2: each self-answer item
alone, forward and backward of EXTRA_WEIGHT * its answer loss / 6 (only for device memory: a self-answer has up to
~740 tokens; sb6_estimate.py). The parts sum to the recipe's loss, so the accumulated gradient is its gradient (up to
the order of floating-point summation; test_sb6.py compares it with the one-graph gradient). Then gradient clipping
(1.0) over the summed gradient and the AdamW step, as E2B. With no review material the step IS E2B's F step (one
backward pass of the fact loss): test_sb6.py checks it against metrix_e2b.train.train_stage step by step for both
stages' streams (state_sha256 after every step, ce, loss, gradient norm).

Checks and stop: stage 1 is E2B's frozen rule (contract_e2.Checks: coarse every 6 steps, per-step after the first
coarse check with Acq1 >= 2/5, the first per-step check with Acq1 >= 4/5 is s*, then the other batch is scored and
"stop"; a coarse check >= 4/5 is COARSE_JUMP; S_max without one is NEVER). Stage 2 (part C2) is the same rule with the
per-step interval replaced by 3 (check_rule: dataclasses.replace(contract.checks, fine=3)): coarse every 6 steps
(both batches), after the first coarse check with Acq2 >= 1/5 a check of batch 2 only every 3 steps (the E2B FINE
check), the first with Acq2 >= 4/5 is s* (E2B then scores batch 1 at s*: the end-point check), S_max 200.
"""
import dataclasses
import sys
import time
from pathlib import Path

import torch

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

import sb6_data as SDD                       # noqa: E402  (puts sb4, sb3 and metrix/e2b/src on sys.path)
import sb3_train as TR                       # noqa: E402
from metrix_e2b import streams as SS         # noqa: E402
from metrix_e2b import train as T            # noqa: E402
from metrix_e2b.errors import ImplementationFail  # noqa: E402

EXTRA_WEIGHT = 1.0                           # part B item 3
STAGE_BASE = {1: "F-stage1", 2: "F-rep4.stage2"}     # the E2B stage whose S_max, target and configuration DIET takes
STAGE_PARTS = {1: (("stage1", 8),), 2: (("stage2", 8), ("replay", 4))}
STAGE_NAME = {1: "DIET.stage1", 2: "DIET.stage2"}
S_MAX = {1: 160, 2: 200}                     # part C1 / C2
FINE = {1: 1, 2: 3}                          # part C1: per step; C2: every 3 steps after the threshold
MESSAGE_THRESHOLD = {1: TR.MESSAGE_THRESHOLD[1], 2: TR.MESSAGE_THRESHOLD[2]}   # 2/5 (0.40), 1/5 (0.20)
MESSAGE_STOP = TR.MESSAGE_STOP               # 4/5
MESSAGE_COARSE = TR.MESSAGE_COARSE           # 6
STEP_KIND = "step_DIET"
SELF_POOLS = ("math", "instruction")


def stage_spec(contract, number, seed, run=None, steps=None):
    """The StageSpec of DIET stage `number` for `seed`: E2B's stage STAGE_BASE[number] (configuration F, its S_max and
    target) with DIET's parts; `steps` replaces S_max for a run without checks (SB7's stage-1 replay)."""
    base = T.stage_spec(contract, STAGE_BASE[number], seed, run=run or "%s-%d" % (STAGE_NAME[number], seed))
    spec = dataclasses.replace(base, stage=STAGE_NAME[number], parts=STAGE_PARTS[number])
    if steps is not None:
        spec = dataclasses.replace(spec, steps=steps)
    return spec


def check_rule(contract, number):
    """The check rule of DIET stage `number` (module docstring)."""
    return dataclasses.replace(contract.checks, fine=FINE[number])


def check_plan(contract):
    """The plan against the frozen contract and the message: E2B's check rule is the message's (coarse 6, per step,
    2/5, 1/5, 4/5); F-stage1 trains batch 1 from stream 'stage1' 8 per step with S_max 160; F-rep4.stage2 takes the
    replay stream 4 per step (the old sentences DIET stage 2 takes the same way) with S_max 200 and target Acq2; both
    are configuration F."""
    ch = contract.checks
    if (ch.coarse, ch.fine, ch.stop_level) != (MESSAGE_COARSE, 1, MESSAGE_STOP) or any(
            ch.threshold[n] != MESSAGE_THRESHOLD[n] for n in MESSAGE_THRESHOLD):
        raise ImplementationFail("the frozen check rule %r is not the message's" % (ch,))
    s1, s2 = contract.stages[STAGE_BASE[1]], contract.stages[STAGE_BASE[2]]
    if (s1.number, s1.method, tuple(s1.parts), s1.target, s1.s_max) != (1, "F", STAGE_PARTS[1], "Acq1", S_MAX[1]):
        raise ImplementationFail("F-stage1 %r is not DIET stage 1's base" % (s1,))
    if (s2.number, s2.method, s2.target, s2.s_max) != (2, "F", "Acq2", S_MAX[2]) or \
            tuple(s2.parts) != (("stage2", 4), ("replay", 4)):
        raise ImplementationFail("F-rep4.stage2 %r is not DIET stage 2's base" % (s2,))
    if dict(STAGE_PARTS[2])["replay"] != dict(s2.parts)["replay"]:
        raise ImplementationFail("DIET stage 2 does not take the replay stream as F-rep4 does")
    for key, _ in STAGE_PARTS[1] + STAGE_PARTS[2]:
        if key not in contract.streams.purposes:
            raise ImplementationFail("no stream purpose for %r" % key)
    if SDD.PER_STEP != {"text": 2, "math": 2, "instruction": 2} or EXTRA_WEIGHT != 1.0:
        raise ImplementationFail("the review items per step / weight are not the message's")
    return True


# ------------------------------------------------------------------------------------------------ losses

def answer_ce(logits, input_ids, start):
    """The loss of one self-answer item (logits [1, L, V] of its sequence): the mean over the answer tokens
    ids[start:] of -log p(token | everything before it), i.e. the targets at positions start .. L - 1 read from the
    logits at start - 1 .. L - 2; float32 log_softmax over the full vocabulary. No prompt position enters it."""
    n = input_ids.shape[1]
    if not 1 <= start < n:
        raise ImplementationFail("a self-answer item with answer start %d and %d tokens" % (start, n))
    logp = torch.log_softmax(logits[0, start - 1:n - 1].float(), dim=-1)
    tgt = input_ids[0, start:n]
    return -logp.gather(-1, tgt.unsqueeze(-1)).squeeze(-1).mean()


def check_review(review):
    """A review set for train_stage_diet: {"pools": sb6_data.review_pools, "orders": sb6_data.review_orders}."""
    pools, orders = review["pools"], review["orders"]
    for p in SDD.POOLS:
        if not pools.get(p) or sorted(orders[p]) != list(range(len(pools[p]))):
            raise ImplementationFail("review pool %s is empty or its order is not a permutation" % p)
    for p in SELF_POOLS:
        for x in pools[p]:
            if not 1 <= x["start"] < len(x["ids"]):
                raise ImplementationFail("a %s self-answer has no answer tokens or no prompt" % p)


# ------------------------------------------------------------------------------------------------ the stage

def train_stage_diet(model, seqs, spec, contract, mode, device, a0, on_event, review=None, checks=True, rule=None,
                     op=TR.timed, log_fn=None, streams_n=None, progress=None):
    """Train `model` in place for one DIET stage (module docstring). `seqs`: train.encode_batches; `review`: the
    review set (check_review) or None (no review item: E2B's F step); `rule`: the check rule (check_rule; default
    contract.checks); `checks` False: no schedule (SB7's stage-1 replay; the equality test). `on_event`, `op`,
    `log_fn`, `progress` as sb3_train.train_stage_sb3. Returns a dict (steps_run, log, checks, events, outcome, s_star,
    stop_step, switch_step, ...)."""
    tr = contract.v1b.training
    rule = rule or contract.checks
    if not mode.smoke and torch.device(device).type != "cuda":
        raise ImplementationFail("%s mode trains only on the GPU" % mode.name)
    if spec.method != "F":
        raise ImplementationFail("%s: DIET has configuration F" % spec.run)
    if review is not None:
        check_review(review)
    if a0 is not None and a0 >= rule.stop_level:
        raise ImplementationFail("%s: a_0 >= 4/5 trains 0 steps (the caller's case)" % spec.run)
    n_rows = streams_n or contract.streams.rows
    for k in ("batch1", "batch2"):
        if len(seqs[k]) != n_rows:
            raise ImplementationFail("%s: %s has %d training sentences, expected %d" % (spec.run, k, len(seqs[k]),
                                                                                      n_rows))
    streams = SS.StageStreams(spec.seed, spec.parts, contract.streams.purposes, n_rows)
    sched = T.CheckSchedule(rule, spec.number, spec.steps, a0) if checks else None
    if progress is not None:
        progress.update(schedule=sched, trained=0)
    model.requires_grad_(True)
    params = T.trainable_parameters(model)
    res = {"steps_run": 0, "log": [], "checks": [], "events": [], "outcome": None, "s_star": None,
           "stop_step": None, "switch_step": None, "fact_tokens": 0, "text_tokens": 0, "self_tokens": 0,
           "answer_tokens": 0, "wall_seconds": 0.0, "trainable": T.count_parameters(model, True)}
    opt = T.make_optimizer(params, tr, spec.learning_rate, spec.weight_decay)
    model.train()
    dev_type = torch.device(device).type
    T._sync(device)
    t0 = time.perf_counter()
    paused = [0.0]

    def event(kind, s, **extra):
        """train.train_stage's event guard (sb3_train.train_stage_sb3's, unchanged)."""
        p0 = time.perf_counter()
        before = T._rng_state(device)
        T.release_gradients(params, device)
        versions = T._versions(params, opt)
        model.eval()
        with torch.no_grad():
            out = on_event(dict(extra, kind=kind, spec=spec, step=s, model=model))
        model.train()
        if dev_type == "cuda":
            torch.cuda.empty_cache()
        if not T._same_rng(before, T._rng_state(device)):
            raise ImplementationFail("%s: the %s event at step %d changed a random stream" % (spec.run, kind, s))
        if T._versions(params, opt) != versions:
            raise ImplementationFail("%s: the %s event at step %d changed a parameter or the optimizer state" % (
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
            # ---- the body of metrix_e2b.train.train_stage's step loop (E2B), with the review items of DIET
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
            picks = {p: SDD.review_step(review["orders"][p], s, k) for p, k in SDD.PER_STEP.items()} \
                if review is not None else {}
            n_items = sum(len(v) for v in picks.values())
            if picks.get("text"):
                a_ids, a_mask = T.pad_right([review["pools"]["text"][j] for j in picks["text"]], tr.endoftext_id,
                                            device)
                with torch.autocast(device_type=dev_type, dtype=torch.bfloat16):
                    lt = model(input_ids=a_ids, attention_mask=a_mask).logits
                doc_ce = TR.sequence_ce(lt, a_ids, a_mask)
                loss = ce + EXTRA_WEIGHT * doc_ce.sum() / n_items
                entry.update({"text_docs": picks["text"], "text_tokens": int(a_mask.sum()),
                              "text_ce": [T._finite(x, "text CE", spec, s) for x in doc_ce.tolist()]})
                res["text_tokens"] += entry["text_tokens"]
            entry["ce"] = T._finite(ce.item(), "CE", spec, s)
            entry["loss"] = T._finite(loss.item(), "loss", spec, s)
            opt.zero_grad(set_to_none=True)
            loss.backward()
            logits = ce = loss = lt = doc_ce = None
            later = [(p, j) for p in SELF_POOLS for j in picks.get(p, [])]
            if later:
                for p in SELF_POOLS:
                    entry["%s_items" % p] = list(picks.get(p, []))
                    entry["%s_ce" % p] = []
                entry["self_tokens"], entry["answer_tokens"] = [], []
                for p, j in later:
                    item = review["pools"][p][j]
                    q_ids, q_mask = T.pad_right([item["ids"]], tr.endoftext_id, device)
                    with torch.autocast(device_type=dev_type, dtype=torch.bfloat16):
                        lq = model(input_ids=q_ids, attention_mask=q_mask).logits
                    c_q = answer_ce(lq, q_ids, item["start"])
                    part = EXTRA_WEIGHT * c_q / n_items
                    entry["%s_ce" % p].append(T._finite(c_q.item(), "self-answer CE", spec, s))
                    entry["self_tokens"].append(len(item["ids"]))
                    entry["answer_tokens"].append(len(item["ids"]) - item["start"])
                    part.backward()
                    lq = c_q = part = q_ids = q_mask = None
                res["self_tokens"] += sum(entry["self_tokens"])
                res["answer_tokens"] += sum(entry["answer_tokens"])
            if n_items:
                parts = entry.get("text_ce", []) + entry.get("math_ce", []) + entry.get("instruction_ce", [])
                if len(parts) != n_items:
                    raise ImplementationFail("%s step %d: %d item losses for %d items" % (spec.run, s, len(parts),
                                                                                         n_items))
                entry["review_items"] = n_items
                entry["extra_loss"] = T._finite(sum(parts) / n_items, "extra loss", spec, s)
                entry["loss"] = T._finite(entry["ce"] + EXTRA_WEIGHT * entry["extra_loss"], "loss", spec, s)
            gn = torch.nn.utils.clip_grad_norm_(params, tr.grad_clip_norm)
            entry["grad_norm"] = T._finite(float(gn), "gradient norm", spec, s)
            opt.step()
            T._sync(device)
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
        res.update(switch_step=sched.switch_step, s_star=sched.s_star, outcome=sched.outcome,
                   stop_step=res["steps_run"])
    else:
        res["stop_step"] = res["steps_run"]
    model.eval()
    return res
