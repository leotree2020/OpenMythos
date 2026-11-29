# ib_w2_3: reported_values (protocol v1 section 14; DATA_MANIFEST.json reported_values at the freeze commit).
# (a) the auditor parses every entry's files ('A and B' = two paths) and fields (comma separated) and compares them
#     with the Executor's reports/impl/b/cases2/reported_values.json ("entries"), and the union of fields per result
#     file with its "required_fields" (kind -> file read from record.py's KIND_FILES literal with ast.literal_eval);
# (b) code reading of termination.py (review tree, parsed with ast; not run): does check() visit every entry, every
#     file pattern and every field?
import ast
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ib_w2_lib as L  # noqa: E402

c = L.Checker()
dm = L.frozen_json("DATA_MANIFEST.json")
rv = dm["reported_values"]
L.out("== (a) DATA_MANIFEST.json reported_values (freeze commit): %d entries" % len(rv))
mine = []
for e in rv:
    files = [f.strip() for f in e["file"].split(" and ")]
    fields = [f.strip() for f in e["field"].split(",")]
    mine.append({"value": e["value"], "files": files, "fields": fields})
    L.out("  %-62s files %s fields %s" % (e["value"][:62], files, fields))
c(all(f.startswith("metrix/e1-v1/") for e in mine for f in e["files"]), "every file is under metrix/e1-v1/")
c(all(f and " " not in f for e in mine for f in e["fields"]), "every field is a single token")

ex = L.case2("reported_values.json")
c(len(ex["entries"]) == len(mine), "Executor entries %d = auditor %d" % (len(ex["entries"]), len(mine)))
diff = [(i, a, b) for i, (a, b) in enumerate(zip(mine, ex["entries"])) if a != b]
for i, a, b in diff:
    L.out("  DIFF entry %d: auditor %s / Executor %s" % (i, a, b))
c(not diff, "every entry equal (value, files, fields; same order)")

# required fields per record kind
rec_tree = L.src_ast("record.py")
kind_files = None
for node in rec_tree.body:
    if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "KIND_FILES" for t in node.targets):
        kind_files = ast.literal_eval(node.value)
rel_results = "metrix/e1-v1/results/"
L.out("record.py KIND_FILES:", kind_files)
c(kind_files is not None, "KIND_FILES literal found in record.py")
union = {}
for e in mine:
    for f in e["files"]:
        union.setdefault(f, [])
        union[f] += [x for x in e["fields"] if x not in union[f]]
json_files = [f for f in union if f.endswith(".json") and "*" not in f]
L.out("auditor: result JSON files named by reported_values and the union of their fields:")
for f in json_files:
    L.out("  %-58s %s" % (f, union[f]))
c(sorted(rel_results + v for v in kind_files.values()) == sorted(json_files),
  "KIND_FILES covers exactly the %d result JSON files named by reported_values (patterns '*' excluded)" % len(json_files))
for kind, name in kind_files.items():
    want = union.get(rel_results + name)
    got = ex["required_fields"].get(kind)
    c(want == got, "required_fields[%s] (%s) = %s" % (kind, name, got))
others = [f for f in union if f not in json_files]
L.out("patterns / directories / non-JSON names:", {f: union[f] for f in others})

L.out("== (b) termination.py (review tree; code reading with ast, not run)")
src = L.src_text("termination.py")
tree = ast.parse(src)
fns = L.functions(tree)
c("check" in fns and "_files" in fns and "main" in fns, "functions check, _files, main present")
chk = ast.unparse(fns["check"])
fil = ast.unparse(fns["_files"])
mn = ast.unparse(fns["main"])
for frag, what in [
        ("for e in R.reported_entries(fz):", "check() iterates over every reported_values entry (record.reported_entries)"),
        ("for pat in e['files']:", "every file pattern of an entry is expanded (_files)"),
        ("missing = [f for f in e['fields'] if not isinstance(obj, dict) or f not in obj]",
         "every field of the entry is required as a top-level key of each JSON file"),
        ("if not p.is_file():", "a missing file is a problem"),
        ("json.loads(p.read_text(encoding='utf-8'))", "a JSON file that does not parse is a problem"),
        ("'result': 'PASS' if not problems else 'FAIL'", "result PASS only without problems")]:
    c(frag in chk, what)
for frag, what in [
        ("if '<run>' in pattern:", "results/runs/<run>.json expanded"),
        ("pattern.replace('<run>', s.name)", "one file per run of the plan"),
        ("want = 2", "experiment_record_*.json: at least 2 files (protocol 14 '写两份')"),
        ("if pattern.endswith('/'):", "a directory pattern (results/test_details/) is a directory check")]:
    c(frag in fil, what)
c("sys.exit(0 if out['result'] == 'PASS' else 1)" in mn and "print('RESULT: %s' % out['result'])" in mn,
  "main prints RESULT and exits non-zero on FAIL")
c("not any(p.iterdir())" in chk, "a directory must be non-empty")
# the run plan the <run> pattern uses: train.run_plan (code reading)
tr = ast.unparse(L.functions(L.src_ast("train.py"))["run_plan"])
c("for m in ('Z0', 'P+')" in tr and "RunSpec('F', s) for s in seeds" in tr and "for m in ('S', 'Y')" in tr
  and "for m in ('L', 'A')" in tr, "train.run_plan = Z0, P+ (their seeds), F, S, Y, L, A x 3 seeds")
c(dm and L.frozen_json("DOSE_SPACE.json")["counts"]["total_training_runs"] == 21,
  "DOSE_SPACE counts.total_training_runs = 21 (train.check_plan_count compares the plan with it)")
# the data-auditor's own entry
c("if is_auditor and (not include_auditor):" in chk and "return ([(f, 'any') for f in found]" in fil,
  "audit/termination_check.*: 'pending' unless include_auditor; then presence only ('any': the field 'result' is not "
  "looked up)")
# the directory pattern: fields of the entry are checked on the JSON file of the same entry only
c("if kind == 'dir':" in chk and "continue" in chk, "results/test_details/: presence and non-empty only (its entry's "
  "fields are checked on test_evaluation_result.json)")
L.out("reading: termination.check visits every entry and file pattern of reported_values; for every JSON file it requires"
      " every field as a top-level key; '<run>' -> the 21 runs of train.run_plan; '*' -> >= 2 experiment records; a"
      " directory must exist and be non-empty; the data-auditor's termination_check.* is pending or checked for"
      " presence only. It checks presence, not the nested content of a field (protocol 14 (1); the recomputation of"
      " (2) is the data-auditor's).")
sys.exit(c.result())
