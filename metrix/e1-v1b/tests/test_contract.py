"""Every value of the implementation is read from the frozen files (contract.py): thresholds, tolerances, the check
schedule, S_max, the L selection, the GPU trial, seeds and the ST11 constants are not written into the code.

A sentence of the frozen files that differs from the form the implementation was written for stops with
IMPLEMENTATION_FAIL; numbers stated twice are compared; the values are those of the frozen v1b protocol (and of the v1
protocol for the clauses v1b keeps).

Copied from metrix/e1-v1/tests/test_contract.py (commit a8de7a43) and rewritten for v1b.
"""
import copy
import dataclasses
from fractions import Fraction

import pytest

from metrix_e1v1b import contract as C
from metrix_e1v1b.errors import ImplementationFail


def test_values(contract):
    c = contract
    assert c.training.steps_per_pass == c.training.warmup_steps == 30
    assert (c.training.betas, c.training.eps, c.training.grad_clip_norm) == ((0.9, 0.999), 1e-8, 1.0)
    assert c.training.lora_modules == ("q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj")
    assert (c.training.lora_layers, c.training.anchor_docs_per_step, c.training.anchor_n_docs) == (28, 4, 512)
    i = c.iso
    assert i.targets == (Fraction(7, 10), Fraction(8, 10)) and i.stop_level == Fraction(8, 10)
    assert (i.tau_os, i.tau_test, i.switch) == (Fraction(5, 100), Fraction(5, 100), Fraction(1, 2))
    assert (i.coarse, i.fine, i.s_max, i.max_checks) == (15, 3, 240, 76)
    assert (i.d0_passes, i.d0_steps) == (11, 330) and i.reasons == ("NEVER", "OVERSHOOT", "EXCLUDED")
    m = c.methods
    for x in ("F", "A", "L"):
        assert (m[x].max_steps, m[x].checks, m[x].full_eval, m[x].seeds) == (240, "two_stage", "s_t", (101, 202, 303))
    assert (m["F"].learning_rate, m["A"].learning_rate, m["L"].learning_rate) == (3e-5, 1e-4, None)
    assert (m["L"].lora_rank, m["L"].lora_alpha, m["A"].anchor_lambda) == (32, 64, 1.0)
    for x in ("F_d0", "S", "Y", "P+"):
        assert (m[x].max_steps, m[x].checks, m[x].full_eval) == (330, None, "end")
    assert (m["L_select"].seeds, m["L_select"].checks, m["L_select"].full_eval) == ((404,), "two_stage", None)
    ls = c.l_selection
    assert (ls.candidates, ls.seed, ls.rank, ls.alpha, ls.weight_decay) == ((1e-4, 3e-4), 404, 32, 64, 0.0)
    g = c.gpu_trial
    assert (g.seed, g.steps, g.check_steps, g.forced_after) == (909, 12, (3, 6, 9, 12), 6)
    assert g.arms == (("F", 3e-5), ("L", 1e-4), ("L", 3e-4), ("A", 1e-4))
    assert (g.memory_fraction, g.hours_cap) == (Fraction(4, 5), 0.5)
    assert (c.gate0.g4_cb_min, c.gate0.g5_acc_min, c.gate0.st3_cb_min, c.gate0.st3_acc_min) == (0.9, 0.7, 0.9, 0.7)
    assert (c.gate0.g8_score_tol, c.gate0.g8_nll_tol, c.gate0.g8_d2_tol) == (1e-4, 1e-5, 1e-4)
    assert c.gate_d.m_bounds == {"D1-all": 0.1, "D1-diff": 0.1, "D1-same": 0.2}
    assert c.gate_d.p_d1diff == (1.0, 0.0, 0.5) and c.gate_d.p_d2 == (0.05, 0.0, 0.0)
    assert c.statistics.ci95 == (2.5, 97.5) and c.statistics.ci_primary == (1.25, 98.75)
    assert (c.statistics.n_boot, c.statistics.bootstrap_seed) == (10000, 20261130)
    assert c.comparisons.primary_t == Fraction(8, 10) and c.comparisons.primary_metric == "D1-diff"
    assert c.compute.gpu_hours_limit == 12.0 and c.compute.st11_fraction == 0.875
    assert c.compute.disk_min_bytes == 2 * 6.88e9 and c.compute.cublas_workspace_config == ":4096:8"
    assert (c.compute.device_prefix, c.compute.device_min_gib) == ("NVIDIA A100", 79)        # V1-I8
    assert (c.compute.dev_evaluations, c.compute.checks, c.compute.preflight_memory_fraction) == (38, 836, Fraction(4, 5))
    assert c.preflight_steps == 20 and c.preflight_l_lr == 1e-4 and c.training_seeds == (101, 202, 303)


def test_st11_formula_constants(contract):
    """v1b section 12: E = [G + 31 t_load + 4860 t_F + 1200 t_L + 720 t_A + 836 t_chk + 38 t_ev + 33 t_save
    + 34 t_reload + 19 x 1.26 t_ev + 9 x 0.53 t_ev] / 3600 (t_chk in the formula; Task Order 1.2 (h))."""
    terms = contract.compute.st11_terms
    assert terms[0] == (1.0, "G")
    coef = {}
    for k, q in terms:
        coef[q] = coef.get(q, 0.0) + k
    assert coef == pytest.approx({"G": 1, "t_load": 31, "t_F": 4860, "t_L": 1200, "t_A": 720, "t_chk": 836,
                                  "t_ev": 38 + 19 * 1.26 + 9 * 0.53, "t_save": 33, "t_reload": 34})


def _with(fz, path, value):
    """A copy of the Frozen object with one JSON field replaced (the real files are not touched)."""
    f = copy.deepcopy(fz)
    obj = getattr(f, path[0])
    for k in path[1:-1]:
        obj = obj[k]
    obj[path[-1]] = value
    return f


@pytest.mark.parametrize("path, value", [
    (("target_space", "acquisition_check", "check_steps"),
     "coarse: 10, 20, 30, ... until the first check with a_q >= 0.50 (its step is q0); fine: q0 + 3, q0 + 6, ..."),
    (("target_space", "acquisition_check", "coarse_interval_steps"), 10),
    (("target_space", "acquisition_check", "switch_threshold"), "0.60"),
    (("target_space", "acquisition_check", "mode"), "after the optimizer update of step q; model.train()"),
    (("target_space", "iso", "overshoot_rule"),
     "a_{s_t} - t > 0.10 -> NOT_REACHED for that seed, reason OVERSHOOT (checkpoint saved, evaluated and reported, "
     "not compared)"),
    (("target_space", "iso", "s_max_steps"), 270),
    (("target_space", "iso", "targets"), ["0.70", "0.80", "0.90"]),
    (("target_space", "iso", "stop_rule"), "stop after the first check with a_q >= 0.90"),
    (("target_space", "segments", "ST21"), "at the end of segment 4, F not comparable at t = 0.70 -> stop"),
    (("target_space", "segments", "decisions"), "the program waits for the Review Gate between segments"),
    (("target_space", "final_status", "early_stop"), "ST21 or ST22 -> final status MATCH_FAILED"),
    (("target_space", "gpu", "st11_estimate"), "E = [G] / 3600 hours"),
    (("target_space", "gpu", "gpu_hours_limit"), 9),
    (("target_space", "gpu_trial", "seed"), 910),
    (("target_space", "l_selection", "seed"), 405),
    (("target_space", "l_selection", "candidates_learning_rate"), [0.0003, 0.0001]),
    (("target_space", "pending"), ["something"]),
    (("damage_manifest", "gate_d", "G-D1"), {"rule": "per seed: something else"}),
    (("damage_manifest", "comparison", "primary"),
     "TEST, t = 0.70, D1-diff, Delta(L-F) and Delta(A-F); Bonferroni over the 2: 97.5% CI"),
])
def test_a_changed_frozen_sentence_stops(fz, path, value):
    C.load(fz)                                                  # positive control
    with pytest.raises(ImplementationFail):
        C.load(_with(fz, path, value))


@pytest.mark.parametrize("old, new", [
    ("ST7 = 12 小时;ST11 的界限 = 0.875 × 12 = 10.5 小时。", "ST7 = 12 小时;ST11 的界限 = 0.9 × 12 = 10.8 小时。"),
    ("`Fraction(\"0.70\")`", "`Fraction(\"0.75\")`"),
    ("+ 836·t_chk +", "+ 800·t_chk +"),
    ("E = [ G + 31·t_load", "E = [ G + 30·t_load"),
    ("(L 用候选学习率 1e-4,", "(L 用候选学习率 3e-5,"),
    ("`L_SELECT_SEED = 404`", "`L_SELECT_SEED = 405`"),
    ("`TRIAL_SEED = 909`", "`TRIAL_SEED = 910`"),
])
def test_a_changed_v1b_protocol_sentence_stops(fz, old, new):
    assert fz.protocol_text.count(old) == 1
    f = dataclasses.replace(fz, protocol_text=fz.protocol_text.replace(old, new))
    with pytest.raises(ImplementationFail):
        C.load(f)


@pytest.mark.parametrize("old, new", [
    ("`Acc_CB(F@d0)` ≥ 0.90,3 个种子都满足", "`Acc_CB(F@d0)` ≥ 0.90,2 个种子都满足"),
    ("各用 97.5% CI(第 1.25 与 98.75 百分位)", "各用 97.5% CI(第 2.5 与 97.5 百分位)"),
])
def test_a_changed_v1_protocol_sentence_stops(fz, old, new):
    """The clauses v1b keeps are read from the v1 protocol at the v1 freeze commit (v1b section 0)."""
    assert fz.v1_protocol_text.count(old) == 1
    f = dataclasses.replace(fz, v1_protocol_text=fz.v1_protocol_text.replace(old, new))
    with pytest.raises(ImplementationFail):
        C.load(f)
