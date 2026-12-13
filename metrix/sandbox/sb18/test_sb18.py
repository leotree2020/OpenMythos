"""SANDBOX：不是证据

Tests of SB18 (CPU only; no model weights). From the repository root:
  SB16_INPUTS=<inputs dir> python -m pytest -v -p no:cacheprovider metrix/sandbox/sb18/test_sb18.py
(SB16_INPUTS: the tokenizer and config.json for the small random model, as metrix/sandbox/sb16/test_sb16.py; without
it the small-model tests are skipped. The smoke-output tests read metrix/sandbox/sb1[678]/smoke*/ when present.)

OWNER_MESSAGE.md part E2:
- the filter: every rule with an example that passes and one that fails; the order of the rules, the cap of 8, the
  cut last line; the designed smoke answers; the record and its statistics;
- the DEV fixed fragments taken from the DEV templates;
- with no paraphrases PARA is CONS step by step (state_sha256, rows, lr, ce, loss, gradient norm) on the small model;
  with paraphrases it is CONS until the first sentence that is not an original, and differs from there;
- the rotation: list[k mod len], the appearance count per fact, the step's reads checked against its stream rows;
- the verdict of part D on artificial values: every branch, the values exactly on the lines, both controls, the
  VS_DIRECT_ prefix, missing items;
- no TEST file: the sources name none; the guard refuses them;
- the time rules: the simulated scenarios, the estimate's cases and the SB18G decision, the Guard;
- SB18's checks of SB16's and SB17's records: each failing check makes the record not usable (no refusal), and the
  comparisons that need it are missing while the others are computed;
- the units with fakes; the smoke outputs when present; the analysis recomputed; the RUN_ON_A100.md commands.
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
SB17 = HERE.parent / "sb17"
SB16 = HERE.parent / "sb16"
for _i, _p in enumerate((HERE, SB17, SB16)):
    sys.path.insert(_i, str(_p))

import run_sb18 as RUN                          # noqa: E402  (installs SB4's TEST guard in this process)
import run_sb6 as R6                            # noqa: E402
import run_sb17 as R17                          # noqa: E402
import sb16_train as CT                         # noqa: E402
import sb18_analysis as AN                      # noqa: E402
import sb18_estimate as EST                     # noqa: E402
import sb18_para as PA                          # noqa: E402
import sb4_limits as LM                         # noqa: E402
import sb6_data as SDD                          # noqa: E402
import test_sb16 as T16                         # noqa: E402  (the small model, the schedule walk, the manual checks)
from metrix_e2b import contract_e2 as CE        # noqa: E402
from metrix_e2b import frozen_e2 as FE          # noqa: E402
from metrix_e2b import train as T               # noqa: E402
from metrix_e2b.errors import ImplementationFail  # noqa: E402

SD = SDD.SD
F = Fraction
SD.install_test_guard()
needs_inputs = T16.needs_inputs
FRAGMENTS = ["what is the capital of", "has which city as its capital", "what currency do people use in",
             "goods are paid for with which currency", "owes its founding to which person",
             "which river flows through", "stands on the banks of which river"]


@pytest.fixture(scope="module")
def fz():
    return FE.load(SD.REPO_ROOT)


@pytest.fixture(scope="module")
def contract(fz):
    return CE.load(fz)


@pytest.fixture(scope="module")
def smoke(fz, contract):
    """The small random model's configuration and the synthetic training sentences (test_sb16.py's fixture)."""
    if not T16.INPUTS:
        pytest.skip("SB16_INPUTS not set")
    import sb3_data as SD3
    from metrix_e2b import compute as CP
    from metrix_e2b import data as D
    from metrix_e2b import models as MD
    tk = SD3.load_tokenizer(fz, T16.INPUTS)
    CP.set_determinism(contract)
    tr = contract.v1b.training
    rows, batches, _ = SD3.synthetic_data(fz, tk, tr.anchor_n_docs)
    cfg, _ = MD.smoke_config(fz, T16.INPUTS)
    b_rows = {k: D.batch_rows(rows["train_F.jsonl"], v) for k, v in batches.items()}
    seqs = T.encode_batches(tk, b_rows, tr.endoftext_id)
    return {"cfg": cfg, "seqs": seqs, "n": len(seqs["batch1"])}


def test_plan(contract):
    assert RUN.check_plan(contract)
    assert RUN.UNITS == EST.ORDER == ("generation", "PARA-101", "PARA-202")
    assert RUN.CODE_DIRS == (HERE, SB17, SB16, SB16.parent / "sb6", SB16.parent / "sb4")
    assert EST.FACTS == 240 and EST.GEN_BATCHES == 8
    RUN.check_smoke_design()


def test_the_numbers_and_the_prompt_are_the_messages():
    assert (PA.N_PARAPHRASES, PA.MAX_KEPT, PA.MIN_WORDS, PA.MAX_WORDS, PA.FRAGMENT_MIN_WORDS) == (8, 8, 5, 40, 3)
    assert PA.RULES == ("entity", "answer", "question", "length", "fragment", "original", "duplicate")
    assert PA.prompt_text("The capital of X is Y.") == (
        "The capital of X is Y.\n\nExpress the fact stated above in 8 different English declarative sentences. "
        "Write one sentence per line. Do not ask questions. Do not number the sentences.")
    assert AN.WORDS == ("PARA_BETTER", "PARA_WORSE", "PARA_MIXED", "PARA_SAME", "INVALID")
    assert (AN.LEARN_MIN, AN.ACQ_MARGIN, AN.RATIO_MAX, AN.S_MAX) == (F(3, 4), F(1, 20), F(3, 4), 300)
    assert [float(v) for _, v, _ in AN.DAMAGE] == [0.0555, 0.03, 0.05, 0.06]
    assert AN.first_lines("PARA_SAME", "VS_DIRECT_PARA_BETTER") == [
        '{"label": "SANDBOX：不是证据", "verdict": "PARA_SAME",', ' "verdict_vs_direct": "VS_DIRECT_PARA_BETTER",']


# ------------------------------------------------------------------------------------------------ the fragments

@pytest.fixture(scope="module")
def fragments(fz):
    return PA.dev_fragments(fz.v1b.templates)


def test_dev_fragments_are_taken_from_the_dev_templates(fz, fragments):
    dev = [t for t in fz.v1b.templates if t["kind"] == "DEV"]
    assert len(dev) == 8 and len(fz.v1b.templates) > len(dev)
    assert [f["text"] for f in fragments] == FRAGMENTS
    assert [f["template_id"] for f in fragments] == ["capital.DEV.1", "capital.DEV.2", "currency.DEV.1",
                                                     "currency.DEV.2", "founder.DEV.2", "river.DEV.1", "river.DEV.2"]
    # every fragment is a piece of its template outside the slot; nothing of a template of another kind
    by = {t["template_id"]: t["text"] for t in dev}
    for f in fragments:
        assert " ".join(f["words"]) == f["text"] and len(f["words"]) >= 3
        assert f["text"] in " ".join(PA.words(by[f["template_id"]].replace("{E}", " SLOT ")))
        assert "slot" not in f["words"]
    # pieces under 3 words are no fragments: 'Who founded {E}?' gives none, 'In {E}, goods ...' drops 'In'
    assert "founder.DEV.1" not in [f["template_id"] for f in fragments]
    made = PA.dev_fragments([{"kind": "DEV", "template_id": "a", "text": "In {E}, one two three {A} four five?"},
                             {"kind": "TRAIN", "template_id": "b", "text": "six seven eight {E}"},
                             {"kind": "DEV", "template_id": "c", "text": "{E} nine ten"}])
    assert [(f["template_id"], f["text"]) for f in made] == [("a", "one two three")]


def test_fragment_hit_is_on_words_and_ignores_case(fragments):
    assert PA.fragment_hit("Everyone asks WHAT IS the Capital-of Xland and it is Y.", fragments) == FRAGMENTS[0]
    assert PA.fragment_hit("Xland stands on the banks of, which river Y", fragments) == FRAGMENTS[6]
    assert PA.fragment_hit("Xland stands on the banks of the Y.", fragments) is None       # not the whole fragment
    assert PA.fragment_hit("The capital of Xland is Y.", fragments) is None
    assert PA.fragment_hit("whatis the capital of X", fragments) is None                    # words, not substrings
    grams = PA.dev_3grams(fragments)
    assert "the capital of" in grams and grams["on the banks"] == ["river.DEV.2"]


# ------------------------------------------------------------------------------------------------ the filter

E, A = "Xland", "Yville"
ORIG = "The capital of Xland is Yville."
GOOD = "Yville serves as the capital city of Xland."


def failed(s, fragments):
    return PA.failed_rules(s, E, A, ORIG, fragments)


def test_a_sentence_that_passes_every_rule(fragments):
    assert failed(GOOD, fragments) == []
    got = PA.filter_fact(GOOD, False, E, A, ORIG, fragments)
    assert got["kept"] == [GOOD] and got["lines"] == [{"text": GOOD, "kept": True, "failed": [], "rejected_by": None}]


@pytest.mark.parametrize("rule, passes, fails", [
    ("entity", GOOD, "Yville serves as the capital city of xland."),                 # case-sensitive
    ("entity", GOOD, "Yville serves as the capital city of that land."),
    ("answer", GOOD, "YVILLE serves as the capital city of Xland."),
    ("answer", GOOD, "Its capital city is found in Xland today."),
    ("question", GOOD, "Yville serves as the capital city of Xland?"),
    ("question", GOOD, "Yville serves as the capital city of Xland？"),
    ("length", "Xland has Yville as capital.", "Xland has capital Yville."),         # 5 words pass, 4 fail
    ("length", "Xland has Yville " + "very " * 36 + "indeed.", "Xland has Yville " + "very " * 37 + "indeed."),
    ("fragment", "Xland has the city Yville as its capital.", "Xland has which city as its capital, Yville."),
    ("fragment", "Xland stands on the banks of the Yville.", "Xland stands on the banks of which river: Yville."),
    ("original", ORIG + " Indeed.", ORIG),
])
def test_each_rule_with_a_sentence_that_passes_and_one_that_fails(fragments, rule, passes, fails):
    assert failed(passes, fragments) == []
    assert failed(fails, fragments) == [rule]


def test_length_counts_whitespace_pieces_and_its_two_ends(fragments):
    for n, ok in ((4, False), (5, True), (40, True), (41, False)):
        s = " ".join([E, A] + ["w"] * (n - 2))
        assert len(s.split()) == n and (("length" not in failed(s, fragments)) is ok), n


def test_duplicate_cap_order_and_cut_last_line(fragments):
    g = ["Yville is where the government of Xland sits, sentence %d." % i for i in range(10)]
    text = "\n".join([g[0], "", "  " + g[0] + "  ", g[1], ORIG, "xland? no"] + g[2:])
    got = PA.filter_fact(text, False, E, A, ORIG, fragments)
    assert got["kept"] == g[:8] and got["dropped_last"] is None           # generation order, at most 8
    by = [(ln["rejected_by"], ln["failed"]) for ln in got["lines"]]
    assert by[1] == ("duplicate", ["duplicate"])                          # stripped, then equal to a kept one
    assert by[3] == ("original", ["original"])
    assert by[4] == ("entity", ["entity", "answer", "question", "length"])  # every failing rule, the first one named
    assert by[-2:] == [(PA.OVER_CAP, [PA.OVER_CAP])] * 2 and len(got["lines"]) == 13
    # a sentence equal to one that was rejected is not a duplicate of a kept one
    twice = PA.filter_fact("xland\nxland\n" + g[0], False, E, A, ORIG, fragments)
    assert [ln["rejected_by"] for ln in twice["lines"]] == ["entity", "entity", None]
    # an answer that ran into the token limit: its last line is no candidate
    cut = PA.filter_fact(g[0] + "\n" + g[1] + "\n" + g[2][:30], True, E, A, ORIG, fragments)
    assert cut["kept"] == g[:2] and cut["dropped_last"] == g[2][:30] and len(cut["lines"]) == 2
    assert PA.filter_fact(g[0] + "\n" + g[1], True, E, A, ORIG, fragments)["kept"] == [g[0]]
    # <think> is removed; no candidate at all keeps nothing
    assert PA.filter_fact("<think>\n" + g[3] + "\n</think>\n" + g[0], False, E, A, ORIG, fragments)["kept"] == [g[0]]
    assert PA.filter_fact("", False, E, A, ORIG, fragments) == {"kept": [], "lines": [], "dropped_last": None}
    # a numbered line is not stripped: it is kept as written and counted by the diagnostic
    num = PA.filter_fact("1. " + g[0], False, E, A, ORIG, fragments)["kept"]
    assert num == ["1. " + g[0]] and PA.LIST_MARKER.match(num[0]) and not PA.LIST_MARKER.match(g[0])


def _items(fragments, n=8):
    items = []
    for j in range(n):
        f = {"fact_id": "f%d" % j, "relation": "capital", "entity": "Land%d" % j, "answer": "Town%d" % j}
        orig = "The capital of Land%d is Town%d." % (j, j)
        text = RUN.smoke_answer(j, f, orig)
        items.append(PA.fact_item("batch%d" % (1 + j % 2), j // 2, f, orig, [1, 2, 3],
                                  ([7], "measured", 1, True, False), fragments, text))
    return items


def test_designed_smoke_answers_keep_j_mod_4_and_meet_every_rule(fragments):
    items = _items(fragments)
    assert [len(it["kept"]) for it in items] == [0, 1, 2, 3, 0, 1, 2, 3]
    assert items[3]["answer_text_measured"] == "measured" and items[3]["prompt"] == PA.prompt_text(items[3]["original"])
    data, sha, rec = PA.build_materials(items, fragments, {"max_new_tokens": 12, "batch": 4})
    assert data.startswith("SANDBOX：不是证据\n".encode("utf-8")) and hashlib.sha256(data).hexdigest() == sha
    assert PA.parse_materials(data, "x") == json.loads(json.dumps(rec))
    with pytest.raises(ValueError, match="label"):
        PA.parse_materials(data[3:], "x")
    st = PA.stats(rec)
    assert st["kept"] == dict(n=8, min=0, median=1.5, max=3, mean=1.5, total=12, facts_with_0=2, facts_below_3=6,
                              histogram={"0": 2, "1": 2, "2": 2, "3": 2, "4": 0, "5": 0, "6": 0, "7": 0, "8": 0})
    assert st["failed"] == {"entity": 8, "answer": 8, "question": 8, "length": 8, "fragment": 8, "original": 8,
                            "duplicate": 6, "over_cap": 0} == st["rejected_first_by"]
    assert st["candidates"] == 2 * (6 + 8 + 9 + 10) and st["rejected"] == st["candidates"] - 12
    assert st["kept_by_batch"]["batch1"]["total"] == 4 and st["kept_by_batch"]["batch2"]["total"] == 8
    assert PA.kept_counts(rec) == {"f%d" % j: j % 4 for j in range(8)}
    lists = PA.sentence_lists(rec, "batch2")
    assert [len(x) for x in lists] == [2, 4, 2, 4] and lists[1][0] == items[3]["original"]
    assert lists[1][1:] == items[3]["kept"]                               # the original first, then generation order
    bad = copy.deepcopy(rec)
    bad["facts"][0]["row"] = 5
    with pytest.raises(ValueError, match="rows"):
        PA.sentence_lists(bad, "batch1")


def test_the_diagnostics_count_what_the_filter_lets_through(fragments):
    f = {"fact_id": "f", "relation": "river", "entity": E, "answer": A}
    text = "Xland stands on the banks of the Yville.\n- Xland lies by the Yville river.\nXland is on the Yville."
    it = PA.fact_item("batch1", 0, f, "The river of Xland is Yville.", [1], ([1], text, 5, True, False), fragments)
    assert len(it["kept"]) == 3
    d = PA.stats(PA.build_materials([it], fragments, {})[2])["diagnostics"]
    assert d == {"list_marker": 1, "dev_3gram_overlap": {"river.DEV.2": 1}, "dev_3gram_overlap_sentences": 1}


# ------------------------------------------------------------------------------------------------ the rotation

def test_sentence_index_is_k_mod_len():
    assert [PA.sentence_index(k, 3) for k in range(7)] == [0, 1, 2, 0, 1, 2, 0]
    assert [PA.sentence_index(k, 1) for k in range(4)] == [0, 0, 0, 0]              # no paraphrase: the original
    assert [PA.sentence_index(k, 9) for k in range(10)] == [0, 1, 2, 3, 4, 5, 6, 7, 8, 0]
    for k, n in ((-1, 3), (0, 0)):
        with pytest.raises(ValueError):
            PA.sentence_index(k, n)


def test_rotating_counts_each_facts_appearances():
    rot = PA.Rotating([["a0", "a1", "a2"], ["b0"], ["c0", "c1"]])
    assert len(rot) == 3
    got = [rot[i] for i in (0, 2, 1, 0, 0, 2, 0, 1, 2)]
    assert got == ["a0", "c0", "b0", "a1", "a2", "c1", "a0", "b0", "c0"]
    assert rot.count == [4, 2, 3]
    uses = rot.drain()
    assert uses == [(0, 0, 0), (2, 0, 0), (1, 0, 0), (0, 1, 1), (0, 2, 2), (2, 1, 1), (0, 3, 0), (1, 1, 0), (2, 2, 0)]
    assert rot.drain() == [] and rot[1] == "b0" and rot.count == [4, 3, 3]          # the count survives the drain
    with pytest.raises(TypeError):
        rot[0:2]
    with pytest.raises(ValueError):
        PA.Rotating([["a"], []])
    counts = {"batch1": [0, 0, 0], "n": {"batch1": [3, 1, 2]}}
    exp = PA.expected_uses([("batch1", i) for i in (0, 2, 1, 0, 0, 2, 0, 1, 2)], counts)
    assert [(i, k, j) for _, i, k, j in exp] == uses


def test_step_logger_checks_the_reads_against_the_steps_rows():
    rot = {b: PA.Rotating([["o%d" % i, "p%d" % i] for i in range(4)]) for b in RUN.BATCHES}
    out = {"name": "PARA-101", "log": []}
    log = RUN.step_logger(rot, out)
    for step, rows in ((1, [("batch1", 0), ("batch1", 3), ("batch2", 1)]), (2, [("batch1", 3), ("batch2", 1),
                                                                              ("batch2", 2)])):
        for b, i in rows:
            rot[b][i]
        log({"step": step, "rows": [list(r) for r in rows]})
    assert [(e["appearance"], e["variants"]) for e in out["log"]] == [([0, 0, 0], [0, 0, 0]), ([1, 1, 0], [1, 1, 0])]
    rot["batch1"][2]                                                       # a read the step does not train
    with pytest.raises(ImplementationFail, match="more sentences were read"):
        log({"step": 3, "rows": []})
    rot["batch1"][2]
    with pytest.raises(ImplementationFail, match="not the step's stream rows"):
        log({"step": 4, "rows": [["batch1", 1]]})
    with pytest.raises(ImplementationFail, match="not the step's stream rows"):
        log({"step": 5, "rows": [["batch2", 0]]})                         # a row that was not read
    assert AN.variant_use(out) == {"by_position": {"0": 4, "1": 2}, "reads": 6, "paraphrase_reads": 2,
                                   "paraphrase_share": F(1, 3)}


class FakeTok:
    def encode(self, text, add_special_tokens=False):
        assert add_special_tokens is False
        return [ord(c) for c in text]


def test_encode_lists_keeps_the_streams_sentence_at_position_0(fragments):
    rec = PA.build_materials(_items(fragments), fragments, {})[2]
    tk, eot = FakeTok(), 9
    seqs = {b: [tk.encode(it["original"]) + [eot] for it in rec["facts"] if it["batch"] == b] for b in RUN.BATCHES}
    enc = RUN.encode_lists(tk, rec, seqs, eot)
    assert [len(v) for v in enc["batch1"]] == [1, 3, 1, 3] and [len(v) for v in enc["batch2"]] == [2, 4, 2, 4]
    assert all(v[0] is seqs[b][i] for b in RUN.BATCHES for i, v in enumerate(enc[b]))
    assert enc["batch2"][1][2] == tk.encode(rec["facts"][3]["kept"][1]) + [eot]
    seqs["batch1"][0] = [1, eot]
    with pytest.raises(ImplementationFail, match="not the stream's sentence"):
        RUN.encode_lists(tk, rec, seqs, eot)
    with pytest.raises(ImplementationFail, match="facts"):
        RUN.encode_lists(tk, rec, {"batch1": seqs["batch1"][:3], "batch2": seqs["batch2"]}, eot)


# ------------------------------------------------------------------------------------------------ PARA and CONS

def _para(contract, sm, variants, steps, **kw):
    m, shas = T16._model(sm), []
    rot = {b: PA.Rotating(variants[b]) for b in RUN.BATCHES}
    out = {"name": "PARA-x", "log": []}
    log = RUN.step_logger(rot, out)

    def log_fn(e):
        log(e)
        shas.append(T.state_sha256(m))
    res = CT.train_f(m, rot, CT.cons_spec(contract, 101, steps=steps), contract, T16.MODE, "cpu", log_fn=log_fn,
                     streams_n=sm["n"], step_kind=CT.STEP_KIND["CONS"], **kw)
    return res, shas, m, out["log"]


@needs_inputs
def test_without_paraphrases_para_is_cons_step_by_step(contract, smoke):
    """B3: every fact's list holds its original only: after every step the same state_sha256, rows, lr, ce, loss
    and gradient norm as CONS (sb16_train.train_f on the encoded batches), over more than two rounds of the stream;
    also with the checks and the stop of CONS."""
    steps = 9                                           # 54 rows per batch: every fact appears 2 or 3 times
    spec = CT.cons_spec(contract, 101, steps=steps)
    log_c, sha_c, mc, _ = T16._mine(contract, smoke, spec, step_kind=CT.STEP_KIND["CONS"])
    only = {b: [[s] for s in smoke["seqs"][b]] for b in RUN.BATCHES}
    res, sha_p, mp, log_p = _para(contract, smoke, only, steps)
    assert sha_p == sha_c and len(set(sha_p)) == steps and T.state_sha256(mp) == T.state_sha256(mc)
    for key in T16.KEYS:
        assert [e[key] for e in res["log"]] == [e[key] for e in log_c], key
    assert all(set(e["variants"]) == {0} for e in log_p) and max(max(e["appearance"]) for e in log_p) >= 2
    # with CONS's checks and stop: the same stop, the same model
    vals = {6: (F(1, 2), F(9, 20)), 9: (F(17, 20), F(4, 5))}
    seen = []
    _, sha_c2, mc2, res_c = T16._mine(contract, smoke, CT.cons_spec(contract, 101),
                                      sched=CT.cons_schedule(contract, F(1, 5)), on_check=T16._handler(vals, seen),
                                      step_kind=CT.STEP_KIND["CONS"])
    m, shas = T16._model(smoke), []
    rot = {b: PA.Rotating(only[b]) for b in RUN.BATCHES}
    res_p = CT.train_f(m, rot, CT.cons_spec(contract, 101), contract, T16.MODE, "cpu",
                       sched=CT.cons_schedule(contract, F(1, 5)), on_check=T16._handler(vals, seen),
                       log_fn=lambda e: shas.append(T.state_sha256(m)), streams_n=smoke["n"],
                       step_kind=CT.STEP_KIND["CONS"])
    assert (res_p["outcome"], res_p["stop_step"], res_p["switch_step"]) == (
        res_c["outcome"], res_c["stop_step"], res_c["switch_step"]) == (T.REACHED, 9, 6)
    assert shas == sha_c2 == sha_c and T.state_sha256(m) == T.state_sha256(mc2)


@needs_inputs
def test_with_paraphrases_para_is_cons_until_the_first_other_sentence(contract, smoke):
    steps, n = 9, smoke["n"]
    _, sha_c, _, _ = T16._mine(contract, smoke, CT.cons_spec(contract, 101, steps=steps),
                               step_kind=CT.STEP_KIND["CONS"])
    # row i has 1 + i mod 3 sentences; the "paraphrases" are other rows' sentences (any other token sequence)
    var = {b: [[s] + [smoke["seqs"][b][(i + d) % n] for d in range(1, 1 + i % 3)]
               for i, s in enumerate(smoke["seqs"][b])] for b in RUN.BATCHES}
    res, sha_p, _, log_p = _para(contract, smoke, var, steps)
    first = next(e["step"] for e in log_p if any(e["variants"]))
    assert 1 < first <= steps                           # the first round of the stream reads originals only
    assert sha_p[:first - 1] == sha_c[:first - 1]
    assert all(a != b for a, b in zip(sha_p[first - 1:], sha_c[first - 1:]))
    # the logged positions are k mod len of every fact's own count, over the whole training
    counts = {b: [0] * n for b in RUN.BATCHES}
    counts["n"] = {b: [len(v) for v in var[b]] for b in RUN.BATCHES}
    for e in log_p:
        exp = PA.expected_uses([tuple(r) for r in e["rows"]], counts)
        assert [x[2] for x in exp] == e["appearance"] and [x[3] for x in exp] == e["variants"], e["step"]
    assert {j for e in log_p for j in e["variants"]} == {0, 1, 2}
    assert [e["rows"] for e in res["log"]] == [[list(r) for r in CT.cons_rows(contract, 101, s, n)]
                                              for s in range(1, steps + 1)]          # the stream is CONS's


# ------------------------------------------------------------------------------------------------ the verdict

BASE = {"acq1": F(4, 5), "acq2": F(4, 5), "d1_diff": 0.5, "d2prime_drop": F(1, 100), "gsm8k_drop": F(1, 10),
        "ifeval_loose_drop": F(1, 10)}
LINES = {k: v for k, v, _ in AN.DAMAGE}
STEPS = {101: 90, 202: 90}
CONTROLS = [("CONS", ""), ("DIRECT", AN.VS_DIRECT)]


def word(control=None, para=None, per_seed=None, steps_c=None, steps_p=None, why=None, name="CONS", prefix=""):
    """BASE for both seeds of both procedures, with the changes {key: value} applied to both seeds of the control /
    of PARA; per_seed: {("C" or "P", seed): {key: value} or None (no values at all)}."""
    c = {s: dict(BASE, **(control or {})) for s in AN.SEEDS}
    p = {s: dict(BASE, **(para or {})) for s in AN.SEEDS}
    for (who, s), ch in (per_seed or {}).items():
        tgt = c if who == "C" else p
        tgt[s] = None if ch is None else dict(tgt[s], **ch)
    return AN.verdict(c, p, STEPS if steps_c is None else steps_c, STEPS if steps_p is None else steps_p, why,
                      name, prefix)


def test_equal_procedures_are_para_same():
    v = word()
    assert v["word"] == AN.SAME_WORD and v["learned"] is True and v["dR"] == 0 and v["dA"] == 0
    assert v["step_ratio"] == 1 and set(v["readings"].values()) == {AN.SAME} and v["missing"] == 0
    assert v["listed"] == [] and v["better"] == [] and v["worse"] == []
    assert [i["rule"] for i in v["items"]] == ["学会"] * 4 + ["Δ"] * 3 + ["尺子"] * 4 + ["步数比"]


@pytest.mark.parametrize("name, prefix", CONTROLS)
def test_both_controls_use_the_same_rules_and_the_prefix(name, prefix):
    cases = {AN.SAME_WORD: word(name=name, prefix=prefix),
             AN.BETTER: word(para={"d1_diff": 0.0}, name=name, prefix=prefix),
             AN.WORSE: word(para={"d1_diff": 1.0}, name=name, prefix=prefix),
             AN.MIXED: word(para={"d1_diff": 0.0, "d2prime_drop": F(1, 10)}, name=name, prefix=prefix),
             AN.INVALID: word(per_seed={("C", 101): None}, name=name, prefix=prefix)}
    for base, v in cases.items():
        assert v["word"] == prefix + base and v["base_word"] == base and v["control"] == name
    assert all(name in i["item"] for i in cases[AN.SAME_WORD]["items"] if i["rule"] in ("尺子", "步数比"))
    assert {v["base_word"] for v in cases.values()} == set(AN.WORDS)


@pytest.mark.parametrize("key", list(LINES))
def test_each_ruler_lighter_gives_para_better(key):
    more = float(LINES[key]) + 0.001 if key == "d1_diff" else LINES[key] + F(1, 1000)
    v = word(para={key: BASE[key] - more})
    assert v["word"] == AN.BETTER and v["readings"][key] == AN.LIGHTER and len(v["better"]) == 1
    assert [r for k, r in v["readings"].items() if k != key] == [AN.SAME] * 3


@pytest.mark.parametrize("key", list(LINES))
def test_each_ruler_heavier_alone_gives_para_worse(key):
    more = float(LINES[key]) + 0.001 if key == "d1_diff" else LINES[key] + F(1, 1000)
    v = word(para={key: BASE[key] + more})
    assert v["word"] == AN.WORSE and v["readings"][key] == AN.HEAVIER and len(v["worse"]) == 1
    # whatever else speaks for PARA: a higher Acq and fewer steps
    v = word(para={key: BASE[key] + more, "acq1": F(19, 20), "acq2": F(19, 20)}, steps_p={101: 30, 202: 30})
    assert v["word"] == AN.WORSE


@pytest.mark.parametrize("key", list(LINES))
def test_a_damage_difference_exactly_on_the_noise_line_is_same(key):
    line = float(LINES[key]) if key == "d1_diff" else LINES[key]
    base = 0.0 if key == "d1_diff" else BASE[key]
    for control, para in (({key: base + line}, {key: base}), ({key: base}, {key: base + line})):
        v = word(control=control, para=para)
        assert v["readings"][key] == AN.SAME and v["word"] == AN.SAME_WORD, (key, control)
    assert AN.reading(line, 0 * line, line) == AN.SAME and AN.reading(0 * line, line, line) == AN.SAME
    assert AN.reading(line * 2, 0 * line, line) == AN.LIGHTER and AN.reading(0 * line, line * 2, line) == AN.HEAVIER


def test_lighter_and_heavier_is_para_mixed():
    ch = {"d1_diff": BASE["d1_diff"] - 0.1, "gsm8k_drop": BASE["gsm8k_drop"] + F(6, 100)}
    v = word(para=ch)
    assert v["word"] == AN.MIXED and (v["readings"]["d1_diff"], v["readings"]["gsm8k_drop"]) == (AN.LIGHTER,
                                                                                               AN.HEAVIER)
    # mixed needs learned, dR and dA: otherwise PARA_WORSE
    assert word(para=dict(ch, acq2=F(74, 100)))["word"] == AN.WORSE
    assert word(para=dict(ch, acq1=F(76, 100)), control={"acq1": F(9, 10)})["word"] == AN.WORSE
    # a higher Acq or fewer steps do not turn mixed into better
    assert word(para=dict(ch, acq1=F(19, 20), acq2=F(19, 20)), steps_p={101: 30, 202: 30})["word"] == AN.MIXED


def test_learned_on_the_line_and_below():
    on = {"acq1": F(3, 4), "acq2": F(3, 4)}
    assert word(control=on, para=on)["word"] == AN.SAME_WORD              # 0.75 is learned
    for seed in AN.SEEDS:
        for key in ("acq1", "acq2"):
            v = word(control={key: F(3, 4)}, para={key: F(3, 4)}, per_seed={("P", seed): {key: F(749, 1000)}})
            assert v["word"] == AN.WORSE and v["learned"] is False and "学会不成立" in v["worse"][0]
            assert len(v["worse"]) == 1 and abs(v["dR" if key == "acq1" else "dA"]) < F(1, 20)
    # learned is every seed, not the mean; and it is PARA's: a control below 0.75 changes nothing
    v = word(per_seed={("P", 101): {"acq1": F(74, 100)}, ("P", 202): {"acq1": F(9, 10)}})
    assert v["word"] == AN.WORSE and v["learned"] is False
    v = word(control={"acq1": F(3, 4) - F(1, 100), "acq2": F(3, 4)}, para=on)
    assert v["learned"] is True and v["word"] == AN.SAME_WORD


def test_dr_and_da_on_the_line_and_below():
    hi = F(9, 10)
    for key, name in (("acq1", "dR"), ("acq2", "dA")):
        v = word(control={key: hi}, para={key: hi - F(1, 20)})
        assert v[name] == F(-1, 20) and v["word"] == AN.SAME_WORD           # exactly -0.05: not worse
        v = word(control={key: hi}, para={key: hi - F(51, 1000)})
        assert v["word"] == AN.WORSE and len(v["worse"]) == 1 and "< −0.05" in v["worse"][0]
    # the two-seed means decide: -0.12 in one seed and +0.02 in the other is -0.05
    v = word(control={"acq1": hi}, per_seed={("P", 101): {"acq1": hi - F(12, 100)},
                                             ("P", 202): {"acq1": hi + F(2, 100)}})
    assert v["dR"] == F(-1, 20) and v["word"] == AN.SAME_WORD


def test_the_mean_of_dr_and_da_on_the_line():
    lo = F(3, 4)
    # (dR + dA) / 2 = +0.05 exactly: PARA_BETTER; just below: PARA_SAME
    v = word(control={"acq1": lo}, para={"acq1": lo + F(1, 10)})
    assert v["mean_delta"] == F(1, 20) and v["word"] == AN.BETTER and "(ΔR + ΔA) / 2" in v["better"][0]
    assert word(control={"acq2": lo}, para={"acq2": lo + F(1, 10)})["word"] == AN.BETTER    # dA counts as dR does
    v = word(control={"acq1": lo}, para={"acq1": lo + F(99, 1000)})
    assert v["mean_delta"] == F(99, 2000) and v["word"] == AN.SAME_WORD
    v = word(control={"acq1": lo, "acq2": lo}, para={"acq1": lo + F(1, 20), "acq2": lo + F(1, 20)})
    assert v["mean_delta"] == F(1, 20) and v["word"] == AN.BETTER
    # dA on its line with a large dR: better; dA below its line: worse whatever the mean
    v = word(control={"acq1": lo, "acq2": F(17, 20)}, para={"acq1": lo + F(1, 5), "acq2": F(4, 5)})
    assert (v["dA"], v["mean_delta"], v["word"]) == (F(-1, 20), F(3, 40), AN.BETTER)
    v = word(control={"acq1": lo, "acq2": F(17, 20)}, para={"acq1": lo + F(1, 5), "acq2": F(79, 100)})
    assert v["mean_delta"] > F(1, 20) and v["word"] == AN.WORSE


def test_the_step_ratio_on_the_line_and_the_cap():
    v = word(steps_p={101: 60, 202: 75})                                   # 135 / 180 = 0.75
    assert v["step_ratio"] == F(3, 4) and v["word"] == AN.BETTER and "步数比" in v["better"][0]
    v = word(steps_p={101: 60, 202: 76})
    assert v["step_ratio"] == F(136, 180) and v["word"] == AN.SAME_WORD
    assert AN.step_ratio({101: 300, 202: 300}, {101: 300, 202: 150}) == F(3, 4)    # NEVER counts as 300
    assert AN.step_ratio({101: 90, 202: 87}, {101: 90, 202: None}) is None
    assert AN.step_ratio({101: 90}, {101: 90, 202: 90}) is None
    # fewer steps with a heavier ruler: worse; with dR below the line: worse
    assert word(steps_p={101: 30, 202: 30}, para={"gsm8k_drop": F(1, 5)})["word"] == AN.WORSE
    assert word(steps_p={101: 30, 202: 30}, para={"acq1": F(3, 4)}, control={"acq1": F(9, 10)})["word"] == AN.WORSE
    # more steps alone is not worse
    assert word(steps_p={101: 300, 202: 300})["word"] == AN.SAME_WORD


def test_the_rulers_are_two_seed_means():
    v = word(per_seed={("P", 101): {"gsm8k_drop": BASE["gsm8k_drop"] + F(12, 100)}})
    assert v["readings"]["gsm8k_drop"] == AN.HEAVIER and v["word"] == AN.WORSE
    v = word(per_seed={("P", 101): {"gsm8k_drop": BASE["gsm8k_drop"] + F(10, 100)}})       # mean 0.05: on the line
    assert v["readings"]["gsm8k_drop"] == AN.SAME and v["word"] == AN.SAME_WORD
    item = [i for i in v["items"] if "GSM8K" in i["item"]][0]
    assert item["value"] == F(-1, 20) and item["para_mean"] == F(3, 20) and item["control_mean"] == F(1, 10)


@pytest.mark.parametrize("who", [("C", 101), ("C", 202), ("P", 101), ("P", 202)])
def test_a_missing_model_is_invalid_and_listed(who):
    name = "CONS" if who[0] == "C" else "PARA"
    v = word(per_seed={who: None}, why={(name, who[1]): "why it is missing"})
    assert v["word"] == AN.INVALID and v["missing"] >= 7 and v["listed"] == v["missing_listed"]
    assert all("why it is missing" in x or "ΔR 或 ΔA 缺失" in x for x in v["listed"])
    assert v["learned"] is (None if who[0] == "P" else True)


@pytest.mark.parametrize("key", ["acq1", "acq2"] + list(LINES))
def test_a_missing_value_or_step_is_invalid(key):
    v = word(per_seed={("P", 202): {key: None}})
    assert v["word"] == AN.INVALID and len(v["listed"]) == (3 if key.startswith("acq") else 1)
    v = word(per_seed={("C", 101): {key: None}})
    assert v["word"] == AN.INVALID and len(v["listed"]) == (2 if key.startswith("acq") else 1)
    v = word(steps_c={101: 90, 202: None}, why={("CONS", 202): "cut"})
    assert v["word"] == AN.INVALID and v["listed"] == ["步数比 = PARA 的平均停止步 ÷ CONS 的平均停止步（CONS 种子 202：没有停止步（cut））"]


def test_a_measured_item_that_makes_worse_holds_with_something_missing():
    # learned fails in the measured seed; the other PARA seed is missing
    v = word(per_seed={("P", 101): {"acq2": F(1, 2)}, ("P", 202): None})
    assert v["word"] == AN.WORSE and v["missing"] > 0 and v["missing_listed"] and v["listed"] == v["worse"]
    # dR < -0.05 measured; the whole control record of one ruler missing
    v = word(para={"acq1": F(3, 4)}, control={"acq1": F(9, 10)}, per_seed={("C", 202): {"ifeval_loose_drop": None}})
    assert v["word"] == AN.WORSE and v["missing"] == 1
    # learned fails and the control is absent altogether (its record not usable): still PARA_WORSE
    v = word(para={"acq1": F(1, 2)}, per_seed={("C", 101): None, ("C", 202): None}, steps_c={})
    assert v["word"] == AN.WORSE and v["learned"] is False
    # a heavier ruler with another ruler missing: the missing one could be lighter (PARA_MIXED): INVALID
    v = word(para={"gsm8k_drop": BASE["gsm8k_drop"] + F(1, 10)}, per_seed={("P", 202): {"ifeval_loose_drop": None}})
    assert v["word"] == AN.INVALID and v["readings"]["gsm8k_drop"] == AN.HEAVIER
    # what speaks for PARA_BETTER with something missing: INVALID
    assert word(para={"d1_diff": 0.0}, per_seed={("C", 101): {"d2prime_drop": None}})["word"] == AN.INVALID
    assert word(steps_p={101: 30, 202: None})["word"] == AN.INVALID


def test_values_read_from_json_strings_give_the_same_verdict():
    c = {s: dict(BASE) for s in AN.SEEDS}
    p = {s: dict(BASE, d1_diff=0.0, acq1=F(17, 20)) for s in AN.SEEDS}
    as_json = lambda x: {int(k): v for k, v in json.loads(json.dumps(AN.AN6._plain(x))).items()}    # noqa: E731
    assert AN.AN6._plain(AN.verdict(as_json(c), as_json(p), STEPS, STEPS)) == \
        AN.AN6._plain(AN.verdict(c, p, STEPS, STEPS))


# ------------------------------------------------------------------------------------------------ no TEST

def test_sources_name_no_test():
    hits = []
    for p in sorted(x for x in HERE.glob("*.py") if not x.name.startswith("test_")):
        text = p.read_text(encoding="utf-8")
        assert text.startswith('"""SANDBOX：不是证据\n'), p.name
        for i, ln in enumerate(text.splitlines(), 1):
            hits += [(p.name, i, pat) for pat in T16.FORBIDDEN if re.search(pat, ln)]
        assert "evaluate_model(" not in text          # the rulers are run_sb6.measure's (DEV parts only; SB6's test)
    assert hits == []


def test_guard_refuses_a_test_file_and_lets_the_records_through():
    for name in SD.TEST_GUARD_NAMES:
        p = SD.E2B_RESULTS / name
        assert name not in SD.RESULTS_ALLOWED
        if p.exists():
            before = len(SD._GUARD["refused"])
            with pytest.raises(PermissionError, match="SB4 TEST guard"):
                open(p, "rb").close()
            assert SD._GUARD["refused"][before:] == [str(p)]
    for p in RUN.RECORDS_READ + (EST.EST16.SB6_RESULT,):
        open(p, "rb").close()


# ------------------------------------------------------------------------------------------------ time rules

@pytest.mark.parametrize("name", ["hard", "soft"])
def test_simulated_scenarios(name):
    rows, end = EST.simulate(EST.sim_ops(name))
    assert {r["model"]: r["status"] for r in rows} == EST.SIM_EXPECT[name]
    assert [r["status"] for r in rows] == ["DONE", "DONE", "CUT" if name == "hard" else "NOT_RUN"]
    if name == "hard":
        # PARA-101 ends before 55 minutes, so PARA-202 starts and the 60-minute rule cuts it before an operation
        assert rows[1]["end_clock"] < 3300 and end <= 3600 and "not started" in rows[2]["stop"]
    else:
        assert rows[1]["end_clock"] >= 3300 and rows[2]["done_ops"] == 0


def test_estimate_cases_and_the_sb18g_decision():
    m, src = EST.measured()
    assert set(src) == set(m) and m["gen_para"]["n"] == 20 and 0 < m["gen_para"]["mean"] <= m["gen_para"]["max"]
    assert EST.FIRST_ESTIMATE["gen_para"] > m["gen_para"]["max"] * 1.5
    for case in ("EXPECTED", "SLOW"):
        ops = EST.run_ops(case, m)
        rows, end = EST.simulate(ops)
        assert [r["status"] for r in rows] == ["DONE"] * 3 and end < 3300, case
        assert [o[0] for o in ops["generation"]] == ["load", "verify_n"] + ["gen_para"] * 8
        assert [o[0] for o in ops["PARA-101"]][:2] == ["load", "step_F12"]
    one = EST.run_ops("LATEST", m)["PARA-101"]
    assert sum(1 for o in one if o[0] == "step_F12") == 300
    rows, _ = EST.simulate(EST.run_ops("LATEST", m))
    assert [r["status"] for r in rows] == ["DONE", "DONE", "CUT"]        # reported: two seeds at the cap do not fit
    rows, _ = EST.simulate(EST.run_ops("LATEST", m, generation=False))
    assert [r["status"] for r in rows][-1] == "CUT"                       # ... with or without the generation
    alone = EST.run_ops("EXPECTED", m, generation=False)
    assert alone["generation"] == [] and [o[0] for o in alone["PARA-101"]][:3] == ["load", "verify_n", "step_F12"]
    d = EST.decision(m)
    assert d["in_one_run"] is True and d["fits_with_generation"] == {"EXPECTED": True, "SLOW": True, "LATEST": False}
    assert d["fits_seeds_alone"] == d["fits_with_generation"]
    assert d["latest_stop"] == {"with_generation": 225, "seeds_alone": 237}
    assert set(EST.SIM_COSTS["hard"]) == set(EST.FIRST_ESTIMATE)


def test_guard_stops_an_operation_that_would_end_after_the_limit():
    clock = T16.FakeClock()
    g = LM.Guard(EST.FIRST_ESTIMATE, "SB18", now=clock.now, watchdog=False)
    g.start()
    clock.t = 3301.0
    with pytest.raises(LM.TimeLimit):                  # a generation batch: first estimate 300 s, 3301 + 300 > 3600
        with LM.operation(g, LM.Memory("cpu"), {}, {})("gen_para", "a batch"):
            pass
    assert not g.may_start_run()
    clock.t = 3299.0
    assert g.may_start_run()
    with LM.operation(g, LM.Memory("cpu"), {}, {})("gen_para", "a batch"):
        clock.t += 16.0
    clock.t = 3570.0                                   # now 1.5 x the largest so far (16 s) decides: 3594 <= 3600
    with LM.operation(g, LM.Memory("cpu"), {}, {})("gen_para", "a batch"):
        pass
    clock.t = 3595.0
    with pytest.raises(LM.TimeLimit):
        with LM.operation(g, LM.Memory("cpu"), {}, {})("step_F12", "a step"):
            pass


# ------------------------------------------------------------------------------------------------ the records

def _smoke(key):
    p = RUN.RECORD_DEFAULT[key][True]
    if not p.exists():
        pytest.skip("no %s smoke output %s" % (key.upper(), p))
    return p, json.loads(p.read_text(encoding="utf-8"))


def _mine_smoke(d=None):
    p = (d or RUN.SMOKE_DIR) / RUN.RESULT_JSON
    if not p.exists():
        pytest.skip("no smoke output %s" % p)
    return json.loads(p.read_text(encoding="utf-8"))


def _write(tmp_path, rec, name="rec.json"):
    p = tmp_path / name
    p.write_text(json.dumps(rec, ensure_ascii=False), encoding="utf-8")
    return p


OK = lambda rel: (True, None)       # noqa: E731


def _unusable(got, match):
    assert got["usable"] is False and got["record"] is None and got["sha256"] is None, got["why"]
    assert re.search(match, got["why"]), got["why"]
    assert not got["why"].startswith("REFUSED")
    return got


@pytest.mark.parametrize("key", ["sb16", "sb17"])
def test_a_record_that_passes_is_usable_and_one_that_is_absent_is_not(key, tmp_path):
    p, rec = _smoke(key)
    got = RUN.read_record(key, p, True, "cpu (smoke)")
    assert got["usable"] and got["why"] is None and got["record"] == rec
    assert got["sha256"] == hashlib.sha256(p.read_bytes()).hexdigest()
    assert got["path"] == "metrix/sandbox/%s/smoke/%s_result.json" % (key, key)
    _unusable(RUN.read_record(key, tmp_path / "none.json", True, "x"), "does not exist")       # no SystemExit
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    _unusable(RUN.read_record(key, bad, True, "x"), "JSONDecodeError")
    s = RUN.record_summary(got)
    assert s["usable"] and s["sha256"] == got["sha256"] and set(s["units"].values()) == {"DONE"}
    gone = RUN.record_summary(RUN.read_record(key, tmp_path / "none.json", True, "x"))
    assert set(gone) == {"path", "usable", "why", "sha256"} and gone["path"] == str(tmp_path / "none.json")
    assert gone["why"].startswith("%s's result %s does not exist" % (key.upper(), tmp_path / "none.json"))


@pytest.mark.parametrize("key", ["sb16", "sb17"])
def test_each_failing_check_makes_the_record_not_usable(key, tmp_path, monkeypatch):
    p, rec = _smoke(key)
    other = "sb17" if key == "sb16" else "sb16"
    # the other run's result, or no result at all
    _unusable(RUN.read_record(key, _smoke(other)[0], True, "x"), "not an %s result" % key.upper())
    _unusable(RUN.read_record(key, _write(tmp_path, dict(rec, label="x")), True, "x"), "not an %s result" % key.upper())
    _unusable(RUN.read_record(key, _write(tmp_path, {k: v for k, v in rec.items() if k != "rulers"}), True, "x"),
              "not an %s result" % key.upper())
    # a smoke output in the A100 run, an A100 result in the smoke
    _unusable(RUN.read_record(key, p, False, "x"), "is a smoke output, this run is the A100 run")
    a100 = dict(rec, smoke=None)
    if key == "sb16":
        a100["for_sb17"] = dict(rec["for_sb17"], smoke=None)
    _unusable(RUN.read_record(key, _write(tmp_path, a100), True, "x"), "is an A100 result, this run is a smoke")
    # the A100 run: inside the repository, committed as it is, the same device full name
    q = _write(tmp_path, a100)
    _unusable(RUN.read_record(key, q, False, "cpu (smoke)"), "outside the repository")
    monkeypatch.setattr(RUN, "REPO", tmp_path.resolve())
    monkeypatch.setattr(R17, "REPO", tmp_path.resolve())
    _unusable(RUN.read_record(key, q, False, "cpu (smoke)", committed=lambda rel: (False, "origin/metrix-e2")),
              "not committed as it is in origin/metrix-e2")
    _unusable(RUN.read_record(key, q, False, "cpu (smoke)", committed=lambda rel: (False, "HEAD")),
              "not committed as it is in HEAD")
    _unusable(RUN.read_record(key, q, False, "NVIDIA A100-SXM4-80GB", committed=OK), "the same device full name")
    assert RUN.read_record(key, q, False, "cpu (smoke)", committed=OK)["usable"]
    # other code
    name = "%s/run_%s.py" % (key, key)
    changed = copy.deepcopy(a100)
    changed["code_sha256"][name] = "0" * 64
    _unusable(RUN.read_record(key, _write(tmp_path, changed), False, "cpu (smoke)", committed=OK),
              "other code than this run's in %s" % name)
    changed = copy.deepcopy(a100)
    del changed["code_sha256"]["metrix_e2b/train.py"]
    _unusable(RUN.read_record(key, _write(tmp_path, changed), False, "cpu (smoke)", committed=OK),
              "metrix_e2b/train.py")


def test_the_code_sb17_ran_is_compared_file_by_file():
    now = RUN.code_now17()
    assert {"sb17/run_sb17.py", "sb17/sb17_analysis.py", "sb16/sb16_train.py", "sb6/run_sb6.py", "sb4/sb4_eval.py",
            "sb3/sb3_train.py", "metrix_e2b/train.py", "metrix_e2b/evaluate.py"} <= set(now)
    assert not any(k.startswith("sb18/") for k in now)             # SB18's files are not code SB17 ran
    assert not any(k.split("/", 1)[1].startswith("test_sb") for k in now)
    _, rec = _smoke("sb17")
    assert {k: rec["code_sha256"][k] for k in now} == now


def test_sb16s_own_checks_still_apply(tmp_path):
    _, rec = _smoke("sb16")
    other = copy.deepcopy(rec)
    other["for_sb17"]["seeds"]["202"]["missing"] = True
    _unusable(RUN.read_record("sb16", _write(tmp_path, other), True, "x"), "for_sb17 does not match")


@pytest.mark.parametrize("key", ["sb16", "sb17"])
def test_rulers_and_n_must_be_this_runs(key):
    p, rec = _smoke(key)
    rulers = rec["rulers"]
    fresh = lambda: RUN.read_record(key, p, True, "x")              # noqa: E731
    assert RUN.check_rulers(key, fresh(), rulers, None, True)["usable"]
    assert len(rulers) == 15
    for k in rulers:
        mine = copy.deepcopy(rulers)
        mine[k] = "other"
        got = RUN.check_rulers(key, fresh(), mine, None, True)
        assert got["usable"] is False and got["record"] is None and got["sha256"]      # the file was read: its sha256
        assert ("%s's rulers differ from this run's in %s" % (key.upper(), k)) in got["why"]
        assert key == "sb16" or "SB16" not in got["why"]
    # the A100 run: the record's N is E2B's N
    got = fresh()
    got["record"] = dict(rec, n=dict(rec["n"], state_sha256="a" * 64))
    assert RUN.check_rulers(key, got, rulers, "a" * 64, False)["usable"]
    got = RUN.check_rulers(key, got, rulers, "b" * 64, False)
    assert got["usable"] is False and got["record"] is None and "N state_sha256" in got["why"]
    # a record that is already not usable stays as it is
    gone = {"usable": False, "why": "w", "record": None, "sha256": None, "path": "p"}
    assert RUN.check_rulers(key, dict(gone), rulers, None, True) == gone


def _learned(res):
    res = copy.deepcopy(res)
    res.pop("analysis", None)
    for u in res["units"]:
        if u["name"].startswith("PARA-"):
            u["evaluation"]["summary"].update(acq1="4/5", acq2="4/5")
    return res


def test_a_record_that_is_not_usable_gives_missing_comparisons_only_where_it_is_needed():
    res = _learned(_mine_smoke())
    rec16, rec17 = _smoke("sb16")[1], _smoke("sb17")[1]
    full = AN.analyze(res, rec16, rec17)
    assert full["verdict"]["missing"] == 0 and full["verdict_vs_direct"]["missing"] == 0
    assert full["verdict"]["word"] == AN.BETTER and full["verdict_vs_direct"]["word"] == "VS_DIRECT_PARA_BETTER"
    # SB17's record not usable: the verdict against CONS is INVALID, the one against DIRECT is unchanged
    r = dict(res, sb17={"path": "p", "usable": False, "why": "SB17's result p does not exist", "sha256": None})
    an = AN.analyze(r, rec16, None)
    v = an["verdict"]
    assert v["word"] == AN.INVALID and v["learned"] is True and v["missing"] == 8        # dR, dA, mean, 4 rulers, ratio
    assert all("does not exist" in x or "ΔR 或 ΔA 缺失" in x for x in v["listed"])
    assert AN.AN6._plain(an["verdict_vs_direct"]) == AN.AN6._plain(full["verdict_vs_direct"])
    assert an["models"]["CONS-101"]["values"] is None and an["models"]["PARA-101"]["values"] is not None
    assert an["means"]["CONS"]["acq1"] is None and an["means"]["PARA"]["acq1"] == F(4, 5)
    assert an["training"]["CONS"]["total"] is None and an["training"]["sentence_ratio"]["CONS"] is None
    assert an["cons_intervals"] is None and an["direct_intervals"] is not None
    text = AN.summary_md(r, an, None)
    assert text.startswith("SANDBOX：不是证据 · 判定：INVALID\n对照 DIRECT 的判定：VS_DIRECT_PARA_BETTER\n")
    assert "**不可用**" in text and "缺失的项" in text and "| CONS-101 | — | — | — | — | — | — | — |" in text
    out = AN.result_text(r, an)
    assert out.split("\n")[:2] == AN.first_lines("INVALID", "VS_DIRECT_PARA_BETTER")
    assert json.loads(out)["verdict"] == "INVALID" and json.loads(out)["verdict_vs_direct"] == "VS_DIRECT_PARA_BETTER"
    # SB16's record not usable: the reverse
    r = dict(res, sb16={"path": "p", "usable": False, "why": "gone", "sha256": None})
    an = AN.analyze(r, None, rec17)
    assert an["verdict_vs_direct"]["word"] == "VS_DIRECT_INVALID"
    assert AN.AN6._plain(an["verdict"]) == AN.AN6._plain(full["verdict"])
    # neither: both INVALID; PARA's own values, table and materials are still reported
    r = dict(res, sb16={"usable": False, "why": "a"}, sb17={"usable": False, "why": "b"})
    an = AN.analyze(r, None, None)
    assert (an["verdict"]["word"], an["verdict_vs_direct"]["word"]) == ("INVALID", "VS_DIRECT_INVALID")
    assert an["templates"]["rows"]["capital.DEV.2"]["PARA"]["mean"] is not None
    assert an["templates"]["rows"]["capital.DEV.2"]["CONS"]["mean"] is None and an["materials"]
    assert "PARA-202" in AN.summary_md(r, an, None)
    # PARA not learned: PARA_WORSE from PARA's own measured values, with both records missing
    an = AN.analyze(dict(_mine_smoke(), sb16={"usable": False}, sb17={"usable": False}), None, None)
    assert (an["verdict"]["word"], an["verdict_vs_direct"]["word"]) == ("PARA_WORSE", "VS_DIRECT_PARA_WORSE")


def test_a_control_seed_without_values_and_a_para_seed_that_was_cut():
    res = _learned(_mine_smoke())
    rec16, rec17 = _smoke("sb16")[1], _smoke("sb17")[1]
    bad = copy.deepcopy(rec16)                          # a DIRECT seed whose replay differed has no values
    u = bad["units"][1]
    u["status"], u["compare"]["equal"], u["compare"]["differing_facts"] = "REPLAY_MISMATCH", False, ["x"]
    bad["for_sb17"] = AN.AN16.for_sb17(bad)
    an = AN.analyze(res, bad, rec17)
    assert an["verdict_vs_direct"]["word"] == "VS_DIRECT_INVALID" and an["verdict"]["word"] == AN.BETTER
    assert any("REPLAY_MISMATCH" in x for x in an["verdict_vs_direct"]["listed"])
    assert an["models"]["DIRECT-202"]["steps"] is None and an["models"]["DIRECT-101"]["steps"] is not None
    cut = copy.deepcopy(res)                            # PARA-202 cut before its evaluation
    u = cut["units"][2]
    u.update(status="CUT", end="time limit: x", evaluation=None, d2prime=None)
    u.pop("gsm8k", None), u.pop("ifeval", None)
    an = AN.analyze(cut, rec16, rec17)
    assert (an["verdict"]["word"], an["verdict_vs_direct"]["word"]) == ("INVALID", "VS_DIRECT_INVALID")
    assert any("PARA-202" in x and "CUT" in x for x in an["verdict"]["listed"])
    assert an["models"]["PARA-202"]["steps"] == u["stop_step"]             # its training had finished
    u["parts_done"] = ["load"]                          # cut during the training: no stop step either
    an = AN.analyze(cut, rec16, rec17)
    assert an["models"]["PARA-202"]["steps"] is None and an["verdict"]["step_ratio"] is None
    # the generation did not finish: both PARA units NOT_RUN, nothing of PARA
    none = copy.deepcopy(res)
    none["units"] = [dict(res["units"][0], status="CUT", end="time limit: g", materials=None)] + [
        {"name": n, "status": "NOT_RUN", "end": "no paraphrase materials", "seconds": {}, "memory": {}}
        for n in ("PARA-101", "PARA-202")]
    an = AN.analyze(none, rec16, rec17)
    assert an["verdict"]["word"] == AN.INVALID and an["materials"] is None
    assert "改写材料没有生成完" in AN.summary_md(none, an, None)


# ------------------------------------------------------------------------------------------------ the units

def _ctx(contract, para=True):
    c = T16.FakeClock()
    g = LM.Guard(EST.FIRST_ESTIMATE, "SB18", now=c.now, watchdog=False)
    g.start()
    logs = []
    var = {b: [[[1]], [[1], [2]], [[1], [2], [3]]] for b in RUN.BATCHES}
    return SimpleNamespace(contract=contract, guard=g, memory=LM.Memory("cpu"), device="cpu", mode=T16.MODE,
                           seqs={"batch1": [[1]] * 3, "batch2": [[1]] * 3}, log=logs.append, write=None, logs=logs,
                           shared={"start": {"a0": F(11, 48), "a0_from": "test"},
                                   "para": {"sha256": "s" * 64, "variants": var} if para else None})


@pytest.fixture
def fakes(monkeypatch):
    calls = {"train": [], "measure": 0}

    class Model:
        pass
    monkeypatch.setattr(R6, "load_n", lambda ctx, op, out: Model())

    def train(model, seqs, spec, contract, mode, device, **kw):
        calls["train"].append((spec, seqs, kw))
        rows = [[["batch1", 1], ["batch1", 2], ["batch2", 1]], [["batch1", 1], ["batch2", 1], ["batch2", 0]]]
        for s, rr in enumerate(rows, 1):
            for b, i in rr:
                seqs[b][i]
            kw["log_fn"]({"step": s, "rows": rr, "seconds": 0.1})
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


def test_unit_trains_cons_spec_on_the_rotating_sentences(contract, fakes):
    ctx, out = _ctx(contract), {}
    RUN.unit_seed(ctx, out, 101)
    (spec, seqs, kw), = fakes["train"]
    cons = CT.cons_spec(contract, 101)
    assert (spec.stage, spec.steps, spec.parts, spec.learning_rate, spec.weight_decay, spec.seed, spec.method) == (
        cons.stage, 300, cons.parts, cons.learning_rate, cons.weight_decay, 101, "F")
    assert spec.run == "PARA-101" and kw["step_kind"] == "step_F12" and kw["streams_n"] == 3
    sched = kw["sched"]
    assert (sched.c.coarse, sched.c.fine, sched.threshold, sched.c.stop_level, sched.s_max) == (
        6, 3, F(2, 5), F(4, 5), 300)
    assert all(isinstance(seqs[b], PA.Rotating) for b in RUN.BATCHES) and seqs["batch1"].count == [0, 2, 1]
    assert out["status"] == "DONE" and fakes["measure"] == 1 and out["arm"] == "PARA"
    assert (out["outcome"], out["switch_step"], out["stop_step"], out["stop_value"]) == (T.REACHED, 12, 18, F(4, 5))
    assert out["sentences"] == {"steps": 18, "per_step": 12, "sentences": 216, "batch1": 108, "batch2": 108}
    assert out["paraphrase"]["materials_sha256"] == "s" * 64
    assert out["paraphrase"]["list_lengths"] == {"batch1": [1, 2, 3], "batch2": [1, 2, 3]}
    assert [(e["appearance"], e["variants"]) for e in out["log"]] == [([0, 0, 0], [0, 0, 0]), ([1, 1, 0], [1, 1, 0])]
    assert AN._stop_step(out) == 18


def test_without_materials_the_seeds_are_not_run(contract, fakes):
    ctx, units_out = _ctx(contract, para=False), []
    end = R6.run_units(ctx, units_out, [("PARA-%d" % s, (lambda s_: lambda c, o: RUN.unit_seed(c, o, s_))(s))
                                        for s in (101, 202)])
    assert [u["status"] for u in units_out] == ["NOT_RUN", "NOT_RUN"] and fakes["train"] == [] and end
    assert all("no paraphrase materials" in u["end"] for u in units_out)


def test_time_limit_in_the_training_keeps_the_steps(contract, fakes, monkeypatch):
    def train(model, seqs, spec, contract, mode, device, **kw):
        kw["progress"].update(trained=40, schedule=kw["sched"])
        raise LM.TimeLimit("check not started")
    monkeypatch.setattr(CT, "train_f", train)
    ctx, units_out = _ctx(contract), []
    end = R6.run_units(ctx, units_out, [("PARA-101", lambda c, o: RUN.unit_seed(c, o, 101)),
                                        ("PARA-202", lambda c, o: RUN.unit_seed(c, o, 202))])
    assert [u["status"] for u in units_out] == ["CUT", "NOT_RUN"] and end.startswith("time limit during PARA-101")
    assert units_out[0]["steps_run"] == 40 and units_out[0]["sentences"]["sentences"] == 480
    assert fakes["measure"] == 0 and units_out[0]["evaluation"] is None and AN._stop_step(units_out[0]) is None


def test_smoke_design_walks_the_designed_paths(contract):
    for name, (outcome, sw, stop, n_checks) in RUN.SMOKE_EXPECT.items():
        d = RUN.SMOKE_DESIGN[name]
        vals = {q: (F(d["batch1"](q), 100), F(d["batch2"](q), 100)) for q in range(1, 301)}
        got = T16.walk(contract, vals, a0=R17.SMOKE_A0)
        assert got[:3] == (outcome, sw, stop) and len(got[4]) == n_checks, name


# ------------------------------------------------------------------------------------------------ outputs

def test_smoke_output_when_present():
    res = _mine_smoke()
    text = (RUN.SMOKE_DIR / RUN.RESULT_JSON).read_text(encoding="utf-8")
    an = res["analysis"]
    w, wd = an["verdict"]["word"], an["verdict_vs_direct"]["word"]
    assert text.split("\n")[:2] == AN.first_lines(w, wd) and (res["verdict"], res["verdict_vs_direct"]) == (w, wd)
    summ = (RUN.SMOKE_DIR / RUN.SUMMARY_MD).read_text(encoding="utf-8")
    assert summ.split("\n")[:2] == ["SANDBOX：不是证据 · 判定：%s" % w, "对照 DIRECT 的判定：%s" % wd]
    assert (w, wd) == ("PARA_WORSE", "VS_DIRECT_PARA_WORSE")             # a random model has learned nothing
    assert res["smoke"] and res["exit_code"] == 0 and res["test_guard_refused"] == []
    assert [(u["name"], u["status"]) for u in res["units"]] == [(n, "DONE") for n in RUN.UNITS]
    assert res["sb16"]["usable"] and res["sb17"]["usable"]
    for key in ("sb16", "sb17"):
        p, rec = _smoke(key)
        assert res[key]["sha256"] == hashlib.sha256(p.read_bytes()).hexdigest() and res["rulers"] == rec["rulers"]
    now = {"%s/%s" % (q.parent.name, q.name): hashlib.sha256(q.read_bytes()).hexdigest()
           for d in RUN.CODE_DIRS for q in sorted(d.glob("*.py")) if not q.name.startswith("test_")}
    assert {k: res["code_sha256"][k] for k in now} == now, "run the SB18 smoke again after a code change"
    # the materials: the designed answers, the prompt, the fragments, the record of every fact
    g = res["units"][0]
    mat = g["materials"]
    assert mat["prompt"] == PA.PROMPT == res["plan"]["para"]["prompt"] and len(mat["sha256"]) == 64
    assert [f["text"] for f in mat["fragments"]] == FRAGMENTS and mat["choices"] == list(PA.CHOICES)
    assert not Path(mat["file"]).resolve().is_relative_to(SD.REPO_ROOT)   # outside the repository
    kept = list(mat["kept_per_fact"].values())
    assert len(kept) == 40 and kept == [j % 4 for j in range(40)]
    st = mat["stats"]
    assert st["kept"]["facts_with_0"] == 10 and st["kept"]["facts_below_3"] == 30 and st["kept"]["total"] == 60
    assert all(st["failed"][r] > 0 for r in PA.RULES) and st["candidates"] - st["rejected"] == 60
    assert g["generation"]["batches"] == EST.SMOKE_GEN_BATCHES == len(mat["batch_seconds"])
    assert set(g["seconds"]) == {"load", "verify_n", "gen_para"}
    # the training: SB17's designed paths, the rotation recomputed from the log
    for u in res["units"][1:]:
        outcome, sw, stop, n_checks = RUN.SMOKE_EXPECT[u["name"]]
        assert (u["outcome"], u["switch_step"], u["stop_step"], len(u["checks"])) == (outcome, sw, stop, n_checks)
        assert u["paraphrase"]["materials_sha256"] == mat["sha256"]
        lens = u["paraphrase"]["list_lengths"]
        assert lens["batch1"] + lens["batch2"] == [1 + k for k in kept]
        counts = {b: [0] * 20 for b in RUN.BATCHES}
        counts["n"] = lens
        for e in u["log"]:
            assert [b for b, _ in e["rows"]] == ["batch1"] * 6 + ["batch2"] * 6
            exp = PA.expected_uses([tuple(r) for r in e["rows"]], counts)
            assert [x[2] for x in exp] == e["appearance"] and [x[3] for x in exp] == e["variants"], e["step"]
        assert len(u["log"]) == stop and u["sentences"]["sentences"] == 12 * stop
        assert all(set(e["variants"]) == {0} for e in u["log"][:3])       # 20 rows per batch: steps 1-3 originals
        assert {"train", "evaluation", "d2prime", "gsm8k", "ifeval"} <= set(u["parts_done"])
        assert set(u["seconds"]) >= {"load", "step_F12", "check_coarse", "evaluation", "d2prime", "gen_gsm8k",
                                     "gen_ifeval"}
    para = {r["name"]: r["variant_use"] for r in an["para"]}
    assert para["PARA-101"]["reads"] == 216 and 0 < para["PARA-101"]["paraphrase_reads"] < 216
    assert set(an["intervals"]) == {"PARA-101", "PARA-202"}
    assert set(an["direct_intervals"]) == {"DIRECT-101", "DIRECT-202"}
    assert set(an["cons_intervals"]) == {"CONS-101", "CONS-202"}
    assert an["templates"]["focus"] == list(AN.FOCUS) and len(an["templates"]["templates"]) == 8
    assert an["training"]["PARA"]["total"]["sentences"] == 12 * (18 + 12)
    # the same stream, design and seeds as SB17's smoke: the same rows in every step (the losses of two smokes run
    # on different machines are not compared: PARA = CONS step by step is the small-model test above, in one process)
    cons = {u["name"]: u for u in _smoke("sb17")[1]["units"]}
    for u in res["units"][1:]:
        c = cons[u["name"].replace("PARA", "CONS")]
        assert [e["rows"] for e in u["log"]] == [e["rows"] for e in c["log"]]
        assert u["log"][0]["loss"] == pytest.approx(c["log"][0]["loss"], rel=1e-4)      # before any update


@pytest.mark.parametrize("name", ["hard", "soft"])
def test_sim_smoke_outputs_when_present(name):
    res = _mine_smoke(RUN.SIM_DIR / name)
    assert {x["name"]: x["status"] for x in res["units"]} == EST.SIM_EXPECT[name]
    _, end = EST.simulate(EST.sim_ops(name))
    assert res["gpu_seconds"] == pytest.approx(end) and res["exit_code"] == 0
    v = res["analysis"]["verdict"]
    assert res["verdict"] == v["word"] and v["word"] in (AN.WORSE, AN.INVALID) and v["missing"] > 0
    assert any("PARA-202" in x for x in v["missing_listed"])
    assert res["units"][0]["materials"]["stats"]["kept"]["total"] == 60


def test_analysis_script_recomputes_the_smoke_outputs():
    for d in (RUN.SMOKE_DIR, RUN.SIM_DIR / "hard", RUN.SIM_DIR / "soft"):
        p = d / RUN.RESULT_JSON
        if not p.exists():
            pytest.skip("no smoke output %s" % p)
        got = subprocess.run([sys.executable, str(HERE / "sb18_analysis.py"), str(p)], cwd=str(SD.REPO_ROOT),
                             capture_output=True, text=True, env={k: v for k, v in os.environ.items()
                                                                   if k != "PYTHONPATH"})
        assert got.returncode == 0 and "RESULT: PASS" in got.stdout, got.stdout + got.stderr


def test_summary_renders_from_the_json_also_as_an_a100_result():
    res = _mine_smoke()
    an = res.pop("analysis")
    assert AN.summary_md(res, an, res["smoke"]) == (RUN.SMOKE_DIR / RUN.SUMMARY_MD).read_text(encoding="utf-8")
    res = _learned(res)
    res["smoke"] = None
    an = AN.analyze(res, _smoke("sb16")[1], _smoke("sb17")[1])
    text = AN.summary_md(res, an, None)
    assert an["verdict"]["word"] == AN.BETTER
    assert text.startswith("SANDBOX：不是证据 · 判定：PARA_BETTER\n对照 DIRECT 的判定：VS_DIRECT_PARA_BETTER\n")
    for s in ("使 PARA_BETTER 成立的项", "三种做法的训练量", "DIRECT-202", "CONS-202", "PARA-202", "ΔR", "ΔA", "步数比",
              "IFEval loose 下降", "0.0555", "★ capital.DEV.2", "★ founder.DEV.1", "★ river.DEV.2", "改写材料",
              "生成提示", "what is the capital of", "保留 0 句的事实"):
        assert s in text, s
    assert "冒烟" not in text


def test_run_on_a100_commands():
    p = HERE / "RUN_ON_A100.md"
    if not p.exists():
        pytest.skip("RUN_ON_A100.md not written yet")
    text = T16.check_manual(p, ("run_sb16.py --inputs", "run_sb17.py --inputs", "run_sb18.py --inputs",
                                "sb16_analysis.py", "sb17_analysis.py", "sb18_analysis.py", "sb18_estimate.py",
                                "618c4fd8c5ac3037f158a4475749a8fb244d9e80", "metrix/sandbox/sb18/"))
    blocks = "".join(re.findall(r"```bash\n(.*?)```", text, flags=re.S))
    assert "--smoke" not in blocks and "rm " not in blocks
    # the order of the three runs
    order = [blocks.index("run_sb%d.py --inputs" % n) for n in (16, 17, 18)]
    assert order == sorted(order)
    for s in ("$WORK", "$INPUTS", "$VENV"):
        assert s in text
