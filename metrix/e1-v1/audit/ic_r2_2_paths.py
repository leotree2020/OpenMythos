# ic_r2_2 (item 2): every other path the code (and the RUNBOOK practice) writes and commits is not ignored.
# Path list built by the auditor (not taken from the Executor's new test):
#   - every file of the frozen DATA_MANIFEST.json reported_values, 'A and B' split, patterns expanded: <run> -> the 21
#     runs (frozen DOSE_SPACE.json); experiment_record_* -> several command names, .json and the .txt sibling (as the
#     Pilot committed); test_details/ -> several model-named files; termination_check.* -> .txt, .json, .md;
#   - results/test_evaluation_marker.json (testgate.MARKER_REL), audit/st10_test_counts.json (V1-I24);
#   - approvals/<序号>_<事件>.md for the four events of approvals.py (gpu_rental, test_generation, test_evaluation,
#     plan_change) and several sequence numbers;
#   - results/command_output/: RUNBOOK_A100_V1.md is not written yet (third task of stage C), so the names are those
#     the Pilot RUNBOOK prescribes and the Pilot actually committed under metrix/e1-pilot/results/command_output/
#     (git ls-files), mapped to E1-V1 commands (env.txt, fetch.txt, final_work_manifest.txt, <command>_<time>.txt,
#     <window>.sh(.txt), <window>.end(.txt)).
# Checks: (a) real repository: git check-ignore --no-index ignores none; (b) throw-away checkout of the review tree:
# all files created, `git add -A metrix/e1-v1` stages exactly them, then testgate.commit_paths (object under test)
# commits and pushes them all, a new clone has them. (c) Information for the RUNBOOK still to be written: which
# file / directory names under results/ the root .gitignore WOULD ignore (no code writes them today).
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
dm = L.frozen_json("DATA_MANIFEST.json")
pats = []
for e in dm["reported_values"]:
    for f in e["file"].split(" and "):
        f = f.strip()
        if f not in pats:
            pats.append(f)
L.out("frozen reported_values file patterns (%d): %s" % (len(pats), pats))
ds = L.frozen_json("DOSE_SPACE.json")
LADDER, D0 = ds["dose"]["ladder_passes"], ds["dose"]["d0_passes"]
D0I = LADDER.index(D0) + 1
models = ["N", "F-seed101@%d" % D0I, "F-seed303@%d" % D0I, "S-seed202", "Y-seed303", "L-seed101@3", "A-seed202@5"]
T = "20261201T000000Z"
paths = []
for p in pats:
    if "<run>" in p:
        paths += [p.replace("<run>", r) for r in R2.run_names()]
    elif p.endswith("experiment_record_*.json"):
        for cmd in ("formal", "test-generate", "test-evaluate", "termination-check", "steps1-9", "l6-compare",
                    "l8-compare"):
            paths += [p.replace("*.json", "%s_%s.json" % (cmd, T)), p.replace("*.json", "%s_%s.txt" % (cmd, T))]
    elif p.endswith("test_details/"):
        paths += [p + "%s.json" % m for m in models] + [p + "%s_test.json" % m for m in models[:2]]
    elif p.endswith("termination_check.*"):
        paths += [p[:-1] + x for x in ("txt", "json", "md")]
    else:
        paths.append(p)
paths += [R2.RES + "test_evaluation_marker.json", L.P + "audit/st10_test_counts.json",
          L.P + "audit/stdout/termination_check.txt", L.P + "audit/stdout/st10_test_counts.txt"]
events = ["gpu_rental", "test_generation", "test_evaluation", "plan_change"]
paths += [L.P + "approvals/%02d_%s.md" % (n, ev) for n, ev in [(2, "gpu_rental"), (2, "test_generation"),
                                                                (3, "test_evaluation"), (4, "plan_change"),
                                                                (5, "test_generation"), (10, "test_evaluation"),
                                                                (11, "gpu_rental"), (12, "plan_change")]]
pilot_co = sorted(os.path.basename(x) for x in
                  L.git("ls-files", "metrix/e1-pilot/results/command_output/").decode().split("\n") if x)
L.out("Pilot command_output names committed (git ls-files, %d): %s" % (len(pilot_co), pilot_co))
co = ["env.txt", "fetch.txt", "final_work_manifest.txt"]
for cmd in ("formal", "test_generate", "test_evaluate", "termination_check", "smoke", "fetch_model"):
    co.append("%s_%s.txt" % (cmd, T))
for win in ("s3_2a", "s3_2", "s3_4_data", "s3_4_config", "s3_4_model", "formal", "formal_2", "test_generate",
            "test_evaluate", "termination_check"):
    co += ["%s.sh" % win, "%s.end" % win, "%s.sh.txt" % win, "%s.end.txt" % win]
c(all(x in co or x.replace("20261128T045919Z", T).replace("20261128T072503Z", T).replace("20261128T072042Z", T) in co
      for x in pilot_co), "every name shape the Pilot committed under command_output/ is in the auditor's list")
paths += [R2.RES + "command_output/" + x for x in co]
assert len(paths) == len(set(paths))
L.out("auditor's path list: %d paths (%d runs, %d command_output, %d approvals)" % (
    len(paths), sum("/runs/" in p for p in paths), len(co), sum("/approvals/" in p for p in paths)))
for p in paths:
    L.out("  " + p)

L.out("== (a) real repository: git check-ignore --no-index")
ig = R2.ignored(L.REPO, paths)
for ln in R2.why(L.REPO, ig):
    L.out("  IGNORED " + ln)
c(ig == [], "none of the %d paths is ignored in the real repository" % len(paths))
c(not any(L.git("ls-files", "--", p).decode() for p in paths if "/approvals/" not in p and "/results/" in p),
  "none of the results paths exists in the real repository yet (so the check is on rules, not tracked files)")

L.out("== (b) throw-away checkout of the review tree: create, git add -A, commit_paths, new clone")
work, bare = L.new_box("r2paths")
c(R2.ignored(work, paths) == [], "box: git check-ignore --no-index ignores none")
existing = [p for p in paths if os.path.exists(os.path.join(work, p))]
c(existing == [], "box: none of the paths exists before the auditor writes it")
R2.write_files(work, paths)
u = R2.untracked(work, L.P)
c(u == sorted(paths), "git status --untracked-files=all lists all %d paths (%d listed)" % (len(paths), len(u)))
L.rgit(work, "add", "-A", L.P)
s = R2.staged(work)
c(s == sorted(paths), "git add -A metrix/e1-v1 stages exactly the %d paths (%d staged; missing %s)" % (
    len(paths), len(s), sorted(set(paths) - set(s))[:5]))
L.rgit(work, "reset", "-q")
fzb = FZ.load(repo_root=work)
e, txt = L.raises(TG.commit_paths, fzb, work, paths, "auditor: all record paths", "the auditor's record paths",
                  retries=1, sleep=lambda s: None)
tip = L.remote_tip(bare)
L.out("  testgate.commit_paths(%d paths) -> %s" % (len(paths), txt[:300] or "returned"))
c(e is None and L.rgit(work, "rev-parse", "HEAD") == tip, "commit_paths commits and pushes all of them")
pushed = sorted(x for x in L.rgit(bare, "diff-tree", "--no-commit-id", "--name-only", "-r", tip).split("\n") if x)
c(pushed == sorted(paths), "the pushed commit holds exactly the %d paths" % len(paths))
clone = os.path.join(L.TMP, "r2paths", "clone")
shutil.rmtree(clone, ignore_errors=True)
subprocess.run([L.REAL_GIT, "clone", "-q", "--sparse", "-b", L.BRANCH, bare, clone], check=True, capture_output=True)
L.rgit(clone, "sparse-checkout", "add", "metrix/e1-v1")
c(all(os.path.isfile(os.path.join(clone, p)) for p in paths), "a new clone of the bare remote has all of them")

L.out("== (c) information: names under metrix/e1-v1/results/ the root .gitignore would ignore (none is written by "
      "the code of this tree; for the RUNBOOK still to be written)")
probe = [R2.RES + "command_output/" + x for x in ("formal_%s.log" % T, "error.txt", "errors.txt", "stderr_log.txt",
                                                  "conversation.txt", "pip-log.txt", "formal.out~", "MANIFEST",
                                                  "formal.spec", "x.manifest", "x.rel", "x.cover", "x_archive")]
probe += [R2.RES + d + "/x.json" for d in ("logs", "models", "runs/x/runs", "lib", "parts", "build", "dist",
                                           "downloads", "var", "env", "target", "cover", "experimental", "errors",
                                           "json_logs", "databases", "image", "conversations", "_build", ".cache",
                                           "instance", "encryption", "chroma", "tramp")]
for ln in R2.why(L.REPO, probe):
    L.out("  " + ln)
ip = R2.ignored(L.REPO, probe)
L.out("  %d of %d probe names ignored" % (len(ip), len(probe)))
L.out("  (information only, no check: a RUNBOOK that names its command output *.log, or a directory logs/, models/, "
      "lib/, build/, ... under results/, would have it ignored; `git add -A` would skip it silently, an explicit "
      "`git add <path>` or testgate.commit_paths would refuse it)")
sys.exit(c.result())
