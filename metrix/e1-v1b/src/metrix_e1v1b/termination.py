"""The Executor's own completeness check before termination (v1b protocol section 14, section 10 step 13; Implementation
Task Order V1.0 (E1-V1B) section 1.2 (j); "供 data-auditor 之外的自检").

For every entry of TARGET_SPACE.json reported_values: every file it names exists in the tree checked and every field it
names is a top-level key of that JSON file; so is a field an interpretation adds (record.ADDED_FIELDS: V1B-I19's
test_load_precheck of the ST10 record, the TEST memory pre-check values the entry's value names), whose layout is also
checked (record.test_load_problems). Patterns: results/runs/<run>.json is one file per training run of the plan
that has a run record (train.run_plan without the L selection, whose runs are in l_selection_record.json); a main run
that did not run is listed instead as NOT_RUN (section 10 c, ST21; from the selection freeze record and the experiment
records) or EXCLUDED (L, v1b 6.9); results/experiment_record_*.json are the experiment records (two, or one when the
run ended at step 9 or before); "A and B" names two paths and the fields are those of the record (the GPU clock and the
device ledger are whole files: presence only; field "whole file"); a directory path must be a non-empty directory;
audit/termination_check.* is the data-auditor's file (written after this self-check: reported as pending unless
include_auditor). The recomputation of the values themselves is the data-auditor's (protocol 14 (2)); this module only
checks presence. With TEST details, every D2 row must carry the index (0-3) of the correct option and the 4 letter
scores (V1-I30).

Early end (v1b 14; V1-I33 as v1b adopts it; V1B-I7, V1B-I16): (a) a committed experiment record names a stop with a
stop code (its "Stop Conditions" hold the stop and the step it happened in; ST21 and ST22 stop at step 9); (b) no stop,
no TEST record, and the Owner's decision not to approve TEST is pushed (approvals/<序号>_test_declined.md): the run
ended at step 9; (c) a method early end (v1b 10 c: a main seed NOT_REACHED at 0.80 ended its method; recorded as
early_stop.method_early_end of the selection freeze record and method_early_end of the experiment records' Actual):
the method's later seeds are NOT_RUN (none when its last seed ended it). Then the values required are those of the executed
steps: (i) the working tree is clean and HEAD is the remote branch's latest commit (testgate.check_checkout); (ii)
every reported_values file of a step before the stop step, and every record the stopped commands wrote
("records_written" of their "Actual"), exists with its fields; (iii) every other file is listed as NOT_PRODUCED with
the reason -- (a) the stop step, code and status, and whether its step is the stop step (partially executed) or a step
not executed; (b) "Owner 未批准 TEST" and the decision's path -- and every main seed that did not run as NOT_RUN with
its trigger. The conclusion is PASS_EARLY_STOP when (i) and (ii) hold, otherwise FAIL; PASS when steps 1-12 all ran, no
method ended early and no seed is NOT_RUN (L EXCLUDED is not an early end). A recorded stop without a stop code (a crash, or a refusal without
a code) is not one of the three cases: FAIL, the reason named, the Owner decides.

  python -m metrix_e1v1b.termination check [--root DIR] [--include-auditor]
      prints "termination-check result: PASS / PASS_EARLY_STOP / FAIL", then RESULT: PASS (PASS or PASS_EARLY_STOP)
      or RESULT: FAIL
`root` is the repository (or a copy of its tree, as in the smoke drill) whose results are checked.

Copied from metrix/e1-v1/src/metrix_e1v1/termination.py (commit a8de7a43; SUBMISSION_NOTE.md) and rewritten for the
v1b files, steps T and 7a, NOT_RUN, EXCLUDED and the cases (b), (c).
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

from . import approvals as AP
from . import contract as C
from . import frozen as FZ
from . import record as R
from . import testgate as TG
from . import train as T
from ._cli import run_guarded
from .errors import ApprovalRefused, ProtocolStop

AUDITOR_PREFIX = FZ.V1B_REL + "/audit/termination_check."
PASS_EARLY_STOP, NOT_PRODUCED, NOT_RUN, EXCLUDED = "PASS_EARLY_STOP", "NOT_PRODUCED", "NOT_RUN", "EXCLUDED"
RES = R.RESULTS_REL
TRIAL_REL = R.GPU_TRIAL_REL
EXPERIMENT_PATTERN = RES + "/experiment_record_*.json"
SELECTION_REL = RES + "/selection_freeze_record.json"
# v1b section 10: the step that writes each reported file (V1-I33), as a number for ordering: step T = 0, step 7a =
# 7.5. Run records by their method: Z0 and P+ in step 4, F@d0, S and Y in step 6, F, A, L in step 8. The GPU clock and
# the device ledger exist from the first GPU use (step 2; copied at every segment end and experiment record).
STEP_T, STEP_7A = 0, 7.5
STEP_OF_FILE = {"step1_record.json": 1, "preflight_record.json": 2, "n_dev_record.json": 3, "gate_d_record.json": 4,
                "margin_record.json": 5, "gate0_record.json": 7, "l_selection_record.json": STEP_7A,
                "selection_freeze_record.json": 9, "st10_record.json": 10, "test_evaluation_result.json": 11,
                "test_details/": 11, "gpu_clock.json": 2, "device_ledger.json": 2}
STEP_OF_METHOD = {"Z0": 4, "P+": 4, "F_d0": 6, "S": 6, "Y": 6, "F": 8, "L": 8, "A": 8}
WHOLE_FILES = ("gpu_clock.json", "device_ledger.json")
SECOND_RECORD_STEP = 10       # the experiment record of steps 10-12 exists when a command of step 10 or later ran
DECLINED_STEP = 10            # case (b): steps 10-12 not executed


def step_number(step):
    """A stop step of an experiment record as a number (int; "7a" -> 7.5; "T" -> 0), or None."""
    if type(step) is int:
        return step
    return {"7a": STEP_7A, "T": STEP_T}.get(step)


def _files(pattern, root, plan):
    """The concrete files a reported_values pattern names: (list of (repository path, kind of check)), plus a
    problem when the pattern itself is not met. Kinds: json (fields checked), any (presence), dir (non-empty)."""
    if "<run>" in pattern:
        return [(pattern.replace("<run>", s.name), "json") for s in plan if s.method in STEP_OF_METHOD], None
    if "*" in pattern:
        d = Path(root) / Path(pattern).parent
        found = sorted(p.relative_to(root).as_posix() for p in d.glob(Path(pattern).name)) if d.is_dir() else []
        if pattern.startswith(AUDITOR_PREFIX):
            return [(f, "any") for f in found], (None if found else "no file %s" % pattern)
        return [(f, "json") for f in found], None
    if pattern.endswith("/"):
        return [(pattern, "dir")], None
    if Path(pattern).name in WHOLE_FILES:
        return [(pattern, "any")], None
    return [(pattern, "json")], None


AUDITOR_COUNTS_VALUE = "TEST-part counts of the data-auditor (V1-I24)"
TEST_LOAD_VALUE = "TEST memory pre-check values (V1-I35) in the ST10 record (V1B-I19)"


def test_load_precheck_problems(st10_path):
    """V1B-I19: test_load_precheck of the ST10 record has the layout of test_data.test_load_values
    (record.test_load_problems). A record without the field is reported by the field check of reported_values."""
    rec = _json(st10_path)
    if not isinstance(rec, dict) or "test_load_precheck" not in rec:
        return []
    return [{"value": TEST_LOAD_VALUE, "problem": "%s: test_load_precheck %s" % (st10_path.name, p)}
            for p in R.test_load_problems(rec["test_load_precheck"])]


def auditor_counts_problems(root, st10_path):
    """V1-I24 (accepted by Review Gate, 2026-11-29, ruling on stage B item 1): with an ST10 record, the termination
    check reads both files -- the ST10 record (Executor's counts) and the data-auditor's audit/st10_test_counts.json --
    and requires the data-auditor's file to hold its L6 and L8 counts (D1, D2) for the TEST files the ST10 record
    names. Whether the counts agree is ST10's judgement at step 10 (testgate.st10_check), not repeated here."""
    rel = FZ.V1B_REL + "/audit/st10_test_counts.json"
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


def _json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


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
    """The v1b section 10 step (as a number) that writes a reported file (STEP_OF_FILE, STEP_OF_METHOD; the GPU
    trial's files: step T)."""
    if rel.startswith(TRIAL_REL + "/"):
        return STEP_T
    name = rel[len(RES) + 1:]
    if name.startswith("runs/"):
        run = name[len("runs/"):-len(".json")]
        return STEP_OF_METHOD[next(s.method for s in plan if s.name == run)]
    return STEP_OF_FILE[name]


def early_stop(records):
    """Case (a) from the experiment records: None when no record names a stop; otherwise {step, code, status, message,
    file, written, problems}: the earliest stop step, the records the commands wrote."""
    stops = [x for x in records if x["stop"] is not None]
    if not stops:
        return None
    problems = [{"value": "early stop", "problem": "%s: the stop names no step" % x["file"]} for x in stops
                if step_number(x["stop"].get("step")) is None]
    problems += [{"value": "early stop", "problem": "%s: the run ended with a stop without a stop code (%s), not one of "
                  "the cases of v1b 14: report to the Owner" % (x["file"], x["stop"].get("message"))}
                 for x in stops if not x["stop"].get("code")]
    known = [x for x in stops if step_number(x["stop"].get("step")) is not None]
    first = min(known, key=lambda x: step_number(x["stop"]["step"])) if known else stops[0]
    return {"step": step_number(first["stop"].get("step")) if known else None, "code": first["stop"].get("code"),
            "status": first["stop"].get("status"), "message": first["stop"].get("message"), "file": first["file"],
            "written": written_records(records, problems), "problems": problems, "declined": None}


def written_records(records, problems):
    written = set()
    for x in records:
        w = x["actual"].get("records_written", [])
        if not (isinstance(w, list) and all(isinstance(v, str) for v in w)):
            problems.append({"value": "early stop", "problem": "%s: records_written is not a list of paths" % x["file"]})
            continue
        written |= set(w)
    return written


def declined_approvals(root):
    """Case (b), V1B-I7: the approval files of event test_declined in the tree checked that parse as approvals
    ([rel], [problems])."""
    d = Path(root) / AP.APPROVALS_REL
    found, problems = [], []
    for p in sorted(d.glob("*_%s.md" % AP.EVENT_TEST_DECLINED)) if d.is_dir() else []:
        rel = p.relative_to(root).as_posix()
        try:
            AP.parse(rel, p.read_bytes())
            found.append(rel)
        except ApprovalRefused as e:
            problems.append({"value": "Owner 未批准 TEST", "problem": "%s: %s" % (rel, e)})
    return found, problems


def declined_stop(root, records, plan):
    """Case (b): no stop in the experiment records, no TEST record (ST10 record, TEST result) and a pushed decision
    test_declined -> the early end at step 9, with steps 10-12 not executed. None otherwise."""
    found, problems = declined_approvals(root)
    if not found and not problems:
        return None
    test_records = [rel for rel in (RES + "/st10_record.json", RES + "/test_evaluation_result.json")
                    if (Path(root) / rel).exists()]
    if test_records:
        problems.append({"value": "Owner 未批准 TEST", "problem": "the decision test_declined (%s) is pushed but TEST "
                         "records exist: %s" % (found, test_records)})
    return {"step": DECLINED_STEP, "code": None, "status": None, "file": found[0] if found else None,
            "message": "Owner 未批准 TEST（决定入库：%s）" % ", ".join(found), "written": written_records(records, problems),
            "problems": problems, "declined": found}


def skipped_runs(root, records, contract):
    """The main runs that did not run: {run name: {"status": NOT_RUN or EXCLUDED, ...}} from the selection freeze
    record (not_run with the trigger; l_selection excluded) and, when it is absent, the experiment records' Actual
    (not_run seeds; l_selection excluded)."""
    out = {}
    sel = _json(Path(root) / SELECTION_REL)
    nr, excluded = {}, False
    if isinstance(sel, dict):
        nr = sel.get("not_run") if isinstance(sel.get("not_run"), dict) else {}
        excluded = bool((sel.get("l_selection") or {}).get("excluded"))
    for x in records:
        a = x["actual"]
        for m, seeds in (a.get("not_run") or {}).items() if isinstance(a.get("not_run"), dict) else ():
            for s in seeds if isinstance(seeds, list) else ():
                nr.setdefault(m, {}).setdefault(str(s), {"status": NOT_RUN, "reason": "from %s (Actual)" % x["file"]})
        excluded = excluded or bool((a.get("l_selection") or {}).get("excluded"))
    for m, by in nr.items():
        for s, st in by.items():
            out[T.RunSpec(m, int(s)).name] = {"status": NOT_RUN, "method": m, "seed": int(s),
                                              "reason": st.get("reason") if isinstance(st, dict) else st}
    if excluded:
        for s in contract.training_seeds:
            out[T.RunSpec("L", s).name] = {"status": EXCLUDED, "method": "L", "seed": s,
                                           "reason": "L EXCLUDED by the L selection (v1b 6.9)"}
    return out


def method_early_ends(root, records):
    """The method early ends (v1b 10 c; 14 case (c)): early_stop.method_early_end of the selection freeze record and
    method_early_end of the experiment records' Actual, without repeats ([{"method", "seed", ...}]). An early end by a
    method's last seed leaves no NOT_RUN seed and is still case (c)."""
    sel = _json(Path(root) / SELECTION_REL)
    es = sel.get("early_stop") if isinstance(sel, dict) else None
    lists = [es.get("method_early_end") if isinstance(es, dict) else None]
    lists += [x["actual"].get("method_early_end") for x in records]
    out = []
    for lst in lists:
        for e in lst if isinstance(lst, list) else ():
            if isinstance(e, dict) and e not in out:
                out.append(e)
    return out


def _required(rel, kind, plan, stop):
    """Whether an early end requires a reported file: its step is before the stop step, or a command wrote it."""
    if stop["step"] is None:
        return True
    if kind == "dir":
        return step_of(rel, plan) < stop["step"] or any(w.startswith(rel) for w in stop["written"])
    return step_of(rel, plan) < stop["step"] or rel in stop["written"]


def check(fz, root, include_auditor=False):
    """Returns {"result": PASS / PASS_EARLY_STOP / FAIL, "problems": [...], "pending": [...], "checked": [[file,
    fields]], "not_produced": [...], "not_run": [...], "excluded": [...], "early_stop": None or {step, code, status,
    message, file, case}, "method_early_end": [...], "git_checked": bool}."""
    root = Path(root)
    contract = C.load(fz)
    plan = T.run_plan(contract)
    records = experiment_stops(root)
    stop = early_stop(records)
    case = "a" if stop is not None else None
    if stop is None:
        stop = declined_stop(root, records, plan)
        case = "b" if stop is not None else None
    skipped = skipped_runs(root, records, contract)
    problems, pending, checked, not_produced = [], [], [], []
    not_run = [dict(v, run=k) for k, v in sorted(skipped.items()) if v["status"] == NOT_RUN]
    excluded = [dict(v, run=k) for k, v in sorted(skipped.items()) if v["status"] == EXCLUDED]
    early_ends = method_early_ends(root, records)
    git_checked, git_problems = git_state(fz, root)
    problems += git_problems
    if stop is not None:
        problems += stop["problems"]
    if (stop is not None or not_run or early_ends) and not git_checked:
        problems.append({"value": "(i)", "problem": "%s is not the top level of a git working tree: (i) cannot be "
                                                    "checked" % root})

    def gone(value, rel, step):
        at_stop = case == "a" and step == stop["step"]
        reason = ("Owner 未批准 TEST: %s" % ", ".join(stop["declined"]) if case == "b" else
                  "the stop step (partially executed): the stopped command wrote no such record" if at_stop else
                  "step %s not executed" % step)
        not_produced.append({"value": value, "file": rel, "status": NOT_PRODUCED, "step": step,
                             "stop_step": stop["step"], "stop_code": stop["code"], "stop_status": stop["status"],
                             "case": case, "reason": reason})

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
            if "<run>" in pat:
                files = [(rel, kind) for rel, kind in files if Path(rel).stem not in skipped]
            if pat == EXPERIMENT_PATTERN:
                one = stop is not None and (case == "b" or stop["step"] is None or stop["step"] < SECOND_RECORD_STEP)
                want = 1 if one else 2
                if len(files) < want:
                    problems.append({"value": e["value"], "problem": "%d files %s, %d expected%s" % (
                        len(files), pat, want, " for an early end at step %s" % stop["step"] if stop else "")})
                if one:
                    gone(e["value"], "%s (the record of steps 10-12)" % pat, SECOND_RECORD_STEP)
                targets += files
                continue
            if stop is not None and not is_auditor:
                kept = []
                for rel, kind in files:
                    if _required(rel, kind, plan, stop) or (root / rel).exists():
                        kept.append((rel, kind))
                    else:
                        gone(e["value"], rel, step_of(rel, plan))
                files = kept
            targets += files
        fields = [f for f in e["fields"] if f != "whole file"]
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
                checked.append([rel, ["whole file"]])
                continue
            obj = _json(p)
            if obj is None:
                problems.append({"value": e["value"], "problem": "%s does not parse" % rel})
                continue
            missing = [f for f in fields if not isinstance(obj, dict) or f not in obj]
            if missing:
                problems.append({"value": e["value"], "problem": "%s lacks the fields %s" % (rel, missing)})
            checked.append([rel, fields])
    st10 = root / R.RESULTS_REL / "st10_record.json"
    if st10.is_file():
        problems += auditor_counts_problems(root, st10)
        problems += test_load_precheck_problems(st10)
    problems += test_details_problems(root, len(contract.evaluation.d2_letters))
    ok = PASS_EARLY_STOP if (stop is not None or not_run or early_ends) else "PASS"
    early = None if stop is None else dict({k: stop[k] for k in ("step", "code", "status", "message", "file")},
                                           case=case)
    return {"result": ok if not problems else "FAIL", "problems": problems, "pending": pending, "checked": checked,
            "not_produced": not_produced, "not_run": not_run, "excluded": excluded, "early_stop": early,
            "method_early_end": early_ends, "git_checked": git_checked}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m metrix_e1v1b.termination")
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
        print("early end (case %s): step %s, stop code %s, status %s (%s): %s" % (
            s["case"], s["step"], s["code"], s["status"], s["file"], s["message"]))
    for e in out["method_early_end"]:
        print("method early end (case c): %s" % json.dumps(e, ensure_ascii=False, sort_keys=True))
    for p in out["not_produced"]:
        print("%s: %s (%s): %s; stopped at step %s, stop code %s, status %s" % (
            NOT_PRODUCED, p["file"], p["value"][:60], p["reason"], p["stop_step"], p["stop_code"], p["stop_status"]))
    for p in out["not_run"]:
        print("%s: %s: %s" % (NOT_RUN, p["run"], json.dumps(p["reason"], ensure_ascii=False, sort_keys=True)))
    for p in out["excluded"]:
        print("%s: %s: %s" % (EXCLUDED, p["run"], p["reason"]))
    print("(i) working tree clean and pushed: %s" % ("checked" if out["git_checked"] else "not checked (not a git "
                                                                                          "working tree)"))
    for p in out["problems"]:
        print("PROBLEM: %s: %s" % (p["value"][:60], p["problem"]))
    print("termination-check result: %s" % out["result"])
    print("RESULT: %s" % ("PASS" if out["result"] in ("PASS", PASS_EARLY_STOP) else "FAIL"))
    sys.exit(0 if out["result"] in ("PASS", PASS_EARLY_STOP) else 1)


if __name__ == "__main__":
    run_guarded(main)
