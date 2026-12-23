"""SANDBOX：不是证据

Unit tests of the SB1 logic that the smoke run cannot reach on the CPU or with its designed values: the check
schedule with the formal step numbers, the time and memory limits, the F-replay batch composition, the batch split
(no model, no data file); and the three stop paths of run_sb1.py on the smoke run (time limit before an arm, time
limit before a full evaluation inside an arm, memory rule inside an arm; smoke model, synthetic data, outputs in a
temporary directory; these need METRIX_INPUTS_DIR, the inputs directory of the smoke run).

  METRIX_INPUTS_DIR=DIR python -m pytest metrix/sandbox/sb1/test_sb1.py -q
"""
import os
import sys
from fractions import Fraction
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import sb1_data as SD      # noqa: E402
import sb1_train as TR     # noqa: E402

FORMAL = TR.Plan(s_max=240, coarse=12, fine=6, post_steps=60, post_interval=12, batch=8, warmup=30,
                 eval_batch_size=64)


def drive(sched, value):
    """Run a schedule with a value function of the step; returns the check steps."""
    steps = []
    for q in range(1, sched.max_steps + 1):
        if sched.is_check(q):
            steps.append(q)
            sched.record(q, value(q))
            if sched.done:
                break
    assert sched.done
    return steps


def test_stage1_coarse_fine_and_stop_at_080():
    sch = TR.StageSchedule(FORMAL, post=False)
    steps = drive(sch, lambda q: Fraction(min(q, 100), 100))      # 0.50 at 60 (coarse), >= 0.80 at 84
    assert steps == [12, 24, 36, 48, 60, 66, 72, 78, 84]
    assert (sch.q0, sch.reach) == (60, 84)


def test_fine_checks_stay_fine_when_a_falls_back():
    vals = {12: Fraction(1, 2), 18: Fraction(2, 5), 24: Fraction(2, 5), 30: Fraction(9, 10)}
    sch = TR.StageSchedule(FORMAL, post=False)
    assert drive(sch, lambda q: vals[q]) == [12, 18, 24, 30]


def test_stage1_never_reaches_stops_at_240():
    sch = TR.StageSchedule(FORMAL, post=False)
    steps = drive(sch, lambda q: Fraction(1, 10))
    assert steps == list(range(12, 241, 12)) and sch.reach is None


def test_stage1_never_reaches_after_switch_stops_at_240():
    sch = TR.StageSchedule(FORMAL, post=False)
    steps = drive(sch, lambda q: Fraction(1, 2) if q >= 36 else Fraction(0))
    assert steps[:3] == [12, 24, 36] and steps[-1] == 240 and all(b - a == 6 for a, b in zip(steps[2:], steps[3:]))


def test_stage2_reach_then_60_steps_every_12():
    sch = TR.StageSchedule(FORMAL, post=True)
    steps = drive(sch, lambda q: Fraction(min(q, 100), 100))
    assert steps == [12, 24, 36, 48, 60, 66, 72, 78, 84, 96, 108, 120, 132, 144]
    assert sch.reach == 84 and sch.max_steps == 300


def test_stage2_reach_at_240_runs_to_300():
    sch = TR.StageSchedule(FORMAL, post=True)
    steps = drive(sch, lambda q: Fraction(9, 10) if q == 240 else Fraction(1, 10))
    assert steps[-6:] == [240, 252, 264, 276, 288, 300] and sch.reach == 240


def test_stage2_never_reaches_ends_at_240():
    sch = TR.StageSchedule(FORMAL, post=True)
    assert drive(sch, lambda q: Fraction(3, 4))[-1] == 240 and sch.reach is None


def test_schedule_rejects_floats_and_non_check_steps():
    sch = TR.StageSchedule(FORMAL, post=False)
    with pytest.raises(TypeError):
        sch.record(12, 0.5)
    with pytest.raises(ValueError):
        sch.record(13, Fraction(1, 2))


class FakeClock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


def test_time_soft_limit_blocks_new_arm_and_evaluation_only():
    clk = FakeClock()
    g = TR.Guard(now=clk, memory=lambda: None)
    g.start()
    for kind, sec in (("load", 6.0), ("eval", 122.0), ("check", 16.0), ("step", 0.4)):
        g.observe(kind, sec)
    clk.t = 55 * 60 + 1
    with pytest.raises(TR.TimeLimit):
        g.may_start("load", "arm")
    with pytest.raises(TR.TimeLimit):
        g.may_start("eval", "evaluation")
    g.may_start("check", "check")          # 3301 + 24 < 3600
    g.may_start("step", "step")


def test_time_hard_limit_uses_the_estimates():
    clk = FakeClock()
    g = TR.Guard(now=clk, memory=lambda: None)
    g.start()
    g.observe("check", 16.0)
    g.observe("step", 0.4)
    g.observe("eval", 122.0)
    clk.t = 3600 - 20                       # 16 x 1.5 = 24 > 20
    with pytest.raises(TR.TimeLimit):
        g.may_start("check", "check")
    g.may_start("step", "step")
    clk.t = 3600 - 0.5
    with pytest.raises(TR.TimeLimit):
        g.may_start("step", "step")
    clk.t = 3600 - 150                      # eval 183 s estimated
    with pytest.raises(TR.TimeLimit):
        g.may_start("eval", "evaluation")


def test_defaults_before_measurement_are_conservative():
    clk = FakeClock()
    g = TR.Guard(now=clk, memory=lambda: None)
    g.start()
    clk.t = 3600 - 100
    with pytest.raises(TR.TimeLimit):
        g.may_start("load", "arm")          # default 120 s
    with pytest.raises(TR.TimeLimit):
        g.may_start("check", "check")       # default 120 s


def test_memory_rule_080():
    total = 85094825984
    g = TR.Guard(memory=lambda: (int(0.8 * total), total))
    g.check_memory("at 0.80 exactly")       # not above
    g = TR.Guard(memory=lambda: (int(0.8 * total) + 1, total))
    with pytest.raises(TR.MemoryLimit):
        g.check_memory("above 0.80")
    TR.Guard(memory=lambda: None).check_memory("cpu")


def test_replay_order_half_and_half_with_cycling():
    order = TR.replay_order(120, 120, 8, 300)
    assert len(order) == 300
    for s, k, i2, i1 in order:
        assert len(i2) == 4 and len(i1) == 4
    first = [i for _, _, _, i1 in order[:30] for i in i1]
    assert sorted(first) == list(range(120))                  # one cycle = every batch-1 sentence once
    second = [i for _, _, _, i1 in order[30:60] for i in i1]
    assert sorted(second) == list(range(120)) and second != first
    b2 = [i for _, _, i2, _ in order[:30] for i in i2]
    assert sorted(b2) == list(range(120))                     # one pass through batch 2 = 30 steps
    seq = TR.stage_order(120, 8, 1, "sb1:stage2:order:<k>")
    assert [i for _, _, idx in seq for i in idx] == b2        # the same permutation as F-seq / A-seq stage 2


def test_split_alternates_within_strata():
    facts = []
    for rel in ("capital", "river"):
        for st in ("natural", "random"):
            for i in range(4):
                facts.append({"fact_id": "%s-%s-%d" % (rel, st, i), "exposure": "learned", "relation": rel,
                              "stratum": st})
            facts.append({"fact_id": "%s-%s-u" % (rel, st), "exposure": "unread", "relation": rel, "stratum": st})
    sp = SD.split_batches(facts, expect_per_batch=8)
    assert sp["batch1"] == ["capital-natural-0", "capital-natural-2", "capital-random-0", "capital-random-2",
                            "river-natural-0", "river-natural-2", "river-random-0", "river-random-2"]
    assert not set(sp["batch1"]) & set(sp["batch2"])
    with pytest.raises(Exception):
        SD.split_batches(facts, expect_per_batch=120)


def test_split_refuses_odd_stratum():
    facts = [{"fact_id": "f%d" % i, "exposure": "learned", "relation": "r", "stratum": "natural"} for i in range(3)]
    with pytest.raises(Exception):
        SD.split_batches(facts)


# ---------------------------------------------------------------- the stop paths of run_sb1.py, on the smoke run
# run_sb1.main("--smoke") with a Guard that stops: the time limit before an arm, the time limit before a full
# evaluation inside an arm, the memory rule inside an arm. Outputs go to a temporary directory (SMOKE_DIR
# patched), not to metrix/sandbox/sb1/smoke/. Needs the inputs directory (Qwen tokenizer, config.json):
# METRIX_INPUTS_DIR, as the v1b tests.

INPUTS = os.environ.get("METRIX_INPUTS_DIR")
GUARD = TR.Guard                       # the class itself: the tests replace TR.Guard with a factory
needs_inputs = pytest.mark.skipif(not INPUTS, reason="METRIX_INPUTS_DIR not set")


def run_smoke_with(monkeypatch, tmp_path, guard_factory):
    import json
    import run_sb1 as RS
    monkeypatch.setattr(RS, "SMOKE_DIR", tmp_path / "out")
    monkeypatch.setattr(RS.TR, "Guard", guard_factory)
    code = RS.main(["--smoke", "--inputs", INPUTS, "--work", str(tmp_path / "work")])
    res = json.loads((tmp_path / "out" / RS.RESULT_JSON).read_text(encoding="utf-8"))
    md = (tmp_path / "out" / RS.SUMMARY_MD).read_text(encoding="utf-8")
    assert list(res)[0] == "label" and res["label"] == SD.SANDBOX_LABEL and md.startswith(SD.SANDBOX_LABEL + "\n")
    assert res["n_evaluation"] is not None and res["exit_code"] == code
    return code, res, md


@needs_inputs
def test_smoke_time_limit_before_an_arm(monkeypatch, tmp_path):
    code, res, md = run_smoke_with(monkeypatch, tmp_path, lambda: GUARD(soft=-1))
    assert code == 0 and res["end_reason"].startswith("time limit (normal end): arm F-seq not started")
    assert len(res["arms"]) == 1 and res["arms"][0]["ended"].startswith("time limit") and res["arms"][0]["checks"] == []
    assert "| F-seq | 阶段 1 结束 | — |" in md


class EvalLimitGuard(GUARD):
    def may_start(self, kind, what):
        if kind == "eval":
            raise TR.TimeLimit("%s not started (test: the soft limit reached)" % what)
        super().may_start(kind, what)


@needs_inputs
def test_smoke_time_limit_before_an_evaluation_inside_an_arm(monkeypatch, tmp_path):
    code, res, md = run_smoke_with(monkeypatch, tmp_path, EvalLimitGuard)
    arm = res["arms"][0]
    assert code == 0 and res["end_reason"].startswith("time limit (normal end): F-seq full DEV evaluation at stage 1")
    assert len(res["arms"]) == 1 and arm["ended"].startswith("time limit") and arm["evaluations"] == []
    assert arm["checks"] and arm["stages"]["1"]["steps"] == arm["checks"][-1]["step"]
    assert "| F-seq | 阶段 2 结束 | — |" in md


@needs_inputs
def test_smoke_memory_limit_inside_an_arm(monkeypatch, tmp_path):
    calls = []

    def memory():                      # the N evaluation passes; the first check inside the arm is above 0.80
        calls.append(1)
        return None if len(calls) == 1 else (81, 100)

    code, res, md = run_smoke_with(monkeypatch, tmp_path, lambda: GUARD(memory=memory))
    assert code == 3 and res["end_reason"].startswith("memory limit: F-seq base model load: max_memory_reserved 81")
    assert len(res["arms"]) == 1 and res["arms"][0]["ended"].startswith("memory limit")
    assert res["gpu_peak_reserved_seen"] == 81
