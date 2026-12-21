"""SANDBOX：不是证据

Tests of base4b (metrix/base4b/OWNER_MESSAGE.md part E), CPU only, fake models: a two-layer torch module with
random weights stands for the 4B, 16 made-up id sequences per batch for the training sentences, scripted memory
numbers for the CUDA counters, a recorded list for git. No model weights, no tokenizer and no data file is
downloaded or loaded; E2B's frozen contract (JSON files of the repository) is read for the recipe's numbers.

  python -m pytest -q -p no:cacheprovider metrix/base4b/test_base4b.py
"""
import contextlib
import copy
import json
import re
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
import torch

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import base4b_logic as L                                 # noqa: E402
import run_base4b as R                                   # noqa: E402
from metrix_e2b import contract_e2 as CE                 # noqa: E402
from metrix_e2b import frozen_e2 as FE                   # noqa: E402
from metrix_e2b import mode as M                         # noqa: E402
from metrix_e2b import train as T                        # noqa: E402

GB = L.GB
OK_MEM = (40 * GB, 41 * GB)


@pytest.fixture(scope="module")
def contract():
    return CE.load(FE.load(R.REPO))


# ------------------------------------------------------------------------------------------------ fakes

class FakeLM(torch.nn.Module):
    """The fake model: an embedding and an output layer (each >= 4096 values, so AdamW8bit keeps 8-bit state)."""

    def __init__(self, seed=0, oom_at=None):
        super().__init__()
        torch.manual_seed(seed)
        self.emb = torch.nn.Embedding(97, 48)
        self.out = torch.nn.Linear(48, 97)
        self.norm = torch.nn.Parameter(torch.ones(48))
        self.calls, self.oom_at = 0, oom_at

    def gradient_checkpointing_enable(self):
        self.is_gradient_checkpointing = True

    def forward(self, input_ids, attention_mask=None):
        self.calls += 1
        if self.oom_at is not None and self.calls >= self.oom_at:
            raise torch.OutOfMemoryError("CUDA out of memory (fake)")
        return SimpleNamespace(logits=self.out(self.emb(input_ids) * self.norm))


def fake_seqs():
    g = torch.Generator().manual_seed(7)
    return {b: [torch.randint(0, 97, (6,), generator=g).tolist() for _ in range(16)] for b in ("batch1", "batch2")}


def scripted_operation(memory=None, seconds=None):
    """base4b_logic.operation on the CPU plus scripted CUDA numbers: memory[kind] = (allocated, reserved) bytes
    (default OK_MEM), seconds[kind] = the seconds of every operation of the kind."""
    memory, seconds = memory or {}, seconds or {}

    def factory(clock, device, secs, peaks):
        inner = L.operation(clock, device, secs, peaks)

        @contextlib.contextmanager
        def op(kind, what):
            with inner(kind, what) as rec:
                yield rec
            a, r = memory.get(kind, OK_MEM)
            rec["memory"] = {"max_memory_allocated": a, "max_memory_reserved": r}
            cur = peaks.setdefault(kind, {"max_memory_allocated": 0, "max_memory_reserved": 0})
            cur["max_memory_allocated"], cur["max_memory_reserved"] = max(cur["max_memory_allocated"], a), max(
                cur["max_memory_reserved"], r)
            if kind in seconds:
                rec["seconds"] = seconds[kind]
        return op
    return factory


class Run:
    """One fake run of run_segments in a temporary directory."""

    def __init__(self, contract, tmp_path, loads=None, memory=None, seconds=None, now=None, baseline=True):
        self.t = [1000.0]
        self.clock = L.Clock(tmp_path / "clock.json", now=now or (lambda: self.t[0]))
        self.loads = list(loads) if loads is not None else None
        self.loaded, self.commits, self.used_8bit, self.baseline_calls = [], [], [], 0
        self.out = tmp_path / "results"
        self.manifest = {"label": L.LABEL}

        def load_base():
            m = self.loads.pop(0)() if self.loads else FakeLM()
            self.loaded.append(m)
            return m

        def make_8bit(params, tr, lr, wd):
            self.used_8bit.append(lr)
            return R.make_optimizer_8bit(params, tr, lr, wd)

        def baseline(env, model, rec, op):
            self.baseline_calls += 1
            return {"rulers_float": {"gsm8k": 0.9}}

        self.env = R.Env(contract=contract, seqs=fake_seqs(), mode=M.smoke_mode(10), device="cpu", clock=self.clock,
                         load_base=load_base, write=R.writer(self.clock, self.manifest, self.out),
                         commit=self.commits.append, baseline=baseline if baseline else None, make_8bit=make_8bit,
                         operation=scripted_operation(memory, seconds), log=lambda msg: None)
        self.res = R.new_result({})

    def go(self):
        self.v = R.run_segments(self.env, self.res)
        self.file = json.loads((self.out / R.TRAIN_JSON).read_text(encoding="utf-8"))
        return self.v


# ------------------------------------------------------------------------------------------------ records for logic

def stage(n, steps=L.STEPS, reserved=41 * GB, oom=False, slow=0.5, error=None):
    st = L.new_stage(n)
    st.update(steps_run=steps, oom=oom, error=error, step_seconds=[slow] * steps, loss=[1.0] * steps,
              max_memory_allocated_bytes=None if reserved is None else reserved - GB,
              max_memory_reserved_bytes=reserved)
    return st


def recipe(key, status=L.DONE, stages=None):
    rec = L.new_recipe(key, status, "test")
    rec["stages"] = [stage(1), stage(2)] if stages is None else stages
    return rec


def replay(key, identical=True, status=L.DONE):
    return {"status": status, "recipe": key, "identical": identical, "tensors": 5,
            "differing_tensors": 0 if identical else 2, "max_abs_difference": None if identical else 1e-7}


NOT_NEEDED_B = L.new_recipe("B", L.NOT_NEEDED, "test")


# ------------------------------------------------------------------------------------------------ E: the verdict

def test_verdict_trainable_a():
    v = L.verdict({"A": recipe("A"), "B": NOT_NEEDED_B}, replay("A"))
    assert (v["word"], v["recipe"], v["reasons"], v["incomplete"]) == ("TRAINABLE_A", "A", [], [])


def test_verdict_trainable_b_after_a_oom():
    a = recipe("A", L.OOM, [stage(1, steps=0, reserved=84 * GB, oom=True)])
    v = L.verdict({"A": a, "B": recipe("B")}, replay("B"))
    assert (v["word"], v["recipe"], v["incomplete"]) == ("TRAINABLE_B", "B", [])
    assert any("recipe A" in r for r in v["reasons"])


def test_verdict_not_trainable_when_b_fails_too():
    a = recipe("A", L.DONE, [stage(1, reserved=80 * GB), stage(2, reserved=81 * GB)])
    b = recipe("B", L.DONE, [stage(1, reserved=77 * GB), stage(2, reserved=77 * GB)])
    v = L.verdict({"A": a, "B": b}, {"status": L.NOT_RUN})
    assert (v["word"], v["recipe"], v["incomplete"]) == (L.NOT_TRAINABLE, None, [])
    assert sum("76 GB" in r for r in v["reasons"]) == 4


def test_verdict_not_trainable_on_replay_diff():
    v = L.verdict({"A": recipe("A"), "B": NOT_NEEDED_B}, replay("A", identical=False))
    assert (v["word"], v["recipe"], v["incomplete"]) == (L.NOT_TRAINABLE, "A", [])
    assert "REPLAY_DIFF" in v["reasons"][0] and "2 of 5 tensors" in v["reasons"][0]


def test_verdict_stage2_step_line():
    ok = recipe("A", L.DONE, [stage(1, slow=30.0), stage(2, slow=20.0)])            # stage 1 has no line; 20 s is ok
    assert L.verdict({"A": ok, "B": NOT_NEEDED_B}, replay("A"))["word"] == "TRAINABLE_A"
    slow = recipe("A", L.DONE, [stage(1), stage(2, slow=20.01)])
    v = L.verdict({"A": slow, "B": NOT_NEEDED_B}, {"status": L.NOT_RUN})
    assert v["word"] == L.NOT_TRAINABLE and "20 s" in v["reasons"][0]
    one = recipe("A", L.DONE, [stage(1), stage(2)])
    one["stages"][1]["step_seconds"][3] = 25.0                                      # one slow step is enough
    assert L.recipe_passes(one)[0] is False


def test_verdict_memory_line_is_inclusive():
    at = recipe("A", L.DONE, [stage(1, reserved=76 * GB), stage(2, reserved=76 * GB)])
    assert L.recipe_passes(at) == (True, [])
    over = recipe("A", L.DONE, [stage(1, reserved=76 * GB), stage(2, reserved=76 * GB + 1)])
    assert L.recipe_passes(over)[0] is False


def test_verdict_incomplete_is_marked():
    v = L.verdict({"A": recipe("A"), "B": NOT_NEEDED_B}, {"status": L.NOT_RUN})     # replay cut by the clock
    assert v["word"] == L.NOT_TRAINABLE and v["incomplete"] == ["replay check of recipe A: NOT_RUN"]
    v = L.verdict({"A": recipe("A"), "B": NOT_NEEDED_B}, replay("B"))               # a replay of the wrong recipe
    assert v["word"] == L.NOT_TRAINABLE and v["incomplete"]
    err = recipe("A", L.ERROR, [stage(1, steps=3, error="RuntimeError: x")])
    v = L.verdict({"A": err, "B": NOT_NEEDED_B}, None)
    assert v["word"] == L.NOT_TRAINABLE and "recipe A: ERROR" in v["incomplete"][0]
    a = recipe("A", L.OOM, [stage(1, steps=0, oom=True)])
    v = L.verdict({"A": a, "B": L.new_recipe("B", L.NOT_RUN, "clock")}, None)
    assert v["word"] == L.NOT_TRAINABLE and "recipe B: triggered but NOT_RUN" in v["incomplete"][0]
    half = recipe("A", L.DONE, [stage(1), stage(2, steps=9)])
    assert L.recipe_passes(half)[0] is False and L.passing_recipe({"A": half}) is None


# ------------------------------------------------------------------------------------------------ E: the trigger

def test_trigger_b():
    assert L.trigger_b(recipe("A")) == (False, [])
    assert L.trigger_b(recipe("A", L.DONE, [stage(1, reserved=76 * GB), stage(2, reserved=76 * GB)]))[0] is False
    t, why = L.trigger_b(recipe("A", L.DONE, [stage(1), stage(2, reserved=76 * GB + 1)]))
    assert t and why == ["stage 2: max_memory_reserved 76.000 GB > 76 GB"]
    t, why = L.trigger_b(recipe("A", L.OOM, [stage(1, steps=4, oom=True)]))
    assert t and why[0] == "stage 1: OOM at step 5"
    t, why = L.trigger_b(recipe("A", L.OOM, [stage(1), stage(2, steps=0, reserved=84 * GB, oom=True)]))
    assert t and len(why) == 2
    # not a trigger: too slow, an error that is not OOM, not run at all
    assert L.trigger_b(recipe("A", L.DONE, [stage(1), stage(2, slow=99.0)]))[0] is False
    assert L.trigger_b(recipe("A", L.ERROR, [stage(1, steps=2, error="NonFinite: loss")]))[0] is False
    assert L.trigger_b(L.new_recipe("A")) == (False, [])


# ------------------------------------------------------------------------------------------------ E: bit for bit

def test_compare_states_identical():
    a = {k: v.clone() for k, v in L.snapshot(FakeLM(3)).items()}
    b = dict(FakeLM(3).named_parameters())
    out = L.compare_states(a, b)
    assert out["identical"] is True and out["mark"] == L.REPLAY_SAME
    assert (out["tensors"], out["differing_tensors"], out["differing_values"], out["max_abs_difference"]) == (
        4, 0, 0, None)
    assert out["values"] == sum(p.numel() for p in FakeLM(3).parameters())


def test_compare_states_different():
    a, b = L.snapshot(FakeLM(3)), L.snapshot(FakeLM(3))
    b["emb.weight"][0, 0] += 0.25
    b["emb.weight"][5, 7] -= 0.5
    b["out.bias"][2] += 1.0
    out = L.compare_states(a, b)
    assert out["identical"] is False and out["mark"] == L.REPLAY_DIFF
    assert (out["differing_tensors"], out["differing_values"]) == (2, 3)
    assert out["differing_names"] == ["emb.weight", "out.bias"] and out["max_abs_difference"] == pytest.approx(1.0)


def test_compare_states_is_bitwise_not_numeric():
    a = {"w": torch.tensor([0.0, 1.0, float("nan")])}
    assert L.compare_states(a, {"w": a["w"].clone()})["identical"] is True          # the same NaN bits are equal
    b = {"w": torch.tensor([-0.0, 1.0, float("nan")])}
    out = L.compare_states(a, b)                                                    # -0.0 == 0.0 but the bits differ
    assert out["identical"] is False and out["differing_values"] == 1 and out["max_abs_difference"] == 0.0
    with pytest.raises(L.Stop):
        L.compare_states(a, {"v": a["w"]})
    with pytest.raises(L.Stop):
        L.compare_states(a, {"w": torch.zeros(4)})


# ------------------------------------------------------------------------------------------------ the fake runs

def test_run_recipe_a_passes(contract, tmp_path):
    r = Run(contract, tmp_path)
    v = r.go()
    segs = r.file["segments"]
    assert v["word"] == r.file["verdict"] == "TRAINABLE_A" and r.file["label"] == L.LABEL
    assert [segs[k]["status"] for k in L.SEGMENTS] == [L.DONE, L.NOT_NEEDED, L.DONE, L.DONE]
    assert r.commits == [L.SEG_A, L.SEG_REPLAY, L.SEG_BASELINE] and r.baseline_calls == 1
    assert r.used_8bit == [] and r.file["recipe_b_trigger"]["triggered"] is False
    a = segs[L.SEG_A]
    for st in a["stages"]:
        assert st["steps_run"] == 10 and len(st["step_seconds"]) == len(st["loss"]) == 10
        assert st["max_memory_reserved_gb"] == 41.0 and st["max_memory_allocated_gb"] == 40.0
        assert st["learning_rate"] == [pytest.approx(3e-05 * s / 30) for s in range(1, 11)]
    assert a["stages"][0]["parts"] == [["stage1", 8]] and a["stages"][1]["parts"] == [["stage2", 4], ["replay", 4]]
    assert a["gradient_checkpointing"] is False and a["passes"] is True
    rp = segs[L.SEG_REPLAY]
    assert rp["identical"] is True and rp["loss_equal_to_first_run"] is True and rp["recipe"] == "A"
    assert rp["stages"][0]["loss"] == a["stages"][0]["loss"]
    assert len(r.loaded) == 3 and not hasattr(r.loaded[0], "is_gradient_checkpointing")
    assert json.loads((r.out / R.MANIFEST_JSON).read_text())["verdict"] == "TRAINABLE_A"


def test_run_recipe_a_is_e2b_training(contract, tmp_path):
    """Recipe A's two stages leave the weights E2B's own train_stage leaves (10 + 10 steps, no checks)."""
    r = Run(contract, tmp_path)
    holder, rec = {}, L.new_recipe("A")
    R.segment_recipe(r.env, "A", rec, holder)
    ref = FakeLM()
    for spec in R.CT.direct_specs(contract, L.SEED, L.STEPS, L.STEPS):
        T.train_stage(ref, r.env.seqs, spec, contract, r.env.mode, "cpu", None, None, checks=False, streams_n=16)
    first = FakeLM()
    spec1 = R.CT.direct_specs(contract, L.SEED, L.STEPS, L.STEPS)[0]
    T.train_stage(first, r.env.seqs, spec1, contract, r.env.mode, "cpu", None, None, checks=False, streams_n=16)
    assert L.compare_states(holder["A"], dict(first.named_parameters()))["identical"] is True
    assert L.compare_states(dict(r.loaded[0].named_parameters()), dict(ref.named_parameters()))["identical"] is True


def test_run_a_oom_then_recipe_b(contract, tmp_path):
    r = Run(contract, tmp_path, loads=[lambda: FakeLM(oom_at=14)],                # A: OOM at step 4 of stage 2
            memory={"step_A_stage2": (80 * GB, 84 * GB)})
    v = r.go()
    segs = r.file["segments"]
    assert v["word"] == "TRAINABLE_B" and v["recipe"] == "B"
    assert [segs[k]["status"] for k in L.SEGMENTS] == [L.OOM, L.DONE, L.DONE, L.DONE]
    a2 = segs[L.SEG_A]["stages"][1]
    assert a2["oom"] is True and a2["steps_run"] == 3 and "out of memory" in a2["oom_message"]
    assert a2["max_memory_reserved_gb"] == 84.0
    assert r.file["recipe_b_trigger"]["triggered"] is True and len(r.file["recipe_b_trigger"]["reasons"]) == 2
    assert r.commits == [L.SEG_A, L.SEG_B, L.SEG_REPLAY, L.SEG_BASELINE]
    assert len(r.used_8bit) == 3                                                    # B stage 1, B stage 2, replay
    assert segs[L.SEG_B]["gradient_checkpointing"] is True and segs[L.SEG_REPLAY]["gradient_checkpointing"] is True
    assert r.loaded[1].is_gradient_checkpointing and r.loaded[2].is_gradient_checkpointing
    assert not hasattr(r.loaded[3], "is_gradient_checkpointing")                    # the N baseline: plain
    assert segs[L.SEG_REPLAY]["recipe"] == "B" and segs[L.SEG_REPLAY]["identical"] is True
    assert T.make_optimizer.__module__ == "metrix_e2b.train"                        # the patch is taken back


def test_run_b_trigger_by_reserved_memory(contract, tmp_path):
    r = Run(contract, tmp_path, memory={"step_A_stage1": (75 * GB, 76 * GB + 1)})
    v = r.go()
    assert v["word"] == "TRAINABLE_B" and r.file["segments"][L.SEG_A]["status"] == L.DONE
    assert r.file["recipe_b_trigger"]["reasons"] == ["stage 1: max_memory_reserved 76.000 GB > 76 GB"]
    assert r.file["segments"][L.SEG_A]["passes"] is False


def test_run_both_recipes_fail(contract, tmp_path):
    big = (80 * GB, 82 * GB)
    r = Run(contract, tmp_path, memory={k: big for k in ("step_A_stage1", "step_A_stage2", "step_B_stage1",
                                                         "step_B_stage2")})
    v = r.go()
    segs = r.file["segments"]
    assert v["word"] == L.NOT_TRAINABLE and v["recipe"] is None and v["incomplete"] == []
    assert [segs[k]["status"] for k in L.SEGMENTS] == [L.DONE, L.DONE, L.NOT_RUN, L.NOT_RUN]
    assert r.commits == [L.SEG_A, L.SEG_B] and r.baseline_calls == 0 and len(r.loaded) == 2


def test_run_too_slow_does_not_start_b(contract, tmp_path):
    r = Run(contract, tmp_path, seconds={"step_A_stage2": 21.0})
    v = r.go()
    segs = r.file["segments"]
    assert v["word"] == L.NOT_TRAINABLE and "20 s" in v["reasons"][0]
    assert [segs[k]["status"] for k in L.SEGMENTS] == [L.DONE, L.NOT_NEEDED, L.NOT_RUN, L.NOT_RUN]
    assert r.used_8bit == [] and r.baseline_calls == 0


def test_run_replay_diff(contract, tmp_path):
    r = Run(contract, tmp_path, loads=[FakeLM, lambda: FakeLM(seed=1)])              # the second load differs
    v = r.go()
    segs = r.file["segments"]
    assert v["word"] == L.NOT_TRAINABLE and v["recipe"] == "A" and "REPLAY_DIFF" in v["reasons"][0]
    rp = segs[L.SEG_REPLAY]
    assert rp["status"] == L.DONE and rp["why"] == L.REPLAY_DIFF and rp["identical"] is False
    assert rp["differing_tensors"] >= 2 and rp["max_abs_difference"] > 0
    assert segs[L.SEG_BASELINE]["status"] == L.NOT_RUN and r.baseline_calls == 0
    assert r.commits == [L.SEG_A, L.SEG_REPLAY]


def test_run_error_in_a_segment_is_recorded(contract, tmp_path):
    def broken():
        raise RuntimeError("disk gone")
    r = Run(contract, tmp_path, loads=[broken])
    v = r.go()
    segs = r.file["segments"]
    assert segs[L.SEG_A]["status"] == L.ERROR and "disk gone" in segs[L.SEG_A]["why"]
    assert v["word"] == L.NOT_TRAINABLE and v["incomplete"] and segs[L.SEG_B]["status"] == L.NOT_NEEDED
    assert r.commits == [L.SEG_A]


def test_run_no_new_segment_from_55_minutes(contract, tmp_path):
    r = Run(contract, tmp_path)
    r.t[0] = 1000.0 + L.SOFT_SECONDS                                                # exactly 55 minutes
    v = r.go()
    segs = r.file["segments"]
    assert [segs[k]["status"] for k in L.SEGMENTS] == [L.NOT_RUN, L.NOT_NEEDED, L.NOT_RUN, L.NOT_RUN]
    assert "3300" in segs[L.SEG_A]["why"] and v["word"] == L.NOT_TRAINABLE and v["incomplete"]
    assert r.commits == [] and r.loaded == []

    class Late(Run):                                                                # the clock passes 55 min during A
        def __init__(self, *a, **k):
            super().__init__(*a, **k)
            inner = self.env.commit

            def commit(seg):
                inner(seg)
                self.t[0] = 1000.0 + L.SOFT_SECONDS + 1
            self.env.commit = commit
    r = Late(contract, tmp_path / "late")
    v = r.go()
    segs = r.file["segments"]
    assert [segs[k]["status"] for k in L.SEGMENTS] == [L.DONE, L.NOT_NEEDED, L.NOT_RUN, L.NOT_RUN]
    assert v["word"] == L.NOT_TRAINABLE and v["incomplete"] == ["replay check of recipe A: NOT_RUN"]


def test_running_segment_is_on_disk_before_it_ends(contract, tmp_path):
    seen = []
    r = Run(contract, tmp_path)

    def load_base():
        seen.append(json.loads((r.out / R.TRAIN_JSON).read_text())["segments"][L.SEG_A]["status"])
        return FakeLM()
    r.env.load_base = load_base
    r.go()
    assert seen[0] == L.RUNNING


def test_stop_inside_a_segment_ends_the_run(contract, tmp_path):
    r = Run(contract, tmp_path)
    r.env.expected_parameters = 1
    with pytest.raises(L.Stop):
        r.go()
    assert json.loads((r.out / R.TRAIN_JSON).read_text())["segments"][L.SEG_A]["status"] == L.ERROR
    assert r.commits == []


# ------------------------------------------------------------------------------------------------ recipes

def test_recipes_and_contract(contract):
    got = R.check_plan(contract)
    assert got["learning_rate_peak"] == 3e-05 and got["warmup_steps"] == 30 and got["weight_decay"] == 0.0
    a, b = L.RECIPES["A"], L.RECIPES["B"]
    diff = sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))
    assert diff == ["differs_from_A", "gradient_checkpointing", "gradient_checkpointing_how", "name", "optimizer",
                    "optimizer_state"]
    assert a["steps_per_stage"] == 10 and a["seed"] == 101 and a["sentences_per_step"] == 8
    bad = copy.deepcopy(L.RECIPE_COMMON)
    bad["learning_rate_peak"] = 1e-4
    old, L.RECIPE_COMMON = L.RECIPE_COMMON, bad
    try:
        with pytest.raises(L.Stop):
            R.check_plan(contract)
    finally:
        L.RECIPE_COMMON = old


def test_recipe_b_optimizer(contract):
    m = FakeLM()
    tr = contract.v1b.training
    opt = R.make_optimizer_8bit(T.trainable_parameters(m), tr, 3e-05, 0.0)
    ref = T.make_optimizer(T.trainable_parameters(m), tr, 3e-05, 0.0)
    assert type(opt).__name__ == "AdamW8bit" and type(ref).__name__ == "AdamW"
    for g, h in zip(opt.param_groups, ref.param_groups):
        assert [id(p) for p in g["params"]] == [id(p) for p in h["params"]]
        assert (g["lr"], tuple(g["betas"]), g["eps"], g["weight_decay"]) == (h["lr"], tuple(h["betas"]), h["eps"],
                                                                            h["weight_decay"])
    assert opt.args.optim_bits == 8 and opt.args.min_8bit_size == 4096
    m.emb.weight.grad, m.norm.grad = torch.ones_like(m.emb.weight), torch.ones_like(m.norm)
    opt.step()
    assert opt.state[m.emb.weight]["state1"].dtype == torch.uint8                   # >= 4096 values: 8-bit state
    assert opt.state[m.norm]["state1"].dtype == torch.float32                       # a small tensor: float32 state
    import bitsandbytes
    assert bitsandbytes.__version__ == L.BITSANDBYTES_VERSION == R.check_bitsandbytes()
    lock = (HERE / "requirements_base4b.lock").read_text(encoding="utf-8")
    assert "bitsandbytes==%s \\\n    --hash=sha256:" % L.BITSANDBYTES_VERSION in lock
    assert [ln for ln in lock.splitlines() if ln and not ln.startswith(("#", " "))] == [
        "bitsandbytes==%s \\" % L.BITSANDBYTES_VERSION]


def test_checkpointing_must_be_on():
    R.enable_checkpointing(FakeLM())
    with pytest.raises(L.Stop):
        R.enable_checkpointing(SimpleNamespace(gradient_checkpointing_enable=lambda: None))


def test_oom_is_recognised():
    assert R.is_oom(torch.OutOfMemoryError("x")) and R.is_oom(RuntimeError("CUDA error: out of memory"))
    assert not R.is_oom(RuntimeError("shape mismatch")) and not R.is_oom(ValueError("out of memory"))


# ------------------------------------------------------------------------------------------------ D2: the checks

def test_revision_is_the_one_of_part_a():
    assert L.MODEL_REVISION == "1cfa9a7208912126459214e8b04321603b3df60c" and L.MODEL_REPO == "Qwen/Qwen3-4B"
    assert R.check_rules_line() == "Qwen/Qwen3-4B @ 1cfa9a7208912126459214e8b04321603b3df60c"
    with pytest.raises(L.Stop):
        R.check_rules_line("- 模型：Qwen/Qwen3-1.7B @ 70d244cc86ccca08cf5af4e1e306ecf908b1ad5e\n")
    ref = R.reference_model()
    assert ref["revision"] == L.MODEL_REVISION and ref["actual_parameters"] == 4022468096
    assert sum(f["path"].endswith(".safetensors") for f in ref["files"]) == 3
    owner = (HERE / "OWNER_MESSAGE.md").read_text(encoding="utf-8")
    assert L.MODEL_REVISION in owner and owner.splitlines()[2] == L.LABEL


def make_snapshot(d, files, revision=L.MODEL_REVISION):
    meta = d / ".cache" / "huggingface" / "download"
    meta.mkdir(parents=True)
    for name, data in files.items():
        (d / name).write_bytes(data)
        (meta / ("%s.metadata" % name)).write_text("%s\nabc\n0.0\n" % revision, encoding="utf-8")


def test_check_files(tmp_path):
    files = {"config.json": b"{}", "model-00001-of-00001.safetensors": b"weights", "tokenizer.json": b"tok"}
    d, tok = tmp_path / "m", tmp_path / "qwen_tokenizer"
    d.mkdir()
    tok.mkdir()
    make_snapshot(d, files)
    (tok / "tokenizer.json").write_bytes(b"tok")
    listed = R.list_files(d)
    assert [f["path"] for f in listed] == sorted(files) and listed[1]["bytes"] == 7     # .cache is not listed
    ref = {"files": copy.deepcopy(listed)}
    out = R.check_files(d, listed, ref, tok, ("tokenizer.json",))
    assert out["equal_to_base_select_record"] and out["tokenizer_files_equal_e2b"]["tokenizer.json"]["equal"]
    other = copy.deepcopy(ref)
    other["files"][1]["sha256"] = "0" * 64
    with pytest.raises(L.Stop, match="model-00001-of-00001.safetensors"):
        R.check_files(d, listed, other, tok, ("tokenizer.json",))
    (tok / "tokenizer.json").write_bytes(b"another tokenizer")
    with pytest.raises(L.Stop, match="tokenizer files are not E2B's"):
        R.check_files(d, listed, ref, tok, ("tokenizer.json",))
    (tok / "tokenizer.json").write_bytes(b"tok")
    (d / ".cache" / "huggingface" / "download" / "config.json.metadata").write_text("f" * 40 + "\n")
    with pytest.raises(L.Stop, match="downloaded from revision"):
        R.check_files(d, listed, ref, tok, ("tokenizer.json",))
    e = tmp_path / "noweights"
    e.mkdir()
    make_snapshot(e, {"config.json": b"{}"})
    with pytest.raises(L.Stop, match="no safetensors"):
        R.check_files(e, R.list_files(e), {"files": R.list_files(e)}, tok, ())


# ------------------------------------------------------------------------------------------------ D1: the clock

def test_clock_and_watchdog(tmp_path):
    t = [50.0]
    c = L.Clock(tmp_path / "w" / "clock.json", now=lambda: t[0])
    t[0] = 50.0 + L.SOFT_SECONDS - 1
    assert c.may_start_segment() and c.elapsed() == c.seconds() == L.SOFT_SECONDS - 1
    t[0] += 1
    assert not c.may_start_segment()
    again = L.Clock(tmp_path / "w" / "clock.json", now=lambda: t[0])                # a second command: the same clock
    assert again.start == 50.0 and again.elapsed() == L.SOFT_SECONDS
    assert json.loads((tmp_path / "w" / "clock.json").read_text())["label"] == L.LABEL
    t[0] = 50.0 + L.HARD_SECONDS
    fired = []
    L.start_watchdog(c, exit_fn=fired.append).join(5)
    assert fired == [L.HARD_EXIT]
    with pytest.raises(L.Stop):
        with L.operation(c, "cpu", {}, {})("load", "x"):
            pass
    assert (L.SOFT_SECONDS, L.HARD_SECONDS) == (3300, 3600)


def test_operation_records_seconds_also_on_error(tmp_path):
    c = L.Clock(tmp_path / "clock.json")
    secs, peaks = {}, {}
    op = L.operation(c, "cpu", secs, peaks)
    with op("a", "x") as rec:
        pass
    with pytest.raises(ValueError):
        with op("a", "y") as rec2:
            raise ValueError("boom")
    assert rec["seconds"] >= 0 and rec2["seconds"] >= 0 and secs["a"] == rec["seconds"] + rec2["seconds"]
    assert peaks == {} and "memory" not in rec


# ------------------------------------------------------------------------------------------------ C: the baselines

def test_baseline_differences():
    d = L.baseline_differences({"d2prime": 0.6257, "gsm8k": 0.845, "ifeval_loose": 0.60},
                               {"d2prime": 0.5757142857, "gsm8k": 0.845, "ifeval_loose": 0.66})
    assert d["d2prime"]["difference_vs_message"] == pytest.approx(0.05)
    assert d["gsm8k"]["difference_vs_message"] == 0.0
    assert d["ifeval_loose"]["difference_vs_message"] == pytest.approx(-0.06)
    assert d["d2prime"]["difference_vs_sb4_record"] == pytest.approx(0.6257 - 0.5757142857)
    assert {k: v["noise_line"] for k, v in d.items()} == {"d2prime": 0.03, "gsm8k": 0.05, "ifeval_loose": 0.06}
    assert L.NOISE_LINES["D1-diff"] == 0.0555 and "沿用" in L.NOISE_NOTE
    assert L.N_17B_MESSAGE == {"d2prime": "0.5757", "gsm8k": "0.845", "ifeval_loose": "0.660"}


# ------------------------------------------------------------------------------------------------ documents

PLACEHOLDER = re.compile(r"<[^<>\n'\"|&;$()]*[A-Za-z\u4e00-\u9fff][^<>\n'\"|&;$()]*>|\bYOUR_|\bTODO\b|\bXXX\b|"
                         r"\.\.\.|…|替换为|填入|占位")


def code_blocks(text):
    return re.findall(r"```bash\n(.*?)```", text, flags=re.DOTALL)


def test_runbook_commands_have_no_placeholders():
    text = (HERE / "RUN_ON_A100.md").read_text(encoding="utf-8")
    assert text.splitlines()[0] == L.LABEL
    blocks = code_blocks(text)
    assert len(blocks) >= 10
    for b in blocks:
        for line in b.splitlines():
            assert not PLACEHOLDER.search(line.replace("<<'EOF'", "")), line
    joined = "\n".join(blocks)
    assert "run_base4b.py --inputs \"$INPUTS\" --work \"$WORK/base4b\"" in joined
    assert "--preflight" in joined and "requirements_base4b.lock" in joined
    assert "push --force" not in joined and "push -f" not in joined and "--tags" not in joined
    assert "git add ." not in joined and "git add -A" not in joined and "git add -u" not in joined
    assert L.MODEL_REVISION in text and "55 分钟" in text and "60 分钟" in text
    # the placeholder pattern itself finds what it should
    for bad in ("cd <repo>", "export TOKEN=YOUR_TOKEN", "python x.py ...", "git commit -m <消息>"):
        assert PLACEHOLDER.search(bad), bad
    for good in ("cat > f <<'EOF'".replace("<<'EOF'", ""), "echo \"exit=$?\"", "{ date -u; } 2>&1 | tee -a \"$E\""):
        assert not PLACEHOLDER.search(good), good


def test_readme_holds_the_lines():
    text = (HERE / "README.md").read_text(encoding="utf-8")
    assert text.splitlines()[0] == L.LABEL
    for word in ("TRAINABLE_A", "TRAINABLE_B", "NOT_TRAINABLE", "REPLAY_DIFF", "76 GB", "20 秒", "运行日不得改",
                 "沿用", "0.0555", "0.5757", "0.845", "0.660", L.MODEL_REVISION):
        assert word in text, word
    res = R.new_result({})
    assert res["lines"]["max_memory_reserved_limit_gb"] == 76 and res["lines"]["stage2_step_seconds_limit"] == 20
    assert list(res["segments"]) == list(L.SEGMENTS) and list(res)[0] == "label"
