"""Implementation Task Order V1.0 section 6, test 11: an approval that is not committed and pushed is refused; a
conditional approval whose condition does not hold is refused (protocol v1 section 16, ST16; approvals.py,
interpretations V1-I1, V1-I2). Also: the layout checks of approvals/TEMPLATE.md, the choice among several approvals of
one event, and the parse of the approval already in the repository.

Each test works in a throw-away git repository with a bare repository as its remote (tmp_path); the real repository
and its remote are not touched."""
import json
import subprocess

import pytest

from metrix_e1v1b import approvals as A
from metrix_e1v1b.errors import ApprovalRefused

from conftest import V1

GIT_ID = ["-c", "user.name=metrix-test", "-c", "user.email=metrix-test@invalid", "-c", "commit.gpgsign=false"]
BRANCH = "metrix-e1-v1-protocol-v1"


def git(repo, *args):
    r = subprocess.run(["git", "-C", str(repo), *GIT_ID, *args], capture_output=True, text=True, check=True)
    return r.stdout.strip()


@pytest.fixture
def repo(tmp_path):
    remote = tmp_path / "remote.git"
    work = tmp_path / "work"
    subprocess.run(["git", "init", "-q", "--bare", str(remote)], check=True)
    work.mkdir()
    git(work, "init", "-q", "-b", BRANCH)
    git(work, "remote", "add", "origin", str(remote))
    (work / A.APPROVALS_REL).mkdir(parents=True)
    (work / A.APPROVALS_REL / "TEMPLATE.md").write_text("# template, not an approval\n", encoding="utf-8")
    git(work, "add", ".")
    git(work, "commit", "-q", "-m", "start")
    git(work, "push", "-q", "origin", BRANCH)
    return work


def approval_text(seq, event, utc="2026-12-01 01:02:03", jst="2026-12-01 10:02:03", conditions=None,
                  original="Owner: 批准。", cond_row=None):
    """An approval file. The row 条件 (Review Gate 2026-11-29 item 5) is 无 without conditions, else a description;
    cond_row overrides it (False: no row)."""
    if cond_row is None:
        cond_row = A.NO_CONDITION if conditions is None else "选择冻结记录已推送(见下)"
    lines = ["# %s_%s" % (seq, event), "", "| 项 | 值 |", "|---|---|", "| 序号 | %s |" % seq,
             "| 事件 | %s(测试) |" % event, "| 收到时间(UTC) | %s UTC |" % utc, "| 收到时间(JST) | %s JST |" % jst]
    if cond_row is not False:
        lines.append("| 条件 | %s |" % cond_row)
    lines.append("")
    if conditions is not None:
        lines += ["```" + A.CONDITIONS_INFO, json.dumps(conditions), "```", ""]
    lines += [A.SEPARATOR, "", original, "", A.SEPARATOR, ""]
    return "\n".join(lines)


def write(repo, rel, text):
    p = repo / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return rel


def commit(repo, *rels, push=True):
    git(repo, "add", *rels)
    git(repo, "commit", "-q", "-m", "add %s" % " ".join(rels))
    if push:
        git(repo, "push", "-q", "origin", BRANCH)


def rel_of(seq, event):
    return "%s/%s_%s.md" % (A.APPROVALS_REL, seq, event)


EV = A.EVENT_TEST_GENERATION


# ------------------------------------------------------------------------------------- not recorded -> refused

def test_no_approval_is_refused(repo):
    with pytest.raises(ApprovalRefused, match="^BLOCKED: approval refused \\(protocol 16; the action is not executed\\): "
                                              "no pushed approval of test_generation"):
        A.require(repo, EV, BRANCH)


def test_working_tree_only_is_refused(repo):
    write(repo, rel_of("02", EV), approval_text("02", EV))
    with pytest.raises(ApprovalRefused, match=r"no pushed approval of test_generation .*\(not pushed: 02_test_generation.md\)"):
        A.require(repo, EV, BRANCH)


def test_committed_not_pushed_is_refused(repo):
    commit(repo, write(repo, rel_of("02", EV), approval_text("02", EV)), push=False)
    with pytest.raises(ApprovalRefused, match="no pushed approval of test_generation"):
        A.require(repo, EV, BRANCH)


def test_committed_and_pushed_is_accepted(repo):
    rel = write(repo, rel_of("02", EV), approval_text("02", EV))
    commit(repo, rel)
    a = A.require(repo, EV, BRANCH)
    assert (a.seq, a.event, a.rel, a.conditions) == (2, EV, rel, ())
    assert a.remote_commit == git(repo, "rev-parse", "HEAD") and a.blob == git(repo, "rev-parse", "HEAD:%s" % rel)
    assert a.original == "\nOwner: 批准。\n"
    with pytest.raises(ApprovalRefused, match="no pushed approval of gpu_rental"):
        A.require(repo, A.EVENT_GPU_RENTAL, BRANCH)


def test_pushed_but_changed_locally_is_refused(repo):
    rel = write(repo, rel_of("02", EV), approval_text("02", EV))
    commit(repo, rel)
    write(repo, rel, approval_text("02", EV, original="Owner: 改过的原文。"))
    with pytest.raises(ApprovalRefused, match="working-tree .* differs from the pushed one"):
        A.require(repo, EV, BRANCH)
    git(repo, "commit", "-q", "-am", "changed, not pushed")
    with pytest.raises(ApprovalRefused, match="in HEAD differs from the pushed one"):
        A.require(repo, EV, BRANCH)


# ------------------------------------------------------------------------------------------- layout -> refused

@pytest.mark.parametrize("bad, message", [
    (dict(jst="2026-12-01 10:02:04"), "is not UTC .* \\+ 9 h"),
    (dict(utc="2026-12-01T01:02:03"), "is not 'YYYY-MM-DD HH:MM:SS UTC'"),
    (dict(original="   "), "the original text is empty"),
])
def test_malformed_is_refused(repo, bad, message):
    commit(repo, write(repo, rel_of("02", EV), approval_text("02", EV, **bad)))
    with pytest.raises(ApprovalRefused, match=message):
        A.require(repo, EV, BRANCH)


@pytest.mark.parametrize("kw, message", [
    (dict(cond_row=False), "expected one row 条件, found 0"),
    (dict(cond_row="见原文"), "the row 条件 is '见原文' but the file has no conditions block"),
    (dict(cond_row="无", conditions=[{"kind": "file_pushed", "path": "metrix/e1-v1b/results/x.json"}]),
     "the row 条件 is '无' but the file has a conditions block"),
])
def test_condition_row_is_required_and_agrees_with_the_block(repo, kw, message):
    """Review Gate ruling 2026-11-29 item 5: the row 条件 is required (无 for an unconditional approval); V1-I7: 无 if
    and only if there is no conditions block."""
    commit(repo, write(repo, rel_of("02", EV), approval_text("02", EV, **kw)))
    with pytest.raises(ApprovalRefused, match=message):
        A.require(repo, EV, BRANCH)


def test_heading_and_rows_must_match_the_file_name(repo):
    commit(repo, write(repo, rel_of("02", EV), approval_text("03", EV)))
    with pytest.raises(ApprovalRefused, match="first line '# 03_test_generation' is not '# 02_test_generation'"):
        A.require(repo, EV, BRANCH)


def test_separators_required(repo):
    commit(repo, write(repo, rel_of("02", EV), approval_text("02", EV).replace(A.SEPARATOR, "----")))
    with pytest.raises(ApprovalRefused, match="between two '=====' lines"):
        A.require(repo, EV, BRANCH)


# ---------------------------------------------------------------------------- conditional approvals (V1-I2)

REC = "metrix/e1-v1b/results/selection_freeze_record.json"


def test_condition_file_not_pushed_is_refused(repo):
    commit(repo, write(repo, rel_of("02", EV), approval_text("02", EV, conditions=[{"kind": "file_pushed", "path": REC}])))
    with pytest.raises(ApprovalRefused, match="selection_freeze_record.json is not in the latest commit .* \\(not pushed\\)"):
        A.require(repo, EV, BRANCH)
    write(repo, REC, json.dumps({"status": "FROZEN"}))
    commit(repo, REC, push=False)
    with pytest.raises(ApprovalRefused, match="not pushed"):
        A.require(repo, EV, BRANCH)
    git(repo, "push", "-q", "origin", BRANCH)
    a = A.require(repo, EV, BRANCH)
    assert a.conditions == ({"kind": "file_pushed", "path": REC},)


def test_json_condition_false_is_refused_true_is_accepted(repo):
    cond = [{"kind": "json_equals", "path": REC, "field": "freeze.status", "value": "FROZEN"}]
    commit(repo, write(repo, rel_of("02", EV), approval_text("02", EV, conditions=cond)))
    commit(repo, write(repo, REC, json.dumps({"freeze": {"status": "DRAFT"}})))
    with pytest.raises(ApprovalRefused, match='condition .*json_equals.* does not hold \\(field freeze.status = "DRAFT"\\)'):
        A.require(repo, EV, BRANCH)
    commit(repo, write(repo, REC, json.dumps({"freeze": {"other": 1}})))
    with pytest.raises(ApprovalRefused, match="does not hold \\(field freeze.status not readable"):
        A.require(repo, EV, BRANCH)
    commit(repo, write(repo, REC, json.dumps({"freeze": {"status": "FROZEN"}})))
    assert A.require(repo, EV, BRANCH).seq == 2


@pytest.mark.parametrize("cond, message", [
    ([{"kind": "owner_says_ok"}], "is not one of the kinds"),
    ([{"kind": "file_pushed", "path": REC, "extra": 1}], "must have exactly the keys"),
    ([{"kind": "file_pushed", "path": "metrix/e1-pilot/x.json"}], "does not lie under metrix/e1-v1b/"),
    ([{"kind": "file_pushed", "path": "metrix/e1-v1b/../e1-pilot/x.json"}], "does not lie under metrix/e1-v1b/"),
    ([], "must be a non-empty JSON list"),
])
def test_undecidable_condition_is_refused(repo, cond, message):
    commit(repo, write(repo, rel_of("02", EV), approval_text("02", EV, conditions=cond)))
    with pytest.raises(ApprovalRefused, match=message):
        A.require(repo, EV, BRANCH)


def test_conditions_block_inside_the_original_is_refused(repo):
    original = "```%s\n[]\n```" % A.CONDITIONS_INFO
    commit(repo, write(repo, rel_of("02", EV), approval_text("02", EV, original=original)))
    with pytest.raises(ApprovalRefused, match="a conditions block must stand before the original text"):
        A.require(repo, EV, BRANCH)


# ----------------------------------------------------------------------------------- several approvals, one event

def test_highest_sequence_number_is_used(repo):
    commit(repo, write(repo, rel_of("02", EV), approval_text("02", EV)),
           write(repo, rel_of("05", EV), approval_text("05", EV)))
    assert A.require(repo, EV, BRANCH).seq == 5


def test_one_invalid_approval_of_the_event_refuses(repo):
    commit(repo, write(repo, rel_of("02", EV), approval_text("02", EV)),
           write(repo, rel_of("05", EV), approval_text("05", EV, jst="2026-12-01 10:02:00")))
    with pytest.raises(ApprovalRefused, match="approval of test_generation refused: .*05_test_generation.md"):
        A.require(repo, EV, BRANCH)


def test_duplicate_sequence_number_is_refused(repo):
    commit(repo, write(repo, rel_of("02", EV), approval_text("02", EV)),
           write(repo, rel_of("02", A.EVENT_GPU_RENTAL), approval_text("02", A.EVENT_GPU_RENTAL)))
    with pytest.raises(ApprovalRefused, match="the same 序号"):
        A.require(repo, EV, BRANCH)


# --------------------------------------------------------------------------------------- the repository's files

def test_repository_approval_and_template():
    """approvals/01_implementation_task_order.md (the evidence commit of this stage) has the layout; TEMPLATE.md is
    not an approval file."""
    rel = A.APPROVALS_REL + "/01_implementation_task_order.md"
    a = A.parse(rel, (V1.parents[1] / rel).read_bytes())
    assert (a.seq, a.event, a.utc, a.jst, a.conditions) == (1, "implementation_task_order", "2026-12-05 04:10:31 UTC",
                                                           "2026-12-05 13:10:31 JST", ())
    assert "Implementation Task Order V1.0" in a.original
    assert "| 条件 | 无 |" in (V1.parents[1] / rel).read_text(encoding="utf-8")
    assert A.FILE_RE.fullmatch("TEMPLATE.md") is None
    with pytest.raises(ApprovalRefused, match="is not a file approvals/"):
        A.parse(A.APPROVALS_REL + "/TEMPLATE.md", b"")
