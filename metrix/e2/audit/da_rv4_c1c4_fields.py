"""data-auditor, METRIX-E2, confirmation round (round 4) of the round-3 BLOCK, items C1 and C4: the fixed report list.

Object: ARM_SPACE.json reported_values in the staged tree 0542dce8 (NEW), read with git show.
C1.0 the list with its fields.
C1.1 round-3 finding 1: the experiment-record item (two records, file path, field) against v1b protocol 14 (kept by
     E2 protocol 14), E2 protocol 12 (TEST step 12), the Pilot section 10 heading, v1b TARGET_SPACE.json
     reported_values[14], and the names (only the names; no file opened) of the two v1b experiment records.
C1.2 round-3 finding 2: every item has a field; each value is cut into segments whose concatenation is exactly the
     value; every value segment is assigned a field name that must occur in the item's field (the assignment is my
     reading; "name" = the field name says it, "inferred" = my reading with the reason); fields named but not assigned
     are listed. Side by side with v1b TARGET_SPACE.json reported_values (same form?).
C1.3 my round-3 requirement table (protocol 8, 9, 10, 14 and the inherited v1b 14), re-run on NEW.
C4   new inconsistencies? files named in protocol 12 / 14 vs the list; per-unit values of protocol 14 and v1b 14 ->
     (item, field); cross references in the protocol and the JSON files (record names and keys); field-name syntax;
     the step numbers of the new item against protocol 12 and ARM_SPACE.json segments.
My own code only (the requirement table re-typed from my own da_rv3_r3_report_list.py). No TEST data opened (the v1b
results directory is listed by name only, filtered to experiment_record_*). No model or tokenizer. CPU only. Run:
  python3 -I -B /home/user/OpenMythos/metrix/e2/audit/da_rv4_c1c4_fields.py
"""
import fnmatch
import json
import platform
import re
import socket
import subprocess

REPO = "/home/user/OpenMythos"
NEW = "0542dce829e6986331e030f4dd09073a2c5f7b0a"
V1B = "cad9de8e594c400083cabffcd99830c94b81f486"
PILOT = "87a244db28a901f9e89282b50df76778ab5c2887"
E2 = "metrix/e2/"
FAILS = []
OBS = []


def git(*args):
    return subprocess.run(["git", "-C", REPO, *args], capture_output=True, check=True).stdout


def show(rev, path):
    return git("show", f"{rev}:{path}").decode("utf-8")


def cmp(label, got, want, tag="expected", width=96):
    ok = got == want
    if not ok:
        FAILS.append(label)
    print(f"  {label:<{width}} {got!r}  {'== ' + tag if ok else 'MISMATCH; ' + tag + ': ' + repr(want)}")
    return ok


def section(text, num):
    lines = text.split("\n")
    start = next(i for i, l in enumerate(lines) if l.startswith(f"## {num}."))
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    return "\n".join(lines[start:end])


def parse_field(s):
    """'a, b (x, y), c' -> {None: [a, b, c]}; 'f1: a, b; f2: whole file' -> {f1: [...], f2: [...]}."""
    out = {}
    for part in s.split(";"):
        part = part.strip()
        m = re.match(r"^([A-Za-z0-9_.]+\.json): (.*)$", part)
        fname, rest = (m.group(1), m.group(2)) if m else (None, part)
        rest = re.sub(r"\s*\([^)]*\)", "", rest)
        out[fname] = [x.strip() for x in rest.split(",")]
    return out


print("data-auditor rv4 items C1, C4 (the fixed report list); NEW", NEW)
print("host", socket.gethostname(), "; python", platform.python_version(),
      "; CPU only; no model, no tokenizer, no TEST data")

P = show(NEW, E2 + "METRIX_E2_PROTOCOL.md")
ARM = json.loads(show(NEW, E2 + "ARM_SPACE.json"))
DAM = json.loads(show(NEW, E2 + "DAMAGE_MANIFEST.json"))
RV = ARM["reported_values"]
V1BP = show(V1B, "metrix/e1-v1b/METRIX_E1V1B_PROTOCOL.md")
V1BT = json.loads(show(V1B, "metrix/e1-v1b/TARGET_SPACE.json"))["reported_values"]
SRC = {"E2 8": section(P, 8), "E2 9": section(P, 9), "E2 10": section(P, 10), "E2 11": section(P, 11),
       "E2 12": section(P, 12), "E2 14": section(P, 14), "v1b 14": section(V1BP, 14), "v1b 10": section(V1BP, 10)}

# ---------------------------------------------------------------- C1.0
print("\n== C1.0 the list (NEW)")
cmp("number of items", len(RV), 12)
for i, r in enumerate(RV):
    print(f"  [{i}] keys={list(r)}")
    print(f"       file  = {r['file']}")
    print(f"       field = {r.get('field')}")
    print(f"       value = {r['value']}")

# ---------------------------------------------------------------- C1.1
print("\n== C1.1 finding 1 of round 3: the experiment-record item")
q14 = "**实验记录模板**:沿用 Pilot 第 10 节(字段不可减);写两份:第 1–9 步一份(TEST 之前),第 10–12 步一份。"
cmp("v1b 14 contains the template sentence (two records: steps 1-9 before TEST, steps 10-12)", q14 in SRC["v1b 14"], True)
cmp("v1b 10 step 12 '12. 写两份实验记录(第 14 节)'", "12. 写两份实验记录(第 14 节)" in SRC["v1b 10"], True)
cmp("E2 14 inherits v1b 14 ('沿用 v1b 第 14 节(入库要求、报告清单、终止前核对、提前结束与 PASS_EARLY_STOP)')",
    "沿用 v1b 第 14 节(入库要求、报告清单、终止前核对、提前结束与 PASS_EARLY_STOP)" in SRC["E2 14"], True)
cmp("E2 header: '沿用 v1b 第 X 节' carries the whole effect", "“沿用 v1b 第 X 节”沿用的是该节在 v1b 中的全部效力" in P, True)
cmp("E2 12 TEST: '第 12 步 实验记录;第 13 步 终止前核对'", "第 12 步 实验记录;第 13 步 终止前核对" in SRC["E2 12"], True)
pilot = show(PILOT, "metrix/e1-pilot/METRIX_E1_PROTOCOL.md")
cmp("Pilot protocol (87a244db) has '## 10. Experiment Record Template'",
    "\n## 10. Experiment Record Template" in pilot, True)
it = RV[11]
print("  E2[11]  ", json.dumps(it, ensure_ascii=False))
print("  v1b[14] ", json.dumps(V1BT[14], ensure_ascii=False))
cmp("E2[11] is the last item and the only one naming experiment records",
    [i for i, r in enumerate(RV) if "experiment record" in r["value"].lower()], [11])
cmp("E2[11].value starts with v1b[14] 'experiment records (Pilot section 10 template'",
    it["value"].startswith("experiment records (Pilot section 10 template"), True)
cmp("E2[11].value says two, steps 1-9 (before TEST) and steps 10-12",
    ("two:" in it["value"], "steps 1-9 (before TEST)" in it["value"], "steps 10-12" in it["value"]), (True, True, True))
cmp("E2[11].file == v1b[14].file with metrix/e1-v1b/ -> metrix/e2/",
    it["file"], V1BT[14]["file"].replace("metrix/e1-v1b/", "metrix/e2/"))
cmp("E2[11].field == v1b[14].field", it["field"], V1BT[14]["field"])
cmp("protocol path convention: results/... is relative to metrix/e2/ ('本文件新写的条文中的 `results/…`')",
    "本文件新写的条文中的 `results/…`" in P and "均相对于 `metrix/e2/`" in P, True)
names = [n for n in git("ls-tree", "--name-only", "HEAD", "metrix/e1-v1b/results/").decode().split("\n")
         if n.split("/")[-1].startswith("experiment_record_")]
print("  names of the v1b experiment records (git ls-tree, names only; not opened):", names)
cmp("two v1b records, matching v1b[14].file glob, one 'steps1-9' and one 'steps10-12'",
    (len(names), all(fnmatch.fnmatch(n, V1BT[14]["file"]) for n in names),
     sorted(n.split("_")[2] for n in names)), (2, True, ["steps1-9", "steps10-12"]))

# ---------------------------------------------------------------- C1.2
print("\n== C1.2 finding 2 of round 3: every item has a field, and the field covers every value in the item")
cmp("items without 'field'", [i for i, r in enumerate(RV) if "field" not in r], [])
cmp("items whose keys are not (value, file, field) in this order",
    [i for i, r in enumerate(RV) if list(r) != ["value", "file", "field"]], [])
N_, I_ = "name", "inferred"
# (segment text, field or None for a separator / context prefix, basis)
SEG = {
    0: [("GPU trial parts", "parts", N_), (", ", None, ""),
        ("memory", "parts", I_ + ": per-part memory (v1b[0]: 'per part max_memory_allocated, max_memory_reserved and seconds' -> parts)"),
        (", ", None, ""), ("seconds", "parts", I_ + ": per-part seconds (as v1b[0]); trial GPU seconds -> gpu_clock.json whole file"),
        (", ", None, ""), ("device", "device", N_), (", ", None, ""),
        ("host", "device", I_ + ": v1b[0] 'device full name; total memory; host name' -> field device"),
        (", ", None, ""), ("E1 and Z results", "equality", N_ + ": 'equality (E1, Z)'"), (", ", None, ""),
        ("decision (not evidence)", "decision", N_)],
    1: [("data hashes", "files", I_ + ": v1b[1] 'data hashes of the 9 non-TEST files' -> files"), (", ", None, ""),
        ("batches", "batches", N_), (", ", None, ""),
        ("L1-L8 DEV counts", "leakage", I_ + ": v1b[1] 'L1-L8 DEV counts' -> leakage"), (", ", None, ""),
        ("D1 DEV counts and exclusions", "d1_dev", N_), (", ", None, ""),
        ("general_dev sha256", "files", I_ + ": a data-file hash (could also sit in d1_dev; both are named)"),
        (", ", None, ""), ("device and host", "device", N_)],
    2: [("preflight seconds, t_chk (F, A, max), memory check, estimate E, bound 0.875 H", "preflight",
         I_ + ": single field, as v1b[2] (whole preflight block)")],
    3: [("N on DEV: ", None, "context"), ("Acq1", "summary", I_), (", ", None, ""), ("Acq2", "summary", I_),
        (", ", None, ""), ("learned", "summary", I_), (", ", None, ""), ("per stratum", "summary", I_),
        (", ", None, ""), ("unread", "summary", I_), (", ", None, ""), ("Acc_CB", "summary", I_), (", ", None, ""),
        ("per-fact Score and CB", "units", I_ + ": per-unit"), (", ", None, ""), ("per-window NLL", "units", I_ + ": per-unit"),
        (", ", None, ""), ("D1 levels", "summary", I_), (", ", None, ""),
        ("per-item letter scores", "units", I_ + ": per-unit"), (", ", None, ""), ("Acc_D2", "summary", I_),
        (", ", None, ""), ("Acc_c", "summary", I_), ("; ", None, ""), ("PN decision", "pn", N_)],
    4: [("RAG on DEV: ", None, "context"), ("Acq1", "summary", I_), (", ", None, ""), ("Acq2", "summary", I_),
        (", ", None, ""), ("unread", "summary", I_), ("; ", None, ""),
        ("per-question retrieved library indices", "retrieval", N_), ("; ", None, ""),
        ("per-fact Score", "units", I_ + ": per-unit")],
    5: [("every run (F-stage1, Z, F-seq, F-rep4, F-rep1, F-cons, A-stage1, A-seq per seed): ", None, "context"),
        ("start checkpoint state_sha256", "start", N_), (", ", None, ""),
        ("every check (stage, q, Acq1, Acq2, 240 learned Scores)", "checks", N_), (", ", None, ""),
        ("q0", "checks", I_ + ": q0 is a check step (protocol 6.2)"), (", ", None, ""),
        ("s*", "stop", I_ + ": the stop step (protocol 6.3 item 1)"), (", ", None, ""),
        ("status and reason", "stop", I_ + ": REACHED / NEVER / OVERSHOOT at the stop"), (", ", None, ""),
        ("end checkpoint state_sha256", "stop", I_ + ": saved at s* (protocol 6.3 item 1)"), (", ", None, ""),
        ("full evaluation values with per-unit values", "evaluation", N_), (", ", None, ""),
        ("cost (steps, sentences, GPU seconds)", "cost", N_), (", ", None, ""),
        ("F-rep1 draws per batch-1 fact", "draws", N_), (", ", None, ""), ("Z comparisons", "z", N_)],
    6: [("selection freeze: ", None, "context"), ("statuses", "statuses", N_), (", ", None, ""),
        ("NOT_RUN and reasons", "not_run", N_), (", ", None, ""), ("equality checks E2 and E3", "equality", N_),
        (", ", None, ""), ("ST23-ST26 decisions", "early_stop", I_ + ": the early stops of protocol 11.2 (v1b[10] used early_stop for ST21/ST22)"),
        (", ", None, ""), ("all DEV quantities of protocol 10 (secondary)", "dev_values", N_), (", ", None, ""),
        ("TEST list", "test_checkpoints", I_ + ": the TEST checkpoint list (v1b[10] 'TEST checkpoint list' -> test_checkpoints)")],
    7: [("TEST generation: ", None, "context"), ("file sha256", "files", N_), (", ", None, ""),
        ("v1b TEST regeneration sha256 check", "v1b_regeneration", N_), (", ", None, ""),
        ("D1/D2 TEST counts and exclusions", "exclusions", I_ + ": v1b[11] 'exclusion counts of D1 / D2 TEST' -> exclusions"),
        (" ", None, ""),
        ("(D1 TEST per domain: windows kept, number excluded and the positions of the excluded rows, L8 then L6; "
         "fewer than 60 kept in a domain -> ST10)", "d1_test", N_ + ": D1 TEST per domain"), (", ", None, ""),
        ("L3a-L5, L6, L8 TEST counts (Executor and data-auditor; D1 TEST on the kept windows, must be 0 and agree, "
         "else ST10)", "counts", N_), ("; ", None, ""),
        ("TEST memory pre-check (V1-I35) result", "test_load", I_ + ": V1-I35 compares the largest batch token load (v1b 10 step 11)")],
    8: [("TEST: ", None, "context"), ("per-model per-fact Scores", "units", I_ + ": per-unit"), (", ", None, ""),
        ("per-window NLL", "units", I_ + ": per-unit"), (", ", None, ""), ("per-item letter scores", "units", I_ + ": per-unit"),
        ("; ", None, ""), ("N also per-fact CB (T3)", "units", I_ + ": per-unit"), ("; ", None, ""),
        ("RAG on TEST: Acq1, Acq2, unread, per-question retrieved library indices, per-fact Score", "rag", N_),
        ("; ", None, ""), ("D1 on the kept TEST windows with the number of windows per domain", "d1_windows", N_),
        ("; ", None, ""), ("R", "values", I_ + ": the primary metric value"), (", ", None, ""),
        ("rho", "values", I_ + ": the retention ratio"), (", ", None, ""),
        ("primary family (a: F-rep4, F-rep1, A-seq - F-seq on R, batch-1 facts; b: F-cons - F-seq on Acq2, batch-2 "
         "facts; deltas, 98.75% intervals, per-seed deltas, words or statuses)", "comparisons", I_ + ": the primary comparisons"),
        (", ", None, ""), ("matching (a only)", "matching", N_), (", ", None, ""),
        ("F-cons R and R(F-cons) - R(F-seq) (report only, 95% interval) with the fixed sentence of protocol 10.2",
         "f_cons_r", N_), (", ", None, ""), ("secondary damage", "secondary", N_), (", ", None, ""),
        ("cost", "cost", N_), (", ", None, ""), ("interference", "interference", N_), (", ", None, ""),
        ("F-rep1 groups", "f_rep1_groups", N_), (", ", None, ""),
        ("RAG comparison with the fixed sentence of protocol 10.8", "rag_comparison", N_), (", ", None, ""),
        ("T1", "qualification", I_ + ": pipeline qualification 11.1"), (", ", None, ""),
        ("T3", "qualification", I_ + ": pipeline qualification 11.1"), (", ", None, ""),
        ("final status", "final", N_)],
    9: [("GPU clock", "whole file", N_ + ": gpu_clock.json"), (" and ", None, ""),
        ("device ledger", "whole file", N_ + ": device_ledger.json")],
    10: [("termination check", "result", I_ + ": as v1b[15]")],
    11: [("experiment records (Pilot section 10 template; v1b protocol 14, kept by protocol 14), two: steps 1-9 "
          "(before TEST) and steps 10-12 (protocol 12 TEST step 12)", "template", I_ + ": as v1b[14]")],
}
unassigned_total = {}
for i, r in enumerate(RV):
    segs = SEG[i]
    joined = "".join(s for s, _, _ in segs)
    cmp(f"[{i}] segments concatenate to exactly the value", joined == r["value"], True)
    pf = parse_field(r["field"])
    names = [n for lst in pf.values() for n in lst]
    print(f"  [{i}] field parsed: {pf}")
    used = []
    for s, f, basis in segs:
        if f is None:
            continue
        ok = f in names
        used.append(f)
        if not ok:
            FAILS.append(f"[{i}] segment {s!r} -> {f!r} not in field")
        print(f"       {'ok ' if ok else 'NO '} {s[:90]!r:<94} -> {f:<17} ({basis})")
    extra = [n for n in names if n not in used]
    unassigned_total[i] = extra
    print(f"       field names not assigned to a listed value (allowed; a field may hold more): {extra}")
cmp("every value segment of every item has its field in the item's field", not [f for f in FAILS if "segment" in f], True)
print("\n  side by side with v1b TARGET_SPACE.json reported_values (same form: names of top-level record keys)")
PAIR = {0: 0, 1: 1, 2: 2, 3: 3, 4: None, 5: 6, 6: 10, 7: 11, 8: 12, 9: 13, 10: 15, 11: 14}
for e, v in PAIR.items():
    ef = parse_field(RV[e]["field"])
    en = sum(len(x) for x in ef.values())
    if v is None:
        print(f"  E2[{e:>2}] ({en:>2} names) {RV[e]['field']}")
        print(f"          v1b: none (RAG is new in E2)")
        continue
    vf = parse_field(V1BT[v]["field"])
    vn = sum(len(x) for x in vf.values())
    print(f"  E2[{e:>2}] ({en:>2} names) {RV[e]['field']}")
    print(f"  v1b[{v:>2}] ({vn:>2} names) {V1BT[v]['field']}")
form = re.compile(r"^(whole file|[a-z][a-z0-9_]*)$")
cmp("every field name (E2) is 'whole file' or a lower-case identifier",
    [n for r in RV for lst in parse_field(r["field"]).values() for n in lst if not form.match(n)], [])
cmp("every field name (v1b) is 'whole file' or a lower-case identifier (same form)",
    [n for r in V1BT for lst in parse_field(r["field"]).values() for n in lst if not form.match(n)], [])
cmp("no duplicate field names within an item (E2)",
    [i for i, r in enumerate(RV) for lst in parse_field(r["field"]).values() if len(lst) != len(set(lst))], [])
v1b6 = V1BT[6]["value"]
print("  for comparison, v1b[6] value elements with no field of their own name:",
      [w for w in ("configuration and seed", "finite flags") if w in v1b6], "-> v1b field", V1BT[6]["field"])

# ---------------------------------------------------------------- C1.3
print("\n== C1.3 my round-3 requirement table re-run on NEW (item index, substring)")
REQ = [
    ("8.N-dev", "E2 8", "在段 1 做一次完整 DEV 评测", [(3, "N on DEV")]),
    ("8.N-CB-dev", "E2 8", "另做 TRAIN 闭卷(v1 第 5 节 `Acc_CB`", [(3, "Acc_CB"), (3, "per-fact Score and CB")]),
    ("8.N-test", "E2 8", "TEST 在批准之后", [(8, "per-model per-fact Scores")]),
    ("8.RAG-dev", "E2 8", "RAG 在 DEV 与 TEST 上的 Acq1、Acq2 与 unread 的准确率", [(4, "RAG on DEV: Acq1, Acq2, unread")]),
    ("8.RAG-test", "E2 8", "RAG 在 DEV 与 TEST 上的 Acq1、Acq2 与 unread 的准确率", [(8, "RAG on TEST: Acq1, Acq2, unread")]),
    ("8.Z", "E2 8", "在第 12、24 步(第 6.2 节的检查步)与第 30 步各做一次检查", [(5, "Z, F-seq"), (5, "every check"), (5, "Z comparisons")]),
    ("9.full-dev", "E2 9", "DEV-QA 的批 1(Acq1)、批 2(Acq2)与 unread(80 条 fact,160 问)的准确率;D1 DEV(`D1-all`、`D1-diff`、`D1-same` 与逐领域值);D2 DEV;D2c",
     [(5, "full evaluation values with per-unit values"), (3, "Acq1, Acq2, learned, per stratum, unread"), (3, "D1 levels"), (3, "Acc_D2, Acc_c")]),
    ("9.timing", "E2 9", "每个种子 F 的阶段 1 终点与 A 的阶段 1 终点", [(5, "F-stage1"), (5, "A-stage1"), (5, "full evaluation values")]),
    ("9.test-content", "E2 9", "TEST 评测的内容与 DEV 的完整评测相同", [(8, "per-model per-fact Scores, per-window NLL, per-item letter scores"),
                                                                 (8, "D1 on the kept TEST windows"), (8, "secondary damage")]),
    ("9.N-CB-test", "E2 9", "N 另做 TRAIN 闭卷", [(8, "N also per-fact CB (T3)")]),
    ("9.RAG-test", "E2 9", "RAG 只做 TEST-QA", [(8, "RAG on TEST")]),
    ("9.V1-I35", "E2 9", "含显存前置核对 V1-I35", [(7, "TEST memory pre-check (V1-I35) result")]),
    ("9.test-list", "E2 9", "**TEST 清单**(写入选择冻结记录)", [(6, "TEST list")]),
    ("10.1.R", "E2 10", "**主指标 R** = 终点的 Acq1(TEST)", [(8, "R, rho")]),
    ("10.1.rho", "E2 10", "**保留率 ρ**(只报告点估计,每个种子与 seed-average)", [(8, "rho"), (6, "all DEV quantities of protocol 10")]),
    ("10.2.a", "E2 10", "**a. R(终点的 Acq1)**", [(8, "a: F-rep4, F-rep1, A-seq - F-seq on R, batch-1 facts")]),
    ("10.2.b", "E2 10", "**b. F-cons**", [(8, "b: F-cons - F-seq on Acq2, batch-2 facts")]),
    ("10.2.stats", "E2 10", "各用 **98.75%** 区间", [(8, "deltas, 98.75% intervals, per-seed deltas, words or statuses")]),
    ("10.2.statuses", "E2 10", "一方不可比较的比较记为 NOT_REACHED", [(8, "words or statuses"), (6, "all DEV quantities of protocol 10")]),
    ("10.2.F-cons-R", "E2 10", "**F-cons 的 R(只报告)**", [(8, "F-cons R and R(F-cons) - R(F-seq) (report only, 95% interval) with the fixed sentence of protocol 10.2")]),
    ("10.3", "E2 10", "### 10.3 学习量匹配(TEST)", [(8, "matching (a only)")]),
    ("10.4-test", "E2 10", "### 10.4 次要(只报告点估计与 95% 区间,不给结论词)", [(8, "secondary damage")]),
    ("10.4-dev", "E2 10", "DEV 上第 10.1–10.8 节的全部量同样计算,写入选择冻结记录", [(6, "all DEV quantities of protocol 10 (secondary)")]),
    ("10.5", "E2 10", "### 10.5 代价(只报告)", [(5, "cost (steps, sentences, GPU seconds)"), (8, "cost")]),
    ("10.6", "E2 10", "### 10.6 干扰(只报告)", [(8, "interference"), (6, "all DEV quantities of protocol 10")]),
    ("10.7", "E2 10", "### 10.7 F-rep1 的分组(只报告)", [(8, "F-rep1 groups"), (5, "F-rep1 draws per batch-1 fact")]),
    ("10.8", "E2 10", "### 10.8 RAG 对照(只报告)", [(8, "RAG comparison with the fixed sentence of protocol 10.8")]),
    ("11.1 (via 12 step 11)", "E2 12", "计算第 10 节与第 11.1 节的全部 TEST 量与最终状态", [(8, "T1, T3, final status"), (3, "PN decision")]),
    ("14.list", "E2 14", "报告清单为 `ARM_SPACE.json: reported_values`", []),
    ("14.check-scores", "E2 14", "每次检查的 240 条 learned fact 的 Score(阶段与步数)", [(5, "every check (stage, q, Acq1, Acq2, 240 learned Scores)")]),
    ("14.F-rep1-draws", "E2 14", "F-rep1 每条批 1 fact 的取到次数", [(5, "F-rep1 draws per batch-1 fact")]),
    ("14.Z", "E2 14", "Z 的逐题比较结果", [(5, "Z comparisons")]),
    ("14.RAG-units-dev", "E2 14", "RAG 的逐 fact Score 与检索结果(每问的 4 个库序号)", [(4, "per-question retrieved library indices; per-fact Score")]),
    ("14.RAG-units-test", "E2 14", "RAG 的逐 fact Score 与检索结果(每问的 4 个库序号)", [(8, "per-question retrieved library indices, per-fact Score")]),
    ("14.NOT_RUN", "E2 14", "未运行的种子与阶段逐条列为 NOT_RUN", [(6, "NOT_RUN and reasons"), (10, "termination check")]),
    ("v1b14.unit-Score", "v1b 14", "每个模型的每条 fact 的 Score", [(3, "per-fact Score"), (5, "per-unit values"), (8, "per-model per-fact Scores")]),
    ("v1b14.unit-CB", "v1b 14", "CB、EM、AllCorrect", [(3, "per-fact Score and CB"), (8, "N also per-fact CB")]),
    ("v1b14.unit-check", "v1b 14", "每次学习量检查的 240 条 learned fact 的 Score", [(5, "240 learned Scores")]),
    ("v1b14.unit-NLL", "v1b 14", "每个 D1 窗口的 NLL", [(3, "per-window NLL"), (8, "per-window NLL")]),
    ("v1b14.unit-D2", "v1b 14", "每道 D2 题的 4 个字母分数", [(3, "per-item letter scores"), (8, "per-item letter scores")]),
    ("v1b14.clock", "v1b 14", "复制为 `results/gpu_clock.json` 与 `results/device_ledger.json` 入库", [(9, "GPU clock and device ledger")]),
    ("v1b14.termination", "v1b 14", "脚本、完整 stdout 与结论入库(`audit/termination_check.*`)", [(10, "termination check")]),
    ("v1b14.experiment-records", "v1b 14", "**实验记录模板**:沿用 Pilot 第 10 节(字段不可减);写两份", [(11, "experiment records")]),
    ("v1b14.list-form", "v1b 14", "逐项列出每个数值、所在的结果文件与字段", []),
]
nok = 0
for rid, src, quote, needs in REQ:
    in_src = quote in SRC[src]
    miss = [(idx, sub) for idx, sub in needs if sub not in RV[idx]["value"]]
    st = "ok" if in_src and not miss else "MISSING"
    nok += st == "ok"
    if st != "ok":
        FAILS.append(f"{rid}: {miss} quote found {in_src}")
    print(f"  {rid:<26} source {src:<7} quote found: {in_src}  -> {st} {miss if miss else ''}")
cmp("requirements satisfied", (nok, len(REQ)), (len(REQ), len(REQ)))
cmp("E2 9 excludes EM ('不做 TRAIN 闭卷(N 除外)、EM'); AllCorrect absent from the E2 protocol",
    ("不做 TRAIN 闭卷(N 除外)、EM" in SRC["E2 9"], "AllCorrect" in P), (True, False))

# ---------------------------------------------------------------- C4
print("\n== C4.1 result files named in protocol 12 and 14 -> files of the list")
FILES = ["gpu_trial/trial_record.json", "gpu_trial/gpu_clock.json", "results/step1_record.json",
         "results/preflight_record.json", "results/n_dev_record.json", "results/rag_dev_record.json",
         "results/runs/", "results/selection_freeze_record.json", "results/st10_record.json",
         "results/test_evaluation_result.json"]
listed = " ".join(r["file"] for r in RV)
for f in FILES:
    in12 = f in SRC["E2 12"]
    inl = (f in listed) if f.endswith("/") else (f.split("/")[-1] in listed)
    print(f"  {f:<42} named in protocol 12: {in12}  in the list: {inl}")
    if not (in12 and inl):
        FAILS.append(f"file {f}")
for f in ("results/gpu_clock.json", "results/device_ledger.json", "audit/termination_check.*"):
    inl = f.split("/")[-1] in listed
    print(f"  {f:<42} named in v1b 14 (kept by E2 14): {f in SRC['v1b 14']}  in the list: {inl}")
    if not (f in SRC["v1b 14"] and inl):
        FAILS.append(f"file {f}")
cmp("experiment-record file in the list (metrix/e2/results/experiment_record_*.json)",
    "metrix/e2/results/experiment_record_*.json" in listed, True)
cmp("runs named in protocol 12: results/runs/F-stage1-<seed>.json and Z-<seed>.json fit 'results/runs/<run>.json'",
    "`results/runs/F-stage1-<seed>.json`、`results/runs/Z-<seed>.json`" in SRC["E2 12"] and RV[5]["file"].endswith(
        "results/runs/<run>.json"), True)
cmp("every file of the list is under metrix/e2/", [r["file"] for r in RV if not r["file"].startswith("metrix/e2/")], [])

print("\n== C4.2 per-unit values (E2 14 additions and v1b 14) -> (item, field)")
UNIT = [("E2 14", "每次检查的 240 条 learned fact 的 Score", [(5, "every check (stage, q, Acq1, Acq2, 240 learned Scores)")]),
        ("E2 14", "F-rep1 每条批 1 fact 的取到次数", [(5, "F-rep1 draws per batch-1 fact")]),
        ("E2 14", "Z 的逐题比较结果", [(5, "Z comparisons")]),
        ("E2 14", "RAG 的逐 fact Score 与检索结果(每问的 4 个库序号)",
         [(4, "per-fact Score"), (4, "per-question retrieved library indices"),
          (8, "RAG on TEST: Acq1, Acq2, unread, per-question retrieved library indices, per-fact Score")]),
        ("v1b 14", "每个模型的每条 fact 的 Score",
         [(3, "per-fact Score and CB"), (5, "full evaluation values with per-unit values"), (8, "per-model per-fact Scores")]),
        ("v1b 14", "CB、EM、AllCorrect", [(3, "per-fact Score and CB"), (8, "N also per-fact CB (T3)")]),
        ("v1b 14", "每个 D1 窗口的 NLL",
         [(3, "per-window NLL"), (5, "full evaluation values with per-unit values"), (8, "per-window NLL")]),
        ("v1b 14", "每道 D2 题的 4 个字母分数",
         [(3, "per-item letter scores"), (5, "full evaluation values with per-unit values"), (8, "per-item letter scores")])]
for src, q, places in UNIT:
    found = q in SRC[src]
    res = []
    for idx, segtxt in places:
        f = next((ff for s, ff, _ in SEG[idx] if s == segtxt), None)
        names = [n for lst in parse_field(RV[idx]["field"]).values() for n in lst]
        res.append((idx, f, f in names))
    ok = found and all(x[2] for x in res)
    if not ok:
        FAILS.append(f"unit {q}")
    print(f"  {src:<6} {q:<40} quote found {found}; -> {[(f'[{i}]', f) for i, f, _ in res]}  {'ok' if ok else 'MISSING'}")

print("\n== C4.3 cross references (protocol and JSON) against the files and fields of the list")
d1t = DAM["d1"]["test"]
cmp("DAMAGE d1.test.windows: per-domain number recorded in results/st10_record.json; [7].file is it, [7].field has d1_test",
    ("recorded in results/st10_record.json" in d1t["windows"], RV[7]["file"] == "metrix/e2/results/st10_record.json",
     "d1_test" in parse_field(RV[7]["field"])[None]), (True, True, True))
cmp("DAMAGE d1.test.rule: excluded counts and positions recorded in results/st10_record.json; [7].field has exclusions, d1_test",
    ("the positions of the excluded rows (results/st10_record.json)" in d1t["rule"],
     {"exclusions", "d1_test"} <= set(parse_field(RV[7]["field"])[None])), (True, True))
cmp("ARM stages['F-rep1.stage2'].record 'draws per batch-1 fact in stage 2' -> [5] field draws",
    (ARM["stages"]["F-rep1.stage2"]["record"], "draws" in parse_field(RV[5]["field"])[None]),
    ("draws per batch-1 fact in stage 2", True))
cmp("ARM sharing E3: the stage-2 record states its start state_sha256 -> [5] field start; checked in the selection "
    "freeze record -> [6] field equality",
    ("each stage-2 (and Z) record states its start checkpoint's state_sha256" in ARM["sharing"]["equality_checks"]["E3"],
     "start" in parse_field(RV[5]["field"])[None], "equality" in parse_field(RV[6]["field"])[None]), (True, True, True))
cmp("ARM segments.8 'step 9: selection freeze record' and segments.TEST 'steps 10-13: ...; records; termination check'",
    (ARM["segments"]["8"].startswith("step 9: selection freeze record"),
     ARM["segments"]["TEST"].startswith("steps 10-13:") and ARM["segments"]["TEST"].endswith("records; termination check")),
    (True, True))
cmp("protocol 12: segment 8 is step 9; TEST has steps 10, 11, 12 (records), 13 (termination check) -> [11] 'steps 1-9 "
    "(before TEST) and steps 10-12' and [10] termination check",
    ("**段 8**(第 9 步;没有 GPU)" in SRC["E2 12"], "**TEST**(Owner 批准入库之后):第 10 步" in SRC["E2 12"],
     "第 11 步 显存前置核对(V1-I35)" in SRC["E2 12"], "第 12 步 实验记录;第 13 步 终止前核对(第 14 节)" in SRC["E2 12"]),
    (True, True, True, True))
cmp("protocol 12: v1b step numbers map onto E2 ('v1b 的第 10、11 步 = 本节 TEST 的第 10、11 步')",
    "v1b 的第 10、11 步 = 本节 TEST 的第 10、11 步" in SRC["E2 12"], True)
cmp("protocol references to v1b record keys use the same top-level names as the E2 fields "
    "(preflight_record.json: preflight.*; st10_record.json: files)",
    ("`metrix/e1-v1b/results/preflight_record.json: preflight.measured_seconds`" in P,
     "`metrix/e1-v1b/results/st10_record.json: files`" in P,
     RV[2]["field"] == "preflight", "files" in parse_field(RV[7]["field"])[None]), (True, True, True, True))
sf = "`results/selection_freeze_record.json`(各运行的停止步、检查值、状态、`state_sha256`、相等性核对 E2、E3 的结果、NOT_RUN 与原因、F-rep1 的取到次数、DEV 报告量、TEST 清单"
cmp("protocol 12 step 9 lists the selection freeze record's content", sf in SRC["E2 12"], True)
print("  step 9 content -> list: 状态/停止步/检查值/state_sha256 -> [6] statuses (inferred) and [5] stop, checks, start;"
      " E2/E3 -> [6] equality; NOT_RUN -> [6] not_run; F-rep1 取到次数 -> [5] draws (and DEV F-rep1 groups -> [6]"
      " dev_values); DEV 报告量 -> [6] dev_values; TEST 清单 -> [6] test_checkpoints")
OBS.append("protocol 12 step 9 also puts per-run stop steps, check values, state_sha256 and F-rep1 draws in the "
           "selection freeze record; the list names them under [5] (runs: stop, checks, start, draws); [6] can hold "
           "them under 'statuses' — every value is listed at least once, as v1b 14 requires; unchanged by this fix")

print("\n== C4.4 frozen fields of the four JSON files after the fix")
for f in ("ARM_SPACE.json", "DATA_MANIFEST.json", "SPLIT_MANIFEST.json", "DAMAGE_MANIFEST.json"):
    fr = json.loads(show(NEW, E2 + f))["frozen"]
    print(f"  {f:<22} review_gate ends: ...{fr['review_gate'][-55:]}")
OBS.append("frozen.review_gate (four JSON files, unchanged) cites 'reports/REVISION_CHANGES.md parts 1-4'; part 5 "
           "(this fix) is not cited there. The field lists the Review Gate's revision items (part A of the two "
           "records), which are in parts 1-4; the fix is under part B item 2 and is recorded in protocol section 17 "
           "(new row -> part 5). Not a rule or a number")

print("\n== observations (not counted)")
for o in OBS:
    print("  -", o)
print("\n== summary")
print("  FAILS:", FAILS)
print("  C1, C4:", "consistent" if not FAILS else "NOT consistent")
