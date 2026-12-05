"""Owner approvals of METRIX E1-V1B (protocol v1 section 16 "批准入库", unchanged in v1b; section 13 ST16; v1b section
10 step T and ST9 / ST20: the event gpu_trial_redo, one approval per redo; v1b section 14 (b): the Owner's decision
not to approve TEST, event test_declined). Copied from metrix/e1-v1/src/metrix_e1v1/approvals.py (commit a8de7a43;
SUBMISSION_NOTE.md); added: the two events and require_count.

Protocol 16: every Owner approval (PROTOCOL_FROZEN, GPU rental and H, TEST generation, TEST evaluation, any change of
H or of the plan) is written by the Executor, with the original text, the times (JST and UTC) and the conditions, to
approvals/<序号>_<事件>.md, committed and pushed; only then is the approved action executed (ST16). A conditional
approval is committed before the action and states how its conditions are judged. (The freeze approval is recorded in
tasks/E1V1_FREEZE_OWNER_MESSAGE.md; Review Gate ruling F-12 of 2026-11-28: section 16 applies from the freeze on.)

require() is called before an approved action. It accepts an approval only when (interpretation V1-I1):
  - the file is in the latest commit of the remote E1-V1B branch (fetched now), and the same blob is in HEAD and in
    the working tree ("入库" = committed and pushed, and the checkout runs with exactly that file);
  - the file has the layout of approvals/TEMPLATE.md: heading "# <序号>_<事件>" equal to the file name, the rows
    序号, 事件, 收到时间(UTC), 收到时间(JST) (JST = UTC + 9 h) and 条件 (Review Gate ruling 2026-11-29 item 5: required;
    "无" for an unconditional approval, and "无" if and only if the file has no conditions block, V1-I7), the
    original text between two "=====" lines;
  - every condition of its conditions block holds (V1-I2): the block is a fenced code block of info string
    "approval-conditions" before the first "=====" line holding a JSON list; each condition is one of CONDITION_KINDS,
    judged by code on the files of the latest commit of the remote branch (each such file must also be the same blob
    in HEAD and in the working tree). A file without that block is an unconditional approval (its row 条件 is 无).
Otherwise the action is refused before it runs: ApprovalRefused (status BLOCKED, no stop code; ST16, the action
executed without its approval, is IMPLEMENTATION_FAIL and is what the refusal prevents). When several pushed approvals name the event, all must be valid and the one with the
highest 序号 is used.

Command: python -m metrix_e1v1b.approvals check [--event EVENT]   (RESULT: PASS / RESULT: FAIL)
"""
import argparse
import dataclasses
import datetime as dt
import hashlib
import json
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from . import frozen as FZ
from ._cli import run_guarded
from .errors import ApprovalRefused

APPROVALS_REL = FZ.V1B_REL + "/approvals"
FILE_RE = re.compile(r"(\d{2,})_([a-z0-9_]+)\.md")
CONDITIONS_INFO = "approval-conditions"
SEPARATOR = "====="
JST_OFFSET = dt.timedelta(hours=9)
NO_CONDITION = "无"          # the value of the row 条件 of an unconditional approval (Review Gate 2026-11-29, item 5)

# Events of protocol section 16 that gate an action (the file name's <事件>).
EVENT_GPU_RENTAL = "gpu_rental"             # 租卡与 H
EVENT_TEST_GENERATION = "test_generation"   # TEST 生成
EVENT_TEST_EVALUATION = "test_evaluation"   # TEST 评测
EVENT_PLAN_CHANGE = "plan_change"           # H 或方案的任何改动
EVENT_GPU_TRIAL_REDO = "gpu_trial_redo"     # v1b 10 T: GPU 试跑在换机器后的重做(每次批准对应一次重做)
EVENT_TEST_DECLINED = "test_declined"       # v1b 14 (b): Owner 不批准 TEST 生成或评测的决定(入库;V1B-I7)

# The closed set of condition kinds (V1-I2). Paths are repository-relative and lie under metrix/e1-v1b/.
#   {"kind": "file_pushed", "path": P}
#       P is in the latest commit of the remote branch (and the same blob in HEAD and the working tree).
#   {"kind": "json_equals", "path": P, "field": F, "value": V}
#       as file_pushed, and the JSON field F of P (a dotted reference as in PROTOCOL_FROZEN, frozen.resolve) equals V.
CONDITION_KINDS = {"file_pushed": ("path",), "json_equals": ("path", "field", "value")}


@dataclass(frozen=True)
class Approval:
    seq: int
    event: str
    rel: str                # repository path of the approval file
    utc: str                # "YYYY-MM-DD HH:MM:SS UTC" as written
    jst: str                # "YYYY-MM-DD HH:MM:SS JST" as written
    conditions: tuple       # the parsed conditions (dicts), empty for an unconditional approval
    original: str           # the original text between the "=====" lines
    sha256: str             # SHA-256 of the file bytes
    blob: str = None        # git blob id in the remote branch's latest commit (set by require)
    remote_commit: str = None


def _row(lines, names, what):
    vals = [m.group(1) for m in (re.fullmatch(r"\| (?:%s) \| (.+?) \|" % names, ln) for ln in lines) if m]
    if len(vals) != 1:
        raise ApprovalRefused("%s: expected one row %s, found %d" % (what, names, len(vals)))
    return vals[0]


def _time(value, zone, what):
    m = re.fullmatch(r"(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) %s" % zone, value)
    if m is None:
        raise ApprovalRefused("%s: time %r is not 'YYYY-MM-DD HH:MM:SS %s'" % (what, value, zone))
    return dt.datetime.strptime(m.group(1), "%Y-%m-%d %H:%M:%S")


def _check_condition(c, what):
    if not isinstance(c, dict) or c.get("kind") not in CONDITION_KINDS:
        raise ApprovalRefused("%s: condition %r is not one of the kinds %s" % (what, c, sorted(CONDITION_KINDS)))
    want = set(CONDITION_KINDS[c["kind"]]) | {"kind"}
    if set(c) != want:
        raise ApprovalRefused("%s: condition %r must have exactly the keys %s" % (what, c, sorted(want)))
    p = c["path"]
    if not isinstance(p, str) or not p.startswith(FZ.V1B_REL + "/") or ".." in Path(p).parts:
        raise ApprovalRefused("%s: condition path %r does not lie under %s/" % (what, p, FZ.V1B_REL))
    if c["kind"] == "json_equals" and not isinstance(c["field"], str):
        raise ApprovalRefused("%s: condition field %r is not a string" % (what, c["field"]))
    return c


def parse(rel, data):
    """Parse the bytes of an approval file at repository path `rel` (layout of approvals/TEMPLATE.md). Raises
    ApprovalRefused when the file does not have that layout."""
    name = Path(rel).name
    m = FILE_RE.fullmatch(name)
    if m is None or Path(rel).parent.as_posix() != APPROVALS_REL:
        raise ApprovalRefused("%s is not a file approvals/<序号>_<事件>.md" % rel)
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise ApprovalRefused("%s is not UTF-8" % rel) from None
    lines = text.split("\n")
    if lines[0] != "# %s" % name[:-3]:
        raise ApprovalRefused("%s: first line %r is not '# %s'" % (rel, lines[0], name[:-3]))
    seps = [i for i, ln in enumerate(lines) if ln == SEPARATOR]
    if len(seps) < 2:
        raise ApprovalRefused("%s: the original text must stand between two '%s' lines" % (rel, SEPARATOR))
    head = lines[:seps[0]]
    original = "\n".join(lines[seps[0] + 1:seps[-1]])
    if not original.strip():
        raise ApprovalRefused("%s: the original text is empty" % rel)
    seq = _row(head, "序号", rel)
    if seq != m.group(1):
        raise ApprovalRefused("%s: 序号 %r differs from the file name" % (rel, seq))
    event = re.match(r"[a-z0-9_]+", _row(head, "事件", rel))
    if event is None or event.group(0) != m.group(2):
        raise ApprovalRefused("%s: 事件 does not start with %r" % (rel, m.group(2)))
    utc_s, jst_s = _row(head, r"收到时间[(（]UTC[)）]", rel), _row(head, r"收到时间[(（]JST[)）]", rel)
    if _time(jst_s, "JST", rel) - _time(utc_s, "UTC", rel) != JST_OFFSET:
        raise ApprovalRefused("%s: JST %s is not UTC %s + 9 h" % (rel, jst_s, utc_s))
    fences = [i for i, ln in enumerate(lines) if ln.strip() == "```" + CONDITIONS_INFO]
    if any(i >= seps[0] for i in fences):
        raise ApprovalRefused("%s: a conditions block must stand before the original text" % rel)
    conditions = ()
    if len(fences) > 1:
        raise ApprovalRefused("%s: more than one conditions block" % rel)
    if fences:
        end = next((i for i in range(fences[0] + 1, len(head)) if head[i] == "```"), None)
        if end is None:
            raise ApprovalRefused("%s: the conditions block is not closed" % rel)
        try:
            raw = json.loads("\n".join(head[fences[0] + 1:end]))
        except ValueError as e:
            raise ApprovalRefused("%s: the conditions block is not JSON: %s" % (rel, e)) from None
        if not isinstance(raw, list) or not raw:
            raise ApprovalRefused("%s: the conditions block must be a non-empty JSON list" % rel)
        conditions = tuple(_check_condition(c, rel) for c in raw)
    # Review Gate ruling on stage A (2026-11-29) item 5: the row 条件 is required; an unconditional approval writes
    # 条件: 无. The row and the conditions block must agree (interpretation V1-I7): 无 if and only if there is no block.
    cond_row = _row(head, "条件", rel)
    if (cond_row == NO_CONDITION) != (not conditions):
        raise ApprovalRefused("%s: the row 条件 is %r but the file has %s conditions block (无 if and only if there is "
                              "no block)" % (rel, cond_row, "a" if conditions else "no"))
    return Approval(seq=int(seq), event=m.group(2), rel=rel, utc=utc_s, jst=jst_s, conditions=conditions,
                    original=original, sha256=hashlib.sha256(data).hexdigest())


# ------------------------------------------------------------------------------------------------------------- git

def _git(root, *args):
    r = subprocess.run(["git", "-C", str(root), *args], capture_output=True, check=False)
    if r.returncode != 0:
        raise ApprovalRefused("git %s failed: %s" % (" ".join(args), r.stderr.decode("utf-8", "replace").strip()))
    return r.stdout


def fetch_remote_head(root, branch, remote="origin"):
    """Fetch the remote branch and return its latest commit (the state that counts as pushed)."""
    _git(root, "fetch", "--quiet", remote, "refs/heads/%s" % branch)
    return _git(root, "rev-parse", "FETCH_HEAD").decode().strip()


def _blob_id(root, commit, rel):
    r = subprocess.run(["git", "-C", str(root), "rev-parse", "--verify", "--quiet", "%s:%s" % (commit, rel)],
                       capture_output=True, check=False)
    return r.stdout.decode().strip() if r.returncode == 0 else None


def pushed_bytes(root, remote_commit, rel):
    """Bytes of `rel` as pushed: the blob in the remote branch's latest commit, which must also be the blob of HEAD and
    the bytes of the working tree. Raises ApprovalRefused otherwise."""
    blob = _blob_id(root, remote_commit, rel)
    if blob is None:
        raise ApprovalRefused("%s is not in the latest commit %s of the remote branch (not pushed)" % (rel, remote_commit))
    if _blob_id(root, "HEAD", rel) != blob:
        raise ApprovalRefused("%s in HEAD differs from the pushed one (or is missing)" % rel)
    try:
        wt = (Path(root) / rel).read_bytes()
    except OSError:
        raise ApprovalRefused("%s is missing from the working tree" % rel) from None
    data = _git(root, "cat-file", "blob", blob)
    if wt != data:
        raise ApprovalRefused("working-tree %s differs from the pushed one" % rel)
    return data, blob


def _condition_holds(root, remote_commit, c):
    data, _ = pushed_bytes(root, remote_commit, c["path"])
    if c["kind"] == "file_pushed":
        return True, "pushed"
    try:
        got = FZ.resolve(json.loads(data), c["field"])
    except (ValueError, KeyError, IndexError, TypeError) as e:
        return False, "field %s not readable: %r" % (c["field"], e)
    return got == c["value"], "field %s = %s" % (c["field"], json.dumps(got, ensure_ascii=False))


def pushed_approvals(root, remote_commit):
    """Every approval file in the latest commit of the remote branch, parsed ({rel: Approval or the refusal})."""
    names = _git(root, "ls-tree", "--name-only", remote_commit, APPROVALS_REL + "/").decode().split("\n")
    out = {}
    for rel in (n for n in names if n and FILE_RE.fullmatch(Path(n).name)):
        try:
            data, blob = pushed_bytes(root, remote_commit, rel)
            out[rel] = dataclasses.replace(parse(rel, data), blob=blob, remote_commit=remote_commit)
        except ApprovalRefused as e:
            out[rel] = e
    return out


def require(root, event, branch, remote="origin", at_commit=None):
    """The pushed, valid approval of `event` whose conditions hold, or ApprovalRefused (protocol 16; prevents ST16).
    The remote branch is fetched now, unless `at_commit` is given: then that commit is taken as the pushed state
    without fetching. Only the TEST session uses at_commit, with its marker commit, which begin_test_evaluation
    checked to be the remote branch's latest commit after pushing it (Review Gate ruling on stage B, 2026-11-29,
    item 3, IB-24: between the TEST marker and the result nothing fetches; nobody pushes to the branch then)."""
    remote_commit = at_commit if at_commit is not None else fetch_remote_head(root, branch, remote)
    found = pushed_approvals(root, remote_commit)
    seqs = [a.seq for a in found.values() if isinstance(a, Approval)]
    if len(seqs) != len(set(seqs)):
        raise ApprovalRefused("two pushed approval files have the same 序号")
    mine = {rel: a for rel, a in found.items() if FILE_RE.fullmatch(Path(rel).name).group(2) == event}
    bad = {rel: a for rel, a in mine.items() if not isinstance(a, Approval)}
    if bad:
        raise ApprovalRefused("approval of %s refused: %s" % (event, "; ".join("%s: %s" % kv for kv in bad.items())))
    if not mine:
        local = sorted(p.name for p in (Path(root) / APPROVALS_REL).glob("*_%s.md" % event))
        raise ApprovalRefused("no pushed approval of %s in %s at %s%s" % (
            event, APPROVALS_REL, remote_commit, " (not pushed: %s)" % ", ".join(local) if local else ""))
    a = max(mine.values(), key=lambda x: x.seq)
    for c in a.conditions:
        ok, detail = _condition_holds(root, remote_commit, c)
        if not ok:
            raise ApprovalRefused("%s: condition %s does not hold (%s)" % (a.rel, json.dumps(c, ensure_ascii=False), detail))
    return a


def require_count(root, event, branch, n, remote="origin"):
    """v1b 10 step T (one approval per redo): at least `n` pushed, valid approvals of `event` whose conditions hold
    (each checked as require() checks the one it uses). Returns them in 序号 order, or ApprovalRefused."""
    remote_commit = fetch_remote_head(root, branch, remote)
    found = pushed_approvals(root, remote_commit)
    seqs = [a.seq for a in found.values() if isinstance(a, Approval)]
    if len(seqs) != len(set(seqs)):
        raise ApprovalRefused("two pushed approval files have the same 序号")
    mine = {rel: a for rel, a in found.items() if FILE_RE.fullmatch(Path(rel).name).group(2) == event}
    bad = {rel: a for rel, a in mine.items() if not isinstance(a, Approval)}
    if bad:
        raise ApprovalRefused("approval of %s refused: %s" % (event, "; ".join("%s: %s" % kv for kv in bad.items())))
    if len(mine) < n:
        raise ApprovalRefused("%d pushed approvals of %s at %s; %d needed (one per redo)" % (len(mine), event,
                                                                                         remote_commit, n))
    out = sorted(mine.values(), key=lambda x: x.seq)
    for a in out:
        for c in a.conditions:
            ok, detail = _condition_holds(root, remote_commit, c)
            if not ok:
                raise ApprovalRefused("%s: condition %s does not hold (%s)" % (
                    a.rel, json.dumps(c, ensure_ascii=False), detail))
    return out


# --------------------------------------------------------------------------------------------------------- command

def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m metrix_e1v1b.approvals")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check")
    c.add_argument("--event", default=None, help="also require a valid approval of this event (protocol 16)")
    c.add_argument("--remote", default="origin")
    a = ap.parse_args(argv)
    fz = FZ.load()
    remote_commit = fetch_remote_head(fz.repo_root, fz.branch, a.remote)
    print("remote branch %s/%s latest commit %s" % (a.remote, fz.branch, remote_commit))
    found = pushed_approvals(fz.repo_root, remote_commit)
    ok = True
    for rel, x in sorted(found.items()):
        if isinstance(x, Approval):
            print("%s: 序号 %02d, 事件 %s, UTC %s, JST %s, conditions %d, sha256 %s" % (
                rel, x.seq, x.event, x.utc, x.jst, len(x.conditions), x.sha256))
        else:
            ok = False
            print("%s: INVALID: %s" % (rel, x))
    if a.event:
        x = require(fz.repo_root, a.event, fz.branch, a.remote)
        print("approval of %s: %s (conditions hold: %d)" % (a.event, x.rel, len(x.conditions)))
    print("RESULT: %s" % ("PASS" if ok else "FAIL"))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    run_guarded(main)
