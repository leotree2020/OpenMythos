"""Gate 0, the TEST confirmation T1-T3, the Gate M comparisons, D2c, the conclusion words and the final status of
METRIX E1-V1B.

v1b protocol 9.1 (G0.1-G0.8 with F = the three F@d0 models and S, Y at d0; G0.9 not applicable, not computed), 9.3 (the
values at t are those of each seed's s_t checkpoint, 6.4 rule 6, no interpolation; t in {0.70, 0.80}, every t = 0.70
comparison secondary; D2c report only), 9.7 item 3 (replaced: PASS when at least one primary comparison has a word),
6.5 (Acq_TEST = the seed mean of the s_t checkpoints' TEST Acc, exact; tau_TEST). Unchanged from v1 (copied from
metrix/e1-v1/src/metrix_e1v1/gate.py, commit a8de7a43; SUBMISSION_NOTE.md):
protocol v1 section 9.1 (T1-T3), 9.3 (per t, metric and split: each
method's damage relative to N and Delta(L-F), Delta(A-F), seed-average and per seed with CI; NOT_REACHED;
MATCH_FAILED on TEST), 9.4 (the primary family TEST / t = 0.80 / D1-diff with 97.5% CIs, everything else secondary
with 95% CIs; the four words, mutually exclusive and exhaustive, only for method comparisons on D1-all, D1-diff,
D1-same, D2, not for D2 when it is D2_NOT_QUALIFIED), 9.6 (vocabulary; NOT_REACHED, MATCH_FAILED, D2_NOT_QUALIFIED),
9.7 items 1, 2, 4 (final status), section 8 (bootstraps, purposes). Interpretations B14 (Gate 0 reasons), B15, B24 (T1-T3 reasons and the reading of T3). Thresholds come from
metrix_e1v1b.contract. Smoke mode computes everything and fixes every status to NOT_TESTED; preflight mode is refused.

Ported in part from metrix/e1-pilot/src/metrix_e1/gate.py (Gate 0, T1-T3; PROVENANCE.md); Gate M is new.
"""

from . import gate_d as GD
from . import iso as ISO
from . import stats as S
from .errors import STATUSES
from .mode import SMOKE_GATE_NOTE, SMOKE_LABEL

CONDITIONS = ("G0.1", "G0.2", "G0.3", "G0.4", "G0.5", "G0.6", "G0.7", "G0.8")
REASON = {"G0.1": "IMPLEMENTATION_FAIL", "G0.2": "IMPLEMENTATION_FAIL", "G0.6": "IMPLEMENTATION_FAIL",
          "G0.7": "IMPLEMENTATION_FAIL", "G0.8": "IMPLEMENTATION_FAIL", "G0.4": "OPTIMIZATION_FAIL",
          "G0.5": "OPTIMIZATION_OR_CAPACITY_UNRESOLVED", "G0.3": None}
TEST_CONDITIONS = ("T1", "T2", "T3")
TEST_REASON = {"T1": "OPTIMIZATION_OR_CAPACITY_UNRESOLVED", "T2": "IMPLEMENTATION_FAIL", "T3": None}
RECALIBRATION_NOTE = "需重新校准"
TOO_HARD_NOTE = "对该模型与该训练量过难"
NOT_REACHED, MATCH_FAILED = ISO.NOT_REACHED, ISO.MATCH_FAILED
SECONDARY = "次要"


def _word(w):
    if w is not None and w not in STATUSES:
        raise ValueError("%r is not a protocol section 9.6 status" % (w,))
    return w


def _in(x, iv):
    return iv[0] <= x <= iv[1]


def _judged(mode):
    if mode.preflight:
        raise ValueError("preflight mode is timing only; no gate is judged")


# ---------------------------------------------------------------------------------------------- Gate 0 (9.1)

def n_range_values(n_summary, strata):
    """The numbers of G0.3 (DEV) or T3 (TEST) from N's stats.fact_summary."""
    v = {"acc_learned": float(n_summary["acc_learned"]), "acc_unread": float(n_summary["acc_unread"]),
         "acc_cb": float(n_summary["acc_cb"])}
    for s_ in strata:
        v["acc_learned:%s" % s_] = float(n_summary["acc_learned:%s" % s_])
    return v


def n_ranges_hold(v, g):
    """G0.3 / T3 (B22, B24): every range holds."""
    return (_in(v["acc_learned"], g.g3_learned) and _in(v["acc_unread"], g.g3_unread) and _in(v["acc_cb"], g.g3_cb)
            and all(_in(v[k], g.g3_stratum) for k in v if k.startswith("acc_learned:")))


class _Facts:
    """Fact groups, strata and seed-averages of one split (bootstrap purposes '<X>-<Y>:<split>:<seed or avg>')."""

    def __init__(self, facts, contract, split, summaries):
        self.st, self.seeds, self.split = contract.statistics, contract.training_seeds, split
        self.grp = S.groups(facts, self.st.strata)
        self.stratum_of = {f["fact_id"]: f["stratum"] for f in facts}
        self.summ = summaries                    # {"N": summary, arm: {seed: summary}}
        self._avg = {}

    def scores(self, arm, seed):
        if arm == "N":
            return self.summ["N"]["scores"]
        if seed == "avg":
            if arm not in self._avg:
                self._avg[arm] = S.seed_average([self.summ[arm][s]["scores"] for s in self.seeds])
            return self._avg[arm]
        return self.summ[arm][seed]["scores"]

    def cmp(self, x, y, seed, group="learned", label=None):
        label = label or "%s-%s" % (x, y)
        a, b = label.split("-", 1) if "-" in label else (label, y)
        return S.paired_fact_bootstrap(self.scores(x, seed), self.scores(y, seed), self.grp[group], self.stratum_of,
                                       self.st, S.fact_purpose(a, b, self.split, seed), self.st.ci95)


def compute_gate0_values(inp, contract):
    """The numbers G0.1-G0.8 read (v1b 9.1: G0.9 not applicable, not computed). `inp`: leakage (the DEV leakage
    report), all_finite, nonfinite (descriptions), facts, N (fact summary of N on DEV), F / S / Y ({seed: fact summary
    at d0}; F = F@d0), repro ({seed: (evaluation in training, evaluation after reload)} of F@d0)."""
    c = _Facts(inp["facts"], contract, "DEV", inp)
    g, learned = contract.gate0, c.grp["learned"]
    v = {"G0.1": {"leakage_result": inp["leakage"]["result"],
                  "over_limit": sorted(k for k, x in inp["leakage"]["checks"].items() if not x["within_limit"])},
         "G0.2": {"all_finite": bool(inp["all_finite"]), "nonfinite": list(inp.get("nonfinite", []))},
         "G0.3": n_range_values(inp["N"], c.st.strata),
         "G0.4": {"acc_cb_by_seed": {str(s): float(inp["F"][s]["acc_cb"]) for s in c.seeds}}}
    v["G0.5"] = {"acc_avg": float(S.acc(c.scores("F", "avg"), learned)), "delta_avg": c.cmp("F", "N", "avg"),
                 "delta_by_seed": {str(s): c.cmp("F", "N", s)["point"] for s in c.seeds}}
    for cond, arm in (("G0.6", "S"), ("G0.7", "Y")):
        d = c.cmp(arm, "N", "avg")
        v[cond] = {"point": d["point"], "ci_high": d["ci_high"], "delta_avg": d}
    tol = dict(score_tol=g.g8_score_tol, top2_tol=g.g8_top2_tol, nll_tol=g.g8_nll_tol, d2_tol=g.g8_d2_tol)
    v["G0.8"] = {"checkpoints": {str(s): GD.unit_compare(a, b, **tol) for s, (a, b) in inp["repro"].items()}}
    return v


def judge_gate0(values, contract, mode):
    """G0.1-G0.8 (v1b: G0.9 not applicable). Returns {conditions, gate0_status, reasons, note}; reasons by B14."""
    _judged(mode)
    g, v = contract.gate0, values
    sat = {"G0.1": v["G0.1"]["leakage_result"] == "PASS" and not v["G0.1"]["over_limit"],
           "G0.2": v["G0.2"]["all_finite"], "G0.3": n_ranges_hold(v["G0.3"], g),
           "G0.4": all(a >= g.g4_cb_min for a in v["G0.4"]["acc_cb_by_seed"].values())}
    x = v["G0.5"]
    sat["G0.5"] = (x["acc_avg"] >= g.g5_acc_min and x["delta_avg"]["ci_low"] > 0
                   and all(d > 0 for d in x["delta_by_seed"].values()))
    sat["G0.6"] = v["G0.6"]["point"] <= g.g6_point_max and v["G0.6"]["ci_high"] <= g.g6_upper_max
    sat["G0.7"] = v["G0.7"]["point"] <= g.g7_point_max and v["G0.7"]["ci_high"] <= g.g7_upper_max
    ck = v["G0.8"]["checkpoints"]
    sat["G0.8"] = set(ck) == {str(s) for s in contract.training_seeds} and all(c["satisfied"] for c in ck.values())
    conds = {}
    for c in CONDITIONS:
        reason, note = None, None
        if not sat[c]:
            reason = REASON[c]
            if c == "G0.5" and not sat["G0.4"]:
                reason = REASON["G0.4"]
            if c == "G0.5" and v["G0.5"]["acc_avg"] < contract.pilot.too_hard_below:
                note = TOO_HARD_NOTE
            if c == "G0.3":
                note = RECALIBRATION_NOTE
        conds[c] = {"satisfied": sat[c], "reason": _word(reason), "note": note}
    return _status(conds, sat, mode, "gate0_status")


def compute_test_values(inp, contract):
    """T1-T3 on TEST: `inp` as for Gate 0 with TEST fact summaries (N with its TRAIN closed book)."""
    c = _Facts(inp["facts"], contract, "TEST", inp)
    v = {"T1": {"acc_avg": float(S.acc(c.scores("F", "avg"), c.grp["learned"])), "delta_avg": c.cmp("F", "N", "avg")},
         "T2": {}}
    for arm in ("S", "Y"):
        d = c.cmp(arm, "N", "avg")
        v["T2"][arm] = {"point": d["point"], "ci_high": d["ci_high"], "delta_avg": d}
    v["T3"] = n_range_values(inp["N"], c.st.strata)
    return v


def judge_test(values, gate0_status, contract, mode):
    """T1-T3 (B24 reasons; T3 with Acc_CB(N))."""
    _judged(mode)
    if not mode.smoke and gate0_status != "PASS":
        raise ValueError("T1-T3 are judged only after Gate 0 PASS (got %r)" % (gate0_status,))
    g, v = contract.gate0, values
    sat = {"T1": v["T1"]["acc_avg"] >= g.t1_acc_min and v["T1"]["delta_avg"]["ci_low"] > 0,
           "T2": (v["T2"]["S"]["point"] <= g.g6_point_max and v["T2"]["S"]["ci_high"] <= g.g6_upper_max
                  and v["T2"]["Y"]["point"] <= g.g7_point_max and v["T2"]["Y"]["ci_high"] <= g.g7_upper_max),
           "T3": n_ranges_hold(v["T3"], g)}
    conds = {c: {"satisfied": sat[c], "reason": _word(None if sat[c] else TEST_REASON[c]),
                 "note": RECALIBRATION_NOTE if c == "T3" and not sat[c] else None} for c in TEST_CONDITIONS}
    return _status(conds, sat, mode, "test_status")


def _status(conds, sat, mode, key):
    if mode.smoke:
        for c in conds.values():
            c["reason"] = None
        return {"conditions": conds, key: _word("NOT_TESTED"), "reasons": [], "note": SMOKE_GATE_NOTE,
                "label": SMOKE_LABEL}
    reasons = sorted({c["reason"] for c in conds.values() if c["reason"]})
    status = "PASS" if all(sat.values()) else "PIPELINE_NOT_QUALIFIED"
    return {"conditions": conds, key: _word(status), "reasons": [_word(r) for r in reasons], "note": None}


def fact_comparisons(facts, summaries, contract, split, arms=("F", "S", "Y")):
    """Reported (protocol 9.1 只报告; DATA_MANIFEST reported_values gate0 comparisons): Delta(arm - N) on learned facts
    and Spill(arm) = Acc(arm, unread) - Prior on unread facts, per seed and seed-average."""
    c = _Facts(facts, contract, split, summaries)
    out = {}
    for seed in list(c.seeds) + ["avg"]:
        for arm in arms:
            out["%s-N:%s" % (arm, seed)] = c.cmp(arm, "N", seed)
            out["Spill-%s:%s" % (arm, seed)] = c.cmp(arm, "N", seed, group="unread", label="Spill-%s" % arm)
    return out


# ------------------------------------------------------------------------------------------- Gate M (9.3, 9.4)

def word(lo, hi, seed_points, m):
    """Protocol 9.4: superior / non-inferior / inferior / inconclusive (mutually exclusive and exhaustive)."""
    if hi < 0 and all(d < 0 for d in seed_points):
        return "superior"
    if hi < m and all(d < m for d in seed_points):
        return "non-inferior"
    if lo > m and all(d > m for d in seed_points):
        return "inferior"
    return "inconclusive"


def unit_values(seed_points, units_by_seed, metric):
    """v1b protocol 6.4 rule 6 per seed: the per-unit damage at t is the value on the seed's s_t checkpoint (no
    interpolation). `seed_points`: {seed: iso status with "s_t"}; `units_by_seed`: {seed: {s_t: {"d": [...],
    "e": [...]}}}. Returns {seed: list}."""
    key = "e" if metric == "D2" else "d"
    return {s: units_by_seed[s][p["s_t"]][key] for s, p in seed_points.items()}


def _avg(lists):
    return [sum(v) / len(lists) for v in zip(*lists)]


def _boot(metric, values, domains_of, contract, purpose, ci):
    return S.damage_bootstrap(metric, values, domains_of, contract.evaluation, contract.statistics, purpose, ci)


def metrics(contract):
    """M of section 9.3: D1-all, D1-diff, D1-same, D2 and the per-domain D1-books, D1-c4, D1-wikitext."""
    return tuple(contract.gate_d.damage_metrics) + tuple(contract.comparisons.domain_metrics)


def gate_m(split, points, units, domains_of, contract, margins, d2_status, match=None, mode=None):
    """Section 9.3 for one split. `points`: {method: iso.method_points}; `units`: {method: {seed: {s_t: {"d", "e"}}}}
    of this split; `domains_of`: the D1 domain of every window of the split; `margins`: m(M) of MARGIN_RECORD;
    `d2_status`: Gate D's D2 status; `match` (TEST): {(method, t label): {"acq_test": Fraction, "status"}}.
    Returns {"damage": {...}, "comparisons": {...}} keyed '<X>-N:<split>:<metric>:<t>' and '<X>-F:<split>:<metric>:<t>'."""
    cmp_c = contract.comparisons
    if (split == cmp_c.primary_split) != (match is not None):
        raise ValueError("gate_m: the TEST match (protocol 6.5) is required on TEST and only there (split %r, match %s)"
                         % (split, "given" if match is not None else "None"))
    seeds = contract.training_seeds
    damage, comparisons = {}, {}
    for t in contract.iso.targets:
        tl = S.t_label(t)
        for metric in metrics(contract):
            v = {}
            for x in ("F", "L", "A"):
                p = points[x][tl]
                key = "%s-N:%s:%s:%s" % (x, split, metric, tl)
                if p["status"] != ISO.COMPARABLE:
                    damage[key] = {"status": NOT_REACHED, "word": None}
                    continue
                v[x] = unit_values(p["seeds"], units[x], metric)
                res = {"status": ISO.COMPARABLE, "word": None, "secondary": SECONDARY}
                for s in seeds:
                    res[str(s)] = _boot(metric, v[x][s], domains_of, contract,
                                        S.damage_purpose(x, "N", split, metric, t, s), contract.statistics.ci95)
                res["avg"] = _boot(metric, _avg([v[x][s] for s in seeds]), domains_of, contract,
                                   S.damage_purpose(x, "N", split, metric, t, "avg"), contract.statistics.ci95)
                res["seed_spread"] = S.seed_spread([res[str(s)]["point"] for s in seeds])
                damage[key] = res
            for x, y in cmp_c.primary_pairs:
                key = "%s-%s:%s:%s:%s" % (x, y, split, metric, tl)
                status = ISO.comparison_status(points[x][tl]["status"], points[y][tl]["status"])
                if status == NOT_REACHED:
                    comparisons[key] = {"status": NOT_REACHED, "word": None}
                    continue
                if match is not None and match[(x, tl)]["status"] == MATCH_FAILED:
                    status = MATCH_FAILED
                primary = split == cmp_c.primary_split and t == cmp_c.primary_t and metric == cmp_c.primary_metric
                ci = contract.statistics.ci_primary if primary else contract.statistics.ci95
                res = {"status": status, "primary": primary, "secondary": None if primary else SECONDARY,
                       "ci_percentiles": list(ci)}
                for s in seeds:
                    res[str(s)] = _boot(metric, [a - b for a, b in zip(v[x][s], v[y][s])], domains_of, contract,
                                        S.damage_purpose(x, y, split, metric, t, s), ci)
                delta_avg = [a - b for a, b in zip(_avg([v[x][s] for s in seeds]), _avg([v[y][s] for s in seeds]))]
                res["avg"] = _boot(metric, delta_avg, domains_of, contract, S.damage_purpose(x, y, split, metric, t, "avg"),
                                   ci)
                res["seed_spread"] = S.seed_spread([res[str(s)]["point"] for s in seeds])
                gets_word = metric in cmp_c.word_metrics and not (metric == "D2" and d2_status == GD.D2_NOT_QUALIFIED)
                if status == MATCH_FAILED or not gets_word:
                    res["word"] = None
                    res["no_word_reason"] = ("MATCH_FAILED" if status == MATCH_FAILED else
                                             "D2_NOT_QUALIFIED" if metric == "D2" else "per-domain metric")
                else:
                    res["margin"] = margins[metric]
                    res["word"] = word(res["avg"]["ci_low"], res["avg"]["ci_high"],
                                       [res[str(s)]["point"] for s in seeds], margins[metric])
                if mode is not None and mode.smoke:
                    res["label"] = SMOKE_LABEL
                comparisons[key] = res
    return {"damage": damage, "comparisons": comparisons}


def test_match(points, test_acc, contract):
    """v1b protocol 6.5: Acq_TEST(X, t) = mean over the seeds of Acc(X_s@s_t, TEST-QA, learned) (exact) for every
    comparable (X, t), and the match of L and A with F. `test_acc`: {method: {seed: {s_t: exact TEST Acc(learned)}}}.
    Returns {(method, t label): {"acq_test", "status"}}."""
    out = {}
    seeds = contract.training_seeds
    for x in ("F", "L", "A"):
        for tl, p in points[x].items():
            if p["status"] != ISO.COMPARABLE:
                continue
            vals = [test_acc[x][s][p["seeds"][s]["s_t"]] for s in seeds]
            out[(x, tl)] = {"acq_test": ISO.acq_test(vals), "status": None}
    for x in ("L", "A"):
        for tl in [k for (m, k) in out if m == x]:
            if ("F", tl) in out:
                out[(x, tl)]["status"] = ISO.match_status(out[(x, tl)]["acq_test"], out[("F", tl)]["acq_test"],
                                                          contract.iso.tau_test)
    return out


def d2c_compare(points, d2c, contract):
    """v1b protocol 9.3, D2c (report only: no CI, no word, no status): for every method and comparable t, the D2c
    of each seed's s_t checkpoint and their seed average, and Delta D2c(L-F), Delta D2c(A-F) per seed and seed-average
    where both sides are comparable. `d2c`: {method: {seed: {s_t: D2c damage}}}."""
    seeds = contract.training_seeds
    out = {"method": {}, "delta": {}, "note": "report only (v1b protocol 7.1, 9.3): no CI, no word, no status"}
    for t in contract.iso.targets:
        tl = S.t_label(t)
        for x in ("F", "L", "A"):
            p = points[x][tl]
            if p["status"] != ISO.COMPARABLE:
                out["method"]["%s:%s" % (x, tl)] = {"status": NOT_REACHED}
                continue
            per = {str(s): d2c[x][s][p["seeds"][s]["s_t"]] for s in seeds}
            out["method"]["%s:%s" % (x, tl)] = dict(per, avg=sum(per.values()) / len(seeds))
        for x, y in contract.comparisons.primary_pairs:
            key = "%s-%s:%s" % (x, y, tl)
            if ISO.comparison_status(points[x][tl]["status"], points[y][tl]["status"]) != ISO.COMPARABLE:
                out["delta"][key] = {"status": NOT_REACHED}
                continue
            mx, my = out["method"]["%s:%s" % (x, tl)], out["method"]["%s:%s" % (y, tl)]
            per = {str(s): mx[str(s)] - my[str(s)] for s in seeds}
            out["delta"][key] = dict(per, avg=mx["avg"] - my["avg"])
    return out


# --------------------------------------------------------------------------------------------- final status (9.7)

def final_status(gate0_status, test_status, gate_d_status, comparisons, contract, mode):
    """Protocol 9.7 from the Gate 0, T1-T3 and Gate D statuses and the TEST comparisons (gate_m(split="TEST")); item 3
    as replaced by v1b: with Gate 0, Gate D and T1-T3 passed, at least one of the two primary comparisons with a word
    -> PASS, listing each comparison's word or status; neither with a word -> NOT_REACHED if either is NOT_REACHED,
    else MATCH_FAILED. Items 1, 2, 4 unchanged."""
    _judged(mode)
    c = contract.comparisons
    keys = ["%s-%s:%s:%s:%s" % (x, y, c.primary_split, c.primary_metric, S.t_label(c.primary_t)) for x, y in c.primary_pairs]
    primary = {k: comparisons[k] for k in keys}
    if mode.smoke:
        return {"final_status": "NOT_TESTED", "primary": primary, "note": SMOKE_GATE_NOTE, "label": SMOKE_LABEL}
    if gate0_status != "PASS" or test_status != "PASS":
        status, words = "PIPELINE_NOT_QUALIFIED", None
    elif gate_d_status != "PASS":
        status, words = "PIPELINE_NOT_QUALIFIED", None
    elif any(p.get("word") for p in primary.values()):
        status, words = "PASS", {k: p.get("word") or p["status"] for k, p in primary.items()}
    elif any(p["status"] == NOT_REACHED for p in primary.values()):
        status, words = NOT_REACHED, None
    else:
        status, words = MATCH_FAILED, None
    return {"final_status": status, "words": words, "primary": primary, "note": None}


def final_status_without_test(stop, comparisons_dev=None):
    """v1b protocol 6.8 item 6, ST21 / ST22: the final status NOT_REACHED without TEST (the TEST list is empty)."""
    if stop not in ("ST21", "ST22"):
        raise ValueError("only ST21 and ST22 end with NOT_REACHED before TEST")
    return {"final_status": NOT_REACHED, "words": None, "primary": None, "stop": stop,
            "note": "%s: TEST not generated, not evaluated (v1b protocol 6.8 item 6, section 13)" % stop}
