# ib_w2_4: TEST isolation of the second work commit, by code reading only (review tree 3b02b42f; protocol v1 sections 0
# "读取 TEST 数据", 3 时机, 9.5, 10 steps 10-11, 13 ST10 / ST13; Review Gate ruling on stage A item 4; C1 ruling).
# The Executor's modules are parsed with the standard library `ast` from git blobs; nothing is imported or run, no
# TEST path is executed, no TEST source is opened.
#   (A) the current state: PENDING interpretations; no results/ record; no TEST approval
#   (B) every TEST path refuses before any TEST source is read (statement order inside each function)
#   (C) ST10 uses the Executor's and the data-auditor's L6, L8 counts (D1, D2), which must be equal
#   (D) TEST generated once / evaluated once (ST10 record, marker, session claims, result)
#   (E) the tests use artificial TEST rows only and open no TEST source file's content
import ast
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ib_w2_lib as L  # noqa: E402

c = L.Checker()
MODS = {n: L.src_ast(n) for n in ("interpretations.py", "testgate.py", "test_data.py", "leakage.py", "damage_data.py",
                                  "evaluate.py", "stops.py", "data.py", "record.py")}
FN = {n: L.functions(t) for n, t in MODS.items()}


def body(mod, fn):
    """Statements of a function without its docstring, each as ast.unparse text."""
    f = FN[mod][fn]
    b = list(f.body)
    if b and isinstance(b[0], ast.Expr) and isinstance(b[0].value, ast.Constant) and isinstance(b[0].value.value, str):
        b = b[1:]
    return b


def src(node):
    return ast.unparse(node)


def first_call_line(node, names):
    """Line of the first call (in source order) inside `node` whose dotted callee is in `names` (None if none)."""
    lines = [ln for ln, d in L.calls_in(node) if d in names]
    return min(lines) if lines else None


# ----------------------------------------------------------------------------------------------- (A) state
L.out("== (A) current state")
ents = None
for node in MODS["interpretations.py"].body:
    if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "ENTRIES" for t in node.targets):
        ents = node.value.elts
status_of = {}
for d in ents:
    kv = {k.value: v for k, v in zip(d.keys, d.values)}
    status_of[kv["id"].value] = kv["status"].id if isinstance(kv["status"], ast.Name) else src(kv["status"])
pend = [i for i, s in status_of.items() if s == "PENDING"]
L.out("interpretations: %d entries; status names %s" % (len(status_of), sorted(set(status_of.values()))))
L.out("PENDING:", pend)
c(len(pend) > 0, "interpretations.py has PENDING entries (%d: %s .. %s)" % (len(pend), pend[0], pend[-1]))
pp = src(FN["interpretations.py"]["pending_problem"])
c("open_ids = pending()" in pp and "if open_ids:" in pp and "return 'interpretations not yet ruled" in pp,
  "pending_problem() returns a refusal reason while any entry is PENDING")
res_tree = L.tree_paths(L.TREE, L.P + "results")
c(res_tree == [] and not os.path.exists(os.path.join(L.V1, "results")),
  "no results/ file in the review tree and no metrix/e1-v1/results/ in the working tree")
appr = L.tree_paths(L.TREE, L.P + "approvals")
L.out("approvals in the review tree:", appr)
c(not any("test_generation" in p or "test_evaluation" in p for p in appr), "no approval of test_generation / test_evaluation")
c(L.tree_paths(L.TREE, L.P + "audit/st10_test_counts.json") == [], "no data-auditor TEST counts file")

# ---------------------------------------------------------------------------------- (B) refusal order
L.out("== (B) every TEST path refuses before a TEST source is read")
b = body("testgate.py", "authorize")
L.out("testgate.authorize statements 2-4:", [src(x).split("\n")[0] for x in b[1:4]])
c(src(b[1]).startswith("problem = INT.pending_problem()") and src(b[2]).startswith("if problem:")
  and "raise _refuse(problem)" in src(b[2]), "testgate.authorize: PENDING check before any git / record / approval read")
b = body("testgate.py", "verify")
c(any(src(x).startswith("problem = INT.pending_problem()") for x in b[:2]) and "raise _refuse(problem)" in src(b[2]),
  "testgate.verify: PENDING check first")
b = body("leakage.py", "verify_authorization")
L.out("leakage.verify_authorization:", [src(x).split("\n")[0] for x in b])
c(src(b[0]).startswith("if not isinstance(authorization, TestAuthorization):") and "raise ImplementationFail" in src(b[0])
  and src(b[1]).startswith("if authorization.frozen_commit != fz.record.commit:") and
  src(b[2]).startswith("problem = INT.pending_problem()") and "raise ImplementationFail" in src(b[3]) and
  "return TG.verify(authorization, fz, fz.repo_root)" in src(b[-1]),
  "leakage.verify_authorization: no TestAuthorization / other freeze commit / PENDING -> refused; then testgate.verify")
for mod, fn, reader in [("damage_data.py", "build_d1_test", "_rows_of_split"), ("damage_data.py", "build_d2_test", "_read_items"),
                        ("test_data.py", "build_test_qa", "D.templates_by"), ("leakage.py", "run_test_part", "rules")]:
    b = body(mod, fn)
    c(src(b[0]) == "LK.verify_authorization(authorization, fz)" or src(b[0]) == "verify_authorization(authorization, fz)",
      "%s.%s: first statement %r (before %s)" % (mod[:-3], fn, src(b[0]), reader))
# callers of the two TEST-source readers
callers = {}
for mod, t in MODS.items():
    for name, f in FN[mod].items():
        for ln, d in L.calls_in(f):
            if d.split(".")[-1] in ("_rows_of_split", "_read_items", "read_table"):
                callers.setdefault(d.split(".")[-1], []).append("%s.%s" % (mod[:-3], name))
L.out("callers:", callers)
c(sorted(set(callers.get("_rows_of_split", []))) == ["damage_data.build_d1_dev", "damage_data.build_d1_test"],
  "eval_sets.jsonl rows are decoded only by build_d1_dev (DEV split) and build_d1_test (after the authorization)")
c(sorted(set(callers.get("_read_items", []))) == ["damage_data.build_d2_dev", "damage_data.build_d2_test"]
  and sorted(set(callers.get("read_table", []))) == ["damage_data._read_items"],
  "parquet rows are read only by _read_items, called by build_d2_dev (DEV parquet) and build_d2_test (after the authorization)")
gd = src(FN["damage_data.py"]["build_d1_dev"])
c("_rows_of_split(" in gd and "dp.d1_dev_split" in gd, "build_d1_dev reads the DEV split only")
rs = src(FN["damage_data.py"]["_rows_of_split"])
c(rs.index("if m.group(2) != want:") < rs.index("json.loads(line.decode('utf-8'))"),
  "_rows_of_split: a row of another split is skipped on its prefix bytes before any decode")
cr = src(FN["damage_data.py"]["count_rows"])
c("json.loads" not in cr and "decode('ascii', 'replace')" in cr, "count_rows: prefix bytes only (protocol 0)")
c("metadata.num_rows" in src(FN["damage_data.py"]["parquet_rows"]), "parquet_rows: footer row count only")
# test_data.main: order of the calls
mn = FN["test_data.py"]["main"]
order = L.calls_in(mn)
line = {}
for ln, d in order:
    line.setdefault(d, ln)
L.out("test_data.main call order:", [d for _, d in order if not d.startswith(("ap.", "a.", "Path", "print", "sys.",
                                                                                "present", "out."))][:22])
auth_ln = line["TG.authorize"]
later = ["D.verify", "D.check_inputs", "D.load_qwen_tokenizer", "D.load_parcae_tokenizer", "LK.load_data", "build_test_qa",
         "DD.build_d1_test", "DD.build_d2_test", "LK.run_test_part", "TG.write_st10_record", "TG.commit_paths"]
c(all(line[x] > auth_ln for x in later), "test_data.main: TG.authorize (line %d) precedes %s" % (auth_ln, ", ".join(later)))
before = [d for ln, d in order if ln < auth_ln]
L.out("calls before TG.authorize:", before)
c(set(before) <= {"argparse.ArgumentParser", "ap.add_argument", "ap.parse_args", "FZ.load", "TG.code_commit", "_outside",
                  "ImplementationFail", "Path", "TG.check_commit_preconditions", "TG.refuse_if_st10_record",
                  "BinOp.exists"},
  "before the authorization: argument parsing, frozen files, git state, --out checks and the ST10-record check only "
  "(no input or TEST source is opened)")
# evaluate_model, split test
ev = FN["evaluate.py"]["evaluate_model"]
test_if = [x for x in ev.body if isinstance(x, ast.If) and src(x.test) == "split == 'test'"]
c(len(test_if) == 1, "evaluate_model has one 'if split == \"test\"' block")
tb = [src(x).split("\n")[0] for x in test_if[0].body]
L.out("evaluate_model TEST block:", tb)
c(tb[0].startswith("if not mode.formal:") and any(x.startswith("LK.verify_authorization(") for x in tb)
  and any(x.startswith("TG.require_test_session(") for x in tb) and tb[-1].startswith("TG.claim_checkpoint("),
  "TEST block: formal mode, verify_authorization, require_test_session, GPU, then claim_checkpoint")
score_ln = first_call_line(ev, {"score_qa", "score_cb", "general_nll", "score_d2", "em", "smoke_subset"})
c(score_ln > test_if[0].end_lineno, "every scoring call (line %d) comes after the TEST block (ends line %d)" % (
    score_ln, test_if[0].end_lineno))
c(not any(d in ("open", "FZ.read_jsonl", "read_text", "read_bytes") or d.endswith((".read_text", ".read_bytes", "read_jsonl"))
          for _, d in L.calls_in(ev)), "evaluate_model opens no file (the rows come from the caller)")
# no source module reads a TEST file by name
hits = []
for mod in MODS:
    text = L.src_text(mod)
    for m in re.finditer(r"(read_jsonl|read_text|read_bytes|open)\([^)]*(test_qa|general_test|d2_test)[^)]*\)", text):
        hits.append((mod, m.group(0)))
c(not hits, "no src module reads test_qa / general_test / d2_test by name (%s)" % hits)

# ---------------------------------------------------------------------------------------------- (C) ST10
L.out("== (C) ST10: Executor and data-auditor counts")
s10 = src(FN["stops.py"]["st10"])
c("differ = [c for c in ('L6', 'L8') if (auditor_counts or {}).get(c) != executor_counts.get(c)]" in s10
  and "if any((x > limits[c] for x in vals)):" in s10 and "raise Stop('ST10', 'BLOCKED'" in s10,
  "stops.st10: any Executor count over its limit, or L6 / L8 ({D1, D2}) of Executor and data-auditor not equal -> "
  "ST10 BLOCKED")
ck = src(FN["testgate.py"]["_counts_ok"])
c("if c in ('L6', 'L8'):" in ck and "sorted(v) != ['D1', 'D2']" in ck and "type(v) is int" in src(FN["testgate.py"]["_count"]),
  "testgate._counts_ok: L6 and L8 are {D1, D2} non-negative ints (no bool), the other checks ints")
sc = src(FN["testgate.py"]["st10_check"])
for frag, what in [("rec, rec_sha = _committed(root, ST10_RECORD_REL, 'ST10 record')", "reads the committed ST10 record"),
                   ("aud, aud_sha = _committed(root, AUDITOR_COUNTS_REL", "reads the committed data-auditor counts"),
                   ("if rec.get('files') != rows_hashes:", "ST10 record names the TEST rows being evaluated"),
                   ("(aud.get('general_test_sha256'), aud.get('d2_test_sha256')) != (rows_hashes['general_test.jsonl'], "
                    "rows_hashes['d2_test.jsonl'])", "the data-auditor counted the same TEST files"),
                   ("a_counts = {c: aud.get(c) for c in ('L6', 'L8')}", "the data-auditor's L6, L8"),
                   ("sorted(v) == ['D1', 'D2']", "the data-auditor's counts are {D1, D2}"),
                   ("STP.st10(fz, contract, rec['counts'], a_counts, LK.rules(fz.split_manifest)['limits'])",
                    "ST10 judged from both committed count sets and the frozen limits")]:
    c(frag in sc, "st10_check " + what)
for fn in ("begin_test_evaluation", "require_test_session"):
    c("st10_check(" in src(FN["testgate.py"][fn]), "testgate.%s calls st10_check" % fn)
acr = src(FN["testgate.py"]["auditor_counts_record"])
c("'kind': 'st10_auditor_counts'" in acr and "'L6': l6, 'L8': l8" in acr and "'general_test_sha256'" in acr,
  "auditor_counts_record layout {kind, frozen_commit, general_test_sha256, d2_test_sha256, L6, L8}")
L.out("AUDITOR_COUNTS_REL:", [src(n.value) for n in MODS["testgate.py"].body if isinstance(n, ast.Assign)
                              and any(isinstance(t, ast.Name) and t.id == "AUDITOR_COUNTS_REL" for t in n.targets)])
# leakage matchers (L6, L8 / V1-I5) unchanged by this commit
for name in ("V1StringMatcher",):
    def cls(rev):
        t = ast.parse(L.blob(rev, L.SRC + "leakage.py").decode())
        return [ast.dump(n) for n in ast.walk(t) if isinstance(n, ast.ClassDef) and n.name == name]
    c(cls(L.HEAD) == cls(L.TREE) and cls(L.TREE), "leakage.%s (V1-I5) identical in HEAD and the review tree" % name)
for name in ("_damage_checks", "shares_ngram"):
    fh = L.functions(ast.parse(L.blob(L.HEAD, L.SRC + "leakage.py").decode())).get(name)
    ft = FN["leakage.py"].get(name)
    if fh is None and ft is None:
        L.out("  (leakage.%s: not present in either tree)" % name)
        continue
    c(fh is not None and ft is not None and ast.dump(fh) == ast.dump(ft), "leakage.%s identical in HEAD and the review tree" % name)
# test_data.main prints RESULT: PASS whatever the TEST-part counts are (observation)
mt = src(mn)
c("print('RESULT: PASS')" in mt and "report['result']" not in mt,
  "observation: test_data.main ends with RESULT: PASS without reading report['result'] (an over-limit TEST count is "
  "stopped only by st10_check at the TEST evaluation)")

# ------------------------------------------------------------------------------------- (D) once
L.out("== (D) TEST generated once, evaluated once")
c(line["TG.refuse_if_st10_record"] < auth_ln, "test_data.main: refuse_if_st10_record before the authorization")
c("if where:" in src(FN["testgate.py"]["refuse_if_st10_record"]) and "_where(repo_root, ST10_RECORD_REL" in
  src(FN["testgate.py"]["refuse_if_st10_record"]), "an ST10 record in the working tree or the remote tip refuses generation")
c("if path.exists():" in src(FN["testgate.py"]["write_st10_record"]), "write_st10_record refuses an existing record")
w = src(FN["testgate.py"]["_where"])
c("(Path(root) / rel).exists()" in w and "'cat-file', '-e', '%s:%s' % (tip, rel)" in w,
  "_where: working tree and the fetched remote tip")
bt = body("testgate.py", "begin_test_evaluation")
L.out("begin_test_evaluation:", [src(x).split("\n")[0] for x in bt[:8]])
c(src(bt[1]) == "refuse_if_marker(fz, root)", "begin_test_evaluation: refuse_if_marker first (after root)")
bts = src(FN["testgate.py"]["begin_test_evaluation"])
c(bts.index("refuse_if_marker") < bts.index("verify(authorization") < bts.index("AP.require(root, AP.EVENT_TEST_EVALUATION")
  < bts.index("st10_check(") < bts.index("check_commit_preconditions") < bts.index("path.write_bytes(blob)")
  < bts.index("commit_paths(") < bts.index("_LIVE[sid] = s"),
  "begin: marker/result check, authorization, test_evaluation approval, ST10, commit preconditions, write marker, "
  "commit + push, then the session")
c("_blob(root, '%s:%s' % (head, MARKER_REL)) != blob" in bts and "_blob(root, '%s^:%s' % (head, MARKER_REL)) is not None" in bts,
  "the pushed commit must hold this marker, and its parent no marker")
rm = src(FN["testgate.py"]["refuse_if_marker"])
c("raise TestAlreadyEvaluated" in rm and "raise ProtocolStop(None, 'BLOCKED'" in rm and rm.index("if result:") < rm.index("if where:"),
  "refuse_if_marker: a result -> TestAlreadyEvaluated; a marker without a result -> BLOCKED")
rq = src(FN["testgate.py"]["require_test_session"])
for frag in ("_LIVE.get(session.session_id) is not session", "_check_session_checkout(fz, root, session)",
             "marker.get('test_files_sha256') != rows_hashes", "if name in session.evaluated:",
             "if list(parts) != list(m['parts']):", "if got != m['state_sha256']:"):
    c(frag in rq, "require_test_session: %s" % frag)
c("session.evaluated.add(name)" in src(FN["testgate.py"]["claim_checkpoint"]) and "if name in session.evaluated:" in
  src(FN["testgate.py"]["claim_checkpoint"]), "claim_checkpoint: once per model")
fe = src(FN["testgate.py"]["finish_test_evaluation"])
c("left = [m for m in marker['models'] if m not in session.evaluated]" in fe and "del _LIVE[session.session_id]" in fe,
  "finish: every marker model claimed; the session ends after the result is pushed")
L.out("reading: within the C1 scope (an Executor following the RUNBOOK) a second TEST evaluation is refused by the "
      "pushed marker / result (any process), by the in-process session claims (same process), and TEST evaluation "
      "without ST10 holding is refused by st10_check in begin_test_evaluation and in every require_test_session.")

# ------------------------------------------------------------------------------------------- (E) tests
L.out("== (E) tests: artificial TEST rows only; no TEST source content opened")
tests = {p.split("/")[-1]: L.blob(L.TREE, p).decode() for p in L.tree_paths(L.TREE, L.TESTS) if p.endswith(".py")}
refs = []
for n, t in tests.items():
    for i, ln in enumerate(t.splitlines(), 1):
        if re.search(r"d2_test_source|test_source|eval_sets|d1_source|test-00000|general_test|d2_test|test_qa", ln):
            refs.append((n, i, ln.strip()[:120]))
L.out("lines of the tests naming a TEST source or TEST file (%d):" % len(refs))
for r in refs:
    L.out("  %s:%d: %s" % r)
st12 = ast.parse(tests["test_st12.py"])
f12 = L.functions(st12)
asrc = src(f12["artificial_source"])
c("assert path.is_symlink()" in asrc and asrc.index("path.unlink()") < asrc.index("shutil.copyfile(stand_in, path)"),
  "test_st12.artificial_source: the TEST-source symlink is removed before an artificial (non-TEST) file is written")
ic = src(f12["inputs_copy"])
c("if key in TEST_SOURCE_KEYS:" in ic and "os.symlink(path, target)" in ic, "test_st12.inputs_copy: the D2 TEST parquet is "
  "a symlink (not copied)")
c("os.symlink(fz.repo_root / ev, root / ev)" in src(f12["mini_repo"]), "test_st12.mini_repo: eval_sets.jsonl is a symlink")
ti = src(f12["test_input_file_one_byte"])
c("artificial_source(paths[key], paths['d2_dev_source'])" in ti, "test_input_file_one_byte: the D2 TEST source is replaced "
  "by the DEV parquet with one byte changed")
c("artificial_source(root / dp.d1_source, fz.repo_root / FZ.SPLIT_MANIFEST_REL)" in src(f12["test_eval_sets_one_byte"]),
  "test_eval_sets_one_byte: eval_sets.jsonl replaced by SPLIT_MANIFEST.json bytes with one byte changed")
tdd = ast.parse(tests["test_damage_data.py"])
fdd = L.functions(tdd)
for fn, frag in [("test_d1_test_rules_on_artificial_rows", "src = tmp_path / 'eval_sets.jsonl'"),
                 ("test_d2_test_rules_on_artificial_rows", "src = tmp_path / 'test.parquet'"),
                 ("test_test_builders_refuse_without_authorization", "missing = tmp_path / 'missing'"),
                 ("test_test_builders_refuse_in_the_current_state", "missing = tmp_path / 'missing'")]:
    c(frag in src(fdd[fn]), "test_damage_data.%s: %s" % (fn, frag))
ttg = ast.parse(tests["test_testgate.py"])
fake = [n for n in ttg.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "FAKE" for t in n.targets)]
c(len(fake) == 1 and isinstance(fake[0].value, ast.Dict), "test_testgate.FAKE: literal artificial TEST rows")
L.out("  FAKE =", src(fake[0].value))
c("monkeypatch.setattr(INT, 'pending_problem', lambda: None)" in src(L.functions(ttg)["box"]),
  "test_testgate.box: the PENDING check is replaced in a throw-away repository only")
# file-reading calls in the tests whose argument names a TEST source
bad = []
for n, t in tests.items():
    for node in ast.walk(ast.parse(t)):
        if isinstance(node, ast.Call):
            d = L.dotted(node.func)
            if d.split(".")[-1] in ("read_table", "ParquetFile", "read_bytes", "read_text", "open", "copyfile", "copytree",
                                    "read_jsonl", "parse_jsonl"):
                a = src(node)
                if re.search(r"d2_test_source|test_source|eval_sets|d1_source|general_test|d2_test|test_qa", a):
                    bad.append((n, node.lineno, a[:100]))
L.out("file-reading calls of the tests naming a TEST source / TEST file:", bad)
c(not bad, "no test reads a TEST source or TEST file by name")
L.out("note: the session fixture `generated` (conftest.py) runs data.generate on the real inputs: eval_sets.jsonl is read "
      "line by line, DEV rows decoded, test rows matched on their prefix bytes and counted (protocol 0; stage A); the "
      "positive controls call data.check_inputs (whole-file sha256; D2 TEST footer row count).")
sys.exit(c.result())
