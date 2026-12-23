"""The Executor's own completeness check before termination (protocol v1 section 14, section 10 step 13;
Implementation Task Order V1.0 section 5, termination: "供 data-auditor 之外的自检").

For every entry of DATA_MANIFEST.json reported_values: every file it names exists in the results checked and every
field it names is a top-level key of that JSON file. Patterns: results/runs/<run>.json is one file per run of the
plan (train.run_plan); results/experiment_record_*.json are the two experiment records (protocol 14: "写两份");
"A and B" names two paths, a directory path must be a non-empty directory; audit/termination_check.* is the
data-auditor's file (written after this self-check: reported as pending unless include_auditor). The recomputation
of the values themselves is the data-auditor's (protocol 14 (2)); this module only checks presence. With TEST
details, every D2 row must carry the index (0-3) of the correct option and the 4 letter scores (Review Gate ruling on
stage C, 2026-11-29, item 2; V1-I30), so that D2 correctness can be recomputed.

Early stop (Review Gate ruling on stage C, 2026-11-29, item 4, IC-74; V1-I33): when a committed experiment record
names a stop (its "Stop Conditions" hold a stop with the step it happened in), the formal run ended before step 12
and the values required are those of the executed steps: (a) the working tree is clean and HEAD is the remote branch's
latest commit (testgate.check_checkout); (b) every reported_values file of a step before the stop step, and every
record the stopped commands wrote ("records_written" of their "Actual"), exists with its fields; (c) every other file
is listed as NOT_PRODUCED with the stop step, code and status, and whether its step is the stop step (partially
executed: the stopped command wrote no such record) or a step not executed. The conclusion is PASS_EARLY_STOP when (a)
and (b) hold, otherwise FAIL. The ruling covers a run that ended because of a stop condition: a recorded stop without
a stop code (a crash, or a refusal without a code) is not one, so it fails the check (FAIL, the reason named; the Owner
decides). A run without a stop is checked as before (PASS / FAIL); (a) is also checked then when `root` is a git
working tree (a copy of the tree, as in the smoke drill, is not).

  python -m metrix_e1v1.termination check [--root DIR] [--include-auditor]
      prints "termination-check result: PASS / PASS_EARLY_STOP / FAIL", then RESULT: PASS (PASS or PASS_EARLY_STOP)
      or RESULT: FAIL
`root` is the repository (or a copy of its metrix/e1-v1/ tree, as in the smoke drill) whose results are checked.

New module.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

from . import contract as C
from . import frozen as FZ
from . import record as R
from . import testgate as TG
from . import train as T
from ._cli import run_guarded
from .errors import ProtocolStop

AUDITOR_PREFIX = FZ.V1_REL + "/audit/termination_check."
PASS_EARLY_STOP, NOT_PRODUCED = "PASS_EARLY_STOP", "NOT_PRODUCED"
RES = R.RESULTS_REL
EXPERIMENT_PATTERN = RES + "/experiment_record_*.json"
# Protocol section 10: the step that writes each reported results file (V1-I33). Run records by their method: Z0 and
# P+ in step 4, F, S and Y in step 6, L and A in step 8. The two experiment records: steps 1-9 and steps 10-12.
STEP_OF_FILE = {"step1_record.json": 1, "preflight_record.json": 2, "n_dev_record.json": 3, "gate_d_record.json": 4,
                "margin_record.json": 5, "gate0_record.json": 7, "selection_freeze_record.json": 9,
                "st10_record.json": 10, "test_evaluation_result.json": 11, "test_details/": 11}
STEP_OF_METHOD = {"Z0": 4, "P+": 4, "F": 6, "S": 6, "Y": 6, "L": 8, "A": 8}
SECOND_RECORD_STEP = 10       # the experiment record of steps 10-12 exists when a command of step 10 or later stopped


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


AUDITOR_COUNTS_VALUE = "TEST-part counts of the data-auditor (V1-I24)"


def auditor_counts_problems(root, st10_path):
    """V1-I24 (accepted by Review Gate, 2026-11-29, ruling on stage B item 1): with an ST10 record, the termination
    check reads both files -- the ST10 record (Executor's counts) and the data-auditor's audit/st10_test_counts.json --
    and requires the data-auditor's file to hold its L6 and L8 counts (D1, D2) for the TEST files the ST10 record
    names. Whether the counts agree is ST10's judgement at step 10 (testgate.st10_check), not repeated here."""
    rel = FZ.V1_REL + "/audit/st10_test_counts.json"
    aud = Path(root) / rel
    try:
        rec = json.loads(st10_path.read_text(encoding="utf-8"))
    except ValueError as err:
        return [{"value": AUDITOR_COUNTS_VALUE, "problem": "%s does not parse: %r" % (st10_path.name, err)}]
    if not aud.is_file():
        return [{"value": AUDITOR_COUNTS_VALUE, "problem": "file %s missing" % rel}]
    try:
        a = json.loads(aud.read_text(encoding="utf-8"))
    except ValueError as err:
        return [{"value": AUDITOR_COUNTS_VALUE, "problem": "%s does not parse: %r" % (rel, err)}]
    out = []
    if not isinstance(a, dict) or a.get("kind") != "st10_auditor_counts":
        return [{"value": AUDITOR_COUNTS_VALUE, "problem": "%s is not the data-auditor's counts file" % rel}]
    for c in ("L6", "L8"):
        v = a.get(c)
        if not (isinstance(v, dict) and sorted(v) == ["D1", "D2"] and all(type(x) is int for x in v.values())):
            out.append({"value": AUDITOR_COUNTS_VALUE, "problem": "%s: %s is not {D1, D2} integer counts" % (rel, c)})
    files = rec.get("files") if isinstance(rec, dict) else None
    if not isinstance(files, dict) or (a.get("general_test_sha256"), a.get("d2_test_sha256")) != (
            files.get("general_test.jsonl"), files.get("d2_test.jsonl")):
        out.append({"value": AUDITOR_COUNTS_VALUE, "problem": "%s counted other TEST files than the ST10 record names"
                    % rel})
    return out


def test_details_problems(root, letters):
    """Every D2 row of results/test_details/*.json carries the index of the correct option (an integer 0 .. letters-1)
    and `letters` letter scores (Review Gate ruling on stage C, item 2; V1-I30)."""
    out = []
    d = Path(root) / RES / "test_details"
    for p in sorted(d.glob("*.json")) if d.is_dir() else []:
        try:
            rec = json.loads(p.read_text(encoding="utf-8"))
        except ValueError as err:
            out.append({"value": "TEST per-unit values", "problem": "%s does not parse: %r" % (p.name, err)})
            continue
        units = rec.get("units") if isinstance(rec, dict) else None
        rows = units.get("d2") if isinstance(units, dict) else None
        if rows is None:
            continue
        bad = [i for i, x in enumerate(rows) if not (
            isinstance(x, dict) and type(x.get("answer_index")) is int and 0 <= x["answer_index"] < letters
            and isinstance(x.get("scores"), list) and len(x["scores"]) == letters)]
        if bad:
            out.append({"value": "TEST per-unit values", "problem": "%s: %d D2 rows without the correct option's index "
                        "or the %d letter scores (first row %d)" % (p.name, len(bad), letters, bad[0])})
    return out


def git_state(fz, root):
    """(a) of V1-I33: (checked, problems). Checked when `root` is the top level of a git working tree: the working tree
    is clean (no change, no untracked file) and HEAD is the remote branch's latest commit (testgate.check_checkout,
    which fetches)."""
    top = subprocess.run(["git", "-C", str(root), "rev-parse", "--show-toplevel"], capture_output=True, text=True,
                         check=False)
    if top.returncode != 0 or Path(top.stdout.strip()).resolve() != Path(root).resolve():
        return False, []
    out = []
    st = subprocess.run(["git", "-C", str(root), "status", "--porcelain", "--untracked-files=all"], capture_output=True,
                        text=True, check=False)
    if st.returncode != 0 or st.stdout.strip():
        lines = st.stdout.splitlines()
        out.append({"value": "(a) working tree", "problem": "the working tree is not clean (%d paths, first %r)" % (
            len(lines), lines[:3]) if st.returncode == 0 else "git status failed: %s" % st.stderr.strip()})
    try:
        TG.check_checkout(fz, root)
    except ProtocolStop as e:
        out.append({"value": "(a) pushed", "problem": str(e)})
    return True, out


def experiment_stops(root):
    """The committed experiment records of `root`: [{file, stop (a dict or None), actual (a dict)}] (V1-I33)."""
    out = []
    d = Path(root) / RES
    for p in sorted(d.glob("experiment_record_*.json")) if d.is_dir() else []:
        try:
            rec = json.loads(p.read_text(encoding="utf-8"))
        except ValueError:
            continue                    # reported as a problem by the presence check
        tpl = rec.get("template") if isinstance(rec, dict) else None
        tpl = tpl if isinstance(tpl, dict) else {}
        sc, act = tpl.get("Stop Conditions"), tpl.get("Actual")
        stop = sc.get("stop") if isinstance(sc, dict) else None
        out.append({"file": p.relative_to(root).as_posix(), "stop": stop if isinstance(stop, dict) else None,
                    "actual": act if isinstance(act, dict) else {}})
    return out


def step_of(rel, plan):
    """The protocol section 10 step that writes a reported results file (STEP_OF_FILE, STEP_OF_METHOD)."""
    name = rel[len(RES) + 1:]
    if name.startswith("runs/"):
        run = name[len("runs/"):-len(".json")]
        return STEP_OF_METHOD[next(s.method for s in plan if s.name == run)]
    return STEP_OF_FILE[name]


def early_stop(records):
    """The early stop of V1-I33 from the experiment records: None when no record names a stop; otherwise {step, code,
    status, message, file, written, problems}: the earliest stop step, the records the commands wrote."""
    stops = [x for x in records if x["stop"] is not None]
    if not stops:
        return None
    problems = [{"value": "early stop", "problem": "%s: the stop names no step" % x["file"]} for x in stops
                if type(x["stop"].get("step")) is not int]
    problems += [{"value": "early stop", "problem": "%s: the run ended with a stop without a stop code (%s), not a stop "
                  "condition of protocol 13: the early-stop check of V1-I33 does not apply; report to the Owner" % (
                      x["file"], x["stop"].get("message"))} for x in stops if not x["stop"].get("code")]
    known = [x for x in stops if type(x["stop"].get("step")) is int]
    first = min(known, key=lambda x: x["stop"]["step"]) if known else stops[0]
    written = set()
    for x in records:
        w = x["actual"].get("records_written", [])
        if not (isinstance(w, list) and all(isinstance(v, str) for v in w)):
            problems.append({"value": "early stop", "problem": "%s: records_written is not a list of paths" % x["file"]})
            continue
        written |= set(w)
    return {"step": first["stop"].get("step") if known else None, "code": first["stop"].get("code"),
            "status": first["stop"].get("status"), "message": first["stop"].get("message"), "file": first["file"],
            "written": written, "problems": problems}


def _required(rel, kind, plan, stop):
    """Whether an early stop requires a reported file: its step is before the stop step, or a command wrote it."""
    if stop["step"] is None:
        return True
    if kind == "dir":
        return step_of(rel, plan) < stop["step"] or any(w.startswith(rel) for w in stop["written"])
    return step_of(rel, plan) < stop["step"] or rel in stop["written"]


def check(fz, root, include_auditor=False):
    """Returns {"result": PASS / PASS_EARLY_STOP / FAIL, "problems": [...], "pending": [...], "checked": [[file,
    fields]], "not_produced": [...], "early_stop": None or {step, code, status, message, file}, "git_checked": bool}."""
    root = Path(root)
    contract = C.load(fz)
    plan = T.run_plan(contract)
    stop = early_stop(experiment_stops(root))
    problems, pending, checked, not_produced = [], [], [], []
    git_checked, git_problems = git_state(fz, root)
    problems += git_problems
    if stop is not None:
        problems += stop["problems"]
        if not git_checked:
            problems.append({"value": "(a)", "problem": "%s is not the top level of a git working tree: (a) cannot be "
                                                        "checked" % root})

    def gone(value, rel, step):
        at_stop = step == stop["step"]
        not_produced.append({"value": value, "file": rel, "status": NOT_PRODUCED, "step": step,
                             "stop_step": stop["step"], "stop_code": stop["code"], "stop_status": stop["status"],
                             "reason": ("the stop step (partially executed): the stopped command wrote no such record"
                                        if at_stop else "step %s not executed" % step)})

    for e in R.reported_entries(fz):
        is_auditor = any(f.startswith(AUDITOR_PREFIX) for f in e["files"])
        if is_auditor and not include_auditor:
            pending.append({"value": e["value"], "files": e["files"], "reason": "written by the data-auditor after this "
                                                                                "self-check"})
            continue
        targets = []
        for pat in e["files"]:
            if stop is not None and pat == EXPERIMENT_PATTERN:
                files, _ = _files(pat, root, plan)
                want = 2 if stop["step"] is None or stop["step"] >= SECOND_RECORD_STEP else 1
                if len(files) < want:
                    problems.append({"value": e["value"], "problem": "%d files %s, %d expected for a stop at step %s"
                                     % (len(files), pat, want, stop["step"])})
                if want == 1:
                    gone(e["value"], "%s (the record of steps 10-12)" % pat, SECOND_RECORD_STEP)
                targets += files
                continue
            files, problem = _files(pat, root, plan)
            if problem:
                problems.append({"value": e["value"], "problem": problem})
            if stop is not None and not is_auditor:
                kept = []
                for rel, kind in files:
                    if _required(rel, kind, plan, stop) or (root / rel).exists():
                        kept.append((rel, kind))
                    else:
                        gone(e["value"], rel, step_of(rel, plan))
                files = kept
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
    if st10.is_file():
        problems += auditor_counts_problems(root, st10)
    problems += test_details_problems(root, len(contract.evaluation.d2_letters))
    ok = PASS_EARLY_STOP if stop is not None else "PASS"
    early = None if stop is None else {k: stop[k] for k in ("step", "code", "status", "message", "file")}
    return {"result": ok if not problems else "FAIL", "problems": problems, "pending": pending, "checked": checked,
            "not_produced": not_produced, "early_stop": early, "git_checked": git_checked}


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
    if out["early_stop"]:
        s = out["early_stop"]
        print("early stop: step %s, stop code %s, status %s (%s): %s" % (s["step"], s["code"], s["status"], s["file"],
                                                                         s["message"]))
    for p in out["not_produced"]:
        print("%s: %s (%s): %s; stopped at step %s, stop code %s, status %s" % (
            NOT_PRODUCED, p["file"], p["value"][:60], p["reason"], p["stop_step"], p["stop_code"], p["stop_status"]))
    print("(a) working tree clean and pushed: %s" % ("checked" if out["git_checked"] else "not checked (not a git "
                                                                                          "working tree)"))
    for p in out["problems"]:
        print("PROBLEM: %s: %s" % (p["value"][:60], p["problem"]))
    print("termination-check result: %s" % out["result"])
    print("RESULT: %s" % ("PASS" if out["result"] in ("PASS", PASS_EARLY_STOP) else "FAIL"))
    sys.exit(0 if out["result"] in ("PASS", PASS_EARLY_STOP) else 1)


if __name__ == "__main__":
    run_guarded(main)
