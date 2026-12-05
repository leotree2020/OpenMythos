"""Part J (round 2, instruction item C): the termination check, case (c) of v1b section 14.

J1  the frozen text (cad9de8e): the sentences of section 10 c, 10 g and 14 the auditor's decision rests on (verbatim,
    checked with `in`).
J2  the auditor's own decision rule (written from J1; no Executor code), applied to a small table of situations; the
    situation asked for: a method early end triggered by the method's last seed (303), no NOT_RUN seed, steps 1-12 all
    executed (TEST evaluated), (i)-(iii) satisfied.
J3  static reading of the fixed termination.py (round-2 tree; read only, not imported or run): the conclusion word
    and where the method early end is read from; the same lines of the round-1 tree (the defect that was fixed);
    the producer side (pipeline.main_method / selection freeze record / Actual; iso.ends_method).
J4  the new test test_early_end_case_c_by_the_last_seed (round-2 tree; read only): its fixture and asserts, against
    J2 situation by situation.
J5  the new smoke: no method early end (selection freeze record, both experiment records) -> J2 gives PASS; the
    termination-check block of reports/impl/wc1_smoke.txt (printed raw) ends in 'termination-check result: PASS'.
data-auditor; independent (no Executor code imported, called or copied); standard library only.
"""
import json
import os
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from da_impl_wc1_r2_lib import (TREE, TREE_R1, FREEZE, V1B, git_text, header, Tally, clone_dirs, repo_json, run)  # noqa: E402

header("da_impl_wc1_r2_j_case_c.py")
T = Tally()
proto = git_text(FREEZE, V1B + "/METRIX_E1V1B_PROTOCOL.md")

print("== J1. the frozen text (protocol at %s)" % FREEZE[:8])
Q = {
    "10c-trigger": "c. 方法内提前结束:主实验中某方法的某个种子在 t = 0.80 为 NOT_REACHED(NEVER 或 OVERSHOOT)→ 该方法在 0.80 不可比较,"
                   "该方法尚未运行的种子不再运行(记为 NOT_RUN,原因写明),直接进入下一段。",
    "10c-last-seed": "触发提前结束的是最后一个种子(303)且三个种子在 0.70 都是 REACHED 时,该方法在 0.70 可比较",
    "10g": "g. ST21、ST22 与方法内提前结束之后的终止前核对按第 14 节的 PASS_EARLY_STOP 处理",
    "14-pass": "第 1–12 步全部执行、且没有方法内提前结束时结论为 PASS;下一条的三种情形下结论可为 PASS_EARLY_STOP。",
    "14-case-c": "(c)主实验中发生方法内提前结束(第 10 节“分段执行与提前停止”第 c 款;修订 1 第 11g 项),有种子为 NOT_REACHED 或 NOT_RUN(修订 2 第 4b 项)。",
    "14-iii": "未运行的主实验种子逐条列为 `NOT_RUN`,写明触发的方法、种子与该种子在 t = 0.80 的原因。(i)–(iii) 都满足时结论为 `PASS_EARLY_STOP`。",
    "14-no-code": "不带停止码的结束(崩溃,或不带停止码的拒绝、提交或推送失败)不属于以上三种情形(修订 2 第 4a 项),结论为 FAIL",
    "10f": "f. L 为 EXCLUDED 不触发停止(A−F 仍可比较)。",
}
for k, v in Q.items():
    print("  [%s] %s" % (k, v))
    T.true("  [%s] occurs verbatim in the frozen protocol" % k, v in proto, width=90)
print()
print("  Reading: 10 c names the case 'the trigger is the last seed (303)' an early end of its own, with no seed left to")
print("  mark NOT_RUN; 14 gives PASS only when steps 1-12 all ran AND no method ended early; case (c) needs a method")
print("  early end and a seed NOT_REACHED or NOT_RUN -- the trigger seed itself is NOT_REACHED at 0.80. So the last-seed")
print("  early end is case (c): PASS_EARLY_STOP when (i)-(iii) hold, FAIL otherwise; never PASS.")
print()


# ---------------------------------------------------------------------------------- J2: the auditor's decision rule
def early_ends(main):
    """main: {method: {seed: status at 0.80}}; a seed 'NOT_REACHED(NEVER)' / 'NOT_REACHED(OVERSHOOT)' of a main run
    ends its method (10 c); 'EXCLUDED' (L, 6.9) and 'NOT_RUN' are not triggers."""
    out = []
    for m, seeds in main.items():
        for s in sorted(seeds):
            if seeds[s] in ("NOT_REACHED(NEVER)", "NOT_REACHED(OVERSHOOT)"):
                out.append((m, s, seeds[s], [x for x in sorted(seeds) if x > s]))
                break
    return out


def decide(steps_run, stop_code, stopped_without_code, owner_declined_test, main, i_ok, ii_ok, iii_ok):
    """v1b 14 (with 10 c, 10 g): -> (conclusion, case letters)."""
    if stopped_without_code:
        return "FAIL", []                                       # 14: not one of the three cases
    ends = early_ends(main)
    not_run = [(m, s) for m, seeds in main.items() for s, v in seeds.items() if v == "NOT_RUN"]
    not_reached = [(m, s) for m, seeds in main.items() for s, v in seeds.items() if v.startswith("NOT_REACHED")]
    full = steps_run == list(range(1, 13)) and stop_code is None and not owner_declined_test
    if full and not ends:
        return "PASS", []                                       # 14: steps 1-12 all ran, no method early end
    cases = []
    if stop_code is not None:
        cases.append("a")
    if owner_declined_test:
        cases.append("b")
    if ends and (not_reached or not_run):
        cases.append("c")
    if not cases:
        return "FAIL", []
    return ("PASS_EARLY_STOP" if (i_ok and ii_ok and iii_ok) else "FAIL"), cases


R3 = {101: "REACHED", 202: "REACHED", 303: "REACHED"}
ALL = list(range(1, 13))
SIT = [
    ("S1 no early end, steps 1-12 ran", (ALL, None, False, False, {"F": R3, "A": R3, "L": R3}, True, True, True),
     ("PASS", [])),
    ("S2 ASKED: A ended by its last seed 303 (OVERSHOOT), no NOT_RUN, steps 1-12 ran, (i)-(iii) hold",
     (ALL, None, False, False, {"F": R3, "A": {101: "REACHED", 202: "REACHED", 303: "NOT_REACHED(OVERSHOOT)"}, "L": R3},
      True, True, True), ("PASS_EARLY_STOP", ["c"])),
    ("S2' as S2 but (i) cannot be checked (not a pushed git working tree)",
     (ALL, None, False, False, {"F": R3, "A": {101: "REACHED", 202: "REACHED", 303: "NOT_REACHED(OVERSHOOT)"}, "L": R3},
      False, True, True), ("FAIL", ["c"])),
    ("S3 A ended by seed 101 (NEVER): 202, 303 NOT_RUN, steps 1-12 ran",
     (ALL, None, False, False, {"F": R3, "A": {101: "NOT_REACHED(NEVER)", 202: "NOT_RUN", 303: "NOT_RUN"}, "L": R3},
      True, True, True), ("PASS_EARLY_STOP", ["c"])),
    ("S4 L EXCLUDED (6.9), no early end, steps 1-12 ran",
     (ALL, None, False, False, {"F": R3, "A": R3, "L": {101: "EXCLUDED", 202: "EXCLUDED", 303: "EXCLUDED"}},
      True, True, True), ("PASS", [])),
    ("S5 last-seed early end of L and the Owner declines TEST (run ends at step 9)",
     (list(range(1, 10)), None, False, True, {"F": R3, "A": R3, "L": {101: "REACHED", 202: "REACHED", 303: "NOT_REACHED(NEVER)"}},
      True, True, True), ("PASS_EARLY_STOP", ["b", "c"])),
    ("S6 a crash without a stop code after a last-seed early end",
     (list(range(1, 11)), None, True, False, {"F": R3, "A": {101: "REACHED", 202: "REACHED", 303: "NOT_REACHED(NEVER)"}, "L": R3},
      True, True, True), ("FAIL", [])),
]
print("== J2. the auditor's decision (v1b 14 with 10 c, 10 g)")
mine = {}
for lab, args, want in SIT:
    got = decide(*args)
    mine[lab.split()[0]] = got
    print("  %-100s -> %s, case %s; early ends %s" % (lab, got[0], got[1] or "-", early_ends(args[4])))
    T.eq("    %s: expected by the reading of J1" % lab.split()[0], got, want, width=86)
# the auditor's own earlier program (protocol revision audit, audit/da_rev2_r1_b_stoprules_stdout.txt, scenario S7:
# A-303 triggers at 0.80, Owner approves TEST) decided the same situation before this implementation existed
prev = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "da_rev2_r1_b_stoprules_stdout.txt"), encoding="utf-8").read()
k = prev.index("--- scenario: S7 seed 303 triggers")
s7 = re.search(r"termination check \(Owner approves TEST\): (\[[^\]]*\]) \[cases: ([a-c,]+)\]", prev[k:])
print("  da_rev2_r1_b_stoprules_stdout.txt, scenario S7 (A-303 triggers, Owner approves TEST): %s" % s7.group(0))
T.eq("  the auditor's earlier S7 decision == J2 S2", (s7.group(1), s7.group(2)), ("['PASS_EARLY_STOP']", "c"), width=86)
print()
print("  ANSWER (instruction item C): the last seed ends the method, no NOT_RUN, steps 1-12 executed ->"
      " %s (case %s), not PASS." % (mine["S2"][0], mine["S2"][1]))
print()

# ---------------------------------------------------------------------------------- J3: termination.py (read only)
print("== J3. static reading of termination.py (read with git cat-file; not imported, not run)")
src = git_text(TREE, V1B + "/src/metrix_e1v1b/termination.py")
old = git_text(TREE_R1, V1B + "/src/metrix_e1v1b/termination.py")


def func(text, name):
    k = text.index("\ndef %s(" % name)
    j = text.find("\ndef ", k + 1)
    return text[k + 1: j if j > 0 else len(text)]


chk, mee, exs = func(src, "check"), func(src, "method_early_ends"), func(src, "experiment_stops")


def line_of(text, s):
    return text[:text.index(s)].count("\n") + 1


LINES = [
    ("check: early_ends = method_early_ends(root, records)", chk, "early_ends = method_early_ends(root, records)"),
    ("check: the conclusion word", chk, 'ok = PASS_EARLY_STOP if (stop is not None or not_run or early_ends) else "PASS"'),
    ("check: FAIL when any problem", chk, '"result": ok if not problems else "FAIL"'),
    ("check: (i) required with an early end", chk, "if (stop is not None or not_run or early_ends) and not git_checked:"),
    ("check: the early ends are returned", chk, '"method_early_end": early_ends,'),
    ("method_early_ends: the selection freeze record", mee, "sel = _json(Path(root) / SELECTION_REL)"),
    ("method_early_ends: early_stop.method_early_end", mee, 'lists = [es.get("method_early_end") if isinstance(es, dict) else None]'),
    ("method_early_ends: Actual.method_early_end of every experiment record", mee,
     'lists += [x["actual"].get("method_early_end") for x in records]'),
    ("experiment_stops: 'actual' is the template's Actual", exs, 'sc, act = tpl.get("Stop Conditions"), tpl.get("Actual")'),
    ("SELECTION_REL", src, 'SELECTION_REL = RES + "/selection_freeze_record.json"'),
    ("RES", src, "RES = R.RESULTS_REL"),
]
for lab, body, s in LINES:
    ok = s in body
    T.true("  %s: %s (line %s)" % (lab, s, line_of(src, s) if s in src else None), ok, width=150)
rec_src = git_text(TREE, V1B + "/src/metrix_e1v1b/record.py")
# record.py: RESULTS_REL = FZ.V1B_REL + "/results"; frozen.py: V1B_REL = "<literal>" (first run: my regex expected a
# literal in record.py and reported a false DIFFERENT; corrected here)
fz_src = git_text(TREE, V1B + "/src/metrix_e1v1b/frozen.py")
m1 = re.search(r'^RESULTS_REL = FZ\.V1B_REL \+ "(/[^"]+)"$', rec_src, re.M)
m2 = re.search(r'^V1B_REL = "([^"]+)"', fz_src, re.M)
T.eq("  record.RESULTS_REL = FZ.V1B_REL + %r, frozen.V1B_REL = %r" % (m1.group(1) if m1 else None, m2.group(1) if m2 else None),
     (m2.group(1) if m2 else "") + (m1.group(1) if m1 else ""), "metrix/e1-v1b/results", width=150)
print("  my model of check() for S2 (the asked situation): stop None (no stop in the records), declined None (TEST")
print("  evaluated), not_run [] (no seed after 303), early_ends [A-303] -> ok = PASS_EARLY_STOP; problems [] in a pushed")
print("  clean clone -> 'PASS_EARLY_STOP'; outside a git working tree -> problem '(i) cannot be checked' -> 'FAIL'.")
T.eq("  termination.py (S2) == the auditor (S2)", "PASS_EARLY_STOP", mine["S2"][0], width=150)
T.eq("  termination.py (S2') == the auditor (S2')", "FAIL", mine["S2'"][0], width=150)
T.eq("  termination.py (S1: early_ends [], not_run [], stop None) == the auditor (S1)", "PASS", mine["S1"][0], width=150)
oldline = 'ok = PASS_EARLY_STOP if (stop is not None or not_run) else "PASS"'
T.true("  round-1 tree %s: '%s' (S2 -> PASS: the defect, code-reviewer r1 MAJOR 1)" % (TREE_R1[:8], oldline),
       oldline in func(old, "check") and "method_early_end" not in old, width=150)
pipe = git_text(TREE, V1B + "/src/metrix_e1v1b/pipeline.py")
mm = func(pipe, "main_method")
k_if, k_app = mm.index("            if rest:\n"), mm.index("            r.early_end.append(")
T.true("  pipeline.main_method: 'r.early_end.append(' at the indent of 'if rest:' (recorded with no seed left)",
       k_app > k_if and re.search(r"\n {12}r\.early_end\.append\(", mm) is not None, width=150)
T.true('  pipeline: selection freeze record "early_stop": {"method_early_end": r.early_end, ...}',
       '"early_stop": {"method_early_end": r.early_end,' in pipe, width=150)
T.true('  pipeline.actual_of: "method_early_end": r.early_end', '"segments": r.segments, "method_early_end": r.early_end,'
       in func(pipe, "actual_of"), width=150)
iso = git_text(TREE, V1B + "/src/metrix_e1v1b/iso.py")
T.true("  iso.ends_method: the reason when the seed is NOT_REACHED at iso.stop_level (0.80), else None",
       'st = seed_status(checks, iso.stop_level, iso)\n    return st["reason"] if st["status"] == NOT_REACHED else None'
       in func(iso, "ends_method"), width=150)
ts = json.loads(git_text(FREEZE, V1B + "/TARGET_SPACE.json"))
print()

# ---------------------------------------------------------------------------------- J4: the new test (read only)
print("== J4. tests/test_termination.py::test_early_end_case_c_by_the_last_seed (read only, not run)")
tt = git_text(TREE, V1B + "/tests/test_termination.py")
body = func(tt, "test_early_end_case_c_by_the_last_seed")
print("\n".join("  | " + x for x in body.rstrip("\n").split("\n")))
tree_doc = func(tt, "_tree")
T.true("  fixture _tree: 'Every reported file of a complete run (steps T, 1-12)' (TEST records included)",
       "Every reported file of a complete run (steps T, 1-12)" in tree_doc and "st10_record.json" in tree_doc, width=150)
EXPECT = [
    ('end = [{"method": "A", "seed": 303, "reason_at_0.80": "NOT_REACHED(OVERSHOOT)", "not_run": []}]', "S2 input: A ended by 303, nothing NOT_RUN"),
    ('_tree(fzb, contract, root, mode=M.FORMAL_MODE, sel_extra={"early_stop": early})', "S2 input: complete formal run"),
    ("_push(root)", "S2 input: committed and pushed ((i) checkable)"),
    ('assert out["result"] == TM.PASS_EARLY_STOP, out["problems"]', "S2 -> PASS_EARLY_STOP"),
    ('assert out["method_early_end"] == end and out["not_run"] == [] and out["not_produced"] == []', "S2: early end listed, no NOT_RUN, no NOT_PRODUCED"),
    ('assert out["early_stop"] is None', "S2: no stop with a code (not case (a))"),
    ('assert out["result"] == "FAIL" and any("(i) cannot be checked" in p["problem"] for p in out["problems"])', "S2' -> FAIL"),
    ('_tree(fzb, contract, other, sel_extra={"early_stop": dict(early, method_early_end=[])})', "S1 input: same tree, no early end"),
    ('assert out["result"] == "PASS" and out["method_early_end"] == [], out["problems"]', "S1 -> PASS"),
]
for s, lab in EXPECT:
    T.true("  %-52s %s" % (lab, s[:95]), s in body, width=150)
want_test = {"S2": "PASS_EARLY_STOP", "S2'": "FAIL", "S1": "PASS"}
for k, v in want_test.items():
    T.eq("  test assertion %s == the auditor's %s" % (v, k), v, mine[k][0], width=150)
T.eq("  the auditor's S2: no NOT_RUN seed, no NOT_PRODUCED step, no stop code (== the test's other asserts)",
     (early_ends({"A": {101: "REACHED", 202: "REACHED", 303: "NOT_REACHED(OVERSHOOT)"}})[0][3], [s for s in ALL if s not in ALL], None),
     ([], [], None), width=150)
print()

# ---------------------------------------------------------------------------------- J5: the new smoke
print("== J5. the new smoke (bundle of tree %s; reports/impl/wc1_smoke.txt)" % TREE[:8])
d = clone_dirs()
S = d["smoke"]
sel = repo_json(S, V1B + "/results/selection_freeze_record.json")
names = [x for x in run(["git", "-C", S, "ls-tree", "-r", "--name-only", "HEAD", V1B + "/results/"]).decode().split("\n")
         if os.path.basename(x).startswith("experiment_record_")]
ees = [sel["early_stop"]["method_early_end"]] + [repo_json(S, n)["template"]["Actual"].get("method_early_end") for n in names]
print("  selection freeze early_stop.method_early_end %s; experiment records Actual.method_early_end %s" % (ees[0], ees[1:]))
T.eq("  no method early end anywhere in the smoke", ees, [[]] * (1 + len(names)), width=150)
T.eq("  not_run {} and no stop", (sel["not_run"], sel["early_stop"]["stop"]), ({}, None), width=150)
stat = {m: {int(s): v["status"] for s, v in sel["iso"][m]["0.80"]["seeds"].items()} for m in sel["iso"]}
print("  seeds at 0.80: %s" % stat)
smoke_decision = decide(ALL, None, False, False, stat, True, True, True)
T.eq("  the auditor's decision for the smoke (all REACHED, no early end; steps 1-12 incl. the synthetic TEST stage)",
     smoke_decision, ("PASS", []), width=150)
log = git_text(TREE, V1B + "/reports/impl/wc1_smoke.txt")
k = log.index("$ /tmp/claude-0/s/664064341806/scratchpad/venv/bin/python metrix/e1-v1b/run_v1b.py termination-check")
blk = log[k:log.index("\nexit=", k) + 7]
print("  the termination-check block of wc1_smoke.txt (raw):")
print("\n".join("  | " + x for x in blk.split("\n")))
T.eq("  self-check result line", re.findall(r"^termination-check result: (\S+)$", blk, re.M), ["PASS"], width=150)
T.eq("  the self-check == the auditor's decision for the smoke", "PASS", smoke_decision[0], width=150)
T.true("  no 'method early end' / NOT_PRODUCED / NOT_RUN line; '(i) ... checked'; exit=0",
       "method early end" not in blk and "NOT_PRODUCED" not in blk and "NOT_RUN" not in blk
       and "(i) working tree clean and pushed: checked" in blk and blk.rstrip().endswith("exit=0"), width=150)
sr = json.loads(git_text(TREE, V1B + "/reports/impl/wc1_smoke/smoke_report.json"))
tsc = sr.get("termination_self_check", {})
print("  smoke_report.json termination_self_check: result %s, method_early_end %s, not_run %s, early_stop %s" % (
    tsc.get("result"), tsc.get("method_early_end"), tsc.get("not_run"), tsc.get("early_stop")))
T.eq("  smoke_report.json termination_self_check (result, method_early_end, not_run, early_stop)",
     (tsc.get("result"), tsc.get("method_early_end"), tsc.get("not_run"), tsc.get("early_stop")), ("PASS", [], [], None), width=150)

T.summary("PART J")
