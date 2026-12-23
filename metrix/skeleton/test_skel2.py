"""SANDBOX：不是证据

Tests of SKEL-2 (CPU only; no model weights; metrix/skeleton/OWNER_MESSAGE_2.md part C1 and
OWNER_MESSAGE_2_RULING.md items 1, 2). From the repository root:
  SKEL_INPUTS=<inputs directory> python -m pytest -v -p no:cacheprovider metrix/skeleton/test_skel2.py
SKEL_INPUTS (as test_skel.py's) enables the tests on the random small model (E2B's smoke model, trained by SB16's
DIRECT code); without it they are skipped and the tests on small hand-made models run.

- A2's four properties, bit for bit (state_sha256 and every tensor): (a) hung on = the trained model; (b) taken off
  = N; (c) the all-zero difference leaves the state unchanged; (d) three rounds of hanging on and taking off = N --
  on a hand-made model with tied weights and on the small model trained by sb16_train.train_f;
- the ruling's two points: a tensor with -0.0 (and NaN, inf, the smallest values, a difference that wraps around
  int32) for (c) and the round trip; tied weights are taken once (lm_head.weight is the embedding's tensor), two
  listed parameters that share memory are refused;
- the file: save / load round trip, never overwritten, refusal when N's state_sha256 differs, when the file was
  changed, when it does not fit, when it is of another kind;
- mode=module: one entry, the loader picked by the file's kind, for a delta_bits file and for a LoRA file; another
  kind refused;
- the verdict of B3, every branch; the comparison with SB16's record; what is read of SB16's committed result;
- the unit's flow on the small model: DONE; REPLAY_MISMATCH stops the seed; each later check that fails is
  CHECK_FAILED;
- the estimate; the disk check; the smoke outputs when present; the manual RUN_ON_A100_2.md when present;
- no TEST file is opened.
"""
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
from torch import nn

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import run_skel2 as RUN                         # noqa: E402  (installs SB4's TEST guard in this process)
import run_sb6 as R6                            # noqa: E402
import run_sb17 as R17                          # noqa: E402
import sb4_limits as LM                         # noqa: E402
import sb16_train as CT                         # noqa: E402
import skel2_analysis as AN                     # noqa: E402
import skel2_estimate as EST                    # noqa: E402
import skel_delta as DL                         # noqa: E402
import skel_modes as MO                         # noqa: E402
import skel_module as SM                        # noqa: E402
from metrix_e2b import contract_e2 as CE        # noqa: E402
from metrix_e2b import frozen_e2 as FE          # noqa: E402
from metrix_e2b import train as T               # noqa: E402
from metrix_e2b.errors import ImplementationFail  # noqa: E402

SD = RUN.SD
F = Fraction
SD.install_test_guard()
INPUTS = os.environ.get("SKEL_INPUTS")
SMOKE_JSON = RUN.SMOKE_DIR / AN.RESULT_JSON
SMOKE_MD = RUN.SMOKE_DIR / AN.SUMMARY_MD
SHA_A, SHA_B = "a" * 64, "b" * 64


@pytest.fixture(scope="module")
def contract():
    return CE.load(FE.load(SD.REPO_ROOT))


def test_plan(contract):
    assert RUN.check_plan(contract)
    assert RUN.UNITS == EST.ORDER == ("DELTA-101", "DELTA-202", "MODES")
    assert DL.FILE_KIND == "delta_bits" and SM.FILE_KIND == "skel_lora_module"
    assert set(MO.LOADERS) == {"delta_bits", "skel_lora_module"}
    assert RUN.OWNER_REL.endswith("OWNER_MESSAGE_2.md") and RUN.RULING_REL.endswith("OWNER_MESSAGE_2_RULING.md")
    assert RUN.RESULTS_DIR == HERE / "results" / "2" and RUN.SMOKE_DIR == HERE / "smoke" / "2"


# ================================================================================================ a hand-made model

class Tiny(nn.Module):
    """An embedding tied to the output matrix (as Qwen's lm_head.weight), two more matrices, a bias, a buffer."""

    def __init__(self, seed=0, vocab=11, width=6):
        super().__init__()
        g = torch.Generator().manual_seed(seed)
        self.embed = nn.Embedding(vocab, width)
        self.mid = nn.Linear(width, width)
        self.lm_head = nn.Linear(width, vocab, bias=False)
        with torch.no_grad():
            for p in (self.embed.weight, self.mid.weight, self.mid.bias):
                p.copy_(torch.randn(p.shape, generator=g))
        self.lm_head.weight = self.embed.weight                   # tied: one tensor under two state_dict names
        self.register_buffer("scale", torch.tensor([2.0]))

    def forward(self, ids):
        return self.lm_head(torch.tanh(self.mid(self.embed(ids)))) * self.scale


def _sha(model):
    return T.state_sha256(model)


def _bits_equal(a, b):
    sa, sb = a.state_dict(), b.state_dict()
    return list(sa) == list(sb) and all(
        sa[k].dtype == sb[k].dtype and sa[k].shape == sb[k].shape and
        torch.equal(sa[k].view(torch.int32), sb[k].view(torch.int32)) for k in sa)


def _trained_tiny(seed=0, steps=40):
    """(N, a copy of N trained by AdamW: every value moved, as after a real training)."""
    n, t = Tiny(seed), Tiny(seed)
    assert _bits_equal(n, t)
    opt = torch.optim.AdamW(t.parameters(), lr=3e-3, weight_decay=0.0)
    g = torch.Generator().manual_seed(seed + 1)
    for _ in range(steps):
        ids = torch.randint(0, 11, (4, 5), generator=g)
        loss = nn.functional.cross_entropy(t(ids).reshape(-1, 11), torch.randint(0, 11, (20,), generator=g))
        opt.zero_grad()
        loss.backward()
        opt.step()
    t.requires_grad_(False)
    return n, t


def _four_properties(n_fresh, trained):
    """A2 (a)-(d) for `trained` against N; `n_fresh()` gives a new N. Returns the difference."""
    n_sha, t_sha = _sha(n_fresh()), _sha(trained)
    assert n_sha != t_sha
    module = DL.DeltaModule.between(trained, n_fresh())
    assert not module.is_zero()
    base = n_fresh()
    # (a) hung on: bit for bit the trained model
    module.attach(base)
    assert _sha(base) == t_sha and _bits_equal(base, trained)
    assert SM.attached_module(base) is module and module.attached
    # (b) taken off: bit for bit N
    module.detach()
    assert _sha(base) == n_sha and _bits_equal(base, n_fresh())
    assert SM.attached_module(base) is None and not module.attached
    # (c) the all-zero difference: state unchanged
    zero = DL.DeltaModule.zeros_for(base)
    assert zero.is_zero() and zero.n_changed() == 0
    zero.attach(base)
    assert _sha(base) == n_sha and _bits_equal(base, n_fresh())
    zero.detach()
    assert _sha(base) == n_sha
    # (d) three rounds
    for _ in range(3):
        module.attach(base)
        assert _sha(base) == t_sha
        module.detach()
        assert _sha(base) == n_sha
    assert _bits_equal(base, n_fresh())
    # taken off a trained model itself (the run's order: adopt, detach): N. On a bitwise copy; `trained` is kept
    copy = n_fresh()
    copy.load_state_dict(trained.state_dict())
    assert _sha(copy) == t_sha
    module2 = DL.DeltaModule.between(copy, n_fresh()).adopt(copy)
    module2.detach()
    assert _sha(copy) == n_sha and _bits_equal(copy, n_fresh()) and SM.attached_module(copy) is None
    assert _sha(trained) == t_sha and SM.attached_module(trained) is None
    return module


def test_a2_four_properties_on_a_hand_made_model():
    n, trained = _trained_tiny()
    module = _four_properties(lambda: Tiny(0), trained)
    assert module.n_parameters() == sum(p.numel() for p in n.parameters())
    assert module.nbytes() == 4 * module.n_parameters()
    # where the float32 difference of the first definition fails, this one holds: the experiment of the stop point
    with torch.no_grad():
        t = dict(trained.named_parameters())
        wrong = sum(int((p + (t[k] - p) != t[k]).sum()) for k, p in n.named_parameters())
    assert wrong > 0


def test_the_float32_numbers_come_from_the_two_models():
    n, trained = _trained_tiny()
    base = Tiny(0)
    DL.DeltaModule.between(trained, n).attach(base)
    num = DL.numeric_difference(base, Tiny(0))
    tp, np_ = dict(trained.named_parameters()), dict(n.named_parameters())
    assert list(num) == list(tp) and all(num[k].dtype == torch.float32 for k in num)
    assert all(torch.equal(num[k], tp[k] - np_[k]) for k in num)


SPECIAL = [0.0, -0.0, 1.0, -1.0, float("inf"), float("-inf"), float("nan"), 1e-45, -1e-45, 3.4e38, -3.4e38,
           1.17549435e-38]


class One(nn.Module):
    def __init__(self, values):
        super().__init__()
        self.w = nn.Parameter(torch.tensor(values, dtype=torch.float32), requires_grad=False)


def test_minus_zero_and_the_other_special_values():
    """The ruling's item 2 (ii): (c) with a tensor that holds -0.0; and every pair of special values round trips."""
    base = One(SPECIAL)
    sha = _sha(base)
    before = base.w.detach().clone()
    zero = DL.DeltaModule.zeros_for(base)
    zero.attach(base)
    assert _sha(base) == sha and torch.equal(base.w.view(torch.int32), before.view(torch.int32))
    assert torch.signbit(base.w[1]) and base.w[1] == 0            # -0.0 is still -0.0 (a float add of 0.0 keeps it
    zero.detach()                                                 # too, but x + (-0.0 - -0.0) style sums do not)
    assert _sha(base) == sha
    # every special value to every other one: a difference of bit patterns, wrapping where it overflows int32
    n_vals = [a for a in SPECIAL for _ in SPECIAL]
    t_vals = [b for _ in SPECIAL for b in SPECIAL]
    n, trained = One(n_vals), One(t_vals)
    module = DL.DeltaModule.between(trained, n)
    d = module.tensors["w"].to(torch.int64)
    true = trained.w.view(torch.int32).to(torch.int64) - n.w.view(torch.int32).to(torch.int64)
    assert bool(((true > 2 ** 31 - 1) | (true < -2 ** 31)).any())          # some differences do wrap around
    assert torch.equal((true - d) % 2 ** 32, torch.zeros_like(d))
    base = One(n_vals)
    for _ in range(3):
        module.attach(base)
        assert _sha(base) == _sha(trained)
        module.detach()
        assert _sha(base) == _sha(n)


def test_tied_weights_are_taken_once():
    """The ruling's item 2 (i): the difference goes by named_parameters; lm_head.weight is the embedding's tensor."""
    n, trained = _trained_tiny()
    assert "lm_head.weight" in n.state_dict() and "lm_head.weight" not in dict(n.named_parameters())
    assert n.lm_head.weight is n.embed.weight
    params, aliases, buffers = DL.parameter_tensors(n)
    assert list(params) == ["embed.weight", "mid.weight", "mid.bias"]
    assert aliases == {"lm_head.weight": "embed.weight"} and buffers == ["scale"]
    module = DL.DeltaModule.between(trained, n)
    assert module.names() == list(params) and module.aliases == aliases
    assert module.config_record()["aliases"] == aliases
    base = Tiny(0)
    assert module._apply(base, +1) == 3                            # three Parameter objects, each once
    assert torch.equal(base.embed.weight.view(torch.int32), trained.embed.weight.view(torch.int32))
    assert base.lm_head.weight is base.embed.weight and _sha(base) == _sha(trained)
    module._apply(base, -1)
    assert _sha(base) == _sha(n)
    # had the tied tensor been taken once per state_dict name, it would be added twice: not the trained model
    twice = Tiny(0)
    with torch.no_grad():
        for name in ("embed.weight", "lm_head.weight"):
            twice.state_dict()[name].view(torch.int32).add_(module.tensors["embed.weight"])
    assert _sha(twice) != _sha(trained)


def test_parameters_that_share_memory_are_refused():
    class Shared(nn.Module):
        def __init__(self):
            super().__init__()
            self.a = nn.Parameter(torch.ones(4))
            self.b = nn.Parameter(self.a.data)                     # another Parameter object on the same memory

    m = Shared()
    assert len(dict(m.named_parameters())) == 2
    with pytest.raises(ImplementationFail, match="share memory"):
        DL.parameter_tensors(m)
    with pytest.raises(ImplementationFail, match="share memory"):
        DL.DeltaModule.zeros_for(m)
    ok = One([1.0, 2.0])
    module = DL.DeltaModule.zeros_for(ok)
    with pytest.raises(ImplementationFail):                        # at attach as well
        module.attach(m)

    class Half(nn.Module):
        def __init__(self):
            super().__init__()
            self.w = nn.Parameter(torch.ones(2, dtype=torch.float16))
    with pytest.raises(ImplementationFail, match="float32"):
        DL.parameter_tensors(Half())


def test_attach_and_between_refusals():
    n, trained = _trained_tiny()
    module = DL.DeltaModule.between(trained, n)
    base = Tiny(0)
    module.attach(base)
    with pytest.raises(ImplementationFail):
        module.attach(Tiny(0))                                     # one base at a time
    with pytest.raises(ImplementationFail):
        DL.DeltaModule.zeros_for(base).attach(base)                # one module per base
    module.detach()
    with pytest.raises(ImplementationFail):
        module.detach()
    with pytest.raises(ImplementationFail):
        module.attach(Tiny(0, vocab=12))                           # another shape
    with pytest.raises(ImplementationFail):
        DL.DeltaModule.between(trained, Tiny(0, vocab=12))
    other = Tiny(0)
    other.scale.fill_(3.0)
    with pytest.raises(ImplementationFail, match="buffer"):
        DL.DeltaModule.between(trained, other)                     # a buffer is not part of the difference
    with pytest.raises(ImplementationFail):
        DL.DeltaModule({"w": torch.zeros(2)})                      # float tensors are not a difference


# ================================================================================================ the file

def _save(module, path, n, trained):
    return DL.save_delta(module, path, _sha(n), _sha(trained), {"smoke": "test"}, {"seed": 101}, {"task": "test"})


@pytest.fixture
def tiny_file(tmp_path):
    n, trained = _trained_tiny()
    module = DL.DeltaModule.between(trained, n)
    saved = _save(module, tmp_path / "d.pt", n, trained)
    return SimpleNamespace(n=n, trained=trained, module=module, saved=saved, path=tmp_path / "d.pt", dir=tmp_path)


def test_file_round_trip(tiny_file):
    f = tiny_file
    assert f.saved["bytes"] == f.path.stat().st_size and not Path(str(f.path) + ".tmp").exists()
    assert f.saved["module_state_sha256"] == f.module.state_sha256()
    payload = SM.read_payload(f.path)
    assert payload["kind"] == "delta_bits" and payload["format"] == DL.FILE_FORMAT
    assert payload["label"] == SD.SANDBOX_LABEL
    assert payload["base_state_sha256"] == _sha(f.n) and payload["trained_state_sha256"] == _sha(f.trained)
    assert payload["train_data"] == {"seed": 101} and payload["config"]["dtype"] == "int32"
    base = Tiny(0)
    module, rec = DL.load_delta(f.path, base)
    assert not module.attached and _sha(base) == _sha(f.n)         # loading does not write the base
    assert list(module.tensors) == list(f.module.tensors) and all(
        module.tensors[k].dtype == torch.int32 and torch.equal(module.tensors[k], f.module.tensors[k])
        for k in module.tensors)
    assert rec["sha256"] == SM.file_sha256(f.path) == hashlib.sha256(f.path.read_bytes()).hexdigest()
    assert rec["bytes"] == f.saved["bytes"] and rec["kind"] == "delta_bits"
    assert rec["base_state_sha256"] == rec["base_state_sha256_now"] == _sha(f.n)
    assert rec["trained_state_sha256"] == _sha(f.trained) and rec["module_state_sha256"] == f.module.state_sha256()
    module.attach(base)
    assert _sha(base) == rec["trained_state_sha256"] and _bits_equal(base, f.trained)
    module.detach()
    assert _sha(base) == rec["base_state_sha256"]
    with pytest.raises(ImplementationFail, match="not overwritten"):
        _save(f.module, f.path, f.n, f.trained)
    with pytest.raises(ImplementationFail):
        DL.save_delta(f.module, f.dir / "x.pt", _sha(f.n), None, {}, {}, {})
    assert not (f.dir / "x.pt").exists()


def test_file_refused_when_n_differs(tiny_file):
    f = tiny_file
    other = Tiny(0)
    with torch.no_grad():
        other.mid.bias.view(torch.int32)[0] += 1                   # one bit of one value
    with pytest.raises(SM.ModuleRefused, match="state_sha256"):
        DL.load_delta(f.path, other)
    with pytest.raises(SM.ModuleRefused, match="state_sha256"):
        MO.open_mode(MO.MODULE, other, module_file=f.path)
    assert SM.attached_module(other) is None
    with pytest.raises(SM.ModuleRefused):
        DL.load_delta(f.path, f.trained)                           # the trained model is not N either
    hung = Tiny(0)
    f.module.attach(hung)
    with pytest.raises(ImplementationFail):
        DL.load_delta(f.path, hung)                                # a base with a module on it is not checked


def _resave(payload, path, **change):
    torch.save(dict(payload, **change), path)
    return path


def test_file_refused_when_changed_or_not_fitting(tiny_file):
    f = tiny_file
    payload = SM.read_payload(f.path)
    base = Tiny(0)
    changed = dict(payload["tensors"])
    changed["mid.bias"] = changed["mid.bias"].clone()
    changed["mid.bias"][0] += 1
    cases = {
        "tensors changed": {"tensors": changed},
        "a float tensor": {"tensors": dict(payload["tensors"], **{"mid.bias": torch.zeros(6)})},
        "another order": {"tensors": dict(reversed(list(payload["tensors"].items())))},
        "a tensor missing": {"tensors": {k: v for k, v in payload["tensors"].items() if k != "mid.bias"}},
        "no trained hash": {"trained_state_sha256": None},
        "another format": {"format": 99},
        "another kind": {"kind": "something_else"},
        "aliases changed": {"config": dict(payload["config"], aliases={})},
    }
    for i, (what, change) in enumerate(cases.items()):
        p = _resave(payload, f.dir / ("bad%d.pt" % i), **change)
        with pytest.raises(SM.ModuleRefused):
            DL.load_delta(p, base)
        assert _sha(base) == _sha(f.n), what
    with pytest.raises(SM.ModuleRefused):
        DL.load_delta(f.path, Tiny(0, vocab=12))                   # another model: its hash differs first
    torch.save([1, 2], f.dir / "list.pt")
    with pytest.raises(SM.ModuleRefused):
        SM.read_payload(f.dir / "list.pt")
    with pytest.raises(SM.ModuleRefused):
        SM.read_module_file(f.path)                                # the LoRA reader does not take a delta_bits file
    with pytest.raises(SM.ModuleRefused):
        SM.load_module(f.path, base)


# ================================================================================================ mode=module

def test_mode_module_takes_a_delta_file(tiny_file):
    f = tiny_file
    base = Tiny(0)
    with MO.open_mode(MO.MODULE, base, module_file=f.path) as session:
        assert isinstance(session.module, DL.DeltaModule) and session.module.attached
        assert _sha(base) == _sha(f.trained)
        rec = session.record()
        assert rec["mode"] == "module" and rec["module"]["kind"] == "delta_bits"
        assert rec["module"]["trained_state_sha256"] == _sha(f.trained)
        assert rec["module"]["sha256"] == SM.file_sha256(f.path)
        assert rec["module"]["parameters"] == f.module.n_parameters()
        with pytest.raises(ImplementationFail):
            MO.open_mode(MO.BASE, base)                            # one session at a time
    assert _sha(base) == _sha(f.n) and SM.attached_module(base) is None
    module, rec, kind = MO.load_module_file(f.path, base)
    assert kind == "delta_bits" and isinstance(module, DL.DeltaModule)


def test_mode_module_dispatches_on_the_kind_inside_the_file(tiny_file, monkeypatch):
    f = tiny_file
    payload = SM.read_payload(f.path)
    calls = []

    def fake(kind):
        def load(path, base, payload=None):
            calls.append((kind, Path(path).name, payload["kind"]))
            return "module of %s" % kind, {"path": str(path)}
        return load
    monkeypatch.setattr(MO, "LOADERS", {SM.FILE_KIND: fake("lora"), DL.FILE_KIND: fake("delta")})
    lora = _resave(payload, f.dir / "named_like_a_delta.pt", kind=SM.FILE_KIND)     # the name does not decide
    assert MO.load_module_file(lora, None) == ("module of lora", {"path": str(lora)}, SM.FILE_KIND)
    assert MO.load_module_file(f.path, None)[2] == DL.FILE_KIND
    assert calls == [("lora", "named_like_a_delta.pt", SM.FILE_KIND), ("delta", "d.pt", DL.FILE_KIND)]
    for kind in ("full", None, "delta"):
        p = _resave(payload, f.dir / ("kind_%s.pt" % kind), kind=kind)
        with pytest.raises(SM.ModuleRefused, match="kind"):
            MO.load_module_file(p, None)
    assert len(calls) == 2


# ================================================================================================ the verdict

ALL = {k: True for k in AN.CHECK_KEYS}


def _per_seed(**change):
    per = {s: dict(ALL) for s in AN.SEEDS}
    for name, v in change.items():
        seed, key = name.split("__")
        per[int(seed[1:])][key] = v
    return per


def test_verdict_all_hold_is_delta_ok():
    v = AN.verdict(_per_seed())
    assert v["word"] == "DELTA_OK" and v["failed"] == [] and v["missing"] == [] and v["listed"] == []
    assert len(v["items"]) == 8 and all(i["holds"] is True for i in v["items"])
    assert AN.CHECK_KEYS == ("replay_equal", "detached_equals_n", "reattached_equals_trained",
                             "attached_eval_equals_sb16")


@pytest.mark.parametrize("seed", AN.SEEDS)
@pytest.mark.parametrize("key", AN.CHECK_KEYS)
def test_verdict_any_item_false_is_delta_fail(seed, key):
    v = AN.verdict(_per_seed(**{"s%d__%s" % (seed, key): False}))
    assert v["word"] == "DELTA_FAIL" and len(v["failed"]) == 1 and v["missing"] == []
    assert v["failed"][0].startswith("种子 %d：" % seed) and v["listed"] == ["%s：不成立" % v["failed"][0]]


@pytest.mark.parametrize("seed", AN.SEEDS)
@pytest.mark.parametrize("key", AN.CHECK_KEYS)
def test_verdict_any_item_not_done_is_invalid(seed, key):
    v = AN.verdict(_per_seed(**{"s%d__%s" % (seed, key): None}), {seed: "CUT"})
    assert v["word"] == "INVALID" and v["failed"] == [] and len(v["missing"]) == 1
    assert "没做完（CUT）" in v["listed"][0]


def test_verdict_false_wins_over_not_done_and_missing_seeds():
    # REPLAY_MISMATCH: the seed stops, its later items are not done: DELTA_FAIL, with the items not done listed
    per = _per_seed()
    per[202] = {"replay_equal": False, "detached_equals_n": None, "reattached_equals_trained": None,
                "attached_eval_equals_sb16": None}
    v = AN.verdict(per)
    assert v["word"] == "DELTA_FAIL" and len(v["failed"]) == 1 and len(v["missing"]) == 3 and len(v["listed"]) == 4
    assert AN.verdict({})["word"] == "INVALID" and len(AN.verdict({})["missing"]) == 8
    assert AN.verdict({101: dict(ALL)})["word"] == "INVALID"
    assert AN.verdict({101: dict(ALL), 202: dict(ALL, detached_equals_n="yes")})["word"] == "INVALID"   # not a bool
    assert {AN.verdict(p)["word"] for p in (_per_seed(), per, {})} == set(AN.WORDS)


def test_judge_reads_the_units():
    unit = lambda s, status, checks: {"name": "DELTA-%d" % s, "status": status, "end": "x",       # noqa: E731
                                      "checks": checks}
    res = {"units": [unit(101, "DONE", dict(ALL)), unit(202, "DONE", dict(ALL)), {"name": "MODES"}]}
    assert AN.judge(res)["word"] == "DELTA_OK"
    res["units"][1] = unit(202, "CUT", dict(ALL, attached_eval_equals_sb16=None))
    v = AN.judge(res)
    assert v["word"] == "INVALID" and "CUT" in v["listed"][0]
    res["units"][1] = unit(202, "CHECK_FAILED", dict(ALL, detached_equals_n=False))
    assert AN.judge(res)["word"] == "DELTA_FAIL"
    assert AN.judge({"units": res["units"][:1]})["word"] == "INVALID"       # the second seed's unit is not there
    assert AN.judge({"units": []})["word"] == "INVALID"


def test_compare_scores():
    want = {"acq1": F(1, 2), "acq2": F(1, 4), "scores": {"a": F(1), "b": F(0)}, "step": 7}
    same = RUN.compare_scores(F(1, 2), F(1, 4), {"a": 1, "b": 0}, want, step=7)
    assert same["equal"] is True and same["differing_facts"] == [] and same["facts"] == 2
    assert RUN.compare_scores(F(1, 2), F(1, 4), {"a": "1", "b": "0"}, want)["equal"] is True      # as JSON strings
    for got in ((F(1, 2), F(1, 4), {"a": 1, "b": 1}), (F(1, 2), F(1, 4), {"a": 1}),
                (F(1, 2), F(1, 4), {"a": 1, "b": 0, "c": 0}), (F(1, 3), F(1, 4), {"a": 1, "b": 0}),
                (F(1, 2), F(1, 5), {"a": 1, "b": 0})):
        assert RUN.compare_scores(*got, want)["equal"] is False, got
    assert RUN.compare_scores(F(1, 2), F(1, 4), {"a": 1, "b": 0}, want, step=8)["equal"] is False
    d = RUN.compare_scores(F(1, 2), F(1, 4), {"a": 1, "b": 1}, want)
    assert d["differing_facts"] == ["b"] and d["differences"] == {"b": {"this_run": F(1), "sb16": F(0)}}


# ================================================================================================ SB16's record

def _sb16():
    return json.loads(R17.SB16_RESULT.read_text(encoding="utf-8"))


def test_what_is_read_of_sb16s_committed_result():
    refs, lacks = RUN.sb16_references(_sb16())
    assert lacks == [] and sorted(refs) == [101, 202]
    assert (refs[101]["stop1"], refs[101]["stop2"], refs[202]["stop1"], refs[202]["stop2"]) == (65, 66, 67, 63)
    assert (refs[101]["end"]["acq1"], refs[101]["end"]["acq2"]) == (F(109, 120), F(193, 240))
    assert (refs[202]["end"]["acq1"], refs[202]["end"]["acq2"]) == (F(11, 12), F(13, 16))
    for s in (101, 202):
        r = refs[s]
        assert len(r["end"]["scores"]) == 240 and len(r["evaluation"]["scores"]) == 320
        assert (r["evaluation"]["acq1"], r["evaluation"]["acq2"]) == (r["end"]["acq1"], r["end"]["acq2"])
        assert all(r["evaluation"]["scores"][f] == v for f, v in r["end"]["scores"].items())
        assert set(r["evaluation"]["units"]) == {"qa", "d1", "d2", "scores"}
    assert refs[101]["state_sha256"] == "6fdc7fcd73f91540f162aa732cc712e0c87920fa35c00472c0574a225a5b9f11"
    assert refs[202]["state_sha256"] == "b6c93a7a53c48c1f44a5484de119b065c3a41c30f1c8c62a48ad57ba6b94310d"
    assert _sb16()["n"]["state_sha256"] == "ecf6f12a3a3e32e4dd2a9e60957807efc5e32ab1f3d0daeaec4173ba40b781be"


def test_sb16_seeds_that_cannot_be_used_are_named():
    rec = _sb16()
    u = next(x for x in rec["units"] if x["name"] == "DIRECT-202")
    u["status"] = "CUT"
    refs, lacks = RUN.sb16_references(rec)
    assert sorted(refs) == [101] and [s for s, _ in lacks] == [202]
    rec = _sb16()
    next(x for x in rec["units"] if x["name"] == "DIRECT-101")["compare"]["equal"] = False
    assert [s for s, _ in RUN.sb16_references(rec)[1]] == [101]
    rec = _sb16()
    del next(x for x in rec["units"] if x["name"] == "DIRECT-101")["evaluation"]["units"]["scores"]
    assert [s for s, _ in RUN.sb16_references(rec)[1]] == [101]
    rec = _sb16()
    rec["units"] = [x for x in rec["units"] if x["name"] != "DIRECT-202"]
    assert [s for s, _ in RUN.sb16_references(rec)[1]] == [202]


# ================================================================================================ estimate, disk

def test_estimate_answers_the_sixty_minute_question():
    m, src, extras = EST.measured()
    assert extras["stops"] == {101: (65, 66), 202: (67, 63)} and abs(extras["sb16_gpu_seconds"] - 855.17) < 0.01
    for k in ("load", "verify_n", "step_F8", "check_end", "state_sha", "evaluation", "hash_file", "evaluation_qa",
              "save", "e2b_reload"):
        assert m[k]["n"] >= 1 and "metrix/" in src[k], k
    for pick in ("mean", "max"):
        ops, sec = EST.run_ops(m, extras, pick)
        assert list(ops) == list(EST.ORDER) and set(EST.FIRST_ESTIMATE) >= {k for o in ops.values() for k, *_ in o}
        rows, clock = EST.simulate(ops)
        assert [r["status"] for r in rows] == ["DONE", "DONE", "DONE"] and clock < 0.5 * LM.HARD_SECONDS
        kinds = [k for k, *_ in ops["DELTA-101"]]
        assert kinds.count("state_sha") == EST.STATE_SHA_PER_UNIT and kinds.count("delta_apply") == \
            EST.APPLY_PER_UNIT and kinds.count("step_F8") == 131 and kinds.count("load") == 2
    lit = EST.owner_reading(m, extras)
    assert lit["sb16"] == extras["sb16_gpu_seconds"] and lit["total"] < LM.HARD_SECONDS
    assert EST.CHECKPOINT_BYTES == RUN.DELTA_BYTES == 6_882_432_207
    text = EST.report()
    assert text.startswith(SD.SANDBOX_LABEL) and "实测" in text and "推算" in text and "能在一次 60 分钟内做完" in text


def test_the_estimates_operations_are_the_units(monkeypatch):
    """The kinds the run times are the kinds the estimate counts (read from the committed smoke result)."""
    if not SMOKE_JSON.exists():
        pytest.skip("the smoke outputs are not there")
    res = json.loads(SMOKE_JSON.read_text(encoding="utf-8"))
    m, _, extras = EST.measured()
    ops, _ = EST.run_ops(m, extras, "mean")
    for u in res["units"][:2]:
        want = {k for k, *_ in ops[u["name"]]} - ({"verify_n"} if u["name"] != "DELTA-101" else set())
        assert set(u["seconds"]) == want, u["name"]
    assert set(res["units"][2]["seconds"]) == {k for k, *_ in ops["MODES"]}


def test_disk_check(tmp_path, monkeypatch):
    need = 2 * 6_882_432_207 + 10 ** 9
    monkeypatch.setattr(RUN.shutil, "disk_usage", lambda p: SimpleNamespace(free=need - 1))
    with pytest.raises(SystemExit, match="REFUSED"):
        RUN.check_disk(tmp_path, smoke=False)
    assert RUN.check_disk(tmp_path, smoke=True)["needed_bytes"] is None
    monkeypatch.setattr(RUN.shutil, "disk_usage", lambda p: SimpleNamespace(free=need))
    assert RUN.check_disk(tmp_path, smoke=False) == {"dir": str(tmp_path), "free_bytes": need, "needed_bytes": need,
                                                     "note": "2 x E2B's checkpoint bytes + 1 GB"}


# ================================================================================================ the small model

@pytest.fixture(scope="module")
def env(tmp_path_factory, contract):
    """The smoke setup of run_skel2.py (random small model, synthetic data) without running its units."""
    if not INPUTS:
        pytest.skip("SKEL_INPUTS not set")
    work = tmp_path_factory.mktemp("work")
    a = SimpleNamespace(smoke=True, sim_clock=None, work=str(work), inputs=INPUTS)
    st = R6.common_setup(a, RUN.OWNER_REL, "SKEL-2", RUN.RESULTS_DIR, tmp_path_factory.mktemp("out"), None,
                         (AN.RESULT_JSON, AN.SUMMARY_MD), "%s")
    load_base, _, _, _, _, _ = R6.base_loader(st)
    guard = LM.Guard(EST.FIRST_ESTIMATE, "SKEL-2-test", watchdog=False)
    guard.start()
    rec16 = RUN.RS1.read_sb16(R17.SB16_SMOKE, True)["record"]
    ctx = R6.make_context(st, guard, LM.Memory("cpu"), load_base, None, F(1, 5), None, None)
    R6.n_reference_smoke(ctx)                       # sets ctx.n_units (N = the smoke model)
    ctx.n_sha = T.state_sha256(load_base())
    assert ctx.n_sha == rec16["n"]["state_sha256"]
    ctx.logs = []
    ctx.log = ctx.logs.append
    refs, lacks = RUN.sb16_references(rec16)
    assert not lacks
    b_rows = {k: RUN.D.batch_rows(st["rows"]["train_F.jsonl"], v) for k, v in st["batches"].items()}
    ctx.shared.update(sb16=refs, delta_shape={}, code_commit="test", module_dir=work / "modules",
                      train_data=SM.train_data_record(b_rows, st["seqs"]), base_model={"smoke": "test"},
                      mode_references=None)
    return SimpleNamespace(st=st, ctx=ctx, load_base=load_base, work=work, contract=contract, refs=refs)


@pytest.fixture(scope="module")
def trained_small(env):
    """The small model trained by SB16's DIRECT code to the smoke's stop steps of seed 101 (9 + 7 steps of E2B's F)."""
    model = env.load_base()
    c = env.contract
    for spec in CT.direct_specs(c, 101, env.refs[101]["stop1"], env.refs[101]["stop2"]):
        res = CT.train_f(model, env.ctx.seqs, spec, c, env.ctx.mode, "cpu", streams_n=len(env.ctx.seqs["batch1"]))
        assert res["steps_run"] == spec.steps
    model.requires_grad_(False)
    return model, T.state_sha256(model)


def test_a2_four_properties_on_the_small_model_trained_by_sb16s_code(env, trained_small):
    trained, t_sha = trained_small
    module = _four_properties(env.load_base, trained)
    assert T.state_sha256(trained) == t_sha
    base = env.load_base()
    params = dict(base.named_parameters())
    assert module.names() == list(params) and module.n_parameters() == sum(p.numel() for p in params.values())
    assert set(module.aliases) == set(base.state_dict()) - set(params) - set(
        DL.parameter_tensors(base)[2])
    assert module.aliases == {"lm_head.weight": "model.embed_tokens.weight"}       # tied, as Qwen's
    assert module.n_changed() > 0.99 * module.n_parameters()
    # the float32 difference of the first definition does not give (a) here (the stop point's finding)
    with torch.no_grad():
        tp = dict(trained.named_parameters())
        assert sum(int((p + (tp[k] - p) != tp[k]).sum()) for k, p in params.items()) > 0


def test_small_model_file_and_both_kinds_through_the_one_entry(env, trained_small, tmp_path):
    trained, t_sha = trained_small
    base = env.load_base()
    module = DL.DeltaModule.between(trained, base)
    saved = DL.save_delta(module, tmp_path / "DELTA.pt", env.ctx.n_sha, t_sha, {"smoke": "test"},
                          env.ctx.shared["train_data"], {"seed": 101})
    cfg = SM.load_config()[0]
    lora = SM.LoraModule.for_base(base, cfg)
    lora.init_a(101)
    with torch.no_grad():
        for b in lora.B.values():
            b.add_(0.01)
    SM.save_module(lora, tmp_path / "LORA.pt", env.ctx.n_sha, {"smoke": "test"}, env.ctx.shared["train_data"],
                   {"seed": 101})
    with MO.open_mode(MO.MODULE, base, module_file=tmp_path / "DELTA.pt") as s:
        assert isinstance(s.module, DL.DeltaModule) and T.state_sha256(base) == t_sha
        assert s.record()["module"]["kind"] == "delta_bits"
        assert s.module_record["sha256"] == SM.file_sha256(saved["path"])
    assert T.state_sha256(base) == env.ctx.n_sha
    with MO.open_mode(MO.MODULE, base, module_file=tmp_path / "LORA.pt") as s:
        assert isinstance(s.module, SM.LoraModule) and s.module.attached
        assert T.state_sha256(base) == env.ctx.n_sha               # the LoRA form never writes N
        assert "kind" not in s.record()["module"]                  # SKEL-1's record as it was
    assert SM.attached_module(base) is None and T.state_sha256(base) == env.ctx.n_sha
    # a difference file made on N is refused for the trained model
    with pytest.raises(SM.ModuleRefused):
        MO.open_mode(MO.MODULE, trained, module_file=tmp_path / "DELTA.pt")


# ------------------------------------------------------------------------------------------------ the unit's flow

@pytest.fixture
def flow(env):
    def run(seed=101, refs=None):
        env.ctx.n_verified = False
        env.ctx.shared["module_dir"] = env.work / ("modules_%d" % len(list(env.work.iterdir())))
        env.ctx.shared["sb16"] = refs or env.refs
        out, err = {}, None
        try:
            RUN.unit_delta(env.ctx, out, seed)
        except BaseException as e:                   # noqa: BLE001 -- returned to the test
            err = e
        finally:
            env.ctx.shared["sb16"] = env.refs
        return out, err
    return run


def test_unit_flow_done(env, flow):
    out, err = flow()
    assert err is None and out["status"] == "DONE", out.get("end")
    assert out["checks"] == {k: True for k in AN.CHECK_KEYS}
    assert [s["steps_run"] for s in out["stages"]] == [9, 7] and out["steps_run"] == 16
    assert out["parts_done"] == ["train", "compare", "difference", "save", "reattach", "evaluation"]
    h = out["hashes"]
    assert h["n"] == h["detached"] == h["closed"] == h["n_record"] == env.ctx.n_sha
    assert h["reattached"] == h["trained"] != env.ctx.n_sha
    assert h["n_equal"] and h["detached_equal"] and h["reattached_equal"] and h["closed_equal"] and \
        h["closed_without_module"]
    f = out["delta_file"]
    assert Path(f["path"]).name == "DELTA-101.pt" and SM.file_sha256(f["path"]) == f["sha256"]
    assert f["kind"] == "delta_bits" and f["reloaded"]["sha256"] == f["sha256"] and f["bytes"] == Path(
        f["path"]).stat().st_size
    payload = SM.read_payload(f["path"])
    assert payload["kind"] == "delta_bits" and payload["base_state_sha256"] == env.ctx.n_sha
    assert payload["trained_state_sha256"] == h["trained"] and payload["training"]["seed"] == 101
    assert [s["steps_run"] for s in payload["training"]["stages"]] == [9, 7]
    assert payload["train_data"]["seed"] == 101
    assert out["compare"]["equal"] and out["eval_compare"]["equal"] and out["mode"]["module"]["kind"] == "delta_bits"
    assert out["eval_compare"]["facts"] == 80 and out["compare"]["facts"] == 40
    assert set(out["seconds"]) <= set(EST.FIRST_ESTIMATE)
    assert AN.verdict({101: out["checks"], 202: out["checks"]})["word"] == "DELTA_OK"


def _changed_ref(env, part):
    ref = dict(env.refs[101])
    ref[part] = dict(ref[part], scores=dict(ref[part]["scores"]))
    fact = sorted(ref[part]["scores"])[0]
    ref[part]["scores"][fact] = 1 - ref[part]["scores"][fact]
    return {101: ref, 202: env.refs[202]}, fact


def test_unit_flow_replay_mismatch_stops_the_seed(env, flow):
    refs, fact = _changed_ref(env, "end")
    out, err = flow(refs=refs)
    assert err is None and out["status"] == "REPLAY_MISMATCH" and "stops here" in out["end"]
    assert out["checks"] == {"replay_equal": False, "detached_equals_n": None, "reattached_equals_trained": None,
                             "attached_eval_equals_sb16": None}
    assert out["compare"]["differing_facts"] == [fact] and out["delta_file"] is None and out["evaluation"] is None
    assert out["parts_done"] == ["train", "compare"]
    assert not env.ctx.shared["module_dir"].exists()               # nothing saved
    v = AN.verdict({101: out["checks"], 202: {k: True for k in AN.CHECK_KEYS}})
    assert v["word"] == "DELTA_FAIL" and len(v["failed"]) == 1 and len(v["missing"]) == 3


def test_unit_flow_evaluation_differs_is_check_failed(env, flow):
    refs, fact = _changed_ref(env, "evaluation")
    out, err = flow(refs=refs)
    assert err is None and out["status"] == "CHECK_FAILED"
    assert out["checks"] == {"replay_equal": True, "detached_equals_n": True, "reattached_equals_trained": True,
                             "attached_eval_equals_sb16": False}
    assert out["eval_compare"]["differing_facts"] == [fact]
    assert SM.attached_module(env.load_base()) is None


def test_unit_flow_detach_that_does_not_give_n_is_check_failed(env, flow, monkeypatch):
    real = DL.DeltaModule.detach

    def detach(self):
        base = self._base
        real(self)
        with torch.no_grad():
            next(iter(base.parameters())).view(torch.int32)[0, 0] += 1          # one bit off N
        return self
    monkeypatch.setattr(DL.DeltaModule, "detach", detach)
    out, err = flow()
    assert err is None and out["status"] == "CHECK_FAILED" and "taken off" in out["end"]
    assert out["checks"] == {"replay_equal": True, "detached_equals_n": False, "reattached_equals_trained": None,
                             "attached_eval_equals_sb16": None}
    assert out["hashes"]["detached_equal"] is False and out["evaluation"] is None


def test_unit_flow_a_file_that_is_not_the_difference_is_check_failed(env, flow, monkeypatch):
    real = DL.save_delta

    def save(module, path, *a, **kw):                               # the file holds an all-zero difference
        return real(DL.DeltaModule({k: torch.zeros_like(t) for k, t in module.tensors.items()}, module.aliases),
                    path, *a, **kw)
    monkeypatch.setattr(DL, "save_delta", save)
    out, err = flow()
    assert err is None and out["status"] == "CHECK_FAILED"
    assert out["checks"] == {"replay_equal": True, "detached_equals_n": True, "reattached_equals_trained": False,
                             "attached_eval_equals_sb16": None}
    assert out["hashes"]["reattached"] == env.ctx.n_sha and out["evaluation"] is None


def test_unit_flow_a_refused_file_is_check_failed(env, flow, monkeypatch):
    real = DL.save_delta

    def save(module, path, base_sha, *a, **kw):                     # the file names another N
        return real(module, path, SHA_A, *a, **kw)
    monkeypatch.setattr(DL, "save_delta", save)
    out, err = flow()
    assert err is None and out["status"] == "CHECK_FAILED" and "refused" in out["end"]
    assert out["checks"]["reattached_equals_trained"] is False and out["checks"]["detached_equals_n"] is True


def test_unit_flow_time_limit_is_cut(env, flow, monkeypatch):
    def score(*a, **kw):
        raise LM.TimeLimit("test")
    monkeypatch.setattr(R6, "score_both", score)
    out, err = flow()
    assert isinstance(err, LM.TimeLimit) and out["status"] == "CUT" and out["steps_run"] == 16
    assert out["checks"] == {k: None for k in AN.CHECK_KEYS}
    assert AN.verdict({101: out["checks"]}, {101: "CUT"})["word"] == "INVALID"


# ================================================================================================ outputs

def _smoke():
    if not SMOKE_JSON.exists():
        pytest.skip("the smoke outputs are not there")
    return json.loads(SMOKE_JSON.read_text(encoding="utf-8"))


def test_smoke_output_when_present():
    res = _smoke()
    text = SMOKE_JSON.read_text(encoding="utf-8")
    assert text.split("\n", 1)[0] == AN.first_line("DELTA_OK")
    md = SMOKE_MD.read_text(encoding="utf-8")
    assert md.startswith("%s · 判定：DELTA_OK\n" % SD.SANDBOX_LABEL) and "SMOKE" in md
    assert res["label"] == SD.SANDBOX_LABEL and res["smoke"] and res["exit_code"] == 0
    assert res["test_guard_refused"] == [] and not any("test" in Path(k).name.lower() for k in res["records_read"])
    assert [u["name"] for u in res["units"]] == list(RUN.UNITS) and all(u["status"] == "DONE" for u in res["units"])
    assert res["delta"]["kind"] == "delta_bits" and res["delta"]["n_copy_kept"] is False
    assert res["delta"]["shape"]["aliases"] == {"lm_head.weight": "model.embed_tokens.weight"}
    for u, stops in zip(res["units"][:2], ((9, 7), (8, 6))):
        assert tuple(s["steps_run"] for s in u["stages"]) == stops
        assert u["checks"] == {k: True for k in AN.CHECK_KEYS}
        h = u["hashes"]
        assert h["n"] == h["detached"] == h["closed"] == res["n"]["state_sha256"] and h["reattached"] == h["trained"]
        assert u["delta_file"]["values"] == res["delta"]["shape"]["values"]
        assert u["delta_file"]["reloaded"]["sha256"] == u["delta_file"]["sha256"]
        assert u["mode"]["module"]["kind"] == "delta_bits"
    modes = res["units"][2]
    assert modes["all_equal"] is True and set(modes["modes"]) == {"base", "rag"}
    assert res["analysis"]["verdict"]["word"] == "DELTA_OK" and len(res["analysis"]["verdict"]["items"]) == 8
    assert set(res["limits"]["first_estimates"]) == set(EST.FIRST_ESTIMATE)
    assert {k for u in res["units"] for k in u["seconds"]} <= set(EST.FIRST_ESTIMATE)


def test_analysis_script_recomputes_the_smoke_outputs():
    _smoke()
    got = subprocess.run([sys.executable, str(HERE / "skel2_analysis.py"), str(SMOKE_JSON)], capture_output=True,
                         text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    assert got.returncode == 0, got.stdout + got.stderr
    assert "equal to the stored one" in got.stdout and got.stdout.strip().endswith("RESULT: PASS")


def test_summary_renders_an_unfinished_run():
    res = _smoke()
    rec16 = json.loads(R17.SB16_SMOKE.read_text(encoding="utf-8"))
    res.pop("analysis")
    u = res["units"][1]
    u.update(status="REPLAY_MISMATCH", end="x", checks=dict({k: None for k in AN.CHECK_KEYS}, replay_equal=False),
             hashes={"n_record": res["n"]["state_sha256"]}, delta_file=None, eval_compare=None, evaluation=None)
    res["units"] = res["units"][:2]
    an = AN.analyze(res, rec16)
    assert an["verdict"]["word"] == "DELTA_FAIL"
    md = AN.summary_md(res, an)
    assert md.startswith("%s · 判定：DELTA_FAIL\n" % SD.SANDBOX_LABEL) and "不成立" in md and "没做完" in md
    res["units"] = []
    an = AN.analyze(res, rec16)
    assert an["verdict"]["word"] == "INVALID" and AN.summary_md(res, an).startswith(
        "%s · 判定：INVALID\n" % SD.SANDBOX_LABEL)


def test_every_skel2_file_starts_with_the_label():
    files = [HERE / n for n in ("run_skel2.py", "skel_delta.py", "skel2_analysis.py", "skel2_estimate.py",
                                "test_skel2.py", "skel2_reversibility_probe.py")]
    files += [p for d in ("smoke/2", "acceptance/2", "results/2") if (HERE / d).exists()
              for p in (HERE / d).rglob("*") if p.is_file()]
    for p in files:
        assert SD.SANDBOX_LABEL in "\n".join(p.read_text(encoding="utf-8")[:300].split("\n")[:2]), p


# ------------------------------------------------------------------------------------------------ TEST, the manual

def test_no_test_file_is_opened():
    assert SD._GUARD["refused"] == []                # nothing asked for a TEST path in this process so far
    before = list(SD._GUARD["refused"])
    for name in ("result", "marker"):
        with pytest.raises(Exception):
            open(SD.E2B_RESULTS / ("test_" + "evaluation_%s.json" % name), encoding="utf-8").read()
    assert len(SD._GUARD["refused"]) == len(before) + 2
    del SD._GUARD["refused"][len(before):]           # the two refusals of this test itself
    bad = "|".join(("test_" + "qa", "d2_" + "test", "test_" + "details", "test_" + "evaluation",
                    "split=[\"']" + "test"))
    for name in ("run_skel2.py", "skel_delta.py", "skel2_analysis.py", "skel2_estimate.py", "test_skel2.py",
                 "skel_modes.py", "skel_module.py"):
        assert not re.search(bad, (HERE / name).read_text(encoding="utf-8")), name
    for mod in (RUN, AN, EST, DL, MO, SM):
        assert mod.SD._GUARD is SD._GUARD            # one guard, installed before anything is read


MANUAL = HERE / "RUN_ON_A100_2.md"
ALLOWED_AFTER_RUN_COMMIT = ("results", "OWNER_RUN_APPROVAL", "RUN_ON_A100")


def test_run_on_a100_2_commands():
    if not MANUAL.exists():
        pytest.skip("RUN_ON_A100_2.md not written yet")
    text = MANUAL.read_text(encoding="utf-8")
    assert text.startswith(SD.SANDBOX_LABEL)
    assert 'git config user.name "leotree2020"' in text and 'git config user.email "useki303@gmail.com"' in text
    AN.AN1.AN17.allow_rag_record()
    table = dict(re.findall(r"^\| `(metrix/[^`]+\.json)` \|[^|]*\| `([0-9a-f]{64})` \|$", text, flags=re.M))
    assert len(table) >= 4 and "metrix/sandbox/sb16/results/sb16_result.json" in table
    for path, sha in table.items():
        assert hashlib.sha256((SD.REPO_ROOT / path).read_bytes()).hexdigest() == sha, path
    blocks = re.findall(r"```bash\n(.*?)```", text, flags=re.S)
    assert blocks
    for block in blocks:
        for bad in ("<", "TODO", "XXX", "$YOUR", "..."):
            assert bad not in block.replace("<<'EOF'", "").replace("2>&1", "").replace("< /dev/null", ""), (
                bad, block[:80])
    joined = "".join(blocks)
    assert "--force" not in text and "push -f" not in text and "--tags" not in text and "--smoke" not in joined
    for s in ("run_commit=", "ancestor=0", "other_paths=1", "code_changed=0", "不得删除",
              "run_skel2.py --inputs \"$INPUTS\" --work \"$WORK/skel2\"", "skel2_analysis.py",
              "git push origin metrix-e2", "metrix/skeleton/results/2", "OWNER_RUN_APPROVAL_2.md",
              "RUN_ON_A100_2.md", "DELTA_OK", "DELTA_FAIL", "INVALID",
              "ecf6f12a3a3e32e4dd2a9e60957807efc5e32ab1f3d0daeaec4173ba40b781be",
              "6fdc7fcd73f91540f162aa732cc712e0c87920fa35c00472c0574a225a5b9f11",
              "b6c93a7a53c48c1f44a5484de119b065c3a41c30f1c8c62a48ad57ba6b94310d"):
        assert s in text, s
    assert str(2 * RUN.DELTA_BYTES + RUN.DISK_MARGIN) in text
    m = re.search(r"run_commit=([0-9a-f]{40})", text)
    assert m
    git = lambda *a: subprocess.run(["git", "-C", str(SD.REPO_ROOT)] + list(a), capture_output=True,   # noqa: E731
                                    text=True)
    assert git("cat-file", "-t", m.group(1)).stdout.strip() == "commit"
    # the code of the run commit is the code of this checkout's HEAD (paths the manual allows to change aside)
    changed = [p for p in git("diff", "--name-only", m.group(1), "HEAD", "--", *RUN.CODE_PATHS).stdout.split()
               if not any(p.startswith("metrix/skeleton/%s" % a) for a in ALLOWED_AFTER_RUN_COMMIT)]
    assert changed == [], changed
    sha = hashlib.sha256((SD.REPO_ROOT / "metrix/e1-v1b/scripts/owner_setup_a100.sh").read_bytes()).hexdigest()
    assert sha in text
