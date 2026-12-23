#!/usr/bin/env python3
"""METRIX-E1-V1B termination check (protocol v1b section 10 step 13, section 14; ST17; RUNBOOK_A100_V1B section 6 item 2).

data-auditor's own script.  Python standard library only; it imports nothing from the Executor's code
(metrix/e1-v1b/src, metrix/e1-v1/src, run_v1b.py).  It reads only the given fresh clone of the pushed branch.

  python3 -I termination_check.formal.py --clone <clone dir> [--json-out <path>] [--workers N]

(1) every file and field of TARGET_SPACE.json: reported_values exists in the clone;
(2) every summary value, CI, a_q, s_t, iso status, match status, conclusion word and final status that can be derived
    from the committed per-unit values is recomputed here and compared with the record (floats: |diff| <= 1e-12;
    exact fractions: exact; int / str / bool / None: exact).

Printed: numbers, ids, counts and verdicts only (no question, answer or other text of any data file).
"""
import argparse
import glob
import hashlib
import json
import math
import os
import random
import subprocess
import sys
from fractions import Fraction as Fr
from multiprocessing import Pool

TOL = 1e-12
SEEDS = ("101", "202", "303")
TS = ("0.70", "0.80")
MAIN_ORDER = ("F", "A", "L")          # protocol 10 a: main experiment order F, A, L
CMP_PAIRS = (("A", "F"), ("L", "F"))
SECONDARY = "次要"


# =============================================================================================== comparison ledger

class Ledger:
    def __init__(self):
        self.compared = 0
        self.mismatches = []
        self.sections = {}
        self.cur = None
        self.unit_compared = 0

    def section(self, name):
        self.cur = name
        self.sections.setdefault(name, [0, 0])
        print("\n=== %s" % name)

    def _count(self, ok, path, rec, exp, unit=False):
        self.compared += 1
        if unit:
            self.unit_compared += 1
        self.sections[self.cur][0] += 1
        if not ok:
            self.sections[self.cur][1] += 1
            self.mismatches.append(path)
            print("MISMATCH %s recorded=%s recomputed=%s" % (path, _short(rec), _short(exp)))
        return ok

    def leaf(self, path, rec, exp, unit=False):
        return self._count(_leaf_ok(rec, exp), path, rec, exp, unit)

    def tree(self, path, rec, exp, unit=False, quiet=False):
        """Full comparison: identical key sets, identical list lengths, leaves by _leaf_ok. Returns (n, bad)."""
        n0, b0 = self.compared, len(self.mismatches)
        self._tree(path, rec, exp, unit)
        n, b = self.compared - n0, len(self.mismatches) - b0
        if not quiet:
            print("%s %s (%d values)" % ("OK      " if b == 0 else "MISMATCH", path, n))
        return n, b

    def _tree(self, path, rec, exp, unit):
        if isinstance(exp, dict):
            if not isinstance(rec, dict):
                self._count(False, path, type(rec).__name__, "dict", unit)
                return
            for k in sorted(set(rec) | set(exp), key=str):
                p = "%s.%s" % (path, k)
                if k not in rec:
                    self._count(False, p, "<absent>", "<present>", unit)
                elif k not in exp:
                    self._count(False, p, "<present>", "<not expected>", unit)
                else:
                    self._tree(p, rec[k], exp[k], unit)
        elif isinstance(exp, (list, tuple)):
            if not isinstance(rec, list) or len(rec) != len(exp):
                self._count(False, path + ".len", len(rec) if isinstance(rec, list) else type(rec).__name__,
                            len(exp), unit)
                return
            for i, (a, b) in enumerate(zip(rec, exp)):
                self._tree("%s[%d]" % (path, i), a, b, unit)
        else:
            self.leaf(path, rec, exp, unit)

    def sub(self, path, rec, exp, unit=False, quiet=False):
        """Partial comparison: only the keys of `exp` (each must exist in the record)."""
        n0, b0 = self.compared, len(self.mismatches)
        for k, v in exp.items():
            p = "%s.%s" % (path, k)
            if not isinstance(rec, dict) or k not in rec:
                self._count(False, p, "<absent>", "<present>", unit)
            else:
                self._tree(p, rec[k], v, unit)
        n, b = self.compared - n0, len(self.mismatches) - b0
        if not quiet:
            print("%s %s (%d values)" % ("OK      " if b == 0 else "MISMATCH", path, n))
        return n, b


def _short(v):
    s = repr(v)
    return s if len(s) <= 80 else s[:77] + "..."


def _isnum(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _leaf_ok(rec, exp):
    if isinstance(exp, Fr):
        if isinstance(rec, str):
            try:
                return Fr(rec) == exp
            except (ValueError, ZeroDivisionError):
                return False
        if _isnum(rec):                       # the record stores the exact value as a float
            return abs(float(rec) - float(exp)) <= TOL
        return False
    if exp is None or isinstance(exp, (bool, str)):
        return type(rec) is type(exp) and rec == exp
    if isinstance(exp, int):
        return type(rec) is int and rec == exp
    if isinstance(exp, float):
        if not _isnum(rec):
            return False
        if math.isnan(exp) or math.isnan(rec):
            return False
        return abs(float(rec) - exp) <= TOL
    raise TypeError("leaf of type %s" % type(exp).__name__)


# ============================================================================================ statistics (own code)

def rng_for(seed, purpose):
    # DATA_MANIFEST.json seeds.rng_rule
    h = hashlib.sha256(("%d:%s" % (seed, purpose)).encode("utf-8")).digest()
    return random.Random(int.from_bytes(h[:8], "big"))


def pct(sorted_vals, p):
    # interpretation B11: linear interpolation at (B - 1) * p / 100
    x = (len(sorted_vals) - 1) * p / 100.0
    i = int(math.floor(x))
    j = min(i + 1, len(sorted_vals) - 1)
    return sorted_vals[i] + (sorted_vals[j] - sorted_vals[i]) * (x - i)


def sd_sample(xs):
    m = sum(xs) / len(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))


def boot_worker(job):
    """job = (key, kind, purpose, groups, ci, seed, B). kind 'strat': groups = lists resampled separately
    (D1 domains: statistic = mean of group means; facts: statistic = mean over all drawn); 'flat': one list.
    ci None -> returns the sample SD of the replicates (sigma_N)."""
    key, kind, purpose, groups, ci, seed, B = job
    r = rng_for(seed, purpose)
    reps = []
    if kind == "d1":
        for _ in range(B):
            reps.append(sum(sum(r.choices(g, k=len(g))) / len(g) for g in groups) / len(groups))
    elif kind == "fact":
        n = sum(len(g) for g in groups)
        for _ in range(B):
            tot = 0.0
            for g in groups:
                tot += sum(r.choices(g, k=len(g)))
            reps.append(tot / n)
    elif kind == "d2":
        g = groups[0]
        n = len(g)
        for _ in range(B):
            reps.append(sum(r.choices(g, k=n)) / n)
    else:
        raise ValueError(kind)
    if ci is None:
        return key, ("sd", sd_sample(reps))
    reps.sort()
    return key, ("ci", pct(reps, ci[0]), pct(reps, ci[1]))


def avg_ranks(xs):
    idx = sorted(range(len(xs)), key=lambda i: xs[i])
    out = [0.0] * len(xs)
    i = 0
    while i < len(idx):
        j = i
        while j + 1 < len(idx) and xs[idx[j + 1]] == xs[idx[i]]:
            j += 1
        for k in range(i, j + 1):
            out[idx[k]] = (i + j) / 2.0 + 1.0
        i = j + 1
    return out


def spearman(xs, ys):
    a, b = avg_ranks(xs), avg_ranks(ys)
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    num = sum((u - ma) * (v - mb) for u, v in zip(a, b))
    den = math.sqrt(sum((u - ma) ** 2 for u in a) * sum((v - mb) ** 2 for v in b))
    return None if den == 0 else num / den


# ================================================================================================== context

class Ctx:
    def __init__(self, clone):
        self.clone = clone
        self.base = os.path.join(clone, "metrix", "e1-v1b")
        self.res = os.path.join(self.base, "results")
        dm = self.j("DATA_MANIFEST.json")
        dmg = self.j("DAMAGE_MANIFEST.json")
        self.boot_seed = dm["seeds"]["BOOTSTRAP_SEED"]
        self.B = dmg["statistics"]["replicates"]
        self.domains = tuple(dmg["d1"]["domains"])
        diff = set(dmg["d1"]["anchor_source_groups"]["different"])
        same = set(dmg["d1"]["anchor_source_groups"]["same"])
        self.d1_groups = {"D1-all": self.domains,
                          "D1-diff": tuple(d for d in self.domains if d in diff),
                          "D1-same": tuple(d for d in self.domains if d in same)}
        for d in self.domains:
            self.d1_groups["D1-" + d] = (d,)
        # protocol 9.3: D1-all, D1-diff, D1-same, D1-books, D1-c4, D1-wikitext (D1-fineweb == D1-same), D2
        self.cmp_metrics = ("D1-all", "D1-diff", "D1-same") + tuple(
            "D1-" + d for d in self.domains if d not in same) + ("D2",)
        self.word_metrics = ("D1-all", "D1-diff", "D1-same", "D2")
        ts = self.j("TARGET_SPACE.json")
        self.ts = ts
        self.ci95 = [2.5, 97.5]
        self.ci_primary = [1.25, 98.75]       # protocol 9.4 (Bonferroni over 2: 97.5 %)
        self.jobs = []
        self.boot = {}

    def j(self, rel):
        with open(os.path.join(self.base, rel), encoding="utf-8") as f:
            return json.load(f)

    def r(self, rel):
        with open(os.path.join(self.res, rel), encoding="utf-8") as f:
            return json.load(f)

    # ---------------------------------------------------------------- bootstrap scheduling
    def add_d1(self, purpose, metric, delta, dom_of, ci):
        groups = [[v for v, d in zip(delta, dom_of) if d == dd] for dd in self.d1_groups[metric]]
        self.jobs.append((purpose, "d1", purpose, groups, ci, self.boot_seed, self.B))

    def add_d2(self, purpose, delta, ci):
        self.jobs.append((purpose, "d2", purpose, [list(delta)], ci, self.boot_seed, self.B))

    def add_fact(self, purpose, d_by_stratum, ci):
        self.jobs.append((purpose, "fact", purpose, d_by_stratum, ci, self.boot_seed, self.B))

    def run_jobs(self, workers):
        jobs = [j for j in self.jobs if j[0] not in self.boot]
        seen = set()
        uniq = []
        for j in jobs:
            if j[0] in seen:
                continue
            seen.add(j[0])
            uniq.append(j)
        print("bootstrap jobs: %d (replicates %d each, seed %d, workers %d)" % (len(uniq), self.B, self.boot_seed,
                                                                              workers))
        with Pool(workers) as p:
            for key, val in p.imap_unordered(boot_worker, uniq, chunksize=1):
                self.boot[key] = val
        self.jobs = []


# ============================================================================================ facts & evaluations

def fact_meta(qa_rows):
    order = []
    seen = set()
    for r in qa_rows:
        if r["fact_id"] not in seen:
            seen.add(r["fact_id"])
            order.append(r["fact_id"])
    exp = {}
    strat = {}
    for f in order:
        parts = f.split("-")
        exp[f] = {"L": "learned", "U": "unread"}[parts[1]]   # SPLIT_MANIFEST fact_ids: E1V1-L-* / E1V1-U-*
        strat[f] = {"nat": "natural", "rnd": "random"}[parts[3]]
    return order, exp, strat


class Facts:
    def __init__(self, n_qa_rows):
        self.order, self.exp, self.strat = fact_meta(n_qa_rows)
        self.g = {"learned": [f for f in self.order if self.exp[f] == "learned"],
                  "unread": [f for f in self.order if self.exp[f] == "unread"]}
        for e in ("learned", "unread"):
            for s in ("natural", "random"):
                self.g["%s:%s" % (e, s)] = [f for f in self.order if self.exp[f] == e and self.strat[f] == s]


def mean_fr(d, ids):
    return sum((Fr(d[f]) for f in ids), Fr(0)) / len(ids)


def judge_row(s, a):
    return all(s[a] > s[j] for j in range(len(s)) if j != a)


def check_rows(L, path, rows, stats):
    """Recompute correct / prediction / top2_gap of candidate-scored rows from the scores. Returns [0/1]."""
    out = []
    for i, r in enumerate(rows):
        s = r["scores"]
        a = r["answer_index"]
        c = judge_row(s, a)
        out.append(1 if c else 0)
        srt = sorted(s, reverse=True)
        gap = srt[0] - srt[1]
        m = srt[0]
        arg = [k for k, v in enumerate(s) if v == m]
        L.leaf("%s[%d].correct" % (path, i), r.get("correct"), c, unit=True)
        if len(arg) == 1:
            L.leaf("%s[%d].prediction" % (path, i), r.get("prediction"), arg[0], unit=True)
        else:
            stats["prediction_ties_skipped"] = stats.get("prediction_ties_skipped", 0) + 1
        L.leaf("%s[%d].top2_gap" % (path, i), r.get("top2_gap"), float(gap), unit=True)
    return out


def scores_from(rows, correct):
    num, den = {}, {}
    for r, c in zip(rows, correct):
        f = r["fact_id"]
        num[f] = num.get(f, 0) + c
        den[f] = den.get(f, 0) + 1
    return {f: Fr(num[f], den[f]) for f in num}


def allcorrect_from(rows, correct):
    out = {}
    for r, c in zip(rows, correct):
        out[r["fact_id"]] = out.get(r["fact_id"], 1) * c
    return {f: Fr(v) for f, v in out.items()}


def d1_stat(vals, dom_of, doms):
    ms = []
    for d in doms:
        xs = [v for v, x in zip(vals, dom_of) if x == d]
        ms.append(sum(xs) / len(xs))
    return sum(ms) / len(ms)


def acc_c(d2rows):
    n = len(d2rows)
    mu = [math.fsum(r["scores"][l] for r in d2rows) / n for l in range(4)]
    cc = 0
    for r in d2rows:
        sc = [r["scores"][l] - mu[l] for l in range(4)]
        a = r["answer_index"]
        if all(sc[a] > sc[l] for l in range(4) if l != a):
            cc += 1
    return cc / n


class Model:
    """Per-unit values of one evaluation recomputed from the committed scores."""
    pass


def eval_units(L, ctx, F, path, units, nref, split, is_n=False, stats=None):
    """Recompute the per-unit derived values of an evaluation and compare them with the record. Returns a Model
    with qa scores, all_correct, d (D1 window damage), e (D2 item damage), c (D2 correct), nll, acc_c."""
    stats = stats if stats is not None else {}
    m = Model()
    m.parts = set(units)
    if "qa" in units:
        cq = check_rows(L, path + ".qa", units["qa"], stats)
        m.scores = scores_from(units["qa"], cq)
        m.allc = allcorrect_from(units["qa"], cq)
        L.tree(path + ".scores", units.get("scores"), m.scores, unit=True, quiet=True)
        L.tree(path + ".all_correct", units.get("all_correct"), m.allc, unit=True, quiet=True)
        if [r["fact_id"] for r in units["qa"]][:: (2 if split == "DEV" else 3)] != F.order:
            L.leaf(path + ".qa.fact_order", "differs", "facts order", unit=True)
    if "cb" in units:
        cc = check_rows(L, path + ".cb", units["cb"], stats)
        m.scores_cb = scores_from(units["cb"], cc)
        L.tree(path + ".scores_cb", units.get("scores_cb"), m.scores_cb, unit=True, quiet=True)
    if "em" in units:
        num, den = {}, {}
        for r in units["em"]:
            num[r["fact_id"]] = num.get(r["fact_id"], 0) + (1 if r["em"] is True else 0)
            den[r["fact_id"]] = den.get(r["fact_id"], 0) + 1
        m.scores_em = {f: Fr(num[f], den[f]) for f in num}
        L.tree(path + ".scores_em", units.get("scores_em"), m.scores_em, unit=True, quiet=True)
    if "s_mapping_qa" in units:
        c1 = check_rows(L, path + ".s_mapping_qa", units["s_mapping_qa"], stats)
        c2 = check_rows(L, path + ".s_mapping_cb", units["s_mapping_cb"], stats)
        m.s_map_qa = scores_from(units["s_mapping_qa"], c1)
        m.s_map_cb = scores_from(units["s_mapping_cb"], c2)
    if "d1" in units:
        m.nll = [r["nll"] for r in units["d1"]]
        m.dom = [r["domain"] for r in units["d1"]]
        m.d1_ids = [(r["domain"], r["doc_id"]) for r in units["d1"]]
        if nref is not None and not is_n:
            if m.d1_ids != nref.d1_ids:
                L.leaf(path + ".d1.window_order", "differs", "N order", unit=True)
            m.d = [a - b for a, b in zip(m.nll, nref.nll)]
    if "d2" in units:
        m.c = check_rows(L, path + ".d2", units["d2"], stats)
        m.items = [r["item"] for r in units["d2"]]
        m.accc = acc_c(units["d2"])
        if nref is not None and not is_n:
            if m.items != nref.items:
                L.leaf(path + ".d2.item_order", "differs", "N order", unit=True)
            m.e = [cn - ct for ct, cn in zip(m.c, nref.c)]
    m.units = units
    return m


def summary_of(ctx, F, m, nref, split, is_n=False):
    """Expected summary dict of an evaluation (protocol v1 section 5 / Pilot section 5; v1b 7.1 D2c)."""
    s = {}
    if "qa" in m.parts:
        s["acc_learned"] = mean_fr(m.scores, F.g["learned"])
        s["acq"] = s["acc_learned"]
        s["acc_unread"] = mean_fr(m.scores, F.g["unread"])
        for e in ("learned", "unread"):
            for st in ("natural", "random"):
                s["acc_%s:%s" % (e, st)] = mean_fr(m.scores, F.g["%s:%s" % (e, st)])
        s["all_correct_learned"] = mean_fr(m.allc, F.g["learned"])
        s["fpr"] = mean_fr(m.allc, F.g["unread"])
        if not is_n:
            s["spill"] = s["acc_unread"] - mean_fr(nref.scores, F.g["unread"])
    if "cb" in m.parts:
        s["acc_cb"] = mean_fr(m.scores_cb, F.g["learned"])
    if "em" in m.parts:
        s["em_learned"] = mean_fr(m.scores_em, F.g["learned"])
        s["em_unread"] = mean_fr(m.scores_em, F.g["unread"])
    if "d1" in m.parts and "d2" in m.parts:
        s["acc_c"] = m.accc
        if is_n:
            s["acc_d2"] = Fr(sum(m.c), len(m.c))
            s["levels"] = {k: d1_stat(m.nll, m.dom, v) for k, v in ctx.d1_groups.items()}
        else:
            s["d2c"] = nref.accc - m.accc
            dmg = {}
            for k, v in ctx.d1_groups.items():
                x = d1_stat(m.d, m.dom, v)
                dmg[k] = {"dnll": x, "ppl_degradation_pct": 100.0 * (math.exp(x) - 1.0)}
            dmg["D2"] = {"acc_d2": Fr(sum(m.c), len(m.c)), "damage": sum(m.e) / len(m.e)}
            s["damage"] = dmg
    if "s_mapping_qa" in m.parts:
        s["s_own_mapping"] = {"acc_cb": mean_fr(m.s_map_cb, list(m.s_map_cb)),
                              "acc_qa_learned": mean_fr(m.s_map_qa, list(m.s_map_qa)),
                              "facts": len(m.s_map_qa)}
    return s


def unit_diff(a, b):
    """G-D1 / G-D4 / G0.8 per-unit comparison of two evaluations' units (candidate scores <= 1e-4, window NLL
    <= 1e-5, D2 letter scores <= 1e-4; prediction differences allowed only at near-ties, top-2 gap <= 1e-4)."""
    ms = md = mn = 0.0
    allowed = 0
    not_allowed = []
    n = 0
    for part in ("qa", "cb", "d2"):
        for i, (x, y) in enumerate(zip(a[part], b[part])):
            n += 1
            dd = max(abs(p - q) for p, q in zip(x["scores"], y["scores"]))
            if part == "d2":
                md = max(md, dd)
            else:
                ms = max(ms, dd)
            px = max(range(4), key=lambda k: (x["scores"][k], -k))
            py = max(range(4), key=lambda k: (y["scores"][k], -k))
            if px != py:
                gx = sorted(x["scores"], reverse=True)
                gy = sorted(y["scores"], reverse=True)
                if gx[0] - gx[1] <= 1e-4 or gy[0] - gy[1] <= 1e-4:
                    allowed += 1
                else:
                    not_allowed.append([part, i])
    for x, y in zip(a["d1"], b["d1"]):
        n += 1
        mn = max(mn, abs(x["nll"] - y["nll"]))
    sat = ms <= 1e-4 and mn <= 1e-5 and md <= 1e-4 and not not_allowed
    return {"max_d2_diff": md, "max_nll_diff": mn, "max_score_diff": ms, "prediction_differences_allowed": allowed,
            "prediction_differences_not_allowed": not_allowed, "satisfied": sat, "units": n}


# ======================================================================================================== checks

def replay_checks(L, path, run, learned_ids, record_q0=True):
    """Protocol v1b 6.3 / 6.4 / 6.9: two-stage checks (coarse every 15 until the first a_q >= 0.50, then every 3),
    stop at the first a_q >= 0.80 or after the check at step 240; s_t, NEVER, OVERSHOOT. Returns
    (list of (q, a_q), statuses per t, stop step)."""
    half, stop_t, tau = Fr("0.50"), Fr("0.80"), Fr("0.05")
    checks = run["checks"]
    seq = []
    q_exp = 15
    q0 = None
    crossed = set()
    stop = None
    for i, c in enumerate(checks):
        fs = c["fact_scores"]
        if sorted(fs) != sorted(learned_ids):
            L.leaf("%s.checks[%d].fact_scores.keys" % (path, i), "differs", "240 learned facts")
        a = mean_fr(fs, learned_ids)
        L.leaf("%s.checks[%d].a_q" % (path, i), c["a_q"], a)
        L.leaf("%s.checks[%d].step" % (path, i), c["step"], q_exp)
        fc = [t for t in TS if a >= Fr(t) and t not in crossed]
        crossed |= set(fc)
        L.leaf("%s.checks[%d].first_crossed" % (path, i), json.dumps(c["first_crossed"]), json.dumps(fc))
        seq.append((c["step"], a))
        if q0 is None and a >= half:
            q0 = c["step"]
        if a >= stop_t or c["step"] >= 240:
            stop = c["step"]
            if i != len(checks) - 1:
                L.leaf("%s.checks.count" % path, len(checks), i + 1)
            break
        q_exp = c["step"] + (3 if q0 is not None else 15)
    L.leaf(path + ".q0", run.get("q0"), q0)
    L.leaf(path + ".stop_step", run.get("stop_step"), stop)
    L.leaf(path + ".stop_reason", run.get("stop_reason"),
           "a_q >= 0.80" if seq and seq[-1][1] >= stop_t else "S_max")
    st = {}
    for t in TS:
        tt = Fr(t)
        hit = [(q, a) for q, a in seq if a >= tt]
        if not hit:
            st[t] = {"status": "NOT_REACHED", "reason": "NEVER", "s_t": None, "a_s_t": None}
        else:
            q, a = hit[0]
            if a - tt > tau:
                st[t] = {"status": "NOT_REACHED", "reason": "OVERSHOOT", "s_t": q, "a_s_t": a}
            else:
                st[t] = {"status": "REACHED", "reason": None, "s_t": q, "a_s_t": a}
    return seq, st, stop


def accounting_at(run, q):
    log = run["log"][:q]
    out = {"steps": q, "params_forward": run["params_forward"],
           "fact_tokens": sum(x["fact_tokens"] for x in log)}
    out["train_flops"] = 6 * run["params_forward"] * out["fact_tokens"]
    if any("anchor_tokens" in x for x in log):
        out["anchor_tokens"] = sum(x.get("anchor_tokens", 0) for x in log)
        out["anchor_flops"] = 8 * run["params_forward"] * out["anchor_tokens"]     # 2PT + 6PT (Pilot 10, B18)
    return out


def finite_tree(o):
    if isinstance(o, float):
        return math.isfinite(o)
    if isinstance(o, dict):
        return all(finite_tree(v) for v in o.values())
    if isinstance(o, list):
        return all(finite_tree(v) for v in o)
    return True


def git(clone, *args):
    return subprocess.run(["git", "-C", clone] + list(args), capture_output=True, text=True, check=True).stdout


def fsha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


# ==================================================================================================== main parts

def part_existence(L, ctx, products):
    L.section("1. reported_values: files and fields exist in the clone")
    missing = []
    rv = ctx.ts["reported_values"]
    print("reported_values items: %d" % len(rv))
    exp_runs = sorted("%s-seed%s.json" % (m, s) for m in ("F", "A", "L", "F_d0", "S", "Y", "Z0", "P+")
                      for s in SEEDS)
    for i, item in enumerate(rv):
        fspec, field = item["file"], item["field"]
        files = [x.strip() for x in fspec.replace(" and ", ",").split(",") if x.strip()]
        fields = [x.strip() for x in field.split(",") if x.strip()]
        ok = True
        note = []
        if fspec.startswith("metrix/e1-v1b/audit/termination_check."):
            print("item %2d: %s -> product of this check (%s)" % (i, fspec, ", ".join(products)))
            continue
        for fp in files:
            if "<run>" in fp:
                got = sorted(os.path.basename(p) for p in glob.glob(os.path.join(ctx.clone, fp.replace("<run>", "*"))))
                if got != exp_runs:
                    ok = False
                    note.append("runs %d (expected 24)" % len(got))
                for p in got:
                    d = json.load(open(os.path.join(ctx.res, "runs", p)))
                    for fl in fields:
                        if fl not in d:
                            ok = False
                            note.append("%s:%s" % (p, fl))
                continue
            if fp.endswith("/"):
                got = glob.glob(os.path.join(ctx.clone, fp, "*.json"))
                if not got:
                    ok = False
                    note.append("dir empty " + fp)
                continue
            if "*" in fp:
                got = sorted(glob.glob(os.path.join(ctx.clone, fp)))
                if len(got) != 2:
                    ok = False
                    note.append("%d files for %s" % (len(got), fp))
                for p in got:
                    d = json.load(open(p))
                    for fl in fields:
                        if fl not in d:
                            ok = False
                            note.append("%s:%s" % (os.path.basename(p), fl))
                continue
            p = os.path.join(ctx.clone, fp)
            if not os.path.isfile(p):
                ok = False
                note.append("no file " + fp)
                continue
            d = json.load(open(p))
            if field == "whole file":
                continue
            if fp.endswith("gpu_trial/gpu_clock.json"):
                if "segments" not in d:
                    ok = False
                    note.append("gpu_clock segments")
                continue
            for fl in fields:
                if fl not in d:
                    ok = False
                    note.append("%s:%s" % (os.path.basename(fp), fl))
        L._count(ok, "reported_values[%d] %s" % (i, fspec), "missing " + "; ".join(note) if not ok else "present",
                 "present")
        if not ok:
            missing.append(i)
        print("item %2d: %-78s %s" % (i, fspec[:78], "present" if ok else "MISSING " + "; ".join(note)))
    return missing


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--clone", required=True)
    ap.add_argument("--json-out")
    ap.add_argument("--workers", type=int, default=64)
    a = ap.parse_args()
    clone = os.path.abspath(a.clone)
    ctx = Ctx(clone)
    L = Ledger()
    products = ["termination_check.formal.py", "termination_check.formal.txt", "termination_check.formal.md",
                "termination_check.formal.json"]

    print("METRIX-E1-V1B termination check (data-auditor), protocol v1b 10.13 / 14")
    head = git(clone, "rev-parse", "HEAD").strip()
    branch = git(clone, "rev-parse", "--abbrev-ref", "HEAD").strip()
    remote = git(clone, "ls-remote", "origin", "refs/heads/" + branch).split()
    status = git(clone, "status", "--porcelain")
    print("clone: %s" % clone)
    print("clone HEAD: %s  branch: %s" % (head, branch))
    print("remote head of branch: %s" % (remote[0] if remote else None))
    print("clone working tree clean: %s" % (status.strip() == ""))
    print("tolerance: float |diff| <= %g; fractions exact; int/str/bool exact" % TOL)

    L.section("0. clone state")
    L.leaf("clone.HEAD == remote branch head", head, remote[0] if remote else None)
    L.leaf("clone.clean", status.strip() == "", True)

    missing = part_existence(L, ctx, products)

    # ------------------------------------------------------------------------------------------- load records
    ndev = ctx.r("n_dev_record.json")
    gd = ctx.r("gate_d_record.json")
    mr = ctx.r("margin_record.json")
    g0 = ctx.r("gate0_record.json")
    lsel = ctx.r("l_selection_record.json")
    sfr = ctx.r("selection_freeze_record.json")
    ter = ctx.r("test_evaluation_result.json")
    runs = {}
    for p in sorted(glob.glob(os.path.join(ctx.res, "runs", "*.json"))):
        runs[os.path.basename(p)[:-5]] = json.load(open(p))
    F = Facts(ndev["units"]["qa"])
    print("\nfacts: %d (learned %d: natural %d, random %d; unread %d: natural %d, random %d)" % (
        len(F.order), len(F.g["learned"]), len(F.g["learned:natural"]), len(F.g["learned:random"]),
        len(F.g["unread"]), len(F.g["unread:natural"]), len(F.g["unread:random"])))
    stats = {}

    # ------------------------------------------------------------------------------------------ 2. preflight
    L.section("2. preflight_record (ST11 estimate, t_chk, memory check)")
    pf = ctx.r("preflight_record.json")["preflight"]
    ms = dict(pf["measured_seconds"])
    exp_ms = {}
    for x in ("F", "L", "A"):
        ps = pf["runs"][x]["per_step_seconds"]
        exp_ms["t_" + x] = sum(ps[1:]) / len(ps[1:])
        L.leaf("preflight.runs.%s.mean_seconds_steps_2_on" % x, pf["runs"][x]["mean_seconds_steps_2_on"],
               exp_ms["t_" + x])
    exp_ms["t_chk"] = max(pf["runs"][x]["check"]["event_seconds"] for x in ("F", "L", "A"))
    exp_ms["t_save"] = pf["checkpoint"]["seconds"]
    for k in ("t_F", "t_L", "t_A", "t_chk", "t_save"):
        L.leaf("preflight.measured_seconds." + k, ms[k], exp_ms[k])
    coef = [(1, "G"), (31, "t_load"), (4860, "t_F"), (1200, "t_L"), (720, "t_A"), (836, "t_chk"), (38, "t_ev"),
            (33, "t_save"), (34, "t_reload"), (19 * 1.26, "t_ev"), (9 * 0.53, "t_ev")]
    terms = [[float(c), n, c * ms[n]] for c, n in coef]
    E = sum(t[2] for t in terms) / 3600.0
    L.tree("preflight.estimate.terms", pf["estimate"]["terms"], terms)
    L.leaf("preflight.estimate.estimate_hours", pf["estimate"]["estimate_hours"], E)
    L.leaf("preflight.estimate_hours", pf["estimate_hours"], E)
    L.leaf("preflight.estimate.bound_hours", pf["estimate"]["bound_hours"], 0.875 * 12)
    L.leaf("preflight.estimate.exceeds", pf["estimate"]["exceeds"], E > 0.875 * 12)
    L.tree("preflight.estimate.measured", pf["estimate"]["measured"], {k: float(v) for k, v in ms.items()})
    mc = pf["memory_check"]
    bound = float(Fr(4, 5) * mc["total_memory"])          # 0.80 x total memory, exact then rounded once
    L.leaf("preflight.memory_check.bound_bytes", mc["bound_bytes"], bound)
    overs = []
    for x, v in mc["methods"].items():
        w = v["windows"]
        L.leaf("preflight.memory_check.methods.%s.max_memory_reserved" % x, v["max_memory_reserved"],
               max(w[k]["max_memory_reserved"] for k in w))
        L.leaf("preflight.memory_check.methods.%s.max_memory_allocated" % x, v["max_memory_allocated"],
               max(w[k]["max_memory_allocated"] for k in w))
        L.leaf("preflight.memory_check.methods.%s.over" % x, v["over"], v["max_memory_reserved"] > bound)
        if v["max_memory_reserved"] > bound:
            overs.append(x)
    L.leaf("preflight.memory_check.over", json.dumps(mc["over"]), json.dumps(overs))
    L.leaf("preflight.st11", pf["st11"], "within bound" if E <= 10.5 else "exceeds")
    print("ST11 estimate E = %.6f h (bound 10.5 h); t_chk = %.6f s" % (E, exp_ms["t_chk"]))

    # ----------------------------------------------------------------------------------------- 3. step1 & trial
    L.section("3. step1_record, gpu_trial, gpu_clock, device_ledger (consistency)")
    s1 = ctx.r("step1_record.json")
    dm = ctx.j("DATA_MANIFEST.json")
    for fn, v in dm["files"].items():
        ref = v.get("reference_canonical_sha256")
        if ref is None:
            continue
        L.leaf("step1.files.%s.canonical_sha256 == manifest reference" % fn, s1["files"][fn]["canonical_sha256"], ref)
    L.leaf("step1.leakage.result", s1["leakage"]["result"], "PASS")
    L.leaf("step1.leakage.all within_limit", all(c["within_limit"] for c in s1["leakage"]["checks"].values()), True)
    L.leaf("step1.leakage.checks", ",".join(sorted(s1["leakage"]["checks"])), ",".join(["L%d" % i for i in (1, 2)] +
           ["L3a", "L3b"] + ["L%d" % i for i in (4, 5, 6, 7, 8)]))
    tr = ctx.j("gpu_trial/trial_record.json")
    L.leaf("step1.device.gpu_trial.device.name == trial", s1["device"]["gpu_trial"]["device"]["name"], tr["device"]["name"])
    L.leaf("step1.device.gpu_trial.device.hostname == trial", s1["device"]["gpu_trial"]["device"]["hostname"],
           tr["device"]["hostname"])
    L.leaf("step1.device.this_machine.device_name == trial", s1["device"]["gpu_trial"]["this_machine"]["device_name"],
           tr["device"]["name"])
    L.leaf("step1.device.this_machine.hostname == trial", s1["device"]["gpu_trial"]["this_machine"]["hostname"],
           tr["device"]["hostname"])
    L.leaf("step1.device.gpu_trial.same_machine", s1["device"]["gpu_trial"]["same_machine"], True)
    L.leaf("step1.device.gpu_trial.sha256 == sha256(trial_record.json)", s1["device"]["gpu_trial"]["sha256"],
           fsha(os.path.join(ctx.base, "gpu_trial/trial_record.json")))
    tclock = ctx.j("gpu_trial/gpu_clock.json")
    L.leaf("gpu_trial.trial_record.gpu_seconds == sum(gpu_trial/gpu_clock segments)", tr["gpu_seconds"],
           sum(b - a for a, b in tclock["segments"]))
    trial_bound = tr["device"]["total_memory"] * 0.8
    L.leaf("gpu_trial.decision.result", tr["decision"]["result"],
           "PASS" if all(p["memory"]["max_memory_reserved"] <= trial_bound for p in tr["parts"]) and
           tr["gpu_seconds"] <= 1800 else "BLOCKED")
    ledger = ctx.r("device_ledger.json")
    clock = ctx.r("gpu_clock.json")
    devs = {r["device_name"] for r in runs.values()}
    L.leaf("device_ledger.device_name == step1 device", ledger["device_name"], s1["device"]["info"]["name"])
    L.leaf("every run device_name == ledger", json.dumps(sorted(devs)), json.dumps([ledger["device_name"]]))
    gpu_h = sum(b - a for a, b in clock["segments"]) / 3600.0
    L.leaf("gpu_clock.open", clock["open"], None)
    L.leaf("gpu_clock total <= H = 12 h (ST7)", gpu_h <= 12.0, True)
    print("cumulative GPU time (results/gpu_clock.json) = %.6f h" % gpu_h)

    # ------------------------------------------------------------------------------------------- 4. N (DEV)
    L.section("4. n_dev_record (N on DEV)")
    N = eval_units(L, ctx, F, "n_dev.units", ndev["units"], None, "DEV", is_n=True, stats=stats)
    N.nll = [r["nll"] for r in ndev["units"]["d1"]]
    sN = summary_of(ctx, F, N, None, "DEV", is_n=True)
    L.tree("n_dev.summary", ndev["summary"], sN)
    g03 = {"acc_cb": sN["acc_cb"], "acc_learned": sN["acc_learned"], "acc_learned:natural": sN["acc_learned:natural"],
           "acc_learned:random": sN["acc_learned:random"], "acc_unread": sN["acc_unread"]}
    L.tree("n_dev.g03_values", ndev["g03_values"], g03)

    def in_r(x, lo, hi):
        return Fr(lo) <= x <= Fr(hi)
    g03_ok = (in_r(sN["acc_learned"], "0.15", "0.35") and in_r(sN["acc_learned:natural"], "0.10", "0.40") and
              in_r(sN["acc_learned:random"], "0.10", "0.40") and in_r(sN["acc_unread"], "0.10", "0.40") and
              in_r(sN["acc_cb"], "0.15", "0.35"))
    L.leaf("n_dev.g03_holds", ndev["g03_holds"], g03_ok)

    # ----------------------------------------------------------------------------------- 5. every DEV run evaluation
    L.section("5. runs/*.json: per-unit recomputation, summaries, checks, a_q, s_t, accounting")
    models_dev = {}           # "<run>@<step>" -> Model
    sums_dev = {}
    learned = F.g["learned"]
    iso = {}                  # method -> seed -> {t: status}
    lr_selected = None
    for name in sorted(runs):
        run = runs[name]
        path = "runs/%s" % name
        L.leaf(path + ".finite", run["finite"], True)
        L.leaf(path + ".all floats finite", finite_tree(run), True)
        meth = run["method"]
        n_before = L.compared
        for i, ev in enumerate(run["evaluations"]):
            key = "%s@%d" % (name, ev["step"])
            m = eval_units(L, ctx, F, "%s.evaluations[%d].units" % (path, i), ev["units"], N, "DEV", stats=stats)
            models_dev[key] = m
            s = summary_of(ctx, F, m, N, "DEV")
            sums_dev[key] = s
            L.tree("%s.evaluations[%d].summary" % (path, i), ev["summary"], s, quiet=True)
            L.tree("%s.evaluations[%d].accounting(derivable)" % (path, i),
                   {k: v for k, v in ev["accounting"].items() if k != "wall_seconds"},
                   accounting_at(run, ev["step"]), quiet=True)
            ck = [c for c in run["checkpoints"] if c["step"] == ev["step"]]
            L.leaf("%s.evaluations[%d].checkpoint == checkpoints[step]" % (path, i),
                   ev["checkpoint"]["state_sha256"], ck[0]["state_sha256"] if ck else None)
        if run["checks"]:
            seq, st, stop = replay_checks(L, path, run, learned)
            for i, c in enumerate(run["checks"]):
                L.tree("%s.checks[%d].accounting(derivable)" % (path, i),
                       {k: v for k, v in c["accounting"].items() if k != "wall_seconds"},
                       accounting_at(run, c["step"]), quiet=True)
            L.leaf(path + ".steps_run", run["steps_run"], stop)
            amap = dict(seq)
            sts = sorted({st[t]["s_t"] for t in TS if st[t]["s_t"] is not None})
            L.leaf(path + ".evaluations.steps", json.dumps([e["step"] for e in run["evaluations"]]), json.dumps(sts))
            for i, ev in enumerate(run["evaluations"]):
                tg = [t for t in TS if st[t]["s_t"] == ev["step"]]
                acqf = sums_dev["%s@%d" % (name, ev["step"])]["acc_learned"]
                L.leaf("%s.evaluations[%d].kind" % (path, i), ev["kind"], "s_t")
                L.leaf("%s.evaluations[%d].targets" % (path, i), json.dumps(ev["targets"]), json.dumps(tg))
                L.leaf("%s.evaluations[%d].a_s_t" % (path, i), ev["a_s_t"], amap.get(ev["step"]))
                L.leaf("%s.evaluations[%d].acq_full_evaluation" % (path, i), ev["acq_full_evaluation"], acqf)
                L.leaf("%s.evaluations[%d].full_minus_check_report_only" % (path, i),
                       ev["full_minus_check_report_only"], acqf - amap.get(ev["step"]))
            iso.setdefault(meth, {})[str(run["seed"])] = (st, name, run)
        else:
            L.leaf(path + ".evaluations.kind", json.dumps([e["kind"] for e in run["evaluations"]]), json.dumps(["end"]))
            L.leaf(path + ".evaluations[0].step", run["evaluations"][0]["step"], run["steps_run"])
            exp_steps = {"F_d0": 330, "S": 330, "Y": 330, "P+": 330, "Z0": 60}[meth]
            L.leaf(path + ".steps_run", run["steps_run"], exp_steps)
        L.tree(path + ".accounting(derivable)", {k: v for k, v in run["accounting"].items() if k != "wall_seconds"},
               accounting_at(run, run["steps_run"]), quiet=True)
        print("%s %s (%d values)" % ("OK      " if not [x for x in L.mismatches if x.startswith(path)] else "MISMATCH",
                                     path, L.compared - n_before))
    # the selected learning rate in the main L runs
    for s in SEEDS:
        lr_selected = runs["L-seed%s" % s]["learning_rate"]

    # ------------------------------------------------------------------------------------------- 6. L selection
    L.section("6. l_selection_record (L configuration selection, seed 404)")
    R = []
    statuses = {}
    for lr, c in lsel["candidates"].items():
        p = "l_selection.candidates.%s" % lr
        seq, st, stop = replay_checks(L, p, c, learned)
        L.leaf(p + ".finite", c["finite"], True)
        for i, ch in enumerate(c["checks"]):
            L.tree("%s.checks[%d].accounting(derivable)" % (p, i),
                   {k: v for k, v in ch["accounting"].items() if k != "wall_seconds"},
                   accounting_at(c, ch["step"]), quiet=True)
        L.tree(p + ".accounting(derivable)", {k: v for k, v in c["accounting"].items() if k != "wall_seconds"},
               accounting_at(c, stop), quiet=True)
        s8 = st["0.80"]
        L.tree(p + ".status_0.80", c["status_0.80"], s8)
        statuses[lr] = s8
        if s8["status"] == "REACHED":
            R.append(lr)
    R = sorted(R, key=float)
    sel_lr = float(R[-1]) if R else None
    L.leaf("l_selection.selection.R", json.dumps(lsel["selection"]["R"]), json.dumps(R))
    L.leaf("l_selection.selection.selected_learning_rate", lsel["selection"]["selected_learning_rate"], sel_lr)
    L.leaf("l_selection.selection.status", lsel["selection"]["status"], "SELECTED" if R else "EXCLUDED")
    L.leaf("main L runs learning_rate == selected", lr_selected, sel_lr)
    print("L selection: R = %s, selected learning rate = %s" % (R, sel_lr))

    # --------------------------------------------------------------------------------- 7. Gate D and margin
    L.section("7. gate_d_record and margin_record")
    for s in SEEDS:
        z = runs["Z0-seed%s" % s]
        ud = unit_diff(z["evaluations"][0]["units"], ndev["units"])
        L.tree("gate_d.z0.%s.units" % s, gd["z0"][s]["units"], ud)
        L.leaf("gate_d.z0.%s.state_sha256" % s, gd["z0"][s]["state_sha256"], z["checkpoints"][0]["state_sha256"])
        L.leaf("gate_d.z0.%s.n_state_sha256" % s, gd["z0"][s]["n_state_sha256"], ndev["state_sha256"])
        L.leaf("gate_d.z0.%s.state_sha256_equal_to_N_report_only" % s, gd["z0"][s]["state_sha256_equal_to_N_report_only"],
               z["checkpoints"][0]["state_sha256"] == ndev["state_sha256"])
    rep = gd["reproducibility"]
    pp101 = runs["P+-seed101"]
    L.tree("gate_d.reproducibility.units", rep["units"], unit_diff(pp101["evaluations"][0]["units"],
                                                                   rep["evaluation_after_reload"]))
    L.leaf("gate_d.reproducibility.state_sha256_saved", rep["state_sha256_saved"], pp101["checkpoints"][0]["state_sha256"])
    L.leaf("gate_d.reproducibility.state_sha256_equal", rep["state_sha256_equal"],
           rep["state_sha256_saved"] == rep["state_sha256_reloaded"])
    m_reload = eval_units(L, ctx, F, "gate_d.reproducibility.evaluation_after_reload", rep["evaluation_after_reload"],
                          N, "DEV", stats=stats)
    # noise
    for met in ("D1-all", "D1-diff", "D1-same", "D2"):
        pur = "N:DEV:%s:level" % met
        if met == "D2":
            ctx.jobs.append((pur, "d2", pur, [list(N.c)], None, ctx.boot_seed, ctx.B))
        else:
            ctx.add_d1(pur, met, N.nll, N.dom, None)
    # P+ and Z0 damage
    pd = {}
    for arm in ("P+", "Z0"):
        for s in SEEDS:
            m = models_dev["%s-seed%s@%d" % (arm, s, 330 if arm == "P+" else 60)]
            pd[(arm, s)] = m
        for met in ("D1-all", "D1-diff", "D1-same", "D2"):
            for s in SEEDS + ("avg",):
                pur = "%s-N:DEV:%s:-:%s" % (arm, met, s)
                if s == "avg":
                    vals = [(pd[(arm, "101")].e[i] + pd[(arm, "202")].e[i] + pd[(arm, "303")].e[i]) / 3 if met == "D2"
                            else (pd[(arm, "101")].d[i] + pd[(arm, "202")].d[i] + pd[(arm, "303")].d[i]) / 3
                            for i in range(len(N.c) if met == "D2" else len(N.nll))]
                else:
                    vals = pd[(arm, s)].e if met == "D2" else pd[(arm, s)].d
                if met == "D2":
                    ctx.add_d2(pur, vals, ctx.ci95)
                else:
                    ctx.add_d1(pur, met, vals, N.dom, ctx.ci95)

    # ---------------------------------------------------------------------------------- 8. Gate 0 bootstraps
    def fact_job(pur, sx, sy, ids):
        d = {f: Fr(sx[f]) - Fr(sy[f]) for f in ids}
        by = [[float(d[f]) for f in ids if F.strat[f] == st] for st in ("natural", "random")]
        ctx.add_fact(pur, by, ctx.ci95)
        return d

    def seed_avg_scores(ms_):
        return {f: sum((Fr(m_.scores[f]) for m_ in ms_), Fr(0)) / len(ms_) for f in F.order}

    g0_d = {}
    for arm, nm in (("F", "F_d0"), ("S", "S"), ("Y", "Y")):
        mlist = [models_dev["%s-seed%s@330" % (nm, s)] for s in SEEDS]
        for s, m in zip(SEEDS + ("avg",), mlist + [None]):
            sc = m.scores if m is not None else seed_avg_scores(mlist)
            g0_d[("%s-N" % arm, s)] = (fact_job("%s-N:DEV:%s" % (arm, s), sc, N.scores, learned), len(learned))
            g0_d[("Spill-%s" % arm, s)] = (fact_job("Spill-%s:DEV:%s" % (arm, s), sc, N.scores, F.g["unread"]),
                                           len(F.g["unread"]))

    # ------------------------------------------------------------------------- 9. iso, DEV comparisons (schedule)
    isoexp = {}
    comparable = {}
    for x in ("F", "A", "L"):
        isoexp[x] = {}
        comparable[x] = {}
        for t in TS:
            seeds_d = {}
            for s in SEEDS:
                st, rn, run = iso[x][s]
                e = dict(st[t])
                ent = {"status": e["status"], "reason": e["reason"], "s_t": e["s_t"], "a_s_t": e["a_s_t"],
                       "run": rn}
                if e["s_t"] is not None:
                    ent["state_sha256"] = [c for c in run["checkpoints"] if c["step"] == e["s_t"]][0]["state_sha256"]
                    ent["acq_full_evaluation"] = sums_dev["%s@%d" % (rn, e["s_t"])]["acc_learned"]
                seeds_d[s] = ent
            stt = "COMPARABLE" if all(seeds_d[s]["status"] == "REACHED" for s in SEEDS) else "NOT_REACHED"
            isoexp[x][t] = {"seeds": seeds_d, "status": stt}
            comparable[x][t] = stt

    def point_model(x, s, t, pool):
        st, rn, run = iso[x][s]
        return pool["%s@%d" % (rn, st[t]["s_t"])]

    def avg3(lists):
        return [(a + b + c) / 3 for a, b, c in zip(*lists)]

    def schedule_damage(split, pool, nref):
        for x in ("F", "A", "L"):
            for t in TS:
                if comparable[x][t] != "COMPARABLE":
                    continue
                ms_ = {s: point_model(x, s, t, pool) for s in SEEDS}
                for met in ctx.cmp_metrics:
                    for s in SEEDS + ("avg",):
                        pur = "%s-N:%s:%s:%s:%s" % (x, split, met, t, s)
                        if met == "D2":
                            v = avg3([ms_[q].e for q in SEEDS]) if s == "avg" else ms_[s].e
                            ctx.add_d2(pur, v, ctx.ci95)
                        else:
                            v = avg3([ms_[q].d for q in SEEDS]) if s == "avg" else ms_[s].d
                            ctx.add_d1(pur, met, v, nref.dom, ctx.ci95)
        for x, y in CMP_PAIRS:
            for t in TS:
                if comparable[x][t] != "COMPARABLE" or comparable[y][t] != "COMPARABLE":
                    continue
                mx = {s: point_model(x, s, t, pool) for s in SEEDS}
                my = {s: point_model(y, s, t, pool) for s in SEEDS}
                for met in ctx.cmp_metrics:
                    prim = split == "TEST" and t == "0.80" and met == "D1-diff"
                    ci = ctx.ci_primary if prim else ctx.ci95
                    att = "e" if met == "D2" else "d"
                    per = {s: [a - b for a, b in zip(getattr(mx[s], att), getattr(my[s], att))] for s in SEEDS}
                    for s in SEEDS + ("avg",):
                        pur = "%s-%s:%s:%s:%s:%s" % (x, y, split, met, t, s)
                        if s == "avg":
                            v = [a - b for a, b in zip(avg3([getattr(mx[q], att) for q in SEEDS]),
                                                       avg3([getattr(my[q], att) for q in SEEDS]))]
                        else:
                            v = per[s]
                        if met == "D2":
                            ctx.add_d2(pur, v, ci)
                        else:
                            ctx.add_d1(pur, met, v, nref.dom, ci)

    schedule_damage("DEV", models_dev, N)

    # ----------------------------------------------------------------------------------- 10. TEST (per-unit)
    L.section("10a. test_details/*.json: per-unit recomputation and TEST summaries")
    tdir = os.path.join(ctx.res, "test_details")
    tfiles = sorted(glob.glob(os.path.join(tdir, "*.json")))
    tdet = {os.path.basename(p)[:-5]: json.load(open(p)) for p in tfiles}
    TN = eval_units(L, ctx, F, "test_details/N.units", tdet["N"]["units"], None, "TEST", is_n=True, stats=stats)
    TN.nll = [r["nll"] for r in tdet["N"]["units"]["d1"]]
    models_test = {}
    sums_test = {"N": summary_of(ctx, F, TN, None, "TEST", is_n=True)}
    for k in sorted(tdet):
        if k == "N":
            continue
        n0 = L.compared
        m = eval_units(L, ctx, F, "test_details/%s.units" % k, tdet[k]["units"], TN, "TEST", stats=stats)
        models_test[k] = m
        sums_test[k] = summary_of(ctx, F, m, TN, "TEST")
        L.leaf("test_details/%s.model" % k, tdet[k]["model"], k)
        print("%s test_details/%s (%d unit values)" % (
            "OK      " if not [x for x in L.mismatches if x.startswith("test_details/%s." % k)] else "MISMATCH", k,
            L.compared - n0))
    L.tree("test_evaluation_result.summaries", ter["summaries"], sums_test)
    sfe = {}
    for k, s in sums_test.items():
        sfe[k] = {"em_learned": s["em_learned"], "em_unread": s["em_unread"], "fpr": s["fpr"],
                  "spill": s.get("spill")}
    L.tree("test_evaluation_result.spill_fpr_em", ter["spill_fpr_em"], sfe)
    # expected TEST model set: N, F_d0 / S / Y at 330 and the selection-freeze TEST list
    tl = []
    for x in MAIN_ORDER:
        for s in SEEDS:
            st, rn, run = iso[x][s]
            steps = sorted({st[t]["s_t"] for t in TS if comparable[x][t] == "COMPARABLE"})
            for q in steps:
                tl.append({"method": x, "run": rn, "s_t": q, "seed": int(s),
                           "state_sha256": [c for c in run["checkpoints"] if c["step"] == q][0]["state_sha256"],
                           "targets": [t for t in TS if comparable[x][t] == "COMPARABLE" and st[t]["s_t"] == q]})
    exp_models = sorted(["N"] + ["%s-seed%s@330" % (a, s) for a in ("F_d0", "S", "Y") for s in SEEDS] +
                        ["%s@%d" % (e["run"], e["s_t"]) for e in tl])
    L.leaf("test_details file set", json.dumps(sorted(tdet)), json.dumps(exp_models))
    exp_mod = {}
    for k in exp_models:
        if k == "N":
            sha = ndev["state_sha256"]
            parts = ["qa", "em", "cb", "d1", "d2"]
        else:
            rn, q = k.split("@")
            sha = [c for c in runs[rn]["checkpoints"] if c["step"] == int(q)][0]["state_sha256"]
            parts = ["qa", "em"] if rn.split("-seed")[0] in ("F_d0", "S", "Y") else ["qa", "em", "d1", "d2"]
        exp_mod[k] = {"parts": parts, "state_sha256": sha}
    rec_mod = {k: {"parts": v["parts"], "state_sha256": v["state_sha256"]} for k, v in ter["models"].items()}
    exp_mod_cmp = {k: {"parts": sorted(v["parts"]), "state_sha256": v["state_sha256"]} for k, v in exp_mod.items()}
    rec_mod_cmp = {k: {"parts": sorted(v["parts"]), "state_sha256": v["state_sha256"]} for k, v in rec_mod.items()}
    L.tree("test_evaluation_result.models (parts as sets, state_sha256)", rec_mod_cmp, exp_mod_cmp)
    exp_units = {}
    for k in exp_models:
        rel = "metrix/e1-v1b/results/test_details/%s.json" % k
        exp_units[k] = {"file": rel, "sha256": fsha(os.path.join(clone, rel))}
    L.tree("test_evaluation_result.units (file, sha256)",
           {k: {"file": v["file"], "sha256": v["sha256"]} for k, v in ter["units"].items()}, exp_units)

    # TEST bootstraps: T1 / T2 and Gate M
    tfd = [models_test["F_d0-seed%s@330" % s] for s in SEEDS]
    t_d = {}
    for arm, nm in (("F", "F_d0"), ("S", "S"), ("Y", "Y")):
        mlist = [models_test["%s-seed%s@330" % (nm, s)] for s in SEEDS]
        t_d[arm] = fact_job("%s-N:TEST:avg" % arm, seed_avg_scores(mlist), TN.scores, learned)
    schedule_damage("TEST", models_test, TN)

    # ------------------------------------------------------------------------------------------ run bootstraps
    print()
    ctx.run_jobs(a.workers)

    def blk(pur, point, units, metric=None, ci=None, fact=None):
        b = ctx.boot[pur]
        out = {"purpose": pur, "point": point, "units": units, "replicates": ctx.B,
               "ci_percentiles": list(ci or ctx.ci95), "ci_low": b[1], "ci_high": b[2]}
        if metric is not None and metric != "D2":
            out["domains"] = list(ctx.d1_groups[metric])
        if fact is not None:
            out["point_exact"] = str(fact)
            out["point"] = float(fact)
            out["units_per_stratum"] = {"natural": len([f for f in fact_ids_cur[0] if F.strat[f] == "natural"]),
                                        "random": len([f for f in fact_ids_cur[0] if F.strat[f] == "random"])}
        return out

    fact_ids_cur = [None]

    def fact_blk(pur, d, ids):
        fact_ids_cur[0] = ids
        pt = sum((d[f] for f in ids), Fr(0)) / len(ids)
        return blk(pur, None, len(ids), fact=pt)

    def spread(points):
        return {"min": min(points), "max": max(points), "sd": sd_sample(points)}

    # ------------------------------------------------------------------------------------- 7 (cont.) Gate D
    L.section("7b. gate_d_record bootstraps, decisions; margin_record")
    noise_exp = {}
    sig = {}
    for met in ("D1-all", "D1-diff", "D1-same", "D2"):
        pur = "N:DEV:%s:level" % met
        sd = ctx.boot[pur][1]
        sig[met] = sd
        lvl = sum(N.c) / len(N.c) if met == "D2" else d1_stat(N.nll, N.dom, ctx.d1_groups[met])
        noise_exp[met] = {"level": lvl, "m": 2 * sd, "purpose": pur, "replicates": ctx.B, "sigma_N": sd}
    L.tree("gate_d.noise", gd["noise"], noise_exp)

    def dmg_metrics(arm, step):
        out = {}
        for met in ("D1-all", "D1-diff", "D1-same", "D2"):
            ent = {}
            pts = []
            for s in SEEDS + ("avg",):
                pur = "%s-N:DEV:%s:-:%s" % (arm, met, s)
                if s == "avg":
                    ms_ = [pd[(arm, q)] for q in SEEDS]
                    v = avg3([m_.e for m_ in ms_]) if met == "D2" else avg3([m_.d for m_ in ms_])
                else:
                    v = pd[(arm, s)].e if met == "D2" else pd[(arm, s)].d
                pt = sum(v) / len(v) if met == "D2" else d1_stat(v, N.dom, ctx.d1_groups[met])
                ent[s] = blk(pur, pt, len(v), metric=met)
                if s != "avg":
                    pts.append(pt)
            ent["seed_spread"] = spread(pts)
            out[met] = ent
        return out

    for arm in ("P+", "Z0"):
        exp = dmg_metrics(arm, None)
        rec = gd["p_plus"]["metrics"] if arm == "P+" else gd["z0"]["damage"]["metrics"]
        L.tree("gate_d.%s.metrics" % ("p_plus" if arm == "P+" else "z0.damage"), rec, exp)
        pu = {s: {"d": pd[(arm, s)].d, "e": pd[(arm, s)].e} for s in SEEDS}
        recpu = gd["p_plus"]["per_unit"] if arm == "P+" else gd["z0"]["damage"]["per_unit"]
        L.tree("gate_d.%s.per_unit" % ("p_plus" if arm == "P+" else "z0.damage"), recpu, pu)
        if arm == "P+":
            ppm = exp
    L.tree("gate_d.g_d5", gd["g_d5"], {s: {"D1-diff": ppm["D1-diff"][s]["point"], "D2": ppm["D2"][s]["point"]}
                                        for s in SEEDS})
    margins = {k: 2 * v for k, v in sig.items()}
    d1c = {
        "G-D2 sigma_N(D1-all) finite and > 0": math.isfinite(sig["D1-all"]) and sig["D1-all"] > 0,
        "G-D2 sigma_N(D1-diff) finite and > 0": math.isfinite(sig["D1-diff"]) and sig["D1-diff"] > 0,
        "G-D2 sigma_N(D1-same) finite and > 0": math.isfinite(sig["D1-same"]) and sig["D1-same"] > 0,
        "G-D2 m(D1-all) <= 0.1": margins["D1-all"] <= 0.10,
        "G-D2 m(D1-diff) <= 0.1": margins["D1-diff"] <= 0.10,
        "G-D2 m(D1-same) <= 0.2": margins["D1-same"] <= 0.20,
        "G-D3 P+ D1-diff seed-average >= 1": ppm["D1-diff"]["avg"]["point"] >= 1.0,
        "G-D3 P+ D1-diff CI95 lower > 0": ppm["D1-diff"]["avg"]["ci_low"] > 0,
        "G-D3 P+ D1-diff every seed >= 0.5": all(ppm["D1-diff"][s]["point"] >= 0.5 for s in SEEDS)}
    d2c_ = {
        "G-D2 sigma_N(D2) finite and > 0": math.isfinite(sig["D2"]) and sig["D2"] > 0,
        "G-D3 P+ D2 seed-average >= 0.05": ppm["D2"]["avg"]["point"] >= 0.05,
        "G-D3 P+ D2 CI95 lower > 0": ppm["D2"]["avg"]["ci_low"] > 0,
        "G-D3 P+ D2 every seed > 0": all(ppm["D2"][s]["point"] > 0 for s in SEEDS)}
    gd1 = all(gd["z0"][s]["units"]["satisfied"] for s in SEEDS) and all(
        gd["z0"][s]["parameters"]["all_equal"] for s in SEEDS)
    gd4 = rep["units"]["satisfied"] and rep["state_sha256_equal"]
    cond = {"G-D1": gd1, "G-D2": all(v for k, v in d1c.items() if k.startswith("G-D2")) and d2c_[
        "G-D2 sigma_N(D2) finite and > 0"],
        "G-D3": all(v for k, v in d1c.items() if k.startswith("G-D3")) and all(
            v for k, v in d2c_.items() if k.startswith("G-D3")), "G-D4": gd4}
    gpass = gd1 and gd4 and all(d1c.values())
    d2_status = "QUALIFIED" if all(d2c_.values()) else "D2_NOT_QUALIFIED"
    L.sub("gate_d.gate_d", gd["gate_d"], {"d1_conditions": d1c, "d2_conditions": d2c_, "conditions": cond,
                                          "gate_d_status": "PASS" if gpass else "PIPELINE_NOT_QUALIFIED",
                                          "d2_status": d2_status, "st14": not gpass})
    L.sub("margin_record.margin", mr["margin"], {"sigma_N": sig, "m": margins, "multiplier": 2.0})
    L.leaf("margin_record.input_record.sha256 == sha256(gate_d_record.json at its commit)",
           mr["margin"]["input_record"]["sha256"],
           hashlib.sha256(subprocess.run(["git", "-C", clone, "show", "%s:metrix/e1-v1b/results/gate_d_record.json" %
                                          mr["margin"]["input_record"]["commit"]], capture_output=True,
                                         check=True).stdout).hexdigest())
    L.leaf("gate_d_record.json unchanged since the margin input commit", fsha(os.path.join(ctx.res, "gate_d_record.json")),
           mr["margin"]["input_record"]["sha256"])
    print("sigma_N: %s" % json.dumps(sig))
    print("margins m: %s" % json.dumps(margins))
    print("Gate D: %s, D2 status %s" % ("PASS" if gpass else "FAIL", d2_status))

    # ------------------------------------------------------------------------------------------------ Gate 0
    L.section("8. gate0_record")
    cmp_exp = {}
    for arm in ("F", "S", "Y"):
        for kind in ("%s-N" % arm, "Spill-%s" % arm):
            for s in SEEDS + ("avg",):
                d, n = g0_d[(kind, s)]
                ids = learned if kind.endswith("-N") else F.g["unread"]
                cmp_exp["%s:%s" % (kind, s)] = fact_blk("%s:DEV:%s" % (kind, s), d, ids)
    L.tree("gate0.comparisons", g0["comparisons"], cmp_exp)
    fd = [sums_dev["F_d0-seed%s@330" % s] for s in SEEDS]
    v = {}
    v["G0.3"] = g03
    v["G0.4"] = {"acc_cb_by_seed": {s: x["acc_cb"] for s, x in zip(SEEDS, fd)}}
    acc_avg = sum((x["acc_learned"] for x in fd), Fr(0)) / 3
    v["G0.5"] = {"acc_avg": acc_avg, "delta_avg": cmp_exp["F-N:avg"],
                 "delta_by_seed": {s: cmp_exp["F-N:%s" % s]["point"] for s in SEEDS}}
    for arm, g in (("S", "G0.6"), ("Y", "G0.7")):
        v[g] = {"point": cmp_exp["%s-N:avg" % arm]["point"], "ci_high": cmp_exp["%s-N:avg" % arm]["ci_high"],
                "delta_avg": cmp_exp["%s-N:avg" % arm]}
    g08 = {}
    for s in SEEDS:
        g08[s] = unit_diff(runs["F_d0-seed%s" % s]["evaluations"][0]["units"], g0["g08_second_evaluations"][s])
        eval_units(L, ctx, F, "gate0.g08_second_evaluations.%s" % s, g0["g08_second_evaluations"][s], N, "DEV",
                   stats=stats)
    v["G0.8"] = {"checkpoints": g08}
    v["AllCorrect_DEV"] = {"N": sN["all_correct_learned"]}
    for nm in ("F_d0", "S", "Y"):
        for s in SEEDS:
            v["AllCorrect_DEV"]["%s-seed%s" % (nm, s)] = sums_dev["%s-seed%s@330" % (nm, s)]["all_correct_learned"]
    v["S_own_mapping"] = {s: sums_dev["S-seed%s@330" % s]["s_own_mapping"] for s in SEEDS}
    v["G0.1"] = {"leakage_result": s1["leakage"]["result"],
                 "over_limit": [k for k, c in s1["leakage"]["checks"].items() if not c["within_limit"]]}
    v["G0.2"] = {"all_finite": all(r["finite"] and finite_tree(r) for r in runs.values()), "nonfinite": []}
    L.sub("gate0.values", g0["values"], v)
    L.leaf("gate0.values.G0.9.not_applicable", g0["values"]["G0.9"]["not_applicable"], True)
    sat = {"G0.1": v["G0.1"]["leakage_result"] == "PASS" and not v["G0.1"]["over_limit"],
           "G0.2": v["G0.2"]["all_finite"], "G0.3": g03_ok,
           "G0.4": all(x["acc_cb"] >= Fr("0.90") for x in fd),
           "G0.5": acc_avg >= Fr("0.70") and cmp_exp["F-N:avg"]["ci_low"] > 0 and all(
               cmp_exp["F-N:%s" % s]["point"] > 0 for s in SEEDS),
           "G0.6": cmp_exp["S-N:avg"]["point"] <= 0.05 and cmp_exp["S-N:avg"]["ci_high"] <= 0.12,
           "G0.7": cmp_exp["Y-N:avg"]["point"] <= 0.05 and cmp_exp["Y-N:avg"]["ci_high"] <= 0.12,
           "G0.8": all(g08[s]["satisfied"] for s in SEEDS)}
    L.tree("gate0.gate0.conditions",
           {k: c["satisfied"] for k, c in g0["gate0"]["conditions"].items()}, sat)
    g0pass = all(sat.values())
    L.leaf("gate0.gate0.gate0_status", g0["gate0"]["gate0_status"], "PASS" if g0pass else "PIPELINE_NOT_QUALIFIED")
    d0 = {}
    for arm, nm in (("F@d0", "F_d0"), ("S", "S"), ("Y", "Y")):
        ent = {}
        for s in SEEDS:
            ent[s] = sums_dev["%s-seed%s@330" % (nm, s)]["damage"]
        avg = {}
        for k in ent["101"]:
            if k == "D2":
                avg[k] = {"acc_d2": sum(Fr(ent[s][k]["acc_d2"]) for s in SEEDS) / 3,
                          "damage": sum(ent[s][k]["damage"] for s in SEEDS) / 3}
            else:
                x = sum(ent[s][k]["dnll"] for s in SEEDS) / 3
                avg[k] = {"dnll": x, "ppl_degradation_pct": 100.0 * (math.exp(x) - 1.0)}
        ent["avg"] = avg
        d0[arm] = ent
    L.tree("gate0.d0_damage", g0["d0_damage"], d0)
    print("Gate 0: %s" % ("PASS" if g0pass else "FAIL"))

    # ------------------------------------------------------------------------------- 9. selection_freeze_record
    L.section("9. selection_freeze_record (iso, comparable, TEST list, DEV comparisons, D2c, G-D5, v1 equality)")
    L.tree("selection_freeze.iso", sfr["iso"], isoexp)
    L.tree("selection_freeze.comparable", sfr["comparable"], comparable)
    L.tree("selection_freeze.test_checkpoints", sfr["test_checkpoints"], tl)
    L.tree("selection_freeze.l_selection", sfr["l_selection"],
           {"R": [float(r_) for r_ in R], "excluded": not R, "record": "metrix/e1-v1b/results/l_selection_record.json",
            "selected_learning_rate": sel_lr, "statuses": statuses})
    L.tree("selection_freeze.margins", sfr["margins"], margins)
    L.leaf("selection_freeze.d2_status", sfr["d2_status"], d2_status)
    L.tree("selection_freeze.not_run", sfr["not_run"], {})
    L.tree("selection_freeze.early_stop", sfr["early_stop"],
           {"final": None, "final_status": None, "message": None, "method_early_end": [], "stop": None})

    def word(lo, hi, pts, m):
        if hi < 0 and all(p < 0 for p in pts):
            return "superior"
        if hi < m and all(p < m for p in pts):
            return "non-inferior"
        if lo > m and all(p > m for p in pts):
            return "inferior"
        return "inconclusive"

    def gate_m(split, pool, nref, match):
        damage, comps = {}, {}
        for x in ("A", "F", "L"):
            for met in ctx.cmp_metrics:
                for t in TS:
                    key = "%s-N:%s:%s:%s" % (x, split, met, t)
                    if comparable[x][t] != "COMPARABLE":
                        damage[key] = {"status": "NOT_REACHED", "word": None}
                        continue
                    ms_ = {s: point_model(x, s, t, pool) for s in SEEDS}
                    ent = {"status": "COMPARABLE", "word": None, "secondary": SECONDARY}
                    pts = []
                    for s in SEEDS + ("avg",):
                        att = "e" if met == "D2" else "d"
                        vv = avg3([getattr(ms_[q], att) for q in SEEDS]) if s == "avg" else getattr(ms_[s], att)
                        pt = sum(vv) / len(vv) if met == "D2" else d1_stat(vv, nref.dom, ctx.d1_groups[met])
                        ent[s] = blk("%s:%s" % (key, s), pt, len(vv), metric=met)
                        if s != "avg":
                            pts.append(pt)
                    ent["seed_spread"] = spread(pts)
                    damage[key] = ent
        for x, y in CMP_PAIRS:
            for met in ctx.cmp_metrics:
                for t in TS:
                    key = "%s-%s:%s:%s:%s" % (x, y, split, met, t)
                    if comparable[x][t] != "COMPARABLE" or comparable[y][t] != "COMPARABLE":
                        comps[key] = {"status": "NOT_REACHED", "word": None}
                        continue
                    status = "COMPARABLE"
                    if match is not None and match[(x, t)]["status"] == "MATCH_FAILED":
                        status = "MATCH_FAILED"
                    prim = split == "TEST" and t == "0.80" and met == "D1-diff"
                    ci = ctx.ci_primary if prim else ctx.ci95
                    mx = {s: point_model(x, s, t, pool) for s in SEEDS}
                    my = {s: point_model(y, s, t, pool) for s in SEEDS}
                    att = "e" if met == "D2" else "d"
                    ent = {"status": status, "primary": prim, "secondary": None if prim else SECONDARY,
                           "ci_percentiles": list(ci)}
                    pts = []
                    for s in SEEDS + ("avg",):
                        if s == "avg":
                            vv = [a_ - b_ for a_, b_ in zip(avg3([getattr(mx[q], att) for q in SEEDS]),
                                                            avg3([getattr(my[q], att) for q in SEEDS]))]
                        else:
                            vv = [a_ - b_ for a_, b_ in zip(getattr(mx[s], att), getattr(my[s], att))]
                        pt = sum(vv) / len(vv) if met == "D2" else d1_stat(vv, nref.dom, ctx.d1_groups[met])
                        ent[s] = blk("%s:%s" % (key, s), pt, len(vv), metric=met, ci=ci)
                        if s != "avg":
                            pts.append(pt)
                    ent["seed_spread"] = spread(pts)
                    gets = met in ctx.word_metrics and not (met == "D2" and d2_status != "QUALIFIED")
                    if status == "MATCH_FAILED" or not gets:
                        ent["word"] = None
                        ent["no_word_reason"] = ("MATCH_FAILED" if status == "MATCH_FAILED" else
                                                 "D2_NOT_QUALIFIED" if met == "D2" else "per-domain metric")
                    else:
                        ent["margin"] = margins[met]
                        ent["word"] = word(ent["avg"]["ci_low"], ent["avg"]["ci_high"], pts, margins[met])
                    comps[key] = ent
        return damage, comps

    dev_damage, dev_comps = gate_m("DEV", models_dev, N, None)
    L.tree("selection_freeze.dev_comparisons.damage", sfr["dev_comparisons"]["damage"], dev_damage)
    L.tree("selection_freeze.dev_comparisons.comparisons", sfr["dev_comparisons"]["comparisons"], dev_comps)
    # D2c (DEV)
    d2m = {"N": {"acc_c": N.accc}}
    for k, m in models_dev.items():
        d2m[k] = {"acc_c": m.accc, "d2c": N.accc - m.accc}

    def d2c_at(pool, nref):
        meth, delta = {}, {}
        for x in ("A", "F", "L"):
            for t in TS:
                if comparable[x][t] != "COMPARABLE":
                    meth["%s:%s" % (x, t)] = {"status": "NOT_REACHED"}
                    continue
                per = {s: nref.accc - point_model(x, s, t, pool).accc for s in SEEDS}
                per["avg"] = sum(per[s] for s in SEEDS) / 3
                meth["%s:%s" % (x, t)] = per
        for x, y in CMP_PAIRS:
            for t in TS:
                if comparable[x][t] != "COMPARABLE" or comparable[y][t] != "COMPARABLE":
                    delta["%s-%s:%s" % (x, y, t)] = {"status": "NOT_REACHED"}
                    continue
                per = {s: meth["%s:%s" % (x, t)][s] - meth["%s:%s" % (y, t)][s] for s in SEEDS}
                per["avg"] = sum(per[s] for s in SEEDS) / 3
                delta["%s-%s:%s" % (x, y, t)] = per
        return {"method": meth, "delta": delta,
                "note": "report only (v1b protocol 7.1, 9.3): no CI, no word, no status"}

    L.tree("selection_freeze.d2c.models", sfr["d2c"]["models"], d2m)
    L.tree("selection_freeze.d2c.at_t", sfr["d2c"]["at_t"], d2c_at(models_dev, N))
    # G-D5
    gmodels = (["P+-seed%s@330" % s for s in SEEDS] + ["F_d0-seed%s@330" % s for s in SEEDS] +
               ["S-seed%s@330" % s for s in SEEDS] + ["Y-seed%s@330" % s for s in SEEDS] +
               ["%s@%d" % (e["run"], e["s_t"]) for e in tl])
    pairs = [[sums_dev[k]["damage"]["D1-diff"]["dnll"], sums_dev[k]["damage"]["D2"]["damage"]] for k in gmodels]
    rho = spearman([p_[0] for p_ in pairs], [p_[1] for p_ in pairs])
    L.tree("selection_freeze.g_d5", sfr["g_d5"], {"models": gmodels, "n": len(gmodels), "pairs": pairs,
                                                   "report_only": True, "spearman_d1diff_d2": rho})
    print("G-D5 Spearman(D1-diff, D2) over %d DEV models = %.15f" % (len(gmodels), rho))
    # v1 equality (report only)
    v1e = {"report_only": True, "runs": {}}
    for x in ("A", "F"):
        for s in SEEDS:
            rn = "%s-seed%s" % (x, s)
            rel = "metrix/e1-v1/results/runs/%s.json" % rn
            v1 = json.load(open(os.path.join(clone, rel)))
            dp = {d["step"]: d["acq"] for d in v1["dose_points"]}
            amap = {c["step"]: mean_fr(c["fact_scores"], learned) for c in runs[rn]["checks"]}
            steps = [{"step": q, "a_q": amap[q], "v1_acq": Fr(dp[q]), "equal": amap[q] == Fr(dp[q])}
                     for q in (30, 60, 90, 120, 180) if q in amap]
            v1e["runs"][rn] = {"ran": True, "steps": steps, "v1_record": rel, "v1_record_sha256":
                               fsha(os.path.join(clone, rel))}
    L.tree("selection_freeze.v1_equality", sfr["v1_equality"], v1e)

    # -------------------------------------------------------------------------------------------------- TEST
    L.section("10b. test_evaluation_result: T1-T3, match, Gate M TEST comparisons, D2c, final status")
    acq_t = {}
    match = {}
    for x in ("F", "A", "L"):
        for t in TS:
            if comparable[x][t] != "COMPARABLE":
                continue
            vals = [sums_test["%s@%d" % (iso[x][s][1], iso[x][s][0][t]["s_t"])]["acc_learned"] for s in SEEDS]
            acq_t[(x, t)] = sum(vals, Fr(0)) / 3
    for x in ("F", "A", "L"):
        for t in TS:
            if (x, t) not in acq_t:
                continue
            st_ = None
            if x != "F" and ("F", t) in acq_t:
                st_ = "MATCH_FAILED" if abs(acq_t[(x, t)] - acq_t[("F", t)]) > Fr("0.05") else "MATCHED"
            match[(x, t)] = {"acq_test": acq_t[(x, t)], "status": st_}
    L.tree("test_evaluation_result.iso_test.acq_test", ter["iso_test"]["acq_test"],
           {"%s:%s" % k: v for k, v in match.items()})
    t_damage, t_comps = gate_m("TEST", models_test, TN, match)
    L.tree("test_evaluation_result.iso_test.damage", ter["iso_test"]["damage"], t_damage)
    L.tree("test_evaluation_result.comparisons", ter["comparisons"], t_comps)
    L.tree("test_evaluation_result.d2c", ter["d2c"], d2c_at(models_test, TN))
    # T1-T3
    t1b = fact_blk("F-N:TEST:avg", t_d["F"], learned)
    t2s = fact_blk("S-N:TEST:avg", t_d["S"], learned)
    t2y = fact_blk("Y-N:TEST:avg", t_d["Y"], learned)
    tacc = sum((sums_test["F_d0-seed%s@330" % s]["acc_learned"] for s in SEEDS), Fr(0)) / 3
    sNt = sums_test["N"]
    t3 = {"acc_cb": sNt["acc_cb"], "acc_learned": sNt["acc_learned"], "acc_learned:natural": sNt["acc_learned:natural"],
          "acc_learned:random": sNt["acc_learned:random"], "acc_unread": sNt["acc_unread"]}
    tv = {"T1": {"acc_avg": tacc, "delta_avg": t1b},
          "T2": {"S": {"point": t2s["point"], "ci_high": t2s["ci_high"], "delta_avg": t2s},
                 "Y": {"point": t2y["point"], "ci_high": t2y["ci_high"], "delta_avg": t2y}},
          "T3": t3}
    L.tree("test_evaluation_result.values.T", ter["values"]["T"], tv)
    t_sat = {"T1": tacc >= Fr("0.70") and t1b["ci_low"] > 0,
             "T2": all(tv["T2"][a_]["point"] <= 0.05 and tv["T2"][a_]["ci_high"] <= 0.12 for a_ in ("S", "Y")),
             "T3": (in_r(sNt["acc_learned"], "0.15", "0.35") and in_r(sNt["acc_learned:natural"], "0.10", "0.40") and
                    in_r(sNt["acc_learned:random"], "0.10", "0.40") and in_r(sNt["acc_unread"], "0.10", "0.40") and
                    in_r(sNt["acc_cb"], "0.15", "0.35"))}
    L.tree("test_evaluation_result.values.judged.conditions(satisfied)",
           {k: c["satisfied"] for k, c in ter["values"]["judged"]["conditions"].items()}, t_sat)
    test_status = "PASS" if all(t_sat.values()) else "PIPELINE_NOT_QUALIFIED"
    L.leaf("test_evaluation_result.values.judged.test_status", ter["values"]["judged"]["test_status"], test_status)
    # final status (v1 9.7 with v1b replacement of item 3)
    pk = ["%s-%s:TEST:D1-diff:0.80" % (x, y) for x, y in CMP_PAIRS]
    prim = {k: t_comps[k] for k in pk}
    if not g0pass or test_status != "PASS" or not gpass:
        fs, words = "PIPELINE_NOT_QUALIFIED", None
    elif any(p_.get("word") for p_ in prim.values()):
        fs, words = "PASS", {k: p_.get("word") or p_["status"] for k, p_ in prim.items()}
    elif any(p_["status"] == "NOT_REACHED" for p_ in prim.values()):
        fs, words = "NOT_REACHED", None
    else:
        fs, words = "MATCH_FAILED", None
    L.tree("test_evaluation_result.final", ter["final"], {"final_status": fs, "words": words, "primary": prim,
                                                          "note": None})
    L.leaf("test_evaluation_marker.test_files_sha256 == st10_record.files",
           json.dumps(ctx.r("test_evaluation_marker.json")["test_files_sha256"], sort_keys=True),
           json.dumps(ctx.r("st10_record.json")["files"], sort_keys=True))
    aud = json.load(open(os.path.join(ctx.base, "audit", "st10_test_counts.json")))
    st10 = ctx.r("st10_record.json")
    print("st10 counts (Executor): %s" % json.dumps(st10["counts"], sort_keys=True))
    print("st10 L6/L8 counts (data-auditor file audit/st10_test_counts.json): %s" % json.dumps(
        {k: aud.get(k) for k in sorted(aud) if k in ("L6", "L8", "counts")}, sort_keys=True))
    for k in ("L6", "L8"):
        L.tree("st10_record.counts.%s == data-auditor counts" % k, st10["counts"][k], aud[k])
    L.leaf("st10_record.files.general_test.jsonl == data-auditor sha256", st10["files"]["general_test.jsonl"],
           aud["general_test_sha256"])
    L.leaf("st10_record.files.d2_test.jsonl == data-auditor sha256", st10["files"]["d2_test.jsonl"],
           aud["d2_test_sha256"])
    for er in sorted(glob.glob(os.path.join(ctx.res, "experiment_record_*.json"))):
        d = json.load(open(er))
        L.leaf("%s.template field count (Pilot 10: 20)" % os.path.basename(er), len(d["template"]), 20)
    er2 = json.load(open(sorted(glob.glob(os.path.join(ctx.res, "experiment_record_steps10-12_*.json")))[0]))
    st_txt = er2["template"]["Status"]
    L.leaf("experiment_record_steps10-12.Status starts with final status",
           str(st_txt).split()[0].strip(";,.:") if st_txt else None, fs)

    # -------------------------------------------------------------------------------------------------- report
    print("\n=== headline (recomputed)")
    for k in pk:
        c = t_comps[k]
        print("%s: point %.15f  97.5%% CI [%.15f, %.15f]  seeds 101/202/303 = %.6f / %.6f / %.6f  word %s  margin %.15f" % (
            k, c["avg"]["point"], c["avg"]["ci_low"], c["avg"]["ci_high"], c["101"]["point"], c["202"]["point"],
            c["303"]["point"], c["word"], c.get("margin", float("nan"))))
    for (x, t), v in sorted(match.items()):
        dlt = v["acq_test"] - acq_t[("F", t)]
        print("Acq_TEST(%s, %s) = %s = %.6f ; minus F = %s = %.6f ; status %s" % (
            x, t, v["acq_test"], float(v["acq_test"]), dlt, float(dlt), v["status"]))
    for k in sorted(t_comps):
        c = t_comps[k]
        print("TEST %-26s status %-11s word %-13s %s" % (k, c["status"], c.get("word"),
                                                       "primary" if c.get("primary") else "secondary"))
    print("TEST D2c (report only, no word): %s" % json.dumps(d2c_at(models_test, TN)["delta"], sort_keys=True))
    print("T1-T3: %s -> %s ; Gate 0 %s ; Gate D %s ; final status %s ; words %s" % (
        json.dumps(t_sat, sort_keys=True), test_status, "PASS" if g0pass else "FAIL", "PASS" if gpass else "FAIL", fs,
        json.dumps(words, sort_keys=True)))
    if stats:
        print("notes: %s" % json.dumps(stats, sort_keys=True))

    print("\n=== section counts (compared / mismatches)")
    for k, (n, b) in L.sections.items():
        print("%-100s %8d %5d" % (k, n, b))
    early = bool(sfr["early_stop"]["stop"] or sfr["not_run"] or sfr["early_stop"]["method_early_end"])
    result = "PASS" if (not L.mismatches and not missing and not early) else (
        "PASS_EARLY_STOP" if (not L.mismatches and not missing) else "FAIL")
    print("\ncompared: %d (of which per-unit derived values: %d)" % (L.compared, L.unit_compared))
    print("mismatches: %d" % len(L.mismatches))
    print("missing reported_values items: %d" % len(missing))
    print("early stop: %s" % early)
    print("clone_head: %s" % head)
    print("RESULT: %s" % result)
    out = {"result": result, "compared": L.compared, "mismatches": len(L.mismatches), "missing": len(missing),
           "clone_head": head, "compared_per_unit": L.unit_compared, "final_status_recomputed": fs,
           "mismatch_paths": L.mismatches[:200]}
    if early:
        out["not_produced"] = []
        out["not_run"] = []
    if a.json_out:
        with open(a.json_out, "w", encoding="utf-8") as f:
            json.dump(out, f, indent=1, sort_keys=True, ensure_ascii=False)
            f.write("\n")
    return 0 if result in ("PASS", "PASS_EARLY_STOP") else 1


if __name__ == "__main__":
    sys.exit(main())
