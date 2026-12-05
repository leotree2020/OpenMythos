"""Leakage checks L1-L8, DEV part (protocol v1 section 3): each check detects a planted violation (the checks are not
vacuous), the L8 matcher follows its rule at the boundaries, and the command of SPLIT_MANIFEST.json prints
RESULT: FAIL and exits non-zero when a check is over its limit, and stops with ST12 before any check when a manifest or
a data file differs. No TEST question is instantiated. L7 is tested in test_data_hashes.py (test 1).

Ported from metrix/e1-pilot/tests/test_leakage.py (PROVENANCE.md)."""
import copy
import json
import os
import shutil
import subprocess
import sys

import pytest

from metrix_e1v1b import frozen as FZ
from metrix_e1v1b import leakage as LK

from conftest import SRC, V1


@pytest.fixture
def loaded(generated):
    return LK.load_data(generated["dir"])


def _over(fz, data, split_manifest=None):
    if split_manifest is not None:
        fz = copy.copy(fz)
        fz.split_manifest = split_manifest
    report = LK.run_gate0(fz, data)
    return {c for c, v in report["checks"].items() if not v["within_limit"]}, report


def test_clean_data_passes(fz, loaded):
    over, report = _over(fz, loaded)
    assert over == set() and report["result"] == "PASS"
    assert set(report["checks"]) == set(LK.CHECKS)
    assert report["checks"]["L2"]["value"] == fz.split_manifest["leakage_checks"]["L2_template_ngram"]["authoring_result"]["max"]


def _first(facts, exposure, field):
    return next(f[field] for f in facts if f["exposure"] == exposure)


def test_l3a_unread_entity_in_train_Y(fz, loaded):
    d = copy.deepcopy(loaded)
    d["train_Y"][0]["text"] += " " + _first(d["facts"], "unread", "entity").upper()      # case-insensitive
    assert _over(fz, d)[0] == {"L3a"}


def test_l3a_and_l3b_answers_in_anchor(fz, loaded):
    d = copy.deepcopy(loaded)
    d["anchor_text"][7]["text"] += " " + _first(d["facts"], "unread", "answer") + " " + _first(d["facts"], "learned", "answer")
    over, report = _over(fz, d)
    assert over == {"L3a", "L3b"}
    assert report["checks"]["L3b"]["value"] == 1


def test_l4_dev_question_in_anchor(fz, loaded):
    d = copy.deepcopy(loaded)
    d["anchor_text"][3]["text"] += " " + d["dev_qa"][5]["question"]
    assert _over(fz, d)[0] == {"L4"}


def test_l5_duplicate_string_and_fact_id(fz, loaded):
    d = copy.deepcopy(loaded)
    d["facts"][1]["answer"] = d["facts"][0]["answer"]
    over, report = _over(fz, d)
    assert "L5" in over and report["checks"]["L5"]["detail"]["duplicate_strings"] == 1
    d = copy.deepcopy(loaded)
    unread = next(f for f in d["facts"] if f["exposure"] == "unread")
    unread["fact_id"] = d["facts"][0]["fact_id"]
    assert _over(fz, d)[1]["checks"]["L5"]["detail"]["fact_id_overlap"] == 1


@pytest.mark.parametrize("part", ["D1", "D2"])
def test_l6_shared_13gram_counted_within_documents(fz, loaded, part):
    unit = loaded["general_dev"][0]["text"] if part == "D1" else loaded["d2_dev"][0]["prompt"]
    words = unit.split()[:13]
    assert len(words) == 13
    d = copy.deepcopy(loaded)
    d["anchor_text"][0]["text"] += " " + " ".join(words)
    over, report = _over(fz, d)
    assert over == {"L6"} and report["checks"]["L6"]["value"][part] >= 1
    assert report["checks"]["L6"]["value"]["D2" if part == "D1" else "D1"] == 0
    # 13 words split across two anchor documents (6 + 7) do not form a shared 13-gram
    d = copy.deepcopy(loaded)
    d["anchor_text"][0]["text"] += " " + " ".join(words[:6])
    d["anchor_text"][1]["text"] = " ".join(words[6:]) + " " + d["anchor_text"][1]["text"]
    assert _over(fz, d)[0] == set()


@pytest.mark.parametrize("part", ["D1", "D2"])
def test_l8_v1_string_in_damage_unit(fz, loaded, part):
    s = _first(loaded["facts"], "learned", "entity")
    d = copy.deepcopy(loaded)
    if part == "D1":
        d["general_dev"][4]["text"] += " (" + s.upper() + ")"
    else:
        d["d2_dev"][4]["prompt"] += "\n" + s.lower() + "."
    over, report = _over(fz, d)
    assert over == {"L8"} and report["checks"]["L8"]["value"] == {"D1": int(part == "D1"), "D2": int(part == "D2")}


def test_l8_matcher_boundaries():
    """Protocol 3 L8: case-insensitive; the characters immediately before and after must not be ASCII letters or
    digits (a text boundary counts as neither); a non-ASCII letter next to the string does not prevent a match."""
    m = LK.V1StringMatcher(["Brae", "KLT-45"])
    assert m.hits("brae") == ["Brae"]
    assert m.hits("The BRAE, and") == ["Brae"]
    assert m.hits("Braes") == [] and m.hits("xbrae") == [] and m.hits("brae1") == [] and m.hits("1brae") == []
    assert m.hits("éBraeé") == ["Brae"]
    assert m.hits("abc klt-45-x") == ["KLT-45"] and m.hits("klt-456") == []
    assert m.hits("Braes and brae") == ["Brae"]                     # a later occurrence still counts, once
    assert m.hits("") == []


def test_l1_l2_templates(fz, loaded):
    sm = copy.deepcopy(fz.split_manifest)
    dev = next(t for t in sm["templates"] if t["set"] == "DEV")
    train = next(t for t in sm["templates"] if t["set"] == "TRAIN" and t["relation"] == dev["relation"])
    dev["text"] = train["text"].rstrip(".") + "!"                 # same normalized form as a TRAIN template
    over, report = _over(fz, loaded, sm)
    assert {"L1", "L2"} <= over and report["checks"]["L2"]["value"] == 1.0


def test_l8_string_count_must_match_rule(fz, loaded):
    d = copy.deepcopy(loaded)
    d["facts"] = d["facts"][:-1]
    with pytest.raises(LK.ImplementationFail, match="L8 names 640 V1 strings, the facts have 638"):
        LK.run_gate0(fz, d)


def test_main_fail_exit(fz, generated, tmp_path, monkeypatch, capsys):
    """The command exits 1 with RESULT: FAIL when a check is over its limit. Every data file has a reference hash, so
    a planted violation is only reachable with the ST12 check of the data directory replaced (in this process)."""
    d = tmp_path / "data"
    shutil.copytree(generated["dir"], d)
    rows = FZ.read_jsonl(d / "train_F.jsonl")
    rows[0]["text"] += " " + FZ.read_jsonl(d / "dev_qa.jsonl")[0]["question"]
    (d / "train_F.jsonl").write_bytes(FZ.jsonl_bytes(rows))
    monkeypatch.setattr(FZ.Frozen, "check_data_dir", lambda self, data_dir: {})
    with pytest.raises(SystemExit) as e:
        LK.main(["--data", str(d), "--split-manifest", str(V1 / "SPLIT_MANIFEST.json"),
                 "--damage-manifest", str(V1 / "DAMAGE_MANIFEST.json"), "--out", str(d / "leakage_report.json")])
    assert e.value.code == 1 and capsys.readouterr().out.rstrip().endswith("RESULT: FAIL")
    report = json.loads((d / "leakage_report.json").read_text(encoding="utf-8"))
    assert report["checks"]["L4"]["value"] == 1 and report["result"] == "FAIL"


def _leakage_cli(d, split_manifest, damage_manifest, out):
    env = dict(os.environ, PYTHONPATH=str(SRC))
    args = ["--data", d, "--split-manifest", split_manifest, "--damage-manifest", damage_manifest, "--out", out]
    return subprocess.run([sys.executable, "-m", "metrix.e1_v1b.check_leakage", *map(str, args)], capture_output=True,
                          text=True, env=env, cwd=V1.parents[1])


def test_cli_passes_on_clean_data(generated, tmp_path):
    out = tmp_path / "leakage_report.json"
    r = _leakage_cli(generated["dir"], V1 / "SPLIT_MANIFEST.json", V1 / "DAMAGE_MANIFEST.json", out)
    assert r.returncode == 0 and r.stdout.rstrip().endswith("RESULT: PASS"), r.stdout + r.stderr
    assert json.loads(out.read_text(encoding="utf-8"))["result"] == "PASS"


@pytest.mark.parametrize("which", ["split", "damage"])
def test_cli_bad_manifest(generated, tmp_path, which):
    bad = tmp_path / "manifest.json"
    src = V1 / ("SPLIT_MANIFEST.json" if which == "split" else "DAMAGE_MANIFEST.json")
    bad.write_bytes(src.read_bytes() + b"\n")
    args = (bad, V1 / "DAMAGE_MANIFEST.json") if which == "split" else (V1 / "SPLIT_MANIFEST.json", bad)
    r = _leakage_cli(generated["dir"], *args, tmp_path / "x.json")
    assert r.returncode != 0 and r.stdout.rstrip().endswith("RESULT: FAIL"), r.stdout + r.stderr
    assert "ST12 -> BLOCKED: --%s-manifest" % which in r.stderr and "differs from" in r.stderr
    assert not (tmp_path / "x.json").exists()


def test_cli_st12_on_tampered_data(generated, tmp_path):
    """A one-byte change of train_S.jsonl stops the command with ST12 before any check."""
    d = tmp_path / "data"
    shutil.copytree(generated["dir"], d)
    raw = bytearray((d / "train_S.jsonl").read_bytes())
    i = raw.index(b'"text":"') + len(b'"text":"')
    raw[i] = raw[i] + 1
    (d / "train_S.jsonl").write_bytes(bytes(raw))
    r = _leakage_cli(d, V1 / "SPLIT_MANIFEST.json", V1 / "DAMAGE_MANIFEST.json", d / "leakage_report.json")
    assert r.returncode != 0 and r.stdout.rstrip().endswith("RESULT: FAIL"), r.stdout + r.stderr
    assert "ST12 -> BLOCKED: train_S.jsonl: canonical sha256" in r.stderr
    assert not (d / "leakage_report.json").exists()
