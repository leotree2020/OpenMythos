"""SANDBOX：不是证据

Tests of SB17 (CPU only; no model weights). From the repository root:
  python -m pytest -v -p no:cacheprovider metrix/sandbox/sb17/test_sb17.py
(the smoke-output tests read metrix/sandbox/sb16/smoke/ and metrix/sandbox/sb17/smoke*/ when present; CONS's stream,
the check and stop rule on the schedule and on a small model, and the time rules are in
metrix/sandbox/sb16/test_sb16.py).

OWNER_MESSAGE.md part E2 for SB17:
- the verdict rules of part D on artificial values, every branch: the five words (CONS_BETTER by a lighter ruler and
  by dR >= +0.05 alone; CONS_WORSE by each of its four conditions; CONS_MIXED; CONS_SAME; INVALID), the values
  exactly on the lines (Acq 0.75; dR, dA = -0.05; dR = +0.05; a damage difference equal to its noise line, each
  ruler, both directions), the two-seed means, a missing item (INVALID, the missing items listed) and a measured
  item that already makes CONS_WORSE hold with something missing (CONS_WORSE); what cannot be decided with a ruler
  missing stays INVALID;
- where the values come from: a DIRECT seed whose replay differed has no values; a CONS seed cut before its
  evaluation has none; the first line of the result and of the summary;
- SB17's checks of SB16's record: refusals (no file, not an SB16 result, smoke against A100 and the reverse, outside
  the repository, not committed as it is, another device full name, other code, for_sb17 not the units', other
  rulers -- each key --, another N);
- the CONS unit: every check scores both batches whatever the schedule's kind; the stop record; a time limit keeps
  the trained steps; the smoke design walks the designed paths;
- the smoke outputs when present, the analysis recomputed by the script, the RUN_ON_A100.md commands.
"""
import copy
import hashlib
import json
import os
import subprocess
import sys
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace

import pytest

HERE = Path(__file__).resolve().parent
SB16 = HERE.parent / "sb16"
sys.path.insert(0, str(HERE))
sys.path.insert(1, str(SB16))

import run_sb17 as RUN                          # noqa: E402  (installs SB4's TEST guard in this process)
import run_sb6 as R6                            # noqa: E402
import run_sb16 as R16                          # noqa: E402
import sb16_estimate as EST                     # noqa: E402
import sb16_train as CT                         # noqa: E402
import sb17_analysis as AN                      # noqa: E402
import sb3_train as TR                          # noqa: E402
import sb4_limits as LM                         # noqa: E402
import sb6_data as SDD                          # noqa: E402
import test_sb16 as T16                         # noqa: E402  (the schedule walk and the manual checks)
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
    assert RUN.UNITS == EST.ORDER["sb17"] == ("CONS-101", "CONS-202")
    assert RUN.CODE_DIRS == (HERE, SB16, SB16.parent / "sb6", SB16.parent / "sb4")
    RUN.check_smoke_design()


def test_the_rules_are_the_messages():
    assert AN.WORDS == ("CONS_BETTER", "CONS_WORSE", "CONS_MIXED", "CONS_SAME", "INVALID")
    assert (AN.LEARN_MIN, AN.ACQ_MARGIN) == (F(3, 4), F(1, 20))
    assert [(k, str(v)) for k, v, _ in AN.DAMAGE] == [("d1_diff", "111/2000"), ("d2prime_drop", "3/100"),
                                                     ("gsm8k_drop", "1/20"), ("ifeval_loose_drop", "3/50")]
    assert [float(v) for _, v, _ in AN.DAMAGE] == [0.0555, 0.03, 0.05, 0.06]
    assert AN.first_line("CONS_SAME") == '{"label": "SANDBOX：不是证据", "verdict": "CONS_SAME",'


# ------------------------------------------------------------------------------------------------ the verdict

BASE = {"acq1": F(4, 5), "acq2": F(4, 5), "d1_diff": 0.5, "d2prime_drop": F(1, 100), "gsm8k_drop": F(1, 10),
        "ifeval_loose_drop": F(1, 10)}
LINES = {k: v for k, v, _ in AN.DAMAGE}


def _both(direct=None, cons=None, per_seed=None):
    """(direct, cons): BASE for both seeds of both procedures, with the changes {key: value} applied to both seeds
    of DIRECT / CONS; per_seed: {(procedure, seed): {key: value} or None (no values at all)}."""
    d = {s: dict(BASE, **(direct or {})) for s in AN.SEEDS}
    c = {s: dict(BASE, **(cons or {})) for s in AN.SEEDS}
    for (p, s), ch in (per_seed or {}).items():
        tgt = d if p == "DIRECT" else c
        tgt[s] = None if ch is None else dict(tgt[s], **ch)
    return d, c


def word(direct=None, cons=None, per_seed=None):
    return AN.verdict(*_both(direct, cons, per_seed))


def test_equal_procedures_are_cons_same():
    v = word()
    assert v["word"] == AN.SAME_WORD and v["learned"] is True and v["dR"] == 0 and v["dA"] == 0
    assert set(v["readings"].values()) == {AN.SAME} and v["missing"] == 0 and v["listed"] == []
    assert len(v["items"]) == 4 + 2 + 4 and [i["rule"] for i in v["items"]] == ["D3"] * 4 + ["D1"] * 2 + ["D2"] * 4


@pytest.mark.parametrize("key", list(LINES))
def test_each_ruler_lighter_gives_cons_better(key):
    line = LINES[key]
    more = float(line) + 0.001 if key == "d1_diff" else line + F(1, 1000)
    v = word(cons={key: BASE[key] - more})
    assert v["word"] == AN.BETTER and v["readings"][key] == AN.LIGHTER
    assert [r for k, r in v["readings"].items() if k != key] == [AN.SAME] * 3


def test_dr_alone_gives_cons_better_and_da_alone_does_not():
    assert word(cons={"acq1": BASE["acq1"] + F(1, 10)})["word"] == AN.BETTER
    # exactly +0.05 counts
    v = word(cons={"acq1": BASE["acq1"] + F(1, 20)})
    assert v["word"] == AN.BETTER and v["dR"] == F(1, 20)
    assert word(cons={"acq1": BASE["acq1"] + F(49, 1000)})["word"] == AN.SAME_WORD
    # the message names dR only: a higher Acq2 alone is CONS_SAME
    assert word(cons={"acq2": BASE["acq2"] + F(1, 10)})["word"] == AN.SAME_WORD


@pytest.mark.parametrize("key", list(LINES))
def test_each_ruler_heavier_alone_gives_cons_worse(key):
    line = LINES[key]
    more = float(line) + 0.001 if key == "d1_diff" else line + F(1, 1000)
    v = word(cons={key: BASE[key] + more})
    assert v["word"] == AN.WORSE and v["readings"][key] == AN.HEAVIER and len(v["worse"]) == 1
    # even with a higher Acq1
    assert word(cons={key: BASE[key] + more, "acq1": F(19, 20)})["word"] == AN.WORSE


@pytest.mark.parametrize("key", list(LINES))
def test_a_difference_exactly_on_the_noise_line_is_same(key):
    line = float(LINES[key]) if key == "d1_diff" else LINES[key]
    base = 0.0 if key == "d1_diff" else BASE[key]
    for direct, cons in (({key: base + line}, {key: base}), ({key: base}, {key: base + line})):
        v = word(direct=direct, cons=cons)
        assert v["readings"][key] == AN.SAME and v["word"] == AN.SAME_WORD, (key, direct)
    assert AN.reading(line, 0 * line, line) == AN.SAME and AN.reading(0 * line, line, line) == AN.SAME
    assert AN.reading(line * 2, 0 * line, line) == AN.LIGHTER and AN.reading(0 * line, line * 2, line) == AN.HEAVIER


def test_lighter_and_heavier_is_cons_mixed():
    v = word(cons={"d1_diff": BASE["d1_diff"] - 0.1, "gsm8k_drop": BASE["gsm8k_drop"] + F(6, 100)})
    assert v["word"] == AN.MIXED
    assert (v["readings"]["d1_diff"], v["readings"]["gsm8k_drop"]) == (AN.LIGHTER, AN.HEAVIER)
    # mixed needs learned, dR and dA: otherwise CONS_WORSE
    ch = {"d1_diff": BASE["d1_diff"] - 0.1, "gsm8k_drop": BASE["gsm8k_drop"] + F(6, 100)}
    assert word(cons=dict(ch, acq2=F(74, 100)))["word"] == AN.WORSE
    assert word(cons=dict(ch, acq1=F(76, 100)), direct={"acq1": F(9, 10)})["word"] == AN.WORSE
    # a lighter ruler with dR >= +0.05 and a heavier one is still mixed
    assert word(cons=dict(ch, acq1=F(9, 10)))["word"] == AN.MIXED


def test_learned_on_the_line_and_below():
    assert word(direct={"acq1": F(3, 4), "acq2": F(3, 4)}, cons={"acq1": F(3, 4), "acq2": F(3, 4)})["word"] == \
        AN.SAME_WORD
    for seed in AN.SEEDS:
        for key in ("acq1", "acq2"):
            v = word(direct={key: F(3, 4)}, cons={key: F(3, 4)}, per_seed={("CONS", seed): {key: F(749, 1000)}})
            assert v["word"] == AN.WORSE and v["learned"] is False and "学会不成立" in v["worse"][0]
            assert abs(v["dR" if key == "acq1" else "dA"]) < F(1, 20)          # only "learned" fails here
    # learned is per seed, not the mean: 0.74 and 0.90 is not learned
    v = word(per_seed={("CONS", 101): {"acq1": F(74, 100)}, ("CONS", 202): {"acq1": F(9, 10)}})
    assert v["word"] == AN.WORSE and v["learned"] is False


def test_dr_and_da_on_the_line_and_below():
    hi = F(9, 10)
    for key, name in (("acq1", "dR"), ("acq2", "dA")):
        v = word(direct={key: hi}, cons={key: hi - F(1, 20)})
        assert v[name] == F(-1, 20) and v["word"] == AN.SAME_WORD               # exactly -0.05: not worse
        v = word(direct={key: hi}, cons={key: hi - F(51, 1000)})
        assert v["word"] == AN.WORSE and len(v["worse"]) == 1 and "< −0.05" in v["worse"][0]
    # the means of the two seeds decide: -0.12 in one seed and +0.02 in the other is -0.05
    v = word(direct={"acq1": hi}, per_seed={("CONS", 101): {"acq1": hi - F(12, 100)},
                                            ("CONS", 202): {"acq1": hi + F(2, 100)}})
    assert v["dR"] == F(-1, 20) and v["word"] == AN.SAME_WORD


def test_the_rulers_are_two_seed_means():
    # GSM8K: CONS worse by 0.12 in seed 101 and equal in seed 202: the mean difference 0.06 > 0.05: heavier
    v = word(per_seed={("CONS", 101): {"gsm8k_drop": BASE["gsm8k_drop"] + F(12, 100)}})
    assert v["readings"]["gsm8k_drop"] == AN.HEAVIER and v["word"] == AN.WORSE
    # by 0.10 in one seed only: the mean difference 0.05 is on the line: same
    v = word(per_seed={("CONS", 101): {"gsm8k_drop": BASE["gsm8k_drop"] + F(10, 100)}})
    assert v["readings"]["gsm8k_drop"] == AN.SAME and v["word"] == AN.SAME_WORD
    item = [i for i in v["items"] if "GSM8K" in i["item"]][0]
    assert item["value"] == F(-1, 20) and item["cons_mean"] == F(3, 20) and item["direct_mean"] == F(1, 10)


@pytest.mark.parametrize("who", [("DIRECT", 101), ("DIRECT", 202), ("CONS", 101), ("CONS", 202)])
def test_a_missing_model_is_invalid(who):
    d, c = _both(per_seed={who: None})
    v = AN.verdict(d, c, {who: "why it is missing"})
    assert v["word"] == AN.INVALID and v["missing"] >= 6 and v["listed"] == v["missing_listed"]
    assert all("why it is missing" in x for x in v["listed"])
    assert v["learned"] is (None if who[0] == "CONS" else True)


@pytest.mark.parametrize("key", ["acq1", "acq2"] + list(LINES))
def test_a_missing_value_is_invalid(key):
    v = word(per_seed={("CONS", 202): {key: None}})
    assert v["word"] == AN.INVALID and len(v["listed"]) == (2 if key.startswith("acq") else 1)
    v = word(per_seed={("DIRECT", 101): {key: None}})
    assert v["word"] == AN.INVALID and len(v["listed"]) == 1


def test_a_measured_item_that_makes_worse_holds_with_something_missing():
    # learned fails in the measured seed; the other CONS seed is missing
    v = word(per_seed={("CONS", 101): {"acq2": F(1, 2)}, ("CONS", 202): None})
    assert v["word"] == AN.WORSE and v["missing"] > 0 and v["missing_listed"] and v["listed"] == v["worse"]
    # dR < -0.05 measured; IFEval missing in one model
    v = word(cons={"acq1": F(3, 4)}, direct={"acq1": F(9, 10)}, per_seed={("DIRECT", 202): {"ifeval_loose_drop": None}})
    assert v["word"] == AN.WORSE and v["missing"] == 1
    # a heavier ruler with another ruler missing: the missing one could be lighter (CONS_MIXED): INVALID
    v = word(cons={"gsm8k_drop": BASE["gsm8k_drop"] + F(1, 10)}, per_seed={("CONS", 202): {"ifeval_loose_drop": None}})
    assert v["word"] == AN.INVALID and v["readings"]["gsm8k_drop"] == AN.HEAVIER
    # a lighter ruler with another ruler missing: INVALID (not CONS_BETTER)
    v = word(cons={"d1_diff": 0.0}, per_seed={("DIRECT", 101): {"d2prime_drop": None}})
    assert v["word"] == AN.INVALID


def test_every_word_is_reachable_and_nothing_else():
    seen = {word()["word"], word(cons={"d1_diff": 0.0})["word"], word(cons={"d1_diff": 1.0})["word"],
            word(cons={"d1_diff": 0.0, "d2prime_drop": F(1, 10)})["word"], word(per_seed={("CONS", 101): None})["word"]}
    assert seen == set(AN.WORDS)


def test_values_read_from_json_strings_give_the_same_verdict():
    d, c = _both(cons={"d1_diff": 0.0, "acq1": F(17, 20)})
    as_json = lambda x: json.loads(json.dumps(AN.AN6._plain(x)))    # noqa: E731
    d2 = {int(k): v for k, v in as_json(d).items()}
    c2 = {int(k): v for k, v in as_json(c).items()}
    assert AN.AN6._plain(AN.verdict(d2, c2)) == AN.AN6._plain(AN.verdict(d, c))


# ------------------------------------------------------------------------------------------------ the sources

def _sb16_smoke():
    p = RUN.SB16_SMOKE
    if not p.exists():
        pytest.skip("no SB16 smoke output %s" % p)
    return json.loads(p.read_text(encoding="utf-8"))


def _sb17_smoke():
    p = RUN.SMOKE_DIR / RUN.RESULT_JSON
    if not p.exists():
        pytest.skip("no smoke output %s" % p)
    return json.loads(p.read_text(encoding="utf-8"))


def test_a_direct_seed_whose_replay_differed_has_no_values():
    rec16, res = _sb16_smoke(), _sb17_smoke()
    res.pop("analysis")
    ms = AN.models(res, rec16)
    assert all(m["values"] is not None and m["why"] is None for m in ms.values())
    bad = copy.deepcopy(rec16)
    u = bad["units"][1]
    u["status"], u["compare"]["equal"], u["compare"]["differing_facts"] = "REPLAY_MISMATCH", False, ["x"]
    bad["for_sb17"] = AN.AN16.for_sb17(bad)
    ms = AN.models(res, bad)
    assert ms[("DIRECT", 202)]["values"] is None and "REPLAY_MISMATCH" in ms[("DIRECT", 202)]["why"]
    assert ms[("DIRECT", 101)]["values"] is not None
    v = AN.judge(res, bad)
    assert v["word"] in (AN.INVALID, AN.WORSE) and any("REPLAY_MISMATCH" in x for x in v["missing_listed"])
    # the smoke's CONS is "not learned" (a random model): make it learned to see INVALID
    good = copy.deepcopy(res)
    for u in good["units"]:
        u["evaluation"]["summary"].update(acq1="4/5", acq2="4/5")
    assert AN.judge(good, bad)["word"] == AN.INVALID
    assert AN.training(res, bad)["DIRECT"]["202"]["status"] == "REPLAY_MISMATCH"


def test_a_cons_seed_cut_before_its_evaluation_has_no_values():
    rec16, res = _sb16_smoke(), _sb17_smoke()
    res.pop("analysis")
    cut = copy.deepcopy(res)
    u = cut["units"][1]
    u.update(status="CUT", end="time limit: x", evaluation=None, d2prime=None)
    u.pop("gsm8k", None), u.pop("ifeval", None)
    for x in cut["units"]:
        if x["name"] == "CONS-101":
            x["evaluation"]["summary"].update(acq1="4/5", acq2="4/5")
    ms = AN.models(cut, rec16)
    assert ms[("CONS", 202)]["values"] is None and "CUT" in ms[("CONS", 202)]["why"]
    v = AN.judge(cut, rec16)
    assert v["word"] == AN.INVALID and any("CONS-202" in x for x in v["listed"])
    text = AN.summary_md(cut, AN.analyze(cut, rec16), None)
    assert text.startswith("SANDBOX：不是证据 · 判定：INVALID\n") and "缺失的项" in text
    assert json.loads(AN.result_text(cut, AN.analyze(cut, rec16)))["verdict"] == AN.INVALID
    # a CONS seed cut during GSM8K: its Acq and D1 are measured, the generation rulers missing
    part = copy.deepcopy(res)
    part["units"][1].update(status="CUT", end="time limit: y")
    part["units"][1]["gsm8k"]["rows"] = part["units"][1]["gsm8k"]["rows"][:3]
    vals = AN.models(part, rec16)[("CONS", 202)]["values"]
    assert vals["acq1"] is not None and vals["gsm8k_drop"] is None and vals["d2prime_drop"] is not None


def test_side_rows_are_the_existing_records():
    rows = AN.side_rows()
    assert len(rows) == 5 and [lb.split("（")[0] for lb, _, _ in rows] == [
        "SB7 DIET 阶段 2 终点 种子 101", "SB7 DIET 阶段 2 终点 种子 202", "E2B F-seq-101", "E2B F-seq-202", "E2B RAG"]
    assert (rows[0][1]["acq1"], rows[0][1]["acq2"]) == (F(197, 240), F(3, 4)) and rows[0][2] is not None
    assert (rows[2][1]["acq1"], rows[2][1]["acq2"]) == (F(13, 24), F(97, 120))
    assert rows[2][1]["d1_diff"] == pytest.approx(0.6858, abs=1e-4)
    assert (rows[4][1]["acq1"], rows[4][1]["acq2"]) == (F(233, 240), F(77, 80)) and rows[4][1]["d1_diff"] is None


def test_n_start_is_the_minimum_of_ns_two_values():
    st = RUN.n_start(False)
    assert (st["n_acq1"], st["n_acq2"], st["a0"]) == (F(11, 48), F(61, 240), F(11, 48))
    assert st["a0"] < CT.CONS_THRESHOLD
    assert RUN.n_start(True)["a0"] == RUN.SMOKE_A0 == F(1, 5)


# ------------------------------------------------------------------------------------------------ SB16's record

def _write(tmp_path, rec, name="sb16_result.json"):
    p = tmp_path / name
    p.write_text(json.dumps(rec, ensure_ascii=False), encoding="utf-8")
    return p


OK = lambda rel: (True, None)       # noqa: E731


def test_read_sb16_accepts_the_smoke_record_and_refuses_what_is_wrong(tmp_path, monkeypatch):
    rec = _sb16_smoke()
    got = RUN.read_sb16(RUN.SB16_SMOKE, True, "cpu (smoke)")
    assert got["sha256"] == hashlib.sha256(RUN.SB16_SMOKE.read_bytes()).hexdigest() and got["record"] == rec
    with pytest.raises(SystemExit, match="does not exist"):
        RUN.read_sb16(tmp_path / "none.json", True, "x")
    for bad in ({k: v for k, v in rec.items() if k != "for_sb17"}, dict(rec, label="x"),
                {k: v for k, v in rec.items() if k != "rulers"}):
        with pytest.raises(SystemExit, match="not an SB16 result"):
            RUN.read_sb16(_write(tmp_path, bad), True, "x")
    # a smoke output in the A100 run, an A100 result in the smoke
    with pytest.raises(SystemExit, match="is a smoke output, this run is the A100 run"):
        RUN.read_sb16(RUN.SB16_SMOKE, False, "x")
    a100 = dict(rec, smoke=None)
    a100["for_sb17"] = dict(rec["for_sb17"], smoke=None)
    with pytest.raises(SystemExit, match="is an A100 result, this run is a smoke"):
        RUN.read_sb16(_write(tmp_path, a100), True, "x")
    # the A100 run: inside the repository, committed as it is, the same device full name
    with pytest.raises(SystemExit, match="outside the repository"):
        RUN.read_sb16(_write(tmp_path, a100), False, "cpu (smoke)")
    monkeypatch.setattr(RUN, "REPO", tmp_path.resolve())
    p = _write(tmp_path, a100)
    with pytest.raises(SystemExit, match="not committed as it is in origin/metrix-e2"):
        RUN.read_sb16(p, False, "cpu (smoke)", committed=lambda rel: (False, "origin/metrix-e2"))
    with pytest.raises(SystemExit, match="the same device full name"):
        RUN.read_sb16(p, False, "NVIDIA A100-SXM4-80GB", committed=OK)
    assert RUN.read_sb16(p, False, "cpu (smoke)", committed=OK)["record"]["smoke"] is None


def test_read_sb16_refuses_other_code_and_a_for_sb17_that_is_not_the_units(tmp_path, monkeypatch):
    rec = _sb16_smoke()
    other = copy.deepcopy(rec)
    other["code_sha256"]["sb16/sb16_train.py"] = "0" * 64
    with pytest.raises(SystemExit, match="other code than this run's in sb16/sb16_train.py"):
        RUN.read_sb16(_write(tmp_path, other), True, "x")
    other = copy.deepcopy(rec)
    del other["code_sha256"]["metrix_e2b/train.py"]
    with pytest.raises(SystemExit, match="metrix_e2b/train.py"):
        RUN.read_sb16(_write(tmp_path, other), True, "x")
    # the hashes cover the training, the rulers' code and E2B's source; test files are not compared
    now = RUN.code_now()
    assert {"sb16/run_sb16.py", "sb16/sb16_train.py", "sb6/run_sb6.py", "sb4/sb4_eval.py", "sb3/sb3_train.py",
            "metrix_e2b/train.py", "metrix_e2b/evaluate.py", "metrix_e2b/streams.py"} <= set(now)
    assert not any(k.split("/", 1)[1].startswith("test_sb") for k in now) and "metrix_e2b/test_data.py" in now
    other = copy.deepcopy(rec)
    other["for_sb17"]["seeds"]["202"]["missing"] = True
    with pytest.raises(SystemExit, match="for_sb17 does not match"):
        RUN.read_sb16(_write(tmp_path, other), True, "x")
    other = copy.deepcopy(rec)
    other["units"][0]["status"] = "REPLAY_MISMATCH"             # the units say missing, for_sb17 does not
    with pytest.raises(SystemExit, match="for_sb17 does not match"):
        RUN.read_sb16(_write(tmp_path, other), True, "x")


def test_committed_as_is(monkeypatch, tmp_path):
    monkeypatch.setattr(RUN, "REPO", tmp_path)
    (tmp_path / "f.json").write_bytes(b"abc")
    refs = []

    def run(cmd, capture_output):
        refs.append(cmd[-1])
        return SimpleNamespace(returncode=0, stdout=b"abc" if cmd[-1].startswith("HEAD:") else b"abd")
    monkeypatch.setattr(subprocess, "run", run)
    assert RUN.committed_as_is("f.json") == (False, "origin/metrix-e2")
    assert refs == ["HEAD:f.json", "origin/metrix-e2:f.json"]
    monkeypatch.setattr(subprocess, "run", lambda cmd, capture_output: SimpleNamespace(returncode=0, stdout=b"abc"))
    assert RUN.committed_as_is("f.json") == (True, None)
    monkeypatch.setattr(subprocess, "run", lambda cmd, capture_output: SimpleNamespace(returncode=128, stdout=b""))
    assert RUN.committed_as_is("f.json") == (False, "HEAD")


def test_rulers_must_be_the_same_in_every_key():
    rec = _sb16_smoke()
    rulers = rec["rulers"]
    assert RUN.check_sb16_rulers(rec, rulers, None, True)
    assert set(rulers) == {"evaluation_parts", "eval_facts_sha256", "eval_facts", "d2_items_sha256", "d2_items",
                           "d2prime", "gsm8k_rows_sha256", "gsm8k_rows", "ifeval_keys_sha256", "ifeval_keys",
                           "max_new_tokens", "gen_batch", "inputs_sha256", "n_reference", "n_reference_sha256"}
    for key in rulers:
        mine = copy.deepcopy(rulers)
        mine[key] = "other"
        with pytest.raises(SystemExit, match="rulers differ from this run's in %s" % key):
            RUN.check_sb16_rulers(rec, mine, None, True)
    with pytest.raises(SystemExit, match="rulers differ"):
        RUN.check_sb16_rulers(dict(rec, rulers=None), rulers, None, True)
    # the A100 run: SB16's N is E2B's N
    a100 = dict(rec, n=dict(rec["n"], state_sha256="a" * 64))
    assert RUN.check_sb16_rulers(a100, rulers, "a" * 64, False)
    with pytest.raises(SystemExit, match="N state_sha256"):
        RUN.check_sb16_rulers(a100, rulers, "b" * 64, False)


# ------------------------------------------------------------------------------------------------ the unit

class FakeClock:
    def __init__(self):
        self.t = 0.0

    def now(self):
        return self.t


def _ctx(contract):
    c = FakeClock()
    g = LM.Guard(EST.FIRST_ESTIMATE, "SB17", now=c.now, watchdog=False)
    g.start()
    logs = []
    return SimpleNamespace(contract=contract, guard=g, memory=LM.Memory("cpu"), device="cpu", mode=T16.MODE,
                           seqs={"batch1": [[1]] * 3, "batch2": [[1]] * 3}, log=logs.append, write=None, logs=logs,
                           shared={"start": {"a0": F(11, 48), "a0_from": "test"}})


def test_every_check_scores_both_batches(contract, monkeypatch):
    kinds = []

    def check(ctx, spec, event):
        kinds.append((event["step"], event["check_kind"], spec.target))
        return {"check_kind": event["check_kind"], "acq1": F(1, 2), "acq2": F(1, 4), "scores": {"a": F(1)},
                "_qa": {}}
    monkeypatch.setattr(TR, "acquisition_check", check)
    ctx, out = _ctx(contract), {"name": "CONS-101", "checks": [], "seconds": {}, "memory": {}}
    op = LM.operation(ctx.guard, ctx.memory, out["seconds"], out["memory"])
    h = RUN.check_handler(ctx, CT.cons_spec(contract, 101), op, out)
    r6 = h({"kind": "check", "check_kind": T.COARSE, "step": 6, "model": None, "spec": None})
    r9 = h({"kind": "check", "check_kind": T.FINE, "step": 9, "model": None, "spec": None})
    assert kinds == [(6, T.COARSE, None), (9, T.COARSE, None)]          # both batches, whatever the schedule's kind
    assert (r6["schedule_kind"], r9["schedule_kind"]) == ("every 6 steps", "every 3 steps")
    assert CT.cons_value(r9) == F(1, 4) and set(out["seconds"]) == {"check_coarse"}
    assert [c["step"] for c in out["checks"]] == [6, 9] and "scores" not in out["checks"][0]


@pytest.fixture
def fakes(monkeypatch):
    calls = {"train": [], "measure": 0}

    class Model:
        pass
    monkeypatch.setattr(R6, "load_n", lambda ctx, op, out: Model())

    def train(model, seqs, spec, contract, mode, device, **kw):
        calls["train"].append((spec.stage, spec.steps, tuple(spec.parts), kw["sched"], kw["step_kind"]))
        return {"steps_run": 18, "outcome": T.REACHED, "s_star": 18, "stop_step": 18, "switch_step": 12,
                "fact_tokens": 1, "wall_seconds": 0.0, "trainable": 1, "log": [],
                "checks": [{"step": 18, "acq1": F(17, 20), "acq2": F(4, 5), "scores": {"a": F(1)},
                            "schedule_kind": "every 3 steps"}]}
    monkeypatch.setattr(CT, "train_f", train)

    def measure(ctx, model, out, op):
        calls["measure"] += 1
        out["evaluation"] = {"summary": {"acq1": "4/5", "acq2": "4/5"}}
    monkeypatch.setattr(R6, "measure", measure)
    return calls


def test_unit_trains_once_from_n_and_measures_at_the_stop(contract, fakes):
    ctx, out = _ctx(contract), {}
    RUN.unit_seed(ctx, out, 101)
    (stage, steps, parts, sched, kind), = fakes["train"]
    assert (stage, steps, parts, kind) == ("CONS", 300, (("stage1", 6), ("stage2", 6)), "step_F12")
    assert (sched.c.coarse, sched.c.fine, sched.threshold, sched.c.stop_level, sched.s_max) == (
        6, 3, F(2, 5), F(4, 5), 300)
    assert out["status"] == "DONE" and fakes["measure"] == 1 and out["start"]["a0"] == F(11, 48)
    assert (out["outcome"], out["switch_step"], out["stop_step"], out["stop_value"]) == (T.REACHED, 12, 18, F(4, 5))
    assert out["sentences"] == {"steps": 18, "per_step": 12, "sentences": 216, "batch1": 108, "batch2": 108}
    assert out["end_check"]["acq1"] == F(17, 20) and out["end_check"]["step"] == 18
    assert out["rule"]["threshold"] == F(2, 5) and out["rule"]["fine"] == 3


def test_time_limit_in_the_training_keeps_the_steps(contract, fakes, monkeypatch):
    def train(model, seqs, spec, contract, mode, device, **kw):
        kw["progress"].update(trained=40, schedule=kw["sched"])
        raise LM.TimeLimit("check not started")
    monkeypatch.setattr(CT, "train_f", train)
    ctx, units_out = _ctx(contract), []
    end = R6.run_units(ctx, units_out, [("CONS-101", lambda c, o: RUN.unit_seed(c, o, 101)),
                                        ("CONS-202", lambda c, o: RUN.unit_seed(c, o, 202))])
    assert [u["status"] for u in units_out] == ["CUT", "NOT_RUN"] and end.startswith("time limit during CONS-101")
    assert units_out[0]["steps_run"] == 40 and units_out[0]["sentences"]["sentences"] == 480
    assert fakes["measure"] == 0 and units_out[0]["evaluation"] is None


def test_smoke_design_walks_the_designed_paths(contract):
    for name, (outcome, sw, stop, n_checks) in RUN.SMOKE_EXPECT.items():
        d = RUN.SMOKE_DESIGN[name]
        vals = {q: (F(d["batch1"](q), 100), F(d["batch2"](q), 100)) for q in range(1, 301)}
        got = T16.walk(contract, vals, a0=RUN.SMOKE_A0)
        assert got[:3] == (outcome, sw, stop) and len(got[4]) == n_checks, name
    # the design holds the branches "only one batch at 0.40" (step 6) and "only one batch at 0.80" (step 15)
    d = RUN.SMOKE_DESIGN["CONS-101"]
    assert (d["batch1"](6), d["batch2"](6)) == (30, 50) and (d["batch1"](15), d["batch2"](15)) == (85, 60)


# ------------------------------------------------------------------------------------------------ outputs

def test_smoke_output_when_present():
    p = RUN.SMOKE_DIR / RUN.RESULT_JSON
    res = _sb17_smoke()
    text = p.read_text(encoding="utf-8")
    word_ = res["analysis"]["verdict"]["word"]
    assert text.split("\n", 1)[0] == '{"label": "SANDBOX：不是证据", "verdict": "%s",' % word_
    assert res["verdict"] == word_ == AN.WORSE and res["smoke"] and res["exit_code"] == 0
    summ = (RUN.SMOKE_DIR / RUN.SUMMARY_MD).read_text(encoding="utf-8")
    assert summ.split("\n", 1)[0] == "SANDBOX：不是证据 · 判定：%s" % word_
    assert [u["status"] for u in res["units"]] == ["DONE", "DONE"] and res["test_guard_refused"] == []
    for u in res["units"]:
        outcome, sw, stop, n_checks = RUN.SMOKE_EXPECT[u["name"]]
        assert (u["outcome"], u["switch_step"], u["stop_step"], len(u["checks"])) == (outcome, sw, stop, n_checks)
        assert all(c["batches"] == ["batch1", "batch2"] and "acq1" in c and "acq2" in c for c in u["checks"])
        assert u["end_check"]["step"] == stop and u["sentences"]["sentences"] == 12 * stop
        assert all([b for b, _ in e["rows"]] == ["batch1"] * 6 + ["batch2"] * 6 for e in u["log"])
        assert len(u["log"]) == stop and set(u["seconds"]) >= {"load", "step_F12", "check_coarse", "evaluation",
                                                              "d2prime", "gen_gsm8k", "gen_ifeval"}
        assert "check_end" not in u["seconds"] and "check_fine" not in u["seconds"]
        assert {"train", "evaluation", "d2prime", "gsm8k", "ifeval"} <= set(u["parts_done"])
    assert res["sb16"]["sha256"] == hashlib.sha256(RUN.SB16_SMOKE.read_bytes()).hexdigest()
    assert res["rulers"] == _sb16_smoke()["rulers"]
    an = res["analysis"]
    assert an["training"]["CONS"]["total"]["sentences"] == 12 * (18 + 12)
    assert an["training"]["DIRECT"]["total"]["steps"] == sum(sum(x) for x in R16.SMOKE_STOPS.values())
    assert set(an["intervals"]) == {"CONS-101", "CONS-202"} and set(an["direct_intervals"]) == {"DIRECT-101",
                                                                                              "DIRECT-202"}


@pytest.mark.parametrize("name", ["hard", "soft"])
def test_sim_smoke_outputs_when_present(name):
    p = RUN.SIM_DIR / name / RUN.RESULT_JSON
    if not p.exists():
        pytest.skip("no smoke output %s" % p)
    res = json.loads(p.read_text(encoding="utf-8"))
    assert {x["name"]: x["status"] for x in res["units"]} == EST.SIM_EXPECT["sb17"][name]
    _, end = EST.simulate(EST.sim_ops("sb17", name), "sb17")
    assert res["gpu_seconds"] == pytest.approx(end)
    v = res["analysis"]["verdict"]
    assert res["verdict"] == v["word"] and v["word"] in (AN.WORSE, AN.INVALID) and v["missing"] > 0
    assert any("CONS-202" in x for x in v["missing_listed"])


def test_analysis_script_recomputes_the_smoke_outputs():
    for d in (RUN.SMOKE_DIR, RUN.SIM_DIR / "hard", RUN.SIM_DIR / "soft"):
        p = d / RUN.RESULT_JSON
        if not p.exists():
            pytest.skip("no smoke output %s" % p)
        got = subprocess.run([sys.executable, str(HERE / "sb17_analysis.py"), str(p)], cwd=str(SD.REPO_ROOT),
                             capture_output=True, text=True, env={k: v for k, v in os.environ.items()
                                                                   if k != "PYTHONPATH"})
        assert got.returncode == 0 and "RESULT: PASS" in got.stdout, got.stdout + got.stderr


def test_summary_renders_from_the_json_also_as_an_a100_result():
    res, rec16 = _sb17_smoke(), _sb16_smoke()
    an = res.pop("analysis")
    assert AN.summary_md(res, an, res["smoke"]) == (RUN.SMOKE_DIR / RUN.SUMMARY_MD).read_text(encoding="utf-8")
    res["smoke"] = None
    for u in res["units"]:
        u["evaluation"]["summary"].update(acq1="4/5", acq2="4/5")
    for u in rec16["units"]:
        u["evaluation"]["summary"].update(acq1="7/10", acq2="4/5")
    an = AN.analyze(res, rec16)
    text = AN.summary_md(res, an, None)
    assert an["verdict"]["word"] == AN.BETTER and text.startswith("SANDBOX：不是证据 · 判定：CONS_BETTER\n")
    for s in ("判定表", "两种做法的训练量", "E2B F-seq-101", "E2B RAG", "SB7 DIET", "DIRECT-202", "CONS-202", "ΔR", "ΔA",
              "IFEval loose 下降", "0.0555"):
        assert s in text, s
    assert "冒烟" not in text


def test_run_on_a100_commands():
    p = HERE / "RUN_ON_A100.md"
    if not p.exists():
        pytest.skip("RUN_ON_A100.md not written yet")
    AN.allow_rag_record()                       # the record table lists rag_dev_record.json (read as run_sb17 reads it)
    text = T16.check_manual(p, ("run_sb17.py --inputs", "sb17_analysis.py", "sb16_result.json"))
    assert "--smoke" not in "".join(T16.re.findall(r"```bash\n(.*?)```", text, flags=T16.re.S))
