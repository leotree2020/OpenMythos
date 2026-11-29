# ic_r2_0 (review object; item 4, static part): the staged tree is the review tree; the round-2 diff is exactly the 5
# files named in the call; the review inputs equal the auditor's own diffs; everything the round-1 items 1-5 rest on
# (src/, the other tests, the frozen files, the root .gitignore, the subagent files) is byte-identical between the
# round-1 tree and the round-2 tree; the only code change is one appended test plus one docstring sentence; the new
# metrix/e1-v1/.gitignore holds exactly one pattern line; the claims of t4_wc1_round1_fix.txt Part A re-done with the
# auditor's own git command. Read-only git on the real repository (GIT_OPTIONAL_LOCKS=0).
import ast
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ic_r2_lib as R2  # noqa: E402
L = R2.L

c = L.Checker()
T1, T2 = R2.ROUND1_TREE, L.TREE
L.out("review tree %s (round 1: %s), HEAD %s" % (T2, T1, R2.HEAD_FULL))
c(L.git("write-tree").decode().strip() == T2, "git write-tree of the real repository's index = %s" % T2)
c(L.git("rev-parse", "HEAD").decode().strip() == R2.HEAD_FULL, "HEAD = %s" % R2.HEAD_FULL)
c(L.git("diff", "--name-only").decode() == "", "working tree = index for every tracked path (git diff --name-only empty)")
st = L.git("status", "--porcelain", "--untracked-files=normal").decode().splitlines()
unt = [ln[3:] for ln in st if ln.startswith("?? ")]
L.out("untracked entries before the round-2 scripts write anything else: %d" % len(unt))
c(all(u.startswith(L.P + "audit/") or u.startswith(L.P + "reviews/") for u in unt),
  "untracked entries are only under metrix/e1-v1/audit/ and metrix/e1-v1/reviews/")

L.out("== the round-2 diff (round-1 tree -> round-2 tree)")
ns = L.git("diff-tree", "-r", "--name-status", T1, T2).decode().splitlines()
for ln in ns:
    L.out("  " + ln)
want = ["A\tmetrix/e1-v1/.gitignore", "M\tmetrix/e1-v1/reports/impl/PROVENANCE.md",
        "M\tmetrix/e1-v1/reports/impl/c/provenance_check.txt", "A\tmetrix/e1-v1/reports/impl/c/t4_wc1_round1_fix.txt",
        "M\tmetrix/e1-v1/tests/test_termination.py"]
c(ns == want, "exactly the 5 files of the call: new .gitignore, tests/test_termination.py, PROVENANCE.md, "
              "provenance_check.txt, new t4_wc1_round1_fix.txt")
mine = L.git("diff", T1, T2)
given = open(os.path.join(R2.REVIEWS, "review_input_round2_vs_round1.diff"), "rb").read()
L.out("  own `git diff %s %s`: %d bytes sha256 %s; review_input_round2_vs_round1.diff: %d bytes sha256 %s" % (
    T1[:8], T2[:8], len(mine), L.sha(mine), len(given), L.sha(given)))
c(mine == given, "review_input_round2_vs_round1.diff is byte-identical to the auditor's own diff")
mine2 = L.git("diff", "--cached", "HEAD", "--", L.P + "src", L.P + "tests", L.P + "reports/impl/PROVENANCE.md",
              L.P + ".gitignore")
given2 = open(os.path.join(R2.REVIEWS, "review_input_round2_code.diff"), "rb").read()
L.out("  own `git diff --cached HEAD -- src tests PROVENANCE.md .gitignore`: %d bytes sha256 %s; "
      "review_input_round2_code.diff: %d bytes sha256 %s" % (len(mine2), L.sha(mine2), len(given2), L.sha(given2)))
c(mine2 == given2, "review_input_round2_code.diff is byte-identical to the auditor's own diff")
files = [p for p in L.git("ls-tree", "-r", "--name-only", T2, "--", L.P).decode().split("\n") if p]
expect = sorted(p for p in files if not p.startswith(L.P + "reviews/") and not p.startswith(L.P + "audit/stdout/"))
listing = open(os.path.join(R2.REVIEWS, "tree_round2.txt"), encoding="utf-8").read().split("\n")
listing = sorted(x for x in listing if x)
L.out("  tree_round2.txt: %d paths; review tree under metrix/e1-v1/ without reviews/, audit/stdout/: %d" % (
    len(listing), len(expect)))
c(listing == expect, "tree_round2.txt lists exactly the review tree's files under metrix/e1-v1/ other than reviews/ "
                     "and audit/stdout/")

L.out("== what the round-1 items 1-5 rest on is unchanged")


def lstree(tree, path):
    out = {}
    for ln in L.git("ls-tree", "-r", tree, "--", path).decode().split("\n"):
        if ln:
            meta, p = ln.split("\t", 1)
            out[p] = meta.split()[2]
    return out


for path in [L.P + "src/", L.P + "tests/", L.P + "approvals/", L.P + "requirements.lock", L.P + "SUBMISSION_NOTE.md",
             L.P + "tasks/", ".gitignore", ".claude/agents/"] + [L.P + f for f in L.FROZEN_FILES] + [L.P + "PROTOCOL_FROZEN"]:
    a, b = lstree(T1, path), lstree(T2, path)
    diff = sorted(p for p in set(a) | set(b) if a.get(p) != b.get(p))
    allowed = [L.P + "tests/test_termination.py"] if path == L.P + "tests/" else []
    c(diff == allowed and len(a) > 0, "%-40s %4d paths, blobs identical in both trees%s" % (
        path, len(a), " except %s" % allowed if allowed else ""))
c(lstree("HEAD", ".gitignore") == lstree(T2, ".gitignore"), "root .gitignore at HEAD = in the review tree (not touched)")
for f in L.FROZEN_FILES:
    c(L.blob(L.FREEZE, L.P + f) == L.blob(T2, L.P + f), "frozen %s: review tree bytes = freeze commit bytes" % f)

L.out("== tests/test_termination.py: round 1 -> round 2")
s1 = L.blob(T1, L.P + "tests/test_termination.py").decode("utf-8")
s2 = L.blob(T2, L.P + "tests/test_termination.py").decode("utf-8")
m1, m2 = ast.parse(s1), ast.parse(s2)
f1 = {n.name: ast.unparse(n) for n in m1.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
f2 = {n.name: ast.unparse(n) for n in m2.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
other1 = [ast.unparse(n) for n in m1.body[1:] if not isinstance(n, (ast.FunctionDef, ast.ClassDef))]
other2 = [ast.unparse(n) for n in m2.body[1:] if not isinstance(n, (ast.FunctionDef, ast.ClassDef))]
new = sorted(set(f2) - set(f1))
L.out("  functions: round 1 %d, round 2 %d; new %s" % (len(f1), len(f2), new))
c(all(f2.get(k) == v for k, v in f1.items()), "every round-1 test function / fixture is unchanged (ast.unparse equal)")
c(new == ["test_committed_record_paths_are_not_ignored_by_the_repository"], "one new test function")
c(other1 == other2, "module-level statements other than the docstring and the functions are unchanged")
d1, d2 = ast.get_docstring(m1, clean=False), ast.get_docstring(m2, clean=False)
c(d2.replace(" Stage C: the paths of the committed records are not ignored by this repository's .gitignore rules.", "")
  == d1, "the module docstring only gains one sentence")

L.out("== added lines of the round-2 diff in src/ and tests/ that read anything or name TEST")
diff = L.git("diff", "-U0", T1, T2, "--", L.P + "src", L.P + "tests").decode("utf-8")
added = [ln[1:] for ln in diff.splitlines() if ln.startswith("+") and not ln.startswith("+++")]
READS = re.compile(r"open\(|read_bytes|read_text|read_parquet|pyarrow|ParquetFile|load_dataset|parse_jsonl|load_data\(|"
                   r"json\.load\(|iterdir|glob\(|subprocess|cat-file|check_inputs")
TESTREF = re.compile(r"eval_sets|test_source|test-0000|general_test|d2_test|test_qa|TEST_FILES|build_d[12]_test|"
                     r"run_test_part|build_test_qa|split=\"test\"|split == \"test\"|test_details|test_evaluation")
FORBIDDEN = re.compile(r"eval_sets|test_source|test-0000|read_parquet|ParquetFile|load_dataset|pyarrow|\.jsonl")
KNOWN = [("import subprocess", "module import"),
         ('paths += ["%s/test_details/N.json" % res, "%s/test_evaluation_marker.json" % res,',
          "path strings handed to git check-ignore (names only; nothing is opened)"),
         ('r = subprocess.run(["git", "-C", str(fz.repo_root), "check-ignore", "--no-index", "-v", *paths],',
          "git check-ignore on path strings: evaluates .gitignore rules, reads no file content")]
flag = []
for t in added:
    if READS.search(t) or TESTREF.search(t) or FORBIDDEN.search(t):
        hit = [w for needle, w in KNOWN if t.strip() == needle]
        L.out("  %s\n      -> %s" % (t.strip()[:150], hit[0] if hit else "NOT CLASSIFIED"))
        if not hit or FORBIDDEN.search(t):
            flag.append(t)
L.out("  added lines in src/ and tests/: %d (all in tests/test_termination.py: %s)" % (
    len(added), "+++ b/metrix/e1-v1/src" not in diff))
c("+++ b/metrix/e1-v1/src" not in diff, "no line of src/ changed in round 2")
c(not flag, "every added read / TEST name classified; none opens a TEST source, TEST rows or any .jsonl")

L.out("== the new metrix/e1-v1/.gitignore")
gi = L.blob(T2, L.P + ".gitignore")
L.out("  %d bytes, sha256 %s, blob %s" % (len(gi), L.sha(gi), L.git("rev-parse", "%s:%s.gitignore" % (T2, L.P)).decode().strip()))
lines = gi.decode("utf-8").split("\n")
for i, ln in enumerate(lines[:-1], 1):
    L.out("  %d: %r" % (i, ln))
c(gi.endswith(b"\n") and b"\r" not in gi and lines[-1] == "", "LF line endings, final newline, no CR")
pat = [ln for ln in lines if ln.strip() and not ln.startswith("#")]
c(pat == ["!results/runs/"], "exactly one pattern line: '!results/runs/' (all others are comments): %s" % pat)
c(all(ln == ln.rstrip() for ln in lines), "no trailing whitespace on any line")
wt = open(os.path.join(L.REPO, L.P + ".gitignore"), "rb").read()
c(wt == gi, "working-tree metrix/e1-v1/.gitignore = the staged blob")

L.out("== PROVENANCE.md, provenance_check.txt, t4_wc1_round1_fix.txt")
dp = L.git("diff", "-U0", T1, T2, "--", L.P + "reports/impl/PROVENANCE.md").decode("utf-8").splitlines()
add = [x for x in dp if x.startswith("+") and not x.startswith("+++")]
rem = [x for x in dp if x.startswith("-") and not x.startswith("---")]
L.out("  PROVENANCE.md: +%d -%d: %s" % (len(add), len(rem), add[0][:120] if add else ""))
c(len(add) == 1 and not rem and add[0].startswith("+| `.gitignore` | — | — | 新写 |"),
  "PROVENANCE.md gains one row: .gitignore, no source, 新写")
dc = L.git("diff", "-U0", T1, T2, "--", L.P + "reports/impl/c/provenance_check.txt").decode("utf-8").splitlines()
addc = [x for x in dc if x.startswith("+") and not x.startswith("+++")]
remc = [x for x in dc if x.startswith("-") and not x.startswith("---")]
c(len(addc) == 2 and not remc and "exists .gitignore" in addc[0] and "new file has no source: .gitignore" in addc[1],
  "provenance_check.txt gains the two checks of the new file (exists; no source)")
t4 = L.blob(T2, L.P + "reports/impl/c/t4_wc1_round1_fix.txt").decode("utf-8")
c("$ git check-ignore -v --no-index metrix/e1-v1/results/runs/F-seed101.json\nexit=1" in t4,
  "t4 Part A records `git check-ignore -v --no-index .../runs/F-seed101.json` -> exit=1")
r = L.subprocess.run([L.REAL_GIT, "-C", L.REPO, "check-ignore", "-v", "--no-index", L.P + "results/runs/F-seed101.json"],
                     capture_output=True, text=True, env=L.ENV_RO)
L.out("  own run of the same command: exit %d, stdout %r, stderr %r" % (r.returncode, r.stdout, r.stderr))
c(r.returncode == 1 and r.stdout == "", "the auditor's own run of that command: exit 1, no output (not ignored)")
c("268 passed" in t4 and "1 failed, 9 deselected" in t4 and "1 passed, 9 deselected" in t4,
  "t4 records: new test fails without the file, passes with it; whole suite 268 passed (Executor's record; not re-run "
  "by the auditor, whose own evidence is ic_r2_1 to ic_r2_3)")
sys.exit(c.result())
