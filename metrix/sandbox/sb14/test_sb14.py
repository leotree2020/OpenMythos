"""SANDBOX：不是证据

Tests of SB14 and of the verdict (CPU only; no model weights). From the repository root:
  python -m pytest -v -p no:cacheprovider metrix/sandbox/sb14/test_sb14.py
metrix/sandbox/sb14/OWNER_MESSAGE.md part F item 2 for SB14: every branch of the verdict rule (E) on artificial values
(GROW2_PASS; the thresholds' boundaries; every kind of unsatisfied item -> GROW2_FAIL; missing -> INVALID; unsatisfied
and missing -> GROW2_FAIL with the missing listed; SB12's NO_CONFIG -> GROW2_FAIL, INCOMPLETE -> missing); SB14's
checks of SB13's record (the configuration and the dictionaries; a seed without a finished stage 1 -> NOT_RUN; the
file missing -> TABLES_MISSING; the file's sha256, the loaded tables_sha256, the file's dictionary_sha256 or the
scoring of both batches different from SB13's record -> TABLES_MISMATCH; all equal -> stage 2 on the stage-2
dictionary with batch 1's rows where SB13 left them; a_0 >= 0.80 -> ZERO_STEPS); the NO_CONFIG wrap-up; the smoke
designs under stage 2's rule; the timed stop; the smoke outputs when present; RUN_ON_A100.md.
"""
import json
import re
import subprocess
import sys
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import run_sb14 as RUN                          # noqa: E402  (installs SB4's TEST guard in this process)
import sb14_analysis as AN                      # noqa: E402

GR2, G2, EST, AN13 = RUN.GR2, RUN.G2, RUN.EST, RUN.AN13
AN12, AN7 = AN.AN12, AN.AN7
GR, G = GR2.GR, G2.G
R6, LM = GR.R6, GR.LM
torch, SD, T = GR.torch, GR.SD, GR.T
F = Fraction
SD.install_test_guard()
SEEDS = (101, 202)
SANDBOX = HERE.parent
L4 = (0, 7, 14, 21)
ALLOWED_AFTER = ("metrix/sandbox/sb12/OWNER_RUN_APPROVAL.md", "metrix/sandbox/sb12/results/",
                 "metrix/sandbox/sb13/results/", "metrix/sandbox/sb14/results/", "metrix/sandbox/sb8/")


@pytest.fixture(scope="module")
def contract():
    return GR.CE.load(GR.FE.load(SD.REPO_ROOT))


def test_plan(contract):
    assert RUN.check_plan(contract)
    assert RUN.UNITS == EST.ORDER["sb14"] == ("GROW2-101", "GROW2-202")
    rule = GR.DT.check_rule(contract, 2)
    sched = T.CheckSchedule(rule, 2, 240, F(1, 10))
    assert [q for q in range(1, 250) if sched.kind(q)] == list(range(6, 241, 6))
    sched.record(6, T.COARSE, F(1, 4))                       # >= 0.20: every 3 steps from 9
    assert [q for q in range(7, 16) if sched.kind(q)] == [9, 12, 15]
    assert RUN.SB13_CODE == (RUN.SB13_DIR,) + GR2.SHARED_CODE and (AN.PASS, AN.FAIL, AN.INVALID) == (
        "GROW2_PASS", "GROW2_FAIL", "INVALID")


# ------------------------------------------------------------------------------------------------ the verdict (E)

def good(**kw):
    v = {"acq1": F(9, 10), "acq2": F(9, 10), "d1_diff": 0.01, "d2prime_drop": F(1, 100), "gsm8k_drop": F(1, 100),
         "ifeval_loose_drop": F(1, 100)}
    v.update(kw)
    return v


def values(over=None):
    """The four models' rulers: every one satisfied, then `over` {(stage, seed): {ruler: value} or None}."""
    out = {(st, s): good() for st in ("stage1", "stage2") for s in SEEDS}
    for k, v in (over or {}).items():
        out[k] = None if v is None else good(**v)
    return out


OK_OUT = {101: T.REACHED, 202: T.COARSE_JUMP}


def V(vals=None, outcomes=None, sb12=AN12.SELECTED, why=None):
    return AN.verdict(vals if vals is not None else values(), outcomes if outcomes is not None else OK_OUT,
                      why or {}, sb12)


def test_verdict_pass():
    v = V()
    assert v["word"] == AN.PASS == "GROW2_PASS" and v["failed"] == v["missing"] == 0 and v["listed"] == []
    assert len(v["items"]) == 1 + 2 * 3 + 2 * 4 * 3                     # B; E1 per seed; E2 per stage and ruler
    assert [i["rule"] for i in v["items"]].count("B") == 1
    assert {i["rule"] for i in v["items"]} == {"B", "E1", "E2"}
    assert any("阶段 1 终点（SB13）" in i["item"] for i in v["items"]) and \
        any("阶段 2 终点（SB14）" in i["item"] for i in v["items"])
    assert not any("SB6" in i["item"] or "SB7" in i["item"] for i in v["items"])
    thr = {i["item"]: i["threshold"] for i in v["items"]}
    for stage in ("阶段 1 终点（SB13）", "阶段 2 终点（SB14）"):          # the message's thresholds, both stage ends
        assert thr["%s：D1-diff（ΔNLL） 两种子平均 ≤ +0.0555" % stage] == 0.0555
        assert thr["%s：D2' 下降 两种子平均 ≤ 0.03" % stage] == F(3, 100)
        assert thr["%s：GSM8K 下降 两种子平均 ≤ 0.05" % stage] == F(5, 100)
        assert thr["%s：IFEval loose 下降 两种子平均 ≤ 0.06" % stage] == F(6, 100)
    seed_thr = sorted({float(i["threshold"]) for i in v["items"] if "2 × 阈值" in i["item"]})
    assert seed_thr == [0.06, 0.1, 0.111, 0.12]


def test_verdict_boundaries_are_satisfied():
    """Equal to a threshold is satisfied: Acq 0.75, D1 +0.0555, D2' 0.03, GSM8K 0.05, IFEval 0.06 (means and
    seeds); a seed at 2 x the threshold with the mean within it."""
    b = dict(acq1=F(3, 4), acq2=F(3, 4), d1_diff=0.0555, d2prime_drop=F(3, 100), gsm8k_drop=F(5, 100),
             ifeval_loose_drop=F(6, 100))
    assert V(values({(st, s): b for st in ("stage1", "stage2") for s in SEEDS}))["word"] == AN.PASS
    two = values({("stage1", 101): {"gsm8k_drop": F(10, 100)}, ("stage1", 202): {"gsm8k_drop": F(0)}})
    assert V(two)["word"] == AN.PASS
    # stage-1 end's Acq is not an item (E1 reads SB13's outcome there)
    assert V(values({("stage1", 101): {"acq1": F(1, 10), "acq2": F(0)}}))["word"] == AN.PASS


@pytest.mark.parametrize("over,outcomes,expect", [
    ({}, {101: T.NEVER, 202: T.REACHED}, "种子 101：阶段 1 的结果为 REACHED 或 COARSE_JUMP"),
    ({}, {101: T.REACHED, 202: T.NEVER}, "种子 202：阶段 1 的结果为 REACHED 或 COARSE_JUMP"),
    ({("stage2", 202): {"acq2": F(74, 100)}}, None, "种子 202：阶段 2 终点全量评测 Acq2 ≥ 0.75"),
    ({("stage2", 101): {"acq1": F(7, 10)}}, None, "种子 101：阶段 2 终点全量评测 Acq1 ≥ 0.75"),
    ({("stage1", 101): {"d1_diff": 0.06}, ("stage1", 202): {"d1_diff": 0.06}}, None,
     "阶段 1 终点（SB13）：D1-diff（ΔNLL） 两种子平均"),
    ({("stage2", 101): {"d1_diff": 0.112}, ("stage2", 202): {"d1_diff": -0.01}}, None,
     "阶段 2 终点（SB14）：D1-diff（ΔNLL） 种子 101 ≤ 2 × 阈值"),
    ({("stage1", 101): {"d2prime_drop": F(4, 100)}, ("stage1", 202): {"d2prime_drop": F(3, 100)}}, None,
     "阶段 1 终点（SB13）：D2' 下降 两种子平均"),
    ({("stage2", 101): {"d2prime_drop": F(61, 1000)}, ("stage2", 202): {"d2prime_drop": F(-4, 100)}}, None,
     "阶段 2 终点（SB14）：D2' 下降 种子 101 ≤ 2 × 阈值"),
    ({("stage1", 202): {"gsm8k_drop": F(11, 100)}, ("stage1", 101): {"gsm8k_drop": F(-5, 100)}}, None,
     "阶段 1 终点（SB13）：GSM8K 下降 种子 202 ≤ 2 × 阈值"),
    ({("stage2", 101): {"gsm8k_drop": F(6, 100)}, ("stage2", 202): {"gsm8k_drop": F(5, 100)}}, None,
     "阶段 2 终点（SB14）：GSM8K 下降 两种子平均"),
    ({("stage2", 101): {"ifeval_loose_drop": F(7, 100)}, ("stage2", 202): {"ifeval_loose_drop": F(7, 100)}}, None,
     "阶段 2 终点（SB14）：IFEval loose 下降 两种子平均"),
    ({("stage1", 101): {"ifeval_loose_drop": F(13, 100)}, ("stage1", 202): {"ifeval_loose_drop": F(-2, 100)}}, None,
     "阶段 1 终点（SB13）：IFEval loose 下降 种子 101 ≤ 2 × 阈值"),
])
def test_verdict_fail_items(over, outcomes, expect):
    v = V(values(over), outcomes)
    assert v["word"] == AN.FAIL == "GROW2_FAIL" and v["failed"] >= 1 and v["missing"] == 0
    assert any(x.startswith(expect) for x in v["listed"]), v["listed"]


def test_verdict_invalid_and_fail_with_missing():
    why = {("stage2", 202): "SB14 GROW2-202：TABLES_MISSING"}
    v = V(values({("stage2", 202): None}), why=why)
    assert v["word"] == AN.INVALID and v["failed"] == 0 and v["missing"] > 0
    assert all("TABLES_MISSING" in x or "种子 202" in x for x in v["listed"])
    v = V(values({("stage2", 202): None, ("stage1", 101): {"gsm8k_drop": F(2, 10)}}), why=why)
    assert v["word"] == AN.FAIL and v["missing"] > 0 and v["missing_listed"] and \
        all("GSM8K" in x for x in v["listed"])
    v = V(outcomes={101: None, 202: T.REACHED})                          # stage 1 not trained to its stop
    assert v["word"] == AN.INVALID and "SB13" in v["listed"][0] and "SB6" not in v["listed"][0]
    v = V(values({("stage1", 202): None}))                               # SB13's seed 202 cut before its measures
    assert v["word"] == AN.INVALID and v["missing"] == 4 + 4            # the means and seed 202's own items


def test_verdict_sb12_words():
    empty = {k: None for k in values()}
    none_out = {101: None, 202: None}
    v = V(empty, none_out, AN12.NO_CONFIG)
    assert v["word"] == AN.FAIL and v["failed"] == 1 and v["listed"][0].startswith("SB12：选出合格配置")
    v = V(empty, none_out, AN12.INCOMPLETE)
    assert v["word"] == AN.INVALID and v["items"][0]["satisfied"] is None
    assert V(sb12=None)["word"] == AN.INVALID
    assert V(sb12=AN12.NO_CONFIG)["word"] == AN.FAIL                      # even with every other item satisfied


def test_verdict_equals_sb7_verdict_beyond_item_b():
    cases = [values(), values({("stage2", 101): None}), values({("stage1", 202): {"d1_diff": 0.2}})]
    words = {AN7.PASS: AN.PASS, AN7.FAIL: AN.FAIL, AN7.INVALID: AN.INVALID}
    for vals in cases:
        for outcomes in (OK_OUT, {101: T.NEVER, 202: None}):
            v, v7 = V(vals, outcomes), AN7.verdict(vals, outcomes, {})
            assert [i["satisfied"] for i in v["items"][1:]] == [i["satisfied"] for i in v7["items"]]
            assert [i["threshold"] for i in v["items"][1:]] == [i["threshold"] for i in v7["items"]]
            assert v["sb7_word"] == v7["word"] and words[v7["word"]] == v["word"]


def test_judge_reads_sb13_and_sb14_entries():
    """analyze over artificial records: the four models' sources, a seed of SB13 that did not train to its stop."""
    nref = None
    res = {"units": [], "n_reference": nref, "sb12": {"selection": {"word": AN12.SELECTED}}}
    rec13 = {"units": [{"name": "GROW2-s1-101", "status": "DONE", "outcome": T.REACHED, "parts_done": ["train"]},
                       {"name": "GROW2-s1-202", "status": "CUT", "outcome": None, "parts_done": []}]}
    ms = AN.models(res, rec13)
    assert {k: (m["name"], m["source"]) for k, m in ms.items()} == {
        ("stage1", 101): ("GROW2-s1-101", "SB13"), ("stage1", 202): ("GROW2-s1-202", "SB13"),
        ("stage2", 101): ("GROW2-101", "SB14"), ("stage2", 202): ("GROW2-202", "SB14")}
    v = AN.judge(res, rec13)
    by = {i["item"]: i for i in v["items"]}
    assert by["种子 101：阶段 1 的结果为 REACHED 或 COARSE_JUMP"]["satisfied"] is True
    assert by["种子 202：阶段 1 的结果为 REACHED 或 COARSE_JUMP"]["satisfied"] is None
    assert v["word"] == AN.INVALID
    assert AN.stage2_entries({"units": [{"name": "GROW2-s1-101"}, {"name": "GROW2-101"}]}).keys() == {101}


# ------------------------------------------------------------------------------------------------ SB13's record

DICT = {"stage1": {"dictionary_sha256": "a" * 64}, "stage2": {"dictionary_sha256": "b" * 64}}


def _rec13(name="H4", layers=(0, 7, 14, 21), lr=1e-2, dicts=None):
    return {"for_sb14": {"config": {"name": name, "number": 4, "layers": layers if layers == "all" else list(layers),
                                    "layers_resolved": [0], "lr": lr},
                         "dictionary_sha256": dicts or {k: v["dictionary_sha256"] for k, v in DICT.items()}}}


def test_sb13_config():
    assert RUN.sb13_config(_rec13(), DICT) == G2.CONFIG["H4"]
    assert RUN.sb13_config(_rec13("H2", "all", 3e-3), DICT)["layers"] == "all"
    for bad in (("H9", (0,), 1e-2), ("H4", (0,), 1e-2), ("H4", (0, 7, 14, 21), 3e-2), ("H1", (0, 7, 14, 21), 1e-2)):
        with pytest.raises(SystemExit, match="not one of part B"):
            RUN.sb13_config(_rec13(*bad), DICT)
    with pytest.raises(SystemExit, match="the stage1 dictionary built here differs from SB13's"):
        RUN.sb13_config(_rec13(dicts={"stage1": "c" * 64, "stage2": "b" * 64}), DICT)
    with pytest.raises(SystemExit, match="the stage2 dictionary built here differs from SB13's"):
        RUN.sb13_config(_rec13(dicts={"stage1": "a" * 64}), DICT)


def _end(step=15, a1="4/5", a2="1/10", scores=None, **kw):
    e = {"step": step, "acq1": F(a1), "acq2": F(a2), "scores": scores or {"f1": F(1), "f2": F(1, 2)}}
    e.update(kw)
    return e


def test_compare_end():
    want = {"step": 15, "acq1": "4/5", "acq2": "1/10", "scores": {"f1": "1", "f2": "1/2"}}
    assert RUN.compare_end(_end(), want)["equal"]
    assert not RUN.compare_end(_end(step=14), want)["equal"]
    assert not RUN.compare_end(_end(a1="3/4"), want)["equal"]
    assert not RUN.compare_end(_end(a2="1/5"), want)["equal"]
    c = RUN.compare_end(_end(scores={"f1": F(1), "f2": F(1, 3)}), want)
    assert not c["equal"] and c["differing_facts"] == ["f2"]
    assert not RUN.compare_end(_end(scores={"f1": F(1)}), want)["equal"]
    assert not RUN.compare_end(_end(scores={"f1": F(1), "f2": F(1, 2), "f3": F(0)}), want)["equal"]
    # the smoke's designed values are set aside: the measured ones are compared
    sm_want = dict(want, acq1="4/5", acq1_measured="1/20", acq2="1/10", acq2_measured="0")
    assert RUN.compare_end(_end(acq1=F(4, 5), acq1_measured=F(1, 20), acq2_measured=F(0)), sm_want)["equal"]
    assert not RUN.compare_end(_end(acq1_measured=F(1, 10), acq2_measured=F(0)), sm_want)["equal"]


# ------------------------------------------------------------------------------------------------ unit_seed (D)

class _Clock:
    t = 0.0

    def now(self):
        return self.t


@pytest.fixture(scope="module")
def tiny():
    from transformers import Qwen3Config, Qwen3ForCausalLM
    torch.manual_seed(0)
    cfg = Qwen3Config(vocab_size=1000, hidden_size=16, intermediate_size=32, num_hidden_layers=28,
                      num_attention_heads=2, num_key_value_heads=1, head_dim=8)
    return Qwen3ForCausalLM(cfg).float().eval()


D1 = G2.Dictionary([(1, 2), (3, 4), (1, 2, 3)])
D2 = G2.Dictionary(D1.keys + [(5, 6), (5, 6, 7)])


@pytest.fixture
def sb13_tables(tiny, tmp_path):
    """SB13's file of seed 101 (H4's layers, the stage-1 dictionary, non-zero rows) and its record."""
    g = G2.Grow2Model(tiny, L4, D1)
    try:
        with torch.no_grad():
            g.table(14)[2] = 0.25
            g.table(0)[0] = -1.0
        rec = G2.save_tables(g, "GROW2-s1-101", 15, tmp_path / "tables")
        rec["rows14"] = g.table(14).clone()
    finally:
        g.close()
    rec["sha256"] = G2.file_sha256(rec["path"])
    return rec


def _ctx(contract, tiny, seed_rec, calls, dicts=None):
    g = LM.Guard(EST.FIRST_ESTIMATE, "SB14", now=_Clock().now, watchdog=False)
    g.start()
    return SimpleNamespace(contract=contract, guard=g, memory=LM.Memory("cpu"), device="cpu", log=calls.append,
                           shared={"config": dict(G2.CONFIG["H4"]), "base": tiny, "n_layers": 28,
                                   "dict": dicts or {1: D1, 2: D2},
                                   "sb13": {"for_sb14": {"seeds": {"101": seed_rec}}}})


def _seed13(tf, **kw):
    rec = {"name": "GROW2-s1-101", "status": "DONE", "outcome": T.REACHED, "s_star": 15, "stop_step": 15,
           "switch_step": 12, "trained_to_stop": True,
           "end_check": {"step": 15, "acq1": "4/5", "acq1_measured": "0", "acq2": "1/10", "acq2_measured": "0",
                         "scores": {"f1": "0", "f2": "1/2"}},
           "tables_file": None if tf is None else {k: tf[k] for k in ("path", "sha256", "tables_sha256",
                                                                      "dictionary_sha256", "keys", "bytes")}}
    rec.update(kw)
    return rec


@pytest.fixture
def stubs(monkeypatch):
    """score_both returns the record `stubs["score"]`; training, the end check, the A3 records, the measurements and
    N's check are recorded (each tested elsewhere: grow2.py's tests, the smokes)."""
    seen = {"score": {"acq1": F(4, 5), "acq1_measured": F(0), "acq2": F(1, 10), "acq2_measured": F(0),
                      "scores": {"f1": F(0), "f2": F(1, 2)}}, "calls": [], "model": {}}

    def score_both(ctx, spec, model, step, op, out, kind="check_end"):
        seen["calls"].append(("score_both", spec.run, step))
        seen["model"] = {"rows": model.rows, "dict": model.dictionary.sha256(), "t14": model.table(14).clone(),
                         "layers": model.layers}
        return dict(seen["score"])

    def train(ctx, grow, spec, sched, op, out, progress, names=None):
        seen["calls"].append(("train", spec.run, spec.stage, spec.steps, sched.switch_step))
        res = {"outcome": T.REACHED, "s_star": 9, "stop_step": 9, "switch_step": 6, "rows_updated": {"0": 1},
               "checks": [], "steps_run": 9}
        out.update(outcome=res["outcome"], s_star=9, stop_step=9, switch_step=6, steps_run=9)
        return res

    def stage_end(ctx, spec, model, res, op, out):
        seen["calls"].append(("stage_end", spec.run))
        return {"step": 9, "acq1": F(9, 10), "acq2": F(4, 5), "scores": {}}

    monkeypatch.setattr(R6, "score_both", score_both)
    monkeypatch.setattr(GR, "train", train)
    monkeypatch.setattr(R6, "stage_end", stage_end)
    monkeypatch.setattr(GR2, "grow_stats",
                        lambda ctx, grow, ru, number, op, out: seen["calls"].append(("grow_stats", ru, number)))
    monkeypatch.setattr(R6, "measure", lambda ctx, grow, out, op: seen["calls"].append(("measure",)))
    monkeypatch.setattr(GR, "check_n", lambda ctx, op, out: seen["calls"].append(("check_n",)))
    return seen


def _unit(ctx):
    out = {"name": "GROW2-101"}
    RUN.unit_seed(ctx, out, 101)
    return out


def _free(tiny):
    """No hook left on N: N alone runs again."""
    with torch.no_grad():
        tiny(input_ids=torch.tensor([[1, 2, 3]]))
    return True


def test_unit_not_run_when_sb13_did_not_finish(contract, tiny, sb13_tables, stubs):
    for kw in ({"trained_to_stop": False, "status": "CUT"}, {"stop_step": None}, {"end_check": None}):
        out = _unit(_ctx(contract, tiny, _seed13(sb13_tables, **kw), []))
        assert out["status"] == R6.NOT_RUN and stubs["calls"] == []
    out = {"name": "GROW2-202"}
    RUN.unit_seed(_ctx(contract, tiny, _seed13(sb13_tables), []), out, 202)     # no record of seed 202
    assert out["status"] == R6.NOT_RUN and "without a finished stage 1" in out["end"]


def test_unit_tables_missing(contract, tiny, sb13_tables, stubs, tmp_path):
    for tf in (None, dict(sb13_tables, path=str(tmp_path / "gone.pt"))):
        out = _unit(_ctx(contract, tiny, _seed13(tf), []))
        assert out["status"] == RUN.TABLES_MISSING and stubs["calls"] == [] and "does not exist" in out["end"]
        assert _free(tiny)


def test_unit_tables_mismatch(contract, tiny, sb13_tables, stubs):
    out = _unit(_ctx(contract, tiny, _seed13(dict(sb13_tables, sha256="0" * 64)), []))
    assert out["status"] == RUN.TABLES_MISMATCH and "the file's sha256" in out["end"]
    assert out["stage1"]["tables_file"]["sha256_equal"] is False and stubs["calls"] == []
    assert set(out["seconds"]) == {"hash_file"}                            # not loaded
    out = _unit(_ctx(contract, tiny, _seed13(dict(sb13_tables, tables_sha256="0" * 64)), []))
    assert out["status"] == RUN.TABLES_MISMATCH and "the loaded tables_sha256" in out["end"]
    assert out["stage1"]["tables_file"]["sha256_equal"] is True and stubs["calls"] == []
    out = _unit(_ctx(contract, tiny, _seed13(dict(sb13_tables, dictionary_sha256="0" * 64)), []))
    assert out["status"] == RUN.TABLES_MISMATCH and "the file's dictionary_sha256" in out["end"]
    assert out["stage1"]["tables_file"]["tables_sha256_equal"] is True and stubs["calls"] == []
    stubs["score"]["scores"] = {"f1": F(0), "f2": F(1, 3)}                 # the scoring differs
    out = _unit(_ctx(contract, tiny, _seed13(sb13_tables), []))
    assert out["status"] == RUN.TABLES_MISMATCH and out["stage1"]["compare"]["differing_facts"] == ["f2"]
    assert [c[0] for c in stubs["calls"]] == ["score_both"] and "differs from SB13's end-point check" in out["end"]
    assert _free(tiny)


def test_unit_refuses_a_file_whose_dictionary_is_not_this_runs(contract, tiny, sb13_tables, stubs):
    """The file's keys are not the first rows of this run's stage-2 dictionary: the load stops the run (an
    implementation fault, not a missing seed); and a stage-1 dictionary built here that is not the file's: mismatch."""
    other = {1: D1, 2: G2.Dictionary([(9, 9)] + D1.keys)}
    with pytest.raises(GR.ImplementationFail, match="is not a prefix of the model's"):
        _unit(_ctx(contract, tiny, _seed13(sb13_tables), [], other))
    assert _free(tiny)
    other = {1: G2.Dictionary(D1.keys[:2]), 2: D2}
    out = _unit(_ctx(contract, tiny, _seed13(sb13_tables), [], other))
    assert out["status"] == RUN.TABLES_MISMATCH and "dictionary_sha256" in out["end"] and stubs["calls"] == []


def test_unit_loads_sb13_tables_and_trains_stage_2(contract, tiny, sb13_tables, stubs):
    out = _unit(_ctx(contract, tiny, _seed13(sb13_tables), []))
    assert out["status"] == GR.DONE, out.get("end")
    tf = out["stage1"]["tables_file"]
    assert tf["sha256_equal"] and tf["tables_sha256_equal"] and tf["dictionary_sha256_equal"] and \
        tf["prefix_rows_equal"] and (tf["rows"], tf["model_rows"]) == (3, 5) and out["stage1"]["compare"]["equal"]
    assert stubs["calls"][0] == ("score_both", "GROW2-s1-101", 15)
    # scored on the stage-2 dictionary's model: batch 1's rows where SB13 left them, the new rows zero
    m = stubs["model"]
    assert (m["rows"], m["dict"], m["layers"]) == (5, D2.sha256(), L4)
    assert torch.equal(m["t14"][:3], sb13_tables["rows14"]) and not bool(m["t14"][3:].any())
    assert stubs["calls"][1] == ("train", "GROW2-s2-101", "GROW2.stage2", 240, None)   # a_0 0.10 < 0.20; cap 240
    assert [c[0] for c in stubs["calls"]] == ["score_both", "train", "stage_end", "grow_stats", "measure", "check_n"]
    assert stubs["calls"][3] == ("grow_stats", {"0": 1}, 2)
    assert out["start"]["a0"] == F(1, 10) and out["end_check"]["acq2"] == F(4, 5) and out["stop_value"] == F(4, 5)
    assert (out["learning_rate"], out["weight_decay"], out["s_max"], out["target"]) == (1e-2, 0.0, 240, "Acq2")
    assert out["parts_done"] == ["stage1", "train"] and out["tables"]["dictionary_stage"] == 2
    assert {"hash_file", "load_tables"} <= set(out["seconds"]) and _free(tiny)


def test_unit_zero_steps(contract, tiny, sb13_tables, stubs):
    stubs["score"].update(acq2=F(4, 5))
    rec = _seed13(sb13_tables)
    rec["end_check"] = dict(rec["end_check"], acq2="4/5")
    out = _unit(_ctx(contract, tiny, rec, []))
    assert out["status"] == GR.DONE and out["outcome"] == RUN.ZERO_STEPS and out["stop_step"] == 0
    assert [c[0] for c in stubs["calls"]] == ["score_both", "grow_stats", "measure", "check_n"]
    assert stubs["calls"][1] == ("grow_stats", {"0": 0, "7": 0, "14": 0, "21": 0}, 2)


# ------------------------------------------------------------------------------------------------ NO_CONFIG

def _sb12_copy(tmp_path, word):
    src = SANDBOX / "sb12" / "smoke" / AN12.RESULT_JSON
    if not src.exists():
        pytest.skip("%s not present" % src)
    rec = json.loads(src.read_text(encoding="utf-8"))
    rec["for_sb13"]["selection"] = {"word": word, "selected": None, "config": None, "not_run": [], "why": "test"}
    p = tmp_path / "sb12_result.json"
    p.write_text(json.dumps(rec, ensure_ascii=False), encoding="utf-8")
    return p


def test_no_config_wrap_up(tmp_path, capsys):
    p = _sb12_copy(tmp_path, AN12.NO_CONFIG)
    out = tmp_path / "out"
    assert AN.main(["--no-config", str(p), "--out", str(out)]) == 0
    assert "verdict: GROW2_FAIL" in capsys.readouterr().out
    text = (out / AN.RESULT_JSON).read_text(encoding="utf-8")
    assert text.split("\n", 1)[0] == AN.first_line(AN.FAIL) == '{"label": "SANDBOX：不是证据", "verdict": "GROW2_FAIL",'
    md = (out / AN.SUMMARY_MD).read_text(encoding="utf-8")
    assert md.startswith("SANDBOX：不是证据 · 判定：GROW2_FAIL") and "SB13、SB14 未运行" in md
    assert "SB7 DIET" in md and "E2B RAG" in md and "阶段 1（批 1）" in md       # side by side; SB12's dictionary
    res = json.loads(text)
    assert res["units"] == [] and res["analysis"]["verdict"]["failed"] == 1
    assert all(m["values"] is None for m in res["analysis"]["models"].values())
    assert AN.main([str(out / AN.RESULT_JSON)]) == 0 and "RESULT: PASS" in capsys.readouterr().out
    p.write_text(p.read_text(encoding="utf-8") + " ", encoding="utf-8")          # SB12's file changed afterwards
    with pytest.raises(SystemExit, match="differs from the result SB14 read"):
        AN.main([str(out / AN.RESULT_JSON)])


def test_no_config_refusals(tmp_path):
    with pytest.raises(SystemExit, match="not NO_CONFIG"):
        AN.no_config(_sb12_copy(tmp_path, AN12.SELECTED), tmp_path / "o", [])
    with pytest.raises(SystemExit, match="not NO_CONFIG"):
        AN.no_config(_sb12_copy(tmp_path, AN12.INCOMPLETE), tmp_path / "o", [])
    with pytest.raises(SystemExit, match="a smoke output; results/ takes the A100 result only"):
        AN.no_config(_sb12_copy(tmp_path, AN12.NO_CONFIG), AN.RESULTS_DIR, [])
    q = tmp_path / "x.json"
    q.write_text(json.dumps({"label": SD.SANDBOX_LABEL}), encoding="utf-8")
    with pytest.raises(SystemExit, match="is not SB12's result"):
        AN.no_config(q, tmp_path / "o", [])
    assert not (tmp_path / "o").exists() and not (AN.RESULTS_DIR / AN.RESULT_JSON).exists()


# ------------------------------------------------------------------------------------------------ time rules, smoke

def test_smoke_designs_follow_the_rule(contract):
    def run(design, a0=F(1, 10)):
        sched = T.CheckSchedule(GR.DT.check_rule(contract, 2), 2, 240, a0)
        for q in range(1, 241):
            k = sched.kind(q)
            if k is not None:
                sched.record(q, k, F(design(q), 100))
            sched.after_step(q)
            if sched.stopped:
                return sched.outcome, sched.s_star, q, sched.switch_step
    assert run(RUN.SMOKE_DESIGN["GROW2-s2-101"]["batch2"])[:3] == (T.REACHED, 15, 15)
    got = run(RUN.SMOKE_DESIGN["GROW2-s2-202"]["batch2"])
    assert got[0] == T.COARSE_JUMP and got[2] == 12
    assert run(lambda q: 10) == (T.NEVER, None, 240, None)                     # the cap: 240 steps
    for name in EST.SIM_COSTS["sb14"]:
        rows = EST.sim_rows("sb14", name)
        d = RUN.sim_design(rows)
        for unit, (sw, ss) in rows.items():
            seed = unit.rsplit("-", 1)[1]
            assert run(d["GROW2-s2-%s" % seed]["batch2"])[:3] == (T.REACHED, ss, ss)


@pytest.mark.parametrize("name", ["hard", "soft"])
def test_timed_stop_designs(name):
    res, _ = EST.simulate(EST.sim_ops("sb14", name), "sb14")
    assert {r["model"]: r["status"] for r in res} == EST.SIM_EXPECT["sb14"][name]
    assert EST.SIM_EXPECT["sb14"][name]["GROW2-202"] == {"hard": "CUT", "soft": "NOT_RUN"}[name]


def _load(p):
    if not p.exists():
        pytest.skip("%s not present" % p)
    text = p.read_text(encoding="utf-8")
    return text, json.loads(text)


def test_smoke_output_when_present():
    text, res = _load(RUN.SMOKE_DIR / RUN.RESULT_JSON)
    word = res["analysis"]["verdict"]["word"]
    assert text.split("\n", 1)[0] == AN.first_line(word) and res["test_guard_refused"] == []
    md = (RUN.SMOKE_DIR / RUN.SUMMARY_MD).read_text(encoding="utf-8")
    assert md.startswith("SANDBOX：不是证据 · 判定：%s" % word)
    for part in ("SB7 DIET", "SB4 ", "E2B F-rep4", "E2B RAG", "## A3 的记录", "GROW2 阶段 1 种子 101（SB13）",
                 "GROW2 阶段 2 种子 202（SB14）"):
        assert part in md, part
    by = {u["name"]: u for u in res["units"]}
    assert [by[n]["status"] for n in RUN.UNITS] == ["DONE", "DONE"]
    for n, outcome, stop in (("GROW2-101", T.REACHED, 15), ("GROW2-202", T.COARSE_JUMP, 12)):
        u = by[n]
        tf = u["stage1"]["tables_file"]
        assert u["stage1"]["compare"]["equal"] and tf["sha256_equal"] and tf["tables_sha256_equal"]
        assert tf["dictionary_sha256_equal"] and tf["prefix_rows_equal"] and tf["model_rows"] > tf["rows"]
        assert u["n_check"]["equal"] and (u["outcome"], u["stop_step"]) == (outcome, stop)
        assert u["tables"]["rows"] == res["dictionary"]["stage2"]["keys"]["all"]
    rows = {r["model"]: r for r in res["analysis"]["a3"]}
    assert set(rows) == {"GROW2-s1-101", "GROW2-s1-202", "GROW2-101", "GROW2-202"}
    assert all(r["a3"] is not None for r in rows.values())
    assert rows["GROW2-101"]["a3"]["rows"] > rows["GROW2-s1-101"]["a3"]["rows"]


@pytest.mark.parametrize("name", ["hard", "soft"])
def test_sim_smoke_outputs_when_present(name):
    _, res = _load(RUN.SIM_DIR / name / RUN.RESULT_JSON)
    assert {u["name"]: u["status"] for u in res["units"]} == EST.SIM_EXPECT["sb14"][name]
    assert res["analysis"]["verdict"]["word"] in (AN.FAIL, AN.INVALID)
    assert res["analysis"]["verdict"]["missing"] > 0                      # seed 202's stage-2 end is missing


def test_analysis_script_recomputes_the_smoke_outputs():
    for p in [RUN.SMOKE_DIR / RUN.RESULT_JSON] + [RUN.SIM_DIR / n / RUN.RESULT_JSON for n in ("hard", "soft")]:
        if not p.exists():
            pytest.skip("%s not present" % p)
        got = subprocess.run([sys.executable, str(HERE / "sb14_analysis.py"), str(p)], capture_output=True,
                             text=True)
        assert got.returncode == 0 and "RESULT: PASS" in got.stdout, got.stdout + got.stderr


def test_run_on_a100_commands():
    p = HERE / "RUN_ON_A100.md"
    if not p.exists():
        pytest.skip("RUN_ON_A100.md not written yet")
    text = p.read_text(encoding="utf-8")
    assert text.startswith(SD.SANDBOX_LABEL)
    assert "run_sb14.py" in text and "$WORK/sb14" in text and "metrix/sandbox/sb12/RUN_ON_A100.md" in text
    assert "--force" not in text and "push -f" not in text and "--tags" not in text
    for block in re.findall(r"```bash\n(.*?)```", text, flags=re.S):
        assert "<" not in block.replace("<<'EOF'", "").replace("2>&1", "") and "TODO" not in block and \
            "..." not in block, block[:80]
    assert 'git pull --no-rebase origin metrix-e2' in text and "不得删除或移动" in text
    assert "git merge-base --is-ancestor" in text and all(path in text for path in ALLOWED_AFTER)
