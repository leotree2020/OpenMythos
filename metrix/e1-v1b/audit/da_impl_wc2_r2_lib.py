"""data-auditor: termination-check drill library for METRIX E1-V1B, implementation work commit 2, round 2
(da_impl_wc2_r2_*; Implementation Task Order part 2 item 3; v1b protocol section 14).

Round 2: copied from the auditor's own round-1 library (audit/da_impl_wc2_r1_lib.py, unchanged on disk); changed only
TREE (the round-2 staged tree), the /tmp directory prefix, and added R1_TREE and the tree argument of fresh_clone (the round-1 bundles,
for the round-1 vs round-2 comparison) and TEST_LOAD_* (the auditor's expectation of the ST10 test_load_precheck
layout, read off evaluate.py / test_data.py / testgate.py of TREE by da_impl_wc2_r2_b_testload.py).

Written by the data-auditor. Copied from the auditor's OWN v1 termination check (metrix/e1-v1/audit/termination_check_d.py,
sha256 71503174d81969a95670fc69e7955dba3bf80dfc95b6bfbb3caad20ea0085e54, committed in 323dd465) and rewritten for v1b:
no dose ladder, no bracket and no interpolation (v1b 6.4 item 6: the value at t is the value on the s_t checkpoint);
t in {0.70, 0.80}; two-stage learning-quantity checks (6.3) with the designed smoke values; F@d0 as three separate runs;
L selection (6.9); NOT_RUN seeds, method early end, ST21 / ST22 (10 a-g, 13); D2c (7.1); G0.9 not applicable (9.1);
the v1b ST11 formula (12); the report list of TARGET_SPACE.json reported_values; the early-end cases (a)-(c) of 14.
Nothing is imported, called or copied from the Executor's code (metrix/e1-v1b/src, tests, run_v1b.py, reports/).
Standard library only; CPU only; no model weights; no TEST data (the drills hold synthetic TEST-stage values only).

The audited object is the staged tree TREE (git write-tree; HEAD HEAD_COMMIT). The bundle blobs are read from TREE
with git cat-file, written into a NEW directory under /tmp and cloned from there (branch BRANCH only); every record is
read from the clone's working tree after checking that it is clean and equal to its HEAD.

Rules (from the frozen texts):
  bootstrap: protocol v1 8 with Pilot B10-B12: r = rng_rule(BOOTSTRAP_SEED, purpose), B = 10,000; facts: per replicate
  natural then random, r.choices(stratum, k=len(stratum)), statistic the mean of all drawn values; D1: per replicate
  the domains of the metric in the order books, c4, fineweb, wikitext, r.choices(domain windows, k=n_domain),
  statistic the mean of the domain means; D2: r.choices(items, k=n); percentile: linear interpolation at
  (B - 1) * p / 100; sigma_N: sample SD; 95% -> (2.5, 97.5); the primary comparison (TEST, 0.80, D1-diff) -> (1.25,
  98.75).
  D2c (v1b 7.1): mu(l) = math.fsum(s(i, l) in item order) / n; s_c = s - mu; correct iff s_c[answer] > every other
  letter (ties wrong); Acc_c = mean; D2c = Acc_c(N) - Acc_c(theta) on the same split.
"""
import datetime
import hashlib
import json
import math
import os
import platform
import random
import re
import socket
import statistics
import subprocess
import tempfile
from fractions import Fraction

ROOT = "/home/user/OpenMythos"
TREE = "e197efb038eff51ceaa99cb2ca4370ae5660d68d"
R1_TREE = "318b33187b827baefac7b24d9ab53f69ce578357"   # round-1 audited tree (round-1 bundles)
HEAD_COMMIT = "55df93651ae02ddb086df848b956891f1d3d3af9"
FREEZE = "cad9de8e594c400083cabffcd99830c94b81f486"
V1B = "metrix/e1-v1b"
E = V1B + "/"
BRANCH = "metrix-e1-v1b-protocol-v1"
DRILL_LOG = V1B + "/reports/impl/drills/make_drill_inputs.txt"
BUNDLES = {"normal": V1B + "/reports/impl/drills/normal.bundle",
           "declined": V1B + "/reports/impl/drills/declined.bundle",
           "st21": V1B + "/reports/impl/drills/st21.bundle"}

TOL = 1e-12
B_REPLICATES = 10000
DOMAINS = ("books", "c4", "fineweb", "wikitext")
METRIC_DOMAINS = {"D1-all": DOMAINS, "D1-diff": ("books", "c4", "wikitext"), "D1-same": ("fineweb",),
                  "D1-books": ("books",), "D1-c4": ("c4",), "D1-fineweb": ("fineweb",), "D1-wikitext": ("wikitext",)}
D1_METRICS = ("D1-all", "D1-books", "D1-c4", "D1-diff", "D1-fineweb", "D1-same", "D1-wikitext")
GATE_M_METRICS = ("D1-all", "D1-diff", "D1-same", "D2", "D1-books", "D1-c4", "D1-wikitext")   # v1 9.3
WORD_METRICS = ("D1-all", "D1-diff", "D1-same", "D2")                                         # v1 9.4
T70, T80 = Fraction("0.70"), Fraction("0.80")
TARGETS = (T70, T80)                                                                           # v1b 6.2
TAU_OS, TAU_TEST, SWITCH = Fraction("0.05"), Fraction("0.05"), Fraction("0.50")                # v1b 6.4 item 9
COARSE, FINE, SMAX = 15, 3, 240                                                                # v1b 6.3
SEEDS = (101, 202, 303)
MAIN = ("F", "A", "L")                                                                         # v1b 10 a: order F, A, L
L_CANDIDATES = ("0.0001", "0.0003")                                                            # v1b 6.9
L_SELECT_SEED = 404
SMOKE_LABEL = "SMOKE — NOT A RESULT"
SMOKE_NOTE = "冒烟测试，不构成结论"
SECONDARY = "次要"
MISSING = object()
C_OFFSET = {"F": 0, "A": 3, "L": 6}     # designed smoke a(q) = min(480, 6 q + c) / 480 (task text; V1B-I6)
V1_STEPS = (30, 60, 90, 120, 180)       # TARGET_SPACE reported_values: v1_equality
# ST10 test_load_precheck (V1B-I19; evaluate.test_load_check / part_batch_sizes(BATCH_SIZE = 64) / TEST_LOAD_RATIO;
# test_data.test_load_values; testgate.st10_record): the auditor's expectation, verified against the source text of
# TREE by da_impl_wc2_r2_b_testload.py (part 1)
TEST_LOAD_PARTS = ("qa", "d1", "d2")
TEST_LOAD_PART_KEYS = ("batch_size", "dev", "over", "test")
TEST_LOAD_BATCH = {"qa": 64, "d1": 64 // 4, "d2": 64 // 2}
TEST_LOAD_RATIO = Fraction(3, 2)
TEST_LOAD_RATIO_STR = "3/2"


def tstr(t):
    return "%.2f" % float(t)


def header(name):
    print("# data-auditor %s; host %s; %s; Python %s" % (
        name, socket.gethostname(), datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        platform.python_version()))
    print("# environment: Claude Code cloud container (host vm; CPU only, no GPU, no model weights, no TEST data)")
    print("# audited object: staged tree %s (HEAD %s); protocol v1b, freeze commit %s" % (TREE, HEAD_COMMIT, FREEZE))
    print("# independent: no Executor code imported, called or copied; standard library only")
    print()


def run(args, cwd=ROOT, check=True):
    r = subprocess.run(args, cwd=cwd, capture_output=True)
    if check and r.returncode != 0:
        raise RuntimeError("command %r failed: %s" % (args, r.stderr.decode("utf-8", "replace")))
    return r


def git_blob(rev, path, repo=ROOT):
    return run(["git", "-C", repo, "cat-file", "blob", "%s:%s" % (rev, path)]).stdout


def sha(b):
    return hashlib.sha256(b).hexdigest()


def show(cmd, out):
    print("$ " + cmd)
    txt = out if isinstance(out, str) else out.decode("utf-8", "replace")
    print(txt.rstrip("\n") if txt.strip() else "(empty)")


# ============================================================================================ comparison machinery

class Checker:
    def __init__(self):
        self.n = 0
        self.bad = []
        self.by_cat = {}
        self.covered = {}
        self.ok = None

    def _mark(self, fname, path):
        self.covered.setdefault(fname, set()).add(tuple(path))

    def leaf(self, cat, label, exp, act):
        self.n += 1
        c = self.by_cat.setdefault(cat, [0, 0])
        c[0] += 1
        ok = leaf_equal(exp, act)
        if not ok:
            c[1] += 1
            self.bad.append("%s | %s | expected %r | recorded %r" % (cat, label, exp, "<absent>" if act is MISSING else act))
        return ok

    def check(self, cat, rec, fname, path, exp, label=None):
        act = get(rec, path)
        label = label or "%s:%s" % (fname, "/".join(str(p) for p in path))
        self._walk(cat, label, exp, act, fname, list(path))

    def _walk(self, cat, label, exp, act, fname, path):
        if isinstance(exp, (dict, list)) and not exp:
            self._mark(fname, path)
            self.n += 1
            c = self.by_cat.setdefault(cat, [0, 0])
            c[0] += 1
            if not (type(act) is type(exp) and not act):
                c[1] += 1
                self.bad.append("%s | %s | expected %r | recorded %r" % (cat, label, exp, "<absent>" if act is MISSING else act))
            return
        if isinstance(exp, dict):
            if not isinstance(act, dict):
                self.leaf(cat, label, exp, act)
                return
            for k, v in exp.items():
                self._walk(cat, "%s/%s" % (label, k), v, act.get(k, MISSING), fname, path + [k])
            return
        if isinstance(exp, list):
            if not isinstance(act, list) or len(act) != len(exp):
                self.leaf(cat, label + " (list)", exp, act)
                if isinstance(act, list):
                    for i in range(len(act)):
                        self._mark(fname, path + [i])
                return
            for i, v in enumerate(exp):
                self._walk(cat, "%s[%d]" % (label, i), v, act[i], fname, path + [i])
            return
        self._mark(fname, path)
        self.leaf(cat, label, exp, act)

    def note_cover(self, fname, path):
        self._mark(fname, path)


def leaf_equal(exp, act):
    if act is MISSING:
        return False
    if exp is None:
        return act is None
    if isinstance(exp, bool):
        return isinstance(act, bool) and act == exp
    if isinstance(exp, str):
        return isinstance(act, str) and act == exp
    if isinstance(exp, Fraction):
        if not isinstance(act, str):
            return False
        try:
            return Fraction(act) == exp
        except (ValueError, ZeroDivisionError):
            return False
    if isinstance(exp, int):
        return isinstance(act, int) and not isinstance(act, bool) and act == exp
    if isinstance(exp, float):
        if isinstance(act, bool) or not isinstance(act, (int, float)):
            return False
        if math.isnan(exp) or math.isnan(act):
            return math.isnan(exp) and math.isnan(act)
        if math.isinf(exp) or math.isinf(act):
            return exp == act
        return abs(act - exp) <= TOL
    if isinstance(exp, (list, tuple)):
        return isinstance(act, (list, tuple)) and list(exp) == list(act)
    raise TypeError("unsupported expected type %r" % type(exp))


def get(rec, path):
    cur = rec
    for p in path:
        if isinstance(cur, dict):
            if p not in cur:
                return MISSING
            cur = cur[p]
        elif isinstance(cur, list):
            if not isinstance(p, int) or p >= len(cur):
                return MISSING
            cur = cur[p]
        else:
            return MISSING
    return cur


def leaves(obj, path=()):
    if isinstance(obj, dict):
        if not obj:
            yield path
        for k, v in obj.items():
            yield from leaves(v, path + (k,))
    elif isinstance(obj, list):
        if not obj:
            yield path
        for i, v in enumerate(obj):
            yield from leaves(v, path + (i,))
    else:
        yield path


def pattern(path):
    out = []
    for p in path:
        if isinstance(p, int):
            out.append("[*]")
        elif re.fullmatch(r"E1V1-[LU]-\w+-(nat|rnd)-\d\d", str(p)):
            out.append("<fact>")
        else:
            out.append(str(p))
    return "/".join(out)


# ============================================================================================ statistics (v1 section 8)

def rng_rule(seed, purpose):
    return random.Random(int.from_bytes(hashlib.sha256(("%s:%s" % (seed, purpose)).encode("utf-8")).digest()[:8], "big"))


def percentile(sorted_vals, p):
    pos = (len(sorted_vals) - 1) * p / 100.0
    lo = int(math.floor(pos))
    hi = min(lo + 1, len(sorted_vals) - 1)
    fr = pos - lo
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * fr


def ci_pcts(level):
    return (2.5, 97.5) if level == 95 else (1.25, 98.75)


def boot_facts(by_stratum, seed, purpose, level=95):
    r = rng_rule(seed, purpose)
    n = sum(len(v) for _, v in by_stratum)
    fl = [(s, [float(x) for x in v]) for s, v in by_stratum]
    reps = []
    for _ in range(B_REPLICATES):
        tot = 0.0
        for _, v in fl:
            tot += sum(r.choices(v, k=len(v)))
        reps.append(tot / n)
    reps.sort()
    lo_p, hi_p = ci_pcts(level)
    point = sum((x for _, v in by_stratum for x in v), Fraction(0)) / n
    return {"ci_high": percentile(reps, hi_p), "ci_low": percentile(reps, lo_p), "ci_percentiles": [lo_p, hi_p],
            "point": float(point), "point_exact": point, "purpose": purpose, "replicates": B_REPLICATES, "units": n,
            "units_per_stratum": {s: len(v) for s, v in by_stratum}}


def boot_d1(by_domain, domains, seed, purpose, level=95, n_units=None):
    r = rng_rule(seed, purpose)
    reps = []
    for _ in range(B_REPLICATES):
        s = 0.0
        for dmn in domains:
            v = by_domain[dmn]
            s += sum(r.choices(v, k=len(v))) / len(v)
        reps.append(s / len(domains))
    point = sum(sum(by_domain[dmn]) / len(by_domain[dmn]) for dmn in domains) / len(domains)
    sd = statistics.stdev(reps)
    reps.sort()
    lo_p, hi_p = ci_pcts(level)
    return {"ci_high": percentile(reps, hi_p), "ci_low": percentile(reps, lo_p), "ci_percentiles": [lo_p, hi_p],
            "domains": list(domains), "point": point, "purpose": purpose, "replicates": B_REPLICATES,
            "units": n_units if n_units is not None else sum(len(by_domain[d]) for d in domains)}, sd


def boot_d2(vals, seed, purpose, level=95):
    r = rng_rule(seed, purpose)
    v = [float(x) for x in vals]
    reps = [sum(r.choices(v, k=len(v))) / len(v) for _ in range(B_REPLICATES)]
    sd = statistics.stdev(reps)
    reps.sort()
    lo_p, hi_p = ci_pcts(level)
    return {"ci_high": percentile(reps, hi_p), "ci_low": percentile(reps, lo_p), "ci_percentiles": [lo_p, hi_p],
            "point": sum(v) / len(v), "purpose": purpose, "replicates": B_REPLICATES, "units": len(v)}, sd


def seed_spread(points):
    return {"max": max(points), "min": min(points), "sd": statistics.stdev(points)}


def spearman(xs, ys):
    def ranks(v):
        order = sorted(range(len(v)), key=lambda i: v[i])
        rk = [0.0] * len(v)
        i = 0
        while i < len(order):
            j = i
            while j + 1 < len(order) and v[order[j + 1]] == v[order[i]]:
                j += 1
            for k in range(i, j + 1):
                rk[order[k]] = (i + j) / 2.0 + 1.0
            i = j + 1
        return rk
    rx, ry = ranks(xs), ranks(ys)
    mx, my = sum(rx) / len(rx), sum(ry) / len(ry)
    sxx = sum((a - mx) ** 2 for a in rx)
    syy = sum((b - my) ** 2 for b in ry)
    if sxx == 0 or syy == 0:
        return None
    return sum((a - mx) * (b - my) for a, b in zip(rx, ry)) / math.sqrt(sxx * syy)


# ============================================================================================ per-unit evaluation

def stratum_of(fid):
    return {"nat": "natural", "rnd": "random"}[fid.split("-")[3]]


def is_learned(fid):
    return fid.split("-")[1] == "L"


def pred_of(scores):
    m = max(scores)
    idx = [i for i, s in enumerate(scores) if s == m]
    return idx[0] if len(idx) == 1 else "tie"


def gap_of(scores):
    s = sorted(scores, reverse=True)
    return s[0] - s[1]


def correct_of(scores, ai):
    return all(scores[ai] > s for i, s in enumerate(scores) if i != ai)


def mean_frac(vals):
    vals = list(vals)
    return sum(vals, Fraction(0)) / len(vals)


def mean_frac_or_none(vals):
    vals = list(vals)
    return None if not vals else sum(vals, Fraction(0)) / len(vals)


class Facts:
    def __init__(self, qa_list):
        self.order = []
        for q in qa_list:
            if q["fact_id"] not in self.order:
                self.order.append(q["fact_id"])

    def group(self, learned, stratum=None):
        return [f for f in self.order if is_learned(f) == learned and (stratum is None or stratum_of(f) == stratum)]

    def by_stratum(self, learned, values):
        return [(s, [values[f] for f in self.group(learned, s)]) for s in ("natural", "random")]


D2_ROWS = {"TEST": [0, 0, 0], "DEV": [0, 0, 0]}


def d2_index_ok(q):
    ai = q.get("answer_index")
    return type(ai) is int and 0 <= ai < 4 and isinstance(q.get("scores"), list) and len(q["scores"]) == 4


def unit_consistency(C, cat, rec, fname, base, units):
    for part in ("qa", "cb", "s_mapping_qa", "s_mapping_cb"):
        for i, q in enumerate(units.get(part, [])):
            p = base + [part, i]
            C.check(cat + ":unit", rec, fname, p + ["correct"], correct_of(q["scores"], q["answer_index"]))
            pr = pred_of(q["scores"])
            C.check(cat + ":unit", rec, fname, p + ["prediction"], pr)
            C.check(cat + ":unit", rec, fname, p + ["top2_gap"], gap_of(q["scores"]))
            for k in ("fact_id", "template_id", "K", "answer_index", "scores"):
                C.note_cover(fname, tuple(p + [k]))
            for j in range(len(q["scores"])):
                C.note_cover(fname, tuple(p + ["scores", j]))
    no_index = 0
    tally = D2_ROWS["TEST" if "/test_details/" in fname else "DEV"]
    for i, q in enumerate(units.get("d2", [])):
        p = base + ["d2", i]
        tally[0] += 1
        if d2_index_ok(q):
            C.check(cat + ":unit", rec, fname, p + ["correct"], correct_of(q["scores"], q["answer_index"]))
            C.note_cover(fname, tuple(p + ["answer_index"]))
            tally[1] += 1
        else:
            no_index += 1
            tally[2] += 1
        C.check(cat + ":unit", rec, fname, p + ["prediction"], pred_of(q["scores"]))
        C.check(cat + ":unit", rec, fname, p + ["top2_gap"], gap_of(q["scores"]))
        C.note_cover(fname, tuple(p + ["item"]))
        for j in range(len(q["scores"])):
            C.note_cover(fname, tuple(p + ["scores", j]))
    if "d2" in units:
        C.leaf(cat + ":unit", "%s:%s/d2: rows without a valid answer_index" % (fname, "/".join(str(x) for x in base)),
               0, no_index)
    for i, w in enumerate(units.get("d1", [])):
        for k in ("domain", "doc_id", "n_w", "nll"):
            C.note_cover(fname, tuple(base + ["d1", i, k]))
    for i, e in enumerate(units.get("em", [])):
        for k in ("em", "fact_id", "template_id"):
            C.note_cover(fname, tuple(base + ["em", i, k]))
    sc = {}
    for q in units.get("qa", []):
        sc.setdefault(q["fact_id"], []).append(correct_of(q["scores"], q["answer_index"]))
    C.check(cat + ":unit", rec, fname, base + ["scores"], {f: Fraction(sum(v), len(v)) for f, v in sc.items()})
    C.check(cat + ":unit", rec, fname, base + ["all_correct"], {f: Fraction(int(all(v))) for f, v in sc.items()})
    if "cb" in units:
        cb = {}
        for q in units["cb"]:
            cb.setdefault(q["fact_id"], []).append(correct_of(q["scores"], q["answer_index"]))
        C.check(cat + ":unit", rec, fname, base + ["scores_cb"], {f: Fraction(sum(v), len(v)) for f, v in cb.items()})
    if "em" in units:
        em = {}
        for e in units["em"]:
            em.setdefault(e["fact_id"], []).append(bool(e["em"]))
        C.check(cat + ":unit", rec, fname, base + ["scores_em"], {f: Fraction(sum(v), len(v)) for f, v in em.items()})


def fact_values(units):
    sc, ac = {}, {}
    for q in units["qa"]:
        sc.setdefault(q["fact_id"], []).append(correct_of(q["scores"], q["answer_index"]))
    score = {f: Fraction(sum(v), len(v)) for f, v in sc.items()}
    allc = {f: Fraction(int(all(v))) for f, v in sc.items()}
    cb = None
    if "cb" in units:
        cbl = {}
        for q in units["cb"]:
            cbl.setdefault(q["fact_id"], []).append(correct_of(q["scores"], q["answer_index"]))
        cb = {f: Fraction(sum(v), len(v)) for f, v in cbl.items()}
    em = None
    if "em" in units:
        eml = {}
        for e in units["em"]:
            eml.setdefault(e["fact_id"], []).append(bool(e["em"]))
        em = {f: Fraction(sum(v), len(v)) for f, v in eml.items()}
    return score, allc, cb, em


def d2_correct(units):
    out = []
    for q in units["d2"]:
        if not d2_index_ok(q):
            raise ValueError("D2 row without a valid answer_index: %r" % (q.get("item"),))
        out.append(int(correct_of(q["scores"], q["answer_index"])))
    return out


def acc_c(units):
    """v1b 7.1 D2c: letter means with math.fsum in item order; corrected scores; strict > (ties wrong); mean."""
    rows = units["d2"]
    n = len(rows)
    mu = [math.fsum(q["scores"][l] for q in rows) / n for l in range(4)]
    cc = []
    for q in rows:
        if not d2_index_ok(q):
            raise ValueError("D2 row without a valid answer_index")
        sc = [q["scores"][l] - mu[l] for l in range(4)]
        a = q["answer_index"]
        cc.append(1 if all(sc[a] > sc[l] for l in range(4) if l != a) else 0)
    return sum(cc) / n


def d1_by_domain(d1, n_d1=None):
    out = {d: [] for d in DOMAINS}
    for i, w in enumerate(d1):
        if n_d1 is not None:
            if (n_d1[i]["doc_id"], n_d1[i]["domain"]) != (w["doc_id"], w["domain"]):
                raise ValueError("D1 window order differs at %d" % i)
            out[w["domain"]].append(w["nll"] - n_d1[i]["nll"])
        else:
            out[w["domain"]].append(w["nll"])
    return out


def metric_of(by_domain, m):
    ds = METRIC_DOMAINS[m]
    return sum(sum(by_domain[d]) / len(by_domain[d]) for d in ds) / len(ds)


def fact_summary(facts, units, n_units=None, em=False):
    score, allc, cb, emv = fact_values(units)
    s = {}
    L, U = facts.group(True), facts.group(False)
    s["acc_learned"] = mean_frac(score[f] for f in L)
    s["acq"] = s["acc_learned"]
    for st in ("natural", "random"):
        s["acc_learned:" + st] = mean_frac(score[f] for f in facts.group(True, st))
        s["acc_unread:" + st] = mean_frac(score[f] for f in facts.group(False, st))
    s["acc_unread"] = mean_frac(score[f] for f in U)
    s["all_correct_learned"] = mean_frac(allc[f] for f in L)
    s["fpr"] = mean_frac(allc[f] for f in U)
    if cb is not None:
        s["acc_cb"] = mean_frac(cb[f] for f in L)
    if n_units is not None:
        nscore = fact_values(n_units)[0]
        s["spill"] = s["acc_unread"] - mean_frac(nscore[f] for f in U)
    if em:
        s["em_learned"] = mean_frac(emv[f] for f in L)
        s["em_unread"] = mean_frac(emv[f] for f in U)
    return s


def damage_summary(units, n_units):
    by = d1_by_domain(units["d1"], n_units["d1"])
    out = {}
    for m in D1_METRICS:
        v = metric_of(by, m)
        out[m] = {"dnll": v, "ppl_degradation_pct": 100.0 * (math.exp(v) - 1.0)}
    c = d2_correct(units)
    cn = d2_correct(n_units)
    out["D2"] = {"acc_d2": sum(c) / len(c), "damage": sum(a - b for a, b in zip(cn, c)) / len(c)}
    return out


def full_summary(facts, units, n_units):
    """v1b 5 DEV evaluation (and TEST s_t evaluation): facts, Spill, damage, Acc_c and D2c."""
    s = fact_summary(facts, units, n_units, em="em" in units)
    s["damage"] = damage_summary(units, n_units)
    s["acc_c"] = acc_c(units)
    s["d2c"] = acc_c(n_units) - s["acc_c"]
    return s


def levels(units):
    by = d1_by_domain(units["d1"])
    return {m: metric_of(by, m) for m in D1_METRICS}


def unit_compare(a, b, score_tol, nll_tol, d2_tol, top2_tol):
    ms, mn, md = 0.0, 0.0, 0.0
    allowed, not_allowed = 0, []
    n = 0
    for part in ("qa", "cb"):
        for x, y in zip(a[part], b[part]):
            n += 1
            ms = max(ms, max(abs(p - q) for p, q in zip(x["scores"], y["scores"])))
            if pred_of(x["scores"]) != pred_of(y["scores"]):
                if gap_of(x["scores"]) <= top2_tol or gap_of(y["scores"]) <= top2_tol:
                    allowed += 1
                else:
                    not_allowed.append([part, x["fact_id"], x["template_id"]])
    for x, y in zip(a["d1"], b["d1"]):
        n += 1
        mn = max(mn, abs(x["nll"] - y["nll"]))
    for x, y in zip(a["d2"], b["d2"]):
        n += 1
        md = max(md, max(abs(p - q) for p, q in zip(x["scores"], y["scores"])))
        if pred_of(x["scores"]) != pred_of(y["scores"]):
            if gap_of(x["scores"]) <= top2_tol or gap_of(y["scores"]) <= top2_tol:
                allowed += 1
            else:
                not_allowed.append(["d2", x["item"]])
    sat = ms <= score_tol and mn <= nll_tol and md <= d2_tol and not not_allowed
    return {"max_d2_diff": md, "max_nll_diff": mn, "max_score_diff": ms, "prediction_differences_allowed": allowed,
            "prediction_differences_not_allowed": not_allowed, "satisfied": sat, "units": n}


def damage_bootstraps(per_seed_d, per_seed_e, seeds, purpose_prefix, boot_seed, n_d1_units):
    out = {}
    for m in ("D1-all", "D1-diff", "D1-same", "D2"):
        e, pts = {}, []
        for s in seeds:
            if m == "D2":
                r, _ = boot_d2(per_seed_e[s], boot_seed, "%s:%s:-:%s" % (purpose_prefix, m, s))
            else:
                r, _ = boot_d1(per_seed_d[s], METRIC_DOMAINS[m], boot_seed, "%s:%s:-:%s" % (purpose_prefix, m, s),
                               n_units=n_d1_units)
            e[str(s)] = r
            pts.append(r["point"])
        if m == "D2":
            avg = [sum(per_seed_e[s][i] for s in seeds) / len(seeds) for i in range(len(per_seed_e[seeds[0]]))]
            e["avg"], _ = boot_d2(avg, boot_seed, "%s:%s:-:avg" % (purpose_prefix, m))
        else:
            avg = {d: [sum(per_seed_d[s][d][i] for s in seeds) / len(seeds) for i in range(len(per_seed_d[seeds[0]][d]))]
                   for d in DOMAINS}
            e["avg"], _ = boot_d1(avg, METRIC_DOMAINS[m], boot_seed, "%s:%s:-:avg" % (purpose_prefix, m),
                                  n_units=n_d1_units)
        e["seed_spread"] = seed_spread(pts)
        out[m] = e
    return out


# ============================================================================================ iso (v1b 6.3, 6.4, 6.9)

def validate(seq):
    """v1b 6.3: coarse 15 until the first a >= 0.50 (q0), then every 3; stop after the first a >= 0.80 or after the
    check at 240. Returns (ok, q0, stop, message)."""
    q_exp, fine, q0 = COARSE, False, None
    for i, (q, a) in enumerate(seq):
        if q != q_exp:
            return False, q0, None, "check %d at step %d, expected %d" % (i, q, q_exp)
        last = a >= T80 or q == SMAX
        if last and i != len(seq) - 1:
            return False, q0, None, "checks continue after the stop at step %d" % q
        if not fine and a >= SWITCH:
            fine, q0 = True, q
        q_exp = q + (FINE if fine else COARSE)
    if not seq:
        return False, None, None, "no checks"
    q, a = seq[-1]
    if not (a >= T80 or q == SMAX):
        return False, q0, q, "incomplete"
    return True, q0, q, "ok"


def seed_status(seq, t):
    """v1b 6.4 items 1-4: (status, reason, s_t, a_s_t)."""
    for q, a in seq:
        if a >= t:
            if a - t > TAU_OS:
                return ("NOT_REACHED", "OVERSHOOT", q, a)
            return ("REACHED", None, q, a)
    return ("NOT_REACHED", "NEVER", None, None)


def word_of(lo, hi, seed_pts, m):
    """v1 9.4."""
    if hi < 0 and all(x < 0 for x in seed_pts):
        return "superior"
    if hi < m and all(x < m for x in seed_pts):
        return "non-inferior"
    if lo > m and all(x > m for x in seed_pts):
        return "inferior"
    return "inconclusive"


def gate_m(split, iso, units_at, boot_seed, margins, d2_qualified, smoke, match=None, n_d1_units=None):
    """v1 9.3-9.4 with v1b 6.4 item 6 (no interpolation): `iso[X][t]` = {"status", "s": {seed: s_t}};
    units_at(X, seed, step) -> {"d": {domain: [...]}, "e": [...]} relative to N on the split."""
    seeds = SEEDS

    def boots(vals_by_seed, m, prefix, level):
        e, pts = {}, []
        for s in seeds:
            if m == "D2":
                r, _ = boot_d2(vals_by_seed[s]["e"], boot_seed, "%s:%s" % (prefix, s), level)
            else:
                r, _ = boot_d1(vals_by_seed[s]["d"], METRIC_DOMAINS[m], boot_seed, "%s:%s" % (prefix, s), level,
                               n_units=n_d1_units)
            e[str(s)] = r
            pts.append(r["point"])
        if m == "D2":
            avg = [sum(vals_by_seed[s]["e"][i] for s in seeds) / len(seeds) for i in range(len(vals_by_seed[seeds[0]]["e"]))]
            e["avg"], _ = boot_d2(avg, boot_seed, "%s:avg" % prefix, level)
        else:
            avg = {d: [sum(vals_by_seed[s]["d"][d][i] for s in seeds) / len(seeds)
                       for i in range(len(vals_by_seed[seeds[0]]["d"][d]))] for d in DOMAINS}
            e["avg"], _ = boot_d1(avg, METRIC_DOMAINS[m], boot_seed, "%s:avg" % prefix, level, n_units=n_d1_units)
        e["seed_spread"] = seed_spread(pts)
        return e, pts

    def vt(X, t, s):
        return units_at(X, s, iso[X][t]["s"][s])

    damage, comps = {}, {}
    for X in ("F", "L", "A"):
        for m in GATE_M_METRICS:
            for t in TARGETS:
                key = "%s-N:%s:%s:%s" % (X, split, m, tstr(t))
                if iso[X][t]["status"] != "COMPARABLE":
                    damage[key] = {"status": "NOT_REACHED", "word": None}
                    continue
                e, _ = boots({s: vt(X, t, s) for s in seeds}, m, key, 95)
                e.update({"secondary": SECONDARY, "status": "COMPARABLE", "word": None})
                damage[key] = e
    for X in ("L", "A"):
        for m in GATE_M_METRICS:
            for t in TARGETS:
                key = "%s-F:%s:%s:%s" % (X, split, m, tstr(t))
                if iso[X][t]["status"] != "COMPARABLE" or iso["F"][t]["status"] != "COMPARABLE":
                    comps[key] = {"status": "NOT_REACHED", "word": None}
                    continue
                primary = split == "TEST" and t == T80 and m == "D1-diff"
                level = 97.5 if primary else 95
                vals = {}
                for s in seeds:
                    a, b = vt(X, t, s), vt("F", t, s)
                    vals[s] = {"d": {d: [x - y for x, y in zip(a["d"][d], b["d"][d])] for d in DOMAINS},
                               "e": [x - y for x, y in zip(a["e"], b["e"])]}
                e, pts = boots(vals, m, key, level)
                e.update({"ci_percentiles": list(ci_pcts(level)), "label": SMOKE_LABEL if smoke else None,
                          "primary": primary, "secondary": None if primary else SECONDARY})
                status = "COMPARABLE"
                if match is not None and match.get("%s:%s" % (X, tstr(t))) == "MATCH_FAILED":
                    status = "MATCH_FAILED"
                e["status"] = status
                if status == "MATCH_FAILED":
                    e["word"], e["no_word_reason"] = None, "MATCH_FAILED"
                elif m not in WORD_METRICS:
                    e["word"], e["no_word_reason"] = None, "per-domain metric"
                elif m == "D2" and not d2_qualified:
                    e["word"], e["no_word_reason"] = None, "D2_NOT_QUALIFIED"
                else:
                    e["margin"] = margins[m]
                    e["word"] = word_of(e["avg"]["ci_low"], e["avg"]["ci_high"], pts, margins[m])
                comps[key] = e
    return {"comparisons": comps, "damage": damage}


# ============================================================================================ clone and context

def drill_log():
    return git_blob(TREE, DRILL_LOG).decode("utf-8")


def executor_self_check(name):
    for ln in drill_log().split("\n"):
        if ln.startswith('{"drill": "%s"' % name):
            return json.loads(ln)
    return None


def recorded_bundle_sha(rel):
    out = []
    for ln in drill_log().split("\n"):
        p = ln.split()
        if len(p) == 2 and p[1] == rel and re.fullmatch(r"[0-9a-f]{64}", p[0]):
            out.append(p[0])
    return out


def fresh_clone(name, tree=None, log_check=True):
    """Bundle blob of `tree` (default TREE) -> new /tmp directory -> git clone -b BRANCH; returns (clone root, bundle
    head, info). log_check: compare with the sha256 written in make_drill_inputs.txt of TREE (round-2 bundles only)."""
    tree = tree or TREE
    rel = BUNDLES[name]
    blob = git_blob(tree, rel)
    if log_check:
        wt = open(os.path.join(ROOT, rel), "rb").read()
        rec = recorded_bundle_sha(rel)
        print("bundle %s: tree blob sha256 %s; working-tree file equal: %s; sha256 in %s: %s -> equal: %s" % (
            rel, sha(blob), wt == blob, DRILL_LOG, rec, rec == [sha(blob)]))
        blob_ok = wt == blob and rec == [sha(blob)]
    else:
        print("bundle %s at tree %s: blob sha256 %s" % (rel, tree, sha(blob)))
        blob_ok = None
    d = tempfile.mkdtemp(prefix="da_impl_wc2_r2_%s_%s_" % (name, tree[:8]), dir="/tmp")
    bpath = os.path.join(d, "%s.bundle" % name)
    open(bpath, "wb").write(blob)
    dest = os.path.join(d, "clone")
    r = run(["git", "clone", "-q", "-b", BRANCH, bpath, dest], cwd=d)
    show("git clone -q -b %s %s %s" % (BRANCH, bpath, dest), r.stdout + r.stderr)
    lh = run(["git", "bundle", "list-heads", bpath], cwd=dest).stdout.decode()
    show("git bundle list-heads %s" % bpath, lh)
    heads = [ln.split() for ln in lh.strip().split("\n") if ln.strip()]
    info = {"blob_ok": blob_ok, "heads": heads, "dir": d, "sha256": sha(blob)}
    head = [h for h, ref in heads if ref == "refs/heads/" + BRANCH]
    return dest, (head[0] if head else None), info


def git(root, *args):
    r = subprocess.run(["git", *args], cwd=root, capture_output=True)
    return r.returncode, r.stdout, r.stderr


def load(root, rel):
    with open(os.path.join(root, rel), "rb") as f:
        b = f.read()
    return json.loads(b.decode("utf-8")), sha(b)


def frozen_ref_hashes(text):
    """PROTOCOL_FROZEN rows '| <name> | `<sha256>` |' (data and input hash tables): {name: sha256}."""
    out = {}
    for ln in text.split("\n"):
        m = re.match(r"\|\s*`?([^|`]+?)`?\s*\|\s*`([0-9a-f]{64})`", ln)
        if m:
            out.setdefault(m.group(1).strip(), m.group(2))
    return out


def executor_lists(name):
    """The Executor's self-check section of drill `name` in make_drill_inputs.txt: (NOT_PRODUCED paths, NOT_RUN
    {run: reason dict}, result line)."""
    lines = drill_log().split("\n")
    i = next(k for k, ln in enumerate(lines) if "termination-check --root" in ln and "/drills_work/%s/" % name in ln)
    j = next(k for k in range(i, len(lines)) if lines[k].startswith("termination-check result:"))
    npd, nr = [], {}
    for ln in lines[i:j + 1]:
        if ln.startswith("NOT_PRODUCED: "):
            npd.append(ln[len("NOT_PRODUCED: "):].split(" (")[0])
        elif ln.startswith("NOT_RUN: "):
            run_, js = ln[len("NOT_RUN: "):].split(": ", 1)
            nr[run_] = json.loads(js)
    return npd, nr, lines[j]
