"""Implementation Task Order V1.0 section 6, test 14 (reported_values completeness; protocol v1 section 14;
record.py, termination.py), and the record rules (Task Order section 3: smoke output never in the formal results
directory; protocol 14: two experiment records with every field of the Pilot section 10 template).

Stage B form of test 14: a results tree built with record.result_record for every record kind (each refuses a record
that lacks a reported field), the 21 run records, two experiment records and test_details/; the termination
self-check finds every file and field of DATA_MANIFEST.json reported_values; a missing run file, a missing field or a
missing directory fails it. After the CPU smoke run of stage C the same check runs on the smoke output (Task Order
section 7). Stage C: the paths of the committed records are not ignored by this repository's .gitignore rules.
Review Gate ruling on stage C, 2026-11-29: item 4 (IC-74, V1-I33), the early stop in a throw-away git repository:
PASS_EARLY_STOP with the NOT_PRODUCED list, and FAIL when a required file is missing, the working tree is not clean,
the records are not pushed or the stop names no step; item 2 (V1-I30), every D2 row of the TEST details carries the
correct option's index.
"""
import json

import pytest

from metrix_e1v1 import mode as M
from metrix_e1v1 import record as R
from metrix_e1v1 import termination as TM
from metrix_e1v1 import train as T
from metrix_e1v1.errors import ImplementationFail
from test_testgate import box, git  # noqa: F401  (box: the throw-away repository fixture)


def _tree(fz, contract, root, mode=M.smoke_mode(2)):
    res = root / R.RESULTS_REL
    for kind, name in R.KIND_FILES.items():
        fields = {f: {} for f in R.required_fields(fz, kind)}
        rec = R.result_record(fz, mode, kind, fields)
        names = [name.replace("<run>", s.name) for s in T.run_plan(contract)] if "<run>" in name else [name]
        for n in names:
            (res / n).parent.mkdir(parents=True, exist_ok=True)
            (res / n).write_text(json.dumps(rec), encoding="utf-8")
    values = {f: "x" for f in R.template_fields(contract.pilot.protocol_text)}
    for i in (1, 2):
        values["Experiment ID"] = "E1-V1-%d" % i
        rec = R.experiment_record(fz, contract, mode, "E1-V1-%d" % i, values, {})
        (res / ("experiment_record_%d.json" % i)).write_text(json.dumps(rec), encoding="utf-8")
    st10 = json.loads((res / "st10_record.json").read_text(encoding="utf-8"))
    st10["files"] = {"test_qa.jsonl": "1" * 64, "general_test.jsonl": "2" * 64, "d2_test.jsonl": "3" * 64}
    (res / "st10_record.json").write_text(json.dumps(st10), encoding="utf-8")
    (root / "metrix/e1-v1/audit").mkdir(parents=True, exist_ok=True)
    aud = {"kind": "st10_auditor_counts", "frozen_commit": fz.record.commit, "general_test_sha256": "2" * 64,
           "d2_test_sha256": "3" * 64, "L6": {"D1": 0, "D2": 0}, "L8": {"D1": 0, "D2": 0}}
    (root / "metrix/e1-v1/audit/st10_test_counts.json").write_text(json.dumps(aud), encoding="utf-8")
    (res / "test_details").mkdir()
    (res / "test_details" / "N.json").write_text("{}", encoding="utf-8")
    return res


def test_14_every_reported_file_and_field_exists(fz, contract, tmp_path):
    _tree(fz, contract, tmp_path)
    out = TM.check(fz, tmp_path)
    assert out["result"] == "PASS", out["problems"]
    assert len(out["checked"]) >= 21 + 10 and len(out["pending"]) == 1          # the data-auditor's file is pending
    assert TM.check(fz, tmp_path, include_auditor=True)["result"] == "FAIL"
    (tmp_path / "metrix/e1-v1/audit").mkdir(parents=True, exist_ok=True)
    (tmp_path / "metrix/e1-v1/audit/termination_check.txt").write_text("RESULT: PASS\n")
    assert TM.check(fz, tmp_path, include_auditor=True)["result"] == "PASS"


def test_14_the_data_auditor_counts_are_required_with_the_st10_record(fz, contract, tmp_path):
    """V1-I24: the ST10 record holds the Executor's counts; the data-auditor's are its own file."""
    _tree(fz, contract, tmp_path)
    assert TM.check(fz, tmp_path)["result"] == "PASS"
    aud_path = tmp_path / "metrix/e1-v1/audit/st10_test_counts.json"
    good = json.loads(aud_path.read_text(encoding="utf-8"))
    # V1-I24 "the termination check reads both files" (stage C): the data-auditor's file must hold its L6 / L8
    # counts for the TEST files the ST10 record names
    for bad, want in ((dict(good, kind="other"), "is not the data-auditor's counts file"),
                      (dict(good, L8={"D1": 0}), "L8 is not {D1, D2} integer counts"),
                      (dict(good, d2_test_sha256="4" * 64), "counted other TEST files")):
        aud_path.write_text(json.dumps(bad), encoding="utf-8")
        out = TM.check(fz, tmp_path)
        assert out["result"] == "FAIL" and any(want in p["problem"] for p in out["problems"]), out["problems"]
    aud_path.unlink()
    out = TM.check(fz, tmp_path)
    assert out["result"] == "FAIL" and any("st10_test_counts.json missing" in p["problem"] for p in out["problems"])


@pytest.mark.parametrize("damage", ["run", "field", "details", "experiment"])
def test_14_a_missing_file_or_field_fails(fz, contract, tmp_path, damage):
    res = _tree(fz, contract, tmp_path)
    if damage == "run":
        (res / "runs" / "A-seed303.json").unlink()
        want = "runs/A-seed303.json missing"
    elif damage == "field":
        rec = json.loads((res / "gate_d_record.json").read_text())
        del rec["noise"]
        (res / "gate_d_record.json").write_text(json.dumps(rec))
        want = "gate_d_record.json lacks the fields ['noise']"
    elif damage == "details":
        (res / "test_details" / "N.json").unlink()
        want = "test_details/ missing or empty"
    else:
        (res / "experiment_record_2.json").unlink()
        want = "1 files"
    out = TM.check(fz, tmp_path)
    assert out["result"] == "FAIL" and any(want in p["problem"] for p in out["problems"]), out["problems"]


def test_result_record_refuses_a_missing_reported_field(fz):
    need = R.required_fields(fz, "gate_d")
    assert need == ["z0", "p_plus", "reproducibility", "noise", "gate_d"]
    with pytest.raises(ImplementationFail, match="lacks the reported fields \\['gate_d'\\]"):
        R.result_record(fz, M.FORMAL_MODE, "gate_d", {f: {} for f in need[:-1]})
    assert R.required_fields(fz, "gate0") == ["values", "comparisons", "d0_damage"]
    assert R.required_fields(fz, "run") == ["dose_points", "accounting", "checkpoints"]


def test_smoke_records_never_in_the_formal_directory(fz, tmp_path):
    rec = R.result_record(fz, M.smoke_mode(2), "margin", {"margin": {}})
    assert rec["label"] == M.SMOKE_LABEL and rec["mode"] == "smoke"
    with pytest.raises(ImplementationFail, match="refused in the formal results directory"):
        R.write_record(rec, tmp_path / R.RESULTS_REL / "margin_record.json", tmp_path)
    R.write_record(rec, tmp_path / "smoke" / "margin_record.json", tmp_path)
    formal = R.result_record(fz, M.FORMAL_MODE, "margin", {"margin": {}})
    with pytest.raises(ImplementationFail, match="formal record must be written under"):
        R.write_record(formal, tmp_path / "smoke" / "margin_record.json", tmp_path)
    R.write_record(formal, tmp_path / R.RESULTS_REL / "margin_record.json", tmp_path)


def test_experiment_record_has_every_template_field(fz, contract):
    fields = R.template_fields(contract.pilot.protocol_text)
    assert fields[0] == "Experiment ID" and "Non-claims" in fields and len(fields) == 20
    with pytest.raises(ImplementationFail, match="missing template fields"):
        R.experiment_record(fz, contract, M.FORMAL_MODE, "x", {"Experiment ID": "x"}, {})


def test_committed_record_paths_are_not_ignored_by_the_repository(fz, contract):
    """Stage C (data-auditor round 1 of the first work commit, F-1): every path the records are committed under can
    be staged in this repository -- `git check-ignore --no-index` finds no rule for any of them. The root .gitignore
    ignores every directory named "runs"; metrix/e1-v1/.gitignore re-includes results/runs/ (the reported_values
    path results/runs/<run>.json)."""
    import subprocess
    res = R.RESULTS_REL
    paths = ["%s/%s" % (res, n) for n in R.KIND_FILES.values() if "<run>" not in n]
    paths += ["%s/runs/%s.json" % (res, s.name) for s in T.run_plan(contract)]
    paths += ["%s/test_details/N.json" % res, "%s/test_evaluation_marker.json" % res,
              "%s/experiment_record_steps1-9_20261201T000000Z.json" % res, "metrix/e1-v1/audit/st10_test_counts.json",
              "metrix/e1-v1/audit/termination_check.txt", "metrix/e1-v1/approvals/02_test_generation.md"]
    r = subprocess.run(["git", "-C", str(fz.repo_root), "check-ignore", "--no-index", "-v", *paths],
                       capture_output=True, text=True)
    assert r.returncode == 1 and r.stdout == "", r.stdout
    assert len(paths) == len(R.KIND_FILES) - 1 + 21 + 6


# ------------------------------------------------------ Review Gate ruling on stage C, 2026-11-29, items 2 and 4

def test_d2_rows_of_the_test_details_need_the_correct_option_index(fz, contract, tmp_path):
    """Item 2 (V1-I30): a D2 row of results/test_details/ without the index (0-3) of the correct option, or without
    the 4 letter scores, fails the self-check; rows of parts without D2 are not concerned."""
    res = _tree(fz, contract, tmp_path)
    row = {"item": 0, "answer_index": 3, "scores": [-1.0, -2.0, -3.0, -0.5], "correct": True, "prediction": 3,
           "top2_gap": 0.5}
    (res / "test_details" / "N.json").write_text(json.dumps({"units": {"d2": [row]}}), encoding="utf-8")
    (res / "test_details" / "S-seed101.json").write_text(json.dumps({"units": {"qa": []}}), encoding="utf-8")
    assert TM.check(fz, tmp_path)["result"] == "PASS"
    for bad in ({k: v for k, v in row.items() if k != "answer_index"}, dict(row, answer_index=4),
                dict(row, answer_index=True), dict(row, scores=[-1.0, -2.0, -3.0])):
        (res / "test_details" / "N.json").write_text(json.dumps({"units": {"d2": [row, bad]}}), encoding="utf-8")
        out = TM.check(fz, tmp_path)
        assert out["result"] == "FAIL" and any("1 D2 rows without the correct option's index" in p["problem"]
                                               for p in out["problems"]), out["problems"]


def _formal_rec(fz, kind, extra=None):
    fields = {f: {} for f in R.required_fields(fz, kind)}
    return R.result_record(fz, M.FORMAL_MODE, kind, dict(fields, **(extra or {})))


def _experiment(fz, contract, part, stop, written):
    values = {f: "x" for f in R.template_fields(contract.pilot.protocol_text)}
    values["Experiment ID"] = "METRIX-E1-V1-%s-20261201T000000Z" % part
    values["Stop Conditions"] = {"protocol": "section 13", "stop": stop, "smoke_recorded": []}
    values["Actual"] = {"records_written": written}
    return R.experiment_record(fz, contract, M.FORMAL_MODE, values["Experiment ID"], values, {})


def _early(box, contract, stop_step, runs_done, stop, extra_written=(), second=None):
    """Commit and push to the box the formal records of the steps before `stop_step`, the run records of `runs_done`
    and the experiment record of steps 1-9 (and of steps 10-12 if `second` is its stop). The check is called with the
    session's Frozen (the contract reads the Pilot freeze commit, which only this repository holds) and the box as
    root, as run_smoke calls it on the smoke repository."""
    root, fzb = box
    res = R.RESULTS_REL
    kinds = {1: "step1", 2: "preflight", 3: "n_dev", 4: "gate_d", 5: "margin", 7: "gate0", 9: "selection_freeze",
             10: "st10"}
    written = []
    for k, kind in kinds.items():
        if k < stop_step:
            rel = "%s/%s" % (res, R.KIND_FILES[kind])
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            (root / rel).write_text(json.dumps(_formal_rec(fzb, kind)), encoding="utf-8")
            written.append(rel)
    for run in runs_done:
        rel = "%s/runs/%s.json" % (res, run)
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(json.dumps(_formal_rec(fzb, "run")), encoding="utf-8")
        written.append(rel)
    first_stop = stop if second is None else None
    rec = _experiment(fzb, contract, "steps1-9", first_stop, sorted(set(written) | set(extra_written)))
    (root / res / "experiment_record_steps1-9_20261201T000000Z.json").write_text(json.dumps(rec), encoding="utf-8")
    if second is not None:
        rec = _experiment(fzb, contract, "steps10-12", second, [])
        (root / res / "experiment_record_steps10-12_20261202T000000Z.json").write_text(json.dumps(rec), encoding="utf-8")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "records")
    git(root, "push", "-q", "origin", "HEAD")
    return root, fzb


ST3 = {"code": "ST3", "status": "PIPELINE_NOT_QUALIFIED", "message": "ST3 -> ...: Acc_CB(F@d0) < 0.90", "step": 6}


def test_early_stop_at_step_6_passes_with_the_not_produced_list(box, fz, contract):
    """ST3 at step 6 (V1-I33): the records of steps 1-5, the Z0 and P+ runs (step 4) and the F-seed101 run that the
    stopped command wrote are required; everything else is NOT_PRODUCED with the stop step and code; (a) holds."""
    root, fzb = _early(box, contract, 6, ["Z0-seed101", "Z0-seed202", "Z0-seed303", "P+-seed101", "P+-seed202",
                                         "P+-seed303", "F-seed101"], ST3)
    out = TM.check(fz, root)
    assert out["result"] == TM.PASS_EARLY_STOP, out["problems"]
    assert out["git_checked"] and out["early_stop"]["step"] == 6 and out["early_stop"]["code"] == "ST3"
    gone = {p["file"] for p in out["not_produced"]}
    res = R.RESULTS_REL
    assert {"%s/runs/%s.json" % (res, n) for n in ("F-seed202", "F-seed303", "S-seed101", "Y-seed303", "L-seed101",
                                                    "A-seed303")} <= gone
    assert {"%s/gate0_record.json" % res, "%s/selection_freeze_record.json" % res, "%s/st10_record.json" % res,
            "%s/test_evaluation_result.json" % res, "%s/test_details/" % res} <= gone
    assert any("steps 10-12" in f for f in gone) and len(gone) == 14 + 5 + 1
    assert all(p["stop_step"] == 6 and p["stop_code"] == "ST3" and p["status"] == TM.NOT_PRODUCED
               for p in out["not_produced"])
    assert "%s/runs/F-seed101.json" % res not in gone and "%s/margin_record.json" % res not in gone
    # code-reviewer round 1, MAJOR 2: the items of the stop step (partially executed) are labelled apart
    why = {p["file"]: p["reason"] for p in out["not_produced"]}
    assert all(why["%s/runs/%s.json" % (res, n)].startswith("the stop step (partially executed)")
               for n in ("F-seed202", "F-seed303", "S-seed101", "Y-seed303"))
    assert why["%s/runs/L-seed101.json" % res] == "step 8 not executed"
    assert why["%s/gate0_record.json" % res] == "step 7 not executed"
    assert why["%s/test_details/" % res] == "step 11 not executed"
    assert sum(1 for v in why.values() if v.startswith("the stop step")) == 8          # F 202, 303; S, Y x 3
    # (b): a required file missing
    git(root, "rm", "-q", "%s/margin_record.json" % res)
    git(root, "commit", "-q", "-m", "drop")
    git(root, "push", "-q", "origin", "HEAD")
    out = TM.check(fz, root)
    assert out["result"] == "FAIL" and any("margin_record.json missing" in p["problem"] for p in out["problems"])
    git(root, "revert", "--no-edit", "HEAD")
    git(root, "push", "-q", "origin", "HEAD")
    assert TM.check(fz, root)["result"] == TM.PASS_EARLY_STOP
    # (a): an untracked file, then an unpushed commit
    (root / "stray.txt").write_text("x", encoding="utf-8")
    out = TM.check(fz, root)
    assert out["result"] == "FAIL" and any("not clean" in p["problem"] for p in out["problems"])
    git(root, "add", "stray.txt")
    git(root, "commit", "-q", "-m", "stray")
    out = TM.check(fz, root)
    assert out["result"] == "FAIL" and any("is not the latest commit" in p["problem"] for p in out["problems"])


def test_early_stop_a_written_record_of_the_stop_step_is_required(box, fz, contract):
    """A record that the stopped command lists as written must exist (here the Gate 0 record of an ST19 stop at
    step 7); a stop that names no step fails."""
    res = R.RESULTS_REL
    st19 = {"code": "ST19", "status": "PIPELINE_NOT_QUALIFIED", "message": "Gate 0 not met", "step": 7}
    runs = ["%s-seed%d" % (m, s) for m in ("Z0", "P+", "F", "S", "Y") for s in (101, 202, 303)]
    root, fzb = _early(box, contract, 7, runs, st19, extra_written=["%s/gate0_record.json" % res])
    out = TM.check(fz, root)
    assert out["result"] == "FAIL" and any("gate0_record.json missing" in p["problem"] for p in out["problems"])
    assert "%s/gate0_record.json" % res not in {p["file"] for p in out["not_produced"]}
    no_step = dict(st19)
    del no_step["step"]
    root, fzb = _early(box, contract, 7, runs, no_step)
    out = TM.check(fz, root)
    assert out["result"] == "FAIL" and any("the stop names no step" in p["problem"] for p in out["problems"])


def test_early_stop_at_step_10_needs_both_experiment_records(box, fz, contract):
    """test-generate stopped with ST10 (too few TEST units, IC-50): steps 1-9 complete, the record of steps 10-12 names
    the stop at step 10; the ST10 record, the TEST result and details are NOT_PRODUCED."""
    st10 = {"code": "ST10", "status": "BLOCKED", "message": "D2 TEST: 799 items", "step": 10}
    runs = [s.name for s in T.run_plan(contract)]
    root, fzb = _early(box, contract, 10, runs, None, second=st10)
    out = TM.check(fz, root)
    assert out["result"] == TM.PASS_EARLY_STOP, out["problems"]
    res = R.RESULTS_REL
    assert {p["file"] for p in out["not_produced"]} == {"%s/st10_record.json" % res,
                                                        "%s/test_evaluation_result.json" % res,
                                                        "%s/test_details/" % res}
    assert out["early_stop"]["file"].endswith("experiment_record_steps10-12_20261202T000000Z.json")


@pytest.mark.parametrize("stop", [{"code": None, "status": None, "message": "crash: KeyError('x')", "step": 6},
                                  {"code": None, "status": "BLOCKED", "message": "the run record was not pushed",
                                   "step": 6}])
def test_early_stop_without_a_stop_code_fails(box, fz, contract, stop):
    """code-reviewer round 1, MAJOR 1: the ruling covers a run that ended because of a stop condition; a recorded
    stop without a stop code (a crash, a refusal or a failed push) is not one, so the check fails and names why,
    with (a) and (b) otherwise holding."""
    runs = ["Z0-seed101", "Z0-seed202", "Z0-seed303", "P+-seed101", "P+-seed202", "P+-seed303", "F-seed101"]
    root, _ = _early(box, contract, 6, runs, stop)
    out = TM.check(fz, root)
    assert out["result"] == "FAIL", out
    assert [p for p in out["problems"] if "without a stop code" in p["problem"]] and len(out["problems"]) == 1
    assert out["early_stop"]["code"] is None and out["early_stop"]["step"] == 6
