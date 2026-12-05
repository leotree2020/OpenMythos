"""Implementation Task Order V1.0 (E1-V1B) section 1.2 (i): the TEST path keeps every defense of v1 (v1 Task Order
section 6, test 12; protocol v1 sections 9.5, 10 steps 10-11, 13 ST10, ST13, 16; v1b 6.8 item 6, 10 steps 10-11;
testgate.py, test_data.py, leakage.verify_authorization).

  - In the current state the TEST generator refuses (no Gate 0, Gate D or selection freeze record and no approval is
    committed and pushed; since the ruling of 2026-12-05 nothing is PENDING): the authorization, the TEST builders and
    the command.
  - With artificial TEST rows in a throw-away git repository (the five frozen files at a commit of their own, the v1
    freeze commit borrowed from this repository's objects, a bare remote named leotree2020/OpenMythos.git, the E1-V1B
    branch; the PENDING check replaced in this process only, which is a no-op since nothing is PENDING):
    the authorization needs the pushed Gate 0, Gate D and selection freeze records and the pushed approval of
    test_generation (ST13, ST16); a selection freeze record that names ST21 / ST22 or has an empty TEST list is
    refused (v1b 6.8 item 6); ST10 from the committed ST10 record and the data-auditor's counts (over a limit or
    different counts -> ST10); the marker, the approval of test_evaluation, every model claimed once; the result;
    TEST evaluated once (a second begin is refused; a marker without a result is BLOCKED).
  - Between the marker and the result nothing fetches; the per-model checks use the marker commit, and the result is
    refused when the branch moved (IB-24); N's hash in the marker must be the one of the pushed N DEV record (IB-47).
  - v1b models (10 step 11): N, F@d0 x 3, S x 3, Y x 3 at their only checkpoint, and every s_t checkpoint of the TEST
    list (QA, EM, D1, D2).
The real repository and its remote are never written. No TEST data of E1-V1B is generated or read.

Copied from metrix/e1-v1/tests/test_testgate.py (commit a8de7a43) and rewritten for v1b.
"""
import json
import os
import subprocess
import sys

import pytest

from conftest import SRC, V1, tiny_model
from metrix_e1v1b import approvals as AP
from metrix_e1v1b import frozen as FZ
from metrix_e1v1b import interpretations as INT
from metrix_e1v1b import leakage as LK
from metrix_e1v1b import stops as STP
from metrix_e1v1b import test_data as TD
from metrix_e1v1b import testgate as TG
from metrix_e1v1b import train as T
from metrix_e1v1b.errors import ApprovalRefused, ImplementationFail, ProtocolStop

GIT_ID = ["-c", "user.name=metrix-test", "-c", "user.email=metrix-test@invalid", "-c", "commit.gpgsign=false"]


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *GIT_ID, *args], capture_output=True, text=True, check=True).stdout.strip()


# ------------------------------------------------------------------------------------------- current state

def test_current_state_refuses_test_generation(fz, data_rows):
    """The TEST paths refuse: no Gate 0, Gate D or selection freeze record and no approval is committed and pushed
    (refused, or BLOCKED when the checkout is not the remote branch's latest commit). Nothing is PENDING since the
    ruling of 2026-12-05 (item 1); a PENDING entry refuses first (tests/test_damage_data.py)."""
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
    r = subprocess.run([sys.executable, "-m", "metrix_e1v1b.test_data", "--inputs", str(tmp_path), "--data",
                        str(tmp_path), "--out", str(tmp_path / "out")], capture_output=True, text=True, env=env,
                       cwd=str(V1.parents[1]))
    assert r.returncode != 0 and r.stdout.rstrip().endswith("RESULT: FAIL"), r.stdout + r.stderr
    assert not (tmp_path / "out").exists()


# ------------------------------------------------------------------------------------- throw-away repository

@pytest.fixture
def box(fz, tmp_path, monkeypatch):
    """A clone of a throw-away E1-V1B repository: the five frozen files at their own commit, PROTOCOL_FROZEN naming it,
    the v1 protocol in the working tree and the v1 freeze commit borrowed from this repository's objects
    (objects/info/alternates; read only), remote 'origin' a bare repository whose path ends in
    leotree2020/OpenMythos.git."""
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
    objects = git(fz.repo_root, "rev-parse", "--path-format=absolute", "--git-common-dir") + "/objects"
    (root / ".git" / "objects" / "info" / "alternates").write_text(objects + "\n", encoding="utf-8")
    for rel in FZ.FROZEN_FILES + (FZ.V1_PROTOCOL_REL,):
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


S_T = 60                                       # the s_t of the TEST list's checkpoint in these tests


def records(fzb, test_list=(("L-seed101", S_T, "ab" * 32),), n_sha=N_SHA, stop=None):
    """The pushed records TEST needs: Gate 0, Gate D, the selection freeze record (the TEST list `test_list` of (run,
    s_t, state_sha256), the early stop `stop`), the N DEV record with N's state_sha256 (IB-47), the run records of
    F@d0, S, Y (one checkpoint each at step 330, distinct hashes) and the run records of the TEST list's runs (their
    checkpoint at s_t)."""
    rec = lambda kind, **f: dict({"kind": kind, "mode": "formal", "label": None, "frozen_commit": fzb.record.commit}, **f)
    out = {TG.GATE0_REL: rec("gate0", gate0={"gate0_status": "PASS"}, values={}, comparisons={}, d0_damage={}),
           TG.N_DEV_REL: rec("n_dev", state_sha256=n_sha, summary={}, units={}),
           TG.GATE_D_REL: rec("gate_d", gate_d={"gate_d_status": "PASS"}, z0={}, p_plus={}, reproducibility={}, noise={}),
           TG.SELECTION_REL: rec("selection_freeze", l_selection={}, iso={}, comparable={}, dev_comparisons={}, d2c={},
                                 g_d5={}, not_run={}, early_stop={"stop": stop}, v1_equality={},
                                 test_checkpoints=[{"run": r, "s_t": s, "state_sha256": h} for r, s, h in test_list])}
    for i, run in enumerate("%s-seed%d" % (m, s) for m in ("F_d0", "S", "Y") for s in (101, 202, 303)):
        out["%s/runs/%s.json" % (TG.RESULTS, run)] = rec("run", checks=[], evaluations=[], accounting={},
                                                        checkpoints=[{"step": 330, "state_sha256": _h(i)}])
    for r, s, h in test_list:
        rel = "%s/runs/%s.json" % (TG.RESULTS, r)
        prev = out.get(rel, rec("run", checks=[], evaluations=[], accounting={}, checkpoints=[]))
        out[rel] = dict(prev, checkpoints=prev["checkpoints"] + [{"step": s, "state_sha256": h}])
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
    assert set(models) == {"N", "L-seed101@%d" % S_T} | {"%s-seed%d@330" % (y, x) for y in ("F_d0", "S", "Y")
                                                         for x in (101, 202, 303)}
    assert models["N"] == {"state_sha256": sha, "parts": list(TG.N_PARTS)}
    assert models["L-seed101@%d" % S_T]["parts"] == list(TG.ISO_PARTS)
    assert models["S-seed202@330"]["parts"] == models["F_d0-seed303@330"]["parts"] == list(TG.FACT_PARTS)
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


def test_12_test_models_v1b(box, contract):
    """v1b 10 step 11: the TEST list's s_t checkpoints (two of one run at 0.70 and 0.80 are two models); a checkpoint
    under two names, a name twice, a hash that differs from the run record, an s_t without a checkpoint and a missing
    run record are refused."""
    root, fzb = box
    two = (("A-seed202", 45, _h(20)), ("A-seed202", 60, _h(21)))
    for rel, r in records(fzb, test_list=two, n_sha="cd" * 32).items():
        put(root, rel, r)
    tip = TG.check_checkout(fzb, root)
    sel = records(fzb, test_list=two)[TG.SELECTION_REL]
    models = TG.test_models(fzb, contract, root, tip, sel, "cd" * 32)
    assert models["A-seed202@45"] == {"state_sha256": _h(20), "parts": list(TG.ISO_PARTS)}
    assert models["A-seed202@60"]["state_sha256"] == _h(21) and len(models) == 1 + 9 + 2
    cases = [([{"run": "A-seed202", "s_t": 45, "state_sha256": _h(4)}], "differs from the run record"),
             ([{"run": "A-seed202", "s_t": 45, "state_sha256": _h(20)}] * 2, "twice in the TEST models"),
             ([{"run": "A-seed202", "s_t": 48, "state_sha256": _h(20)}], "no single checkpoint of step 48"),
             ([{"run": "A-seed303", "s_t": 45, "state_sha256": _h(20)}], "runs/A-seed303.json is not committed"),
             ([{"run": "A-seed202", "state_sha256": _h(20)}], "has no run or s_t")]
    for ck, want in cases:
        with pytest.raises(ImplementationFail, match=want):
            TG.test_models(fzb, contract, root, tip, dict(sel, test_checkpoints=ck), "cd" * 32)
    # one checkpoint under two names: an s_t checkpoint with S-seed202's hash
    put(root, TG.RESULTS + "/runs/A-seed202.json", dict(records(fzb, test_list=two)[TG.RESULTS + "/runs/A-seed202.json"],
                                                       checkpoints=[{"step": 45, "state_sha256": _h(4)}]))
    with pytest.raises(ImplementationFail, match="same state_sha256"):
        TG.test_models(fzb, contract, root, TG.check_checkout(fzb, root),
                       dict(sel, test_checkpoints=[{"run": "A-seed202", "s_t": 45, "state_sha256": _h(4)}]), "cd" * 32)


@pytest.mark.parametrize("stop, test_list, want", [
    ("ST21", (), "the run stopped with 'ST21'"),
    ("ST22", (("F-seed101", 60, "ab" * 32),), "the run stopped with 'ST22'"),
    (None, (), "the TEST list is empty")])
def test_12_v1b_no_test_after_st21_st22_or_an_empty_list(box, stop, test_list, want):
    """v1b 6.8 item 6 and ST21 / ST22 (D2-1: as the protocol says, TEST is not generated): a selection freeze record
    that names the stop, or whose TEST list is empty, refuses the authorization even with the approval pushed."""
    root, fzb = box
    put(root, AP.APPROVALS_REL + "/02_test_generation.md", approval("02", "test_generation"))
    for rel, r in records(fzb, test_list=test_list, stop=stop).items():
        put(root, rel, r)
    with pytest.raises(ImplementationFail, match=want):
        TG.authorize(fzb, root)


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
    remote branch is not HEAD (nobody may push between the marker and the result: RUNBOOK_A100_V1B.md)."""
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
    with pytest.raises(ProtocolStop, match="not 'metrix-e1-v1b-protocol-v1' at the TEST marker commit"):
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
    from metrix_e1v1b import evaluate as EV
    from metrix_e1v1b import mode as M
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
