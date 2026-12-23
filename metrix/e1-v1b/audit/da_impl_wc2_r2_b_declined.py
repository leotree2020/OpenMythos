"""data-auditor, round 2 (rerun on the regenerated drill inputs of tree e197efb0; copied from the auditor's own
round-1 script audit/da_impl_wc2_r1_b_declined.py: only the module names changed and the round-1 comparison
appended): termination-check drill 'declined' (Implementation Task Order part 2 item 3; v1b protocol section 14).
Fresh clone of reports/impl/drills/declined.bundle (read from the audited tree with git cat-file, written to a new directory
under /tmp, cloned with -b metrix-e1-v1b-protocol-v1), then the auditor's own termination check
(da_impl_wc2_r2_term.py, da_impl_wc2_r2_lib.py). Expected conclusion (task text): PASS_EARLY_STOP.
data-auditor; independent; standard library only; CPU only; no model weights; no TEST data."""
import os
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from da_impl_wc2_r2_lib import header, fresh_clone, executor_self_check, executor_lists  # noqa: E402
from da_impl_wc2_r2_term import termination_check  # noqa: E402

NAME, EXPECTED = "declined", "PASS_EARLY_STOP"
header("da_impl_wc2_r2_b_declined.py")
print("== fresh clone of the drill bundle")
root, bhead, info = fresh_clone(NAME)
print("bundle head of refs/heads/metrix-e1-v1b-protocol-v1: %s; bundle blob checks: %s" % (bhead, info["blob_ok"]))
print()
concl, nums = termination_check(root, NAME, bhead)
print()
print("== comparison with the Executor's self-check (reports/impl/drills/make_drill_inputs.txt) and the expected result")
ex = executor_self_check(NAME)
print("Executor self-check line: %s" % ex)
rows = [("conclusion", concl, ex.get("executor_self_check") if ex else None),
        ("bundle / clone HEAD", bhead, ex.get("head") if ex else None),
        ("NOT_PRODUCED count (auditor: per file; Executor: per file)", nums["not_produced"], ex.get("not_produced") if ex else None),
        ("NOT_RUN count", nums["not_run"], ex.get("not_run") if ex else None)]
for lab, mine, theirs in rows:
    print("  %-62s auditor %-18s Executor %-18s %s" % (lab, mine, theirs, "same" if mine == theirs else "DIFFERENT"))
enp, enr, eres = executor_lists(NAME)
print("Executor self-check section: %s; NOT_PRODUCED %s; NOT_RUN %s" % (eres, enp, sorted(enr)))
mine_np = [x[0] for x in nums["not_produced_list"]]
print("  NOT_PRODUCED paths: auditor %s" % mine_np)
print("  NOT_PRODUCED paths listed by the auditor and not by the Executor: %s; by the Executor and not by the auditor: %s" % (
    sorted(set(mine_np) - set(enp)), sorted(set(enp) - set(mine_np))))
mine_nr = {"%s-seed%d" % k: v for k, v in (nums["decision"]["not_run"].items() if nums["decision"] else [])}
print("  NOT_RUN (run -> reason dict): auditor == Executor: %s" % ("same" if mine_nr == enr else "DIFFERENT: auditor %r Executor %r" % (mine_nr, enr)))
print("  %-62s auditor %-18s expected %-18s %s" % ("conclusion vs the task's expected conclusion", concl, EXPECTED,
                                                    "same" if concl == EXPECTED else "DIFFERENT"))
print()
print("DRILL %s: items compared %d (+%d extra), mismatches %d (+%d extra), report-list items missing %d; NOT_PRODUCED %d; "
      "NOT_RUN %d; auditor %s; expected %s; Executor self-check %s" % (
          NAME, nums["compared"], nums["extra"], nums["mismatches"], nums["extra_bad"], nums["missing"], nums["not_produced"],
          nums["not_run"], concl, EXPECTED, ex.get("executor_self_check") if ex else None))

print()
print("== round 1 vs round 2 (round-1 numbers from the auditor's own round-1 stdout audit/da_impl_wc2_r1_b_declined_stdout.txt)")
r1_txt = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "da_impl_wc2_r1_b_declined_stdout.txt"), encoding="utf-8").read()
m1 = re.search(r"THREE NUMBERS drill 'declined': items compared (\d+) \(\+ (\d+) extra\), mismatches (\d+) \(\+ (\d+) extra\), "
               r"report-list items missing (\d+)", r1_txt)
d1 = re.search(r"^DRILL declined: .*?; auditor (\S+); expected", r1_txt, flags=re.M)
p1 = re.search(r"^  present: (\d+) items; missing: (\d+); NOT_PRODUCED: (\d+)", r1_txt, flags=re.M)
r1n = tuple(int(x) for x in m1.groups()) if m1 else None
r2n = (nums["compared"], nums["extra"], nums["mismatches"], nums["extra_bad"], nums["missing"])
print("  round 1: compared %s (+ %s extra), mismatches %s (+ %s extra), missing %s; (1) present items %s; conclusion %s" % (
    tuple(r1n or ("?",) * 5) + (p1.group(1) if p1 else "?", d1.group(1) if d1 else "?")))
print("  round 2: compared %d (+ %d extra), mismatches %d (+ %d extra), missing %d; (1) present items %d; conclusion %s" % (
    r2n + (nums["present_n"], concl)))
if r1n:
    print("  round 2 - round 1: compared %+d, extra %+d, mismatches %+d, extra mismatches %+d, missing %+d; present %+d" % (
        tuple(b - a for a, b in zip(r1n, r2n)) + (nums["present_n"] - int(p1.group(1)) if p1 else 0,)))
r1cat = {}
if "comparisons by category" in r1_txt:
    blk = r1_txt.split("comparisons by category")[1].split("recorded leaves")[0]
    r1cat = {k: (int(a), int(b)) for k, a, b in re.findall(r"^    (\S+)\s+(\d+) / (\d+)$", blk, flags=re.M)}
r2cat = nums["by_cat"]
print("  categories whose item counts differ between round 1 and round 2 (category: round 1 -> round 2, items / mismatches):")
diffs = [k for k in sorted(set(r1cat) | set(r2cat)) if r1cat.get(k) != r2cat.get(k)]
for k in diffs:
    print("    %-30s %s -> %s" % (k, r1cat.get(k, "(absent)"), r2cat.get(k, "(absent)")))
if not diffs:
    print("    (none)")
print("  categories with the same counts: %d of %d" % (len(set(r1cat) & set(r2cat)) - len([k for k in diffs if k in r1cat and k in r2cat]),
                                                       len(set(r1cat) | set(r2cat))))
