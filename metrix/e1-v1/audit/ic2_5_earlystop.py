#!/usr/bin/env python3
"""data-auditor, stage C patch (staged tree 536eec00), round 1, item 5 (Review Gate ruling on stage C, item 4, IC-74;
V1-I33): the early-stop termination check of the Executor (termination.check, and the RUNBOOK command run_v1.py
termination-check) run AS THE OBJECT UNDER TEST on early stops constructed by the auditor from the drill clone.

The expectation is the auditor's own (nothing of the Executor's code is used to derive it):
  * the step that writes each reported_values file, read from protocol v1 section 10: step 1 step1_record.json, 2
    preflight_record.json, 3 n_dev_record.json, 4 gate_d_record.json and the run records of Z0 and P+ ("Gate D: Z0
    三个种子、P+ 三个种子"), 5 margin_record.json, 6 the run records of F, S, Y, 7 gate0_record.json, 8 the run records of
    L, A, 9 selection_freeze_record.json, 10 st10_record.json, 11 test_evaluation_result.json and test_details/;
    the experiment record of steps 1-9 is written by the formal command (also when it stops, V1-I32), that of steps
    10-12 by the command of step 10 or 11 that stopped or completed (step 12; V1-I32);
  * the ruling's item 4 / V1-I33: for a stop at step k, every reported_values item of a step before k and every
    record the stopped command wrote (Actual.records_written) must exist -> (b); every other item is NOT_PRODUCED with
    the stop step and code -> (c); (a) the working tree is clean and HEAD is the remote branch's latest commit;
    (a) and (b) -> PASS_EARLY_STOP, otherwise FAIL. NOT_PRODUCED is counted per (reported_values entry, file): the run
    records entry gives one item per run, gate0_record.json is named by two entries, the TEST result entry names two
    paths (the JSON file and the test_details/ directory), the experiment-record entry gives one item for the record
    of steps 10-12 when k < 10. The data-auditor's own entry (audit/termination_check.*) is pending, not counted.

Construction (in <tmp>, inside metrix/e1-v1/audit/, removed from the repository by the Executor afterwards): for each
case a bare repository <tmp>/<case>/remote/leotree2020/OpenMythos.git cloned from the drill clone (the repository name
the Executor's check_checkout compares), a working clone <tmp>/<case>/repo of it, the case's edits (git rm of the
records a stopped run would not have written; the experiment record(s) rewritten with the stop {code, status,
message, step} and Actual.records_written), one commit, pushed to the case's bare repository. Neither the drill clone
nor the smoke's bare repository is changed.
Usage: ic2_5_earlystop.py <repo root> <clone root> <tmp dir> <python>
"""
import json
import os
import shutil
import subprocess
import sys

REPO, CLONE, TMP, PY = sys.argv[1:5]
sys.path.insert(0, os.path.join(REPO, "metrix/e1-v1/src"))
from metrix_e1v1 import frozen as FZ          # noqa: E402  (object under test: termination.check)
from metrix_e1v1 import termination as TM     # noqa: E402

E = "metrix/e1-v1/"
RES = E + "results/"
BR = "metrix-e1-v1-protocol-v1"
GIT_ID = ["-c", "user.name=data-auditor", "-c", "user.email=data-auditor@invalid", "-c", "commit.gpgsign=false"]
STEP_FILE = {"step1_record.json": 1, "preflight_record.json": 2, "n_dev_record.json": 3, "gate_d_record.json": 4,
             "margin_record.json": 5, "gate0_record.json": 7, "selection_freeze_record.json": 9,
             "st10_record.json": 10, "test_evaluation_result.json": 11, "test_details/": 11}
STEP_METHOD = {"Z0": 4, "P+": 4, "F": 6, "S": 6, "Y": 6, "L": 8, "A": 8}
EXP2 = "experiment record of steps 10-12"


def git(cwd, *args):
    r = subprocess.run(["git", *GIT_ID, "-C", cwd, *args], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("git %s: %s" % (" ".join(args), r.stderr))
    return r.stdout


def run_names():
    dose = json.load(open(os.path.join(CLONE, E + "DOSE_SPACE.json"), encoding="utf-8"))
    out = []
    for m in ("Z0", "P+", "F", "S", "Y", "L", "A"):
        seeds = dose["controls"][m]["seeds"] if m in ("Z0", "P+") else dose["seeds"]["training_seeds"]
        out += ["%s-seed%d" % (m, s) for s in seeds]
    return out


RUNS = run_names()


def step_of(rel):
    name = rel[len(RES):]
    if name.startswith("runs/"):
        return STEP_METHOD[name[5:].split("-seed")[0]]
    return STEP_FILE[name]


def items():
    """[(entry value, file)] of DATA_MANIFEST.json reported_values (clone), the auditor's entry left out."""
    dm = json.load(open(os.path.join(CLONE, E + "DATA_MANIFEST.json"), encoding="utf-8"))
    out = []
    for e in dm["reported_values"]:
        f = e["file"]
        if f.startswith(E + "audit/termination_check."):
            continue
        if "<run>" in f:
            out += [(e["value"], f.replace("<run>", rn)) for rn in RUNS]
        elif f.endswith("experiment_record_*.json"):
            out.append((e["value"], "EXP"))
        else:
            out += [(e["value"], x.strip()) for x in f.split(" and ")]
    return out


ITEMS = items()


def expected(k, written, present):
    """The auditor's expectation for a stop at step k: (required files, NOT_PRODUCED pairs)."""
    req, notp = set(), set()
    for v, f in ITEMS:
        if f == "EXP":
            if k < 10:
                notp.add((v, EXP2))
            continue
        if step_of(f) < k or f in written:
            req.add(f)
        elif f not in present:
            notp.add((v, f))
    return req, notp


def write_json(p, d):
    with open(p, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(d, ensure_ascii=False, indent=1, sort_keys=True) + "\n")


def exp_path(repo, part):
    d = os.path.join(repo, RES)
    return os.path.join(d, next(x for x in sorted(os.listdir(d)) if x.startswith("experiment_record_%s_" % part)))


def make(case):
    base = os.path.join(TMP, case)
    shutil.rmtree(base, ignore_errors=True)
    bare = os.path.join(base, "remote", "leotree2020", "OpenMythos.git")
    os.makedirs(os.path.dirname(bare))
    subprocess.run(["git", "clone", "-q", "--bare", "--branch", BR, CLONE, bare], check=True, capture_output=True)
    repo = os.path.join(base, "repo")
    subprocess.run(["git", "clone", "-q", "--branch", BR, bare, repo], check=True, capture_output=True)
    return repo


def remove(repo, rels):
    rels = [r for r in rels if os.path.exists(os.path.join(repo, r.rstrip("/")))]
    if rels:
        git(repo, "rm", "-q", "-r", "--", *rels)


def set_stop(repo, part, code, status, step, written, actual_extra=None, drop_step=False):
    p = exp_path(repo, part)
    d = json.load(open(p, encoding="utf-8"))
    t = d["template"]
    stop = {"code": code, "status": status, "message": "constructed by the data-auditor (stop %s at step %s)" % (
        code, step), "step": step}
    if drop_step:
        stop.pop("step")
    t["Stop Conditions"]["stop"] = stop
    t["Status"] = status or "BLOCKED"
    a = {"records_written": sorted(written)}
    a.update(actual_extra or {})
    t["Actual"] = a
    write_json(p, d)


def commit_push(repo, msg):
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "data-auditor construction: %s (not a result)" % msg)
    git(repo, "push", "-q", "origin", "HEAD:refs/heads/%s" % BR)


def later_than(k):
    """Repository paths of the records a run stopped at step k did not write (step >= k), to be removed."""
    out = [f for v, f in ITEMS if f != "EXP" and step_of(f) >= k]
    return sorted(set(out))


FZL = FZ.load()
RESULTS = []


def judge(case, repo, k, code, written, want_result, note=""):
    present = {f for v, f in ITEMS if f != "EXP" and os.path.exists(os.path.join(repo, f.rstrip("/")))}
    req, notp = expected(k, set(written), present)
    missing_req = sorted(f for f in req if f not in present)
    out = TM.check(FZL, repo)
    got_np = set()
    for p in out["not_produced"]:
        f = EXP2 if "experiment_record_*.json" in p["file"] and "10-12" in p["file"] else p["file"]
        got_np.add((p["value"], f))
    meta_ok = all(p["stop_step"] == k and p["stop_code"] == code for p in out["not_produced"])
    cli = subprocess.run([PY, os.path.join(REPO, E + "run_v1.py"), "termination-check", "--root", repo],
                         capture_output=True, text=True, cwd=TMP)
    lines = cli.stdout.splitlines()
    res_line = next((ln for ln in lines if ln.startswith("termination-check result:")), None)
    last = lines[-1] if lines else ""
    print("\n=== case %s: stop %s at step %s%s" % (case, code, k, (" -- " + note) if note else ""))
    print("  auditor: required %d files (missing among them: %s); NOT_PRODUCED expected %d; result expected %s" % (
        len(req), missing_req or "none", len(notp), want_result))
    print("  object : result %s; early_stop %s; git_checked %s; NOT_PRODUCED %d; problems %d" % (
        out["result"], {k_: out["early_stop"][k_] for k_ in ("step", "code", "status")} if out["early_stop"] else None,
        out["git_checked"], len(out["not_produced"]), len(out["problems"])))
    for p in out["problems"]:
        print("    PROBLEM (object): %s: %s" % (p["value"][:50], p["problem"][:220]))
    print("  run_v1.py termination-check (CLI, the RUNBOOK command): exit %d; %r; last line %r" % (
        cli.returncode, res_line, last))
    ok_res = out["result"] == want_result and res_line == "termination-check result: %s" % want_result and \
        last == "RESULT: %s" % ("PASS" if want_result in ("PASS", "PASS_EARLY_STOP") else "FAIL") and \
        cli.returncode == (0 if want_result in ("PASS", "PASS_EARLY_STOP") else 1)
    print("  [%s] conclusion %s (object and CLI)" % ("OK" if ok_res else "MISMATCH", want_result))
    RESULTS.append(("%s conclusion" % case, ok_res))
    if want_result == "PASS_EARLY_STOP" or note.startswith("NOT_PRODUCED compared"):
        extra, lack = sorted(got_np - notp), sorted(notp - got_np)
        ok_np = not extra and not lack and meta_ok
        print("  [%s] NOT_PRODUCED: expected %d, object %d, only in the object %d, only expected %d; every entry names "
              "step %s and code %s: %s" % ("OK" if ok_np else "MISMATCH", len(notp), len(got_np), len(extra), len(lack),
                                            k, code, meta_ok))
        for v, f in extra:
            print("     only in the object: %s | %s" % (f, v[:60]))
        for v, f in lack:
            print("     only expected:      %s | %s" % (f, v[:60]))
        print("  NOT_PRODUCED (object, as printed by the CLI):")
        for ln in lines:
            if ln.startswith("NOT_PRODUCED:"):
                print("     " + ln[:170])
        RESULTS.append(("%s NOT_PRODUCED list" % case, ok_np))
        if want_result == "PASS_EARLY_STOP":
            ok_p = not out["problems"] and not missing_req
            RESULTS.append(("%s no problem, nothing required missing" % case, ok_p))
            print("  [%s] no problem reported and no required file missing" % ("OK" if ok_p else "MISMATCH"))
    return out


def main():
    os.makedirs(TMP, exist_ok=True)
    print("drill clone %s HEAD %s" % (CLONE, git(CLONE, "rev-parse", "HEAD").strip()))
    print("reported_values items (entry, file) without the auditor's entry: %d; runs %d" % (len(ITEMS), len(RUNS)))
    print("object under test: termination.check of %s (in process) and %s termination-check --root <case>" % (
        os.path.join(REPO, E + "src/metrix_e1v1/termination.py"), os.path.join(REPO, E + "run_v1.py")))
    all_steps19 = [f for v, f in ITEMS if f != "EXP" and step_of(f) <= 9]
    zp = [RES + "runs/%s.json" % rn for rn in RUNS if rn.split("-seed")[0] in ("Z0", "P+")]
    w6 = sorted({RES + x for x in ("step1_record.json", "preflight_record.json", "n_dev_record.json",
                                   "gate_d_record.json", "margin_record.json")} | set(zp) | {RES + "runs/F-seed101.json"})
    test_extra = [E + "audit/st10_test_counts.json"]

    def st3(case, after=None, drop_step=False, written=w6, code="ST3", status="PIPELINE_NOT_QUALIFIED"):
        repo = make(case)
        remove(repo, [f for f in later_than(6) if f != RES + "runs/F-seed101.json"] + test_extra
               + [os.path.relpath(exp_path(repo, "steps10-12"), repo)])
        set_stop(repo, "steps1-9", code, status, 6, written, {"runs_completed": sorted(
            os.path.basename(f)[:-5] for f in written if "/runs/" in f), "smoke_stops": []}, drop_step=drop_step)
        if after:
            after(repo, "pre")
        commit_push(repo, "%s at step 6" % code)
        if after:
            after(repo, "post")
        return repo

    # ---------------------------------------------------------------- positive cases
    repo = make("P1_ST11_step2")
    w2 = [RES + "step1_record.json", RES + "preflight_record.json"]
    remove(repo, later_than(3) + test_extra + [os.path.relpath(exp_path(repo, "steps10-12"), repo)])
    set_stop(repo, "steps1-9", "ST11", "BLOCKED", 2, w2, {"runs_completed": [], "smoke_stops": []})
    commit_push(repo, "ST11 at step 2")
    judge("P1_ST11_step2", repo, 2, "ST11", w2, "PASS_EARLY_STOP")

    repo = st3("P2_ST3_step6")
    judge("P2_ST3_step6", repo, 6, "ST3", w6, "PASS_EARLY_STOP")

    repo = make("P3_ST10_step10_generate")
    remove(repo, later_than(10) + test_extra)
    set_stop(repo, "steps10-12", "ST10", "BLOCKED", 10, [], {"stopped": "constructed: D2 TEST: 1990 items, the "
                                                                       "protocol needs 2000", "test_begun": False,
                                                             "test_files_present": []})
    commit_push(repo, "ST10 at step 10 (test-generate)")
    judge("P3_ST10_step10_generate", repo, 10, "ST10", [], "PASS_EARLY_STOP")

    repo = make("P4_ST10_step11_evaluate")
    remove(repo, later_than(11))
    set_stop(repo, "steps10-12", "ST10", "BLOCKED", 11, [], {"stopped": "constructed: L6 counts of the Executor and "
                                                                       "the data-auditor differ", "test_begun": False})
    commit_push(repo, "ST10 at step 11 (test-evaluate, before the marker)")
    judge("P4_ST10_step11_evaluate", repo, 11, "ST10", [], "PASS_EARLY_STOP")

    # ---------------------------------------------------------------- negative cases (FAIL expected)
    def rm_after(rel):
        def f(repo, when):
            if when == "pre":
                remove(repo, [rel])
        return f
    repo = st3("N1_ST3_written_record_removed", after=rm_after(RES + "runs/F-seed101.json"))
    judge("N1_ST3_written_record_removed", repo, 6, "ST3", w6, "FAIL",
          "runs/F-seed101.json removed although records_written lists it")
    repo = st3("N2_ST3_earlier_step_removed", after=rm_after(RES + "margin_record.json"))
    judge("N2_ST3_earlier_step_removed", repo, 6, "ST3", w6, "FAIL", "margin_record.json (step 5) removed")

    repo = make("N3_ST10_step10_gate0_removed")
    remove(repo, later_than(10) + test_extra + [RES + "gate0_record.json"])
    set_stop(repo, "steps10-12", "ST10", "BLOCKED", 10, [], {"test_begun": False})
    commit_push(repo, "ST10 at step 10, gate0 removed")
    judge("N3_ST10_step10_gate0_removed", repo, 10, "ST10", [], "FAIL", "gate0_record.json (step 7) removed")

    repo = st3("N4_ST3_stop_without_step", drop_step=True)
    judge("N4_ST3_stop_without_step", repo, 6, "ST3", w6, "FAIL", "the stop names no step")

    def untracked(repo, when):
        if when == "post":
            with open(os.path.join(repo, E + "results/untracked_note.txt"), "w") as fh:
                fh.write("left in the working tree\n")
    repo = st3("N5_ST3_working_tree_not_clean", after=untracked)
    judge("N5_ST3_working_tree_not_clean", repo, 6, "ST3", w6, "FAIL", "an untracked file after the push ((a))")

    def unpushed(repo, when):
        if when == "post":
            git(repo, "commit", "-q", "--allow-empty", "-m", "data-auditor: a commit not pushed")
    repo = st3("N6_ST3_not_pushed", after=unpushed)
    judge("N6_ST3_not_pushed", repo, 6, "ST3", w6, "FAIL", "HEAD one commit ahead of the remote ((a))")

    repo = make("N7_ST10_step11_st10_removed")
    remove(repo, later_than(11) + [RES + "st10_record.json"])
    set_stop(repo, "steps10-12", "ST10", "BLOCKED", 11, [], {"test_begun": False})
    commit_push(repo, "ST10 at step 11, st10 record removed")
    judge("N7_ST10_step11_st10_removed", repo, 11, "ST10", [], "FAIL", "st10_record.json (step 10) removed")

    # ---------------------------------------------------------------- informational
    print("\n--- informational (no expectation from the ruling) ---")
    repo = st3("I1_crash_step6", code=None, status=None)
    out = TM.check(FZL, repo)
    print("  I1 a crash at step 6 (stop {code: None, status: None, step: 6}; the ruling's item 4 speaks of a stop "
          "condition): object result %s, early_stop %s, NOT_PRODUCED %d" % (
              out["result"], out["early_stop"] and {k: out["early_stop"][k] for k in ("step", "code", "status")},
              len(out["not_produced"])))
    n_bad = sum(1 for _, ok in RESULTS if not ok)
    print("\nRESULT item 5 (object under test termination.check / run_v1.py termination-check): %d comparisons, %d not "
          "as expected %s" % (len(RESULTS), n_bad, [c for c, ok in RESULTS if not ok] or ""))
    return 0 if not n_bad else 1


if __name__ == "__main__":
    sys.exit(main())
