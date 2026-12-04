#!/usr/bin/env python3
"""data-auditor, E1-V1B revision 1, round 1, part B.

(1) Does the protocol / TARGET_SPACE.json (staged tree 1154ce89) require every segment to push the full
    sequence of check steps q and values a_q (main runs and L selection)?
(2) An independent decision program (written here from the protocol text: sections 6.3, 6.4, 6.9,
    section 10 "segments and early stop" a-h, section 13 ST21/ST22, section 14 early-end cases).
    Input: per run only the sequence (q, a_q) of exact fractions. Output: per (method, seed, t) status,
    per (method, t) comparability, NOT_RUN, ST21/ST22, TEST list, final status (where a_q decides it),
    termination-check class. Run on constructed scenarios and on an exhaustive enumeration of outcomes.
(3) Does any decision use a damage value? (structural + metamorphic check)

Written by the data-auditor; no Executor code is imported, called or copied. Standard library only.
"""
import datetime
import itertools
import json
import platform
import random
import socket
import subprocess
from fractions import Fraction as Fr

ROOT = "/home/user/OpenMythos"
TREE = "1154ce89a3b6118c9f118ad4302d08a1894be167"
SWITCH, T70, T80, TAU = Fr("0.50"), Fr("0.70"), Fr("0.80"), Fr("0.05")
TS = (T70, T80)
COARSE, FINE, SMAX = 15, 3, 240
SEEDS = (101, 202, 303)
FINDINGS = []


def git_blob(path):
    return subprocess.run(["git", "-C", ROOT, "cat-file", "-p", TREE + ":" + path],
                          check=True, capture_output=True).stdout.decode("utf-8")


print("# data-auditor da_rev1_r1_b_stoprules.py; host %s; %s; Python %s" % (
    socket.gethostname(), datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    platform.python_version()))
print("# environment: Claude Code cloud container (CPU only, no GPU); audited tree %s" % TREE)
print()
proto = git_blob("metrix/e1-v1b/METRIX_E1V1B_PROTOCOL.md")
ts = json.loads(git_blob("metrix/e1-v1b/TARGET_SPACE.json"))

# =============================================================================================
print("=== B1. are the full (q, a_q) sequences required in the pushed records? ===")
req = [
    ("protocol 10 a (every segment)", "每段结束时把该段的全部记录(含每次学习量检查的步数 q 与 a_q 的完整序列)提交并推送,然后才进入下一段"),
    ("protocol 10 step 8 (main runs)", "每次训练一条记录 `results/runs/<run>.json`(含每次检查的步数 q 与 a_q)"),
    ("protocol 6.9 record (L selection)", "`results/l_selection_record.json`(每个候选:每次检查的步数 q、a_q 与 240 条 learned fact 的 Score,q0,停止步"),
    ("protocol 14 unit values", "每次学习量检查的 240 条 learned fact 的 Score"),
    ("protocol 6.4 item 9 (exact a_q)", "a_q、Acq 与 TEST 学习量按精确有理数计算"),
    ("protocol 10 b (DEV only, program)", "全部是事先写定的数值判定,由程序执行,只用 DEV(学习量检查的 a_q),不看任何损伤数值"),
    ("protocol 13 (after ST22)", "ST21、ST22 与第 10 节第 c 款(方法内提前结束)的判定只用学习量检查的 a_q(DEV),由程序执行,不看任何损伤数值"),
]
for lab, sub in req:
    print("  %-38s present: %s" % (lab, sub in proto))
    if sub not in proto:
        FINDINGS.append("B1 missing in protocol: " + lab)
seg = ts["segments"]
rv = {r["file"]: r for r in ts["reported_values"]}
runs_rv = rv["metrix/e1-v1b/results/runs/<run>.json"]["value"]
lsel_rv = rv["metrix/e1-v1b/results/l_selection_record.json"]["value"]
sfr_rv = rv["metrix/e1-v1b/results/selection_freeze_record.json"]["value"]
jreq = [
    ("TARGET_SPACE segments.commit_rule", "with the full sequence of check steps q and values a_q" in seg["commit_rule"]),
    ("TARGET_SPACE segments.decisions (DEV only, no damage)", "executed by the program on DEV only (a_q), never on damage values" in seg["decisions"]),
    ("TARGET_SPACE reported_values[runs]: per check q, a_q, 240 Scores, q0", "per check the step q, a_q and the 240 learned-fact Scores, and q0 (main runs)" in runs_rv),
    ("TARGET_SPACE reported_values[l_selection]: every check q, a_q, q0, stop, status", "per candidate every check step q, a_q and the 240 learned-fact Scores, q0, stop step, status at t = 0.80" in lsel_rv),
    ("TARGET_SPACE reported_values[selection_freeze]: NOT_RUN, ST21/ST22", "seeds NOT_RUN with reason; stop code ST21 or ST22 and final status NOT_REACHED when triggered" in sfr_rv),
]
for lab, ok in jreq:
    print("  %-70s %s" % (lab, ok))
    if not ok:
        FINDINGS.append("B1 missing in TARGET_SPACE: " + lab)
print("  segments.order: %s" % "; ".join("%s=%s" % (o["segment"], o["content"]) for o in seg["order"]))
print()


# =============================================================================================
# The decision program (only (q, a_q) pairs are read)
def run_schedule(curve):
    """Produce the check sequence a correct implementation would record, for a curve step -> a."""
    seq, q, fine = [], COARSE, False
    while True:
        a = curve(q)
        seq.append((q, a))
        if a >= T80 or q == SMAX:
            return seq
        if not fine and a >= SWITCH:
            fine = True
        q += FINE if fine else COARSE


def validate(seq):
    """Check a recorded sequence against protocol 6.3: coarse 15 until first a >= 0.50 (q0), then +3;
    stop after the first a >= 0.80 or after the check at 240. Returns (ok, q0, stop, msg)."""
    q_exp, fine, q0 = COARSE, False, None
    for i, item in enumerate(seq):
        q, a = item[0], item[1]            # extra fields (if any) are ignored
        if q != q_exp:
            return False, q0, None, "check %d at step %d, expected %d" % (i, q, q_exp)
        last = (a >= T80) or (q == SMAX)
        if last and i != len(seq) - 1:
            return False, q0, None, "checks continue after the stop at step %d" % q
        if not fine and a >= SWITCH:
            fine, q0 = True, q
        q_exp = q + (FINE if fine else COARSE)
    q, a = seq[-1][0], seq[-1][1]
    if not (a >= T80 or q == SMAX):
        return False, q0, q, "INCOMPLETE: last check step %d < 240 without a_q >= 0.80 (not NEVER; other stop codes)" % q
    return True, q0, q, "ok"


def seed_status(seq, t):
    """protocol 6.4 items 1-4 for one run and one t."""
    for item in seq:
        q, a = item[0], item[1]            # extra fields (if any) are ignored
        if a >= t:
            if a - t > TAU:
                return ("NOT_REACHED", "OVERSHOOT", q, a)
            return ("REACHED", None, q, a)
    return ("NOT_REACHED", "NEVER", None, None)


def decide(l_sel, main):
    """l_sel: {'1e-4': seq, '3e-4': seq}; main: {(method, seed): seq} (sequences a run WOULD record if it ran).
    Returns a dict with every decision; reads nothing but (q, a_q)."""
    out = {"runs": {}, "seed": {}, "method": {}, "not_run": {}, "stop_code": None, "segments_run": [], "notes": []}
    # segment 3: L selection (protocol 6.9)
    lst = {}
    for lr in ("1e-4", "3e-4"):
        ok, q0, stop, msg = validate(l_sel[lr])
        lst[lr] = seed_status(l_sel[lr], T80)
        out["runs"]["Lsel-" + lr] = (ok, q0, stop, msg)
    R = [lr for lr in ("1e-4", "3e-4") if lst[lr][0] == "REACHED"]
    l_choice = "3e-4" if len(R) == 2 else (R[0] if R else "EXCLUDED")
    out["l_selection"] = {"status": lst, "R": R, "choice": l_choice}
    out["segments_run"].append("3")
    early = {}

    def run_method(m):
        early[m] = None
        for s in SEEDS:
            if early[m] is not None:
                out["not_run"][(m, s)] = "method early end: %s-%d at 0.80 %s" % early[m]
                continue
            seq = main[(m, s)]
            out["runs"]["%s-%d" % (m, s)] = validate(seq)
            for t in TS:
                out["seed"][(m, s, t)] = seed_status(seq, t)
            st80 = out["seed"][(m, s, T80)]
            if st80[0] != "REACHED":            # section 10 c
                early[m] = (m, s, st80[1])

    def method_state(m, t):
        if m == "L" and l_choice == "EXCLUDED":
            return "NOT_REACHED(EXCLUDED)"
        if m not in early:
            return "NOT_REACHED(not run after ST21; 6.4 item 5 'otherwise'; finding G1)"
        if early[m] is not None:
            return "NOT_REACHED(method early end, trigger %s-%d %s)" % early[m]
        if all(out["seed"][(m, s, t)][0] == "REACHED" for s in SEEDS):
            return "COMPARABLE"
        return "NOT_REACHED(seed)"

    # segment 4: F
    run_method("F"); out["segments_run"].append("4")
    if method_state("F", T80) != "COMPARABLE":   # ST21
        out["stop_code"] = "ST21"
        for m in ("A", "L"):
            for s in SEEDS:
                out["not_run"][(m, s)] = "ST21 (F not comparable at 0.80; trigger %s-%d %s)" % early["F"]
    else:
        run_method("A"); out["segments_run"].append("5")
        if l_choice != "EXCLUDED":
            run_method("L"); out["segments_run"].append("6")
        else:
            out["segments_run"].append("6 skipped (L EXCLUDED)")
        if method_state("A", T80) != "COMPARABLE" and method_state("L", T80) != "COMPARABLE":
            out["stop_code"] = "ST22"
    out["segments_run"].append("7")
    for m in ("F", "A", "L"):
        for t in TS:
            out["method"][(m, t)] = method_state(m, t)
    # TEST list (6.8 items 4, 6)
    tl = set()
    if out["stop_code"] is None:
        for m in ("F", "A", "L"):
            for t in TS:
                if out["method"][(m, t)] == "COMPARABLE":
                    for s in SEEDS:
                        tl.add((m, s, out["seed"][(m, s, t)][2]))
    out["test_list"] = sorted(tl)
    # main family before TEST (9.7 item 3)
    fam = {}
    for x in ("A", "L"):
        if out["stop_code"] is not None:
            fam[x] = "NOT_REACHED (stop code)"
        elif out["method"][(x, T80)] == "COMPARABLE" and out["method"][("F", T80)] == "COMPARABLE":
            fam[x] = "to TEST (conclusion word or MATCH_FAILED decided on TEST)"
        else:
            fam[x] = "NOT_REACHED"
    out["family"] = fam
    out["final"] = "NOT_REACHED (%s)" % out["stop_code"] if out["stop_code"] else "decided on TEST (9.7 item 3)"
    # termination-check class (section 14)
    any_early = any(v is not None for v in early.values())
    any_not_run_by_c = any(v.startswith("method early end") for v in out["not_run"].values())
    if out["stop_code"]:
        tc = "PASS_EARLY_STOP (case a, %s)" % out["stop_code"]
    elif any_early and any_not_run_by_c:
        tc = "PASS_EARLY_STOP (case c)"
    elif any_early:
        tc = ("PASS_EARLY_STOP by section 10 g and the section-13 closing paragraph (every method early end); "
              "section 14 case (c) adds 'with seeds recorded as NOT_RUN', none here (finding G2)")
    else:
        tc = "PASS if steps 10-12 run (Owner approval of TEST is not an a_q decision)"
    out["termination_check"] = tc
    out["early"] = early
    return out


# =============================================================================================
def grid(x):
    """floor to the 1/480 grid (a_q is a multiple of 1/480)."""
    x = Fr(x)
    return Fr((x * 480).numerator // (x * 480).denominator, 480)


def curve(points):
    """piecewise linear through (step, value) points, values floored to k/480."""
    pts = [(s, Fr(v)) for s, v in points]

    def f(q):
        for (s1, v1), (s2, v2) in zip(pts, pts[1:]):
            if s1 <= q <= s2:
                return grid(v1 + (v2 - v1) * Fr(q - s1, s2 - s1))
        return grid(pts[-1][1])
    return f


C = {
    "normal": curve([(0, "0.23"), (90, "0.45"), (105, "0.55"), (180, "0.81"), (240, "0.90")]),
    "normal_fast": curve([(0, "0.23"), (75, "0.48"), (90, "0.60"), (120, "0.82"), (240, "0.90")]),
    "coarse_over_070": curve([(0, "0.23"), (90, "0.45"), (105, "0.78"), (180, "0.83"), (240, "0.90")]),
    "coarse_jump_082": curve([(0, "0.23"), (90, "0.45"), (105, "0.82"), (240, "0.90")]),
    "coarse_jump_086": curve([(0, "0.23"), (90, "0.45"), (105, "0.86"), (240, "0.90")]),
    "fine_over_080": curve([(0, "0.23"), (90, "0.45"), (105, "0.55"), (150, "0.79"), (153, "0.86"), (240, "0.90")]),
    "never_080": curve([(0, "0.23"), (90, "0.45"), (105, "0.55"), (240, "0.78")]),
    "never_050": curve([(0, "0.23"), (240, "0.45")]),
    "fall_below_050": curve([(0, "0.23"), (90, "0.45"), (105, "0.52"), (120, "0.40"), (200, "0.81"), (240, "0.90")]),
}


def show_seq(name):
    seq = run_schedule(C[name])
    ok, q0, stop, msg = validate(seq)
    st = {str(t): seed_status(seq, t) for t in TS}
    print("  curve %-16s checks %2d, q0 %s, stop %s, schedule %s; steps %s" % (name, len(seq), q0, stop, msg, [q for q, _ in seq]))
    print("    a_q: %s" % ", ".join("%d:%s" % (q, a) for q, a in seq))
    print("    0.70 -> %s; 0.80 -> %s" % (fmtst(st["7/10"]), fmtst(st["4/5"])))
    return seq


def fmtst(s):
    if s[2] is None:
        return "%s(%s)" % (s[0], s[1])
    return "%s%s s_t=%d a=%s=%.4f" % (s[0], "" if s[1] is None else "(%s)" % s[1], s[2], s[3], float(s[3]))


print("=== B2a. the constructed curves and their recorded sequences (two-stage schedule) ===")
SEQ = {name: show_seq(name) for name in C}
# a recorded sequence that violates the schedule (implementation error) is detected
bad = list(SEQ["normal"]); bad[3] = (bad[3][0] + 3, bad[3][1])
print("  schedule check on a corrupted record (4th check moved by 3 steps): %s" % (validate(bad),))
cut = SEQ["never_080"][:-5]
print("  schedule check on a record cut before step 240 without a_q >= 0.80: %s" % (validate(cut),))
print()


def scenario(title, lsel, main_spec):
    main = {(m, s): SEQ[main_spec.get((m, s), "normal")] for m in ("F", "A", "L") for s in SEEDS}
    lsel_seq = {lr: SEQ[c] for lr, c in lsel.items()}
    out = decide(lsel_seq, main)
    # metamorphic check: attach random damage values to every check and decide again
    rnd = random.Random(title)
    main_d = {k: [(q, a, {"D1-diff": rnd.gauss(0, 1), "D2": rnd.random()}) for q, a in v] for k, v in main.items()}
    lsel_d = {k: [(q, a, {"D1-diff": rnd.gauss(0, 1), "D2": rnd.random()}) for q, a in v] for k, v in lsel_seq.items()}
    out2 = decide(lsel_d, main_d)
    same = repr(out) == repr(out2)
    print("--- scenario: %s" % title)
    print("  input: L selection %s; main %s" % (lsel, {"%s-%d" % k: v for k, v in main_spec.items()} or "all 'normal'"))
    print("  L selection: %s; R = %s; choice %s" % ({k: fmtst(v) for k, v in out["l_selection"]["status"].items()}, out["l_selection"]["R"], out["l_selection"]["choice"]))
    print("  segments: %s" % out["segments_run"])
    for m in ("F", "A", "L"):
        for s in SEEDS:
            if (m, s) in out["not_run"]:
                print("  %s-%d: NOT_RUN [%s]" % (m, s, out["not_run"][(m, s)]))
            elif (m, s, T80) in out["seed"]:
                print("  %s-%d: 0.70 %s | 0.80 %s" % (m, s, fmtst(out["seed"][(m, s, T70)]), fmtst(out["seed"][(m, s, T80)])))
            else:
                print("  %s-%d: not run (segment skipped)" % (m, s))
    for m in ("F", "A", "L"):
        print("  method state %s: 0.70 %s | 0.80 %s" % (m, *(out["method"][(m, t)] for t in TS)))
    print("  stop code: %s; TEST list: %s" % (out["stop_code"], ["%s-%d@%d" % x for x in out["test_list"]]))
    print("  main family before TEST: %s; final status: %s" % (out["family"], out["final"]))
    print("  termination check: %s" % out["termination_check"])
    print("  decisions identical with random damage values attached to every check: %s" % same)
    print()
    return out


print("=== B2b. scenarios ===")
outs = {}
outs["S0"] = scenario("S0 baseline: every run REACHED at 0.70 and 0.80; both L candidates REACHED", {"1e-4": "normal", "3e-4": "normal_fast"}, {})
outs["S1"] = scenario("S1 coarse check passes 0.70 with overshoot (F-101: 0.45 -> 0.78 at step 105), later 0.80 REACHED",
                      {"1e-4": "normal", "3e-4": "normal"}, {("F", 101): "coarse_over_070"})
outs["S1b"] = scenario("S1b coarse check jumps from < 0.50 to 0.82 (A-202): 0.70 OVERSHOOT, 0.80 REACHED, stop = q0",
                       {"1e-4": "normal", "3e-4": "normal"}, {("A", 202): "coarse_jump_082"})
outs["S1c"] = scenario("S1c coarse check jumps from < 0.50 to 0.86 (A-101): 0.80 OVERSHOOT -> A ends early",
                       {"1e-4": "normal", "3e-4": "normal"}, {("A", 101): "coarse_jump_086"})
outs["S2"] = scenario("S2 OVERSHOOT at a fine check (A-202: 0.79 -> 0.86 in 3 steps)",
                      {"1e-4": "normal", "3e-4": "normal"}, {("A", 202): "fine_over_080"})
outs["S3"] = scenario("S3 NEVER (A-101 stays below 0.80 to step 240)",
                      {"1e-4": "normal", "3e-4": "normal"}, {("A", 101): "never_080"})
outs["S4"] = scenario("S4 F seed 202 NEVER at 0.80 -> F ends early (F-303 NOT_RUN) -> ST21",
                      {"1e-4": "normal", "3e-4": "normal"}, {("F", 202): "never_080"})
outs["S5"] = scenario("S5 A and L both not comparable (A-202 fine OVERSHOOT, L-101 NEVER) -> ST22",
                      {"1e-4": "normal", "3e-4": "normal"}, {("A", 202): "fine_over_080", ("L", 101): "never_050"})
outs["S5b"] = scenario("S5b A not comparable and L EXCLUDED (both candidates NOT_REACHED) -> ST22 after segment 5",
                       {"1e-4": "never_050", "3e-4": "coarse_jump_086"}, {("A", 303): "never_080"})
outs["S6"] = scenario("S6 L EXCLUDED (1e-4 NEVER, 3e-4 OVERSHOOT), A comparable -> no stop",
                      {"1e-4": "never_080", "3e-4": "fine_over_080"}, {})
outs["S6b"] = scenario("S6b L selection: only 1e-4 REACHED (3e-4 OVERSHOOT) -> 1e-4", {"1e-4": "normal", "3e-4": "coarse_jump_086"}, {})
outs["S7"] = scenario("S7 seed 303 triggers (A-303 fine OVERSHOOT at 0.80) while A-101, A-202 (and A-303) are REACHED at 0.70",
                      {"1e-4": "normal", "3e-4": "normal"}, {("A", 303): "fine_over_080"})
outs["S7b"] = scenario("S7b seed 303 of F triggers (F-303 NEVER at 0.80, REACHED at 0.70) -> ST21 with no NOT_RUN by c",
                       {"1e-4": "normal", "3e-4": "normal"}, {("F", 303): "never_080"})
outs["S8"] = scenario("S8 a_q falls back below 0.50 after the switch (F-101): fine checks continue",
                      {"1e-4": "normal", "3e-4": "normal"}, {("F", 101): "fall_below_050"})

# =============================================================================================
print("=== B2c. exhaustive enumeration of outcomes (per method: RRR, X, RX, RRX with X in {OVERSHOOT, NEVER}; L selection 3 x 3) ===")
OUT = {"R": "normal", "O": "fine_over_080", "N": "never_080"}
per_method = [("R", "R", "R")] + [(x,) for x in "ON"] + [("R", x) for x in "ON"] + [("R", "R", x) for x in "ON"]
lsel_opts = {"R": "normal", "O": "coarse_jump_086", "N": "never_050"}
count, viol, amb, undefined = 0, [], 0, 0
classes = {}
for fo, ao, lo, l1, l3 in itertools.product(per_method, per_method, per_method, "RON", "RON"):
    spec = {}
    for m, o in (("F", fo), ("A", ao), ("L", lo)):
        for s, x in zip(SEEDS, o):
            spec[(m, s)] = OUT[x]
    main = {(m, s): SEQ[spec.get((m, s), "normal")] for m in ("F", "A", "L") for s in SEEDS}
    out = decide({"1e-4": SEQ[lsel_opts[l1]], "3e-4": SEQ[lsel_opts[l3]]}, main)
    count += 1
    Fc = out["method"][("F", T80)] == "COMPARABLE"
    Ac = out["method"][("A", T80)] == "COMPARABLE"
    Lc = out["method"][("L", T80)] == "COMPARABLE"
    excl = out["l_selection"]["choice"] == "EXCLUDED"
    inv = [
        ("ST21 iff F not comparable at 0.80", (out["stop_code"] == "ST21") == (not Fc)),
        ("ST22 iff F comparable and A, L both not comparable", (out["stop_code"] == "ST22") == (Fc and out["method"][("A", T80)] != "COMPARABLE" and out["method"][("L", T80)] != "COMPARABLE")),
        ("final NOT_REACHED iff a stop code", out["final"].startswith("NOT_REACHED") == (out["stop_code"] is not None)),
        ("TEST list empty iff a stop code", (not out["test_list"]) == (out["stop_code"] is not None)),
        ("L EXCLUDED never stops by itself", not (excl and Fc and Ac and out["stop_code"] is not None)),
        ("comparable at 0.70 implies comparable at 0.80", all(not (out["method"][(m, T70)] == "COMPARABLE" and out["method"][(m, T80)] != "COMPARABLE") for m in "FAL")),
        ("no run after its method ended early; the seeds before ran",
         all(((m, s) in out["not_run"]) == (out["early"].get(m) is not None and s > out["early"][m][1]) for m in "FA" for s in SEEDS if m in out["early"])),
        ("trigger seed status is NOT_REACHED at 0.80, earlier seeds REACHED",
         all(out["seed"][(m, out["early"][m][1], T80)][0] == "NOT_REACHED" and all(out["seed"][(m, s, T80)][0] == "REACHED" for s in SEEDS if s < out["early"][m][1]) for m in out["early"] if out["early"][m] is not None)),
        ("method early end -> NOT_REACHED at both t", all(out["method"][(m, t)].startswith("NOT_REACHED") for m in out["early"] if out["early"][m] is not None for t in TS)),
    ]
    for lab, ok in inv:
        if not ok:
            viol.append((lab, fo, ao, lo, l1, l3))
    if "finding G2" in out["termination_check"]:
        amb += 1
    if any("finding G1" in v for v in out["method"].values()):
        undefined += 1
    key = (out["stop_code"], out["termination_check"].split(" (")[0].split(":")[0])
    classes[key] = classes.get(key, 0) + 1
print("  combinations %d; invariant violations %d; termination-check cases touching finding G2 %d; (method, t) label resting only on 6.4 item 5 'otherwise' (finding G1) %d" % (count, len(viol), amb, undefined))
for k, v in sorted(classes.items(), key=lambda kv: str(kv[0])):
    print("    stop code %-5s termination check %-16s : %d" % (k[0], k[1], v))
for v in viol[:10]:
    print("  VIOLATION", v)
print()

# =============================================================================================
print("=== B3. damage values in the decisions ===")
import inspect  # noqa: E402
src = inspect.getsource(decide) + inspect.getsource(seed_status) + inspect.getsource(validate)
words = ["D1", "D2", "damage", "dnll", "nll", "Spill", "FPR", "Acc_CB", "margin"]
print("  identifiers of damage quantities in the decision functions: %s" % [w for w in words if w in src])
print("  metamorphic check: every scenario decided identically with random damage values attached: %s"
      % "see 'decisions identical ...' lines above (all True expected)")
print("  protocol text: ST21/ST22/10c 'only a_q (DEV), program, no damage' present: %s"
      % ("判定只用学习量检查的 a_q(DEV),由程序执行,不看任何损伤数值" in proto))
print()

# =============================================================================================
print("=== B4. places where the protocol text does not decide uniquely or conflicts (auditor's reading) ===")
st21_row = [l for l in proto.split("\n") if l.startswith("| ST21 |")][0]
sfr = [l for l in proto.split("\n") if l.startswith("2. 每个 (方法, 种子, t):")][0]
def96 = [l for l in proto.split("\n") if "**NOT_REACHED**:某方法在某比较点上至少一个种子" in l][0]
early14 = [l for l in proto.split("\n") if l.startswith("- **提前结束**")][0]
term14 = [l for l in proto.split("\n") if l.startswith("- **终止前核对**")][0]
item4 = [l for l in proto.split("\n") if l.startswith("4. TEST 要评测的 checkpoint 清单")][0]
item6 = [l for l in proto.split("\n") if l.startswith("6. ST21 或 ST22")][0]
print("  G1 ST21: A and L are not run. Seed level: section 14 (iii) lists 'not-run main seeds' as NOT_RUN (%s);"
      % ("未运行的主实验种子逐条列为 `NOT_RUN`" in early14))
print("     but 6.8 item 2 defines the NOT_RUN status only for section 10 c (%s), and the (method, t) state of A and L"
      % ("状态 NOT_RUN(第 10 节“分段执行与提前停止”第 c 款)" in sfr))
print("     (6.8 item 3) is decided only by the general 'otherwise' of 6.4 item 5 (%s): seeds not REACHED -> NOT_REACHED;"
      % ("3 个种子在 t 都是 REACHED,方法 X 在 t 才可比较;否则 X 在 t 记为 NOT_REACHED" in proto))
print("     the enumerated term definition in 9.6 lists only seed NOT_REACHED, EXCLUDED or method early end (%s), not 'not run after ST21'."
      % ("或该方法为 EXCLUDED(第 6.9 节),或该方法在主实验中方法内提前结束" in def96))
print("     The stop, the final status (ST21 row: %s), the empty TEST list and the (method, t) label are decided; the two lists are incomplete."
      % ("最终状态 `NOT_REACHED`(由本行规定)" in st21_row))
sec10g = [l for l in proto.split("\n") if l.startswith("g. ST21、ST22 与方法内提前结束之后的终止前核对")][0]
print("  G2 a seed 303 triggers 10 c with no seed left (scenarios S7, S7b): A is NOT_REACHED at 0.80 and 0.70 (6.4 item 5, 10 c) - decided.")
print("     Termination-check class: section 10 g (%s) and the section-13 closing paragraph route every method early end to"
      % ("按第 14 节的 PASS_EARLY_STOP 处理" in sec10g))
print("     PASS_EARLY_STOP handling, and TARGET_SPACE segments.termination_check says the same (%s); section 14 excludes PASS"
      % ("after ST21, ST22 or a method_early_end: PASS_EARLY_STOP handling" in ts["segments"]["termination_check"]))
print("     ('且没有方法内提前结束': %s) but words case (c) as 'a method early end occurred ..., 有种子记为 NOT_RUN' (%s);"
      % ("且没有方法内提前结束时结论为 PASS" in term14, "(c)主实验中发生方法内提前结束(第 10 节“分段执行与提前停止”第 c 款;修订 1 第 11g 项),有种子记为 NOT_RUN" in early14))
print("     read literally as a condition, S7 (no seed NOT_RUN, no stop code) would be neither PASS nor PASS_EARLY_STOP and ST17 would")
print("     forbid terminating the machine. Read with 10 g / ST21-22 paragraph / TARGET_SPACE, it is PASS_EARLY_STOP. Wording tension only.")
print("  G3 the same paragraph still says 'not one of the above two cases' after case (c) was added (three cases): %s"
      % ("不属于以上两种情形" in early14 and "下一条的三种情形" in term14))
print("  G4 6.8 item 4 lists the checkpoints of every comparable (method, t); item 6 says the list is empty under ST21/ST22;")
print("     under ST22 F is comparable, so item 6 must be read as overriding item 4 ('此时 TEST 清单为空': %s)." % ("此时 TEST 清单为空" in item6))
print("  G5 a run that ends before step 240 without a_q >= 0.80 (crash, ST6, ST7) is not NEVER; item 11 does not cover it (other stop codes).")
print("  G6 any single check that first crosses both 0.70 and 0.80 has a_q - 0.70 >= 0.10 > 0.05, so 0.70 is always OVERSHOOT then")
print("     (scenario S1b); consistent with 6.4, noted because 6.3 describes one checkpoint serving several t.")
FINDINGS += ["G1 MINOR (9.6 term definition and 6.8 item 2 NOT_RUN reason do not list the ST21 case; label decided by 6.4 item 5)", "G2 MINOR (section 14 (c) wording 'with seeds NOT_RUN' vs 10 g)",
             "G3 MINOR (stale 'two cases')", "G4 note (6.8 item 4 vs item 6 under ST22, resolved by '此时')"]
print()
print("violations of the invariants: %d" % len(viol))
print("findings (ambiguities, not numeric mismatches): %s" % FINDINGS)
print("RESULT: %s" % ("every item-11 stop condition decided from (q, a_q) alone; no damage value used" if not viol else "INVARIANT VIOLATION"))
