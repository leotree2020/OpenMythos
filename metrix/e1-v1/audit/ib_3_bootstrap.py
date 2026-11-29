# ib_3: the section 8 bootstraps (protocol v1 section 8; DAMAGE_MANIFEST statistics; interpretations B10-B12),
# implemented by the data-auditor and compared with the Executor's reports/impl/b/cases/bootstrap_cases.json (review
# tree) from that file's "inputs" (per-unit values): D1-all, D1-diff, D1-same, D1-books, D2 (point, CI), sigma_N and
# level for D1-all, D1-diff, D1-same, D2, and the stratified paired fact bootstrap. 10,000 replicates; one generator
# rng_rule(BOOTSTRAP_SEED, purpose) per bootstrap; r.choices; percentiles B11; tolerance |diff| <= 1e-12.
# Then negative controls: deliberately wrong variants must differ from the Executor's values by more than 1e-12.
import json
import math
import os
import statistics
import sys
from fractions import Fraction

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ib_lib as L  # noqa: E402

TOL = 1e-12
ok = True


def check(cond, what):
    global ok
    L.out(("OK   " if cond else "FAIL ") + what)
    ok = ok and bool(cond)


proto = L.frozen_protocol_text()
dmg = L.frozen_json("DAMAGE_MANIFEST.json")
dm = L.frozen_json("DATA_MANIFEST.json")
BS = L.bootstrap_seed()
B = dmg["statistics"]["replicates"]
L.out("BOOTSTRAP_SEED %d (protocol section 0 = DAMAGE_MANIFEST statistics.seed); replicates B = %d" % (BS, B))
check(BS == 20261130 and B == 10000, "BOOTSTRAP_SEED 20261130, B 10000")
DOMS = dmg["d1"]["domains"]
SAME = [d for d in DOMS if d in dmg["d1"]["anchor_source_groups"]["same"]]
DIFF = [d for d in DOMS if d in dmg["d1"]["anchor_source_groups"]["different"]]
L.out("D1 domains (manifest order):", DOMS, "same:", SAME, "different:", DIFF)
check(DOMS == ["books", "c4", "fineweb", "wikitext"] and SAME == ["fineweb"] and DIFF == ["books", "c4", "wikitext"],
      "protocol 7.1 / 8: order books, c4, fineweb, wikitext; D1-same = fineweb; D1-diff = books, c4, wikitext")
METRIC_DOMS = {"D1-all": DOMS, "D1-diff": DIFF, "D1-same": SAME}
for d in DOMS:
    METRIC_DOMS["D1-" + d] = [d]
check("各用 97.5% CI(第 1.25 与 98.75 百分位)" in proto and "95% CI 为第 2.5 与 97.5 百分位" in proto,
      "protocol: primary 97.5% CI = percentiles 1.25 / 98.75; 95% CI = 2.5 / 97.5")
check(dmg["comparison"]["primary"].startswith("TEST, t = 0.80, D1-diff, Delta(L-F) and Delta(A-F)"),
      "DAMAGE_MANIFEST comparison.primary: TEST, t = 0.80, D1-diff, L-F and A-F")


def expected_ci(purpose):
    """Primary family (TEST, 0.80, D1-diff, L-F / A-F): 97.5% CI; every other comparison: 95% CI (protocol 9.4)."""
    p = purpose.split(":")
    if len(p) == 5 and p[0] in ("L-F", "A-F") and p[1] == "TEST" and p[2] == "D1-diff" and p[3] == "0.80":
        return [1.25, 98.75]
    return [2.5, 97.5]


def purpose_well_formed(purpose, kind):
    p = purpose.split(":")
    if kind == "damage":
        return len(p) == 5 and "-" in p[0] and p[1] in ("DEV", "TEST") and p[2] in list(METRIC_DOMS) + ["D2"] and \
            p[3] in ("0.70", "0.80", "0.90", "-") and (p[4] == "avg" or p[4] in ("101", "202", "303"))
    return len(p) == 3 and "-" in p[0] and p[1] in ("DEV", "TEST") and (p[2] == "avg" or p[2] in ("101", "202", "303"))


def pct(sorted_vals, p):
    return L.percentile_b11(sorted_vals, p)


def domain_groups(values, domains, doms):
    return [[v for v, d in zip(values, domains) if d == dom] for dom in doms]


def d1_reps(values, domains, doms, purpose, stratified=True):
    groups = domain_groups(values, domains, doms)
    r = L.rng_rule(BS, purpose)
    reps = []
    for _ in range(B):
        if stratified:
            means = [math.fsum(r.choices(g, k=len(g))) / len(g) for g in groups]
            reps.append(math.fsum(means) / len(means))
        else:   # negative control: resampling not within domains
            pool = [v for g in groups for v in g]
            reps.append(math.fsum(r.choices(pool, k=len(pool))) / len(pool))
    point = math.fsum(math.fsum(g) / len(g) for g in groups) / len(groups)
    return point, reps, sum(len(g) for g in groups)


def item_reps(values, purpose):
    r = L.rng_rule(BS, purpose)
    n = len(values)
    return math.fsum(values) / n, [math.fsum(r.choices(values, k=n)) / n for _ in range(B)]


bc = L.case_json("bootstrap_cases.json")
inp = bc["inputs"]
delta, doms_of, nll, e, cn = inp["d1_delta"], inp["d1_domains"], inp["d1_nll_n"], inp["d2_e"], inp["d2_c_n"]
L.out("inputs: d1_delta %d, d1_domains %d, d1_nll_n %d, d2_e %d, d2_c_n %d, fact_x %d, fact_y %d" % (
    len(delta), len(doms_of), len(nll), len(e), len(cn), len(inp["fact_x"]), len(inp["fact_y"])))
_, gen_dev = L.canonical_sha_of_file(os.path.join(L.EXEC_GEN, "general_dev.jsonl"))
check(doms_of == [w["domain"] for w in gen_dev], "d1_domains = the domains of general_dev.jsonl windows in file order (400)")
check({d: doms_of.count(d) for d in DOMS} == {d: 100 for d in DOMS}, "100 windows per domain")
check(len(e) == len(cn) == 800 and set(cn) <= {0, 1} and set(e) <= {-1, 0, 1}, "800 D2 items; c_N in {0,1}, e in {-1,0,1}")
check(all(isinstance(v, float) and math.isfinite(v) for v in delta + nll), "D1 per-unit values are finite floats")

results = []   # (label, field, mine, executor)


def cmp(label, field, mine, ex):
    results.append((label, field, mine, ex))


L.out("== D1 bootstraps")
for metric, ex in bc["d1"].items():
    purpose = ex["purpose"]
    check(purpose_well_formed(purpose, "damage") and purpose.split(":")[2] == metric,
          "%s purpose %r is of the protocol 8 form '<X>-<Y>:<split>:<metric>:<t>:<seed or avg>'" % (metric, purpose))
    ci = expected_ci(purpose)
    check(ex["ci_percentiles"] == ci, "%s CI percentiles %s = protocol %s for %s" % (metric, ex["ci_percentiles"], ci, purpose))
    check(ex["domains"] == METRIC_DOMS[metric] and ex["replicates"] == B, "%s domains %s, replicates %d" % (metric, ex["domains"], ex["replicates"]))
    point, reps, used = d1_reps(delta, doms_of, METRIC_DOMS[metric], purpose)
    s = sorted(reps)
    lo, hi = pct(s, ci[0]), pct(s, ci[1])
    L.out("  %-8s auditor point %.17g  CI [%.17g, %.17g]  (windows used %d; Executor 'units' %d)" % (metric, point, lo, hi, used, ex["units"]))
    L.out("  %-8s Executor point %.17g  CI [%.17g, %.17g]" % (metric, ex["point"], ex["ci_low"], ex["ci_high"]))
    cmp(metric, "point", point, ex["point"])
    cmp(metric, "ci_low", lo, ex["ci_low"])
    cmp(metric, "ci_high", hi, ex["ci_high"])

L.out("== D2 bootstrap")
ex = bc["d2"]
purpose = ex["purpose"]
check(purpose_well_formed(purpose, "damage") and purpose.split(":")[2] == "D2", "D2 purpose %r well formed" % purpose)
check(ex["ci_percentiles"] == expected_ci(purpose) and ex["replicates"] == B and ex["units"] == 800, "D2 CI percentiles %s, B, 800 units" % ex["ci_percentiles"])
point, reps = item_reps(e, purpose)
s = sorted(reps)
lo, hi = pct(s, ex["ci_percentiles"][0]), pct(s, ex["ci_percentiles"][1])
L.out("  D2       auditor point %.17g  CI [%.17g, %.17g]" % (point, lo, hi))
L.out("  D2       Executor point %.17g  CI [%.17g, %.17g]" % (ex["point"], ex["ci_low"], ex["ci_high"]))
cmp("D2", "point", point, ex["point"])
cmp("D2", "ci_low", lo, ex["ci_low"])
cmp("D2", "ci_high", hi, ex["ci_high"])
d2_reps_sorted = s

L.out("== sigma_N (purpose 'N:DEV:<metric>:level'; sample SD, denominator B - 1)")
check("`N:DEV:<指标>:level`" in proto, "protocol 8: noise-baseline purpose N:DEV:<metric>:level")
sig_reps = {}
for metric, ex in bc["sigma_N"].items():
    purpose = "N:DEV:%s:level" % metric
    if metric == "D2":
        level, reps = item_reps(cn, purpose)
    else:
        level, reps, _ = d1_reps(nll, doms_of, METRIC_DOMS[metric], purpose)
    sig = statistics.stdev(reps)
    sig_reps[metric] = reps
    L.out("  %-8s auditor sigma_N %.17g level %.17g | Executor sigma_N %.17g level %.17g" % (metric, sig, level, ex["sigma_N"], ex["level"]))
    cmp("sigma_N " + metric, "sigma_N", sig, ex["sigma_N"])
    cmp("sigma_N " + metric, "level", level, ex["level"])
check(sorted(bc["sigma_N"]) == sorted(["D1-all", "D1-diff", "D1-same", "D2"]), "sigma_N for exactly D1-all, D1-diff, D1-same, D2")

L.out("== paired stratified fact bootstrap (Pilot section 6, B10-B12)")
ex = bc["fact"]
purpose = ex["purpose"]
check(purpose_well_formed(purpose, "fact"), "fact purpose %r of the B12 form '<X>-<Y>:<split>:<seed or avg>'" % purpose)
check(ex["ci_percentiles"] == expected_ci(purpose) and ex["replicates"] == B, "fact CI percentiles %s, B" % ex["ci_percentiles"])
_, facts = L.canonical_sha_of_file(os.path.join(L.EXEC_GEN, "facts.jsonl"))
learned = [f for f in facts if f["exposure"] == "learned"]
check(len(learned) == 240 and set(inp["fact_x"]) == set(inp["fact_y"]) == {f["fact_id"] for f in learned},
      "fact_x, fact_y hold exactly the 240 learned facts of facts.jsonl")
STRATA = ["natural", "random"]
check("每次重抽按 natural、random 的顺序" in proto and "stratum 内按 `facts.jsonl` 顺序" in proto,
      "protocol 8: strata natural then random; facts in facts.jsonl order")
d = {f["fact_id"]: Fraction(inp["fact_x"][f["fact_id"]]) - Fraction(inp["fact_y"][f["fact_id"]]) for f in learned}
by = [[d[f["fact_id"]] for f in learned if f["stratum"] == st] for st in STRATA]
check([len(x) for x in by] == [120, 120] and ex["units_per_stratum"] == {"natural": 120, "random": 120} and ex["units"] == 240,
      "120 learned facts per stratum")
r = L.rng_rule(BS, purpose)
reps_exact = []
for _ in range(B):
    drawn = []
    for g in by:
        drawn += r.choices(g, k=len(g))
    reps_exact.append(sum(drawn, Fraction(0)) / len(drawn))
reps_exact.sort()


def pct_exact(sv, p):
    pos = (len(sv) - 1) * Fraction(str(p)) / 100
    k = math.floor(pos)
    return sv[k] + (sv[k + 1] - sv[k]) * (pos - k) if k + 1 < len(sv) else sv[-1]


point_exact = sum(d.values(), Fraction(0)) / len(d)
f_lo, f_hi = pct_exact(reps_exact, ex["ci_percentiles"][0]), pct_exact(reps_exact, ex["ci_percentiles"][1])
L.out("  fact     auditor point %s = %.17g  CI exact [%s, %s] = [%.17g, %.17g]" % (point_exact, float(point_exact), f_lo, f_hi, float(f_lo), float(f_hi)))
L.out("  fact     Executor point %s = %.17g  CI [%.17g, %.17g]" % (ex["point_exact"], ex["point"], ex["ci_low"], ex["ci_high"]))
check(ex["point_exact"] == str(point_exact), "fact point_exact %s = auditor %s (exact)" % (ex["point_exact"], point_exact))
cmp("fact", "point", float(point_exact), ex["point"])
cmp("fact", "ci_low", float(f_lo), ex["ci_low"])
cmp("fact", "ci_high", float(f_hi), ex["ci_high"])

L.out("== comparison (|auditor - Executor| <= %g)" % TOL)
worst = 0.0
for label, field, mine, exv in results:
    dlt = abs(mine - exv)
    worst = max(worst, dlt)
    L.out("  %-16s %-8s auditor %.17g Executor %.17g |diff| %.3g %s" % (label, field, mine, exv, dlt, "OK" if dlt <= TOL else "FAIL"))
check(all(abs(m - x) <= TOL for _, _, m, x in results), "all %d values within 1e-12 (largest |diff| %.3g)" % (len(results), worst))

L.out("== cross-check of the B11 percentile with numpy.percentile(method='linear')")
import numpy as np  # noqa: E402
npv = np.percentile(np.array(d2_reps_sorted), [2.5, 97.5], method="linear")
check(abs(npv[0] - pct(d2_reps_sorted, 2.5)) <= 1e-15 and abs(npv[1] - pct(d2_reps_sorted, 97.5)) <= 1e-15,
      "numpy linear percentiles of the D2 replicates = auditor B11 (%.17g, %.17g)" % (npv[0], npv[1]))
npe = np.percentile(np.array([float(x) for x in reps_exact]), [2.5, 97.5], method="linear")
check(abs(npe[0] - float(f_lo)) <= 1e-15 and abs(npe[1] - float(f_hi)) <= 1e-15, "numpy linear percentiles of the fact replicates = exact B11")

L.out("== negative controls (each wrong variant must be detected: |diff| > 1e-12 somewhere)")
ex1 = bc["d1"]["D1-all"]
p_u, reps_u, _ = d1_reps(delta, doms_of, DOMS, ex1["purpose"], stratified=False)
su = sorted(reps_u)
dlt = max(abs(pct(su, 2.5) - ex1["ci_low"]), abs(pct(su, 97.5) - ex1["ci_high"]))
check(dlt > TOL, "D1-all resampled without domain strata: CI differs by %.3g" % dlt)
_, reps_r, _ = d1_reps(delta, doms_of, list(reversed(DOMS)), ex1["purpose"])
sr = sorted(reps_r)
dlt = max(abs(pct(sr, 2.5) - ex1["ci_low"]), abs(pct(sr, 97.5) - ex1["ci_high"]))
check(dlt > TOL, "D1-all with the domains drawn in reversed order: CI differs by %.3g" % dlt)
ex2 = bc["d1"]["D1-diff"]
_, reps_p, _ = d1_reps(delta, doms_of, DIFF, ex2["purpose"])
sp = sorted(reps_p)
dlt = max(abs(pct(sp, 2.5) - ex2["ci_low"]), abs(pct(sp, 97.5) - ex2["ci_high"]))
check(dlt > TOL, "D1-diff (primary purpose) with 95%% instead of 97.5%% percentiles: CI differs by %.3g" % dlt)
_, reps_w, _ = d1_reps(delta, doms_of, DIFF, ex2["purpose"].replace(":avg", ":101"))
sw = sorted(reps_w)
dlt = max(abs(pct(sw, 1.25) - ex2["ci_low"]), abs(pct(sw, 98.75) - ex2["ci_high"]))
check(dlt > TOL, "D1-diff with another purpose string (':101' for ':avg'): CI differs by %.3g" % dlt)
m = "D1-all"
pop = math.sqrt(sum((x - statistics.fmean(sig_reps[m])) ** 2 for x in sig_reps[m]) / B)
dlt = abs(pop - bc["sigma_N"][m]["sigma_N"])
check(dlt > TOL, "sigma_N(D1-all) with denominator B instead of B - 1: differs by %.3g" % dlt)
r = L.rng_rule(BS, bc["fact"]["purpose"])
pool = [x for g in by for x in g]
reps_un = sorted(sum(r.choices(pool, k=240), Fraction(0)) / 240 for _ in range(B))
dlt = max(abs(float(pct_exact(reps_un, 2.5)) - bc["fact"]["ci_low"]), abs(float(pct_exact(reps_un, 97.5)) - bc["fact"]["ci_high"]))
check(dlt > TOL, "fact bootstrap without strata: CI differs by %.3g" % dlt)

L.out("== observation (not a value check): the 'units' field")
for metric, ex in bc["d1"].items():
    used = sum(1 for x in doms_of if x in METRIC_DOMS[metric])
    L.out("  %-8s Executor 'units' = %d, windows the statistic uses = %d" % (metric, ex["units"], used))

L.out("RESULT:", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
