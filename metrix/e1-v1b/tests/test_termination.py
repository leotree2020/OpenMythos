"""The termination check (v1b protocol section 14, section 10 step 13; Implementation Task Order V1.0 (E1-V1B) section
1.2 (j); record.py, termination.py) and the record rules (smoke output never in the formal results or GPU trial
directory; two experiment records with every field of the Pilot section 10 template).

A results tree built with record.result_record for every record kind (each refuses a record that lacks a reported
field), the 24 run records of the plan (the L selection's runs are in l_selection_record.json), the GPU trial record
and its clock, the copies of the GPU clock and the device ledger, two experiment records and test_details/: the check
finds every file and field of TARGET_SPACE.json reported_values; a missing run file, field, directory or clock copy
fails it. The paths of the committed records are not ignored by this repository's .gitignore rules.

Early end in a throw-away git repository (v1b 14; V1-I33 as v1b keeps it; V1B-I7, V1B-I16): PASS_EARLY_STOP in the
three cases -- (a) a stop with a stop code (ST3 at step 6, ST10 at step 10, ST21 at step 9 with the seeds NOT_RUN),
(b) the Owner's pushed decision test_declined with no TEST record, (c) a main seed NOT_RUN after a method early end --
with the NOT_PRODUCED and NOT_RUN lists; FAIL when a required file is missing, the working tree is not clean, the
records are not pushed, the stop names no step or has no stop code. L EXCLUDED alone is not an early end (PASS). Every
D2 row of the TEST details carries the correct option's index (V1-I30).

Copied from metrix/e1-v1/tests/test_termination.py (commit a8de7a43) and rewritten for v1b.
"""
import json
import subprocess

import pytest

from metrix_e1v1b import approvals as AP
from metrix_e1v1b import mode as M
from metrix_e1v1b import record as R
from metrix_e1v1b import termination as TM
from metrix_e1v1b import train as T
from metrix_e1v1b.errors import ImplementationFail
from test_testgate import approval, box, git  # noqa: F401  (box: the throw-away repository fixture)

RES = R.RESULTS_REL
TRIAL = R.GPU_TRIAL_REL
CLOCKS = (RES + "/gpu_clock.json", RES + "/device_ledger.json", TRIAL + "/gpu_clock.json")


def _plan_runs(contract):
    """The runs with a run record (results/runs/<run>.json): the plan without the L selection."""
    return [s.name for s in T.run_plan(contract) if s.method in TM.STEP_OF_METHOD]


# a test_load_precheck in the layout of test_data.test_load_values (V1B-I19)
LOAD = {"parts": {p: {"batch_size": 8, "dev": 100, "test": 90, "over": False} for p in ("qa", "d1", "d2")},
        "ratio": "3/2", "note": "x"}


def _write(root, rel, obj):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(obj if isinstance(obj, str) else json.dumps(obj), encoding="utf-8")


def _tree(fz, contract, root, mode=M.smoke_mode(2), skip=(), sel_extra=None):
    """Every reported file of a complete run (steps T, 1-12) under `root`; runs in `skip` are not written; `sel_extra`
    replaces fields of the selection freeze record."""
    for kind, rel in R.KIND_FILES.items():
        fields = {f: {} for f in R.required_fields(fz, kind)}
        if kind == "selection_freeze" and sel_extra:
            fields.update(sel_extra)
        rec = R.result_record(fz, mode, kind, fields)
        names = [rel.replace("<run>", n) for n in _plan_runs(contract) if n not in skip] if "<run>" in rel else [rel]
        for n in names:
            _write(root, n, rec)
    for rel in CLOCKS:
        _write(root, rel, {"clock": "copy"})
    values = {f: "x" for f in R.template_fields(contract.pilot.protocol_text)}
    for i in (1, 2):
        values["Experiment ID"] = "E1-V1B-%d" % i
        rec = R.experiment_record(fz, contract, mode, "E1-V1B-%d" % i, values, {})
        _write(root, "%s/experiment_record_%d.json" % (RES, i), rec)
    st10 = json.loads((root / RES / "st10_record.json").read_text(encoding="utf-8"))
    st10["files"] = {"test_qa.jsonl": "1" * 64, "general_test.jsonl": "2" * 64, "d2_test.jsonl": "3" * 64}
    st10["test_load_precheck"] = LOAD
    _write(root, RES + "/st10_record.json", st10)
    aud = {"kind": "st10_auditor_counts", "frozen_commit": fz.record.commit, "general_test_sha256": "2" * 64,
           "d2_test_sha256": "3" * 64, "L6": {"D1": 0, "D2": 0}, "L8": {"D1": 0, "D2": 0}}
    _write(root, "metrix/e1-v1b/audit/st10_test_counts.json", aud)
    _write(root, RES + "/test_details/N.json", "{}")
    return root / RES


def test_14_every_reported_file_and_field_exists(fz, contract, tmp_path):
    _tree(fz, contract, tmp_path)
    out = TM.check(fz, tmp_path)
    assert out["result"] == "PASS", out["problems"]
    assert out["early_stop"] is None and out["not_run"] == out["excluded"] == out["not_produced"] == []
    files = {rel for rel, _ in out["checked"]}
    assert {RES + "/runs/%s.json" % n for n in _plan_runs(contract)} <= files and len(_plan_runs(contract)) == 24
    assert set(CLOCKS) | {TRIAL + "/trial_record.json", RES + "/l_selection_record.json"} <= files
    assert len(files) == 24 + 11 + 3 + 2           # runs, the other kinds, clocks, experiments (a directory: not listed)
    assert len(out["pending"]) == 1                             # the data-auditor's file
    assert TM.check(fz, tmp_path, include_auditor=True)["result"] == "FAIL"
    _write(tmp_path, "metrix/e1-v1b/audit/termination_check.txt", "RESULT: PASS\n")
    assert TM.check(fz, tmp_path, include_auditor=True)["result"] == "PASS"


def test_14_the_data_auditor_counts_are_required_with_the_st10_record(fz, contract, tmp_path):
    """V1-I24: the ST10 record holds the Executor's counts; the data-auditor's are its own file."""
    _tree(fz, contract, tmp_path)
    assert TM.check(fz, tmp_path)["result"] == "PASS"
    aud_path = tmp_path / "metrix/e1-v1b/audit/st10_test_counts.json"
    good = json.loads(aud_path.read_text(encoding="utf-8"))
    for bad, want in ((dict(good, kind="other"), "is not the data-auditor's counts file"),
                      (dict(good, L8={"D1": 0}), "L8 is not {D1, D2} integer counts"),
                      (dict(good, d2_test_sha256="4" * 64), "counted other TEST files")):
        aud_path.write_text(json.dumps(bad), encoding="utf-8")
        out = TM.check(fz, tmp_path)
        assert out["result"] == "FAIL" and any(want in p["problem"] for p in out["problems"]), out["problems"]
    aud_path.unlink()
    out = TM.check(fz, tmp_path)
    assert out["result"] == "FAIL" and any("st10_test_counts.json missing" in p["problem"] for p in out["problems"])


@pytest.mark.parametrize("damage", ["run", "field", "details", "experiment", "clock", "ledger", "trial", "trial_clock",
                                    "l_selection"])
def test_14_a_missing_file_or_field_fails(fz, contract, tmp_path, damage):
    """Every reported file, the GPU trial's and the clock copies included (Task Order 1.2 (j): gpu_clock.json and
    device_ledger.json in every segment-end commit)."""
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
    elif damage == "experiment":
        (res / "experiment_record_2.json").unlink()
        want = "1 files"
    elif damage == "clock":
        (res / "gpu_clock.json").unlink()
        want = "results/gpu_clock.json missing"
    elif damage == "ledger":
        (res / "device_ledger.json").unlink()
        want = "results/device_ledger.json missing"
    elif damage == "trial":
        p = tmp_path / TRIAL / "trial_record.json"
        rec = json.loads(p.read_text())
        del rec["decision"]
        p.write_text(json.dumps(rec))
        want = "trial_record.json lacks the fields ['decision']"
    elif damage == "trial_clock":
        (tmp_path / TRIAL / "gpu_clock.json").unlink()
        want = "gpu_trial/gpu_clock.json missing"
    else:
        rec = json.loads((res / "l_selection_record.json").read_text())
        del rec["selection"]
        (res / "l_selection_record.json").write_text(json.dumps(rec))
        want = "l_selection_record.json lacks the fields ['selection']"
    out = TM.check(fz, tmp_path)
    assert out["result"] == "FAIL" and any(want in p["problem"] for p in out["problems"]), out["problems"]


def test_14_selection_freeze_record_fields(fz, contract, tmp_path):
    """v1b 6.8 / reported_values: the selection freeze record carries the L selection, iso, comparability, DEV
    comparisons, D2c, G-D5, the TEST list, the NOT_RUN seeds, the early stop and the v1 equality report."""
    assert R.required_fields(fz, "selection_freeze") == ["l_selection", "iso", "comparable", "dev_comparisons", "d2c",
                                                         "g_d5", "test_checkpoints", "not_run", "early_stop",
                                                         "v1_equality"]
    res = _tree(fz, contract, tmp_path)
    rec = json.loads((res / "selection_freeze_record.json").read_text())
    del rec["v1_equality"], rec["not_run"]
    (res / "selection_freeze_record.json").write_text(json.dumps(rec))
    out = TM.check(fz, tmp_path)
    assert out["result"] == "FAIL" and any("lacks the fields ['not_run', 'v1_equality']" in p["problem"]
                                           for p in out["problems"]), out["problems"]


def test_result_record_refuses_a_missing_reported_field(fz):
    need = R.required_fields(fz, "gate_d")
    assert need == ["z0", "p_plus", "reproducibility", "noise", "gate_d"]
    with pytest.raises(ImplementationFail, match="lacks the reported fields \\['gate_d'\\]"):
        R.result_record(fz, M.FORMAL_MODE, "gate_d", {f: {} for f in need[:-1]})
    assert R.required_fields(fz, "gate0") == ["values", "comparisons", "d0_damage"]
    assert R.required_fields(fz, "run") == ["checks", "evaluations", "accounting", "checkpoints"]
    assert R.required_fields(fz, "gpu_trial") == ["parts", "device", "decision"]
    assert R.required_fields(fz, "l_selection") == ["candidates", "selection"]


def test_smoke_records_never_in_the_formal_directories(fz, tmp_path):
    rec = R.result_record(fz, M.smoke_mode(2), "margin", {"margin": {}})
    assert rec["label"] == M.SMOKE_LABEL and rec["mode"] == "smoke"
    with pytest.raises(ImplementationFail, match="refused in the formal directory"):
        R.write_record(rec, tmp_path / RES / "margin_record.json", tmp_path)
    trial = R.result_record(fz, M.smoke_mode(2), "gpu_trial", {"parts": {}, "device": {}, "decision": {}})
    with pytest.raises(ImplementationFail, match="refused in the formal directory"):
        R.write_record(trial, tmp_path / TRIAL / "trial_record.json", tmp_path)
    R.write_record(rec, tmp_path / "smoke" / "margin_record.json", tmp_path)
    formal = R.result_record(fz, M.FORMAL_MODE, "margin", {"margin": {}})
    with pytest.raises(ImplementationFail, match="formal [a-z_]* ?record must be written under"):
        R.write_record(formal, tmp_path / "smoke" / "margin_record.json", tmp_path)
    with pytest.raises(ImplementationFail, match="formal [a-z_]* ?record must be written under"):
        R.write_record(formal, tmp_path / TRIAL / "margin_record.json", tmp_path)
    R.write_record(formal, tmp_path / RES / "margin_record.json", tmp_path)
    ftrial = R.result_record(fz, M.FORMAL_MODE, "gpu_trial", {"parts": {}, "device": {}, "decision": {}})
    with pytest.raises(ImplementationFail, match="formal [a-z_]* ?record must be written under"):
        R.write_record(ftrial, tmp_path / RES / "trial_record.json", tmp_path)
    R.write_record(ftrial, tmp_path / TRIAL / "trial_record.json", tmp_path)


def test_experiment_record_has_every_template_field(fz, contract):
    fields = R.template_fields(contract.pilot.protocol_text)
    assert fields[0] == "Experiment ID" and "Non-claims" in fields and len(fields) == 20
    with pytest.raises(ImplementationFail, match="missing template fields"):
        R.experiment_record(fz, contract, M.FORMAL_MODE, "x", {"Experiment ID": "x"}, {})


def test_committed_record_paths_are_not_ignored_by_the_repository(fz, contract):
    """Every path the records are committed under can be staged in this repository -- `git check-ignore --no-index`
    finds no rule for any of them. The root .gitignore ignores every directory named "runs"; metrix/e1-v1b/.gitignore
    re-includes results/runs/ (the reported_values path results/runs/<run>.json)."""
    paths = [rel for rel in R.KIND_FILES.values() if "<run>" not in rel]
    paths += ["%s/runs/%s.json" % (RES, n) for n in _plan_runs(contract)]
    paths += list(CLOCKS)
    paths += ["%s/test_details/N.json" % RES, "%s/test_evaluation_marker.json" % RES,
              "%s/experiment_record_steps1-9_20261201T000000Z.json" % RES, "metrix/e1-v1b/audit/st10_test_counts.json",
              "metrix/e1-v1b/audit/termination_check.txt", "metrix/e1-v1b/approvals/02_test_generation.md",
              "metrix/e1-v1b/approvals/04_test_declined.md", "metrix/e1-v1b/approvals/05_gpu_trial_redo.md"]
    r = subprocess.run(["git", "-C", str(fz.repo_root), "check-ignore", "--no-index", "-v", *paths],
                       capture_output=True, text=True)
    assert r.returncode == 1 and r.stdout == "", r.stdout
    assert len(paths) == len(R.KIND_FILES) - 1 + 24 + 3 + 8


def test_d2_rows_of_the_test_details_need_the_correct_option_index(fz, contract, tmp_path):
    """V1-I30: a D2 row of results/test_details/ without the index (0-3) of the correct option, or without the 4
    letter scores, fails the self-check; rows of parts without D2 are not concerned."""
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


def test_l_excluded_is_not_an_early_end(fz, contract, tmp_path):
    """v1b 6.9: L EXCLUDED by the L selection -- the L runs are listed as EXCLUDED, not missing; the conclusion stays
    PASS (steps 1-12 ran, no seed NOT_RUN), no git check needed."""
    _tree(fz, contract, tmp_path, skip=("L-seed101", "L-seed202", "L-seed303"),
          sel_extra={"l_selection": {"excluded": True, "selected_learning_rate": None}})
    out = TM.check(fz, tmp_path)
    assert out["result"] == "PASS", out["problems"]
    assert [x["run"] for x in out["excluded"]] == ["L-seed101", "L-seed202", "L-seed303"]
    assert out["not_run"] == [] and out["not_produced"] == []
    _tree(fz, contract, tmp_path / "other", skip=("L-seed101",))
    out = TM.check(fz, tmp_path / "other")
    assert out["result"] == "FAIL" and any("runs/L-seed101.json missing" in p["problem"] for p in out["problems"])


def test_14_the_st10_record_needs_the_test_load_precheck_values(fz, contract, generated, tok, data_rows, tmp_path):
    """V1B-I19 (data-auditor, work commit 2, round 1, BLOCKER): the value of the st10 entry of reported_values names the
    TEST memory pre-check values (V1-I35), which are test_load_precheck of the ST10 record; the check requires the field
    and its layout. The formal values (test_data.test_load_values) and the smoke's made-up ones have that layout."""
    from metrix_e1v1b import evaluate as E
    from metrix_e1v1b import synthetic as SY
    from metrix_e1v1b import test_data as TD
    from test_evaluate import _made_up_test_rows
    res = _tree(fz, contract, tmp_path)
    p = res / "st10_record.json"
    good = json.loads(p.read_text(encoding="utf-8"))
    assert TM.check(fz, tmp_path)["result"] == "PASS"
    _write(tmp_path, RES + "/st10_record.json", {k: v for k, v in good.items() if k != "test_load_precheck"})
    out = TM.check(fz, tmp_path)
    assert out["result"] == "FAIL" and any("lacks the fields ['test_load_precheck']" in x["problem"]
                                           for x in out["problems"]), out
    bad_parts = dict(LOAD, parts={k: v for k, v in LOAD["parts"].items() if k != "d2"})
    bad_over = dict(LOAD, parts=dict(LOAD["parts"], qa=dict(LOAD["parts"]["qa"], over=0)))
    for value, want in ((None, "test_load_precheck is null"), (bad_parts, "parts ['d1', 'qa'], expected"),
                        (bad_over, "part qa: values"), (dict(LOAD, ratio="1.5"), "ratio '1.5', expected '3/2'")):
        _write(tmp_path, RES + "/st10_record.json", dict(good, test_load_precheck=value))
        out = TM.check(fz, tmp_path)
        assert out["result"] == "FAIL" and any(want in x["problem"] for x in out["problems"]), (want, out["problems"])
    assert R.TEST_LOAD_PARTS == E.TEST_LOAD_PARTS and R.TEST_LOAD_RATIO == str(E.TEST_LOAD_RATIO)
    assert "test_load_precheck" in R.required_fields(fz, "st10")
    formal = TD.test_load_values(fz, tok, generated["dir"], _made_up_test_rows(data_rows))
    assert R.test_load_problems(json.loads(json.dumps(formal))) == [] and formal["parts"]
    assert R.test_load_problems(json.loads(json.dumps(SY.synthetic_test_load()))) == []


# ----------------------------------------------------------------------------------- early end in a git repository

def _formal_rec(fz, kind, extra=None):
    fields = {f: {} for f in R.required_fields(fz, kind)}
    if kind == "st10":
        fields["test_load_precheck"] = LOAD                                          # V1B-I19
    return R.result_record(fz, M.FORMAL_MODE, kind, dict(fields, **(extra or {})))


def _experiment(fz, contract, part, stop, written, actual=None):
    values = {f: "x" for f in R.template_fields(contract.pilot.protocol_text)}
    values["Experiment ID"] = "METRIX-E1-V1B-%s-20261201T000000Z" % part
    values["Stop Conditions"] = {"protocol": "section 13", "stop": stop, "smoke_recorded": []}
    values["Actual"] = dict(actual or {}, records_written=written)
    return R.experiment_record(fz, contract, M.FORMAL_MODE, values["Experiment ID"], values, {})


KIND_STEP = {"gpu_trial": TM.STEP_T, "step1": 1, "preflight": 2, "n_dev": 3, "gate_d": 4, "margin": 5, "gate0": 7,
             "l_selection": TM.STEP_7A, "selection_freeze": 9, "st10": 10}


def _push(root, message="records"):
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", message)
    git(root, "push", "-q", "origin", "HEAD")


def _early(box, contract, stop_step, runs_done, stop, extra_written=(), second=None, sel_extra=None, actual=None,
           step_records=None):
    """Commit and push to the box the formal records of the steps before `stop_step` (or those of `step_records`),
    the GPU trial's clock and the clock copies, the run records of `runs_done` and the experiment record of steps 1-9
    (and of steps 10-12 if `second` is its stop). The check is called with the session's Frozen and the box as root,
    as run_smoke calls it on the smoke repository."""
    root, fzb = box
    written = []
    kinds = step_records if step_records is not None else [k for k, s in KIND_STEP.items() if s < stop_step]
    for kind in kinds:
        rel = R.KIND_FILES[kind]
        _write(root, rel, _formal_rec(fzb, kind, sel_extra if kind == "selection_freeze" else None))
        written.append(rel)
    for rel in CLOCKS:
        if TM.step_of(rel, []) < stop_step:
            _write(root, rel, {"clock": "copy"})
    for run in runs_done:
        rel = "%s/runs/%s.json" % (RES, run)
        _write(root, rel, _formal_rec(fzb, "run"))
        written.append(rel)
    first_stop = stop if second is None else None
    _write(root, RES + "/experiment_record_steps1-9_20261201T000000Z.json",
           _experiment(fzb, contract, "steps1-9", first_stop, sorted(set(written) | set(extra_written)), actual))
    if second is not None:
        _write(root, RES + "/experiment_record_steps10-12_20261202T000000Z.json",
               _experiment(fzb, contract, "steps10-12", second, []))
    _push(root)
    return root, fzb


def _runs(*methods):
    return ["%s-seed%d" % (m, s) for m in methods for s in (101, 202, 303)]


ST3 = {"code": "ST3", "status": "PIPELINE_NOT_QUALIFIED", "message": "ST3 -> ...: Acc_CB(F@d0) < 0.90", "step": 6}


def test_early_stop_at_step_6_passes_with_the_not_produced_list(box, fz, contract):
    """Case (a), ST3 at step 6 (V1-I33): the GPU trial's files, the records of steps 1-5, the clock copies, the Z0 and
    P+ runs (step 4) and the F_d0-seed101 run that the stopped command wrote are required; everything else is
    NOT_PRODUCED with the stop step and code; (i) holds."""
    root, fzb = _early(box, contract, 6, _runs("Z0", "P+") + ["F_d0-seed101"], ST3)
    out = TM.check(fz, root)
    assert out["result"] == TM.PASS_EARLY_STOP, out["problems"]
    assert out["git_checked"] and out["early_stop"]["step"] == 6 and out["early_stop"]["code"] == "ST3"
    assert out["early_stop"]["case"] == "a" and out["not_run"] == []
    gone = {p["file"] for p in out["not_produced"]}
    at_stop = {"%s/runs/%s.json" % (RES, n) for n in ["F_d0-seed202", "F_d0-seed303"] + _runs("S", "Y")}
    later = {"%s/runs/%s.json" % (RES, n) for n in _runs("F", "A", "L")}
    steps = {RES + "/%s" % n for n in ("gate0_record.json", "l_selection_record.json", "selection_freeze_record.json",
                                       "st10_record.json", "test_evaluation_result.json", "test_details/")}
    assert gone == at_stop | later | steps | {RES + "/experiment_record_*.json (the record of steps 10-12)"}
    assert len(gone) == 8 + 9 + 6 + 1
    assert all(p["stop_step"] == 6 and p["stop_code"] == "ST3" and p["status"] == TM.NOT_PRODUCED
               for p in out["not_produced"])
    why = {p["file"]: p["reason"] for p in out["not_produced"]}
    assert all(why[f].startswith("the stop step (partially executed)") for f in at_stop)
    assert all(why[f] == "step 8 not executed" for f in later)
    assert why[RES + "/gate0_record.json"] == "step 7 not executed"
    assert why[RES + "/l_selection_record.json"] == "step 7.5 not executed"
    assert why[RES + "/test_details/"] == "step 11 not executed"
    # a required file missing: the GPU trial record (step T), then the device ledger copy (step 2)
    for rel in (TRIAL + "/trial_record.json", RES + "/device_ledger.json"):
        git(root, "rm", "-q", rel)
        git(root, "commit", "-q", "-m", "drop")
        git(root, "push", "-q", "origin", "HEAD")
        out = TM.check(fz, root)
        assert out["result"] == "FAIL" and any("%s missing" % rel in p["problem"] for p in out["problems"]), rel
        git(root, "revert", "--no-edit", "HEAD")
        git(root, "push", "-q", "origin", "HEAD")
    assert TM.check(fz, root)["result"] == TM.PASS_EARLY_STOP
    # (i): an untracked file, then an unpushed commit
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
    st19 = {"code": "ST19", "status": "PIPELINE_NOT_QUALIFIED", "message": "Gate 0 not met", "step": 7}
    runs = _runs("Z0", "P+", "F_d0", "S", "Y")
    root, fzb = _early(box, contract, 7, runs, st19, extra_written=[RES + "/gate0_record.json"])
    out = TM.check(fz, root)
    assert out["result"] == "FAIL" and any("gate0_record.json missing" in p["problem"] for p in out["problems"])
    assert RES + "/gate0_record.json" not in {p["file"] for p in out["not_produced"]}
    no_step = dict(st19)
    del no_step["step"]
    root, fzb = _early(box, contract, 7, runs, no_step)
    out = TM.check(fz, root)
    assert out["result"] == "FAIL" and any("the stop names no step" in p["problem"] for p in out["problems"])


def test_early_stop_at_step_10_needs_both_experiment_records(box, fz, contract):
    """test-generate stopped with ST10: steps 1-9 complete, the record of steps 10-12 names the stop at step 10; the
    ST10 record, the TEST result and details are NOT_PRODUCED."""
    st10 = {"code": "ST10", "status": "BLOCKED", "message": "D2 TEST: 799 items", "step": 10}
    root, fzb = _early(box, contract, 10, _plan_runs(contract), None, second=st10)
    out = TM.check(fz, root)
    assert out["result"] == TM.PASS_EARLY_STOP, out["problems"]
    assert {p["file"] for p in out["not_produced"]} == {RES + "/st10_record.json", RES + "/test_evaluation_result.json",
                                                        RES + "/test_details/"}
    assert out["early_stop"]["file"].endswith("experiment_record_steps10-12_20261202T000000Z.json")


def test_early_stop_st21_lists_the_not_run_seeds(box, fz, contract):
    """Case (a) with ST21 at step 9 (v1b 13 ST21, 10 c; V1B-I4, V1B-I16): F-seed101 ended F early (NEVER at 0.70),
    F's other seeds and every A and L seed are NOT_RUN (from the selection freeze record, with the trigger); steps
    1-7a and 9 records are required, the A / F / L run files that did not run are not missing; the TEST files and the
    record of steps 10-12 are NOT_PRODUCED."""
    not_run = {"F": {"202": {"status": "NOT_RUN", "reason": "method early end: F-seed101 NEVER at 0.70"},
                     "303": {"status": "NOT_RUN", "reason": "method early end: F-seed101 NEVER at 0.70"}},
               "A": {str(s): {"status": "NOT_RUN", "reason": "ST21"} for s in (101, 202, 303)},
               "L": {str(s): {"status": "NOT_RUN", "reason": "ST21"} for s in (101, 202, 303)}}
    st21 = {"code": "ST21", "status": "NOT_REACHED", "message": "ST21 -> NOT_REACHED: F not comparable at 0.70",
            "step": 9}
    runs = _runs("Z0", "P+", "F_d0", "S", "Y") + ["F-seed101"]
    root, fzb = _early(box, contract, 9, runs, st21, step_records=[k for k in KIND_STEP if k != "st10"],
                       sel_extra={"not_run": not_run, "early_stop": {"stop": "ST21"}},
                       actual={"not_run": {"F": [202, 303], "A": [101, 202, 303], "L": [101, 202, 303]}})
    out = TM.check(fz, root)
    assert out["result"] == TM.PASS_EARLY_STOP, out["problems"]
    assert out["early_stop"]["code"] == "ST21" and out["early_stop"]["step"] == 9
    assert sorted(x["run"] for x in out["not_run"]) == sorted(["F-seed202", "F-seed303"] + _runs("A", "L"))
    assert {x["run"]: x["reason"] for x in out["not_run"]}["A-seed202"] == "ST21"
    assert {p["file"] for p in out["not_produced"]} == {RES + "/st10_record.json", RES + "/test_evaluation_result.json",
                                                        RES + "/test_details/",
                                                        RES + "/experiment_record_*.json (the record of steps 10-12)"}
    # the selection freeze record is the stopped command's own record: without it the check fails
    git(root, "rm", "-q", RES + "/selection_freeze_record.json")
    _push(root, "drop")
    out = TM.check(fz, root)
    assert out["result"] == "FAIL" and any("selection_freeze_record.json missing" in p["problem"]
                                           for p in out["problems"])


def test_early_end_case_b_owner_declines_test(box, fz, contract):
    """Case (b) (v1b 14; V1B-I7): steps 1-9 complete without a stop, the decision approvals/<序号>_test_declined.md
    pushed and no TEST record: PASS_EARLY_STOP at step 10 with the TEST files NOT_PRODUCED, reason "Owner 未批准
    TEST"; with an ST10 record present the check fails; without the decision the missing TEST files fail."""
    root, fzb = _early(box, contract, 10, _plan_runs(contract), None, step_records=[k for k in KIND_STEP if k != "st10"])
    out = TM.check(fz, root)
    assert out["result"] == "FAIL" and any("st10_record.json missing" in p["problem"] for p in out["problems"])
    _write(root, AP.APPROVALS_REL + "/04_test_declined.md", approval("04", "test_declined"))
    _push(root, "decision")
    out = TM.check(fz, root)
    assert out["result"] == TM.PASS_EARLY_STOP, out["problems"]
    assert out["early_stop"]["case"] == "b" and out["early_stop"]["step"] == TM.DECLINED_STEP
    assert out["early_stop"]["code"] is None and out["not_run"] == []
    gone = {p["file"]: p["reason"] for p in out["not_produced"]}
    assert set(gone) == {RES + "/st10_record.json", RES + "/test_evaluation_result.json", RES + "/test_details/",
                         RES + "/experiment_record_*.json (the record of steps 10-12)"}
    assert all(v == "Owner 未批准 TEST: %s/04_test_declined.md" % AP.APPROVALS_REL for v in gone.values())
    _write(root, RES + "/st10_record.json", _formal_rec(fzb, "st10"))
    _push(root, "st10")
    out = TM.check(fz, root)
    assert out["result"] == "FAIL" and any("TEST records exist" in p["problem"] for p in out["problems"])


def test_early_end_case_b_a_malformed_decision_fails(box, fz, contract):
    root, fzb = _early(box, contract, 10, _plan_runs(contract), None, step_records=[k for k in KIND_STEP if k != "st10"])
    _write(root, AP.APPROVALS_REL + "/04_test_declined.md", approval("05", "test_declined"))
    _push(root, "decision")
    out = TM.check(fz, root)
    assert out["result"] == "FAIL" and any("is not '# 04_test_declined'" in p["problem"] for p in out["problems"]), out["problems"]


def test_early_end_case_c_not_run_seeds(box, fz, contract):
    """Case (c) (v1b 10 c): A-seed101 ended A early; A-seed202 and A-seed303 are NOT_RUN. Every other step ran (TEST
    included): PASS_EARLY_STOP with the NOT_RUN list and nothing NOT_PRODUCED; (i) is required (outside a git
    working tree: FAIL)."""
    root, fzb = box
    not_run = {"A": {str(s): {"status": "NOT_RUN", "reason": "method early end: A-seed101 OVERSHOOT at 0.80"}
                     for s in (202, 303)}}
    _tree(fzb, contract, root, mode=M.FORMAL_MODE, skip=("A-seed202", "A-seed303"), sel_extra={"not_run": not_run})
    _push(root)
    out = TM.check(fz, root)
    assert out["result"] == TM.PASS_EARLY_STOP, out["problems"]
    assert out["early_stop"] is None and out["not_produced"] == []
    assert [x["run"] for x in out["not_run"]] == ["A-seed202", "A-seed303"]
    plain = root.parent / "plain"
    _tree(fzb, contract, plain, skip=("A-seed202", "A-seed303"), sel_extra={"not_run": not_run})
    out = TM.check(fz, plain)
    assert out["result"] == "FAIL" and any("(i) cannot be checked" in p["problem"] for p in out["problems"])


def test_early_end_case_c_by_the_last_seed(box, fz, contract):
    """Case (c) (v1b 10 c; V1B-I16; work commit 1, code-reviewer round 1, MAJOR 1): A-seed303, the last seed, ended A
    early, so no seed is NOT_RUN; every step ran (TEST included): PASS_EARLY_STOP, not PASS, with the early end listed;
    (i) is required (outside a git working tree: FAIL). The same tree without the early end: PASS."""
    root, fzb = box
    end = [{"method": "A", "seed": 303, "reason_at_0.80": "NOT_REACHED(OVERSHOOT)", "not_run": []}]
    early = {"method_early_end": end, "stop": None, "final_status": None, "final": None, "message": None}
    _tree(fzb, contract, root, mode=M.FORMAL_MODE, sel_extra={"early_stop": early})
    _push(root)
    out = TM.check(fz, root)
    assert out["result"] == TM.PASS_EARLY_STOP, out["problems"]
    assert out["method_early_end"] == end and out["not_run"] == [] and out["not_produced"] == []
    assert out["early_stop"] is None
    plain = root.parent / "plain"
    _tree(fzb, contract, plain, sel_extra={"early_stop": early})
    out = TM.check(fz, plain)
    assert out["result"] == "FAIL" and any("(i) cannot be checked" in p["problem"] for p in out["problems"])
    other = root.parent / "other"
    _tree(fzb, contract, other, sel_extra={"early_stop": dict(early, method_early_end=[])})
    out = TM.check(fz, other)
    assert out["result"] == "PASS" and out["method_early_end"] == [], out["problems"]


@pytest.mark.parametrize("stop", [{"code": None, "status": None, "message": "crash: KeyError('x')", "step": 6},
                                  {"code": None, "status": "BLOCKED", "message": "the run record was not pushed",
                                   "step": 6}])
def test_early_stop_without_a_stop_code_fails(box, fz, contract, stop):
    """A recorded stop without a stop code (a crash, a refusal or a failed push) is not one of the cases: the check
    fails and names why, with (i) and (ii) otherwise holding."""
    root, _ = _early(box, contract, 6, _runs("Z0", "P+") + ["F_d0-seed101"], stop)
    out = TM.check(fz, root)
    assert out["result"] == "FAIL", out
    assert [p for p in out["problems"] if "without a stop code" in p["problem"]] and len(out["problems"]) == 1
    assert out["early_stop"]["code"] is None and out["early_stop"]["step"] == 6
