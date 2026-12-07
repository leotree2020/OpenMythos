"""The TEST path of E2 keeps every defense of v1b (the Owner's implementation task, part C3 "TEST 路径沿用 v1b 的全部防线";
code-reviewer work commit 1 round 1, MAJOR 3: the command-level refusals of the smoke test stop at the first check,
code_commit; these tests reach the later defenses). testgate.py, test_data.py, leakage.verify_authorization.

  - In the current state (E2B-I1 to E2B-I6 PENDING_REVIEW_GATE: pending() is non-empty; the E2 entries were ruled
    ACCEPTED by Review Gate on 2026-12-06; no selection freeze record and no approval in this repository) every TEST path refuses with a TEST-path refusal (the reason is
    not presupposed): the authorization, the authorization's re-check and the TEST builders; the two commands (the
    TEST generator and run_e2b.py test-evaluate) as subprocesses refuse and write nothing (in the real repository; the
    authorization fetches the remote branch, nothing else is written).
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
  - Implementation-ruling patch (Owner message metrix/e2/tasks/E2_IMPL_RULING_OWNER_MESSAGE.md) part B item 3: a
    selection freeze record without the DEV values of a NOT_REACHED comparison is refused before the TEST marker (the
    authorization, the TEST generator, begin_test_evaluation) and nothing is written; a complete record passes; every
    other item the evaluation reads after the marker is named when missing (testgate.test_inputs_problems). Part C item
    1 (E2-I7 (a)): the ST10 of a D1 TEST domain with fewer than 60 kept windows writes, commits and pushes the st10
    record with only the stop and the per-domain values, and a second TEST generation is then refused.
The real repository and its remote are never written. No TEST data of E2 is generated or read.

New file, modelled on metrix/e1-v1b/tests/test_testgate.py (commit b76a77d; SUBMISSION_NOTE.md): the box carries the
E2 frozen files as well, the records are E2's (the selection freeze record only; no Gate 0 or Gate D record) and the
marker's models are E2's.
"""
import argparse
import json
import re
import subprocess
import sys

import pytest

from conftest import E2, SRC, tiny_model
from metrix_e2b import approvals as AP
from metrix_e2b import contract_e2 as CE
from metrix_e2b import damage_data as DD
from metrix_e2b import frozen as FZ
from metrix_e2b import frozen_e2 as FE
from metrix_e2b import interpretations as INT
from metrix_e2b import leakage as LK
from metrix_e2b import metrics as MT
from metrix_e2b import pipeline as P
from metrix_e2b import stops as STP
from metrix_e2b import synthetic as SY
from metrix_e2b import termination as TM
from metrix_e2b import test_data as TD
from metrix_e2b import testgate as TG
from metrix_e2b import train as T
from metrix_e2b.errors import ApprovalRefused, ImplementationFail, ProtocolStop

GIT_ID = ["-c", "user.name=metrix-test", "-c", "user.email=metrix-test@invalid", "-c", "commit.gpgsign=false"]


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *GIT_ID, *args], capture_output=True, text=True,
                          check=True).stdout.strip()


def results_status(root):
    return git(root, "status", "--porcelain", "--untracked-files=all", "--", FE.E2_REL + "/results",
               FE.E2_REL + "/audit/st10_test_counts.json")


# ------------------------------------------------------------------------------------------- current state

PENDING_E2B = ["E2B-I1", "E2B-I2", "E2B-I3", "E2B-I4", "E2B-I5", "E2B-I6"]


def test_current_state_refuses_every_test_path(fz):
    """E2B (original message part C item 3): the new interpretations E2B-I1 to E2B-I6 are PENDING, so pending() is not
    empty and the authorization and its re-check refuse with that reason first (before the checkout, the fetch or the
    missing selection freeze record); a TEST builder without an authorization refuses."""
    assert INT.pending() == PENDING_E2B
    assert INT.pending_problem() == "interpretations not yet ruled by Review Gate: " + ", ".join(PENDING_E2B)
    pend = "TEST path refused: interpretations not yet ruled by Review Gate: E2B-I1, "
    with pytest.raises(ProtocolStop, match=pend):
        TG.authorize(fz, fz.repo_root)
    a = LK.TestAuthorization(fz.record.commit, "0" * 64, "0" * 64)
    with pytest.raises(ProtocolStop, match=pend):
        LK.verify_authorization(a, fz)
    with pytest.raises(ProtocolStop, match=pend):
        TG.verify(a, fz)
    with pytest.raises(ImplementationFail, match="no TestAuthorization"):
        TD.build_test_qa(fz, [], None)


def test_current_state_commands_refuse_and_write_nothing(fz, tmp_path):
    """The two TEST commands as the RUNBOOK runs them refuse (RESULT: FAIL) and write nothing: no TEST file, no stop
    file, nothing under metrix/e2/results/ of the real repository. The refusal is one the smoke test accepts
    (pipeline.refusal_reason: a known refusal, not a crash); which one is not presupposed (with uncommitted code the
    first check, code_commit; with the code committed a TEST-path refusal)."""
    before = results_status(fz.repo_root)
    env = dict(__import__("os").environ, PYTHONPATH=str(SRC))
    gen = subprocess.run([sys.executable, "-m", "metrix_e2b.test_data", "--inputs", str(tmp_path), "--data",
                          str(tmp_path), "--out", str(tmp_path / "out"), "--stop-record", str(tmp_path / "stop.json")],
                         capture_output=True, text=True, env=env, cwd=str(fz.repo_root))
    assert gen.returncode != 0 and gen.stdout.rstrip().endswith("RESULT: FAIL"), gen.stdout + gen.stderr
    assert P.refusal_reason(gen.returncode, gen.stdout, gen.stderr)[0], gen.stdout + gen.stderr
    ev = subprocess.run([sys.executable, str(E2 / "run_e2b.py"), "test-evaluate", "--inputs", str(tmp_path), "--work",
                         str(tmp_path / "work")], capture_output=True, text=True, env=env, cwd=str(fz.repo_root))
    assert ev.returncode != 0 and ev.stdout.rstrip().endswith("RESULT: FAIL"), ev.stdout + ev.stderr
    assert P.refusal_reason(ev.returncode, ev.stdout, ev.stderr)[0], ev.stdout + ev.stderr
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
SEEDS = (101, 202, 303)
# Protocol 9's TEST list when F-seq and F-cons are comparable (F-cons's end is F-seq's: an alias, E2-I3), the other
# arms not: F's stage 1 and F-seq for every seed.
CK = tuple(x for i, s in enumerate(SEEDS) for x in (("F-stage1-%d" % s, 33, _h(2 * i + 1), ()),
                                                    ("F-seq-%d" % s, 21, _h(2 * i + 2), ("F-cons-%d" % s,))))
# ... and F-rep1 comparable as well (its draws are read on TEST).
CK_REP1 = CK + tuple(("F-rep1-%d" % s, 24, _h(7 + i), ()) for i, s in enumerate(SEEDS))
BATCH1 = ["f1", "f2"]


def _use(run):
    key, seed = run.rsplit("-", 1)
    return {"key": key, "seed": int(seed), "run": run}


def freeze_content(fzb, test_list):
    """A complete selection freeze record for the TEST list `test_list` ((run, step, state_sha256, aliases)): every
    stage-1 or arm key whose seeds the list holds comparable, the others not; the DEV values of each comparison
    NOT_REACHED on TEST; the cost of every comparable arm; F-rep1's draws over BATCH1."""
    contract = CE.load(fzb)
    entries = [{"run": r, "step": s, "state_sha256": h, "aliases": list(al), "uses": [_use(x) for x in (r,) + al]}
               for r, s, h, al in test_list]
    uses = {(u["key"], u["seed"]) for x in entries for u in x["uses"]}
    comparable = {k: all((k, s) in uses for s in SEEDS) for k in MT.STAGE1 + MT.ARMS}
    fam = []
    for x, y, metric, batch in contract.metrics.family:
        name = "R" if metric == "R" else "Acq%d" % batch
        c = {"X": x, "Y": y, "metric": name, "batch": batch}
        fam.append(dict(c, status="COMPARED", word="inconclusive") if comparable[x] and comparable[y] else
                   dict(c, status="NOT_REACHED", word=None, dev_values={x: {}, y: {}}))
    cost = {a: {"seeds": {str(s): {k: 1 for k in MT.COST_MEAN_KEYS} for s in SEEDS}, "mean": None}
            for a in MT.ARMS if comparable[a]}
    return {"statuses": dict({k: {"comparable": v, "seeds": {}} for k, v in comparable.items()}, Z={"seeds": {}}),
            "dev_values": {"comparisons": fam}, "test_checkpoints": entries, "cost": cost,
            "draws": {str(s): {f: 1 for f in BATCH1} for s in SEEDS if ("F-rep1", s) in uses}}


def records(fzb, test_list=CK, n_sha=N_SHA, stop=None):
    """The pushed records TEST needs (E2-I8): the selection freeze record (freeze_content of the TEST list `test_list`
    of (run, step, state_sha256, aliases), the early stop `stop`), the N DEV record with N's state_sha256 (IB-47) and
    the run records of the TEST list's runs (their checkpoint at the step, with a path and its size)."""
    rec = lambda kind, **f: dict({"kind": kind, "mode": "formal", "label": None, "frozen_commit": fzb.record.commit}, **f)
    out = {TG.SELECTION_REL: rec("selection_freeze", not_run=[], equality=[], early_stop={"stop": stop},
                                 **freeze_content(fzb, test_list)),
           TG.N_DEV_REL: rec("n_dev", state_sha256=n_sha, summary={}, units={})}
    for r, s, h, _ in test_list:
        rel = "%s/runs/%s.json" % (TG.RESULTS, r)
        prev = out.get(rel, rec("run", checks=[], checkpoints=[]))
        out[rel] = dict(prev, checkpoints=prev["checkpoints"] + [
            {"step": s, "state_sha256": h, "path": "/nonexistent/%s-%d.pt" % (r, s), "bytes": 1}])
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
    assert set(models) == {"N", TG.RAG_NAME} | {TG.model_name(r, s) for r, s, _, _ in CK}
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


# --------------------------------------------- implementation-ruling patch: part B (before the marker), part C1

NR_DEV = ("dev_values.comparisons: the comparison F-rep4-F-seq R is NOT_REACHED on TEST and has no single NOT_REACHED "
          "DEV comparison with dev_values")


def test_missing_not_reached_dev_value_refused_before_the_marker(box, contract, tmp_path):
    """Part B item 3 (1): the selection freeze record lacks the DEV values of one NOT_REACHED comparison. The
    authorization, the TEST generator and begin_test_evaluation (with an authorization bound to this record and
    approval, as the authorization would give without the check) refuse before anything is generated or written, and
    name the missing item: no marker, no ST10 record, no --out, no stop file, no commit, a clean working tree."""
    root, fzb = box
    recs = records(fzb)
    sel = recs[TG.SELECTION_REL]
    nr = [c for c in sel["dev_values"]["comparisons"] if c["status"] == "NOT_REACHED"]
    assert [(c["X"], c["Y"]) for c in nr] == [("F-rep4", "F-seq"), ("F-rep1", "F-seq"), ("A-seq", "F-seq")]
    del nr[0]["dev_values"]
    put(root, AP.APPROVALS_REL + "/02_test_generation.md", approval("02", "test_generation"))
    put(root, AP.APPROVALS_REL + "/03_test_evaluation.md", approval("03", "test_evaluation"))
    for rel, r in recs.items():
        put(root, rel, r)
    head = git(root, "rev-parse", "HEAD")
    with pytest.raises(ImplementationFail, match=re.escape(NR_DEV)):
        TG.authorize(fzb, root)
    args = argparse.Namespace(inputs=str(tmp_path / "inputs"), data=str(tmp_path / "data"), out=str(tmp_path / "out"),
                              stop_record=str(tmp_path / "stop.json"))
    with pytest.raises(ImplementationFail, match=re.escape(NR_DEV)):
        TD.generate_test(args, fzb)
    tip = TG.check_checkout(fzb, root)
    sel_sha = TG._records(fzb, root, tip)["selection_freeze"][1]
    appr = AP.require(root, AP.EVENT_TEST_GENERATION, fzb.branch, TG.REMOTE)
    a = LK.TestAuthorization(fzb.record.commit, sel_sha, appr.sha256)
    with pytest.raises(ImplementationFail, match=re.escape(NR_DEV)):
        TG.begin_test_evaluation(fzb, contract, a, FAKE, N_SHA, root, sleep=lambda s: None, batch1=BATCH1)
    assert not (root / TG.MARKER_REL).exists() and not (root / TG.ST10_RECORD_REL).exists()
    assert git(root, "rev-parse", "HEAD") == head and git(root, "ls-remote", "origin", fzb.branch).split()[0] == head
    assert git(root, "status", "--porcelain", "--untracked-files=all") == ""
    assert not (tmp_path / "out").exists() and not (tmp_path / "stop.json").exists()


def test_complete_record_passes_the_check_before_the_marker(box, contract):
    """Part B item 3 (2): with the complete record (and the batch-1 facts) the check finds nothing; the authorization
    and begin_test_evaluation go on and the marker is committed alone."""
    root, fzb = box
    a = _st10_ready(root, fzb)
    tip = TG.check_checkout(fzb, root)
    assert TG.test_inputs_problems(fzb, root, tip, records(fzb)[TG.SELECTION_REL], BATCH1) == []
    assert TG.check_test_inputs(fzb, root, BATCH1) == records(fzb)[TG.SELECTION_REL]
    TG.begin_test_evaluation(fzb, contract, a, FAKE, N_SHA, root, sleep=lambda s: None, batch1=BATCH1)
    assert git(root, "show", "--name-only", "--format=", "HEAD").split() == [TG.MARKER_REL]


def _drop(path):
    def f(sel, runs):
        obj = sel if path[0] == "sel" else runs[path[0]]
        for k in path[1:-1]:
            obj = obj[k]
        del obj[path[-1]]
    return f


def _cut_use(sel, runs):
    x = [c for c in sel["test_checkpoints"] if c["run"] == "F-seq-202"][0]
    x["uses"] = [u for u in x["uses"] if u["key"] != "F-cons"]


def _cut_fact(sel, runs):
    del sel["draws"]["101"]["f2"]


RUN_REL = "%s/runs/F-rep1-303.json" % TG.RESULTS


@pytest.mark.parametrize("change, want", [
    (_drop(("sel", "statuses", "F-rep4")), "statuses.F-rep4.comparable missing"),
    (_drop(("sel", "test_checkpoints", 0, "state_sha256")), "test_checkpoints[0] (F-stage1-101@33): state_sha256 missing"),
    (_cut_use, "the uses miss [('F-cons', 202)] and add []"),
    (_drop((RUN_REL, "checkpoints", 0, "path")), "checkpoint path missing"),
    (_drop((RUN_REL, "checkpoints", 0, "bytes")), "checkpoint bytes missing"),
    (_drop(("sel", "draws", "202")), "draws.202 missing (F-rep1 seed 202 is in the TEST list)"),
    (_cut_fact, "draws.101 lacks 1 facts of batch 1 (first f2)"),
    (_drop(("sel", "cost", "F-seq", "seeds", "303", "gpu_seconds_save")),
     "cost.F-seq.seeds.303 lacks the numbers ['gpu_seconds_save']"),
    (_drop(("sel", "cost", "F-rep1", "seeds", "101")), "cost.F-rep1 lacks seeds [101] (the arm is comparable)"),
    (_drop(("sel", "dev_values", "comparisons")), "dev_values.comparisons missing")])
def test_each_missing_item_is_named(box, change, want):
    """Part B item 1: each item the TEST evaluation reads after the marker, removed from a complete record (F-seq,
    F-cons and F-rep1 comparable), is named by the check before the marker."""
    root, fzb = box
    recs = records(fzb, test_list=CK_REP1)
    sel = recs[TG.SELECTION_REL]
    assert {(c["X"], c["status"]) for c in sel["dev_values"]["comparisons"]} == {
        ("F-rep4", "NOT_REACHED"), ("F-rep1", "COMPARED"), ("A-seq", "NOT_REACHED"), ("F-cons", "COMPARED")}
    for rel, r in recs.items():
        put(root, rel, r)
    assert TG.test_inputs_problems(fzb, root, TG.check_checkout(fzb, root), sel, BATCH1) == []
    before = json.loads(json.dumps(recs))
    change(sel, recs)
    for rel, r in recs.items():
        if rel != TG.SELECTION_REL and r != before[rel]:
            put(root, rel, r)
    problems = TG.test_inputs_problems(fzb, root, TG.check_checkout(fzb, root), sel, BATCH1)
    assert any(want in p for p in problems), problems


def test_d1_test_stop_writes_only_the_stop_record_and_refuses_a_second_generation(box, contract, tmp_path):
    """Part C item 1 (E2-I7 (a)): a D1 TEST domain keeps 59 windows (16 L6 exclusions in c4) -> ST10. The stop file
    and the st10 record are written; the st10 record holds only the stop and the per-domain values (no TEST text, no
    hash), is committed alone and pushed; a second TEST generation is refused (TEST is generated once) and writes
    nothing."""
    root, fzb = box
    ready(root, fzb)
    excl = tuple((1, 125 + k, "L6") for k in range(16))
    with pytest.raises(DD.ST10Error) as ei:
        SY.synthetic_d1_test(contract, excl)
    e = ei.value
    assert e.info["domains"]["c4"]["kept"] == 59
    stop = tmp_path / "stop.json"
    TD.record_stop(stop, e, fzb)
    s = json.loads(stop.read_text(encoding="utf-8"))
    assert (s["code"], s["status"], s["d1_test"]) == ("ST10", "BLOCKED", e.info)
    text = (root / TG.ST10_RECORD_REL).read_text(encoding="utf-8")
    rec = json.loads(text)
    assert sorted(rec) == ["d1_test", "stop"] and sorted(rec["d1_test"]) == ["domains"]
    assert rec["stop"] == {"code": "ST10", "reason": "D1 TEST: kept windows {'c4': 59}, fewer than 60 in a domain "
                                                     "(protocol 4.2)"}
    assert rec["d1_test"]["domains"] == e.info["domains"]
    assert all(sorted(v) == sorted(TG.D1_TEST_DOMAIN_KEYS) for v in rec["d1_test"]["domains"].values())
    assert "synthetic window" not in text and not re.search(r"[0-9a-f]{40}", text)
    head = git(root, "rev-parse", "HEAD")
    assert git(root, "show", "--name-only", "--format=", "HEAD").split() == [TG.ST10_RECORD_REL]
    assert git(root, "ls-remote", "origin", fzb.branch).split()[0] == head
    assert git(root, "status", "--porcelain", "--untracked-files=all") == ""
    with pytest.raises(ImplementationFail, match="TEST is generated once"):
        TG.refuse_if_st10_record(fzb, root)
    args = argparse.Namespace(inputs=str(tmp_path / "inputs"), data=str(tmp_path / "data"),
                              out=str(tmp_path / "out2"), stop_record=str(tmp_path / "stop2.json"))
    with pytest.raises(ImplementationFail, match="TEST is generated once"):
        TD.generate_test(args, fzb)
    assert not (tmp_path / "out2").exists() and not (tmp_path / "stop2.json").exists()
    assert git(root, "rev-parse", "HEAD") == head
    # the termination check reads it as the record of the early end by ST10 at step 10
    records_ = [{"file": "results/experiment_record_steps10-12.json", "actual": {},
                 "stop": {"code": "ST10", "status": "BLOCKED", "step": 10, "d1_test": s["d1_test"]}}]
    assert TM.st10_stop_problems(rec, contract, {"code": "ST10", "step": 10}, records_) == []
    # the TEST evaluation's ST10 gate refuses it: it is not the record of a completed TEST generation
    a = TG.authorize(fzb, root)
    with pytest.raises(ImplementationFail, match="is not the formal ST10 record"):
        TG.st10_check(fzb, contract, a, TG.rows_hashes_of(FAKE), root)
