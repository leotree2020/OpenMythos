# Data-auditor helpers for E1-V1 IMPLEMENTATION stage C, first work commit, round 2 (prefix ic_r2_).
# Review object: git index tree 45330bd7eef11fe1fa53be230bef0a4714d968c8 on HEAD ed19e5c (branch
# metrix-e1-v1-protocol-v1). Round 1 reviewed tree 064ab43b3ca485356b54fa20036e0df5740fcd93 (finding F-1: the root
# .gitignore line `runs` ignores results/runs/<run>.json). Written by the data-auditor.
#
# This module re-uses the auditor's own round-1 helpers (ic_lib.py, written by the data-auditor) with the review tree
# and the scratch directory switched to round 2. Nothing of the Executor's checks or tests is imported, run or
# copied; the Executor's package metrix_e1v1 is imported by some scripts only as the OBJECT UNDER TEST (Pilot C1
# ruling item 5). All expectations (path lists, ignore status, staged sets) are computed here from git itself, the
# frozen DATA_MANIFEST.json / DOSE_SPACE.json of the freeze commit and the call text.
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ic_lib as L  # noqa: E402

ROUND1_TREE = "064ab43b3ca485356b54fa20036e0df5740fcd93"
L.TREE = "45330bd7eef11fe1fa53be230bef0a4714d968c8"
L.TMP = os.environ.get("IC_R2_TMP",
                       "/tmp/claude-0/-home-user-OpenMythos/b3551989-af9a-5082-b503-8ce41f0ead69/scratchpad/ic_r2_audit")
os.environ["IC_TMP"] = L.TMP
os.environ["GIT_OPTIONAL_LOCKS"] = "0"
os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")
sys.dont_write_bytecode = True
HEAD_FULL = "ed19e5c41cb37675a9f876eaf57a94b584d1b34f"
REVIEWS = os.path.join(L.V1, "reviews", "tree-%s" % L.TREE)
RES = L.P + "results/"


def run_names():
    """The 21 training runs <method or control>-seed<seed>, derived by the auditor from the frozen DOSE_SPACE.json
    (methods F, L, A; controls S, Y, Z0, P+; seeds.training_seeds); counts.total_training_runs must agree."""
    ds = L.frozen_json("DOSE_SPACE.json")
    names = ["%s-seed%d" % (m, s) for m in list(ds["methods"]) + list(ds["controls"])
             for s in ds["seeds"]["training_seeds"]]
    assert len(names) == ds["counts"]["total_training_runs"] == 21, names
    return names


def ignored(cwd, paths):
    """Paths git reports as ignored in repository `cwd` (git check-ignore --no-index, no -v: negated matches are not
    ignored). Real git, paths fed on stdin."""
    r = subprocess.run([L.REAL_GIT, "-C", cwd, "check-ignore", "--no-index", "--stdin"], input="\n".join(paths) + "\n",
                       capture_output=True, text=True, env=L.ENV_RO)
    if r.returncode not in (0, 1):
        raise RuntimeError("check-ignore failed in %s: %s" % (cwd, r.stderr))
    return [p for p in r.stdout.split("\n") if p]


def why(cwd, paths):
    """`git check-ignore --no-index -v -n` lines (source:line:pattern<TAB>path; '::<TAB>path' if no rule)."""
    if not paths:
        return []
    r = subprocess.run([L.REAL_GIT, "-C", cwd, "check-ignore", "--no-index", "-v", "-n", "--stdin"],
                       input="\n".join(paths) + "\n", capture_output=True, text=True, env=L.ENV_RO)
    if r.returncode not in (0, 1):
        raise RuntimeError("check-ignore -v failed in %s: %s" % (cwd, r.stderr))
    return [ln for ln in r.stdout.split("\n") if ln]


def write_files(work, rels, content=b"auditor placeholder (throw-away)\n"):
    for rel in rels:
        p = os.path.join(work, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(content if not callable(content) else content(rel))


def staged(work):
    return sorted(x for x in L.rgit(work, "diff", "--cached", "--name-only").split("\n") if x)


def untracked(work, under):
    out = L.rgit(work, "status", "--porcelain", "--untracked-files=all", "--", under)
    return sorted(ln[3:] for ln in out.split("\n") if ln.startswith("?? "))
