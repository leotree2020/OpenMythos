"""Protocol 10.2, a comparison of the primary family with a side not comparable (code-reviewer work commit 1, round 1,
MAJOR 1): NOT_REACHED, no interval and no word; on DEV the DEV values that exist; on TEST the TEST values NOT_PRODUCED
and the DEV values of the selection freeze record (its dev_values["comparisons"]); on TEST without those DEV values
the computation refuses; the termination check flags a NOT_REACHED TEST comparison without them. Also the experiment
record's statistical plan (data-auditor work commit 1, round 1, BLOCK): E2's constants. Made-up values; no
TEST data.
"""
import json
from fractions import Fraction

import pytest

from metrix_e2b import metrics as MT
from metrix_e2b import termination as TM
from metrix_e2b.errors import ImplementationFail


def _inputs(contract, split):
    """Every arm of the family not comparable; seed 101 of each arm has DEV-like values, the others NOT_RUN."""
    arms = sorted({a for x, y, _, _ in contract.metrics.family for a in (x, y)})
    sd = MT.SplitData(split, [], {"batch1": ["f1", "f2"], "batch2": ["f3"]}, {}, comparable={a: False for a in arms})
    vals = {a: {"seeds": {101: {"acq1": Fraction(1, 2), "acq2": Fraction(1, 3)}}} for a in arms}
    return sd, vals


def test_not_reached_on_dev_and_test(contract):
    sd, vals = _inputs(contract, "DEV")
    dev = MT.family(contract, sd, vals, {})
    assert len(dev) == len(contract.metrics.family) == 4
    for c in dev:
        assert c["status"] == MT.NOT_REACHED and c["word"] is None and "test_values" not in c
        assert not any(k in c for k in ("bootstrap", "delta_avg", "delta_seeds"))
        key = "acq%d" % c["batch"]
        assert c["dev_values"] == {c["X"]: {101: vals[c["X"]]["seeds"][101][key]},
                                   c["Y"]: {101: vals[c["Y"]]["seeds"][101][key]}}
    stored = json.loads(json.dumps(dev, default=str))           # as the selection freeze record holds them
    sd, vals = _inputs(contract, "TEST")
    test = MT.family(contract, sd, {a: {"seeds": {}} for a in vals}, {}, dev_family=stored)
    for c, d in zip(test, stored):
        assert c["status"] == MT.NOT_REACHED and c["word"] is None
        assert c["test_values"] == MT.NOT_PRODUCED and c["dev_values"] == d["dev_values"]
        assert c["dev_values_source"] == MT.DEV_VALUES_SOURCE
        assert not any(k in c for k in ("bootstrap", "delta_avg", "delta_seeds"))
    with pytest.raises(ImplementationFail, match="no single NOT_REACHED DEV comparison"):
        MT.family(contract, sd, vals, {})
    with pytest.raises(ImplementationFail, match="no single NOT_REACHED DEV comparison"):
        MT.family(contract, sd, vals, {}, dev_family=stored[:1] * 2)


def test_termination_flags_a_not_reached_test_comparison(tmp_path):
    p = tmp_path / TM.RESULT_REL
    p.parent.mkdir(parents=True)
    good = {"X": "F-rep1", "Y": "F-seq", "metric": "R", "status": MT.NOT_REACHED, "word": None,
            "test_values": MT.NOT_PRODUCED, "dev_values": {"F-rep1": {}, "F-seq": {}}}
    p.write_text(json.dumps({"comparisons": [good]}), encoding="utf-8")
    assert TM.comparisons_problems(tmp_path) == []
    for bad in (dict(good, test_values={"F-seq": {"101": 0.5}}), {k: v for k, v in good.items() if k != "dev_values"},
                dict(good, bootstrap={"ci_low": 0, "ci_high": 1})):
        p.write_text(json.dumps({"comparisons": [bad]}), encoding="utf-8")
        assert [x["value"] for x in TM.comparisons_problems(tmp_path)] == [TM.COMPARISONS_VALUE]


def test_statistical_plan_is_e2s(contract):
    """The experiment record's "Statistical plan" holds E2's constants (data-auditor work commit 1, round 1, BLOCK):
    the primary family's percentiles 0.625 and 99.375 (98.75%), 95% elsewhere, D2 700 items."""
    from metrix_e2b import pipeline as P
    plan = P.statistical_plan(contract)
    assert plan["ci_primary"] == [0.625, 99.375] and plan["ci95"] == [2.5, 97.5] and plan["d2_items"] == 700
    assert (plan["n_boot"], plan["bootstrap_seed"]) == (contract.v1b.statistics.n_boot,
                                                        contract.v1b.statistics.bootstrap_seed)
