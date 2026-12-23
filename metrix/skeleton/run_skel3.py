"""SANDBOX：不是证据

SKEL-3 (metrix/skeleton/OWNER_MESSAGE_3.md parts A, B; README.md section 11): the skeleton (base / module / rag) on
Qwen/Qwen3-4B with base4b's recipe B. One command, one 60-minute GPU clock that starts when the command starts
(setup and download included), five segments in this order (skel3_logic.SEGMENTS):

  base     N (the 4B, not trained) is loaded; its state_sha256 must be base4b's record of N (not equal: STOP);
           opened by open_mode("base"); exam_v1's 360 DEV questions, prompt (a), letter scoring by base_select's own
           score_model (score_exam). Compared question by question (the choice) with base_select's qwen3-4b (a)
           record: not all equal -> BASE_MISMATCH (recorded, the run goes on).
  rag      the same N, opened by open_mode("rag") with the 84 sections of the rule manual as the library (E2B's
           rag.Library, k = 4, the frozen word pattern). Per question the retrieved rule ids must be exam_v1's
           recorded `retrieval` and the prompt built from them must be exam_v1's prompt (c) text: not all equal ->
           RAG_MISMATCH (recorded). Scored: exam_v1's prompt (c) as it stands in the file, letter scoring.
  train    the same N trained in place by sb16_train.train_f (the step base4b measured) with recipe B (gradient
           checkpointing on, bitsandbytes AdamW8bit), ONE stage: the 84 sentences of exam_v1's train_rules.jsonl, 8
           a step, in the order of E2B's stream of seed 101, 120 steps, no check of E2B's, no stop rule. The loss of
           every step is recorded. After steps 40 and 80 the LIGHT check (inside train_f's per-step callback, under
           train_f's own guard: gradients released, random streams, parameters and optimizer state unchanged):
           exam (a) letter scoring and D2'. Gradient checkpointing is switched off after step 120.
  delta    the trained model's state_sha256; a second N loaded and hashed (must be N's); the bit-pattern difference
           (skel_delta.DeltaModule.between) saved outside the repository (<work>/modules/<run start>/), its bytes
           and sha256 recorded; taken off -> state_sha256 must be N's; the file opened by open_mode("module") ->
           state_sha256 must be the trained one. The session stays open for the next segment.
  module   hung on: the FULL check -- exam (a) letter scoring, D1-diff (E2B's D1 evaluation; the level against
           base4b's reference NLL), D2', GSM8K 200, IFEval 150 -- then the session is closed and state_sha256 must
           again be N's.
The words (skel3_logic.verdicts; README.md 11.4) are computed from the records at every write.

Before anything touches CUDA: E2B's determinism settings (run_base4b.set_determinism_first; part F), and
CUBLAS_WORKSPACE_CONFIG must then read ":4096:8". Before the clock (checks_before; also `--preflight`): branch
head = origin, the GPU name holds A100 and 80GB, the 4B revision line of metrix/CLAUDE.md and base_select's record,
exam_v1's data files against the sha256 of its README, base4b's N record (state_sha256, the reference NLL and the
three baselines of skel3_logic), bitsandbytes 0.51.0, no earlier results, free disk in --work >= 2 x 4,022,468,096
x 4 + 10^9 bytes. Inside the clock, before the first segment: the shared setup of the SB runs, the 4B files
(download, sha256 against base_select's record, tokenizer files = E2B's), the plan against E2B's frozen contract.

Time (B6): a segment does not start at 55 minutes or later (NOT_RUN); at 60 minutes the process ends (exit 3).
After every segment (and after each light check, without a commit) the outputs are written; after every segment
they are added by their paths, committed and pushed (plain push to metrix-e2). Existing results are never
overwritten: a second run is refused.

  python metrix/skeleton/run_skel3.py --inputs DIR --work DIR --preflight    the checks, nothing else
  python metrix/skeleton/run_skel3.py --inputs DIR --work DIR                the run (CUDA only)
  python metrix/skeleton/run_skel3.py --smoke                                CPU smoke (skel3_smoke.py; smoke/3/)

Outputs (metrix/skeleton/results/3/; each starts with "SANDBOX：不是证据"): skel3_result.json, skel3_summary.md,
exam_<who>.jsonl (per question: base, rag, step40, step80, module), train_loss.jsonl (per step),
rulers_<who>.json (per item: step40, step80, module).
Exit: 0 the segments ended (whatever the words); 2 a check does not hold (STOP: ...); 3 the 60-minute stop; 1 any
other stop.

Written and tested on the CPU (test_skel3.py; the smoke run); nothing here has run on a GPU or with the 4B files
before the day of the run.
"""
import argparse
import contextlib
import dataclasses
import gc
import hashlib
import json
import os
import shutil
import socket
import sys
import time
import traceback
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
METRIX = HERE.parent
for _p in (HERE, METRIX / "base4b", METRIX / "specialist" / "base_select"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import run_base4b as B4                                 # noqa: E402  (installs SB4's TEST guard first; the 4B files)
import base_select as BS                                # noqa: E402  (the exam's letter scoring: score_model)
import skel3_logic as S3                                # noqa: E402
import skel_delta as DL                                 # noqa: E402
import skel_modes as MO                                 # noqa: E402
import skel_module as SM                                # noqa: E402
import torch                                            # noqa: E402
from metrix_e2b import evaluate as E                    # noqa: E402
from metrix_e2b import stats as S                       # noqa: E402
from metrix_e2b import train as T                       # noqa: E402

L, R6, R4, EV, CT, SD, D = B4.L, B4.R6, B4.R4, B4.EV, B4.CT, B4.SD, B4.D
REPO = B4.REPO
BRANCH = B4.BRANCH
OWNER_REL = "metrix/skeleton/OWNER_MESSAGE_3.md"
RESULTS_DIR, SMOKE_DIR = HERE / "results" / "3", HERE / "smoke" / "3"
RESULT_JSON, SUMMARY_MD, LOSS_FILE = "skel3_result.json", "skel3_summary.md", "train_loss.jsonl"
EXAM_FILE, RULER_FILE = "exam_%s.jsonl", "rulers_%s.json"
CODE_FILES = ("run_skel3.py", "skel3_logic.py", "skel_delta.py", "skel_modes.py", "skel_module.py")
EXAM_DATA = BS.EXAM_DIR / "data"
TRAIN_FILE, RULES_JSON = EXAM_DATA / "train_rules.jsonl", EXAM_DATA / "rules.json"
BASE_SELECT_ROWS = BS.RESULTS_DIR / S3.MODEL_KEY / "per_question.jsonl"
N_BASELINE = METRIX / "base4b" / "results" / "n_baseline.json"
FAMILY = "qwen3"                                         # base_select's chat settings: enable_thinking=False
PROMPT_C_HEAD = "Reference material (retrieved from the rule manual):\n\n"      # exam_v1/build_exam.with_reference
DELTA_NAME = "SKEL3-DELTA-%d.pt" % S3.SEED
N_STATE, TRAINED_STATE, OTHER_STATE = "N", "trained", "unknown"
Stop = S3.Stop


class Skip(Exception):
    """The segment has nothing to work on (the segment before it did not leave it): NOT_RUN, the run goes on."""


# ------------------------------------------------------------------------------------------------ the exam's data

def read_jsonl(path):
    with open(path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def load_exam():
    """(questions, rules, train rows) of exam_v1 (data files only; README sha256 checked by the caller).
    questions: base_select.load_questions' rows (its checks) with prompt_c and the recorded retrieval added;
    rules: [{"id", "text"}] the 84 sections of the rule manual in file order (the retrieval library);
    train rows: the 84 rows of train_rules.jsonl in file order ({"fact_id", "template_id", "text"})."""
    qs = BS.load_questions()
    full = {q["id"]: q for q in read_jsonl(BS.DEV_FILE)}
    for q in qs:
        f = full[q["id"]]
        if f["prompt_a"] != q["prompt_a"] or not f["prompt_c"].endswith(q["prompt_a"]):
            raise Stop("question %s: prompt (c) does not end with prompt (a)" % q["id"])
        q["prompt_c"], q["retrieval"] = f["prompt_c"], f["retrieval"]
    rules = [{"id": r["id"], "text": r["section"]} for r in json.loads(RULES_JSON.read_text(encoding="utf-8"))["rules"]]
    train = read_jsonl(TRAIN_FILE)
    if len(rules) != S3.N_SENTENCES or len(train) != S3.N_SENTENCES or \
            [r["fact_id"] for r in train] != [r["id"] for r in rules] or len({r["id"] for r in rules}) != len(rules):
        raise Stop("exam_v1: %d manual sections and %d training sentences, expected %d each, one per rule, in the "
                   "same order" % (len(rules), len(train), S3.N_SENTENCES))
    return qs, rules, train


def base_select_reference(path=BASE_SELECT_ROWS):
    """base_select's per-question rows of the 4B, prompt (a) (read only)."""
    rows = [r for r in read_jsonl(path) if not r.get("header") and r["prompt"] == "a"]
    if len(rows) != S3.N_QUESTIONS:
        raise Stop("%s holds %d rows of prompt (a), expected %d" % (path, len(rows), S3.N_QUESTIONS))
    return rows


def n_baseline_record(path=N_BASELINE):
    """base4b's record of N (read only), checked against the numbers written in skel3_logic."""
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    r = d["rulers"]
    got = {k: Fraction(r[k]) for k in S3.N_BASELINE}
    if r["d1_diff_reference_nll"] != S3.REFERENCE_NLL or got != S3.N_BASELINE:
        raise Stop("base4b's N record (%s) is not what skel3_logic holds: reference NLL %r, baselines %r" % (
            path, r["d1_diff_reference_nll"], {k: str(v) for k, v in got.items()}))
    if d["model"]["repo"] != S3.MODEL_REPO or d["model"]["revision"] != S3.MODEL_REVISION:
        raise Stop("base4b's N record is of %r" % (d["model"],))
    return {"state_sha256": d["state_sha256"], "reference_nll": r["d1_diff_reference_nll"],
            "baselines": {k: str(v) for k, v in got.items()}, "sha256": SD.file_sha256(path),
            "file": str(R4.shown(path))}


# ------------------------------------------------------------------------------------------------ the pieces

@dataclass
class Env:
    """What the segments share. `load_base()`: a fresh N; `rulers(model, wanted, who, op, values, detail)`: measures
    the rulers `wanted` (keys of skel3_logic.RULER_NAMES) into `values` as each is finished and the per-item
    records into `detail` (e2b_rulers on the A100; a stand-in in the smoke run and the tests); `write()` writes the
    output files; `commit(segment)` adds, commits and pushes them."""
    contract: object
    mode: object
    device: str
    clock: object
    load_base: object
    tok: object
    questions: list
    rules: list
    seqs: list                            # the 84 training sentences' token ids, train_rules.jsonl order
    rulers: object
    module_dir: Path
    write: object = None
    commit: object = None
    n_sha: str = None                     # base4b's record of N's state_sha256 (None: smoke without a record)
    base_reference: list = None           # base_select's rows of the 4B, prompt (a)
    base_model: dict = None
    train_data: dict = None
    expected_parameters: int = None
    make_8bit: object = B4.make_optimizer_8bit
    checkpointing: object = B4.enable_checkpointing
    checkpointing_off: object = None
    operation: object = L.operation
    log: object = R4.log
    per_question: dict = field(default_factory=dict)      # {who: rows} -> exam_<who>.jsonl
    ruler_detail: dict = field(default_factory=dict)      # {who: {...}} -> rulers_<who>.json
    loss_rows: list = field(default_factory=list)         # -> train_loss.jsonl


def disable_checkpointing(model):
    model.gradient_checkpointing_disable()
    if getattr(model, "is_gradient_checkpointing", None) is not False:
        raise Stop("gradient checkpointing is still on after gradient_checkpointing_disable()")


@contextlib.contextmanager
def exam_kind(kind):
    """base_select.score_model scores the prompt kinds of base_select.KINDS ((a), (b)); for its length the kinds are
    the one given ((a), or (c) for rag), so the function itself is used unchanged."""
    old = BS.KINDS
    BS.KINDS = (kind,)
    try:
        yield
    finally:
        BS.KINDS = old


def score_exam(env, model, kind, who, op):
    """One letter scoring of the 360 questions with prompt `kind` by base_select.score_model (chat template,
    enable_thinking=False, no prefix, the next token's logits on the option letters, a tie is wrong; its recheck of
    10 questions). The float32 model runs under bf16 autocast (the forward pass of the training step; base_select's
    model was loaded in bf16). Returns the record; the per-question rows go to env.per_question[who]."""
    dev_type = torch.device(env.device).type
    with op("exam", "%s: exam (%s), %d questions" % (who, kind, len(env.questions))) as t:
        with exam_kind(kind), torch.autocast(device_type=dev_type, dtype=torch.bfloat16):
            rows, info = BS.score_model(model, env.tok, who, FAMILY, env.questions, env.device)
    if len(rows) != len(env.questions) or any(r["prompt"] != kind for r in rows):
        raise Stop("%s: the scoring returned %d rows" % (who, len(rows)))
    cells = S3.exam_cells(rows)
    env.per_question[who] = rows
    env.log("%s: exam (%s) %.1f s: %s (GPU clock %.0f s)" % (who, kind, t["seconds"], ", ".join(
        "%s %d/%d" % (s, cells[s]["correct"], cells[s]["n"]) for s in S3.SCOPES), env.clock.elapsed()))
    return {"who": who, "prompt": kind, "cells": cells, "accuracy": {s: S3.accuracy(c) for s, c in cells.items()},
            "precision": "float32 weights, torch.autocast(bfloat16)", "info": info, "seconds": t["seconds"],
            "file": EXAM_FILE % who}


def compare_base(rows, reference):
    """B1: this run's base (a) against base_select's qwen3-4b (a), question by question: "equal" = every question's
    choice is the same. The logits are compared too (recorded only: base_select's model was bf16)."""
    ref = {r["id"]: r for r in reference}
    if set(ref) != {r["id"] for r in rows}:
        raise Stop("base_select's record and this run do not hold the same questions")
    differ = [{"id": r["id"], "this_run": r["choice"], "base_select": ref[r["id"]]["choice"], "answer": r["answer"]}
              for r in rows if r["choice"] != ref[r["id"]]["choice"]]
    same_logits = sum(1 for r in rows if r["logits"] == ref[r["id"]]["logits"])
    return {"equal": not differ, "questions": len(rows), "differing_choices": len(differ), "differing": differ,
            "questions_with_equal_logits": same_logits,
            "base_select_correct": sum(1 for r in reference if r["correct"]),
            "this_run_correct": sum(1 for r in rows if r["correct"]),
            "mark": None if not differ else S3.BASE_MISMATCH, "reference": str(R4.shown(BASE_SELECT_ROWS))}


def check_retrieval(library, questions, rules):
    """B2: E2B's retrieval over the 84 sections against exam_v1's records: per question the retrieved rule ids
    (in order) and the prompt built from them (exam_v1's build_exam.with_reference) against `retrieval` and
    prompt (c). "equal": all the same."""
    ids_differ, prompt_differ = [], []
    for q in questions:
        idx = library.retrieve(q["prompt_a"])
        got = [rules[i]["id"] for i in idx]
        if got != q["retrieval"]["retrieved"] or q["retrieval"]["k"] != library.k:
            ids_differ.append({"id": q["id"], "this_run": got, "exam_v1": q["retrieval"]["retrieved"]})
        if PROMPT_C_HEAD + "\n\n".join(rules[i]["text"] for i in idx) + "\n\n" + q["prompt_a"] != q["prompt_c"]:
            prompt_differ.append(q["id"])
    equal = not ids_differ and not prompt_differ
    return {"equal": equal, "questions": len(questions), "k": library.k, "words": library.pattern,
            "library_rows": len(library.rows), "differing_retrievals": len(ids_differ),
            "differing": ids_differ[:20], "differing_prompts": len(prompt_differ),
            "differing_prompt_ids": prompt_differ[:20], "mark": None if equal else S3.RAG_MISMATCH,
            "scored_prompt": "exam_v1's prompt (c) as it stands in dev_questions.jsonl"}


def stage_spec(contract):
    """The one stage of A2: E2B's F-stage1 configuration (seed 101, 8 sentences a step from one stream) with 120
    steps."""
    spec = dataclasses.replace(T.stage_spec(contract, S3.E2B_STAGE, S3.SEED, run=S3.STAGE_NAME), steps=S3.STEPS)
    if tuple(tuple(p) for p in spec.parts) != ((S3.STREAM_KEY, S3.PER_STEP),) or spec.method != "F":
        raise Stop("E2B's %s is not one stream of %d sentences a step: %r" % (S3.E2B_STAGE, S3.PER_STEP, spec.parts))
    return spec


def check_plan(contract):
    """The recipe written in skel3_logic against base4b's recipe B and E2B's frozen contract."""
    got = B4.check_plan(contract)
    spec = stage_spec(contract)
    c = S3.RECIPE
    if (c["learning_rate_peak"], c["warmup_steps"], c["grad_clip_norm"], c["seed"], c["sentences_per_step"]) != (
            spec.learning_rate, contract.warmup, contract.v1b.training.grad_clip_norm, S3.SEED, S3.PER_STEP) or \
            (c["learning_rate_peak"], c["warmup_steps"], c["grad_clip_norm"]) != (3e-05, 30, 1.0) or \
            c["optimizer_kind"] != "adamw8bit" or c["gradient_checkpointing"] is not True or \
            S3.CHECKPOINTS != (40, 80, 120) or S3.STEPS != 120 or contract.rag.top_k != 4:
        raise Stop("the recipe of skel3_logic is not part A's: %r" % (c,))
    return dict(got, steps=spec.steps, parts=[list(p) for p in spec.parts], rag_top_k=contract.rag.top_k,
                rag_words=contract.rag.word_pattern)


def new_model(env, rec, op, what):
    """A fresh N: parameter count and dtype checked."""
    with op("load", what):
        model = env.load_base()
    rec["parameters"] = T.count_parameters(model)
    if env.expected_parameters is not None and rec["parameters"] != env.expected_parameters:
        raise Stop("the loaded model has %d parameters, base_select recorded %d" % (rec["parameters"],
                                                                                     env.expected_parameters))
    dtypes = sorted({str(p.dtype) for p in model.parameters()})
    if dtypes != ["torch.float32"]:
        raise Stop("parameter dtypes %s, expected float32 only" % dtypes)
    model.eval()
    return model


def sha_of(model, rec, key, what, op):
    with op("state_sha", "state_sha256 %s" % what):
        rec.setdefault("hashes", {})[key] = sha = T.state_sha256(model)
    return sha


def n_model(env, rec, shared, op):
    """The N the segment works on: the one the segment before left untouched, or a fresh one (hashed and compared
    with N's record)."""
    if shared.get("state") == N_STATE:
        return shared["model"]
    shared.pop("model", None)
    B4.release(env.device)
    shared["state"] = OTHER_STATE
    model = new_model(env, rec, op, "N loaded fresh")
    sha = sha_of(model, rec, "n", "of N", op)
    want = env.n_sha or shared.get("n_sha")
    if want is not None and sha != want:
        raise Stop("N has state_sha256 %s, the record %s" % (sha, want))
    shared.update(model=model, state=N_STATE, n_sha=sha)
    return model


# ------------------------------------------------------------------------------------------------ the segments

def segment_base(env, rec, shared, op):
    model = n_model(env, rec, shared, op)
    rec["n_state_sha256"], rec["n_record_state_sha256"] = shared["n_sha"], env.n_sha
    with MO.open_mode(MO.BASE, model) as session:
        rec["mode"] = session.record()
        rec["exam"] = score_exam(env, session.model, "a", "base", op)
    if env.base_reference is None:
        rec["compare"] = {"equal": None, "note": "no base_select record to compare with (smoke)"}
    else:
        rec["compare"] = cmp = compare_base(env.per_question["base"], env.base_reference)
        env.log("base (a) against base_select's qwen3-4b (a): %d of %d choices differ, %d questions with equal "
                "logits: %s" % (cmp["differing_choices"], cmp["questions"], cmp["questions_with_equal_logits"],
                                "EQUAL" if cmp["equal"] else S3.BASE_MISMATCH))
    rec["why"] = "exam (a) scored"


def segment_rag(env, rec, shared, op):
    model = n_model(env, rec, shared, op)
    with MO.open_mode(MO.RAG, model, train_f=env.rules, rag=env.contract.rag) as session:
        rec["mode"] = session.record()
        rec["retrieval"] = rt = check_retrieval(session.library, env.questions, env.rules)
        env.log("rag: retrieval over %d sections, k = %d: %d retrievals and %d prompts differ from exam_v1's: %s" % (
            rt["library_rows"], rt["k"], rt["differing_retrievals"], rt["differing_prompts"],
            "EQUAL" if rt["equal"] else S3.RAG_MISMATCH))
        rec["exam"] = score_exam(env, session.model, "c", "rag", op)
    rec["why"] = "exam (c) scored"


def segment_train(env, rec, shared, op):
    model = n_model(env, rec, shared, op)
    spec = stage_spec(env.contract)
    rec.update(run=spec.run, e2b_stage=spec.stage, parts=[list(p) for p in spec.parts], seed=spec.seed,
               steps_planned=spec.steps, steps_run=0, sentences=len(env.seqs), checkpoints={},
               step_seconds=[], loss=[], file=LOSS_FILE)
    kind = "step_B"
    holder = {}

    def make(params, tr, peak_lr, weight_decay):
        holder["params"], holder["opt"] = params, env.make_8bit(params, tr, peak_lr, weight_decay)
        return holder["opt"]

    def light_check(step):
        """B3, under the guard of train.train_stage's events (as sb16_train.train_f's own `event`)."""
        params, opt = holder["params"], holder["opt"]
        who = "step%d" % step
        before = T._rng_state(env.device)
        T.release_gradients(params, env.device)
        versions = T._versions(params, opt)
        point = rec["checkpoints"][str(step)] = {"step": step, "light": True, "exam": None, "rulers": {},
                                                 "file": RULER_FILE % who, "clock_seconds": env.clock.elapsed()}
        model.eval()
        try:
            with torch.no_grad():
                point["exam"] = score_exam(env, model, "a", who, op)
                env.rulers(model, S3.RULERS_LIGHT, who, op, point["rulers"], env.ruler_detail.setdefault(who, {}))
        finally:
            model.train()
            B4.release(env.device)
        if not T._same_rng(before, T._rng_state(env.device)):
            raise Stop("the light check at step %d changed a random stream" % step)
        if T._versions(params, opt) != versions:
            raise Stop("the light check at step %d changed a parameter or the optimizer state" % step)
        env.write()

    def log_fn(entry):
        s = entry["step"]
        rec["steps_run"] = s
        rec["step_seconds"].append(entry["step_seconds"])
        rec["loss"].append(entry["loss"])
        env.loss_rows.append({"step": s, "loss": entry["loss"], "lr": entry["lr"], "grad_norm": entry["grad_norm"],
                              "fact_tokens": entry["fact_tokens"], "step_seconds": entry["step_seconds"],
                              "sentences": [i for _, i in entry["rows"]]})
        if s in S3.LIGHT:
            light_check(s)

    env.checkpointing(model)
    rec["gradient_checkpointing"] = True
    torch.manual_seed(S3.SEED)                   # nothing in the training draws from it (E2B's streams)
    shared["state"] = OTHER_STATE
    old = T.make_optimizer
    T.make_optimizer = make
    try:
        CT.train_f(model, {"batch1": env.seqs, "batch2": env.seqs}, spec, env.contract, env.mode, env.device,
                   op=op, step_kind=kind, log_fn=log_fn, streams_n=len(env.seqs))
    finally:
        T.make_optimizer = old
        holder.clear()
        for p in model.parameters():
            p.grad = None
        B4.release(env.device)
    (env.checkpointing_off or disable_checkpointing)(model)
    model.requires_grad_(False)
    model.eval()
    if rec["steps_run"] != S3.STEPS:
        raise Stop("training ended after %d of %d steps" % (rec["steps_run"], S3.STEPS))
    pk = rec["memory_peaks"].get(kind)
    if pk is not None:
        rec["max_memory_allocated_gb"], rec["max_memory_reserved_gb"] = (S3.gb(pk["max_memory_allocated"]),
                                                                        S3.gb(pk["max_memory_reserved"]))
    s = sorted(rec["step_seconds"])
    rec["step_seconds_median"], rec["step_seconds_max"] = (s[(len(s) - 1) // 2] + s[len(s) // 2]) / 2, s[-1]
    shared["state"] = TRAINED_STATE
    rec["why"] = "%d steps; loss %.4f -> %.4f" % (rec["steps_run"], rec["loss"][0], rec["loss"][-1])


def segment_delta(env, rec, shared, op):
    if shared.get("state") != TRAINED_STATE:
        raise Skip("no trained model: the segment train did not complete")
    model, n_sha = shared["model"], shared["n_sha"]
    rec.update(hashes={"n_record": n_sha}, checks={k: None for k, _ in S3.DELTA_CHECKS}, delta_file=None)
    h, checks = rec["hashes"], rec["checks"]
    shared["state"] = OTHER_STATE
    trained = sha_of(model, rec, "trained", "of the trained model", op)
    n2 = new_model(env, rec, op, "a second N (for the difference)")
    h["n_equal"] = sha_of(n2, rec, "n", "of the second N", op) == n_sha
    if not h["n_equal"]:
        raise Stop("the second N has state_sha256 %s, N's %s" % (h["n"], n_sha))
    with op("delta_make", "difference trained - N (bit patterns)"):
        module = DL.DeltaModule.between(model, n2)
        T._sync(env.device)
    n2 = None
    B4.release(env.device)
    info = {"tensors": len(module.names()), "values": module.n_parameters(), "changed_values": module.n_changed(),
            "aliases": dict(module.aliases)}
    path = env.module_dir / DELTA_NAME
    with op("save", "difference file"):
        saved = DL.save_delta(module, path, n_sha, trained, env.base_model, env.train_data, {
            "task": "SKEL-3", "seed": S3.SEED, "recipe": S3.RECIPE["name"], "steps": S3.STEPS,
            "stage": S3.STAGE_NAME})
    with op("hash_file", "sha256 of the difference file"):
        saved["sha256"] = SM.file_sha256(saved["path"])
    rec["delta_file"] = dict(saved, kind=DL.FILE_KIND, form=DL.FORM, outside_repository=R4.outside_repo(path),
                             **info)
    env.log("difference saved: %s (%d bytes, sha256 %s; %d values in %d tensors, %d changed)" % (
        saved["path"], saved["bytes"], saved["sha256"], info["values"], info["tensors"], info["changed_values"]))
    module.adopt(model)                          # the trained model is N + the difference
    with op("delta_apply", "difference taken off the trained model"):
        module.detach()
        T._sync(env.device)
    module = None
    gc.collect()
    checks["detached_equals_n"] = sha_of(model, rec, "detached", "after the difference is taken off", op) == n_sha
    if not checks["detached_equals_n"]:
        rec["why"] = "taken off: state_sha256 %s is not N's %s" % (h["detached"], n_sha)
        return
    shared["state"] = N_STATE
    try:
        with op("reload", "mode=module: difference file read, N's state_sha256 checked, hung on"):
            session = MO.open_mode(MO.MODULE, model, module_file=saved["path"])
            T._sync(env.device)
    except SM.ModuleRefused as e:
        checks["reattached_equals_trained"] = False
        rec["why"] = "the difference file is refused: %s" % e
        return
    shared["state"] = OTHER_STATE
    mrec = session.module_record
    same_file = (mrec["sha256"] == saved["sha256"] and mrec["kind"] == DL.FILE_KIND and
                 mrec["trained_state_sha256"] == trained)
    rec["delta_file"]["reloaded"] = dict({k: mrec[k] for k in ("sha256", "bytes", "kind", "base_state_sha256_now",
                                                               "trained_state_sha256", "module_state_sha256")},
                                         same_file=same_file)
    ok = sha_of(model, rec, "reattached", "with the difference of the file hung on", op) == trained
    checks["reattached_equals_trained"] = ok and same_file
    rec["mode"] = session.record()
    if not checks["reattached_equals_trained"]:
        session.close()
        rec["why"] = "hung on again: state_sha256 %s, the trained model's %s (the file read is the file saved: %s)" % (
            h["reattached"], trained, same_file)
        return
    shared["session"] = session                 # stays open: the segment module measures with it hung on
    rec["why"] = "saved (%d bytes); taken off = N; hung on again = trained" % saved["bytes"]


def segment_module(env, rec, shared, op):
    session = shared.get("session")
    if session is None or session.closed:
        raise Skip("no module hung on: the segment delta did not end with the difference file hung on")
    model, who = session.model, "module"
    rec.update(mode=session.record(), exam=None, rulers={}, checks={S3.CLOSED_CHECK: None}, file=RULER_FILE % who)
    model.eval()
    try:
        with torch.no_grad():
            rec["exam"] = score_exam(env, model, "a", who, op)
            env.write()
            env.rulers(model, S3.RULERS_FULL, who, op, rec["rulers"], env.ruler_detail.setdefault(who, {}))
    finally:
        with op("delta_apply", "session closed: difference taken off"):
            session.close()
            T._sync(env.device)
        shared.pop("session", None)
        closed = sha_of(model, rec, "closed", "after the session is closed", op)
        rec["checks"][S3.CLOSED_CHECK] = closed == shared["n_sha"]
        rec["closed_without_module"] = SM.attached_module(model) is None
        shared["state"] = N_STATE if rec["checks"][S3.CLOSED_CHECK] else OTHER_STATE
    rec["why"] = "full check done; taken off: %s" % ("= N" if rec["checks"][S3.CLOSED_CHECK] else "NOT N")


SEGMENT_FNS = ((S3.SEG_BASE, segment_base), (S3.SEG_RAG, segment_rag), (S3.SEG_TRAIN, segment_train),
               (S3.SEG_DELTA, segment_delta), (S3.SEG_MODULE, segment_module))


def run_segments(env, res):
    """The five segments in order (module docstring). A segment that raises is ERROR and the later ones still get
    their turn (each refuses by itself what it cannot do); a Stop of a check ends the run."""
    segs = res["segments"]
    shared = {}
    try:
        for name, fn in SEGMENT_FNS:
            rec = segs[name]
            if not env.clock.may_start_segment():
                rec.update(status=S3.NOT_RUN, why="GPU clock %.0f s >= %d s: no new segment" % (
                    env.clock.elapsed(), S3.SOFT_SECONDS))
                continue
            rec.update(status=S3.RUNNING, why="started at GPU clock %.0f s" % env.clock.elapsed(),
                       clock_start_seconds=env.clock.elapsed(), seconds={}, memory_peaks={})
            env.write()
            env.log("segment %s (GPU clock %.0f s)" % (name, env.clock.elapsed()))
            op = env.operation(env.clock, env.device, rec["seconds"], rec["memory_peaks"])
            stop = None
            try:
                fn(env, rec, shared, op)
                rec["status"] = S3.DONE
            except Skip as e:
                rec.update(status=S3.NOT_RUN, why=str(e))
            except Stop as e:
                rec.update(status=S3.ERROR, why="stopped by a check: %s" % e)
                stop = e
            except Exception as e:               # noqa: BLE001 -- recorded; the later segments decide for themselves
                rec.update(status=S3.OOM if B4.is_oom(e) else S3.ERROR,
                           why="%s: %s" % (type(e).__name__, str(e)[:400]), traceback=traceback.format_exc())
            rec["clock_end_seconds"] = env.clock.elapsed()
            env.write()
            how = env.commit(name)
            env.log("segment %s: %s; %s (GPU clock %.0f s); %s" % (
                name, rec["status"], rec["why"], env.clock.elapsed(), how))
            if stop is not None and name in (S3.SEG_BASE, S3.SEG_RAG):
                raise stop                       # N is not N, or the exam cannot be scored: nothing after it stands
    finally:
        session = shared.pop("session", None)
        if session is not None:
            session.close()
        shared.clear()
        B4.release(env.device)
    return env.write()


# ------------------------------------------------------------------------------------------------ the rulers

def e2b_rulers(ctx):
    """The rulers of the A100 run: E2B's evaluation code, fixed item sets and seeds (DEV only) -- D1 by
    evaluate.evaluate_model(parts=("d1",)) and the D1-diff level of stats.d1_statistic (base4b's reference NLL is the
    same statistic of N), D2' by run_sb4.part_d2prime (SB4's method 4 plain), GSM8K 200 and IFEval 150 by
    run_sb4.part_generation."""
    cev = ctx.contract.v1b.evaluation

    def rulers(model, wanted, who, op, values, detail):
        m = {"name": who, "parts_done": []}
        if "d1_diff" in wanted:
            with op("d1", "%s: D1 DEV evaluation" % who) as t:
                ev = E.evaluate_model(model, ctx.tok, ctx.rows, ctx.templates, ctx.ev, ctx.mode, ctx.device,
                                      parts=("d1",))
            doms = [w["domain"] for w in ev["d1"]]
            nll = S.window_nll(ev["d1"])
            values["d1_diff"] = S.d1_statistic(nll, doms, S.metric_domains("D1-diff", cev))
            detail["d1"] = {"windows": len(nll), "seconds": t["seconds"], "rows": ev["d1"],
                            "levels": {k: S.d1_statistic(nll, doms, S.metric_domains(k, cev))
                                       for k in S.d1_metrics(cev)}}
            R4.log("%s: D1 %.1f s; D1-diff NLL %.4f (reference %.4f) (GPU clock %.0f s)" % (
                who, t["seconds"], values["d1_diff"], S3.REFERENCE_NLL, ctx.guard.seconds()))
        if "d2prime" in wanted:
            R4.part_d2prime(ctx, model, m, op)
            values["d2prime"] = m["d2prime"]["acc"]
            detail["d2prime"] = m["d2prime"]
        if "gsm8k" in wanted:
            R4.part_generation(ctx, model, m, op, "gsm8k")
            rows = m["gsm8k"]["rows"]
            values["gsm8k"] = Fraction(sum(1 for r in rows if r["correct"]), len(rows))
            detail["gsm8k"] = m["gsm8k"]
        if "ifeval_loose" in wanted:
            R4.part_generation(ctx, model, m, op, "ifeval")
            ife = EV.ifeval_summary(m["ifeval"]["rows"])
            values["ifeval_loose"] = ife["loose"]
            detail["ifeval"] = dict(m["ifeval"], strict=ife["strict"], loose=ife["loose"])
    return rulers


# ------------------------------------------------------------------------------------------------ output

def new_result(extra):
    res = {"label": S3.LABEL, "task": "SKEL-3 (metrix/skeleton/OWNER_MESSAGE_3.md)", "verdicts": None,
           "recipe": dict(S3.RECIPE), "lines": S3.lines_record(),
           "segments": {name: {"status": S3.NOT_RUN, "why": "not reached"} for name in S3.SEGMENTS}}
    res.update(extra)
    return res


def jsonl(head, rows):
    return "".join(json.dumps(R4.plain(r), ensure_ascii=False) + "\n" for r in [head] + list(rows))


def writer(env, res, out_dir, note=None):
    """write(): the words from the records, then every output file (atomic). Returns the verdict record."""
    out_dir = Path(out_dir)

    def write():
        v = S3.verdicts(res["segments"])
        res["verdicts"] = v
        res["gpu_clock_seconds"], res["written_utc"] = env.clock.elapsed(), R4.utc()
        res["test_guard_refused"] = list(SD._GUARD["refused"])
        res["files"] = {"per_question": sorted(EXAM_FILE % w for w in env.per_question),
                        "rulers": sorted(RULER_FILE % w for w in env.ruler_detail if env.ruler_detail[w]),
                        "loss": LOSS_FILE if env.loss_rows else None}
        out_dir.mkdir(parents=True, exist_ok=True)
        head = {"label": S3.LABEL, "header": True, "task": "SKEL-3", "note": note}
        for who, rows in env.per_question.items():
            R4.write_atomic(out_dir / (EXAM_FILE % who), jsonl(dict(head, who=who, rows=len(rows)), rows))
        for who, detail in env.ruler_detail.items():
            if detail:
                R4.write_atomic(out_dir / (RULER_FILE % who), S3.dump(R4.plain(dict(
                    {"label": S3.LABEL, "note": note, "who": who}, **detail))))
        if env.loss_rows:
            R4.write_atomic(out_dir / LOSS_FILE, jsonl(dict(head, rows=len(env.loss_rows)), env.loss_rows))
        R4.write_atomic(out_dir / RESULT_JSON, S3.dump(R4.plain(res)))
        R4.write_atomic(out_dir / SUMMARY_MD, S3.summary_md(R4.plain(res), note))
        return v
    return write


def commit_and_push(segment):
    """The output files by their paths, committed and pushed (plain push; never forced, no tags)."""
    paths = sorted(str(p) for p in RESULTS_DIR.iterdir() if p.is_file() and not p.name.endswith(".tmp"))
    B4.git("add", "--", *paths)
    B4.git("commit", "-m", "metrix skeleton: SKEL-3 segment %s on the A100 (SANDBOX: not evidence)" % segment)
    B4.git("push", "origin", BRANCH)
    return "committed and pushed"


def log_words(v, log=R4.log):
    for step, m in v["module"].items():
        log("step %s: %s%s" % (step, m["shown"] or "no word", "" if not m["incomplete"] else " [not measured: %s]" %
                               "; ".join(m["incomplete"])))
    log("rag: %s" % (v["rag"]["word"] or "no word [not measured: %s]" % "; ".join(v["rag"]["incomplete"])))
    log("delta: %s%s%s" % (v["delta"]["word"], "" if not v["delta"]["failed"] else " (%s)" % ", ".join(
        v["delta"]["failed"]), "" if not v["delta"]["incomplete"] else " [not measured: %s]" % ", ".join(
            v["delta"]["incomplete"])))
    log("marks: %s" % (", ".join(v["marks"]) or "none"))


# ------------------------------------------------------------------------------------------------ the checks (B7)

def check_disk(work):
    free = shutil.disk_usage(work).free
    if free < S3.DISK_NEEDED:
        raise Stop("%s has %d bytes free; the difference file needs %d (2 x %d x 4 + 10^9)" % (
            work, free, S3.DISK_NEEDED, S3.MODEL_PARAMETERS))
    return free


def checks_before(work):
    """B7 and B4's disk rule, before the clock: prints every checked value; a check that does not hold raises
    Stop. The determinism settings come before this (main)."""
    if os.environ.get(B4.CP.DETERMINISM_ENV) != S3.CUBLAS:
        raise Stop("%s is %r, not %s" % (B4.CP.DETERMINISM_ENV, os.environ.get(B4.CP.DETERMINISM_ENV), S3.CUBLAS))
    print("%s=%s (set before any CUDA operation)" % (B4.CP.DETERMINISM_ENV, S3.CUBLAS))
    if not R4.outside_repo(work):
        raise Stop("--work %s is inside the repository" % work)
    if B4.git("branch", "--show-current") != BRANCH:
        raise Stop("not on branch %s" % BRANCH)
    B4.git("fetch", "origin", BRANCH)
    head = B4.git("rev-parse", "HEAD")
    if head != B4.git("rev-parse", "origin/" + BRANCH):
        raise Stop("HEAD differs from origin/%s" % BRANCH)
    dirty = B4.git("status", "--porcelain", "--", "metrix")
    if dirty:
        raise Stop("uncommitted changes under metrix/:\n%s" % dirty)
    print("branch %s head %s (= origin/%s)" % (BRANCH, head, BRANCH))
    print("metrix/CLAUDE.md holds: %s" % B4.check_rules_line())
    ref = B4.reference_model()
    if ref["actual_parameters"] != S3.MODEL_PARAMETERS:
        raise Stop("base_select recorded %d parameters, skel3_logic holds %d" % (ref["actual_parameters"],
                                                                                  S3.MODEL_PARAMETERS))
    print("base_select recorded %s @ %s: %d files, %d parameters" % (ref["hf_name"], ref["revision"],
                                                                    len(ref["files"]), ref["actual_parameters"]))
    BS.check_exam_data()
    hashes = BS.exam_data_hashes()
    print("exam_v1 data: %d files equal to the sha256 of its README (%s)" % (len(hashes), ", ".join(
        "%s %s" % (k.split("/")[-1], v[1][:12]) for k, v in hashes.items())))
    n = n_baseline_record()
    print("base4b's N record: state_sha256 %s; D1-diff reference NLL %r; D2' %s, GSM8K %s, IFEval loose %s" % (
        n["state_sha256"], n["reference_nll"], n["baselines"]["d2prime"], n["baselines"]["gsm8k"],
        n["baselines"]["ifeval_loose"]))
    if RESULTS_DIR.exists() and any(p.is_file() for p in RESULTS_DIR.iterdir()):
        raise Stop("results already exist in %s: existing records are never overwritten" % R4.shown(RESULTS_DIR))
    print("results already there: none")
    Path(work).mkdir(parents=True, exist_ok=True)
    free = check_disk(work)
    print("free disk in %s: %d bytes (needed: %d)" % (work, free, S3.DISK_NEEDED))
    gpu = B4.gpu_record()
    print("GPU %(name)s, %(total_memory)d bytes (the same name as base_select's run: %(same_as_base_select)s)" % gpu)
    bnb = B4.check_bitsandbytes()
    print("bitsandbytes %s (AdamW8bit imported)" % bnb)
    return {"head": head, "gpu": gpu, "bitsandbytes": bnb, "reference": ref, "n": n, "free_disk_bytes": free,
            "exam_data_sha256": {k: v[1] for k, v in hashes.items()}}


def train_data_record(train_rows, seqs):
    return {"file": str(R4.shown(TRAIN_FILE)), "file_sha256": SD.file_sha256(TRAIN_FILE), "rows": len(train_rows),
            "sentences_sha256": SM.data_sha256([[r["fact_id"], r["text"]] for r in train_rows]),
            "token_ids_sha256": SM.data_sha256([list(s) for s in seqs]),
            "tokens": sum(len(s) for s in seqs), "longest": max(len(s) for s in seqs)}


# ------------------------------------------------------------------------------------------------ main

def cmd_run(a):
    pre = checks_before(a.work)
    work = Path(a.work).resolve()
    clock = L.Clock(work / "clock.json")
    if not clock.may_start_segment():
        raise Stop("the GPU clock of %s is at %.0f s: nothing is started" % (clock.path, clock.elapsed()))
    S3.start_watchdog(clock)
    R4.log("GPU clock started (%s); hard stop at %d s" % (clock.path, S3.HARD_SECONDS))
    ns = argparse.Namespace(inputs=a.inputs, work=a.work, smoke=False, sim_clock=None)
    st = R6.common_setup(ns, OWNER_REL, "SKEL-3", RESULTS_DIR, SMOKE_DIR, None, (RESULT_JSON, SUMMARY_MD), "%s")
    contract, fz = st["contract"], st["fz"]
    plan = check_plan(contract)
    questions, rules, train_rows = load_exam()
    t0 = time.time()
    mdir = B4.fetch_model(st["inputs"])
    t1 = time.time()
    listed = B4.list_files(mdir)
    t2 = time.time()
    checked = B4.check_files(mdir, listed, pre["reference"], st["inputs"] / B4.TOKENIZER_DIR, D.params(fz).qwen_files)
    R4.log("4B files: %d files downloaded in %.1f s, sha256 in %.1f s; equal to base_select's record; tokenizer "
           "files equal to E2B's (GPU clock %.0f s)" % (len(listed), t1 - t0, t2 - t1, clock.elapsed()))
    tok = st["tok"]
    seqs = T.encode_corpus(tok, train_rows, contract.v1b.training.endoftext_id)
    model_rec = {"repo": S3.MODEL_REPO, "revision": S3.MODEL_REVISION, "dir": str(mdir),
                 "parameters": pre["reference"]["actual_parameters"]}

    def load_base():
        return T.load_model(mdir, st["device"])

    ctx = R6.make_context(st, clock, None, load_base, None, None, None, None)
    stamp = R4.utc().replace("-", "").replace(":", "")
    env = Env(contract=contract, mode=st["mode"], device=st["device"], clock=clock, load_base=load_base, tok=tok,
              questions=questions, rules=rules, seqs=seqs, rulers=e2b_rulers(ctx),
              module_dir=work / "modules" / stamp, commit=commit_and_push, n_sha=pre["n"]["state_sha256"],
              base_reference=base_select_reference(), base_model=model_rec,
              train_data=train_data_record(train_rows, seqs),
              expected_parameters=pre["reference"]["actual_parameters"])
    import transformers
    res = new_result({
        "started_utc": R4.utc(), "model": model_rec, "run_commit": pre["head"], "branch": BRANCH,
        "hostname": socket.gethostname(), "environment": "rented GPU machine", "gpu": pre["gpu"],
        "device": st["device_rec"], "torch": torch.__version__, "transformers": transformers.__version__,
        "bitsandbytes": pre["bitsandbytes"], "python": sys.version.split()[0], "determinism": st["determinism"],
        "determinism_first": B4.DETERMINISM["settings"], "command": sys.argv, "plan_from_contract": plan,
        "files_4b": {"files": listed, "checked": checked,
                     "seconds": {"download": round(t1 - t0, 3), "sha256": round(t2 - t1, 3)}},
        "exam": {"questions": len(questions), "sections": len(rules), "data_sha256": pre["exam_data_sha256"]},
        "train_data": env.train_data, "n_record": pre["n"],
        "disk": {"dir": str(work), "free_bytes_before": pre["free_disk_bytes"], "needed_bytes": S3.DISK_NEEDED},
        "code_sha256": {n: hashlib.sha256((HERE / n).read_bytes()).hexdigest() for n in CODE_FILES},
        "records_read": R6.records_sha256((B4.BASE_SELECT_MANIFEST, BASE_SELECT_ROWS, N_BASELINE)),
        "data": st["data_rec"], "data_note": st["data_note"],
        "frozen_e2b": {"protocol_frozen": fz.record.version, "freeze_commit": fz.record.commit},
        "clock": {"file": str(clock.path), "start_unix": clock.start}})
    env.write = writer(env, res, RESULTS_DIR)
    v = run_segments(env, res)
    log_words(v)
    print("RESULT: DONE")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="run_skel3.py")
    ap.add_argument("--inputs")
    ap.add_argument("--work")
    ap.add_argument("--preflight", action="store_true")
    ap.add_argument("--smoke", action="store_true")
    a = ap.parse_args(argv)
    print(S3.LABEL, flush=True)
    try:
        det = B4.set_determinism_first()             # before anything that touches CUDA (part F)
        print("determinism set before any CUDA operation: %s=%s" % (B4.CP.DETERMINISM_ENV,
                                                                    det[B4.CP.DETERMINISM_ENV]))
        if a.smoke:
            import skel3_smoke
            return skel3_smoke.run(sys.modules[__name__])
        if not a.inputs or not a.work:
            ap.error("--inputs and --work are required (except with --smoke)")
        if a.preflight:
            checks_before(a.work)
            print("RESULT: PASS")
            return 0
        return cmd_run(a)
    except Stop as e:
        print("STOP: %s" % e)
        print("RESULT: STOPPED")
        return 2


if __name__ == "__main__":
    sys.exit(main())
