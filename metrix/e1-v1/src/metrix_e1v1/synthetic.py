"""The synthetic part of the CPU smoke test of METRIX E1-V1 (Implementation Task Order V1.0 section 7; Owner's
stage C message, items 11 and 12). Smoke mode only: every output carries SMOKE_LABEL and SYNTHETIC_NOTE; no TEST
data exists or is read anywhere (no TEST file is generated; the units below are made up here).

1. designed_run (protocol 6.4-6.8, 9.3-9.4, 6.5, 9.7): a random small model learns no fact, so the smoke run's iso
   points are NOT_REACHED. Designed exact acquisition sequences and per-unit damage values for F, L and A (3 seeds,
   10 dose points) drive the production code end to end: train.dose_point_handler (6.7: the checkpoints are decided
   in place and saved, as tiny stand-in modules, with their state_sha256), iso.iso_points (6.4), iso.freeze_content
   (6.8, V1-I17), gate_d.noise_baseline on a synthetic N (the margins), gate.gate_m on DEV and on TEST (9.3-9.4, the
   four words), gate.test_match (6.5, MATCH_FAILED), gate.final_status (9.7; NOT_TESTED in smoke mode) -- with the
   cases: a bracket, t reached exactly (w = 1), a non-monotone curve, the first dose point already >= t, a jump over
   tau_DEV, a curve that never crosses t, MATCHED and MATCH_FAILED, D2_NOT_QUALIFIED. Its inputs and outputs are one
   JSON file of the smoke repository (metrix/e1-v1/smoke/synthetic_gate_m.json), so that the data-auditor can
   recompute it.
2. test_stage (the TEST-stage records of the smoke tree): the smoke run cannot have TEST records (its TEST paths only
   refuse), so the records of steps 10-11 that DATA_MANIFEST.json reported_values names -- results/st10_record.json,
   audit/st10_test_counts.json, results/test_details/, results/test_evaluation_result.json -- are written from
   synthetic per-unit values for exactly the models the smoke's selection freeze record and run records give
   (testgate.test_models on the smoke repository: N, F at d0, S, Y and the bracket checkpoints; N's hash checked
   against the pushed N DEV record, IB-47), through the same computation as the formal step 11
   (pipeline.test_result_content). The termination drill (Owner's item 12) thus finds every reported file and field.

New module.
"""
import hashlib
import json
import random
from fractions import Fraction

import torch

from . import evaluate as E
from . import frozen as FZ
from . import gate as G
from . import gate_d as GD
from . import iso as ISO
from . import mode as M
from . import record as R
from . import stats as S
from . import testgate as TG
from . import train as T

SYNTHETIC_NOTE = ("SYNTHETIC — made-up per-unit values of the smoke test (Implementation Task Order section 7); no "
                  "TEST data exists or was read; not a result")
DEMO_REL = FZ.V1_REL + "/smoke/synthetic_gate_m.json"


def rng(purpose):
    """A generator of the synthetic values (not a protocol purpose): random.Random of the first 8 bytes of
    sha256('smoke-synthetic:<purpose>')."""
    return random.Random(int.from_bytes(hashlib.sha256(("smoke-synthetic:%s" % purpose).encode()).digest()[:8], "big"))


# ------------------------------------------------------------------------------------- 1. the designed run

F_ = Fraction
# Exact DEV acquisitions a_1..a_10 per method and seed (the dose ladder of DOSE_SPACE.json has 10 points). The cases
# each one exercises are in DESIGN_CASES.
DESIGN = {
    "F": {101: [F_(30, 100), F_(50, 100), F_(65, 100), F_(72, 100), F_(78, 100), F_(84, 100), F_(92, 100), F_(95, 100),
                F_(97, 100), F_(98, 100)],
          202: [F_(28, 100), F_(48, 100), F_(66, 100), F_(70, 100), F_(77, 100), F_(83, 100), F_(91, 100), F_(94, 100),
                F_(96, 100), F_(97, 100)],
          303: [F_(31, 100), F_(62, 100), F_(71, 100), F_(69, 100), F_(76, 100), F_(82, 100), F_(90, 100), F_(93, 100),
                F_(95, 100), F_(96, 100)]},
    "L": {101: [F_(40, 100), F_(62, 100), F_(71, 100), F_(76, 100), F_(79, 100), F_(85, 100), F_(89, 100), F_(93, 100),
                F_(95, 100), F_(96, 100)],
          202: [F_(42, 100), F_(63, 100), F_(69, 100), F_(75, 100), F_(81, 100), F_(86, 100), F_(88, 100), F_(92, 100),
                F_(94, 100), F_(95, 100)],
          303: [F_(41, 100), F_(61, 100), F_(70, 100), F_(77, 100), F_(80, 100), F_(84, 100), F_(87, 100), F_(91, 100),
                F_(93, 100), F_(94, 100)]},
    "A": {101: [F_(66, 100), F_(69, 100), F_(73, 100), F_(76, 100), F_(79, 100), F_(82, 100), F_(84, 100), F_(85, 100),
                F_(86, 100), F_(87, 100)],
          202: [F_(71, 100), F_(72, 100), F_(74, 100), F_(77, 100), F_(78, 100), F_(81, 100), F_(83, 100), F_(84, 100),
                F_(85, 100), F_(86, 100)],
          303: [F_(64, 100), F_(68, 100), F_(72, 100), F_(75, 100), F_(77, 100), F_(85, 100), F_(86, 100), F_(97, 100),
                F_(98, 100), F_(99, 100)]},
}
DESIGN_CASES = {
    "F-seed202 t=0.70": "a_4 = t exactly (w = 1)",
    "F-seed303 t=0.70": "non-monotone (0.71 then 0.69): the first crossing j = 3 is used; t=0.90 reached exactly",
    "A-seed202 t=0.70": "the first dose point is already >= t: NOT_REACHED, so A is NOT_REACHED at 0.70",
    "A-seed101 t=0.90": "never crosses t: NOT_REACHED",
    "A-seed303 t=0.90": "0.86 -> 0.97 (a_hi - t = 0.07 <= tau) is bracketed, but A is NOT_REACHED at 0.90 by seed 101",
    "L t=0.90 TEST": "L's TEST acquisition 0.08 above its DEV one at the 0.90 brackets: MATCH_FAILED",
}
# TEST acquisition of a checkpoint = its DEV acquisition + this shift (exact; per method; L at the dose points of its
# 0.90 brackets gets L_TEST_SHIFT_HIGH).
TEST_SHIFT = {"F": F_(0), "L": F_(2, 100), "A": F_(-1, 100)}
L_TEST_SHIFT_HIGH = F_(8, 100)
N_WINDOWS_PER_DOMAIN, N_ITEMS = 12, 24


class _Stand(torch.nn.Module):
    """A tiny stand-in model whose checkpoint train.save_checkpoint writes (full: one float32 tensor; L: tensors named
    lora_A and lora_B), so that the production saving path of 6.7 runs without a language model."""

    def __init__(self, method, seed, j):
        super().__init__()
        x = torch.tensor([float(seed), float(j)], dtype=torch.float32)
        if method == "L":
            self.lora_A = torch.nn.Parameter(x.clone())
            self.lora_B = torch.nn.Parameter(x.clone() + 1)
        else:
            self.w = torch.nn.Parameter(x)


def _n_units(contract):
    """The synthetic N: D1 windows (NLL) per domain and D2 items (correctness), in the manifest's domain order."""
    r = rng("designed:N")
    d1 = [{"domain": d, "doc_id": "synthetic-%s-%d" % (d, i), "n_w": 256, "nll": 2.5 + r.gauss(0.0, 0.4)}
          for d in contract.evaluation.d1_domains for i in range(N_WINDOWS_PER_DOMAIN)]
    d2 = []
    for i in range(N_ITEMS):
        c = 1 if r.random() < 0.6 else 0
        d2.append({"item": i, "correct": bool(c)})
    return {"d1": d1, "d2": d2}


def _damage_levels(contract, m):
    """Per-domain damage shift of L and A relative to F and the noise SD, as multiples of the margins m (computed
    first from the synthetic N): L inferior on D1-diff (+3 m), inconclusive on D1-same (noise 2 m); A superior on
    D1-diff (-3 m), non-inferior on D1-same (+0.3 m, noise 0.1 m)."""
    diff, same = m["D1-diff"], m["D1-same"]
    out = {"F": {}, "L": {}, "A": {}}
    for d in contract.evaluation.d1_domains:
        s = d in contract.evaluation.d1_same
        out["F"][d] = (0.0, 0.1 * (same if s else diff))
        out["L"][d] = (0.0, 2.0 * same) if s else (3.0 * diff, 0.1 * diff)
        out["A"][d] = (0.3 * same, 0.1 * same) if s else (-3.0 * diff, 0.1 * diff)
    return out


def _units(contract, n, levels, split):
    """{method: {seed: {dose index: {"d": [...], "e": [...]}}}}: d(w) = 0.5 + 0.02 j + shift(method, domain) +
    noise; e(i) = c_N(i) - c_X(i) with F missing every 4th item N answers, L as F, A missing none."""
    out = {}
    for x in ("F", "L", "A"):
        out[x] = {}
        for s in contract.training_seeds:
            out[x][s] = {}
            for j in range(1, len(contract.dose.passes) + 1):
                r = rng("designed:%s:%s:%d:%d" % (split, x, s, j))
                d = [0.5 + 0.02 * j + levels[x][w["domain"]][0] + r.gauss(0.0, levels[x][w["domain"]][1])
                     for w in n["d1"]]
                cn = [1 if it["correct"] else 0 for it in n["d2"]]
                cx = [c if (x == "A" or i % 4) else 0 for i, c in enumerate(cn)]
                out[x][s][j] = {"d": d, "e": [a - b for a, b in zip(cn, cx)]}
    return out


def designed_run(contract, ckpt_dir, mode):
    """Part 1 of the module docstring. Returns the JSON-ready content (inputs and outputs)."""
    if not mode.smoke:
        raise ValueError("the designed run is part of the smoke test only")
    n = _n_units(contract)
    n_ev = {"d1": n["d1"], "d2": n["d2"]}
    noise = GD.noise_baseline(n_ev, contract)
    margins = {k: v["m"] for k, v in noise.items()}
    # 6.7 in place through the production handler: each dose point's acquisition is the designed one
    hashes, saves = {}, {}
    for x, by_seed in DESIGN.items():
        for s, acqs in by_seed.items():
            spec = T.RunSpec(x, s)
            handler = T.dose_point_handler(spec, contract, lambda model: None, lambda ev, a=iter(acqs): next(a),
                                           ckpt_dir, base_state_sha256="0" * 64 if x == "L" else None)
            hashes[(x, s)], saves["%s-seed%d" % (x, s)] = {}, []
            for j, k in enumerate(contract.dose.passes, 1):
                out = handler({"model": _Stand(x, s, j), "pass": k, "dose_index": j})
                if out["checkpoint"] is not None:
                    hashes[(x, s)][j] = out["checkpoint"]["state_sha256"]
                    saves["%s-seed%d" % (x, s)].append({"dose_index": j, "pass": k, "reasons": out["save_reasons"],
                                                        "state_sha256": out["checkpoint"]["state_sha256"]})
    points = ISO.iso_points(DESIGN, contract.dose)
    freeze = ISO.freeze_content(points, contract.dose, hashes, lambda m, s: "%s-seed%d" % (m, s))
    levels = _damage_levels(contract, margins)
    doms = [w["domain"] for w in n["d1"]]
    dev_units = _units(contract, n, levels, "DEV")
    test_units = _units(contract, n, levels, "TEST")
    dev = G.gate_m("DEV", points, dev_units, doms, contract, margins, GD.D2_QUALIFIED, mode=mode)
    test_acc = {}
    for x, by_seed in DESIGN.items():
        test_acc[x] = {}
        for s, acqs in by_seed.items():
            b90 = points[x]["0.90"]["seeds"][s]
            high = {b90["lo"], b90["hi"]} if x == "L" and b90["status"] == ISO.BRACKETED else set()
            test_acc[x][s] = {j: a + (L_TEST_SHIFT_HIGH if j in high else TEST_SHIFT[x]) for j, a in enumerate(acqs, 1)}
    match = G.test_match(points, test_acc, contract)
    test = G.gate_m("TEST", points, test_units, doms, contract, margins, GD.D2_QUALIFIED, match=match, mode=mode)
    test_d2nq = G.gate_m("TEST", points, test_units, doms, contract, margins, GD.D2_NOT_QUALIFIED, match=match,
                         mode=mode)
    final = G.final_status("NOT_TESTED", "NOT_TESTED", "NOT_TESTED", test["comparisons"], contract, mode)
    words = {}
    for res in (dev, test, test_d2nq):
        for k, v in res["comparisons"].items():
            if v.get("word"):
                key = v["word"]
            elif v["status"] in (ISO.NOT_REACHED, ISO.MATCH_FAILED):
                key = v["status"]
            else:
                key = "no word: %s" % v.get("no_word_reason")
            words.setdefault(key, []).append(k + (" (D2_NOT_QUALIFIED run)" if res is test_d2nq else ""))
    return {"label": M.SMOKE_LABEL, "synthetic": SYNTHETIC_NOTE, "cases": DESIGN_CASES,
            "inputs": {"acquisitions": {x: {str(s): [str(a) for a in v] for s, v in by.items()}
                                        for x, by in DESIGN.items()},
                       "test_acquisitions": {x: {str(s): {str(j): str(a) for j, a in v.items()} for s, v in by.items()}
                                             for x, by in test_acc.items()},
                       "n_units": n, "dev_units": dev_units, "test_units": test_units, "domains_of": doms},
            "outputs": {"noise_baseline": noise, "margins": margins, "saved_checkpoints": saves,
                        "iso": freeze["iso"], "test_checkpoints": freeze["test_checkpoints"],
                        "dev_comparisons": dev, "test_match": {"%s:%s" % k: v for k, v in match.items()},
                        "test_comparisons": test, "test_comparisons_d2_not_qualified": test_d2nq,
                        "final": final, "words": words}}


# ------------------------------------------------------------------------------------- 2. the TEST stage

def _test_questions(fz, facts, n_per_fact):
    tpl = {}
    for t in fz.templates:
        if t["kind"] == "TEST":
            tpl.setdefault(t["relation"], []).append(t["template_id"])
    out = []
    for f in facts:
        ids = tpl[f["relation"]]
        if len(ids) != n_per_fact:
            raise ValueError("%s: %d TEST templates" % (f["relation"], len(ids)))
        out += [{"fact_id": f["fact_id"], "template_id": i} for i in ids]
    return out


def _judged(scores, ai):
    return dict({"scores": scores, "answer_index": ai, "K": 1}, **E.judge(scores, ai))


def synthetic_evaluation(name, parts, facts, candidates, questions, windows, items, cev):
    """A made-up TEST evaluation of model `name` with the rows evaluate.evaluate_model returns for `parts` (no
    model, no TEST data): scores, judgements, EM flags, window NLL, letter scores."""
    r = rng("test-stage:%s" % name)
    answer = {f["fact_id"]: f["answer"] for f in facts}
    ev = {"split": "test", "parts": list(parts)}
    if "qa" in parts:
        ev["qa"] = []
        for q in questions:
            ai = candidates[q["fact_id"]].index(answer[q["fact_id"]])
            sc = [r.gauss(-3.0, 1.0) for _ in range(4)]
            ev["qa"].append(dict({"fact_id": q["fact_id"], "template_id": q["template_id"]}, **_judged(sc, ai)))
    if "em" in parts:
        ev["em"] = [{"fact_id": q["fact_id"], "template_id": q["template_id"], "em": r.random() < 0.4}
                    for q in questions]
    if "cb" in parts:
        ev["cb"] = []
        for f in facts:
            if f["exposure"] == "learned":
                ai = candidates[f["fact_id"]].index(f["answer"])
                sc = [r.gauss(-3.0, 1.0) for _ in range(4)]
                ev["cb"].append(dict({"fact_id": f["fact_id"], "template_id": "synthetic"}, **_judged(sc, ai)))
    if "d1" in parts:
        ev["d1"] = [{"domain": w["domain"], "doc_id": w["doc_id"], "n_w": w["n_w"], "nll": 2.5 + r.gauss(0.0, 0.3)}
                    for w in windows]
    if "d2" in parts:
        ev["d2"] = []
        for it in items:
            sc = [r.gauss(-1.5, 0.5) for _ in cev.d2_letters]
            ev["d2"].append(dict({"item": it["item"]}, **_judged(sc, it["answer_index"])))
    return ev


def test_stage(run, P):
    """Part 2 of the module docstring, on the smoke Run `run` after its step 9 (P is the pipeline module). Writes the
    records into the smoke repository and commits them; returns their paths."""
    from .test_data import test_per_fact
    if not run.mode.smoke:
        raise ValueError("the synthetic TEST stage is part of the smoke test only")
    fz, contract, root = run.fz, run.contract, run.out_root
    tip = TG.check_checkout(fz, root)
    freeze, _ = R.pushed_record(root, TG.SELECTION_REL, "selection_freeze", fz.record.commit, tip, "smoke")
    models = TG.test_models(fz, contract, root, tip, freeze, run.n_sha, mode_name="smoke")
    facts, cands = run.facts, run.eval_rows["candidates.json"]
    questions = _test_questions(fz, facts, test_per_fact(fz))
    rw = rng("test-stage:units")
    per_domain = {d: sum(1 for w in run.n_ev["d1"] if w["domain"] == d) for d in contract.evaluation.d1_domains}
    windows = [{"domain": d, "doc_id": "synthetic-%s-%d" % (d, i), "n_w": 256}
               for d in contract.evaluation.d1_domains for i in range(per_domain[d])]
    items = [{"item": i, "answer_index": rw.randrange(4)} for i in range(len(run.n_ev["d2"]))]
    evals = {name: synthetic_evaluation(name, m["parts"], facts, cands, questions, windows, items, contract.evaluation)
             for name, m in models.items()}
    unit_bytes = {"test_qa.jsonl": FZ.jsonl_bytes(questions), "general_test.jsonl": FZ.jsonl_bytes(windows),
                  "d2_test.jsonl": FZ.jsonl_bytes([{"item": it["item"]} for it in items])}
    files = {n: FZ.sha256_hex(b) for n, b in unit_bytes.items()}
    zero = {"L3a": 0, "L3b": 0, "L4": 0, "L5": 0, "L6": {"D1": 0, "D2": 0}, "L8": {"D1": 0, "D2": 0}}
    paths = [run.write("st10_record.json", "st10", {"counts": zero, "files": files,
                                                    "exclusions": {"D1": {}, "D2": {}}, "synthetic": SYNTHETIC_NOTE,
                                                    "synthetic_units": "sha256 of the synthetic unit lists, not of "
                                                                       "TEST files"})]
    aud = TG.auditor_counts_record(fz, files["general_test.jsonl"], files["d2_test.jsonl"], zero["L6"], zero["L8"])
    aud_path = root / TG.AUDITOR_COUNTS_REL
    aud_path.parent.mkdir(parents=True, exist_ok=True)
    aud_path.write_text(json.dumps(dict(aud, label=M.SMOKE_LABEL, synthetic="written by the smoke test in place of "
                                        "the data-auditor; " + SYNTHETIC_NOTE), indent=1, sort_keys=True) + "\n",
                        encoding="utf-8")
    paths.append(aud_path)
    units = {}
    for name, ev in evals.items():
        p = P.write_test_detail(run, name, ev, synthetic=SYNTHETIC_NOTE)
        units[name] = {"file": run.rel(p), "sha256": FZ.file_sha256(p), "parts": models[name]["parts"]}
        paths.append(p)
    gd, _ = R.pushed_record(root, TG.GATE_D_REL, "gate_d", fz.record.commit, tip, "smoke")
    g0, _ = R.pushed_record(root, TG.GATE0_REL, "gate0", fz.record.commit, tip, "smoke")
    mg, _ = R.pushed_record(root, P.MARGIN_REL, "margin", fz.record.commit, tip, "smoke")
    content = P.test_result_content(contract, facts, evals, freeze, g0["gate0"]["gate0_status"], gd["gate_d"],
                                    mg["margin"]["m"], run.mode)
    paths.append(run.write("test_evaluation_result.json", "test_evaluation_result",
                           dict(content, units=units, models=models, synthetic=SYNTHETIC_NOTE)))
    run.commit(paths, "synthetic TEST-stage records (no TEST data; Task Order section 7)", "the synthetic TEST stage")
    return paths

