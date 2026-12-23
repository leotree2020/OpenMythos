"""Gate 0 / T1-T3, Gate M, the conclusion words and the final status (v1 sections 9.1, 9.3, 9.4 kept; v1b 6.4 rule 6
(the damage at t on the s_t checkpoints, no interpolation), 6.5 (TEST match), 9.1 (G0.9 not applicable), 9.3 (D2c,
report only), 9.7 item 3 (replaced); gate.py).

  the four conclusion words are mutually exclusive and exhaustive; D2 gets no word when it is D2_NOT_QUALIFIED; the
  primary comparisons use the 97.5% CI, the secondary ones the 95% CI; every rule of the final status (9.7, item 3 of
  v1b: at least one primary comparison with a word -> PASS, listing each comparison's word or status; ST21 / ST22 ->
  NOT_REACHED without TEST).
Also: G0.1-G0.8 each satisfied and not, with the B14 reasons; G0.9 not computed; T1-T3 (B24); NOT_REACHED and
MATCH_FAILED in the Gate M comparisons; per-method damage gets no word; D2c report only.

Copied from metrix/e1-v1/tests/test_gate.py (commit a8de7a43) and adapted to v1b.
"""
import dataclasses
import itertools
import random
from fractions import Fraction as Fr

import pytest

from metrix_e1v1b import gate as G
from metrix_e1v1b import gate_d as GD
from metrix_e1v1b import iso as ISO
from metrix_e1v1b import mode as M

WORDS = ("superior", "non-inferior", "inferior", "inconclusive")


@pytest.fixture
def c(contract):
    return dataclasses.replace(contract, statistics=dataclasses.replace(contract.statistics, n_boot=200))


# ------------------------------------------------------------------------------------------------- test 9 words

def _definitions(lo, hi, ds, m):
    """The four conditions of protocol 9.4 written out independently."""
    sup = hi < 0 and all(d < 0 for d in ds)
    non = (not sup) and hi < m and all(d < m for d in ds)
    inf = lo > m and all(d > m for d in ds)
    return {"superior": sup, "non-inferior": non, "inferior": inf}


def test_9_words_are_exclusive_and_exhaustive():
    rng = random.Random(9)
    grid = [-0.2, -0.05, 0.0, 0.03, 0.05, 0.08, 0.2]
    cases = 0
    for lo, hi in itertools.combinations_with_replacement(grid, 2):
        for m in (0.0, 0.05, 0.1):
            for _ in range(20):
                ds = [rng.choice(grid + [lo, hi, m]) for _ in range(3)]
                w = G.word(lo, hi, ds, m)
                d = _definitions(lo, hi, ds, m)
                held = [k for k, v in d.items() if v]
                assert len(held) <= 1, (lo, hi, ds, m, held)                  # mutually exclusive
                assert w == (held[0] if held else "inconclusive")             # exhaustive with inconclusive
                cases += 1
    assert cases > 1000
    assert G.word(-0.2, -0.01, [-0.1, -0.1, -0.1], 0.05) == "superior"
    assert G.word(-0.2, 0.01, [-0.1, 0.0, 0.02], 0.05) == "non-inferior"
    assert G.word(0.06, 0.2, [0.1, 0.1, 0.07], 0.05) == "inferior"
    assert G.word(0.06, 0.2, [0.1, 0.1, 0.04], 0.05) == "inconclusive"     # a seed against the direction


S_T = {"0.70": 30, "0.80": 45}          # the s_t of every seed in these tests


def _points(status_by_method):
    out = {}
    for m, st in status_by_method.items():
        out[m] = {}
        for t in ("0.70", "0.80"):
            seeds = {s: ({"status": ISO.REACHED, "reason": None, "s_t": S_T[t], "a_s_t": Fr(t)}
                         if st == ISO.COMPARABLE else {"status": ISO.NOT_REACHED, "reason": ISO.NEVER, "s_t": None})
                     for s in (101, 202, 303)}
            out[m][t] = {"status": st, "seeds": seeds}
    return out


def _units(n_win, n_items, shift):
    """Per-unit damages on the s_t checkpoints of every seed: method shift + a seed-dependent offset."""
    rng = random.Random(1)
    base_d = [rng.gauss(0, 0.01) for _ in range(n_win)]
    base_e = [rng.choice([-1, 0, 0, 1]) for _ in range(n_items)]
    out = {}
    for m, sh in shift.items():
        out[m] = {s: {j: {"d": [x + sh + 0.001 * k for x in base_d], "e": [min(1, max(-1, x + (1 if sh > 0.3 else 0)))
                                                                         for x in base_e]}
                      for j in S_T.values()} for k, s in enumerate((101, 202, 303))}
    return out


DOMS = [d for d in ("books", "c4", "fineweb", "wikitext") for _ in range(20)]


def _gate_m(c, split="TEST", status=None, shift=None, d2_status=GD.D2_QUALIFIED, match=None):
    status = status or {"F": ISO.COMPARABLE, "L": ISO.COMPARABLE, "A": ISO.COMPARABLE}
    if split == "TEST" and match is None:
        match = {(x, t): {"acq_test": Fr(7, 10), "status": ISO.MATCHED} for x in ("F", "L", "A")
                 for t in ("0.70", "0.80")}
    shift = shift or {"F": 0.5, "L": 0.5, "A": 0.1}
    pts = _points(status)
    margins = {"D1-all": 0.05, "D1-diff": 0.05, "D1-same": 0.1, "D2": 0.03}
    return G.gate_m(split, pts, _units(len(DOMS), 50, shift), DOMS, c, margins, d2_status, match=match)


def test_9_primary_uses_97_5_and_secondary_95(c):
    out = _gate_m(c)["comparisons"]
    p = out["L-F:TEST:D1-diff:0.80"]
    assert p["primary"] and p["secondary"] is None and p["ci_percentiles"] == [1.25, 98.75]
    assert p["avg"]["ci_percentiles"] == [1.25, 98.75]
    # V1-I25 (IB-37; Review Gate ruling on stage B item 4): the per-seed CIs of the primary family are 97.5% too
    for k in ("L-F:TEST:D1-diff:0.80", "A-F:TEST:D1-diff:0.80"):
        assert all(out[k][str(s)]["ci_percentiles"] == [1.25, 98.75] for s in c.training_seeds), k
    for k, v in out.items():
        if k not in ("L-F:TEST:D1-diff:0.80", "A-F:TEST:D1-diff:0.80"):
            assert v["secondary"] == G.SECONDARY and v["ci_percentiles"] == [2.5, 97.5], k
            if v["status"] != ISO.NOT_REACHED:
                assert all(v[str(s)]["ci_percentiles"] == [2.5, 97.5] for s in c.training_seeds), k
    dev = _gate_m(c, split="DEV")["comparisons"]
    assert all(v["ci_percentiles"] == [2.5, 97.5] and not v["primary"] for v in dev.values())
    assert out["A-F:TEST:D1-diff:0.80"]["word"] == "superior"                # A damages 0.4 less than F


def test_9_words_only_for_the_four_metrics_and_not_for_d2_not_qualified(c):
    out = _gate_m(c)
    comp, dam = out["comparisons"], out["damage"]
    for k, v in comp.items():
        metric = k.split(":")[2]
        if metric in ("D1-books", "D1-c4", "D1-wikitext"):
            assert v["word"] is None and v["no_word_reason"] == "per-domain metric"
        else:
            assert v["word"] in WORDS
    assert all(v["word"] is None for v in dam.values())                      # per-method damage: no word
    q = _gate_m(c, d2_status=GD.D2_NOT_QUALIFIED)["comparisons"]
    for k, v in q.items():
        if ":D2:" in k:
            assert v["word"] is None and v["no_word_reason"] == "D2_NOT_QUALIFIED"
        elif ":D1-diff:" in k:
            assert v["word"] in WORDS


def test_not_reached_and_match_failed(c):
    out = _gate_m(c, status={"F": ISO.COMPARABLE, "L": ISO.NOT_REACHED, "A": ISO.COMPARABLE})
    assert out["comparisons"]["L-F:TEST:D1-diff:0.80"] == {"status": ISO.NOT_REACHED, "word": None}
    assert out["damage"]["L-N:TEST:D1-diff:0.80"]["status"] == ISO.NOT_REACHED
    assert out["damage"]["A-N:TEST:D1-diff:0.80"]["status"] == ISO.COMPARABLE
    match = {(x, t): {"acq_test": Fr(7, 10), "status": ISO.MATCHED} for x in ("F", "L", "A") for t in ("0.70", "0.80")}
    match[("A", "0.80")]["status"] = ISO.MATCH_FAILED
    out = _gate_m(c, match=match)["comparisons"]
    a = out["A-F:TEST:D1-diff:0.80"]
    assert a["status"] == ISO.MATCH_FAILED and a["word"] is None and "avg" in a     # computed, no word
    assert out["L-F:TEST:D1-diff:0.80"]["word"] in WORDS


def test_gate_m_requires_the_match_on_test_only(c):
    pts = _points({"F": ISO.COMPARABLE, "L": ISO.COMPARABLE, "A": ISO.COMPARABLE})
    margins = {"D1-all": 0.05, "D1-diff": 0.05, "D1-same": 0.1, "D2": 0.03}
    u = _units(len(DOMS), 50, {"F": 0.5, "L": 0.5, "A": 0.1})
    with pytest.raises(ValueError, match="required on TEST and only there"):
        G.gate_m("TEST", pts, u, DOMS, c, margins, GD.D2_QUALIFIED)
    with pytest.raises(ValueError, match="required on TEST and only there"):
        G.gate_m("DEV", pts, u, DOMS, c, margins, GD.D2_QUALIFIED, match={})


def test_test_match(c):
    pts = _points({"F": ISO.COMPARABLE, "L": ISO.COMPARABLE, "A": ISO.NOT_REACHED})
    acc = {x: {s: {30: Fr(6, 10), 45: Fr(7, 10)} for s in (101, 202, 303)} for x in ("F", "L")}
    acc["L"][202] = {30: Fr(7, 10), 45: Fr(8, 10)}
    m = G.test_match(pts, acc, c)
    assert m[("F", "0.80")]["acq_test"] == Fr(7, 10) and m[("F", "0.80")]["status"] is None
    assert m[("L", "0.80")]["acq_test"] == (Fr(7, 10) * 2 + Fr(8, 10)) / 3
    assert m[("L", "0.80")]["status"] == ISO.MATCHED                       # |0.7333 - 0.7| = 0.0333 <= 0.05
    assert ("A", "0.80") not in m
    acc["L"][101] = acc["L"][303] = {30: Fr(6, 10), 45: Fr(85, 100)}       # |0.8333 - 0.7| > 0.05
    assert G.test_match(pts, acc, c)[("L", "0.80")]["status"] == ISO.MATCH_FAILED
    acc["L"] = {s: {30: Fr(6, 10), 45: Fr(75, 100)} for s in (101, 202, 303)}     # exactly 0.05: matched
    assert G.test_match(pts, acc, c)[("L", "0.80")]["status"] == ISO.MATCHED


def _primary(word_l="non-inferior", word_a="superior", st_l=ISO.COMPARABLE, st_a=ISO.COMPARABLE):
    return {"L-F:TEST:D1-diff:0.80": {"status": st_l, "word": word_l},
            "A-F:TEST:D1-diff:0.80": {"status": st_a, "word": word_a}}


def test_9_final_status_rules(c):
    f = lambda *a, **k: G.final_status(*a, **k)["final_status"]
    fm = M.FORMAL_MODE
    assert f("PASS", "PASS", "PASS", _primary(), c, fm) == "PASS"
    assert G.final_status("PASS", "PASS", "PASS", _primary(), c, fm)["words"] == {
        "L-F:TEST:D1-diff:0.80": "non-inferior", "A-F:TEST:D1-diff:0.80": "superior"}
    assert f("PIPELINE_NOT_QUALIFIED", None, "PASS", _primary(), c, fm) == "PIPELINE_NOT_QUALIFIED"       # rule 1
    assert f("PASS", "PIPELINE_NOT_QUALIFIED", "PASS", _primary(), c, fm) == "PIPELINE_NOT_QUALIFIED"     # rule 1
    assert f("PASS", "PASS", "PIPELINE_NOT_QUALIFIED", _primary(), c, fm) == "PIPELINE_NOT_QUALIFIED"     # rule 2
    # v1b 9.7 item 3: one primary comparison with a word is enough for PASS; each comparison's word or status listed
    out = G.final_status("PASS", "PASS", "PASS", _primary(word_l=None, st_l=ISO.NOT_REACHED), c, fm)
    assert out["final_status"] == "PASS" and out["words"] == {"L-F:TEST:D1-diff:0.80": ISO.NOT_REACHED,
                                                              "A-F:TEST:D1-diff:0.80": "superior"}
    out = G.final_status("PASS", "PASS", "PASS", _primary(word_a=None, st_a=ISO.MATCH_FAILED), c, fm)
    assert out["final_status"] == "PASS" and out["words"]["A-F:TEST:D1-diff:0.80"] == ISO.MATCH_FAILED
    # neither with a word: NOT_REACHED if either is NOT_REACHED, otherwise MATCH_FAILED
    assert f("PASS", "PASS", "PASS", _primary(None, None, ISO.NOT_REACHED, ISO.MATCH_FAILED), c, fm) == ISO.NOT_REACHED
    assert f("PASS", "PASS", "PASS", _primary(None, None, ISO.MATCH_FAILED, ISO.NOT_REACHED), c, fm) == ISO.NOT_REACHED
    assert f("PASS", "PASS", "PASS", _primary(None, None, ISO.MATCH_FAILED, ISO.MATCH_FAILED), c, fm) == ISO.MATCH_FAILED
    assert f("PASS", "PASS", "PASS", _primary(None, None, ISO.NOT_REACHED, ISO.NOT_REACHED), c, fm) == ISO.NOT_REACHED
    assert f("PASS", "PASS", "PASS", _primary(word_l="inconclusive"), c, fm) == "PASS"     # a word, even inconclusive
    assert G.final_status("PASS", "PASS", "PASS", _primary(), c, M.smoke_mode(2))["final_status"] == "NOT_TESTED"
    with pytest.raises(ValueError):
        G.final_status("PASS", "PASS", "PASS", _primary(), c, M.preflight_mode(c))


# --------------------------------------------------------------------------------------------- Gate 0 (9.1)

def _summary(acc_learned, acc_cb=Fr(95, 100), stratum=None, unread=Fr(1, 4), scores=None):
    s = {"acc_learned": acc_learned, "acc_unread": unread, "acc_cb": acc_cb,
         "acc_learned:natural": stratum or acc_learned, "acc_learned:random": stratum or acc_learned}
    if scores is not None:
        s["scores"] = scores
    return s


def _facts(n=40):
    return [{"fact_id": "f%02d" % i, "exposure": "learned" if i < 30 else "unread",
             "stratum": "natural" if i % 2 else "random"} for i in range(n)]


def _scores(facts, p_learned, seed, p_unread=0.25):
    r = random.Random(seed)
    return {f["fact_id"]: Fr(int(r.random() < (p_learned if f["exposure"] == "learned" else p_unread)), 1) for f in facts}


def _gate0_inputs(c, f_acc=0.95, s_acc=0.25, y_acc=0.25, cb=Fr(95, 100), leak="PASS", repro_ok=True):
    facts = _facts()
    n_scores = _scores(facts, 0.25, 0)
    n = dict(_summary(Fr(1, 4), acc_cb=Fr(1, 4)), scores=n_scores)
    arms = {}
    for arm, p in (("F", f_acc), ("S", s_acc), ("Y", y_acc), ("F32", f_acc)):
        arms[arm] = {}
        for s in (101, 202, 303):
            sc = n_scores if arm in ("S", "Y") and p == 0.25 else _scores(facts, p, s + 1)
            arms[arm][s] = dict(_summary(Fr(int(p * 100), 100), acc_cb=cb), scores=sc)
    ev = {"qa": [], "cb": [], "d1": [], "d2": []}
    ok = GD.unit_compare(ev, ev, **GD.compare_tolerances(c.gate_d))
    bad = dict(ok, satisfied=False)
    return {"leakage": {"result": leak, "checks": {"L1": {"within_limit": leak == "PASS"}}}, "all_finite": True,
            "facts": facts, "N": n, "F": arms["F"], "S": arms["S"], "Y": arms["Y"], "F32": arms["F32"],
            "repro": {s: (ev, ev) for s in (101, 202, 303)}}, (ok if repro_ok else bad)


def _judge(c, **kw):
    inp, rep = _gate0_inputs(c, **kw)
    v = G.compute_gate0_values(inp, c)
    if rep["satisfied"] is False:
        v["G0.8"]["checkpoints"]["202"] = rep
    return v, G.judge_gate0(v, c, M.FORMAL_MODE)


def test_gate0_passes_and_g09_is_not_applicable(c):
    """v1b 9.1: G0.9 (v1's report-only dose-ladder check) is not applicable and not computed."""
    v, out = _judge(c)
    assert out["gate0_status"] == "PASS" and out["reasons"] == [], out
    assert "G0.9" not in out["conditions"] and "G0.9" not in v
    assert set(out["conditions"]) == set(G.CONDITIONS) == {"G0.%d" % i for i in range(1, 9)}


@pytest.mark.parametrize("kw, cond, reason", [
    (dict(leak="FAIL"), "G0.1", "IMPLEMENTATION_FAIL"),
    (dict(cb=Fr(80, 100)), "G0.4", "OPTIMIZATION_FAIL"),
    (dict(f_acc=0.5), "G0.5", "OPTIMIZATION_OR_CAPACITY_UNRESOLVED"),
    (dict(s_acc=0.9), "G0.6", "IMPLEMENTATION_FAIL"),
    (dict(y_acc=0.9), "G0.7", "IMPLEMENTATION_FAIL"),
    (dict(repro_ok=False), "G0.8", "IMPLEMENTATION_FAIL"),
])
def test_gate0_condition_fails(c, kw, cond, reason):
    _, out = _judge(c, **kw)
    assert out["gate0_status"] == "PIPELINE_NOT_QUALIFIED" and out["conditions"][cond]["satisfied"] is False
    assert reason in out["reasons"] and out["conditions"][cond]["reason"] == reason


def test_gate0_b14_notes(c):
    _, out = _judge(c, f_acc=0.3, cb=Fr(80, 100))
    assert out["conditions"]["G0.5"]["reason"] == "OPTIMIZATION_FAIL"           # G0.4 not satisfied
    assert out["conditions"]["G0.5"]["note"] == G.TOO_HARD_NOTE                 # seed-average < 0.40
    v, _ = _judge(c)
    v["G0.3"]["acc_learned"] = 0.5
    out = G.judge_gate0(v, c, M.FORMAL_MODE)
    assert out["conditions"]["G0.3"] == {"satisfied": False, "reason": None, "note": G.RECALIBRATION_NOTE}
    assert G.judge_gate0(v, c, M.smoke_mode(2))["gate0_status"] == "NOT_TESTED"


def test_t1_t3(c):
    inp, _ = _gate0_inputs(c)
    v = G.compute_test_values(inp, c)
    assert G.judge_test(v, "PASS", c, M.FORMAL_MODE)["test_status"] == "PASS"
    v["T3"]["acc_cb"] = 0.9
    out = G.judge_test(v, "PASS", c, M.FORMAL_MODE)
    assert out["test_status"] == "PIPELINE_NOT_QUALIFIED" and out["conditions"]["T3"]["note"] == G.RECALIBRATION_NOTE
    v["T1"]["acc_avg"] = 0.5
    assert "OPTIMIZATION_OR_CAPACITY_UNRESOLVED" in G.judge_test(v, "PASS", c, M.FORMAL_MODE)["reasons"]
    with pytest.raises(ValueError):
        G.judge_test(v, "PIPELINE_NOT_QUALIFIED", c, M.FORMAL_MODE)


# --------------------------------------------------------------------------------------- v1b: ST21 / ST22, D2c

@pytest.mark.parametrize("stop", ["ST21", "ST22"])
def test_final_status_without_test(stop):
    out = G.final_status_without_test(stop)
    assert out["final_status"] == ISO.NOT_REACHED and out["stop"] == stop and out["words"] is None
    with pytest.raises(ValueError):
        G.final_status_without_test("ST7")


def test_d2c_is_report_only(c):
    """v1b 9.3: D2c on every s_t checkpoint, seed average and Delta(L-F), Delta(A-F) where both are comparable; no CI,
    no word, no status besides NOT_REACHED."""
    pts = _points({"F": ISO.COMPARABLE, "L": ISO.NOT_REACHED, "A": ISO.COMPARABLE})
    d2c = {x: {s: {30: 0.01 * k + (0.1 if x == "F" else 0.0), 45: 0.02 * k} for k, s in enumerate((101, 202, 303))}
           for x in ("F", "A")}
    out = G.d2c_compare(pts, d2c, c)
    assert out["method"]["L:0.70"] == {"status": ISO.NOT_REACHED} and out["delta"]["L-F:0.80"] == {"status": ISO.NOT_REACHED}
    a = out["delta"]["A-F:0.70"]
    assert a["avg"] == pytest.approx(-0.1) and a["101"] == pytest.approx(-0.1)
    assert out["delta"]["A-F:0.80"]["avg"] == pytest.approx(0.0)
    assert not any("word" in v or "ci_low" in v for v in list(out["method"].values()) + list(out["delta"].values()))
