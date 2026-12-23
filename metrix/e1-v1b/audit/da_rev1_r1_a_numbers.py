#!/usr/bin/env python3
"""data-auditor, E1-V1B revision 1, round 1, part A.

Independent recomputation of every number of revision-1 items 3, 4, 6 and 7
(tasks/E1V1B_REVIEW_GATE_REVISION_1.md part 1), from the v1 input records only:
  metrix/e1-v1/results/runs/{F,A,L}-seed{101,202,303}.json  (dose_points[].step, .acq, units.qa)
  metrix/e1-v1/results/preflight_record.json                (preflight.measured_seconds)
  metrix/e1-v1/reports/authoring/compute_estimate.txt       (token model numbers)
and comparison with the protocol (sections V, 12, 15), TARGET_SPACE.json (both read from the
staged tree 1154ce89 via git cat-file) and the Executor output compute_estimate_v1b.txt (text only).

Written by the data-auditor; no Executor code is imported, called or copied.
Standard library only; CPU only; no model, no tokenizer, no TEST.
"""
import datetime
import json
import math
import platform
import re
import socket
import subprocess
import sys
from fractions import Fraction as Fr

ROOT = "/home/user/OpenMythos"
TREE = "1154ce89a3b6118c9f118ad4302d08a1894be167"
V1RUNS = ROOT + "/metrix/e1-v1/results/runs"
PREFLIGHT = ROOT + "/metrix/e1-v1/results/preflight_record.json"
V1_TOKEN_TXT = ROOT + "/metrix/e1-v1/reports/authoring/compute_estimate.txt"
EXEC_TXT = ROOT + "/metrix/e1-v1b/reports/authoring/compute_estimate_v1b.txt"

MISMATCH = []


def git_blob(path):
    return subprocess.run(["git", "-C", ROOT, "cat-file", "-p", TREE + ":" + path],
                          check=True, capture_output=True).stdout.decode("utf-8")


def fr(x):
    return x if isinstance(x, Fr) else Fr(x)


def fmt(f):
    return "%s = %.4f" % (f, float(f))


def check(label, claimed, mine, tol=None):
    """claimed = value in the protocol / TARGET_SPACE.json / Executor output; mine = this script.
    Exact comparison for Fraction/int/str/bool; |diff| <= tol for floats."""
    if tol is None:
        ok = mine == claimed
    else:
        ok = abs(float(mine) - float(claimed)) <= tol
    print("  CHECK %-78s claimed=%-22s auditor=%-22s %s" % (label, claimed, mine, "OK" if ok else "MISMATCH"))
    if not ok:
        MISMATCH.append((label, mine, claimed))
    return ok


TIES = set()


def dec4(f):
    """4-decimal display as the documents print it ('%.4f' of the binary float). Exact values whose
    5th decimal is an exact 5 (ties) are collected in TIES and listed at the end (half-up would differ)."""
    f = Fr(f)
    if (f * 100000).denominator == 1 and (f * 100000).numerator % 10 == 5:
        TIES.add(f)
    return "%.4f" % float(f)


print("# data-auditor da_rev1_r1_a_numbers.py; host %s; %s; Python %s" % (
    socket.gethostname(), datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    platform.python_version()))
print("# environment: Claude Code cloud container (CPU only, no GPU); audited tree %s" % TREE)
print()

# ---------------------------------------------------------------------------------------------
print("=== A0. v1 inputs: dose-point Acq re-derived from units.qa (learned facts) ===")
curves = {}
for m in ("F", "A", "L"):
    for s in (101, 202, 303):
        d = json.load(open("%s/%s-seed%d.json" % (V1RUNS, m, s)))
        pts = []
        bad = 0
        for p in d["dose_points"]:
            per_fact = {}
            for u in p["units"]["qa"]:
                if "-L-" not in u["fact_id"]:
                    continue
                c, n = per_fact.get(u["fact_id"], (0, 0))
                per_fact[u["fact_id"]] = (c + (1 if u["correct"] else 0), n + 1)
            assert len(per_fact) == 240, len(per_fact)
            acq = sum(Fr(c, n) for c, n in per_fact.values()) / len(per_fact)
            sc = p["units"]["scores"]
            acq2 = sum(Fr(sc[k]) for k in sc if "-L-" in k) / sum(1 for k in sc if "-L-" in k)
            if not (acq == Fr(p["acq"]) == Fr(p["summary"]["acq"]) == acq2):
                bad += 1
            pts.append((p["step"], Fr(p["acq"])))
        curves[(m, s)] = pts
        print("  %s-seed%d: %d dose points, steps %s; acq == mean learned Score from units.qa == units.scores == summary.acq: mismatches %d"
              % (m, s, len(pts), [q for q, _ in pts], bad))
        if bad:
            MISMATCH.append(("A0 %s-%d" % (m, s), bad, 0))
print()

STEPS5 = (30, 60, 90, 120, 180)


def val(m, s, step):
    return dict(curves[(m, s)])[step]


print("=== A1. revision-1 item 3: Acq at step 180, F and A, six seeds ===")
v180 = {}
for m in ("F", "A"):
    for s in (101, 202, 303):
        v = val(m, s, 180)
        v180[(m, s)] = v
        print("  %s-seed%d step 180: %s  >= 0.80: %s" % (m, s, fmt(v), v >= Fr("0.80")))
allge = all(v >= Fr("0.80") for v in v180.values())
mn = min(v180.items(), key=lambda kv: kv[1])
print("  all six >= 0.80: %s; minimum %s (%s-seed%d)" % (allge, fmt(mn[1]), mn[0][0], mn[0][1]))
print()

print("=== A2. revision-1 item 4: Acq at steps 30, 60, 90; largest rise between adjacent dose points ===")
for m in ("F", "A"):
    for s in (101, 202, 303):
        print("  %s-seed%d: %s" % (m, s, "; ".join("step %d %s" % (q, fmt(val(m, s, q))) for q in (30, 60, 90))))


def rises(m, upto=None, with_n=None):
    out = []
    for s in (101, 202, 303):
        pts = list(curves[(m, s)])
        if with_n is not None:
            pts = [(0, with_n)] + pts
        if upto is not None:
            pts = [p for p in pts if p[0] <= upto]
        for (q1, a1), (q2, a2) in zip(pts, pts[1:]):
            r = a2 - a1
            out.append((r * 15 / (q2 - q1), r, q1, q2, s))
    return out


maxrate = {}
for m in ("F", "A", "L"):
    for label, kw in (("all adjacent dose points (30..960)", {}),
                      ("adjacent dose points up to step 240", {"upto": 240})):
        rs = rises(m, **kw)
        top = max(r[0] for r in rs)
        ties = [r for r in rs if r[0] == top]
        print("  %s, %s: largest rise per 15 steps %s; attained at %s" % (
            m, label, fmt(top), "; ".join("seed %d steps %d->%d (gap %d, rise %s)" % (r[4], r[2], r[3], r[3] - r[2], fmt(r[1])) for r in ties)))
        if not kw:
            maxrate[m] = top
    # per 3 steps (section V item 1, for the fine stage)
    rs = rises(m)
    top_rise = max(rs, key=lambda r: r[1])
    top3 = max(r[0] for r in rs) / 5
    print("  %s: largest absolute rise %s (seed %d, %d->%d, gap %d); largest mean rise per 3 steps %s"
          % (m, fmt(top_rise[1]), top_rise[4], top_rise[2], top_rise[3], top_rise[3] - top_rise[2], fmt(top3)))
    down = [r for r in rs if r[1] < 0]
    print("  %s: falling intervals %d of %d, largest fall %s" % (m, len(down), len(rs), fmt(-min(r[1] for r in rs))))
nacq = Fr(json.load(open(ROOT + "/metrix/e1-v1/results/n_dev_record.json"))["summary"]["acq"])
for m in ("F", "A"):
    rs = rises(m, with_n=nacq)
    print("  %s with N (step 0, Acq %s) prepended: largest rise per 15 steps %s (unchanged: %s)"
          % (m, fmt(nacq), fmt(max(r[0] for r in rs)), max(r[0] for r in rs) == maxrate[m]))
need = Fr("0.70") + Fr("0.05") - Fr("0.50")
fastest = max(maxrate["F"], maxrate["A"])
print("  from a_q < 0.50, one coarse check passes 0.70 + 0.05 = 0.75 only with a rise > %s in 15 steps" % fmt(need))
print("    (exact grid: a_prev <= 239/480, a_new >= 361/480, so the smallest such rise is %s)" % fmt(Fr(361 - 239, 480)))
print("  fastest v1 rate per 15 steps (F/A): %s; margin %s; ratio %s" % (fmt(fastest), fmt(need - fastest), "%.4f" % float(need / fastest)))
print("  fine stage: 0.05 / largest mean rise per 3 steps = %.4f; margin %s; identical ratio: %s"
      % (float(Fr("0.05") / (fastest / 5)), fmt(Fr("0.05") - fastest / 5), need / fastest == Fr("0.05") / (fastest / 5)))
print()

print("=== A3. revision-1 item 6: Acq at steps 30, 60, 90, 120, 180 and implied intervals ===")
print("  (two-stage schedule: coarse checks at multiples of 15 until the first a_q >= 0.50 (q0), then every 3 steps;")
print("   q0 is a multiple of 15, so every multiple of 15 is a check step until the stop; premise as the protocol:")
print("   unobserved checks between v1 dose points do not cross a level before the first observed crossing)")
item6 = {}
for m in ("F", "A"):
    for s in (101, 202, 303):
        known = [(q, val(m, s, q)) for q in STEPS5]
        print("  %s-seed%d: %s" % (m, s, " | ".join("%d: %s" % (q, fmt(a)) for q, a in known)))

        def bracket(level):
            lo = 0
            for q, a in known:
                if a >= level:
                    return lo, q
                lo = q
            return lo, None
        q0lo, q0hi = bracket(Fr("0.50"))
        q0set = [q for q in range(15, 241, 15) if q0lo < q <= q0hi]
        s70 = bracket(Fr("0.70"))
        s80 = bracket(Fr("0.80"))
        # enumerate every admissible schedule: q0 in q0set, stop = s_0.80 in a check step of (s80[0], s80[1]]
        stops, checks = set(), []
        for q0 in q0set:
            cand = [q for q in range(q0 + 3, 241, 3)] + [q0]
            for st in sorted(set(cand)):
                if not (s80[0] < st <= s80[1]):
                    continue
                if st == q0 and dict(known).get(q0, Fr(0)) < Fr("0.80") and q0 in dict(known):
                    continue
                n = q0 // 15 + (st - q0) // 3
                stops.add(st)
                checks.append((n, q0, st))
        item6[(m, s)] = (q0set, s70, s80, (min(stops), max(stops)), (min(checks)[0], max(checks)[0]),
                         max(checks))
        print("     q0 in %s; s_0.70 in (%d, %d]; s_0.80 in (%d, %d]; stop in [%d, %d]; checks %d..%d (most: q0 %d, stop %d)"
              % (q0set, s70[0], s70[1], s80[0], s80[1], min(stops), max(stops), min(checks)[0], max(checks)[0],
                 max(checks)[1], max(checks)[2]))
print()

# ---------------------------------------------------------------------------------------------
print("=== A4. revision-1 item 7: ST11 constants, E, H, expected values, segments, disk ===")
ms = json.load(open(PREFLIGHT))["preflight"]["measured_seconds"]
for k in ("G", "t_F", "t_L", "t_A", "t_ev", "t_load", "t_save", "t_reload"):
    print("  measured %-8s %.6f s" % (k, ms[k]))

# checks per run: enumerate q0 over every coarse step and 'never'
best = []
for q0 in list(range(15, 241, 15)) + [None]:
    n = 16 if q0 is None else q0 // 15 + (240 - q0) // 3
    best.append((n, q0))
print("  checks per run to S_max = 240 by q0: %s" % ", ".join("%s:%d" % ("never" if q0 is None else q0, n) for n, q0 in best))
cmax = max(best)[0]
print("  upper bound %d (q0 = %s); formula 1 + (240 - 15)/3 = %d" % (cmax, max(best)[1], 1 + (240 - 15) // 3))

# itemised plan (upper bound), each item: (segment, quantity, count)
SMAX = 240
plan_upper = []


def add(seg, qty, n, what):
    plan_upper.append((seg, qty, n, what))


# segment 1: steps 1-5 (preflight G, N, Gate D with Z0, P+, G-D4)
add("1", "G", 1, "preflight G (v1 G + 3 checks)")
add("1", "t_load", 1, "N"); add("1", "t_load", 3, "Z0"); add("1", "t_load", 3, "P+")
add("1", "t_F", 3 * 60, "Z0 3 x 60"); add("1", "t_F", 3 * 330, "P+ 3 x 330")
add("1", "t_ev", 1, "N DEV"); add("1", "t_ev", 3, "Z0 DEV"); add("1", "t_ev", 3, "P+ DEV"); add("1", "t_ev", 1, "G-D4 re-evaluation")
add("1", "t_save", 3, "Z0"); add("1", "t_save", 3, "P+")
add("1", "t_reload", 3, "G-D1 (Z0)"); add("1", "t_reload", 1, "G-D4 (P+)")
# segment 2: steps 6-7
add("2", "t_load", 3, "F@d0"); add("2", "t_load", 6, "S/Y")
add("2", "t_F", 3 * 330, "F@d0 3 x 330"); add("2", "t_F", 6 * 330, "S/Y 6 x 330")
add("2", "t_ev", 3, "F@d0 DEV"); add("2", "t_ev", 6, "S/Y DEV"); add("2", "t_ev", 3, "G0.8")
add("2", "t_save", 3, "F@d0"); add("2", "t_save", 6, "S/Y")
add("2", "t_reload", 3, "G0.8")
# segment 3: L selection
add("3", "t_load", 2, "L selection"); add("3", "t_L", 2 * SMAX, "L selection 2 x 240"); add("3", "t_chk", 2 * cmax, "L selection 2 x %d" % cmax)
# segments 4, 5, 6: main F, A, L
for seg, m, tq in (("4", "F", "t_F"), ("5", "A", "t_A"), ("6", "L", "t_L")):
    add(seg, "t_load", 3, "main %s" % m)
    if m == "A":
        add(seg, "t_load", 3, "A base copies")
    add(seg, tq, 3 * SMAX, "main %s 3 x 240" % m)
    add(seg, "t_chk", 3 * cmax, "main %s 3 x %d" % (m, cmax))
    add(seg, "t_ev", 3 * 2, "s_t full DEV 3 x 2")
    add(seg, "t_save", 3 * 2, "s_t saves 3 x 2")
# TEST
add("TEST", "t_load", 1, "TEST N")
add("TEST", "t_reload", 9, "TEST F@d0, S, Y")
add("TEST", "t_reload", 18, "TEST s_t (list <= 18)")
add("TEST", "full_test", 19, "N + 18 s_t")
add("TEST", "fact_test", 9, "F@d0, S, Y")

consts = {}
for seg, q, n, w in plan_upper:
    consts[q] = consts.get(q, 0) + n
print("  constants from the itemised plan: %s" % ", ".join("%s %d" % (k, v) for k, v in consts.items()))
t_F_steps, t_L_steps, t_A_steps = consts["t_F"], consts["t_L"], consts["t_A"]


def secs(qty, tchk, n=1):
    if qty == "G":
        return ms["G"] + 3 * tchk
    if qty == "t_chk":
        return n * tchk
    if qty == "full_test":
        return n * 1.26 * ms["t_ev"]
    if qty == "fact_test":
        return n * 0.53 * ms["t_ev"]
    return n * ms[qty]


def total(plan, tchk):
    return sum(secs(q, tchk, n) for _, q, n, _ in plan)


v1_token = open(V1_TOKEN_TXT).read()
mt = re.search(r"QA (\d+), closed-book (\d+), D1 (\d+), D2 (\d+) \(x ([\d.]+) padding\)", v1_token)
qa_tok, cb_tok, d1_tok, d2_tok, pad = int(mt.group(1)), int(mt.group(2)), int(mt.group(3)), int(mt.group(4)), float(mt.group(5))
mp = re.search(r"DEV evaluation without EM ([\d.]+) s", v1_token)
mp2 = re.search(r"Pilot DEV scoring tokens ~ (\d+) \((\d+) QA x ([\d.]+) \+ (\d+) CB x ([\d.]+) \+ (\d+) windows x ([\d.]+)\)", v1_token)
learned = qa_tok * 480 / 640
share = learned / (qa_tok + cb_tok + d1_tok + d2_tok * pad)
share_np = learned / (qa_tok + cb_tok + d1_tok + d2_tok)
tchk_tok = share * ms["t_ev"]
tchk_np = share_np * ms["t_ev"]
pilot_ev, pilot_tok = float(mp.group(1)), int(mp2.group(1))
tchk_pilot = pilot_ev * learned / pilot_tok
print("  t_chk token model (inputs from metrix/e1-v1/reports/authoring/compute_estimate.txt):")
print("    QA %d, closed-book %d, D1 %d, D2 %d x %.1f; learned = QA x 480/640 = %.1f; share %.4f; t_chk = %.4f s"
      % (qa_tok, cb_tok, d1_tok, d2_tok, pad, learned, share, tchk_tok))
print("    without D2 padding: share %.4f, t_chk %.4f s; Pilot scaling %.2f s x %.0f / %d = %.4f s"
      % (share_np, tchk_np, pilot_ev, learned, pilot_tok, tchk_pilot))
print("    plausibility of the token model inputs: 640 x 4 x %s = %.2f (QA %d); Pilot QA tokens %s x %s = %.2f"
      % (mp2.group(3), 640 * 4 * float(mp2.group(3)), qa_tok, mp2.group(2), mp2.group(3), int(mp2.group(2)) * float(mp2.group(3))))

E = {}
for tchk in (15.0, 20.13, tchk_tok, 25.0, 30.0):
    e = total(plan_upper, tchk)
    h = math.ceil(e / 3600 / 0.875 / 0.5 - 1e-12) * 0.5
    E[tchk] = e
    print("  t_chk %-9.4f s: E = %.1f s = %.4f h; checks share (836 t_chk) %.1f%% (with the 3 preflight checks %.1f%%); min H %.1f h"
          % (tchk, e, e / 3600, 100 * consts["t_chk"] * tchk / e, 100 * (consts["t_chk"] + 3) * tchk / e, h))
e25 = E[25.0]
H = math.ceil(e25 / 3600 / 0.875 / 0.5 - 1e-12) * 0.5
const_part = e25 - (consts["t_chk"] + 3) * 25.0
tmax = (0.875 * H * 3600 - const_part) / (consts["t_chk"] + 3)
print("  suggested H = %.1f h (E/0.875 = %.4f h); ST11 bound 0.875 H = %.4f h; ST11 holds off for t_chk <= %.4f s"
      % (H, e25 / 3600 / 0.875, 0.875 * H, tmax))

# expected (reference) plan
exp_checks = {}
exp_steps = {"F": 0, "A": 0}
basis = {"F": {101: (105, 180), 202: (105, 180), 303: (105, 180)},
         "A": {101: (75, 180), 202: (75, 120), 303: (75, 180)}}
for m in ("F", "A"):
    for s in (101, 202, 303):
        q0set, s70, s80, stop_rng, chk_rng, most = item6[(m, s)]
        q0, st = min(q0set), s80[1]
        n = q0 // 15 + (st - q0) // 3
        exp_checks[(m, s)] = n
        exp_steps[m] += st
        print("  expected %s-seed%d: q0 %d (earliest), stop %d (upper end of s_0.80), checks %d; equals the enumerated maximum %s"
              % (m, s, q0, st, n, (n, q0, st) == most))
        check("expected basis %s-seed%d (q0, stop) vs protocol section 12" % (m, s), basis[m][s], (q0, st))
seg_exp = {}
for variant, lchk in (("L checks upper", cmax), ("L coarse only", 16)):
    plan = []
    for seg, q, n, w in plan_upper:
        if seg == "4" and q == "t_F":
            n = exp_steps["F"]
        if seg == "5" and q == "t_A":
            n = exp_steps["A"]
        if seg == "4" and q == "t_chk":
            n = sum(exp_checks[("F", s)] for s in (101, 202, 303))
        if seg == "5" and q == "t_chk":
            n = sum(exp_checks[("A", s)] for s in (101, 202, 303))
        if seg in ("3", "6") and q == "t_chk":
            n = (2 if seg == "3" else 3) * lchk
        plan.append((seg, q, n, w))
    seg_exp[variant] = plan
    print("  expected (%s): F steps %d, F checks %d, A steps %d, A checks %d, L per run %d checks; E = %.1f s = %.4f h"
          % (variant, exp_steps["F"], sum(exp_checks[("F", s)] for s in (101, 202, 303)), exp_steps["A"],
             sum(exp_checks[("A", s)] for s in (101, 202, 303)), lchk, total(plan, 25.0), total(plan, 25.0) / 3600))
print("  per segment (hours, t_chk 25 s): segment | upper | expected L upper | expected L coarse")
segs = ["1", "2", "3", "4", "5", "6", "7", "TEST"]
seg_hours = {}
for sg in segs:
    row = []
    for plan in (plan_upper, seg_exp["L checks upper"], seg_exp["L coarse only"]):
        row.append(sum(secs(q, 25.0, n) for sgx, q, n, _ in plan if sgx == sg) / 3600)
    seg_hours[sg] = row
    print("    %-5s %.4f %.4f %.4f" % (sg, *row))
tot = [sum(seg_hours[sg][i] for sg in segs) for i in range(3)]
print("    total %.4f %.4f %.4f" % tuple(tot))

# GPU trial
trial = (5 * ms["t_load"] + 12 * (ms["t_F"] + 2 * ms["t_L"] + ms["t_A"]) + 16 * 25.0 + 4 * (ms["t_save"] + ms["t_ev"])
         + ms["t_reload"] + 1.26 * ms["t_ev"])
print("  GPU trial: 5 loads + 12 x (t_F + 2 t_L + t_A) + 16 x 25 + 4 x (save + DEV) + reload + 1.26 t_ev = %.1f s = %.4f h" % (trial, trial / 3600))

# disk
fbytes = json.load(open(V1RUNS + "/F-seed101.json"))["checkpoints"][0]["bytes"]
ltrain = json.load(open(V1RUNS + "/L-seed101.json"))["trainable"]
full_n = 15 + 6 * 2 + 1 + 2
ad_n = 3 * 2 + 2
full_gb = round(fbytes / 1e9, 2)
ad_gb = round(ltrain * 4 / 1e9, 2)
disk = full_n * full_gb + ad_n * ad_gb
sugg = math.ceil(disk * 1.2 / 50) * 50
print("  disk: full checkpoint %d bytes (v1 F-seed101) -> %.2f GB; L adapter %d params x 4 B = %.4f GB -> %.2f GB"
      % (fbytes, full_gb, ltrain, ltrain * 4 / 1e9, ad_gb))
print("  disk: full %d (always 15 + s_t of F, A 12 + preflight 1 + trial F, A 2) x %.2f = %.2f GB; adapters %d (main L s_t 6 + trial 2) x %.2f = %.2f GB; total %.2f GB; 1.2 x total = %.2f -> %d GB"
      % (full_n, full_gb, full_n * full_gb, ad_n, ad_gb, ad_n * ad_gb, disk, disk * 1.2, sugg))
print()

# ---------------------------------------------------------------------------------------------
print("=== A5. comparison with the protocol (staged tree), TARGET_SPACE.json (staged tree) and the Executor output ===")
proto = git_blob("metrix/e1-v1b/METRIX_E1V1B_PROTOCOL.md")
ts = json.loads(git_blob("metrix/e1-v1b/TARGET_SPACE.json"))
ex = open(EXEC_TXT).read()

print(" -- protocol section V item 2 (step 180) --")
line = [l for l in proto.split("\n") if l.startswith("2. **步数上限 S_max = 240")][0]
got = re.findall(r"(\d+)/(\d+) = (0\.\d{4})", line)
mine = [v180[(m, s)] for m in ("F", "A") for s in (101, 202, 303)]
check("V-2 six fractions at step 180 (order F101..A303)", [Fr(int(a), int(b)) for a, b, _ in got[:6]], mine)
check("V-2 six decimals", [d for _, _, d in got[:6]], [dec4(v) for v in mine])
check("V-2 minimum 0.8146 (A seed 101) stated", "最小 0.8146,A 种子 101" in line, True)

check("V-2 limitation: v1 L (1e-3) max Acq in the first 8 passes (steps <= 240)",
      re.search(r"前 8 遍的最大 Acq 为 (0\.\d{4})、(0\.\d{4})、(0\.\d{4})", line).groups(),
      tuple(dec4(max(a for q, a in curves[("L", s)] if q <= 240)) for s in (101, 202, 303)))
check("V-2 limitation: none of them passes 0.70 in the first 8 passes", "都没有越过 0.70" in line,
      all(max(a for q, a in curves[("L", s)] if q <= 240) < Fr("0.70") for s in (101, 202, 303)))

print(" -- protocol section V item 5 (rationale of revision-1 item 1: first pass with Acq >= 0.90) --")
line5 = [l for l in proto.split("\n") if l.startswith("5. **比较点取消 0.90**")][0]


def first_pass(m, s, level=Fr("0.90")):
    for q, a in curves[(m, s)]:
        if a >= level:
            return q // 30
    return None


check("V-5 A first pass >= 0.90 (32, 6, 16)", "**A 三个种子为 32、6、16**" in line5, [first_pass("A", s) for s in (101, 202, 303)] == [32, 6, 16])
check("V-5 F first pass >= 0.90 (8, 6, 6)", "F 三个种子为 8、6、6" in line5, [first_pass("F", s) for s in (101, 202, 303)] == [8, 6, 6])
check("V-5 L never within 32 passes", "三个种子在 32 遍内都没有达到" in line5, [first_pass("L", s) for s in (101, 202, 303)] == [None] * 3)
check("V-5 A seed 101 Acq at passes 6, 8, 11, 16, 23 and 32",
      re.search(r"第 6、8、11、16、23 遍的 Acq 为 (0\.\d{4})、(0\.\d{4})、(0\.\d{4})、(0\.\d{4})、(0\.\d{4}),第 32 遍\(v1 的最后一个剂量点\)才达到 (0\.\d{4})", line5).groups(),
      tuple(dec4(val("A", 101, q)) for q in (180, 240, 330, 480, 690, 960)))

print(" -- protocol section V item 1 (fine-stage tolerance; numbers kept from the draft) --")
line1 = [l for l in proto.split("\n") if l.startswith("1. **细检间隔 3 步与超调容差 0.05**")][0]
for sub in ("F 0.3167(19/60;种子 202,第 3→4 遍,30 步,折合每 3 步 0.0317)",
            "A 0.2771(133/480;种子 202,第 3→4 遍,30 步,每 3 步 0.0277)",
            "L 0.5229(251/480;种子 202,第 16→23 遍,210 步,每 3 步 0.0075;L 每 3 步的平均上升量最大为 0.0093,种子 101,第 4→6 遍,60 步)",
            "余量 0.0183(0.05 是该速率的 1.58 倍)",
            "F 的 27 个区间中 9 个下降,最大降幅 0.1875;L 8 个,0.2938;A 5 个,0.1104"):
    check("V-1 sentence present (values match A2 above): %s" % sub[:40], sub in line1, True)
print("    (auditor values: see A2 above: F 19/60 seed 202 90->120 = 0.0317 per 3; A 133/480 = 0.0277 per 3; L 251/480 480->690 per 3 = %s; L max per 3 %s; falls F 9/27 0.1875, L 8/27 0.2938, A 5/27 0.1104)"
      % (dec4(Fr(251, 480) / 70), dec4(max(r[0] for r in rises("L")) / 5)))

print(" -- protocol section V item 6 (steps 30, 60, 90; rates; margin) --")
line = [l for l in proto.split("\n") if l.startswith("6. **两段式学习量检查**")][0]
nums = re.findall(r"为 (0\.\d{4})、(0\.\d{4})、(0\.\d{4})", line)
mine6 = [[dec4(val(m, s, q)) for q in (30, 60, 90)] for m in ("F", "A") for s in (101, 202, 303)]
check("V-6 values at 30/60/90 (6 rows, 4 decimals)", [list(t) for t in nums], mine6)
mF = re.search(r"F 为 (\d+)/(\d+) = (0\.\d{4})", line)
mA = re.search(r"A 为 (\d+)/(\d+) = (0\.\d{4})", line)
check("V-6 F largest rise per 15 steps", Fr(int(mF.group(1)), int(mF.group(2))), maxrate["F"])
check("V-6 A largest rise per 15 steps", Fr(int(mA.group(1)), int(mA.group(2))), maxrate["A"])
check("V-6 F attained at seed 202 90->120 rise 0.3167", "种子 202,第 90→120 步,30 步上升 0.3167" in line, True)
check("V-6 A tie: seed 202 90->120 and seed 303 60->90, rise 0.2771", "种子 202 第 90→120 步与种子 303 第 60→90 步并列,30 步上升 0.2771" in line, True)
check("V-6 margin 0.0917", "余量为 0.0917" in line and dec4(need - fastest) == "0.0917", True)
check("V-6 ratio 1.58", "0.25 是该速率的 1.58 倍" in line and "%.2f" % float(need / fastest) == "1.58", True)
check("V-6 rise needed 0.25 (0.70 + 0.05 = 0.75)", "0.70 + 0.05 = 0.75" in line and "大于 0.25" in line and need == Fr(1, 4), True)

print(" -- protocol section V 'determinism' table and intervals --")
for m in ("F", "A"):
    for s in (101, 202, 303):
        row = [l for l in proto.split("\n") if l.startswith("| %s 种子 %d |" % (m, s))]
        cells = re.findall(r"(\d+)/(\d+) = (0\.\d{4})", row[0])
        check("V-det %s-seed%d fractions at 30,60,90,120,180" % (m, s), [Fr(int(a), int(b)) for a, b, _ in cells],
              [val(m, s, q) for q in STEPS5])
        check("V-det %s-seed%d decimals" % (m, s), [d for _, _, d in cells], [dec4(val(m, s, q)) for q in STEPS5])
det = [l for l in proto.split("\n") if l.startswith("这意味着 DEV 上 F、A 的 s_t 所在区间")][0]
claims = {
    "s_0.70 in (90,120] for F101, F202, A101, A202, A303": [item6[k][1] for k in (("F", 101), ("F", 202), ("A", 101), ("A", 202), ("A", 303))] == [(90, 120)] * 5 and "s_0.70 ∈ (90, 120](F 种子 101、202;A 三个种子)" in det,
    "s_0.70 in (120,180] for F303": item6[("F", 303)][1] == (120, 180) and "(120, 180](F 种子 303)" in det,
    "s_0.80 in (120,180] for F x3, A101, A303": [item6[k][2] for k in (("F", 101), ("F", 202), ("F", 303), ("A", 101), ("A", 303))] == [(120, 180)] * 5 and "s_0.80 ∈ (120, 180](F 三个种子;A 种子 101、303)" in det,
    "s_0.80 in (90,120] for A202": item6[("A", 202)][2] == (90, 120) and "(90, 120](A 种子 202)" in det,
    "q0 in {105,120} (F), {75,90} (A)": all(item6[("F", s)][0] == [105, 120] for s in (101, 202, 303)) and all(item6[("A", s)][0] == [75, 90] for s in (101, 202, 303)) and "q0 ∈ {105, 120}(F)或 {75, 90}(A)" in det,
    "stop in [123,180] (A202 [93,120])": all(item6[k][3] == (123, 180) for k in item6 if k != ("A", 202)) and item6[("A", 202)][3] == (93, 120) and "停止步在 [123, 180](A 种子 202 为 [93, 120])" in det,
}
for k, v in claims.items():
    check("V-det interval: " + k, v, True)

print(" -- protocol section 12 formula constants --")
fl = [l for l in proto.split("\n") if l.strip().startswith("E = [ G +")][0]
mf = re.search(r"G \+ (\d+)·t_load \+ (\d+)·t_F \+ (\d+)·t_L \+ (\d+)·t_A \+ (\d+)·t_chk \+ (\d+)·t_ev \+ (\d+)·t_save \+ (\d+)·t_reload \+ (\d+) × 1\.26·t_ev \+ (\d+) × 0\.53·t_ev", fl)
names = ["t_load", "t_F", "t_L", "t_A", "t_chk", "t_ev", "t_save", "t_reload", "full_test", "fact_test"]
for i, nm in enumerate(names):
    check("section 12 formula constant %s" % nm, int(mf.group(i + 1)), consts[nm])
tsf = ts["gpu"]["st11_estimate"]
mt2 = re.search(r"G \+ (\d+) t_load \+ (\d+) t_F \+ (\d+) t_L \+ (\d+) t_A \+ (\d+) t_chk \+ (\d+) t_ev \+ (\d+) t_save \+ (\d+) t_reload \+ (\d+) \* 1\.26 t_ev \+ (\d+) \* 0\.53 t_ev", tsf)
for i, nm in enumerate(names):
    check("TARGET_SPACE gpu.st11_estimate constant %s" % nm, int(mt2.group(i + 1)), consts[nm])
check("section 12 'checks per run 76 = 1 + (240 - 15) / 3'", "每次训练的检查次数上限 76 = 1 + (240 − 15) / 3" in proto, cmax == 76)
check("TARGET_SPACE counts.checks_per_run_upper_bound", ts["counts"]["checks_per_run_upper_bound"], cmax)
check("TARGET_SPACE counts.learning_quantity_checks_upper_bound", ts["counts"]["learning_quantity_checks_upper_bound"], consts["t_chk"])
check("TARGET_SPACE counts.full_dev_evaluations_upper_bound", ts["counts"]["full_dev_evaluations_upper_bound"], consts["t_ev"])
check("TARGET_SPACE counts.test_list_checkpoints_upper_bound", ts["counts"]["test_list_checkpoints_upper_bound"], 18)
check("TARGET_SPACE counts.s_t_per_main_run_upper_bound", ts["counts"]["s_t_per_main_run_upper_bound"], 2)
check("TARGET_SPACE acquisition_check.check_steps mentions 76", "1 + (240 - 15) / 3 = 76" in ts["acquisition_check"]["check_steps"], True)
for sub, n in (("31 次 base 加载:N 1、Z0 3、P+ 3、F@d0 3、S/Y 6、L 选择 2、主实验 9、A 的 base 副本 3、TEST 的 N 1", consts["t_load"]),
               ("4860 步按 t_F:Z0 3 × 60 + P+ 3 × 330 + F@d0 3 × 330 + S、Y 6 × 330 + 主实验 F 3 × 240", consts["t_F"]),
               ("1200 步按 t_L:L 选择 2 × 240 + 主实验 L 3 × 240;720 步按 t_A:主实验 A 3 × 240", consts["t_L"] + consts["t_A"]),
               ("836 次学习量检查:(主实验 9 + L 选择 2)× 76", consts["t_chk"]),
               ("38 次完整 DEV 评测:N 1、Z0 3、P+ 3、G-D4 1、F@d0 3、S/Y 6、G0.8 3、s_t 18(9 × 2)", consts["t_ev"]),
               ("33 次保存:F@d0、S、Y、P+、Z0 各 3(15)与 s_t 18", consts["t_save"]),
               ("34 次重载:G-D1 3、G-D4 1、G0.8 3、TEST 的 F@d0、S、Y 9 与 s_t 18", consts["t_reload"]),
               ("19 次完整 TEST 评测(N 与 TEST 清单中最多 18 个 s_t checkpoint", consts["full_test"]),
               ("9 次只有事实 QA 的 TEST 评测(F@d0、S、Y", consts["fact_test"])):
    check("section 12 breakdown present: %s... (my total %d)" % (sub[:22], n), sub in proto, True)
# sum checks of the breakdowns
check("31 = 1+3+3+3+6+2+9+3+1", 1 + 3 + 3 + 3 + 6 + 2 + 9 + 3 + 1, consts["t_load"])
check("4860 = 180+990+990+1980+720", 3 * 60 + 3 * 330 + 3 * 330 + 6 * 330 + 3 * 240, consts["t_F"])
check("1200 = 480+720; 720 = 3x240", (2 * 240 + 3 * 240, 3 * 240), (consts["t_L"], consts["t_A"]))
check("836 = 11 x 76", 11 * 76, consts["t_chk"])
check("38 = 1+3+3+1+3+6+3+18", 1 + 3 + 3 + 1 + 3 + 6 + 3 + 18, consts["t_ev"])
check("33 = 15+18; 34 = 3+1+3+9+18", (15 + 18, 3 + 1 + 3 + 9 + 18), (consts["t_save"], consts["t_reload"]))

print(" -- section 12 / 15 estimate table, H, t_chk bound --")
rows = re.findall(r"^ *\| \**(15|20\.13|25|30) 秒[^|]*\| \**([\d.]+) 小时\** \| ([\d.]+)% \| \**([\d.]+) 小时\** \|", proto, re.M)
for t, eh, sh, hh in rows:
    tt = tchk_tok if t == "20.13" else float(t)
    e = E[tt]
    check("section 12 table t_chk %s: E (2 decimals)" % t, eh, "%.2f" % (e / 3600))
    check("section 12 table t_chk %s: checks share" % t, sh, "%.1f" % (100 * consts["t_chk"] * tt / e))
    check("section 12 table t_chk %s: min H" % t, float(hh), math.ceil(e / 3600 / 0.875 / 0.5 - 1e-12) * 0.5)
check("section 12 table rows found", len(rows), 4)
for k, t in (("t_chk_15.0", 15.0), ("t_chk_25.0", 25.0), ("t_chk_30.0", 30.0)):
    check("TARGET_SPACE gpu.estimate_hours[%s] (3 decimals)" % k, "%.3f" % ts["gpu"]["estimate_hours"][k], "%.3f" % (E[t] / 3600))
print("  NOTE the '20.13 s' row: E at the unrounded token-model t_chk %.4f s = %.4f h; at the literal 20.13 s = %.4f h (difference %.1f s)"
      % (tchk_tok, E[tchk_tok] / 3600, E[20.13] / 3600, E[tchk_tok] - E[20.13]))
check("TARGET_SPACE gpu.estimate_hours[t_chk_20.13] vs E at the token-model t_chk (unrounded)", "%.3f" % ts["gpu"]["estimate_hours"]["t_chk_20.13"], "%.3f" % (E[tchk_tok] / 3600))
check("token model t_chk (2 decimals) = 20.13", "20.13", "%.2f" % tchk_tok)
check("token model share 0.1771 / 0.1962 / 22.31 / 17.81",
      ("0.1771", "0.1962", "22.31", "17.81"), ("%.4f" % share, "%.4f" % share_np, "%.2f" % tchk_np, "%.2f" % tchk_pilot))
check("protocol states learned tokens 58,524", "78,032 × 480/640 = 58,524" in proto and learned == 58524, True)
check("H suggestion", ts["gpu"]["gpu_hours_limit_suggested"], H)
check("H suggestion in protocol section 12 and 15 (10.5, 10.40, 9.1875)",
      "E / 0.875 = 10.40 小时 → **10.5 小时**(ST11 界限 9.1875 小时" in proto and "%.2f" % (e25 / 3600 / 0.875) == "10.40" and 0.875 * H == 9.1875, True)
check("t_chk bound for H = 10.5 (2 decimals) vs '25.37'", "25.37", "%.2f" % tmax)
check("t_chk bound 25.37 stated in protocol and TARGET_SPACE", "t_chk ≤ 25.37 秒" in proto and "t_chk <= 25.37 s" in ts["gpu"]["gpu_hours_limit_rule"], True)
check("alternative H at t_chk 20.13", float(ts["gpu"]["gpu_hours_limit_alternative"].split()[0]), math.ceil(E[20.13] / 3600 / 0.875 / 0.5 - 1e-12) * 0.5)

print(" -- expected values and per-segment hours --")
er = ts["gpu"]["expected_hours_reference"]
check("TARGET_SPACE expected L_checks_upper_bound", "%.3f" % er["L_checks_upper_bound"], "%.3f" % tot[1])
check("TARGET_SPACE expected L_coarse_checks_only", "%.3f" % er["L_coarse_checks_only"], "%.3f" % tot[2])
check("protocol expected 7.25 / 5.17", ("**7.25 小时**" in proto, "**5.17 小时**" in proto, "7.25", "5.17"), (True, True, "%.2f" % tot[1], "%.2f" % tot[2]))
psh = er["per_segment_hours"]
for sg in segs:
    check("TARGET_SPACE per_segment_hours[%s]" % sg, ["%.3f" % x for x in psh[sg]], ["%.3f" % x for x in seg_hours[sg]])
check("TARGET_SPACE per_segment_hours[total]", ["%.3f" % x for x in psh["total"]], ["%.3f" % x for x in tot])
seg_lab = {"1": "段 1(", "2": "段 2(", "3": "段 3(", "4": "段 4(", "5": "段 5(", "6": "段 6(", "7": "段 7(", "TEST": "TEST(", "total": "合计"}
for sg in segs + ["total"]:
    r = [l for l in proto.split("\n") if l.startswith("  | " + seg_lab[sg])]
    vals = re.findall(r"\| (0|[\d]+\.\d{3})(?:\([^)]*\))? ", r[0] + " ")
    want = tot if sg == "total" else seg_hours[sg]
    check("protocol per-segment row %s" % sg, vals[-3:] if sg != "7" else ["%.3f" % float(v) for v in vals[-3:]],
          ["%.3f" % x for x in want])
check("TARGET_SPACE expected basis (F 180x3; A 180,120,180; q0 F 105, A 75)",
      "(F 180, 180, 180; A 180, 120, 180)" in er["basis"] and "(F 105, A 75)" in er["basis"], True)
check("protocol expected checks F 32,32,32; A 40,20,40",
      "检查次数 F 32、32、32,A 40、20、40" in proto,
      [exp_checks[("F", s)] for s in (101, 202, 303)] + [exp_checks[("A", s)] for s in (101, 202, 303)] == [32, 32, 32, 40, 20, 40])
check("GPU trial estimate (TARGET_SPACE gpu_trial.estimate_hours, 2 decimals)", "%.2f" % ts["gpu_trial"]["estimate_hours"], "%.2f" % (trial / 3600))
check("protocol GPU trial 0.32 h", "估计 0.32 小时" in proto, True)

print(" -- disk --")
check("protocol disk sentence", "完整 FP32 checkpoint 最多 30 个" in proto and "共 206.4 GB" in proto and "共 1.1 GB" in proto and "合计约 207.5 GB" in proto and "≥ 250 GB" in proto, True)
check("disk numbers (30, 206.4, 8, 1.1, 207.5, 250)", (30, "206.4", 8, "1.1", "207.5", 250), (full_n, "%.1f" % (full_n * full_gb), ad_n, "%.1f" % (ad_n * ad_gb), "%.1f" % disk, sugg))
check("TARGET_SPACE checkpoint_retention.disk", "about 207.5 GB: 30 full checkpoints x 6.88 GB + 8 L adapters x 0.14 GB" in ts["checkpoint_retention"]["disk"] and ">= 250 GB" in ts["checkpoint_retention"]["disk"], True)

print(" -- Executor output compute_estimate_v1b.txt --")
for t, eh in re.findall(r"t_chk = ([\d.]+) s \([^)]*\): E = [\d.]+ s = ([\d.]+) h", ex):
    tt = tchk_tok if t == "20.13" else float(t)
    check("Executor E at t_chk %s%s" % (t, " (token-model value, unrounded)" if t == "20.13" else ""), eh, "%.3f" % (E[tt] / 3600))
for m, s, st, n in re.findall(r"^  ([FA])-seed(\d+): stop at (\d+), checks (\d+)", ex, re.M):
    check("Executor expected %s-seed%s checks" % (m, s), int(n), exp_checks[(m, int(s))])
for m, s, a, b, c, d, e1, f1, g1, h1, i1, j1 in re.findall(
        r"^    ([FA])-seed(\d+): s_0\.70 in \((\d+), (\d+)\] .*?; s_0\.80 in \((\d+), (\d+)\] .*?; q0 in \[(\d+), (\d+)\]; stop in \[(\d+), (\d+)\]; checks (\d+)\.\.(\d+)", ex, re.M):
    q0set, s70, s80, stp, chk, _ = item6[(m, int(s))]
    check("Executor item-6 %s-seed%s" % (m, s), tuple(int(x) for x in (a, b, c, d, e1, f1, g1, h1, i1, j1)),
          (s70[0], s70[1], s80[0], s80[1], q0set[0], q0set[-1], stp[0], stp[1], chk[0], chk[1]))
for m, sd, rest in re.findall(r"^  ([FA])-seed(\d+)((?:\s+\d+/\d+\s+0\.\d{4}){5})\s*$", ex, re.M):
    pairs = re.findall(r"(\d+)/(\d+)\s+(0\.\d{4})", rest)
    check("Executor V1 CURVES row %s-seed%s (fractions at 30..180)" % (m, sd), [Fr(int(a), int(b)) for a, b, _ in pairs],
          [val(m, int(sd), q) for q in STEPS5])
m3 = re.search(r"item 3: Acq at step 180 >= 0\.80 for all six: (\w+); minimum (\d+)/(\d+)", ex)
check("Executor item 3 (all >= 0.80, minimum)", (m3.group(1) == "True", Fr(int(m3.group(2)), int(m3.group(3)))), (allge, mn[1]))
m4F = re.search(r"item 4: largest rise per 15 steps between adjacent dose points, F: (\d+)/(\d+)", ex)
m4A = re.search(r"item 4: largest rise per 15 steps between adjacent dose points, A: (\d+)/(\d+)", ex)
check("Executor item 4 F, A largest rise per 15 steps", (Fr(int(m4F.group(1)), int(m4F.group(2))), Fr(int(m4A.group(1)), int(m4A.group(2)))), (maxrate["F"], maxrate["A"]))
m4m = re.search(r"margin over the largest v1 rate per 15 steps \(([\d.]+)\): ([\d.]+); ratio ([\d.]+)", ex)
check("Executor item 4 margin and ratio", m4m.groups(), ("%.4f" % float(fastest), "%.4f" % float(need - fastest), "%.2f" % float(need / fastest)))
mc = re.search(r"t_load (\d+) = .*?\n.*?t_F (\d+) = .*?\n.*?t_L (\d+) = .*?; t_A (\d+) = .*?\n.*?t_chk (\d+) = .*?\n.*?t_ev (\d+) = .*?\n.*?t_save (\d+) = .*?; t_reload (\d+) = .*?\n.*?TEST: (\d+) full .*?; (\d+) fact-only", ex)
check("Executor COUNTS constants", [int(x) for x in mc.groups()], [consts[k] for k in ("t_load", "t_F", "t_L", "t_A", "t_chk", "t_ev", "t_save", "t_reload", "full_test", "fact_test")])
md = re.search(r"DISK \(upper bound\): full FP32 checkpoints (\d+) .*? = ([\d.]+) GB; L adapters (\d+) .*? = ([\d.]+) GB; total ([\d.]+) GB; suggestion = .*?: (\d+) GB", ex)
check("Executor DISK", md.groups(), (str(full_n), "%.1f" % (full_n * full_gb), str(ad_n), "%.1f" % (ad_n * ad_gb), "%.1f" % disk, str(sugg)))
for sg, lab in (("1", "1 (steps 1-5)"), ("2", "2 (steps 6-7)"), ("3", "3 (step 7a)"), ("4", "4 (main F)"), ("5", "5 (main A)"), ("6", "6 (main L)"), ("7", "7 (step 9)"), ("TEST", "TEST (steps 10-11)")):
    mrow = re.search(r"^    " + re.escape(lab) + r"\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)$", ex, re.M)
    check("Executor per-segment row %s" % sg, list(mrow.groups()), ["%.3f" % x for x in seg_hours[sg]])
mE = re.search(r"variant: L checks at the upper bound.*?E_expected = ([\d.]+) s = ([\d.]+) h", ex)
mE2 = re.search(r"variant: L coarse checks only.*?E_expected = ([\d.]+) s = ([\d.]+) h", ex)
check("Executor expected (L upper) seconds", mE.group(1), "%.1f" % total(seg_exp["L checks upper"], 25.0))
check("Executor expected (L coarse) seconds", mE2.group(1), "%.1f" % total(seg_exp["L coarse only"], 25.0))
mT = re.search(r"GPU TRIAL .*?estimate ([\d.]+) s", ex)
check("Executor GPU trial seconds", mT.group(1), "%.1f" % trial)
mt3 = re.search(r"t_chk = share x t_ev = ([\d.]+) s", ex)
check("Executor token-model t_chk", mt3.group(1), "%.2f" % tchk_tok)
mH = re.search(r"ST11 holds off for a measured t_chk <= ([\d.]+) s", ex)
check("Executor t_chk bound", mH.group(1), "%.2f" % tmax)
print()
print("Review Gate's rough figures (revision 1 item 7): E upper ~9.1 h, H ~10.5 h, expected ~5-6 h")
for lab, v, rg in (("E upper", e25 / 3600, 9.1), ("H", H, 10.5), ("expected, L checks upper", tot[1], 6.0), ("expected, L coarse only", tot[2], 5.0)):
    print("  %-26s mine %.3f vs Review Gate %.1f: relative difference %.1f%%" % (lab, v, rg, 100 * (v - rg) / rg))
print()
print("display ties (exact value has 5 at the 5th decimal; documents print '%%.4f' of the float, half-up would differ): %s"
      % ", ".join("%s = %s" % (f, "%.5f" % float(f)) for f in sorted(TIES)))
print("MISMATCHES: %d" % len(MISMATCH))
for m in MISMATCH:
    print("  ", m)
print("RESULT: %s" % ("PASS" if not MISMATCH else "MISMATCH"))
