"""SANDBOX：不是证据

GPU-time and memory estimate of SB6 and SB7 (metrix/sandbox/sb6/OWNER_MESSAGE.md part C item 3; metrix/CLAUDE.md
section 12 items 1, 3, 6): the GPU seconds of every operation of run_sb6.py / run_sb7.py in three cases, each value
marked 实测 (measured: the record it comes from) or 推算 (derived: the basis), the sum per unit, and a replay of the
time rules (sb4_estimate.simulate: no unit starts at 55 minutes or later; no operation starts that would end after 60
minutes by 1.5 x the largest time of its kind so far, FIRST_ESTIMATE before that) that shows what would not finish,
and, where something would not finish, which item count would have to go down to what (a suggestion only; the runs do
not change anything).

Measured (A100 80GB PCIe; read only): SB5 (metrix/sandbox/sb5/results/sb5_result.json): the R-T step with and without
checks, every coarse / per-step / other-batch check, the both-batch scoring (check_end), the full DEV evaluation, D2'
(method 4 plain, the method SB6 / SB7 use), the model load, state_sha256 of the loaded model; SB4
(metrix/sandbox/sb4/results/sb4_result.json): greedy generation of 32 GSM8K / IFEval prompts per batch with at most 512
new tokens (N, F, A, R-T), the GSM8K 200 / IFEval 150 measurements, N's answer lengths; SB3
(metrix/sandbox/sb3/results/sb3_result.json): R-TQ's step (R-T + 4 QA items, each its own forward and backward) against
R-T's: the cost of one phase-2 item and its dependence on the item's tokens (a least-squares line over R-TQ-s1's
steps), the memory peaks of the step; E2B (metrix/e2b/results/runs/<F-stage1|A-stage1|F-seq|A-seq|F-rep4>-<101|202|
303>.json, the DEV run records sb4_data allows; read only): the save of a float32 checkpoint of the model
(timing.save: train.save_checkpoint with its state_sha256; 15 records), its reload (timing.reload:
train.reload_checkpoint with a fresh base model, the strict state dict and its state_sha256; the 9 records that
reloaded) and its bytes (checkpoints[].bytes).
Derived (推算):
- DIET's step = phase 1 (8 or 12 fact sentences + 2 plain texts: R-T's measured step with 8 + 4, an upper side) + 4
  self-answer items. One item: SB3's measured cost of a phase-2 item (0.119 s at 127 tokens) plus, EXPECTED, SB3's
  measured slope per token over the longer DIET items (prompt: measured on the CPU from the pinned inputs; answer: N's
  mean answer length in SB4: GSM8K 212 new tokens for math, IFEval 235 for the instructions -- Dolly's answers are not
  measured); SLOW: the FLOPs of the mean item at 25% of the A100's bf16 peak; LATEST: the same for the longest item
  (prompt maximum + 512). Stage 2's 4 more fact sentences per step: + SB3's slope x their tokens (about 0.001 s).
- The generation of the materials: 10 batches of 32 per pool; per batch SB4's measured seconds per batch (EXPECTED:
  N's GSM8K for math, N's IFEval for the instructions; SLOW / LATEST: the largest per-batch mean of SB4's models, about
  a full 512-step batch).
- The schedules (switch, s*): no DIET run exists. EXPECTED takes R-T's (the nearest recipe: fact loss + 1.0 x the
  mean of extra items): stage 1 seed 101 = SB3 R-T-s1 (36, 90), seed 202 = SB5 R-T-s1-202 (30, 69); stage 2 = SB5
  R-T-s2-101 (30, 58), R-T-s2-202 (30, 64) put on the grid of a check every 3 steps (s* = the first switch + 3k >= it).
  SLOW: switch and s* x 1.5 (switch rounded up to a coarse step). LATEST: s* = S_max (NEVER: 160 / 200; SB5's R-T with
  replay did not reach 0.80 in 200 steps) with EXPECTED's switch. SB7's stage-1 replay runs to SB6's stop step of the
  same case.
- The stage-1 model files (OWNER_MESSAGE_PATCH.md item 3). SB6's save: EXPECTED E2B's mean (实测); SLOW / LATEST
  E2B's largest + SB5's largest verify_n (the state_sha256 inside the save took that long on SB5's machine; added in
  full as an upper side). The file's sha256 (SB6 after the save, SB7 before the load): the same 6.88 GB through
  sha256 as SB5's verify_n (state_sha256 of the loaded model; the bytes come from the page cache instead of the GPU):
  EXPECTED SB5's mean verify_n, SLOW / LATEST SB5's largest + E2B's largest reload (the file read again from the disk,
  not overlapped, at the slowest read E2B's reloads imply: 6.88 GB within that time). SB7's load: EXPECTED E2B's mean
  reload (实测), SLOW / LATEST E2B's largest + SB5's largest verify_n (as the save). SB7's read of SB6's materials
  file (OWNER_MESSAGE_PATCH.md item 2): at most READ_MATERIALS_BYTES (600 items of at most 736 token ids and their
  texts, the plain-text pool about 0.6 MB) read, hashed and parsed: READ_MATERIALS seconds.
  SB7 runs two ways: with SB6's files (the materials and both models read: the expected way) and without them (the
  materials regenerated and stage 1 replayed: the earlier plan; both are estimated).
- Disk (推算 from E2B's measured checkpoint bytes): SB6 writes two stage-1 model files to <work>/stage1 (2 x 6.88 GB)
  besides the data directory and the materials file; run_sb6.py refuses to start below 2 x 6.88 GB + 1 GB free.
Memory (推算, every value against the rule line 0.80 x 85.1 GB = 68.1 GB): the step's peak is phase 1's (SB3 measured
R-T and R-TQ steps at 38.3 GB allocated / 40.5 GB reserved: R-TQ's separate items did not raise it); a DIET item alone
has up to 736 tokens (SB3's QA items: up to 553): its logits and log-softmax in float32 (736 x 151,936 x 4 bytes x 2 =
0.9 GB) and its activations stay far below phase 1's 8 sentences + 4 documents; generation of the materials is SB4's
path (batch 32, 512 new tokens: 19.2 GB allocated, 22.5 GB reserved measured), with contexts up to 224 tokens (SB4's
GSM8K: 167).

  python metrix/sandbox/sb6/sb6_estimate.py [--run sb6|sb7|both]
"""
import argparse
import math
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import sb6_data as SDD                      # noqa: E402  (puts sb4, sb3 and metrix/e2b/src on sys.path)
import sb4_estimate as EST4                 # noqa: E402
import sb4_eval as EV                       # noqa: E402

SD = SDD.SD
SB3_RESULT = SD.SB3_DIR / "results" / "sb3_result.json"
SB4_RESULT = SD.REPO_ROOT / "metrix" / "sandbox" / "sb4" / "results" / "sb4_result.json"
SB5_RESULT = SD.REPO_ROOT / "metrix" / "sandbox" / "sb5" / "results" / "sb5_result.json"
COARSE = 6
S_MAX = {1: 160, 2: 200}
FINE = {1: 1, 2: 3}
SEEDS = (101, 202)
CASES = ("EXPECTED", "SLOW", "LATEST")
ORDER = {"sb6": ("generation", "DIET-s1-101", "DIET-s1-202"), "sb7": ("materials", "DIET-101", "DIET-202")}
E2B_RUNS = SD.E2B_RESULTS / "runs"
E2B_RECORDS = tuple("%s-%d" % (k, s) for k in SD.BASELINE_RUNS for s in (101, 202, 303))     # sb4_data allows these
READ_MATERIALS_BYTES = 10 * 10 ** 6         # 600 x (736 ids x 7 bytes + texts) + the text pool, rounded up
READ_MATERIALS = {"EXPECTED": 1.0, "SLOW": 2.0, "LATEST": 2.0}     # 推算: read, sha256 and JSON parse of <= 10 MB
PARAMS = EST4.PARAMS
BF16_PEAK = 312e12                          # A100 bf16 dense peak FLOP/s (NVIDIA data sheet)
SLOW_EFFICIENCY = 0.25
# Prompt tokens of the review pools (measured on the CPU with the pinned tokenizer and inputs; recomputed by
# test_sb6.py when SB6_INPUTS is set): mean and maximum.
PROMPT_TOKENS = {"math": {"mean": 93.5, "max": 224}, "instruction": {"mean": 28.8, "max": 183}}
MATERIAL_BATCHES = {p: math.ceil(n / EV.GEN_BATCH) for p, n in (("math", SDD.MATH_N),
                                                                 ("instruction", SDD.INSTRUCTION_N))}
EVAL_BATCHES = {"gsm8k": math.ceil(SD.GSM8K_N / EV.GEN_BATCH), "ifeval": math.ceil(SD.IFEVAL_N / EV.GEN_BATCH)}
STAGE1_SOURCE = {101: ("sb3", "R-T-s1"), 202: ("sb5", "R-T-s1-202")}
STAGE2_SOURCE = {101: ("sb5", "R-T-s2-101"), 202: ("sb5", "R-T-s2-202")}

# First estimates (seconds) before an operation kind has been measured once in the run (conservative; SB4 / SB5's).
FIRST_ESTIMATE = {"load": 120.0, "verify_n": 120.0, "gen_math": 300.0, "gen_instruction": 300.0, "step_DIET": 10.0,
                  "check_coarse": 120.0, "check_fine": 90.0, "check_other": 90.0, "check_end": 120.0,
                  "evaluation": 400.0, "d2prime": 150.0, "gen_gsm8k": 300.0, "gen_ifeval": 300.0,
                  "save": 90.0, "hash_file": 120.0, "reload": 120.0, "read_materials": 30.0}

# Simulated-clock smokes (run_sb6.py / run_sb7.py --smoke --sim-clock): every operation of the smoke advances the
# clock by these seconds; the smoke's operation counts (2 + 2 material batches, 7 + 5 generation batches) and the
# designed schedules SIM_ROWS; the designed outcomes SIM_EXPECT (checked here and by the tests).
_SIM6 = {"load": 5.0, "verify_n": 37.0, "gen_math": 400.0, "gen_instruction": 400.0, "step_DIET": 10.0,
         "check_coarse": 16.0, "check_fine": 8.0, "check_other": 8.0, "check_end": 16.0, "evaluation": 114.0,
         "d2prime": 68.0, "gen_gsm8k": 60.0, "gen_ifeval": 80.0, "save": 18.0, "hash_file": 37.0, "reload": 20.0,
         "read_materials": 1.0}
SIM_COSTS = {"sb6": {"hard": dict(_SIM6), "soft": dict(_SIM6, gen_math=475.0, gen_instruction=475.0)},
             # SB7 reads SB6's files (no generation): its first unit is made long through read_materials
             "sb7": {"hard": dict(_SIM6, step_DIET=15.0, read_materials=1930.0),
                     "soft": dict(_SIM6, step_DIET=15.0, read_materials=2000.0)}}
SIM_ROWS = {"sb6": {"DIET-s1-101": (12, 24), "DIET-s1-202": (12, 24)},
            # SB7: (SB6 smoke's stop step, the stage-2 switch, s*)
            "sb7": {"DIET-101": (15, 6, 15), "DIET-202": (12, 6, 15)}}
SIM_EXPECT = {"sb6": {"hard": {"generation": "DONE", "DIET-s1-101": "DONE", "DIET-s1-202": "CUT"},
                      "soft": {"generation": "DONE", "DIET-s1-101": "DONE", "DIET-s1-202": "NOT_RUN"}},
              "sb7": {"hard": {"materials": "DONE", "DIET-101": "DONE", "DIET-202": "CUT"},
                      "soft": {"materials": "DONE", "DIET-101": "DONE", "DIET-202": "NOT_RUN"}}}
SMOKE_COUNTS = {"material_batches": {"math": 2, "instruction": 2}, "eval_batches": {"gsm8k": 7, "ifeval": 5}}


def rel(p):
    return EST4.rel(p)


def _stats(v):
    return {"mean": statistics.fmean(v), "max": max(v), "n": len(v)}


def measured():
    """The measured values (seconds; mean, max, n) and their sources (module docstring)."""
    m, src = {}, {}
    sb5 = EST4.load_json(SB5_RESULT)
    runs5 = sb5["runs"]
    checks = [c for r in runs5 for c in r.get("checks", [])]
    for kind in ("coarse", "fine", "other"):
        m["check_%s" % kind] = _stats([c["check_seconds"] for c in checks if c["check_kind"] == kind])
        src["check_%s" % kind] = "%s checks of kind %s" % (rel(SB5_RESULT), kind)
    for kind in ("check_end", "evaluation", "d2prime", "load", "verify_n"):
        m[kind] = _stats([r["seconds"][kind] for r in runs5 if (r.get("seconds") or {}).get(kind)])
        src[kind] = "%s seconds.%s (%d runs)" % (rel(SB5_RESULT), kind, m[kind]["n"])
    checked = [r["step_seconds"]["mean"] for r in runs5 if r.get("checks_on", True) and r.get("checks")]
    m["phase1_checked"] = _stats(checked)
    src["phase1_checked"] = "%s step_seconds.mean of the R-T runs with checks (%d runs)" % (rel(SB5_RESULT),
                                                                                         len(checked))
    nochk = [r["step_seconds"]["mean"] for r in runs5 if r.get("checks_on") is False]
    m["phase1_unchecked"] = _stats(nochk)
    src["phase1_unchecked"] = "%s step_seconds.mean of R-T-s1-101 (no checks)" % rel(SB5_RESULT)
    sb4 = EST4.load_json(SB4_RESULT)
    per = {"gsm8k": [], "ifeval": []}
    tot = {"gsm8k": [], "ifeval": []}
    for mo in sb4["models"]:
        for part in ("gsm8k", "ifeval"):
            g = mo[part]
            per[part].append(g["seconds"] / g["batches"])
            if mo["name"] != "N":
                tot[part].append(g["seconds"])
    n4 = next(mo for mo in sb4["models"] if mo["name"] == "N")
    m["gen_batch_n_gsm8k"] = {"mean": n4["gsm8k"]["seconds"] / n4["gsm8k"]["batches"], "max": max(per["gsm8k"]),
                              "n": n4["gsm8k"]["batches"]}
    m["gen_batch_n_ifeval"] = {"mean": n4["ifeval"]["seconds"] / n4["ifeval"]["batches"], "max": max(per["ifeval"]),
                               "n": n4["ifeval"]["batches"]}
    src["gen_batch_n_gsm8k"] = "%s N gsm8k seconds / batches (mean = N's; max = the largest of N, F, A, R-T)" % \
        rel(SB4_RESULT)
    src["gen_batch_n_ifeval"] = src["gen_batch_n_gsm8k"].replace("gsm8k", "ifeval")
    for part in ("gsm8k", "ifeval"):
        m["gen_%s" % part] = _stats(tot[part])
        src["gen_%s" % part] = "%s %s seconds of F, A, R-T (%d / %d items)" % (
            rel(SB4_RESULT), part, len(mo[part]["rows"]), len(mo[part]["rows"]))
    m["answer_tokens"] = {"math": statistics.fmean(r["n_new"] for r in n4["gsm8k"]["rows"]),
                          "instruction": statistics.fmean(r["n_new"] for r in n4["ifeval"]["rows"])}
    src["answer_tokens"] = "%s N's mean n_new: GSM8K (math), IFEval (instructions: Dolly not measured)" % \
        rel(SB4_RESULT)
    sb3 = EST4.load_json(SB3_RESULT)
    rq = next(r for r in sb3["runs"] if r["run"] == "R-TQ-s1")
    rt = next(r for r in sb3["runs"] if r["run"] == "R-T-s1")
    sq, st_ = [e["step_seconds"] for e in rq["log"]], [e["step_seconds"] for e in rt["log"]]
    q_items = [len(e["qa_lengths"]) for e in rq["log"]][0]
    toks = [sum(e["qa_lengths"]) for e in rq["log"]]
    xs, ys = toks[1:], sq[1:]
    mx, my = statistics.fmean(xs), statistics.fmean(ys)
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    m["item"] = {"fixed": (statistics.fmean(sq) - statistics.fmean(st_)) / q_items, "slope": slope,
                 "tokens": statistics.fmean(toks) / q_items}
    src["item"] = ("%s (R-TQ-s1 step mean - R-T-s1 step mean) / %d items; slope: least squares of R-TQ-s1's step "
                   "seconds on its QA tokens per step (steps 2..%d)" % (rel(SB3_RESULT), q_items, len(sq)))
    e2b = [EST4.load_json(E2B_RUNS / ("%s.json" % n)) for n in E2B_RECORDS]
    m["save"] = _stats([r["timing"]["save"] for r in e2b])
    src["save"] = "E2B %s/<%s>-<101|202|303>.json timing.save (%d records)" % (
        rel(E2B_RUNS), "|".join(SD.BASELINE_RUNS), m["save"]["n"])
    m["reload"] = _stats([r["timing"]["reload"] for r in e2b if r["timing"].get("reload")])
    src["reload"] = "E2B %s timing.reload of the records that reloaded (%d)" % (rel(E2B_RUNS), m["reload"]["n"])
    m["checkpoint_bytes"] = _stats([c["bytes"] for r in e2b for c in r.get("checkpoints", [])])
    src["checkpoint_bytes"] = "E2B %s checkpoints[].bytes" % rel(E2B_RUNS)
    pk3, pk4 = sb3["memory_peaks"], sb4["memory_peaks"]
    m["memory"] = {"total": sb3["device"]["total_memory"],
                   "step": max(pk3["step_R-TQ"]["max_memory_reserved"], pk3["step_R-T"]["max_memory_reserved"]),
                   "step_allocated": pk3["step_R-TQ"]["max_memory_allocated"],
                   "generation": max(pk4["gen_gsm8k"]["max_memory_reserved"], pk4["gen_ifeval"]["max_memory_reserved"]),
                   "evaluation": max(pk3["evaluation"]["max_memory_reserved"],
                                     pk4["evaluation"]["max_memory_reserved"]),
                   "d2prime": pk4["d2prime"]["max_memory_reserved"]}
    src["memory"] = "%s / %s memory_peaks (max_memory_reserved)" % (rel(SB3_RESULT), rel(SB4_RESULT))
    return m, src


# ------------------------------------------------------------------------------------------------ derived costs

def item_tokens(kind):
    """Mean / longest self-answer tokens over the two pools (推算: module docstring)."""
    m, _ = measured() if kind is None else (kind, None)
    ans = m["answer_tokens"]
    mean = statistics.fmean([PROMPT_TOKENS[p]["mean"] + ans[p] for p in ("math", "instruction")])
    longest = max(PROMPT_TOKENS[p]["max"] for p in PROMPT_TOKENS) + EV.MAX_NEW_TOKENS
    return mean, longest


def item_seconds(case, m):
    mean, longest = item_tokens(m)
    it = m["item"]
    if case == "EXPECTED":
        return it["fixed"] + it["slope"] * (mean - it["tokens"])
    n = mean if case == "SLOW" else longest
    return it["fixed"] + 6.0 * PARAMS * n / (BF16_PEAK * SLOW_EFFICIENCY)


def step_seconds(case, m, stage, checked=True):
    """DIET's step (推算): phase 1 + 4 self-answer items (+ stage 2's 4 more fact sentences)."""
    p1 = m["phase1_checked"]["mean" if case == "EXPECTED" else "max"] if checked else (
        m["phase1_unchecked"]["mean"] if case == "EXPECTED" else m["phase1_checked"]["max"])
    extra = m["item"]["slope"] * 4 * 20 if stage == 2 else 0.0      # 4 more sentences of about 20 tokens
    return p1 + 4 * item_seconds(case, m) + extra


def file_seconds(case, m):
    """{kind: (seconds, basis)} of the model-file operations and the materials read (module docstring)."""
    if case == "EXPECTED":
        return {"save": (m["save"]["mean"], "实测 E2B"), "reload": (m["reload"]["mean"], "实测 E2B"),
                "hash_file": (m["verify_n"]["mean"], "推算 (SB5 verify_n)"),
                "read_materials": (READ_MATERIALS[case], "推算")}
    return {"save": (m["save"]["max"] + m["verify_n"]["max"], "推算 (E2B save + SB5 verify_n)"),
            "reload": (m["reload"]["max"] + m["verify_n"]["max"], "推算 (E2B reload + SB5 verify_n)"),
            "hash_file": (m["verify_n"]["max"] + m["reload"]["max"], "推算 (SB5 verify_n + E2B reload)"),
            "read_materials": (READ_MATERIALS[case], "推算")}


def schedule_of(src):
    kind, name = src
    rec = EST4.load_json(SB3_RESULT if kind == "sb3" else SB5_RESULT)
    r = next(x for x in rec["runs"] if x["run"] == name)
    return r["switch_step"], r["s_star"]


def on_grid(sw, ss, fine):
    return sw + fine * math.ceil((ss - sw) / fine)


def schedules(case):
    """{seed: {"s1": (switch, s* or None), "s2": (switch, s* or None)}} (推算; module docstring)."""
    out = {}
    for seed in SEEDS:
        sw1, ss1 = schedule_of(STAGE1_SOURCE[seed])
        sw2, ss2 = schedule_of(STAGE2_SOURCE[seed])
        ss2 = on_grid(sw2, ss2, FINE[2])
        if case == "SLOW":
            sw1, ss1 = min(math.ceil(1.5 * sw1 / COARSE) * COARSE, S_MAX[1] - COARSE), min(math.ceil(1.5 * ss1),
                                                                                         S_MAX[1])
            sw2 = min(math.ceil(1.5 * sw2 / COARSE) * COARSE, S_MAX[2] - COARSE)
            ss2 = min(on_grid(sw2, max(math.ceil(1.5 * schedule_of(STAGE2_SOURCE[seed])[1]), sw2 + 1), FINE[2]),
                      S_MAX[2])
        elif case == "LATEST":
            ss1, ss2 = None, None
        out[seed] = {"s1": (sw1, ss1), "s2": (sw2, ss2)}
    return out


def checks_after(q, sw, ss, fine, s_max):
    """The check kinds after step q (E2B protocol 6.1 / 6.2 with a finer check every `fine` steps after the switch);
    ss None: NEVER (one both-batch scoring at S_max)."""
    out = []
    if q <= sw and q % COARSE == 0:
        out.append("check_coarse")
    if q > sw and (q - sw) % fine == 0:
        out.append("check_fine")
    if ss is not None and q == ss:
        out.append("check_other")
    if ss is None and q == s_max:
        out.append("check_end")
    return out


def stage_ops(case, m, sec, stage, sw, ss, s_max=None):
    s_max = s_max or S_MAX[stage]
    ss = None if ss is not None and ss > s_max else ss
    st = step_seconds(case, m, stage)
    o = []
    for q in range(1, (ss or s_max) + 1):
        o.append(("step_DIET", st, "推算"))
        o += [(k, sec[k], "实测") for k in checks_after(q, sw, ss, FINE[stage], s_max)]
    return o


def measure_ops(case, sec, gsm8k_n=SD.GSM8K_N, ifeval_n=SD.IFEVAL_N):
    pick = "mean" if case == "EXPECTED" else "max"
    m = sec["_m"]
    gb, ib = math.ceil(gsm8k_n / EV.GEN_BATCH), math.ceil(ifeval_n / EV.GEN_BATCH)
    return ([("evaluation", sec["evaluation"], "实测"), ("d2prime", sec["d2prime"], "实测")] +
            [("gen_gsm8k", m["gen_gsm8k"][pick] / EVAL_BATCHES["gsm8k"], "实测")] * gb +
            [("gen_ifeval", m["gen_ifeval"][pick] / EVAL_BATCHES["ifeval"], "实测")] * ib)


def generation_ops(case, m, sec, n_math=SDD.MATH_N, n_instr=SDD.INSTRUCTION_N):
    pick = "mean" if case == "EXPECTED" else "max"
    gm = m["gen_batch_n_gsm8k"]["mean"] if case == "EXPECTED" else max(m["gen_batch_n_gsm8k"]["max"],
                                                                       m["gen_batch_n_ifeval"]["max"])
    gi = m["gen_batch_n_ifeval"]["mean"] if case == "EXPECTED" else gm
    return ([("load", m["load"][pick], "实测"), ("verify_n", m["verify_n"][pick], "实测")] +
            [("gen_math", gm, "推算 (SB4 实测 per batch)")] * math.ceil(n_math / EV.GEN_BATCH) +
            [("gen_instruction", gi, "推算 (SB4 实测 per batch)")] * math.ceil(n_instr / EV.GEN_BATCH))


def run_ops(run, case, m, sched=None, caps=None, files=True, **kw):
    """{unit: [(kind, seconds, basis)]} in the run's order of operations; caps: {stage: a smaller step cap} (only for
    the suggestions); files (SB7): SB6's materials and model files exist (else: regenerated and replayed)."""
    pick = "mean" if case == "EXPECTED" else "max"
    caps = caps or {}
    sec = {k: m[k][pick] for k in ("check_coarse", "check_fine", "check_other", "check_end", "evaluation",
                                    "d2prime", "load")}
    sec["_m"] = m
    fop = {k: (k, v[0], v[1]) for k, v in file_seconds(case, m).items()}
    sched = sched or schedules(case)
    meas = {k: kw[k] for k in ("gsm8k_n", "ifeval_n") if k in kw}
    gen = {k: kw[k] for k in ("n_math", "n_instr") if k in kw}
    from_files = run == "sb7" and files
    ops = {ORDER[run][0]: [fop["read_materials"]] if from_files else generation_ops(case, m, sec, **gen)}
    for seed, unit in zip(SEEDS, ORDER[run][1:]):
        sw1, ss1 = sched[seed]["s1"]
        cap1 = caps.get(1, S_MAX[1])
        if run == "sb6":
            o = [("load", sec["load"], "实测")] + stage_ops(case, m, sec, 1, sw1, ss1, cap1)
            o += [fop["save"], fop["hash_file"]]
        else:
            if from_files:
                o = [fop["hash_file"], fop["reload"]]
            else:
                o = [("load", sec["load"], "实测")]
                o += [("step_DIET", step_seconds(case, m, 1, checked=False), "推算")] * min(ss1 or cap1, cap1)
            o.append(("check_end", sec["check_end"], "实测"))
            sw2, ss2 = sched[seed]["s2"]
            o += stage_ops(case, m, sec, 2, sw2, ss2, caps.get(2))
        o += measure_ops(case, sec, **meas)
        ops[unit] = o
    return ops


def simulate(ops, run):
    return EST4.simulate(ops, first=FIRST_ESTIMATE, order=ORDER[run])


def _fits(run, case, m, **kw):
    res, _ = simulate(run_ops(run, case, m, **kw), run)
    return all(r["status"] == "DONE" for r in res)


def _counts(n):
    """Item counts with one batch of 32 fewer each time: n, then multiples of 32 below n, down to 0."""
    return [n] + list(range((n - 1) // EV.GEN_BATCH * EV.GEN_BATCH, -1, -EV.GEN_BATCH))


def suggest(run, case, m, files=True):
    """Where a unit would not finish: which single item, reduced to what, lets every unit finish under the time rules
    (a suggestion only; nothing is changed). Text."""
    out = []
    g = next((x for x in _counts(SD.GSM8K_N) if _fits(run, case, m, gsm8k_n=x, files=files)), None)
    if g is not None:
        out.append("GSM8K %d -> %d items" % (SD.GSM8K_N, g))
    f = next((x for x in _counts(SD.IFEVAL_N) if _fits(run, case, m, ifeval_n=x, files=files)), None)
    if f is not None:
        out.append("IFEval %d -> %d items" % (SD.IFEVAL_N, f))
    if run == "sb6" or not files:
        k = next((x for x in _counts(SDD.MATH_N) if _fits(run, case, m, n_math=x, n_instr=x, files=files)), None)
        if k is not None:
            out.append("materials %d + %d -> %d + %d" % (SDD.MATH_N, SDD.INSTRUCTION_N, k, k))
    stage = 1 if run == "sb6" else 2
    cap = next((x for x in range(S_MAX[stage], 0, -COARSE) if _fits(run, case, m, caps={stage: x}, files=files)),
               None)
    if cap is not None:
        out.append("stage-%d step cap %d -> %d (a model that has not reached 0.80 by then ends there: NEVER)" % (
            stage, S_MAX[stage], cap))
    if not out:
        out.append("no single item suffices: run seed 202 as a run of its own (its own 60 minutes)")
    return "; or ".join(out)


def sim_rows(run, name):
    return dict(SIM_ROWS[run]) if name else {}


def sim_ops(run, name):
    """The operations of a simulated-clock smoke (the smoke's counts; constant costs per kind)."""
    c = SIM_COSTS[run][name]
    mb, eb = SMOKE_COUNTS["material_batches"], SMOKE_COUNTS["eval_batches"]
    if run == "sb6":
        ops = {ORDER[run][0]: [("load", c["load"]), ("verify_n", c["verify_n"])] + [("gen_math", c["gen_math"])] *
               mb["math"] + [("gen_instruction", c["gen_instruction"])] * mb["instruction"]}
    else:                                       # the smoke's SB6 files exist: read, not regenerated
        ops = {ORDER[run][0]: [("read_materials", c["read_materials"])]}
    meas = [("evaluation", c["evaluation"]), ("d2prime", c["d2prime"])] + [("gen_gsm8k", c["gen_gsm8k"])] * \
        eb["gsm8k"] + [("gen_ifeval", c["gen_ifeval"])] * eb["ifeval"]

    def stage(stage_n, sw, ss):
        o = []
        for q in range(1, ss + 1):
            o.append(("step_DIET", c["step_DIET"]))
            o += [(k, c[k]) for k in checks_after(q, sw, ss, FINE[stage_n], S_MAX[stage_n])]
        return o
    for unit, row in SIM_ROWS[run].items():
        if run == "sb6":
            o = [("load", c["load"])] + stage(1, *row) + [("save", c["save"]), ("hash_file", c["hash_file"])]
        else:
            _, sw, ss = row
            o = [("hash_file", c["hash_file"]), ("reload", c["reload"]), ("check_end", c["check_end"])] + \
                stage(2, sw, ss)
        ops[unit] = o + meas
    return ops


# ------------------------------------------------------------------------------------------------------ report

def report(run, m, files=True):
    way = "" if run == "sb6" else (" (SB6's files read: the materials and both stage-1 models)" if files else
                                   " (without SB6's files: the materials regenerated, stage 1 replayed)")
    print("\n######## %s%s ########" % (run.upper(), way))
    for case in CASES:
        sched = schedules(case)
        ops = run_ops(run, case, m, sched, files=files)
        res, end = simulate(ops, run)
        print("\n== %s %s%s ==" % (run.upper(), case, "" if run == "sb6" else (" with files" if files else
                                                                               " without files")))
        print("  DIET step [推算]: stage 1 %.3f s (with checks), %.3f s (no checks, SB7's replay); stage 2 %.3f s; "
              "one self-answer item %.3f s" % (step_seconds(case, m, 1), step_seconds(case, m, 1, checked=False),
                                               step_seconds(case, m, 2), item_seconds(case, m)))
        print("  schedules [推算] (switch, s*; None = NEVER at S_max): %s" % "; ".join(
            "seed %d stage 1 %s%s" % (s, v["s1"], "" if run == "sb6" else ", stage 2 %s" % (v["s2"],))
            for s, v in sched.items()))
        total = 0.0
        for unit in ORDER[run]:
            by = {}
            for kind, sec, basis in ops[unit]:
                b = by.setdefault(kind, [0, 0.0, basis])
                b[0] += 1
                b[1] += sec
            s = sum(v[1] for v in by.values())
            total += s
            print("  %-13s %5.1f min: %s" % (unit, s / 60, "; ".join(
                "%s x%d %.1f s [%s]" % (k, v[0], v[1], v[2]) for k, v in by.items())))
        print("  sum of every operation: %.1f min" % (total / 60))
        print("  replay of the time rules: %s; clock at the end %.1f min" % (
            "; ".join("%s %s%s" % (r["model"], r["status"], "" if r["stop"] is None else " (%s)" % r["stop"])
                      for r in res), end / 60))
        if any(r["status"] != "DONE" for r in res):
            print("  would not finish: %s. Suggestion (not applied): %s" % (
                ", ".join(r["model"] for r in res if r["status"] != "DONE"), suggest(run, case, m, files)))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="sb6_estimate.py")
    ap.add_argument("--run", choices=("sb6", "sb7", "both"), default="both")
    a = ap.parse_args(argv)
    SD.install_test_guard()
    print(SD.SANDBOX_LABEL)
    m, src = measured()
    print("实测 (measured):")
    for k in sorted(m):
        if k == "memory":
            continue
        print("  %-20s %s  <- %s" % (k, ", ".join("%s %.4g" % (x, v) for x, v in m[k].items()), src[k]))
    mean, longest = item_tokens(m)
    print("self-answer item tokens [推算]: mean %.1f (prompt: measured on the CPU %s; answer: N's SB4 mean n_new), "
          "longest %d (prompt maximum + 512)" % (mean, PROMPT_TOKENS, longest))
    for case in CASES:
        print("model files and materials read [%s]: %s" % (case, "; ".join(
            "%s %.1f s [%s]" % (k, v[0], v[1]) for k, v in file_seconds(case, m).items())))
    for run in (("sb6", "sb7") if a.run == "both" else (a.run,)):
        report(run, m)
        if run == "sb7":
            report(run, m, files=False)
    mem = m["memory"]
    gb = 1e9
    print("\n== memory [推算 on measured peaks; rule line 0.80 x %.1f GB = %.1f GB] ==" % (mem["total"] / gb,
                                                                                    0.8 * mem["total"] / gb))
    item = 2 * longest * 151936 * 4
    print("  DIET step: phase 1 = SB3's measured R-T / R-TQ step peak %.1f GB reserved (%.1f GB allocated); one "
          "self-answer item of %d tokens alone adds its float32 logits + log-softmax %.2f GB and its activations to "
          "the resident %.1f GB (weights, gradients, AdamW states: 4 x %.1f GB) -- below phase 1's peak" % (
              mem["step"] / gb, mem["step_allocated"] / gb, longest, item / gb, 4 * PARAMS * 4 / gb,
              PARAMS * 4 / gb))
    print("  materials generation: SB4's path (batch 32, 512 new tokens) measured %.1f GB reserved; contexts up to "
          "%d tokens (SB4's GSM8K up to 167): the key-value cache grows by %.2f GB [推算]" % (
              mem["generation"] / gb, PROMPT_TOKENS["math"]["max"],
              32 * (PROMPT_TOKENS["math"]["max"] - 167) * 28 * 2 * 8 * 128 * 4 / gb))
    print("  evaluation %.1f GB, D2' %.1f GB reserved (measured)" % (mem["evaluation"] / gb, mem["d2prime"] / gb))
    cb = m["checkpoint_bytes"]["max"]
    print("\n== disk [推算 on E2B's measured checkpoint bytes] ==")
    print("  SB6 writes 2 stage-1 model files of %d bytes (%.2f GB) each = %.2f GB to <work>/stage1 (run_sb6.py "
          "refuses to start below %.2f GB free); SB7 writes none (it reads them); the materials file <= %.0f MB" % (
              cb, cb / gb, 2 * cb / gb, (2 * cb + 1e9) / gb, READ_MATERIALS_BYTES / 1e6))
    for run in ("sb6", "sb7"):
        for name in SIM_COSTS[run]:
            res, end = simulate(sim_ops(run, name), run)
            got = {r["model"]: r["status"] for r in res}
            print("simulated-clock smoke %s '%s': %s; clock %.1f min; designed outcome %s" % (
                run, name, "; ".join("%s %s%s" % (r["model"], r["status"], "" if not r["stop"] else " (%s)" %
                                                   r["stop"]) for r in res), end / 60,
                "met" if got == SIM_EXPECT[run][name] else "NOT MET %s" % SIM_EXPECT[run][name]))
    print("RESULT: DONE")
    return 0


if __name__ == "__main__":
    sys.exit(main())
