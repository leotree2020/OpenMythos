# ib_w2r2_5 (item 5): termination.check's new block and V1-I24, against the reported_values entry of
# results/st10_record.json in DATA_MANIFEST.json ("counts": Executor and data-auditor) and protocol sections 3 and 10
# step 10. Code reading only (ast / text of git blobs); the Pilot precedent is checked by the top-level keys of two Pilot
# count records (no TEST row exists in them; nothing of V1 TEST exists or is read).
import ast
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ib_w2r2_lib as L  # noqa: E402

c = L.Checker()
proto = L.frozen_protocol_text()
dm = L.frozen_json("DATA_MANIFEST.json")

L.out("== the frozen texts")
e = [x for x in dm["reported_values"] if x.get("file") == "metrix/e1-v1/results/st10_record.json"]
c(len(e) == 1, "reported_values has one entry for results/st10_record.json")
e = e[0]
L.out("  reported_values: value %r; file %r; field %r" % (e["value"], e["file"], e["field"]))
c("TEST-part counts L3a, L3b, L4, L5, L6, L8 (Executor and data-auditor)" in e["value"] and
  [f.strip() for f in e["field"].split(",")] == ["counts", "files", "exclusions"],
  "the entry: one file, fields counts / files / exclusions; counts described as 'Executor and data-auditor'")
s3 = [ln for ln in proto.splitlines() if ln.startswith("**时机**") and "由 Executor 与 data-auditor 各自计算" in ln]
st10 = [ln for ln in proto.splitlines() if ln.startswith("10. 生成 `test_qa.jsonl`")]
L.out("  [3 时机] ...%s..." % s3[0][s3[0].index("L6、L8 的 TEST 部分"):s3[0].index("→ ST10") + 6] if s3 else "  [3] NOT FOUND")
L.out("  [10 step 10] %s" % (st10[0] if st10 else "NOT FOUND"))
c(len(s3) == 1 and "L6、L8 的 TEST 部分" in s3[0] and "两者结果须一致" in s3[0],
  "protocol 3: only L6, L8 TEST parts are computed by both Executor and data-auditor; the two must agree")
c(len(st10) == 1 and "L6、L8 由 Executor 与 data-auditor 各自计算,ST10" in st10[0] and "记录 `results/st10_record.json`" in st10[0],
  "protocol 10 step 10: L6, L8 by both; the step's record is results/st10_record.json")

L.out("== V1-I24 (interpretations.py, review tree)")
it = ast.parse(L.src_text("interpretations.py"))
ents = [n for n in it.body if isinstance(n, ast.Assign) and any(getattr(t, "id", "") == "ENTRIES" for t in n.targets)][0]
v24 = None
for d in ents.value.elts:
    kv = {k.value: v for k, v in zip(d.keys, d.values)}
    if ast.literal_eval(kv["id"]) == "V1-I24":
        v24 = {k: (ast.unparse(v) if k == "status" else ast.literal_eval(v)) for k, v in kv.items()}
c(v24 is not None, "V1-I24 exists")
for k in ("status", "stage", "where", "protocol", "text"):
    L.out("  %-8s %s" % (k, v24[k]))
c(v24["status"] == "PENDING", "V1-I24 is PENDING (for Review Gate)")
c("st10_record.json counts" in v24["protocol"] and "'Executor and data-auditor'" in v24["protocol"],
  "V1-I24 cites the reported_values wording it departs from")

L.out("== V1-I24's claims against the code")
tg = ast.parse(L.src_text("testgate.py"))
TF = L.functions(tg)
A = L.module_assigns(tg)
fz_src = L.src_text("frozen.py")
v1_rel = re.search(r'^V1_REL = "([^"]+)"$', fz_src, re.M).group(1)
aud_rel = ast.unparse(A["AUDITOR_COUNTS_REL"])
L.out("  testgate.AUDITOR_COUNTS_REL = %s ; frozen.V1_REL = %r" % (aud_rel, v1_rel))
c(aud_rel == "FZ.V1_REL + '/audit/st10_test_counts.json'" and v1_rel == "metrix/e1-v1",
  "claim 'its own committed file audit/st10_test_counts.json': AUDITOR_COUNTS_REL = metrix/e1-v1/audit/st10_test_counts.json")
sr = ast.unparse(TF["st10_record"])
lk = ast.parse(L.src_text("leakage.py"))
test_checks = ast.literal_eval(L.module_assigns(lk)["TEST_CHECKS"])
c("counts = {c: report['checks'][c]['value'] for c in LK.TEST_CHECKS}" in sr and "'counts': counts" in sr and
  test_checks == ("L3a", "L3b", "L4", "L5", "L6", "L8"),
  "claim 'its field counts holds the Executor's TEST-part counts': st10_record counts = the step-10 report of %s" % (test_checks,))
td = ast.unparse(L.functions(ast.parse(L.src_text("test_data.py")))["main"])
c("TG.write_st10_record(fz, auth, report, blobs, exclusions, root)" in td and "report = LK.run_test_part(" in td,
  "claim 'written by the step 10 driver': test_data.main writes it from leakage.run_test_part's report")
ac = ast.unparse(TF["auditor_counts_record"])
c("'L6': l6, 'L8': l8" in ac and "'general_test_sha256': general_test_sha256, 'd2_test_sha256': d2_test_sha256" in ac,
  "the auditor file layout: L6, L8 plus the sha256 of the two TEST files it counted")
sc = ast.unparse(TF["st10_check"])
c("aud, aud_sha = _committed(root, AUDITOR_COUNTS_REL" in sc and "sorted(v) == ['D1', 'D2']" in sc and
  "STP.st10(fz, contract, rec['counts'], a_counts" in sc and "return (rec_sha, aud_sha)" in sc,
  "claim 'which the ST10 gate reads': st10_check reads the committed file, needs {D1, D2} counts, compares in stops.st10")
bt = ast.unparse(TF["begin_test_evaluation"])
c("'auditor_counts_sha256': aud_sha" in bt, "claim 'the TEST marker binds by sha256': marker auditor_counts_sha256")
pil = L.blob(L.HEAD, "metrix/e1-pilot/audit/st10_l6_test_count.json")
pil_rec = L.blob(L.HEAD, "metrix/e1-pilot/results/st10_record.json")
pk = sorted(json.loads(pil)) if pil else None
prk = json.loads(pil_rec) if pil_rec else {}
L.out("  Pilot audit/st10_l6_test_count.json keys %s; Pilot results/st10_record.json counts keys %s" % (
    pk, sorted(prk.get("counts", {}))))
c(pk is not None and "l6_test_count" in pk and sorted(prk.get("counts", {})) == ["L3a", "L3b", "L4", "L5", "L6"],
  "claim 'as the Pilot's audit/st10_l6_test_count.json': in the Pilot the ST10 record held the Executor's counts and "
  "the auditor's count was its own file")

L.out("== termination.check (review tree)")
tm = ast.parse(L.src_text("termination.py"))
chk = L.functions(tm)["check"]
chk_s = ast.unparse(chk)
blk = chk_s[chk_s.index("st10 = root"):chk_s.index("return {'result'")]
L.out("  new block:\n    " + blk.strip().replace("\n", "\n    "))
c("st10 = root / R.RESULTS_REL / 'st10_record.json'" in blk and "aud = root / FZ.V1_REL / 'audit' / 'st10_test_counts.json'" in blk,
  "the block's paths: results/st10_record.json and metrix/e1-v1/audit/st10_test_counts.json (= AUDITOR_COUNTS_REL)")
c("if st10.is_file() and (not aud.is_file()):" in blk, "the auditor file is required whenever st10_record.json exists")
reads_aud = [n for n in ast.walk(chk) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and
             ast.unparse(n.func.value) == "aud" and n.func.attr in ("read_text", "read_bytes", "open")]
L.out("  calls on `aud` inside check():", sorted({ast.unparse(n.func) for n in ast.walk(chk) if isinstance(n, ast.Call)
                                                 and isinstance(n.func, ast.Attribute) and ast.unparse(n.func.value) == "aud"}))
c(not reads_aud, "termination.check does not open or parse the auditor file: presence only (no kind / L6 / L8 / sha256 "
  "fields, not that it is committed)")
c("for e in R.reported_entries(fz):" in chk_s and "obj = json.loads(p.read_text(encoding='utf-8'))" in chk_s and
  "missing = [f for f in e['fields'] if not isinstance(obj, dict) or f not in obj]" in chk_s,
  "st10_record.json itself is parsed through the reported_values loop (fields counts, files, exclusions present)")
c("'TEST-part counts of the data-auditor (V1-I24)'" in blk, "the problem text names V1-I24")
tt = ast.parse(L.test_text("test_termination.py"))
t14 = ast.unparse(L.functions(tt)["test_14_the_data_auditor_counts_are_required_with_the_st10_record"])
c("assert TM.check(fz, tmp_path)['result'] == 'PASS'" in t14 and ".unlink()" in t14 and
  "'st10_test_counts.json missing' in p['problem']" in t14, "test: '{}' as the auditor file passes; removing it fails")

L.out("== the wording of V1-I24 against the code")
text = v24["text"]
claim_reads = "The termination check reads both files" in text
L.out("  V1-I24 says 'The termination check reads both files': %s; code: parses st10_record.json, is_file() only for the "
      "auditor file" % claim_reads)
c(claim_reads and not reads_aud, "recorded (MINOR): 'reads both files' overstates termination.check, which only checks "
  "that the auditor file exists")
c("termination" not in v24["where"], "recorded (MINOR): V1-I24 'where' (%s) does not name termination.check" % v24["where"])
c("st10_record.json" in e["file"] and "audit/st10_test_counts.json" not in json.dumps(dm["reported_values"]),
  "reported_values names only results/st10_record.json; the second file is added by V1-I24 (PENDING), not by the manifest")
sys.exit(c.result())
