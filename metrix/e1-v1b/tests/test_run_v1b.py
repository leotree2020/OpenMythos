"""run_v1b.py and the orchestration of METRIX E1-V1B (pipeline.py, synthetic.py, models.py).

Implementation Task Order V1.0 (E1-V1B) sections 1 (the entry, the commands; formal mode takes no smoke reduction),
1.2 (h) (the preflight: t_chk in the ST11 formula; the V1-I34 memory check over the steps, the check and the
in-training evaluation), 2 (the smoke run: segments 1 -> 7, the TEST commands as refusals, the synthetic TEST stage and
the final status, the termination self-check on the real smoke output). ST3 stops all further training (IB-55, kept).

Copied from metrix/e1-v1/tests/test_run_v1.py (commit a8de7a43) and rewritten for v1b.
"""
import json
import os
import subprocess
import sys
from fractions import Fraction

import pytest
import torch

from conftest import SRC, V1, tiny_model
from metrix_e1v1b import evaluate as E
from metrix_e1v1b import mode as M
from metrix_e1v1b import pipeline as P
from metrix_e1v1b import stops as STP
from metrix_e1v1b import termination as TM
from metrix_e1v1b import train as T

sys.path.insert(0, str(V1))
import run_v1b  # noqa: E402


# ------------------------------------------------------------------------------------------- the commands

def test_the_six_commands_and_no_reduction_for_formal():
    ap = run_v1b.parser()
    assert set(run_v1b.COMMANDS) == {"gpu-trial", "formal", "smoke", "test-generate", "test-evaluate",
                                     "termination-check"}
    for cmd in ("formal", "test-generate", "test-evaluate"):
        with pytest.raises(SystemExit):
            ap.parse_args([cmd, "--steps-per-pass", "2", "--inputs", "i", "--work", "w"])
        with pytest.raises(SystemExit):
            ap.parse_args([cmd, "--eval-units", "2", "--inputs", "i", "--work", "w"])
        assert run_v1b.build_mode(ap.parse_args([cmd, "--inputs", "i", "--work", "w"])) is M.FORMAL_MODE
    assert run_v1b.build_mode(ap.parse_args(["gpu-trial", "--inputs", "i", "--work", "w"])) is M.FORMAL_MODE
    with pytest.raises(SystemExit):              # the formal GPU trial takes no reduction
        run_v1b.build_mode(ap.parse_args(["gpu-trial", "--steps-per-pass", "2", "--inputs", "i", "--work", "w"]))
    with pytest.raises(SystemExit):              # the smoke needs both reductions
        run_v1b.build_mode(ap.parse_args(["gpu-trial", "--smoke", "--steps-per-pass", "2", "--inputs", "i", "--work",
                                          "w"]))
    for argv in (["smoke"], ["gpu-trial", "--smoke"]):
        s = run_v1b.build_mode(ap.parse_args(argv + ["--steps-per-pass", "2", "--eval-units", "3", "--inputs", "i",
                                                     "--work", "w"]))
        assert (s.name, s.steps_per_pass, s.eval_units, s.label) == ("smoke", 2, 3, M.SMOKE_LABEL)


def test_smoke_preflight_mode(contract, tok, data_rows):
    """The smoke test's step 2: smoke reductions plus the protocol's preflight steps; one check and one evaluation
    after step 20 (the on_event callback is required); formal mode still takes no reduction."""
    sp = M.smoke_preflight_mode(M.smoke_mode(2, 1), contract)
    assert sp.smoke and sp.timing_only and not sp.preflight and sp.preflight_steps == contract.preflight_steps == 20
    assert M.preflight_mode(contract).timing_only and not M.FORMAL_MODE.timing_only and not M.smoke_mode(2).timing_only
    with pytest.raises(ValueError):
        M.smoke_preflight_mode(M.FORMAL_MODE, contract)
    with pytest.raises(ValueError):
        M.RunMode(M.FORMAL, preflight_steps=20)
    seen = []

    def on_event(e):
        seen.append((e["kind"], e["step"]))
        return {"a_q": Fraction(0)} if e["kind"] == "check" else {}
    res = T.train_run(tiny_model(), tok, data_rows, T.RunSpec("A", 101), contract, sp, "cpu", on_event=on_event)
    assert res.steps_run == 20 and res.steps_per_pass == 2 and seen == [("check", 20), ("preflight", 20)]
    with pytest.raises(Exception, match="on_event"):
        T.train_run(tiny_model(), tok, data_rows, T.RunSpec("A", 101), contract, sp, "cpu")
    with pytest.raises(Exception, match="preflight runs F, L and A only"):
        T.train_run(tiny_model(), tok, data_rows, T.RunSpec("S", 101), contract, sp, "cpu", on_event=on_event)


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
        self.current_step = self.current_key = k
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
def test_step2_measures_the_check_and_the_in_training_evaluation_and_stops_above_0_80(a_eval, blocked, fz, contract,
                                                                                     tok, data_rows, tmp_path,
                                                                                     monkeypatch):
    """Task Order 1.2 (h); v1b 10 step 2 (V1-I34): step 2 runs F, L (1e-4), A for 20 steps each, then one
    learning-quantity check (its event seconds: the method's t_chk; t_chk = the largest) and one complete DEV
    evaluation on the s_t path (eval mode, no gradient mode, gradients released), then N once (t_ev); the three windows
    of each method (model load and steps; check; evaluation) go to the preflight record; max_memory_reserved above
    0.80 x the device's total memory (exact; 80 of 100 is within) stops BLOCKED without a stop code after the record
    is committed with the stop. The CUDA counters are replaced here (the CPU has none)."""
    from metrix_e1v1b import compute as CP
    records = []
    monkeypatch.setattr(P, "finish_step", lambda r_, name, kind, rec, message, extra=(): records.append(
        (name, kind, rec, message)))
    values = {"F": (50, 55, 60), "L": (30, 35, 40), "A": (70, 75, a_eval)}      # steps, check, evaluation
    monkeypatch.setattr(P.CP, "memory_peaks", _peaks([v for m in ("F", "L", "A") for v in values[m]]))
    monkeypatch.setattr(P.CP, "total_memory", lambda device: 100)
    r = _PreflightRun(fz, contract, tok, data_rows, tmp_path)
    if blocked:
        with pytest.raises(P.ProtocolStop, match="max_memory_reserved of A exceeds 4/5") as e:
            P.step2(r)
        assert e.value.stop is None and e.value.status == "BLOCKED"
    else:
        P.step2(r)
    # F, L, A inside the training loop (no_grad set by train_run, gradients released); then N for t_ev, outside it
    assert r.calls == [(False, False, True)] * 3 + [(False, True, True)]
    [(name, kind, rec, message)] = records
    pre = rec["preflight"]
    assert (name, kind) == ("preflight_record.json", "preflight")
    for m, (st, ck, ev) in values.items():
        run = pre["runs"][m]
        w = run["in_training_evaluation"]
        assert (w["steps"]["max_memory_reserved"], w["check"]["max_memory_reserved"],
                w["evaluation"]["max_memory_reserved"]) == (st, ck, ev)
        assert w["after_step"] == contract.preflight_steps and w["seconds"] >= 0
        assert run["steps"] == 20 and run["check"]["after_step"] == 20 and run["check"]["event_seconds"] >= 0
        assert pre["memory_check"]["methods"][m]["max_memory_reserved"] == max(st, ck, ev)
        assert pre["memory_check"]["methods"][m]["over"] == (m == "A" and blocked)
    assert pre["runs"]["L"]["learning_rate"] == contract.preflight_l_lr == 1e-4
    assert pre["t_chk"]["max"] == max(pre["t_chk"][m] for m in ("F", "L", "A")) == pre["measured_seconds"]["t_chk"]
    [chk] = [x for x in pre["estimate"]["terms"] if x[1] == "t_chk"]               # t_chk in the ST11 formula
    assert chk == [836, "t_chk", pytest.approx(836 * pre["t_chk"]["max"])]
    assert pre["estimate_hours"] == pytest.approx(sum(x[2] for x in pre["estimate"]["terms"]) / 3600.0)
    assert pre["memory_check"]["fraction"] == "4/5" and pre["memory_check"]["bound_bytes"] == 80.0
    assert pre["memory_check"]["over"] == (["A"] if blocked else [])
    assert ("stopped" in pre) == blocked and (not blocked or pre["stopped"]["code"] is None)
    assert pre["st11"] in ("within bound", "smoke: would stop")
    assert CP.PREFLIGHT_MEMORY_FRACTION == Fraction(4, 5)


def test_preflight_memory_check_not_measured_on_the_cpu():
    from metrix_e1v1b import compute as CP
    out = CP.preflight_memory_check({m: {"steps": None, "evaluation": None} for m in ("F", "L", "A")}, None)
    assert out["measured"] is False and out["over"] == [] and out["methods"] == {} and out["bound_bytes"] is None
    assert CP.memory_peaks("cpu") is None and CP.total_memory("cpu") is None


# ------------------------------------------------------------------------- ST3 (ruling on stage B, item 7)

class _FakeRun:
    """The parts of pipeline.Run that step6 uses; train() only records the run and returns an end-of-run evaluation
    with the given Acc_CB and Acq."""
    stop_check = P.Run.stop_check
    specs = P.Run.specs

    def __init__(self, fz, contract, mode, acc_cb, acq):
        self.fz, self.contract, self.mode = fz, contract, mode
        self.plan = T.run_plan(contract)
        self.trained, self.smoke_stops, self.runs = [], [], {}
        self.end = {"kind": "end", "step": contract.methods["F_d0"].max_steps,
                    "summary": {"acc_cb": acc_cb, "acq": acq}}

    def log(self, msg):
        pass

    def step_start(self, k):
        pass

    def step_info(self, k):
        pass

    def train(self, spec):
        self.trained.append(spec.name)
        e = {"spec": spec, "evaluations": [self.end]}
        self.runs[spec.name] = e
        return e


@pytest.mark.parametrize("acc_cb, acq", [(Fraction(85, 100), Fraction(80, 100)), (Fraction(95, 100), Fraction(60, 100))])
def test_st3_stops_every_further_training(fz, contract, acc_cb, acq):
    """IB-55 as v1b 10 step 6 keeps it: ST3 on F@d0 seed 101 -> stop; no further training at all (F@d0 seeds 202 and
    303, S, Y; everything after step 6 is never reached)."""
    r = _FakeRun(fz, contract, M.FORMAL_MODE, acc_cb, acq)
    with pytest.raises(STP.Stop) as e:
        P.step6(r)
    assert e.value.stop == "ST3" and r.trained == ["F_d0-seed101"]
    assert e.value.action.startswith("停,不跑其余训练")


def test_st3_passes_or_is_recorded_in_smoke(fz, contract):
    want = ["F_d0-seed%d" % s for s in (101, 202, 303)] + ["%s-seed%d" % (m, s) for m in ("S", "Y")
                                                            for s in (101, 202, 303)]
    r = _FakeRun(fz, contract, M.FORMAL_MODE, Fraction(95, 100), Fraction(75, 100))
    P.step6(r)
    assert r.trained == want and r.st3 == "not triggered"
    r = _FakeRun(fz, contract, M.smoke_mode(1, 1), Fraction(0), Fraction(0))
    P.step6(r)                                                        # smoke: ST3 is recorded, the run continues
    assert r.trained == want and [s["stop"] for s in r.smoke_stops] == ["ST3"]


# ------------------------------------------------------------------------------------ test 14 on a real smoke

def test_14_on_a_real_smoke_output(tmp_path, inputs_dir):
    """Task Order section 2, the smoke: a minimal smoke run (1 step per pass, 1 unit per evaluation part) in a
    throw-away --work: segment T, segments 1 -> 7 each ended (committed and pushed to the local bare remote), the
    experiment record of steps 1-9, the TEST commands only as refusals (test-generate and test-evaluate refuse and
    write nothing: the code is not committed, or no Gate 0, Gate D or selection freeze record and no approval is
    committed and pushed in this repository; nothing is PENDING since the ruling of 2026-12-05), the synthetic TEST
    stage with its final status, the
    experiment record of steps 10-12; its repository passes the termination self-check (every reported file and
    field), the records carry the smoke label, the N DEV record holds N's state_sha256 (IB-47), no TEST file exists,
    and the real repository's results directory is untouched."""
    root = V1.parents[1]
    before = subprocess.run(["git", "-C", str(root), "status", "--porcelain", "--", "metrix/e1-v1b/results",
                             "metrix/e1-v1b/gpu_trial"], capture_output=True, text=True).stdout
    work = tmp_path / "work"
    env = dict(os.environ, PYTHONPATH=str(SRC))
    r = subprocess.run([sys.executable, str(V1 / "run_v1b.py"), "smoke", "--steps-per-pass", "1", "--eval-units", "1",
                        "--inputs", str(inputs_dir), "--work", str(work)], capture_output=True, text=True, env=env,
                       cwd=str(root))
    assert r.returncode == 0 and r.stdout.rstrip().endswith("RESULT: PASS"), r.stdout[-3000:] + r.stderr[-3000:]
    repo = work / P.SMOKE_REPO_DIR
    fz = P.FZ.load(root)
    out = TM.check(fz, repo)
    assert out["result"] == "PASS" and not out["problems"], out["problems"]
    res = repo / "metrix/e1-v1b/results"
    for p in list(res.rglob("*.json")) + list((repo / "metrix/e1-v1b/gpu_trial").rglob("*.json")):
        assert json.loads(p.read_text(encoding="utf-8"))["label"] == M.SMOKE_LABEL, p
    n = json.loads((res / "n_dev_record.json").read_text(encoding="utf-8"))
    assert P.FZ.HEX64.fullmatch(n["state_sha256"])
    rep = json.loads((repo / "metrix/e1-v1b/smoke/smoke_report.json").read_text(encoding="utf-8"))
    assert rep["termination_self_check"]["result"] == "PASS" and rep["stop"] is None
    assert rep["gpu_trial"]["result"] == "PASS"
    assert [s["segment"] for s in rep["segments"]] == ["1", "2", "3", "4", "5", "6", "7"]
    assert rep["l_selection"]["excluded"] is False and rep["l_selection"]["selected"] == 3e-4
    assert all(v["refused"] and v["reason"] for k, v in rep["refusals"].items() if isinstance(v, dict))
    for k in ("test_generator", "test_evaluate_command"):          # a known refusal, not a crash (refusal_reason)
        v = rep["refusals"][k]
        assert any(p.match(v["reason"]) for p in P.REFUSAL_REASONS), v
        assert v["exception"] in (None,) + P.REFUSAL_CLASSES and v["returncode"] != 0, v
    sel = json.loads((res / "selection_freeze_record.json").read_text(encoding="utf-8"))
    assert sel["early_stop"]["stop"] is None and len(sel["test_checkpoints"]) == 18
    assert all(sel["comparable"][m] == {"0.70": "COMPARABLE", "0.80": "COMPARABLE"} for m in ("F", "A", "L"))
    f101 = json.loads((res / "runs/F-seed101.json").read_text(encoding="utf-8"))
    assert [c["step"] for c in f101["checks"]] == [15, 30, 45, 48, 51, 54, 57, 60, 63, 66]    # designed a_q (V1B-I6)
    assert [e["step"] for e in f101["evaluations"]] == [57, 66] and len(f101["checkpoints"]) == 2
    result = json.loads((res / "test_evaluation_result.json").read_text(encoding="utf-8"))
    assert result["final"]["final_status"] == "NOT_TESTED" and result["label"] == M.SMOKE_LABEL
    exps = sorted(res.glob("experiment_record_*.json"))
    assert [p.name.split("_")[2] for p in exps] == ["steps1-9", "steps10-12"]
    for name in ("gpu_clock.json", "device_ledger.json"):
        assert json.loads((res / name).read_text(encoding="utf-8"))["label"] == M.SMOKE_LABEL
    assert not [p for n_ in ("test_qa.jsonl", "general_test.jsonl", "d2_test.jsonl") for p in work.rglob(n_)]
    st = subprocess.run(["git", "-C", str(repo), "status", "--porcelain"], capture_output=True, text=True).stdout
    assert st == ""
    after = subprocess.run(["git", "-C", str(root), "status", "--porcelain", "--", "metrix/e1-v1b/results",
                            "metrix/e1-v1b/gpu_trial"], capture_output=True, text=True).stdout
    assert before == after
    # every record path the run wrote (the formal run writes the same names into this repository) can be staged
    # here: no rule of this repository's .gitignore files matches it
    rels = sorted(p.relative_to(repo).as_posix() for p in (repo / "metrix/e1-v1b").rglob("*")
                  if p.is_file() and ".git" not in p.parts)
    ig = subprocess.run(["git", "-C", str(root), "check-ignore", "--no-index", *rels], capture_output=True, text=True)
    assert ig.returncode == 1 and ig.stdout == "", ig.stdout
    assert any("/results/runs/" in x for x in rels) and any("/gpu_trial/" in x for x in rels)
