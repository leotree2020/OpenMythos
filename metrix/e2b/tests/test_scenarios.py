"""The scenario tests of the Owner's implementation task (E2B; original message part C item 4: E2's tests adapted to
the E2B rules, and (2) COARSE_JUMP with its three consequences), on the production orchestration of segments 2-8
(pipeline.segments_1_to_8 with segment2, segment3, segment_arm, segment7, step9; pipeline.Run.stage, zero_step, z_run,
reload_start, e3, freeze_stop, mark_not_run, arm_early_end, end_check_of; train.CheckSchedule, train.checks_after_step;
stops.st23-st27). The designed values are numerators over 240; T = 96/240 (stage 1), 48/240 (stages 2, 3):

  1  the five arms reached (designed defaults): no stop, every segment, 24 runs, every arm comparable, 21 TEST
     checkpoints; F stage 1 coarse checks 6, 12 (112 >= 96: per-step checks from 13), s* 32, the other-batch scoring
     at 32; F-seq switches at 6, s* 19; F-cons starts per step (a_0 139 >= 48), s* 12; forgetting 53/240
  2  F stage 1 of seed 202 NEVER (a_0 100 >= 96: per step from step 1; never >= 192): NEVER at S_max 160: ST23
     (NOT_REACHED); Z-202 and everything after NOT_RUN with the trigger and ST23; the selection freeze record written
     with an empty TEST list; the stop step 4
  3  Z equality fails ((i) tensors, or (ii) candidate scores): ST24 (IMPLEMENTATION_FAIL); Z's record written first
  4  NO_FORGETTING: F-seq keeps Acq1 196 (F stage 1 ends at 192): ST25 at the end of segment 3; segments 4-7 NOT_RUN
  5  F-seq stage 2 COARSE_JUMP (seed 101: Acq2 240 at the coarse check 6): saved and evaluated; ST26 (NOT_REACHED);
     F-seq 202, 303 and segments 4-7 NOT_RUN
  6  F-rep1's middle seed NEVER (Acq2 40 < 48: coarse checks to S_max 150): the early end within the arm (protocol
     6.3); F-rep1-303 NOT_RUN; the other arms run; no stop; F-rep1 not comparable; its ends not in the TEST list
  7  F-cons stage 3 with a_0 >= 0.80 (F-seq's end check Acq1 200/240, from its other-batch scoring): 0 steps, the end
     is F-seq's checkpoint, listed once in the TEST list with F-cons-303 as alias
  8  F-cons stage 3 NEVER (seed 101; per step from step 1 to S_max 60): early end of F-cons; F-cons 202, 303 NOT_RUN;
     A-seq still runs
  9  A stage 1 of seed 303 NEVER at 160: A-seq-303 NOT_RUN; A-seq not comparable; A's stage-1 checkpoints not listed
 10  F stage 1 of seed 202 COARSE_JUMP (200 at the coarse check 6): saved and evaluated; ST23 (NOT_REACHED)
 11  F-rep4's middle seed COARSE_JUMP (Acq2 200 at the coarse check 6): saved and evaluated; the early end within the
     arm; F-rep4-303 NOT_RUN; F-rep4 not comparable, its checkpoints not in the TEST list; no stop

A stand-in for pipeline.Run (ScenarioRun) keeps every decision of the production code and replaces only what needs a
model, data or git: train.train_stage replays the stage's check schedule (train.CheckSchedule with the production
train.checks_after_step) on the designed check values of synthetic.Designed (the smoke's values, with per-test
overrides), calling the production event handler; a check scores the batch groups of pipeline.check_groups (each
group one made-up question whose candidate scores are fixed); a saved checkpoint is a name with a made-up
state_sha256; the records are written by the production Run.write into a temporary directory (committed_json reads
the working tree); the DEV quantities of step 9 (metrics.compute) are a stub (the smoke test runs them). No model,
data or TEST is used.
"""
import hashlib
import json
from fractions import Fraction
from pathlib import Path

import pytest

from metrix_e2b import mode as M
from metrix_e2b import pipeline as P
from metrix_e2b import record as R
from metrix_e2b import stops as STP
from metrix_e2b import synthetic as SYN
from metrix_e2b import train as T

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
        """Run.acquisition_check's record without a model: the batch groups of pipeline.check_groups, one made-up
        question per group; the designed values of the scored batches (0 for fixed checks)."""
        kind = event["check_kind"]
        groups = P.check_groups(spec, kind, self.eval_batches)
        if spec.fixed_checks is None:
            d = dict(zip(("acq1", "acq2"), self.designed.values(spec.stage, spec.seed, event["step"])))
        else:
            d = {"acq1": Fraction(0), "acq2": Fraction(0)}
        rec = {"check_kind": kind, "batches": list(groups), "scores": {}, "_qa": {}}
        for b, facts in groups.items():
            scores = [-1.0, -2.0, -3.0, -4.0]
            if spec.stage == "Z" and (spec.seed, "ii") in self.z_fail and b == "batch2":
                scores = [-1.0, -2.0, -3.0, -4.5]
            rec[P.BATCH_KEY[b]] = d[P.BATCH_KEY[b]]
            rec["_qa"][b] = [{"fact_id": facts[0], "template_id": "t-1", "scores": scores}]
        return rec

    def save_and_evaluate(self, event, run, evaluations, timing):
        q = event["step"]
        evaluations[q] = {"scenario": True}
        return {"checkpoint": {"step": q, "state_sha256": sha_of("%s@%d" % (run, q)), "name": T.checkpoint_name(run, q),
                               "path": str(self.ckpt_dir / T.checkpoint_name(run, q)), "bytes": 1}}

    def summary(self, ev, split="DEV"):
        return {"acq1": Fraction(0), "acq2": Fraction(0)}, None


def replay_train_stage(model, seqs, spec, contract, mode, device, a0, on_event, base=None, anchors=None, **kw):
    """train.train_stage without training: the check schedule (train.CheckSchedule) and the production
    train.checks_after_step replayed on the designed values (module docstring)."""
    sched = T.CheckSchedule(contract.checks, spec.number, spec.steps, a0, fixed=spec.fixed_checks,
                            forced=spec.forced_fine)
    res = T.StageResult(spec=spec, mode=mode.name, a0=a0)

    def event(kind, s, **extra):
        rec = dict(extra, kind=kind, step=s)
        rec.update(on_event(dict(extra, kind=kind, spec=spec, step=s, model=model)) or {})
        rec["event_seconds"] = 0.0
        return rec

    for s in range(1, spec.steps + 1):
        res.steps_run = s
        if T.checks_after_step(sched, spec, s, event, res.checks, res.events):
            break
    if spec.fixed_checks is None:
        if not sched.stopped:
            raise AssertionError("%s: the replay ended without the stop of protocol 6.3" % spec.run)
        res.switch_step = sched.switch_step
        res.s_star, res.outcome = sched.s_star, sched.outcome
    res.stop_step = res.steps_run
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
    # the designed schedule (E2B protocol 6.2, 6.3): F stage 1 coarse checks 6 (88 < 96) and 12 (112 >= 96: switch),
    # per-step checks 13..32 (4q + 64 >= 192 first at 32: s*, REACHED), the other-batch scoring at 32
    f1 = r.runs["F-stage1-101"]
    kinds = [(c["step"], c["check_kind"]) for c in f1["content"]["checks"]]
    assert kinds == [(6, T.COARSE), (12, T.COARSE)] + [(q, T.FINE) for q in range(13, 33)] + [(32, T.OTHER)]
    assert f1["steps"] == 32
    st = f1["content"]["stop"]
    assert (st["switch_step"], st["s_star"], st["a_s_star"], st["outcome"]) == (12, 32, Fraction(192, 240), T.REACHED)
    assert st["end_check"]["composed_of"] == [T.FINE, T.OTHER] and st["end_check"]["step"] == 32
    # every check scores its batch groups (P1): coarse both, per-step the target, the other-batch scoring the other
    assert [c["batches"] for c in f1["content"]["checks"][:3]] == [["batch1", "batch2"]] * 2 + [["batch1"]]
    assert f1["content"]["checks"][-1]["batches"] == ["batch2"]
    assert all("acq2" not in c for c in f1["content"]["checks"] if c["check_kind"] == T.FINE)
    assert r.runs["A-stage1-101"]["steps"] == 31 and r.runs["A-stage1-101"]["content"]["stop"]["switch_step"] == 12
    for key, steps in (("F-seq", 19), ("F-rep4", 26), ("F-rep1", 22), ("A-seq", 19)):
        e = r.runs["%s-101" % key]
        assert e["steps"] == steps and e["content"]["stop"]["switch_step"] == 6, key
    fc = r.runs["F-cons-101"]
    assert fc["steps"] == 12 and fc["content"]["stop"]["switch_step"] == 0          # a_0 139/240 >= 48/240
    assert [c["check_kind"] for c in fc["content"]["checks"]] == [T.FINE] * 12 + [T.OTHER]
    # stage-2 / 3 starts read the end-point check: F-seq's a_0 = Acq2 of F stage 1's other-batch scoring (40/240),
    # F-cons's a_0 = Acq1 of F-seq's other-batch scoring (196 - 3 x 19 = 139)
    assert r.runs["F-seq-101"]["content"]["start"]["a0"] == Fraction(40, 240)
    assert fc["content"]["start"]["a0"] == Fraction(139, 240)
    assert r.forgetting["holds"] and r.forgetting["mean"] == Fraction(53, 240)
    # every start was checked (E2, E3) and holds
    assert r.equality and all(x["holds"] for x in r.equality)
    assert all(record_written(r, n) for n in ALL_RUNS)


def test_scenario_02_f_stage1_seed_never_st23(run_scenario):
    r, stop, rec = run_scenario({("F-stage1", 202): never(100, 40)})
    assert stop is not None and stop.stop == "ST23" and stop.status == "NOT_REACHED"
    assert stop.stop_step == 4
    assert sorted(r.runs) == ["F-stage1-101", "F-stage1-202", "Z-101"]
    e = r.runs["F-stage1-202"]
    assert e["outcome"] == T.NEVER and e["steps"] == 160 and e["end"] is None       # S_max 160, no checkpoint
    assert e["content"]["stop"]["switch_step"] == 0                                 # a_0 100/240 >= 96/240
    assert [c["step"] for c in e["content"]["checks"]] == list(range(1, 161))       # no extra check at S_max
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
    assert r.forgetting["mean"] == Fraction(-4, 240) and not r.forgetting["holds"]   # 192 - 196
    assert all(r.runs["F-seq-%d" % s]["outcome"] == T.REACHED for s in SEEDS)
    later = [n for n in ALL_RUNS if n.split("-")[0] + "-" + n.split("-")[1] in ("F-rep4", "F-rep1", "F-cons",
                                                                               "A-stage1", "A-seq")]
    assert not_run(rec) == sorted(later)
    assert rec["early_stop"]["final_status"] == "NO_FORGETTING" and rec["test_checkpoints"] == []
    assert [s for s, _ in r.segments] == r.entered == ["1", "2", "3", "8"]


def test_scenario_05_f_seq_coarse_jump_st26(run_scenario):
    r, stop, rec = run_scenario({("F-seq.stage2", 101): lambda q: (196 - 3 * q, 240)})
    assert stop is not None and stop.stop == "ST26" and stop.status == "NOT_REACHED"
    e = r.runs["F-seq-101"]
    assert e["outcome"] == T.COARSE_JUMP and e["steps"] == 6 and e["end"] is not None   # saved (protocol 6.3 item 3)
    assert e["evaluation"] is not None and e["content"]["stop"]["s_star"] is None
    assert e["content"]["stop"]["end_check"]["composed_of"] == [T.COARSE]
    assert {"F-seq-202", "F-seq-303", "F-rep4-101", "A-seq-303"} <= set(not_run(rec))
    assert all(x["trigger"]["run"] == "F-seq-101" and x["trigger"]["reason"] == T.COARSE_JUMP for x in rec["not_run"])
    assert rec["early_stop"]["final_status"] == "NOT_REACHED" and rec["test_checkpoints"] == []
    assert r.forgetting is None                       # ST25 is judged only after all three F-seq seeds


def test_scenario_06_f_rep1_middle_seed_never(run_scenario):
    r, stop, rec = run_scenario({("F-rep1.stage2", 202): never(196, 40)})
    assert stop is None
    e = r.runs["F-rep1-202"]
    assert e["outcome"] == T.NEVER and e["steps"] == 150 and e["content"]["stop"]["switch_step"] is None
    assert [c["step"] for c in e["content"]["checks"]] == list(range(6, 151, 6))      # coarse only: 40 < 48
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
    e = r.runs["F-cons-101"]
    assert e["outcome"] == T.NEVER and e["steps"] == 60 and e["content"]["stop"]["switch_step"] == 0
    assert not_run(rec) == ["F-cons-202", "F-cons-303"]
    assert comparable(rec)["F-cons"] is False and comparable(rec)["A-seq"] is True
    assert all("A-seq-%d" % s in r.runs for s in SEEDS) and len(rec["test_checkpoints"]) == 18


def test_scenario_09_a_stage1_seed_not_reached(run_scenario):
    r, stop, rec = run_scenario({("A-stage1", 303): never(100, 40)})
    assert stop is None
    assert r.runs["A-stage1-303"]["outcome"] == T.NEVER and r.runs["A-stage1-303"]["steps"] == 160
    assert not_run(rec) == ["A-seq-303"]
    assert rec["not_run"][0]["trigger"]["run"] == "A-stage1-303"
    c = comparable(rec)
    assert c["A-stage1"] is False and c["A-seq"] is False
    assert not {k for k, _ in uses_of(rec)} & {"A-seq", "A-stage1"}
    assert len(rec["test_checkpoints"]) == 15
    assert rec["statuses"]["A-seq"]["seeds"]["303"]["status"] == "NOT_REACHED"


def test_scenario_10_f_stage1_coarse_jump_st23(run_scenario):
    """COARSE_JUMP, consequence 1 (E2B protocol 6.3 item 3): F stage 1 -> ST23."""
    r, stop, rec = run_scenario({("F-stage1", 202): lambda q: (64 if q < 6 else 200, 40)})
    assert stop is not None and stop.stop == "ST23" and stop.status == "NOT_REACHED"
    e = r.runs["F-stage1-202"]
    assert e["outcome"] == T.COARSE_JUMP and e["status"] == "NOT_REACHED" and e["steps"] == 6
    assert e["end"] is not None and e["evaluation"] is not None                    # saved and evaluated as usual
    assert [(c["step"], c["check_kind"]) for c in e["content"]["checks"]] == [(6, T.COARSE)]   # no other scoring
    assert e["content"]["stop"]["a_stop"] == Fraction(200, 240) and e["content"]["stop"]["s_star"] is None
    for x in rec["not_run"]:
        assert x["stop"] == "ST23" and x["trigger"]["run"] == "F-stage1-202" and x["trigger"]["reason"] == T.COARSE_JUMP
    assert rec["test_checkpoints"] == [] and rec["early_stop"]["stop"] == "ST23"


def test_scenario_11_f_rep4_middle_seed_coarse_jump_early_end(run_scenario):
    """COARSE_JUMP, consequence 3 (E2B protocol 6.3 item 3): another arm -> its early end; its checkpoint is saved and
    evaluated but not compared and not in the TEST list."""
    r, stop, rec = run_scenario({("F-rep4.stage2", 202): lambda q: (196, 40 if q < 6 else 200)})
    assert stop is None
    e = r.runs["F-rep4-202"]
    assert e["outcome"] == T.COARSE_JUMP and e["steps"] == 6 and e["end"] is not None and e["evaluation"] is not None
    assert not_run(rec) == ["F-rep4-303"]
    x = rec["not_run"][0]
    assert x["stop"] is None and x["trigger"]["run"] == "F-rep4-202" and x["trigger"]["reason"] == T.COARSE_JUMP
    assert rec["early_stop"]["arm_early_end"][0]["arm"] == "F-rep4"
    c = comparable(rec)
    assert c["F-rep4"] is False and all(v for k, v in c.items() if k != "F-rep4")
    assert "F-rep4" not in {k for k, _ in uses_of(rec)}
    assert not {"F-rep4-101", "F-rep4-202"} & {t["run"] for t in rec["test_checkpoints"]}
    assert len(rec["test_checkpoints"]) == 18
