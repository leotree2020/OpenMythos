"""SANDBOX：不是证据

Tests of SB16 and of the parts SB17 shares with it (sb16_train.py, sb16_estimate.py); CPU only, no model weights.
From the repository root:
  python -m pytest -v -p no:cacheprovider metrix/sandbox/sb16/test_sb16.py
  SB16_INPUTS=<inputs directory> python -m pytest ...      also the small-model training tests (the tokenizer and
                                                           SB3's synthetic data; a random small model)
(the smoke-output tests read metrix/sandbox/sb16/smoke*/ when present).

OWNER_MESSAGE.md part E2:
- CONS's stream: each step 6 batch-1 rows then 6 batch-2 rows; each batch's order is E2B's own stream of the seed
  (the batch-1 stream that F-stage1 takes 8 at a time, the batch-2 stream that F-rep4's stage 2 takes 4 at a time);
  every round of 20 steps is a permutation of the 120 rows, another one each round; reproducible; fixed values
  (the first step and the sha256 of all 300 steps, seeds 101 and 202);
- CONS's check and stop rule, every branch: both batches at 0.40 before the 3-step checks (one is not enough), both
  at 0.80 before the stop (one is not enough), REACHED, COARSE_JUMP, the cap (NEVER: the point is the cap step, which
  has a check), never back to the 6-step checks, the values exactly on the lines, a_0;
- DIRECT's replay (sb16_train.train_f without checks) equals metrix_e2b.train.train_stage step by step, both stages
  (state_sha256 after every step, rows, lr, ce, loss, gradient norm); CONS's step equals train_stage with CONS's
  parts; CONS's checks do not change the training; the stop and the cap on a small model;
- B2: E2B's DEV run records hold the stop steps and the end point's per-fact Scores (e2b_reference on the real
  records) and what happens when a record lacks a part; the comparison of B1 (equal, a differing fact, a differing
  value); a seed whose replay differs is REPLAY_MISMATCH, still measured, missing for SB17;
- no Metrix TEST file: the SB16 / SB17 sources name none (static scan, SB4's patterns), the TEST guard refuses
  E2B's TEST files and lets every record SB16 / SB17 read through;
- the time rules: the simulated scenarios of the estimate (hard: the 60-minute rule cuts unit 2; soft: the 55-minute
  rule leaves unit 2 NOT_RUN), the estimate's cases, the smoke outputs when present, the analysis recomputed, the
  RUN_ON_A100.md commands.
"""
import copy
import hashlib
import json
import os
import re
import subprocess
import sys
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace

import pytest
import torch

HERE = Path(__file__).resolve().parent
SB17 = HERE.parent / "sb17"
sys.path.insert(0, str(HERE))
sys.path.insert(1, str(SB17))

import run_sb16 as RUN                          # noqa: E402  (installs SB4's TEST guard in this process)
import run_sb6 as R6                            # noqa: E402
import sb16_analysis as AN                      # noqa: E402
import sb16_estimate as EST                     # noqa: E402
import sb16_train as CT                         # noqa: E402
import sb4_limits as LM                         # noqa: E402
import sb6_data as SDD                          # noqa: E402
from metrix_e2b import contract_e2 as CE        # noqa: E402
from metrix_e2b import frozen_e2 as FE          # noqa: E402
from metrix_e2b import mode as M                # noqa: E402
from metrix_e2b import models as MD             # noqa: E402
from metrix_e2b import streams as SS            # noqa: E402
from metrix_e2b import train as T               # noqa: E402
from metrix_e2b.errors import ImplementationFail  # noqa: E402

SD = SDD.SD
INPUTS = os.environ.get("SB16_INPUTS")
needs_inputs = pytest.mark.skipif(not INPUTS, reason="SB16_INPUTS not set")
F = Fraction
SD.install_test_guard()
# SB4's static patterns (metrix/sandbox/sb4/test_sb4.py FORBIDDEN), repeated here so that this file runs alone
FORBIDDEN = (r"test_qa", r"general_test", r"d2_test", r"d1_test", r"test_details", r"test_evaluation", r"test-",
             r"test_data", r"TEST_LOAD", r"test_load", r"\bsplit=", r"split\s*=\s*['\"]", r"['\"]test['\"]",
             r"['\"]TEST['\"]", r"build_d1_test", r"build_d2_test", r"count_rows\(", r"fetch_inputs\(",
             r"check_inputs\(", r"generate\(fz", r"listdir\(", r"scandir\(", r"os\.walk", r"rglob")
MODE = M.smoke_mode(1000)


@pytest.fixture(scope="module")
def fz():
    return FE.load(SD.REPO_ROOT)


@pytest.fixture(scope="module")
def contract(fz):
    return CE.load(fz)


def test_plan(contract):
    assert RUN.check_plan(contract)
    assert RUN.UNITS == EST.ORDER["sb16"] == ("DIRECT-101", "DIRECT-202")
    assert CT.DIRECT_PARTS == {1: (("stage1", 8),), 2: (("stage2", 4), ("replay", 4))}
    assert (CT.CONS_PARTS, CT.CONS_S_MAX, CT.CONS_COARSE, CT.CONS_FINE) == ((("stage1", 6), ("stage2", 6)), 300, 6, 3)
    assert (CT.CONS_THRESHOLD, CT.CONS_STOP) == (F(2, 5), F(4, 5))
    # configuration F: the frozen values, nothing of SB16's own
    s1, s2 = CT.direct_specs(contract, 101, 65, 66)
    sc = CT.cons_spec(contract, 101)
    f1 = T.stage_spec(contract, "F-stage1", 101)
    assert (sc.learning_rate, sc.weight_decay, sc.method) == (f1.learning_rate, f1.weight_decay, "F")
    assert (s1.learning_rate, s2.learning_rate) == (f1.learning_rate, f1.learning_rate)
    assert (s1.steps, s2.steps, sc.steps, sc.target, sc.parts) == (65, 66, 300, None, CT.CONS_PARTS)
    with pytest.raises(ImplementationFail):
        CT.direct_specs(contract, 101, 0, 66)


# ------------------------------------------------------------------------------------------------ no TEST

def test_sources_name_no_test():
    hits = []
    for p in sorted(x for d in (HERE, SB17) for x in d.glob("*.py") if not x.name.startswith("test_")):
        text = p.read_text(encoding="utf-8")
        for i, ln in enumerate(text.splitlines(), 1):
            hits += [(p.name, i, pat) for pat in FORBIDDEN if re.search(pat, ln)]
        for m in re.finditer(r"evaluate_model\(([^)]*)\)", text):
            assert "parts=P.EVAL_PARTS" in m.group(1) and "split" not in m.group(1), (p.name, m.group(0))
    assert hits == []


def test_guard_refuses_a_test_file_and_lets_the_records_through():
    import run_sb17 as RUN17
    import sb17_analysis as AN17
    for name in SD.TEST_GUARD_NAMES:
        p = SD.E2B_RESULTS / name
        if p.exists():
            before = len(SD._GUARD["refused"])
            with pytest.raises(PermissionError, match="SB4 TEST guard"):
                open(p, "rb").close()
            assert SD._GUARD["refused"][before:] == [str(p)]
    AN17.allow_rag_record()                     # adds the RAG DEV record only
    assert SD.RESULTS_ALLOWED - {AN17.RAG_RECORD} == SD.RESULTS_ALLOWED - {"rag_dev_record.json"}
    for name in SD.TEST_GUARD_NAMES:
        assert name not in SD.RESULTS_ALLOWED
    for p in RUN.RECORDS_READ + RUN17.RECORDS_READ + (EST.SB6_RESULT, EST.SB7_RESULT):
        open(p, "rb").close()


# ------------------------------------------------------------------------------------------------ CONS's stream

CONS_FIRST = {101: [("batch1", 49), ("batch1", 115), ("batch1", 117), ("batch1", 98), ("batch1", 43), ("batch1", 88),
                    ("batch2", 50), ("batch2", 100), ("batch2", 42), ("batch2", 93), ("batch2", 95), ("batch2", 34)],
              202: [("batch1", 84), ("batch1", 15), ("batch1", 66), ("batch1", 0), ("batch1", 50), ("batch1", 110),
                    ("batch2", 117), ("batch2", 69), ("batch2", 0), ("batch2", 101), ("batch2", 44), ("batch2", 26)]}
CONS_SHA = {101: "607a61b115f5985b54b57aa2780961dd115516e7b2306bd1b0de653719789d36",
            202: "6880c20c3fb68e6a72ce602f5cc4b9b7b999ce467c81d48452575d87d3f4fd2c"}


def _stream(contract, seed, parts, steps):
    st = SS.StageStreams(seed, parts, contract.streams.purposes, contract.streams.rows)
    return [st.step(s) for s in range(1, steps + 1)]


@pytest.mark.parametrize("seed", [101, 202])
def test_cons_stream(contract, seed):
    rows = [CT.cons_rows(contract, seed, s) for s in range(1, 301)]
    # fixed values, reproducible
    assert rows[0] == CONS_FIRST[seed]
    assert hashlib.sha256(json.dumps(rows).encode()).hexdigest() == CONS_SHA[seed]
    assert rows == [CT.cons_rows(contract, seed, s) for s in range(1, 301)]
    # each step: 6 batch-1 rows, then 6 batch-2 rows
    for r in rows:
        assert [b for b, _ in r] == ["batch1"] * 6 + ["batch2"] * 6
    b1 = [i for r in rows for b, i in r if b == "batch1"]
    b2 = [i for r in rows for b, i in r if b == "batch2"]
    # each batch round after round: every 20 steps one permutation of the 120 rows, another one each round
    rounds1 = [b1[k:k + 120] for k in range(0, 1800, 120)]
    rounds2 = [b2[k:k + 120] for k in range(0, 1800, 120)]
    for rr in (rounds1, rounds2):
        assert len(rr) == 15 and all(sorted(x) == list(range(120)) for x in rr)
        assert len({tuple(x) for x in rr}) == 15
    assert rounds1[0] != rounds2[0]
    # the orders are E2B's own streams of the seed: batch 1 as F-stage1 takes it 8 at a time, batch 2 as F-rep4's
    # stage 2 takes it 4 at a time
    d1 = [i for r in _stream(contract, seed, CT.DIRECT_PARTS[1], 225) for _, i in r]
    assert d1 == b1
    d2 = [i for r in _stream(contract, seed, CT.DIRECT_PARTS[2], 450) for b, i in r[:4]]
    assert d2 == b2
    assert all([b for b, _ in r] == ["batch2"] * 4 + ["batch1"] * 4
               for r in _stream(contract, seed, CT.DIRECT_PARTS[2], 3))


def test_cons_stream_differs_between_seeds(contract):
    assert CT.cons_rows(contract, 101, 1) != CT.cons_rows(contract, 202, 1)
    assert CT.sentences(CT.CONS_PARTS, 300) == {"steps": 300, "per_step": 12, "sentences": 3600, "batch1": 1800,
                                                "batch2": 1800}
    assert CT.sentences(CT.DIRECT_PARTS[1], 65) == {"steps": 65, "per_step": 8, "sentences": 520, "batch1": 520,
                                                   "batch2": 0}
    assert CT.sentences(CT.DIRECT_PARTS[2], 66) == {"steps": 66, "per_step": 8, "sentences": 528, "batch1": 264,
                                                   "batch2": 264}


# ------------------------------------------------------------------------------------------------ CONS's rule

def walk(contract, values, a0=F(1, 5), s_max=CT.CONS_S_MAX):
    """CONS's schedule over designed values {step: (Acq1, Acq2)} (default (0, 0)), as train_f drives it. Returns
    (outcome, switch step, stop step, s*, the check steps with their kinds)."""
    sched = CT.cons_schedule(contract, a0, s_max)
    checks = []
    for s in range(1, s_max + 1):
        kind = sched.kind(s)
        if kind is not None:
            a1, a2 = values.get(s, (F(0), F(0)))
            sched.record(s, kind, CT.cons_value({"acq1": F(a1), "acq2": F(a2)}))
            checks.append((s, kind))
        sched.after_step(s)
        if sched.stopped:
            return sched.outcome, sched.switch_step, s, sched.s_star, checks
    raise AssertionError("no stop")


def test_cons_rule_only_one_batch_is_not_enough(contract):
    hi, lo = F(9, 10), F(1, 10)
    # one batch at 0.90, the other at 0.10, all the way: no 3-step checks, no stop, the point is the cap step
    for vals in ((hi, lo), (lo, hi)):
        out, sw, stop, ss, checks = walk(contract, {s: vals for s in range(1, 301)})
        assert (out, sw, stop, ss) == (T.NEVER, None, 300, None)
        assert checks == [(s, T.COARSE) for s in range(6, 301, 6)] and checks[-1][0] == 300
    # 0.40 in one batch only does not start the 3-step checks; both do
    out, sw, stop, ss, checks = walk(contract, {6: (F(2, 5), F(39, 100)), 12: (F(2, 5), F(2, 5)), 15: (hi, F(79, 100)),
                                                18: (F(79, 100), hi), 21: (F(4, 5), F(4, 5))})
    assert (out, sw, stop, ss) == (T.REACHED, 12, 21, 21)
    assert checks == [(6, T.COARSE), (12, T.COARSE), (15, T.FINE), (18, T.FINE), (21, T.FINE)]


def test_cons_rule_on_the_lines(contract):
    # exactly 0.40 / 0.40 switches; exactly 0.80 / 0.80 stops; just below does neither
    assert walk(contract, {6: (F(2, 5), F(2, 5)), 9: (F(4, 5), F(4, 5))})[:4] == (T.REACHED, 6, 9, 9)
    out, sw, stop, _, checks = walk(contract, {6: (F(399, 1000), F(1)), 12: (F(799, 1000), F(1))}, s_max=12)
    # step 6: min 0.399 < 0.40, no switch; step 12: min 0.799 < 0.80, no stop (it switches: 0.799 >= 0.40)
    assert (out, sw, stop) == (T.NEVER, 12, 12) and checks == [(6, T.COARSE), (12, T.COARSE)]


def test_cons_rule_coarse_jump_and_never_back(contract):
    assert walk(contract, {12: (F(17, 20), F(4, 5))})[:4] == (T.COARSE_JUMP, None, 12, None)
    # after the switch the values fall below 0.40: still a check every 3 steps, to the cap (step 300 has a check)
    out, sw, stop, ss, checks = walk(contract, {6: (F(1, 2), F(1, 2))})
    assert (out, sw, stop, ss) == (T.NEVER, 6, 300, None)
    assert checks == [(6, T.COARSE)] + [(s, T.FINE) for s in range(9, 301, 3)] and len(checks) == 99
    # a later switch step: the cap step is still a check step
    for q in (12, 150, 294):
        assert walk(contract, {q: (F(1, 2), F(1, 2))})[4][-1] == (300, T.FINE)
    assert walk(contract, {300: (F(1, 2), F(1, 2))})[:3] == (T.NEVER, 300, 300)


def test_cons_rule_start_value(contract):
    # a_0 = min(N's Acq1, N's Acq2) = 11/48 < 0.40: the 6-step checks first
    assert CT.cons_schedule(contract, F(11, 48)).switch_step is None
    # a_0 >= 0.40 would start the 3-step checks at step 3 (E2B protocol 6.2)
    assert walk(contract, {3: (F(4, 5), F(4, 5))}, a0=F(2, 5))[:4] == (T.REACHED, 0, 3, 3)
    with pytest.raises(ImplementationFail):
        CT.cons_value({"acq1": F(1, 2)})
    with pytest.raises(ImplementationFail):
        CT.cons_value({"acq1": 0.5, "acq2": F(1, 2)})
    assert CT.cons_value({"acq1": F(1, 2), "acq2": F(1, 3)}) == F(1, 3)


@pytest.mark.parametrize("sw,stop", [(None, 12), (12, 18), (36, 90), (None, None), (6, None), (54, 132)])
def test_estimates_check_steps_are_the_schedules(contract, sw, stop):
    vals = {}
    if sw is not None:
        vals[sw] = (F(1, 2), F(1, 2))
    if stop is not None:
        vals[stop] = (F(4, 5), F(4, 5))
    out, got_sw, got_stop, _, checks = walk(contract, vals)
    assert got_sw == sw and got_stop == (stop or 300)
    assert [s for s, _ in checks] == EST.cons_checks(sw, stop)


# ------------------------------------------------------------------------------------------------ the step

@pytest.fixture(scope="module")
def tok(fz):
    if not INPUTS:
        pytest.skip("SB16_INPUTS not set")
    import sb3_data as SD3
    return SD3.load_tokenizer(fz, INPUTS)


@pytest.fixture(scope="module")
def smoke(fz, contract, tok):
    import sb3_data as SD3
    from metrix_e2b import compute as CP
    from metrix_e2b import data as D
    CP.set_determinism(contract)
    tr = contract.v1b.training
    rows, batches, _ = SD3.synthetic_data(fz, tok, tr.anchor_n_docs)
    cfg, _ = MD.smoke_config(fz, INPUTS)
    b_rows = {k: D.batch_rows(rows["train_F.jsonl"], v) for k, v in batches.items()}
    seqs = T.encode_batches(tok, b_rows, tr.endoftext_id)
    return {"cfg": cfg, "seqs": seqs, "n": len(seqs["batch1"])}


def _model(sm):
    return MD.smoke_model(sm["cfg"], "cpu")


def _e2b(contract, sm, spec, model=None):
    m, shas = model or _model(sm), []
    res = T.train_stage(m, sm["seqs"], spec, contract, MODE, "cpu", None, None, checks=False,
                        log_fn=lambda e: shas.append(T.state_sha256(m)), streams_n=sm["n"])
    return res.log, shas, m


def _mine(contract, sm, spec, model=None, **kw):
    m, shas = model or _model(sm), []
    res = CT.train_f(m, sm["seqs"], spec, contract, MODE, "cpu", log_fn=lambda e: shas.append(T.state_sha256(m)),
                     streams_n=sm["n"], **kw)
    return res["log"], shas, m, res


KEYS = ("step", "rows", "lr", "fact_tokens", "ce", "loss", "grad_norm")


@needs_inputs
def test_direct_replay_equals_e2b_train_stage_step_by_step(contract, smoke):
    """Part E2: stage 1 to its stop step, then stage 2 (on the stage-1 end model, a new optimizer) to its stop
    step: after every step the same state_sha256, rows, lr, ce, loss and gradient norm as E2B's train_stage."""
    s1, s2 = CT.direct_specs(contract, 101, 9, 7)
    log_e1, sha_e1, me = _e2b(contract, smoke, s1)
    log_e2, sha_e2, me = _e2b(contract, smoke, s2, me)
    log_m1, sha_m1, mm, _ = _mine(contract, smoke, s1)
    log_m2, sha_m2, mm, r2 = _mine(contract, smoke, s2, mm)
    assert sha_e1 == sha_m1 and sha_e2 == sha_m2 and len(set(sha_e1 + sha_e2)) == 16
    for le, lm in ((log_e1, log_m1), (log_e2, log_m2)):
        for key in KEYS:
            assert [e[key] for e in le] == [e[key] for e in lm], key
    assert len(log_m1[0]["rows"]) == 8 and {b for b, _ in log_m1[0]["rows"]} == {"batch1"}
    assert [b for b, _ in log_m2[0]["rows"]] == ["batch2"] * 4 + ["batch1"] * 4
    assert log_m2[0]["lr"] == log_m1[0]["lr"]                 # stage 2 has its own warmup
    assert (r2["steps_run"], r2["stop_step"], r2["outcome"], r2["checks"]) == (7, 7, None, [])
    assert T.state_sha256(me) == T.state_sha256(mm)


@needs_inputs
def test_cons_step_equals_e2b_train_stage_with_cons_parts(contract, smoke):
    spec = CT.cons_spec(contract, 202, steps=8)
    log_e, sha_e, _ = _e2b(contract, smoke, spec)
    log_m, sha_m, _, _ = _mine(contract, smoke, spec, step_kind=CT.STEP_KIND["CONS"])
    assert sha_e == sha_m and len(set(sha_m)) == 8
    for key in KEYS:
        assert [e[key] for e in log_e] == [e[key] for e in log_m], key
    assert [tuple(x) for x in log_m[0]["rows"]] == CT.cons_rows(contract, 202, 1, smoke["n"])
    assert [b for b, _ in log_m[0]["rows"]] == ["batch1"] * 6 + ["batch2"] * 6


def _handler(values, seen):
    def on_check(event):
        a1, a2 = values.get(event["step"], (F(0), F(0)))
        seen.append((event["step"], event["check_kind"], event["model"].training))
        return {"acq1": F(a1), "acq2": F(a2)}
    return on_check


@needs_inputs
def test_cons_training_stops_and_checks_change_nothing(contract, smoke):
    """a_0 0.20; 6: (0.30, 0.50) no switch; 12: (0.50, 0.45) switch; 15: (0.85, 0.60) no stop; 18: (0.85, 0.80)
    REACHED. The model after 18 steps with these checks = the model after 18 steps without any check."""
    vals = {6: (F(3, 10), F(1, 2)), 12: (F(1, 2), F(9, 20)), 15: (F(17, 20), F(3, 5)), 18: (F(17, 20), F(4, 5))}
    seen = []
    spec = CT.cons_spec(contract, 101)
    log, shas, m, res = _mine(contract, smoke, spec, sched=CT.cons_schedule(contract, F(1, 5)),
                              on_check=_handler(vals, seen), step_kind=CT.STEP_KIND["CONS"])
    assert (res["outcome"], res["switch_step"], res["s_star"], res["stop_step"], res["steps_run"]) == (
        T.REACHED, 12, 18, 18, 18)
    assert seen == [(6, T.COARSE, False), (12, T.COARSE, False), (15, T.FINE, False), (18, T.FINE, False)]
    assert [c["step"] for c in res["checks"]] == [6, 12, 15, 18] and res["checks"][-1]["acq2"] == F(4, 5)
    assert [c["switch_step_after"] for c in res["checks"]] == [None, 12, 12, 12]
    _, plain, m2, _ = _mine(contract, smoke, CT.cons_spec(contract, 101, steps=18), step_kind=CT.STEP_KIND["CONS"])
    assert shas == plain and T.state_sha256(m) == T.state_sha256(m2)
    assert not m.training


@needs_inputs
def test_cons_training_cap_and_coarse_jump(contract, smoke):
    seen = []
    spec = CT.cons_spec(contract, 202, steps=12)
    _, _, _, res = _mine(contract, smoke, spec, sched=CT.cons_schedule(contract, F(1, 5), 12),
                         on_check=_handler({6: (F(9, 10), F(1, 10)), 12: (F(9, 10), F(39, 100))}, seen))
    assert (res["outcome"], res["stop_step"], res["s_star"], res["switch_step"]) == (T.NEVER, 12, None, None)
    assert res["checks"][-1]["step"] == 12                    # the cap step's check is the end point's scoring
    _, _, _, res = _mine(contract, smoke, CT.cons_spec(contract, 202), sched=CT.cons_schedule(contract, F(1, 5)),
                         on_check=_handler({6: (F(9, 10), F(4, 5))}, seen))
    assert (res["outcome"], res["stop_step"], res["steps_run"]) == (T.COARSE_JUMP, 6, 6)


@needs_inputs
def test_train_f_refusals(contract, smoke):
    spec = CT.cons_spec(contract, 101, steps=2)
    with pytest.raises(ImplementationFail, match="come together"):
        CT.train_f(_model(smoke), smoke["seqs"], spec, contract, MODE, "cpu", sched=CT.cons_schedule(contract, F(0)),
                   streams_n=smoke["n"])
    with pytest.raises(ImplementationFail, match="GPU"):
        CT.train_f(_model(smoke), smoke["seqs"], spec, contract, M.FORMAL_MODE, "cpu", streams_n=smoke["n"])

    def bad(event):                                           # a check that touches a parameter is refused
        with torch.no_grad():
            next(event["model"].parameters()).add_(1.0)
        return {"acq1": F(0), "acq2": F(0)}
    with pytest.raises(ImplementationFail, match="changed a parameter"):
        CT.train_f(_model(smoke), smoke["seqs"], CT.cons_spec(contract, 101, steps=6), contract, MODE, "cpu",
                   sched=CT.cons_schedule(contract, F(0), 6), on_check=bad, streams_n=smoke["n"])


# ------------------------------------------------------------------------------------------------ B2, B1

E2B_EXPECT = {101: (65, 66, F(109, 120), F(193, 240)), 202: (67, 63, F(11, 12), F(13, 16))}


@pytest.mark.parametrize("seed", [101, 202])
def test_e2b_records_hold_what_the_replay_needs(seed):
    ref = RUN.e2b_reference(seed)
    stop1, stop2, a1, a2 = E2B_EXPECT[seed]
    assert (ref["stop1"], ref["stop2"], ref["end"]["acq1"], ref["end"]["acq2"]) == (stop1, stop2, a1, a2)
    assert ref["end"]["step"] == stop2 and ref["end"]["composed_of"] == [T.FINE, T.OTHER]
    sc = ref["end"]["scores"]
    assert len(sc) == 240 and all(type(v) is F for v in sc.values())      # 120 DEV learned facts per batch
    # the per-fact Scores give the record's Acq1 and Acq2 back
    n = json.loads((SD.E2B_RESULTS / "n_dev_record.json").read_text(encoding="utf-8"))
    assert set(sc) <= set(n["units"]["scores"])
    assert ref["device_name"] == "NVIDIA A100 80GB PCIe" and len(ref["state_sha256"]) == 64
    assert (ref["stop1"] + ref["stop2"]) * 8 == {101: 1048, 202: 1040}[seed]


def test_references_formal_has_no_lack():
    refs, lacks = RUN.references_formal(None)
    assert lacks == [] and sorted(refs) == [101, 202]


def _copies(tmp_path, monkeypatch, change):
    recs = {}
    for n, src in RUN.E2B_RECORDS[101].items():
        rec = json.loads(src.read_text(encoding="utf-8"))
        change(n, rec)
        p = tmp_path / src.name
        p.write_text(json.dumps(rec), encoding="utf-8")
        recs[n] = p
    monkeypatch.setattr(RUN, "E2B_RECORDS", {101: recs, 202: RUN.E2B_RECORDS[202]})


def _no_scores(n, rec):
    if n == 2:
        rec["checks"][-1].pop("scores")


def _no_stop(n, rec):
    if n == 1:
        rec["stop"]["outcome"] = "NEVER"


def _other_start(n, rec):
    if n == 2:
        rec["start"]["state_sha256"] = "0" * 64


def _other_parts(n, rec):
    if n == 2:
        rec["parts"] = [["stage2", 8]]


def _fewer_facts(n, rec):
    if n == 2:
        rec["checks"][-1]["scores"].popitem()


@pytest.mark.parametrize("change,match", [(_no_scores, "no per-fact Scores"), (_no_stop, "no stop step"),
                                          (_other_start, "did not start from"), (_other_parts, "parts")])
def test_a_record_that_lacks_a_part_is_reported(tmp_path, monkeypatch, change, match):
    _copies(tmp_path, monkeypatch, change)
    with pytest.raises(RUN.RecordLacks, match=match):
        RUN.e2b_reference(101)
    refs, lacks = RUN.references_formal(None)
    assert sorted(refs) == [202] and [s for s, _ in lacks] == [101]


def test_the_scored_facts_must_be_the_evaluated_ones(tmp_path, monkeypatch):
    ref = RUN.e2b_reference(101)
    facts = sorted(ref["end"]["scores"])
    batches = {"batch1": facts[:100], "batch2": facts[100:]}
    assert RUN.e2b_reference(101, batches)["stop1"] == 65
    _copies(tmp_path, monkeypatch, _fewer_facts)
    with pytest.raises(RUN.RecordLacks, match="cover"):
        RUN.e2b_reference(101, batches)


def test_replay_compare():
    want = {"step": 66, "acq1": F(1, 2), "acq2": F(1, 3), "scores": {"a": F(1), "b": F(0), "c": F(1, 2)}}
    end = {"step": 66, "acq1": F(1, 2), "acq2": F(1, 3), "scores": {"a": "1", "b": "0", "c": "1/2"}}
    cmp = RUN.replay_compare(end, want)
    assert cmp["equal"] and cmp["differing_facts"] == [] and cmp["facts"] == 3
    cmp = RUN.replay_compare(dict(end, scores={"a": "1", "b": "1/2", "c": "1/2"}), want)
    assert not cmp["equal"] and cmp["differing_facts"] == ["b"]
    assert cmp["differences"] == {"b": {"replay": F(1, 2), "e2b": F(0)}}
    assert not RUN.replay_compare(dict(end, acq2=F(1, 4)), want)["equal"]
    assert not RUN.replay_compare(dict(end, step=65), want)["equal"]
    assert not RUN.replay_compare(dict(end, scores={"a": "1", "b": "0"}), want)["equal"]
    # the smoke's designed values are set aside: the measured ones are compared
    smoke_end = dict(end, acq1=F(17, 20), acq1_measured=F(1, 2), acq2=F(4, 5), acq2_measured=F(1, 3))
    assert RUN.replay_compare(smoke_end, want)["equal"]


class FakeClock:
    def __init__(self):
        self.t = 0.0

    def now(self):
        return self.t


def _ref(seed=101):
    return {"seed": seed, "stop1": 9, "stop2": 7, "outcome1": "REACHED", "outcome2": "REACHED",
            "end": {"step": 7, "acq1": F(1, 2), "acq2": F(1, 3), "scores": {"a": F(1), "b": F(0)},
                    "composed_of": ["fine", "other"]},
            "state_sha256": "e" * 64, "device_name": "dev", "full_evaluation": None, "records": {}}


def _ctx(contract, clock=None):
    c = clock or FakeClock()
    g = LM.Guard(EST.FIRST_ESTIMATE, "SB16", now=c.now, watchdog=False)
    g.start()
    logs = []
    return SimpleNamespace(contract=contract, guard=g, memory=LM.Memory("cpu"), device="cpu", mode=MODE,
                           seqs={"batch1": [[1]] * 3, "batch2": [[1]] * 3}, log=logs.append, write=None, logs=logs,
                           shared={"references": {101: _ref(101), 202: _ref(202)}})


@pytest.fixture
def fakes(monkeypatch):
    calls = {"train": [], "measure": 0, "scores": {"a": F(1), "b": F(0)}}

    class Model:
        pass
    monkeypatch.setattr(R6, "load_n", lambda ctx, op, out: Model())

    def train(model, seqs, spec, contract, mode, device, **kw):
        calls["train"].append((spec.stage, spec.steps, tuple(spec.parts), kw.get("sched"), kw["step_kind"]))
        return {"steps_run": spec.steps, "fact_tokens": 1, "wall_seconds": 0.0, "trainable": 1, "log": []}
    monkeypatch.setattr(CT, "train_f", train)
    monkeypatch.setattr(R6, "score_both", lambda ctx, spec, model, step, op, out: {
        "acq1": F(1, 2), "acq2": F(1, 3), "scores": dict(calls["scores"])})
    monkeypatch.setattr(T, "state_sha256", lambda m: "e" * 64)

    def measure(ctx, model, out, op):
        calls["measure"] += 1
        out["evaluation"] = {"summary": {"acq1": "1/2", "acq2": "1/3"}}
    monkeypatch.setattr(R6, "measure", measure)
    return calls


def test_unit_replays_both_stages_without_checks_then_compares_then_measures(contract, fakes):
    ctx, out = _ctx(contract), {}
    RUN.unit_seed(ctx, out, 101)
    assert fakes["train"] == [("F-stage1", 9, (("stage1", 8),), None, "step_F8"),
                              ("F-rep4.stage2", 7, (("stage2", 4), ("replay", 4)), None, "step_F8")]
    assert out["status"] == "DONE" and out["compare"]["equal"] and fakes["measure"] == 1
    assert out["steps_run"] == 16 and [s["sentences"]["sentences"] for s in out["stages"]] == [72, 56]
    assert out["state_sha256"]["equal"] is True
    f17 = AN.for_sb17({"units": [out]})["seeds"]["101"]
    assert f17["missing"] is False and f17["why"] is None and f17["replay_equal"] is True
    assert (f17["stop1"], f17["stop2"], f17["trained"]["sentences"]) == (9, 7, 128)


def test_a_replay_that_differs_is_recorded_as_missing_and_still_measured(contract, fakes):
    fakes["scores"] = {"a": F(1), "b": F(1, 2)}
    ctx, out = _ctx(contract), {}
    RUN.unit_seed(ctx, out, 202)
    assert out["status"] == RUN.REPLAY_MISMATCH and out["compare"]["differing_facts"] == ["b"]
    assert fakes["measure"] == 1 and out["evaluation"] is not None
    f17 = AN.for_sb17({"units": [out]})["seeds"]["202"]
    assert f17["missing"] is True and "REPLAY_MISMATCH" in f17["why"] and f17["differing_facts"] == ["b"]


def test_a_replay_of_another_length_is_an_error(contract, fakes, monkeypatch):
    monkeypatch.setattr(CT, "train_f", lambda model, seqs, spec, contract, mode, device, **kw: {
        "steps_run": spec.steps - 1, "fact_tokens": 1, "wall_seconds": 0.0, "trainable": 1, "log": []})
    ctx, out = _ctx(contract), {}
    with pytest.raises(ImplementationFail, match="replay ran"):
        RUN.unit_seed(ctx, out, 101)
    assert out["status"] == "ERROR" and AN.for_sb17({"units": [out]})["seeds"]["101"]["missing"] is True


def test_time_limit_in_the_replay_cuts_the_unit(contract, fakes, monkeypatch):
    def train(model, seqs, spec, contract, mode, device, **kw):
        kw["progress"]["trained"] = 4
        raise LM.TimeLimit("step not started")
    monkeypatch.setattr(CT, "train_f", train)
    ctx = _ctx(contract)
    units_out = []
    end = R6.run_units(ctx, units_out, [("DIRECT-101", lambda c, o: RUN.unit_seed(c, o, 101)),
                                        ("DIRECT-202", lambda c, o: RUN.unit_seed(c, o, 202))])
    assert [u["status"] for u in units_out] == ["CUT", "NOT_RUN"] and end.startswith("time limit during DIRECT-101")
    assert units_out[0]["steps_run"] == 4 and fakes["measure"] == 0
    f17 = AN.for_sb17({"units": units_out})["seeds"]
    assert f17["101"]["missing"] and f17["202"]["missing"] and not f17["101"]["trained_to_stop"]


# ------------------------------------------------------------------------------------------------ time rules

@pytest.mark.parametrize("run", ["sb16", "sb17"])
@pytest.mark.parametrize("name", ["hard", "soft"])
def test_simulated_scenarios(run, name):
    rows, end = EST.simulate(EST.sim_ops(run, name), run)
    assert {r["model"]: r["status"] for r in rows} == EST.SIM_EXPECT[run][name]
    assert [r["status"] for r in rows] == ["DONE", "CUT" if name == "hard" else "NOT_RUN"]
    if name == "hard":
        # unit 1 ends before 55 minutes, so unit 2 starts and the 60-minute rule cuts it before an operation
        assert rows[0]["end_clock"] < 3300 and end <= 3600 and "not started" in rows[1]["stop"]
    else:
        assert rows[0]["end_clock"] >= 3300 and rows[1]["done_ops"] == 0


def test_estimate_cases():
    m, src = EST.measured()
    assert set(src) == set(m)
    assert EST.direct_stops() == {101: (65, 66), 202: (67, 63)}
    for case in ("EXPECTED", "SLOW"):
        for run in ("sb16", "sb17"):
            rows, end = EST.simulate(EST.run_ops(run, case, m), run)
            assert [r["status"] for r in rows] == ["DONE", "DONE"] and end < 3300, (run, case)
    assert EST.cons_schedules("EXPECTED") == {101: (36, 90), 202: (36, 87)}
    assert EST.cons_schedules("LATEST") == {101: (36, None), 202: (36, None)}
    rows, _ = EST.simulate(EST.run_ops("sb17", "LATEST", m), "sb17")
    assert [r["status"] for r in rows] == ["DONE", "CUT"]            # reported: a seed at the cap does not fit twice
    one = EST.run_ops("sb17", "LATEST", m)["CONS-101"]
    assert sum(1 for o in one if o[0] == "step_F12") == 300
    assert sum(1 for o in one if o[0] == "check_coarse") == len(EST.cons_checks(36, None)) == 6 + 88
    assert "CONS step cap 300 ->" in EST.suggest("sb17", "LATEST", m)
    for kind in ("step_F8", "step_F12", "check_coarse", "evaluation", "d2prime", "gen_gsm8k", "gen_ifeval", "load",
                 "verify_n", "check_end", "state_sha"):
        assert EST.FIRST_ESTIMATE[kind] > 0
    assert set(EST.SIM_COSTS["sb16"]["hard"]) == set(EST.FIRST_ESTIMATE)


def test_guard_stops_a_step_that_would_end_after_the_limit(contract):
    clock = FakeClock()
    g = LM.Guard(EST.FIRST_ESTIMATE, "SB16", now=clock.now, watchdog=False)
    g.start()
    clock.t = 3595.0
    with pytest.raises(LM.TimeLimit):
        with LM.operation(g, LM.Memory("cpu"), {}, {})("step_F12", "a step"):
            pass
    clock.t = 3301.0
    assert not g.may_start_run()
    clock.t = 3299.0
    assert g.may_start_run()


# ------------------------------------------------------------------------------------------------ outputs

def _load(p):
    if not p.exists():
        pytest.skip("no smoke output %s" % p)
    return json.loads(p.read_text(encoding="utf-8"))


def test_smoke_output_when_present():
    p = RUN.SMOKE_DIR / RUN.RESULT_JSON
    res = _load(p)
    assert p.read_text(encoding="utf-8").split("\n", 2)[1].strip() == '"label": "SANDBOX：不是证据",'
    assert (RUN.SMOKE_DIR / RUN.SUMMARY_MD).read_text(encoding="utf-8").startswith("SANDBOX：不是证据\n")
    assert res["smoke"] and res["exit_code"] == 0 and res["test_guard_refused"] == []
    assert [u["status"] for u in res["units"]] == ["DONE", "DONE"]
    for u in res["units"]:
        stop1, stop2 = RUN.SMOKE_STOPS[u["seed"]]
        assert [s["steps_run"] for s in u["stages"]] == [stop1, stop2] and u["compare"]["equal"]
        assert u["compare"]["differing_facts"] == [] and u["state_sha256"]["equal"] and "checks" not in u
        assert all(len(e["rows"]) == 8 for s in u["stages"] for e in s["log"])
        assert {"train", "compare", "evaluation", "d2prime", "gsm8k", "ifeval"} <= set(u["parts_done"])
        assert set(u["seconds"]) >= {"load", "step_F8", "check_end", "state_sha", "evaluation", "d2prime",
                                     "gen_gsm8k", "gen_ifeval"}
    f17 = res["for_sb17"]
    assert f17["seeds"]["101"]["missing"] is False and f17["seeds"]["202"]["missing"] is False
    assert f17["rulers"] == res["rulers"] and f17["device"] == res["device"]
    now = {"%s/%s" % (q.parent.name, q.name): hashlib.sha256(q.read_bytes()).hexdigest()
           for d in RUN.CODE_DIRS + RUN.EXTRA_CODE_DIRS for q in sorted(d.glob("*.py"))
           if not q.name.startswith("test_")}
    assert {k: res["code_sha256"][k] for k in now} == now, "run the SB16 smoke again after a code change"


@pytest.mark.parametrize("name", ["hard", "soft"])
def test_sim_smoke_outputs_when_present(name):
    res = _load(RUN.SIM_DIR / name / RUN.RESULT_JSON)
    assert {x["name"]: x["status"] for x in res["units"]} == EST.SIM_EXPECT["sb16"][name]
    _, end = EST.simulate(EST.sim_ops("sb16", name), "sb16")
    assert res["gpu_seconds"] == pytest.approx(end)
    assert res["for_sb17"]["seeds"]["202"]["missing"] is True and res["for_sb17"]["seeds"]["101"]["missing"] is False


def test_analysis_script_recomputes_the_smoke_outputs():
    for d in (RUN.SMOKE_DIR, RUN.SIM_DIR / "hard", RUN.SIM_DIR / "soft"):
        p = d / RUN.RESULT_JSON
        if not p.exists():
            pytest.skip("no smoke output %s" % p)
        got = subprocess.run([sys.executable, str(HERE / "sb16_analysis.py"), str(p)], cwd=str(SD.REPO_ROOT),
                             capture_output=True, text=True, env={k: v for k, v in os.environ.items()
                                                                   if k != "PYTHONPATH"})
        assert got.returncode == 0 and "RESULT: PASS" in got.stdout, got.stdout + got.stderr


def test_summary_renders_from_the_json():
    res = _load(RUN.SMOKE_DIR / RUN.RESULT_JSON)
    an = res.pop("analysis")
    assert AN.summary_md(res, an, res["smoke"]) == (RUN.SMOKE_DIR / RUN.SUMMARY_MD).read_text(encoding="utf-8")
    bad = copy.deepcopy(res)
    bad["units"][1]["status"], bad["units"][1]["compare"]["equal"] = AN.REPLAY_MISMATCH, False
    bad["units"][1]["compare"]["differing_facts"] = ["f1"]
    text = AN.summary_md(bad, AN.analyze(bad), None)
    assert "REPLAY_MISMATCH" in text and "f1" in text


def check_manual(p, extra=()):
    """The checks both RUN_ON_A100.md files share (test_sb17.py calls this too)."""
    text = p.read_text(encoding="utf-8")
    assert text.startswith(SD.SANDBOX_LABEL)
    assert 'git config user.name "leotree2020"' in text and 'git config user.email "useki303@gmail.com"' in text
    table = dict(re.findall(r"^\| `(metrix/[^`]+\.json)` \|[^|]*\| `([0-9a-f]{64})` \|$", text, flags=re.M))
    assert table
    for path, sha in table.items():
        assert hashlib.sha256((SD.REPO_ROOT / path).read_bytes()).hexdigest() == sha, path
    for block in re.findall(r"```bash\n(.*?)```", text, flags=re.S):
        for bad in ("<", "TODO", "XXX", "$YOUR", "..."):
            assert bad not in block.replace("<<'EOF'", "").replace("2>&1", "").replace("< /dev/null", ""), (
                bad, block[:80])
    assert "--force" not in text and "push -f" not in text and "--tags" not in text
    for s in ("run_commit=", "ancestor=0", "other_paths=1", "code_changed=0", "不得删除", "5e80689") + tuple(extra):
        assert s in text, s
    return text


def test_run_on_a100_commands():
    p = HERE / "RUN_ON_A100.md"
    if not p.exists():
        pytest.skip("RUN_ON_A100.md not written yet")
    text = check_manual(p, ("run_sb16.py --inputs", "sb16_analysis.py", "sb16_estimate.py"))
    assert "--smoke" not in "".join(re.findall(r"```bash\n(.*?)```", text, flags=re.S))
