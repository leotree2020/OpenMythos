"""The Executor's own completeness check before termination (E2 protocol 14, 12 TEST step 13; v1b 14 kept: "供
data-auditor 之外的自检").

For every entry of ARM_SPACE.json reported_values (record.reported_entries): every file it names exists in the tree
checked and every field it names for that file is a top-level key of that JSON file. Patterns: results/runs/<run>.json
is one file per run of the plan (protocol 12 segments 2-7: F-stage1, Z, F-seq, F-rep4, F-rep1, F-cons, A-stage1, A-seq
per seed; E2-I3) that did not end NOT_RUN; results/experiment_record_*.json are the experiment records (two, or one
when the run ended before step 10); "A, B" names two paths and per-file fields "<file>: <fields>"; "whole file" means
presence only (the GPU clock and the device ledger); a directory path (results/test_details/) must be a non-empty
directory; audit/termination_check.* is the data-auditor's file (written after this self-check: reported as pending
unless include_auditor). The recomputation of the values is the data-auditor's (protocol 14); this module checks
presence and layouts:
  - the ST10 record (stop-point-1 ruling B4b, B4c): test_load has the layout of test_data.test_load_values
    (record.test_load_problems); d1_test holds per domain the rows (75, positions 125-199), kept (>= 60, else ST10
    would have stopped), excluded and the excluded positions (sorted, within 125-199, as many as excluded, a reason L8
    or L6 each), kept + excluded = rows; exclusions.D1 equals d1_test's excluded counts; the data-auditor's
    audit/st10_test_counts.json holds its L6 and L8 counts (D1, D2) for the TEST files the ST10 record names (V1-I24
    kept);
  - the st10 record of the ST10 of the D1 TEST exclusion (E2-I7 reading (a), implementation-ruling patch part A
    item 3; st10_stop_problems): only {"stop": {code ST10, reason}, "d1_test": {"domains"}} with per domain the rows
    (75), kept, excluded and the excluded positions and reasons (no TEST file, no hash), at least one domain with fewer
    than 60 kept; the run's early end is ST10 at step 10 and the experiment record's stop holds the same per-domain
    values; its other reported fields (files, v1b_regeneration, counts, exclusions, test_load) are NOT_PRODUCED; an
    ST10 of the D1 TEST exclusion without this record is a problem;
  - the TEST result: d1_windows per domain equals the ST10 record's kept count (formal; the smoke evaluates the first
    eval_units kept windows: at most the kept count); every NOT_REACHED comparison of the primary family holds TEST
    values NOT_PRODUCED and the DEV values, no interval and no word (protocol 10.2);
  - every D2 row of results/test_details/*.json carries the index (0-3) of the correct option and the 4 letter scores
    (V1-I30 kept).

Early end (protocol 14: v1b 14 kept with the E2 cases): (a) a committed experiment record names a stop with a stop
code (its "Stop Conditions" hold the stop and the step it happened in; ST23-ST27 stop at the step of their segment and
still write the selection freeze record of step 9, E2-I5); (b) no stop, no TEST record, and the Owner's decision not
to approve TEST is pushed (approvals/<序号>_test_declined.md): the run ended at step 9; (c) an early end within an arm
(protocol 6.3: a seed NEVER or COARSE_JUMP ends its arm; early_stop.arm_early_end of the selection freeze record and
arm_early_end of the experiment records' Actual). Then the values required are those of the executed steps: (i) the
working tree is clean and HEAD is the remote branch's latest commit (testgate.check_checkout); (ii) every
reported_values file of a step before the stop step, and every record the stopped commands wrote ("records_written" of
their "Actual"), exists with its fields; (iii) every other file is listed as NOT_PRODUCED with the reason (the stop
step, code and status; "Owner 未批准 TEST" and the decision's path), every segment none of whose runs ran is listed as
NOT_PRODUCED, and every run that did not run as NOT_RUN with its trigger. The conclusion is PASS_EARLY_STOP when (i)
and (ii) hold, otherwise FAIL; PASS when steps 1-12 all ran, no arm ended early and no run is NOT_RUN. A recorded stop
without a stop code (a crash, or a refusal without a code) is not one of the three cases: FAIL, the reason named, the
Owner decides.

  python -m metrix_e2b.termination check [--root DIR] [--include-auditor]
      prints "termination-check result: PASS / PASS_EARLY_STOP / FAIL", then RESULT: PASS (PASS or PASS_EARLY_STOP)
      or RESULT: FAIL
`root` is the repository (or a copy of its tree, as in the smoke drill) whose results are checked.

Copied from metrix/e1-v1b/src/metrix_e1v1b/termination.py (commit b76a77d; SUBMISSION_NOTE.md) and rewritten for the E2
files, steps (T, 1-9 with 8a, 10-12), runs, segments, the case (c) of protocol 6.3 and the D1 TEST checks.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

from . import approvals as AP
from . import contract_e2 as CE
from . import frozen_e2 as FE
from . import record as R
from . import testgate as TG
from ._cli import run_guarded
from .errors import ApprovalRefused, ProtocolStop

AUDITOR_PREFIX = R.AUDIT_REL + "/termination_check."
PASS_EARLY_STOP, NOT_PRODUCED, NOT_RUN = "PASS_EARLY_STOP", "NOT_PRODUCED", "NOT_RUN"
RES = R.RESULTS_REL
TRIAL_REL = R.GPU_TRIAL_REL
EXPERIMENT_PATTERN = RES + "/experiment_record_*.json"
SELECTION_REL = TG.SELECTION_REL
ST10_REL = TG.ST10_RECORD_REL
RESULT_REL = TG.RESULT_REL
# Protocol 12: the step that writes each reported file (V1-I33 kept), as a number for ordering: step T = 0, step 8a =
# 8.5. The GPU clock and the device ledger exist from the first GPU use (step 2; copied at every segment end and
# experiment record).
STEP_T, STEP_8A = 0, 8.5
STEP_OF_FILE = {"step1_record.json": 1, "preflight_record.json": 2, "n_dev_record.json": 3, "rag_dev_record.json": 3,
                "selection_freeze_record.json": 9, "st10_record.json": 10, "test_evaluation_result.json": 11,
                "test_details/": 11, "gpu_clock.json": 2, "device_ledger.json": 2}
# Protocol 12: the run name prefix (E2-I3) -> (segment, step).
RUN_SEGMENT = {"F-stage1": ("2", 4), "Z": ("2", 4), "F-seq": ("3", 5), "F-rep4": ("4", 6), "F-rep1": ("5", 7),
               "F-cons": ("6", 8), "A-stage1": ("7", STEP_8A), "A-seq": ("7", STEP_8A)}
WHOLE_FILES = ("gpu_clock.json", "device_ledger.json")
SECOND_RECORD_STEP = 10       # the experiment record of steps 10-12 exists when a command of step 10 or later ran
DECLINED_STEP = 10            # case (b): steps 10-12 not executed
D1_REASONS = ("L8", "L6")


def step_number(step):
    """A stop step of an experiment record as a number (int; "8a" -> 8.5; "T" -> 0), or None."""
    if type(step) is int:
        return step
    return {"8a": STEP_8A, "T": STEP_T}.get(step)


def run_plan(contract):
    """Protocol 12, segments 2-7: the run names (E2-I3) in their order."""
    order = (("F-stage1", "Z"), ("F-seq",), ("F-rep4",), ("F-rep1",), ("F-cons",), ("A-stage1", "A-seq"))
    return ["%s-%d" % (p, s) for group in order for s in contract.seeds for p in group]


def run_prefix(name):
    return name.rsplit("-", 1)[0]


def _files(pattern, root, plan):
    """The concrete files a reported_values pattern names: (list of (repository path, kind of check)), plus a
    problem when the pattern itself is not met. Kinds: json (fields checked), any (presence), dir (non-empty)."""
    if "<run>" in pattern:
        return [(pattern.replace("<run>", n), "json") for n in plan], None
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


def _json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


# ------------------------------------------------------------------------------------------- TEST-stage layouts

AUDITOR_COUNTS_VALUE = "TEST-part counts of the data-auditor (V1-I24)"
TEST_LOAD_VALUE = "TEST memory pre-check values (V1-I35) in the ST10 record"
D1_TEST_VALUE = "D1 TEST per domain: kept, excluded and the excluded positions (protocol 4.2; E2-I7)"
ST10_STOP_VALUE = "the st10 record of the ST10 of the D1 TEST exclusion (E2-I7 (a))"
ST10_STOP_KEYS = ["d1_test", "stop"]
ST10_STOP_STEP = 10
COMPARISONS_VALUE = "TEST primary family: NOT_REACHED comparisons (protocol 10.2)"


def test_load_problems(rec):
    if not isinstance(rec, dict) or "test_load" not in rec:
        return []                     # reported by the field check of reported_values
    return [{"value": TEST_LOAD_VALUE, "problem": "st10_record.json: test_load %s" % p}
            for p in R.test_load_problems(rec["test_load"])]


D1_DOMAIN_KEYS = ("rows", "kept", "excluded", "excluded_positions", "excluded_reasons")


def domain_problems(d, v, first, last, minimum=None):
    """One domain's D1 TEST values (rows, kept, excluded, the excluded positions and reasons): the problems. With
    `minimum` (the st10 record of a completed generation) fewer kept windows is a problem as well."""
    out = []
    if not isinstance(v, dict) or any(k not in v for k in D1_DOMAIN_KEYS):
        return ["domain %s lacks %s" % (d, [k for k in D1_DOMAIN_KEYS if not isinstance(v, dict) or k not in v])]
    pos, why = v["excluded_positions"], v["excluded_reasons"]
    if v["rows"] != last - first + 1:
        out.append("domain %s: %r rows, positions %d-%d are %d" % (d, v["rows"], first, last, last - first + 1))
    if v["kept"] + v["excluded"] != v["rows"]:
        out.append("domain %s: kept %r + excluded %r != rows %r" % (d, v["kept"], v["excluded"], v["rows"]))
    if minimum is not None and v["kept"] < minimum:
        out.append("domain %s: %r kept windows, fewer than %d (ST10 should have stopped)" % (d, v["kept"], minimum))
    if not (isinstance(pos, list) and pos == sorted(pos) and len(set(pos)) == len(pos) == v["excluded"]
            and all(type(p) is int and first <= p <= last for p in pos)):
        out.append("domain %s: excluded positions %r do not match excluded %r within %d-%d" % (d, pos, v["excluded"],
                                                                                               first, last))
    elif not (isinstance(why, dict) and sorted(why) == sorted(str(p) for p in pos)
              and all(x in D1_REASONS for x in why.values())):
        out.append("domain %s: excluded reasons %r are not one L8 / L6 per excluded position" % (d, why))
    return out


def is_st10_stop_record(rec):
    """The st10 record of the D1 TEST stop (E2-I7 (a)): a JSON object with a "stop" (a full st10 record has none)."""
    return isinstance(rec, dict) and "stop" in rec


def st10_stop_problems(rec, contract, stop, records):
    """The st10 record of the ST10 of the D1 TEST exclusion (module docstring). `stop`: the early end of case (a)
    (early_stop()); `records`: the experiment records (experiment_stops()). Returns the problems."""
    out = []

    def bad(msg):
        out.append({"value": ST10_STOP_VALUE, "problem": "st10_record.json: %s" % msg})
    first, last = contract.damage.d1_test_positions
    minimum = contract.damage.d1_test_min
    if sorted(rec) != ST10_STOP_KEYS:
        bad("holds %s; only %s are allowed (no TEST file, no hash)" % (sorted(rec), ST10_STOP_KEYS))
    st = rec.get("stop")
    if not (isinstance(st, dict) and sorted(st) == ["code", "reason"] and st["code"] == "ST10"
            and isinstance(st["reason"], str) and st["reason"]):
        bad("stop %r is not {code: ST10, reason}" % (st,))
    info = rec.get("d1_test")
    doms = info.get("domains") if isinstance(info, dict) else None
    if not (isinstance(info, dict) and sorted(info) == ["domains"] and isinstance(doms, dict)):
        bad("d1_test is not {domains: per-domain values}")
        return out
    want = sorted(contract.v1b.evaluation.d1_domains)
    if sorted(doms) != want:
        bad("domains %s, the protocol takes %s" % (sorted(doms), want))
    for d, v in sorted(doms.items()):
        if isinstance(v, dict) and sorted(v) != sorted(D1_DOMAIN_KEYS):
            bad("domain %s holds %s; only %s are allowed" % (d, sorted(v), list(D1_DOMAIN_KEYS)))
            continue
        if isinstance(v, dict) and not all(type(v[k]) is int for k in ("rows", "kept", "excluded")):
            bad("domain %s: rows, kept and excluded are not integers" % d)
            continue
        for msg in domain_problems(d, v, first, last):
            bad(msg)
    if not any(isinstance(v, dict) and type(v.get("kept")) is int and v["kept"] < minimum for v in doms.values()):
        bad("no domain has fewer than %d kept windows: not the record of an ST10" % minimum)
    if stop is None or stop.get("code") != "ST10" or stop.get("step") != ST10_STOP_STEP:
        bad("the run's early end is %s, not ST10 at step %d" % (
            None if stop is None else "%s at step %s" % (stop.get("code"), stop.get("step")), ST10_STOP_STEP))
    hits = [x for x in records if x["stop"] is not None and x["stop"].get("code") == "ST10"
            and x["stop"].get("step") == ST10_STOP_STEP]
    got = [((x["stop"].get("d1_test") or {}).get("domains") if isinstance(x["stop"].get("d1_test"), dict) else None)
           for x in hits]
    if got != [doms]:
        bad("the experiment record's ST10 stop does not hold the same per-domain values (%d records)" % len(hits))
    return out


def d1_test_stop_without_record(root, records, contract):
    """E2-I7 (a): an ST10 at step 10 whose stop holds a D1 TEST domain with fewer than 60 kept windows requires the
    st10 record of that stop."""
    minimum = contract.damage.d1_test_min
    for x in records:
        s = x["stop"]
        info = s.get("d1_test") if s is not None and s.get("code") == "ST10" else None
        doms = info.get("domains") if isinstance(info, dict) else None
        if isinstance(doms, dict) and any(isinstance(v, dict) and type(v.get("kept")) is int and v["kept"] < minimum
                                          for v in doms.values()):
            rec = _json(Path(root) / ST10_REL)
            if not is_st10_stop_record(rec):
                return [{"value": ST10_STOP_VALUE, "problem": "%s: ST10 of the D1 TEST exclusion without the st10 "
                         "record of that stop (%s)" % (x["file"], ST10_REL)}]
    return []


def d1_test_problems(rec, contract):
    """The ST10 record's d1_test and exclusions (module docstring). Returns the problems."""
    if not isinstance(rec, dict) or "d1_test" not in rec:
        return []                     # reported by the field check of reported_values
    out = []

    def bad(msg):
        out.append({"value": D1_TEST_VALUE, "problem": "st10_record.json: %s" % msg})
    first, last = contract.damage.d1_test_positions
    minimum = contract.damage.d1_test_min
    info = rec["d1_test"]
    doms = info.get("domains") if isinstance(info, dict) else None
    if not isinstance(doms, dict) or not doms:
        bad("d1_test has no per-domain values")
        return out
    if info.get("positions") != [first, last]:
        bad("d1_test positions %r, the protocol takes [%d, %d]" % (info.get("positions"), first, last))
    for d, v in sorted(doms.items()):
        for msg in domain_problems(d, v, first, last, minimum):
            bad(msg)
    if info.get("kept_total") != sum(v.get("kept", 0) for v in doms.values() if isinstance(v, dict)):
        bad("d1_test kept_total %r is not the sum of the domains' kept" % info.get("kept_total"))
    ex = (rec.get("exclusions") or {}).get("D1") if isinstance(rec.get("exclusions"), dict) else None
    want = {d: v.get("excluded") for d, v in doms.items() if isinstance(v, dict)}
    if ex != want:
        bad("exclusions.D1 %r differs from d1_test's excluded counts %r" % (ex, want))
    return out


def auditor_counts_problems(root, rec):
    """V1-I24 (kept): with an ST10 record, the data-auditor's audit/st10_test_counts.json holds its L6 and L8 counts
    (D1, D2) for the TEST files the ST10 record names. Whether the counts agree is ST10's judgement at step 11
    (testgate.st10_check), not repeated here."""
    rel = TG.AUDITOR_COUNTS_REL
    aud = Path(root) / rel
    if not isinstance(rec, dict):
        return [{"value": AUDITOR_COUNTS_VALUE, "problem": "st10_record.json does not parse"}]
    if not aud.is_file():
        return [{"value": AUDITOR_COUNTS_VALUE, "problem": "file %s missing" % rel}]
    a = _json(aud)
    if not isinstance(a, dict) or a.get("kind") != "st10_auditor_counts":
        return [{"value": AUDITOR_COUNTS_VALUE, "problem": "%s is not the data-auditor's counts file" % rel}]
    out = []
    for c in ("L6", "L8"):
        v = a.get(c)
        if not (isinstance(v, dict) and sorted(v) == ["D1", "D2"] and all(type(x) is int for x in v.values())):
            out.append({"value": AUDITOR_COUNTS_VALUE, "problem": "%s: %s is not {D1, D2} integer counts" % (rel, c)})
    files = rec.get("files")
    if not isinstance(files, dict) or (a.get("general_test_sha256"), a.get("d2_test_sha256")) != (
            files.get("general_test.jsonl"), files.get("d2_test.jsonl")):
        out.append({"value": AUDITOR_COUNTS_VALUE, "problem": "%s counted other TEST files than the ST10 record names"
                    % rel})
    return out


def d1_windows_problems(root, st10):
    """The TEST result's d1_windows against the ST10 record's kept counts (module docstring)."""
    res = _json(Path(root) / RESULT_REL)
    if not isinstance(res, dict) or "d1_windows" not in res or not isinstance(st10, dict):
        return []
    doms = (st10.get("d1_test") or {}).get("domains") if isinstance(st10.get("d1_test"), dict) else None
    if not isinstance(doms, dict):
        return []
    kept = {d: v.get("kept") for d, v in doms.items() if isinstance(v, dict)}
    got = res["d1_windows"]
    formal = res.get("mode") == "formal"
    if not isinstance(got, dict) or sorted(got) != sorted(kept) or any(
            (got[d] != kept[d]) if formal else not (isinstance(got[d], int) and 0 < got[d] <= kept[d]) for d in got):
        return [{"value": D1_TEST_VALUE, "problem": "test_evaluation_result.json d1_windows %r against the ST10 "
                 "record's kept %r (%s)" % (got, kept, "must be equal" if formal else "smoke: at most kept")}]
    return []


def comparisons_problems(root):
    """The TEST result's NOT_REACHED comparisons (protocol 10.2: only the DEV values that exist, the TEST values
    NOT_PRODUCED, no interval and no word; code-reviewer work commit 1 round 1, MAJOR 1)."""
    res = _json(Path(root) / RESULT_REL)
    if not isinstance(res, dict) or not isinstance(res.get("comparisons"), list):
        return []
    out = []
    for c in res["comparisons"]:
        if not isinstance(c, dict) or c.get("status") != "NOT_REACHED":
            continue
        if (c.get("test_values") != NOT_PRODUCED or "dev_values" not in c or c.get("word") is not None
                or any(k in c for k in ("bootstrap", "delta_avg", "delta_seeds"))):
            out.append({"value": COMPARISONS_VALUE, "problem": "test_evaluation_result.json: the NOT_REACHED "
                        "comparison %s-%s %s does not hold TEST values NOT_PRODUCED and the DEV values only" % (
                            c.get("X"), c.get("Y"), c.get("metric"))})
    return out


def test_details_problems(root, letters):
    """Every D2 row of results/test_details/*.json carries the index of the correct option (an integer 0 .. letters-1)
    and `letters` letter scores (V1-I30 kept)."""
    out = []
    d = Path(root) / RES / "test_details"
    for p in sorted(d.glob("*.json")) if d.is_dir() else []:
        rec = _json(p)
        if rec is None:
            out.append({"value": "TEST per-unit values", "problem": "%s does not parse" % p.name})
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


# ------------------------------------------------------------------------------------------- early end

def git_state(fz, root):
    """(i): (checked, problems). Checked when `root` is the top level of a git working tree: the working tree is clean
    (no change, no untracked file) and HEAD is the remote branch's latest commit (testgate.check_checkout, which
    fetches)."""
    top = subprocess.run(["git", "-C", str(root), "rev-parse", "--show-toplevel"], capture_output=True, text=True,
                         check=False)
    if top.returncode != 0 or Path(top.stdout.strip()).resolve() != Path(root).resolve():
        return False, []
    out = []
    st = subprocess.run(["git", "-C", str(root), "status", "--porcelain", "--untracked-files=all"], capture_output=True,
                        text=True, check=False)
    if st.returncode != 0 or st.stdout.strip():
        lines = st.stdout.splitlines()
        out.append({"value": "(i) working tree", "problem": "the working tree is not clean (%d paths, first %r)" % (
            len(lines), lines[:3]) if st.returncode == 0 else "git status failed: %s" % st.stderr.strip()})
    try:
        TG.check_checkout(fz, root)
    except ProtocolStop as e:
        out.append({"value": "(i) pushed", "problem": str(e)})
    return True, out


def experiment_stops(root):
    """The committed experiment records of `root`: [{file, stop (a dict or None), actual (a dict)}]."""
    out = []
    d = Path(root) / RES
    for p in sorted(d.glob("experiment_record_*.json")) if d.is_dir() else []:
        rec = _json(p)
        if rec is None:
            continue                    # reported as a problem by the presence check
        tpl = rec.get("template") if isinstance(rec, dict) else None
        tpl = tpl if isinstance(tpl, dict) else {}
        sc, act = tpl.get("Stop Conditions"), tpl.get("Actual")
        stop = sc.get("stop") if isinstance(sc, dict) else None
        out.append({"file": p.relative_to(root).as_posix(), "stop": stop if isinstance(stop, dict) else None,
                    "actual": act if isinstance(act, dict) else {}})
    return out


def step_of(rel):
    """The protocol 12 step (as a number) that writes a reported file (the GPU trial's files: step T)."""
    if rel.startswith(TRIAL_REL + "/"):
        return STEP_T
    name = rel[len(RES) + 1:]
    if name.startswith("runs/"):
        return RUN_SEGMENT[run_prefix(name[len("runs/"):-len(".json")])][1]
    return STEP_OF_FILE[name]


def written_records(records, problems):
    written = set()
    for x in records:
        w = x["actual"].get("records_written", [])
        if not (isinstance(w, list) and all(isinstance(v, str) for v in w)):
            problems.append({"value": "early stop", "problem": "%s: records_written is not a list of paths" % x["file"]})
            continue
        written |= set(w)
    return written


def early_stop(records):
    """Case (a) from the experiment records: None when no record names a stop; otherwise {step, code, status, message,
    file, written, problems}: the earliest stop step, the records the commands wrote."""
    stops = [x for x in records if x["stop"] is not None]
    if not stops:
        return None
    problems = [{"value": "early stop", "problem": "%s: the stop names no step" % x["file"]} for x in stops
                if step_number(x["stop"].get("step")) is None]
    problems += [{"value": "early stop", "problem": "%s: the run ended with a stop without a stop code (%s), not one of "
                  "the cases of protocol 14: report to the Owner" % (x["file"], x["stop"].get("message"))}
                 for x in stops if not x["stop"].get("code")]
    known = [x for x in stops if step_number(x["stop"].get("step")) is not None]
    first = min(known, key=lambda x: step_number(x["stop"]["step"])) if known else stops[0]
    return {"step": step_number(first["stop"].get("step")) if known else None, "code": first["stop"].get("code"),
            "status": first["stop"].get("status"), "message": first["stop"].get("message"), "file": first["file"],
            "written": written_records(records, problems), "problems": problems, "declined": None}


def declined_approvals(root):
    """Case (b), V1B-I7 kept: the approval files of event test_declined in the tree checked that parse as approvals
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


def declined_stop(root, records):
    """Case (b): no stop in the experiment records, no TEST record (ST10 record, TEST result) and a pushed decision
    test_declined -> the early end at step 9, with steps 10-12 not executed. None otherwise."""
    found, problems = declined_approvals(root)
    if not found and not problems:
        return None
    test_records = [rel for rel in (ST10_REL, RESULT_REL) if (Path(root) / rel).exists()]
    if test_records:
        problems.append({"value": "Owner 未批准 TEST", "problem": "the decision test_declined (%s) is pushed but TEST "
                         "records exist: %s" % (found, test_records)})
    return {"step": DECLINED_STEP, "code": None, "status": None, "file": found[0] if found else None,
            "message": "Owner 未批准 TEST（决定入库：%s）" % ", ".join(found), "written": written_records(records, problems),
            "problems": problems, "declined": found}


def skipped_runs(root, records, plan):
    """The runs that did not run: {run name: {"status": NOT_RUN, "arm", "seed", "stage", "trigger", "stop"}} from the
    selection freeze record's not_run and, when it is absent, the experiment records' Actual (not_run names)."""
    out, problems = {}, []
    sel = _json(Path(root) / SELECTION_REL)
    for e in (sel.get("not_run") if isinstance(sel, dict) and isinstance(sel.get("not_run"), list) else []):
        if isinstance(e, dict) and e.get("run") in plan:
            out[e["run"]] = {"status": NOT_RUN, "segment": e.get("segment"), "stage": e.get("stage"),
                             "seed": e.get("seed"), "trigger": e.get("trigger"), "stop": e.get("stop")}
        else:
            problems.append({"value": "NOT_RUN", "problem": "selection freeze record: not_run entry %r names no run "
                             "of the plan" % (e,)})
    for x in records:
        names = x["actual"].get("not_run")
        for n in names if isinstance(names, list) else ():
            if n in plan:
                out.setdefault(n, {"status": NOT_RUN, "trigger": "from %s (Actual)" % x["file"]})
    return out, problems


def arm_early_ends(root, records):
    """Case (c) (protocol 6.3): early_stop.arm_early_end of the selection freeze record and arm_early_end of the
    experiment records' Actual, without repeats ([{"arm", "trigger", "not_run"}]). An early end by an arm's last seed
    leaves no NOT_RUN run and is still case (c)."""
    sel = _json(Path(root) / SELECTION_REL)
    es = sel.get("early_stop") if isinstance(sel, dict) else None
    lists = [es.get("arm_early_end") if isinstance(es, dict) else None]
    lists += [x["actual"].get("arm_early_end") for x in records]
    out = []
    for lst in lists:
        for e in lst if isinstance(lst, list) else ():
            if isinstance(e, dict) and e not in out:
                out.append(e)
    return out


def segments_not_produced(plan, skipped, stop):
    """Protocol 14: the segments of 2-7 none of whose runs ran (every run NOT_RUN), with the trigger of their first
    run; segment 8 and the TEST steps are reported through their files."""
    by = {}
    for n in plan:
        by.setdefault(RUN_SEGMENT[run_prefix(n)][0], []).append(n)
    out = []
    for seg, names in sorted(by.items()):
        if all(n in skipped for n in names):
            first = skipped[names[0]]
            out.append({"segment": seg, "status": NOT_PRODUCED, "runs": names, "trigger": first.get("trigger"),
                        "stop_code": (stop or {}).get("code"), "stop_status": (stop or {}).get("status")})
    return out


def _required(rel, kind, stop):
    """Whether an early end requires a reported file: its step is before the stop step, or a command wrote it."""
    if stop["step"] is None:
        return True
    if kind == "dir":
        return step_of(rel) < stop["step"] or any(w.startswith(rel) for w in stop["written"])
    return step_of(rel) < stop["step"] or rel in stop["written"]


def check(fz, root, include_auditor=False):
    """Returns {"result": PASS / PASS_EARLY_STOP / FAIL, "problems": [...], "pending": [...], "checked": [[file,
    fields]], "not_produced": [...], "segments_not_produced": [...], "not_run": [...], "early_stop": None or {step,
    code, status, message, file, case}, "arm_early_end": [...], "git_checked": bool}."""
    root = Path(root)
    contract = CE.load(fz)
    plan = run_plan(contract)
    records = experiment_stops(root)
    stop = early_stop(records)
    case = "a" if stop is not None else None
    if stop is None:
        stop = declined_stop(root, records)
        case = "b" if stop is not None else None
    skipped, problems = skipped_runs(root, records, plan)
    pending, checked, not_produced = [], [], []
    not_run = [dict(v, run=k) for k, v in sorted(skipped.items())]
    early_ends = arm_early_ends(root, records)
    seg_gone = segments_not_produced(plan, skipped, stop)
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

    def gone_field(value, rel, f):
        """E2-I7 (a): a field the st10 record of the D1 TEST stop does not hold."""
        not_produced.append({"value": value, "file": "%s: %s" % (rel, f), "status": NOT_PRODUCED,
                             "step": ST10_STOP_STEP, "stop_step": (stop or {}).get("step"),
                             "stop_code": (stop or {}).get("code"), "stop_status": (stop or {}).get("status"),
                             "case": case, "reason": "ST10 of the D1 TEST exclusion at step 10 (a domain with fewer "
                             "than 60 kept windows; E2-I7 (a)): the st10 record holds only the stop and the "
                             "per-domain values"})

    for e in R.reported_entries(fz):
        is_auditor = any(f.startswith(AUDITOR_PREFIX) for f in e["files"])
        if is_auditor and not include_auditor:
            pending.append({"value": e["value"], "files": e["files"], "reason": "written by the data-auditor after this "
                                                                                "self-check"})
            continue
        for pat in e["files"]:
            fields = [f for f in e["fields"][pat] if f != R.WHOLE_FILE]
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
            elif stop is not None and not is_auditor:
                kept = []
                for rel, kind in files:
                    if _required(rel, kind, stop) or (root / rel).exists():
                        kept.append((rel, kind))
                    else:
                        gone(e["value"], rel, step_of(rel))
                files = kept
            for rel, kind in files:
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
                if rel == ST10_REL and is_st10_stop_record(obj):
                    for f in fields:
                        if f != "d1_test":
                            gone_field(e["value"], rel, f)
                    fields = [f for f in fields if f == "d1_test"]
                missing = [f for f in fields if not isinstance(obj, dict) or f not in obj]
                if missing:
                    problems.append({"value": e["value"], "problem": "%s lacks the fields %s" % (rel, missing)})
                checked.append([rel, fields])
    st10 = root / ST10_REL
    if st10.is_file():
        rec = _json(st10)
        if is_st10_stop_record(rec):
            problems += st10_stop_problems(rec, contract, stop if case == "a" else None, records)
        else:
            problems += auditor_counts_problems(root, rec)
            problems += test_load_problems(rec)
            problems += d1_test_problems(rec, contract)
            problems += d1_windows_problems(root, rec)
    problems += d1_test_stop_without_record(root, records, contract)
    problems += comparisons_problems(root)
    problems += test_details_problems(root, len(contract.v1b.evaluation.d2_letters))
    ok = PASS_EARLY_STOP if (stop is not None or not_run or early_ends) else "PASS"
    early = None if stop is None else dict({k: stop[k] for k in ("step", "code", "status", "message", "file")},
                                           case=case)
    return {"result": ok if not problems else "FAIL", "problems": problems, "pending": pending, "checked": checked,
            "not_produced": not_produced, "segments_not_produced": seg_gone, "not_run": not_run,
            "early_stop": early, "arm_early_end": early_ends, "git_checked": git_checked}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m metrix_e2b.termination")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check")
    c.add_argument("--root", default=None)
    c.add_argument("--include-auditor", action="store_true")
    a = ap.parse_args(argv)
    fz = FE.load()
    out = check(fz, a.root or fz.repo_root, a.include_auditor)
    report(out)
    sys.exit(0 if out["result"] in ("PASS", PASS_EARLY_STOP) else 1)


def report(out):
    for rel, fields in out["checked"]:
        print("present: %s %s" % (rel, fields))
    for p in out["pending"]:
        print("pending: %s (%s)" % (p["files"], p["reason"]))
    if out["early_stop"]:
        s = out["early_stop"]
        print("early end (case %s): step %s, stop code %s, status %s (%s): %s" % (
            s["case"], s["step"], s["code"], s["status"], s["file"], s["message"]))
    for e in out["arm_early_end"]:
        print("early end within an arm (case c): %s" % json.dumps(e, ensure_ascii=False, sort_keys=True))
    for p in out["segments_not_produced"]:
        print("%s: segment %s (runs %s): trigger %s; stop code %s, status %s" % (
            NOT_PRODUCED, p["segment"], ", ".join(p["runs"]), json.dumps(p["trigger"], ensure_ascii=False,
                                                                         sort_keys=True),
            p["stop_code"], p["stop_status"]))
    for p in out["not_produced"]:
        print("%s: %s (%s): %s; stopped at step %s, stop code %s, status %s" % (
            NOT_PRODUCED, p["file"], p["value"][:60], p["reason"], p["stop_step"], p["stop_code"], p["stop_status"]))
    for p in out["not_run"]:
        print("%s: %s: trigger %s, stop %s" % (NOT_RUN, p["run"], json.dumps(p.get("trigger"), ensure_ascii=False,
                                                                              sort_keys=True), p.get("stop")))
    print("(i) working tree clean and pushed: %s" % ("checked" if out["git_checked"] else "not checked (not a git "
                                                                                          "working tree)"))
    for p in out["problems"]:
        print("PROBLEM: %s: %s" % (p["value"][:60], p["problem"]))
    print("termination-check result: %s" % out["result"])
    print("RESULT: %s" % ("PASS" if out["result"] in ("PASS", PASS_EARLY_STOP) else "FAIL"))


if __name__ == "__main__":
    run_guarded(main)
