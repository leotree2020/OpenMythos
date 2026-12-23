# ic_r2_1 (item 1): the round-1 reproduction of F-1, now on the round-2 tree. Expectation (own): with the real root
# .gitignore and the new metrix/e1-v1/.gitignore, (a) git ignores none of the 21 run-record paths
# results/runs/<run>.json (run names derived by the auditor from the frozen DOSE_SPACE.json), and the rule deciding
# the directory is the new negation; (b) in a throw-away checkout of the review tree, `git add -A
# metrix/e1-v1/results` stages all 21 run records; (c) testgate.commit_paths (object under test) commits and pushes a
# run record and then the other 20; the bare remote's branch tip holds them with the working-tree bytes; (d) the
# step-11 reader testgate._run_checkpoint (object under test) reads a pushed run record; (e) a new clone of the bare
# remote checks the 21 records out. Control (same box, the new .gitignore removed from the throw-away working tree
# only): the round-1 failure comes back (ignored by `.gitignore:25:runs`, commit_paths BLOCKED, git add -A stages
# nothing), so the check discriminates and the new file is what fixes it.
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ic_r2_lib as R2  # noqa: E402
L = R2.L
sys.path.insert(0, L.SRC_DIR)
from metrix_e1v1 import frozen as FZ  # noqa: E402   (objects under test)
from metrix_e1v1 import testgate as TG  # noqa: E402

c = L.Checker()
runs = R2.run_names()
rels = [R2.RES + "runs/%s.json" % r for r in runs]
L.out("21 run names (frozen DOSE_SPACE.json): %s" % runs)
dm = L.frozen_json("DATA_MANIFEST.json")
c([e["file"] for e in dm["reported_values"] if "<run>" in e["file"]] == [R2.RES + "runs/<run>.json"],
  "frozen reported_values names metrix/e1-v1/results/runs/<run>.json")

L.out("== (a) real repository, git check-ignore --no-index")
ig = R2.ignored(L.REPO, rels)
c(ig == [], "none of the 21 run-record paths is ignored (round 1: 21 of 21 ignored by .gitignore:25:runs)")
for ln in R2.why(L.REPO, [R2.RES + "runs", R2.RES + "runs/F-seed101.json"]):
    L.out("  check-ignore -v -n: %s" % ln)
L.out("  (the real working tree has no directory metrix/e1-v1/results/runs, so for the bare path '.../runs' git takes "
      "`runs` as a file name, which the directory-only negation '!results/runs/' does not match; the rule for the "
      "existing directory is checked in the box below)")
c(not os.path.exists(os.path.join(L.REPO, R2.RES + "runs")), "the real working tree has no results/runs directory")

L.out("== (b)-(e) throw-away checkout of the review tree (root .gitignore and metrix/e1-v1/.gitignore checked out)")
work, bare = L.new_box("r2runs")
c(L.rgit(work, "rev-parse", "HEAD^{tree}") == L.TREE and L.rgit(work, "rev-parse", "HEAD") == L.remote_tip(bare),
  "box HEAD is a commit of the review tree, pushed to the bare remote")
c(open(os.path.join(work, ".gitignore"), "rb").read() == L.blob("HEAD", ".gitignore") and
  open(os.path.join(work, L.P + ".gitignore"), "rb").read() == L.blob(L.TREE, L.P + ".gitignore"),
  "the box has the repository's real root .gitignore and the new metrix/e1-v1/.gitignore")
c(R2.ignored(work, rels) == [], "box: git check-ignore --no-index ignores none of the 21 paths")


def record(name):
    return {"kind": "run", "mode": "formal", "label": None, "frozen_commit": L.FREEZE, "dose_points": [],
            "accounting": {}, "checkpoints": [{"pass": 3, "state_sha256": L.sha(("auditor:" + name).encode())}]}


def content(rel):
    name = os.path.basename(rel)[:-len(".json")]
    return (L.json.dumps(record(name), indent=1, sort_keys=True) + "\n").encode("utf-8")


R2.write_files(work, rels, content)
w = R2.why(work, [R2.RES + "runs", R2.RES + "runs/F-seed101.json"])
for ln in w:
    L.out("  box, check-ignore -v -n (directory exists): %s" % ln)
c(w == ["metrix/e1-v1/.gitignore:5:!results/runs/\tmetrix/e1-v1/results/runs", "::\tmetrix/e1-v1/results/runs/F-seed101.json"],
  "box: the last matching rule for the existing directory results/runs is the negation metrix/e1-v1/.gitignore:5; "
  "no rule matches the record itself")
u = R2.untracked(work, L.P + "results")
c(u == sorted(rels), "git status --untracked-files=all shows all 21 run records as untracked (%d)" % len(u))
L.rgit(work, "add", "-A", L.P + "results")
s = R2.staged(work)
L.out("  git add -A metrix/e1-v1/results stages %d paths" % len(s))
c(s == sorted(rels), "(b) git add -A metrix/e1-v1/results stages exactly the 21 run records (round 1: '')")
L.rgit(work, "reset", "-q")
c(R2.staged(work) == [], "index reset in the throw-away box before commit_paths")

fzb = FZ.load(repo_root=work)
first = R2.RES + "runs/F-seed101.json"
e, txt = L.raises(TG.commit_paths, fzb, work, [first], "auditor: a run record", "the run record F-seed101",
                  retries=1, sleep=lambda s: None)
L.out("  testgate.commit_paths([%s]) -> %s" % (first, txt or "returned"))
tip = L.remote_tip(bare)
c(e is None and L.rgit(work, "rev-parse", "HEAD") == tip,
  "(c) commit_paths commits and pushes the run record F-seed101 (round 1: BLOCKED, ignored); HEAD = remote tip")
c(L.rgit(bare, "diff-tree", "--no-commit-id", "--name-only", "-r", tip) == first,
  "the pushed commit holds exactly that path")
rest = [r for r in rels if r != first]
e2, txt2 = L.raises(TG.commit_paths, fzb, work, rest, "auditor: the other run records", "20 run records",
                    retries=1, sleep=lambda s: None)
tip = L.remote_tip(bare)
L.out("  testgate.commit_paths(the other 20) -> %s" % (txt2 or "returned"))
c(e2 is None and L.rgit(work, "rev-parse", "HEAD") == tip, "(c) commit_paths commits and pushes the other 20")
onremote = sorted(x for x in L.rgit(bare, "ls-tree", "-r", "--name-only", tip, "--", R2.RES + "runs/").split("\n") if x)
same = all(subprocess.run([L.REAL_GIT, "-C", bare, "cat-file", "blob", "%s:%s" % (tip, r)], capture_output=True).stdout
           == open(os.path.join(work, r), "rb").read() for r in rels)
c(onremote == sorted(rels) and same, "the remote branch tip holds all 21 run records with the working-tree bytes")
c(L.rgit(work, "status", "--porcelain") == "", "box status clean after the commits")

k = TG._run_checkpoint(fzb, work, tip, "L-seed202", 3)
L.out("  testgate._run_checkpoint(L-seed202, pass 3) -> %s" % k)
c(k == record("L-seed202")["checkpoints"][0]["state_sha256"],
  "(d) the step-11 reader takes the checkpoint hash from the pushed run record (the auditor's value)")

clone = os.path.join(L.TMP, "r2runs", "clone")
shutil.rmtree(clone, ignore_errors=True)
subprocess.run([L.REAL_GIT, "clone", "-q", "--sparse", "-b", L.BRANCH, bare, clone], check=True, capture_output=True)
L.rgit(clone, "sparse-checkout", "add", "metrix/e1-v1")
lf = sorted(x for x in L.rgit(clone, "ls-files", "--", R2.RES + "runs/").split("\n") if x)
c(lf == sorted(rels) and all(open(os.path.join(clone, r), "rb").read() == open(os.path.join(work, r), "rb").read()
                             for r in rels), "(e) a new clone of the bare remote checks out the 21 run records")

L.out("== control: the same kind of box with metrix/e1-v1/.gitignore removed from its working tree only")
cw, cb = L.new_box("r2runs-ctl")
os.remove(os.path.join(cw, L.P + ".gitignore"))
R2.write_files(cw, rels, content)
ci = R2.why(cw, rels)
L.out("  check-ignore -v -n, first: %s" % ci[0])
c(len(R2.ignored(cw, rels)) == 21 and all(x.startswith(".gitignore:25:runs\t") for x in ci),
  "control: all 21 ignored by .gitignore:25:runs (the round-1 state)")
L.rgit(cw, "add", "-A", L.P + "results")
c(R2.staged(cw) == [], "control: git add -A metrix/e1-v1/results stages nothing (silently left out)")
e3, txt3 = L.raises(TG.commit_paths, FZ.load(repo_root=cw), cw, [first], "auditor: control", "the run record F-seed101",
                    retries=1, sleep=lambda s: None)
L.out("  control: testgate.commit_paths -> %s" % txt3[:200])
c(e3 is not None and "ignored" in txt3 and L.rgit(cw, "rev-parse", "HEAD") == L.remote_tip(cb),
  "control: commit_paths BLOCKED (path ignored), nothing committed or pushed")
sys.exit(c.result())
