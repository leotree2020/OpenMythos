#!/usr/bin/env python3
"""data-auditor, stage D patch (staged tree fcd54380), round 1: sensitivity of the data-auditor's own checks in
termination_check_d.py (not of the Executor's code). Adapted from the auditor's ic2r2_7_mutation.py: copies of the drill
clone are made in a scratch directory, known changes are planted, and termination_check_d.py (run as a subprocess with
python -I) must report each one.
  copy A (new, V1-I34): preflight_record.json memory_check.measured set to true and over to ["A"]; runs.F
          .in_training_evaluation.after_step set to 19; a "stopped" entry planted -> mismatches.
  copy B (new, V1-I34): preflight_record.json runs.L.in_training_evaluation removed and memory_check removed ->
          missing items in (1) and mismatches in (2).
  copy C (kept from stage C): a TEST D2 row's answer_index changed with the recorded flag kept -> the row's
          correctness and N's TEST Acc_D2.
Usage: id_8_mutation.py <clone root> <scratch directory>
"""
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
E = "metrix/e1-v1/"
PF = "results/preflight_record.json"


def rw(root, rel, fn):
    p = os.path.join(root, E + rel)
    d = json.load(open(p, encoding="utf-8"))
    fn(d)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1, sort_keys=True)


def run(root):
    r = subprocess.run([sys.executable, "-I", os.path.join(HERE, "termination_check_d.py"), root],
                       capture_output=True, text=True)
    return r.returncode, r.stdout


def copy_of(clone, tmp, name):
    d = os.path.join(tmp, name)
    shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(clone, d, symlinks=True)
    return d


def report(label, rc, out, expect):
    bad = []
    mm = [ln for ln in out.splitlines() if ln.startswith("  MISMATCH:") or ln.startswith("  MISSING:")]
    print("%s: termination_check_d exit %d, %d mismatch / missing lines; %s" % (
        label, rc, len(mm), [ln for ln in out.splitlines() if ln.startswith("TERMINATION CHECK")]))
    for k, pat in expect.items():
        hits = [ln for ln in mm if pat in ln]
        print("  [%s] %s (%s)%s" % ("detected" if hits else "NOT DETECTED", k, pat,
                                     ("\n      " + hits[0][:260]) if hits else ""))
        bad += [] if hits else [k]
    return bad + (["%s exit 0" % label] if rc == 0 else [])


def main(clone, tmp):
    os.makedirs(tmp, exist_ok=True)
    bad = []
    a = copy_of(clone, tmp, "id_mutA")

    def ma(d):
        p = d["preflight"]
        p["memory_check"]["measured"] = True
        p["memory_check"]["over"] = ["A"]
        p["runs"]["F"]["in_training_evaluation"]["after_step"] = 19
        p["stopped"] = {"code": None, "status": "BLOCKED", "message": "planted by the data-auditor"}
    rw(a, PF, ma)
    rc, out = run(a)
    bad += report("copy A", rc, out, {
        "measured planted true": "preflight/memory_check/measured",
        "over planted ['A']": "preflight/memory_check/over",
        "after_step 19": "preflight/runs/F/in_training_evaluation/after_step",
        "stopped planted": "preflight has no 'stopped'"})
    b = copy_of(clone, tmp, "id_mutB")

    def mb(d):
        p = d["preflight"]
        del p["runs"]["L"]["in_training_evaluation"]
        del p["memory_check"]
    rw(b, PF, mb)
    rc, out = run(b)
    bad += report("copy B", rc, out, {
        "L in_training_evaluation removed (1)": "preflight/runs/L/in_training_evaluation/steps missing",
        "memory_check removed (1)": "preflight/memory_check/measured missing",
        "L in_training_evaluation removed (2)": "preflight/runs/L/in_training_evaluation | expected",
        "memory_check removed (2)": "preflight/memory_check has exactly the keys"})
    c = copy_of(clone, tmp, "id_mutC")

    def mc(d):
        q = d["units"]["d2"][0]
        q["answer_index"] = (q["answer_index"] + 1) % 4
    rw(c, "results/test_details/N.json", mc)
    rc, out = run(c)
    bad += report("copy C", rc, out, {
        "TEST D2 answer_index changed -> row correctness": "results/test_details/N.json:units/d2/0/correct",
        "-> TEST summary Acc_D2 of N": "summaries/N/acc_d2"})
    print("\nRESULT sensitivity:", "PASS (every planted change reported)" if not bad else "FAIL %s" % bad)
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
