#!/usr/bin/env python3
"""data-auditor, stage D patch (staged tree fcd54380), round 1, supplement to request item 5 (run BEFORE the drill clone;
it reads aborted/ through git objects): the numbers RUNBOOK_A100_V1.md (review tree) states for the preflight's extra
GPU time (ruling item 4: "RUNBOOK 写明这一步预计多用的 GPU 时间"), recomputed by the auditor from HEAD's
aborted/run_20261202T062544Z/preflight_record.json with the ST11 formula of protocol section 12 (E = G + 26 t_load +
2880 (t_F + t_L + t_A) + 3150 t_F + 107 t_ev + 45 t_save + 61 t_reload + 46 x 1.26 t_ev + 9 x 0.53 t_ev, in hours;
bound 0.875 x 9 h). Nothing of the Executor's code is used.
Usage: id_5b_runbook_numbers.py <repo root>
"""
import json
import subprocess
import sys

AB = "metrix/e1-v1/aborted/run_20261202T062544Z/preflight_record.json"
TREE = "fcd54380d458c996694a2fe3fc44205e7bb73230"


def main(repo):
    rec = json.loads(subprocess.run(["git", "-C", repo, "cat-file", "blob", "HEAD:" + AB], capture_output=True,
                                    check=True).stdout)
    p = rec["preflight"]
    ms = p["measured_seconds"]
    print("aborted run's measured_seconds:", ms)
    coef = [(1.0, "G"), (26.0, "t_load"), (2880.0, "t_F"), (2880.0, "t_L"), (2880.0, "t_A"), (3150.0, "t_F"),
            (107.0, "t_ev"), (45.0, "t_save"), (61.0, "t_reload"), (46 * 1.26, "t_ev"), (9 * 0.53, "t_ev")]
    e = sum(c * ms[k] for c, k in coef) / 3600.0
    print("E recomputed %.4f h; recorded estimate_hours %.4f h; bound %.4f h" % (e, p["estimate_hours"], 0.875 * 9))
    extra = 3 * ms["t_ev"]
    e2 = e + extra / 3600.0
    print("three in-training DEV evaluations ~ 3 x t_ev = %.1f s = %.3f h; E with them in G = %.3f h; margin to the "
          "bound %.3f h" % (extra, extra / 3600.0, e2, 0.875 * 9 - e2))
    rb = subprocess.run(["git", "-C", repo, "show", "%s:metrix/e1-v1/RUNBOOK_A100_V1.md" % TREE], capture_output=True,
                        text=True, check=True).stdout
    claims = ["t_ev = 122.6 秒", "约 368 秒 ≈ 0.10 小时", "E = 7.595 小时", "约为 7.70 小时", "余量约 0.17 小时"]
    ok = [c in rb for c in claims]
    print("RUNBOOK claims present: %s" % dict(zip(claims, ok)))
    good = (all(ok) and round(ms["t_ev"], 1) == 122.6 and round(e, 3) == 7.595 and round(extra) == 368
            and round(e2, 2) == 7.70 and abs(p["estimate_hours"] - e) < 1e-9)
    print("note: the margin is %.3f h; the RUNBOOK's 'about 0.17 h' is the truncation of it" % (0.875 * 9 - e2))
    print("RESULT RUNBOOK numbers:", "consistent" if good else "INCONSISTENT")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
