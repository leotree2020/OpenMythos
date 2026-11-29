# Data-auditor helpers for E1-V1 IMPLEMENTATION stage C, first work commit, round 1 (prefix ic_).
# Review object: git index tree 064ab43b3ca485356b54fa20036e0df5740fcd93 on HEAD ed19e5c (branch
# metrix-e1-v1-protocol-v1). Written by the data-auditor.
#
# What is the auditor's and what is the Executor's:
#   - Expectations (hashes, record layouts, approval files, bootstrap CIs, iso brackets, run names, the state hash of
#     a model, which git commands may run when) are computed by the code in this file and in the ic_*.py scripts,
#     from the frozen protocol text, the four frozen JSON files of the freeze commit, the Pilot interpretation B25 and
#     the rulings quoted in the call (IMPL_C_OWNER_MESSAGE.md).
#   - The Executor's package metrix_e1v1 (metrix/e1-v1/src at the review tree) is only the OBJECT UNDER TEST: the
#     scripts that drive it (ic_1, ic_2, ic_3, ic_5) import it to call the functions under review, as allowed by the
#     Pilot C1 ruling item 5 ("可以运行 Executor 的探针，但预期结果须由你独立算出"). None of its checks is used as an
#     expectation, and no Executor test or helper (tests/, reports/) is imported, run or copied.
#   - Throw-away repositories live under the session scratchpad (IC_TMP), never inside the repository. The real
#     repository is only read (git commands with GIT_OPTIONAL_LOCKS=0, so that git status / diff do not rewrite the
#     index); its index, commits, refs and remote are not changed.
#   - No model weights (a random-initialisation Qwen3 of a few thousand parameters), no GPU, no V1 TEST data: the
#     TEST rows used are artificial rows made up here.
import hashlib
import json
import math
import os
import random
import re
import shutil
import subprocess
import sys

AUDIT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(AUDIT, "..", "..", ".."))
V1 = os.path.join(REPO, "metrix", "e1-v1")
SRC_DIR = os.path.join(V1, "src")
STDOUT = os.path.join(AUDIT, "stdout", "impl_c")
TMP = os.environ.get("IC_TMP", "/tmp/claude-0/-home-user-OpenMythos/b3551989-af9a-5082-b503-8ce41f0ead69/scratchpad/ic_audit")
REAL_GIT = shutil.which("git", path="/usr/bin:/bin") or "/usr/bin/git"

FREEZE = "9a19e70e1bc16130368caa00bd1bf6fbc126bc8c"
TREE = "064ab43b3ca485356b54fa20036e0df5740fcd93"
HEAD_SHORT = "ed19e5c"
BRANCH = "metrix-e1-v1-protocol-v1"
P = "metrix/e1-v1/"
FROZEN_FILES = ["METRIX_E1V1_PROTOCOL.md", "DATA_MANIFEST.json", "SPLIT_MANIFEST.json", "DOSE_SPACE.json",
                "DAMAGE_MANIFEST.json"]
ACCEPTED = "ACCEPTED（Review Gate 2026-11-29）"
ENV_RO = dict(os.environ, GIT_OPTIONAL_LOCKS="0")


# ------------------------------------------------------------------------------------------ real repository (read)

def git(*args, check=True, cwd=REPO):
    r = subprocess.run([REAL_GIT, "-C", cwd] + list(args), capture_output=True, env=ENV_RO)
    if check and r.returncode != 0:
        raise RuntimeError("git %s failed: %s" % (" ".join(args), r.stderr.decode("utf-8", "replace")))
    return r.stdout


def blob(rev, path):
    r = subprocess.run([REAL_GIT, "-C", REPO, "cat-file", "blob", "%s:%s" % (rev, path)], capture_output=True,
                       env=ENV_RO)
    return r.stdout if r.returncode == 0 else None


def frozen_json(name):
    return json.loads(blob(FREEZE, P + name).decode("utf-8"))


def frozen_protocol_text():
    return blob(FREEZE, P + "METRIX_E1V1_PROTOCOL.md").decode("utf-8")


def sha(b):
    return hashlib.sha256(b).hexdigest()


# ------------------------------------------------------------- protocol section 0 (Pilot section 0): JSON, JSONL

def canon(obj):
    """Pilot protocol section 0: json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"),
    allow_nan=False), UTF-8."""
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")


def jsonl(rows):
    """One canonical object per line, joined by '\\n', one final '\\n'."""
    return b"".join(canon(r) + b"\n" for r in rows)


# --------------------------------------------------------------------- interpretation B25 (own implementation)

def b25(model):
    """B25 text (Pilot interpretations): sorted state_dict keys; per key UTF-8(k) + NUL + str(dtype) + NUL +
    str(tuple(shape)) + NUL, then the raw tensor bytes in host order. Own code path: numpy C-order bytes (float32
    tensors only, asserted)."""
    import torch
    h = hashlib.sha256()
    sd = model.state_dict()
    for k in sorted(sd):
        t = sd[k].detach().cpu().contiguous()
        assert t.dtype == torch.float32, (k, t.dtype)
        h.update(k.encode("utf-8") + b"\x00" + str(t.dtype).encode() + b"\x00" + str(tuple(t.shape)).encode() + b"\x00")
        h.update(t.numpy().tobytes(order="C"))
    return h.hexdigest()


def tiny_model(seed):
    """A random-initialisation Qwen3ForCausalLM much smaller than the tests' (no weights loaded)."""
    import torch
    from transformers import Qwen3Config, Qwen3ForCausalLM
    torch.manual_seed(seed)
    cfg = Qwen3Config(vocab_size=96, hidden_size=16, intermediate_size=32, num_hidden_layers=1, num_attention_heads=2,
                      num_key_value_heads=1, head_dim=8, tie_word_embeddings=True)
    return Qwen3ForCausalLM(cfg).eval()


# ---------------------------------------------------------------------- protocol 0 rng_rule, B11 (own, stage B)

def rng_rule(seed, purpose):
    return random.Random(int.from_bytes(hashlib.sha256(("%s:%s" % (seed, purpose)).encode("utf-8")).digest()[:8], "big"))


def percentile_b11(sorted_vals, p):
    pos = (len(sorted_vals) - 1) * p / 100
    k = int(math.floor(pos))
    frac = pos - k
    if k + 1 >= len(sorted_vals):
        return sorted_vals[-1]
    return sorted_vals[k] * (1 - frac) + sorted_vals[k + 1] * frac


# ------------------------------------------------------------------------------------------------------ output

class Checker:
    def __init__(self):
        self.ok, self.n_ok, self.n_fail = True, 0, 0

    def __call__(self, cond, what):
        out(("OK   " if cond else "FAIL ") + what)
        if cond:
            self.n_ok += 1
        else:
            self.n_fail += 1
        self.ok = self.ok and bool(cond)
        return bool(cond)

    def result(self):
        out("checks: %d OK, %d FAIL" % (self.n_ok, self.n_fail))
        out("RESULT:", "PASS" if self.ok else "FAIL")
        return 0 if self.ok else 1


def out(*a):
    print(*a, flush=True)


def raises(fn, *a, **k):
    """(exception or None, its text)."""
    try:
        fn(*a, **k)
    except BaseException as e:          # noqa: BLE001 -- the object under test may raise anything
        return e, "%s: %s" % (type(e).__name__, e)
    return None, ""


# ---------------------------------------------------------------- git wrapper: log every git the package runs

class GitLog:
    """Puts a `git` wrapper first on PATH (this process and its children): every git command run through PATH is
    appended to a log (cwd, argv) and then executed by the real git. The auditor's own git commands call the real git
    directly (REAL_GIT), so the log holds only the commands of the object under test."""

    def __init__(self, name):
        self.dir = os.path.join(TMP, "gitwrap-" + name)
        os.makedirs(self.dir, exist_ok=True)
        self.log = os.path.join(self.dir, "git.log")
        open(self.log, "w").close()
        w = os.path.join(self.dir, "git")
        with open(w, "w") as f:
            f.write('#!/bin/sh\n{ printf "CMD\\t%%s" "$PWD"; for a in "$@"; do printf "\\t%%s" "$a"; done; '
                    'printf "\\n"; } >> "%s"\nexec %s "$@"\n' % (self.log, REAL_GIT))
        os.chmod(w, 0o755)
        os.environ["PATH"] = self.dir + os.pathsep + os.environ["PATH"]

    def mark(self, name):
        with open(self.log, "a") as f:
            f.write("MARK\t%s\n" % name)

    def entries(self, since=None, until=None):
        """argv lists (without the program name) between MARK since and MARK until."""
        res, on = [], since is None
        for ln in open(self.log, encoding="utf-8", errors="replace").read().splitlines():
            parts = ln.split("\t")
            if parts[0] == "MARK":
                if parts[1] == since:
                    on = True
                elif parts[1] == until:
                    on = False
                continue
            if on and parts[0] == "CMD":
                res.append(parts[2:])
        return res


NETWORK_SUBCOMMANDS = {"fetch", "pull", "push", "ls-remote", "clone", "remote-update"}


def subcommand(argv):
    i = 0
    while i < len(argv):
        a = argv[i]
        if a in ("-C", "-c", "--git-dir", "--work-tree"):
            i += 2
            continue
        if a.startswith("-"):
            i += 1
            continue
        if a == "remote" and i + 1 < len(argv) and argv[i + 1] in ("update", "show", "prune"):
            return "remote-update"
        return a
    return None


def subcommands(entries):
    return [subcommand(e) for e in entries]


# -------------------------------------------------------------------------- throw-away repositories (scratchpad)

def rgit(cwd, *args, check=True):
    """The auditor's own git command in a throw-away repository (real git, identity given)."""
    r = subprocess.run([REAL_GIT, "-C", cwd, "-c", "user.name=ic-auditor", "-c", "user.email=ic-auditor@invalid",
                        "-c", "commit.gpgsign=false"] + list(args), capture_output=True, text=True)
    if check and r.returncode != 0:
        raise RuntimeError("git %s in %s failed: %s" % (" ".join(args), cwd, r.stderr))
    return r.stdout.strip()


def base_repository():
    """A bare copy of the real repository whose branch tip is a commit holding exactly the review tree: cloned from
    the real repository (read only), the staged tree's metrix/e1-v1 overlaid from `git archive <tree>`, committed;
    `git write-tree` of that commit's index must be the review tree. Returns (bare path, commit). Built once."""
    base = os.path.join(TMP, "base.git")
    stamp = os.path.join(TMP, "base.commit")
    if os.path.isfile(stamp) and os.path.isdir(base):
        return base, open(stamp).read().strip()
    shutil.rmtree(base, ignore_errors=True)
    os.makedirs(TMP, exist_ok=True)
    subprocess.run([REAL_GIT, "clone", "-q", "--bare", REPO, base], check=True, capture_output=True)
    work = os.path.join(TMP, "base-work")
    shutil.rmtree(work, ignore_errors=True)
    subprocess.run([REAL_GIT, "clone", "-q", "--sparse", "-b", BRANCH, base, work], check=True, capture_output=True)
    rgit(work, "sparse-checkout", "add", "metrix/e1-v1")
    arch = subprocess.run([REAL_GIT, "-C", REPO, "archive", "--format=tar", TREE, "metrix/e1-v1"], capture_output=True,
                          check=True, env=ENV_RO).stdout
    subprocess.run(["tar", "-x", "-C", work], input=arch, check=True)
    rgit(work, "add", "-A", "metrix/e1-v1")
    tree = rgit(work, "write-tree")
    if tree != TREE:
        raise SystemExit("the overlaid tree %s is not the review tree %s" % (tree, TREE))
    rgit(work, "commit", "-q", "-m", "auditor: the review tree %s as a commit (throw-away)" % TREE)
    commit = rgit(work, "rev-parse", "HEAD")
    rgit(work, "push", "-q", "origin", "HEAD:refs/heads/%s" % BRANCH)
    with open(stamp, "w") as f:
        f.write(commit + "\n")
    return base, commit


def new_box(name):
    """A throw-away E1-V1 checkout: bare remote <TMP>/<name>/leotree2020/OpenMythos.git (a copy of the base), work
    clone <TMP>/<name>/work (sparse: top-level files and metrix/e1-v1 only, so no TEST source file is written to
    disk), branch metrix-e1-v1-protocol-v1 at the review-tree commit, a committer identity in the clone's config."""
    base, commit = base_repository()
    d = os.path.join(TMP, name)
    shutil.rmtree(d, ignore_errors=True)
    bare = os.path.join(d, "leotree2020", "OpenMythos.git")
    os.makedirs(os.path.dirname(bare))
    subprocess.run([REAL_GIT, "clone", "-q", "--bare", base, bare], check=True, capture_output=True)
    work = os.path.join(d, "work")
    subprocess.run([REAL_GIT, "clone", "-q", "--sparse", "-b", BRANCH, bare, work], check=True, capture_output=True)
    rgit(work, "sparse-checkout", "add", "metrix/e1-v1")
    rgit(work, "config", "user.name", "ic-auditor")
    rgit(work, "config", "user.email", "ic-auditor@invalid")
    rgit(work, "config", "commit.gpgsign", "false")
    if rgit(work, "rev-parse", "HEAD") != commit:
        raise SystemExit("box %s is not at the review-tree commit" % name)
    return work, bare


def put(work, rel, data, push=True, message=None, force=False):
    """Write `data` (bytes, str or a JSON object) to work/rel, commit it alone, push (the auditor's own git).
    force: `git add -f` (needed for results/runs/<run>.json, which the repository's root .gitignore line `runs`
    ignores; see ic_6)."""
    p = os.path.join(work, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    if isinstance(data, (dict, list)):
        data = json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True) + "\n"
    if isinstance(data, str):
        data = data.encode("utf-8")
    with open(p, "wb") as f:
        f.write(data)
    rgit(work, "add", *(["-f"] if force else []), "--", rel)
    rgit(work, "commit", "-q", "-m", message or ("auditor: %s" % rel))
    if push:
        rgit(work, "push", "-q", "origin", "HEAD:refs/heads/%s" % BRANCH)
    return data


def remote_tip(bare):
    return rgit(bare, "rev-parse", "refs/heads/%s" % BRANCH)


def approval_text(seq, event, conditions=None):
    """An approval file with the layout of approvals/TEMPLATE.md (heading, five rows, original text between two
    '=====' lines; 条件 '无' iff there is no conditions block)."""
    lines = ["# %s_%s" % (seq, event), "", "| 项 | 值 |", "|---|---|", "| 序号 | %s |" % seq,
             "| 事件 | %s(auditor's throw-away approval) |" % event, "| 收到时间(UTC) | 2026-12-02 03:04:05 UTC |",
             "| 收到时间(JST) | 2026-12-02 12:04:05 JST |",
             "| 条件 | %s |" % ("无" if not conditions else "auditor's condition")]
    if conditions:
        lines += ["", "```approval-conditions", json.dumps(conditions), "```"]
    lines += ["", "=====", "", "Owner (artificial, auditor's throw-away repository): approved.", "", "=====", ""]
    return "\n".join(lines)


# The artificial TEST rows (made up here; not E1-V1 TEST data and not derived from any TEST source).
FAKE_TEST = {
    "test_qa.jsonl": [{"fact_id": "ic-f1", "template_id": "ic-t1", "question": "Where does ic-f1 live?"},
                      {"fact_id": "ic-f2", "template_id": "ic-t1", "question": "Where does ic-f2 live?"}],
    "general_test.jsonl": [{"domain": "books", "doc_id": "ic-doc-1", "ids": [11, 12, 13], "text": "made up words"}],
    "d2_test.jsonl": [{"item": 0, "source_row": -1, "subject": "ic", "prompt": "Artificial? A. x B. y C. z D. w",
                       "answer": "B"}],
}
TEST_FILES = ["test_qa.jsonl", "general_test.jsonl", "d2_test.jsonl"]
