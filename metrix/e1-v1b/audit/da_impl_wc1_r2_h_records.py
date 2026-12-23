"""Part H (Task item H; v1b section V 'determinism', TARGET_SPACE reported_values): v1_equality of the smoke selection
freeze record, and the two experiment records.

H1  v1_equality: only main F and A runs; for each, exactly the steps of {30, 60, 90, 120, 180} that the run checked
    (from the run record's checks); a_q == the run record's check a_q (exact); v1_acq == the dose_points acq of the v1
    rerun record metrix/e1-v1/results/runs/<run>.json (exact) and == the protocol section V table; 'equal' == (a_q ==
    v1_acq); v1_record_sha256 == sha256 of that file; labelled report_only; not used by any decision (static).
H2  experiment records: two in the smoke repository (steps1-9 and steps10-12), each with the 20 fields of the Pilot
    section 10 template, SMOKE label, frozen commit, a status of Pilot section 9.
data-auditor; independent (no Executor code imported, called or copied); standard library only.
"""
import hashlib
import json
import os
import re
import sys
from fractions import Fraction as Fr

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from da_impl_wc1_r2_lib import (ROOT, TREE, FREEZE, V1B, header, git_text, git_blob, Tally, clone_dirs, repo_json, frac,  # noqa: E402
                                run)

header("da_impl_wc1_r2_h_records.py")
T = Tally()
d = clone_dirs()
S = d["smoke"]
SEEDS = (101, 202, 303)
STEPS = (30, 60, 90, 120, 180)
proto = git_text(FREEZE, V1B + "/METRIX_E1V1B_PROTOCOL.md")
ts = json.loads(git_text(FREEZE, V1B + "/TARGET_SPACE.json"))

print("== H1. v1_equality (selection_freeze_record.json)")
sfr = repo_json(S, V1B + "/results/selection_freeze_record.json")
ve = sfr["v1_equality"]
rv = [x for x in ts["reported_values"] if x["file"] == "metrix/e1-v1b/results/selection_freeze_record.json"]
T.true("TARGET_SPACE reported_values: v1_equality is a field of the selection freeze record, 'report only'",
       len(rv) == 1 and "v1_equality" in rv[0]["field"] and "report only: per main F and A run, a_q at steps 30, 60, 90, 120, 180"
       in rv[0]["value"], width=100)
T.eq("report_only", ve["report_only"], True, width=100)
T.eq("runs: the six main F and A runs only (no L, no other run)", sorted(ve["runs"]),
     sorted("%s-seed%d" % (m, s) for m in ("F", "A") for s in SEEDS), width=100)
# protocol section V table
table = {}
for m, mm in (("F", "F"), ("A", "A")):
    for s in SEEDS:
        ln = [x for x in proto.split("\n") if x.startswith("| %s 种子 %d | " % (mm, s))]
        cells = [c.strip() for c in ln[0].strip("|").split("|")][1:]
        table["%s-seed%d" % (m, s)] = {q: Fr(c.split(" = ")[0]) for q, c in zip(STEPS, cells)}
for name in sorted(ve["runs"]):
    x = ve["runs"][name]
    rr = repo_json(S, V1B + "/results/runs/%s.json" % name)
    checked = {c["step"]: frac(c["a_q"]) for c in rr["checks"]}
    want_steps = [q for q in STEPS if q in checked]
    rel = "metrix/e1-v1/results/runs/%s.json" % name
    v1raw = git_blob(TREE, rel)
    wt = open(os.path.join(ROOT, rel), "rb").read()
    v1 = {p["step"]: Fr(p["acq"]) for p in json.loads(v1raw)["dose_points"]}
    print("  %s: checked steps of the run record among %s: %s (stop step %s); listed %s" % (
        name, list(STEPS), want_steps, rr["stop_step"], [r["step"] for r in x["steps"]]))
    T.eq("  %s: listed steps == the checked steps of {30, 60, 90, 120, 180}" % name, [r["step"] for r in x["steps"]], want_steps, width=100)
    T.eq("  %s: checked steps of the set == those <= stop step (q0 is a coarse step, fine checks at q0 + 3k)" % name,
         want_steps, [q for q in STEPS if q <= rr["stop_step"]], width=100)
    T.eq("  %s: ran True; v1_record path" % name, (x["ran"], x["v1_record"]), (True, rel), width=100)
    T.eq("  %s: v1_record_sha256 == sha256 of the tree blob == working tree" % name,
         (x["v1_record_sha256"], hashlib.sha256(wt).hexdigest()), (hashlib.sha256(v1raw).hexdigest(),) * 2, width=100)
    for r in x["steps"]:
        q = r["step"]
        T.eq("    %s step %d: a_q == run record check a_q (exact)" % (name, q), frac(r["a_q"]), checked[q], width=100)
        T.eq("    %s step %d: v1_acq == v1 dose_points acq == protocol V table" % (name, q),
             (frac(r["v1_acq"]), frac(r["v1_acq"])), (v1[q], table[name][q]), width=100)
        T.eq("    %s step %d: equal == (a_q == v1_acq) [%s vs %s]" % (name, q, r["a_q"], r["v1_acq"]), r["equal"],
             frac(r["a_q"]) == frac(r["v1_acq"]), width=100)
        T.eq("    %s step %d: a_q_designed_smoke True (smoke: designed a_q, not comparable with v1)" % (name, q),
             r.get("a_q_designed_smoke"), True, width=100)
# static: the value is not read by any decision
src_dir = V1B + "/src/metrix_e1v1b"
files = [f for f in run(["git", "ls-tree", "--name-only", TREE, src_dir + "/"]).decode().split("\n") if f.endswith(".py")]
uses = []
for f in files:
    txt = git_text(TREE, f)
    for i, ln in enumerate(txt.split("\n"), 1):
        if "v1_equality" in ln or "V1_EQUALITY" in ln:
            uses.append("%s:%d" % (os.path.basename(f), i))
print("  occurrences of v1_equality / V1_EQUALITY in src/metrix_e1v1b/*.py: %s" % uses)
psrc = git_text(TREE, src_dir + "/pipeline.py")
T.eq("  only: the constant, the function, its call into the freeze record, interpretation V1B-I13 (2 lines)",
     sorted(uses), sorted(["interpretations.py:491", "interpretations.py:492", "pipeline.py:96", "pipeline.py:1305", "pipeline.py:1321", "pipeline.py:1388"]), width=100)
# round 2: pipeline.py lines 1302/1318/1385 of tree 4f87f084 are 1305/1321/1388 in tree 2f0803f3 (the round-1 fix adds
# 3 lines to require_trial_machine / step1 above them; review_input_r1_to_r2.diff)
T.true("  pipeline.py:96 V1_EQUALITY_STEPS = (30, 60, 90, 120, 180)", "V1_EQUALITY_STEPS = (30, 60, 90, 120, 180)" in psrc, width=100)
T.true("  pipeline.v1_equality returns {'report_only': True, 'runs': ...}", 'return {"report_only": True, "runs": out}' in psrc, width=100)
print()

print("== H2. the two experiment records")
names = run(["git", "-C", S, "ls-tree", "-r", "--name-only", "HEAD", V1B + "/results/"]).decode().split("\n")
ex = sorted(n for n in names if os.path.basename(n).startswith("experiment_record_"))
print("  %s" % ex)
T.eq("two experiment records: steps1-9 and steps10-12 of one start time",
     [re.fullmatch(r".*/experiment_record_(steps1-9|steps10-12)_(\d{8}T\d{6}Z)\.json", n).groups() for n in ex],
     [("steps1-9", ex[0][-21:-5]), ("steps10-12", ex[0][-21:-5])], width=100)
pilot = git_text(TREE, "metrix/e1-pilot/METRIX_E1_PROTOCOL.md")
blk = pilot[pilot.index("## 10. Experiment Record Template"):]
blk = blk[blk.index("```") + 3:]
fields = [x[:-1] for x in blk[:blk.index("```")].strip().split("\n")]
print("  Pilot section 10 template fields (%d): %s" % (len(fields), fields))
sec9 = pilot[pilot.index("| PASS | 第 8 节"):pilot.index("## 10. Experiment Record Template")]
statuses = re.findall(r"^\| ([A-Z_]+) \|", sec9, re.M)
log = run(["git", "-C", S, "log", "--format=%s"]).decode().split("\n")
for n in ex:
    rec = repo_json(S, n)
    part = re.search(r"experiment_record_(steps[0-9-]+)_", n).group(1)
    T.eq("  %s: kind / label / mode / frozen_commit" % os.path.basename(n),
         (rec["kind"], rec["label"], rec["mode"], rec["frozen_commit"]), ("experiment_record", "SMOKE — NOT A RESULT", "smoke", FREEZE), width=100)
    T.eq("  %s: template fields == Pilot section 10 (none removed, none added)" % part, sorted(rec["template"]), sorted(fields), width=100)
    T.true("  %s: Status %r is a status of Pilot section 9" % (part, rec["template"]["Status"]), rec["template"]["Status"] in statuses, width=100)
    T.eq("  %s: Experiment ID == experiment_id" % part, rec["template"]["Experiment ID"], rec["experiment_id"], width=100)
    T.true("  %s: committed in its own smoke commit ('experiment record %s (status %s)')" % (part, part, rec["template"]["Status"]),
           any(("experiment record %s (status %s)" % (part, rec["template"]["Status"])) in s for s in log), width=100)
T.summary("PART H")
