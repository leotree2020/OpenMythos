"""Orchestration of METRIX E2B: protocol section 12 (segment T, segments 1-8, TEST steps 10-13), run by
metrix/e2b/run_e2b.py.

The Owner's implementation task, part C (metrix/e2b/approvals/01_implementation_task_order.md); E2B protocol sections 5
(stages, streams), 6 (checks, the stop rule, arm status, the early end within an arm), 7 (shared stage 1, E1-E4), 8 (N,
RAG, Z), 9 (evaluations, the TEST list), 10 (every quantity; metrics.py), 11 (PN, T1, T3, stop codes, final status),
12 (segments: every segment's records committed and pushed at its end, the next segment started at once; the program
never waits between segments), 13 (compute: ST7 with the look-ahead, ST11), 14 (records, termination check), 16
(approvals).

Commands (run_e2b.py; every command prints RESULT: PASS / RESULT: FAIL, exit 0 only on PASS):
  gpu-trial       segment T (not part of the formal run): on the machine of the formal run after the Owner's approval of
                  the rental and H (gpu_rental) is pushed: the non-TEST data generated into <work>/gpu_trial/data and
                  checked against the reference hashes; seed 909: F stage 1 12 steps (coarse checks 6, 12, forced
                  per-step checks 7-11; forced save + full DEV evaluation), E1 (the same 12 steps from a fresh base
                  without checks: the same state_sha256), from the reloaded stage-1 checkpoint (E2) F-seq, F-rep4,
                  F-rep1 stage 2 (coarse 6, 12, per-step 7-11) and Z (lr 0; coarse 6, 12; (i), (ii)) 12 steps each
                  (F-seq forced save + full DEV evaluation), F-cons stage 3 12 steps from the
                  reloaded F-seq trial end, A stage 1 (forced save + full DEV evaluation) and A stage 2 from its
                  reload, 12 steps each; the RAG DEV evaluation on the base; the TEST evaluation code on the reloaded
                  F-seq trial end with the DEV files; every part's CUDA peaks and seconds (each check part named by
                  its kind: "coarse check", "per-step check"); ST20 (E2-I10). Its own GPU
                  clock (<work>/gpu_trial/gpu_clock.json; not counted in H). gpu_trial/trial_record.json and
                  gpu_trial/gpu_clock.json committed and pushed. --smoke: on the CPU with the smoke model, into a
                  throw-away smoke repository.
  formal          segments 1-8 on the A100 (steps 1-9): segment 1 (step 1: the machine of the last passing GPU trial,
                  data and hashes, L1-L8 DEV, ST1; step 2: preflight, ST11, memory; step 3: N DEV + TRAIN closed book,
                  PN / ST2, RAG DEV), segment 2 (F stage 1 then Z per seed; ST23, ST24), segment 3 (F-seq; ST26; ST25
                  at its end), segments 4-6 (F-rep4, F-rep1, F-cons stage 3), segment 7 (A-seq: per seed A stage 1
                  then stage 2), segment 8 (the selection freeze record; also after ST23-ST27, with an empty TEST
                  list; E2-I5); each run's record committed and pushed right after the run, each segment's records
                  (with copies of the GPU clock and device ledger) at its end; then the experiment record of steps 1-9.
                  It stops after step 9 for the Owner's TEST approvals (it never waits for input).
  smoke           the CPU smoke test: segment T and segments 1-8 with the smoke model; the checks' values the decisions
                  read are designed (synthetic.Designed; E2-I1; smoke only, labelled); the TEST commands only as
                  refusals; the synthetic TEST stage (with an excluded D1 TEST window); the second experiment record
                  and the termination self-check.
  test-generate   step 10 (python -m metrix_e2b.test_data; refused while an interpretation is PENDING or the selection
                  freeze record names a stop or an empty TEST list).
  test-evaluate   step 11 (V1-I35 pre-check, every checkpoint's state_sha256 recomputed on the CPU before the marker,
                  TEST evaluated once, no git operation between the marker and the result), then step 12.
  termination-check  step 13, the Executor's self-check (termination.check).

Directories. <work> (outside the repository) holds the data files, the checkpoints, the preflight checkpoint, the
device ledger and the GPU clock (formal), <work>/gpu_trial/ (the trial's data, checkpoints and clock), the TEST files
and the complete TEST evaluations (formal; no TEST content is committed). Formal records go to the repository's
metrix/e2b/results/ (the GPU trial's to metrix/e2b/gpu_trial/); smoke records to <work>/smoke_repo/metrix/e2b/.

E2B: copied from metrix/e2/src/metrix_e2/pipeline.py (commit 45a0c52; SUBMISSION_NOTE.md) and changed only in the
checks and stops of E2B protocol 6 (Run.acquisition_check: the three scorings, each batch its own group; check_groups;
end_check_of: the end-point check of s* = the per-step check + the other-batch scoring; z_compare_groups: Z (ii) per
group), the run records (stop: outcome REACHED / NEVER / COARSE_JUMP, switch_step, threshold; no q0 or tau_os), the ST7
look-ahead (Run.stage_seconds, E2B-I2), Z's coarse checks 6, 12, 18, the GPU trial's checks (trial_spec: forced
per-step checks 7-11; parts named by check kind) and the preflight (one coarse and one per-step check per method,
t_coarse and t_fine), and in names (the entry point run_e2b.py, RUNBOOK_A100_E2B.md, the package metrix_e2b, the commit
message prefix "metrix: E2B"). E2's copy note follows.

Copied from metrix/e1-v1b/src/metrix_e1v1b/pipeline.py (commit b76a77d; SUBMISSION_NOTE.md) and rewritten for E2: the
Run bookkeeping (records, commits, segments, the GPU clock and device ledger, ST12 / ST13 at every step, the smoke
stops), the GPU-trial machine rules, the TEST defenses (the authorization, the checkpoint files and hashes recomputed on
the CPU before the marker, the memory pre-check, the marker, once only, no fetch until the result) and the smoke
repository are v1b's; the steps, the stages, the stop codes, the records and the TEST content are E2's. The parts kept
from v1 and v1b keep their rulings: Review Gate ruling on stage B, 2026-11-29 (item 3, IB-24: between the TEST marker and
the TEST result nothing fetches; item 8, IB-47: N's hash in the TEST marker is the one of the pushed N DEV record), on
stage C (item 5: every TEST checkpoint's state_sha256 recomputed on the CPU before the marker), of 2026-12-02 (items 3b,
4, 5: V1-I34, V1-I35).
"""
import copy
import dataclasses
import gc
import json
import os
import re
import socket
import subprocess
import sys
import time
from fractions import Fraction
from pathlib import Path

import torch

from . import approvals as AP
from . import compute as CP
from . import contract as C
from . import contract_e2 as CE
from . import damage_data as DD
from . import data as D
from . import evaluate as E
from . import frozen as FZ
from . import frozen_e2 as FE
from . import leakage as LK
from . import metrics as MT
from . import mode as M
from . import models as MD
from . import rag as RG
from . import record as R
from . import stats as S
from . import stops as STP
from . import testgate as TG
from . import train as T
from .errors import ImplementationFail, ProtocolStop, ST12Error

DATA_DIR, CHECKPOINT_DIR, PREFLIGHT_DIR, TEST_DIR = "data", "checkpoints", "preflight", "test"
TRIAL_DIR = "gpu_trial"                        # <work>/gpu_trial: the GPU trial's data, checkpoints and clock
TEST_FULL_DIR = "test_evaluations"              # formal: the complete TEST evaluations, outside the repository
SMOKE_REPO_DIR, SMOKE_REMOTE_DIR = "smoke_repo", "smoke_remote"
DEVICE_LEDGER, GPU_CLOCK = "device_ledger.json", "gpu_clock.json"
LABEL_FILE = "LABEL.txt"
# The stops the smoke records as "would stop" and continues (they read result values, timings or this disk).
SMOKE_RECORDED_STOPS = ("ST2", "ST11", "ST18")
# ST23-ST27 (protocol 11.2): the run stops, the selection freeze record is still written (segment 8, empty TEST list;
# E2-I5), then the stop is raised.
FREEZE_STOPS = ("ST23", "ST24", "ST25", "ST26", "ST27")
RES = R.RESULTS_REL
TRIAL_REL = R.GPU_TRIAL_REL
STEP1_REL = RES + "/step1_record.json"
PREFLIGHT_REL = RES + "/preflight_record.json"
RAG_DEV_REL = RES + "/rag_dev_record.json"
RUNS_REL = RES + "/runs"
TEST_DETAILS = "test_details"
# The ignore rules of this repository, copied into the smoke repository so that its commits meet the same rules as the
# formal ones (the root .gitignore ignores every directory named "runs"; metrix/e2/.gitignore re-includes results/runs/).
GITIGNORES = (".gitignore", FE.E2_REL + "/.gitignore")
SMOKE_GIT = ["-c", "user.name=metrix-smoke", "-c", "user.email=metrix-smoke@invalid", "-c", "commit.gpgsign=false"]

# Per-unit fields of the committed results (protocol 14: every per-unit value; no question, window or item text, no
# token ids). D2 rows carry the index (0-3) of the correct option (V1-I30).
QA_KEYS = ("fact_id", "template_id", "answer_index", "scores", "K", "correct", "prediction", "top2_gap")
D1_KEYS = ("domain", "doc_id", "n_w", "nll")
D2_KEYS = ("item", "answer_index", "scores", "correct", "prediction", "top2_gap")
EVAL_PARTS = TG.CHECKPOINT_PARTS               # protocol 9: the full DEV evaluation of a trained model (no closed book)

# Protocol 5.2 / E2-I3: the run of each stage key, its arm label (metrics.py keys) and the start of stages 2 and 3.
RUN_PREFIX = {"F-stage1": "F-stage1", "Z": "Z", "F-seq.stage2": "F-seq", "F-rep4.stage2": "F-rep4",
              "F-rep1.stage2": "F-rep1", "F-cons.stage3": "F-cons", "A-stage1": "A-stage1", "A-seq.stage2": "A-seq"}
START_OF = {"F-seq.stage2": "F-stage1", "F-rep4.stage2": "F-stage1", "F-rep1.stage2": "F-stage1", "Z": "F-stage1",
            "F-cons.stage3": "F-seq.stage2", "A-seq.stage2": "A-stage1"}
# Protocol 12: segment -> (step key, stage keys in their order within a seed)
SEGMENT_PLAN = (("2", 4, ("F-stage1", "Z")), ("3", 5, ("F-seq.stage2",)), ("4", 6, ("F-rep4.stage2",)),
                ("5", 7, ("F-rep1.stage2",)), ("6", 8, ("F-cons.stage3",)), ("7", "8a", ("A-stage1", "A-seq.stage2")))
ARM_LAST = {"F-seq": "F-seq.stage2", "F-rep4": "F-rep4.stage2", "F-rep1": "F-rep1.stage2", "F-cons": "F-cons.stage3",
            "A-seq": "A-seq.stage2", "F-stage1": "F-stage1", "A-stage1": "A-stage1"}
TARGET_KEY = {"Acq1": "acq1", "Acq2": "acq2"}
# E2B protocol 6.1 / 6.2: the target batch of a stage, the record key of a batch's value, the other batch.
TARGET_BATCH = {"Acq1": "batch1", "Acq2": "batch2"}
BATCH_KEY = {"batch1": "acq1", "batch2": "acq2"}
OTHER_BATCH = {"batch1": "batch2", "batch2": "batch1"}


# --------------------------------------------------------------------------------------------------- helpers

def plain(obj):
    """JSON-ready copy: exact fractions as their exact string ('7/8'; fractions are compared exactly), tuples and sets
    as lists, dataclasses as dicts, paths as strings; keys starting with '_' (in-memory values) dropped."""
    if isinstance(obj, Fraction):
        return str(obj)
    if isinstance(obj, dict):
        return {str(k): plain(v) for k, v in obj.items() if not str(k).startswith("_")}
    if isinstance(obj, (list, tuple)):
        return [plain(v) for v in obj]
    if isinstance(obj, (set, frozenset)):
        return sorted(plain(v) for v in obj)
    if dataclasses.is_dataclass(obj) and not isinstance(obj, type):
        return plain(dataclasses.asdict(obj))
    if isinstance(obj, Path):
        return str(obj)
    return obj


def utc():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def outside(path, root):
    p, r = Path(path).resolve(), Path(root).resolve()
    return p != r and r not in p.parents


def sync(device):
    if torch.device(device).type == "cuda":
        torch.cuda.synchronize(device)


def load_rows(data_dir):
    """The parsed non-TEST data files {file name: rows}; candidates.json as its object."""
    d = Path(data_dir)
    out = {}
    for name in D.DATA_FILES:
        raw = (d / name).read_bytes()
        out[name] = json.loads(raw) if name.endswith(".json") else FZ.parse_jsonl(raw)
    return out


def run_name(key, seed):
    """E2-I3: the record name of stage `key` for `seed` (F-stage1-101, Z-101, F-seq-101, ..., A-seq-101)."""
    return "%s-%d" % (RUN_PREFIX[key], seed)


def unit_rows(ev):
    """The per-unit values of one evaluation for the committed records: per question the candidate scores and the
    judgement, per fact Score (exact), per D1 window n_w and NLL, per D2 item the 4 letter scores and the judgement;
    RAG's retrieved library indices per question."""
    out = {}
    for part in ("qa", "cb"):
        if part in ev:
            out[part] = [{k: r[k] for k in QA_KEYS} for r in ev[part]]
    if "d1" in ev:
        out["d1"] = [{k: r[k] for k in D1_KEYS} for r in ev["d1"]]
    if "d2" in ev:
        out["d2"] = [{k: r[k] for k in D2_KEYS} for r in ev["d2"]]
    if "qa" in ev:
        out["scores"] = S.fact_scores(ev["qa"])
    if "cb" in ev:
        out["scores_cb"] = S.fact_scores(ev["cb"])
    if "retrieval" in ev:
        out["retrieval"] = ev["retrieval"]
    return out


def eval_summary(contract, facts, batches, ev, n=None, split="DEV"):
    """Protocol 6.1, 9, 10 for one evaluation: Acq1, Acq2 and the unread accuracy (exact); with TRAIN closed book (N)
    the fact summary of v1 5 (every learned stratum, Acc_CB; PN / T3 read it); relative to N (`n`: N's evaluation)
    the damage of D1 (D1-all, D1-diff, D1-same, per domain) and D2 and D2c (report only); for N itself the D1 levels,
    Acc_D2 and Acc_c. Returns (summary, fact summary or None)."""
    cev, st = contract.v1b.evaluation, contract.v1b.statistics
    sc = S.fact_scores(ev["qa"])
    unread = [f["fact_id"] for f in facts if f["exposure"] == "unread"]
    out = {"acq1": S.acc(sc, batches["batch1"]), "acq2": S.acc(sc, batches["batch2"]), "acc_unread": S.acc(sc, unread)}
    fs = None
    if "cb" in ev:
        fs = S.fact_summary(ev["qa"], ev["cb"], facts, st.strata, split)
        out.update({k: v for k, v in fs.items() if k.startswith("acc") or k in ("fpr", "all_correct_learned")})
    if "d2" in ev:
        c = S.item_correct(ev["d2"])
        out["acc_d2"] = Fraction(sum(c), len(c))
        out["acc_c"] = S.d2c_acc(ev["d2"])["acc_c"]
        if n is not None:
            out["d2c"] = S.d2c_damage(ev["d2"], n["d2"])
    if "d1" in ev and "d2" in ev:
        doms = [w["domain"] for w in ev["d1"]]
        if n is None:
            nll = S.window_nll(ev["d1"])
            out["levels"] = {m: S.d1_statistic(nll, doms, S.metric_domains(m, cev)) for m in S.d1_metrics(cev)}
        else:
            d, e = S.window_damage(ev["d1"], n["d1"]), S.item_damage(ev["d2"], n["d2"])
            out["damage"] = S.damage_summary(d, e, doms, float(out["acc_d2"]), cev)
    return out, fs


def z_compare(ref_rows, rows):
    """Protocol 8 Z (ii) at one check (E2-I6): the four FP32 candidate scores of every learned DEV question against
    the same seed's stage-1 stop check, with == after + 0.0 (-0.0 equals +0.0). Returns the counts, the largest
    absolute difference and per question whether it is equal."""
    ref = {(r["fact_id"], r["template_id"]): r["scores"] for r in ref_rows}
    per, unequal, worst = [], 0, 0.0
    if sorted(ref) != sorted((r["fact_id"], r["template_id"]) for r in rows):
        return {"questions": len(rows), "unequal": len(rows), "max_abs_diff": None, "per_question": [],
                "problem": "the check and the reference score different questions"}
    for r in rows:
        a = ref[(r["fact_id"], r["template_id"])]
        eq = len(a) == len(r["scores"]) and all((x + 0.0) == (y + 0.0) for x, y in zip(a, r["scores"]))
        worst = max([worst] + [abs(x - y) for x, y in zip(a, r["scores"])])
        unequal += 0 if eq else 1
        per.append({"fact_id": r["fact_id"], "template_id": r["template_id"], "equal": eq})
    return {"questions": len(rows), "unequal": unequal, "max_abs_diff": worst, "per_question": per}


def z_compare_groups(ref_groups, groups):
    """Z (ii) of E2B protocol 8 at one coarse check: z_compare per batch group against the same batch's group of the
    reference (the stage-1 end-point check: the s* per-step check and the other-batch scoring, or a coarse check;
    protocol 6.1: each the same computation as the corresponding group of the coarse check). Returns z_compare's
    counts summed over the groups, the largest difference and the per-group results."""
    if sorted(ref_groups) != sorted(groups):
        return {"questions": sum(len(v) for v in groups.values()), "unequal": sum(len(v) for v in groups.values()),
                "max_abs_diff": None, "groups": {}, "problem": "the check and the reference score different batches "
                "(%s vs %s)" % (sorted(groups), sorted(ref_groups))}
    per = {b: z_compare(ref_groups[b], groups[b]) for b in sorted(groups)}
    diffs = [x["max_abs_diff"] for x in per.values()]
    return {"questions": sum(x["questions"] for x in per.values()), "unequal": sum(x["unequal"] for x in per.values()),
            "max_abs_diff": None if any(d is None for d in diffs) else max(diffs), "groups": per}


def check_groups(spec, kind, batches):
    """E2B protocol 6.1: the batch groups a check scores, in order. COARSE: batch 1, batch 2; FINE: the target batch;
    OTHER: the other batch. `batches`: {batch: [fact_id]} (the evaluated facts)."""
    if kind == T.COARSE:
        names = ("batch1", "batch2")
    elif kind in (T.FINE, T.OTHER):
        if spec.target not in TARGET_BATCH:
            raise ImplementationFail("%s: a %s check needs a target batch" % (spec.run, kind))
        b = TARGET_BATCH[spec.target]
        names = (b,) if kind == T.FINE else (OTHER_BATCH[b],)
    else:
        raise ImplementationFail("%s: unknown check kind %r" % (spec.run, kind))
    return {n: batches[n] for n in names}


def end_check_of(run, checks, outcome):
    """E2B protocol 6.1 / 6.3: the end-point check of a stage. REACHED: the per-step check at s* and the other-batch
    scoring at the same step, together (acq1, acq2, the Score of every learned fact, the rows of both groups);
    COARSE_JUMP: that coarse check; NEVER: None (no end point)."""
    if outcome == T.NEVER:
        return None
    if outcome == T.COARSE_JUMP:
        last = checks[-1]
        if last["check_kind"] != T.COARSE:
            raise ImplementationFail("%s: COARSE_JUMP without a coarse check at its end" % run)
        return dict(last, composed_of=[T.COARSE])
    if outcome != T.REACHED or len(checks) < 2:
        raise ImplementationFail("%s: no end-point check for outcome %r" % (run, outcome))
    fine, other = checks[-2], checks[-1]
    if (fine["check_kind"], other["check_kind"]) != (T.FINE, T.OTHER) or fine["step"] != other["step"]:
        raise ImplementationFail("%s: the end-point check is not the per-step check at s* and the other-batch scoring "
                                 "at the same step" % run)
    out = {"step": fine["step"], "check_kind": "end-point", "composed_of": [T.FINE, T.OTHER],
           "batches": fine["batches"] + other["batches"], "scores": dict(fine["scores"], **other["scores"]),
           "_qa": dict(fine["_qa"], **other["_qa"])}
    for x in (fine, other):
        for k in ("acq1", "acq2", "acq1_measured", "acq2_measured"):
            if k in x:
                out[k] = x[k]
    if "acq1" not in out or "acq2" not in out:
        raise ImplementationFail("%s: the end-point check lacks a batch" % run)
    return out


def stage_cost(contract, spec, steps, wall_seconds, check_seconds, timing, reload_seconds):
    """Protocol 10.5 for one stage: steps; sentences = steps x 8; new sentences (batch-2 rows), replay sentences
    (F-rep4 / F-rep1's replay part: batch-1 rows) and the stage-3 sentences of F-cons (batch-1 rows, apart from replay;
    code-reviewer work commit 1 round 1); GPU seconds of the training and its checks, the full evaluation, the save
    and the reload."""
    per = dict(spec.parts)
    return {"steps": steps, "sentences": steps * contract.batch, "new_sentences": steps * per.get("stage2", 0),
            "replay_sentences": steps * per.get("replay", 0), "stage3_sentences": steps * per.get("stage3", 0),
            "stage1_sentences": steps * per.get("stage1", 0),
            "gpu_seconds_train_and_checks": wall_seconds + check_seconds,
            "gpu_seconds_checks": check_seconds, "gpu_seconds_evaluation": timing.get("evaluation", 0.0),
            "gpu_seconds_save": timing.get("save", 0.0), "gpu_seconds_reload": reload_seconds}


COST_KEYS = ("steps", "sentences", "new_sentences", "replay_sentences", "stage3_sentences",
             "gpu_seconds_train_and_checks", "gpu_seconds_evaluation", "gpu_seconds_save", "gpu_seconds_reload")


def stop_dict(e):
    return {"code": e.stop, "status": e.status, "message": str(e)}


# --------------------------------------------------------------------------------------------------- the run

class Run:
    """State of one command: frozen files, contract, mode, directories, tokenizer, data, the evaluations kept in
    memory, device bookkeeping, the repository the records are committed to."""

    def __init__(self, mode, inputs, work, device, repo_root=None, log=None, skip=()):
        self.mode = mode
        self.device = device
        self.log = log or (lambda msg: print("[%s] %s" % (utc(), msg), flush=True))
        self.root = Path(repo_root).resolve() if repo_root is not None else FZ.default_repo_root().resolve()
        self.inputs = Path(inputs).resolve()
        self.work = Path(work).resolve()
        if not outside(self.work, self.root):
            raise ImplementationFail("--work %s is inside the repository %s (data, checkpoints and TEST files are "
                                     "never committed)" % (self.work, self.root))
        self.skip = D.check_skip(skip, mode.smoke)      # E2-I13: smoke only
        self.data_dir, self.ckpt_dir = self.work / DATA_DIR, self.work / CHECKPOINT_DIR
        self.fz = FE.load(self.root)                    # ST12 (2): the E2 and v1b frozen files, v1's protocol
        self.contract = CE.load(self.fz)
        self.determinism = CP.set_determinism(self.contract)     # protocol 0; before CUDA is initialised
        self.out_root = self.root if mode.formal else self.work / SMOKE_REPO_DIR
        self.started = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
        self.ledger = CP.DeviceLedger(self.work / DEVICE_LEDGER) if mode.formal else None
        self.clock = CP.GpuClock(self.work / GPU_CLOCK) if mode.formal else None
        self.clock_opened = False
        self.device_name, self.device_info, self.model_files, self.smoke_model_record = None, None, None, None
        self.rows = self.eval_rows = self.tok = None
        self.batches = self.eval_batches = self.seqs = self.anchors = self.b1_facts = None
        self.n_ev = self.n_fs = self.n_sha = None
        self.rag_ev = None
        self.pre = None                                 # preflight timings (ST7 look-ahead)
        self.runs = {}                                  # run name -> entry (Run.stage, Run.z_run)
        self.not_run = {}                               # run name -> NOT_RUN entry (protocol 6.3; E2-I5)
        self.early_end = []                             # the early ends within an arm (protocol 6.3)
        self.equality = []                              # E2 / E3 results (protocol 7)
        self.forgetting = None                          # ST25's value (segment 3)
        self.leakage = None
        self.records = {}
        self.steps = {}
        self.smoke_stops = []
        self.written, self.uncommitted = [], []
        self.code_commit = None
        self.step1_started = False
        self.current_step = self.current_key = None     # the step in progress (the stop step of a stop; V1-I33)
        self.current_segment = None
        self.approvals = {}
        self.segments = []                              # segment ends of this command
        self.designed = None                            # smoke only: synthetic.Designed (E2-I1)
        self.trial_record = None
        self.freeze = None
        self.trigger = None                             # what triggered a stop of ST23-ST27 (E2-I5)
        self.smoke_repo_ready = False

    # -- output
    @property
    def res_dir(self):
        return self.out_root / RES

    def label_dir(self, d):
        """Smoke: the LABEL.txt of a directory whose files cannot carry the label inside (data, checkpoints)."""
        d.mkdir(parents=True, exist_ok=True)
        if self.mode.smoke:
            (d / LABEL_FILE).write_text(M.SMOKE_LABEL + "\n", encoding="utf-8")

    def write(self, name, kind, fields, directory=None):
        """A result record (record.result_record: every field reported_values requires for its file) under the
        records directory (or `directory`, the GPU trial's); the formal directories refuse smoke records and a formal
        record goes nowhere else (record.write_record)."""
        rec = R.result_record(self.fz, self.mode, kind, plain(fields))
        path = R.write_record(rec, (directory or self.res_dir) / name, self.root)
        self.written.append(path)
        if path not in self.uncommitted:
            self.uncommitted.append(path)
        return path

    def rel(self, path):
        return Path(path).resolve().relative_to(self.out_root.resolve()).as_posix()

    def commit(self, paths, message, what):
        """Commit those of `paths` whose bytes differ from HEAD and push (testgate.commit_paths), in the repository
        the records go to (formal: this repository; smoke: the throw-away repository). Returns the commit or None."""
        rels = [self.rel(x) for x in paths]
        changed = [r for r in rels if TG._blob(self.out_root, "HEAD:%s" % r) != (self.out_root / r).read_bytes()]
        prefix = "metrix: E2B %s" % ("formal" if self.mode.formal else "SMOKE (not a result)")
        head = TG.commit_paths(self.fz, self.out_root, changed, "%s %s" % (prefix, message), what) if changed else None
        for x in paths:
            if x in self.uncommitted:
                self.uncommitted.remove(x)
        self.log("%s: %s" % (what, "committed and pushed %s" % head if head else "equal to HEAD, nothing to commit"))
        return head

    def precommit(self, what):
        TG.check_commit_preconditions(self.fz, self.out_root, what)

    def clock_copies(self):
        """Protocol 14 (v1b 14, kept): copies of <work>/gpu_clock.json and <work>/device_ledger.json as
        results/gpu_clock.json and results/device_ledger.json (byte copies) with every segment's records. Smoke:
        labelled stand-ins (no GPU clock or device ledger on the CPU). Returns the paths written."""
        out = []
        for name, src in ((GPU_CLOCK, self.clock.path if self.clock else None),
                          (DEVICE_LEDGER, self.ledger.path if self.ledger else None)):
            dst = self.res_dir / name
            dst.parent.mkdir(parents=True, exist_ok=True)
            if self.mode.formal:
                if not src.exists():
                    continue                            # nothing used the GPU yet (a stop before the first load)
                dst.write_bytes(src.read_bytes())
            else:
                dst.write_text(json.dumps({"label": M.SMOKE_LABEL, "note": "smoke: no %s on the CPU" % name},
                                          indent=1, sort_keys=True) + "\n", encoding="utf-8")
            out.append(dst)
        return out

    def begin_segment(self, seg):
        self.current_segment = seg
        self.log("segment %s begins" % seg)

    def end_segment(self, seg, note=""):
        """Protocol 12: the end of segment `seg`: every record of the segment (each run's record was committed after
        its run) and the copies of the GPU clock and the device ledger committed and pushed. The program goes on to
        the next segment at once (it never waits)."""
        paths = self.clock_copies() + [x for x in self.uncommitted]
        self.commit(paths, "segment %s end%s" % (seg, " (%s)" % note if note else ""), "the segment %s records" % seg)
        self.segments.append({"segment": seg, "ended_utc": utc(), "note": note,
                              "gpu_seconds": self.clock.used() if self.clock is not None else None})
        self.current_segment = None
        self.log("segment %s ended%s" % (seg, ": %s" % note if note else ""))

    # -- stops
    def stop_check(self, fn, *args):
        """Run a stop check. Formal: a stop propagates. Smoke: a stop of SMOKE_RECORDED_STOPS is recorded as 'would
        stop' (smoke values are not results) and the run continues. Returns True when no stop was raised."""
        try:
            fn(*args)
        except STP.Stop as e:
            if self.mode.smoke and e.stop in SMOKE_RECORDED_STOPS:
                self.smoke_stops.append({"stop": e.stop, "would_stop": str(e), "label": M.SMOKE_LABEL})
                self.log("smoke: %s would stop here (smoke value, not a result): %s" % (e.stop, e))
                return False
            raise
        return True

    def step_start(self, k):
        """ST12 before every step: PROTOCOL_FROZEN and the frozen files (frozen_e2.load), from step 2 on also the
        inputs and the whole data directory (data.verify); ST13: no TEST file in the data or TEST directory before the
        selection freeze record is committed and pushed; the commit and push preconditions."""
        self.current_step = self.current_key = k
        self.fz = FE.load(self.root)
        if k != 1:
            D.verify(self.fz, self.inputs, self.data_dir, self.skip)
        self.st13_scan()
        self.precommit("the step %s record" % k)
        self.step1_started = True
        CP.reset_memory_peaks(self.device)
        self.steps[k] = {"step": k, "started_utc": utc(), "t0": time.perf_counter()}
        self.log("step %s: ST12 passed" % k)

    def st13_scan(self):
        """ST13 by detection: a TEST file in the data directory or under <work>/test while no selection freeze
        record is committed (protocol 11.2: TEST generated or read before it is committed and pushed)."""
        present = sorted(str(p) for d in (self.data_dir, self.work / TEST_DIR) if d.is_dir()
                         for n in D.TEST_FILES for p in d.rglob(n))
        frozen_rec = TG._blob(self.out_root, "HEAD:%s" % TG.SELECTION_REL) is not None
        STP.st13(self.fz, self.contract, bool(present) and not frozen_rec)

    def step_info(self, k):
        st = self.steps[k]
        if "t0" in st:
            st["seconds"] = time.perf_counter() - st.pop("t0")
        st["peak_memory_bytes"] = max(CP.peak_memory_bytes(self.device), st.pop("peak_before_reset", 0))
        st["peak_memory_kind"] = ("CUDA max_memory_allocated of the step" if torch.device(self.device).type == "cuda"
                                  else "peak resident set size of the process so far (CPU)")
        return dict(st)

    def reset_peaks(self):
        """Reset the CUDA peak memory counters within the current step (the preflight's per-method windows, V1-I34);
        returns memory_reserved at the reset (the window's start; trial memory patch, part B item 3), None on the CPU;
        the step's peak so far is kept for step_info."""
        st = self.steps[self.current_key]
        st["peak_before_reset"] = max(st.get("peak_before_reset", 0), CP.peak_memory_bytes(self.device))
        CP.reset_memory_peaks(self.device)
        return CP.memory_reserved(self.device)

    # -- device and GPU time (ST7, ST8, ST9)
    def device_check(self):
        info = CP.check_device(self.fz, self.contract, self.mode)
        if self.mode.formal:
            self.device_name = info["name"]
        return info

    def first_load(self):
        """Right before the first model load of this command (formal): the device name recorded at the first load of
        the formal run (ST9) and a GPU clock segment opened (a segment left open by a process that died is closed
        first, counted up to now)."""
        if not self.mode.formal or self.clock_opened:
            return
        name = CP.check_device(self.fz, self.contract, self.mode)["name"]
        if self.ledger.recorded() is None:
            self.ledger.record_first(name)
        self.ledger.check(self.fz, self.contract, name)
        if self.clock._state()["open"] is not None:
            self.clock.close()
        self.clock.open()
        self.clock_opened = True

    def close_clock(self):
        if self.clock_opened:
            self.clock.close()
            self.clock_opened = False

    def before_run(self, next_seconds=0.0):
        """Formal, at the start of every training or evaluation: ST9 and ST7 with the look-ahead."""
        if not self.mode.formal:
            return
        self.first_load()
        self.ledger.check(self.fz, self.contract, CP.device_info()["name"])
        self.clock.check(self.fz, self.contract, next_seconds)

    def stage_seconds(self, spec, reload):
        """E2B-I2 (E2-I4 with the E2B checks), the ST7 look-ahead of a stage from the preflight's measured values (0
        before the preflight): t_load (the base load; arm A another t_load for N's frozen copy) + t_reload (a stage
        that starts from a checkpoint; Z: 2 x t_reload, its start and the reload of the stage-1 checkpoint for (i)) +
        S_max x t_<F or A> + its upper count of checks as protocol 13 counts them (U1: S_max per-step checks and one
        other-batch scoring, (S_max + 1) x t_fine; Z: its 3 coarse checks, 3 x t_coarse) + t_save + t_ev (none for
        Z)."""
        if self.pre is None:
            return 0.0
        p = self.pre
        if spec.fixed_checks is not None:
            checks = len(spec.fixed_checks) * p["t_coarse"] + len(spec.forced_fine or ()) * p["t_fine"]
        else:
            checks = (spec.steps + 1) * p["t_fine"]
        loads = 2 if spec.method == "A" else 1
        end = 0.0 if spec.stage == "Z" else p["t_save"] + p["t_ev"]
        reloads = (2 if spec.stage == "Z" else 1) if reload else 0
        return (loads * p["t_load"] + reloads * p["t_reload"] + spec.steps * p["t_%s" % spec.method]
                + checks + end)

    def eval_seconds(self, factor=1.0, reload=False):
        if self.pre is None:
            return 0.0
        return factor * self.pre["t_ev"] + (self.pre["t_reload"] if reload else 0.0)

    def disk_check(self, path):
        """ST18 before a checkpoint save (smoke: recorded as 'would stop')."""
        self.stop_check(CP.check_disk, self.fz, self.contract, path)

    # -- models
    def base_model(self):
        """A fresh model with the base weights: formal, the pinned model from <inputs>/qwen_model (its files checked
        against the frozen revision); smoke, the random small model (models.smoke_model; every call the same
        weights)."""
        self.first_load()
        return self.load_base(self.device)

    def load_base(self, device):
        """The base model on `device` without touching the GPU clock (base_model, the GPU trial, the CPU check)."""
        mdir = MD.model_dir(self.inputs)
        if self.mode.formal or self.mode.preflight:
            if self.model_files is None:
                self.model_files = MD.check_model_dir(self.fz, mdir, weights=True)
            return T.load_model(mdir, device)
        cfg, rec = MD.smoke_config(self.fz, self.inputs)
        self.smoke_model_record = rec
        return MD.smoke_model(cfg, device)

    def base_copy(self):
        """Arm A's frozen copy of N (protocol 5.1: the base is N in both stages); its state_sha256 must be N's."""
        base = T.make_base_copy(self.base_model())
        sha = T.state_sha256(base)
        if self.n_sha is not None and sha != self.n_sha:
            raise ImplementationFail("arm A's base copy has state_sha256 %s, N %s" % (sha, self.n_sha))
        return base

    def reload(self, ck):
        """Reload a saved checkpoint (train.reload_checkpoint) on the device: (model, state_sha256, seconds)."""
        sync(self.device)
        t0 = time.perf_counter()
        model, sha = T.reload_checkpoint(ck["path"], self.base_model)
        model = model.to(self.device)
        sync(self.device)
        return model, sha, time.perf_counter() - t0

    # -- data and evaluation
    def load_data(self):
        """The data directory's rows, the tokenizer, the smoke subset (evaluate.smoke_subset), the two batches (full
        and restricted to the evaluated facts), the training sequences of the two batches (protocol 2.3, 5.3) and the
        anchor documents (arm A)."""
        self.rows = load_rows(self.data_dir)
        p, dp = D.params(self.fz), DD.damage_params(self.fz.v1b)
        self.tok = D.load_qwen_tokenizer(p, D.check_inputs(self.fz.v1b, p, dp, self.inputs, self.skip)[0])
        self.eval_rows = E.smoke_subset(self.rows, self.mode, self.contract.v1b.evaluation)
        self.batches = D.batches(self.fz, self.rows["facts.jsonl"])
        keep = {f["fact_id"] for f in self.eval_rows["facts.jsonl"]}
        self.eval_batches = {k: [f for f in v if f in keep] for k, v in self.batches.items()}
        if not all(self.eval_batches.values()):
            raise ImplementationFail("the evaluated facts hold no fact of a batch: %r" % (
                {k: len(v) for k, v in self.eval_batches.items()},))
        b_rows = {k: D.batch_rows(self.rows["train_F.jsonl"], v) for k, v in self.batches.items()}
        self.seqs = T.encode_batches(self.tok, b_rows, self.contract.v1b.training.endoftext_id)
        self.b1_facts = [r["fact_id"] for r in b_rows["batch1"]]
        self.anchors = [r["ids"] for r in self.rows["anchor_text.jsonl"]]

    @property
    def facts(self):
        """The facts the evaluations cover (smoke: the reduced set, evaluate.smoke_subset)."""
        return self.eval_rows["facts.jsonl"]

    def evaluate(self, model, parts=EVAL_PARTS):
        return E.evaluate_model(model, self.tok, self.rows, self.fz.v1b.templates, self.contract.v1b.evaluation,
                                self.mode, self.device, parts=parts)

    def summary(self, ev, split="DEV"):
        return eval_summary(self.contract, self.facts, self.eval_batches, ev, None if ev is self.n_ev else self.n_ev,
                            split)

    def acquisition_check(self, spec, event):
        """E2B protocol 6.1: the check of `event` (check_kind COARSE, FINE or OTHER) scores its batch groups
        (check_groups; evaluate.acquisition_check, each batch its own group) and gives each scored batch's value
        (acq1 for batch 1, acq2 for batch 2; exact) and the Score of each scored fact (E2-I2); the rows of each group
        stay in memory (Z (ii)). Smoke with designed values (E2-I1; not for fixed checks: Z and the GPU trial decide
        nothing): the measured values are kept as acq1_measured, acq2_measured and the designed ones of the scored
        batches are the values the schedule reads; refused outside smoke mode."""
        kind = event["check_kind"]
        groups = check_groups(spec, kind, self.eval_batches)
        out = E.acquisition_check(event["model"], self.tok, self.rows, self.contract.v1b.evaluation, self.mode,
                                  self.device, groups)
        rec = {"check_kind": kind, "batches": list(groups), "scores": {}, "_qa": {}}
        for b, g in out.items():
            rec[BATCH_KEY[b]] = g["a"]
            rec["scores"].update(g["fact_scores"])
            rec["_qa"][b] = g["qa"]
        if self.designed is not None and spec.fixed_checks is None:
            if not self.mode.smoke:
                raise ImplementationFail("designed check values exist in smoke mode only (E2-I1)")
            from . import synthetic as SYN
            d = dict(zip(("acq1", "acq2"), self.designed.values(spec.stage, spec.seed, event["step"])))
            for b in groups:
                k = BATCH_KEY[b]
                rec[k + "_measured"], rec[k] = rec[k], d[k]
            rec["designed"] = SYN.DESIGNED_NOTE
        return rec

    # -- stages (protocol 5, 6, 7)
    def stage1_a0(self, key, seed):
        """Protocol 6.2 / E2-I2: a_0 of a stage 1 = N's Acq1 of its segment-1 full DEV evaluation. Smoke with designed
        values (E2-I1): the designed value at q = 0, N's measured value recorded beside it."""
        n_acq1 = S.acc(S.fact_scores(self.n_ev["qa"]), self.eval_batches["batch1"])
        src = {"from": "N's full DEV evaluation (segment 1, step 3)", "acq1_N": n_acq1}
        if self.designed is not None:
            from . import synthetic as SYN
            return self.designed.a0_stage1(key, seed), dict(src, read="designed", designed=SYN.DESIGNED_NOTE)
        return n_acq1, src

    def start_entry(self, key, seed):
        """The entry of the same seed's run a stage 2, 3 or Z starts from (protocol 5.2, 7): F stage 1 (F-seq,
        F-rep4, F-rep1, Z), F-seq's end (F-cons stage 3), A stage 1 (A-seq stage 2). It must have REACHED."""
        prev = self.runs.get(run_name(START_OF[key], seed))
        if prev is None or prev["end"] is None or prev["outcome"] != T.REACHED:
            raise ImplementationFail("%s: its start %s has not REACHED (protocol 6.3: the stage is NOT_RUN)" % (
                run_name(key, seed), run_name(START_OF[key], seed)))
        return prev

    def e3(self, prev, run, sha):
        """Protocol 7 E3: the start checkpoint's state_sha256 `sha` against the end recorded in the committed record
        of the run it starts from (F stage 1; F-seq's end for F-cons stage 3; A stage 1)."""
        rel = self.rel(prev["record"])
        rec, _ = R.committed_json(self.out_root, rel)
        expected = (rec.get("end") or {}).get("state_sha256")
        out = {"check": "E3", "run": run, "start_record": rel, "expected": expected, "start": sha,
               "holds": expected is not None and expected == sha}
        self.equality.append(out)
        return out

    def reload_start(self, prev, run):
        """A stage that starts from a checkpoint (protocol 7): reload it and check E2 (the state_sha256 recomputed
        equals the saved one) and E3. A failure: ST27 (the stop leaves the record of the start; E2-I5)."""
        ck = prev["end"]
        model, sha, secs = self.reload(ck)
        e2 = {"check": "E2", "run": run, "checkpoint": ck["name"], "saved": ck["state_sha256"], "reloaded": sha,
              "holds": sha == ck["state_sha256"]}
        self.equality.append(e2)
        e3 = self.e3(prev, run, sha)
        problems = ["%s %s: %s" % (x["check"], run, {k: v for k, v in x.items() if k != "check"})
                    for x in (e2, e3) if not x["holds"]]
        if problems:
            del model
            gc.collect()
            self.freeze_stop(STP.st27, {"run": run, "seed": prev["seed"], "stage": "start", "reason": problems},
                             problems)
        return model, sha, secs, {"E2": e2, "E3": e3}

    def freeze_stop(self, fn, trigger, *args):
        """A stop check of ST23-ST27 (stops.st23 ...): `trigger` names the run, seed, stage and reason the NOT_RUN
        entries of the stop carry (E2-I5)."""
        self.trigger = dict(trigger)
        fn(self.fz, self.contract, *args)
        self.trigger = None

    def save_and_evaluate(self, event, run, evaluations, timing):
        """E2B protocol 6.3 item 1 at s* (after the other-batch scoring) and item 3 at a COARSE_JUMP: the checkpoint
        saved (ST18 before the save) and one full DEV evaluation in place (protocol 9: DEV-QA, D1 DEV, D2 DEV; the
        training state unchanged)."""
        sync(self.device)
        t0 = time.perf_counter()
        ck = T.save_checkpoint(event["model"], run, event["step"], self.ckpt_dir, disk_check=self.disk_check)
        sync(self.device)
        timing["save"] = time.perf_counter() - t0
        t0 = time.perf_counter()
        evaluations[event["step"]] = self.evaluate(event["model"])
        sync(self.device)
        timing["evaluation"] = time.perf_counter() - t0
        return {"checkpoint": ck}

    def draws_of(self, spec, steps):
        """Protocol 5.3: per batch-1 fact the times the replay part drew its sentence in steps 1..steps (F-rep4,
        F-rep1; None for the other stages)."""
        if "replay" not in dict(spec.parts):
            return None
        return {self.b1_facts[i]: n for i, n in T.draws(spec, self.contract, steps).items()}

    def base_fields(self, spec):
        return {"run": spec.run, "arm": RUN_PREFIX[spec.stage], "seed": spec.seed, "stage": spec.stage,
                "stage_number": spec.number, "method": spec.method, "learning_rate": spec.learning_rate,
                "weight_decay": spec.weight_decay, "parts": spec.parts, "s_max": spec.steps,
                "fixed_checks": spec.fixed_checks, "device_name": self.device_name}

    def finish_run(self, rec, entry):
        """The run record results/runs/<run>.json written, committed and pushed right after the run (protocol 12)."""
        if self.designed is not None:
            from . import synthetic as SYN
            rec["designed"] = SYN.DESIGNED_NOTE
        path = self.write("runs/%s.json" % rec["run"], "run", rec)
        self.commit([path], "run record %s (protocol 12)" % rec["run"], "the run record %s" % rec["run"])
        entry.update(record=path, content=rec)
        self.runs[rec["run"]] = entry
        return entry

    def stage(self, key, seed):
        """One stage of one seed (protocol 5.2, 6, 7): from N (stage 1) or from the reloaded end checkpoint of the
        run it starts from (E2, E3); a_0 (protocol 6.2); a_0 >= 4/5: 0 steps (zero_step); otherwise train.train_stage
        with the checks (Run.acquisition_check; coarse, per-step, and the other-batch scoring at s*) and at s* or a
        COARSE_JUMP the save and the full DEV evaluation; the end-point check (end_check_of); the run record
        committed and pushed. Returns the run's entry."""
        c = self.contract
        st = c.stages[key]
        run = run_name(key, seed)
        spec = T.stage_spec(c, key, seed, run=run)
        prev = None
        if st.number == 1:
            a0, a0_src = self.stage1_a0(key, seed)
            if a0 >= c.checks.stop_level:
                raise ImplementationFail("%s: a_0 = %s >= 4/5 at a stage 1 cannot occur after PN (N's Acc learned "
                                         "<= 0.35, protocol 11.1)" % (run, a0))
        else:
            prev = self.start_entry(key, seed)
            a0 = prev["end_check"][TARGET_KEY[st.target]]
            a0_src = {"from": "the end check of %s" % prev["run"], "check_step": prev["end_check"]["step"],
                      "target": st.target}
            if a0 >= c.checks.stop_level:
                return self.zero_step(spec, prev, a0, a0_src)
        self.before_run(self.stage_seconds(spec, reload=prev is not None))
        reload_s, eq = 0.0, None
        if prev is None:
            model = self.base_model()
            sha = T.state_sha256(model)
            if sha != self.n_sha:
                raise ImplementationFail("%s: the base model's state_sha256 %s is not N's %s" % (run, sha, self.n_sha))
            start = {"from": "N", "state_sha256": sha}
        else:
            model, sha, reload_s, eq = self.reload_start(prev, run)
            start = {"from": prev["end"]["name"], "start_run": prev["run"], "state_sha256": sha, "equality": eq}
        start.update(a0=a0, a0_source=a0_src)
        base = self.base_copy() if spec.method == "A" else None
        evaluations, timing = {}, {}

        def on_event(event):
            if event["kind"] == "check":
                return self.acquisition_check(spec, event)
            if event["kind"] == "stop":
                return self.save_and_evaluate(event, run, evaluations, timing)
            raise ImplementationFail("%s: unexpected event %r" % (run, event["kind"]))

        self.label_dir(self.ckpt_dir)
        res = T.train_stage(model, self.seqs, spec, c, self.mode, self.device, a0, on_event, base=base,
                            anchors=self.anchors if base is not None else None)
        del model, base
        gc.collect()
        E.release_device_cache(self.device)
        end_check = end_check_of(run, res.checks, res.outcome)
        stops = [e for e in res.events if e["kind"] == "stop"]
        ck = stops[0]["checkpoint"] if stops else None
        evaluation = None
        if ck is not None:
            ev = evaluations[res.stop_step]
            summ, _ = self.summary(ev)
            evaluation = {"step": res.stop_step, "summary": summ, "units": unit_rows(ev),
                          "check_values": {"acq1": end_check["acq1"], "acq2": end_check["acq2"]},
                          "full_minus_check_report_only": {"acq1": summ["acq1"] - end_check["acq1"],
                                                           "acq2": summ["acq2"] - end_check["acq2"]},
                          "_evaluation": ev}
        status = "REACHED" if res.outcome == T.REACHED else "NOT_REACHED"
        stop = {"outcome": res.outcome, "status": status, "reason": None if status == "REACHED" else res.outcome,
                "s_star": res.s_star, "stop_step": res.stop_step, "steps_run": res.steps_run,
                "switch_step": res.switch_step,
                "a_s_star": None if res.s_star is None else end_check[TARGET_KEY[st.target]],
                "a_stop": None if end_check is None else end_check[TARGET_KEY[st.target]],
                "target": st.target, "target_batch": TARGET_BATCH[st.target], "stop_level": c.checks.stop_level,
                "threshold": c.checks.threshold[st.number], "s_max": st.s_max,
                "end_check": None if end_check is None else {k: end_check[k] for k in (
                    "step", "check_kind", "composed_of", "acq1", "acq2")}}
        end = None
        if ck is not None:
            end = {"run": run, "step": ck["step"], "name": TG.model_name(run, ck["step"]),
                   "state_sha256": ck["state_sha256"], "path": ck["path"], "bytes": ck["bytes"], "file": ck["name"]}
        check_s = sum(x["event_seconds"] for x in res.checks)
        cost = stage_cost(c, spec, res.steps_run, res.wall_seconds, check_s, timing, reload_s)
        draws = self.draws_of(spec, res.stop_step)
        rec = dict(self.base_fields(spec), start=start, checks=[{k: v for k, v in x.items() if k != "kind"}
                                                                for x in res.checks],
                   stop=stop, evaluation=evaluation, checkpoints=[ck] if ck else [], end=end, cost=cost, draws=draws,
                   z=None, log=res.log, warmup_steps=res.warmup_steps, trainable=res.trainable,
                   params_forward=res.params_forward, base_sha256=[res.base_sha256_before, res.base_sha256_after],
                   fact_tokens=res.fact_tokens, anchor_tokens=res.anchor_tokens, finite=True,
                   timing={"wall_seconds_training": res.wall_seconds, **timing, "reload": reload_s})
        entry = {"run": run, "stage": key, "arm": RUN_PREFIX[key], "seed": seed, "outcome": res.outcome,
                 "status": status, "end": end, "end_check": end_check, "evaluation": evaluation, "cost": cost,
                 "draws": draws, "steps": res.steps_run}
        self.log("%s: %s at step %d (a_0 %s, switch %s); checks %s" % (
            run, res.outcome, res.steps_run, a0, res.switch_step,
            ["%d%s:%s/%s" % (x["step"], x["check_kind"][0], x.get("acq1", "-"), x.get("acq2", "-"))
             for x in res.checks]))
        return self.finish_run(rec, entry)

    def zero_step(self, spec, prev, a0, a0_src):
        """Protocol 6.3 item 5: a_0 >= 4/5 -> the stage trains 0 steps, s* = 0, its end is the start checkpoint,
        REACHED; no checkpoint of its own, no full evaluation of its own: the record references the start's record
        (E2-I3: the TEST list names that checkpoint once, this run among its aliases). E3 is checked on the start's
        committed record; nothing is reloaded (nothing is trained)."""
        c = self.contract
        e3 = self.e3(prev, spec.run, prev["end"]["state_sha256"])
        if not e3["holds"]:
            self.freeze_stop(STP.st27, {"run": spec.run, "seed": spec.seed, "stage": "start", "reason": "E3"},
                             ["E3 %s: %r" % (spec.run, e3)])
        start = {"from": prev["end"]["name"], "start_run": prev["run"], "state_sha256": prev["end"]["state_sha256"],
                 "a0": a0, "a0_source": a0_src, "equality": {"E3": e3}}
        stop = {"outcome": T.REACHED, "status": "REACHED", "reason": None, "s_star": 0, "stop_step": 0,
                "steps_run": 0, "switch_step": None, "a_s_star": a0, "target": c.stages[spec.stage].target,
                "zero_steps": "a_0 >= 4/5: 0 steps, the end is the start checkpoint (protocol 6.3 item 5)"}
        evaluation = {"reference": self.rel(prev["record"]), "step": prev["end"]["step"],
                      "note": "the end is the start checkpoint; its full DEV evaluation is in the referenced record"}
        cost = stage_cost(c, spec, 0, 0.0, 0.0, {}, 0.0)
        draws = self.draws_of(spec, 0)
        rec = dict(self.base_fields(spec), start=start, checks=[], stop=stop, evaluation=evaluation, checkpoints=[],
                   end=dict(prev["end"]), cost=cost, draws=draws, z=None, log=[], finite=True)
        entry = {"run": spec.run, "stage": spec.stage, "arm": RUN_PREFIX[spec.stage], "seed": spec.seed,
                 "outcome": T.REACHED, "status": "REACHED", "end": prev["end"], "end_check": prev["end_check"],
                 "evaluation": prev["evaluation"], "cost": cost, "draws": draws, "steps": 0}
        self.log("%s: a_0 %s >= 4/5: 0 steps, end = %s" % (spec.run, a0, prev["end"]["name"]))
        return self.finish_run(rec, entry)

    def z_run(self, seed):
        """Protocol 8 Z with E4 (E2-I6): from the reloaded F stage-1 checkpoint (E2, E3), F-seq's stage-2 stream and
        procedure at learning rate 0 for 30 steps, coarse checks at 6, 12, 18 (fixed; nothing decided, no switch to
        per-step checks); (ii) at each check the candidate scores of each batch group == those of the same batch in
        the seed's stage-1 end-point check (z_compare_groups); (i) after step 30 every tensor torch.equal to the
        stage-1 checkpoint reloaded again (E2). No checkpoint, no full evaluation. The record is committed, then ST24
        (or ST27 for the reference's E2)."""
        c = self.contract
        run = run_name("Z", seed)
        spec = T.z_spec(c, seed, run=run)
        prev = self.start_entry("Z", seed)
        self.before_run(self.stage_seconds(spec, reload=True))
        model, sha, reload_s, eq = self.reload_start(prev, run)
        ref_qa = prev["end_check"]["_qa"]

        def on_event(event):
            if event["kind"] != "check":
                raise ImplementationFail("%s: unexpected event %r" % (run, event["kind"]))
            rec = self.acquisition_check(spec, event)
            rec["z_compare"] = z_compare_groups(ref_qa, rec["_qa"])
            return rec

        res = T.train_stage(model, self.seqs, spec, c, self.mode, self.device, None, on_event)
        ref, ref_sha, ref_s = self.reload(prev["end"])
        e2 = {"check": "E2", "run": run, "checkpoint": prev["end"]["name"], "saved": prev["end"]["state_sha256"],
              "reloaded": ref_sha, "holds": ref_sha == prev["end"]["state_sha256"], "use": "the reference of Z (i)"}
        self.equality.append(e2)
        n_tensors = len(model.state_dict())
        diff = T.tensors_equal(model, ref)
        del model, ref
        gc.collect()
        E.release_device_cache(self.device)
        problems = []
        if diff:
            problems.append("(i) %d of %d tensors differ from the stage-1 checkpoint (%s)" % (len(diff), n_tensors,
                                                                                            diff[:5]))
        ii = []
        for x in res.checks:
            zc = x["z_compare"]
            ii.append({"step": x["step"], "questions": zc["questions"], "unequal": zc["unequal"],
                       "max_abs_diff": zc["max_abs_diff"]})
            if zc["unequal"]:
                problems.append("(ii) check %d: %d of %d questions differ (largest |difference| %r)" % (
                    x["step"], zc["unequal"], zc["questions"], zc["max_abs_diff"]))
        z = {"i": {"tensors": n_tensors, "unequal": diff, "holds": not diff}, "ii": ii,
             "reference_check": {"run": prev["run"], "step": prev["end_check"]["step"]},
             "holds": not problems, "problems": problems}
        check_s = sum(x["event_seconds"] for x in res.checks)
        cost = stage_cost(c, spec, res.steps_run, res.wall_seconds, check_s, {}, reload_s + ref_s)
        start = {"from": prev["end"]["name"], "start_run": prev["run"], "state_sha256": sha, "equality": eq}
        stop = {"outcome": None, "steps_run": res.steps_run, "fixed_checks": spec.fixed_checks,
                "note": "Z decides nothing (protocol 8): no stop rule, no checkpoint, no full evaluation"}
        rec = dict(self.base_fields(spec), start=start, checks=[{k: v for k, v in x.items() if k != "kind"}
                                                                for x in res.checks],
                   stop=stop, evaluation=None, checkpoints=[], end=None, cost=cost, draws=None, z=z, log=res.log,
                   finite=True)
        entry = {"run": run, "stage": "Z", "arm": "Z", "seed": seed, "outcome": None, "status": None, "end": None,
                 "end_check": None, "evaluation": None, "cost": cost, "draws": None, "steps": res.steps_run, "z": z}
        self.log("%s: (i) %s, (ii) %s" % (run, "holds" if not diff else "FAILS",
                                          ["%d:%d unequal" % (x["step"], x["unequal"]) for x in ii]))
        self.finish_run(rec, entry)
        if not e2["holds"]:
            self.freeze_stop(STP.st27, {"run": run, "seed": seed, "stage": "Z", "reason": "E2 of Z's reference"},
                             ["E2 %s: %r" % (run, e2)])
        self.freeze_stop(STP.st24, {"run": run, "seed": seed, "stage": "Z", "reason": problems}, seed, problems)
        return entry

    # -- NOT_RUN and the early end within an arm (protocol 6.3; E2-I5)
    def plan(self):
        """Protocol 12: every run of segments 2-7 in order: [(segment, stage key, seed)]."""
        return [(seg, key, s) for seg, _, keys in SEGMENT_PLAN for s in self.contract.seeds for key in keys]

    def mark_not_run(self, which, trigger, stop=None):
        """The runs of `which` ([(segment, key, seed)]) that did not run are NOT_RUN with the trigger (run, seed,
        stage, reason) and the stop code (None for an early end within an arm)."""
        out = []
        for seg, key, s in which:
            name = run_name(key, s)
            if name in self.runs or name in self.not_run:
                continue
            self.not_run[name] = {"run": name, "arm": RUN_PREFIX[key], "seed": s, "stage": key, "segment": seg,
                                  "status": "NOT_RUN", "trigger": dict(trigger), "stop": stop}
            out.append(name)
        return out

    def arm_early_end(self, entry, which):
        """Protocol 6.3: a seed NEVER or COARSE_JUMP in a stage of an arm ends the arm; its runs not yet run are
        NOT_RUN with the trigger; the other arms go on."""
        trigger = {"run": entry["run"], "seed": entry["seed"], "stage": entry["stage"], "reason": entry["outcome"]}
        names = self.mark_not_run(which, trigger)
        self.early_end.append({"arm": entry["arm"], "trigger": trigger, "not_run": names})
        self.log("early end of %s: %s; NOT_RUN %s" % (entry["arm"], trigger, names))


# --------------------------------------------------------------------------------------------------- segment T

def trial_records(r):
    """The committed GPU trial records of the records repository, in order: gpu_trial/trial_record.json, then
    gpu_trial/redo_01/, redo_02/, ... ([(rel, record)])."""
    names = TG._git(r.out_root, "ls-tree", "-r", "--name-only", "HEAD", "--", TRIAL_REL + "/").stdout.split("\n")
    rels = [n for n in names if n == TRIAL_REL + "/trial_record.json"
            or re.fullmatch(re.escape(TRIAL_REL) + r"/redo_\d{2}/trial_record\.json", n)]
    out = []
    for rel in sorted(rels, key=lambda x: (x != TRIAL_REL + "/trial_record.json", x)):
        rec, _ = R.committed_json(r.out_root, rel)
        out.append((rel, rec))
    return out


def this_machine(r):
    """The device full name and the host name of this machine (v1b 10 step T and step 1, kept by E2 12: "同一台机器" =
    both equal). Smoke: the CPU."""
    info = CP.device_info() if r.mode.formal else None
    return {"device_name": info["name"] if info else "cpu (smoke)", "hostname": socket.gethostname(),
            "total_memory": info["total_memory"] if info else None}


def same_machine(rec, here):
    d = rec.get("device") or {}
    return d.get("name") == here["device_name"] and d.get("hostname") == here["hostname"]


def trial_target(r, here):
    """Where this GPU trial's record goes (v1b 10 step T, kept): never twice on one machine (refused, BLOCKED, no stop
    code, whatever the earlier trial's decision); the first trial in gpu_trial/; the n-th redo (another machine) in
    gpu_trial/redo_<nn>/ and only with n pushed approvals of gpu_trial_redo (one per redo; formal)."""
    done = trial_records(r)
    if any(same_machine(rec, here) for _, rec in done):
        raise ProtocolStop(None, "BLOCKED", "a GPU trial already ran on this machine (%s, %s): one trial per machine; "
                           "no redo on the same machine (E2B 12 segment T, ST20)" % (here["device_name"],
                                                                                   here["hostname"]))
    if not done:
        return r.out_root / TRIAL_REL, None
    if r.mode.formal:
        AP.require_count(r.root, AP.EVENT_GPU_TRIAL_REDO, r.fz.branch, len(done))
    return r.out_root / TRIAL_REL / ("redo_%02d" % len(done)), len(done)


class TrialParts:
    """The GPU trial's per-part measurements (E2-I10, V1B-I11): before a part the CUDA peak counters are reset (after
    a synchronize), after it the peaks and the seconds are read (after a synchronize). On the CPU the peaks are None.
    Trial memory patch, part B item 3: the part's memory also holds memory_reserved at the reset
    ("memory_reserved_at_start"; a record field, the ST20 memory check reads max_memory_reserved only)."""

    def __init__(self, device, clock, cap_seconds):
        self.device, self.clock, self.cap = device, clock, cap_seconds
        self.parts = []

    def run(self, name, fn, arm=None, step=None):
        CP.reset_memory_peaks(self.device)
        sync(self.device)
        reserved0 = CP.memory_reserved(self.device)
        t0 = time.perf_counter()
        out = fn()
        sync(self.device)
        self.parts.append({"part": name, "arm": arm, "step": step, "seconds": time.perf_counter() - t0,
                           "memory": CP.memory_peaks(self.device, reserved0)})
        return out

    def add(self, name, seconds, memory, arm=None, step=None):
        self.parts.append({"part": name, "arm": arm, "step": step, "seconds": seconds, "memory": memory})

    def time_check(self, next_seconds):
        """ST20: the trial's GPU time would exceed 0.5 h."""
        if self.clock is not None and self.clock.used() + next_seconds > self.cap:
            raise STP.Stop("ST20", "BLOCKED", "", "the GPU trial's GPU time %.0f s + %.0f s would exceed %.0f s" % (
                self.clock.used(), next_seconds, self.cap))


def trial_spec(c, key, run, forced_end=False, z=False):
    """A trial stage (E2B 12 segment T): the stage's stream and configuration with TRIAL_SEED, trial.steps steps, the
    fixed coarse checks trial.check_steps and (not Z) the forced per-step checks trial.forced_fine (no stop decision);
    Z: learning rate 0, coarse checks only."""
    t = c.trial
    base = T.z_spec(c, t.seed, run=run) if z else T.stage_spec(c, key, t.seed, run=run)
    return dataclasses.replace(base, steps=t.steps, fixed_checks=tuple(t.check_steps),
                               forced_fine=None if z else tuple(t.forced_fine), forced_end=forced_end)


CHECK_PART = {T.COARSE: "coarse check", T.FINE: "per-step check", T.OTHER: "other-batch scoring"}


class Trial:
    """The state of one GPU trial (segment T): its parts, runs, saved trial checkpoints and problems (ST20)."""

    def __init__(self, r, parts):
        self.r, self.parts = r, parts
        self.runs, self.ckpts, self.evals, self.equality, self.problems = {}, {}, {}, {}, []

    def on_event(self, spec, ref_qa=None):
        r = self.r

        def handler(event):
            kind = event["kind"]
            if kind == "check":
                out = self.parts.run(CHECK_PART[event["check_kind"]], lambda: r.acquisition_check(spec, event),
                                     arm=spec.run, step=event["step"])
                if ref_qa is not None:
                    out["z_compare"] = z_compare_groups(ref_qa, out["_qa"])
                return out
            if kind == "forced":
                ck = self.parts.run("forced save", lambda: T.save_checkpoint(
                    event["model"], spec.run, event["step"], r.ckpt_dir, disk_check=r.disk_check), arm=spec.run,
                    step=event["step"])
                self.evals[spec.run] = self.parts.run("full DEV evaluation", lambda: r.evaluate(event["model"]),
                                                      arm=spec.run, step=event["step"])
                self.ckpts[spec.run] = ck
                return {"checkpoint": ck}
            raise ImplementationFail("trial: unexpected event %r" % kind)
        return handler

    def train(self, spec, model, base=None, ref_qa=None, checks=True):
        r = self.r
        self.parts.time_check(self.parts.clock.used() / max(1, len(self.runs)) if self.parts.clock and self.runs
                              else 0.0)
        res = T.train_stage(model, r.seqs, spec, r.contract, r.mode, r.device, None,
                            self.on_event(spec, ref_qa) if checks else (lambda e: {}), base=base,
                            anchors=r.anchors if base is not None else None, step_memory=True, checks=checks)
        for e in res.log:
            self.parts.add("training step", e["step_seconds"], e.get("memory"), arm=spec.run, step=e["step"])
        self.runs[spec.run] = {"stage": spec.stage, "learning_rate": spec.learning_rate, "steps_run": res.steps_run,
                               "checks": [{k: v for k, v in x.items() if k != "kind"} for x in res.checks],
                               "events": [{k: v for k, v in x.items() if k != "kind"} for x in res.events],
                               "log": res.log, "base_sha256": [res.base_sha256_before, res.base_sha256_after]}
        return res

    def reload(self, run):
        """Reload a trial checkpoint with E2 (the state_sha256 recomputed equals the saved one)."""
        r, ck = self.r, self.ckpts[run]
        model, sha = self.parts.run("reload", lambda: T.reload_checkpoint(ck["path"], lambda: r.load_base(r.device)),
                                    arm=run)
        ok = sha == ck["state_sha256"]
        self.equality.setdefault("E2", []).append({"checkpoint": ck["name"], "saved": ck["state_sha256"],
                                                   "reloaded": sha, "holds": ok})
        if not ok:
            self.problems.append("E2: %s has state_sha256 %s after the reload, %s saved" % (ck["name"], sha,
                                                                                         ck["state_sha256"]))
        return model.to(r.device)

    def base(self, arm):
        return self.parts.run("base load", lambda: self.r.load_base(self.r.device), arm=arm)


def run_gpu_trial(r):
    """Segment T (protocol 12; module docstring; E2-I10). Writes and commits the trial record and the trial's GPU
    clock; returns the record. Every exception or non-finite value inside the trial, a part over the memory line, E1
    or E2 unequal, a condition of Z unmet, data hashes other than the reference, or the trial's GPU time over 0.5 h
    is a problem of ST20; with a problem the record is committed and ST20 is raised (BLOCKED)."""
    c = r.contract
    here = this_machine(r)
    target, redo = trial_target(r, here)
    tdir = r.work / TRIAL_DIR
    if (tdir / GPU_CLOCK).exists() or (tdir / DATA_DIR).exists():
        raise ProtocolStop(None, "BLOCKED", "%s already holds a GPU trial: use a fresh --work" % tdir)
    tdir.mkdir(parents=True, exist_ok=True)
    clock = CP.GpuClock(tdir / GPU_CLOCK) if r.mode.formal else None
    parts = TrialParts(r.device, clock, c.compute.trial_cap_hours * 3600.0)
    tr = Trial(r, parts)
    saved = (r.data_dir, r.ckpt_dir, r.rows, r.eval_rows, r.tok, r.batches, r.eval_batches, r.seqs, r.anchors,
             r.b1_facts)
    r.data_dir, r.ckpt_dir = tdir / DATA_DIR, tdir / CHECKPOINT_DIR
    data_hashes, n_sha, test_path, rag_dev = None, None, None, None
    try:
        try:
            files, _ = D.generate(r.fz, r.inputs, r.skip)    # ST12 inside: the reference hashes of protocol 2
            D.write(files, r.data_dir)
            r.label_dir(r.data_dir)
            data_hashes = {"content": r.fz.check_data_dir(r.data_dir), "files": D.file_hashes(r.data_dir)}
        except ST12Error as e:
            raise STP.Stop("ST20", "BLOCKED", "", "trial data hash differs from the reference: %s" % e) from e
        r.load_data()
        r.label_dir(r.ckpt_dir)
        if clock is not None:
            clock.open()
        base = tr.base(None)
        n_sha = T.state_sha256(base)
        del base
        # F stage 1 (coarse checks 6, 12, per-step checks 7-11; forced save + full DEV evaluation at 12), then E1 (no
        # checks, the same hash)
        s1 = trial_spec(c, "F-stage1", "trial-F-stage1", forced_end=True)
        tr.train(s1, tr.base(s1.run))
        ref_qa = tr.runs[s1.run]["checks"][-1]["_qa"]
        e1_spec = dataclasses.replace(s1, run="trial-F-stage1-E1", fixed_checks=None, forced_fine=None,
                                      forced_end=False)
        m = tr.base(e1_spec.run)
        tr.train(e1_spec, m, checks=False)
        e1_sha = T.state_sha256(m)
        del m
        gc.collect()
        tr.equality["E1"] = {"with_checks": tr.ckpts[s1.run]["state_sha256"], "without_checks": e1_sha,
                             "holds": e1_sha == tr.ckpts[s1.run]["state_sha256"]}
        if not tr.equality["E1"]["holds"]:
            tr.problems.append("E1: F stage 1 with checks %s, without checks %s" % (
                tr.ckpts[s1.run]["state_sha256"], e1_sha))
        # stage 2 of F-seq (forced save + full DEV evaluation), F-rep4, F-rep1 and Z from the reloaded stage 1
        for key, run, forced in (("F-seq.stage2", "trial-F-seq", True), ("F-rep4.stage2", "trial-F-rep4", False),
                                 ("F-rep1.stage2", "trial-F-rep1", False)):
            tr.train(trial_spec(c, key, run, forced_end=forced), tr.reload(s1.run))
            gc.collect()
        zs = trial_spec(c, None, "trial-Z", z=True)
        zm = tr.reload(s1.run)
        tr.train(zs, zm, ref_qa=ref_qa)
        ref = tr.reload(s1.run)
        diff = T.tensors_equal(zm, ref)
        del zm, ref
        gc.collect()
        zii = [{"step": x["step"], "unequal": x["z_compare"]["unequal"], "questions": x["z_compare"]["questions"]}
               for x in tr.runs[zs.run]["checks"]]
        tr.equality["Z"] = {"i": {"unequal": diff, "holds": not diff}, "ii": zii,
                            "holds": not diff and not any(x["unequal"] for x in zii)}
        if not tr.equality["Z"]["holds"]:
            tr.problems.append("Z: (i) %s, (ii) %s" % (diff[:5], zii))
        # F-cons stage 3 from the reloaded F-seq trial end
        tr.train(trial_spec(c, "F-cons.stage3", "trial-F-cons"), tr.reload("trial-F-seq"))
        gc.collect()
        # A stage 1 (forced save + full DEV evaluation), A stage 2 from its reload; N's frozen copy as the base
        a1 = trial_spec(c, "A-stage1", "trial-A-stage1", forced_end=True)
        tr.train(a1, tr.base(a1.run), base=T.make_base_copy(tr.base(a1.run + " (base copy)")))
        gc.collect()
        tr.train(trial_spec(c, "A-seq.stage2", "trial-A-seq"), tr.reload(a1.run),
                 base=T.make_base_copy(tr.base("trial-A-seq (base copy)")))
        gc.collect()
        E.release_device_cache(r.device)
        # RAG DEV on the base; the TEST code path on the reloaded F-seq trial end with the DEV files
        base = tr.base("RAG")
        ev = parts.run("RAG DEV evaluation", lambda m=base: RG.evaluate(m, r.tok, r.rows, c.v1b.evaluation, c.rag,
                                                                       r.mode, r.device), arm="RAG")
        rag_dev = {"summary": RG.summary(r.facts, ev, r.eval_batches, c.v1b.statistics.strata)[0],
                   "questions": len(ev["qa"])}
        del base
        gc.collect()
        model = tr.reload("trial-F-seq")
        tev = parts.run("TEST-code-path evaluation", lambda m=model: E.trial_test_code_path(
            m, r.tok, r.rows, r.fz.v1b.templates, c.v1b.evaluation, r.mode, r.device, parts=TG.CHECKPOINT_PARTS),
            arm="trial-F-seq")
        summ, _ = eval_summary(c, r.facts, r.eval_batches, tev, None, "TEST")
        test_path = {"files": tev["files"], "parts": tev["parts"], "summary": summ,
                     "note": "the TEST evaluation code on the DEV files; no TEST file read, no marker, no TEST gate"}
        del model
    except STP.Stop as e:
        tr.problems.append(str(e))
    except Exception as e:           # noqa: BLE001 -- E2B 12 segment T (v1b 10 step T): any exception is ST20
        tr.problems.append("exception: %r" % (e,))
    finally:
        if clock is not None and clock._state()["open"] is not None:
            clock.close()
        (r.data_dir, r.ckpt_dir, r.rows, r.eval_rows, r.tok, r.batches, r.eval_batches, r.seqs, r.anchors,
         r.b1_facts) = saved
    total = here["total_memory"]
    problems = list(tr.problems)
    over = CP.trial_memory_check(parts.parts, total, c.compute.memory_fraction)
    if over:
        problems.append("max_memory_reserved above %s x total memory in %s" % (c.compute.memory_fraction,
                                                                             sorted(set(over))))
    used = clock.used() if clock is not None else None
    if used is not None and used > c.compute.trial_cap_hours * 3600.0:
        problems.append("the trial's GPU time %.0f s exceeds %.1f h" % (used, c.compute.trial_cap_hours))
    for need in ("E1", "Z"):
        if need not in tr.equality and not problems:
            problems.append("%s was not checked" % need)
    decision = {"result": "BLOCKED" if problems else "PASS", "stop": "ST20" if problems else None,
                "problems": problems, "memory_bound_fraction": str(c.compute.memory_fraction),
                "memory_measured": total is not None, "gpu_hours_cap": c.compute.trial_cap_hours,
                "note": "not evidence for any conclusion (E2B 12 segment T)"}
    rec = {"parts": parts.parts, "device": {"name": here["device_name"], "total_memory": total,
                                            "hostname": here["hostname"]},
           "equality": tr.equality, "decision": decision, "gpu_seconds": used, "redo": redo, "seed": c.trial.seed,
           "runs": tr.runs, "checkpoints": tr.ckpts, "test_code_path": test_path, "rag_dev": rag_dev,
           "data_hashes": data_hashes, "base_state_sha256": n_sha, "code_commit": r.code_commit,
           "input_skip": list(r.skip), "smoke_model": r.smoke_model_record,
           "environment": R.environment(r.fz, here["device_name"], r.determinism, None, r.approvals)}
    target.mkdir(parents=True, exist_ok=True)
    path = r.write("trial_record.json", "gpu_trial", rec, directory=target)
    paths = [path]
    if clock is not None:
        (target / GPU_CLOCK).write_bytes(clock.path.read_bytes())
    else:
        (target / GPU_CLOCK).write_text(json.dumps({"label": M.SMOKE_LABEL, "note": "smoke: no GPU clock"}) + "\n",
                                        encoding="utf-8")
    paths.append(target / GPU_CLOCK)
    r.commit(paths, "GPU trial record (segment T; %s)" % decision["result"], "the GPU trial record")
    r.log("GPU trial: %s%s" % (decision["result"], "; " + "; ".join(problems) if problems else ""))
    STP.st20(r.fz, r.contract, problems)
    return rec


def require_trial_machine(r):
    """Step 1 (E2 12 step 1, v1b 10 step 1 kept): the device full name and the host name must equal those of the last
    passing GPU trial record; otherwise this step is not executed (BLOCKED, no stop code): redo segment T on this
    machine (approval gpu_trial_redo), then step 1. Called before step 1 begins (V1B-I18). Returns {"record": rel,
    "sha256", "device", "this_machine", "same_machine": True}."""
    recs = [(rel, rec) for rel, rec in trial_records(r) if (rec.get("decision") or {}).get("result") == "PASS"]
    if not recs:
        raise ProtocolStop(None, "BLOCKED", "no passing GPU trial record is committed: step 1 needs segment T first "
                           "(E2B 12 segment T)")
    rel, rec = recs[-1]
    here = this_machine(r)
    if not same_machine(rec, here):
        raise ProtocolStop(None, "BLOCKED", "this machine (%s, %s) is not the one of the last passing GPU trial %s "
                           "(%s, %s): redo segment T here (approval gpu_trial_redo), then step 1" % (
                               here["device_name"], here["hostname"], rel, rec["device"]["name"],
                               rec["device"]["hostname"]))
    _, sha = R.committed_json(r.out_root, rel)
    return {"record": rel, "sha256": sha, "device": rec["device"], "this_machine": here, "same_machine": True}


# --------------------------------------------------------------------------------------------------- segment 1

def finish_step(r, name, kind, rec, message, extra=()):
    k = r.current_key
    path = r.write(name, kind, dict(rec, step_info=r.step_info(k)))
    r.records[name] = path
    r.commit(list(extra) + [path], message, "the step %s record" % k)
    r.log("step %s done in %.1f s" % (k, r.steps[k]["seconds"]))
    return path


def step1(r):
    """Protocol 12 step 1: environment and provenance; the device full name and host name against the last passing
    GPU trial (require_trial_machine, before step 1 begins, V1B-I18); the non-TEST data generated on the CPU and
    checked against the reference hashes (ST12); the DEV part of L1-L8 (ST1)."""
    trial = require_trial_machine(r)
    r.step_start(1)
    if r.mode.formal:                   # V1B-I18: the first record of the device full name (ST9)
        if r.ledger.recorded() is None:
            r.ledger.record_first(trial["this_machine"]["device_name"])
        r.ledger.check(r.fz, r.contract, trial["this_machine"]["device_name"])
    files, info = D.generate(r.fz, r.inputs, r.skip)
    D.write(files, r.data_dir)
    r.label_dir(r.data_dir)
    content = r.fz.check_data_dir(r.data_dir)
    hashes = D.file_hashes(r.data_dir)
    r.load_data()
    r.leakage = LK.run_dev_part(r.fz, LK.load_data(r.data_dir))
    rec = {"files": hashes, "content_hashes": content, "leakage": r.leakage,
           "batches": dict(info["batches"], lists=r.batches), "d1_dev": info["d1_dev"], "d2_dev": info["d2_dev"],
           "data_generation": {k: v for k, v in info.items() if not k.endswith("name_log") and k not in
                               ("batches", "d1_dev", "d2_dev")},
           "name_log": info["name_log"], "pilot_name_log": info["pilot_name_log"], "v1_name_log": info["v1_name_log"],
           "input_skip": {"skipped": list(r.skip), "note": "E2-I13: smoke only" if r.skip else None},
           "environment": R.environment(r.fz, r.device_name or r.device, r.determinism, hashes, r.approvals),
           "device": {"info": r.device_info, "gpu_trial": trial}, "smoke_model": r.smoke_model_record,
           "code_commit": r.code_commit}
    try:
        r.stop_check(STP.st1, r.fz, r.contract, r.leakage)
    except STP.Stop as e:
        finish_step(r, "step1_record.json", "step1", dict(rec, stopped=stop_dict(e)), "step 1 record (stop ST1)")
        raise
    finish_step(r, "step1_record.json", "step1", rec, "step 1 record (non-TEST data hashes, L1-L8 DEV, machine)")


PREFLIGHT_WINDOW = {T.COARSE: "coarse check", T.FINE: "fine check"}


def preflight_probe(r, spec, steps_reserved0=None):
    """V1-I34 as protocol 12 step 2 states it: the on_event of a preflight run of F or A (`spec`: its stage-1 spec).
    train.train_stage calls it after the 20th step, first with "check" twice (one coarse check, then one per-step
    check of the target batch; E2B ruling item 5 e: each timed, its event seconds are the method's t_coarse and t_fine
    candidates), then with "preflight" (one full DEV evaluation, the in-training evaluation of an s*), each on the
    guarded event path. Each check returns the values of the batches it scored and the Score of each scored fact
    (protocol 12 and 14: every check's per-fact Score is recorded). It reads the CUDA peaks of the model load and the steps, of each check and of the evaluation
    (compute.memory_peaks, None on the CPU); the GPU clock is open. Each window also holds memory_reserved at its
    start (trial memory patch, part B item 3): `steps_reserved0` is the value at the caller's reset before the model
    load; the checks' and the evaluation's are taken at the resets here."""
    result = {}
    start = {"steps": steps_reserved0}

    def probe(event):
        if event["kind"] == "check":
            kind = event["check_kind"]
            window = PREFLIGHT_WINDOW[kind]
            if kind == T.COARSE:
                result["steps"] = CP.memory_peaks(r.device, start["steps"])
                start[window] = r.reset_peaks()
            groups = check_groups(spec, kind, r.eval_batches)
            out = E.acquisition_check(event["model"], r.tok, r.rows, r.contract.v1b.evaluation, r.mode, r.device,
                                      groups)
            sync(r.device)
            result[window] = CP.memory_peaks(r.device, start[window])
            nxt = PREFLIGHT_WINDOW[T.FINE] if kind == T.COARSE else "evaluation"
            start[nxt] = r.reset_peaks()
            rec = {"check_kind": kind, "batches": list(groups), "scores": {}}
            for b, g in out.items():        # the values and the Score of each scored fact (protocol 12, 14)
                rec[BATCH_KEY[b]] = g["a"]
                rec["scores"].update(g["fact_scores"])
            return rec
        if event["kind"] == "preflight":
            r.evaluate(event["model"])
            sync(r.device)
            result["evaluation"] = CP.memory_peaks(r.device, start["evaluation"])
            result["step"] = event["step"]
            return {}
        raise ImplementationFail("preflight: unexpected event %r" % event["kind"])
    probe.result = result
    return probe


def step2(r):
    """Protocol 12 step 2, preflight (ST11): F and A each the first 20 steps of stage 1 (seed 101's stage-1 stream;
    formal: preflight mode on the A100; smoke: the smoke reductions with the preflight's step count), timed (steps
    2-20); after step 20 one coarse check and one per-step check each (t_coarse and t_fine = the larger of the F and
    A event seconds of each kind; E2B ruling item 5 e) and one full DEV evaluation with the CUDA peaks of the steps,
    each check and the evaluation (preflight_probe); one base load, N's full DEV
    evaluation, one checkpoint saved with its state_sha256 and reloaded with its state_sha256; G = the GPU seconds so
    far. E by protocol 13 (compute.st11_estimate). After ST11: max_memory_reserved of F or A above 0.80 of the total
    -> the record is committed with the stop and the run stops, BLOCKED without a stop code (V1-I34)."""
    r.step_start(2)
    c = r.contract
    pmode = M.preflight_mode(c) if r.mode.formal else M.smoke_preflight_mode(r.mode, c)
    r.before_run()
    t0 = time.perf_counter()
    model = r.base_model()
    sync(r.device)
    t_load = time.perf_counter() - t0
    r.n_sha = T.state_sha256(model)
    del model
    runs, ck = {}, None
    d = r.work / PREFLIGHT_DIR
    r.label_dir(d)
    seed = c.seeds[0]
    windows, t_chk = {}, {T.COARSE: {}, T.FINE: {}}
    for key in ("F-stage1", "A-stage1"):
        method = c.stages[key].method
        spec = T.stage_spec(c, key, seed, run="preflight-%s" % method)
        gc.collect()
        E.release_device_cache(r.device)
        reserved0 = r.reset_peaks()
        model = r.base_model()
        base = r.base_copy() if method == "A" else None
        probe = preflight_probe(r, spec, reserved0)
        res = T.train_stage(model, r.seqs, spec, c, pmode, r.device, None, probe, base=base,
                            anchors=r.anchors if base is not None else None)
        per_step, mean = CP.step_seconds(res.log)
        windows[method] = {k: probe.result.get(k) for k in ("steps", "coarse check", "fine check", "evaluation")}
        if [x["check_kind"] for x in res.checks] != [T.COARSE, T.FINE]:
            raise ImplementationFail("preflight %s: checks %r, expected one coarse and one per-step check" % (
                method, [x["check_kind"] for x in res.checks]))
        for x in res.checks:
            t_chk[x["check_kind"]][method] = x["event_seconds"]
        runs[method] = {"stage": key, "steps": res.steps_run, "learning_rate": spec.learning_rate,
                        "per_step_seconds": per_step, "mean_seconds_steps_2_on": mean, "fact_tokens": res.fact_tokens,
                        "anchor_tokens": res.anchor_tokens,
                        "checks": [{k: x[k] for k in ("check_kind", "step", "event_seconds", "batches", "acq1", "acq2",
                                                     "scores") if k in x} for x in res.checks],
                        "in_training_evaluation": dict(windows[method], after_step=probe.result.get("step"),
                                                       seconds=res.events[0]["event_seconds"])}
        if method == "F":               # t_save: the trained F model saved as a full float32 checkpoint with its hash
            ck = T.save_checkpoint(model, spec.run, res.steps_run, d, disk_check=r.disk_check)
        del model, base
        gc.collect()
    t_save = ck["seconds"]
    n = r.base_model()
    sync(r.device)
    t0 = time.perf_counter()
    r.evaluate(n, parts=TG.N_PARTS)
    sync(r.device)
    t_ev = time.perf_counter() - t0
    del n
    gc.collect()
    model, sha, t_reload = r.reload(ck)
    if sha != ck["state_sha256"]:
        raise ImplementationFail("preflight checkpoint: state_sha256 %s after reload, %s saved" % (sha, ck["state_sha256"]))
    del model
    gc.collect()
    g = r.clock.used() if r.clock is not None else 0.0
    measured = {"G": g, "t_load": t_load, "t_F": runs["F"]["mean_seconds_steps_2_on"],
                "t_A": runs["A"]["mean_seconds_steps_2_on"], "t_coarse": max(t_chk[T.COARSE].values()),
                "t_fine": max(t_chk[T.FINE].values()), "t_ev": t_ev, "t_save": t_save, "t_reload": t_reload}
    hours, est = CP.st11_estimate(r.fz, c, measured)
    r.pre = dict(measured)
    memory = CP.preflight_memory_check(windows, CP.total_memory(r.device), c.compute.memory_fraction)
    pre = {"label": pmode.label, "mode": pmode.name, "runs": runs, "measured_seconds": measured,
           "t_coarse": dict(t_chk[T.COARSE], max=measured["t_coarse"]),
           "t_fine": dict(t_chk[T.FINE], max=measured["t_fine"]), "estimate": est, "estimate_hours": hours,
           "st11_bound_hours": est["bound_hours"], "checkpoint": ck,
           "upper_hours_frozen": c.compute.upper_hours,
           "peak_memory_bytes": max(CP.peak_memory_bytes(r.device), r.steps[2].get("peak_before_reset", 0)),
           "memory_check": memory}
    r.log("preflight (%s): t_F %.4f t_A %.4f s/step, t_coarse %.2f s, t_fine %.2f s, t_ev %.1f s, t_load %.1f s, "
          "t_save %.1f s, t_reload %.1f s, G %.0f s; E = %.3f h (ST11 bound %g h)" % (
              pmode.name, measured["t_F"], measured["t_A"], measured["t_coarse"], measured["t_fine"], t_ev, t_load,
              t_save, t_reload, g, hours, est["bound_hours"]))
    try:
        ok = r.stop_check(STP.st11, r.fz, c, hours)
    except STP.Stop as e:
        finish_step(r, "preflight_record.json", "preflight", {"preflight": dict(pre, stopped=stop_dict(e))},
                    "preflight record (stop ST11)")
        raise
    pre["st11"] = "within bound" if ok else "smoke: would stop"
    if memory["over"]:
        e = ProtocolStop(None, "BLOCKED", "preflight: max_memory_reserved of %s exceeds %s of the device's total "
                         "memory (%d bytes); no training; report to the Owner (V1-I34, E2B 12 step 2)" % (
                             ", ".join(memory["over"]), memory["fraction"], memory["total_memory"]))
        finish_step(r, "preflight_record.json", "preflight", {"preflight": dict(pre, stopped=stop_dict(e))},
                    "preflight record (stop: in-training evaluation memory, no stop code)")
        raise e
    finish_step(r, "preflight_record.json", "preflight", {"preflight": pre}, "preflight record (ST11)")


def step3(r):
    """Protocol 12 step 3: N on DEV (DEV-QA, TRAIN closed book, D1 DEV, D2 DEV); PN (ST2); the N DEV record holds N's
    state_sha256 (the TEST marker's N must be this model: IB-47). Then RAG on DEV (protocol 8; E2-I9): the RAG DEV
    record with Acq1, Acq2, unread, per question the 4 library indices, per fact the Score."""
    r.step_start(3)
    c = r.contract
    r.before_run(r.eval_seconds(1.0 + c.compute.kappa))
    model = r.base_model()
    sha = T.state_sha256(model)
    if r.n_sha is not None and sha != r.n_sha:
        raise ImplementationFail("N's state_sha256 %s differs from the preflight's base %s" % (sha, r.n_sha))
    r.n_sha = sha
    r.n_ev = r.evaluate(model, parts=TG.N_PARTS)
    summ, r.n_fs = r.summary(r.n_ev)
    ok, items = STP.pn_ok(c, r.n_fs)
    rec = {"state_sha256": r.n_sha, "summary": summ, "units": unit_rows(r.n_ev), "pn": {"holds": ok, "items": items}}
    r.log("step 3: N Acq1 %s, Acq2 %s, learned %s, unread %s, Acc_CB %s; PN %s" % (
        summ["acq1"], summ["acq2"], summ["acc_learned"], summ["acc_unread"], summ["acc_cb"],
        "holds" if ok else "does not hold"))
    try:
        held = r.stop_check(STP.st2, r.fz, c, ok)
    except STP.Stop as e:
        finish_step(r, "n_dev_record.json", "n_dev", dict(rec, stopped=stop_dict(e)), "N DEV record (stop ST2)")
        raise
    rec["st2"] = "not triggered" if held else "smoke: would stop"
    finish_step(r, "n_dev_record.json", "n_dev", rec, "N DEV record (PN)")
    r.steps["3-RAG"] = {"step": "3-RAG", "started_utc": utc(), "t0": time.perf_counter()}
    r.current_key = "3-RAG"
    ev = RG.evaluate(model, r.tok, r.rows, c.v1b.evaluation, c.rag, r.mode, r.device)
    del model
    gc.collect()
    E.release_device_cache(r.device)
    r.rag_ev = ev
    summ, _ = RG.summary(r.facts, ev, r.eval_batches, c.v1b.statistics.strata)
    rec = {"state_sha256": r.n_sha, "summary": summ, "retrieval": ev["retrieval"], "units": unit_rows(ev),
           "rule": {"top_k": c.rag.top_k, "words": c.rag.word_pattern, "library": "train_F.jsonl (240 rows)"}}
    r.log("step 3: RAG Acq1 %s, Acq2 %s, unread %s" % (summ["acq1"], summ["acq2"], summ["acc_unread"]))
    finish_step(r, "rag_dev_record.json", "rag_dev", rec, "RAG DEV record (protocol 8)")


# ------------------------------------------------------------------------------------------- segments 2-7

def status_of(e):
    return {"status": e["status"], "reason": e["outcome"]}


def trig(e):
    return {"run": e["run"], "seed": e["seed"], "stage": e["stage"], "reason": e["outcome"]}


def segment2(r):
    """Protocol 12 segment 2 (step 4): per seed 101, 202, 303 F stage 1 (ST23), then Z (ST24)."""
    r.begin_segment("2")
    r.step_start(4)
    for s in r.contract.seeds:
        e = r.stage("F-stage1", s)
        r.freeze_stop(STP.st23, trig(e), s, status_of(e))
        r.z_run(s)
    r.step_info(4)
    r.end_segment("2")


def segment3(r):
    """Protocol 12 segment 3 (step 5): F-seq stage 2 per seed (ST26); at its end ST25 on the mean DEV forgetting
    (check values only)."""
    c = r.contract
    r.begin_segment("3")
    r.step_start(5)
    for s in c.seeds:
        e = r.stage("F-seq.stage2", s)
        r.freeze_stop(STP.st26, trig(e), s, status_of(e))
    r.step_info(5)
    r.end_segment("3")
    s1 = {s: r.runs[run_name("F-stage1", s)]["end_check"]["acq1"] for s in c.seeds}
    sq = {s: r.runs[run_name("F-seq.stage2", s)]["end_check"]["acq1"] for s in c.seeds}
    mean = STP.forgetting(c, s1, sq)
    r.forgetting = {"stage1_end_check_acq1": s1, "fseq_end_check_acq1": sq, "mean": mean,
                    "bound": c.metrics.forgetting_min, "holds": mean >= c.metrics.forgetting_min,
                    "what": "protocol 11.2 ST25, the positive control (DEV check values)"}
    r.log("ST25: mean DEV forgetting %s (bound %s)" % (mean, c.metrics.forgetting_min))
    r.freeze_stop(STP.st25, {"run": None, "seed": None, "stage": "F-seq.stage2",
                             "reason": "mean DEV forgetting %s < %s" % (mean, c.metrics.forgetting_min)}, mean)


def segment_arm(r, seg, step, key):
    """Protocol 12 segments 4-6 (steps 6-8): one stage per seed; a seed not REACHED ends the arm (protocol 6.3)."""
    seeds = r.contract.seeds
    r.begin_segment(seg)
    r.step_start(step)
    for i, s in enumerate(seeds):
        e = r.stage(key, s)
        if e["outcome"] != T.REACHED:
            r.arm_early_end(e, [(seg, key, x) for x in seeds[i + 1:]])
            break
    r.step_info(step)
    r.end_segment(seg)


def segment7(r):
    """Protocol 12 segment 7 (step 8a): A-seq per seed, A stage 1 then stage 2; a seed whose A stage 1 is not REACHED
    has its stage 2 NOT_RUN and ends A-seq; a stage 2 not REACHED ends A-seq (protocol 6.3)."""
    seeds = r.contract.seeds
    r.begin_segment("7")
    r.step_start("8a")
    for i, s in enumerate(seeds):
        later = [("7", k, x) for x in seeds[i + 1:] for k in ("A-stage1", "A-seq.stage2")]
        a1 = r.stage("A-stage1", s)
        if a1["outcome"] != T.REACHED:
            r.arm_early_end(a1, [("7", "A-seq.stage2", s)] + later)
            break
        a2 = r.stage("A-seq.stage2", s)
        if a2["outcome"] != T.REACHED:
            r.arm_early_end(a2, later)
            break
    r.step_info("8a")
    r.end_segment("7")


# --------------------------------------------------------------------------------------------------- segment 8

def chain(c, key):
    """The stage keys of an arm (protocol 6.3: a seed is REACHED in an arm when every stage is) or of a stage 1."""
    return tuple(c.arms[key]) if key in c.arms else (key,)


def seed_status(r, key, seed):
    for k in chain(r.contract, key):
        name = run_name(k, seed)
        if name in r.runs:
            e = r.runs[name]
            if e["outcome"] != T.REACHED:
                return {"status": "NOT_REACHED", "reason": e["outcome"], "stage": k, "run": name}
        elif name in r.not_run:
            x = r.not_run[name]
            return {"status": "NOT_RUN", "stage": k, "run": name, "trigger": x["trigger"], "stop": x["stop"]}
        else:
            raise ImplementationFail("%s: %s neither ran nor is NOT_RUN" % (key, name))
    return {"status": "REACHED", "runs": [run_name(k, seed) for k in chain(r.contract, key)]}


def arm_statuses(r):
    """Protocol 6.3: per stage 1 (F, A) and arm the status of each seed and whether it is comparable (all three
    REACHED); Z per seed (protocol 8)."""
    out = {}
    for key in MT.STAGE1 + MT.ARMS:
        seeds = {s: seed_status(r, key, s) for s in r.contract.seeds}
        out[key] = {"comparable": all(v["status"] == "REACHED" for v in seeds.values()), "seeds": seeds}
    out["Z"] = {"seeds": {s: ({"status": "DONE", "holds": r.runs[run_name("Z", s)]["z"]["holds"]}
                              if run_name("Z", s) in r.runs else {"status": "NOT_RUN"}) for s in r.contract.seeds}}
    return out


def arm_cost(r, arm, seed):
    """Protocol 10.5: the cost of (arm, seed) = its stages after stage 1 (F-cons: F-seq's stage 2 and its stage 3),
    summed; None when one of them did not run."""
    keys = chain(r.contract, arm)[1:]
    es = [r.runs.get(run_name(k, seed)) for k in keys]
    if any(e is None for e in es):
        return None
    out = {k: sum(e["cost"][k] for e in es) for k in COST_KEYS}
    out["stages"] = [e["run"] for e in es]
    return out


def dev_split(r, statuses):
    """The DEV inputs of metrics.compute: N, RAG, each stage-1 end and arm end with a full evaluation (REACHED or
    COARSE_JUMP; a 0-step end reads its start's), comparability, F-rep1's draws, the cost."""
    c = r.contract
    ends = {}
    for key in MT.STAGE1 + MT.ARMS:
        for s in c.seeds:
            e = r.runs.get(run_name(ARM_LAST[key], s))
            if e is not None and e["evaluation"] is not None and seed_status(r, key, s)["status"] != "NOT_RUN":
                ends.setdefault(key, {})[s] = e["evaluation"]["_evaluation"]
    draws = {s: r.runs[run_name("F-rep1.stage2", s)]["draws"] for s in c.seeds if run_name("F-rep1.stage2", s) in r.runs}
    cost = {}
    for arm in MT.ARMS:
        for s in c.seeds:
            x = arm_cost(r, arm, s)
            if x is not None:
                cost.setdefault(arm, {})[s] = x
    return MT.SplitData("DEV", r.facts, r.eval_batches, r.n_ev, r.rag_ev, ends,
                        {k: v["comparable"] for k, v in statuses.items() if k != "Z"}, draws, cost)


def test_checkpoints(r, statuses):
    """Protocol 9, the TEST list: the F stage-1 checkpoints; each comparable arm's 3 ends; A's stage-1 checkpoints
    when A-seq is comparable. Each checkpoint once (E2-I3): an end that is its start (0 steps) is listed under the run
    that saved it, with the other runs as aliases; "uses" names every (arm or stage 1, seed) that reads it."""
    entries = {}

    def add(key, seed):
        e = r.runs[run_name(ARM_LAST[key], seed)]
        end = e["end"]
        k = (end["run"], end["step"])
        if k not in entries:
            owner = r.runs[end["run"]]
            entries[k] = {"run": end["run"], "arm": owner["arm"], "seed": owner["seed"], "stage": owner["stage"],
                          "step": end["step"], "state_sha256": end["state_sha256"], "aliases": [], "uses": []}
        x = entries[k]
        if x["state_sha256"] != end["state_sha256"]:
            raise ImplementationFail("%s@%d: two state_sha256 for one checkpoint" % k)
        x["uses"].append({"key": key, "seed": seed, "run": e["run"]})
        if e["run"] != end["run"] and e["run"] not in x["aliases"]:
            x["aliases"].append(e["run"])

    for s in r.contract.seeds:
        add("F-stage1", s)
    for arm in MT.ARMS:
        if statuses[arm]["comparable"]:
            for s in r.contract.seeds:
                add(arm, s)
    if statuses["A-seq"]["comparable"]:
        for s in r.contract.seeds:
            add("A-stage1", s)
    return list(entries.values())


def equality_recheck(r):
    """Protocol 7 E3 at segment 8 ("选择冻结记录逐项核对"): for every committed record of a stage 2, Z or stage 3,
    its start state_sha256 against the end recorded in the committed record of the run it starts from; with every
    E2 / E3 result of the run. Returns {"during_run", "segment8", "problems"}."""
    seg8 = []
    for name, e in r.runs.items():
        if e["stage"] not in START_OF:
            continue
        rec, _ = R.committed_json(r.out_root, r.rel(e["record"]))
        prev = r.runs[run_name(START_OF[e["stage"]], e["seed"])]
        prev_rec, _ = R.committed_json(r.out_root, r.rel(prev["record"]))
        got, want = rec["start"]["state_sha256"], (prev_rec.get("end") or {}).get("state_sha256")
        seg8.append({"check": "E3", "run": name, "start": got, "start_record": r.rel(prev["record"]),
                     "expected": want, "holds": got == want})
    problems = ["%s %s" % (x["check"], x["run"]) for x in r.equality + seg8 if not x["holds"]]
    return {"during_run": list(r.equality), "segment8": seg8, "problems": problems}


def step9(r, stop=None):
    """Protocol 12 segment 8 (step 9; no GPU): every status (protocol 6.3), the E3 re-check (ST27), every DEV quantity
    of section 10 (metrics.compute), the TEST list (empty after a stop), the NOT_RUN entries with their triggers, the
    F-rep1 draws, the cost, the early ends and the stop; results/selection_freeze_record.json committed and pushed.
    Returns (record, stop)."""
    r.begin_segment("8")
    r.step_start(9)
    eq = equality_recheck(r)
    if stop is None and eq["problems"]:
        try:
            STP.st27(r.fz, r.contract, eq["problems"])
        except STP.Stop as e:
            stop = e
    statuses = arm_statuses(r)
    dev = MT.compute(r.contract, dev_split(r, statuses))
    test_list = [] if stop is not None else test_checkpoints(r, statuses)
    runs = {n: {"arm": e["arm"], "seed": e["seed"], "stage": e["stage"], "outcome": e["outcome"],
                "status": e["status"], "steps": e["steps"], "end": e["end"], "record": r.rel(e["record"]),
                "record_sha256": FZ.file_sha256(e["record"]),
                "end_check": None if e["end_check"] is None else {k: e["end_check"][k] for k in ("step", "acq1",
                                                                                                 "acq2")}}
            for n, e in r.runs.items()}
    rec = {"statuses": statuses, "not_run": [r.not_run[n] for n in sorted(r.not_run)], "equality": eq,
           "early_stop": {"arm_early_end": r.early_end, "stop": stop.stop if stop is not None else None,
                          "final_status": stop.status if stop is not None else None,
                          "final": MT.final_without_test(stop.stop) if stop is not None else None,
                          "message": str(stop) if stop is not None else None,
                          "trigger": r.trigger if stop is not None else None},
           "dev_values": dev, "test_checkpoints": test_list, "runs": runs,
           "draws": {s: e["draws"] for s, e in ((s, r.runs.get(run_name("F-rep1.stage2", s))) for s in r.contract.seeds)
                     if e is not None},
           "cost": dev["cost"], "forgetting": r.forgetting, "n_state_sha256": r.n_sha,
           "rag": {"record": RAG_DEV_REL, "summary": RG.summary(r.facts, r.rag_ev, r.eval_batches,
                                                               r.contract.v1b.statistics.strata)[0]}}
    r.log("step 9: comparable %s; %d TEST checkpoints%s" % (
        {k: v["comparable"] for k, v in statuses.items() if k != "Z"}, len(test_list),
        "; stop %s" % stop.stop if stop is not None else ""))
    finish_step(r, "selection_freeze_record.json", "selection_freeze", rec,
                "selection freeze record (protocol 12 step 9%s)" % (
                    "; stop %s, no TEST" % stop.stop if stop is not None else "; TEST only after the Owner's approvals"))
    r.freeze = rec
    return rec, stop


def segments_1_to_8(r):
    """The formal run's segments 1-8 (protocol 12): each segment's records committed and pushed at its end, the next
    segment started at once (no wait). ST23-ST27 end the segment in progress, leave the runs not yet run NOT_RUN with
    the trigger and the stop, still run segment 8 (the selection freeze record, empty TEST list; E2-I5) and then raise
    the stop. Every other stop propagates at once."""
    r.begin_segment("1")
    step1(r)
    step2(r)
    step3(r)
    r.end_segment("1")
    stop = None
    r.trigger = None
    try:
        segment2(r)
        segment3(r)
        segment_arm(r, "4", 6, "F-rep4.stage2")
        segment_arm(r, "5", 7, "F-rep1.stage2")
        segment_arm(r, "6", 8, "F-cons.stage3")
        segment7(r)
    except STP.Stop as e:
        if e.stop not in FREEZE_STOPS:
            raise
        stop = e
        e.stop_step = r.current_step            # the step the stop happened in (V1-I33), before step 9 runs
        names = r.mark_not_run(r.plan(), dict(r.trigger or {}, stop=e.stop), e.stop)
        r.log("STOP %s: %s; NOT_RUN %s" % (e.stop, e, names))
        if r.current_segment is not None:
            r.end_segment(r.current_segment, "stop %s" % e.stop)
    rec, stop = step9(r, stop)
    r.end_segment("8", "stop %s" % stop.stop if stop is not None else "")
    if stop is not None:
        raise stop
    return rec


# --------------------------------------------------------------------------------------------------- records

def safe(fn):
    try:
        return fn()
    except Exception as e:           # noqa: BLE001 -- a stopped run's record is written whatever is missing
        return {"not_available": repr(e)}


def experiment_values(r, part, status, actual, nxt, stop=None):
    """The 20 fields of the Pilot section 10 template (record.template_fields; protocol 14)."""
    c = r.contract
    return {
        "Experiment ID": "METRIX-E2B-%s-%s" % (part, r.started),
        "Hypothesis": "none: E2B measures, for five ways of learning two batches in sequence, Acq1, Acq2 and the cost "
                      "(protocol 1); the primary family of 10.2 gives a word per comparison",
        "Purpose": C.protocol_line(r.fz.protocol_text, "**问题**"),
        "Independent Variable": "the arm (F-seq, F-rep4, F-rep1, F-cons, A-seq; protocol 5.2), each stage stopped at "
                                "its first check with the target >= 0.80 (protocol 6)",
        "Controls": "N (base), RAG (no parameter change), Z (negative control, protocol 8), the positive control ST25 "
                    "(F-seq forgetting), unread facts (protocol 8, 11)",
        "Environment (CPU/GPU, commit, seed)": {"device": r.device_name or r.device, "mode": r.mode.name,
                                                "code_commit": r.code_commit, "seeds": c.seeds,
                                                "data_seed": c.data_seed, "trial_seed": c.trial.seed,
                                                "smoke_model": r.smoke_model_record, "input_skip": list(r.skip),
                                                "environment": R.environment(r.fz, r.device_name or r.device,
                                                                             r.determinism, None, r.approvals)},
        "Input (data SHA, split SHA)": {"content_hashes": safe(lambda: r.fz.check_data_dir(r.data_dir)),
                                        "file_hashes": safe(lambda: D.file_hashes(r.data_dir)),
                                        "batches": r.fz.split_manifest["batches"].get("batch1_sha256"),
                                        "batch2": r.fz.split_manifest["batches"].get("batch2_sha256"),
                                        "model_files_sha256": r.model_files},
        "Hyperparameter budget": {"F": {"learning_rate": c.lr["F"], "weight_decay": c.weight_decay["F"]},
                                  "A": {"learning_rate": c.lr["A"], "lambda": c.anchor_lambda},
                                  "note": "one frozen configuration per method (v1b's); no tuning (protocol 5.1)"},
        "Compute accounting (tokens / steps / FLOPs / wall-clock)": {
            "runs": {n: e["cost"] for n, e in r.runs.items()},
            "gpu_seconds": r.clock.used() if r.clock is not None else None,
            "steps": {str(k): v.get("seconds") for k, v in r.steps.items()}, "segments": r.segments},
        "Expected (pre-registered)": "protocol 10.2 (four words), 11.1 (PN, T1, T3), 11.3 (final status)",
        "Acceptance (quantified)": {"metrics": c.metrics, "checks": c.checks, "pn": c.pn},
        "Stop Conditions": {"protocol": "E2B protocol 11.2 (ST1-ST27 as listed); 6.3 (early end within an arm)",
                            "stop": stop, "arm_early_end": r.early_end, "smoke_recorded": r.smoke_stops},
        "Positive control result": (actual or {}).get("positive_control", r.forgetting),
        "Negative control result": (actual or {}).get("negative_control",
                                                      {n: e.get("z") for n, e in r.runs.items() if e["stage"] == "Z"}),
        "Statistical plan": statistical_plan(c),
        "Actual": actual,
        "Status": status,
        "Interpretation": M.SMOKE_GATE_NOTE if r.mode.smoke else (actual or {}).get("interpretation"),
        "Non-claims": "E2B protocol section 1 Non-claims" + ("; smoke values are not results" if r.mode.smoke else ""),
        "Next (single)": nxt,
    }


def statistical_plan(c):
    """The experiment record's "Statistical plan": E2's (protocol 10.2: the primary family's 98.75% interval at the
    percentiles 0.625 and 99.375, 95% elsewhere; DAMAGE_MANIFEST.json d2: 700 items on DEV and TEST), with the
    bootstrap kept from v1b (replicates, seed, strata). The keys are those of contract.Statistics. (data-auditor work
    commit 1 round 1: the record held v1b's ci_primary (1.25, 98.75) and d2_items 800, which E2 does not use.)"""
    st = c.v1b.statistics
    if c.damage.d2_dev_items != c.damage.d2_test_items:
        raise ImplementationFail("D2 DEV and TEST item counts differ: %d, %d" % (c.damage.d2_dev_items,
                                                                              c.damage.d2_test_items))
    return {"n_boot": st.n_boot, "bootstrap_seed": st.bootstrap_seed, "strata": list(st.strata),
            "ci95": list(c.metrics.ci95), "ci_primary": list(c.metrics.ci_primary), "d2_items": c.damage.d2_dev_items,
            "note": "E2B protocol 10.2 (four primary comparisons, Bonferroni: 98.75%%, percentiles 0.625 and 99.375; "
                    "95%% elsewhere); D2 %d items (DEV = TEST); bootstrap replicates and seed as v1b" %
                    c.damage.d2_dev_items}


def records_written(r):
    """The records this command wrote into the repository's results (step and run records), as repository paths: the
    termination check of an early stop requires each of them (V1-I33)."""
    return sorted({r.rel(p) for p in r.written if not Path(p).name.startswith("experiment_record_")})


def actual_of(r):
    a = {"runs_completed": sorted(r.runs), "smoke_stops": r.smoke_stops, "records_written": records_written(r),
         "segments": r.segments, "arm_early_end": r.early_end, "not_run": sorted(r.not_run),
         "positive_control": r.forgetting,
         "negative_control": {n: e.get("z") for n, e in r.runs.items() if e["stage"] == "Z"}}
    if r.freeze is not None:
        a["comparable"] = {k: v["comparable"] for k, v in r.freeze["statuses"].items() if k != "Z"}
        a["test_checkpoints"] = len(r.freeze["test_checkpoints"])
    return a


def write_experiment_record(r, part, status, actual, nxt, stop=None, outside_repo=False):
    """Protocol 14: an experiment record of steps 1-9 or of steps 10-12 (one file per command run)."""
    values = plain(experiment_values(r, part, status, actual, nxt, stop))
    env = plain(R.environment(r.fz, r.device_name or r.device, r.determinism, None, r.approvals))
    rec = R.experiment_record(r.fz, r.contract, r.mode, values["Experiment ID"], values, env)
    name = "experiment_record_%s_%s.json" % (part, r.started)
    if outside_repo:
        path = r.work / name
        path.write_text(json.dumps(rec, ensure_ascii=False, indent=1, sort_keys=True, default=str) + "\n",
                        encoding="utf-8")
        return path
    path = R.write_record(rec, r.res_dir / name, r.root)
    r.written.append(path)
    return path


def final_record(r, part, status, actual, nxt, stop=None):
    """Write the experiment record and commit it with every record of this command not yet committed. A formal run
    that stopped before step 1 began writes it to <work> only (nothing was written to the repository)."""
    if r.mode.formal and part == "steps1-9" and not r.step1_started:
        path = write_experiment_record(r, part, status, actual, nxt, stop, outside_repo=True)
        r.log("experiment record %s (stopped before step 1: not committed)" % path)
        return path
    path = write_experiment_record(r, part, status, actual, nxt, stop)
    try:
        r.precommit("the experiment record")
        copies = r.clock_copies()           # V1B-I20: the GPU clock and the device ledger with every experiment record
        r.commit(copies + [x for x in r.uncommitted if x != path] + [path],
                 "experiment record %s (status %s)" % (part, status), "the experiment record")
    except ProtocolStop as e:
        r.log("the experiment record was not committed: %s; it stays in the working tree; report to the Owner" % e)
        if stop is None:
            raise
    return path


# --------------------------------------------------------------------------------------------------- commands

def start_checks(r, command):
    """Continuity of a formal E2 (module docstring); raises a BLOCKED stop before anything is written. formal and
    gpu-trial: no step 1 record is committed (formal is run once; the GPU trial precedes step 1); the other commands:
    the step records are committed and --work holds the formal run's device ledger."""
    if not r.mode.formal:
        return
    committed = TG._blob(r.root, "HEAD:%s" % STEP1_REL) is not None
    if command in ("formal", "gpu-trial") and committed:
        raise ProtocolStop(None, "BLOCKED", "a formal step record is committed (%s): %s; a restart is the Owner's "
                           "decision (RUNBOOK_A100_E2B.md)" % (STEP1_REL, "formal is run once" if command == "formal"
                                                              else "the GPU trial precedes step 1 (E2B 12 segment T)"))
    if command not in ("formal", "gpu-trial") and committed and not r.ledger.path.exists():
        raise ProtocolStop(None, "BLOCKED", "formal step records are committed but --work %s holds no device ledger: "
                           "not the formal run's --work" % r.work)


def formal_approvals(r):
    """Protocol 16 / ST16: the formal run and the GPU trial use the rented A100: the pushed approval of gpu_rental is
    required; a pushed approval of plan_change is refused (the frozen plan is the only one implemented). Returns
    {event: {rel, sha256, blob}}."""
    a = AP.require(r.root, AP.EVENT_GPU_RENTAL, r.fz.branch)
    tip = AP.fetch_remote_head(r.root, r.fz.branch)
    changes = [rel for rel, x in AP.pushed_approvals(r.root, tip).items()
               if Path(rel).name.split("_", 1)[1] == "%s.md" % AP.EVENT_PLAN_CHANGE]
    if changes:
        raise ProtocolStop(None, "BLOCKED", "a plan_change approval is pushed (%s): this code runs only the frozen plan "
                           "(a changed plan needs a new protocol version); report to the Owner" % changes)
    return {AP.EVENT_GPU_RENTAL: {"rel": a.rel, "sha256": a.sha256, "blob": a.blob}}


def run_formal(r):
    """The command formal (module docstring): segments 1-8. Returns (completed without a stop, status). ST23, ST25,
    ST26 end the run with their final status after segment 8 (the termination check: PASS_EARLY_STOP); ST24 and ST27
    with IMPLEMENTATION_FAIL."""
    stop, status, crash = None, "NOT_TESTED", None
    try:
        r.code_commit = TG.code_commit(r.root)
        start_checks(r, "formal")
        r.approvals = formal_approvals(r)
        r.device_info = r.device_check()
        segments_1_to_8(r)
        nxt = ("Owner decides on TEST generation and evaluation (approvals test_generation, test_evaluation, or "
               "test_declined; RUNBOOK_A100_E2B.md); run_e2b.py test-generate")
    except ProtocolStop as e:
        status = e.status or "NOT_TESTED"
        stop = dict(stop_dict(e), step=getattr(e, "stop_step", r.current_step))
        nxt = ("run_e2b.py termination-check and the data-auditor's termination check (PASS_EARLY_STOP, protocol 14); "
               "report to the Owner (stop %s)" % e.stop if e.stop in FREEZE_STOPS
               else "report to the Owner (stop %s)" % (e.stop,))
        r.log("STOP: %s" % e)
    except Exception as e:           # noqa: BLE001 -- a crash: the record is written, then the crash is raised
        crash, nxt = e, "report to the Owner"
        stop = {"code": None, "status": None, "message": "crash: %r" % (e,), "step": r.current_step}
    finally:
        r.close_clock()
    final_record(r, "steps1-9", status, actual_of(r), nxt, stop)
    if crash is not None:
        raise crash
    return stop is None, status


def run_gpu_trial_command(r):
    """The command gpu-trial (module docstring; segment T). Formal: the code committed, no step 1 record committed,
    the pushed approval of gpu_rental, ST8; then segment T (run_gpu_trial). Smoke (--smoke): on the CPU with the smoke
    model into a fresh throw-away smoke repository. Returns (PASS, status)."""
    try:
        if r.mode.formal:
            r.code_commit = TG.code_commit(r.root)
            start_checks(r, "gpu-trial")
            r.approvals = formal_approvals(r)
        else:
            init_smoke_repo(r)
            r.code_commit = TG._git(r.root, "rev-parse", "HEAD").stdout.strip()
        r.device_info = r.device_check()
        rec = run_gpu_trial(r)
    except ProtocolStop as e:
        r.log("GPU trial: %s" % e)
        return False, e.status
    return rec["decision"]["result"] == "PASS", rec["decision"]["result"]


# --------------------------------------------------------------------------------------------------- TEST

def write_test_detail(r, name, ev, synthetic=None):
    """results/test_details/<model>.json: the per-unit TEST values of one model (protocol 14; no TEST text; RAG with
    its retrieved library indices)."""
    rec = {"kind": "test_details", "mode": r.mode.name, "label": r.mode.label, "frozen_commit": r.fz.record.commit,
           "model": name, "units": plain(unit_rows(ev))}
    if synthetic:
        rec["synthetic"] = synthetic
    return R.write_record(rec, r.res_dir / TEST_DETAILS / ("%s.json" % name), r.root)


def test_result_content(contract, facts, batches, evals, freeze):
    """Step 11's computations from the TEST evaluations (protocol 10, 11.1, 11.3), used by the formal TEST evaluation
    and by the smoke test's synthetic TEST stage. `evals`: {marker name: evaluation} (N, RAG, '<run>@<step>');
    `freeze`: the committed selection freeze record (its TEST list's "uses" map each checkpoint to the arms and seeds
    that read it; its statuses, F-rep1 draws and cost); `facts`, `batches`: the facts the evaluations cover. Returns
    the fields of results/test_evaluation_result.json without units (the caller adds the per-unit files)."""
    seeds = contract.seeds
    n_ev = evals["N"]
    n_summ, n_fs = eval_summary(contract, facts, batches, n_ev, None, "TEST")
    summaries = {"N": n_summ}
    for name, ev in evals.items():
        if name != "N":
            summaries[name] = eval_summary(contract, facts, batches, ev, None if name == TG.RAG_NAME else n_ev,
                                           "TEST")[0]
    ends = {}
    for x in freeze["test_checkpoints"]:
        name = TG.model_name(x["run"], x["step"])
        for u in x["uses"]:
            ends.setdefault(u["key"], {})[int(u["seed"])] = evals[name]
    comparable = {k: bool(v["comparable"]) for k, v in freeze["statuses"].items() if k != "Z"}
    draws = {int(s): d for s, d in (freeze.get("draws") or {}).items()}
    cost = {arm: {int(s): v for s, v in per.get("seeds", {}).items()} for arm, per in (freeze.get("cost") or {}).items()}
    sd = MT.SplitData("TEST", facts, batches, n_ev, evals.get(TG.RAG_NAME), ends, comparable, draws, cost)
    out = MT.compute(contract, sd, summary_n=n_fs, dev_family=(freeze.get("dev_values") or {}).get("comparisons"))
    if seeds != tuple(sorted(seeds)):
        raise ImplementationFail("seeds out of order")
    rag = dict(summaries.get(TG.RAG_NAME) or {}, retrieval_per_question="results/test_details/RAG.json")
    return {"summaries": summaries, "rag": rag, "d1_windows": out["d1_windows"], "values": out["values"],
            "comparisons": out["comparisons"], "matching": out["matching"], "f_cons_r": out["f_cons_r"],
            "secondary": out["secondary"], "cost": out["cost"], "interference": out["interference"],
            "f_rep1_groups": out["f_rep1_groups"], "rag_comparison": out["rag_comparison"],
            "qualification": out["qualification"], "final": out["final"]}


def test_look_ahead(r, models):
    """ST7 look-ahead before the TEST evaluation begins (protocol 13): the base model loaded, every checkpoint
    reloaded, N's and each checkpoint's TEST evaluation at test_ratio x t_ev, RAG's at rag_test x kappa x t_ev."""
    cp = r.contract.compute
    n_ck = sum(1 for n in models if n not in ("N", TG.RAG_NAME))
    return (r.pre["t_load"] + n_ck * r.pre["t_reload"] + (1 + n_ck) * cp.test_ratio * r.pre["t_ev"]
            + cp.rag_test_factor * cp.kappa * r.pre["t_ev"])


def checkpoint_of(r, name, run_records):
    """The committed run record's checkpoint entry of a marker name '<run>@<step>' (not N or RAG)."""
    run, _, q = name.partition("@")
    ck = [c for c in run_records[run]["checkpoints"] if c["step"] == int(q)]
    if len(ck) != 1:
        raise ProtocolStop(None, "BLOCKED", "%s: the run record has no single checkpoint of step %s" % (name, q))
    return ck[0]


def run_records_of(r, models):
    """The committed run records of the marker's checkpoints ({run: record})."""
    runs = sorted({n.partition("@")[0] for n in models if n not in ("N", TG.RAG_NAME)})
    return {run: R.committed_json(r.root, "%s/%s.json" % (RUNS_REL, run))[0] for run in runs}


def refuse_if_test_evaluated(r):
    """Read-only and without fetching, before anything that can stop with a code: a TEST result in the working tree
    or at HEAD -> TestAlreadyEvaluated; a marker without a result -> BLOCKED (begin repeats the check after
    fetching, testgate.refuse_if_marker)."""
    def present(rel):
        return (r.root / rel).exists() or TG._blob(r.root, "HEAD:%s" % rel) is not None
    if present(TG.RESULT_REL):
        raise TG.TestAlreadyEvaluated("TEST was evaluated (%s exists): no further TEST evaluation" % TG.RESULT_REL)
    if present(TG.MARKER_REL):
        raise ProtocolStop(None, "BLOCKED", "TEST evaluation was already started (%s) and no result was committed: it "
                           "counts as evaluated; report to the Owner" % TG.MARKER_REL)


def check_checkpoint_files(r, models, run_records):
    """Before the TEST marker, first and cheaply: every checkpoint the marker will name is a file at the committed run
    record's path with the run record's size (bytes), and the run record's state_sha256 is the one of
    testgate.test_models. A missing or truncated file stops TEST before it begins (BLOCKED, no stop code)."""
    for name, m in models.items():
        if name in ("N", TG.RAG_NAME):
            continue
        ck = checkpoint_of(r, name, run_records)
        p = Path(ck["path"])
        size = p.stat().st_size if p.is_file() else None
        if size != ck["bytes"] or ck["state_sha256"] != m["state_sha256"]:
            raise ProtocolStop(None, "BLOCKED", "TEST not started: checkpoint %s (%s): %s bytes on disk, %s in the run "
                               "record; state_sha256 %s in the run record, %s for the marker; report to the Owner" % (
                                   name, p, size, ck["bytes"], ck["state_sha256"], m["state_sha256"]))


def cpu_base_model(r):
    """A fresh base model (N) on the CPU, without opening the GPU clock (formal: the pinned model of
    <inputs>/qwen_model, its files checked against the frozen revision once per command; smoke: the random small
    model). For verify_checkpoint_hashes."""
    return r.load_base("cpu")


def verify_checkpoint_hashes(r, models, run_records, cpu_base):
    """Review Gate ruling on stage C, 2026-11-29, item 5 (IC-54), kept: before the TEST marker is written, on the CPU
    and with the GPU clock not open, every checkpoint of the marker's models is read from its file into a copy of
    `cpu_base` and its state_sha256 recomputed; it must equal the pushed run record's and the marker's. Otherwise the
    marker is not written, BLOCKED (no stop code; TEST not begun; V1-I32). Returns {model name: state_sha256}."""
    out = {}
    for name, m in models.items():
        if name in ("N", TG.RAG_NAME):
            continue
        ck = checkpoint_of(r, name, run_records)
        try:
            model, sha = T.reload_checkpoint(ck["path"], lambda: copy.deepcopy(cpu_base))
        except Exception as e:       # noqa: BLE001 -- unreadable: TEST does not begin
            raise ProtocolStop(None, "BLOCKED", "TEST not started (no marker written): checkpoint %s (%s) cannot be "
                               "read on the CPU: %r; report to the Owner" % (name, ck["path"], e)) from e
        del model
        gc.collect()
        if sha != ck["state_sha256"] or sha != m["state_sha256"]:
            raise ProtocolStop(None, "BLOCKED", "TEST not started (no marker written): checkpoint %s (%s): "
                               "state_sha256 %s recomputed on the CPU, %s in the pushed run record, %s for the "
                               "marker; report to the Owner" % (name, ck["path"], sha, ck["state_sha256"],
                                                                m["state_sha256"]))
        out[name] = sha
        r.log("checkpoint %s: state_sha256 recomputed on the CPU equals the pushed one" % name)
    return out


def test_load_precheck(r, data):
    """Review Gate ruling 2026-12-02, item 5 (V1-I35), kept: before the TEST marker, on the CPU (the GPU clock not
    open), for QA, D1 and D2 the largest TEST batch against DEV's (evaluate.test_load_check). A TEST value above
    1.5 x DEV's: stop, the marker is not written, BLOCKED (no stop code; TEST not begun), report to the Owner. RAG's
    longer QA inputs are not part of this check (the ruling names QA, D1, D2 of the evaluation; RAG's DEV evaluation
    at step 3 ran the same prompt construction on DEV). Returns the counts."""
    load = E.test_load_check(r.tok, data, r.contract.v1b.evaluation)
    r.log("TEST memory pre-check, largest batch as batch size x longest sequence (TEST must be <= %s x DEV): %s" % (
        E.TEST_LOAD_RATIO, "; ".join("%s DEV %d, TEST %d" % (p, x["dev"], x["test"]) for p, x in load.items())))
    over = [p for p, x in load.items() if x["over"]]
    if over:
        raise ProtocolStop(None, "BLOCKED", "TEST not started (no marker written): the largest TEST batch of %s is "
                           "above %s x DEV's (%s); report to the Owner (Review Gate ruling 2026-12-02 item 5)" % (
                               ", ".join(over), E.TEST_LOAD_RATIO,
                               "; ".join("%s DEV %d, TEST %d" % (p, load[p]["dev"], load[p]["test"]) for p in over)))
    return load


def test_evaluate(r):
    """Step 11 (formal): the TEST evaluation once, with every defense of v1b. Before the marker: the code committed,
    the continuity checks, no result or marker (read-only), the TEST authorization (testgate.authorize: no
    interpretation PENDING, fetched, the pushed selection freeze record without a stop and with a non-empty TEST
    list, the approval of test_generation, every field the evaluation reads after the marker:
    testgate.require_test_inputs), ST12 (data.verify), ST8, the same content check with the batch-1 facts
    (testgate.check_test_inputs; implementation-ruling patch part B item 1; begin_test_evaluation repeats it), the TEST
    rows, the committed records step 11 reads; the TEST memory pre-check (V1-I35); then on the CPU with the GPU clock not open: N loaded and its
    state_sha256, the marker's models (testgate.test_models: N, RAG, the TEST list's checkpoints; N's hash against the
    pushed N DEV record, IB-47), the checkpoint files and every checkpoint's state_sha256 recomputed; then the ST7
    look-ahead (ST9; the GPU clock opens), N loaded on the GPU with the CPU's state_sha256.
    testgate.begin_test_evaluation commits and pushes the marker. Then every model is evaluated once (no call fetches:
    IB-24; RAG with the RAG prompt, rag.evaluate); complete evaluations to <work>/test_evaluations, per-unit values to
    results/test_details/; test_result_content; testgate.finish_test_evaluation commits the result. Returns (status,
    actual)."""
    if not r.mode.formal:
        raise ImplementationFail("TEST is evaluated in formal mode only")
    r.code_commit = TG.code_commit(r.root)
    start_checks(r, "test-evaluate")
    refuse_if_test_evaluated(r)
    auth = TG.authorize(r.fz, r.root)
    D.verify(r.fz, r.inputs, r.data_dir)            # ST12 (after the refusals without a stop code: V1-I32)
    r.device_info = r.device_check()
    r.load_data()
    TG.check_test_inputs(r.fz, r.root, r.eval_batches["batch1"])     # refused before the marker (part B item 1)
    tdir = r.work / TEST_DIR
    data = dict(r.rows, **{n: FZ.read_jsonl(tdir / n) for n in D.TEST_FILES})
    test_load_precheck(r, data)
    recs = {}
    for name, kind in ((TG.SELECTION_REL, "selection_freeze"), (PREFLIGHT_REL, "preflight"), (TG.N_DEV_REL, "n_dev")):
        recs[kind], _ = R.committed_json(r.root, name)
    r.pre = recs["preflight"]["preflight"]["measured_seconds"]
    cpu_base = cpu_base_model(r)                    # the CPU, the GPU clock not open (ruling on stage C, item 5)
    base_sha = T.state_sha256(cpu_base)
    tip = TG.check_checkout(r.fz, r.root)
    models = TG.test_models(r.fz, r.contract, r.root, tip, recs["selection_freeze"], base_sha)
    runs = run_records_of(r, models)
    check_checkpoint_files(r, models, runs)
    verify_checkpoint_hashes(r, models, runs, cpu_base)
    del cpu_base
    gc.collect()
    full_dir = r.work / TEST_FULL_DIR
    full_dir.mkdir(parents=True, exist_ok=True)
    head = None
    try:
        r.before_run(test_look_ahead(r, models))
        base = r.base_model()
        gpu_sha = T.state_sha256(base)
        if gpu_sha != base_sha:
            raise ProtocolStop(None, "BLOCKED", "TEST not started (no marker written): N loaded on the device has "
                               "state_sha256 %s, on the CPU %s; report to the Owner" % (gpu_sha, base_sha))
        session = TG.begin_test_evaluation(r.fz, r.contract, auth, data, base_sha, r.root,
                                           batch1=r.eval_batches["batch1"])
        r.log("TEST marker committed and pushed (%s); %d models, each evaluated once" % (session.marker_commit,
                                                                                         len(models)))
        test = {"fz": r.fz, "contract": r.contract, "authorization": auth, "session": session, "repo_root": r.root}
        evals, details = {}, []
        for name, m in models.items():
            r.before_run()
            if name == TG.RAG_NAME:
                ev = RG.evaluate(base, r.tok, data, r.contract.v1b.evaluation, r.contract.rag, r.mode, r.device,
                                 split="test", test=test)
                model = base
            else:
                if name == "N":
                    model = base
                else:
                    model, sha, _ = r.reload(checkpoint_of(r, name, runs))
                    if sha != m["state_sha256"]:
                        raise ProtocolStop("ST27", "IMPLEMENTATION_FAIL", "E2: %s has state_sha256 %s after the "
                                           "reload, %s in the run record" % (name, sha, m["state_sha256"]))
                ev = E.evaluate_model(model, r.tok, data, r.fz.v1b.templates, r.contract.v1b.evaluation, r.mode,
                                      r.device, split="test", parts=tuple(m["parts"]), test=dict(test, name=name))
            (full_dir / ("%s.json" % name)).write_text(json.dumps(plain(ev), ensure_ascii=False) + "\n",
                                                       encoding="utf-8")
            details.append(write_test_detail(r, name, ev))
            evals[name] = ev
            if model is not base:
                del model
            gc.collect()
            r.log("TEST %s evaluated (%s)" % (name, ", ".join(m["parts"])))
        del base
        content = test_result_content(r.contract, r.facts, r.eval_batches, evals, recs["selection_freeze"])
        units = {n: {"file": r.rel(p), "sha256": FZ.file_sha256(p), "parts": models[n]["parts"]}
                 for n, p in zip(evals, details)}
        result = R.result_record(r.fz, r.mode, "test_evaluation_result", plain(dict(content, units=units,
                                                                                    models=models)))
        head = TG.finish_test_evaluation(r.fz, session, result, r.root, details=[r.rel(p) for p in details])
        r.log("TEST result committed and pushed (%s); final status %s" % (head, content["final"]["final_status"]))
    finally:
        r.close_clock()
    return content["final"]["final_status"], {"final": content["final"], "result_commit": head,
                                              "interpretation": {"words": content["final"].get("words")}}


def test_generate_command(r, out, stop_record):
    return [sys.executable, "-m", "metrix_e2b.test_data", "--inputs", str(r.inputs), "--data", str(r.data_dir),
            "--out", str(out), "--stop-record", str(stop_record)]


def subprocess_env():
    env = dict(os.environ)
    src = str(Path(__file__).resolve().parents[1])
    env["PYTHONPATH"] = src + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    return env


TEST_GENERATE_STEP, TEST_EVALUATE_STEP = 10, 11       # protocol 12 TEST steps 10 and 11 (the stop step, V1-I33)


def run_test_generate(r):
    """Step 10 (formal, after the Owner's approval of test_generation is pushed): test_data.main as a subprocess
    with --out <work>/test and --stop-record <work>/test_generate_stop_<start>.json; its output passes through.
    When the generator stopped with a stop code (it wrote the stop file: ST10 -- the v1b regeneration, a D1 TEST
    domain with fewer than 60 kept windows, D2 TEST short, a v1b row in 125-199 --, ST12), the experiment record of
    steps 10-12 is written and committed with the stop's status and the per-domain exclusions (TEST not evaluated;
    IC-50, V1-I32, E2-I7; record_test_generate_stop). A refusal without a stop code leaves the log only. Returns the
    generator's exit code."""
    if not r.mode.formal:
        raise ImplementationFail("TEST is generated in formal mode only")
    r.code_commit = TG.code_commit(r.root)
    start_checks(r, "test-generate")
    stop_file = r.work / ("test_generate_stop_%s.json" % r.started)
    cmd = test_generate_command(r, r.work / TEST_DIR, stop_file)
    r.log("running %s" % " ".join(cmd))
    rc = subprocess.run(cmd, cwd=str(r.root), check=False, env=subprocess_env()).returncode
    if stop_file.exists():
        record_test_generate_stop(r, json.loads(stop_file.read_text(encoding="utf-8")))
    return rc


def st10_stop_record_written(r):
    """E2-I7 (a): whether the generator wrote the st10 record of the D1 TEST stop (only the stop and the per-domain
    values: its keys are exactly "stop" and "d1_test") into r.out_root."""
    p = r.out_root / TG.ST10_RECORD_REL
    try:
        rec = json.loads(p.read_text(encoding="utf-8")) if p.is_file() else None
    except ValueError:
        return False
    return isinstance(rec, dict) and sorted(rec) == ["d1_test", "stop"]


def record_test_generate_stop(r, s):
    """The experiment record of steps 10-12 after the generator's stop file `s` (run_test_generate): the stop with its
    status, step 10 and the per-domain exclusions (d1_test); TEST not evaluated. "records_written" names the st10
    record of the D1 TEST stop when the generator wrote it (E2-I7 (a); the termination check then requires it)."""
    stop = {"code": s["code"], "status": s["status"], "message": s["message"], "step": TEST_GENERATE_STEP,
            "d1_test": s.get("d1_test")}
    present = sorted(n for n in TG.TEST_FILES if (r.work / TEST_DIR / n).exists())
    written = [TG.ST10_RECORD_REL] if s.get("d1_test") and st10_stop_record_written(r) else []
    r.log("STOP at step 10 (stop %s; TEST not evaluated): %s" % (s["code"], s["message"]))
    final_record(r, "steps10-12", s["status"], {"stopped": s["message"], "test_begun": False,
                                                "test_files_present": present, "records_written": written,
                                                "d1_test": s.get("d1_test")},
                 "report to the Owner (stop %s at step 10; TEST is not evaluated)" % s["code"], stop)


def run_test_evaluate(r):
    """The command test-evaluate (V1-I32, kept). TEST counts as begun by this process when the marker file was absent
    when the command started and is present in the working tree now. Before that: a refusal without a stop code
    writes nothing (the Owner reads the log); a crash writes nothing and is raised; a protocol stop with a code (ST7
    look-ahead, ST8, ST9, ST10, ST12 of the inputs or the data directory) writes the experiment record of steps 10-12
    with the stop's status (TEST not begun). Once TEST counts as begun, the experiment record (the stop's status;
    BLOCKED for a crash or a stop without a status) is written whatever happens, and a crash is raised again. The stop
    names step 11 (V1-I33). TestAlreadyEvaluated writes nothing. Returns (completed without a stop, status)."""
    status, stop, crash = None, None, None
    marker_before = (r.root / TG.MARKER_REL).exists()
    try:
        status, actual = test_evaluate(r)
        nxt = "run_e2b.py termination-check; the data-auditor's termination check (protocol 14); then the Owner " \
              "may terminate the machine"
    except TG.TestAlreadyEvaluated:
        raise
    except BaseException as e:       # noqa: BLE001 -- after the marker every stop or crash is recorded, then raised
        began = not marker_before and (r.root / TG.MARKER_REL).exists()
        code = getattr(e, "stop", None)
        if not began:
            if not isinstance(e, ProtocolStop):
                raise
            if code is None:
                r.log("TEST evaluation refused before it began (nothing evaluated): %s" % e)
                return False, e.status
        crash = None if isinstance(e, ProtocolStop) else e
        status = getattr(e, "status", None) or "BLOCKED"
        stop = {"code": code, "status": status, "message": str(e), "step": TEST_EVALUATE_STEP}
        if began:
            actual, nxt = ({"stopped": str(e), "test_begun": True, "records_written": []},
                           "report to the Owner (TEST counts as evaluated)")
            r.log("STOP after the TEST marker (TEST counts as evaluated): %s" % e)
        else:
            actual, nxt = ({"stopped": str(e), "test_begun": False, "records_written": []},
                           "report to the Owner (stop %s; TEST not begun)" % code)
            r.log("STOP before the TEST marker (stop %s; TEST not begun, nothing evaluated): %s" % (code, e))
    final_record(r, "steps10-12", status, actual, nxt, stop)
    if crash is not None:
        raise crash
    return stop is None, status


# --------------------------------------------------------------------------------------------------- smoke

def init_smoke_repo(r):
    """The throw-away repository of the smoke records: branch of the frozen files, remote 'origin' a local bare
    repository whose path ends in leotree2020/OpenMythos.git (testgate.check_checkout compares the repository name);
    the first commit holds the five frozen files, PROTOCOL_FROZEN and the two .gitignore files (GITIGNORES; bytes of
    this checkout) and a label file. A second call on the same Run (the gpu-trial step of the smoke command) reuses
    the repository."""
    repo, remote = r.out_root, r.work / SMOKE_REMOTE_DIR / "leotree2020" / "OpenMythos.git"
    if r.smoke_repo_ready:
        return repo, remote
    if repo.exists() or remote.exists():
        raise ImplementationFail("the smoke --work %s already holds a smoke repository: use a fresh --work" % r.work)
    remote.parent.mkdir(parents=True)

    def git(*args, cwd=repo):
        subprocess.run(["git", "-C", str(cwd), *SMOKE_GIT, *args], check=True, capture_output=True)

    subprocess.run(["git", "init", "-q", "--bare", "-b", r.fz.branch, str(remote)], check=True, capture_output=True)
    repo.mkdir(parents=True)
    git("init", "-q", "-b", r.fz.branch)
    for k, v in (("user.name", "metrix-smoke"), ("user.email", "metrix-smoke@invalid"), ("commit.gpgsign", "false")):
        git("config", k, v)
    git("remote", "add", "origin", str(remote))
    for rel in FE.FROZEN_FILES + (FE.PROTOCOL_FROZEN_REL,) + GITIGNORES:
        (repo / rel).parent.mkdir(parents=True, exist_ok=True)
        (repo / rel).write_bytes((r.root / rel).read_bytes())
    (repo / FE.E2_REL / LABEL_FILE).write_text("%s\nthe CPU smoke test of METRIX E2B (run_e2b.py, %s)\n" % (
        M.SMOKE_LABEL, r.started), encoding="utf-8")
    git("add", ".")
    git("commit", "-q", "-m", "SMOKE (not a result): frozen files")
    git("push", "-q", "origin", "HEAD:refs/heads/%s" % r.fz.branch)
    r.smoke_repo_ready = True
    return repo, remote


# The refusals of a TEST command that the smoke test accepts (smoke_refusals): the message of a refusal of the code
# state (testgate.code_commit), of a TEST path (testgate._refuse, _blocked) or of an approval (errors.ApprovalRefused);
# and the exception classes a refusal is raised with. Anything else -- a crash (ImportError, NameError, ...) or an
# unknown reason -- is not a refusal.
REFUSAL_REASONS = (re.compile(r"IMPLEMENTATION_FAIL: uncommitted changes in the code \("),
                   re.compile(r"IMPLEMENTATION_FAIL: TEST path refused: .+"),
                   re.compile(r"BLOCKED: TEST path refused: .+"),
                   re.compile(r"BLOCKED: approval refused \(protocol 16; .+"))
REFUSAL_CLASSES = ("ImplementationFail", "ProtocolStop", "ApprovalRefused")


def raised_class(stderr):
    """The class name of the last exception a traceback in `stderr` shows, or None when there is no traceback."""
    i = stderr.rfind("Traceback (most recent call last):")
    if i < 0:
        return None
    for line in stderr[i:].splitlines()[1:]:
        if line and not line[0].isspace():
            return line.split(":", 1)[0].rsplit(".", 1)[-1]
    return "?"


def refusal_reason(returncode, stdout, stderr):
    """The refusal a TEST command's output states: (refused, reason). Refused: exit non-zero, the last line
    'RESULT: FAIL', no exception other than REFUSAL_CLASSES, and one of REFUSAL_REASONS in the output (the first
    one found is the reason)."""
    cls = raised_class(stderr)
    text = stdout + "\n" + stderr
    found = [m.group(0) for m in (p.search(text) for p in REFUSAL_REASONS) if m]
    reason = found[0][:400] if found else None
    refused = (returncode != 0 and stdout.rstrip().endswith("RESULT: FAIL") and reason is not None
               and (cls is None or cls in REFUSAL_CLASSES))
    return refused, {"reason": reason, "exception": cls}


def smoke_refusals(r):
    """Steps 10-11 in the smoke test (only the refusals): (1) the TEST generator, run as test-generate runs it (--out
    and --stop-record), refuses (refusal_reason: a known refusal, not a crash; neither --out nor the stop file
    created); (2) the TEST authorization of this
    repository refuses; (3) evaluate_model(split="test") and (4) rag.evaluate(split="test") refuse in smoke mode; (5)
    the command test-evaluate refuses on this host (refusal_reason) and writes nothing into the repository's results
    directory; nowhere under <work> is a TEST file. The reason of each refusal is recorded: on uncommitted code the two
    commands refuse at testgate.code_commit, before the TEST authorization; with the code committed, at the TEST
    authorization (the PENDING interpretations, then the missing records and approvals). Raises ImplementationFail
    when one of them does not refuse."""
    out = {}
    before = TG._git(r.root, "status", "--porcelain", "--untracked-files=all", "--", RES).stdout
    gen_out, gen_stop = r.work / "step10_refused_out", r.work / "step10_refused_stop.json"
    cmd = test_generate_command(r, gen_out, gen_stop)
    p = subprocess.run(cmd, cwd=str(r.root), capture_output=True, text=True, check=False, env=subprocess_env())
    refused, why = refusal_reason(p.returncode, p.stdout, p.stderr)
    out["test_generator"] = dict(why, command=cmd, returncode=p.returncode, stdout=p.stdout,
                                 stderr=p.stderr[-4000:], out_exists=gen_out.exists(),
                                 stop_record_exists=gen_stop.exists(),
                                 refused=refused and not gen_out.exists() and not gen_stop.exists())
    try:
        TG.authorize(r.fz, r.root)
        out["authorization"] = {"refused": False}
    except (ProtocolStop, ImplementationFail) as e:
        out["authorization"] = {"refused": True, "reason": str(e)}
    model = r.base_model()
    try:
        E.evaluate_model(model, r.tok, r.rows, r.fz.v1b.templates, r.contract.v1b.evaluation, r.mode, r.device,
                         split="test", parts=("qa",))
        out["evaluate_test"] = {"refused": False}
    except ImplementationFail as e:
        out["evaluate_test"] = {"refused": True, "reason": str(e)}
    try:
        RG.evaluate(model, r.tok, r.rows, r.contract.v1b.evaluation, r.contract.rag, r.mode, r.device, split="test")
        out["rag_evaluate_test"] = {"refused": False}
    except ImplementationFail as e:
        out["rag_evaluate_test"] = {"refused": True, "reason": str(e)}
    del model
    ev_work = r.work / "step11_refused_work"
    cmd = [sys.executable, str(r.root / FE.E2_REL / "run_e2b.py"), "test-evaluate", "--inputs", str(r.inputs),
           "--work", str(ev_work)]
    p = subprocess.run(cmd, cwd=str(r.root), capture_output=True, text=True, check=False, env=subprocess_env())
    after = TG._git(r.root, "status", "--porcelain", "--untracked-files=all", "--", RES).stdout
    refused, why = refusal_reason(p.returncode, p.stdout, p.stderr)
    out["test_evaluate_command"] = dict(why, command=cmd, returncode=p.returncode, stdout=p.stdout[-4000:],
                                        stderr=p.stderr[-4000:], results_status_before=before,
                                        results_status_after=after,
                                        refused=refused and before == after and not (r.root / TG.MARKER_REL).exists())
    test_files = sorted(str(x) for n in D.TEST_FILES for x in r.work.rglob(n))
    out["test_files_under_work"] = test_files
    for k, v in out.items():
        if isinstance(v, dict) and not v.get("refused"):
            raise ImplementationFail("smoke: %s did not refuse: %r" % (k, v))
    if test_files:
        raise ImplementationFail("smoke: TEST files under %s: %s" % (r.work, test_files))
    return out


def smoke_run_summary(r):
    return {n: {"stage": e["stage"], "arm": e["arm"], "seed": e["seed"], "outcome": e["outcome"],
                "status": e["status"], "steps": e["steps"],
                "end": None if e.get("end") is None else {k: e["end"].get(k) for k in ("step", "state_sha256")}}
            for n, e in r.runs.items()}


def run_smoke(r, synthetic):
    """The command smoke (module docstring): segment T (the GPU trial on the CPU with the smoke model), segments 1-8
    with the designed check values (E2-I1), the experiment record of steps 1-9, the TEST commands as refusals, the
    synthetic TEST stage (an excluded D1 TEST window), the experiment record of steps 10-12 and the termination
    self-check. Returns (completed without a stop and the self-check PASS, status)."""
    from . import termination as TM
    stop, status, crash, report = None, "NOT_TESTED", None, {}
    init_smoke_repo(r)
    r.code_commit = TG._git(r.root, "rev-parse", "HEAD").stdout.strip()
    if r.designed is None:
        r.designed = synthetic.Designed()
    try:
        r.device_info = r.device_check()
        report["gpu_trial"] = run_gpu_trial(r)["decision"]
        segments_1_to_8(r)
        final_record(r, "steps1-9", "NOT_TESTED", actual_of(r), "the smoke test continues with steps 10-11")
        report["refusals"] = smoke_refusals(r)
        report["synthetic_test_stage"] = [r.rel(p) for p in synthetic.test_stage(r, sys.modules[__name__])]
        final_record(r, "steps10-12", "NOT_TESTED", dict(actual_of(r), smoke_refusals=report["refusals"]),
                     "the termination drill (data-auditor) on the smoke repository")
        report["termination_self_check"] = TM.check(r.fz, r.out_root)
    except ProtocolStop as e:
        status, stop = e.status or "NOT_TESTED", stop_dict(e)
        r.log("STOP: %s" % e)
        if e.stop in FREEZE_STOPS:
            try:
                final_record(r, "steps1-9", status, actual_of(r), "the termination check (PASS_EARLY_STOP)",
                             dict(stop, step=getattr(e, "stop_step", r.current_step)))
                report["termination_self_check"] = TM.check(r.fz, r.out_root)
            except Exception as e2:  # noqa: BLE001 -- recorded in the smoke report
                report["early_stop_record_error"] = repr(e2)
    except Exception as e:           # noqa: BLE001 -- the smoke report is written, then the crash is raised
        crash, stop = e, {"code": None, "status": None, "message": "crash: %r" % (e,)}
    rep = {"kind": "smoke_report", "label": M.SMOKE_LABEL, "note": M.SMOKE_GATE_NOTE, "mode": r.mode.name,
           "device_note": M.SMOKE_DEVICE_NOTE, "small_model": r.smoke_model_record,
           "eval_units": r.mode.eval_units, "input_skip": list(r.skip), "stop": stop,
           "designed_check_values": synthetic.DESIGNED_NOTE,
           "steps": {str(k): {x: v.get(x) for x in ("seconds", "peak_memory_bytes", "peak_memory_kind")}
                     for k, v in r.steps.items()},
           "segments": r.segments, "runs": smoke_run_summary(r), "not_run": sorted(r.not_run),
           "arm_early_end": r.early_end, "forgetting": r.forgetting,
           "smoke_recorded_stops": r.smoke_stops, "code_commit": r.code_commit,
           "code_dirty": bool(TG._git(r.root, "status", "--porcelain", "--", *TG.CODE_PATHS).stdout.strip()),
           "repository": str(r.out_root), "remote": str(r.work / SMOKE_REMOTE_DIR / "leotree2020" / "OpenMythos.git"),
           **report}
    path = r.out_root / FE.E2_REL / "smoke" / "smoke_report.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(plain(rep), ensure_ascii=False, indent=1, sort_keys=True, default=str) + "\n",
                    encoding="utf-8")
    try:
        r.commit([path] + [x for x in r.uncommitted], "smoke report", "the smoke report")
    except ProtocolStop as e:
        r.log("the smoke report was not committed: %s" % e)
    if crash is not None:
        raise crash
    ok = stop is None and report.get("termination_self_check", {}).get("result") == "PASS"
    return ok, status
