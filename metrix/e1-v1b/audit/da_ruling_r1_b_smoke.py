"""data-auditor, implementation ruling patch, round 1, items B(1)-B(3): the smoke rerun after the change (ruling,
acceptance item 2).

B(1) The trees of metrix/e1-v1b/src, run_v1b.py and tests at the smoke clone's HEAD as recorded in smoke.txt, against
     git rev-parse TREE:<path> computed here; read-only checks of the Executor's scratch clone: HEAD is the recorded
     commit, its only parent is f05fe70, `git diff --name-status f05fe70 HEAD` is exactly the four patched files, their
     blobs are TREE's; the patch file's sha256 is the recorded one and its bytes equal `git diff --binary HEAD TREE`
     for those four files; the clone's origin (a local bare repository) has the branch at the clone's HEAD.
B(2) The bundle reports/impl_ruling/smoke/smoke_repo.bundle (sha256 of the TREE blob == working-tree file == smoke.txt)
     cloned into a NEW /tmp directory: the commit list equals smoke.txt's log; the commits of segment T and segments
     1-7 (each segment's end), steps 1-9 and the two experiment records are there; no TEST file (test_qa.jsonl,
     general_test.jsonl, d2_test.jsonl) in any commit or in the working tree; every record carries the smoke label.
B(3) smoke_report.json (bundle == reports/impl_ruling/smoke/) refusals: all refused; the reasons verbatim; no
     "interpretations not yet ruled"; test-generate's --out absent; test-evaluate leaves results/ as it was and no
     marker; test_files_under_work empty.
Only the names and smoke labels of the synthetic TEST-stage records are read (no TEST data exists in the smoke).
data-auditor; independent; standard library only; no TEST."""
import json
import os
import re
import shutil
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from da_ruling_r1_lib import (header, run, show, git_blob, git_exists, rev_parse, sha, Tally, new_tmpdir, ROOT, TREE,  # noqa: E402
                              HEAD_COMMIT, E, REC, BRANCH, SMOKE_CLONE, SMOKE_CLONE_REMOTE, RULING_PATCH, SMOKE_LABEL,
                              TEST_NAMES)

header("da_ruling_r1_b_smoke.py")
T = Tally()
smoke = git_blob(TREE, REC + "smoke.txt").decode("utf-8")
PATCHED = [E + "src/metrix_e1v1b/interpretations.py", E + "tests/test_damage_data.py", E + "tests/test_run_v1b.py",
           E + "tests/test_testgate.py"]
CODE = [E + "src", E + "run_v1b.py", E + "tests"]

# ============================================================================================ B(1)
print("== B(1): the smoke clone ==")
blk = smoke.split("$ git -C %s diff --stat f05fe702f028b6362b83f1eff9d18e091aae0f9d HEAD" % SMOKE_CLONE)[1].split("exit=")[1]
rec_trees = dict(re.findall(r"^(metrix/e1-v1b/\S+) ([0-9a-f]{40})$", blk, flags=re.M))
print("  smoke.txt, clone HEAD trees (the `git rev-parse HEAD:$p` block after the clone's diff --stat): %s" % rec_trees)
for p in CODE:
    mine = rev_parse("%s:%s" % (TREE, p))
    T.ok(rec_trees.get(p) == mine, "%s: smoke.txt clone HEAD %s == git rev-parse %s:%s %s" % (p, rec_trees.get(p), TREE[:12], p, mine))
rec_head = re.findall(r"^\$ git -C %s log --format=%%H -1\n([0-9a-f]{40})$" % re.escape(SMOKE_CLONE), smoke, flags=re.M)
rec_code = json.loads(git_blob(TREE, REC + "smoke/smoke_report.json"))["code_commit"]
print("  smoke.txt clone HEAD after the smoke: %s; smoke_report.json code_commit: %s" % (rec_head, rec_code))
if os.path.isdir(SMOKE_CLONE):
    ch = rev_parse("HEAD", SMOKE_CLONE)
    show("git -C %s rev-parse HEAD" % SMOKE_CLONE, ch)
    T.ok(rec_head == [ch] and rec_code == ch, "the clone's HEAD now == the HEAD recorded after the smoke == code_commit (%s)" % ch)
    r = run(["git", "-C", SMOKE_CLONE, "rev-list", "--parents", "-n", "1", "HEAD"])
    show("git -C %s rev-list --parents -n 1 HEAD" % SMOKE_CLONE, r.stdout)
    T.ok(r.stdout.decode().split() == [ch, HEAD_COMMIT], "the clone's HEAD has exactly one parent, f05fe70 (HEAD of this repository)")
    r = run(["git", "-C", SMOKE_CLONE, "rev-list", "--count", HEAD_COMMIT + "..HEAD"])
    T.ok(r.stdout.decode().strip() == "1", "f05fe70..HEAD in the clone: %s commit" % r.stdout.decode().strip())
    r = run(["git", "-C", SMOKE_CLONE, "diff", "--name-status", "--no-renames", HEAD_COMMIT, "HEAD"])
    show("git -C %s diff --name-status %s HEAD" % (SMOKE_CLONE, HEAD_COMMIT), r.stdout)
    ns = sorted(r.stdout.decode().splitlines())
    T.ok(ns == sorted("M\t" + p for p in PATCHED), "the clone's commit changes exactly the four patched files (all M)")
    for p in PATCHED:
        a, b = rev_parse("HEAD:" + p, SMOKE_CLONE), rev_parse("%s:%s" % (TREE, p))
        T.ok(a == b, "%s: clone HEAD blob %s == TREE blob %s" % (p, a, b))
    for p in CODE:
        a, b = rev_parse("HEAD:" + p, SMOKE_CLONE), rev_parse("%s:%s" % (TREE, p))
        T.ok(a == b, "%s: clone HEAD tree %s == TREE %s (computed now)" % (p, a, b))
    msg = run(["git", "-C", SMOKE_CLONE, "log", "-1", "--format=%s"]).stdout.decode().strip()
    print("  clone HEAD subject: %s" % msg)
    url = run(["git", "-C", SMOKE_CLONE, "config", "--get", "remote.origin.url"]).stdout.decode().strip()
    sym = run(["git", "-C", SMOKE_CLONE, "symbolic-ref", "HEAD"]).stdout.decode().strip()
    shallow = run(["git", "-C", SMOKE_CLONE, "rev-parse", "--is-shallow-repository"]).stdout.decode().strip()
    bare_tip = rev_parse("refs/heads/" + BRANCH, SMOKE_CLONE_REMOTE)
    print("  clone: origin url %s; HEAD -> %s; shallow %s; bare remote %s refs/heads/%s = %s" % (url, sym, shallow, SMOKE_CLONE_REMOTE, BRANCH, bare_tip))
    T.ok(url == SMOKE_CLONE_REMOTE and sym == "refs/heads/" + BRANCH and shallow == "false" and bare_tip == ch,
         "the clone's origin is the local bare repository (path ends in leotree2020/OpenMythos.git), branch %s checked "
         "out, not shallow, the bare branch tip == the clone's HEAD (as ls-remote in smoke.txt)" % BRANCH)
    T.ok(not url.startswith(("http", "git@", "ssh")), "the clone's origin is not a network URL (nothing pushed to GitHub)")
else:
    T.ok(False, "the Executor's smoke clone %s is not present: B(1) not re-checkable" % SMOKE_CLONE)

pb = open(RULING_PATCH, "rb").read() if os.path.isfile(RULING_PATCH) else None
rec_patch = re.findall(r"^([0-9a-f]{64})  %s$" % re.escape(RULING_PATCH), smoke, flags=re.M)
if pb is not None:
    mine = run(["git", "diff", "--binary", HEAD_COMMIT, TREE, "--"] + PATCHED).stdout
    print("  %s: sha256 %s (smoke.txt %s); %d bytes; git diff --binary HEAD TREE -- <4 files>: sha256 %s" % (
        RULING_PATCH, sha(pb), rec_patch, len(pb), sha(mine)))
    T.ok(rec_patch == [sha(pb)] and pb == mine, "the patch applied in the clone (sha256 as recorded) == git diff --binary "
         "HEAD TREE for the four files, byte for byte")
else:
    T.ok(False, "%s not present" % RULING_PATCH)
rec_wt = re.findall(r"^\$ git write-tree\n([0-9a-f]{40})$", smoke, flags=re.M)
print("  smoke.txt write-tree of this repository when the smoke began: %s" % rec_wt)
r = run(["git", "diff", "--name-status", rec_wt[0], TREE, "--"] + CODE)
show("git diff --name-status %s %s -- %s" % (rec_wt[0], TREE, " ".join(CODE)), r.stdout)
T.ok(not r.stdout.strip(), "that write-tree and TREE are the same in src, run_v1b.py, tests")
print()

# ============================================================================================ B(2)
print("== B(2): the bundle ==")
brel = REC + "smoke/smoke_repo.bundle"
blob = git_blob(TREE, brel)
wt = open(os.path.join(ROOT, brel), "rb").read()
rec_b = re.findall(r"^([0-9a-f]{64})  %s$" % re.escape(brel), smoke, flags=re.M)
print("  %s: TREE blob sha256 %s; working tree equal %s; smoke.txt %s" % (brel, sha(blob), wt == blob, rec_b))
T.ok(rec_b == [sha(blob)] and wt == blob, "bundle sha256 == smoke.txt record (6d7ddc47...) == working-tree file")
d = new_tmpdir("bundle")
bpath = os.path.join(d, "smoke_repo.bundle")
with open(bpath, "wb") as f:
    f.write(blob)
dest = os.path.join(d, "clone")
r = run(["git", "bundle", "list-heads", bpath], cwd=d)
show("git bundle list-heads %s" % bpath, r.stdout)
r = run(["git", "clone", "-q", "-b", BRANCH, bpath, dest], cwd=d)
show("git clone -q -b %s %s %s" % (BRANCH, bpath, dest), r.stdout + r.stderr)
st = run(["git", "-C", dest, "status", "--porcelain", "--untracked-files=all"]).stdout.decode()
T.ok(not st.strip(), "fresh clone of the bundle is clean")
log = run(["git", "-C", dest, "log", "--format=%h %s"]).stdout.decode()
show("git -C %s log --format='%%h %%s'" % dest, log)
rec_log = smoke.split("smoke_repo log --format=%h\\ %s\n")[1].split("exit=")[0]
T.ok(log == rec_log, "the bundle's commit list == the smoke_repo log recorded in smoke.txt (%d commits)" % len(log.splitlines()))
subj = [ln.split(" ", 1)[1] for ln in log.splitlines()]
T.ok(all("SMOKE (not a result)" in s for s in subj), "every commit subject carries 'SMOKE (not a result)'")
PFX = "metrix: E1-V1B SMOKE (not a result) "
want = (["GPU trial record (segment T; PASS)", "step 1 record (non-TEST data hashes, L1-L8 DEV, machine)",
         "preflight record (ST11)", "N DEV record (G0.3)"]
        + ["run record %s-seed%d (protocol 10)" % (m, s) for m in ("Z0", "P+") for s in (101, 202, 303)]
        + ["Gate D record (protocol 7.5)", "MARGIN_RECORD (protocol 7.6)", "segment 1 end"]
        + ["run record %s-seed%d (protocol 10)" % (m, s) for m in ("F_d0", "S", "Y") for s in (101, 202, 303)]
        + ["Gate 0 record (protocol 9.1)", "L selection record (v1b 6.9)"]
        + ["run record %s-seed%d (protocol 10)" % (m, s) for m in ("F", "A", "L") for s in (101, 202, 303)]
        + ["selection freeze record (protocol 6.8; TEST only after the Owner's approvals)",
           "experiment record steps1-9 (status NOT_TESTED)",
           "synthetic TEST-stage records (no TEST data; Task Order section 7)",
           "experiment record steps10-12 (status NOT_TESTED)", "smoke report"])
got = [s[len(PFX):] for s in reversed(subj) if s.startswith(PFX)]
print("  first commit: %s" % subj[-1])
T.ok(subj[-1] == "SMOKE (not a result): frozen files" and got == want,
     "commits in order: frozen files; segment T (GPU trial); steps 1-5 + segment 1 end; step 6 (F@d0, S, Y); step 7 "
     "(Gate 0); step 7a (L selection); step 8 F, A, L; step 9 (selection freeze); experiment record 1-9; synthetic TEST "
     "stage; experiment record 10-12; smoke report (%d of %d)" % (len(got), len(want)))
# segment ends: segment 1 has a commit of its own; segments 2-7 were "equal to HEAD, nothing to commit" (smoke.txt),
# i.e. their end state is the commit of the last record of the segment.
ends = re.findall(r"^\[(\S+)\] the segment (\d) records: (.*)$", smoke, flags=re.M)
ended = re.findall(r"^\[(\S+)\] segment (\d) ended", smoke, flags=re.M)
print("  smoke.txt segment-end lines: %s" % ends)
print("  smoke.txt 'segment N ended': %s" % ended)
rep = json.loads(open(os.path.join(dest, E + "smoke/smoke_report.json"), encoding="utf-8").read())
segs = [(s["segment"], s["ended_utc"]) for s in rep["segments"]]
print("  smoke_report.json segments: %s" % segs)
T.ok([n for _, n in ended] == ["1", "2", "3", "4", "5", "6", "7"] and [s for s, _ in segs] == ["1", "2", "3", "4", "5", "6", "7"]
     and [t for t, _ in ended] == [t for _, t in segs], "segments 1-7 ended, in order, same times in smoke.txt and smoke_report.json")
LAST = {"1": "segment 1 end", "2": "Gate 0 record (protocol 9.1)", "3": "L selection record (v1b 6.9)",
        "4": "run record F-seed303 (protocol 10)", "5": "run record A-seed303 (protocol 10)",
        "6": "run record L-seed303 (protocol 10)",
        "7": "selection freeze record (protocol 6.8; TEST only after the Owner's approvals)"}
hashes = {ln.split(" ", 1)[1]: ln.split(" ", 1)[0] for ln in log.splitlines()}
for n, s in LAST.items():
    h = hashes.get(PFX + s)
    have = h and all(git_exists(h, E + "results/" + f, dest) for f in ("gpu_clock.json", "device_ledger.json"))
    T.ok(bool(have), "segment %s end state = commit %s (%s): results/gpu_clock.json and results/device_ledger.json "
         "committed (V1B-I20)" % (n, h, s))
r = run(["git", "-C", dest, "show", "--name-status", "--format=%h %s", hashes.get(PFX + "segment 1 end", "HEAD")])
show("git -C <bundle clone> show --name-status <segment 1 end>", r.stdout)
files = run(["git", "-C", dest, "ls-tree", "-r", "--name-only", "HEAD"]).stdout.decode().split()
RECS = (["gpu_trial/trial_record.json", "gpu_trial/gpu_clock.json", "results/step1_record.json",
         "results/preflight_record.json", "results/n_dev_record.json", "results/gate_d_record.json",
         "results/margin_record.json", "results/gate0_record.json", "results/l_selection_record.json",
         "results/selection_freeze_record.json", "results/gpu_clock.json", "results/device_ledger.json"]
        + ["results/runs/%s-seed%d.json" % (m, s) for m in ("Z0", "P+", "F_d0", "S", "Y", "F", "A", "L")
           for s in (101, 202, 303)])
missing = [x for x in RECS if E + x not in files]
T.ok(not missing, "segment T and steps 1-9 records at HEAD: %d files (missing %s)" % (len(RECS), missing))
exp_recs = sorted(f for f in files if re.fullmatch(re.escape(E) + r"results/experiment_record_steps(1-9|10-12)_\d{8}T\d{6}Z\.json", f))
print("  experiment records: %s" % exp_recs)
T.ok(len(exp_recs) == 2, "two experiment records (steps1-9, steps10-12)")
# no TEST file anywhere
allpaths = set(run(["git", "-C", dest, "log", "--all", "--format=", "--name-only"]).stdout.decode().split())
objs = run(["git", "-C", dest, "rev-list", "--objects", "--all"]).stdout.decode().splitlines()
objpaths = {ln.split(" ", 1)[1] for ln in objs if " " in ln}
wtfiles = [os.path.relpath(os.path.join(a, f), dest) for a, _, fs in os.walk(dest) for f in fs]
hit = sorted({p for p in allpaths | objpaths | set(wtfiles) if os.path.basename(p) in TEST_NAMES})
print("  paths in any commit: %d; object paths: %d; working-tree files (incl. .git): %d" % (len(allpaths), len(objpaths), len(wtfiles)))
T.ok(not hit, "no file named %s in any commit, any object path, or the working tree: %s" % ("/".join(TEST_NAMES), hit))
marker = sorted(p for p in allpaths if os.path.basename(p) == "test_evaluation_marker.json")
print("  (for reference) test_evaluation_marker.json in any commit: %s" % marker)
# smoke labels
unl = []
nrec = 0
FROZEN = {E + n for n in ("DATA_MANIFEST.json", "SPLIT_MANIFEST.json", "DAMAGE_MANIFEST.json", "TARGET_SPACE.json")}
for f in files:
    if f.endswith(".json") and f not in FROZEN:
        nrec += 1
        o = json.loads(open(os.path.join(dest, f), encoding="utf-8").read())
        if not (isinstance(o, dict) and o.get("label") == SMOKE_LABEL and o.get("mode", "smoke") == "smoke"):
            unl.append(f)
nonjson = sorted(f for f in files if not f.endswith(".json"))
print("  non-JSON files at HEAD: %s" % nonjson)
label_txt = open(os.path.join(dest, E + "LABEL.txt"), encoding="utf-8").read()
T.ok(not unl and nrec == len(files) - len(nonjson) - len(FROZEN),
     "every JSON record at HEAD (%d, the four frozen JSON excluded) has label %r and mode smoke where it has a mode: "
     "unlabelled %s" % (nrec, SMOKE_LABEL, unl))
T.ok(label_txt.startswith(SMOKE_LABEL + "\n"), "LABEL.txt starts with %r" % SMOKE_LABEL)
code_in = [c for c in (E + "src", E + "run_v1b.py", E + "tests") if git_exists("HEAD", c, dest)]
T.ok(not code_in, "no code in the smoke repository (records and frozen files only): %s" % code_in)
print()

# ============================================================================================ B(3)
print("== B(3): the refusals in smoke_report.json ==")
srel = E + "smoke/smoke_report.json"
in_bundle = open(os.path.join(dest, srel), "rb").read()
in_tree = git_blob(TREE, REC + "smoke/smoke_report.json")
rec_s = re.findall(r"^([0-9a-f]{64})  %s$" % re.escape(REC + "smoke/smoke_report.json"), smoke, flags=re.M)
print("  bundle %s sha256 %s; TREE %s sha256 %s; smoke.txt %s" % (srel, sha(in_bundle), REC + "smoke/smoke_report.json",
                                                                 sha(in_tree), rec_s))
T.ok(in_bundle == in_tree and rec_s == [sha(in_tree)], "smoke_report.json: bundle == TREE copy == smoke.txt sha256")
ref = rep["refusals"]
print("  refusal keys: %s" % sorted(ref))
for k in ("test_generator", "test_evaluate_command", "authorization", "evaluate_test"):
    v = ref[k]
    print("  -- %s: refused %r; exception %r; returncode %r; out_exists %r" % (k, v.get("refused"), v.get("exception"),
                                                                           v.get("returncode"), v.get("out_exists")))
    print("     reason (verbatim): %s" % v.get("reason"))
    blob_txt = json.dumps(v, ensure_ascii=False)
    T.ok(v.get("refused") is True, "%s refused" % k)
    T.ok("interpretations not yet ruled" not in blob_txt and "V1B-I" not in blob_txt,
         "%s: no 'interpretations not yet ruled' (and no V1B id) anywhere in its record (reason, stdout, stderr)" % k)
tg, te = ref["test_generator"], ref["test_evaluate_command"]
T.ok(tg["returncode"] != 0 and tg["out_exists"] is False and tg["stdout"].rstrip().endswith("RESULT: FAIL"),
     "test-generate: exit %d, RESULT: FAIL, --out not created (out_exists False)" % tg["returncode"])
out_arg = tg["command"][tg["command"].index("--out") + 1]
print("  test-generate --out: %s" % out_arg)
T.ok(out_arg.endswith("/step10_refused_out") and "step10_refused_out absent" in smoke,
     "the --out path; smoke.txt's check after the smoke prints 'step10_refused_out absent'")
print("     test-evaluate stdout (verbatim):\n       | " + te["stdout"].rstrip().replace("\n", "\n       | "))
T.ok(te["returncode"] == 1 and te["exception"] is None and te["stdout"].rstrip().endswith("RESULT: FAIL"),
     "test-evaluate: exit 1, no traceback, RESULT: FAIL")
T.ok(te["results_status_before"] == te["results_status_after"] == "",
     "test-evaluate: `git status --porcelain -- results` before == after == '' (results/ untouched; nothing there)")
if os.path.isdir(SMOKE_CLONE):
    mk = os.path.join(SMOKE_CLONE, E + "results/test_evaluation_marker.json")
    res_dir = os.path.join(SMOKE_CLONE, E + "results")
    T.ok(not os.path.exists(mk) and not git_exists("HEAD", E + "results/test_evaluation_marker.json", SMOKE_CLONE),
         "no marker file in the clone (working tree and HEAD); results/ directory in the clone's working tree: %s"
         % ("present" if os.path.exists(res_dir) else "absent"))
    ev_work = te["command"][te["command"].index("--work") + 1]
    print("  test-evaluate --work: %s (exists now: %s)" % (ev_work, os.path.exists(ev_work)))
T.ok("no TEST file and no marker under --work" in smoke, "smoke.txt's find under --work: 'no TEST file and no marker under --work'")
T.ok(ref["test_files_under_work"] == [], "test_files_under_work == []")
# the same refusals as recorded in the experiment record of steps 10-12
er = json.loads(open(os.path.join(dest, exp_recs[-1] if "10-12" in exp_recs[-1] else exp_recs[0]), encoding="utf-8").read())


def find_key(o, key):
    if isinstance(o, dict):
        if key in o:
            return o[key]
        for v in o.values():
            x = find_key(v, key)
            if x is not None:
                return x
    elif isinstance(o, list):
        for v in o:
            x = find_key(v, key)
            if x is not None:
                return x
    return None


T.ok(find_key(er, "smoke_refusals") == ref, "the experiment record of steps 10-12 holds the same refusals (smoke_refusals == report)")
T.ok(rep["stop"] is None and rep["code_dirty"] is False and rep["termination_self_check"]["result"] == "PASS",
     "smoke_report: stop None; code_dirty False; termination self-check PASS")
shutil.rmtree(d)
print("  (removed %s)" % d)
T.summary()
