"""The equality tests of the Owner's implementation task, part C4, on a random small model of the protocol's class
(no weights, the CPU; train.train_stage itself, not a replay):

  E1   a stage trained with checks equals, tensor by tensor (torch.equal), the same stage trained without checks
       (protocol 6.1, 7 E1: a check changes no parameter, optimizer state or random stream; the check here scores the
       model as the acquisition check does, in eval mode without gradients)
  E2   a saved checkpoint reloaded has the saved state_sha256 and equal tensors
  E4   shared stage 1 (protocol 7): F-seq and F-rep4 stage 2 started from the one saved and reloaded F stage-1
       checkpoint equal, tensor by tensor, the same stage 2 after training stage 1 from scratch in memory (no save)
  Z    Z (protocol 8): F-seq stage 2's stream and procedure at learning rate 0 for 30 steps leaves every tensor equal
       to its start (condition (i))
The stages are shortened (12 steps; checks 6 and 12); the streams, the optimizer, the warm-up and the precision are
the protocol's. The training sequences are random token ids (no data).
"""
import dataclasses
import random
from fractions import Fraction

import pytest
import torch

from conftest import tiny_model
from metrix_e2 import compute as CP
from metrix_e2 import mode as M
from metrix_e2 import train as T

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


def check_handler(probe):
    """An on_event of a check: score the model once on `probe` in eval mode (as the acquisition check does)."""
    def on_event(event):
        model = event["model"]
        logits = model(input_ids=probe).logits
        return {"probe_sum": float(logits.float().sum()), "acq1": Fraction(0), "acq2": Fraction(0)}
    return on_event


def train(model, seqs, spec, contract, checks=True, probe=None):
    on_event = check_handler(probe) if checks else (lambda e: pytest.fail("no event without checks"))
    return T.train_stage(model, seqs, spec, contract, SMOKE, "cpu", None, on_event, checks=checks)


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
    assert spec.learning_rate == 0 and spec.steps == 30 and spec.fixed_checks == (12, 24, 30)
    res = train(z, seqs, spec, contract, probe=probe)
    assert res.steps_run == 30 and [c["step"] for c in res.checks] == [12, 24, 30]
    assert T.tensors_equal(z, start) == []
