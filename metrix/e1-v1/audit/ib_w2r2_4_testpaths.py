# ib_w2r2_4 (item 4): the round-2 changes add no path that generates, reads or counts TEST; the tests still use
# artificial TEST rows only and open no TEST source file's content. Code reading only (ast / text of git blobs of the
# round-1 and round-2 trees); nothing of the Executor is imported or run; no TEST source is opened.
#   (A) added lines of the review diff (src, tests): TEST names and I/O calls
#   (B) the changed functions: every call, every file access
#   (C) the TEST paths of round 1 are byte-identical in round 2; their refusals still come first
#   (D) the current state: PENDING entries, no results/, no TEST approval
#   (E) the tests: FAKE rows unchanged; per-file counts of TEST source names unchanged; new test data artificial
import ast
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ib_w2r2_lib as L  # noqa: E402

c = L.Checker()
TEST_NAMES = ["test_qa.jsonl", "general_test.jsonl", "d2_test.jsonl", "test-00000-of-00001.parquet", "eval_sets.jsonl",
              "ARC-Challenge/test", "ARC-Easy/test", "test_evaluation_result.json", "test_details"]
TEST_FUNCS = ["build_d1_test", "build_d2_test", "build_test_qa", "run_test_part", "_read_items", "_rows_of_split",
              "evaluate_model", "score_qa", "score_d2", "general_windows", "write_st10_record"]
IO = ["open(", "read_text(", "read_bytes(", "json.load(", "read_parquet", "pq.", "pyarrow", ".glob(", "iterdir(",
      "subprocess", "_git(", "_pushed(", "_committed(", "committed_json(", "pushed_record("]

L.out("== (A) added lines of git diff %s %s under src/ and tests/" % (L.TREE_R1[:12], L.TREE[:12]))
diff = L.git("diff", "-U0", L.TREE_R1, L.TREE, "--", L.P + "src", L.P + "tests").decode("utf-8")
cur, added = None, []
for ln in diff.splitlines():
    m = re.match(r"^\+\+\+ b/(\S+)", ln)
    if m:
        cur = m.group(1)
        continue
    m = re.match(r"^@@ -\S+ \+(\d+)(?:,\d+)? @@", ln)
    if m:
        n = int(m.group(1))
        continue
    if ln.startswith("+") and not ln.startswith("+++"):
        added.append((cur, n, ln[1:]))
        n += 1
L.out("added lines: %d in %d files" % (len(added), len({a[0] for a in added})))
hits_names = [(f, n, t.strip()) for f, n, t in added if any(x in t for x in TEST_NAMES)]
hits_funcs = [(f, n, t.strip()) for f, n, t in added if any(re.search(r"\b%s\(" % x, t) for x in TEST_FUNCS)]
hits_io = [(f, n, t.strip()) for f, n, t in added if any(x in t for x in IO)]
for label, hs in (("TEST names", hits_names), ("TEST functions", hits_funcs), ("I/O calls", hits_io)):
    L.out("  added lines with %s: %d" % (label, len(hs)))
    for f, n, t in hs:
        L.out("    %s:%d: %s" % (f.rsplit("/", 1)[1], n, t[:150]))
c(not hits_names, "no added line names a TEST file or TEST source")
c(not hits_funcs, "no added line calls a TEST generator / TEST reader / TEST scorer")
src_io = sorted({(f.rsplit("/", 1)[1], t) for f, n, t in hits_io if f.startswith(L.SRC)})
test_io = sorted({(f.rsplit("/", 1)[1], t) for f, n, t in hits_io if f.startswith(L.TESTS)})
c(src_io == [("testgate.py", 'rec, _ = _pushed(fz, root, rel, "run", tip)')],
  "src: the only new read is the pushed run record results/runs/<run>.json in testgate._run_checkpoint "
  "(termination's new lines use is_file() only, see (B))")
c(test_io == [("test_testgate.py", 'models = json.loads((root / TG.MARKER_REL).read_text(encoding="utf-8"))["models"]')],
  "tests: the only new read is the TEST marker JSON of the throw-away repository (model names and hashes, no TEST row)")

L.out("== (B) the changed functions (round-2 tree): calls and file accesses")
mods = {n: ast.parse(L.src_text(n)) for n in ("testgate.py", "termination.py", "stops.py", "gate.py", "iso.py")}
FN = {n: L.functions(t) for n, t in mods.items()}
changed = [("testgate.py", "_run_checkpoint"), ("testgate.py", "test_models"), ("testgate.py", "begin_test_evaluation"),
           ("termination.py", "check"), ("stops.py", "action"), ("gate.py", "gate_m"), ("iso.py", "acq_test"),
           ("iso.py", "match_status"), ("iso.py", "_exact")]
bad_calls = set(TEST_FUNCS) | {"open", "json.load", "pd.read_parquet", "pq.read_table", "pq.ParquetFile"}
for mod, fn in changed:
    calls = [d for _, d in L.calls_in(FN[mod][fn])]
    uniq = sorted(set(calls))
    L.out("  %s.%s calls: %s" % (mod[:-3], fn, uniq))
    c(not [d for d in uniq if d.rsplit(".", 1)[-1] in bad_calls or d in bad_calls],
      "%s.%s: no TEST generator / reader / scorer, no open() / json.load / parquet reader" % (mod[:-3], fn))
    strs = [s for s in L.strings_in(FN[mod][fn]) if any(x in s for x in TEST_NAMES)]
    c(not strs, "%s.%s: no TEST file name in its strings" % (mod[:-3], fn))
rc = ast.unparse(FN["testgate.py"]["_run_checkpoint"])
c("rel = '%s/runs/%s.json' % (RESULTS, run)" in rc, "_run_checkpoint reads only results/runs/<run>.json (a DEV-era run record)")
tc = ast.unparse(FN["termination.py"]["check"])
new_block = tc[tc.index("st10 = root"):]
L.out("  termination.check new block: " + new_block.replace("\n", " | ")[:400])
c("st10.is_file() and (not aud.is_file())" in new_block and "read" not in new_block,
  "termination.check new block: is_file() of results/st10_record.json and of audit/st10_test_counts.json only")
sa = ast.unparse(FN["stops.py"]["action"])
c("fz.protocol_text" in sa and "contract.pilot.protocol_text" in sa and "open(" not in sa,
  "stops.action reads only the frozen V1 and Pilot protocol texts held in memory")

L.out("== (C) the TEST paths of round 1 are unchanged")
for p in ("test_data.py", "damage_data.py", "leakage.py", "evaluate.py", "data.py", "record.py", "approvals.py",
          "interpretations.py", "frozen.py"):
    same = L.blob_id(L.TREE_R1, L.SRC + p) == L.blob_id(L.TREE, L.SRC + p)
    L.out("  %-20s same blob in both trees: %s" % (p, same))
    if p == "interpretations.py":
        continue
    c(same, "%s unchanged (its TEST paths and refusal order as audited in round 1)" % p)
tg1, tg2 = (L.functions(ast.parse(L.src_text("testgate.py", rev))) for rev in (L.TREE_R1, L.TREE))
for fn in ("authorize", "verify", "_records", "st10_record", "write_st10_record", "st10_check", "refuse_if_marker",
           "require_test_session", "claim_checkpoint", "finish_test_evaluation", "refuse_if_st10_record"):
    c(ast.unparse(tg1[fn]) == ast.unparse(tg2[fn]), "testgate.%s identical in both trees" % fn)
au = [ast.unparse(s) for s in tg2["authorize"].body[1:3]]
c(au == ["root = Path(repo_root)", "problem = INT.pending_problem()"], "authorize: the PENDING check comes first")
bt = [ast.unparse(s) for s in tg2["begin_test_evaluation"].body[1:]]
order = [i for i, s in enumerate(bt) if any(k in s for k in ("refuse_if_marker(", "verify(", "AP.require(", "st10_check(",
                                                                  "test_models(", "write_bytes("))]
L.out("  begin_test_evaluation order:", [bt[i][:60] for i in order])
c([k for k in ("refuse_if_marker(", "verify(", "AP.require(", "st10_check(", "test_models(", "write_bytes(")
   if any(k in bt[i] for i in order)] == ["refuse_if_marker(", "verify(", "AP.require(", "st10_check(", "test_models(",
                                         "write_bytes("],
  "begin_test_evaluation: marker/result check, authorization, approval, ST10, models, then the marker")

L.out("== (D) current state")
it = ast.parse(L.src_text("interpretations.py"))
ents = [n for n in it.body if isinstance(n, ast.Assign) and any(getattr(t, "id", "") == "ENTRIES" for t in n.targets)][0]
st = {}
for d in ents.value.elts:
    kv = {k.value: v for k, v in zip(d.keys, d.values)}
    st[kv["id"].value] = ast.unparse(kv["status"])
pend = [k for k, v in st.items() if v == "PENDING"]
L.out("  interpretations: %d entries, PENDING %d: %s" % (len(st), len(pend), pend))
c("V1-I24" in pend and len(pend) == 18, "18 PENDING entries (V1-I7 .. V1-I24, V1-I24 new): the TEST generator refuses")
res_t = L.tree_paths(L.TREE, L.P + "results")
c(not res_t and not os.path.exists(os.path.join(L.V1, "results")), "no results/ in the review tree or the working tree")
appr = L.tree_paths(L.TREE, L.P + "approvals")
L.out("  approvals in the review tree:", [a.rsplit("/", 1)[1] for a in appr])
c(not [a for a in appr if re.search(r"test_(generation|evaluation)", a)], "no approval of test_generation / test_evaluation")
c(not os.path.exists(os.path.join(L.V1, "audit", "st10_test_counts.json")), "no audit/st10_test_counts.json (no TEST count exists)")

L.out("== (E) the tests")
tt1, tt2 = (ast.parse(L.test_text("test_testgate.py", rev)) for rev in (L.TREE_R1, L.TREE))
fake = lambda t: [ast.unparse(n) for n in t.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "FAKE"]
c(fake(tt1) == fake(tt2) and len(fake(tt2)) == 1, "test_testgate.FAKE (literal artificial TEST rows) identical in both trees")
L.out("  FAKE =", fake(tt2)[0][:300])
for p in ("conftest.py", "test_st12.py", "test_leakage.py", "test_damage_data.py", "test_data_hashes.py"):
    c(L.blob_id(L.TREE_R1, L.TESTS + p) == L.blob_id(L.TREE, L.TESTS + p), "tests/%s unchanged" % p)
names_diff = []
for p in sorted(set(L.tree_paths(L.TREE, L.TESTS)) | set(L.tree_paths(L.TREE_R1, L.TESTS))):
    if not p.endswith(".py"):
        continue
    b1, b2 = L.blob(L.TREE_R1, p), L.blob(L.TREE, p)
    for nm in TEST_NAMES:
        n1 = b1.decode("utf-8").count(nm) if b1 else 0
        n2 = b2.decode("utf-8").count(nm) if b2 else 0
        if n1 != n2:
            names_diff.append((p.rsplit("/", 1)[1], nm, n1, n2))
L.out("  per-file counts of TEST source names that changed:", names_diff or "none")
c(not names_diff, "no test file gained or lost a mention of a TEST source name")
rec2 = ast.unparse(L.functions(tt2)["records"])
c("checkpoints=[{'pass': 11, 'state_sha256': _h(i)}]" in rec2 and "test_qa" not in rec2,
  "test_testgate.records(): artificial run records (hashes _h(i)), no TEST content")
tm2 = ast.unparse(L.functions(ast.parse(L.test_text("test_termination.py")))["_tree"])
c("(root / 'metrix/e1-v1/audit/st10_test_counts.json').write_text('{}', encoding='utf-8')" in tm2,
  "test_termination._tree(): the auditor's count file is an artificial '{}' in tmp_path")
for p in ("test_gate.py", "test_iso.py", "test_stops.py"):
    t = L.test_text(p)
    c(not [nm for nm in TEST_NAMES if nm in t], "tests/%s names no TEST source" % p)
sys.exit(c.result())
