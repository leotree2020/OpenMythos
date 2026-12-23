# ic_6 (finding while driving item 2): the run records results/runs/<run>.json, which the frozen DATA_MANIFEST.json
# reported_values names and testgate._run_checkpoint requires to be committed and pushed (step 11, V1-I23), lie in a
# directory that the repository's root .gitignore ignores (a line `runs`). Shown with read-only git in the real
# repository and, in a throw-away checkout of the review tree (with the real .gitignore), with the package's own
# commit helper testgate.commit_paths (object under test). The Executor's testgate tests build their repositories
# with `git init` (no .gitignore), so they cannot see this. Expectation (own): a record path that the frozen manifest
# prescribes and the TEST gate requires as "committed and pushed" can be committed by the package.
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ic_lib as L  # noqa: E402

LOG = L.GitLog("ic6")
import ic_tg as TGD  # noqa: E402

from metrix_e1v1 import frozen as FZ  # noqa: E402   (objects under test)
from metrix_e1v1 import testgate as TG  # noqa: E402

c = L.Checker()
dm = L.frozen_json("DATA_MANIFEST.json")
rv = [e["file"] for e in dm["reported_values"] if "runs/<run>.json" in e["file"]]
L.out("frozen DATA_MANIFEST.json reported_values run-record path: %s" % rv)
tg_src = L.blob(L.TREE, L.P + "src/metrix_e1v1/testgate.py").decode("utf-8")
c("rel = \"%s/runs/%s.json\" % (RESULTS, run)" in tg_src, "review tree testgate._run_checkpoint reads results/runs/<run>.json")
runs = ["%s-seed%d" % (m, s) for m in ("Z0", "P+") for s in (101, 202, 303)] + \
       ["%s-seed%d" % (m, s) for m in ("F", "S", "Y", "L", "A") for s in (101, 202, 303)]
paths = [L.P + "results/runs/%s.json" % r for r in runs]
ci = L.git("check-ignore", "-v", "--no-index", *paths, check=False).decode().splitlines()
L.out("real repository: git check-ignore -v --no-index on the %d run-record paths -> %d ignored; first: %s" % (
    len(paths), len(ci), ci[:1]))
gi = L.git("show", "HEAD:.gitignore").decode("utf-8").splitlines()
L.out("real repository: .gitignore line %d = %r" % (gi.index("runs") + 1, "runs") if "runs" in gi else "no line runs")
c(all(re.match(r"\.gitignore:\d+:runs\t", ln) for ln in ci), "every ignored path is ignored by the line `runs`")
c(len(ci) == 0, "expected: no run-record path is ignored -- actual: %d of %d ignored (FINDING F-1)" % (len(ci), len(paths)))
others = [e["file"] for e in dm["reported_values"] if "<run>" not in e["file"]]
others = [x.strip().replace("*", "1") for f in others for x in f.split(" and ")]
others = [x + "N.json" if x.endswith("/") else x for x in others] + [
    L.P + "results/test_evaluation_marker.json", L.P + "audit/st10_test_counts.json",
    L.P + "approvals/02_test_generation.md", L.P + "approvals/03_test_evaluation.md"]
ci2 = L.git("check-ignore", "--no-index", *others, check=False).decode().split()
c(ci2 == [], "the other records TEST needs are not ignored (%d paths)" % len(others))

work, bare = L.new_box("ic6")
fzb = FZ.load(repo_root=work)
rel = L.P + "results/runs/F-seed101.json"
p = os.path.join(work, rel)
os.makedirs(os.path.dirname(p), exist_ok=True)
with open(p, "w") as f:
    f.write('{"kind": "run", "mode": "formal", "label": null, "frozen_commit": "%s", "dose_points": [], '
            '"accounting": {}, "checkpoints": []}\n' % L.FREEZE)
e, txt = L.raises(TG.commit_paths, fzb, work, [rel], "auditor: a run record", "the run record F-seed101", retries=1,
                  sleep=lambda s: None)
L.out("throw-away checkout of the review tree: testgate.commit_paths([%s]) -> %s" % (rel, txt[:300]))
c(e is None, "expected: the package's commit helper commits a run record at the prescribed path -- actual: %s "
             "(FINDING F-1)" % ("BLOCKED, the path is ignored" if e is not None and "ignored" in txt else txt[:80]))
L.rgit(work, "add", "-A", L.P + "results")
staged = L.rgit(work, "diff", "--cached", "--name-only")
L.out("git add -A metrix/e1-v1/results stages: %r" % staged)
c(staged == rel, "expected: `git add -A` of the results directory stages the run record -- actual: %r, silently "
                 "left out (FINDING F-1)" % staged)
tt = L.blob(L.TREE, L.P + "tests/test_testgate.py").decode("utf-8")
c(re.search(r'git\(root, "init"', tt) is not None and ".gitignore" not in tt,
  "the Executor's testgate tests use a fresh `git init` repository without the root .gitignore (cannot see this)")
pilot = L.blob("HEAD", "metrix/e1-pilot/src/metrix_e1/pilot.py").decode("utf-8")
c('"runs" is in the repository\'s' in pilot and 'RUNS_DIR, DETAILS_DIR = "training_runs"' in pilot,
  "the Pilot knew the rule: its run records were under training_runs/ (pilot.py comment)")
sys.exit(c.result())
