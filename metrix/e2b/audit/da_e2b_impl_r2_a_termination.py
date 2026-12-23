"""data-auditor, METRIX-E2B implementation work commit 1, round 2, items D1 and D2: the termination check (protocol 14,
v1b 14 kept) on the two drill repositories, each in a fresh clone of its bundle (only the pushed branch metrix-e2).
Round 2: copied from my round-1 script da_e2b_impl_r1_a_termination.py; changed: the inputs are the regenerated
bundles (input set r2 of the lib; set r1 = the round-1 bundles, used by da_e2b_impl_r2_e_preflight.py for the
sensitivity check), the preflight checks are checked key by key (item D7), and the experiment name E2B is checked in
the LABEL, the experiment records and the notes (A2k; round 1 printed it as a note only).

  normal             expected PASS
  st23_coarse_jump   expected PASS_EARLY_STOP (F-stage1-202 COARSE_JUMP at step 6 -> ST23 in segment 2)

For every item of ARM_SPACE.json reported_values (freeze commit): the file and fields exist (or the item is listed as
NOT_PRODUCED / NOT_RUN with its reason); every value that can be recomputed from the committed per-unit values is
recomputed here and compared (floats |diff| <= 1e-12, exact values exactly, everything else exactly).

Own code only (da_e2b_impl_r2_lib.py); standard library + git; no model weights; no TEST data (the drill repositories'
TEST stage is the synthetic one of the smoke test, made-up per-unit values; allowed by the instruction).

  python3 -B -I metrix/e2b/audit/da_e2b_impl_r2_a_termination.py
"""
import json
import sys
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import da_e2b_impl_r2_lib as L  # noqa: E402

AUDIT = Path(__file__).resolve().parent
ARMS = ("F-seq", "F-rep4", "F-rep1", "F-cons", "A-seq")
STAGE1 = ("F-stage1", "A-stage1")
KEY_STAGE = {"F-stage1": "F-stage1", "A-stage1": "A-stage1", "F-seq": "F-seq.stage2", "F-rep4": "F-rep4.stage2",
             "F-rep1": "F-rep1.stage2", "F-cons": "F-cons.stage3", "A-seq": "A-seq.stage2"}
CHAIN = {"F-stage1": ["F-stage1"], "A-stage1": ["A-stage1"], "F-seq": ["F-stage1", "F-seq"],
         "F-rep4": ["F-stage1", "F-rep4"], "F-rep1": ["F-stage1", "F-rep1"], "F-cons": ["F-stage1", "F-seq", "F-cons"],
         "A-seq": ["A-stage1", "A-seq"]}
START_OF = {"F-seq": "F-stage1", "F-rep4": "F-stage1", "F-rep1": "F-stage1", "Z": "F-stage1", "F-cons": "F-seq",
            "A-seq": "A-stage1"}
SEGMENT = {"F-stage1": "2", "Z": "2", "F-seq": "3", "F-rep4": "4", "F-rep1": "5", "F-cons": "6", "A-stage1": "7",
           "A-seq": "7"}
PARTS = {"F-stage1": [("stage1", 8)], "A-stage1": [("stage1", 8)], "F-seq.stage2": [("stage2", 8)],
         "A-seq.stage2": [("stage2", 8)], "F-rep4.stage2": [("stage2", 4), ("replay", 4)],
         "F-rep1.stage2": [("stage2", 7), ("replay", 1)], "F-cons.stage3": [("stage3", 8)], "Z": [("stage2", 8)]}
PURPOSE = {"stage1": "e2:stage1:order:<k>", "stage2": "e2:stage2:order:<k>", "replay": "e2:replay:batch1:<k>",
           "stage3": "e2:stage3:order:<k>"}
PART_BATCH = {"stage1": "batch1", "stage2": "batch2", "replay": "batch1", "stage3": "batch1"}
FAMILY = (("F-rep4", "F-seq", "R", 1), ("F-rep1", "F-seq", "R", 1), ("A-seq", "F-seq", "R", 1),
          ("F-cons", "F-seq", "Acq2", 2))
CI95 = (2.5, 97.5)
CI_PRIMARY = (0.625, 99.375)
DAMAGE_METRICS = ("D1-diff", "D1-all", "D1-same", "D2", "D2c")
D1_METRICS = ("D1-all", "D1-diff", "D1-same", "D1-books", "D1-c4", "D1-fineweb", "D1-wikitext")
COST_KEYS = ("steps", "sentences", "new_sentences", "replay_sentences", "stage3_sentences",
             "gpu_seconds_train_and_checks", "gpu_seconds_evaluation", "gpu_seconds_save", "gpu_seconds_reload")


# ----------------------------------------------------------------------------------------------- generic compare

def tree(C, where, mine, rec):
    """Compare my value (dict / list / Fraction / float / other) with the recorded one, recursively, over my keys."""
    if isinstance(mine, dict):
        if not isinstance(rec, dict):
            C.ok(where, False, "recorded %r is not an object" % (L._short(rec),))
            return
        for k, v in mine.items():
            if k not in rec:
                C.miss("%s.%s" % (where, k))
                continue
            tree(C, "%s.%s" % (where, k), v, rec[k])
    elif isinstance(mine, (list, tuple)) and not (mine and all(isinstance(x, (str, int)) and not isinstance(x, bool)
                                                              for x in mine) and isinstance(rec, list)
                                                  and all(isinstance(x, (str, int)) for x in rec)):
        if not isinstance(rec, list) or len(rec) != len(mine):
            C.ok(where, False, "list of %d vs recorded %r" % (len(mine), L._short(rec)))
            return
        for i, (a, b) in enumerate(zip(mine, rec)):
            tree(C, "%s[%d]" % (where, i), a, b)
    elif isinstance(mine, Fraction):
        C.exact(where, mine, rec)
    elif isinstance(mine, float):
        C.flt(where, mine, rec)
    else:
        C.eq(where, list(mine) if isinstance(mine, tuple) else mine, rec)


def boot_fact(diff, ids, purpose, ci):
    b = L.fact_boot(diff, ids, purpose, ci)
    return {"purpose": purpose, "point": float(b["point_exact"]), "point_exact": str(b["point_exact"]),
            "units": b["units"], "units_per_stratum": b["units_per_stratum"], "replicates": L.N_BOOT,
            "ci_percentiles": list(ci), "ci_low": b["ci_low"], "ci_high": b["ci_high"]}


def boot_damage(metric, delta, doms_of, purpose, ci):
    if metric in ("D2", "D2c"):
        b = L.item_boot(delta, purpose, ci)
        return {"purpose": purpose, "point": b["point"], "units": b["units"], "replicates": L.N_BOOT,
                "ci_percentiles": list(ci), "ci_low": b["ci_low"], "ci_high": b["ci_high"]}
    b = L.d1_boot(delta, doms_of, L.metric_domains(metric), purpose, ci)
    return {"purpose": purpose, "point": b["point"], "units": b["units"], "domains": b["domains"],
            "replicates": L.N_BOOT, "ci_percentiles": list(ci), "ci_low": b["ci_low"], "ci_high": b["ci_high"]}


def strings(obj):
    """Every string value in a JSON object (recursively)."""
    if isinstance(obj, dict):
        for v in obj.values():
            yield from strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from strings(v)
    elif isinstance(obj, str):
        yield obj


# ----------------------------------------------------------------------------------------------- evaluations

KSEEN = {}


def check_rows(C, where, rows, split="DEV"):
    """Every per-question row: correct, prediction and top2_gap recomputed from its 4 candidate scores. K is the
    scored-token count of the candidates (evaluate.py: the same for the 4 candidates of a question; protocol 2.1:
    the four-way constraint 'same answer token count'); it needs the tokenizer and candidates.json, which the clone does
    not hold, so K is checked for consistency instead: one K per fact over every evaluation of the split (KSEEN)."""
    for i, r in enumerate(rows):
        j = L.judge(r["scores"], r["answer_index"])
        C.eq("%s[%d].correct" % (where, i), j["correct"], r["correct"])
        C.eq("%s[%d].prediction" % (where, i), j["prediction"], r["prediction"])
        if "K" in r:
            KSEEN.setdefault((split, r["fact_id"]), set()).add(r["K"])
        if "top2_gap" in r:
            C.flt("%s[%d].top2_gap" % (where, i), j["top2_gap"], r["top2_gap"])


def d2_rows_check(C, where, rows):
    for i, r in enumerate(rows):
        j = L.judge(r["scores"], r["answer_index"])
        C.eq("%s[%d].correct" % (where, i), j["correct"], r["correct"])
        C.eq("%s[%d].prediction" % (where, i), j["prediction"], r["prediction"])
        if "top2_gap" in r:
            C.flt("%s[%d].top2_gap" % (where, i), j["top2_gap"], r["top2_gap"])


class Split:
    """The facts evaluated in a split (smoke: the reduced set) and the batches restricted to them."""

    def __init__(self, name, qa_rows, split_manifest):
        seen = []
        for r in qa_rows:
            if r["fact_id"] not in seen:
                seen.append(r["fact_id"])
        self.name = name
        self.facts = seen
        s = set(seen)
        self.b = {1: [f for f in split_manifest["batches"]["batch1"] if f in s],
                  2: [f for f in split_manifest["batches"]["batch2"] if f in s]}
        self.unread = [f for f in seen if L.fact_info(f)[0] == "unread"]
        self.learned = [f for f in seen if L.fact_info(f)[0] == "learned"]


def n_summary(sp, units, with_cb=True):
    """The N summary (protocol 9 full evaluation; v1 5): from the per-question rows."""
    sc = L.fact_scores_from_rows(units["qa"])
    allc = L.all_correct_from_rows(units["qa"])
    out = {"acq1": L.mean_over(sc, sp.b[1]), "acq2": L.mean_over(sc, sp.b[2]),
           "acc_learned": L.mean_over(sc, sp.learned), "acc_unread": L.mean_over(sc, sp.unread),
           "all_correct_learned": L.mean_over(allc, sp.learned), "fpr": L.mean_over(allc, sp.unread)}
    for st in ("natural", "random"):
        for e, ids in (("learned", sp.learned), ("unread", sp.unread)):
            out["acc_%s:%s" % (e, st)] = L.mean_over(sc, [f for f in ids if L.fact_info(f)[2] == st])
    if with_cb:
        cb = L.fact_scores_from_rows(units["cb"])
        out["acc_cb"] = L.mean_over(cb, sp.learned)
    nll = [w["nll"] for w in units["d1"]]
    doms = [w["domain"] for w in units["d1"]]
    out["levels"] = {m: L.d1_stat(nll, doms, L.metric_domains(m)) for m in D1_METRICS}
    c = [1 if r["correct"] else 0 for r in units["d2"]]
    out["acc_d2"] = Fraction(sum(c), len(c))
    cc = L.d2c_correct(units["d2"])
    out["acc_c"] = sum(cc) / len(cc)
    return out


def model_summary(sp, units, n_units):
    """A checkpoint's full evaluation summary relative to N on the same split (protocol 9; v1 7.1; v1b 7.1 D2c)."""
    sc = L.fact_scores_from_rows(units["qa"])
    out = {"acq1": L.mean_over(sc, sp.b[1]), "acq2": L.mean_over(sc, sp.b[2]),
           "acc_unread": L.mean_over(sc, sp.unread)}
    if [(w["domain"], w["doc_id"]) for w in units["d1"]] != [(w["domain"], w["doc_id"]) for w in n_units["d1"]]:
        raise ValueError("D1 windows differ from N's")
    d = [a["nll"] - b["nll"] for a, b in zip(units["d1"], n_units["d1"])]
    doms = [w["domain"] for w in units["d1"]]
    dmg = {}
    for m in D1_METRICS:
        v = L.d1_stat(d, doms, L.metric_domains(m))
        dmg[m] = {"dnll": v, "ppl_degradation_pct": 100.0 * (L.math.exp(v) - 1.0)}
    c = [1 if r["correct"] else 0 for r in units["d2"]]
    cn = [1 if r["correct"] else 0 for r in n_units["d2"]]
    acc = Fraction(sum(c), len(c))
    dmg["D2"] = {"acc_d2": float(acc), "damage": sum(b - a for a, b in zip(c, cn)) / len(c)}
    out["damage"] = dmg
    out["acc_d2"] = acc
    cc, ccn = L.d2c_correct(units["d2"]), L.d2c_correct(n_units["d2"])
    out["acc_c"] = sum(cc) / len(cc)
    out["d2c"] = sum(ccn) / len(ccn) - sum(cc) / len(cc)
    return out


def pn_items(AS, summ):
    """PN / T3 (protocol 11.1; ARM_SPACE qualification): ranges inclusive."""
    rng = {"acc_learned": [0.15, 0.35], "acc_learned:natural": [0.1, 0.4], "acc_learned:random": [0.1, 0.4],
           "acc_unread": [0.1, 0.4], "acc_cb": [0.15, 0.35]}
    items = {}
    for k, (lo, hi) in rng.items():
        v = summ[k]
        items[k] = {"value": v, "range": [lo, hi], "inside": Fraction(str(lo)) <= v <= Fraction(str(hi))}
    return items, all(x["inside"] for x in items.values())


# ----------------------------------------------------------------------------------------------- protocol 10

class Data:
    def __init__(self, sp, n_units, rag_units, ends, comparable, draws, cost):
        self.sp, self.n, self.rag, self.ends, self.comparable, self.draws, self.cost = (
            sp, n_units, rag_units, ends, comparable, draws, cost)
        self.sc = {}

    def scores(self, key, seed=None):
        k = (key, seed)
        if k not in self.sc:
            units = self.n if key == "N" else self.rag if key == "RAG" else self.ends[key][seed]
            self.sc[k] = L.fact_scores_from_rows(units["qa"])
        return self.sc[k]

    def seeds(self, key):
        return [s for s in L.SEEDS if s in self.ends.get(key, {})]

    def full(self, key):
        return bool(self.comparable.get(key)) and self.seeds(key) == list(L.SEEDS)

    def avg(self, key):
        per = [self.scores(key, s) for s in L.SEEDS]
        return {f: sum((p[f] for p in per), Fraction(0)) / 3 for f in per[0]}


def p10(D, split, dev_family=None):
    """Every quantity of protocol 10 on a split (10.1-10.8), from the per-unit values."""
    sp = D.sp
    b1, b2, unread = sp.b[1], sp.b[2], sp.unread
    out = {}
    nsc = D.scores("N")
    c = L.mean_over(nsc, b1)
    vals = {"N": {"acq1": c, "acq2": L.mean_over(nsc, b2), "acc_unread": L.mean_over(nsc, unread)}}
    if D.rag is not None:
        rs = D.scores("RAG")
        vals["RAG"] = {"acq1": L.mean_over(rs, b1), "acq2": L.mean_over(rs, b2), "acc_unread": L.mean_over(rs, unread)}
    for key in STAGE1 + ARMS:
        seeds = D.seeds(key)
        if not seeds:
            vals[key] = {"seeds": {}, "avg": None, "status": "NOT_REACHED" if key in ARMS else "NOT_PRODUCED"}
            continue
        per = {}
        for s in seeds:
            x = D.scores(key, s)
            per[str(s)] = {"acq1": L.mean_over(x, b1), "acq2": L.mean_over(x, b2), "acc_unread": L.mean_over(x, unread)}
        avg = None
        if D.full(key):
            x = D.avg(key)
            avg = {"acq1": L.mean_over(x, b1), "acq2": L.mean_over(x, b2), "acc_unread": L.mean_over(x, unread)}
        vals[key] = {"seeds": per, "avg": avg, "comparable": bool(D.comparable.get(key))}

    def rho(end, base):
        if end is None or base is None:
            return None
        den = base - c
        if den <= 0:
            return {"value": "UNDEFINED", "denominator": den}
        v = (end - c) / den
        return {"value": v, "float": float(v), "denominator": den}

    for key in ARMS:
        base = "A-stage1" if key == "A-seq" else "F-stage1"
        x = vals[key]
        x["R"] = {s: v["acq1"] for s, v in x["seeds"].items()}
        x["rho"] = {s: rho(v["acq1"], vals[base]["seeds"].get(s, {}).get("acq1")) for s, v in x["seeds"].items()}
        if x["avg"] is not None and vals[base]["avg"] is not None:
            x["R_avg"], x["rho_avg"] = x["avg"]["acq1"], rho(x["avg"]["acq1"], vals[base]["avg"]["acq1"])
        else:
            x["R_avg"], x["rho_avg"] = None, None
    out["values"] = vals
    match = {}
    for x in ("F-rep4", "F-rep1", "A-seq"):
        if vals[x]["avg"] is None or vals["F-seq"]["avg"] is None:
            match[x] = {"status": "NOT_REACHED"}
            continue
        d = vals[x]["avg"]["acq2"] - vals["F-seq"]["avg"]["acq2"]
        match[x] = {"acq2_x": vals[x]["avg"]["acq2"], "acq2_fseq": vals["F-seq"]["avg"]["acq2"], "difference": d,
                    "tolerance": Fraction(1, 20), "matched": abs(d) <= Fraction(1, 20)}
    out["matching"] = match
    fam = []
    for x, y, metric, batch in FAMILY:
        ids, key = sp.b[batch], "acq%d" % batch
        item = {"X": x, "Y": y, "metric": metric, "batch": batch, "units": len(ids)}
        if not (D.full(x) and D.full(y)):
            item.update(status="NOT_REACHED", word=None)
            if split == "TEST":
                hit = [z for z in dev_family if (z["X"], z["Y"], z["metric"]) == (x, y, metric)]
                item.update(test_values="NOT_PRODUCED", dev_values=hit[0]["dev_values"] if len(hit) == 1 else "?")
            else:
                item["dev_values"] = {side: {s: v[key] for s, v in vals[side]["seeds"].items()} for side in (x, y)}
            fam.append(item)
            continue
        deltas = {str(s): vals[x]["seeds"][str(s)][key] - vals[y]["seeds"][str(s)][key] for s in L.SEEDS}
        ax, ay = D.avg(x), D.avg(y)
        b = boot_fact({f: ax[f] - ay[f] for f in ids}, ids, "%s-%s:%s:%s:avg" % (x, y, split, metric), CI_PRIMARY)
        item.update(delta_avg=vals[x]["avg"][key] - vals[y]["avg"][key], bootstrap=b, delta_seeds=deltas)
        if x in match and not match[x]["matched"]:
            item.update(status="MATCH_FAILED", word=None)
        else:
            lo, hi, m = b["ci_low"], b["ci_high"], Fraction(1, 20)
            ds = list(deltas.values())
            if lo > 0 and all(d > 0 for d in ds):
                w = "superior"
            elif lo > -0.05 and all(d > -m for d in ds):
                w = "non-inferior"
            elif hi < -0.05 and all(d < -m for d in ds):
                w = "inferior"
            else:
                w = "inconclusive"
            item.update(status="COMPARED", word=w)
        fam.append(item)
    out["comparisons"] = fam
    fc = {"sentence": "F-cons 的终点由「Acq1 ≥ 0.80 即停」的规则决定，它的 R 高于 F-seq 不作为机制有效的证据；"
                      "F-cons 的信息在 Acq2 的保持与代价。", "R": vals["F-cons"].get("R", {}),
          "R_avg": vals["F-cons"].get("R_avg")}
    if D.full("F-cons") and D.full("F-seq"):
        ax, ay = D.avg("F-cons"), D.avg("F-seq")
        fc["status"] = "COMPARED"
        fc["difference_avg"] = boot_fact({f: ax[f] - ay[f] for f in b1}, b1, "F-cons-F-seq:%s:R:avg" % split, CI95)
        fc["difference_seeds"] = {str(s): vals["F-cons"]["R"][str(s)] - vals["F-seq"]["R"][str(s)] for s in L.SEEDS}
    else:
        fc["status"] = "NOT_REACHED"
    out["f_cons_r"] = fc

    def fact_diff(x, yname, batch, ysc):
        ids = sp.b[batch]
        o = {"seeds": {}}
        for s in D.seeds(x):
            xs = D.scores(x, s)
            o["seeds"][str(s)] = boot_fact({f: xs[f] - ysc[f] for f in ids}, ids,
                                           "%s-%s:%s:Acq%d:%d" % (x, yname, split, batch, s), CI95)
        if D.full(x):
            ax = D.avg(x)
            o["avg"] = boot_fact({f: ax[f] - ysc[f] for f in ids}, ids, "%s-%s:%s:Acq%d:avg" % (x, yname, split, batch),
                                 CI95)
        else:
            o["avg"] = None
        return o

    keys = ["F-stage1"] + (["A-stage1"] if D.comparable.get("A-seq") else [])
    out["interference"] = {k: fact_diff(k, "N", 2, nsc) for k in keys}
    rc = {"sentence": "RAG 不改参数，损伤为 0，本实验不主张任何参数学习做法优于 RAG。", "arms": {}}
    for x in ARMS:
        if not D.seeds(x):
            rc["arms"][x] = {"status": "NOT_REACHED"}
        else:
            rc["arms"][x] = {str(b): fact_diff(x, "RAG", b, D.scores("RAG")) for b in (1, 2)}
    out["rag_comparison"] = rc
    groups = {}
    for s in D.seeds("F-rep1"):
        d = D.draws[s]
        xs = D.scores("F-rep1", s)
        g = {"never": [f for f in b1 if d[f] == 0], "at_least_once": [f for f in b1 if d[f] >= 1]}
        for k in sorted({d[f] for f in b1} | {0, 1, 2}):
            g["count_%d" % k] = [f for f in b1 if d[f] == k]
        groups[str(s)] = {k: ({"facts": len(v), "acq1": L.mean_over(xs, v)} if v else {"facts": 0, "acq1": "EMPTY"})
                          for k, v in g.items()}
    out["f_rep1_groups"] = groups
    doms = [w["domain"] for w in D.n["d1"]]

    def units_of(ev, metric):
        if metric.startswith("D1"):
            return [w["nll"] for w in ev["d1"]]
        if metric == "D2":
            return [1 if r["correct"] else 0 for r in ev["d2"]]
        return L.d2c_correct(ev["d2"])

    def delta(ex, ey, metric):
        ux, uy = units_of(ex, metric), units_of(ey, metric)
        if metric.startswith("D1"):
            return [a - b for a, b in zip(ux, uy)]
        return [b - a for a, b in zip(ux, uy)]

    def damage_compare(x, y_evs, yname):
        o = {}
        for metric in DAMAGE_METRICS:
            per, dl = {}, {}
            for s in D.seeds(x):
                ey = y_evs.get(s, y_evs.get(None))
                if ey is None:
                    continue
                dl[s] = delta(D.ends[x][s], ey, metric)
                per[str(s)] = boot_damage(metric, dl[s], doms, "%s-%s:%s:%s:%d" % (x, yname, split, metric, s), CI95)
            avg = None
            if D.full(x) and all(s in dl for s in L.SEEDS):
                mean = [sum(v) / 3 for v in zip(*[dl[s] for s in L.SEEDS])]
                avg = boot_damage(metric, mean, doms, "%s-%s:%s:%s:avg" % (x, yname, split, metric), CI95)
            o[metric] = {"avg": avg, "seeds": per}
        return o

    sec = {"vs_N": {}, "vs_F-seq": {}, "stage1_vs_N": {}}
    for x in ARMS:
        if not D.seeds(x):
            sec["vs_N"][x] = {"status": "NOT_REACHED"}
            sec["vs_F-seq"][x] = {"status": "NOT_REACHED"}
            continue
        sec["vs_N"][x] = damage_compare(x, {None: D.n}, "N")
        if x != "F-seq" and D.seeds("F-seq"):
            sec["vs_F-seq"][x] = damage_compare(x, D.ends["F-seq"], "F-seq")
    for k in STAGE1:
        if D.seeds(k):
            sec["stage1_vs_N"][k] = damage_compare(k, {None: D.n}, "N")
    out["secondary"] = sec
    cost = {}
    for x in ARMS:
        per = D.cost.get(x, {})
        mean = None
        if per and all(str(s) in per for s in L.SEEDS):
            mean = {k: float(sum(per[str(s)][k] for s in L.SEEDS) / 3) for k in COST_KEYS}
        cost[x] = {"seeds": per, "mean": mean}
    out["cost"] = cost
    w = {}
    for r in D.n["d1"]:
        w[r["domain"]] = w.get(r["domain"], 0) + 1
    out["d1_windows"] = w
    return out


# ----------------------------------------------------------------------------------------------- one drill

class Drill:
    def __init__(self, name, expected, AS, SPLIT):
        self.name, self.expected, self.AS, self.SPLIT = name, expected, AS, SPLIT
        self.C = L.Cmp("drill %s" % name)
        self.not_produced = []
        self.not_run = []
        self.notes = []

    def p(self, path):
        return self.root / path

    def j(self, rel):
        return L.load(self.root / rel)

    # ---------------------------------------------------------------- G
    def clone(self):
        C = self.C
        print("\n== %s: G. fresh clone of the bundle (only the pushed branch %s)" % (self.name, L.BRANCH))
        self.root = L.fresh_clone(self.name)
        f = L.clone_facts(self.root)
        print("  clone %s: HEAD %s ; refs %s ; commits %d ; git status --porcelain: %r" % (
            self.root, f["head"], f["refs"], f["commits"], f["status"]))
        C.group("G clone")
        _, heads = L.sh(["git", "bundle", "list-heads", str(L.BUNDLES[self.name])], show=False)
        C.eq("bundle head == clone HEAD", heads.split()[0], f["head"])
        C.eq("working tree clean", f["status"], "")
        C.eq("refs", sorted(f["refs"]), ["refs/heads/metrix-e2", "refs/remotes/origin/HEAD",
                                         "refs/remotes/origin/metrix-e2"] if "refs/remotes/origin/HEAD" in f["refs"]
             else ["refs/heads/metrix-e2", "refs/remotes/origin/metrix-e2"])
        for fn in ("METRIX_E2B_PROTOCOL.md", "ARM_SPACE.json", "DATA_MANIFEST.json", "SPLIT_MANIFEST.json",
                   "DAMAGE_MANIFEST.json"):
            mine = L.sha256_bytes(L.git_show("%s:metrix/e2b/%s" % (L.FREEZE, fn)))
            got = L.sha256_file(self.p("metrix/e2b/" + fn)) if self.p("metrix/e2b/" + fn).exists() else None
            C.eq("frozen file %s == freeze commit bytes" % fn, mine, got)
        lab = self.p("metrix/e2b/LABEL.txt").read_text(encoding="utf-8")
        print("  LABEL.txt: %s" % " / ".join(lab.strip().splitlines()))
        self.head = f["head"]
        self.files = set(L.tracked_files(self.root))
        self.history = L.all_history_paths(self.root)

    # ---------------------------------------------------------------- A1
    def presence(self):
        C = self.C
        print("\n== %s: A1. ARM_SPACE.json reported_values (freeze commit): every file and field" % self.name)
        C.group("A1 presence")
        rv = self.AS["reported_values"]
        for i, item in enumerate(rv):
            print("  [%d] %s | field: %s" % (i, item["file"], item["field"]))
        sel = self.j("metrix/e2b/results/selection_freeze_record.json")
        self.sel = sel
        stop = sel["early_stop"]["stop"]
        self.stop = stop
        R = "metrix/e2b/results/"

        def need(rel, fields):
            if rel not in self.files:
                C.miss(rel, "file not committed")
                return None
            d = self.j(rel)
            for fl in fields:
                if fl not in d:
                    C.miss("%s: %s" % (rel, fl))
                else:
                    C.ok("%s: %s present" % (rel, fl), True)
            return d

        need("metrix/e2b/gpu_trial/trial_record.json", ["parts", "device", "equality", "decision"])
        need("metrix/e2b/gpu_trial/gpu_clock.json", [])
        need(R + "step1_record.json", ["files", "batches", "leakage", "d1_dev", "device"])
        need(R + "preflight_record.json", ["preflight"])
        need(R + "n_dev_record.json", ["summary", "units", "pn"])
        need(R + "rag_dev_record.json", ["summary", "retrieval", "units"])
        runs = sorted(sel["runs"])
        for rn in runs:
            d = need(R + "runs/%s.json" % rn, ["start", "checks", "stop", "evaluation", "cost", "draws", "z"])
        need(R + "selection_freeze_record.json", ["statuses", "not_run", "equality", "early_stop", "dev_values",
                                                  "test_checkpoints"])
        need(R + "gpu_clock.json", [])
        need(R + "device_ledger.json", [])
        exp_records = sorted(f for f in self.files if f.startswith(R + "experiment_record_"))
        print("  experiment records committed: %s" % exp_records)
        test_files = [R + "st10_record.json", R + "test_evaluation_result.json"]
        if stop is None:
            need(R + "st10_record.json", ["files", "v1b_regeneration", "counts", "exclusions", "d1_test", "test_load"])
            need(R + "test_evaluation_result.json", ["summaries", "units", "rag", "d1_windows", "values", "comparisons",
                                                     "matching", "f_cons_r", "secondary", "cost", "interference",
                                                     "f_rep1_groups", "rag_comparison", "qualification", "final"])
            C.ok("test_details/ committed", any(f.startswith(R + "test_details/") for f in self.files))
            C.eq("experiment records: steps1-9 and steps10-12", [("steps1-9" in f, "steps10-12" in f)
                                                                 for f in exp_records], [(True, False), (False, True)])
        else:
            trig = sel["early_stop"]["trigger"]
            why = "stop %s in segment 2 (step 4; trigger %s %s)" % (stop, trig["run"], trig["reason"])
            # segments 3-7 (steps 5-8a): not executed; their run records must be absent
            seg_runs = {"3": ["F-seq"], "4": ["F-rep4"], "5": ["F-rep1"], "6": ["F-cons"], "7": ["A-stage1", "A-seq"]}
            for seg, arms in seg_runs.items():
                rels = ["%sruns/%s-%d.json" % (R, a, sd) for a in arms for sd in L.SEEDS]
                C.ok("segment %s: no run record (%s)" % (seg, ", ".join(rels)), not any(x in self.files for x in rels))
                self.not_produced.append({"item": "segment %s (%s)" % (seg, ", ".join(arms)), "records": rels,
                                          "reason": why + ": segment not executed (protocol 11.2 ST23: F 的其余种子与段 "
                                                          "3-7 不运行)"})
            # TEST steps 10-12: not executed; their files must be absent
            steps = {"10": [R + "st10_record.json", "metrix/e2b/audit/st10_test_counts.json"],
                     "11": [R + "test_evaluation_result.json", R + "test_details/"],
                     "12": [R + "experiment_record_steps10-12_*.json"]}
            for stp, rels in steps.items():
                for rel in rels:
                    present = any(f == rel or (rel.endswith("/") and f.startswith(rel)) or
                                  ("*" in rel and f.startswith(rel.split("*")[0])) for f in self.files)
                    C.ok("step %s: %s absent" % (stp, rel), not present)
                self.not_produced.append({"item": "step %s" % stp, "records": rels,
                                          "reason": why + ": TEST step not executed (protocol 11.2 ST23: TEST 不生成、"
                                                          "不评测)"})
            C.eq("experiment records: only steps1-9", [("steps1-9" in f) for f in exp_records], [True])
        print("  [10] metrix/e2b/audit/termination_check.*: this drill check is the termination check; its result is "
              "written to metrix/e2b/audit/da_e2b_impl_r2_[sens_r1_]drill_%s.json (not a record of the clone)" % self.name)
        print("  NOT_PRODUCED: %d" % len(self.not_produced))
        for x in self.not_produced:
            print("    NOT_PRODUCED %s" % json.dumps(x, ensure_ascii=False))
        self.exp_records = exp_records

    # ---------------------------------------------------------------- A2a trial
    def trial(self):
        C = self.C
        print("\n== %s: A2a. GPU trial (segment T): parts, check schedule, streams (seed 909), E1, E2, Z" % self.name)
        C.group("A2a GPU trial")
        t = self.j("metrix/e2b/gpu_trial/trial_record.json")
        C.eq("seed", t["seed"], 909)
        e1 = t["equality"]["E1"]
        C.eq("E1 holds == (with == without)", e1["holds"], e1["with_checks"] == e1["without_checks"])
        C.ok("E1 holds", e1["holds"])
        for i, e in enumerate(t["equality"]["E2"]):
            C.eq("E2[%d] holds == (saved == reloaded)" % i, e["holds"], e["saved"] == e["reloaded"])
        C.eq("E1 with_checks == trial-F-stage1 checkpoint", e1["with_checks"],
             t["checkpoints"]["trial-F-stage1"]["state_sha256"])
        parts = {}
        for pt in t["parts"]:
            parts.setdefault((pt["arm"], pt["part"]), []).append(pt["step"])
        seven = ["trial-F-stage1", "trial-F-seq", "trial-F-rep4", "trial-F-rep1", "trial-F-cons", "trial-A-stage1",
                 "trial-A-seq"]
        for a in seven:
            C.eq("parts %s coarse check steps" % a, sorted(parts.get((a, "coarse check"), [])), [6, 12])
            C.eq("parts %s per-step check steps" % a, sorted(parts.get((a, "per-step check"), [])), [7, 8, 9, 10, 11])
            C.eq("parts %s training steps" % a, sorted(parts.get((a, "training step"), [])), list(range(1, 13)))
        C.eq("parts trial-Z coarse check steps", sorted(parts.get(("trial-Z", "coarse check"), [])), [6, 12])
        C.eq("parts trial-Z per-step checks", parts.get(("trial-Z", "per-step check"), []), [])
        C.eq("parts trial-F-stage1-E1 checks", [k for k in parts if k[0] == "trial-F-stage1-E1" and "check" in k[1]],
             [])
        for a in ("trial-F-stage1", "trial-F-seq", "trial-A-stage1"):
            C.eq("parts %s forced save + full DEV evaluation at 12" % a,
                 (parts.get((a, "forced save")), parts.get((a, "full DEV evaluation"))), ([12], [12]))
        C.ok("RAG DEV evaluation part", ("RAG", "RAG DEV evaluation") in parts)
        C.ok("TEST-code-path evaluation part", ("trial-F-seq", "TEST-code-path evaluation") in parts)
        sp = self.dev
        for rn, r in t["runs"].items():
            stage = r["stage"]
            st_parts = PARTS[stage]
            streams = [L.stream_rows(909, PURPOSE[pn], 120, m, r["steps_run"]) for pn, m in st_parts]
            okrows = all(lg["rows"] == [[PART_BATCH[pn], x] for (pn, _), sm in zip(st_parts, streams) for x in sm[i]]
                         for i, lg in enumerate(r["log"]))
            C.ok("%s log rows == stream (seed 909)" % rn, okrows and len(r["log"]) == 12)
            if rn == "trial-F-stage1-E1":
                C.eq("%s checks" % rn, r["checks"], [])
                continue
            if rn == "trial-Z":
                exp = [(6, "coarse"), (12, "coarse")]
            else:
                exp = [(6, "coarse")] + [(q, "fine") for q in range(7, 12)] + [(12, "coarse")]
            C.eq("%s check events" % rn, [(c["step"], c["check_kind"]) for c in r["checks"]], exp)
            tb = L.TARGET[L.STAGE_NUMBER[stage]][1] if stage != "Z" else None
            for c in r["checks"]:
                want = ["batch1", "batch2"] if c["check_kind"] == "coarse" else [tb]
                C.eq("%s step %d batches" % (rn, c["step"]), c["batches"], want)
                for b in want:
                    ids = sp.b[int(b[-1])]
                    C.eq("%s step %d Scores of %s (facts)" % (rn, c["step"], b), sorted(f for f in c["scores"]
                                                                                       if f in ids), sorted(ids))
                    C.exact("%s step %d acq%s = mean Score" % (rn, c["step"], b[-1]),
                            L.mean_over(c["scores"], ids), c["acq%s" % b[-1]])
                C.eq("%s step %d Score count" % (rn, c["step"]), len(c["scores"]), sum(len(sp.b[int(b[-1])])
                                                                                      for b in want))
        z = t["equality"]["Z"]
        ref = [c for c in t["runs"]["trial-F-stage1"]["checks"] if c["step"] == 12][0]
        for c in t["runs"]["trial-Z"]["checks"]:
            C.eq("trial-Z step %d Scores == trial-F-stage1 step-12 coarse check Scores" % c["step"], c["scores"],
                 ref["scores"])
            zc = c["z_compare"]
            C.eq("trial-Z step %d z_compare totals" % c["step"], (zc["questions"], zc["unequal"]),
                 (sum(g["questions"] for g in zc["groups"].values()),
                  sum(g["unequal"] for g in zc["groups"].values())))
            C.eq("trial-Z step %d per-question rows" % c["step"],
                 sum(len(g["per_question"]) for g in zc["groups"].values()), zc["questions"])
        C.eq("trial Z (ii) entries", [(x["step"], x["unequal"]) for x in z["ii"]],
             [(c["step"], c["z_compare"]["unequal"]) for c in t["runs"]["trial-Z"]["checks"]])
        C.eq("trial Z holds", z["holds"], z["i"]["holds"] and all(x["unequal"] == 0 for x in z["ii"]))
        C.eq("trial decision", t["decision"]["result"], "PASS" if (e1["holds"] and z["holds"] and
                                                                  not t["decision"]["problems"]) else "BLOCKED")
        print("  trial: E1 %s, Z %s, decision %s; 7 parts coarse at 6, 12 and per-step at 7-11; Z coarse at 6, 12" % (
            e1["holds"], z["holds"], t["decision"]["result"]))

    # ---------------------------------------------------------------- A2b step 1, preflight
    def step1_preflight(self):
        C = self.C
        print("\n== %s: A2b. step 1 record (batches, files, leakage, D1 DEV) and preflight estimate (protocol 13)"
              % self.name)
        C.group("A2b step1")
        s1 = self.j("metrix/e2b/results/step1_record.json")
        for b in ("batch1", "batch2"):
            lst = self.SPLIT["batches"][b]
            C.eq("%s list == frozen SPLIT_MANIFEST" % b, s1["batches"]["lists"][b], lst)
            C.eq("%s sha256 (canonical JSON)" % b, s1["batches"][b]["sha256"], L.sha256_bytes(
                L.canonical(lst).encode("utf-8")))
            C.eq("%s facts" % b, s1["batches"][b]["facts"], len(lst))
        DM = L.frozen_json("DATA_MANIFEST.json")
        for fn, v in DM["files"].items():
            if "reference_canonical_sha256" in v:
                C.eq("file %s canonical sha256 == DATA_MANIFEST reference" % fn, s1["files"][fn]["canonical_sha256"],
                     v["reference_canonical_sha256"])
        for k, v in s1["leakage"]["checks"].items():
            lim = v["limit"]
            val = v["value"]
            within = all(x <= lim for x in val.values()) if isinstance(val, dict) else val <= lim
            C.eq("leakage %s within_limit" % k, v["within_limit"], within)
            C.ok("leakage %s within limit" % k, within)
        C.eq("leakage result", s1["leakage"]["result"], "PASS")
        C.eq("D1 DEV kept per domain", s1["d1_dev"]["kept"], {d: 100 for d in L.D1_DOMAINS})
        C.eq("D2 DEV items", s1["d2_dev"]["items"], 700)
        C.group("A2b preflight")
        pf = self.j("metrix/e2b/results/preflight_record.json")["preflight"]
        comp = self.AS["compute"]
        for m in ("F", "A"):
            r = pf["runs"][m]
            ps = r["per_step_seconds"]
            C.flt("t_%s = mean of steps 2..20" % m, sum(ps[1:]) / len(ps[1:]), pf["measured_seconds"]["t_%s" % m])
            C.eq("runs %s steps" % m, (r["steps"], len(ps)), (20, 20))
            co = [c for c in r["checks"] if c["check_kind"] == "coarse"]
            fi = [c for c in r["checks"] if c["check_kind"] == "fine"]
            C.eq("runs %s: one coarse and one per-step check after step 20" % m,
                 [(c["step"], c["check_kind"], c["batches"]) for c in r["checks"]],
                 [(20, "coarse", ["batch1", "batch2"]), (20, "fine", ["batch1"])])
            C.flt("t_coarse.%s" % m, co[0]["event_seconds"], pf["t_coarse"][m])
            C.flt("t_fine.%s" % m, fi[0]["event_seconds"], pf["t_fine"][m])
            # protocol 12 (every segment's records: every check's batches, values and Scores) and 14 (per-unit values
            # include the per-fact Scores of every check): the preflight's coarse and per-step checks (round 2: item D7)
            for c in r["checks"]:
                where = "preflight %s step %d %s check" % (m, c["step"], c["check_kind"])
                want = ["batch1", "batch2"] if c["check_kind"] == "coarse" else ["batch1"]
                C.eq("%s: keys (batches scored: %s; values only of those batches)" % (where, "+".join(want)),
                     sorted(["check_kind", "step", "event_seconds", "batches", "scores"] +
                            ["acq%s" % b[-1] for b in want]), sorted(c))
                if "scores" not in c:
                    C.miss(where + ": per-fact Scores", "not recorded (keys %s); its values acq1 %r acq2 %r are not "
                           "recomputable" % (sorted(c), c.get("acq1"), c.get("acq2")))
                    continue
                C.eq("%s: Score facts == facts of %s" % (where, "+".join(want)),
                     sorted(f for b in want for f in self.dev.b[int(b[-1])]), sorted(c["scores"]))
                for b in want:
                    ids = self.dev.b[int(b[-1])]
                    C.exact("%s: acq%s = mean Score" % (where, b[-1]), L.mean_over(c["scores"], ids), c.get("acq%s" % b[-1]))
            if all("scores" in c for c in r["checks"]) and len(co) == 1 and len(fi) == 1:
                b1 = set(self.dev.b[1])
                C.eq("preflight %s step 20: per-step batch-1 Scores == coarse batch-1 Scores (same parameters, same group;"
                     " P1)" % m, fi[0]["scores"], {f: v for f, v in co[0]["scores"].items() if f in b1})
        for k in ("t_coarse", "t_fine"):
            C.flt("%s.max = max(F, A)" % k, max(pf[k]["F"], pf[k]["A"]), pf[k]["max"])
            C.flt("measured_seconds.%s = max" % k, pf[k]["max"], pf["measured_seconds"][k])
        est = pf["estimate"]
        C.eq("estimate counts == frozen upper_counts", est["counts"], comp["upper_counts"])
        ms = pf["measured_seconds"]
        kappa = float(comp["kappa_rag"])
        n = comp["upper_counts"]
        e = (ms["G"] + n["load"] * ms["t_load"] + n["reload"] * ms["t_reload"] + n["save"] * ms["t_save"]
             + n["F"] * ms["t_F"] + n["A"] * ms["t_A"] + n["coarse"] * ms["t_coarse"] + n["fine"] * ms["t_fine"]
             + n["ev"] * ms["t_ev"] + n["rag_dev"] * kappa * ms["t_ev"] + n["test"] * 1.26 * ms["t_ev"]
             + n["rag_test"] * 1.5 * kappa * ms["t_ev"]) / 3600.0
        C.flt("estimate_hours (protocol 13 formula)", e, est["estimate_hours"])
        C.flt("estimate_hours (top level)", e, pf["estimate_hours"])
        C.flt("bound 0.875 x H", 0.875 * comp["constants_seconds"].get("H", 12.0) if False else 0.875 * 12.0,
              est["bound_hours"])
        C.eq("exceeds", est["exceeds"], e > 10.5)
        C.eq("st11", pf["st11"], "within bound" if e <= 10.5 else pf["st11"])
        C.eq("upper_hours_frozen == ARM_SPACE upper_hours", pf["upper_hours_frozen"], comp["upper_hours"])
        print("  recomputed preflight estimate %.6f h (record %.6f h); ST11 bound 10.5 h" % (e, est["estimate_hours"]))

    # ---------------------------------------------------------------- A2c N and RAG
    def n_rag(self):
        C = self.C
        print("\n== %s: A2c. N DEV (PN) and RAG DEV from the per-unit values" % self.name)
        C.group("A2c N DEV")
        n = self.j("metrix/e2b/results/n_dev_record.json")
        u = n["units"]
        check_rows(C, "N.qa", u["qa"])
        check_rows(C, "N.cb", u["cb"])
        d2_rows_check(C, "N.d2", u["d2"])
        tree(C, "N.units.scores", {f: v for f, v in L.fact_scores_from_rows(u["qa"]).items()}, u["scores"])
        tree(C, "N.units.scores_cb", {f: v for f, v in L.fact_scores_from_rows(u["cb"]).items()}, u["scores_cb"])
        sm = n_summary(self.dev, u)
        tree(C, "N.summary", sm, n["summary"])
        items, holds = pn_items(self.AS, sm)
        tree(C, "N.pn.items", items, n["pn"]["items"])
        C.eq("N.pn.holds", n["pn"]["holds"], holds)
        self.n_dev = n
        print("  N DEV: Acq1 %s Acq2 %s learned %s unread %s Acc_CB %s; PN holds %s (record st2: %r)" % (
            sm["acq1"], sm["acq2"], sm["acc_learned"], sm["acc_unread"], sm["acc_cb"], holds, n.get("st2")))
        C.group("A2c RAG DEV")
        r = self.j("metrix/e2b/results/rag_dev_record.json")
        ru = r["units"]
        check_rows(C, "RAG.qa", ru["qa"])
        tree(C, "RAG.units.scores", L.fact_scores_from_rows(ru["qa"]), ru["scores"])
        rs = L.fact_scores_from_rows(ru["qa"])
        sp = self.dev
        msum = {"acq1": L.mean_over(rs, sp.b[1]), "acq2": L.mean_over(rs, sp.b[2]),
                "acc_unread": L.mean_over(rs, sp.unread),
                "facts": {"batch1": len(sp.b[1]), "batch2": len(sp.b[2]), "unread": len(sp.unread)},
                "missing": {"batch1": sum(1 for f in sp.b[1] if f not in rs), "batch2":
                            sum(1 for f in sp.b[2] if f not in rs), "unread": sum(1 for f in sp.unread if f not in rs)}}
        tree(C, "RAG.summary", msum, r["summary"])
        C.eq("RAG retrieval == units.retrieval", r["retrieval"], ru["retrieval"])
        C.eq("RAG retrieval rows follow the qa rows", [(x["fact_id"], x["template_id"]) for x in r["retrieval"]],
             [(x["fact_id"], x["template_id"]) for x in ru["qa"]])
        C.ok("RAG retrieval: 4 distinct library indices in 0..239 per question",
             all(len(set(x["library"])) == 4 and all(0 <= i < 240 for i in x["library"]) for x in r["retrieval"]))
        C.eq("RAG rule", r["rule"], {"library": "train_F.jsonl (240 rows)", "top_k": 4, "words": "[0-9a-z]+"})
        C.eq("RAG state == N state", r["state_sha256"], n["state_sha256"])
        self.rag_dev = r
        print("  RAG DEV: Acq1 %s Acq2 %s unread %s" % (msum["acq1"], msum["acq2"], msum["acc_unread"]))
        self.rag_retrieval(r)

    def rag_retrieval(self, r):
        """Protocol 8 RAG: library = the 240 train_F.jsonl sentences (index = row); words(x) = the set of maximal
        [0-9a-z]+ runs of x.lower(); score = |words(q) & words(d)|; top 4 by score desc, index asc. Recomputed from the
        drill's own generated data files (<work>/data of the drill run, outside the repository; non-TEST), after their
        sha256 is checked against the frozen DATA_MANIFEST references."""
        C = self.C
        C.group("A2c RAG retrieval (protocol 8)")
        data = L.work("drills") / self.name / "data"
        DM = L.frozen_json("DATA_MANIFEST.json")
        print("  RAG retrieval recomputed from %s (the drill's <work>/data; listed %s)" % (
            data, sorted(x.name for x in data.iterdir())))
        for fn in ("train_F.jsonl", "dev_qa.jsonl"):
            C.eq("%s sha256 == DATA_MANIFEST reference" % fn, L.sha256_file(data / fn),
                 DM["files"][fn]["reference_canonical_sha256"])
        lib = [json.loads(x) for x in (data / "train_F.jsonl").read_text(encoding="utf-8").splitlines()]
        dev = [json.loads(x) for x in (data / "dev_qa.jsonl").read_text(encoding="utf-8").splitlines()]
        C.eq("library 240 sentences, DEV 640 questions", (len(lib), len(dev)), (240, 640))

        def words(x):
            return set(L.re.findall(r"[0-9a-z]+", x.lower()))
        lw = [words(d["text"]) for d in lib]

        def top(q):
            w = words(q)
            sc = [len(w & d) for d in lw]
            order = sorted(range(len(lib)), key=lambda i: (-sc[i], i))
            return order, sc
        qtext = {(q["fact_id"], q["template_id"]): q["question"] for q in dev}
        for i, x in enumerate(r["retrieval"]):
            order, _ = top(qtext[(x["fact_id"], x["template_id"])])
            C.eq("retrieval[%d] %s %s library" % (i, x["fact_id"], x["template_id"]), order[:4], x["library"])
        own_row = {d["fact_id"]: i for i, d in enumerate(lib)}
        first = in4 = ties = learned = 0
        for q in dev:
            order, sc = top(q["question"])
            if sc[order[3]] == sc[order[4]]:
                ties += 1
            if q["fact_id"] in own_row:
                learned += 1
                first += order[0] == own_row[q["fact_id"]]
                in4 += own_row[q["fact_id"]] in order[:4]
        print("  full DEV (protocol 8 authoring self-check): learned questions %d, own sentence ranked 1st %d, in the "
              "top 4 %d ; questions with a tie at the 4th place %d of %d" % (learned, first, in4, ties, len(dev)))
        C.eq("protocol 8 authoring numbers (480 learned: 480 first, 480 in top 4; 618 of 640 tie at 4th)",
             (learned, first, in4, ties, len(dev)), (480, 480, 480, 618, 640))

    # ---------------------------------------------------------------- A2d runs
    def runs(self):
        C = self.C
        print("\n== %s: A2d. every run record (start, checks, schedule, stop, evaluation, cost, draws, Z)" % self.name)
        sel = self.sel
        T = L.thresholds(self.AS)
        stages = self.AS["stages"]
        self.rec = {}
        for rn in sel["runs"]:
            self.rec[rn] = self.j("metrix/e2b/results/runs/%s.json" % rn)
        sp = self.dev
        n_units = self.n_dev["units"]
        order = sorted(self.rec, key=lambda x: (["F-stage1", "Z", "F-seq", "F-rep4", "F-rep1", "F-cons", "A-stage1",
                                                  "A-seq"].index(x.rsplit("-", 1)[0]), int(x.rsplit("-", 1)[1])))
        self.replays = {}
        for rn in order:
            r = self.rec[rn]
            arm, seed = rn.rsplit("-", 1)
            seed = int(seed)
            C.group("run %s" % rn)
            before = C.totals()
            C.eq("run/arm/seed", (r["run"], r["arm"], r["seed"]), (rn, arm, seed))
            if arm == "Z":
                self.z_run(rn, r, seed)
                c, m, s = C.totals()
                print("  %-14s compared %4d, mismatches %d" % (rn, c - before[0], m - before[1]))
                continue
            stage = KEY_STAGE[arm]
            num = L.STAGE_NUMBER[stage]
            tname, tb = L.TARGET[num]
            ob = L.OTHER[tb]
            C.eq("stage", r["stage"], stage)
            C.eq("s_max == frozen", r["s_max"], stages[stage]["S_max"])
            C.eq("stop.s_max == frozen", r["stop"]["s_max"], stages[stage]["S_max"])
            C.eq("parts == frozen per_step", [tuple(x) for x in r["parts"]], PARTS[stage])
            meth = stages[stage]["method"]
            C.flt("learning_rate == frozen config", r["learning_rate"], self.AS["configs"][meth]["learning_rate"])
            C.eq("warmup_steps", r["warmup_steps"], 30)
            # start and a0
            st = r["start"]
            if num == 1:
                a0 = L.designed(self.name, stage, seed, 0)[0]
                C.exact("a0 = designed value at q = 0 (E2B-I1)", a0, st["a0"])
                C.eq("a0_source.read", st["a0_source"].get("read"), "designed")
                C.exact("a0_source.acq1_N = N DEV Acq1", n_summary(sp, n_units)["acq1"], st["a0_source"]["acq1_N"])
                C.eq("start.state_sha256 == N state", st["state_sha256"], self.n_dev["state_sha256"])
            else:
                srun = "%s-%d" % (START_OF[arm], seed)
                sr = self.rec.get(srun)
                if sr is None:
                    C.ok("start run %s exists" % srun, False)
                    continue
                end_check_vals = {c["batches"][0]: c for c in sr["checks"] if c["step"] == sr["stop"]["stop_step"]
                                  and c["check_kind"] in ("fine", "other")}
                a0 = L.fr(end_check_vals[tb]["acq%s" % tb[-1]])
                C.exact("a0 = %s of the end-point check of %s" % (tname, srun), a0, st["a0"])
                C.eq("a0_source.check_step", st["a0_source"]["check_step"], sr["stop"]["s_star"])
                C.eq("a0_source.target", st["a0_source"]["target"], tname)
                C.eq("start.state_sha256 == %s end (E3)" % srun, st["state_sha256"], sr["end"]["state_sha256"])
                C.eq("E2 holds == (saved == reloaded)", st["equality"]["E2"]["holds"],
                     st["equality"]["E2"]["saved"] == st["equality"]["E2"]["reloaded"])
                C.eq("E2 saved == start end", st["equality"]["E2"]["saved"], sr["end"]["state_sha256"])
                C.eq("E3 holds", st["equality"]["E3"]["holds"],
                     st["equality"]["E3"]["start"] == st["equality"]["E3"]["expected"] == sr["end"]["state_sha256"])
            # log: streams, lr, anchors
            steps = r["stop"]["steps_run"]
            streams = [L.stream_rows(seed, PURPOSE[pn], 120, m, steps) for pn, m in PARTS[stage]]
            C.eq("log steps", [lg["step"] for lg in r["log"]], list(range(1, steps + 1)))
            C.ok("log rows == stream (protocol 5.3)", all(
                lg["rows"] == [[PART_BATCH[pn], x] for (pn, _), sm in zip(PARTS[stage], streams) for x in sm[i]]
                for i, lg in enumerate(r["log"])))
            peak = self.AS["configs"][meth]["learning_rate"]
            C.ok("log lr = peak * min(s, 30) / 30", all(abs(lg["lr"] - peak * min(lg["step"], 30) / 30) <= 1e-18
                                                        for lg in r["log"]))
            if meth == "A":
                C.ok("log anchor_docs = (4 s + i) mod 512", all(lg["anchor_docs"] == [(4 * lg["step"] + i) % 512
                                                                                     for i in range(4)]
                                                               for lg in r["log"]))
            # checks: design, measured, groups
            byq = {}
            for c in r["checks"]:
                byq.setdefault((c["step"], c["check_kind"]), c)
                want = {"coarse": ["batch1", "batch2"], "fine": [tb], "other": [ob]}[c["check_kind"]]
                C.eq("check %d %s batches" % (c["step"], c["check_kind"]), c["batches"], want)
                d1v, d2v = L.designed(self.name, stage, seed, c["step"])
                for b in ("batch1", "batch2"):
                    k = "acq%s" % b[-1]
                    if b in want:
                        ids = sp.b[int(b[-1])]
                        C.exact("check %d %s %s designed" % (c["step"], c["check_kind"], k), d1v if b == "batch1"
                                else d2v, c.get(k))
                        C.eq("check %d %s Score facts of %s" % (c["step"], c["check_kind"], b),
                             sorted(f for f in c["scores"] if f in ids), sorted(ids))
                        C.exact("check %d %s %s_measured = mean Score" % (c["step"], c["check_kind"], k),
                                L.mean_over(c["scores"], ids), c.get(k + "_measured"))
                    else:
                        C.ok("check %d %s: no %s value" % (c["step"], c["check_kind"], k), k not in c and
                             k + "_measured" not in c)
                C.eq("check %d %s Score count" % (c["step"], c["check_kind"]), len(c["scores"]),
                     sum(len(sp.b[int(b[-1])]) for b in want))
            target_key = "acq%s" % tb[-1]

            def value_at(q, kind):
                return L.fr(byq[(q, kind)][target_key])
            try:
                rp = L.replay(a0, value_at, stages[stage]["S_max"], T[num])
            except KeyError as e:
                C.ok("replay: the record has the check %s" % (e,), False)
                continue
            self.replays[rn] = rp
            C.eq("check events == replay", [(c["step"], c["check_kind"]) for c in r["checks"]], rp["events"])
            for c in r["checks"]:
                if c["check_kind"] == "other":
                    continue
                if c["check_kind"] == "coarse":
                    exp = rp["switch_step"] if rp["switch_step"] is not None and c["step"] >= rp["switch_step"] else None
                else:
                    exp = rp["switch_step"]
                C.eq("check %d switch_step_after" % c["step"], c.get("switch_step_after"), exp)
            so = r["stop"]
            for k in ("outcome", "status", "reason", "s_star", "stop_step", "switch_step"):
                C.eq("stop.%s" % k, so[k], rp[k])
            C.eq("stop.steps_run", so["steps_run"], rp["stop_step"])
            C.eq("stop.target / target_batch / threshold / stop_level", (so["target"], so["target_batch"],
                                                                         L.fr(so["threshold"]), L.fr(so["stop_level"])),
                 (tname, tb, T[num], L.STOP))
            if rp["outcome"] == "REACHED":
                fine = byq[(rp["s_star"], "fine")]
                oth = byq[(rp["s_star"], "other")]
                av = {tb: L.fr(fine[target_key]), ob: L.fr(oth["acq%s" % ob[-1]])}
                ec = {"acq1": av["batch1"], "acq2": av["batch2"], "check_kind": "end-point",
                      "composed_of": ["fine", "other"], "step": rp["s_star"]}
                C.exact("stop.a_s_star", av[tb], so["a_s_star"])
                C.exact("stop.a_stop", av[tb], so["a_stop"])
            elif rp["outcome"] == "COARSE_JUMP":
                co = byq[(rp["stop_step"], "coarse")]
                ec = {"acq1": L.fr(co["acq1"]), "acq2": L.fr(co["acq2"]), "check_kind": "coarse",
                      "composed_of": ["coarse"], "step": rp["stop_step"]}
                C.eq("stop.a_s_star", so["a_s_star"], None)
                C.exact("stop.a_stop", L.fr(co[target_key]), so["a_stop"])
            else:
                ec = None
            tree(C, "stop.end_check", ec, so["end_check"])
            # end checkpoint and evaluation
            has_end = rp["outcome"] in ("REACHED", "COARSE_JUMP") and rp["stop_step"] > 0
            C.eq("end checkpoint present", r["end"] is not None, has_end)
            if has_end:
                C.eq("end.step", r["end"]["step"], rp["stop_step"])
                C.eq("end.name", r["end"]["name"], "%s@%d" % (rn, rp["stop_step"]))
                C.ok("end in checkpoints", any(cp["state_sha256"] == r["end"]["state_sha256"] and cp["step"] ==
                                              rp["stop_step"] for cp in r["checkpoints"]))
                ev = r["evaluation"]
                C.eq("evaluation.step", ev["step"], rp["stop_step"])
                tree(C, "evaluation.check_values", {"acq1": ec["acq1"], "acq2": ec["acq2"]}, ev["check_values"])
                u = ev["units"]
                check_rows(C, "evaluation.qa", u["qa"])
                d2_rows_check(C, "evaluation.d2", u["d2"])
                tree(C, "evaluation.units.scores", L.fact_scores_from_rows(u["qa"]), u["scores"])
                ms = model_summary(sp, u, n_units)
                tree(C, "evaluation.summary", ms, ev["summary"])
                tree(C, "evaluation.full_minus_check_report_only",
                     {"acq1": ms["acq1"] - ec["acq1"], "acq2": ms["acq2"] - ec["acq2"]},
                     ev["full_minus_check_report_only"])
            else:
                C.eq("no evaluation", r.get("evaluation"), None)
            # cost
            cs = r["cost"]
            nparts = dict(PARTS[stage])
            mine = {"steps": steps, "sentences": 8 * steps,
                    "new_sentences": steps * nparts.get("stage2", 0),
                    "replay_sentences": steps * nparts.get("replay", 0),
                    "stage1_sentences": steps * nparts.get("stage1", 0),
                    "stage3_sentences": steps * nparts.get("stage3", 0),
                    "gpu_seconds_checks": float(sum(c["event_seconds"] for c in r["checks"])),
                    "gpu_seconds_evaluation": float(r["timing"]["evaluation"]),
                    "gpu_seconds_save": float(r["timing"]["save"]), "gpu_seconds_reload": float(r["timing"]["reload"]),
                    "gpu_seconds_train_and_checks": float(r["timing"]["wall_seconds_training"] +
                                                          sum(c["event_seconds"] for c in r["checks"]))}
            tree(C, "cost", mine, cs)
            # draws
            if "replay" in nparts:
                b1 = self.SPLIT["batches"]["batch1"]
                cnt = {f: 0 for f in b1}
                for lg in r["log"]:
                    for part, row in lg["rows"][nparts["stage2"]:]:
                        cnt[b1[row]] += 1
                C.eq("draws (counted from the log's replay rows)", cnt, r["draws"])
                if arm == "F-rep1":
                    self.draws[seed] = cnt
            else:
                C.eq("draws (no replay part)", None, r["draws"])
            c, m, s = C.totals()
            print("  %-14s compared %4d, mismatches %d; replay: a0 %s, T %s, events %s, switch %s, %s %s at %s" % (
                rn, c - before[0], m - before[1], st["a0"], T[num], _ev_short(rp["events"]), rp["switch_step"],
                rp["outcome"], rp["reason"] or "", rp["stop_step"]))

    def z_run(self, rn, r, seed):
        C = self.C
        sp = self.dev
        C.eq("Z stage", r["stage"], "Z")
        C.flt("Z learning_rate", r["learning_rate"], 0.0)
        C.eq("Z fixed_checks == frozen", r["fixed_checks"], self.AS["references"]["Z"]["checks"])
        C.eq("Z stop.fixed_checks", r["stop"]["fixed_checks"], [6, 12, 18])
        C.eq("Z steps_run", r["stop"]["steps_run"], 30)
        C.eq("Z check events", [(c["step"], c["check_kind"]) for c in r["checks"]],
             [(6, "coarse"), (12, "coarse"), (18, "coarse")])
        streams = L.stream_rows(seed, PURPOSE["stage2"], 120, 8, 30)
        C.ok("Z log rows == stage-2 stream", [lg["rows"] for lg in r["log"]] == [[["batch2", x] for x in s]
                                                                                 for s in streams])
        C.ok("Z log lr == 0", all(lg["lr"] == 0.0 for lg in r["log"]))
        srun = "F-stage1-%d" % seed
        sr = self.rec[srun]
        ss = sr["stop"]["s_star"]
        ref = {c["batches"][0]: c["scores"] for c in sr["checks"] if c["step"] == ss and c["check_kind"] in
               ("fine", "other")}
        C.eq("Z start.state_sha256 == %s end" % srun, r["start"]["state_sha256"], sr["end"]["state_sha256"])
        for c in r["checks"]:
            C.eq("Z step %d batches" % c["step"], c["batches"], ["batch1", "batch2"])
            for b in ("batch1", "batch2"):
                ids = sp.b[int(b[-1])]
                got = {f: v for f, v in c["scores"].items() if f in ids}
                C.eq("Z step %d %s Scores == %s end-point check (%s)" % (c["step"], b, srun, b), got, ref[b])
                C.exact("Z step %d acq%s = mean Score" % (c["step"], b[-1]), L.mean_over(c["scores"], ids),
                        c["acq%s" % b[-1]])
            zc = c["z_compare"]
            C.eq("Z step %d z_compare totals" % c["step"], (zc["questions"], zc["unequal"]),
                 (sum(g["questions"] for g in zc["groups"].values()),
                  sum(g["unequal"] for g in zc["groups"].values())))
            C.eq("Z step %d per-question unequal" % c["step"], zc["unequal"], sum(
                1 for g in zc["groups"].values() for x in g["per_question"] if not x["equal"]))
            C.eq("Z step %d questions = 2 x facts" % c["step"], zc["questions"], 2 * len(sp.b[1] + sp.b[2]))
        z = r["z"]
        C.eq("Z (ii) entries", [(x["step"], x["unequal"], x["questions"]) for x in z["ii"]],
             [(c["step"], c["z_compare"]["unequal"], c["z_compare"]["questions"]) for c in r["checks"]])
        C.eq("Z holds", z["holds"], z["i"]["holds"] and all(x["unequal"] == 0 for x in z["ii"]))
        C.eq("Z reference_check", z["reference_check"], {"run": srun, "step": ss})
        C.eq("Z no checkpoint / evaluation", (r["end"], r.get("evaluation")), (None, None))
        self.zres[seed] = z["holds"]

    # ---------------------------------------------------------------- A2e selection freeze
    def selection(self):
        C = self.C
        sel = self.sel
        print("\n== %s: A2e. selection freeze record: runs, statuses, NOT_RUN, early stop, ST25, TEST list, equality"
              % self.name)
        C.group("A2e selection: runs")
        for rn, r in self.rec.items():
            x = sel["runs"][rn]
            C.eq("%s record_sha256 == sha256 of the committed record" % rn, x["record_sha256"],
                 L.sha256_file(self.p("metrix/e2b/results/runs/%s.json" % rn)))
            C.eq("%s end" % rn, x["end"], r["end"])
            C.eq("%s outcome/status/steps" % rn, (x["outcome"], x["status"], x["steps"]),
                 (r["stop"].get("outcome"), r["stop"].get("status"), r["stop"]["steps_run"]))
            if r["arm"] != "Z":
                ec = r["stop"]["end_check"]
                C.eq("%s end_check" % rn, x["end_check"], None if ec is None else {
                    "acq1": ec["acq1"], "acq2": ec["acq2"], "step": ec["step"]})
        # statuses and NOT_RUN
        C.group("A2e selection: statuses, NOT_RUN, early stop")
        stop = self.stop
        trig = None
        if stop:
            t = sel["early_stop"]["trigger"]
            trig = {"reason": t["reason"], "run": t["run"], "seed": t["seed"], "stage": t["stage"], "stop": stop}
            # my own derivation of the trigger: the first F-stage1 run (protocol order) not REACHED
            f1 = [rn for rn in ("F-stage1-101", "F-stage1-202", "F-stage1-303") if rn in self.rec and
                  self.rec[rn]["stop"]["status"] != "REACHED"]
            C.eq("ST23 trigger = the first F-stage1 run not REACHED", t["run"], f1[0] if f1 else None)
            C.eq("trigger reason", t["reason"], self.rec[f1[0]]["stop"]["reason"] if f1 else None)
        all_runs = ["%s-%d" % (a, s) for a in ("F-stage1", "Z") for s in L.SEEDS]
        all_runs = []
        for s in L.SEEDS:
            all_runs += ["F-stage1-%d" % s, "Z-%d" % s]
        for a in ("F-seq", "F-rep4", "F-rep1", "F-cons"):
            all_runs += ["%s-%d" % (a, s) for s in L.SEEDS]
        for s in L.SEEDS:
            all_runs += ["A-stage1-%d" % s, "A-seq-%d" % s]
        mine_nr = [x for x in all_runs if x not in self.rec]
        C.eq("NOT_RUN runs (every run without a record)", sorted(x["run"] for x in sel["not_run"]), sorted(mine_nr))
        for x in sel["not_run"]:
            a, s = x["run"].rsplit("-", 1)
            C.eq("NOT_RUN %s fields" % x["run"], (x["arm"], x["seed"], x["segment"], x["stage"], x["status"],
                                                   x["stop"], x["trigger"]),
                 (a, int(s), SEGMENT[a], KEY_STAGE.get(a, "Z"), "NOT_RUN", stop, trig))
        self.not_run = [{"run": x["run"], "trigger": x["trigger"], "stop": x["stop"]} for x in sel["not_run"]]
        nr_by = {x["run"]: x for x in sel["not_run"]}
        comparable = {}
        for key in STAGE1 + ARMS:
            seeds = {}
            for s in L.SEEDS:
                runs, res = [], None
                for st in CHAIN[key]:
                    rn = "%s-%d" % (st, s)
                    if rn in self.rec:
                        so = self.rec[rn]["stop"]
                        if so["status"] != "REACHED":
                            res = {"reason": so["reason"], "run": rn, "stage": KEY_STAGE[st], "status": so["status"]}
                            break
                        runs.append(rn)
                    else:
                        res = {"run": rn, "stage": KEY_STAGE[st], "status": "NOT_RUN", "stop": stop, "trigger": trig}
                        break
                seeds[str(s)] = res if res else {"runs": runs, "status": "REACHED"}
            comparable[key] = all(v["status"] == "REACHED" for v in seeds.values())
            tree(C, "statuses.%s" % key, {"comparable": comparable[key], "seeds": seeds}, sel["statuses"][key])
        zs = {str(s): ({"holds": self.zres[s], "status": "DONE"} if s in self.zres else {"status": "NOT_RUN"})
              for s in L.SEEDS}
        tree(C, "statuses.Z", {"seeds": zs}, sel["statuses"]["Z"])
        self.comparable = comparable
        es = sel["early_stop"]
        if stop:
            C.eq("early_stop.stop", es["stop"], "ST23")
            C.eq("early_stop final / final_status", (es["final"], es["final_status"]), ("NOT_REACHED", "NOT_REACHED"))
            C.eq("early_stop.arm_early_end", es["arm_early_end"], [])
        else:
            C.eq("early_stop (none)", es, {"arm_early_end": [], "final": None, "final_status": None, "message": None,
                                           "stop": None, "trigger": None})
        # ST25
        C.group("A2e selection: ST25 forgetting")
        if all("F-seq-%d" % s in self.rec for s in L.SEEDS) and comparable["F-seq"]:
            a = {str(s): L.fr(self.rec["F-stage1-%d" % s]["stop"]["end_check"]["acq1"]) for s in L.SEEDS}
            b = {str(s): L.fr(self.rec["F-seq-%d" % s]["stop"]["end_check"]["acq1"]) for s in L.SEEDS}
            mean = sum(a[s] - b[s] for s in a) / 3
            tree(C, "forgetting", {"stage1_end_check_acq1": a, "fseq_end_check_acq1": b, "mean": mean,
                                   "bound": Fraction(1, 10), "holds": mean >= Fraction(1, 10)}, sel["forgetting"])
            print("  ST25: mean forgetting %s (bound 1/10): %s" % (mean, "does not fire" if mean >= Fraction(1, 10)
                                                                    else "fires"))
        else:
            C.eq("forgetting (segment 3 not reached)", sel["forgetting"], None)
        # TEST list
        C.group("A2e selection: TEST list (protocol 9)")
        tl = []
        if not stop:
            keys = ["F-stage1"] + [a for a in ARMS if comparable[a]] + (["A-stage1"] if comparable["A-seq"] else [])
            for k in keys:
                for s in L.SEEDS:
                    rn = "%s-%d" % (k, s)
                    e = self.rec[rn]["end"]
                    tl.append({"run": rn, "arm": k, "seed": s, "stage": KEY_STAGE[k], "step": e["step"],
                               "state_sha256": e["state_sha256"], "aliases": [],
                               "uses": [{"key": k, "run": rn, "seed": s}]})
        tree(C, "test_checkpoints", tl, sel["test_checkpoints"])
        print("  TEST list: %d checkpoints recomputed (record %d)%s" % (len(tl), len(sel["test_checkpoints"]),
                                                                        " -- empty, stop %s" % stop if stop else ""))
        # equality E2, E3
        C.group("A2e selection: equality E2, E3")
        for i, e in enumerate(sel["equality"]["during_run"]):
            if e["check"] == "E2":
                C.eq("during_run[%d] E2 holds" % i, e["holds"], e["saved"] == e["reloaded"])
            else:
                C.eq("during_run[%d] E3 holds" % i, e["holds"], e["start"] == e["expected"])
        seg8 = []
        for rn, r in self.rec.items():
            arm = r["arm"]
            if arm in START_OF:
                srun = "%s-%s" % (START_OF[arm], rn.rsplit("-", 1)[1])
                seg8.append((rn, r["start"]["state_sha256"], self.rec[srun]["end"]["state_sha256"],
                             "metrix/e2b/results/runs/%s.json" % srun))
        got = sorted((e["run"], e["start"], e["expected"], e["start_record"]) for e in sel["equality"]["segment8"])
        C.eq("segment8 E3 entries (every stage-2 / stage-3 / Z start)", got, sorted(seg8))
        C.ok("segment8 all hold", all(e["holds"] == (e["start"] == e["expected"]) and e["holds"]
                                      for e in sel["equality"]["segment8"]))
        C.eq("equality problems", sel["equality"]["problems"], [])
        C.group("A2e selection: rag, draws")
        tree(C, "rag.summary", self.rag_dev["summary"], sel["rag"]["summary"])
        C.eq("draws", sel["draws"], {str(s): v for s, v in self.draws.items()})

    # ---------------------------------------------------------------- A2f DEV values
    def dev_values(self):
        C = self.C
        print("\n== %s: A2f. DEV quantities of protocol 10 (selection freeze record dev_values; all secondary)"
              % self.name)
        C.group("A2f dev_values")
        ends = {}
        for rn, r in self.rec.items():
            if r["arm"] != "Z" and r.get("evaluation"):
                ends.setdefault(r["arm"], {})[r["seed"]] = r["evaluation"]["units"]
        cost = {}
        for a in ARMS:
            for s in L.SEEDS:
                chain = ["F-seq", "F-cons"] if a == "F-cons" else [a]
                rs = ["%s-%d" % (x, s) for x in chain]
                if not all(x in self.rec for x in rs):
                    continue
                cs = [self.rec[x]["cost"] for x in rs]
                d = {k: sum(c[k] for c in cs) for k in ("steps", "sentences", "new_sentences", "replay_sentences",
                                                        "stage3_sentences", "gpu_seconds_train_and_checks",
                                                        "gpu_seconds_evaluation", "gpu_seconds_save",
                                                        "gpu_seconds_reload")}
                d["stages"] = rs
                cost.setdefault(a, {})[str(s)] = d
        self.cost_mine = cost
        D = Data(self.dev, self.n_dev["units"], self.rag_dev["units"], ends, self.comparable, self.draws, cost)
        mine = p10(D, "DEV")
        rec = self.sel["dev_values"]
        tree(C, "dev_values", mine, rec)
        uncompared = sorted(set(rec) - set(mine) - {"note", "split"})
        C.eq("dev_values: keys not recomputed", uncompared, [])
        C.eq("dev_values.split", rec["split"], "DEV")
        tree(C, "cost (top level) == dev_values.cost", mine["cost"], self.sel["cost"])
        words = {"%s-%s:%s" % (c["X"], c["Y"], c["metric"]): c["word"] or c["status"] for c in mine["comparisons"]}
        print("  DEV words / statuses (secondary, not conclusions): %s" % words)
        self.dev_family = rec["comparisons"]

    # ---------------------------------------------------------------- A2g TEST (synthetic) stage
    def test_stage(self):
        C = self.C
        print("\n== %s: A2g. ST10 record and the TEST result (synthetic TEST stage of the smoke; made-up per-unit "
              "values, no TEST data)" % self.name)
        C.group("A2g ST10 record (synthetic)")
        st = self.j("metrix/e2b/results/st10_record.json")
        C.ok("st10 record labelled synthetic", "SYNTHETIC" in st.get("synthetic", ""))
        excl = {"books": {131: "L8"}, "c4": {160: "L6"}}
        doms = {}
        for d in L.D1_DOMAINS:
            ex = excl.get(d, {})
            doms[d] = {"rows": 75, "excluded": len(ex), "excluded_positions": sorted(ex),
                       "excluded_reasons": {str(k): v for k, v in ex.items()}, "kept": 75 - len(ex)}
        mine_d1 = {"domains": doms, "kept_total": sum(v["kept"] for v in doms.values()), "minimum": 60,
                   "positions": [125, 199]}
        tree(C, "st10.d1_test", mine_d1, st["d1_test"])
        C.eq("st10.exclusions", st["exclusions"], {"D1": {d: v["excluded"] for d, v in doms.items()}, "D2": {}})
        C.eq("st10.counts", st["counts"], {"L3a": 0, "L3b": 0, "L4": 0, "L5": 0, "L6": {"D1": 0, "D2": 0},
                                           "L8": {"D1": 0, "D2": 0}})
        tl = st["test_load"]
        for k, v in tl["parts"].items():
            C.eq("test_load %s over == test > 3/2 dev" % k, v["over"], Fraction(v["test"]) > Fraction(3, 2) * v["dev"])
        C.eq("test_load decision", tl["decision"], "PASS" if not any(v["over"] for v in tl["parts"].values())
             else "BLOCKED")
        aud = self.j("metrix/e2b/audit/st10_test_counts.json")
        C.ok("audit/st10_test_counts.json labelled synthetic (written by the smoke in place of the data-auditor)",
             "SYNTHETIC" in aud.get("synthetic", ""))
        C.eq("st10_test_counts hashes == st10 files", (aud["general_test_sha256"], aud["d2_test_sha256"]),
             (st["files"]["general_test.jsonl"], st["files"]["d2_test.jsonl"]))
        res = self.j("metrix/e2b/results/test_evaluation_result.json")
        C.ok("TEST result labelled synthetic", "SYNTHETIC" in res.get("synthetic", ""))
        C.group("A2g TEST result: models and units")
        sel = self.sel
        models = {"N": {"parts": ["qa", "cb", "d1", "d2"], "state_sha256": self.n_dev["state_sha256"]},
                  "RAG": {"parts": ["qa"], "rag": True, "state_sha256": self.n_dev["state_sha256"]}}
        for t in sel["test_checkpoints"]:
            models["%s@%d" % (t["run"], t["step"])] = {"aliases": [], "parts": ["qa", "d1", "d2"],
                                                        "state_sha256": t["state_sha256"]}
        tree(C, "models", models, res["models"])
        C.eq("model names", sorted(res["models"]), sorted(models))
        det = {}
        for name in models:
            rel = "metrix/e2b/results/test_details/%s.json" % name
            C.eq("units.%s.file" % name, res["units"][name]["file"], rel)
            C.eq("units.%s.sha256 == file bytes" % name, res["units"][name]["sha256"], L.sha256_file(self.p(rel)))
            det[name] = self.j(rel)
            C.ok("%s test_details labelled synthetic" % name, "SYNTHETIC" in det[name].get("synthetic", ""))
        nu = det["N"]["units"]
        sp = Split("TEST", nu["qa"], self.SPLIT)
        C.group("A2g TEST result: synthetic unit lists")
        kept = {d: [p for p in range(125, 200) if p not in excl.get(d, {})] for d in L.D1_DOMAINS}
        want_w = [("synthetic-%s-%d" % (d, p)) for d in L.D1_DOMAINS for p in kept[d][:2]]
        C.eq("N TEST d1 windows = the first eval_units (2) kept windows per domain", [w["doc_id"] for w in nu["d1"]],
             want_w)
        qs = [{"fact_id": r["fact_id"], "template_id": r["template_id"]} for r in nu["qa"]]
        ws = [{"domain": w["domain"], "doc_id": w["doc_id"], "n_w": w["n_w"]} for w in nu["d1"]]
        its = [{"item": r["item"]} for r in nu["d2"]]
        for fn, lst in (("test_qa.jsonl", qs), ("general_test.jsonl", ws), ("d2_test.jsonl", its)):
            b = ("\n".join(L.canonical(x) for x in lst) + "\n").encode("utf-8")
            C.eq("st10.files[%s] == sha256 of the synthetic unit list (canonical jsonl)" % fn, st["files"][fn],
                 L.sha256_bytes(b))
        C.group("A2g TEST result: summaries")
        for name, d in det.items():
            u = d["units"]
            check_rows(C, "%s.qa" % name, u["qa"], "TEST")
            tree(C, "%s.units.scores" % name, L.fact_scores_from_rows(u["qa"]), u["scores"])
            if "d2" in u:
                d2_rows_check(C, "%s.d2" % name, u["d2"])
            if "cb" in u:
                check_rows(C, "%s.cb" % name, u["cb"], "TEST")
            if name == "N":
                ms = n_summary(sp, u)
            elif name == "RAG":
                rs = L.fact_scores_from_rows(u["qa"])
                ms = {"acq1": L.mean_over(rs, sp.b[1]), "acq2": L.mean_over(rs, sp.b[2]),
                      "acc_unread": L.mean_over(rs, sp.unread)}
                C.eq("RAG retrieval rows follow the qa rows", [(x["fact_id"], x["template_id"]) for x in u["retrieval"]],
                     [(x["fact_id"], x["template_id"]) for x in u["qa"]])
            else:
                ms = model_summary(sp, u, nu)
            tree(C, "summaries.%s" % name, ms, res["summaries"][name])
        tree(C, "rag", {"acq1": L.mean_over(L.fact_scores_from_rows(det["RAG"]["units"]["qa"]), sp.b[1])},
             res["rag"])
        C.group("A2g TEST result: protocol 10")
        ends = {}
        for t in sel["test_checkpoints"]:
            for use in t["uses"]:
                ends.setdefault(use["key"], {})[use["seed"]] = det["%s@%d" % (t["run"], t["step"])]["units"]
        D = Data(sp, nu, det["RAG"]["units"], ends, self.comparable, self.draws, self.cost_mine)
        mine = p10(D, "TEST", self.dev_family)
        for k in ("values", "comparisons", "matching", "f_cons_r", "secondary", "cost", "interference",
                  "f_rep1_groups", "rag_comparison", "d1_windows"):
            tree(C, "test.%s" % k, mine[k], res[k])
        tree(C, "test.d1_test == st10.d1_test", mine_d1, res["d1_test"])
        C.group("A2g TEST result: T1, T3, final status (protocol 11)")
        ax = D.avg("F-stage1")
        nsc = D.scores("N")
        b = boot_fact({f: ax[f] - nsc[f] for f in sp.b[1]}, sp.b[1], "F-stage1-N:TEST:Acq1:avg", CI95)
        t1 = {"bootstrap": b, "lower_min": 0.3, "holds": b["ci_low"] >= 0.30}
        nsum = n_summary(sp, nu)
        items, t3h = pn_items(self.AS, nsum)
        tree(C, "qualification.T1", t1, res["qualification"]["T1"])
        tree(C, "qualification.T3", {"holds": t3h, "items": items}, res["qualification"]["T3"])
        words = {"%s-%s:%s" % (c["X"], c["Y"], c["metric"]): (c["word"] or c["status"]) for c in mine["comparisons"]}
        if not (t1["holds"] and t3h):
            fs = "PIPELINE_NOT_QUALIFIED"
        elif any(c["word"] for c in mine["comparisons"]):
            fs = "PASS"
        elif any(c["status"] == "NOT_REACHED" for c in mine["comparisons"]):
            fs = "NOT_REACHED"
        else:
            fs = "MATCH_FAILED"
        tree(C, "final", {"final_status": fs, "words": words}, res["final"])
        print("  recomputed TEST (synthetic): T1 lower %.6f (holds %s), T3 holds %s, words %s, final status %s" % (
            b["ci_low"], t1["holds"], t3h, words, fs))

    # ---------------------------------------------------------------- A2h experiment records, ledgers
    def exp_records_check(self):
        C = self.C
        print("\n== %s: A2h. experiment records (template), GPU clock and device ledger" % self.name)
        C.group("A2h experiment records")
        for f in self.exp_records:
            t = self.j(f)["template"]
            a = t["Actual"]
            C.eq("%s Actual.not_run" % f, sorted(a["not_run"]), sorted(x["run"] for x in self.sel["not_run"]))
            C.eq("%s Actual.comparable" % f, a["comparable"], self.comparable)
            C.eq("%s Actual.test_checkpoints" % f, a["test_checkpoints"], len(self.sel["test_checkpoints"]))
            sp = t["Statistical plan"]
            C.eq("%s statistical plan" % f, (sp["bootstrap_seed"], sp["n_boot"], sp["ci95"], sp["ci_primary"],
                                             sp["strata"]), (20261130, 10000, [2.5, 97.5], [0.625, 99.375],
                                                             ["natural", "random"]))
            acc = t["Acceptance (quantified)"]
            C.eq("%s checks constants" % f, acc["checks"], {"coarse": 6, "denominator": 240, "fine": 1,
                                                            "stop_level": "4/5",
                                                            "threshold": {"1": "2/5", "2": "1/5", "3": "1/5"}})
            sc = t["Stop Conditions"]
            if self.stop:
                C.eq("%s stop code" % f, sc["stop"]["code"], self.stop)
                C.eq("%s Status" % f, t["Status"], "NOT_REACHED")
            else:
                C.eq("%s stop" % f, sc["stop"], None)
                C.eq("%s Status (smoke)" % f, t["Status"], "NOT_TESTED")
            print("  %s: Experiment ID %s ; Status %s" % (f, t["Experiment ID"], t["Status"]))
        for f in ("metrix/e2b/results/gpu_clock.json", "metrix/e2b/results/device_ledger.json",
                  "metrix/e2b/gpu_trial/gpu_clock.json"):
            d = self.j(f)
            print("  %s: %s" % (f, json.dumps(d, ensure_ascii=False)))
            C.ok("%s present (smoke: note only, no GPU on the CPU host)" % f, "label" in d)

    # ---------------------------------------------------------------- names (ruling 5 g)
    def names(self):
        """Ruling 5 g: the experiment name is E2B (data identifiers such as the fact_id prefix E2- and the purposes e2:
        keep E2). Checked in the texts that name this experiment: the LABEL.txt, the experiment records' template
        texts, the designed-value note of every designed check and of the smoke report, the synthetic TEST stage's
        label. References to METRIX-E2's own interpretations (E2-I1 .. E2-I13 in the applicability tables) are not
        names of this experiment and are not checked."""
        C = self.C
        print("\n== %s: A2k. experiment name E2B (ruling 5 g) in the LABEL, the experiment records and the notes" % self.name)
        C.group("A2k names (ruling 5 g)")
        lab = self.p("metrix/e2b/LABEL.txt").read_text(encoding="utf-8").splitlines()
        C.ok("LABEL.txt names METRIX E2B (%r)" % lab[1:2], len(lab) >= 2 and "METRIX E2B " in lab[1] + " ",
             "LABEL.txt %r" % lab)
        for f in self.exp_records:
            t = self.j(f)["template"]
            short = f.rsplit("/", 1)[1]
            for field, val, want in (
                    ("Experiment ID", t["Experiment ID"], "METRIX-E2B-"),
                    ("Hypothesis", t["Hypothesis"], "none: E2B measures"),
                    ("Stop Conditions.protocol", t["Stop Conditions"]["protocol"], "E2B protocol 11.2"),
                    ("Non-claims", t["Non-claims"], "E2B protocol section 1"),
                    ("Statistical plan.note", t["Statistical plan"]["note"], "E2B protocol 10.2")):
                C.ok("%s %s starts with %r" % (short, field, want), val.startswith(want), "recorded %r" % val[:80])
        notes = set()
        for rn, r in self.rec.items():
            for c in r["checks"]:
                if "designed" in c:
                    notes.add(c["designed"])
        smoke_report = "metrix/e2b/smoke/smoke_report.json"
        if smoke_report in self.files:
            notes.update(x for x in strings(self.j(smoke_report)) if "designed check values" in x)
        for x in sorted(notes):
            C.ok("designed-value note names interpretation E2B-I1 (%r)" % x[:90], "interpretation E2B-I1" in x,
                 "note %r" % x)
        if self.stop is None:
            syn = set()
            for rel in sorted(self.files):
                if rel.startswith(("metrix/e2b/results/st10_record.json", "metrix/e2b/results/test_evaluation_result",
                                   "metrix/e2b/results/test_details/", "metrix/e2b/audit/st10_test_counts.json")):
                    syn.update(x for x in strings(self.j(rel)) if "SYNTHETIC" in x and "message" in x)
            C.ok("synthetic TEST-stage labels found", bool(syn))
            for x in sorted(syn):
                C.ok("synthetic label names the E2B message (%r)" % x[:90], "the E2B message" in x, "label %r" % x)
        _, log = L.sh(["git", "-C", str(self.root), "log", "--all", "--format=%H %s"], show=False)
        old = [x for x in log.splitlines() if L.re.search(r"the E2 message|METRIX-E2-|METRIX E2(?!B)", x)]
        for x in old:
            self.notes.append("commit message (not a record; registered by the Executor in R1_HANDLING.md, not fixed): "
                              "%s" % x)
        print("  LABEL %r ; experiment records %d ; designed notes %d ; commit messages with an E2 name: %d" % (
            lab[1:2], len(self.exp_records), len(notes), len(old)))

    # ---------------------------------------------------------------- TEST files in the history
    def no_test_files(self):
        C = self.C
        print("\n== %s: A2j. TEST data files in any commit of the clone (all refs, every path ever added)" % self.name)
        C.group("A2j no TEST data files")
        names = ("test_qa.jsonl", "general_test.jsonl", "d2_test.jsonl")
        hits = [x for x in self.history if x.rsplit("/", 1)[-1] in names]
        print("  paths ever committed: %d ; named %s: %s" % (len(self.history), "/".join(names), hits))
        C.eq("no committed path named test_qa.jsonl / general_test.jsonl / d2_test.jsonl", hits, [])
        if self.stop:
            other = [x for x in self.history if "st10" in x or "test_evaluation" in x or "test_details" in x]
            print("  paths with st10 / test_evaluation / test_details in any commit: %s" % other)
            C.eq("no ST10 / TEST result / test_details path in any commit", other, [])

    # ---------------------------------------------------------------- D2 claims
    def d2_claims(self):
        """The specific points of item D2, each stated separately (most are also compared in A1-A2h)."""
        C = self.C
        print("\n== %s: D2. the COARSE_JUMP -> ST23 points one by one" % self.name)
        C.group("D2 points")
        rn = "F-stage1-202"
        r = self.rec[rn]
        so = r["stop"]
        res = []

        def pt(label, cond):
            res.append((label, C.ok(label, cond)))

        a0 = L.fr(r["start"]["a0"])
        co = [c for c in r["checks"]]
        pt("1a %s: a0 %s < T 2/5 (coarse-check zone)" % (rn, a0), a0 < Fraction(2, 5))
        pt("1b %s: only one check, the coarse check at step 6, scoring both batches with values and Scores" % rn,
           [(c["step"], c["check_kind"], c["batches"]) for c in co] == [(6, "coarse", ["batch1", "batch2"])]
           and all(k in co[0] for k in ("acq1", "acq2", "acq1_measured", "acq2_measured"))
           and len(co[0]["scores"]) == len(self.dev.b[1]) + len(self.dev.b[2]))
        pt("1c %s: coarse Acq1 at 6 = %s >= 4/5" % (rn, co[0]["acq1"]), L.fr(co[0]["acq1"]) >= L.STOP)
        pt("1d %s: stop outcome COARSE_JUMP, status NOT_REACHED, reason COARSE_JUMP, stop step 6, steps run 6, s* "
           "none" % rn, (so["outcome"], so["status"], so["reason"], so["stop_step"], so["steps_run"], so["s_star"]) ==
           ("COARSE_JUMP", "NOT_REACHED", "COARSE_JUMP", 6, 6, None))
        ec = so["end_check"]
        pt("1e %s: the end check is that coarse check (kind coarse, composed_of [coarse], step 6, both values)" % rn,
           ec["check_kind"] == "coarse" and ec["composed_of"] == ["coarse"] and ec["step"] == 6 and
           L.fr(ec["acq1"]) == L.fr(co[0]["acq1"]) and L.fr(ec["acq2"]) == L.fr(co[0]["acq2"]))
        pt("1f %s: checkpoint saved at step 6 (end %s)" % (rn, r["end"] and r["end"]["name"]),
           r["end"] is not None and r["end"]["step"] == 6 and any(cp["step"] == 6 and cp["state_sha256"] ==
                                                                   r["end"]["state_sha256"] for cp in r["checkpoints"]))
        ev = r.get("evaluation") or {}
        pt("1g %s: full DEV evaluation at step 6 recorded (qa %d rows, d1 %d windows, d2 %d items, summary)" % (
            rn, len(ev.get("units", {}).get("qa", [])), len(ev.get("units", {}).get("d1", [])),
            len(ev.get("units", {}).get("d2", []))),
           ev.get("step") == 6 and len(ev["units"]["qa"]) == len(self.n_dev["units"]["qa"]) and
           len(ev["units"]["d1"]) == len(self.n_dev["units"]["d1"]) and
           len(ev["units"]["d2"]) == len(self.n_dev["units"]["d2"]) and "summary" in ev)
        sel = self.sel
        es = sel["early_stop"]
        pt("2a ST23 with trigger F-stage1-202 / seed 202 / stage F-stage1 / COARSE_JUMP",
           (es["stop"], es["trigger"]) == ("ST23", {"reason": "COARSE_JUMP", "run": rn, "seed": 202,
                                                    "stage": "F-stage1"}))
        er = self.j(self.exp_records[0])["template"]
        segs = [(x["segment"], x["note"]) for x in er["Actual"]["segments"]]
        pt("2b ST23 fires in segment 2: experiment record segments %s" % segs,
           segs == [("1", ""), ("2", "stop ST23"), ("8", "stop ST23")] and er["Stop Conditions"]["stop"]["step"] == 4)
        nr = {x["run"]: x for x in sel["not_run"]}
        want = ["F-stage1-303", "Z-202", "Z-303"] + ["%s-%d" % (a, sd) for a in ("F-seq", "F-rep4", "F-rep1", "F-cons",
                                                                                  "A-stage1", "A-seq")
                                                     for sd in L.SEEDS]
        pt("2c NOT_RUN = the remaining F seed (303), Z 202 / 303 and every run of segments 3-7 (%d runs)" % len(want),
           sorted(nr) == sorted(want))
        pt("2d every NOT_RUN names the trigger run F-stage1-202, reason COARSE_JUMP, stop ST23",
           all(x["trigger"]["run"] == rn and x["trigger"]["reason"] == "COARSE_JUMP" and x["stop"] == "ST23" and
               x["status"] == "NOT_RUN" for x in nr.values()))
        pt("2e Z-101 ran before the trigger (order: seed 101 stage 1, Z 101, seed 202 stage 1)",
           "Z-101" in self.rec and self.rec["Z-101"]["z"]["holds"])
        pt("3 TEST list empty (test_checkpoints %r) and the same record names the stop code (early_stop.stop %s; "
           "message %r)" % (sel["test_checkpoints"], es["stop"], es["message"][:60]),
           sel["test_checkpoints"] == [] and es["stop"] == "ST23" and es["message"].startswith("ST23"))
        pt("4 final status NOT_REACHED (selection freeze final / final_status; experiment record Status, stop status)",
           (es["final"], es["final_status"], er["Status"], er["Stop Conditions"]["stop"]["status"]) ==
           ("NOT_REACHED",) * 4)
        pt("5 steps 10-12 NOT_PRODUCED (listed: %s)" % [x["item"] for x in self.not_produced if x["item"].startswith(
            "step")], [x["item"] for x in self.not_produced if x["item"].startswith("step")] ==
           ["step 10", "step 11", "step 12"])
        names = ("test_qa.jsonl", "general_test.jsonl", "d2_test.jsonl")
        pt("6 no TEST files (no path named %s, no ST10 / TEST result in any commit)" % "/".join(names),
           not [x for x in self.history if x.rsplit("/", 1)[-1] in names or "st10" in x or "test_evaluation" in x
                or "test_details" in x])
        for label, ok in res:
            print("  %s: %s" % ("一致" if ok else "不一致", label))

    # ---------------------------------------------------------------- K
    def k_report(self):
        C = self.C
        print("\n== %s: A2i. K (scored-token count of the candidates) per fact over every evaluation of a split"
              % self.name)
        C.group("A2i K consistency")
        cells = {}
        for (split, f), ks in sorted(KSEEN.items()):
            C.ok("%s %s: one K over every evaluation (%s)" % (split, f, sorted(ks)), len(ks) == 1)
            C.ok("%s %s: K is a positive int" % (split, f), all(isinstance(k, int) and k >= 1 for k in ks))
            _, rel, st = L.fact_info(f)
            cells.setdefault((split, rel, st), set()).update(ks)
        for (split, rel, st), ks in sorted(cells.items()):
            print("  %s %s %s: K values %s (facts evaluated in the smoke reduction)" % (split, rel, st, sorted(ks)))
        KSEEN.clear()

    # ---------------------------------------------------------------- run
    def run(self):
        L.banner("DRILL %s (expected %s)" % (self.name, self.expected))
        self.clone()
        self.presence()
        n = self.j("metrix/e2b/results/n_dev_record.json")
        self.dev = Split("DEV", n["units"]["qa"], self.SPLIT)
        print("\n  smoke reduction (from N's DEV units): %d facts evaluated: batch1 %s, batch2 %s, unread %d" % (
            len(self.dev.facts), self.dev.b[1], self.dev.b[2], len(self.dev.unread)))
        self.draws, self.zres = {}, {}
        self.trial()
        self.step1_preflight()
        self.n_rag()
        self.runs()
        self.selection()
        self.dev_values()
        if self.stop is None:
            self.test_stage()
        self.exp_records_check()
        self.names()
        self.no_test_files()
        if self.stop:
            self.d2_claims()
        self.k_report()
        print("\n-- %s summary by group:" % self.name)
        c, m, s = self.C.summary()
        if self.stop is None:
            result = "PASS" if (m == 0 and s == 0) else "FAIL"
        else:
            result = "PASS_EARLY_STOP" if (m == 0 and s == 0) else "FAIL"
        print("  NOT_PRODUCED %d ; NOT_RUN %d" % (len(self.not_produced), len(self.not_run)))
        for x in self.not_run:
            print("    NOT_RUN %s (stop %s; trigger %s %s, seed %s, stage %s)" % (
                x["run"], x["stop"], x["trigger"]["run"], x["trigger"]["reason"], x["trigger"]["seed"],
                x["trigger"]["stage"]))
        for x in self.notes:
            print("  NOTE %s" % x)
        print("-- %s: result %s (expected %s); compared %d, mismatches %d, missing %d, NOT_PRODUCED %d, NOT_RUN %d; "
              "clone HEAD %s ; input set %s" % (self.name, result, self.expected, c, m, s, len(self.not_produced),
                                                len(self.not_run), self.head, L.SET))
        out = {"drill": self.name, "expected": self.expected, "result": result, "clone_head": self.head,
               "bundle": str(L.BUNDLES[self.name].relative_to(L.REPO)),
               "bundle_sha256": L.sha256_file(L.BUNDLES[self.name]), "compared": c, "mismatches": m, "missing": s,
               "mismatch_list": [list(x) for x in self.C.mismatches], "missing_list": [list(x) for x in self.C.missing],
               "not_produced": self.not_produced, "not_run": self.not_run, "notes": self.notes,
               "groups": {k: {"compared": v[0], "mismatches": v[1], "missing": v[2]} for k, v in
                          self.C.groups.items()},
               "script": "metrix/e2b/audit/da_e2b_impl_r2_a_termination.py"}
        fn = "da_e2b_impl_r2_%sdrill_%s.json" % ("" if L.SET == "r2" else "sens_%s_" % L.SET, self.name)
        out["input_set"] = L.SET
        (AUDIT / fn).write_text(json.dumps(out, indent=1, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
        print("  written: metrix/e2b/audit/%s" % fn)
        return result


def _ev_short(ev):
    """Compress the check events: coarse steps, then the per-step range, then the other-batch scoring."""
    co = [q for q, k in ev if k == "coarse"]
    fi = [q for q, k in ev if k == "fine"]
    ot = [q for q, k in ev if k == "other"]
    s = "coarse %s" % co
    if fi:
        s += " fine %d..%d (%d)" % (fi[0], fi[-1], len(fi))
    if ot:
        s += " other %s" % ot
    return s


def run_set():
    """Both drills on the current input set (L.SET); returns {name: (result, expected, Drill)}."""
    AS = L.frozen_json("ARM_SPACE.json")
    SPLIT = L.frozen_json("SPLIT_MANIFEST.json")
    results = {}
    for name, exp in (("normal", "PASS"), ("st23_coarse_jump", "PASS_EARLY_STOP")):
        d = Drill(name, exp, AS, SPLIT)
        results[name] = (d.run(), exp, d)
    return results


def main():
    ok = L.header("da_e2b_impl_r2_a_termination.py (items D1, D2)")
    print("ARM_SPACE.json, SPLIT_MANIFEST.json read from the freeze commit %s (git show)" % L.FREEZE)
    print("input set %s: bundles %s" % (L.SET, {k: str(v.relative_to(L.REPO)) for k, v in L.BUNDLES.items()}))
    results = {k: (v[0], v[1]) for k, v in run_set().items()}
    L.banner("D1 / D2 RESULT")
    for name, (res, exp) in results.items():
        print("  %-18s %s (expected %s): %s" % (name, res, exp, "一致" if res == exp else "不一致"))
    print("  repository HEAD / staged tree as expected: %s" % ok)
    allok = all(r == e for r, e in results.values()) and ok
    print("RESULT D1+D2: %s" % ("PASS" if allok else "BLOCK"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
