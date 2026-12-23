"""The ten scenarios of Implementation Task Order V1.0 (E1-V1B) section 2 on the production orchestration of segments
3-7 (pipeline.segments_1_to_7: step 7a, main_method with the method early end of v1b 10 c, ST21 after segment 4,
ST22 after segments 5 and 6, step 9 with the selection freeze record of 6.8).

Each scenario gives designed check values a_q per run (the two-stage schedule of 6.3 applied by iso.CheckSchedule,
exact fractions); a stand-in for pipeline.Run trains nothing: its train() replays the schedule on the designed values
and returns the run entry the production code reads (the checks, the s_t evaluations with their checkpoint hash). Steps
1-7 and the DEV comparisons of step 9 (dev_part: covered by test_gate.py) are replaced; finish_step records what would
be committed. Each scenario asserts the decisions (status and reason per method, seed and t; comparability; the L
selection; NOT_RUN; ST21 / ST22), the records written (the L selection record, the run records, the selection freeze
record with its TEST list and early stop) and which segments were entered.

  1  F three seeds REACHED (and A, L): no stop, every segment, the TEST list of 18 s_t checkpoints
  2  F's first seed NEVER: F seeds 202, 303 NOT_RUN; ST21; segments 5, 6 not entered; A, L NOT_RUN
  3  F's last seed OVERSHOOT at 0.80 with all three REACHED at 0.70: ST21; the TEST list is empty although F is
     comparable at 0.70 (Review Gate D2-1: as the protocol says, TEST is not generated)
  4  A's middle seed OVERSHOOT: A seed 303 NOT_RUN; A not comparable; L comparable: no ST22
  5  L EXCLUDED (one candidate NEVER, the other OVERSHOOT): segment 6 skipped; no ST22 (A comparable)
  6  A not comparable and L EXCLUDED: ST22
  7  F not comparable (seed 202 REACHED at 0.70, NEVER at 0.80; seed 303 NOT_RUN): ST21
  8  a coarse check crosses 0.70 (within 0.05: REACHED with s_0.70 = q0; by more: OVERSHOOT at 0.70 only)
  9  one check crosses 0.70 and 0.80 (OVERSHOOT at 0.70, REACHED at 0.80, one s_t event; or OVERSHOOT at both)
  10 reached only at the last check, at S_max (a_240 = 0.80 exactly: REACHED, s_0.80 = 240)
No model, data or TEST is used.
"""
import hashlib
from fractions import Fraction
from types import SimpleNamespace

import pytest

from metrix_e1v1b import iso as ISO
from metrix_e1v1b import mode as M
from metrix_e1v1b import pipeline as P
from metrix_e1v1b import stops as STP
from metrix_e1v1b import train as T

F_ = Fraction
SEEDS = (101, 202, 303)


def lin(c=0):
    """The smoke design a(q) = min(480, 6 q + c) / 480: q0 = 45, REACHED at 0.70 near q 57 and at 0.80 near q 66."""
    return lambda q: F_(min(480, 6 * q + c), 480)


def const(v):
    return lambda q: F_(v)


def table(points, after=None):
    """a(q) from {check step: a_q}; steps not listed: `after` (a function) or a KeyError (a check the design did not
    expect)."""
    def a(q):
        if q in points:
            return F_(points[q])
        if after is None:
            raise KeyError("no designed a_q for check step %d" % q)
        return after(q)
    return a


def ramp_then(q_jump, value, c=0):
    """lin(c) up to the check before q_jump, then `value` from q_jump on."""
    return lambda q: F_(value) if q >= q_jump else lin(c)(q)


class ScenarioRun:
    """The parts of pipeline.Run that segments 3-7 use. train() replays the two-stage schedule on the design."""
    stop_check = P.Run.stop_check
    specs = P.Run.specs

    def __init__(self, fz, contract, design):
        self.fz, self.contract, self.design = fz, contract, design
        self.mode = M.FORMAL_MODE
        self.plan = T.run_plan(contract)
        self.runs, self.not_run, self.early_end, self.segments, self.smoke_stops = {}, {}, [], [], []
        self.l_selection, self.points, self.trained, self.records, self.run_records, self.logs = None, None, [], {}, [], []
        self.current_step = None

    def log(self, msg):
        self.logs.append(msg)

    def step_start(self, k, key=None):
        self.current_step = k

    def step_info(self, k):
        return None

    def end_segment(self, seg, note=""):
        self.segments.append(seg)

    def train(self, spec, record=True):
        value = self.design[spec.method][spec.lr if spec.method == "L_select" else spec.seed]
        sch, checks, evals = ISO.CheckSchedule(self.contract.iso), [], []
        for q in range(1, self.contract.iso.s_max + 1):
            if sch.stopped:
                break
            if not sch.is_check(q):
                continue
            a = F_(value(q))
            crossed = sch.record(q, a)
            checks.append({"step": q, "a_q": a})
            if crossed and spec.method != "L_select":
                evals.append({"kind": "s_t", "step": q, "targets": [ISO.t_label(t) for t in crossed],
                              "checkpoint": {"state_sha256": hashlib.sha256(b"%s@%d" % (spec.name.encode(), q))
                                             .hexdigest()},
                              "summary": {"acq": a}})
        last = sch.checks[-1]
        res = SimpleNamespace(q0=sch.q0, stop_step=last[0], stop_reason="a_q >= 0.80" if last[1] >= F_(8, 10)
                              else "S_max", log=[], notes=[], trainable=0, params_forward=0, frozen_sha256_before=None,
                              frozen_sha256_after=None)
        e = {"spec": spec, "checks": checks, "iso_checks": P.iso_checks(checks), "evaluations": evals,
             "result": res, "accounting": {}}
        self.trained.append(spec.name)
        self.runs[spec.name] = e
        if record:
            self.run_records.append(spec.name)
        return e


@pytest.fixture
def run_scenario(fz, contract, monkeypatch):
    def finish_step(r, name, kind, rec, message, extra=()):
        r.records[name] = rec

    monkeypatch.setattr(P, "finish_step", finish_step)
    for k in ("step1", "step2", "step3", "step4", "step5", "step6", "step7"):
        monkeypatch.setattr(P, k, lambda r, k=k: None)
    monkeypatch.setattr(P, "dev_part", lambda r, points: {"dev_comparisons": {}, "d2c": {}, "g_d5": {},
                                                          "v1_equality": {}, "margins": {}, "d2_status": None})

    def run(design):
        full = {"F": {s: lin(0) for s in SEEDS}, "A": {s: lin(3) for s in SEEDS}, "L": {s: lin(6) for s in SEEDS},
                "L_select": {1e-4: lin(6), 3e-4: lin(9)}}
        for m, by in design.items():
            full[m] = {**full[m], **by}
        r = ScenarioRun(fz, contract, full)
        stop = None
        try:
            P.segments_1_to_7(r)
        except STP.Stop as e:
            stop = e
        return r, stop
    return run


def segments(r):
    """The segments ended, in order; a skipped segment (6 with L EXCLUDED) as '<n> skipped'."""
    return [x if isinstance(x, str) else "%s skipped" % x["segment"] for x in r.segments]


def status(r, m, t):
    return r.points[m][t]["status"]


def seed(r, m, t, s):
    return r.points[m][t]["seeds"][s]


def freeze(r):
    return r.records["selection_freeze_record.json"]


def test_scenario_01_f_three_seeds_reached(run_scenario):
    r, stop = run_scenario({})
    assert stop is None and segments(r) == ["1", "2", "3", "4", "5", "6", "7"]
    assert r.trained == ["L_select-lr0.0001-seed404", "L_select-lr0.0003-seed404"] + [
        "%s-seed%d" % (m, s) for m in ("F", "A", "L") for s in SEEDS]
    assert r.run_records == ["%s-seed%d" % (m, s) for m in ("F", "A", "L") for s in SEEDS]
    lsel = r.records["l_selection_record.json"]["selection"]
    assert lsel["status"] == "SELECTED" and lsel["selected_learning_rate"] == 3e-4 and lsel["R"] == ["0.0001", "0.0003"]
    assert all(status(r, m, t) == ISO.COMPARABLE for m in ("F", "A", "L") for t in ("0.70", "0.80"))
    assert seed(r, "F", "0.70", 101) == {"status": ISO.REACHED, "reason": None, "s_t": 57, "a_s_t": F_(342, 480)}
    assert seed(r, "F", "0.80", 101) == {"status": ISO.REACHED, "reason": None, "s_t": 66, "a_s_t": F_(396, 480)}
    rec = freeze(r)
    assert len(rec["test_checkpoints"]) == 18 and rec["early_stop"]["stop"] is None and rec["not_run"] == {}
    assert rec["early_stop"]["method_early_end"] == [] and rec["comparable"]["L"] == {"0.70": "COMPARABLE",
                                                                                     "0.80": "COMPARABLE"}
    assert rec["l_selection"]["selected_learning_rate"] == 3e-4 and not rec["l_selection"]["excluded"]
    # the checks: coarse 15, 30, 45 (a_45 = 0.5625 >= 0.50: q0 = 45), then every 3 to the stop at 66
    assert [c["step"] for c in r.runs["F-seed101"]["checks"]] == [15, 30, 45, 48, 51, 54, 57, 60, 63, 66]
    assert r.runs["F-seed101"]["result"].q0 == 45


def test_scenario_02_f_first_seed_never(run_scenario):
    r, stop = run_scenario({"F": {101: const("1/4")}})
    assert stop.stop == "ST21" and stop.status == "NOT_REACHED"
    assert segments(r) == ["1", "2", "3", "4", "7"]                              # segments 5 and 6 not entered
    assert [n for n in r.trained if not n.startswith("L_select")] == ["F-seed101"]
    assert [c["step"] for c in r.runs["F-seed101"]["checks"]] == list(range(15, 241, 15))     # to S_max, coarse
    assert seed(r, "F", "0.80", 101)["reason"] == ISO.NEVER and seed(r, "F", "0.70", 101)["reason"] == ISO.NEVER
    assert r.early_end == [{"method": "F", "seed": 101, "reason_at_0.80": ISO.NEVER, "not_run": [202, 303]}]
    for m, seeds in (("F", (202, 303)), ("A", SEEDS), ("L", SEEDS)):
        for s in seeds:
            st = seed(r, m, "0.80", s)
            assert st["status"] == ISO.NOT_RUN and st["reason"]["trigger_method"] == "F"
            assert st["reason"]["trigger_seed"] == 101 and st["reason"]["trigger_reason_at_0.80"] == ISO.NEVER
            assert st["reason"]["stop"] == (None if m == "F" else "ST21")
    rec = freeze(r)
    assert rec["test_checkpoints"] == [] and rec["early_stop"]["stop"] == "ST21"
    assert rec["early_stop"]["final"]["final_status"] == "NOT_REACHED"
    assert sorted(rec["not_run"]) == ["A", "F", "L"] and sorted(rec["not_run"]["F"]) == ["202", "303"]


def test_scenario_03_f_last_seed_overshoot_with_all_reached_at_070(run_scenario):
    """D2-1: F comparable at 0.70, ST21 (F not comparable at 0.80): the TEST list stays empty."""
    r, stop = run_scenario({"F": {303: ramp_then(60, "0.86")}})
    assert stop.stop == "ST21" and segments(r) == ["1", "2", "3", "4", "7"]
    assert seed(r, "F", "0.70", 303) == {"status": ISO.REACHED, "reason": None, "s_t": 57, "a_s_t": F_(342, 480)}
    assert seed(r, "F", "0.80", 303) == {"status": ISO.NOT_REACHED, "reason": ISO.OVERSHOOT, "s_t": 60,
                                         "a_s_t": F_(86, 100)}
    assert status(r, "F", "0.70") == ISO.COMPARABLE and status(r, "F", "0.80") == ISO.NOT_REACHED
    assert r.early_end == [{"method": "F", "seed": 303, "reason_at_0.80": ISO.OVERSHOOT, "not_run": []}]
    assert "F" not in r.not_run and sorted(r.not_run) == ["A", "L"]
    rec = freeze(r)
    assert rec["test_checkpoints"] == [] and rec["comparable"]["F"] == {"0.70": "COMPARABLE", "0.80": "NOT_REACHED"}
    # the OVERSHOOT checkpoint was saved and evaluated (6.4 rule 3): one s_t event at step 60
    assert [(e["step"], e["targets"]) for e in r.runs["F-seed303"]["evaluations"]] == [(57, ["0.70"]), (60, ["0.80"])]


def test_scenario_04_a_middle_seed_overshoot(run_scenario):
    r, stop = run_scenario({"A": {202: ramp_then(57, "0.90", 3)}})
    assert stop is None and segments(r) == ["1", "2", "3", "4", "5", "6", "7"]
    assert seed(r, "A", "0.80", 202)["reason"] == ISO.OVERSHOOT and seed(r, "A", "0.70", 202)["reason"] == ISO.OVERSHOOT
    assert seed(r, "A", "0.80", 303)["status"] == ISO.NOT_RUN and "A-seed303" not in r.trained
    assert status(r, "A", "0.70") == status(r, "A", "0.80") == ISO.NOT_REACHED
    assert status(r, "L", "0.80") == ISO.COMPARABLE
    rec = freeze(r)
    assert rec["early_stop"]["stop"] is None and {x["method"] for x in rec["test_checkpoints"]} == {"F", "L"}
    assert len(rec["test_checkpoints"]) == 12 and list(rec["not_run"]) == ["A"]
    assert rec["not_run"]["A"]["303"]["reason"]["trigger_seed"] == 202


def test_scenario_05_l_excluded(run_scenario):
    r, stop = run_scenario({"L_select": {1e-4: const("0.3"), 3e-4: table({15: "0.2", 30: "0.55", 33: "0.91"})}})
    assert stop is None
    assert segments(r) == ["1", "2", "3", "4", "5", "6 skipped", "7"]                         # segment 6 skipped
    lsel = r.records["l_selection_record.json"]
    assert lsel["selection"]["status"] == "EXCLUDED" and lsel["selection"]["R"] == []
    assert lsel["candidates"]["0.0001"]["status_0.80"]["reason"] == ISO.NEVER
    assert lsel["candidates"]["0.0003"]["status_0.80"]["reason"] == ISO.OVERSHOOT
    assert not any(n.startswith("L-") for n in r.trained) and not any(n.startswith("L") for n in r.run_records)
    assert all(seed(r, "L", t, s) == ISO.excluded_status() for t in ("0.70", "0.80") for s in SEEDS)
    rec = freeze(r)
    assert rec["l_selection"]["excluded"] and {x["method"] for x in rec["test_checkpoints"]} == {"F", "A"}
    assert rec["early_stop"]["stop"] is None and rec["not_run"] == {}


def test_scenario_06_a_not_comparable_and_l_excluded_st22(run_scenario):
    r, stop = run_scenario({"A": {101: const("0.6")}, "L_select": {1e-4: const("0.3"), 3e-4: const("0.4")}})
    assert stop.stop == "ST22" and stop.status == "NOT_REACHED"
    assert segments(r) == ["1", "2", "3", "4", "5", "6 skipped", "7"]
    assert [n for n in r.trained if not n.startswith("L_select")] == ["F-seed%d" % s for s in SEEDS] + ["A-seed101"]
    assert seed(r, "A", "0.80", 101)["reason"] == ISO.NEVER and seed(r, "A", "0.70", 101)["reason"] == ISO.NEVER
    assert status(r, "F", "0.70") == status(r, "F", "0.80") == ISO.COMPARABLE
    rec = freeze(r)
    assert rec["test_checkpoints"] == [] and rec["early_stop"]["stop"] == "ST22"     # F comparable, TEST list empty
    assert rec["early_stop"]["final"]["final_status"] == "NOT_REACHED"
    assert sorted(rec["not_run"]["A"]) == ["202", "303"] and "L" not in rec["not_run"]


def test_scenario_07_f_not_comparable_st21(run_scenario):
    r, stop = run_scenario({"F": {202: table({15: "0.1", 30: "0.3", 45: "0.55"}, after=const("0.75"))}})
    assert stop.stop == "ST21" and segments(r) == ["1", "2", "3", "4", "7"]
    assert seed(r, "F", "0.70", 202) == {"status": ISO.REACHED, "reason": None, "s_t": 48, "a_s_t": F_(3, 4)}
    assert seed(r, "F", "0.80", 202)["reason"] == ISO.NEVER
    assert r.runs["F-seed202"]["checks"][-1]["step"] == 240                  # ran to S_max
    assert seed(r, "F", "0.70", 303)["status"] == ISO.NOT_RUN
    assert status(r, "F", "0.70") == status(r, "F", "0.80") == ISO.NOT_REACHED
    assert all(seed(r, m, "0.80", s)["reason"]["stop"] == "ST21" for m in ("A", "L") for s in SEEDS)
    assert freeze(r)["test_checkpoints"] == []


def test_scenario_08_a_coarse_check_crosses_070(run_scenario):
    r, stop = run_scenario({"F": {101: table({15: "0.2", 30: "0.72", 33: "0.78", 36: "0.82"}),
                                  202: table({15: "0.2", 30: "0.76", 33: "0.79", 36: "0.81"})}})
    assert stop is None and segments(r) == ["1", "2", "3", "4", "5", "6", "7"]
    assert r.runs["F-seed101"]["result"].q0 == 30
    assert seed(r, "F", "0.70", 101) == {"status": ISO.REACHED, "reason": None, "s_t": 30, "a_s_t": F_(72, 100)}
    assert seed(r, "F", "0.70", 202) == {"status": ISO.NOT_REACHED, "reason": ISO.OVERSHOOT, "s_t": 30,
                                         "a_s_t": F_(76, 100)}
    assert seed(r, "F", "0.80", 202) == {"status": ISO.REACHED, "reason": None, "s_t": 36, "a_s_t": F_(81, 100)}
    assert status(r, "F", "0.70") == ISO.NOT_REACHED and status(r, "F", "0.80") == ISO.COMPARABLE
    assert "F-seed303" in r.trained and r.early_end == []                      # OVERSHOOT at 0.70 ends nothing
    tl = freeze(r)["test_checkpoints"]
    assert [x["targets"] for x in tl if x["method"] == "F"] == [["0.80"]] * 3


def test_scenario_09_one_check_crosses_070_and_080(run_scenario):
    r, stop = run_scenario({"F": {101: table({15: "0.2", 30: "0.4", 45: "0.6", 48: "0.66", 51: "0.81"})},
                            "A": {303: table({15: "0.2", 30: "0.4", 45: "0.6", 48: "0.66", 51: "0.86"})}})
    assert stop is None and segments(r) == ["1", "2", "3", "4", "5", "6", "7"]
    assert seed(r, "F", "0.70", 101) == {"status": ISO.NOT_REACHED, "reason": ISO.OVERSHOOT, "s_t": 51,
                                         "a_s_t": F_(81, 100)}
    assert seed(r, "F", "0.80", 101) == {"status": ISO.REACHED, "reason": None, "s_t": 51, "a_s_t": F_(81, 100)}
    assert [(e["step"], e["targets"]) for e in r.runs["F-seed101"]["evaluations"]] == [(51, ["0.70", "0.80"])]
    assert seed(r, "A", "0.80", 303)["reason"] == ISO.OVERSHOOT == seed(r, "A", "0.70", 303)["reason"]
    assert r.early_end == [{"method": "A", "seed": 303, "reason_at_0.80": ISO.OVERSHOOT, "not_run": []}]
    assert status(r, "F", "0.70") == ISO.NOT_REACHED and status(r, "F", "0.80") == ISO.COMPARABLE
    assert status(r, "A", "0.80") == ISO.NOT_REACHED and status(r, "L", "0.80") == ISO.COMPARABLE
    tl = freeze(r)["test_checkpoints"]
    assert {(x["run"], x["s_t"]) for x in tl if x["method"] == "F"} == {("F-seed101", 51), ("F-seed202", 66),
                                                                       ("F-seed303", 66)}


def test_scenario_10_reached_only_at_the_last_check_at_s_max(run_scenario):
    r, stop = run_scenario({"F": {101: lambda q: F_(q, 300)}})
    assert stop is None
    checks = r.runs["F-seed101"]["checks"]
    assert [c["step"] for c in checks] == list(range(15, 151, 15)) + list(range(153, 241, 3))
    assert len(checks) == 40 <= ISO.check_steps_upper_bound(r.contract.iso) == 76
    assert seed(r, "F", "0.70", 101) == {"status": ISO.REACHED, "reason": None, "s_t": 210, "a_s_t": F_(7, 10)}
    assert seed(r, "F", "0.80", 101) == {"status": ISO.REACHED, "reason": None, "s_t": 240, "a_s_t": F_(8, 10)}
    assert r.runs["F-seed101"]["result"].stop_step == 240
    assert status(r, "F", "0.80") == ISO.COMPARABLE and ("F-seed101", 240) in {
        (x["run"], x["s_t"]) for x in freeze(r)["test_checkpoints"]}
