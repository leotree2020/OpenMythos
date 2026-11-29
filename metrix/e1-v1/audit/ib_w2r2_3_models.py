# ib_w2r2_3 (item 3): the TEST model set and the parts of each model.
# (a) the auditor's own list from the frozen protocol text (section 5 table row "TEST 评测", section 6.7, 6.8, 9.1 T1-T3,
#     9.5, section 10 step 11) and the frozen JSON (DOSE_SPACE ladder, d0, seeds, S / Y passes; DATA_MANIFEST
#     reported_values, the TEST entry);
# (b) testgate.test_models / _run_checkpoint and the part constants, read with ast (not imported, not run), plus the
#     naming of the selection freeze record (iso.freeze_content) and of run records (train.RunSpec, save_checkpoint);
# (c) the expected values of the two test_12 tests of tests/test_testgate.py: their expressions are evaluated by the
#     auditor's own small evaluator (literals, names, %, |, comprehensions only) and compared with (a) applied to the
#     test inputs.
import ast
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ib_w2r2_lib as L  # noqa: E402

c = L.Checker()
proto = L.frozen_protocol_text()
ds = L.frozen_json("DOSE_SPACE.json")
dm = L.frozen_json("DATA_MANIFEST.json")

L.out("== (a) the protocol text")


def line_with(*needles):
    hits = [ln for ln in proto.splitlines() if all(n in ln for n in needles)]
    return hits[0] if len(hits) == 1 else None


row = line_with("| TEST 评测(第 10 节第 11 步) |")
step11 = line_with("11. 提交 TEST 标记")
t123 = line_with("**TEST 确认**")
s67 = line_with("另外总是保存")
s68 = line_with("TEST 要评测的全部 checkpoint 清单(去重)")
s95 = line_with("写明要评的全部 checkpoint 的 `state_sha256`")
for label, ln in (("5 table", row), ("10 step 11", step11), ("9.1 TEST", t123), ("6.7", s67), ("6.8", s68), ("9.5", s95)):
    L.out("  [%s] %s" % (label, (ln or "NOT FOUND")[:400]))
    c(ln is not None, "protocol line found exactly once: %s" % label)
c("TEST-QA(960 问 × 4)、EM(TEST-QA 的 960 问)、AllCorrect、FPR" in row, "5: every TEST model: TEST-QA, EM, AllCorrect, FPR")
c("N 另做 TRAIN 闭卷(T3)" in row, "5: N also the TRAIN closed book (T3)")
c("括号 checkpoint 与 N 另做 D1 TEST、D2 TEST" in row, "5: bracket checkpoints and N also D1 TEST and D2 TEST")
c("对 N、F@d0、S、Y 与选择冻结记录中的全部 checkpoint 做 TEST 评测,只评一次" in step11,
  "10 step 11: N, F@d0, S, Y and every checkpoint of the selection freeze record, evaluated once")
c("T1 seed-average `Acc(F@d0, TEST-QA, learned)`" in t123 and "T2 S、Y 在 TEST-QA 上" in t123 and
  "T3 N 在 TEST-QA 上" in t123 and "`Acc_CB(N)`" in t123, "9.1: T1 F@d0 TEST-QA; T2 S, Y TEST-QA; T3 N TEST-QA and Acc_CB(N)")
c("F 在 d0 的 3 个 checkpoint" in s67 and "S 与 Y 的最终 checkpoint" in s67, "6.7: F at d0 (3) and S, Y final are always saved")
c("TEST 要评测的全部 checkpoint 清单(去重)" in s68, "6.8: the TEST checkpoint list is deduplicated")
c("重载后重算 `state_sha256` 必须等于标记中的值" in s95 and "同一标记不得第二次评测" in s95,
  "9.5: marker with every state_sha256; reload hash = marker; evaluated once")
tv = [e for e in dm["reported_values"] if "test_evaluation_result.json" in e.get("file", "")]
L.out("  [reported_values TEST] %s" % tv[0]["value"])
c(len(tv) == 1 and "per model per-fact Score, EM, AllCorrect (N also CB)" in tv[0]["value"] and
  "per-window NLL and per-item D2 letter scores of N and every bracket checkpoint" in tv[0]["value"],
  "reported_values: every model Score / EM / AllCorrect, N also CB, N and bracket checkpoints D1 / D2")

ladder, d0 = ds["dose"]["ladder_passes"], ds["dose"]["d0_passes"]
seeds = ds["seeds"]["training_seeds"]
d0_j = ladder.index(d0) + 1                       # protocol 6.4 notation j = 1..10
L.out("  DOSE_SPACE: ladder %s, d0 %d passes = dose point j = %d, seeds %s, S passes %d, Y passes %d" % (
    ladder, d0, d0_j, seeds, ds["controls"]["S"]["passes"], ds["controls"]["Y"]["passes"]))
c(ds["controls"]["S"]["passes"] == ds["controls"]["Y"]["passes"] == d0, "S and Y are trained to d0 (final = d0)")

# the auditor's list. parts: qa = TEST-QA scoring (Acc, Score, AllCorrect, FPR, Spill), em = EM, cb = TRAIN closed
# book, d1 = D1 TEST windows, d2 = D2 TEST items
A_N = {"qa", "em", "cb", "d1", "d2"}
A_FACT = {"qa", "em"}
A_BRACKET = {"qa", "em", "d1", "d2"}


def auditor_models(brackets, run_hash):
    """Own derivation: {name: (hash, parts)}; brackets: [(run, j, hash)]; run_hash: {(run, pass): hash}. Returns
    (models, refusal reason or None)."""
    models = {"N": ("<base>", set(A_N))}
    for s in seeds:
        models["F-seed%d@%d" % (s, d0_j)] = (run_hash[("F-seed%d" % s, d0)], set(A_FACT))
    for m in ("S", "Y"):
        for s in seeds:
            models["%s-seed%d" % (m, s)] = (run_hash[("%s-seed%d" % (m, s), d0)], set(A_FACT))
    for run, j, h in brackets:
        name = "%s@%d" % (run, j)
        if name in models:
            if models[name][0] != h:
                return None, "one checkpoint, two hashes"
            models[name] = (h, models[name][1] | A_BRACKET)
        else:
            models[name] = (h, set(A_BRACKET))
    hs = [v[0] for v in models.values()]
    if len(set(hs)) != len(hs):
        return None, "one hash under two names (evaluated once)"
    return models, None


L.out("== (b) testgate.test_models (ast)")
tg = ast.parse(L.src_text("testgate.py"))
assigns = L.module_assigns(tg)
consts = {k: ast.literal_eval(assigns[k]) for k in ("FACT_PARTS", "N_PARTS", "BRACKET_PARTS")}
L.out("  constants:", consts)
c(set(consts["N_PARTS"]) == A_N, "N_PARTS = auditor's N parts %s" % sorted(A_N))
c(set(consts["FACT_PARTS"]) == A_FACT, "FACT_PARTS = auditor's F@d0 / S / Y parts %s" % sorted(A_FACT))
c(set(consts["BRACKET_PARTS"]) == A_BRACKET, "BRACKET_PARTS = auditor's bracket parts %s" % sorted(A_BRACKET))
F = L.functions(tg)
tm = ast.unparse(F["test_models"])
rc = ast.unparse(F["_run_checkpoint"])
for needle, what in (
        ("d0_index = contract.dose.passes.index(contract.dose.d0) + 1", "F@d0 named by the 1-based dose index of d0"),
        ("models = {'N': {'state_sha256': base_model_sha256, 'parts': list(N_PARTS)}}", "N: the loaded base hash, N_PARTS"),
        ("for s in contract.methods['F'].seeds:", "F at d0 for every F seed"),
        ("models['F-seed%d@%d' % (s, d0_index)] = {'state_sha256': _run_checkpoint(fz, root, tip, 'F-seed%d' % s, contract.dose.d0), 'parts': list(FACT_PARTS)}",
         "F-seed<s>@<d0 index>: hash of the pass-d0 checkpoint of run F-seed<s>, FACT_PARTS"),
        ("for m in ('S', 'Y'):", "S and Y"),
        ("models[name] = {'state_sha256': _run_checkpoint(fz, root, tip, name, contract.methods[m].passes), 'parts': list(FACT_PARTS)}",
         "S / Y-seed<s>: hash of the checkpoint of their last pass, FACT_PARTS"),
        ("for x in selection['test_checkpoints']:", "every checkpoint of the selection freeze record"),
        ("name = '%s@%d' % (x['run'], x['dose_index'])", "bracket named <run>@<dose index>"),
        ("if models[name]['state_sha256'] != x['state_sha256']:", "same name, other hash -> refused"),
        ("models[name]['parts'] = [p for p in BRACKET_PARTS if p in set(BRACKET_PARTS) | set(models[name]['parts'])]",
         "same name, same hash -> one model, union of the parts"),
        ("models[name] = {'state_sha256': x['state_sha256'], 'parts': list(BRACKET_PARTS)}", "other brackets: BRACKET_PARTS"),
        ("if len(set(hashes)) != len(hashes):", "one hash under two names -> refused")):
    c(needle in tm, "test_models: " + what)
for needle, what in (("rel = '%s/runs/%s.json' % (RESULTS, run)", "reads results/runs/<run>.json"),
                     ("rec, _ = _pushed(fz, root, rel, 'run', tip)", "only as a committed and pushed record of kind run"),
                     ("c.get('pass') == k", "selects the checkpoint whose 'pass' is k"),
                     ("if len(hits) != 1 or not FZ.HEX64.fullmatch(", "exactly one, with a 64-hex state_sha256, else refused")):
    c(needle in rc, "_run_checkpoint: " + what)
bt = ast.unparse(F["begin_test_evaluation"])
bt_body = "\n".join(ast.unparse(st) for st in F["begin_test_evaluation"].body[1:])     # without the docstring
c("models = test_models(fz, contract, root, check_checkout(fz, root), recs['selection_freeze'][0], base_model_sha256)" in bt
  and "'models': models" in bt, "begin_test_evaluation: the marker's models are test_models() of the pushed records")
c(bt_body.index("st10_check(") < bt_body.index("test_models(") < bt_body.index("path.write_bytes(blob)"),
  "begin_test_evaluation: ST10 gate, then test_models, then the marker is written")
c([a.arg for a in F["begin_test_evaluation"].args.args][:6] ==
  ["fz", "contract", "authorization", "data", "base_model_sha256", "repo_root"], "begin_test_evaluation takes base_model_sha256")
rq = ast.unparse(F["require_test_session"])
c("if list(parts) != list(m['parts']):" in rq and "if got != m['state_sha256']:" in rq,
  "require_test_session: exactly the marker's parts and its state_sha256")

L.out("== (b) V1-I23 (interpretations.py) says what test_models does")
it = ast.parse(L.src_text("interpretations.py"))
ents = [n for n in it.body if isinstance(n, ast.Assign) and any(getattr(t, "id", "") == "ENTRIES" for t in n.targets)][0]
v23 = [{k.value: v for k, v in zip(d.keys, d.values)} for d in ents.value.elts]
v23 = [d for d in v23 if ast.literal_eval(d["id"]) == "V1-I23"][0]
v23_text = ast.literal_eval(v23["text"])
L.out("  V1-I23 status %s; where %r" % (ast.unparse(v23["status"]), ast.literal_eval(v23["where"])))
L.out("  V1-I23 text: " + v23_text)
for needle in ("derived by testgate.test_models from the pushed records (not given by the caller)",
               "N (qa, em, cb, d1, d2; the hash of the loaded base model)", "F at d0 (named F-seed<s>@<dose index of d0>)",
               "S, Y at their last pass (S-seed<s>, Y-seed<s>), 3 seeds each, with the hashes of their pushed run records (qa, em)",
               "every checkpoint of the selection freeze record named '<run>@<dose index>' (qa, em, d1, d2)",
               "one model with the union of the parts", "two names with one state_sha256 are refused",
               "exactly the parts of the marker, once"):
    c(needle in v23_text, "V1-I23 text: %r" % needle)
c(ast.unparse(v23["status"]) == "PENDING", "V1-I23 is PENDING")

L.out("== (b) naming consistency with the producers of the records")
fc = ast.unparse(L.functions(ast.parse(L.src_text("iso.py")))["freeze_content"])
c("'run': run_name(m, s)" in fc and "'dose_index': j" in fc and "'passes': dose.passes[j - 1]" in fc,
  "iso.freeze_content: test_checkpoints carry run, dose_index j (1-based, passes = ladder[j - 1])")
tr = ast.parse(L.src_text("train.py"))
c("return '%s-seed%d' % (self.method, self.seed)" in ast.unparse(tr), "train.RunSpec.name = '<method>-seed<seed>'")
c("info = {'name': name, 'path': str(path), 'method': spec.method, 'seed': spec.seed, 'pass': k}" in
  ast.unparse(L.functions(tr)["save_checkpoint"]), "train.save_checkpoint info carries 'pass': k (the pass count)")
rv = [e for e in dm["reported_values"] if e.get("file", "").endswith("runs/<run>.json")]
c(len(rv) == 1 and "checkpoints" in [f.strip() for f in rv[0]["field"].split(",")],
  "reported_values: results/runs/<run>.json has the field 'checkpoints' (saved checkpoint state_sha256)")

L.out("== (c) the two test_12 tests (expected values evaluated by the auditor's own evaluator)")
tt = ast.parse(L.test_text("test_testgate.py"))
TF = L.functions(tt)


class Ev:
    """Small evaluator for literal expressions: constants, tuples / lists / sets, names of env, attribute names of env,
    '%' on str, '|' on sets, '+' on ints, set / list comprehensions over evaluated iterables, list() / set() / len()."""

    def __init__(self, env):
        self.env = env

    def __call__(self, n, env=None):
        env = env if env is not None else self.env
        if isinstance(n, ast.Constant):
            return n.value
        if isinstance(n, (ast.Tuple, ast.List)):
            return (tuple if isinstance(n, ast.Tuple) else list)(self(e, env) for e in n.elts)
        if isinstance(n, ast.Set):
            return {self(e, env) for e in n.elts}
        if isinstance(n, (ast.Name, ast.Attribute)):
            return env[ast.unparse(n)]
        if isinstance(n, ast.BinOp):
            a, b = self(n.left, env), self(n.right, env)
            if isinstance(n.op, ast.Mod) and isinstance(a, str):
                return a % b
            if isinstance(n.op, ast.BitOr) and isinstance(a, set):
                return a | b
            if isinstance(n.op, ast.Add) and isinstance(a, int):
                return a + b
        if isinstance(n, (ast.SetComp, ast.ListComp)):
            res = []

            def rec(gens, e):
                if not gens:
                    res.append(self(n.elt, e))
                    return
                g = gens[0]
                for v in self(g.iter, e):
                    e2 = dict(e)
                    e2[ast.unparse(g.target)] = v
                    rec(gens[1:], e2)
            rec(n.generators, env)
            return set(res) if isinstance(n, ast.SetComp) else res
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in ("list", "set", "len") and len(n.args) == 1:
            return {"list": list, "set": set, "len": len}[n.func.id](self(n.args[0], env))
        raise ValueError("unsupported expression %s" % ast.unparse(n))


env = {"TG.N_PARTS": consts["N_PARTS"], "TG.FACT_PARTS": consts["FACT_PARTS"], "TG.BRACKET_PARTS": consts["BRACKET_PARTS"],
       "d0": d0_j}
ev = Ev(env)
# the test inputs: records() (run records of F, S, Y with one checkpoint at pass 11 and hash _h(i)) and its bracket
rec_src = ast.unparse(TF["records"])
c("bracket=('L-seed101', 3, 'ab' * 32)" in rec_src, "records(): default bracket ('L-seed101', 3, 'ab' * 32)")
c("for i, run in enumerate(('%s-seed%d' % (m, s) for m in ('F', 'S', 'Y') for s in (101, 202, 303))):" in rec_src and
  "checkpoints=[{'pass': 11, 'state_sha256': _h(i)}]" in rec_src,
  "records(): run records F, S, Y x (101, 202, 303) in this order, one checkpoint at pass 11 with hash _h(i)")
c("return '%064x' % (i + 1)" in ast.unparse(TF["_h"]), "_h(i) = '%064x' % (i + 1)")
runs = ["%s-seed%d" % (mm, s) for mm in ("F", "S", "Y") for s in (101, 202, 303)]
h = lambda i: "%064x" % (i + 1)
run_hash = {(r, 11): h(i) for i, r in enumerate(runs)}
c(d0 == 11 and d0_j == 7, "the test's pass 11 is d0; the d0 dose index is 7")

L.out("  -- test_12_st10_marker_and_evaluated_once")
t1 = TF["test_12_st10_marker_and_evaluated_once"]
asserts = [s for s in t1.body if isinstance(s, ast.Assert)]
for s in asserts[:3]:
    L.out("     ", ast.unparse(s).replace("\n", " "))
mine, why = auditor_models([("L-seed101", 3, "ab" * 32)], run_hash)
L.out("     auditor: %d models %s" % (len(mine), sorted(mine)))
a0 = asserts[0].test
c(isinstance(a0, ast.Compare) and ast.unparse(a0.left) == "set(models)", "assert 1 compares set(models)")
expect_set = ev(a0.comparators[0])
c(expect_set == set(mine), "assert 1: the test's model set = auditor's set (%d names)" % len(expect_set))
a1 = asserts[1].test
c(ast.unparse(a1.left) == "models['N']" and ast.unparse(a1.comparators[0]) == "{'state_sha256': sha, 'parts': list(TG.N_PARTS)}"
  and set(consts["N_PARTS"]) == mine["N"][1], "assert 2: N has the base hash and N_PARTS = auditor's N parts")
a2 = asserts[2].test
parts_l = ev(a2.values[0].comparators[0])
parts_s = ev(a2.values[1].comparators[0])
c(ast.unparse(a2.values[0].left) == "models['L-seed101@3']['parts']" and set(parts_l) == mine["L-seed101@3"][1],
  "assert 3a: L-seed101@3 parts %s = auditor's" % parts_l)
c(ast.unparse(a2.values[1].left) == "models['S-seed202']['parts']" and set(parts_s) == mine["S-seed202"][1],
  "assert 3b: S-seed202 parts %s = auditor's" % parts_s)
t1s = ast.unparse(t1)
c("for name in models:\n        if name != 'N':\n            TG.claim_checkpoint(s, name)" in t1s and
  "TG.finish_test_evaluation(" in t1s and "with pytest.raises(TG.TestAlreadyEvaluated):" in t1s,
  "every marker model is claimed before finish; a second begin is TestAlreadyEvaluated")

L.out("  -- test_12_test_models_union_and_duplicates")
t2 = TF["test_12_test_models_union_and_duplicates"]
t2s = ast.unparse(t2)
L.out("     docstring:", ast.get_docstring(t2).replace("\n", " "))
union, why = auditor_models([("F-seed202", d0_j, h(1))], run_hash)
L.out("     auditor (bracket F-seed202@7 with the run record's hash _h(1)): %d models; F-seed202@7 = %s" % (
    len(union), (union["F-seed202@7"][0][-4:], sorted(union["F-seed202@7"][1]))))
asserts2 = [s for s in t2.body if isinstance(s, ast.Assert)]
u0 = asserts2[0].test
lhs = ast.unparse(u0.left)
rhs = ast.unparse(u0.comparators[0])
c(lhs == "models['F-seed202@%d' % d0]" and rhs == "{'state_sha256': _h(1), 'parts': list(TG.BRACKET_PARTS)}" and
  union["F-seed202@7"] == (h(1), set(consts["BRACKET_PARTS"])),
  "assert 1: F-seed202@7 = one model, run-record hash, parts = union = BRACKET_PARTS (auditor: %s)" % sorted(union["F-seed202@7"][1]))
u1 = asserts2[1].test
c(ast.unparse(u1) == "len(models) == 1 + 9" and len(union) == 10, "assert 2: 1 + 9 models (auditor: %d)" % len(union))
dup, why_dup = auditor_models([("L-seed303", 2, h(4))], run_hash)
L.out("     auditor: bracket L-seed303@2 with _h(4) (= %s's hash) -> %s" % (runs[4], why_dup))
c(dup is None and runs[4] == "S-seed202" and "{'run': 'L-seed303', 'dose_index': 2, 'state_sha256': _h(4)}" in t2s and
  "with pytest.raises(ImplementationFail, match='same state_sha256'):" in t2s,
  "duplicate hash under two names: test expects refusal, auditor refuses")
oth, why_oth = auditor_models([("F-seed202", d0_j, "ef" * 32)], run_hash)
L.out("     auditor: bracket F-seed202@7 with 'ef'*32 (run record says _h(1)) -> %s" % why_oth)
c(oth is None and "with pytest.raises(ImplementationFail, match='differs from the run record'):" in t2s,
  "one name, two hashes: test expects refusal, auditor refuses")
doc = ast.get_docstring(t2)
missing_case = "a missing run record is refused" in doc and "_run_checkpoint" not in t2s and \
    not re.search(r"runs/.*unlink|del .*runs|no single checkpoint", t2s)
L.out("     docstring names 'a missing run record is refused'; a case in the body: %s" % (not missing_case))
alltests = "".join(L.test_text(p.rsplit("/", 1)[1]) for p in L.tree_paths(L.TREE, L.TESTS) if p.endswith(".py"))
L.out("     tests matching the refusal texts of _run_checkpoint ('no single checkpoint', 'is not committed' for runs/):",
      len(re.findall(r"no single checkpoint|runs/[^\n]*not committed", alltests)))
c(True, "recorded (MINOR, see report): the docstring names a missing-run-record case the body does not exercise")
sys.exit(c.result())
