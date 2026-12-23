#!/usr/bin/env python3
"""data-auditor, stage C patch (staged tree fa25b15c), round 2 (copied from ic2_7_mutation.py, round 1; only the script
name changed): sensitivity of the data-auditor's own new checks in
termination_check_c2r2.py (not of the Executor's code). Copies of the drill clone are made in a temporary directory,
known changes are planted, and termination_check_c2r2.py (run as a subprocess with python -I) must report each one.
  copy A: M1 TEST D2 row (N, item 0): answer_index changed, the recorded flag `correct` left as it was;
          M3 records_written of the steps 1-9 experiment record: one path removed;
          M4 Stop Conditions.stop of the steps 10-12 experiment record set to a stop at step 10.
  copy B: M2 TEST D2 row (N, item 1): answer_index removed (the flag would have to stand in).
  copy C: M5 TEST D2 row (N, item 2): answer_index and the flag `correct` / prediction changed CONSISTENTLY (the row is
          self-consistent; only the recomputed summary Acc_D2 of N on TEST can show it).
Usage: ic2r2_7_mutation.py <clone root> <temporary directory>
"""
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
E = "metrix/e1-v1/"


def rw(root, rel, fn):
    p = os.path.join(root, E + rel)
    d = json.load(open(p, encoding="utf-8"))
    fn(d)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1, sort_keys=True)


def run(root):
    r = subprocess.run([sys.executable, "-I", os.path.join(HERE, "termination_check_c2r2.py"), root],
                       capture_output=True, text=True)
    return r.returncode, r.stdout


def copy_of(clone, tmp, name):
    d = os.path.join(tmp, name)
    shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(clone, d, symlinks=True)
    return d


def exp_record(root, part):
    d = os.path.join(root, E + "results")
    return "results/" + next(x for x in sorted(os.listdir(d)) if x.startswith("experiment_record_%s_" % part))


def main(clone, tmp):
    os.makedirs(tmp, exist_ok=True)
    bad = []
    # ------------------------------------------------------------------ copy A
    a = copy_of(clone, tmp, "mutA")
    def m1(d):
        q = d["units"]["d2"][0]
        q["answer_index"] = (q["answer_index"] + 1) % 4
    rw(a, "results/test_details/N.json", m1)
    removed = {}
    def m3(d):
        removed["path"] = d["template"]["Actual"]["records_written"].pop(0)
    rw(a, exp_record(a, "steps1-9"), m3)
    rw(a, exp_record(a, "steps10-12"), lambda d: d["template"]["Stop Conditions"].__setitem__(
        "stop", {"code": "ST10", "status": "BLOCKED", "message": "planted by the data-auditor", "step": 10}))
    rc, out = run(a)
    mm = [ln for ln in out.splitlines() if ln.startswith("  MISMATCH:")]
    expect = {"M1 TEST D2 answer_index changed -> row correctness": "results/test_details/N.json:units/d2/0/correct",
              "M1 -> TEST summary Acc_D2 of N": "summaries/N/acc_d2",
              "M3 records_written path removed (steps 1-9)": "steps1-9",
              "M4 stop planted (steps 10-12)": "Stop Conditions/stop"}
    print("copy A: termination_check_c2r2 exit %d, %d mismatches (removed records_written path: %s)" % (
        rc, len(mm), removed.get("path")))
    for k, pat in expect.items():
        hits = [ln for ln in mm if pat in ln and (not k.startswith("M3") or "records_written" in ln)]
        print("  [%s] %s (%s)%s" % ("detected" if hits else "NOT DETECTED", k, pat, ("\n      " + hits[0][:260]) if hits else ""))
        bad += [] if hits else [k]
    bad += ["copy A exit 0"] if rc == 0 else []
    # ------------------------------------------------------------------ copy B
    b = copy_of(clone, tmp, "mutB")
    rw(b, "results/test_details/N.json", lambda d: d["units"]["d2"][1].pop("answer_index"))
    rc, out = run(b)
    mm = [ln for ln in out.splitlines() if ln.startswith("  MISMATCH:")]
    hit1 = [ln for ln in mm if "rows without a valid answer_index" in ln and "test_details/N.json" in ln]
    hit2 = [ln for ln in out.splitlines() if ln.startswith("D2 rows")]
    print("copy B: termination_check_c2r2 exit %d, %d mismatches" % (rc, len(mm)))
    print("  [%s] M2 answer_index removed -> the file's count of rows without a valid index is 1 (expected 0)%s" % (
        "detected" if hit1 else "NOT DETECTED", ("\n      " + hit1[0][:260]) if hit1 else ""))
    print("      " + (hit2[0] if hit2 else "(no D2 rows line)"))
    stopped = [ln for ln in mm if "recomputation stopped" in ln]
    print("      the recomputation stops at the first use of that row's correctness (never the flag): %s" % (
        stopped[0][:240] if stopped else "no"))
    bad += [] if (hit1 and rc != 0) else ["M2"]
    # ------------------------------------------------------------------ copy C
    c = copy_of(clone, tmp, "mutC")
    def m5(d):
        q = d["units"]["d2"][2]
        s = q["scores"]
        top = max(range(4), key=lambda i: s[i])
        q["answer_index"] = top if not q["correct"] else (top + 1) % 4
        q["correct"] = not q["correct"]
    rw(c, "results/test_details/N.json", m5)
    rc, out = run(c)
    mm = [ln for ln in out.splitlines() if ln.startswith("  MISMATCH:")]
    row = [ln for ln in mm if "test_details/N.json:units/d2/2" in ln]
    summ = [ln for ln in mm if "summaries/N/acc_d2" in ln or "units/N/sha256" in ln]
    print("copy C: termination_check_c2r2 exit %d, %d mismatches; row 2 itself consistent (no row mismatch): %s" % (
        rc, len(mm), not row))
    print("  [%s] M5 consistent TEST D2 change -> summary / file hash%s" % (
        "detected" if summ else "NOT DETECTED", "".join("\n      " + ln[:260] for ln in summ[:3])))
    bad += [] if (summ and not row and rc != 0) else ["M5"]
    print("\nRESULT sensitivity of the new checks:", "PASS (every planted change reported)" if not bad else "FAIL %s" % bad)
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
