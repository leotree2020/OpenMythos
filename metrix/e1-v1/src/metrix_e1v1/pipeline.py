"""Orchestration of METRIX E1-V1: protocol v1 section 10, steps 1-13, run by metrix/e1-v1/run_v1.py.

Implementation Task Order V1.0 sections 4 (run_v1.py: formal / smoke / test-generate / test-evaluate /
termination-check), 7 (CPU smoke test), 8 (RUNBOOK_A100_V1.md gives the command sequence), 11 (acceptance); protocol
v1 sections 10 (the steps; every step's record committed and pushed before the next step), 6.4-6.8 (iso points and the
selection freeze record), 7.5-7.6 (Gate D, margin), 9 (Gate 0, Gate M, final status), 12 (compute, ST7, ST11), 13
(stops), 14 (records, reported values, the termination check), 16 (approvals). Review Gate ruling on stage B,
2026-11-29 (tasks/IMPL_C_OWNER_MESSAGE.md): item 3 (IB-24: between the TEST marker and the TEST result nothing
fetches), item 7 (IB-55: ST3 stops all further training), item 8 (IB-47: N's hash in the TEST marker is the one of
the pushed N DEV record). The structure follows metrix/e1-pilot/src/metrix_e1/pilot.py (PROVENANCE.md: new module).

Commands (run_v1.py; every command prints RESULT: PASS / RESULT: FAIL, exit 0 only on PASS):
  formal          steps 1-9 on the A100 (protocol section 10): every step's record is written to the repository's
                  results directory and committed and pushed (testgate.commit_paths: the checkout at the remote
                  branch's latest commit); each training run's record right after the run; then the experiment
                  record of steps 1-9 (protocol 14: the first of two). Stops at step 9: the Owner's approvals of TEST
                  generation and evaluation follow (protocol 9.5, 16). Before step 1: the code is committed, the
                  Owner's approval of the GPU rental (approvals event gpu_rental) is pushed, no plan_change approval
                  is pushed (the frozen plan is the only one this code runs; a plan change needs a new protocol
                  version, protocol 12), the device check (ST8). No smoke reduction exists for this command.
  smoke           steps 1-9 on the CPU (Task Order section 7) with a random small model of the protocol's class
                  (models.smoke_config: the pinned config.json, fewer layers and a smaller width; no weight file),
                  STEPS optimizer steps per pass and EVAL_UNITS units per evaluation part; the records go to a
                  throw-away git repository <work>/smoke_repo whose remote is a local bare repository (the formal
                  commit and push code runs against it; V1-I18: the MARGIN_RECORD of the smoke test is a smoke record
                  in a throw-away repository); then steps 10-11 only as refusals (the TEST generator and the TEST
                  evaluation refuse; no TEST content exists anywhere); then the synthetic part (synthetic.py): the
                  TEST-stage records of the smoke tree from synthetic per-unit values (no TEST data) and a designed
                  run of protocol 6.4-6.8 and 9.3-9.4; then the second experiment record, the termination
                  self-check of the smoke tree and the smoke report. Every output carries SMOKE_LABEL; every Gate
                  status is NOT_TESTED; the stops that read result values or timings (SMOKE_RECORDED_STOPS) are
                  recorded as "would stop" and the run continues.
  test-generate   step 10, on the Owner's pushed approval: python -m metrix_e1v1.test_data as a subprocess (--out
                  <work>/test), which commits the ST10 record; the data-auditor's TEST counts follow outside this
                  command (audit/st10_test_counts.json). A stop with a code of the generator (ST10: too few TEST
                  units; ST12 of the frozen files, the inputs or the data directory) is written to a stop file in
                  <work> and this command writes and commits the
                  experiment record of steps 10-12 (Review Gate ruling on stage C, 2026-11-29, item 3, IC-50).
  test-evaluate   step 11: before the marker, the largest batch of each TEST part (QA, D1, D2) against DEV's
                  (test_load_precheck; Review Gate ruling 2026-12-02, item 5), every checkpoint of the marker read on
                  the CPU with the GPU clock not open and its state_sha256 recomputed (verify_checkpoint_hashes;
                  ruling on stage C, item 5); TEST
                  evaluated once (testgate.begin_test_evaluation, every model of the marker through
                  evaluate.evaluate_model(split="test"), the computations of step 11, testgate.finish_test_evaluation
                  with the per-unit TEST details), then step 12's second experiment record.
  termination-check  step 13, the Executor's self-check (termination.check: PASS, or PASS_EARLY_STOP when the run
                  ended before step 12 because of a stop, V1-I33); the data-auditor's check in a fresh clone follows
                  (RUNBOOK_A100_V1.md).

Directories. <work> (outside the repository; refused inside it) holds the data files, the checkpoints, the preflight
checkpoint, the device ledger and the GPU clock (formal), the TEST files and the complete TEST evaluations (formal;
outside the repository: no TEST content is committed). Formal records go to the repository's results directory; smoke
records to <work>/smoke_repo/metrix/e1-v1/results, which record.write_record refuses to be the formal one.

Continuity (start_checks). One formal E1-V1 is one sequence of commands on one machine with one --work: once a formal
step record is committed, formal refuses to run again (a restart is the Owner's decision, RUNBOOK_A100_V1.md), and
test-generate / test-evaluate refuse a --work without the device ledger (ST9 and ST7 read it). The records of an
aborted run are moved from results/ to aborted/<run>/ (Review Gate ruling 2026-12-02, item 1: the first formal run,
aborted/run_20261202T062544Z/); a rerun then starts at step 1 with a new machine and a new --work. No code reads
aborted/: every check reads results/ (and audit/, the data-auditor's termination check).
"""
import copy
import dataclasses
import gc
import json
import os
import re
import subprocess
import sys
import time
from fractions import Fraction
from pathlib import Path

import torch

from . import approvals as AP
from . import compute as CP
from . import contract as C
from . import data as D
from . import evaluate as E
from . import frozen as FZ
from . import gate as G
from . import gate_d as GD
from . import iso as ISO
from . import leakage as LK
from . import mode as M
from . import models as MD
from . import record as R
from . import stats as S
from . import stops as STP
from . import testgate as TG
from . import train as T
from .errors import ImplementationFail, ProtocolStop

DATA_DIR, CHECKPOINT_DIR, PREFLIGHT_DIR, TEST_DIR = "data", "checkpoints", "preflight", "test"
TEST_FULL_DIR = "test_evaluations"              # formal: the complete TEST evaluations, outside the repository
SMOKE_REPO_DIR, SMOKE_REMOTE_DIR = "smoke_repo", "smoke_remote"
DEVICE_LEDGER, GPU_CLOCK = "device_ledger.json", "gpu_clock.json"
LABEL_FILE = "LABEL.txt"
SMOKE_RECORDED_STOPS = ("ST2", "ST3", "ST4", "ST5", "ST11", "ST18")    # read result values, timings or this disk
RES = R.RESULTS_REL
STEP1_REL = RES + "/step1_record.json"
PREFLIGHT_REL = RES + "/preflight_record.json"
MARGIN_REL = RES + "/margin_record.json"
TEST_DETAILS = "test_details"
# The ignore rules of this repository, copied into the smoke repository so that its commits meet the same rules as the
# formal ones (the root .gitignore ignores every directory named "runs"; metrix/e1-v1/.gitignore re-includes
# results/runs/: data-auditor round 1 of the first work commit of stage C, F-1).
GITIGNORES = (".gitignore", FZ.V1_REL + "/.gitignore")
SMOKE_GIT = ["-c", "user.name=metrix-smoke", "-c", "user.email=metrix-smoke@invalid", "-c", "commit.gpgsign=false"]

# Per-unit fields of the committed results (protocol 14: every per-unit value; no question, window or item text, no
# token ids). D2 rows carry the index (0-3) of the correct option on DEV and on TEST (Review Gate ruling on stage C,
# 2026-11-29, item 2; V1-I30): D2 correctness is recomputed from the 4 letter scores and that index; on TEST it is
# written to results/test_details/ only after the TEST evaluation (write_test_detail, after each model's evaluation).
QA_KEYS = ("fact_id", "template_id", "answer_index", "scores", "K", "correct", "prediction", "top2_gap")
D1_KEYS = ("domain", "doc_id", "n_w", "nll")
D2_KEYS = {"dev": ("item", "answer_index", "scores", "correct", "prediction", "top2_gap"),
           "test": ("item", "answer_index", "scores", "correct", "prediction", "top2_gap")}
EM_KEYS = ("fact_id", "template_id", "em")


# --------------------------------------------------------------------------------------------------- helpers

def plain(obj):
    """JSON-ready copy: exact fractions as their exact string ('7/8'; protocol 14: fractions are compared exactly),
    tuples and sets as lists, dataclasses as dicts, paths as strings."""
    if isinstance(obj, Fraction):
        return str(obj)
    if isinstance(obj, dict):
        return {str(k): plain(v) for k, v in obj.items()}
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


def load_rows(data_dir):
    """The parsed non-TEST data files {file name: rows}; candidates.json as its object."""
    d = Path(data_dir)
    out = {}
    for name in D.DATA_FILES:
        raw = (d / name).read_bytes()
        out[name] = json.loads(raw) if name.endswith(".json") else FZ.parse_jsonl(raw)
    return out


def unit_rows(ev, split="dev"):
    """The per-unit values of one evaluation for the committed records: per question the candidate scores and the
    judgement, per fact Score (exact), CB, EM, AllCorrect, per D1 window n_w and NLL, per D2 item the 4 letter
    scores and the judgement."""
    out = {}
    for part in ("qa", "cb", "s_mapping_qa", "s_mapping_cb"):
        if part in ev:
            out[part] = [{k: r[k] for k in QA_KEYS} for r in ev[part]]
    if "d1" in ev:
        out["d1"] = [{k: r[k] for k in D1_KEYS} for r in ev["d1"]]
    if "d2" in ev:
        out["d2"] = [{k: r[k] for k in D2_KEYS[split]} for r in ev["d2"]]
    if "em" in ev:
        out["em"] = [{k: r[k] for k in EM_KEYS} for r in ev["em"]]
        out["scores_em"] = S.fact_scores(ev["em"], key="em")
    if "qa" in ev:
        out["scores"] = S.fact_scores(ev["qa"])
        out["all_correct"] = S.all_correct(ev["qa"])
    if "cb" in ev:
        out["scores_cb"] = S.fact_scores(ev["cb"])
    return out


def eval_summary(contract, facts, ev, n=None, split="DEV"):
    """Protocol 5 and 7.1 for one evaluation: Acq (= Acc learned) and the accuracies per group, Acc_CB, FPR,
    AllCorrect, EM, S's own mapping; relative to N (`n` = (N's evaluation, N's fact summary)) Spill and every damage
    metric (D1 dNLL, PPL_degradation%, Acc_D2, D2); for N itself (`n` None) the D1 levels and Acc_D2. Exact fractions
    stay fractions. Returns (summary, stats.fact_summary)."""
    st, cev = contract.statistics, contract.evaluation
    fs = S.fact_summary(ev["qa"], ev.get("cb"), facts, st.strata, split)
    out = {k: v for k, v in fs.items() if k.startswith("acc") or k in ("fpr", "all_correct_learned")}
    out["acq"] = fs["acc_learned"]
    grp = S.groups(facts, st.strata)
    if "em" in ev:
        em = S.fact_scores(ev["em"], key="em")
        out["em_learned"], out["em_unread"] = S.acc(em, grp["learned"]), S.acc(em, grp["unread"])
    if "s_mapping_qa" in ev:
        # B20: S on its own permuted mapping (report only); in the smoke test's reduced fact set a permuted answer
        # may lie outside the set, so the set can be empty (None)
        sq, sc = S.fact_scores(ev["s_mapping_qa"]), S.fact_scores(ev["s_mapping_cb"])
        out["s_own_mapping"] = {"acc_qa_learned": S.acc(sq, sorted(sq)) if sq else None,
                                "acc_cb": S.acc(sc, sorted(sc)) if sc else None, "facts": len(sq)}
    if n is not None:
        out["spill"] = fs["acc_unread"] - n[1]["acc_unread"]
    if "d1" in ev and "d2" in ev:
        doms = [r["domain"] for r in ev["d1"]]
        c = S.item_correct(ev["d2"])
        acc_d2 = Fraction(sum(c), len(c))
        if n is None:
            nll = S.window_nll(ev["d1"])
            out["levels"] = {m: S.d1_statistic(nll, doms, S.metric_domains(m, cev)) for m in S.d1_metrics(cev)}
            out["acc_d2"] = acc_d2
        else:
            d, e = S.window_damage(ev["d1"], n[0]["d1"]), S.item_damage(ev["d2"], n[0]["d2"])
            out["damage"] = S.damage_summary(d, e, doms, float(acc_d2), cev)
    return out, fs


# --------------------------------------------------------------------------------------------------- the run

class Run:
    """State of one command: frozen files, contract, mode, directories, tokenizer, data, the evaluations kept in
    memory, device bookkeeping, the repository the records are committed to."""

    def __init__(self, mode, inputs, work, device, repo_root=None, log=None):
        self.mode = mode
        self.device = device
        self.log = log or (lambda msg: print("[%s] %s" % (utc(), msg), flush=True))
        self.root = Path(repo_root).resolve() if repo_root is not None else FZ.default_repo_root().resolve()
        self.inputs = Path(inputs).resolve()
        self.work = Path(work).resolve()
        if not outside(self.work, self.root):
            raise ImplementationFail("--work %s is inside the repository %s (data, checkpoints and TEST files are "
                                     "never committed)" % (self.work, self.root))
        self.data_dir, self.ckpt_dir = self.work / DATA_DIR, self.work / CHECKPOINT_DIR
        self.fz = FZ.load(self.root)                    # ST12 (2): PROTOCOL_FROZEN and the five frozen files
        self.contract = C.load(self.fz)
        self.plan = T.check_plan_count(T.run_plan(self.contract), self.fz)
        self.determinism = CP.set_determinism(self.contract)     # protocol 0; before CUDA is initialised
        self.out_root = self.root if mode.formal else self.work / SMOKE_REPO_DIR
        self.started = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
        self.ledger = CP.DeviceLedger(self.work / DEVICE_LEDGER) if mode.formal else None
        self.clock = CP.GpuClock(self.work / GPU_CLOCK) if mode.formal else None
        self.clock_opened = False
        self.device_name, self.device_info, self.model_files, self.smoke_model_record = None, None, None, None
        self.rows = self.eval_rows = self.tok = None
        self.n_ev = self.n_fs = self.n_sha = None
        self.pre = None                                 # preflight timings (ST7 look-ahead)
        self.margin = None                              # stops.MarginGuard after step 5
        self.runs = {}                                  # run name -> {"spec", "result", "points": [dose point dicts]}
        self.leakage = None
        self.records = {}                               # record file name -> written path
        self.steps = {}
        self.smoke_stops = []
        self.written, self.uncommitted = [], []
        self.code_commit = None
        self.step1_started = False
        self.current_step = None                        # the step in progress (the stop step of a stop; V1-I33)
        self.approvals = {}

    # -- output
    @property
    def res_dir(self):
        return self.out_root / RES

    def label_dir(self, d):
        """Smoke: the LABEL.txt of a directory whose files cannot carry the label inside (data, checkpoints)."""
        d.mkdir(parents=True, exist_ok=True)
        if self.mode.smoke:
            (d / LABEL_FILE).write_text(M.SMOKE_LABEL + "\n", encoding="utf-8")

    def write(self, name, kind, fields):
        """A result record (record.result_record: every field reported_values requires for its file) under the
        records directory; the formal results directory refuses smoke records and a formal record goes nowhere
        else (record.write_record)."""
        rec = R.result_record(self.fz, self.mode, kind, plain(fields))
        path = R.write_record(rec, self.res_dir / name, self.root)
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
        prefix = "metrix: E1-V1 %s" % ("formal" if self.mode.formal else "SMOKE (not a result)")
        head = TG.commit_paths(self.fz, self.out_root, changed, "%s %s" % (prefix, message), what) if changed else None
        for x in paths:
            if x in self.uncommitted:
                self.uncommitted.remove(x)
        self.log("%s: %s" % (what, "committed and pushed %s" % head if head else "equal to HEAD, nothing to commit"))
        return head

    def precommit(self, what):
        TG.check_commit_preconditions(self.fz, self.out_root, what)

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
        """ST12 before every step: PROTOCOL_FROZEN and the five frozen files (frozen.load), from step 2 on also the
        inputs and the whole data directory (data.verify); ST13: no TEST file in the data or TEST directory before
        the selection freeze record is committed and pushed; the commit and push preconditions."""
        self.current_step = k
        self.fz = FZ.load(self.root)
        if k > 1:
            D.verify(self.fz, self.inputs, self.data_dir)
        self.st13_scan()
        self.precommit("the step %d record" % k)
        self.step1_started = True
        if torch.device(self.device).type == "cuda":
            torch.cuda.reset_peak_memory_stats()
        self.steps[k] = {"step": k, "started_utc": utc(), "t0": time.perf_counter()}
        self.log("step %d: ST12 passed" % k)

    def st13_scan(self):
        """ST13 by detection: a TEST file in the data directory or under <work>/test while no selection freeze
        record is committed (protocol 13: TEST generated or read before it is committed and pushed)."""
        present = sorted(str(p) for d in (self.data_dir, self.work / TEST_DIR) if d.is_dir()
                         for n in D.TEST_FILES for p in d.rglob(n))
        frozen_rec = TG._blob(self.out_root, "HEAD:%s" % TG.SELECTION_REL) is not None
        STP.st13(self.fz, self.contract, bool(present) and not frozen_rec)

    def step_info(self, k):
        st = self.steps[k]
        st["seconds"] = time.perf_counter() - st.pop("t0")
        st["peak_memory_bytes"] = max(CP.peak_memory_bytes(self.device), st.pop("peak_before_reset", 0))
        st["peak_memory_kind"] = ("CUDA max_memory_allocated of the step" if torch.device(self.device).type == "cuda"
                                  else "peak resident set size of the process so far (CPU)")
        return dict(st)

    def reset_peaks(self):
        """Reset the CUDA peak memory counters within the current step (the preflight's per-method windows, Review
        Gate ruling 2026-12-02 item 4); the step's peak so far is kept for step_info."""
        st = self.steps[self.current_step]
        st["peak_before_reset"] = max(st.get("peak_before_reset", 0), CP.peak_memory_bytes(self.device))
        CP.reset_memory_peaks(self.device)

    # -- device and GPU time (ST7, ST8, ST9)
    def device_check(self):
        info = CP.check_device(self.fz, self.contract, self.mode)
        if self.mode.formal:
            self.device_name = info["name"]
        return info

    def first_load(self):
        """Right before the first model load of this command (formal): the device name recorded at the first load of
        the E1-V1 (ST9) and a GPU clock segment opened (a segment left open by a process that died is closed first,
        counted up to now)."""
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

    def run_seconds(self, spec):
        """ST7 look-ahead of a training run from the preflight timings (0 before the preflight): the base model
        loaded, the run's steps at the preflight's per-step time of its code path (S, Y, Z0, P+: F's), its DEV
        evaluations and the saves that 6.7 always makes."""
        if self.pre is None:
            return 0.0
        m = self.contract.methods[spec.method]
        t = self.pre["t_%s" % spec.method] if spec.method in T.CURVES else self.pre["t_F"]
        evals = len(T.dose_points(spec.method, self.contract))
        saves = 1 if (not m.curve or spec.method == "F") else 0
        return (self.pre["t_load"] + m.passes * self.contract.training.steps_per_pass * t + evals * self.pre["t_ev"]
                + saves * self.pre["t_save"])

    def eval_seconds(self, reload=False):
        if self.pre is None:
            return 0.0
        return self.pre["t_ev"] + (self.pre["t_reload"] if reload else 0.0)

    def disk_check(self, path):
        """ST18 before a checkpoint save (smoke: recorded as 'would stop')."""
        self.stop_check(CP.check_disk, self.fz, self.contract, path)

    # -- models
    def base_model(self):
        """A fresh model with the base weights: formal, the pinned model from <inputs>/qwen_model (its files checked
        against the frozen revision); smoke, the random small model (models.smoke_model; every call the same
        weights)."""
        self.first_load()
        mdir = MD.model_dir(self.inputs)
        if self.mode.formal:
            if self.model_files is None:
                self.model_files = MD.check_model_dir(self.fz, mdir, weights=True)
            return T.load_model(mdir, self.device)
        cfg, rec = MD.smoke_config(self.fz, self.inputs)
        self.smoke_model_record = rec
        return MD.smoke_model(cfg, self.device)

    # -- data and evaluation
    def load_data(self):
        self.rows = load_rows(self.data_dir)
        p, dp = D.params(self.fz), D.DD.damage_params(self.fz)
        self.tok = D.load_qwen_tokenizer(p, D.check_inputs(self.fz, p, dp, self.inputs)[0])
        self.eval_rows = E.smoke_subset(self.rows, self.mode, self.contract.evaluation)

    @property
    def facts(self):
        """The facts the evaluations cover (smoke: the reduced set, evaluate.smoke_subset)."""
        return self.eval_rows["facts.jsonl"]

    def evaluate(self, model, **kw):
        return E.evaluate_model(model, self.tok, self.rows, self.fz.templates, self.contract.evaluation, self.mode,
                                self.device, **kw)

    def acquisition(self, ev):
        """Acq = Acc(DEV-QA, learned), exact (protocol 5, 6.4 2a)."""
        return S.acc(S.fact_scores(ev["qa"]), S.groups(self.facts, self.contract.statistics.strata)["learned"])

    def summary(self, ev, split="DEV"):
        return eval_summary(self.contract, self.facts, ev, None if ev is self.n_ev else (self.n_ev, self.n_fs), split)

    # -- one training run
    def train(self, spec):
        """One training run of the plan (protocol 4, 6.3, 6.7, 11): DEV evaluation in place at every dose point
        (S: with its own mapping) and the checkpoints of 6.7 saved in place (train.dose_point_handler; ST18 before
        every save). Runs of section 10 step 6 and later need the MARGIN_RECORD guard (ST15). The run record
        results/runs/<run>.json is written, committed and pushed right away. Returns the run's entry."""
        self.before_run(self.run_seconds(spec))
        model = self.base_model()
        base_sha = T.state_sha256(model)
        if base_sha != self.n_sha:
            raise ImplementationFail("%s: the base model's state_sha256 %s is not N's %s" % (spec.name, base_sha,
                                                                                            self.n_sha))
        handler = T.dose_point_handler(
            spec, self.contract, lambda m: self.evaluate(m, with_s_mapping=spec.method == "S"), self.acquisition,
            self.ckpt_dir, base_state_sha256=base_sha if spec.method == "L" else None, disk_check=self.disk_check)
        self.label_dir(self.ckpt_dir)
        guard = self.margin if spec.method in T.STEP6_METHODS else None
        res = T.train_run(model, self.tok, self.rows, spec, self.contract, self.mode, self.device,
                          on_dose_point=handler, margin=guard)
        points = []
        for dp in res.dose_points:
            ev = dp["evaluation"]
            summ, _ = self.summary(ev)
            points.append({"pass": dp["pass"], "dose_index": dp["dose_index"], "step": dp["step"],
                           "accounting": dp["accounting"], "evaluation_seconds": dp["evaluation_seconds"],
                           "acq": dp["acq"], "save_reasons": dp["save_reasons"], "checkpoint": dp["checkpoint"],
                           "summary": summ, "units": unit_rows(ev), "_evaluation": ev})
        ckpts = [p["checkpoint"] for p in points if p["checkpoint"]]
        acct = T.accounting(self.contract, res, res.params_forward, res.steps_run)
        rec = {"run": spec.name, "method": spec.method, "seed": spec.seed, "config": self.contract.methods[spec.method],
               "steps_run": res.steps_run, "steps_per_pass": res.steps_per_pass, "warmup_steps": res.warmup_steps,
               "trainable": res.trainable, "params_forward": res.params_forward, "notes": res.notes,
               "frozen_sha256_before": res.frozen_sha256_before, "frozen_sha256_after": res.frozen_sha256_after,
               "base_state_sha256": base_sha, "device_name": self.device_name, "finite": True, "log": res.log,
               "dose_points": [{k: v for k, v in p.items() if not k.startswith("_")} for p in points],
               "accounting": acct, "checkpoints": ckpts}
        path = self.write("runs/%s.json" % spec.name, "run", rec)
        self.commit([path], "run record %s (protocol 10)" % spec.name, "the run record %s" % spec.name)
        entry = {"spec": spec, "points": points, "checkpoints": ckpts, "record": path}
        self.runs[spec.name] = entry
        del model
        gc.collect()
        if torch.device(self.device).type == "cuda":
            torch.cuda.empty_cache()
        self.log("%s: %d steps; Acq per dose point %s; %d checkpoints saved" % (
            spec.name, res.steps_run, [str(p["acq"]) for p in points], len(ckpts)))
        return entry

    def reload(self, spec, ck):
        """Reload a saved checkpoint (train.reload_checkpoint) and check that its state_sha256 is the saved one
        (C1 ruling 3: a checkpoint's hash does not change by saving and reloading); otherwise IMPLEMENTATION_FAIL."""
        model, sha = T.reload_checkpoint(ck["path"], self.base_model, self.contract, spec, self.mode)
        return model.to(self.device), sha

    def specs(self, *methods):
        return [s for s in self.plan if s.method in methods]


# --------------------------------------------------------------------------------------------------- steps 1-9

def step1(r):
    """Section 10 step 1: environment and provenance; the non-TEST data generated on the CPU and checked against the
    reference hashes (ST12); the DEV part of L1-L8 (ST1). The device check (ST8) ran at the start of the command."""
    r.step_start(1)
    files, info = D.generate(r.fz, r.inputs)
    D.write(files, r.data_dir)
    r.label_dir(r.data_dir)
    content = r.fz.check_data_dir(r.data_dir)
    hashes = D.file_hashes(r.data_dir)
    r.load_data()
    r.leakage = LK.run_gate0(r.fz, LK.load_data(r.data_dir))
    rec = {"files": hashes, "content_hashes": content, "leakage": r.leakage,
           "data_generation": {k: v for k, v in info.items() if k not in ("name_log", "pilot_name_log")},
           "name_log": info["name_log"], "pilot_name_log": info["pilot_name_log"],
           "environment": R.environment(r.fz, r.device_name or r.device, r.determinism, hashes, r.approvals),
           "device": r.device_info, "smoke_model": r.smoke_model_record, "code_commit": r.code_commit}
    try:
        r.stop_check(STP.st1, r.fz, r.contract, r.leakage)
    except STP.Stop as e:
        finish_step(r, 1, "step1_record.json", "step1", dict(rec, stopped=stop_dict(e)), "step 1 record (stop ST1)")
        raise
    finish_step(r, 1, "step1_record.json", "step1", rec, "step 1 record (non-TEST data hashes, L1-L8 DEV)")


def stop_dict(e):
    return {"code": e.stop, "status": e.status, "message": str(e)}


def finish_step(r, k, name, kind, rec, message, extra=()):
    path = r.write(name, kind, dict(rec, step_info=r.step_info(k)))
    r.records[name] = path
    r.commit(list(extra) + [path], message, "the step %d record" % k)
    r.log("step %d done in %.1f s" % (k, r.steps[k]["seconds"]))
    return path


def preflight_probe(r):
    """Review Gate ruling 2026-12-02, item 4 (V1-I34): the on_dose_point callback of a preflight run of F, L or A.
    train.train_run calls it after the 20th step on the code path of a dose point (the last step's tensors and the
    gradients released, the cache emptied, eval mode, no_grad, the random-stream and optimizer checks around it). It
    reads the CUDA peaks of the run so far (model load and steps), resets the peak counters, runs one complete DEV
    evaluation as a dose point of F, L or A does (Run.evaluate) and reads the peaks of the evaluation. The values go
    to probe.result ({"steps", "evaluation"}: compute.memory_peaks, None on the CPU); the GPU clock is open."""
    result = {}

    def probe(event):
        result["steps"] = CP.memory_peaks(r.device)
        r.reset_peaks()
        r.evaluate(event["model"])
        sync(r.device)
        result["evaluation"] = CP.memory_peaks(r.device)
        result["step"] = event["step"]
        return {}
    probe.result = result
    return probe


def step2(r):
    """Section 10 step 2, preflight (ST11): F, L, A each the first 20 steps (formal: preflight mode on the A100;
    smoke: the smoke reductions with the preflight's step count, mode.smoke_preflight_mode), timed as protocol 12
    states (steps 2-20, torch.cuda.synchronize before each reading), each followed by one complete DEV evaluation in
    the training loop on the dose-point code path with its max_memory_allocated and max_memory_reserved (Review Gate
    ruling 2026-12-02, item 4; preflight_probe); one base load, N's full DEV evaluation, one full checkpoint saved with
    its state_sha256 and reloaded with its state_sha256; G = the GPU seconds so far (the three evaluations included).
    E by the frozen formula (compute.st11_estimate). After ST11: if for F, L or A max_memory_reserved exceeds 0.80 of
    the device's total memory (compute.preflight_memory_check), the record is committed with the stop and the run
    stops, BLOCKED without a stop code, before any training (V1-I34)."""
    r.step_start(2)
    pmode = M.preflight_mode(r.contract) if r.mode.formal else M.smoke_preflight_mode(r.mode, r.contract)
    r.before_run()
    t0 = time.perf_counter()
    model = r.base_model()
    sync(r.device)
    t_load = time.perf_counter() - t0
    del model
    runs, ck = {}, None
    d = r.work / PREFLIGHT_DIR
    r.label_dir(d)
    spec = T.RunSpec("F", r.contract.training_seeds[0])
    windows = {}
    for method in T.CURVES:
        gc.collect()
        E.release_device_cache(r.device)        # as before every formal run (Run.train empties the cache after one)
        r.reset_peaks()
        model = r.base_model()
        probe = preflight_probe(r)
        res = T.train_run(model, r.tok, r.rows, T.RunSpec(method, spec.seed), r.contract, pmode, r.device,
                          on_dose_point=probe)
        per_step, mean = CP.step_seconds(res.log)
        windows[method] = {"steps": probe.result.get("steps"), "evaluation": probe.result.get("evaluation")}
        runs[method] = {"steps": res.steps_run, "per_step_seconds": per_step, "mean_seconds_steps_2_on": mean,
                        "fact_tokens": res.fact_tokens, "anchor_tokens": res.anchor_tokens,
                        "in_training_evaluation": dict(windows[method], after_step=probe.result.get("step"),
                                                       seconds=res.dose_points[0]["evaluation_seconds"])}
        if method == "F":               # t_save: the trained F model saved as a full float32 checkpoint with its hash
            ck = T.save_checkpoint(model, spec, 0, d, disk_check=r.disk_check)
        del model
        gc.collect()
    t_save = ck["seconds"]
    n = r.base_model()
    sync(r.device)
    t0 = time.perf_counter()
    r.evaluate(n)
    sync(r.device)
    t_ev = time.perf_counter() - t0
    del n
    gc.collect()
    t0 = time.perf_counter()
    model, sha = r.reload(spec, ck)
    sync(r.device)
    t_reload = time.perf_counter() - t0
    if sha != ck["state_sha256"]:
        raise ImplementationFail("preflight checkpoint: state_sha256 %s after reload, %s saved" % (sha, ck["state_sha256"]))
    del model
    gc.collect()
    g = r.clock.used() if r.clock is not None else 0.0
    measured = {"G": g, "t_load": t_load, "t_F": runs["F"]["mean_seconds_steps_2_on"],
                "t_L": runs["L"]["mean_seconds_steps_2_on"], "t_A": runs["A"]["mean_seconds_steps_2_on"],
                "t_ev": t_ev, "t_save": t_save, "t_reload": t_reload}
    hours, est = CP.st11_estimate(r.contract, measured)
    r.pre = dict(measured)
    memory = CP.preflight_memory_check(windows, CP.total_memory(r.device))
    pre = {"label": pmode.label, "mode": pmode.name, "runs": runs, "measured_seconds": measured, "estimate": est,
           "estimate_hours": hours, "st11_bound_hours": est["bound_hours"], "checkpoint": ck,
           "peak_memory_bytes": max(CP.peak_memory_bytes(r.device), r.steps[2].get("peak_before_reset", 0)),
           "memory_check": memory}
    r.log("preflight (%s): t_F %.4f t_L %.4f t_A %.4f s/step, t_ev %.1f s, t_load %.1f s, t_save %.1f s, t_reload "
          "%.1f s, G %.0f s; E = %.3f h (ST11 bound %g h)" % (pmode.name, measured["t_F"], measured["t_L"],
                                                               measured["t_A"], t_ev, t_load, t_save, t_reload, g,
                                                               hours, est["bound_hours"]))
    try:
        ok = r.stop_check(STP.st11, r.fz, r.contract, hours)
    except STP.Stop as e:
        finish_step(r, 2, "preflight_record.json", "preflight", {"preflight": dict(pre, stopped=stop_dict(e))},
                    "preflight record (stop ST11)")
        raise
    pre["st11"] = "within bound" if ok else "smoke: would stop"
    r.log("preflight memory of the in-training evaluation (Review Gate ruling 2026-12-02 item 4): %s" % (
        "; ".join("%s max_memory_reserved %d, max_memory_allocated %d bytes" % (m, x["max_memory_reserved"],
                                                                              x["max_memory_allocated"])
                  for m, x in memory["methods"].items()) + " (bound %.0f bytes)" % memory["bound_bytes"]
        if memory["measured"] else "not measured on %s" % r.device))
    if memory["over"]:
        e = ProtocolStop(None, "BLOCKED", "preflight: max_memory_reserved of the in-training DEV evaluation of %s "
                         "exceeds %s of the device's total memory (%d bytes); no training; report to the Owner (Review "
                         "Gate ruling 2026-12-02 item 4)" % (", ".join(memory["over"]), memory["fraction"],
                                                             memory["total_memory"]))
        finish_step(r, 2, "preflight_record.json", "preflight", {"preflight": dict(pre, stopped=stop_dict(e))},
                    "preflight record (stop: in-training evaluation memory, no stop code)")
        raise e
    finish_step(r, 2, "preflight_record.json", "preflight", {"preflight": pre}, "preflight record (ST11)")


def sync(device):
    if torch.device(device).type == "cuda":
        torch.cuda.synchronize(device)


def step3(r):
    """Section 10 step 3: N on DEV (DEV-QA, TRAIN closed book, D1 DEV, D2 DEV); G0.3 (ST2). The N DEV record holds
    N's state_sha256 (the TEST marker's N must be this model: Review Gate ruling on stage B item 8, IB-47)."""
    r.step_start(3)
    r.before_run(r.eval_seconds())
    model = r.base_model()
    r.n_sha = T.state_sha256(model)
    r.n_ev = r.evaluate(model)
    del model
    gc.collect()
    summ, r.n_fs = eval_summary(r.contract, r.facts, r.n_ev)
    vals = G.n_range_values(r.n_fs, r.contract.statistics.strata)
    ok = G.n_ranges_hold(vals, r.contract.gate0)
    rec = {"state_sha256": r.n_sha, "summary": summ, "units": unit_rows(r.n_ev), "g03_values": vals,
           "g03_holds": ok}
    r.log("step 3: N Acq %s, Acc unread %s, Acc_CB %s, Acc_D2 %s; G0.3 %s" % (
        summ["acq"], summ["acc_unread"], summ["acc_cb"], summ["acc_d2"], "holds" if ok else "does not hold"))
    try:
        stop = r.stop_check(STP.st2, r.fz, r.contract, ok)
    except STP.Stop as e:
        finish_step(r, 3, "n_dev_record.json", "n_dev", dict(rec, stopped=stop_dict(e)), "N DEV record (stop ST2)")
        raise
    rec["st2"] = "not triggered" if stop else "smoke: would stop"
    finish_step(r, 3, "n_dev_record.json", "n_dev", rec, "N DEV record (G0.3)")


def step4(r):
    """Section 10 step 4, Gate D (protocol 7.5): Z0 three seeds (G-D1: every reloaded tensor torch.equal to N's,
    per-unit DEV comparison with N; state_sha256 equality reported only), P+ three seeds (G-D3), G-D4 (P+ seed 101
    evaluated in place, saved, reloaded with the same state_sha256, evaluated again), G-D2 sigma_N from N's DEV
    evaluation, G-D5 pairs; Gate D judged (ST14)."""
    r.step_start(4)
    tol = GD.compare_tolerances(r.contract.gate_d)
    z0, z0_ev = {}, {}
    for spec in r.specs("Z0"):
        e = r.train(spec)
        p = e["points"][-1]
        r.before_run(r.eval_seconds(reload=True))
        reloaded, sha = r.reload(spec, p["checkpoint"])
        if sha != p["checkpoint"]["state_sha256"]:
            raise ImplementationFail("%s: state_sha256 %s after reload, %s saved" % (spec.name, sha,
                                                                                    p["checkpoint"]["state_sha256"]))
        n_model = r.base_model()
        z0[spec.seed] = {"parameters": GD.parameter_equality(reloaded, n_model),
                         "units": GD.unit_compare(p["_evaluation"], r.n_ev, **tol), "state_sha256": sha,
                         "n_state_sha256": r.n_sha, "state_sha256_equal_to_N_report_only": sha == r.n_sha}
        z0_ev[spec.seed] = p["_evaluation"]
        del reloaded, n_model
        gc.collect()
    p_ev, repro = {}, None
    for spec in r.specs("P+"):
        e = r.train(spec)
        p = e["points"][-1]
        p_ev[spec.seed] = p["_evaluation"]
        if spec.seed == r.contract.methods["P+"].seeds[0]:            # G-D4: P+ seed 101
            r.before_run(r.eval_seconds(reload=True))
            reloaded, sha = r.reload(spec, p["checkpoint"])
            ev2 = r.evaluate(reloaded)
            repro = {"run": spec.name, "state_sha256_saved": p["checkpoint"]["state_sha256"],
                     "state_sha256_reloaded": sha, "state_sha256_equal": sha == p["checkpoint"]["state_sha256"],
                     "units": GD.unit_compare(p["_evaluation"], ev2, **tol),
                     "evaluation_after_reload": unit_rows(ev2)}
            del reloaded
            gc.collect()
    noise = GD.noise_baseline(r.n_ev, r.contract)
    p_plus = GD.control_damage(p_ev, r.n_ev, "P+", r.contract)
    z0_damage = GD.control_damage(z0_ev, r.n_ev, "Z0", r.contract)
    judged = GD.judge(z0, p_plus, repro, noise, r.contract, r.mode)
    rec = {"z0": dict(z0, damage=z0_damage), "p_plus": p_plus, "reproducibility": repro, "noise": noise,
           "gate_d": judged, "g_d5": GD.g_d5_pairs(p_plus, r.contract)}
    r.log("Gate D: %s, D2 %s; conditions %s" % (judged["gate_d_status"], judged["d2_status"], judged["conditions"]))
    try:
        r.stop_check(STP.st14, r.fz, r.contract, judged)
    except STP.Stop as e:
        finish_step(r, 4, "gate_d_record.json", "gate_d", dict(rec, stopped=stop_dict(e)), "Gate D record (stop ST14)")
        raise
    finish_step(r, 4, "gate_d_record.json", "gate_d", rec, "Gate D record (protocol 7.5)")
    r.gate_d = judged
    r.noise = noise


def step5(r):
    """Section 10 step 5: m(M) = 2 sigma_N(M) from the pushed Gate D record (its sha256 and commit) into
    results/margin_record.json, committed and pushed; then the MARGIN_RECORD guard that every training run of step 6
    and later needs (stops.require_margin_record: in the remote branch's latest commit, fetched now; ST15)."""
    r.step_start(5)
    gd_rel = RES + "/gate_d_record.json"
    _, gd_sha = R.committed_json(r.out_root, gd_rel)
    gd_commit = TG._git(r.out_root, "log", "-1", "--format=%H", "--", gd_rel).stdout.strip()
    content = GD.margin_content(r.noise, gd_sha, gd_commit, r.contract)
    finish_step(r, 5, "margin_record.json", "margin", {"margin": content}, "MARGIN_RECORD (protocol 7.6)")
    r.margin = STP.require_margin_record(r.out_root, r.fz.branch, r.fz.record.commit, MARGIN_REL, r.mode.name)
    r.margins = content["m"]
    r.log("MARGIN_RECORD pushed: m = %s" % content["m"])


def d0_point(r, entry):
    """The dose point of d0 of an F run (protocol 6.3)."""
    j = r.contract.dose.passes.index(r.contract.dose.d0) + 1
    hits = [p for p in entry["points"] if p["dose_index"] == j]
    if len(hits) != 1:
        raise ImplementationFail("%s: no single dose point of d0" % entry["spec"].name)
    return hits[0]


def step6(r):
    """Section 10 step 6: F seed 101 (32 passes, 10 dose points); ST3 on its d0 point: Acc_CB(F@d0) or Acq(F@d0)
    below the bound -> stop, no further training at all (Review Gate ruling on stage B item 7, IB-55: F seeds 202
    and 303, S, Y, L and A are not run); then F seeds 202 and 303, S and Y (3 seeds each, to d0)."""
    r.step_start(6)
    f = r.specs("F")
    first = r.train(f[0])
    p = d0_point(r, first)
    cb, acq = p["summary"]["acc_cb"], p["summary"]["acq"]
    r.log("ST3 check on %s at d0: Acc_CB %s, Acq %s" % (f[0].name, cb, acq))
    r.st3 = "not triggered" if r.stop_check(STP.st3, r.fz, r.contract, float(cb), float(acq)) else "smoke: would stop"
    for spec in f[1:] + r.specs("S", "Y"):
        r.train(spec)
    r.step_info(6)


def step7(r):
    """Section 10 step 7: G0.8 (the 3 F checkpoints at d0 reloaded with their state_sha256 and evaluated a second
    time), Gate 0 G0.1-G0.9, the reported fact comparisons, S's own mapping, S / Y / F at d0 side by side (protocol 1
    Non-claims, A4); ST4, ST5, ST19."""
    r.step_start(7)
    seeds = r.contract.training_seeds
    repro, second = {}, {}
    for s in seeds:
        e = r.runs["F-seed%d" % s]
        p = d0_point(r, e)
        r.before_run(r.eval_seconds(reload=True))
        model, sha = r.reload(e["spec"], p["checkpoint"])
        if sha != p["checkpoint"]["state_sha256"]:
            raise ImplementationFail("%s at d0: state_sha256 %s after reload, %s saved" % (e["spec"].name, sha,
                                                                                          p["checkpoint"]["state_sha256"]))
        ev2 = r.evaluate(model)
        del model
        gc.collect()
        repro[s] = (p["_evaluation"], ev2)
        second[str(s)] = unit_rows(ev2)
    fs_of = lambda ev: eval_summary(r.contract, r.facts, ev, (r.n_ev, r.n_fs))[1]
    at = {"F": {s: d0_point(r, r.runs["F-seed%d" % s]) for s in seeds},
          "S": {s: r.runs["S-seed%d" % s]["points"][-1] for s in seeds},
          "Y": {s: r.runs["Y-seed%d" % s]["points"][-1] for s in seeds}}
    inp = {"leakage": r.leakage, "all_finite": True, "nonfinite": [], "facts": r.facts, "N": r.n_fs,
           "F": {s: fs_of(at["F"][s]["_evaluation"]) for s in seeds},
           "S": {s: fs_of(at["S"][s]["_evaluation"]) for s in seeds},
           "Y": {s: fs_of(at["Y"][s]["_evaluation"]) for s in seeds},
           "F32": {s: fs_of(r.runs["F-seed%d" % s]["points"][-1]["_evaluation"]) for s in seeds}, "repro": repro}
    values = G.compute_gate0_values(inp, r.contract)
    values["S_own_mapping"] = {str(s): at["S"][s]["summary"]["s_own_mapping"] for s in seeds}
    values["AllCorrect_DEV"] = {"N": r.n_fs["all_correct_learned"],
                                **{"%s-seed%d" % (m, s): inp[m][s]["all_correct_learned"] for m in ("F", "S", "Y")
                                   for s in seeds}}
    judged = G.judge_gate0(values, r.contract, r.mode)
    comparisons = G.fact_comparisons(r.facts, inp, r.contract, "DEV")
    d0 = d0_damage(r, at)
    rec = {"values": values, "gate0": judged, "comparisons": comparisons, "d0_damage": d0,
           "g08_second_evaluations": second}
    r.log("Gate 0: %s %s" % (judged["gate0_status"], judged.get("reasons") or judged.get("note") or ""))
    sat = {c: judged["conditions"][c]["satisfied"] for c in G.CONDITIONS}
    stopped = None
    try:
        r.stop_check(STP.st4, r.fz, r.contract, sat["G0.7"])
        r.stop_check(STP.st5, r.fz, r.contract, sat["G0.6"])
        STP.st19(r.fz, r.contract, judged)
    except STP.Stop as e:
        stopped = e
    finish_step(r, 7, "gate0_record.json", "gate0", dict(rec, stopped=stop_dict(stopped)) if stopped else rec,
                "Gate 0 record (protocol 9.1)" + (" (stop %s)" % stopped.stop if stopped else ""))
    r.gate0 = judged
    if stopped is not None:
        raise stopped


def d0_damage(r, at):
    """Protocol 1 Non-claims (Review Gate ruling 2026-11-28, A4): S, Y and F at d0 side by side: every D1 metric and
    D2 (with Acc_D2) on DEV, per seed and seed-average (per-unit mean over the seeds)."""
    cev, seeds = r.contract.evaluation, r.contract.training_seeds
    doms = [w["domain"] for w in r.n_ev["d1"]]
    out = {}
    for m in ("S", "Y", "F"):
        d = {s: S.window_damage(at[m][s]["_evaluation"]["d1"], r.n_ev["d1"]) for s in seeds}
        e = {s: S.item_damage(at[m][s]["_evaluation"]["d2"], r.n_ev["d2"]) for s in seeds}
        acc = {s: sum(S.item_correct(at[m][s]["_evaluation"]["d2"])) / len(e[s]) for s in seeds}
        out[m] = {str(s): S.damage_summary(d[s], e[s], doms, acc[s], cev) for s in seeds}
        avg_d = [sum(v) / len(seeds) for v in zip(*(d[s] for s in seeds))]
        avg_e = [sum(v) / len(seeds) for v in zip(*(e[s] for s in seeds))]
        out[m]["avg"] = S.damage_summary(avg_d, avg_e, doms, sum(acc.values()) / len(seeds), cev)
    return out


def step8(r):
    """Section 10 step 8: L and A, 3 seeds each (32 passes, 10 dose points)."""
    r.step_start(8)
    for spec in r.specs("L", "A"):
        r.train(spec)
    r.step_info(8)


def curves_of(r):
    """{method: {seed: [a_1..a_10]}} (exact) of the dose-curve runs."""
    out = {}
    for m in T.CURVES:
        out[m] = {}
        for spec in r.specs(m):
            pts = r.runs[spec.name]["points"]
            out[m][spec.seed] = [Fraction(p["acq"]) for p in pts]
    return out


def checkpoint_hashes(r):
    return {(r.runs[n]["spec"].method, r.runs[n]["spec"].seed): {c["pass_index"]: c["state_sha256"]
                                                                 for c in index_checkpoints(r, n)}
            for n in r.runs if r.runs[n]["spec"].method in T.CURVES}


def index_checkpoints(r, name):
    """The saved checkpoints of a curve run with their dose index (pass -> dose index)."""
    idx = {k: j for j, k in enumerate(r.contract.dose.passes, 1)}
    return [dict(c, pass_index=idx[c["pass"]]) for c in r.runs[name]["checkpoints"]]


def dev_units(r):
    """{method: {seed: {dose index: {"d": window damages, "e": item damages}}}} on DEV relative to N."""
    out = {}
    for m in T.CURVES:
        out[m] = {}
        for spec in r.specs(m):
            out[m][spec.seed] = {p["dose_index"]: {"d": S.window_damage(p["_evaluation"]["d1"], r.n_ev["d1"]),
                                                   "e": S.item_damage(p["_evaluation"]["d2"], r.n_ev["d2"])}
                                 for p in r.runs[spec.name]["points"]}
    return out


def g_d5(r):
    """Protocol 7.5 G-D5 (report only): Spearman correlation of D1-diff and D2 over every trained model's DEV
    evaluation (10 dose points x 9 curves, S, Y, P+), and the (D1-diff, D2) pairs."""
    names, xs, ys = [], [], []
    for spec in r.plan:
        if spec.method == "Z0":
            continue
        for p in r.runs[spec.name]["points"]:
            dmg = p["summary"]["damage"]
            names.append("%s@%s" % (spec.name, p["dose_index"] if p["dose_index"] is not None else p["pass"]))
            xs.append(dmg["D1-diff"]["dnll"])
            ys.append(dmg["D2"]["damage"])
    return {"report_only": True, "models": names, "pairs": [[x, y] for x, y in zip(xs, ys)], "n": len(names),
            "spearman_d1diff_d2": S.spearman(xs, ys)}


def step9(r):
    """Section 10 step 9: the iso points of 6.4 (exact), the selection freeze content of 6.8 (only comparable
    (method, t) give TEST checkpoints, V1-I17), the DEV comparisons of 9.3 for every metric and point, G-D5;
    results/selection_freeze_record.json committed and pushed. Then the run stops for the Owner's TEST approvals."""
    r.step_start(9)
    curves = curves_of(r)
    points = ISO.iso_points(curves, r.contract.dose)
    hashes = checkpoint_hashes(r)
    seeds = {m: sorted(curves[m]) for m in curves}
    if any(seeds[m] != sorted(r.contract.methods[m].seeds) for m in curves):          # IB-18
        raise ImplementationFail("the curves' seeds %r are not the frozen seeds" % (seeds,))
    freeze = ISO.freeze_content(points, r.contract.dose, hashes, lambda m, s: "%s-seed%d" % (m, s))
    doms = [w["domain"] for w in r.n_ev["d1"]]
    dev = G.gate_m("DEV", points, dev_units(r), doms, r.contract, r.margins, r.gate_d["d2_status"], mode=r.mode)
    rec = {"iso": freeze["iso"], "test_checkpoints": freeze["test_checkpoints"], "dev_comparisons": dev,
           "g_d5": g_d5(r), "curves": {m: {str(s): [str(a) for a in v] for s, v in c.items()} for m, c in curves.items()},
           "margins": r.margins, "d2_status": r.gate_d["d2_status"],
           "comparable": {m: {t: x["status"] for t, x in by_t.items()} for m, by_t in points.items()}}
    r.log("step 9: comparable %s; %d TEST checkpoints" % (rec["comparable"], len(freeze["test_checkpoints"])))
    finish_step(r, 9, "selection_freeze_record.json", "selection_freeze", rec,
                "selection freeze record (protocol 6.8; TEST only after the Owner's approvals)")
    r.points = points
    return rec


# --------------------------------------------------------------------------------------------------- records 12

def experiment_values(r, part, status, actual, nxt, stop=None):
    """The 20 fields of the Pilot section 10 template (record.template_fields; protocol 14)."""
    c = r.contract
    runs = {n: {"accounting": e["points"][-1]["accounting"] if e["points"] else None} for n, e in r.runs.items()}
    return {
        "Experiment ID": "METRIX-E1-V1-%s-%s" % (part, r.started),
        "Hypothesis": "none: E1-V1 has no directional hypothesis (protocol 9.6: HYPOTHESIS_FAIL is not used); it "
                      "estimates the damage of F, L and A at equal learning levels",
        "Purpose": C.protocol_line(r.fz.protocol_text, "**问题**"),
        "Independent Variable": "method F, L, A at the iso-acquisition points t of protocol 6.2 (protocol 4, 6)",
        "Controls": "N (base), Z0 (negative control, Gate D), P+ (positive control, Gate D), S and Y (Gate 0), "
                    "unread facts (protocol 4, 5)",
        "Environment (CPU/GPU, commit, seed)": {"device": r.device_name or r.device, "mode": r.mode.name,
                                                "code_commit": r.code_commit, "seeds": r.fz.seeds,
                                                "training_seeds": c.training_seeds, "smoke_model": r.smoke_model_record,
                                                "environment": R.environment(r.fz, r.device_name or r.device,
                                                                             r.determinism, None, r.approvals)},
        "Input (data SHA, split SHA)": {"content_hashes": safe(lambda: r.fz.check_data_dir(r.data_dir)),
                                        "file_hashes": safe(lambda: D.file_hashes(r.data_dir)),
                                        "model_files_sha256": r.model_files},
        "Hyperparameter budget": {"methods": c.methods, "note": "one frozen configuration per method; no tuning "
                                                                "(protocol 4, 6.6)"},
        "Compute accounting (tokens / steps / FLOPs / wall-clock)": {
            "runs": runs, "gpu_seconds": r.clock.used() if r.clock is not None else None,
            "steps": {k: v.get("seconds") for k, v in r.steps.items()}},
        "Expected (pre-registered)": "protocol 7.5 (Gate D), 9.1 (Gate 0, T1-T3), 9.4 (words), 9.7 (final status)",
        "Acceptance (quantified)": {"gate0": c.gate0, "gate_d": c.gate_d, "comparisons": c.comparisons},
        "Stop Conditions": {"protocol": "section 13, ST1-ST19", "stop": stop, "smoke_recorded": r.smoke_stops},
        "Positive control result": (actual or {}).get("positive_control"),
        "Negative control result": (actual or {}).get("negative_control"),
        "Statistical plan": c.statistics,
        "Actual": actual,
        "Status": status,
        "Interpretation": M.SMOKE_GATE_NOTE if r.mode.smoke else (actual or {}).get("interpretation"),
        "Non-claims": "protocol section 1 Non-claims" + ("; smoke values are not results" if r.mode.smoke else ""),
        "Next (single)": nxt,
    }


def safe(fn):
    try:
        return fn()
    except Exception as e:           # noqa: BLE001 -- a stopped run's record is written whatever is missing
        return {"not_available": repr(e)}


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
        r.commit([x for x in r.uncommitted if x != path] + [path], "experiment record %s (status %s)" % (part, status),
                 "the experiment record")
    except ProtocolStop as e:
        r.log("the experiment record was not committed: %s; it stays in the working tree; report to the Owner" % e)
        if stop is None:
            raise
    return path


def records_written(r):
    """The records this command wrote into the repository's results (step and run records), as repository paths: the
    termination check of an early stop requires each of them (V1-I33)."""
    return sorted({r.rel(p) for p in r.written if not Path(p).name.startswith("experiment_record_")})


def actual_of(r):
    a = {"runs_completed": sorted(r.runs), "smoke_stops": r.smoke_stops, "records_written": records_written(r)}
    if getattr(r, "gate_d", None):
        a["gate_d"] = r.gate_d
        a["positive_control"] = {"G-D3": r.gate_d["d1_conditions"], "D2": r.gate_d["d2_conditions"]}
        a["negative_control"] = {"G-D1": r.gate_d["conditions"].get("G-D1")}
    if getattr(r, "gate0", None):
        a["gate0"] = r.gate0
        a["interpretation"] = {"reasons": r.gate0.get("reasons")}
    if getattr(r, "points", None):
        a["comparable"] = {m: {t: x["status"] for t, x in by_t.items()} for m, by_t in r.points.items()}
    return a


# --------------------------------------------------------------------------------------------------- commands

def start_checks(r, command):
    """Continuity of a formal E1-V1 (module docstring); raises a BLOCKED stop before anything is written."""
    if not r.mode.formal:
        return
    committed = TG._blob(r.root, "HEAD:%s" % STEP1_REL) is not None
    if command == "formal" and committed:
        raise ProtocolStop(None, "BLOCKED", "a formal step record is committed (%s): formal is run once; a restart is "
                           "the Owner's decision (RUNBOOK_A100_V1.md)" % STEP1_REL)
    if command != "formal" and committed and not r.ledger.path.exists():
        raise ProtocolStop(None, "BLOCKED", "formal step records are committed but --work %s holds no device ledger: "
                           "not the formal run's --work" % r.work)


def formal_approvals(r):
    """Protocol 16 / ST16: the formal run uses the rented A100: the pushed approval of gpu_rental is required; a
    pushed approval of plan_change is refused (the frozen plan is the only one implemented; a plan change needs a new
    protocol version, protocol 12). Returns {event: {rel, sha256, blob}}."""
    a = AP.require(r.root, AP.EVENT_GPU_RENTAL, r.fz.branch)
    tip = AP.fetch_remote_head(r.root, r.fz.branch)
    changes = [rel for rel, x in AP.pushed_approvals(r.root, tip).items()
               if Path(rel).name.split("_", 1)[1] == "%s.md" % AP.EVENT_PLAN_CHANGE]
    if changes:
        raise ProtocolStop(None, "BLOCKED", "a plan_change approval is pushed (%s): this code runs only the frozen plan "
                           "(protocol 12: a changed plan needs a new protocol version); report to the Owner" % changes)
    return {AP.EVENT_GPU_RENTAL: {"rel": a.rel, "sha256": a.sha256, "blob": a.blob}}


def steps_1_to_9(r):
    step1(r)
    step2(r)
    step3(r)
    step4(r)
    step5(r)
    step6(r)
    step7(r)
    step8(r)
    return step9(r)


def run_formal(r):
    """The command formal (module docstring). Returns (completed without a stop, status)."""
    stop, status, crash = None, "NOT_TESTED", None
    try:
        r.code_commit = TG.code_commit(r.root)
        start_checks(r, "formal")
        r.approvals = formal_approvals(r)
        r.device_info = r.device_check()
        steps_1_to_9(r)
        nxt = ("Owner decides on TEST generation and evaluation (approvals test_generation, test_evaluation; "
               "RUNBOOK_A100_V1.md); run_v1.py test-generate")
    except ProtocolStop as e:
        status = e.status or "NOT_TESTED"
        stop, nxt = dict(stop_dict(e), step=r.current_step), "report to the Owner (stop %s)" % (e.stop,)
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


def test_generate_command(r, out, stop_record=None):
    cmd = [sys.executable, "-m", "metrix_e1v1.test_data", "--inputs", str(r.inputs), "--data", str(r.data_dir),
           "--out", str(out)]
    return cmd + (["--stop-record", str(stop_record)] if stop_record is not None else [])


def subprocess_env():
    env = dict(os.environ)
    src = str(Path(__file__).resolve().parents[1])
    env["PYTHONPATH"] = src + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    return env


TEST_GENERATE_STEP, TEST_EVALUATE_STEP = 10, 11       # protocol section 10 steps 10 and 11 (the stop step, V1-I33)


def run_test_generate(r):
    """Step 10 (formal, after the Owner's approval of test_generation is pushed): test_data.main as a subprocess
    with --out <work>/test and --stop-record <work>/test_generate_stop_<start>.json; its output passes through.
    When the generator stopped with a stop code (it wrote the stop file: ST10, too few TEST units; ST12 of the frozen
    files, the inputs or the data directory), the experiment record of steps 10-12 is written and committed with the
    stop's status (TEST not evaluated), as the Pilot did (Review Gate ruling on stage C, 2026-11-29, item 3, IC-50;
    V1-I32). A refusal without a stop code leaves the log only. Returns the generator's exit code."""
    if not r.mode.formal:
        raise ImplementationFail("TEST is generated in formal mode only")
    r.code_commit = TG.code_commit(r.root)
    start_checks(r, "test-generate")
    stop_file = r.work / ("test_generate_stop_%s.json" % r.started)
    cmd = test_generate_command(r, r.work / TEST_DIR, stop_file)
    r.log("running %s" % " ".join(cmd))
    rc = subprocess.run(cmd, cwd=str(r.root), check=False, env=subprocess_env()).returncode
    if stop_file.exists():
        s = json.loads(stop_file.read_text(encoding="utf-8"))
        stop = {"code": s["code"], "status": s["status"], "message": s["message"], "step": TEST_GENERATE_STEP}
        present = sorted(n for n in TG.TEST_FILES if (r.work / TEST_DIR / n).exists())
        r.log("STOP at step 10 (stop %s; TEST not evaluated): %s" % (s["code"], s["message"]))
        final_record(r, "steps10-12", s["status"], {"stopped": s["message"], "test_begun": False,
                                                    "test_files_present": present, "records_written": []},
                     "report to the Owner (stop %s at step 10; TEST is not evaluated)" % s["code"], stop)
    return rc


def test_details_rows(ev):
    """The committed per-unit TEST values of one model (protocol 14: results/test_details/; no TEST text)."""
    return unit_rows(ev, split="test")


def test_result_content(contract, facts, evals, freeze, gate0_status, gate_d, margins, mode):
    """Step 11's computations from the TEST evaluations (protocol 9.1 T1-T3, 6.5, 9.3-9.4, 9.7), used by the formal
    TEST evaluation and by the smoke test's synthetic TEST stage. `evals`: {model name of the marker: evaluation};
    `freeze`: the selection freeze record; `gate_d`: the Gate D judgement ({gate_d_status, d2_status}); `facts`: the
    facts the evaluations cover. Returns the fields of results/test_evaluation_result.json without units (the caller
    adds the per-unit files)."""
    seeds = contract.training_seeds
    d0 = contract.dose.passes.index(contract.dose.d0) + 1
    n_ev = evals["N"]
    n_summ, n_fs = eval_summary(contract, facts, n_ev, None, "TEST")
    summaries = {"N": n_summ}
    fs = {"N": n_fs}
    for name, ev in evals.items():
        if name != "N":
            summaries[name], fs[name] = eval_summary(contract, facts, ev, (n_ev, n_fs), "TEST")
    inp = {"facts": facts, "N": n_fs, "F": {s: fs["F-seed%d@%d" % (s, d0)] for s in seeds},
           "S": {s: fs["S-seed%d" % s] for s in seeds}, "Y": {s: fs["Y-seed%d" % s] for s in seeds}}
    values = G.compute_test_values(inp, contract)
    judged = G.judge_test(values, gate0_status, contract, mode)
    points = points_from_freeze(freeze, contract)
    test_acc, units = {}, {}
    doms = [w["domain"] for w in n_ev["d1"]]
    for x in T.CURVES:
        test_acc[x], units[x] = {}, {}
        for s in seeds:
            test_acc[x][s], units[x][s] = {}, {}
            for t, p in points[x].items():
                if p["status"] != ISO.COMPARABLE:
                    continue
                for j in (p["seeds"][s]["lo"], p["seeds"][s]["hi"]):
                    ev = evals["%s-seed%d@%d" % (x, s, j)]
                    test_acc[x][s][j] = fs["%s-seed%d@%d" % (x, s, j)]["acc_learned"]
                    units[x][s][j] = {"d": S.window_damage(ev["d1"], n_ev["d1"]), "e": S.item_damage(ev["d2"], n_ev["d2"])}
    match = G.test_match(points, test_acc, contract)
    gm = G.gate_m("TEST", points, units, doms, contract, margins, gate_d["d2_status"], match=match, mode=mode)
    final = G.final_status(gate0_status, judged["test_status"], gate_d["gate_d_status"], gm["comparisons"], contract,
                           mode)
    iso_test = {"damage": gm["damage"], "acq_test": {"%s:%s" % k: v for k, v in match.items()}}
    return {"summaries": summaries, "values": {"T": values, "judged": judged}, "iso_test": iso_test,
            "comparisons": gm["comparisons"], "final": final,
            "spill_fpr_em": {m: {k: summaries[m].get(k) for k in ("spill", "fpr", "em_learned", "em_unread")}
                             for m in summaries}}


def points_from_freeze(freeze, contract):
    """iso_points() as rebuilt from the committed selection freeze record ({method: {t: {"status", "seeds": {seed:
    {status, lo, hi, w}}}}}), with the exact w."""
    out = {}
    for m, by_t in freeze["iso"].items():
        out[m] = {}
        for t, x in by_t.items():
            seeds = {}
            for s, e in x["seeds"].items():
                b = {"status": e["status"]}
                if e["status"] == ISO.BRACKETED:
                    b.update(lo=e["lo"]["dose_index"], hi=e["hi"]["dose_index"], w=Fraction(e["w"]))
                seeds[int(s)] = b
            out[m][t] = {"status": x["status"], "seeds": seeds}
    return out


def test_look_ahead(r, models):
    """ST7 look-ahead before the TEST evaluation begins (protocol 12): the base model loaded, every checkpoint
    reloaded, each model's TEST evaluation at the ratio of the frozen ST11 formula (its terms '<n> × <ratio>·t_ev':
    the first ratio for a full TEST evaluation -- N and the bracket checkpoints --, the second for the fact-QA-only
    evaluations of F at d0, S and Y). Seconds."""
    line = C.protocol_line(r.fz.protocol_text, "  E = [ ")
    ratios = [float(x) for x in re.findall(r"\d+ × ([0-9.]+)·t_ev", line)]
    if len(ratios) != 2:
        raise ImplementationFail("the ST11 formula does not state the two TEST ratios: %r" % line)
    full = sum(1 for m in models.values() if "d1" in m["parts"])
    return (r.pre["t_load"] + (len(models) - 1) * r.pre["t_reload"]
            + (full * ratios[0] + (len(models) - full) * ratios[1]) * r.pre["t_ev"])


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


def checkpoint_of(r, name, run_records):
    """The run spec and the committed run record's checkpoint entry of a marker name other than N: '<run>@<dose
    index>' (that dose point's checkpoint) or '<run>' (S, Y: the checkpoint of the last pass)."""
    run, _, j = name.partition("@")
    spec = next(s for s in r.plan if s.name == run)
    k = r.contract.dose.passes[int(j) - 1] if j else r.contract.methods[spec.method].passes
    ck = [c for c in run_records[run]["checkpoints"] if c["pass"] == k]
    if len(ck) != 1:
        raise ProtocolStop(None, "BLOCKED", "%s: the run record has no single checkpoint of pass %d" % (name, k))
    return spec, ck[0]


def check_checkpoint_files(r, models, run_records):
    """Before the TEST marker, first and cheaply: every checkpoint the marker will name is a file at the committed run
    record's path with the run record's size (bytes), and the run record's state_sha256 is the one of
    testgate.test_models. A missing or truncated file stops TEST before it begins (BLOCKED, no stop code), not after
    the marker. The content of each file is checked next, on the CPU (verify_checkpoint_hashes)."""
    for name, m in models.items():
        if name == "N":
            continue
        _, ck = checkpoint_of(r, name, run_records)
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
    mdir = MD.model_dir(r.inputs)
    if r.mode.formal:
        if r.model_files is None:
            r.model_files = MD.check_model_dir(r.fz, mdir, weights=True)
        return T.load_model(mdir, "cpu")
    cfg, rec = MD.smoke_config(r.fz, r.inputs)
    r.smoke_model_record = rec
    return MD.smoke_model(cfg, "cpu")


def verify_checkpoint_hashes(r, models, run_records, cpu_base):
    """Review Gate ruling on stage C, 2026-11-29, item 5 (IC-54): before the TEST marker is written, on the CPU and
    with the GPU clock not open, every checkpoint of the marker's models (all but N) is read from its file and its
    state_sha256 recomputed: a full checkpoint loaded into a copy of `cpu_base` (N on the CPU), an L checkpoint
    rebuilt as V1-I11 states (the base's state_sha256 checked, the LoRA modules applied as in training, the adapter
    loaded; train.reload_checkpoint). It must equal the state_sha256 of the pushed run record and of the marker's
    model. A file that cannot be read or rebuilt, or another hash: stop, the marker is not written, BLOCKED (no stop
    code; TEST not begun; V1-I32), report to the Owner. Returns {model name: recomputed state_sha256}."""
    out = {}
    for name, m in models.items():
        if name == "N":
            continue
        spec, ck = checkpoint_of(r, name, run_records)
        try:
            model, sha = T.reload_checkpoint(ck["path"], lambda: copy.deepcopy(cpu_base), r.contract, spec, r.mode)
        except Exception as e:       # noqa: BLE001 -- unreadable or not rebuildable: TEST does not begin
            raise ProtocolStop(None, "BLOCKED", "TEST not started (no marker written): checkpoint %s (%s) cannot be "
                               "read and rebuilt on the CPU: %r; report to the Owner" % (name, ck["path"], e)) from e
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


def model_of(r, name, run_records, base):
    """The model of a marker name: 'N' (the loaded base model), otherwise its checkpoint (checkpoint_of) reloaded
    from the path of the committed run record."""
    if name == "N":
        return base
    spec, ck = checkpoint_of(r, name, run_records)
    model, _ = r.reload(spec, ck)
    return model


def test_load_precheck(r, data):
    """Review Gate ruling 2026-12-02, item 5 (V1-I35): before the TEST marker, on the CPU (the GPU clock not open),
    for QA, D1 and D2 the largest TEST batch (batch size x longest sequence, with the batches of the evaluation;
    evaluate.test_load_check) against DEV's, computed here in the same way from the data directory. Only the counts
    are printed. A TEST value above 1.5 x DEV's: stop, the marker is not written, BLOCKED (no stop code; TEST not
    begun; nothing is recorded, as for the other refusals before the marker, V1-I32), report to the Owner. Returns
    the counts."""
    load = E.test_load_check(r.tok, data, r.contract.evaluation)
    r.log("TEST memory pre-check, largest batch as batch size x longest sequence (TEST must be <= %s x DEV): %s" % (
        E.TEST_LOAD_RATIO, "; ".join("%s DEV %d, TEST %d" % (p, x["dev"], x["test"]) for p, x in load.items())))
    over = [p for p, x in load.items() if x["over"]]
    if over:
        raise ProtocolStop(None, "BLOCKED", "TEST not started (no marker written): the largest TEST batch of %s is "
                           "above %s x DEV's (%s); report to the Owner (Review Gate ruling 2026-12-02 item 5)" % (
                               ", ".join(over), E.TEST_LOAD_RATIO,
                               "; ".join("%s DEV %d, TEST %d" % (p, load[p]["dev"], load[p]["test"]) for p in over)))
    return load


def write_test_detail(r, name, ev, synthetic=None):
    rec = {"kind": "test_details", "mode": r.mode.name, "label": r.mode.label, "frozen_commit": r.fz.record.commit,
           "model": name, "units": plain(test_details_rows(ev))}
    if synthetic:
        rec["synthetic"] = synthetic
    return R.write_record(rec, r.res_dir / TEST_DETAILS / ("%s.json" % name), r.root)


def test_evaluate(r):
    """Step 11 (formal): the TEST evaluation once. Before the marker: the code committed, the continuity checks, no
    result or marker (read-only), the TEST authorization (testgate.authorize: fetched, the pushed records and the
    approval of test_generation), ST12 (the inputs and the data directory, data.verify, as at the start of every
    step; the frozen files were checked when this Run was built), ST8, the TEST rows, the committed records step 11
    reads; the TEST memory pre-check (test_load_precheck; Review Gate ruling 2026-12-02, item 5); then on the CPU with
    the GPU clock not open: N loaded and its state_sha256, the marker's models
    (testgate.test_models: N's hash against the pushed N DEV record, IB-47), the checkpoint files
    (check_checkpoint_files) and every checkpoint read and its state_sha256 recomputed (verify_checkpoint_hashes;
    ruling on stage C, item 5); then the ST7 look-ahead of the whole TEST evaluation (ST9; the GPU clock opens), N
    loaded on the GPU with the CPU's state_sha256. testgate.begin_test_evaluation (the approval of
    test_evaluation, ST10 from the committed records, N's hash against the pushed N DEV record, IB-47; the marker
    committed and pushed). Then every model of the marker is loaded and evaluated once with
    evaluate.evaluate_model(split="test") (none of these calls fetches: IB-24); its complete evaluation goes to
    <work>/test_evaluations (outside the repository) and its per-unit values to results/test_details/; the
    computations of step 11 (test_result_content); testgate.finish_test_evaluation commits the result with the
    details (fetched again: HEAD must still be the remote branch's latest commit). Returns (status, actual)."""
    if not r.mode.formal:
        raise ImplementationFail("TEST is evaluated in formal mode only")
    r.code_commit = TG.code_commit(r.root)
    start_checks(r, "test-evaluate")
    refuse_if_test_evaluated(r)
    auth = TG.authorize(r.fz, r.root)
    D.verify(r.fz, r.inputs, r.data_dir)            # ST12 (after the refusals without a stop code: V1-I32)
    r.device_info = r.device_check()
    r.load_data()
    tdir = r.work / TEST_DIR
    data = dict(r.rows, **{n: FZ.read_jsonl(tdir / n) for n in D.TEST_FILES})
    test_load_precheck(r, data)
    recs = {}
    for name, kind in ((TG.SELECTION_REL, "selection_freeze"), (TG.GATE0_REL, "gate0"), (TG.GATE_D_REL, "gate_d"),
                       (MARGIN_REL, "margin"), (PREFLIGHT_REL, "preflight"), (TG.N_DEV_REL, "n_dev")):
        recs[kind], _ = R.committed_json(r.root, name)
    runs = {s.name: R.committed_json(r.root, "%s/runs/%s.json" % (RES, s.name))[0] for s in r.plan}
    r.pre = recs["preflight"]["preflight"]["measured_seconds"]
    cpu_base = cpu_base_model(r)                    # the CPU, the GPU clock not open (ruling on stage C, item 5)
    base_sha = T.state_sha256(cpu_base)
    tip = TG.check_checkout(r.fz, r.root)
    models = TG.test_models(r.fz, r.contract, r.root, tip, recs["selection_freeze"], base_sha)
    check_checkpoint_files(r, models, runs)
    verify_checkpoint_hashes(r, models, runs, cpu_base)
    del cpu_base
    gc.collect()
    full_dir = r.work / TEST_FULL_DIR
    full_dir.mkdir(parents=True, exist_ok=True)
    session, head = None, None
    try:
        r.before_run(test_look_ahead(r, models))
        base = r.base_model()
        gpu_sha = T.state_sha256(base)
        if gpu_sha != base_sha:
            raise ProtocolStop(None, "BLOCKED", "TEST not started (no marker written): N loaded on the device has "
                               "state_sha256 %s, on the CPU %s; report to the Owner" % (gpu_sha, base_sha))
        session = TG.begin_test_evaluation(r.fz, r.contract, auth, data, base_sha, r.root)
        r.log("TEST marker committed and pushed (%s); %d models, each evaluated once" % (session.marker_commit,
                                                                                         len(models)))
        evals, details = {}, []
        for name, m in models.items():
            r.before_run()
            model = model_of(r, name, runs, base)
            ev = E.evaluate_model(model, r.tok, data, r.fz.templates, r.contract.evaluation, r.mode, r.device,
                                  split="test", parts=tuple(m["parts"]),
                                  test={"fz": r.fz, "contract": r.contract, "authorization": auth, "session": session,
                                        "name": name, "repo_root": r.root})
            (full_dir / ("%s.json" % name)).write_text(json.dumps(plain(ev), ensure_ascii=False) + "\n",
                                                       encoding="utf-8")
            details.append(write_test_detail(r, name, ev))
            evals[name] = ev
            if model is not base:
                del model
            gc.collect()
            r.log("TEST %s evaluated (%s)" % (name, ", ".join(m["parts"])))
        del base
        test_facts = r.rows["facts.jsonl"]
        content = test_result_content(r.contract, test_facts, evals, recs["selection_freeze"],
                                      recs["gate0"]["gate0"]["gate0_status"], recs["gate_d"]["gate_d"],
                                      recs["margin"]["margin"]["m"], r.mode)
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


def run_test_evaluate(r):
    """The command test-evaluate (V1-I32). TEST counts as begun by this process when the marker file was absent when
    the command started and is present in the working tree now (begin_test_evaluation may raise after writing it).
    Before that: a refusal without a stop code (the code not committed, the continuity checks, a TEST result or marker
    present, the TEST authorization, a checkpoint file missing or with another size or state_sha256 -- recomputed on
    the CPU, ruling on stage C item 5 --, the TEST memory pre-check -- ruling of 2026-12-02 item 5 --, the checkout
    and commit preconditions) writes nothing (nothing was evaluated;
    the Owner reads the log); a crash writes nothing and is raised -- this includes a committed record that step 11
    reads and that is missing (record.NotCommitted is not a ProtocolStop; IC-52 (a)); a protocol stop with a code (ST7
    look-ahead, ST8, ST9, ST10, ST12 of the inputs or the data directory) writes the experiment record of steps 10-12
    with the stop's status (TEST not begun). Once TEST counts as begun, the experiment record (the stop's status;
    BLOCKED for a crash or a stop without a status) is written whatever happens, and a crash is raised again. A written
    record is committed and pushed unless that commit or push fails (final_record: then it stays in the working tree
    and the failure is logged). The stop names step 11 (V1-I33). The frozen files' ST12 is raised while the Run is
    built, before this function (no record; IC-52 (b)). TestAlreadyEvaluated writes nothing. Returns (completed
    without a stop, status)."""
    status, stop, crash = None, None, None
    marker_before = (r.root / TG.MARKER_REL).exists()
    try:
        status, actual = test_evaluate(r)
        nxt = "run_v1.py termination-check; the data-auditor's termination check (protocol 14); then the Owner " \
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
    this checkout) and a label file."""
    repo, remote = r.out_root, r.work / SMOKE_REMOTE_DIR / "leotree2020" / "OpenMythos.git"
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
    for rel in FZ.FROZEN_FILES + (FZ.PROTOCOL_FROZEN_REL,) + GITIGNORES:
        (repo / rel).parent.mkdir(parents=True, exist_ok=True)
        (repo / rel).write_bytes((r.root / rel).read_bytes())
    (repo / FZ.V1_REL / LABEL_FILE).write_text("%s\nthe CPU smoke test of METRIX E1-V1 (run_v1.py smoke, %s)\n" % (
        M.SMOKE_LABEL, r.started), encoding="utf-8")
    git("add", ".")
    git("commit", "-q", "-m", "SMOKE (not a result): frozen files")
    git("push", "-q", "origin", "HEAD:refs/heads/%s" % r.fz.branch)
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
    """Steps 10-11 in the smoke test (Task Order section 7: only the refusals): (1) the TEST generator, run as
    test-generate runs it, refuses (refusal_reason: a known refusal, not a crash; --out not created); (2) the TEST
    authorization of this repository refuses; (3) evaluate_model(split="test") refuses in smoke mode; (4) the command
    test-evaluate refuses on this host (refusal_reason) and writes nothing into the repository's results directory;
    nowhere under <work> is a TEST file. The reason of each refusal is recorded: on uncommitted code the two commands
    refuse at testgate.code_commit, before the TEST authorization. Raises ImplementationFail when one of them does not
    refuse."""
    out = {}
    before = TG._git(r.root, "status", "--porcelain", "--untracked-files=all", "--", RES).stdout
    gen_out = r.work / "step10_refused_out"
    p = subprocess.run(test_generate_command(r, gen_out), cwd=str(r.root), capture_output=True, text=True,
                       check=False, env=subprocess_env())
    refused, why = refusal_reason(p.returncode, p.stdout, p.stderr)
    out["test_generator"] = dict(why, command=test_generate_command(r, gen_out), returncode=p.returncode,
                                 stdout=p.stdout, stderr=p.stderr[-4000:], out_exists=gen_out.exists(),
                                 refused=refused and not gen_out.exists())
    try:
        TG.authorize(r.fz, r.root)
        out["authorization"] = {"refused": False}
    except (ProtocolStop, ImplementationFail) as e:
        out["authorization"] = {"refused": True, "reason": str(e)}
    model = r.base_model()
    try:
        r.evaluate(model, split="test", parts=("qa",))
        out["evaluate_test"] = {"refused": False}
    except ImplementationFail as e:
        out["evaluate_test"] = {"refused": True, "reason": str(e)}
    del model
    ev_work = r.work / "step11_refused_work"
    cmd = [sys.executable, str(r.root / FZ.V1_REL / "run_v1.py"), "test-evaluate", "--inputs", str(r.inputs),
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


def run_smoke(r, synthetic):
    """The command smoke (module docstring). Returns (completed without a stop, status)."""
    from . import termination as TM
    stop, status, crash, report = None, "NOT_TESTED", None, {}
    init_smoke_repo(r)
    r.code_commit = TG._git(r.root, "rev-parse", "HEAD").stdout.strip()
    try:
        r.device_info = r.device_check()
        steps_1_to_9(r)
        final_record(r, "steps1-9", "NOT_TESTED", actual_of(r), "the smoke test continues with steps 10-11")
        report["refusals"] = smoke_refusals(r)
        report["synthetic_test_stage"] = [r.rel(p) for p in synthetic.test_stage(r, sys.modules[__name__])]
        demo = synthetic.designed_run(r.contract, r.work / "synthetic_checkpoints", r.mode)
        path = r.out_root / synthetic.DEMO_REL
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(plain(demo), ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        r.commit([path], "designed run of protocol 6.4-6.8 and 9.3-9.4 (synthetic)", "the designed run")
        report["designed_run_words"] = plain(demo["outputs"]["words"])
        final_record(r, "steps10-12", "NOT_TESTED", dict(actual_of(r), smoke_refusals=report["refusals"]),
                     "the termination drill (data-auditor) on the smoke repository")
        check = TM.check(r.fz, r.out_root)
        report["termination_self_check"] = check
    except ProtocolStop as e:
        status, stop = e.status or "NOT_TESTED", stop_dict(e)
        r.log("STOP: %s" % e)
    except Exception as e:           # noqa: BLE001 -- the smoke report is written, then the crash is raised
        crash, stop = e, {"code": None, "status": None, "message": "crash: %r" % (e,)}
    rep = {"kind": "smoke_report", "label": M.SMOKE_LABEL, "note": M.SMOKE_GATE_NOTE, "mode": r.mode.name,
           "device_note": M.SMOKE_DEVICE_NOTE, "small_model": r.smoke_model_record,
           "steps_per_pass": r.mode.steps_per_pass, "eval_units": r.mode.eval_units, "stop": stop,
           "steps": {k: {x: v.get(x) for x in ("seconds", "peak_memory_bytes", "peak_memory_kind")}
                     for k, v in r.steps.items()},
           "runs": {n: {"steps_run": len(e["points"]) and e["points"][-1]["step"], "checkpoints": len(e["checkpoints"]),
                        "acq": [str(p["acq"]) for p in e["points"]]} for n, e in r.runs.items()},
           "smoke_recorded_stops": r.smoke_stops, "code_commit": r.code_commit,
           "code_dirty": bool(TG._git(r.root, "status", "--porcelain", "--", *TG.CODE_PATHS).stdout.strip()),
           "repository": str(r.out_root), "remote": str(r.work / SMOKE_REMOTE_DIR / "leotree2020" / "OpenMythos.git"),
           **report}
    path = r.out_root / FZ.V1_REL / "smoke" / "smoke_report.json"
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
