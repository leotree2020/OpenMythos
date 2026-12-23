"""data-auditor: termination-check drill 'declined' (Implementation Task Order part 2 item 3; v1b protocol section 14).
Fresh clone of reports/impl/drills/declined.bundle (read from the audited tree with git cat-file, written to a new directory
under /tmp, cloned with -b metrix-e1-v1b-protocol-v1), then the auditor's own termination check
(da_impl_wc2_r1_term.py, da_impl_wc2_r1_lib.py). Expected conclusion (task text): PASS_EARLY_STOP.
data-auditor; independent; standard library only; CPU only; no model weights; no TEST data."""
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from da_impl_wc2_r1_lib import header, fresh_clone, executor_self_check, executor_lists  # noqa: E402
from da_impl_wc2_r1_term import termination_check  # noqa: E402

NAME, EXPECTED = "declined", "PASS_EARLY_STOP"
header("da_impl_wc2_r1_b_declined.py")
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
