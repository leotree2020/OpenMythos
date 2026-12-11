"""SANDBOX：不是证据

Tests of SB11 and of the verdict (CPU only; no model weights: a randomly initialised small Qwen3 where a model is
needed). From the repository root:
  python -m pytest -v -p no:cacheprovider metrix/sandbox/sb11/test_sb11.py

metrix/sandbox/sb11/OWNER_MESSAGE.md parts D, E and F item 2: the plan (stage 2: coarse 6, every 3 steps after 0.20,
stop 0.80, S_max 200, 8 batch-2 + 4 batch-1 sentences); every branch of the verdict of part E on artificial values
(GROW_PASS; GROW_FAIL by learning, by a two-seed mean, by one seed over 2 x the threshold, by SB9 NO_CONFIG, with
missing items too; INVALID; SB9 INCOMPLETE; the thresholds' boundaries) and its agreement with sb7_analysis.verdict;
SB11's checks of SB10's records (unit_seed with real table files: SB10's stage 1 unfinished -> NOT_RUN, the file
missing -> TABLES_MISSING, its sha256 / the loaded tables_sha256 / the scoring different -> TABLES_MISMATCH, a_0 >=
0.80 -> ZERO_STEPS, else stage 2 from the loaded tables; compare_end); the NO_CONFIG wrap-up command (and its
refusals); the time rules (the simulated-clock smokes' designed outcomes); the smoke outputs when present (first
line, the analysis and the verdict recomputed by the script); the RUN_ON_A100.md commands.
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

import run_sb11 as RUN                          # noqa: E402  (installs SB4's TEST guard in this process)
import sb11_analysis as AN                      # noqa: E402

GR, G, EST, AN10 = RUN.GR, RUN.G, RUN.EST, RUN.AN10
AN7, AN9 = AN.AN7, AN.AN9
torch, SD, T, R6, LM = GR.torch, GR.SD, GR.T, GR.R6, GR.LM
F = Fraction
SD.install_test_guard()
SEEDS = (101, 202)


@pytest.fixture(scope="module")
def contract():
    return GR.CE.load(GR.FE.load(SD.REPO_ROOT))


def test_plan(contract):
    assert RUN.check_plan(contract)
    assert RUN.UNITS == EST.ORDER["sb11"] == ("GROW-101", "GROW-202")
    rule = GR.DT.check_rule(contract, 2)
    sched = T.CheckSchedule(rule, 2, 200, F(1, 10))
    sched.record(6, T.COARSE, F(1, 4))                       # >= 0.20: every 3 steps from 9
    assert [q for q in range(7, 16) if sched.kind(q)] == [9, 12, 15]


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


def V(vals=None, outcomes=None, sb9=AN9.SELECTED, why=None):
    return AN.verdict(vals if vals is not None else values(), outcomes if outcomes is not None else OK_OUT,
                      why or {}, sb9)


def test_verdict_pass():
    v = V()
    assert v["word"] == AN.PASS and v["failed"] == v["missing"] == 0 and v["listed"] == []
    assert len(v["items"]) == 1 + 2 * 3 + 2 * 4 * 3                     # B; E1 per seed; E2 per stage and ruler
    assert [i["rule"] for i in v["items"]].count("B") == 1
    assert {i["rule"] for i in v["items"]} == {"B", "E1", "E2"}
    assert any("阶段 1 终点（SB10）" in i["item"] for i in v["items"]) and \
        any("阶段 2 终点（SB11）" in i["item"] for i in v["items"])
    assert not any("SB6" in i["item"] or "SB7" in i["item"] for i in v["items"])


def test_verdict_boundaries_are_satisfied():
    """Equal to a threshold is satisfied: Acq 0.75, D1 +0.0555, D2' 0.03, GSM8K 0.05, IFEval 0.06 (means and
    seeds); a seed at 2 x the threshold with the mean within it."""
    b = dict(acq1=F(3, 4), acq2=F(3, 4), d1_diff=0.0555, d2prime_drop=F(3, 100), gsm8k_drop=F(5, 100),
             ifeval_loose_drop=F(6, 100))
    assert V(values({(st, s): b for st in ("stage1", "stage2") for s in SEEDS}))["word"] == AN.PASS
    two = values({("stage1", 101): {"gsm8k_drop": F(10, 100)}, ("stage1", 202): {"gsm8k_drop": F(0)}})
    assert V(two)["word"] == AN.PASS


@pytest.mark.parametrize("over,outcomes,expect", [
    ({}, {101: T.NEVER, 202: T.REACHED}, "种子 101：阶段 1 的结果为 REACHED 或 COARSE_JUMP"),
    ({("stage2", 202): {"acq2": F(74, 100)}}, None, "种子 202：阶段 2 终点全量评测 Acq2 ≥ 0.75"),
    ({("stage2", 101): {"acq1": F(7, 10)}}, None, "种子 101：阶段 2 终点全量评测 Acq1 ≥ 0.75"),
    ({("stage1", 101): {"d1_diff": 0.06}, ("stage1", 202): {"d1_diff": 0.06}}, None,
     "阶段 1 终点（SB10）：D1-diff（ΔNLL） 两种子平均"),
    ({("stage2", 101): {"d2prime_drop": F(61, 1000)}, ("stage2", 202): {"d2prime_drop": F(-4, 100)}}, None,
     "阶段 2 终点（SB11）：D2' 下降 种子 101 ≤ 2 × 阈值"),
    ({("stage2", 101): {"ifeval_loose_drop": F(7, 100)}, ("stage2", 202): {"ifeval_loose_drop": F(7, 100)}}, None,
     "阶段 2 终点（SB11）：IFEval loose 下降 两种子平均"),
])
def test_verdict_fail_items(over, outcomes, expect):
    v = V(values(over), outcomes)
    assert v["word"] == AN.FAIL and v["failed"] >= 1 and v["missing"] == 0
    assert any(x.startswith(expect) for x in v["listed"]), v["listed"]


def test_verdict_invalid_and_fail_with_missing():
    why = {("stage2", 202): "SB11 GROW-202：TABLES_MISSING"}
    v = V(values({("stage2", 202): None}), why=why)
    assert v["word"] == AN.INVALID and v["failed"] == 0 and v["missing"] > 0
    assert all("TABLES_MISSING" in x or "种子 202" in x for x in v["listed"])
    v = V(values({("stage2", 202): None, ("stage1", 101): {"gsm8k_drop": F(2, 10)}}), why=why)
    assert v["word"] == AN.FAIL and v["missing"] > 0 and v["missing_listed"] and \
        all("GSM8K" in x for x in v["listed"])
    v = V(outcomes={101: None, 202: T.REACHED})                          # stage 1 not trained to its stop
    assert v["word"] == AN.INVALID


def test_verdict_sb9_words():
    empty = {k: None for k in values()}
    none_out = {101: None, 202: None}
    v = V(empty, none_out, AN9.NO_CONFIG)
    assert v["word"] == AN.FAIL and v["failed"] == 1 and v["listed"][0].startswith("SB9：选出合格配置")
    v = V(empty, none_out, AN9.INCOMPLETE)
    assert v["word"] == AN.INVALID and v["items"][0]["satisfied"] is None
    assert V(sb9=None)["word"] == AN.INVALID
    assert V(sb9=AN9.NO_CONFIG)["word"] == AN.FAIL                        # even with every other item satisfied


def test_verdict_equals_sb7_verdict_beyond_item_b():
    cases = [values(), values({("stage2", 101): None}), values({("stage1", 202): {"d1_diff": 0.2}})]
    for vals in cases:
        for outcomes in (OK_OUT, {101: T.NEVER, 202: None}):
            v, v7 = V(vals, outcomes), AN7.verdict(vals, outcomes, {})
            assert [i["satisfied"] for i in v["items"][1:]] == [i["satisfied"] for i in v7["items"]]
            assert v["sb7_word"] == v7["word"] and AN.WORD_OF_SB7[v7["word"]] == v["word"]


# ------------------------------------------------------------------------------------------------ compare_end

def _end(step=15, a1="4/5", a2="1/10", scores=None, **kw):
    e = {"step": step, "acq1": F(a1), "acq2": F(a2), "scores": scores or {"f1": F(1), "f2": F(1, 2)}}
    e.update(kw)
    return e


def test_compare_end():
    want = {"step": 15, "acq1": "4/5", "acq2": "1/10", "scores": {"f1": "1", "f2": "1/2"}}
    assert RUN.compare_end(_end(), want)["equal"]
    assert not RUN.compare_end(_end(step=14), want)["equal"]
    assert not RUN.compare_end(_end(a2="1/5"), want)["equal"]
    c = RUN.compare_end(_end(scores={"f1": F(1), "f2": F(1, 3)}), want)
    assert not c["equal"] and c["differing_facts"] == ["f2"]
    assert not RUN.compare_end(_end(scores={"f1": F(1)}), want)["equal"]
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


@pytest.fixture
def sb10_tables(tiny, tmp_path):
    """SB10's table file of seed 101 (G4's layers, non-zero rows) and its record."""
    g = G.GrowModel(tiny, G.CONFIG["G4"]["layers"])
    try:
        with torch.no_grad():
            g.table(14)[3] = 0.25
        rec = G.save_tables(g, "GROW-s1-101", 15, tmp_path / "tables")
    finally:
        g.close()
    rec["sha256"] = G.file_sha256(rec["path"])
    return rec


def _ctx(contract, tiny, seed_rec, calls):
    g = LM.Guard(EST.FIRST_ESTIMATE, "SB11", now=_Clock().now, watchdog=False)
    g.start()
    return SimpleNamespace(contract=contract, guard=g, memory=LM.Memory("cpu"), device="cpu", log=calls.append,
                           shared={"config": dict(G.CONFIG["G4"]), "base": tiny,
                                   "sb10": {"for_sb11": {"seeds": {"101": seed_rec}}}})


def _seed10(tf, **kw):
    rec = {"name": "GROW-s1-101", "status": "DONE", "outcome": T.REACHED, "s_star": 15, "stop_step": 15,
           "switch_step": 12, "trained_to_stop": True,
           "end_check": {"step": 15, "acq1": "4/5", "acq1_measured": "0", "acq2": "1/10", "acq2_measured": "0",
                         "scores": {"f1": "0", "f2": "1/2"}},
           "tables_file": None if tf is None else {k: tf[k] for k in ("path", "sha256", "tables_sha256", "bytes")}}
    rec.update(kw)
    return rec


@pytest.fixture
def stubs(monkeypatch):
    """score_both returns the record `stubs["score"]`; training, the end check, the A6 records, the measurements and
    N's check are recorded (each tested elsewhere: grow.py, the smokes)."""
    seen = {"score": {"acq1": F(4, 5), "acq1_measured": F(0), "acq2": F(1, 10), "acq2_measured": F(0),
                      "scores": {"f1": F(0), "f2": F(1, 2)}}, "calls": []}

    def score_both(ctx, spec, model, step, op, out, kind="check_end"):
        seen["calls"].append(("score_both", spec.run, step, G.tables_sha256(model)))
        return dict(seen["score"])

    def train(ctx, grow, spec, sched, op, out, progress, names=None):
        seen["calls"].append(("train", spec.run, spec.stage, sched.switch_step))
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
    monkeypatch.setattr(GR, "grow_stats", lambda ctx, grow, ru, op, out: seen["calls"].append(("grow_stats", ru)))
    monkeypatch.setattr(R6, "measure", lambda ctx, grow, out, op: seen["calls"].append(("measure",)))
    monkeypatch.setattr(GR, "check_n", lambda ctx, op, out: seen["calls"].append(("check_n",)))
    return seen


def _unit(ctx):
    out = {"name": "GROW-101"}
    RUN.unit_seed(ctx, out, 101)
    return out


def test_unit_not_run_when_sb10_did_not_finish(contract, tiny, sb10_tables, stubs):
    for kw in ({"trained_to_stop": False, "status": "CUT"}, {"stop_step": None}, {"end_check": None}):
        out = _unit(_ctx(contract, tiny, _seed10(sb10_tables, **kw), []))
        assert out["status"] == R6.NOT_RUN and stubs["calls"] == []
    out = {"name": "GROW-202"}
    RUN.unit_seed(_ctx(contract, tiny, _seed10(sb10_tables), []), out, 202)     # no record of seed 202
    assert out["status"] == R6.NOT_RUN


def test_unit_tables_missing(contract, tiny, sb10_tables, stubs, tmp_path):
    for tf in (None, dict(sb10_tables, path=str(tmp_path / "gone.pt"))):
        out = _unit(_ctx(contract, tiny, _seed10(tf), []))
        assert out["status"] == RUN.TABLES_MISSING and stubs["calls"] == []
        assert not getattr(tiny, "_grow_attached", False)


def test_unit_tables_mismatch(contract, tiny, sb10_tables, stubs):
    out = _unit(_ctx(contract, tiny, _seed10(dict(sb10_tables, sha256="0" * 64)), []))
    assert out["status"] == RUN.TABLES_MISMATCH and "the file's sha256" in out["end"]
    assert out["stage1"]["tables_file"]["sha256_equal"] is False and stubs["calls"] == []
    assert set(out["seconds"]) == {"hash_file"}
    out = _unit(_ctx(contract, tiny, _seed10(dict(sb10_tables, tables_sha256="0" * 64)), []))
    assert out["status"] == RUN.TABLES_MISMATCH and "the loaded tables_sha256" in out["end"]
    assert out["stage1"]["tables_file"]["sha256_equal"] is True and stubs["calls"] == []
    stubs["score"]["scores"] = {"f1": F(0), "f2": F(1, 3)}                 # the scoring differs
    out = _unit(_ctx(contract, tiny, _seed10(sb10_tables), []))
    assert out["status"] == RUN.TABLES_MISMATCH and out["stage1"]["compare"]["differing_facts"] == ["f2"]
    assert [c[0] for c in stubs["calls"]] == ["score_both"]
    assert not getattr(tiny, "_grow_attached", False)


def test_unit_loads_sb10_tables_and_trains_stage_2(contract, tiny, sb10_tables, stubs):
    out = _unit(_ctx(contract, tiny, _seed10(sb10_tables), []))
    assert out["status"] == GR.DONE, out.get("end")
    st1 = out["stage1"]
    assert st1["tables_file"]["sha256_equal"] and st1["tables_file"]["tables_sha256_equal"] and \
        st1["compare"]["equal"]
    assert stubs["calls"][0] == ("score_both", "GROW-s1-101", 15, sb10_tables["tables_sha256"])
    assert stubs["calls"][1] == ("train", "GROW-s2-101", "GROW.stage2", None)          # a_0 0.10 < 0.20
    assert [c[0] for c in stubs["calls"]] == ["score_both", "train", "stage_end", "grow_stats", "measure", "check_n"]
    assert out["start"]["a0"] == F(1, 10) and out["end_check"]["acq2"] == F(4, 5) and out["stop_value"] == F(4, 5)
    assert (out["learning_rate"], out["weight_decay"], out["s_max"], out["target"]) == (1e-2, 0.0, 200, "Acq2")
    assert out["parts_done"] == ["stage1", "train"]
    assert {"hash_file", "load_tables"} <= set(out["seconds"])


def test_unit_zero_steps(contract, tiny, sb10_tables, stubs):
    stubs["score"].update(acq2=F(4, 5))
    rec = _seed10(sb10_tables)
    rec["end_check"] = dict(rec["end_check"], acq2="4/5")
    out = _unit(_ctx(contract, tiny, rec, []))
    assert out["status"] == GR.DONE and out["outcome"] == RUN.ZERO_STEPS and out["stop_step"] == 0
    assert [c[0] for c in stubs["calls"]] == ["score_both", "grow_stats", "measure", "check_n"]
    assert stubs["calls"][1] == ("grow_stats", {"0": 0, "7": 0, "14": 0, "21": 0})


# ------------------------------------------------------------------------------------------------ NO_CONFIG

def _sb9_copy(tmp_path, word):
    src = HERE.parent / "sb9" / "smoke" / AN9.RESULT_JSON
    if not src.exists():
        pytest.skip("%s not present" % src)
    rec = json.loads(src.read_text(encoding="utf-8"))
    rec["for_sb10"]["selection"] = {"word": word, "selected": None, "config": None, "why": "test"}
    p = tmp_path / "sb9_result.json"
    p.write_text(json.dumps(rec, ensure_ascii=False), encoding="utf-8")
    return p


def test_no_config_wrap_up(tmp_path, capsys):
    p = _sb9_copy(tmp_path, AN9.NO_CONFIG)
    out = tmp_path / "out"
    assert AN.main(["--no-config", str(p), "--out", str(out)]) == 0
    assert "verdict: GROW_FAIL" in capsys.readouterr().out
    text = (out / AN.RESULT_JSON).read_text(encoding="utf-8")
    assert text.split("\n", 1)[0] == AN.first_line(AN.FAIL)
    assert (out / AN.SUMMARY_MD).read_text(encoding="utf-8").startswith("SANDBOX：不是证据 · 判定：GROW_FAIL")
    res = json.loads(text)
    assert res["units"] == [] and res["analysis"]["verdict"]["failed"] == 1
    assert all(m["values"] is None for m in res["analysis"]["models"].values())
    assert AN.main([str(out / AN.RESULT_JSON)]) == 0 and "RESULT: PASS" in capsys.readouterr().out
    p.write_text(p.read_text(encoding="utf-8") + " ", encoding="utf-8")          # SB9's file changed afterwards
    with pytest.raises(SystemExit, match="differs from the result SB11 read"):
        AN.main([str(out / AN.RESULT_JSON)])


def test_no_config_refusals(tmp_path):
    with pytest.raises(SystemExit, match="not NO_CONFIG"):
        AN.no_config(_sb9_copy(tmp_path, AN9.SELECTED), tmp_path / "o", [])
    with pytest.raises(SystemExit, match="not NO_CONFIG"):
        AN.no_config(_sb9_copy(tmp_path, AN9.INCOMPLETE), tmp_path / "o", [])
    with pytest.raises(SystemExit, match="a smoke output; results/ takes the A100 result only"):
        AN.no_config(_sb9_copy(tmp_path, AN9.NO_CONFIG), AN.RESULTS_DIR, [])
    q = tmp_path / "x.json"
    q.write_text(json.dumps({"label": SD.SANDBOX_LABEL}), encoding="utf-8")
    with pytest.raises(SystemExit, match="is not SB9's result"):
        AN.no_config(q, tmp_path / "o", [])
    assert not (tmp_path / "o").exists() and not (AN.RESULTS_DIR / AN.RESULT_JSON).exists()


# ------------------------------------------------------------------------------------------------ smoke outputs

def _load(p):
    if not p.exists():
        pytest.skip("%s not present" % p)
    text = p.read_text(encoding="utf-8")
    return text, json.loads(text)


def test_smoke_output_when_present():
    text, res = _load(RUN.SMOKE_DIR / RUN.RESULT_JSON)
    word = res["analysis"]["verdict"]["word"]
    assert text.split("\n", 1)[0] == AN.first_line(word) and res["test_guard_refused"] == []
    assert (RUN.SMOKE_DIR / RUN.SUMMARY_MD).read_text(encoding="utf-8").startswith(
        "SANDBOX：不是证据 · 判定：%s" % word)
    by = {u["name"]: u for u in res["units"]}
    assert [by[n]["status"] for n in RUN.UNITS] == ["DONE", "DONE"]
    for n, s_star in (("GROW-101", 15), ("GROW-202", 6)):
        u = by[n]
        assert u["stage1"]["compare"]["equal"] and u["stage1"]["tables_file"]["sha256_equal"]
        assert u["stage1"]["tables_file"]["tables_sha256_equal"] and u["n_check"]["equal"]
        assert (u["outcome"], u["s_star"]) == (T.REACHED, s_star)
    rows = {r["model"]: r for r in res["analysis"]["a6"]}
    assert set(rows) == {"GROW-s1-101", "GROW-s1-202", "GROW-101", "GROW-202"}


@pytest.mark.parametrize("name", ["hard", "soft"])
def test_sim_smoke_outputs_when_present(name):
    _, res = _load(RUN.SIM_DIR / name / RUN.RESULT_JSON)
    assert {u["name"]: u["status"] for u in res["units"]} == EST.SIM_EXPECT["sb11"][name]
    assert res["analysis"]["verdict"]["word"] in (AN.FAIL, AN.INVALID)


def test_analysis_script_recomputes_the_smoke_outputs():
    for p in [RUN.SMOKE_DIR / RUN.RESULT_JSON] + [RUN.SIM_DIR / n / RUN.RESULT_JSON for n in ("hard", "soft")]:
        if not p.exists():
            pytest.skip("%s not present" % p)
        got = subprocess.run([sys.executable, str(HERE / "sb11_analysis.py"), str(p)], capture_output=True,
                             text=True)
        assert got.returncode == 0 and "RESULT: PASS" in got.stdout, got.stdout + got.stderr


def test_run_on_a100_commands():
    p = HERE / "RUN_ON_A100.md"
    if not p.exists():
        pytest.skip("RUN_ON_A100.md not written yet")
    text = p.read_text(encoding="utf-8")
    assert text.startswith(SD.SANDBOX_LABEL)
    assert "run_sb11.py" in text and "$WORK/sb11" in text and "metrix/sandbox/sb9/RUN_ON_A100.md" in text
    assert "--force" not in text and "push -f" not in text and "--tags" not in text
    for block in re.findall(r"```bash\n(.*?)```", text, flags=re.S):
        assert "<" not in block.replace("<<'EOF'", "").replace("2>&1", "") and "TODO" not in block and \
            "..." not in block, block[:80]
    assert 'git pull --no-rebase origin metrix-e2' in text
