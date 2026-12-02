#!/usr/bin/env python3
"""data-auditor: termination check of METRIX E1-V1 (protocol v1 section 14, section 10 step 13; ST17).

DRILL VERSION, STAGE D PATCH, REVIEW ROUND 1 (Review Gate ruling of 2026-12-02; Owner's message of the stage D patch:
"冒烟与终止前核对的演练在修改后重跑一次"): run on a fresh clone of the temporary local bare repository holding the CPU
smoke records of the stage D patch (SMOKE -- NOT A RESULT). Copied from the stage C round-2 drill
audit/termination_check_c2r2.py (kept unchanged); its checks are unchanged. Differences: this paragraph, the names of
the output files printed by check (1), and NEW for stage D (ruling item 4, V1-I34): the presence check (1) also lists
preflight.runs.<F, L, A>.in_training_evaluation with its fields steps, evaluation, after_step, seconds and
preflight.memory_check with its fields total_memory, fraction, measured, bound_bytes, methods, over; the comparison (2)
checks their content against "nothing is measured on the CPU" (steps and evaluation null, after_step = the protocol's
20 preflight steps (protocol 10 step 2: "F、L、A 各前 20 步"), seconds a positive number, memory_check = {total_memory
null, fraction "4/5", measured false, bound_bytes null, methods {}, over []} with exactly these keys, and no
"stopped" in the preflight record), category "preflight:V1-I34".
The changes of termination_check_c2.py from the stage C drill
audit/termination_check.py (which is kept unchanged):
  - D2 correctness, DEV and TEST, is ALWAYS recomputed from the 4 letter scores and the committed index of the correct
    option (answer_index, V1-I30 as amended by the ruling's item 2) and compared row by row with the recorded flag
    `correct`; a D2 row without a valid answer_index (an int 0..3 with 4 scores) is counted as a row whose flag would
    have to stand in, and each file's count of such rows is a compared item (expected 0). The stage C drill took the
    TEST D2 correctness from the flag.
  - the experiment records: Stop Conditions.stop (None for a run without a stop) and Actual.records_written (V1-I33:
    the step and run records the command wrote) are compared with the auditor's expectation.
The formal run uses the same checks on a fresh clone of the pushed E1-V1 branch.

Written by the data-auditor. Nothing is imported, called or copied from the Executor's code (metrix/e1-v1/src, tests,
run_v1.py); every rule below is taken from the frozen protocol text (METRIX_E1V1_PROTOCOL.md v1, the Pilot protocol
v1.1 it adopts, the Pilot interpretations B9-B25 that section 0 adopts, the accepted V1-I interpretations quoted in the
records) and from the four frozen JSON files in the clone. The record layout (field names) is read from the records.

Usage: termination_check_c2r2.py <clone root>
Only files of the clone (and git objects of the clone) are read.

(1) For every entry of DATA_MANIFEST.json reported_values: the file exists and every named field exists (plus a deeper
    presence check of the items the entry's text names). runs/<run>.json is expanded to the 21 runs of DOSE_SPACE.json.
(2) From the committed per-unit values (per question candidate scores; per fact Score / CB / EM / AllCorrect; per D1
    window NLL; per D2 item the 4 letter scores and correctness) every summary value is recomputed and compared with the
    record: floats |a - b| <= 1e-12, fractions exactly, integers / strings / booleans / null exactly.
Bootstrap: protocol section 8 with B10-B12: r = rng_rule(BOOTSTRAP_SEED, purpose), B = 10,000; facts: per replicate
natural then random, r.choices(stratum, k=len(stratum)), statistic the mean of all drawn values; D1: per replicate the
domains books, c4, fineweb, wikitext (those of the metric) in that order, r.choices(domain windows, k=n_domain),
statistic the mean of the domain means; D2: r.choices(items, k=n), statistic the mean; percentile B11 (linear
interpolation at (B - 1) * p / 100); sigma_N the sample SD (denominator B - 1).
"""
import hashlib
import json
import math
import os
import random
import re
import statistics
import subprocess
import sys
from fractions import Fraction

TOL = 1e-12
B_REPLICATES = 10000
DOMAINS = ("books", "c4", "fineweb", "wikitext")
METRIC_DOMAINS = {"D1-all": DOMAINS, "D1-diff": ("books", "c4", "wikitext"), "D1-same": ("fineweb",),
                  "D1-books": ("books",), "D1-c4": ("c4",), "D1-fineweb": ("fineweb",), "D1-wikitext": ("wikitext",)}
GATE_M_METRICS = ("D1-all", "D1-diff", "D1-same", "D2", "D1-books", "D1-c4", "D1-wikitext")   # protocol 9.3
WORD_METRICS = ("D1-all", "D1-diff", "D1-same", "D2")                                         # protocol 9.4
TARGETS = (Fraction("0.70"), Fraction("0.80"), Fraction("0.90"))                               # protocol 6.2, 6.4 2a
TAU_DEV, TAU_TEST = Fraction("0.10"), Fraction("0.05")                                         # protocol 6.4, 6.5
SMOKE_LABEL = "SMOKE — NOT A RESULT"
SMOKE_NOTE = "冒烟测试，不构成结论"
SECONDARY = "次要"
MISSING = object()


def tstr(t):
    return "%.2f" % float(t)


# ============================================================================================ comparison machinery

class Checker:
    def __init__(self):
        self.n = 0
        self.bad = []
        self.by_cat = {}
        self.covered = {}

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
        """Compare the expected (nested) value with the recorded value at `path` of `rec` (file `fname`)."""
        act = get(rec, path)
        label = label or "%s:%s" % (fname, "/".join(str(p) for p in path))
        self._walk(cat, label, exp, act, fname, list(path))

    def _walk(self, cat, label, exp, act, fname, path):
        if isinstance(exp, (dict, list)) and not exp:      # an empty container is compared as one item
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
    if isinstance(exp, (list, tuple)):   # used only for lists of strings / integers compared as a whole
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


# ============================================================================================ statistics (section 8)

def rng_rule(seed, purpose):
    """Protocol section 0: random.Random(int.from_bytes(sha256(f"{SEED}:{purpose}").digest()[:8], "big"))."""
    return random.Random(int.from_bytes(hashlib.sha256(("%s:%s" % (seed, purpose)).encode("utf-8")).digest()[:8], "big"))


def percentile(sorted_vals, p):
    """B11: linear interpolation between order statistics at position (B - 1) * p / 100."""
    pos = (len(sorted_vals) - 1) * p / 100.0
    lo = int(math.floor(pos))
    hi = min(lo + 1, len(sorted_vals) - 1)
    frac = pos - lo
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * frac


def ci_pcts(level):
    return (2.5, 97.5) if level == 95 else (1.25, 98.75)


def boot_facts(by_stratum, seed, purpose, level=95):
    """by_stratum: [(stratum, [d_f in facts.jsonl order])] in the order natural, random (B10)."""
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
    """by_domain: {domain: [delta per window in file order]}; statistic: mean over `domains` of the domain means."""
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
    """Average ranks (ties share the mean position), Pearson correlation of the ranks; None if a rank vector is
    constant (V1-I10)."""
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
    """Pilot section 5: correct iff the answer's score is strictly above every other candidate (ties are wrong)."""
    return all(scores[ai] > s for i, s in enumerate(scores) if i != ai)


def mean_frac(vals):
    vals = list(vals)
    return sum(vals, Fraction(0)) / len(vals)


class Facts:
    """Fact order (facts.jsonl order) taken from the first appearance in the committed per-question lists."""
    def __init__(self, qa_list):
        self.order = []
        for q in qa_list:
            if q["fact_id"] not in self.order:
                self.order.append(q["fact_id"])

    def group(self, learned, stratum=None):
        return [f for f in self.order if is_learned(f) == learned and (stratum is None or stratum_of(f) == stratum)]

    def by_stratum(self, learned, values):
        return [(s, [values[f] for f in self.group(learned, s)]) for s in ("natural", "random")]


def unit_consistency(C, cat, rec, fname, base, units, with_answer=True):
    """Per question / statement / item: correct, prediction and top-2 gap from the 4 scores; per fact Score, CB,
    AllCorrect (and EM Score) from the per-question values."""
    for part in ("qa", "cb", "s_mapping_qa", "s_mapping_cb"):
        for i, q in enumerate(units.get(part, [])):
            p = base + [part, i]
            C.check(cat + ":unit", rec, fname, p + ["correct"], correct_of(q["scores"], q["answer_index"]))
            pr = pred_of(q["scores"])
            C.check(cat + ":unit", rec, fname, p + ["prediction"], pr if pr != "tie" else "tie")
            C.check(cat + ":unit", rec, fname, p + ["top2_gap"], gap_of(q["scores"]))
            for k in ("fact_id", "template_id", "K", "answer_index", "scores"):
                C.note_cover(fname, tuple(p + [k]))
            for j in range(len(q["scores"])):
                C.note_cover(fname, tuple(p + ["scores", j]))
    no_index = 0
    tally = D2_ROWS["TEST" if fname.startswith("results/test_details/") else "DEV"]
    for i, q in enumerate(units.get("d2", [])):
        p = base + ["d2", i]
        tally[0] += 1
        if d2_index_ok(q):
            C.check(cat + ":unit", rec, fname, p + ["correct"], correct_of(q["scores"], q["answer_index"]))
            C.note_cover(fname, tuple(p + ["answer_index"]))
            tally[1] += 1
        else:
            no_index += 1                                 # the flag would have to stand in: counted, never used
            tally[2] += 1
        pr = pred_of(q["scores"])
        C.check(cat + ":unit", rec, fname, p + ["prediction"], pr if pr != "tie" else "tie")
        C.check(cat + ":unit", rec, fname, p + ["top2_gap"], gap_of(q["scores"]))
        C.note_cover(fname, tuple(p + ["item"]))
        for j in range(len(q["scores"])):
            C.note_cover(fname, tuple(p + ["scores", j]))
    if "d2" in units:
        C.leaf(cat + ":unit", "%s:%s/d2: rows without a valid answer_index (correctness not recomputable from the 4 "
               "letter scores; the flag would stand in)" % (fname, "/".join(str(x) for x in base)), 0, no_index)
    for i, w in enumerate(units.get("d1", [])):
        for k in ("domain", "doc_id", "n_w", "nll"):
            C.note_cover(fname, tuple(base + ["d1", i, k]))
    for i, e in enumerate(units.get("em", [])):
        for k in ("em", "fact_id", "template_id"):
            C.note_cover(fname, tuple(base + ["em", i, k]))
    qa = units.get("qa", [])
    sc = {}
    for q in qa:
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


# D2 rows seen by unit_consistency, TEST (results/test_details/) and DEV (every other file): [total, correctness recomputed
# from the 4 letter scores and answer_index and compared with the flag, rows without a valid answer_index]
D2_ROWS = {"TEST": [0, 0, 0], "DEV": [0, 0, 0]}


def d2_index_ok(q):
    ai = q.get("answer_index")
    return type(ai) is int and 0 <= ai < 4 and isinstance(q.get("scores"), list) and len(q["scores"]) == 4


def d2_correct(units):
    """Per item 1/0 from the 4 letter scores and the correct option's index (Pilot section 5: strictly above every
    other letter). A row without a valid index is not recomputable: it raises (the flag is never used)."""
    out = []
    for q in units["d2"]:
        if not d2_index_ok(q):
            raise ValueError("D2 row without a valid answer_index: %r" % ({k: q.get(k) for k in ("item", "answer_index")},))
        out.append(int(correct_of(q["scores"], q["answer_index"])))
    return out


def d1_by_domain(d1, n_d1=None):
    """Per-domain lists of NLL (or of d = NLL - NLL_N when n_d1 is given; windows matched by position and doc_id)."""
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
    s["fpr"] = mean_frac(allc[f] for f in U)                                  # Pilot section 5 FPR over unread facts
    if cb is not None:
        s["acc_cb"] = mean_frac(cb[f] for f in L)
    if n_units is not None:
        nscore = fact_values(n_units)[0]
        s["spill"] = s["acc_unread"] - mean_frac(nscore[f] for f in U)       # Spill = Acc(arm, unread) - Prior
    if em:
        s["em_learned"] = mean_frac(emv[f] for f in L)
        s["em_unread"] = mean_frac(emv[f] for f in U)
    return s


def damage_summary(units, n_units):
    by = d1_by_domain(units["d1"], n_units["d1"])
    out = {}
    for m in ("D1-all", "D1-books", "D1-c4", "D1-diff", "D1-fineweb", "D1-same", "D1-wikitext"):
        v = metric_of(by, m)
        out[m] = {"dnll": v, "ppl_degradation_pct": 100.0 * (math.exp(v) - 1.0)}
    c = d2_correct(units)
    cn = d2_correct(n_units)
    acc = sum(c) / len(c)
    out["D2"] = {"acc_d2": acc, "damage": sum(a - b for a, b in zip(cn, c)) / len(c)}
    return out


def levels(units):
    by = d1_by_domain(units["d1"])
    return {m: metric_of(by, m) for m in ("D1-all", "D1-books", "D1-c4", "D1-diff", "D1-fineweb", "D1-same", "D1-wikitext")}


def unit_compare(a, b, score_tol, nll_tol, d2_tol, top2_tol):
    """Pilot G0.8 / protocol G-D1, G-D4: max differences; predictions equal except near-ties (B15, V1-I20)."""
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
    """P+ / Z0 against N (purpose '<X>-N:DEV:<metric>:-:<seed or avg>'): D1-all / D1-diff / D1-same and D2,
    per seed and seed-average (unit-wise mean over the seeds, then bootstrap)."""
    out = {}
    for m in ("D1-all", "D1-diff", "D1-same", "D2"):
        e = {}
        pts = []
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


# ============================================================================================ iso (6.4, 6.5, 6.7, 6.8)

def bracket(acqs, t, tau=TAU_DEV):
    """Protocol 6.4 rules 1-2 on one seed's curve (exact rationals): (status, j_star, reason)."""
    js = None
    for j in range(2, len(acqs) + 1):
        if acqs[j - 2] < t <= acqs[j - 1]:
            js = j
            break
    if js is None:
        return "NOT_REACHED", None, ("first dose point already >= t" if acqs[0] >= t else "never crossed t from below")
    lo, hi = acqs[js - 2], acqs[js - 1]
    if t - lo > tau or hi - t > tau:
        return "NOT_REACHED", js, "tau_DEV"
    return "BRACKETED", js, None


def save_reasons(acqs, targets=TARGETS, tau=TAU_DEV):
    """Protocol 6.7 for every dose point j: the targets t not crossed before j (no i < j, i >= 2, with
    a_{i-1} < t <= a_i) and with |a_j - t| <= tau."""
    out = []
    for j in range(1, len(acqs) + 1):
        rs = []
        for t in targets:
            crossed = any(acqs[i - 2] < t <= acqs[i - 1] for i in range(2, j))
            if not crossed and abs(acqs[j - 1] - t) <= tau:
                rs.append(t)
        out.append(rs)
    return out


def interp(v_lo, v_hi, w):
    """6.4 rule 3 with 2a and V1-I9: float(1 - w) * v_lo + float(w) * v_hi for per-unit floats."""
    return float(1 - w) * v_lo + float(w) * v_hi


def word_of(lo, hi, seed_pts, m):
    """Protocol 9.4."""
    if hi < 0 and all(x < 0 for x in seed_pts):
        return "superior"
    if hi < m and all(x < m for x in seed_pts):
        return "non-inferior"
    if lo > m and all(x > m for x in seed_pts):
        return "inferior"
    return "inconclusive"


def gate_m(split, iso, units_at, seeds, boot_seed, margins, d2_qualified, match=None, label=SMOKE_LABEL,
           n_d1_units=None):
    """Protocol 9.3-9.4 for one split. `iso[X][t]` = {"status": COMPARABLE|NOT_REACHED, "w": {seed: w},
    "lo": {seed: j}, "hi": {seed: j}}; `units_at(X, seed, j)` -> {"d": {domain: [...]}, "e": [...]} (relative to N).
    Returns {"comparisons": {...}, "damage": {...}}."""
    def vt(X, t, s):
        w, lo, hi = iso[X][t]["w"][s], iso[X][t]["lo"][s], iso[X][t]["hi"][s]
        a, b = units_at(X, s, lo), units_at(X, s, hi)
        return {"d": {d: [interp(x, y, w) for x, y in zip(a["d"][d], b["d"][d])] for d in DOMAINS},
                "e": [interp(x, y, w) for x, y in zip(a["e"], b["e"])]}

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

    cache = {}
    def vt_c(X, t, s):
        k = (X, t, s)
        if k not in cache:
            cache[k] = vt(X, t, s)
        return cache[k]

    damage, comps = {}, {}
    for X in ("F", "L", "A"):
        for m in GATE_M_METRICS:
            for t in TARGETS:
                key = "%s-N:%s:%s:%s" % (X, split, m, tstr(t))
                if iso[X][t]["status"] != "COMPARABLE":
                    damage[key] = {"status": "NOT_REACHED", "word": None}
                    continue
                vals = {s: vt_c(X, t, s) for s in seeds}
                e, _ = boots(vals, m, key, 95)
                e.update({"secondary": SECONDARY, "status": "COMPARABLE", "word": None})
                damage[key] = e
    for X in ("L", "A"):
        for m in GATE_M_METRICS:
            for t in TARGETS:
                key = "%s-F:%s:%s:%s" % (X, split, m, tstr(t))
                if iso[X][t]["status"] != "COMPARABLE" or iso["F"][t]["status"] != "COMPARABLE":
                    comps[key] = {"status": "NOT_REACHED", "word": None}
                    continue
                primary = split == "TEST" and t == Fraction("0.80") and m == "D1-diff"
                level = 97.5 if primary else 95
                vals = {}
                for s in seeds:
                    a, b = vt_c(X, t, s), vt_c("F", t, s)
                    vals[s] = {"d": {d: [x - y for x, y in zip(a["d"][d], b["d"][d])] for d in DOMAINS},
                               "e": [x - y for x, y in zip(a["e"], b["e"])]}
                e, pts = boots(vals, m, key, level)
                e.update({"ci_percentiles": list(ci_pcts(level)), "label": label, "primary": primary,
                          "secondary": None if primary else SECONDARY})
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


# ============================================================================================ the termination check

def load(root, rel):
    with open(os.path.join(root, rel), "rb") as f:
        b = f.read()
    return json.loads(b.decode("utf-8")), hashlib.sha256(b).hexdigest()


def git(root, *args):
    r = subprocess.run(["git", *args], cwd=root, capture_output=True)
    return r.returncode, r.stdout, r.stderr


def run_names(dose):
    out = []
    for m in ("Z0", "P+", "F", "S", "Y", "L", "A"):
        seeds = dose["controls"][m]["seeds"] if m in ("Z0", "P+") else dose["seeds"]["training_seeds"]
        out += ["%s-seed%d" % (m, s) for s in seeds]
    return out


def manifest_check(root, dm, dose, C):
    """Part (1): every file and field of DATA_MANIFEST.json reported_values exists."""
    base = "metrix/e1-v1/"
    present, missing, outputs = [], [], []
    deep = {
        "results/step1_record.json": [("files", k) for k in ("facts.jsonl", "train_F.jsonl", "train_S.jsonl",
                                       "train_Y.jsonl", "dev_qa.jsonl", "candidates.json", "anchor_text.jsonl",
                                       "general_dev.jsonl", "d2_dev.jsonl")]
                                     + [("leakage", "checks", k) for k in ("L1", "L2", "L3a", "L3b", "L4", "L5", "L6", "L7", "L8")],
        "results/preflight_record.json": [("preflight", "runs", m, "mean_seconds_steps_2_on") for m in "FLA"]
                                         + [("preflight", "measured_seconds", "t_ev"), ("preflight", "peak_memory_bytes"),
                                            ("preflight", "estimate", "estimate_hours"), ("preflight", "st11_bound_hours")]
                                         # stage D (ruling item 4, V1-I34): the in-training evaluation and the memory check
                                         + [("preflight", "runs", m, "in_training_evaluation", k) for m in "FLA"
                                            for k in ("steps", "evaluation", "after_step", "seconds")]
                                         + [("preflight", "memory_check", k) for k in ("total_memory", "fraction", "measured",
                                                                                       "bound_bytes", "methods", "over")],
        "results/n_dev_record.json": [("summary", k) for k in ("acc_learned", "acc_unread", "acc_learned:natural",
                                       "acc_learned:random", "acc_cb", "acc_d2", "levels")]
                                     + [("summary", "levels", k) for k in ("D1-all", "D1-diff", "D1-same")]
                                     + [("units", k) for k in ("scores", "scores_cb", "d1", "d2")],
        "results/gate_d_record.json": [("z0", s, k) for s in ("101", "202", "303") for k in ("parameters", "state_sha256", "units")]
                                      + [("p_plus", "metrics", m, k) for m in ("D1-all", "D1-diff", "D1-same", "D2")
                                         for k in ("101", "202", "303", "avg")]
                                      + [("p_plus", "per_unit"), ("reproducibility", "units"),
                                         ("noise", "D1-all", "sigma_N"), ("noise", "D1-diff", "sigma_N"),
                                         ("noise", "D1-same", "sigma_N"), ("noise", "D2", "sigma_N"), ("g_d5",),
                                         ("gate_d", "conditions", "G-D1"), ("gate_d", "conditions", "G-D2"),
                                         ("gate_d", "conditions", "G-D3"), ("gate_d", "conditions", "G-D4"),
                                         ("gate_d", "gate_d_status"), ("gate_d", "d2_status")],
        "results/margin_record.json": [("margin", k) for k in ("formula", "sigma_N", "input_record", "m")]
                                      + [("margin", "input_record", "sha256"), ("margin", "input_record", "commit")]
                                      + [("margin", "m", k) for k in ("D1-all", "D1-diff", "D1-same", "D2")],
        "results/gate0_record.json": [("values", k) for k in ("S_own_mapping", "G0.1", "G0.2", "G0.3", "G0.4", "G0.5",
                                       "G0.6", "G0.7", "G0.8", "G0.9", "AllCorrect_DEV")]
                                     + [("comparisons", k) for k in ("F-N:avg", "S-N:avg", "Y-N:avg", "F-N:101",
                                        "Spill-F:avg", "Spill-S:avg", "Spill-Y:avg")]
                                     + [("d0_damage", a, s, m) for a in "FSY" for s in ("101", "202", "303", "avg")
                                        for m in ("D1-all", "D1-diff", "D1-same", "D1-books", "D1-c4", "D1-fineweb",
                                                  "D1-wikitext", "D2")],
        "results/selection_freeze_record.json": [("iso", m, tstr(t)) for m in "FLA" for t in TARGETS]
                                                + [("dev_comparisons", "comparisons"), ("dev_comparisons", "damage"),
                                                   ("g_d5", "spearman_d1diff_d2"), ("test_checkpoints",)],
        "results/st10_record.json": [("counts", k) for k in ("L3a", "L3b", "L4", "L5", "L6", "L8")]
                                    + [("files", k) for k in ("test_qa.jsonl", "general_test.jsonl", "d2_test.jsonl")]
                                    + [("exclusions", "D1"), ("exclusions", "D2")],
        "results/test_evaluation_result.json": [("values", "T", k) for k in ("T1", "T2", "T3")]
                                               + [("iso_test", "acq_test"), ("iso_test", "damage"), ("final", "final_status")],
    }
    run_deep = [("dose_points",), ("accounting",), ("checkpoints",), ("finite",)]
    dp_deep = [("acq",), ("summary", "acc_learned:natural"), ("summary", "acc_learned:random"), ("summary", "acc_unread"),
               ("summary", "spill"), ("summary", "fpr"), ("summary", "acc_cb")] + \
              [("summary", "damage", m, k) for m in ("D1-all", "D1-diff", "D1-same", "D1-books", "D1-c4", "D1-fineweb",
                                                     "D1-wikitext") for k in ("dnll", "ppl_degradation_pct")] + \
              [("summary", "damage", "D2", "acc_d2"), ("summary", "damage", "D2", "damage"), ("units", "scores"),
               ("units", "scores_cb"), ("units", "d1"), ("units", "d2"), ("accounting",)]
    for ent in dm["reported_values"]:
        f, fields = ent["file"], [x.strip() for x in ent["field"].split(",")]
        if f.endswith("audit/termination_check.*"):
            outputs.append(f)
            print("  [output of this check] %s (field %s): written by the data-auditor as audit/termination_check_d.py, "
                  "audit/stdout/impl_d/id_termination_check.txt, audit/termination_check_drill_d.md" % (
                      f, ent["field"]))
            continue
        targets = []
        if "<run>" in f:
            targets = [(f.replace("<run>", r), fields) for r in run_names(dose)]
        elif f.endswith("experiment_record_*.json"):
            d = os.path.join(root, os.path.dirname(f))
            names = sorted(x for x in os.listdir(d) if re.fullmatch(r"experiment_record_.*\.json", x)) if os.path.isdir(d) else []
            if len(names) != 2:
                missing.append("%s: %d files (protocol 14: two records)" % (f, len(names)))
            targets = [(os.path.join(os.path.dirname(f), x), fields) for x in names]
        elif " and " in f:
            jf, dd = [x.strip() for x in f.split(" and ")]
            targets = [(jf, fields)]
            dpath = os.path.join(root, dd)
            items = os.listdir(dpath) if os.path.isdir(dpath) else []
            if items:
                present.append("%s (%d files)" % (dd, len(items)))
            else:
                missing.append("%s: directory missing or empty" % dd)
        else:
            targets = [(f, fields)]
        for tf, flds in targets:
            p = os.path.join(root, tf)
            if not os.path.isfile(p):
                missing.append("%s: file missing" % tf)
                continue
            rec = json.load(open(p, encoding="utf-8"))
            for fld in flds:
                C.top_pairs = getattr(C, "top_pairs", 0) + 1
                if fld in rec:
                    present.append("%s: %s" % (tf, fld))
                else:
                    missing.append("%s: field %s missing" % (tf, fld))
            rel = tf[len(base):] if tf.startswith(base) else tf
            extra = deep.get(rel, [])
            if "/runs/" in tf:
                extra = run_deep + [("dose_points", i) + x for i in range(len(rec.get("dose_points", []))) for x in dp_deep]
                if tf.split("/")[-1].startswith("S-"):
                    extra += [("dose_points", 0, "summary", "s_own_mapping")]
            for x in extra:
                if get(rec, x) is MISSING:
                    missing.append("%s: %s missing" % (tf, "/".join(str(y) for y in x)))
                else:
                    present.append("%s: %s" % (tf, "/".join(str(y) for y in x)))
            if rel == "results/st10_record.json":
                ap = os.path.join(root, base + "audit/st10_test_counts.json")
                if os.path.isfile(ap):
                    present.append("audit/st10_test_counts.json (data-auditor counts, V1-I24)")
                else:
                    missing.append("audit/st10_test_counts.json missing (V1-I24)")
    return present, missing, outputs


def main(root):
    C = Checker()
    E = "metrix/e1-v1/"
    dm, _ = load(root, E + "DATA_MANIFEST.json")
    dose, _ = load(root, E + "DOSE_SPACE.json")
    dmg, _ = load(root, E + "DAMAGE_MANIFEST.json")
    boot_seed = dm["seeds"]["BOOTSTRAP_SEED"]
    print("=" * 100)
    print("termination check (data-auditor; protocol v1 section 14) on the clone", root)
    for a in (("rev-parse", "HEAD"), ("branch", "--show-current"), ("status", "--short")):
        rc, out, _ = git(root, *a)
        print("$ git %s -> %s" % (" ".join(a), out.decode().strip() or "(empty)"))
    print("LABEL.txt:", open(os.path.join(root, E + "LABEL.txt"), encoding="utf-8").read().strip().replace("\n", " / "))
    print("BOOTSTRAP_SEED (DATA_MANIFEST.json seeds):", boot_seed)

    # ------------------------------------------------------------------------------------------- (1) the list
    print("\n(1) DATA_MANIFEST.json reported_values: files and fields")
    present, missing, outputs = manifest_check(root, dm, dose, C)
    print("  %d reported_values entries; %d (file, field) pairs named by them after expanding runs/<run>.json to the %d "
          "runs of DOSE_SPACE.json and experiment_record_*.json to the two records; plus test_details/ (non-empty) and "
          "audit/st10_test_counts.json (V1-I24); plus the deeper items of each entry's text" % (
              len(dm["reported_values"]), getattr(C, "top_pairs", 0), len(run_names(dose))))
    print("  present: %d items; missing: %d" % (len(present), len(missing)))
    for m in missing:
        print("  MISSING:", m)

    # ------------------------------------------------------------------------------------------- (2) recompute
    print("\n(2) recompute from the committed per-unit values")
    recs = {}
    try:
        recompute(root, E, dm, dose, dmg, boot_seed, C, recs)
    except Exception as exc:   # a record that cannot be read as the check needs is a failure, not a crash
        import traceback
        C.leaf("recompute", "the recomputation stopped: %s: %s" % (type(exc).__name__, exc), "completed", "stopped")
        traceback.print_exc(file=sys.stdout)
    report(C, recs, present, missing)
    return 0 if C.ok else 1


def recompute(root, E, dm, dose, dmg, boot_seed, C, recs):

    def R(rel):
        if rel not in recs:
            recs[rel] = load(root, E + rel)
        return recs[rel][0]

    seeds = dose["seeds"]["training_seeds"]
    ladder = dose["dose"]["ladder_passes"]
    d0 = dose["dose"]["d0_passes"]
    d0_index = ladder.index(d0) + 1
    N = R("results/n_dev_record.json")
    NU = N["units"]
    facts = Facts(NU["qa"])
    print("  fact order (first appearance in n_dev_record units.qa): %d facts; learned natural %s" % (
        len(facts.order), facts.group(True, "natural")))
    gd_tol = (1e-4, 1e-5, 1e-4, 1e-4)   # protocol 7.5 G-D1 / G-D4, 9.1 G0.8: scores, NLL, D2 letter scores, top-2 gap

    # ---- N
    fn = "results/n_dev_record.json"
    unit_consistency(C, "N", N, fn, ["units"], NU)
    ns = fact_summary(facts, NU)
    ns["acc_d2"] = Fraction(sum(d2_correct(NU)), len(NU["d2"]))
    C.check("N", N, fn, ["summary"], dict(ns, levels=levels(NU)))
    g03 = {"acc_cb": float(ns["acc_cb"]), "acc_learned": float(ns["acc_learned"]),
           "acc_learned:natural": float(ns["acc_learned:natural"]), "acc_learned:random": float(ns["acc_learned:random"]),
           "acc_unread": float(ns["acc_unread"])}
    C.check("N", N, fn, ["g03_values"], g03)

    def g03_holds(v):
        return (0.15 <= v["acc_learned"] <= 0.35 and all(0.10 <= v["acc_learned:" + s] <= 0.40 for s in ("natural", "random"))
                and 0.10 <= v["acc_unread"] <= 0.40 and 0.15 <= v["acc_cb"] <= 0.35)      # protocol 9.1 G0.3, B22
    C.check("N", N, fn, ["g03_holds"], g03_holds(g03))
    for k in ("frozen_commit", "kind", "label", "mode", "st2", "state_sha256"):
        C.note_cover(fn, (k,))

    # ---- runs
    runs = {}
    n_d1 = len(NU["d1"])
    for rn in run_names(dose):
        fr = "results/runs/%s.json" % rn
        rec = R(fr)
        runs[rn] = rec
        m, s = rn.split("-seed")
        s = int(s)
        cat = "run"
        C.check(cat, rec, fr, ["method"], m)
        C.check(cat, rec, fr, ["seed"], s)
        C.check(cat, rec, fr, ["run"], rn)
        C.check(cat, rec, fr, ["base_state_sha256"], N["state_sha256"])
        curve = m in ("F", "L", "A")
        passes = ladder if curve else [dose["training_contract"]["passes"][m]]
        spp = rec["steps_per_pass"]
        C.check(cat, rec, fr, ["steps_run"], passes[-1] * spp)
        dps = rec["dose_points"]
        C.check(cat, rec, fr, ["dose_points"], [{"pass": p, "step": p * spp, "dose_index": (i + 1) if curve else None}
                                                for i, p in enumerate(passes)])
        log = rec["log"]
        # training contract: lr schedule (protocol 11, V1-I12), B3 order, anchor schedule (2.6)
        cfg = rec["config"]
        peak, wu = cfg["learning_rate"], rec["warmup_steps"]
        C.check("x:run_contract", rec, fr, ["warmup_steps"], spp)
        bsz = cfg["batch"]
        nrows = spp * bsz
        for i, e in enumerate(log):
            st = e["step"]
            C.check("x:run_contract", rec, fr, ["log", i, "step"], i + 1)
            C.check("x:run_contract", rec, fr, ["log", i, "lr"], peak * st / wu if st <= wu else peak)
            k = (st - 1) // spp + 1
            perm = list(range(nrows))
            rng_rule(s, "order:%d" % k).shuffle(perm)
            j = (st - 1) % spp
            C.check("x:run_contract", rec, fr, ["log", i, "rows"], perm[j * bsz:(j + 1) * bsz])
            C.check("x:run_contract", rec, fr, ["log", i, "pass"], k)
            if m == "A":
                C.check("x:run_contract", rec, fr, ["log", i, "anchor_docs"], [(4 * st + q) % 512 for q in range(4)])
        acqs = []
        for i, dp in enumerate(dps):
            base = ["dose_points", i]
            u = dp["units"]
            unit_consistency(C, cat, rec, fr, base + ["units"], u)
            sm = fact_summary(facts, u, NU)
            sm["damage"] = damage_summary(u, NU)
            if m == "S":
                sq, _, scb, _ = fact_values({"qa": u["s_mapping_qa"], "cb": u["s_mapping_cb"]})
                sm["s_own_mapping"] = {"acc_cb": mean_frac(scb.values()), "acc_qa_learned": mean_frac(sq.values()),
                                       "facts": len(sq)}
            C.check(cat, rec, fr, base + ["summary"], sm)
            C.check(cat, rec, fr, base + ["acq"], sm["acq"])
            acqs.append(sm["acq"])
            st = dp["step"]
            sub = log[:st]
            P = rec["params_forward"]
            ft = sum(e["fact_tokens"] for e in sub)
            acc = {"steps": st, "fact_tokens": ft, "params_forward": P, "train_flops": 6 * P * ft,
                   "wall_seconds": sub[-1]["seconds"]}
            if m == "A":
                at = sum(e["anchor_tokens"] for e in sub)
                acc["anchor_tokens"] = at
                acc["anchor_flops"] = 8 * P * at          # 2 P T_anchor + 6 P T_anchor (protocol 11, B18)
            C.check(cat, rec, fr, base + ["accounting"], acc)
        # checkpoints: protocol 6.7 (the rule for F, L, A; always: F at d0, final of S, Y, P+, Z0)
        sr = save_reasons(acqs) if curve else [[] for _ in dps]
        exp_saved = []
        for i, dp in enumerate(dps):
            reasons = ["6.7 t=%s" % t for t in sr[i]]
            if m == "F" and dp["pass"] == d0:
                reasons.append("always: F at d0")
            if not curve:
                reasons.append("always: %s final" % m)
            C.check(cat, rec, fr, ["dose_points", i, "save_reasons"], reasons)
            C.check(cat, rec, fr, ["dose_points", i, "checkpoint", "pass"] if reasons else ["dose_points", i, "checkpoint"],
                    dp["pass"] if reasons else None)
            if reasons and dp["checkpoint"]:
                exp_saved.append(dp["checkpoint"]["state_sha256"])
        C.check(cat, rec, fr, ["checkpoints"], [{"state_sha256": h} for h in exp_saved])
        fin = all(math.isfinite(x) for dp in dps for part in ("qa", "cb") for q in dp["units"][part] for x in q["scores"]) \
            and all(math.isfinite(w["nll"]) for dp in dps for w in dp["units"]["d1"]) \
            and all(math.isfinite(x) for dp in dps for q in dp["units"]["d2"] for x in q["scores"]) \
            and all(math.isfinite(e["loss"]) for e in log)
        C.check(cat, rec, fr, ["finite"], fin)
        last = dps[-1]["accounting"]
        C.check(cat, rec, fr, ["accounting", "steps"], last["steps"])
        C.check(cat, rec, fr, ["accounting", "fact_tokens"], last["fact_tokens"])
        C.check(cat, rec, fr, ["accounting", "train_flops"], last["train_flops"])
        C.check(cat, rec, fr, ["accounting", "params_forward"], last["params_forward"])
        if m == "A":
            C.check(cat, rec, fr, ["accounting", "anchor_tokens"], last["anchor_tokens"])
            C.check(cat, rec, fr, ["accounting", "anchor_flops"], last["anchor_flops"])
        C.check(cat, rec, fr, ["params_forward"], last["params_forward"])
        if m == "L":   # LoRA: the base is frozen; its state_sha256 before and after training equal
            C.leaf(cat, "%s: frozen base state_sha256 before == after" % rn, rec["frozen_sha256_before"], rec["frozen_sha256_after"])
            C.note_cover(fr, ("frozen_sha256_before",))
            C.note_cover(fr, ("frozen_sha256_after",))
    print("  runs: %d records" % len(runs))

    # ---- Gate D
    fg = "results/gate_d_record.json"
    G = R(fg)
    zs = dose["controls"]["Z0"]["seeds"]
    ps = dose["controls"]["P+"]["seeds"]
    for s in zs:
        z = runs["Z0-seed%d" % s]
        zu = z["dose_points"][-1]["units"]
        uc = unit_compare(zu, NU, *gd_tol)
        C.check("gate_d", G, fg, ["z0", str(s), "units"], uc)
        C.check("gate_d", G, fg, ["z0", str(s), "n_state_sha256"], N["state_sha256"])
        C.check("gate_d", G, fg, ["z0", str(s), "state_sha256"], z["checkpoints"][-1]["state_sha256"])
        C.check("gate_d", G, fg, ["z0", str(s), "state_sha256_equal_to_N_report_only"],
                z["checkpoints"][-1]["state_sha256"] == N["state_sha256"])
        par = G["z0"][str(s)]["parameters"]
        C.check("gate_d:consistency", G, fg, ["z0", str(s), "parameters", "all_equal"], len(par["unequal"]) == 0)
        C.note_cover(fg, ("z0", str(s), "parameters", "tensors"))
    zd = {s: d1_by_domain(runs["Z0-seed%d" % s]["dose_points"][-1]["units"]["d1"], NU["d1"]) for s in zs}
    ze = {s: [a - b for a, b in zip(d2_correct(NU), d2_correct(runs["Z0-seed%d" % s]["dose_points"][-1]["units"]))]
          for s in zs}
    C.check("gate_d", G, fg, ["z0", "damage", "metrics"], damage_bootstraps(zd, ze, zs, "Z0-N:DEV", boot_seed, n_d1))
    C.check("gate_d", G, fg, ["z0", "damage", "per_unit"],
            {str(s): {"d": [w for d in DOMAINS for w in zd[s][d]], "e": ze[s]} for s in zs})
    pd = {s: d1_by_domain(runs["P+-seed%d" % s]["dose_points"][-1]["units"]["d1"], NU["d1"]) for s in ps}
    pe = {s: [a - b for a, b in zip(d2_correct(NU), d2_correct(runs["P+-seed%d" % s]["dose_points"][-1]["units"]))]
          for s in ps}
    pmet = damage_bootstraps(pd, pe, ps, "P+-N:DEV", boot_seed, n_d1)
    C.check("gate_d", G, fg, ["p_plus", "metrics"], pmet)
    C.check("gate_d", G, fg, ["p_plus", "per_unit"],
            {str(s): {"d": [w for d in DOMAINS for w in pd[s][d]], "e": pe[s]} for s in ps})
    rep = G["reproducibility"]
    p101 = runs["P+-seed%d" % ps[0]]
    C.check("gate_d", G, fg, ["reproducibility", "run"], "P+-seed%d" % ps[0])
    C.check("gate_d", G, fg, ["reproducibility", "state_sha256_saved"], p101["checkpoints"][-1]["state_sha256"])
    C.check("gate_d", G, fg, ["reproducibility", "state_sha256_equal"],
            rep["state_sha256_saved"] == rep["state_sha256_reloaded"])
    C.note_cover(fg, ("reproducibility", "state_sha256_reloaded"))
    C.check("gate_d", G, fg, ["reproducibility", "units"],
            unit_compare(p101["dose_points"][-1]["units"], rep["evaluation_after_reload"], *gd_tol))
    unit_consistency(C, "gate_d", G, fg, ["reproducibility", "evaluation_after_reload"], rep["evaluation_after_reload"])
    noise = {}
    nby = d1_by_domain(NU["d1"])
    for mtr in ("D1-all", "D1-diff", "D1-same"):
        r, sd = boot_d1(nby, METRIC_DOMAINS[mtr], boot_seed, "N:DEV:%s:level" % mtr)
        noise[mtr] = {"level": r["point"], "sigma_N": sd, "m": 2.0 * sd, "purpose": r["purpose"], "replicates": B_REPLICATES}
    r, sd = boot_d2(d2_correct(NU), boot_seed, "N:DEV:D2:level")
    noise["D2"] = {"level": r["point"], "sigma_N": sd, "m": 2.0 * sd, "purpose": r["purpose"], "replicates": B_REPLICATES}
    C.check("gate_d", G, fg, ["noise"], noise)
    C.check("gate_d", G, fg, ["g_d5"], {str(s): {"D1-diff": pmet["D1-diff"][str(s)]["point"], "D2": pmet["D2"][str(s)]["point"]}
                                         for s in ps})
    g3 = dmg["gate_d"]["G-D3"]
    mb = {"D1-all": 0.10, "D1-diff": 0.10, "D1-same": 0.20}                    # protocol 7.5 G-D2
    z_ok = all(G["z0"][str(s)]["parameters"]["all_equal"] and unit_compare(runs["Z0-seed%d" % s]["dose_points"][-1]["units"],
                                                                           NU, *gd_tol)["satisfied"] for s in zs)
    g4_ok = rep["state_sha256_saved"] == rep["state_sha256_reloaded"] and \
        unit_compare(p101["dose_points"][-1]["units"], rep["evaluation_after_reload"], *gd_tol)["satisfied"]
    d1c = {}
    for mtr in ("D1-all", "D1-diff", "D1-same"):
        fp = math.isfinite(noise[mtr]["sigma_N"]) and noise[mtr]["sigma_N"] > 0
        d1c["G-D2 sigma_N(%s) finite and > 0" % mtr] = fp
        d1c["G-D2 m(%s) <= %g" % (mtr, mb[mtr])] = fp and noise[mtr]["m"] <= mb[mtr]
    pdd = pmet["D1-diff"]
    d1c["G-D3 P+ D1-diff seed-average >= %g" % g3["D1-diff"]["seed_average_min"]] = pdd["avg"]["point"] >= g3["D1-diff"]["seed_average_min"]
    d1c["G-D3 P+ D1-diff CI95 lower > %g" % g3["D1-diff"]["ci95_lower_gt"]] = pdd["avg"]["ci_low"] > g3["D1-diff"]["ci95_lower_gt"]
    d1c["G-D3 P+ D1-diff every seed >= %g" % g3["D1-diff"]["per_seed_min"]] = all(pdd[str(s)]["point"] >= g3["D1-diff"]["per_seed_min"] for s in ps)
    p2 = pmet["D2"]
    d2c = {"G-D2 sigma_N(D2) finite and > 0": math.isfinite(noise["D2"]["sigma_N"]) and noise["D2"]["sigma_N"] > 0,
           "G-D3 P+ D2 seed-average >= %g" % g3["D2"]["seed_average_min"]: p2["avg"]["point"] >= g3["D2"]["seed_average_min"],
           "G-D3 P+ D2 CI95 lower > %g" % g3["D2"]["ci95_lower_gt"]: p2["avg"]["ci_low"] > g3["D2"]["ci95_lower_gt"],
           "G-D3 P+ D2 every seed > %g" % g3["D2"]["per_seed_gt"]: all(p2[str(s)]["point"] > g3["D2"]["per_seed_gt"] for s in ps)}
    conds = {"G-D1": z_ok, "G-D4": g4_ok, "G-D2": all(v for k, v in d1c.items() if k.startswith("G-D2")),
             "G-D3": all(v for k, v in d1c.items() if k.startswith("G-D3"))}
    smoke = N.get("mode") == "smoke"
    C.check("gate_d", G, fg, ["gate_d", "conditions"], conds)
    C.check("gate_d", G, fg, ["gate_d", "d1_conditions"], d1c)
    C.check("gate_d", G, fg, ["gate_d", "d2_conditions"], d2c)
    passed = all(conds.values())
    formal_gd = "PASS" if passed else "PIPELINE_NOT_QUALIFIED"
    formal_d2 = ("QUALIFIED" if all(d2c.values()) else "D2_NOT_QUALIFIED") if passed else None
    print("  Gate D by the protocol (formal reading, informational in the smoke): %s, D2 %s, failed D1 conditions %s"
          % (formal_gd, formal_d2, sorted(k for k, v in d1c.items() if not v)))
    if smoke:
        C.check("gate_d", G, fg, ["gate_d"], {"gate_d_status": "NOT_TESTED", "d2_status": "NOT_TESTED", "reasons": [],
                                              "st14": False, "note": SMOKE_NOTE, "label": SMOKE_LABEL})
    else:
        reasons = (["IMPLEMENTATION_FAIL"] if not (z_ok and g4_ok) else []) + sorted(k for k, v in d1c.items() if not v)
        C.check("gate_d", G, fg, ["gate_d"], {"gate_d_status": formal_gd, "reasons": reasons, "st14": not passed})
    for k in ("frozen_commit", "kind", "label", "mode"):
        C.note_cover(fg, (k,))

    # ---- margin
    fmr = "results/margin_record.json"
    MR = R(fmr)
    mult = float(dmg["margin"]["multiplier"])
    C.check("margin", MR, fmr, ["margin"], {"formula": "m(M) = %g * sigma_N(M)" % mult, "multiplier": mult,
                                            "sigma_N": {k: noise[k]["sigma_N"] for k in noise},
                                            "m": {k: mult * noise[k]["sigma_N"] for k in noise}})
    com = MR["margin"]["input_record"]["commit"]
    rc, blob, _ = git(root, "show", "%s:%sresults/gate_d_record.json" % (com, E))
    C.check("margin", MR, fmr, ["margin", "input_record", "sha256"], hashlib.sha256(blob).hexdigest() if rc == 0 else "<git show failed>")
    C.leaf("margin", "gate_d_record.json at HEAD equals the input record", recs[fg][1], MR["margin"]["input_record"]["sha256"])
    rc, _, _ = git(root, "merge-base", "--is-ancestor", com, "HEAD")
    C.leaf("margin", "input_record commit %s is an ancestor of HEAD" % com[:12], True, rc == 0)
    rc, out, _ = git(root, "log", "-1", "--format=%H", "--", E + "results/gate_d_record.json")
    C.check("margin", MR, fmr, ["margin", "input_record", "commit"], out.decode().strip())
    # ordering: Gate D record < MARGIN_RECORD < first step-6 training record; selection freeze < TEST-stage records (ST15, ST13)
    rc, out, _ = git(root, "log", "--reverse", "--format=%H", "--name-only")
    order, cur = {}, None
    for ln in out.decode().splitlines():
        if re.fullmatch(r"[0-9a-f]{40}", ln.strip()):
            cur = len(order)
            order.setdefault("__commits__", 0)
            continue
        if ln.strip():
            order.setdefault(ln.strip(), cur)
    def first(p):
        return order.get(E + p)
    C.leaf("x:process", "commit order: gate_d_record < margin_record", True, first("results/gate_d_record.json") < first("results/margin_record.json"))
    for rn in ("F-seed101", "S-seed101", "Y-seed101", "L-seed101", "A-seed101"):
        C.leaf("x:process", "commit order: margin_record < runs/%s (ST15)" % rn, True, first("results/margin_record.json") < first("results/runs/%s.json" % rn))
    for p in ("results/st10_record.json", "results/test_evaluation_result.json", "results/test_details/N.json"):
        C.leaf("x:process", "commit order: selection_freeze_record < %s (ST13)" % p, True,
               first("results/selection_freeze_record.json") < first(p))
    C.leaf("x:process", "commit order: gate0_record < runs/L-seed101 (step 7 before step 8)", True,
           first("results/gate0_record.json") < first("results/runs/L-seed101.json"))

    # ---- Gate 0
    f0 = "results/gate0_record.json"
    G0 = R(f0)
    st1 = R("results/step1_record.json")
    fsc = {s: fact_values(runs["F-seed%d" % s]["dose_points"][d0_index - 1]["units"])[0] for s in seeds}
    ssc = {s: fact_values(runs["S-seed%d" % s]["dose_points"][-1]["units"])[0] for s in seeds}
    ysc = {s: fact_values(runs["Y-seed%d" % s]["dose_points"][-1]["units"])[0] for s in seeds}
    nsc = fact_values(NU)[0]
    L, U = facts.group(True), facts.group(False)

    def cmp_facts(arm_sc, split, label, nsc_, group_learned=True, prefix=None, level=95):
        out = {}
        grp = L if group_learned else U
        for s in seeds:
            d = {f: arm_sc[s][f] - nsc_[f] for f in grp}
            out[str(s)] = boot_facts(facts.by_stratum(group_learned, d), boot_seed, "%s:%s:%d" % (prefix or label, split, s), level)
        avgsc = {f: sum((arm_sc[s][f] for s in seeds), Fraction(0)) / len(seeds) for f in grp}
        d = {f: avgsc[f] - nsc_[f] for f in grp}
        out["avg"] = boot_facts(facts.by_stratum(group_learned, d), boot_seed, "%s:%s:avg" % (prefix or label, split), level)
        return out

    comps = {}
    for arm, sc in (("F", fsc), ("S", ssc), ("Y", ysc)):
        c = cmp_facts(sc, "DEV", "%s-N" % arm, nsc)
        for k, v in c.items():
            comps["%s-N:%s" % (arm, k)] = v
        c = cmp_facts(sc, "DEV", None, nsc, group_learned=False, prefix="Spill-%s" % arm)
        for k, v in c.items():
            comps["Spill-%s:%s" % (arm, k)] = v
    C.check("gate0", G0, f0, ["comparisons"], comps)
    over = sorted(k for k, v in st1["leakage"]["checks"].items() if not v["within_limit"])
    allfin = all(r["finite"] for r in runs.values()) and all(math.isfinite(x) for q in NU["qa"] + NU["cb"] for x in q["scores"]) \
        and all(math.isfinite(w["nll"]) for w in NU["d1"])
    fdp = {s: runs["F-seed%d" % s]["dose_points"][d0_index - 1] for s in seeds}
    facc = {s: fact_summary(facts, fdp[s]["units"]) for s in seeds}
    acc_avg = float(mean_frac(facc[s]["acq"] for s in seeds))
    g08 = {}
    for s in seeds:
        g08[str(s)] = unit_compare(fdp[s]["units"], G0["g08_second_evaluations"][str(s)], *gd_tol)
        unit_consistency(C, "gate0", G0, f0, ["g08_second_evaluations", str(s)], G0["g08_second_evaluations"][str(s)])
    som = {}
    for s in seeds:
        u = runs["S-seed%d" % s]["dose_points"][-1]["units"]
        sq, _, scb, _ = fact_values({"qa": u["s_mapping_qa"], "cb": u["s_mapping_cb"]})
        som[str(s)] = {"acc_cb": mean_frac(scb.values()), "acc_qa_learned": mean_frac(sq.values()), "facts": len(sq)}
    allc_dev = {"N": fact_summary(facts, NU)["all_correct_learned"]}
    for arm in ("F", "S", "Y"):
        for s in seeds:
            rr = runs["%s-seed%d" % (arm, s)]
            dp = rr["dose_points"][d0_index - 1] if arm == "F" else rr["dose_points"][-1]
            allc_dev["%s-seed%d" % (arm, s)] = fact_summary(facts, dp["units"])["all_correct_learned"]
    vals = {"G0.1": {"leakage_result": st1["leakage"]["result"], "over_limit": over},
            "G0.2": {"all_finite": allfin, "nonfinite": []},
            "G0.3": g03,
            "G0.4": {"acc_cb_by_seed": {str(s): float(facc[s]["acc_cb"]) for s in seeds}},
            "G0.5": {"acc_avg": acc_avg, "delta_avg": comps["F-N:avg"],
                     "delta_by_seed": {str(s): comps["F-N:%d" % s]["point"] for s in seeds}},
            "G0.6": {"point": comps["S-N:avg"]["point"], "ci_high": comps["S-N:avg"]["ci_high"], "delta_avg": comps["S-N:avg"]},
            "G0.7": {"point": comps["Y-N:avg"]["point"], "ci_high": comps["Y-N:avg"]["ci_high"], "delta_avg": comps["Y-N:avg"]},
            "G0.8": {"checkpoints": g08},
            "G0.9": {"acc_avg_F_at_32_passes": float(mean_frac(fact_summary(facts, runs["F-seed%d" % s]["dose_points"][-1]["units"])["acq"]
                                                                for s in seeds)), "report_only": True},
            "S_own_mapping": som, "AllCorrect_DEV": allc_dev}
    C.check("gate0", G0, f0, ["values"], vals)
    # G0.9 cross-check of the dose point index of 32 passes
    C.leaf("gate0", "G0.9 dose point is %d passes" % ladder[-1], ladder[-1], runs["F-seed%d" % seeds[0]]["dose_points"][-1]["pass"])
    d0d = {}
    for arm in ("F", "S", "Y"):
        d0d[arm] = {}
        per = {}
        for s in seeds:
            rr = runs["%s-seed%d" % (arm, s)]
            dp = rr["dose_points"][d0_index - 1] if arm == "F" else rr["dose_points"][-1]
            per[s] = damage_summary(dp["units"], NU)
            d0d[arm][str(s)] = per[s]
        avg = {}
        for mtr in per[seeds[0]]:
            if mtr == "D2":
                avg[mtr] = {k: sum(per[s][mtr][k] for s in seeds) / len(seeds) for k in ("acc_d2", "damage")}
            else:
                v = sum(per[s][mtr]["dnll"] for s in seeds) / len(seeds)
                avg[mtr] = {"dnll": v, "ppl_degradation_pct": 100.0 * (math.exp(v) - 1.0)}
        d0d[arm]["avg"] = avg
    C.check("gate0", G0, f0, ["d0_damage"], d0d)
    sat = {"G0.1": vals["G0.1"]["leakage_result"] == "PASS" and not over, "G0.2": allfin, "G0.3": g03_holds(g03),
           "G0.4": all(v >= 0.90 for v in vals["G0.4"]["acc_cb_by_seed"].values()),
           "G0.5": acc_avg >= 0.70 and comps["F-N:avg"]["ci_low"] > 0 and all(comps["F-N:%d" % s]["point"] > 0 for s in seeds),
           "G0.6": comps["S-N:avg"]["point"] <= 0.05 and comps["S-N:avg"]["ci_high"] <= 0.12,
           "G0.7": comps["Y-N:avg"]["point"] <= 0.05 and comps["Y-N:avg"]["ci_high"] <= 0.12,
           "G0.8": all(g08[str(s)]["satisfied"] for s in seeds)}          # protocol 9.1 (Pilot section 8 values)
    notes = {k: None for k in sat}
    if not sat["G0.3"]:
        notes["G0.3"] = "需重新校准"
    if not sat["G0.5"] and acc_avg < 0.40:
        notes["G0.5"] = "对该模型与该训练量过难"
    if smoke:
        C.check("gate0", G0, f0, ["gate0"], {"conditions": {k: {"satisfied": sat[k], "note": notes[k], "reason": None} for k in sat},
                                            "gate0_status": "NOT_TESTED", "reasons": [], "note": SMOKE_NOTE, "label": SMOKE_LABEL})
    if not smoke:   # B14 reasons (formal mode; not exercised by the smoke drill)
        rs = {"G0.1": "IMPLEMENTATION_FAIL", "G0.2": "IMPLEMENTATION_FAIL", "G0.3": None, "G0.4": "OPTIMIZATION_FAIL",
              "G0.5": "OPTIMIZATION_FAIL" if not sat["G0.4"] else "OPTIMIZATION_OR_CAPACITY_UNRESOLVED",
              "G0.6": "IMPLEMENTATION_FAIL", "G0.7": "IMPLEMENTATION_FAIL", "G0.8": "IMPLEMENTATION_FAIL"}
        cond = {k: {"satisfied": sat[k], "note": notes[k], "reason": None if sat[k] else rs[k]} for k in sat}
        C.check("gate0", G0, f0, ["gate0"], {"conditions": cond, "gate0_status": "PASS" if all(sat.values()) else "PIPELINE_NOT_QUALIFIED",
                                            "reasons": sorted({c["reason"] for c in cond.values() if c["reason"]})})
    print("  Gate 0 by the protocol (formal reading, informational in the smoke): %s; unsatisfied %s" % (
        "PASS" if all(sat.values()) else "PIPELINE_NOT_QUALIFIED", sorted(k for k, v in sat.items() if not v)))
    for k in ("frozen_commit", "kind", "label", "mode"):
        C.note_cover(f0, (k,))

    # ---- selection freeze record (6.4, 6.8, G-D5)
    fs = "results/selection_freeze_record.json"
    SF = R(fs)
    curves = {m: {str(s): [Fraction(dp["acq"]) for dp in runs["%s-seed%d" % (m, s)]["dose_points"]] for s in seeds} for m in "FLA"}
    C.check("freeze", SF, fs, ["curves"], curves)
    iso_exp, comparable, iso_struct, test_ck = {}, {}, {}, []
    for m in "FLA":
        iso_exp[m], comparable[m], iso_struct[m] = {}, {}, {}
        for t in TARGETS:
            sd = {}
            st_all = True
            ww, lo_, hi_ = {}, {}, {}
            for s in seeds:
                a = curves[m][str(s)]
                status, js, reason = bracket(a, t)
                rr = runs["%s-seed%d" % (m, s)]
                if status == "BRACKETED":
                    w = (t - a[js - 2]) / (a[js - 1] - a[js - 2])
                    def ck(j):
                        c = rr["dose_points"][j - 1]["checkpoint"]
                        return c["state_sha256"] if c else "<not saved>"
                    sd[str(s)] = {"j_star": js, "status": "BRACKETED", "reason": None, "w": w, "w_float": float(w),
                                  "lo": {"acq": a[js - 2], "dose_index": js - 1, "passes": ladder[js - 2], "state_sha256": ck(js - 1)},
                                  "hi": {"acq": a[js - 1], "dose_index": js, "passes": ladder[js - 1], "state_sha256": ck(js)}}
                    ww[s], lo_[s], hi_[s] = w, js - 1, js
                else:
                    st_all = False
                    sd[str(s)] = {"status": "NOT_REACHED"}
                    if reason != "tau_DEV":
                        sd[str(s)]["reason"] = reason
                        sd[str(s)]["j_star"] = None
                    else:   # the wording of the tau_DEV reason is the Executor's; only its presence is checked
                        rr_ = get(SF, ("iso", m, tstr(t), "seeds", str(s), "reason"))
                        C.leaf("freeze", "iso %s %s seed %s: a tau_DEV reason is given" % (m, tstr(t), s), True,
                               isinstance(rr_, str) and rr_ not in ("never crossed t from below", "first dose point already >= t"))
                        C.note_cover(fs, ("iso", m, tstr(t), "seeds", str(s), "reason"))
                        C.note_cover(fs, ("iso", m, tstr(t), "seeds", str(s), "j_star"))
            cst = "COMPARABLE" if st_all else "NOT_REACHED"
            iso_exp[m][tstr(t)] = {"status": cst, "seeds": sd}
            comparable[m][tstr(t)] = cst
            iso_struct[m][t] = {"status": cst, "w": ww, "lo": lo_, "hi": hi_}
    C.check("freeze", SF, fs, ["iso"], iso_exp)
    C.check("freeze", SF, fs, ["comparable"], comparable)
    for m in "FLA":
        for t in TARGETS:
            if iso_struct[m][t]["status"] == "COMPARABLE":
                for s in seeds:
                    for j in (iso_struct[m][t]["lo"][s], iso_struct[m][t]["hi"][s]):
                        key = ("%s-seed%d" % (m, s), j)
                        if key not in [(x["run"], x["dose_index"]) for x in test_ck]:
                            c = runs[key[0]]["dose_points"][j - 1]["checkpoint"]
                            test_ck.append({"run": key[0], "dose_index": j, "method": m, "seed": s, "passes": ladder[j - 1],
                                            "state_sha256": c["state_sha256"] if c else "<not saved>"})
    rec_ck = sorted(SF["test_checkpoints"], key=lambda x: (x.get("run"), x.get("dose_index")))
    C.leaf("freeze", "test_checkpoints (set, sorted by run and dose index)", json.dumps(sorted(test_ck, key=lambda x: (x["run"], x["dose_index"])), sort_keys=True),
           json.dumps(rec_ck, sort_keys=True))
    C.note_cover(fs, ("test_checkpoints",))
    margins = MR["margin"]["m"]
    C.check("freeze", SF, fs, ["margins"], {k: float(v) for k, v in margins.items()})
    C.check("freeze", SF, fs, ["d2_status"], G["gate_d"]["d2_status"])

    def dev_units_at(X, s, j):
        u = runs["%s-seed%d" % (X, s)]["dose_points"][j - 1]["units"]
        return {"d": d1_by_domain(u["d1"], NU["d1"]),
                "e": [a - b for a, b in zip(d2_correct(NU), d2_correct(u))]}
    d2q = (G["gate_d"]["d2_status"] != "D2_NOT_QUALIFIED")
    gm = gate_m("DEV", iso_struct, dev_units_at, seeds, boot_seed, margins, d2q, n_d1_units=n_d1)
    if smoke:
        for part in ("comparisons", "damage"):
            for v in gm[part].values():
                if "label" in v:
                    v["label"] = SMOKE_LABEL
    C.check("freeze", SF, fs, ["dev_comparisons"], gm)
    # G-D5
    models, pairs = [], []
    order_names = ["P+-seed%d" % s for s in ps] + ["F-seed%d" % s for s in seeds] + ["S-seed%d" % s for s in seeds] + \
                  ["Y-seed%d" % s for s in seeds] + ["L-seed%d" % s for s in seeds] + ["A-seed%d" % s for s in seeds]
    for rn in order_names:
        rr = runs[rn]
        for dp in rr["dose_points"]:
            name = "%s@%s" % (rn, dp["dose_index"] if dp["dose_index"] is not None else dp["pass"])
            dm_ = damage_summary(dp["units"], NU)
            models.append(name)
            pairs.append([dm_["D1-diff"]["dnll"], dm_["D2"]["damage"]])
    rec_models = get(SF, ("g_d5", "models"))
    rec_models = rec_models if isinstance(rec_models, list) else []
    rec_pairs_l = get(SF, ("g_d5", "pairs"))
    rec_pairs_l = rec_pairs_l if isinstance(rec_pairs_l, list) else []
    C.leaf("freeze", "g_d5 models (as a set)", repr(sorted(models)), repr(sorted(rec_models)))
    C.note_cover(fs, ("g_d5", "models"))
    rec_pairs = dict(zip(rec_models, rec_pairs_l))
    for name, pr in zip(models, pairs):
        if name in rec_pairs:
            idx = rec_models.index(name)
            C.check("freeze", SF, fs, ["g_d5", "pairs", idx], pr)
        else:
            C.leaf("freeze", "g_d5 pair %s" % name, pr, MISSING)
    C.check("freeze", SF, fs, ["g_d5", "n"], len(models))
    C.check("freeze", SF, fs, ["g_d5", "report_only"], True)
    C.check("freeze", SF, fs, ["g_d5", "spearman_d1diff_d2"], spearman([p[0] for p in pairs], [p[1] for p in pairs]))
    for k in ("frozen_commit", "kind", "label", "mode"):
        C.note_cover(fs, (k,))

    # ---- step 10-11 records (synthetic in the smoke)
    ft = "results/test_evaluation_result.json"
    TE = R(ft)
    synthetic = "synthetic" in TE
    tmodels = {"N": (N["state_sha256"], ["qa", "em", "cb", "d1", "d2"])}
    for s in seeds:
        tmodels["F-seed%d@%d" % (s, d0_index)] = (runs["F-seed%d" % s]["dose_points"][d0_index - 1]["checkpoint"]["state_sha256"], ["qa", "em"])
        for arm in ("S", "Y"):
            tmodels["%s-seed%d" % (arm, s)] = (runs["%s-seed%d" % (arm, s)]["checkpoints"][-1]["state_sha256"], ["qa", "em"])
    for c in test_ck:
        nm = "%s@%d" % (c["run"], c["dose_index"])
        if nm in tmodels:
            tmodels[nm] = (tmodels[nm][0], sorted(set(tmodels[nm][1]) | {"d1", "d2"}, key=["qa", "em", "cb", "d1", "d2"].index))
        else:
            tmodels[nm] = (c["state_sha256"], ["qa", "em", "d1", "d2"])
    C.check("test", TE, ft, ["models"], {k: {"state_sha256": v[0], "parts": v[1]} for k, v in tmodels.items()})
    C.leaf("test", "TEST models (set)", sorted(tmodels), sorted(TE["models"]))
    tdet = {}
    for nm in tmodels:
        rel = "results/test_details/%s.json" % nm
        rec, sha = load(root, E + rel)
        recs[rel] = (rec, sha)
        tdet[nm] = rec
        C.check("test", TE, ft, ["units", nm], {"file": E + rel, "sha256": sha, "parts": tmodels[nm][1]})
        C.check("test", rec, rel, ["model"], nm)
        unit_consistency(C, "test", rec, rel, ["units"], rec["units"])
        for k in ("frozen_commit", "kind", "label", "mode", "synthetic"):
            C.note_cover(rel, (k,))
    TN = tdet["N"]["units"]
    tfacts = Facts(TN["qa"])
    C.leaf("test", "TEST fact order equals DEV fact order", facts.order, tfacts.order)
    summ, sfe = {}, {}
    for nm in tmodels:
        u = tdet[nm]["units"]
        sm = fact_summary(tfacts, u, None if nm == "N" else TN, em=True)
        if nm == "N":
            sm["acc_d2"] = Fraction(sum(d2_correct(u)), len(u["d2"]))
            sm["levels"] = levels(u)
        summ[nm] = sm
        sfe[nm] = {"em_learned": sm["em_learned"], "em_unread": sm["em_unread"], "fpr": sm["fpr"],
                   "spill": sm.get("spill")}
    C.check("test", TE, ft, ["summaries"], summ)
    C.check("test", TE, ft, ["spill_fpr_em"], sfe)
    tsc = {nm: fact_values(tdet[nm]["units"])[0] for nm in tmodels}
    tf = {s: tsc["F-seed%d@%d" % (s, d0_index)] for s in seeds}

    def cmp_avg(arm_sc, prefix):
        avgsc = {f: sum((arm_sc[s][f] for s in seeds), Fraction(0)) / len(seeds) for f in tfacts.group(True)}
        d = {f: avgsc[f] - tsc["N"][f] for f in tfacts.group(True)}
        return boot_facts(tfacts.by_stratum(True, d), boot_seed, prefix)
    t1 = cmp_avg(tf, "F-N:TEST:avg")
    t2 = {arm: cmp_avg({s: tsc["%s-seed%d" % (arm, s)] for s in seeds}, "%s-N:TEST:avg" % arm) for arm in ("S", "Y")}
    nts = summ["N"]
    t3 = {"acc_cb": float(nts["acc_cb"]), "acc_learned": float(nts["acc_learned"]),
          "acc_learned:natural": float(nts["acc_learned:natural"]), "acc_learned:random": float(nts["acc_learned:random"]),
          "acc_unread": float(nts["acc_unread"])}
    T = {"T1": {"acc_avg": float(mean_frac(summ["F-seed%d@%d" % (s, d0_index)]["acq"] for s in seeds)), "delta_avg": t1},
         "T2": {arm: {"point": t2[arm]["point"], "ci_high": t2[arm]["ci_high"], "delta_avg": t2[arm]} for arm in ("S", "Y")},
         "T3": t3}
    C.check("test", TE, ft, ["values", "T"], T)
    tsat = {"T1": T["T1"]["acc_avg"] >= 0.70 and t1["ci_low"] > 0,
            "T2": all(t2[a]["point"] <= 0.05 and t2[a]["ci_high"] <= 0.12 for a in ("S", "Y")),
            "T3": g03_holds(t3)}
    if smoke:
        C.check("test", TE, ft, ["values", "judged"], {"conditions": {k: {"satisfied": v, "reason": None,
                                                                          "note": "需重新校准" if k == "T3" and not v else None}
                                                                      for k, v in tsat.items()},
                                                       "test_status": "NOT_TESTED", "reasons": [], "label": SMOKE_LABEL,
                                                       "note": SMOKE_NOTE})
    else:           # B24 reasons (formal mode; not exercised by the smoke drill)
        rs = {"T1": "OPTIMIZATION_OR_CAPACITY_UNRESOLVED", "T2": "IMPLEMENTATION_FAIL", "T3": None}
        cond = {k: {"satisfied": v, "reason": None if v else rs[k], "note": "需重新校准" if k == "T3" and not v else None}
                for k, v in tsat.items()}
        C.check("test", TE, ft, ["values", "judged"], {"conditions": cond,
                                                       "test_status": "PASS" if all(tsat.values()) else "PIPELINE_NOT_QUALIFIED",
                                                       "reasons": sorted({c["reason"] for c in cond.values() if c["reason"]})})
    # Acq_TEST and match (6.5); TEST Gate M (9.3-9.4); final (9.7)
    acq_test, match = {}, {}
    for m in "FLA":
        for t in TARGETS:
            if iso_struct[m][t]["status"] == "COMPARABLE":
                v = sum(((1 - iso_struct[m][t]["w"][s]) * summ["%s-seed%d@%d" % (m, s, iso_struct[m][t]["lo"][s])]["acq"]
                         + iso_struct[m][t]["w"][s] * summ["%s-seed%d@%d" % (m, s, iso_struct[m][t]["hi"][s])]["acq"])
                        for s in seeds) / len(seeds)
                acq_test["%s:%s" % (m, tstr(t))] = v
    for k, v in acq_test.items():
        m, t = k.split(":")
        if m == "F":
            match[k] = None
        elif "F:" + t in acq_test:
            match[k] = "MATCH_FAILED" if abs(v - acq_test["F:" + t]) > TAU_TEST else "MATCHED"
    C.check("test", TE, ft, ["iso_test", "acq_test"], {k: {"acq_test": v, "status": match.get(k)} for k, v in acq_test.items()})

    def test_units_at(X, s, j):
        u = tdet["%s-seed%d@%d" % (X, s, j)]["units"]
        return {"d": d1_by_domain(u["d1"], TN["d1"]), "e": [a - b for a, b in zip(d2_correct(TN), d2_correct(u))]}
    tgm = gate_m("TEST", iso_struct, test_units_at, seeds, boot_seed, margins, d2q, match=match, n_d1_units=len(TN["d1"]))
    C.check("test", TE, ft, ["iso_test", "damage"], tgm["damage"])
    C.check("test", TE, ft, ["comparisons"], tgm["comparisons"])
    prim = {k: v for k, v in tgm["comparisons"].items() if v.get("primary") or (":TEST:D1-diff:0.80" in k)}
    if smoke:
        C.check("test", TE, ft, ["final"], {"final_status": "NOT_TESTED", "label": SMOKE_LABEL, "note": SMOKE_NOTE,
                                           "primary": prim})
    words_ok = all(v.get("word") is not None for v in prim.values())
    formal_final = "PASS" if words_ok else ("NOT_REACHED" if any(v["status"] == "NOT_REACHED" for v in prim.values()) else "MATCH_FAILED")
    if not smoke:   # protocol 9.7 (formal mode; not exercised by the smoke drill)
        g0s, gds, ts = G0["gate0"]["gate0_status"], G["gate_d"]["gate_d_status"], TE["values"]["judged"]["test_status"]
        fin = "PIPELINE_NOT_QUALIFIED" if (g0s != "PASS" or ts != "PASS" or gds != "PASS") else formal_final
        C.check("test", TE, ft, ["final", "final_status"], fin)
        C.check("test", TE, ft, ["final", "primary"], prim)
    print("  final status by 9.7 rule 3 if Gate 0, T1-T3 and Gate D had passed (informational): %s" % formal_final)
    for k in ("frozen_commit", "kind", "label", "mode", "synthetic"):
        C.note_cover(ft, (k,))

    # st10 and the data-auditor's counts (synthetic in the smoke: consistency only)
    f10 = "results/st10_record.json"
    S10 = R(f10)
    ac, _ = load(root, E + "audit/st10_test_counts.json")
    for k in ("L6", "L8"):
        C.check("st10", S10, f10, ["counts", k], {"D1": ac[k]["D1"], "D2": ac[k]["D2"]})
    C.check("st10", S10, f10, ["files", "general_test.jsonl"], ac["general_test_sha256"])
    C.check("st10", S10, f10, ["files", "d2_test.jsonl"], ac["d2_test_sha256"])
    for k in ("L3a", "L3b", "L4", "L5"):
        C.check("st10", S10, f10, ["counts", k], 0)          # protocol 3: limit 0 (synthetic in the smoke)
    for k in ("D1", "D2"):
        C.check("st10", S10, f10, ["exclusions", k], {})     # synthetic stage: no TEST unit excluded
    print("  st10: synthetic counts (no TEST exists); compared with audit/st10_test_counts.json and the limits only")

    # step 1 and preflight (values with no committed per-unit inputs: consistency and limits)
    f1 = "results/step1_record.json"
    for k, v in st1["leakage"]["checks"].items():
        val = v["value"]
        within = all(x <= v["limit"] for x in val.values()) if isinstance(val, dict) else val <= v["limit"]
        C.check("step1", st1, f1, ["leakage", "checks", k, "within_limit"], within)
    C.check("step1", st1, f1, ["leakage", "result"], "PASS" if all(v["within_limit"] for v in st1["leakage"]["checks"].values()) else "FAIL")
    for k, v in st1["files"].items():
        C.check("step1", st1, f1, ["environment", "data_hashes", k], v)
    fp = "results/preflight_record.json"
    PF = R(fp)
    p = PF["preflight"]
    ms = dict(p["measured_seconds"])
    for mth in "FLA":
        ps_ = p["runs"][mth]["per_step_seconds"]
        C.check("preflight", PF, fp, ["preflight", "runs", mth, "mean_seconds_steps_2_on"], sum(ps_[1:]) / len(ps_[1:]))
        C.check("preflight", PF, fp, ["preflight", "runs", mth, "steps"], len(ps_))
        C.check("preflight", PF, fp, ["preflight", "measured_seconds", "t_" + mth], p["runs"][mth]["mean_seconds_steps_2_on"])
    C.check("preflight", PF, fp, ["preflight", "measured_seconds", "t_save"], p["checkpoint"]["seconds"])
    H = float(dose["training_contract"]["gpu_hours_limit"])
    coef = [(1.0, "G"), (26.0, "t_load"), (2880.0, "t_F"), (2880.0, "t_L"), (2880.0, "t_A"), (3150.0, "t_F"),
            (107.0, "t_ev"), (45.0, "t_save"), (61.0, "t_reload"), (46 * 1.26, "t_ev"), (9 * 0.53, "t_ev")]   # protocol 12
    terms = [[c, k, c * ms[k]] for c, k in coef]
    E_h = sum(t[2] for t in terms) / 3600.0
    C.check("preflight", PF, fp, ["preflight", "estimate"], {"terms": terms, "estimate_hours": E_h, "bound_hours": 0.875 * H,
                                                             "exceeds": E_h > 0.875 * H, "measured": ms})
    C.check("preflight", PF, fp, ["preflight", "estimate_hours"], E_h)
    C.check("preflight", PF, fp, ["preflight", "st11_bound_hours"], 0.875 * H)
    C.check("preflight", PF, fp, ["preflight", "st11"], "within bound" if E_h <= 0.875 * H else p["st11"])
    # stage D (Review Gate ruling 2026-12-02 item 4, V1-I34): the in-training evaluation of F, L, A after the protocol's
    # 20 preflight steps (protocol 10 step 2) and the memory check; on the CPU nothing is measured and nothing stops
    for mth in "FLA":
        C.check("preflight:V1-I34", PF, fp, ["preflight", "runs", mth, "in_training_evaluation"],
                {"steps": None, "evaluation": None, "after_step": 20})
        sec = get(PF, ("preflight", "runs", mth, "in_training_evaluation", "seconds"))
        C.note_cover(fp, ["preflight", "runs", mth, "in_training_evaluation", "seconds"])
        C.leaf("preflight:V1-I34", "%s:preflight/runs/%s/in_training_evaluation/seconds is a positive number" % (fp, mth),
               True, isinstance(sec, (int, float)) and not isinstance(sec, bool) and sec > 0)
        print("  preflight %s in_training_evaluation: %s" % (mth, get(PF, ("preflight", "runs", mth, "in_training_evaluation"))))
    mc = get(PF, ("preflight", "memory_check"))
    C.check("preflight:V1-I34", PF, fp, ["preflight", "memory_check"],
            {"total_memory": None, "fraction": "4/5", "measured": False, "bound_bytes": None, "methods": {}, "over": []})
    C.leaf("preflight:V1-I34", "%s:preflight/memory_check has exactly the keys total_memory, fraction, measured, "
           "bound_bytes, methods, over" % fp, ["bound_bytes", "fraction", "measured", "methods", "over", "total_memory"],
           sorted(mc) if isinstance(mc, dict) else mc)
    C.leaf("preflight:V1-I34", "%s:preflight has no 'stopped' (no memory stop on the CPU)" % fp, True, "stopped" not in p)
    print("  preflight memory_check:", mc)

    # experiment records (template fields; Actual equals the records)
    tmpl = ["Experiment ID", "Hypothesis", "Purpose", "Independent Variable", "Controls", "Environment (CPU/GPU, commit, seed)",
            "Input (data SHA, split SHA)", "Hyperparameter budget", "Compute accounting (tokens / steps / FLOPs / wall-clock)",
            "Expected (pre-registered)", "Acceptance (quantified)", "Stop Conditions", "Positive control result",
            "Negative control result", "Statistical plan", "Actual", "Status", "Interpretation", "Non-claims", "Next (single)"]
    for x in sorted(os.listdir(os.path.join(root, E + "results"))):
        if not x.startswith("experiment_record_"):
            continue
        rel = "results/" + x
        er = R(rel)
        C.leaf("exp_record", "%s: Pilot section 10 template fields present (20)" % x, True, all(k in er["template"] for k in tmpl))
        C.check("exp_record", er, rel, ["template", "Actual", "gate0"], G0["gate0"])
        C.check("exp_record", er, rel, ["template", "Actual", "gate_d"], G["gate_d"])
        C.check("exp_record", er, rel, ["template", "Actual", "comparable"], comparable)
        C.check("exp_record", er, rel, ["template", "Actual", "runs_completed"], sorted(runs))
        C.check("exp_record", er, rel, ["template", "Status"], "NOT_TESTED" if smoke else TE["final"]["final_status"])
        for rn_, rr_ in runs.items():
            C.check("x:exp_record_accounting_copy", er, rel, ["template", "Compute accounting (tokens / steps / FLOPs / wall-clock)", "runs", rn_,
                                            "accounting"], {k: v for k, v in rr_["accounting"].items()})
        C.check("exp_record", er, rel, ["template", "Actual", "positive_control", "G-D3"], G["gate_d"]["d1_conditions"])
        C.check("exp_record", er, rel, ["template", "Actual", "positive_control", "D2"], G["gate_d"]["d2_conditions"])
        C.check("exp_record", er, rel, ["template", "Actual", "negative_control", "G-D1"], G["gate_d"]["conditions"]["G-D1"])
        # V1-I33 (ruling on stage C, item 4): the stop names its step (no stop here: None) and Actual.records_written
        # lists the step and run records the command wrote. The smoke is one command: steps 1-9 write the 28 step and
        # run records of protocol section 10 steps 1-9; the synthetic TEST stage adds st10_record.json and
        # test_evaluation_result.json (its per-unit files test_details/*.json and audit/st10_test_counts.json are not
        # step or run records: printed below, not compared).
        C.check("exp_record", er, rel, ["template", "Stop Conditions", "stop"], None)
        steps19 = sorted([E + "results/" + y for y in ("step1_record.json", "preflight_record.json", "n_dev_record.json",
                                                         "gate_d_record.json", "margin_record.json", "gate0_record.json",
                                                         "selection_freeze_record.json")]
                         + [E + "results/runs/%s.json" % rn for rn in run_names(dose)])
        exp_w = steps19 if "steps1-9" in x else sorted(steps19 + [E + "results/st10_record.json",
                                                                   E + "results/test_evaluation_result.json"])
        C.check("exp_record", er, rel, ["template", "Actual", "records_written"], exp_w)
        got_w = get(er, ("template", "Actual", "records_written"))
        if isinstance(got_w, list):
            C.leaf("exp_record", "%s: every records_written path is a file of the clone" % x, True,
                   all(isinstance(w, str) and os.path.isfile(os.path.join(root, w)) for w in got_w))
            print("  %s: records_written %d paths; files the same command wrote that are not listed (informational): "
                  "%s" % (x, len(got_w), sorted(set(E + "results/test_details/%s.json" % nm for nm in tmodels)
                                                | {E + "audit/st10_test_counts.json"}) if "steps10-12" in x else "none"))



def report(C, recs, present, missing):
    print("\n  comparisons by category (items / mismatches):")
    for cat in sorted(C.by_cat):
        print("    %-22s %6d / %d" % (cat, C.by_cat[cat][0], C.by_cat[cat][1]))
    print("\n  recorded leaves not compared (grouped by path pattern; per file):")
    for rel, (rec, _) in sorted(recs.items()):
        cov = C.covered.get(rel, set())
        groups = {}
        for lp in leaves(rec):
            if any(lp[:i] in cov for i in range(len(lp) + 1)):
                continue
            groups.setdefault(pattern(lp), 0)
            groups[pattern(lp)] += 1
        if groups:
            print("    %s:" % rel)
            for g, n in sorted(groups.items()):
                print("      %5d  %s" % (n, g))
    main_n = sum(v[0] for k, v in C.by_cat.items() if not k.startswith("x:"))
    main_bad = [b for b in C.bad if not b.startswith("x:")]
    extra_n = sum(v[0] for k, v in C.by_cat.items() if k.startswith("x:"))
    extra_bad = [b for b in C.bad if b.startswith("x:")]
    print("\n" + "=" * 100)
    print("RESULT termination check (protocol 14 (2): values recomputed from the committed per-unit values and the "
          "protocol rules): compared %d items, %d mismatches; reported_values list (protocol 14 (1)): %d present, %d missing"
          % (main_n, len(main_bad), len(present), len(missing)))
    for k in ("TEST", "DEV"):
        print("D2 rows %s (every D2 row of the %s): %d; correctness recomputed from the 4 letter scores and answer_index "
              "and compared row by row with the recorded flag: %d; rows where the flag would have to stand in (no valid "
              "answer_index): %d" % (k, "TEST details results/test_details/*.json" if k == "TEST" else
                                     "DEV per-unit values of every other record", *D2_ROWS[k]))
    for b in main_bad:
        print("  MISMATCH:", b)
    for m in missing:
        print("  MISSING:", m)
    print("EXTRA consistency checks of the data-auditor (training contract of the logs, commit order, copies between "
          "records; not values of protocol 14 (2)): %d items, %d differences" % (extra_n, len(extra_bad)))
    for b in extra_bad:
        print("  DIFFERENCE:", b)
    ok = not main_bad and not missing
    print("TERMINATION CHECK:", "PASS" if ok else "FAIL")
    C.ok = ok


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "."))
