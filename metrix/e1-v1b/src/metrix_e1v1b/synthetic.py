"""The synthetic part of the CPU smoke test of METRIX E1-V1B (Implementation Task Order V1.0 (E1-V1B) section 2: the
smoke test runs segments 1-7 and the TEST stage). Smoke mode only: every output carries SMOKE_LABEL and SYNTHETIC_NOTE
or SMOKE_ACQ_NOTE; no TEST data exists or is read anywhere (no TEST file is generated; the units below are made up
here).

1. smoke_acquisition (interpretation V1B-I6): a random small model learns no fact, so its measured a_q stays near 0
   and the smoke run would end every method at t = 0.80 (NEVER), never reaching segments 5-7 with a TEST list. In the
   smoke test the learning-quantity check still runs on the model (its value is kept as a_q_measured), and the a_q the
   schedule and every decision read is the designed value a(q) = min(480, 6 q + c) / 480 (c = 0 for F, 3 for A, 6 for
   L): with the two-stage schedule of 6.3 the first coarse check with a_q >= 0.50 is at step 45 (F: 270/480), the fine
   checks follow every 3 steps, every seed REACHES 0.70 and 0.80 without OVERSHOOT and stops at the first check with
   a_q >= 0.80, so the L selection keeps both candidates (3e-4 selected) and every method is comparable at both t.
   Refused outside smoke mode (pipeline.Run.acquisition_check). The scenario tests drive the other cases (NEVER,
   OVERSHOOT, EXCLUDED, ST21, ST22).
2. test_stage (the TEST-stage records of the smoke tree): the smoke run cannot have TEST records (its TEST paths only
   refuse), so the records of steps 10-11 that TARGET_SPACE.json reported_values names -- results/st10_record.json,
   audit/st10_test_counts.json, results/test_details/, results/test_evaluation_result.json -- are written from
   synthetic per-unit values for exactly the models the smoke's selection freeze record and run records give
   (testgate.test_models on the smoke repository: N, F@d0, S, Y and the s_t checkpoints of the TEST list; N's hash
   checked against the pushed N DEV record, IB-47), through the same computation as the formal step 11
   (pipeline.test_result_content: T1-T3, 6.5, 9.3-9.4, D2c, 9.7). The ST10 record also holds made-up TEST memory
   pre-check values (test_load_precheck, V1B-I19) in the layout of test_data.test_load_values: per part the batch size
   of evaluate.part_batch_sizes and made-up largest-batch loads of DEV and TEST (TEST <= DEV, so "over" is False).
   The termination drill thus finds every reported file and field.

Copied from metrix/e1-v1/src/metrix_e1v1/synthetic.py (commit a8de7a43; SUBMISSION_NOTE.md) and rewritten: v1's
designed run of the dose brackets (designed_run, synthetic_gate_m.json) is replaced by smoke_acquisition; test_stage
reads the v1b models.
"""
import hashlib
import json
import random
from fractions import Fraction

from . import evaluate as E
from . import frozen as FZ
from . import mode as M
from . import record as R
from . import testgate as TG

SYNTHETIC_NOTE = ("SYNTHETIC — made-up per-unit values of the smoke test (Implementation Task Order section 2); no "
                  "TEST data exists or was read; not a result")
SMOKE_ACQ_NOTE = ("SMOKE — designed check value a(q) = min(480, 6 q + c) / 480 (synthetic.smoke_acquisition, "
                  "interpretation V1B-I6); the measured value is a_q_measured; not a result")
SMOKE_ACQ_OFFSET = {"F": 0, "A": 3, "L": 6}
SMOKE_ACQ_DENOMINATOR = 480


def rng(purpose):
    """A generator of the synthetic values (not a protocol purpose): random.Random of the first 8 bytes of
    sha256('smoke-synthetic:<purpose>')."""
    return random.Random(int.from_bytes(hashlib.sha256(("smoke-synthetic:%s" % purpose).encode()).digest()[:8], "big"))


def smoke_acquisition(spec, q):
    """Part 1 of the module docstring: the designed a_q of a run of method code spec.code at check step q (exact)."""
    n = SMOKE_ACQ_DENOMINATOR
    return Fraction(min(n, 6 * q + SMOKE_ACQ_OFFSET[spec.code]), n)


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


def synthetic_test_load():
    """Made-up TEST memory pre-check values for the smoke's ST10 record (module docstring, part 2; V1B-I19), in the
    layout of test_data.test_load_values: {"parts": {part: {"batch_size", "dev", "test", "over"}}, "ratio", "note"}."""
    r = rng("test-stage:load")
    bs = E.part_batch_sizes(E.BATCH_SIZE)
    parts = {}
    for part in E.TEST_LOAD_PARTS:
        dev = r.randrange(1000, 5000)
        test = r.randrange(dev // 2, dev + 1)
        parts[part] = {"batch_size": bs[part], "dev": dev, "test": test, "over": test > E.TEST_LOAD_RATIO * dev}
    return {"parts": parts, "ratio": str(E.TEST_LOAD_RATIO), "synthetic": SYNTHETIC_NOTE,
            "note": "made-up values in the layout of test_data.test_load_values (no TEST data)"}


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
                                                                       "TEST files",
                                                    "test_load_precheck": synthetic_test_load()})]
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

