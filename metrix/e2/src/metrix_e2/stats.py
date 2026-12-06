"""Metrics and statistics of METRIX E1-V1.

Protocol v1 section 5 (Score_split(f), Acc, AllCorrect, FPR, Spill, Acq; exact rationals, 6.4 2a), section 7.1
(D1: per-window d(w) = NLL_theta(w) - NLL_N(w), D1-all / D1-diff / D1-same and the per-domain metrics D1-<domain>;
PPL_degradation%; D2: c_theta(i), Acc_D2, e_theta(i) = c_N(i) - c_theta(i), D2 = mean e = -dAcc), section 7.3
(statistical units), section 8 (bootstrap: facts stratified within natural / random, interpretations B10-B12; D1
windows resampled within domains in the order of the manifest, both models on the same drawn windows; D2 items
unstratified; seed-average = per-unit mean over the 3 seeds, then bootstrap; per-seed bootstraps; seed min, max and
sample SD of the point estimates; sigma_N = sample SD (denominator B - 1) of the bootstrap values of N's level
statistic; purposes '<X>-<Y>:<split>:<metric>:<t>:<seed or avg>', 'P+-N:DEV:<metric>:-:<seed or avg>',
'N:DEV:<metric>:level', facts '<X>-<Y>:<split>:<seed or avg>'), section 7.5 G-D5 (Spearman rank correlation).

Units are given as lists in file order (facts.jsonl, general_dev.jsonl / general_test.jsonl, d2_dev.jsonl /
d2_test.jsonl). Every bootstrap draws from its own generator r = rng_rule(BOOTSTRAP_SEED, purpose) with r.choices;
percentiles are interpretation B11. Fact accuracies are exact fractions; damages are floats.

Ported in part from metrix/e1-pilot/src/metrix_e1/stats.py (fact level; PROVENANCE.md); the damage statistics are new.
"""
import math
from fractions import Fraction

from . import frozen as FZ


# ------------------------------------------------------------------------------------------ fact level (section 5)

def fact_scores(rows, key="correct"):
    """Score_split(f) = (1/|Q_split(f)|) sum_q 1[...]: one exact fraction per fact. `rows`: one row per question."""
    num, den = {}, {}
    for r in rows:
        f = r["fact_id"]
        num[f] = num.get(f, 0) + (1 if r[key] else 0)
        den[f] = den.get(f, 0) + 1
    return {f: Fraction(num[f], den[f]) for f in num}


def all_correct(rows, key="correct"):
    """AllCorrect(f) = product over the fact's questions of correct(f, q) (as 0 / 1 fractions)."""
    out = {}
    for r in rows:
        out[r["fact_id"]] = out.get(r["fact_id"], True) and bool(r[key])
    return {f: Fraction(int(v)) for f, v in out.items()}


def groups(facts, strata):
    """Fact ids in facts.jsonl order: learned, unread, and <exposure>:<stratum>."""
    g = {"learned": [f["fact_id"] for f in facts if f["exposure"] == "learned"],
         "unread": [f["fact_id"] for f in facts if f["exposure"] == "unread"]}
    for st in strata:
        for e in ("learned", "unread"):
            g["%s:%s" % (e, st)] = [f["fact_id"] for f in facts if f["exposure"] == e and f["stratum"] == st]
    return g


def acc(scores, fact_ids):
    """Acc(arm, split, G) = (1/|G|) sum_{f in G} Score(f), exact (protocol 6.4 2a)."""
    missing = [f for f in fact_ids if f not in scores]
    if missing or not fact_ids:
        raise ValueError("Acc over %d facts: %d have no score" % (len(fact_ids), len(missing)))
    return sum((Fraction(scores[f]) for f in fact_ids), Fraction(0)) / len(fact_ids)


def seed_average(per_seed):
    """Per-fact mean of the exact scores of several seeds (protocol 8 'seed-average')."""
    keys = set(per_seed[0])
    if any(set(s) != keys for s in per_seed):
        raise ValueError("seeds score different facts")
    return {f: sum((Fraction(s[f]) for s in per_seed), Fraction(0)) / len(per_seed) for f in keys}


def fact_summary(qa_rows, cb_rows, facts, strata, split):
    """Section 5 summary of one evaluation: exact Score per fact, the accuracies of every group, Acc_CB, AllCorrect
    and FPR (AllCorrect over unread facts). Keys: scores, scores_cb, all_correct, acc_learned, acc_unread,
    acc_<exposure>:<stratum>, acc_cb, fpr. `cb_rows` may be None (no closed book in this evaluation)."""
    g = groups(facts, strata)
    sd = fact_scores(qa_rows)
    allc = all_correct(qa_rows)
    out = {"split": split, "scores": sd, "all_correct": allc, "acc_learned": acc(sd, g["learned"]),
           "acc_unread": acc(sd, g["unread"]), "fpr": acc(allc, g["unread"]),
           "all_correct_learned": acc(allc, g["learned"])}
    for st in strata:
        for e in ("learned", "unread"):
            out["acc_%s:%s" % (e, st)] = acc(sd, g["%s:%s" % (e, st)])
    if cb_rows is not None:
        out["scores_cb"] = fact_scores(cb_rows)
        out["acc_cb"] = acc(out["scores_cb"], g["learned"])
    return out


# -------------------------------------------------------------------------------------------- bootstrap helpers

def percentile(sorted_values, p):
    """B11: linear interpolation at position (B - 1) * p / 100 of the sorted values."""
    pos = (len(sorted_values) - 1) * p / 100.0
    lo = math.floor(pos)
    hi = min(lo + 1, len(sorted_values) - 1)
    return sorted_values[lo] + (sorted_values[hi] - sorted_values[lo]) * (pos - lo)


def sample_sd(values):
    """Sample standard deviation (denominator n - 1)."""
    n = len(values)
    m = sum(values) / n
    return math.sqrt(sum((v - m) ** 2 for v in values) / (n - 1))


def fact_purpose(x, y, split, seed):
    """B12: '<X>-<Y>:<split>:<seed or avg>' (split DEV or TEST)."""
    return "%s-%s:%s:%s" % (x, y, split, seed)


def damage_purpose(x, y, split, metric, t, seed):
    """Protocol 8: '<X>-<Y>:<split>:<metric>:<t>:<seed or avg>'; t is written with two decimals ('0.80') or '-'
    (Gate D: 'P+-N:DEV:<metric>:-:<seed or avg>')."""
    return "%s-%s:%s:%s:%s:%s" % (x, y, split, metric, t_label(t), seed)


def level_purpose(metric):
    """Protocol 8 noise baseline: 'N:DEV:<metric>:level'."""
    return "N:DEV:%s:level" % metric


def t_label(t):
    """A comparison point as written in the purposes ('0.70', '0.80', '0.90'), or '-' for none."""
    return "-" if t is None else "%.2f" % Fraction(t)


def _interval(reps, ci):
    reps = sorted(reps)
    return percentile(reps, ci[0]), percentile(reps, ci[1])


# ------------------------------------------------------------------------------------------- facts (section 8)

def paired_fact_bootstrap(score_x, score_y, fact_ids, stratum_of, st, purpose, ci):
    """Section 8 / Pilot section 6: d_f = Score_X(f) - Score_Y(f); per replicate, per stratum in st.strata order,
    r.choices(d_stratum, k=len(d_stratum)) with the stratum's facts in facts.jsonl order (B10); Delta* = mean.
    `ci` = (low percentile, high percentile)."""
    d = {f: Fraction(score_x[f]) - Fraction(score_y[f]) for f in fact_ids}
    by = {s: [float(d[f]) for f in fact_ids if stratum_of[f] == s] for s in st.strata}
    if sum(len(v) for v in by.values()) != len(fact_ids):
        raise ValueError("facts outside the strata %s" % (st.strata,))
    r = FZ.rng_rule(st.bootstrap_seed, purpose)
    n = len(fact_ids)
    reps = []
    for _ in range(st.n_boot):
        drawn = []
        for vals in by.values():
            drawn += r.choices(vals, k=len(vals))
        reps.append(sum(drawn) / len(drawn))
    lo, hi = _interval(reps, ci)
    point = sum(d.values(), Fraction(0)) / n
    return {"purpose": purpose, "point": float(point), "point_exact": str(point), "units": n,
            "units_per_stratum": {k: len(v) for k, v in by.items()}, "replicates": st.n_boot,
            "ci_percentiles": list(ci), "ci_low": lo, "ci_high": hi}


# ---------------------------------------------------------------------------------------------- damage (7.1, 8)

def metric_domains(metric, ev):
    """The D1 domains of a metric, in the manifest order (books, c4, fineweb, wikitext)."""
    if metric == "D1-all":
        return tuple(ev.d1_domains)
    if metric == "D1-diff":
        return tuple(d for d in ev.d1_domains if d in ev.d1_diff)
    if metric == "D1-same":
        return tuple(d for d in ev.d1_domains if d in ev.d1_same)
    if metric.startswith("D1-") and metric[3:] in ev.d1_domains:
        return (metric[3:],)
    raise ValueError("not a D1 metric: %r" % (metric,))


def d1_metrics(ev):
    """Every D1 metric: D1-all, D1-diff, D1-same and the per-domain D1-<domain> (D1-fineweb equals D1-same)."""
    return ("D1-all", "D1-diff", "D1-same") + tuple("D1-%s" % d for d in ev.d1_domains)


def _domain_lists(values, domains_of, doms):
    out = []
    for d in doms:
        vals = [v for v, x in zip(values, domains_of) if x == d]
        if not vals:
            raise ValueError("no window of domain %s" % d)
        out.append(vals)
    return out


def d1_statistic(values, domains_of, doms):
    """Mean over the domains `doms` of the mean of the domain's per-window values (protocol 7.1)."""
    lists = _domain_lists(values, domains_of, doms)
    return sum(sum(v) / len(v) for v in lists) / len(lists)


def _d1_reps(values, domains_of, doms, st, purpose):
    lists = _domain_lists(values, domains_of, doms)
    r = FZ.rng_rule(st.bootstrap_seed, purpose)
    reps = []
    for _ in range(st.n_boot):
        reps.append(sum(sum(r.choices(v, k=len(v))) / len(v) for v in lists) / len(lists))
    return reps


def d1_bootstrap(delta, domains_of, doms, st, purpose, ci):
    """Section 8 D1: Delta(w) per window (file order, `domains_of` its domains); per replicate, per domain of `doms`
    in order, r.choices(the domain's Delta values, k=their number); statistic = mean of the domain means."""
    reps = _d1_reps(delta, domains_of, doms, st, purpose)
    lo, hi = _interval(reps, ci)
    return {"purpose": purpose, "point": d1_statistic(delta, domains_of, doms), "units": len(delta),
            "domains": list(doms), "replicates": st.n_boot, "ci_percentiles": list(ci), "ci_low": lo, "ci_high": hi}


def d2_bootstrap(delta, st, purpose, ci):
    """Section 8 D2: Delta(i) per item (file order); r.choices(items, k=number of items) per replicate; mean."""
    r = FZ.rng_rule(st.bootstrap_seed, purpose)
    n = len(delta)
    reps = [sum(r.choices(delta, k=n)) / n for _ in range(st.n_boot)]
    lo, hi = _interval(reps, ci)
    return {"purpose": purpose, "point": sum(delta) / n, "units": n, "replicates": st.n_boot,
            "ci_percentiles": list(ci), "ci_low": lo, "ci_high": hi}


def damage_bootstrap(metric, delta, domains_of, ev, st, purpose, ci):
    """The bootstrap of section 8 for a damage metric: D1 metrics on windows, D2 on items."""
    if metric == "D2":
        return d2_bootstrap(delta, st, purpose, ci)
    return d1_bootstrap(delta, domains_of, metric_domains(metric, ev), st, purpose, ci)


def sigma_n(metric, n_values, domains_of, ev, st):
    """G-D2 / section 8: sigma_N(M) = sample SD (denominator B - 1) of the B bootstrap values of N's level statistic
    on DEV (D1 metrics: mean of the domain means of NLL_N(w); D2: Acc_D2(N), n_values = c_N(i) as 0 / 1), with
    purpose 'N:DEV:<metric>:level'. Returns (sigma, level)."""
    purpose = level_purpose(metric)
    if metric == "D2":
        r = FZ.rng_rule(st.bootstrap_seed, purpose)
        n = len(n_values)
        reps = [sum(r.choices(n_values, k=n)) / n for _ in range(st.n_boot)]
        level = sum(n_values) / n
    else:
        doms = metric_domains(metric, ev)
        reps = _d1_reps(n_values, domains_of, doms, st, purpose)
        level = d1_statistic(n_values, domains_of, doms)
    return sample_sd(reps), level


def seed_spread(points):
    """Section 7.3 / 8: min, max and sample SD of the per-seed point estimates."""
    return {"min": min(points), "max": max(points), "sd": sample_sd(points) if len(points) > 1 else None}


def ppl_degradation(dnll):
    """PPL_degradation% = 100 (exp(dNLL) - 1) (Pilot section 5; display only)."""
    return 100.0 * (math.exp(dnll) - 1.0)


# --------------------------------------------------------------------------------- per-unit damage values (7.1)

def window_nll(rows):
    """[NLL(w)] of an evaluation's D1 rows (file order)."""
    return [r["nll"] for r in rows]


def window_damage(rows_theta, rows_n):
    """d_theta(w) = NLL_theta(w) - NLL_N(w) per window; both evaluations must cover the same windows in order."""
    if [(r["domain"], r["doc_id"]) for r in rows_theta] != [(r["domain"], r["doc_id"]) for r in rows_n]:
        raise ValueError("the D1 rows of the model and of N do not cover the same windows in order")
    return [a["nll"] - b["nll"] for a, b in zip(rows_theta, rows_n)]


def item_correct(rows):
    """c_theta(i) as 0 / 1 per D2 item (file order)."""
    return [1 if r["correct"] else 0 for r in rows]


def item_damage(rows_theta, rows_n):
    """e_theta(i) = c_N(i) - c_theta(i) per D2 item (protocol 7.1; larger is more damage)."""
    if [r["item"] for r in rows_theta] != [r["item"] for r in rows_n]:
        raise ValueError("the D2 rows of the model and of N do not cover the same items in order")
    return [cn - ct for ct, cn in zip(item_correct(rows_theta), item_correct(rows_n))]


def damage_values(metric, d_windows, e_items, domains_of, ev):
    """The point value of a damage metric from per-unit damages (D1 metrics from d(w), D2 from e(i))."""
    if metric == "D2":
        return sum(e_items) / len(e_items)
    return d1_statistic(d_windows, domains_of, metric_domains(metric, ev))


def damage_summary(d_windows, e_items, domains_of, acc_d2, ev):
    """Every damage metric of one model relative to N: D1-all / D1-diff / D1-same / per-domain dNLL with
    PPL_degradation%, Acc_D2 and D2 (= mean e = -dAcc)."""
    out = {}
    for m in d1_metrics(ev):
        v = damage_values(m, d_windows, None, domains_of, ev)
        out[m] = {"dnll": v, "ppl_degradation_pct": ppl_degradation(v)}
    out["D2"] = {"damage": sum(e_items) / len(e_items), "acc_d2": acc_d2}
    return out


# ------------------------------------------------------------------------------------------- D2c (v1b 7.1; report only)

def d2c_acc(rows):
    """v1b protocol 7.1, D2c: mu(l) = math.fsum(s_D2(i, l) over the items in order) / n; s_c = s_D2 - mu(l) (IEEE
    double); c_c(i) = 1[s_c(i, l*) > max over the other letters of s_c(i, l)] (a tie is wrong); Acc_c = mean c_c.
    `rows`: one evaluation's D2 rows (evaluate.score_d2: "scores" in letter order A..D, "answer_index"). Returns
    {"mu": [4 floats], "acc_c": float, "correct_c": [0 / 1 per item]}."""
    n = len(rows)
    if not n:
        raise ValueError("D2c over no item")
    k = len(rows[0]["scores"])
    mu = [math.fsum(r["scores"][l] for r in rows) / n for l in range(k)]
    cc = []
    for r in rows:
        sc = [r["scores"][l] - mu[l] for l in range(k)]
        a = r["answer_index"]
        cc.append(1 if sc[a] > max(v for l, v in enumerate(sc) if l != a) else 0)
    return {"mu": mu, "acc_c": sum(cc) / n, "correct_c": cc}


def d2c_damage(rows_theta, rows_n):
    """D2c damage = Acc_c(N) - Acc_c(theta), each with its own mu on the same split (larger is more damage)."""
    if [r["item"] for r in rows_theta] != [r["item"] for r in rows_n]:
        raise ValueError("the D2 rows of the model and of N do not cover the same items in order")
    return d2c_acc(rows_n)["acc_c"] - d2c_acc(rows_theta)["acc_c"]


# ------------------------------------------------------------------------------------------------- G-D5 (7.5)

def _ranks(xs):
    """Average ranks (1-based) with ties sharing the mean of their positions."""
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    ranks = [0.0] * len(xs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        for k in range(i, j + 1):
            ranks[order[k]] = (i + j) / 2.0 + 1.0
        i = j + 1
    return ranks


def spearman(xs, ys):
    """Spearman rank correlation = Pearson correlation of the average ranks (interpretation V1-I10). None when a
    rank vector is constant."""
    if len(xs) != len(ys) or len(xs) < 2:
        raise ValueError("Spearman needs two equally long lists of at least 2 values")
    rx, ry = _ranks(xs), _ranks(ys)
    mx, my = sum(rx) / len(rx), sum(ry) / len(ry)
    sxy = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    sxx = sum((a - mx) ** 2 for a in rx)
    syy = sum((b - my) ** 2 for b in ry)
    if sxx == 0 or syy == 0:
        return None
    return sxy / math.sqrt(sxx * syy)
