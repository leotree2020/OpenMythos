"""Implementation Task Order V1.0 section 6, test 14 (reported_values completeness; protocol v1 section 14;
record.py, termination.py), and the record rules (Task Order section 3: smoke output never in the formal results
directory; protocol 14: two experiment records with every field of the Pilot section 10 template).

Stage B form of test 14: a results tree built with record.result_record for every record kind (each refuses a record
that lacks a reported field), the 21 run records, two experiment records and test_details/; the termination
self-check finds every file and field of DATA_MANIFEST.json reported_values; a missing run file, a missing field or a
missing directory fails it. After the CPU smoke run of stage C the same check runs on the smoke output (Task Order
section 7).
"""
import json

import pytest

from metrix_e1v1 import mode as M
from metrix_e1v1 import record as R
from metrix_e1v1 import termination as TM
from metrix_e1v1 import train as T
from metrix_e1v1.errors import ImplementationFail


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
    (root / "metrix/e1-v1/audit").mkdir(parents=True, exist_ok=True)
    (root / "metrix/e1-v1/audit/st10_test_counts.json").write_text("{}", encoding="utf-8")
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
    (tmp_path / "metrix/e1-v1/audit/st10_test_counts.json").unlink()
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
