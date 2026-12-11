"""SANDBOX：不是证据

GPU-time, memory and disk estimate of SB9, SB10 and SB11 (metrix/sandbox/sb9/OWNER_MESSAGE.md part F item 1;
metrix/CLAUDE.md section 12 items 1, 3, 6): the GPU seconds of every operation of run_sb9.py / run_sb10.py /
run_sb11.py in three cases (EXPECTED, SLOW, LATEST), each value marked 实测 (measured: the record it comes from) or 推算
(derived: the basis), the sum per unit, and a replay of the time rules (sb4_estimate.simulate: no unit starts at 55
minutes or later; no operation starts that would end after 60 minutes by 1.5 x the largest time of its kind so far,
FIRST_ESTIMATE before that) that shows what would not finish, and, where something would not finish, a single change
that lets every unit finish (a suggestion only; the runs do not change anything).

Measured (A100 80GB PCIe, the device of every record read; read only): SB6 and SB7
(metrix/sandbox/sb6|sb7/results/sb6|sb7_result.json, DIET on N: the latest runs of this pipeline): every coarse /
per-step / other-batch check, the both-batch scoring (check_end), the full DEV evaluation, D2' (method 4), GSM8K 200 and
IFEval 150 (seconds of the 7 / 5 batches), the model load, verify_n (state_sha256 of N), the save of a 6.88 GB float32
model file (with its state_sha256), its file sha256 (hash_file) and its reload; SB4 (sb4_result.json: N, F, A, R-T):
the same measurements, verify_n / state_sha (state_sha256 of the model, the function SB9-SB11 call on N after every
training), F's step; E2B (metrix/e2b/results/runs/F-stage1-<101|202|303>.json, F-rep4-<101|202|303>.json, DEV records
sb4_data allows): F's step seconds (every step of the log), the schedules (switch, s*) of F-stage1 and of F-rep4's stage
2, timing.save / timing.reload and the checkpoint bytes; the memory peaks (max_memory_reserved) of SB4, SB6, SB7.
Derived (推算):
- GROW's step = F's measured step (stage 1: F-stage1's 8 sentences; stage 2: F-rep4's 8 sentences x 1.5 for GROW's 12):
  an upper side -- GROW runs the same forward and the backward of the activations down to the lowest injection layer,
  but no weight gradient GEMMs and no AdamW over 1.7 B parameters; the n-gram hashing, row gather / scatter and RowAdam
  touch O(tokens x 2048) numbers. EXPECTED: the mean step; SLOW / LATEST: the largest single step measured (SB4 F's
  first step, 0.98 s) for every step.
- The injection on every scoring and generation path (A5 e): per injected layer and forward a few elementwise int64
  ops on the token ids, a gather of the hit rows, an index_copy and a torch.where over (batch, tokens, 2048) float32:
  memory traffic of a few x tokens x 8 KB against a decoder layer's GEMMs, plus about 30 kernel launches per injected
  layer. Scoring (checks, evaluation, D2'): x SCORE_FACTOR; generation (one token per decode step, the history cat and
  the hook's launches against a measured decode step of about 35 ms): x GEN_FACTOR.
- SB9's scan (batch 1 only) = E2B's per-step check of the target batch (check_fine) x SCORE_FACTOR.
- The A6 statistics (grow_stats: hashing the D1 DEV windows, the non-zero rows of 2^18 x 2048 per table): GROW_STATS.
- The table files (SB10 writes, SB11 reads): the measured 6.88 GB model file's save / hash_file / reload scaled by the
  bytes (4 layers: 4 x 2^18 x 2048 x 4 = 8.59 GB, x 1.248; 1 layer: 2.15 GB, x 0.312). SLOW / LATEST: + the largest
  state_sha256 of N (save, load: the tables_sha256 inside) or the largest reload (hash_file: the file read from disk
  again), scaled the same way.
- The schedules: no GROW run exists. EXPECTED: F's (SB9: F-stage1-101's s* on the 6-step scan grid, every
  configuration; SB10: F-stage1-101 / -202's (switch, s*); SB11: F-rep4-101 / -202's stage-2 (switch, s*) on the grid of
  a check every 3 steps). SLOW: switch and s* x 1.5 (switch rounded up to a coarse step). LATEST: never 0.80 (SB9: 120
  steps, 20 scans each; SB10: S_max 160 with EXPECTED's switch, every step checked after it; SB11: S_max 200 with
  EXPECTED's switch, a check every 3 steps after it). SB10 / SB11 take the 4-layer configurations (the larger files).
Memory (推算 on measured peaks, against the rule line 0.80 x 85.1 GB = 68.1 GB) and disk: printed by report_memory().

  python metrix/sandbox/sb9/sb9_estimate.py [--run sb9|sb10|sb11|all]
"""
import argparse
import math
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

ORDER = {"sb9": ("G1", "G2", "G3", "G4"), "sb10": ("GROW-s1-101", "GROW-s1-202"), "sb11": ("GROW-101", "GROW-202")}

# First estimates (seconds) before an operation kind has been measured once in the run (conservative: SB6's where the
# kind exists there; the GROW-only kinds as large as the evaluation's or a model file's).
FIRST_ESTIMATE = {"load": 120.0, "verify_n": 120.0, "step_GROW": 10.0, "check_scan": 90.0, "check_coarse": 120.0,
                  "check_fine": 90.0, "check_other": 90.0, "check_end": 120.0, "evaluation": 400.0, "d2prime": 150.0,
                  "gen_gsm8k": 300.0, "gen_ifeval": 300.0, "grow_stats": 120.0, "state_sha_n": 120.0,
                  "save_tables": 120.0, "hash_file": 120.0, "load_tables": 120.0}

# Simulated-clock smokes (run_sb<9|10|11>.py --smoke --sim-clock hard|soft): every operation of the smoke advances the
# clock by these seconds; SIM_ROWS: the designed schedules; SIM_EXPECT: the designed outcomes (checked by the tests
# against the replay of the time rules, simulate()).
_SIM = {"load": 5.0, "verify_n": 37.0, "step_GROW": 10.0, "check_scan": 8.0, "check_coarse": 16.0, "check_fine": 8.0,
        "check_other": 8.0, "check_end": 16.0, "evaluation": 114.0, "d2prime": 68.0, "gen_gsm8k": 60.0,
        "gen_ifeval": 80.0, "grow_stats": 5.0, "state_sha_n": 36.0, "save_tables": 18.0, "hash_file": 37.0,
        "load_tables": 20.0}
SIM_COSTS = {"sb9": {"hard": dict(_SIM, step_GROW=30.0), "soft": dict(_SIM, step_GROW=38.0)},
             "sb10": {"hard": dict(_SIM, step_GROW=40.0), "soft": dict(_SIM, step_GROW=90.0)},
             "sb11": {"hard": dict(_SIM, step_GROW=60.0), "soft": dict(_SIM, step_GROW=145.0)}}
# sb9: {config: reach step (None: never)}; sb10: {unit: (switch, s*)}; sb11: {unit: (switch, s*)} (stage 2)
SIM_ROWS = {"sb9": {"G1": 24, "G2": 24, "G3": 24, "G4": 24},
            "sb10": {"GROW-s1-101": (12, 24), "GROW-s1-202": (12, 24)},
            "sb11": {"GROW-101": (6, 15), "GROW-202": (6, 15)}}
SIM_EXPECT = {"sb9": {"hard": {"G1": "DONE", "G2": "DONE", "G3": "DONE", "G4": "CUT"},
                      "soft": {"G1": "DONE", "G2": "DONE", "G3": "DONE", "G4": "NOT_RUN"}},
              "sb10": {"hard": {"GROW-s1-101": "DONE", "GROW-s1-202": "CUT"},
                       "soft": {"GROW-s1-101": "DONE", "GROW-s1-202": "NOT_RUN"}},
              "sb11": {"hard": {"GROW-101": "DONE", "GROW-202": "CUT"},
                       "soft": {"GROW-101": "DONE", "GROW-202": "NOT_RUN"}}}
SMOKE_COUNTS = {"eval_batches": {"gsm8k": 7, "ifeval": 5}}


def sim_rows(run, name):
    return dict(SIM_ROWS[run]) if name else {}


# ------------------------------------------------------------------------------------------------ the estimate

CASES = ("EXPECTED", "SLOW", "LATEST")
COARSE = 6
SCAN_EVERY, SCAN_MAX = 6, 120
S_MAX = {1: 160, 2: 200}
FINE = {1: 1, 2: 3}
SEEDS = (101, 202)
SCORE_FACTOR = {"EXPECTED": 1.02, "SLOW": 1.10, "LATEST": 1.10}        # 推算 (module docstring)
GEN_FACTOR = {"EXPECTED": 1.05, "SLOW": 1.15, "LATEST": 1.15}          # 推算
GROW_STATS = {"EXPECTED": 5.0, "SLOW": 15.0, "LATEST": 15.0}           # 推算
STAGE2_TOKENS = 1.5                                                     # 12 sentences per step against F-rep4's 8
ROWS, HIDDEN = 1 << 18, 2048                                            # grow.ROWS; Qwen3-1.7B hidden_size
GEN_N = {"gsm8k": 200, "ifeval": 150}                                   # SB4's items (sb4_data.GSM8K_N / IFEVAL_N)
GEN_BATCH = 32                                                          # sb4_eval.GEN_BATCH
GB = 1e9


def table_bytes(n_layers):
    return n_layers * ROWS * HIDDEN * 4


def _paths():
    sys.path.insert(0, str(HERE.parent / "sb6"))
    import sb6_data as SDD                  # noqa: E402  (puts sb4, sb3 and metrix/e2b/src on sys.path)
    import sb4_estimate as EST4             # noqa: E402
    return SDD.SD, EST4


def _stats(v):
    return {"mean": statistics.fmean(v), "max": max(v), "n": len(v)}


def measured():
    """The measured values (module docstring) and their sources."""
    SD, EST4 = _paths()
    root = SD.REPO_ROOT / "metrix" / "sandbox"
    recs = {k: EST4.load_json(root / k / "results" / ("%s_result.json" % k)) for k in ("sb4", "sb6", "sb7")}
    for k, r in recs.items():
        if r.get("smoke") or (r.get("device") or {}).get("name") != "NVIDIA A100 80GB PCIe":
            raise SystemExit("REFUSED: %s is not an A100 80GB PCIe result" % k)
    units = [u for k in ("sb6", "sb7") for u in recs[k]["units"]]
    models4 = recs["sb4"]["models"]
    m, src = {}, {}
    for kind in ("coarse", "fine", "other"):
        m["check_%s" % kind] = _stats([c["check_seconds"] for u in units for c in u.get("checks") or []
                                       if c["check_kind"] == kind])
        src["check_%s" % kind] = "SB6 + SB7 checks of kind %s (%d)" % (kind, m["check_%s" % kind]["n"])

    def secs(kind, with_sb4=True):
        v = [u["seconds"][kind] for u in units if (u.get("seconds") or {}).get(kind)]
        if with_sb4:
            v += [mo["seconds"][kind] for mo in models4 if (mo.get("seconds") or {}).get(kind)]
        return v
    for kind in ("check_end", "evaluation", "d2prime", "gen_gsm8k", "gen_ifeval", "load", "hash_file"):
        m[kind] = _stats(secs(kind, kind not in ("check_end", "hash_file")))
        src[kind] = "SB6 + SB7%s seconds.%s (%d)" % ("" if kind in ("check_end", "hash_file") else " + SB4", kind,
                                                     m[kind]["n"])
    m["state_sha"] = _stats(secs("verify_n") + [mo["seconds"]["state_sha"] for mo in models4
                                                if (mo.get("seconds") or {}).get("state_sha")])
    src["state_sha"] = "SB4 + SB6 seconds.verify_n and SB4 seconds.state_sha: train.state_sha256 of the model (%d)" % \
        m["state_sha"]["n"]
    runs = SD.E2B_RESULTS / "runs"
    e1 = [EST4.load_json(runs / ("F-stage1-%d.json" % s)) for s in (101, 202, 303)]
    e2 = [EST4.load_json(runs / ("F-rep4-%d.json" % s)) for s in (101, 202, 303)]
    f4 = next(mo for mo in models4 if mo["name"] == "F")
    st1 = [e["step_seconds"] for r in e1 for e in r["log"]]
    st2 = [e["step_seconds"] for r in e2 for e in r["log"]]
    m["step_F1"] = {"mean": statistics.fmean(st1), "max": max(st1 + [f4["step_seconds"]["max"]]), "n": len(st1)}
    src["step_F1"] = "E2B F-stage1-<101|202|303> log step_seconds (%d steps; max also SB4 F's %.3f s)" % (
        len(st1), f4["step_seconds"]["max"])
    m["step_F2"] = {"mean": statistics.fmean(st2), "max": max(st2 + [f4["step_seconds"]["max"]]), "n": len(st2)}
    src["step_F2"] = "E2B F-rep4-<101|202|303> stage-2 log step_seconds (%d steps; 8 sentences per step)" % len(st2)
    m["save"] = _stats(secs("save", False) + [r["timing"]["save"] for r in e1 + e2])
    src["save"] = "SB6 seconds.save + E2B F-stage1 / F-rep4 timing.save: a 6.88 GB float32 model file (%d)" % \
        m["save"]["n"]
    m["reload"] = _stats(secs("reload", False) + [r["timing"]["reload"] for r in e2 if r["timing"].get("reload")])
    src["reload"] = "SB7 seconds.reload + E2B F-rep4 timing.reload (%d)" % m["reload"]["n"]
    m["checkpoint_bytes"] = _stats([c["bytes"] for r in e1 + e2 for c in r.get("checkpoints", [])])
    src["checkpoint_bytes"] = "E2B F-stage1 / F-rep4 checkpoints[].bytes"
    m["schedule"] = {"s1": {r["seed"]: (r["stop"]["switch_step"], r["stop"]["s_star"]) for r in e1},
                     "s2": {r["seed"]: (r["stop"]["switch_step"], r["stop"]["s_star"]) for r in e2}}
    src["schedule"] = "E2B F-stage1 / F-rep4 stop.switch_step, stop.s_star"
    peaks = {}
    for k in ("sb4", "sb6", "sb7"):
        for kind, v in recs[k]["memory_peaks"].items():
            peaks[kind] = max(peaks.get(kind, 0), v["max_memory_reserved"])
    m["memory"] = dict(peaks, total=recs["sb6"]["device"]["total_memory"])
    src["memory"] = "SB4 / SB6 / SB7 memory_peaks (max_memory_reserved)"
    return m, src


def _pick(case):
    return "mean" if case == "EXPECTED" else "max"


def step_seconds(case, m, stage):
    """GROW's step (推算; module docstring)."""
    base = m["step_F1" if stage == 1 else "step_F2"][_pick(case)]
    return base * (STAGE2_TOKENS if stage == 2 else 1.0)


def costs(case, m, n_layers):
    """{kind: (seconds, basis)} of one case."""
    p, sf, gf = _pick(case), SCORE_FACTOR[case], GEN_FACTOR[case]
    r = table_bytes(n_layers) / m["checkpoint_bytes"]["mean"]
    c = {k: (m[k][p] * sf, "实测 x %.2f 推算" % sf) for k in ("check_coarse", "check_fine", "check_other", "check_end",
                                                         "evaluation", "d2prime")}
    c["check_scan"] = (m["check_fine"][p] * sf, "实测 check_fine x %.2f 推算" % sf)
    for g in ("gsm8k", "ifeval"):
        nb = math.ceil(GEN_N[g] / GEN_BATCH)
        c["gen_%s" % g] = (m["gen_%s" % g][p] / nb * gf, "实测 per batch x %.2f 推算" % gf)
    c["load"] = (m["load"][p], "实测")
    c["verify_n"] = (m["state_sha"][p], "实测")
    c["state_sha_n"] = (m["state_sha"][p], "实测")
    c["grow_stats"] = (GROW_STATS[case], "推算")
    if case == "EXPECTED":
        c["save_tables"] = (m["save"]["mean"] * r, "推算 (实测 save x %.3f)" % r)
        c["hash_file"] = (m["hash_file"]["mean"] * r, "推算 (实测 hash_file x %.3f)" % r)
        c["load_tables"] = (m["reload"]["mean"] * r, "推算 (实测 reload x %.3f)" % r)
    else:
        c["save_tables"] = ((m["save"]["max"] + m["state_sha"]["max"]) * r, "推算 ((save + state_sha) x %.3f)" % r)
        c["hash_file"] = ((m["hash_file"]["max"] + m["reload"]["max"]) * r, "推算 ((hash_file + reload) x %.3f)" % r)
        c["load_tables"] = ((m["reload"]["max"] + m["state_sha"]["max"]) * r,
                            "推算 ((reload + state_sha) x %.3f)" % r)
    c["step_GROW1"] = (step_seconds(case, m, 1), "推算 (F-stage1 实测)")
    c["step_GROW2"] = (step_seconds(case, m, 2), "推算 (F-rep4 实测 x %.1f)" % STAGE2_TOKENS)
    return c


def on_grid(sw, ss, fine):
    return sw + fine * math.ceil((ss - sw) / fine)


def schedules(case, m):
    """{"sb9": reach or None, "sb10": {seed: (switch, s* or None)}, "sb11": {seed: (switch, s* or None)}} (推算)."""
    s1, s2 = m["schedule"]["s1"], m["schedule"]["s2"]
    reach = SCAN_EVERY * math.ceil(s1[101][1] / SCAN_EVERY)
    out = {"sb9": reach, "sb10": {}, "sb11": {}}
    for seed in SEEDS:
        sw1, ss1 = s1[seed]
        sw2, ss2 = s2[seed]
        ss2 = on_grid(sw2, ss2, FINE[2])
        if case == "SLOW":
            out["sb9"] = min(SCAN_EVERY * math.ceil(1.5 * s1[101][1] / SCAN_EVERY), SCAN_MAX)
            sw1, ss1 = min(COARSE * math.ceil(1.5 * sw1 / COARSE), S_MAX[1] - COARSE), min(math.ceil(1.5 * ss1),
                                                                                         S_MAX[1])
            sw2n = min(COARSE * math.ceil(1.5 * sw2 / COARSE), S_MAX[2] - COARSE)
            ss2 = min(on_grid(sw2n, max(math.ceil(1.5 * s2[seed][1]), sw2n + 1), FINE[2]), S_MAX[2])
            sw2 = sw2n
        elif case == "LATEST":
            out["sb9"] = None
            ss1, ss2 = None, None
        out["sb10"][seed] = (sw1, ss1)
        out["sb11"][seed] = (sw2, ss2)
    return out


def checks_after(q, sw, ss, fine, s_max):
    """The check kinds after step q (E2B's rule with a finer check every `fine` steps after the switch); ss None:
    NEVER (one both-batch scoring at S_max)."""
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


def _op(c, kind, step_kind=None):
    sec, basis = c[step_kind or kind]
    return (kind, sec, basis)


def scan_ops(c, reach, cap=SCAN_MAX):
    end = reach if reach is not None and reach <= cap else cap
    o = []
    for q in range(1, end + 1):
        o.append(_op(c, "step_GROW", "step_GROW1"))
        if q % SCAN_EVERY == 0:
            o.append(_op(c, "check_scan"))
    return o


def stage_ops(c, stage, sw, ss, s_max):
    ss = None if ss is not None and ss > s_max else ss
    o = []
    for q in range(1, (ss or s_max) + 1):
        o.append(_op(c, "step_GROW", "step_GROW%d" % stage))
        o += [_op(c, k) for k in checks_after(q, sw, ss, FINE[stage], s_max)]
    return o


def measure_ops(c, gsm8k_n=GEN_N["gsm8k"], ifeval_n=GEN_N["ifeval"]):
    return ([_op(c, "evaluation"), _op(c, "d2prime")] +
            [_op(c, "gen_gsm8k")] * math.ceil(gsm8k_n / GEN_BATCH) +
            [_op(c, "gen_ifeval")] * math.ceil(ifeval_n / GEN_BATCH))


def run_ops(run, case, m, caps=None, **kw):
    """{unit: [(kind, seconds, basis)]} in the run's order of operations (module docstring; run_sb<9|10|11>.py's unit
    functions); caps: a smaller step cap (suggestions only)."""
    caps = caps or {}
    sched = schedules(case, m)
    out = {}
    for i, unit in enumerate(ORDER[run]):
        n_layers = 1 if run == "sb9" and unit in ("G1", "G2") else 4
        c = costs(case, m, n_layers)
        o = [_op(c, "load"), _op(c, "verify_n")] if i == 0 else []
        if run == "sb9":
            o += scan_ops(c, sched["sb9"], caps.get("sb9", SCAN_MAX))
            o += [_op(c, "grow_stats"), _op(c, "evaluation"), _op(c, "state_sha_n")]
        elif run == "sb10":
            sw, ss = sched["sb10"][SEEDS[i]]
            o += stage_ops(c, 1, sw, ss, caps.get(1, S_MAX[1]))
            o += [_op(c, "grow_stats"), _op(c, "save_tables"), _op(c, "hash_file")] + measure_ops(c, **kw)
            o.append(_op(c, "state_sha_n"))
        else:
            sw, ss = sched["sb11"][SEEDS[i]]
            o += [_op(c, "hash_file"), _op(c, "load_tables"), _op(c, "check_end")]
            o += stage_ops(c, 2, sw, ss, caps.get(2, S_MAX[2]))
            o += [_op(c, "grow_stats")] + measure_ops(c, **kw) + [_op(c, "state_sha_n")]
        out[unit] = o
    return out


def simulate(ops, run):
    _, EST4 = _paths()
    return EST4.simulate(ops, first=FIRST_ESTIMATE, order=ORDER[run])


def _fits(run, case, m, **kw):
    res, _ = simulate(run_ops(run, case, m, **kw), run)
    return all(r["status"] == "DONE" for r in res)


def _counts(n):
    return [n] + list(range((n - 1) // GEN_BATCH * GEN_BATCH, -1, -GEN_BATCH))


def suggest(run, case, m):
    """Where a unit would not finish: single changes (each alone) that let every unit finish (text; not applied)."""
    out = []
    if run != "sb9":
        g = next((x for x in _counts(GEN_N["gsm8k"]) if _fits(run, case, m, gsm8k_n=x)), None)
        if g is not None:
            out.append("GSM8K %d -> %d items" % (GEN_N["gsm8k"], g))
        f = next((x for x in _counts(GEN_N["ifeval"]) if _fits(run, case, m, ifeval_n=x)), None)
        if f is not None:
            out.append("IFEval %d -> %d items" % (GEN_N["ifeval"], f))
    key, top, step = ("sb9", SCAN_MAX, SCAN_EVERY) if run == "sb9" else ((1, S_MAX[1], COARSE) if run == "sb10" else
                                                                       (2, S_MAX[2], COARSE))
    cap = next((x for x in range(top, 0, -step) if _fits(run, case, m, caps={key: x})), None)
    if cap is not None:
        out.append("%s step cap %d -> %d" % ("the scan's" if run == "sb9" else "stage-%d" % key, top, cap))
    if not out:
        out.append("no single item suffices: run the last unit as a run of its own (its own 60 minutes)")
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
        if run == "sb9":
            o += scan_ops(c, row) + [_op(c, "grow_stats"), _op(c, "evaluation"), _op(c, "state_sha_n")]
        elif run == "sb10":
            o += stage_ops(c, 1, row[0], row[1], S_MAX[1]) + [_op(c, "grow_stats"), _op(c, "save_tables"),
                                                               _op(c, "hash_file")] + meas + [_op(c, "state_sha_n")]
        else:
            o += [_op(c, "hash_file"), _op(c, "load_tables"), _op(c, "check_end")] + \
                stage_ops(c, 2, row[0], row[1], S_MAX[2]) + [_op(c, "grow_stats")] + meas + [_op(c, "state_sha_n")]
        out[unit] = o
    return out


# ------------------------------------------------------------------------------------------------------ report

def report(run, m):
    print("\n######## %s ########" % run.upper())
    for case in CASES:
        sched = schedules(case, m)
        ops = run_ops(run, case, m)
        res, end = simulate(ops, run)
        print("\n== %s %s ==" % (run.upper(), case))
        print("  GROW step [推算]: stage 1 %.3f s, stage 2 %.3f s; scoring x %.2f, generation x %.2f [推算]" % (
            step_seconds(case, m, 1), step_seconds(case, m, 2), SCORE_FACTOR[case], GEN_FACTOR[case]))
        print("  schedule [推算]: %s" % (
            "reach step %s for every configuration (None: NEVER, 120 steps)" % sched["sb9"] if run == "sb9" else
            "; ".join("seed %d (switch, s*) %s" % (s, v) for s, v in sched[run].items()) +
            " (None: NEVER at S_max %d)" % S_MAX[1 if run == "sb10" else 2]))
        total = 0.0
        for unit in ORDER[run]:
            by = {}
            for kind, sec, basis in ops[unit]:
                b = by.setdefault(kind, [0, 0.0, basis])
                b[0] += 1
                b[1] += sec
            s = sum(v[1] for v in by.values())
            total += s
            print("  %-12s %5.1f min: %s" % (unit, s / 60, "; ".join(
                "%s x%d %.1f s [%s]" % (k, v[0], v[1], v[2]) for k, v in by.items())))
        print("  sum of every operation: %.1f min" % (total / 60))
        print("  replay of the time rules: %s; clock at the end %.1f min" % (
            "; ".join("%s %s%s" % (r["model"], r["status"], "" if r["stop"] is None else " (%s)" % r["stop"])
                      for r in res), end / 60))
        if any(r["status"] != "DONE" for r in res):
            print("  would not finish: %s. Single change that lets every unit finish (not applied): %s" % (
                ", ".join(r["model"] for r in res if r["status"] != "DONE"), suggest(run, case, m)))


def report_memory(m):
    mem = m["memory"]
    total = mem["total"]
    line = 0.8 * total
    t4, t1 = table_bytes(4), table_bytes(1)
    print("\n== memory [推算 on measured peaks (max_memory_reserved, SB4 / SB6 / SB7); rule line 0.80 x %.1f GB = "
          "%.1f GB] ==" % (total / GB, line / GB))
    n_bytes = m["checkpoint_bytes"]["mean"]
    step_f = mem["step_none"]
    act = step_f - 4 * n_bytes
    rows = [("GROW step, 4 layers (stage 1)", n_bytes + 3 * t4 + act,
             "N %.2f + tables %.2f + RowAdam states 2 x %.2f + F's activations %.2f (SB4 step_none %.1f - N, grads, "
             "AdamW 4 x %.2f)" % (n_bytes / GB, t4 / GB, t4 / GB, act / GB, step_f / GB, n_bytes / GB)),
            ("GROW step, 4 layers (stage 2, 12 sentences)", n_bytes + 3 * t4 + STAGE2_TOKENS * act,
             "as stage 1 with the activations x %.1f" % STAGE2_TOKENS),
            ("GROW step, 1 layer", n_bytes + 3 * t1 + act, "as above with 1 table"),
            ("check during training, 4 layers", mem["check_coarse"] - 3 * n_bytes + n_bytes + 3 * t4,
             "SB6 / SB7 check peak %.1f - (N + AdamW states 3 x %.2f, resident then) + N + tables and RowAdam "
             "3 x %.2f" % (mem["check_coarse"] / GB, n_bytes / GB, t4 / GB)),
            ("full DEV evaluation, 4 layers", mem["evaluation"] + t4 + 1.1 * GB,
             "measured %.1f (N; RowAdam freed) + tables %.2f + injection temporaries <= 1.1 (4 x 32 x 2048 tokens x "
             "2048 x 4 bytes)" % (mem["evaluation"] / GB, t4 / GB)),
            ("D2', 4 layers", mem["d2prime"] + t4 + 1.1 * GB, "measured %.1f + tables + temporaries" % (
                mem["d2prime"] / GB)),
            ("generation, 4 layers", max(mem["gen_gsm8k"], mem["gen_ifeval"]) + t4,
             "measured %.1f + tables (one token per decode step: temporaries negligible)" % (
                 max(mem["gen_gsm8k"], mem["gen_ifeval"]) / GB))]
    for name, v, basis in rows:
        print("  %-45s %5.1f GB %s  <- %s" % (name, v / GB, "below the line" if v < line else "ABOVE THE LINE",
                                               basis))
    print("  CPU memory: save_tables copies the tables to the CPU (%.2f GB); load_tables reads the file into the CPU "
          "(%.2f GB) before the copy to the GPU" % (t4 / GB, t4 / GB))
    print("\n== disk [推算] ==")
    print("  SB10 writes 2 table files of %.2f GB (4 layers; 1 layer: %.2f GB) to <work>/tables = %.2f GB; "
          "run_sb10.py refuses to start below 2 x the file + 1 GB free; SB9 and SB11 write no table file" % (
              t4 / GB, t1 / GB, 2 * t4 / GB))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="sb9_estimate.py")
    ap.add_argument("--run", choices=("sb9", "sb10", "sb11", "all"), default="all")
    a = ap.parse_args(argv)
    SD, _ = _paths()
    SD.install_test_guard()
    print(SD.SANDBOX_LABEL)
    m, src = measured()
    print("实测 (measured):")
    for k in sorted(m):
        if k in ("memory", "schedule"):
            continue
        print("  %-17s %s  <- %s" % (k, ", ".join("%s %.4g" % (x, v) for x, v in m[k].items()), src[k]))
    print("  %-17s %s  <- %s" % ("schedule", m["schedule"], src["schedule"]))
    for case in CASES:
        c = costs(case, m, 4)
        print("costs [%s, 4 layers]: %s" % (case, "; ".join("%s %.2f s [%s]" % (k, v[0], v[1])
                                                            for k, v in sorted(c.items()))))
    for run in (("sb9", "sb10", "sb11") if a.run == "all" else (a.run,)):
        report(run, m)
    report_memory(m)
    ok = True
    for run in ("sb9", "sb10", "sb11"):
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
