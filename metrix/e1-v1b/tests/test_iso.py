"""The decisions of v1b protocol 6.3, 6.4, 6.5, 6.8, 6.9 (iso.py), exact arithmetic (6.4 rule 9: fractions.Fraction;
a float is refused), no interpolation.

Implementation Task Order V1.0 (E1-V1B) section 1.2 (b), (c), (d): the two-stage check schedule (coarse every 15 steps
until the first a_q >= 0.50 at q0, fine every 3 afterwards, also below 0.50 again; the check at S_max = 240; at most 76
checks), the stop (a_q >= 0.80 or the check at S_max), s_t and the overshoot tolerance (a_{s_t} - t > 0.05 ->
OVERSHOOT; exactly 0.05 is allowed), NEVER, the method status (comparable only if all 3 seeds are REACHED; NOT_RUN and
EXCLUDED are not REACHED), the method's early end, the L selection rule, the TEST matching (|Acq_TEST(X) - Acq_TEST(F)|
> 0.05 -> MATCH_FAILED) and the TEST checkpoint list (one entry per checkpoint).

Copied from metrix/e1-v1/tests/test_iso.py (commit a8de7a43) and rewritten for v1b (v1's dose points, brackets and
interpolation weights are gone).
"""
from fractions import Fraction as Fr

import pytest

from metrix_e1v1b import iso as ISO

T7, T8 = Fr("0.70"), Fr("0.80")
STEP = Fr(1, 480)                     # a_q is a multiple of 1/480 (TARGET_SPACE.json iso.acquisition)


def test_targets_and_tolerances_are_exact(contract):
    i = contract.iso
    assert i.targets == (T7, T8) and i.stop_level == T8
    assert (i.tau_os, i.tau_test, i.switch) == (Fr("0.05"), Fr("0.05"), Fr("0.50"))
    assert all(type(x) is Fr for x in i.targets + (i.tau_os, i.tau_test, i.switch))
    assert ISO.t_label(T7) == "0.70" and ISO.t_label(T8) == "0.80"
    for bad in (0.7, "0.70", True, None):
        with pytest.raises(TypeError):
            ISO.exact(bad)


# ------------------------------------------------------------------------------------------ check schedule (6.3)

def run_schedule(iso, values):
    """Drive a CheckSchedule step by step with values(q) -> a_q; returns the schedule after its stop."""
    sch = ISO.CheckSchedule(iso)
    for q in range(1, iso.s_max + 1):
        if sch.is_check(q):
            sch.record(q, values(q))
            if sch.stopped:
                break
    return sch


def test_coarse_until_the_switch_then_fine(contract):
    iso = contract.iso
    sch = run_schedule(iso, lambda q: Fr("0.49") if q < 45 else (Fr("0.50") if q == 45 else Fr("0.60")))
    steps = [q for q, _ in sch.checks]
    assert steps[:3] == [15, 30, 45] and sch.q0 == 45                       # exactly 0.50 switches
    assert steps[3:] == list(range(48, 241, 3)) and steps[-1] == 240        # fine up to and including S_max
    assert sch.stopped and ISO.replay(sch.checks, iso) == {"q0": 45, "stop_step": 240, "stop_reason": "S_max"}


def test_never_the_switch_coarse_to_s_max(contract):
    sch = run_schedule(contract.iso, lambda q: Fr("0.10"))
    assert [q for q, _ in sch.checks] == list(range(15, 241, 15)) and sch.q0 is None and sch.stopped


def test_fine_checks_continue_below_the_switch(contract):
    iso = contract.iso
    sch = run_schedule(iso, lambda q: Fr("0.55") if q == 15 else Fr("0.20"))
    assert sch.q0 == 15 and [q for q, _ in sch.checks] == [15] + list(range(18, 241, 3))


def test_at_most_76_checks_per_run(contract, fz):
    iso = contract.iso
    sch = run_schedule(iso, lambda q: Fr("0.60"))
    assert len(sch.checks) == 76 == ISO.check_steps_upper_bound(iso) == iso.max_checks
    assert fz.target_space["counts"]["checks_per_run_upper_bound"] == 76


def test_stop_at_the_first_check_with_080(contract):
    iso = contract.iso
    sch = run_schedule(iso, lambda q: {15: Fr("0.3"), 30: Fr("0.6"), 33: Fr("0.79")}.get(q, T8))
    assert [q for q, _ in sch.checks] == [15, 30, 33, 36] and sch.stopped
    assert ISO.replay(sch.checks, iso)["stop_reason"] == "a_q >= 0.80"
    with pytest.raises(ValueError, match="after the stop"):
        sch.record(39, Fr(0))


def test_schedule_refuses_wrong_steps_and_floats(contract):
    sch = ISO.CheckSchedule(contract.iso)
    with pytest.raises(ValueError, match="not a check step"):
        sch.record(10, Fr(0))
    with pytest.raises(TypeError):
        sch.record(15, 0.6)
    sch.record(15, Fr("0.6"))
    assert sch.q0 == 15 and not sch.is_check(31) and not sch.is_check(20) and sch.is_check(18) and sch.is_check(30)
    with pytest.raises(ValueError):
        sch.record(15, Fr("0.6"))
    assert not ISO.CheckSchedule(contract.iso).is_check(255) and not ISO.CheckSchedule(contract.iso).is_check(0)


def test_trial_schedule_is_fixed(contract):
    sch = ISO.CheckSchedule(contract.iso, fixed=contract.gpu_trial.check_steps)
    assert [q for q in range(1, 13) if sch.is_check(q)] == [3, 6, 9, 12]
    for q in (3, 6, 9):
        sch.record(q, Fr("0.95"))
        assert not sch.stopped                                   # a_q >= 0.80 does not stop the trial
    sch.record(12, Fr(0))
    assert sch.stopped and sch.q0 is None


@pytest.mark.parametrize("checks, why", [
    ([(15, Fr("0.1")), (30, Fr("0.1"))], "without the stop"),
    ([(15, Fr("0.6")), (21, Fr("0.9"))], "next check is 18"),
    ([(15, Fr("0.9")), (18, Fr("0.9"))], "after the stop"),
    ([(30, Fr("0.9"))], "next check is 15"),
])
def test_replay_refuses_a_sequence_the_schedule_cannot_give(contract, checks, why):
    with pytest.raises(ValueError, match=why):
        ISO.replay(checks, contract.iso)


# ------------------------------------------------------------------------------------------ s_t and status (6.4)

def test_exactly_t_is_reached(contract):
    st = ISO.seed_status([(15, Fr("0.40")), (30, T7)], T7, contract.iso)
    assert st == {"status": ISO.REACHED, "reason": None, "s_t": 30, "a_s_t": T7}


def test_overshoot_tolerance_exactly_005_is_allowed_one_step_more_is_not(contract):
    iso = contract.iso
    ok = ISO.seed_status([(15, T8 + Fr("0.05"))], T8, iso)
    assert (ok["status"], ok["s_t"]) == (ISO.REACHED, 15)
    bad = ISO.seed_status([(15, T8 + Fr("0.05") + STEP)], T8, iso)
    assert (bad["status"], bad["reason"], bad["s_t"], bad["a_s_t"]) == (ISO.NOT_REACHED, ISO.OVERSHOOT, 15,
                                                                        T8 + Fr("0.05") + STEP)
    # one check crossing both: always OVERSHOOT at 0.70 (a_q >= 0.80, so a_q - 0.70 >= 0.10 > 0.05); REACHED at 0.80
    # when a_q - 0.80 <= 0.05
    both = [(15, Fr("0.4")), (30, Fr("0.84"))]
    assert ISO.seed_status(both, T7, iso)["reason"] == ISO.OVERSHOOT
    assert ISO.seed_status(both, T8, iso)["status"] == ISO.REACHED


def test_never(contract):
    st = ISO.seed_status([(15, Fr("0.6"))] + [(q, T8 - STEP) for q in range(18, 241, 3)], T8, contract.iso)
    assert st == {"status": ISO.NOT_REACHED, "reason": ISO.NEVER, "s_t": None, "a_s_t": None}


def test_the_first_crossing_decides(contract):
    """Non-monotone: the smallest check step with a_q >= t is s_t even if later checks are lower or overshoot."""
    st = ISO.seed_status([(15, Fr("0.72")), (18, Fr("0.6")), (21, Fr("0.9"))], T7, contract.iso)
    assert (st["status"], st["s_t"]) == (ISO.REACHED, 15)


def _points(contract, per_seed, **kw):
    return ISO.method_points(per_seed, contract.iso, contract.training_seeds, **kw)


def test_method_comparable_only_if_all_three_seeds_reached(contract):
    good = {s: [(15, Fr("0.6")), (18, Fr("0.72")), (21, Fr("0.8"))] for s in (101, 202, 303)}
    pts = _points(contract, good)
    assert pts["0.70"]["status"] == pts["0.80"]["status"] == ISO.COMPARABLE
    bad = {**good, 303: [(15, Fr("0.6")), (18, Fr("0.9"))]}                  # seed 303 OVERSHOOT at 0.70 and 0.80
    pts = _points(contract, bad)
    assert pts["0.70"]["status"] == pts["0.80"]["status"] == ISO.NOT_REACHED
    assert pts["0.80"]["seeds"][303]["reason"] == ISO.OVERSHOOT


def test_not_run_and_excluded(contract):
    """The early end (revision 2 item 1): seeds NOT_RUN make the method NOT_REACHED at every t; comparable at 0.70 only
    if the last seed triggered the early end and all three seeds are REACHED at 0.70."""
    ran = {101: [(15, Fr("0.6")), (18, Fr("0.72")), (21, Fr("0.8"))],
           202: [(15, Fr("0.6")), (18, Fr("0.72")), (21, Fr("0.8"))],
           303: [(15, Fr("0.6")), (18, Fr("0.72"))] + [(q, Fr("0.75")) for q in range(21, 241, 3)]}
    pts = _points(contract, ran)
    assert ISO.ends_method(ran[303], contract.iso) == ISO.NEVER
    assert (pts["0.70"]["status"], pts["0.80"]["status"]) == (ISO.COMPARABLE, ISO.NOT_REACHED)
    nr = ISO.not_run_status("A", 101, ISO.NEVER)
    pts = _points(contract, {101: ran[303]}, not_run={202: nr, 303: nr})
    assert pts["0.70"]["status"] == pts["0.80"]["status"] == ISO.NOT_REACHED
    assert pts["0.70"]["seeds"][202]["status"] == ISO.NOT_RUN
    assert pts["0.70"]["seeds"][202]["reason"]["trigger_seed"] == 101
    ex = _points(contract, {}, excluded=True)
    assert all(x["status"] == ISO.NOT_REACHED and all(s["reason"] == ISO.EXCLUDED for s in x["seeds"].values())
               for x in ex.values())
    with pytest.raises(ValueError, match="both ran and is NOT_RUN"):
        _points(contract, {101: ran[101]}, not_run={101: nr, 202: nr, 303: nr})
    with pytest.raises(ValueError, match="EXCLUDED method has no runs"):
        _points(contract, {101: ran[101]}, excluded=True)
    with pytest.raises(ValueError, match="neither ran nor is NOT_RUN"):
        _points(contract, {101: ran[101]})


def test_ends_method(contract):
    iso = contract.iso
    assert ISO.ends_method([(15, Fr("0.6")), (18, Fr("0.8"))], iso) is None
    assert ISO.ends_method([(15, Fr("0.6")), (18, Fr("0.86"))], iso) == ISO.OVERSHOOT
    assert ISO.ends_method([(q, Fr("0.6")) for q in [15] + list(range(18, 241, 3))], iso) == ISO.NEVER


def test_comparison_status():
    assert ISO.comparison_status(ISO.COMPARABLE, ISO.COMPARABLE) == ISO.COMPARABLE
    assert ISO.comparison_status(ISO.NOT_REACHED, ISO.COMPARABLE) == ISO.NOT_REACHED
    assert ISO.comparison_status(ISO.COMPARABLE, ISO.NOT_REACHED) == ISO.NOT_REACHED


# ------------------------------------------------------------------------------------------- L selection (6.9)

REACH = [(15, Fr("0.6")), (18, Fr("0.81"))]
OVER = [(15, Fr("0.6")), (18, Fr("0.86"))]
NEVER = [(15, Fr("0.6"))] + [(q, Fr("0.7")) for q in range(18, 241, 3)]


@pytest.mark.parametrize("c1, c3, selected", [
    (REACH, REACH, 3e-4), (REACH, NEVER, 1e-4), (NEVER, REACH, 3e-4), (REACH, OVER, 1e-4), (OVER, NEVER, None),
    (NEVER, NEVER, None)])
def test_l_selection_rule(contract, c1, c3, selected):
    out = ISO.l_selection({1e-4: c1, 3e-4: c3}, contract.iso)
    assert out["selected"] == selected and out["excluded"] == (selected is None)
    assert out["R"] == sorted(lr for lr, c in ((1e-4, c1), (3e-4, c3)) if c is REACH)


# ------------------------------------------------------------------------------------------- TEST (6.5, 6.8)

def test_match_status_and_acq_test(contract):
    tau = contract.iso.tau_test
    assert ISO.acq_test([Fr("0.80"), Fr("0.82"), Fr("0.78")]) == Fr("0.80")
    assert ISO.match_status(Fr("0.85"), Fr("0.80"), tau) == ISO.MATCHED                     # exactly 0.05
    assert ISO.match_status(Fr("0.85") + STEP, Fr("0.80"), tau) == ISO.MATCH_FAILED
    assert ISO.match_status(Fr("0.75") - STEP, Fr("0.80"), tau) == ISO.MATCH_FAILED
    with pytest.raises(TypeError):
        ISO.match_status(0.85, Fr("0.80"), tau)
    with pytest.raises(TypeError):
        ISO.acq_test([0.8])
    with pytest.raises(ValueError):
        ISO.acq_test([])


def test_test_list_one_entry_per_checkpoint(contract):
    """6.8 item 4: the s_t checkpoints of every comparable (method, t), in method / seed / s_t order; a method not
    comparable at t lists nothing for t. A check that crosses 0.70 and 0.80 at once overshoots 0.70 (a_q - 0.70 >=
    0.10), so its checkpoint serves 0.80 only."""
    seeds = contract.training_seeds
    f = {s: [(15, Fr("0.6")), (18, Fr("0.82"))] for s in seeds}                  # one check crosses both
    a = {s: [(15, Fr("0.72")), (18, Fr("0.80"))] for s in seeds}
    a[303] = [(15, Fr("0.72")), (18, Fr("0.79"))] + [(q, Fr("0.79")) for q in range(21, 241, 3)]    # NEVER at 0.80
    points = {"F": _points(contract, f), "A": _points(contract, a)}
    assert (points["F"]["0.70"]["status"], points["F"]["0.80"]["status"]) == (ISO.NOT_REACHED, ISO.COMPARABLE)
    assert (points["A"]["0.70"]["status"], points["A"]["0.80"]["status"]) == (ISO.COMPARABLE, ISO.NOT_REACHED)
    ck = {("F", s, 18): "%064x" % s for s in seeds}
    ck.update({("A", s, 15): "%064x" % (s + 1) for s in seeds})
    ck.update({("A", s, 18): "%064x" % (s + 2) for s in (101, 202)})
    name = lambda m, s: "%s-seed%d" % (m, s)                                     # noqa: E731
    lst = ISO.test_list(points, ck, name, ("F", "A", "L"))
    assert [(x["method"], x["seed"], x["s_t"], x["targets"]) for x in lst] == \
        [("F", s, 18, ["0.80"]) for s in seeds] + [("A", s, 15, ["0.70"]) for s in seeds]
    assert lst[0]["run"] == "F-seed101" and lst[0]["state_sha256"] == "%064x" % 101
    # the list's mechanics: a (method, seed, s_t) named by two t is listed once with both
    two = {"F": {tl: {"status": ISO.COMPARABLE, "seeds": {101: {"s_t": 18}}} for tl in ("0.70", "0.80")}}
    assert [x["targets"] for x in ISO.test_list(two, ck, name, ("F",))] == [["0.70", "0.80"]]
    del ck[("A", 202, 15)]
    with pytest.raises(ValueError, match="no saved checkpoint"):
        ISO.test_list(points, ck, name, ("F", "A", "L"))
