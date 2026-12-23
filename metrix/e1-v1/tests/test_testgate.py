"""Implementation Task Order V1.0 section 6, test 12: the TEST gate (protocol v1 sections 9.5, 10 steps 10-11, 13 ST10,
ST13, 16; testgate.py, test_data.py, leakage.verify_authorization).

  - In the current state the TEST generator refuses (no Gate 0, Gate D or selection freeze record and no approval is
    committed and pushed; since the ruling on stage C nothing is PENDING): the authorization, the TEST builders and the
    command.
  - With artificial TEST rows in a throw-away git repository (the five frozen files at a commit of their own, a bare
    remote named leotree2020/OpenMythos.git, the E1-V1 branch; the PENDING check replaced in this process only, which
    is a no-op since nothing is PENDING):
    the authorization needs the pushed Gate 0, Gate D and selection freeze records and the pushed approval of
    test_generation (ST13, ST16); ST10 from the committed ST10 record and the data-auditor's counts (over a limit or
    different counts -> ST10); the marker, the approval of test_evaluation, every model claimed once; the result;
    TEST evaluated once (a second begin is refused; a marker without a result is BLOCKED).
  - Stage C (Review Gate ruling on stage B, 2026-11-29): between the marker and the result nothing fetches; the
    per-model checks use the marker commit, and the result is refused when the branch moved (item 3, IB-24); N's
    hash in the marker must be the one of the pushed N DEV record (item 8, IB-47).
The real repository and its remote are never written. No TEST data of E1-V1 is generated or read.
"""
import json
import os
import shutil
import subprocess
import sys

import pytest

from conftest import SRC, V1, tiny_model
from metrix_e1v1 import approvals as AP
from metrix_e1v1 import frozen as FZ
from metrix_e1v1 import interpretations as INT
from metrix_e1v1 import leakage as LK
from metrix_e1v1 import stops as STP
from metrix_e1v1 import test_data as TD
from metrix_e1v1 import testgate as TG
from metrix_e1v1 import train as T
from metrix_e1v1.errors import ApprovalRefused, ImplementationFail, ProtocolStop

GIT_ID = ["-c", "user.name=metrix-test", "-c", "user.email=metrix-test@invalid", "-c", "commit.gpgsign=false"]


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *GIT_ID, *args], capture_output=True, text=True, check=True).stdout.strip()


# ------------------------------------------------------------------------------------------- current state

def test_current_state_refuses_test_generation(fz, data_rows):
    """The TEST paths refuse: no Gate 0, Gate D or selection freeze record and no approval is committed and pushed
    (refused, or BLOCKED when the checkout is not the remote branch's latest commit). Nothing is PENDING since the
    ruling on stage C (2026-11-29, item 1); a PENDING entry refuses first (tests/test_damage_data.py)."""
    with pytest.raises((ImplementationFail, ProtocolStop), match="TEST path refused"):
        TG.authorize(fz, fz.repo_root)
    with pytest.raises(ImplementationFail, match="no TestAuthorization"):
        TD.build_test_qa(fz, data_rows["facts.jsonl"], None)
    a = LK.TestAuthorization(fz.record.commit, "0" * 64, "0" * 64, gate0_record_sha256="0" * 64,
                             gate_d_record_sha256="0" * 64)
    with pytest.raises((ImplementationFail, ProtocolStop), match="TEST path refused"):
        LK.verify_authorization(a, fz)


def test_current_state_command_refuses(tmp_path):
    env = dict(os.environ, PYTHONPATH=str(SRC))
    r = subprocess.run([sys.executable, "-m", "metrix_e1v1.test_data", "--inputs", str(tmp_path), "--data",
                        str(tmp_path), "--out", str(tmp_path / "out")], capture_output=True, text=True, env=env,
                       cwd=str(V1.parents[1]))
    assert r.returncode != 0 and r.stdout.rstrip().endswith("RESULT: FAIL"), r.stdout + r.stderr
    assert not (tmp_path / "out").exists()


# ------------------------------------------------------------------------------------- throw-away repository

@pytest.fixture
def box(fz, tmp_path, monkeypatch):
    """A clone of a throw-away E1-V1 repository: the five frozen files at their own commit, PROTOCOL_FROZEN naming it,
    remote 'origin' a bare repository whose path ends in leotree2020/OpenMythos.git."""
    remote = tmp_path / "leotree2020" / "OpenMythos.git"
    remote.parent.mkdir()
    subprocess.run(["git", "init", "-q", "--bare", str(remote)], check=True)
    root = tmp_path / "work"
    root.mkdir()
    git(root, "init", "-q", "-b", fz.branch)
    git(root, "config", "user.name", "metrix-test")
    git(root, "config", "user.email", "metrix-test@invalid")
    git(root, "config", "commit.gpgsign", "false")
    git(root, "remote", "add", "origin", str(remote))
    for rel in FZ.FROZEN_FILES:
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_bytes(fz.blobs[rel])
    git(root, "add", ".")
    git(root, "commit", "-q", "-m", "frozen files")
    commit = git(root, "rev-parse", "HEAD")
    pf = (fz.repo_root / FZ.PROTOCOL_FROZEN_REL).read_text(encoding="utf-8").replace(fz.record.commit, commit)
    (root / FZ.PROTOCOL_FROZEN_REL).write_text(pf, encoding="utf-8")
    git(root, "add", ".")
    git(root, "commit", "-q", "-m", "PROTOCOL_FROZEN")
    git(root, "push", "-q", "origin", fz.branch)
    monkeypatch.setattr(INT, "pending_problem", lambda: None)        # this process only
    return root, FZ.load(repo_root=root)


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
                      "| 事件 | %s |" % event, "| 收到时间(UTC) | 2026-12-01 01:02:03 UTC |",
                      "| 收到时间(JST) | 2026-12-01 10:02:03 JST |", "| 条件 | 无 |", "", "=====", "", "Owner: 批准。",
                      "", "=====", ""])


def _h(i):
    return "%064x" % (i + 1)


N_SHA = T.state_sha256(tiny_model())           # the base model of these tests (tiny_model() with seed 0)


def records(fzb, bracket=("L-seed101", 3, "ab" * 32), n_sha=N_SHA):
    """The pushed records TEST needs: Gate 0, Gate D, the selection freeze record (one bracket checkpoint), the N DEV
    record with N's state_sha256 (IB-47) and the run records of F, S, Y (one checkpoint each at pass 11, distinct
    hashes)."""
    rec = lambda kind, **f: dict({"kind": kind, "mode": "formal", "label": None, "frozen_commit": fzb.record.commit}, **f)
    out = {TG.GATE0_REL: rec("gate0", gate0={"gate0_status": "PASS"}, values={}, comparisons={}, d0_damage={}),
           TG.N_DEV_REL: rec("n_dev", state_sha256=n_sha, summary={}, units={}),
           TG.GATE_D_REL: rec("gate_d", gate_d={"gate_d_status": "PASS"}, z0={}, p_plus={}, reproducibility={}, noise={}),
           TG.SELECTION_REL: rec("selection_freeze", iso={}, dev_comparisons={}, g_d5={},
                                 test_checkpoints=[{"run": bracket[0], "dose_index": bracket[1], "state_sha256": bracket[2]}])}
    for i, run in enumerate("%s-seed%d" % (m, s) for m in ("F", "S", "Y") for s in (101, 202, 303)):
        out["%s/runs/%s.json" % (TG.RESULTS, run)] = rec("run", dose_points=[], accounting={},
                                                        checkpoints=[{"pass": 11, "state_sha256": _h(i)}])
    return out


def ready(root, fzb, n_sha=N_SHA):
    put(root, AP.APPROVALS_REL + "/02_test_generation.md", approval("02", "test_generation"))
    for rel, r in records(fzb, n_sha=n_sha).items():
        put(root, rel, r)


FAKE = {"test_qa.jsonl": [{"fact_id": "x", "template_id": "t", "question": "q?"}],
        "general_test.jsonl": [{"domain": "books", "doc_id": "d", "ids": [1, 2], "text": "a b"}],
        "d2_test.jsonl": [{"item": 0, "source_row": 0, "subject": "s", "prompt": "p", "answer": "A"}]}


def st10_report(l8_d2=0):
    v = {"L3a": 0, "L3b": 0, "L4": 0, "L5": 0, "L6": {"D1": 0, "D2": 0}, "L8": {"D1": 0, "D2": l8_d2}}
    return {"checks": {c: {"value": x} for c, x in v.items()}}


def test_12_authorization_needs_pushed_records_and_approval(box):
    root, fzb = box
    with pytest.raises(ImplementationFail, match="gate0_record.json is not committed"):
        TG.authorize(fzb, root)
    ready(root, fzb)
    sel = root / TG.SELECTION_REL
    good = sel.read_text()
    put(root, TG.SELECTION_REL, good.replace("L-seed101", "L-seed202"), push=False)
    with pytest.raises(ProtocolStop, match="is not the latest commit"):
        TG.authorize(fzb, root)                            # committed, not pushed: the checkout is ahead (BLOCKED)
    git(root, "reset", "-q", "--hard", "HEAD~1")
    sel.write_text(good.replace("L-seed101", "L-seed303"))
    with pytest.raises(ImplementationFail, match="differs from its committed version"):
        TG.authorize(fzb, root)                            # pushed, changed in the working tree
    sel.write_text(good)
    a = TG.authorize(fzb, root)
    assert a.frozen_commit == fzb.record.commit
    LK.verify_authorization(a, fzb)                        # every TEST path re-verifies
    rm = root / AP.APPROVALS_REL / "02_test_generation.md"
    rm.unlink()
    git(root, "commit", "-q", "-am", "approval removed")
    git(root, "push", "-q", "origin", "HEAD")
    with pytest.raises(ApprovalRefused):
        LK.verify_authorization(a, fzb)


def test_12_st10_marker_and_evaluated_once(box, contract):
    root, fzb = box
    ready(root, fzb)
    a = TG.authorize(fzb, root)
    blobs = {n: FZ.jsonl_bytes(r) for n, r in FAKE.items()}
    TG.check_commit_preconditions(fzb, root, "the ST10 record")
    TG.write_st10_record(fzb, a, st10_report(), blobs, {"D1": {}, "D2": {}}, root)
    with pytest.raises(ImplementationFail, match="TEST is generated once"):
        TG.write_st10_record(fzb, a, st10_report(), blobs, {"D1": {}, "D2": {}}, root)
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
    sha = T.state_sha256(m)
    with pytest.raises(ApprovalRefused, match="no pushed approval of test_evaluation"):
        TG.begin_test_evaluation(fzb, contract, a, FAKE, sha, root, sleep=lambda s: None)
    put(root, AP.APPROVALS_REL + "/03_test_evaluation.md", approval("03", "test_evaluation"))
    s = TG.begin_test_evaluation(fzb, contract, a, FAKE, sha, root, sleep=lambda s: None)
    models = json.loads((root / TG.MARKER_REL).read_text(encoding="utf-8"))["models"]
    d0 = contract.dose.passes.index(contract.dose.d0) + 1
    assert set(models) == {"N", "L-seed101@3"} | {"F-seed%d@%d" % (x, d0) for x in (101, 202, 303)} | \
        {"%s-seed%d" % (y, x) for y in ("S", "Y") for x in (101, 202, 303)}
    assert models["N"] == {"state_sha256": sha, "parts": list(TG.N_PARTS)}
    assert models["L-seed101@3"]["parts"] == list(TG.BRACKET_PARTS) and models["S-seed202"]["parts"] == list(TG.FACT_PARTS)
    parts = models["N"]["parts"]
    with pytest.raises(ImplementationFail, match="not the marker's"):
        TG.require_test_session(fzb, contract, a, s, "N", parts, FAKE, tiny_model(seed=1), root)
    with pytest.raises(ImplementationFail, match="parts"):
        TG.require_test_session(fzb, contract, a, s, "N", ["qa"], FAKE, m, root)
    TG.require_test_session(fzb, contract, a, s, "N", parts, FAKE, m, root)
    TG.claim_checkpoint(s, "N")
    with pytest.raises(ImplementationFail, match="already evaluated"):
        TG.require_test_session(fzb, contract, a, s, "N", parts, FAKE, m, root)
    with pytest.raises(ImplementationFail, match="not evaluated on TEST"):
        TG.finish_test_evaluation(fzb, s, {"final": {}}, root, sleep=lambda s: None)
    for name in models:
        if name != "N":
            TG.claim_checkpoint(s, name)
    TG.finish_test_evaluation(fzb, s, {"final": {}}, root, sleep=lambda s: None)
    with pytest.raises(TG.TestAlreadyEvaluated):
        TG.begin_test_evaluation(fzb, contract, a, FAKE, sha, root, sleep=lambda s: None)


def test_12_test_models_union_and_duplicates(box, contract):
    """V1-I23: F at d0 that is also a bracket end is one model with the union of the parts; one checkpoint under two
    names is refused; a missing run record is refused."""
    root, fzb = box
    d0 = contract.dose.passes.index(contract.dose.d0) + 1
    for rel, r in records(fzb, bracket=("F-seed202", d0, _h(1)), n_sha="cd" * 32).items():
        put(root, rel, r)
    tip = TG.check_checkout(fzb, root)
    sel = records(fzb, bracket=("F-seed202", d0, _h(1)))[TG.SELECTION_REL]
    models = TG.test_models(fzb, contract, root, tip, sel, "cd" * 32)
    assert models["F-seed202@%d" % d0] == {"state_sha256": _h(1), "parts": list(TG.BRACKET_PARTS)}
    assert len(models) == 1 + 9
    dup = dict(sel, test_checkpoints=[{"run": "L-seed303", "dose_index": 2, "state_sha256": _h(4)}])   # = S-seed202's
    with pytest.raises(ImplementationFail, match="same state_sha256"):
        TG.test_models(fzb, contract, root, tip, dup, "cd" * 32)
    other = dict(sel, test_checkpoints=[{"run": "F-seed202", "dose_index": d0, "state_sha256": "ef" * 32}])
    with pytest.raises(ImplementationFail, match="differs from the run record"):
        TG.test_models(fzb, contract, root, tip, other, "cd" * 32)


def _st10_ready(root, fzb, contract):
    """Records, the ST10 record and equal data-auditor counts committed and pushed; returns the authorization."""
    ready(root, fzb)
    a = TG.authorize(fzb, root)
    blobs = {n: FZ.jsonl_bytes(r) for n, r in FAKE.items()}
    TG.write_st10_record(fzb, a, st10_report(), blobs, {"D1": {}, "D2": {}}, root)
    TG.commit_paths(fzb, root, [TG.ST10_RECORD_REL], "st10", "the ST10 record", sleep=lambda s: None)
    h = TG.rows_hashes_of(FAKE)
    put(root, TG.AUDITOR_COUNTS_REL, TG.auditor_counts_record(fzb, h["general_test.jsonl"], h["d2_test.jsonl"],
                                                              {"D1": 0, "D2": 0}, {"D1": 0, "D2": 0}))
    put(root, AP.APPROVALS_REL + "/03_test_evaluation.md", approval("03", "test_evaluation"))
    return a


def test_12_ib47_n_hash_must_be_the_pushed_n_dev_records(box, contract):
    """Review Gate ruling on stage B item 8 (IB-47): the marker's N hash is the loaded base model's, and it must equal
    the state_sha256 of N in the pushed results/n_dev_record.json; otherwise the TEST evaluation is refused before the
    marker is written. A missing N DEV record is refused too."""
    root, fzb = box
    a = _st10_ready(root, fzb, contract)
    with pytest.raises(ImplementationFail, match="IB-47"):
        TG.begin_test_evaluation(fzb, contract, a, FAKE, T.state_sha256(tiny_model(seed=1)), root, sleep=lambda s: None)
    assert not (root / TG.MARKER_REL).exists()
    tip = TG.check_checkout(fzb, root)
    sel = records(fzb)[TG.SELECTION_REL]
    assert TG.test_models(fzb, contract, root, tip, sel, N_SHA)["N"]["state_sha256"] == N_SHA
    (root / TG.N_DEV_REL).unlink()
    git(root, "commit", "-q", "-am", "N DEV record removed")
    git(root, "push", "-q", "origin", "HEAD")
    with pytest.raises(ImplementationFail, match="n_dev_record.json is not committed"):
        TG.test_models(fzb, contract, root, TG.check_checkout(fzb, root), sel, N_SHA)


def test_12_ib24_nothing_fetches_between_the_marker_and_the_result(box, contract, monkeypatch, tmp_path):
    """Review Gate ruling on stage B item 3 (IB-24): begin fetches and requires HEAD = the remote branch's latest
    commit; then every per-model check (the authorization with the session, require_test_session) runs at the marker
    commit without fetching -- here every git fetch raises -- and keeps working when the branch is moved on the remote
    meanwhile; a local commit on top of the marker is refused (BLOCKED); finish fetches again and refuses while the
    remote branch is not HEAD (nobody may push between the marker and the result: RUNBOOK_A100_V1.md)."""
    root, fzb = box
    a = _st10_ready(root, fzb, contract)
    m = tiny_model()
    s = TG.begin_test_evaluation(fzb, contract, a, FAKE, N_SHA, root, sleep=lambda s: None)
    models = json.loads((root / TG.MARKER_REL).read_text(encoding="utf-8"))["models"]
    # somebody else pushes to the branch after the marker (forbidden by the RUNBOOK; the per-model checks do not see it)
    other = tmp_path / "other"
    subprocess.run(["git", "clone", "-q", "-b", fzb.branch, str(root.parent / "leotree2020" / "OpenMythos.git"),
                    str(other)], check=True)
    (other / "pushed_meanwhile.txt").write_text("x\n")
    git(other, "add", "pushed_meanwhile.txt")
    git(other, "commit", "-q", "-m", "a push during step 11")
    git(other, "push", "-q", "origin", "HEAD")
    real_tg, real_ap = TG._git, AP._git

    def no_fetch_tg(r, *args):
        assert args[0] != "fetch", "testgate fetched during the TEST session: %r" % (args,)
        return real_tg(r, *args)

    def no_fetch_ap(r, *args):
        assert args[0] != "fetch", "approvals fetched during the TEST session: %r" % (args,)
        return real_ap(r, *args)

    monkeypatch.setattr(TG, "_git", no_fetch_tg)
    monkeypatch.setattr(AP, "_git", no_fetch_ap)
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
    with pytest.raises(ProtocolStop, match="not 'metrix-e1-v1-protocol-v1' at the TEST marker commit"):
        LK.verify_authorization(a, fzb, session=s)
    git(root, "reset", "-q", "--hard", "HEAD~1")
    monkeypatch.setattr(TG, "_git", real_tg)
    monkeypatch.setattr(AP, "_git", real_ap)
    with pytest.raises(ProtocolStop, match="is not the latest commit"):
        TG.finish_test_evaluation(fzb, s, {"final": {}}, root, sleep=lambda s: None)
    assert not (root / TG.RESULT_REL).exists()


def test_12_ib24_evaluate_model_passes_the_session_and_does_not_fetch(box, contract, monkeypatch, tok):
    """Stage C (first work commit review, IC-1): the production caller evaluate.evaluate_model(split="test") verifies
    the authorization with the session and the session itself without fetching (every git fetch raises here); on
    the CPU it then refuses at the GPU check, before the model is claimed."""
    from metrix_e1v1 import evaluate as EV
    from metrix_e1v1 import mode as M
    root, fzb = box
    a = _st10_ready(root, fzb, contract)
    s = TG.begin_test_evaluation(fzb, contract, a, FAKE, N_SHA, root, sleep=lambda s: None)
    real_tg, real_ap = TG._git, AP._git

    def no_fetch(real):
        def git(r, *args):
            assert args[0] != "fetch", "fetched during the TEST session: %r" % (args,)
            return real(r, *args)
        return git

    monkeypatch.setattr(TG, "_git", no_fetch(real_tg))
    monkeypatch.setattr(AP, "_git", no_fetch(real_ap))
    test = {"fz": fzb, "contract": contract, "authorization": a, "session": s, "name": "N", "repo_root": root}
    with pytest.raises(ImplementationFail, match="only on the GPU"):
        EV.evaluate_model(tiny_model(), tok, FAKE, fzb.templates, contract.evaluation, M.FORMAL_MODE, "cpu",
                          split="test", parts=TG.N_PARTS, test=test)
    assert s.evaluated == set()


def test_12_a_marker_without_result_is_blocked(box, contract):
    root, fzb = box
    put(root, TG.MARKER_REL, {"kind": "test_evaluation_marker"})
    with pytest.raises(ProtocolStop) as e:
        TG.refuse_if_marker(fzb, root)
    assert e.value.status == "BLOCKED" and "counts as evaluated" in str(e.value)


def test_12_checkout_must_be_the_remote_tip(box):
    root, fzb = box
    (root / "x").write_text("local\n")
    git(root, "add", "x")
    git(root, "commit", "-q", "-m", "local commit")
    with pytest.raises(ProtocolStop, match="is not the latest commit"):
        TG.check_checkout(fzb, root)
    git(root, "remote", "set-url", "origin", str(root.parent / "elsewhere.git"))
    with pytest.raises(ProtocolStop, match="is repository"):
        TG.check_checkout(fzb, root)


def test_12_counts_layout():
    assert TG._counts_ok({"L3a": 0, "L3b": 0, "L4": 0, "L5": 0, "L6": {"D1": 0, "D2": 0}, "L8": {"D1": 1, "D2": 0}})
    assert not TG._counts_ok({"L3a": 0, "L3b": 0, "L4": 0, "L5": 0, "L6": 0, "L8": {"D1": 1, "D2": 0}})
    assert not TG._counts_ok({"L3a": True, "L3b": 0, "L4": 0, "L5": 0, "L6": {"D1": 0, "D2": 0}, "L8": {"D1": 0, "D2": 0}})
