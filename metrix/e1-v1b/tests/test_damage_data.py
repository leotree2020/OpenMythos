"""Damage evaluation sets (v1 sections 7.1, 7.2, 0, 3, kept by v1b; damage_data.py) and the interpretations
(interpretations.py; Task Order (E1-V1B) sections 1 and 3): the TEST builders refuse in the current state before any
TEST source is opened (v1 Task Order section 5: "TEST 部分只能由第 10 步调用"); with the refusal
replaced (in this process only) their rules are checked on artificial TEST rows written to tmp_path (skip, exclusion
of L8 / L6 / DEV-equal units, ST10 when too few); the D2 prompt and the letter check; the row-prefix regex is the
protocol's. No TEST row is generated or read: the artificial rows are made up here and are not from any source.

Copied from metrix/e1-v1/tests/test_damage_data.py (commit a8de7a43) and adapted to v1b."""
import dataclasses
import json

import pytest

from metrix_e1v1b import damage_data as DD
from metrix_e1v1b import data as D
from metrix_e1v1b import interpretations as INT
from metrix_e1v1b import leakage as LK
from metrix_e1v1b.errors import ProtocolStop, Halted, ImplementationFail


def test_row_prefix_regex_is_the_protocols(fz):
    """v1 section 0 (kept by v1b): the regex is read from the v1 protocol at the v1 freeze commit."""
    assert "`%s`" % DD.ROW_PREFIX.decode("ascii") in fz.v1_protocol_text


def test_d2_prompt_format(fz):
    dp = DD.damage_params(fz)
    p = DD.d2_prompt(dp, "  What is 2+2? \n", [" 3", 4, "five ", "6"])
    assert p == dp.d2_instruction + "\n\nWhat is 2+2?\nA. 3\nB. 4\nC. five\nD. 6"
    assert dp.d2_instruction in fz.v1_protocol_text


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

def _v1_module():
    """The v1 interpretations module at the commit V1_SOURCE names, loaded from git (not from the working tree)."""
    import subprocess
    import types
    src = subprocess.run(["git", "-C", str(D.FZ.default_repo_root()), "show",
                          "a8de7a438cdf2cbb0b205ee0fd64071091967ed2:metrix/e1-v1/src/metrix_e1v1/interpretations.py"],
                         capture_output=True, check=True).stdout.decode("utf-8")
    mod = types.ModuleType("v1_interpretations")
    exec(compile(src, "v1_interpretations", "exec"), mod.__dict__)
    return mod


def test_v1_interpretations_carried_unchanged():
    """Task Order (E1-V1B) section 1: V1-I1 to V1-I35 carried with their ACCEPTED status and source; every field of
    every v1 entry equal to the v1 module at commit a8de7a43; each with its v1b applicability (and a reason where it
    does not apply)."""
    v1 = _v1_module()
    assert "a8de7a438cdf2cbb0b205ee0fd64071091967ed2" in INT.V1_SOURCE
    carried = [e for e in INT.ENTRIES if e["id"].startswith("V1-")]
    assert [e["id"] for e in carried] == ["V1-I%d" % i for i in range(1, 36)] == [e["id"] for e in v1.ENTRIES]
    for mine, theirs in zip(carried, v1.ENTRIES):
        assert {k: v for k, v in mine.items() if k not in ("source", "v1b")} == theirs, mine["id"]
        assert mine["source"] == INT.V1_SOURCE and mine["status"].startswith("ACCEPTED")
        assert mine["v1b"].startswith(("applies", "not applicable: ")), mine["id"]
    assert [e["id"] for e in carried if e["v1b"].startswith("not applicable")] == ["V1-I9"]
    assert v1.pending() == []


def test_v1b_interpretations_are_pending():
    """Task Order (E1-V1B) section 3: the new readings V1B-I<n> (原文, 读法, 理由, 影响的代码位置) are PENDING until
    Review Gate rules; pending() lists exactly them, so every TEST path refuses."""
    new = [e for e in INT.ENTRIES if e["id"].startswith("V1B-")]
    assert [e["id"] for e in new] == ["V1B-I%d" % i for i in range(1, len(new) + 1)] and len(new) == 21
    for e in new:
        assert e["status"] == INT.PENDING and all(e[k] for k in ("protocol", "text", "reason", "where")), e["id"]
    assert INT.pending() == [e["id"] for e in new]
    assert INT.pending_problem() == "interpretations not yet ruled by Review Gate: " + ", ".join(INT.pending())


def test_a_pending_interpretation_refuses_every_test_path(fz, monkeypatch):
    """While any entry is PENDING every TEST path refuses (Task Order section 2), before anything else is checked."""
    assert INT.pending()                                              # the V1B entries (test_v1b_interpretations_are_pending)
    auth = LK.TestAuthorization(fz.record.commit, "0" * 64, "0" * 64)
    with pytest.raises(ImplementationFail, match="TEST path refused: interpretations not yet ruled by Review Gate: V1B-I1, "):
        LK.verify_authorization(auth, fz)
    monkeypatch.setattr(INT, "ENTRIES", tuple(dict(e, status="ACCEPTED (test)") for e in INT.ENTRIES)
                        + ({"id": "V1B-I99", "status": INT.PENDING},))
    assert INT.pending() == ["V1B-I99"]
    with pytest.raises(ImplementationFail, match="not yet ruled by Review Gate: V1B-I99"):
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
    """A TestAuthorization for the freeze commit is refused (the V1B interpretations are PENDING; besides, the records
    and the approval TEST needs are not committed and pushed); one for another commit is refused too. The (here
    non-existent) source is never opened."""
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
