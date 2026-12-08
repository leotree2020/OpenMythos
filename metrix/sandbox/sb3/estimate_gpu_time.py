"""SANDBOX：不是证据

SB3 GPU time and memory estimate (metrix/sandbox/sb3/OWNER_MESSAGE.md, part C item 2; metrix/CLAUDE.md section 12
items 1, 3 and 6). Every number is marked 实测 (measured on the A100 in an earlier run; the source file is printed and
the value is read from it here) or 推算 (derived or assumed; the reasoning is printed). The run totals combine both
and are 推算.

  python metrix/sandbox/sb3/estimate_gpu_time.py --inputs DIR --data DIR [--meta]

--inputs / --data: the SB3 inputs and the prepared data directory (sb3_data.py prepare): the QA items are built from
them (sb3_data.prepare_qa) so that the QA token load of every step is exact. --meta: count the tensors kept for the
backward pass on PyTorch's "meta" device (the pinned config.json, no weight, no memory) for the memory 推算.

Time per run (the operations of sb3_train.run_stage): load (+ base copy for M-KL; + the N state_sha256 check in the
first run; + restore for stage 2) + steps x t_step(recipe, step) + (switch / 6) coarse checks + (s* - switch) per-step
checks + 1 other-batch scoring (REACHED) + the full DEV evaluation + the snapshot (stage 1). t_step is the measured
E2B step (F or A) plus the extras: the plain-text part of A measured as t_A - t_F (N's no-grad pass + theta's pass +
backward over 4 x 128 tokens = 4 units of forward cost; 推算: cost proportional to tokens, backward = 2 forward units);
R-* text: theta's pass + backward = 3 units; each QA item processed alone: R-TQ 3 units over its tokens, plus a fixed
per-item overhead (推算). M-KL (revised loss, the second Owner message of OWNER_MESSAGE.md): its QA input is the D2
context alone (the item's tokens - 1) and its KL is taken at ONE position per item instead of at every position, so
the unit is split (推算): A's text part = 4 x 512 token-units of the passes (unit_pass) + 508 KL positions x KL_POSITION
seconds (the float32 KL of one position over the 151936-token vocabulary with its backward, 推算 from memory traffic,
below); an M-KL QA item = 4 x unit_pass x its context tokens + 1 x KL_POSITION + the per-item overhead. Scenarios of (switch, s*) (推算, from the E2B seed-101 records): EXPECTED (the
baselines' values), SLOW (x 1.5), LATEST (s* = S_max; the longest run that still stops). Then the runs in order with
the 55 / 60-minute rules: a run that would start at >= 55 min is NOT_RUN; a run that would end after 60 min, or whose
evaluation or snapshot at the end would be refused by the x 1.5 rule (start + 1.5 x its time > 60 min), is CUT and every
later run NOT_RUN. (The first evaluation of the session is judged by the default 400 s of sb3_train.DEFAULT_ESTIMATE;
it ends the first run, far from 60 minutes in every scenario.)
"""
import argparse
import json
import math
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
RUNS_DIR = REPO / "metrix" / "e2b" / "results" / "runs"
TRIAL = REPO / "metrix" / "e2b" / "gpu_trial" / "trial_record.json"
SB2_RESULT = REPO / "metrix" / "sandbox" / "sb2" / "results" / "sb2_result.json"
SANDBOX_LABEL = "SANDBOX：不是证据"
SOFT, HARD = 55 * 60, 60 * 60
SAFETY = 1.5                                # sb3_train.SAFETY (the x 1.5 rule of the Guard)
COARSE = 6
S_MAX = {1: 160, 2: 120}
MEASURED, DERIVED = "实测", "推算"
SEEDS = (101, 202, 303)
TEXT_TOKENS = 4 * 128                       # A's 4 anchor documents of a step (511 of 512 documents have 128 tokens)
ITEM_OVERHEAD = 0.02                        # 推算: seconds per QA item processed alone (launches, a weight cast)
REGION_OVERHEAD = 0.01                      # 推算: R-*: the extra autocast region (a second bf16 cast of the weights)
TEXT_KL_POSITIONS = 4 * 127                 # A's KL positions of a step (t >= 2 of 4 documents of 128 tokens)
VOCAB = 151936                              # Qwen3-1.7B (config.json vocab_size)
KL_PASSES = 24                              # 推算: float32 vectors of the vocabulary read or written by one position's KL
                                            # (two casts, two log_softmax, exp, difference, product, sum: ~10 forward;
                                            # ~14 for their backward)
HBM_BYTES_PER_SECOND = 1.5e12               # 推算: effective A100 80GB memory bandwidth for these element-wise kernels
KL_POSITION = KL_PASSES * VOCAB * 4 / HBM_BYTES_PER_SECOND   # 推算: seconds of the KL of one position (~9.7e-6)
VERIFY_N = 20.0                             # 推算: state_sha256 of the loaded model (6.9 GB to the CPU and hashed)
GB = 1e9
PARAMS = 1720574976                         # Qwen3-1.7B (tied embedding counted once; models.py config)

# The runs, their recipe, stage and the E2B seed-101 baseline whose (switch, s*) the EXPECTED scenario takes.
PLAN = (("M-KL-s1", "M-KL", 1, "A-stage1-101"), ("R-TQ-s1", "R-TQ", 1, "F-stage1-101"),
        ("R-T-s1", "R-T", 1, "F-stage1-101"), ("M-KL-s2", "M-KL", 2, "A-seq-101"),
        ("R-TQ-s2", "R-TQ", 2, "F-seq-101"), ("R-T-s2", "R-T", 2, "F-seq-101"))
# Planning costs of the simulated-clock smoke (run_sb3.py --smoke --sim-clock): seconds per operation, rounded up from
# the 实测 / 推算 values this script prints (test_sb3.py checks that each is at least the printed value).
SIM_COSTS = {"load": 8.0, "verify_n": 20.0, "restore": 1.0, "snapshot": 28.0, "step_M-KL": 0.8, "step_R-TQ": 0.7,
             "step_R-T": 0.5, "check_coarse": 17.0, "check_fine": 8.5, "check_other": 8.5, "evaluation": 120.0}


def rel(p):
    return str(Path(p).relative_to(REPO))


def load_json(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def stats(vals):
    return {"n": len(vals), "mean": statistics.mean(vals), "max": max(vals), "min": min(vals)}


def measured():
    """The 实测 constants, each with its source: E2B formal run records (seeds 101, 202, 303), the E2B GPU trial
    record and the SB2 result (all on the A100 80GB PCIe of those runs)."""
    out = {}
    steps = {"F": [], "A": []}
    checks = {"coarse": [], "fine": [], "other": []}
    evals = []
    for arm, keys in (("F", ("F-stage1", "F-seq")), ("A", ("A-stage1", "A-seq"))):
        for k in keys:
            for seed in SEEDS:
                rec = load_json(RUNS_DIR / ("%s-%d.json" % (k, seed)))
                if k.endswith("stage1"):
                    steps[arm] += [e["step_seconds"] for e in rec["log"]]
                for c in rec["checks"]:
                    checks[c["check_kind"]].append(c["event_seconds"])
                if (rec.get("timing") or {}).get("evaluation"):
                    evals.append(rec["timing"]["evaluation"])
    src_runs = "metrix/e2b/results/runs/{F-stage1,A-stage1,F-seq,A-seq}-{101,202,303}.json"
    out["step_F"] = dict(stats(steps["F"]), source="log step_seconds of %s" % src_runs.replace(
        "{F-stage1,A-stage1,F-seq,A-seq}", "F-stage1"))
    out["step_A"] = dict(stats(steps["A"]), source="log step_seconds of %s" % src_runs.replace(
        "{F-stage1,A-stage1,F-seq,A-seq}", "A-stage1"))
    for k, v in checks.items():
        out["check_%s" % k] = dict(stats(v), source="checks event_seconds (check_kind %s) of %s" % (k, src_runs))
    out["evaluation"] = dict(stats(evals), source="timing.evaluation of %s" % src_runs)
    trial = load_json(TRIAL)
    loads = [p["seconds"] for p in trial["parts"] if p["part"] == "base load" and "base copy" not in str(p["arm"])]
    copies = [p["seconds"] for p in trial["parts"] if p["part"] == "base load" and "base copy" in str(p["arm"])]
    out["load"] = dict(stats(loads), source="%s parts 'base load'" % rel(TRIAL))
    out["base_copy"] = dict(stats(copies), source="%s parts 'base load' of '(base copy)'" % rel(TRIAL))
    sb2 = load_json(SB2_RESULT)
    snaps = [r["seconds"]["snapshot"] for r in sb2["runs"] if "snapshot" in (r.get("seconds") or {})]
    rest = [r["seconds"]["restore"] for r in sb2["runs"] if "restore" in (r.get("seconds") or {})]
    out["snapshot"] = dict(stats(snaps), source="%s runs seconds.snapshot (one snapshot per run)" % rel(SB2_RESULT))
    out["restore"] = dict(stats(rest), source="%s runs seconds.restore (one restore per run)" % rel(SB2_RESULT))
    mem = {}
    for p in trial["parts"]:
        m = p.get("memory") or {}
        key = (str(p["arm"]), p["part"])
        if m:
            cur = mem.setdefault(key, {"allocated": 0, "reserved": 0})
            cur["allocated"] = max(cur["allocated"], m["max_memory_allocated"])
            cur["reserved"] = max(cur["reserved"], m["max_memory_reserved"])
    out["memory"] = {"%s / %s" % k: v for k, v in sorted(mem.items())}
    out["memory_source"] = "%s parts memory (CUDA peaks reset before each part)" % rel(TRIAL)
    out["device_total_memory"] = trial["device"]["total_memory"]
    return out


def baseline_schedule(name):
    """(switch, s*) of an E2B formal record."""
    st = load_json(RUNS_DIR / ("%s.json" % name))["stop"]
    return st["switch_step"], st["s_star"]


def qa_lengths(inputs, data):
    """The token count of every QA training sequence and the order (sb3_data.prepare_qa on the prepared data)."""
    sys.path.insert(0, str(HERE))
    import sb3_data as SD
    from metrix_e2b import contract_e2 as CE
    from metrix_e2b import frozen_e2 as FE
    fz = FE.load(SD.REPO_ROOT)
    contract = CE.load(fz)
    tok = SD.load_tokenizer(fz, inputs)
    qa = SD.prepare_qa(fz, tok, contract.v1b.evaluation, inputs, SD.load_rows(data))
    return [len(x["ids"]) for x in qa["seqs"]], qa["order"], qa["info"]


def step_lengths(lengths, order, s):
    n = len(order)
    return [lengths[order[(4 * (s - 1) + i) % n]] for i in range(4)]


def pass_unit(unit):
    """推算: the part of `unit` that is the model passes: A's text part (4 x 512 x unit seconds) less its 508 KL
    positions (KL_POSITION each), per token per forward-cost unit."""
    return (4 * TEXT_TOKENS * unit - TEXT_KL_POSITIONS * KL_POSITION) / (4 * TEXT_TOKENS)


def step_model(m):
    """推算: the seconds of one training step of each recipe as a function of the QA lengths of the step (`lens`: the
    token counts of the step's QA training sequences, context + letter)."""
    t_f, t_a = m["step_F"]["mean"], m["step_A"]["mean"]
    unit = (t_a - t_f) / (4 * TEXT_TOKENS)            # seconds per token per forward-cost unit
    unit_pass = pass_unit(unit)
    text_r = 3 * TEXT_TOKENS * unit + REGION_OVERHEAD

    def step(recipe, lens):
        if recipe == "M-KL":                          # the context alone (n - 1 tokens), the KL at one position
            return t_a + sum(4 * (n - 1) * unit_pass + KL_POSITION + ITEM_OVERHEAD for n in lens)
        if recipe == "R-TQ":
            return t_f + text_r + sum(3 * n * unit + ITEM_OVERHEAD for n in lens)
        return t_f + text_r
    return step, unit


def scenario_rows(kind):
    """(run, recipe, number, switch, s*) of a scenario (推算)."""
    out = []
    for run, recipe, number, base in PLAN:
        sw, ss = baseline_schedule(base)
        if kind == "SLOW":
            sw = min(int(math.ceil(1.5 * sw / COARSE)) * COARSE, S_MAX[number] - COARSE)
            ss = min(int(math.ceil(1.5 * ss)), S_MAX[number])
        elif kind == "LATEST":
            ss = S_MAX[number]
        out.append((run, recipe, number, sw, ss, base))
    return out


def run_seconds(m, step, row, lengths, order, first):
    run, recipe, number, sw, ss, _ = row
    lens = [step_lengths(lengths, order, s) for s in range(1, ss + 1)] if order else [[125] * 4] * ss
    out = {"load": m["load"]["max"] + (m["base_copy"]["max"] if recipe == "M-KL" else 0.0)
           + (VERIFY_N if first else 0.0) + (m["restore"]["max"] if number == 2 else 0.0),
           "steps": sum(step(recipe, x) for x in lens),
           "coarse": (sw // COARSE) * m["check_coarse"]["mean"],
           "fine": (ss - sw) * m["check_fine"]["mean"],
           "other": m["check_other"]["mean"],
           "evaluation": m["evaluation"]["mean"],
           "snapshot": m["snapshot"]["max"] if number == 1 else 0.0}
    out["total"] = sum(out.values())
    return out


def schedule(totals):
    """[(run, status, start min, end min, minutes)] with the 55 / 60-minute rules; `totals`: [(run, run_seconds
    dict)]. A run is CUT when it would end after 60 minutes, or when its last operations would be refused by the x 1.5
    rule of sb3_train.Guard (an operation does not start when its start + 1.5 x the largest time of its kind so far
    > 60 minutes; the evaluation and the snapshot at the end of the run, taken at their run_seconds values). After a
    CUT every later run is NOT_RUN."""
    t, out, stopped = 0.0, [], False
    for run, r in totals:
        sec = r["total"]
        if stopped or t >= SOFT:
            out.append((run, "NOT_RUN", None, None, sec / 60))
            stopped = True
            continue
        end = t + sec
        eval_start = end - r["snapshot"] - r["evaluation"]
        snap_start = end - r["snapshot"]
        refused = (eval_start + SAFETY * r["evaluation"] > HARD or
                   (r["snapshot"] and snap_start + SAFETY * r["snapshot"] > HARD))
        if end > HARD or refused:
            out.append((run, "CUT" if end > HARD else "CUT (x 1.5)", t / 60,
                        min(end, HARD) / 60 if end > HARD else eval_start / 60, sec / 60))
            t, stopped = HARD, True
            continue
        out.append((run, "DONE", t / 60, end / 60, sec / 60))
        t = end
    return out


def meta_counts(inputs, shapes):
    """GB kept for the backward pass by theta's forward pass over a batch of each shape (b, L) and by the loss part
    (KL or CE over every position: "kl"; the KL of the last position only, M-KL's KL_ans: "kl_last"), on the meta
    device: the pinned config.json, float32 and bfloat16 parameters (the activations of the bf16 autocast run lie
    between the two; parameters themselves excluded)."""
    import torch
    from transformers import AutoConfig, AutoModelForCausalLM
    cfg = AutoConfig.from_pretrained(str(Path(inputs) / "qwen_model"), local_files_only=True)
    out = {}
    for dtype in (torch.float32, torch.bfloat16):
        with torch.device("meta"):
            model = AutoModelForCausalLM.from_config(cfg, dtype=dtype, attn_implementation="eager")
        pids = {id(p) for p in model.parameters()}
        for b, length in shapes:
            saved = []

            def pack(t):
                if id(t) not in pids and not (t._base is not None and id(t._base) in pids):
                    saved.append(t.numel() * t.element_size())
                return t
            ids = torch.zeros((b, length), dtype=torch.long, device="meta")
            with torch.autograd.graph.saved_tensors_hooks(pack, lambda t: t):
                lt = model(input_ids=ids, attention_mask=torch.ones_like(ids)).logits
                act = sum(saved)
                lb = torch.empty_like(lt).detach()
                a = torch.log_softmax(lt[:, :-1].float(), -1)
                c = torch.log_softmax(lb[:, :-1].float(), -1)
                (c.exp() * (c - a)).sum(-1)
                kl_all = sum(saved) - act
                a1 = torch.log_softmax(lt[0, -1].float(), -1)
                c1 = torch.log_softmax(lb[0, -1].float(), -1)
                (c1.exp() * (c1 - a1)).sum()
                kl_last = sum(saved) - act - kl_all
            out[(str(dtype).split(".")[-1], b, length)] = {"activations": act / GB, "kl": kl_all / GB,
                                                           "kl_last": kl_last / GB}
    return out


def memory_lines(m, meta, max_len):
    """推算 of the peak per recipe from the 实测 A and F peaks plus the extras (see the printed reasoning)."""
    w = PARAMS * 4 / GB
    cast = PARAMS * 2 / GB
    a_step, f_step = m["memory"]["trial-A-stage1 / training step"], m["memory"]["trial-F-stage1 / training step"]
    a_eval, f_eval = m["memory"]["trial-A-stage1 / full DEV evaluation"], m["memory"]["trial-F-stage1 / full DEV evaluation"]
    lines = ["memory (GB; device total %.1f GB, the 0.80 line %.1f GB):" % (
        m["device_total_memory"] / GB, 0.8 * m["device_total_memory"] / GB),
        "  实测 A training step: allocated %.2f, reserved %.2f; F training step: allocated %.2f, reserved %.2f" % (
            a_step["allocated"] / GB, a_step["reserved"] / GB, f_step["allocated"] / GB, f_step["reserved"] / GB),
        "  实测 full DEV evaluation: A allocated %.2f, reserved %.2f; F allocated %.2f, reserved %.2f (%s)" % (
            a_eval["allocated"] / GB, a_eval["reserved"] / GB, f_eval["allocated"] / GB, f_eval["reserved"] / GB,
            m["memory_source"]),
        "  推算 fixed tensors: weights %.2f, gradients %.2f, AdamW state %.2f, N's copy (M-KL) %.2f, one bf16 cast of "
        "the weights per autocast region with gradients %.2f" % (w, w, 2 * w, w, cast)]
    if meta:
        def rng(b, length, part):
            return meta[("float32", b, length)][part], meta[("bfloat16", b, length)][part]
        c_len = max_len - 1                      # M-KL: the longest D2 context (the sequence without the letter)
        lines.append("  推算 (meta-device count, bf16..fp32 bounds) kept for backward by theta's pass: facts 8x24 "
                     "%.2f..%.2f; text 4x128 %.2f..%.2f (+ KL / CE %.2f); one QA item 1x%d (R-TQ) %.2f..%.2f; one "
                     "D2 context 1x%d (M-KL) %.2f..%.2f (+ KL of its last position %.4f)" % (
                         rng(8, 24, "activations")[1], rng(8, 24, "activations")[0],
                         rng(4, 128, "activations")[1], rng(4, 128, "activations")[0], rng(4, 128, "kl")[0], max_len,
                         rng(1, max_len, "activations")[1], rng(1, max_len, "activations")[0], c_len,
                         rng(1, c_len, "activations")[1], rng(1, c_len, "activations")[0],
                         rng(1, c_len, "kl_last")[0]))
        q_lo, q_hi = rng(1, max_len, "activations")[1], rng(1, max_len, "activations")[0]
        c_lo, c_hi = rng(1, c_len, "activations")[1], rng(1, c_len, "activations")[0]
        c_kl = rng(1, c_len, "kl_last")[0]
        logits = 2 * c_len * VOCAB * 2 / GB      # the bf16 logits of N's and theta's passes over the context (whole)
        t_lo, t_hi = rng(4, 128, "activations")[1], rng(4, 128, "activations")[0]
        t_ce = rng(4, 128, "kl")[0]
        mkl2 = (4 * w + w + cast + c_lo + c_kl + logits, 4 * w + w + cast + c_hi + c_kl + logits)
        f_lo, f_hi = rng(8, 24, "activations")[1], rng(8, 24, "activations")[0]
        r1 = (4 * w + 2 * cast + f_lo + t_lo + 2 * t_ce, 4 * w + 2 * cast + f_hi + t_hi + 2 * t_ce)
        lines += [
            "  M-KL phase 1 (facts + A's text KL, one graph) is A's step: 实测 A step reserved %.2f" % (
                a_step["reserved"] / GB),
            "  M-KL phase 2, the longest D2 context alone (%d tokens; the KL of one position): weights + gradients + "
            "AdamW + N's copy + one cast + its activations + KL kept + the two bf16 logits %.2f = %.1f..%.1f allocated "
            "(推算) < A's 实测 step allocated %.2f" % (c_len, logits, mkl2[0], mkl2[1], a_step["allocated"] / GB),
            "  M-KL full DEV evaluation: the same live tensors as A's: 实测 A reserved %.2f" % (a_eval["reserved"] / GB),
            "  R-TQ / R-T phase 1 (facts + text CE; previous gradients still held in the forward pass, as E2B): "
            "weights + AdamW + previous gradients + 2 casts + facts + text activations + CE kept + transient "
            "= %.1f..%.1f allocated (推算; F's opt-step peak 实测 %.2f)" % (r1[0], r1[1], f_step["allocated"] / GB),
            "  R-TQ phase 2, the longest QA item alone: weights + gradients + AdamW + one cast + %.1f..%.1f = "
            "%.1f..%.1f allocated (推算)" % (q_lo, q_hi, 4 * w + cast + q_lo, 4 * w + cast + q_hi),
            "  R-* full DEV evaluation: as F's: 实测 F reserved %.2f" % (f_eval["reserved"] / GB),
            "  => largest expected reserved: M-KL's evaluation %.1f GB (实测 for A, the same tensors), below the 0.80 "
            "line %.1f GB" % (a_eval["reserved"] / GB, 0.8 * m["device_total_memory"] / GB)]
    return lines


def main(argv=None):
    ap = argparse.ArgumentParser(prog="estimate_gpu_time.py")
    ap.add_argument("--inputs")
    ap.add_argument("--data")
    ap.add_argument("--meta", action="store_true")
    a = ap.parse_args(argv)
    sys.path.insert(0, str(HERE))
    import sb3_data as SD
    SD.install_test_guard()
    print(SANDBOX_LABEL)
    print("SB3 GPU time and memory estimate (OWNER_MESSAGE.md part C item 2)")
    m = measured()
    print("实测 constants (seconds):")
    for k in ("load", "base_copy", "restore", "snapshot", "step_F", "step_A", "check_coarse", "check_fine",
              "check_other", "evaluation"):
        v = m[k]
        print("  %-12s n %3d mean %8.3f max %8.3f min %8.3f  %s: %s" % (k, v["n"], v["mean"], v["max"], v["min"],
                                                                      MEASURED, v["source"]))
    step, unit = step_model(m)
    print("推算 step model: unit = (t_A - t_F) / (4 x %d tokens) = %.3e s per token per forward unit (A's text part: "
          "N's pass 1 + theta's pass 1 + backward 2); R-TQ = t_F + text (3 units x %d tokens + %.2f s) + sum over its "
          "4 QA items of (3 units x tokens + %.2f s); R-T = t_F + text; t_A, t_F = the 实测 means; the N state_sha256 "
          "check %.0f s (推算)" % (TEXT_TOKENS, unit, TEXT_TOKENS, REGION_OVERHEAD, ITEM_OVERHEAD, VERIFY_N))
    print("推算 M-KL (revised: KL_text = A's KL over the 4 documents; KL_ans = the KL at ONE position of each QA item, "
          "its input the D2 context alone): KL_POSITION = %d passes x %d x 4 bytes / %.1e B/s = %.2e s per KL position "
          "(memory-traffic 推算, not measured); unit_pass = (4 x %d x unit - %d x KL_POSITION) / (4 x %d) = %.3e s; "
          "M-KL = t_A + sum over its 4 QA items of (4 x unit_pass x (tokens - 1) + 1 x KL_POSITION + %.2f s)" % (
              KL_PASSES, VOCAB, HBM_BYTES_PER_SECOND, KL_POSITION, TEXT_TOKENS, TEXT_KL_POSITIONS, TEXT_TOKENS,
              pass_unit(unit), ITEM_OVERHEAD))
    lengths, order, info = (None, None, None)
    if a.inputs and a.data:
        lengths, order, info = qa_lengths(a.inputs, a.data)
        per = [sum(step_lengths(lengths, order, s)) for s in range(1, 161)]
        print("QA items: %d (source sha256 %s); QA tokens per step over steps 1-160 (exact): mean %.1f, max %d "
              "(step %d), min %d; longest item %d tokens" % (
                  len(lengths), info["source_sha256"], statistics.mean(per), max(per), per.index(max(per)) + 1,
                  min(per), max(lengths)))
        print("  KL positions of an M-KL step: %d (text) + 4 (one per QA item) = %d; before the revision %d + the QA "
              "tokens - 4: mean %.1f, max %d (steps 1-160, exact)" % (
                  TEXT_KL_POSITIONS, TEXT_KL_POSITIONS + 4, TEXT_KL_POSITIONS, TEXT_KL_POSITIONS + statistics.mean(per) - 4,
                  TEXT_KL_POSITIONS + max(per) - 4))
        for r in ("M-KL", "R-TQ", "R-T"):
            vals = [step(r, step_lengths(lengths, order, s)) for s in range(1, 161)]
            print("  推算 t_step %-5s mean %.3f s, max %.3f s (steps 1-160)" % (r, statistics.mean(vals), max(vals)))
    else:
        print("(no --inputs / --data: QA items taken as 4 x 125 tokens per step)")
    print("planning costs of the simulated-clock smoke: %s" % json.dumps(SIM_COSTS, sort_keys=True))
    print()
    for kind in ("EXPECTED", "SLOW", "LATEST"):
        rows = scenario_rows(kind)
        print("%s (推算: (switch, s*) %s):" % (kind, {
            "EXPECTED": "of the E2B seed-101 baseline of the same configuration and stage",
            "SLOW": "the baseline's x 1.5, rounded up (switch to a coarse step)",
            "LATEST": "the baseline's switch, s* = S_max (the longest run that still stops)"}[kind]))
        print("  %-8s %6s %4s %4s | %6s %7s %7s %7s %6s %6s %6s | %7s" % (
            "run", "base", "sw", "s*", "load+", "steps", "coarse", "fine", "other", "eval", "snap", "minutes"))
        totals = []
        for i, row in enumerate(rows):
            r = run_seconds(m, step, row, lengths, order, first=i == 0)
            totals.append((row[0], r))
            print("  %-8s %6s %4d %4d | %6.1f %7.1f %7.1f %7.1f %6.1f %6.1f %6.1f | %7.2f" % (
                row[0], row[5].split("-")[0], row[3], row[4], r["load"], r["steps"], r["coarse"], r["fine"],
                r["other"], r["evaluation"], r["snapshot"], r["total"] / 60))
        print("  all six runs: %.1f min (推算; without the 55 / 60-minute rules)" % (sum(r["total"] for _, r in totals) / 60))
        sch = schedule(totals)
        for name, status, t0, t1, mins in sch:
            print("    %-8s %-8s %s  (run alone %.1f min)" % (
                name, status, "—" if t0 is None else "%5.1f -> %5.1f min" % (t0, t1), mins))
        lost = [n for n, s, _, _, _ in sch if s != "DONE"]
        print("  runs not finished: %s" % (", ".join(lost) if lost else "none"))
        print()
    meta = None
    if a.meta and a.inputs:
        max_len = max(lengths) if lengths else 553
        meta = meta_counts(a.inputs, [(8, 24), (4, 128), (1, max_len), (1, max_len - 1)])
    for line in memory_lines(m, meta, max(lengths) if lengths else 553):
        print(line)
    print("host memory (推算): three stage-1 snapshots can coexist in CPU memory (M-KL-s1 is kept until M-KL-s2 "
          "starts): 3 x %.1f GB = %.1f GB of free RAM needed, plus the data and the process" % (
              PARAMS * 4 / GB, 3 * PARAMS * 4 / GB))
    return 0


if __name__ == "__main__":
    sys.exit(main())
