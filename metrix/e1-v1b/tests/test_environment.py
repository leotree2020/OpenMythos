"""Environment of the run (protocol v1 section 0; Implementation Task Order V1.0 section 4 requirements.lock): the
interpreter is the one named in requirements.lock, the library versions are those of DATA_MANIFEST.json
model.libraries, a different library version stops the run with ST8 (BLOCKED), and the E1-V1 lock pins exactly the
requirement lines of the lock the protocol adopts (DATA_MANIFEST.json model.libraries.lock; interpretation V1-I6).

Ported from metrix/e1-pilot/tests/test_environment.py (PROVENANCE.md)."""
import platform
import re

import pytest

from metrix_e1v1b import frozen as FZ
from metrix_e1v1b.errors import ImplementationFail, ST8Error

from conftest import V1


def test_python_is_the_locked_interpreter():
    lines = [ln for ln in (V1 / "requirements.lock").read_text(encoding="utf-8").splitlines()
             if re.fullmatch(r"# python: CPython \d+\.\d+\.\d+", ln)]
    assert len(lines) == 1
    assert platform.python_implementation() == "CPython"
    assert lines[0] == "# python: CPython %s" % platform.python_version()


def _requirement_lines(path):
    return [ln for ln in path.read_text(encoding="utf-8").split("\n") if not ln.startswith("#")]


def test_lock_lines_are_those_of_the_adopted_lock(fz):
    """Protocol 0: '依赖锁定沿用 metrix/e1-pilot/requirements.lock 的版本'. Every non-header line of the V1 lock is
    the corresponding line of the lock named by the frozen manifest; only the comment header differs."""
    _, lock = FZ.check_library_versions(fz.data_manifest)
    assert lock == "metrix/e1-pilot/requirements.lock"
    ours, adopted = _requirement_lines(V1 / "requirements.lock"), _requirement_lines(fz.repo_root / lock)
    assert ours == adopted and len(ours) > 100
    for lib, want in fz.data_manifest["model"]["libraries"].items():
        if lib != "lock":
            assert ("%s==%s \\" % (lib, want)) in ours, lib


def test_library_versions_match_protocol(fz):
    got, _ = FZ.check_library_versions(fz.data_manifest)
    assert sorted(got) == sorted(k for k in fz.data_manifest["model"]["libraries"] if k != "lock") == ["torch", "transformers"]


def test_library_version_mismatch_is_st8(fz):
    libs = {k: v for k, v in fz.data_manifest["model"]["libraries"].items() if k != "lock"}
    FZ.check_library_versions(fz.data_manifest, installed={k: v + "+cu130" for k, v in libs.items()})   # local tag ignored
    for lib in libs:
        wrong = dict(libs)
        wrong[lib] = libs[lib] + ".1"
        with pytest.raises(ST8Error, match="ST8 -> BLOCKED: library %s is" % lib):
            FZ.check_library_versions(fz.data_manifest, installed=wrong)
        missing = {k: v for k, v in libs.items() if k != lib}
        with pytest.raises(ST8Error, match="library %s is not installed" % lib):
            FZ.check_library_versions(fz.data_manifest, installed=missing)


def test_lock_note_must_have_its_form(fz):
    import copy
    dm = copy.deepcopy(fz.data_manifest)
    dm["model"]["libraries"]["lock"] = "some other lock"
    with pytest.raises(ImplementationFail, match="model.libraries.lock"):
        FZ.check_library_versions(dm)
