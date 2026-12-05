"""Learning-quantity checks and iso-acquisition points of METRIX E1-V1B.

v1b protocol 6.3 (two-stage checks: coarse every 15 steps until the first a_q >= 0.50 at q0, then fine every 3 steps
whatever a_q does later; stop after the first check with a_q >= 0.80, otherwise after the check at S_max = 240;
one checkpoint and one full DEV evaluation at every s_t, one for every t first crossed at the same check), 6.4 (s_t =
the smallest check step with a_q >= t; NEVER; OVERSHOOT when a_{s_t} - t > 0.05; REACHED otherwise; a method is
comparable at t only if its 3 seeds are REACHED; NOT_RUN seeds and EXCLUDED; no interpolation; exact rationals,
rule 9), 6.5 (Acq_TEST = mean over the seeds of Acc(X_s@s_t, TEST-QA, learned); MATCH_FAILED when it differs from
F's by more than 0.05), 6.8 (the selection freeze record: per (method, seed, t) status, reason, s_t, a_{s_t},
state_sha256; NOT_RUN with the trigger; the TEST list of the comparable (method, t), deduplicated), 6.9 (the L
selection rule) and section 10 c (method early end), d (ST21), e (ST22). Values come from contract.Iso
(TARGET_SPACE.json iso, acquisition_check).

Every decision reads only the check values a_q (DEV-QA learned), never a damage value (v1b 6.4 rule 7, section 10 b).
Every comparison is exact (fractions.Fraction); a float is refused.

Copied from metrix/e1-v1/src/metrix_e1v1/iso.py (commit a8de7a43; SUBMISSION_NOTE.md) and rewritten: the v1 dose
brackets and the interpolation weight w are replaced by the v1b check schedule and s_t; match_status and
comparison_status are kept.
"""
from fractions import Fraction

REACHED = "REACHED"
NOT_REACHED = "NOT_REACHED"
NOT_RUN = "NOT_RUN"
EXCLUDED = "EXCLUDED"
NEVER = "NEVER"
OVERSHOOT = "OVERSHOOT"
COMPARABLE = "COMPARABLE"
MATCHED = "MATCHED"
MATCH_FAILED = "MATCH_FAILED"


def t_label(t):
    """'0.70' / '0.80': the decimal string of a target with two places (TARGET_SPACE.json iso.targets)."""
    t = Fraction(t)
    s = "%.2f" % float(t)
    if Fraction(s) != t:
        raise ValueError("target %s has no two-place decimal label" % t)
    return s


def exact(v):
    """A value of a decision: int or Fraction (protocol 6.4 rule 9); a float or a string is refused."""
    if type(v) is bool or not isinstance(v, (int, Fraction)):
        raise TypeError("%r is not exact (protocol 6.4 rule 9: fractions.Fraction)" % (v,))
    return Fraction(v)


# ------------------------------------------------------------------------------------------ check schedule (6.3)

class CheckSchedule:
    """Protocol 6.3: which steps are check steps, decided step by step from the check values so far.

    two-stage: coarse checks at multiples of `coarse` until the first check with a_q >= switch (its step is q0); fine
    checks at q0 + fine, q0 + 2 fine, ... afterwards, even if a_q falls below switch again. `fixed`: the GPU trial's
    check steps (protocol 10 step T)."""

    def __init__(self, iso, fixed=None):
        self.iso = iso
        self.fixed = tuple(fixed) if fixed is not None else None
        self.q0 = None
        self.checks = []                    # [(q, a_q)] in order

    def is_check(self, q):
        if self.fixed is not None:
            return q in self.fixed
        if q < 1 or q > self.iso.s_max:
            return False
        if self.q0 is None:
            return q % self.iso.coarse == 0
        return q > self.q0 and (q - self.q0) % self.iso.fine == 0

    def record(self, q, a):
        """Register the check value a_q of check step q; returns the targets first crossed at this check."""
        a = exact(a)
        if not self.is_check(q):
            raise ValueError("step %d is not a check step" % q)
        if self.checks and q <= self.checks[-1][0]:
            raise ValueError("check steps out of order")
        if self.stopped:
            raise ValueError("a check after the stop")
        crossed = [t for t in self.iso.targets if a >= t and all(b < t for _, b in self.checks)]
        self.checks.append((q, a))
        if self.fixed is None and self.q0 is None and a >= self.iso.switch:
            self.q0 = q
        return crossed

    @property
    def stopped(self):
        """Protocol 6.3: stop after the first check with a_q >= 0.80, otherwise after the check at S_max (two-stage);
        the trial runs its fixed steps."""
        if not self.checks:
            return False
        q, a = self.checks[-1]
        if self.fixed is not None:
            return q == self.fixed[-1]
        return a >= self.iso.stop_level or q >= self.iso.s_max


def replay(checks, iso):
    """Validate a recorded check sequence [(q, a_q)] against protocol 6.3: the steps are exactly those the schedule
    gives for these values, nothing follows the stop, and the run stopped (a_q >= 0.80 or the check at S_max).
    Returns {"q0", "stop_step", "stop_reason"}; raises ValueError otherwise."""
    sch = CheckSchedule(iso)
    prev = 0
    for q, a in checks:
        if sch.stopped:
            raise ValueError("check at step %d after the stop" % q)
        nxt = next((x for x in range(prev + 1, iso.s_max + 1) if sch.is_check(x)), None)
        if nxt != q:
            raise ValueError("check at step %d, the schedule's next check is %r" % (q, nxt))
        sch.record(q, a)
        prev = q
    if not sch.stopped:
        raise ValueError("the checks end at step %r without the stop of protocol 6.3" % (prev or None))
    q, a = sch.checks[-1]
    return {"q0": sch.q0, "stop_step": q, "stop_reason": "a_q >= %s" % t_label(iso.stop_level)
            if a >= iso.stop_level else "S_max"}


def check_steps_upper_bound(iso):
    """1 + (S_max - coarse) / fine (protocol 6.3; TARGET_SPACE.json counts.checks_per_run_upper_bound)."""
    return 1 + (iso.s_max - iso.coarse) // iso.fine


# ------------------------------------------------------------------------------------------ s_t and status (6.4)

def seed_status(checks, t, iso):
    """Rules 1-4 for one seed and one t from its checks [(q, a_q)] (exact): {"status": REACHED / NOT_REACHED,
    "reason": None / NEVER / OVERSHOOT, "s_t", "a_s_t"}. s_t and a_s_t are given for REACHED and OVERSHOOT."""
    t = Fraction(t)
    for q, a in checks:
        a = exact(a)
        if a >= t:
            if a - t > iso.tau_os:
                return {"status": NOT_REACHED, "reason": OVERSHOOT, "s_t": q, "a_s_t": a}
            return {"status": REACHED, "reason": None, "s_t": q, "a_s_t": a}
    return {"status": NOT_REACHED, "reason": NEVER, "s_t": None, "a_s_t": None}


def excluded_status():
    return {"status": NOT_REACHED, "reason": EXCLUDED, "s_t": None, "a_s_t": None}


def not_run_status(trigger_method, trigger_seed, trigger_reason, stop=None):
    """Protocol 6.8 item 2: a NOT_RUN seed with the trigger (method, seed and its reason at t = 0.80; ST21: the stop
    code)."""
    return {"status": NOT_RUN, "reason": {"trigger_method": trigger_method, "trigger_seed": trigger_seed,
                                          "trigger_reason_at_0.80": trigger_reason, "stop": stop},
            "s_t": None, "a_s_t": None}


def method_status(per_seed, seeds):
    """Rule 5: comparable at t only if every one of the seeds is REACHED (NOT_RUN and EXCLUDED count as not
    REACHED; a missing seed is not REACHED)."""
    ok = bool(seeds) and all(per_seed.get(s, {}).get("status") == REACHED for s in seeds)
    return COMPARABLE if ok else NOT_REACHED


def method_points(checks_by_seed, iso, seeds, not_run=None, excluded=False):
    """The iso points of one method: {t label: {"seeds": {seed: status}, "status": COMPARABLE / NOT_REACHED}}.
    `checks_by_seed`: {seed: [(q, a_q)]} of the seeds that ran; `not_run`: {seed: not_run_status(...)} (section 10 c,
    ST21); `excluded`: L EXCLUDED (protocol 6.9: NOT_REACHED with reason EXCLUDED for every seed and t)."""
    not_run = not_run or {}
    if set(checks_by_seed) & set(not_run):
        raise ValueError("a seed both ran and is NOT_RUN")
    if excluded and (checks_by_seed or not_run):
        raise ValueError("an EXCLUDED method has no runs")
    out = {}
    for t in iso.targets:
        per = {}
        for s in seeds:
            if excluded:
                per[s] = excluded_status()
            elif s in not_run:
                per[s] = dict(not_run[s])
            elif s in checks_by_seed:
                per[s] = seed_status(checks_by_seed[s], t, iso)
            else:
                raise ValueError("seed %d of the method neither ran nor is NOT_RUN" % s)
        out[t_label(t)] = {"seeds": per, "status": method_status(per, seeds)}
    return out


def ends_method(checks, iso):
    """Section 10 c: a main seed NOT_REACHED at t = 0.80 (NEVER or OVERSHOOT) ends its method early. Returns the
    reason or None."""
    st = seed_status(checks, iso.stop_level, iso)
    return st["reason"] if st["status"] == NOT_REACHED else None


def comparison_status(status_x, status_f):
    """Section 9.3: a comparison where one side is NOT_REACHED is NOT_REACHED."""
    return COMPARABLE if status_x == COMPARABLE and status_f == COMPARABLE else NOT_REACHED


# ------------------------------------------------------------------------------------------- L selection (6.9)

def l_selection(candidates, iso):
    """Protocol 6.9: `candidates` {learning rate: [(q, a_q)]} -> {"statuses": {lr: status at 0.80}, "R": [...],
    "selected": lr or None, "excluded": bool}. |R| = 2 -> the larger learning rate; |R| = 1 -> it; empty -> EXCLUDED."""
    statuses = {lr: seed_status(c, iso.stop_level, iso) for lr, c in candidates.items()}
    r = sorted(lr for lr, st in statuses.items() if st["status"] == REACHED)
    sel = max(r) if r else None
    return {"statuses": statuses, "R": r, "selected": sel, "excluded": sel is None}


# ------------------------------------------------------------------------------------------- TEST (6.5, 6.8)

def acq_test(test_accs):
    """Protocol 6.5: Acq_TEST(X, t) = mean over the seeds of Acc(X_s@s_t, TEST-QA, learned) (exact)."""
    vals = [exact(v) for v in test_accs]
    if not vals:
        raise ValueError("no TEST accuracy")
    return sum(vals, Fraction(0)) / len(vals)


def match_status(acq_x, acq_f, tau_test):
    """Protocol 6.5: |Acq_TEST(X, t) - Acq_TEST(F, t)| > tau_TEST -> MATCH_FAILED (exact; a float is refused)."""
    x, f, tau = exact(acq_x), exact(acq_f), exact(tau_test)
    return MATCH_FAILED if abs(x - f) > tau else MATCHED


def test_list(points, checkpoints, run_name, order):
    """Protocol 6.8 item 4: the s_t checkpoints of the 3 seeds of every comparable (method, t), deduplicated.
    `checkpoints`: {(method, seed, s_t): state_sha256}; returns [{run, method, seed, s_t, targets, state_sha256}] in
    method (`order`) / seed / s_t order; one entry per checkpoint with the t it serves."""
    want = {}
    for m in order:
        for tl, x in points.get(m, {}).items():
            if x["status"] != COMPARABLE:
                continue
            for s, st in x["seeds"].items():
                key = (m, s, st["s_t"])
                if key not in checkpoints:
                    raise ValueError("%s seed %d s_t %r has no saved checkpoint (protocol 6.7)" % key)
                want.setdefault(key, []).append(tl)
    rank = {m: i for i, m in enumerate(order)}
    return [{"run": run_name(m, s), "method": m, "seed": s, "s_t": q, "targets": sorted(tls),
             "state_sha256": checkpoints[(m, s, q)]}
            for (m, s, q), tls in sorted(want.items(), key=lambda kv: (rank[kv[0][0]],) + kv[0][1:])]


def jsonable_status(st):
    """A seed status with the exact values as strings (records)."""
    out = dict(st)
    if out.get("a_s_t") is not None:
        out["a_s_t"] = str(out["a_s_t"])
    return out
