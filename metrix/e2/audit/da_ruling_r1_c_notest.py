"""data-auditor, METRIX-E2 implementation-ruling patch (Owner message metrix/e2/tasks/E2_IMPL_RULING_OWNER_MESSAGE.md),
work commit round 1 (staged tree a542453d on HEAD 8d0c5d2b), item C: TEST was neither generated nor read.

 C1. No file named test_qa.jsonl, general_test.jsonl or d2_test.jsonl (file-name search only) in the two drill work
     directories ($S/drills_r1/<normal|st10_d1>) nor in my clones and scratch copies ($S/da_ruling_r1); no <work>/test
     directory (the generator's output directory) in either work directory; the st10_d1 steps 10-12 experiment record
     and stop file name no TEST file (Actual.test_files_present = []).
 C2. The smoke's TEST-generator refusal path wrote neither --out nor the stop file: in
     metrix/e2/reports/ruling/smoke_report.json (staged; equal to the normal clone's smoke/smoke_report.json and to
     the normal steps 10-12 experiment record's Actual.smoke_refusals) refusals.test_generator has refused true,
     out_exists false, stop_record_exists false; its command carries --out and --stop-record; return code != 0 and
     stdout "RESULT: FAIL"; the two paths do not exist on disk now; test_files_under_work = []; the test-evaluate
     refusal (returncode != 0, results status unchanged) and its --work path absent too.
 C3. No MMLU test parquet: every *.parquet under the inputs directory $S/inputs and on this file system outside
     site-packages (file-name search; nothing opened) is only the MMLU all/validation copy and the anchor shard; no
     model weight file in the inputs (file-name search: .safetensors, .bin, .pt, .pth, .gguf).
 C4. The TEST-stage records of the normal drill are labelled SMOKE / SYNTHETIC (no TEST data): the st10 record, the
     TEST result and every test_details file.

My own code only (da_ruling_r1_lib.py); nothing of the Executor imported, called or copied. Standard library; CPU only;
no weights; no TEST data read ($S = /tmp/claude-0/s/777108280449/scratchpad).
Run:  /usr/bin/env python3 -I -B /home/user/OpenMythos/metrix/e2/audit/da_ruling_r1_c_notest.py
"""
import glob
import json
import os
import platform
import shutil
import socket
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import da_ruling_r1_lib as L  # noqa: E402

S = L.SCRATCH
DRILLS = ["normal", "st10_d1"]
WORKDIRS = [S + "/drills_r1/" + n for n in DRILLS]
TEST_NAMES = ["test_qa.jsonl", "general_test.jsonl", "d2_test.jsonl"]
SMOKE_REPORT = "metrix/e2/reports/ruling/smoke_report.json"
CLONE = L.WORK + "/clones_c"
FAILS = []
N = [0]


def cmp(label, got, want, width=100):
    """got = what was found, want = the expected value."""
    N[0] += 1
    ok = got == want
    if not ok:
        FAILS.append(label)
    g = got if len(str(got)) < 120 else str(got)[:120] + "..."
    print(f"  {label:<{width}} {g!r}  {'== expected' if ok else 'MISMATCH; expected: ' + repr(want)[:300]}")
    return ok


def sh(cmd):
    p = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    print("  $ " + cmd)
    out = p.stdout.rstrip("\n")
    for line in out.split("\n") if out else []:
        print("    " + line)
    print("    (exit %d, %d lines)" % (p.returncode, len(out.split("\n")) if out else 0))
    return [x for x in out.split("\n") if x]


def refusal_checks(where, tg, te):
    cmd = tg.get("command") or []
    cmp(where + ": test_generator refused", tg.get("refused"), True)
    cmp(where + ": test_generator out_exists", tg.get("out_exists"), False)
    cmp(where + ": test_generator stop_record_exists", tg.get("stop_record_exists"), False)
    cmp(where + ": test_generator command has --out and --stop-record", ("--out" in cmd, "--stop-record" in cmd),
        (True, True))
    cmp(where + ": test_generator return code != 0", tg.get("returncode") not in (0, None), True)
    cmp(where + ": test_generator stdout RESULT: FAIL", "RESULT: FAIL" in (tg.get("stdout") or ""), True)
    out = cmd[cmd.index("--out") + 1] if "--out" in cmd else None
    stop = cmd[cmd.index("--stop-record") + 1] if "--stop-record" in cmd else None
    cmp(where + ": --out path %s exists now" % out, os.path.exists(out or ""), False)
    cmp(where + ": --stop-record path %s exists now" % stop, os.path.exists(stop or ""), False)
    print("    refusal reason (first line): %r" % (tg.get("reason") or "").split("\n")[0])
    if te is not None:
        tcmd = te.get("command") or []
        cmp(where + ": test-evaluate refused, return code != 0", (te.get("refused"), te.get("returncode") not in (0, None)),
            (True, True))
        cmp(where + ": test-evaluate results status before = after (unchanged)", te.get("results_status_before"),
            te.get("results_status_after"))
        w = tcmd[tcmd.index("--work") + 1] if "--work" in tcmd else None
        cmp(where + ": test-evaluate --work path %s exists now" % w, os.path.exists(w or ""), False)


def main():
    print("data-auditor ruling patch r1 item C (no TEST); host", socket.gethostname(), "; python",
          platform.python_version(), "; CPU only; no weights; no TEST data")
    print("repository HEAD", L.git(L.REPO, "rev-parse", "HEAD").decode().strip(), "; staged tree", L.staged_tree(L.REPO))

    print("\nC1. TEST file names in the drill work directories and my clones")
    names = " -o ".join("-name %s" % n for n in TEST_NAMES)
    for d in WORKDIRS + [L.WORK]:
        cmp("%s exists" % d, os.path.isdir(d), True)
        hits = sh("find %s \\( %s \\) -print" % (d, names))
        cmp("TEST files under %s" % d, hits, [])
    for d in WORKDIRS:
        cmp("%s/test (the generator's TEST directory) exists" % d, os.path.exists(d + "/test"), False)
    sf = sorted(glob.glob(S + "/drills_r1/st10_d1/test_generate_stop_*.json"))
    cmp("st10_d1: one stop file", len(sf), 1)
    sfo = L.load(sf[0])
    cmp("st10_d1 stop file keys (no TEST file field)", sorted(sfo), ["code", "d1_test", "kind", "message", "status", "utc"])
    if os.path.exists(CLONE):
        shutil.rmtree(CLONE)
    os.makedirs(CLONE)
    clones = {}
    for n in DRILLS:
        r = os.path.join(CLONE, n)
        subprocess.run(["git", "clone", "-q", "--branch", "metrix-e2", L.REPO + "/metrix/e2/reports/ruling/drills/%s.bundle"
                        % n, r], check=True)
        clones[n] = os.path.join(r, "metrix", "e2")
        print("  fresh clone %s HEAD %s" % (r, L.git(r, "rev-parse", "HEAD").decode().strip()))
    er = L.load(glob.glob(clones["st10_d1"] + "/results/experiment_record_steps10-12_*.json")[0])["template"]
    cmp("st10_d1 steps 10-12 Actual.test_files_present", er["Actual"]["test_files_present"], [])
    cmp("st10_d1 steps 10-12 Actual.test_begun", er["Actual"]["test_begun"], False)
    for n in DRILLS:
        tracked = L.git(os.path.join(CLONE, n), "ls-files").decode().split("\n")
        cmp("%s clone: tracked files named like a TEST file" % n,
            [x for x in tracked if os.path.basename(x) in TEST_NAMES], [])

    print("\nC2. the smoke's TEST-generator refusal path")
    staged = L.git(L.REPO, "show", ":" + SMOKE_REPORT)
    with open(os.path.join(L.REPO, SMOKE_REPORT), "rb") as f:
        wt = f.read()
    cmp("%s working tree = staged blob" % SMOKE_REPORT, L.sha_bytes(wt), L.sha_bytes(staged))
    with open(clones["normal"] + "/smoke/smoke_report.json", "rb") as f:
        cl = f.read()
    cmp("%s = normal clone smoke/smoke_report.json (sha256)" % SMOKE_REPORT, L.sha_bytes(cl), L.sha_bytes(staged))
    rep = json.loads(staged.decode("utf-8"))
    rf = rep["refusals"]
    refusal_checks("reports/ruling/smoke_report.json", rf["test_generator"], rf.get("test_evaluate_command"))
    cmp("smoke_report test_files_under_work", rf.get("test_files_under_work"), [])
    ner = L.load(glob.glob(clones["normal"] + "/results/experiment_record_steps10-12_*.json")[0])["template"]
    sr = ner["Actual"].get("smoke_refusals") or {}
    cmp("normal steps 10-12 Actual.smoke_refusals.test_generator = the smoke report's",
        sr.get("test_generator"), rf["test_generator"])
    refusal_checks("normal steps 10-12 Actual.smoke_refusals", sr.get("test_generator") or {},
                   sr.get("test_evaluate_command"))

    print("\nC3. no MMLU test parquet; no weight file in the inputs")
    inp = S + "/inputs"
    pq = sh("find %s -name '*.parquet' -print" % inp)
    cmp("parquet files in the inputs", sorted(pq),
        sorted([inp + "/d2_source/all/validation-00000-of-00001.parquet",
                inp + "/anchor_source/data/sample-100BT/train/shard_00000.parquet"]))
    cmp("a parquet path with 'test' in the inputs", [x for x in pq if "test" in x.lower()], [])
    allpq = sh("find / -xdev \\( -path /proc -o -path /sys \\) -prune -o -name '*.parquet' -print 2>/dev/null "
               "| grep -v site-packages")
    cmp("parquet files on this file system outside site-packages = the two inputs", sorted(allpq), sorted(pq))
    w = sh("find %s \\( -name '*.safetensors' -o -name '*.bin' -o -name '*.pt' -o -name '*.pth' -o -name '*.gguf' \\) "
           "-print" % inp)
    cmp("model weight files in the inputs", w, [])
    sh("ls -la %s/qwen_model" % inp)

    print("\nC4. the normal drill's TEST-stage records are SMOKE / SYNTHETIC")
    nr = clones["normal"] + "/results"
    files = [nr + "/st10_record.json", nr + "/test_evaluation_result.json"] + sorted(glob.glob(nr + "/test_details/*.json"))
    bad = []
    for f in files:
        o = L.load(f)
        if not (str(o.get("label", "")).startswith("SMOKE") and str(o.get("synthetic", "")).startswith("SYNTHETIC")):
            bad.append(os.path.basename(f))
    cmp("records (st10, TEST result, %d test_details) without SMOKE label and SYNTHETIC note" % (len(files) - 2), bad, [])
    st10 = L.load(nr + "/st10_record.json")
    print("    normal st10 synthetic note: %r" % st10["synthetic"][:160])

    print("\nchecks %d, mismatches %d" % (N[0], len(FAILS)))
    print("ITEM C RESULT:", "ALL EQUAL" if not FAILS else "MISMATCHES: %s" % FAILS)


if __name__ == "__main__":
    main()
