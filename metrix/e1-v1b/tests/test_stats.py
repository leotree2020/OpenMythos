"""Implementation Task Order V1.0 section 6, test 10: the D1 resampling is within domains; the statistics D1-all,
D1-diff, D1-same; the sign of the D2 damage (protocol v1 sections 7.1, 8; stats.py). Also the fact bootstrap (B10-B12),
sigma_N, seed-average, Spearman (G-D5, V1-I10) and the purpose strings.
"""
import dataclasses
import math
from fractions import Fraction

import pytest

from metrix_e1v1b import frozen as FZ
from metrix_e1v1b import stats as S

DOMAINS = ("books", "c4", "fineweb", "wikitext")


@pytest.fixture
def st(contract):
    return dataclasses.replace(contract.statistics, n_boot=500)


def windows(per_domain):
    """Domain labels in general_dev.jsonl order (domain blocks)."""
    return [d for d in DOMAINS for _ in range(per_domain)]


def test_metric_domains_and_statistics(contract):
    ev = contract.evaluation
    assert S.metric_domains("D1-all", ev) == DOMAINS
    assert S.metric_domains("D1-diff", ev) == ("books", "c4", "wikitext")
    assert S.metric_domains("D1-same", ev) == ("fineweb",) == S.metric_domains("D1-fineweb", ev)
    dom = windows(2)
    vals = [1.0, 3.0, 10.0, 10.0, 100.0, 100.0, -4.0, 0.0]          # domain means 2, 10, 100, -2
    assert S.d1_statistic(vals, dom, S.metric_domains("D1-all", ev)) == (2 + 10 + 100 - 2) / 4
    assert S.d1_statistic(vals, dom, S.metric_domains("D1-diff", ev)) == (2 + 10 - 2) / 3
    assert S.d1_statistic(vals, dom, S.metric_domains("D1-same", ev)) == 100.0
    assert S.d1_statistic(vals, dom, S.metric_domains("D1-c4", ev)) == 10.0
    # domain means are averaged (not the pooled window mean)
    unequal = ["books"] * 3 + ["c4"]
    assert S.d1_statistic([0.0, 0.0, 0.0, 4.0], unequal, ("books", "c4")) == 2.0


def test_d1_resampling_stays_within_domains(contract, st):
    """A Delta constant within each domain but different across domains: within-domain resampling gives the point
    estimate in every replicate (CI of zero width); resampling across domains would not."""
    ev = contract.evaluation
    dom = windows(25)
    delta = [{"books": 1.0, "c4": 2.0, "fineweb": 30.0, "wikitext": -1.0}[d] for d in dom]
    for metric in ("D1-all", "D1-diff", "D1-same"):
        b = S.d1_bootstrap(delta, dom, S.metric_domains(metric, ev), st, S.damage_purpose("L", "F", "DEV", metric,
                                                                                            Fraction("0.8"), "avg"),
                           st.ci95)
        assert b["ci_low"] == b["ci_high"] == pytest.approx(b["point"], abs=1e-12)


def test_d1_bootstrap_reproduces_its_definition(contract, st):
    """The first replicate by hand: per domain in manifest order, r.choices(domain values, k=n_domain), statistic =
    mean of domain means, from rng_rule(BOOTSTRAP_SEED, purpose)."""
    ev = contract.evaluation
    dom = windows(5)
    delta = [float(i % 7) - 3.0 for i in range(len(dom))]
    purpose = S.damage_purpose("A", "F", "TEST", "D1-diff", Fraction("0.7"), 202)
    assert purpose == "A-F:TEST:D1-diff:0.70:202"
    r = FZ.rng_rule(st.bootstrap_seed, purpose)
    reps = []
    for _ in range(st.n_boot):
        means = []
        for d in ("books", "c4", "wikitext"):
            v = [x for x, y in zip(delta, dom) if y == d]
            means.append(sum(r.choices(v, k=len(v))) / len(v))
        reps.append(sum(means) / 3)
    reps.sort()
    b = S.d1_bootstrap(delta, dom, S.metric_domains("D1-diff", ev), st, purpose, st.ci95)
    assert (b["ci_low"], b["ci_high"]) == (S.percentile(reps, 2.5), S.percentile(reps, 97.5))


def test_d2_damage_sign_and_bootstrap(contract, st):
    """e(i) = c_N(i) - c_theta(i): a model that answers fewer items than N has a positive damage, D2 = -dAcc."""
    n_rows = [{"item": i, "correct": i % 2 == 0} for i in range(10)]          # Acc_D2(N) = 0.5
    worse = [{"item": i, "correct": i % 4 == 0} for i in range(10)]           # Acc 0.3
    e = S.item_damage(worse, n_rows)
    acc_n, acc_w = sum(S.item_correct(n_rows)) / 10, sum(S.item_correct(worse)) / 10
    assert sum(e) / 10 == pytest.approx(0.2) == pytest.approx(-(acc_w - acc_n))
    better = [{"item": i, "correct": True} for i in range(10)]
    assert sum(S.item_damage(better, n_rows)) / 10 == -0.5
    b = S.d2_bootstrap(e, st, S.damage_purpose("P+", "N", "DEV", "D2", None, "avg"), st.ci95)
    assert b["purpose"] == "P+-N:DEV:D2:-:avg" and b["ci_low"] <= b["point"] <= b["ci_high"]
    with pytest.raises(ValueError):
        S.item_damage(worse[:9], n_rows)


def test_d1_damage_sign(contract):
    n = [{"domain": d, "doc_id": i, "nll": 2.0} for i, d in enumerate(windows(1))]
    worse = [dict(r, nll=2.5) for r in n]
    assert S.window_damage(worse, n) == [0.5] * 4
    summ = S.damage_summary(S.window_damage(worse, n), [1, 0], windows(1), 0.25, contract.evaluation)
    assert summ["D1-all"]["dnll"] == 0.5 and summ["D1-all"]["ppl_degradation_pct"] == pytest.approx(100 * (math.exp(0.5) - 1))
    assert summ["D2"] == {"damage": 0.5, "acc_d2": 0.25}
    with pytest.raises(ValueError):
        S.window_damage(worse[::-1], n)


def test_sigma_n(contract, st):
    ev = contract.evaluation
    dom = windows(20)
    nll = [2.0 + 0.1 * (i % 5) + (1.0 if d == "fineweb" else 0.0) for i, d in enumerate(dom)]
    sigma, level = S.sigma_n("D1-same", nll, dom, ev, st)
    assert level == S.d1_statistic(nll, dom, ("fineweb",)) and 0 < sigma < 0.1
    flat = [2.0] * len(dom)
    assert S.sigma_n("D1-all", flat, dom, ev, st)[0] == 0.0
    c = [1, 0] * 50
    sig, lev = S.sigma_n("D2", c, None, ev, st)
    assert lev == 0.5 and sig == pytest.approx(math.sqrt(0.25 / 100), rel=0.2)


def test_fact_bootstrap_b10_b12(contract, st):
    facts = [{"fact_id": "f%d" % i, "stratum": "natural" if i < 6 else "random"} for i in range(10)]
    ids = [f["fact_id"] for f in facts]
    stratum_of = {f["fact_id"]: f["stratum"] for f in facts}
    x = {f: Fraction(1) for f in ids}
    y = {f: Fraction(i % 2) for i, f in enumerate(ids)}
    purpose = S.fact_purpose("F", "N", "DEV", "avg")
    assert purpose == "F-N:DEV:avg"
    b = S.paired_fact_bootstrap(x, y, ids, stratum_of, st, purpose, st.ci95)
    r = FZ.rng_rule(st.bootstrap_seed, purpose)
    d_nat = [float(x[f] - y[f]) for f in ids[:6]]
    d_rnd = [float(x[f] - y[f]) for f in ids[6:]]
    reps = []
    for _ in range(st.n_boot):
        drawn = r.choices(d_nat, k=6) + r.choices(d_rnd, k=4)
        reps.append(sum(drawn) / len(drawn))
    reps.sort()
    assert (b["ci_low"], b["ci_high"]) == (S.percentile(reps, 2.5), S.percentile(reps, 97.5))
    assert b["point_exact"] == "1/2" and b["units_per_stratum"] == {"natural": 6, "random": 4}


def test_seed_average_and_spread():
    avg = S.seed_average([{"f": Fraction(1)}, {"f": Fraction(0)}, {"f": Fraction(1, 2)}])
    assert avg == {"f": Fraction(1, 2)}
    sp = S.seed_spread([1.0, 2.0, 3.0])
    assert sp == {"min": 1.0, "max": 3.0, "sd": 1.0}


def test_spearman_with_ties():
    assert S.spearman([1, 2, 3, 4], [10, 20, 30, 40]) == pytest.approx(1.0)
    assert S.spearman([1, 2, 3, 4], [4, 3, 2, 1]) == pytest.approx(-1.0)
    # ties: average ranks [1.5, 1.5, 3, 4] vs [1, 2, 3, 4]
    rx, ry = [1.5, 1.5, 3, 4], [1, 2, 3, 4]
    mx, my = sum(rx) / 4, sum(ry) / 4
    want = sum((a - mx) * (b - my) for a, b in zip(rx, ry)) / math.sqrt(sum((a - mx) ** 2 for a in rx) *
                                                                       sum((b - my) ** 2 for b in ry))
    assert S.spearman([5, 5, 6, 7], [1, 2, 3, 4]) == pytest.approx(want)
    assert S.spearman([1, 1, 1], [1, 2, 3]) is None


def test_percentile_b11():
    v = [0.0, 1.0, 2.0, 3.0, 4.0]
    assert S.percentile(v, 50) == 2.0 and S.percentile(v, 2.5) == pytest.approx(0.1)
    assert S.t_label(Fraction("0.7")) == "0.70" and S.t_label(None) == "-"
    assert S.level_purpose("D1-all") == "N:DEV:D1-all:level"
