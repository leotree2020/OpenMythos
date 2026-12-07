"""The TEST gate of METRIX E2: authorization, ST10 from committed records, the TEST marker, TEST evaluated once.

E2 protocol 9 (TEST: after the selection freeze record is committed and pushed and the Owner's approval is pushed;
generated once at step 10, evaluated once at step 11; the TEST marker and "evaluated once" as v1b 9.5 and 10 step 11,
with the memory pre-check V1-I35), 3 (L3a-L5, L6, L8 TEST parts by the Executor and the data-auditor, counts only,
equal), 4.2 (D1 TEST exclusions recorded per domain), 11.2 ST10, ST13, ST23-ST27 (no TEST after them), 16
(approvals test_generation and test_evaluation; ST16).

Copied from metrix/e1-v1b/src/metrix_e1v1b/testgate.py (commit b76a77d; SUBMISSION_NOTE.md); every defense of v1b is
kept (the checkout and fetch, the commit and push preconditions, the pushed records bound by sha256, the approvals,
the ST10 gate from the committed record and the data-auditor's committed counts, the marker committed alone and
pushed before any TEST evaluation, the per-model claim, no fetch between the marker and the result (IB-24), the
result committed with the per-unit files). Changed for E2: the paths (metrix/e2/), the code paths (metrix/e2/src,
metrix/e2/run_e2.py); the authorization needs only the selection freeze record (E2 has no Gate 0 or Gate D record;
E2-I8) and refuses one that names a stop code or has an empty TEST list; the ST10 record holds E2's reported fields
(files, v1b_regeneration, counts, exclusions, d1_test, test_load; ARM_SPACE.json reported_values[7]); the models
(test_models: N, RAG, the TEST list's checkpoints with their aliases; E2-I3, E2-I8).

E2B: copied from metrix/e2/src/metrix_e2/testgate.py (commit 45a0c52); changed only the entry point in CODE_PATHS
(metrix/e2b/run_e2b.py; the paths follow frozen_e2.E2_REL = metrix/e2b) and the prefix "metrix: E2B" of the commit
messages of the TEST marker and the TEST result.

Implementation-ruling patch (Owner message metrix/e2/tasks/E2_IMPL_RULING_OWNER_MESSAGE.md, 2026-12-06): part B item 1,
before the TEST marker (and before TEST is generated) every field the TEST evaluation reads after the marker from the
selection freeze record and the run records exists and parses (test_inputs_problems; authorize, check_test_inputs,
begin_test_evaluation); otherwise refused, naming each missing item. The read after the marker
(pipeline.test_result_content) is unchanged (part B item 2). Part A item 3 (E2-I7 reading (a)): the ST10 of the D1 TEST
exclusion (a domain with fewer than 60 kept windows) writes results/st10_record.json with only the stop and the
per-domain values (st10_stop_record, write_st10_stop_record); refuse_if_st10_record then refuses a second generation.

What the gate guards against (C1 ruling of the Pilot, kept): an Executor who follows the rules and the RUNBOOK
evaluating TEST twice by accident, or evaluating TEST while ST10 does not hold. Deliberate tampering by someone with
write access is left to GitHub's branch protection and the review records.

The checkout (check_checkout): remote REMOTE is the repository of DATA_MANIFEST.json origin.repository, the E2 branch
(frozen_e2.E2Frozen.branch) is checked out, the clone is not shallow, and HEAD is the latest commit of the branch on
the remote, fetched now; otherwise BLOCKED. A record "exists" when it is in the working tree or in the file tree of
that latest commit.

Statuses of the refusals: caused by the environment (checkout, fetch, staged changes, commit or push) BLOCKED; a
missing or unbound record, a model whose state hash is not the marker's, a second TEST generation ImplementationFail;
an approval missing ApprovalRefused (BLOCKED); TestAlreadyEvaluated carries no status.
"""
import json
import re
import secrets
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path

from . import approvals as AP
from . import contract_e2 as CE
from . import frozen as FZ
from . import frozen_e2 as FE
from . import interpretations as INT
from . import leakage as LK
from . import metrics as MT
from . import record as R
from . import stops as STP
from .errors import ImplementationFail, ProtocolStop

RESULTS = R.RESULTS_REL
ST10_RECORD_REL = RESULTS + "/st10_record.json"
AUDITOR_COUNTS_REL = FE.E2_REL + "/audit/st10_test_counts.json"
MARKER_REL = RESULTS + "/test_evaluation_marker.json"
RESULT_REL = RESULTS + "/test_evaluation_result.json"
SELECTION_REL = RESULTS + "/selection_freeze_record.json"
N_DEV_REL = RESULTS + "/n_dev_record.json"
CODE_PATHS = (FE.E2_REL + "/src", FE.E2_REL + "/run_e2b.py")
TEST_FILES = FE.TEST_FILES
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
    """The committed and pushed selection freeze record TEST needs (E2-I8), with its content checks: no stop code
    (ST23-ST27 and every other stop: TEST is not generated or evaluated) and a non-empty TEST list of checkpoints with
    a state_sha256."""
    sel, sel_sha = _pushed(fz, root, SELECTION_REL, "selection_freeze", tip)
    early = sel.get("early_stop")
    if not isinstance(early, dict) or early.get("stop") is not None:
        raise _refuse("%s: the run stopped with %r (E2 11.2: TEST is not generated or evaluated)" % (
            SELECTION_REL, (early or {}).get("stop") if isinstance(early, dict) else early))
    ck = sel.get("test_checkpoints")
    if not isinstance(ck, list) or not all(isinstance(x, dict) and FZ.HEX64.fullmatch(str(x.get("state_sha256", "")))
                                           for x in ck):
        raise _refuse("%s: test_checkpoints is not a list of checkpoints with state_sha256" % SELECTION_REL)
    if not ck:
        raise _refuse("%s: the TEST list is empty" % SELECTION_REL)
    return {"selection_freeze": (sel, sel_sha)}


def authorize(fz, repo_root):
    """E2 12 step 10: build the TestAuthorization (module docstring). Raises on any missing precondition; the content
    the TEST evaluation reads after the marker is checked here too (require_test_inputs, without the batch-1 facts:
    test_data and test-evaluate repeat it with them once the data directory is read)."""
    root = Path(repo_root)
    problem = INT.pending_problem()
    if problem:
        raise _refuse(problem)
    tip = check_checkout(fz, root)
    recs = _records(fz, root, tip)
    require_test_inputs(fz, root, tip, recs["selection_freeze"][0])
    appr = AP.require(root, AP.EVENT_TEST_GENERATION, fz.branch, REMOTE)
    return LK.TestAuthorization(fz.record.commit, recs["selection_freeze"][1], appr.sha256)


def verify(authorization, fz, repo_root=None, session=None):
    """Every TEST path (via leakage.verify_authorization): the authorization still matches the committed and pushed
    selection freeze record and approval, and no interpretation is PENDING. Returns the records. Without `session` the
    remote branch is fetched and HEAD must be its latest commit (check_checkout). With the TestSession of this process
    (step 11, between the TEST marker and the result) nothing is fetched: the checkout must be the branch at the
    session's marker commit, and the record and the approval are read at that commit (IB-24)."""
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
    got = (recs["selection_freeze"][1], appr.sha256)
    want = (authorization.selection_record_sha256, authorization.approval_sha256)
    if got != want or authorization.gate0_record_sha256 is not None or authorization.gate_d_record_sha256 is not None:
        raise _refuse("the authorization is not bound to the committed record and approval (%r vs %r)" % (want, got))
    return recs


def auth_fields(a):
    return {"selection_record_sha256": a.selection_record_sha256, "approval_sha256": a.approval_sha256}


# ---------------------------------------------------------------------- the content read after the TEST marker

def _int_key(k):
    try:
        return int(k)
    except (TypeError, ValueError):
        return None


def _number(v):
    return type(v) in (int, float)


def test_list_uses(contract, comparable):
    """Protocol 9, the TEST list (pipeline.test_checkpoints): {(key, seed)} the TEST list's "uses" must name, from
    `comparable` ({key: bool}): F's stage 1 for every seed, every comparable arm for every seed, A's stage 1 for every
    seed when A-seq is comparable."""
    seeds = list(contract.seeds)
    keys = ["F-stage1"] + [a for a in MT.ARMS if comparable.get(a)] + (["A-stage1"] if comparable.get("A-seq") else [])
    return {(k, s) for k in keys for s in seeds}


def test_inputs_problems(fz, repo_root, tip, freeze, batch1=None, mode_name="formal"):
    """Implementation-ruling patch part B item 1: every field the TEST evaluation reads after the TEST marker from the
    selection freeze record `freeze` and from the pushed run records (at `tip`) exists and parses. What is read after
    the marker (pipeline.test_evaluate and test_result_content, metrics.compute on TEST): the TEST list's checkpoints
    (run, step, state_sha256, aliases, uses: {key, seed}) and each one's run-record checkpoint (step, state_sha256
    equal to the list's, path, bytes; pipeline.checkpoint_of, Run.reload); statuses (comparable of every stage-1 and arm
    key; protocol 9 fixes the uses from them); dev_values.comparisons (for every comparison of the primary family with a
    side not TEST-full, its single NOT_REACHED DEV comparison with dev_values, exactly as metrics._dev_values_of reads
    it); draws (seed keys; for every F-rep1 seed of the TEST list a {fact_id: times drawn} map, covering `batch1` when
    given; metrics.f_rep1_groups); cost (per arm {"seeds": {seed: cost}}; every comparable arm with all seeds; every
    arm with all seeds the numeric fields of metrics.COST_MEAN_KEYS). Returns the problems (empty: complete)."""
    out = []
    contract = CE.load(fz)
    seeds = list(contract.seeds)
    keys = MT.STAGE1 + MT.ARMS
    # statuses
    st = freeze.get("statuses")
    comparable = {}
    if not isinstance(st, dict):
        out.append("statuses missing")
    else:
        extra = sorted(k for k in st if k != "Z" and k not in keys)
        if extra:
            out.append("statuses: unknown keys %s" % extra)
        for k in keys:
            v = st.get(k)
            if not (isinstance(v, dict) and type(v.get("comparable")) is bool):
                out.append("statuses.%s.comparable missing" % k)
            else:
                comparable[k] = v["comparable"]
    # the TEST list and the run records
    uses = {}
    names = set()
    ck = freeze.get("test_checkpoints")
    for i, x in enumerate(ck if isinstance(ck, list) else []):
        where = "test_checkpoints[%d]" % i
        if not (isinstance(x, dict) and isinstance(x.get("run"), str) and x["run"] and type(x.get("step")) is int):
            out.append("%s: run or step missing" % where)
            continue
        name = model_name(x["run"], x["step"])
        where = "%s (%s)" % (where, name)
        if name in names:
            out.append("%s: listed twice" % where)
        names.add(name)
        sha = x.get("state_sha256")
        if not FZ.HEX64.fullmatch(str(sha or "")):
            out.append("%s: state_sha256 missing" % where)
        al = x.get("aliases")
        if not (isinstance(al, list) and all(isinstance(a, str) for a in al)):
            out.append("%s: aliases is not a list of run names" % where)
        us = x.get("uses")
        if not (isinstance(us, list) and us):
            out.append("%s: uses missing or empty" % where)
        for u in us if isinstance(us, list) else []:
            if not (isinstance(u, dict) and u.get("key") in keys and type(u.get("seed")) is int
                    and u["seed"] in seeds):
                out.append("%s: use %r is not {key: a stage-1 or arm key, seed: a seed of the protocol}" % (where, u))
            elif (u["key"], u["seed"]) in uses:
                out.append("%s: %s seed %d is read from two checkpoints" % (where, u["key"], u["seed"]))
            else:
                uses[(u["key"], u["seed"])] = name
        rel = "%s/runs/%s.json" % (RESULTS, x["run"])
        try:
            rec, _ = _pushed(fz, repo_root, rel, "run", tip, mode_name)
        except ImplementationFail as e:
            out.append("%s: run record %s" % (where, e))
            continue
        hits = [c for c in rec.get("checkpoints") or [] if isinstance(c, dict) and c.get("step") == x["step"]]
        if len(hits) != 1:
            out.append("%s: %s has %d checkpoints of step %d, not one" % (where, rel, len(hits), x["step"]))
            continue
        c = hits[0]
        if not FZ.HEX64.fullmatch(str(c.get("state_sha256") or "")) or c.get("state_sha256") != sha:
            out.append("%s: %s state_sha256 %r is not the TEST list's" % (where, rel, c.get("state_sha256")))
        if not (isinstance(c.get("path"), str) and c["path"]):
            out.append("%s: %s checkpoint path missing" % (where, rel))
        if not (type(c.get("bytes")) is int and c["bytes"] >= 0):
            out.append("%s: %s checkpoint bytes missing" % (where, rel))
    if len(comparable) == len(keys):
        want = test_list_uses(contract, comparable)
        if set(uses) != want:
            out.append("test_checkpoints: the uses miss %s and add %s against protocol 9's TEST list" % (
                sorted(want - set(uses)), sorted(set(uses) - want)))
    # the primary family: the DEV values of every comparison NOT_REACHED on TEST
    dv = freeze.get("dev_values")
    fam = dv.get("comparisons") if isinstance(dv, dict) else None
    if not isinstance(fam, list):
        out.append("dev_values.comparisons missing")
    else:
        sd = MT.SplitData("TEST", [], {}, {}, ends={k: {s: None for s in seeds if (k, s) in uses} for k in keys},
                          comparable=comparable)
        for x, y, metric, batch in contract.metrics.family:
            name = "R" if metric == "R" else "Acq%d" % batch
            if MT.full(sd, x, contract) and MT.full(sd, y, contract):
                continue
            try:
                MT._dev_values_of(fam, x, y, name)
            except ImplementationFail:
                out.append("dev_values.comparisons: the comparison %s-%s %s is NOT_REACHED on TEST and has no single "
                           "NOT_REACHED DEV comparison with dev_values" % (x, y, name))
    # F-rep1's draws
    dr = freeze.get("draws")
    if dr is not None and not isinstance(dr, dict):
        out.append("draws is not a map of seeds")
        dr = {}
    dr = {_int_key(s): d for s, d in (dr or {}).items()}
    if None in dr:
        out.append("draws: a key is not a seed")
    for s in seeds:
        if ("F-rep1", s) not in uses:
            continue
        d = dr.get(s)
        if not (isinstance(d, dict) and all(type(n) is int and n >= 0 for n in d.values())):
            out.append("draws.%d missing (F-rep1 seed %d is in the TEST list)" % (s, s))
        elif batch1 is not None:
            gap = [f for f in batch1 if f not in d]
            if gap:
                out.append("draws.%d lacks %d facts of batch 1 (first %s)" % (s, len(gap), gap[0]))
    # the cost
    cost = freeze.get("cost")
    if cost is not None and not isinstance(cost, dict):
        out.append("cost is not a map of arms")
        cost = {}
    for arm, per in (cost or {}).items():
        sv = per.get("seeds", {}) if isinstance(per, dict) else None
        if not isinstance(sv, dict) or any(_int_key(s) is None for s in sv):
            out.append("cost.%s.seeds is not a map of seeds" % arm)
    for arm in MT.ARMS:
        per = (cost or {}).get(arm)
        sv = per.get("seeds") if isinstance(per, dict) else None
        sv = {_int_key(s): v for s, v in sv.items()} if isinstance(sv, dict) else {}
        if comparable.get(arm) and not all(s in sv for s in seeds):
            out.append("cost.%s lacks seeds %s (the arm is comparable)" % (arm, [s for s in seeds if s not in sv]))
        if all(s in sv for s in seeds):
            for s in seeds:
                v = sv[s]
                bad = [k for k in MT.COST_MEAN_KEYS if not (isinstance(v, dict) and _number(v.get(k)))]
                if bad:
                    out.append("cost.%s.seeds.%d lacks the numbers %s" % (arm, s, bad))
    return out


def require_test_inputs(fz, repo_root, tip, freeze, batch1=None, mode_name="formal"):
    """Refuse (no stop code; nothing written) when test_inputs_problems finds anything, naming every missing item."""
    problems = test_inputs_problems(fz, repo_root, tip, freeze, batch1, mode_name)
    if problems:
        raise _refuse("%s lacks what the TEST evaluation reads after the TEST marker (implementation-ruling patch "
                      "part B item 1): %s" % (SELECTION_REL, "; ".join(problems)))


def check_test_inputs(fz, repo_root, batch1=None, mode_name="formal"):
    """require_test_inputs on the pushed selection freeze record at the remote branch's latest commit (fetched now),
    with the batch-1 facts (test_data after reading the data directory; pipeline.test_evaluate; the smoke's synthetic
    TEST stage with `mode_name` "smoke"). Returns the record."""
    root = Path(repo_root)
    tip = check_checkout(fz, root)
    sel, _ = _pushed(fz, root, SELECTION_REL, "selection_freeze", tip, mode_name)
    require_test_inputs(fz, root, tip, sel, batch1, mode_name)
    return sel


# ------------------------------------------------------------------------------------------------- ST10 record

def refuse_if_st10_record(fz, repo_root):
    """TEST is generated once: refused when an ST10 record exists (working tree or the remote branch's latest commit),
    the full record of a completed generation or the record of the D1 TEST stop (st10_stop_record; E2-I7 (a): the TEST
    source rows were read once)."""
    where = _where(repo_root, ST10_RECORD_REL, check_checkout(fz, repo_root))
    if where:
        raise ImplementationFail("%s exists (%s): TEST is generated once" % (ST10_RECORD_REL, ", ".join(where)))


def st10_record(fz, authorization, report, test_files, exclusions, d1_test, v1b_regeneration, test_load, repo_root):
    """The ST10 record (ARM_SPACE.json reported_values[7]): the TEST file sha256 ({name: bytes as written}), the v1b
    TEST regeneration (the two sha256 equal to the v1b records, the v1b positions found), the raw counts of the TEST
    part (only checks[c]["value"] of leakage.run_test_part), the exclusions (D1: per-domain excluded counts; D2: the
    reasons' counts), d1_test (per domain rows, kept, excluded, excluded positions and reasons; E2-I7), test_load (the
    TEST memory pre-check values of V1-I35, test_data.test_load_values; V1B-I19), the code commit, the authorization.
    Only counts and positions; no TEST text."""
    from . import record as R
    if sorted(report["checks"]) != sorted(LK.TEST_CHECKS):
        raise ImplementationFail("TEST part checks %s, expected %s" % (sorted(report["checks"]), sorted(LK.TEST_CHECKS)))
    counts = {c: report["checks"][c]["value"] for c in LK.TEST_CHECKS}
    if not _counts_ok(counts):
        raise ImplementationFail("TEST part counts are not non-negative integers: %r" % (counts,))
    if sorted(test_files) != sorted(TEST_FILES):
        raise ImplementationFail("TEST files %s, expected %s" % (sorted(test_files), sorted(TEST_FILES)))
    bad = R.test_load_problems(test_load)
    if bad:
        raise ImplementationFail("TEST memory pre-check values: %s" % "; ".join(bad))
    return {"kind": "st10", "mode": "formal", "label": None, "frozen_commit": authorization.frozen_commit,
            "authorization": auth_fields(authorization), "files": {n: FZ.sha256_hex(test_files[n]) for n in TEST_FILES},
            "v1b_regeneration": v1b_regeneration, "exclusions": exclusions, "d1_test": d1_test,
            "code_commit": code_commit(repo_root), "counts": counts, "test_load": test_load}


def write_st10_record(fz, authorization, report, test_files, exclusions, d1_test, v1b_regeneration, test_load,
                      repo_root):
    rec = st10_record(fz, authorization, report, test_files, exclusions, d1_test, v1b_regeneration, test_load,
                      repo_root)
    path = Path(repo_root) / ST10_RECORD_REL
    if path.exists():
        raise ImplementationFail("%s exists; TEST is generated once" % ST10_RECORD_REL)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rec, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return path, rec


D1_TEST_DOMAIN_KEYS = ("rows", "kept", "excluded", "excluded_positions", "excluded_reasons")
D1_TEST_REASONS = ("L8", "L6")


def is_d1_test_stop(e):
    """The ST10 of the D1 TEST exclusion (damage_e2.d1_test_core: a domain with fewer than the minimum kept windows; its
    per-domain values in e.info). The other ST10 of step 10 carry no such values."""
    info = getattr(e, "info", None)
    return getattr(e, "stop", None) == "ST10" and isinstance(info, dict) and isinstance(info.get("domains"), dict)


def st10_stop_record(contract, e):
    """E2-I7 reading (a) (implementation-ruling patch part A item 3): the content of results/st10_record.json after
    the ST10 of the D1 TEST exclusion -- only {"stop": {"code": "ST10", "reason"}, "d1_test": {"domains": {domain:
    {rows, kept, excluded, excluded_positions, excluded_reasons}}}}; no TEST file, no hash, no TEST text. The values
    are copied from e.info after checking they are counts, positions within the D1 TEST positions and the reasons L8 /
    L6 (an ImplementationFail otherwise); the reason is composed from them (the generator's ST10 message)."""
    if not is_d1_test_stop(e):
        raise ImplementationFail("not the ST10 of the D1 TEST exclusion: %s" % (getattr(e, "stop", None),))
    doms = list(contract.v1b.evaluation.d1_domains)
    first, last = contract.damage.d1_test_positions
    minimum = contract.damage.d1_test_min
    src = e.info["domains"]
    if sorted(src) != sorted(doms):
        raise ImplementationFail("D1 TEST stop: domains %s, the protocol takes %s" % (sorted(src), sorted(doms)))
    out = {}
    for d in doms:
        v = src[d]
        ok = isinstance(v, dict) and sorted(v) == sorted(D1_TEST_DOMAIN_KEYS)
        if ok:
            rows, kept, excl, pos, why = (v[k] for k in D1_TEST_DOMAIN_KEYS)
            ok = (all(type(n) is int and n >= 0 for n in (rows, kept, excl)) and rows == last - first + 1
                  and kept + excl == rows and isinstance(pos, list) and len(pos) == excl
                  and all(type(p) is int and first <= p <= last for p in pos) and pos == sorted(set(pos))
                  and isinstance(why, dict) and sorted(why) == sorted(str(p) for p in pos)
                  and all(why[str(p)] in D1_TEST_REASONS for p in pos))
        if not ok:
            raise ImplementationFail("D1 TEST stop: the values of domain %s are not rows, kept, excluded and the "
                                     "excluded positions %d-%d with a reason L8 / L6" % (d, first, last))
        out[d] = {"rows": rows, "kept": kept, "excluded": excl, "excluded_positions": list(pos),
                  "excluded_reasons": {str(p): why[str(p)] for p in pos}}
    short = {d: v["kept"] for d, v in out.items() if v["kept"] < minimum}
    if not short:
        raise ImplementationFail("D1 TEST stop: no domain has fewer than %d kept windows" % minimum)
    return {"stop": {"code": "ST10", "reason": "D1 TEST: kept windows %s, fewer than %d in a domain (protocol 4.2)" % (
                short, minimum)},
            "d1_test": {"domains": out}}


def write_st10_stop_record(contract, e, repo_root):
    """Write st10_stop_record() to results/st10_record.json (refused when the file exists: TEST is generated once).
    The caller (test_data.record_stop) commits and pushes it."""
    rec = st10_stop_record(contract, e)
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
    STP.st10(fz, contract, rec["counts"], a_counts, LK.rules(fz)["limits"])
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


# E2 9 (TEST 评测的内容与 DEV 的完整评测相同; N 另做 TRAIN 闭卷; RAG 只做 TEST-QA): the parts of each model (E2-I8).
N_PARTS = ("qa", "cb", "d1", "d2")
RAG_PARTS = ("qa",)
CHECKPOINT_PARTS = ("qa", "d1", "d2")
RAG_NAME = "RAG"


def model_name(run, step):
    """The name of a checkpoint in the TEST marker: '<run>@<step>' (E2-I3)."""
    return "%s@%d" % (run, step)


def _run_checkpoint(fz, root, tip, run, step, mode_name="formal"):
    """state_sha256 of the checkpoint of `step` in the pushed run record results/runs/<run>.json (its "checkpoints":
    the save_checkpoint infos)."""
    rel = "%s/runs/%s.json" % (RESULTS, run)
    rec, _ = _pushed(fz, root, rel, "run", tip, mode_name)
    hits = [c for c in rec.get("checkpoints") or [] if isinstance(c, dict) and c.get("step") == step]
    if len(hits) != 1 or not FZ.HEX64.fullmatch(str(hits[0].get("state_sha256", ""))):
        raise _refuse("%s has no single checkpoint of step %r with a state_sha256" % (rel, step))
    return hits[0]["state_sha256"]


def test_models(fz, contract, root, tip, selection, base_model_sha256, mode_name="formal"):
    """Every model TEST evaluates with its state_sha256 and parts (E2 9; E2-I3, E2-I8), derived from the pushed
    records: N (the loaded base model's hash, which must equal the state_sha256 of the pushed results/n_dev_record.json:
    IB-47), RAG (N's weights with the RAG prompt; part qa), and every checkpoint of the selection freeze record's TEST
    list (qa, d1, d2), its hash equal to its pushed run record's; a list entry's aliases (the F-cons end that is the
    F-seq end, E2-I3) are kept. Two names with one state_sha256 (other than RAG and N) are refused: a checkpoint is
    evaluated once. `mode_name` "smoke": the records of the smoke repository (its synthetic TEST stage)."""
    if not FZ.HEX64.fullmatch(str(base_model_sha256)):
        raise _refuse("base model hash %r" % (base_model_sha256,))
    n_rec, _ = _pushed(fz, root, N_DEV_REL, "n_dev", tip, mode_name)
    if n_rec.get("state_sha256") != base_model_sha256:
        raise _refuse("the loaded base model's state_sha256 %s is not N's %r in the pushed %s (IB-47)" % (
            base_model_sha256, n_rec.get("state_sha256"), N_DEV_REL))
    models = {"N": {"state_sha256": base_model_sha256, "parts": list(N_PARTS)},
              RAG_NAME: {"state_sha256": base_model_sha256, "parts": list(RAG_PARTS), "rag": True}}
    for x in selection["test_checkpoints"]:
        if not isinstance(x.get("run"), str) or type(x.get("step")) is not int:
            raise _refuse("a test checkpoint of the selection freeze record has no run or step: %r" % (x,))
        sha = _run_checkpoint(fz, root, tip, x["run"], x["step"], mode_name)
        if sha != x["state_sha256"]:
            raise _refuse("%s@%d: the freeze record's hash differs from the run record's" % (x["run"], x["step"]))
        name = model_name(x["run"], x["step"])
        if name in models:
            raise _refuse("%s is twice in the TEST models" % name)
        models[name] = {"state_sha256": x["state_sha256"], "parts": list(CHECKPOINT_PARTS),
                        "aliases": list(x.get("aliases") or [])}
    hashes = [m["state_sha256"] for n, m in models.items() if n != RAG_NAME]
    if len(set(hashes)) != len(hashes):
        raise _refuse("two TEST models have the same state_sha256 (a checkpoint is evaluated once)")
    return models


def begin_test_evaluation(fz, contract, authorization, data, base_model_sha256, repo_root, retries=4, sleep=None,
                          batch1=None):
    """Start the single TEST evaluation: no marker or result; the authorization; the content the evaluation reads
    after the marker (require_test_inputs on the selection freeze record the authorization is bound to, with the
    batch-1 facts `batch1` when given; implementation-ruling patch part B item 1); the pushed approval of
    test_evaluation; the ST10 gate for the TEST rows in `data`; the models of test_models() from the pushed records;
    the commit and push preconditions; then the marker is written, committed alone and pushed. Returns the
    TestSession."""
    root = Path(repo_root)
    refuse_if_marker(fz, root)
    recs = verify(authorization, fz, root)
    require_test_inputs(fz, root, check_checkout(fz, root), recs["selection_freeze"][0], batch1)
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
    head = commit_paths(fz, root, [MARKER_REL], "metrix: E2B TEST evaluation marker (protocol 12 TEST step 11: TEST "
                        "is evaluated once)", "the TEST marker", retries, sleep)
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
    head = commit_paths(fz, root, [RESULT_REL] + list(details), "metrix: E2B TEST evaluation result (protocol 12 TEST "
                        "step 11)", "the TEST result", retries, sleep)
    del _LIVE[session.session_id]
    return head
