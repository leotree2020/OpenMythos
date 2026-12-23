"""Implementation Task Order V1.0 section 6, test 4: iso points (protocol v1 sections 6.4, 6.5, 6.8; iso.py).

Exact-rational boundaries (exactly t, exactly tau_DEV), the first dose point already >= t, never crossed, non-monotone
sequences (the smallest crossing decides), any of the 3 seeds NOT_REACHED -> the method NOT_REACHED, TEST uses the DEV
w, MATCH_FAILED; plus the float weights of the per-unit interpolation and the freeze-record content.
"""
from fractions import Fraction as Fr

import pytest

from metrix_e1v1 import iso as ISO


def a(*xs):
    return [Fr(x) for x in xs]


T7, T8, T9, TAU = Fr("0.70"), Fr("0.80"), Fr("0.90"), Fr("0.10")


def test_targets_and_tolerances_are_exact(contract):
    assert contract.dose.targets == (T7, T8, T9)
    assert contract.dose.tau_dev == TAU and contract.dose.tau_test == Fr("0.05")
    assert all(type(t) is Fr for t in contract.dose.targets)


def test_exactly_t_at_the_upper_end_gives_w_1():
    b = ISO.bracket(a("0.65", "0.70", "0.9"), T7, TAU)
    assert (b["status"], b["j_star"], b["lo"], b["hi"], b["w"]) == (ISO.BRACKETED, 2, 1, 2, Fr(1))


def test_exactly_t_at_the_lower_end_is_not_a_crossing():
    """a_{j-1} < t is strict: a_{j-1} = t does not bracket at j; here the first point is already >= t."""
    b = ISO.bracket(a("0.70", "0.75"), T7, TAU)
    assert b["status"] == ISO.NOT_REACHED and b["reason"] == "first dose point already >= t"
    b = ISO.bracket(a("0.62", "0.70", "0.75"), T7, TAU)         # crossing at j = 2 (0.62 < 0.7 <= 0.7)
    assert (b["status"], b["j_star"], b["w"]) == (ISO.BRACKETED, 2, Fr(1))


def test_exactly_tau_is_allowed_one_step_more_is_not():
    b = ISO.bracket(a("0.60", "0.80"), T7, TAU)                 # t - lo = 0.10, hi - t = 0.10
    assert b["status"] == ISO.BRACKETED and b["w"] == Fr(1, 2)
    b = ISO.bracket([Fr(6, 10) - Fr(1, 240), Fr(8, 10)], T7, TAU)
    assert b["status"] == ISO.NOT_REACHED and b["reason"].startswith("tau_DEV")
    b = ISO.bracket([Fr(6, 10), Fr(8, 10) + Fr(1, 240)], T7, TAU)
    assert b["status"] == ISO.NOT_REACHED


def test_first_point_already_at_or_above_t():
    assert ISO.bracket(a("0.72", "0.9"), T7, TAU)["reason"] == "first dose point already >= t"
    assert ISO.bracket(a("0.95", "0.99"), T9, TAU)["status"] == ISO.NOT_REACHED


def test_never_crossed():
    b = ISO.bracket(a("0.1", "0.3", "0.69"), T7, TAU)
    assert b["status"] == ISO.NOT_REACHED and b["reason"] == "never crossed t from below"


def test_non_monotone_smallest_crossing_decides():
    # first crossing at j = 2 fails tau (0.70 - 0.50 = 0.20); the later crossing at j = 4 is not used
    b = ISO.bracket(a("0.50", "0.95", "0.60", "0.75"), T7, TAU)
    assert b["status"] == ISO.NOT_REACHED and b["j_star"] == 2
    # a dip below t and back: the first crossing is used
    b = ISO.bracket(a("0.65", "0.75", "0.60", "0.72"), T7, TAU)
    assert (b["status"], b["j_star"], b["w"]) == (ISO.BRACKETED, 2, Fr(1, 2))
    # the first point is above t, the curve dips below and crosses from below at j = 3: bracketed there (rule 1)
    b = ISO.bracket(a("0.75", "0.65", "0.78"), T7, TAU)
    assert (b["status"], b["j_star"], b["w"]) == (ISO.BRACKETED, 3, Fr(5, 13))
    # above t throughout: never crossed from below
    assert ISO.bracket(a("0.75", "0.71", "0.78"), T7, TAU)["reason"] == "first dose point already >= t"


def test_w_is_exact_and_dev_interpolation_equals_t():
    b = ISO.bracket([Fr(157, 240), Fr(181, 240)], T7, TAU)
    assert b["w"] == (T7 - Fr(157, 240)) / Fr(24, 240) == Fr(11, 24)
    assert (1 - b["w"]) * b["a_lo"] + b["w"] * b["a_hi"] == T7
    with pytest.raises(TypeError, match="not exact"):
        ISO.bracket([0.6, 0.8], T7, TAU)


def test_any_seed_not_reached_makes_the_method_not_reached(contract):
    curves = {"L": {101: a("0.6", "0.75"), 202: a("0.65", "0.72"), 303: a("0.1", "0.2")},
              "F": {101: a("0.6", "0.75"), 202: a("0.65", "0.72"), 303: a("0.62", "0.71")}}
    import dataclasses
    dose = dataclasses.replace(contract.dose, targets=(T7,))
    pts = ISO.iso_points(curves, dose)
    assert pts["L"]["0.70"]["status"] == ISO.NOT_REACHED and pts["F"]["0.70"]["status"] == ISO.COMPARABLE
    assert pts["L"]["0.70"]["seeds"][101]["status"] == ISO.BRACKETED
    assert ISO.comparison_status(pts["L"]["0.70"]["status"], pts["F"]["0.70"]["status"]) == ISO.NOT_REACHED


def test_test_uses_the_dev_w_and_match_failed():
    b = ISO.bracket(a("0.6", "0.8"), T7, TAU)
    assert ISO.acq_test(Fr("0.5"), Fr("0.9"), b["w"]) == Fr("0.7")          # the DEV w on TEST accuracies
    f = Fr("0.70")
    assert ISO.match_status(f + Fr("0.05"), f, Fr("0.05")) == ISO.MATCHED       # exactly tau_TEST
    assert ISO.match_status(f + Fr("0.05") + Fr(1, 960), f, Fr("0.05")) == ISO.MATCH_FAILED
    assert ISO.match_status(f - Fr("0.06"), f, Fr("0.05")) == ISO.MATCH_FAILED


def test_test_matching_refuses_floats():
    """Protocol 6.4 2a: TEST acquisitions are exact; at |delta| = 0.05 a float would flip the match."""
    assert ISO.match_status(Fr("0.75"), Fr("0.70"), Fr("0.05")) == ISO.MATCHED
    assert Fr(0.75) - Fr(0.7) > Fr("0.05")                                  # why floats are refused
    with pytest.raises(TypeError, match="not exact"):
        ISO.match_status(0.75, Fr("0.70"), Fr("0.05"))
    with pytest.raises(TypeError, match="not exact"):
        ISO.acq_test(0.6, Fr("0.8"), Fr(1, 2))


def test_per_unit_interpolation_uses_float_weights():
    w = Fr(11, 24)
    got = ISO.interpolate([1.0, 2.0], [3.0, -1.0], w)
    assert got == [float(1 - w) * 1.0 + float(w) * 3.0, float(1 - w) * 2.0 + float(w) * -1.0]
    s = ISO.interpolate_exact({"f": Fr(1, 2)}, {"f": Fr(1)}, w)
    assert s == {"f": Fr(35, 48)}                                        # 13/24 * 1/2 + 11/24 * 1, exact


def test_should_save_boundaries():
    d = (T7, T8, T9)
    assert ISO.should_save(a("0.60"), 1, d, TAU) == [T7]                       # |0.60 - 0.70| = 0.10
    assert ISO.should_save(a("0.59"), 1, d, TAU) == []
    assert ISO.should_save(a("0.6", "0.75", "0.95"), 3, d, TAU) == [T9]        # 0.7 and 0.8 crossed before point 3
    assert ISO.should_save(a("0.6", "0.75", "0.85"), 3, d, TAU) == [T8, T9]


def test_freeze_content_lists_each_bracket_checkpoint_once(contract):
    import dataclasses
    dose = dataclasses.replace(contract.dose, targets=(T7, T8), passes=(1, 2, 3))
    curves = {"F": {101: a("0.65", "0.75", "0.85"), 202: a("0.65", "0.75", "0.85"), 303: a("0.65", "0.75", "0.85")},
              "A": {101: a("0.65", "0.75", "0.85"), 202: a("0.1", "0.2", "0.3"), 303: a("0.65", "0.75", "0.85")}}
    pts = ISO.iso_points(curves, dose)
    hashes = {(m, s): {j: "%s%d%d" % (m, s, j) + "0" * 59 for j in (1, 2, 3)} for m in curves for s in curves[m]}
    out = ISO.freeze_content(pts, dose, hashes, lambda m, s: "%s-seed%d" % (m, s))
    assert out["iso"]["A"]["0.70"]["status"] == ISO.NOT_REACHED
    runs = [(x["run"], x["dose_index"]) for x in out["test_checkpoints"]]
    assert runs == [("F-seed%d" % s, j) for s in (101, 202, 303) for j in (1, 2, 3)]      # A not comparable
    e = out["iso"]["F"]["0.80"]["seeds"]["101"]
    assert (e["lo"]["dose_index"], e["hi"]["dose_index"], e["w"]) == (2, 3, "1/2")
    with pytest.raises(ValueError, match="no saved checkpoint"):
        ISO.freeze_content(pts, dose, {}, lambda m, s: "x")
