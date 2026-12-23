"""SANDBOX：不是证据

Tests of SB5 (CPU only; no model weights; the smoke model is random). From the repository root:
  SB5_INPUTS=DIR python -m pytest -v -p no:cacheprovider metrix/sandbox/sb5/test_sb5.py
SB5_INPUTS: SB3's non-TEST inputs and qwen_model/config.json (as for SB4); the tests that need them are skipped
without it.

OWNER_MESSAGE.md part C item 2 for SB5:
- no Metrix TEST file is opened: the SB5 sources name no TEST file (static scan with SB4's patterns; SB4's own test
  scans them as well) and the run's TEST guard is SB4's (its strace checks are in acceptance/);
- the plan: E2B's frozen check rule, the stages' streams and S_max, R-T = SB3's recipe, run 1's 90 steps = SB3 R-T-s1's
  s* and seed, the order = the estimate's, every stage 2 after a stage 1 of its seed (check_plan and its refusals);
- the designed check values of the smoke take every path they are meant to (E2B's CheckSchedule replayed: no checks,
  REACHED from a coarse switch, a_0 >= the threshold, COARSE_JUMP), and those of the simulated-clock smokes give
  their (switch, s*) exactly;
- the time stops: the Guard with SB5's first estimates (every operation kind of the run has one, and a simulated cost),
  run_all's NOT_RUN (55 minutes; a stage 2 without its stage 1) and CUT, the simulated-clock scenarios replayed by
  sb5_estimate.simulate and, when present, the outcome of the simulated-clock smokes (statuses and the clock);
- a stage 2 from a start at or above 4/5 trains 0 steps (the start's evaluation and D2');
- SB4's result read for D2' (absent, a smoke file in the A100 run, no method, a method) and N's D2' accuracy;
- the retention (E2B metrics.rho) by hand and on the E2B baselines; the analysis recomputed from the smoke output;
- the smoke output, when present: every run DONE on its designed path, a_0 of each stage 2 = its start's end value,
  D2' on the runs with checks only, snapshots restored exactly, no TEST path refused.
"""
import json
import os
import re
import sys
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import run_sb5 as RUN                           # noqa: E402  (installs SB4's TEST guard in this process)
import sb4_data as SD                           # noqa: E402
import sb4_eval as EV                           # noqa: E402
import sb4_limits as LM                         # noqa: E402
import sb5_analysis as AN                       # noqa: E402
import sb5_estimate as EST                      # noqa: E402
import sb3_train as TR                          # noqa: E402
from metrix_e2b import contract_e2 as CE        # noqa: E402
from metrix_e2b import frozen_e2 as FE          # noqa: E402
from metrix_e2b import metrics as MT            # noqa: E402
from metrix_e2b import train as T               # noqa: E402

INPUTS = os.environ.get("SB5_INPUTS")
F = Fraction
SD.install_test_guard()
# SB4's static patterns (metrix/sandbox/sb4/test_sb4.py FORBIDDEN), repeated here so that this file runs alone
FORBIDDEN = (r"test_qa", r"general_test", r"d2_test", r"d1_test", r"test_details", r"test_evaluation", r"test-",
             r"test_data", r"TEST_LOAD", r"test_load", r"\bsplit=", r"split\s*=\s*['\"]", r"['\"]test['\"]",
             r"['\"]TEST['\"]", r"build_d1_test", r"build_d2_test", r"count_rows\(", r"fetch_inputs\(",
             r"check_inputs\(", r"generate\(fz", r"listdir\(", r"scandir\(", r"os\.walk", r"rglob")


@pytest.fixture(scope="module")
def fz():
    return FE.load(SD.REPO_ROOT)


@pytest.fixture(scope="module")
def contract(fz):
    return CE.load(fz)


# ------------------------------------------------------------------------------------------------ no TEST

def test_sources_name_no_test():
    hits = []
    for p in sorted(x for x in HERE.glob("*.py") if not x.name.startswith("test_")):
        text = p.read_text(encoding="utf-8")
        for i, ln in enumerate(text.splitlines(), 1):
            hits += [(p.name, i, pat) for pat in FORBIDDEN if re.search(pat, ln)]
        for m in re.finditer(r"evaluate_model\(([^)]*)\)", text):
            assert "parts=P.EVAL_PARTS" in m.group(1) and "split" not in m.group(1), (p.name, m.group(0))
    assert hits == []
    assert RUN.SD is SD and SD._GUARD["installed"]


def test_guard_refuses_a_test_file_and_lets_the_sb5_inputs_through():
    for name in SD.TEST_GUARD_NAMES:
        p = SD.E2B_RESULTS / name
        if p.exists():
            before = len(SD._GUARD["refused"])
            with pytest.raises(PermissionError, match="SB4 TEST guard"):
                open(p, "rb").close()
            assert SD._GUARD["refused"][before:] == [str(p)]
    for p in (AN.N_RECORD, AN.SB3_RESULT, RUN.SB4_RESULT[True]) + tuple(
            AN.E2B_RUNS / ("%s.json" % n) for s in AN.BASELINES.values() for n in s) + tuple(
            AN.E2B_RUNS / ("%s.json" % n) for n in AN.STAGE1_BASELINES):
        open(p, "rb").close()


# ------------------------------------------------------------------------------------------------ the plan

def test_plan_against_the_contract_and_the_records(contract):
    assert RUN.check_plan(contract)
    assert [(r.name, r.number, r.seed, r.stage_key, r.start, r.checks, r.steps) for r in RUN.RUNS] == [
        ("R-T-s1-101", 1, 101, "F-stage1", None, False, 90),
        ("R-T-s2-101", 2, 101, "F-seq.stage2", "R-T-s1-101", True, None),
        ("R-T-s1-202", 1, 202, "F-stage1", None, True, None),
        ("R-T-s2-202", 2, 202, "F-seq.stage2", "R-T-s1-202", True, None),
        ("R-T-rep4-s2-101", 2, 101, "F-rep4.stage2", "R-T-s1-101", True, None)]
    assert tuple(r.name for r in RUN.RUNS) == EST.ORDER
    assert RUN.RECIPE == TR.RECIPES["R-T"] and AN.sb3_run("R-T-s1")["s_star"] == 90
    assert {k: contract.stages[k].s_max for k in RUN.STAGE_PARTS} == EST.S_MAX
    assert contract.stages["F-rep4.stage2"].target == "Acq2" and contract.stages["F-stage1"].target == "Acq1"


@pytest.mark.parametrize("bad, match", [
    ((RUN.Sb5Run("R-T-s1-101", 1, 101, "F-stage1", checks=False, steps=89),), "steps without checks"),
    ((RUN.Sb5Run("R-T-s1-101", 1, 202, "F-stage1", checks=False, steps=90),), "steps without checks"),
    ((RUN.Sb5Run("x", 2, 101, "F-seq.stage2", start="y"),), "cannot start"),
    ((RUN.Sb5Run("a", 1, 202, "F-stage1"), RUN.Sb5Run("b", 2, 101, "F-seq.stage2", start="a")), "cannot start"),
    ((RUN.Sb5Run("a", 1, 101, "F-seq.stage2"),), "is not the plan's"),
    ((RUN.Sb5Run("a", 1, 101, "F-stage1", steps=5),), "trains to its stop"),
    ((RUN.Sb5Run("a", 1, 101, "F-stage1"), RUN.Sb5Run("a", 1, 202, "F-stage1")), "repeat")])
def test_plan_refusals(contract, bad, match):
    with pytest.raises(Exception, match=match):
        RUN.check_plan(contract, bad)


# ------------------------------------------------------------------------------------------------ designs

def replay(contract, number, s_max, a0, value):
    """E2B's CheckSchedule driven by the designed target values: (switch, s*, outcome, last step)."""
    sched = T.CheckSchedule(contract.checks, number, s_max, a0)
    for q in range(1, s_max + 1):
        k = sched.kind(q)
        if k is not None:
            sched.record(q, k, value(q))
        sched.after_step(q)
        if sched.stopped:
            return sched.switch_step, sched.s_star, sched.outcome, q
    raise AssertionError("not stopped")


def target_of(r):
    return "batch1" if r.number == 1 else "batch2"


def test_smoke_design_paths(contract):
    """SMOKE_PATHS: run 1 has no checks (Acq2 1/10 = the a_0 of runs 2 and 5); run 3's end Acq2 1/4 = run 4's a_0."""
    d = RUN.SMOKE_DESIGN
    designed = RUN.designer_of(d)
    assert designed("R-T-s1-101", 90, "batch1") == F(81, 100) and designed("R-T-s1-101", 90, "batch2") == F(1, 10)
    a0 = {"R-T-s2-101": F(1, 10), "R-T-s1-202": RUN.SMOKE_A0, "R-T-s2-202": F(1, 4), "R-T-rep4-s2-101": F(1, 10)}
    got = {}
    for r in RUN.RUNS[1:]:
        st = contract.stages[r.stage_key]
        got[r.name] = replay(contract, r.number, st.s_max, a0[r.name], lambda q, r=r: designed(r.name, q, target_of(r)))
    assert got == {"R-T-s2-101": (6, 15, T.REACHED, 15), "R-T-s1-202": (12, 18, T.REACHED, 18),
                   "R-T-s2-202": (0, 6, T.REACHED, 6), "R-T-rep4-s2-101": (None, None, T.COARSE_JUMP, 12)}
    assert designed("R-T-s1-202", 18, "batch2") == F(1, 4)


@pytest.mark.parametrize("scenario", sorted(EST.SIM_COSTS))
def test_sim_design_gives_the_rows(contract, scenario):
    rows = EST.sim_rows(scenario)
    d = RUN.designer_of(RUN.sim_design(rows))
    for r in RUN.RUNS[1:]:
        st = contract.stages[r.stage_key]
        a0 = F(30, 100) if r.number == 1 else d(r.start, 0, "batch2")
        sw, ss, outcome, last = replay(contract, r.number, st.s_max, a0, lambda q, r=r: d(r.name, q, target_of(r)))
        assert (sw, ss, outcome) == (rows[r.name][0], rows[r.name][1], T.REACHED), r.name
    assert d("R-T-s1-101", 90, "batch2") == F(1, 10) and d("R-T-s1-202", 160, "batch2") == F(1, 10)


# ------------------------------------------------------------------------------------------------ time rules

class FakeClock:
    def __init__(self):
        self.t = 0.0

    def now(self):
        return self.t


def test_first_estimates_cover_every_kind():
    kinds = {"load", "verify_n", "restore", "snapshot", "step_R-T", "check_coarse", "check_fine", "check_other",
             "check_end", "evaluation", "d2prime"}
    assert set(LM.SB5_FIRST_ESTIMATE) == kinds
    for sc in EST.SIM_COSTS.values():
        assert set(sc) == kinds
    for name in EST.SIM_COSTS:
        assert {k for ops in EST.sim_ops(name).values() for k, *_ in ops} == kinds


def test_guard_rules_with_sb5_estimates():
    c = FakeClock()
    g = LM.Guard(LM.SB5_FIRST_ESTIMATE, "SB5", now=c.now, watchdog=False)
    g.start()
    c.t = LM.HARD_SECONDS - LM.SB5_FIRST_ESTIMATE["evaluation"] + 1.0
    with pytest.raises(LM.TimeLimit, match="not started"):
        g.may_start("evaluation", "x")
    g.observe("evaluation", 110.0)
    assert g.estimate("evaluation") == 165.0
    c.t = LM.HARD_SECONDS - 166.0
    g.may_start("evaluation", "x")
    c.t = LM.SOFT_SECONDS
    assert not g.may_start_run()


def _ctx(guard):
    return SimpleNamespace(guard=guard, log=lambda m: None, write=None)


def test_run_all_cut_not_run_and_dependencies():
    c = FakeClock()
    g = LM.Guard(LM.SB5_FIRST_ESTIMATE, "SB5", now=c.now, watchdog=False)
    g.start()
    seen = []

    def stage(ctx, r, out, start=None):
        seen.append((r.name, None if start is None else start["run"]))
        c.t += 600.0
        if r.name == "R-T-s1-202":
            out["status"] = TR.CUT
            raise LM.TimeLimit("test")
        out["status"] = TR.DONE
        return {"run": r.name} if r.number == 1 else None
    runs = []
    end = TR.run_all(_ctx(g), runs, runs=RUN.RUNS, stage=stage)
    assert seen == [("R-T-s1-101", None), ("R-T-s2-101", "R-T-s1-101"), ("R-T-s1-202", None)]
    assert [x["status"] for x in runs] == [TR.DONE, TR.DONE, TR.CUT, TR.NOT_RUN, TR.NOT_RUN]
    assert "time limit during R-T-s1-202" in end
    # run 1 without a snapshot: runs 2 and 5 are NOT_RUN, runs 3 and 4 run
    c.t = 0.0
    g2 = LM.Guard(LM.SB5_FIRST_ESTIMATE, "SB5", now=c.now, watchdog=False)
    g2.start()
    seen.clear()

    def stage2(ctx, r, out, start=None):
        seen.append(r.name)
        out["status"] = TR.ERROR if r.name == "R-T-s1-101" else TR.DONE
        return {"run": r.name} if r.number == 1 and r.name != "R-T-s1-101" else None
    runs2 = []
    assert TR.run_all(_ctx(g2), runs2, runs=RUN.RUNS, stage=stage2) == "complete: 5 runs"
    assert seen == ["R-T-s1-101", "R-T-s1-202", "R-T-s2-202"]
    st = {x["run"]: x for x in runs2}
    assert st["R-T-s2-101"]["status"] == st["R-T-rep4-s2-101"]["status"] == TR.NOT_RUN
    assert "no stop model" in st["R-T-rep4-s2-101"]["end"]
    # the 55-minute rule
    c.t = 0.0
    g3 = LM.Guard(LM.SB5_FIRST_ESTIMATE, "SB5", now=c.now, watchdog=False)
    g3.start()

    def stage3(ctx, r, out, start=None):
        c.t += 1700.0
        out["status"] = TR.DONE
        return {"run": r.name} if r.number == 1 else None
    runs3 = []
    end3 = TR.run_all(_ctx(g3), runs3, runs=RUN.RUNS, stage=stage3)
    assert [x["status"] for x in runs3] == [TR.DONE, TR.DONE] + [TR.NOT_RUN] * 3 and "no new run" in end3


@pytest.mark.parametrize("scenario", sorted(EST.SIM_COSTS))
def test_sim_scenarios_replayed(scenario):
    rows, end = EST.simulate(EST.sim_ops(scenario))
    assert {r["model"]: r["status"] for r in rows} == EST.SIM_EXPECT[scenario]
    assert end <= LM.HARD_SECONDS


@pytest.mark.parametrize("scenario", sorted(EST.SIM_COSTS))
def test_sim_smoke_outputs_when_present(scenario):
    p = RUN.SIM_DIR / scenario / RUN.RESULT_JSON
    if not p.exists():
        pytest.skip("no simulated-clock smoke output")
    res = json.loads(p.read_text(encoding="utf-8"))
    assert res["label"] == SD.SANDBOX_LABEL and res["exit_code"] == 0
    assert {r["run"]: r["status"] for r in res["runs"]} == EST.SIM_EXPECT[scenario] == res["sim_expected"]
    rows, end = EST.simulate(EST.sim_ops(scenario))
    assert res["gpu_seconds"] == pytest.approx(end)
    rows = {r["model"]: r for r in rows}
    for r in res["runs"]:
        assert r.get("gpu_seconds_end", 0.0) == pytest.approx(rows[r["run"]]["end_clock"]) or r["status"] == "NOT_RUN"
        if r["status"] == "CUT":
            assert r["end"].startswith("time limit")
        if r["status"] == "DONE" and r["checks_on"]:
            assert (r["switch_step"], r["s_star"]) == tuple(EST.sim_rows(scenario)[r["run"]])
    assert res["test_guard_refused"] == []


def test_stage2_from_a0_at_or_above_080_trains_zero_steps(contract):
    g = LM.Guard(LM.SB5_FIRST_ESTIMATE, "SB5", watchdog=False)
    g.start()
    ctx = SimpleNamespace(contract=contract, device="cpu", guard=g, memory=LM.Memory("cpu"), a0_designed=None)
    start = {"state": {}, "run": "R-T-s1-202", "step": 11, "end_check": {"acq1": F(4, 5), "acq2": F(4, 5)},
             "evaluation": {"step": 11, "summary": {}}, "d2prime": {"acc": F(1, 2)}}
    out = {}
    assert RUN.run_stage(ctx, RUN.RUNS[3], out, start=start) is None
    assert (out["status"], out["outcome"], out["steps_run"], out["s_star"]) == (TR.DONE, TR.ZERO_STEPS, 0, 0)
    assert out["start"]["a0"] == F(4, 5) and "R-T-s1-202" in out["evaluation"]["note"]
    assert out["d2prime"]["acc"] == F(1, 2) and out["end_check"]["acq1"] == F(4, 5)
    start1 = dict(start, run="R-T-s1-101", evaluation=None, d2prime=None)
    out1 = {}
    RUN.run_stage(ctx, RUN.RUNS[4], out1, start=start1)
    assert out1["outcome"] == TR.ZERO_STEPS and out1["evaluation"] is None and out1["d2prime"] is None


# ------------------------------------------------------------------------------------------------ SB4's result

def _items(n=6):
    return [{"item": i} for i in range(n)]


def test_from_sb4(tmp_path):
    m, rec, sb4 = RUN.from_sb4(tmp_path / "none.json", True, _items())
    assert m is None and rec["status"].startswith("absent") and sb4["status"] == "absent"
    src = RUN.SB4_RESULT[True]
    m, rec, sb4 = RUN.from_sb4(src, False, _items())
    assert m is None and rec["status"].startswith("REFUSED: a smoke result in the A100 run")
    r = json.loads(src.read_text(encoding="utf-8"))
    m, rec, sb4 = RUN.from_sb4(src, True, _items())
    assert (m.number, m.name) == (2, "chat-first") and m is EV.BY_NAME["chat-first"]
    assert sb4["n"]["d2prime_acc"] == r["models"][0]["d2prime"]["acc"] and sb4["n"]["same_items"]
    assert sb4["rt"]["steps"] == 90 and sb4["rt"]["seed"] == 101
    m, rec, sb4 = RUN.from_sb4(src, True, _items(5))
    assert m is not None and sb4["n"]["d2prime_acc"] is None and "no D2' damage" in sb4["n"]["note"]
    r["a2"]["selected"] = None
    p = tmp_path / "sb4_result.json"
    p.write_text(json.dumps(r), encoding="utf-8")
    m, rec, sb4 = RUN.from_sb4(p, True, _items())
    assert m is None and "selected no D2'" in rec["status"] and sb4["n"]["d2prime_acc"] is not None


# ------------------------------------------------------------------------------------------------ analysis

def test_retention_by_hand():
    c = F(11, 48)
    r = AN.retention(F(13, 24), F(4, 5), c)
    assert r["rho"] == (F(13, 24) - c) / (F(4, 5) - c) and r["drop"] == F(4, 5) - F(13, 24)
    assert AN.retention(F(1, 2), F(1, 5), F(1, 5))["rho"] == MT.UNDEFINED
    assert AN.retention(None, F(4, 5), c)["rho"] is None


def test_baseline_rows_from_the_e2b_records():
    n = {"acq1": F(11, 48)}
    rows = {r["run"]: r for r in AN.baseline_rows(n)}
    assert set(rows) == {"F-seq-101", "F-rep4-101", "A-seq-101", "F-seq-202", "F-rep4-202", "A-seq-202"}
    f = rows["F-seq-101"]
    assert (f["stage1"], f["stage1_acq1"], f["R"], f["s_star"], f["switch_step"]) == (
        "F-stage1-101", F(4, 5), F(13, 24), 49, 30)
    assert f["rho"] == (F(13, 24) - F(11, 48)) / (F(4, 5) - F(11, 48))
    a = rows["A-seq-202"]
    assert (a["stage1"], a["stage1_acq1"], a["R"], a["s_star"]) == ("A-stage1-202", F(41, 48), F(73, 120), 40)
    for name in AN.STAGE1_BASELINES + tuple(n for s in AN.BASELINES.values() for n in s):
        b = AN.e2b_run(name)
        assert b["full_minus_check"] == {"acq1": "0", "acq2": "0"}
        assert b["end_check"]["acq1"] == b["values"]["acq1"] and b["end_check"]["acq2"] == b["values"]["acq2"]


def test_n_formal_and_sb3_reference():
    units, acq1, sha, src = AN.n_formal()
    assert acq1 == F(11, 48) and set(units) == {"d1", "d2"} and sha[:12] in src
    s3 = AN.sb3_run("R-T-s1")
    assert (s3["seed"], s3["s_star"], s3["end_check"]) == (101, 90, {"acq1": F(49, 60), "acq2": F(1, 80)})


def test_reproducibility_compares_run1_with_sb3_and_sb4():
    res = {"smoke": None, "sb4": {"source": "x", "rt": {"steps": 90, "values": {"acq1": "49/60", "acq2": "1/80"}}}}
    rows = [{"run": "R-T-s1-101", "steps": 90, "end_check": {"acq1": F(49, 60), "acq2": F(1, 80)}}]
    rp = AN.reproducibility(res, rows)
    assert rp["all_equal"] and rp["sb3"]["values"]["acq1"]["equal"] and rp["sb4"]["values"]["acq2"]["equal"]
    rows[0]["end_check"]["acq2"] = F(1, 60)
    assert not AN.reproducibility(res, rows)["all_equal"]
    assert AN.reproducibility({"smoke": "x"}, rows)["compared"] is False


def test_analysis_recomputed_from_the_smoke_output(capsys):
    p = RUN.SMOKE_DIR / RUN.RESULT_JSON
    if not p.exists():
        pytest.skip("no smoke output")
    assert AN.main([str(p)]) == 0
    assert "RESULT: PASS" in capsys.readouterr().out


def test_analysis_script_runs_as_run_on_a100_calls_it():
    """sb5_analysis.py as RUN_ON_A100.md section 4 runs it: a new interpreter, from the repository root, without
    PYTHONPATH (the in-process test above imports it after run_sb5, which puts sb4/ on sys.path; the script alone must
    too)."""
    import subprocess
    p = RUN.SMOKE_DIR / RUN.RESULT_JSON
    if not p.exists():
        pytest.skip("no smoke output")
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    out = subprocess.run([sys.executable, "metrix/sandbox/sb5/sb5_analysis.py", str(p.relative_to(SD.REPO_ROOT))],
                         cwd=SD.REPO_ROOT, env=env, capture_output=True, text=True, timeout=600)
    assert out.returncode == 0, out.stderr[-2000:]
    assert out.stdout.splitlines()[-1] == "RESULT: PASS"


def test_smoke_output_when_present():
    p = RUN.SMOKE_DIR / RUN.RESULT_JSON
    if not p.exists():
        pytest.skip("no smoke output")
    res = json.loads(p.read_text(encoding="utf-8"))
    assert res["label"] == SD.SANDBOX_LABEL and res["exit_code"] == 0 and res["end_reason"] == "complete: 5 runs"
    runs = {r["run"]: r for r in res["runs"]}
    assert [r["run"] for r in res["runs"]] == list(EST.ORDER)
    assert {k: (r["status"], r["outcome"], r["s_star"], r["stop_step"], r["switch_step"]) for k, r in runs.items()} == {
        "R-T-s1-101": ("DONE", "STEPS_DONE", None, 90, None), "R-T-s2-101": ("DONE", "REACHED", 15, 15, 6),
        "R-T-s1-202": ("DONE", "REACHED", 18, 18, 12), "R-T-s2-202": ("DONE", "REACHED", 6, 6, 0),
        "R-T-rep4-s2-101": ("DONE", "COARSE_JUMP", None, 12, None)}
    r1 = runs["R-T-s1-101"]
    assert r1["checks"] == [] and r1["evaluation"] is None and r1["d2prime"] is None and r1["steps_run"] == 90
    assert r1["end_check"]["acq2"] == "1/10" and r1["start"]["a0"] is None
    for name, up in (("R-T-s2-101", "R-T-s1-101"), ("R-T-rep4-s2-101", "R-T-s1-101"), ("R-T-s2-202", "R-T-s1-202")):
        r = runs[name]
        assert r["start"]["from"] == up and r["start"]["a0"] == runs[up]["end_check"]["acq2"]
        assert r["start"]["state_sha256"] == runs[up]["snapshot"]["state_sha256"]
    for name in EST.ORDER[1:]:
        d = runs[name]["d2prime"]
        assert (d["number"], d["name"]) == (2, "chat-first") and len(d["rows"]) == len(runs[name]["evaluation"][
            "units"]["d2"])
        assert runs[name]["evaluation"]["step"] == runs[name]["stop_step"]
    assert res["d2prime"]["status"] == "selected" and res["sb4"]["n"]["same_items"]
    assert res["test_guard_refused"] == []
    assert (RUN.SMOKE_DIR / RUN.SUMMARY_MD).read_text(encoding="utf-8").startswith(SD.SANDBOX_LABEL)


@pytest.mark.skipif(not INPUTS, reason="SB5_INPUTS not set")
def test_inputs_have_no_weights():
    """The CPU inputs hold the model config only (no weight file is read or present)."""
    mdir = Path(INPUTS) / "qwen_model"
    assert (mdir / "config.json").exists()
    assert not any((mdir / n).exists() for n in ("model.safetensors", "model-00001-of-00002.safetensors"))


# ------------------------------------------------------------------------------------------------ a run on the CPU

@pytest.fixture(scope="module")
def smoke_ctx(fz, contract):
    """run_sb5.main's smoke context (random smoke model, synthetic data, the designed check values), with a Guard
    whose first estimate for D2' is beyond 60 minutes (every other kind: 1 s)."""
    if not INPUTS:
        pytest.skip("SB5_INPUTS not set")
    import sb3_data as SD3
    from metrix_e2b import compute as CP
    from metrix_e2b import data as D
    from metrix_e2b import evaluate as E
    from metrix_e2b import mode as M
    from metrix_e2b import models as MD
    from metrix_e2b import pipeline as P
    CP.set_determinism(contract)
    tr, ev = contract.v1b.training, contract.v1b.evaluation
    mode = M.smoke_mode(RUN.SMOKE_EVAL_UNITS)
    tok = SD3.load_tokenizer(fz, INPUTS)
    rows, batches, _ = SD3.synthetic_data(fz, tok, tr.anchor_n_docs)
    eval_rows = E.smoke_subset(rows, mode, ev)
    keep = {f["fact_id"] for f in eval_rows["facts.jsonl"]}
    eval_batches = {k: [f for f in v if f in keep] for k, v in batches.items()}
    seqs = T.encode_batches(tok, {k: D.batch_rows(rows["train_F.jsonl"], v) for k, v in batches.items()},
                            tr.endoftext_id)
    cfg, _ = MD.smoke_config(fz, INPUTS)
    n_model = MD.smoke_model(cfg, "cpu")
    n_ev = E.evaluate_model(n_model, tok, rows, fz.v1b.templates, ev, mode, "cpu", parts=P.EVAL_PARTS)
    first = {k: 1.0 for k in LM.SB5_FIRST_ESTIMATE}
    first["d2prime"] = 10.0 * LM.HARD_SECONDS
    guard = LM.Guard(first, "SB5", watchdog=False)
    guard.start()
    d2_items = eval_rows["d2_dev.jsonl"]
    method, _, _ = RUN.from_sb4(RUN.SB4_RESULT[True], True, d2_items)
    return RUN.Context(contract=contract, mode=mode, tok=tok, rows=rows, templates=fz.v1b.templates,
                       facts=eval_rows["facts.jsonl"], eval_batches=eval_batches, seqs=seqs,
                       anchors=[x["ids"] for x in rows["anchor_text.jsonl"]], qa={}, device="cpu", guard=guard,
                       memory=LM.Memory("cpu"), load_base=lambda: MD.smoke_model(cfg, "cpu"),
                       n_eval={"d1": n_ev["d1"], "d2": n_ev["d2"]}, n_acq1=F(1, 5), n_source="test",
                       n_sha=T.state_sha256(n_model), designer=RUN.designer_of(RUN.SMOKE_DESIGN),
                       a0_designed=RUN.SMOKE_A0, verify_snapshots=True, log=lambda m: None, d2prime=method,
                       d2_items=d2_items, dp=EV.d2_params(fz), ev=ev)


def test_a_run_cut_at_its_d2prime_keeps_its_evaluation(smoke_ctx):
    """R-T-s1-202 on its designed path (s* 18); its D2' is refused by the time rule: CUT, no snapshot, the
    finished evaluation kept (with its note), the steps and the schedule kept."""
    assert smoke_ctx.d2prime is not None
    out = {}
    with pytest.raises(LM.TimeLimit, match="d2prime"):
        RUN.run_stage(smoke_ctx, RUN.RUNS[2], out)
    assert out["status"] == TR.CUT and out["end"].startswith("time limit") and "D2'" in out["end"]
    assert (out["steps_run"], out["s_star"], out["switch_step"], out["outcome"]) == (18, 18, 12, T.REACHED)
    ev = out["evaluation"]
    assert ev["step"] == 18 and ev["note"].startswith("kept: the evaluation finished") and "acq1" in ev["summary"]
    assert out["d2prime"] is None and out["snapshot"] is None and "evaluation" in out["seconds"]


def test_run_on_a100_lists_the_records_read_with_their_hashes():
    import hashlib
    text = (HERE / "RUN_ON_A100.md").read_text(encoding="utf-8")
    assert text.startswith(SD.SANDBOX_LABEL)
    table = dict(re.findall(r"^\| `(metrix/[^`]+\.json)` \|[^|]*\| `([0-9a-f]{64})` \|$", text, flags=re.M))
    assert sorted(table) == sorted(AN.rel(p) for p in AN.records()) and len(table) == 12
    for path, sha in table.items():
        assert hashlib.sha256((SD.REPO_ROOT / path).read_bytes()).hexdigest() == sha, path
    assert 'git config user.name "leotree2020"' in (HERE.parent / "sb4" / "RUN_ON_A100.md").read_text(
        encoding="utf-8")
    for bad in ("<", "TODO", "XXX"):
        for block in re.findall(r"```bash\n(.*?)```", text, flags=re.S):
            assert bad not in block.replace("<<'EOF'", "").replace("2>&1", ""), (bad, block[:60])


def test_summary_renders_from_the_json_also_as_an_a100_result():
    """The summary from the smoke JSON (exact values as 'p/q' strings) equals the written one; relabelled as an A100
    result (N = E2B's record; SB4's R-T and run 1 at step 90 set to SB3 R-T-s1's values) it renders the SB3 row and
    the reproducibility comparison."""
    p = RUN.SMOKE_DIR / RUN.RESULT_JSON
    if not p.exists():
        pytest.skip("no smoke output")
    res = json.loads(p.read_text(encoding="utf-8"))
    assert AN.summary_md(res, AN.analyze(res), res["smoke"]) == (RUN.SMOKE_DIR / RUN.SUMMARY_MD).read_text(
        encoding="utf-8")
    units, acq1, sha, src = AN.n_formal()
    res.update(smoke=None, n={"acq1": str(acq1), "state_sha256": sha, "source": src})
    s3 = AN.sb3_run("R-T-s1")
    res["sb4"]["rt"]["values"] = {k: str(v) if isinstance(v, Fraction) else v for k, v in s3["values"].items()}
    r1 = next(r for r in res["runs"] if r["run"] == "R-T-s1-101")
    r1["end_check"].update(acq1="49/60", acq2="1/80")
    an = AN.analyze(res)
    assert an["reproducibility"]["all_equal"] and [r["model"] for r in an["stage1"]][5:7] == ["SB3 R-T-s1", "SB4 R-T"]
    md = AN.summary_md(res, an, None)
    assert "# SB5 结果摘要（A100）" in md and "- 全部相等：是" in md and "| SB3 R-T-s1 |" in md
