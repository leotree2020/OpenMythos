"""The Executor's own completeness check before termination (protocol v1 section 14, section 10 step 13;
Implementation Task Order V1.0 section 5, termination: "供 data-auditor 之外的自检").

For every entry of DATA_MANIFEST.json reported_values: every file it names exists in the results checked and every
field it names is a top-level key of that JSON file. Patterns: results/runs/<run>.json is one file per run of the
plan (train.run_plan); results/experiment_record_*.json are the two experiment records (protocol 14: "写两份");
"A and B" names two paths, a directory path must be a non-empty directory; audit/termination_check.* is the
data-auditor's file (written after this self-check: reported as pending unless include_auditor). The recomputation
of the values themselves is the data-auditor's (protocol 14 (2)); this module only checks presence.

  python -m metrix_e1v1.termination check [--root DIR] [--include-auditor]   (RESULT: PASS / RESULT: FAIL)
`root` is the repository (or a copy of its metrix/e1-v1/ tree, as in the smoke drill) whose results are checked.

New module.
"""
import argparse
import json
import sys
from pathlib import Path

from . import contract as C
from . import frozen as FZ
from . import record as R
from . import train as T
from ._cli import run_guarded

AUDITOR_PREFIX = FZ.V1_REL + "/audit/termination_check."


def _files(pattern, root, plan):
    """The concrete files a reported_values pattern names: (list of (repository path, kind of check)), plus a
    problem when the pattern itself is not met."""
    if "<run>" in pattern:
        return [(pattern.replace("<run>", s.name), "json") for s in plan], None
    if "*" in pattern:
        d = Path(root) / Path(pattern).parent
        found = sorted(p.relative_to(root).as_posix() for p in d.glob(Path(pattern).name)) if d.is_dir() else []
        if pattern.startswith(AUDITOR_PREFIX):
            return [(f, "any") for f in found], (None if found else "no file %s" % pattern)
        want = 2
        return [(f, "json") for f in found], (None if len(found) >= want else "%d files %s, protocol 14 needs %d" % (
            len(found), pattern, want))
    if pattern.endswith("/"):
        return [(pattern, "dir")], None
    return [(pattern, "json")], None


def check(fz, root, include_auditor=False):
    """Returns {"result": PASS / FAIL, "problems": [...], "pending": [...], "checked": [[file, fields]]}."""
    root = Path(root)
    plan = T.run_plan(C.load(fz))
    problems, pending, checked = [], [], []
    for e in R.reported_entries(fz):
        is_auditor = any(f.startswith(AUDITOR_PREFIX) for f in e["files"])
        if is_auditor and not include_auditor:
            pending.append({"value": e["value"], "files": e["files"], "reason": "written by the data-auditor after this "
                                                                                "self-check"})
            continue
        targets = []
        for pat in e["files"]:
            files, problem = _files(pat, root, plan)
            if problem:
                problems.append({"value": e["value"], "problem": problem})
            targets += files
        for rel, kind in targets:
            p = root / rel
            if kind == "dir":
                if not p.is_dir() or not any(p.iterdir()):
                    problems.append({"value": e["value"], "problem": "directory %s missing or empty" % rel})
                continue
            if not p.is_file():
                problems.append({"value": e["value"], "problem": "file %s missing" % rel})
                continue
            if kind != "json":
                continue
            try:
                obj = json.loads(p.read_text(encoding="utf-8"))
            except ValueError as err:
                problems.append({"value": e["value"], "problem": "%s does not parse: %r" % (rel, err)})
                continue
            missing = [f for f in e["fields"] if not isinstance(obj, dict) or f not in obj]
            if missing:
                problems.append({"value": e["value"], "problem": "%s lacks the fields %s" % (rel, missing)})
            checked.append([rel, e["fields"]])
    st10 = root / R.RESULTS_REL / "st10_record.json"
    aud = root / FZ.V1_REL / "audit" / "st10_test_counts.json"
    if st10.is_file() and not aud.is_file():          # V1-I24: the data-auditor's TEST counts are in its own file
        problems.append({"value": "TEST-part counts of the data-auditor (V1-I24)",
                         "problem": "file %s missing" % aud.relative_to(root).as_posix()})
    return {"result": "PASS" if not problems else "FAIL", "problems": problems, "pending": pending, "checked": checked}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m metrix_e1v1.termination")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check")
    c.add_argument("--root", default=None)
    c.add_argument("--include-auditor", action="store_true")
    a = ap.parse_args(argv)
    fz = FZ.load()
    out = check(fz, a.root or fz.repo_root, a.include_auditor)
    for rel, fields in out["checked"]:
        print("present: %s %s" % (rel, fields))
    for p in out["pending"]:
        print("pending: %s (%s)" % (p["files"], p["reason"]))
    for p in out["problems"]:
        print("PROBLEM: %s: %s" % (p["value"][:60], p["problem"]))
    print("RESULT: %s" % out["result"])
    sys.exit(0 if out["result"] == "PASS" else 1)


if __name__ == "__main__":
    run_guarded(main)
