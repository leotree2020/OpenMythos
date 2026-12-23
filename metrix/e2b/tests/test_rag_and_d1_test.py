"""Tests of the Owner's implementation task, part C4, and of the stop-point-1 ruling B4b:

  RAG   the retrieval of protocol 8 is deterministic: the same question gives the same 4 library indices on every call
        and for a fresh library; ties are broken by the library index (ascending); a question that shares no word gets
        indices 0-3; the prompt content is d_1..d_4 one per line, an empty line, the question; RAG refuses split="test"
        outside formal mode.
  D1 TEST (two scenario tests of B4b, on damage_e2.d1_test_core with the production exclusion damage_data._Exclusion
        (L8: an E2 string as a whole word; L6: a 13-gram shared with the anchors) and made-up rows at positions
        125-199; no TEST data):
        (1) one window triggers L8: it is excluded, its position and reason are recorded, generation continues
            (no exception), the other windows are kept, D1 is computed on the kept windows (metrics.d1_windows), and
            the termination check's layout checks of the ST10 record and the TEST result hold; a window triggering L8
            and L6 is recorded as L8;
        (2) a domain with fewer than 60 kept windows: ST10 (BLOCKED) with the per-domain values in the stop, written
            by test_data.write_stop_record into the stop file the pipeline's experiment record reads; E2-I7 reading
            (a) (implementation-ruling patch part A item 3, C item 1): the st10 record of that stop
            (testgate.st10_stop_record) holds only the stop and the per-domain values -- no TEST text, no hash -- and
            passes the termination check's layout check of that record (termination.st10_stop_problems), which
            flags any other field. (The commit, the push and the refusal of a second generation: test_testgate.py.)
"""
import json
import re
from types import SimpleNamespace

import pytest

from metrix_e2b import damage_data as DD
from metrix_e2b import damage_e2 as DE
from metrix_e2b import metrics as MT
from metrix_e2b import mode as M
from metrix_e2b import rag as RG
from metrix_e2b import termination as TM
from metrix_e2b import test_data as TD
from metrix_e2b import testgate as TG
from metrix_e2b.errors import ImplementationFail

# ------------------------------------------------------------------------------------------------ RAG

LIB = [{"text": t} for t in (
    "The capital of Varnholt is Esk.",              # 0
    "Mira Tolan was born in Esk.",                   # 1
    "Varnholt borders the Selen Sea.",              # 2
    "The river Ondra flows into the Selen Sea.",    # 3
    "Esk lies on the river Ondra.",                  # 4
    "Tolan wrote three books about Varnholt.",       # 5
)]


def test_rag_retrieval_is_deterministic(contract):
    rag = contract.rag
    assert rag.top_k == 4
    q = "Where was Mira Tolan born in Varnholt?"
    lib = RG.Library(LIB, rag)
    first = lib.retrieve(q)
    assert first == lib.retrieve(q) == RG.Library(list(LIB), rag).retrieve(q)
    # scores: 0 {varnholt} 1, 1 {mira, tolan, was, born, in} 5, 2 {varnholt} 1, 3 0, 4 {} 0 ... 5 {tolan, varnholt} 2
    assert first == [1, 5, 0, 2]                    # ties (0 and 2 score 1) by the library index
    assert lib.retrieve("zzz qqq") == [0, 1, 2, 3]  # no shared word: the first 4 indices (no lower bound)
    content = lib.content(q, first)
    assert content == "%s\n%s\n%s\n%s\n\n%s" % (LIB[1]["text"], LIB[5]["text"], LIB[0]["text"], LIB[2]["text"], q)
    rows, retrieval = RG.rag_questions(lib, [{"fact_id": "f", "template_id": "t", "question": q}])
    assert rows[0]["question"] == content and retrieval == [{"fact_id": "f", "template_id": "t", "library": first}]
    assert RG.rag_questions(lib, [{"fact_id": "f", "template_id": "t", "question": q}]) == (rows, retrieval)


def test_rag_refuses_test_outside_formal(contract):
    with pytest.raises(ImplementationFail, match="formal mode only"):
        RG.evaluate(None, None, {}, contract.v1b.evaluation, contract.rag, M.smoke_mode(2), "cpu", split="test")


# ------------------------------------------------------------------------------------------------ D1 TEST

E2_STRING = "Quorvane Hallet"
ANCHOR = "one two three four five six seven eight nine ten eleven twelve thirteen fourteen"


def made_up_rows(contract, marks):
    """{domain: [(position, row)]} for positions 125-199; `marks` {(domain index, position): text to insert}."""
    doms = contract.v1b.evaluation.d1_domains
    first, last = contract.damage.d1_test_positions
    return {d: [(p, {"position": p, "extra": marks.get((i, p), "")}) for p in range(first, last + 1)]
            for i, d in enumerate(doms)}


def window_of(d, row):
    return {"domain": d, "doc_id": "made-up-%s-%d" % (d, row["position"]), "n_w": 256,
            "text": "made up window %d of %s %s" % (row["position"], d, row["extra"])}


def exclusion():
    return DD._Exclusion(SimpleNamespace(l6_n=13), [{"text": ANCHOR}], [E2_STRING])


def core(contract, marks):
    first, last = contract.damage.d1_test_positions
    return DE.d1_test_core(contract.v1b.evaluation.d1_domains, made_up_rows(contract, marks), first, last,
                           contract.damage.d1_test_min, window_of, exclusion().reason)


def test_d1_test_one_l8_window_excluded_run_continues(contract):
    doms = contract.v1b.evaluation.d1_domains
    l6_text = " ".join(ANCHOR.split()[:13])
    kept, info = core(contract, {(0, 131): "with %s inside" % E2_STRING,
                                 (1, 150): "%s and %s" % (E2_STRING, l6_text)})   # both: recorded as L8
    d0, d1 = info["domains"][doms[0]], info["domains"][doms[1]]
    assert (d0["kept"], d0["excluded"], d0["excluded_positions"], d0["excluded_reasons"]) == (74, 1, [131],
                                                                                              {"131": "L8"})
    assert d1["excluded_reasons"] == {"150": "L8"}
    assert all(info["domains"][d]["kept"] == 75 and info["domains"][d]["excluded"] == 0 for d in doms[2:])
    assert info["kept_total"] == len(kept) == 75 * len(doms) - 2
    assert "made-up-%s-131" % doms[0] not in {w["doc_id"] for w in kept}
    # D1 is computed on the kept windows: the evaluation's windows per domain are the kept counts
    sd = MT.SplitData("TEST", [], {}, {"d1": kept}, None, {}, {}, {}, {})
    assert MT.d1_windows(sd) == {d: info["domains"][d]["kept"] for d in doms}
    # the ST10 record's exclusion fields and the TEST result's d1_windows pass the termination check's layout checks
    st10 = {"d1_test": info, "exclusions": TD.exclusions_of(info, {"excluded": {}})}
    assert TM.d1_test_problems(st10, contract) == []
    assert st10["exclusions"]["D1"][doms[0]] == 1


def test_d1_test_termination_check_flags_inconsistent_exclusions(contract):
    doms = contract.v1b.evaluation.d1_domains
    _, info = core(contract, {(0, 131): E2_STRING})
    bad = json.loads(json.dumps(info))
    bad["domains"][doms[0]]["excluded_positions"] = [132]
    st10 = {"d1_test": bad, "exclusions": {"D1": {d: v["excluded"] for d, v in info["domains"].items()}}}
    assert any("excluded reasons" in p["problem"] for p in TM.d1_test_problems(st10, contract))
    st10 = {"d1_test": info, "exclusions": {"D1": {d: 0 for d in doms}}}
    assert any("exclusions.D1" in p["problem"] for p in TM.d1_test_problems(st10, contract))


def test_d1_test_domain_below_60_kept_is_st10(contract, tmp_path):
    doms = contract.v1b.evaluation.d1_domains
    first = contract.damage.d1_test_positions[0]
    marks = {(1, first + k): " ".join(ANCHOR.split()[:13]) for k in range(16)}       # 16 L6 hits: 59 kept
    with pytest.raises(DD.ST10Error) as ei:
        core(contract, marks)
    e = ei.value
    assert e.stop == "ST10" and e.status == "BLOCKED" and "fewer than 60" in str(e)
    assert e.info["domains"][doms[1]]["kept"] == 59 and e.info["domains"][doms[1]]["excluded"] == 16
    assert set(e.info["domains"][doms[1]]["excluded_reasons"].values()) == {"L6"}
    stop_file = tmp_path / "test_generate_stop.json"
    TD.write_stop_record(stop_file, e)
    s = json.loads(stop_file.read_text(encoding="utf-8"))
    assert (s["kind"], s["code"], s["status"]) == ("test_generate_stop", "ST10", "BLOCKED")
    assert s["d1_test"]["domains"][doms[1]]["excluded_positions"] == list(range(first, first + 16))
    # E2-I7 (a): the st10 record of this stop holds only the stop and the per-domain values
    assert TG.is_d1_test_stop(e)
    rec = TG.st10_stop_record(contract, e)
    assert sorted(rec) == ["d1_test", "stop"] and sorted(rec["d1_test"]) == ["domains"]
    assert rec["stop"] == {"code": "ST10", "reason": str(e)[len("ST10 -> BLOCKED: "):]}
    assert rec["d1_test"]["domains"] == e.info["domains"]
    assert all(sorted(v) == sorted(TG.D1_TEST_DOMAIN_KEYS) for v in rec["d1_test"]["domains"].values())
    text = json.dumps(rec)
    assert "made up window" not in text and " ".join(ANCHOR.split()[:13]) not in text
    assert not re.search(r"[0-9a-f]{40}", text)
    stop = {"code": "ST10", "step": 10, "status": "BLOCKED"}
    records = [{"file": "results/experiment_record_steps10-12.json", "actual": {},
                "stop": dict(stop, d1_test=s["d1_test"])}]
    assert TM.st10_stop_problems(rec, contract, stop, records) == []
    assert any("only ['d1_test', 'stop'] are allowed" in p["problem"]
               for p in TM.st10_stop_problems(dict(rec, files={}), contract, stop, records))
    assert any("not ST10 at step 10" in p["problem"] for p in TM.st10_stop_problems(rec, contract, None, records))
    # 60 kept is enough: 15 hits leave 60
    kept, info = core(contract, {k: v for k, v in marks.items() if k[1] < first + 15})
    assert info["domains"][doms[1]]["kept"] == 60
