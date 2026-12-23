# ib_w2_1: Gate M and the conclusion words (protocol v1 sections 6.4 rule 3, 6.5, 8, 9.3, 9.4, 9.7; DOSE_SPACE iso;
# DAMAGE_MANIFEST statistics / comparison; interpretations B10-B12 and V1-I9, V1-I21), implemented by the data-auditor
# and compared with the Executor's reports/impl/b/cases2/gate_m_cases.json (review tree 3b02b42f) from that file's
# "inputs": per-unit damages per (method, seed, dose index), DEV acquisitions, TEST accuracies, margins, D2 status.
#   points      6.4: j* = smallest j >= 2 with a_{j-1} < t <= a_j; tau_DEV; w exact (fractions.Fraction)
#   match       6.5: Acq_TEST(X, t) exact; |Acq_TEST(X, t) - Acq_TEST(F, t)| > tau_TEST -> MATCH_FAILED
#   damage      9.3: per-method damage X-N at t (seed-average and per seed, 95% CI, no word)
#   comparisons 9.3 / 9.4: L-F, A-F on D1-all, D1-diff, D1-same, D2, D1-books, D1-c4, D1-wikitext; primary family
#               TEST / 0.80 / D1-diff with percentiles 1.25 / 98.75, others 2.5 / 97.5; words only on D1-all, D1-diff,
#               D1-same, D2 (D2 only when QUALIFIED); per-domain metrics no word
#   final       9.7 with Gate 0, T1-T3, Gate D all PASS
# Floats: |diff| <= 1e-12; fractions and words: exact. Then negative controls (deliberately wrong variants).
import json
import math
import os
import sys
from fractions import Fraction

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ib_w2_lib as L  # noqa: E402

c = L.Checker()
proto = L.frozen_protocol_text()
dose_space = L.frozen_json("DOSE_SPACE.json")
dmg = L.frozen_json("DAMAGE_MANIFEST.json")
BS = L.bootstrap_seed()
B = dmg["statistics"]["replicates"]
iso = dose_space["iso"]
SEEDS = [str(s) for s in dose_space["seeds"]["training_seeds"]]
T_LABELS = ["%.2f" % t for t in iso["targets"]]
T = {lab: Fraction(lab) for lab in T_LABELS}
TAU_DEV = Fraction(str(iso["tau_dev"]))
TAU_TEST = Fraction(str(iso["tau_test"]))
DOMS = dmg["d1"]["domains"]
SAME = [d for d in DOMS if d in dmg["d1"]["anchor_source_groups"]["same"]]
DIFF = [d for d in DOMS if d in dmg["d1"]["anchor_source_groups"]["different"]]
L.out("frozen: BOOTSTRAP_SEED %d, B %d, seeds %s, t %s, tau_DEV %s, tau_TEST %s" % (BS, B, SEEDS, T_LABELS, TAU_DEV, TAU_TEST))
L.out("frozen: D1 domains %s; same %s; different %s" % (DOMS, SAME, DIFF))
c(T_LABELS == ["0.70", "0.80", "0.90"] and TAU_DEV == Fraction(1, 10) and TAU_TEST == Fraction(1, 20),
  "protocol 6.2 / 6.4 2a / 6.5: t in {0.70, 0.80, 0.90}, tau_DEV 0.10, tau_TEST 0.05 (DOSE_SPACE iso)")
c("`Fraction(\"0.70\")`、`Fraction(\"0.80\")`、`Fraction(\"0.90\")`、`Fraction(\"0.10\")`、`Fraction(\"0.05\")`" in proto,
  "protocol 6.4 2a: t, tau_DEV, tau_TEST are Fraction('0.70') ... Fraction('0.05')")
c("逐单位的浮点量(窗口 NLL、D2 字母分数、`d`、`e`)与 w 相乘时用 `float(w)`" in proto, "protocol 6.4 2a: float(w) for per-unit floats")
c("各用 97.5% CI(第 1.25 与 98.75 百分位)" in proto and "95% CI 为第 2.5 与 97.5 百分位" in proto,
  "protocol 9.4 / 8: primary 97.5% CI = percentiles 1.25 / 98.75; 95% CI = 2.5 / 97.5")
c(DOMS == ["books", "c4", "fineweb", "wikitext"] and SAME == ["fineweb"] and DIFF == ["books", "c4", "wikitext"],
  "protocol 7.1 / 8: books, c4, fineweb, wikitext; D1-same = fineweb; D1-diff = books, c4, wikitext")
METRIC_DOMS = {"D1-all": DOMS, "D1-diff": DIFF, "D1-same": SAME, "D1-books": ["books"], "D1-c4": ["c4"],
               "D1-wikitext": ["wikitext"]}
METRICS = ["D1-all", "D1-diff", "D1-same", "D2", "D1-books", "D1-c4", "D1-wikitext"]   # protocol 9.3
WORD_METRICS = ["D1-all", "D1-diff", "D1-same", "D2"]                                     # protocol 9.4
METHODS = ["F", "L", "A"]

case = L.case2("gate_m_cases.json")
inp = case["inputs"]
SPLIT = inp["split"]
c(SPLIT == "TEST", "case split %r (TEST: the primary family and 6.5 apply)" % SPLIT)
doms_of = inp["d1_domains"]
acq = {m: {s: [Fraction(x) for x in inp["acquisitions"][m][s]] for s in SEEDS} for m in METHODS}
units = inp["units"]
test_acc = {m: {s: {int(j): Fraction(x) for j, x in inp["test_acc"][m][s].items()} for s in SEEDS} for m in METHODS}
margins = inp["margins"]
d2_status = inp["d2_status"]
n_dose = len(inp["dose_passes"])
L.out("inputs: dose passes %s; D1 windows %d (%s); D2 items %d; margins %s; D2 status %s" % (
    inp["dose_passes"], len(doms_of), {d: doms_of.count(d) for d in DOMS}, len(units["F"]["101"]["1"]["e"]), margins, d2_status))
c(all(len(acq[m][s]) == n_dose for m in METHODS for s in SEEDS), "one DEV acquisition per dose point per (method, seed)")
c(all(set(units[m][s]) == {str(j) for j in range(1, n_dose + 1)} for m in METHODS for s in SEEDS),
  "per-unit damages for every dose index of every (method, seed)")
c(all(len(units[m][s][j]["d"]) == len(doms_of) and len(units[m][s][j]["e"]) == len(units["F"]["101"]["1"]["e"])
      for m in METHODS for s in SEEDS for j in units[m][s]), "equal unit counts in every model")
c(test_acc == {m: {s: {j + 1: a for j, a in enumerate(acq[m][s])} for s in SEEDS} for m in METHODS},
  "note: the case's TEST accuracies equal its DEV acquisitions (so the MATCH_FAILED path is not exercised by this case)")

mism = []   # (where, field, mine, executor)
ncmp = {"fraction/str/word": 0, "float": 0}


def eq(where, field, mine, ex):
    ncmp["fraction/str/word"] += 1
    if mine != ex:
        mism.append((where, field, mine, ex))


def feq(where, field, mine, ex):
    ncmp["float"] += 1
    if not (isinstance(ex, (int, float)) and math.isfinite(ex) and abs(mine - ex) <= L.TOL):
        mism.append((where, field, mine, ex))


# ------------------------------------------------------------------------------------------- 6.4 iso points
def bracket(a, t):
    for j in range(2, len(a) + 1):              # 1-based j >= 2
        lo, hi = a[j - 2], a[j - 1]
        if lo < t <= hi:
            if t - lo > TAU_DEV or hi - t > TAU_DEV:
                return {"status": "NOT_REACHED", "reason": "tau_DEV", "j_star": j}
            return {"status": "BRACKETED", "j_star": j, "lo": j - 1, "hi": j, "a_lo": lo, "a_hi": hi,
                    "w": (t - lo) / (hi - lo)}
    return {"status": "NOT_REACHED", "reason": "never crossed", "j_star": None}


points = {}
for m in METHODS:
    points[m] = {}
    for lab in T_LABELS:
        seeds = {s: bracket(acq[m][s], T[lab]) for s in SEEDS}
        points[m][lab] = {"status": "COMPARABLE" if all(v["status"] == "BRACKETED" for v in seeds.values()) else "NOT_REACHED",
                          "seeds": seeds}
L.out("== 6.4 iso points (auditor)")
for m in METHODS:
    for lab in T_LABELS:
        x = points[m][lab]
        L.out("  %s t=%s %-11s %s" % (m, lab, x["status"], "; ".join(
            "%s: %s" % (s, ("j*=%d [%s, %s] w=%s" % (b["j_star"], b["a_lo"], b["a_hi"], b["w"])) if b["status"] == "BRACKETED"
                        else "NOT_REACHED (%s)" % b["reason"]) for s, b in x["seeds"].items())))
        ex = case["points"][m][lab]
        eq("points %s %s" % (m, lab), "status", x["status"], ex["status"])
        for s, b in x["seeds"].items():
            e = ex["seeds"][s]
            w_ = "points %s %s %s" % (m, lab, s)
            eq(w_, "status", b["status"], e["status"])
            eq(w_, "t", T[lab], Fraction(e["t"]))
            eq(w_, "j_star", b["j_star"] if b["status"] == "BRACKETED" else None, e["j_star"])
            if b["status"] == "BRACKETED":
                for k in ("lo", "hi"):
                    eq(w_, k, b[k], e[k])
                for k in ("a_lo", "a_hi", "w"):
                    eq(w_, k, b[k], Fraction(e[k]))
                eq(w_, "reason", None, e.get("reason"))
            else:
                c(e.get("w") is None and e.get("reason"), "%s: Executor NOT_REACHED has no w and a reason (%r)" % (w_, e.get("reason")))


# ------------------------------------------------------------------------------- 6.4 rule 3: interpolation
def interp(m, s, lab, kind):
    b = points[m][lab]["seeds"][s]
    w = b["w"]
    w1, w0 = float(w), float(1 - w)                     # V1-I9: float(1 - w) * v_lo + float(w) * v_hi
    vlo = units[m][s][str(b["lo"])][kind]
    vhi = units[m][s][str(b["hi"])][kind]
    return [w0 * x + w1 * y for x, y in zip(vlo, vhi)]


def seed_avg(rows):
    return [sum(col) / len(col) for col in zip(*rows)]


# ------------------------------------------------------------------------------------------- 8 bootstraps
def ci_of(purpose):
    p = purpose.split(":")
    if p[0] in ("L-F", "A-F") and p[1] == "TEST" and p[2] == "D1-diff" and p[3] == "0.80":
        return [1.25, 98.75]
    return [2.5, 97.5]


def boot(values, metric, purpose, pcts=None, stratify=True):
    r = L.rng_rule(BS, purpose)
    if metric == "D2":
        n = len(values)
        point = math.fsum(values) / n
        reps = [math.fsum(r.choices(values, k=n)) / n for _ in range(B)]
    else:
        groups = [[v for v, d in zip(values, doms_of) if d == dom] for dom in METRIC_DOMS[metric]]
        point = math.fsum(math.fsum(g) / len(g) for g in groups) / len(groups)
        reps = []
        for _ in range(B):
            if stratify:
                reps.append(math.fsum(math.fsum(r.choices(g, k=len(g))) / len(g) for g in groups) / len(groups))
            else:
                pool = [v for g in groups for v in g]
                reps.append(math.fsum(r.choices(pool, k=len(pool))) / len(pool))
    pcts = pcts or ci_of(purpose)
    s = sorted(reps)
    return {"purpose": purpose, "point": point, "ci_low": L.percentile_b11(s, pcts[0]),
            "ci_high": L.percentile_b11(s, pcts[1]), "ci_percentiles": pcts}


def kind_of(metric):
    return "e" if metric == "D2" else "d"


def cmp_boot(where, mine, ex):
    eq(where, "purpose", mine["purpose"], ex.get("purpose"))
    eq(where, "ci_percentiles", mine["ci_percentiles"], ex.get("ci_percentiles"))
    eq(where, "replicates", B, ex.get("replicates"))
    for k in ("point", "ci_low", "ci_high"):
        feq(where, k, mine[k], ex.get(k))


def cmp_spread(where, pts, ex):
    feq(where, "seed_spread.min", min(pts), ex["seed_spread"]["min"])
    feq(where, "seed_spread.max", max(pts), ex["seed_spread"]["max"])
    feq(where, "seed_spread.sd", L.stdev_sample(pts), ex["seed_spread"]["sd"])


# ------------------------------------------------------------------------------------------------ 6.5 match
match = {}
for m in METHODS:
    for lab in T_LABELS:
        if points[m][lab]["status"] != "COMPARABLE":
            continue
        tot = Fraction(0)
        for s in SEEDS:
            b = points[m][lab]["seeds"][s]
            tot += (1 - b["w"]) * test_acc[m][s][b["lo"]] + b["w"] * test_acc[m][s][b["hi"]]
        match[(m, lab)] = {"acq_test": tot / len(SEEDS)}
for (m, lab), v in match.items():
    if m == "F":
        v["status"] = None
    elif ("F", lab) in match:
        v["status"] = "MATCH_FAILED" if abs(v["acq_test"] - match[("F", lab)]["acq_test"]) > TAU_TEST else "MATCHED"
    else:
        v["status"] = None
L.out("== 6.5 TEST match (auditor)")
for (m, lab), v in match.items():
    L.out("  %s:%s Acq_TEST %s status %s" % (m, lab, v["acq_test"], v["status"]))
ex_match = case["match"]
eq("match", "keys", sorted("%s:%s" % k for k in match), sorted(ex_match))
for (m, lab), v in match.items():
    e = ex_match.get("%s:%s" % (m, lab), {})
    eq("match %s:%s" % (m, lab), "acq_test", v["acq_test"], Fraction(e.get("acq_test", "nan")) if e.get("acq_test") else None)
    eq("match %s:%s" % (m, lab), "status", v["status"], e.get("status"))

# ------------------------------------------------------------------------------- 9.3 per-method damage (X-N)
L.out("== 9.3 per-method damage X-N (auditor; 95% CI; no word)")
damage = {}
for lab in T_LABELS:
    for metric in METRICS:
        for m in METHODS:
            key = "%s-N:%s:%s:%s" % (m, SPLIT, metric, lab)
            if points[m][lab]["status"] != "COMPARABLE":
                damage[key] = {"status": "NOT_REACHED", "word": None}
                continue
            per = {s: interp(m, s, lab, kind_of(metric)) for s in SEEDS}
            res = {"status": "COMPARABLE", "word": None, "secondary": "次要"}
            for s in SEEDS:
                res[s] = boot(per[s], metric, key + ":" + s)
            res["avg"] = boot(seed_avg([per[s] for s in SEEDS]), metric, key + ":avg")
            damage[key] = res
eq("damage", "keys", sorted(damage), sorted(case["damage"]))
for key, mine in damage.items():
    ex = case["damage"].get(key, {})
    eq(key, "status", mine["status"], ex.get("status"))
    eq(key, "word", None, ex.get("word"))
    if mine["status"] != "COMPARABLE":
        continue
    eq(key, "secondary", "次要", ex.get("secondary"))
    for s in SEEDS + ["avg"]:
        cmp_boot(key + ":" + s, mine[s], ex.get(s, {}))
    cmp_spread(key, [mine[s]["point"] for s in SEEDS], ex)
for key in [k for k in damage if ":0.80" in k and "D1-diff" in k]:
    v = damage[key]
    L.out("  %-26s %s" % (key, v["status"] if v["status"] != "COMPARABLE" else "avg %.15f [%.15f, %.15f]" % (
        v["avg"]["point"], v["avg"]["ci_low"], v["avg"]["ci_high"])))


# -------------------------------------------------------------------------------- 9.3 / 9.4 comparisons
def word(metric, lo, hi, pts, mval):
    if hi < 0 and all(p < 0 for p in pts):
        return "superior"
    if hi < mval and all(p < mval for p in pts):
        return "non-inferior"
    if lo > mval and all(p > mval for p in pts):
        return "inferior"
    return "inconclusive"


L.out("== 9.3 / 9.4 comparisons L-F, A-F (auditor)")
comps = {}
for lab in T_LABELS:
    for metric in METRICS:
        for x in ("L", "A"):
            key = "%s-F:%s:%s:%s" % (x, SPLIT, metric, lab)
            if points[x][lab]["status"] != "COMPARABLE" or points["F"][lab]["status"] != "COMPARABLE":
                comps[key] = {"status": "NOT_REACHED", "word": None}
                continue
            status = "COMPARABLE"
            if SPLIT == "TEST" and match[(x, lab)]["status"] == "MATCH_FAILED":
                status = "MATCH_FAILED"
            kind = kind_of(metric)
            px = {s: interp(x, s, lab, kind) for s in SEEDS}
            pf = {s: interp("F", s, lab, kind) for s in SEEDS}
            primary = ci_of(key + ":avg") == [1.25, 98.75]
            res = {"status": status, "primary": primary, "secondary": None if primary else "次要",
                   "ci_percentiles": ci_of(key + ":avg")}
            for s in SEEDS:
                res[s] = boot([a - b for a, b in zip(px[s], pf[s])], metric, key + ":" + s)
            ax, af = seed_avg([px[s] for s in SEEDS]), seed_avg([pf[s] for s in SEEDS])
            res["avg"] = boot([a - b for a, b in zip(ax, af)], metric, key + ":avg")
            pts = [res[s]["point"] for s in SEEDS]
            w_ = None
            if status == "COMPARABLE" and metric in WORD_METRICS and not (metric == "D2" and d2_status != "QUALIFIED"):
                w_ = word(metric, res["avg"]["ci_low"], res["avg"]["ci_high"], pts, margins[metric])
            res["word"] = w_
            comps[key] = res
eq("comparisons", "keys", sorted(comps), sorted(case["comparisons"]))
words_seen = {}
for key, mine in comps.items():
    ex = case["comparisons"].get(key, {})
    eq(key, "status", mine["status"], ex.get("status"))
    eq(key, "word", mine["word"], ex.get("word"))
    if mine["status"] == "NOT_REACHED":
        continue
    eq(key, "primary", mine["primary"], ex.get("primary"))
    eq(key, "secondary", mine["secondary"], ex.get("secondary"))
    eq(key, "ci_percentiles", mine["ci_percentiles"], ex.get("ci_percentiles"))
    metric = key.split(":")[2]
    if metric in WORD_METRICS:
        feq(key, "margin", margins[metric], ex.get("margin"))
    for s in SEEDS + ["avg"]:
        cmp_boot(key + ":" + s, mine[s], ex.get(s, {}))
    cmp_spread(key, [mine[s]["point"] for s in SEEDS], ex)
    words_seen[mine["word"]] = words_seen.get(mine["word"], 0) + 1
    L.out("  %-26s %-10s %-5s word %-13s avg %.15f [%.15f, %.15f] seeds %s" % (
        key, mine["status"], "PRIM" if mine["primary"] else "sec", mine["word"], mine["avg"]["point"], mine["avg"]["ci_low"],
        mine["avg"]["ci_high"], ["%.6f" % mine[s]["point"] for s in SEEDS]))
for key, mine in comps.items():
    if mine["status"] == "NOT_REACHED":
        L.out("  %-26s NOT_REACHED word None" % key)
L.out("word counts (auditor, comparable comparisons):", words_seen)

# --------------------------------------------------------------------------------------------- 9.7 final
L.out("== 9.7 final status (Gate 0, T1-T3, Gate D = PASS)")
prim = ["L-F:%s:D1-diff:0.80" % SPLIT, "A-F:%s:D1-diff:0.80" % SPLIT]
pw = {k: comps[k]["word"] for k in prim}
if all(v is not None for v in pw.values()):
    final = {"final_status": "PASS", "words": pw}
elif any(comps[k]["status"] == "NOT_REACHED" for k in prim):
    final = {"final_status": "NOT_REACHED", "words": None}
else:
    final = {"final_status": "MATCH_FAILED", "words": None}
L.out("auditor final:", final)
ex_final = case["final"]
L.out("Executor final:", {"final_status": ex_final.get("final_status"), "words": ex_final.get("words")})
eq("final", "final_status", final["final_status"], ex_final.get("final_status"))
eq("final", "words", final["words"], ex_final.get("words"))
for k in prim:
    eq("final.primary", k, json.dumps(ex_final["primary"][k], sort_keys=True), json.dumps(case["comparisons"][k], sort_keys=True))

# ------------------------------------------------------------------------- other fields of the Executor file
L.out("== Executor's 'units' / 'domains' fields of the bootstrap entries (descriptive)")
units_seen = {}
dom_bad = 0
for blk in (case["damage"], case["comparisons"]):
    for key, v in blk.items():
        metric = key.split(":")[2]
        for s in SEEDS + ["avg"]:
            if s in v:
                units_seen.setdefault(metric, set()).add(v[s].get("units"))
                if metric != "D2" and v[s].get("domains") != METRIC_DOMS[metric]:
                    dom_bad += 1
used = {mt: (sum(doms_of.count(d) for d in METRIC_DOMS[mt]) if mt != "D2" else len(units["F"]["101"]["1"]["e"])) for mt in METRICS}
for mt in METRICS:
    L.out("  %-11s Executor 'units' %s; windows / items the statistic uses %d" % (mt, sorted(units_seen.get(mt, [])), used[mt]))
c(dom_bad == 0, "every D1 bootstrap entry lists exactly the domains of its metric (%d deviations)" % dom_bad)

# -------------------------------------------------------------------------------------------------- summary
L.out("== comparison summary")
L.out("compared: %d exact (fractions, statuses, words, purposes, percentile pairs, keys) and %d floats (|diff| <= 1e-12)" % (
    ncmp["fraction/str/word"], ncmp["float"]))
maxdiff = 0.0
for blk_m, blk_e in ((damage, case["damage"]), (comps, case["comparisons"])):
    for key, mine in blk_m.items():
        if mine["status"] == "NOT_REACHED":
            continue
        for s in SEEDS + ["avg"]:
            for k in ("point", "ci_low", "ci_high"):
                maxdiff = max(maxdiff, abs(mine[s][k] - blk_e[key][s][k]))
L.out("largest absolute float difference (point / ci_low / ci_high): %.3e" % maxdiff)
L.out("mismatches: %d" % len(mism))
for x in mism[:40]:
    L.out("  MISMATCH", x)
c(not mism, "auditor = Executor on points, match, damage, comparisons and final")

# ---------------------------------------------------------------------------------------- negative controls
L.out("== negative controls (each must differ from the Executor by more than 1e-12, or change a word / status)")
k0 = "L-F:%s:D1-diff:0.80" % SPLIT
ex0 = case["comparisons"][k0]["avg"]
px = {s: interp("L", s, "0.80", "d") for s in SEEDS}
pf = {s: interp("F", s, "0.80", "d") for s in SEEDS}
dav = [a - b for a, b in zip(seed_avg([px[s] for s in SEEDS]), seed_avg([pf[s] for s in SEEDS]))]
v1 = boot(dav, "D1-diff", k0 + ":avg", pcts=[2.5, 97.5])
c(abs(v1["ci_low"] - ex0["ci_low"]) > L.TOL, "primary with 95%% percentiles: ci_low %.15f vs Executor %.15f" % (v1["ci_low"], ex0["ci_low"]))
v2 = boot(dav, "D1-diff", k0 + ":avg", stratify=False)
c(abs(v2["ci_low"] - ex0["ci_low"]) > L.TOL, "resampling not within domains: ci_low %.15f vs %.15f" % (v2["ci_low"], ex0["ci_low"]))
v3 = boot(dav, "D1-all", k0 + ":avg")
c(abs(v3["point"] - ex0["point"]) > L.TOL, "D1-all domains instead of D1-diff: point %.15f vs %.15f" % (v3["point"], ex0["point"]))
v4 = boot(dav, "D1-diff", "L-F:DEV:D1-diff:0.80:avg")
c(abs(v4["ci_low"] - ex0["ci_low"]) > L.TOL, "purpose with DEV instead of TEST: ci_low %.15f vs %.15f" % (v4["ci_low"], ex0["ci_low"]))
# nearest dose point instead of interpolation
b = points["L"]["0.80"]["seeds"]["101"]
near = units["L"]["101"][str(b["hi"] if b["w"] >= Fraction(1, 2) else b["lo"])]["d"]
v5 = boot([a - b_ for a, b_ in zip(near, pf["101"])], "D1-diff", k0 + ":101")
c(abs(v5["point"] - case["comparisons"][k0]["101"]["point"]) > L.TOL, "nearest dose point instead of interpolation (seed 101): "
  "point %.15f vs %.15f" % (v5["point"], case["comparisons"][k0]["101"]["point"]))
# 1.0 - float(w) (the V1-I9 alternative) gives the same values within 1e-12
alt = [(1.0 - float(b["w"])) * x + float(b["w"]) * y for x, y in zip(units["L"]["101"][str(b["lo"])]["d"], units["L"]["101"][str(b["hi"])]["d"])]
mx = max(abs(a - b_) for a, b_ in zip(alt, px["101"]))
c(mx <= L.TOL, "V1-I9 remark: 1.0 - float(w) vs float(1 - w) per unit differ by at most %.3e (<= 1e-12)" % mx)
# word rule: the four words on a grid of (lo, hi, three seed points, m) are mutually exclusive and exhaustive, and
# the rule's branches agree with the protocol 9.4 text read literally (auditor-only; no Executor value)
grid = [-0.2, -0.05, 0.0, 0.03, 0.06, 0.2]
bad = 0
cnt = {}
for lo_ in grid:
    for hi_ in grid:
        if hi_ < lo_:
            continue
        for p1 in grid:
            for p2 in grid:
                for p3 in grid:
                    pts = [p1, p2, p3]
                    m_ = 0.06
                    sup = hi_ < 0 and all(p < 0 for p in pts)
                    noninf = (not sup) and hi_ < m_ and all(p < m_ for p in pts)
                    inf = lo_ > m_ and all(p > m_ for p in pts)
                    held = [n for n, v in (("superior", sup), ("non-inferior", noninf), ("inferior", inf)) if v]
                    lit = held[0] if len(held) == 1 else ("inconclusive" if not held else "OVERLAP")
                    got = word(None, lo_, hi_, pts, m_)
                    bad += (lit != got) or lit == "OVERLAP"
                    cnt[got] = cnt.get(got, 0) + 1
c(bad == 0, "word rule on %d grid cases: exclusive, exhaustive, literal 9.4 reading; counts %s" % (sum(cnt.values()), cnt))
# match with lowered TEST accuracies of L: auditor-only scenario (no Executor value to compare)
b = points["L"]["0.80"]["seeds"]
acqL = sum((1 - b[s]["w"]) * (test_acc["L"][s][b[s]["lo"]] - Fraction(1, 10)) +
           b[s]["w"] * (test_acc["L"][s][b[s]["hi"]] - Fraction(1, 10)) for s in SEEDS) / 3
diffLF = abs(acqL - match[("F", "0.80")]["acq_test"])
L.out("  auditor-only scenario: L TEST accuracies at both ends lowered by 1/10 -> |Acq_TEST(L, 0.80) - Acq_TEST(F, 0.80)| = %s "
      "> 1/20: %s -> L-F at 0.80 MATCH_FAILED, no word; final status by 9.7 rule 3: MATCH_FAILED (A-F superior)" % (
          diffLF, diffLF > TAU_TEST))
b = points["L"]["0.80"]["seeds"]
acqL2 = sum((1 - b[s]["w"]) * (test_acc["L"][s][b[s]["lo"]] - Fraction(1, 20)) +
            b[s]["w"] * (test_acc["L"][s][b[s]["hi"]] - Fraction(1, 20)) for s in SEEDS) / 3
d2_ = abs(acqL2 - match[("F", "0.80")]["acq_test"])
L.out("  boundary: lowered by exactly 1/20 -> difference %s; > 1/20: %s -> MATCHED (the rule is strict '>')" % (d2_, d2_ > TAU_TEST))
sys.exit(c.result())
