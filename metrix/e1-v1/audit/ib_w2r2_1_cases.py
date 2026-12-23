# ib_w2r2_1 (item 1): the inputs of round-1 items 1-3 (reports/impl/b/cases2/gate_m_cases.json, st11_case.json,
# reported_values.json) have the same git blob in the round-2 tree as in the round-1 tree, equal the working tree, and
# equal the sha256 values of the Executor's Part D rerun (t7_round1_fixes.txt). Also: cases2.py (their generator) is
# unchanged; the round-1 auditor scripts read these files from the round-1 tree and their recorded stdout (round-1
# run log) is unchanged on disk, so the round-1 recomputation (gate_m 0 mismatches, ST11 equal, reported_values equal)
# applies to these bytes.
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ib_w2r2_lib as L  # noqa: E402

c = L.Checker()
t7 = L.blob(L.TREE, L.P + "reports/impl/b/t7_round1_fixes.txt").decode("utf-8")
part_d = t7.split("## Part D", 1)[1]
d_sha = {}
for m in re.finditer(r"^([0-9a-f]{64})  (\S+\.json)$", part_d, re.M):
    d_sha.setdefault(m.group(2), set()).add(m.group(1))

L.out("== blobs of the three case files, round-1 tree %s vs round-2 tree %s" % (L.TREE_R1[:12], L.TREE[:12]))
for name in L.CASE_FILES:
    p = L.CASES2 + name
    i1, i2 = L.blob_id(L.TREE_R1, p), L.blob_id(L.TREE, p)
    b1, b2, w = L.blob(L.TREE_R1, p), L.blob(L.TREE, p), L.work_bytes(p)
    L.out("  %-22s round1 %s  round2 %s  sha256 %s  %d bytes" % (name, i1[2], i2[2], L.sha(b2), len(b2)))
    c(i1 is not None and i1 == i2, "%s: same git blob id and mode in both trees" % name)
    c(b1 == b2 == w, "%s: round-1 blob = round-2 blob = working tree bytes" % name)
    c(d_sha.get(name) == {L.sha(b2)}, "%s: equals both sha256 lines of t7 Part D (rerun and committed) %s" % (
        name, sorted(d_sha.get(name, []))))

L.out("== the generator cases2.py and the case directory listing")
g1, g2 = L.blob_id(L.TREE_R1, L.P + "reports/impl/b/cases2.py"), L.blob_id(L.TREE, L.P + "reports/impl/b/cases2.py")
L.out("  cases2.py round1 %s round2 %s" % (g1[2], g2[2]))
c(g1 == g2, "cases2.py: same blob in both trees")
c(sorted(L.tree_paths(L.TREE_R1, L.CASES2)) == sorted(L.tree_paths(L.TREE, L.CASES2)) ==
  sorted(L.CASES2 + n for n in L.CASE_FILES), "cases2/ holds exactly the three files in both trees")

L.out("== round-1 auditor scripts and stdout (untracked, kept in place)")
lib1 = L.work_bytes(L.P + "audit/ib_w2_lib.py").decode("utf-8")
c('TREE = "%s"' % L.TREE_R1 in lib1 and "blob(TREE, CASES2 + name)" in lib1,
  "round-1 lib read the case files as blobs of the round-1 tree %s" % L.TREE_R1[:12])
log = L.work_bytes(L.P + "audit/stdout/impl_b/ib_w2_run_log.txt").decode("utf-8")
recorded = dict((m.group(2), m.group(1)) for m in re.finditer(r"([0-9a-f]{64})\s+(\S+)", log))
for stem in ("ib_w2_1_gate_m", "ib_w2_2_st11", "ib_w2_3_reported"):
    so = L.P + "audit/stdout/impl_b/%s.txt" % stem
    b = L.work_bytes(so)
    last = b.decode("utf-8").rstrip().splitlines()[-1]
    rec = [v for k, v in recorded.items() if k.endswith("%s.txt" % stem)]
    L.out("  %-18s last line %-14r sha256 %s  run-log %s" % (stem, last, L.sha(b)[:16], rec[0][:16] if rec else "-"))
    c(last == "RESULT: PASS", "%s stdout ends with RESULT: PASS" % stem)
    c(rec == [L.sha(b)], "%s stdout unchanged since the round-1 run log" % stem)
g = L.work_bytes(L.P + "audit/stdout/impl_b/ib_w2_1_gate_m.txt").decode("utf-8")
c("mismatches: 0" in g, "round-1 gate_m recomputation: 'mismatches: 0'")
s = L.work_bytes(L.P + "audit/stdout/impl_b/ib_w2_2_st11.txt").decode("utf-8")
c("E: |auditor - Executor| = 0.000e+00" in s, "round-1 ST11: E equal")
r = L.work_bytes(L.P + "audit/stdout/impl_b/ib_w2_3_reported.txt").decode("utf-8")
c("every entry equal (value, files, fields; same order)" in r, "round-1 reported_values: every entry equal")

L.out("== the frozen inputs of those recomputations are unchanged (round-1 tree = round-2 tree)")
for name in L.FROZEN_FILES:
    c(L.blob_id(L.TREE_R1, L.P + name) == L.blob_id(L.TREE, L.P + name), "%s: same blob in both trees" % name)
sys.exit(c.result())
