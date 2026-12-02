"""run_v1.py and the orchestration of METRIX E1-V1 (pipeline.py, synthetic.py, models.py; stage C).

Implementation Task Order V1.0 sections 3 (formal mode cannot take the smoke reductions), 4 (the five commands), 7
(smoke test; the designed run of 6.4-6.8 and 9.3-9.4); Review Gate ruling on stage B, 2026-11-29: item 7 (IB-55: ST3
stops every further training, F seeds 202 and 303 included), item 5 (test 14 on the real smoke output: the smoke
test of the stage C report runs termination.check on its own repository, recorded in its smoke report; here a
minimal smoke run does the same, test_14_on_a_real_smoke_output).
"""
import dataclasses
import json
import os
import subprocess
import sys
from fractions import Fraction

import pytest
import torch

from conftest import SRC, V1, tiny_model
from metrix_e1v1 import evaluate as E
from metrix_e1v1 import iso as ISO
from metrix_e1v1 import mode as M
from metrix_e1v1 import pipeline as P
from metrix_e1v1 import stops as STP
from metrix_e1v1 import synthetic as SY
from metrix_e1v1 import termination as TM
from metrix_e1v1 import train as T

sys.path.insert(0, str(V1))
import run_v1  # noqa: E402


# ------------------------------------------------------------------------------------------- the commands

def test_the_five_commands_and_no_reduction_for_formal():
    ap = run_v1.parser()
    assert set(run_v1.COMMANDS) == {"formal", "smoke", "test-generate", "test-evaluate", "termination-check"}
    for cmd in ("formal", "test-generate", "test-evaluate"):
        with pytest.raises(SystemExit):
            ap.parse_args([cmd, "--steps-per-pass", "2", "--inputs", "i", "--work", "w"])
        with pytest.raises(SystemExit):
            ap.parse_args([cmd, "--eval-units", "2", "--inputs", "i", "--work", "w"])
        assert run_v1.build_mode(ap.parse_args([cmd, "--inputs", "i", "--work", "w"])) is M.FORMAL_MODE
    s = run_v1.build_mode(ap.parse_args(["smoke", "--steps-per-pass", "2", "--eval-units", "3", "--inputs", "i",
                                         "--work", "w"]))
    assert (s.name, s.steps_per_pass, s.eval_units, s.label) == ("smoke", 2, 3, M.SMOKE_LABEL)


def test_smoke_preflight_mode(contract, tok, data_rows):
    """The smoke test's step 2: smoke reductions plus the protocol's preflight steps; timing only (no dose point, no
    MARGIN_RECORD needed); formal mode still takes no reduction."""
    sp = M.smoke_preflight_mode(M.smoke_mode(2, 1), contract)
    assert sp.smoke and sp.timing_only and not sp.preflight and sp.preflight_steps == contract.preflight_steps == 20
    assert M.preflight_mode(contract).timing_only and not M.FORMAL_MODE.timing_only and not M.smoke_mode(2).timing_only
    with pytest.raises(ValueError):
        M.smoke_preflight_mode(M.FORMAL_MODE, contract)
    with pytest.raises(ValueError):
        M.RunMode(M.FORMAL, preflight_steps=20)
    res = T.train_run(tiny_model(), tok, data_rows, T.RunSpec("A", 101), contract, sp, "cpu")
    assert res.steps_run == 20 and res.dose_points == [] and res.steps_per_pass == 2
    with pytest.raises(Exception, match="refused"):
        T.train_run(tiny_model(), tok, data_rows, T.RunSpec("F", 101), contract, M.smoke_mode(2, 1), "cpu")


# ------------------------------------------------------- the preflight memory check (ruling 2026-12-02, item 4)

class _PreflightRun:
    """The parts of pipeline.Run that step2 uses, on the CPU with the tiny model; evaluate() records how it was
    called (training mode, gradient mode, whether every trainable parameter's gradient is None)."""
    stop_check = P.Run.stop_check
    reset_peaks = P.Run.reset_peaks
    reload = P.Run.reload

    def __init__(self, fz, contract, tok, rows, work):
        self.fz, self.contract, self.tok, self.rows, self.work = fz, contract, tok, rows, work
        self.mode, self.device, self.clock = M.smoke_mode(2, 1), "cpu", None
        self.smoke_stops, self.steps, self.current_step, self.calls, self.logs = [], {}, None, [], []

    def log(self, msg):
        self.logs.append(msg)

    def step_start(self, k):
        self.current_step = k
        self.steps[k] = {}

    def before_run(self, next_seconds=0.0):
        pass

    def base_model(self):
        return tiny_model()

    def label_dir(self, d):
        d.mkdir(parents=True, exist_ok=True)

    def disk_check(self, path):
        pass

    def evaluate(self, model, **kw):
        grads = [p.grad is None for p in model.parameters() if p.requires_grad]
        self.calls.append((model.training, torch.is_grad_enabled(), all(grads)))
        return E.evaluate_model(model, self.tok, self.rows, self.fz.templates, self.contract.evaluation, self.mode,
                                self.device, **kw)


def _peaks(values):
    it = iter(values)
    return lambda device: (lambda v: {"max_memory_allocated": v - 1, "max_memory_reserved": v})(next(it))


@pytest.mark.parametrize("a_eval, blocked", [(80, False), (81, True)])
def test_step2_measures_the_in_training_evaluation_and_stops_above_0_80(a_eval, blocked, fz, contract, tok,
                                                                       data_rows, tmp_path, monkeypatch):
    """Review Gate ruling 2026-12-02, item 4 (V1-I34): step 2 evaluates F, L and A once after their 20 steps on the
    dose-point path (eval mode, no gradient mode, gradients released) and once N (t_ev); the two windows of each
    method (model load and steps; evaluation) go to the preflight record; max_memory_reserved above 0.80 x the
    device's total memory (exact; 80 of 100 is within) stops BLOCKED without a stop code after the record is
    committed with the stop. The CUDA counters are replaced here (the CPU has none)."""
    from metrix_e1v1 import compute as CP
    records = []
    monkeypatch.setattr(P, "finish_step", lambda r_, k, name, kind, rec, message, extra=(): records.append(
        (k, name, rec, message)))
    monkeypatch.setattr(P.CP, "memory_peaks", _peaks([50, 60, 30, 40, 70, a_eval]))   # F, L, A: steps, evaluation
    monkeypatch.setattr(P.CP, "total_memory", lambda device: 100)
    r = _PreflightRun(fz, contract, tok, data_rows, tmp_path)
    if blocked:
        with pytest.raises(P.ProtocolStop, match="max_memory_reserved of the in-training DEV evaluation of A") as e:
            P.step2(r)
        assert e.value.stop is None and e.value.status == "BLOCKED"
    else:
        P.step2(r)
    # F, L, A inside the training loop (no_grad set by train_run, gradients released); then N for t_ev, outside it
    assert r.calls == [(False, False, True)] * 3 + [(False, True, True)]
    [(k, name, rec, message)] = records
    pre = rec["preflight"]
    assert (k, name) == (2, "preflight_record.json")
    for m, (st, ev) in zip(("F", "L", "A"), ((50, 60), (30, 40), (70, a_eval))):
        w = pre["runs"][m]["in_training_evaluation"]
        assert (w["steps"]["max_memory_reserved"], w["evaluation"]["max_memory_reserved"]) == (st, ev)
        assert w["after_step"] == contract.preflight_steps and w["seconds"] >= 0
        assert pre["memory_check"]["methods"][m] == {"max_memory_allocated": max(st, ev) - 1,
                                                     "max_memory_reserved": max(st, ev), "over": m == "A" and blocked}
    assert pre["memory_check"]["fraction"] == "4/5" and pre["memory_check"]["bound_bytes"] == 80.0
    assert pre["memory_check"]["over"] == (["A"] if blocked else [])
    assert ("stopped" in pre) == blocked and (not blocked or pre["stopped"]["code"] is None)
    assert pre["st11"] in ("within bound", "smoke: would stop")
    assert CP.PREFLIGHT_MEMORY_FRACTION == Fraction(4, 5)


def test_preflight_memory_check_not_measured_on_the_cpu():
    from metrix_e1v1 import compute as CP
    out = CP.preflight_memory_check({m: {"steps": None, "evaluation": None} for m in ("F", "L", "A")}, None)
    assert out["measured"] is False and out["over"] == [] and out["methods"] == {} and out["bound_bytes"] is None
    assert CP.memory_peaks("cpu") is None and CP.total_memory("cpu") is None


# ------------------------------------------------------------------------- ST3 (ruling on stage B, item 7)

class _FakeRun:
    """The parts of pipeline.Run that step6 uses; train() only records the run and returns a d0 point with the given
    Acc_CB and Acq."""
    stop_check = P.Run.stop_check
    specs = P.Run.specs

    def __init__(self, fz, contract, mode, acc_cb, acq):
        self.fz, self.contract, self.mode = fz, contract, mode
        self.plan = T.run_plan(contract)
        self.trained, self.smoke_stops, self.runs = [], [], {}
        self.point = {"dose_index": contract.dose.passes.index(contract.dose.d0) + 1,
                      "summary": {"acc_cb": acc_cb, "acq": acq}}

    def log(self, msg):
        pass

    def step_start(self, k):
        pass

    def step_info(self, k):
        pass

    def train(self, spec):
        self.trained.append(spec.name)
        e = {"spec": spec, "points": [self.point]}
        self.runs[spec.name] = e
        return e


@pytest.mark.parametrize("acc_cb, acq", [(Fraction(85, 100), Fraction(80, 100)), (Fraction(95, 100), Fraction(60, 100))])
def test_st3_stops_every_further_training(fz, contract, acc_cb, acq):
    """IB-55: ST3 on F seed 101 at d0 -> stop; no further training at all (F seeds 202 and 303, S, Y; L and A are in
    step 8, which is never reached)."""
    r = _FakeRun(fz, contract, M.FORMAL_MODE, acc_cb, acq)
    with pytest.raises(STP.Stop) as e:
        P.step6(r)
    assert e.value.stop == "ST3" and r.trained == ["F-seed101"]
    assert e.value.action.startswith("停,不跑其余训练")


def test_st3_passes_or_is_recorded_in_smoke(fz, contract):
    want = ["F-seed%d" % s for s in (101, 202, 303)] + ["%s-seed%d" % (m, s) for m in ("S", "Y") for s in (101, 202, 303)]
    r = _FakeRun(fz, contract, M.FORMAL_MODE, Fraction(95, 100), Fraction(75, 100))
    P.step6(r)
    assert r.trained == want and r.st3 == "not triggered"
    r = _FakeRun(fz, contract, M.smoke_mode(1, 1), Fraction(0), Fraction(0))
    P.step6(r)                                                        # smoke: ST3 is recorded, the run continues
    assert r.trained == want and [s["stop"] for s in r.smoke_stops] == ["ST3"]


# ------------------------------------------------------------------------------------- the designed run

def test_designed_run_covers_6_4_to_6_8_and_9_3_to_9_4(contract, tmp_path):
    """Task Order section 7: the designed acquisitions and damages drive the production code (6.7 saves through
    train.dose_point_handler, 6.4 iso points, 6.8 freeze content, 6.5 matching, 9.3-9.4 comparisons and words). A
    reduced number of bootstrap replicates keeps the test short (the smoke test uses the frozen 10,000)."""
    c = dataclasses.replace(contract, statistics=dataclasses.replace(contract.statistics, n_boot=400))
    out = SY.designed_run(c, tmp_path / "ck", M.smoke_mode(1, 1))["outputs"]
    iso = out["iso"]
    status = {m: {t: x["status"] for t, x in by.items()} for m, by in iso.items()}
    assert status == {"F": {"0.70": "COMPARABLE", "0.80": "COMPARABLE", "0.90": "COMPARABLE"},
                      "L": {"0.70": "COMPARABLE", "0.80": "COMPARABLE", "0.90": "COMPARABLE"},
                      "A": {"0.70": "NOT_REACHED", "0.80": "COMPARABLE", "0.90": "NOT_REACHED"}}
    assert iso["F"]["0.70"]["seeds"]["202"]["w"] == "1"                                   # t reached exactly
    assert iso["F"]["0.70"]["seeds"]["303"]["j_star"] == 3                                # non-monotone: first crossing
    assert iso["A"]["0.70"]["seeds"]["202"]["reason"] == "first dose point already >= t"
    assert iso["A"]["0.90"]["seeds"]["101"]["reason"] == "never crossed t from below"
    assert out["test_match"]["L:0.90"]["status"] == ISO.MATCH_FAILED
    assert out["test_match"]["L:0.80"]["status"] == out["test_match"]["A:0.80"]["status"] == ISO.MATCHED
    prim = out["test_comparisons"]["comparisons"]
    assert prim["L-F:TEST:D1-diff:0.80"]["word"] == "inferior" and prim["A-F:TEST:D1-diff:0.80"]["word"] == "superior"
    assert prim["L-F:TEST:D1-diff:0.90"]["status"] == ISO.MATCH_FAILED and prim["L-F:TEST:D1-diff:0.90"]["word"] is None
    assert prim["A-F:TEST:D1-diff:0.70"]["status"] == ISO.NOT_REACHED
    assert {"superior", "non-inferior", "inferior", "inconclusive"} <= set(out["words"])
    assert all(v["word"] is None for k, v in out["test_comparisons_d2_not_qualified"]["comparisons"].items()
               if ":D2:" in k)
    assert out["final"]["final_status"] == "NOT_TESTED"                                   # smoke: no conclusion
    saved = {(e["state_sha256"]) for v in out["saved_checkpoints"].values() for e in v}
    assert {x["state_sha256"] for x in out["test_checkpoints"]} <= saved                  # 6.7 kept every bracket end
    assert all(x["run"].split("-")[0] in ("F", "L", "A") for x in out["test_checkpoints"])
    assert not any(x["run"].startswith("A-") and x["dose_index"] in (1, 2) for x in out["test_checkpoints"])  # V1-I17


# ------------------------------------------------------------------------------------ test 14 on a real smoke

def test_14_on_a_real_smoke_output(tmp_path, inputs_dir):
    """Ruling on stage B item 5: test 14 on a real smoke output. A minimal smoke run (1 step per pass, 1 unit per
    evaluation part) in a throw-away --work; its repository passes the termination self-check (every reported file
    and field), the records carry the smoke label, the N DEV record holds N's state_sha256 (IB-47), no TEST file
    exists, and the real repository's results directory is untouched."""
    root = V1.parents[1]
    before = subprocess.run(["git", "-C", str(root), "status", "--porcelain", "--", "metrix/e1-v1/results"],
                            capture_output=True, text=True).stdout
    work = tmp_path / "work"
    env = dict(os.environ, PYTHONPATH=str(SRC))
    r = subprocess.run([sys.executable, str(V1 / "run_v1.py"), "smoke", "--steps-per-pass", "1", "--eval-units", "1",
                        "--inputs", str(inputs_dir), "--work", str(work)], capture_output=True, text=True, env=env,
                       cwd=str(root))
    assert r.returncode == 0 and r.stdout.rstrip().endswith("RESULT: PASS"), r.stdout[-3000:] + r.stderr[-3000:]
    repo = work / P.SMOKE_REPO_DIR
    fz = P.FZ.load(root)
    out = TM.check(fz, repo)
    assert out["result"] == "PASS" and not out["problems"], out["problems"]
    res = repo / "metrix/e1-v1/results"
    for p in res.rglob("*.json"):
        assert json.loads(p.read_text(encoding="utf-8"))["label"] == M.SMOKE_LABEL, p
    n = json.loads((res / "n_dev_record.json").read_text(encoding="utf-8"))
    assert P.FZ.HEX64.fullmatch(n["state_sha256"])
    rep = json.loads((repo / "metrix/e1-v1/smoke/smoke_report.json").read_text(encoding="utf-8"))
    assert rep["termination_self_check"]["result"] == "PASS" and rep["stop"] is None
    assert all(v["refused"] and v["reason"] for k, v in rep["refusals"].items() if isinstance(v, dict))
    for k in ("test_generator", "test_evaluate_command"):          # a known refusal, not a crash (refusal_reason)
        v = rep["refusals"][k]
        assert any(p.match(v["reason"]) for p in P.REFUSAL_REASONS), v
        assert v["exception"] in (None,) + P.REFUSAL_CLASSES and v["returncode"] != 0, v
    assert not [p for n_ in ("test_qa.jsonl", "general_test.jsonl", "d2_test.jsonl") for p in work.rglob(n_)]
    after = subprocess.run(["git", "-C", str(root), "status", "--porcelain", "--", "metrix/e1-v1/results"],
                           capture_output=True, text=True).stdout
    assert before == after
    # every record path the run wrote (the formal run writes the same names into this repository) can be staged
    # here: no rule of this repository's .gitignore files matches it (stage C, F-1 and its review)
    rels = sorted(p.relative_to(repo).as_posix() for p in (repo / "metrix/e1-v1").rglob("*")
                  if p.is_file() and ".git" not in p.parts)
    ig = subprocess.run(["git", "-C", str(root), "check-ignore", "--no-index", *rels], capture_output=True, text=True)
    assert ig.returncode == 1 and ig.stdout == "", ig.stdout
    assert any("/results/runs/" in x for x in rels)
