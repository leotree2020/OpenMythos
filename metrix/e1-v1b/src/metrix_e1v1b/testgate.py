"""The TEST gate of METRIX E1-V1B: authorization, ST10 from committed records, the TEST marker, TEST evaluated once.

Copied from metrix/e1-v1/src/metrix_e1v1/testgate.py (commit a8de7a43; SUBMISSION_NOTE.md); every defense of v1 is
kept (Task Order 1.2i). Changed for v1b: the entry run_v1b.py in CODE_PATHS; the models TEST evaluates (test_models:
N, F@d0 x 3, S x 3, Y x 3 at their last step and the s_t checkpoints of the selection freeze record's TEST list, v1b
10 step 11); the authorization also refuses a selection freeze record that names ST21 or ST22 (v1b 6.8 item 6: TEST
is not generated or evaluated) or whose TEST list is empty.

Protocol v1 section 9.5 (TEST is generated and evaluated once, after the selection freeze record is committed and
the Owner approvals are committed; ST10, the TEST marker and "evaluated once" follow Pilot section 8 step 8 and the
Pilot implementation), section 10 steps 9-11, section 3 时机 (L6, L8 TEST parts by the Executor and the data-auditor,
counts only, equal), section 13 ST10, ST13, section 16 (approvals test_generation and test_evaluation; ST16), the
Review Gate ruling on the Pilot C1 (metrix/e1-pilot/tasks/IMPL_C1_RULING.md; "C1 ruling"), adopted by Implementation
Task Order section 5 (testgate: "沿用 Pilot 的防范对象").

What the gate guards against (C1 ruling): an Executor who follows the rules and the RUNBOOK evaluating TEST twice by
accident, or evaluating TEST while ST10 does not hold. Deliberate tampering by someone with write access (rewritten
history, forged records) is left to GitHub's branch protection and the review records.

The checkout (check_checkout; C1 ruling 1): remote REMOTE is the repository of DATA_MANIFEST.json
origin.repository (v1b: TARGET_SPACE.json origin), the E1-V1B branch (frozen.Frozen.branch) is checked out, the clone is not shallow, and HEAD is the
latest commit of the branch on the remote, fetched now; otherwise BLOCKED. A record "exists" when it is in the working
tree or in the file tree of that latest commit (no other ref is searched).

Authorization (authorize / verify; protocol 9.5, ST13, ST16): no interpretation PENDING; the Gate 0 record (status
PASS), the Gate D record (status PASS) and the selection freeze record are committed and pushed (record.pushed_record)
for this freeze commit; the Owner approval of test_generation is pushed and valid (approvals.require). The
authorization binds the sha256 of the three records and of the approval file. Every TEST path verifies it again
(leakage.verify_authorization).

ST10 record results/st10_record.json (written by the step 10 driver test_data.py right after the TEST files and the
TEST part of the leakage checks): raw counts {L3a, L3b, L4, L5, L6: {D1, D2}, L8: {D1, D2}}, the sha256 of the three
TEST files, the exclusion counts of D1 / D2 TEST, the code commit, the authorization. The data-auditor's counts:
audit/st10_test_counts.json {kind "st10_auditor_counts", frozen_commit, general_test_sha256, d2_test_sha256, L6:
{D1, D2}, L8: {D1, D2}} (V1-I5 for L8). st10_check judges both from the committed files (stops.st10).

TEST evaluated once, marker results/test_evaluation_marker.json: begin_test_evaluation refuses while a marker or a
result exists; checks the authorization, the approval of test_evaluation, the ST10 gate, the commit and push
preconditions; writes the marker (every model TEST evaluates with its state_sha256 and its evaluation parts, N's hash
equal to the pushed N DEV record's; the TEST file hashes; a session id), commits and pushes only that path.
evaluate.evaluate_model(split="test") verifies the authorization at the marker commit (verify with the session),
requires the session (require_test_session) and claims the model (claim_checkpoint) once; none of these fetches
(Review Gate ruling on stage B, 2026-11-29, item 3, IB-24: only begin and finish fetch and require HEAD to be the
remote branch's latest commit). finish_test_evaluation commits and pushes results/test_evaluation_result.json. A
marker without a result counts as evaluated: BLOCKED.

Statuses of the refusals (C1 ruling 4): caused by the environment (checkout, fetch, staged changes, commit or push)
BLOCKED; a missing or unbound record, a model whose state hash is not the marker's, a second TEST generation
ImplementationFail; an approval missing ApprovalRefused (BLOCKED); TestAlreadyEvaluated carries no status.

Ported from metrix/e1-pilot/src/metrix_e1/testgate.py (PROVENANCE.md): the records, counts, approvals and branch are
E1-V1's.
"""
import json
import re
import secrets
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path

from . import approvals as AP
from . import frozen as FZ
from . import interpretations as INT
from . import leakage as LK
from . import record as R
from . import stops as STP
from .errors import ImplementationFail, ProtocolStop

RESULTS = R.RESULTS_REL
ST10_RECORD_REL = RESULTS + "/st10_record.json"
AUDITOR_COUNTS_REL = FZ.V1B_REL + "/audit/st10_test_counts.json"
MARKER_REL = RESULTS + "/test_evaluation_marker.json"
RESULT_REL = RESULTS + "/test_evaluation_result.json"
GATE0_REL = RESULTS + "/gate0_record.json"
GATE_D_REL = RESULTS + "/gate_d_record.json"
SELECTION_REL = RESULTS + "/selection_freeze_record.json"
N_DEV_REL = RESULTS + "/n_dev_record.json"
CODE_PATHS = (FZ.V1B_REL + "/src", FZ.V1B_REL + "/run_v1b.py")
TEST_FILES = ("test_qa.jsonl", "general_test.jsonl", "d2_test.jsonl")
REMOTE = "origin"
HEX40 = re.compile(r"[0-9a-f]{40}")
_USERINFO = re.compile(r"([A-Za-z][A-Za-z0-9+.-]*://)[^/@\s]*@")


class TestAlreadyEvaluated(Exception):
    """TEST was evaluated (a result exists): any further TEST evaluation is refused. No section 9.6 status."""
    __test__ = False


def scrub(text):
    return _USERINFO.sub(r"\1", text)


def _git(root, *args):
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, check=False)


def _blob(root, spec):
    r = subprocess.run(["git", "-C", str(root), "cat-file", "blob", spec], capture_output=True, check=False)
    return r.stdout if r.returncode == 0 else None


def _refuse(message):
    return ImplementationFail("TEST path refused: %s" % message)


def _blocked(message):
    return ProtocolStop(None, "BLOCKED", scrub("TEST path refused: %s; report to the Owner" % message))


def _count(v):
    return type(v) is int and v >= 0


def _counts_ok(counts):
    """{L3a, L3b, L4, L5: int, L6, L8: {D1: int, D2: int}} with non-negative integers (no bool, no float)."""
    if not isinstance(counts, dict) or sorted(counts) != sorted(LK.TEST_CHECKS):
        return False
    for c, v in counts.items():
        if c in ("L6", "L8"):
            if not isinstance(v, dict) or sorted(v) != ["D1", "D2"] or not all(_count(x) for x in v.values()):
                return False
        elif not _count(v):
            return False
    return True


def rows_sha256(rows):
    """SHA-256 of the canonical JSONL bytes of parsed rows (equal to the file-byte hash of a TEST file written by
    test_data with frozen.jsonl_bytes)."""
    return FZ.sha256_hex(FZ.jsonl_bytes(rows))


def rows_hashes_of(data):
    missing = [n for n in TEST_FILES if n not in data]
    if missing:
        raise _refuse("no rows for %s" % missing)
    return {n: rows_sha256(data[n]) for n in TEST_FILES}


# ------------------------------------------------------------------------------------------------- git helpers

def remote_url(root):
    r = _git(root, "remote", "get-url", REMOTE)
    return scrub(r.stdout.strip() if r.returncode == 0 else REMOTE)


def repo_id(url):
    name = "/".join([x for x in re.split(r"[/:]", scrub(url).rstrip("/")) if x][-2:])
    return name[:-4] if name.endswith(".git") else name


def check_checkout(fz, repo_root):
    """C1 ruling 1 (module docstring). Returns the latest commit of the branch on the remote."""
    root = Path(repo_root)
    want = fz.repository
    got = repo_id(remote_url(root))
    if got != want:
        raise _blocked("remote %s is repository %r, not %r" % (REMOTE, got, want))
    local = _git(root, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    if local != fz.branch:
        raise _blocked("the checked-out branch %r is not %r" % (local, fz.branch))
    if _git(root, "rev-parse", "--is-shallow-repository").stdout.strip() == "true":
        raise _blocked("the clone is shallow")
    f = _git(root, "fetch", "-q", "--no-tags", REMOTE, "refs/heads/%s" % fz.branch)
    if f.returncode != 0:
        raise _blocked("cannot fetch %s %s: %s" % (REMOTE, fz.branch, f.stderr.strip()))
    tip = _git(root, "rev-parse", "--verify", "-q", "FETCH_HEAD^{commit}").stdout.strip()
    head = _git(root, "rev-parse", "--verify", "-q", "HEAD^{commit}").stdout.strip()
    if not HEX40.fullmatch(tip) or head != tip:
        raise _blocked("HEAD %s is not the latest commit %r of %s %s" % (head, tip, REMOTE, fz.branch))
    return tip


def _where(root, rel, tip):
    found = ["working tree"] if (Path(root) / rel).exists() else []
    if _git(root, "cat-file", "-e", "%s:%s" % (tip, rel)).returncode == 0:
        found.append("commit %s" % tip)
    return found


def check_commit_preconditions(fz, repo_root, what):
    """C1 ruling 2: the checkout, nothing staged, a committer identity, `git push --dry-run` accepted; else BLOCKED."""
    root = Path(repo_root)
    check_checkout(fz, root)
    if _git(root, "diff", "--cached", "--quiet").returncode != 0:
        raise _blocked("the git index holds staged changes; the commit of %s holds that path only" % what)
    if _git(root, "var", "GIT_COMMITTER_IDENT").returncode != 0:
        raise _blocked("no git committer identity")
    dry = _git(root, "push", "--dry-run", "--no-follow-tags", REMOTE, "HEAD:refs/heads/%s" % fz.branch)
    if dry.returncode != 0:
        raise _blocked("a dry-run push to %s %s fails: %s" % (REMOTE, fz.branch, dry.stderr.strip()))


def commit_paths(fz, repo_root, rels, message, what, retries=4, sleep=None):
    """Commit exactly `rels` and push (plain push, no tags); the remote ref must be HEAD afterwards. BLOCKED otherwise."""
    root = Path(repo_root)
    if _git(root, "diff", "--cached", "--quiet").returncode != 0:
        raise _blocked("the git index holds staged changes; the commit of %s holds its own paths only" % what)
    add = _git(root, "add", "--", *rels)
    staged = sorted(_git(root, "diff", "--cached", "--name-only").stdout.split())
    if add.returncode != 0 or staged != sorted(rels):
        raise ProtocolStop(None, "BLOCKED", scrub("staging %s failed (%s; staged %s); report to the Owner" % (
            what, add.stderr.strip(), staged)))
    c = _git(root, "commit", "-q", "-m", message)
    if c.returncode != 0:
        raise ProtocolStop(None, "BLOCKED", scrub("committing %s failed (%s); report to the Owner" % (
            what, (c.stdout + c.stderr).strip())))
    sleep = time.sleep if sleep is None else sleep
    head = _git(root, "rev-parse", "HEAD").stdout.strip()
    last = ""
    for i in range(retries):
        r = _git(root, "push", "--no-follow-tags", REMOTE, "HEAD:refs/heads/%s" % fz.branch)
        ls = _git(root, "ls-remote", REMOTE, "refs/heads/%s" % fz.branch)
        if r.returncode == 0 and ls.returncode == 0 and ls.stdout.split()[:1] == [head]:
            return head
        last = (r.stderr + ls.stderr).strip()
        if i + 1 < retries:
            sleep(2 ** (i + 1))
    raise ProtocolStop(None, "BLOCKED", scrub("%s is committed (%s) but was not pushed (%s); report to the Owner" % (
        what, head, last)))


def code_commit(repo_root):
    """HEAD; refused while the code (CODE_PATHS) has uncommitted or untracked changes."""
    st = _git(repo_root, "status", "--porcelain", "--untracked-files=all", "--", *CODE_PATHS)
    head = _git(repo_root, "rev-parse", "--verify", "HEAD^{commit}")
    if st.returncode != 0 or head.returncode != 0:
        raise ImplementationFail("cannot read the git state of %s" % repo_root)
    if st.stdout.strip():
        raise ImplementationFail("uncommitted changes in the code (%s):\n%s" % (", ".join(CODE_PATHS), st.stdout))
    return head.stdout.strip()


# ------------------------------------------------------------------------------------------------ authorization

def _pushed(fz, root, rel, kind, tip, mode_name="formal"):
    try:
        return R.pushed_record(root, rel, kind, fz.record.commit, tip, mode_name)
    except R.NotCommitted as e:
        raise _refuse("%s (protocol 9.5 / ST13: TEST only after the records are committed and pushed)" % e) from e


def _records(fz, root, tip):
    """The three committed and pushed records TEST needs, with their content checks."""
    g0, g0_sha = _pushed(fz, root, GATE0_REL, "gate0", tip)
    if (g0.get("gate0") or {}).get("gate0_status") != "PASS":
        raise _refuse("%s: Gate 0 status is not PASS" % GATE0_REL)
    gd, gd_sha = _pushed(fz, root, GATE_D_REL, "gate_d", tip)
    if (gd.get("gate_d") or {}).get("gate_d_status") != "PASS":
        raise _refuse("%s: Gate D status is not PASS" % GATE_D_REL)
    sel, sel_sha = _pushed(fz, root, SELECTION_REL, "selection_freeze", tip)
    early = sel.get("early_stop")
    if not isinstance(early, dict) or early.get("stop") is not None:
        raise _refuse("%s: the run stopped with %r (v1b 6.8 item 6, ST21 / ST22: TEST is not generated or evaluated)"
                      % (SELECTION_REL, (early or {}).get("stop") if isinstance(early, dict) else early))
    ck = sel.get("test_checkpoints")
    if not isinstance(ck, list) or not all(isinstance(x, dict) and FZ.HEX64.fullmatch(str(x.get("state_sha256", "")))
                                           for x in ck):
        raise _refuse("%s: test_checkpoints is not a list of checkpoints with state_sha256" % SELECTION_REL)
    if not ck:
        raise _refuse("%s: the TEST list is empty (no comparable method and t)" % SELECTION_REL)
    return {"gate0": (g0, g0_sha), "gate_d": (gd, gd_sha), "selection_freeze": (sel, sel_sha)}


def authorize(fz, repo_root):
    """Section 10 step 10: build the TestAuthorization (module docstring). Raises on any missing precondition."""
    root = Path(repo_root)
    problem = INT.pending_problem()
    if problem:
        raise _refuse(problem)
    tip = check_checkout(fz, root)
    recs = _records(fz, root, tip)
    appr = AP.require(root, AP.EVENT_TEST_GENERATION, fz.branch, REMOTE)
    return LK.TestAuthorization(fz.record.commit, recs["selection_freeze"][1], appr.sha256,
                                gate0_record_sha256=recs["gate0"][1], gate_d_record_sha256=recs["gate_d"][1])


def verify(authorization, fz, repo_root=None, session=None):
    """Every TEST path (via leakage.verify_authorization): the authorization still matches the committed and pushed
    records and approval, and no interpretation is PENDING. Returns the records.
    Without `session` the remote branch is fetched and HEAD must be its latest commit (check_checkout). With the
    TestSession of this process (step 11, between the TEST marker and the result) nothing is fetched: the checkout
    must be the branch at the session's marker commit (_check_session_checkout), and the records and the approval are
    read at that commit, which begin_test_evaluation checked to be the remote branch's latest commit after pushing it
    (Review Gate ruling on stage B, 2026-11-29, item 3, IB-24; as the Pilot after its C2 ruling). Nobody pushes to the
    branch between the marker commit and the result commit (RUNBOOK_A100_V1.md); finish_test_evaluation fetches
    again and refuses when somebody did."""
    root = Path(repo_root) if repo_root is not None else fz.repo_root
    problem = INT.pending_problem()
    if problem:
        raise _refuse(problem)
    if session is None:
        tip, at = check_checkout(fz, root), None
    else:
        if not isinstance(session, TestSession) or _LIVE.get(session.session_id) is not session:
            raise _refuse("no TEST session of this process (begin_test_evaluation)")
        _check_session_checkout(fz, root, session)
        tip = at = session.marker_commit
    recs = _records(fz, root, tip)
    appr = AP.require(root, AP.EVENT_TEST_GENERATION, fz.branch, REMOTE, at_commit=at)
    got = (recs["selection_freeze"][1], appr.sha256, recs["gate0"][1], recs["gate_d"][1])
    want = (authorization.selection_record_sha256, authorization.approval_sha256, authorization.gate0_record_sha256,
            authorization.gate_d_record_sha256)
    if got != want:
        raise _refuse("the authorization is not bound to the committed records and approval (%r vs %r)" % (want, got))
    return recs


def auth_fields(a):
    return {"selection_record_sha256": a.selection_record_sha256, "approval_sha256": a.approval_sha256,
            "gate0_record_sha256": a.gate0_record_sha256, "gate_d_record_sha256": a.gate_d_record_sha256}


# ------------------------------------------------------------------------------------------------- ST10 record

def refuse_if_st10_record(fz, repo_root):
    """TEST is generated once: refused when an ST10 record exists (working tree or the remote branch's latest commit)."""
    where = _where(repo_root, ST10_RECORD_REL, check_checkout(fz, repo_root))
    if where:
        raise ImplementationFail("%s exists (%s): TEST is generated once" % (ST10_RECORD_REL, ", ".join(where)))


def st10_record(fz, authorization, report, test_files, exclusions, repo_root, test_load=None):
    """The ST10 record: raw counts of the TEST part (only checks[c]["value"] of leakage.run_test_part), TEST file
    sha256 ({name: bytes as written}), exclusion counts, code commit, authorization; `test_load`: the TEST memory
    pre-check values computed at step 10 (evaluate.test_load_check: per part the batch size and the largest batch
    token load of TEST and DEV; TARGET_SPACE.json reported_values; V1B-I19). Only counts."""
    if sorted(report["checks"]) != sorted(LK.TEST_CHECKS):
        raise ImplementationFail("TEST part checks %s, expected %s" % (sorted(report["checks"]), sorted(LK.TEST_CHECKS)))
    counts = {c: report["checks"][c]["value"] for c in LK.TEST_CHECKS}
    if not _counts_ok(counts):
        raise ImplementationFail("TEST part counts are not non-negative integers: %r" % (counts,))
    if sorted(test_files) != sorted(TEST_FILES):
        raise ImplementationFail("TEST files %s, expected %s" % (sorted(test_files), sorted(TEST_FILES)))
    return {"kind": "st10", "mode": "formal", "label": None, "frozen_commit": authorization.frozen_commit,
            "authorization": auth_fields(authorization), "files": {n: FZ.sha256_hex(test_files[n]) for n in TEST_FILES},
            "exclusions": exclusions, "code_commit": code_commit(repo_root), "counts": counts,
            "test_load_precheck": test_load}


def write_st10_record(fz, authorization, report, test_files, exclusions, repo_root, test_load=None):
    rec = st10_record(fz, authorization, report, test_files, exclusions, repo_root, test_load)
    path = Path(repo_root) / ST10_RECORD_REL
    if path.exists():
        raise ImplementationFail("%s exists; TEST is generated once" % ST10_RECORD_REL)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rec, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return path, rec


def auditor_counts_record(fz, general_test_sha256, d2_test_sha256, l6, l8):
    """The layout of the data-auditor's file AUDITOR_COUNTS_REL (written by the data-auditor; for the RUNBOOK and
    the tests)."""
    return {"kind": "st10_auditor_counts", "frozen_commit": fz.record.commit, "general_test_sha256": general_test_sha256,
            "d2_test_sha256": d2_test_sha256, "L6": l6, "L8": l8}


def _committed(root, rel, what):
    try:
        return R.committed_json(root, rel)
    except R.NotCommitted as e:
        raise _refuse("%s: %s" % (what, e)) from e


def st10_check(fz, contract, authorization, rows_hashes, repo_root):
    """The ST10 gate from the committed records (module docstring). Returns (sha256 of the ST10 record, of the
    data-auditor's file). Raises ImplementationFail (refused) or stops.Stop ST10 (BLOCKED)."""
    root = Path(repo_root)
    rec, rec_sha = _committed(root, ST10_RECORD_REL, "ST10 record")
    if rec.get("kind") != "st10" or rec.get("mode") != "formal" or rec.get("frozen_commit") != authorization.frozen_commit:
        raise _refuse("%s is not the formal ST10 record of freeze commit %s" % (ST10_RECORD_REL, authorization.frozen_commit))
    if rec.get("authorization") != auth_fields(authorization):
        raise _refuse("ST10 record is not bound to this authorization")
    if rec.get("files") != rows_hashes:
        raise _refuse("TEST files of the ST10 record %r differ from the TEST rows %r" % (rec.get("files"), rows_hashes))
    cc = rec.get("code_commit")
    if not (isinstance(cc, str) and HEX40.fullmatch(cc) and
            _git(root, "merge-base", "--is-ancestor", cc, "HEAD").returncode == 0):
        raise _refuse("code commit %r of the ST10 record is not an ancestor of HEAD" % (cc,))
    if not _counts_ok(rec.get("counts")):
        raise _refuse("ST10 record counts %r are not one count per check" % (rec.get("counts"),))
    aud, aud_sha = _committed(root, AUDITOR_COUNTS_REL, "data-auditor's TEST counts")
    if aud.get("kind") != "st10_auditor_counts" or aud.get("frozen_commit") != authorization.frozen_commit:
        raise _refuse("%s is not the data-auditor's counts for freeze commit %s" % (AUDITOR_COUNTS_REL,
                                                                                    authorization.frozen_commit))
    if (aud.get("general_test_sha256"), aud.get("d2_test_sha256")) != (rows_hashes["general_test.jsonl"],
                                                                       rows_hashes["d2_test.jsonl"]):
        raise _refuse("the data-auditor counted other TEST files than the ST10 record names")
    a_counts = {c: aud.get(c) for c in ("L6", "L8")}
    if not all(isinstance(v, dict) and sorted(v) == ["D1", "D2"] and all(_count(x) for x in v.values())
               for v in a_counts.values()):
        raise _refuse("the data-auditor's L6 / L8 counts %r are not {D1, D2} integers" % (a_counts,))
    STP.st10(fz, contract, rec["counts"], a_counts, LK.rules(fz.split_manifest)["limits"])
    return rec_sha, aud_sha


# ------------------------------------------------------------------------------------------------ TEST once

def refuse_if_marker(fz, repo_root):
    root = Path(repo_root)
    tip = check_checkout(fz, root)
    where, result = _where(root, MARKER_REL, tip), _where(root, RESULT_REL, tip)
    if result:
        raise TestAlreadyEvaluated("TEST was already evaluated (%s in %s): TEST is evaluated once" % (
            RESULT_REL, ", ".join(result)))
    if where:
        raise ProtocolStop(None, "BLOCKED", "TEST evaluation was already started (marker %s in %s) and no result was "
                           "committed: it counts as evaluated; report to the Owner" % (MARKER_REL, ", ".join(where)))


@dataclass
class TestSession:
    __test__ = False
    session_id: str
    marker_commit: str
    evaluated: set = field(default_factory=set)


_LIVE = {}


# Protocol 5 (TEST 评测) and 6.4: the parts of each model's TEST evaluation (V1-I23).
FACT_PARTS = ("qa", "em")
N_PARTS = ("qa", "em", "cb", "d1", "d2")             # N also does the TRAIN closed book (T3) and D1, D2 TEST
ISO_PARTS = ("qa", "em", "d1", "d2")                 # the s_t checkpoints of the TEST list also do D1, D2 TEST


def model_name(run, step):
    """The name of a checkpoint in the TEST marker: '<run>@<step>' (the run record's checkpoint of that step)."""
    return "%s@%d" % (run, step)


def _run_checkpoint(fz, root, tip, run, step=None, mode_name="formal"):
    """(step, state_sha256) of a checkpoint in the pushed run record results/runs/<run>.json (its "checkpoints": the
    save_checkpoint infos): the one of `step`, or with step None the run's only checkpoint (F@d0, S, Y)."""
    rel = "%s/runs/%s.json" % (RESULTS, run)
    rec, _ = _pushed(fz, root, rel, "run", tip, mode_name)
    hits = [c for c in rec.get("checkpoints") or [] if isinstance(c, dict) and (step is None or c.get("step") == step)]
    if len(hits) != 1 or not FZ.HEX64.fullmatch(str(hits[0].get("state_sha256", ""))) or type(hits[0].get("step")) is not int:
        raise _refuse("%s has no single checkpoint%s with a step and a state_sha256" % (
            rel, "" if step is None else " of step %d" % step))
    return hits[0]["step"], hits[0]["state_sha256"]


def test_models(fz, contract, root, tip, selection, base_model_sha256, mode_name="formal"):
    """Every model TEST evaluates with its state_sha256 and parts (v1b 10 step 11; V1-I23), derived from the pushed
    records: N (the loaded base model's hash, which must equal the state_sha256 of N in the pushed
    results/n_dev_record.json: Review Gate ruling on stage B, 2026-11-29, item 8, IB-47), F@d0 for each seed (its run
    record's checkpoint), S and Y for each seed (their final checkpoints) -- fact QA and EM only, as v1's F at d0, S
    and Y --, and every s_t checkpoint of the selection freeze record's TEST list (QA, EM, D1, D2). Names
    '<run>@<step>' (model_name). Two names with one state_sha256 are refused (a checkpoint is evaluated once).
    `mode_name` "smoke": the records of the smoke test's throw-away repository (its synthetic TEST stage); the TEST
    path itself (begin_test_evaluation) uses formal records only."""
    if not FZ.HEX64.fullmatch(str(base_model_sha256)):
        raise _refuse("base model hash %r" % (base_model_sha256,))
    n_rec, _ = _pushed(fz, root, N_DEV_REL, "n_dev", tip, mode_name)
    if n_rec.get("state_sha256") != base_model_sha256:
        raise _refuse("the loaded base model's state_sha256 %s is not N's %r in the pushed %s (IB-47)" % (
            base_model_sha256, n_rec.get("state_sha256"), N_DEV_REL))
    models = {"N": {"state_sha256": base_model_sha256, "parts": list(N_PARTS)}}
    for m in ("F_d0", "S", "Y"):
        for s in contract.methods[m].seeds:
            run = "%s-seed%d" % (m, s)
            step, sha = _run_checkpoint(fz, root, tip, run, None, mode_name)
            models[model_name(run, step)] = {"state_sha256": sha, "parts": list(FACT_PARTS)}
    for x in selection["test_checkpoints"]:
        if not isinstance(x.get("run"), str) or type(x.get("s_t")) is not int:
            raise _refuse("a test checkpoint of the selection freeze record has no run or s_t: %r" % (x,))
        _, sha = _run_checkpoint(fz, root, tip, x["run"], x["s_t"], mode_name)
        if sha != x["state_sha256"]:
            raise _refuse("%s@%d: the freeze record's hash differs from the run record's" % (x["run"], x["s_t"]))
        name = model_name(x["run"], x["s_t"])
        if name in models:
            raise _refuse("%s is twice in the TEST models" % name)
        models[name] = {"state_sha256": x["state_sha256"], "parts": list(ISO_PARTS)}
    hashes = [m["state_sha256"] for m in models.values()]
    if len(set(hashes)) != len(hashes):
        raise _refuse("two TEST models have the same state_sha256 (a checkpoint is evaluated once)")
    return models


def begin_test_evaluation(fz, contract, authorization, data, base_model_sha256, repo_root, retries=4, sleep=None):
    """Start the single TEST evaluation: no marker or result; the authorization; the pushed approval of
    test_evaluation; the ST10 gate for the TEST rows in `data`; the models of test_models() from the pushed records;
    the commit and push preconditions; then the marker is written, committed alone and pushed. Returns the
    TestSession."""
    root = Path(repo_root)
    refuse_if_marker(fz, root)
    recs = verify(authorization, fz, root)
    appr = AP.require(root, AP.EVENT_TEST_EVALUATION, fz.branch, REMOTE)
    rows_hashes = rows_hashes_of(data)
    st10_sha, aud_sha = st10_check(fz, contract, authorization, rows_hashes, root)
    models = test_models(fz, contract, root, check_checkout(fz, root), recs["selection_freeze"][0], base_model_sha256)
    check_commit_preconditions(fz, root, "the TEST marker")
    sid = secrets.token_hex(16)
    marker = {"kind": "test_evaluation_marker", "mode": "formal", "frozen_commit": authorization.frozen_commit,
              "authorization": auth_fields(authorization), "approval_test_evaluation_sha256": appr.sha256,
              "remote": remote_url(root), "branch": fz.branch, "st10_record_sha256": st10_sha,
              "auditor_counts_sha256": aud_sha, "test_files_sha256": rows_hashes, "models": models,
              "code_commit": code_commit(root), "session_id": sid,
              "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    blob = (json.dumps(marker, ensure_ascii=False, indent=1, sort_keys=True) + "\n").encode("utf-8")
    path = root / MARKER_REL
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(blob)
    head = commit_paths(fz, root, [MARKER_REL], "metrix: E1-V1B TEST evaluation marker (section 10 step 11: TEST is "
                        "evaluated once)", "the TEST marker", retries, sleep)
    if _blob(root, "%s:%s" % (head, MARKER_REL)) != blob or _blob(root, "%s^:%s" % (head, MARKER_REL)) is not None:
        raise _blocked("the pushed commit %s does not hold this TEST marker alone: it counts as evaluated" % head)
    s = TestSession(sid, head)
    _LIVE[sid] = s
    return s


def _check_session_checkout(fz, root, session):
    local = _git(root, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    head = _git(root, "rev-parse", "--verify", "-q", "HEAD^{commit}").stdout.strip()
    if local != fz.branch or head != session.marker_commit:
        raise _blocked("the checkout is %r at %s, not %r at the TEST marker commit %s" % (
            local, head, fz.branch, session.marker_commit))


def require_test_session(fz, contract, authorization, session, name, parts, data, model, repo_root):
    """Before a TEST evaluation (evaluate.evaluate_model, split "test"): the session of this process; the checkout at
    the marker commit; the TEST rows are the marker's; the ST10 gate holds; `name` is a model of the marker not yet
    evaluated, `parts` its parts; the model's state_sha256 is the marker's. Claims nothing."""
    from .train import state_sha256
    root = Path(repo_root)
    if not isinstance(session, TestSession) or _LIVE.get(session.session_id) is not session:
        raise _refuse("no TEST session of this process (begin_test_evaluation)")
    _check_session_checkout(fz, root, session)
    marker, _ = _committed(root, MARKER_REL, "TEST marker")
    rows_hashes = rows_hashes_of(data)
    if marker.get("test_files_sha256") != rows_hashes:
        raise _refuse("the TEST rows are not the files of the marker")
    st10_check(fz, contract, authorization, rows_hashes, root)
    m = marker["models"].get(name)
    if m is None:
        raise _refuse("%r is not a model TEST evaluates" % name)
    if name in session.evaluated:
        raise _refuse("%s was already evaluated on TEST in this session" % name)
    if list(parts) != list(m["parts"]):
        raise _refuse("%s: parts %r are not the marker's %r" % (name, list(parts), m["parts"]))
    got = state_sha256(model)
    if got != m["state_sha256"]:
        raise _refuse("the model's state sha256 %s is not the marker's %s for %s" % (got, m["state_sha256"], name))


def claim_checkpoint(session, name):
    if not isinstance(session, TestSession) or _LIVE.get(session.session_id) is not session:
        raise _refuse("no TEST session of this process")
    if name in session.evaluated:
        raise _refuse("%s was already evaluated on TEST in this session" % name)
    session.evaluated.add(name)


TEST_DETAILS_REL = RESULTS + "/test_details/"


def finish_test_evaluation(fz, session, result, repo_root, retries=4, sleep=None, details=()):
    """After every model of the marker was claimed: commit and push results/test_evaluation_result.json, with
    `details` (stage C): the per-unit TEST files the caller wrote under results/test_details/ (protocol 14: every
    per-unit value is committed; no TEST text), in the same commit."""
    bad = [d for d in details if not str(d).startswith(TEST_DETAILS_REL)]
    if bad:
        raise _refuse("TEST details outside %s: %s" % (TEST_DETAILS_REL, bad))
    root = Path(repo_root)
    if not isinstance(session, TestSession) or _LIVE.get(session.session_id) is not session:
        raise _refuse("no TEST session of this process")
    _check_session_checkout(fz, root, session)
    marker, _ = _committed(root, MARKER_REL, "TEST marker")
    left = [m for m in marker["models"] if m not in session.evaluated]
    if left:
        raise _refuse("models not evaluated on TEST: %s" % left)
    check_commit_preconditions(fz, root, "the TEST result")
    path = root / RESULT_REL
    path.write_text(json.dumps(dict(result, session_id=session.session_id, marker_commit=session.marker_commit),
                               ensure_ascii=False, indent=1, sort_keys=True, default=str) + "\n", encoding="utf-8")
    head = commit_paths(fz, root, [RESULT_REL] + list(details), "metrix: E1-V1B TEST evaluation result (section 10 "
                        "step 11)", "the TEST result", retries, sleep)
    del _LIVE[session.session_id]
    return head
