#!/usr/bin/env python3
"""data-auditor, E1-V1B revision 2, round 1, part B (revision-2 item 1, the 0.70 rule after a method early end,
and item 4 wording, checked with the decision program the data-auditor wrote for revision 1).

Base: metrix/e1-v1b/audit/da_rev1_r1_b_stoprules.py (written by the data-auditor; copied here, not imported).
  decide_rev1()  = the revision-1 decision function, copied verbatim (reference for the comparison only);
  decide_rev2()  = the same program rewritten to the corrected text of the audited tree 93958045:
                   protocol 6.4 item 5, section 10 'segments and early stop' c, 9.6 NOT_REACHED, 6.8 item 2,
                   section 14 case (c) and the last sentence, ST21, ST22, TARGET_SPACE iso.method_rule,
                   segments.method_early_end, segments.ST21.
Input: per run only the sequence (q, a_q) of exact fractions; nothing else is read by the decisions.
Output: per (method, seed, t) status, per (method, t) comparability, NOT_RUN, ST21/ST22, DEV comparisons,
TEST list, final status, termination-check class (with the Owner TEST decision and a crash as extra inputs);
all revision-1 scenarios, new 'last seed 303 triggers' variants, the revision-1 enumeration and an extended one.

Written by the data-auditor; no Executor code is imported, called or copied. Standard library only.
"""
import collections
import datetime
import inspect
import itertools
import json
import platform
import random
import re
import socket
import subprocess
from fractions import Fraction as Fr

ROOT = "/home/user/OpenMythos"
TREE = "939580450907214d3410f4102ea0b4aedae53ab2"
BASE = "c7ef183d459115f63b9abfd068cd7cb4e3d5ef33"
SWITCH, T70, T80, TAU = Fr("0.50"), Fr("0.70"), Fr("0.80"), Fr("0.05")
TS = (T70, T80)
COARSE, FINE, SMAX = 15, 3, 240
SEEDS = (101, 202, 303)
FINDINGS, PROBLEMS = [], []


def git_blob(path, rev=TREE):
    return subprocess.run(["git", "-C", ROOT, "cat-file", "-p", rev + ":" + path],
                          check=True, capture_output=True).stdout.decode("utf-8")


def norm(s):
    """full-width punctuation -> half-width (the instruction is written with full-width marks, the protocol with half-width)."""
    for a, b in (("，", ","), ("；", ";"), ("：", ":"), ("（", "("), ("）", ")"), ("「", "“"), ("」", "”")):
        s = s.replace(a, b)
    return s


print("# data-auditor da_rev2_r1_b_stoprules.py; host %s; %s; Python %s" % (
    socket.gethostname(), datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    platform.python_version()))
print("# environment: Claude Code cloud container (CPU only, no GPU); audited tree %s; base %s" % (TREE, BASE))
print()
proto = git_blob("metrix/e1-v1b/METRIX_E1V1B_PROTOCOL.md")
proto_base = git_blob("metrix/e1-v1b/METRIX_E1V1B_PROTOCOL.md", BASE)
ts = json.loads(git_blob("metrix/e1-v1b/TARGET_SPACE.json"))
ts_base = json.loads(git_blob("metrix/e1-v1b/TARGET_SPACE.json", BASE))
order = git_blob("metrix/e1-v1b/tasks/E1V1B_REVISION_2_AND_FREEZE_OWNER_MESSAGE.md")
lines = proto.split("\n")
S17 = proto.index("## 17. ")
body = proto[:S17]


def line_starting(prefix):
    x = [l for l in lines if l.startswith(prefix)]
    assert len(x) == 1, (prefix, len(x))
    return x[0]


# =============================================================================================
print("=== B0. the corrected text in the audited tree (items 1 and 4) ===")
item1 = norm(order.split("\n1. 第 11c 项的更正")[1].split("\n2. GPU 上限")[0])
core = item1[item1.index("方法内提前结束之后"):].strip()
core = core[:core.index("不可比较。") + len("不可比较")]
print("  instruction item 1, the replacement text (normalized punctuation):\n    %s" % core)
p645 = line_starting("5. **方法层面**")
p10c = line_starting("c. 方法内提前结束")
p96 = [l for l in lines if l.startswith("- v1 原句:「本协议新增三个词:」")][0]
p682 = line_starting("2. 每个 (方法, 种子, t)")
p14c = line_starting("- **提前结束**")
p14t = line_starting("- **终止前核对**")
st21 = line_starting("| ST21 |")
st22 = line_starting("| ST22 |")
core_6_4 = core.replace("按第 6.4 节第 5 条判定", "按第 6.4 节第 5 条(本条)判定")
rows = [
    ("6.4 item 5 contains the item-1 text (with '(本条)')", core_6_4 in norm(p645)),
    ("10 c contains the item-1 text", core in norm(p10c)),
    ("6.4 item 5: 0.80 still NOT_REACHED after the early end", "该方法尚未运行的种子记为 NOT_RUN,该方法在 t = 0.80 记为 NOT_REACHED(修订 1 第 11c 项)" in p645),
    ("6.4 item 5: old '在 t = 0.80 与 t = 0.70 都记为 NOT_REACHED' gone", "t = 0.80 与 t = 0.70 都记为 NOT_REACHED" not in proto),
    ("10 c: old '该方法在 t = 0.70 也记为 NOT_REACHED' gone outside section 17", "该方法在 t = 0.70 也记为 NOT_REACHED" not in body),
    ("9.6 NOT_REACHED: seed NOT_REACHED or NOT_RUN; NOT_RUN counts as not REACHED at every t",
     "至少一个种子为 NOT_REACHED(第 6.4 节第 2、3 条,原因 NEVER 或 OVERSHOOT)或 NOT_RUN(记为 NOT_RUN 的种子在每个比较点都算作不是 REACHED" in p96),
    ("9.6 NOT_REACHED: old 'or the method ended early' reason gone", "或该方法在主实验中方法内提前结束(第 6.4 节第 5 条" not in p96),
    ("9.6: 0.70 after early end decided by 6.4 item 5 (303 trigger + all REACHED -> comparable)",
     "方法内提前结束之后,该方法在 t = 0.70 是否可比较按第 6.4 节第 5 条判定(触发的是最后一个种子 303 且三个种子在 0.70 都是 REACHED 时可比较)" in p96),
    ("9.6 / 6.8 item 2: ST21 -> A, L seeds NOT_RUN (L EXCLUDED: only A)",
     "以及 ST21 时未运行的 A、L 各种子(L 为 EXCLUDED 时只有 A 的)" in p96 and
     "ST21(第 13 节)时未运行的 A、L 各种子(L 为 EXCLUDED 时只有 A 的三个种子,L 的种子仍按第 6.9 节记为 NOT_REACHED,原因 EXCLUDED)" in p682),
    ("6.8 item 2: NOT_RUN reason records stop code ST21", "ST21 时另记停止码 ST21" in p682),
    ("14 case (c): '有种子为 NOT_REACHED 或 NOT_RUN'", "(c)主实验中发生方法内提前结束(第 10 节“分段执行与提前停止”第 c 款;修订 1 第 11g 项),有种子为 NOT_REACHED 或 NOT_RUN(修订 2 第 4b 项)" in p14c),
    ("14: old '有种子记为 NOT_RUN' gone", "有种子记为 NOT_RUN" not in body),
    ("14 last sentence: '以上三种情形'", "不属于以上三种情形(修订 2 第 4a 项),结论为 FAIL" in p14c),
    ("'以上两种情形' gone outside section 17", "以上两种情形" not in body),
    ("14 termination check: PASS only with steps 1-12 and no method early end; three cases -> PASS_EARLY_STOP",
     "第 1–12 步全部执行、且没有方法内提前结束时结论为 PASS;下一条的三种情形下结论可为 PASS_EARLY_STOP" in p14t),
    ("ST21 row unchanged from c7ef183", st21 in proto_base.split("\n")),
    ("ST22 row unchanged from c7ef183", st22 in proto_base.split("\n")),
    ("10 d, e, f, g unchanged from c7ef183", all(line_starting(x) in proto_base.split("\n") for x in ("d. 段 4 结束时", "e. 段 5、段 6 结束后", "f. L 为 EXCLUDED 不触发停止", "g. ST21、ST22 与方法内提前结束之后"))),
    ("10 a: segment T before the formal run; segments 1-7 formal", "段 T(GPU 试跑,第 T 步;在正式运行之前,不属于正式运行)" in proto and "段 1 至段 7 属于正式运行(修订 2 第 4d 项)" in proto),
    ("10 a: seeds 101, 202, 303 in every method (item 3, text unchanged)", "每种方法内按种子 101、202、303 的顺序" in proto and "每种方法内按种子 101、202、303 的顺序" in proto_base),
]
ir = ts["iso"]["method_rule"]
me = ts["segments"]["method_early_end"]
jrows = [
    ("TARGET_SPACE iso.method_rule: 0.80 NOT_REACHED; 0.70 by this rule; NOT_RUN not REACHED; 303 + all REACHED -> comparable; any NOT_RUN -> not",
     "the method is NOT_REACHED at 0.80; after the early end its status at 0.70 is still decided by this rule, a seed NOT_RUN counting as not REACHED at every t: comparable at 0.70 if the last seed (303) triggered the early end and all three seeds are REACHED at 0.70, not comparable if any seed is NOT_RUN" in ir),
    ("TARGET_SPACE iso.method_rule: old 'NOT_REACHED at 0.80 and 0.70' gone", "NOT_REACHED at 0.80 and 0.70" not in ir),
    ("TARGET_SPACE segments.method_early_end: same rule", "After the early end the method's status at t = 0.70 is still decided by protocol 6.4 rule 5, a seed NOT_RUN counting as not REACHED at every t: if the last seed (303) triggered the early end and all three seeds are REACHED at 0.70, the method is comparable at 0.70; if any seed is NOT_RUN, it is not comparable at 0.70" in me),
    ("TARGET_SPACE segments.method_early_end: old 'also NOT_REACHED at t = 0.70' gone", "also NOT_REACHED at t = 0.70" not in me),
    ("TARGET_SPACE segments.ST21: A seeds, and L unless EXCLUDED, NOT_RUN", "the seeds of A, and of L unless L is EXCLUDED, are NOT_RUN" in ts["segments"]["ST21"]),
    ("TARGET_SPACE segments.ST22 unchanged", ts["segments"]["ST22"] == ts_base["segments"]["ST22"]),
    ("TARGET_SPACE whole file: no 'also NOT_REACHED at t = 0.70' / '0.80 and 0.70'", ("also NOT_REACHED at t = 0.70" not in json.dumps(ts)) and ("NOT_REACHED at 0.80 and 0.70" not in json.dumps(ts))),
]
for lab, ok in rows + jrows:
    print("  %-118s %s" % (lab, ok))
    if not ok:
        PROBLEMS.append("B0 " + lab)
print()


# =============================================================================================
# shared functions (copied from da_rev1_r1_b_stoprules.py, the data-auditor's own revision-1 program; unchanged)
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


# ---------------------------------------------------------------------------------------------
# decide_rev1: copied verbatim from da_rev1_r1_b_stoprules.py (function 'decide'); reference only
def decide_rev1(l_sel, main):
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


# ---------------------------------------------------------------------------------------------
# decide_rev2: the revision-1 program rewritten to the corrected text of tree 93958045
def decide_rev2(l_sel, main):
    """Same inputs as decide_rev1. Changes (each tied to the audited text):
    - 6.4 item 5 / 10 c (revision 2 item 1): after a method early end the method state at every t is decided by the
      general rule '3 seeds REACHED at t -> comparable'; a seed NOT_RUN counts as not REACHED at every t.
      (No special case for the early end: 0.80 is NOT_REACHED because the trigger seed is NOT_REACHED there.)
    - 6.8 item 2 / 9.6 / TARGET_SPACE segments.ST21 (item 4c): ST21 -> the A seeds and the L seeds are NOT_RUN,
      except that with L EXCLUDED the L seeds stay NOT_REACHED, reason EXCLUDED.
    - 6.4 item 5 / 6.9: L EXCLUDED -> each L seed NOT_REACHED (EXCLUDED) at every t.
    The termination-check class is computed separately (term_classes) because it also needs the Owner TEST decision."""
    out = {"runs": {}, "seed": {}, "method": {}, "not_run": {}, "stop_code": None, "segments_run": []}
    lst = {}
    for lr in ("1e-4", "3e-4"):
        out["runs"]["Lsel-" + lr] = validate(l_sel[lr])
        lst[lr] = seed_status(l_sel[lr], T80)
    R = [lr for lr in ("1e-4", "3e-4") if lst[lr][0] == "REACHED"]
    l_choice = "3e-4" if len(R) == 2 else (R[0] if R else "EXCLUDED")
    out["l_selection"] = {"status": lst, "R": R, "choice": l_choice}
    out["segments_run"].append("3")
    early = {}

    def set_not_run(m, s, why):
        out["not_run"][(m, s)] = why
        for t in TS:
            out["seed"][(m, s, t)] = ("NOT_RUN", why, None, None)

    def run_method(m):
        early[m] = None
        for s in SEEDS:
            if early[m] is not None:                                  # 10 c: remaining seeds not run
                set_not_run(m, s, "10 c: method early end, trigger %s-%d at 0.80 %s" % early[m])
                continue
            seq = main[(m, s)]
            out["runs"]["%s-%d" % (m, s)] = validate(seq)
            for t in TS:
                out["seed"][(m, s, t)] = seed_status(seq, t)
            st80 = out["seed"][(m, s, T80)]
            if st80[0] != "REACHED":
                early[m] = (m, s, st80[1])

    def mark_excluded():
        for s in SEEDS:
            for t in TS:
                out["seed"][("L", s, t)] = ("NOT_REACHED", "EXCLUDED", None, None)

    def comparable(m, t):                                             # 6.4 item 5 (and 9.6)
        return all(out["seed"][(m, s, t)][0] == "REACHED" for s in SEEDS)

    run_method("F"); out["segments_run"].append("4")
    if not comparable("F", T80):                                      # 10 d, ST21
        out["stop_code"] = "ST21"
        why = "ST21 (stop code ST21; F not comparable at 0.80; trigger %s-%d %s)" % early["F"]
        for s in SEEDS:
            set_not_run("A", s, why)
        if l_choice == "EXCLUDED":
            mark_excluded()
        else:
            for s in SEEDS:
                set_not_run("L", s, why)
    else:
        run_method("A"); out["segments_run"].append("5")
        if l_choice != "EXCLUDED":
            run_method("L"); out["segments_run"].append("6")
        else:
            mark_excluded(); out["segments_run"].append("6 skipped (L EXCLUDED)")
        if not comparable("A", T80) and not comparable("L", T80):     # 10 e, ST22
            out["stop_code"] = "ST22"
    out["segments_run"].append("7")
    for m in ("F", "A", "L"):
        for t in TS:
            if comparable(m, t):
                out["method"][(m, t)] = "COMPARABLE"
            else:
                why = ["%s-%d %s" % (m, s, out["seed"][(m, s, t)][0] if out["seed"][(m, s, t)][0] == "NOT_RUN"
                                      else out["seed"][(m, s, t)][1]) for s in SEEDS if out["seed"][(m, s, t)][0] != "REACHED"]
                out["method"][(m, t)] = "NOT_REACHED(%s)" % ", ".join(why)
    # DEV comparisons X-F at t (6.8 item 5, 9.3): both methods comparable at t
    out["dev_comparisons"] = ["%s-F@%s" % (x, t) for x in ("A", "L") for t in TS
                              if out["method"][(x, t)] == "COMPARABLE" and out["method"][("F", t)] == "COMPARABLE"]
    # TEST list (6.8 items 4, 6)
    tl = set()
    if out["stop_code"] is None:
        for m in ("F", "A", "L"):
            for t in TS:
                if out["method"][(m, t)] == "COMPARABLE":
                    for s in SEEDS:
                        tl.add((m, s, out["seed"][(m, s, t)][2]))
    out["test_list"] = sorted(tl)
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
    out["early"] = early
    return out


def term_classes(out, owner="approve", crash=False, reading="text"):
    """Section 14 of the audited tree. Returns (set of permitted conclusions, basis).
    reading 'text': case (c) = a method early end occurred AND some seed is NOT_REACHED or NOT_RUN (the two clauses of
    case (c) joined by a comma under the heading 'a method early end occurred'); 'alt': the second clause alone
    (not supported by the text; computed only to show what it would change)."""
    early_any = any(v is not None for v in out["early"].values())
    nr = any(v[0] in ("NOT_REACHED", "NOT_RUN") for v in out["seed"].values())
    case_a = out["stop_code"] is not None
    case_b = (not case_a) and owner == "deny"
    case_c = (early_any and nr) if reading == "text" else nr
    if crash:
        # last sentence: an end without a stop code (crash, ...) is not one of the three cases -> FAIL; also (iii)
        # lists NOT_PRODUCED reasons only for (a) and (b), so PASS_EARLY_STOP cannot be reached after a crash
        return {"FAIL"}, "crash (case (c) condition also true: %s)" % case_c
    cls = set()
    steps_1_12 = (not case_a) and owner == "approve"
    if steps_1_12 and not early_any:
        cls.add("PASS")
    if case_a or case_b or case_c:
        cls.add("PASS_EARLY_STOP")
    if not cls:
        cls.add("FAIL")
    basis = ",".join(k for k, v in (("a", case_a), ("b", case_b), ("c", case_c)) if v) or ("steps 1-12, no early end" if "PASS" in cls else "none")
    return cls, basis


def term_classes_rev1_literal(out1, owner="approve"):
    """Section 14 of c7ef183 read literally: case (c) needs seeds recorded as NOT_RUN by 10 c."""
    early_any = any(v is not None for v in out1["early"].values())
    nrun_c = any(v.startswith("method early end") for v in out1["not_run"].values())
    case_a = out1["stop_code"] is not None
    case_b = (not case_a) and owner == "deny"
    case_c = early_any and nrun_c
    cls = set()
    if (not case_a) and owner == "approve" and not early_any:
        cls.add("PASS")
    if case_a or case_b or case_c:
        cls.add("PASS_EARLY_STOP")
    return cls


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


C = {   # the revision-1 curves (same points)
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
C["never_070"] = curve([(0, "0.23"), (90, "0.45"), (105, "0.55"), (240, "0.68")])      # new: NEVER at 0.70 and 0.80, fine checks
C["fine_over_070"] = curve([(0, "0.23"), (90, "0.45"), (105, "0.55"), (150, "0.69"), (153, "0.76"), (240, "0.90")])  # new: 0.70 OVERSHOOT at a fine check, 0.80 REACHED


def fmtst(s):
    if s[0] == "NOT_RUN":
        return "NOT_RUN"
    if s[2] is None:
        return "%s(%s)" % (s[0], s[1])
    return "%s%s s_t=%d a=%s=%.4f" % (s[0], "" if s[1] is None else "(%s)" % s[1], s[2], s[3], float(s[3]))


print("=== B1. the curves and their recorded sequences (two-stage schedule; revision-1 curves plus two new ones) ===")
SEQ = {}
for name in C:
    seq = run_schedule(C[name])
    SEQ[name] = seq
    ok, q0, stop, msg = validate(seq)
    print("  curve %-16s checks %2d, q0 %s, stop %s, schedule %s; 0.70 -> %s; 0.80 -> %s"
          % (name, len(seq), q0, stop, msg, fmtst(seed_status(seq, T70)), fmtst(seed_status(seq, T80))))
print()


def method_word(s):
    return "COMPARABLE" if s == "COMPARABLE" else "NOT_REACHED"


def compare_outs(o1, o2):
    """field-by-field differences between the revision-1 and revision-2 decisions (normalized)."""
    d = []
    for k, v in o2["seed"].items():
        if v[0] != "NOT_RUN" and v[1] != "EXCLUDED":
            if o1["seed"].get(k) != v:
                d.append(("seed status of a run that ran", k, o1["seed"].get(k), v))
    for k in o2["method"]:
        a, b = method_word(o1["method"][k]), method_word(o2["method"][k])
        if a != b:
            d.append(("method state", k, a, b))
    if set(o1["not_run"]) != set(o2["not_run"]):
        d.append(("NOT_RUN set", None, sorted(set(o1["not_run"]) - set(o2["not_run"])), sorted(set(o2["not_run"]) - set(o1["not_run"]))))
    for f in ("stop_code", "segments_run", "family", "final"):
        if o1[f] != o2[f]:
            d.append((f, None, o1[f], o2[f]))
    if o1["test_list"] != o2["test_list"]:
        d.append(("TEST list", None, sorted(set(o1["test_list"]) - set(o2["test_list"])), sorted(set(o2["test_list"]) - set(o1["test_list"]))))
    c1 = o1["termination_check"].split(" ")[0]
    c2 = term_classes(o2)[0]
    if {c1} != c2 and not (c1 == "PASS" and c2 == {"PASS"}):
        d.append(("termination class", None, c1, c2))
    return d


def classify_diffs(o1, o2, diffs):
    """Is every difference one of the expected kinds?
    K1 0.70 state of a method whose early end was triggered by seed 303 with all three seeds REACHED at 0.70;
    K2 TEST list additions = exactly the 0.70 checkpoints of the K1 methods when no stop code;
    K3 NOT_RUN set: L seeds not NOT_RUN under ST21 when L is EXCLUDED (item 4c);
    anything else -> UNEXPECTED."""
    k1 = [m for m in ("F", "A", "L") if o2["early"].get(m) is not None and o2["early"][m][1] == 303
          and all(o2["seed"][(m, s, T70)][0] == "REACHED" for s in SEEDS)]
    kinds = []
    for kind, key, a, b in diffs:
        if kind == "method state" and key[1] == T70 and key[0] in k1 and (a, b) == ("NOT_REACHED", "COMPARABLE"):
            kinds.append("K1")
        elif kind == "TEST list" and not a and o2["stop_code"] is None and \
                set(b) == {(m, s, o2["seed"][(m, s, T70)][2]) for m in k1 for s in SEEDS} - set(o1["test_list"]):
            kinds.append("K2")
        elif kind == "NOT_RUN set" and o2["stop_code"] == "ST21" and o2["l_selection"]["choice"] == "EXCLUDED" \
                and set(a) == {("L", s) for s in SEEDS} and not b:
            kinds.append("K3")
        else:
            kinds.append("UNEXPECTED")
    return kinds, k1


def scenario(title, lsel, main_spec, owners=("approve", "deny")):
    main = {(m, s): SEQ[main_spec.get((m, s), "normal")] for m in ("F", "A", "L") for s in SEEDS}
    lsel_seq = {lr: SEQ[c] for lr, c in lsel.items()}
    o1 = decide_rev1(lsel_seq, main)
    o2 = decide_rev2(lsel_seq, main)
    rnd = random.Random(title)
    main_d = {k: [(q, a, {"D1-diff": rnd.gauss(0, 1), "D2": rnd.random()}) for q, a in v] for k, v in main.items()}
    lsel_d = {k: [(q, a, {"D1-diff": rnd.gauss(0, 1), "D2": rnd.random()}) for q, a in v] for k, v in lsel_seq.items()}
    same = repr(o2) == repr(decide_rev2(lsel_d, main_d))
    print("--- scenario: %s" % title)
    print("  input: L selection %s; main %s" % (lsel, {"%s-%d" % k: v for k, v in main_spec.items()} or "all 'normal'"))
    print("  L selection: choice %s; segments: %s" % (o2["l_selection"]["choice"], o2["segments_run"]))
    for m in ("F", "A", "L"):
        print("  %s: %s" % (m, " | ".join("%d: 0.70 %s, 0.80 %s" % (s, fmtst(o2["seed"][(m, s, T70)]), fmtst(o2["seed"][(m, s, T80)]))
                                          for s in SEEDS)))
    for (m, s), why in sorted(o2["not_run"].items()):
        print("  NOT_RUN %s-%d [%s]" % (m, s, why))
    for m in ("F", "A", "L"):
        print("  method state %s: 0.70 %s | 0.80 %s   (revision-1 program: 0.70 %s | 0.80 %s)" % (
            m, o2["method"][(m, T70)], o2["method"][(m, T80)], method_word(o1["method"][(m, T70)]), method_word(o1["method"][(m, T80)])))
    print("  stop code %s; DEV comparisons (6.8 item 5): %s" % (o2["stop_code"], o2["dev_comparisons"] or "none"))
    print("  TEST list: %s" % (["%s-%d@%d" % x for x in o2["test_list"]] or "empty"))
    print("  main family before TEST: %s; final status: %s" % (o2["family"], o2["final"]))
    for ow in owners:
        if o2["stop_code"] and ow == "deny":
            continue
        cls, basis = term_classes(o2, owner=ow)
        print("  termination check (Owner %s TEST%s): %s [cases: %s]; unique: %s; revision-1 text read literally: %s" % (
            "approves" if ow == "approve" else "does not approve", "; not asked, stop code" if o2["stop_code"] else "",
            sorted(cls), basis, len(cls) == 1, sorted(term_classes_rev1_literal(o1, ow)) or "NONE (finding G2 of revision 1)"))
    cls_crash, basis_crash = term_classes(o2, crash=True)
    print("  termination check after a crash without stop code: %s [%s]" % (sorted(cls_crash), basis_crash))
    diffs = compare_outs(o1, o2)
    kinds, k1 = classify_diffs(o1, o2, diffs)
    print("  revision-1 program -> revision-2 program differences: %s" % (
        ["%s %s: %s -> %s [%s]" % (d[0], "" if d[1] is None else ("%s@%s" % (d[1][0], d[1][1]) if len(d[1]) == 2 else d[1]),
                                    d[2], d[3], k) for d, k in zip(diffs, kinds)] or "none"))
    print("  revision-1 program's termination-check line: %s" % o1["termination_check"])
    print("  decisions identical with random damage values attached to every check: %s" % same)
    if not same:
        PROBLEMS.append("damage values changed a decision: " + title)
    if "UNEXPECTED" in kinds:
        PROBLEMS.append("unexpected difference: " + title)
    print()
    return o1, o2


print("=== B2. scenarios (the 14 revision-1 scenarios, then new variants) ===")
N = {"1e-4": "normal", "3e-4": "normal"}
SC = collections.OrderedDict()
SC["S0"] = ("S0 baseline: every run REACHED at 0.70 and 0.80; both L candidates REACHED", {"1e-4": "normal", "3e-4": "normal_fast"}, {})
SC["S1"] = ("S1 coarse check passes 0.70 with overshoot (F-101: 0.45 -> 0.78 at step 105), later 0.80 REACHED", N, {("F", 101): "coarse_over_070"})
SC["S1b"] = ("S1b coarse check jumps from < 0.50 to 0.82 (A-202): 0.70 OVERSHOOT, 0.80 REACHED, stop = q0", N, {("A", 202): "coarse_jump_082"})
SC["S1c"] = ("S1c coarse check jumps from < 0.50 to 0.86 (A-101): 0.80 OVERSHOOT -> A ends early", N, {("A", 101): "coarse_jump_086"})
SC["S2"] = ("S2 OVERSHOOT at a fine check (A-202: 0.79 -> 0.86 in 3 steps)", N, {("A", 202): "fine_over_080"})
SC["S3"] = ("S3 NEVER (A-101 stays below 0.80 to step 240)", N, {("A", 101): "never_080"})
SC["S4"] = ("S4 F seed 202 NEVER at 0.80 -> F ends early (F-303 NOT_RUN) -> ST21", N, {("F", 202): "never_080"})
SC["S5"] = ("S5 A and L both not comparable (A-202 fine OVERSHOOT, L-101 NEVER) -> ST22", N, {("A", 202): "fine_over_080", ("L", 101): "never_050"})
SC["S5b"] = ("S5b A not comparable and L EXCLUDED (both candidates NOT_REACHED) -> ST22 after segment 5", {"1e-4": "never_050", "3e-4": "coarse_jump_086"}, {("A", 303): "never_080"})
SC["S6"] = ("S6 L EXCLUDED (1e-4 NEVER, 3e-4 OVERSHOOT), A comparable -> no stop", {"1e-4": "never_080", "3e-4": "fine_over_080"}, {})
SC["S6b"] = ("S6b L selection: only 1e-4 REACHED (3e-4 OVERSHOOT) -> 1e-4", {"1e-4": "normal", "3e-4": "coarse_jump_086"}, {})
SC["S7"] = ("S7 seed 303 triggers (A-303 fine OVERSHOOT at 0.80) while A-101, A-202 (and A-303) are REACHED at 0.70", N, {("A", 303): "fine_over_080"})
SC["S7b"] = ("S7b seed 303 of F triggers (F-303 NEVER at 0.80, REACHED at 0.70) -> ST21 with no NOT_RUN by c", N, {("F", 303): "never_080"})
SC["S8"] = ("S8 a_q falls back below 0.50 after the switch (F-101): fine checks continue", N, {("F", 101): "fall_below_050"})
# new variants: (i) last seed 303 triggers
SC["S7n"] = ("S7n (i) A-303 NEVER at 0.80 but REACHED at 0.70 (A-101, A-202 REACHED)", N, {("A", 303): "never_080"})
SC["S7o"] = ("S7o (i) A-303 OVERSHOOT at 0.70 and at 0.80 (coarse jump to 0.86)", N, {("A", 303): "coarse_jump_086"})
SC["S7z"] = ("S7z (i) A-303 NEVER at 0.70 and 0.80 (stays below 0.50)", N, {("A", 303): "never_050"})
SC["S7y"] = ("S7y (i) A-303 NEVER at 0.70 and 0.80 after fine checks (max 0.68)", N, {("A", 303): "never_070"})
SC["S7x"] = ("S7x (i) A-303 triggers (fine OVERSHOOT at 0.80); A-101 OVERSHOOT at 0.70 (REACHED at 0.80)", N, {("A", 303): "fine_over_080", ("A", 101): "coarse_over_070"})
SC["S7w"] = ("S7w (i) A-303 triggers (NEVER at 0.80); A-202 OVERSHOOT at 0.70 at a fine check", N, {("A", 303): "never_080", ("A", 202): "fine_over_070"})
SC["S7L"] = ("S7L (i) L-303 triggers (fine OVERSHOOT at 0.80), A comparable", N, {("L", 303): "fine_over_080"})
SC["S7AL"] = ("S7AL (i) A-303 and L-303 both trigger -> ST22 although A and L are comparable at 0.70", N, {("A", 303): "fine_over_080", ("L", 303): "never_080"})
SC["S7c"] = ("S7c (i) A-303 triggers and L EXCLUDED -> ST22; A comparable at 0.70", {"1e-4": "never_050", "3e-4": "coarse_jump_086"}, {("A", 303): "fine_over_080"})
SC["S7bo"] = ("S7bo (i) F-303 triggers with OVERSHOOT at 0.70 too -> ST21; F not comparable at 0.70", N, {("F", 303): "coarse_jump_086"})
SC["S7FA"] = ("S7FA (i) F-303 triggers (fine OVERSHOOT at 0.80, REACHED at 0.70) and L EXCLUDED -> ST21", {"1e-4": "never_050", "3e-4": "never_080"}, {("F", 303): "fine_over_080"})
# (ii) first or second seed triggers
SC["S2b"] = ("S2b (ii) A-101 triggers (fine OVERSHOOT at 0.80) although REACHED at 0.70 -> A-202, A-303 NOT_RUN", N, {("A", 101): "fine_over_080"})
SC["S2c"] = ("S2c (ii) A-202 triggers (NEVER at 0.80, REACHED at 0.70) -> A-303 NOT_RUN", N, {("A", 202): "never_080"})
SC["S2d"] = ("S2d (ii) L-101 triggers (NEVER at 0.80, REACHED at 0.70) -> L-202, L-303 NOT_RUN", N, {("L", 101): "never_080"})
SC["S4b"] = ("S4b (ii)+(iii) F-101 triggers (fine OVERSHOOT at 0.80, REACHED at 0.70) -> F-202, F-303 NOT_RUN -> ST21", N, {("F", 101): "fine_over_080"})
# (iii) ST21 with L EXCLUDED
SC["S4x"] = ("S4x (iii) F-202 NEVER -> ST21 with L EXCLUDED: A seeds NOT_RUN, L seeds stay EXCLUDED", {"1e-4": "never_050", "3e-4": "coarse_jump_086"}, {("F", 202): "never_080"})
OUTS = {}
for k, (title, lsel, spec) in SC.items():
    OUTS[k] = scenario(title, lsel, spec)


# =============================================================================================
def rev2_invariants(o, lsel_choice):
    m80 = {m: o["method"][(m, T80)] == "COMPARABLE" for m in "FAL"}
    early = o["early"]
    inv = [
        ("ST21 iff F not comparable at 0.80", (o["stop_code"] == "ST21") == (not m80["F"])),
        ("ST22 iff F comparable and A, L both not comparable at 0.80", (o["stop_code"] == "ST22") == (m80["F"] and not m80["A"] and not m80["L"])),
        ("final NOT_REACHED iff a stop code", o["final"].startswith("NOT_REACHED") == (o["stop_code"] is not None)),
        ("TEST list empty iff a stop code", (not o["test_list"]) == (o["stop_code"] is not None)),
        ("TEST list <= 18 checkpoints (ST11 constant)", len(o["test_list"]) <= 18),
        ("early-ended method NOT_REACHED at 0.80 (6.4 item 5)", all(not m80[m] for m in early if early[m] is not None)),
        ("any NOT_RUN seed -> method not comparable at 0.70 (and 0.80)",
         all(o["method"][(m, t)] != "COMPARABLE" for (m, s) in o["not_run"] for t in TS)),
        ("early end by 303 with all three REACHED at 0.70 -> comparable at 0.70",
         all(o["method"][(m, T70)] == "COMPARABLE" for m in early if early[m] is not None and early[m][1] == 303
             and all(o["seed"][(m, s, T70)][0] == "REACHED" for s in SEEDS))),
        ("early-ended method comparable at 0.70 -> trigger is 303 and all three REACHED at 0.70",
         all((early[m][1] == 303 and all(o["seed"][(m, s, T70)][0] == "REACHED" for s in SEEDS))
             for m in early if early[m] is not None and o["method"][(m, T70)] == "COMPARABLE")),
        ("comparable at 0.70 but not at 0.80 only for a method ended early by seed 303 (revision-1 invariant '0.70 comparable -> 0.80 comparable' now holds except there)",
         all(early.get(m) is not None and early[m][1] == 303 for m in "FAL" if o["method"][(m, T70)] == "COMPARABLE" and not m80[m])),
        ("trigger 101 or 202 -> not comparable at 0.70", all(o["method"][(m, T70)] != "COMPARABLE" for m in early if early[m] is not None and early[m][1] != 303)),
        ("ST21: A seeds NOT_RUN; L seeds NOT_RUN unless EXCLUDED, then NOT_REACHED(EXCLUDED)",
         o["stop_code"] != "ST21" or (all(("A", s) in o["not_run"] for s in SEEDS) and
                                      all((("L", s) in o["not_run"]) == (lsel_choice != "EXCLUDED") for s in SEEDS) and
                                      (lsel_choice != "EXCLUDED" or all(o["seed"][("L", s, t)] [:2] == ("NOT_REACHED", "EXCLUDED") for s in SEEDS for t in TS)))),
        ("L EXCLUDED -> L NOT_REACHED at every t, never NOT_RUN", lsel_choice != "EXCLUDED" or (all(o["method"][("L", t)] != "COMPARABLE" for t in TS) and not any(m == "L" for m, s in o["not_run"]))),
        ("no run after its method ended early; the seeds before ran",
         all(((m, s) in o["not_run"]) == (s > early[m][1]) for m in early if early[m] is not None for s in SEEDS)),
        ("NOT_RUN reason under ST21 records the stop code", all("ST21" in v for (m, s), v in o["not_run"].items() if m in "AL" and o["stop_code"] == "ST21")),
        ("TEST list = s_t checkpoints of every comparable (method, t), deduplicated (no stop code)",
         o["stop_code"] is not None or set(o["test_list"]) == {(m, s, o["seed"][(m, s, t)][2]) for m in "FAL" for t in TS if o["method"][(m, t)] == "COMPARABLE" for s in SEEDS}),
    ]
    return inv


def enumerate_space(name, per_method, lsel_opts, lsel_keys, OUTMAP, verbose_keys=()):
    count, viol = 0, collections.Counter()
    first_viol = {}
    diffkinds = collections.Counter()
    diff_examples = {}
    uniq = collections.Counter()
    nonuniq_alt = collections.Counter()
    alt_example = None
    rev1lit = collections.Counter()
    cls_count = collections.Counter()
    crash_c = collections.Counter()
    t70_after_303 = collections.Counter()
    for fo, ao, lo, lk in itertools.product(per_method, per_method, per_method, lsel_keys):
        spec = {}
        for m, o in (("F", fo), ("A", ao), ("L", lo)):
            for s, x in zip(SEEDS, o):
                spec[(m, s)] = OUTMAP[x]
        main = {(m, s): SEQ[spec.get((m, s), "normal")] for m in ("F", "A", "L") for s in SEEDS}
        ls = {"1e-4": SEQ[lsel_opts[lk[0]]], "3e-4": SEQ[lsel_opts[lk[1]]]}
        o1 = decide_rev1(ls, main)
        o2 = decide_rev2(ls, main)
        count += 1
        for lab, ok in rev2_invariants(o2, o2["l_selection"]["choice"]):
            if not ok:
                viol[lab] += 1
                first_viol.setdefault(lab, (fo, ao, lo, lk))
        diffs = compare_outs(o1, o2)
        kinds, k1 = classify_diffs(o1, o2, diffs)
        for d, k in zip(diffs, kinds):
            diffkinds[(k, d[0])] += 1
            diff_examples.setdefault((k, d[0]), (fo, ao, lo, lk))
        for m in k1:
            t70_after_303[(m, o2["stop_code"])] += 1
        for ow in (("approve", "deny") if o2["stop_code"] is None else ("approve",)):
            cls, basis = term_classes(o2, owner=ow)
            uniq[len(cls) == 1] += 1
            cls_count[(o2["stop_code"], ow if o2["stop_code"] is None else "-", tuple(sorted(cls)), basis)] += 1
            calt, _ = term_classes(o2, owner=ow, reading="alt")
            if len(calt) != 1:
                nonuniq_alt[tuple(sorted(calt))] += 1
                alt_example = alt_example or (fo, ao, lo, lk, ow)
            r1 = term_classes_rev1_literal(o1, ow)
            rev1lit[("unique" if len(r1) == 1 else "none" if not r1 else "several") + (" (same as rev2)" if r1 == cls else " (differs from rev2)")] += 1
        cc, cb = term_classes(o2, crash=True)
        crash_c[(tuple(sorted(cc)), cb)] += 1
    print("  combinations %d" % count)
    print("  revision-2 invariant violations: %d %s" % (sum(viol.values()), dict(viol) or ""))
    for lab, ex_ in first_viol.items():
        print("    first violation of '%s': F %s A %s L %s Lsel %s" % ((lab,) + ex_))
    print("  differences revision-1 program -> revision-2 program, by kind (K1 = 0.70 state of a method ended by seed 303 with all three REACHED at 0.70;")
    print("    K2 = TEST list gains exactly those 0.70 checkpoints, no stop code; K3 = L seeds not NOT_RUN under ST21 with L EXCLUDED; UNEXPECTED = anything else):")
    for (k, f), n in sorted(diffkinds.items()):
        print("    %-10s %-20s %6d   e.g. F %s A %s L %s Lsel %s" % ((k, f, n) + diff_examples[(k, f)]))
    print("  methods whose 0.70 state became COMPARABLE (K1), by (method, stop code): %s" % dict(sorted(t70_after_303.items(), key=str)))
    print("  termination check (audited text), per (stop code, Owner TEST decision, permitted conclusions, cases):")
    for k, n in sorted(cls_count.items(), key=str):
        print("    stop %-5s Owner %-8s -> %-22s cases %-26s : %d" % (k[0], k[1], list(k[2]), k[3], n))
    print("  termination check unique (exactly one of PASS / PASS_EARLY_STOP / FAIL): %d of %d; not unique: %d" % (uniq[True], uniq[True] + uniq[False], uniq[False]))
    print("  after a crash without stop code: %s" % dict(crash_c))
    print("  revision-1 text read literally (for comparison): %s" % dict(rev1lit))
    print("  alternative reading of case (c) (second clause alone, not supported by the text): non-unique %d %s; e.g. %s"
          % (sum(nonuniq_alt.values()), dict(nonuniq_alt), alt_example))
    if viol:
        PROBLEMS.append("%s: invariant violations %s" % (name, dict(viol)))
    if uniq[False]:
        PROBLEMS.append("%s: non-unique termination class %d" % (name, uniq[False]))
    if any(k == "UNEXPECTED" for (k, f) in diffkinds):
        PROBLEMS.append("%s: unexpected differences" % name)
    return diffkinds


print("=== B2x. the copies are verbatim (source of the revision-1 program read from the audited tree) ===")
r1src = git_blob("metrix/e1-v1b/audit/da_rev1_r1_b_stoprules.py")


def fn_src(text, name):
    i = text.index("def %s(" % name)
    j = len(text)
    for mk in ("\ndef ", "\n# ====", "\nC = {", "\nprint("):
        k = text.find(mk, i + 1)
        if k != -1:
            j = min(j, k)
    return text[i:j].rstrip()


for nm, mine in (("decide", "decide_rev1"), ("run_schedule", "run_schedule"), ("validate", "validate"), ("seed_status", "seed_status"),
                 ("grid", "grid"), ("curve", "curve")):
    a = fn_src(r1src, nm)
    b = inspect.getsource(globals()[mine]).rstrip().replace("def decide_rev1(", "def decide(")
    print("  %-13s copied verbatim from da_rev1_r1_b_stoprules.py: %s" % (nm, a == b))
    if a != b:
        PROBLEMS.append("copy of %s not verbatim" % nm)
print()

print("=== B3a. the revision-1 enumeration (per method: RRR, X, RX, RRX with X in {OVERSHOOT, NEVER} at 0.80, REACHED at 0.70; L selection 3 x 3) ===")
OUT1 = {"R": "normal", "O": "fine_over_080", "N": "never_080"}
pm1 = [("R", "R", "R")] + [(x,) for x in "ON"] + [("R", x) for x in "ON"] + [("R", "R", x) for x in "ON"]
lsel1 = {"R": "normal", "O": "coarse_jump_086", "N": "never_050"}
# first: the copied revision-1 function reproduces the revision-1 summary (faithful copy)
cl1, g1, g2, n1 = collections.Counter(), 0, 0, 0
for fo, ao, lo, l1, l3 in itertools.product(pm1, pm1, pm1, "RON", "RON"):
    spec = {}
    for m, o in (("F", fo), ("A", ao), ("L", lo)):
        for s, x in zip(SEEDS, o):
            spec[(m, s)] = OUT1[x]
    out = decide_rev1({"1e-4": SEQ[lsel1[l1]], "3e-4": SEQ[lsel1[l3]]}, {(m, s): SEQ[spec.get((m, s), "normal")] for m in "FAL" for s in SEEDS})
    n1 += 1
    g2 += "finding G2" in out["termination_check"]
    g1 += any("finding G1" in v for v in out["method"].values())
    cl1[(out["stop_code"], out["termination_check"].split(" (")[0].split(":")[0])] += 1
print("  decide_rev1 reproduces the revision-1 stdout: combinations %d; G2 %d; G1 %d; classes %s" % (n1, g2, g1, dict(sorted(cl1.items(), key=str))))
rev1_expected = {("ST21", "PASS_EARLY_STOP"): 2646, ("ST22", "PASS_EARLY_STOP"): 348, (None, "PASS if steps 10-12 run"): 33,
                 (None, "PASS_EARLY_STOP by section 10 g and the section-13 closing paragraph"): 20, (None, "PASS_EARLY_STOP"): 40}
print("  equal to da_rev1_r1_b_stoprules_stdout.txt (3087; 20; 2646; class counts): %s" % ((n1, g2, g1, dict(cl1)) == (3087, 20, 2646, rev1_expected)))
if (n1, g2, g1, dict(cl1)) != (3087, 20, 2646, rev1_expected):
    PROBLEMS.append("decide_rev1 copy does not reproduce revision-1 output")
lsk1 = [(a, b) for a in "RON" for b in "RON"]
dk1 = enumerate_space("B3a", pm1, lsel1, lsk1, OUT1)
print()

print("=== B3b. extended enumeration: seeds before the trigger in {R = REACHED at both t, r = OVERSHOOT at 0.70 / REACHED at 0.80};")
print("          trigger in {O = fine OVERSHOOT at 0.80 / REACHED 0.70, N = NEVER at 0.80 / REACHED 0.70, J = OVERSHOOT at both, Z = NEVER at both};")
print("          per method 36 outcome sequences; L selection {both REACHED, only 1e-4 REACHED, EXCLUDED} ===")
OUT2 = {"R": "normal", "r": "coarse_over_070", "O": "fine_over_080", "N": "never_080", "J": "coarse_jump_086", "Z": "never_050"}
pm2 = [p for p in itertools.product("Rr", repeat=3)] + [(x,) for x in "ONJZ"] + [(a, x) for a in "Rr" for x in "ONJZ"] + \
      [(a, b, x) for a in "Rr" for b in "Rr" for x in "ONJZ"]
lsel2 = {"R": "normal", "O": "coarse_jump_086", "N": "never_050"}
dk2 = enumerate_space("B3b", pm2, lsel2, [("R", "R"), ("R", "O"), ("O", "N")], OUT2)
print()

# =============================================================================================
print("=== B4. damage values in the decisions ===")
src = inspect.getsource(decide_rev2) + inspect.getsource(seed_status) + inspect.getsource(validate) + inspect.getsource(term_classes)
words = ["D1", "D2", "damage", "dnll", "nll", "Spill", "FPR", "Acc_CB", "margin"]
print("  identifiers of damage quantities in decide_rev2 / seed_status / validate / term_classes: %s" % [w for w in words if w in src.replace("D1-diff", "")])
print("  metamorphic check (random damage values attached to every check, every scenario): all identical: %s"
      % (not any(p.startswith("damage values") for p in PROBLEMS)))
print("  protocol text: '判定只用学习量检查的 a_q(DEV),由程序执行,不看任何损伤数值' present: %s; 10 b 'only DEV (a_q), no damage' present: %s"
      % ("判定只用学习量检查的 a_q(DEV),由程序执行,不看任何损伤数值" in proto, "只用 DEV(学习量检查的 a_q),不看任何损伤数值" in proto))
print()

# =============================================================================================
print("=== B5. auditor's reading: open points ===")
p14iii = p14c.split("(iii)")[1]
print("  R2-1 section 14 (iii) still says '未运行的主实验种子逐条列为 NOT_RUN' (%s) without the L-EXCLUDED carve-out that item 4c wrote into"
      % ("未运行的主实验种子逐条列为 `NOT_RUN`" in p14iii))
print("       6.8 item 2 and 9.6 (L seeds stay NOT_REACHED, reason EXCLUDED); TARGET_SPACE segments.termination_check says 'seeds not run as NOT_RUN' (%s)."
      % ("seeds not run as NOT_RUN" in ts["segments"]["termination_check"]))
print("       The specific clauses (6.8 item 2, 9.6, segments.ST21) decide the label; (iii) is the termination-check listing. Wording only;")
print("       the same tension already existed for L EXCLUDED without ST21 in revision 1. No decision (comparability, TEST list, stop, final) depends on it.")
print("  R2-2 case (c) clause '有种子为 NOT_REACHED 或 NOT_RUN' is always true once a method early end occurred (the trigger seed is NOT_REACHED")
print("       at 0.80), so case (c) = 'a method early end occurred'; it now covers the 303-trigger runs (revision-1 finding G2 closed).")
print("       Read as a separate condition (alternative reading above) it would also cover runs with only a 0.70 NOT_REACHED or L EXCLUDED and")
print("       overlap PASS; the text does not support that reading (one case headed by the early end; the PASS sentence excludes early ends only).")
print("  R2-3 after an early end by seed 303 a method can be comparable at 0.70 and not at 0.80; under ST21 (F-303) or ST22 (A-303 / L-303)")
print("       that 0.70 state is recorded (6.8 item 3) and, under ST22, an A-F or L-F comparison at 0.70 can be computed on DEV (6.8 item 5),")
print("       while the TEST list stays empty (6.8 item 6, '此时 TEST 清单为空') and the final status is NOT_REACHED. Consistent with the text.")
print("  revision-1 findings G1 (ST21 seeds not listed as NOT_RUN in 6.8/9.6), G2 (case (c) wording), G3 ('两种情形'): closed by items 4c, 4b, 4a: %s"
      % all(x in proto for x in ("以及 ST21 时未运行的 A、L 各种子", "有种子为 NOT_REACHED 或 NOT_RUN", "不属于以上三种情形")))
FINDINGS.append("R2-1 MINOR: section 14 (iii) / TARGET_SPACE segments.termination_check 'seeds not run as NOT_RUN' lack the L-EXCLUDED carve-out of 6.8 item 2 / 9.6 (wording; pre-existing)")
print()
print("findings: %s" % FINDINGS)
print("problems: %d %s" % (len(PROBLEMS), PROBLEMS))
print("RESULT: %s" % ("PASS (corrected rules decided from (q, a_q) alone; differences from the revision-1 program limited to K1/K2 (0.70 after a 303 trigger) and K3 (item 4c label); termination class unique)"
                      if not PROBLEMS else "SEE PROBLEMS"))
