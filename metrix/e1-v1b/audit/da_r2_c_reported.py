# data-auditor round 2 (METRIX-E1-V1B draft, staged tree 2ceb37be), item C.
# Written by the data-auditor for this round; no Executor code is imported, called or copied.
#
# v1's report list (metrix/e1-v1/DATA_MANIFEST.json: reported_values at the freeze commit) against the revised
# metrix/e1-v1b/TARGET_SPACE.json: reported_values (index blob). Method:
#  1. pair every v1 item with a v1b item by result file (metrix/e1-v1/ -> metrix/e1-v1b/) and field overlap;
#  2. compare the field column (every v1 field name must be in the paired v1b field column or be classified);
#  3. split each v1 value text at top level (outside parentheses) on ';', ':' and ',' into phrases and look for each
#     phrase verbatim (token boundaries) in the paired v1b value text;
#  4. every phrase that is not found must have an entry in CLASSIFIED below (the auditor's reading, written before
#     running), whose v1b counterpart text must be found verbatim in the paired v1b item and whose evidence text must
#     be found verbatim in the staged draft protocol; an unclassified phrase is a problem;
#  5. NARROWED lists phrases that are found verbatim but carry a qualifier in v1b that restricts them; each is
#     checked (qualifier text in v1b, evidence in the draft or in the v1 records) and reported.
import json
import re
import subprocess
import sys

REPO = "/home/user/OpenMythos"
FREEZE = "9a19e70e1bc16130368caa00bd1bf6fbc126bc8c"


def blob(spec):
    return subprocess.run(["git", "-C", REPO, "cat-file", "blob", spec], capture_output=True, check=True).stdout.decode("utf-8")


v1_dm_text = blob("%s:metrix/e1-v1/DATA_MANIFEST.json" % FREEZE)
v1b_copy_text = blob(":metrix/e1-v1b/DATA_MANIFEST.json")
ts_text = blob(":metrix/e1-v1b/TARGET_SPACE.json")
draft = blob(":metrix/e1-v1b/METRIX_E1V1B_PROTOCOL.md")
V1 = json.loads(v1_dm_text)["reported_values"]
V1B = json.loads(ts_text)["reported_values"]

problems = []


def split_top(s):
    out, depth, cur = [], 0, ""
    i = 0
    while i < len(s):
        c = s[i]
        if c in "([{":
            depth += 1
        elif c in ")]}":
            depth -= 1
        if depth == 0 and (c == ";" or (c == ":" and (i + 1 < len(s) and s[i + 1] == " ")) or (c == "," and s[i + 1:i + 2] == " ")):
            if cur.strip():
                out.append(cur.strip())
            cur = ""
        else:
            cur += c
        i += 1
    if cur.strip():
        out.append(cur.strip())
    return out


def found(phrase, text):
    return re.search(r"(?<![\w-])" + re.escape(phrase) + r"(?![\w-])", text) is not None


def fields(s):
    return [x.strip() for x in s.split(",")]


# (v1 index, phrase) -> (class, v1b counterpart that must be in the paired v1b value, evidence that must be in the draft)
CLASSIFIED = {
    (1, "DEV evaluation seconds"): ("REWORDED (covered)", "DEV evaluation, load, save and reload seconds", None),
    (2, "D1-all / D1-diff / D1-same levels"): ("GENERALIZED (covered in meaning; the three level names are not listed)", "D1 levels", None),
    (5, "every training run"): ("REWORDED (covered)", "every training run", None),
    (5, "per dose point Acq (learned, per stratum)"): (
        "NOT APPLICABLE BY PROTOCOL: dose points (replaced by checks and s_t)",
        "per s_t and at the end of F@d0, S, Y, Z0, P+ the full DEV evaluation (Acq learned and per stratum",
        "### 6.3 训练与学习量检查(替换 v1 第 6.3 节"),
    (5, "saved checkpoint state_sha256"): ("REWORDED (covered)", "checkpoint state_sha256", "每个出现了的 s_t 保存一个 checkpoint 并计算 `state_sha256`"),
    (6, "G0.1-G0.9 values (G0.9 report only)"): (
        "NOT APPLICABLE BY PROTOCOL: G0.9 (G0.1-G0.8 kept)", "G0.1-G0.8 values (G0.9 not applicable, protocol 9.1)",
        "| G0.9 | **不适用**:本版没有训练到 32 遍的 F"),
    (6, "fact comparisons F-N"): ("REWORDED (covered): F at d0 = F@d0", "fact comparisons F@d0-N", "F@d0 是 F 的 3 次单独训练"),
    (7, "Y and F at d0 side by side (protocol section 1 Non-claims; Review Gate ruling 2026-11-28 A4)"): (
        "REWORDED (covered): F at d0 = F@d0", "S, Y and F@d0 side by side (v1 section 1 Non-claims)", None),
    (8, "iso brackets"): (
        "NOT APPLICABLE BY PROTOCOL: brackets (replaced by s_t)", "per (method, seed, t): status, reason, s_t, a_{s_t}",
        "### 6.4 iso 点的确定规则(替换 v1 第 6.4 节"),
    (8, "weights and checkpoint hashes per (method, seed, t)"): (
        "weights: NOT APPLICABLE BY PROTOCOL (no interpolation weight w); checkpoint hashes: REWORDED (covered)",
        "state_sha256", "没有插值权重 w"),
    (8, "NOT_REACHED flags"): ("REWORDED (covered)", "status, reason", None),
    (8, "G-D5 Spearman correlation"): ("GENERALIZED (covered in meaning: G-D5 is the Spearman correlation, draft 7.5)", "G-D5",
                                      "上 `D1-diff` 与 `D2` 的 Spearman 秩相关"),
    (8, "list of TEST checkpoints"): ("REWORDED (covered)", "TEST checkpoint list", None),
    (10, "per-window NLL and per-item D2 letter scores of N and every bracket checkpoint"): (
        "REWORDED (covered): bracket checkpoint -> listed checkpoint (brackets not applicable)",
        "per-window NLL and per-item D2 letter scores of N and every listed checkpoint", None),
    (12, "termination check (data-auditor, protocol section 14)"): (
        "REWORDED (covered, extended)", "termination check (data-auditor, protocol section 14; PASS or PASS_EARLY_STOP with NOT_PRODUCED items)", None),
}
FIELD_CLASSIFIED = {
    (5, "dose_points"): ("NOT APPLICABLE BY PROTOCOL: dose points", "checks, evaluations"),
    (8, "iso"): ("kept", "iso"),
}
# (v1 index, phrase found verbatim, restricting qualifier in v1b, evidence list [(where, text)]) ; reported as findings
NARROWED = [
    ("NOT COVERED", 5, "compute accounting", "compute accounting at every check and s_t",
     [("draft section 11", "每次学习量检查、每个 s_t,以及 F@d0、S、Y、Z0、P+ 的训练结束时,记录累计的事实 token、锚文本 token、步数、FLOPs 与 wall-clock"),
      ("draft section 6.3", "每次学习量检查与每个 s_t 记录累计的事实 token")],
     "v1 'every training run: ... compute accounting' covers all runs (v1 S/Y/Z0/P+ records carry it); v1b limits it to "
     "'at every check and s_t'; F@d0, S, Y, Z0 and P+ have no check and no s_t, so their end-of-training accounting "
     "(required by draft section 11) is not in the list. Not declared not applicable by the draft."),
    ("COVERED THROUGH A REFERENCE (narrowed wording)", 1, "peak memory", "peak memory of the in-training DEV evaluations and the 0.80 memory check (V1-I34)",
     [("draft section 10 step 2", "在训练循环内按 s_t 的代码路径(第 6.3 节)做一次完整 DEV 评测并记录显存")],
     "v1 'peak memory' is unqualified (v1 preflight record: preflight.peak_memory_bytes and, per method, the window of "
     "load + 20 steps and the window of the evaluation); v1b names the in-training evaluations and the 0.80 check; "
     "the steps window enters only through the reference to V1-I34 ('the larger of the two windows')."),
]

print("# data-auditor round 2, item C: v1 reported_values vs revised TARGET_SPACE.json reported_values")
print("v1 list: %s:metrix/e1-v1/DATA_MANIFEST.json (%d items); copy in metrix/e1-v1b/ identical bytes: %s" % (FREEZE[:8], len(V1), v1_dm_text == v1b_copy_text))
print("v1b list: index blob of metrix/e1-v1b/TARGET_SPACE.json (%d items)" % len(V1B))

# pairing
pairs = {}
for i, a in enumerate(V1):
    fa = a["file"].replace("metrix/e1-v1/", "metrix/e1-v1b/")
    cands = [j for j, b in enumerate(V1B) if b["file"] == fa]
    if len(cands) > 1:
        fa_set = set(fields(a["field"]))
        cands.sort(key=lambda j: -len(fa_set & set(fields(V1B[j]["field"]))))
    pairs[i] = cands[0] if cands else None
print("\n## pairing (v1 index -> v1b index) by file and field overlap")
for i, j in pairs.items():
    print("   v1[%2d] %-55s -> v1b[%s]" % (i, V1[i]["file"], j))
    if j is None:
        problems.append("v1[%d] has no v1b item for its file" % i)
unpaired_v1b = [j for j in range(len(V1B)) if j not in pairs.values()]
print("   v1b items new in v1b (no v1 counterpart): %s" % ["v1b[%d] %s" % (j, V1B[j]["file"]) for j in unpaired_v1b])

print("\n## per item: fields and phrases")
counts = {"found": 0, "classified": 0, "unclassified": 0}
for i, a in enumerate(V1):
    j = pairs[i]
    b = V1B[j]
    print("\n-- v1[%d] -> v1b[%d]  file %s" % (i, j, b["file"]))
    print("   v1  value: %s" % a["value"])
    print("   v1b value: %s" % b["value"])
    print("   v1  field: %s | v1b field: %s" % (a["field"], b["field"]))
    for f in fields(a["field"]):
        if f in fields(b["field"]):
            print("     field %-18s present" % f)
        elif (i, f) in FIELD_CLASSIFIED:
            cls, cp = FIELD_CLASSIFIED[(i, f)]
            ok = all(x.strip() in fields(b["field"]) for x in cp.split(","))
            print("     field %-18s not present -> %s; v1b fields %r present: %s" % (f, cls, cp, ok))
            if not ok:
                problems.append("v1[%d] field %s counterpart missing" % (i, f))
        else:
            print("     field %-18s NOT PRESENT and not classified" % f)
            problems.append("v1[%d] field %s" % (i, f))
    for ph in split_top(a["value"]):
        if found(ph, b["value"]):
            counts["found"] += 1
            print("     FOUND        %s" % ph)
        elif (i, ph) in CLASSIFIED:
            cls, cp, ev = CLASSIFIED[(i, ph)]
            cp_ok = cp is None or cp in b["value"]
            ev_ok = ev is None or ev in draft
            counts["classified"] += 1
            print("     NOT VERBATIM %s\n        -> %s; v1b counterpart %r present: %s; draft evidence %r present: %s"
                  % (ph, cls, cp, cp_ok, ev, ev_ok if ev else "-"))
            if not (cp_ok and ev_ok):
                problems.append("v1[%d] %r: counterpart or evidence missing" % (i, ph))
        else:
            counts["unclassified"] += 1
            print("     MISSING      %s   (unclassified)" % ph)
            problems.append("v1[%d] unclassified phrase %r" % (i, ph))
print("\nphrases: %s" % counts)

print("\n## NARROWED: found verbatim, restricted by a qualifier in v1b")
findings = []
for status, i, ph, qual, evid, note in NARROWED:
    b = V1B[pairs[i]]["value"]
    q_ok = qual in b
    print("   [%s] v1[%d] %r -> v1b[%d] %r (qualifier present: %s)" % (status, i, ph, pairs[i], qual, q_ok))
    ev_ok = True
    for where, t in evid:
        print("      evidence %s present in the draft: %s :: %s" % (where, t in draft, t))
        ev_ok = ev_ok and (t in draft)
    print("      reading: %s" % note)
    if not (q_ok and ev_ok):
        problems.append("NARROWED v1[%d] %r: qualifier or evidence not found" % (i, ph))
    findings.append((status, i, ph, qual))
ts = json.loads(ts_text)
print("   context: TARGET_SPACE.json compute_matching.recorded = %r" % ts.get("compute_matching", {}).get("recorded"))
# the v1 records cited in the readings
s_run = json.loads(blob("HEAD:metrix/e1-v1/results/runs/S-seed101.json"))
print("   v1 record metrix/e1-v1/results/runs/S-seed101.json top-level accounting: %s" % json.dumps(s_run.get("accounting")))
for r in ["Y-seed101", "Z0-seed101", "P+-seed101"]:
    x = json.loads(blob("HEAD:metrix/e1-v1/results/runs/%s.json" % r))
    print("   v1 record %s accounting steps: %s" % (r, (x.get("accounting") or {}).get("steps")))
pre = json.loads(blob("HEAD:metrix/e1-v1/results/preflight_record.json"))["preflight"]
print("   v1 preflight_record.json preflight.peak_memory_bytes: %s" % pre.get("peak_memory_bytes"))
for m in ["F", "L", "A"]:
    ite = pre["runs"][m]["in_training_evaluation"]
    print("   v1 preflight runs.%s.in_training_evaluation: steps window reserved %s; evaluation window reserved %s"
          % (m, ite["steps"]["max_memory_reserved"], ite["evaluation"]["max_memory_reserved"]))
acc_sentence = "compute accounting at every check and s_t"
end_runs_in_runs_item = re.search(r"compute accounting[^;]*(end|F@d0|S, Y|Z0|P\+)", V1B[pairs[5]]["value"])
print("   v1b runs item names compute accounting at the end of F@d0, S, Y, Z0, P+: %s" % bool(end_runs_in_runs_item))

print("\n## the example terms of the call")
for term in ["PPL_degradation%", "G-D5 pairs", "per-unit values", "per seed and seed-average"]:
    hits_v1 = [k for k, x in enumerate(V1) if term in x["value"]]
    hits_v1b = [k for k, x in enumerate(V1B) if term in x["value"]]
    print("   %-26s v1 items %s ; v1b items %s" % (term, hits_v1, hits_v1b))
    if hits_v1 and not hits_v1b:
        problems.append("example term %r missing in v1b" % term)
for term, ev in [("G0.9", "| G0.9 | **不适用**"), ("weights (interpolation weight w)", "没有插值权重 w"),
                 ("iso brackets", "### 6.4 iso 点的确定规则(替换 v1 第 6.4 节"),
                 ("dose points", "### 6.3 训练与学习量检查(替换 v1 第 6.3 节")]:
    print("   no longer applicable per the draft: %-34s evidence present: %s :: %s" % (term, ev in draft, ev))
print("   draft section 14 makes TARGET_SPACE.json: reported_values the binding list: %s"
      % ("`TARGET_SPACE.json: reported_values` 逐项列出每个数值、所在的结果文件与字段(取代 `DATA_MANIFEST.json: reported_values`,第 0 节);实现不得省略其中任何一项" in draft))

print("\nSUMMARY")
print("   phrases of the 13 v1 items: found verbatim %d, classified %d, unclassified %d" % (counts["found"], counts["classified"], counts["unclassified"]))
not_cov = [f for f in findings if f[0] == "NOT COVERED"]
print("   v1 values not covered by v1b and not declared not applicable by the draft: %d" % len(not_cov))
for st, i, ph, qual in not_cov:
    print("      v1[%d] %r (every training run) -> v1b[%d] %r: F@d0, S, Y, Z0, P+ end-of-training accounting not listed; draft section 11 requires it" % (i, ph, pairs[i], qual))
for st, i, ph, qual in findings:
    if st != "NOT COVERED":
        print("   %s: v1[%d] %r -> %r" % (st.lower(), i, ph, qual))
print("   generalized wording (covered in meaning): v1[2] 'D1-all / D1-diff / D1-same levels' -> 'D1 levels'; v1[8] 'G-D5 Spearman correlation' -> 'G-D5'")
print("   not applicable per the draft: G0.9; iso brackets; interpolation weights w; dose points")
print("PROBLEMS (unclassified or unverifiable): %d" % len(problems))
for p in problems:
    print("   " + p)
print("RESULT: %s" % ("NOT OK (unverifiable entries)" if problems else
                     ("DIFFERENCE: %d v1 value(s) not covered by the revised list (see SUMMARY)" % len(not_cov) if not_cov else "OK")))
sys.exit(0 if not (problems or not_cov) else 1)
