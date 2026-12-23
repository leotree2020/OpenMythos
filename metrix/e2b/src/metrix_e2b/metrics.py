"""The quantities of METRIX E2 protocol section 10 and the qualification and final status of 11.1 and 11.3, from the
per-unit values of the evaluations. The same code serves DEV (segment 8, the selection freeze record: every quantity
of 10.1-10.8, all secondary) and TEST (step 11, the result: the primary family 10.2 with its words, T1, T3, the final
status).

Inputs (SplitData): the split ("DEV" or "TEST"); the facts evaluated (smoke: the reduced set) and the two batches
restricted to them; N's evaluation (qa, cb, d1, d2); RAG's (qa); the evaluations of the stage-1 ends (F-stage1,
A-stage1) and of every arm's end (F-seq, F-rep4, F-rep1, F-cons, A-seq) per seed, as far as they exist; the arms'
statuses (comparable, per seed status); F-rep1's per-fact draws; the cost per (arm, seed).

Definitions (protocol):
  Acq_b(m)       Acc over batch b's facts of the fact Scores of m (exact); R = Acq1 of an arm's end (10.1).
  seed-average   per fact the mean of the three seeds' Scores, then Acc (10 记号).
  bootstrap      stats.paired_fact_bootstrap (units the batch's facts, the two strata; 10,000; purpose
                 '<X>-<Y>:<split>:<metric>:<seed or avg>'); the primary family at the 0.625 / 99.375 percentiles, every
                 other interval at 2.5 / 97.5.
  words          10.2 (superior, non-inferior, inferior, inconclusive; [lo, hi] the 98.75% interval, the three Delta_s
                 exact); NOT_REACHED when a side is not comparable; MATCH_FAILED (10.3, a only) when the seed-average
                 |Acq2(X) - Acq2(F-seq)| > 0.05 (exact). Neither has a word.
  rho            10.1 (E2-I12): (Acq1_end - c) / (Acq1_stage1_end - c), c = N's Acq1 on the split; UNDEFINED when the
                 denominator <= 0; the seed average from the seed-averaged values.
  secondary      10.4: per arm end vs N and vs F-seq, and per stage-1 end vs N: D1-diff, D1-all, D1-same (window
                 bootstrap stratified by domain; per-window d = NLL_X - NLL_Y), D2 (item bootstrap; e = c_Y - c_X), D2c
                 (c_c of v1b 7.1 computed on all items first, then items resampled; e = c_c,Y - c_c,X); the seed
                 average averages the per-unit differences over the seeds; each seed also reported.
  interference   10.6: Acq2(F stage-1 end) - Acq2(N) (batch 2 facts); A's stage-1 end when A-seq is comparable.
  f_rep1_groups  10.7: per seed the batch-1 facts by draw count (0 / >= 1 and 0, 1, 2); Acq1 of the seed's end; EMPTY.
  rag_comparison 10.8: Acq1, Acq2 of each arm's end minus RAG's.
  T1, T3         11.1 (TEST): Delta = Acq1(F stage-1 end) - Acq1(N), seed-average, 95% lower bound >= 0.30; N on TEST
                 within the PN ranges (incl. Acc_CB).
  final          11.3 (stops are decided before TEST: a run with a stop has no TEST stage).

New module (SUBMISSION_NOTE.md).
"""
from dataclasses import dataclass, field
from . import stats as S
from . import stops as STP
from .errors import ImplementationFail

ARMS = ("F-seq", "F-rep4", "F-rep1", "F-cons", "A-seq")
STAGE1 = ("F-stage1", "A-stage1")
DAMAGE_METRICS = ("D1-diff", "D1-all", "D1-same", "D2", "D2c")
WORDS = ("superior", "non-inferior", "inferior", "inconclusive")
NOT_REACHED, MATCH_FAILED, COMPARED = "NOT_REACHED", "MATCH_FAILED", "COMPARED"
UNDEFINED, EMPTY, NOT_PRODUCED = "UNDEFINED", "EMPTY", "NOT_PRODUCED"
CI95 = (2.5, 97.5)


@dataclass
class SplitData:
    split: str                                       # DEV or TEST
    facts: list
    batches: dict                                    # batch1, batch2: fact ids (restricted to `facts`)
    n: dict                                          # N's evaluation
    rag: dict = None                                 # RAG's evaluation (qa)
    ends: dict = field(default_factory=dict)         # arm or stage-1 key -> {seed: evaluation}
    comparable: dict = field(default_factory=dict)   # arm or stage-1 key -> bool
    draws: dict = field(default_factory=dict)        # F-rep1: seed -> {fact_id: times drawn}
    cost: dict = field(default_factory=dict)         # arm -> {seed: cost}


# ----------------------------------------------------------------------------------------------------- helpers

def stratum_of(facts):
    return {f["fact_id"]: f["stratum"] for f in facts}


def scores_of(ev):
    return S.fact_scores(ev["qa"])


def seeds_of(sd, key, contract):
    """The seeds of `key` with an evaluation, in protocol order."""
    return [s for s in contract.seeds if s in sd.ends.get(key, {})]


def full(sd, key, contract):
    """True when `key` is comparable and has the evaluations of all three seeds."""
    return bool(sd.comparable.get(key)) and seeds_of(sd, key, contract) == list(contract.seeds)


def avg_scores(sd, key, contract):
    return S.seed_average([scores_of(sd.ends[key][s]) for s in contract.seeds])


def boot(contract, sx, sy, ids, strata, purpose, ci):
    return S.paired_fact_bootstrap(sx, sy, ids, strata, contract.v1b.statistics, purpose, ci)


def word(lo, hi, deltas, m_r):
    """Protocol 10.2 (four words, mutually exclusive and exhaustive)."""
    if lo > 0 and all(d > 0 for d in deltas):
        return "superior"
    if lo > -m_r and all(d > -m_r for d in deltas):
        return "non-inferior"
    if hi < -m_r and all(d < -m_r for d in deltas):
        return "inferior"
    return "inconclusive"


# --------------------------------------------------------------------------------------- values (10.1, 10.6)

def values(contract, sd):
    """Per model Acq1, Acq2 (and unread) exact; per arm per seed and seed-average R, Acq2 and rho (10.1)."""
    b1, b2 = sd.batches["batch1"], sd.batches["batch2"]
    unread = [f["fact_id"] for f in sd.facts if f["exposure"] == "unread"]
    n_sc = scores_of(sd.n)
    c = S.acc(n_sc, b1)
    out = {"N": {"acq1": c, "acq2": S.acc(n_sc, b2), "acc_unread": S.acc(n_sc, unread)}}
    if sd.rag is not None:
        r_sc = scores_of(sd.rag)
        out["RAG"] = {"acq1": S.acc(r_sc, b1), "acq2": S.acc(r_sc, b2), "acc_unread": S.acc(r_sc, unread)}
    for key in STAGE1 + ARMS:
        seeds = seeds_of(sd, key, contract)
        if not seeds:
            out[key] = {"seeds": {}, "avg": None, "status": NOT_REACHED if key in ARMS else NOT_PRODUCED}
            continue
        per = {}
        for s in seeds:
            sc = scores_of(sd.ends[key][s])
            per[s] = {"acq1": S.acc(sc, b1), "acq2": S.acc(sc, b2), "acc_unread": S.acc(sc, unread)}
        avg = None
        if full(sd, key, contract):
            sc = avg_scores(sd, key, contract)
            avg = {"acq1": S.acc(sc, b1), "acq2": S.acc(sc, b2), "acc_unread": S.acc(sc, unread)}
        out[key] = {"seeds": per, "avg": avg, "comparable": bool(sd.comparable.get(key))}
    for key in ARMS:
        base = "A-stage1" if key == "A-seq" else "F-stage1"
        x = out[key]
        x["R"] = {s: v["acq1"] for s, v in x["seeds"].items()}
        x["rho"] = {s: rho(v["acq1"], out[base]["seeds"].get(s, {}).get("acq1"), c) for s, v in x["seeds"].items()}
        if x["avg"] is not None and out[base]["avg"] is not None:
            x["R_avg"] = x["avg"]["acq1"]
            x["rho_avg"] = rho(x["avg"]["acq1"], out[base]["avg"]["acq1"], c)
        else:
            x["R_avg"], x["rho_avg"] = None, None
    return out


def rho(end, stage1_end, c):
    """E2-I12: exact retention; UNDEFINED when the denominator <= 0 or the stage-1 value is missing."""
    if end is None or stage1_end is None:
        return None
    den = stage1_end - c
    if den <= 0:
        return {"value": UNDEFINED, "denominator": den}
    v = (end - c) / den
    return {"value": v, "float": float(v), "denominator": den}


# --------------------------------------------------------------------------------- primary family (10.2, 10.3)

def matching(contract, sd, vals):
    """10.3: X in match_arms: seed-average |Acq2(X) - Acq2(F-seq)| > match_tol -> MATCH_FAILED (exact)."""
    out = {}
    for x in contract.metrics.match_arms:
        if vals[x]["avg"] is None or vals["F-seq"]["avg"] is None:
            out[x] = {"status": NOT_REACHED}
            continue
        d = vals[x]["avg"]["acq2"] - vals["F-seq"]["avg"]["acq2"]
        out[x] = {"acq2_x": vals[x]["avg"]["acq2"], "acq2_fseq": vals["F-seq"]["avg"]["acq2"], "difference": d,
                  "tolerance": contract.metrics.match_tol, "matched": abs(d) <= contract.metrics.match_tol}
    return out


DEV_VALUES_SOURCE = "results/selection_freeze_record.json: dev_values.comparisons"


def _dev_values_of(dev_family, x, y, name):
    """TEST, a NOT_REACHED comparison: the DEV values of the same comparison in the selection freeze record's DEV
    comparisons (`dev_family`), which is NOT_REACHED there too (comparability comes from the same statuses)."""
    hits = [c for c in dev_family or [] if isinstance(c, dict) and (c.get("X"), c.get("Y"), c.get("metric")) == (
        x, y, name)]
    if len(hits) != 1 or hits[0].get("status") != NOT_REACHED or "dev_values" not in hits[0]:
        raise ImplementationFail("TEST comparison %s-%s %s is NOT_REACHED: the selection freeze record has no single "
                                 "NOT_REACHED DEV comparison with dev_values" % (x, y, name))
    return hits[0]["dev_values"]


def family(contract, sd, vals, match, dev_family=None):
    """10.2: the four comparisons (ARM_SPACE.json metrics.primary_family order) with the 98.75% interval, the three
    Delta_s and the word (or NOT_REACHED / MATCH_FAILED). A comparison with a side not comparable is NOT_REACHED and
    reports only the DEV values that exist (NOT_RUN seeds have none): on DEV the seeds' values of the split; on TEST
    the TEST values are NOT_PRODUCED (the side's checkpoints are not in the TEST list, protocol 9) and the DEV values
    are those of the selection freeze record (`dev_family`: its dev_values["comparisons"]; code-reviewer work commit
    1 round 1, MAJOR 1)."""
    m = contract.metrics
    strata = stratum_of(sd.facts)
    out = []
    for x, y, metric, batch in m.family:
        ids = sd.batches["batch%d" % batch]
        key = "acq%d" % batch
        name = "R" if metric == "R" else "Acq%d" % batch
        item = {"X": x, "Y": y, "metric": name, "batch": batch, "units": len(ids)}
        if not (full(sd, x, contract) and full(sd, y, contract)):
            item.update(status=NOT_REACHED, word=None)
            if sd.split == "TEST":
                item.update(test_values=NOT_PRODUCED, dev_values=_dev_values_of(dev_family, x, y, name),
                            dev_values_source=DEV_VALUES_SOURCE)
            else:
                item.update(dev_values={side: {s: v[key] for s, v in vals[side]["seeds"].items()} for side in (x, y)})
            out.append(item)
            continue
        deltas = {s: vals[x]["seeds"][s][key] - vals[y]["seeds"][s][key] for s in contract.seeds}
        b = boot(contract, avg_scores(sd, x, contract), avg_scores(sd, y, contract), ids, strata,
                 "%s-%s:%s:%s:avg" % (x, y, sd.split, name), m.ci_primary)
        item.update(delta_avg=vals[x]["avg"][key] - vals[y]["avg"][key], bootstrap=b, delta_seeds=deltas)
        if x in m.match_arms and not match[x]["matched"]:
            item.update(status=MATCH_FAILED, word=None)
        else:
            item.update(status=COMPARED, word=word(b["ci_low"], b["ci_high"], list(deltas.values()), m.m_r))
        out.append(item)
    return out


def f_cons_r(contract, sd, vals):
    """10.2 F-cons R (report only, 95%): R(F-cons) and R(F-cons) - R(F-seq), seed-average and per seed; the fixed
    sentence."""
    out = {"sentence": contract.metrics.fixed_cons, "R": vals["F-cons"]["R"], "R_avg": vals["F-cons"]["R_avg"]}
    if not (full(sd, "F-cons", contract) and full(sd, "F-seq", contract)):
        out["status"] = NOT_REACHED
        return out
    ids, strata = sd.batches["batch1"], stratum_of(sd.facts)
    out["status"] = COMPARED
    out["difference_avg"] = boot(contract, avg_scores(sd, "F-cons", contract), avg_scores(sd, "F-seq", contract), ids,
                                 strata, "F-cons-F-seq:%s:R:avg" % sd.split, CI95)
    out["difference_seeds"] = {s: vals["F-cons"]["R"][s] - vals["F-seq"]["R"][s] for s in contract.seeds}
    return out


# ------------------------------------------------------------------------------------- report-only (10.4-10.8)

def _fact_diff(contract, sd, x, y, batch, metric_name, sy_avg=None, sy_seed=None):
    """Seed-average and per-seed bootstrap (95%) of Acq_batch(x) - Acq_batch(y) over the batch's facts."""
    ids, strata = sd.batches["batch%d" % batch], stratum_of(sd.facts)
    out = {"seeds": {}}
    for s in seeds_of(sd, x, contract):
        sy = sy_seed(s) if sy_seed else None
        if sy is None:
            continue
        out["seeds"][s] = boot(contract, scores_of(sd.ends[x][s]), sy, ids, strata,
                               "%s-%s:%s:%s:%d" % (x, y, sd.split, metric_name, s), CI95)
    if full(sd, x, contract) and sy_avg is not None:
        out["avg"] = boot(contract, avg_scores(sd, x, contract), sy_avg, ids, strata,
                          "%s-%s:%s:%s:avg" % (x, y, sd.split, metric_name), CI95)
    else:
        out["avg"] = None
    return out


def interference(contract, sd):
    """10.6: Acq2(F stage-1 end) - Acq2(N) (and A's stage-1 end when A-seq is comparable)."""
    n_sc = scores_of(sd.n)
    keys = ["F-stage1"] + (["A-stage1"] if sd.comparable.get("A-seq") else [])
    return {k: _fact_diff(contract, sd, k, "N", 2, "Acq2", n_sc, lambda s: n_sc) for k in keys}


def rag_comparison(contract, sd):
    """10.8: each arm end's Acq1 and Acq2 minus RAG's; the fixed sentence."""
    out = {"sentence": contract.metrics.fixed_rag, "arms": {}}
    if sd.rag is None:
        out["status"] = NOT_PRODUCED
        return out
    r_sc = scores_of(sd.rag)
    for x in ARMS:
        if not seeds_of(sd, x, contract):
            out["arms"][x] = {"status": NOT_REACHED}
            continue
        out["arms"][x] = {b: _fact_diff(contract, sd, x, "RAG", b, "Acq%d" % b, r_sc, lambda s: r_sc)
                          for b in (1, 2)}
    return out


def f_rep1_groups(contract, sd):
    """10.7: per seed of F-rep1, the batch-1 facts grouped by times drawn (never / at least once; 0, 1, 2, ...);
    Acq1 of the seed's end per group with the number of facts; EMPTY for an empty group. No seed average."""
    out = {}
    b1 = sd.batches["batch1"]
    for s in seeds_of(sd, "F-rep1", contract):
        d = sd.draws.get(s)
        if d is None:
            raise ImplementationFail("F-rep1 seed %d: no draw counts" % s)
        sc = scores_of(sd.ends["F-rep1"][s])
        groups = {"never": [f for f in b1 if d[f] == 0], "at_least_once": [f for f in b1 if d[f] >= 1]}
        for k in sorted({d[f] for f in b1} | {0, 1, 2}):
            groups["count_%d" % k] = [f for f in b1 if d[f] == k]
        out[s] = {g: ({"facts": len(ids), "acq1": S.acc(sc, ids)} if ids else {"facts": 0, "acq1": EMPTY})
                  for g, ids in groups.items()}
    return out


def _d2c_correct(ev):
    return S.d2c_acc(ev["d2"])["correct_c"]


def _units(ev, metric):
    """Per-unit values whose difference is the damage: D1 NLL per window; D2 correct; D2c corrected correct."""
    if metric.startswith("D1"):
        return S.window_nll(ev["d1"])
    if metric == "D2":
        return S.item_correct(ev["d2"])
    return _d2c_correct(ev)


def _damage_delta(ev_x, ev_y, metric):
    """Per-unit damage of X relative to Y (larger is more damage): D1 NLL_X - NLL_Y; D2 / D2c c_Y - c_X."""
    if metric.startswith("D1"):
        S.window_damage(ev_x["d1"], ev_y["d1"])                  # the same windows in order
        return [a - b for a, b in zip(_units(ev_x, metric), _units(ev_y, metric))]
    S.item_damage(ev_x["d2"], ev_y["d2"])                        # the same items in order
    return [b - a for a, b in zip(_units(ev_x, metric), _units(ev_y, metric))]


def damage_compare(contract, sd, x, y_evs, purpose_y):
    """Secondary damage of `x` relative to y (`y_evs`: seed -> evaluation of Y, or {None: N's}): per metric the seed
    average (per-unit differences averaged over the seeds, then the bootstrap) and each seed (95%)."""
    ev_cfg, st = contract.v1b.evaluation, contract.v1b.statistics
    doms = [w["domain"] for w in sd.n["d1"]]
    out = {}
    for metric in DAMAGE_METRICS:
        boot_metric = "D2" if metric in ("D2", "D2c") else metric
        per = {}
        for s in seeds_of(sd, x, contract):
            ey = y_evs.get(s, y_evs.get(None))
            if ey is None:
                continue
            delta = _damage_delta(sd.ends[x][s], ey, metric)
            per[s] = S.damage_bootstrap(boot_metric, delta, doms, ev_cfg, st,
                                        "%s-%s:%s:%s:%d" % (x, purpose_y, sd.split, metric, s), CI95)
            per[s]["_delta"] = delta
        avg = None
        if full(sd, x, contract) and all(s in per for s in contract.seeds):
            mean = [sum(v) / len(contract.seeds) for v in zip(*[per[s]["_delta"] for s in contract.seeds])]
            avg = S.damage_bootstrap(boot_metric, mean, doms, ev_cfg, st,
                                     "%s-%s:%s:%s:avg" % (x, purpose_y, sd.split, metric), CI95)
        for v in per.values():
            v.pop("_delta")
        out[metric] = {"avg": avg, "seeds": per}
    return out


def secondary(contract, sd):
    """10.4: arms' ends vs N and vs F-seq, stage-1 ends vs N; N's levels; the D1 windows per domain."""
    n = {None: sd.n}
    out = {"vs_N": {}, "vs_F-seq": {}, "stage1_vs_N": {}}
    for x in ARMS:
        if not seeds_of(sd, x, contract):
            out["vs_N"][x] = out["vs_F-seq"][x] = {"status": NOT_REACHED}
            continue
        out["vs_N"][x] = damage_compare(contract, sd, x, n, "N")
        if x != "F-seq" and seeds_of(sd, "F-seq", contract):
            out["vs_F-seq"][x] = damage_compare(contract, sd, x, sd.ends["F-seq"], "F-seq")
    for k in STAGE1:
        if seeds_of(sd, k, contract):
            out["stage1_vs_N"][k] = damage_compare(contract, sd, k, n, "N")
    return out


def d1_windows(sd):
    """The number of D1 windows per domain of the split's evaluation (E2 4.2: reported with the D1 values)."""
    out = {}
    for w in sd.n["d1"]:
        out[w["domain"]] = out.get(w["domain"], 0) + 1
    return out


# 10.5: the numeric fields of a cost whose three seeds' mean cost() reports (testgate.test_inputs_problems checks them
# before the TEST marker).
COST_MEAN_KEYS = ("steps", "sentences", "new_sentences", "replay_sentences", "stage3_sentences",
                  "gpu_seconds_train_and_checks", "gpu_seconds_evaluation", "gpu_seconds_save", "gpu_seconds_reload")


def cost(contract, sd):
    """10.5: per (arm, seed) the cost the caller collected, and the three seeds' mean of the numeric fields."""
    out = {}
    for x in ARMS:
        per = sd.cost.get(x, {})
        mean = None
        if per and all(s in per for s in contract.seeds):
            mean = {k: sum(per[s][k] for s in contract.seeds) / len(contract.seeds) for k in COST_MEAN_KEYS}
        out[x] = {"seeds": per, "mean": mean}
    return out


# ---------------------------------------------------------------------------------------- qualification (11.1)

def t1(contract, sd):
    """11.1 T1 (TEST): seed-average Delta = Acq1(F stage-1 end) - Acq1(N), 95% lower bound >= 0.30."""
    if not full(sd, "F-stage1", contract):
        return {"status": NOT_REACHED, "holds": False}
    b = boot(contract, avg_scores(sd, "F-stage1", contract), scores_of(sd.n), sd.batches["batch1"],
             stratum_of(sd.facts), "F-stage1-N:%s:Acq1:avg" % sd.split, CI95)
    return {"bootstrap": b, "lower_min": contract.metrics.t1_lower_min,
            "holds": b["ci_low"] >= contract.metrics.t1_lower_min}


def t3(contract, sd, summary_n):
    """11.1 T3 (TEST): N within the PN ranges on TEST-QA (incl. Acc_CB; v1 B24's T3 reading)."""
    ok, items = STP.pn_ok(contract, summary_n)
    return {"holds": ok, "items": items}


def final_status(qual, fam):
    """11.3 for a run that reached TEST (no stop): T1 or T3 fails -> PIPELINE_NOT_QUALIFIED; at least one word ->
    PASS; none -> NOT_REACHED if any comparison is NOT_REACHED, else MATCH_FAILED. Returns {final_status, words}."""
    words = {"%s-%s:%s" % (c["X"], c["Y"], c["metric"]): (c["word"] or c["status"]) for c in fam}
    if not (qual["T1"]["holds"] and qual["T3"]["holds"]):
        return {"final_status": "PIPELINE_NOT_QUALIFIED", "words": words}
    if any(c["word"] for c in fam):
        return {"final_status": "PASS", "words": words}
    if any(c["status"] == NOT_REACHED for c in fam):
        return {"final_status": "NOT_REACHED", "words": words}
    return {"final_status": "MATCH_FAILED", "words": words}


def final_without_test(stop_code):
    """11.3 items 1-2 for a run that stopped before TEST: its final status by the stop code."""
    return {"ST2": "PIPELINE_NOT_QUALIFIED", "ST23": "NOT_REACHED", "ST26": "NOT_REACHED", "ST25": "NO_FORGETTING",
            "ST24": "IMPLEMENTATION_FAIL", "ST27": "IMPLEMENTATION_FAIL"}.get(stop_code)


# ---------------------------------------------------------------------------------------------------- all

def compute(contract, sd, summary_n=None, dev_family=None):
    """Every quantity of section 10 on the split; on TEST also T1, T3 and the final status (`dev_family`: the
    selection freeze record's DEV comparisons, for the NOT_REACHED comparisons on TEST)."""
    vals = values(contract, sd)
    match = matching(contract, sd, vals)
    fam = family(contract, sd, vals, match, dev_family)
    out = {"split": sd.split, "values": vals, "comparisons": fam, "matching": match, "f_cons_r": f_cons_r(contract, sd, vals),
           "secondary": secondary(contract, sd), "cost": cost(contract, sd), "interference": interference(contract, sd),
           "f_rep1_groups": f_rep1_groups(contract, sd), "rag_comparison": rag_comparison(contract, sd),
           "d1_windows": d1_windows(sd)}
    if sd.split == "TEST":
        qual = {"T1": t1(contract, sd), "T3": t3(contract, sd, summary_n)}
        out["qualification"] = qual
        out["final"] = final_status(qual, fam)
    else:
        out["note"] = ("DEV: every quantity is secondary (protocol 10.4 last sentence); the words of the comparisons "
                       "on DEV are not conclusions")
    return out
