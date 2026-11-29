"""iso-acquisition points of METRIX E1-V1.

Protocol v1 section 6.4 (bracket j*, tau_DEV, exact rational arithmetic 2a, interpolation weight w, NOT_REACHED, the
method rule "all 3 seeds"), 6.5 (TEST matching with the DEV w; MATCH_FAILED), 6.7 (checkpoint saving decided in place
from the DEV acquisitions), 6.8 (the selection freeze record: j*, passes, a_{j*-1}, a_{j*}, w, the two checkpoint
hashes or NOT_REACHED with its reason; per (method, t) status; the deduplicated TEST checkpoint list). Values come from
contract.Dose (DOSE_SPACE.json iso, checkpoint_retention; protocol 6.4 2a).

Indices: the dose points of a curve are j = 1..10 (protocol notation); in code a list a[0..9] with a[j-1] = a_j.
Everything in the decisions (bracket, tau, w, 6.7, Acq_TEST, tau_TEST) is exact (fractions.Fraction); per-unit
floats are combined with float weights (interpolate).

New module.
"""
from fractions import Fraction

BRACKETED = "BRACKETED"
NOT_REACHED = "NOT_REACHED"
COMPARABLE = "COMPARABLE"
MATCHED = "MATCHED"
MATCH_FAILED = "MATCH_FAILED"


def _exact(values):
    out = [Fraction(v) for v in values]
    for v, x in zip(values, out):
        if not isinstance(v, (int, Fraction)):
            raise TypeError("acquisition %r is not exact (protocol 6.4 2a: fractions.Fraction)" % (v,))
    return out


def crossed_at(a, t):
    """Protocol 6.4 rule 1: the smallest j >= 2 (1-based) with a_{j-1} < t <= a_j, or None."""
    for j in range(2, len(a) + 1):
        if a[j - 2] < t <= a[j - 1]:
            return j
    return None


def bracket(acqs, t, tau_dev):
    """Rules 1-3 of protocol 6.4 for one seed and one t. `acqs`: the exact DEV acquisitions of the dose points in
    order. Returns {status, t, j_star, lo, hi (1-based dose-point indices), a_lo, a_hi, w (exact, as str and
    Fraction), reason}."""
    a = _exact(acqs)
    t, tau = Fraction(t), Fraction(tau_dev)
    j = crossed_at(a, t)
    if j is None:
        why = "first dose point already >= t" if a and a[0] >= t else "never crossed t from below"
        return {"status": NOT_REACHED, "t": t, "j_star": None, "reason": why}
    lo, hi = a[j - 2], a[j - 1]
    if t - lo > tau or hi - t > tau:
        return {"status": NOT_REACHED, "t": t, "j_star": j, "lo": j - 1, "hi": j, "a_lo": lo, "a_hi": hi,
                "reason": "tau_DEV: t - a_lo = %s, a_hi - t = %s, tau %s" % (t - lo, hi - t, tau)}
    w = (t - lo) / (hi - lo)
    if not 0 < w <= 1:
        raise AssertionError("w = %s outside (0, 1]" % w)
    if (1 - w) * lo + w * hi != t:
        raise AssertionError("the interpolated DEV acquisition is not t")
    return {"status": BRACKETED, "t": t, "j_star": j, "lo": j - 1, "hi": j, "a_lo": lo, "a_hi": hi, "w": w,
            "reason": None}


def should_save(acqs, j, targets, tau_dev):
    """Protocol 6.7 at dose point j (1-based), after its DEV evaluation, with acqs = a_1..a_j: save iff some t is not
    yet crossed before j (no i < j with a_{i-1} < t <= a_i) and |a_j - t| <= tau_DEV. Returns the targets that ask
    for the save (empty: no save)."""
    a = _exact(acqs[:j])
    if len(a) != j:
        raise ValueError("should_save needs a_1..a_j")
    out = []
    for t in targets:
        t = Fraction(t)
        c = crossed_at(a[:j - 1], t)
        if c is None and abs(a[j - 1] - t) <= Fraction(tau_dev):
            out.append(t)
    return out


def interpolate(v_lo, v_hi, w):
    """Protocol 6.4 rule 3 for per-unit floats (window d, item e): (1 - w) v_lo + w v_hi with the weights converted
    to IEEE doubles, float(1 - w) and float(w) (protocol 6.4 2a; interpretation V1-I9)."""
    w = Fraction(w)
    a, b = float(1 - w), float(w)
    if len(v_lo) != len(v_hi):
        raise ValueError("per-unit lists of different length")
    return [a * x + b * y for x, y in zip(v_lo, v_hi)]


def interpolate_exact(s_lo, s_hi, w):
    """Rule 3 for exact per-fact scores: {f: (1 - w) S_lo(f) + w S_hi(f)} as fractions."""
    w = Fraction(w)
    if set(s_lo) != set(s_hi):
        raise ValueError("fact scores of different facts")
    return {f: (1 - w) * Fraction(s_lo[f]) + w * Fraction(s_hi[f]) for f in s_lo}


def method_status(per_seed):
    """Rule 4: a method is comparable at t only if every seed is BRACKETED."""
    return COMPARABLE if per_seed and all(b["status"] == BRACKETED for b in per_seed.values()) else NOT_REACHED


def iso_points(curves, dose, tau_dev=None):
    """All brackets. `curves`: {method: {seed: [a_1..a_10] exact}}. Returns {method: {t_label: {"seeds": {seed:
    bracket}, "status": COMPARABLE / NOT_REACHED}}}."""
    from .stats import t_label
    tau = dose.tau_dev if tau_dev is None else tau_dev
    out = {}
    for m, seeds in curves.items():
        out[m] = {}
        for t in dose.targets:
            b = {s: bracket(a, t, tau) for s, a in seeds.items()}
            out[m][t_label(t)] = {"seeds": b, "status": method_status(b)}
    return out


def acq_test(test_acc_lo, test_acc_hi, w):
    """Protocol 6.5, one seed: (1 - w_s) Acc(X_s@lo, TEST) + w_s Acc(X_s@hi, TEST), exact (a float is refused,
    protocol 6.4 2a)."""
    lo, hi, w = _exact([test_acc_lo, test_acc_hi, w])
    return (1 - w) * lo + w * hi


def match_status(acq_x, acq_f, tau_test):
    """Protocol 6.5: |Acq_TEST(X, t) - Acq_TEST(F, t)| > tau_TEST -> MATCH_FAILED (exact; a float is refused)."""
    x, f, tau = _exact([acq_x, acq_f, tau_test])
    return MATCH_FAILED if abs(x - f) > tau else MATCHED


def comparison_status(status_x, status_f):
    """Section 9.3: a comparison where one side is NOT_REACHED is NOT_REACHED."""
    return COMPARABLE if status_x == COMPARABLE and status_f == COMPARABLE else NOT_REACHED


# ------------------------------------------------------------------------------------------- 6.8 freeze record

def _jsonable(b, passes, hashes):
    """One (method, seed, t) entry of the selection freeze record. `hashes`: {dose index (1-based): state_sha256}."""
    out = {"status": b["status"], "reason": b["reason"], "j_star": b["j_star"]}
    if b["status"] == BRACKETED:
        for side in ("lo", "hi"):
            j = b[side]
            if j not in hashes:
                raise ValueError("dose point %d of a bracket has no saved checkpoint (protocol 6.7)" % j)
            out[side] = {"dose_index": j, "passes": passes[j - 1], "acq": str(b["a_%s" % side]),
                         "state_sha256": hashes[j]}
        out["w"] = str(b["w"])
        out["w_float"] = float(b["w"])
    elif b.get("lo") is not None:
        out["a_lo"], out["a_hi"] = str(b["a_lo"]), str(b["a_hi"])
    return out


def freeze_content(points, dose, checkpoint_hashes, run_name):
    """The iso part of results/selection_freeze_record.json (protocol 6.8). `points`: iso_points(); `checkpoint_hashes`:
    {(method, seed): {dose index: state_sha256 of the saved checkpoint}}; run_name(method, seed) -> run name. Returns
    {"iso": {method: {t: {"status", "seeds": {seed: entry}}}}, "test_checkpoints": [{run, dose_index, passes,
    state_sha256}] deduplicated, in method / seed / dose order}. Only comparable (method, t) contribute to the TEST
    list (interpretation V1-I17)."""
    iso, want = {}, {}
    for m, by_t in points.items():
        iso[m] = {}
        for t, x in by_t.items():
            seeds = {}
            for s, b in x["seeds"].items():
                e = _jsonable(b, dose.passes, checkpoint_hashes.get((m, s), {}))
                seeds[str(s)] = e
                if x["status"] == COMPARABLE:
                    for side in ("lo", "hi"):
                        want[(m, s, e[side]["dose_index"])] = e[side]["state_sha256"]
            iso[m][t] = {"status": x["status"], "seeds": seeds}
    order = {m: i for i, m in enumerate(points)}
    test = [{"run": run_name(m, s), "method": m, "seed": s, "dose_index": j, "passes": dose.passes[j - 1],
             "state_sha256": h} for (m, s, j), h in sorted(want.items(), key=lambda kv: (order[kv[0][0]],) + kv[0][1:])]
    return {"iso": iso, "test_checkpoints": test}
