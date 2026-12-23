"""The synthetic part of the CPU smoke test of METRIX E2 (the E2 message, part C5: the smoke runs segment T, segments
1-8, the TEST refusal paths and a synthetic TEST evaluation). Smoke mode only: every output carries SMOKE_LABEL and
SYNTHETIC_NOTE or DESIGNED_NOTE; no TEST data exists or is read anywhere (no TEST file is generated; the units below
are made up here).

1. Designed (interpretation E2-I1; for E2B E2B-I1): a random small model learns no fact, so its measured Acq1 and
   Acq2 stay near chance and every smoke stage would end NEVER. In the smoke test every check still runs on the model
   (the values of the batches it scores are kept as acq1_measured and acq2_measured), and the values every decision
   reads are designed exact values n / 240 for the scored batches, n = the numerator of the trajectory of the stage at
   its step q (DEFAULT, E2's; clamped to 0..240). Under the E2B schedule (coarse checks at 6, 12, ...; per-step checks
   after a coarse check with a >= T, T = 96 / 240 in stage 1 and 48 / 240 in stages 2 and 3; s* = the first per-step
   check with a >= 192 / 240):
     F-stage1        Acq1 4q + 64    Acq2 40           coarse 6: 88, 12: 112 (switch), s* 32 (192)
     A-stage1        Acq1 4q + 70    Acq2 40           coarse 6: 94, 12: 118 (switch), s* 31 (194)
     F-seq.stage2    Acq2 40 + 8q    Acq1 196 - 3q     a_0 40; coarse 6: 88 (switch), s* 19 (192; Acq1 139)
     F-rep4.stage2   Acq2 40 + 6q    Acq1 196 - q      coarse 6: 76 (switch), s* 26 (196)
     F-rep1.stage2   Acq2 40 + 7q    Acq1 196 - 2q     coarse 6: 82 (switch), s* 22 (194)
     F-cons.stage3   Acq1 133 + 5q   Acq2 208 - 2q     a_0 = F-seq's end Acq1 139 >= 48: per-step from step 1, s* 12
     A-seq.stage2    Acq2 40 + 8q    Acq1 202 - 3q     coarse 6: 88 (switch), s* 19 (192)
   so that every stage REACHES 0.80 at a per-step check, the mean forgetting 53/240 is above ST25's 1/10, every arm
   is comparable and segments 1-8 and the TEST stage are reached. The start value a_0 of a stage 1 in the smoke is the
   designed value at q = 0 (64, 70; N's measured Acq1 is recorded beside it); a_0 of stages 2 and 3 is read from the
   designed end-point check values as protocol 6.2 states. Z and the GPU trial decide nothing (fixed checks) and are
   never designed: Z's condition (ii) compares the measured candidate scores. The scenario tests override single
   trajectories per (stage, seed) (NEVER, COARSE_JUMP, a_0 >= T, a_0 >= 0.80, NO_FORGETTING). Refused outside smoke
   mode (pipeline.Run.acquisition_check).
2. test_stage (the TEST-stage records of the smoke tree): the smoke run cannot have TEST records (its TEST paths only
   refuse), so the records of steps 10-11 that ARM_SPACE.json reported_values names -- results/st10_record.json,
   audit/st10_test_counts.json, results/test_details/, results/test_evaluation_result.json -- are written from
   synthetic per-unit values for exactly the models the smoke's selection freeze record and run records give
   (testgate.test_models on the smoke repository: N, RAG and the TEST list's checkpoints; N's hash checked against the
   pushed N DEV record, IB-47), after the check that the smoke's selection freeze record and run records hold every
   field the evaluation reads after the TEST marker (testgate.check_test_inputs; implementation-ruling patch part B
   item 1), through the same computation as the formal step 11 (pipeline.test_result_content:
   protocol 10, 11.1, 11.3). The D1 TEST windows go through the exclusion of protocol 4.2 (damage_e2.d1_test_core, the
   function build_d1_test calls) with made-up rows at positions 125-199 of which two trigger an exclusion (one L8, one
   L6): the ST10 record's d1_test and exclusions hold the per-domain kept and excluded counts and the excluded
   positions as in a formal run with exclusions (stop-point-1 ruling B4c). The synthetic evaluations use the first
   eval_units kept windows of each domain (the smoke reduction of evaluate.smoke_subset). The ST10 record also holds
   made-up TEST memory pre-check values (test_load) in the layout of test_data.test_load_values.

E2B: copied from metrix/e2/src/metrix_e2/synthetic.py (commit 45a0c52); only part 1 of this docstring changed (the
E2B schedule read on E2's trajectories). E2's copy note: copied from metrix/e1-v1b/src/metrix_e1v1b/synthetic.py
(commit b76a77d; SUBMISSION_NOTE.md) and rewritten: v1b's
smoke_acquisition (one a_q per check) is replaced by Designed (Acq1 and Acq2 per stage); test_stage reads the E2
models and writes the E2 ST10 fields.
"""
import hashlib
import json
import random
from fractions import Fraction

from . import damage_e2 as DE
from . import evaluate as E
from . import frozen as FZ
from . import mode as M
from . import record as R
from . import testgate as TG

SYNTHETIC_NOTE = ("SYNTHETIC — made-up per-unit values of the smoke test (the E2B message, part C5); no TEST data "
                  "exists or was read; not a result")
DESIGNED_NOTE = ("SMOKE — designed check values n / 240 (synthetic.Designed, interpretation E2B-I1, as E2-I1); the measured "
                 "values are acq1_measured and acq2_measured; not a result")
DENOMINATOR = 240
# stage key -> q -> (Acq1 numerator, Acq2 numerator)
DEFAULT = {
    "F-stage1": lambda q: (4 * q + 64, 40),
    "A-stage1": lambda q: (4 * q + 70, 40),
    "F-seq.stage2": lambda q: (196 - 3 * q, 40 + 8 * q),
    "F-rep4.stage2": lambda q: (196 - q, 40 + 6 * q),
    "F-rep1.stage2": lambda q: (196 - 2 * q, 40 + 7 * q),
    "F-cons.stage3": lambda q: (133 + 5 * q, 208 - 2 * q),
    "A-seq.stage2": lambda q: (202 - 3 * q, 40 + 8 * q),
}
# the synthetic D1 TEST exclusions of test_stage: (domain index, position, reason)
SYNTHETIC_EXCLUSIONS = ((0, 131, "L8"), (1, 160, "L6"))


def _frac(n):
    if isinstance(n, Fraction):
        return n
    return Fraction(min(DENOMINATOR, max(0, int(n))), DENOMINATOR)


class Designed:
    """Part 1 of the module docstring. `overrides`: {stage key or (stage key, seed): q -> (Acq1, Acq2)} (numerators
    over 240, or exact Fractions)."""

    def __init__(self, overrides=None):
        self.overrides = dict(overrides or {})
        bad = [k for k in self.overrides if (k[0] if isinstance(k, tuple) else k) not in DEFAULT]
        if bad:
            raise ValueError("designed values for unknown stages %s" % bad)

    def values(self, stage, seed, q):
        """(Acq1, Acq2) exact at step q of `stage` (a contract stage key) for `seed`."""
        fn = self.overrides.get((stage, seed)) or self.overrides.get(stage) or DEFAULT[stage]
        a1, a2 = fn(q)
        return _frac(a1), _frac(a2)

    def a0_stage1(self, stage, seed):
        """The designed a_0 of a stage 1 (its Acq1 at q = 0)."""
        return self.values(stage, seed, 0)[0]


def rng(purpose):
    """A generator of the synthetic values (not a protocol purpose): random.Random of the first 8 bytes of
    sha256('smoke-synthetic:<purpose>')."""
    return random.Random(int.from_bytes(hashlib.sha256(("smoke-synthetic:%s" % purpose).encode()).digest()[:8], "big"))


# ------------------------------------------------------------------------------------- 2. the TEST stage

def _test_questions(fz, facts, n_per_fact):
    tpl = {}
    for t in fz.v1b.templates:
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
    """A made-up TEST evaluation of model `name` with the rows evaluate.evaluate_model (or rag.evaluate) returns for
    `parts` (no model, no TEST data): candidate scores and judgements, window NLL, letter scores."""
    r = rng("test-stage:%s" % name)
    answer = {f["fact_id"]: f["answer"] for f in facts}
    ev = {"split": "test", "parts": list(parts)}
    if "qa" in parts:
        ev["qa"] = []
        for q in questions:
            ai = candidates[q["fact_id"]].index(answer[q["fact_id"]])
            sc = [r.gauss(-3.0, 1.0) for _ in range(4)]
            ev["qa"].append(dict({"fact_id": q["fact_id"], "template_id": q["template_id"]}, **_judged(sc, ai)))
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
    """Made-up TEST memory pre-check values for the smoke's ST10 record (layout of test_data.test_load_values)."""
    r = rng("test-stage:load")
    bs = E.part_batch_sizes(E.BATCH_SIZE)
    parts = {}
    for part in E.TEST_LOAD_PARTS:
        dev = r.randrange(1000, 5000)
        test = r.randrange(dev // 2, dev + 1)
        parts[part] = {"batch_size": bs[part], "dev": dev, "test": test, "over": test > E.TEST_LOAD_RATIO * dev}
    return {"parts": parts, "ratio": str(E.TEST_LOAD_RATIO), "decision": "PASS", "synthetic": SYNTHETIC_NOTE,
            "note": "made-up values in the layout of test_data.test_load_values (no TEST data)"}


def synthetic_d1_test(contract, exclusions=SYNTHETIC_EXCLUSIONS):
    """Made-up D1 TEST rows at positions 125-199 of each domain put through damage_e2.d1_test_core (module docstring,
    part 2) with the exclusions `exclusions` ((domain index, position, reason)): returns (kept windows, the
    per-domain exclusion values); with fewer than 60 kept in a domain d1_test_core raises its ST10 (the drill of
    E2-I7 (a))."""
    doms = contract.v1b.evaluation.d1_domains
    first, last = contract.damage.d1_test_positions
    hits = {(doms[i], pos): why for i, pos, why in exclusions}
    rows = {d: [(pos, {"position": pos, "reason": hits.get((d, pos))}) for pos in range(first, last + 1)]
            for d in doms}

    def window_of(d, row):
        text = "synthetic window %s %d%s" % (d, row["position"], " [%s]" % row["reason"] if row["reason"] else "")
        return {"domain": d, "doc_id": "synthetic-%s-%d" % (d, row["position"]), "n_w": 256, "text": text}

    def reason_of(text):
        return "L8" if text.endswith("[L8]") else "L6" if text.endswith("[L6]") else None

    return DE.d1_test_core(doms, rows, first, last, contract.damage.d1_test_min, window_of, reason_of)


def test_stage(run, P):
    """Part 2 of the module docstring, on the smoke Run `run` after its segment 8 (P is the pipeline module). Writes
    the records into the smoke repository and commits them; returns their paths."""
    from .test_data import test_per_fact
    if not run.mode.smoke:
        raise ValueError("the synthetic TEST stage is part of the smoke test only")
    fz, contract, root = run.fz, run.contract, run.out_root
    TG.check_test_inputs(fz, root, run.eval_batches["batch1"], mode_name="smoke")
    tip = TG.check_checkout(fz, root)
    freeze, _ = R.pushed_record(root, TG.SELECTION_REL, "selection_freeze", fz.record.commit, tip, "smoke")
    models = TG.test_models(fz, contract, root, tip, freeze, run.n_sha, mode_name="smoke")
    facts, cands = run.facts, run.eval_rows["candidates.json"]
    questions = _test_questions(fz, facts, test_per_fact(fz))
    kept, d1_info = synthetic_d1_test(contract)
    per, windows = {}, []
    for w in kept:                                   # the smoke reduction: the first eval_units windows per domain
        if per.get(w["domain"], 0) < run.mode.eval_units:
            per[w["domain"]] = per.get(w["domain"], 0) + 1
            windows.append({k: w[k] for k in ("domain", "doc_id", "n_w")})
    rw = rng("test-stage:units")
    items = [{"item": i, "answer_index": rw.randrange(4)} for i in range(len(run.n_ev["d2"]))]
    evals = {}
    for name, m in models.items():
        evals[name] = synthetic_evaluation(name, m["parts"], facts, cands, questions, windows, items,
                                           contract.v1b.evaluation)
        if m.get("rag"):
            evals[name]["retrieval"] = [{"fact_id": q["fact_id"], "template_id": q["template_id"],
                                         "library": sorted(rw.sample(range(240), contract.rag.top_k))}
                                        for q in questions]
    unit_bytes = {"test_qa.jsonl": FZ.jsonl_bytes(questions), "general_test.jsonl": FZ.jsonl_bytes(windows),
                  "d2_test.jsonl": FZ.jsonl_bytes([{"item": it["item"]} for it in items])}
    files = {n: FZ.sha256_hex(b) for n, b in unit_bytes.items()}
    zero = {"L3a": 0, "L3b": 0, "L4": 0, "L5": 0, "L6": {"D1": 0, "D2": 0}, "L8": {"D1": 0, "D2": 0}}
    exclusions = {"D1": {d: v["excluded"] for d, v in d1_info["domains"].items()}, "D2": {}}
    paths = [run.write("st10_record.json", "st10", {
        "counts": zero, "files": files, "exclusions": exclusions, "d1_test": d1_info,
        "v1b_regeneration": {"synthetic": SYNTHETIC_NOTE, "note": "no v1b TEST file is regenerated in the smoke"},
        "test_load": synthetic_test_load(), "synthetic": SYNTHETIC_NOTE,
        "synthetic_units": "sha256 of the synthetic unit lists, not of TEST files"})]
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
    content = P.test_result_content(contract, facts, run.eval_batches, evals, freeze)
    paths.append(run.write("test_evaluation_result.json", "test_evaluation_result",
                           dict(content, units=units, models=models, d1_test=d1_info, synthetic=SYNTHETIC_NOTE)))
    run.commit(paths, "synthetic TEST-stage records (no TEST data; the E2 message part C5)", "the synthetic TEST stage")
    return paths
