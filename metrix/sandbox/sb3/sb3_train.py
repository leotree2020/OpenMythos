"""SANDBOX：不是证据

SB3 training (metrix/sandbox/sb3/OWNER_MESSAGE.md, parts A, B and C1): the three recipes and their training step, the
six runs, the E2B check schedule and stop, the in-memory start models of stage 2, the time and memory limits.

Recipes (part A items 1-3; RECIPES). Every recipe trains the E2B fact stream of its stage with the E2B fact loss
(train.token_ce over the step's 8 sentences): stage 1 = batch 1, stream 'stage1' of seed 101 (the stream of E2B F stage
1 seed 101; A stage 1 uses the same stream); stage 2 = batch 2, stream 'stage2' of seed 101 (E2B F-seq / A-seq stage 2),
no replay of batch 1. Per step it adds:
  M-KL  configuration A of ARM_SPACE.json (learning rate, weight decay, lambda read from the frozen contract:
        contract_e2.load; base = N's frozen copy in both stages). As revised by the second Owner message of
        OWNER_MESSAGE.md (2026-12-08, part A item 1): loss = fact loss + lambda * (KL_text + KL_ans).
        KL_text: A's KL over the 4 plain-text documents of A (anchor_text.jsonl, documents (4 s + i) mod 512,
        train.anchor_docs; A's source and schedule), computed by train.anchor_kl itself ([sum over the documents and
        their positions t >= 2 of KL(p_N || p_theta)] / [sum over the documents of (n_x - 1)]).
        KL_ans: the mean over the step's 4 QA items of KL(p_N || p_theta) at ONE position of each, the position that
        predicts the answer letter (answer_position: the last position of the D2 scoring context chat(p) + 'The answer
        is', evaluate.d2_context; evaluate.score_d2 reads the letter distribution there). The QA input is that context
        alone (answer_input; sb3_data.qa_sequences without the letter's token); no other position of a QA prompt enters
        the loss. Logged per step: kl_text, kl_ans, kl = kl_text + kl_ans, and per QA item its kl_ans and position.
  R-TQ  configuration F: loss = fact loss + EXTRA_WEIGHT (1.0) * the mean over the 8 extra items of their losses: each
        of the 4 plain-text documents (A's documents of the step) its token-mean cross entropy (positions t >= 2, as
        train.token_ce for that one sequence); each of the 4 QA items the cross entropy of the correct letter's token at
        the position that predicts it (full vocabulary, float32 log_softmax).
  R-T   configuration F: loss = fact loss + EXTRA_WEIGHT * the mean over the 4 plain-text documents of their token-mean
        cross entropy.
The QA items of a step: sb3_data.qa_step (positions 4 (s - 1) + i of the seeded order, cycled; s within the stage).

The step (train_stage_sb3): the body of metrix_e2b.train.train_stage's step loop, statement for statement, with the
extras added. Phase 1 is one graph: the fact forward pass (its own autocast region, as E2B), then the plain-text part
(M-KL: N's no-grad pass and theta's pass, as E2B's arm A; R-*: theta's pass), one backward pass. Phase 2 (only with QA
items): each QA item alone, forward and backward, its share of the loss (M-KL: lambda * its KL at the answer position
/ the number of QA items; R-TQ: EXTRA_WEIGHT * its CE / the number of extra items). The total loss is the sum of these
parts, so the accumulated gradient is the gradient of the recipe's loss (up to the order of floating-point
summation); the QA items are kept out of the phase-1 graph only for device memory (a QA prompt has up to 553 tokens;
four of them in one graph with phase 1 would come near the 0.80 memory line, estimate_gpu_time.py). Then gradient
clipping (1.0) over the summed gradient and the AdamW step, as E2B. With no extra item the step IS E2B's F step (one
backward pass of the fact loss) and M-KL without QA items IS E2B's arm-A step (train.anchor_kl); with QA items M-KL's
phase 1 is that arm-A loss itself (fact loss + lambda * KL_text) and phase 2 adds lambda * KL_ans. test_sb3.py checks
both empty cases against metrix_e2b.train.train_stage step by step (state_sha256 after every step, ce, loss, kl,
gradient norm), that KL_ans comes from one position of each QA item, the one evaluate.score_d2 reads, and that the
two-phase gradient of each recipe equals the gradient of its loss written in one graph.

Checks and stop (E2B, frozen; contract_e2.Checks; train.CheckSchedule and train.checks_after_step): the target (Acq1 in
stage 1, Acq2 in stage 2) is checked at the coarse steps 6, 12, ...; after the first coarse check with a >= 2/5 (stage
1) or >= 1/5 (stage 2) every step; the first per-step check with a >= 4/5 is s*: the other batch is scored (OTHER),
then "stop"; a coarse check with a >= 4/5 is a stop too (COARSE_JUMP); S_max (160 / 120) without a >= 4/5: NEVER. The
checks are metrix_e2b.evaluate.acquisition_check with pipeline.check_groups (each batch its own group). At a stop: the
full DEV evaluation (evaluate.evaluate_model with pipeline.EVAL_PARTS: DEV-QA, D1 DEV, D2 DEV; E2B's function) and,
for a stage 1, a CPU copy of the parameters (snapshot_state; part A item 6) from which its stage 2 starts. Stage 1's
a_0 = N's Acq1 on DEV (E2B's N record); stage 2's a_0 = the Acq2 of stage 1's end-point check (pipeline.end_check_of,
as E2B). A stage 2 whose a_0 >= 4/5 trains 0 steps (E2B protocol 6.3 item 5; its end is the start model).

Runs (part B; RUNS, in this order): M-KL stage 1, R-TQ stage 1, R-T stage 1, M-KL stage 2, R-TQ stage 2, R-T stage 2.
A stage 2 runs from its stage 1's snapshot; a stage 1 that ended NEVER (or was cut, not run or failed) has no
snapshot and its stage 2 is NOT_RUN.

Limits (part C item 1; as SB2): the GPU clock starts right before the first model load. A run that would start at 55
minutes or later is NOT_RUN (and every run after it). No load, check, step, evaluation, snapshot or restore starts that
would end after 60 minutes by the largest time measured so far for its kind (x 1.5; a conservative default before the
first measurement); the run in progress is then CUT and every later run NOT_RUN. After every operation the clock is
read again: past 60 minutes -> the same stop. A watchdog thread ends the process (exit 4) at 60 + 2 minutes if the main
thread has not stopped by then. Memory: max_memory_reserved of any operation above 0.80 of the device memory -> stop
(exit 3). A run that stops this way (CUT, MEMORY_STOP, ERROR) keeps what it had done: the steps it trained, their
times, its checks and its switch to per-step checks (keep_progress).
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

import sb3_data as SD                       # puts metrix/e2b/src on sys.path
from metrix_e2b import evaluate as E
from metrix_e2b import pipeline as P
from metrix_e2b import streams as SS
from metrix_e2b import train as T
from metrix_e2b.errors import ImplementationFail

SEED = 101
EXTRA_WEIGHT = 1.0                          # part A item 2: fact loss + 1.0 x (mean of the extra items' losses)
MESSAGE_S_MAX = {1: 160, 2: 120}            # part A / part B
MESSAGE_THRESHOLD = {1: Fraction(2, 5), 2: Fraction(1, 5)}
MESSAGE_STOP = Fraction(4, 5)
MESSAGE_COARSE = 6
SOFT_SECONDS = 55 * 60
HARD_SECONDS = 60 * 60
WATCHDOG_GRACE = 120
WATCHDOG_EXIT = 4
MEMORY_FRACTION = Fraction(4, 5)
SAFETY = 1.5
DEFAULT_ESTIMATE = {"load": 120.0, "verify_n": 120.0, "restore": 120.0, "snapshot": 120.0, "step_M-KL": 10.0,
                    "step_R-TQ": 10.0, "step_R-T": 10.0, "step_none": 10.0, "step_A-text-only": 10.0,
                    "check_coarse": 120.0,
                    "check_fine": 90.0, "check_other": 90.0, "evaluation": 400.0}
TARGET_BATCH = {"Acq1": "batch1", "Acq2": "batch2"}
TARGET_KEY = {"Acq1": "acq1", "Acq2": "acq2"}
DONE, CUT, NOT_RUN, ERROR, MEMORY_STOP = "DONE", "CUT", "NOT_RUN", "ERROR", "MEMORY_STOP"
ZERO_STEPS = "ZERO_STEPS"


@dataclass(frozen=True)
class Recipe:
    name: str
    config: str             # "A" or "F": the ARM_SPACE.json configuration (learning rate, weight decay, lambda)
    text: int               # plain-text documents per step (A's anchor documents of the step)
    qa: int                 # QA items per step
    extra: str              # "kl": lambda x (KL_text + KL_ans) (module docstring); "ce": EXTRA_WEIGHT x mean item CE


RECIPES = {"M-KL": Recipe("M-KL", "A", 4, 4, "kl"),
           "R-TQ": Recipe("R-TQ", "F", 4, 4, "ce"),
           "R-T": Recipe("R-T", "F", 4, 0, "ce")}
# The step with no extra item (E2B's F step) and with A's plain-text KL only (E2B's arm-A step): test_sb3.py only.
NO_EXTRAS = Recipe("none", "F", 0, 0, "ce")
A_TEXT_ONLY = Recipe("A-text-only", "A", 4, 0, "kl")
STAGE_KEY = {("A", 1): "A-stage1", ("A", 2): "A-seq.stage2", ("F", 1): "F-stage1", ("F", 2): "F-seq.stage2"}


@dataclass(frozen=True)
class RunDef:
    name: str
    recipe: str
    number: int             # stage 1 or 2
    start: str = None       # stage 2: the stage-1 run whose stop model it starts from


RUNS = (RunDef("M-KL-s1", "M-KL", 1), RunDef("R-TQ-s1", "R-TQ", 1), RunDef("R-T-s1", "R-T", 1),
        RunDef("M-KL-s2", "M-KL", 2, "M-KL-s1"), RunDef("R-TQ-s2", "R-TQ", 2, "R-TQ-s1"),
        RunDef("R-T-s2", "R-T", 2, "R-T-s1"))


def stage_key(recipe, number):
    return STAGE_KEY[(recipe.config, number)]


def check_plan(contract, runs=RUNS):
    """The run list and the recipes against the frozen contract and the message: the stages exist with S_max 160 / 120,
    the frozen check rule is the message's (coarse 6, 2/5, 1/5, 4/5), stage 1 trains batch 1 with F stage 1's stream
    and stage 2 batch 2 with F-seq's, every stage 2 starts from an earlier stage 1 of the same recipe."""
    ch = contract.checks
    if (ch.coarse, ch.fine, ch.stop_level) != (MESSAGE_COARSE, 1, MESSAGE_STOP) or any(
            ch.threshold[n] != MESSAGE_THRESHOLD[n] for n in MESSAGE_THRESHOLD):
        raise ImplementationFail("the frozen check rule %r is not the message's" % (ch,))
    f1, f2 = contract.stages["F-stage1"], contract.stages["F-seq.stage2"]
    names = [r.name for r in runs]
    for i, r in enumerate(runs):
        rc = RECIPES[r.recipe]
        st = contract.stages[stage_key(rc, r.number)]
        if st.number != r.number or st.s_max != MESSAGE_S_MAX[r.number]:
            raise ImplementationFail("%s: stage %d with S_max %d (message: %d)" % (
                r.name, st.number, st.s_max, MESSAGE_S_MAX[r.number]))
        if st.parts != (f1 if r.number == 1 else f2).parts or st.method != rc.config:
            raise ImplementationFail("%s: parts %r / method %s differ from the plan" % (r.name, st.parts, st.method))
        if (r.number == 1) != (r.start is None):
            raise ImplementationFail("%s: stage %d with start %r" % (r.name, r.number, r.start))
        if r.start is not None:
            up = next((x for x in runs[:i] if x.name == r.start), None)
            if up is None or up.recipe != r.recipe or up.number != 1:
                raise ImplementationFail("%s cannot start from %s" % (r.name, r.start))
    if len(set(names)) != len(names):
        raise ImplementationFail("run names repeat")
    return True


# ------------------------------------------------------------------------------------------------ losses

def answer_input(item):
    """M-KL's input of a QA item: the D2 scoring context alone (evaluate.d2_context: chat(p) + 'The answer is'; the
    item's ids without the letter's token)."""
    return item["ids"][:item["context_len"]]


def answer_position(item):
    """The one position of a QA item whose next-token distribution is the answer letter's: the last position of the
    D2 scoring context (evaluate.next_token_logprobs reads logits[i, len(context) - 1])."""
    return item["context_len"] - 1


def answer_kl(logits_theta, logits_base, item):
    """KL_ans of one QA item (logits [1, L, V] over answer_input(item)): KL(p_base || p_theta) at answer_position(item)
    only, over the full vocabulary; A's KL (train.anchor_kl: float32 log_softmax, sum of p_base (log p_base - log
    p_theta)) written for that one position."""
    pos = answer_position(item)
    lt = torch.log_softmax(logits_theta[0, pos].float(), dim=-1)
    lb = torch.log_softmax(logits_base[0, pos].float(), dim=-1)
    return (lb.exp() * (lb - lt)).sum()


def sequence_ce(logits, input_ids, attention_mask):
    """Per sequence: the token-mean cross entropy over its non-padding positions t >= 2 (train.token_ce applied to
    that sequence alone); float32. Returns a tensor [b]."""
    logp = torch.log_softmax(logits[:, :-1].float(), dim=-1)
    tgt = input_ids[:, 1:]
    m = attention_mask[:, 1:].to(logp.dtype)
    nll = -logp.gather(-1, tgt.unsqueeze(-1)).squeeze(-1)
    return (nll * m).sum(1) / m.sum(1)


def letter_ce(logits, item):
    """R-TQ's QA loss of one item (logits [1, L, V]): -log p(correct letter | the D2 scoring context) at the position
    that predicts the letter (index context_len - 1), full vocabulary, float32 log_softmax."""
    lp = torch.log_softmax(logits[0, item["context_len"] - 1].float(), dim=-1)
    return -lp[item["letter_id"]]


def check_qa_item(item):
    ids = item["ids"]
    if len(ids) != item["context_len"] + 1 or ids[-1] != item["letter_id"]:
        raise ImplementationFail("a QA sequence is not its context followed by the correct letter's token")


# ------------------------------------------------------------------------------------------------ the stage

@contextlib.contextmanager
def timed(kind, what):
    """The default operation wrapper (no time or memory limit): yields a dict that receives "seconds"."""
    rec = {}
    t0 = time.perf_counter()
    yield rec
    rec["seconds"] = time.perf_counter() - t0


def train_stage_sb3(model, seqs, spec, contract, mode, device, a0, on_event, recipe, docs=None, qa=None, base=None,
                    checks=True, op=timed, log_fn=None, streams_n=None, progress=None):
    """Train `model` in place for one stage with `recipe`'s extras (module docstring). `seqs`: train.encode_batches;
    `docs`: the anchor id lists (plain-text documents); `qa`: {"seqs": sb3_data.qa_sequences, "order": its order};
    `base`: N's frozen copy (M-KL). `on_event`: the caller's check / stop handler (as train.train_stage). `op(kind,
    what)`: a context manager around every step (the time and memory limits). `checks` False: no schedule (the
    equality test). `progress` (a dict, optional): kept up to date for a caller whose run may be stopped by an
    exception: "schedule" (the CheckSchedule) and "trained" (the optimizer steps done). Returns a dict (steps_run, log,
    checks, events, outcome, s_star, stop_step, switch_step, ...)."""
    tr = contract.v1b.training
    lam = contract.anchor_lambda
    if not mode.smoke and torch.device(device).type != "cuda":
        raise ImplementationFail("%s mode trains only on the GPU" % mode.name)
    if recipe.extra not in ("kl", "ce"):
        raise ImplementationFail("recipe %s: extra %r" % (recipe.name, recipe.extra))
    if (recipe.extra == "kl") != (base is not None):
        raise ImplementationFail("%s: N's frozen copy is used by the KL recipe only" % spec.run)
    if recipe.extra == "kl" and recipe.text != len(T.anchor_docs(1, tr)):
        raise ImplementationFail("%s: the KL recipe keeps A's %d plain-text documents" % (spec.run,
                                                                                         len(T.anchor_docs(1, tr))))
    if recipe.text not in (0, len(T.anchor_docs(1, tr))) or recipe.qa not in (0, SD.QA_PER_STEP):
        raise ImplementationFail("%s: %d documents and %d QA items per step" % (spec.run, recipe.text, recipe.qa))
    if recipe.text and (docs is None or len(docs) != tr.anchor_n_docs):
        raise ImplementationFail("%s: the plain-text documents are the %d anchor documents" % (spec.run,
                                                                                              tr.anchor_n_docs))
    if recipe.qa:
        if not qa or not qa["seqs"] or sorted(qa["order"]) != list(range(len(qa["seqs"]))):
            raise ImplementationFail("%s: no QA items or a broken order" % spec.run)
        for item in qa["seqs"]:
            check_qa_item(item)
    if a0 is not None and a0 >= contract.checks.stop_level:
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
    model.requires_grad_(True)
    params = T.trainable_parameters(model)
    res = {"steps_run": 0, "log": [], "checks": [], "events": [], "outcome": None, "s_star": None,
           "stop_step": None, "switch_step": None, "fact_tokens": 0, "text_tokens": 0, "qa_tokens": 0,
           "base_sha256_before": None, "base_sha256_after": None, "wall_seconds": 0.0,
           "trainable": T.count_parameters(model, True)}
    if base is not None:
        res["base_sha256_before"] = T.state_sha256(base)
    opt = T.make_optimizer(params, tr, spec.learning_rate, spec.weight_decay)
    model.train()
    dev_type = torch.device(device).type
    T._sync(device)
    t0 = time.perf_counter()
    paused = [0.0]
    step_kind = "step_%s" % recipe.name

    def event(kind, s, **extra):
        """train.train_stage's event guard: the gradients of the last step released, the device cache emptied, eval
        mode and no_grad; random streams, parameters and optimizer state unchanged afterwards."""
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
        with op(step_kind, "%s step %d" % (spec.run, s)) as t:
            # ---- the body of metrix_e2b.train.train_stage's step loop (E2B), with the extras of the recipe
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
            docs_s = T.anchor_docs(s, tr) if recipe.text else []
            q_idx = SD.qa_step(qa["order"], s, recipe.qa) if recipe.qa else []
            q_items = [qa["seqs"][j] for j in q_idx]
            n_items = len(docs_s) + len(q_items)
            later = []                                      # phase 2: (QA index, item)
            if docs_s:
                a_ids, a_mask = T.pad_right([docs[d] for d in docs_s], tr.endoftext_id, device)
                entry.update({"anchor_docs": docs_s, "anchor_tokens": int(a_mask.sum())})
                res["text_tokens"] += entry["anchor_tokens"]
            if recipe.extra == "kl" and docs_s:
                with torch.no_grad(), torch.autocast(device_type=dev_type, dtype=torch.bfloat16):
                    lb = base(input_ids=a_ids, attention_mask=a_mask).logits
                with torch.autocast(device_type=dev_type, dtype=torch.bfloat16):
                    lt = model(input_ids=a_ids, attention_mask=a_mask).logits
                kl = T.anchor_kl(lt, lb, a_mask)            # E2B's arm A, unchanged (M-KL's KL_text)
                loss = ce + lam * kl
                if not q_items:
                    entry["kl"] = T._finite(kl.item(), "KL", spec, s)
                else:
                    entry["kl_text"] = T._finite(kl.item(), "KL_text", spec, s)
                    later = list(zip(q_idx, q_items))
            elif recipe.extra == "ce" and n_items:
                if docs_s:
                    with torch.autocast(device_type=dev_type, dtype=torch.bfloat16):
                        lt = model(input_ids=a_ids, attention_mask=a_mask).logits
                    doc_ce = sequence_ce(lt, a_ids, a_mask)
                    loss = ce + EXTRA_WEIGHT * doc_ce.sum() / n_items
                    entry["text_ce"] = [T._finite(x, "text CE", spec, s) for x in doc_ce.tolist()]
                entry["extra_items"] = n_items
                later = list(zip(q_idx, q_items))
            entry["ce"] = T._finite(ce.item(), "CE", spec, s)
            entry["loss"] = T._finite(loss.item(), "loss", spec, s)
            opt.zero_grad(set_to_none=True)
            loss.backward()
            logits = ce = loss = lb = lt = kl = doc_ce = None
            if later:
                q_inputs = [answer_input(q) if recipe.extra == "kl" else q["ids"] for _, q in later]
                entry["qa_items"] = [j for j, _ in later]
                entry["qa_lengths"] = [len(x) for x in q_inputs]          # the tokens fed (M-KL: the context)
                res["qa_tokens"] += sum(entry["qa_lengths"])
                qa_values = []
                for (j, q), x in zip(later, q_inputs):
                    q_ids, q_mask = T.pad_right([x], tr.endoftext_id, device)
                    if recipe.extra == "kl":
                        with torch.no_grad(), torch.autocast(device_type=dev_type, dtype=torch.bfloat16):
                            lbq = base(input_ids=q_ids, attention_mask=q_mask).logits
                        with torch.autocast(device_type=dev_type, dtype=torch.bfloat16):
                            ltq = model(input_ids=q_ids, attention_mask=q_mask).logits
                        k_q = answer_kl(ltq, lbq, q)
                        part = lam * k_q / len(later)
                        qa_values.append({"kl_ans": T._finite(k_q.item(), "KL_ans", spec, s),
                                          "position": answer_position(q)})
                    else:
                        with torch.autocast(device_type=dev_type, dtype=torch.bfloat16):
                            ltq = model(input_ids=q_ids, attention_mask=q_mask).logits
                        c_q = letter_ce(ltq, q)
                        part = EXTRA_WEIGHT * c_q / entry["extra_items"]
                        qa_values.append({"letter_ce": T._finite(c_q.item(), "QA CE", spec, s)})
                    part.backward()
                    lbq = ltq = k_q = c_q = part = None
                entry["qa"] = qa_values
                if recipe.extra == "kl":
                    entry["kl_ans"] = T._finite(sum(v["kl_ans"] for v in qa_values) / len(qa_values), "KL_ans",
                                                spec, s)
                    entry["kl"] = T._finite(entry["kl_text"] + entry["kl_ans"], "KL", spec, s)
                    entry["loss"] = T._finite(entry["ce"] + lam * entry["kl"], "loss", spec, s)
                else:
                    extra = sum(entry.get("text_ce", [])) + sum(v["letter_ce"] for v in qa_values)
                    entry["extra_loss"] = T._finite(extra / entry["extra_items"], "extra loss", spec, s)
                    entry["loss"] = T._finite(entry["ce"] + EXTRA_WEIGHT * entry["extra_loss"], "loss", spec, s)
            elif recipe.extra == "ce" and n_items:
                entry["extra_loss"] = sum(entry["text_ce"]) / n_items
            gn = torch.nn.utils.clip_grad_norm_(params, tr.grad_clip_norm)
            entry["grad_norm"] = T._finite(float(gn), "gradient norm", spec, s)
            opt.step()
            T._sync(device)
            # ---- end of the step body
            if progress is not None:
                progress["trained"] = s
        entry["step_seconds"] = t["seconds"]
        if "memory" in t:
            entry["memory"] = t["memory"]
        if "real_seconds" in t:
            entry["real_seconds"] = t["real_seconds"]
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
    if base is not None:
        res["base_sha256_after"] = T.state_sha256(base)
        if res["base_sha256_after"] != res["base_sha256_before"]:
            raise ImplementationFail("%s: N's frozen copy changed during training" % spec.run)
    return res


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
    """The GPU clock and the time rules (module docstring; SB2's Guard). `now`: the clock (time.monotonic; SimClock.now
    in the simulated smoke)."""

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
        print("[SB3 watchdog] GPU clock past %d s + %d s: the process ends now (exit %d); the results written so far "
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
    CPU (SB2's Memory)."""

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
    """What every run shares. `rows`: the data files (load_rows / synthetic); `facts`, `eval_batches`: the evaluated
    facts and the batches restricted to them (evaluate.smoke_subset); `seqs`: train.encode_batches; `anchors`: the
    anchor id lists; `qa`: {"seqs", "order", ...}; `n_eval`: N's DEV units {"d1", "d2"} (the damage reference);
    `n_acq1`: stage 1's a_0; `n_sha`: N's state_sha256 (checked at the first load); `designer`: smoke only,
    (run, step, batch) -> Fraction."""
    contract: object
    mode: object
    tok: object
    rows: dict
    templates: object
    facts: list
    eval_batches: dict
    seqs: dict
    anchors: list
    qa: dict
    device: str
    guard: Guard
    memory: Memory
    load_base: object
    n_eval: dict
    n_acq1: Fraction
    n_source: str
    n_sha: str
    designer: object = None
    a0_designed: Fraction = None
    verify_snapshots: bool = False
    n_verified: bool = False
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


def acquisition_check(ctx, spec, event):
    """pipeline.Run.acquisition_check of E2B (E2B protocol 6.1): the batch groups of the check kind
    (pipeline.check_groups) scored by evaluate.acquisition_check, each batch its own group; acq1 / acq2 of the scored
    batches (exact), the Score of each scored fact and the rows (kept in memory for the end-point check). Smoke:
    the values the schedule reads are designed, the measured ones are kept as *_measured."""
    kind = event["check_kind"]
    groups = P.check_groups(spec, kind, ctx.eval_batches)
    out = E.acquisition_check(event["model"], ctx.tok, ctx.rows, ctx.contract.v1b.evaluation, ctx.mode, ctx.device,
                              groups)
    rec = {"check_kind": kind, "batches": list(groups), "scores": {}, "_qa": {}}
    for b, g in out.items():
        rec[P.BATCH_KEY[b]] = g["a"]
        rec["scores"].update(g["fact_scores"])
        rec["_qa"][b] = g["qa"]
    if ctx.designer is not None:
        if not ctx.mode.smoke:
            raise ImplementationFail("designed check values exist in the smoke only")
        for b in groups:
            k = P.BATCH_KEY[b]
            rec[k + "_measured"], rec[k] = rec[k], ctx.designer(spec.run, event["step"], b)
        rec["designed"] = "SMOKE: designed check values; the measured ones are *_measured"
    return rec


def public_check(rec):
    """A check record for the output: no rows, no per-fact scores."""
    return {k: v for k, v in rec.items() if k not in ("_qa", "scores", "kind")}


def step_stats(log):
    sec = sorted(e["step_seconds"] for e in log)
    if not sec:
        return {"n": 0}
    return {"n": len(sec), "mean": sum(sec) / len(sec), "median": sec[len(sec) // 2], "max": sec[-1],
            "first": log[0]["step_seconds"]}


def keep_progress(out, progress):
    """A run stopped by an exception (CUT, MEMORY_STOP, ERROR): the optimizer steps it trained (also a step after
    which the hard stop came, whose log entry is then missing), the step times of its log, and from its schedule the
    switch to per-step checks and, if it had already stopped (its evaluation not done), the outcome and s*."""
    out["steps_run"] = progress.get("trained", 0)
    out["step_seconds"] = step_stats(out["log"])
    sched = progress.get("schedule")
    if sched is not None:
        out["switch_step"] = sched.switch_step
        if sched.stopped:
            out["outcome"], out["s_star"] = sched.outcome, sched.s_star


def run_stage(ctx, rd, out, start=None):
    """Train run `rd` (one stage of one recipe) from N or from `start` (the stage-1 snapshot: {"state", "run",
    "step", "end_check", "evaluation", ...}), filling `out` as it goes. Returns the snapshot of a stage 1 that stopped
    (REACHED or COARSE_JUMP), else None. Raises TimeLimit, MemoryLimit or any error (out keeps what was done)."""
    c, dev, g, mem = ctx.contract, ctx.device, ctx.guard, ctx.memory
    recipe = RECIPES[rd.recipe]
    key = stage_key(recipe, rd.number)
    spec = T.stage_spec(c, key, SEED, run=rd.name)
    if start is None:
        a0 = ctx.a0_designed if ctx.a0_designed is not None else ctx.n_acq1
        a0_from = ("designed (smoke); N's measured Acq1 %s" % ctx.n_acq1) if ctx.a0_designed is not None else \
            "N's Acq1 (%s)" % ctx.n_source
    else:
        a0 = start["end_check"][TARGET_KEY[spec.target]]
        a0_from = "the end-point check of %s (step %d)" % (start["run"], start["step"])
    out.update({"run": rd.name, "recipe": recipe.name, "number": rd.number, "stage_key": key, "config": recipe.config,
                "seed": SEED, "extras": {"text_documents_per_step": recipe.text, "qa_items_per_step": recipe.qa,
                                         "extra_loss": recipe.extra},
                "learning_rate": spec.learning_rate, "weight_decay": spec.weight_decay,
                "anchor_lambda": c.anchor_lambda if recipe.extra == "kl" else None,
                "extra_weight": EXTRA_WEIGHT if recipe.extra == "ce" else None, "warmup_steps": c.warmup,
                "s_max": spec.steps, "parts": [list(p) for p in spec.parts], "target": spec.target,
                "start": {"from": "N" if start is None else start["run"],
                          "step": None if start is None else start["step"], "a0": a0, "a0_from": a0_from},
                "status": None, "end": None, "outcome": None, "steps_run": 0, "s_star": None, "stop_step": None,
                "switch_step": None, "stop_value": None, "end_check": None, "checks": [], "log": [], "seconds": {},
                "memory": {}, "evaluation": None, "snapshot": None, "gpu_seconds_start": g.seconds()})
    secs, run_peaks = out["seconds"], out["memory"]

    @contextlib.contextmanager
    def op(kind, what):
        mem.begin()
        with g.op(kind, what) as t:
            yield t
        secs[kind] = secs.get(kind, 0.0) + t["seconds"]
        got = mem.end(kind, what, run_peaks)
        if got is not None:
            t["memory"] = got

    model = base = None
    holder = {}
    evaluations = {}
    progress = {}
    try:
        if start is not None and a0 >= c.checks.stop_level:
            # E2B protocol 6.3 item 5: 0 steps; the end is the start model (its evaluation is stage 1's)
            out.update(status=DONE, outcome=ZERO_STEPS, s_star=0, stop_step=0, stop_value=a0,
                       end="a_0 = %s >= 4/5: 0 steps; the end is %s step %d" % (a0, start["run"], start["step"]),
                       evaluation=dict(start["evaluation"], note="the start model's evaluation (%s)" % start["run"]))
            return None
        torch.manual_seed(SEED)
        with op("load", "%s model load" % rd.name):
            model = ctx.load_base()
            base = T.make_base_copy(model) if recipe.extra == "kl" else None
            T._sync(dev)
        if not ctx.n_verified:
            with op("verify_n", "%s state_sha256 of the loaded base = N's" % rd.name):
                sha = T.state_sha256(model)
            if sha != ctx.n_sha:
                raise ImplementationFail("the loaded base model has state_sha256 %s, N's record %s" % (sha, ctx.n_sha))
            ctx.n_verified = True
            out["start"]["n_state_sha256_checked"] = sha
        if start is not None:
            with op("restore", "%s restore of %s step %d" % (rd.name, start["run"], start["step"])):
                model.load_state_dict(start["state"], strict=True)
                T._sync(dev)
            if ctx.verify_snapshots:
                out["start"]["state_sha256"] = T.state_sha256(model)
                if out["start"]["state_sha256"] != start.get("state_sha256"):
                    raise ImplementationFail("%s: the restored model differs from %s step %d" % (
                        rd.name, start["run"], start["step"]))
        if base is not None:
            out["start"]["base"] = "N's frozen copy"

        def on_event(event):
            s = event["step"]
            if event["kind"] == "check":
                kind = event["check_kind"]
                what = "%s %s check at step %d" % (rd.name, kind, s)
                with op("check_%s" % kind, what) as t:
                    rec = acquisition_check(ctx, spec, event)
                rec["check_seconds"] = t["seconds"]
                rec["gpu_seconds"] = g.seconds()
                for k in ("real_seconds", "memory"):
                    if k in t:
                        rec[k] = t[k]
                ctx.log("%s step %d %s check: %s (%.2f s; GPU clock %.0f s)" % (
                    rd.name, s, kind, ", ".join("%s %s" % (k, rec[k]) for k in ("acq1", "acq2") if k in rec),
                    t["seconds"], g.seconds()))
                out["checks"].append(dict(public_check(rec), step=s))   # kept if the run is cut later
                return rec
            if event["kind"] == "stop":
                with op("evaluation", "%s full DEV evaluation at step %d" % (rd.name, s)) as t:
                    evaluations[s] = E.evaluate_model(event["model"], ctx.tok, ctx.rows, ctx.templates,
                                                      c.v1b.evaluation, ctx.mode, dev, parts=P.EVAL_PARTS)
                rec = {"evaluation_seconds": t["seconds"]}
                if rd.number == 1:
                    with op("snapshot", "%s snapshot at step %d" % (rd.name, s)) as t2:
                        holder["state"] = snapshot_state(event["model"])
                        T._sync(dev)
                    rec["snapshot_seconds"] = t2["seconds"]
                    if ctx.verify_snapshots:
                        holder["state_sha256"] = T.state_sha256(event["model"])
                ctx.log("%s: full DEV evaluation at step %d (%.1f s)%s" % (
                    rd.name, s, t["seconds"], " and snapshot" if rd.number == 1 else ""))
                return rec
            raise ImplementationFail("%s: unexpected event %r" % (rd.name, event["kind"]))

        res = train_stage_sb3(model, ctx.seqs, spec, c, ctx.mode, dev, a0, on_event, recipe, docs=ctx.anchors,
                              qa=ctx.qa, base=base, op=op, log_fn=lambda e: out["log"].append(e),
                              streams_n=len(ctx.seqs["batch1"]), progress=progress)
        out["steps_run"] = res["steps_run"]
        out["checks"] = [public_check(x) for x in res["checks"]]
        out.update({k: res[k] for k in ("outcome", "s_star", "stop_step", "switch_step", "fact_tokens",
                                        "text_tokens", "qa_tokens", "base_sha256_before", "base_sha256_after",
                                        "wall_seconds", "trainable")})
        out["step_seconds"] = step_stats(res["log"])
        end_check = P.end_check_of(rd.name, res["checks"], res["outcome"])
        snap = None
        if end_check is not None:
            out["end_check"] = {k: end_check[k] for k in ("step", "check_kind", "composed_of", "acq1", "acq2")}
            out["stop_value"] = end_check[TARGET_KEY[spec.target]]
            ev = evaluations[res["stop_step"]]
            summ, _ = P.eval_summary(c, ctx.facts, ctx.eval_batches, ev, n=ctx.n_eval)
            out["evaluation"] = {"step": res["stop_step"], "summary": summ, "units": P.unit_rows(ev),
                                 "check_values": {"acq1": end_check["acq1"], "acq2": end_check["acq2"]}}
            if rd.number == 1:
                snap = {"state": holder.pop("state"), "run": rd.name, "step": res["stop_step"],
                        "end_check": {"acq1": end_check["acq1"], "acq2": end_check["acq2"]},
                        "evaluation": out["evaluation"]}
                out["snapshot"] = {"step": res["stop_step"], "seconds": secs.get("snapshot")}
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
    except TimeLimit as e:
        out["status"], out["end"] = CUT, "time limit: %s" % e
        keep_progress(out, progress)
        raise
    except MemoryLimit as e:
        out["status"], out["end"] = MEMORY_STOP, "memory limit: %s" % e
        keep_progress(out, progress)
        raise
    except Exception as e:
        out["status"], out["end"] = ERROR, "%s: %s" % (type(e).__name__, e)
        keep_progress(out, progress)
        raise
    finally:
        out["gpu_seconds_end"] = g.seconds()
        out["gpu_seconds"] = out["gpu_seconds_end"] - out["gpu_seconds_start"]
        holder.clear()
        evaluations.clear()
        del model, base
        gc.collect()
        if torch.device(dev).type == "cuda":
            torch.cuda.empty_cache()


def run_all(ctx, runs_out, runs=RUNS, stage=run_stage):
    """The runs in order (module docstring); each run's entry is appended to runs_out before it starts and the
    results are written (ctx.write) after every run. Returns the end reason; raises MemoryLimit or any error (the
    entries stay). `stage`: run_stage (a test may pass a stand-in)."""
    snaps, last_use, status = {}, {}, {}
    for i, r in enumerate(runs):
        if r.start:
            last_use[r.start] = i
    stopped = None
    try:
        for i, r in enumerate(runs):
            out = {"run": r.name, "recipe": r.recipe, "number": r.number, "start": {"from": r.start or "N"}}
            runs_out.append(out)
            if stopped is None and not ctx.guard.may_start_run():
                stopped = "GPU clock %.0f s >= %d s before %s: no new run" % (ctx.guard.seconds(), ctx.guard.soft,
                                                                                r.name)
            if stopped is not None:
                out["status"], out["end"] = NOT_RUN, stopped
            elif r.start and r.start not in snaps:
                up = status.get(r.start, {})
                out["status"] = NOT_RUN
                if up.get("outcome") == T.NEVER:
                    out["end"] = "its stage 1 %s ended NEVER (part B: its stage 2 is not run)" % r.start
                else:
                    out["end"] = "its stage 1 %s has no stop model (status %s)" % (r.start, up.get("status"))
            else:
                ctx.log("run %d/%d %s (GPU clock %.0f s)" % (i + 1, len(runs), r.name, ctx.guard.seconds()))
                try:
                    snap = stage(ctx, r, out, start=snaps.get(r.start))
                    if snap is not None:
                        snaps[r.name] = snap
                    ctx.log("%s: %s; %s; GPU %.0f s (clock %.0f s)" % (r.name, out["status"], out.get("end"),
                                                                       out.get("gpu_seconds", 0.0),
                                                                       ctx.guard.seconds()))
                except TimeLimit as e:
                    stopped = "time limit during %s: %s" % (r.name, e)
                    ctx.log(stopped)
            status[r.name] = {"status": out.get("status"), "outcome": out.get("outcome")}
            for name in [n for n in snaps if last_use.get(n, -1) <= i]:
                del snaps[name]                      # no later run starts from it
                gc.collect()
            if ctx.write is not None:
                ctx.write()
    finally:
        snaps.clear()
        gc.collect()
    return stopped or "complete: %d runs" % len(runs)
