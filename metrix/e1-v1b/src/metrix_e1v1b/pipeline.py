"""Orchestration of METRIX E1-V1B: v1b protocol section 10 (segment T and segments 1-7; steps T, 1-13), run by
metrix/e1-v1b/run_v1b.py.

Implementation Task Order V1.0 (E1-V1B) section 1.2 (a-k); v1b protocol sections 10 (the steps and "分段执行与提前停止":
every segment's records committed and pushed at its end before the next segment; the program decides the early ends
from a_q alone and does not wait between segments), 6.3-6.9 (checks, s_t, L selection, selection freeze record), 7.5
(G-D5 over the s_t evaluations), 9 (Gate 0 on F@d0, Gate M, D2c, final status), 12 (compute, ST7, ST11), 13 (ST1-ST22),
14 (records, reported values, termination check), 16 (approvals). Copied from metrix/e1-v1/src/metrix_e1v1/pipeline.py
(commit a8de7a43; SUBMISSION_NOTE.md) and rewritten; the parts kept from v1 keep their rulings: Review Gate ruling on
stage B, 2026-11-29 (item 3, IB-24: between the TEST marker and the TEST result nothing fetches; item 7, IB-55: ST3
stops all further training; item 8, IB-47: N's hash in the TEST marker is the one of the pushed N DEV record), on
stage C (item 5: every TEST checkpoint's state_sha256 recomputed on the CPU before the marker), of 2026-12-02 (items
3b, 4, 5: V1-I34, V1-I35).

Commands (run_v1b.py; every command prints RESULT: PASS / RESULT: FAIL, exit 0 only on PASS):
  gpu-trial       segment T (10 step T; not part of the formal run): on the machine of the formal run, after the
                  Owner's approval of the rental and H (event gpu_rental) is pushed: the non-TEST data generated into
                  <work>/gpu_trial/data and checked against the reference hashes; seed 909, the four trial arms (F 3e-5,
                  L 1e-4, L 3e-4, A 1e-4) for 12 steps each with checks at 3, 6, 9, 12 and a forced save + full DEV
                  evaluation after the check at 6; the F trial checkpoint reloaded (state_sha256) and the TEST
                  evaluation code run on the DEV files; every part's CUDA peaks and seconds; ST20. Its own GPU clock
                  (<work>/gpu_trial/gpu_clock.json; not counted in H). gpu_trial/trial_record.json and
                  gpu_trial/gpu_clock.json committed and pushed (a redo on another machine: gpu_trial/redo_<nn>/, with
                  the nn-th pushed approval of gpu_trial_redo; never on a machine that already ran a trial). --smoke: on
                  the CPU with the smoke model, into a throw-away smoke repository.
  formal          segments 1-7 on the A100: step 1 (the device full name and host name must be those of the last
                  passing GPU trial record), 2-5 (segment 1), 6-7 (segment 2), 7a (segment 3), 8 F / A / L (segments
                  4-6; method early end, ST21, ST22), 9 (segment 7: the selection freeze record); each run's record
                  committed right after the run, each segment's records (with copies of the GPU clock and device
                  ledger) committed and pushed at its end; then the experiment record of steps 1-9. It stops after
                  step 9 (the Owner's TEST approvals follow; the program never waits for input).
  smoke           the CPU smoke test: segment T and segments 1-7 with the smoke model and reductions; the checks'
                  a_q are designed values (synthetic.smoke_acquisition; smoke only, labelled) so that every segment and
                  the TEST stage are reached; the TEST commands only as refusals; the synthetic TEST stage; the second
                  experiment record and the termination self-check.
  test-generate   step 10 (as v1; refused while an interpretation is PENDING or the selection freeze record names
                  ST21 / ST22 or an empty TEST list).
  test-evaluate   step 11 (as v1: V1-I35 pre-check, every checkpoint's state_sha256 recomputed on the CPU before the
                  marker, TEST evaluated once, no git operation between the marker and the result), then step 12.
  termination-check  step 13, the Executor's self-check (termination.check).

Directories. <work> (outside the repository) holds the data files, the checkpoints, the preflight checkpoint, the
device ledger and the GPU clock (formal), <work>/gpu_trial/ (the trial's data, checkpoints and clock), the TEST files
and the complete TEST evaluations (formal; no TEST content is committed). Formal records go to the repository's
results directory (the GPU trial's to gpu_trial/); smoke records to <work>/smoke_repo/metrix/e1-v1b/.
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
from .errors import ImplementationFail, ProtocolStop, ST12Error

DATA_DIR, CHECKPOINT_DIR, PREFLIGHT_DIR, TEST_DIR = "data", "checkpoints", "preflight", "test"
TRIAL_DIR = "gpu_trial"                        # <work>/gpu_trial: the GPU trial's data, checkpoints and clock
TEST_FULL_DIR = "test_evaluations"              # formal: the complete TEST evaluations, outside the repository
SMOKE_REPO_DIR, SMOKE_REMOTE_DIR = "smoke_repo", "smoke_remote"
DEVICE_LEDGER, GPU_CLOCK = "device_ledger.json", "gpu_clock.json"
LABEL_FILE = "LABEL.txt"
SMOKE_RECORDED_STOPS = ("ST2", "ST3", "ST4", "ST5", "ST11", "ST18")    # read result values, timings or this disk
RES = R.RESULTS_REL
TRIAL_REL = R.GPU_TRIAL_REL
STEP1_REL = RES + "/step1_record.json"
PREFLIGHT_REL = RES + "/preflight_record.json"
MARGIN_REL = RES + "/margin_record.json"
LSEL_REL = RES + "/l_selection_record.json"
TEST_DETAILS = "test_details"
V1_RUNS_REL = FZ.V1_REL + "/results/runs"      # the v1 rerun's run records (protocol V, determinism; report only)
V1_EQUALITY_STEPS = (30, 60, 90, 120, 180)     # TARGET_SPACE.json reported_values (selection freeze, v1_equality)
# The ignore rules of this repository, copied into the smoke repository so that its commits meet the same rules as the
# formal ones (the root .gitignore ignores every directory named "runs"; metrix/e1-v1b/.gitignore re-includes
# results/runs/).
GITIGNORES = (".gitignore", FZ.V1B_REL + "/.gitignore")
SMOKE_GIT = ["-c", "user.name=metrix-smoke", "-c", "user.email=metrix-smoke@invalid", "-c", "commit.gpgsign=false"]

# Per-unit fields of the committed results (protocol 14: every per-unit value; no question, window or item text, no
# token ids). D2 rows carry the index (0-3) of the correct option on DEV and on TEST (V1-I30).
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
    metric (D1 dNLL, PPL_degradation%, Acc_D2, D2) and D2c (v1b 7.1, report only); for N itself (`n` None) the D1
    levels, Acc_D2 and Acc_c. Exact fractions stay fractions. Returns (summary, stats.fact_summary)."""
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
    if "d2" in ev:
        out["acc_c"] = S.d2c_acc(ev["d2"])["acc_c"]
        if n is not None:
            out["d2c"] = S.d2c_damage(ev["d2"], n[0]["d2"])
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


def iso_checks(checks):
    """[(q, a_q)] (exact) of a run's check records (iso.seed_status, iso.ends_method, iso.l_selection read only
    these)."""
    return [(c["step"], ISO.exact(c["a_q"])) for c in checks]


def run_name(method, seed):
    return T.RunSpec(method, seed).name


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
        self.fz = FZ.load(self.root)                    # ST12 (2): PROTOCOL_FROZEN, the five files, v1's protocol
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
        self.runs = {}                                  # run name -> entry (Run.train)
        self.leakage = None
        self.records = {}                               # record file name -> written path
        self.steps = {}
        self.smoke_stops = []
        self.written, self.uncommitted = [], []
        self.code_commit = None
        self.step1_started = False
        self.current_step = None                        # the step in progress (the stop step of a stop; V1-I33)
        self.approvals = {}
        self.l_selection = None                         # iso.l_selection of step 7a
        self.not_run = {}                               # method -> {seed: iso.not_run_status}
        self.early_end = []                             # method early ends (section 10 c)
        self.segments = []                              # segment ends of this command
        self.smoke_acq = None                           # smoke only: designed a_q (synthetic.smoke_acquisition)
        self.trial_record = None                        # step 1: the last passing GPU trial record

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
        prefix = "metrix: E1-V1B %s" % ("formal" if self.mode.formal else "SMOKE (not a result)")
        head = TG.commit_paths(self.fz, self.out_root, changed, "%s %s" % (prefix, message), what) if changed else None
        for x in paths:
            if x in self.uncommitted:
                self.uncommitted.remove(x)
        self.log("%s: %s" % (what, "committed and pushed %s" % head if head else "equal to HEAD, nothing to commit"))
        return head

    def precommit(self, what):
        TG.check_commit_preconditions(self.fz, self.out_root, what)

    def clock_copies(self):
        """v1b protocol 14 / Task Order 1.2j: copies of <work>/gpu_clock.json and <work>/device_ledger.json as
        results/gpu_clock.json and results/device_ledger.json (byte copies). Smoke: labelled stand-ins (no GPU clock
        or device ledger on the CPU). Returns the paths written."""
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

    def end_segment(self, seg, note=""):
        """Section 10 a: the end of segment `seg`: every record of the segment (each run's record was committed after
        its run) and the copies of the GPU clock and the device ledger committed and pushed. The program goes on to
        the next segment at once (it never waits)."""
        paths = self.clock_copies() + [x for x in self.uncommitted]
        self.commit(paths, "segment %s end%s" % (seg, " (%s)" % note if note else ""), "the segment %s records" % seg)
        self.segments.append({"segment": seg, "ended_utc": utc(), "note": note,
                              "gpu_seconds": self.clock.used() if self.clock is not None else None})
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

    def step_start(self, k, key=None):
        """ST12 before every step: PROTOCOL_FROZEN, the five frozen files and v1's protocol (frozen.load), from step 2
        on also the inputs and the whole data directory (data.verify); ST13: no TEST file in the data or TEST directory
        before the selection freeze record is committed and pushed; the commit and push preconditions. `key`: the
        bookkeeping key of the step (step 8 has one per method)."""
        self.current_step = k
        self.fz = FZ.load(self.root)
        if k != 1:
            D.verify(self.fz, self.inputs, self.data_dir)
        self.st13_scan()
        self.precommit("the step %s record" % k)
        self.step1_started = True
        if torch.device(self.device).type == "cuda":
            torch.cuda.reset_peak_memory_stats()
        self.steps[key or k] = {"step": k, "started_utc": utc(), "t0": time.perf_counter()}
        self.current_key = key or k
        self.log("step %s: ST12 passed" % (key or k))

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
        """Reset the CUDA peak memory counters within the current step (the preflight's per-method windows, V1-I34);
        the step's peak so far is kept for step_info."""
        st = self.steps[self.current_key]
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

    def run_seconds(self, spec):
        """ST7 look-ahead of a training run from the preflight timings (0 before the preflight): the base model
        loaded and, at their upper bounds, the run's steps at the preflight's per-step time of its code path (t_F,
        t_L, t_A), its checks (76 for a two-stage run, at t_chk), its full DEV evaluations and saves (2 for a main
        run, 1 for F@d0, S, Y, Z0, P+). V1B-I9."""
        if self.pre is None:
            return 0.0
        m = self.contract.methods[spec.method]
        checks = self.contract.iso.max_checks if m.checks == "two_stage" else 0
        evals = {"s_t": len(self.contract.iso.targets), "end": 1}.get(m.full_eval, 0)
        return (self.pre["t_load"] + m.max_steps * self.pre["t_%s" % spec.code] + checks * self.pre["t_chk"]
                + evals * (self.pre["t_ev"] + self.pre["t_save"]))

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
        return self.load_base(self.device)

    def load_base(self, device):
        """The base model on `device` without touching the GPU clock (base_model, the GPU trial, the CPU check)."""
        mdir = MD.model_dir(self.inputs)
        if self.mode.formal:
            if self.model_files is None:
                self.model_files = MD.check_model_dir(self.fz, mdir, weights=True)
            return T.load_model(mdir, device)
        cfg, rec = MD.smoke_config(self.fz, self.inputs)
        self.smoke_model_record = rec
        return MD.smoke_model(cfg, device)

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

    def summary(self, ev, split="DEV"):
        return eval_summary(self.contract, self.facts, ev, None if ev is self.n_ev else (self.n_ev, self.n_fs), split)

    def acquisition_check(self, spec, event):
        """Protocol 6.3: the learning-quantity check of `event` (evaluate.acquisition_check: Acc(DEV-QA, learned),
        exact) with the Score of every learned fact. Smoke with a designed sequence (smoke_acq): the measured value is
        kept as a_q_measured and the designed value is the a_q the schedule reads (synthetic.smoke_acquisition; smoke
        only, refused in formal mode; V1B-I6)."""
        out = E.acquisition_check(event["model"], self.tok, self.rows, self.contract.evaluation, self.mode,
                                  self.device)
        rec = {"a_q": out["a_q"], "fact_scores": out["fact_scores"]}
        if self.smoke_acq is not None:
            if not self.mode.smoke:
                raise ImplementationFail("designed check values exist in smoke mode only")
            from . import synthetic as SYN
            rec.update(a_q_measured=out["a_q"], a_q=self.smoke_acq(spec, event["step"]), designed=SYN.SMOKE_ACQ_NOTE)
        return rec

    # -- one training run
    def train(self, spec, record=True):
        """One training run of the plan (protocol 4, 6.3, 6.7, 11; train.train_run): the checks (Run.
        acquisition_check), and at every s_t of a main run and at the end of F@d0, S, Y, Z0, P+ the checkpoint saved
        (ST18 before every save) and one full DEV evaluation in place (S: with its own mapping). Runs of section 10
        step 6 and later need the MARGIN_RECORD guard (ST15). With `record`, the run record results/runs/<run>.json
        is written, committed and pushed right away (the L selection's runs go to the step 7a record instead).
        Returns the run's entry."""
        self.before_run(self.run_seconds(spec))
        model = self.base_model()
        base_sha = T.state_sha256(model)
        if base_sha != self.n_sha:
            raise ImplementationFail("%s: the base model's state_sha256 %s is not N's %s" % (spec.name, base_sha,
                                                                                            self.n_sha))
        evaluations = {}

        def on_event(event):
            kind = event["kind"]
            if kind == "check":
                return self.acquisition_check(spec, event)
            if kind in ("s_t", "end"):
                ck = T.save_checkpoint(event["model"], spec, event["step"], self.ckpt_dir,
                                       base_state_sha256=base_sha if spec.code == "L" else None,
                                       disk_check=self.disk_check)
                evaluations[event["step"]] = self.evaluate(event["model"], with_s_mapping=spec.method == "S")
                return {"checkpoint": ck}
            raise ImplementationFail("%s: unexpected event %r" % (spec.name, kind))

        self.label_dir(self.ckpt_dir)
        guard = self.margin if spec.method in T.STEP6_METHODS else None
        res = T.train_run(model, self.tok, self.rows, spec, self.contract, self.mode, self.device, on_event=on_event,
                          margin=guard)
        a_of = {c["step"]: c["a_q"] for c in res.checks}
        evals = []
        for e in res.events:
            ev = evaluations[e["step"]]
            summ, _ = self.summary(ev)
            item = {"kind": e["kind"], "step": e["step"], "targets": e.get("targets"), "accounting": e["accounting"],
                    "event_seconds": e["event_seconds"], "checkpoint": e["checkpoint"], "summary": summ,
                    "units": unit_rows(ev), "_evaluation": ev}
            if e["kind"] == "s_t":
                # protocol 6.4 rule 8: the full evaluation's Acc(DEV-QA, learned) beside a_{s_t} (report only)
                item.update(a_s_t=a_of[e["step"]], acq_full_evaluation=summ["acq"],
                            full_minus_check_report_only=summ["acq"] - a_of[e["step"]])
            evals.append(item)
        ckpts = [x["checkpoint"] for x in evals]
        acct = T.accounting(self.contract, res, res.params_forward, res.steps_run)
        checks = [{k: v for k, v in c.items() if k not in ("kind",)} for c in res.checks]
        rec = {"run": spec.name, "method": spec.method, "seed": spec.seed, "learning_rate": res.learning_rate,
               "config": self.contract.methods[spec.method], "steps_run": res.steps_run,
               "steps_per_pass": res.steps_per_pass, "warmup_steps": res.warmup_steps, "trainable": res.trainable,
               "params_forward": res.params_forward, "notes": res.notes, "q0": res.q0, "stop_step": res.stop_step,
               "stop_reason": res.stop_reason, "frozen_sha256_before": res.frozen_sha256_before,
               "frozen_sha256_after": res.frozen_sha256_after, "base_state_sha256": base_sha,
               "device_name": self.device_name, "finite": True, "log": res.log, "checks": checks,
               "evaluations": [{k: v for k, v in x.items() if not k.startswith("_")} for x in evals],
               "accounting": acct, "checkpoints": ckpts}
        entry = {"spec": spec, "checks": checks, "iso_checks": iso_checks(checks), "evaluations": evals,
                 "checkpoints": ckpts, "accounting": acct, "result": res, "content": rec, "record": None}
        if record:
            path = self.write("runs/%s.json" % spec.name, "run", rec)
            self.commit([path], "run record %s (protocol 10)" % spec.name, "the run record %s" % spec.name)
            entry["record"] = path
        self.runs[spec.name] = entry
        del model
        gc.collect()
        if torch.device(self.device).type == "cuda":
            torch.cuda.empty_cache()
        self.log("%s: %d steps; checks %s; %d checkpoints saved" % (
            spec.name, res.steps_run, ["%d:%s" % (c["step"], c["a_q"]) for c in checks], len(ckpts)))
        return entry

    def reload(self, spec, ck):
        """Reload a saved checkpoint (train.reload_checkpoint) on the device and return it with its state_sha256 (C1
        ruling 3: a checkpoint's hash does not change by saving and reloading)."""
        model, sha = T.reload_checkpoint(ck["path"], self.base_model, self.contract, spec, self.mode)
        return model.to(self.device), sha

    def specs(self, *methods):
        return [s for s in self.plan if s.method in methods]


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
    """The device full name and the host name of this machine (v1b 10 step T and step 1: "同一台机器" = both equal).
    Smoke: the CPU."""
    info = CP.device_info() if r.mode.formal else None
    return {"device_name": info["name"] if info else "cpu (smoke)", "hostname": socket.gethostname(),
            "total_memory": info["total_memory"] if info else None}


def same_machine(rec, here):
    d = rec.get("device") or {}
    return d.get("name") == here["device_name"] and d.get("hostname") == here["hostname"]


def trial_target(r, here):
    """Where this GPU trial's record goes, after the rules of 10 step T: never twice on one machine (refused, BLOCKED,
    no stop code, whatever the earlier trial's decision); the first trial in gpu_trial/; the n-th redo (another
    machine) in gpu_trial/redo_<nn>/ and only with n pushed approvals of gpu_trial_redo (one per redo; formal)."""
    done = trial_records(r)
    if any(same_machine(rec, here) for _, rec in done):
        raise ProtocolStop(None, "BLOCKED", "a GPU trial already ran on this machine (%s, %s): one trial per machine; "
                           "no redo on the same machine (v1b 10 step T, ST20)" % (here["device_name"],
                                                                                   here["hostname"]))
    if not done:
        return r.out_root / TRIAL_REL, None
    if r.mode.formal:
        AP.require_count(r.root, AP.EVENT_GPU_TRIAL_REDO, r.fz.branch, len(done))
    return r.out_root / TRIAL_REL / ("redo_%02d" % len(done)), len(done)


class TrialParts:
    """The GPU trial's per-part measurements (10 step T): before a part the CUDA peak counters are reset (after a
    synchronize), after it the peaks and the seconds are read (after a synchronize). On the CPU the peaks are None."""

    def __init__(self, device, clock, cap_seconds):
        self.device, self.clock, self.cap = device, clock, cap_seconds
        self.parts = []

    def run(self, name, fn, arm=None, step=None):
        CP.reset_memory_peaks(self.device)
        sync(self.device)
        t0 = time.perf_counter()
        out = fn()
        sync(self.device)
        self.parts.append({"part": name, "arm": arm, "step": step, "seconds": time.perf_counter() - t0,
                           "memory": CP.memory_peaks(self.device)})
        return out

    def add(self, name, seconds, memory, arm=None, step=None):
        self.parts.append({"part": name, "arm": arm, "step": step, "seconds": seconds, "memory": memory})

    def time_check(self, next_seconds):
        """ST20: the trial's GPU time would exceed 0.5 h."""
        if self.clock is not None and self.clock.used() + next_seconds > self.cap:
            raise STP.Stop("ST20", "BLOCKED", "", "the GPU trial's GPU time %.0f s + %.0f s would exceed %.0f s" % (
                self.clock.used(), next_seconds, self.cap))


def run_gpu_trial(r):
    """Segment T (v1b 10 step T; module docstring). Writes and commits the trial record and the trial's GPU clock;
    returns the record. Every exception or non-finite value inside the trial, a part over the memory bound, a reload
    with another state_sha256, data hashes other than the reference, or the trial's GPU time over 0.5 h is a problem
    of ST20; with a problem the record is committed and ST20 is raised (BLOCKED)."""
    c, gt = r.contract, r.contract.gpu_trial
    here = this_machine(r)
    target, redo = trial_target(r, here)
    tdir = r.work / TRIAL_DIR
    if (tdir / GPU_CLOCK).exists() or (tdir / DATA_DIR).exists():
        raise ProtocolStop(None, "BLOCKED", "%s already holds a GPU trial: use a fresh --work" % tdir)
    tdir.mkdir(parents=True, exist_ok=True)
    clock = CP.GpuClock(tdir / GPU_CLOCK) if r.mode.formal else None
    parts = TrialParts(r.device, clock, gt.hours_cap * 3600.0)
    saved = (r.data_dir, r.ckpt_dir, r.rows, r.eval_rows, r.tok)
    r.data_dir, r.ckpt_dir = tdir / DATA_DIR, tdir / CHECKPOINT_DIR
    problems, runs, data_hashes, reload_info, test_path, n_sha = [], {}, None, None, None, None
    try:
        try:
            files, _ = D.generate(r.fz, r.inputs)       # ST12 inside: the reference hashes of protocol 2
            D.write(files, r.data_dir)
            r.label_dir(r.data_dir)
            data_hashes = {"content": r.fz.check_data_dir(r.data_dir), "files": D.file_hashes(r.data_dir)}
        except ST12Error as e:
            raise STP.Stop("ST20", "BLOCKED", "", "trial data hash differs from the reference: %s" % e) from e
        r.load_data()
        r.label_dir(r.ckpt_dir)
        if clock is not None:
            clock.open()
        base = parts.run("base load", lambda: r.load_base(r.device))
        n_sha = T.state_sha256(base)
        del base
        trial_f = None
        for spec in T.trial_plan(c):
            # ST20 look-ahead: the next arm at the mean GPU seconds of the arms so far (0 before the first)
            parts.time_check(clock.used() / len(runs) if (runs and clock is not None) else 0.0)
            gc.collect()
            E.release_device_cache(r.device)
            model = parts.run("base load", lambda: r.load_base(r.device), arm=spec.name)
            evaluations = {}

            def on_event(event, spec=spec, evaluations=evaluations):
                kind = event["kind"]
                if kind == "check":
                    out = parts.run("learning-quantity check", lambda: E.acquisition_check(
                        event["model"], r.tok, r.rows, c.evaluation, r.mode, r.device), arm=spec.name,
                        step=event["step"])
                    return {"a_q": out["a_q"], "fact_scores": out["fact_scores"]}
                if kind == "forced":
                    ck = parts.run("forced save", lambda: T.save_checkpoint(
                        event["model"], spec, event["step"], r.ckpt_dir,
                        base_state_sha256=n_sha if spec.code == "L" else None, disk_check=r.disk_check),
                        arm=spec.name, step=event["step"])
                    ev = parts.run("full DEV evaluation", lambda: r.evaluate(event["model"]), arm=spec.name,
                                   step=event["step"])
                    evaluations[event["step"]] = ev
                    return {"checkpoint": ck}
                raise ImplementationFail("trial: unexpected event %r" % kind)

            res = T.train_run(model, r.tok, r.rows, spec, c, r.mode, r.device, on_event=on_event, step_memory=True)
            for e in res.log:
                parts.add("training step", e["step_seconds"], e.get("memory"), arm=spec.name, step=e["step"])
            runs[spec.name] = {"learning_rate": res.learning_rate, "steps_run": res.steps_run,
                               "checks": [{k: v for k, v in x.items() if k != "kind"} for x in res.checks],
                               "events": [{k: v for k, v in x.items() if k != "kind"} for x in res.events],
                               "log": res.log, "notes": res.notes,
                               "frozen_sha256": [res.frozen_sha256_before, res.frozen_sha256_after]}
            if spec.code == "F":
                trial_f = (spec, res.events[0]["checkpoint"])
            del model
            gc.collect()
            E.release_device_cache(r.device)
        spec, ck = trial_f
        model, sha = parts.run("reload", lambda: T.reload_checkpoint(ck["path"], lambda: r.load_base(r.device),
                                                                     c, spec, r.mode), arm=spec.name)
        reload_info = {"checkpoint": ck, "state_sha256_reloaded": sha, "equal": sha == ck["state_sha256"]}
        if not reload_info["equal"]:
            problems.append("the F trial checkpoint has state_sha256 %s after the reload, %s saved" % (
                sha, ck["state_sha256"]))
        model = model.to(r.device)
        ev = parts.run("TEST-code-path evaluation", lambda m=model: E.trial_test_code_path(
            m, r.tok, r.rows, r.fz.templates, c.evaluation, r.mode, r.device), arm=spec.name)
        summ, _ = eval_summary(c, r.eval_rows["facts.jsonl"], ev, None, "TEST")
        test_path = {"files": ev["files"], "parts": ev["parts"], "summary": summ,
                     "note": "the TEST evaluation code on the DEV files; no TEST file read, no marker, no TEST gate"}
        del model
    except STP.Stop as e:
        problems.append(str(e))
    except Exception as e:           # noqa: BLE001 -- v1b 10 step T: any exception or non-finite value is ST20
        problems.append("exception: %r" % (e,))
    finally:
        if clock is not None and clock._state()["open"] is not None:
            clock.close()
        r.data_dir, r.ckpt_dir, r.rows, r.eval_rows, r.tok = saved
    total = here["total_memory"]
    over = CP.trial_memory_check(parts.parts, total, gt.memory_fraction)
    if over:
        problems.append("max_memory_reserved above %s x total memory in %s" % (gt.memory_fraction, sorted(set(over))))
    used = clock.used() if clock is not None else None
    if used is not None and used > gt.hours_cap * 3600.0:
        problems.append("the trial's GPU time %.0f s exceeds %.1f h" % (used, gt.hours_cap))
    decision = {"result": "BLOCKED" if problems else "PASS", "stop": "ST20" if problems else None,
                "problems": problems, "memory_bound_fraction": str(gt.memory_fraction),
                "memory_measured": total is not None, "gpu_hours_cap": gt.hours_cap,
                "note": "not evidence for any conclusion (v1b 10 step T)"}
    rec = {"parts": parts.parts, "device": {"name": here["device_name"], "total_memory": total,
                                            "hostname": here["hostname"]},
           "decision": decision, "gpu_seconds": used, "redo": redo, "seed": gt.seed, "runs": runs,
           "reload": reload_info, "test_code_path": test_path, "data_hashes": data_hashes,
           "base_state_sha256": n_sha, "code_commit": r.code_commit,
           "environment": R.environment(r.fz, here["device_name"], r.determinism, None, r.approvals)}
    target.mkdir(parents=True, exist_ok=True)
    path = r.write("trial_record.json", "gpu_trial", rec, directory=target)
    paths = [path]
    if clock is not None:
        (target / GPU_CLOCK).write_bytes(clock.path.read_bytes())
        paths.append(target / GPU_CLOCK)
    else:
        (target / GPU_CLOCK).write_text(json.dumps({"label": M.SMOKE_LABEL, "note": "smoke: no GPU clock"}) + "\n",
                                        encoding="utf-8")
        paths.append(target / GPU_CLOCK)
    r.commit(paths, "GPU trial record (segment T; %s)" % decision["result"], "the GPU trial record")
    r.log("GPU trial: %s%s" % (decision["result"], "; " + "; ".join(problems) if problems else ""))
    STP.st20(r.fz, r.contract, problems)
    return rec


def require_trial_machine(r):
    """Step 1 (v1b 10 step 1): the device full name and the host name must equal those of the last passing GPU trial
    record; otherwise this step is not executed (BLOCKED, no stop code): redo step T on this machine (approval
    gpu_trial_redo), then step 1. step1 calls it before step 1 begins (V1B-I18), so a different machine stops the
    command before anything is written: the experiment record stays in <work> (final_record), nothing is committed.
    Returns {"record": rel, "sha256", "device", "same_machine": True}."""
    recs = [(rel, rec) for rel, rec in trial_records(r) if (rec.get("decision") or {}).get("result") == "PASS"]
    if not recs:
        raise ProtocolStop(None, "BLOCKED", "no passing GPU trial record is committed: step 1 needs segment T first "
                           "(v1b 10 step T)")
    rel, rec = recs[-1]
    here = this_machine(r)
    if not same_machine(rec, here):
        raise ProtocolStop(None, "BLOCKED", "this machine (%s, %s) is not the one of the last passing GPU trial %s "
                           "(%s, %s): redo step T here (approval gpu_trial_redo), then step 1 (v1b 10 step 1)" % (
                               here["device_name"], here["hostname"], rel, rec["device"]["name"],
                               rec["device"]["hostname"]))
    _, sha = R.committed_json(r.out_root, rel)
    return {"record": rel, "sha256": sha, "device": rec["device"], "this_machine": here, "same_machine": True}


# --------------------------------------------------------------------------------------------------- steps 1-9

def step1(r):
    """Section 10 step 1: environment and provenance; the device full name and host name against the last passing
    GPU trial (require_trial_machine); the non-TEST data generated on the CPU and checked against the reference hashes
    (ST12); the DEV part of L1-L8 (ST1). The device check (ST8) ran at the start of the command. The machine check
    runs before step 1 begins (V1B-I18): a different machine stops the command as a stop before step 1."""
    trial = require_trial_machine(r)
    r.step_start(1)
    if r.mode.formal:                   # V1B-I18: the first record of the device full name (ST9)
        if r.ledger.recorded() is None:
            r.ledger.record_first(trial["this_machine"]["device_name"])
        r.ledger.check(r.fz, r.contract, trial["this_machine"]["device_name"])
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
           "device": {"info": r.device_info, "gpu_trial": trial}, "smoke_model": r.smoke_model_record,
           "code_commit": r.code_commit}
    try:
        r.stop_check(STP.st1, r.fz, r.contract, r.leakage)
    except STP.Stop as e:
        finish_step(r, "step1_record.json", "step1", dict(rec, stopped=stop_dict(e)), "step 1 record (stop ST1)")
        raise
    finish_step(r, "step1_record.json", "step1", rec, "step 1 record (non-TEST data hashes, L1-L8 DEV, machine)")


def stop_dict(e):
    return {"code": e.stop, "status": e.status, "message": str(e)}


def finish_step(r, name, kind, rec, message, extra=()):
    k = r.current_key
    path = r.write(name, kind, dict(rec, step_info=r.step_info(k)))
    r.records[name] = path
    r.commit(list(extra) + [path], message, "the step %s record" % k)
    r.log("step %s done in %.1f s" % (k, r.steps[k]["seconds"]))
    return path


def preflight_probe(r):
    """V1-I34 as v1b 10 step 2 states it: the on_event callback of a preflight run of F, L or A. train.train_run
    calls it after the 20th step, first with "check" (the learning-quantity check, timed: its event seconds are the
    run's t_chk candidate), then with "preflight" (one complete DEV evaluation on the code path of an s_t), each on the
    guarded event path (the last step's tensors and the gradients released, the cache emptied, eval mode, no_grad, the
    random-stream and optimizer checks around it). It reads the CUDA peaks of the model load and steps, of the check
    and of the evaluation (compute.memory_peaks, None on the CPU); the GPU clock is open."""
    result = {}

    def probe(event):
        if event["kind"] == "check":
            result["steps"] = CP.memory_peaks(r.device)
            r.reset_peaks()
            out = E.acquisition_check(event["model"], r.tok, r.rows, r.contract.evaluation, r.mode, r.device)
            sync(r.device)
            result["check"] = CP.memory_peaks(r.device)
            r.reset_peaks()
            return {"a_q": out["a_q"]}
        if event["kind"] == "preflight":
            r.evaluate(event["model"])
            sync(r.device)
            result["evaluation"] = CP.memory_peaks(r.device)
            result["step"] = event["step"]
            return {}
        raise ImplementationFail("preflight: unexpected event %r" % event["kind"])
    probe.result = result
    return probe


def step2(r):
    """Section 10 step 2, preflight (ST11): F, L (rate 1e-4), A each the first 20 steps (formal: preflight mode on
    the A100; smoke: the smoke reductions with the preflight's step count, mode.smoke_preflight_mode), timed as
    protocol 12 states (steps 2-20); after step 20 one learning-quantity check each (t_chk = the largest of the three
    event seconds) and one complete DEV evaluation on the s_t code path, with the CUDA peaks of the steps, the check
    and the evaluation (preflight_probe); one base load, N's full DEV evaluation, one full checkpoint saved with its
    state_sha256 and reloaded with its state_sha256; G = the GPU seconds so far. E by the frozen formula
    (compute.st11_estimate). After ST11: if for F, L or A max_memory_reserved exceeds 0.80 of the device's total
    memory (compute.preflight_memory_check), the record is committed with the stop and the run stops, BLOCKED without
    a stop code, before any training (V1-I34)."""
    r.step_start(2)
    pmode = M.preflight_mode(r.contract) if r.mode.formal else M.smoke_preflight_mode(r.mode, r.contract)
    if r.contract.compute.preflight_memory_fraction != CP.PREFLIGHT_MEMORY_FRACTION:
        raise ImplementationFail("the preflight memory bound differs from TARGET_SPACE.json")
    r.before_run()
    t0 = time.perf_counter()
    model = r.base_model()
    sync(r.device)
    t_load = time.perf_counter() - t0
    del model
    runs, ck = {}, None
    d = r.work / PREFLIGHT_DIR
    r.label_dir(d)
    seed = r.contract.training_seeds[0]
    windows, t_chk = {}, {}
    for method in T.PREFLIGHT_METHODS:
        spec = T.RunSpec(method, seed, r.contract.preflight_l_lr if method == "L" else None)
        gc.collect()
        E.release_device_cache(r.device)        # as before every formal run (Run.train empties the cache after one)
        r.reset_peaks()
        model = r.base_model()
        probe = preflight_probe(r)
        res = T.train_run(model, r.tok, r.rows, spec, r.contract, pmode, r.device, on_event=probe)
        per_step, mean = CP.step_seconds(res.log)
        windows[method] = {k: probe.result.get(k) for k in ("steps", "check", "evaluation")}
        t_chk[method] = res.checks[0]["event_seconds"]
        runs[method] = {"steps": res.steps_run, "learning_rate": res.learning_rate, "per_step_seconds": per_step,
                        "mean_seconds_steps_2_on": mean, "fact_tokens": res.fact_tokens,
                        "anchor_tokens": res.anchor_tokens, "check": {"after_step": res.checks[0]["step"],
                                                                      "event_seconds": t_chk[method],
                                                                      "a_q": res.checks[0]["a_q"]},
                        "in_training_evaluation": dict(windows[method], after_step=probe.result.get("step"),
                                                       seconds=res.events[0]["event_seconds"])}
        if method == "F":               # t_save: the trained F model saved as a full float32 checkpoint with its hash
            ck = T.save_checkpoint(model, spec, res.steps_run, d, disk_check=r.disk_check)
            ck_spec = spec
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
    model, sha = r.reload(ck_spec, ck)
    sync(r.device)
    t_reload = time.perf_counter() - t0
    if sha != ck["state_sha256"]:
        raise ImplementationFail("preflight checkpoint: state_sha256 %s after reload, %s saved" % (sha, ck["state_sha256"]))
    del model
    gc.collect()
    g = r.clock.used() if r.clock is not None else 0.0
    measured = {"G": g, "t_load": t_load, "t_F": runs["F"]["mean_seconds_steps_2_on"],
                "t_L": runs["L"]["mean_seconds_steps_2_on"], "t_A": runs["A"]["mean_seconds_steps_2_on"],
                "t_chk": max(t_chk.values()), "t_ev": t_ev, "t_save": t_save, "t_reload": t_reload}
    hours, est = CP.st11_estimate(r.contract, measured)
    r.pre = dict(measured)
    memory = CP.preflight_memory_check(windows, CP.total_memory(r.device), r.contract.compute.preflight_memory_fraction)
    pre = {"label": pmode.label, "mode": pmode.name, "runs": runs, "measured_seconds": measured,
           "t_chk": dict(t_chk, max=measured["t_chk"]), "estimate": est, "estimate_hours": hours,
           "st11_bound_hours": est["bound_hours"], "checkpoint": ck,
           "peak_memory_bytes": max(CP.peak_memory_bytes(r.device), r.steps[2].get("peak_before_reset", 0)),
           "memory_check": memory}
    r.log("preflight (%s): t_F %.4f t_L %.4f t_A %.4f s/step, t_chk %.2f s, t_ev %.1f s, t_load %.1f s, t_save %.1f s, "
          "t_reload %.1f s, G %.0f s; E = %.3f h (ST11 bound %g h)" % (
              pmode.name, measured["t_F"], measured["t_L"], measured["t_A"], measured["t_chk"], t_ev, t_load, t_save,
              t_reload, g, hours, est["bound_hours"]))
    try:
        ok = r.stop_check(STP.st11, r.fz, r.contract, hours)
    except STP.Stop as e:
        finish_step(r, "preflight_record.json", "preflight", {"preflight": dict(pre, stopped=stop_dict(e))},
                    "preflight record (stop ST11)")
        raise
    pre["st11"] = "within bound" if ok else "smoke: would stop"
    if memory["over"]:
        e = ProtocolStop(None, "BLOCKED", "preflight: max_memory_reserved of %s exceeds %s of the device's total "
                         "memory (%d bytes); no training; report to the Owner (V1-I34, v1b 10 step 2)" % (
                             ", ".join(memory["over"]), memory["fraction"], memory["total_memory"]))
        finish_step(r, "preflight_record.json", "preflight", {"preflight": dict(pre, stopped=stop_dict(e))},
                    "preflight record (stop: in-training evaluation memory, no stop code)")
        raise e
    finish_step(r, "preflight_record.json", "preflight", {"preflight": pre}, "preflight record (ST11)")


def sync(device):
    if torch.device(device).type == "cuda":
        torch.cuda.synchronize(device)


def step3(r):
    """Section 10 step 3: N on DEV (DEV-QA, TRAIN closed book, D1 DEV, D2 DEV; Acc_c); G0.3 (ST2). The N DEV record
    holds N's state_sha256 (the TEST marker's N must be this model: IB-47)."""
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
    r.log("step 3: N Acq %s, Acc unread %s, Acc_CB %s, Acc_D2 %s, Acc_c %s; G0.3 %s" % (
        summ["acq"], summ["acc_unread"], summ["acc_cb"], summ["acc_d2"], summ["acc_c"],
        "holds" if ok else "does not hold"))
    try:
        stop = r.stop_check(STP.st2, r.fz, r.contract, ok)
    except STP.Stop as e:
        finish_step(r, "n_dev_record.json", "n_dev", dict(rec, stopped=stop_dict(e)), "N DEV record (stop ST2)")
        raise
    rec["st2"] = "not triggered" if stop else "smoke: would stop"
    finish_step(r, "n_dev_record.json", "n_dev", rec, "N DEV record (G0.3)")


def last_evaluation(entry):
    """The evaluation at the end of F@d0, S, Y, Z0 or P+ (6.3, 6.7)."""
    ev = [x for x in entry["evaluations"] if x["kind"] == "end"]
    if len(ev) != 1:
        raise ImplementationFail("%s: no single end-of-run evaluation" % entry["spec"].name)
    return ev[0]


def step4(r):
    """Section 10 step 4, Gate D (v1 7.5, unchanged): Z0 three seeds (G-D1: every reloaded tensor torch.equal to N's,
    per-unit DEV comparison with N; state_sha256 equality reported only), P+ three seeds (G-D3), G-D4 (P+ seed 101
    evaluated in place, saved, reloaded with the same state_sha256, evaluated again), G-D2 sigma_N from N's DEV
    evaluation, G-D5 pairs; Gate D judged (ST14)."""
    r.step_start(4)
    tol = GD.compare_tolerances(r.contract.gate_d)
    z0, z0_ev = {}, {}
    for spec in r.specs("Z0"):
        p = last_evaluation(r.train(spec))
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
        p = last_evaluation(r.train(spec))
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
        finish_step(r, "gate_d_record.json", "gate_d", dict(rec, stopped=stop_dict(e)), "Gate D record (stop ST14)")
        raise
    finish_step(r, "gate_d_record.json", "gate_d", rec, "Gate D record (protocol 7.5)")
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
    finish_step(r, "margin_record.json", "margin", {"margin": content}, "MARGIN_RECORD (protocol 7.6)")
    r.margin = STP.require_margin_record(r.out_root, r.fz.branch, r.fz.record.commit, MARGIN_REL, r.mode.name)
    r.margins = content["m"]
    r.log("MARGIN_RECORD pushed: m = %s" % content["m"])


def step6(r):
    """Section 10 step 6: F@d0 seed 101 (330 steps, no checks, a full DEV evaluation and a checkpoint at the end);
    ST3 on it: Acc_CB(F@d0) or Acq(F@d0) below the bound -> stop, no further training at all (IB-55: F@d0 seeds 202
    and 303, S, Y and everything after are not run); then F@d0 seeds 202 and 303, S and Y (3 seeds each, to d0)."""
    r.step_start(6)
    f = r.specs("F_d0")
    p = last_evaluation(r.train(f[0]))
    cb, acq = p["summary"]["acc_cb"], p["summary"]["acq"]
    r.log("ST3 check on %s: Acc_CB %s, Acq %s" % (f[0].name, cb, acq))
    r.st3 = "not triggered" if r.stop_check(STP.st3, r.fz, r.contract, float(cb), float(acq)) else "smoke: would stop"
    for spec in f[1:] + r.specs("S", "Y"):
        r.train(spec)
    r.step_info(6)


def at_d0(r):
    """{"F": F@d0, "S", "Y": {seed: end evaluation item}} (v1b 9.1: "F" is the three F@d0 models)."""
    seeds = r.contract.training_seeds
    return {"F": {s: last_evaluation(r.runs[run_name("F_d0", s)]) for s in seeds},
            "S": {s: last_evaluation(r.runs[run_name("S", s)]) for s in seeds},
            "Y": {s: last_evaluation(r.runs[run_name("Y", s)]) for s in seeds}}


def step7(r):
    """Section 10 step 7: G0.8 (the 3 F@d0 checkpoints reloaded with their state_sha256 and evaluated a second
    time), Gate 0 G0.1-G0.8 (G0.9 not applicable, v1b 9.1), the reported fact comparisons, S's own mapping, S / Y /
    F@d0 side by side (v1 1 Non-claims, A4); ST4, ST5, ST19."""
    r.step_start(7)
    seeds = r.contract.training_seeds
    at = at_d0(r)
    repro, second = {}, {}
    for s in seeds:
        e = r.runs[run_name("F_d0", s)]
        p = at["F"][s]
        r.before_run(r.eval_seconds(reload=True))
        model, sha = r.reload(e["spec"], p["checkpoint"])
        if sha != p["checkpoint"]["state_sha256"]:
            raise ImplementationFail("%s: state_sha256 %s after reload, %s saved" % (e["spec"].name, sha,
                                                                                    p["checkpoint"]["state_sha256"]))
        ev2 = r.evaluate(model)
        del model
        gc.collect()
        repro[s] = (p["_evaluation"], ev2)
        second[str(s)] = unit_rows(ev2)
    fs_of = lambda ev: eval_summary(r.contract, r.facts, ev, (r.n_ev, r.n_fs))[1]
    inp = {"leakage": r.leakage, "all_finite": True, "nonfinite": [], "facts": r.facts, "N": r.n_fs,
           "F": {s: fs_of(at["F"][s]["_evaluation"]) for s in seeds},
           "S": {s: fs_of(at["S"][s]["_evaluation"]) for s in seeds},
           "Y": {s: fs_of(at["Y"][s]["_evaluation"]) for s in seeds}, "repro": repro}
    values = G.compute_gate0_values(inp, r.contract)
    values["S_own_mapping"] = {str(s): at["S"][s]["summary"]["s_own_mapping"] for s in seeds}
    values["AllCorrect_DEV"] = {"N": r.n_fs["all_correct_learned"],
                                **{"%s-seed%d" % ("F_d0" if m == "F" else m, s): inp[m][s]["all_correct_learned"]
                                   for m in ("F", "S", "Y") for s in seeds}}
    values["G0.9"] = {"not_applicable": True, "note": "v1b protocol 9.1: no F trained to 32 passes; not computed"}
    judged = G.judge_gate0(values, r.contract, r.mode)
    comparisons = G.fact_comparisons(r.facts, inp, r.contract, "DEV")
    d0 = d0_damage(r, at)
    rec = {"values": values, "gate0": judged, "comparisons": comparisons, "d0_damage": d0,
           "g08_second_evaluations": second, "F_is": "F@d0 (v1b 6.3, 9.1)"}
    r.log("Gate 0: %s %s" % (judged["gate0_status"], judged.get("reasons") or judged.get("note") or ""))
    sat = {c: judged["conditions"][c]["satisfied"] for c in G.CONDITIONS}
    stopped = None
    try:
        r.stop_check(STP.st4, r.fz, r.contract, sat["G0.7"])
        r.stop_check(STP.st5, r.fz, r.contract, sat["G0.6"])
        STP.st19(r.fz, r.contract, judged)
    except STP.Stop as e:
        stopped = e
    finish_step(r, "gate0_record.json", "gate0", dict(rec, stopped=stop_dict(stopped)) if stopped else rec,
                "Gate 0 record (protocol 9.1)" + (" (stop %s)" % stopped.stop if stopped else ""))
    r.gate0 = judged
    if stopped is not None:
        raise stopped


def d0_damage(r, at):
    """v1 1 Non-claims (Review Gate ruling 2026-11-28, A4): S, Y and F@d0 side by side: every D1 metric and D2 (with
    Acc_D2) on DEV, per seed and seed-average (per-unit mean over the seeds)."""
    cev, seeds = r.contract.evaluation, r.contract.training_seeds
    doms = [w["domain"] for w in r.n_ev["d1"]]
    out = {}
    for m in ("S", "Y", "F"):
        d = {s: S.window_damage(at[m][s]["_evaluation"]["d1"], r.n_ev["d1"]) for s in seeds}
        e = {s: S.item_damage(at[m][s]["_evaluation"]["d2"], r.n_ev["d2"]) for s in seeds}
        acc = {s: sum(S.item_correct(at[m][s]["_evaluation"]["d2"])) / len(e[s]) for s in seeds}
        key = "F@d0" if m == "F" else m
        out[key] = {str(s): S.damage_summary(d[s], e[s], doms, acc[s], cev) for s in seeds}
        avg_d = [sum(v) / len(seeds) for v in zip(*(d[s] for s in seeds))]
        avg_e = [sum(v) / len(seeds) for v in zip(*(e[s] for s in seeds))]
        out[key]["avg"] = S.damage_summary(avg_d, avg_e, doms, sum(acc.values()) / len(seeds), cev)
    return out


def step7a(r):
    """Section 10 step 7a, the L selection (v1b 6.9): the two candidates (1e-4, then 3e-4; seed 404), each with the
    two-stage checks only (no full DEV evaluation, no checkpoint), to a_q >= 0.80 or the check at step 240; R = the
    candidates REACHED at 0.80 by 6.4 rules 1-4; |R| = 2 -> 3e-4, |R| = 1 -> it, R empty -> L EXCLUDED (iso.
    l_selection, from the a_q alone). results/l_selection_record.json committed and pushed before step 8."""
    r.step_start("7a")
    cands = {}
    for spec in r.specs("L_select"):
        cands[spec.lr] = r.train(spec, record=False)
    sel = ISO.l_selection({lr: e["iso_checks"] for lr, e in cands.items()}, r.contract.iso)
    rec = {"candidates": {T.lr_label(lr): {
        "learning_rate": lr, "seed": e["spec"].seed, "run": e["spec"].name, "checks": e["checks"],
        "q0": e["result"].q0, "stop_step": e["result"].stop_step, "stop_reason": e["result"].stop_reason,
        "status_0.80": ISO.jsonable_status(sel["statuses"][lr]), "accounting": e["accounting"],
        "log": e["result"].log, "notes": e["result"].notes, "trainable": e["result"].trainable,
        "params_forward": e["result"].params_forward, "frozen_sha256_before": e["result"].frozen_sha256_before,
        "frozen_sha256_after": e["result"].frozen_sha256_after, "finite": True} for lr, e in cands.items()},
        "selection": {"R": [T.lr_label(x) for x in sel["R"]], "R_learning_rates": sel["R"],
                      "selected_learning_rate": sel["selected"], "status": "EXCLUDED" if sel["excluded"] else "SELECTED",
                      "rule": r.fz.target_space["l_selection"]["rule"],
                      "asymmetry": "only L has this selection; F and A have none (v1b 1 Non-claims, 4, 6.9)"}}
    r.l_selection = sel
    r.log("L selection: R = %s -> %s" % (rec["selection"]["R"], "EXCLUDED" if sel["excluded"] else
                                         "learning rate %s" % T.lr_label(sel["selected"])))
    finish_step(r, "l_selection_record.json", "l_selection", rec, "L selection record (v1b 6.9)")


def main_method(r, method):
    """Section 10 step 8 for one method (segments 4, 5, 6): seeds 101, 202, 303 in order; after each run the method
    early end of section 10 c (iso.ends_method: the seed NOT_REACHED at t = 0.80, NEVER or OVERSHOOT, from its a_q):
    its seeds not yet run are NOT_RUN with the trigger recorded and the method ends."""
    r.step_start(8, key="8-%s" % method)
    seeds = r.contract.training_seeds
    lr = r.l_selection["selected"] if method == "L" else None
    for i, s in enumerate(seeds):
        e = r.train(T.RunSpec(method, s, lr))
        reason = ISO.ends_method(e["iso_checks"], r.contract.iso)
        if reason is not None:
            rest = seeds[i + 1:]
            if rest:
                r.not_run.setdefault(method, {}).update({x: ISO.not_run_status(method, s, reason) for x in rest})
            r.early_end.append({"method": method, "seed": s, "reason_at_0.80": reason, "not_run": list(rest)})
            r.log("%s: seed %d is NOT_REACHED at 0.80 (%s): method early end; NOT_RUN %s" % (method, s, reason, rest))
            break
    r.step_info("8-%s" % method)


def method_points(r, method):
    """iso.method_points of a main method from its runs' a_q, its NOT_RUN seeds and L's EXCLUDED."""
    excluded = method == "L" and r.l_selection is not None and r.l_selection["excluded"]
    checks = {} if excluded else {sp.seed: r.runs[sp.name]["iso_checks"] for sp in
                                  (T.RunSpec(method, s) for s in r.contract.training_seeds) if sp.name in r.runs}
    return ISO.method_points(checks, r.contract.iso, r.contract.training_seeds, not_run=r.not_run.get(method),
                             excluded=excluded)


def status_080(r, method):
    return method_points(r, method)[ISO.t_label(r.contract.iso.stop_level)]["status"]


def mark_not_run(r, methods, stop):
    """ST21 (V1B-I4): the seeds of `methods` that did not run are NOT_RUN with the trigger -- F's seed that ended F
    early (F not comparable at 0.80 implies one), its reason at 0.80 -- and the stop code."""
    trig = [x for x in r.early_end if x["method"] == "F"]
    if len(trig) != 1:
        raise ImplementationFail("ST21 without a single early end of F: %r" % (r.early_end,))
    for m in methods:
        for s in r.contract.training_seeds:
            if run_name(m, s) not in r.runs and s not in r.not_run.get(m, {}):
                r.not_run.setdefault(m, {})[s] = ISO.not_run_status("F", trig[0]["seed"], trig[0]["reason_at_0.80"],
                                                                    stop=stop)


def s_t_evaluations(r, method):
    """{seed: {s_t: evaluation item}} of a main method's runs (each s_t checkpoint once)."""
    out = {}
    for s in r.contract.training_seeds:
        e = r.runs.get(run_name(method, s))
        if e is not None:
            out[s] = {x["step"]: x for x in e["evaluations"] if x["kind"] == "s_t"}
    return out


def dev_units(r):
    """{method: {seed: {s_t: {"d": window damages, "e": item damages}}}} on DEV relative to N (6.4 rule 6)."""
    out = {}
    for m in T.MAIN:
        out[m] = {s: {q: {"d": S.window_damage(x["_evaluation"]["d1"], r.n_ev["d1"]),
                          "e": S.item_damage(x["_evaluation"]["d2"], r.n_ev["d2"])} for q, x in by.items()}
                  for s, by in s_t_evaluations(r, m).items()}
    return out


def g_d5(r):
    """v1b 7.5 G-D5 (report only): Spearman correlation of D1-diff and D2 over every trained model's full DEV
    evaluation: the main runs' s_t checkpoints (each checkpoint once), F@d0, S, Y, P+; and the (D1-diff, D2) pairs."""
    names, xs, ys = [], [], []
    for spec in r.plan:
        if spec.method in ("Z0", "L_select") or spec.name not in r.runs:
            continue
        for p in r.runs[spec.name]["evaluations"]:
            dmg = p["summary"]["damage"]
            names.append("%s@%d" % (spec.name, p["step"]))
            xs.append(dmg["D1-diff"]["dnll"])
            ys.append(dmg["D2"]["damage"])
    return {"report_only": True, "models": names, "pairs": [[x, y] for x, y in zip(xs, ys)], "n": len(names),
            "spearman_d1diff_d2": S.spearman(xs, ys) if len(names) > 1 else None}


def d2c_record(r, points):
    """v1b 7.1, 9.3 (report only): Acc_c and D2c of every fully evaluated model on DEV, and per method and comparable
    t the D2c and Delta D2c (gate.d2c_compare)."""
    models = {"N": {"acc_c": r.n_ev and S.d2c_acc(r.n_ev["d2"])["acc_c"]}}
    for name, e in r.runs.items():
        for p in e["evaluations"]:
            models["%s@%d" % (name, p["step"])] = {"acc_c": p["summary"]["acc_c"], "d2c": p["summary"]["d2c"]}
    units = {m: {s: {q: x["summary"]["d2c"] for q, x in by.items()} for s, by in s_t_evaluations(r, m).items()}
             for m in T.MAIN}
    return {"models": models, "at_t": G.d2c_compare(points, units, r.contract)}


def v1_equality(r):
    """Protocol V (determinism; report only, TARGET_SPACE.json reported_values): for every main F and A run, a_q at
    the steps 30, 60, 90, 120, 180 that it checked, beside the v1 rerun's dose-point Acq at the same step
    (metrix/e1-v1/results/runs/<run>.json) and whether they are equal (exact)."""
    out = {}
    for m in ("F", "A"):
        for s in r.contract.training_seeds:
            name = run_name(m, s)
            rel = "%s/%s.json" % (V1_RUNS_REL, name)
            path = r.root / rel
            v1 = {}
            if path.is_file():
                v1 = {p["step"]: p["acq"] for p in json.loads(path.read_text(encoding="utf-8"))["dose_points"]}
            e = r.runs.get(name)
            mine = {c["step"]: c["a_q"] for c in e["checks"]} if e else {}
            rows = []
            for q in V1_EQUALITY_STEPS:
                if q not in mine:
                    continue
                a, b = ISO.exact(mine[q]), Fraction(v1[q]) if q in v1 else None
                rows.append({"step": q, "a_q": a, "v1_acq": b, "equal": b is not None and a == b,
                             **({"a_q_designed_smoke": True} if r.mode.smoke else {})})
            out[name] = {"v1_record": rel, "v1_record_sha256": FZ.file_sha256(path) if path.is_file() else None,
                         "ran": e is not None, "steps": rows}
    return {"report_only": True, "runs": out}


def iso_record(r, points):
    """Protocol 6.8 item 2 per (method, seed, t): status, reason, s_t, a_{s_t} (the check value), the s_t full
    evaluation's Acc(DEV-QA, learned) and the checkpoint's state_sha256 (REACHED and OVERSHOOT); NOT_RUN with its
    trigger."""
    out = {}
    for m, by_t in points.items():
        evs = s_t_evaluations(r, m)
        out[m] = {}
        for tl, x in by_t.items():
            seeds = {}
            for s, st in x["seeds"].items():
                row = ISO.jsonable_status(st)
                if st.get("s_t") is not None:
                    ev = evs[s][st["s_t"]]
                    row.update(acq_full_evaluation=ev["summary"]["acq"], state_sha256=ev["checkpoint"]["state_sha256"],
                               run=run_name(m, s))
                seeds[str(s)] = row
            out[m][tl] = {"status": x["status"], "seeds": seeds}
    return out


def step9(r, stop=None):
    """Section 10 step 9 (segment 7): the iso points of 6.4 (exact, from the a_q), the selection freeze content of
    6.8 (the TEST list: the s_t checkpoints of every comparable (method, t), deduplicated, V1-I17; empty when ST21 or
    ST22 triggered, 6.8 item 6), the DEV comparisons of 9.3 for every metric and point, D2c, G-D5, the NOT_RUN seeds,
    the early stop, the v1 equality report; results/selection_freeze_record.json committed and pushed. Then the run
    stops for the Owner's TEST approvals (formal) or with the stop."""
    r.step_start(9)
    points, test_list = freeze_points(r, stop)
    rec = dict(freeze_core(r, points, test_list, stop), **dev_part(r, points))
    r.log("step 9: comparable %s; %d TEST checkpoints%s" % (rec["comparable"], len(test_list),
                                                           "; stop %s" % stop.stop if stop is not None else ""))
    finish_step(r, "selection_freeze_record.json", "selection_freeze", rec,
                "selection freeze record (protocol 6.8%s)" % ("; stop %s, no TEST" % stop.stop if stop is not None
                                                              else "; TEST only after the Owner's approvals"))
    r.points = points
    return rec


def freeze_points(r, stop):
    """The iso points of every main method (from the a_q alone) and the TEST list of 6.8 item 4 (empty with ST21 /
    ST22, 6.8 item 6)."""
    points = {m: method_points(r, m) for m in T.MAIN}
    ckpts = {}
    for m in T.MAIN:
        for s, by in s_t_evaluations(r, m).items():
            for q, x in by.items():
                ckpts[(m, s, q)] = x["checkpoint"]["state_sha256"]
    test_list = [] if stop is not None else ISO.test_list(points, ckpts, run_name, T.MAIN)
    return points, test_list


def dev_part(r, points):
    """6.8 item 5 and the report-only parts: the DEV comparisons of 9.3, D2c, G-D5, the v1 equality report."""
    doms = [w["domain"] for w in r.n_ev["d1"]]
    dev = G.gate_m("DEV", points, dev_units(r), doms, r.contract, r.margins, r.gate_d["d2_status"], mode=r.mode)
    return {"dev_comparisons": dev, "d2c": d2c_record(r, points), "g_d5": g_d5(r), "v1_equality": v1_equality(r),
            "margins": r.margins, "d2_status": r.gate_d["d2_status"]}


def freeze_core(r, points, test_list, stop):
    """6.8 items 1-4 and 6: the L selection, per (method, seed, t) the iso record, comparability, the TEST list, the
    NOT_RUN seeds, the method early ends and the stop with its final status."""
    sel = r.l_selection
    return {"l_selection": {"selected_learning_rate": sel["selected"], "excluded": sel["excluded"],
                           "R": sel["R"], "statuses": {T.lr_label(k): ISO.jsonable_status(v)
                                                       for k, v in sel["statuses"].items()},
                           "record": LSEL_REL},
            "iso": iso_record(r, points), "comparable": {m: {t: x["status"] for t, x in by.items()}
                                                         for m, by in points.items()},
            "test_checkpoints": test_list,
            "not_run": {m: {str(s): ISO.jsonable_status(v) for s, v in by.items()} for m, by in r.not_run.items()},
            "early_stop": {"method_early_end": r.early_end, "stop": stop.stop if stop is not None else None,
                           "final_status": stop.status if stop is not None else None,
                           "final": G.final_status_without_test(stop.stop) if stop is not None else None,
                           "message": str(stop) if stop is not None else None}}


def segments_1_to_7(r):
    """The formal run's segments 1-7 (section 10 a): each segment's records committed and pushed at its end, the next
    segment started at once (no wait). ST21 after segment 4 and ST22 after segments 5 and 6 (6 skipped when L is
    EXCLUDED) are decided from the iso status alone (a_q); either one still runs step 9, then ends the run with its
    stop (final status NOT_REACHED, TEST not generated or evaluated)."""
    step1(r)
    step2(r)
    step3(r)
    step4(r)
    step5(r)
    r.end_segment("1")
    step6(r)
    step7(r)
    r.end_segment("2")
    step7a(r)
    r.end_segment("3", "L %s" % ("EXCLUDED" if r.l_selection["excluded"] else
                                 "learning rate %s" % T.lr_label(r.l_selection["selected"])))
    main_method(r, "F")
    r.end_segment("4")
    stop = None
    try:
        STP.st21(r.fz, r.contract, status_080(r, "F"))
    except STP.Stop as e:
        stop = e
        mark_not_run(r, ["A"] + ([] if r.l_selection["excluded"] else ["L"]), "ST21")
        r.log("ST21: %s; segments 5 and 6 not run" % e)
    if stop is None:
        main_method(r, "A")
        r.end_segment("5")
        if r.l_selection["excluded"]:
            r.segments.append({"segment": "6", "skipped": "L EXCLUDED (v1b 6.9)", "ended_utc": utc()})
            r.log("segment 6 skipped: L is EXCLUDED")
        else:
            main_method(r, "L")
            r.end_segment("6")
        try:
            STP.st22(r.fz, r.contract, status_080(r, "A"), status_080(r, "L"))
        except STP.Stop as e:
            stop = e
            r.log("ST22: %s" % e)
    rec = step9(r, stop)
    r.end_segment("7", "stop %s" % stop.stop if stop is not None else "")
    if stop is not None:
        raise stop
    return rec


# --------------------------------------------------------------------------------------------------- records

def experiment_values(r, part, status, actual, nxt, stop=None):
    """The 20 fields of the Pilot section 10 template (record.template_fields; protocol 14)."""
    c = r.contract
    runs = {n: {"accounting": e["accounting"]} for n, e in r.runs.items()}
    return {
        "Experiment ID": "METRIX-E1-V1B-%s-%s" % (part, r.started),
        "Hypothesis": "none: E1-V1B has no directional hypothesis (v1 protocol 9.6, kept: HYPOTHESIS_FAIL is not "
                      "used); it estimates the damage of F, L and A at equal learning levels",
        "Purpose": C.protocol_line(r.fz.v1_protocol_text, "**问题**"),
        "Independent Variable": "method F, L, A at the iso-acquisition points t in {0.70, 0.80}: each seed's first "
                                "check step s_t with a_q >= t (v1b protocol 6.2-6.4)",
        "Controls": "N (base), Z0 (negative control, Gate D), P+ (positive control, Gate D), F@d0, S and Y (Gate 0), "
                    "unread facts (v1b protocol 4, 5, 9.1)",
        "Environment (CPU/GPU, commit, seed)": {"device": r.device_name or r.device, "mode": r.mode.name,
                                                "code_commit": r.code_commit, "seeds": r.fz.seeds,
                                                "training_seeds": c.training_seeds, "smoke_model": r.smoke_model_record,
                                                "environment": R.environment(r.fz, r.device_name or r.device,
                                                                             r.determinism, None, r.approvals)},
        "Input (data SHA, split SHA)": {"content_hashes": safe(lambda: r.fz.check_data_dir(r.data_dir)),
                                        "file_hashes": safe(lambda: D.file_hashes(r.data_dir)),
                                        "model_files_sha256": r.model_files},
        "Hyperparameter budget": {"methods": c.methods, "l_selection": c.l_selection,
                                  "note": "F and A one frozen configuration each; L's learning rate selected from two "
                                          "candidates by DEV learning quantity only (v1b 4, 6.9: the budget is "
                                          "asymmetric; v1b 1 Non-claims)"},
        "Compute accounting (tokens / steps / FLOPs / wall-clock)": {
            "runs": runs, "gpu_seconds": r.clock.used() if r.clock is not None else None,
            "steps": {str(k): v.get("seconds") for k, v in r.steps.items()}, "segments": r.segments},
        "Expected (pre-registered)": "v1b protocol 7.5 (Gate D), 9.1 (Gate 0 on F@d0, T1-T3), 9.4 (words), 9.7 "
                                     "(final status; item 3 replaced)",
        "Acceptance (quantified)": {"gate0": c.gate0, "gate_d": c.gate_d, "comparisons": c.comparisons, "iso": c.iso},
        "Stop Conditions": {"protocol": "v1b section 13, ST1-ST22; section 10 c (method early end)", "stop": stop,
                            "method_early_end": r.early_end, "smoke_recorded": r.smoke_stops},
        "Positive control result": (actual or {}).get("positive_control"),
        "Negative control result": (actual or {}).get("negative_control"),
        "Statistical plan": c.statistics,
        "Actual": actual,
        "Status": status,
        "Interpretation": M.SMOKE_GATE_NOTE if r.mode.smoke else (actual or {}).get("interpretation"),
        "Non-claims": "v1b protocol section 1 Non-claims (v1's with one sentence replaced and one added: L's learning "
                      "rate was selected from two candidates by DEV learning quantity, F and A have no such "
                      "selection; L-F results are not stated as obtained under an equal tuning budget)"
                      + ("; smoke values are not results" if r.mode.smoke else ""),
        "Next (single)": nxt,
    }


def actual_of(r):
    a = {"runs_completed": sorted(r.runs), "smoke_stops": r.smoke_stops, "records_written": records_written(r),
         "segments": r.segments, "method_early_end": r.early_end,
         "not_run": {m: sorted(by) for m, by in r.not_run.items()}}
    if getattr(r, "gate_d", None):
        a["gate_d"] = r.gate_d
        a["positive_control"] = {"G-D3": r.gate_d["d1_conditions"], "D2": r.gate_d["d2_conditions"]}
        a["negative_control"] = {"G-D1": r.gate_d["conditions"].get("G-D1")}
    if getattr(r, "gate0", None):
        a["gate0"] = r.gate0
        a["interpretation"] = {"reasons": r.gate0.get("reasons")}
    if r.l_selection is not None:
        a["l_selection"] = {"R": r.l_selection["R"], "selected": r.l_selection["selected"],
                            "excluded": r.l_selection["excluded"]}
    if getattr(r, "points", None):
        a["comparable"] = {m: {t: x["status"] for t, x in by_t.items()} for m, by_t in r.points.items()}
    return a


# --------------------------------------------------------------------------------------------------- commands

def start_checks(r, command):
    """Continuity of a formal E1-V1B (module docstring); raises a BLOCKED stop before anything is written. formal and
    gpu-trial: no step 1 record is committed (formal is run once; the GPU trial precedes step 1); the other commands:
    the step records are committed and --work holds the formal run's device ledger."""
    if not r.mode.formal:
        return
    committed = TG._blob(r.root, "HEAD:%s" % STEP1_REL) is not None
    if command in ("formal", "gpu-trial") and committed:
        raise ProtocolStop(None, "BLOCKED", "a formal step record is committed (%s): %s; a restart is the Owner's "
                           "decision (RUNBOOK_A100_V1B.md)" % (STEP1_REL, "formal is run once" if command == "formal"
                                                               else "the GPU trial precedes step 1 (v1b 10 step T)"))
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
                           "(protocol 12: a changed plan needs a new protocol version); report to the Owner" % changes)
    return {AP.EVENT_GPU_RENTAL: {"rel": a.rel, "sha256": a.sha256, "blob": a.blob}}


def run_formal(r):
    """The command formal (module docstring): segments 1-7. Returns (completed without a stop, status). ST21 / ST22
    end the run with NOT_REACHED after step 9 (the termination check: PASS_EARLY_STOP)."""
    stop, status, crash = None, "NOT_TESTED", None
    try:
        r.code_commit = TG.code_commit(r.root)
        start_checks(r, "formal")
        r.approvals = formal_approvals(r)
        r.device_info = r.device_check()
        segments_1_to_7(r)
        nxt = ("Owner decides on TEST generation and evaluation (approvals test_generation, test_evaluation, or "
               "test_declined; RUNBOOK_A100_V1B.md); run_v1b.py test-generate")
    except ProtocolStop as e:
        status = e.status or "NOT_TESTED"
        stop = dict(stop_dict(e), step=r.current_step)
        nxt = ("run_v1b.py termination-check and the data-auditor's termination check (PASS_EARLY_STOP, v1b 14); "
               "report to the Owner (stop %s)" % e.stop if e.stop in ("ST21", "ST22")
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
    """The command gpu-trial (module docstring; v1b 10 step T). Formal: the code committed, no step 1 record
    committed, the pushed approval of gpu_rental, ST8; then segment T (run_gpu_trial). Smoke (--smoke): on the CPU
    with the smoke model into a fresh throw-away smoke repository. Returns (PASS, status)."""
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

def test_details_rows(ev):
    """The committed per-unit TEST values of one model (protocol 14: results/test_details/; no TEST text)."""
    return unit_rows(ev, split="test")


def single_model(evals, run):
    """The marker name of the single model of a run (F@d0, S, Y: '<run>@<last step>')."""
    hits = [n for n in evals if n.partition("@")[0] == run]
    if len(hits) != 1:
        raise ImplementationFail("%s: %d TEST models, expected 1" % (run, len(hits)))
    return hits[0]


def test_result_content(contract, facts, evals, freeze, gate0_status, gate_d, margins, mode):
    """Step 11's computations from the TEST evaluations (v1b 9.1 T1-T3 with F = F@d0, 6.5, 9.3-9.4 at each seed's s_t
    checkpoint, D2c on TEST, 9.7), used by the formal TEST evaluation and by the smoke test's synthetic TEST stage.
    `evals`: {model name of the marker: evaluation}; `freeze`: the selection freeze record; `gate_d`: the Gate D
    judgement ({gate_d_status, d2_status}); `facts`: the facts the evaluations cover. Returns the fields of
    results/test_evaluation_result.json without units (the caller adds the per-unit files)."""
    seeds = contract.training_seeds
    n_ev = evals["N"]
    n_summ, n_fs = eval_summary(contract, facts, n_ev, None, "TEST")
    summaries, fs = {"N": n_summ}, {"N": n_fs}
    for name, ev in evals.items():
        if name != "N":
            summaries[name], fs[name] = eval_summary(contract, facts, ev, (n_ev, n_fs), "TEST")
    inp = {"facts": facts, "N": n_fs}
    for arm, run_m in (("F", "F_d0"), ("S", "S"), ("Y", "Y")):
        inp[arm] = {s: fs[single_model(evals, run_name(run_m, s))] for s in seeds}
    values = G.compute_test_values(inp, contract)
    judged = G.judge_test(values, gate0_status, contract, mode)
    points = points_from_freeze(freeze)
    test_acc, units, d2c = {}, {}, {}
    doms = [w["domain"] for w in n_ev["d1"]]
    for x in T.MAIN:
        test_acc[x], units[x], d2c[x] = {}, {}, {}
        for p in points[x].values():
            if p["status"] != ISO.COMPARABLE:
                continue
            for s in seeds:
                q = p["seeds"][s]["s_t"]
                name = TG.model_name(run_name(x, s), q)
                ev = evals[name]
                test_acc[x].setdefault(s, {})[q] = fs[name]["acc_learned"]
                units[x].setdefault(s, {})[q] = {"d": S.window_damage(ev["d1"], n_ev["d1"]),
                                                 "e": S.item_damage(ev["d2"], n_ev["d2"])}
                d2c[x].setdefault(s, {})[q] = summaries[name]["d2c"]
    match = G.test_match(points, test_acc, contract)
    gm = G.gate_m("TEST", points, units, doms, contract, margins, gate_d["d2_status"], match=match, mode=mode)
    final = G.final_status(gate0_status, judged["test_status"], gate_d["gate_d_status"], gm["comparisons"], contract,
                           mode)
    iso_test = {"damage": gm["damage"], "acq_test": {"%s:%s" % k: v for k, v in match.items()}}
    return {"summaries": summaries, "values": {"T": values, "judged": judged}, "iso_test": iso_test,
            "comparisons": gm["comparisons"], "d2c": G.d2c_compare(points, d2c, contract), "final": final,
            "spill_fpr_em": {m: {k: summaries[m].get(k) for k in ("spill", "fpr", "em_learned", "em_unread")}
                             for m in summaries}}


def points_from_freeze(freeze):
    """iso.method_points of every main method as rebuilt from the committed selection freeze record ({method: {t:
    {"status", "seeds": {seed: {status, reason, s_t, a_s_t, ...}}}}}), a_s_t exact."""
    out = {}
    for m, by_t in freeze["iso"].items():
        out[m] = {}
        for tl, x in by_t.items():
            seeds = {}
            for s, e in x["seeds"].items():
                seeds[int(s)] = {"status": e["status"], "reason": e.get("reason"), "s_t": e.get("s_t"),
                                 "a_s_t": None if e.get("a_s_t") is None else Fraction(e["a_s_t"])}
            out[m][tl] = {"status": x["status"], "seeds": seeds}
    return out


def test_look_ahead(r, models):
    """ST7 look-ahead before the TEST evaluation begins (protocol 12): the base model loaded, every checkpoint
    reloaded, each model's TEST evaluation at the ratio of the frozen ST11 formula (its terms '<n> × <ratio>·t_ev':
    the first ratio for a full TEST evaluation -- N and the s_t checkpoints --, the second for the fact-QA-only
    evaluations of F@d0, S and Y). Seconds."""
    line = C.protocol_line(r.fz.protocol_text, "  E = [ ")
    ratios = [float(x) for x in re.findall(r"\d+ × ([0-9.]+)·t_ev", line)]
    if len(ratios) != 2:
        raise ImplementationFail("the ST11 formula does not state the two TEST ratios: %r" % line)
    full = sum(1 for m in models.values() if "d1" in m["parts"])
    return (r.pre["t_load"] + (len(models) - 1) * r.pre["t_reload"]
            + (full * ratios[0] + (len(models) - full) * ratios[1]) * r.pre["t_ev"])


def checkpoint_of(r, name, run_records):
    """The run spec and the committed run record's checkpoint entry of a marker name '<run>@<step>' other than N."""
    run, _, q = name.partition("@")
    spec = next(s for s in r.plan if s.name == run)
    ck = [c for c in run_records[run]["checkpoints"] if c["step"] == int(q)]
    if len(ck) != 1:
        raise ProtocolStop(None, "BLOCKED", "%s: the run record has no single checkpoint of step %s" % (name, q))
    return spec, ck[0]


def write_test_detail(r, name, ev, synthetic=None):
    rec = {"kind": "test_details", "mode": r.mode.name, "label": r.mode.label, "frozen_commit": r.fz.record.commit,
           "model": name, "units": plain(test_details_rows(ev))}
    if synthetic:
        rec["synthetic"] = synthetic
    return R.write_record(rec, r.res_dir / TEST_DETAILS / ("%s.json" % name), r.root)


def run_records_of(r, models):
    """The committed run records of the marker's checkpoints ({run: record})."""
    runs = sorted({n.partition("@")[0] for n in models if n != "N"})
    return {run: R.committed_json(r.root, "%s/runs/%s.json" % (RES, run))[0] for run in runs}


def test_evaluate(r):
    """Step 11 (formal): the TEST evaluation once, with every defense of v1 (Review Gate rulings on stage B item 3
    and 8, stage C item 5, 2026-12-02 item 5). Before the marker: the code committed, the continuity checks, no result
    or marker (read-only), the TEST authorization (testgate.authorize: no interpretation PENDING, fetched, the pushed
    Gate 0, Gate D and selection freeze records -- no ST21 / ST22, a non-empty TEST list -- and the approval of
    test_generation), ST12 (data.verify), ST8, the TEST rows, the committed records step 11 reads; the TEST memory
    pre-check (V1-I35); then on the CPU with the GPU clock not open: N loaded and its state_sha256, the marker's models
    (testgate.test_models: N, F@d0, S, Y and the TEST list's s_t checkpoints; N's hash against the pushed N DEV record,
    IB-47), the checkpoint files (check_checkpoint_files) and every checkpoint read and its state_sha256 recomputed
    (verify_checkpoint_hashes); then the ST7 look-ahead (ST9; the GPU clock opens), N loaded on the GPU with the CPU's
    state_sha256. testgate.begin_test_evaluation commits and pushes the marker. Then every model is evaluated once
    (no call fetches: IB-24); complete evaluations to <work>/test_evaluations, per-unit values to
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
    tdir = r.work / TEST_DIR
    data = dict(r.rows, **{n: FZ.read_jsonl(tdir / n) for n in D.TEST_FILES})
    test_load_precheck(r, data)
    recs = {}
    for name, kind in ((TG.SELECTION_REL, "selection_freeze"), (TG.GATE0_REL, "gate0"), (TG.GATE_D_REL, "gate_d"),
                       (MARGIN_REL, "margin"), (PREFLIGHT_REL, "preflight"), (TG.N_DEV_REL, "n_dev")):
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
        content = test_result_content(r.contract, r.rows["facts.jsonl"], evals, recs["selection_freeze"],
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
        copies = r.clock_copies()           # V1B-I20: the GPU clock and the device ledger with every experiment record
        r.commit(copies + [x for x in r.uncommitted if x != path] + [path],
                 "experiment record %s (status %s)" % (part, status), "the experiment record")
    except ProtocolStop as e:
        r.log("the experiment record was not committed: %s; it stays in the working tree; report to the Owner" % e)
        if stop is None:
            raise
    return path


def records_written(r):
    """The records this command wrote into the repository's results (step and run records), as repository paths: the
    termination check of an early stop requires each of them (V1-I33)."""
    return sorted({r.rel(p) for p in r.written if not Path(p).name.startswith("experiment_record_")})


def test_generate_command(r, out, stop_record=None):
    cmd = [sys.executable, "-m", "metrix_e1v1b.test_data", "--inputs", str(r.inputs), "--data", str(r.data_dir),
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
        nxt = "run_v1b.py termination-check; the data-auditor's termination check (protocol 14); then the Owner " \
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
    (repo / FZ.V1B_REL / LABEL_FILE).write_text("%s\nthe CPU smoke test of METRIX E1-V1B (run_v1b.py, %s)\n" % (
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
    """Steps 10-11 in the smoke test (only the refusals): (1) the TEST generator, run as test-generate runs it,
    refuses (refusal_reason: a known refusal, not a crash; --out not created); (2) the TEST authorization of this
    repository refuses; (3) evaluate_model(split="test") refuses in smoke mode; (4) the command test-evaluate refuses
    on this host (refusal_reason) and writes nothing into the repository's results directory; nowhere under <work> is
    a TEST file. The reason of each refusal is recorded: on uncommitted code the two commands refuse at
    testgate.code_commit, before the TEST authorization; with the code committed, at the TEST authorization (the
    PENDING interpretations, then the missing records and approvals). Raises ImplementationFail when one of them does
    not refuse."""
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
    cmd = [sys.executable, str(r.root / FZ.V1B_REL / "run_v1b.py"), "test-evaluate", "--inputs", str(r.inputs),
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
    return {n: {"steps_run": e["result"].steps_run, "checkpoints": len(e["checkpoints"]),
                "q0": e["result"].q0, "stop_step": e["result"].stop_step, "stop_reason": e["result"].stop_reason,
                "checks": ["%d:%s" % (c["step"], c["a_q"]) for c in e["checks"]]} for n, e in r.runs.items()}


def run_smoke(r, synthetic):
    """The command smoke (module docstring): segment T (the GPU trial on the CPU with the smoke model), segments 1-7
    with the designed check values (V1B-I6), the experiment record of steps 1-9, the TEST commands as refusals, the
    synthetic TEST stage, the experiment record of steps 10-12 and the termination self-check. Returns (completed
    without a stop and the self-check PASS, status)."""
    from . import termination as TM
    stop, status, crash, report = None, "NOT_TESTED", None, {}
    init_smoke_repo(r)
    r.code_commit = TG._git(r.root, "rev-parse", "HEAD").stdout.strip()
    try:
        r.device_info = r.device_check()
        report["gpu_trial"] = run_gpu_trial(r)["decision"]
        r.smoke_acq = synthetic.smoke_acquisition
        segments_1_to_7(r)
        final_record(r, "steps1-9", "NOT_TESTED", actual_of(r), "the smoke test continues with steps 10-11")
        report["refusals"] = smoke_refusals(r)
        report["synthetic_test_stage"] = [r.rel(p) for p in synthetic.test_stage(r, sys.modules[__name__])]
        final_record(r, "steps10-12", "NOT_TESTED", dict(actual_of(r), smoke_refusals=report["refusals"]),
                     "the termination drill (data-auditor) on the smoke repository")
        report["termination_self_check"] = TM.check(r.fz, r.out_root)
    except ProtocolStop as e:
        status, stop = e.status or "NOT_TESTED", stop_dict(e)
        r.log("STOP: %s" % e)
    except Exception as e:           # noqa: BLE001 -- the smoke report is written, then the crash is raised
        crash, stop = e, {"code": None, "status": None, "message": "crash: %r" % (e,)}
    rep = {"kind": "smoke_report", "label": M.SMOKE_LABEL, "note": M.SMOKE_GATE_NOTE, "mode": r.mode.name,
           "device_note": M.SMOKE_DEVICE_NOTE, "small_model": r.smoke_model_record,
           "steps_per_pass": r.mode.steps_per_pass, "eval_units": r.mode.eval_units, "stop": stop,
           "designed_check_values": synthetic.SMOKE_ACQ_NOTE,
           "steps": {str(k): {x: v.get(x) for x in ("seconds", "peak_memory_bytes", "peak_memory_kind")}
                     for k, v in r.steps.items()},
           "segments": r.segments, "runs": smoke_run_summary(r),
           "l_selection": None if r.l_selection is None else {
               "R": r.l_selection["R"], "selected": r.l_selection["selected"], "excluded": r.l_selection["excluded"]},
           "smoke_recorded_stops": r.smoke_stops, "code_commit": r.code_commit,
           "code_dirty": bool(TG._git(r.root, "status", "--porcelain", "--", *TG.CODE_PATHS).stdout.strip()),
           "repository": str(r.out_root), "remote": str(r.work / SMOKE_REMOTE_DIR / "leotree2020" / "OpenMythos.git"),
           **report}
    path = r.out_root / FZ.V1B_REL / "smoke" / "smoke_report.json"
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
