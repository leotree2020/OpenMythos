"""The scenario tests of the Owner's implementation task, part C4, on the production orchestration of segments 2-8
(pipeline.segments_1_to_8 with segment2, segment3, segment_arm, segment7, step9; pipeline.Run.stage, zero_step, z_run,
reload_start, e3, freeze_stop, mark_not_run, arm_early_end; train.CheckSchedule; stops.st23-st27):

  1  the five arms reached (designed defaults): no stop, every segment, 24 runs, every arm comparable, 21 TEST
     checkpoints
  2  F stage 1 of seed 202 NEVER: ST23 (NOT_REACHED); Z-202 and everything after NOT_RUN with the trigger and ST23; the
     selection freeze record written with an empty TEST list; the stop step 4
  3  Z equality fails ((i) tensors, or (ii) candidate scores): ST24 (IMPLEMENTATION_FAIL); Z's record written first
  4  NO_FORGETTING: F-seq keeps Acq1: ST25 at the end of segment 3; segments 4-7 NOT_RUN
  5  F-seq stage 2 OVERSHOOT (seed 101): ST26 (NOT_REACHED); F-seq 202, 303 and segments 4-7 NOT_RUN
  6  F-rep1's middle seed NEVER: the early end within the arm (protocol 6.3); F-rep1-303 NOT_RUN; the other arms run;
     no stop; F-rep1 not comparable; its ends not in the TEST list
  7  F-cons stage 3 with a_0 >= 0.80 (F-seq's end check Acq1 200/240): 0 steps, the end is F-seq's checkpoint, listed
     once in the TEST list with F-cons-303 as alias
  8  F-cons stage 3 NEVER (seed 101): early end of F-cons; F-cons 202, 303 NOT_RUN; A-seq still runs
  9  A stage 1 of seed 303 not reached: A-seq-303 NOT_RUN; A-seq not comparable; A's stage-1 checkpoints not listed

A stand-in for pipeline.Run (ScenarioRun) keeps every decision of the production code and replaces only what needs a
model, data or git: train.train_stage replays the stage's check schedule (train.CheckSchedule) on the designed check
values of synthetic.Designed (the smoke's values, with per-test overrides), calling the production event handler; a
saved checkpoint is a name with a made-up state_sha256; the records are written by the production Run.write into a
temporary directory (committed_json reads the working tree); the DEV quantities of step 9 (metrics.compute) are a stub
(the smoke test runs them). No model, data or TEST is used.
"""
import hashlib
import json
from fractions import Fraction
from pathlib import Path

import pytest

from metrix_e2 import mode as M
from metrix_e2 import pipeline as P
from metrix_e2 import record as R
from metrix_e2 import stops as STP
from metrix_e2 import synthetic as SYN
from metrix_e2 import train as T

SEEDS = (101, 202, 303)
ALL_RUNS = ["%s-%d" % (p, s) for group in (("F-stage1", "Z"), ("F-seq",), ("F-rep4",), ("F-rep1",), ("F-cons",),
                                            ("A-stage1", "A-seq")) for s in SEEDS for p in group]


class Dummy:
    """A model stand-in: its state_sha256 is `sha`."""

    def __init__(self, sha):
        self.sha = sha

    def state_dict(self):
        return {"w": None}

    def to(self, device):
        return self


def sha_of(text):
    return hashlib.sha256(text.encode()).hexdigest()


N_SHA = sha_of("N")


class ScenarioRun(P.Run):
    """pipeline.Run without a model, data or git (module docstring)."""

    def __init__(self, fz, contract, out_root, overrides=None, z_fail=()):
        self.fz, self.contract, self.mode, self.device = fz, contract, M.smoke_mode(2), "cpu"
        self.root, self.out_root = fz.repo_root, Path(out_root)
        self.work = self.out_root / "work"
        self.ckpt_dir = self.work / "checkpoints"
        self.logs = []
        self.log = self.logs.append
        self.designed = SYN.Designed(overrides)
        self.z_fail, self.z_seed = set(z_fail), None
        self.runs, self.not_run, self.early_end, self.equality = {}, {}, [], []
        self.forgetting = self.trigger = self.freeze = self.pre = self.device_name = self.rag_ev = None
        self.written, self.uncommitted, self.records, self.steps, self.smoke_stops = [], [], {}, {}, []
        self.segments, self.entered = [], []
        self.current_step = self.current_key = self.current_segment = None
        self.n_sha = N_SHA
        self.n_ev = {"qa": [{"fact_id": "f-1", "template_id": "t-1", "correct": False},
                            {"fact_id": "f-2", "template_id": "t-1", "correct": False}]}
        self.eval_rows = {"facts.jsonl": []}
        self.eval_batches = {"batch1": ["f-1"], "batch2": ["f-2"]}
        self.b1_facts = ["b1-%03d" % i for i in range(contract.streams.rows)]
        self.seqs, self.anchors = {"batch1": [], "batch2": []}, []

    # bookkeeping without git
    def begin_segment(self, seg):
        self.current_segment = seg
        self.entered.append(seg)

    def end_segment(self, seg, note=""):
        self.segments.append((seg, note))
        self.current_segment = None

    def commit(self, paths, message, what):
        for x in paths:
            if x in self.uncommitted:
                self.uncommitted.remove(x)
        return None

    def step_start(self, k):
        self.current_step = self.current_key = k
        self.steps[k] = {"step": k, "seconds": 0.0}

    def step_info(self, k):
        return {"step": k, "seconds": 0.0}

    def label_dir(self, d):
        pass

    # models and checks
    def before_run(self, next_seconds=0.0):
        pass

    def base_model(self):
        return Dummy(N_SHA)

    def base_copy(self):
        return Dummy(N_SHA)

    def reload(self, ck):
        return Dummy(ck["state_sha256"]), ck["state_sha256"], 0.0

    def z_run(self, seed):
        self.z_seed = seed
        return P.Run.z_run(self, seed)

    def acquisition_check(self, spec, event):
        if spec.fixed_checks is None:
            a1, a2 = self.designed.values(spec.stage, spec.seed, event["step"])
        else:
            a1, a2 = Fraction(0), Fraction(0)
        scores = [-1.0, -2.0, -3.0, -4.0]
        if spec.stage == "Z" and (spec.seed, "ii") in self.z_fail:
            scores = [-1.0, -2.0, -3.0, -4.5]
        return {"acq1": a1, "acq2": a2, "scores": {}, "_qa": [{"fact_id": "f-1", "template_id": "t-1",
                                                               "scores": scores}]}

    def save_and_evaluate(self, event, run, evaluations, timing):
        q = event["step"]
        evaluations[q] = {"scenario": True}
        return {"checkpoint": {"step": q, "state_sha256": sha_of("%s@%d" % (run, q)), "name": T.checkpoint_name(run, q),
                               "path": str(self.ckpt_dir / T.checkpoint_name(run, q)), "bytes": 1}}

    def summary(self, ev, split="DEV"):
        return {"acq1": Fraction(0), "acq2": Fraction(0)}, None


def replay_train_stage(model, seqs, spec, contract, mode, device, a0, on_event, base=None, anchors=None, **kw):
    """train.train_stage without training: the check schedule replayed on the designed values (module docstring)."""
    sched = T.CheckSchedule(contract.checks, spec.number, spec.steps, a0, spec.tau_os, fixed=spec.fixed_checks)
    res = T.StageResult(spec=spec, mode=mode.name, a0=a0)
    for s in range(1, spec.steps + 1):
        res.steps_run = s
        if not sched.is_check(s):
            continue
        rec = dict(on_event({"kind": "check", "spec": spec, "step": s, "model": model}), kind="check", step=s,
                   event_seconds=0.0)
        sched.record(s, T.target_value(spec, rec) if spec.target is not None else None)
        rec["q0_after"] = sched.q0
        res.checks.append(rec)
        if sched.stopped:
            if sched.outcome in (T.REACHED, T.OVERSHOOT):
                out = on_event({"kind": "stop", "spec": spec, "step": s, "model": model, "outcome": sched.outcome})
                res.events.append(dict(out, kind="stop", step=s, outcome=sched.outcome, event_seconds=0.0))
            break
    if not sched.stopped:
        raise AssertionError("%s: the replay ended without the stop of protocol 6.3" % spec.run)
    res.q0 = sched.q0 if spec.fixed_checks is None else None
    res.s_star, res.outcome, res.stop_step = sched.s_star, sched.outcome, res.steps_run
    return res


@pytest.fixture
def run_scenario(fz, contract, tmp_path, monkeypatch):
    def committed_json(root, rel, ref="HEAD"):
        return json.loads((Path(root) / rel).read_text(encoding="utf-8")), None

    def go(overrides=None, z_fail=()):
        r = ScenarioRun(fz, contract, tmp_path / "out", overrides, z_fail)
        monkeypatch.setattr(T, "train_stage", replay_train_stage)
        monkeypatch.setattr(T, "state_sha256", lambda m: m.sha)
        monkeypatch.setattr(T, "tensors_equal",
                            lambda a, b: ["model.layers.0.mlp.up_proj.weight"] if (r.z_seed, "i") in r.z_fail else [])
        monkeypatch.setattr(R, "committed_json", committed_json)
        monkeypatch.setattr(P.MT, "compute", lambda contract, sd, summary_n=None: {"cost": {}, "stub": "scenario"})
        monkeypatch.setattr(P.RG, "summary", lambda *a: ({"stub": "scenario"}, {}))
        for step in ("step1", "step2", "step3"):
            monkeypatch.setattr(P, step, lambda r: None)
        stop = None
        try:
            P.segments_1_to_8(r)
        except STP.Stop as e:
            stop = e
        rec = json.loads(Path(r.records["selection_freeze_record.json"]).read_text(encoding="utf-8"))
        return r, stop, rec
    return go


def comparable(rec):
    return {k: v["comparable"] for k, v in rec["statuses"].items() if k != "Z"}


def not_run(rec):
    return sorted(x["run"] for x in rec["not_run"])


def uses_of(rec):
    return sorted((u["key"], u["seed"]) for x in rec["test_checkpoints"] for u in x["uses"])


def record_written(r, run):
    return (r.out_root / P.RUNS_REL / ("%s.json" % run)).is_file()


def flat(r, x):
    return r.runs[x]["outcome"]


def never(a1=None, a2=None):
    """A trajectory that stays at fixed values (NEVER at S_max)."""
    return lambda q: (a1, a2)


def test_scenario_01_five_arms_reached(run_scenario, contract):
    r, stop, rec = run_scenario()
    assert stop is None
    assert [s for s, _ in r.segments] == r.entered == ["1", "2", "3", "4", "5", "6", "7", "8"]
    assert sorted(r.runs) == sorted(ALL_RUNS) and not r.not_run and not r.early_end
    assert all(r.runs[n]["outcome"] == T.REACHED for n in ALL_RUNS if not n.startswith("Z-"))
    assert all(r.runs[n]["z"]["holds"] for n in ALL_RUNS if n.startswith("Z-"))
    assert comparable(rec) == {"F-stage1": True, "A-stage1": True, "F-seq": True, "F-rep4": True, "F-rep1": True,
                               "F-cons": True, "A-seq": True}
    assert len(rec["test_checkpoints"]) == 21 and not rec["not_run"]
    assert rec["early_stop"]["stop"] is None and rec["early_stop"]["arm_early_end"] == []
    # the designed schedule: F stage 1 checks 12, 24 (q0), 27, 30, 33 (196/240 >= 0.80: REACHED)
    f1 = r.runs["F-stage1-101"]
    assert [c["step"] for c in f1["content"]["checks"]] == [12, 24, 27, 30, 33] and f1["steps"] == 33
    assert r.runs["F-seq-101"]["steps"] == 21 and r.runs["F-cons-101"]["steps"] == 12
    assert r.forgetting["holds"] and r.forgetting["mean"] == Fraction(63, 240)
    # every start was checked (E2, E3) and holds
    assert r.equality and all(x["holds"] for x in r.equality)
    assert all(record_written(r, n) for n in ALL_RUNS)


def test_scenario_02_f_stage1_seed_never_st23(run_scenario):
    r, stop, rec = run_scenario({("F-stage1", 202): never(100, 40)})
    assert stop is not None and stop.stop == "ST23" and stop.status == "NOT_REACHED"
    assert stop.stop_step == 4
    assert sorted(r.runs) == ["F-stage1-101", "F-stage1-202", "Z-101"]
    assert r.runs["F-stage1-202"]["outcome"] == T.NEVER and r.runs["F-stage1-202"]["steps"] == 180
    expected = sorted(set(ALL_RUNS) - {"F-stage1-101", "F-stage1-202", "Z-101"})
    assert not_run(rec) == expected
    for x in rec["not_run"]:
        assert x["stop"] == "ST23" and x["trigger"]["run"] == "F-stage1-202" and x["trigger"]["reason"] == T.NEVER
    assert rec["test_checkpoints"] == []
    assert rec["early_stop"]["stop"] == "ST23" and rec["early_stop"]["final_status"] == "NOT_REACHED"
    assert [s for s, _ in r.segments] == r.entered == ["1", "2", "8"]
    assert all(record_written(r, n) for n in ("F-stage1-101", "Z-101", "F-stage1-202"))


@pytest.mark.parametrize("which,seed", [("i", 202), ("ii", 101)])
def test_scenario_03_z_equality_fails_st24(run_scenario, which, seed):
    r, stop, rec = run_scenario(z_fail={(seed, which)})
    assert stop is not None and stop.stop == "ST24" and stop.status == "IMPLEMENTATION_FAIL"
    z = r.runs["Z-%d" % seed]["z"]
    assert not z["holds"] and (z["i"]["holds"] if which == "ii" else not z["i"]["holds"])
    assert record_written(r, "Z-%d" % seed)
    assert rec["early_stop"]["stop"] == "ST24" and rec["early_stop"]["final_status"] == "IMPLEMENTATION_FAIL"
    assert rec["test_checkpoints"] == [] and "F-seq-101" in not_run(rec)
    assert all(x["stop"] == "ST24" for x in rec["not_run"])


def test_scenario_04_no_forgetting_st25(run_scenario):
    r, stop, rec = run_scenario({"F-seq.stage2": lambda q: (196, 40 + 8 * q)})
    assert stop is not None and stop.stop == "ST25" and stop.status == "NO_FORGETTING"
    assert stop.stop_step == 5
    assert r.forgetting["mean"] == 0 and not r.forgetting["holds"]
    assert all(r.runs["F-seq-%d" % s]["outcome"] == T.REACHED for s in SEEDS)
    later = [n for n in ALL_RUNS if n.split("-")[0] + "-" + n.split("-")[1] in ("F-rep4", "F-rep1", "F-cons",
                                                                               "A-stage1", "A-seq")]
    assert not_run(rec) == sorted(later)
    assert rec["early_stop"]["final_status"] == "NO_FORGETTING" and rec["test_checkpoints"] == []
    assert [s for s, _ in r.segments] == r.entered == ["1", "2", "3", "8"]


def test_scenario_05_f_seq_overshoot_st26(run_scenario):
    r, stop, rec = run_scenario({("F-seq.stage2", 101): lambda q: (196 - 3 * q, 240)})
    assert stop is not None and stop.stop == "ST26" and stop.status == "NOT_REACHED"
    e = r.runs["F-seq-101"]
    assert e["outcome"] == T.OVERSHOOT and e["steps"] == 3 and e["end"] is not None   # saved at s* (protocol 6.3)
    assert {"F-seq-202", "F-seq-303", "F-rep4-101", "A-seq-303"} <= set(not_run(rec))
    assert all(x["trigger"]["run"] == "F-seq-101" and x["trigger"]["reason"] == T.OVERSHOOT for x in rec["not_run"])
    assert rec["early_stop"]["final_status"] == "NOT_REACHED" and rec["test_checkpoints"] == []
    assert r.forgetting is None                       # ST25 is judged only after all three F-seq seeds


def test_scenario_06_f_rep1_middle_seed_never(run_scenario):
    r, stop, rec = run_scenario({("F-rep1.stage2", 202): never(196, 40)})
    assert stop is None
    assert r.runs["F-rep1-202"]["outcome"] == T.NEVER
    assert not_run(rec) == ["F-rep1-303"]
    x = rec["not_run"][0]
    assert x["stop"] is None and x["trigger"] == {"run": "F-rep1-202", "seed": 202, "stage": "F-rep1.stage2",
                                                   "reason": T.NEVER}
    assert rec["early_stop"]["arm_early_end"][0]["arm"] == "F-rep1"
    c = comparable(rec)
    assert c["F-rep1"] is False and all(v for k, v in c.items() if k != "F-rep1")
    assert "F-rep1" not in {k for k, _ in uses_of(rec)} and len(rec["test_checkpoints"]) == 18
    assert all("F-cons-%d" % s in r.runs and "A-seq-%d" % s in r.runs for s in SEEDS)
    # the F-rep1 draws are recorded for the seeds that ran (protocol 5.3)
    assert set(rec["draws"]) == {"101", "202"}


def test_scenario_07_f_cons_stage3_a0_at_least_080_zero_steps(run_scenario):
    r, stop, rec = run_scenario({("F-seq.stage2", 303): lambda q: (200, 40 + 8 * q)})
    assert stop is None
    e = r.runs["F-cons-303"]
    assert e["steps"] == 0 and e["outcome"] == T.REACHED
    assert e["end"] == r.runs["F-seq-303"]["end"]
    assert e["content"]["stop"]["s_star"] == 0 and e["content"]["checkpoints"] == []
    entry = [x for x in rec["test_checkpoints"] if x["run"] == "F-seq-303"]
    assert len(entry) == 1 and entry[0]["aliases"] == ["F-cons-303"]
    assert sorted(u["key"] for u in entry[0]["uses"]) == ["F-cons", "F-seq"]
    assert len(rec["test_checkpoints"]) == 20 and comparable(rec)["F-cons"] is True


def test_scenario_08_f_cons_stage3_never(run_scenario):
    r, stop, rec = run_scenario({("F-cons.stage3", 101): never(133, 208)})
    assert stop is None
    assert r.runs["F-cons-101"]["outcome"] == T.NEVER
    assert not_run(rec) == ["F-cons-202", "F-cons-303"]
    assert comparable(rec)["F-cons"] is False and comparable(rec)["A-seq"] is True
    assert all("A-seq-%d" % s in r.runs for s in SEEDS) and len(rec["test_checkpoints"]) == 18


def test_scenario_09_a_stage1_seed_not_reached(run_scenario):
    r, stop, rec = run_scenario({("A-stage1", 303): never(100, 40)})
    assert stop is None
    assert r.runs["A-stage1-303"]["outcome"] == T.NEVER
    assert not_run(rec) == ["A-seq-303"]
    assert rec["not_run"][0]["trigger"]["run"] == "A-stage1-303"
    c = comparable(rec)
    assert c["A-stage1"] is False and c["A-seq"] is False
    assert not {k for k, _ in uses_of(rec)} & {"A-seq", "A-stage1"}
    assert len(rec["test_checkpoints"]) == 15
    assert rec["statuses"]["A-seq"]["seeds"]["303"]["status"] == "NOT_REACHED"
