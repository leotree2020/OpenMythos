"""The new tests of the Owner's implementation task for E2B (original message metrix/e2b/tasks/
E2B_THREE_IN_ONE_OWNER_MESSAGE.md, part C item 4, as the stop-point-1 ruling message, part A items 1 and 6, changes it),
on the production train.CheckSchedule, train.checks_after_step, pipeline.check_groups and evaluate.acquisition_check:

  (1) the three switch cases of E2B protocol 6.2: a coarse check with T <= a < 4/5 (per-step checks from the next
      step, never back, no further coarse check); a_0 >= T (per-step checks from step 1); a_0 >= 4/5 (0 steps: the
      schedule refuses it, pipeline.Run.zero_step takes the stage; tests/test_scenarios.py scenario 7). T exact
      (protocol 17, reading h): 96/240 switches stage 1, 95/240 does not; 48/240 stages 2 and 3
  (2) COARSE_JUMP: a coarse check with a >= 4/5 stops the stage (no per-step check, no other-batch scoring); a
      per-step check with a >= 4/5 is s* (REACHED) followed by the other-batch scoring; NEVER at S_max with no extra
      check. Its three consequences (F stage 1 -> ST23, F-seq -> ST26, another arm -> its early end) are
      tests/test_scenarios.py scenarios 10, 5 and 11
  (3) a per-step check (the target batch's group alone) and the other-batch scoring give, at the same parameters,
      element-wise the same rows and values as that batch's group in a coarse check (ruling part A item 1); the
      groups of each kind (pipeline.check_groups)
  (5) the SB2 replay (ruling part A item 6): the check sequences of metrix/sandbox/sb2/results/sb2_result.json
      (SANDBOX, not evidence; read for the numbers only) through the production schedule with the exact T; the 7 runs
      whose first a >= 0.80 SB2 measured by a per-step check: s* and the stop value equal SB2's; F-seq-707 and
      A-seq-707 (SB2 crossed 0.80 at a coarse check): the coarse check at which each switches, no equality asserted
  (6) the E2 formal F-stage1-202 replay (metrix/e2/results/runs/F-stage1-202.json): the behaviour under E2B

The replays feed the recorded values; a step without a recorded value (SB2 and E2 checked less often than E2B) is
branched over the classes its two recorded neighbours span (below T; T to below 4/5; 4/5 or above), only where the
class decides something (a coarse check: all three; a per-step check: below 4/5 or not). This is the premise of the
numbers in E2B protocol 11.4 and 13 (metrix/e2b/audit/e2b_ruling_numbers_stdout.txt part 4): an unrecorded value lies
between its recorded neighbours' classes. The outputs are printed (pytest -rP shows them).
"""
import copy
import json
from fractions import Fraction

import pytest

from conftest import E2, tiny_model
from metrix_e2b import evaluate as E
from metrix_e2b import mode as M
from metrix_e2b import pipeline as P
from metrix_e2b import train as T
from metrix_e2b.errors import ImplementationFail

REPO = E2.parents[1]
SB2 = REPO / "metrix/sandbox/sb2/results/sb2_result.json"
E2_F202 = REPO / "metrix/e2/results/runs/F-stage1-202.json"
F = Fraction


def sched(contract, number=1, s_max=160, a0=F(64, 240)):
    return T.CheckSchedule(contract.checks, number, s_max, a0)


# ------------------------------------------------------------------------------------------- (1) the switch cases

def test_1a_coarse_check_at_or_above_t_switches_for_good(contract):
    s = sched(contract)
    assert [q for q in range(1, 13) if s.kind(q)] == [6, 12] and s.switch_step is None
    s.record(6, T.COARSE, F(95, 240))                  # below T = 96/240: stays coarse
    assert s.switch_step is None and s.kind(7) is None and s.kind(12) == T.COARSE
    s.record(12, T.COARSE, F(96, 240))                 # T exactly: switches (protocol 17, reading h)
    assert s.switch_step == 12 and not s.stopped
    assert [s.kind(q) for q in (13, 14, 18, 24)] == [T.FINE] * 4
    for q in range(13, 30):
        s.record(q, T.FINE, F(10, 240))                # far below T: never back to coarse checks
        s.after_step(q)
    assert s.switch_step == 12 and s.kind(30) == T.FINE and not s.stopped


def test_1b_start_at_or_above_t_is_per_step_from_step_1(contract):
    for number, a0, switch in ((1, F(96, 240), 0), (1, F(95, 240), None), (2, F(48, 240), 0), (2, F(47, 240), None),
                               (3, F(48, 240), 0), (3, F(191, 240), 0)):
        s = sched(contract, number, 120, a0)
        assert s.switch_step == switch, (number, a0)
        assert s.kind(1) == (T.FINE if switch == 0 else None), (number, a0)
    assert contract.checks.threshold == {1: F(2, 5), 2: F(1, 5), 3: F(1, 5)}
    assert all(type(t) is Fraction for t in contract.checks.threshold.values())


def test_1c_start_at_or_above_080_is_zero_steps(contract):
    for number in (1, 2, 3):
        with pytest.raises(ImplementationFail, match="0 steps"):
            sched(contract, number, 60, F(192, 240))
        sched(contract, number, 60, F(191, 240))
    with pytest.raises(ImplementationFail, match="exact"):
        sched(contract, 1, 60, 0.3)


# ----------------------------------------------------------------------------------------------- (2) the decisions

def test_2a_coarse_jump(contract):
    s = sched(contract)
    s.record(6, T.COARSE, F(95, 240))
    s.record(12, T.COARSE, F(192, 240))                # 4/5 at a coarse check (from below T): COARSE_JUMP
    assert s.stopped and s.outcome == T.COARSE_JUMP and s.s_star is None and s.switch_step is None
    assert s.kind(13) is None
    with pytest.raises(ImplementationFail):
        s.record(18, T.COARSE, F(0))


def test_2b_reached_and_never(contract):
    s = sched(contract, 2, 120, F(40, 240))
    s.record(6, T.COARSE, F(100, 240))
    s.record(7, T.FINE, F(191, 240))
    assert not s.stopped
    s.record(8, T.FINE, F(192, 240))
    assert (s.stopped, s.outcome, s.s_star, s.switch_step) == (True, T.REACHED, 8, 6)
    n = sched(contract, 3, 60, F(100, 240))            # per step from step 1, never 4/5
    for q in range(1, 61):
        assert n.kind(q) == T.FINE
        n.record(q, T.FINE, F(191, 240))
        n.after_step(q)
    assert (n.stopped, n.outcome, n.s_star) == (True, T.NEVER, None) and n.kind(61) is None


def test_2c_checks_after_step_events(contract):
    """train.checks_after_step: REACHED adds the other-batch scoring and the stop; COARSE_JUMP the stop only; NEVER
    neither (no checkpoint)."""
    spec = T.stage_spec(contract, "F-seq.stage2", 101, run="t")
    for values, s_max, want in (({6: 100, 7: 192}, 120, [(6, T.COARSE), (7, T.FINE), (7, T.OTHER)]),
                                ({6: 192}, 120, [(6, T.COARSE)]),
                                ({6: 40, 12: 40}, 12, [(6, T.COARSE), (12, T.COARSE)])):
        s = T.CheckSchedule(contract.checks, 2, s_max, F(40, 240))
        checks, events = [], []

        def event(kind, q, **extra):
            return dict(extra, kind=kind, step=q, acq1=F(150, 240), acq2=F(values.get(q, 0), 240))
        q = 0
        while True:
            q += 1
            if T.checks_after_step(s, spec, q, event, checks, events):
                break
        assert [(c["step"], c["check_kind"]) for c in checks] == want
        assert [e.get("outcome") for e in events] == ([s.outcome] if s.outcome != T.NEVER else [])


# ------------------------------------------------------------------- (3) a group alone == its group in a coarse check

def test_3_target_alone_equals_its_group_in_the_coarse_check(fz, contract):
    from test_trial_memory import WordTok, made_up_rows
    ev = contract.v1b.evaluation
    rows, tok, model = made_up_rows(fz), WordTok(ev), tiny_model(5)
    batches = {"batch1": ["f0", "f1"], "batch2": ["f2", "f3"]}
    smoke = M.smoke_mode(50)
    for key, target, other in (("F-stage1", "batch1", "batch2"), ("F-seq.stage2", "batch2", "batch1")):
        spec = T.stage_spec(contract, key, 101, run="t")
        assert list(P.check_groups(spec, T.COARSE, batches)) == ["batch1", "batch2"]
        assert list(P.check_groups(spec, T.FINE, batches)) == [target]
        assert list(P.check_groups(spec, T.OTHER, batches)) == [other]
        coarse = E.acquisition_check(model, tok, copy.deepcopy(rows), ev, smoke, "cpu",
                                     P.check_groups(spec, T.COARSE, batches), batch_size=8)
        for kind, b in ((T.FINE, target), (T.OTHER, other)):
            alone = E.acquisition_check(model, tok, copy.deepcopy(rows), ev, smoke, "cpu",
                                        P.check_groups(spec, kind, batches), batch_size=8)
            assert list(alone) == [b]
            assert alone[b]["qa"] == coarse[b]["qa"] and len(alone[b]["qa"]) == 4     # every candidate score ==
            assert alone[b]["fact_scores"] == coarse[b]["fact_scores"] and alone[b]["a"] == coarse[b]["a"]
    print("(3) per-step check and other-batch scoring == the batch's group of the coarse check (rows, scores, a)")


# ------------------------------------------------------------------------------------- (5) (6) the replays

def cls(a, t, stop):
    return 0 if a < t else (1 if a < stop else 2)


def replay(contract, number, s_max, a0, recorded):
    """All schedules the record allows (module docstring): a list of (switch_step, s_star, outcome, stop step, stop
    value or None if unrecorded, the per-step checks without a record)."""
    t, stop = contract.checks.threshold[number], contract.checks.stop_level
    known = dict(recorded)
    known[0] = a0
    steps = sorted(known)
    rep = {0: t - F(1, 240), 1: t, 2: stop}           # representatives of the three classes
    out = []

    def span(q):
        lo = max(x for x in steps if x < q)
        hi = [x for x in steps if x > q]
        a, b = cls(known[lo], t, stop), cls(known[hi[0]], t, stop) if hi else 2
        return range(min(a, b), max(a, b) + 1)

    def go(s, q, missing):
        while not s.stopped:
            q += 1
            kind = s.kind(q)
            if kind is not None:
                if q in recorded:
                    s.record(q, kind, recorded[q])
                else:
                    classes = sorted(set(span(q)) if kind == T.COARSE else {0 if c < 2 else 2 for c in span(q)})
                    for c in classes[1:]:
                        b = copy.deepcopy(s)
                        b.record(q, kind, rep[c])
                        b.after_step(q)
                        go(b, q, missing + ([q] if kind == T.FINE else []))
                    s.record(q, kind, rep[classes[0]])
                    if kind == T.FINE:
                        missing = missing + [q]
            s.after_step(q)
        val = recorded.get(q) if s.outcome != T.NEVER else None
        out.append((s.switch_step, s.s_star, s.outcome, q, val, tuple(missing)))
    go(T.CheckSchedule(contract.checks, number, s_max, a0), 0, [])
    return out


# E2B protocol 13 (expected value) / 11.4: the switch step and s* of each SB2 run under the E2B rule
SB2_EXPECTED = {"F-stage1-707": (30, 75), "F-stage1-808": (30, 67), "F-stage1-909": (30, 65), "A-stage1-707": (24, 52),
                "F-rep1-707": (30, 55), "F-rep4-707": (36, 69), "F-cons-707": (0, 12),
                "F-seq-707": (30, None), "A-seq-707": (30, None)}


def sb2_runs():
    r = json.loads(SB2.read_text(encoding="utf-8"))
    out = []
    for run in r["runs"]:
        tk = "acq1" if run["target"] == "Acq1" else "acq2"
        rec = {}
        for c in run["checks"]:
            if c["kind"] in ("check_full", "check_target"):
                rec[c["step"]] = F(c[tk])
        out.append((run, rec))
    return out


def test_5_sb2_replay(contract):
    runs = sb2_runs()
    assert sorted(run["run"] for run, _ in runs) == sorted(SB2_EXPECTED)
    lines, equal = [], 0
    for run, rec in runs:
        st = contract.stages[run["stage"]]
        res = replay(contract, st.number, st.s_max, F(run["start"]["a0"]), rec)
        switches = sorted({x[0] for x in res})
        sw_exp, s_exp = SB2_EXPECTED[run["run"]]
        assert switches == [sw_exp], (run["run"], switches)
        assert all(x[2] == T.REACHED for x in res), run["run"]           # never COARSE_JUMP, never NEVER
        nco = "the start (a_0 >= T), per step from step 1" if sw_exp == 0 else "coarse check %d (step %d)" % (sw_exp // 6, sw_exp)
        first = run["first_080"]
        if first["at"] == "per_step":
            stars = sorted({(x[1], x[4]) for x in res})
            assert stars == [(first["step"], F(first["a"]))] == [(s_exp, F(first["a"]))], (run["run"], stars)
            missing = max((x[5] for x in res), key=len)
            assert all(rec[q] < contract.checks.stop_level for q in rec if q < first["step"])
            equal += 1
            lines.append("%-13s switch at %s; s* %d, stop value %s = %.4f: equal to SB2's (step %d, %s); per-step "
                         "steps without a record (between recorded values below 0.80): %d" % (
                             run["run"], nco, first["step"], first["a"], float(F(first["a"])), first["step"],
                             first["a"], len(missing)))
        else:
            stars = sorted({x[1] for x in res})
            lines.append("%-13s switch at %s (SB2: a coarse check crossed 0.80 at step %d, %s); s* under E2B in "
                         "%d..%d (not recorded; no equality asserted)" % (
                             run["run"], nco, first["step"], first["a"], stars[0], stars[-1]))
    assert equal == 7
    print("(5) SB2 replay with the exact T (%s; %s):" % (
        ", ".join("stage %d %s" % (k, v) for k, v in sorted(contract.checks.threshold.items())),
        "s_max %s" % {k: v.s_max for k, v in contract.stages.items()}))
    for x in lines:
        print("  " + x)
    print("  the 7 runs with a per-step first a >= 0.80: s* and stop value equal SB2's: %d / 7" % equal)


def test_6_e2_formal_f_stage1_202_replay(contract):
    e = json.loads(E2_F202.read_text(encoding="utf-8"))
    assert e["run"] == "F-stage1-202" and e["stage"] == "F-stage1" and e["stop"]["outcome"] == "OVERSHOOT"
    rec = {c["step"]: F(c["acq1"]) for c in e["checks"]}
    st = contract.stages["F-stage1"]
    res = replay(contract, 1, st.s_max, F(e["start"]["a0"]), rec)
    switches = sorted({x[0] for x in res})
    stars = sorted({x[1] for x in res})
    outcomes = sorted({x[2] for x in res})
    assert switches == [30, 36] and stars == [67, 68, 69] and outcomes == [T.REACHED]
    vals = sorted({x[4] for x in res if x[4] is not None})
    assert vals == [F(209, 240)]                     # s* = 69 has a record; 67, 68 are not recorded
    print("(6) E2 formal F-stage1-202 (E2: checks every 12 steps, every 3 after a >= 0.50; %s at step %s, a %s):" % (
        e["stop"]["outcome"], e["stop"]["s_star"], e["stop"]["a_s_star"]))
    print("  E2B: a_0 %s < T 2/5; recorded coarse steps 12 (%s), 24 (%s), 36 (%s); step 30 not recorded -> the "
          "switch is at coarse check 5 (step 30) or 6 (step 36)" % (e["start"]["a0"], rec[12], rec[24], rec[36]))
    print("  per-step checks from step 31 or 37; recorded below 0.80 up to step 66 (%s = %.4f), step 69 %s = %.4f; "
          "s* in %s; outcome %s (no overshoot limit); COARSE_JUMP impossible (every recorded coarse value < 0.80); "
          "stop value %s if s* = 69, otherwise unrecorded (>= 0.80; the record bounds it no further)" % (
              rec[66], float(rec[66]), rec[69], float(rec[69]), stars, outcomes[0], rec[69]))
    print("  schedules the record allows: %d" % len(res))
