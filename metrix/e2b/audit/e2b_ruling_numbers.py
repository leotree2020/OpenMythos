#!/usr/bin/env python3
"""METRIX-E2B, the numbers of the stop-point-1 ruling (metrix/e2b/tasks/E2B_STOP1_RULING_OWNER_MESSAGE.md, part A
items 1-6; with the original message metrix/e2b/tasks/E2B_THREE_IN_ONE_OWNER_MESSAGE.md, part A items 4, 5, 7):

  1. the measured basis of T (ruling item 2): SB2 6-step rises, SB1 12-step rises; the SB1 stage-1 12-step maximum
     (0.40 + it >= 0.80 -> stop point 1);
  2. the basis of the step caps (ruling item 3): first step with a >= 0.80 on the E2 data (SB2, E2 formal run) and
     on SB1 (reference);
  3. the compute estimate with the P1 rule (ruling item 1), the caps of item 3 and the U1 reading of the upper bound
     (ruling item 4): upper bound, expected value, H, the margin; if H > 12 h, F-rep1 130 (ruling item 4);
  4. the switch step of every SB2 run under the new T (ruling part B item 4) and the replay of the new rule on the
     SB2 and E2 formal records (ruling item 6; original message C item 4 (5)(6));
  5. the inputs of the trigger-probability table of ST23-ST26 under the new T (original message A item 5);
  6. the effect of P1 on the time of each check (inference from the SB2 timings).

Pure arithmetic on CPU from committed records; no model, no TEST.
Inputs: metrix/sandbox/sb1/results/sb1_result.json and metrix/sandbox/sb2/results/sb2_result.json (SANDBOX, not
evidence; the measured basis, metrix/CLAUDE.md section 12 item 1); metrix/e2/results/runs/F-stage1-101.json,
F-stage1-202.json, Z-101.json (E2 formal run); metrix/e2/results/preflight_record.json (E2 formal preflight);
metrix/e2/audit/e2_selfcheck_values.json (kappa); metrix/e2/gpu_trial/redo_01/trial_record.json (E2 GPU trial);
metrix/e1-v1b/results/gate0_record.json (v1b G0.8).
Usage: python -I -B metrix/e2b/audit/e2b_ruling_numbers.py
"""
import json
import math
from fractions import Fraction as Fr
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
SB1 = REPO / "metrix/sandbox/sb1/results/sb1_result.json"
SB2 = REPO / "metrix/sandbox/sb2/results/sb2_result.json"
E2_RUNS = REPO / "metrix/e2/results/runs"
PREFLIGHT = REPO / "metrix/e2/results/preflight_record.json"
SELFCHECK = REPO / "metrix/e2/audit/e2_selfcheck_values.json"
E2_TRIAL = REPO / "metrix/e2/gpu_trial/redo_01/trial_record.json"
V1B_G0 = REPO / "metrix/e1-v1b/results/gate0_record.json"

STOP = Fr(4, 5)
T = {1: Fr(2, 5), 2: Fr(1, 5), 3: Fr(1, 5)}                      # ruling item 2
S_MAX = {"F-stage1": 160, "A-stage1": 160, "F-seq": 120, "A-seq": 120, "F-rep1": 150, "F-rep4": 200, "F-cons": 60}
STAGE = {"F-stage1": 1, "A-stage1": 1, "F-seq": 2, "A-seq": 2, "F-rep1": 2, "F-rep4": 2, "F-cons": 3}
METHOD = {"F-stage1": "F", "F-seq": "F", "F-rep4": "F", "F-rep1": "F", "F-cons": "F", "A-stage1": "A", "A-seq": "A"}
RULING_E2_MAX = {"stage 1": 75, "F-seq": 48, "A-seq": 48, "F-rep1": 55, "F-rep4": 69, "F-cons": 12}
RULING_SB1 = {"stage 1": 78, "F-seq": 54, "A-seq": 42, "F-rep4": 126}
COARSE = 6
SEEDS = 3
Z_STEPS, Z_COARSE = 30, 3
TEST_RATIO = 1.26
RAG_TEST_QA_RATIO = 1.5
CKPT_GB = 6.88
FRACTION_H = 0.875
FACTOR = 1.15
H_OWNER_LIMIT = 12.0
F_REP1_FALLBACK = 130
SB2_KIND = {"F-stage1": "F-stage1", "A-stage1": "A-stage1", "F-seq.stage2": "F-seq", "A-seq.stage2": "A-seq",
            "F-rep1.stage2": "F-rep1", "F-rep4.stage2": "F-rep4", "F-cons.stage3": "F-cons"}
E2_TRIAL_REDO_SECONDS = None     # read from the trial record


def f4(x):
    return "%.4f" % float(x)


def group_of(kind):
    return "stage 1" if STAGE[kind] == 1 else kind


# ---------------------------------------------------------------------------------------------------------- records

def sb2_runs():
    r = json.loads(SB2.read_text(encoding="utf-8"))
    out = []
    for run in r["runs"]:
        kind = SB2_KIND[run["stage"]]
        tk = "acq1" if run["target"] == "Acq1" else "acq2"
        ok = "acq2" if tk == "acq1" else "acq1"
        coarse, fine, other = [], [], []
        for c in run["checks"]:
            if c["kind"] == "check_full":
                coarse.append((c["step"], Fr(c[tk]), Fr(c[ok]), c["seconds"]))
            elif c["kind"] == "check_target":
                fine.append((c["step"], Fr(c[tk]), c["seconds"]))
            elif c["kind"] == "check_other":
                other.append((c["step"], Fr(c[ok]), c["seconds"]))
        out.append({"name": run["run"], "kind": kind, "a0": Fr(run["start"]["a0"]), "coarse": coarse, "fine": fine,
                    "other": other, "first": run["first_080"], "sb2_switch": run["switch_step"],
                    "rescore": run.get("switch_rescore")})
    return r, out


def sb1_stage_seqs():
    r = json.loads(SB1.read_text(encoding="utf-8"))
    n_acq1 = Fr(r["n_evaluation"]["acq1"])
    out = []
    for arm in r["arms"]:
        for stage in (1, 2):
            tk = "acq1" if stage == 1 else "acq2"
            seq = [(c["step"], Fr(c[tk]), Fr(c["acq1"]), Fr(c["acq2"])) for c in arm["checks"] if c["stage"] == stage]
            if stage == 1:
                kind = "A-stage1" if arm["arm"] == "A-seq" else "F-stage1"
            else:
                kind = {"F-seq": "F-seq", "F-replay": "F-rep4", "A-seq": "A-seq"}[arm["arm"]]
            out.append({"name": "SB1 %s stage %d" % (arm["arm"], stage), "arm": arm["arm"], "stage": stage,
                        "kind": kind, "seq": seq})
    return r, n_acq1, out


def e2_formal():
    out = []
    for name in ("F-stage1-101", "F-stage1-202"):
        r = json.loads((E2_RUNS / (name + ".json")).read_text(encoding="utf-8"))
        seq = [(c["step"], Fr(c["acq1"])) for c in r["checks"]]
        out.append({"name": "E2 " + name, "seq": seq, "stop": r["stop"], "a0": Fr(r["start"]["a0"])})
    return out


# ---------------------------------------------------------------------------------------------------------- part 1

def part1_T(sb2, sb1, n_acq1):
    print("== 1. Basis of T (ruling item 2) ==")
    best = {}
    for run in sb2:
        st = STAGE[run["kind"]]
        prev = (0, run["a0"])
        for step, a, _o, _s in run["coarse"]:
            rise = a - prev[1]
            key = 1 if st == 1 else 2
            if key not in best or rise > best[key][0]:
                best[key] = (rise, run["name"], prev[0], step, prev[1], a)
            prev = (step, a)
    for key, label in ((1, "stage 1"), (2, "stages 2 and 3")):
        rise, name, s0, s1, a0, a1 = best[key]
        print("  SB2 largest 6-step rise (coarse to coarse, a0 to the first coarse check included), %s: %s"
              " (%s, step %d -> %d: %s -> %s = %d/240)" % (label, f4(rise), name, s0, s1, f4(a0), f4(a1), rise * 240))
    print("  SB2 stage 3 has one run (F-cons-707, a0 %s >= T): one coarse check at step 6, no rise from below T"
          % f4([r for r in sb2 if r["kind"] == "F-cons"][0]["a0"]))
    # SB1 12-step rises, every stage
    rises12 = {}
    for s in sb1:
        seq = s["seq"]
        start = [(0, n_acq1)] if s["stage"] == 1 else []
        pts = start + [(st, a) for st, a, _1, _2 in seq]
        d = dict(pts)
        lst = []
        for st, a in pts:
            if st + 12 in d:
                lst.append((d[st + 12] - a, st, st + 12, a, d[st + 12]))
        rises12[s["name"]] = lst
    print("  SB1 (v1b data; checks every 12 steps until a >= 0.50, then every 6): rises between checks exactly 12 steps"
          " apart (stage 1 from N's Acq1 %s at step 0):" % f4(n_acq1))
    for name, lst in rises12.items():
        print("    %-22s %s" % (name, " ".join("%d->%d:%+.4f" % (b, c, float(r)) for r, b, c, _x, _y in lst)))
    st1 = [(r, n, b, c, x, y) for n, lst in rises12.items() if "stage 1" in n and "F-replay" not in n
           for r, b, c, x, y in lst]
    m1 = max(st1)
    print("  (SB1 F-replay stage 1 is the same training as SB1 F-seq stage 1 (same seed and data, identical checks)"
          " and is counted once)")
    print("  SB1 stage 1, largest 12-step rise: %s = %d/240 (%s, step %d -> %d: %s -> %s)"
          % (f4(m1[0]), m1[0] * 240, m1[1], m1[2], m1[3], f4(m1[4]), f4(m1[5])))
    st2 = [(r, n, b, c, x, y) for n, lst in rises12.items() if "stage 2" in n for r, b, c, x, y in lst]
    m2 = max(st2)
    print("  SB1 stage 2, largest 12-step rise: %s = %d/240 (%s, step %d -> %d: %s -> %s)"
          % (f4(m2[0]), m2[0] * 240, m2[1], m2[2], m2[3], f4(m2[4]), f4(m2[5])))
    s1 = T[1] + best[1][0]
    s2 = T[2] + best[2][0]
    s3 = T[1] + m1[0]
    s4 = T[2] + m2[0]
    print("  T stage 1 = 2/5 (96/240): 0.40 + SB2 stage-1 6-step max %s = %s (< 0.80: %s)"
          % (f4(best[1][0]), f4(s1), s1 < STOP))
    print("  T stage 1 = 2/5: 0.40 + SB1 stage-1 12-step max %s = %s (< 0.80: %s; ruling item 2: >= 0.80 -> stop"
          " point 1)" % (f4(m1[0]), f4(s3), s3 < STOP))
    print("  T stages 2, 3 = 1/5 (48/240): 0.20 + SB2 stage-2 6-step max %s = %s (< 0.80: %s)"
          % (f4(best[2][0]), f4(s2), s2 < STOP))
    print("  T stages 2, 3 = 1/5: 0.20 + SB1 stage-2 12-step max %s = %s (< 0.80: %s)" % (f4(m2[0]), f4(s4), s4 < STOP))
    if not (s1 < STOP and s2 < STOP and s3 < STOP and s4 < STOP):
        print("STOP POINT 1: T plus a measured rise reaches 0.80")
    print()
    return best, m1, m2, rises12


# ---------------------------------------------------------------------------------------------------------- part 2

def part2_caps(sb2, sb1, e2f):
    print("== 2. Basis of the step caps (ruling item 3): first check with a >= 0.80 ==")
    e2data, sb1data = {}, {}
    for run in sb2:
        e2data.setdefault(group_of(run["kind"]), []).append(("SB2 " + run["name"], run["first"]["step"],
                                                             Fr(run["first"]["a"]), run["first"]["at"]))
    for r in e2f:
        fs = next(((st, a) for st, a in r["seq"] if a >= STOP), None)
        e2data.setdefault("stage 1", []).append((r["name"], fs[0], fs[1], "check (every 3 after 0.50)"))
    for s in sb1:
        if s["arm"] == "F-replay" and s["stage"] == 1:
            continue
        fs = next(((st, a) for st, a, _1, _2 in s["seq"] if a >= STOP), None)
        key = "stage 1" if s["stage"] == 1 else s["kind"]
        sb1data.setdefault(key, []).append((s["name"], fs[0], fs[1]))
    caps = {"stage 1": S_MAX["F-stage1"], "F-seq": S_MAX["F-seq"], "A-seq": S_MAX["A-seq"],
            "F-rep1": S_MAX["F-rep1"], "F-rep4": S_MAX["F-rep4"], "F-cons": S_MAX["F-cons"]}
    ok_all = True
    print("  %-8s %-6s %-8s %-6s %-6s %-6s %-8s %s" % ("stage", "E2max", "ruling", "cap", "2xmax", "ok", "SB1", "runs"))
    for key in ("stage 1", "F-seq", "A-seq", "F-rep1", "F-rep4", "F-cons"):
        lst = e2data[key]
        mx = max(x[1] for x in lst)
        ok = caps[key] >= 2 * mx and mx == RULING_E2_MAX[key]
        ok_all = ok_all and ok
        sb1v = max((x[1] for x in sb1data.get(key, [])), default=None)
        print("  %-8s %-6d %-8d %-6d %-6d %-6s %-8s %s" % (
            key, mx, RULING_E2_MAX[key], caps[key], 2 * mx, "yes" if ok else "NO",
            "-" if sb1v is None else str(sb1v),
            "; ".join("%s %d (%s, %s)" % (n, st, f4(a), at) for n, st, a, at in lst)))
    for key, lst in sb1data.items():
        print("  SB1 (other data, reference) %-8s %s" % (key, "; ".join("%s %d (%s)" % (n, st, f4(a)) for n, st, a in lst)))
    for key, v in RULING_SB1.items():
        got = max(x[1] for x in sb1data[key])
        print("  ruling's SB1 value %-8s %d, record %d: %s" % (key, v, got, "equal" if v == got else "DIFFERENT"))
    print("  F-rep4 cap 200 / SB1 F-replay stage 2 (126) = %.4f (ruling item 3: 1.59)" % (S_MAX["F-rep4"] / 126))
    print("  caps >= 2 x the E2-data maximum and the ruling's maxima equal to the records: %s" % ok_all)
    print("  note: SB2 F-seq-707 and A-seq-707 crossed 0.80 between two coarse checks (step 48 is a coarse check;"
          " the true first step is <= 48); E2 formal checked every 3 steps after a >= 0.50 (the true first step can be"
          " earlier)")
    print()
    return e2data, sb1data


# ---------------------------------------------------------------------------------------------------------- part 3

def constants(sb2raw):
    c = dict(json.loads(PREFLIGHT.read_text(encoding="utf-8"))["preflight"]["measured_seconds"])
    full = [ch["seconds"] for r in sb2raw["runs"] for ch in r["checks"] if ch["kind"] == "check_full"]
    tgt = [ch["seconds"] for r in sb2raw["runs"] for ch in r["checks"] if ch["kind"] == "check_target"]
    oth = [ch["seconds"] for r in sb2raw["runs"] for ch in r["checks"] if ch["kind"] == "check_other"]
    c["t_coarse"] = max(full)
    c["t_fine"] = sum(tgt) / len(tgt)
    info = {"coarse (480, mixed)": (len(full), sum(full) / len(full), max(full)),
            "target batch alone (240)": (len(tgt), sum(tgt) / len(tgt), max(tgt)),
            "other batch alone (240)": (len(oth), sum(oth) / len(oth), max(oth))}
    kappa = float(json.loads(SELFCHECK.read_text(encoding="utf-8"))["rag"]["kappa_rag_over_plain"])
    return c, kappa, info


def run_terms(kind, steps, coarse, fine, other):
    return {METHOD[kind]: steps, "coarse": coarse, "fine": fine + other}


def upper_run(kind, s_max):
    """U1 (ruling item 4; stop-point report 2): T <= a0 is possible at every stage start, so the per-step zone can
    start at step 1: S_max per-step checks (target batch, 240) and no coarse check (the largest count: a coarse check
    at 6 and per step from 7 costs 1 x t_coarse + (S_max - 6) x t_fine, less); P1 (ruling item 1): one scoring of the
    other batch (240) after s*; the upper bound counts it for every run (a run that reaches 0.80 at S_max)."""
    return run_terms(kind, s_max, 0, s_max, 1)


def segments(per_run):
    def add(dst, src):
        for k, v in src.items():
            dst[k] = dst.get(k, 0) + v
    seg = {"1 data, preflight, N, RAG": {"G": 1, "load": 1, "ev": 1, "rag_dev": 1}}
    s2 = {"load": SEEDS, "save": SEEDS, "ev": SEEDS, "reload": SEEDS}
    for t in per_run["F-stage1"]:
        add(s2, t)
    add(s2, {"F": SEEDS * Z_STEPS, "coarse": SEEDS * Z_COARSE})
    seg["2 F stage 1 x3 + Z x3"] = s2
    for i, kind in ((3, "F-seq"), (4, "F-rep4"), (5, "F-rep1"), (6, "F-cons")):
        s = {"reload": SEEDS, "save": SEEDS, "ev": SEEDS}
        for t in per_run[kind]:
            add(s, t)
        seg["%d %s x3" % (i, kind)] = s
    s7 = {"load": SEEDS * 3, "reload": SEEDS, "save": 2 * SEEDS, "ev": 2 * SEEDS}
    for kind in ("A-stage1", "A-seq"):
        for t in per_run[kind]:
            add(s7, t)
    seg["7 A-seq x3 (A stage 1 + stage 2)"] = s7
    seg["8 selection freeze record"] = {}
    seg["TEST (after the Owner's approval)"] = {"load": 1, "reload": 21, "test": 22, "rag_test": 1}
    return seg


def seconds(terms, c, kappa, factor=1.0):
    unit = {"G": c["G"], "load": c["t_load"], "reload": c["t_reload"], "save": c["t_save"], "F": c["t_F"],
            "A": c["t_A"], "coarse": factor * c["t_coarse"], "fine": factor * c["t_fine"], "ev": c["t_ev"],
            "rag_dev": kappa * c["t_ev"], "test": TEST_RATIO * c["t_ev"],
            "rag_test": RAG_TEST_QA_RATIO * kappa * c["t_ev"]}
    return sum(n * unit[k] for k, n in terms.items())


def hours(seg, c, kappa, factor=1.0):
    return sum(seconds(t, c, kappa, factor) for t in seg.values()) / 3600


def h_for(x):
    return math.ceil(x / FRACTION_H * 2) / 2


def totals(seg):
    out = {}
    for t in seg.values():
        for k, v in t.items():
            out[k] = out.get(k, 0) + v
    return out


def upper_seg(s_max):
    return segments({k: [upper_run(k, s_max[k]) for _ in range(SEEDS)] for k in s_max})


def switch_of(run):
    """New rule (items 1, 2 as ruled): the first coarse check (steps 6, 12, ...) with a >= T, or step 0 if a0 >= T.
    SB2 coarse-checked exactly at 6, 12, ... until its own switch (a >= 0.70), so every coarse value the new rule
    needs before its switch is recorded. Returns (switch step, number of coarse checks, COARSE_JUMP step or None)."""
    t = T[STAGE[run["kind"]]]
    if run["a0"] >= t:
        return 0, 0, None
    n = 0
    for step, a, _o, _s in run["coarse"]:
        n += 1
        if a >= STOP:
            return None, n, step
        if a >= t:
            return step, n, None
    return None, n, None


def expected_runs(sb2):
    out = {}
    for r in sb2:
        sw, nco, jump = switch_of(r)
        s_star = r["first"]["step"]
        out.setdefault(r["kind"], []).append({"run": r["name"], "steps": s_star, "coarse": nco, "fine": s_star - sw,
                                              "switch": sw})
    return out


def part3_compute(sb2raw, sb2):
    print("== 3. Compute, H and the margin (ruling items 1, 3, 4; original message A item 7) ==")
    c, kappa, info = constants(sb2raw)
    print("  constants (seconds):")
    print("    E2 formal preflight (%s: preflight.measured_seconds):" % PREFLIGHT.relative_to(REPO))
    for k in ("G", "t_F", "t_A", "t_ev", "t_load", "t_save", "t_reload"):
        print("      %-8s %.6f" % (k, c[k]))
    print("    SB2 (%s; SANDBOX, the measured basis):" % SB2.relative_to(REPO))
    for k, (n, mean, mx) in info.items():
        print("      %-26s n %3d  mean %.4f  max %.4f" % (k, n, mean, mx))
    print("    t_coarse = max of the SB2 coarse checks = %.4f; t_fine = mean of the SB2 target-batch checks = %.4f"
          " (also used for the other-batch scoring of P1)" % (c["t_coarse"], c["t_fine"]))
    print("    kappa %.6f (E2 selfcheck); TEST evaluation %.2f x t_ev; RAG DEV kappa x t_ev, RAG TEST %.1f x kappa x t_ev"
          % (kappa, TEST_RATIO, RAG_TEST_QA_RATIO))
    print("  formula (hours): E = [G + n_load t_load + n_reload t_reload + n_save t_save + n_F t_F + n_A t_A"
          " + n_coarse t_coarse + n_fine t_fine + n_ev t_ev + n_rag_dev kappa t_ev + n_test 1.26 t_ev"
          " + n_rag_test 1.5 kappa t_ev] / 3600; n_fine counts the per-step checks and the other-batch scorings (P1)")
    print("  S_max: %s" % json.dumps(S_MAX))

    def report(s_max, label):
        seg = upper_seg(s_max)
        u = hours(seg, c, kappa)
        u2 = hours(seg, c, kappa, FACTOR)
        h = max(h_for(u), h_for(u2))
        print("  [%s] upper U1 counts %s" % (label, json.dumps(totals(seg), sort_keys=True)))
        print("  [%s] upper %.4f h / 0.875 = %.4f -> %.1f; checks x 1.15: upper %.4f h / 0.875 = %.4f -> %.1f;"
              " H = %.1f h (Owner limit %.1f h: %s)" % (label, u, u / FRACTION_H, h_for(u), u2, u2 / FRACTION_H,
                                                        h_for(u2), h, H_OWNER_LIMIT,
                                                        "within" if h <= H_OWNER_LIMIT else "EXCEEDED"))
        return seg, u, u2, h

    seg, u, u2, h = report(S_MAX, "caps of ruling item 3")
    used = dict(S_MAX)
    if h > H_OWNER_LIMIT:
        used = dict(S_MAX, **{"F-rep1": F_REP1_FALLBACK})
        seg, u, u2, h = report(used, "F-rep1 %d (ruling item 4)" % F_REP1_FALLBACK)
        if h > H_OWNER_LIMIT:
            print("STOP POINT 1: H > 12 h also with F-rep1 %d" % F_REP1_FALLBACK)
    ex = expected_runs(sb2)
    ex_per = {}
    print("  expected per training run (SB2 steps, new rule, + 1 other-batch scoring at s*):")
    for k in S_MAX:
        lst = ex[k]
        for e in lst:
            print("    %-9s %-14s switch %3d  coarse %2d  per-step %3d  steps %3d" % (
                k, e["run"], e["switch"], e["coarse"], e["fine"], e["steps"]))
        chosen = lst if len(lst) == SEEDS else [lst[0]] * SEEDS
        ex_per[k] = [run_terms(k, e["steps"], e["coarse"], e["fine"], 1) for e in chosen]
    print("    (F stage 1: the three SB2 seeds 707, 808, 909 stand for the three formal seeds; the other stages: the one"
          " SB2 run x 3; F-seq-707 and A-seq-707: step 48, where SB2 saw 0.80 crossed at a coarse check (the true first"
          " step is <= 48))")
    ex_seg = segments(ex_per)
    e_h = hours(ex_seg, c, kappa)
    print("  expected counts %s" % json.dumps(totals(ex_seg), sort_keys=True))
    print("  %-36s %10s %10s %10s" % ("segment (hours)", "upper", "upper x1.15", "expected"))
    for name in seg:
        print("  %-36s %10.3f %10.3f %10.3f" % (name, seconds(seg[name], c, kappa) / 3600,
                                                seconds(seg[name], c, kappa, FACTOR) / 3600,
                                                seconds(ex_seg[name], c, kappa) / 3600))
    print("  %-36s %10.3f %10.3f %10.3f" % ("total (H counts all of these)", u, u2, e_h))
    tt = totals(seg)
    print("  share of the checks in the upper bound: %.1f%%" % (
        100 * (tt["coarse"] * c["t_coarse"] + tt["fine"] * c["t_fine"]) / 3600 / u))
    print("  H = %.1f h; ST7 = %.1f h; ST11 bound = 0.875 x H = %.4f h" % (h, h, FRACTION_H * h))
    print("  margin (ruling item 4): 0.875 x H - upper with both check times x 1.15 = %.4f - %.4f = %.4f h (%.0f s);"
          " with the measured check times: %.4f h" % (FRACTION_H * h, u2, FRACTION_H * h - u2,
                                                       (FRACTION_H * h - u2) * 3600, FRACTION_H * h - u))
    # the check-time factor that reaches the ST11 bound (others as measured)
    lo, hi = 1.0, 3.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if hours(seg, c, kappa, mid) <= FRACTION_H * h:
            lo = mid
        else:
            hi = mid
    print("  both check times x %.4f reach the ST11 bound (t_coarse %.2f s, t_fine %.2f s)"
          % (lo, lo * c["t_coarse"], lo * c["t_fine"]))
    print("  expected %.4f h (information; not used for H or ST11)" % e_h)
    print("  contribution of each stage to the upper bound (3 seeds; training steps + per-step checks + P1; hours):")
    for k in S_MAX:
        t = upper_run(k, used[k])
        print("    %-9s S_max %3d  %.3f h  (checks x 1.15: %.3f h)" % (
            k, used[k], SEEDS * seconds(t, c, kappa) / 3600, SEEDS * seconds(t, c, kappa, FACTOR) / 3600))
    # segment T
    e2_trial = {"load": 5, "F": 7 * 12, "A": 2 * 12, "coarse": 16, "save": 3, "reload": 7, "ev": 3, "rag_dev": 1,
                "test": 1}
    new_trial = dict(e2_trial, fine=7 * 5)
    tr = json.loads(E2_TRIAL.read_text(encoding="utf-8"))
    measured = tr.get("gpu_seconds")
    print("  segment T (not in H; limit 0.5 h): E2 content %.3f h; with the per-step target-batch checks forced at"
          " steps 7-11 in the 7 trained parts that check (35 per-step checks; ruling item 5 d) %.3f h"
          % (seconds(e2_trial, c, kappa) / 3600, seconds(new_trial, c, kappa) / 3600))
    if isinstance(measured, (int, float)):
        print("  E2's measured trial (redo_01) %.1f s + 35 x t_fine = %.3f h" % (measured, (measured + 35 * c["t_fine"]) / 3600))
    n_ckpt = 7 * SEEDS + 1 + 3
    gb = n_ckpt * CKPT_GB
    print("  disk: %d full FP32 checkpoints (21 formal, 1 preflight, 3 trial) x %.2f GB = %.1f GB; suggestion >= %d GB"
          " (x 1.2, rounded up to 50 GB); unchanged from E2" % (n_ckpt, CKPT_GB, gb, math.ceil(gb * 1.2 / 50) * 50))
    print()
    return c, kappa, info, used, h, (u, u2, e_h), seg, ex_seg


# ---------------------------------------------------------------------------------------------------------- part 4

def part4_switch_and_replay(sb2, e2f):
    print("== 4. SB2 switch steps under the new T and the replay of the new rule (ruling item 6) ==")
    all_ok = True
    for r in sb2:
        t = T[STAGE[r["kind"]]]
        sw, nco, jump = switch_of(r)
        recorded = {}
        for step, a, _o, _s in r["coarse"]:
            recorded[step] = a
        for step, a, _s in r["fine"]:
            recorded[step] = a
        if jump is not None:
            print("  %-14s COARSE_JUMP at step %d" % (r["name"], jump))
            all_ok = False
            continue
        if sw == 0:
            how = "a0 %s >= T %s: per step from step 1" % (f4(r["a0"]), f4(t))
        else:
            a_sw = recorded[sw]
            how = "coarse check %d (step %d, a %s >= T %s): per step from step %d" % (nco, sw, f4(a_sw), f4(t), sw + 1)
        s_star, missing, step = None, [], sw + 1
        while step <= max(recorded):
            if step in recorded:
                if recorded[step] >= STOP:
                    s_star = (step, recorded[step])
                    break
            else:
                missing.append(step)
            step += 1
        sb2_at = r["first"]["at"]
        if sb2_at == "per_step":
            eq = s_star == (r["first"]["step"], Fr(r["first"]["a"]))
            all_ok = all_ok and eq
            verdict = "s* %d, stop value %s; SB2 %d, %s: %s" % (s_star[0], f4(s_star[1]), r["first"]["step"],
                                                                f4(Fr(r["first"]["a"])), "EQUAL" if eq else "DIFFERENT")
        else:
            verdict = ("SB2 crossed 0.80 at its coarse check of step %d (%s); under the new rule the per-step zone"
                       " starts at step %d, s* is in %d..%d (not in the record; no equality asserted)"
                       % (r["first"]["step"], f4(Fr(r["first"]["a"])), sw + 1, sw + 1, r["first"]["step"]))
        print("  %-14s SB2 switch %3s (a >= 0.70); new %s; %s" % (r["name"], r["sb2_switch"], how, verdict))
        if missing and sb2_at == "per_step":
            print("  %-14s new per-step steps not recorded in SB2 (taken as < 0.80; every recorded value around them"
                  " is < 0.80): %d steps, %d..%d" % ("", len(missing), missing[0], missing[-1]))
    print("  the 7 SB2 runs with per-step values at their first a >= 0.80: s* and stop value under the new rule equal"
          " SB2's: %s" % all_ok)
    if not all_ok:
        print("STOP POINT 1: the replay differs from SB2 (ruling item 6)")
    for r in e2f:
        t = T[1]
        rec = dict(r["seq"])
        coarse_known = [(st, rec[st]) for st in sorted(rec) if st % 6 == 0]
        cand = [st for st in range(6, 200, 6)]
        sw_lo = None
        for st in cand:
            if st in rec and rec[st] >= t:
                sw_lo = st
                break
        prev_unknown = [st for st in cand if st < sw_lo and st not in rec]
        first = next((st for st, a in r["seq"] if a >= STOP))
        last_below = max(st for st, a in r["seq"] if a < STOP and st < first)
        print("  %s (E2 formal; checks at 12, 24, ... then every 3 after a >= 0.50; E2 stop %s/%s): new rule: the first"
              " recorded coarse step with a >= 0.40 is %d (%s); coarse steps before it without a record: %s -> the switch"
              " is at one of %s; s* in %d..%d (last recorded below 0.80: step %d, %s; first recorded >= 0.80: step %d,"
              " %s); COARSE_JUMP impossible (every recorded value up to step %d is < 0.80); status REACHED (no overshoot"
              " limit), stop value in [0.80, %s]" % (
                  r["name"], r["stop"].get("status"), r["stop"].get("reason"), sw_lo, f4(rec[sw_lo]),
                  [st for st in prev_unknown if st > max(s for s, a in coarse_known if a < t)] or "none",
                  sorted(set([st for st in prev_unknown if st > max(s for s, a in coarse_known if a < t)] + [sw_lo])),
                  last_below + 1, first, last_below, f4(rec[last_below]), first, f4(rec[first]), last_below,
                  f4(rec[first])))
    print()
    return all_ok


# ---------------------------------------------------------------------------------------------------------- part 5

def part5_probabilities(sb2, sb1, e2f, c_info):
    print("== 5. Inputs of the trigger estimates of ST23-ST26 under the new T (original message A item 5) ==")
    need1 = STOP - (T[1] - Fr(1, 240))
    need2 = STOP - (T[2] - Fr(1, 240))
    print("  COARSE_JUMP needs one 6-step rise from a coarse value (or a0) <= T - 1/240 to >= 0.80:")
    print("    stage 1 (ST23): >= %d/240 = %s;  stages 2, 3 (ST26 for F-seq): >= %d/240 = %s"
          % (need1 * 240, f4(need1), need2 * 240, f4(need2)))
    rows = {1: [], 2: []}
    for r in sb2:
        st = 1 if STAGE[r["kind"]] == 1 else 2
        t = T[STAGE[r["kind"]]]
        prev = (0, r["a0"])
        for step, a, _o, _s in r["coarse"]:
            if prev[1] < t:
                rows[st].append((a - prev[1], r["name"], prev[0], step, prev[1], a))
            prev = (step, a)
    for st in (1, 2):
        lst = rows[st]
        m = max(lst)
        need = need1 if st == 1 else need2
        print("    SB2 stage %s: %d intervals starting below T (a0 to step 6 included), largest rise %s (%s, %d -> %d:"
              " %s -> %s); needed / largest = %.2f" % (
                  "1" if st == 1 else "2", len(lst), f4(m[0]), m[1], m[2], m[3], f4(m[4]), f4(m[5]), need / m[0]))
    fs = [x for x in rows[2] if x[1].startswith("F-seq")]
    m = max(fs)
    print("    SB2 F-seq only: %d intervals, largest rise from below T %s (%d -> %d) -> needed / largest = %.2f"
          % (len(fs), f4(m[0]), m[2], m[3], need2 / m[0]))
    # 12-step rises from below T in SB1 and E2 formal (sums of two 6-step rises; bounds)
    print("    supplementary 12-step rises from below T (a bound on two consecutive 6-step rises):")
    for s in sb1:
        t = T[1] if s["stage"] == 1 else T[2]
        pts = [(st, a) for st, a, _1, _2 in s["seq"]]
        d = dict(pts)
        lst = ["%d->%d:%s->%s(%+.4f)" % (st, st + 12, f4(a), f4(d[st + 12]), float(d[st + 12] - a))
               for st, a in pts if st + 12 in d and a < t]
        print("      %-22s %s" % (s["name"], " ".join(lst) or "none"))
    for r in e2f:
        d = dict(r["seq"])
        lst = ["%d->%d:%s->%s(%+.4f)" % (st, st + 12, f4(a), f4(d[st + 12]), float(d[st + 12] - a))
               for st, a in r["seq"] if st + 12 in d and a < T[1]]
        print("      %-22s %s" % (r["name"], " ".join(lst) or "none"))
    print("    first coarse check (step 6) from a0: stage 1 a0 = N's Acq1 11/48 = %s needs +%s; stage 2 a0 (SB2) 1/48"
          " = %s needs +%s" % (f4(Fr(11, 48)), f4(STOP - Fr(11, 48)), f4(Fr(1, 48)), f4(STOP - Fr(1, 48))))
    print("  NEVER needs no a >= 0.80 up to S_max:")
    print("    stage 1  S_max %d; largest first step on the E2 data 75 (%.2f x), with SB1 78 (%.2f x); runs: E2 data 6"
          " (F 5, A 1), SB1 2 (F 1, A 1)" % (S_MAX["F-stage1"], S_MAX["F-stage1"] / 75, S_MAX["F-stage1"] / 78))
    print("    F-seq    S_max %d; largest first step on the E2 data 48 (%.2f x), with SB1 54 (%.2f x); runs: 2"
          % (S_MAX["F-seq"], S_MAX["F-seq"] / 48, S_MAX["F-seq"] / 54))
    print("  zero triggers in n independent runs: one-sided 95%% upper bound 1 - 0.05^(1/n):")
    for n in (1, 2, 3, 4, 5, 6, 8):
        print("    n %d: %.3f" % (n, 1 - 0.05 ** (1 / n)))
    print("    an upper bound <= 0.05 needs n >= %d" % next(n for n in range(1, 1000) if 1 - 0.05 ** (1 / n) <= 0.05))
    print("  ST25 (mean over 3 seeds of Acq1(F stage-1 end check) - Acq1(F-seq end check) < 0.10): F-seq forgetting"
          " SB1 0.2167 (v1b data, step 54), SB2 0.1750 (coarse step 48; under the new rule s* is in 31..48, see part 4);"
          " n = 2; needed / smallest = %.2f" % (0.10 / 0.1750))
    z = json.loads((E2_RUNS / "Z-101.json").read_text(encoding="utf-8"))["z"]
    print("  ST24 (Z): E2 formal Z-101: condition (i) %s (%d tensors, %d unequal); condition (ii) at steps %s: max"
          " |difference| %s, unequal questions %s (the same scoring path: the 480 questions in the same order at both"
          " ends)" % (z["i"]["holds"], z["i"]["tensors"], len(z["i"]["unequal"]), [x["step"] for x in z["ii"]],
                      [x["max_abs_diff"] for x in z["ii"]], [x["unequal"] for x in z["ii"]]))
    tr = json.loads(E2_TRIAL.read_text(encoding="utf-8"))
    zt = tr.get("equality", {}).get("Z")
    print("  ST24 (Z): E2 GPU trial (redo_01): %s" % json.dumps(zt, sort_keys=True))
    g0 = json.loads(V1B_G0.read_text(encoding="utf-8"))["values"]["G0.8"]
    print("  ST24 (Z): v1b G0.8 (reload re-evaluation, same scoring path): %s" % json.dumps({k: {kk: v[kk] for kk in ("max_score_diff", "max_nll_diff", "max_d2_diff")} for k, v in g0["checkpoints"].items()}, sort_keys=True))
    print("  under P1 the Z checks score each batch as its own group and the stage-1 end check consists of the s*"
          " per-step check (target group) and the other-batch scoring (other group): the same computation on equal"
          " parameters as at both ends of the comparisons above; the different-grouping differences of the stop-point"
          " report (9 / 9 runs, max 1.71e-4) do not arise")
    print()


# ---------------------------------------------------------------------------------------------------------- part 6

def part6_p1_time(c, info):
    print("== 6. Effect of P1 on the time of each check (inference from the SB2 timings; not measured as such) ==")
    n_c, mean_c, max_c = info["coarse (480, mixed)"]
    n_t, mean_t, max_t = info["target batch alone (240)"]
    n_o, mean_o, max_o = info["other batch alone (240)"]
    print("  coarse check: E2/SB2 scored the 480 questions as one sequence of batches (mean %.4f s, max %.4f s, n %d);"
          " under P1 the two batches are two groups of 240, each scored as the SB2 target-batch check scored one batch:"
          " inferred mean %.4f + %.4f = %.4f s (%+.1f%% against the mixed mean); the constant t_coarse stays %.4f s"
          " (the SB2 maximum of the mixed check; the inferred mean is %.1f%% below it)" % (
              mean_c, max_c, n_c, mean_t, mean_o, mean_t + mean_o, 100 * ((mean_t + mean_o) / mean_c - 1), max_c,
              100 * (1 - (mean_t + mean_o) / max_c)))
    print("  the number of padded positions changes with the grouping (each group's batches are padded to their own"
          " longest sequence); the scored sequences are the same 1,920")
    print("  per-step check: the target batch's group (240), unchanged from the original message (mean %.4f s, max"
          " %.4f s, n %d)" % (mean_t, max_t, n_t))
    print("  P1 adds one other-batch scoring (240) per stage that reaches 0.80 by a per-step check: SB2 measured %d such"
          " scorings, mean %.4f s, max %.4f s; counted as t_fine = %.4f s; formal run at most 21 (7 stages x 3 seeds):"
          " %.1f s = %.4f h" % (n_o, mean_o, max_o, c["t_fine"], 21 * c["t_fine"], 21 * c["t_fine"] / 3600))
    print()


def main():
    sb2raw, sb2 = sb2_runs()
    sb1raw, n_acq1, sb1 = sb1_stage_seqs()
    e2f = e2_formal()
    print("METRIX-E2B, numbers of the stop-point-1 ruling (not a result; SB1 and SB2 are SANDBOX, not evidence)")
    print("T %s; S_max %s; stop level 4/5; coarse every %d steps" % (
        {k: str(v) for k, v in T.items()}, json.dumps(S_MAX), COARSE))
    print()
    part1_T(sb2, sb1, n_acq1)
    part2_caps(sb2, sb1, e2f)
    c, kappa, info, used, h, (u, u2, e_h), seg, ex_seg = part3_compute(sb2raw, sb2)
    part4_switch_and_replay(sb2, e2f)
    part5_probabilities(sb2, sb1, e2f, info)
    part6_p1_time(c, info)
    print("SUMMARY: H %.1f h; S_max used %s; upper %.4f h; upper with checks x 1.15 %.4f h; expected %.4f h"
          % (h, json.dumps(used), u, u2, e_h))
    print("RESULT: DONE")


if __name__ == "__main__":
    main()
