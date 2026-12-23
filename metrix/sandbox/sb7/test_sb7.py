"""SANDBOX：不是证据

Tests of SB7 (CPU only; no model weights). From the repository root:
  python -m pytest -v -p no:cacheprovider metrix/sandbox/sb7/test_sb7.py
(the smoke-output tests read metrix/sandbox/sb6/smoke/ and metrix/sandbox/sb7/smoke*/ when present).

OWNER_MESSAGE.md part E for SB7:
- the verdict rules of part D on artificial values: DIET_PASS (also with one seed's stage 1 COARSE_JUMP:
  OWNER_MESSAGE_PATCH.md item 1); every class of DIET_FAIL (stage 1 NEVER, stage-2
  Acq2 or Acq1 below 0.75, each damage item over its threshold in the mean or in one seed over 2 x, at either stage);
  INVALID (a model missing: cut, NOT_RUN, materials' sha256 different, replay different); a failure with something
  missing is DIET_FAIL; the boundaries (equal to the threshold is satisfied);
- the thresholds of D3 recomputed from sb4_result.json; N's reference values against the message's;
- SB7's checks of SB6's record: refusals (missing, a smoke file in the A100 run and the reverse, outside the
  repository, the plan of the materials different); the materials (OWNER_MESSAGE_PATCH.md item 2): SB6's file
  present and equal (read, source recorded), present and different (the run stops, later units NOT_RUN, the verdict
  INVALID), absent (regenerated, compared; different: the same stop); the stage-1 model (item 3): SB6's file present
  (its sha256 and the loaded state_sha256 checked, then the scoring; any different: the seed stops,
  CHECKPOINT_MISMATCH) or absent (the replay, compared fact by fact; different: REPLAY_MISMATCH); a seed whose SB6
  stage 1 did not finish (NOT_RUN), a_0 >= 4/5 (0 steps), the stage-2 rule handed to the training (load then stage 2
  = replay then stage 2: test_sb6.py);
- the smoke designs, the smoke outputs when present, the analysis recomputed by the script, the RUN_ON_A100.md
  commands.
"""
import copy
import hashlib
import json
import os
import re
import subprocess
import sys
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import run_sb7 as RUN                           # noqa: E402  (installs SB4's TEST guard in this process)
import run_sb6 as R6                            # noqa: E402
import sb7_analysis as AN                       # noqa: E402
import sb6_data as SDD                          # noqa: E402
import sb6_estimate as EST                      # noqa: E402
import sb6_train as DT                          # noqa: E402
import sb4_limits as LM                         # noqa: E402
from metrix_e2b import contract_e2 as CE        # noqa: E402
from metrix_e2b import frozen_e2 as FE          # noqa: E402
from metrix_e2b import train as T               # noqa: E402

SD = SDD.SD
F = Fraction
SD.install_test_guard()


@pytest.fixture(scope="module")
def contract():
    return CE.load(FE.load(SD.REPO_ROOT))


def test_plan(contract):
    assert RUN.check_plan(contract)
    assert RUN.UNITS == EST.ORDER["sb7"] == ("materials", "DIET-101", "DIET-202")


# ------------------------------------------------------------------------------------------------ the verdict

GOOD = {"acq1": F(4, 5), "acq2": F(4, 5), "d1_diff": 0.01, "d2prime_drop": F(1, 100), "gsm8k_drop": F(1, 100),
        "ifeval_loose_drop": F(1, 100)}


def _values(**changes):
    """{(stage, seed): values}; changes: key 'stage_seed_name' -> value (None: the model missing)."""
    v = {(st, s): dict(GOOD) for st in ("stage1", "stage2") for s in AN.SEEDS}
    for k, x in changes.items():
        st, s, name = k.split("_", 2)
        if name == "model":
            v[(st, int(s))] = None
        else:
            v[(st, int(s))][name] = x
    return v


REACHED = {101: "REACHED", 202: "REACHED"}


def test_verdict_pass():
    v = AN.verdict(_values(), REACHED)
    assert v["word"] == AN.PASS and v["failed"] == v["missing"] == 0 and v["listed"] == []
    assert len(v["items"]) == 6 + 2 * 4 * 3


def test_verdict_boundaries_are_satisfied():
    ch = {}
    for st in ("stage1", "stage2"):
        for s in AN.SEEDS:
            ch.update({"%s_%d_d1_diff" % (st, s): 0.0555, "%s_%d_d2prime_drop" % (st, s): F(3, 100),
                       "%s_%d_gsm8k_drop" % (st, s): F(5, 100), "%s_%d_ifeval_loose_drop" % (st, s): F(6, 100)})
    for s in AN.SEEDS:
        ch.update({"stage2_%d_acq1" % s: F(3, 4), "stage2_%d_acq2" % s: F(3, 4)})
    assert AN.verdict(_values(**ch), REACHED)["word"] == AN.PASS
    # mean at the threshold with one seed at exactly 2 x: satisfied; just over 2 x: not
    v = AN.verdict(_values(stage1_101_gsm8k_drop=F(10, 100), stage1_202_gsm8k_drop=F(0)), REACHED)
    assert v["word"] == AN.PASS
    v = AN.verdict(_values(stage1_101_gsm8k_drop=F(101, 1000), stage1_202_gsm8k_drop=F(-1, 1000)), REACHED)
    assert v["word"] == AN.FAIL and v["failed"] == 1 and "种子 101 ≤ 2 × 阈值" in v["listed"][0]


def test_verdict_coarse_jump_counts_as_learned():
    """OWNER_MESSAGE_PATCH.md item 1: one seed COARSE_JUMP, everything else satisfied -> DIET_PASS; the row's text."""
    for outcomes in ({101: "COARSE_JUMP", 202: "REACHED"}, {101: "REACHED", 202: "COARSE_JUMP"},
                     {101: "COARSE_JUMP", 202: "COARSE_JUMP"}):
        v = AN.verdict(_values(), outcomes)
        assert v["word"] == AN.PASS and v["failed"] == v["missing"] == 0, outcomes
    row = AN.verdict(_values(), {101: "COARSE_JUMP", 202: "REACHED"})["items"][0]
    assert row["item"] == "种子 101：阶段 1 的结果为 REACHED 或 COARSE_JUMP" and row["satisfied"] is True
    assert row["threshold"] == "REACHED 或 COARSE_JUMP" and row["value"] == "COARSE_JUMP"


def test_verdict_never_fails():
    """OWNER_MESSAGE_PATCH.md item 1: one seed NEVER (everything else satisfied) -> DIET_FAIL."""
    for seed in AN.SEEDS:
        outcomes = {101: "REACHED", 202: "REACHED"}
        outcomes[seed] = "NEVER"
        v = AN.verdict(_values(), outcomes)
        assert v["word"] == AN.FAIL and v["failed"] == 1 and v["missing"] == 0
        assert v["listed"] == ["种子 %d：阶段 1 的结果为 REACHED 或 COARSE_JUMP = NEVER" % seed]


@pytest.mark.parametrize("changes,outcomes,expect", [
    ({}, {101: "REACHED", 202: "NEVER"}, "种子 202：阶段 1 的结果为 REACHED 或 COARSE_JUMP = NEVER"),
    ({"stage2_101_acq2": F(74, 100)}, REACHED, "种子 101：阶段 2 终点全量评测 Acq2 ≥ 0.75 = 37/50"),
    ({"stage2_202_acq1": F(1, 2)}, REACHED, "种子 202：阶段 2 终点全量评测 Acq1 ≥ 0.75 = 1/2"),
    ({"stage1_101_d1_diff": 0.06, "stage1_202_d1_diff": 0.06}, REACHED, "阶段 1 终点（SB6）：D1-diff（ΔNLL） 两种子平均"),
    ({"stage2_101_d1_diff": 0.12, "stage2_202_d1_diff": -0.02}, REACHED, "阶段 2 终点（SB7）：D1-diff（ΔNLL） 种子 101"),
    ({"stage1_101_d2prime_drop": F(4, 100), "stage1_202_d2prime_drop": F(4, 100)}, REACHED,
     "阶段 1 终点（SB6）：D2' 下降 两种子平均"),
    ({"stage2_202_d2prime_drop": F(7, 100), "stage2_101_d2prime_drop": F(-2, 100)}, REACHED,
     "阶段 2 终点（SB7）：D2' 下降 种子 202"),
    ({"stage1_101_gsm8k_drop": F(6, 100), "stage1_202_gsm8k_drop": F(6, 100)}, REACHED,
     "阶段 1 终点（SB6）：GSM8K 下降 两种子平均"),
    ({"stage2_101_gsm8k_drop": F(11, 100), "stage2_202_gsm8k_drop": F(-2, 100)}, REACHED,
     "阶段 2 终点（SB7）：GSM8K 下降 种子 101"),
    ({"stage2_101_ifeval_loose_drop": F(7, 100), "stage2_202_ifeval_loose_drop": F(7, 100)}, REACHED,
     "阶段 2 终点（SB7）：IFEval loose 下降 两种子平均"),
    ({"stage1_202_ifeval_loose_drop": F(13, 100), "stage1_101_ifeval_loose_drop": F(-2, 100)}, REACHED,
     "阶段 1 终点（SB6）：IFEval loose 下降 种子 202"),
])
def test_verdict_each_fail_class(changes, outcomes, expect):
    v = AN.verdict(_values(**changes), outcomes)
    assert v["word"] == AN.FAIL and v["missing"] == 0
    assert len(v["listed"]) == v["failed"] == 1 and v["listed"][0].startswith(expect), v["listed"]


@pytest.mark.parametrize("changes,outcomes,n_missing", [
    ({"stage2_202_model": None}, REACHED, 2 + 4 * 2),
    ({"stage2_101_gsm8k_drop": None}, REACHED, 2),
    ({}, {101: "REACHED", 202: None}, 1),
    ({"stage1_101_model": None, "stage2_101_model": None}, {101: None, 202: "REACHED"}, 1 + 2 + 8 * 2),
])
def test_verdict_invalid(changes, outcomes, n_missing):
    why = {("stage2", 202): "SB7 DIET-202：NOT_RUN（材料哈希与 SB6 不符）"}
    v = AN.verdict(_values(**changes), outcomes, why)
    assert v["word"] == AN.INVALID and v["failed"] == 0 and v["missing"] == n_missing == len(v["listed"])


def test_a_failure_with_something_missing_is_fail():
    v = AN.verdict(_values(stage2_202_model=None, stage1_101_d1_diff=0.2), REACHED)
    assert v["word"] == AN.FAIL and v["failed"] == 2 and v["missing"] == 2 + 4 * 2
    assert len(v["missing_listed"]) == v["missing"]


def test_one_seed_over_twice_decides_fail_even_when_the_other_is_missing():
    v = AN.verdict(_values(stage1_202_model=None, stage1_101_gsm8k_drop=F(11, 100)), REACHED)
    assert v["word"] == AN.FAIL and v["failed"] == 1


# ------------------------------------------------------------------------------------------------ references

def test_thresholds_recomputed_from_sb4():
    th = AN.recompute_thresholds()
    got = {k: {m: p["threshold"] for m, p in it["per_model"].items()} for k, it in th["items"].items()}
    assert got == {"d2prime_drop": {"F": "0.02", "A": "0.03", "R-T": "0.03"},
                   "gsm8k_drop": {"F": "0.04", "A": "0.04", "R-T": "0.05"},
                   "ifeval_loose_drop": {"F": "0.07", "A": "0.06", "R-T": "0.06"}}
    assert {k: it["message"] for k, it in th["items"].items()} == {"d2prime_drop": "0.03", "gsm8k_drop": "0.05",
                                                                   "ifeval_loose_drop": "0.06"}
    assert all("R-T" in it["equal_to_message"] for it in th["items"].values()) and th["used"] == "message"
    assert {k: t for k, t, _ in AN.DAMAGE} == {"d1_diff": F("0.0555"), "d2prime_drop": F(3, 100),
                                               "gsm8k_drop": F(5, 100), "ifeval_loose_drop": F(6, 100)}


def test_n_reference_values_round_to_the_messages():
    for x, text in ((F(403, 700), "0.5757"), (F(169, 200), "0.845"), (F(99, 150), "0.660")):
        assert "%.*f" % (len(text.split(".")[1]), float(x)) == text
    assert AN.MESSAGE_N == R6.MESSAGE_N


# ------------------------------------------------------------------------------------------------ SB6's record

def _sb6_smoke():
    p = RUN.SB6_SMOKE
    if not p.exists():
        pytest.skip("no SB6 smoke output")
    return json.loads(p.read_text(encoding="utf-8"))


def test_read_sb6_refusals(tmp_path):
    rec = _sb6_smoke()
    plan = rec["for_sb7"]["materials_plan"]
    with pytest.raises(SystemExit, match="does not exist"):
        RUN.read_sb6(tmp_path / "none.json", True, plan, "cpu (smoke)")
    p = tmp_path / "sb6.json"
    p.write_text(json.dumps(rec), encoding="utf-8")
    assert RUN.read_sb6(p, True, plan, "cpu (smoke)")["record"]["for_sb7"] == rec["for_sb7"]
    with pytest.raises(SystemExit, match="is a smoke output"):
        RUN.read_sb6(p, False, plan, "NVIDIA A100 80GB PCIe")
    a100 = dict(rec, smoke=None, for_sb7=dict(rec["for_sb7"], smoke=None))
    p.write_text(json.dumps(a100), encoding="utf-8")
    with pytest.raises(SystemExit, match="is an A100 result"):
        RUN.read_sb6(p, True, plan, "cpu (smoke)")
    with pytest.raises(SystemExit, match="outside the repository"):
        RUN.read_sb6(p, False, plan, "NVIDIA A100 80GB PCIe")
    other = copy.deepcopy(plan)
    other["generation"]["max_new_tokens"] = 7
    p.write_text(json.dumps(rec), encoding="utf-8")
    with pytest.raises(SystemExit, match="differs from SB6's in generation"):
        RUN.read_sb6(p, True, other, "cpu (smoke)")
    code = dict(rec["code_sha256"])
    code["sb6/sb6_train.py"] = "0" * 64
    p.write_text(json.dumps(dict(rec, code_sha256=code)), encoding="utf-8")
    with pytest.raises(SystemExit, match="other code than this run's in sb6/sb6_train.py"):
        RUN.read_sb6(p, True, plan, "cpu (smoke)")
    p.write_text(json.dumps(dict(rec, label="x")), encoding="utf-8")
    with pytest.raises(SystemExit, match="not an SB6 result"):
        RUN.read_sb6(p, True, plan, "cpu (smoke)")


def test_committed_as_is(monkeypatch, tmp_path):
    assert RUN.committed_as_is("metrix/sandbox/sb7/OWNER_MESSAGE.md") == (True, None)
    (tmp_path / "x.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(RUN, "REPO", tmp_path)
    assert RUN.committed_as_is("x.json") == (False, "HEAD")


def test_replay_compare():
    want = {"step": 15, "acq1": F(4, 5), "acq2": F(1, 10), "acq1_measured": "3/10", "acq2_measured": "1/5",
            "scores": {"a": "1", "b": "0", "c": "1/2"}}
    got = {"step": 15, "acq1": F(3, 10), "acq2": F(1, 5), "scores": {"a": F(1), "b": F(0), "c": F(1, 2)}}
    assert RUN.replay_compare(got, want)["equal"]
    for bad in (dict(got, step=14), dict(got, acq2=F(1, 4)), dict(got, scores={"a": F(1), "b": F(1), "c": F(1, 2)}),
                dict(got, scores={"a": F(1), "b": F(0)})):
        c = RUN.replay_compare(bad, want)
        assert not c["equal"]
    assert RUN.replay_compare(dict(got, scores={"a": F(1), "b": F(1), "c": F(1, 2)}), want)["differing_facts"] == ["b"]


# ------------------------------------------------------------------------------------------------ the units

class FakeClock:
    def __init__(self):
        self.t = 0.0

    def now(self):
        return self.t


def _ctx(contract, seeds, tmp_path=None):
    c = FakeClock()
    g = LM.Guard(EST.FIRST_ESTIMATE, "SB7", now=c.now, watchdog=False)
    g.start()
    logs = []
    return SimpleNamespace(contract=contract, guard=g, memory=LM.Memory("cpu"), device="cpu", mode=None,
                           seqs={"batch1": [[1]] * 3}, review={"pools": {}, "orders": {}}, log=logs.append,
                           shared={"sb6": {"for_sb7": {"seeds": seeds, "materials": {
                               "status": "DONE", "sha256": "a" * 64, "pool_sha256": {}}}}},
                           materials={"path": (tmp_path or Path("/nonexistent")) / "m.json"}, write=None, logs=logs)


def _seed6(**kw):
    rec = {"name": "DIET-s1-101", "status": "DONE", "outcome": "REACHED", "stop_step": 15, "trained_to_stop": True,
           "end_check": {"step": 15, "acq1": "4/5", "acq2": "1/10", "scores": {"a": "1", "b": "0"}},
           "checkpoint": None}
    rec.update(kw)
    return rec


@pytest.fixture
def fakes(monkeypatch):
    calls = {"train": [], "measure": 0, "diet": []}

    class Model:
        def train(self):
            return self
    monkeypatch.setattr(R6, "load_n", lambda ctx, op, out: Model())

    def diet(model, seqs, spec, contract, mode, device, a0, on_event, **kw):
        calls["diet"].append((spec.steps, kw["checks"], spec.parts))
        return {"steps_run": spec.steps, "outcome": None, "log": []}
    monkeypatch.setattr(DT, "train_stage_diet", diet)
    state = {"rec": {"acq1": F(4, 5), "acq2": F(1, 10), "scores": {"a": F(1), "b": F(0)}}}
    monkeypatch.setattr(R6, "score_both", lambda ctx, spec, model, step, op, out, kind="check_end": dict(state["rec"]))

    def twc(ctx, spec, model, a0, rule, op, out, progress, log_key="log"):
        calls["train"].append((spec.parts, spec.steps, a0, rule.fine))
        out.update(outcome="REACHED", s_star=9, stop_step=9, switch_step=6, end_detail="REACHED",
                   end_check={"step": 9, "acq1": F(9, 10), "acq2": F(4, 5), "scores": {}})
    monkeypatch.setattr(R6, "train_with_checks", twc)

    def measure(ctx, model, out, op):
        calls["measure"] += 1
    monkeypatch.setattr(R6, "measure", measure)
    return calls, state


def test_unit_seed_paths(contract, fakes):
    calls, state = fakes
    # no model file of SB6: replay to 15 without checks, equal, stage 2 with a_0 = 1/10 and the rule every 3 steps
    for ck in (None, {"path": "/nonexistent/DIET-s1-101-step015.pt", "sha256": "a" * 64, "state_sha256": "b" * 64}):
        calls["diet"].clear()
        calls["train"].clear()
        calls["measure"] = 0
        ctx = _ctx(contract, {"101": _seed6(checkpoint=ck)})
        out = {"name": "DIET-101"}
        RUN.unit_seed(ctx, out, 101)
        assert out["status"] == "DONE" and out["stage1"]["source"] == RUN.REPLAY and out["stage1"]["compare"]["equal"]
        assert out["stage1"]["checkpoint"] is None and out["stage1"]["replay"]["steps"] == 15
        assert calls["diet"] == [(15, False, (("stage1", 8),))]
        assert calls["train"] == [((("stage2", 8), ("replay", 4)), 200, F(1, 10), 3)] and calls["measure"] == 1
    # the replay differs: REPLAY_MISMATCH, no stage 2, no measurement
    state["rec"] = {"acq1": F(4, 5), "acq2": F(1, 10), "scores": {"a": F(1), "b": F(1)}}
    out = {"name": "DIET-101"}
    RUN.unit_seed(_ctx(contract, {"101": _seed6()}), out, 101)
    assert out["status"] == RUN.REPLAY_MISMATCH and out["stage1"]["compare"]["differing_facts"] == ["b"]
    assert len(calls["train"]) == 1 and calls["measure"] == 1
    # a_0 >= 4/5: 0 steps, the replayed model measured
    state["rec"] = {"acq1": F(4, 5), "acq2": F(4, 5), "scores": {"a": F(1), "b": F(0)}}
    out = {"name": "DIET-101"}
    RUN.unit_seed(_ctx(contract, {"101": _seed6(end_check={"step": 15, "acq1": "4/5", "acq2": "4/5",
                                                           "scores": {"a": "1", "b": "0"}})}), out, 101)
    assert (out["status"], out["outcome"], out["stop_step"]) == ("DONE", "ZERO_STEPS", 0)
    assert len(calls["train"]) == 1 and calls["measure"] == 2
    # SB6's stage 1 did not finish: NOT_RUN
    for s6 in (_seed6(trained_to_stop=False, status="CUT"), _seed6(stop_step=None), {}):
        out = {"name": "DIET-101"}
        RUN.unit_seed(_ctx(contract, {"101": s6}), out, 101)
        assert out["status"] == "NOT_RUN" and "no stop step" in out["end"]


def test_unit_seed_from_sb6s_model_file(contract, fakes, monkeypatch, tmp_path):
    """OWNER_MESSAGE_PATCH.md item 3: SB6's model file exists: its sha256, then the load and its state_sha256, then
    the scoring, each against SB6's record; equal: stage 2 without any replay step; any different: the seed stops
    (CHECKPOINT_MISMATCH), nothing trained or measured."""
    calls, state = fakes
    f = tmp_path / "DIET-s1-101-step015.pt"
    f.write_bytes(b"model")
    seen = {"hash": 0, "load": 0}

    def file_sha(path):
        seen["hash"] += 1
        return seen.get("file_sha", "a" * 64)

    class Loaded:
        def train(self):
            return self

    def reload(path, load_base):
        seen["load"] += 1
        assert Path(path) == f and load_base is ctx.load_base
        return Loaded(), seen.get("state_sha", "b" * 64)
    monkeypatch.setattr(R6, "file_sha256", file_sha)
    monkeypatch.setattr(T, "reload_checkpoint", reload)
    ck = {"path": str(f), "sha256": "a" * 64, "state_sha256": "b" * 64, "bytes": 5, "step": 15}
    ctx = _ctx(contract, {"101": _seed6(checkpoint=ck)})
    ctx.load_base = object()
    out = {"name": "DIET-101"}
    RUN.unit_seed(ctx, out, 101)
    assert out["status"] == "DONE" and out["stage1"]["source"] == RUN.CHECKPOINT
    c = out["stage1"]["checkpoint"]
    assert c["sha256_equal"] and c["state_sha256_equal"] and c["bytes"] == 5 and out["stage1"]["replay"] is None
    assert calls["diet"] == [] and seen == {"hash": 1, "load": 1} and "load" not in out["seconds"]
    assert set(out["seconds"]) == {"hash_file", "reload"} and out["stage1"]["compare"]["equal"]      # score_both faked
    assert calls["train"] == [((("stage2", 8), ("replay", 4)), 200, F(1, 10), 3)] and calls["measure"] == 1
    assert out["start"]["from"] == "the stage-1 model (step 15; checkpoint)"
    # the file's sha256 differs: no load
    seen.update(hash=0, load=0, file_sha="c" * 64)
    ctx = _ctx(contract, {"101": _seed6(checkpoint=ck)})
    ctx.load_base = None
    out = {"name": "DIET-101"}
    RUN.unit_seed(ctx, out, 101)
    assert out["status"] == RUN.CHECKPOINT_MISMATCH and "the file's sha256" in out["end"]
    assert (seen["hash"], seen["load"]) == (1, 0) and not out["stage1"]["checkpoint"]["sha256_equal"]
    # the loaded state_sha256 differs
    seen.update(hash=0, load=0, file_sha="a" * 64, state_sha="d" * 64)
    out = {"name": "DIET-101"}
    RUN.unit_seed(ctx, out, 101)
    assert out["status"] == RUN.CHECKPOINT_MISMATCH and "the loaded state_sha256" in out["end"]
    assert (seen["hash"], seen["load"]) == (1, 1) and out["stage1"]["checkpoint"]["state_sha256_equal"] is False
    # both hashes equal, the scoring differs
    del seen["state_sha"]
    state["rec"] = {"acq1": F(4, 5), "acq2": F(1, 10), "scores": {"a": F(1), "b": F(1)}}
    out = {"name": "DIET-101"}
    RUN.unit_seed(ctx, out, 101)
    assert out["status"] == RUN.CHECKPOINT_MISMATCH and out["stage1"]["compare"]["differing_facts"] == ["b"]
    assert len(calls["train"]) == 1 and calls["measure"] == 1 and calls["diet"] == []


def _materials():
    items = lambda pool, n: [dict({"row": i} if pool == "math" else {"index": i, "category": "c"},   # noqa: E731
                                  user_text="u", prompt_ids=[5, 6, i], answer_ids=[8, i], answer_text="a", n_new=2,
                                  stopped=True, truncated=False) for i in range(n)]
    return SDD.build_materials(items("math", 3), items("instruction", 3), [{"doc": i, "ids": [1, 2, i]}
                                                                           for i in range(3)], {"s": 1}, {"g": 2})


def _materials_ctx(contract, tmp_path, sha, file):
    ctx = _ctx(contract, {"101": _seed6(), "202": _seed6(name="DIET-s1-202")}, tmp_path)
    ctx.review = None
    ctx.shared["sb6"]["for_sb7"]["materials"] = {"status": "DONE", "sha256": sha, "file": str(file),
                                                 "pool_sha256": {}}
    return ctx


def _run_three(ctx):
    units_out = []
    units = [("materials", RUN.unit_materials)] + [
        ("DIET-%d" % s, (lambda s_: lambda c, o: RUN.unit_seed(c, o, s_))(s)) for s in (101, 202)]
    return R6.run_units(ctx, units_out, units), units_out


def test_materials_from_sb6s_file(contract, monkeypatch, tmp_path):
    """OWNER_MESSAGE_PATCH.md item 2, case 1: SB6's file exists and its sha256 equals SB6's record: read (a timed
    operation), nothing regenerated, the source recorded, the review set from it."""
    data, sha, rec = _materials()
    f6 = tmp_path / "sb6_materials.json"
    f6.write_bytes(data)
    monkeypatch.setattr(R6, "make_materials", lambda *a: pytest.fail("regenerated although SB6's file exists"))
    ctx = _materials_ctx(contract, tmp_path, sha, f6)
    out = {"name": "materials"}
    RUN.unit_materials(ctx, out)
    assert out["status"] == "DONE" and out["source"] == RUN.FROM_FILE == AN.FROM_FILE
    assert out["sb6_file"] == {"path": str(f6), "exists": True} and out["sb6_materials"]["equal"]
    assert out["materials"]["file"] == str(f6) and out["materials"]["sha256"] == sha
    assert set(out["seconds"]) == {"read_materials"} and not (tmp_path / "m.json").exists()
    assert ctx.review["pools"] == SDD.review_pools(json.loads(json.dumps(rec)))


def test_materials_from_sb6s_file_different_stops_the_run(contract, monkeypatch, tmp_path):
    """Case 2: SB6's file exists, its sha256 differs from SB6's record: MATERIALS_MISMATCH, the run stops (later
    units NOT_RUN), no review, nothing regenerated."""
    data, sha, _ = _materials()
    f6 = tmp_path / "sb6_materials.json"
    f6.write_bytes(data)
    monkeypatch.setattr(R6, "make_materials", lambda *a: pytest.fail("regenerated although SB6's file exists"))
    ctx = _materials_ctx(contract, tmp_path, "b" * 64, f6)
    end, units_out = _run_three(ctx)
    assert end == "INVALID: the read materials have sha256 %s, SB6's %s" % (sha, "b" * 64)
    assert [u["status"] for u in units_out] == [RUN.MATERIALS_MISMATCH, "NOT_RUN", "NOT_RUN"]
    assert units_out[0]["source"] == RUN.FROM_FILE and units_out[0]["sb6_materials"]["equal"] is False
    assert ctx.review is None


def test_materials_regenerated_without_sb6s_file(contract, monkeypatch, tmp_path):
    """Case 3: SB6's file does not exist: regenerated into SB7's work directory and compared (equal: DONE, source
    regenerated; different: MATERIALS_MISMATCH and the run stops)."""
    data, sha, rec = _materials()
    made = []

    def make(ctx, out, op):
        made.append(1)
        return data, sha, rec
    monkeypatch.setattr(R6, "make_materials", make)
    ctx = _materials_ctx(contract, tmp_path, sha, tmp_path / "gone" / "sb6_materials.json")
    out = {"name": "materials"}
    RUN.unit_materials(ctx, out)
    assert out["status"] == "DONE" and out["source"] == RUN.REGENERATED and made == [1]
    assert out["sb6_file"]["exists"] is False and (tmp_path / "m.json").read_bytes() == data
    assert out["materials"]["file"] == str(tmp_path / "m.json") and ctx.review is not None
    (tmp_path / "m.json").unlink()
    ctx = _materials_ctx(contract, tmp_path, "b" * 64, tmp_path / "gone" / "sb6_materials.json")
    end, units_out = _run_three(ctx)
    assert end.startswith("INVALID: the regenerated materials have sha256 " + sha)
    assert [u["status"] for u in units_out] == [RUN.MATERIALS_MISMATCH, "NOT_RUN", "NOT_RUN"]
    assert units_out[0]["source"] == RUN.REGENERATED and ctx.review is None


def test_materials_mismatch_gives_invalid():
    p7 = RUN.SMOKE_DIR / RUN.RESULT_JSON
    if not p7.exists():
        pytest.skip("no SB7 smoke output")
    res = json.loads(p7.read_text(encoding="utf-8"))
    rec6 = copy.deepcopy(_sb6_smoke())
    for u in rec6["units"]:
        if u["name"] == "DIET-s1-202":
            u["outcome"] = "REACHED"
    res["units"] = [{"name": "materials", "status": RUN.MATERIALS_MISMATCH, "end": "differ", "parts_done": []},
                    {"name": "DIET-101", "status": "NOT_RUN", "end": "x"},
                    {"name": "DIET-202", "status": "NOT_RUN", "end": "x"}]
    v = AN.judge(res, rec6)
    assert v["word"] == AN.INVALID and v["failed"] == 0
    assert all("材料哈希与 SB6 不符" in x for x in v["listed"]) and v["missing"] == 4 + 4 * 3


# ------------------------------------------------------------------------------------------------ smoke designs

def _replay(design, run, a0, number):
    rule = SimpleNamespace(coarse=6, fine=DT.FINE[number], threshold={1: F(2, 5), 2: F(1, 5)}, stop_level=F(4, 5))
    sch = T.CheckSchedule(rule, number, DT.S_MAX[number], a0)
    for q in range(1, DT.S_MAX[number] + 1):
        k = sch.kind(q)
        if k is not None:
            sch.record(q, k, F(design[run]["batch%d" % number](q), 100))
        if sch.stopped:
            return sch.outcome, sch.s_star, sch.switch_step
    return T.NEVER, None, sch.switch_step


def test_smoke_design_paths():
    d = RUN.SMOKE_DESIGN
    a0 = {s: F(d["DIET-s1-%d" % s]["batch2"](0), 100) for s in (101, 202)}
    assert a0 == {101: F(1, 10), 202: F(1, 4)}
    assert _replay(d, "DIET-s2-101", a0[101], 2) == (T.REACHED, 15, 6)
    assert _replay(d, "DIET-s2-202", a0[202], 2) == (T.REACHED, 6, 0)
    for name in EST.SIM_COSTS["sb7"]:
        rows = EST.sim_rows("sb7", name)
        sd = RUN.sim_design(rows)
        for unit, (_, sw, ss) in rows.items():
            seed = unit.rsplit("-", 1)[1]
            assert _replay(sd, "DIET-s2-%s" % seed, F(1, 10), 2) == (T.REACHED, ss, sw)
    six = _sb6_smoke()["for_sb7"]["seeds"]
    assert {u: r[0] for u, r in EST.SIM_ROWS["sb7"].items()} == {"DIET-%s" % s: v["stop_step"]
                                                                  for s, v in six.items()}


# ------------------------------------------------------------------------------------------------ outputs

def _load(p):
    if not p.exists():
        pytest.skip("no smoke output %s" % p)
    return json.loads(p.read_text(encoding="utf-8"))


def test_smoke_output_when_present():
    p = RUN.SMOKE_DIR / RUN.RESULT_JSON
    res = _load(p)
    text = p.read_text(encoding="utf-8")
    word = res["analysis"]["verdict"]["word"]
    assert text.split("\n", 1)[0] == '{"label": "SANDBOX：不是证据", "verdict": "%s",' % word
    assert res["verdict"] == word == AN.FAIL and res["smoke"] and res["exit_code"] == 0
    summ = (RUN.SMOKE_DIR / RUN.SUMMARY_MD).read_text(encoding="utf-8")
    assert summ.split("\n", 1)[0] == "SANDBOX：不是证据 · 判定：%s" % word
    u = {x["name"]: x for x in res["units"]}
    assert [x["status"] for x in res["units"]] == ["DONE", "DONE", "DONE"]
    six = _sb6_smoke()["for_sb7"]
    m = u["materials"]
    assert m["source"] == AN.FROM_FILE and m["sb6_materials"]["equal"] is True and m["sb6_file"]["exists"]
    assert m["materials"]["file"] == six["materials"]["file"] and set(m["seconds"]) == {"read_materials"}
    for name, (stop1, a0, sw, ss) in {"DIET-101": (15, "1/10", 6, 15), "DIET-202": (12, "1/4", 0, 6)}.items():
        e, ck = u[name], six["seeds"][name[-3:]]["checkpoint"]
        s1 = e["stage1"]
        assert s1["source"] == AN.CHECKPOINT and s1["step"] == stop1 and s1["replay"] is None
        assert s1["checkpoint"]["path"] == ck["path"] and s1["checkpoint"]["sha256"] == ck["sha256"]
        assert s1["checkpoint"]["state_sha256"] == ck["state_sha256"] and s1["compare"]["equal"]
        assert "load" not in e["seconds"] and {"hash_file", "reload", "check_end"} <= set(e["seconds"])
        assert (e["start"]["a0"], e["switch_step"], e["s_star"], e["outcome"]) == (a0, sw, ss, "REACHED")
        assert {"stage1", "train", "evaluation", "d2prime", "gsm8k", "ifeval"} <= set(e["parts_done"])
        assert all(x["review_items"] == 6 and len(x["rows"]) == 12 for x in e["log"])
        assert [c["step"] for c in e["checks"] if c["check_kind"] == "fine"] == list(range(sw + 3, ss + 1, 3))
    assert res["test_guard_refused"] == []
    assert res["sb6"]["sha256"] == hashlib.sha256(RUN.SB6_SMOKE.read_bytes()).hexdigest()


@pytest.mark.parametrize("name", ["hard", "soft"])
def test_sim_smoke_outputs_when_present(name):
    res = _load(RUN.SIM_DIR / name / RUN.RESULT_JSON)
    assert {x["name"]: x["status"] for x in res["units"]} == EST.SIM_EXPECT["sb7"][name]
    _, end = EST.simulate(EST.sim_ops("sb7", name), "sb7")
    assert res["gpu_seconds"] == pytest.approx(end)
    assert res["verdict"] in (AN.FAIL, AN.INVALID)


def test_analysis_script_recomputes_the_smoke_outputs():
    for d in (RUN.SMOKE_DIR, RUN.SIM_DIR / "hard", RUN.SIM_DIR / "soft"):
        p = d / RUN.RESULT_JSON
        if not p.exists():
            pytest.skip("no smoke output %s" % p)
        got = subprocess.run([sys.executable, str(HERE / "sb7_analysis.py"), str(p)], cwd=str(SD.REPO_ROOT),
                             capture_output=True, text=True, env={k: v for k, v in os.environ.items()
                                                                   if k != "PYTHONPATH"})
        assert got.returncode == 0 and "RESULT: PASS" in got.stdout, got.stdout + got.stderr


def test_summary_renders_from_the_json_also_as_an_a100_result():
    res = _load(RUN.SMOKE_DIR / RUN.RESULT_JSON)
    rec6 = _sb6_smoke()
    an = res.pop("analysis")
    assert AN.summary_md(res, rec6, an, res["smoke"]) == (RUN.SMOKE_DIR / RUN.SUMMARY_MD).read_text(
        encoding="utf-8")
    res["smoke"] = None
    text = AN.summary_md(res, rec6, AN.analyze(res, rec6), None)
    assert "SB4 R-T" in text and "E2B F-rep4-101" in text and text.startswith("SANDBOX：不是证据 · 判定：")


def test_run_on_a100_commands():
    p = HERE / "RUN_ON_A100.md"
    if not p.exists():
        pytest.skip("RUN_ON_A100.md not written yet")
    text = p.read_text(encoding="utf-8")
    assert text.startswith(SD.SANDBOX_LABEL)
    assert 'git config user.name "leotree2020"' in text and 'git config user.email "useki303@gmail.com"' in text
    table = dict(re.findall(r"^\| `(metrix/[^`]+\.json)` \|[^|]*\| `([0-9a-f]{64})` \|$", text, flags=re.M))
    assert table
    for path, sha in table.items():
        assert hashlib.sha256((SD.REPO_ROOT / path).read_bytes()).hexdigest() == sha, path
    for block in re.findall(r"```bash\n(.*?)```", text, flags=re.S):
        for bad in ("<", "TODO", "XXX", "$YOUR", "..."):
            assert bad not in block.replace("<<'EOF'", "").replace("2>&1", "").replace("< /dev/null", ""), (
                bad, block[:80])
    assert "--force" not in text and "push -f" not in text and "--tags" not in text
