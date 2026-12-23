"""SANDBOX：不是证据

SB4 GPU-time estimate (metrix/sandbox/sb4/OWNER_MESSAGE.md part C item 1; metrix/CLAUDE.md section 12 items 1, 3, 6):
the GPU seconds of every operation of run_sb4.py in three cases, each value marked 实测 (measured; the record it comes
from) or 推算 (derived; the basis), the sum per model, and a replay of the run's time rules (no model starts at 55
minutes or later; no operation starts that would end after 60 minutes by 1.5 x the largest time of its kind so far, the
first estimates of sb4_limits.SB4_FIRST_ESTIMATE before that) that shows what would not finish, and the largest GSM8K /
IFEval item counts that would finish in the slowest case (a suggestion only; the counts of the run are not changed).

Measured (A100 80GB PCIe, E2B formal and SB3 records, read only): the training steps (F: E2B F-stage1-101, A: E2B
A-stage1-101, R-T: SB3 R-T-s1; mean and largest step), the full DEV evaluation (E2B F-stage1-101 / A-stage1-101
timing.evaluation, the six evaluations of the E2B GPU trial, SB3's five), the model load (SB3 per run; the E2B trial's
first load), state_sha256 of a loaded model (SB3 verify_n), the base copy of A (the E2B trial's base copy load).
Derived (no measurement of these computations on the A100 exists):
- D2-style scoring (item 1 diagnosis, item 2 methods, D2'): forward FLOPs 2 x PARAMS x padded tokens (batches of 32,
  right padding, sb4_eval.SCORE_BATCH) at the A100's FP32 peak (19.5 TFLOPS; TF32 is off, E2B's determinism) x 0.85
  (EXPECTED) / 0.70 (SLOW); LATEST: the measured full DEV evaluation scaled by the padded tokens (that evaluation
  contains exactly method 1's D2 scoring of the 700 items, so 700 items of method 1 take less than it: a measured upper
  bound).
- Generation (GSM8K, IFEval; evaluate.greedy_generate, batches of 32, float32, key-value cache): per batch one prefill
  (2 x PARAMS x 32 x the longest context of the batch at the FP32 peak x 0.70) and 511 decode steps (each batch is
  assumed to run to the 512-token limit: an upper side, a batch ends when its longest answer stops) of DECODE_STEP
  seconds: EXPECTED 0.035, SLOW 0.060, LATEST 0.100. Basis of 0.035 s (推算): per step the float32 weights are read
  once (6.9 GB at about 1.5 TB/s: 4.6 ms), the key-value cache is copied by the cache concatenation and by repeat_kv of
  the eager attention (about 2 x 0.23 MB per token and sequence, up to 32 x 800 tokens: up to about 12 ms), and about
  1,100 small kernels are launched from Python (28 layers x about 40; at about 10 us each: about 11 ms) plus the Python
  overhead of the model code. SLOW and LATEST are 1.7x and 2.9x of it (launch overhead and the Python model code are
  the least certain part). There is no measured decode time of this model on the A100: the E2B GPU trial's TEST-code
  path has no generation part and the v1b trial's EM total is not separable.
Memory (section 12 item 3; GPU paths that SB4 adds: the D2-style scoring of methods 2-4, the generation): 推算 per path
from the model's shape (qwen_model/config.json), float32, batches of 32, eager attention: the resident model (the
measured peak of SB3's model load, an upper side of the weights alone) plus the largest tensors alive at once.
Scoring: the full logits of the batch (32 x longest context x vocabulary), the attention weights of one layer and their
softmax (2 x 32 x heads x longest^2), the MLP intermediates (3 x 32 x longest x intermediate size). Generation: the
key-value cache at the last step (32 x (longest context + 511) x layers x 2 x key-value heads x head size) plus the
larger of the prefill's full logits / attention / MLP and a decode step's repeat_kv copy of one layer (2 x 32 x heads
x tokens x head size) and its cache concatenation (2 x 32 x key-value heads x tokens x head size). Compared with the
memory rule's line (0.80 of the device, SB3's A100) and with SB3's measured peaks of the full DEV evaluation (it holds
method 1's D2 scoring) and of the training steps (R-T: SB3 R-T; A: SB3 M-KL, whose stage-1 backward is A's loss and
which adds one more item per step, an upper side; F: R-T without its text items, below R-T).

  python metrix/sandbox/sb4/sb4_estimate.py --inputs DIR [--data DIR]
--inputs: the pinned tokenizer (qwen_model/) and the new SB4 inputs (GSM8K, IFEval) for the generation context lengths;
--data: E2B's generated non-TEST files, to recount the D2 tokens of the four methods (else D2_TOKENS below, counted on
the CPU with the pinned tokenizer).
"""
import argparse
import json
import statistics
import sys
from pathlib import Path

import sb4_data as SD
import sb4_eval as EV
import sb4_limits as LM

RUNS_DIR = SD.E2B_RESULTS / "runs"
TRIAL = SD.REPO_ROOT / "metrix" / "e2b" / "gpu_trial" / "trial_record.json"
SB3_RESULT = SD.SB3_DIR / "results" / "sb3_result.json"
PARAMS = 1720574976                         # Qwen3-1.7B (tied embedding counted once; the E2B records' trainable)
FP32_PEAK = 19.5e12                         # A100 FP32 (no TF32) peak FLOP/s (NVIDIA data sheet)
EFFICIENCY = {"EXPECTED": 0.85, "SLOW": 0.70, "LATEST": 0.70}
DECODE_STEP = {"EXPECTED": 0.035, "SLOW": 0.060, "LATEST": 0.100}
CASES = ("EXPECTED", "SLOW", "LATEST")
# Padded tokens (batches of 32, right padding) of the D2 DEV contexts of each method: (all 700 items, first 200 items);
# counted on the CPU with the pinned tokenizer over d2_dev.jsonl (sb4_eval.method_context; --data recounts them).
D2_TOKENS = {"F1": (303116, 91496), "chat-first": (301016, 90896), "chat-only": (315176, 94960),
             "plain": (295576, 89360)}
# Longest D2 DEV context of each method (tokens, all 700 items; --data recounts them).
D2_LONGEST = {"F1": 774, "chat-first": 771, "chat-only": 791, "plain": 763}
STEPS = {"F": 65, "A": 52, "R-T": 90}       # run_sb4.MODELS (checked there against the records)
STEP_KIND = {"F": "step_none", "A": "step_A-text-only", "R-T": "step_R-T"}
GSM8K_N, IFEVAL_N = SD.GSM8K_N, SD.IFEVAL_N
# The simulated clock of the time-limit smokes (run_sb4.py --sim-clock): seconds per operation (LATEST rounded up;
# soft: the generation batches at 65 s, so that A ends after 55 minutes). The smoke's operation counts are the A100's
# (7 GSM8K and 5 IFEval batches, 4 method scorings, D2' selected by the smoke design); the expected outcome of each is
# replayed by simulate() (test_sb4.py).
SIM_COSTS = {"hard": {"load": 5.0, "verify_n": 14.0, "base_copy": 3.0, "state_sha": 14.0, "step_none": 1.0,
                      "step_A-text-only": 1.0, "step_R-T": 0.7, "evaluation": 116.0, "d2_diag": 116.0, "a2": 37.0,
                      "d2prime": 121.0, "gen_gsm8k": 54.0, "gen_ifeval": 54.0}}
SIM_COSTS["soft"] = dict(SIM_COSTS["hard"], gen_gsm8k=65.0, gen_ifeval=65.0)
SIM_EXPECT = {"hard": {"N": "DONE", "F": "DONE", "A": "DONE", "R-T": "CUT"},
              "soft": {"N": "DONE", "F": "DONE", "A": "DONE", "R-T": "NOT_RUN"}}


def rel(p):
    return str(Path(p).relative_to(SD.REPO_ROOT))


def load_json(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def measured():
    """The measured values (seconds) and their sources."""
    out, src = {}, {}
    for name, run in (("F", "F-stage1-101"), ("A", "A-stage1-101")):
        rec = load_json(RUNS_DIR / ("%s.json" % run))
        sec = [e["step_seconds"] for e in rec["log"]]
        out["step_%s" % name] = {"mean": statistics.fmean(sec), "max": max(sec)}
        out.setdefault("evaluation", []).append(rec["timing"]["evaluation"])
        src["step_%s" % name] = "%s log step_seconds (%d steps)" % (rel(RUNS_DIR / ("%s.json" % run)), len(sec))
    sb3 = load_json(SB3_RESULT)
    rt = next(r for r in sb3["runs"] if r["run"] == "R-T-s1")
    sec = [e["step_seconds"] for e in rt["log"]]
    out["step_R-T"] = {"mean": statistics.fmean(sec), "max": max(sec)}
    src["step_R-T"] = "%s R-T-s1 log step_seconds (%d steps)" % (rel(SB3_RESULT), len(sec))
    loads = [r["seconds"]["load"] for r in sb3["runs"] if r.get("seconds", {}).get("load")]
    out["evaluation"] += [r["seconds"]["evaluation"] for r in sb3["runs"] if r.get("seconds", {}).get("evaluation")]
    verify = [r["seconds"]["verify_n"] for r in sb3["runs"] if r.get("seconds", {}).get("verify_n")]
    trial = load_json(TRIAL)
    tr_eval = [p["seconds"] for p in trial["parts"] if p["part"] == "full DEV evaluation"]
    tr_load = [p["seconds"] for p in trial["parts"] if p["part"] == "base load" and "(base copy)" not in str(p["arm"])]
    tr_copy = [p["seconds"] for p in trial["parts"] if p["part"] == "base load" and "(base copy)" in str(p["arm"])]
    out["evaluation"] += tr_eval
    ev = out.pop("evaluation")
    out["evaluation"] = {"mean": statistics.fmean(ev), "max": max(ev), "n": len(ev)}
    src["evaluation"] = ("E2B F-stage1-101 / A-stage1-101 timing.evaluation, %s full DEV evaluation (%d), %s "
                         "seconds.evaluation (%d)" % (rel(TRIAL), len(tr_eval), rel(SB3_RESULT), len(ev) - 2 -
                                                     len(tr_eval)))
    lo = loads + tr_load
    out["load"] = {"mean": statistics.fmean(lo), "max": max(lo)}
    src["load"] = "%s seconds.load (%d runs), %s base load (%d)" % (rel(SB3_RESULT), len(loads), rel(TRIAL),
                                                                     len(tr_load))
    out["verify_n"] = {"mean": statistics.fmean(verify), "max": max(verify)}
    src["verify_n"] = "%s seconds.verify_n (state_sha256 of the loaded model)" % rel(SB3_RESULT)
    out["state_sha"] = dict(out["verify_n"])
    src["state_sha"] = src["verify_n"] + " (the same computation)"
    out["base_copy"] = {"mean": statistics.fmean(tr_copy), "max": max(tr_copy)}
    src["base_copy"] = "%s base load of A's base copy (%d; a load from disk, an upper side of the copy)" % (
        rel(TRIAL), len(tr_copy))
    return out, src


# ------------------------------------------------------------------------------------------------ token counts

def padded_tokens(lengths, batch):
    return sum(len(c) * max(c) for c in (lengths[i:i + batch] for i in range(0, len(lengths), batch)))


def gen_batches(lengths, batch=EV.GEN_BATCH):
    """[(sequences, longest context)] of the generation batches, in order."""
    return [(len(c), max(c)) for c in (lengths[i:i + batch] for i in range(0, len(lengths), batch))]


def context_lengths(inputs):
    from metrix_e2b import frozen_e2 as FE
    import sb3_data as SD3
    fz = FE.load(SD.REPO_ROOT)
    tok = SD3.load_tokenizer(fz, inputs)
    g = [len(EV.gsm8k_context(tok, r)) for r in SD.gsm8k_sample(SD.read_gsm8k(inputs))]
    f = [len(EV.ifeval_context(tok, r)) for r in SD.ifeval_sample(SD.read_ifeval(inputs))]
    return {"gsm8k": g, "ifeval": f}, fz, tok


def d2_tokens(data, fz, tok):
    """(D2_TOKENS, D2_LONGEST) recounted from <data>/d2_dev.jsonl."""
    from metrix_e2b import contract_e2 as CE
    ev = CE.load(fz).v1b.evaluation
    dp = EV.d2_params(fz)
    items = [json.loads(x) for x in (Path(data) / "d2_dev.jsonl").read_text(encoding="utf-8").splitlines() if x]
    out, longest = {}, {}
    for m in EV.METHODS:
        lens = [len(EV.method_context(m, tok, it["prompt"], ev, dp)) for it in items]
        out[m.name] = (padded_tokens(lens, EV.SCORE_BATCH), padded_tokens(lens[:EV.A2_ITEMS], EV.SCORE_BATCH))
        longest[m.name] = max(lens)
    return out, longest


# ------------------------------------------------------------------------------------------------ memory

GB = 1e9


def measured_memory():
    """SB3's measured peaks (bytes): device total, model load, full DEV evaluation, training steps."""
    sb3 = load_json(SB3_RESULT)
    pk = sb3["memory_peaks"]
    return {"total": sb3["device"]["total_memory"], "device": sb3["device"]["name"],
            "load": pk["load"]["max_memory_allocated"], "evaluation": pk["evaluation"]["max_memory_allocated"],
            "evaluation_reserved": pk["evaluation"]["max_memory_reserved"],
            "step_R-T": pk["step_R-T"]["max_memory_allocated"], "step_M-KL": pk["step_M-KL"]["max_memory_allocated"]}


def memory_paths(cfg, lengths, d2long, batch=EV.SCORE_BATCH, new=EV.MAX_NEW_TOKENS):
    """{path: (largest tensors alive at once in bytes, what)} for SB4's new GPU paths (module docstring), without the
    resident model."""
    L, H, K, D = cfg["num_hidden_layers"], cfg["num_attention_heads"], cfg["num_key_value_heads"], cfg["head_dim"]
    V, I, f = cfg["vocab_size"], cfg["intermediate_size"], 4

    def forward(n):                             # one forward of `batch` sequences of n tokens
        return {"logits": batch * n * V * f, "attention": 2 * batch * H * n * n * f, "mlp": 3 * batch * n * I * f}
    out = {}
    for name, n in sorted(d2long.items()):
        parts = forward(n)
        out["scoring %s (longest %d)" % (name, n)] = (sum(parts.values()), parts)
    for k in ("gsm8k", "ifeval"):
        n = max(lengths[k])
        t = n + new - 1
        cache = batch * t * L * 2 * K * D * f
        pre = forward(n)
        dec = {"repeat_kv": 2 * batch * H * t * D * f, "cache_cat": 2 * batch * K * t * D * f,
               "logits": batch * V * f}
        parts = {"kv_cache": cache, "prefill" if sum(pre.values()) >= sum(dec.values()) else "decode_step":
                 max(sum(pre.values()), sum(dec.values()))}
        out["generation %s (longest context %d, cache %d tokens)" % (k, n, t)] = (sum(parts.values()), parts)
    return out


# ------------------------------------------------------------------------------------------------ costs

def flops_seconds(tokens, case):
    return 2.0 * PARAMS * tokens / (FP32_PEAK * EFFICIENCY[case])


def scoring_seconds(tokens, case, m):
    """D2-style scoring of `tokens` padded tokens (module docstring)."""
    if case == "LATEST":
        return m["evaluation"]["max"] * tokens / D2_TOKENS["F1"][0]
    return flops_seconds(tokens, case)


def gen_seconds(batches, case):
    """[seconds of each generation batch] (module docstring)."""
    return [flops_seconds(n * longest, "SLOW") + (EV.MAX_NEW_TOKENS - 1) * DECODE_STEP[case]
            for n, longest in batches]


def model_ops(case, m, lengths, d2tok=None, gsm8k_n=GSM8K_N, ifeval_n=IFEVAL_N):
    """{model: [(kind, seconds, basis)]} in run_sb4.py's order."""
    d2tok = d2tok or D2_TOKENS
    pick = "mean" if case == "EXPECTED" else "max"
    gb = gen_batches(lengths["gsm8k"][:gsm8k_n])
    ib = gen_batches(lengths["ifeval"][:ifeval_n])
    gen = [("gen_gsm8k", s, "推算 (decode step %.3f s)" % DECODE_STEP[case]) for s in gen_seconds(gb, case)] + [
        ("gen_ifeval", s, "推算 (decode step %.3f s)" % DECODE_STEP[case]) for s in gen_seconds(ib, case)]
    d2p = max(v[0] for k, v in d2tok.items() if k != "F1")
    score_basis = "推算 (FP32 FLOPs)" if case != "LATEST" else "实测上界 (the full DEV evaluation, by tokens)"
    common = [("evaluation", m["evaluation"][pick], "实测"),
              ("d2prime", scoring_seconds(max(d2p, d2tok["F1"][0]), case, m), score_basis)] + gen
    ops = {"N": [("load", m["load"][pick], "实测"), ("verify_n", m["verify_n"][pick], "实测"),
                 ("d2_diag", scoring_seconds(d2tok["F1"][0], case, m), score_basis)] +
                [("a2", scoring_seconds(d2tok[x.name][1], case, m), score_basis) for x in EV.METHODS] +
                [common[1], common[0]] + gen}
    for name in ("F", "A", "R-T"):
        st = m["step_%s" % name][pick]
        ops[name] = ([("load", m["load"][pick], "实测")] +
                     ([("base_copy", m["base_copy"][pick], "实测")] if name == "A" else []) +
                     [(STEP_KIND[name], st, "实测")] * STEPS[name] +
                     [("state_sha", m["state_sha"][pick], "实测")] + common)
    return ops


# ------------------------------------------------------------------------------------------------ the time rules

def simulate(ops, first=LM.SB4_FIRST_ESTIMATE, soft=LM.SOFT_SECONDS, hard=LM.HARD_SECONDS, safety=LM.SAFETY,
             order=("N", "F", "A", "R-T")):
    """Replay of run_sb4.py's time rules over {model: [(kind, seconds, ...)]}. Returns ([{model, status, end_clock,
    done_ops, stop}], the clock at the end)."""
    t, largest, rows, stopped = 0.0, {}, [], None
    for name in order:
        if stopped is None and t >= soft:
            stopped = "GPU clock %.0f s >= %d s before %s: no new model" % (t, soft, name)
        if stopped is not None:
            rows.append({"model": name, "status": "NOT_RUN", "end_clock": t, "done_ops": 0, "stop": stopped})
            continue
        status, done, stop = "DONE", 0, None
        for kind, sec, *_ in ops[name]:
            est = safety * largest[kind] if kind in largest else first[kind]
            if t + est > hard:
                status, stop = "CUT", "%s not started at %.0f s (+ %.0f s > %d s)" % (kind, t, est, hard)
                break
            t += sec
            largest[kind] = max(largest.get(kind, 0.0), sec)
            done += 1
            if t > hard:
                status, stop = "CUT", "%s ended at %.0f s > %d s" % (kind, t, hard)
                break
        if status == "CUT":
            stopped = "time limit during %s" % name
        rows.append({"model": name, "status": status, "end_clock": t, "done_ops": done, "stop": stop})
    return rows, t


def sim_ops(costs, gsm8k_batches=7, ifeval_batches=5, d2prime=True):
    """The operations of the simulated-clock smoke (per-kind constant costs; the A100's operation counts)."""
    gen = [("gen_gsm8k", costs["gen_gsm8k"])] * gsm8k_batches + [("gen_ifeval", costs["gen_ifeval"])] * ifeval_batches
    tail = [("evaluation", costs["evaluation"])] + ([("d2prime", costs["d2prime"])] if d2prime else []) + gen
    ops = {"N": [("load", costs["load"]), ("verify_n", costs["verify_n"]), ("d2_diag", costs["d2_diag"])] +
           [("a2", costs["a2"])] * len(EV.METHODS) + ([("d2prime", costs["d2prime"])] if d2prime else []) +
           [("evaluation", costs["evaluation"])] + gen}
    for name in ("F", "A", "R-T"):
        ops[name] = ([("load", costs["load"])] + ([("base_copy", costs["base_copy"])] if name == "A" else []) +
                     [(STEP_KIND[name], costs[STEP_KIND[name]])] * STEPS[name] +
                     [("state_sha", costs["state_sha"])] + tail)
    return ops


def suggest(case, m, lengths, d2tok=None):
    """The largest (GSM8K, IFEval) counts (multiples of 32, at most the run's) with which every model finishes in
    `case`; ties by the larger total."""
    best = None
    for g in range(GSM8K_N, 0, -1):
        if g % EV.GEN_BATCH and g != GSM8K_N:
            continue
        for i in range(IFEVAL_N, 0, -1):
            if i % EV.GEN_BATCH and i != IFEVAL_N:
                continue
            rows, _ = simulate(model_ops(case, m, lengths, d2tok, g, i))
            if all(r["status"] == "DONE" for r in rows) and (best is None or g + i > best[0] + best[1]):
                best = (g, i)
    return best


# ------------------------------------------------------------------------------------------------ main

def main(argv=None):
    ap = argparse.ArgumentParser(prog="sb4_estimate.py")
    ap.add_argument("--inputs", required=True)
    ap.add_argument("--data")
    a = ap.parse_args(argv)
    SD.install_test_guard()
    print(SD.SANDBOX_LABEL)
    m, src = measured()
    lengths, fz, tok = context_lengths(a.inputs)
    d2tok, d2long = d2_tokens(a.data, fz, tok) if a.data else (D2_TOKENS, D2_LONGEST)
    print("实测 (measured):")
    for k in sorted(m):
        print("  %-12s %s  <- %s" % (k, ", ".join("%s %.3f" % (x, v) for x, v in m[k].items() if x != "n"), src[k]))
    print("D2 padded tokens (700 / first 200)%s: %s" % (" recounted from --data" if a.data else " (D2_TOKENS)",
                                                       json.dumps(d2tok)))
    if a.data and d2tok != D2_TOKENS:
        print("  NOTE: differs from D2_TOKENS")
    print("D2 longest context (tokens)%s: %s" % (" recounted from --data" if a.data else " (D2_LONGEST)",
                                                 json.dumps(d2long)))
    if a.data and d2long != D2_LONGEST:
        print("  NOTE: differs from D2_LONGEST")
    for k in ("gsm8k", "ifeval"):
        L = sorted(lengths[k])
        print("%s contexts: %d, tokens min %d, median %s, max %d; batches (sequences, longest): %s" % (
            k, len(L), L[0], statistics.median(L), L[-1], gen_batches(lengths[k])))
    for case in CASES:
        ops = model_ops(case, m, lengths, d2tok)
        rows, end = simulate(ops)
        print("\n== %s (D2-style scoring efficiency %.2f; decode step %.3f s) ==" % (
            case, EFFICIENCY[case], DECODE_STEP[case]))
        total = 0.0
        for name in ("N", "F", "A", "R-T"):
            by = {}
            for kind, sec, basis in ops[name]:
                k = kind if not kind.startswith("step_") else "train steps"
                b = by.setdefault(k, [0, 0.0, basis])
                b[0] += 1
                b[1] += sec
            s = sum(v[1] for v in by.values())
            total += s
            print("  %-4s %6.1f min: %s" % (name, s / 60, "; ".join(
                "%s x%d %.1f s [%s]" % (k, v[0], v[1], v[2]) for k, v in by.items())))
        print("  sum of every operation: %.1f min" % (total / 60))
        print("  replay of the time rules: %s; clock at the end %.1f min" % (
            "; ".join("%s %s%s" % (r["model"], r["status"], "" if r["stop"] is None else " (%s)" % r["stop"])
                      for r in rows), end / 60))
        not_done = [r["model"] for r in rows if r["status"] != "DONE"]
        if not_done:
            s = suggest(case, m, lengths, d2tok)
            print("  would not finish: %s; every model finishes with GSM8K %s and IFEval %s items (suggestion only; "
                  "the run keeps %d / %d)" % (", ".join(not_done), s[0] if s else "—", s[1] if s else "—", GSM8K_N,
                                             IFEVAL_N))
    mm = measured_memory()
    cfg = json.loads((Path(a.inputs) / "qwen_model" / "config.json").read_text(encoding="utf-8"))
    line = LM.TR.MEMORY_FRACTION * mm["total"]
    print("\n== memory (GB = 1e9 bytes) ==")
    print("  实测 (%s, max_memory_allocated): device %s total %.1f; memory rule line %.2f x total = %.1f; model load "
          "%.1f (the resident model below); full DEV evaluation %.1f (reserved %.1f); training step R-T %.1f, M-KL %.1f"
          % (rel(SB3_RESULT), mm["device"], mm["total"] / GB, LM.TR.MEMORY_FRACTION, line / GB, mm["load"] / GB,
             mm["evaluation"] / GB, mm["evaluation_reserved"] / GB, mm["step_R-T"] / GB, mm["step_M-KL"] / GB))
    worst = 0
    for path, (b, parts) in memory_paths(cfg, lengths, d2long).items():
        peak = mm["load"] + b
        worst = max(worst, peak)
        print("  %-58s %5.1f [推算] = resident %.1f [实测] + %s" % (path, peak / GB, mm["load"] / GB, " + ".join(
            "%s %.2f" % (k, v / GB) for k, v in parts.items())))
    print("  largest new path %.1f; below the line %.1f: %s; the measured evaluation peak %.1f stays the largest "
          "operation: %s" % (worst / GB, line / GB, worst < line, mm["evaluation"] / GB, worst < mm["evaluation"]))
    for sc, costs in SIM_COSTS.items():
        rows, end = simulate(sim_ops(costs))
        got = {r["model"]: r["status"] for r in rows}
        print("\nsimulated-clock smoke '%s': %s; clock %.1f min; designed outcome %s: %s" % (
            sc, "; ".join("%s %s" % kv for kv in got.items()), end / 60, SIM_EXPECT[sc],
            "met" if got == SIM_EXPECT[sc] else "NOT MET"))
    print("RESULT: DONE")
    return 0


if __name__ == "__main__":
    sys.exit(main())
