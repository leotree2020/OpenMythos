"""The equality tests of the Owner's implementation task, part C4, on a random small model of the protocol's class
(no weights, the CPU; train.train_stage itself, not a replay):

  E1   a stage trained with checks equals, tensor by tensor (torch.equal), the same stage trained without checks
       (protocol 6.1, 7 E1: a check changes no parameter, optimizer state or random stream; the check here scores the
       model as the acquisition check does, in eval mode without gradients)
  E2   a saved checkpoint reloaded has the saved state_sha256 and equal tensors
  E4   shared stage 1 (protocol 7): F-seq and F-rep4 stage 2 started from the one saved and reloaded F stage-1
       checkpoint equal, tensor by tensor, the same stage 2 after training stage 1 from scratch in memory (no save)
  Z    Z (protocol 8): F-seq stage 2's stream and procedure at learning rate 0 for 30 steps (coarse checks 6, 12, 18)
       leaves every tensor equal to its start (condition (i))
  C4 (4) (E2B, original message part C item 4 (4)): a stage trained with per-step checks equals, tensor by tensor, the
       same stage trained without checks for the same number of steps: (a) the decision schedule of E2B protocol 6.2,
       6.3 (coarse check 6 >= T: per-step checks 7, 8, 9, 10; s* = 10 with the other-batch scoring, REACHED),
       against 10 steps without checks; (b) a_0 >= T: per-step checks from step 1 to S_max (NEVER); (c) the GPU trial's
       schedule (coarse 6, 12 and forced per-step checks 7-11, E1 of segment T) against its E1 rerun without checks
The stages are shortened (12 steps; checks 6 and 12 unless stated); the streams, the optimizer, the warm-up and the
precision are the protocol's. The training sequences are random token ids (no data).
"""
import dataclasses
import random
from fractions import Fraction

import pytest
import torch

from conftest import tiny_model
from metrix_e2b import compute as CP
from metrix_e2b import mode as M
from metrix_e2b import train as T

SMOKE = M.smoke_mode(2)


@pytest.fixture(scope="module", autouse=True)
def determinism(contract):
    CP.set_determinism(contract)


@pytest.fixture(scope="module")
def seqs(contract):
    """Random training sequences: 120 per batch, 6 to 10 token ids each, ending in <|endoftext|> (protocol 2.3)."""
    rnd = random.Random(20261206)
    eot = contract.v1b.training.endoftext_id
    return {b: [[rnd.randrange(1000, 150000) for _ in range(rnd.randrange(5, 10))] + [eot]
                for _ in range(contract.streams.rows)] for b in ("batch1", "batch2")}


def short(contract, key, seed=101, fixed=(6, 12)):
    return dataclasses.replace(T.stage_spec(contract, key, seed, run="test-%s" % key), steps=12, fixed_checks=fixed)


def check_handler(probe, values=None):
    """An on_event of a check: score the model once on `probe` in eval mode (as the acquisition check does).
    `values`: step -> (Acq1, Acq2) for a decision schedule (default 0); a "stop" event (REACHED, COARSE_JUMP) is
    acknowledged without a save (the save is not a training step)."""
    def on_event(event):
        if event["kind"] == "stop":
            return {"saved": False}
        model = event["model"]
        logits = model(input_ids=probe).logits
        a1, a2 = values(event["step"]) if values is not None else (Fraction(0), Fraction(0))
        return {"probe_sum": float(logits.float().sum()), "acq1": a1, "acq2": a2}
    return on_event


def train(model, seqs, spec, contract, checks=True, probe=None, a0=None, values=None):
    on_event = check_handler(probe, values) if checks else (lambda e: pytest.fail("no event without checks"))
    return T.train_stage(model, seqs, spec, contract, SMOKE, "cpu", a0, on_event, checks=checks)


def test_e1_with_checks_equals_without_checks(contract, seqs):
    probe = torch.tensor([seqs["batch1"][0][:6]])
    spec = short(contract, "F-stage1")
    a, b = tiny_model(), tiny_model()
    assert T.tensors_equal(a, b) == []
    ra = train(a, seqs, spec, contract, checks=True, probe=probe)
    rb = train(b, seqs, spec, contract, checks=False)
    assert [c["step"] for c in ra.checks] == [6, 12] and rb.checks == []
    assert ra.steps_run == rb.steps_run == 12
    assert T.tensors_equal(a, b) == []
    assert T.state_sha256(a) == T.state_sha256(b)
    assert T.tensors_equal(a, tiny_model()) != []          # it did train


def test_e2_reload_equals_saved(contract, seqs, tmp_path):
    m = tiny_model()
    train(m, seqs, short(contract, "F-stage1"), contract, checks=False)
    ck = T.save_checkpoint(m, "test-F-stage1", 12, tmp_path)
    back, sha = T.reload_checkpoint(ck["path"], tiny_model)
    assert sha == ck["state_sha256"] == T.state_sha256(m)
    assert T.tensors_equal(back, m) == []


@pytest.mark.parametrize("key", ["F-seq.stage2", "F-rep4.stage2"])
def test_e4_shared_stage1_checkpoint_equals_from_scratch(contract, seqs, tmp_path, key):
    probe = torch.tensor([seqs["batch2"][0][:6]])
    s1 = short(contract, "F-stage1")
    shared = tiny_model()
    train(shared, seqs, s1, contract, probe=probe)
    ck = T.save_checkpoint(shared, "test-F-stage1", 12, tmp_path)
    from_ck, sha = T.reload_checkpoint(ck["path"], tiny_model)
    assert sha == ck["state_sha256"]
    train(from_ck, seqs, short(contract, key), contract, probe=probe)
    scratch = tiny_model()
    train(scratch, seqs, s1, contract, probe=probe)
    train(scratch, seqs, short(contract, key), contract, probe=probe)
    assert T.tensors_equal(from_ck, scratch) == []
    assert T.state_sha256(from_ck) == T.state_sha256(scratch)


def test_z_learning_rate_zero_leaves_the_start(contract, seqs):
    probe = torch.tensor([seqs["batch2"][0][:6]])
    start = tiny_model()
    train(start, seqs, short(contract, "F-stage1"), contract, checks=False)
    z = tiny_model()
    z.load_state_dict(start.state_dict())
    spec = T.z_spec(contract, 101, run="test-Z")
    assert spec.learning_rate == 0 and spec.steps == 30 and spec.fixed_checks == (6, 12, 18)
    res = train(z, seqs, spec, contract, probe=probe)
    assert res.steps_run == 30 and [(c["step"], c["check_kind"]) for c in res.checks] == [
        (6, T.COARSE), (12, T.COARSE), (18, T.COARSE)]
    assert T.tensors_equal(z, start) == []


def decision(contract, key, steps):
    """The stage `key` shortened to `steps` steps with the decision schedule of E2B protocol 6.2, 6.3 (S_max = steps)."""
    return dataclasses.replace(T.stage_spec(contract, key, 101, run="test-%s" % key), steps=steps)


def test_c4_4a_switch_and_per_step_checks_equal_no_checks(contract, seqs):
    """Coarse check 6 at 100/240 >= T = 96/240: per-step checks 7..10; 192/240 at 10: s*, the other-batch scoring."""
    probe = torch.tensor([seqs["batch1"][0][:6]])

    def values(q):
        return (Fraction(100 if q <= 6 else (150 if q < 10 else 192), 240), Fraction(40, 240))

    a, b = tiny_model(), tiny_model()
    ra = train(a, seqs, decision(contract, "F-stage1", 12), contract, probe=probe, a0=Fraction(64, 240), values=values)
    assert [(c["step"], c["check_kind"]) for c in ra.checks] == [(6, T.COARSE)] + [(q, T.FINE) for q in (7, 8, 9, 10)] \
        + [(10, T.OTHER)]
    assert (ra.switch_step, ra.s_star, ra.outcome, ra.steps_run) == (6, 10, T.REACHED, 10)
    assert [e["kind"] for e in ra.events] == ["stop"]
    rb = train(b, seqs, dataclasses.replace(short(contract, "F-stage1"), steps=10, fixed_checks=None), contract,
               checks=False)
    assert rb.steps_run == 10 and rb.checks == []
    assert T.tensors_equal(a, b) == [] and T.state_sha256(a) == T.state_sha256(b)


def test_c4_4b_per_step_from_step_1_to_s_max_equal_no_checks(contract, seqs):
    """a_0 = 100/240 >= T: per-step checks at every step 1..12, no a >= 4/5: NEVER at S_max 12 (no extra check)."""
    probe = torch.tensor([seqs["batch1"][0][:6]])
    a, b = tiny_model(), tiny_model()
    ra = train(a, seqs, decision(contract, "F-stage1", 12), contract, probe=probe, a0=Fraction(100, 240),
               values=lambda q: (Fraction(150, 240), Fraction(40, 240)))
    assert [(c["step"], c["check_kind"]) for c in ra.checks] == [(q, T.FINE) for q in range(1, 13)]
    assert (ra.switch_step, ra.s_star, ra.outcome, ra.steps_run, ra.events) == (0, None, T.NEVER, 12, [])
    train(b, seqs, dataclasses.replace(short(contract, "F-stage1"), fixed_checks=None), contract, checks=False)
    assert T.tensors_equal(a, b) == []


def test_c4_4c_trial_forced_per_step_checks_equal_e1_rerun(contract, seqs):
    """Segment T (E2B protocol 12): coarse checks 6, 12 and forced per-step checks 7-11, against E1's rerun."""
    probe = torch.tensor([seqs["batch1"][0][:6]])
    spec = dataclasses.replace(short(contract, "F-stage1"), forced_fine=(7, 8, 9, 10, 11))
    a, b = tiny_model(), tiny_model()
    ra = train(a, seqs, spec, contract, probe=probe)
    assert [(c["step"], c["check_kind"]) for c in ra.checks] == [(6, T.COARSE)] + [(q, T.FINE) for q in range(7, 12)] \
        + [(12, T.COARSE)]
    train(b, seqs, dataclasses.replace(spec, fixed_checks=None, forced_fine=None), contract, checks=False)
    assert T.tensors_equal(a, b) == []
