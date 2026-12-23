"""data-auditor, METRIX-E2 supplementary revision, round 3, item R3: the report list (ARM_SPACE.json reported_values).

Object: the staged tree 2cb3988e (git show). Every report requirement of protocol sections 8, 9, 10 and 14 (and of the
v1b section 14 that section 14 inherits: per-unit values, experiment records, the form of the report list), each with a
quote that must occur in its source, is matched against the 11 items of reported_values (substrings that must occur
in the item named). Also: the six values and V1-I35 of ruling A1; the v1b report list item by item against the E2 one;
the result files named in protocol 12 against the files of the list.
My own code only. No TEST data. CPU only. Run:
  python3 -I -B /home/user/OpenMythos/metrix/e2/audit/da_rv3_r3_report_list.py
"""
import json
import platform
import socket
import subprocess

REPO = "/home/user/OpenMythos"
TREE = "2cb3988e4968d2e3886718b9e3ab00c63f8ffc7c"
V1B = "cad9de8e594c400083cabffcd99830c94b81f486"
E2 = "metrix/e2/"
FAILS = []
FINDINGS = []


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
    """Text of '## <num>.' up to the next '## ' heading."""
    lines = text.split("\n")
    start = next(i for i, l in enumerate(lines) if l.startswith(f"## {num}."))
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    return "\n".join(lines[start:end])


print("data-auditor rv3 item R3 (report list); TREE", TREE)
print("host", socket.gethostname(), "; python", platform.python_version(), "; CPU only; no model, no tokenizer, no TEST data")

P = show(TREE, E2 + "METRIX_E2_PROTOCOL.md")
ARM = json.loads(show(TREE, E2 + "ARM_SPACE.json"))
RV = ARM["reported_values"]
V1BP = show(V1B, "metrix/e1-v1b/METRIX_E1V1B_PROTOCOL.md")
V1BT = json.loads(show(V1B, "metrix/e1-v1b/TARGET_SPACE.json"))["reported_values"]
SRC = {"E2 8": section(P, 8), "E2 9": section(P, 9), "E2 10": section(P, 10), "E2 11": section(P, 11),
       "E2 12": section(P, 12), "E2 14": section(P, 14), "v1b 14": section(V1BP, 14)}

print("\n== R3.0 the list")
cmp("number of reported_values items", len(RV), 11)
for i, r in enumerate(RV):
    print(f"  [{i}] keys={list(r)}  file={r['file']}")
    print(f"       value={r['value']}")

# requirement: (id, source key, quote in source, [(item index, substring), ...] all of which must hold)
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
    ("v1b14.experiment-records", "v1b 14", "**实验记录模板**:沿用 Pilot 第 10 节(字段不可减);写两份", [("any", "experiment record")]),
]
print("\n== R3.1 requirements of protocol 8, 9, 10, 14 (and the inherited v1b 14) against the list")
for rid, src, quote, needs in REQ:
    in_src = quote in SRC[src]
    if not in_src:
        FAILS.append(f"{rid}: quote not found in {src}")
    miss = []
    for idx, sub in needs:
        if idx == "any":
            if not any(sub.lower() in r["value"].lower() for r in RV):
                miss.append(("any", sub))
        elif sub not in RV[idx]["value"]:
            miss.append((idx, sub))
    status = "ok" if (in_src and not miss) else "MISSING"
    print(f"  {rid:<26} source {src:<7} quote found: {in_src}  -> {status} {miss if miss else ''}")
    if miss:
        FAILS.append(f"{rid}: {miss}")
        FINDINGS.append((rid, src, quote, miss))
cmp("E2 9 excludes EM ('不做 TRAIN 闭卷(N 除外)、EM'), AllCorrect absent from the E2 protocol (per-unit EM / AllCorrect not applicable)",
    ("不做 TRAIN 闭卷(N 除外)、EM" in SRC["E2 9"], "AllCorrect" in P), (True, False))
cmp("E2 12 TEST step 12 is the experiment record ('第 12 步 实验记录')", "第 12 步 实验记录" in SRC["E2 12"], True)
cmp("E2 14 inherits v1b 14 ('沿用 v1b 第 14 节(入库要求、报告清单、终止前核对、提前结束与 PASS_EARLY_STOP)')",
    "沿用 v1b 第 14 节(入库要求、报告清单、终止前核对、提前结束与 PASS_EARLY_STOP)" in SRC["E2 14"], True)
cmp("E2 header: '沿用 v1b 第 X 节' carries the whole effect of that v1b section",
    "“沿用 v1b 第 X 节”沿用的是该节在 v1b 中的全部效力" in P, True)

print("\n== R3.2 the form of the list (v1b 14: '逐项列出每个数值、所在的结果文件与字段')")
q = "逐项列出每个数值、所在的结果文件与字段"
cmp("v1b 14 report-list sentence contains the quote", q in SRC["v1b 14"], True)
keys_e2 = [sorted(r) for r in RV]
keys_v1b = sorted({tuple(sorted(r)) for r in V1BT})
print("  key sets of the v1b items:", keys_v1b)
print("  key sets of the E2 items:", sorted({tuple(k) for k in keys_e2}))
no_field = [i for i, r in enumerate(RV) if "field" not in r]
cmp("E2 items without a 'field' (the field of the result file)", no_field, [])
if no_field:
    FINDINGS.append(("list-form: field", "v1b 14", q, no_field))

print("\n== R3.3 ruling A1: the six TEST values and V1-I35")
A1 = [(8, "N also per-fact CB (T3)"), (8, "RAG on TEST: Acq1"), (8, "RAG on TEST: Acq1, Acq2"),
      (8, "RAG on TEST: Acq1, Acq2, unread"), (8, "per-question retrieved library indices, per-fact Score"),
      (7, "TEST memory pre-check (V1-I35) result")]
for idx, sub in A1:
    cmp(f"[{idx}] contains {sub!r}", sub in RV[idx]["value"], True)
cmp("[8] value == my round-2 suggested insertion + the A2 windows clause, at the stated place",
    RV[8]["value"].startswith("TEST: per-model per-fact Scores, per-window NLL, per-item letter scores; N also per-fact CB (T3); "
                              "RAG on TEST: Acq1, Acq2, unread, per-question retrieved library indices, per-fact Score; "
                              "D1 on the kept TEST windows with the number of windows per domain; R, rho, "), True)
cmp("[7] file is the ST10 record (where the ruling put V1-I35)", RV[7]["file"], "metrix/e2/results/st10_record.json")

print("\n== R3.4 the v1b list item by item -> the E2 list")
NA = "not applicable in E2 (11.2: no F@d0, Gate 0, Gate D, margin, L selection, iso point)"
MAP = {0: [0], 1: [1], 2: [2], 3: [3], 4: NA, 5: NA, 6: [5], 7: NA, 8: NA, 9: NA, 10: [6], 11: [7], 12: [8],
       13: [9], 14: None, 15: [10]}
cmp("E2 11.2 says these are not in E2", "E2 没有 F@d0、Gate 0、Gate D、margin、L 的选择与 iso 点" in SRC["E2 11"], True)
for i, r in enumerate(V1BT):
    m = MAP[i]
    tgt = "MISSING" if m is None else (m if isinstance(m, str) else ", ".join(f"E2[{k}] {RV[k]['file']}" for k in m))
    print(f"  v1b[{i:>2}] {r['file']:<75} -> {tgt}")
    if m is None:
        FAILS.append(f"v1b[{i}] has no E2 counterpart")
print("  v1b[14] value:", V1BT[14])

print("\n== R3.5 result files named in protocol 12 (and 14) -> files of the list")
FILES = ["gpu_trial/trial_record.json", "gpu_trial/gpu_clock.json", "results/step1_record.json",
         "results/preflight_record.json", "results/n_dev_record.json", "results/rag_dev_record.json",
         "results/runs/", "results/selection_freeze_record.json", "results/st10_record.json",
         "results/test_evaluation_result.json"]
listed = " ".join(r["file"] for r in RV)
for f in FILES:
    in12 = f"`{f}" in SRC["E2 12"] or f.rstrip("/") in SRC["E2 12"]
    inlist = f.split("/")[-1] in listed if not f.endswith("/") else f in listed
    print(f"  {f:<42} named in protocol 12: {in12}  in the list: {inlist}")
    if in12 and not inlist:
        FAILS.append(f"file {f} not in the list")
cmp("an experiment-record file path is named anywhere in the E2 protocol or ARM_SPACE.json",
    any(s in P + json.dumps(ARM, ensure_ascii=False) for s in ("experiment_record", "experiment record")), True)

print("\n== R3.6 since when (information): the draft 7410a93 and the stop-point-1 commit 374fff9")
for rev in ("7410a93c4648320e6ee56965d5857385d9b78cf2", "374fff9280f8d2bdf2770ec84aedd356809c34bc"):
    rv_old = json.loads(show(rev, E2 + "ARM_SPACE.json"))["reported_values"]
    print(f"  {rev[:7]}: items {len(rv_old)}; key sets {sorted({tuple(sorted(r)) for r in rv_old})}; "
          f"an 'experiment record' item: {any('experiment record' in r['value'].lower() for r in rv_old)}")

print("\n== findings (report-list omissions; none changes a rule or a number)")
for f in FINDINGS:
    print("  ", f)
print("\n== summary")
print("  FAILS:", FAILS)
print("  R3:", "consistent" if not FAILS else "NOT consistent")
