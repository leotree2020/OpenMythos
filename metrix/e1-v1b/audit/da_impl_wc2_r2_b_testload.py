"""data-auditor, implementation work commit 2, round 2, part B: the ST10 record's test_load_precheck (V1B-I19).

B1  The layout the formal path writes, read off the source text of the audited tree TREE (git cat-file; nothing
    imported or run): evaluate.py BATCH_SIZE, part_batch_sizes, TEST_LOAD_PARTS, TEST_LOAD_RATIO, test_load_check
    (keys of each part, the expression of "over"); test_data.test_load_values (top-level keys, ratio = str(ratio));
    test_data.generate_test passes it to testgate.write_st10_record; testgate.st10_record stores it as
    "test_load_precheck"; json.dumps(sort_keys=True). These are compared with the auditor's expectation in
    da_impl_wc2_r2_lib.py (TEST_LOAD_*), which the drill check da_impl_wc2_r2_term.py uses. Then the value in a fresh
    clone of the normal drill bundle is checked against that layout: three parts, the keys and types of each part,
    batch_size == part_batch_sizes(BATCH_SIZE)[part], over == (TEST > 3/2 x DEV) as a JSON boolean, ratio "3/2"; the
    synthetic writer (synthetic.synthetic_test_load) is read too.
B2  Planted errors (on copies of the clone under /tmp): the field removed, set to null, a part missing, "over" not a
    boolean (0 and "false"), and further: over inconsistent with DEV / TEST, a wrong batch size, ratio "1.5", a
    negative DEV, a float TEST, an extra key in a part. Each change is committed in the copy and the copy's
    origin/<branch> ref moved to it, so (i) holds and the conclusion of the auditor's termination check reflects the
    planted change only. Expected: FAIL, with a MISSING or MISMATCH line naming test_load_precheck.
B3  Read only: the Executor's termination.py / record.py of TREE, their judgement in the cases of B2 (from the code
    text), the new test tests/test_termination.py::test_14_..., and reports/impl/wc2_fix_r1_tests_on_old_code.txt
    (the sha256 of the files it ran against the blobs of the round-1 tree and of TREE).
data-auditor; independent; standard library only; CPU only; no TEST data (the drill's TEST-stage values are synthetic)."""
import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from fractions import Fraction

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from da_impl_wc2_r2_lib import (header, fresh_clone, git_blob, sha, E, TREE, R1_TREE, BRANCH, TEST_LOAD_PARTS,  # noqa: E402
                                TEST_LOAD_PART_KEYS, TEST_LOAD_BATCH, TEST_LOAD_RATIO, TEST_LOAD_RATIO_STR)
from da_impl_wc2_r2_term import termination_check  # noqa: E402

header("da_impl_wc2_r2_b_testload.py")
PROBLEMS = []
N = [0]


def ok(cond, msg):
    N[0] += 1
    print(("  OK    " if cond else "  FAIL  ") + msg)
    if not cond:
        PROBLEMS.append(msg)
    return cond


def src(rel, tree=TREE):
    return git_blob(tree, E + "src/metrix_e1v1b/" + rel).decode("utf-8")


def func(text, name):
    m = re.search(r"^def %s\(.*?(?=^def |^class |^# -{10}|^[A-Z_]+ = |\Z)" % re.escape(name), text, flags=re.S | re.M)
    return m.group(0) if m else ""


def excerpt(label, text):
    print("  --- %s ---" % label)
    for ln in text.rstrip("\n").split("\n"):
        print("  | " + ln)


# ============================================================================================ B1
print("== B1 (a): the formal layout from the source text of tree %s ==" % TREE)
ev = src("evaluate.py")
td = src("test_data.py")
tg = src("testgate.py")
sy = src("synthetic.py")
bs_line = re.findall(r"^BATCH_SIZE = (\d+)\b", ev, flags=re.M)
pbs = func(ev, "part_batch_sizes")
tlc = func(ev, "test_load_check")
tlv = func(td, "test_load_values")
gen = func(td, "generate_test")
st10 = func(tg, "st10_record")
w10 = func(tg, "write_st10_record")
stl = func(sy, "synthetic_test_load")
tstage = func(sy, "test_stage")
for lab, t in (("evaluate.part_batch_sizes", pbs), ("evaluate.test_load_check", tlc), ("test_data.test_load_values", tlv),
               ("testgate.st10_record", st10), ("testgate.write_st10_record", w10), ("synthetic.synthetic_test_load", stl)):
    excerpt(lab, t)
ok(bs_line == ["64"], "evaluate.BATCH_SIZE = %s" % bs_line)
ret = re.findall(r'return \{"qa": batch_size, "cb": batch_size, "d1": max\(1, batch_size // 4\), "d2": max\(1, batch_size // 2\),', pbs)
ok(len(ret) == 1, "part_batch_sizes: qa batch_size, d1 max(1, batch_size // 4), d2 max(1, batch_size // 2)")
b = int(bs_line[0]) if bs_line else None
exp_bs = {"qa": b, "d1": max(1, b // 4), "d2": max(1, b // 2)} if b else None
ok(exp_bs == TEST_LOAD_BATCH, "batch sizes from the source %s == auditor's TEST_LOAD_BATCH %s" % (exp_bs, TEST_LOAD_BATCH))
tp = re.findall(r'^TEST_LOAD_PARTS = \(("qa", "d1", "d2")\)$', ev, flags=re.M)
ok(len(tp) == 1 and TEST_LOAD_PARTS == ("qa", "d1", "d2"), "evaluate.TEST_LOAD_PARTS = (%s) == auditor's %s" % (
    tp[0] if tp else None, TEST_LOAD_PARTS))
tr = re.findall(r"^TEST_LOAD_RATIO = Fraction\((\d+), (\d+)\)$", ev, flags=re.M)
ok(len(tr) == 1 and Fraction(int(tr[0][0]), int(tr[0][1])) == TEST_LOAD_RATIO,
   "evaluate.TEST_LOAD_RATIO = Fraction%s == auditor's %s" % (tr[0] if tr else None, TEST_LOAD_RATIO))
ok(str(Fraction(3, 2)) == TEST_LOAD_RATIO_STR == "3/2", "str(Fraction(3, 2)) = %r (test_load_values: str(E.TEST_LOAD_RATIO))"
   % str(Fraction(3, 2)))
part_dict = re.findall(r'out\[part\] = \{"batch_size": bs\[part\], "dev": dev, "test": test, "over": test > TEST_LOAD_RATIO \* dev\}', tlc)
ok(len(part_dict) == 1, "test_load_check: out[part] = {batch_size: bs[part], dev, test, over: test > TEST_LOAD_RATIO * dev}")
ok(sorted(["batch_size", "dev", "test", "over"]) == sorted(TEST_LOAD_PART_KEYS), "part keys == auditor's %s" % (TEST_LOAD_PART_KEYS,))
ok("for part in TEST_LOAD_PARTS:" in tlc and "bs = part_batch_sizes(batch_size)" in tlc and "batch_size=BATCH_SIZE" in tlc,
   "test_load_check loops over TEST_LOAD_PARTS with part_batch_sizes(batch_size), default BATCH_SIZE")
ok("batch_token_load(" in tlc and "return max((len(c) * max(len(s) for s in c) for c in _chunks(list(seqs), batch_size)), default=0)"
   in func(ev, "batch_token_load"), "dev / test = batch_token_load: max over batches of len(batch) x longest sequence "
   "(Python int, >= 0)")
tlv_ret = re.findall(r'return \{"parts": load, "ratio": str\(E\.TEST_LOAD_RATIO\),\s*"note":', tlv)
ok(len(tlv_ret) == 1 and "load = E.test_load_check(tok, rows, C.load(fz).evaluation)" in tlv,
   "test_data.test_load_values returns {parts: test_load_check(...), ratio: str(TEST_LOAD_RATIO), note}")
ok("load = test_load_values(fz, tok, a.data, {" in gen and "TG.write_st10_record(fz, auth, report, blobs, exclusions, root, load)" in gen,
   "test_data.generate_test passes the values to testgate.write_st10_record")
ok('"test_load_precheck": test_load}' in st10, "testgate.st10_record stores them as \"test_load_precheck\"")
ok("rec = st10_record(fz, authorization, report, test_files, exclusions, repo_root, test_load)" in w10
   and "json.dumps(rec, ensure_ascii=False, indent=1, sort_keys=True)" in w10,
   "write_st10_record writes st10_record(...) with json.dumps(sort_keys=True): over is a JSON boolean")
calls = re.findall(r"write_st10_record\(", "\n".join(src(f) for f in ("test_data.py", "testgate.py", "pipeline.py", "synthetic.py")))
print("  calls / definitions of write_st10_record in test_data, testgate, pipeline, synthetic: %d (1 definition + 1 call expected)"
      % len(calls))
ok(len(calls) == 2, "write_st10_record has one caller (test_data.generate_test), which passes the values")
print()
print("== B1 (b): the synthetic writer (smoke) ==")
ok("bs = E.part_batch_sizes(E.BATCH_SIZE)" in stl and "for part in E.TEST_LOAD_PARTS:" in stl
   and 'parts[part] = {"batch_size": bs[part], "dev": dev, "test": test, "over": test > E.TEST_LOAD_RATIO * dev}' in stl
   and 'return {"parts": parts, "ratio": str(E.TEST_LOAD_RATIO), "synthetic": SYNTHETIC_NOTE,' in stl,
   "synthetic_test_load: same part layout and ratio as test_load_check / test_load_values")
ok("test = r.randrange(dev // 2, dev + 1)" in stl, "synthetic TEST <= DEV, so over is False")
ok('"test_load_precheck": synthetic_test_load()})]' in tstage, "synthetic.test_stage writes it into the smoke's ST10 record")
print("  NOTE  top-level keys: formal {parts, ratio, note}; synthetic {parts, ratio, synthetic, note} (the extra 'synthetic' "
      "marker as in the other synthetic records)")
print()

print("== B1 (c): the value in a fresh clone of the normal drill bundle ==")
root, bhead, info = fresh_clone("normal")
s10p = os.path.join(root, E + "results/st10_record.json")
raw = open(s10p, encoding="utf-8").read()
rec = json.loads(raw)
tl = rec.get("test_load_precheck")
print("  results/st10_record.json test_load_precheck (raw JSON):")
m = re.search(r'\n "test_load_precheck": (\{.*?\n \})', raw, flags=re.S)
print("    " + (m.group(1).replace("\n", "\n    ") if m else "<not found>"))
ok(isinstance(tl, dict), "test_load_precheck is an object")
ok(isinstance(tl, dict) and sorted(tl.get("parts", {})) == sorted(TEST_LOAD_PARTS), "parts: %s" % (
    sorted(tl.get("parts", {})) if isinstance(tl, dict) else None))
for p in TEST_LOAD_PARTS:
    x = tl["parts"][p]
    ok(sorted(x) == sorted(TEST_LOAD_PART_KEYS), "%s: keys %s" % (p, sorted(x)))
    ok(type(x["batch_size"]) is int and x["batch_size"] == TEST_LOAD_BATCH[p],
       "%s: batch_size %r == part_batch_sizes(64)[%s] = %d" % (p, x["batch_size"], p, TEST_LOAD_BATCH[p]))
    ok(all(type(x[k]) is int and x[k] >= 0 for k in ("dev", "test")), "%s: dev %r, test %r integers >= 0" % (p, x["dev"], x["test"]))
    want = Fraction(x["test"]) > TEST_LOAD_RATIO * x["dev"]
    ok(type(x["over"]) is bool and x["over"] == want, "%s: over %r == (test %d > 3/2 x dev %d = %s) -> %s" % (
        p, x["over"], x["test"], x["dev"], TEST_LOAD_RATIO * x["dev"], want))
    ok(re.search(r'"over": (true|false)', raw) is not None, "%s: over is a JSON boolean literal in the file" % p)
    ok(x["test"] <= x["dev"], "%s: synthetic TEST %d <= DEV %d" % (p, x["test"], x["dev"]))
ok(tl.get("ratio") == "3/2", "ratio %r" % tl.get("ratio"))
print("  top-level keys of test_load_precheck: %s" % sorted(tl))
print()

# ============================================================================================ B2
print("== B2: planted errors in copies of the clone (the auditor's own termination check) ==")


def g(c, *args):
    r = subprocess.run(["git", "-C", c, *args], capture_output=True)
    if r.returncode:
        raise RuntimeError("git %s: %s" % (args, r.stderr.decode()))
    return r.stdout.decode().strip()


def mut_del(t):
    del t["test_load_precheck"]


def mut_null(t):
    t["test_load_precheck"] = None


def mut_part(t):
    del t["test_load_precheck"]["parts"]["d2"]


def mut_over0(t):
    t["test_load_precheck"]["parts"]["qa"]["over"] = 0


def mut_overs(t):
    t["test_load_precheck"]["parts"]["qa"]["over"] = "false"


def mut_overt(t):
    t["test_load_precheck"]["parts"]["d1"]["over"] = True


def mut_bs(t):
    t["test_load_precheck"]["parts"]["d1"]["batch_size"] = 64


def mut_ratio(t):
    t["test_load_precheck"]["ratio"] = "1.5"


def mut_negdev(t):
    t["test_load_precheck"]["parts"]["d2"]["dev"] = -1


def mut_floattest(t):
    t["test_load_precheck"]["parts"]["qa"]["test"] = float(t["test_load_precheck"]["parts"]["qa"]["test"])


def mut_extra(t):
    t["test_load_precheck"]["parts"]["qa"]["seconds"] = 1


def mut_noparts(t):
    t["test_load_precheck"] = {"ratio": "3/2", "note": "x"}


CASES = [
    ("field removed", mut_del, "test_load_precheck", "B3 case 1"),
    ("field null", mut_null, "test_load_precheck", "B3 case 2"),
    ("part d2 missing", mut_part, "parts/d2", "B3 case 3"),
    ("qa over = 0 (not a boolean)", mut_over0, "parts/qa/over", "B3 case 4"),
    ("qa over = \"false\" (string)", mut_overs, "parts/qa/over", "B3 case 4"),
    ("d1 over = true while TEST <= 3/2 x DEV", mut_overt, "parts/d1/over", "extra"),
    ("d1 batch_size 64 (expected 16)", mut_bs, "parts/d1/batch_size", "extra"),
    ("ratio \"1.5\"", mut_ratio, "ratio", "extra"),
    ("d2 dev = -1", mut_negdev, "parts/d2/dev", "extra"),
    ("qa test as a float", mut_floattest, "parts/qa/test", "extra"),
    ("extra key qa/seconds", mut_extra, "parts/qa keys", "extra"),
    ("no parts at all", mut_noparts, "test_load_precheck/parts", "extra"),
]
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    c0, n0 = termination_check(root, "normal", bhead)
print("baseline (unchanged clone): conclusion %s; mismatches %d; missing %d" % (c0, n0["mismatches"], n0["missing"]))
ok(c0 == "PASS" and n0["mismatches"] == 0 and n0["missing"] == 0, "baseline PASS")
RESULTS = {}
for i, (lab, fn, marker, kind) in enumerate(CASES, 1):
    d = tempfile.mkdtemp(prefix="da_impl_wc2_r2_testload_%02d_" % i, dir="/tmp")
    c = os.path.join(d, "clone")
    shutil.copytree(root, c, symlinks=True)
    f = os.path.join(c, E + "results/st10_record.json")
    t = json.load(open(f, encoding="utf-8"))
    fn(t)
    open(f, "w", encoding="utf-8").write(json.dumps(t, ensure_ascii=False, indent=1, sort_keys=True) + "\n")
    g(c, "-c", "user.name=data-auditor", "-c", "user.email=data-auditor@invalid", "commit", "-q", "-am", "planted: " + lab)
    head = g(c, "rev-parse", "HEAD")
    g(c, "update-ref", "refs/remotes/origin/" + BRANCH, head)
    b2 = io.StringIO()
    with contextlib.redirect_stdout(b2), contextlib.redirect_stderr(b2):
        try:
            concl, nums = termination_check(c, "normal", head)
        except Exception as exc:
            concl, nums = "CRASH %s: %s" % (type(exc).__name__, exc), {"bad": [], "missing_list": [], "mismatches": -1, "missing": -1}
    named_mis = [x for x in nums["missing_list"] if "test_load_precheck" in x]
    named_bad = [x for x in nums["bad"] if "test_load" in x]
    hit = [x for x in named_mis + named_bad if marker.split(" ")[0] in x]
    i_ok = "(i): clean True; HEAD == origin/%s True; HEAD == bundle head True -> satisfied" % BRANCH in b2.getvalue()
    verdict = ("missing" if named_mis else "") + ("+" if named_mis and named_bad else "") + ("mismatch" if named_bad else "")
    RESULTS[lab] = (concl, verdict or "not detected")
    print("%2d %-44s -> conclusion %s; (i) satisfied %s; mismatches %d, missing %d; judged as: %s" % (
        i, lab, concl, i_ok, nums["mismatches"], nums["missing"], verdict or "NOT DETECTED"))
    for x in (named_mis[:2] + named_bad[:3]):
        print("     %s" % x[:230])
    ok(concl == "FAIL" and i_ok and bool(hit), "case %d (%s; %s): FAIL with a line naming %r" % (i, lab, kind, marker))
    shutil.rmtree(d)
print()

# ============================================================================================ B3
print("== B3: the Executor's termination.py / record.py of tree %s (read only; not imported, not run) ==" % TREE)
rc = src("record.py")
tm = src("termination.py")
added = re.findall(r'^ADDED_FIELDS = \{RESULTS_REL \+ "/st10_record\.json": \("test_load_precheck",\)\}$', rc, flags=re.M)
ok(len(added) == 1, "record.ADDED_FIELDS = {results/st10_record.json: ('test_load_precheck',)}")
re_ = func(rc, "reported_entries")
excerpt("record.reported_entries", re_)
ok("fields += [x for x in ADDED_FIELDS.get(f, ()) if x not in fields]" in re_,
   "reported_entries appends ADDED_FIELDS to the st10 entry's fields")
tlp = func(rc, "test_load_problems")
excerpt("record.test_load_problems", tlp)
consts = re.findall(r'^TEST_LOAD_(PARTS|KEYS|RATIO) = (.*)$', rc, flags=re.M)
print("  record.py constants: %s" % consts)
ok(dict(consts) == {"PARTS": '("qa", "d1", "d2")', "KEYS": '("batch_size", "dev", "over", "test")', "RATIO": '"3/2"'},
   "record.TEST_LOAD_PARTS / KEYS / RATIO equal the evaluate.py layout")
tpp = func(tm, "test_load_precheck_problems")
excerpt("termination.test_load_precheck_problems", tpp)
ok("problems += test_load_precheck_problems(st10)" in tm and "if st10.is_file():" in tm,
   "termination.check calls test_load_precheck_problems when the ST10 record exists")
ok('problems.append({"value": e["value"], "problem": "%s lacks the fields %s" % (rel, missing)})' in tm
   and "missing = [f for f in fields if not isinstance(obj, dict) or f not in obj]" in tm,
   "termination.check reports reported fields not in the file ('lacks the fields')")
ok('return {"result": ok if not problems else "FAIL", "problems": problems,' in tm,
   "termination.check: any problem -> result FAIL")
print()
print("  The Executor's judgement in each case, read from the code above (not run), against the auditor's (B2):")
EXEC = [
    ("field removed", "FAIL: field check of reported_values, 'results/st10_record.json lacks the fields "
                      "[\\'test_load_precheck\\']' (test_load_precheck_problems returns [] when the key is absent)"),
    ("field null", "FAIL: key present -> field check passes; test_load_problems(None) -> 'is null, not the pre-check values'"),
    ("part d2 missing", "FAIL: test_load_problems -> \"parts ['d1', 'qa'], expected ['qa', 'd1', 'd2']\""),
    ("qa over = 0 (not a boolean)", "FAIL: type(x['over']) is bool is False -> 'part qa: values {...}'"),
    ("qa over = \"false\" (string)", "FAIL: type(x['over']) is bool is False -> 'part qa: values {...}'"),
    ("d1 over = true while TEST <= 3/2 x DEV", "PASS: test_load_problems checks the layout only ('the values themselves are "
                                               "not judged here')"),
    ("d1 batch_size 64 (expected 16)", "PASS: batch_size is only required to be an integer >= 0"),
    ("ratio \"1.5\"", "FAIL: \"ratio '1.5', expected '3/2'\""),
    ("d2 dev = -1", "FAIL: x[n] >= 0 fails -> 'part d2: values {...}'"),
    ("qa test as a float", "FAIL: type(x['test']) is int fails -> 'part qa: values {...}'"),
    ("extra key qa/seconds", "FAIL: sorted(x) != sorted(TEST_LOAD_KEYS) -> 'part qa: keys [...]'"),
    ("no parts at all", "FAIL: parts not a dict -> 'parts None, expected [...]'"),
]
ok("the values themselves are not judged here" in tlp, "test_load_problems states that it does not judge the values")
ok('elif not (all(type(x[n]) is int and x[n] >= 0 for n in ("batch_size", "dev", "test"))' in tlp
   and 'and type(x["over"]) is bool):' in tlp, "test_load_problems: batch_size, dev, test int >= 0; over bool")
ok('if not isinstance(value, dict):' in tlp and '"null" if value is None' in tlp, "test_load_problems: null -> problem")
ok('if not isinstance(parts, dict) or sorted(parts) != sorted(TEST_LOAD_PARTS):' in tlp, "test_load_problems: parts == qa, d1, d2")
ok('if value.get("ratio") != TEST_LOAD_RATIO:' in tlp, "test_load_problems: ratio == '3/2'")
same, differ = 0, []
for lab, ex in EXEC:
    a_c, a_v = RESULTS[lab]
    e_c = ex.split(":")[0]
    eq = a_c == e_c
    same += eq
    if not eq:
        differ.append(lab)
    print("    %-44s auditor %s (%s) | Executor %s" % (lab, a_c, a_v, ex))
print("  same conclusion in %d of %d cases; different in %s" % (same, len(EXEC), differ))
first4 = ["field removed", "field null", "part d2 missing", "qa over = 0 (not a boolean)", "qa over = \"false\" (string)"]
ok(all(RESULTS[k][0] == "FAIL" for k in first4) and not [k for k in differ if k in first4],
   "the four cases of the instruction (removed, null, a part missing, over not a boolean): auditor and Executor both FAIL")
print("  NOTE  the Executor's self-check does not compare over with TEST > 3/2 x DEV, nor batch_size with "
      "part_batch_sizes; the auditor's check does (B2 cases 6, 7). In the formal path both values are computed by "
      "evaluate.test_load_check in the same call, and test-evaluate computes the pre-check again before the TEST "
      "marker and decides on that one (V1-I35), so the recorded values do not decide anything.")
print()
print("  the new test tests/test_termination.py::test_14_the_st10_record_needs_the_test_load_precheck_values:")
tt = git_blob(TREE, E + "tests/test_termination.py").decode("utf-8")
t14 = func(tt, "test_14_the_st10_record_needs_the_test_load_precheck_values")
excerpt("test_14 (tree %s)" % TREE[:12], t14)
for want in ("lacks the fields ['test_load_precheck']", "test_load_precheck is null", "parts ['d1', 'qa'], expected",
             "part qa: values", "ratio '1.5', expected '3/2'"):
    ok(want in t14, "test_14 asserts a problem %r" % want)
ok("over=0" in t14, "test_14's over case uses over=0 (int, not bool)")
ok("R.test_load_problems(json.loads(json.dumps(formal))) == []" in t14 and "TD.test_load_values(" in t14
   and "R.test_load_problems(json.loads(json.dumps(SY.synthetic_test_load()))) == []" in t14,
   "test_14 checks the formal test_load_values and the synthetic values against the layout")
print()
print("  reports/impl/wc2_fix_r1_tests_on_old_code.txt:")
log = git_blob(TREE, E + "reports/impl/wc2_fix_r1_tests_on_old_code.txt").decode("utf-8")
blocks = log.split("# (b) the whole staged (fixed) tree")
ok(len(blocks) == 2, "two parts: (a) round-1 code with the new test; (b) the fixed tree")
for part_lab, blk, tree in (("(a) round-1 code", blocks[0], R1_TREE), ("(b) fixed code", blocks[1], TREE)):
    hs = dict((p.rsplit("/", 1)[1], h) for h, p in re.findall(r"^([0-9a-f]{64})  (\S+)$", blk, flags=re.M))
    for fn in ("record.py", "termination.py", "synthetic.py"):
        want = sha(git_blob(tree, E + "src/metrix_e1v1b/" + fn))
        ok(hs.get(fn) == want, "%s: %s sha256 %s == blob of tree %s %s" % (part_lab, fn, hs.get(fn), tree[:12], want))
    want_t = sha(git_blob(TREE, E + "tests/test_termination.py"))
    ok(hs.get("test_termination.py") == want_t, "%s: tests/test_termination.py %s == blob of tree %s" % (
        part_lab, hs.get("test_termination.py"), TREE[:12]))
ok("1 failed" in blocks[0] and "AssertionError: {'result': 'PASS'" in blocks[0] and "exit=1" in blocks[0],
   "(a) the new test fails on the round-1 code (its check returned PASS for a record without the field)")
ok("1 passed" in blocks[1] and "exit=0" in blocks[1], "(b) the new test passes on the fixed code")
pt = git_blob(TREE, E + "reports/impl/wc2_pytest.txt").decode("utf-8")
pl = re.findall(r"^(\d+ passed.*)$", pt, flags=re.M)
print("  reports/impl/wc2_pytest.txt: %s; write-tree %s" % (pl, re.findall(r"git write-tree\n([0-9a-f]{40})", pt)))
d = os.path.dirname(root)
if d.startswith("/tmp/da_impl_wc2_r2_"):
    shutil.rmtree(d)
print()
print("SUMMARY: %d checks, %d failed" % (N[0], len(PROBLEMS)))
for p in PROBLEMS:
    print("  FAILED: " + p)
print("RESULT: %s" % ("PASS" if not PROBLEMS else "FAIL"))
