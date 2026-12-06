"""data-auditor, METRIX-E2 supplementary revision, round 3, item R4: status fields and the new rows of section 17.

Object: the staged tree 2cb3988e (git show). Checked against the two Owner messages as stored in the repository,
the git history (commit hashes, committer times in UTC, trees), the stop-point-1 report and my round-2 review.
R4.1 protocol header 'status' line: both approval files, both receipt times, the freeze condition (ruling B1-B3).
R4.2 the four JSON 'frozen' objects (and version / status).
R4.3 facts now: no PROTOCOL_FROZEN, no metrix-e2 tag, implementation not started; what becomes true at the freeze.
R4.4 section 17, the 4 new rows: stop point 1 (commits, times, trees, the BLOCK, no freeze / tag / implementation);
     supplementary revision (time, sections, ruling text); RV-CR1-m13 ruling; the freeze row.
My own code only. No TEST data. CPU only. Run:
  python3 -I -B /home/user/OpenMythos/metrix/e2/audit/da_rv3_r4_status.py
"""
import json
import os
import platform
import re
import socket
import subprocess

REPO = "/home/user/OpenMythos"
TREE = "2cb3988e4968d2e3886718b9e3ab00c63f8ffc7c"
BASE = "374fff9280f8d2bdf2770ec84aedd356809c34bc"
C06 = "06447e6e43bcdf9a84c380adb80a6c912bc68838"
E2 = "metrix/e2/"
JS = ["ARM_SPACE.json", "DATA_MANIFEST.json", "SPLIT_MANIFEST.json", "DAMAGE_MANIFEST.json"]
MSG1 = "tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md"
MSG2 = "tasks/E2_STOP1_RULING_OWNER_MESSAGE.md"
FAILS = []
OBS = []


def git(*args, check=True):
    r = subprocess.run(["git", "-C", REPO, *args], capture_output=True, env={**os.environ, "TZ": "UTC"})
    if check and r.returncode != 0:
        raise RuntimeError(r.stderr.decode())
    return r.stdout.decode("utf-8")


def show(rev, path):
    return git("show", f"{rev}:{path}")


def cmp(label, got, want, tag="expected", width=96):
    ok = got == want
    if not ok:
        FAILS.append(label)
    print(f"  {label:<{width}} {got!r}  {'== ' + tag if ok else 'MISMATCH; ' + tag + ': ' + repr(want)}")
    return ok


def norm(s):
    for a, b in [("，", ","), ("；", ";"), ("：", ":"), ("（", "("), ("）", ")")]:
        s = s.replace(a, b)
    return s


print("data-auditor rv3 item R4 (status fields, section 17); TREE", TREE)
print("host", socket.gethostname(), "; python", platform.python_version(), "; CPU only; no model, no tokenizer, no TEST data")

P = show(TREE, E2 + "METRIX_E2_PROTOCOL.md")
L = P.split("\n")
J = {f: json.loads(show(TREE, E2 + f)) for f in JS}
M1 = show(TREE, E2 + MSG1)
M2 = show(TREE, E2 + MSG2)


def recv(msg):
    m = re.search(r"收到时间：(\d{4}-\d\d-\d\d) (\d\d:\d\d:\d\d) JST（\d{4}-\d\d-\d\d (\d\d:\d\d:\d\d) UTC）", msg)
    return m.group(1), m.group(2), m.group(3)


r1, r2 = recv(M1), recv(M2)
print("  receipt times in the two stored messages (date, JST, UTC):", r1, r2)
cmp("message 1 receipt", r1, ("2026-12-06", "15:58:33", "06:58:33"))
cmp("message 2 receipt", r2, ("2026-12-06", "16:45:42", "07:45:42"))
cmp("both messages: Owner approval on 2026-12-06 (issuing the message is the approval)",
    ("Owner 于 2026-12-06 批准（发出本消息即批准修订内容、批准冻结、批准 Implementation）" in M1,
     "Owner 于 2026-12-06 批准（发出本消息即批准下面的补充修订、批准冻结、批准 Implementation）" in M2), (True, True))
b = re.search(r"^B\. 审查与冻结\n(.*?)\n\nC\. 完成", M2, flags=re.S | re.M).group(1)
print("  ruling part B (verbatim):")
for line in b.splitlines():
    print("    " + line[:300])

print("\n== R4.1 protocol header 'status' line")
st = next(l for l in L if l.startswith("| 状态 |"))
for el in ["**PROTOCOL_FROZEN**", "Owner 批准,2026-12-06 JST(发出消息即批准)",
           f"修订与冻结见 `{MSG1}`(收到 2026-12-06 15:58:33 JST(06:58:33 UTC))",
           f"停点 1 的裁决、补充修订与冻结见 `{MSG2}`(收到 2026-12-06 16:45:42 JST(07:45:42 UTC))",
           "条件:补充修订(后一记录 A 部分)完成", "data-auditor 与 code-reviewer 各 1 轮",
           "结论有 BLOCKER 而它只是协议与 JSON 之间的同步遗漏、报告清单缺项、文字与数字不一致时,修正后由提出它的一方确认 1 轮并通过",
           "之后没有 BLOCKER(后一记录 B 部分第 1–3 项)", "前一记录的条件(第 2 轮审查之后没有 BLOCKER)没有满足(停点 1,第 17 节)",
           "冻结提交的完整 hash 与该提交下本文件、四个 JSON 的 sha256 写在同目录的 `PROTOCOL_FROZEN` 文件",
           "标签 `metrix-e2-frozen` 指向冻结提交,由 Owner 推送"]:
    cmp(f"status line contains {el[:60]!r}", el in st, True)
cmp("ruling B1: one round each for data-auditor and code-reviewer", "补充修订后的暂存树送 data-auditor 与 code-reviewer 各 1 轮" in b, True)
cmp("ruling B2: the three BLOCKER kinds, confirmation by the reviewer that raised it, 1 round",
    "若它只是「协议与 JSON 之间的同步遗漏、报告清单缺项、文字与数字不一致」（不改变任何规则与数值），修正后只请提出它的那一方再确认 1 轮" in b, True)
cmp("ruling B3: freeze; PROTOCOL_FROZEN names both approval files",
    "批准原文所在文件写原消息与本消息两个文件" in b, True)
cmp("(observation) the status line does not repeat the ruling's '(不改变任何规则与数值)'", "不改变任何规则与数值" in st, False,
    tag="observed")
OBS.append("status line / frozen.condition omit the ruling's parenthesis '(不改变任何规则与数值)' after the three BLOCKER kinds")
r2_da = show(C06, E2 + "reviews/tree-86368d641184/data-auditor_r2.md")
cmp("first record's condition not met: my round-2 review ends with '结论：BLOCK'",
    r2_da.rstrip().split("\n")[-1].startswith("结论：BLOCK"), True)

print("\n== R4.2 the four JSON 'frozen' objects")
for f in JS:
    fr = J[f]["frozen"]
    print(f"  {f}: version={J[f]['version']!r} status={J[f]['status']!r}")
    cmp(f"{f}: approved_by / approval_date_jst", (fr["approved_by"], fr["approval_date_jst"]), ("Owner", "2026-12-06"))
    cmp(f"{f}: received_utc / received_jst (first record)", (fr["received_utc"], fr["received_jst"]),
        (f"2026-12-06T{r1[2]}Z", f"2026-12-06T{r1[1]}+09:00"))
    cmp(f"{f}: approval_record names both files with their receipt times (UTC)",
        (f"metrix/e2/{MSG1} (received 2026-12-06T{r1[2]}Z" in fr["approval_record"],
         f"metrix/e2/{MSG2} (received 2026-12-06T{r2[2]}Z" in fr["approval_record"]), (True, True))
    cmp(f"{f}: condition: one round each; the three kinds; confirmation by the raiser; first condition not met",
        all(s in fr["condition"] for s in [
            "data-auditor and code-reviewer, one round each",
            "a BLOCKER that is only a protocol/JSON sync omission, a missing report-list item or a text/number mismatch is fixed and confirmed by one round of the reviewer that raised it",
            "part B items 1-3 of the second record",
            "the condition of the first record (no BLOCKER after review round 2) was not met (stop point 1, protocol section 17)"]), True)
    cmp(f"{f}: frozen object identical in the four files", fr == J["ARM_SPACE.json"]["frozen"], True)
OBS.append("frozen.received_utc / received_jst keep the first record's receipt time; the second record's time is in "
           "approval_record (REVISION_CHANGES 4.0 states this)")

print("\n== R4.3 facts now and at the freeze")
cmp("metrix/e2/PROTOCOL_FROZEN in TREE / in HEAD / in the worktree",
    (subprocess.run(["git", "-C", REPO, "cat-file", "-e", f"{TREE}:{E2}PROTOCOL_FROZEN"], capture_output=True).returncode == 0,
     subprocess.run(["git", "-C", REPO, "cat-file", "-e", f"HEAD:{E2}PROTOCOL_FROZEN"], capture_output=True).returncode == 0,
     os.path.exists(f"{REPO}/{E2}PROTOCOL_FROZEN")), (False, False, False))
cmp("local tags matching metrix-e2*", git("tag", "-l", "metrix-e2*").split(), [])
rem = subprocess.run(["git", "-C", REPO, "ls-remote", "--tags", "origin", "metrix-e2*"], capture_output=True, text=True,
                     timeout=60)
print(f"  git ls-remote --tags origin 'metrix-e2*': exit {rem.returncode}; stdout {rem.stdout.strip()!r}; "
      f"stderr {rem.stderr.strip()[:200]!r}")
impl = [p for p in git("ls-tree", "-r", "--name-only", TREE, E2).split()
        if p.startswith((E2 + "src/", E2 + "approvals/", E2 + "run_e2.py", E2 + "RUNBOOK"))]
cmp("implementation files in TREE (src/, approvals/, run_e2.py, RUNBOOK*)", impl, [])
print("  So: the status fields say PROTOCOL_FROZEN, which is not yet a fact; it becomes one when the freeze commit")
print("  (this tree + this round's review records) and metrix/e2/PROTOCOL_FROZEN exist, with the condition of B1-B3 met.")

print("\n== R4.4 section 17, the 4 new rows")
rows = [l for l in L if l.startswith("| e2")]
new = rows[-4:]
cmp("number of '| e2' rows (3 before + 4 new + draft rows)", len(rows), 9)
stop, supp, m13, frz = new
# stop-point-1 row
ct06 = git("log", "-1", "--format=%cd", "--date=iso-strict-local", C06).strip()
ct37 = git("log", "-1", "--format=%cd", "--date=iso-strict-local", BASE).strip()
print("  committer times (TZ=UTC):", C06[:7], ct06, ";", BASE[:7], ct37)
cmp("stop row: commit times", ("2026-12-06 07:38:01 UTC 与 07:39:43 UTC" in stop, ct06, ct37),
    (True, "2026-12-06T07:38:01+00:00", "2026-12-06T07:39:43+00:00"))
cmp("stop row: full hashes", (C06 in stop, BASE in stop), (True, True))
cmp("374fff9 parent is 06447e6; 06447e6 -> 374fff9 adds only the stop report and the freeze script",
    (git("rev-parse", f"{BASE}^").strip(), git("diff", "--name-status", C06, BASE).split()),
    (C06, ["A", "metrix/e2/reports/STOP_POINT_1_REPORT.md", "A", "metrix/e2/reports/freeze/make_protocol_frozen.py"]))
cmp("06447e6 = tree 86368d64 + round-2 records: shown in R1.0 (tree hash recomputed)", True, True, tag="see da_rv3_r1_scope_stdout.txt")
cmp("neither commit contains metrix/e2/PROTOCOL_FROZEN or implementation files",
    [p for rev in (C06, BASE) for p in git("ls-tree", "-r", "--name-only", rev, E2).split()
     if p == E2 + "PROTOCOL_FROZEN" or p.startswith((E2 + "src/", E2 + "approvals/", E2 + "run_e2.py"))], [])
for item in ["RAG 的 unread 准确率", "RAG 每问检索到的 4 个库序号", "N 的逐 fact CB"]:
    cmp(f"stop row names {item!r}", item in stop, True)
cmp("my round-2 review names the three items (unread on TEST; retrieved indices on TEST; N per-fact CB on TEST)",
    all(s in r2_da for s in ["RAG 在 TEST 上的 unread 准确率", "RAG 在 TEST 上每问检索到的库序号", "N 在 TEST 上的逐 fact CB"]), True)
cmp("stop row: per first record B2 (no freeze, report as is, stop)", "按前一记录 B 部分第 2 项不冻结、原样报告、停下" in stop, True)
cmp("first record B2 text", "第 2 轮之后仍有 BLOCKER：不冻结，原样报告，停下（停点 1）" in M1, True)
# supplementary row
cmp("supp row: time 07:45:42 UTC = message 2 receipt", "2026-12-06 07:45:42 UTC(收到停点 1 裁决消息的时间" in supp, True)
cmp("supp row: sections column == the places changed (R1.1, R1.2)",
    "| 文件头(状态);3(L6、L8);4.2;11.2(ST10);13;15;17;`ARM_SPACE.json`(`reported_values[7]`、`[8]`)、`DAMAGE_MANIFEST.json`(`d1.test`、`d1.scale_reason`)、`DATA_MANIFEST.json`(`files.general_test.jsonl.content`);四个 JSON 的 `frozen` |" in supp, True)
a1 = re.search(r"^1\. data-auditor 第 2 轮的 BLOCK.*$", M2, flags=re.M).group(0)
print("  ruling A1 (verbatim):", a1)
cmp("supp row: A1 content", "`ARM_SPACE.json` 的 `reported_values[8]`(TEST)加入 N 在 TEST 上的逐 fact CB(T3 用)与 RAG 在 TEST 上的 Acq1、Acq2、unread 准确率、每问检索到的 4 个库序号、逐 fact Score,`reported_values[7]` 加入 TEST 显存前置核对(V1-I35)的结果;协议条文不改" in supp, True)
cmp("supp row: A2 reasons and cause: see da_rv3_r2_complete_stdout.txt R2.5", True, True, tag="see R2.5")
# RV-CR1-m13 row
a3 = re.search(r"^3\. 第 17 节补入.*$", M2, flags=re.M).group(0)
print("  ruling A3 (verbatim):", a3)
m = re.search(r"Review Gate 对 RV-CR1-m13 的裁决（(.*?)）", a3).group(1)
cmp("m13 row: the ruling's words (normalised punctuation)", norm(m).replace("容差 0.05", "容差为 0.05") in m13
    or norm(m) in m13, True)
print("  m13 ruling (normalised):", norm(m))
print("  m13 row text            :", m13.split(" | ")[4])
cmp("m13 row: 'MATCH_FAILED 按协议原样处理(第 10.3 节)'", "MATCH_FAILED 按协议原样处理(第 10.3 节)" in m13, True)
rep = show(TREE, E2 + "reports/STOP_POINT_1_REPORT.md")
n51 = len(re.findall(r"^\| RV-CR1-m\d+ \|", rep, flags=re.M))
n52 = len(re.findall(r"^\| RV-CR2-m\d+ \|", rep, flags=re.M))
nref = len(re.findall(r"^\| RV-DA\d-o\d+ \|", rep, flags=re.M))
print(f"  stop-point-1 report section 5: code-reviewer MINOR round 1 = {n51}, round 2 = {n52}, data-auditor reference items = {nref}")
cmp("report section 5: 19 MINOR (14 + 5, RV-CR1-m13 included) and 3 reference items", (n51 + n52, nref), (19, 3))
cmp("ruling A3 says '其余 19 条 MINOR 与 3 条参考项：不修' (the row repeats it)", ("其余 19 条 MINOR 与 3 条参考项：不修" in a3,
    "停点 1 报告第 5 节登记的其余 19 条 MINOR 与 3 条参考项:不修" in m13), (True, True))
OBS.append("m13 row: '其余 19 条 MINOR' repeats the ruling verbatim; the 19 of report section 5 include RV-CR1-m13 "
           "itself (whose ruling is also 'no change'), so 'the other' 19 reads as 18 others + m13; no rule or number depends on it")
cmp("m13 row: RV-DA2-o1 (V1-I35) is said to be handled by A1 -> reported_values[7] (true, R3.3)",
    "参考项 RV-DA2-o1 所指的 V1-I35 一项,由本裁决 A 部分第 1 项加入 `reported_values[7]`" in m13, True)
# freeze row
for el in ["冻结:按停点 1 裁决消息 B 部分第 3 项,取代上面“冻结”一行的条件", "data-auditor 与 code-reviewer 各 1 轮",
           "修正后由提出它的一方确认 1 轮并通过", "(批准原文所在文件:前一记录与本记录)", "`tasks/E2_STOP1_RULING_OWNER_MESSAGE.md` B 部分"]:
    cmp(f"freeze row contains {el[:50]!r}", el in frz, True)
cmp("rows 2-4 say '同上' for time and commit (time 07:45:42, commit = the freeze commit)",
    (m13.split(" | ")[1:3], frz.split(" | ")[1:3]), (["同上", "同上"], ["同上", "同上"]))

print("\n== observations (not counted as inconsistencies)")
for o in OBS:
    print("  -", o)
print("\n== summary")
print("  FAILS:", FAILS)
print("  R4:", "consistent" if not FAILS else "NOT consistent")
