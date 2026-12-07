"""data-auditor, METRIX-E2B implementation work commit 1, round 2: shared helpers of the da_e2b_impl_r2_* scripts.

Written by the data-auditor from the protocol (metrix/e2b/METRIX_E2B_PROTOCOL.md at the freeze commit
89c64b089e7917541cfb36f6dc6daad5dfad1f1d), its four JSON files, the v1 / v1b definitions they keep (v1 section 5, 7.1,
8 with B10-B12; v1b 7.1 D2c) and the record layouts of the drill repositories. Nothing here imports, calls or copies
the Executor's code (metrix/e2b/src, metrix/e2b/tests, metrix/e2b/run_e2b.py, metrix/e2b/reports/*.py, metrix/e2/*):
only the Python standard library, git and the JSON records. No model, no weights, no TEST data.
"""
import hashlib
import json
import math
import os
import random
import re
import subprocess
import sys
import time
from fractions import Fraction
from pathlib import Path

REPO = Path("/home/user/OpenMythos")
SCRATCH = Path("/tmp/claude-0/s/448800666423/scratchpad/da_impl_r2")
FREEZE = "89c64b089e7917541cfb36f6dc6daad5dfad1f1d"
HEAD_EXPECTED = "8537c59df6a79dcbc889a03f4b74dfb32c43d9ba"
TREE_EXPECTED = "f717a174ea0e497db42c1cc14c47c06cbf73c7cf"
TREE_R1 = "8e2790a14e1d0731113012a8697418c4ab0f2334"
# Two sets of inputs: "r2" = the regenerated evidence of this round (staged tree f717a174), "r1" = the round-1 evidence
# kept unchanged in metrix/e2b/reviews/tree-8e2790a14e1d/r1_evidence/ (used only by the sensitivity check of item D7).
# WORK: the Executor's work directories (outside the repository; non-TEST generated data only) of each set.
R1E = REPO / "metrix/e2b/reviews/tree-8e2790a14e1d/r1_evidence"
SCR = Path("/tmp/claude-0/s/448800666423/scratchpad")
SETS = {
    "r2": {"bundles": {"smoke": REPO / "metrix/e2b/reports/impl/wc1_smoke/smoke_repo.bundle",
                       "normal": REPO / "metrix/e2b/reports/impl/drills/normal.bundle",
                       "st23_coarse_jump": REPO / "metrix/e2b/reports/impl/drills/st23_coarse_jump.bundle"},
           "smoke_data": SCR / "smoke_wc1r2/data", "drills": SCR / "drills_wc1r2"},
    "r1": {"bundles": {"smoke": R1E / "reports/impl/wc1_smoke/smoke_repo.bundle",
                       "normal": R1E / "reports/impl/drills/normal.bundle",
                       "st23_coarse_jump": R1E / "reports/impl/drills/st23_coarse_jump.bundle"},
           "smoke_data": SCR / "smoke_wc1/data", "drills": SCR / "drills_wc1"},
}
SET = "r2"
BUNDLES = dict(SETS["r2"]["bundles"])


def use_set(name):
    """Switch every script to the inputs of set `name` ('r2' or 'r1')."""
    global SET
    SET = name
    BUNDLES.clear()
    BUNDLES.update(SETS[name]["bundles"])


def work(key):
    return SETS[SET][key]
BRANCH = "metrix-e2"
SEEDS = (101, 202, 303)
STOP = Fraction(4, 5)
DEN = 240
FLOAT_TOL = 1e-12


# ----------------------------------------------------------------------------------------------- shell / git

def sh(cmd, cwd=None, show=True, indent="    "):
    """Run a command (list), print it and its output (stdout + stderr) when `show`; return (rc, stdout)."""
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if show:
        print("  $ " + " ".join(str(c) for c in cmd) + ("" if cwd is None else "   (cwd %s)" % cwd))
        for line in (p.stdout + p.stderr).rstrip("\n").splitlines():
            print(indent + line)
        print(indent + "exit=%d" % p.returncode)
    return p.returncode, p.stdout


def git_show(rev_path):
    """Bytes of `git show <rev>:<path>` in the main repository."""
    return subprocess.run(["git", "-C", str(REPO), "show", rev_path], capture_output=True, check=True).stdout


def frozen_json(name):
    """One of the five frozen files of E2B, as stored at the freeze commit."""
    return json.loads(git_show("%s:metrix/e2b/%s" % (FREEZE, name)).decode("utf-8"))


_CLONES = [0]


def fresh_clone(name, show=True):
    """git clone <bundle> into a new directory under SCRATCH (outside the repository); checks out the branch."""
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()) + "_%d" % os.getpid()
    _CLONES[0] += 1
    dest = SCRATCH / ("clone_%s_%s_%s_%d" % (SET, name, stamp, _CLONES[0]))
    sh(["git", "bundle", "list-heads", str(BUNDLES[name])], show=show)
    rc, _ = sh(["git", "clone", "-q", "-b", BRANCH, str(BUNDLES[name]), str(dest)], show=show)
    if rc != 0:
        raise SystemExit("clone of %s failed" % name)
    return dest


def clone_facts(dest, show=True):
    """HEAD, refs, commit count and working-tree status of a clone."""
    head = subprocess.run(["git", "-C", str(dest), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    refs = subprocess.run(["git", "-C", str(dest), "for-each-ref", "--format=%(refname)"], capture_output=True,
                          text=True).stdout.split()
    n = subprocess.run(["git", "-C", str(dest), "rev-list", "--count", "HEAD"], capture_output=True,
                       text=True).stdout.strip()
    st = subprocess.run(["git", "-C", str(dest), "status", "--porcelain"], capture_output=True, text=True).stdout
    return {"head": head, "refs": refs, "commits": int(n), "status": st}


def tracked_files(dest):
    return subprocess.run(["git", "-C", str(dest), "ls-files"], capture_output=True, text=True).stdout.split("\n")[:-1]


def all_history_paths(dest):
    """Every path that appears in any commit of any ref of a clone (added, changed or deleted)."""
    out = subprocess.run(["git", "-C", str(dest), "log", "--all", "--format=", "--name-only"], capture_output=True,
                         text=True).stdout.split("\n")
    return sorted({p for p in out if p})


# ----------------------------------------------------------------------------------------------- values

def fr(x):
    """A recorded exact value ('a/b', 'n', int) -> Fraction; None stays None."""
    if x is None:
        return None
    if isinstance(x, Fraction):
        return x
    if isinstance(x, bool):
        raise TypeError("bool is not an exact value")
    if isinstance(x, int):
        return Fraction(x)
    if isinstance(x, str):
        return Fraction(x)
    raise TypeError("not an exact value: %r" % (x,))


def fstr(x):
    return None if x is None else str(Fraction(x))


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_file(p):
    return sha256_bytes(Path(p).read_bytes())


def canonical(obj):
    """The canonical serialization of the frozen hashing rule (v1b DATA_MANIFEST hashing, kept by E2B)."""
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


# ----------------------------------------------------------------------------------------------- comparator

class Cmp:
    """Item-by-item comparison of recomputed values with recorded values. Floats: |a - b| <= 1e-12; exact values
    (Fractions, 'a/b' strings) by exact equality; ints, strings, bools, None and containers exactly."""

    def __init__(self, title):
        self.title = title
        self.groups = {}
        self.cur = None
        self.mismatches = []
        self.missing = []

    def group(self, name):
        self.cur = name
        self.groups.setdefault(name, [0, 0, 0])

    def _bump(self, i):
        self.groups[self.cur][i] += 1

    def miss(self, where, why="missing"):
        self.missing.append((self.cur, where, why))
        self._bump(2)
        print("    MISSING %s: %s" % (where, why))

    def ok(self, where, cond, detail=""):
        """A boolean check (counted as one comparison)."""
        self._bump(0)
        if not cond:
            self._bump(1)
            self.mismatches.append((self.cur, where, detail))
            print("    MISMATCH %s: %s" % (where, detail))
        return bool(cond)

    def exact(self, where, mine, rec):
        """Exact rational comparison (recorded as 'a/b' strings or numbers)."""
        self._bump(0)
        try:
            same = (mine is None and rec is None) or (mine is not None and rec is not None and fr(mine) == fr(rec))
        except (TypeError, ValueError, ZeroDivisionError):
            same = False
        if not same:
            self._bump(1)
            self.mismatches.append((self.cur, where, "mine %r recorded %r" % (fstr(mine) if isinstance(
                mine, Fraction) else mine, rec)))
            print("    MISMATCH %s: mine %r recorded %r" % (where, mine if not isinstance(mine, Fraction) else
                                                            str(mine), rec))
        return same

    def flt(self, where, mine, rec):
        self._bump(0)
        same = (mine is None and rec is None) or (
            isinstance(rec, (int, float)) and not isinstance(rec, bool) and mine is not None
            and math.isfinite(float(mine)) and abs(float(mine) - float(rec)) <= FLOAT_TOL)
        if not same:
            self._bump(1)
            self.mismatches.append((self.cur, where, "mine %r recorded %r" % (mine, rec)))
            print("    MISMATCH %s: mine %r recorded %r" % (where, mine, rec))
        return same

    def eq(self, where, mine, rec):
        """Exact equality of ints, strings, bools, None, lists and dicts."""
        self._bump(0)
        same = mine == rec and isinstance(mine, bool) == isinstance(rec, bool)
        if not same:
            self._bump(1)
            self.mismatches.append((self.cur, where, "mine %r recorded %r" % (mine, rec)))
            print("    MISMATCH %s: mine %r recorded %r" % (where, _short(mine), _short(rec)))
        return same

    def totals(self):
        c = sum(v[0] for v in self.groups.values())
        m = sum(v[1] for v in self.groups.values())
        s = sum(v[2] for v in self.groups.values())
        return c, m, s

    def summary(self):
        print("  -- %s: per group (compared / mismatches / missing)" % self.title)
        for g, (c, m, s) in self.groups.items():
            print("    [%s] %d / %d / %d" % (g, c, m, s))
        c, m, s = self.totals()
        print("  -- %s: compared %d, mismatches %d, missing %d" % (self.title, c, m, s))
        return c, m, s


def _short(x, n=300):
    s = repr(x)
    return s if len(s) <= n else s[:n] + "..."


# ----------------------------------------------------------------------------------------------- facts

FACT_RE = re.compile(r"^E2-(L|U)-(capital|currency|founder|river)-(nat|rnd)-(\d\d)$")


def fact_info(fid):
    """(exposure, relation, stratum) from the frozen fact_id format E2-<L|U>-<relation>-<nat|rnd>-<NN> (protocol
    2.1 item 2)."""
    m = FACT_RE.match(fid)
    if not m:
        raise ValueError("not an E2 fact id: %r" % fid)
    return ("learned" if m.group(1) == "L" else "unread", m.group(2), "natural" if m.group(3) == "nat" else "random")


def judge(scores, ai):
    """v1 5 / Pilot 5: correct iff the answer's candidate score is strictly larger than every other (a tie is
    wrong); prediction = the first index of the maximum; K = 1 + number of other candidates scoring strictly above
    the answer (the answer's rank); top2_gap = the largest minus the second largest score."""
    best = max(scores)
    pred = scores.index(best)
    correct = all(scores[ai] > s for i, s in enumerate(scores) if i != ai)
    k = 1 + sum(1 for i, s in enumerate(scores) if i != ai and s > scores[ai])
    srt = sorted(scores, reverse=True)
    return {"correct": correct, "prediction": pred, "K": k, "top2_gap": srt[0] - srt[1]}


def fact_scores_from_rows(rows):
    """Score(f) = correct questions / questions of f (exact), from per-question rows."""
    num, den = {}, {}
    for r in rows:
        f = r["fact_id"]
        num[f] = num.get(f, 0) + (1 if r["correct"] else 0)
        den[f] = den.get(f, 0) + 1
    return {f: Fraction(num[f], den[f]) for f in num}


def all_correct_from_rows(rows):
    out = {}
    for r in rows:
        out[r["fact_id"]] = out.get(r["fact_id"], True) and bool(r["correct"])
    return {f: Fraction(int(v)) for f, v in out.items()}


def mean_over(scores, ids):
    if not ids:
        raise ValueError("mean over no fact")
    return sum((fr(scores[f]) for f in ids), Fraction(0)) / len(ids)


# ----------------------------------------------------------------------------------------------- randomness

def rng_rule(seed, purpose):
    """v1 0 / Pilot 0: random.Random(int.from_bytes(sha256(f"{SEED}:{purpose}").digest()[:8], "big"))."""
    return random.Random(int.from_bytes(hashlib.sha256(("%s:%s" % (seed, purpose)).encode("utf-8")).digest()[:8],
                                        "big"))


def stream_rows(seed, purpose_fmt, n, m, steps):
    """Protocol 5.3: the stream P_1, P_2, ... (P_k = list(range(n)) shuffled by rng_rule(seed, purpose with <k> = k));
    step s takes stream positions (s - 1) m .. s m - 1. Returns [[rows of step 1], [rows of step 2], ...]."""
    need = steps * m
    flat, k = [], 0
    while len(flat) < need:
        k += 1
        p = list(range(n))
        rng_rule(seed, purpose_fmt.replace("<k>", str(k))).shuffle(p)
        flat += p
    return [flat[(s - 1) * m: s * m] for s in range(1, steps + 1)]


def percentile(sorted_vals, p):
    """B11: linear interpolation at position (B - 1) p / 100 of the sorted values (numpy 'linear')."""
    pos = (len(sorted_vals) - 1) * p / 100.0
    lo = int(math.floor(pos))
    hi = min(lo + 1, len(sorted_vals) - 1)
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (pos - lo)


BOOT_SEED = 20261130
N_BOOT = 10000


def fact_boot(diff, ids_in_order, purpose, ci):
    """v1 8 / Pilot 6 with B10, B11: per replicate, for natural then random, r.choices(the stratum's differences in
    facts.jsonl order, k = their number); the statistic is the mean of all drawn values. `diff`: fact -> exact
    difference. Returns point (exact), lo, hi, units per stratum."""
    by = {"natural": [], "random": []}
    for f in ids_in_order:
        by[fact_info(f)[2]].append(float(diff[f]))
    r = rng_rule(BOOT_SEED, purpose)
    reps = []
    for _ in range(N_BOOT):
        drawn = []
        for s in ("natural", "random"):
            if by[s]:
                drawn += r.choices(by[s], k=len(by[s]))
        reps.append(sum(drawn) / len(drawn))
    reps.sort()
    point = sum((diff[f] for f in ids_in_order), Fraction(0)) / len(ids_in_order)
    return {"point_exact": point, "ci_low": percentile(reps, ci[0]), "ci_high": percentile(reps, ci[1]),
            "units": len(ids_in_order), "units_per_stratum": {s: len(v) for s, v in by.items()}}


D1_DOMAINS = ("books", "c4", "fineweb", "wikitext")
D1_DIFF = ("books", "c4", "wikitext")
D1_SAME = ("fineweb",)


def metric_domains(metric):
    if metric == "D1-all":
        return D1_DOMAINS
    if metric == "D1-diff":
        return D1_DIFF
    if metric == "D1-same":
        return D1_SAME
    d = metric[3:]
    if metric.startswith("D1-") and d in D1_DOMAINS:
        return (d,)
    raise ValueError(metric)


def d1_stat(vals, doms_of, doms):
    """Mean over the metric's domains of the domain mean of the per-window values (v1 7.1)."""
    means = []
    for d in doms:
        v = [x for x, y in zip(vals, doms_of) if y == d]
        means.append(sum(v) / len(v))
    return sum(means) / len(means)


def d1_boot(delta, doms_of, doms, purpose, ci):
    """v1 8 D1: per replicate, per domain in the order books, c4, fineweb, wikitext (only the metric's), r.choices(the
    domain's values in file order, k = their number); statistic = mean of the domain means."""
    lists = [[x for x, y in zip(delta, doms_of) if y == d] for d in doms]
    r = rng_rule(BOOT_SEED, purpose)
    reps = []
    for _ in range(N_BOOT):
        reps.append(sum(sum(r.choices(v, k=len(v))) / len(v) for v in lists) / len(lists))
    reps.sort()
    return {"point": d1_stat(delta, doms_of, doms), "ci_low": percentile(reps, ci[0]),
            "ci_high": percentile(reps, ci[1]), "units": len(delta), "domains": list(doms)}


def item_boot(delta, purpose, ci):
    """v1 8 D2: r.choices(items in file order, k = number of items) per replicate; statistic = mean."""
    r = rng_rule(BOOT_SEED, purpose)
    n = len(delta)
    reps = sorted(sum(r.choices(delta, k=n)) / n for _ in range(N_BOOT))
    return {"point": sum(delta) / n, "ci_low": percentile(reps, ci[0]), "ci_high": percentile(reps, ci[1]),
            "units": n}


def d2c_correct(rows):
    """v1b 7.1 D2c: mu(l) = fsum over the items in order / n; s_c = s - mu(l); c_c = 1[s_c(answer) > every other]."""
    n = len(rows)
    k = len(rows[0]["scores"])
    mu = [math.fsum(r["scores"][l] for r in rows) / n for l in range(k)]
    cc = []
    for r in rows:
        sc = [r["scores"][l] - mu[l] for l in range(k)]
        a = r["answer_index"]
        cc.append(1 if all(sc[a] > sc[l] for l in range(k) if l != a) else 0)
    return cc


# ----------------------------------------------------------------------------------------------- the design (smoke)

def clamp(n):
    return Fraction(min(DEN, max(0, int(n))), DEN)


# E2B-I1 (metrix/e2b/src/metrix_e2b/interpretations.py, E2B-I1 text; the trajectory table is the module docstring of
# metrix/e2b/src/metrix_e2b/synthetic.py, part 1): designed numerators over 240, (Acq1, Acq2) at step q of a stage.
# Restated here from that written specification (not imported): the drill and smoke decisions read these values.
DESIGN = {
    "F-stage1": lambda q: (4 * q + 64, 40),
    "A-stage1": lambda q: (4 * q + 70, 40),
    "F-seq.stage2": lambda q: (196 - 3 * q, 40 + 8 * q),
    "F-rep4.stage2": lambda q: (196 - q, 40 + 6 * q),
    "F-rep1.stage2": lambda q: (196 - 2 * q, 40 + 7 * q),
    "F-cons.stage3": lambda q: (133 + 5 * q, 208 - 2 * q),
    "A-seq.stage2": lambda q: (202 - 3 * q, 40 + 8 * q),
}
# metrix/e2b/reports/impl/drills/make_drill_inputs.py docstring and ST23_COARSE_JUMP: F stage 1 of seed 202 has Acq1
# 64/240 before step 6 and 200/240 from step 6 (Acq2 40/240).
DESIGN_OVERRIDES = {
    "st23_coarse_jump": {("F-stage1", 202): lambda q: (64 if q < 6 else 200, 40)},
}


def designed(repo_name, stage, seed, q):
    fn = DESIGN_OVERRIDES.get(repo_name, {}).get((stage, seed)) or DESIGN[stage]
    a1, a2 = fn(q)
    return clamp(a1), clamp(a2)


# ----------------------------------------------------------------------------------------------- the check schedule

STAGE_NUMBER = {"F-stage1": 1, "A-stage1": 1, "F-seq.stage2": 2, "F-rep4.stage2": 2, "F-rep1.stage2": 2,
                "A-seq.stage2": 2, "F-cons.stage3": 3}
TARGET = {1: ("Acq1", "batch1"), 2: ("Acq2", "batch2"), 3: ("Acq1", "batch1")}
OTHER = {"batch1": "batch2", "batch2": "batch1"}


def thresholds(arm_space):
    """T per stage number from ARM_SPACE.json acquisition_check.fine_threshold (exact)."""
    ft = arm_space["acquisition_check"]["fine_threshold"]
    return {1: Fraction(ft["stage1"]), 2: Fraction(ft["stage2"]), 3: Fraction(ft["stage3"])}


def replay(a0, value_at, s_max, T, coarse_every=6):
    """Protocol 6.2-6.3 replayed: `value_at(q, kind)` returns the target batch's value at step q for a check of
    `kind` ('coarse' or 'fine'), or raises KeyError when there is none. Returns a dict: events [(q, kind)], status,
    outcome, reason, s_star, stop_step, switch_step (0: per-step from step 1; q: after that coarse check; None)."""
    ev = []
    if a0 >= STOP:
        return {"events": ev, "outcome": "REACHED", "status": "REACHED", "reason": None, "s_star": 0,
                "stop_step": 0, "switch_step": None, "start_reached": True}
    per_step = a0 >= T
    switch = 0 if per_step else None
    q = 0
    while q < s_max:
        q += 1
        if per_step:
            a = value_at(q, "fine")
            ev.append((q, "fine"))
            if a >= STOP:
                ev.append((q, "other"))
                return {"events": ev, "outcome": "REACHED", "status": "REACHED", "reason": None, "s_star": q,
                        "stop_step": q, "switch_step": switch}
        elif q % coarse_every == 0:
            a = value_at(q, "coarse")
            ev.append((q, "coarse"))
            if a >= STOP:
                return {"events": ev, "outcome": "COARSE_JUMP", "status": "NOT_REACHED", "reason": "COARSE_JUMP",
                        "s_star": None, "stop_step": q, "switch_step": None}
            if a >= T:
                per_step, switch = True, q
    return {"events": ev, "outcome": "NEVER", "status": "NOT_REACHED", "reason": "NEVER", "s_star": None,
            "stop_step": s_max, "switch_step": switch}


def banner(title):
    print("=" * 118)
    print(title)
    print("=" * 118)


def header(script):
    """The first lines of every script's stdout: host, python, repository HEAD and staged tree."""
    host = subprocess.run(["hostname"], capture_output=True, text=True).stdout.strip()
    head = subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    tree = subprocess.run(["git", "-C", str(REPO), "write-tree"], capture_output=True, text=True).stdout.strip()
    print("%s ; data-auditor METRIX-E2B implementation work commit 1, round 2" % script)
    print("host %s (Claude Code cloud container, CPU only) ; python %s ; standard library + git only ; no model "
          "weights ; no TEST data" % (host, sys.version.split()[0]))
    print("repository HEAD %s (expected %s) ; staged tree (git write-tree) %s (expected %s)" % (
        head, HEAD_EXPECTED, tree, TREE_EXPECTED))
    print("started %s UTC" % time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime()))
    return head == HEAD_EXPECTED and tree == TREE_EXPECTED


# ----------------------------------------------------------------------------------------------- self-test

def _selftest():
    """Hand-made trajectories through every branch of replay() (protocol 6.2-6.3), boundaries exact; judge() ties."""
    header("da_e2b_impl_r2_lib.py (self-test of the shared helpers)")
    T = Fraction(2, 5)
    F = Fraction
    cases = [
        # name, a0, value(q), s_max, expected (events, outcome, status, reason, s_star, stop_step, switch_step)
        ("coarse zone, switch at 12 (a = T exactly), s* 15 (a = 4/5 exactly)", F(1, 10),
         lambda q: F(1, 10) if q < 12 else (T if q < 15 else STOP), 160,
         ([(6, "coarse"), (12, "coarse"), (13, "fine"), (14, "fine"), (15, "fine"), (15, "other")], "REACHED",
          "REACHED", None, 15, 15, 12)),
        ("a0 >= T: per-step from step 1, s* 3", T, lambda q: T if q < 3 else F(9, 10), 60,
         ([(1, "fine"), (2, "fine"), (3, "fine"), (3, "other")], "REACHED", "REACHED", None, 3, 3, 0)),
        ("COARSE_JUMP at 6 (a = 4/5 exactly at a coarse check)", F(1, 10), lambda q: STOP, 160,
         ([(6, "coarse")], "COARSE_JUMP", "NOT_REACHED", "COARSE_JUMP", None, 6, None)),
        ("NEVER after a switch at 6 (S_max 9)", F(1, 10), lambda q: F(1, 2), 9,
         ([(6, "coarse"), (7, "fine"), (8, "fine"), (9, "fine")], "NEVER", "NOT_REACHED", "NEVER", None, 9, 6)),
        ("NEVER in the coarse zone (S_max 20; a just below T)", F(1, 10), lambda q: T - F(1, 240), 20,
         ([(6, "coarse"), (12, "coarse"), (18, "coarse")], "NEVER", "NOT_REACHED", "NEVER", None, 20, None)),
        ("a0 >= 4/5: 0 steps", STOP, lambda q: STOP, 60, ([], "REACHED", "REACHED", None, 0, 0, None)),
    ]
    bad = 0
    for name, a0, fn, smax, exp in cases:
        r = replay(a0, lambda q, k: fn(q), smax, T)
        got = (r["events"], r["outcome"], r["status"], r["reason"], r["s_star"], r["stop_step"], r["switch_step"])
        ok = got == exp
        bad += 0 if ok else 1
        print("  %-70s %s ; events %s" % (name, "ok" if ok else "WRONG %r" % (got,), r["events"][:6]))
    for scores, ai, exp in (([1.0, 0.5, 0.2, 0.1], 0, (True, 0, 1)), ([1.0, 1.0, 0.2, 0.1], 0, (False, 0, 1)),
                            ([1.0, 1.0, 0.2, 0.1], 1, (False, 0, 1)), ([0.1, 0.5, 0.9, 0.2], 0, (False, 2, 4))):
        j = judge(scores, ai)
        got = (j["correct"], j["prediction"], j["K"])
        ok = got == exp
        bad += 0 if ok else 1
        print("  judge(%s, answer %d) = correct %s, prediction %d, rank %d: %s" % (scores, ai, got[0], got[1], got[2],
                                                                                  "ok" if ok else "WRONG"))
    print("SELF-TEST: %s (%d wrong)" % ("PASS" if bad == 0 else "FAIL", bad))


if __name__ == "__main__":
    _selftest()
