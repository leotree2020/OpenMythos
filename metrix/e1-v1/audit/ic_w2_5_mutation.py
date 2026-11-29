#!/usr/bin/env python3
"""data-auditor, stage C second work commit, round 1: sensitivity of the data-auditor's own checks (not of the
Executor's code). Copies of the drill clone are made in a temporary directory, known changes are planted, and
termination_check.py / ic_w2_2_synthetic.py (run as subprocesses with python -I) must report each planted change.
Usage: ic_w2_5_mutation.py <clone root> <temporary directory>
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


def run(script, root):
    r = subprocess.run([sys.executable, "-I", os.path.join(HERE, script), root], capture_output=True, text=True)
    return r.returncode, r.stdout


def flip_to_correct(d):
    """F-seed202 at d0: make the first wrongly answered DEV question correct, consistently in all its unit fields."""
    u = d["dose_points"][6]["units"]
    for q in u["qa"]:
        if not q["correct"]:
            ai = q["answer_index"]
            s = q["scores"]
            s[ai] = max(s) + 1.0
            q["correct"], q["prediction"] = True, ai
            srt = sorted(s, reverse=True)
            q["top2_gap"] = srt[0] - srt[1]
            fid = q["fact_id"]
            rows = [x for x in u["qa"] if x["fact_id"] == fid]
            from fractions import Fraction
            u["scores"][fid] = str(Fraction(sum(x["correct"] for x in rows), len(rows)))
            u["all_correct"][fid] = "1" if all(x["correct"] for x in rows) else "0"
            return fid


def main(clone, tmp):
    os.makedirs(tmp, exist_ok=True)
    bad = []
    # ------------------------------------------------------------------ copy A: eight planted changes
    a = os.path.join(tmp, "mutA")
    shutil.rmtree(a, ignore_errors=True)
    shutil.copytree(clone, a)
    rw(a, "results/gate_d_record.json", lambda d: d["p_plus"]["metrics"]["D1-diff"]["101"].__setitem__(
        "ci_low", d["p_plus"]["metrics"]["D1-diff"]["101"]["ci_low"] + 1e-9))
    rw(a, "results/runs/L-seed202.json", lambda d: d["dose_points"][3]["summary"].__setitem__("acc_unread", "1/4"))
    rw(a, "results/selection_freeze_record.json", lambda d: d.pop("g_d5"))
    rw(a, "results/runs/A-seed303.json", lambda d: d["dose_points"][2]["units"]["qa"][0].__setitem__(
        "correct", not d["dose_points"][2]["units"]["qa"][0]["correct"]))
    rw(a, "results/test_details/Y-seed202.json", lambda d: d["units"]["em"][0].__setitem__("em", not d["units"]["em"][0]["em"]))
    rw(a, "results/margin_record.json", lambda d: d["margin"]["m"].__setitem__("D2", 0.5))
    holder = {}
    rw(a, "results/runs/F-seed202.json", lambda d: holder.__setitem__("fid", flip_to_correct(d)))
    rw(a, "results/n_dev_record.json", lambda d: d["units"]["d1"][0].__setitem__("nll", d["units"]["d1"][0]["nll"] + 1e-6))
    rc, out = run("termination_check.py", a)
    mm = [ln for ln in out.splitlines() if ln.startswith("  MISMATCH:")]
    ms = [ln for ln in out.splitlines() if ln.startswith("  MISSING:")]
    expect = {
        "M1 P+ CI + 1e-9": "gate_d_record.json:p_plus/metrics/D1-diff/101/ci_low",
        "M2 summary fraction": "runs/L-seed202.json:dose_points/3/summary/acc_unread",
        "M4 unit correct flag": "runs/A-seed303.json:dose_points/2/units/qa/0/correct",
        "M5 TEST EM flag": "summaries/Y-seed202/em_learned",
        "M6 margin": "margin_record.json:margin/m/D2",
        "M7 consistent unit change -> F-N:202 (Gate 0 comparison)": "gate0_record.json:comparisons/F-N:202/point",
        "M7 consistent unit change -> run summary": "runs/F-seed202.json:dose_points/6/summary/acq",
        "M8 N window NLL + 1e-6 -> N level": "n_dev_record.json:summary/levels/D1-all",
        "M8 N window NLL + 1e-6 -> sigma_N / P+ point": "gate_d_record.json:p_plus/metrics/D1-all/101/point",
    }
    print("copy A: termination_check exit %d, %d mismatches, %d missing" % (rc, len(mm), len(ms)))
    for k, pat in expect.items():
        hit = any(pat in ln for ln in mm)
        print("  [%s] %s (%s)" % ("detected" if hit else "NOT DETECTED", k, pat))
        bad += [] if hit else [k]
    hit = any("g_d5" in ln for ln in ms)
    print("  [%s] M3 deleted field g_d5 (missing in the reported_values list check)" % ("detected" if hit else "NOT DETECTED"))
    bad += [] if hit else ["M3"]
    if rc == 0:
        bad.append("copy A exit 0")
    # ------------------------------------------------------------------ copy B: a missing TEST details file
    b = os.path.join(tmp, "mutB")
    shutil.rmtree(b, ignore_errors=True)
    shutil.copytree(clone, b)
    os.remove(os.path.join(b, E + "results/test_details/S-seed101.json"))
    rc, out = run("termination_check.py", b)
    hit = rc != 0 and ("stopped" in out or "S-seed101" in out)
    print("copy B (test_details/S-seed101.json removed): exit %d, %s" % (rc, "detected" if hit else "NOT DETECTED"))
    print("  " + "\n  ".join(ln for ln in out.splitlines() if "stopped" in ln or ln.startswith("TERMINATION"))[:600])
    bad += [] if hit else ["copy B"]
    # ------------------------------------------------------------------ copy C: the designed run
    c = os.path.join(tmp, "mutC")
    shutil.rmtree(c, ignore_errors=True)
    shutil.copytree(clone, c)
    rel = "smoke/synthetic_gate_m.json"
    rw(c, rel, lambda d: d["inputs"]["acquisitions"]["F"]["101"].__setitem__(3, "3/4"))
    rw(c, rel, lambda d: d["outputs"]["test_comparisons"]["comparisons"]["A-F:TEST:D1-diff:0.80"].__setitem__("word", "inferior"))
    rc, out = run("ic_w2_2_synthetic.py", c)
    mm = [ln for ln in out.splitlines() if ln.startswith("  MISMATCH:")]
    h1 = any("outputs/iso/F/0.70/seeds/101" in ln for ln in mm)
    h2 = any("test_comparisons/comparisons/A-F:TEST:D1-diff:0.80/word" in ln for ln in mm)
    print("copy C (designed run): exit %d, %d mismatches; changed input acquisition detected: %s; changed word detected: %s"
          % (rc, len(mm), h1, h2))
    bad += [] if (h1 and h2 and rc != 0) else ["copy C"]
    print("\nRESULT sensitivity:", "PASS (every planted change reported)" if not bad else "FAIL %s" % bad)
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
