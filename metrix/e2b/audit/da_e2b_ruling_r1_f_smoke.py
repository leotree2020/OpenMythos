"""data-auditor, E2B implementation-ruling patch, round 1, item R6: the smoke evidence under
metrix/e2b/reports/ruling/ (staged blobs), checked on a fresh clone of the bundle in the scratchpad (outside the
repository).

Checks: the bundle and the smoke report copy (staged blobs) have the sha256 ruling_smoke.txt records; the clone's
smoke_report.json is byte-identical to the committed copy; the conclusion (RESULT line of ruling_smoke.txt, the
termination self-check); every refusals item is a refusal with its reason (the reason found verbatim in the recorded
output); the environment block's interpretations of every record that has one equals the auditor's evaluation of the
staged interpretations.py (E2B-I1..I6 ACCEPTED with their ruling); no TEST file in the smoke history other than the
synthetic TEST stage (names listed; the synthetic TEST files are not opened); the records' code_commit and the tree
ruling_smoke.txt records.
"""
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import da_e2b_ruling_r1_lib as L  # noqa: E402

V = L.Verdicts()
T = L.REVIEWED_TREE
RD = L.E2B + "/reports/ruling"
BUNDLE, COPY, LOG = RD + "/smoke/smoke_repo.bundle", RD + "/smoke/smoke_report.json", RD + "/ruling_smoke.txt"
stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
os.makedirs(L.SCRATCH, exist_ok=True)
bpath = os.path.join(L.SCRATCH, "r6_bundle_%s.bundle" % stamp)
clone = os.path.join(L.SCRATCH, "r6_clone_%s" % stamp)
print("# R6 -- smoke evidence. Host vm (CPU only). Reviewed tree %s; scratch %s" % (T, L.SCRATCH))
print()
L.sh(["git", "write-tree"])

print("## 1. the bundle and the copy: staged blobs, recorded sha256")
log = L.blob_bytes(T, LOG).decode("utf-8")
rec_sha = dict((p, h) for h, p in re.findall(r"^([0-9a-f]{64})  (metrix/e2b/reports/ruling/smoke/\S+)$", log, flags=re.M))
print("sha256 recorded in ruling_smoke.txt:", rec_sha)
bb = L.blob_bytes(T, BUNDLE)
cb = L.blob_bytes(T, COPY)
with open(bpath, "wb") as f:
    f.write(bb)
for p, b in ((BUNDLE, bb), (COPY, cb)):
    with open(os.path.join(L.ROOT, p), "rb") as f:
        wt = f.read()
    h = L.sha256(b)
    print("  %s  %s (staged blob; %d bytes)" % (h, p, len(b)))
    V.add("%s: staged blob sha256 = ruling_smoke.txt's record" % p.split("/")[-1], rec_sha.get(p) == h)
    V.add("%s: working-tree bytes = staged blob" % p.split("/")[-1], wt == b)
L.sh(["git", "bundle", "verify", bpath])
heads = L.sh(["git", "bundle", "list-heads", bpath]).split()
V.add("the bundle has one head, refs/heads/metrix-e2 = 45a31a9874384c5332d520577dba0e58d8a1a99a (as recorded)",
      heads == ["45a31a9874384c5332d520577dba0e58d8a1a99a", "refs/heads/metrix-e2"]
      and "45a31a9874384c5332d520577dba0e58d8a1a99a refs/heads/metrix-e2" in log)

print()
print("## 2. a fresh clone of the bundle")
L.sh(["git", "clone", "-q", "-b", "metrix-e2", bpath, clone], cwd=L.SCRATCH)
L.sh(["git", "log", "--format=%H %s", "-3"], cwd=clone)
n_commits = int(L.sh(["git", "rev-list", "--count", "HEAD"], cwd=clone).strip())
V.add("the clone's history has 36 commits (ruling_smoke.txt: rev-list --count 36)", n_commits == 36 and "\n36\n" in log)
with open(os.path.join(clone, L.E2B, "smoke", "smoke_report.json"), "rb") as f:
    rep_bytes = f.read()
V.add("clone metrix/e2b/smoke/smoke_report.json byte-identical to the committed copy %s" % COPY, rep_bytes == cb,
      L.sha256(rep_bytes))
last = L.git("log", "-1", "--format=%H", "--", L.E2B + "/smoke/smoke_report.json", cwd=clone).strip()
V.add("the report's last commit in the clone = the bundle head", last == heads[0], last)
rep = json.loads(rep_bytes.decode("utf-8"))
L.sh(["git", "status", "--porcelain"], cwd=clone)

print()
print("## 3. the conclusion")
m = re.search(r"\nsmoke completed: (\S+)\nRESULT: (\S+)\n", log)
print("ruling_smoke.txt:", m.group(0).strip() if m else None)
ex = re.search(r"RESULT: PASS\n\nreal[^\n]*\nuser[^\n]*\nsys[^\n]*\nexit=(\d+)", log)
V.add("ruling_smoke.txt: the smoke command ends 'RESULT: PASS' with exit=0", m is not None and m.group(2) == "PASS"
      and ex is not None and ex.group(1) == "0")
tsc = rep["termination_self_check"]
print("termination_self_check:", {k: (v if k != "checked" else "%d records" % len(v)) for k, v in tsc.items()})
V.add("termination self-check before the end: result PASS, no problems, nothing NOT_PRODUCED / NOT_RUN, no early stop",
      tsc.get("result") == "PASS" and tsc.get("problems") == [] and tsc.get("not_produced") == []
      and tsc.get("not_run") == [] and tsc.get("segments_not_produced") == [] and tsc.get("early_stop") is None)
print("gpu_trial result:", rep["gpu_trial"].get("result"), "| stop:", rep.get("stop"), "| mode:", rep.get("mode"),
      "| label:", rep.get("label"))
V.add("smoke report: mode smoke, label 'SMOKE — NOT A RESULT', stop null, GPU-trial part PASS",
      rep.get("mode") == "smoke" and rep.get("label") == "SMOKE — NOT A RESULT" and rep.get("stop") is None
      and rep["gpu_trial"].get("result") == "PASS")
print("smoke_recorded_stops:", json.dumps(rep.get("smoke_recorded_stops"), ensure_ascii=False))

print()
print("## 4. refusals")
ref = rep["refusals"]
print("items:", sorted(ref))
items = ["authorization", "evaluate_test", "rag_evaluate_test", "test_evaluate_command", "test_generator"]
V.add("refusals has the five refusal items and test_files_under_work", sorted(ref) == sorted(items + ["test_files_under_work"]))
for k in items:
    r = ref[k]
    reason = r.get("reason")
    print("-- %s: refused=%s" % (k, r.get("refused")))
    print("   reason: %s" % reason)
    ok = r.get("refused") is True and isinstance(reason, str) and reason
    if "command" in r:
        output = (r.get("stdout") or "") + "\n" + (r.get("stderr") or "")
        full = [ln for ln in output.splitlines() if reason in ln]
        print("   command: %s" % " ".join(r["command"][1:4]))
        print("   returncode %s; stdout last line %r" % (r.get("returncode"), (r.get("stdout") or "").rstrip().splitlines()[-1]))
        for ln in full:
            print("   reason line in the recorded output (verbatim): %s" % ln)
        ok = ok and r.get("returncode") not in (0, None) and (r.get("stdout") or "").rstrip().endswith("RESULT: FAIL") \
            and bool(full)
        if k == "test_generator":
            print("   out_exists %s, stop_record_exists %s" % (r.get("out_exists"), r.get("stop_record_exists")))
            ok = ok and r.get("out_exists") is False and r.get("stop_record_exists") is False
        if k == "test_evaluate_command":
            print("   results status before %r, after %r" % (r.get("results_status_before"), r.get("results_status_after")))
            ok = ok and r.get("results_status_before") == r.get("results_status_after") == ""
    V.add("refusals.%s: a refusal (refused true) with its reason%s" % (
        k, "; exit != 0, last line 'RESULT: FAIL', the reason found verbatim in the recorded output, nothing written"
        if "command" in r else ""), ok)
V.add("refusals.test_files_under_work = [] (no TEST file under <work>)", ref.get("test_files_under_work") == [])
print("note: for the two commands the field 'reason' is the matched refusal text up to '(' ; the full reason is the "
      "verbatim line printed above (uncommitted code at the smoke run: the first check, code_commit)")

print()
print("## 5. environment.interpretations of every record that has one, against the auditor's reading of the staged code")
v1b, mod = L.load_interpretations(T)
mine = json.loads(json.dumps(list(mod.vars["ENTRIES"]), ensure_ascii=False))
print("auditor's ENTRIES of the staged interpretations.py: %d entries; PENDING %s" % (len(mine), L.my_pending(mod, v1b)))
SYNTH = set(rep.get("synthetic_test_stage") or [])
files = L.git("ls-files", cwd=clone).splitlines()
env_files = []
for p in files:
    if p in SYNTH or not p.endswith(".json"):
        continue        # the synthetic TEST stage files are not opened
    with open(os.path.join(clone, p), "rb") as f:
        d = json.loads(f.read().decode("utf-8"))
    env = d.get("environment") if isinstance(d, dict) else None
    if isinstance(env, dict) and "interpretations" in env:
        env_files.append((p, d, env))
print("records with environment.interpretations (synthetic TEST-stage files not opened):", [p for p, _, _ in env_files])
V.add("at least the GPU-trial, step-1 and experiment records carry the environment block", len(env_files) >= 3)
for p, d, env in env_files:
    got = env["interpretations"]
    e2b = [e for e in got if e["id"].startswith("E2B-")]
    acc = all(e.get("status") == "ACCEPTED（Review Gate 2026-12-08）" and e.get("ruling", {}).get("time") == "2026-12-08 JST"
              and e["ruling"].get("source") == L.RULING_MSG and e["ruling"].get("by", "").startswith("Review Gate")
              for e in e2b)
    pend = [e["id"] for e in got if e.get("status", "PENDING_REVIEW_GATE") == "PENDING_REVIEW_GATE"]
    print("  %s: %d entries; E2B statuses %s; PENDING %s; E2B-I2 note present %s" % (
        p, len(got), sorted({e.get("status") for e in e2b}), pend,
        "note" in [e for e in e2b if e["id"] == "E2B-I2"][0].get("ruling", {})))
    V.add("%s: interpretations = the auditor's ENTRIES of the staged interpretations.py (75)" % p, got == mine)
    V.add("%s: E2B-I1..I6 ACCEPTED with ruling (2026-12-08 JST, Review Gate, the Owner message); PENDING empty" % p,
          len(e2b) == 6 and acc and pend == [])
    g = env.get("git", {})
    print("     git: head %s dirty %s status_porcelain %r" % (g.get("head"), g.get("dirty"), g.get("status_porcelain")))

print()
print("## 6. TEST files in the smoke history")
allp = set(L.git("log", "--all", "--format=", "--name-only", cwd=clone).split()) | set(files)
testlike = sorted(p for p in allp if re.search(r"test|st10", p, flags=re.I))
print("paths ever in the history: %d; TEST-like names (test / st10 in the path): %d" % (len(allp), len(testlike)))
for p in testlike:
    print("   " + p)
V.add("the TEST-like paths are exactly the report's synthetic_test_stage list (%d files)" % len(SYNTH),
      set(testlike) == SYNTH)
data_test = [p for p in allp if p.split("/")[-1] in ("test_qa.jsonl", "general_test.jsonl", "d2_test.jsonl")]
V.add("no TEST data file (test_qa.jsonl, general_test.jsonl, d2_test.jsonl) anywhere in the history", not data_test,
      repr(data_test))
synth_commit = L.git("log", "--format=%H %s", "--grep", "synthetic TEST-stage records", cwd=clone).strip()
print("synthetic TEST-stage commit:", synth_commit)
sc = synth_commit.split()[0]
touched = {}
for p in testlike:
    touched[p] = L.git("log", "--format=%h", "--", p, cwd=clone).split()
others = {p: c for p, c in touched.items() if c != [sc[:7]]}
V.add("every TEST-like file was written only by the synthetic TEST-stage commit %s" % sc[:7], not others, repr(others))
added_by_sc = sorted(L.git("diff-tree", "--no-commit-id", "--name-only", "-r", sc, cwd=clone).split())
print("files of the synthetic TEST-stage commit:", len(added_by_sc))
V.add("the synthetic TEST-stage commit writes only the synthetic TEST-stage files", set(added_by_sc) <= SYNTH,
      repr(sorted(set(added_by_sc) - SYNTH)))
print("input_skip:", rep.get("input_skip"), "(the MMLU test parquet is not on this host; E2-I13)")

print()
print("## 7. code_commit and the tree ruling_smoke.txt records")
rec_head = re.search(r"\$ git rev-parse HEAD\n([0-9a-f]{40})\nexit=0", log).group(1)
rec_tree = re.search(r"\$ git write-tree\n([0-9a-f]{40})\nexit=0", log).group(1)
print("ruling_smoke.txt: HEAD %s, write-tree %s" % (rec_head, rec_tree))
print("smoke report: code_commit %s, code_dirty %s" % (rep.get("code_commit"), rep.get("code_dirty")))
V.add("smoke report code_commit = HEAD recorded by ruling_smoke.txt = dd23a4e", rep.get("code_commit") == rec_head
      == L.HEAD_EXPECTED)
ccs = set()
for p in files:
    if p in SYNTH or not p.endswith(".json"):
        continue
    with open(os.path.join(clone, p), "rb") as f:
        d = json.loads(f.read().decode("utf-8"))
    if isinstance(d, dict) and "code_commit" in d:
        ccs.add(d["code_commit"])
print("code_commit values over the non-TEST records:", sorted(ccs))
V.add("every non-TEST record's code_commit = dd23a4e", ccs == {L.HEAD_EXPECTED})
L.sh(["git", "cat-file", "-t", rec_tree])
for sub in (L.E2B + "/src", L.E2B + "/tests", L.E2B + "/run_e2b.py"):
    a, b = L.blob_id(rec_tree, sub), L.blob_id(T, sub)
    print("  %-24s recorded tree %s | reviewed tree %s" % (sub, a, b))
    V.add("%s: the recorded tree's object = the reviewed tree's" % sub, a is not None and a == b)
diff_head = L.sh(["git", "diff", "--name-status", rec_head, rec_tree])
staged_set = sorted(line.split("\t")[1] for line in diff_head.splitlines())
por = env_files[0][2]["git"]["status_porcelain"].splitlines() if env_files else []
por_m = sorted(x[3:] for x in por if x.startswith("M  "))
por_u = [x[3:] for x in por if x.startswith("?? ")]
print("environment git.status_porcelain: staged %s, untracked %s" % (por_m, por_u))
V.add("the records' git status (code_dirty: staged changes) = the changes of the recorded tree vs HEAD; untracked only "
      "reports/ruling/ (then not yet staged)", por_m == staged_set and por_u == [RD + "/"]
      and all(x.startswith(("M  ", "?? ")) for x in por) and rep.get("code_dirty") is True)
V.add("ruling_smoke.txt: working tree = index over the code at the start, no code file newer than the run start",
      re.search(r"\$ git diff --stat -- metrix/e2b/src[^\n]*\nexit=0\n", log) is not None
      and re.search(r"\$ find metrix/e2b/src[^\n]*\nexit=0\n", log) is not None)

print()
print("## 8. frozen files in the smoke clone (bonus)")
for p in [L.E2B + "/" + n for n in ("METRIX_E2B_PROTOCOL.md", "DATA_MANIFEST.json", "SPLIT_MANIFEST.json",
                                    "DAMAGE_MANIFEST.json", "ARM_SPACE.json")]:
    with open(os.path.join(clone, p), "rb") as f:
        V.add("smoke clone %s = blob at the freeze commit" % p.split("/")[-1], f.read() == L.blob_bytes(L.FREEZE, p))
print()
print("scratch kept (outside the repository):", bpath, clone)
ok = V.summary("R6")
