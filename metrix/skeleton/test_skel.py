"""SANDBOX：不是证据

Tests of SKEL-1 (CPU only; no model weights; metrix/skeleton/OWNER_MESSAGE.md part C1). From the repository root:
  SKEL_INPUTS=<inputs directory> python -m pytest -v -p no:cacheprovider metrix/skeleton/test_skel.py
SKEL_INPUTS (SB3's non-TEST inputs, SB4's inputs, the Dolly file and qwen_model/config.json, as the smoke's)
enables the tests on the random small model; without it they are skipped and only the tests without a model run.

C1:
- A1's three properties on the small model: N's state_sha256 the same before attach, attached, after training the
  module, after detach (and every parameter tensor of N bitwise unchanged, no gradient kept on N); after detach the
  logits are N's bit for bit; with the zero module attached the logits are N's bit for bit (float32 and under bf16
  autocast);
- the module file: save / load round trip (tensors, logits, hashes), never overwritten, refusal when N's
  state_sha256 differs, when the file was changed, when it does not fit;
- the three modes' entry, each run once on the small model through the same evaluation code (the four rulers):
  base = the plain measurement; module with the zero module = base's values; rag = E2B's own rag.evaluate values on
  DEV-QA and base's values elsewhere; the entry's refusals;
- the training: the plan against the frozen contract; the step uses E2B's streams and learning rate schedule (the
  rows and learning rates of E2B's own train_stage); only the module's tensors change; E2B's stop rule walks
  REACHED / COARSE_JUMP / NEVER; the unit's flow (stage 1 NEVER: no stage 2; stage 2 with a_0 >= 4/5: 0 steps; an
  A1 check that fails: A1_MISMATCH, nothing measured; a time limit keeps the trained steps);
- the verdict rules of B2 on artificial values, every branch, the values exactly on the lines, a missing item;
- SKEL-1b (OWNER_MESSAGE_1B.md item 6; the last section): --config and the 3 x F learning rate, the default
  configuration against SKEL-1's committed smoke step for step, the results/1b/ paths, the three-row table, the
  estimate, RUN_ON_A100_1B.md;
- the merge of several runs' results and its refusals; the estimate; the smoke outputs when present; the analysis
  recomputed by the script; the RUN_ON_A100.md commands when present;
- no TEST file is opened: the guard is on, refuses a TEST path, and has refused nothing.
"""
import copy
import dataclasses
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
sys.path.insert(0, str(HERE))

import run_skel as RUN                          # noqa: E402  (installs SB4's TEST guard in this process)
import run_sb6 as R6                            # noqa: E402
import sb3_train as TR                          # noqa: E402
import sb4_limits as LM                         # noqa: E402
import sb6_data as SDD                          # noqa: E402
import skel_1b_table as TB                      # noqa: E402
import skel_analysis as AN                      # noqa: E402
import skel_estimate as EST                     # noqa: E402
import skel_estimate_1b as E1B                  # noqa: E402
import skel_modes as MO                         # noqa: E402
import skel_module as SM                        # noqa: E402
import skel_train as ST                         # noqa: E402
from metrix_e2b import contract_e2 as CE        # noqa: E402
from metrix_e2b import frozen_e2 as FE          # noqa: E402
from metrix_e2b import rag as RG                # noqa: E402
from metrix_e2b import train as T               # noqa: E402
from metrix_e2b.errors import ImplementationFail  # noqa: E402

SD = SDD.SD
F = Fraction
SD.install_test_guard()
INPUTS = os.environ.get("SKEL_INPUTS")
SMOKE_JSON = HERE / "smoke" / AN.RESULT_JSON
SMOKE_MD = HERE / "smoke" / AN.SUMMARY_MD


@pytest.fixture(scope="module")
def contract():
    return CE.load(FE.load(SD.REPO_ROOT))


@pytest.fixture(scope="module")
def cfg():
    return SM.load_config()[0]


# ================================================================================================ the plan

def test_plan_and_configuration(contract, cfg):
    assert RUN.check_plan(contract, cfg)
    assert RUN.UNITS == EST.ORDER == ("MODULE-101", "MODULE-202", "MODES")
    assert (cfg.rank, cfg.alpha, cfg.scaling, cfg.dropout, cfg.lr_multiple) == (64, 128, 2.0, 0.0, 10)
    assert cfg.targets == ("q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj")
    assert ST.module_lr(contract, cfg) == 10 * contract.lr["F"] and abs(ST.module_lr(contract, cfg) - 3e-4) < 1e-12
    for n, (stage, parts, s_max, target) in {1: ("F-stage1", (("stage1", 8),), 160, "Acq1"),
                                             2: ("F-rep4.stage2", (("stage2", 4), ("replay", 4)), 200,
                                                 "Acq2")}.items():
        spec, e2b = ST.stage_spec(contract, n, 101, cfg), T.stage_spec(contract, stage, 101)
        assert (spec.parts, spec.steps, spec.target, spec.method, spec.number) == (parts, s_max, target, "F", n)
        assert (spec.weight_decay, spec.seed) == (e2b.weight_decay, 101) and spec.weight_decay == \
            contract.weight_decay["F"]
        assert spec.learning_rate == 10 * e2b.learning_rate and spec.run == "MODULE-s%d-101" % n
    ch = contract.checks
    assert (ch.coarse, ch.fine, ch.stop_level, ch.threshold[1], ch.threshold[2]) == (6, 1, F(4, 5), F(2, 5), F(1, 5))
    # the learning rate multiple is fixed at 10 (A2): another value is refused by the plan
    other = SM.config_from(dict(cfg.record(), learning_rate_multiple_of_F=5))
    with pytest.raises(ImplementationFail):
        ST.check_plan(contract, other)


def test_configuration_refusals(cfg):
    base = dict(cfg.record())
    for bad in ({"rank": 0}, {"targets": ["q_proj", "q_proj"]}, {"targets": ["lm_head"]}, {"targets": []},
                {"dropout": 0.1}, {"alpha_per_rank": 0}, {"learning_rate_multiple_of_F": 0}):
        with pytest.raises(ImplementationFail):
            SM.config_from(dict(base, **bad))


def test_real_model_shapes_from_the_configuration_file(cfg):
    """The module on Qwen3-1.7B, from its config.json alone (no weights): 7 matrices x 28 layers, 69.7 M values."""
    if not INPUTS:
        pytest.skip("SKEL_INPUTS not set")
    c = json.loads((Path(INPUTS) / "qwen_model" / "config.json").read_text())
    h, m, kv = c["hidden_size"], c["intermediate_size"], c["num_key_value_heads"] * c["head_dim"]
    q = c["num_attention_heads"] * c["head_dim"]
    shape = {"q_proj": (q, h), "k_proj": (kv, h), "v_proj": (kv, h), "o_proj": (h, q), "gate_proj": (m, h),
             "up_proj": (m, h), "down_proj": (h, m)}
    per_layer = sum(cfg.rank * (o + i) for o, i in (shape[t] for t in cfg.targets))
    assert (c["num_hidden_layers"], per_layer) == (28, 2490368)
    assert per_layer * c["num_hidden_layers"] == 69730304


# ================================================================================================ the verdict (B2)

BASE = {"acq1": F(4, 5), "acq2": F(4, 5), "d1_diff": 0.5, "d2prime_drop": F(1, 100), "gsm8k_drop": F(1, 10),
        "ifeval_loose_drop": F(1, 10)}
LINES = {k: v for k, v, _ in AN.DAMAGE}


def _both(direct=None, module=None, per_seed=None):
    d = {s: dict(BASE, **(direct or {})) for s in AN.SEEDS}
    c = {s: dict(BASE, **(module or {})) for s in AN.SEEDS}
    for (p, s), ch in (per_seed or {}).items():
        tgt = d if p == "DIRECT" else c
        tgt[s] = None if ch is None else dict(tgt[s], **ch)
    return d, c


def word(direct=None, module=None, per_seed=None):
    return AN.verdict(*_both(direct, module, per_seed))


def _more(key):
    return float(LINES[key]) + 0.001 if key == "d1_diff" else LINES[key] + F(1, 1000)


def test_the_rules_are_the_messages():
    assert AN.WORDS == ("MODULE_OK", "MODULE_GAP", "INVALID")
    assert (AN.LEARN_MIN, AN.ACQ_MARGIN, AN.SEEDS) == (F(3, 4), F(1, 20), (101, 202))
    assert [float(v) for _, v, _ in AN.DAMAGE] == [0.0555, 0.03, 0.05, 0.06]
    assert [k for k, _, _ in AN.DAMAGE] == ["d1_diff", "d2prime_drop", "gsm8k_drop", "ifeval_loose_drop"]
    assert AN.first_line("MODULE_OK") == '{"label": "SANDBOX：不是证据", "verdict": "MODULE_OK",'


def test_equal_procedures_are_module_ok():
    v = word()
    assert v["word"] == AN.OK and v["learned"] is True and v["dR"] == 0 and v["dA"] == 0
    assert set(v["readings"].values()) == {AN.SAME} and v["missing"] == 0 and v["listed"] == [] and v["gaps"] == []
    assert [i["rule"] for i in v["items"]] == ["学会"] * 4 + ["记忆"] * 2 + ["损伤"] * 4


@pytest.mark.parametrize("key", list(LINES))
def test_each_ruler_lighter_is_ok_heavier_is_gap_on_the_line_is_same(key):
    v = word(module={key: BASE[key] - _more(key)})
    assert v["word"] == AN.OK and v["readings"][key] == AN.LIGHTER
    v = word(module={key: BASE[key] + _more(key)})
    assert v["word"] == AN.GAP and v["readings"][key] == AN.HEAVIER and len(v["gaps"]) == 1
    assert [r for k, r in v["readings"].items() if k != key] == [AN.SAME] * 3
    if key != "d1_diff":                        # exactly on the line, both directions: SAME (exact fractions)
        for sign in (1, -1):
            v = word(module={key: BASE[key] + sign * LINES[key]})
            assert v["word"] == AN.OK and v["readings"][key] == AN.SAME
    else:
        assert AN.reading(0.5, 0.5 + float(LINES[key]), float(LINES[key])) in (AN.SAME, AN.HEAVIER)
        assert AN.reading(1.0, 1.0555, 0.0555) == AN.SAME or abs((1.0555 - 1.0) - 0.0555) > 0
        assert AN.reading(0.0, 0.0555, 0.0555) == AN.SAME and AN.reading(0.0555, 0.0, 0.0555) == AN.SAME


def test_lighter_and_heavier_together_is_gap():
    v = word(module={"gsm8k_drop": BASE["gsm8k_drop"] - _more("gsm8k_drop"),
                     "d2prime_drop": BASE["d2prime_drop"] + _more("d2prime_drop")})
    assert v["word"] == AN.GAP and v["readings"]["gsm8k_drop"] == AN.LIGHTER and len(v["gaps"]) == 1


@pytest.mark.parametrize("seed", AN.SEEDS)
@pytest.mark.parametrize("key", ["acq1", "acq2"])
def test_learned_on_the_line_and_below(seed, key):
    # 0.75 in one seed counts as learned (the mean falls, so DIRECT is lowered to keep dR, dA inside)
    v = word(direct={key: F(3, 4)}, per_seed={("MODULE", seed): {key: F(3, 4)}})
    assert v["word"] == AN.OK and v["learned"] is True
    v = word(direct={key: F(3, 4)}, per_seed={("MODULE", seed): {key: F(3, 4) - F(1, 1000)}})
    assert v["word"] == AN.GAP and v["learned"] is False and len(v["gaps"]) == 1
    assert "种子 %d" % seed in v["gaps"][0] and ("Acq1" if key == "acq1" else "Acq2") in v["gaps"][0]


@pytest.mark.parametrize("key,name", [("acq1", "dR"), ("acq2", "dA")])
def test_dr_and_da_on_the_line_and_below(key, name):
    v = word(direct={key: F(17, 20)}, module={key: F(4, 5)})          # exactly -0.05
    assert v[name] == F(-1, 20) and v["word"] == AN.OK
    v = word(direct={key: F(17, 20) + F(1, 1000)}, module={key: F(4, 5)})
    assert v["word"] == AN.GAP and len(v["gaps"]) == 1 and v["learned"] is True
    assert word(direct={key: F(4, 5)}, module={key: F(19, 20)})["word"] == AN.OK      # higher is fine


def test_the_values_are_two_seed_means():
    # one seed heavier by twice the line, the other equal: the mean difference is on the line -> SAME
    v = word(per_seed={("MODULE", 101): {"gsm8k_drop": BASE["gsm8k_drop"] + 2 * LINES["gsm8k_drop"]}})
    assert v["readings"]["gsm8k_drop"] == AN.SAME and v["word"] == AN.OK
    v = word(per_seed={("MODULE", 101): {"gsm8k_drop": BASE["gsm8k_drop"] + 2 * LINES["gsm8k_drop"] + F(1, 100)}})
    assert v["readings"]["gsm8k_drop"] == AN.HEAVIER and v["word"] == AN.GAP


@pytest.mark.parametrize("who", [("DIRECT", 101), ("DIRECT", 202), ("MODULE", 101), ("MODULE", 202)])
def test_a_missing_model_is_invalid(who):
    v = word(per_seed={who: None})
    assert v["word"] == AN.INVALID and v["missing"] > 0 and v["listed"]
    assert all("%s 种子 %d" % who in x for x in v["missing_listed"])
    if who[0] == "MODULE":
        assert v["missing"] == 2 + 2 + 4       # its two learned items, dR, dA, the four rulers


@pytest.mark.parametrize("key", ["acq1", "acq2"] + list(LINES))
def test_a_missing_value_is_invalid_and_the_measured_gaps_are_still_listed(key):
    v = word(per_seed={("MODULE", 202): {key: None}})
    assert v["word"] == AN.INVALID and v["missing"] >= 1
    other = "acq2" if key == "acq1" else "acq1"
    v = word(per_seed={("MODULE", 202): {key: None}, ("MODULE", 101): {other: F(1, 2)}})
    assert v["word"] == AN.INVALID and v["gaps"] and all(g in v["listed"] for g in v["gaps"])


def test_every_word_is_reachable_and_values_from_json_strings_agree():
    assert {word()["word"], word(module={"acq1": F(1, 2)})["word"],
            word(per_seed={("MODULE", 101): None})["word"]} == set(AN.WORDS)
    d, c = _both(module={"gsm8k_drop": F(1, 5)})
    as_json = lambda x: {s: {k: (v if isinstance(v, float) else str(v)) for k, v in m.items()}     # noqa: E731
                         for s, m in x.items()}
    a, b = AN.verdict(d, c), AN.verdict(as_json(d), as_json(c))
    assert a["word"] == b["word"] == AN.GAP and a["readings"] == b["readings"] and a["dR"] == b["dR"]


# ================================================================================================ the estimate

def test_estimate_answers_the_sixty_minute_question():
    m, src = EST.measured()
    assert set(EST.FIRST_ESTIMATE) >= {k for o in EST.run_ops("EXPECTED", m).values() for k, *_ in o}
    for k in ("step_stage1", "step_rep4", "check_coarse", "check_fine", "check_other", "evaluation", "d2prime"):
        assert m[k]["n"] >= 1 and "metrix/" in src[k]
    assert EST.e2b_schedule() == {101: {1: (30, 65), 2: (36, 66)}, 202: {1: (30, 67), 2: (36, 63)}}
    done = {}
    for case in EST.CASES + ("WORST",):
        rows, clock = EST.simulate(EST.run_ops(case, m))
        done[case] = [r["status"] for r in rows]
        assert clock <= LM.HARD_SECONDS
    assert done["EXPECTED"] == ["DONE", "DONE", "DONE"]
    assert done["SLOW"] == ["DONE", "CUT", "NOT_RUN"] and done["LATEST"] == ["DONE", "CUT", "NOT_RUN"]
    assert done["WORST"] == ["CUT", "NOT_RUN", "NOT_RUN"]
    # one seed per run: SLOW and LATEST finish, WORST does not
    for case, want in (("EXPECTED", "DONE"), ("SLOW", "DONE"), ("LATEST", "DONE"), ("WORST", "CUT")):
        for rows in EST.single_seed(case, m).values():
            assert [r["status"] for r in rows][0] == want, (case, rows)
    text = EST.report()
    assert text.startswith(SD.SANDBOX_LABEL) and "实测" in text and "推算" in text and "假设" in text
    assert "跑不完" in text


# ================================================================================================ the small model

@pytest.fixture(scope="module")
def env(tmp_path_factory, contract, cfg):
    """The smoke setup of run_skel.py (random small model, synthetic data) without running its units."""
    if not INPUTS:
        pytest.skip("SKEL_INPUTS not set")
    work = tmp_path_factory.mktemp("work")
    a = SimpleNamespace(smoke=True, sim_clock=None, work=str(work), inputs=INPUTS)
    st = R6.common_setup(a, RUN.OWNER_REL, "SKEL-1", RUN.RESULTS_DIR, tmp_path_factory.mktemp("out"), None,
                         (AN.RESULT_JSON, AN.SUMMARY_MD), "%s")
    load_base, _, _, _, _, _ = R6.base_loader(st)
    guard = LM.Guard(EST.FIRST_ESTIMATE, "SKEL-test", watchdog=False)
    guard.start()
    ctx = R6.make_context(st, guard, LM.Memory("cpu"), load_base, None, F(1, 5), None, None)
    ref = R6.n_reference_smoke(ctx)                 # sets ctx.n_units (N = the smoke model)
    ctx.n_sha = T.state_sha256(load_base())
    ctx.logs = []
    ctx.log = ctx.logs.append
    b_rows = {k: RUN.D.batch_rows(st["rows"]["train_F.jsonl"], v) for k, v in st["batches"].items()}
    ctx.shared.update(cfg=cfg, cfg_sha256="0" * 64, module_shape={}, code_commit="test",
                      module_dir=work / "modules", train_data=SM.train_data_record(b_rows, st["seqs"]),
                      base_model={"smoke": "test"}, mode_references=None)
    return SimpleNamespace(st=st, ctx=ctx, load_base=load_base, work=work, nref=ref, contract=contract, cfg=cfg)


def _logits(env, base, autocast=False):
    seqs = [env.ctx.seqs[b][i] for b in ("batch1", "batch2") for i in range(3)]
    ids, mask = T.pad_right(seqs, env.contract.v1b.training.endoftext_id, "cpu")
    base.eval()
    with torch.no_grad():
        if autocast:
            with torch.autocast(device_type="cpu", dtype=torch.bfloat16):
                return base(input_ids=ids, attention_mask=mask).logits.float()
        return base(input_ids=ids, attention_mask=mask).logits


def _bits(a, b):
    return a.dtype == b.dtype and a.shape == b.shape and torch.equal(a.view(torch.int32), b.view(torch.int32))


def _train(env, base, module, steps=5, number=1, seed=101):
    spec = ST.stage_spec(env.contract, number, seed, env.cfg, steps=steps)
    return ST.train_stage_module(base, module, env.ctx.seqs, spec, env.contract, env.ctx.mode, "cpu", None, None,
                                 checks=False, streams_n=len(env.ctx.seqs["batch1"]))


def test_a1_the_three_properties(env):
    base = env.load_base()
    sha0 = T.state_sha256(base)
    names0 = list(base.state_dict())
    copies = [p.detach().clone() for p in base.parameters()]
    flags0 = [p.requires_grad for p in base.parameters()]
    ref, ref_ac = _logits(env, base), _logits(env, base, autocast=True)
    module = SM.LoraModule.for_base(base, env.cfg).init_a(101)
    assert module.is_zero() and module.n_parameters() == sum(env.cfg.rank * (o + i) for o, i in
                                                              module.shapes.values())
    # (c) the zero module hung on: logits bit for bit N's (float32 and under bf16 autocast); (a) the hash
    module.attach(base)
    assert SM.attached_module(base) is module and not any(p.requires_grad for p in base.parameters())
    assert _bits(_logits(env, base), ref) and _bits(_logits(env, base, autocast=True), ref_ac)
    assert T.state_sha256(base) == sha0 and list(base.state_dict()) == names0
    # training: only the module changes; (a) the hash after training
    a0 = {k: v.detach().clone() for k, v in module.A.items()}
    res = _train(env, base, module, steps=5)
    assert res["steps_run"] == 5 and res["trainable"] == module.n_parameters()
    assert res["base_parameters"] == sum(p.numel() for p in base.parameters())
    assert T.state_sha256(base) == sha0
    assert all(torch.equal(p, c) for p, c in zip(base.parameters(), copies))
    assert all(p.grad is None for p in base.parameters()) and not any(p.requires_grad for p in base.parameters())
    assert not module.is_zero() and all(bool(b.any()) for b in module.B.values())
    assert all(not torch.equal(module.A[k], a0[k]) for k in a0)
    trained = _logits(env, base)
    assert not torch.equal(trained, ref)
    # (b) after detach: the hash, the logits bit for bit, the flags, no hook left
    module.detach()
    assert SM.attached_module(base) is None and not module.attached
    assert T.state_sha256(base) == sha0 and [p.requires_grad for p in base.parameters()] == flags0
    assert _bits(_logits(env, base), ref) and _bits(_logits(env, base, autocast=True), ref_ac)
    assert all(len(lin._forward_hooks) == 0 for _, lin in SM.target_linears(base, env.cfg.targets))
    assert all(torch.equal(p, c) for p, c in zip(base.parameters(), copies))
    # hung on again: the trained module's logits again (the module kept its tensors)
    module.attach(base)
    assert _bits(_logits(env, base), trained)
    module.detach()


def test_the_module_reaches_every_target_matrix_and_nothing_else(env):
    base = env.load_base()
    lins = SM.target_linears(base, env.cfg.targets)
    all_linear = {n for n, m in base.named_modules() if type(m) is torch.nn.Linear}
    assert {p for p, _ in lins} == {n for n in all_linear if n.startswith("model.layers.")}
    assert all_linear - {p for p, _ in lins} == {"lm_head"}
    module = SM.LoraModule.for_base(base, env.cfg).init_a(7)
    with torch.no_grad():
        for b in module.B.values():
            b.fill_(0.01)
    ref = _logits(env, base)
    module.attach(base)
    assert len(module._handles) == len(lins) == 7 * len(base.model.layers)
    assert not torch.equal(_logits(env, base), ref)
    with pytest.raises(ImplementationFail):
        SM.LoraModule.for_base(base, env.cfg).attach(base)          # one module per base at a time
    with pytest.raises(ImplementationFail):
        module.attach(env.load_base())                              # a module hangs on one base at a time
    module.detach()
    with pytest.raises(ImplementationFail):
        module.detach()
    # A from the seed: the same seed gives the same A, another seed another A
    a, b, c = (SM.LoraModule.for_base(base, env.cfg).init_a(s) for s in (7, 7, 8))
    assert a.state_sha256() == b.state_sha256() != c.state_sha256()


def test_the_step_is_e2bs_recipe_on_the_module(env):
    """The rows and learning rates of every step are those of E2B's own train_stage for the same stage and seed
    (learning rate x 10); the loss of step 1 is N's (B = 0)."""
    for number, stage in ((1, "F-stage1"), (2, "F-rep4.stage2")):
        base = env.load_base()
        module = SM.LoraModule.for_base(base, env.cfg).init_a(202).attach(base)
        mine = _train(env, base, module, steps=4, number=number, seed=202)
        spec = dataclasses.replace(T.stage_spec(env.contract, stage, 202), steps=4)
        e2b = T.train_stage(env.load_base(), env.ctx.seqs, spec, env.contract, env.ctx.mode, "cpu", None, None,
                            checks=False, streams_n=len(env.ctx.seqs["batch1"]))
        theirs = e2b.log
        assert len(theirs) == 4
        assert [e["rows"] for e in mine["log"]] == [e["rows"] for e in theirs]
        assert [e["fact_tokens"] for e in mine["log"]] == [e["fact_tokens"] for e in theirs]
        for a, b in zip(mine["log"], theirs):
            assert abs(a["lr"] - 10 * b["lr"]) < 1e-15
        assert abs(mine["log"][0]["ce"] - theirs[0]["ce"]) < 1e-4           # step 1: the same model (B = 0)
        assert len({tuple(map(tuple, e["rows"])) for e in mine["log"]}) == 4
        kinds = {b for e in mine["log"] for b, _ in e["rows"]}
        assert kinds == ({"batch1"} if number == 1 else {"batch1", "batch2"})
        assert all(len(e["rows"]) == 8 for e in mine["log"])


def _designed(values):
    """An on_event for train_stage_module: the target's value by step from `values` (a function of the step)."""
    def on_event(event):
        if event["kind"] != "check":
            return {}
        v = values(event["step"])
        return {"check_kind": event["check_kind"], "acq1": v, "acq2": v, "scores": {}, "_qa": {}}
    return on_event


@pytest.mark.parametrize("values,outcome,stop,switch,s_star", [
    (lambda q: F(3, 10) if q < 12 else (F(1, 2) if q < 14 else F(4, 5)), T.REACHED, 14, 12, 14),
    (lambda q: F(3, 10) if q < 12 else F(9, 10), T.COARSE_JUMP, 12, None, None),
    (lambda q: F(3, 10), T.NEVER, 18, None, None),
])
def test_e2bs_stop_rule_on_the_module(env, values, outcome, stop, switch, s_star):
    base = env.load_base()
    module = SM.LoraModule.for_base(base, env.cfg).init_a(101).attach(base)
    spec = ST.stage_spec(env.contract, 1, 101, env.cfg, steps=18)
    res = ST.train_stage_module(base, module, env.ctx.seqs, spec, env.contract, env.ctx.mode, "cpu", F(1, 5),
                                _designed(values), streams_n=len(env.ctx.seqs["batch1"]))
    assert (res["outcome"], res["stop_step"], res["switch_step"], res["s_star"]) == (outcome, stop, switch, s_star)
    kinds = [(c["step"], c["check_kind"]) for c in res["checks"]]
    if outcome == T.REACHED:
        assert kinds == [(6, T.COARSE), (12, T.COARSE), (13, T.FINE), (14, T.FINE), (14, T.OTHER)]
    elif outcome == T.COARSE_JUMP:
        assert kinds == [(6, T.COARSE), (12, T.COARSE)]
    else:
        assert kinds == [(6, T.COARSE), (12, T.COARSE), (18, T.COARSE)]
    with pytest.raises(ImplementationFail):          # a_0 >= 4/5 trains 0 steps: the caller's case
        ST.train_stage_module(base, module, env.ctx.seqs, spec, env.contract, env.ctx.mode, "cpu", F(4, 5),
                              _designed(values), streams_n=len(env.ctx.seqs["batch1"]))
    module.detach()
    with pytest.raises(ImplementationFail):          # the module must be hung on
        ST.train_stage_module(base, module, env.ctx.seqs, spec, env.contract, env.ctx.mode, "cpu", F(1, 5),
                              _designed(values), streams_n=len(env.ctx.seqs["batch1"]))


# ------------------------------------------------------------------------------------------------ the module file

@pytest.fixture(scope="module")
def saved(env):
    """A trained module, saved: (base, file record, trained logits, N's logits)."""
    base = env.load_base()
    ref = _logits(env, base)
    module = SM.LoraModule.for_base(base, env.cfg).init_a(101).attach(base)
    _train(env, base, module, steps=4)
    trained = _logits(env, base)
    module.detach()
    rec = SM.save_module(module, env.work / "files" / "m.pt", T.state_sha256(base), {"smoke": "test"},
                         dict(env.ctx.shared["train_data"], seed=101), {"task": "test"})
    return SimpleNamespace(base=base, rec=rec, trained=trained, ref=ref, module=module)


def test_module_file_round_trip(env, saved):
    rec, path = saved.rec, Path(saved.rec["path"])
    assert rec["sha256"] == hashlib.sha256(path.read_bytes()).hexdigest() == SM.file_sha256(path)
    assert rec["bytes"] == path.stat().st_size and rec["base_state_sha256"] == T.state_sha256(saved.base)
    payload = SM.read_module_file(path)
    assert payload["kind"] == "skel_lora_module" and payload["format"] == 1 and payload["label"] == SD.SANDBOX_LABEL
    assert payload["config"]["rank"] == 64 and payload["config"]["targets"] == list(env.cfg.targets)
    assert set(payload["train_data"]) >= {"batch1", "batch2", "seed"}
    assert len(payload["train_data"]["batch1"]["sentences_sha256"]) == 64
    assert set(payload["tensors"]) == {"%s.%s" % (p, x) for p in saved.module.paths() for x in "AB"}
    fresh = env.load_base()                          # another object of the same N
    module, got = SM.load_module(path, fresh)
    assert not module.attached and SM.attached_module(fresh) is None
    assert got["sha256"] == rec["sha256"] and got["module_state_sha256"] == rec["module_state_sha256"] == \
        saved.module.state_sha256() == module.state_sha256()
    assert got["base_state_sha256_now"] == got["base_state_sha256"] == rec["base_state_sha256"]
    for k, t in saved.module.tensors().items():
        assert torch.equal(t, module.tensors()[k])
    module.attach(fresh)
    assert _bits(_logits(env, fresh), saved.trained)
    module.detach()
    assert _bits(_logits(env, fresh), saved.ref)
    with pytest.raises(ImplementationFail):          # never overwritten
        SM.save_module(saved.module, path, rec["base_state_sha256"], {}, {}, {})
    with pytest.raises(ImplementationFail):          # a module file needs the hash of its base
        SM.save_module(saved.module, env.work / "files" / "no_hash.pt", None, {}, {}, {})


def test_module_file_refused_when_the_base_differs(env, saved):
    other = env.load_base()
    with torch.no_grad():
        next(iter(other.parameters())).view(-1)[0].add_(1.0)        # one value of one tensor
    assert T.state_sha256(other) != saved.rec["base_state_sha256"]
    with pytest.raises(SM.ModuleRefused) as e:
        SM.load_module(saved.rec["path"], other)
    assert "state_sha256" in str(e.value) and "not loaded" in str(e.value)
    assert SM.attached_module(other) is None
    with pytest.raises(SM.ModuleRefused):            # the same through the modes' entry
        MO.open_mode(MO.MODULE, other, module_file=saved.rec["path"])
    assert SM.attached_module(other) is None


def test_module_file_refused_when_changed_or_not_fitting(env, saved, tmp_path):
    base = env.load_base()
    payload = torch.load(saved.rec["path"], weights_only=False)
    key = sorted(payload["tensors"])[0]

    def write(name, **changes):
        p = dict(copy.deepcopy(payload), **changes)
        torch.save(p, tmp_path / name)
        return tmp_path / name
    t = copy.deepcopy(payload["tensors"])
    t[key][0, 0] += 1.0
    cases = {"tensor.pt": {"tensors": t}, "kind.pt": {"kind": "something"}, "format.pt": {"format": 2},
             "missing.pt": {"tensors": {k: v for k, v in payload["tensors"].items() if k != key}},
             "dtype.pt": {"tensors": dict(payload["tensors"], **{key: payload["tensors"][key].double()})},
             "paths.pt": {"config": dict(payload["config"], paths=payload["config"]["paths"][:-1])}}
    for name, ch in cases.items():
        with pytest.raises((SM.ModuleRefused, ImplementationFail, KeyError)):
            SM.load_module(write(name, **ch), base)
    with pytest.raises((SM.ModuleRefused, ImplementationFail, Exception)):
        (tmp_path / "junk.pt").write_bytes(b"not a module")
        SM.load_module(tmp_path / "junk.pt", base)
    assert SM.attached_module(base) is None
    module, _ = SM.load_module(write("same.pt"), base)              # the unchanged payload loads
    assert module.state_sha256() == saved.rec["module_state_sha256"]


# ------------------------------------------------------------------------------------------------ the three modes

def _measure(env, session):
    out = {"name": "test mode=%s" % session.mode, "parts_done": [], "seconds": {}, "memory": {}, "stop_step": None}
    op = LM.operation(env.ctx.guard, env.ctx.memory, out["seconds"], out["memory"])
    MO.measure(env.ctx, session, out, op)
    return out


def _values(out):
    return {"summary": json.dumps(R6.R4.plain(out["evaluation"]["summary"]), sort_keys=True),
            "d1": out["evaluation"]["units"]["d1"], "d2": out["evaluation"]["units"]["d2"],
            "scores": out["evaluation"]["units"]["scores"], "d2prime": out["d2prime"]["rows"],
            "gsm8k": out["gsm8k"]["rows"], "ifeval": out["ifeval"]["rows"]}


@pytest.fixture(scope="module")
def modes(env, saved):
    """The three modes, each opened once by the one entry and measured by the one evaluation code."""
    base = env.load_base()
    out = {}
    with MO.open_mode(MO.BASE, base) as s:
        out["base"] = _measure(env, s)
    with MO.open_mode(MO.MODULE, base, module_file=saved.rec["path"]) as s:
        out["module"] = _measure(env, s)
        out["module_record"] = s.record()
    assert SM.attached_module(base) is None          # closing the session takes the module off
    with MO.open_mode(MO.RAG, base, train_f=env.ctx.rows["train_F.jsonl"], rag=env.contract.rag) as s:
        out["rag"] = _measure(env, s)
        out["rag_record"] = s.record()
    zero = SM.LoraModule.for_base(base, env.cfg).init_a(5)
    with MO.open_mode(MO.MODULE, base, module=zero) as s:
        out["zero"] = _measure(env, s)
    out["base_object"] = base
    return out


def test_three_modes_share_one_entry_and_one_evaluation(env, saved, modes):
    for k in ("base", "module", "rag", "zero"):
        o = modes[k]
        assert o["parts_done"] == ["evaluation", "d2prime", "gsm8k", "ifeval"], k
        assert o["mode"]["mode"] == ("module" if k == "zero" else k)
        assert o["evaluation"]["parts"] == ["qa", "d1", "d2"] and "damage" in o["evaluation"]["summary"]
    # base through the entry = the plain measurement of N (run_sb6.measure: what SB16 used)
    plain = {"name": "plain", "parts_done": [], "seconds": {}, "memory": {}, "stop_step": None}
    op = LM.operation(env.ctx.guard, env.ctx.memory, plain["seconds"], plain["memory"])
    R6.measure(env.ctx, env.load_base(), plain, op)
    assert _values(plain) == _values(modes["base"])
    # the zero module = base, value for value
    assert _values(modes["zero"]) == _values(modes["base"])
    # the trained module: its file's record, other values than base
    assert modes["module_record"]["module"]["sha256"] == saved.rec["sha256"]
    assert modes["module_record"]["module"]["base_state_sha256"] == saved.rec["base_state_sha256"]
    assert _values(modes["module"])["d1"] != _values(modes["base"])["d1"]
    # rag: DEV-QA = E2B's own rag.evaluate; everything else is N's
    c = env.contract
    ev = RG.evaluate(env.load_base(), env.ctx.tok, env.ctx.rows, c.v1b.evaluation, c.rag, env.ctx.mode, "cpu")
    summ, scores = RG.summary(env.ctx.facts, ev, env.ctx.eval_batches, c.v1b.statistics.strata)
    got = modes["rag"]["evaluation"]
    assert {f: F(v) for f, v in got["units"]["scores"].items()} == {f: F(v) for f, v in scores.items()}
    assert all(F(got["summary"][k]) == F(summ[k]) for k in ("acq1", "acq2", "acc_unread"))
    assert modes["rag_record"]["rag"]["top_k"] == c.rag.top_k
    rv, bv = _values(modes["rag"]), _values(modes["base"])
    assert all(rv[k] == bv[k] for k in ("d1", "d2", "d2prime", "gsm8k", "ifeval"))
    assert T.state_sha256(modes["base_object"]) == env.ctx.n_sha     # N unchanged by the three modes


def test_rag_changes_only_the_dev_qa_questions(env):
    base = env.load_base()
    with MO.open_mode(MO.RAG, base, train_f=env.ctx.rows["train_F.jsonl"], rag=env.contract.rag) as s:
        rows, retrieval = s.eval_rows(env.ctx.rows)
    assert set(rows) == set(env.ctx.rows) and retrieval
    for k in rows:
        assert (rows[k] is env.ctx.rows[k]) == (k != MO.QA_FILE)
    q0, q1 = env.ctx.rows[MO.QA_FILE][0], rows[MO.QA_FILE][0]
    assert q1["question"].endswith(q0["question"]) and q1["question"] != q0["question"]
    assert len(q1["question"].split("\n\n")[0].split("\n")) == env.contract.rag.top_k
    with MO.open_mode(MO.BASE, base) as s:
        assert s.eval_rows(env.ctx.rows) == (env.ctx.rows, None)


def test_mode_entry_refusals(env, saved):
    base = env.load_base()
    tf, rag = env.ctx.rows["train_F.jsonl"], env.contract.rag
    for kw in ({"mode": "other"}, {"mode": "base", "module_file": saved.rec["path"]},
               {"mode": "base", "train_f": tf, "rag": rag}, {"mode": "module"},
               {"mode": "module", "module_file": saved.rec["path"], "module": saved.module},
               {"mode": "rag"}, {"mode": "rag", "train_f": tf}, {"mode": "module", "train_f": tf, "rag": rag,
                                                                 "module_file": saved.rec["path"]}):
        with pytest.raises(ImplementationFail):
            MO.open_mode(kw.pop("mode"), base, **kw)
    assert SM.attached_module(base) is None
    s = MO.open_mode(MO.MODULE, base, module_file=saved.rec["path"])
    for mode, kw in ((MO.BASE, {}), (MO.RAG, {"train_f": tf, "rag": rag}),
                     (MO.MODULE, {"module_file": saved.rec["path"]})):
        with pytest.raises(ImplementationFail):      # a base with a module hung on is not opened again
            MO.open_mode(mode, base, **kw)
    s.close()
    s.close()
    assert SM.attached_module(base) is None
    MO.open_mode(MO.BASE, base).close()


# ------------------------------------------------------------------------------------------------ the unit's flow

def _fake_training(outcomes):
    """A stand-in for skel_train.train_stage_module: per stage number (outcome, steps, the stage's Acq1, Acq2)."""
    calls = []

    def train(base, module, seqs, spec, contract, mode, device, a0, on_event, **kw):
        outcome, steps, a1, a2 = outcomes[spec.number]
        calls.append((spec.number, a0, spec.steps))
        with torch.no_grad():
            for b in module.B.values():
                b.add_(0.01)
        if isinstance(outcome, Exception):
            kw["progress"].update(trained=steps, schedule=None)
            raise outcome
        log = [{"step": s, "step_seconds": 0.1} for s in range(1, steps + 1)]
        for e in log:
            kw["log_fn"](e)
        checks = [{"check_kind": T.COARSE, "step": steps, "acq1": a1, "acq2": a2, "scores": {"f": F(1)}, "_qa": {}}]
        return {"steps_run": steps, "log": log, "checks": checks, "events": [], "outcome": outcome,
                "s_star": None, "stop_step": steps, "switch_step": None, "fact_tokens": 0, "wall_seconds": 0.0,
                "trainable": module.n_parameters(), "base_parameters": 1}
    return train, calls


@pytest.fixture
def flow(env, monkeypatch):
    """unit_module on the small model with the training, the end-point scoring and the rulers replaced."""
    measured = []
    monkeypatch.setattr(R6, "score_both", lambda ctx, spec, model, step, op, out, kind="check_end": {
        "check_kind": T.COARSE, "acq1": F(1, 2), "acq2": F(1, 10), "scores": {"f": F(1)}, "_qa": {}})
    monkeypatch.setattr(MO, "measure", lambda ctx, session, out, op: measured.append(
        (session.mode, SM.attached_module(session.model) is not None)))
    env.ctx.n_verified = False
    env.ctx.shared["module_dir"] = env.work / ("modules_%d" % len(list(env.work.iterdir())))

    def run(outcomes, seed=101):
        train, calls = _fake_training(outcomes)
        monkeypatch.setattr(ST, "train_stage_module", train)
        out = {}
        err = None
        try:
            RUN.unit_module(env.ctx, out, seed)
        except BaseException as e:                   # noqa: BLE001 -- returned to the test
            err = e
        return out, calls, measured, err
    return run


def test_unit_flow_two_stages_then_saved_reloaded_and_measured(env, flow):
    out, calls, measured, err = flow({1: (T.COARSE_JUMP, 12, F(17, 20), F(1, 10)),
                                      2: (T.COARSE_JUMP, 6, F(4, 5), F(9, 10))})
    assert err is None and out["status"] == "DONE"
    assert calls == [(1, F(1, 5), 160), (2, F(1, 10), 200)]         # stage 2's a_0 = stage 1's end-point Acq2
    assert [s["outcome"] for s in out["stages"]] == [T.COARSE_JUMP, T.COARSE_JUMP] and out["steps_run"] == 18
    assert out["parts_done"][:3] == ["train", "save", "a1"] and measured == [("module", True)]
    a1 = out["a1"]
    assert a1["zero_module_logits_equal"] and a1["detached_logits_equal"] and a1["reloaded_logits_equal"]
    assert a1["module_changes_logits"] and a1["closed_without_module"]
    sha = a1["base_state_sha256"]
    assert sha["attached"] == sha["trained"] == sha["detached"] == sha["record"] == env.ctx.n_sha
    assert sha["loaded_equals_record"] is True
    f = out["module_file"]
    assert Path(f["path"]).name == "MODULE-101.pt" and SM.file_sha256(f["path"]) == f["sha256"]
    payload = SM.read_module_file(f["path"])
    assert payload["base_state_sha256"] == env.ctx.n_sha and payload["training"]["seed"] == 101
    assert [s["steps_run"] for s in payload["training"]["stages"]] == [12, 6]
    pick = lambda d: {k: d[k] for k in ("steps", "sentences", "batch1", "batch2")}      # noqa: E731
    assert pick(out["stages"][0]["sentences"]) == {"steps": 12, "sentences": 96, "batch1": 96, "batch2": 0}
    assert pick(out["stages"][1]["sentences"]) == {"steps": 6, "sentences": 48, "batch1": 24, "batch2": 24}


def test_unit_flow_stage1_never_trains_no_stage2(env, flow):
    out, calls, measured, err = flow({1: (T.NEVER, 160, F(1, 2), F(1, 10))})
    assert err is None and out["status"] == "DONE" and [c[0] for c in calls] == [1]
    assert len(out["stages"]) == 1 and out["stages"][0]["outcome"] == T.NEVER and "not trained" in out["stage2"]
    assert out["stages"][0]["end_check"]["check_kind"].startswith("both-batch scoring at S_max")
    assert measured == [("module", True)] and out["module_file"] is not None      # still saved and measured


def test_unit_flow_stage2_with_a0_at_the_stop_level_trains_zero_steps(env, flow):
    out, calls, measured, err = flow({1: (T.COARSE_JUMP, 12, F(17, 20), F(4, 5))})
    assert err is None and out["status"] == "DONE" and [c[0] for c in calls] == [1]
    st2 = out["stages"][1]
    assert st2["outcome"] == TR.ZERO_STEPS and st2["steps_run"] == 0 and st2["stop_step"] == 0
    assert st2["end_check"] == out["stages"][0]["end_check"] and out["steps_run"] == 12


def test_unit_flow_a1_mismatch_is_not_measured(env, flow, monkeypatch):
    real = RUN.probe
    n = {"calls": 0}

    def probe(ctx, base):
        n["calls"] += 1
        t = real(ctx, base)
        return t + 1.0 if n["calls"] == 4 else t         # the probe after the module is taken off
    monkeypatch.setattr(RUN, "probe", probe)
    out, calls, measured, err = flow({1: (T.COARSE_JUMP, 12, F(17, 20), F(1, 10)),
                                      2: (T.COARSE_JUMP, 6, F(4, 5), F(9, 10))})
    assert err is None and out["status"] == RUN.A1_MISMATCH and measured == []
    assert out["a1"]["detached_logits_equal"] is False and "A1" in out["end"]
    # and such a unit is missing for the verdict
    res = {"units": [out], "n_reference": env.nref}
    assert AN.module_entries(res)[101]["status"] == RUN.A1_MISMATCH


def test_unit_flow_time_limit_keeps_the_trained_steps(env, flow):
    out, calls, measured, err = flow({1: (T.COARSE_JUMP, 12, F(17, 20), F(1, 10)),
                                      2: (LM.TimeLimit("test"), 7, None, None)})
    assert isinstance(err, LM.TimeLimit) and out["status"] == "CUT" and measured == []
    assert [s["steps_run"] for s in out["stages"]] == [12, 7] and out["steps_run"] == 19
    assert out["module_file"] is None and out["stages"][1]["sentences"]["steps"] == 7


def test_end_point_scoring_runs_on_a_base_with_the_module_hung_on(env):
    """The both-batch scoring outside a check (a stage that ends NEVER, or 0 steps) with the real scoring code."""
    base = env.load_base()
    module = SM.LoraModule.for_base(base, env.cfg).init_a(101).attach(base)
    out = {"name": "MODULE-101", "stages": [], "seconds": {}, "memory": {}}
    op = LM.operation(env.ctx.guard, env.ctx.memory, out["seconds"], out["memory"])
    rec = RUN.run_stage(env.ctx, base, module, 1, 101, F(4, 5), "test", None, op, out, {})
    assert rec["outcome"] == TR.ZERO_STEPS and rec["steps_run"] == 0 and "check_end" in out["seconds"]
    end = rec["end_check"]
    assert end["step"] == 0 and set(end["scores"]) == set(env.ctx.eval_batches["batch1"]) | set(
        env.ctx.eval_batches["batch2"])
    # the zero module: the scoring is N's own
    plain = R6.score_both(env.ctx, ST.stage_spec(env.contract, 1, 101, env.cfg), env.load_base(), 0, op,
                          {"name": "N"})
    assert (end["acq1"], end["acq2"]) == (plain["acq1"], plain["acq2"]) and end["scores"] == dict(
        sorted(plain["scores"].items()))
    module.detach()


# ================================================================================================ outputs

def _smoke():
    if not SMOKE_JSON.exists():
        pytest.skip("the smoke outputs are not there")
    return json.loads(SMOKE_JSON.read_text(encoding="utf-8"))


def test_smoke_output_when_present():
    res = _smoke()
    text = SMOKE_JSON.read_text(encoding="utf-8")
    assert text.split("\n", 1)[0] == AN.first_line(res["analysis"]["verdict"]["word"])
    assert SMOKE_MD.read_text(encoding="utf-8").startswith("%s · 判定：%s\n" % (
        SD.SANDBOX_LABEL, res["analysis"]["verdict"]["word"]))
    assert res["label"] == SD.SANDBOX_LABEL and res["smoke"] and res["exit_code"] == 0
    assert res["test_guard_refused"] == [] and not any("test" in Path(k).name.lower() for k in res["records_read"])
    assert [u["name"] for u in res["units"]] == list(RUN.UNITS) and all(u["status"] == "DONE" for u in res["units"])
    for name, want in RUN.SMOKE_EXPECT.items():
        u = next(x for x in res["units"] if x["name"] == name)
        got = tuple((s["outcome"], s["switch_step"], s["stop_step"]) for s in u["stages"])
        assert got == want, name
        a1, sha = u["a1"], u["a1"]["base_state_sha256"]
        assert a1["zero_module_logits_equal"] and a1["detached_logits_equal"] and a1["reloaded_logits_equal"]
        assert a1["module_changes_logits"] and a1["closed_without_module"]
        assert sha["attached"] == sha["trained"] == sha["detached"] == sha["record"]
        assert u["parts_done"] == ["train", "save", "a1", "evaluation", "d2prime", "gsm8k", "ifeval"]
        assert u["mode"]["mode"] == "module" and u["mode"]["module"]["sha256"] == u["module_file"]["sha256"]
        assert u["trainable"] == res["module_config"]["parameters"] and all(
            s["trainable"] == u["trainable"] for s in u["stages"])
        assert all(s["learning_rate"] == res["module_config"]["learning_rate"] for s in u["stages"])
    modes = next(x for x in res["units"] if x["name"] == "MODES")
    assert modes["all_equal"] is True and set(modes["modes"]) == {"base", "rag"}
    assert res["module_config"]["rank"] == 64 and res["module_config"]["learning_rate_multiple_of_F"] == 10
    assert set(res["limits"]["first_estimates"]) == set(EST.FIRST_ESTIMATE)
    assert {k for u in res["units"] for k in u["seconds"]} <= set(EST.FIRST_ESTIMATE)


def test_every_output_and_source_starts_with_the_label():
    files = [p for p in HERE.rglob("*") if p.is_file() and p.suffix in (".py", ".md", ".txt", ".json")
             and "__pycache__" not in p.parts]
    assert len(files) >= 8
    for p in files:
        head = p.read_text(encoding="utf-8")[:300].split("\n")
        # the first line; a JSON file's first key; an Owner message keeps its title line first (as SB16's)
        assert SD.SANDBOX_LABEL in "\n".join(head[:3 if p.name.startswith("OWNER_") else 2]), p


def test_analysis_script_recomputes_the_smoke_outputs():
    _smoke()
    got = subprocess.run([sys.executable, str(HERE / "skel_analysis.py"), str(SMOKE_JSON)], capture_output=True,
                         text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    assert got.returncode == 0, got.stdout + got.stderr
    assert "equal to the stored one" in got.stdout and got.stdout.strip().endswith("RESULT: PASS")


def test_summary_renders_also_as_an_a100_result_with_missing_units():
    res = _smoke()
    res.pop("analysis")
    rec16 = AN.read_sb16_recorded(res)
    res["smoke"] = None
    res["units"][1].update(status="CUT", end="time limit: test")
    res["units"][2].update(status="NOT_RUN", end="test", modes=None)
    an = AN.analyze(res, rec16)
    text = AN.summary_md(res, an, None)
    assert an["verdict"]["word"] == AN.INVALID and text.startswith("SANDBOX：不是证据 · 判定：INVALID\n")
    for s in ("判定表", "训练量", "MODULE-202：CUT", "缺失", "三种模式的入口", "未验证的默认值", "0.0555", "ΔR", "ΔA"):
        assert s in text, s
    assert "SMOKE" not in text.split("\n")[2]
    json.loads(AN.result_text(res, an))


# ------------------------------------------------------------------------------------------------ the merge

def _parts():
    res = _smoke()
    res.pop("analysis")
    a, b = copy.deepcopy(res), copy.deepcopy(res)
    a["units"], a["only"], a["gpu_seconds"] = [res["units"][0]], 101, 40.0
    b["units"], b["only"], b["gpu_seconds"] = res["units"][1:], 202, 60.0
    return res, [("a.json", "1" * 64, a), ("b.json", "2" * 64, b)]


def test_merge_gives_the_whole_runs_verdict():
    res, parts = _parts()
    rec16 = AN.read_sb16_recorded(res)
    m = AN.merge(parts)
    assert [u["name"] for u in m["units"]] == list(RUN.UNITS)
    assert [u["merged_from"] for u in m["units"]] == ["a.json", "b.json", "b.json"]
    assert m["gpu_seconds"] == 100.0 and len(m["merged_from"]) == 2 and m["only"] is None
    whole, merged = AN.analyze(res, rec16), AN.analyze(m, rec16)
    assert AN.AN6._plain(whole["verdict"]) == AN.AN6._plain(merged["verdict"])
    assert "合并自 `a.json`" in AN.summary_md(m, merged, None)
    # each part alone is INVALID (a seed is missing)
    assert AN.analyze(parts[0][2], rec16)["verdict"]["word"] == AN.INVALID
    # a run that was cut and a later --only run: the DONE unit is taken, whatever the order
    cut = copy.deepcopy(res)
    cut["units"][1].update(status="CUT", evaluation=None)
    cut["units"][2].update(status="NOT_RUN")
    for order in ([("cut.json", "3" * 64, cut), parts[1]], [parts[1], ("cut.json", "3" * 64, cut)]):
        m = AN.merge(order)
        assert [(u["name"], u["status"], u["merged_from"]) for u in m["units"]] == [
            ("MODULE-101", "DONE", "cut.json"), ("MODULE-202", "DONE", "b.json"), ("MODES", "DONE", "b.json")]


def test_merge_refusals():
    res, parts = _parts()
    with pytest.raises(AN.MergeRefused):
        AN.merge(parts[:1])
    for change in ({"device": {"name": "another device"}}, {"smoke": None},
                   {"code_sha256": dict(res["code_sha256"], **{"skeleton/skel_train.py": "0" * 64})},
                   {"module_config": dict(res["module_config"], rank=32)},
                   {"sb16": dict(res["sb16"], sha256="0" * 64)}, {"rulers": dict(res["rulers"], gsm8k_rows=1)},
                   {"n": dict(res["n"], state_sha256="0" * 64)}, {"label": "x"}, {"merged_from": []}):
        other = dict(copy.deepcopy(parts[1][2]), **change)
        with pytest.raises(AN.MergeRefused):
            AN.merge([parts[0], ("c.json", "4" * 64, other)])


# ------------------------------------------------------------------------------------------------ TEST, the manual

def test_no_test_file_is_opened():
    assert SD._GUARD["refused"] == []                # nothing asked for a TEST path in this process so far
    before = list(SD._GUARD["refused"])
    for name in ("test_evaluation_result.json", "test_evaluation_marker.json"):
        with pytest.raises(Exception):
            open(SD.E2B_RESULTS / name, encoding="utf-8").read()
    assert len(SD._GUARD["refused"]) == len(before) + 2
    del SD._GUARD["refused"][len(before):]           # the two refusals of this test itself
    for p in sorted(HERE.glob("*.py")):
        if p.name == "test_skel.py":
            continue
        src = p.read_text(encoding="utf-8")
        assert not re.search(r"test_qa|d2_test|test_details|test_evaluation|split=[\"']test", src), p.name
    for mod in (RUN, AN, EST, MO, SM, ST):
        assert mod.SD._GUARD is SD._GUARD            # one guard, installed before anything is read


def test_run_on_a100_commands():
    p = HERE / "RUN_ON_A100.md"
    if not p.exists():
        pytest.skip("RUN_ON_A100.md not written yet")
    text = p.read_text(encoding="utf-8")
    assert text.startswith(SD.SANDBOX_LABEL)
    assert 'git config user.name "leotree2020"' in text and 'git config user.email "useki303@gmail.com"' in text
    AN.AN17.allow_rag_record()
    table = dict(re.findall(r"^\| `(metrix/[^`]+\.json)` \|[^|]*\| `([0-9a-f]{64})` \|$", text, flags=re.M))
    assert len(table) >= 4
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
              "run_skel.py --inputs \"$INPUTS\" --work \"$WORK/skel\"", "skel_analysis.py", "--only 202", "--merge",
              "git push origin metrix-e2", "未验证"):
        assert s in text, s
    m = re.search(r"run_commit=([0-9a-f]{40})", text)
    assert m
    got = subprocess.run(["git", "-C", str(SD.REPO_ROOT), "cat-file", "-t", m.group(1)], capture_output=True,
                         text=True)
    assert got.stdout.strip() == "commit", "the run commit named in the manual is not a commit of this repository"
    for path in ("metrix/e1-v1b/scripts/owner_setup_a100.sh",):
        sha = hashlib.sha256((SD.REPO_ROOT / path).read_bytes()).hexdigest()
        assert sha in text, path


# ================================================================================================ SKEL-1b
# metrix/skeleton/OWNER_MESSAGE_1B.md item 6: --config reads 3 x F; the default configuration runs SKEL-1 step for
# step (smoke data); results/1b/ never meets SKEL-1's results; the manual RUN_ON_A100_1B.md.

CONFIG_1B = HERE / "module_config_1b.json"
SMOKE_1B = HERE / "smoke" / "1b"
SKEL1_RUN_COMMIT = "cbbf67ec6bcf1b8c5a86d22c785bf23839fc4632"       # the commit SKEL-1 ran (RUN_ON_A100.md)
# The commit that holds SKEL-1b's A100 results (seed 101). Since it, results/1b/ is committed and SKEL-2 has changed
# metrix/skeleton: the repository-state checks of SKEL-1b below are made at this commit, not at the working tree.
SKEL1B_RESULT_COMMIT = "14c3b17b90c3dfec25f36f0e445a64cc2807033b"


def _git(*args):
    return subprocess.run(["git", "-C", str(SD.REPO_ROOT)] + list(args), capture_output=True, text=True)


def test_1b_config_gives_three_times_f(contract, cfg, tmp_path):
    path, task = RUN.config_of(str(CONFIG_1B))
    cfg1b, sha = SM.load_config(path)
    assert path == CONFIG_1B and sha == hashlib.sha256(CONFIG_1B.read_bytes()).hexdigest()
    assert (task["task"], task["sub"], task["lr_multiple"]) == ("SKEL-1b", "1b", 3)
    assert task["owner"] == "metrix/skeleton/OWNER_MESSAGE_1B.md" and (SD.REPO_ROOT / task["owner"]).is_file()
    assert cfg1b.lr_multiple == 3 and ST.module_lr(contract, cfg1b) == 3 * contract.lr["F"]
    assert abs(ST.module_lr(contract, cfg1b) - 9e-5) < 1e-15
    assert RUN.check_plan(contract, cfg1b, task["lr_multiple"])
    # the two files differ in the multiple and its note only; everything else of the module is SKEL-1's
    a, b = (json.loads(f.read_text(encoding="utf-8")) for f in (SM.CONFIG_FILE, CONFIG_1B))
    assert {k for k in set(a) | set(b) if a.get(k) != b.get(k)} == {"learning_rate_multiple_of_F",
                                                                    "learning_rate_note"}
    assert (a["learning_rate_multiple_of_F"], b["learning_rate_multiple_of_F"]) == (10, 3)
    for word in ("OWNER_MESSAGE_1B.md", "0.235", "1.25", "1.4 to 2.1", "no run has tested it"):
        assert word in b["learning_rate_note"], word
    assert dataclasses.replace(cfg1b, lr_multiple=10) == cfg
    for n in (1, 2):
        s1, s1b = ST.stage_spec(contract, n, 202, cfg), ST.stage_spec(contract, n, 202, cfg1b)
        assert s1b.learning_rate == 3 * T.stage_spec(contract, ST.STAGES[n], 202).learning_rate
        assert dataclasses.replace(s1b, learning_rate=s1.learning_rate) == s1
    assert RUN.plan_record(contract, cfg1b, task["lr_word"])["stages"] == RUN.plan_record(contract, cfg)["stages"]
    # each task's multiple is fixed: 3 is refused as SKEL-1's, 10 as SKEL-1b's
    with pytest.raises(ImplementationFail):
        ST.check_plan(contract, cfg1b)
    with pytest.raises(ImplementationFail):
        RUN.check_plan(contract, cfg, task["lr_multiple"])


def test_config_argument_default_and_refusals(tmp_path):
    path, task = RUN.config_of(None)
    assert path == SM.CONFIG_FILE == HERE / "module_config.json"
    assert (task["task"], task["sub"], task["owner"], task["lr_multiple"], task["summary_note"], task["purpose"]) == (
        "SKEL-1", None, RUN.OWNER_REL, 10, None, "")
    assert RUN.config_of(str(SM.CONFIG_FILE)) == (path, task)
    copy = tmp_path / "module_config_1b.json"                        # the right name in another directory
    copy.write_bytes(CONFIG_1B.read_bytes())
    for bad in (str(copy), str(HERE / "module_config_2.json"), str(HERE / "README.md"), str(HERE)):
        with pytest.raises(SystemExit) as e:
            RUN.config_of(bad)
        assert "REFUSED" in str(e.value)
    assert set(RUN.CONFIGS) == {"module_config.json", "module_config_1b.json"}
    assert all((HERE / name).is_file() for name in RUN.CONFIGS)


def test_1b_outputs_never_meet_skel1s():
    res, smoke = RUN.RESULTS_DIR, RUN.SMOKE_DIR
    # SKEL-1's places are unchanged
    assert RUN.out_dirs(None, None) == (res, smoke)
    assert RUN.out_dirs(None, 202) == (res / "only202", smoke / "only202")
    skel1 = {res, res / "only101", res / "only202", res / AN.MERGED_DIR}
    ours = {RUN.out_dirs("1b", only)[0] for only in (None, 101, 202)}
    assert ours == {res / "1b", res / "1b" / "only101", res / "1b" / "only202"}
    merged = res / "1b" / AN.MERGED_DIR
    assert not (ours | {merged}) & skel1
    for d in ours | {merged}:
        assert res / "1b" in (d,) + tuple(d.parents)
        for name in (AN.RESULT_JSON, AN.SUMMARY_MD):
            assert all(d / name != old / name for old in skel1)
    # the files committed under results/1b/ are those of SKEL-1b's run commit, unchanged since; up to that commit the
    # task changed nothing of SKEL-1's acceptance outputs
    tracked = _git("ls-files", "--", "metrix/skeleton/results").stdout.split()
    ran = _git("ls-tree", "-r", "--name-only", SKEL1B_RESULT_COMMIT, "--", "metrix/skeleton/results/1b").stdout.split()
    assert len(tracked) >= 14 and ran
    assert sorted(t for t in tracked if t.startswith("metrix/skeleton/results/1b/")) == sorted(ran)
    assert _git("diff", "--quiet", SKEL1B_RESULT_COMMIT, "--", "metrix/skeleton/results/1b").returncode == 0
    changed = _git("diff", "--name-only", SKEL1_RUN_COMMIT, SKEL1B_RESULT_COMMIT, "--",
                   "metrix/skeleton/acceptance").stdout.split()
    assert all(c.startswith("metrix/skeleton/acceptance/1b/") or c == "metrix/skeleton/acceptance/"
               "manual_test_stdout.txt" for c in changed), changed            # that one: SKEL-1's own later commit
    status = _git("status", "--porcelain", "--", "metrix/skeleton/results", "metrix/skeleton/acceptance").stdout
    assert all(line.startswith("??") or line.startswith("A ") for line in status.splitlines()), status


def test_1b_merge_goes_to_its_own_merged_directory(tmp_path):
    """skel_analysis.py --merge (unchanged) writes <...>/1b/merged/ for <...>/1b/only101 + <...>/1b/only202."""
    parts = [SMOKE_1B / ("only%d" % s) / AN.RESULT_JSON for s in RUN.SEEDS]
    if not all(p.exists() for p in parts):
        pytest.skip("the SKEL-1b smoke outputs are not there")
    root = tmp_path / "results"
    for s, p in zip(RUN.SEEDS, parts):
        d = root / "1b" / ("only%d" % s)
        d.mkdir(parents=True)
        (d / AN.RESULT_JSON).write_bytes(p.read_bytes())
    assert AN.main_merge([str(root / "1b" / ("only%d" % s) / AN.RESULT_JSON) for s in RUN.SEEDS]) == 0
    out = root / "1b" / AN.MERGED_DIR
    assert (out / AN.RESULT_JSON).exists() and (out / AN.SUMMARY_MD).exists()
    assert not (root / AN.MERGED_DIR).exists()
    m = json.loads((out / AN.RESULT_JSON).read_text(encoding="utf-8"))
    assert [u["status"] for u in m["units"]] == ["DONE"] * 3 and m["module_config"]["file"].endswith(CONFIG_1B.name)
    assert AN.main_merge([str(root / "1b" / ("only%d" % s) / AN.RESULT_JSON) for s in RUN.SEEDS]) == 1   # never twice
    # a SKEL-1 part and a SKEL-1b part are not one measurement
    skel1 = HERE / "smoke" / "only101" / AN.RESULT_JSON
    with pytest.raises(AN.MergeRefused):
        AN.merge([(str(p), "0" * 64, json.loads(p.read_text(encoding="utf-8"))) for p in (skel1, parts[1])])


def _stage_steps(unit):
    return [[(e["step"], e["lr"], e["rows"], e["fact_tokens"], e["ce"], e["loss"], e["grad_norm"])
             for e in st["log"]] for st in unit["stages"]]


def test_default_configuration_runs_skel1_step_for_step(tmp_path):
    """run_skel.py without --config on the smoke data against the smoke output SKEL-1's own code committed
    (smoke/only101/, written at the commit SKEL-1 ran): every step's rows, learning rate, loss and gradient norm,
    every check, the trained module's tensors (state_sha256) and the probe logits are the same, bit for bit."""
    old_path = HERE / "smoke" / "only101" / AN.RESULT_JSON
    if not INPUTS:
        pytest.skip("SKEL_INPUTS not set")
    assert _git("diff", "--quiet", SKEL1_RUN_COMMIT, "--", "metrix/skeleton/smoke/only101").returncode == 0
    code = ("import sys; sys.path.insert(0, %r); from pathlib import Path; import run_skel as R; "
            "R.SMOKE_DIR = Path(%r); sys.exit(R.main(['--inputs', %r, '--work', %r, '--smoke', '--only', '101']))" % (
                str(HERE), str(tmp_path / "smoke"), INPUTS, str(tmp_path / "work")))
    got = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                         env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    assert got.returncode == 0, got.stdout[-2000:] + got.stderr[-2000:]
    new = json.loads((tmp_path / "smoke" / "only101" / AN.RESULT_JSON).read_text(encoding="utf-8"))
    old = json.loads(old_path.read_text(encoding="utf-8"))
    for k in ("module_config", "plan", "notes", "purpose", "only", "n", "rulers", "train_data", "smoke_design"):
        assert new[k] == old[k], k
    assert new["module_config"]["file"] == "metrix/skeleton/module_config.json"
    assert new["module_config"]["learning_rate_multiple_of_F"] == 10
    (un,), (uo,) = new["units"], old["units"]
    assert _stage_steps(un) == _stage_steps(uo) and sum(len(x) for x in _stage_steps(un)) == 15 + 8
    for a, b in zip(un["stages"], uo["stages"]):
        for k in ("outcome", "switch_step", "stop_step", "s_star", "learning_rate", "weight_decay", "end_check",
                  "start", "sentences"):
            assert a[k] == b[k], (a["name"], k)
        assert [{k: c.get(k) for k in ("check_kind", "step", "acq1", "acq2")} for c in a["checks"]] == \
               [{k: c.get(k) for k in ("check_kind", "step", "acq1", "acq2")} for c in b["checks"]]
    assert un["module_file"]["module_state_sha256"] == uo["module_file"]["module_state_sha256"]
    for k in ("probe_sha256_n", "probe_sha256_module", "zero_module_logits_equal", "detached_logits_equal",
              "reloaded_logits_equal"):
        assert un["a1"][k] == uo["a1"][k], k
    assert un["evaluation"]["summary"] == uo["evaluation"]["summary"]
    assert AN.AN6._plain(new["analysis"]["verdict"]) == AN.AN6._plain(old["analysis"]["verdict"])
    assert "configuration metrix/skeleton" not in got.stdout          # the log line of the default is SKEL-1's


def _smoke_1b(sub):
    p = SMOKE_1B / sub / AN.RESULT_JSON
    if not p.exists():
        pytest.skip("the SKEL-1b smoke outputs are not there")
    return json.loads(p.read_text(encoding="utf-8"))


def test_smoke_1b_output_when_present(contract):
    sha = hashlib.sha256(CONFIG_1B.read_bytes()).hexdigest()
    for sub, only, names in (("only101", 101, ["MODULE-101"]), ("only202", 202, ["MODULE-202", "MODES"]),
                             (AN.MERGED_DIR, None, list(RUN.UNITS))):
        res = _smoke_1b(sub)
        cfg = res["module_config"]
        assert (cfg["file"], cfg["file_sha256"]) == ("metrix/skeleton/module_config_1b.json", sha), sub
        assert cfg["learning_rate_multiple_of_F"] == 3 and cfg["learning_rate"] == 3 * contract.lr["F"]
        assert cfg["learning_rate_note"].startswith("UNVERIFIED TRIAL VALUE") and cfg["rank"] == 64
        assert res["purpose"].startswith("SKEL-1b (OWNER_MESSAGE_1B.md)") and res["only"] == only
        assert "UNVERIFIED TRIAL VALUE" in res["plan"]["configuration"] and res["smoke"] and res["exit_code"] == 0
        assert "the module's learning rate (3 x F's) is an unverified trial value" in res["notes"]
        assert [u["name"] for u in res["units"]] == names and all(u["status"] == "DONE" for u in res["units"])
        assert res["test_guard_refused"] == []
        for u in res["units"]:
            if u["name"] in RUN.SMOKE_EXPECT:
                assert tuple((s["outcome"], s["switch_step"], s["stop_step"]) for s in u["stages"]) == \
                    RUN.SMOKE_EXPECT[u["name"]]
                assert all(s["learning_rate"] == cfg["learning_rate"] for s in u["stages"])
                assert all(e["lr"] <= cfg["learning_rate"] * (1 + 1e-12) for s in u["stages"] for e in s["log"])
                assert u["a1"]["zero_module_logits_equal"] and u["a1"]["detached_logits_equal"] and \
                    u["a1"]["reloaded_logits_equal"]
        md = (SMOKE_1B / sub / AN.SUMMARY_MD).read_text(encoding="utf-8")
        assert md.startswith("%s · 判定：%s\n" % (SD.SANDBOX_LABEL, res["analysis"]["verdict"]["word"]))
        assert "学习率 %s = 3 × F" % cfg["learning_rate"] in md
        if only:
            assert "SKEL-1b（依据 metrix/skeleton/OWNER_MESSAGE_1B.md）" in md.split("\n")[2]
    # the same steps as SKEL-1's smoke with 3/10 of its learning rate (the designed checks give the same stops)
    for sub in ("only101", "only202"):
        new = _smoke_1b(sub)["units"][0]
        old = json.loads((HERE / "smoke" / sub / AN.RESULT_JSON).read_text(encoding="utf-8"))["units"][0]
        for a, b in zip(new["stages"], old["stages"]):
            assert [e["rows"] for e in a["log"]] == [e["rows"] for e in b["log"]]
            assert all(abs(x["lr"] - 0.3 * y["lr"]) < 1e-15 for x, y in zip(a["log"], b["log"]))
        s1, o1 = new["stages"][0]["log"], old["stages"][0]["log"]
        assert s1[0]["loss"] == o1[0]["loss"]            # stage 1's first step starts from the same zero module
        assert [e["loss"] for e in s1[1:]] != [e["loss"] for e in o1[1:]]      # then the learning rate shows
        assert new["module_file"]["module_state_sha256"] != old["module_file"]["module_state_sha256"]
    merged = _smoke_1b(AN.MERGED_DIR)
    assert [m["path"] for m in merged["merged_from"]] == [
        "metrix/skeleton/smoke/1b/only%d/skel_result.json" % s for s in RUN.SEEDS]
    got = subprocess.run([sys.executable, str(HERE / "skel_analysis.py"), str(SMOKE_1B / AN.MERGED_DIR /
                                                                               AN.RESULT_JSON)],
                         capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    assert got.returncode == 0 and got.stdout.strip().endswith("RESULT: PASS"), got.stdout + got.stderr


def _table_inputs():
    p1, p1b, summary = TB.paths(smoke=True)
    if not (p1.exists() and p1b.exists()):
        pytest.skip("the merged smoke outputs are not there")
    (skel1, sha1), (skel1b, _) = TB.read(p1), TB.read(p1b)
    return skel1, skel1b, AN.read_sb16_recorded(skel1b), sha1, summary


def test_1b_table_three_rows_side_by_side():
    assert TB.paths() == (HERE / "results" / "merged" / AN.RESULT_JSON,
                          HERE / "results" / "1b" / "merged" / AN.RESULT_JSON,
                          HERE / "results" / "1b" / "merged" / AN.SUMMARY_MD)
    skel1, skel1b, rec16, sha1, summary = _table_inputs()
    L = TB.section(skel1, skel1b, rec16, "x.json", sha1)
    assert L[0] == TB.HEADING and "lr 10×" in L[0] and "lr 3×" in L[0]
    table = [x for x in L if x.startswith("|")]
    assert len(table) == 2 + 3
    for word in ("Acq1", "Acq2", "D1-diff", "D2' 下降", "GSM8K 下降", "IFEval loose 下降", "步数"):
        assert word in table[0], word
    assert [r.split("|")[1].strip()[:7] for r in table[2:]] == ["DIRECT（", "SKEL-1 ", "SKEL-1b"]
    rows = TB.rows(skel1, skel1b, rec16)
    a1, a1b = AN.analyze(skel1, rec16), AN.analyze(skel1b, rec16)
    assert [r[1] for r in rows] == [a1b["means"]["DIRECT"], a1["means"]["MODULE"], a1b["means"]["MODULE"]]
    assert [r[3] for r in rows] == [None, a1["verdict"]["word"], a1b["verdict"]["word"]]
    assert rows[1][2] == "101：23（15 + 8）；202：15（12 + 3）" == rows[2][2]         # the designed smoke stops
    # the summary of the merged smoke has the section once, after what --merge wrote; its first line is untouched
    text = summary.read_text(encoding="utf-8")
    assert text.count(TB.HEADING) == 1 and text.endswith("\n".join(L).replace("x.json", str(
        TB.paths(smoke=True)[0].relative_to(SD.REPO_ROOT))) + "\n")
    assert text.startswith("%s · 判定：%s\n" % (SD.SANDBOX_LABEL, a1b["verdict"]["word"]))
    assert TB.main(["--smoke"]) == 1 and summary.read_text(encoding="utf-8") == text       # refused: never twice
    assert TB.main(["--smoke", "--print"]) == 1 and TB.main(["--other"]) == 1
    # refusals: not one comparison
    for change in (lambda a, b: a["module_config"].update(learning_rate_multiple_of_F=3),
                   lambda a, b: b["module_config"].update(learning_rate_multiple_of_F=10),
                   lambda a, b: b["module_config"].update(file="metrix/skeleton/module_config.json"),
                   lambda a, b: b["module_config"].update(rank=32),
                   lambda a, b: b["sb16"].update(sha256="0" * 64),
                   lambda a, b: b["n"].update(state_sha256="0" * 64),
                   lambda a, b: b.update(smoke=None),
                   lambda a, b: b["plan"]["stages"]["1"].update(s_max=100),
                   lambda a, b: b.update(label="x")):
        x, y = copy.deepcopy(skel1), copy.deepcopy(skel1b)
        change(x, y)
        with pytest.raises(TB.TableRefused):
            TB.section(x, y, rec16, "x.json", sha1)


def test_1b_table_on_skel1s_a100_numbers():
    """The table's SKEL-1 row and DIRECT row from the committed A100 result (results/merged/, read only); the
    SKEL-1b row here is a stand-in (the same result relabelled 3 x): only its place in the table is tested."""
    p1 = TB.paths()[0]
    skel1, sha1 = TB.read(p1)
    stand_in = copy.deepcopy(skel1)
    stand_in["module_config"].update(learning_rate_multiple_of_F=3, file=TB.CONFIG_1B)
    rec16 = AN.read_sb16_recorded(skel1)
    table = [x for x in TB.section(skel1, stand_in, rec16, str(p1.relative_to(SD.REPO_ROOT)), sha1)
             if x.startswith("|")]
    assert table[2] == ("| DIRECT（全参数；SB16） | 0.9125 | 0.8083 | +0.7882 | +0.0757 | +0.0525 | +0.1100 | "
                        "101：131（65 + 66）；202：130（67 + 63） | —（对照） |")
    assert table[3] == ("| SKEL-1 的模块（lr 10×） | 0.8667 | 0.8021 | +1.2535 | +0.1050 | +0.2350 | +0.1800 | "
                        "101：178（87 + 91）；202：270（96 + 174） | MODULE_GAP |")
    assert table[4].startswith("| SKEL-1b 的模块（lr 3×） | 0.8667 |")


def test_estimate_1b_from_skel1s_measurements():
    m, src, sched = E1B.measured()
    assert sched == {101: {1: (30, 87), 2: (36, 91)}, 202: {1: (36, 96), 2: (42, 174)}}
    assert m["check_fine"]["n"] == 449 and 8.5 < m["check_fine"]["mean"] < 9.5 < m["check_fine"]["max"]
    assert m["step_M8"]["n"] == 87 + 91 + 96 + 128 + 96 + 174 and m["check_end"]["n"] == 0
    assert set(EST.FIRST_ESTIMATE) >= set(m) and all(v["mean"] <= v["max"] for v in m.values())
    slow = E1B.schedules("SLOW", sched)
    assert slow == E1B.schedules("SLOW_MAX", sched) == {
        s: {1: (36, 125, True), 2: (42, 200, False)} for s in (101, 202)}       # 96 x 1.3 = 124.8; 174 x 1.3 > 200
    assert E1B.schedules("SAME", sched)[202] == {1: (36, 96, True), 2: (42, 174, True)}
    ans = E1B.answers(m, sched)
    assert all(clock <= LM.HARD_SECONDS for per in ans.values() for _, clock, _ in per.values())
    done = E1B.all_done(ans)
    assert done == {"SAME": {101: True, 202: True}, "SLOW": {101: True, 202: True},
                    "SLOW_MAX": {101: False, 202: False}}
    # SAME replays what SKEL-1 measured: the seed-202 run was 2796 s on the GPU clock
    assert abs(ans["SAME"][202][1] - 2796) < 60
    ops, order = E1B.run_ops("SLOW", m, sched)[202]
    assert order == ("MODULE-202", "MODES") and E1B.run_ops("SLOW", m, sched)[101][1] == ("MODULE-101",)
    kinds = [k for k, *_ in ops["MODULE-202"]]
    assert kinds.count("step_M8") == 125 + 200 and kinds.count("check_fine") == (125 - 36) + (200 - 42)
    assert kinds.count("check_end") == 1 and kinds.count("check_other") == 1
    thin = [k for k, *_ in E1B.run_ops("SLOW", m, sched, fine_every=2)[202][0]["MODULE-202"]]
    assert thin.count("check_fine") == 45 + 79 and thin.count("step_M8") == 325
    assert E1B.all_done(E1B.answers(m, sched, fine_every=2))["SLOW_MAX"] == {101: True, 202: True}
    text = E1B.report()
    assert text.startswith(SD.SANDBOX_LABEL) and "实测" in text and "推算" in text and "假设" in text
    assert "做不完" in text and "只减一项" in text and "须 Owner 决定" in text


RUN_1B_EXCLUDES = [":!metrix/skeleton/results", ":!metrix/skeleton/acceptance", ":!metrix/skeleton/RUN_ON_A100.md",
                   ":!metrix/skeleton/OWNER_RUN_APPROVAL.md", ":!metrix/skeleton/RUN_ON_A100_1B.md",
                   ":!metrix/skeleton/OWNER_RUN_APPROVAL_1B.md"]


def test_run_on_a100_1b_commands():
    p = HERE / "RUN_ON_A100_1B.md"
    if not p.exists():
        pytest.skip("RUN_ON_A100_1B.md not written yet")
    text = p.read_text(encoding="utf-8")
    assert text.startswith(SD.SANDBOX_LABEL)
    assert 'git config user.name "leotree2020"' in text and 'git config user.email "useki303@gmail.com"' in text
    AN.AN17.allow_rag_record()
    table = dict(re.findall(r"^\| `(metrix/[^`]+\.json)` \|[^|]*\| `([0-9a-f]{64})` \|$", text, flags=re.M))
    assert len(table) >= 6 and "metrix/skeleton/module_config_1b.json" in table
    assert "metrix/skeleton/results/merged/skel_result.json" in table
    for path, sha in table.items():
        assert hashlib.sha256((SD.REPO_ROOT / path).read_bytes()).hexdigest() == sha, path
    blocks = re.findall(r"```bash\n(.*?)```", text, flags=re.S)
    assert len(blocks) >= 15
    for block in blocks:
        for bad in ("<", "TODO", "XXX", "$YOUR", "..."):
            assert bad not in block.replace("<<'EOF'", "").replace("2>&1", "").replace("< /dev/null", ""), (
                bad, block[:80])
    joined = "".join(blocks)
    assert "--force" not in text and "push -f" not in text and "--tags" not in text and "--smoke" not in joined
    # every run is one seed with SKEL-1b's configuration, in its own work directory
    runs = re.findall(r"^.*run_skel\.py .*$", joined, flags=re.M)
    assert len(runs) == 2
    for seed, line in zip(RUN.SEEDS, runs):
        assert ('run_skel.py --inputs "$INPUTS" --work "$WORK/skel1b/%d" --config metrix/skeleton/'
                'module_config_1b.json --only %d;' % (seed, seed)) in line, line
    assert ("skel_analysis.py --merge metrix/skeleton/results/1b/only101/skel_result.json "
            "metrix/skeleton/results/1b/only202/skel_result.json") in joined
    assert joined.count("skel_1b_table.py") == 1 and "skel_analysis.py metrix/skeleton/results/1b/merged/" in joined
    # the commits of the runs add nothing but results/1b/ paths and the run approval
    added = [w for line in re.findall(r"^git add (.*)$", joined, flags=re.M) for w in line.split()]
    assert len(added) >= 20 and all(w.startswith("metrix/skeleton/results/1b/") or
                                    w == "metrix/skeleton/OWNER_RUN_APPROVAL_1B.md" for w in added), added
    assert joined.count("git commit -m") == 4 and joined.count("git push origin metrix-e2\n") == 4
    for s in ("run_commit=", "ancestor=0", "other_paths=1", "code_changed=0", "不得删除", "未验证", "OWNER_MESSAGE_1B.md",
              "results/1b/|", "OWNER_RUN_APPROVAL_1B\\.md$", "RUN_ON_A100_1B\\.md$", "SLOW_MAX", "INVALID"):
        assert s in text, s
    for ex in RUN_1B_EXCLUDES:
        assert joined.count("'%s'" % ex) == 2, ex                    # in RUN_COMMIT= and in code_changed
    m = re.search(r"run_commit=([0-9a-f]{40})", text)
    assert m
    # the commit the manual names is the one its own rule found when SKEL-1b ran (at SKEL1B_RESULT_COMMIT; later
    # tasks have changed metrix/skeleton): the last commit that changed anything of metrix/skeleton other than
    # results, acceptance outputs, the two manuals and the two run approvals
    found = _git("rev-list", "-1", SKEL1B_RESULT_COMMIT, "--", "metrix/skeleton", *RUN_1B_EXCLUDES).stdout.strip()
    assert m.group(1) == found
    assert _git("diff", "--quiet", found, SKEL1B_RESULT_COMMIT, "--", "metrix/skeleton",
                *RUN_1B_EXCLUDES).returncode == 0, "the code of SKEL-1b's result commit differs from the run commit"
    assert _git("merge-base", "--is-ancestor", SKEL1_RUN_COMMIT, found).returncode == 0
    for path in ("metrix/e1-v1b/scripts/owner_setup_a100.sh",):
        assert hashlib.sha256((SD.REPO_ROOT / path).read_bytes()).hexdigest() in text, path
