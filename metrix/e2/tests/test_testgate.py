"""The TEST path of E2 keeps every defense of v1b (the Owner's implementation task, part C3 "TEST 路径沿用 v1b 的全部防线";
code-reviewer work commit 1 round 1, MAJOR 3: the command-level refusals of the smoke test stop at the first check,
code_commit; these tests reach the later defenses). testgate.py, test_data.py, leakage.verify_authorization.

  - In the current state (E2-I1 to E2-I13 PENDING) every TEST path refuses with the PENDING reason: the authorization,
    the authorization's re-check and the TEST builders; the two commands (the TEST generator and run_e2.py
    test-evaluate) as subprocesses refuse and write nothing (in the real repository, read only).
  - With artificial TEST rows in a throw-away git repository (the E2, v1b and v1 frozen files of this repository in the
    working tree, the freeze commits borrowed from this repository's objects through objects/info/alternates (read
    only), a bare remote named leotree2020/OpenMythos.git, the branch metrix-e2; the PENDING check replaced in this
    process only, so that the later defenses are reached): the authorization needs the pushed selection freeze record
    without a stop code and with a non-empty TEST list and the pushed approval of test_generation (E2-I8; ST13, ST16);
    the ST10 record is written once and ST10 compares the data-auditor's counts; the marker needs the approval of
    test_evaluation, names N, RAG and the TEST list's checkpoints (E2-I3), and every model is claimed once; the result;
    TEST evaluated once; a marker without a result is BLOCKED.
  - Between the marker and the result nothing fetches (IB-24); N's hash in the marker must be the pushed N DEV
    record's (IB-47); the checkout must be the remote branch's latest commit.
The real repository and its remote are never written. No TEST data of E2 is generated or read.

New file, modelled on metrix/e1-v1b/tests/test_testgate.py (commit b76a77d; SUBMISSION_NOTE.md): the box carries the
E2 frozen files as well, the records are E2's (the selection freeze record only; no Gate 0 or Gate D record) and the
marker's models are E2's.
"""
import json
import subprocess
import sys

import pytest

from conftest import E2, SRC, tiny_model
from metrix_e2 import approvals as AP
from metrix_e2 import frozen as FZ
from metrix_e2 import frozen_e2 as FE
from metrix_e2 import interpretations as INT
from metrix_e2 import leakage as LK
from metrix_e2 import stops as STP
from metrix_e2 import test_data as TD
from metrix_e2 import testgate as TG
from metrix_e2 import train as T
from metrix_e2.errors import ApprovalRefused, ImplementationFail, ProtocolStop

GIT_ID = ["-c", "user.name=metrix-test", "-c", "user.email=metrix-test@invalid", "-c", "commit.gpgsign=false"]
PENDING_RE = "interpretations not yet ruled by Review Gate: E2-I1, "


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *GIT_ID, *args], capture_output=True, text=True,
                          check=True).stdout.strip()


def results_status(root):
    return git(root, "status", "--porcelain", "--untracked-files=all", "--", FE.E2_REL + "/results",
               FE.E2_REL + "/audit/st10_test_counts.json")


# ------------------------------------------------------------------------------------------- current state

def test_current_state_refuses_every_test_path(fz):
    """E2-I1 to E2-I13 are PENDING: the authorization and its re-check refuse with the PENDING reason first; a TEST
    builder without an authorization refuses."""
    assert INT.pending()
    with pytest.raises(ImplementationFail, match=PENDING_RE):
        TG.authorize(fz, fz.repo_root)
    a = LK.TestAuthorization(fz.record.commit, "0" * 64, "0" * 64)
    with pytest.raises(ImplementationFail, match=PENDING_RE):
        LK.verify_authorization(a, fz)
    with pytest.raises(ImplementationFail, match=PENDING_RE):
        TG.verify(a, fz)
    with pytest.raises(ImplementationFail, match="no TestAuthorization"):
        TD.build_test_qa(fz, [], None)


def test_current_state_commands_refuse_and_write_nothing(fz, tmp_path):
    """The two TEST commands as the RUNBOOK runs them refuse (RESULT: FAIL) and write nothing: no TEST file, no stop
    file, nothing under metrix/e2/results/ of the real repository. With uncommitted code the first check (code_commit)
    refuses; with the code committed the authorization refuses because of the PENDING interpretations."""
    before = results_status(fz.repo_root)
    env = dict(__import__("os").environ, PYTHONPATH=str(SRC))
    gen = subprocess.run([sys.executable, "-m", "metrix_e2.test_data", "--inputs", str(tmp_path), "--data",
                          str(tmp_path), "--out", str(tmp_path / "out"), "--stop-record", str(tmp_path / "stop.json")],
                         capture_output=True, text=True, env=env, cwd=str(fz.repo_root))
    assert gen.returncode != 0 and gen.stdout.rstrip().endswith("RESULT: FAIL"), gen.stdout + gen.stderr
    assert "uncommitted changes in the code" in gen.stdout + gen.stderr or PENDING_RE in gen.stdout + gen.stderr
    ev = subprocess.run([sys.executable, str(E2 / "run_e2.py"), "test-evaluate", "--inputs", str(tmp_path), "--work",
                         str(tmp_path / "work")], capture_output=True, text=True, env=env, cwd=str(fz.repo_root))
    assert ev.returncode != 0 and ev.stdout.rstrip().endswith("RESULT: FAIL"), ev.stdout + ev.stderr
    assert "uncommitted changes in the code" in ev.stdout + ev.stderr or PENDING_RE in ev.stdout + ev.stderr
    assert not (tmp_path / "out").exists() and not (tmp_path / "stop.json").exists()
    assert not any(n in TG.TEST_FILES for n in (p.name for p in tmp_path.rglob("*")))
    assert results_status(fz.repo_root) == before


# ------------------------------------------------------------------------------------- throw-away repository

@pytest.fixture
def box(fz, tmp_path, monkeypatch):
    """A throw-away E2 repository (module docstring); remote 'origin' a bare repository whose path ends in
    leotree2020/OpenMythos.git. Returns (root, the E2 frozen view of root)."""
    remote = tmp_path / "leotree2020" / "OpenMythos.git"
    remote.parent.mkdir()
    subprocess.run(["git", "init", "-q", "--bare", str(remote)], check=True)
    root = tmp_path / "work"
    root.mkdir()
    git(root, "init", "-q", "-b", fz.branch)
    for k, v in (("user.name", "metrix-test"), ("user.email", "metrix-test@invalid"), ("commit.gpgsign", "false")):
        git(root, "config", k, v)
    git(root, "remote", "add", "origin", str(remote))
    objects = git(fz.repo_root, "rev-parse", "--path-format=absolute", "--git-common-dir") + "/objects"
    (root / ".git" / "objects" / "info" / "alternates").write_text(objects + "\n", encoding="utf-8")
    rels = FE.FROZEN_FILES + (FE.PROTOCOL_FROZEN_REL,) + FZ.FROZEN_FILES + (FZ.V1_PROTOCOL_REL, FZ.PROTOCOL_FROZEN_REL)
    for rel in rels:
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_bytes((fz.repo_root / rel).read_bytes())
    git(root, "add", ".")
    git(root, "commit", "-q", "-m", "frozen files")
    git(root, "push", "-q", "origin", fz.branch)
    monkeypatch.setattr(INT, "pending_problem", lambda: None)        # this process only
    return root, FE.load(repo_root=root)


def put(root, rel, obj, push=True):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(obj if isinstance(obj, str) else json.dumps(obj, sort_keys=True), encoding="utf-8")
    git(root, "add", rel)
    git(root, "commit", "-q", "-m", "add %s" % rel)
    if push:
        git(root, "push", "-q", "origin", "HEAD")


def approval(seq, event):
    return "\n".join(["# %s_%s" % (seq, event), "", "| 项 | 值 |", "|---|---|", "| 序号 | %s |" % seq,
                      "| 事件 | %s |" % event, "| 收到时间(UTC) | 2026-12-06 01:02:03 UTC |",
                      "| 收到时间(JST) | 2026-12-06 10:02:03 JST |", "| 条件 | 无 |", "", "=====", "", "Owner: 批准。",
                      "", "=====", ""])


def _h(i):
    return "%064x" % (i + 1)


N_SHA = T.state_sha256(tiny_model())           # the base model of these tests (tiny_model() with seed 0)
CK = (("F-stage1-101", 33, _h(1), ()), ("F-seq-101", 21, _h(2), ("F-cons-101",)))


def records(fzb, test_list=CK, n_sha=N_SHA, stop=None):
    """The pushed records TEST needs (E2-I8): the selection freeze record (the TEST list `test_list` of (run, step,
    state_sha256, aliases), the early stop `stop`), the N DEV record with N's state_sha256 (IB-47) and the run records
    of the TEST list's runs (their checkpoint at the step)."""
    rec = lambda kind, **f: dict({"kind": kind, "mode": "formal", "label": None, "frozen_commit": fzb.record.commit}, **f)
    out = {TG.SELECTION_REL: rec("selection_freeze", statuses={}, not_run=[], equality=[], dev_values={},
                                 early_stop={"stop": stop}, test_checkpoints=[
                                     {"run": r, "step": s, "state_sha256": h, "aliases": list(al), "uses": []}
                                     for r, s, h, al in test_list]),
           TG.N_DEV_REL: rec("n_dev", state_sha256=n_sha, summary={}, units={})}
    for r, s, h, _ in test_list:
        rel = "%s/runs/%s.json" % (TG.RESULTS, r)
        prev = out.get(rel, rec("run", checks=[], checkpoints=[]))
        out[rel] = dict(prev, checkpoints=prev["checkpoints"] + [{"step": s, "state_sha256": h}])
    return out


def ready(root, fzb, n_sha=N_SHA):
    put(root, AP.APPROVALS_REL + "/02_test_generation.md", approval("02", "test_generation"))
    for rel, r in records(fzb, n_sha=n_sha).items():
        put(root, rel, r)


FAKE = {"test_qa.jsonl": [{"fact_id": "x", "template_id": "t", "question": "q?"}],
        "general_test.jsonl": [{"domain": "books", "doc_id": "d", "ids": [1, 2], "text": "a b"}],
        "d2_test.jsonl": [{"item": 0, "source_row": 0, "subject": "s", "prompt": "p", "answer": "A"}]}
D1_TEST = {"domains": {"books": {"rows": 75, "kept": 74, "excluded": 1, "excluded_positions": [131],
                                 "excluded_reasons": {"131": "L8"}}}, "kept_total": 74, "minimum": 60,
           "positions": [125, 199]}
TEST_LOAD = {"parts": {p: {"batch_size": 8, "dev": 100, "test": 100, "over": False} for p in ("qa", "d1", "d2")},
             "ratio": "3/2", "decision": "PASS"}


def st10_report(l8_d2=0):
    v = {"L3a": 0, "L3b": 0, "L4": 0, "L5": 0, "L6": {"D1": 0, "D2": 0}, "L8": {"D1": 0, "D2": l8_d2}}
    return {"checks": {c: {"value": x} for c, x in v.items()}}


def write_st10(fzb, a, root):
    blobs = {n: FZ.jsonl_bytes(r) for n, r in FAKE.items()}
    return TG.write_st10_record(fzb, a, st10_report(), blobs, {"D1": {"books": 1}, "D2": {}}, D1_TEST, {}, TEST_LOAD,
                                root)


def test_authorization_needs_the_pushed_selection_record_and_approval(box):
    root, fzb = box
    with pytest.raises(ImplementationFail, match="selection_freeze_record.json is not committed"):
        TG.authorize(fzb, root)
    for rel, r in records(fzb).items():
        put(root, rel, r)
    with pytest.raises(ApprovalRefused, match="no pushed approval of test_generation"):
        TG.authorize(fzb, root)
    put(root, AP.APPROVALS_REL + "/02_test_generation.md", approval("02", "test_generation"))
    sel = root / TG.SELECTION_REL
    good = sel.read_text(encoding="utf-8")
    put(root, TG.SELECTION_REL, good.replace("F-stage1-101", "F-stage1-202"), push=False)
    with pytest.raises(ProtocolStop, match="is not the latest commit"):
        TG.authorize(fzb, root)                            # committed, not pushed: the checkout is ahead (BLOCKED)
    git(root, "reset", "-q", "--hard", "HEAD~1")
    sel.write_text(good.replace("F-stage1-101", "F-stage1-303"), encoding="utf-8")
    with pytest.raises(ImplementationFail, match="differs from its committed version"):
        TG.authorize(fzb, root)                            # pushed, changed in the working tree
    sel.write_text(good, encoding="utf-8")
    a = TG.authorize(fzb, root)
    assert a.frozen_commit == fzb.record.commit and a.gate0_record_sha256 is None and a.gate_d_record_sha256 is None
    LK.verify_authorization(a, fzb)                        # every TEST path re-verifies
    (root / AP.APPROVALS_REL / "02_test_generation.md").unlink()
    git(root, "commit", "-q", "-am", "approval removed")
    git(root, "push", "-q", "origin", "HEAD")
    with pytest.raises(ApprovalRefused):
        LK.verify_authorization(a, fzb)


@pytest.mark.parametrize("stop, test_list, want", [
    ("ST23", (), "the run stopped with 'ST23'"),
    ("ST24", CK, "the run stopped with 'ST24'"),
    ("ST25", (), "the run stopped with 'ST25'"),
    ("ST26", (), "the run stopped with 'ST26'"),
    ("ST27", CK, "the run stopped with 'ST27'"),
    (None, (), "the TEST list is empty")])
def test_no_test_after_st23_to_st27_or_with_an_empty_list(box, stop, test_list, want):
    """E2 11.2 (ST23-ST27: TEST is not generated or evaluated) and E2-I8: a selection freeze record that names the
    stop, or whose TEST list is empty, refuses the authorization even with the approval pushed."""
    root, fzb = box
    put(root, AP.APPROVALS_REL + "/02_test_generation.md", approval("02", "test_generation"))
    for rel, r in records(fzb, test_list=test_list, stop=stop).items():
        put(root, rel, r)
    with pytest.raises(ImplementationFail, match=want):
        TG.authorize(fzb, root)


def test_st10_record_once_marker_and_evaluated_once(box, contract):
    root, fzb = box
    ready(root, fzb)
    a = TG.authorize(fzb, root)
    TG.check_commit_preconditions(fzb, root, "the ST10 record")
    _, rec = write_st10(fzb, a, root)
    assert rec["d1_test"] == D1_TEST and rec["exclusions"]["D1"] == {"books": 1}
    with pytest.raises(ImplementationFail, match="TEST is generated once"):
        write_st10(fzb, a, root)
    TG.commit_paths(fzb, root, [TG.ST10_RECORD_REL], "st10", "the ST10 record", sleep=lambda s: None)
    with pytest.raises(ImplementationFail, match="TEST is generated once"):
        TG.refuse_if_st10_record(fzb, root)
    hashes = TG.rows_hashes_of(FAKE)
    with pytest.raises(ImplementationFail, match="data-auditor's TEST counts"):
        TG.st10_check(fzb, contract, a, hashes, root)
    aud = TG.auditor_counts_record(fzb, hashes["general_test.jsonl"], hashes["d2_test.jsonl"],
                                   {"D1": 0, "D2": 0}, {"D1": 0, "D2": 1})
    put(root, TG.AUDITOR_COUNTS_REL, aud)
    with pytest.raises(STP.Stop, match="ST10 -> BLOCKED.*differ on \\['L8'\\]"):
        TG.st10_check(fzb, contract, a, hashes, root)
    put(root, TG.AUDITOR_COUNTS_REL, dict(aud, L8={"D1": 0, "D2": 0}))
    TG.st10_check(fzb, contract, a, hashes, root)
    # TEST evaluation
    m = tiny_model()
    with pytest.raises(ApprovalRefused, match="no pushed approval of test_evaluation"):
        TG.begin_test_evaluation(fzb, contract, a, FAKE, N_SHA, root, sleep=lambda s: None)
    assert not (root / TG.MARKER_REL).exists()
    put(root, AP.APPROVALS_REL + "/03_test_evaluation.md", approval("03", "test_evaluation"))
    s = TG.begin_test_evaluation(fzb, contract, a, FAKE, N_SHA, root, sleep=lambda s: None)
    assert git(root, "show", "--name-only", "--format=", "HEAD").split() == [TG.MARKER_REL]   # the marker alone
    models = json.loads((root / TG.MARKER_REL).read_text(encoding="utf-8"))["models"]
    assert set(models) == {"N", TG.RAG_NAME, "F-stage1-101@33", "F-seq-101@21"}
    assert models["N"] == {"state_sha256": N_SHA, "parts": list(TG.N_PARTS)}
    assert models[TG.RAG_NAME] == {"state_sha256": N_SHA, "parts": list(TG.RAG_PARTS), "rag": True}
    assert models["F-seq-101@21"] == {"state_sha256": _h(2), "parts": list(TG.CHECKPOINT_PARTS),
                                      "aliases": ["F-cons-101"]}
    parts = models["N"]["parts"]
    with pytest.raises(ImplementationFail, match="not the marker's"):
        TG.require_test_session(fzb, contract, a, s, "N", parts, FAKE, tiny_model(seed=1), root)
    with pytest.raises(ImplementationFail, match="parts"):
        TG.require_test_session(fzb, contract, a, s, "N", ["qa"], FAKE, m, root)
    TG.require_test_session(fzb, contract, a, s, "N", parts, FAKE, m, root)
    TG.claim_checkpoint(s, "N")
    with pytest.raises(ImplementationFail, match="already evaluated"):
        TG.require_test_session(fzb, contract, a, s, "N", parts, FAKE, m, root)
    with pytest.raises(ImplementationFail, match="already evaluated"):
        TG.claim_checkpoint(s, "N")
    with pytest.raises(ImplementationFail, match="models not evaluated on TEST"):
        TG.finish_test_evaluation(fzb, s, {"final": {}}, root, sleep=lambda s: None)
    for name in models:
        if name != "N":
            TG.claim_checkpoint(s, name)
    TG.finish_test_evaluation(fzb, s, {"final": {}}, root, sleep=lambda s: None)
    with pytest.raises(TG.TestAlreadyEvaluated):
        TG.begin_test_evaluation(fzb, contract, a, FAKE, N_SHA, root, sleep=lambda s: None)
    with pytest.raises(TG.TestAlreadyEvaluated):
        TG.refuse_if_marker(fzb, root)


def _st10_ready(root, fzb):
    """Records, the ST10 record and equal data-auditor counts committed and pushed, the approval of test_evaluation
    pushed; returns the authorization."""
    ready(root, fzb)
    a = TG.authorize(fzb, root)
    write_st10(fzb, a, root)
    TG.commit_paths(fzb, root, [TG.ST10_RECORD_REL], "st10", "the ST10 record", sleep=lambda s: None)
    h = TG.rows_hashes_of(FAKE)
    put(root, TG.AUDITOR_COUNTS_REL, TG.auditor_counts_record(fzb, h["general_test.jsonl"], h["d2_test.jsonl"],
                                                              {"D1": 0, "D2": 0}, {"D1": 0, "D2": 0}))
    put(root, AP.APPROVALS_REL + "/03_test_evaluation.md", approval("03", "test_evaluation"))
    return a


def test_ib47_n_hash_must_be_the_pushed_n_dev_record(box, contract):
    """IB-47 (kept): the marker's N hash is the loaded base model's and must equal N's state_sha256 in the pushed
    results/n_dev_record.json; otherwise refused before the marker. A checkpoint hash that differs from its run record,
    a step without a checkpoint and two models with one hash are refused."""
    root, fzb = box
    a = _st10_ready(root, fzb)
    with pytest.raises(ImplementationFail, match="IB-47"):
        TG.begin_test_evaluation(fzb, contract, a, FAKE, T.state_sha256(tiny_model(seed=1)), root, sleep=lambda s: None)
    assert not (root / TG.MARKER_REL).exists()
    tip = TG.check_checkout(fzb, root)
    sel = records(fzb)[TG.SELECTION_REL]
    assert TG.test_models(fzb, contract, root, tip, sel, N_SHA)["N"]["state_sha256"] == N_SHA
    bad = dict(sel, test_checkpoints=[dict(sel["test_checkpoints"][0], state_sha256=_h(9))])
    with pytest.raises(ImplementationFail, match="differs from the run record's"):
        TG.test_models(fzb, contract, root, tip, bad, N_SHA)
    bad = dict(sel, test_checkpoints=[dict(sel["test_checkpoints"][0], step=30)])
    with pytest.raises(ImplementationFail, match="no single checkpoint of step 30"):
        TG.test_models(fzb, contract, root, tip, bad, N_SHA)
    twice = records(fzb, test_list=(("F-stage1-101", 33, _h(1), ()), ("F-seq-101", 21, _h(1), ())))
    for rel in ("%s/runs/F-seq-101.json" % TG.RESULTS,):
        put(root, rel, twice[rel])
    with pytest.raises(ImplementationFail, match="same state_sha256"):
        TG.test_models(fzb, contract, root, TG.check_checkout(fzb, root), twice[TG.SELECTION_REL], N_SHA)


def test_ib24_nothing_fetches_between_the_marker_and_the_result(box, contract, monkeypatch, tmp_path):
    """IB-24 (kept): after the marker every per-model check runs at the marker commit without fetching (here every git
    fetch raises) and keeps working when the branch moved on the remote meanwhile; a local commit on top of the marker
    is BLOCKED; finish fetches again and refuses while the remote branch is not HEAD."""
    root, fzb = box
    a = _st10_ready(root, fzb)
    m = tiny_model()
    s = TG.begin_test_evaluation(fzb, contract, a, FAKE, N_SHA, root, sleep=lambda s: None)
    models = json.loads((root / TG.MARKER_REL).read_text(encoding="utf-8"))["models"]
    other = tmp_path / "other"
    subprocess.run(["git", "clone", "-q", "-b", fzb.branch, str(root.parent / "leotree2020" / "OpenMythos.git"),
                    str(other)], check=True)
    (other / "pushed_meanwhile.txt").write_text("x\n")
    git(other, "add", "pushed_meanwhile.txt")
    git(other, "commit", "-q", "-m", "a push during step 11")
    git(other, "push", "-q", "origin", "HEAD")
    real_tg, real_ap = TG._git, AP._git

    def no_fetch(real, who):
        def g(r, *args):
            assert args[0] != "fetch", "%s fetched during the TEST session: %r" % (who, args)
            return real(r, *args)
        return g

    monkeypatch.setattr(TG, "_git", no_fetch(real_tg, "testgate"))
    monkeypatch.setattr(AP, "_git", no_fetch(real_ap, "approvals"))
    LK.verify_authorization(a, fzb, session=s)
    TG.require_test_session(fzb, contract, a, s, "N", models["N"]["parts"], FAKE, m, root)
    for name in models:
        TG.claim_checkpoint(s, name)
    with pytest.raises(AssertionError, match="fetched"):
        LK.verify_authorization(a, fzb)                    # without the session the check fetches
    with pytest.raises(ImplementationFail, match="no TEST session"):
        LK.verify_authorization(a, fzb, session=TG.TestSession("x" * 32, s.marker_commit))
    (root / "local.txt").write_text("x\n")
    git(root, "add", "local.txt")
    git(root, "commit", "-q", "-m", "a local commit on top of the marker")
    with pytest.raises(ProtocolStop, match="at the TEST marker commit"):
        LK.verify_authorization(a, fzb, session=s)
    git(root, "reset", "-q", "--hard", "HEAD~1")
    monkeypatch.setattr(TG, "_git", real_tg)
    monkeypatch.setattr(AP, "_git", real_ap)
    with pytest.raises(ProtocolStop, match="is not the latest commit"):
        TG.finish_test_evaluation(fzb, s, {"final": {}}, root, sleep=lambda s: None)
    assert not (root / TG.RESULT_REL).exists()


def test_a_marker_without_result_is_blocked(box):
    root, fzb = box
    put(root, TG.MARKER_REL, {"kind": "test_evaluation_marker"})
    with pytest.raises(ProtocolStop) as e:
        TG.refuse_if_marker(fzb, root)
    assert e.value.status == "BLOCKED" and "counts as evaluated" in str(e.value)


def test_checkout_must_be_the_remote_tip(box):
    root, fzb = box
    (root / "x").write_text("local\n")
    git(root, "add", "x")
    git(root, "commit", "-q", "-m", "local commit")
    with pytest.raises(ProtocolStop, match="is not the latest commit"):
        TG.check_checkout(fzb, root)
    git(root, "remote", "set-url", "origin", str(root.parent / "elsewhere.git"))
    with pytest.raises(ProtocolStop, match="is repository"):
        TG.check_checkout(fzb, root)


def test_counts_layout():
    assert TG._counts_ok({"L3a": 0, "L3b": 0, "L4": 0, "L5": 0, "L6": {"D1": 0, "D2": 0}, "L8": {"D1": 1, "D2": 0}})
    assert not TG._counts_ok({"L3a": 0, "L3b": 0, "L4": 0, "L5": 0, "L6": 0, "L8": {"D1": 1, "D2": 0}})
    assert not TG._counts_ok({"L3a": True, "L3b": 0, "L4": 0, "L5": 0, "L6": {"D1": 0, "D2": 0},
                              "L8": {"D1": 0, "D2": 0}})
