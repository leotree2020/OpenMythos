#!/usr/bin/env python3
"""data-auditor, stage C second work commit, round 2, item 3 (supplement, run after ic_w2r2_run_all.sh): the refusal
flags recorded in the drill clone's smoke report against pipeline.refusal_reason (OBJECT UNDER TEST) applied to the
stored outputs, and against the auditor's own reading of the stored outputs.

smoke_refusals calls refusal_reason on the complete stdout / stderr and stores stdout (test-evaluate: its last 4000
characters) and the last 4000 characters of stderr. When the stored text still holds the whole refusal (the traceback
header, the final exception line, the RESULT line), refusal_reason on the stored text must give the recorded flag,
reason and exception. The auditor's own reading: exit code != 0, the last stdout line RESULT: FAIL, the final
non-indented line of the last traceback (if any) names one of the refusal classes, the recorded reason occurs in the
stored text. Reads only the clone (and imports pipeline from the review repository as the object under test).
Usage: ic_w2r2_3d_stored.py <repo root> <clone root>
"""
import json
import os
import sys

REPO, CLONE = sys.argv[1], sys.argv[2]
sys.path.insert(0, os.path.join(REPO, "metrix/e1-v1/src"))
from metrix_e1v1 import pipeline as P  # noqa: E402  (object under test)

OWN_CLASSES = {"ImplementationFail", "ProtocolStop", "ApprovalRefused"}


def own_reading(rc, out, err, reason):
    i = err.rfind("Traceback (most recent call last):")
    cls = None
    if i >= 0:
        tail = [ln for ln in err[i:].splitlines()[1:] if ln and not ln[0].isspace()]
        cls = tail[0].split(":", 1)[0].rsplit(".", 1)[-1] if tail else "?"
    ok = rc != 0 and out.rstrip().splitlines()[-1] == "RESULT: FAIL" and (cls is None or cls in OWN_CLASSES) \
        and bool(reason) and reason in out + "\n" + err
    return ok, cls


def main():
    rep = json.load(open(os.path.join(CLONE, "metrix/e1-v1/smoke/smoke_report.json"), encoding="utf-8"))
    bad = []
    for k in ("test_generator", "test_evaluate_command"):
        v = rep["refusals"][k]
        rc, out, err = v["returncode"], v["stdout"], v["stderr"]
        got, why = P.refusal_reason(rc, out, err)
        mine, cls = own_reading(rc, out, err, v["reason"])
        extra = (not v.get("out_exists")) if k == "test_generator" else (
            v["results_status_before"] == v["results_status_after"] == "")
        print("%s: stored stdout %d chars, stderr %d chars" % (k, len(out), len(err)))
        print("  recorded: refused %s, reason %r, exception %r" % (v["refused"], v["reason"], v["exception"]))
        print("  refusal_reason on the stored text: refused %s, reason %r, exception %r" % (got, why["reason"], why["exception"]))
        print("  auditor's reading of the stored text: refusal %s (final exception class %r); %s" % (
            mine, cls, "--out not created" if k == "test_generator" else "results/ status unchanged and empty"))
        same = (got and extra) == v["refused"] and why["reason"] == v["reason"] and why["exception"] == v["exception"]
        print("  -> recorded flag, reason and exception reproduced from the stored text: %s; auditor agrees: %s" % (
            same, mine and extra and v["refused"]))
        if not same or not (mine and extra and v["refused"]):
            bad.append(k)
    print("\nRESULT stored refusals: 2 checked, %d not reproduced %s" % (len(bad), bad or ""))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
