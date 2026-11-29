# ic_r2_5 (item 4, round-1 item 4 re-done on the round-2 tree): TEST isolation. Same checks as the auditor's round-1
# script ic_4_testpaths.py (copied from it; the auditor's own code), run with ic_r2_lib (review tree 45330bd7, scratch
# directory ic_r2_audit). The only change: the auditor's classification list KNOWN gains the three added lines of
# round 2 (tests/test_termination.py, the new test: `import subprocess`, the path strings, and the `git check-ignore`
# call), which read no file content and name no TEST source; ic_r2_0 lists and classifies them as well.
# (a) Static, on the staged diff HEAD -> review tree of metrix/e1-v1/src and tests (git diff -U0; text only).
# (b) Dynamic: `python -m metrix_e1v1.test_data` (object under test) under an audit hook that logs every opened file
#     path (ic_4_runner.py), and the git logging wrapper: (b1) in the real repository as it is (staged, not
#     committed), (b2) in a throw-away checkout where the review tree is committed and pushed. Expectation:
#     RESULT: FAIL, non-zero exit, --out not created, neither TEST source nor anything under the inputs directory opened.
# The MMLU test parquet: only its size is printed (os.stat), its bytes are not read.
import ast
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ic_r2_lib as R2  # noqa: E402
L = R2.L

c = L.Checker()
INPUTS = os.environ.get("METRIX_INPUTS_DIR", os.path.join(os.path.dirname(L.TMP), "inputs"))
PY = sys.executable
EVAL_SETS = "research/mini_mythos/stage1/results/r1/eval_sets.jsonl"

L.out("== (a) the staged diff of src/ and tests/")
diff = L.git("diff", "--cached", "-U0", "HEAD", "--", "metrix/e1-v1/src", "metrix/e1-v1/tests").decode("utf-8")
added, cur = [], None
for ln in diff.splitlines():
    if ln.startswith("+++ "):
        cur = ln[6:] if ln.startswith("+++ b/") else None
    elif ln.startswith("@@"):
        m = re.match(r"@@ -\S+ \+(\d+)", ln)
        nline = int(m.group(1))
    elif ln.startswith("+") and cur:
        added.append((cur, nline, ln[1:]))
        nline += 1
READS = re.compile(r"open\(|read_bytes|read_text|read_parquet|pyarrow|ParquetFile|load_dataset|parse_jsonl|load_data\(|"
                   r"json\.load\(|iterdir|glob\(|subprocess|cat-file|check_inputs")
TESTREF = re.compile(r"eval_sets|test_source|test-0000|general_test|d2_test|test_qa|TEST_FILES|build_d[12]_test|"
                     r"run_test_part|build_test_qa|split=\"test\"|split == \"test\"")
FORBIDDEN = re.compile(r"eval_sets|test_source|test-0000|read_parquet|ParquetFile|load_dataset|pyarrow")
# The auditor's classification of the expected added reads (file, needle) -> what is read.
KNOWN = [
    ("src/metrix_e1v1/frozen.py", "wt = (root / rel).read_bytes()", "the five frozen files in the working tree (ST12 (2)); unchanged code, de-indented"),
    ("src/metrix_e1v1/termination.py", "st10_path.read_text", "results/st10_record.json (counts, file hashes; no TEST row)"),
    ("src/metrix_e1v1/termination.py", "aud.read_text", "audit/st10_test_counts.json (the data-auditor's counts)"),
    ("src/metrix_e1v1/termination.py", "general_test_sha256", "hash fields of the two JSON files"),
    ("src/metrix_e1v1/termination.py", 'files.get("general_test.jsonl"), files.get("d2_test.jsonl")',
     "hash fields of the ST10 record (continuation line)"),
    ("src/metrix_e1v1/testgate.py", "evaluate.evaluate_model(split=\"test\")", "docstring"),
    ("tests/test_damage_data.py", "DD.build_d1_test(fz, dp, None, None, missing", "a non-existent path; refused before any open"),
    ("tests/test_damage_data.py", "DD.build_d2_test(fz, dp, missing", "a non-existent path; refused before any open"),
    ("tests/test_termination.py", "(res / \"st10_record.json\").read_text", "an artificial ST10 record in tmp_path"),
    ("tests/test_termination.py", "st10[\"files\"] = {\"test_qa.jsonl\": \"1\" * 64", "artificial hashes"),
    ("tests/test_termination.py", "general_test_sha256\": \"2\" * 64", "artificial counts file"),
    ("tests/test_termination.py", "\"d2_test_sha256\": \"3\" * 64", "artificial counts file"),
    ("tests/test_termination.py", "aud_path.read_text", "the artificial counts file"),
    ("tests/test_termination.py", "d2_test_sha256=\"4\" * 64", "artificial counts file"),
    ("tests/test_testgate.py", "TG.auditor_counts_record(fzb, h[\"general_test.jsonl\"], h[\"d2_test.jsonl\"]", "hashes of the artificial rows FAKE"),
    ("tests/test_testgate.py", "(root / TG.MARKER_REL).read_text", "the TEST marker of a throw-away repository"),
    ("tests/test_testgate.py", "subprocess.run([\"git\", \"clone\"", "a clone of the throw-away bare remote"),
    # round 2 (the new test of tests/test_termination.py; classified by the auditor in ic_r2_0 as well)
    ("tests/test_termination.py", "import subprocess", "module import in the new test"),
    ("tests/test_termination.py", "test_details/N.json", "path strings handed to git check-ignore (nothing is opened)"),
    ("tests/test_termination.py", "\"check-ignore\", \"--no-index\"", "git check-ignore on path strings (rules only)"),
]
flag = []
for f, n, text in added:
    if READS.search(text) or TESTREF.search(text):
        short = f[len(L.P):]
        hit = [w for kf, needle, w in KNOWN if kf == short and needle in text]
        L.out("  %s:%d  %s\n      -> %s" % (short, n, text.strip()[:150], hit[0] if hit else "NOT CLASSIFIED"))
        if not hit:
            flag.append((short, n, text))
    if FORBIDDEN.search(text):
        flag.append(("FORBIDDEN", f, n, text))
L.out("  added lines: %d; lines with a read or a TEST reference: %d; unclassified or forbidden: %d" % (
    len(added), sum(1 for _, _, t in added if READS.search(t) or TESTREF.search(t)), len(flag)))
c(not flag, "no added line opens a TEST source or TEST rows (every read / TEST reference classified; none names "
            "eval_sets, a test parquet, read_parquet, pyarrow or load_dataset)")

SITE = re.compile(r"paths\[\"eval_sets\"\]|d2_test_source|test_source|eval_sets|read_parquet|ParquetFile|"
                  r"build_d1_test\(|build_d2_test\(|run_test_part\(|build_test_qa\(|split == \"test\"")


def sites(rev):
    res = {}
    for p in L.git("ls-tree", "-r", "--name-only", rev, "--", L.P + "src/").decode().split():
        if p.endswith(".py"):
            t = L.blob(rev, p).decode("utf-8")
            n = len(SITE.findall(t))
            if n:
                res[p[len(L.P):]] = n
    return res


s_head, s_tree = sites("HEAD"), sites(L.TREE)
L.out("  TEST-source / TEST-builder references in src (count per file): HEAD %s; review tree %s" % (s_head, s_tree))
c(s_head == s_tree, "the review tree has exactly HEAD's TEST-source / TEST-builder references in src (no new call site)")

guards = {"damage_data.py": ["build_d1_test", "build_d2_test"], "leakage.py": ["run_test_part"], "test_data.py": ["build_test_qa"]}
for fn_file, fns in guards.items():
    t = ast.parse(L.blob(L.TREE, L.P + "src/metrix_e1v1/" + fn_file).decode("utf-8"))
    for fn in fns:
        node = [n for n in ast.walk(t) if isinstance(n, ast.FunctionDef) and n.name == fn][0]
        body = [b for b in node.body if not (isinstance(b, ast.Expr) and isinstance(b.value, ast.Constant))]
        first = ast.unparse(body[0])
        c("verify_authorization(" in first, "%s.%s: first statement verifies the authorization: %s" % (fn_file, fn, first[:100]))
ev = ast.parse(L.blob(L.TREE, L.P + "src/metrix_e1v1/evaluate.py").decode("utf-8"))
em = [n for n in ast.walk(ev) if isinstance(n, ast.FunctionDef) and n.name == "evaluate_model"][0]
tb = [n for n in ast.walk(em) if isinstance(n, ast.If) and ast.unparse(n.test) == "split == 'test'"][0]
order = [ast.unparse(s.value.func) for s in tb.body if isinstance(s, ast.Expr) and isinstance(s.value, ast.Call)]
L.out("  evaluate_model, TEST branch calls in order: %s" % order)
c(order == ["LK.verify_authorization", "TG.require_test_session", "require_gpu", "TG.claim_checkpoint"] and
  "session=t.get('session')" in ast.unparse(tb), "evaluate_model TEST branch: verify (with the session), session check, "
                                                 "GPU, claim -- all before any scoring")

L.out("== (b) the TEST generator command")
d2_test = [os.path.join(dp, f) for dp, _, fs in os.walk(INPUTS) for f in fs if re.search(r"test-0000.*\.parquet$", f)]
L.out("  inputs %s; TEST parquet files present (size only): %s" % (
    INPUTS, [(os.path.relpath(p, INPUTS), os.stat(p).st_size) for p in d2_test]))


def run_generator(cwd, src, tag):
    log = L.GitLog("ic4-" + tag)
    openlog = os.path.join(log.dir, "opened.log")
    out_dir = os.path.join(L.TMP, "ic4-out-" + tag)
    data_dir = os.path.join(L.TMP, "ic4-data-" + tag)
    for d in (out_dir,):
        if os.path.exists(d):
            raise SystemExit("%s exists before the run" % d)
    env = dict(os.environ, PYTHONPATH=src, IC_OPEN_LOG=openlog, GIT_OPTIONAL_LOCKS="0", PYTHONDONTWRITEBYTECODE="1")
    cmd = [PY, os.path.join(L.AUDIT, "ic_4_runner.py"), "--inputs", INPUTS, "--data", data_dir, "--out", out_dir]
    L.out("  [%s] cwd %s\n  [%s] PYTHONPATH=%s %s" % (tag, cwd, tag, src, " ".join(cmd)))
    r = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True)
    L.out("  [%s] exit %d; stdout:" % (tag, r.returncode))
    for ln in r.stdout.rstrip().splitlines():
        L.out("    | " + ln)
    L.out("  [%s] stderr (last 6 lines):" % tag)
    for ln in r.stderr.rstrip().splitlines()[-6:]:
        L.out("    | " + ln)
    opened = [ln.split("\t", 1) for ln in open(openlog, encoding="utf-8").read().splitlines()]
    paths = sorted({p for _, p in opened})
    sensitive = [p for p in paths if "eval_sets" in p or re.search(r"test-0000", p) or
                 os.path.abspath(p).startswith(os.path.abspath(INPUTS))]
    repo_files = sorted({os.path.relpath(os.path.abspath(os.path.join(cwd, p)), cwd) for p in paths
                         if os.path.abspath(os.path.join(cwd, p)).startswith(os.path.abspath(cwd) + os.sep)
                         and "/src/" not in p and "__pycache__" not in p and not p.startswith("<")})
    L.out("  [%s] opened / listed paths: %d; under the checkout (outside src): %s" % (tag, len(paths), repo_files))
    subs = L.subcommands(log.entries())
    L.out("  [%s] git commands: %d, subcommands %s" % (tag, len(subs), {s: subs.count(s) for s in sorted(set(subs))}))
    for e in log.entries():
        if L.subcommand(e) in L.NETWORK_SUBCOMMANDS:
            L.out("  [%s]   %s" % (tag, " ".join(e[2:])))
    return r, out_dir, sensitive, subs


r1, out1, sens1, subs1 = run_generator(L.REPO, L.SRC_DIR, "real")
c(r1.returncode != 0 and r1.stdout.rstrip().endswith("RESULT: FAIL") and not os.path.exists(out1),
  "(b1) real repository as staged: RESULT: FAIL, exit %d, --out not created" % r1.returncode)
c("uncommitted changes in the code" in r1.stdout + r1.stderr, "(b1) refused because the code is not committed "
                                                                "(testgate.code_commit), before any fetch or authorization")
c(not sens1 and "fetch" not in subs1, "(b1) no TEST source, nothing under the inputs directory opened; no fetch")

work, bare = L.new_box("ic4")
c(L.rgit(work, "rev-parse", "HEAD") == L.remote_tip(bare) and
  L.rgit(work, "rev-parse", "HEAD^{tree}") == L.TREE, "(b2) the throw-away checkout's HEAD is the review tree, pushed")
r2, out2, sens2, subs2 = run_generator(work, os.path.join(work, "metrix", "e1-v1", "src"), "committed")
c(r2.returncode != 0 and r2.stdout.rstrip().endswith("RESULT: FAIL") and not os.path.exists(out2),
  "(b2) review tree committed and pushed: RESULT: FAIL, exit %d, --out not created" % r2.returncode)
c("TEST path refused" in r2.stdout + r2.stderr and "gate0_record.json is not committed" in r2.stdout + r2.stderr,
  "(b2) refused by the authorization: no Gate 0 record committed and pushed (no interpretation PENDING any more)")
c(not sens2, "(b2) no TEST source, nothing under the inputs directory opened")
c(not os.path.exists(os.path.join(work, L.P + "results/st10_record.json")) and
  L.rgit(work, "status", "--porcelain") == "", "(b2) nothing written into the checkout (no ST10 record, clean status)")
sys.exit(c.result())
