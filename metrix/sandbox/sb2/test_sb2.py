"""SANDBOX：不是证据

Tests of SB2 (CPU; no model weights; the smoke model is random). Run from the repository root:
  SB2_INPUTS=DIR python -m pytest -q metrix/sandbox/sb2/test_sb2.py
SB2_INPUTS: a directory with qwen_tokenizer/ and qwen_model/config.json; the tests that need it are skipped without it.

- no TEST: the SB2 sources name no TEST file, split or function (static scan), and fetch_nontest downloads no TEST
  file (the download function replaced by a recorder);
- the check schedule, the time rules, the watchdog, the run order and the NOT_RUN / CUT handling of run_all;
- the training step: sb2_train.run_stage gives the same state_sha256 as metrix_e2.train.train_stage after the same
  steps (F stage 1, A stage 1, F-rep1 stage 2) and the snapshot / restore of the CPU copy is exact;
- the analysis: the original-rule simulation reproduces E2's recorded outcomes of F stage 1 seeds 101 (REACHED at 66)
  and 202 (OVERSHOOT at 69); Delta, phases, matching on made-up series; the simulated-clock designs cross the levels at
  the steps of estimate_gpu_time.SCENARIO.
"""
import dataclasses
import json
import os
import re
import sys
from fractions import Fraction
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import sb2_data as SD                           # noqa: E402
import sb2_train as TR                          # noqa: E402
import sb2_analysis as AN                       # noqa: E402
import estimate_gpu_time as EST                 # noqa: E402
import run_sb2 as RUN                           # noqa: E402
from metrix_e2 import contract_e2 as CE         # noqa: E402
from metrix_e2 import data as D                 # noqa: E402
from metrix_e2 import damage_data as DD         # noqa: E402
from metrix_e2 import frozen_e2 as FE           # noqa: E402
from metrix_e2 import mode as M                 # noqa: E402
from metrix_e2 import models as MD              # noqa: E402
from metrix_e2 import train as T                # noqa: E402

INPUTS = os.environ.get("SB2_INPUTS")
needs_inputs = pytest.mark.skipif(not INPUTS, reason="SB2_INPUTS (qwen_tokenizer/, qwen_model/config.json) not set")
F = Fraction


@pytest.fixture(scope="module")
def fz():
    return FE.load(SD.REPO_ROOT)


@pytest.fixture(scope="module")
def contract(fz):
    return CE.load(fz)


# ------------------------------------------------------------------------------------------------ no TEST

SOURCES = ("sb2_data.py", "sb2_train.py", "sb2_analysis.py", "run_sb2.py", "estimate_gpu_time.py", "check_trace.py")
FORBIDDEN = (r"d2_test", r"d1_test", r"test_qa", r"general_test", r"test_data", r"testgate", r"trial_test",
             r"TEST_LOAD", r"test_load", r"PART_FILES", r"split\s*=\s*['\"]test", r"['\"]test['\"]",
             r"fetch_inputs\(", r"check_inputs\(", r"generate\(fz", r"count_rows\(", r"build_d1_test",
             r"build_d2_test", r"evaluate_model\(")       # names, and calls (docstrings may name what is not called)


def test_sources_name_no_test():
    """The only TEST name in the SB2 sources is the key of the input SB2 leaves out (sb2_data.NOT_USED_INPUT)."""
    hits = []
    for name in SOURCES:
        text = (HERE / name).read_text(encoding="utf-8")
        for pat in FORBIDDEN:
            for m in re.finditer(pat, text):
                line = text[:m.start()].count("\n") + 1
                hits.append((name, line, m.group(0)))
    allowed = [("sb2_data.py", n, "d2_test") for n in [
        i + 1 for i, ln in enumerate((HERE / "sb2_data.py").read_text(encoding="utf-8").splitlines())
        if ln.startswith('NOT_USED_INPUT = "d2_test_source"')]]
    assert len(allowed) == 1
    assert hits == allowed


def test_nontest_layout_leaves_out_the_test_source(fz, tmp_path):
    paths = SD.nontest_input_paths(fz, tmp_path)
    assert SD.NOT_USED_INPUT not in paths
    dp = DD.damage_params(fz.v1b)
    assert all(Path(p).name != Path(dp.d2_test_file).name for p in paths.values())
    assert any(Path(p).name == Path(dp.d2_dev_file).name for p in paths.values())


def test_fetch_downloads_no_test_file(fz, tmp_path, monkeypatch):
    import huggingface_hub
    calls = []
    monkeypatch.setattr(huggingface_hub, "hf_hub_download", lambda *a, **k: calls.append((a, k)))
    monkeypatch.setattr(SD, "check_nontest_inputs", lambda fz_, d: ({}, {}))
    SD.fetch_nontest(fz, tmp_path)
    dp = DD.damage_params(fz.v1b)
    files = [a[1] if len(a) > 1 else k.get("filename") for a, k in calls]
    assert dp.d2_test_file not in files and dp.d2_dev_file in files
    assert not any("test" in Path(f).name for f in files)


# ------------------------------------------------------------------------------------------------ plan, schedule

def test_plan_matches_the_frozen_contract(contract):
    assert TR.check_plan(contract)
    assert [r.name for r in TR.RUNS] == ["F-stage1-707", "F-seq-707", "F-cons-707", "F-rep4-707", "F-rep1-707",
                                         "F-stage1-808", "A-stage1-707", "A-seq-707"]
    assert TR.snapshot_runs() == {"F-stage1-707", "F-seq-707", "A-stage1-707"}
    assert {k: contract.stages[k].s_max for k in TR.MESSAGE_S_MAX} == TR.MESSAGE_S_MAX
    bad = dataclasses.replace(contract, stages=dict(contract.stages, **{
        "F-rep4.stage2": dataclasses.replace(contract.stages["F-rep4.stage2"], s_max=240)}))
    with pytest.raises(Exception, match="S_max 240"):
        TR.check_plan(bad)


def test_schedule_coarse_switch_per_step_stop():
    s = TR.Schedule(180, F(11, 48))
    assert [q for q in range(1, 25) if s.kind(q)] == [6, 12, 18, 24]
    assert s.record(6, F(1, 2)) == []
    assert s.record(12, F(168, 240)) == ["switch"]
    assert s.kind(13) == "step" and s.kind(14) == "step"
    assert s.record(13, F(191, 240)) == []
    assert s.record(14, F(192, 240)) == ["snap"]
    assert s.record(15, F(150, 240)) == []                 # a falls back: the checks stay per-step
    assert s.kind(16) == "step"
    assert s.record(16, F(221, 240)) == ["stop"] and s.done and s.kind(17) is None
    assert (s.switch, s.first_snap, s.first_stop) == (12, 14, 16)


def test_schedule_jump_and_s_max():
    s = TR.Schedule(12, F(0))
    assert s.record(6, F(0)) == []
    with pytest.raises(Exception):
        s.record(7, F(0))
    assert s.record(12, F(200, 240)) == ["switch", "snap", "s_max"] and s.done
    s = TR.Schedule(150, F(170, 240))                       # a_0 >= 0.70: per-step from step 1
    assert s.switch == 0 and s.kind(1) == "step"
    s = TR.Schedule(150, F(4, 5))
    assert s.first_snap == 0 and not s.done
    s = TR.Schedule(150, F(221, 240))                       # a_0 >= 0.92: 0 steps
    assert s.done and s.kind(1) is None and s.first_stop == 0
    with pytest.raises(Exception):
        TR.Schedule(151, F(0))
    with pytest.raises(Exception):
        TR.Schedule(150, 0.5)


# ------------------------------------------------------------------------------------------------ time rules

class FakeClock:
    def __init__(self):
        self.t = 0.0

    def now(self):
        return self.t


def test_guard_soft_hard_and_estimates():
    c = FakeClock()
    g = TR.Guard(now=c.now, watchdog=False)
    g.start()
    assert g.may_start_run()
    with g.op("step_F", "s1") as r:
        c.t += 10.0
    assert r["seconds"] >= 0 and g.largest["step_F"] == r["seconds"]
    g.observe("check_full", 100.0)
    c.t = TR.HARD_SECONDS - 149.0                            # 1.5 x 100 = 150 > 149 left
    with pytest.raises(TR.TimeLimit, match="not started"):
        g.may_start("check_full", "c")
    c.t = TR.HARD_SECONDS - 151.0
    g.may_start("check_full", "c")
    c.t = TR.SOFT_SECONDS - 0.5
    assert g.may_start_run()
    c.t = TR.SOFT_SECONDS
    assert not g.may_start_run()
    c.t = TR.HARD_SECONDS - 200.0
    with pytest.raises(TR.TimeLimit, match="hard stop"):
        with g.op("step_F", "late"):
            c.t = TR.HARD_SECONDS + 1.0
    assert TR.Guard(watchdog=False).estimate("check_target") == TR.DEFAULT_ESTIMATE["check_target"]


def test_sim_clock_advances_by_the_costs():
    clock = TR.SimClock(EST.COSTS)
    g = TR.Guard(now=clock.now, sim=clock, watchdog=False)
    g.start()
    with g.op("check_full", "c") as r:
        pass
    assert r["seconds"] == EST.COSTS["check_full"] and g.seconds() == EST.COSTS["check_full"]
    assert "real_seconds" in r


def test_watchdog_ends_the_process():
    import threading
    ended = threading.Event()
    codes = []

    def exit_fn(code):
        codes.append(code)
        ended.set()
    g = TR.Guard(hard=0.05, grace=0.0, exit_fn=exit_fn)
    g.start()
    assert ended.wait(5.0) and codes == [TR.WATCHDOG_EXIT]
    g2 = TR.Guard(hard=0.2, grace=0.0, exit_fn=exit_fn)
    g2.start()
    g2.stop_watchdog()
    import time
    time.sleep(0.4)
    assert codes == [TR.WATCHDOG_EXIT]


def test_run_all_order_cut_not_run_and_dependencies(monkeypatch):
    c = FakeClock()
    g = TR.Guard(now=c.now, watchdog=False)
    g.start()
    started, starts = [], {}

    def fake(ctx, rd, out, start=None, keep_snapshot=False):
        started.append(rd.name)
        starts[rd.name] = None if start is None else start["run"]
        out["status"] = TR.DONE
        out["gpu_seconds"] = 0.0
        c.t += 600.0
        if rd.name == "F-seq-707":
            return None                                     # never >= 0.80: F-cons has no start
        if rd.name == "F-rep1-707":
            raise TR.TimeLimit("test")
        return {"state": {}, "values": {}, "run": rd.name, "step": 1} if keep_snapshot else None

    monkeypatch.setattr(TR, "run_stage", fake)
    ctx = type("Ctx", (), {"guard": g, "log": staticmethod(lambda m: None), "write": None})()
    runs = []
    end = TR.run_all(ctx, runs)
    assert started == ["F-stage1-707", "F-seq-707", "F-rep4-707", "F-rep1-707"]
    assert starts["F-rep4-707"] == "F-stage1-707"
    st = {r["run"]: r["status"] for r in runs}
    assert st["F-cons-707"] == TR.NOT_RUN and "no model" in runs[2]["end"]
    assert [st[n] for n in ("F-stage1-808", "A-stage1-707", "A-seq-707")] == [TR.NOT_RUN] * 3
    assert "time limit during F-rep1-707" in end
    # the 55-minute rule
    c.t = 0.0
    g2 = TR.Guard(now=c.now, watchdog=False)
    g2.start()
    monkeypatch.setattr(TR, "run_stage", lambda ctx, rd, out, start=None, keep_snapshot=False: (
        out.update(status=TR.DONE, gpu_seconds=0.0), setattr(c, "t", c.t + 1700.0),
        {"state": {}, "values": {}, "run": rd.name, "step": 1} if keep_snapshot else None)[-1])
    ctx2 = type("Ctx", (), {"guard": g2, "log": staticmethod(lambda m: None), "write": None})()
    runs2 = []
    end2 = TR.run_all(ctx2, runs2)
    assert [r["status"] for r in runs2] == [TR.DONE, TR.DONE] + [TR.NOT_RUN] * 6
    assert "no new run" in end2 and "no new run" in runs2[2]["end"]


# ------------------------------------------------------------------------------------------------ training step

@pytest.fixture(scope="module")
def smoke(fz, contract):
    if not INPUTS:
        pytest.skip("SB2_INPUTS not set")
    from metrix_e2 import compute as CP
    CP.set_determinism(contract)
    tok = SD.load_tokenizer(fz, INPUTS)
    rows, batches = SD.synthetic_data(fz, tok, contract.v1b.training.anchor_n_docs)
    cfg, _ = MD.smoke_config(fz, INPUTS)
    b_rows = {k: D.batch_rows(rows["train_F.jsonl"], v) for k, v in batches.items()}
    seqs = T.encode_batches(tok, b_rows, contract.v1b.training.endoftext_id)
    return {"tok": tok, "rows": rows, "batches": batches, "cfg": cfg, "seqs": seqs,
            "anchors": [r["ids"] for r in rows["anchor_text.jsonl"]],
            "questions": SD.batch_questions(rows["dev_qa.jsonl"], batches)}


def _ctx(contract, sm, designer):
    return TR.Context(contract=contract, tok=sm["tok"], rows=sm["rows"], batches=sm["batches"],
                      questions=sm["questions"], seqs=sm["seqs"], anchors=sm["anchors"], device="cpu",
                      guard=TR.Guard(watchdog=False), memory=TR.Memory("cpu"),
                      load_base=lambda: MD.smoke_model(sm["cfg"], "cpu"), n_values={"batch1": F(0), "batch2": F(0)},
                      n_source="test", qa_batch_size=64, designer=designer, verify_snapshots=True,
                      log=lambda m: None)


@needs_inputs
@pytest.mark.parametrize("stage", ["F-stage1", "A-stage1", "F-rep1.stage2"])
def test_step_equals_e2_train_stage(contract, smoke, stage):
    n = 6
    ctx = _ctx(contract, smoke, lambda run, q, b: F(23, 24))          # a >= 0.92 at the first check (step 6)
    ctx.guard.start()
    out = {}
    rd = TR.RunDef("T-%s-707" % stage, stage, 707)
    snap = TR.run_stage(ctx, rd, out, keep_snapshot=True)
    assert out["status"] == TR.DONE and out["steps_run"] == n and snap["step"] == n
    spec = dataclasses.replace(T.stage_spec(contract, stage, 707), steps=n, fixed_checks=(n,))
    model = MD.smoke_model(smoke["cfg"], "cpu")
    base = T.make_base_copy(model) if spec.method == "A" else None
    res = T.train_stage(model, smoke["seqs"], spec, contract, M.smoke_mode(2), "cpu", None,
                        lambda ev: {"acq1": F(0), "acq2": F(0)}, base=base,
                        anchors=smoke["anchors"] if base is not None else None,
                        streams_n=len(smoke["seqs"]["batch1"]))
    assert res.steps_run == n
    assert T.state_sha256(model) == out["snapshot"]["state_sha256"] == snap["state_sha256"]
    assert [e["rows"] for e in res.log] == [e["rows"] for e in out["log"]]
    assert [e["loss"] for e in res.log] == [e["loss"] for e in out["log"]]


@needs_inputs
def test_snapshot_restore_exact_and_tied(contract, smoke):
    import torch
    m = MD.smoke_model(smoke["cfg"], "cpu")
    sha = T.state_sha256(m)
    snap = TR.snapshot_state(m)
    tied = [k for k in snap if k.endswith("lm_head.weight")]
    if tied and getattr(smoke["cfg"], "tie_word_embeddings", False):
        assert snap["lm_head.weight"] is snap["model.embed_tokens.weight"]
    with torch.no_grad():
        for p in m.parameters():
            p.add_(1.0)
    assert T.state_sha256(m) != sha
    m.load_state_dict(snap, strict=True)
    assert T.state_sha256(m) == sha


# ------------------------------------------------------------------------------------------------ analysis

def _e2_run(seed):
    rec = json.loads((SD.REPO_ROOT / "metrix" / "e2" / "results" / "runs" / ("F-stage1-%d.json" % seed)).read_text())
    checks = [{"step": c["step"], "kind": "check_full", "acq1": F(c["acq1"]), "acq2": F(c["acq2"])}
              for c in rec["checks"]]
    return rec, {"run": "F-stage1-%d" % seed, "stage": "F-stage1", "number": 1, "s_max": rec["s_max"],
                 "target_batch": "batch1", "start": {"a0": F(rec["start"]["a0"])}, "switch_step": None,
                 "checks": checks, "status": TR.DONE}


@pytest.mark.parametrize("seed", [101, 202])
def test_original_rule_reproduces_e2(contract, seed):
    rec, run = _e2_run(seed)
    got = AN.e2_rule(run, contract.checks, contract.stages["F-stage1"].tau_os)
    assert got["outcome"] == rec["stop"]["outcome"] and got["s_star"] == rec["stop"]["s_star"]
    assert got["a"] == F(rec["stop"]["a_s_star"]) and got["assumed_below_080"] == []


def _run(name, number, target, a0, coarse, steps, first_080=None, status=TR.DONE, s_max=150, other=None):
    """A made-up run entry: coarse {q: a} (480-question checks) then per-step {q: a} after the first."""
    key = "acq%s" % target[-1]
    checks = [{"step": q, "kind": "check_full", key: a, "seconds": 1.0} for q, a in sorted(coarse.items())]
    sw = min(steps) if steps else None
    if steps:
        checks.append({"step": sw, "kind": "check_target", key: steps[sw], "events": ["switch_rescore"],
                       "seconds": 0.5})
        checks += [{"step": q, "kind": "check_target", key: a, "seconds": 0.5} for q, a in sorted(steps.items())
                   if q > sw]
    for c in checks:
        for b, v in (other or {}).items():
            c.setdefault(b, v)
    return {"run": name, "stage": {1: "F-stage1", 2: "F-seq.stage2", 3: "F-cons.stage3"}[number], "number": number,
            "s_max": s_max, "target_batch": target, "start": {"a0": a0}, "switch_step": sw, "checks": checks,
            "status": status, "first_080": first_080, "method": "F", "log": []}


def test_series_deltas_rules_phases(contract):
    a = lambda n: F(n, 240)  # noqa: E731
    coarse = {6: a(60), 12: a(120), 18: a(170)}
    steps = {18: a(170), 19: a(180), 20: a(188), 21: a(191), 22: a(205), 23: a(214), 24: a(222)}
    run = _run("F-seq-707", 2, "batch2", a(40), coarse, steps, first_080={"step": 22, "a": a(205), "at": "per_step"})
    s = AN.per_step_series(run)
    assert s == sorted(steps.items())
    d = AN.deltas(s)
    assert d["delta1_max"] == a(14) and d["delta3_max"] == a(31) and d["n_delta1"] == 6
    assert d["delta1_median"] == F(a(8) + a(9), 2) and d["delta1_min"] == a(3)
    r = AN.e2_rule(run, contract.checks, F(1, 10))           # stage 2: checks 3, 6, ..., 21 (191 < 192), 24
    assert r["s_star"] == 24 and r["a"] == a(222) and r["outcome"] == T.OVERSHOOT
    assert r["assumed_below_080"] == [3, 9, 15]
    assert AN.e2_rule(run, contract.checks, F(1, 5))["outcome"] == T.REACHED
    cr = AN.candidate_rule(run)
    assert cr["s_star"] == 22 and cr["outcome"] == T.REACHED
    ph = AN.phases(s)
    assert ph[1]["stops"] == [(0, 22, a(205))]
    assert ph[3]["stops"] == [(0, 24, a(222)), (1, 22, a(205)), (2, 23, a(214))]
    assert (ph[3]["over_0.05"], ph[3]["over_0.10"]) == (3, 1)


def test_rule_undetermined_and_matching(contract):
    a = lambda n: F(n, 240)  # noqa: E731
    run = _run("F-rep1-707", 2, "batch2", a(40), {6: a(100), 12: a(170)}, {12: a(170), 13: a(193), 14: a(222)},
               first_080={"step": 13, "a": a(193), "at": "per_step"})
    assert AN.e2_rule(run, contract.checks, F(1, 10))["outcome"] == AN.UNDETERMINED     # check 15 not measured
    fseq = _run("F-seq-707", 2, "batch2", a(40), {6: a(170)}, {6: a(170), 7: a(196), 8: a(222)},
                first_080={"step": 7, "a": a(196), "at": "per_step"})
    an = [AN.analyze_run(r, contract) for r in (fseq, run)]
    m = AN.matching([fseq, run], an, contract)
    assert m["candidate_rule"]["F-rep1"]["difference"] == a(193) - a(196)
    assert m["candidate_rule"]["F-rep1"]["within_0.05"] is True
    assert m["e2_rule"]["F-rep1"]["difference"] is None


def test_summary_renders(contract):
    a = lambda n: F(n, 240)  # noqa: E731
    run = _run("F-stage1-707", 1, "batch1", F(11, 48), {6: a(100), 12: a(170)}, {12: a(170), 13: a(222)},
               first_080={"step": 13, "a": a(222), "at": "per_step"}, s_max=180, other={"acq2": a(30)})
    run.update(steps_run=13, gpu_seconds=1.0, first_092={"step": 13, "a": a(222), "at": "per_step"}, memory={},
               end="first a >= 0.92 at step 13", start={"from": "N", "step": None, "a0": F(11, 48)})
    res = {"runs": [run, {"run": "F-seq-707", "status": TR.NOT_RUN, "start": {"from": "F-stage1-707"},
                          "end": "x"}], "end_reason": "complete", "gpu_seconds": 1.0}
    md = AN.summary_md(res, AN.analyze(res, contract), "SMOKE")
    assert md.startswith(SD.SANDBOX_LABEL) and "F-seq-707 | NOT_RUN" in md


# ------------------------------------------------------------------------------------------------ smoke designs

def test_sim_designs_cross_at_the_scenario_steps():
    design = RUN.sim_design()
    for name, method, number, s_max, c0, f80, end, reaches, _ in EST.SCENARIO:
        tgt = "batch2" if number == 2 else "batch1"
        a0 = F(design[name][tgt](0), 240)
        s = TR.Schedule(s_max, a0)
        q = 0
        while not s.done:
            q += 1
            if s.kind(q):
                s.record(q, F(design[name][tgt](q), 240))
        assert (s.switch, s.first_snap) == (c0, f80), name
        assert (s.first_stop if reaches else q) == end, name
        assert reaches == (s.first_stop is not None), name


def test_estimate_expected_scenario():
    st = [x[1] for x in EST.schedule()]
    assert st == ["DONE", "DONE", "DONE", "CUT", "NOT_RUN", "NOT_RUN", "NOT_RUN", "NOT_RUN"]
    assert [r[0] for r in EST.SCENARIO] == [r.name for r in TR.RUNS]
