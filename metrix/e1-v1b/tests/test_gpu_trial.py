"""Segment T, the GPU trial (v1b protocol 10 step T, 13 ST20; Implementation Task Order V1.0 (E1-V1B) section 1.2 (f);
pipeline.trial_target, require_trial_machine, TrialParts, run_gpu_trial; compute.trial_memory_check; stops.st20).

  - One trial per machine: a second trial on a machine that has a committed trial record is refused (BLOCKED, no stop
    code) whatever that trial's decision; the first trial goes to gpu_trial/, the n-th redo (another machine) to
    gpu_trial/redo_<nn>/ and needs n pushed approvals of gpu_trial_redo (formal; one per redo).
  - Step 1 runs only on the machine (device full name and host name) of the last passing trial record.
  - ST20: the look-ahead on the trial's GPU time (0.5 h), a part over 0.80 x total memory, any problem -> ST20,
    BLOCKED.
  - The command gpu-trial --smoke on the CPU with the smoke model: the four arms (seed 909; F 3e-5, L 1e-4, L 3e-4,
    A 1e-4), 12 steps with checks at 3, 6, 9, 12, the forced save and full DEV evaluation after the check at 6, the F
    checkpoint reloaded with its state_sha256, the TEST evaluation code on the DEV files; the record and the clock
    stand-in committed in the throw-away smoke repository, labelled; a second trial in the same --work is refused.
No model weights are loaded; no TEST data is generated or read.
"""
import json
import os
import subprocess
import sys
from fractions import Fraction
from types import SimpleNamespace

import pytest

from conftest import SRC, V1
from metrix_e1v1b import approvals as AP
from metrix_e1v1b import compute as CP
from metrix_e1v1b import mode as M
from metrix_e1v1b import pipeline as P
from metrix_e1v1b import stops as STP
from metrix_e1v1b.errors import ApprovalRefused, ProtocolStop
from test_testgate import approval, box, git, put  # noqa: F401  (box: the throw-away repository fixture)

HERE = {"device_name": "NVIDIA A100-SXM4-80GB", "hostname": "host-a", "total_memory": 85899345920}
OTHER = {"device_name": "NVIDIA A100-SXM4-80GB", "hostname": "host-b", "total_memory": 85899345920}


def _trial(here, result="PASS"):
    return {"kind": "gpu_trial", "device": {"name": here["device_name"], "hostname": here["hostname"],
                                            "total_memory": here["total_memory"]}, "decision": {"result": result}}


def test_trial_target_one_trial_per_machine_and_redo_approvals(box, monkeypatch):
    root, fzb = box
    r = SimpleNamespace(out_root=root, root=root, fz=fzb, mode=M.FORMAL_MODE)
    assert P.trial_target(r, HERE) == (root / P.TRIAL_REL, None)                   # the first trial
    for result in ("BLOCKED", "PASS"):
        put(root, P.TRIAL_REL + "/trial_record.json", _trial(HERE, result))
        with pytest.raises(ProtocolStop, match="a GPU trial already ran on this machine") as e:
            P.trial_target(r, HERE)                                                 # no redo on the same machine
        assert e.value.stop is None and e.value.status == "BLOCKED"
    with pytest.raises(ApprovalRefused, match="0 pushed approvals of gpu_trial_redo"):
        P.trial_target(r, OTHER)                                                    # a redo needs its approval
    put(root, AP.APPROVALS_REL + "/02_gpu_trial_redo.md", approval("02", "gpu_trial_redo"), push=False)
    with pytest.raises(ApprovalRefused):
        P.trial_target(r, OTHER)                                                    # committed, not pushed
    git(root, "push", "-q", "origin", "HEAD")
    assert P.trial_target(r, OTHER) == (root / P.TRIAL_REL / "redo_01", 1)
    put(root, P.TRIAL_REL + "/redo_01/trial_record.json", _trial(OTHER, "BLOCKED"))
    third = dict(OTHER, hostname="host-c")
    with pytest.raises(ApprovalRefused, match="1 pushed approvals of gpu_trial_redo at .*; 2 needed"):
        P.trial_target(r, third)                                                    # one approval per redo
    put(root, AP.APPROVALS_REL + "/03_gpu_trial_redo.md", approval("03", "gpu_trial_redo"))
    assert P.trial_target(r, third) == (root / P.TRIAL_REL / "redo_02", 2)
    assert [rel for rel, _ in P.trial_records(r)] == [P.TRIAL_REL + "/trial_record.json",
                                                      P.TRIAL_REL + "/redo_01/trial_record.json"]
    for here in (HERE, OTHER):
        with pytest.raises(ProtocolStop, match="already ran on this machine"):
            P.trial_target(r, here)


def test_step1_only_on_the_machine_of_the_last_passing_trial(box, monkeypatch):
    root, fzb = box
    r = SimpleNamespace(out_root=root, root=root, fz=fzb, mode=M.FORMAL_MODE)
    here = dict(HERE)
    monkeypatch.setattr(P, "this_machine", lambda r_: here)
    with pytest.raises(ProtocolStop, match="no passing GPU trial record is committed"):
        P.require_trial_machine(r)
    put(root, P.TRIAL_REL + "/trial_record.json", _trial(HERE, "BLOCKED"))
    with pytest.raises(ProtocolStop, match="no passing GPU trial record"):
        P.require_trial_machine(r)                                                  # a BLOCKED trial does not count
    put(root, P.TRIAL_REL + "/redo_01/trial_record.json", _trial(OTHER, "PASS"))
    with pytest.raises(ProtocolStop, match="is not the one of the last passing GPU trial") as e:
        P.require_trial_machine(r)                                                  # host-a is not host-b
    assert e.value.stop is None and e.value.status == "BLOCKED"
    here.update(OTHER)
    out = P.require_trial_machine(r)
    assert out["record"] == P.TRIAL_REL + "/redo_01/trial_record.json" and out["same_machine"]
    here.update(device_name="NVIDIA A100-PCIE-80GB")                                # same host, another device
    with pytest.raises(ProtocolStop, match="is not the one of the last passing"):
        P.require_trial_machine(r)


def test_step1_a_different_machine_stops_before_step_1_begins(box, monkeypatch):
    """V1B-I18 (work commit 1, code-reviewer round 1, MAJOR 2): the machine check runs before step 1 begins, so a
    formal run on another machine stops before anything is written (step_start is not called: step1_started stays
    False and final_record keeps the experiment record in <work>)."""
    root, fzb = box
    started = []
    r = SimpleNamespace(out_root=root, root=root, fz=fzb, mode=M.FORMAL_MODE, step_start=started.append)
    monkeypatch.setattr(P, "this_machine", lambda r_: dict(HERE))
    put(root, P.TRIAL_REL + "/trial_record.json", _trial(OTHER, "PASS"))
    with pytest.raises(ProtocolStop, match="is not the one of the last passing GPU trial") as e:
        P.step1(r)
    assert e.value.stop is None and e.value.status == "BLOCKED" and started == []


def test_st20_time_look_ahead_memory_and_problems(fz, contract):
    gt = contract.gpu_trial
    clock = SimpleNamespace(used=lambda: 1700.0)
    parts = P.TrialParts("cpu", clock, gt.hours_cap * 3600.0)
    parts.time_check(100.0)                                                         # 1800 s: not over 0.5 h
    with pytest.raises(STP.Stop, match="would exceed 1800 s") as e:
        parts.time_check(100.5)
    assert e.value.stop == "ST20" and e.value.status == "BLOCKED"
    P.TrialParts("cpu", None, 1.0).time_check(1e9)                                  # smoke: no clock, no look-ahead
    mem = lambda v: {"max_memory_allocated": v - 1, "max_memory_reserved": v}
    ps = [{"part": "a", "memory": mem(80)}, {"part": "b", "memory": mem(81)}, {"part": "c", "memory": None}]
    assert CP.trial_memory_check(ps, 100, gt.memory_fraction) == ["b"]              # exact: 80 of 100 is within
    assert CP.trial_memory_check(ps, None, gt.memory_fraction) == []                # the CPU: not measured
    assert gt.memory_fraction == Fraction(4, 5) and gt.hours_cap == 0.5
    STP.st20(fz, contract, [])
    with pytest.raises(STP.Stop, match="ST20") as e:
        STP.st20(fz, contract, ["exception: KeyError('x')"])
    assert e.value.status == "BLOCKED"


def test_gpu_trial_smoke_command(tmp_path, inputs_dir):
    """The command on the CPU: PASS; the record holds the four arms with their checks and the forced save after the
    check at 6, the reload equal, the TEST code path on DEV, per-part seconds (no CUDA peaks on the CPU); a second
    trial into the same --work is refused."""
    root = V1.parents[1]
    before = subprocess.run(["git", "-C", str(root), "status", "--porcelain", "--", "metrix/e1-v1b/gpu_trial"],
                            capture_output=True, text=True).stdout
    env = dict(os.environ, PYTHONPATH=str(SRC))
    cmd = [sys.executable, str(V1 / "run_v1b.py"), "gpu-trial", "--smoke", "--steps-per-pass", "1", "--eval-units",
           "1", "--inputs", str(inputs_dir), "--work", str(tmp_path / "work")]
    r = subprocess.run(cmd, capture_output=True, text=True, env=env, cwd=str(root))
    assert r.returncode == 0 and r.stdout.rstrip().endswith("RESULT: PASS"), r.stdout[-3000:] + r.stderr[-3000:]
    assert "gpu-trial (smoke): PASS" in r.stdout
    repo = tmp_path / "work" / P.SMOKE_REPO_DIR
    rec = json.loads((repo / P.TRIAL_REL / "trial_record.json").read_text(encoding="utf-8"))
    assert rec["label"] == M.SMOKE_LABEL and rec["mode"] == "smoke" and rec["kind"] == "gpu_trial"
    assert rec["decision"]["result"] == "PASS" and rec["decision"]["stop"] is None and rec["seed"] == 909
    order = ["trial_F-seed909", "trial_L-lr0.0001-seed909", "trial_L-lr0.0003-seed909", "trial_A-seed909"]
    arms = [p["arm"] for p in rec["parts"] if p["arm"] is not None]
    assert sorted(rec["runs"]) == sorted(order) and sorted(set(arms), key=arms.index) == order    # the run order
    assert [rec["runs"][n]["learning_rate"] for n in order] == [3e-5, 1e-4, 3e-4, 1e-4]
    for name, run in rec["runs"].items():
        assert run["steps_run"] == 12 and [c["step"] for c in run["checks"]] == [3, 6, 9, 12], name
        assert [e["step"] for e in run["events"] if "checkpoint" in e] == [6], name
    assert rec["reload"]["equal"] is True and rec["test_code_path"]["files"]
    assert {p["part"] for p in rec["parts"]} >= {"base load", "learning-quantity check", "forced save",
                                                 "full DEV evaluation", "training step", "reload",
                                                 "TEST-code-path evaluation"}
    assert all(p["memory"] is None for p in rec["parts"]) and rec["device"]["name"] == "cpu (smoke)"
    assert json.loads((repo / P.TRIAL_REL / "gpu_clock.json").read_text(encoding="utf-8"))["label"] == M.SMOKE_LABEL
    log = subprocess.run(["git", "-C", str(repo), "log", "--format=%s", "-1"], capture_output=True, text=True).stdout
    assert "GPU trial record" in log
    st = subprocess.run(["git", "-C", str(repo), "status", "--porcelain"], capture_output=True, text=True).stdout
    assert st == ""
    r2 = subprocess.run(cmd, capture_output=True, text=True, env=env, cwd=str(root))
    assert r2.returncode != 0 and r2.stdout.rstrip().endswith("RESULT: FAIL"), r2.stdout[-2000:] + r2.stderr[-2000:]
    after = subprocess.run(["git", "-C", str(root), "status", "--porcelain", "--", "metrix/e1-v1b/gpu_trial"],
                           capture_output=True, text=True).stdout
    assert before == after
