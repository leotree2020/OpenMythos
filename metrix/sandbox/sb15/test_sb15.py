"""SANDBOX：不是证据

Tests of SB15 (metrix/sandbox/sb15/OWNER_MESSAGE.md item 6).

  SB15_INPUTS=DIR SB15_WORK=DIR python -m pytest -q metrix/sandbox/sb15/test_sb15.py

Without the two variables only the rule tests run (buckets, the reading rule, the token categories, the hit counts
on hand-made values); with them (the inputs of sb3_data.py fetch and a work directory outside the repository) also:
the dictionary hash against sb12_result.json, the QA input sequences against the evaluation path token for token
(no weights: the sequences are built by the tokenizer only), the hit counts against grow2.lookup, the TEST guard.
"""
import json
import os
import sys
from fractions import Fraction as F
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import sb15_analysis as A                               # noqa: E402

INPUTS, WORK = os.environ.get("SB15_INPUTS"), os.environ.get("SB15_WORK")
needs_inputs = pytest.mark.skipif(not (INPUTS and WORK), reason="SB15_INPUTS / SB15_WORK not set")


# ------------------------------------------------------------------------------------------------ buckets

@pytest.mark.parametrize("n, name", [(0, "0"), (1, "1–2"), (2, "1–2"), (3, "3–5"), (4, "3–5"), (5, "3–5"),
                                     (6, "6–10"), (10, "6–10"), (11, "> 10"), (500, "> 10")])
def test_bucket_of(n, name):
    assert A.bucket_of(n) == name


@pytest.mark.parametrize("bad", [-1, 1.0, True, None, "3"])
def test_bucket_of_refuses(bad):
    with pytest.raises(ValueError):
        A.bucket_of(bad)


def rows_of(spec):
    """[(own, H1, H3, N)] -> question rows."""
    return [{"k": k, "H1": bool(a), "H3": bool(b), "N": bool(c)} for k, a, b, c in spec]


def test_bucket_table_all_buckets_listed_and_counted():
    rows = rows_of([(0, 0, 1, 0), (0, 0, 0, 0), (2, 1, 1, 0), (3, 1, 0, 0), (5, 1, 1, 1), (12, 0, 1, 0)])
    tb = A.bucket_table(rows, "k", ["H1", "H3", "N"])
    assert [r["bucket"] for r in tb] == ["0", "1–2", "3–5", "6–10", "> 10"]
    assert [r["n"] for r in tb] == [2, 1, 2, 0, 1]
    assert tb[0]["H1"] == {"correct": 0, "acc": F(0)} and tb[0]["H3"] == {"correct": 1, "acc": F(1, 2)}
    assert tb[2]["H1"]["acc"] == F(1) and tb[2]["H3"]["acc"] == F(1, 2) and tb[2]["N"]["acc"] == F(1, 2)
    assert tb[3]["H1"] == {"correct": 0, "acc": None}               # the empty bucket is listed, no accuracy
    assert tb[4]["H3"]["acc"] == F(1)
    assert sum(r["n"] for r in tb) == len(rows)


def test_group_table():
    rows = [{"g": "a", "k": 2, "H1": True}, {"g": "a", "k": 5, "H1": False}, {"g": "b", "k": 0, "H1": True}]
    tb = A.group_table(rows, "g", "k", ["H1"])
    assert tb == [{"group": "a", "n": 2, "mean_keys": F(7, 2), "H1": {"correct": 1, "acc": F(1, 2)}},
                  {"group": "b", "n": 1, "mean_keys": F(0), "H1": {"correct": 1, "acc": F(1)}}]
    assert A.group_table(rows, "g", "k", ["H1"], order=["b", "c"])[1] == {
        "group": "c", "n": 0, "mean_keys": None, "H1": {"correct": 0, "acc": None}}


# ------------------------------------------------------------------------------------------------ the reading rule

@pytest.mark.parametrize("p0, a_hit, want", [
    (F(15, 100), F(0), A.ADDR),                 # p0 at the bound, a_hit low
    (F(1, 2), F(1, 2), A.ADDR),                 # p0 above
    (F(0), F(85, 100), A.ADDR),                 # a_hit at the bound, p0 zero
    (F(1, 100), F(1), A.ADDR),                  # a_hit above
    (F(1, 5), F(9, 10), A.ADDR),                # both
    (F(0), F(0), A.LEARN),                      # p0 < 0.05 and a_hit < 0.80
    (F(49, 1000), F(799, 1000), A.LEARN),       # just inside both bounds
    (F(5, 100), F(1, 2), A.BOTH),               # p0 at 0.05: not below it
    (F(1, 10), F(1, 2), A.BOTH),                # p0 between 0.05 and 0.15
    (F(149, 1000), F(849, 1000), A.BOTH),       # just below both "addressing" bounds
    (F(0), F(80, 100), A.BOTH),                 # a_hit at 0.80: not below it
    (F(1, 100), F(84, 100), A.BOTH),            # a_hit between 0.80 and 0.85
    (F(15, 100), None, A.ADDR),                 # no question with >= 3 own keys, p0 at the bound ("or")
    (F(1, 10), None, A.UNDEFINED),              # no question with >= 3 own keys, p0 below 0.15
    (F(0), None, A.UNDEFINED),
    (None, F(1, 2), A.UNDEFINED),               # no question at all
])
def test_verdict(p0, a_hit, want):
    assert A.verdict(p0, a_hit) == want


def test_rule_constants():
    assert (A.P0_ADDR, A.A_ADDR, A.P0_LEARN, A.A_LEARN, A.HIT_MIN) == (F(3, 20), F(17, 20), F(1, 20), F(4, 5), 3)
    assert A.CONFIGS == ("H1", "H3")
    assert [b[0] for b in A.BUCKETS] == ["0", "1–2", "3–5", "6–10", "> 10"]


@pytest.mark.parametrize("v1, v3, want", [
    (A.ADDR, A.ADDR, A.ADDR), (A.LEARN, A.LEARN, A.LEARN), (A.BOTH, A.BOTH, A.BOTH),
    (A.ADDR, A.LEARN, A.BOTH), (A.LEARN, A.ADDR, A.BOTH), (A.ADDR, A.BOTH, A.BOTH), (A.BOTH, A.LEARN, A.BOTH),
    (A.UNDEFINED, A.ADDR, A.UNDEFINED), (A.LEARN, A.UNDEFINED, A.UNDEFINED)])
def test_conclusion(v1, v3, want):
    assert A.conclusion({"H1": v1, "H3": v3}) == want


def test_item5_on_made_up_rows():
    # 100 questions: 2 with 0 own keys, 8 with 1-2, 90 with >= 3; H1 right on 63 of the 90, H3 on 81 of the 90
    spec = [(0, 0, 0, 0)] * 2 + [(2, 1, 1, 0)] * 8 + [(4, 1, 1, 0)] * 63 + [(7, 0, 1, 0)] * 18 + [(12, 0, 0, 0)] * 9
    i5 = A.item5(rows_of(spec), "k")
    assert i5["p0"] == F(2, 100) and i5["p0_questions"] == [2, 100] and i5["a_hit_questions"] == 90
    assert i5["a_hit"] == {"H1": F(63, 90), "H3": F(81, 90)}
    assert i5["verdicts"] == {"H1": A.LEARN, "H3": A.ADDR}      # 0.70 < 0.80; 0.90 >= 0.85
    assert i5["consistent"] is False and i5["conclusion"] == A.BOTH
    assert "不一致" in A.conclusion_sentence(i5) and "结论：两者都有" in A.conclusion_sentence(i5)
    # addressing: 20 of 100 with no own key
    i5 = A.item5(rows_of([(0, 0, 0, 0)] * 20 + [(3, 1, 0, 0)] * 80), "k")
    assert i5["p0"] == F(1, 5) and i5["verdicts"] == {"H1": A.ADDR, "H3": A.ADDR} and i5["conclusion"] == A.ADDR
    # learning: nobody without a key, both configurations at 0.5 on the hit questions
    i5 = A.item5(rows_of([(3, 1, 0, 0), (9, 0, 1, 0)] * 10), "k")
    assert i5["p0"] == F(0) and i5["a_hit"] == {"H1": F(1, 2), "H3": F(1, 2)} and i5["conclusion"] == A.LEARN
    assert i5["consistent"] is True
    # between: p0 0.10
    i5 = A.item5(rows_of([(0, 0, 0, 0)] * 10 + [(3, 1, 1, 0)] * 45 + [(3, 0, 0, 0)] * 45), "k")
    assert i5["verdicts"] == {"H1": A.BOTH, "H3": A.BOTH} and i5["conclusion"] == A.BOTH
    # the questions with 1-2 own keys are in neither p0 nor a_hit
    i5 = A.item5(rows_of([(1, 1, 1, 1)] * 10), "k")
    assert i5["p0"] == F(0) and i5["a_hit"] == {"H1": None, "H3": None} and i5["conclusion"] == A.UNDEFINED


# ------------------------------------------------------------------------------------------------ tokens, hits

def test_compare_tokens():
    assert A.compare_tokens([5, 6, 7], [5, 6, 7]) == A.SAME
    assert A.compare_tokens([5, 6, 7], [9, 6, 7]) == A.FIRST
    assert A.compare_tokens([5], [9]) == A.FIRST
    assert A.compare_tokens([5, 6, 7], [9, 8, 6, 7]) == A.OTHER      # another length
    assert A.compare_tokens([5, 6, 7], [5, 6, 8]) == A.OTHER         # the first equal, a later one different
    assert A.compare_tokens([5, 6, 7], [9, 6, 8]) == A.OTHER         # the first and a later one different
    assert A.compare_tokens([5, 6], [5, 6, 7]) == A.OTHER


def test_hits_and_key_counts_by_hand():
    row = {(1, 2): 0, (2, 3): 1, (1, 2, 3): 2, (7, 8): 3, (3, 9): 4}
    owners = {(1, 2): {"f"}, (2, 3): {"f", "g"}, (1, 2, 3): {"f"}, (7, 8): {"g"}, (3, 9): {"h"}}
    ids = [0, 1, 2, 3, 9, 1, 2, 4, 7, 8]
    h = A.hits(ids, row)
    assert sorted(h) == sorted([(2, (1, 2)), (3, (2, 3)), (3, (1, 2, 3)), (4, (3, 9)), (6, (1, 2)), (9, (7, 8))])
    kc = A.key_counts(ids, row, owners, "f")
    assert (kc["tokens"], kc["hit_occurrences"], kc["hit_positions"]) == (10, 6, 5)
    assert (kc["keys"], kc["own"], kc["other"], kc["shared"]) == (5, 3, 2, 1)    # (1,2) twice counts once
    assert kc["own_keys"] == [[1, 2], [1, 2, 3], [2, 3]]
    kc = A.key_counts(ids, row, owners, "x")                                    # a fact with no key (batch 2)
    assert (kc["keys"], kc["own"], kc["other"]) == (5, 0, 5)
    assert A.hits([1], row) == [] and A.hits([], row) == []
    assert A.key_counts([4, 4, 4], row, owners, "f")["keys"] == 0


def test_analyze_batch2_groups_and_recompute_roundtrip():
    q1 = [{"relation": "r", "template_id": "t", "stratum": "s", "H1": True, "H3": False, "N": False,
           "context_own": 4, "full_own": 6, "context_ratio": F(1, 4), "full_ratio": F(3, 8), "context_other": 0,
           "full_other": 1, "context_keys": 4, "full_keys": 7}]
    q2 = [{"fact_id": "a", "H1": False, "H3": False, "N": True, "context_keys": 0, "full_keys": 2},
          {"fact_id": "a", "H1": True, "H3": False, "N": True, "context_keys": 1, "full_keys": 0},
          {"fact_id": "b", "H1": False, "H3": False, "N": False, "context_keys": 0, "full_keys": 0},
          {"fact_id": "b", "H1": False, "H3": True, "N": True, "context_keys": 0, "full_keys": 0}]
    f2 = [{"fact_id": "a", "H1": "1/2", "H3": "0", "N": "1", "context_keys_max": 1, "full_keys_max": 2},
          {"fact_id": "b", "H1": "0", "H3": "1/2", "N": "1/2", "context_keys_max": 0, "full_keys_max": 0}]
    an = A.analyze(q1, q2, f2)
    b = an["context"]["batch2"]
    assert [(r["group"], r["n"]) for r in b["questions"]] == [("0", 3), ("≥ 1", 1)]
    assert b["questions"][0]["N"]["acc"] == F(2, 3) and b["questions"][1]["H1"]["acc"] == F(1)
    assert b["facts"] == [{"group": "0", "n": 1, "H1": F(0), "H3": F(1, 2), "N": F(1, 2)},
                          {"group": "≥ 1", "n": 1, "H1": F(1, 2), "H3": F(0), "N": F(1)}]
    assert [(r["group"], r["n"]) for r in an["full"]["batch2"]["questions"]] == [("0", 3), ("≥ 1", 1)]
    assert "_g" not in q2[0] and "_g" not in f2[0]
    assert A.unplain(json.loads(json.dumps(A.plain(an)))) == an           # Fractions survive the JSON


# ------------------------------------------------------------------------------------------------ with the inputs

@pytest.fixture(scope="module")
def st():
    return A.state(Path(INPUTS).resolve(), Path(WORK).resolve())


@needs_inputs
def test_dictionary_hash_equals_sb12_record(st):
    built, _ = A.build_dictionary(st)
    sb12 = json.loads(A.SB12_RESULT.read_text(encoding="utf-8"))
    assert built[1].sha256() == sb12["dictionary"]["stage1"]["dictionary_sha256"]
    assert built[2].sha256() == sb12["dictionary"]["stage2"]["dictionary_sha256"]
    assert built["record"]["stage1"] == sb12["dictionary"]["stage1"]
    assert {u["stats"]["dictionary"]["sha256"] for u in sb12["units"]} == {built[1].sha256()}
    assert len(built[1]) == 1808


@needs_inputs
def test_qa_inputs_equal_the_evaluation_path_token_for_token(st, monkeypatch):
    """The sequences this analysis counts on are those of the evaluation path: (1) evaluate.part_sequences (what
    evaluate_model's QA part batches); (2) the inputs evaluate.score_qa hands to the forward pass -- score_qa is what
    both the scans (acquisition_check) and the full evaluation call; its forward pass is replaced here by a recorder,
    so no model is needed."""
    E = st["GR2"].E
    tok, ev, rows = st["tok"], st["ev"], st["rows"]
    answer = {f["fact_id"]: f["answer"] for f in rows["facts.jsonl"]}
    mine, contexts = [], []
    for q in rows["dev_qa.jsonl"]:
        ins = [E.qa_input(tok, q["question"], c, ev.answer_prefix) for c in rows["candidates.json"][q["fact_id"]]]
        mine += [ids for ids, _ in ins]
        contexts.append(ins[0][0][:ins[0][1]])
        assert all(ids[:s] == contexts[-1] for ids, s in ins)
    assert len(mine) == 2560 and mine == E.part_sequences(tok, rows, "dev", "qa", ev)
    seen = []
    monkeypatch.setattr(E, "_scored_rows", lambda model, units, pad, dev, bs, what: seen.extend(
        ids for u in units for ids, _ in u["inputs"]) or units)
    E.score_qa(None, tok, rows["dev_qa.jsonl"], rows["candidates.json"], rows["facts.jsonl"], ev, "cpu")
    assert seen == mine
    # the three properties the message names: chat template, thinking off, the assistant turn starts "The answer is"
    assert E.ENABLE_THINKING is False and ev.answer_prefix == "The answer is"
    text = tok.decode(contexts[0])
    q0 = rows["dev_qa.jsonl"][0]["question"]
    assert text == "<|im_start|>user\n%s<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\nThe answer is" % q0
    assert answer[rows["dev_qa.jsonl"][0]["fact_id"]]


@needs_inputs
def test_hit_counts_equal_grow2_lookup(st):
    G2, E = st["GR2"].G2, st["GR2"].E
    built, _ = A.build_dictionary(st)
    d = built[1]
    seqs = [E.qa_input(st["tok"], q["question"], st["rows"]["candidates.json"][q["fact_id"]][0],
                       st["ev"].answer_prefix)[0] for q in st["rows"]["dev_qa.jsonl"]] + list(st["seqs"]["batch1"])
    mine = sum(len(A.hits(s, d.row)) for s in seqs)
    assert mine == A.lookup_count(G2, d, seqs, st["ev"].endoftext_id) and mine > 1808


@needs_inputs
def test_test_guard_refuses_test_paths(st):
    SD = st["GR2"].GR.SD
    assert SD._GUARD["installed"]
    for p in (SD.E2B_RESULTS / "test_evaluation_result.json", SD.E2B_RESULTS / "test_details",
              Path(WORK) / "data" / "test_qa.jsonl"):
        with pytest.raises(PermissionError):
            open(p)
    assert not (Path(WORK) / "data" / "test_qa.jsonl").exists()
    assert sorted(p.name for p in (Path(WORK) / "data").iterdir() if "test" in p.name.lower()) == []


def test_stored_result_recomputes():
    path = HERE / "results" / A.RESULT_JSON
    if not path.exists():
        pytest.skip("no stored result yet")
    assert A.recompute(path) == 0
    text = path.read_text(encoding="utf-8")
    assert text.startswith('{\n "label": "SANDBOX：不是证据"')
    assert (HERE / "results" / A.SUMMARY_MD).read_text(encoding="utf-8").startswith("SANDBOX：不是证据")
