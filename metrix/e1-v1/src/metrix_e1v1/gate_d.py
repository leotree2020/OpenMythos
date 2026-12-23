"""Gate D (the damage measurement qualifies) and the non-inferiority margin of METRIX E1-V1.

Protocol v1 section 7.5 (G-D1 negative control Z0: every reloaded parameter tensor torch.equal to N's, -0.0 equal to
+0.0, state_sha256 equality reported only, per-unit DEV differences to N within the tolerances, predictions identical
except near-ties; G-D2 noise baseline sigma_N for D1-all, D1-diff, D1-same, D2 finite and > 0 and the margin upper
bounds; G-D3 positive control P+; G-D4 reproducibility of P+ seed 101 after save / reload; G-D5 report only; "Gate D
通过" = G-D1 and G-D4 hold and the D1 conditions of G-D2 and G-D3 hold; a failed D2 condition makes D2
D2_NOT_QUALIFIED without failing Gate D; Gate D failing -> ST14, PIPELINE_NOT_QUALIFIED, IMPLEMENTATION_FAIL as the
reason for G-D1 / G-D4, the failed condition codes otherwise), section 7.6 (m(M) = 2 sigma_N(M); MARGIN_RECORD),
section 8 (bootstraps and purposes 'P+-N:DEV:<metric>:-:<seed or avg>', 'N:DEV:<metric>:level'). Thresholds and
tolerances come from contract.GateD. Smoke mode computes everything and fixes every status to NOT_TESTED
(Implementation Task Order section 7). The stop itself (ST14) is raised by stops.st14.

unit_compare() is also the comparison of G0.8 (gate.py): the tolerances of G-D1 / G-D4 are those of Pilot G0.8.

New module.
"""
import math

import torch

from . import stats as S
from .errors import STATUSES
from .mode import SMOKE_GATE_NOTE, SMOKE_LABEL

D2_NOT_QUALIFIED = "D2_NOT_QUALIFIED"
D2_QUALIFIED = "QUALIFIED"
CONDITIONS = ("G-D1", "G-D2", "G-D3", "G-D4")


# ------------------------------------------------------------------------------------------ per-unit comparison

def unit_compare(ev1, ev2, score_tol, top2_tol, nll_tol, d2_tol):
    """Two DEV evaluations (evaluate.evaluate_model outputs) unit by unit: candidate scores (qa, cb) within score_tol,
    D1 window NLL within nll_tol, D2 letter scores within d2_tol; predictions (qa, cb, d2) identical except for units
    whose top-2 gap is <= top2_tol in either evaluation (Pilot G0.8). Parts missing from both are skipped; a part in
    only one evaluation is an error."""
    out = {"max_score_diff": 0.0, "max_nll_diff": 0.0, "max_d2_diff": 0.0, "units": 0,
           "prediction_differences_allowed": 0, "prediction_differences_not_allowed": []}
    for part, key, tol_key in (("qa", ("fact_id", "template_id"), "max_score_diff"),
                               ("cb", ("fact_id", "template_id"), "max_score_diff"),
                               ("d2", ("item",), "max_d2_diff")):
        if (part in ev1) != (part in ev2):
            raise ValueError("part %s is in only one of the two evaluations" % part)
        if part not in ev1:
            continue
        a, b = ev1[part], ev2[part]
        if [tuple(r[k] for k in key) for r in a] != [tuple(r[k] for k in key) for r in b]:
            raise ValueError("the two evaluations do not cover the same %s units in the same order" % part)
        for x, y in zip(a, b):
            out["units"] += 1
            out[tol_key] = max(out[tol_key], max(abs(p - q) for p, q in zip(x["scores"], y["scores"])))
            if x["prediction"] != y["prediction"]:
                if x["top2_gap"] <= top2_tol or y["top2_gap"] <= top2_tol:
                    out["prediction_differences_allowed"] += 1
                else:
                    out["prediction_differences_not_allowed"].append([part] + [x[k] for k in key])
    if ("d1" in ev1) != ("d1" in ev2):
        raise ValueError("part d1 is in only one of the two evaluations")
    if "d1" in ev1:
        na, nb = ev1["d1"], ev2["d1"]
        if [(r["domain"], r["doc_id"]) for r in na] != [(r["domain"], r["doc_id"]) for r in nb]:
            raise ValueError("the two evaluations do not cover the same windows")
        out["units"] += len(na)
        out["max_nll_diff"] = max([abs(x["nll"] - y["nll"]) for x, y in zip(na, nb)] + [0.0])
    out["satisfied"] = (out["max_score_diff"] <= score_tol and out["max_nll_diff"] <= nll_tol
                        and out["max_d2_diff"] <= d2_tol and not out["prediction_differences_not_allowed"])
    return out


def compare_tolerances(gd):
    return dict(score_tol=gd.score_tol, top2_tol=gd.top2_tol, nll_tol=gd.nll_tol, d2_tol=gd.d2_tol)


def parameter_equality(model_a, model_b):
    """G-D1: every tensor of the state dict of `model_a` numerically equal to the one of `model_b` (torch.equal:
    elementwise ==, so -0.0 equals +0.0); the names, dtypes and shapes must agree. Returns {tensors, unequal (names),
    all_equal}."""
    sa, sb = model_a.state_dict(), model_b.state_dict()
    if sorted(sa) != sorted(sb):
        raise ValueError("the two models have different state-dict keys")
    unequal = []
    for n in sorted(sa):
        x, y = sa[n].detach().cpu(), sb[n].detach().cpu()
        if x.dtype != y.dtype or x.shape != y.shape or not torch.equal(x, y):
            unequal.append(n)
    return {"tensors": len(sa), "unequal": unequal, "all_equal": not unequal}


# -------------------------------------------------------------------------------------------- damage of a model

def per_unit_damage(ev_model, ev_n):
    """(d(w) per D1 window, e(i) per D2 item) of a model relative to N (stats.window_damage, stats.item_damage)."""
    return S.window_damage(ev_model["d1"], ev_n["d1"]), S.item_damage(ev_model["d2"], ev_n["d2"])


def control_damage(evals, ev_n, name, contract, ci=None):
    """Damage of a control relative to N on DEV (P+ in G-D3; also Z0): per seed and seed-average (per-unit mean over
    the seeds), bootstrap with purpose '<name>-N:DEV:<metric>:-:<seed or avg>' and the 95% CI; seed spread. `evals`:
    {seed: DEV evaluation}."""
    ev, st, gd = contract.evaluation, contract.statistics, contract.gate_d
    ci = ci or st.ci95
    domains_of = [r["domain"] for r in ev_n["d1"]]
    d, e = {}, {}
    for s, x in evals.items():
        d[s], e[s] = per_unit_damage(x, ev_n)
    seeds = list(evals)
    d["avg"] = [sum(v) / len(seeds) for v in zip(*(d[s] for s in seeds))]
    e["avg"] = [sum(v) / len(seeds) for v in zip(*(e[s] for s in seeds))]
    out = {"metrics": {}, "per_unit": {str(s): {"d": d[s], "e": e[s]} for s in seeds}}
    for m in gd.damage_metrics:
        res = {}
        for s in seeds + ["avg"]:
            res[str(s)] = S.damage_bootstrap(m, e[s] if m == "D2" else d[s], domains_of, ev, st,
                                             S.damage_purpose(name, "N", "DEV", m, None, s), ci)
        res["seed_spread"] = S.seed_spread([res[str(s)]["point"] for s in seeds])
        out["metrics"][m] = res
    return out


def noise_baseline(ev_n, contract):
    """G-D2: sigma_N(M) and N's level for M in D1-all, D1-diff, D1-same, D2 (stats.sigma_n) and m(M) = 2 sigma_N(M)
    (section 7.6)."""
    ev, st, gd = contract.evaluation, contract.statistics, contract.gate_d
    nll = S.window_nll(ev_n["d1"])
    domains_of = [r["domain"] for r in ev_n["d1"]]
    c = S.item_correct(ev_n["d2"])
    out = {}
    for m in gd.damage_metrics:
        sigma, level = S.sigma_n(m, c if m == "D2" else nll, domains_of, ev, st)
        out[m] = {"sigma_N": sigma, "level": level, "purpose": S.level_purpose(m), "replicates": st.n_boot,
                  "m": gd.margin_multiplier * sigma}
    return out


# ------------------------------------------------------------------------------------------------------- judge

def _finite_pos(x):
    return isinstance(x, float) and math.isfinite(x) and x > 0


def judge(z0, p_plus, repro, noise, contract, mode):
    """Apply section 7.5. `z0`: {seed: {"parameters": parameter_equality(...), "units": unit_compare(Z0, N)}};
    `p_plus`: control_damage(P+); `repro`: {"state_sha256_equal": bool, "units": unit_compare(before, after)};
    `noise`: noise_baseline(). Returns {conditions, d1_conditions, d2_conditions, gate_d_status, d2_status, reasons,
    st14, note}."""
    if mode.preflight:
        raise ValueError("preflight mode is timing only; Gate D is not judged")
    gd, seeds = contract.gate_d, contract.methods["Z0"].seeds
    g1 = set(z0) == set(seeds) and all(z["parameters"]["all_equal"] and z["units"]["satisfied"] for z in z0.values())
    g4 = bool(repro["state_sha256_equal"]) and repro["units"]["satisfied"]
    d1c = {}
    for m in gd.d1_metrics:
        d1c["G-D2 sigma_N(%s) finite and > 0" % m] = _finite_pos(noise[m]["sigma_N"])
        d1c["G-D2 m(%s) <= %g" % (m, gd.m_bounds[m])] = _finite_pos(noise[m]["sigma_N"]) and noise[m]["m"] <= gd.m_bounds[m]
    pd = p_plus["metrics"]["D1-diff"]
    avg_min, lo_gt, per_min = gd.p_d1diff
    d1c["G-D3 P+ D1-diff seed-average >= %g" % avg_min] = pd["avg"]["point"] >= avg_min
    d1c["G-D3 P+ D1-diff CI95 lower > %g" % lo_gt] = pd["avg"]["ci_low"] > lo_gt
    d1c["G-D3 P+ D1-diff every seed >= %g" % per_min] = all(pd[str(s)]["point"] >= per_min
                                                            for s in contract.methods["P+"].seeds)
    p2 = p_plus["metrics"]["D2"]
    a2, l2, s2 = gd.p_d2
    d2c = {"G-D2 sigma_N(D2) finite and > 0": _finite_pos(noise["D2"]["sigma_N"]),
           "G-D3 P+ D2 seed-average >= %g" % a2: p2["avg"]["point"] >= a2,
           "G-D3 P+ D2 CI95 lower > %g" % l2: p2["avg"]["ci_low"] > l2,
           "G-D3 P+ D2 every seed > %g" % s2: all(p2[str(s)]["point"] > s2 for s in contract.methods["P+"].seeds)}
    conds = {"G-D1": g1, "G-D4": g4,
             "G-D2": all(v for k, v in d1c.items() if k.startswith("G-D2")),
             "G-D3": all(v for k, v in d1c.items() if k.startswith("G-D3"))}
    passed = all(conds.values())
    d2_ok = all(d2c.values())
    reasons = []
    if not (g1 and g4):
        reasons.append("IMPLEMENTATION_FAIL")
    reasons += sorted(k for k, v in d1c.items() if not v)
    if mode.smoke:
        return {"conditions": conds, "d1_conditions": d1c, "d2_conditions": d2c, "gate_d_status": _word("NOT_TESTED"),
                "d2_status": "NOT_TESTED", "reasons": [], "st14": False, "note": SMOKE_GATE_NOTE, "label": SMOKE_LABEL}
    return {"conditions": conds, "d1_conditions": d1c, "d2_conditions": d2c,
            "gate_d_status": _word("PASS" if passed else "PIPELINE_NOT_QUALIFIED"),
            "d2_status": (D2_QUALIFIED if d2_ok else D2_NOT_QUALIFIED) if passed else None,
            "reasons": reasons, "st14": not passed, "note": None}


def _word(w):
    if w not in STATUSES:
        raise ValueError("%r is not a protocol section 9.6 status" % (w,))
    return w


def g_d5_pairs(p_plus, contract):
    """G-D5 (report only): P+ (D1-diff, D2) per seed."""
    m = p_plus["metrics"]
    return {str(s): {"D1-diff": m["D1-diff"][str(s)]["point"], "D2": m["D2"][str(s)]["point"]}
            for s in contract.methods["P+"].seeds}


# ------------------------------------------------------------------------------------------------- margin (7.6)

def margin_content(noise, gate_d_record_sha256, gate_d_record_commit, contract):
    """The margin part of results/margin_record.json (MARGIN_RECORD, protocol 7.6): the formula, the sigma_N inputs,
    the sha256 and commit of the Gate D record they were read from, m(M) for the four metrics."""
    gd = contract.gate_d
    return {"formula": "m(M) = %g * sigma_N(M)" % gd.margin_multiplier, "multiplier": gd.margin_multiplier,
            "sigma_N": {m: noise[m]["sigma_N"] for m in gd.damage_metrics},
            "input_record": {"sha256": gate_d_record_sha256, "commit": gate_d_record_commit},
            "m": {m: gd.margin_multiplier * noise[m]["sigma_N"] for m in gd.damage_metrics}}
