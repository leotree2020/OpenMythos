"""data-auditor helpers, METRIX-E1-V1B implementation stage, work commit 1, round 2 (da_impl_wc1_r2_*).

Copied from the auditor's own da_impl_wc1_r1_lib.py; changed only: TREE (the round-2 staged tree), WORKDIR (a new
directory of the auditor), BUNDLE_HEAD_PREFIX (the HEADs of the rerun smoke repositories, from the new wc1_smoke.txt).

Written by the data-auditor. No Executor code is imported, called or copied (metrix/e1-v1b/src, tests, reports).
Standard library only. The audited object is the staged tree TREE (git write-tree; HEAD HEAD_COMMIT); its files are
read with `git cat-file blob <tree>:<path>`. The two smoke bundles are read from TREE, written to WORKDIR/bundles and
cloned into WORKDIR/smoke and WORKDIR/trial (the auditor's own directory under /tmp); smoke records are read from
the clone's HEAD with git cat-file.
"""
import datetime
import hashlib
import json
import os
import platform
import shutil
import socket
import subprocess
from fractions import Fraction

ROOT = "/home/user/OpenMythos"
TREE = "2f0803f3c71d0d9f1c0396a0dd755bb70979ab6f"
TREE_R1 = "4f87f0848f8389511d3826d68aced6ceecde08c7"     # round-1 tree (for the round-1 comparison only)
HEAD_COMMIT = "7f87b2d673a2c963581105fe0e87620b92a73801"
FREEZE = "cad9de8e594c400083cabffcd99830c94b81f486"
V1_FREEZE = "9a19e70e1bc16130368caa00bd1bf6fbc126bc8c"
V1_IMPL = "a8de7a438cdf2cbb0b205ee0fd64071091967ed2"
V1B = "metrix/e1-v1b"
WORKDIR = "/tmp/da_impl_wc1_r2"
SCRATCH = "/tmp/claude-0/s/664064341806/scratchpad"
SMOKE_WORK = SCRATCH + "/wc1_smoke_work/smoke"
TRIAL_WORK = SCRATCH + "/wc1_smoke_work/trial"
INPUTS = SCRATCH + "/inputs"
BUNDLES = {"smoke": V1B + "/reports/impl/wc1_smoke/smoke_repo.bundle",
           "trial": V1B + "/reports/impl/wc1_smoke/gpu_trial_smoke_repo.bundle"}
BUNDLE_HEAD_PREFIX = {"smoke": "da0ae8f", "trial": "422d848"}   # wc1_smoke.txt: git log of the two smoke repos
GENERATED = ("facts.jsonl", "train_F.jsonl", "train_S.jsonl", "train_Y.jsonl", "dev_qa.jsonl", "candidates.json",
             "anchor_text.jsonl", "general_dev.jsonl", "d2_dev.jsonl")
TEST_FILES = ("test_qa.jsonl", "general_test.jsonl", "d2_test.jsonl")


def header(name):
    print("# data-auditor %s; host %s; %s; Python %s" % (
        name, socket.gethostname(), datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        platform.python_version()))
    print("# environment: Claude Code cloud container (CPU only, no GPU, no model weights); audited tree %s (HEAD %s)"
          % (TREE, HEAD_COMMIT))
    print("# independent: no Executor code imported, called or copied; standard library only")
    print()


def run(args, cwd=ROOT, check=True):
    r = subprocess.run(args, cwd=cwd, capture_output=True)
    if check and r.returncode != 0:
        raise RuntimeError("command %r failed: %s" % (args, r.stderr.decode("utf-8", "replace")))
    return r.stdout


def git_blob(rev, path, repo=ROOT):
    return run(["git", "-C", repo, "cat-file", "blob", "%s:%s" % (rev, path)])


def git_text(rev, path, repo=ROOT):
    return git_blob(rev, path, repo).decode("utf-8")


def sha(b):
    return hashlib.sha256(b).hexdigest()


def sha_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def canon(obj):
    """v1 section 0 / manifests 'hashing.serialization'."""
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")


def parse_jsonl_bytes(raw):
    """Split on b'\\n' only (not on other Unicode line breaks); a non-empty file must end with b'\\n'."""
    if raw == b"":
        return []
    assert raw.endswith(b"\n"), "JSONL without final newline"
    return [json.loads(x) for x in raw[:-1].split(b"\n")]


def canonical_sha_of_file(path):
    """manifests 'hashing.canonical_sha256': .jsonl -> canonical object per line joined by '\\n' + final '\\n';
    other -> canonical serialization of the parsed JSON value."""
    raw = open(path, "rb").read()
    if path.endswith(".jsonl"):
        return sha(b"".join(canon(r) + b"\n" for r in parse_jsonl_bytes(raw)))
    return sha(canon(json.loads(raw)))


def read_jsonl(path):
    return parse_jsonl_bytes(open(path, "rb").read())


def frac(x):
    """A recorded exact value: 'p/q' or integer string -> Fraction; a float is refused."""
    if isinstance(x, bool) or isinstance(x, float):
        raise TypeError("float / bool where an exact value is expected: %r" % (x,))
    return Fraction(x)


def prepare_bundles():
    """Write the two bundle blobs of TREE to WORKDIR/bundles, check them against the working tree and the sha256 in
    reports/impl/wc1_smoke.txt, `git bundle verify`, and clone each into WORKDIR/<name> (fresh). Returns
    {name: clone dir}."""
    os.makedirs(WORKDIR + "/bundles", exist_ok=True)
    log = git_text(TREE, V1B + "/reports/impl/wc1_smoke.txt")
    out = {}
    for name, rel in BUNDLES.items():
        blob = git_blob(TREE, rel)
        bpath = "%s/bundles/%s.bundle" % (WORKDIR, name)
        open(bpath, "wb").write(blob)
        wt = open(os.path.join(ROOT, rel), "rb").read()
        recorded = [ln.split()[0] for ln in log.split("\n") if ln.endswith(rel) and len(ln.split()[0]) == 64]
        print("bundle %-6s tree blob sha256 %s; working tree equal %s; wc1_smoke.txt sha256 %s -> %s" % (
            name, sha(blob), wt == blob, recorded, recorded == [sha(blob)]))
        assert wt == blob and recorded == [sha(blob)]
        dest = "%s/%s" % (WORKDIR, name)
        if os.path.isdir(dest):
            shutil.rmtree(dest)          # the auditor's own temporary clone
        run(["git", "clone", "-q", bpath, dest], cwd=WORKDIR)
        run(["git", "-C", dest, "bundle", "verify", "-q", bpath], cwd=WORKDIR)     # needs a repository: the clone
        head = run(["git", "-C", dest, "rev-parse", "HEAD"]).decode().strip()
        print("  cloned to %s; HEAD %s (expected prefix %s: %s)" % (dest, head, BUNDLE_HEAD_PREFIX[name],
                                                                     head.startswith(BUNDLE_HEAD_PREFIX[name])))
        assert head.startswith(BUNDLE_HEAD_PREFIX[name])
        out[name] = dest
    print()
    return out


def clone_dirs():
    """Fresh clones of the two bundles of TREE (prepare_bundles), once per process."""
    global _CLONES
    if _CLONES is None:
        _CLONES = prepare_bundles()
    return _CLONES


_CLONES = None


def repo_json(repo, path, rev="HEAD"):
    return json.loads(git_blob(rev, path, repo))


def repo_paths_all_commits(repo):
    """Every path that occurs in any commit of the clone (all refs)."""
    revs = run(["git", "-C", repo, "rev-list", "--all"]).decode().split()
    paths = set()
    for r in revs:
        paths |= set(run(["git", "-C", repo, "ls-tree", "-r", "--name-only", r]).decode().split("\n")) - {""}
    return revs, sorted(paths)


class Tally:
    """Counts comparisons and differences; prints one line per comparison."""

    def __init__(self):
        self.n, self.bad = 0, []

    def eq(self, label, mine, theirs, width=70):
        self.n += 1
        ok = mine == theirs
        if not ok:
            self.bad.append(label)
        print("  %-*s %s%s" % (width, label, "same" if ok else "DIFFERENT",
                               "" if ok else "  auditor=%r  executor/record=%r" % (mine, theirs)))
        return ok

    def true(self, label, cond, width=70, detail=""):
        self.n += 1
        if not cond:
            self.bad.append(label)
        print("  %-*s %s%s" % (width, label, "ok" if cond else "FAIL", ("  " + detail) if detail else ""))
        return cond

    def summary(self, part):
        print()
        print("%s: comparisons %d, differences %d%s" % (part, self.n, len(self.bad),
                                                        "" if not self.bad else " -> " + "; ".join(self.bad)))
        print("RESULT: %s" % ("PASS" if not self.bad else "FAIL"))
        return not self.bad
