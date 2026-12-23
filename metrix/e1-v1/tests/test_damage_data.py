"""Damage evaluation sets (protocol v1 sections 7.1, 7.2, 0, 3; damage_data.py): the TEST builders refuse in the
current state before any TEST source is opened (Task Order section 5: "TEST 部分只能由第 10 步调用"); with the refusal
replaced (in this process only) their rules are checked on artificial TEST rows written to tmp_path (skip, exclusion
of L8 / L6 / DEV-equal units, ST10 when too few); the D2 prompt and the letter check; the row-prefix regex is the
protocol's. No V1 TEST row is generated or read: the artificial rows are made up here and are not from any source."""
import dataclasses
import json

import pytest

from metrix_e1v1 import damage_data as DD
from metrix_e1v1 import data as D
from metrix_e1v1 import interpretations as INT
from metrix_e1v1 import leakage as LK
from metrix_e1v1.errors import ProtocolStop, Halted, ImplementationFail


def test_row_prefix_regex_is_the_protocols(fz):
    assert "`%s`" % DD.ROW_PREFIX.decode("ascii") in fz.protocol_text


def test_d2_prompt_format(fz):
    dp = DD.damage_params(fz)
    p = DD.d2_prompt(dp, "  What is 2+2? \n", [" 3", 4, "five ", "6"])
    assert p == dp.d2_instruction + "\n\nWhat is 2+2?\nA. 3\nB. 4\nC. five\nD. 6"
    assert dp.d2_instruction in fz.protocol_text


def test_d2_dev_items_have_the_prompt_form(fz, generated):
    dp = DD.damage_params(fz)
    rows = D.FZ.read_jsonl(generated["dir"] / "d2_dev.jsonl")
    assert [r["item"] for r in rows] == list(range(800)) and len({r["source_row"] for r in rows}) == 800
    assert {r["answer"] for r in rows} <= set(dp.d2_letters)
    assert all(r["prompt"].startswith(dp.d2_instruction + "\n\n") and "\nD. " in r["prompt"] for r in rows)


class _FakeTok:
    def __init__(self, ids):
        self.ids = ids

    def encode(self, text, add_special_tokens=False):
        return self.ids[text]


def test_letter_tokens(fz, tok):
    dp = DD.damage_params(fz)
    assert DD.check_letter_tokens(dp, tok) == dict(zip(dp.d2_letters, dp.d2_letter_ids))
    two = _FakeTok({" A": [362], " B": [425, 1], " C": [356], " D": [422]})
    with pytest.raises(Halted, match="HALTED: D2 letters are not the single tokens"):
        DD.check_letter_tokens(dp, two)
    other = _FakeTok({" A": [362], " B": [425], " C": [356], " D": [999]})
    with pytest.raises(Halted):
        DD.check_letter_tokens(dp, other)


# ------------------------------------------------------------------------------------- TEST builders refuse

def test_interpretation_statuses_after_the_ruling_on_stage_c():
    """V1-I1 to V1-I6 are ACCEPTED (ruling on stage A, item 1); V1-I7 to V1-I24 are ACCEPTED (ruling on stage B, item
    1) and V1-I25 (IB-37) was registered and accepted by the same ruling (item 4); V1-I26 to V1-I32 are ACCEPTED (ruling
    on stage C, item 1) and V1-I33 (IC-74, the early stop) was registered and accepted by the same ruling (item 4):
    nothing is PENDING (pending() is empty). The texts the ruling amends (items 1 and 2) say what the code does."""
    ids = [e["id"] for e in INT.ENTRIES]
    assert ids == ["V1-I%d" % i for i in range(1, 36)]
    assert [e["status"] for e in INT.ENTRIES[:33]] == ["ACCEPTED（Review Gate 2026-11-29）"] * 33
    assert [e["stage"] for e in INT.ENTRIES[25:33]] == ["C"] * 8
    assert INT.pending() == [] and INT.pending_problem() is None
    text = {e["id"]: e["text"] for e in INT.ENTRIES}
    assert "TEST 评测会话中（TEST 标记提交到结果提交之间）不 fetch，只在本地核对" in text["V1-I1"]       # IC-6
    assert "results/n_dev_record.json" in text["V1-I23"] and "IB-47" in text["V1-I23"]              # IC-19
    assert "the index (0-3) of the correct option" in text["V1-I30"] and "no D2 answer" not in text["V1-I30"]
    for words in ("record.NotCommitted", "ST12 of frozen.load", "a crash before the marker writes no record",
                  "when that commit or push itself fails", "test-generate"):                      # IC-52, IC-50
        assert words in text["V1-I32"], words
    assert "PASS_EARLY_STOP" in text["V1-I33"] and "NOT_PRODUCED" in text["V1-I33"]


def test_interpretation_statuses_after_the_ruling_of_2026_12_02():
    """Stage D: V1-I34 (the preflight's in-training evaluation memory, ruling item 4) and V1-I35 (the TEST memory
    pre-check, ruling item 5) are registered with the status the ruling prescribes; nothing is PENDING."""
    new = {e["id"]: e for e in INT.ENTRIES[33:]}
    assert sorted(new) == ["V1-I34", "V1-I35"]
    assert {e["status"] for e in new.values()} == {"ACCEPTED（Review Gate 2026-12-02）"} == {INT.ACCEPTED_D}
    assert {e["stage"] for e in new.values()} == {"D"}
    assert INT.pending() == [] and INT.pending_problem() is None
    assert "0.80" in new["V1-I34"]["text"] and "max_memory_reserved" in new["V1-I34"]["text"]
    assert "1.5" in new["V1-I35"]["text"] and "no TEST content" in new["V1-I35"]["text"]


def test_a_pending_interpretation_refuses_every_test_path(fz, monkeypatch):
    """While any entry is PENDING every TEST path refuses (Task Order section 2), before anything else is checked."""
    monkeypatch.setattr(INT, "ENTRIES", INT.ENTRIES + ({"id": "V1-I99", "status": INT.PENDING, "stage": "C"},))
    assert INT.pending()[-1] == "V1-I99"
    auth = LK.TestAuthorization(fz.record.commit, "0" * 64, "0" * 64)
    with pytest.raises(ImplementationFail, match="TEST path refused: interpretations not yet ruled by Review Gate: .*V1-I99"):
        LK.verify_authorization(auth, fz)


@pytest.mark.parametrize("auth", [None, "token"])
def test_test_builders_refuse_without_authorization(fz, tmp_path, auth):
    """No TestAuthorization: refused before the (here non-existent) source is opened."""
    dp = DD.damage_params(fz)
    missing = tmp_path / "missing"
    with pytest.raises(ImplementationFail, match="no TestAuthorization"):
        DD.build_d1_test(fz, dp, None, None, missing, [], [], [], auth)
    with pytest.raises(ImplementationFail, match="no TestAuthorization"):
        DD.build_d2_test(fz, dp, missing, [], [], [], auth)
    with pytest.raises(ImplementationFail, match="no TestAuthorization"):
        LK.run_test_part(fz, {}, [], [], [], auth)


def test_test_builders_refuse_in_the_current_state(fz, tmp_path):
    """A TestAuthorization for the freeze commit is refused (the records and the approval TEST needs are not committed
    and pushed: testgate.verify refuses, or BLOCKED when the checkout is not at the remote branch's latest commit;
    nothing is PENDING since the ruling on stage C); one for another commit is refused too. The (here non-existent)
    source is never opened."""
    dp = DD.damage_params(fz)
    missing = tmp_path / "missing"
    auth = LK.TestAuthorization(fz.record.commit, "0" * 64, "0" * 64)
    for build in (lambda: DD.build_d1_test(fz, dp, None, None, missing, [], [], [], auth),
                  lambda: DD.build_d2_test(fz, dp, missing, [], [], [], auth)):
        with pytest.raises((ImplementationFail, ProtocolStop), match="TEST path refused"):
            build()
    with pytest.raises(ImplementationFail, match="authorization for freeze commit"):
        LK.verify_authorization(LK.TestAuthorization("1" * 40, "", ""), fz)
    assert not missing.exists()


# ---------------------------------------------------------------------- TEST rules on artificial rows (no source)

@pytest.fixture
def unlocked(monkeypatch):
    """verify_authorization replaced in this process, so that the TEST rules can be checked on artificial rows."""
    monkeypatch.setattr(LK, "verify_authorization", lambda authorization, fz: None)


class _Ptok:
    """A stand-in for the parcae decoder: 'tokens' are the words themselves."""

    def decode(self, tokens, skip_special_tokens=True):
        return " ".join(tokens)


def _eval_sets(path, rows):
    with open(path, "wb") as fh:
        for domain, split, doc_id, words in rows:
            fh.write(('{"domain": "%s", "split": "%s", "doc_id": %d, "tokens": %s}\n'
                      % (domain, split, doc_id, json.dumps(words.split()))).encode("utf-8"))


def test_d1_test_rules_on_artificial_rows(fz, tok, tmp_path, unlocked):
    dp = dataclasses.replace(DD.damage_params(fz), d1_domains=("books", "c4"), d1_test_skip=2, d1_test_per_domain=2)
    rows = [("books", "test", 1, "skipped one"), ("c4", "test", 2, "c4 skipped one"), ("books", "test", 3, "skipped two"),
            ("books", "dev", 4, "a dev window"), ("c4", "test", 5, "c4 skipped two"),
            ("books", "test", 6, "a dev window"),             # equal ids to a DEV window -> excluded
            ("books", "test", 7, "mentions Zorbaxian here"),  # a V1 string as a whole word -> L8
            ("books", "test", 8, "kept window one"), ("c4", "test", 9, "c4 kept one"),
            ("books", "test", 10, "kept window two"), ("books", "test", 11, "not needed"),
            ("c4", "test", 12, "c4 kept two")]
    src = tmp_path / "eval_sets.jsonl"
    _eval_sets(src, rows)
    dev = [DD._window(dp, tok, _Ptok(), "books", {"doc_id": 4, "tokens": "a dev window".split()})]
    out, info = DD.build_d1_test(fz, dp, tok, _Ptok(), src, dev, [{"text": "x"}], ["Zorbaxian"], authorization=None)
    assert [(w["domain"], w["doc_id"]) for w in out] == [("books", 8), ("books", 10), ("c4", 9), ("c4", 12)]
    assert info["excluded"] == {"books:DEV": 1, "books:L8": 1}
    short = dataclasses.replace(dp, d1_test_per_domain=3)
    with pytest.raises(DD.ST10Error, match="ST10 -> BLOCKED: D1 TEST: domain c4 has 2 windows"):
        DD.build_d1_test(fz, short, tok, _Ptok(), src, dev, [{"text": "x"}], ["Zorbaxian"], authorization=None)


def _parquet(path, rows):
    import pyarrow as pa
    import pyarrow.parquet as pq
    pq.write_table(pa.Table.from_pylist(rows), str(path))


def test_d2_test_rules_on_artificial_rows(fz, tmp_path, unlocked):
    q = [{"question": "Q%d?" % i, "subject": "s", "choices": ["a", "b", "c", "d"], "answer": i % 4} for i in range(8)]
    q[1]["choices"] = ["a", "b", "c"]                      # not exactly 4 options
    q[2]["question"] = "Is Zorbaxian a city?"              # L8
    q[3]["answer"] = 4                                     # answer outside 0-3
    src = tmp_path / "test.parquet"
    _parquet(src, q)
    dp = dataclasses.replace(DD.damage_params(fz), d2_test_rows=8, d2_test_items=3, d2_test_purpose="artificial:order")
    dev_items = [{"prompt": DD.d2_prompt(dp, "Q4?", ["a", "b", "c", "d"])}]          # equal to a DEV prompt
    out, info = DD.build_d2_test(fz, dp, src, dev_items, [{"text": "x"}], ["Zorbaxian"], authorization=None)
    order = list(range(8))
    DD.FZ.rng_rule(dp.data_seed, dp.d2_test_purpose).shuffle(order)
    expect = [i for i in order if i not in (1, 2, 3, 4)][:3]
    assert [x["source_row"] for x in out] == expect and [x["item"] for x in out] == [0, 1, 2]
    assert [x["answer"] for x in out] == [dp.d2_letters[q[i]["answer"]] for i in expect]
    with pytest.raises(DD.ST10Error, match="ST10 -> BLOCKED: D2 TEST: 4 items, the protocol needs 5"):
        DD.build_d2_test(fz, dataclasses.replace(dp, d2_test_items=5), src, dev_items, [{"text": "x"}], ["Zorbaxian"],
                         authorization=None)
    with pytest.raises(DD.ST12Error, match="has 8 rows, the manifest says 9"):
        DD.build_d2_test(fz, dataclasses.replace(dp, d2_test_rows=9), src, dev_items, [{"text": "x"}], [], None)


def test_test_part_report_holds_counts_only(fz, generated, unlocked):
    """Protocol 3 ("L6、L8 的 TEST 部分 … 只输出计数") and 14 (TEST files only as sha256): the TEST-part report of the
    leakage checks carries no TEST question, no TEST n-gram and no unit position, also when every check finds hits.
    Artificial TEST rows (made up here) plant an L4, an L6 and an L8 hit."""
    data = LK.load_data(generated["dir"])
    anchor13 = " ".join(data["anchor_text"][0]["text"].split()[:13])
    v1 = data["facts"][0]["entity"]
    planted_q = data["train_F"][0]["text"]                       # verbatim in a training corpus -> L4
    test_qa = [{"fact_id": "x", "template_id": "x", "question": planted_q},
               {"fact_id": "y", "template_id": "y", "question": "An artificial question?"}]
    general_test = [{"domain": "books", "doc_id": 1, "ids": [1, 2, 3], "text": "artificial window " + anchor13},
                    {"domain": "c4", "doc_id": 2, "ids": [4, 5, 6], "text": "artificial window about " + v1 + "."}]
    d2_test = [{"item": 0, "source_row": 0, "subject": "s", "prompt": "Artificial prompt " + anchor13, "answer": "A"}]
    report = LK.run_test_part(fz, data, test_qa, general_test, d2_test, authorization=None)
    c = report["checks"]
    assert c["L4"]["value"] == 1 and c["L6"]["value"] == {"D1": 1, "D2": 1} and c["L8"]["value"] == {"D1": 1, "D2": 0}
    assert report["result"] == "FAIL"
    assert c["L4"]["detail"] == {"part": "TEST", "questions": 2}
    assert c["L6"]["detail"]["D1"] == {"units": 2, "report_only_token_id_ngrams": 0} and c["L6"]["detail"]["D2"] == {"units": 1}
    assert c["L8"]["detail"]["D1"] == {"units": 2} and c["L8"]["detail"]["D2"] == {"units": 1}
    text = json.dumps(report, ensure_ascii=False)
    for unit in [q["question"] for q in test_qa] + [w["text"] for w in general_test] + [x["prompt"] for x in d2_test]:
        assert unit not in text
    assert "artificial" not in text.lower() and anchor13.split()[0] + '", "' + anchor13.split()[1] not in text
