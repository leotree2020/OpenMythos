"""SANDBOX：不是证据

SB4 (metrix/sandbox/sb4/OWNER_MESSAGE.md part A, Owner approval 2026-12-09; the second message: punkt_tab pinned,
langdetect seeded, GSM8K max_new_tokens 512): the rulers. N's D2 diagnosis (item 1), candidate multiple-choice scorings
and the choice of D2' (item 2), GSM8K (item 3) and IFEval (item 4) on N, then F, A and R-T trained from N on batch 1
(seed 101) to their known steps without checks (item 5), each measured like N; one run, GPU time <= 60 minutes (item 6),
DEV only. An exploratory sandbox run (metrix/CLAUDE.md section 11 b): no protocol, no Gate, not evidence.

  python metrix/sandbox/sb4/run_sb4.py --inputs DIR --work DIR                            the A100 run (CUDA only)
  python metrix/sandbox/sb4/run_sb4.py --inputs DIR --work DIR --smoke                    CPU smoke
  python metrix/sandbox/sb4/run_sb4.py --inputs DIR --work DIR --smoke --sim-clock hard   CPU smoke, simulated clock
  python metrix/sandbox/sb4/run_sb4.py --inputs DIR --work DIR --smoke --sim-clock soft   (60-min / 55-min rule)

--inputs: SB3's non-TEST inputs (sb3_data.py fetch), qwen_model/ (A100: config + weights; smoke: config.json only) and
SB4's new inputs (sb4_data.py fetch: GSM8K train, IFEval, the official checker, punkt_tab). --work: outside the
repository; the A100 run writes E2B's generated non-TEST data to <work>/data (sb3_data.prepare_data_dir: the E2B
reference hashes and E2B step 1's). Nothing else is written but the results; the trained models stay in memory.

Order: the TEST guard (sb4_data.install_test_guard) first; the Owner message committed (A100: also in
origin/metrix-e2); E2B's frozen files and contract, the plan checked against them and against the records the steps
come from (check_plan); determinism as E2B; A100: E2B's device check; the data and the new inputs (hashes checked), the
official IFEval checker loaded (nltk_data = the pinned punkt_tab only; langdetect seeded); the GPU clock starts; the
models in the order N, F, A, R-T (MODELS):
  N    load, state_sha256 = E2B's N record (smoke: the smoke model's); item 1: D2 DEV scored with method 1 (the current
       D2, sb4_eval.next_token_scores: the letter mass, the most probable token; the scores against E2B's N record,
       A100); item 2: the four methods on the first 200 items, D2' chosen (sb4_eval.select_d2prime); D2' on all items;
       the full DEV evaluation (evaluate.evaluate_model, pipeline.EVAL_PARTS; its D2 scores against item 1's); GSM8K;
       IFEval.
  F, A, R-T   load (A: N's frozen base copy), training on batch 1 with seed 101's stage-1 stream to 65 / 52 / 90 steps
       without checks (sb3_train.train_stage_sb3, checks=False; F: no extra item = E2B's F step; A: A's plain-text KL =
       E2B's arm-A step; R-T: SB3's recipe), state_sha256 at the end; the full DEV evaluation (damage relative to this
       run's N); the letter mass (from the evaluation's D2 scores: the same computation as item 1); D2'; GSM8K; IFEval.
GSM8K and IFEval run in batches of 32 (smoke: 1), each batch one timed operation. Time rules (sb4_limits): no model
starts at 55 minutes or later; no operation starts that would end after 60 minutes (x 1.5 rule); the model in progress
is then CUT and the rest NOT_RUN; watchdog at 62 minutes (exit 4); memory above 0.80 of the device: exit 3. The results
are written after every model; when the GPU work has ended the GPU clock stops, and the intervals (CPU only,
sb4_analysis.intervals) are computed and the results written again.

Smoke: the random smoke model, the synthetic E2B data of sb3_data, GSM8K / IFEval: the first SMOKE_GSM8K_N /
SMOKE_IFEVAL_N items of the same seeded samples, at most SMOKE_MAX_NEW tokens, batches of 1 (so that the number of
generation operations is the A100's); the D2' choice uses designed median letter masses (SMOKE_MASS; the measured ones
are kept beside them), since a random model puts almost no mass on the letters.
Outputs (both start with "SANDBOX：不是证据"): metrix/sandbox/sb4/results/sb4_result.json and sb4_summary.md (A100;
refused if either exists), smoke/ (smoke), smoke_timelimit/<hard|soft>/ (smoke with --sim-clock).
Exit: 0 complete or ended by the time rules; 3 memory rule; 4 watchdog; 1 any other stop.
"""
import argparse
import dataclasses
import gc
import hashlib
import json
import os
import platform
import socket
import statistics
import subprocess
import sys
import time
import traceback
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import sb4_data as SD                                   # noqa: E402  (puts sb3 and metrix/e2b/src on sys.path)

SD.install_test_guard()

import sb3_data as SD3                                  # noqa: E402
import sb3_train as TR                                  # noqa: E402
import sb4_analysis as AN                               # noqa: E402
import sb4_estimate as EST                              # noqa: E402
import sb4_eval as EV                                   # noqa: E402
import sb4_limits as LM                                 # noqa: E402
import torch                                            # noqa: E402
from metrix_e2b import compute as CP                    # noqa: E402
from metrix_e2b import contract_e2 as CE                # noqa: E402
from metrix_e2b import data as D                        # noqa: E402
from metrix_e2b import evaluate as E                    # noqa: E402
from metrix_e2b import frozen_e2 as FE                  # noqa: E402
from metrix_e2b import mode as M                        # noqa: E402
from metrix_e2b import models as MD                     # noqa: E402
from metrix_e2b import pipeline as P                    # noqa: E402
from metrix_e2b import stats as S                       # noqa: E402
from metrix_e2b import train as T                       # noqa: E402
from metrix_e2b.errors import ImplementationFail        # noqa: E402

REPO = SD.REPO_ROOT
OWNER_REL = "metrix/sandbox/sb4/OWNER_MESSAGE.md"
BRANCH = "metrix-e2"
SEED = SD.SEED
RESULTS_DIR, SMOKE_DIR, SIM_DIR = HERE / "results", HERE / "smoke", HERE / "smoke_timelimit"
RESULT_JSON, SUMMARY_MD = "sb4_result.json", "sb4_summary.md"
SMOKE_EVAL_UNITS = 1000
SMOKE_GSM8K_N, SMOKE_IFEVAL_N, SMOKE_MAX_NEW, SMOKE_GEN_BATCH = 7, 5, 8, 1
SMOKE_MASS = {1: Fraction(1, 10000), 2: Fraction(55, 100), 3: Fraction(70, 100), 4: Fraction(20, 100)}
SMOKE_NOTE = "SMOKE — CPU smoke run: random small model, synthetic data, designed D2' masses; not a result"
SIM_NOTE = ("SMOKE — CPU smoke run with a simulated GPU clock (every operation advances it by "
            "sb4_estimate.SIM_COSTS['%s']); tests the 55 / 60-minute rules; not a result")
DONE, CUT, NOT_RUN, ERROR, MEMORY_STOP = TR.DONE, TR.CUT, TR.NOT_RUN, TR.ERROR, TR.MEMORY_STOP


@dataclass(frozen=True)
class ModelDef:
    name: str
    recipe: object = None           # sb3_train.Recipe; None for N
    steps: int = 0
    stage_key: str = None
    steps_source: str = None


MODELS = (
    ModelDef("N"),
    ModelDef("F", TR.NO_EXTRAS, 65, "F-stage1",
             "E2B F-stage1-101 stop.s_star (metrix/e2b/results/runs/F-stage1-101.json)"),
    ModelDef("A", TR.A_TEXT_ONLY, 52, "A-stage1",
             "E2B A-stage1-101 stop.s_star (metrix/e2b/results/runs/A-stage1-101.json)"),
    ModelDef("R-T", TR.RECIPES["R-T"], 90, "F-stage1",
             "SB3 R-T-s1 s_star (metrix/sandbox/sb3/results/sb3_result.json)"),
)


def shown(path):
    try:
        return Path(path).resolve().relative_to(REPO)
    except ValueError:
        return path


def utc():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def log(msg):
    print("[%s] %s" % (utc(), msg), flush=True)


def git(*args):
    return subprocess.run(["git", "-C", str(REPO)] + list(args), capture_output=True, text=True)


def plain(obj):
    """JSON-ready copy: exact fractions as 'p/q' strings, tuples as lists."""
    if isinstance(obj, Fraction):
        return str(obj)
    if isinstance(obj, dict):
        return {str(k): plain(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [plain(v) for v in obj]
    return obj


def check_approval(smoke, owner_rel=OWNER_REL):
    """metrix/CLAUDE.md 11 b: the Owner message is committed before the run. A100: the working-tree file equals the
    committed one in HEAD and in origin/metrix-e2. Smoke (CPU, before the SB4 commit): the committed file in HEAD is
    the unchanged start of the working-tree file (a later Owner message may be appended, committed with the code).
    Returns the refs checked and how."""
    here = (REPO / owner_rel).read_bytes()
    refs = ["HEAD"] + ([] if smoke else ["origin/%s" % BRANCH])
    how = []
    for ref in refs:
        got = subprocess.run(["git", "-C", str(REPO), "cat-file", "blob", "%s:%s" % (ref, owner_rel)],
                             capture_output=True)
        if got.returncode == 0 and got.stdout == here:
            how.append("%s (equal)" % ref)
        elif smoke and got.returncode == 0 and got.stdout and here.startswith(got.stdout):
            how.append("%s (the committed message is the start of the working-tree file: smoke only)" % ref)
        else:
            raise SystemExit("REFUSED: %s is not committed as it is in %s (metrix/CLAUDE.md 11 b)" % (owner_rel, ref))
    return how


def outside_repo(path):
    p = Path(path).resolve()
    return p != REPO and REPO not in p.parents


def check_plan(contract, models=MODELS):
    """The trained models against the frozen contract and their sources: stage 1 of batch 1 with F stage 1's stream
    (A stage 1 uses the same), the recipe's configuration = the stage's method, the steps <= S_max and equal to the
    s* of the record they come from (and to sb4_estimate.STEPS)."""
    f1 = contract.stages["F-stage1"]
    for md in models:
        if md.recipe is None:
            continue
        st = contract.stages[md.stage_key]
        if st.number != 1 or st.parts != f1.parts or st.method != md.recipe.config:
            raise ImplementationFail("%s: stage %s (number %d, parts %r, method %s) is not batch 1's stage 1 of "
                                     "configuration %s" % (md.name, md.stage_key, st.number, st.parts, st.method,
                                                           md.recipe.config))
        if not 0 < md.steps <= st.s_max:
            raise ImplementationFail("%s: %d steps (S_max %d)" % (md.name, md.steps, st.s_max))
        ref = AN.reference(md.name)
        if ref["s_star"] != md.steps or EST.STEPS[md.name] != md.steps:
            raise ImplementationFail("%s: %d steps, the record %s has s* %s" % (md.name, md.steps, ref["source"],
                                                                            ref["s_star"]))
    return True


# ------------------------------------------------------------------------------------------------ the context

@dataclass
class Context:
    contract: object
    ev: object
    dp: object
    templates: object
    mode: object
    tok: object
    rows: dict
    facts: list
    eval_batches: dict
    seqs: dict
    anchors: list
    d2_items: list
    a2_items: int
    gen: dict                     # {"gsm8k" / "ifeval": {"rows", "contexts"}}
    gen_batch: int
    max_new: int
    checker: object
    device: str
    guard: object
    memory: object
    load_base: object
    n_sha: str
    n_record: dict = None         # A100: E2B's N record (summary, units)
    examples: dict = None
    smoke_mass: dict = None
    n_verified: bool = False
    n_units: dict = None          # this run's N evaluation (d1, d2): the damage reference
    d2prime: object = None        # the selected sb4_eval.Method
    res: dict = None
    write: object = None


def compact(r, keys=("item", "scores", "correct", "prediction", "letter_mass", "top_id", "top_logprob")):
    return {k: r[k] for k in keys if k in r}


def compare_scores(rows, ref_rows):
    """D2 rows against reference rows (item, the 4 scores bitwise after + 0.0, the judgement) and the accuracies."""
    unequal, worst = 0, 0.0
    if [r["item"] for r in rows] != [r["item"] for r in ref_rows]:
        return {"items": len(rows), "unequal": len(rows), "max_abs_diff": None, "problem": "different items"}
    for a, b in zip(rows, ref_rows):
        eq = (len(a["scores"]) == len(b["scores"]) and all((x + 0.0) == (y + 0.0) for x, y in zip(a["scores"],
                                                                                               b["scores"]))
              and a["correct"] == b["correct"])
        worst = max([worst] + [abs(x - y) for x, y in zip(a["scores"], b["scores"])])
        unequal += 0 if eq else 1
    acc = Fraction(sum(1 for r in rows if r["correct"]), len(rows))
    acc_ref = Fraction(sum(1 for r in ref_rows if r["correct"]), len(ref_rows))
    return {"items": len(rows), "unequal": unequal, "max_abs_diff": worst, "acc_d2": acc, "acc_d2_record": acc_ref,
            "acc_equal": acc == acc_ref}


# ------------------------------------------------------------------------------------------------ the parts

def part_diag(ctx, model, out, op):
    """Item 1 (N): method 1 = the current D2 on every D2 DEV item."""
    m = EV.METHODS[0]
    with op("d2_diag", "N: D2 diagnosis (method 1, %d items)" % len(ctx.d2_items)) as t:
        rows = EV.score_method(model, ctx.tok, ctx.d2_items, m, ctx.ev, ctx.dp, ctx.device)
    out["diag"] = dict(EV.summarize_scores(rows, ctx.tok, EV.letter_ids(m, ctx.tok)), seconds=t["seconds"],
                       seconds_per_item=t["seconds"] / len(rows))
    out["diag_rows"] = [compact(r) for r in rows]
    if ctx.n_record is not None:
        out["diag_vs_record"] = compare_scores(rows, ctx.n_record["units"]["d2"])
        c = out["diag_vs_record"]
        out["diag_check_note"] = "acc_d2 %s 记录 %s（%s）；%d 条中 %d 条分数不逐位相等" % (
            "等于" if c["acc_equal"] else "不等于", c["acc_d2_record"], AN.rel(AN.N_RECORD), c["items"], c["unequal"])
    else:
        out["diag_vs_record"] = None
        out["diag_check_note"] = "冒烟：没有记录可比（与本次 N 的完整评测逐位比较，见 diag_vs_evaluation）"
    ctx.log_part(out, "D2 diagnosis", t, "acc %s, median letter mass %.3g" % (
        out["diag"]["acc"], out["diag"]["letter_mass"]["median"]))


def part_a2(ctx, model, out, op):
    """Item 2 (N): the four methods on the first A2 items; D2' chosen (sb4_eval.select_d2prime)."""
    a2 = ctx.res["a2"]
    items = ctx.d2_items[:ctx.a2_items]
    for m in EV.METHODS:
        e = next(x for x in a2["methods"] if x["number"] == m.number)
        with op("a2", "N: method %d %s on %d items" % (m.number, m.name, len(items))) as t:
            rows = EV.score_method(model, ctx.tok, items, m, ctx.ev, ctx.dp, ctx.device)
        e["summary"] = EV.summarize_scores(rows, ctx.tok, EV.letter_ids(m, ctx.tok))
        e["seconds"], e["seconds_per_item"] = t["seconds"], t["seconds"] / len(rows)
        e["rows"] = [compact(r) for r in rows]
        ctx.log_part(out, "method %d %s" % (m.number, m.name), t, "acc %s, median letter mass %.3g" % (
            e["summary"]["acc"], e["summary"]["letter_mass"]["median"]))
    cands = [{"number": e["number"], "name": e["name"], "median_letter_mass": e["summary"]["letter_mass"]["median"],
              "acc": e["summary"]["acc"]} for e in a2["methods"]]
    if ctx.smoke_mass is not None:
        for c in cands:
            c["median_letter_mass_measured"], c["median_letter_mass"] = c["median_letter_mass"], \
                ctx.smoke_mass[c["number"]]
        a2["designed"] = "SMOKE: designed median letter masses (SMOKE_MASS); the measured ones are *_measured"
    sel = EV.select_d2prime(cands)
    a2["candidates"] = cands
    if sel is None:
        a2["selected"] = None
        a2["selection_note"] = "没有一种方式的字母概率之和中位数 ≥ 0.5：不设 D2'"
        ctx.d2prime = None
    else:
        m = next(x for x in EV.METHODS if x.number == sel["number"])
        a2["selected"] = {"number": m.number, "name": m.name, "description": m.description,
                          "median_letter_mass": sel["median_letter_mass"], "acc": sel["acc"]}
        ctx.d2prime = m
    out["parts_done"].append("a2")
    log("D2' = %s" % (a2["selected"]["name"] if ctx.d2prime else "none (%s)" % a2["selection_note"]))


def part_d2prime(ctx, model, out, op):
    m = ctx.d2prime
    if m is None:
        out["d2prime"] = None
        return
    with op("d2prime", "%s: D2' (method %d %s, %d items)" % (out["name"], m.number, m.name, len(ctx.d2_items))) as t:
        rows = EV.score_method(model, ctx.tok, ctx.d2_items, m, ctx.ev, ctx.dp, ctx.device)
    out["d2prime"] = {"number": m.number, "name": m.name, "acc": Fraction(sum(1 for r in rows if r["correct"]),
                                                                          len(rows)),
                      "letter_mass_median": statistics.median(r["letter_mass"] for r in rows),
                      "seconds": t["seconds"], "rows": [compact(r) for r in rows]}
    out["parts_done"].append("d2prime")
    ctx.log_part(out, "D2'", t, "acc %s" % out["d2prime"]["acc"])


def part_evaluation(ctx, model, out, op):
    c = ctx.contract
    with op("evaluation", "%s: full DEV evaluation" % out["name"]) as t:
        ev = E.evaluate_model(model, ctx.tok, ctx.rows, ctx.templates, ctx.ev, ctx.mode, ctx.device,
                              parts=P.EVAL_PARTS)
    if out["name"] == "N":
        ctx.n_units = {"d1": ev["d1"], "d2": ev["d2"]}
        summ, _ = P.eval_summary(c, ctx.facts, ctx.eval_batches, ev)
        out["diag_vs_evaluation"] = compare_scores(out["diag_rows"], ev["d2"])
    else:
        summ, _ = P.eval_summary(c, ctx.facts, ctx.eval_batches, ev, n=ctx.n_units)
    out["evaluation"] = {"summary": summ, "units": P.unit_rows(ev), "seconds": t["seconds"]}
    out["letter_mass"] = [EV.letter_mass(r["scores"]) for r in ev["d2"]]
    out["parts_done"].append("evaluation")
    ctx.log_part(out, "full DEV evaluation", t, "Acq1 %s, acc_d2 %s%s" % (
        summ["acq1"], summ["acc_d2"], "" if "damage" not in summ else ", D1-diff %.4f" %
        summ["damage"]["D1-diff"]["dnll"]))


def part_generation(ctx, model, out, op, part):
    """GSM8K or IFEval: batches of ctx.gen_batch, each one timed operation; judged after each batch."""
    g = ctx.gen[part]
    rec = out[part] = {"items": len(g["rows"]), "rows": [], "seconds": 0.0, "batches": 0, "done": False}
    B = ctx.gen_batch
    for b in range(0, len(g["rows"]), B):
        with op("gen_%s" % part, "%s: %s batch %d" % (out["name"], part, b // B + 1)) as t:
            got = EV.generate(model, g["contexts"][b:b + B], ctx.ev, ctx.device, ctx.max_new, B)
        rec["seconds"] += t["seconds"]
        rec["batches"] += 1
        for row, ids in zip(g["rows"][b:b + B], got):
            text, n_new, stopped, trunc = EV.decode_generation(ctx.tok, ids, ctx.ev, ctx.max_new)
            base = {"n_new": n_new, "stopped": stopped, "truncated": trunc, "text": text}
            if part == "gsm8k":
                rec["rows"].append(dict({"row": row["row"]}, **base, **EV.gsm8k_judge(text, row["answer"])))
            else:
                rec["rows"].append(dict({"key": row["key"]}, **base, **EV.ifeval_judge(ctx.checker, row, text)))
    rec["done"] = True
    out["parts_done"].append(part)
    if part == "gsm8k":
        what = "accuracy %s" % Fraction(sum(r["correct"] for r in rec["rows"]), len(rec["rows"]))
    else:
        s = EV.ifeval_summary(rec["rows"])
        what = "strict %s, loose %s" % (s["strict"], s["loose"])
    log("%s: %s %d items, %d batches, %.1f s; %s (GPU clock %.0f s)" % (
        out["name"], part, len(rec["rows"]), rec["batches"], rec["seconds"], what, ctx.guard.seconds()))


# ------------------------------------------------------------------------------------------------ one model

def run_model(ctx, md, out):
    c, dev, g, mem = ctx.contract, ctx.device, ctx.guard, ctx.memory
    out.update({"name": md.name, "status": None, "end": None, "seed": SEED, "parts_done": [], "seconds": {},
                "memory": {}, "log": [], "steps_run": 0, "gpu_seconds_start": g.seconds()})
    if md.recipe is not None:
        out.update({"recipe": md.recipe.__dict__, "config": md.recipe.config, "stage_key": md.stage_key,
                    "steps_planned": md.steps, "steps_source": md.steps_source, "checks": "none (part A item 5)"})
    op = LM.operation(g, mem, out["seconds"], out["memory"])
    model = base = None
    progress = {}
    try:
        torch.manual_seed(SEED)
        with op("load", "%s model load" % md.name):
            model = ctx.load_base()
            T._sync(dev)
        if not ctx.n_verified:
            with op("verify_n", "%s state_sha256 of the loaded model = N's" % md.name):
                sha = T.state_sha256(model)
            if sha != ctx.n_sha:
                raise ImplementationFail("the loaded model has state_sha256 %s, N's %s" % (sha, ctx.n_sha))
            ctx.n_verified = True
            out["n_state_sha256_checked"] = sha
        if md.recipe is not None:
            if md.recipe.extra == "kl":
                with op("base_copy", "%s: N's frozen base copy" % md.name):
                    base = T.make_base_copy(model)
                    T._sync(dev)
            spec = dataclasses.replace(T.stage_spec(c, md.stage_key, SEED, run="SB4-%s" % md.name), steps=md.steps)
            out.update({"learning_rate": spec.learning_rate, "weight_decay": spec.weight_decay,
                        "parts": [list(p) for p in spec.parts], "s_max": T.stage_spec(c, md.stage_key, SEED).steps})

            def step_log(e):
                out["log"].append(e)
                if e["step"] % 10 == 0 or e["step"] == md.steps:
                    log("%s step %d: loss %.4f (GPU clock %.0f s)" % (md.name, e["step"], e["loss"], g.seconds()))
            res = TR.train_stage_sb3(model, ctx.seqs, spec, c, ctx.mode, dev, None, None, md.recipe,
                                     docs=ctx.anchors if md.recipe.text else None, qa=None, base=base, checks=False,
                                     op=op, log_fn=step_log, streams_n=len(ctx.seqs["batch1"]), progress=progress)
            out["steps_run"] = res["steps_run"]
            out.update({k: res[k] for k in ("fact_tokens", "text_tokens", "base_sha256_before", "base_sha256_after",
                                            "wall_seconds", "trainable")})
            out["step_seconds"] = TR.step_stats(res["log"])
            out["parts_done"].append("train")
            base = None
            gc.collect()
            with op("state_sha", "%s: state_sha256 after step %d" % (md.name, md.steps)):
                out["state_sha256"] = T.state_sha256(model)
            log("%s: %d steps, state_sha256 %s... (GPU clock %.0f s)" % (md.name, res["steps_run"],
                                                                         out["state_sha256"][:12], g.seconds()))
        if md.name == "N":
            part_diag(ctx, model, out, op)
            out["parts_done"].append("diag")
            part_a2(ctx, model, out, op)
            part_d2prime(ctx, model, out, op)
            part_evaluation(ctx, model, out, op)
        else:
            part_evaluation(ctx, model, out, op)
            part_d2prime(ctx, model, out, op)
        part_generation(ctx, model, out, op, "gsm8k")
        part_generation(ctx, model, out, op, "ifeval")
        out["status"], out["end"] = DONE, "complete: %s" % ", ".join(out["parts_done"])
    except LM.TimeLimit as e:
        out["status"], out["end"] = CUT, "time limit: %s" % e
        if md.recipe is not None and "train" not in out["parts_done"]:
            TR.keep_progress(out, progress)
        raise
    except LM.MemoryLimit as e:
        out["status"], out["end"] = MEMORY_STOP, "memory limit: %s" % e
        raise
    except Exception as e:
        out["status"], out["end"] = ERROR, "%s: %s" % (type(e).__name__, e)
        raise
    finally:
        out["gpu_seconds_end"] = g.seconds()
        out["gpu_seconds"] = out["gpu_seconds_end"] - out["gpu_seconds_start"]
        del model, base
        gc.collect()
        if torch.device(dev).type == "cuda":
            torch.cuda.empty_cache()


def run_all(ctx, models_out, models=MODELS, one=run_model):
    """The models in order; the 55-minute rule before each one after N; written after every model. Returns the end
    reason; raises MemoryLimit or any error (the entries stay)."""
    stopped = None
    for i, md in enumerate(models):
        out = {"name": md.name}
        models_out.append(out)
        if stopped is None and i > 0 and not ctx.guard.may_start_run():
            stopped = "GPU clock %.0f s >= %d s before %s: no new model" % (ctx.guard.seconds(), ctx.guard.soft,
                                                                            md.name)
        if stopped is not None:
            out["status"], out["end"] = NOT_RUN, stopped
        else:
            log("model %d/%d %s (GPU clock %.0f s)" % (i + 1, len(models), md.name, ctx.guard.seconds()))
            try:
                one(ctx, md, out)
            except LM.TimeLimit as e:
                stopped = "time limit during %s: %s" % (md.name, e)
                log(stopped)
            log("%s: %s; %s; GPU %.0f s (clock %.0f s)" % (md.name, out.get("status"), out.get("end"),
                                                           out.get("gpu_seconds", 0.0), ctx.guard.seconds()))
        if ctx.write is not None:
            ctx.write()
    return stopped or "complete: %d models" % len(models)


# ------------------------------------------------------------------------------------------------ outputs

def write_atomic(path, text):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def write_outputs(res, out_dir, note, intervals=None):
    """The JSON (the run's entries and their analysis) and the summary; `intervals`: sb4_analysis.intervals(res),
    once computed (after the GPU clock has stopped)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    an = AN.analyze(res)
    if intervals is not None:
        an["intervals"] = intervals
    body = dict(label=SD.SANDBOX_LABEL, **{k: v for k, v in res.items() if k != "label"})
    body["analysis"] = an
    write_atomic(out_dir / RESULT_JSON, json.dumps(plain(body), ensure_ascii=False, indent=1) + "\n")
    write_atomic(out_dir / SUMMARY_MD, AN.summary_md(res, an, note))
    return an


# ------------------------------------------------------------------------------------------------------ main

def main(argv=None):
    ap = argparse.ArgumentParser(prog="run_sb4.py")
    ap.add_argument("--inputs", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--sim-clock", choices=tuple(EST.SIM_COSTS), help="smoke only: the simulated GPU clock")
    a = ap.parse_args(argv)
    print(SD.SANDBOX_LABEL, flush=True)
    smoke, sim = a.smoke, a.sim_clock
    if sim and not smoke:
        raise SystemExit("REFUSED: --sim-clock is for the smoke run only")
    note = (SIM_NOTE % sim if sim else SMOKE_NOTE) if smoke else None
    if note:
        print(note, flush=True)
    out_dir = (SIM_DIR / sim if sim else SMOKE_DIR) if smoke else RESULTS_DIR
    if not smoke and any((out_dir / n).exists() for n in (RESULT_JSON, SUMMARY_MD)):
        raise SystemExit("REFUSED: %s already holds SB4 results (existing records are never overwritten)" % out_dir)
    if not outside_repo(a.work):
        raise SystemExit("REFUSED: --work %s is inside the repository" % a.work)
    refs = check_approval(smoke)
    log("Owner message %s committed in %s" % (OWNER_REL, ", ".join(refs)))
    work, inputs = Path(a.work).resolve(), Path(a.inputs).resolve()
    work.mkdir(parents=True, exist_ok=True)
    fz = FE.load(REPO)
    contract = CE.load(fz)
    check_plan(contract)
    determinism = CP.set_determinism(contract)
    if smoke:
        device, device_rec, mode = "cpu", {"name": "cpu (smoke)", "total_memory": None}, M.smoke_mode(SMOKE_EVAL_UNITS)
    else:
        if not torch.cuda.is_available():
            raise SystemExit("REFUSED: the SB4 run uses the GPU only (use --smoke on the CPU)")
        info = CP.check_device(fz, contract, M.FORMAL_MODE)
        device, device_rec, mode = "cuda", {"name": info["name"], "total_memory": info["total_memory"]}, M.FORMAL_MODE
    log("device %s" % device_rec["name"])
    ev = contract.v1b.evaluation
    st = contract.v1b.statistics
    new_inputs = SD.check_new_inputs(inputs)
    checker = SD.load_checker(inputs)
    res = {"smoke": note, "purpose": "SB4 (OWNER_MESSAGE.md part A): the rulers -- D2 diagnosis, D2', GSM8K, IFEval "
           "on N, F, A, R-T", "started_utc": utc(), "command": sys.argv, "host": socket.gethostname(),
           "python": platform.python_version(), "torch": torch.__version__,
           "code_commit": git("rev-parse", "HEAD").stdout.strip(),
           "code_status_sb4": git("status", "--porcelain", "--", "metrix/sandbox/sb4").stdout,
           "code_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(HERE.glob("*.py"))},
           "frozen_e2b": {"protocol_frozen": fz.record.version, "freeze_commit": fz.record.commit},
           "determinism": determinism, "device": device_rec, "mode": mode.name,
           "new_inputs": {"sha256": new_inputs, "gsm8k": SD.GSM8K, "ifeval": SD.IFEVAL, "checker": SD.CHECKER,
                          "punkt_tab": SD.PUNKT_TAB, "langdetect_seed": SD.LANGDETECT_SEED,
                          "checker_libraries": SD.checker_versions()},
           "statistics": {"n_boot": st.n_boot, "bootstrap_seed": st.bootstrap_seed, "strata": list(st.strata),
                          "ci": list(EV.CI)},
           "d1_diff_domains": list(S.metric_domains("D1-diff", ev)),
           "limits": {"soft_seconds": LM.SOFT_SECONDS, "hard_seconds": LM.HARD_SECONDS,
                      "watchdog_seconds": LM.HARD_SECONDS + LM.WATCHDOG_GRACE,
                      "memory_fraction": TR.MEMORY_FRACTION, "estimate_safety": LM.SAFETY,
                      "first_estimates": LM.SB4_FIRST_ESTIMATE},
           "notes": ["values on DEV, GSM8K train and IFEval only; seed 101; no TEST file is generated or read "
                     "(sb4_data TEST guard)",
                     "the SB4 IFEval prompts may later be placed only in a DEV set (OWNER_MESSAGE.md A4)",
                     "the trained models are kept in memory only (no checkpoint on disk)",
                     "damage and differences are relative to this run's N; reproducibility against E2B F-stage1-101, "
                     "A-stage1-101 and SB3 R-T-s1 (sb4_analysis.reproducibility)"],
           "models": [], "end_reason": None, "exit_code": None}
    tr = contract.v1b.training
    tok = SD3.load_tokenizer(fz, inputs)
    if smoke:
        rows, batches, _ = SD3.synthetic_data(fz, tok, tr.anchor_n_docs)
        res["data_note"] = "合成数据（冒烟）：每批 %d 条 learned fact；GSM8K、IFEval 为真实来源的前几条" % len(batches["batch1"])
        res["data"] = {"synthetic": True, "rows": {k: len(v) for k, v in rows.items()}}
    else:
        prep = SD3.prepare_data_dir(fz, inputs, work / "data", log)
        rows = SD3.load_rows(work / "data")
        batches = D.batches(fz, rows["facts.jsonl"])
        res["data_note"] = ("E2B 非 TEST 文件（TRAIN、DEV），哈希等于 E2B 冻结的参考值与 E2B 第 1 步记录（%s）；批 1 / "
                            "批 2 sha256 %s… / %s…" % (prep["step1"]["record"], prep["batches"]["batch1"][:12],
                                                     prep["batches"]["batch2"][:12]))
        res["data"] = {"synthetic": False, "dir": str(work / "data"), "checked": prep}
    eval_rows = E.smoke_subset(rows, mode, ev)
    keep = {f["fact_id"] for f in eval_rows["facts.jsonl"]}
    eval_batches = {k: [f for f in v if f in keep] for k, v in batches.items()}
    res["eval_facts"] = {"batch1": eval_batches["batch1"], "batch2": eval_batches["batch2"],
                         "stratum": {f["fact_id"]: f["stratum"] for f in eval_rows["facts.jsonl"]}}
    b_rows = {k: D.batch_rows(rows["train_F.jsonl"], v) for k, v in batches.items()}
    seqs = T.encode_batches(tok, b_rows, tr.endoftext_id)
    if not smoke and any(len(v) != contract.streams.rows for v in seqs.values()):
        raise SystemExit("REFUSED: %r training sentences per batch" % ({k: len(v) for k, v in seqs.items()},))
    d2_items = eval_rows["d2_dev.jsonl"]
    dp = EV.d2_params(fz)
    EV.check_method1_is_d2(tok, ev)
    examples = {m.name: EV.example_text(tok, m, d2_items[0]["prompt"], ev, dp, letter=d2_items[0]["answer"])
                for m in EV.METHODS}
    a2_items = min(EV.A2_ITEMS, len(d2_items))
    res["a2"] = {"items": a2_items, "rule": "median letter mass >= 1/2 (first %d D2 DEV items); among those the "
                 "highest "
                 "accuracy of N; a tie goes to the smaller number; none: no D2'" % a2_items,
                 "methods": [{"number": m.number, "name": m.name, "description": m.description,
                              "letters": list(m.letters), "letter_ids": list(EV.letter_ids(m, tok)),
                              "example_item": d2_items[0]["item"], "example_text": examples[m.name]}
                             for m in EV.METHODS], "selected": None}
    g_rows = SD.gsm8k_sample(SD.read_gsm8k(inputs), SMOKE_GSM8K_N if smoke else SD.GSM8K_N)
    i_rows = SD.ifeval_sample(SD.read_ifeval(inputs), SMOKE_IFEVAL_N if smoke else SD.IFEVAL_N)
    gen = {"gsm8k": {"rows": g_rows, "contexts": [EV.gsm8k_context(tok, r) for r in g_rows]},
           "ifeval": {"rows": i_rows, "contexts": [EV.ifeval_context(tok, r) for r in i_rows]}}
    gen_batch, max_new = (SMOKE_GEN_BATCH, SMOKE_MAX_NEW) if smoke else (EV.GEN_BATCH, EV.MAX_NEW_TOKENS)
    res["generation"] = {
        "max_new_tokens": max_new, "batch": gen_batch, "decoding": "greedy (evaluate.greedy_generate), thinking off",
        "gsm8k": {"n": len(g_rows), "rows": [r["row"] for r in g_rows], "instruction": EV.GSM8K_INSTRUCTION,
                  "context_tokens": [len(x) for x in gen["gsm8k"]["contexts"]],
                  "example_context": tok.decode(gen["gsm8k"]["contexts"][0])},
        "ifeval": {"n": len(i_rows), "keys": [r["key"] for r in i_rows],
                   "context_tokens": [len(x) for x in gen["ifeval"]["contexts"]],
                   "example_context": tok.decode(gen["ifeval"]["contexts"][0])}}
    res["plan"] = {"models": [{"name": m.name, "recipe": None if m.recipe is None else m.recipe.__dict__,
                               "steps": m.steps, "stage_key": m.stage_key, "steps_source": m.steps_source}
                              for m in MODELS],
                   "d2_items": len(d2_items), "score_batch": EV.SCORE_BATCH, "evaluation_parts": list(P.EVAL_PARTS),
                   "learning_rate": contract.lr, "weight_decay": contract.weight_decay,
                   "anchor_lambda": contract.anchor_lambda, "warmup": contract.warmup}
    if smoke:
        cfg, smoke_rec = MD.smoke_config(fz, inputs)
        res["model"] = {"smoke_model": smoke_rec}

        def load_base():
            return MD.smoke_model(cfg, device)
        n_sha = T.state_sha256(load_base())
        n_record = None
        res["n"] = {"state_sha256": n_sha, "source": "the smoke model"}
        res["smoke_design"] = {"median_letter_mass": SMOKE_MASS, "gsm8k_items": SMOKE_GSM8K_N,
                               "ifeval_items": SMOKE_IFEVAL_N, "max_new_tokens": SMOKE_MAX_NEW,
                               "generation_batch": SMOKE_GEN_BATCH}
    else:
        mdir = MD.model_dir(inputs)
        res["model"] = {"files_sha256": MD.check_model_dir(fz, mdir, weights=True),
                        "revision": fz.data_manifest["model"]["revision"]}

        def load_base():
            return T.load_model(mdir, device)
        n_record = json.loads(AN.N_RECORD.read_text(encoding="utf-8"))
        if n_record.get("kind") != "n_dev" or n_record.get("mode") != "formal":
            raise SystemExit("REFUSED: %s is not E2B's formal N DEV record" % shown(AN.N_RECORD))
        n_sha = n_record["state_sha256"]
        res["n"] = {"state_sha256": n_sha, "source": "%s (E2B formal)" % shown(AN.N_RECORD)}
    if sim:
        clock = LM.SimClock(EST.SIM_COSTS[sim])
        guard = LM.Guard(LM.SB4_FIRST_ESTIMATE, "SB4", now=clock.now, sim=clock, watchdog=False)
        res["sim_costs"] = EST.SIM_COSTS[sim]
        res["sim_expected"] = EST.SIM_EXPECT[sim]
    else:
        guard = LM.Guard(LM.SB4_FIRST_ESTIMATE, "SB4")
    memory = LM.Memory(device)
    clock_state = {"stopped": False}

    def write(intervals=None):
        if not clock_state["stopped"]:
            res["gpu_seconds"] = guard.seconds()
        res["written_utc"] = utc()
        res["memory_peaks"] = memory.peaks
        res["test_guard_refused"] = list(SD._GUARD["refused"])
        return write_outputs(res, out_dir, note, intervals)

    ctx = Context(contract=contract, ev=ev, dp=dp, templates=fz.v1b.templates, mode=mode, tok=tok, rows=rows,
                  facts=eval_rows["facts.jsonl"],
                  eval_batches=eval_batches, seqs=seqs, anchors=[r["ids"] for r in rows["anchor_text.jsonl"]],
                  d2_items=d2_items, a2_items=a2_items, gen=gen, gen_batch=gen_batch, max_new=max_new,
                  checker=checker, device=device, guard=guard, memory=memory, load_base=load_base, n_sha=n_sha,
                  n_record=n_record, examples=examples, smoke_mass=SMOKE_MASS if smoke else None, res=res,
                  write=write)

    def log_part(out, what, t, extra):
        log("%s: %s %.1f s; %s (GPU clock %.0f s)" % (out["name"], what, t["seconds"], extra, guard.seconds()))
    ctx.log_part = log_part
    log("D2 DEV items %d (A2: first %d); GSM8K %d, IFEval %d (batch %d, at most %d new tokens); batch 1: %d facts" % (
        len(d2_items), a2_items, len(g_rows), len(i_rows), gen_batch, max_new, len(batches["batch1"])))
    code = 1
    try:
        guard.start()
        res["gpu_clock_started_utc"] = utc()
        log("GPU clock started")
        res["end_reason"] = run_all(ctx, res["models"])
        code = 0
    except LM.MemoryLimit as e:
        res["end_reason"], code = "memory limit: %s" % e, 3
    except Exception as e:                       # noqa: BLE001 -- recorded, then shown below
        res["end_reason"], code = "error: %s: %s" % (type(e).__name__, e), 1
        res["traceback"] = traceback.format_exc()
    finally:
        guard.stop_watchdog()
        res["gpu_seconds"] = guard.seconds()
        clock_state["stopped"] = True
        res["gpu_clock_stopped_utc"] = utc()
        res["exit_code"] = code
        res["ended_utc"] = utc()
        write()
        log("written %s and %s (GPU clock stopped at %.0f s)" % (shown(out_dir / RESULT_JSON),
                                                                 shown(out_dir / SUMMARY_MD), res["gpu_seconds"]))
    t0 = time.perf_counter()
    try:
        ivs = AN.intervals(res)
        res["interval_seconds"] = time.perf_counter() - t0
        write(ivs)
        log("intervals computed on the CPU after the GPU clock stopped (%.1f s) and written" % res["interval_seconds"])
    except Exception as e:                       # noqa: BLE001 -- the results without intervals stay
        res["intervals_error"] = "%s: %s" % (type(e).__name__, e)
        write()
        log("intervals not computed: %s" % res["intervals_error"])
    log("end: %s; GPU clock %.0f s; exit %d" % (res["end_reason"], res["gpu_seconds"], code))
    if "traceback" in res:
        print(res["traceback"], file=sys.stderr, flush=True)
    return code


if __name__ == "__main__":
    sys.exit(main())
