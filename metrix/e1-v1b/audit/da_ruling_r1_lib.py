"""data-auditor: shared helpers for the audit of the METRIX E1-V1B implementation ruling patch, round 1
(da_ruling_r1_*; Review Gate ruling of 2026-12-05, metrix/e1-v1b/tasks/E1V1B_IMPL_RULING_OWNER_MESSAGE.md).

Written by the data-auditor (helpers adapted from the auditor's own da_impl_wc2_r2_lib.py: header, run, git_blob, sha,
show). Nothing is imported, called or copied from the Executor's code (metrix/e1-v1b/src, tests, run_v1b.py,
reports/). Standard library only; CPU only; no model weights; no TEST data is generated, opened or counted.

The audited object is the staged tree TREE (git write-tree in the Executor's session; HEAD HEAD_COMMIT = the evidence
commit of this patch, its parent PARENT = the last commit of the implementation stage). Every object of this
repository is read with git cat-file / git show / git diff / git ls-tree / git rev-parse (read-only); the bundle is
cloned into a NEW directory under /tmp. The Executor's scratch clones are only read (rev-parse, diff, log, cat-file,
ls-tree; no status, no fetch, nothing that writes).
"""
import datetime
import hashlib
import os
import platform
import socket
import subprocess
import tempfile

ROOT = "/home/user/OpenMythos"
TREE = "6e7a7e4efb642cdba7a1993a6f19d0912c05a4bd"
HEAD_COMMIT = "f05fe702f028b6362b83f1eff9d18e091aae0f9d"
PARENT = "ef3b7f6edc3f0ab2f25cde805403c9b587a11615"
BASE62 = "62f80abeba98563e7face12d41d15cba8c6924de"
FREEZE = "cad9de8e594c400083cabffcd99830c94b81f486"
V1_SOURCE_COMMIT = "a8de7a438cdf2cbb0b205ee0fd64071091967ed2"
RECORD_TREE = "7820a79ba74e1c49a54ab544a1c6d1e0360ad849"     # write-tree in pytest.txt and smoke.txt (to be checked)
E = "metrix/e1-v1b/"
BRANCH = "metrix-e1-v1b-protocol-v1"
S = "/tmp/claude-0/s/962649542496/scratchpad"
SMOKE_CLONE = S + "/smoke_clone/OpenMythos"
SMOKE_CLONE_REMOTE = S + "/smoke_clone_remote/leotree2020/OpenMythos.git"
RULING_PATCH = S + "/ruling_patch.diff"
OLDTESTS_CLONE = S + "/oldtests_clone/OpenMythos"
REC = E + "reports/impl_ruling/"
ACCEPTED_TEXT = "ACCEPTED（Review Gate 2026-12-05）"       # 「ACCEPTED（Review Gate 2026-12-05）」
PENDING_TEXT = "PENDING_REVIEW_GATE"
SMOKE_LABEL = "SMOKE — NOT A RESULT"
TEST_NAMES = ("test_qa.jsonl", "general_test.jsonl", "d2_test.jsonl")


def header(name):
    print("# data-auditor %s; host %s; %s; Python %s" % (
        name, socket.gethostname(), datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        platform.python_version()))
    print("# environment: Claude Code cloud container (host vm; CPU only, no GPU, no model weights, no TEST data)")
    print("# audited object: staged tree %s (HEAD %s, parent %s); v1b freeze commit %s" % (
        TREE, HEAD_COMMIT, PARENT, FREEZE))
    print("# independent: no Executor code imported, called or copied; standard library only")
    print()


def run(args, cwd=ROOT, check=True):
    r = subprocess.run(args, cwd=cwd, capture_output=True)
    if check and r.returncode != 0:
        raise RuntimeError("command %r failed (%d): %s" % (args, r.returncode, r.stderr.decode("utf-8", "replace")))
    return r


def git_blob(rev, path, repo=ROOT):
    return run(["git", "-C", repo, "cat-file", "blob", "%s:%s" % (rev, path)]).stdout


def git_exists(rev, path, repo=ROOT):
    return run(["git", "-C", repo, "cat-file", "-e", "%s:%s" % (rev, path)], check=False).returncode == 0


def rev_parse(spec, repo=ROOT):
    r = run(["git", "-C", repo, "rev-parse", "--verify", "-q", spec], check=False)
    return r.stdout.decode().strip() if r.returncode == 0 else None


def sha(b):
    return hashlib.sha256(b).hexdigest()


def show(cmd, out, limit=None):
    print("$ " + cmd)
    txt = out if isinstance(out, str) else out.decode("utf-8", "replace")
    lines = txt.rstrip("\n").split("\n") if txt.strip() else ["(empty)"]
    if limit is not None and len(lines) > limit:
        lines = lines[:limit] + ["... (%d more lines)" % (len(lines) - limit)]
    print("\n".join(lines))


class Tally:
    def __init__(self):
        self.n = 0
        self.problems = []
        self.notes = []

    def ok(self, cond, msg):
        self.n += 1
        print(("  OK    " if cond else "  FAIL  ") + msg)
        if not cond:
            self.problems.append(msg)
        return cond

    def note(self, msg):
        print("  NOTE  " + msg)
        self.notes.append(msg)

    def summary(self):
        print()
        print("SUMMARY: %d checks, %d failed, %d notes" % (self.n, len(self.problems), len(self.notes)))
        for p in self.problems:
            print("  FAILED: " + p)
        for n in self.notes:
            print("  NOTE: " + n)
        print("RESULT: %s" % ("PASS" if not self.problems else "FAIL"))


def new_tmpdir(tag):
    return tempfile.mkdtemp(prefix="da_ruling_r1_%s_" % tag, dir="/tmp")
