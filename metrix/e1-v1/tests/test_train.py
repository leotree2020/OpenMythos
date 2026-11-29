"""Training (protocol v1 sections 4, 6.3, 6.7, 11; train.py) with random-initialisation models on the CPU.

Implementation Task Order V1.0 section 6:
  test 2  the evaluation in the middle of training does not change the training: with the same seed, runs with and
          without the dose-point evaluation end with the same state_sha256 -- for F, L and A, and with the evaluation
          followed by a checkpoint save and by no save (Review Gate / Owner stage B requirement 6);
  test 3  the saving rule of 6.7: over many random acquisition sequences (non-monotone included), both ends of every
          bracket that 6.4 judges qualified were saved in place;
  test 5  an L checkpoint holds only the adapter; reloaded, its outputs equal those of the model at the end of
          training bit for bit.
Also: the 21-run plan, the schedule (B1, B3, warmup then constant), trainable counts, formal / smoke / preflight
modes (formal mode cannot take the smoke reductions; task order section 7), ST6.
"""
import dataclasses
import random
from fractions import Fraction

import pytest
import torch

from conftest import GUARD, small_contract, tiny_model
from metrix_e1v1 import evaluate as EV
from metrix_e1v1 import iso as ISO
from metrix_e1v1 import mode as M
from metrix_e1v1 import stats as S
from metrix_e1v1 import train as T
from metrix_e1v1.errors import ImplementationFail


# ----------------------------------------------------------------------------------------------- plan, schedule

def test_plan_has_21_runs_in_protocol_order(contract, fz):
    plan = T.check_plan_count(T.run_plan(contract), fz)
    names = [s.name for s in plan]
    assert len(plan) == 21 == fz.dose_space["counts"]["total_training_runs"]
    assert names[:6] == ["Z0-seed101", "Z0-seed202", "Z0-seed303", "P+-seed101", "P+-seed202", "P+-seed303"]
    assert names[6] == "F-seed101"                                  # step 6 starts with F seed 101 (ST3)
    assert names[6:15] == ["F-seed%d" % s for s in (101, 202, 303)] + ["S-seed%d" % s for s in (101, 202, 303)] + \
        ["Y-seed%d" % s for s in (101, 202, 303)]
    assert names[15:] == ["L-seed%d" % s for s in (101, 202, 303)] + ["A-seed%d" % s for s in (101, 202, 303)]


def test_methods_and_controls_from_the_frozen_files(contract):
    m = contract.methods
    assert (m["F"].learning_rate, m["F"].weight_decay, m["F"].passes) == (3e-5, 0.0, 32)
    assert (m["L"].learning_rate, m["L"].lora_rank, m["L"].lora_alpha) == (1e-3, 32, 64)
    assert (m["A"].learning_rate, m["A"].anchor_lambda) == (1e-4, 1.0)
    assert (m["S"].corpus, m["S"].learning_rate, m["S"].passes) == ("train_S.jsonl", 3e-5, 11)
    assert (m["Y"].corpus, m["Y"].batch, m["Y"].passes) == ("train_Y.jsonl", 16, 11)
    assert (m["Z0"].learning_rate, m["Z0"].weight_decay, m["Z0"].passes) == (0.0, 0.0, 2)
    assert (m["P+"].learning_rate, m["P+"].weight_decay, m["P+"].passes) == (1e-4, 0.1, 11)
    assert contract.dose.passes == (1, 2, 3, 4, 6, 8, 11, 16, 23, 32) and contract.dose.d0 == 11
    assert T.dose_points("F", contract) == {k: j for j, k in enumerate(contract.dose.passes, 1)}
    assert T.dose_points("P+", contract) == {11: None} and T.dose_points("Z0", contract) == {2: None}


def test_schedule_warmup_then_constant(contract):
    tr = contract.training
    peak = contract.methods["F"].learning_rate
    assert [T.lr_at(s, peak, tr.warmup_steps) for s in (1, 15, 30, 31, 960)] == \
        [peak / 30, peak * 15 / 30, peak, peak, peak]
    with pytest.raises(ValueError):
        T.lr_at(0, peak, tr.warmup_steps)
    plan = T.schedule(240, 8, 101, 32, tr.order_purpose)
    assert len(plan) == 960 and plan[0][:2] == (1, 1) and plan[29][:2] == (30, 1) and plan[30][:2] == (31, 2)
    for k in (1, 2, 32):
        rows = sorted(i for _, kk, b in plan if kk == k for i in b)
        assert rows == list(range(240))                             # every row once per pass (B3)
    assert T.pass_batches(240, 8, 101, 1, tr.order_purpose) != T.pass_batches(240, 8, 101, 2, tr.order_purpose)
    assert T.anchor_docs(1, tr) == [4, 5, 6, 7] and T.anchor_docs(128, tr) == [0, 1, 2, 3]


def test_formal_mode_cannot_take_smoke_reductions(contract):
    with pytest.raises(ValueError):
        M.RunMode(M.FORMAL, steps_per_pass=2)
    with pytest.raises(ValueError):
        M.RunMode(M.FORMAL, eval_units=3)
    with pytest.raises(ValueError):
        M.RunMode(M.FORMAL, preflight_steps=20)
    assert M.FORMAL_MODE.pass_steps(contract.training.steps_per_pass) == 30
    with pytest.raises(ValueError):
        M.smoke_mode(30).pass_steps(30)
    with pytest.raises(ValueError):
        M.RunMode(M.PREFLIGHT, preflight_steps=20, steps_per_pass=2)
    assert M.preflight_mode(contract).preflight_steps == contract.preflight_steps == 20


def test_formal_and_preflight_refuse_the_cpu(contract, tok, data_rows):
    for mode in (M.FORMAL_MODE, M.preflight_mode(contract)):
        with pytest.raises(ImplementationFail, match="only on the GPU"):
            T.train_run(tiny_model(), tok, data_rows, T.RunSpec("F", 101), contract, mode, "cpu", margin=GUARD)
    with pytest.raises(ImplementationFail):
        EV.require_gpu(M.FORMAL_MODE, "cpu")


@pytest.mark.parametrize("method", ["F", "A", "S", "Y", "Z0", "P+", "L"])
def test_trainable_counts(contract, method):
    m = tiny_model()
    full = T.count_parameters(m)
    T.prepare(m, T.RunSpec(method, 101), contract, M.smoke_mode(2))
    if method == "L":
        cfg = m.config
        h, inter, q, kv = cfg.hidden_size, cfg.intermediate_size, cfg.num_attention_heads * cfg.head_dim, \
            cfg.num_key_value_heads * cfg.head_dim
        shapes = [(h, q), (h, kv), (h, kv), (q, h), (h, inter), (h, inter), (inter, h)]
        want = cfg.num_hidden_layers * sum(32 * (i + o) for i, o in shapes)
        assert T.count_parameters(m, True) == want
        assert all(p.requires_grad == n.endswith(T.LORA_KEYS) for n, p in m.named_parameters())
    else:
        assert T.count_parameters(m, True) == full


# --------------------------------------------------------------------------------------------- test 2

def _evaluator(tok, data, fz, contract, mode, save_dir=None, acqs=None):
    """A dose-point callback: the DEV evaluation (reduced in smoke mode), the acquisition, and optionally the 6.7
    decision with a checkpoint save of every point (save_dir; base hash for L)."""
    ev = contract.evaluation
    small = EV.smoke_subset(data, mode, ev)

    def cb(event):
        out = EV.evaluate_model(event["model"], tok, data, fz.templates, ev, mode, "cpu")
        summ = S.fact_summary(out["qa"], out["cb"], small["facts.jsonl"], contract.statistics.strata, "dev")
        if acqs is not None:
            acqs.append(summ["acc_learned"])
        rec = {"acq": str(summ["acc_learned"]), "d1_first": out["d1"][0]["nll"], "d2_first": out["d2"][0]["scores"]}
        if save_dir is not None:
            spec = event["spec"]
            base = "0" * 64 if spec.method == "L" else None
            rec["checkpoint"] = T.save_checkpoint(event["model"], spec, event["pass"], save_dir, base_state_sha256=base)
        return rec
    return cb


@pytest.mark.parametrize("method", ["F", "L", "A"])
def test_2_dose_point_evaluation_does_not_change_training(method, contract, fz, tok, data_rows, tmp_path):
    """Three runs with the same seed: no evaluation; evaluation at every dose point without a save; evaluation with a
    checkpoint save at every dose point. Final state_sha256 and every step's loss and gradient norm are equal."""
    c = small_contract(contract)
    mode = M.smoke_mode(2, eval_units=2)
    spec = T.RunSpec(method, 101)
    runs = {}
    for case, cb in (("no_evaluation", None),
                     ("evaluation_no_save", _evaluator(tok, data_rows, fz, c, mode)),
                     ("evaluation_and_save", _evaluator(tok, data_rows, fz, c, mode, save_dir=tmp_path / method))):
        model = tiny_model()
        res = T.train_run(model, tok, data_rows, spec, c, mode, "cpu", margin=GUARD, on_dose_point=cb)
        runs[case] = (T.state_sha256(model), [(e["loss"], e["grad_norm"]) for e in res.log], res)
    hashes = {k: v[0] for k, v in runs.items()}
    assert len(set(hashes.values())) == 1, hashes
    assert runs["no_evaluation"][1] == runs["evaluation_no_save"][1] == runs["evaluation_and_save"][1]
    res = runs["evaluation_and_save"][2]
    assert [d["pass"] for d in res.dose_points] == [1, 2, 4] and [d["dose_index"] for d in res.dose_points] == [1, 2, 3]
    assert all("checkpoint" in d for d in res.dose_points)
    assert res.steps_run == 8 and res.warmup_steps == 2
    assert runs["no_evaluation"][2].dose_points and "acq" not in runs["no_evaluation"][2].dose_points[0]
    # the trained model differs from the initial one (the comparison is not vacuous)
    assert hashes["no_evaluation"] != T.state_sha256(tiny_model())


def test_2_a_random_stream_change_is_detected(contract, tok, data_rows):
    c = small_contract(contract)

    def bad(event):
        torch.rand(1)
        return {}
    with pytest.raises(ImplementationFail, match="changed a random stream"):
        T.train_run(tiny_model(), tok, data_rows, T.RunSpec("F", 101), c, M.smoke_mode(2), "cpu", margin=GUARD, on_dose_point=bad)


def test_2_evaluation_runs_in_eval_mode_without_gradients(contract, tok, data_rows):
    c = small_contract(contract)
    seen = []

    def cb(event):
        seen.append((event["model"].training, torch.is_grad_enabled()))
        return {}
    T.train_run(tiny_model(), tok, data_rows, T.RunSpec("A", 101), c, M.smoke_mode(2), "cpu", margin=GUARD, on_dose_point=cb)
    assert seen == [(False, False)] * 3


# --------------------------------------------------------------------------------------------- test 3

def _sequences(rng, n_seq, length):
    """Random acquisition sequences: monotone, noisy, and arbitrary (non-monotone), on the 1/240 grid and coarser."""
    out = []
    for i in range(n_seq):
        kind = i % 3
        den = rng.choice([240, 40, 20, 10])
        if kind == 0:
            vals = sorted(rng.randint(0, den) for _ in range(length))
        elif kind == 1:
            base = sorted(rng.randint(0, den) for _ in range(length))
            vals = [min(den, max(0, v + rng.randint(-den // 10, den // 10))) for v in base]
        else:
            vals = [rng.randint(0, den) for _ in range(length)]
        out.append([Fraction(v, den) for v in vals])
    return out


def test_3_every_qualified_bracket_end_was_saved(contract):
    """6.7 decided in place (a_1..a_j known at point j) saves both ends of every bracket 6.4 qualifies."""
    rng = random.Random(20261129)
    d = contract.dose
    seqs = _sequences(rng, 3000, len(d.passes))
    seqs += [[Fraction(x, 100) for x in s] for s in ([60, 70, 80, 90, 95, 96, 97, 98, 99, 100],
                                                     [50, 95, 60, 75, 85, 70, 92, 88, 91, 99],
                                                     [69, 70, 79, 80, 89, 90, 91, 92, 93, 94],
                                                     [0, 0, 0, 0, 60, 60, 80, 80, 100, 100])]
    brackets = 0
    for a in seqs:
        saved = {j for j in range(1, len(a) + 1) if ISO.should_save(a, j, d.targets, d.tau_dev)}
        for t in d.targets:
            b = ISO.bracket(a, t, d.tau_dev)
            if b["status"] == ISO.BRACKETED:
                brackets += 1
                assert b["lo"] in saved and b["hi"] in saved, (a, t, b, saved)
    assert brackets > 1000


def test_3_save_reasons_include_d0_and_controls(contract):
    c = contract
    a = [Fraction(1, 10)] * 7
    assert T.save_reasons(T.RunSpec("F", 101), c, c.dose.d0, 7, a) == ["always: F at d0"]
    assert T.save_reasons(T.RunSpec("L", 101), c, c.dose.d0, 7, a) == []
    assert T.save_reasons(T.RunSpec("A", 101), c, 1, 1, [Fraction(65, 100)]) == ["6.7 t=7/10"]
    for m in ("S", "Y", "Z0", "P+"):
        assert T.save_reasons(T.RunSpec(m, 202), c, c.methods[m].passes, None, None) == ["always: %s final" % m]


@pytest.mark.parametrize("method, acqs, want", [
    ("L", ["0.55", "0.65", "0.75", "0.95"], [2, 3, 4]),          # 6.7 only (t = 0.7 at 2 and 3, t = 0.9 at 4)
    ("F", ["0.10", "0.20", "0.30", "0.40"], [3]),                # nothing by 6.7; d0 (pass 3 here) always
    ("A", ["0.85", "0.86", "0.92", "0.99"], [1, 2, 3]),         # t = 0.8 at 1, 2; t = 0.9 at 3; nothing at 4
])
def test_3_dose_point_handler_saves_in_place_by_6_7(method, acqs, want, contract, tok, data_rows, tmp_path):
    """The production callback (train.dose_point_handler) decides each save in place from a_1..a_j: the checkpoints
    written are exactly those of the 6.7 rule plus the always-saved ones; every qualified bracket end is among them."""
    c = small_contract(contract, passes=4, ladder=(1, 2, 3, 4))
    script = iter(Fraction(x) for x in acqs)
    spec = T.RunSpec(method, 101)
    h = T.dose_point_handler(spec, c, evaluate=lambda m: {"stub": True}, acquisition=lambda ev: next(script),
                             ckpt_dir=tmp_path, base_state_sha256="0" * 64 if method == "L" else None)
    res = T.train_run(tiny_model(), tok, data_rows, spec, c, M.smoke_mode(1), "cpu", margin=GUARD, on_dose_point=h)
    saved = [d["pass"] for d in res.dose_points if d["checkpoint"]]
    assert saved == want and sorted(p.name for p in tmp_path.iterdir()) == ["%s-pass%02d.pt" % (spec.name, k) for k in want]
    assert h.acquisitions == [Fraction(x) for x in acqs]
    for t in c.dose.targets:
        b = ISO.bracket(h.acquisitions, t, c.dose.tau_dev)
        if b["status"] == ISO.BRACKETED:
            assert {c.dose.passes[b["lo"] - 1], c.dose.passes[b["hi"] - 1]} <= set(saved)


def test_3_dose_point_handler_refuses_a_float_acquisition(contract, tok, data_rows, tmp_path):
    """Protocol 6.4 2a: the acquisitions of 6.7 are exact; a float (0.7 is 0.6999... as a binary fraction) is refused
    instead of being converted (code-reviewer round 2 of the first work commit, MAJOR)."""
    c = small_contract(contract, passes=4, ladder=(1, 2, 3, 4))
    spec = T.RunSpec("A", 101)
    h = T.dose_point_handler(spec, c, evaluate=lambda m: {}, acquisition=lambda ev: 0.7, ckpt_dir=tmp_path)
    with pytest.raises(ImplementationFail, match="not an exact fraction"):
        T.train_run(tiny_model(), tok, data_rows, spec, c, M.smoke_mode(1), "cpu", margin=GUARD, on_dose_point=h)
    assert not list(tmp_path.iterdir())


def test_full_checkpoint_stores_the_tied_embedding_once(contract, tmp_path):
    m = tiny_model()
    assert m.model.embed_tokens.weight.data_ptr() == m.lm_head.weight.data_ptr()          # tied
    info = T.save_checkpoint(m, T.RunSpec("Z0", 101), 2, tmp_path)
    unique = sum(p.numel() * p.element_size() for p in m.parameters())
    assert info["bytes"] < 1.05 * unique, (info["bytes"], unique)
    sd = torch.load(info["path"], map_location="cpu", weights_only=True)["state_dict"]
    assert sd["model.embed_tokens.weight"].data_ptr() == sd["lm_head.weight"].data_ptr()


# --------------------------------------------------------------------------------------------- test 5

def test_5_lora_checkpoint_holds_only_the_adapter_and_reloads_bitwise(contract, tok, data_rows, tmp_path):
    c = small_contract(contract)
    mode = M.smoke_mode(2)
    base_hash = T.state_sha256(tiny_model())
    model = tiny_model()
    spec = T.RunSpec("L", 202)
    T.train_run(model, tok, data_rows, spec, c, mode, "cpu", margin=GUARD)
    info = T.save_checkpoint(model, spec, 4, tmp_path, base_state_sha256=base_hash)
    payload = torch.load(info["path"], map_location="cpu", weights_only=True)
    assert payload["kind"] == "lora_adapter" and payload["base_state_sha256"] == base_hash
    assert payload["adapter"] and all(n.rsplit(".", 1)[-1] in T.LORA_KEYS for n in payload["adapter"])
    n_adapter = sum(t.numel() for t in payload["adapter"].values())
    assert n_adapter == T.count_parameters(model, True) and n_adapter < T.count_parameters(model) / 10
    reloaded, sha = T.reload_checkpoint(info["path"], tiny_model, c, spec, mode)
    assert sha == info["state_sha256"] == T.state_sha256(model)
    x = torch.tensor([tok.encode("The capital of Zorbax is", add_special_tokens=False)])
    with torch.no_grad():
        assert torch.equal(model(input_ids=x).logits, reloaded(input_ids=x).logits)
    # the adapter changed in training (B starts at 0)
    assert any(n.endswith("lora_B") and t.abs().sum() > 0 for n, t in payload["adapter"].items())
    # another base is refused
    with pytest.raises(ImplementationFail, match="was trained on"):
        T.reload_checkpoint(info["path"], lambda: tiny_model(seed=1), c, spec, mode)


def test_full_checkpoint_reload_and_no_overwrite(contract, tok, data_rows, tmp_path):
    c = small_contract(contract)
    model = tiny_model()
    spec = T.RunSpec("P+", 101)
    T.train_run(model, tok, data_rows, spec, c, M.smoke_mode(1), "cpu", margin=GUARD)
    info = T.save_checkpoint(model, spec, c.methods["P+"].passes, tmp_path)
    reloaded, sha = T.reload_checkpoint(info["path"], tiny_model, c, spec, M.smoke_mode(1))
    assert sha == info["state_sha256"]
    with pytest.raises(ImplementationFail, match="not overwritten"):
        T.save_checkpoint(model, spec, c.methods["P+"].passes, tmp_path)
    with pytest.raises(ImplementationFail, match="needs the base state_sha256"):
        T.save_checkpoint(model, T.RunSpec("L", 101), 1, tmp_path)


def test_st6_non_finite(contract, tok, data_rows):
    c = small_contract(contract)
    m = tiny_model()
    with torch.no_grad():
        m.model.embed_tokens.weight.fill_(float("nan"))
    with pytest.raises(T.NonFinite) as e:
        T.train_run(m, tok, data_rows, T.RunSpec("F", 101), c, M.smoke_mode(2), "cpu", margin=GUARD)
    assert (e.value.stop, e.value.status) == ("ST6", "IMPLEMENTATION_FAIL")


def test_arm_a_base_copy_is_frozen_and_anchor_kl_is_zero_at_start(contract, tok, data_rows):
    m = tiny_model()
    base = T.make_base_copy(m)
    ids, mask = T.pad_right([r["ids"] for r in data_rows["anchor_text.jsonl"][:4]], contract.training.endoftext_id, "cpu")
    with torch.no_grad():
        assert float(T.anchor_kl(m(input_ids=ids, attention_mask=mask).logits,
                                 base(input_ids=ids, attention_mask=mask).logits, mask)) == 0.0
    assert T.count_parameters(base, True) == 0


def test_controls_use_the_f_code_path(contract, tok, data_rows):
    c = dataclasses.replace(small_contract(contract))
    res = T.train_run(tiny_model(), tok, data_rows, T.RunSpec("Z0", 303), c, M.smoke_mode(2), "cpu", margin=GUARD)
    assert res.steps_run == 4 and [d["pass"] for d in res.dose_points] == [2] and res.dose_points[0]["dose_index"] is None
    assert all(e["lr"] == 0.0 for e in res.log)
    with pytest.raises(ImplementationFail, match="not a seed"):
        T.train_run(tiny_model(), tok, data_rows, T.RunSpec("Z0", 404), c, M.smoke_mode(2), "cpu", margin=GUARD)
