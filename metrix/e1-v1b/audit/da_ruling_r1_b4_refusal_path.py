"""data-auditor, implementation ruling patch, round 1, item B(4): where and why the two TEST commands refuse in the
smoke clone's state, read from the code (ast of the TREE blobs; nothing imported or called) and the clone's state
(read-only git object reads and file-existence checks), compared with the verbatim reasons of smoke_report.json and
with the ruling's wording 「拒绝的原因应为缺少批准，不再是 pending() 非空」.

Code read (TREE): testgate.authorize, _records, _pushed, _refuse, check_checkout, code_commit; record.pushed_record,
committed_json, RESULTS_REL; errors.ProtocolStop / ImplementationFail; test_data.main / generate_test;
pipeline.run_test_generate, test_evaluate, run_test_evaluate, start_checks, refuse_if_test_evaluated;
evaluate.evaluate_model; mode.smoke_mode; approvals.require (the message a missing approval would give).
The expected reason strings are composed here from the format strings found in the code.
data-auditor; independent; standard library only; no TEST."""
import ast
import hashlib
import json
import os
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from da_ruling_r1_lib import (header, run, git_blob, git_exists, rev_parse, Tally, TREE, E, REC, BRANCH,  # noqa: E402
                              SMOKE_CLONE)

header("da_ruling_r1_b4_refusal_path.py")
T = Tally()
PKG = E + "src/metrix_e1v1b/"
NAMES = ("testgate", "record", "frozen", "errors", "evaluate", "test_data", "pipeline", "approvals", "mode",
         "interpretations")
SRC = {n: git_blob(TREE, PKG + n + ".py").decode("utf-8") for n in NAMES}
SRC["run_v1b"] = git_blob(TREE, E + "run_v1b.py").decode("utf-8")
MOD = {n: ast.parse(s) for n, s in SRC.items()}


def aliases(mod):
    out = {}
    for n in mod.body:
        if isinstance(n, ast.ImportFrom) and n.level == 1 and n.module is None:
            for a in n.names:
                out[a.asname or a.name] = a.name
    return out


ALIAS = {n: aliases(m) for n, m in MOD.items()}


def func(modname, name, cls=None):
    body = MOD[modname].body
    if cls:
        body = [n for n in body if isinstance(n, ast.ClassDef) and n.name == cls][0].body
    f = [n for n in body if isinstance(n, ast.FunctionDef) and n.name == name]
    assert len(f) == 1, (modname, cls, name)
    return f[0]


def resolve(modname, node):
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name):
        for n in MOD[modname].body:
            if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) \
                    and n.targets[0].id == node.id:
                return resolve(modname, n.value)
        raise KeyError((modname, node.id))
    if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
        return resolve(ALIAS[modname][node.value.id], ast.Name(node.attr))
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        return resolve(modname, node.left) + resolve(modname, node.right)
    raise TypeError(ast.dump(node))


def call_name(c):
    f = c.func
    if isinstance(f, ast.Name):
        return f.id
    if isinstance(f, ast.Attribute):
        base = f.value.id if isinstance(f.value, ast.Name) else ("." if isinstance(f.value, ast.Attribute) else "?")
        return "%s.%s" % (base, f.attr)
    return "?"


def calls_in_order(fn):
    cs = [n for n in ast.walk(fn) if isinstance(n, ast.Call)]
    cs.sort(key=lambda c: (c.lineno, c.col_offset))
    return cs


def first_line(fn, name, pred=None):
    for c in calls_in_order(fn):
        if call_name(c) == name and (pred is None or pred(c)):
            return c.lineno
    return None


def seg(modname, node):
    return ast.get_source_segment(SRC[modname], node)


def fmt_in(fn, inside_call):
    """The constant left operand of the first `"..." % x` passed to a call named `inside_call` in `fn`."""
    for c in calls_in_order(fn):
        if call_name(c) == inside_call and c.args and isinstance(c.args[0], ast.BinOp) \
                and isinstance(c.args[0].op, ast.Mod) and isinstance(c.args[0].left, ast.Constant):
            return c.args[0].left.value, c
    raise KeyError((fn.name, inside_call))


def order_ok(label, fn, names):
    lines = [(n, first_line(fn, n)) for n in names]
    print("  %s: first call lines %s" % (label, lines))
    ok = all(x is not None for _, x in lines) and [x for _, x in lines] == sorted(x for _, x in lines)
    return ok, lines


# ============================================================================================ the code
print("== the refusal chain in the code of TREE ==")
f_auth = func("testgate", "authorize")
ok, _ = order_ok("testgate.authorize", f_auth, ["INT.pending_problem", "check_checkout", "_records", "AP.require"])
T.ok(ok, "authorize: pending_problem -> check_checkout -> _records -> AP.require(test_generation): the approval is checked "
     "only after the three records were read")
print("    " + seg("testgate", f_auth).replace("\n", "\n    "))
f_rec = func("testgate", "_records")
pushed = [(c.lineno, seg("testgate", c.args[2])) for c in calls_in_order(f_rec) if call_name(c) == "_pushed"]
print("  testgate._records: _pushed calls %s" % pushed)
T.ok([p for _, p in pushed] == ["GATE0_REL", "GATE_D_REL", "SELECTION_REL"], "_records reads Gate 0, then Gate D, then the "
     "selection freeze record (the first missing one is the reason)")
f_pushed = func("testgate", "_pushed")
h = [n for n in ast.walk(f_pushed) if isinstance(n, ast.ExceptHandler)]
T.ok(len(h) == 1 and seg("testgate", h[0].type) == "R.NotCommitted", "_pushed turns record.NotCommitted into _refuse(...)")
fmt_pushed, _ = fmt_in(f_pushed, "_refuse")
fmt_refuse, _ = fmt_in(func("testgate", "_refuse"), "ImplementationFail")
f_pr = func("record", "pushed_record")
first = calls_in_order(f_pr)[0]
T.ok(call_name(first) == "committed_json" and seg("record", first.args[2]) == '"HEAD"',
     "record.pushed_record first reads the record at HEAD: %s" % seg("record", first))
fmt_nc, _ = fmt_in(func("record", "committed_json"), "NotCommitted")
f_ifail = func("errors", "__init__", cls="ImplementationFail")
sup = [c for c in calls_in_order(f_ifail) if call_name(c).endswith("__init__")][0]
ifail_args = [seg("errors", a) for a in sup.args]
f_ps = func("errors", "__init__", cls="ProtocolStop")
fmt_ps, ps_call = None, None
for c in calls_in_order(f_ps):
    if c.args and isinstance(c.args[0], ast.BinOp) and isinstance(c.args[0].left, ast.Constant):
        fmt_ps, ps_call = c.args[0].left.value, c
print("  format strings: record.committed_json %r; testgate._pushed %r; testgate._refuse %r; ImplementationFail -> "
      "ProtocolStop.__init__(%s); ProtocolStop message %r %% (%s)" % (
          fmt_nc, fmt_pushed, fmt_refuse, ", ".join(ifail_args), fmt_ps, seg("errors", ps_call.args[0].right)))
T.ok(ifail_args == ["None", '"IMPLEMENTATION_FAIL"', "message"] and fmt_ps == "%s%s: %s"
     and seg("errors", ps_call.args[0].right) == '(stop + " -> " if stop else "", status or "no status", message)',
     "str(ImplementationFail(m)) == 'IMPLEMENTATION_FAIL: ' + m (stop None)")
gate0_rel = resolve("testgate", ast.Name("GATE0_REL"))
print("  testgate.GATE0_REL resolves to %r (RESULTS = R.RESULTS_REL = FZ.V1B_REL + '/results')" % gate0_rel)
EXPECT = "%s%s: %s" % ("", "IMPLEMENTATION_FAIL", fmt_refuse % (fmt_pushed % (fmt_nc % (gate0_rel, "HEAD"))))
print("  EXPECTED reason when the Gate 0 record is not committed at HEAD:\n    %s" % EXPECT)

# generate_test, the wrapper run_test_generate, test_evaluate, run_test_evaluate
f_gen = func("test_data", "generate_test")
ok, lines = order_ok("test_data.generate_test", f_gen, ["TG.code_commit", "_outside", "TG.check_commit_preconditions",
                                                         "TG.refuse_if_st10_record", "TG.authorize", "D.verify",
                                                         "out.mkdir"])
T.ok(ok, "generate_test: code committed -> --out outside -> commit/push preconditions -> no ST10 record -> authorize -> "
     "(only then) ST12 of the inputs, TEST built, --out created")
f_main = func("test_data", "main")
print("  test_data.main: " + seg("test_data", [n for n in f_main.body if isinstance(n, ast.Try)][0]).replace("\n", "\n    "))
f_rtg = func("pipeline", "run_test_generate")
ok, _ = order_ok("pipeline.run_test_generate (run_v1b.py test-generate)", f_rtg,
                 ["ImplementationFail", "TG.code_commit", "start_checks", "test_generate_command", "subprocess.run"])
T.ok(ok, "run_v1b.py test-generate: formal only, code committed, continuity checks, then the generator module as a "
     "subprocess (the smoke runs that module directly with --out <work>/step10_refused_out)")
f_te = func("pipeline", "test_evaluate")
ok, _ = order_ok("pipeline.test_evaluate", f_te, ["ImplementationFail", "TG.code_commit", "start_checks",
                                                  "refuse_if_test_evaluated", "TG.authorize", "D.verify"])
T.ok(ok, "test_evaluate: formal only -> code committed -> continuity -> no TEST result / marker -> authorize -> ...")
f_rte = func("pipeline", "run_test_evaluate")
logfmt = [c.args[0].left.value for c in calls_in_order(f_rte) if call_name(c) == "r.log" and isinstance(c.args[0], ast.BinOp)]
print("  pipeline.run_test_evaluate log formats: %s" % logfmt)
handler = [n for n in ast.walk(f_rte) if isinstance(n, ast.ExceptHandler) and seg("pipeline", n.type) == "BaseException"][0]
early = seg("pipeline", handler)
T.ok("if not began:" in early and "if code is None:" in early and "return False, e.status" in early
     and "TEST evaluation refused before it began (nothing evaluated): %s" in logfmt,
     "run_test_evaluate: a ProtocolStop without a code before the marker is logged and returned; no record is written "
     "(final_record is after the handler)")
f_sc = func("pipeline", "start_checks")
print("  pipeline.start_checks: blocks only when %s is committed at HEAD" % resolve("pipeline", ast.Name("STEP1_REL"))
      if any(isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "STEP1_REL" for n in MOD["pipeline"].body)
      else "  pipeline.start_checks: (STEP1_REL not a module constant)")
f_em = func("evaluate", "evaluate_model")
fmt_formal, c_formal = fmt_in(f_em, "ImplementationFail")
smoke_name = resolve("mode", ast.Name("SMOKE"))
sm = func("mode", "smoke_mode")
T.ok(seg("mode", sm.body[0]) == "return RunMode(SMOKE, steps_per_pass=steps_per_pass, eval_units=eval_units)",
     "mode.smoke_mode: RunMode(SMOKE) with SMOKE == %r" % smoke_name)
EXPECT_EV = "IMPLEMENTATION_FAIL: " + fmt_formal % smoke_name
print("  evaluate.evaluate_model, split 'test': first refusal %r -> EXPECTED in smoke mode: %s" % (fmt_formal, EXPECT_EV))
f_req = func("approvals", "require")
fmt_noappr = None
for c in calls_in_order(f_req):
    if call_name(c) == "ApprovalRefused" and isinstance(c.args[0], ast.BinOp) and "no pushed approval" in c.args[0].left.value:
        fmt_noappr = c.args[0].left.value
f_ar = func("errors", "__init__", cls="ApprovalRefused")
ar_fmt = [c.args[2].left.value for c in calls_in_order(f_ar) if len(c.args) == 3 and isinstance(c.args[2], ast.BinOp)][0]
f_bte = func("testgate", "begin_test_evaluation")
req = [seg("testgate", c) for c in calls_in_order(f_bte) if call_name(c) == "AP.require"]
print("  testgate.begin_test_evaluation AP.require calls: %s" % req)
T.ok(any("EVENT_TEST_EVALUATION" in x for x in req), "the approval of test_evaluation is checked in begin_test_evaluation "
     "(after authorize, in test_evaluate's later steps)")
pr_args = [a.arg for a in f_pr.args.args]
pr_def = [seg("record", d) for d in f_pr.args.defaults]
pushed_call = [c for c in calls_in_order(f_pushed) if call_name(c) == "R.pushed_record"][0]
print("  record.pushed_record%s defaults %s; testgate._pushed calls %s with mode_name=%s (its own default %s)" % (
    tuple(pr_args), pr_def, seg("testgate", pushed_call), seg("testgate", pushed_call.args[-1]),
    [seg("testgate", d) for d in f_pushed.args.defaults]))
T.ok(seg("testgate", pushed_call.args[-1]) == "mode_name" and [seg("testgate", d) for d in f_pushed.args.defaults] == ['"formal"'],
     "the records TEST needs must be formal-mode records (a smoke record never satisfies _records)")
print("  (for comparison) a missing approval would read: 'BLOCKED: ' + %r %% (%r %% (event, approvals dir, commit, ...))" % (
    ar_fmt, fmt_noappr))
print()

# ============================================================================================ the clone's state
print("== the smoke clone's state (read-only) ==")
rep = json.loads(git_blob(TREE, REC + "smoke/smoke_report.json"))
ref = rep["refusals"]
smoke = git_blob(TREE, REC + "smoke.txt").decode("utf-8")
st_rec = re.findall(r"^\$ git -C %s status --porcelain --untracked-files=all\n(.*?)exit=(\d+)$" % re.escape(SMOKE_CLONE),
                    smoke, flags=re.M | re.S)
print("  smoke.txt `git -C <clone> status --porcelain --untracked-files=all` (before, after): %s" % st_rec)
T.ok(len(st_rec) == 2 and all(o == "" and c == "0" for o, c in st_rec) and rep["code_dirty"] is False,
     "the code was committed (clone clean before and after the smoke; code_dirty False) -> testgate.code_commit passes")
clone_ok = os.path.isdir(SMOKE_CLONE)
ts = json.loads(git_blob(TREE, E + "TARGET_SPACE.json"))["origin"]
if clone_ok:
    head = rev_parse("HEAD", SMOKE_CLONE)
    # the working-tree code against HEAD (git blob ids computed here; nothing written)
    ls = run(["git", "-C", SMOKE_CLONE, "ls-tree", "-r", "HEAD", "--", E + "src", E + "run_v1b.py"]).stdout.decode().splitlines()
    tracked, bad = {}, []
    for ln in ls:
        meta, p = ln.split("\t", 1)
        tracked[p] = meta.split()[2]
    for p, oid in tracked.items():
        b = open(os.path.join(SMOKE_CLONE, p), "rb").read()
        if hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest() != oid:
            bad.append(p)
    extra = []
    for a, ds, fs in os.walk(os.path.join(SMOKE_CLONE, E + "src")):
        ds[:] = [x for x in ds if x != "__pycache__"]
        for f in fs:
            rel = os.path.relpath(os.path.join(a, f), SMOKE_CLONE)
            if rel not in tracked:
                extra.append(rel)
    T.ok(not bad and not extra, "now: the clone's working-tree src/ and run_v1b.py equal HEAD (%d files; differing %s; "
         "untracked outside __pycache__ %s)" % (len(tracked), bad, extra))
    url = run(["git", "-C", SMOKE_CLONE, "config", "--get", "remote.origin.url"]).stdout.decode().strip()
    rid = "/".join([x for x in re.split(r"[/:]", url.rstrip("/")) if x][-2:])
    rid = rid[:-4] if rid.endswith(".git") else rid
    branch = run(["git", "-C", SMOKE_CLONE, "symbolic-ref", "--short", "HEAD"]).stdout.decode().strip()
    print("  origin %s -> repository id %r; TARGET_SPACE.json origin.repository %r; branch %r, authoring_branch %r" % (
        url, rid, ts["repository"], branch, ts["authoring_branch"]))
    T.ok(rid == ts["repository"] and branch == ts["authoring_branch"] == BRANCH,
         "check_checkout's repository and branch conditions hold in the clone (HEAD == the bare remote's tip: B(1))")
    st = {}
    for rel in ("results/st10_record.json", "results/gate0_record.json", "results/gate_d_record.json",
                "results/selection_freeze_record.json", "results/test_evaluation_result.json",
                "results/test_evaluation_marker.json", "results/step1_record.json"):
        st[rel] = (git_exists("HEAD", E + rel, SMOKE_CLONE), os.path.exists(os.path.join(SMOKE_CLONE, E + rel)))
        print("  %-40s at clone HEAD %-5s  in its working tree %s" % (rel, st[rel][0], st[rel][1]))
    T.ok(not any(a or b for a, b in st.values()), "none of these records exists in the clone (HEAD or working tree)")
    appr = run(["git", "-C", SMOKE_CLONE, "ls-tree", "--name-only", "HEAD", E + "approvals/"]).stdout.decode().split()
    print("  approvals at clone HEAD: %s" % appr)
    T.ok(not [a for a in appr if a.endswith("_test_generation.md") or a.endswith("_test_evaluation.md")],
         "no approval of test_generation or test_evaluation at the clone's HEAD (and none on its remote: the tip is HEAD)")
else:
    T.ok(False, "the smoke clone is not present: the state checks cannot be redone")
def expected_pending_tree():
    m = MOD["interpretations"]
    out = []
    for name in ("V1_ENTRIES", "V1B_ENTRIES"):
        tup = [n for n in m.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == name][0].value
        for d in tup.elts:
            items = {ast.literal_eval(k): v for k, v in zip(d.keys, d.values)}
            st = resolve("interpretations", items["status"]) if "status" in items else resolve("interpretations", ast.Name("PENDING"))
            if st == resolve("interpretations", ast.Name("PENDING")):
                out.append(ast.literal_eval(items["id"]))
    return out


pend = expected_pending_tree()
print("  pending() of TREE (recomputed from the ast, as in da_ruling_r1_a_interp.py): %s -> pending_problem() None" % pend)
T.ok(pend == [], "authorize's first check (pending_problem) passes")
print()

# ============================================================================================ walk-through
print("== where each command refuses in this state (from the code) ==")
print("  test-generate (python -m metrix_e1v1b.test_data, as run_v1b.py test-generate runs it): code_commit OK; --out "
      "outside OK; no TEST file in --out; check_commit_preconditions OK (checkout, nothing staged, identity, push "
      "--dry-run to the local bare remote; implied: the observed reason comes from authorize, which follows); no ST10 record; authorize: pending_problem None -> check_checkout OK -> "
      "_records -> _pushed(GATE0_REL) -> pushed_record -> committed_json(HEAD) raises NotCommitted -> _refuse -> "
      "ImplementationFail, raised out of main (traceback, RESULT: FAIL, exit 1). AP.require(test_generation) is NOT "
      "reached. Nothing is written (--out is created only after authorize and ST12).")
print("  test-evaluate (run_v1b.py test-evaluate, formal mode): formal OK; code_commit OK; start_checks OK (no step 1 "
      "record committed); refuse_if_test_evaluated OK (no result, no marker); authorize -> the same ImplementationFail; "
      "run_test_evaluate: before the marker, a ProtocolStop without a code -> logged, returned (False, "
      "IMPLEMENTATION_FAIL); no experiment record (final_record not reached); the approval of test_evaluation (checked in "
      "begin_test_evaluation) is NOT reached either.")
print("  in-process TG.authorize(fz, clone root): the same reason. evaluate_model(split='test') in the smoke's Run "
      "(smoke mode): refused at its first check (formal only), before any authorization check.")
for k, exp in (("test_generator", EXPECT), ("authorization", EXPECT), ("test_evaluate_command", EXPECT),
               ("evaluate_test", EXPECT_EV)):
    got = ref[k]["reason"]
    print("  %-22s observed: %s" % (k, got))
    T.ok(got == exp, "%s: observed reason == the reason derived from the code" % k)
T.ok("TEST evaluation refused before it began (nothing evaluated): " + EXPECT in ref["test_evaluate_command"]["stdout"]
     and "test-evaluate stopped or refused: IMPLEMENTATION_FAIL" in ref["test_evaluate_command"]["stdout"],
     "test-evaluate stdout: the run_test_evaluate log line with that reason, then 'stopped or refused: IMPLEMENTATION_FAIL'")
T.ok("metrix_e1v1b.errors.ImplementationFail: " + EXPECT in ref["test_generator"]["stderr"],
     "test-generate stderr ends in ImplementationFail with that reason")
print()

# ============================================================================================ against the ruling
print("== against the ruling (acceptance item 2: 「拒绝的原因应为缺少批准，不再是 pending() 非空」) ==")
no_pending = all("interpretations not yet ruled" not in ref[k]["reason"] for k in ("test_generator", "test_evaluate_command",
                                                                                  "authorization"))
T.ok(no_pending, "the reason is no longer 'interpretations not yet ruled by Review Gate: ...' (pending() empty)")
says_approval = any("approval" in ref[k]["reason"] for k in ("test_generator", "test_evaluate_command"))
print("  the stated reason names a missing approval: %s" % says_approval)
T.note("RULING WORDING vs CODE: the two TEST commands refuse with 'IMPLEMENTATION_FAIL: TEST path refused: "
       "metrix/e1-v1b/results/gate0_record.json is not committed at HEAD (protocol 9.5 / ST13: ...)', i.e. at the "
       "first missing RECORD in testgate._records (Gate 0, then Gate D, then the selection freeze record), not at the "
       "missing APPROVAL: testgate.authorize checks the approval of test_generation (approvals.require) only after the "
       "three records are read, and test-evaluate checks the approval of test_evaluation even later "
       "(begin_test_evaluation). In this clone both are missing (no record, no approval), so '缺少批准' is true of the "
       "state but is not the reason the code states. An approval refusal cannot be reached in a smoke: record."
       "pushed_record requires formal-mode records of the freeze commit in the code repository with Gate 0 PASS and "
       "Gate D PASS, while the smoke's records are smoke-mode, NOT_TESTED, in a separate repository; making the approval "
       "the stated reason would need a code change, which ruling item 6 forbids. The part 「不再是 pending() 非空」 holds.")
T.summary()
