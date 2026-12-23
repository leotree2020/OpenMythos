"""data-auditor, METRIX-E2 implementation-ruling patch (Owner message metrix/e2/tasks/E2_IMPL_RULING_OWNER_MESSAGE.md),
work commit, round 1 (staged tree a542453d on HEAD 8d0c5d2b): shared helpers of the da_ruling_r1_* scripts.

Copied from my own da_impl_r2_lib.py (data-auditor, implementation work commit 1, round 2); changed only the scratch
paths of this session. Written by data-auditor from the protocol texts (E2 protocol and the four E2 JSON files at the
freeze commit 5d9cd85c; v1b protocol and its three copied JSON files at cad9de8e; v1 protocol at 9a19e70e). It does not
import, call or copy any Executor code (metrix/e2/src/, metrix/e2/run_e2.py, metrix/e2/tests/, metrix/e2/reports/,
metrix/e2/audit/e2_*.py, metrix/e1-v1b/src/). The Executor's modules were only read to learn the names of record
fields. Standard library only. CPU only; no model weights; no TEST row is read anywhere (the TEST-stage records of the
normal drill are SYNTHETIC values, the D1 TEST values of the st10_d1 drill are made-up positions, not TEST data).
"""
import hashlib
import json
import math
import os
import random
import re
import subprocess
from fractions import Fraction

REPO = "/home/user/OpenMythos"
SCRATCH = "/tmp/claude-0/s/777108280449/scratchpad"
WORK = SCRATCH + "/da_ruling_r1"
E2_FREEZE = "5d9cd85cc5c48da42571060f4b583b65f3584b1f"
V1B_FREEZE = "cad9de8e594c400083cabffcd99830c94b81f486"
V1_FREEZE = "9a19e70e1bc16130368caa00bd1bf6fbc126bc8c"
FROZEN_FILES = ["metrix/e2/METRIX_E2_PROTOCOL.md", "metrix/e2/DATA_MANIFEST.json", "metrix/e2/SPLIT_MANIFEST.json",
                "metrix/e2/DAMAGE_MANIFEST.json", "metrix/e2/ARM_SPACE.json"]
RELATIONS = ["capital", "currency", "founder", "river"]
STRATA = ["natural", "random"]
DOMAINS = ["books", "c4", "fineweb", "wikitext"]
D1_SETS = {"D1-all": ["books", "c4", "fineweb", "wikitext"], "D1-diff": ["books", "c4", "wikitext"],
           "D1-same": ["fineweb"]}
SEEDS = [101, 202, 303]
BOOTSTRAP_SEED = 20261130
B = 10000
STOP = Fraction(4, 5)
HALF = Fraction(1, 2)


# ------------------------------------------------------------------------------------------------ basics

def rng_rule(seed, purpose):
    """DATA_MANIFEST.json seeds.rng_rule, written from its text."""
    return random.Random(int.from_bytes(hashlib.sha256(f"{seed}:{purpose}".encode("utf-8")).digest()[:8], "big"))


def canon(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


def file_sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def git(repo, *args):
    return subprocess.run(["git", "-C", repo, *args], capture_output=True, check=True).stdout


def staged_tree(repo):
    """git write-tree of the staged index without writing into the repository: the index is copied to the
    scratch directory and new objects (if any) go to a scratch object directory; the repository's objects are
    used read-only as alternates."""
    import shutil
    import tempfile
    os.makedirs(WORK, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="wt_", dir=WORK)
    shutil.copyfile(os.path.join(repo, ".git", "index"), os.path.join(tmp, "index"))
    os.makedirs(os.path.join(tmp, "objects"))
    env = dict(os.environ, GIT_INDEX_FILE=os.path.join(tmp, "index"), GIT_OBJECT_DIRECTORY=os.path.join(tmp, "objects"),
               GIT_ALTERNATE_OBJECT_DIRECTORIES=os.path.join(repo, ".git", "objects"))
    out = subprocess.run(["git", "-C", repo, "write-tree"], capture_output=True, check=True, env=env).stdout
    shutil.rmtree(tmp)
    return out.decode().strip()


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def F(x):
    """A recorded exact value ("49/60", "0", "-1/9") or a Fraction -> Fraction."""
    if isinstance(x, Fraction):
        return x
    if isinstance(x, bool) or x is None:
        raise TypeError("not a fraction: %r" % (x,))
    if isinstance(x, int):
        return Fraction(x)
    return Fraction(str(x))


def fs(x):
    """Fraction -> the record's string form."""
    x = F(x)
    return str(x.numerator) if x.denominator == 1 else "%d/%d" % (x.numerator, x.denominator)


def mean(xs):
    xs = list(xs)
    return sum(xs, Fraction(0)) / len(xs)


# ------------------------------------------------------------------------------------------------ fact ids

FID = re.compile(r"^E2-(L|U)-(capital|currency|founder|river)-(nat|rnd)-(\d\d)$")


def fact_info(fid):
    m = FID.match(fid)
    if m is None:
        raise ValueError(fid)
    return {"exposure": "learned" if m.group(1) == "L" else "unread", "relation": m.group(2),
            "stratum": "natural" if m.group(3) == "nat" else "random", "index": int(m.group(4))}


def fact_order_key(fid):
    """facts.jsonl order of the generator (v1 2.1 as kept by E2 2.1): relation, stratum, learned 01-30 then unread."""
    i = fact_info(fid)
    return (RELATIONS.index(i["relation"]), STRATA.index(i["stratum"]), 0 if i["exposure"] == "learned" else 1,
            i["index"])


# ------------------------------------------------------------------------------------------------ comparisons

class Cmp:
    """Counts compared items and mismatches; floats |a - b| <= 1e-12, exact values exactly, others with ==."""

    def __init__(self, name):
        self.name = name
        self.compared = 0
        self.mismatches = []
        self.groups = {}
        self.group = None
        self.missing = []

    def start(self, group):
        self.group = group
        self.groups.setdefault(group, [0, 0])

    def _eq(self, got, want):
        if isinstance(got, Fraction) or isinstance(want, Fraction):
            try:
                return F(got) == F(want)
            except (TypeError, ValueError, ZeroDivisionError):
                return False
        if isinstance(got, bool) or isinstance(want, bool):
            return type(got) is type(want) and got == want
        if isinstance(got, float) or isinstance(want, float):
            if not isinstance(got, (int, float)) or not isinstance(want, (int, float)):
                return False
            if math.isnan(got) or math.isnan(want):
                return False
            return abs(float(got) - float(want)) <= 1e-12
        return got == want

    def eq(self, label, got, want):
        """got = my recomputed value, want = the value in the record."""
        ok = self._eq(got, want)
        self.compared += 1
        g = self.groups.setdefault(self.group, [0, 0])
        g[0] += 1
        if not ok:
            g[1] += 1
            self.mismatches.append({"group": self.group, "item": label, "recomputed": repr(got), "record": repr(want)})
            print("    MISMATCH %s | %s: recomputed %r, record %r" % (self.group, label, got, want))
        return ok

    def need(self, label, cond, why=""):
        """A reported_values item (file / field) that must exist."""
        if not cond:
            self.missing.append({"item": label, "why": why})
            print("    MISSING %s %s" % (label, why))
        return cond

    def summary_lines(self):
        out = []
        for g, (n, m) in self.groups.items():
            out.append("  [%s] compared %d, mismatches %d" % (g, n, m))
        return out


# ------------------------------------------------------------------------------------------------ bootstrap

def percentile(sorted_xs, p):
    """Linear interpolation at position (B - 1) * p / 100 (v1 8, interpretation B11; numpy 'linear')."""
    n = len(sorted_xs)
    pos = (n - 1) * p / 100.0
    lo = int(math.floor(pos))
    hi = min(lo + 1, n - 1)
    frac = pos - lo
    return sorted_xs[lo] + (sorted_xs[hi] - sorted_xs[lo]) * frac


def boot_facts(diff_by_fact, purpose, pcts):
    """v1 8 fact metric (B10): one generator rng_rule(BOOTSTRAP_SEED, purpose); per replicate natural then random,
    r.choices(d_stratum, k=len(d_stratum)), the stratum lists in facts.jsonl order; statistic = mean over all drawn
    facts. diff_by_fact: {fact_id: Fraction}. Returns dict (point_exact, point, ci_low, ci_high, units...)."""
    fids = sorted(diff_by_fact, key=fact_order_key)
    strata = {s: [diff_by_fact[f] for f in fids if fact_info(f)["stratum"] == s] for s in STRATA}
    point = mean(diff_by_fact[f] for f in fids)
    r = rng_rule(BOOTSTRAP_SEED, purpose)
    fl = {s: [float(x) for x in strata[s]] for s in STRATA}
    n = sum(len(v) for v in fl.values())
    reps = []
    for _ in range(B):
        tot = 0.0
        for s in STRATA:
            if fl[s]:
                tot += math.fsum(r.choices(fl[s], k=len(fl[s])))
        reps.append(tot / n)
    reps.sort()
    return {"point_exact": point, "point": float(point), "ci_low": percentile(reps, pcts[0]),
            "ci_high": percentile(reps, pcts[1]), "units": n,
            "units_per_stratum": {s: len(strata[s]) for s in STRATA}, "purpose": purpose, "replicates": B,
            "ci_percentiles": list(pcts)}


def boot_d1(diff_windows, metric, purpose, pcts=(2.5, 97.5)):
    """v1 8 D1: diff_windows = [(domain, value)] in file order; statistic = mean of the domain means over the
    metric's domains; per replicate, domains in books, c4, fineweb, wikitext order (only those the metric uses),
    r.choices(windows, k=n_domain)."""
    doms = D1_SETS[metric]
    by = {d: [v for (dd, v) in diff_windows if dd == d] for d in DOMAINS}
    point = math.fsum(math.fsum(by[d]) / len(by[d]) for d in doms) / len(doms)
    r = rng_rule(BOOTSTRAP_SEED, purpose)
    reps = []
    for _ in range(B):
        ms = []
        for d in doms:
            s = r.choices(by[d], k=len(by[d]))
            ms.append(math.fsum(s) / len(s))
        reps.append(math.fsum(ms) / len(ms))
    reps.sort()
    return {"point": point, "ci_low": percentile(reps, pcts[0]), "ci_high": percentile(reps, pcts[1]),
            "domains": doms, "purpose": purpose, "replicates": B, "ci_percentiles": list(pcts)}


def boot_items(diff_items, purpose, pcts=(2.5, 97.5)):
    """v1 8 D2 (and D2c): items unstratified, r.choices(items, k=n)."""
    n = len(diff_items)
    point = math.fsum(diff_items) / n
    r = rng_rule(BOOTSTRAP_SEED, purpose)
    reps = []
    for _ in range(B):
        reps.append(math.fsum(r.choices(diff_items, k=n)) / n)
    reps.sort()
    return {"point": point, "ci_low": percentile(reps, pcts[0]), "ci_high": percentile(reps, pcts[1]),
            "purpose": purpose, "replicates": B, "ci_percentiles": list(pcts), "units": n}


# ------------------------------------------------------------------------------------------------ scoring

def judge(scores, ai):
    """v1 5: correct iff the answer's score is strictly above every other candidate's (ties wrong)."""
    others = [s for i, s in enumerate(scores) if i != ai]
    return scores[ai] > max(others)


def argmax_first(scores):
    best = 0
    for i, s in enumerate(scores):
        if s > scores[best]:
            best = i
    return best


def fact_scores(qa_units):
    """{fact_id: Score} with Score = correct questions / questions (v1 5), from the per-question units."""
    tot, ok = {}, {}
    for u in qa_units:
        f = u["fact_id"]
        tot[f] = tot.get(f, 0) + 1
        ok[f] = ok.get(f, 0) + (1 if judge(u["scores"], u["answer_index"]) else 0)
    return {f: Fraction(ok[f], tot[f]) for f in tot}


def acc(scores, fids):
    fids = [f for f in fids if f in scores]
    return mean(scores[f] for f in fids) if fids else None


def d2_correct(units):
    return [1 if judge(u["scores"], u["answer_index"]) else 0 for u in sorted(units, key=lambda u: u["item"])]


def d2c_correct(units):
    """v1b 7.1 D2c: mu(l) = fsum over items / n; corrected score s - mu; correct iff strictly the maximum."""
    us = sorted(units, key=lambda u: u["item"])
    n = len(us)
    mu = [math.fsum(u["scores"][l] for u in us) / n for l in range(4)]
    out = []
    for u in us:
        sc = [u["scores"][l] - mu[l] for l in range(4)]
        out.append(1 if judge(sc, u["answer_index"]) else 0)
    return out


def d1_by_doc(units):
    return {(u["domain"], u["doc_id"]): u["nll"] for u in units}


def d1_levels(units):
    by = {d: [u["nll"] for u in units if u["domain"] == d] for d in DOMAINS}
    lv = {"D1-" + d: math.fsum(by[d]) / len(by[d]) for d in DOMAINS}
    for k, doms in D1_SETS.items():
        lv[k] = math.fsum(lv["D1-" + d] for d in doms) / len(doms)
    return lv


def d1_damage(units_x, units_n):
    """per-window d = NLL_x - NLL_N (same windows), domain means, D1-all / -diff / -same; ppl% = (exp(d) - 1) * 100."""
    nn = d1_by_doc(units_n)
    by = {d: [] for d in DOMAINS}
    for u in units_x:
        by[u["domain"]].append(u["nll"] - nn[(u["domain"], u["doc_id"])])
    out = {}
    dm = {d: math.fsum(by[d]) / len(by[d]) for d in DOMAINS}
    for d in DOMAINS:
        out["D1-" + d] = dm[d]
    for k, doms in D1_SETS.items():
        out[k] = math.fsum(dm[d] for d in doms) / len(doms)
    return {k: {"dnll": v, "ppl_degradation_pct": (math.exp(v) - 1.0) * 100.0} for k, v in out.items()}


def window_diffs(units_x, units_y):
    """[(domain, NLL_x(w) - NLL_y(w))] in the order of units_x."""
    yy = d1_by_doc(units_y)
    return [(u["domain"], u["nll"] - yy[(u["domain"], u["doc_id"])]) for u in units_x]
