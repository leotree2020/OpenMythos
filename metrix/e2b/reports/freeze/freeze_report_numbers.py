#!/usr/bin/env python3
"""Numbers of the E2B freeze report that the frozen files do not state (code-reviewer round 2, MINOR 3, 4, 6;
registered, not fixed): all are inferences from frozen values and recorded timings, none is a measurement of E2B.

1. the exact margin 0.875 x H - (upper with both check times x 1.15), from ARM_SPACE.json compute (counts, constants);
2. segment T with both check times x 1.15 (the counts of e2b_ruling_numbers.py: E2's trial content + 35 per-step checks);
3. the upper bound and the margin if the F and A training-step times are SB2's means instead of E2's preflight;
4. the per-step check time that alone brings the formal ST11 estimate to its bound (the preflight substitutes its
   measured values, the larger of F and A for each check kind: protocol 11.2 ST11), and how often SB2's 152 target-batch
   checks reach it; 1 - (1 - k/152)^2 for the larger of two draws (an inference: draws treated as independent).
Run from the repository root: python3 -I metrix/e2b/reports/freeze/freeze_report_numbers.py
"""
import json
from fractions import Fraction as Fr

arm = json.load(open("metrix/e2b/ARM_SPACE.json", encoding="utf-8"))
sb2 = json.load(open("metrix/sandbox/sb2/results/sb2_result.json", encoding="utf-8"))
comp = arm["compute"]
c = {k: v for k, v in comp["constants_seconds"].items() if k != "source"}
kappa = comp["kappa_rag"]
H = arm["gpu"]["H_hours"]
BOUND = 0.875 * H
assert comp["test_ratio"] == 1.26 and comp["rag_test_ratio"] == "1.5 x kappa"


def seconds(n, c, factor=1.0):
    unit = {"G": c["G"], "load": c["t_load"], "reload": c["t_reload"], "save": c["t_save"], "F": c["t_F"],
            "A": c["t_A"], "coarse": factor * c["t_coarse"], "fine": factor * c["t_fine"], "ev": c["t_ev"],
            "rag_dev": kappa * c["t_ev"], "test": 1.26 * c["t_ev"], "rag_test": 1.5 * kappa * c["t_ev"]}
    return sum(v * unit[k] for k, v in n.items())


n = comp["upper_counts"]
print("constants (ARM_SPACE.json compute.constants_seconds):", json.dumps(c))
print("upper counts (ARM_SPACE.json compute.upper_counts):", json.dumps(n))
up = seconds(n, c) / 3600
up15 = seconds(n, c, 1.15) / 3600
print("\n1. upper %.6f h (frozen %s); both check times x 1.15: %.6f h (frozen %s)" % (
    up, comp["upper_hours"]["total"], up15, comp["upper_hours_checks_x_1_15"]["total"]))
print("   margin = 0.875 x %s - %.6f = %.6f h = %.1f s (frozen %s)" % (H, up15, BOUND - up15, (BOUND - up15) * 3600,
                                                                  comp["margin_hours"]["checks_x_1_15"]))
print("   margin with the constants as measured (factor 1): %.6f h (frozen %s)" % (BOUND - up,
                                                                                  comp["margin_hours"]["measured"]))

trial = {"load": 5, "F": 7 * 12, "A": 2 * 12, "coarse": 16, "save": 3, "reload": 7, "ev": 3, "rag_dev": 1, "test": 1,
         "fine": 7 * 5}
print("\n2. segment T counts (audit/e2b_ruling_numbers.py: E2's trial content + 35 per-step checks):", json.dumps(trial))
print("   segment T %.4f h (frozen %s); both check times x 1.15: %.4f h; limit 0.5 h" % (
    seconds(trial, c) / 3600, comp["trial_hours"], seconds(trial, c, 1.15) / 3600))

st = sb2["summary"]["step_seconds"] if "summary" in sb2 else None
if st is None:
    for v in sb2.values():
        if isinstance(v, dict) and "step_seconds" in v:
            st = v["step_seconds"]
cs = None
for v in sb2.values():
    if isinstance(v, dict) and "check_seconds" in v:
        cs = v["check_seconds"]
c_sb2 = dict(c, t_F=st["F"]["mean"], t_A=st["A"]["mean"])
print("\n3. SB2 training-step means (sb2_result.json step_seconds): F %.6f s (n %d), A %.6f s (n %d); ratio to the "
      "frozen t_F, t_A: %.3f, %.3f" % (st["F"]["mean"], st["F"]["n"], st["A"]["mean"], st["A"]["n"],
                                       st["F"]["mean"] / c["t_F"], st["A"]["mean"] / c["t_A"]))
up_s, up15_s = seconds(n, c_sb2) / 3600, seconds(n, c_sb2, 1.15) / 3600
print("   with them: upper %.4f h (+%.4f h); both check times x 1.15: %.4f h; margin (x 1.15) %.4f h; to the bound "
      "(factor 1) %.4f h" % (up_s, up_s - up, up15_s, BOUND - up15_s, BOUND - up_s))

tgt = sorted(ch["seconds"] for r in sb2["runs"] for ch in r["checks"] if ch["kind"] == "check_target")
assert len(tgt) == cs["check_target"]["n"] == 152, len(tgt)
print("\n4. ST11 (formal: the preflight's measured values in the section 13 formula; bound %.1f h)" % BOUND)
for label, cc in (("E2 preflight step times", c), ("SB2 step-time means", c_sb2)):
    base = seconds(n, cc)
    x = cc["t_fine"] + (BOUND * 3600 - base) / n["fine"]
    k = sum(1 for t in tgt if t >= x)
    p = Fr(k, len(tgt))
    print("   %-24s: the per-step check time alone reaching the bound = %.3f s (other constants as frozen); SB2 "
          "target-batch checks >= it: %d of %d (%s); larger of two >= it: 1 - (1 - %d/%d)^2 = %.4f"
          % (label, x, k, len(tgt), [round(t, 3) for t in tgt if t >= x], k, len(tgt), 1 - float((1 - p) ** 2)))
xc = c["t_coarse"] + (BOUND * 3600 - seconds(n, c)) / n["coarse"]
print("   the coarse check time alone reaching the bound (E2 preflight step times): %.1f s (SB2 max %.3f s)" % (
    xc, cs["check_full"]["max"]))
print("   SB2 target-batch checks, the five largest (s):", [round(t, 3) for t in tgt[-5:]])
print("RESULT: DONE (inferences; not measurements of E2B)")
