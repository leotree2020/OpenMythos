"""Every stage B value is read from the frozen files (Implementation Task Order V1.0 section 3: thresholds,
tolerances, dose ladder, seeds and the ST11 constants are not written into the code; contract.py).

A sentence of the frozen files that differs from the form the implementation was written for stops with
IMPLEMENTATION_FAIL; numbers stated twice are compared; the values are those of the frozen protocol.
"""
import copy
import dataclasses
from fractions import Fraction

import pytest

from metrix_e1v1 import contract as C
from metrix_e1v1.errors import ImplementationFail


def test_values(contract):
    c = contract
    assert c.training.steps_per_pass == c.training.warmup_steps == 30
    assert (c.training.betas, c.training.eps, c.training.grad_clip_norm) == ((0.9, 0.999), 1e-8, 1.0)
    assert c.training.lora_modules == ("q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj")
    assert (c.training.lora_layers, c.training.anchor_docs_per_step, c.training.anchor_n_docs) == (28, 4, 512)
    assert c.dose.targets == (Fraction(7, 10), Fraction(8, 10), Fraction(9, 10))
    assert (c.gate0.g4_cb_min, c.gate0.g5_acc_min, c.gate0.st3_cb_min, c.gate0.st3_acc_min) == (0.9, 0.7, 0.9, 0.7)
    assert (c.gate0.g8_score_tol, c.gate0.g8_nll_tol, c.gate0.g8_d2_tol) == (1e-4, 1e-5, 1e-4)
    assert c.gate_d.m_bounds == {"D1-all": 0.1, "D1-diff": 0.1, "D1-same": 0.2}
    assert c.gate_d.p_d1diff == (1.0, 0.0, 0.5) and c.gate_d.p_d2 == (0.05, 0.0, 0.0)
    assert c.statistics.ci95 == (2.5, 97.5) and c.statistics.ci_primary == (1.25, 98.75)
    assert (c.statistics.n_boot, c.statistics.bootstrap_seed) == (10000, 20261130)
    assert c.comparisons.primary_t == Fraction(8, 10) and c.comparisons.primary_metric == "D1-diff"
    assert c.compute.gpu_hours_limit == 9.0 and c.compute.st11_fraction == 0.875
    assert c.compute.disk_min_bytes == 2 * 6.88e9 and c.compute.cublas_workspace_config == ":4096:8"
    assert (c.compute.device_prefix, c.compute.device_min_gib) == ("NVIDIA A100", 79)        # V1-I8
    assert c.preflight_steps == 20 and c.training_seeds == (101, 202, 303)


def test_st11_formula_constants(contract):
    terms = contract.compute.st11_terms
    assert terms[0] == (1.0, "G")
    coef = {}
    for k, q in terms:
        coef[q] = coef.get(q, 0.0) + k
    assert coef == pytest.approx({"G": 1, "t_load": 26, "t_F": 2880 + 3150, "t_L": 2880, "t_A": 2880,
                                  "t_ev": 107 + 46 * 1.26 + 9 * 0.53, "t_save": 45, "t_reload": 61})


def _with(fz, path, value):
    """A copy of the Frozen object with one JSON field replaced (the real files are not touched)."""
    f = copy.deepcopy(fz)
    obj = getattr(f, path[0])
    for k in path[1:-1]:
        obj = obj[k]
    obj[path[-1]] = value
    return f


@pytest.mark.parametrize("path, value", [
    (("dose_space", "training_contract", "warmup"), "linear from 0 over the first 31 steps (pass 1)"),
    (("dose_space", "training_contract", "scheduler"), "cosine after warmup"),
    (("dose_space", "iso", "tau_dev_rule"), "t - a_{j*-1} <= 0.20 and a_{j*} - t <= 0.10, otherwise NOT_REACHED for that seed"),
    (("damage_manifest", "gate_d", "G-D1"), {"rule": "per seed: something else"}),
    (("damage_manifest", "comparison", "primary"), "TEST, t = 0.70, D1-diff, Delta(L-F) and Delta(A-F); Bonferroni over the 2: 97.5% CI"),
    (("dose_space", "dose", "d0_passes"), 12),
])
def test_a_changed_frozen_sentence_stops(fz, path, value):
    with pytest.raises(ImplementationFail):
        C.load(_with(fz, path, value))


@pytest.mark.parametrize("old, new", [
    ("`Acc_CB(F@d0)` ≥ 0.90,3 个种子都满足", "`Acc_CB(F@d0)` ≥ 0.90,2 个种子都满足"),
    ("各用 97.5% CI(第 1.25 与 98.75 百分位)", "各用 97.5% CI(第 2.5 与 97.5 百分位)"),
    ("ST7 = 9 小时,ST11 界限 = 0.875 × 9 = 7.875 小时。", "ST7 = 9 小时,ST11 界限 = 0.9 × 9 = 8.1 小时。"),
    ("`Fraction(\"0.10\")`", "`Fraction(\"0.15\")`"),
])
def test_a_changed_protocol_sentence_stops(fz, old, new):
    assert fz.protocol_text.count(old) == 1
    f = dataclasses.replace(fz, protocol_text=fz.protocol_text.replace(old, new))
    with pytest.raises(ImplementationFail):
        C.load(f)
