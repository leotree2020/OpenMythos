"""data-auditor, round 2: mutation self-test of the auditor's drill termination check (da_impl_wc2_r2_term.py), rerun
after the round-2 changes of that check. Copied from the auditor's own round-1 script audit/da_impl_wc2_r1_f_selftest.py;
changed: module names; the experiment-record file name is found in the clone (its timestamp changed with the
regenerated inputs); each change is committed in the copy and the copy's origin/<branch> moved to it, so (i) holds and
the conclusion reflects the planted change only (round 1 judged by the named line alone); two test_load_precheck
mutations added (the full set of those is in da_impl_wc2_r2_b_testload.py).
The data-auditor's trust status is "待验证" (metrix/CLAUDE.md section 10); this script shows that the check reports
planted errors. A fresh clone of the normal drill bundle is copied once per mutation into a new /tmp directory; one
value is changed (or one item removed) in the copy; the check runs on the copy (its output is captured, not printed);
the mutation counts as detected when a MISMATCH / MISSING / DIFFERENCE line of the check names the changed place.
Detected = conclusion FAIL with (i) satisfied and a line naming the changed place.
data-auditor; independent; standard library only."""
import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from da_impl_wc2_r2_lib import header, fresh_clone, E, BRANCH  # noqa: E402
from da_impl_wc2_r2_term import termination_check  # noqa: E402

header("da_impl_wc2_r2_e_selftest.py")
root, bhead, info = fresh_clone("normal")
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    concl0, n0 = termination_check(root, "normal", bhead)
print("baseline (unchanged clone): conclusion %s; mismatches %d; missing %d %s" % (concl0, n0["mismatches"], n0["missing"],
                                                                                   n0["missing_list"]))
print()
SET, DEL, ADD, RM = "set", "del", "add", "rm"
EXP19 = [x for x in os.listdir(os.path.join(root, E + "results")) if x.startswith("experiment_record_steps1-9_")]
assert len(EXP19) == 1, EXP19
print("experiment record of steps 1-9 in the clone: %s" % EXP19[0])
for f in ("results/test_details/A-seed202@66.json", "results/test_details/N.json"):
    print("%s exists in the clone: %s" % (f, os.path.isfile(os.path.join(root, E + f))))
MUT = [
    ("results/runs/F-seed101.json", ["checks", 3, "a_q"], SET, "13/20", "runs/F-seed101.json:checks/3/a_q"),
    ("results/runs/A-seed202.json", ["evaluations", 0, "summary", "d2c"], SET, 1e-6, "A-seed202.json:evaluations/0/summary/d2c"),
    ("results/selection_freeze_record.json", ["iso", "A", "0.80", "seeds", "202", "s_t"], SET, 63, "iso/A/0.80/seeds/202/s_t"),
    ("results/selection_freeze_record.json", ["dev_comparisons", "comparisons", "A-F:DEV:D1-diff:0.80", "word"], SET, "non-inferior",
     "A-F:DEV:D1-diff:0.80/word"),
    ("results/test_evaluation_result.json", ["comparisons", "L-F:TEST:D1-all:0.70", "avg", "ci_high"], ADD, 1e-9,
     "L-F:TEST:D1-all:0.70/avg/ci_high"),
    ("results/test_evaluation_result.json", ["iso_test", "acq_test", "A:0.80", "status"], SET, "MATCHED", "acq_test/A:0.80/status"),
    ("results/gate0_record.json", ["values", "G0.5", "acc_avg"], ADD, 1e-11, "G0.5/acc_avg"),
    ("results/n_dev_record.json", ["summary", "acc_c"], SET, 0.5, "n_dev_record.json:summary/acc_c"),
    ("results/selection_freeze_record.json", ["d2c", "models", "N"], DEL, None, "d2c/models/N"),
    ("results/st10_record.json", ["counts", "L6", "D1"], SET, 1, "counts/L6/D1"),
    ("results/preflight_record.json", ["preflight", "estimate_hours"], ADD, 1e-6, "preflight/estimate_hours"),
    ("results/l_selection_record.json", ["selection", "selected_learning_rate"], SET, 0.0001, "selection/selected_learning_rate"),
    ("results/" + EXP19[0], ["template", "Status"], SET, "PASS", "template/Status"),
    ("results/runs/S-seed101.json", ["evaluations", 0, "summary", "s_own_mapping"], DEL, None, "s_own_mapping"),
    ("results/test_details/N.json", ["units", "d1", 0, "nll"], ADD, 0.01, "summaries/N/levels/D1-books"),
    ("results/gate_d_record.json", ["noise", "D1-all", "sigma_N"], ADD, 1e-9, "noise/D1-all/sigma_N"),
    ("results/runs/L-seed303.json", ["evaluations", 1, "units", "d1", 0, "nll"], ADD, 0.5,
     "L-seed303.json:evaluations/1/summary/damage/D1-books/dnll"),
    ("results/selection_freeze_record.json", ["test_checkpoints", 0], DEL, None, "test_checkpoints"),
    ("results/selection_freeze_record.json", ["early_stop", "stop"], SET, "ST22", "early_stop/stop"),
    ("results/test_evaluation_result.json", ["final", "final_status"], SET, "PASS", "final/final_status"),
    ("results/gate_d_record.json", ["gate_d", "conditions", "G-D2"], SET, True, "conditions/G-D2"),
    ("results/selection_freeze_record.json", ["v1_equality", "runs", "F-seed101", "steps", 0, "v1_acq"], SET, "1/4",
     "v1_equality/runs/F-seed101/steps[0]/v1_acq"),
    ("results/runs/L-seed202.json", None, RM, None, "L-seed202"),
    ("results/margin_record.json", ["margin", "m", "D1-diff"], SET, 0.01, "margin/m/D1-diff"),
    ("results/runs/A-seed101.json", ["log", 10, "anchor_docs", 0], ADD, 1, "A-seed101.json:log/10/anchor_docs"),
    ("results/test_details/A-seed202@66.json", ["units", "qa", 0, "correct"], SET, None, "A-seed202@66.json:units/qa/0/correct"),
    ("results/st10_record.json", ["test_load_precheck"], DEL, None, "test_load_precheck"),
    ("results/st10_record.json", ["test_load_precheck", "parts", "qa", "over"], SET, 0, "test_load_precheck/parts/qa/over"),
]
det = 0
for i, (rel, path, op, val, marker) in enumerate(MUT, 1):
    d = tempfile.mkdtemp(prefix="da_impl_wc2_r2_selftest_%02d_" % i, dir="/tmp")
    c = os.path.join(d, "clone")
    shutil.copytree(root, c, symlinks=True)
    f = os.path.join(c, E + rel)
    if op == RM:
        os.remove(f)
        old = "<file>"
    else:
        rec = json.load(open(f, encoding="utf-8"))
        cur = rec
        for p in path[:-1]:
            cur = cur[p]
        old = cur[path[-1]]
        if op == SET:
            cur[path[-1]] = val if val is not None else (not old if isinstance(old, bool) else None)
        elif op == ADD:
            cur[path[-1]] = old + val
        elif op == DEL:
            del cur[path[-1]]
        open(f, "w", encoding="utf-8").write(json.dumps(rec, ensure_ascii=False, indent=1, sort_keys=True) + "\n")
    for args in (["-c", "user.name=data-auditor", "-c", "user.email=data-auditor@invalid", "commit", "-q", "-a", "-m",
                  "planted %d" % i], ["update-ref", "refs/remotes/origin/" + BRANCH, "HEAD"]):
        subprocess.run(["git", "-C", c] + args, check=True, capture_output=True)
    chead = subprocess.run(["git", "-C", c, "rev-parse", "HEAD"], check=True, capture_output=True).stdout.decode().strip()
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        try:
            concl, nums = termination_check(c, "normal", chead)
        except Exception as exc:   # a crash of the check is reported, not hidden
            concl, nums = "CRASH %s: %s" % (type(exc).__name__, exc), {"bad": [], "missing_list": []}
    lines = [b for b in nums["bad"] + nums["missing_list"] if marker in b]
    i_ok = "-> satisfied" in buf.getvalue().split("(i): clean")[1].split("\n")[0] if "(i): clean" in buf.getvalue() else False
    ok = bool(lines) and concl == "FAIL" and i_ok
    det += ok
    newv = "<removed>" if op in (DEL, RM) else (old + val if op == ADD else (val if val is not None else (not old if isinstance(old, bool) else None)))
    print("%2d %-62s %-58s %r -> %r" % (i, rel, "/".join(str(x) for x in path) if path else "(file removed)",
                                         old if not isinstance(old, (dict, list)) else "<%s>" % type(old).__name__,
                                         newv if not isinstance(newv, (dict, list)) else "<%s>" % type(newv).__name__))
    print("   conclusion %s; (i) satisfied %s; mismatches %d; missing %d; line naming %r: %s" % (
        concl, i_ok, nums.get("mismatches", -1), nums.get("missing", -1), marker, "DETECTED" if ok else "NOT DETECTED"))
    if lines:
        print("   first: %s" % lines[0][:260])
    shutil.rmtree(d)
print()
print("SELFTEST: %d of %d planted changes detected" % (det, len(MUT)))
print("RESULT: %s" % ("PASS" if det == len(MUT) and n0["mismatches"] == 0 else "FAIL"))
