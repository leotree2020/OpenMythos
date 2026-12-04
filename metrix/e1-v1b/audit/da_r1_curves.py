#!/usr/bin/env python3
"""data-auditor round 1 (METRIX-E1-V1B protocol draft): independent recomputation
of Task Order part 4 items 1-2 (A, B) and the optional numbers of draft section V
items 3-4 (D) from the committed E1-V1 rerun records.

Written from scratch by the data-auditor; does not import, call or copy any
Executor code. Reads only committed DEV records under metrix/e1-v1/results/.
No TEST data is generated, read or counted. CPU only, no model weights.

Usage: python3 -I metrix/e1-v1b/audit/da_r1_curves.py   (run from the repo root)
"""
import hashlib
import json
import math
import os
import sys
from fractions import Fraction as Fr

ROOT = os.getcwd()
RUNS = os.path.join(ROOT, "metrix/e1-v1/results/runs")
NREC = os.path.join(ROOT, "metrix/e1-v1/results/n_dev_record.json")
DOSE = os.path.join(ROOT, "metrix/e1-v1/DOSE_SPACE.json")
METHODS = ["F", "L", "A"]
SEEDS = [101, 202, 303]
LEARNED_PREFIX = "E1V1-L-"
THRESH = [Fr("0.70"), Fr("0.80"), Fr("0.90")]
TOL = Fr("0.05")
S_MAX = 480
LETTERS = "ABCD"

problems = []
COUNT = {"qa_questions_checked": 0, "qa_correct_flag_mismatch": 0, "learned_scores_checked": 0,
         "learned_score_mismatch": 0, "d2_items_checked": 0, "d2_prediction_mismatch": 0, "d2_ties": 0}


def flag(msg):
    problems.append(msg)
    print("  PROBLEM:", msg)


def f4(x):
    return f"{float(x):.4f}"


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def strict_correct(scores, ans):
    """correct iff the answer's score is strictly larger than every other score (ties are wrong)."""
    a = scores[ans]
    return all(a > s for i, s in enumerate(scores) if i != ans)


def acq_from_units(units, tag):
    """Recompute per-fact Score and Acq (learned) from the per-question records.
    Returns (acq Fraction, per-fact Score dict). Cross-checks the recorded
    'correct' flag and the recorded units.scores."""
    per_fact = {}
    n_learned_q = 0
    bad_correct = 0
    for q in units["qa"]:
        fid = q["fact_id"]
        sc = q["scores"]
        if len(sc) != 4 or not all(isinstance(v, (int, float)) and math.isfinite(v) for v in sc):
            flag(f"{tag}: non-finite or not 4 scores for {fid}")
        c = strict_correct(sc, q["answer_index"])
        if c != bool(q["correct"]):
            bad_correct += 1
        if fid.startswith(LEARNED_PREFIX):
            n_learned_q += 1
            per_fact.setdefault(fid, []).append(1 if c else 0)
    COUNT["qa_questions_checked"] += len(units["qa"])
    COUNT["qa_correct_flag_mismatch"] += bad_correct
    if bad_correct:
        flag(f"{tag}: {bad_correct} question(s) whose recorded 'correct' differs from strict argmax")
    if n_learned_q != 480 or len(per_fact) != 240:
        flag(f"{tag}: learned questions {n_learned_q} (expected 480), learned facts {len(per_fact)} (expected 240)")
    if any(len(v) != 2 for v in per_fact.values()):
        flag(f"{tag}: some learned fact does not have exactly 2 DEV questions")
    score = {f: Fr(sum(v), len(v)) for f, v in per_fact.items()}
    rec_scores = units["scores"]
    mism = sum(1 for f, s in score.items() if Fr(rec_scores[f]) != s)
    COUNT["learned_scores_checked"] += len(score)
    COUNT["learned_score_mismatch"] += mism
    if mism:
        flag(f"{tag}: {mism} learned fact Score(s) differ from units.scores")
    acq = sum(score.values(), Fr(0)) / len(score)
    # also mean of recorded learned scores (second route)
    rec_learned = [Fr(v) for k, v in rec_scores.items() if k.startswith(LEARNED_PREFIX)]
    acq_rec_scores = sum(rec_learned, Fr(0)) / len(rec_learned)
    return acq, acq_rec_scores, bad_correct, mism


def d2_stats(units, tag):
    """Letter shares of the argmax prediction, Acc_D2 and the letter-centred Acc_c (draft 7.1)."""
    items = units["d2"]
    n = len(items)
    if n != 800:
        flag(f"{tag}: d2 items {n} (expected 800)")
    counts = [0, 0, 0, 0]
    ties = 0
    pred_mism = 0
    corr = 0
    for it in items:
        sc = it["scores"]
        m = max(sc)
        idx = [i for i, v in enumerate(sc) if v == m]
        if len(idx) > 1:
            ties += 1
        p = idx[0]
        counts[p] += 1
        if p != it["prediction"]:
            pred_mism += 1
        if strict_correct(sc, it["answer_index"]):
            corr += 1
    mu = [math.fsum(it["scores"][l] for it in items) / n for l in range(4)]
    corr_c = 0
    for it in items:
        sc = [it["scores"][l] - mu[l] for l in range(4)]
        if strict_correct(sc, it["answer_index"]):
            corr_c += 1
    shares = [c / n for c in counts]
    COUNT["d2_items_checked"] += n
    COUNT["d2_prediction_mismatch"] += pred_mism
    COUNT["d2_ties"] += ties
    rec_corr = sum(1 for it in items if it["correct"])
    if rec_corr != corr:
        flag(f"{tag}: D2 recorded correct count {rec_corr} != recomputed {corr}")
    return shares, max(shares), corr / n, corr_c / n, ties, pred_mism


def main():
    print("# data-auditor round 1, METRIX-E1-V1B draft: curves (A, B, D)")
    print(f"# python {sys.version.split()[0]}; cwd {ROOT}")
    dose = json.load(open(DOSE))["dose"]
    ladder = dose["ladder_passes"]
    print(f"v1 DOSE_SPACE.json ladder_passes {ladder} ladder_steps {dose['ladder_steps']}")

    curves = {}  # (method, seed) -> list of (pass, step, acq Fraction)
    d2rows = []  # (label, method, shares, maxshare, accd2, accc, ties, predmism)
    print()
    print("## A0. inputs and the 90 Acq values recomputed from per-question records")
    total_points = 0
    acq_field_mism = 0
    for m in METHODS:
        for s in SEEDS:
            p = os.path.join(RUNS, f"{m}-seed{s}.json")
            run = json.load(open(p))
            print(f"{m}-seed{s}: file sha256 {sha256_file(p)}  run={run.get('run')} method={run.get('method')} seed={run.get('seed')} "
                  f"lr={run['config'].get('learning_rate')} rank={run['config'].get('lora_rank')} lambda={run['config'].get('anchor_lambda')} "
                  f"steps_per_pass={run.get('steps_per_pass')} mode={run.get('mode')}")
            if run.get("method") != m or run.get("seed") != s:
                flag(f"{m}-seed{s}: method/seed field mismatch")
            pts = []
            for dp in run["dose_points"]:
                tag = f"{m}-seed{s}@pass{dp['pass']}"
                if dp["step"] != 30 * dp["pass"]:
                    flag(f"{tag}: step {dp['step']} != 30*pass")
                acq, acq2, badc, mism = acq_from_units(dp["units"], tag)
                rec = {"acq": Fr(dp["acq"]), "summary.acq": Fr(dp["summary"]["acq"]),
                       "summary.acc_learned": Fr(dp["summary"]["acc_learned"]), "mean(units.scores learned)": acq2}
                bad = [k for k, v in rec.items() if v != acq]
                if bad:
                    acq_field_mism += 1
                    flag(f"{tag}: recomputed Acq {acq} differs from {bad}: " + ", ".join(f"{k}={rec[k]}" for k in bad))
                pts.append((dp["pass"], dp["step"], acq))
                total_points += 1
                shares, mx, accd2, accc, ties, pm = d2_stats(dp["units"], tag)
                d2rows.append((f"{m}-seed{s}@{dp['pass']}", m, shares, mx, accd2, accc, ties, pm))
            passes = [x[0] for x in pts]
            if passes != ladder:
                flag(f"{m}-seed{s}: passes {passes} != DOSE_SPACE ladder")
            curves[(m, s)] = pts
            print(f"   passes {passes}")
            print(f"   Acq exact {[str(x[2]) for x in pts]}")
            print(f"   Acq float {[f4(x[2]) for x in pts]}")
    print(f"dose points {total_points}; points where recomputed Acq differs from any of acq / summary.acq / "
          f"summary.acc_learned / mean(units.scores learned): {acq_field_mism}")

    # ---------------- A ----------------
    print()
    print("## A. Task Order part 4 item 1: rises between adjacent dose points")
    print("   rise = Acq(pass j) - Acq(pass j-1); gap = step difference; per3 = rise * 3 / gap (exact)")
    best_per3_overall = None
    for m in METHODS:
        ivals = []
        for s in SEEDS:
            pts = curves[(m, s)]
            for (p0, s0, a0), (p1, s1, a1) in zip(pts, pts[1:]):
                rise = a1 - a0
                gap = s1 - s0
                per3 = rise * 3 / gap
                ivals.append((s, p0, p1, gap, rise, per3))
        print(f"method {m}: {len(ivals)} intervals")
        for (s, p0, p1, gap, rise, per3) in ivals:
            print(f"   seed {s} pass {p0:>2}->{p1:>2} gap {gap:>3} rise {f4(rise):>7} ({rise}) per3 {f4(per3):>7} ({per3})")
        mr = max(x[4] for x in ivals)
        mr_all = [x for x in ivals if x[4] == mr]
        mp = max(x[5] for x in ivals)
        mp_all = [x for x in ivals if x[5] == mp]
        drops = [x for x in ivals if x[4] < 0]
        md = min(x[4] for x in ivals)
        md_all = [x for x in ivals if x[4] == md]
        for x in mr_all:
            print(f"   {m} MAX RISE {f4(mr)} ({mr}) seed {x[0]} pass {x[1]}->{x[2]} gap {x[3]} steps; per3 of that interval {f4(x[5])} ({x[5]})")
        for x in mp_all:
            print(f"   {m} MAX PER3 {f4(mp)} ({mp}) seed {x[0]} pass {x[1]}->{x[2]} gap {x[3]} steps; rise {f4(x[4])}")
        print(f"   {m} DROPS: {len(drops)} of {len(ivals)} intervals; largest drop {f4(md)} ({md}) at "
              + "; ".join(f"seed {x[0]} pass {x[1]}->{x[2]} gap {x[3]}" for x in md_all))
        print(f"   {m} 0.05 - max per3 = {f4(TOL - mp)}; 0.05 / max per3 = {float(TOL / mp):.4f}")
        if best_per3_overall is None or mp > best_per3_overall[0]:
            best_per3_overall = (mp, m, mp_all)
    mp, m, mp_all = best_per3_overall
    print(f"OVERALL max per3 over F, L, A: {f4(mp)} ({mp}) method {m} "
          + "; ".join(f"seed {x[0]} pass {x[1]}->{x[2]} gap {x[3]}" for x in mp_all))
    print(f"OVERALL 0.05 - max per3 = {f4(TOL - mp)} ({TOL - mp}); ratio 0.05 / max per3 = {float(TOL / mp):.4f}")
    min_gap = min(b[1] - a[1] for pts in curves.values() for a, b in zip(pts, pts[1:]))
    print(f"smallest step gap between adjacent v1 dose points: {min_gap}")

    # ---------------- B ----------------
    print()
    print("## B. Task Order part 4 item 2: first pass with Acq >= t (exact), within S_max = 480 steps (16 passes)?")
    first = {}
    for m in METHODS:
        for s in SEEDS:
            pts = curves[(m, s)]
            parts = []
            for t in THRESH:
                hit = next(((p, st, a) for (p, st, a) in pts if a >= t), None)
                first[(m, s, t)] = hit
                if hit is None:
                    parts.append(f"t={float(t):.2f}: none in 32 passes -> NOT within 16")
                else:
                    w = "within 16" if hit[1] <= S_MAX else "NOT within 16"
                    parts.append(f"t={float(t):.2f}: pass {hit[0]} (step {hit[1]}, Acq {hit[2]} = {f4(hit[2])}) -> {w}")
            print(f"{m}-seed{s}: " + " | ".join(parts))
    t90 = Fr("0.90")
    a_first = {s: (first[("A", s, t90)][0] if first[("A", s, t90)] else None) for s in SEEDS}
    a_ok = [s for s in SEEDS if first[("A", s, t90)] and first[("A", s, t90)][1] <= S_MAX]
    print(f"A first pass with Acq >= 0.90: {a_first}; seeds reaching 0.90 within 16 passes: {a_ok} ({len(a_ok)} of 3)")
    f_first = {s: (first[("F", s, t90)][0] if first[("F", s, t90)] else None) for s in SEEDS}
    l_first = {s: (first[("L", s, t90)][0] if first[("L", s, t90)] else None) for s in SEEDS}
    print(f"F first pass with Acq >= 0.90: {f_first}")
    print(f"L first pass with Acq >= 0.90: {l_first}")

    # ---------------- D ----------------
    print()
    print("## D. optional: draft section V items 3-4")
    nrec = json.load(open(NREC))
    n_acq, n_acq2, _, _ = acq_from_units(nrec["units"], "N")
    print(f"N: recomputed Acq {n_acq} = {f4(n_acq)}; n_dev_record summary.acq {nrec['summary']['acq']}; "
          f"summary.acc_learned {nrec['summary']['acc_learned']}; mean(units.scores learned) {n_acq2}; "
          f"equal: {n_acq == Fr(nrec['summary']['acq']) == Fr(nrec['summary']['acc_learned']) == n_acq2}")
    for s in SEEDS:
        pts = curves[("L", s)]
        mx = max(a for _, _, a in pts)
        at = [p for p, _, a in pts if a == mx]
        mx16 = max(a for _, st, a in pts if st <= S_MAX)
        print(f"L-seed{s}: max Acq within 32 passes {f4(mx)} ({mx}) at pass {at}; max within 16 passes {f4(mx16)} ({mx16}); "
              f">= 0.70 within 16 passes: {mx16 >= Fr('0.70')}")
    below = [(m, s, p, a) for (m, s), pts in curves.items() for p, _, a in pts if a < n_acq]
    equal = [(m, s, p, a) for (m, s), pts in curves.items() for p, _, a in pts if a == n_acq]
    print(f"dose points (all 90) with Acq < N's Acq {n_acq}: {len(below)}")
    for m, s, p, a in below:
        print(f"   {m}-seed{s} pass {p}: {f4(a)} ({a})")
    print(f"dose points with Acq == N's Acq: {len(equal)} " + "; ".join(f"{m}-seed{s} pass {p}" for m, s, p, a in equal))

    print()
    print("### D2 letter shares (prediction = argmax of the 4 letter scores, first index on ties), Acc_D2, Acc_c (draft 7.1)")
    shares, mx, accd2, accc, ties, pm = d2_stats(nrec["units"], "N")
    d2rows.insert(0, ("N", "N", shares, mx, accd2, accc, ties, pm))
    for (lab, m, shares, mx, accd2, accc, ties, pm) in d2rows:
        print(f"{lab:<14} shares {[f'{x:.3f}' for x in shares]} max {mx:.3f} Acc_D2 {accd2:.4f} Acc_c {accc:.4f} "
              f"ties {ties} pred_vs_recorded_mismatch {pm}")
    for m in ["N"] + METHODS:
        rows = [r for r in d2rows if r[1] == m]
        ge = sum(1 for r in rows if r[3] >= 0.5)
        print(f"summary {m}: points {len(rows)}; max-letter share min {min(r[3] for r in rows):.3f} "
              f"max {max(r[3] for r in rows):.3f} (exact {max(r[3] for r in rows)!r}); points with max share >= 0.5: {ge}; "
              f"ties total {sum(r[6] for r in rows)}; prediction mismatches total {sum(r[7] for r in rows)}")

    print()
    print("COUNTS (91 records: N and 90 dose points):", COUNT)
    print(f"PROBLEMS: {len(problems)}")
    for p in problems:
        print("   ", p)
    print("RESULT:", "OK" if not problems else "PROBLEMS FOUND")


if __name__ == "__main__":
    main()
