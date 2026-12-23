#!/usr/bin/env python3
"""METRIX-E2B termination check (protocol 12 step 13, protocol 14, ST17; RUNBOOK_A100_E2B.md section 6 item 2).

Written by the data-auditor. Independent implementation: Python standard library only; it does not import, call or
copy any Executor code (metrix/e2b/src, metrix/e2/src, metrix/e1-v1b/src, metrix/e1-v1/src, ...). It reads only the
fresh clone given on the command line (the pushed branch metrix-e2), never <work>, never a TEST data file, never
eval_sets.jsonl. results/test_details/*.json are read: they hold unit ids and per-unit values only. Output: counts,
numbers, ids, row positions and verdicts; no question, answer or text.

Usage: python3 -I termination_check.formal.py <clone root> <output json path>

(1) every file and field of ARM_SPACE.json: reported_values exists in the clone;
(2) every summary value, interval, learning-check value and stop step, reach status, matching status, word or status,
    final status, and the D1 TEST kept / excluded counts and positions, recomputed from the per-unit values in the
    clone and compared with the records: floats |diff| <= 1e-12, fractions exact, ints / strings / bools exact.
"""
import glob
import hashlib
import json
import math
import os
import random
import sys
from fractions import Fraction

TOL = 1e-12
SEEDS = ("101", "202", "303")
BOOTSTRAP_SEED = 20261130
B = 10000
STOP = Fraction(4, 5)
THRESH = {1: Fraction(2, 5), 2: Fraction(1, 5), 3: Fraction(1, 5)}
S_MAX = {"F-stage1": 160, "A-stage1": 160, "F-seq.stage2": 120, "F-rep4.stage2": 200, "F-rep1.stage2": 150,
         "A-seq.stage2": 120, "F-cons.stage3": 60, "Z": 30}
DOMAINS = ("books", "c4", "fineweb", "wikitext")
D1_DOMS = {"D1-all": DOMAINS, "D1-diff": ("books", "c4", "wikitext"), "D1-same": ("fineweb",)}
ARMS = ("F-seq", "F-rep4", "F-rep1", "F-cons", "A-seq")
M_R = Fraction(1, 20)
MATCH_TOL = Fraction(1, 20)
SENT_CONS = "F-cons 的终点由「Acq1 ≥ 0.80 即停」的规则决定，它的 R 高于 F-seq 不作为机制有效的证据；F-cons 的信息在 Acq2 的保持与代价。"
SENT_RAG = "RAG 不改参数，损伤为 0，本实验不主张任何参数学习做法优于 RAG。"


# ------------------------------------------------------------------------------------------------ comparison ledger
class Ledger:
    def __init__(self):
        self.compared = 0
        self.mismatches = []
        self.missing = []
        self.section = None
        self.sec_counts = {}

    def begin(self, name):
        self.section = name
        self.sec_counts.setdefault(name, [0, 0])
        print("\n=== %s" % name)

    def _bump(self, bad):
        self.compared += 1
        c = self.sec_counts[self.section]
        c[0] += 1
        if bad:
            c[1] += 1

    def eq(self, label, recorded, computed):
        """Compare a recorded value with the recomputed value. Nested dicts / lists are compared leaf by leaf (the
        key set of a dict and the length of a list count as one item each); every leaf counts as one item."""
        bad = []
        n = walk(recorded, computed, label, bad)
        self.compared += n
        c = self.sec_counts[self.section]
        c[0] += n
        c[1] += len(bad)
        for path, r, v in bad:
            self.mismatches.append((self.section, path, r, v))
            if len(self.mismatches) <= 300:
                print("MISMATCH %s: recorded=%s computed=%s" % (path, short(r), short(v)))
        return not bad

    def true(self, label, cond, detail=""):
        bad = not cond
        self._bump(bad)
        if bad:
            self.mismatches.append((self.section, label, "condition", detail))
            print("MISMATCH %s: condition failed %s" % (label, detail))
        return cond

    def miss(self, label):
        self.missing.append(label)
        print("MISSING %s" % label)

    def end(self):
        c = self.sec_counts[self.section]
        print("--- %s: compared %d, mismatches %d" % (self.section, c[0], c[1]))


def short(v):
    s = repr(v)
    return s if len(s) < 200 else s[:200] + "..."


def same(rec, comp):
    """Scalar comparison: fractions exact (the recorded string must equal str(Fraction)), floats |diff| <= 1e-12,
    ints / strings / bools / None exact (types included)."""
    if isinstance(comp, Fraction):
        if isinstance(rec, str):
            try:
                return Fraction(rec) == comp and rec == str(comp)
            except (ValueError, ZeroDivisionError):
                return False
        return False
    if isinstance(comp, bool) or isinstance(rec, bool):
        return type(rec) is bool and type(comp) is bool and rec == comp
    if isinstance(comp, float):
        if isinstance(rec, (int, float)):
            return abs(float(rec) - comp) <= TOL
        return False
    if isinstance(comp, int):
        return type(rec) is int and rec == comp
    return rec == comp and type(rec) is type(comp)


def walk(rec, comp, path, bad):
    """Leaf-by-leaf comparison; returns the number of items compared and appends (path, recorded, computed) to bad."""
    if isinstance(comp, dict):
        n = 1
        if not isinstance(rec, dict):
            bad.append((path, rec, "<dict>"))
            return n
        if set(rec) != set(comp):
            bad.append((path + " keys", sorted(map(str, rec)), sorted(map(str, comp))))
        for k in comp:
            if k in rec:
                n += walk(rec[k], comp[k], "%s.%s" % (path, k), bad)
            else:
                n += 1
                bad.append(("%s.%s" % (path, k), "<absent>", comp[k]))
        return n
    if isinstance(comp, (list, tuple)):
        n = 1
        if not isinstance(rec, (list, tuple)) or len(rec) != len(comp):
            bad.append((path + " (list)", rec, comp))
            return n
        for i, (a, b) in enumerate(zip(rec, comp)):
            n += walk(a, b, "%s[%d]" % (path, i), bad)
        return n
    if not same(rec, comp):
        bad.append((path, rec, comp))
    return 1


# ------------------------------------------------------------------------------------------------------ primitives
def rng(seed, purpose):
    return random.Random(int.from_bytes(hashlib.sha256(("%s:%s" % (seed, purpose)).encode("utf-8")).digest()[:8], "big"))


def pct(sorted_vals, p):
    pos = (len(sorted_vals) - 1) * p / 100.0
    lo = int(math.floor(pos))
    hi = min(lo + 1, len(sorted_vals) - 1)
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (pos - lo)


def sha_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def canon_sha(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"),
                                     allow_nan=False).encode("utf-8")).hexdigest()


def stratum(fid):
    p = fid.split("-")
    return {"nat": "natural", "rnd": "random"}[p[3]]


def is_correct(scores, ans):
    """Tie counts as wrong."""
    return scores[ans] > max(s for i, s in enumerate(scores) if i != ans)


def fact_scores_from_qa(rows):
    num, den = {}, {}
    for r in rows:
        f = r["fact_id"]
        num[f] = num.get(f, 0) + (1 if r["correct"] else 0)
        den[f] = den.get(f, 0) + 1
    return {f: Fraction(num[f], den[f]) for f in num}, den


def acc(scores, ids):
    assert ids
    return sum((Fraction(scores[f]) for f in ids), Fraction(0)) / len(ids)


def fact_boot(diff, ids, purpose, ci):
    """diff: {fact: Fraction}; ids: the facts in facts.jsonl order; strata natural then random."""
    by = [[float(diff[f]) for f in ids if stratum(f) == s] for s in ("natural", "random")]
    r = rng(BOOTSTRAP_SEED, purpose)
    reps = []
    for _ in range(B):
        drawn = []
        for v in by:
            drawn += r.choices(v, k=len(v))
        reps.append(sum(drawn) / len(drawn))
    reps.sort()
    point = sum((diff[f] for f in ids), Fraction(0)) / len(ids)
    return {"ci_high": pct(reps, ci[1]), "ci_low": pct(reps, ci[0]), "ci_percentiles": [ci[0], ci[1]],
            "point": float(point), "point_exact": point, "purpose": purpose, "replicates": B, "units": len(ids),
            "units_per_stratum": {"natural": len(by[0]), "random": len(by[1])}}


def d1_stat(vals, doms_of, doms):
    out = []
    for d in doms:
        v = [x for x, y in zip(vals, doms_of) if y == d]
        out.append(sum(v) / len(v))
    return sum(out) / len(out)


def d1_boot(delta, doms_of, metric, purpose, ci):
    doms = D1_DOMS[metric]
    lists = [[x for x, y in zip(delta, doms_of) if y == d] for d in doms]
    r = rng(BOOTSTRAP_SEED, purpose)
    reps = []
    for _ in range(B):
        reps.append(sum(sum(r.choices(v, k=len(v))) / len(v) for v in lists) / len(lists))
    reps.sort()
    return {"ci_high": pct(reps, ci[1]), "ci_low": pct(reps, ci[0]), "ci_percentiles": [ci[0], ci[1]],
            "domains": list(doms), "point": d1_stat(delta, doms_of, doms), "purpose": purpose, "replicates": B,
            "units": len(delta)}


def item_boot(delta, purpose, ci):
    r = rng(BOOTSTRAP_SEED, purpose)
    n = len(delta)
    reps = sorted(sum(r.choices(delta, k=n)) / n for _ in range(B))
    return {"ci_high": pct(reps, ci[1]), "ci_low": pct(reps, ci[0]), "ci_percentiles": [ci[0], ci[1]],
            "point": sum(delta) / n, "purpose": purpose, "replicates": B, "units": n}


def d2c(rows):
    n = len(rows)
    mu = [math.fsum(r["scores"][l] for r in rows) / n for l in range(4)]
    cc = []
    for r in rows:
        sc = [r["scores"][l] - mu[l] for l in range(4)]
        a = r["answer_index"]
        cc.append(1 if sc[a] > max(v for l, v in enumerate(sc) if l != a) else 0)
    return sum(cc) / n, cc


def word(lo, hi, ds):
    if lo > 0 and all(d > 0 for d in ds):
        return "superior"
    if lo > -float(M_R) and all(d > -M_R for d in ds):
        return "non-inferior"
    if hi < -float(M_R) and all(d < -M_R for d in ds):
        return "inferior"
    return "inconclusive"


def stream_rows(seed, purpose_tpl, n, m, steps):
    """Protocol 5.3: permutations P_k joined; step s takes positions (s-1)m .. sm-1."""
    need = m * steps
    out, k = [], 1
    while len(out) < need:
        p = list(range(n))
        rng(seed, purpose_tpl.replace("<k>", str(k))).shuffle(p)
        out += p
        k += 1
    return [out[(s - 1) * m:s * m] for s in range(1, steps + 1)]


# ---------------------------------------------------------------------------------------------- evaluation units
class Eval:
    """One evaluation (DEV or TEST) of one model: per-unit values and the derived per-fact Scores."""

    def __init__(self, units, n_q, L, label):
        self.units = units
        L.eq("%s qa rows" % label, len(units["qa"]), 320 * n_q)
        bad_corr = sum(1 for r in units["qa"] if bool(r["correct"]) != is_correct(r["scores"], r["answer_index"]))
        L.eq("%s qa correct recomputed from the 4 scores (rows differing)" % label, bad_corr, 0)
        self.scores, den = fact_scores_from_qa(units["qa"])
        L.eq("%s questions per fact (facts with a count other than %d)" % (label, n_q),
             sum(1 for v in den.values() if v != n_q), 0)
        rec = units.get("scores")
        if rec is not None:
            L.eq("%s per-fact Score dict" % label, rec, {f: v for f, v in self.scores.items()})
        if "d2" in units:
            bad = sum(1 for r in units["d2"] if bool(r["correct"]) != is_correct(r["scores"], r["answer_index"]))
            L.eq("%s d2 correct recomputed from the 4 letter scores (rows differing)" % label, bad, 0)
            self.c = [1 if r["correct"] else 0 for r in units["d2"]]
            self.items = [r["item"] for r in units["d2"]]
            self.acc_c, self.cc = d2c(units["d2"])
        if "d1" in units:
            self.nll = [r["nll"] for r in units["d1"]]
            self.doms = [r["domain"] for r in units["d1"]]
            self.win = [(r["domain"], r["doc_id"]) for r in units["d1"]]
        if "cb" in units:
            bad = sum(1 for r in units["cb"] if bool(r["correct"]) != is_correct(r["scores"], r["answer_index"]))
            L.eq("%s cb correct recomputed (rows differing)" % label, bad, 0)
            self.cb, _ = fact_scores_from_qa(units["cb"])
            if units.get("scores_cb") is not None:
                L.eq("%s per-fact CB dict" % label, units["scores_cb"], self.cb)
        allc = {}
        for r in units["qa"]:
            allc[r["fact_id"]] = allc.get(r["fact_id"], True) and bool(r["correct"])
        self.allc = {f: Fraction(int(v)) for f, v in allc.items()}


def model_summary(ev, n_ev, b1, b2, unread, with_damage=True):
    s = {"acq1": acc(ev.scores, b1), "acq2": acc(ev.scores, b2), "acc_unread": acc(ev.scores, unread)}
    if with_damage:
        d = [a - b for a, b in zip(ev.nll, n_ev.nll)]
        dmg = {}
        for m, doms in list(D1_DOMS.items()) + [("D1-%s" % x, (x,)) for x in DOMAINS]:
            v = d1_stat(d, ev.doms, doms)
            dmg[m] = {"dnll": v, "ppl_degradation_pct": 100.0 * (math.exp(v) - 1.0)}
        e = [cn - ct for ct, cn in zip(ev.c, n_ev.c)]
        dmg["D2"] = {"acc_d2": sum(ev.c) / len(ev.c), "damage": sum(e) / len(e)}
        s["damage"] = dmg
        s["acc_d2"] = Fraction(sum(ev.c), len(ev.c))
        s["acc_c"] = ev.acc_c
        s["d2c"] = n_ev.acc_c - ev.acc_c
    return s


def n_summary(ev, b1, b2, learned, unread):
    s = {"acq1": acc(ev.scores, b1), "acq2": acc(ev.scores, b2), "acc_unread": acc(ev.scores, unread),
         "acc_learned": acc(ev.scores, learned), "acc_cb": acc(ev.cb, learned),
         "all_correct_learned": acc(ev.allc, learned), "fpr": acc(ev.allc, unread),
         "acc_d2": Fraction(sum(ev.c), len(ev.c)), "acc_c": ev.acc_c}
    for st in ("natural", "random"):
        s["acc_learned:%s" % st] = acc(ev.scores, [f for f in learned if stratum(f) == st])
        s["acc_unread:%s" % st] = acc(ev.scores, [f for f in unread if stratum(f) == st])
    lv = {}
    for m, doms in list(D1_DOMS.items()) + [("D1-%s" % x, (x,)) for x in DOMAINS]:
        lv[m] = d1_stat(ev.nll, ev.doms, doms)
    s["levels"] = lv
    return s


def pn_items(s):
    rng_ = {"acc_learned": (0.15, 0.35), "acc_learned:natural": (0.10, 0.40), "acc_learned:random": (0.10, 0.40),
            "acc_unread": (0.10, 0.40), "acc_cb": (0.15, 0.35)}
    items = {}
    for k, (lo, hi) in rng_.items():
        v = s[k]
        inside = Fraction(str(lo)) <= v <= Fraction(str(hi))
        items[k] = {"inside": inside, "range": [lo, hi], "value": v}
    return items, all(i["inside"] for i in items.values())


# ------------------------------------------------------------------------------------------------- split values
def split_values(split, L, models, n_ev, rag_ev, b1, b2, unread, rec):
    """Protocol 10.1-10.8 on one split. models[arm][seed] -> Eval of the end point (arm in F-stage1, A-stage1 and
    ARMS). rec = the recorded block (test_evaluation_result or dev_values). Returns the comparison words."""
    c95 = (2.5, 97.5)
    c_pri = (0.625, 99.375)
    allarms = ("F-stage1", "A-stage1") + ARMS
    seeds_scores = {a: {s: models[a][s].scores for s in SEEDS} for a in allarms}

    def avg_scores(a):
        return {f: sum((seeds_scores[a][s][f] for s in SEEDS), Fraction(0)) / 3 for f in seeds_scores[a]["101"]}

    avg = {a: avg_scores(a) for a in allarms}
    c_n = acc(n_ev.scores, b1)
    # values
    L.begin("%s values (10.1 R, rho; per-seed and seed-average Acq1, Acq2, unread)" % split)
    vals = rec["values"]
    for a in allarms:
        v = vals[a]
        for s in SEEDS:
            L.eq("%s %s seeds.%s" % (split, a, s), v["seeds"][s],
                 {"acc_unread": acc(seeds_scores[a][s], unread), "acq1": acc(seeds_scores[a][s], b1),
                  "acq2": acc(seeds_scores[a][s], b2)})
        L.eq("%s %s avg" % (split, a), v["avg"], {"acc_unread": acc(avg[a], unread), "acq1": acc(avg[a], b1),
                                                    "acq2": acc(avg[a], b2)})
        L.eq("%s %s comparable" % (split, a), v["comparable"], True)
        if a in ARMS:
            base = "A-stage1" if a == "A-seq" else "F-stage1"
            for s in SEEDS:
                L.eq("%s %s R.%s" % (split, a, s), v["R"][s], acc(seeds_scores[a][s], b1))
                num = acc(seeds_scores[a][s], b1) - c_n
                den = acc(seeds_scores[base][s], b1) - c_n
                exp = {"denominator": den, "float": float(num / den), "value": num / den} if den > 0 else None
                L.eq("%s %s rho.%s" % (split, a, s), v["rho"][s], exp if exp else "UNDEFINED")
            L.eq("%s %s R_avg" % (split, a), v["R_avg"], acc(avg[a], b1))
            num = acc(avg[a], b1) - c_n
            den = acc(avg[base], b1) - c_n
            L.eq("%s %s rho_avg" % (split, a), v["rho_avg"],
                 {"denominator": den, "float": float(num / den), "value": num / den})
    L.eq("%s N values" % split, vals["N"], {"acc_unread": acc(n_ev.scores, unread), "acq1": c_n,
                                            "acq2": acc(n_ev.scores, b2)})
    L.eq("%s RAG values" % split, vals["RAG"], {"acc_unread": acc(rag_ev.scores, unread),
                                                "acq1": acc(rag_ev.scores, b1), "acq2": acc(rag_ev.scores, b2)})
    L.end()

    # matching
    L.begin("%s matching (10.3)" % split)
    matched = {}
    fa2 = acc(avg["F-seq"], b2)
    for x in ("F-rep4", "F-rep1", "A-seq"):
        xa2 = acc(avg[x], b2)
        d = xa2 - fa2
        matched[x] = abs(d) <= MATCH_TOL
        L.eq("%s matching %s" % (split, x), rec["matching"][x],
             {"acq2_fseq": fa2, "acq2_x": xa2, "difference": d, "matched": matched[x], "tolerance": MATCH_TOL})
    L.eq("%s matching keys" % split, sorted(rec["matching"]), ["A-seq", "F-rep1", "F-rep4"])
    L.end()

    # primary family
    L.begin("%s primary family (10.2: 98.75%% intervals, words)" % split)
    words = {}
    fam = [("F-rep4", 1, "R"), ("F-rep1", 1, "R"), ("A-seq", 1, "R"), ("F-cons", 2, "Acq2")]
    L.eq("%s comparisons count" % split, len(rec["comparisons"]), 4)
    for i, (x, bt, metric) in enumerate(fam):
        ids = b1 if bt == 1 else b2
        diff = {f: avg[x][f] - avg["F-seq"][f] for f in ids}
        bs = fact_boot(diff, ids, "%s-F-seq:%s:%s:avg" % (x, split, metric), c_pri)
        ds = {s: acc(seeds_scores[x][s], ids) - acc(seeds_scores["F-seq"][s], ids) for s in SEEDS}
        if metric == "R" and not matched[x]:
            status, w = "MATCH_FAILED", None
        else:
            status, w = "COMPARED", word(bs["ci_low"], bs["ci_high"], list(ds.values()))
        words["%s-F-seq:%s" % (x, metric)] = w if w else status
        rc = rec["comparisons"][i]
        L.eq("%s %s-F-seq comparison" % (split, x), rc,
             {"X": x, "Y": "F-seq", "batch": bt, "bootstrap": bs, "delta_avg": bs["point_exact"],
              "delta_seeds": ds, "metric": metric, "status": status, "units": 120, "word": w})
        print("  %s %s-F-seq %s: delta %s (%.6f), interval [%.6f, %.6f], per-seed %s, %s %s" % (
            split, x, metric, bs["point_exact"], bs["point"], bs["ci_low"], bs["ci_high"],
            {s: str(d) for s, d in ds.items()}, status, w))
    L.end()

    # F-cons R (report only)
    L.begin("%s F-cons R (10.2, report only, 95%%)" % split)
    diff = {f: avg["F-cons"][f] - avg["F-seq"][f] for f in b1}
    bs = fact_boot(diff, b1, "F-cons-F-seq:%s:R:avg" % split, c95)
    L.eq("%s f_cons_r" % split, rec["f_cons_r"],
         {"R": {s: acc(seeds_scores["F-cons"][s], b1) for s in SEEDS}, "R_avg": acc(avg["F-cons"], b1),
          "difference_avg": bs,
          "difference_seeds": {s: acc(seeds_scores["F-cons"][s], b1) - acc(seeds_scores["F-seq"][s], b1)
                               for s in SEEDS},
          "sentence": SENT_CONS, "status": "COMPARED"})
    print("  %s R(F-cons) %s, R(F-cons)-R(F-seq) %s [%.6f, %.6f]" % (split, acc(avg["F-cons"], b1),
                                                                     bs["point_exact"], bs["ci_low"], bs["ci_high"]))
    L.end()

    # interference
    L.begin("%s interference (10.6)" % split)
    for a in ("F-stage1", "A-stage1"):
        diff = {f: avg[a][f] - n_ev.scores[f] for f in b2}
        exp = {"avg": fact_boot(diff, b2, "%s-N:%s:Acq2:avg" % (a, split), c95), "seeds": {}}
        for s in SEEDS:
            diff = {f: seeds_scores[a][s][f] - n_ev.scores[f] for f in b2}
            exp["seeds"][s] = fact_boot(diff, b2, "%s-N:%s:Acq2:%s" % (a, split, s), c95)
        L.eq("%s interference %s" % (split, a), rec["interference"][a], exp)
    L.end()

    # RAG comparison
    L.begin("%s RAG comparison (10.8)" % split)
    for a in ARMS:
        for bt, ids in ((1, b1), (2, b2)):
            diff = {f: avg[a][f] - rag_ev.scores[f] for f in ids}
            exp = {"avg": fact_boot(diff, ids, "%s-RAG:%s:Acq%d:avg" % (a, split, bt), c95), "seeds": {}}
            for s in SEEDS:
                diff = {f: seeds_scores[a][s][f] - rag_ev.scores[f] for f in ids}
                exp["seeds"][s] = fact_boot(diff, ids, "%s-RAG:%s:Acq%d:%s" % (a, split, bt, s), c95)
            L.eq("%s rag_comparison %s batch %d" % (split, a, bt), rec["rag_comparison"]["arms"][a][str(bt)], exp)
        L.eq("%s rag_comparison %s keys" % (split, a), sorted(rec["rag_comparison"]["arms"][a]), ["1", "2"])
    L.eq("%s rag_comparison sentence" % split, rec["rag_comparison"]["sentence"], SENT_RAG)
    L.end()

    # secondary damage
    L.begin("%s secondary damage (10.4: D1-all, D1-diff, D1-same, D2, D2c; 95%%)" % split)

    def dmg_block(xa, ya, xname, yname):
        """xa: {seed: Eval}; ya: {seed: Eval} or None for N."""
        out = {}
        for metric in ("D1-all", "D1-diff", "D1-same", "D2", "D2c"):
            per = {}
            for s in SEEDS:
                X = xa[s]
                Y = ya[s] if ya else n_ev
                if metric.startswith("D1"):
                    per[s] = [a - b for a, b in zip(X.nll, Y.nll)]
                elif metric == "D2":
                    per[s] = [(cn - cx) - ((cn - cy) if ya else 0) for cx, cy, cn in zip(X.c, Y.c, n_ev.c)]
                else:
                    per[s] = [(cn - cx) - ((cn - cy) if ya else 0) for cx, cy, cn in zip(X.cc, Y.cc, n_ev.cc)]
            avgd = [(a + b + c) / 3 for a, b, c in zip(per["101"], per["202"], per["303"])]
            res = {"seeds": {}}
            pur = "%s-%s:%s:%s:" % (xname, yname, split, metric)
            if metric.startswith("D1"):
                res["avg"] = d1_boot(avgd, n_ev.doms, metric, pur + "avg", c95)
                for s in SEEDS:
                    res["seeds"][s] = d1_boot(per[s], n_ev.doms, metric, pur + s, c95)
            else:
                res["avg"] = item_boot(avgd, pur + "avg", c95)
                for s in SEEDS:
                    res["seeds"][s] = item_boot(per[s], pur + s, c95)
            out[metric] = res
        return out

    sec = rec["secondary"]
    for a in ARMS:
        L.eq("%s secondary vs_N %s" % (split, a), sec["vs_N"][a], dmg_block(models[a], None, a, "N"))
    for a in ARMS[1:]:
        L.eq("%s secondary vs_F-seq %s" % (split, a), sec["vs_F-seq"][a],
             dmg_block(models[a], models["F-seq"], a, "F-seq"))
    for a in ("F-stage1", "A-stage1"):
        L.eq("%s secondary stage1_vs_N %s" % (split, a), sec["stage1_vs_N"][a], dmg_block(models[a], None, a, "N"))
    L.eq("%s secondary keys" % split, sorted(sec), ["stage1_vs_N", "vs_F-seq", "vs_N"])
    L.eq("%s secondary vs_N keys" % split, sorted(sec["vs_N"]), sorted(ARMS))
    L.eq("%s secondary vs_F-seq keys" % split, sorted(sec["vs_F-seq"]), sorted(ARMS[1:]))
    L.end()

    # d1_windows
    L.begin("%s d1_windows" % split)
    L.eq("%s d1_windows" % split, rec["d1_windows"], {d: n_ev.doms.count(d) for d in DOMAINS})
    L.end()
    return words, avg, seeds_scores


# ------------------------------------------------------------------------------------------------------------ main
def main():
    root, out_json = sys.argv[1], sys.argv[2]
    E = os.path.join(root, "metrix", "e2b")
    R = os.path.join(E, "results")
    L = Ledger()

    def load(p):
        with open(p, encoding="utf-8") as f:
            return json.load(f)

    print("METRIX-E2B termination check (data-auditor; protocol 12 step 13, protocol 14; RUNBOOK 6 item 2)")
    print("clone root:", root)
    print("python:", sys.version.split()[0])

    # ------------------------------------------------------------------ (1) reported_values: files and fields
    L.begin("(1) ARM_SPACE.json reported_values: files and fields")
    arm_space = load(os.path.join(E, "ARM_SPACE.json"))
    rv = arm_space["reported_values"]
    print("reported_values items:", len(rv))
    req = []  # (file, [fields]) ; field paths with '.'
    req.append(("gpu_trial/trial_record.json", ["parts", "device", "equality.E1", "equality.Z", "decision"]))
    req.append(("gpu_trial/gpu_clock.json", ["*"]))
    req.append(("results/step1_record.json", ["files", "batches", "leakage", "d1_dev", "device"]))
    req.append(("results/preflight_record.json", ["preflight"]))
    req.append(("results/n_dev_record.json", ["summary", "units", "pn"]))
    req.append(("results/rag_dev_record.json", ["summary", "retrieval", "units"]))
    runs_expected = []
    for s in SEEDS:
        runs_expected += ["F-stage1-%s" % s, "Z-%s" % s, "F-seq-%s" % s, "F-rep4-%s" % s, "F-rep1-%s" % s,
                          "F-cons-%s" % s, "A-stage1-%s" % s, "A-seq-%s" % s]
    for r in sorted(runs_expected):
        req.append(("results/runs/%s.json" % r, ["start", "checks", "stop", "evaluation", "cost", "draws", "z"]))
    req.append(("results/selection_freeze_record.json",
                ["statuses", "not_run", "equality", "early_stop", "dev_values", "test_checkpoints"]))
    req.append(("results/st10_record.json",
                ["files", "v1b_regeneration", "counts", "exclusions", "d1_test", "test_load"]))
    req.append(("results/test_evaluation_result.json",
                ["summaries", "units", "rag", "d1_windows", "values", "comparisons", "matching", "f_cons_r",
                 "secondary", "cost", "interference", "f_rep1_groups", "rag_comparison", "qualification", "final"]))
    req.append(("results/gpu_clock.json", ["*"]))
    req.append(("results/device_ledger.json", ["*"]))
    exp_records = sorted(glob.glob(os.path.join(R, "experiment_record_*.json")))
    for p in exp_records:
        req.append((os.path.relpath(p, E), ["template"]))
    n_fields = 0
    for rel, fields in req:
        p = os.path.join(E, rel)
        if not os.path.isfile(p):
            L.miss("file %s" % rel)
            continue
        try:
            d = load(p)
        except ValueError:
            L.miss("file %s (not valid JSON)" % rel)
            continue
        for fld in fields:
            n_fields += 1
            if fld == "*":
                L.true("%s parses" % rel, isinstance(d, dict) and len(d) > 0)
                continue
            cur, ok = d, True
            for part in fld.split("."):
                if isinstance(cur, dict) and part in cur:
                    cur = cur[part]
                else:
                    ok = False
                    break
            if not ok:
                L.miss("%s: %s" % (rel, fld))
            else:
                L._bump(False)
    L.eq("experiment records (steps 1-9 and steps 10-12)", len(exp_records), 2)
    L.eq("runs present (24 expected)", sorted(os.path.basename(p)[:-5] for p in
                                              glob.glob(os.path.join(R, "runs", "*.json"))), sorted(runs_expected))
    print("files checked:", len(req), "fields checked:", n_fields)
    print("metrix/e2b/audit/termination_check.*: the product of this check (this script, its stdout, .md, .json); "
          "not counted as missing")
    L.end()

    # ------------------------------------------------------------------ batches
    L.begin("batches (SPLIT_MANIFEST.json, step1_record.json)")
    sm = load(os.path.join(E, "SPLIT_MANIFEST.json"))
    b1, b2 = sm["batches"]["batch1"], sm["batches"]["batch2"]
    L.eq("batch1 sha256 (canonical JSON)", sm["batches"]["batch1_sha256"], canon_sha(b1))
    L.eq("batch2 sha256 (canonical JSON)", sm["batches"]["batch2_sha256"], canon_sha(b2))
    st1 = load(os.path.join(R, "step1_record.json"))
    L.eq("step1 batch1 list", st1["batches"]["lists"]["batch1"], list(b1))
    L.eq("step1 batch2 list", st1["batches"]["lists"]["batch2"], list(b2))
    L.eq("step1 batch1 sha", st1["batches"]["batch1"]["sha256"], canon_sha(b1))
    L.eq("step1 batch2 sha", st1["batches"]["batch2"]["sha256"], canon_sha(b2))
    L.eq("batch sizes", [len(b1), len(b2), len(set(b1) & set(b2))], [120, 120, 0])
    L.eq("batch strata (natural, random) per batch",
         [sum(1 for f in b1 if stratum(f) == "natural"), sum(1 for f in b2 if stratum(f) == "natural")], [60, 60])
    L.end()

    # ------------------------------------------------------------------ N DEV, RAG DEV
    L.begin("N DEV (n_dev_record.json: summary, PN)")
    nd = load(os.path.join(R, "n_dev_record.json"))
    n_dev = Eval(nd["units"], 2, L, "N DEV")
    all_f = list(n_dev.scores)
    unread = [f for f in all_f if f.startswith("E2-U-")]
    learned = [f for f in all_f if f.startswith("E2-L-")]
    L.eq("learned set = batch1 + batch2", sorted(learned), sorted(b1 + b2))
    L.eq("unread facts", len(unread), 80)
    ns = n_summary(n_dev, b1, b2, learned, unread)
    for k, v in ns.items():
        L.eq("N DEV summary.%s" % k, nd["summary"].get(k), v)
    items, holds = pn_items(ns)
    L.eq("N DEV pn", nd["pn"], {"holds": holds, "items": items})
    L.eq("N DEV st2", nd["st2"], "not triggered" if holds else nd["st2"])
    print("  N DEV: Acq1 %s, Acq2 %s, learned %s, unread %s, CB %s, PN holds %s" % (
        ns["acq1"], ns["acq2"], ns["acc_learned"], ns["acc_unread"], ns["acc_cb"], holds))
    L.end()

    L.begin("RAG DEV (rag_dev_record.json)")
    rd = load(os.path.join(R, "rag_dev_record.json"))
    rag_dev = Eval(rd["units"], 2, L, "RAG DEV")
    L.eq("RAG DEV summary", rd["summary"], {"acc_unread": acc(rag_dev.scores, unread), "acq1": acc(rag_dev.scores, b1),
                                            "acq2": acc(rag_dev.scores, b2),
                                            "facts": {"batch1": 120, "batch2": 120, "unread": 80},
                                            "missing": {"batch1": 0, "batch2": 0, "unread": 0}})
    L.eq("RAG DEV retrieval list = units.retrieval", rd["retrieval"], rd["units"]["retrieval"])
    ok = all(len(x["library"]) == 4 and len(set(x["library"])) == 4 and all(0 <= i < 240 for i in x["library"])
             for x in rd["retrieval"])
    L.true("RAG DEV retrieval: 4 distinct library indices in 0..239 per question", ok)
    L.eq("RAG DEV retrieval rows follow the qa rows", [(x["fact_id"], x["template_id"]) for x in rd["retrieval"]],
         [(x["fact_id"], x["template_id"]) for x in rd["units"]["qa"]])
    L.eq("RAG DEV state_sha256 = N", rd["state_sha256"], nd["state_sha256"])
    print("  RAG DEV: Acq1 %s, Acq2 %s, unread %s" % (acc(rag_dev.scores, b1), acc(rag_dev.scores, b2),
                                                      acc(rag_dev.scores, unread)))
    L.end()

    # ------------------------------------------------------------------ runs
    runs = {r: load(os.path.join(R, "runs", "%s.json" % r)) for r in runs_expected}
    stage_of = {"F-stage1": ("F-stage1", 1, "stage1"), "A-stage1": ("A-stage1", 1, "stage1"),
                "F-seq": ("F-seq.stage2", 2, "stage2"), "F-rep4": ("F-rep4.stage2", 2, "stage2"),
                "F-rep1": ("F-rep1.stage2", 2, "stage2"), "A-seq": ("A-seq.stage2", 2, "stage2"),
                "F-cons": ("F-cons.stage3", 3, "stage3"), "Z": ("Z", 2, "stage2")}
    parts_of = {"F-stage1": [["stage1", 8]], "A-stage1": [["stage1", 8]], "F-seq": [["stage2", 8]],
                "F-rep4": [["stage2", 4], ["replay", 4]], "F-rep1": [["stage2", 7], ["replay", 1]],
                "A-seq": [["stage2", 8]], "F-cons": [["stage3", 8]], "Z": [["stage2", 8]]}
    dev_eval = {}
    L.begin("runs: learning checks, switch, s*, reach status, a_0, E2/E3, streams, F-rep1 draws, cost, Z")
    order = ["F-stage1", "Z", "F-seq", "F-rep4", "F-rep1", "F-cons", "A-stage1", "A-seq"]
    for arm in order:
        for s in SEEDS:
            rn = "%s-%s" % (arm, s)
            d = runs[rn]
            stage, stno, part = stage_of[arm]
            L.eq("%s stage" % rn, d["stage"], stage)
            L.eq("%s seed" % rn, d["seed"], int(s))
            L.eq("%s s_max" % rn, d["s_max"], S_MAX[stage])
            L.eq("%s parts" % rn, d["parts"], parts_of[arm])
            # start
            if arm in ("F-stage1", "A-stage1"):
                a0_exp, sha_exp, src = ns["acq1"], nd["state_sha256"], None
            elif arm in ("F-seq", "F-rep4", "F-rep1", "Z"):
                src = runs["F-stage1-%s" % s]
            elif arm == "A-seq":
                src = runs["A-stage1-%s" % s]
            else:
                src = runs["F-seq-%s" % s]
            if src is not None:
                a0_exp = Fraction(src["stop"]["end_check"]["acq1" if stno == 3 else "acq2"])
                sha_exp = src["end"]["state_sha256"]
                eq = d["start"]["equality"]
                L.eq("%s E2" % rn, [eq["E2"]["holds"], eq["E2"]["saved"], eq["E2"]["reloaded"],
                                     eq["E2"]["checkpoint"]], [True, sha_exp, sha_exp, src["end"]["name"]])
                L.eq("%s E3" % rn, [eq["E3"]["holds"], eq["E3"]["expected"], eq["E3"]["start"]],
                     [True, sha_exp, sha_exp])
            L.eq("%s start.state_sha256 (E3)" % rn, d["start"]["state_sha256"], sha_exp)
            if arm != "Z":
                L.eq("%s start.a0" % rn, d["start"]["a0"], a0_exp)
            # stream / log
            nsteps = d["stop"]["steps_run"]
            L.eq("%s log length = steps_run" % rn, len(d["log"]), nsteps)
            sd = int(s)
            pur = {"stage1": "e2:stage1:order:<k>", "stage2": "e2:stage2:order:<k>",
                   "stage3": "e2:stage3:order:<k>", "replay": "e2:replay:batch1:<k>"}
            bname = {"stage1": "batch1", "stage2": "batch2", "stage3": "batch1", "replay": "batch1"}
            streams = [(bname[p], stream_rows(sd, pur[p], 120, m, nsteps)) for p, m in parts_of[arm]]
            exp_rows = [[[bn, i] for bn, st in streams for i in st[q]] for q in range(nsteps)]
            L.eq("%s training rows per step (protocol 5.3 streams)" % rn, [l["rows"] for l in d["log"]], exp_rows)
            L.eq("%s log steps" % rn, [l["step"] for l in d["log"]], list(range(1, nsteps + 1)))
            # draws
            if arm in ("F-rep1", "F-rep4"):
                cnt = [0] * 120
                for q in range(nsteps):
                    for i in streams[1][1][q]:
                        cnt[i] += 1
                L.eq("%s draws per batch-1 fact" % rn, d["draws"], {b1[i]: cnt[i] for i in range(120)})
            else:
                L.eq("%s draws" % rn, d["draws"], None)
            # checks
            checks = d["checks"]
            for c in checks:
                sc = c["scores"]
                bs = c["batches"]
                ids = (b1 if "batch1" in bs else []) + (b2 if "batch2" in bs else [])
                L.eq("%s check %s@%d fact set" % (rn, c["check_kind"], c["step"]), sorted(sc), sorted(ids))
                if "batch1" in bs:
                    L.eq("%s check %s@%d Acq1" % (rn, c["check_kind"], c["step"]), c["acq1"],
                         acc({f: Fraction(v) for f, v in sc.items()}, b1))
                if "batch2" in bs:
                    L.eq("%s check %s@%d Acq2" % (rn, c["check_kind"], c["step"]), c["acq2"],
                         acc({f: Fraction(v) for f, v in sc.items()}, b2))
            if arm == "Z":
                L.eq("%s fixed checks" % rn, [(c["step"], c["check_kind"], c["batches"]) for c in checks],
                     [(6, "coarse", ["batch1", "batch2"]), (12, "coarse", ["batch1", "batch2"]),
                      (18, "coarse", ["batch1", "batch2"])])
                L.eq("%s steps_run" % rn, nsteps, 30)
                L.eq("%s learning_rate" % rn, d["learning_rate"], 0.0)
                ref = runs["F-stage1-%s" % s]
                refsc = {}
                for c in ref["checks"]:
                    if c["step"] == ref["stop"]["s_star"] and c["check_kind"] in ("fine", "other"):
                        refsc.update(c["scores"])
                L.eq("%s reference_check" % rn, d["z"]["reference_check"],
                     {"run": "F-stage1-%s" % s, "step": ref["stop"]["s_star"]})
                ii = []
                for c in checks:
                    L.eq("%s Z per-fact Score equal to the stage-1 end check @%d" % (rn, c["step"]), c["scores"], refsc)
                    zc = c["z_compare"]
                    une = 0
                    for g in ("batch1", "batch2"):
                        pq = zc["groups"][g]["per_question"]
                        u = sum(1 for x in pq if not x["equal"])
                        une += u
                        L.eq("%s Z @%d %s questions/unequal" % (rn, c["step"], g),
                             [zc["groups"][g]["questions"], zc["groups"][g]["unequal"]], [len(pq), u])
                        L.eq("%s Z @%d %s question count" % (rn, c["step"], g), len(pq), 240)
                    L.eq("%s Z @%d totals" % (rn, c["step"]), [zc["questions"], zc["unequal"]], [480, une])
                    ii.append({"max_abs_diff": zc["max_abs_diff"], "questions": 480, "step": c["step"], "unequal": une})
                L.eq("%s z.ii" % rn, d["z"]["ii"], ii)
                holds = all(x["unequal"] == 0 and x["max_abs_diff"] == 0.0 for x in ii) and d["z"]["i"]["holds"] \
                    and not d["z"]["i"]["unequal"]
                L.eq("%s z.holds (i and ii)" % rn, d["z"]["holds"], holds)
                L.eq("%s z.problems" % rn, d["z"]["problems"], [])
                L.eq("%s cost steps / sentences" % rn, [d["cost"]["steps"], d["cost"]["sentences"],
                                                       d["cost"]["new_sentences"]], [30, 240, 240])
                L.eq("%s cost gpu_seconds_checks = sum of check seconds" % rn, d["cost"]["gpu_seconds_checks"],
                     sum(c["event_seconds"] for c in checks))
                continue
            # expected schedule (protocol 6.2, 6.3)
            T = THRESH[stno]
            a0 = Fraction(d["start"]["a0"])
            target = "acq1" if stno in (1, 3) else "acq2"
            tb = "batch1" if target == "acq1" else "batch2"
            ob = "batch2" if tb == "batch1" else "batch1"
            smax = S_MAX[stage]
            exp_seq, status, reason, sstar, switch = [], None, None, None, None
            vals_by = {}
            for c in checks:
                if c["check_kind"] in ("coarse", "fine"):
                    vals_by[(c["step"], c["check_kind"])] = Fraction(c[target])
            if a0 >= STOP:
                status, sstar, switch = "REACHED", 0, None
            else:
                q = 0
                if a0 >= T:
                    switch = 0
                else:
                    q = 6
                    while q <= smax:
                        exp_seq.append((q, "coarse"))
                        a = vals_by.get((q, "coarse"))
                        if a is None:
                            break
                        if a >= STOP:
                            status, reason, sstar = "NOT_REACHED", "COARSE_JUMP", q
                            break
                        if a >= T:
                            switch = q
                            break
                        q += 6
                if switch is not None and status is None:
                    q = switch + 1
                    while q <= smax:
                        exp_seq.append((q, "fine"))
                        a = vals_by.get((q, "fine"))
                        if a is None:
                            break
                        if a >= STOP:
                            status, sstar = "REACHED", q
                            break
                        q += 1
                if status is None:
                    status, reason = "NOT_REACHED", "NEVER"
                if status == "REACHED":
                    exp_seq.append((sstar, "other"))
            L.eq("%s check schedule (steps, kinds)" % rn, [(c["step"], c["check_kind"]) for c in checks],
                 [(q, k) for q, k in exp_seq])
            kb = {"coarse": ["batch1", "batch2"], "fine": [tb], "other": [ob]}
            L.eq("%s check batches" % rn, [c["batches"] for c in checks], [kb[k] for _, k in exp_seq])
            sw_exp = []
            for q, k in exp_seq:
                if k == "coarse":
                    sw_exp.append(switch if (switch is not None and q == switch) else None)
                elif k == "fine":
                    sw_exp.append(switch)
                else:
                    sw_exp.append("-")
            L.eq("%s switch_step_after per check" % rn, [c.get("switch_step_after", "-") for c in checks], sw_exp)
            st = d["stop"]
            L.eq("%s stop.status" % rn, st["status"], status)
            L.eq("%s stop.outcome" % rn, st["outcome"], status)
            L.eq("%s stop.reason" % rn, st["reason"], reason)
            L.eq("%s stop.s_star" % rn, st["s_star"], sstar)
            L.eq("%s stop.stop_step" % rn, st["stop_step"], sstar)
            L.eq("%s stop.steps_run" % rn, st["steps_run"], sstar)
            L.eq("%s stop.switch_step" % rn, st["switch_step"], switch)
            L.eq("%s stop.threshold" % rn, st["threshold"], T)
            L.eq("%s stop.stop_level" % rn, st["stop_level"], STOP)
            L.eq("%s stop.s_max" % rn, st["s_max"], smax)
            L.eq("%s stop.target" % rn, [st["target"], st["target_batch"]],
                 ["Acq1" if target == "acq1" else "Acq2", tb])
            fine_end = [c for c in checks if c["step"] == sstar and c["check_kind"] == "fine"][0]
            oth = [c for c in checks if c["step"] == sstar and c["check_kind"] == "other"][0]
            a_end = Fraction(fine_end[target])
            L.eq("%s stop.a_s_star / a_stop" % rn, [st["a_s_star"], st["a_stop"]], [a_end, a_end])
            ec = {"acq1": Fraction((fine_end if target == "acq1" else oth)["acq1"]),
                  "acq2": Fraction((fine_end if target == "acq2" else oth)["acq2"])}
            L.eq("%s stop.end_check" % rn, st["end_check"],
                 {"acq1": ec["acq1"], "acq2": ec["acq2"], "check_kind": "end-point", "composed_of": ["fine", "other"],
                  "step": sstar})
            L.eq("%s end" % rn, [d["end"]["name"], d["end"]["step"], d["end"]["state_sha256"]],
                 ["%s@%d" % (rn, sstar), sstar, d["checkpoints"][-1]["state_sha256"]])
            # full DEV evaluation at s*
            ev = d["evaluation"]
            L.eq("%s evaluation.step" % rn, ev["step"], sstar)
            L.eq("%s evaluation.check_values" % rn, ev["check_values"], ec)
            E_ = Eval(ev["units"], 2, L, "%s DEV" % rn)
            L.eq("%s DEV windows = N DEV windows" % rn, E_.win, n_dev.win)
            L.eq("%s DEV d2 items = N DEV items" % rn, E_.items, n_dev.items)
            sm_ = model_summary(E_, n_dev, b1, b2, unread)
            L.eq("%s evaluation.summary" % rn, ev["summary"], sm_)
            L.eq("%s evaluation.full_minus_check" % rn, ev["full_minus_check_report_only"],
                 {"acq1": sm_["acq1"] - ec["acq1"], "acq2": sm_["acq2"] - ec["acq2"]})
            dev_eval[rn] = E_
            # cost (10.5)
            co = d["cost"]
            m2 = dict(parts_of[arm])
            exp_cost = {"steps": sstar, "sentences": 8 * sstar,
                        "new_sentences": sstar * m2.get("stage2", 0), "replay_sentences": sstar * m2.get("replay", 0),
                        "stage1_sentences": sstar * m2.get("stage1", 0), "stage3_sentences": sstar * m2.get("stage3", 0),
                        "gpu_seconds_checks": sum(c["event_seconds"] for c in checks),
                        "gpu_seconds_evaluation": d["timing"]["evaluation"], "gpu_seconds_reload": d["timing"]["reload"],
                        "gpu_seconds_save": d["timing"]["save"],
                        "gpu_seconds_train_and_checks": sum(c["event_seconds"] for c in checks)
                        + d["timing"]["wall_seconds_training"]}
            L.eq("%s cost" % rn, co, exp_cost)
            print("  %-14s a0 %-8s switch %-4s s* %-4s %-8s end Acq1 %-8s Acq2 %-8s GPU s %.3f" % (
                rn, str(a0), switch, sstar, status, ec["acq1"], ec["acq2"], co["gpu_seconds_train_and_checks"]))
    L.end()

    # ------------------------------------------------------------------ selection freeze record
    L.begin("selection freeze record (statuses, not_run, equality, early_stop, forgetting, runs, draws, TEST list)")
    sf = load(os.path.join(R, "selection_freeze_record.json"))
    arm_runs = {"F-stage1": ["F-stage1"], "A-stage1": ["A-stage1"], "F-seq": ["F-stage1", "F-seq"],
                "F-rep4": ["F-stage1", "F-rep4"], "F-rep1": ["F-stage1", "F-rep1"],
                "F-cons": ["F-stage1", "F-seq", "F-cons"], "A-seq": ["A-stage1", "A-seq"]}
    comparable = {}
    for a, rl in arm_runs.items():
        seeds_ = {}
        for s in SEEDS:
            st_ = "REACHED" if all(runs["%s-%s" % (x, s)]["stop"]["status"] == "REACHED" for x in rl) else "NOT_REACHED"
            seeds_[s] = {"runs": ["%s-%s" % (x, s) for x in rl], "status": st_}
        comparable[a] = all(v["status"] == "REACHED" for v in seeds_.values())
        L.eq("statuses %s" % a, sf["statuses"][a], {"comparable": comparable[a], "seeds": seeds_})
    L.eq("statuses Z", sf["statuses"]["Z"], {"seeds": {s: {"holds": runs["Z-%s" % s]["z"]["holds"], "status": "DONE"}
                                                       for s in SEEDS}})
    L.eq("not_run", sf["not_run"], [])
    L.eq("early_stop", sf["early_stop"], {"arm_early_end": [], "final": None, "final_status": None, "message": None,
                                          "stop": None, "trigger": None})
    # equality
    seg8 = []
    dur = []
    for arm in ("Z", "F-seq", "F-rep4", "F-rep1", "F-cons", "A-seq"):
        for s in SEEDS:
            rn = "%s-%s" % (arm, s)
            e3 = runs[rn]["start"]["equality"]["E3"]
            src = {"F-cons": "F-seq", "A-seq": "A-stage1"}.get(arm, "F-stage1")
            exp_sha = runs["%s-%s" % (src, s)]["end"]["state_sha256"]
            seg8.append({"check": "E3", "expected": exp_sha, "holds": True, "run": rn, "start": runs[rn]["start"]["state_sha256"],
                         "start_record": "metrix/e2b/results/runs/%s-%s.json" % (src, s)})
            L.true("%s E3 start == expected" % rn, e3["start"] == exp_sha == runs[rn]["start"]["state_sha256"])
    L.eq("equality.segment8", sf["equality"]["segment8"], seg8)
    L.eq("equality.problems", sf["equality"]["problems"], [])
    for e in sf["equality"]["during_run"]:
        ok = e["holds"] is True and ((e["check"] == "E2" and e["saved"] == e["reloaded"]) or
                                     (e["check"] == "E3" and e["start"] == e["expected"]))
        L.true("during_run %s %s holds and values equal" % (e["check"], e["run"]), ok)
        if e["check"] == "E2":
            rn_ck, step = e["checkpoint"].split("@")
            L.eq("during_run E2 %s saved = checkpoint sha" % e["run"], e["saved"], runs[rn_ck]["end"]["state_sha256"])
    L.eq("during_run entries (E2 per reload, E3 per run, E2 Z reference)", len(sf["equality"]["during_run"]),
         18 * 2 + 3)
    # forgetting ST25
    s1 = {s: Fraction(runs["F-stage1-%s" % s]["stop"]["end_check"]["acq1"]) for s in SEEDS}
    fs = {s: Fraction(runs["F-seq-%s" % s]["stop"]["end_check"]["acq1"]) for s in SEEDS}
    mean_f = sum((s1[s] - fs[s] for s in SEEDS), Fraction(0)) / 3
    L.eq("forgetting (ST25)", {k: v for k, v in sf["forgetting"].items() if k != "what"},
         {"bound": Fraction(1, 10), "fseq_end_check_acq1": fs, "holds": mean_f >= Fraction(1, 10), "mean": mean_f,
          "stage1_end_check_acq1": s1})
    print("  ST25 forgetting mean %s (bound 1/10) -> %s" % (mean_f, "not triggered" if mean_f >= Fraction(1, 10) else "TRIGGERED"))
    # runs summary
    for rn, d in runs.items():
        x = sf["runs"][rn]
        L.eq("sf runs %s record_sha256" % rn, x["record_sha256"], sha_file(os.path.join(R, "runs", rn + ".json")))
        exp = {"arm": d["arm"], "end": d["end"], "outcome": d["stop"].get("outcome"), "seed": d["seed"],
               "stage": d["stage"], "status": d["stop"].get("status"), "steps": d["stop"]["steps_run"],
               "record": "metrix/e2b/results/runs/%s.json" % rn,
               "end_check": None if d["stop"].get("end_check") is None else
               {"acq1": d["stop"]["end_check"]["acq1"], "acq2": d["stop"]["end_check"]["acq2"],
                "step": d["stop"]["end_check"]["step"]}}
        L.eq("sf runs %s" % rn, {k: v for k, v in x.items() if k != "record_sha256"}, exp)
    L.eq("sf runs keys", sorted(sf["runs"]), sorted(runs_expected))
    L.eq("sf draws", sf["draws"], {s: runs["F-rep1-%s" % s]["draws"] for s in SEEDS})
    # TEST list (protocol 9)
    tl = []
    for arm in ("F-stage1",) + ARMS + ("A-stage1",):
        for s in SEEDS:
            d = runs["%s-%s" % (arm, s)]
            tl.append((arm, "%s-%s" % (arm, s), int(s), d["end"]["step"], d["end"]["state_sha256"]))
    rec_tl = sorted((x["arm"], x["run"], x["seed"], x["step"], x["state_sha256"]) for x in sf["test_checkpoints"])
    L.eq("TEST list (21 checkpoints: arm, run, seed, step, state_sha256)", [list(x) for x in rec_tl],
         [list(x) for x in sorted(tl)])
    L.eq("sf n_state_sha256", sf["n_state_sha256"], nd["state_sha256"])
    L.eq("sf rag summary", sf["rag"]["summary"], rd["summary"])
    L.end()

    # ------------------------------------------------------------------ cost (10.5)
    def arm_cost(a):
        out = {"seeds": {}}
        keys = ["gpu_seconds_evaluation", "gpu_seconds_reload", "gpu_seconds_save", "gpu_seconds_train_and_checks",
                "new_sentences", "replay_sentences", "sentences", "stage3_sentences", "steps"]
        for s in SEEDS:
            rl = ["F-seq-%s" % s, "F-cons-%s" % s] if a == "F-cons" else ["%s-%s" % (a, s)]
            v = {k: sum(runs[r]["cost"][k] for r in rl) for k in keys}
            for k in ("new_sentences", "replay_sentences", "sentences", "stage3_sentences", "steps"):
                v[k] = int(v[k])
            v["stages"] = rl
            out["seeds"][s] = v
        out["mean"] = {k: sum(out["seeds"][s][k] for s in SEEDS) / 3 for k in keys}
        for k in ("new_sentences", "replay_sentences", "sentences", "stage3_sentences", "steps"):
            out["mean"][k] = float(out["mean"][k])
        return out

    L.begin("cost (10.5), selection freeze record and TEST result")
    for a in ARMS:
        c = arm_cost(a)
        L.eq("sf cost %s" % a, sf["cost"][a], c)
        L.eq("sf dev_values cost %s" % a, sf["dev_values"]["cost"][a], c)
        print("  cost %-7s steps %s mean %.4f; GPU s (train+checks) %s mean %.3f" % (
            a, [c["seeds"][s]["steps"] for s in SEEDS], c["mean"]["steps"],
            ["%.3f" % c["seeds"][s]["gpu_seconds_train_and_checks"] for s in SEEDS],
            c["mean"]["gpu_seconds_train_and_checks"]))
    L.end()

    # ------------------------------------------------------------------ DEV quantities (selection freeze)
    dv = sf["dev_values"]
    models_dev = {}
    for a in ("F-stage1", "A-stage1") + ARMS:
        models_dev[a] = {s: dev_eval["%s-%s" % (a, s)] for s in SEEDS}
    L.begin("DEV dev_values header")
    L.eq("dev_values split", dv["split"], "DEV")
    L.end()
    words_dev, _, dev_seeds = split_values("DEV", L, models_dev, n_dev, rag_dev, b1, b2, unread, dv)
    L.begin("DEV F-rep1 groups (10.7)")
    for s in SEEDS:
        dr = runs["F-rep1-%s" % s]["draws"]
        sc = dev_seeds["F-rep1"][s]
        grp = {}
        for name, sel in (("never", lambda n: n == 0), ("at_least_once", lambda n: n >= 1),
                          ("count_0", lambda n: n == 0), ("count_1", lambda n: n == 1), ("count_2", lambda n: n == 2)):
            ids = [f for f in b1 if sel(dr[f])]
            grp[name] = {"acq1": acc(sc, ids) if ids else "EMPTY", "facts": len(ids)}
        L.eq("DEV f_rep1_groups %s" % s, dv["f_rep1_groups"][s], grp)
    L.end()

    # ------------------------------------------------------------------ TEST
    L.begin("TEST details files, models, state_sha256")
    tr = load(os.path.join(R, "test_evaluation_result.json"))
    td = {}
    for name, u in tr["units"].items():
        p = os.path.join(root, u["file"])
        L.eq("TEST units %s sha256" % name, u["sha256"], sha_file(p))
        td[name] = load(p)
        L.eq("TEST details %s model/kind" % name, [td[name]["model"], td[name]["kind"]], [name, "test_details"])
        L.eq("TEST details %s parts" % name, sorted(u["parts"]),
             sorted(k for k in td[name]["units"] if k in ("qa", "cb", "d1", "d2")))
    tc = {"%s@%d" % (x["run"], x["step"]): x["state_sha256"] for x in sf["test_checkpoints"]}
    exp_models = sorted(list(tc) + ["N", "RAG"])
    L.eq("TEST models evaluated (N, RAG and the TEST list)", sorted(tr["models"]), exp_models)
    L.eq("TEST details files", sorted(os.path.basename(p)[:-5] for p in glob.glob(os.path.join(R, "test_details", "*.json"))),
         exp_models)
    for k, v in tc.items():
        L.eq("TEST model %s state_sha256" % k, tr["models"][k]["state_sha256"], v)
    L.eq("TEST N/RAG state_sha256", [tr["models"]["N"]["state_sha256"], tr["models"]["RAG"]["state_sha256"]],
         [nd["state_sha256"], nd["state_sha256"]])
    mk = load(os.path.join(R, "test_evaluation_marker.json"))
    L.eq("TEST marker models = result models (state_sha256)", {k: v["state_sha256"] for k, v in mk["models"].items()},
         {k: v["state_sha256"] for k, v in tr["models"].items()})
    L.end()

    L.begin("TEST per-model summaries (from test_details per-unit values)")
    n_test = Eval(td["N"]["units"], 3, L, "N TEST")
    rag_test = Eval(td["RAG"]["units"], 3, L, "RAG TEST")
    nts = n_summary(n_test, b1, b2, learned, unread)
    L.eq("TEST summary N", tr["summaries"]["N"], nts)
    L.eq("TEST summary RAG", tr["summaries"]["RAG"], {"acc_unread": acc(rag_test.scores, unread),
                                                      "acq1": acc(rag_test.scores, b1), "acq2": acc(rag_test.scores, b2)})
    L.eq("TEST rag", tr["rag"], {"acc_unread": acc(rag_test.scores, unread), "acq1": acc(rag_test.scores, b1),
                                 "acq2": acc(rag_test.scores, b2),
                                 "retrieval_per_question": "results/test_details/RAG.json"})
    ret = td["RAG"]["units"]["retrieval"]
    L.eq("TEST RAG retrieval rows", len(ret), 960)
    L.true("TEST RAG retrieval: 4 distinct library indices in 0..239", all(
        len(x["library"]) == 4 and len(set(x["library"])) == 4 and all(0 <= i < 240 for i in x["library"]) for x in ret))
    L.eq("TEST RAG retrieval rows follow the qa rows", [(x["fact_id"], x["template_id"]) for x in ret],
         [(x["fact_id"], x["template_id"]) for x in td["RAG"]["units"]["qa"]])
    test_eval = {}
    for k in tc:
        ev = Eval(td[k]["units"], 3, L, "%s TEST" % k)
        L.eq("%s TEST windows = N TEST windows" % k, ev.win, n_test.win)
        L.eq("%s TEST d2 items = N TEST items" % k, ev.items, n_test.items)
        L.eq("TEST summary %s" % k, tr["summaries"][k], model_summary(ev, n_test, b1, b2, unread))
        test_eval[k] = ev
    L.eq("TEST summaries keys", sorted(tr["summaries"]), exp_models)
    L.end()

    models_test = {}
    for a in ("F-stage1", "A-stage1") + ARMS:
        models_test[a] = {}
        for s in SEEDS:
            d = runs["%s-%s" % (a, s)]
            models_test[a][s] = test_eval["%s@%d" % (d["run"], d["end"]["step"])]
    words_test, avg_test, test_seeds = split_values("TEST", L, models_test, n_test, rag_test, b1, b2, unread, tr)

    L.begin("TEST F-rep1 groups (10.7)")
    for s in SEEDS:
        dr = runs["F-rep1-%s" % s]["draws"]
        sc = test_seeds["F-rep1"][s]
        grp = {}
        for name, sel in (("never", lambda n: n == 0), ("at_least_once", lambda n: n >= 1),
                          ("count_0", lambda n: n == 0), ("count_1", lambda n: n == 1), ("count_2", lambda n: n == 2)):
            ids = [f for f in b1 if sel(dr[f])]
            grp[name] = {"acq1": acc(sc, ids) if ids else "EMPTY", "facts": len(ids)}
        L.eq("TEST f_rep1_groups %s" % s, tr["f_rep1_groups"][s], grp)
        print("  F-rep1 %s TEST groups: %s" % (s, {k: (str(v["acq1"]), v["facts"]) for k, v in grp.items()}))
    L.end()

    L.begin("TEST cost (10.5)")
    for a in ARMS:
        L.eq("TEST cost %s" % a, tr["cost"][a], arm_cost(a))
    L.end()

    L.begin("TEST qualification (11.1 T1, T3) and final status (11.3)")
    diff = {f: avg_test["F-stage1"][f] - n_test.scores[f] for f in b1}
    t1 = fact_boot(diff, b1, "F-stage1-N:TEST:Acq1:avg", (2.5, 97.5))
    t1_holds = t1["ci_low"] >= 0.30
    L.eq("T1", tr["qualification"]["T1"], {"bootstrap": t1, "holds": t1_holds, "lower_min": 0.3})
    items, t3 = pn_items(nts)
    L.eq("T3", tr["qualification"]["T3"], {"holds": t3, "items": items})
    fam_words = {k: v for k, v in words_test.items()}
    has_word = any(v in ("superior", "non-inferior", "inferior", "inconclusive") for v in fam_words.values())
    if not (t1_holds and t3):
        final = "PIPELINE_NOT_QUALIFIED"
    elif has_word:
        final = "PASS"
    elif any(v == "NOT_REACHED" for v in fam_words.values()):
        final = "NOT_REACHED"
    else:
        final = "MATCH_FAILED"
    L.eq("final", tr["final"], {"final_status": final, "words": fam_words})
    exp10 = [load(p) for p in exp_records if "steps10-12" in p]
    if exp10:
        L.eq("experiment record steps 10-12 Status", exp10[0]["template"]["Status"], final)
        L.eq("experiment record steps 10-12 Actual.final", exp10[0]["template"]["Actual"]["final"],
             {"final_status": final, "words": fam_words})
    print("  T1: delta %s (%.6f), 95%% [%.6f, %.6f], lower >= 0.30: %s" % (t1["point_exact"], t1["point"],
                                                                          t1["ci_low"], t1["ci_high"], t1_holds))
    print("  T3: %s holds %s" % ({k: str(v["value"]) for k, v in items.items()}, t3))
    print("  words: %s" % fam_words)
    print("  final status (recomputed): %s" % final)
    L.end()

    # ------------------------------------------------------------------ D1 TEST exclusions (ST10)
    L.begin("D1 TEST: kept, excluded, excluded positions (st10_record, d1_windows, audit file, per-unit ids)")
    s10 = load(os.path.join(R, "st10_record.json"))
    au = load(os.path.join(E, "audit", "st10_d1_test_exclusions.json"))
    auc = load(os.path.join(E, "audit", "st10_test_counts.json"))
    # positions of the kept windows from the per-unit ids of every TEST model with D1 (all equal; N used)
    kept_pos = {d: [] for d in DOMAINS}
    for dom, doc in n_test.win:
        p = doc.split("-")
        L.true("TEST D1 doc id form <domain>-test-<position> (%s)" % dom, len(p) == 3 and p[0] == dom and p[1] == "test")
        kept_pos[dom].append(int(p[2]))
    rows_all = list(range(125, 200))
    dom_exp = {}
    for d in DOMAINS:
        kp = kept_pos[d]
        L.true("TEST D1 %s kept positions in file order and inside 125..199" % d,
               kp == sorted(kp) and all(125 <= x <= 199 for x in kp) and len(set(kp)) == len(kp))
        exc = [x for x in rows_all if x not in set(kp)]
        dom_exp[d] = {"excluded": len(exc), "excluded_positions": exc, "kept": len(kp), "rows": 75}
        rec = s10["d1_test"]["domains"][d]
        L.eq("st10 d1_test %s (rows, kept, excluded, positions)" % d,
             {k: rec[k] for k in ("excluded", "excluded_positions", "kept", "rows")}, dom_exp[d])
        L.eq("st10 d1_test %s reasons keys = excluded positions" % d, sorted(int(k) for k in rec["excluded_reasons"]),
             dom_exp[d]["excluded_positions"])
        L.true("st10 d1_test %s reasons are L8 or L6" % d, all(v in ("L8", "L6") for v in rec["excluded_reasons"].values()))
        L.eq("audit file %s = st10 record" % d, au["domains"][d], rec)
        L.eq("d1_windows %s (TEST result)" % d, tr["d1_windows"][d], len(kp))
        L.true("%s kept >= 60 (ST10)" % d, len(kp) >= 60)
        L.eq("st10 exclusions.D1 %s" % d, s10["exclusions"]["D1"][d], len(exc))
        v1b = s10["v1b_regeneration"]["v1b_d1_test_positions"][d]
        L.true("v1b D1 TEST rows (%s: %s) disjoint from 125..199" % (d, v1b), v1b[1] < 125 and v1b[0] >= 0)
        print("  D1 TEST %-8s rows 75 kept %d excluded %d positions %s" % (d, len(kp), len(exc), exc))
    for k, ev in test_eval.items():
        L.eq("%s D1 TEST windows = N's" % k, ev.win, n_test.win)
    L.eq("st10 d1_test kept_total", s10["d1_test"]["kept_total"], sum(len(v) for v in kept_pos.values()))
    L.eq("st10 d1_test minimum / positions", [s10["d1_test"]["minimum"], s10["d1_test"]["positions"]], [60, [125, 199]])
    L.eq("audit general_test sha = st10 file sha = marker sha",
         [au["general_test_sha256"], auc["general_test_sha256"], mk["test_files_sha256"]["general_test.jsonl"]],
         [s10["files"]["general_test.jsonl"]] * 3)
    L.eq("audit d2_test sha = st10 = marker", [auc["d2_test_sha256"], mk["test_files_sha256"]["d2_test.jsonl"]],
         [s10["files"]["d2_test.jsonl"]] * 2)
    L.eq("L6 / L8 TEST counts: Executor = auditor = 0", [s10["counts"]["L6"], s10["counts"]["L8"], auc["L6"], auc["L8"]],
         [{"D1": 0, "D2": 0}] * 4)
    L.eq("L3a-L5 TEST counts", [s10["counts"][k] for k in ("L3a", "L3b", "L4", "L5")], [0, 0, 0, 0])
    L.eq("v1b regeneration equal to the v1b records", s10["v1b_regeneration"]["equal_to_v1b_records"], True)
    L.eq("v1b regeneration sha256", s10["v1b_regeneration"]["sha256"],
         {"d2_test.jsonl": "d55fae41f9c544fc60fb593a99538b46b8d95da18daab855735b9e1f8a4841d5",
          "general_test.jsonl": "cbbc5b567f8b22be89adfcffb4187808bffa54feeb8a5553978dceca2061d2f5"})
    L.eq("D2 TEST items (700)", len(n_test.items), 700)
    L.eq("TEST marker st10_record_sha256", mk["st10_record_sha256"], sha_file(os.path.join(R, "st10_record.json")))
    L.end()

    # ------------------------------------------------------------------ GPU trial (segment T; not evidence)
    L.begin("GPU trial (segment T, not evidence): E1, E2, Z, decision, memory, time")
    trr = load(os.path.join(E, "gpu_trial", "trial_record.json"))
    tgc = load(os.path.join(E, "gpu_trial", "gpu_clock.json"))
    e1 = trr["equality"]["E1"]
    L.eq("trial E1 holds and with_checks == without_checks", [e1["holds"], e1["with_checks"]], [True, e1["without_checks"]])
    for i, e in enumerate(trr["equality"]["E2"]):
        L.eq("trial E2[%d] holds, saved == reloaded" % i, [e["holds"], e["saved"]], [True, e["reloaded"]])
    z = trr["equality"]["Z"]
    L.eq("trial Z holds", [z["holds"], z["i"]["holds"], z["i"]["unequal"]] + [x["unequal"] for x in z["ii"]],
         [True, True, []] + [0] * len(z["ii"]))
    L.eq("trial decision", [trr["decision"]["result"], trr["decision"]["problems"], trr["decision"]["stop"]],
         ["PASS", [], None])
    tsec = sum(b - a for a, b in tgc["segments"])
    L.eq("trial gpu_seconds = trial gpu_clock", trr["gpu_seconds"], tsec)
    L.true("trial time %.1f s <= 0.5 h" % tsec, tsec <= 1800)
    tot = trr["device"]["total_memory"]
    over = [p["part"] for p in trr["parts"] if p.get("memory") and p["memory"]["max_memory_reserved"] > 0.8 * tot]
    L.eq("trial parts over 0.80 x total memory", over, [])
    L.eq("trial device = run device / host", [trr["device"]["name"], trr["device"]["hostname"]],
         [st1["device"]["info"]["name"], st1["device"]["gpu_trial"]["this_machine"]["hostname"]])
    L.end()

    # ------------------------------------------------------------------ preflight, GPU clock
    L.begin("preflight estimate (protocol 13 formula, ST11) and GPU clock (ST7)")
    pf = load(os.path.join(R, "preflight_record.json"))["preflight"]
    ms = pf["measured_seconds"]
    tco = max(c["event_seconds"] for r in ("F", "A") for c in pf["runs"][r]["checks"] if c["check_kind"] == "coarse")
    tfi = max(c["event_seconds"] for r in ("F", "A") for c in pf["runs"][r]["checks"] if c["check_kind"] == "fine")
    L.eq("t_coarse = max(F, A)", ms["t_coarse"], tco)
    L.eq("t_fine = max(F, A)", ms["t_fine"], tfi)
    for r, k in (("F", "t_F"), ("A", "t_A")):
        ps = pf["runs"][r]["per_step_seconds"]
        L.eq("%s = mean per-step seconds of steps 2..20" % k, ms[k], sum(ps[1:]) / len(ps[1:]))
    cnt = {"G": 1, "load": 14, "reload": 39, "save": 21, "F": 2160, "A": 840, "coarse": 9, "fine": 2931, "ev": 22,
           "rag_dev": 1, "test": 22, "rag_test": 1}
    L.eq("estimate counts (protocol 13 U1)", pf["estimate"]["counts"], cnt)
    kappa = arm_space["compute"]["kappa_rag"]
    fac = {"kappa": kappa, "test_ratio": 1.26, "rag_test": 1.5 * kappa}
    tv = {"G": ms["G"], "load": ms["t_load"], "reload": ms["t_reload"], "save": ms["t_save"], "F": ms["t_F"],
          "A": ms["t_A"], "coarse": ms["t_coarse"], "fine": ms["t_fine"], "ev": ms["t_ev"], "rag_dev": ms["t_ev"] * kappa,
          "test": ms["t_ev"] * 1.26, "rag_test": ms["t_ev"] * 1.5 * kappa}
    total = sum(cnt[k] * tv[k] for k in cnt)
    est = total / 3600.0
    L.eq("estimate factors", pf["estimate"]["factors"], fac)
    L.eq("estimate hours", pf["estimate"]["estimate_hours"], est)
    L.eq("estimate hours (top level)", pf["estimate_hours"], est)
    L.eq("ST11 within 10.5 h", [pf["estimate"]["exceeds"], pf["st11"]], [est > 10.5, "within bound" if est <= 10.5 else pf["st11"]])
    for t in pf["estimate"]["terms"]:
        L.eq("term %s" % t[0], t[4], cnt[t[0]] * tv[t[0]])
    gc = load(os.path.join(R, "gpu_clock.json"))
    gsec = sum(b - a for a, b in gc["segments"])
    L.eq("gpu_clock closed", gc["open"], None)
    L.true("ST7: cumulative GPU %.1f s <= 12 h" % gsec, gsec <= 12 * 3600)
    if exp10:
        L.eq("experiment record steps 10-12 gpu_seconds = gpu_clock", exp10[0]["template"][
            "Compute accounting (tokens / steps / FLOPs / wall-clock)"]["gpu_seconds"], gsec)
    dl = load(os.path.join(R, "device_ledger.json"))
    L.eq("device ledger name = run device", dl["device_name"], st1["device"]["info"]["name"])
    L.true("all runs on the ledger device", all(d["device_name"] == dl["device_name"] for d in runs.values()))
    print("  preflight estimate %.6f h (bound 10.5 h); cumulative GPU %.3f s = %.4f h (ST7 12 h)" % (est, gsec, gsec / 3600))
    L.end()

    # ------------------------------------------------------------------ summary
    print("\n=== SUMMARY")
    for k, (c, m) in L.sec_counts.items():
        print("%-100s compared %7d mismatches %d" % (k[:100], c, m))
    print("compared:", L.compared)
    print("mismatches:", len(L.mismatches))
    print("missing:", len(L.missing))
    early = False  # no early end: all runs REACHED, not_run empty, no stop code, TEST evaluated
    result = "PASS" if (not L.mismatches and not L.missing and not early) else "FAIL"
    head = os.popen("git -C %s rev-parse HEAD" % root).read().strip()
    out = {"result": result, "compared": L.compared, "mismatches": len(L.mismatches), "missing": len(L.missing),
           "clone_head": head, "final_status_recomputed": final, "words_recomputed": fam_words,
           "mismatch_list": [{"section": a, "item": b} for a, b, _, _ in L.mismatches],
           "missing_list": L.missing}
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write("\n")
    print("clone HEAD:", head)
    print("termination check result:", result)


if __name__ == "__main__":
    main()
