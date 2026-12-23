"""Gate D (v1 sections 7.5, 7.6 kept by v1b; v1b 7.5: G-D5 over the s_t evaluations; gate_d.py). Copied from
metrix/e1-v1/tests/test_gate_d.py (commit a8de7a43) and adapted to v1b.

  test 6  Z0: with learning rate 0 every parameter tensor is torch.equal to N's (trained, saved and reloaded on the
          CPU with a random-initialisation model); a parameter changed from -0.0 to +0.0 still passes G-D1, a changed
          value does not.
  test 7  Gate D: G-D1 to G-D4 each passing and failing; a failed D2 condition gives D2_NOT_QUALIFIED with Gate D
          still passing; a failed D1 condition fails Gate D (ST14 flag; the stop itself is stops.st14).
Also the per-unit comparison of G-D1 / G-D4 / G0.8 (tolerances, near-tie rule) and the margin content.
"""
import copy
import dataclasses
import random

import pytest
import torch

from conftest import small_contract, tiny_model
from metrix_e1v1b import evaluate as EV
from metrix_e1v1b import gate_d as GD
from metrix_e1v1b import mode as M
from metrix_e1v1b import train as T

DOMAINS = ("books", "c4", "fineweb", "wikitext")


# ------------------------------------------------------------------------------------------------- test 6

def test_6_z0_parameters_equal_n_after_save_and_reload(contract, fz, tok, data_rows, tmp_path):
    c = small_contract(contract)
    mode = M.smoke_mode(2, eval_units=2)
    n = tiny_model()
    z0 = tiny_model()
    spec = T.RunSpec("Z0", 101)
    res = T.train_run(z0, tok, data_rows, spec, c, mode, "cpu", on_event=lambda e: {})
    assert res.steps_run == 4 and all(e["lr"] == 0.0 for e in res.log) and any(e["grad_norm"] > 0 for e in res.log)
    info = T.save_checkpoint(z0, spec, res.steps_run, tmp_path)
    reloaded, sha = T.reload_checkpoint(info["path"], tiny_model, c, spec, mode)
    eq = GD.parameter_equality(reloaded, n)
    assert eq["all_equal"] and eq["tensors"] == len(n.state_dict())
    # per-unit DEV comparison of Z0 and N (G-D1 second part)
    ev = contract.evaluation
    e_z = EV.evaluate_model(reloaded, tok, data_rows, fz.templates, ev, mode, "cpu")
    e_n = EV.evaluate_model(n, tok, data_rows, fz.templates, ev, mode, "cpu")
    cmp = GD.unit_compare(e_z, e_n, **GD.compare_tolerances(contract.gate_d))
    assert cmp["satisfied"] and cmp["max_score_diff"] == cmp["max_nll_diff"] == cmp["max_d2_diff"] == 0.0


def test_6_signed_zero_counts_as_equal_a_changed_value_does_not():
    n = tiny_model()
    z = copy.deepcopy(n)
    with torch.no_grad():
        n.model.norm.weight[0] = -0.0
        z.model.norm.weight[0] = 0.0
    assert torch.signbit(n.model.norm.weight[0]) and not torch.signbit(z.model.norm.weight[0])
    assert GD.parameter_equality(z, n)["all_equal"]
    assert T.state_sha256(z) != T.state_sha256(n)                       # the raw bytes differ (reported only)
    with torch.no_grad():
        z.model.norm.weight[1] += 1e-3
    eq = GD.parameter_equality(z, n)
    assert not eq["all_equal"] and eq["unequal"] == ["model.norm.weight"]


# ------------------------------------------------------------------------------------------- synthetic DEV evaluations

def fake_eval(seed, nll_shift=None, d2_correct=None, n_windows=100, n_items=800, nll_sd=0.02):
    """A DEV evaluation (evaluate.evaluate_model layout) with synthetic per-unit values; the window noise is the same
    for every call (so a shift is the per-window damage exactly). `seed` only names the evaluation."""
    nll_shift = nll_shift or {}
    qa = [{"fact_id": "f%d" % i, "template_id": "t", "scores": [-1.0, -2.0, -3.0, -4.0], "prediction": 0,
           "top2_gap": 1.0, "correct": True} for i in range(20)]
    cb = [dict(r) for r in qa[:10]]
    r2 = random.Random(1)
    d1 = [{"domain": d, "doc_id": i, "n_w": 256, "nll": 3.0 + r2.gauss(0, nll_sd) + nll_shift.get(d, 0.0)}
          for d in DOMAINS for i in range(n_windows)]
    d2 = []
    for i in range(n_items):
        ok = d2_correct(i) if d2_correct else (i % 2 == 0)
        d2.append({"item": i, "answer": "A", "answer_index": 0, "scores": [-1.0 if ok else -2.0, -1.5, -3.0, -4.0],
                   "correct": ok, "prediction": 0 if ok else 1, "top2_gap": 0.5})
    return {"split": "dev", "parts": ["qa", "cb", "d1", "d2"], "qa": qa, "cb": cb, "d1": d1, "d2": d2}


@pytest.fixture
def c(contract):
    return dataclasses.replace(contract, statistics=dataclasses.replace(contract.statistics, n_boot=300))


def _inputs(c, p_shift=1.5, p_d2=lambda i: i % 2 == 0 and i % 10 != 0, n_sd=0.02):
    n = fake_eval(0, nll_sd=n_sd)
    seeds = c.methods["P+"].seeds
    p_evals = {s: fake_eval(s, nll_shift={"books": p_shift, "c4": p_shift, "wikitext": p_shift, "fineweb": 0.2},
                            d2_correct=p_d2, nll_sd=n_sd) for s in seeds}
    p_plus = GD.control_damage(p_evals, n, "P+", c)
    noise = GD.noise_baseline(n, c)
    ok_units = GD.unit_compare(n, n, **GD.compare_tolerances(c.gate_d))
    z0 = {s: {"parameters": {"all_equal": True, "unequal": [], "tensors": 3}, "units": ok_units}
          for s in c.methods["Z0"].seeds}
    repro = {"state_sha256_equal": True, "units": ok_units}
    return z0, p_plus, repro, noise


def test_7_gate_d_passes(c):
    z0, p, r, nz = _inputs(c)
    out = GD.judge(z0, p, r, nz, c, M.FORMAL_MODE)
    assert out["gate_d_status"] == "PASS" and out["d2_status"] == GD.D2_QUALIFIED and not out["st14"]
    assert all(out["conditions"].values()) and out["reasons"] == []
    assert p["metrics"]["D1-diff"]["avg"]["point"] == pytest.approx(1.5) and p["metrics"]["D2"]["avg"]["point"] == pytest.approx(0.1)
    assert set(nz) == {"D1-all", "D1-diff", "D1-same", "D2"} and all(v["m"] == 2 * v["sigma_N"] for v in nz.values())


def test_7_g_d1_fails(c):
    z0, p, r, nz = _inputs(c)
    z0[202] = {"parameters": {"all_equal": False, "unequal": ["x"], "tensors": 3}, "units": z0[202]["units"]}
    out = GD.judge(z0, p, r, nz, c, M.FORMAL_MODE)
    assert out["conditions"]["G-D1"] is False and out["gate_d_status"] == "PIPELINE_NOT_QUALIFIED"
    assert out["reasons"] == ["IMPLEMENTATION_FAIL"] and out["st14"] and out["d2_status"] is None
    z0, p, r, nz = _inputs(c)
    bad = dict(z0[101]["units"], satisfied=False)
    z0[101] = {"parameters": z0[101]["parameters"], "units": bad}
    assert GD.judge(z0, p, r, nz, c, M.FORMAL_MODE)["conditions"]["G-D1"] is False
    del z0[101]
    assert GD.judge(z0, p, r, nz, c, M.FORMAL_MODE)["conditions"]["G-D1"] is False      # a seed missing


def test_7_g_d4_fails(c):
    z0, p, r, nz = _inputs(c)
    out = GD.judge(z0, p, dict(r, state_sha256_equal=False), nz, c, M.FORMAL_MODE)
    assert out["conditions"]["G-D4"] is False and out["reasons"] == ["IMPLEMENTATION_FAIL"] and out["st14"]


def test_7_g_d2_d1_condition_fails(c):
    z0, p, r, nz = _inputs(c, n_sd=1.5)                     # a coarse ruler: m(D1-*) above its bound
    out = GD.judge(z0, p, r, nz, c, M.FORMAL_MODE)
    assert out["conditions"]["G-D2"] is False and out["gate_d_status"] == "PIPELINE_NOT_QUALIFIED" and out["st14"]
    assert "G-D2 m(D1-same) <= 0.2" in out["reasons"] and "IMPLEMENTATION_FAIL" not in out["reasons"]
    z0, p, r, nz = _inputs(c)
    nz["D1-diff"] = dict(nz["D1-diff"], sigma_N=0.0, m=0.0)
    out = GD.judge(z0, p, r, nz, c, M.FORMAL_MODE)
    assert "G-D2 sigma_N(D1-diff) finite and > 0" in out["reasons"] and out["st14"]


def test_7_g_d3_d1_condition_fails(c):
    z0, p, r, nz = _inputs(c, p_shift=0.8)                   # seed-average D1-diff 0.8 < 1.00
    out = GD.judge(z0, p, r, nz, c, M.FORMAL_MODE)
    assert out["conditions"]["G-D3"] is False and out["st14"]
    assert out["reasons"] == ["G-D3 P+ D1-diff seed-average >= 1"]


def test_7_d2_condition_fails_gate_d_still_passes(c):
    z0, p, r, nz = _inputs(c, p_d2=lambda i: i % 2 == 0)     # P+ answers as N: D2 = 0
    out = GD.judge(z0, p, r, nz, c, M.FORMAL_MODE)
    assert out["gate_d_status"] == "PASS" and out["d2_status"] == GD.D2_NOT_QUALIFIED and not out["st14"]
    assert not out["d2_conditions"]["G-D3 P+ D2 seed-average >= 0.05"]
    z0, p, r, nz = _inputs(c)
    nz["D2"] = dict(nz["D2"], sigma_N=0.0, m=0.0)
    out = GD.judge(z0, p, r, nz, c, M.FORMAL_MODE)
    assert out["gate_d_status"] == "PASS" and out["d2_status"] == GD.D2_NOT_QUALIFIED


def test_7_smoke_mode_is_not_tested(c):
    z0, p, r, nz = _inputs(c)
    out = GD.judge(z0, p, r, nz, c, M.smoke_mode(2))
    assert out["gate_d_status"] == "NOT_TESTED" and out["d2_status"] == "NOT_TESTED" and not out["st14"]
    with pytest.raises(ValueError):
        GD.judge(z0, p, r, nz, c, M.preflight_mode(c))


def test_unit_compare_tolerances_and_near_ties(contract):
    tol = GD.compare_tolerances(contract.gate_d)
    a = fake_eval(0)
    b = copy.deepcopy(a)
    b["qa"][0]["scores"][0] += 0.99e-4
    b["d1"][0]["nll"] += 0.99e-5
    b["d2"][0]["scores"][1] += 0.99e-4
    assert GD.unit_compare(a, b, **tol)["satisfied"]
    b["d1"][0]["nll"] += 2e-5
    assert not GD.unit_compare(a, b, **tol)["satisfied"]
    b = copy.deepcopy(a)
    b["d2"][3]["prediction"] = 2                           # gap 0.5 in both: not allowed
    assert GD.unit_compare(a, b, **tol)["prediction_differences_not_allowed"] == [["d2", 3]]
    b["d2"][3]["top2_gap"] = 0.5e-4                          # a near-tie in one evaluation: allowed
    out = GD.unit_compare(a, b, **tol)
    assert out["satisfied"] and out["prediction_differences_allowed"] == 1
    with pytest.raises(ValueError):
        GD.unit_compare(a, dict(a, d2=a["d2"][::-1]), **tol)


def test_margin_content(c):
    _, _, _, nz = _inputs(c)
    m = GD.margin_content(nz, "a" * 64, "b" * 40, c)
    assert m["formula"] == "m(M) = 2 * sigma_N(M)" and m["input_record"] == {"sha256": "a" * 64, "commit": "b" * 40}
    assert m["m"] == {k: 2 * nz[k]["sigma_N"] for k in ("D1-all", "D1-diff", "D1-same", "D2")}
