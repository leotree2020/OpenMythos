#!/usr/bin/env python3
"""METRIX-E2B (Owner message metrix/e2b/tasks/E2B_THREE_IN_ONE_OWNER_MESSAGE.md, part A items 4 and 5): the numbers of
the measured basis (item 4) and of the trigger probabilities of the "stop at once" rules ST23-ST26 (item 5), read from
the committed records. Pure arithmetic on CPU; no model, no TEST.

Inputs (all committed; SB1 and SB2 are SANDBOX, not evidence, used only as the measured basis for numbers,
metrix/CLAUDE.md section 12 item 1):
  metrix/sandbox/sb1/results/sb1_result.json          SB1 (v1b data, seed 707; checks every 12 steps, then every 6)
  metrix/sandbox/sb2/results/sb2_result.json          SB2 (E2 data, seeds 707, 808, 909; coarse every 6 steps on 480
                                                      questions, per step on the target batch's 240 after a >= 0.70)
  metrix/e2/results/runs/F-stage1-101.json, F-stage1-202.json, Z-101.json   E2 formal run (checks 12, 24, ... then 3)
  metrix/e2/gpu_trial/redo_01/trial_record.json       E2 GPU trial (Z part, seed 909)
  metrix/e1-v1b/results/gate0_record.json             v1b G0.8 (reload re-evaluation)
Usage: python -I -B metrix/e2b/audit/e2b_records_analysis.py
"""
import json
import math
from fractions import Fraction as Fr
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
SB1 = REPO / "metrix/sandbox/sb1/results/sb1_result.json"
SB2 = REPO / "metrix/sandbox/sb2/results/sb2_result.json"
E2_RUNS = REPO / "metrix/e2/results/runs"
E2_TRIAL = REPO / "metrix/e2/gpu_trial/redo_01/trial_record.json"
V1B_G0 = REPO / "metrix/e1-v1b/results/gate0_record.json"

STOP = Fr(4, 5)
T = {1: Fr(1, 2), 2: Fr(3, 10), 3: Fr(3, 10)}          # item 1b
S_MAX = {"F-stage1": 160, "A-stage1": 160, "F-seq": 120, "A-seq": 120, "F-rep1": 150, "F-rep4": 260, "F-cons": 100}
STAGE_OF = {"F-stage1": 1, "A-stage1": 1, "F-seq": 2, "A-seq": 2, "F-rep1": 2, "F-rep4": 2, "F-cons": 3}
MSG_MAX_FIRST = {"stage 1": 78, "F-seq": 54, "A-seq": 48, "F-rep1": 55, "F-rep4": 126, "F-cons": 12}


def f(x):
    return "%.4f" % float(x)


def kind_of(stage_name):
    s = stage_name.replace(".stage2", "").replace(".stage3", "")
    return {"F-stage1": "F-stage1", "A-stage1": "A-stage1", "F-seq": "F-seq", "A-seq": "A-seq", "F-rep1": "F-rep1",
            "F-rep4": "F-rep4", "F-cons": "F-cons"}[s]


def group(kind):
    return "stage 1" if STAGE_OF[kind] == 1 else kind


def sb2_runs():
    r = json.loads(SB2.read_text(encoding="utf-8"))
    out = []
    for run in r["runs"]:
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
        out.append({"name": run["run"], "kind": kind_of(run["stage"]), "a0": Fr(run["start"]["a0"]),
                    "coarse": coarse, "fine": fine, "other": other, "first": run["first_080"],
                    "switch": run["switch_step"], "rescore": run["switch_rescore"], "snapshot": run.get("snapshot")})
    return r, out


def sb1_runs():
    r = json.loads(SB1.read_text(encoding="utf-8"))
    out = []
    for arm in r["arms"]:
        name = arm["arm"]
        for stage in (1, 2):
            tk = "acq1" if stage == 1 else "acq2"
            seq = [(c["step"], Fr(c[tk]), Fr(c["acq1"]), Fr(c["acq2"])) for c in arm["checks"] if c["stage"] == stage]
            if stage == 1:
                kind = "A-stage1" if name == "A-seq" else "F-stage1"
            else:
                kind = {"F-seq": "F-seq", "F-replay": "F-rep4", "A-seq": "A-seq"}[name]
            out.append({"name": "SB1 %s stage %d" % (name, stage), "kind": kind, "seq": seq})
    return out


def e2_runs():
    out = []
    for name in ("F-stage1-101", "F-stage1-202"):
        r = json.loads((E2_RUNS / (name + ".json")).read_text(encoding="utf-8"))
        seq = [(c["step"], Fr(c["acq1"]), Fr(c["acq1"]), Fr(c["acq2"])) for c in r["checks"]]
        out.append({"name": "E2 " + name, "kind": "F-stage1", "seq": seq, "stop": r["stop"], "a0": Fr(r["start"]["a0"])})
    return out


def first_at_least(seq, level):
    for step, a in seq:
        if a >= level:
            return step, a
    return None


def replay_sb2(run):
    """New rule (item 1, 2) on an SB2 record. Coarse checks are at steps 6, 12, ... (SB2 checked exactly these while
    a < 0.70). The fine zone starts after the first coarse check with a >= T (or at step 1 if a0 >= T); in the fine
    zone the new rule checks every step, but SB2 has per-step values only from its own switch (a >= 0.70); the steps
    of the new fine zone that SB2 did not check are listed and taken as < 0.80 (every recorded value around them is
    below 0.80). A coarse check with a >= 0.80 outside the fine zone is COARSE_JUMP."""
    t = T[STAGE_OF[run["kind"]]]
    if run["a0"] >= STOP:
        return {"rule": "a0 >= 0.80: 0 steps"}
    if run["a0"] >= t:
        sw, sw_index = 0, 0
    else:
        sw, sw_index = None, None
        for i, (step, a, _o, _s) in enumerate(run["coarse"], 1):
            if a >= STOP:
                return {"rule": "COARSE_JUMP at coarse check %d (step %d, a %s)" % (i, step, f(a)), "switch": None}
            if a >= t:
                sw, sw_index = step, i
                break
    recorded = {}
    for step, a, _o, _s in run["coarse"]:
        recorded[step] = a
    for step, a, _s in run["fine"]:
        recorded[step] = a                       # same parameters; SB2: 0 / 240 judgments differ (rescore)
    s_star, missing = None, []
    step = sw + 1
    last = max(recorded)
    while step <= last:
        if step in recorded:
            if recorded[step] >= STOP:
                s_star = (step, recorded[step])
                break
        else:
            missing.append(step)
        step += 1
    return {"switch": sw, "switch_coarse_index": sw_index, "s_star": s_star, "missing": missing}


def rises(seq_steps_values, gap):
    """(from step, to step, from value, to value, rise) for consecutive checks exactly `gap` steps apart."""
    out = []
    for (s0, a0), (s1, a1) in zip(seq_steps_values, seq_steps_values[1:]):
        if s1 - s0 == gap:
            out.append((s0, s1, a0, a1, a1 - a0))
    return out


def main():
    sb2_raw, sb2 = sb2_runs()
    sb1 = sb1_runs()
    e2 = e2_runs()
    print("METRIX-E2B records analysis (items 4 and 5 of part A). Not a result; SB1 and SB2 are SANDBOX (not evidence).")
    print("inputs:")
    for p in (SB1, SB2, E2_RUNS / "F-stage1-101.json", E2_RUNS / "F-stage1-202.json", E2_RUNS / "Z-101.json",
              E2_TRIAL, V1B_G0):
        print("  %s" % p.relative_to(REPO))

    # ---------------------------------------------------------------- item 4: 6-step jumps between coarse checks
    print()
    print("== Item 4a: rises between consecutive SB2 coarse checks (6 steps apart; target batch a) ==")
    best = {1: None, 2: None, 3: None}
    best_below_t = {1: None, 2: None, 3: None}
    for run in sb2:
        st = STAGE_OF[run["kind"]]
        seq = [(0, run["a0"])] + [(s, a) for s, a, _o, _x in run["coarse"]]
        rs = rises(seq, 6)
        txt = " ".join("%d->%d:%+.4f" % (s0, s1, float(d)) for s0, s1, _a, _b, d in rs)
        print("  %-14s stage %d a0 %s  %s" % (run["name"], st, f(run["a0"]), txt))
        for r_ in rs:
            if r_[0] == 0:
                continue                        # the start value is not a check (item 4 counts check-to-check jumps)
            if best[st] is None or r_[4] > best[st][5]:
                best[st] = (run["name"],) + r_
            if r_[2] < T[st] and (best_below_t[st] is None or r_[4] > best_below_t[st][5]):
                best_below_t[st] = (run["name"],) + r_
    for st in (1, 2, 3):
        b = best[st]
        if b:
            print("  stage %d: largest 6-step rise %s (%s, step %d -> %d: %s -> %s = %d/240)"
                  % (st, f(b[5]), b[0], b[1], b[2], f(b[3]), f(b[4]), b[5] * 240))
        bb = best_below_t[st]
        if bb:
            print("  stage %d: largest 6-step rise from a coarse value below T = %s: %s (%s, step %d -> %d: %s -> %s)"
                  % (st, f(T[st]), f(bb[5]), bb[0], bb[1], bb[2], f(bb[3]), f(bb[4])))
        else:
            print("  stage %d: no SB2 coarse-to-coarse rise from below T (F-cons starts at a0 >= T)" % st)
    print("  message item 4: stage 1 max 0.19 (0.408 -> 0.596); stage 2 max 0.31 (A-seq 0.171 -> 0.483)")
    print("  check T + jump < 0.80: stage 1: 0.50 + %s = %s; stages 2, 3: 0.30 + %s = %s"
          % (f(best[1][5]), f(T[1] + best[1][5]), f(best[2][5]), f(T[2] + best[2][5])))

    print()
    print("  supplementary (other check spacings; a 12-step rise bounds the sum of two 6-step rises):")
    for run in sb1 + e2:
        seq = [(s, a) for s, a, _x, _y in run["seq"]]
        st = STAGE_OF[run["kind"]]
        r12 = [r_ for r_ in rises(seq, 12) if r_[2] < T[st]]
        r6 = [r_ for r_ in rises(seq, 6) if r_[2] < T[st]]
        txt = " ".join("%d->%d:%s->%s(%+.4f)" % (s0, s1, f(a), f(b), float(d)) for s0, s1, a, b, d in r12 + r6)
        print("    %-24s from below T=%s: %s" % (run["name"], f(T[st]), txt or "-"))

    # ---------------------------------------------------------------- item 4: per-step increments
    print()
    print("== Item 4b: SB2 per-step zone (consecutive per-step target checks) ==")
    d1, d3, stops = [], [], []
    for run in sb2:
        fs = run["fine"]
        steps = {s: a for s, a, _x in fs}
        for s, a, _x in fs:
            if s + 1 in steps:
                d1.append(steps[s + 1] - a)
            if s + 3 in steps:
                d3.append(steps[s + 3] - a)
        if run["first"]["at"] == "per_step":
            stops.append((run["name"], run["first"]["step"], Fr(run["first"]["a"])))
    d1s = sorted(d1)
    p95 = d1s[math.ceil(0.95 * len(d1s)) - 1]
    print("  delta1: n %d, max %s (%d/240), 95th percentile (nearest rank) %s, min %s"
          % (len(d1), f(max(d1)), max(d1) * 240, f(p95), f(min(d1))))
    print("  delta3: n %d, max %s (%d/240)" % (len(d3), f(max(d3)), max(d3) * 240))
    print("  first a >= 0.80 under per-step checks (SB2): " + "; ".join("%s step %d %s" % (n, s, f(a)) for n, s, a in stops))
    print("  stop values: min %s, max %s (n %d)" % (f(min(a for _n, _s, a in stops)), f(max(a for _n, _s, a in stops)), len(stops)))

    # ---------------------------------------------------------------- item 4: first step with a >= 0.80
    print()
    print("== Item 4c: first check with a >= 0.80 per stage (SB1, SB2, E2 formal) ==")
    firsts = {}
    seen = {}
    for run in sb1 + e2:
        key = (run["kind"], tuple(run["seq"]))
        if key in seen:
            print("  %s has the same checks as %s (the same training: same seed and data) and is counted once"
                  % (run["name"], seen[key]))
            continue
        seen[key] = run["name"]
        hit = first_at_least([(s, a) for s, a, _x, _y in run["seq"]], STOP)
        if hit:
            firsts.setdefault(group(run["kind"]), []).append((run["name"], hit[0], hit[1]))
    for run in sb2:
        firsts.setdefault(group(run["kind"]), []).append(
            ("SB2 " + run["name"], run["first"]["step"], Fr(run["first"]["a"])))
    print("  %-8s %-6s %-8s %-6s %-5s %-6s  runs" % ("stage", "max", "message", "S_max", "2xmax", "ok"))
    for g in ("stage 1", "F-seq", "A-seq", "F-rep1", "F-rep4", "F-cons"):
        lst = firsts.get(g, [])
        mx = max(s for _n, s, _a in lst)
        smax = S_MAX["F-stage1"] if g == "stage 1" else S_MAX[g]
        print("  %-8s %-6d %-8d %-6d %-5d %-6s  %s" % (g, mx, MSG_MAX_FIRST[g], smax, 2 * mx,
                                                      "yes" if smax >= 2 * mx and mx == MSG_MAX_FIRST[g] else "NO",
                                                      "; ".join("%s %d (%s)" % (n, s, f(a)) for n, s, a in lst)))
    print("  note: SB1 checked every 6 steps after a >= 0.50 (stage 2: every 6 after the 12-step checks), E2 formal")
    print("  every 3 steps; their first step is the first CHECK with a >= 0.80 (the true first step can be earlier).")
    print("  SB2 F-seq-707 and A-seq-707 crossed 0.80 between two coarse checks (step 48 is a coarse check).")

    # ---------------------------------------------------------------- replay of the new rule
    print()
    print("== Replay of the new rule (items 1, 2) on the SB2 records ==")
    for run in sb2:
        rp = replay_sb2(run)
        print("  %-14s %s" % (run["name"], json.dumps({k: (v if not isinstance(v, tuple) else [v[0], f(v[1])])
                                                       for k, v in rp.items() if k != "missing"})))
        if rp.get("missing"):
            m = rp["missing"]
            print("  %-14s new-rule per-step checks not recorded in SB2 (taken as < 0.80): %d steps, %d..%d"
                  % ("", len(m), m[0], m[-1]))
    print()
    print("== New rule on the E2 formal stage-1 records (checks at 12, 24, ... then every 3; values at 6, 18, 30, 42")
    print("   and at the steps between 3-step checks are not recorded) ==")
    for run in e2:
        seq = [(s, a) for s, a, _x, _y in run["seq"]]
        known = dict(seq)
        coarse_known = [(s, a) for s, a in seq if s % 6 == 0]
        sw_lo = sw_hi = None
        prev_below = 0
        for s, a in sorted(known.items()):
            if s % 6 == 0 and a >= T[1]:
                sw_hi = s
                break
            if s % 6 == 0:
                prev_below = s
        # the first coarse check with a >= 0.50 is at a multiple of 6 in (prev_below, sw_hi]
        cand = [s for s in range(prev_below + 6, sw_hi + 1, 6)]
        hit = first_at_least(seq, STOP)
        below = max(s for s, a in seq if s < hit[0])
        print("  %-16s E2 stop %s; new rule: switch at the coarse check of step %s (values at %s not recorded "
              "except %d), fine from the next step; coarse checks recorded %s; first recorded a >= 0.80 at step %d "
              "(%s), last recorded below at step %d (%s) -> s* in {%s}, REACHED (no overshoot limit), stop value "
              "in [0.80, %s]" % (
                  run["name"], run["stop"]["status"] + "/" + str(run["stop"]["reason"]),
                  " or ".join(str(c) for c in cand), cand, sw_hi,
                  ", ".join("%d:%s" % (s, f(a)) for s, a in coarse_known), hit[0], f(hit[1]), below,
                  f(known[below]), ", ".join(str(s) for s in range(below + 1, hit[0] + 1)), f(hit[1])))

    # ---------------------------------------------------------------- item 5
    print()
    print("== Item 5: inputs of the trigger estimates of ST23-ST26 ==")
    need1 = STOP - (T[1] - Fr(1, 240))
    need2 = STOP - (T[2] - Fr(1, 240))
    print("  COARSE_JUMP needs a 6-step rise from a coarse value <= T - 1/240 to >= 0.80:")
    print("    stage 1 (ST23): >= %d/240 = %s; largest measured from below T %s -> %.2f x"
          % (need1 * 240, f(need1), f(best_below_t[1][5]), float(need1 / best_below_t[1][5])))
    print("    stage 2 (ST26 for F-seq): >= %d/240 = %s; largest measured from below T %s (%s) -> %.2f x"
          % (need2 * 240, f(need2), f(best_below_t[2][5]), best_below_t[2][0], float(need2 / best_below_t[2][5])))
    fseq_rises = [r_ for run in sb2 if run["kind"] == "F-seq"
                  for r_ in rises([(s, a) for s, a, _o, _x in run["coarse"]], 6) if r_[2] < T[2]]
    mf = max(r_[4] for r_ in fseq_rises)
    print("    F-seq only (SB2 F-seq-707): largest 6-step rise from below T %s -> %.2f x" % (f(mf), float(need2 / mf)))
    print("    first coarse check (step 6) from a0: stage 1 a0 %s needs +%s; stage 2 a0 (SB2) %s needs +%s"
          % (f(sb2[0]["a0"]), f(STOP - sb2[0]["a0"]), f(sb2[1]["a0"]), f(STOP - sb2[1]["a0"])))
    n_st1 = len(firsts["stage 1"])
    n_f1 = len([1 for n, _s, _a in firsts["stage 1"] if "A-" not in n and "A-seq" not in n])
    print("  NEVER needs no a >= 0.80 up to S_max:")
    for g in ("stage 1", "F-seq"):
        lst = firsts[g]
        mx = max(s for _n, s, _a in lst)
        smax = S_MAX["F-stage1"] if g == "stage 1" else S_MAX[g]
        print("    %-8s S_max %d; largest measured first step %d -> needs > %.2f x the largest (n %d runs)"
              % (g, smax, mx, smax / mx, len(lst)))
    print("    stage-1 runs: %d (F only: %d)" % (n_st1, n_f1))
    n_rise = {st: sum(1 for run in sb2 if STAGE_OF[run["kind"]] == st
                      for r_ in rises([(s, a) for s, a, _o, _x in run["coarse"]], 6) if r_[2] < T[st])
              for st in (1, 2)}
    print("  6-step coarse-to-coarse intervals starting below T in SB2: stage 1 %d (4 runs), stage 2 %d (4 runs)"
          % (n_rise[1], n_rise[2]))
    print("  zero triggers in n independent runs: one-sided 95%% upper bound 1 - 0.05^(1/n):")
    for n in (1, 2, 4, 6, 8):
        print("    n %d: %.3f" % (n, 1 - 0.05 ** (1 / n)))
    print("    an upper bound <= 0.05 needs n >= %d" % next(n for n in range(1, 1000) if 1 - 0.05 ** (1 / n) <= 0.05))

    print("  ST25 (mean over 3 seeds of Acq1(F stage-1 end check) - Acq1(F-seq end check) < 0.10):")
    sb1r = json.loads(SB1.read_text(encoding="utf-8"))
    for arm in sb1r["arms"]:
        if arm["arm"] in ("F-seq", "A-seq"):
            ch = arm["checks"]
            s1 = [c for c in ch if c["stage"] == 1][-1]
            s2 = next(c for c in ch if c["stage"] == 2 and Fr(c["acq2"]) >= STOP)
            print("    SB1 %-6s stage-1 end (step %d) Acq1 %s -> stage-2 first >= 0.80 (step %d) Acq1 %s: forgetting %s"
                  % (arm["arm"], s1["step"], f(Fr(s1["acq1"])), s2["step"], f(Fr(s2["acq1"])),
                     f(Fr(s1["acq1"]) - Fr(s2["acq1"]))))
    by = {run["name"]: run for run in sb2}
    for st1, st2 in (("F-stage1-707", "F-seq-707"), ("A-stage1-707", "A-seq-707")):
        snap = by[st1]["snapshot"]["values"]["batch1"]
        c48 = next(c for c in by[st2]["coarse"] if c[1] >= STOP)
        print("    SB2 %-6s stage-1 end (step %d) Acq1 %s -> stage-2 coarse step %d Acq1 %s: forgetting %s"
              % (st2.split("-7")[0], by[st1]["first"]["step"], f(Fr(snap)), c48[0], f(c48[2]), f(Fr(snap) - c48[2])))
    print("    the F-seq values (n = 2: SB1 0.2167 on v1b data, SB2 0.1750) are F-seq; ST25 needs the mean < 0.10")

    print("  ST24 (Z: parameters torch.equal, candidate scores == at the three checks):")
    z = json.loads((E2_RUNS / "Z-101.json").read_text(encoding="utf-8"))
    print("    E2 formal Z-101: checks %s, max_abs_diff %s, unequal questions %s" % (
        [c["step"] for c in z["checks"]], [c["z_compare"]["max_abs_diff"] for c in z["checks"]],
        [sum(1 for q in c["z_compare"]["per_question"] if not q["equal"]) for c in z["checks"]]))
    tr = json.loads(E2_TRIAL.read_text(encoding="utf-8"))
    print("    E2 GPU trial (redo_01) Z: %s" % json.dumps(tr["equality"]["Z"]))
    g0 = json.loads(V1B_G0.read_text(encoding="utf-8"))
    vals = g0.get("values", {}).get("G0.8", {})
    print("    v1b G0.8 (reload re-evaluation): %s" % json.dumps(
        {k: {kk: vv for kk, vv in v.items() if "max" in kk} for k, v in vals.get("checkpoints", {}).items()}))
    print("    SB2: the target batch scored inside the 480 questions vs scored alone (same parameters, different")
    print("    batching of the scored sequences): max |score difference| per run:")
    for run in sb2:
        rs = run["rescore"]
        print("      %-14s step %3d  judgments differ %d/%d  max|diff| %.3g" % (
            run["name"], rs["step"], rs["judgments_differ"], rs["questions"], rs["max_abs_score_difference"]))
    print("    -> the same parameters scored in a different grouping gave a non-zero difference in %d of %d runs"
          % (sum(1 for run in sb2 if run["rescore"]["max_abs_score_difference"] > 0), len(sb2)))

    print()
    print("== Times of the two kinds of check (SB2; seconds) ==")
    for name, idx in (("coarse (480)", "coarse"), ("target (240)", "fine"), ("other batch (240)", "other")):
        xs = [c[-1] for run in sb2 for c in run[idx]]
        print("  %-18s n %3d mean %.4f max %.4f" % (name, len(xs), sum(xs) / len(xs), max(xs)))
    print("RESULT: DONE")


if __name__ == "__main__":
    main()
