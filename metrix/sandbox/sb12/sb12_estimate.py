"""SANDBOX：不是证据

GPU-time, memory and disk estimate of SB12, SB13 and SB14 (metrix/sandbox/sb12/OWNER_MESSAGE.md part F item 1;
metrix/CLAUDE.md section 12 items 1, 3, 6): the GPU seconds of every operation of run_sb12.py / run_sb13.py /
run_sb14.py in three cases (EXPECTED, SLOW, LATEST), each value marked 实测 (measured: the record it comes from) or 推算
(derived: the basis), the sum per unit, a replay of the time rules (sb4_estimate.simulate: no unit starts at 55
minutes or later; no operation starts that would end after 60 minutes by 1.5 x the largest time of its kind so far,
FIRST_ESTIMATE before that) that shows what would not finish, and, where something would not finish, single changes
each of which lets every unit finish (suggestions only; the runs change nothing).

Measured (实测; A100 80GB PCIe; read only):
- SB9 on the A100 (metrix/sandbox/sb9/results/sb9_result.json; preferred where it has the kind): GROW's training step
  (every step of the four logs; 1 injection layer and 4), the scan = the scoring of batch 1's 240 questions with the
  injection (80 scans), the full DEV evaluation with the injection (4), N's state_sha256 (4), the load, verify_n, and
  the memory peaks of each kind (max_memory_reserved, with SB9's 2^18-row tables resident).
- sb9_estimate.measured() (SB4 / SB6 / SB7 and E2B's DEV run records): the coarse check and the both-batch scoring
  (check_end), the other-batch check, D2' (method 4), GSM8K 200 and IFEval 150, and a 6.88 GB model file's save /
  hash / reload (scaled by bytes for the table files).
Derived (推算):
- Per injection layer: SB9 measured 1 layer and 4 layers. The scan's mean rose by SCAN_PER_LAYER seconds per added
  layer (computed below from the record); the step's mean did not rise measurably (STEP_PER_LAYER is taken as 1 ms
  per added layer per step: about 15 small kernel launches for the leaf, the gather / index_copy and RowAdam's row
  update). All layers = 28 layers: 27 added layers. EXPECTED: these per-layer values; SLOW / LATEST: twice the
  per-layer values, and the largest single step measured for every step. GROW2 does less than GROW per layer (the
  lookup is computed once per call, not per layer; a call without a key skips the injection), so SB9's per-layer cost
  is an upper side.
- Scoring kinds without an SB9 measurement (coarse check, both-batch scoring, other-batch check, D2'): the SB6 / SB7
  measurement x the scan's all-layer factor. Generation: x GEN_FACTOR (as SB9's estimate: no generation with the
  injection has been measured; most decode steps hit no key and skip the injection).
- Stage 2's step (12 sentences) = stage 1's x 1.5. The A3 records (grow_stats: one forward over the stage's 120 /
  240 training sentences with 28 norm reductions, three trigger-rate lookups): GROW_STATS.
- The table files (SB13 writes, SB14 reads): the measured 6.88 GB file's save / hash / reload scaled by the bytes
  (rows x layers x 2048 x 4; rows = the dictionary's keys, DICT_KEYS, computed on the CPU from the real TRAIN files),
  with a floor of 1 second each.
- The schedules: no GROW2 run exists; SB9's GROW never reached 0.80. They are assumptions (假设), stated per case:
  SB12 reach step of every configuration EXPECTED 120 (half the cap), SLOW 180, LATEST never (240 steps, 20 scans);
  SB13 (switch, s*) EXPECTED (60, 120), SLOW (60, 180), LATEST (48, never: a check every 3 steps from 51 to 240,
  OWNER_MESSAGE_PATCH.md item 1; 48 is the earliest step SB9 measured Acq1 >= 0.40, G4); SB14 (switch, s*) EXPECTED (6, 120), SLOW (0, 180), LATEST (0, never:
  a check every 3 steps to 240; switch 0 = a_0 >= 0.20, N's Acq2 is about 0.20).
Memory (推算 on SB9's and SB4 / SB6 / SB7's measured peaks, against the rule line 0.80 x 85.1 GB = 68.1 GB) and disk:
report_memory().

  python metrix/sandbox/sb12/sb12_estimate.py [--run sb12|sb13|sb14|all]
"""
import argparse
import json
import math
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SB9_DIR = HERE.parent / "sb9"
for _p in (HERE, SB9_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import sb9_estimate as E9                   # noqa: E402  (SB9's estimate, read only)

ORDER = {"sb12": ("H1", "H2", "H3", "H4", "H5", "H6", "H7"), "sb13": ("GROW2-s1-101", "GROW2-s1-202"),
         "sb14": ("GROW2-101", "GROW2-202")}
LAYERS = {"H1": 28, "H2": 28, "H3": 28, "H4": 4, "H5": 4, "H6": 1, "H7": 1}      # Qwen3-1.7B: 28 decoder layers

# First estimates (seconds) before an operation kind has been measured once in the run: SB9's (conservative; every
# kind of the three runs is in it).
FIRST_ESTIMATE = dict(E9.FIRST_ESTIMATE)

# Simulated-clock smokes (run_sb<12|13|14>.py --smoke --sim-clock hard|soft): every operation of the smoke advances
# the clock by these seconds; SIM_ROWS: the designed schedules; SIM_EXPECT: the designed outcomes (checked by the
# tests against the replay of the time rules, simulate()).
_SIM = dict(E9._SIM)
SIM_COSTS = {"sb12": {"hard": dict(_SIM, step_GROW=30.0), "soft": dict(_SIM, step_GROW=32.0)},
             "sb13": {"hard": dict(_SIM, step_GROW=40.0), "soft": dict(_SIM, step_GROW=90.0)},
             "sb14": {"hard": dict(_SIM, step_GROW=60.0), "soft": dict(_SIM, step_GROW=145.0)}}
# sb12: {config: reach step (None: never)}; sb13: {unit: (switch, s*)}; sb14: {unit: (switch, s*)} (stage 2)
SIM_ROWS = {"sb12": {n: 12 for n in ORDER["sb12"]},
            "sb13": {"GROW2-s1-101": (12, 24), "GROW2-s1-202": (12, 24)},
            "sb14": {"GROW2-101": (6, 15), "GROW2-202": (6, 15)}}
SIM_EXPECT = {"sb12": {"hard": dict({n: "DONE" for n in ORDER["sb12"][:6]}, H7="CUT"),
                       "soft": dict({n: "DONE" for n in ORDER["sb12"][:6]}, H7="NOT_RUN")},
              "sb13": {"hard": {"GROW2-s1-101": "DONE", "GROW2-s1-202": "CUT"},
                       "soft": {"GROW2-s1-101": "DONE", "GROW2-s1-202": "NOT_RUN"}},
              "sb14": {"hard": {"GROW2-101": "DONE", "GROW2-202": "CUT"},
                       "soft": {"GROW2-101": "DONE", "GROW2-202": "NOT_RUN"}}}
SMOKE_COUNTS = E9.SMOKE_COUNTS


def sim_rows(run, name):
    return dict(SIM_ROWS[run]) if name else {}


# ------------------------------------------------------------------------------------------------ the estimate

CASES = ("EXPECTED", "SLOW", "LATEST")
COARSE = 6
SCAN_EVERY, S_MAX = 12, 240                                             # parts B, C, D
FINE = {1: 3, 2: 3}                     # checks after the switch: every 3 steps (stage 1: OWNER_MESSAGE_PATCH.md item 1)
SEEDS = (101, 202)
ALL_LAYERS = 28
STEP_PER_LAYER = 0.001                                                  # 推算 (module docstring)
PER_LAYER_FACTOR = {"EXPECTED": 1.0, "SLOW": 2.0, "LATEST": 2.0}        # 推算
GEN_FACTOR = dict(E9.GEN_FACTOR)                                        # 推算 (1.05 / 1.15 / 1.15)
GROW_STATS = {"EXPECTED": 5.0, "SLOW": 15.0, "LATEST": 15.0}            # 推算
STAGE2_TOKENS = 1.5                                                     # 12 sentences per step against 8
SCHEDULE = {"sb12": {"EXPECTED": 120, "SLOW": 180, "LATEST": None},     # 假设 (module docstring)
            "sb13": {"EXPECTED": (60, 120), "SLOW": (60, 180), "LATEST": (48, None)},
            "sb14": {"EXPECTED": (6, 120), "SLOW": (0, 180), "LATEST": (0, None)}}
DICT_KEYS = {1: 1808, 2: 3511}             # the real TRAIN files' dictionaries (sb12/acceptance/dictionary_stdout.txt)
HIDDEN = 2048
SB9_ROWS = 1 << 18
GEN_N, GEN_BATCH = E9.GEN_N, E9.GEN_BATCH
GB = 1e9
SB9_RESULT = SB9_DIR / "results" / "sb9_result.json"


def table_bytes(n_layers, stage):
    return n_layers * DICT_KEYS[stage] * HIDDEN * 4


def _stats(v):
    return {"mean": statistics.fmean(v), "max": max(v), "n": len(v)}


def measured():
    """The measured values and their sources: sb9_estimate.measured() and SB9's A100 result."""
    m, src = E9.measured()
    r9 = json.loads(SB9_RESULT.read_text(encoding="utf-8"))
    if r9.get("smoke") or (r9.get("device") or {}).get("name") != "NVIDIA A100 80GB PCIe":
        raise SystemExit("REFUSED: SB9's result is not an A100 80GB PCIe result")
    by = {}
    for u in r9["units"]:
        k = len(u["config"]["layers"])
        by.setdefault(k, {"scan": [], "step": [], "evaluation": []})
        by[k]["scan"] += [c["check_seconds"] for c in u["checks"]]
        by[k]["step"] += [e["step_seconds"] for e in u["log"]]
        by[k]["evaluation"].append(u["seconds"]["evaluation"])
    units = r9["units"]
    m["sb9_scan"] = _stats(by[1]["scan"] + by[4]["scan"])
    m["sb9_scan_1"], m["sb9_scan_4"] = _stats(by[1]["scan"]), _stats(by[4]["scan"])
    m["sb9_step"] = _stats(by[1]["step"] + by[4]["step"])
    m["sb9_step_1"], m["sb9_step_4"] = _stats(by[1]["step"]), _stats(by[4]["step"])
    m["sb9_evaluation"] = _stats(by[1]["evaluation"] + by[4]["evaluation"])
    m["sb9_state_sha_n"] = _stats([u["seconds"]["state_sha_n"] for u in units])
    m["sb9_load"] = _stats([u["seconds"]["load"] for u in units if "load" in u["seconds"]])
    m["sb9_verify_n"] = _stats([u["seconds"]["verify_n"] for u in units if "verify_n" in u["seconds"]])
    for k in ("sb9_scan", "sb9_scan_1", "sb9_scan_4", "sb9_step", "sb9_step_1", "sb9_step_4", "sb9_evaluation",
              "sb9_state_sha_n", "sb9_load", "sb9_verify_n"):
        src[k] = "SB9 A100 (sb9_result.json units: %s)" % k[4:]
    m["scan_per_layer"] = max(0.0, (m["sb9_scan_4"]["mean"] - m["sb9_scan_1"]["mean"]) / 3)
    src["scan_per_layer"] = "SB9 A100: (mean scan with 4 layers - mean scan with 1 layer) / 3"
    m["sb9_memory"] = {"1": {k: v["max_memory_reserved"] for k, v in units[0]["memory"].items()},
                       "4": {k: v["max_memory_reserved"] for k, v in units[2]["memory"].items()},
                       "total": r9["device"]["total_memory"]}
    src["sb9_memory"] = "SB9 A100 units G1 (1 layer) and G3 (4 layers): memory.<kind>.max_memory_reserved"
    return m, src


def _pick(case):
    return "mean" if case == "EXPECTED" else "max"


def scan_factor(case, m, n_layers):
    """The scoring factor of n_layers against SB9's 1-layer scan (推算: SB9's measured per-layer rise)."""
    return 1.0 + PER_LAYER_FACTOR[case] * m["scan_per_layer"] * (n_layers - 1) / m["sb9_scan_1"]["mean"]


def step_seconds(case, m, stage, n_layers):
    """GROW2's step (推算 on SB9's measured step; module docstring)."""
    base = m["sb9_step"][_pick(case)] + PER_LAYER_FACTOR[case] * STEP_PER_LAYER * (n_layers - 1)
    return base * (STAGE2_TOKENS if stage == 2 else 1.0)


def costs(case, m, n_layers):
    """{kind: (seconds, basis)} of one case for a configuration of n_layers injection layers."""
    p, sf, gf = _pick(case), scan_factor(case, m, n_layers), GEN_FACTOR[case]
    c = {"check_scan": (m["sb9_scan_1"][p] * sf, "SB9 实测 (1 层) x %.3f 推算 (%d 层)" % (sf, n_layers))}
    c["check_fine"] = c["check_scan"]
    c["evaluation"] = (m["sb9_evaluation"][p] * sf, "SB9 实测 x %.3f 推算" % sf)
    for k in ("check_coarse", "check_other", "check_end", "d2prime"):
        c[k] = (m[k][p] * sf, "SB6 / SB7 实测 x %.3f 推算" % sf)
    for g in ("gsm8k", "ifeval"):
        nb = math.ceil(GEN_N[g] / GEN_BATCH)
        c["gen_%s" % g] = (m["gen_%s" % g][p] / nb * gf, "SB4 / SB6 / SB7 实测 per batch x %.2f 推算" % gf)
    c["load"] = (m["sb9_load"][p], "SB9 实测")
    c["verify_n"] = (m["sb9_verify_n"][p], "SB9 实测")
    c["state_sha_n"] = (m["sb9_state_sha_n"][p], "SB9 实测")
    c["grow_stats"] = (GROW_STATS[case], "推算")
    for kind, src_kind, stage in (("save_tables", "save", 1), ("hash_file", "hash_file", 1),
                                  ("load_tables", "reload", 1)):
        r = table_bytes(n_layers, stage) / m["checkpoint_bytes"]["mean"]
        c[kind] = (max(1.0, m[src_kind][p] * r), "推算 (实测 %s x %.4f by bytes, floor 1 s)" % (src_kind, r))
    c["step_GROW1"] = (step_seconds(case, m, 1, n_layers), "推算 (SB9 实测 + %d 层)" % (n_layers - 1))
    c["step_GROW2"] = (step_seconds(case, m, 2, n_layers), "推算 (SB9 实测 + %d 层, x %.1f)" % (n_layers - 1,
                                                                                         STAGE2_TOKENS))
    return c


def _op(c, kind, step_kind=None):
    sec, basis = c[step_kind or kind]
    return (kind, sec, basis)


def scan_ops(c, reach, cap=S_MAX):
    end = reach if reach is not None and reach <= cap else cap
    o = []
    for q in range(1, end + 1):
        o.append(_op(c, "step_GROW", "step_GROW1"))
        if q % SCAN_EVERY == 0:
            o.append(_op(c, "check_scan"))
    return o


def stage_ops(c, stage, sw, ss, s_max):
    """E2B's rule (coarse every 6 steps up to the switch, a check every FINE[stage] steps after it, the other batch
    scored at s*; never: one both-batch scoring at s_max)."""
    ss = None if ss is not None and ss > s_max else ss
    o = []
    for q in range(1, (ss or s_max) + 1):
        o.append(_op(c, "step_GROW", "step_GROW%d" % stage))
        if q <= sw and q % COARSE == 0:
            o.append(_op(c, "check_coarse"))
        if q > sw and (q - sw) % FINE[stage] == 0:
            o.append(_op(c, "check_fine"))
        if ss is not None and q == ss:
            o.append(_op(c, "check_other"))
        if ss is None and q == s_max:
            o.append(_op(c, "check_end"))
    return o


def measure_ops(c, gsm8k_n=GEN_N["gsm8k"], ifeval_n=GEN_N["ifeval"]):
    return ([_op(c, "evaluation"), _op(c, "d2prime")] +
            [_op(c, "gen_gsm8k")] * math.ceil(gsm8k_n / GEN_BATCH) +
            [_op(c, "gen_ifeval")] * math.ceil(ifeval_n / GEN_BATCH))


def run_ops(run, case, m, caps=None, n_layers=ALL_LAYERS, units=None, **kw):
    """{unit: [(kind, seconds, basis)]} in the run's order of operations (run_sb<12|13|14>.py's unit functions).
    caps: a smaller step cap; units: fewer units; n_layers: the selected configuration's layers (SB13, SB14)."""
    caps = caps or {}
    out = {}
    for i, unit in enumerate(units or ORDER[run]):
        c = costs(case, m, LAYERS[unit] if run == "sb12" else n_layers)
        o = [_op(c, "load"), _op(c, "verify_n")] if i == 0 else []
        if run == "sb12":
            o += scan_ops(c, SCHEDULE["sb12"][case], caps.get("sb12", S_MAX))
            o += [_op(c, "grow_stats"), _op(c, "evaluation"), _op(c, "state_sha_n")]
        elif run == "sb13":
            sw, ss = SCHEDULE["sb13"][case]
            o += stage_ops(c, 1, sw, ss, caps.get(1, S_MAX))
            o += [_op(c, "grow_stats"), _op(c, "save_tables"), _op(c, "hash_file")] + measure_ops(c, **kw)
            o.append(_op(c, "state_sha_n"))
        else:
            sw, ss = SCHEDULE["sb14"][case]
            o += [_op(c, "hash_file"), _op(c, "load_tables"), _op(c, "check_end")]
            o += stage_ops(c, 2, sw, ss, caps.get(2, S_MAX))
            o += [_op(c, "grow_stats")] + measure_ops(c, **kw) + [_op(c, "state_sha_n")]
        out[unit] = o
    return out


def simulate(ops, run, order=None):
    _, EST4 = E9._paths()
    return EST4.simulate(ops, first=FIRST_ESTIMATE, order=order or ORDER[run])


def _fits(run, case, m, **kw):
    res, _ = simulate(run_ops(run, case, m, **kw), run, order=kw.get("units"))
    return all(r["status"] == "DONE" for r in res)


def _counts(n):
    return [n] + list(range((n - 1) // GEN_BATCH * GEN_BATCH, -1, -GEN_BATCH))


def suggest(run, case, m):
    """Where a unit would not finish: single changes (each alone) that let every unit finish (text; not applied)."""
    out = []
    if run != "sb12":
        g = next((x for x in _counts(GEN_N["gsm8k"]) if _fits(run, case, m, gsm8k_n=x)), None)
        if g is not None:
            out.append("GSM8K %d -> %d items" % (GEN_N["gsm8k"], g))
        f = next((x for x in _counts(GEN_N["ifeval"]) if _fits(run, case, m, ifeval_n=x)), None)
        if f is not None:
            out.append("IFEval %d -> %d items" % (GEN_N["ifeval"], f))
    key, step = ("sb12", SCAN_EVERY) if run == "sb12" else ((1, COARSE) if run == "sb13" else (2, COARSE))
    cap = next((x for x in range(S_MAX, 0, -step) if _fits(run, case, m, caps={key: x})), None)
    if cap is not None:
        out.append("%s step cap %d -> %d" % ("the scan's" if run == "sb12" else "stage-%d" % key, S_MAX, cap))
    if run != "sb12" and _fits(run, case, m, units=ORDER[run][:1]):
        out.append("one seed per run (each seed its own 60 minutes)")
    if not out:
        out.append("no single item suffices")
    return "; or ".join(out)


def sim_ops(run, name):
    """The operations of a simulated-clock smoke (the smoke's operation sequence and counts; constant costs)."""
    c = {k: (v, "sim") for k, v in SIM_COSTS[run][name].items()}
    c["step_GROW1"] = c["step_GROW2"] = c["step_GROW"]
    eb = SMOKE_COUNTS["eval_batches"]
    meas = [_op(c, "evaluation"), _op(c, "d2prime")] + [_op(c, "gen_gsm8k")] * eb["gsm8k"] + \
        [_op(c, "gen_ifeval")] * eb["ifeval"]
    out = {}
    for i, (unit, row) in enumerate(SIM_ROWS[run].items()):
        o = [_op(c, "load"), _op(c, "verify_n")] if i == 0 else []
        if run == "sb12":
            o += scan_ops(c, row) + [_op(c, "grow_stats"), _op(c, "evaluation"), _op(c, "state_sha_n")]
        elif run == "sb13":
            o += stage_ops(c, 1, row[0], row[1], S_MAX) + [_op(c, "grow_stats"), _op(c, "save_tables"),
                                                            _op(c, "hash_file")] + meas + [_op(c, "state_sha_n")]
        else:
            o += [_op(c, "hash_file"), _op(c, "load_tables"), _op(c, "check_end")] + \
                stage_ops(c, 2, row[0], row[1], S_MAX) + [_op(c, "grow_stats")] + meas + [_op(c, "state_sha_n")]
        out[unit] = o
    return out


# ------------------------------------------------------------------------------------------------------ report

def report(run, m):
    print("\n######## %s ########" % run.upper())
    for case in CASES:
        ops = run_ops(run, case, m)
        res, end = simulate(ops, run)
        print("\n== %s %s ==" % (run.upper(), case))
        print("  GROW2 step [推算 on SB9 实测]: stage 1 %.3f s (28 layers) / %.3f s (1 layer), stage 2 %.3f s (28 "
              "layers); scoring x %.3f (28 layers) [推算 on SB9 实测], generation x %.2f [推算]" % (
                  step_seconds(case, m, 1, 28), step_seconds(case, m, 1, 1), step_seconds(case, m, 2, 28),
                  scan_factor(case, m, 28), GEN_FACTOR[case]))
        s = SCHEDULE[run][case]
        print("  schedule [假设]: %s" % (
            "reach step %s for every configuration (None: NEVER, 240 steps)" % s if run == "sb12" else
            "(switch, s*) %s for both seeds (None: NEVER at 240)%s" % (
                s, "; the selected configuration taken as all layers (the slowest)")))
        total = 0.0
        for unit in ORDER[run]:
            by = {}
            for kind, sec, basis in ops[unit]:
                b = by.setdefault(kind, [0, 0.0, basis])
                b[0] += 1
                b[1] += sec
            sec_u = sum(v[1] for v in by.values())
            total += sec_u
            print("  %-13s %5.1f min: %s" % (unit, sec_u / 60, "; ".join(
                "%s x%d %.1f s [%s]" % (k, v[0], v[1], v[2]) for k, v in by.items())))
        print("  sum of every operation: %.1f min" % (total / 60))
        print("  replay of the time rules: %s; clock at the end %.1f min" % (
            "; ".join("%s %s%s" % (r["model"], r["status"], "" if r["stop"] is None else " (%s)" % r["stop"])
                      for r in res), end / 60))
        if any(r["status"] != "DONE" for r in res):
            print("  would not finish: %s. Single changes, each of which alone lets every unit finish (not "
                  "applied): %s" % (", ".join(r["model"] for r in res if r["status"] != "DONE"),
                                    suggest(run, case, m)))


def report_memory(m):
    mem9, mem = m["sb9_memory"], m["memory"]
    total = mem9["total"]
    line = 0.8 * total
    t9 = SB9_ROWS * HIDDEN * 4                                 # one SB9 table (2.15 GB)
    t1, t2 = table_bytes(ALL_LAYERS, 1), table_bytes(ALL_LAYERS, 2)
    n_bytes = m["checkpoint_bytes"]["mean"]
    print("\n== memory [推算 on measured peaks (max_memory_reserved); rule line 0.80 x %.1f GB = %.1f GB] ==" % (
        total / GB, line / GB))
    print("  tables, 28 layers: stage 1 %d rows = %.2f GB, stage 2 %d rows = %.2f GB (SB9: %.2f GB per layer)" % (
        DICT_KEYS[1], t1 / GB, DICT_KEYS[2], t2 / GB, t9 / GB))
    step1 = mem9["1"]["step_GROW"] - 3 * t9
    act = step1 - n_bytes
    rows = [("GROW2 step, 28 layers (stage 1)", step1 + 3 * t1 + 27 * 0.05 * GB,
             "SB9 G1 实测 %.1f - its table and RowAdam states 3 x %.2f + tables and states 3 x %.2f + 27 more "
             "injected layers x 0.05 (8 x 22 tokens x 2048 x 4 bytes x a few temporaries: generous)" % (
                 mem9["1"]["step_GROW"] / GB, t9 / GB, t1 / GB)),
            ("GROW2 step, 28 layers (stage 2, 12 sentences)", n_bytes + STAGE2_TOKENS * act + 3 * t2 + 27 * 0.05 * GB,
             "N %.2f + stage 1's activations %.2f x %.1f + tables and states 3 x %.2f + 27 x 0.05" % (
                 n_bytes / GB, act / GB, STAGE2_TOKENS, t2 / GB)),
            ("scan / check during training, 28 layers", mem9["1"]["check_scan"] - 3 * t9 + 3 * t2 + 1.1 * GB,
             "SB9 G1 实测 %.1f - 3 x %.2f + 3 x %.2f + injection temporaries <= 1.1" % (
                 mem9["1"]["check_scan"] / GB, t9 / GB, t2 / GB)),
            ("coarse / both-batch check, 28 layers", mem["check_coarse"] - 3 * n_bytes + n_bytes + 3 * t2 + 1.1 * GB,
             "SB6 / SB7 实测 %.1f - (N + AdamW states 3 x %.2f) + N + 3 x %.2f + 1.1" % (
                 mem["check_coarse"] / GB, n_bytes / GB, t2 / GB)),
            ("full DEV evaluation, 28 layers", mem9["1"]["evaluation"] - t9 + t2 + 1.1 * GB,
             "SB9 G1 实测 %.1f - its table %.2f + tables %.2f + temporaries <= 1.1" % (
                 mem9["1"]["evaluation"] / GB, t9 / GB, t2 / GB)),
            ("D2', 28 layers", mem["d2prime"] + t2 + 1.1 * GB, "SB4 / SB6 / SB7 实测 %.1f + tables + temporaries" % (
                mem["d2prime"] / GB)),
            ("generation, 28 layers", max(mem["gen_gsm8k"], mem["gen_ifeval"]) + t2,
             "SB4 / SB6 / SB7 实测 %.1f + tables" % (max(mem["gen_gsm8k"], mem["gen_ifeval"]) / GB)),
            ("grow_stats, 28 layers", mem9["4"]["grow_stats"] - 4 * t9 + t2 + 2.0 * GB,
             "SB9 G3 实测 %.1f - 4 x %.2f + tables + one forward over 32 training sentences (<= 2.0)" % (
                 mem9["4"]["grow_stats"] / GB, t9 / GB))]
    for name, v, basis in rows:
        print("  %-46s %5.1f GB %s  <- %s" % (name, v / GB, "below the line" if v < line else "ABOVE THE LINE",
                                               basis))
    print("\n== disk [推算] ==")
    print("  SB13 writes 2 table files of at most %.2f GB (28 layers x %d rows x 2048 x 4 bytes; 4 layers %.3f GB, 1 "
          "layer %.3f GB) to <work>/tables; SB12 and SB14 write no table file" % (
              t1 / GB, DICT_KEYS[1], table_bytes(4, 1) / GB, table_bytes(1, 1) / GB))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="sb12_estimate.py")
    ap.add_argument("--run", choices=("sb12", "sb13", "sb14", "all"), default="all")
    a = ap.parse_args(argv)
    SD, _ = E9._paths()
    SD.install_test_guard()
    print(SD.SANDBOX_LABEL)
    m, src = measured()
    print("实测 (measured):")
    for k in sorted(m):
        if k in ("memory", "schedule", "sb9_memory"):
            continue
        v = m[k]
        print("  %-17s %s  <- %s" % (k, ", ".join("%s %.4g" % kv for kv in v.items()) if isinstance(v, dict)
                                    else "%.4g" % v, src[k]))
    for case in CASES:
        for n in (28, 4, 1):
            c = costs(case, m, n)
            print("costs [%s, %d layers]: %s" % (case, n, "; ".join("%s %.2f s [%s]" % (k, v[0], v[1])
                                                                   for k, v in sorted(c.items()))))
    for run in (("sb12", "sb13", "sb14") if a.run == "all" else (a.run,)):
        report(run, m)
    report_memory(m)
    ok = True
    for run in ("sb12", "sb13", "sb14"):
        for name in SIM_COSTS[run]:
            res, end = simulate(sim_ops(run, name), run)
            got = {r["model"]: r["status"] for r in res}
            met = got == SIM_EXPECT[run][name]
            ok = ok and met
            print("simulated-clock smoke %s '%s': %s; clock %.1f min; designed outcome %s" % (
                run, name, "; ".join("%s %s%s" % (r["model"], r["status"], "" if not r["stop"] else " (%s)" %
                                                   r["stop"]) for r in res), end / 60,
                "met" if met else "NOT MET %s" % SIM_EXPECT[run][name]))
    print("RESULT: %s" % ("DONE" if ok else "SIM_EXPECT NOT MET"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
