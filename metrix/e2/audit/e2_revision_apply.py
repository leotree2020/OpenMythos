# One-off script that applied the revision to the draft at 7410a93 (protocol line numbers refer to the draft;
# it refuses to run twice: every old text must occur exactly once). Kept as the provenance of reports/REVISION_CHANGES.md.
#!/usr/bin/env python3
"""Apply the Review Gate revision (Owner message A items 1-8) to metrix/e2: protocol text replacements (each old text
must occur exactly once) and JSON field changes; write metrix/e2/reports/REVISION_CHANGES.md (old text -> new text)."""
import json
import sys
from pathlib import Path

E2 = Path("/home/user/OpenMythos/metrix/e2")
PROTO = E2 / "METRIX_E2_PROTOCOL.md"
MSG = "`tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md`"
RG = "Review Gate 2026-12-06"
V1B_GD = "e8350160464963e684e0c58826d53250dec4de366a716d3111aa8ec5089ce281"
FIX = "「F-cons 的终点由「Acq1 ≥ 0.80 即停」的规则决定，它的 R 高于 F-seq 不作为机制有效的证据；F-cons 的信息在 Acq2 的保持与代价。」"
BASELINE = "「复习与 RAG 是最简单的做法。E2 起，任何参数学习机制在报告“更好”之前，都须给出与这两者的比较；不优于它们的机制不加。」"

text = PROTO.read_text(encoding="utf-8")
lines = text.split("\n")


def L(n):
    return lines[n - 1]


def LL(a, b):
    return "\n".join(lines[a - 1:b])


edits = []  # (items, where, old, new)


def E(items, where, old, new):
    edits.append((items, where, old, new))


# ---------------------------------------------------------------------------------------------- header (item 8 etc.)
E("8", "标题", L(1), "# METRIX · E2 · PROTOCOL")
E("8", "文件头 Task ID", L(5), "| Task ID | METRIX-E2 协议撰写 Task Order V1.0(`tasks/E2_PROTOCOL_TASK_ORDER_V1.md`;Owner 2026-12-06 14:08 JST 批准);修订(唯一一次)与冻结:Owner 2026-12-06 批准的「修订、冻结、实现」三合一任务(" + MSG + ";收到时间 2026-12-06 15:58:33 JST(06:58:33 UTC)) |")
E("8", "文件头 状态", L(6), "| 状态 | **PROTOCOL_FROZEN**(Owner 批准,2026-12-06 JST(发出消息即批准);收到批准的时间 2026-12-06 15:58:33 JST(06:58:33 UTC);原文 " + MSG + "。条件:A 部分的修订完成,且 B 部分的审查(code-reviewer 与 data-auditor 各最多 2 轮)之后没有 BLOCKER(同一记录 B 部分第 2、3 项)。冻结提交的完整 hash 与该提交下本文件、四个 JSON 的 sha256 写在同目录的 `PROTOCOL_FROZEN` 文件;标签 `metrix-e2-frozen` 指向冻结提交,由 Owner 推送) |")
E("4、5、8", "文件头 待决字段", L(11), "| 待决字段 | 无。撰写时的两项待决(第 15 节)都已定:H = 11.0 小时(ST7 = 11.0 小时;ST11 界限 = 0.875 × 11.0 = 9.625 小时;按修订第 5 项的规则算出,不超过 Owner 批准的 12 小时;第 13 节);D1 DEV 的参考哈希一项取消(D1 DEV 沿用 v1b 的 D1 DEV,参考哈希为 v1b 的 `e8350160…`;第 4.2 节)。Owner 批准,2026-12-06(" + MSG + " A 部分第 4、5、8 项) |")

# ---------------------------------------------------------------------------------------------- section S (items 1, 2)
E("2", "第 S 节表 阶段 1 一行", L(21), "| 阶段 1 到达 Acq1 ≥ 0.80 的步数 | F 78 步(0.8208);A 60 步(0.8417) | 阶段 1 的 S_max = 180(第 5.2 节;F 为 SB1 步数的 2.31 倍,A 为 3.00 倍;本节末段);第 13 节的预期值 |")
E("2", "第 S 节表 阶段 2 一行", L(22), "| 阶段 2 到达 Acq2 ≥ 0.80 的步数 | F-seq 54 步;A-seq 42 步;每批 4 + 4 的复习 126 步 | 阶段 2 的 S_max:F-seq 150(SB1 步数的 2.78 倍)、F-rep4 300(2.38 倍)、A-seq 150(3.57 倍);F-rep1 180、F-cons 的阶段 3 150(SB1 没有对应的臂)(第 5.2 节;本节末段);第 13 节的预期值 |")
E("1", "第 S 节表 检查间隔一行", L(23), "| 检查间隔 | SB1:a < 0.50 时每 12 步,之后每 6 步;a 在 12 步之内可从 0.22 升到 0.73(A-seq 阶段 2 第 24 → 36 步) | 阶段 1:a < 0.50 时每 12 步、之后每 3 步,超调容差 0.05(Task Order 三.4;沿用 v1b);阶段 2 与阶段 3:从第 3 步起每 3 步,不设粗检,超调容差 0.10(" + RG + ",修订第 1 项;理由见本节末段) |")
old_s = "检查间隔(Task Order 三.4)与 τ_OS(v1b 第 6.4 节)是给定的,本协议不改;SB1 只有一个种子,发生的概率没有估计。是否接受这一风险由 Review Gate 决定(第 15 节)。"
new_s = ("SB1 只有一个种子,发生的概率没有估计。\n\n"
         "**修订(" + RG + ",修订第 1、2 项)**:阶段 1 不变(a < 0.50 时每 12 步,之后每 3 步;τ_OS = 0.05)。阶段 2 与阶段 3 从第 3 步起每 3 步检查一次,不设粗检;τ_OS = 0.10。"
         "理由:SB1 中 F-seq 的阶段 2 在 12 步内 Acq2 由 0.11 升到 0.57(第 24 → 36 步,9/80 → 17/30),随后每 6 步上升约 0.09 至 0.10(第 36 → 42 → 48 → 54 步:+0.083、+0.092、+0.096)。"
         "步数上限:阶段 1 为 180(F 与 A 相同);阶段 2 为 F-seq 150、F-rep4 300、F-rep1 180、A-seq 150;F-cons 的阶段 3 为 150。"
         "理由:SB1 的对应步数为 78 / 60(F / A 的阶段 1)、54(F-seq)、126(F-rep4,即每批 4 + 4 的复习)、42(A-seq),上限取其 2.3 倍以上(180 / 78 = 2.31,180 / 60 = 3.00,150 / 54 = 2.78,300 / 126 = 2.38,150 / 42 = 3.57)。")
E("1、2", "第 S 节末段(检查间隔与超调的余量)的末两句", old_s, new_s)

# ---------------------------------------------------------------------------------------------- section 0 (item 4)
E("4", "第 0 节“读取 TEST 数据”的定义", L(45),
  "- **“读取 TEST 数据”的定义**:沿用 v1 第 0 节的定义,适用于本协议的 TEST 来源(第 4 节):(1)`eval_sets.jsonl` 中 `split == \"test\"` 的行:第 12 节第 10 步(TEST 生成,Owner 批准之后)之前只按行首字节计数,不解码,第 10 步才解码。E2 的 D1 DEV 是 v1b 的 D1 DEV,取自来源文件的 dev 划分(第 4.2 节)。(2)MMLU 的 `all/test` parquet:第 10 步之前只允许对整个文件求 sha256 与读文件尾的行数。(3)v1b 的 TEST 记录(`metrix/e1-v1b/results/test_details/` 等逐单位 TEST 值)不读取。")

# ---------------------------------------------------------------------------------------------- section 1 (items 6, 1)
E("6", "第 1 节“方向依据”", L(52),
  "**方向依据**:项目方向文件第 4b 节与第 6 节的基线说明(复习与 RAG 是基线;Task Order 第一部分)。项目方向文件是 Project 文档,不在本仓库中;本协议引用它时,以 Owner 2026-12-06 的修订、冻结与实现消息(" + MSG + " A 部分第 6 项)为入库的出处:其第 6 节的基线说明为" + BASELINE + "(Owner 2026-12-06 10:47 JST 批准);第 4b 节要求 F 与 A 都带进 E2、任何「更好」的结论须同时报告 D1 与 D2、朴素复习基线须有数字。SB1 的使用见第 S 节。")
E("1", "第 1 节 Non-claims“另:结论只对”一条中的检查规则", "第 6 节的检查与停止规则(阶段内 warmup 后常数学习率;a < 0.50 时每 12 步、之后每 3 步检查;第一次 a ≥ 0.80 即停;第 5.2 节的 S_max)",
  "第 6 节的检查与停止规则(阶段内 warmup 后常数学习率;阶段 1 在 a < 0.50 时每 12 步、之后每 3 步检查,阶段 2、3 从第 3 步起每 3 步检查;第一次 a ≥ 0.80 即停;第 5.2 节的 S_max)")

# ---------------------------------------------------------------------------------------------- 2.4, 3 (item 4)
E("4", "第 2.4 节末句的括注", "(`general_dev.jsonl` 的参考哈希为待决字段,第 15 节)。",
  "(`general_dev.jsonl` 的参考哈希为 v1b 的 `" + V1B_GD + "`,第 4.2 节)。")
E("4", "第 3 节表 L6 一行的撰写时值", L(118), L(118).replace("D2 DEV 0;D1 DEV 在第 12 节第 1 步计算", "D2 DEV 0;D1 DEV 0(修订时,`audit/e2_rev_d1dev_check_stdout.txt`;第 12 节第 1 步重算)"))
E("4", "第 3 节表 L8 一行的撰写时值", L(120), L(120).replace("D2 DEV 0;D1 DEV 在第 12 节第 1 步计算", "D2 DEV 0;D1 DEV 0(修订时,640 个 E2 字符串,`audit/e2_rev_d1dev_check_stdout.txt`;第 12 节第 1 步重算)"))

# ---------------------------------------------------------------------------------------------- 4.2 (item 4)
E("4", "第 4.2 节首句", "需要排除的条目:Pilot、v1、v1b 的 DEV 与 TEST 中出现过的全部条目。",
  "需要排除的条目:D2 DEV 排除 v1(= v1b)DEV 用过的条目;D2 TEST 排除 Pilot、v1b 的 TEST 与 DEV 中出现过的全部条目;D1 TEST 只取从未用过的行(第 125–199 行,与 Pilot、v1b 的 TEST 与 DEV 都不相交,第 10 步核对)。D1 DEV 不排除、不重抽,直接沿用 v1b 的 D1 DEV(DEV 可以重复使用,只有 TEST 不可;" + RG + ",修订第 4 项;Task Order 中「排除 v1 / v1b 的 DEV」对 D1 的 DEV 不再适用)。")
E("4", "第 4.2 节表 D1 DEV 一行", L(136),
  "| D1 DEV `general_dev.jsonl` | `eval_sets.jsonl`(v1b 的来源与哈希)。`split == \"dev\"` 每个领域 100 行,全部是 v1 DEV(= v1b DEV;Pilot DEV 为其前 25 行) | **沿用 v1b 的 D1 DEV**:同样的行、同样的窗口、同样的参考哈希,不重新抽(" + RG + ",修订第 4 项)。第 12 节第 1 步按 v1 第 7.2 节 D1 DEV 的规则(每个领域全部 100 个 dev 行,按文件顺序;窗口同 v1;依次排除触发 L8(V1 字符串)、触发 L6 的窗口)生成,其规范化 SHA-256 必须等于 v1b 的参考哈希 `" + V1B_GD + "`(否则 ST12);再对它计算 E2 的 L6、L8(第 3 节;超限 → ST1) | 每个领域 100,共 400(与 v1b 相同)。修订时(CPU;`audit/e2_rev_d1dev_check.py` 及其输出):按上述规则重新生成,哈希等于 `e8350160…`,排除 0 个;E2 的 L8(640 个 E2 字符串)0,L6 0 |")
E("4", "第 4.2 节表 D1 TEST 一行", L(137),
  "| D1 TEST `general_test.jsonl` | 同上。`split == \"test\"` 每个领域 200 行:第 0–24 行为 Pilot TEST;v1b TEST 为第 25 行起保留的前 100 个窗口(没有排除时即第 25–124 行);第 125–199 行(每个领域 75 行)从未被任何 TEST 或 DEV 使用 | 第 10 步先按 v1 第 7.2 节的规则重新生成 v1b 的 `general_test.jsonl`(用 V1 字符串、锚文本与 V1 DEV 窗口),其 SHA-256 必须等于 `cbbc5b56…`(否则 ST10),得到 v1b TEST 用过的行;核对 E2 D1 TEST 的行(第 125–199 行)与这些行不相交(相交 → ST10)。然后每个领域,第 125–199 行按文件顺序**全部使用**,窗口同 v1,不排除、不抽取(" + RG + ",修订第 4 项);E2 的 L6、L8 的 TEST 部分按第 3 节计算(超限 → ST10) | 每个领域 75,共 300 |")
E("4", "第 4.2 节“缩小的理由”一段", L(141),
  "**规模**(Task Order 三.3:不足以维持 v1b 的规模时如实写出):D1 DEV 沿用 v1b 的 400 个窗口(每个领域 100);D1 TEST 只剩每个领域 75 行没有用过,全部使用(每个领域 75,共 300;v1b 为 100)。D2 DEV 只剩 731 行,取 700(余 31 行用于排除);D2 的 DEV 与 TEST 数量相同(沿用 v1 第 7.2 节的理由)。精度:D2 700 题时 `Acc_D2` 的抽样标准误约 0.019(正确率 0.5 时);E2 中损伤只报告点估计与区间,不设门槛。")
E("4", "第 4.2 节“D1 DEV 的解码时机”一段(删去)", L(143) + "\n\n", "")
E("7", "第 4.2 节“v1b TEST 的重新生成”末尾的括注", "不评测(请 Review Gate 确认这一做法,报告)。", "不评测(" + RG + " 接受,修订第 7 项)。")

# ---------------------------------------------------------------------------------------------- 5.2 (item 2)
for n, old, new in ((162, "S_max = 240;在停止步保存", "S_max = 180;在停止步保存"),
                    (163, "S_max = 240 |", "S_max = 150 |"),
                    (164, "S_max = 360 |", "S_max = 300 |"),
                    (165, "S_max = 240;记录", "S_max = 180;记录"),
                    (166, "S_max = 240 |", "S_max = 150 |")):
    E("2", "第 5.2 节表(第 %d 行)" % n, L(n), L(n).replace(old, new))
E("2", "第 5.2 节表 A-seq 一行", L(167), L(167).replace("到 Acq1 ≥ 0.80 即停,S_max = 240;保存", "到 Acq1 ≥ 0.80 即停,S_max = 180;保存").replace("到 Acq2 ≥ 0.80 即停,S_max = 240 |", "到 Acq2 ≥ 0.80 即停,S_max = 150 |"))
E("1、2", "第 5.2 节表后一段的末句", "S_max 都是 12 与 3 的倍数,训练到 S_max 时该步总是检查步。",
  "阶段 1 的 S_max(180)是 12 与 3 的倍数,阶段 2、3 的 S_max(150、300、180)是 3 的倍数;训练到 S_max 时该步总是检查步(第 6.2 节)。")

# ---------------------------------------------------------------------------------------------- 6.2, 6.3 (item 1)
E("1", "第 6.2 节第一段", L(195),
  "每个阶段的**目标批**:阶段 1、3 为批 1(a = Acq1),阶段 2 为批 2(a = Acq2)。检查步 q(阶段内步号):\n\n"
  "- **阶段 1**(F 与 A)分两段:q ∈ {12, 24, 36, …},直到某次检查第一次出现 a ≥ 0.50(该步记为 q0);之后每 3 步一次(q0 + 3, q0 + 6, …),直到停止;转入之后 a 即使回落到 0.50 以下也保持每 3 步。0.50 = 120/240 按精确有理数判定。\n"
  "- **阶段 2 与阶段 3**:从第 3 步起每 3 步检查一次(q ∈ {3, 6, 9, …}),直到停止;不设粗检(" + RG + ",修订第 1 项;理由见第 S 节)。")
E("1", "第 6.2 节“阶段开始时的 a”一段的末四句",
  "a_0 ≥ 0.50 时该阶段从一开始就每 3 步检查(q = 3, 6, 9, …);否则如上从 q = 12 开始。按 SB1(第 S 节),预计只有 F-cons 的阶段 3 会出现 a_0 ≥ 0.50(SB1 中 F-seq 终点的 Acq1 为 29/48)。这一读法请 Review Gate 确认(第 15 节)。",
  "阶段 1:a_0 ≥ 0.50 时该阶段从一开始就每 3 步检查(q = 3, 6, 9, …);否则如上从 q = 12 开始。阶段 2、3 的检查步与 a_0 无关。各阶段:a_0 ≥ 0.80 时按第 6.3 节第 5 条。这一读法 " + RG + " 接受(修订第 1 项)。")
E("1", "第 6.3 节第 3 条", L(205),
  "3. **超调容差**:阶段 1 为 τ_OS = 0.05(a_{s\\*} − 0.80 > 0.05,即 a_{s\\*} > 204/240);阶段 2 与阶段 3 为 τ_OS = 0.10(a_{s\\*} − 0.80 > 0.10,即 a_{s\\*} > 216/240;" + RG + ",修订第 1 项)。超过 → NOT_REACHED,原因 OVERSHOOT;checkpoint 照常保存、照常做完整 DEV 评测并记录,不参与比较。")
E("1", "第 6.3 节第 5 条的末句", "记录引用起点的记录(F-cons 的阶段 3:F-seq 的终点)。这一读法请 Review Gate 确认(第 15 节)。",
  "记录引用起点的记录(F-cons 的阶段 3:F-seq 的终点)。这一读法 " + RG + " 接受(修订第 1 项)。")

# ---------------------------------------------------------------------------------------------- 10.2, 10.3 (item 3)
new_102 = """### 10.2 主比较族(TEST,4 个;""" + RG + """,修订第 3 项)

- **a. R(终点的 Acq1)**:Δ_X = R(X) − R(F-seq),X ∈ {F-rep4, F-rep1, A-seq};fact 级配对 bootstrap,单位为批 1 的 120 条 fact(每层 60 条),先对种子取平均;每个种子另报点估计 Δ_s = R(X_s) − R(F-seq_s)。
- **b. F-cons**:Δ_cons = Acq2_TEST(F-cons) − Acq2_TEST(F-seq)(终点的 Acq2;看巩固旧知识时新知识是否保住);fact 级配对 bootstrap,单位为批 2 的 120 条 fact(每层 60 条),先对种子取平均;每个种子另报点估计 Δ_s = Acq2(F-cons_s) − Acq2(F-seq_s)。
- 多重比较:族内 Bonferroni,各用 **98.75%** 区间(第 0.625 与 99.375 百分位)。其余全部为次要。
- **m_R = 0.05**(a、b 都用这一 margin)。
- **结论词**(沿用 v1b 第 9.4 节(v1 第 9.4 节)的规则,方向按“越大越好”调整(a 为 R,b 为 Acq2);[lo, hi] 为 98.75% 区间,Δ_s 为三个种子的点估计):
  - **superior**:lo > 0,且三个 Δ_s 都 > 0;
  - **non-inferior**:不是 superior,lo > −m_R,且三个 Δ_s 都 > −m_R;
  - **inferior**:hi < −m_R,且三个 Δ_s 都 < −m_R;
  - **inconclusive**:其余情形。
  四者互斥且穷尽。要求三个种子的点估计同方向,是因为 bootstrap 只对 fact 重抽,不包含种子之间的变化(v1 第 7.3、9.4 节的理由)。
- 一方不可比较的比较记为 NOT_REACHED:只报告已有的 DEV 值(NOT_RUN 的种子没有值),TEST 值列为 NOT_PRODUCED(不可比较做法的 checkpoint 不进 TEST 清单,第 9 节)。F-cons 的阶段 3 为 NEVER 或 OVERSHOOT 时 F-cons 不可比较(第 6.3 节),b 记为 NOT_REACHED。匹配失败记为 MATCH_FAILED(第 10.3 节;只用于 a 的三个比较):照常计算并报告 TEST 数值。两者都不给结论词。
- **F-cons 的 R(只报告)**:R(F-cons) 与 R(F-cons) − R(F-seq)(seed-average 与每个种子的点估计,95% 区间,单位为批 1 的 120 条 fact)只报告,不给结论词,不进最终状态。报告中必须原样写入下面这句:**""" + FIX + """**"""
E("3", "第 10.2 节全文", LL(252, 264), new_102)
E("3", "第 10.3 节第二条", L(269), "- F-cons 不做此项匹配;`Acq2_TEST(F-cons) − Acq2_TEST(F-seq)` 是主比较族的 b(第 10.2 节)。")

# ---------------------------------------------------------------------------------------------- 11.2 (items 4, 5)
E("4", "第 11.2 节 ST1", L(306), "- ST1:第 12 节第 1 步任一泄漏检查的 DEV 部分超限 → 停;不训练;IMPLEMENTATION_FAIL(D1 DEV 沿用 v1b 的 400 个窗口,其内容由 ST12 的参考哈希核对,第 4.2 节)。")
E("5", "第 11.2 节 ST7 与 ST11", "- ST7:上限为 H(第 15 节待决字段;建议 12.5 小时)。ST11:界限为 0.875 × H,",
  "- ST7:上限为 H = 11.0 小时(第 13、15 节)。ST11:界限为 0.875 × H = 9.625 小时,")
E("4", "第 11.2 节 ST10 的后半", ";D1、D2 TEST 不足;重新生成的 v1b TEST 文件的哈希不等于 v1b 的记录;E2 DEV 池与 v1b TEST 用过的行相交。",
  ";D1 TEST 某个领域的窗口数不是 75,D2 TEST 不足 700;重新生成的 v1b TEST 文件的哈希不等于 v1b 的记录;E2 D1 TEST 的行(第 125–199 行)与 v1b TEST 用过的行相交。")
E("4", "第 11.2 节 ST12 中 general_dev 的括注",
  "`general_dev.jsonl` 按第 4.2 节“D1 DEV 的解码时机”:(甲)为冻结的参考哈希;(乙)第 1 步与段 T 的记录比对,之后以 `results/step1_record.json` 中的值为准)",
  "`general_dev.jsonl` 的参考哈希为 v1b 的 `e8350160…`,第 4.2 节)")
E("4", "第 11.2 节 ST20", L(312), "- ST20:第 12 节段 T 的判定不通过(沿用 v1b ST20,另加:E1 不相等)。")

# ---------------------------------------------------------------------------------------------- 12 (item 4)
E("4", "第 12 节段 T 中 general_dev 的括注", "哈希必须等于参考值,`general_dev.jsonl` 按第 4.2 节“D1 DEV 的解码时机”;不生成、不读取 TEST;",
  "哈希必须等于参考值;不生成、不读取 TEST;")
E("4", "第 12 节段 1 第 1 步中 general_dev 的括注", "核对参考哈希(ST12;`general_dev.jsonl` 按第 4.2 节“D1 DEV 的解码时机”);",
  "核对参考哈希(ST12);")

# ---------------------------------------------------------------------------------------------- 13 (items 5, 4)
E("5", "第 13 节标题", L(350), "## 13. 算力、H 与磁盘(Task Order 三.12;修订后:`audit/e2_compute_estimate_rev.py` 及其输出 `audit/e2_compute_estimate_rev_stdout.txt`;撰写时的 `audit/e2_compute_estimate.py` 与其输出保留为草案的记录)")
E("4", "第 13 节耗时常数中关于完整评测规模的一句", "E2 的完整评测比 v1b 的小(D1 120 个窗口、D2 700 题、没有 TRAIN 闭卷),用 t_ev 偏保守。",
  "E2 的完整 DEV 评测不大于 v1b 的(D1 DEV 与 v1b 相同为 400 个窗口;D2 700 题;没有 TRAIN 闭卷),用 t_ev 偏保守;TEST 的 D1 为 300 个窗口、D2 700 题。")
E("5", "第 13 节“上限”一条", L(358),
  "- **上限**(修订后):每次训练都训练到 S_max,并按最坏情形从第 3 步起每 3 步检查(阶段 2、3 按第 6.2 节如此;阶段 1 为 a_0 ≥ 0.50 的情形,a_0 < 0.50 时检查更少):每次的检查次数 S_max/3(180 → 60、150 → 50、300 → 100);Z 30 步 3 次检查(第 8 节);做法内提前结束与停止码都不使常数调小:n_load 14(N 1、F 阶段 1 3、A 9(模型与两个阶段的 base 副本)、TEST 的 N 1)、n_reload 39(段 2–7 共 18、TEST 21)、n_save 21、n_F 2,970、n_A 990、n_chk 1,299、n_ev 22、n_rag_dev 1、n_test 22(N 与 21 个 checkpoint)、n_rag_test 1。")
E("5", "第 13 节“预期值”一条", L(359),
  "- **预期值**(按 SB1 的步数,只供参考,不进任何门槛,不用于 ST11):每次训练的步数取第 S 节的 SB1 值,检查次数按修订后的第 6.2 节(F 阶段 1 78 步 17 次;F-seq 54 步 18 次;F-rep4 126 步 42 次;A 阶段 1 60 步 11 次;A-seq 42 步 14 次);F-rep1 与 F-cons 没有 SB1 数据,分别假定 63 步 21 次(读到与 F-seq 相同数量的批 2 句子)与 78 步 26 次(步数同 F 阶段 1);保存、重载、评测与 TEST 取上限。")
E("5", "第 13 节分段表与表后一句", LL(363, 374),
  "  | 段 1(预检 G、N、RAG) | 0.321 | 0.321 |\n"
  "  | 段 2(F 阶段 1 × 3 + Z × 3) | 1.012 | 0.424 |\n"
  "  | 段 3(F-seq) | 0.825 | 0.383 |\n"
  "  | 段 4(F-rep4) | 1.514 | 0.714 |\n"
  "  | 段 5(F-rep1) | 0.963 | 0.425 |\n"
  "  | 段 6(F-cons) | 0.825 | 0.494 |\n"
  "  | 段 7(A-seq) | 1.823 | 0.628 |\n"
  "  | 段 8(选择冻结记录) | 0 | 0 |\n"
  "  | TEST(Owner 批准之后) | 1.204 | 1.204 |\n"
  "  | 合计(计入 H) | **8.487** | **4.592** |\n"
  "\n"
  "  上限中学习量检查占 67.7%。预期值 4.59 小时(撰写时 4.07 小时;阶段 2 改为从第 3 步起每 3 步检查,检查次数增加)。")
E("5", "第 13 节 H 一条", L(375),
  "- **H**(" + RG + ",修订第 5 项;Owner 批准的 H 不超过 12 小时):取使上限估算 ≤ 0.875 × H、且把 t_chk 换成 1.15 × 15.93 秒时仍满足的最小值,向上取到 0.5 小时。上限 8.487 小时 / 0.875 = 9.699 → 10.0;t_chk = 1.15 × 15.93 = 18.32 秒时上限 9.348 小时 / 0.875 = 10.683 → 11.0(t_chk 取 1.15 × 实测 15.9327 秒时上限 9.349 小时,同为 11.0)。**H = 11.0 小时**(不超过 12 小时);ST7 = 11.0 小时;ST11 界限 = 0.875 × 11.0 = 9.625 小时。余量:按 v1b 的实测常数 1.138 小时,t_chk 为 1.15 倍时 0.276 小时;其它常数如 v1b 时,上限达到界限的 t_chk 为 19.09 秒(v1b 实测的 1.198 倍)。另报(只供参考,不用于 H):若 Z 也每 3 步检查(每个种子 10 次),上限 8.580 小时,t_chk 为 1.15 倍时 9.456 小时,都在界限之内。")
E("5", "第 13 节磁盘一条的末句", "建议租用 **≥ 250 GB**(× 1.2,向上取到 50 GB)。ST18 不变。",
  "建议租用 **≥ 250 GB**(× 1.2,向上取到 50 GB;修订后重算:checkpoint 的个数不变,建议值不变)。ST18 不变。")

# ---------------------------------------------------------------------------------------------- 15 (item 8)
E("8", "第 15 节标题与表", LL(383, 388),
  "## 15. 待决字段(全部已定)\n\n"
  "| # | 字段 | 冻结值 | 出处 |\n"
  "|---|---|---|---|\n"
  "| 1 | GPU 累计时间上限 H(ST7 = H;ST11 界限 = 0.875 × H) | **H = 11.0 小时**;ST7 = 11.0 小时;ST11 界限 9.625 小时(第 13 节:上限 8.487 小时、预期 4.592 小时;撰写时的建议值 12.5 小时按撰写时的上限 10.850 小时算出,不再适用) | 修订第 5 项的规则;Owner 批准(2026-12-06;H 不超过 12 小时);" + MSG + " |\n"
  "| 2 | D1 DEV `general_dev.jsonl` 的参考哈希 | **取消**:D1 DEV 沿用 v1b 的 D1 DEV,参考哈希为 v1b 的 `" + V1B_GD + "`(第 4.2 节) | " + RG + ",修订第 4 项;Owner 批准 |")
E("1、2、3、4、8", "第 15 节表后一段", L(390),
  "磁盘(建议 ≥ 250 GB)只是租用建议,不是门槛。其余数值都已给出:DATA_SEED 20261206;两批的规则与清单;检查间隔:阶段 1 为 12 / 3、转入界限 0.50,阶段 2、3 从第 3 步起每 3 步;停止水平 0.80;τ_OS:阶段 1 为 0.05,阶段 2、3 为 0.10;S_max:阶段 1 为 180,阶段 2 为 F-seq 150、F-rep4 300、F-rep1 180、A-seq 150,F-cons 的阶段 3 为 150;复习比例 4 + 4、7 + 1;Z 的 30 步;m_R 0.05;匹配容差 0.05;98.75% 与 95% 区间;阳性对照界限 0.10;T1 下界 0.30;PN / T3 的范围;损伤评测集的规模(D1 DEV 400、D1 TEST 300、D2 DEV 700、D2 TEST 700);试跑上限 0.5 小时与显存判定线 0.80。")
E("1、3、4、5、7", "第 15 节“交 Review Gate 决定或确认的读法与风险”清单", LL(392, 398),
  "**撰写时交 Review Gate 决定或确认的读法与风险:裁决**(" + RG + ";第 17 节):\n\n"
  "1. 第 0 节与第 4.2 节的 E2 DEV 池、D1 DEV 的解码时机:取消;D1 DEV 沿用 v1b 的 D1 DEV,D1 TEST 取第 125–199 行全部使用(修订第 4 项)。\n"
  "2. 第 4.2 节 v1b 的 TEST 文件在第 10 步重新生成并按 SHA-256 核对:接受(修订第 7 项)。\n"
  "3. 第 S 节阶段 2 的超调风险:阶段 2、3 改为从第 3 步起每 3 步检查,τ_OS = 0.10(修订第 1 项)。\n"
  "4. 第 6.2、6.3 节 a_0 的读法:接受(修订第 1 项);第 10.2 节 F-cons:R 只报告,主比较为 Acq2 的差(修订第 3 项)。\n"
  "5. 第 13 节 H:按修订第 5 项的规则为 11.0 小时。")

# ---------------------------------------------------------------------------------------------- 17 (item 8, 7)
row1 = ("| e2 | 2026-12-06 06:58:33 UTC(收到修订、冻结与实现消息的时间;Owner 批准日期 2026-12-06 JST) | 冻结提交(完整 hash 见 `PROTOCOL_FROZEN`) | 文件头;S、0、1、2.4、3、4.2、5.2、6.2、6.3、10.2、10.3、11.2(ST1、ST7、ST10、ST12、ST20)、12(段 T、段 1)、13、15、17;四个 JSON 的同步项 | Review Gate 的修订(唯一一次)第 1–6、8 项:阶段 2、3 的检查间隔与超调容差;步数上限;主比较族;损伤评测集(D1 DEV 沿用 v1b 的 D1 DEV,D1 TEST 为第 125–199 行全部使用);算力与 H = 11.0 小时;方向依据的出处;冻结状态字段。逐项被替换的原句与替换后的条文见 `reports/REVISION_CHANGES.md` | " + MSG + " A 部分(第 1、3、4 项的原因在 Task Order 本身,不是草案的错误) |")
row2 = ("| e2 | 同上 | 同上 | 本节(只记录,不改条文) | 修订第 7 项的裁决:复习句每轮按种子重新打乱:接受;A-seq 不可比较时 A 的阶段 1 checkpoint 不做 TEST:接受;v1b 的 TEST 行在第 10 步重新生成 v1b 的两个 TEST 文件并核对 sha256 后确定:接受;D2 的规模 700:接受;Z 的检查步的措辞与其余登记的 MINOR(`reports/DEFERRED_MINORS.md`):不修。今后的做法:先审查暂存树,再提交 | " + MSG + " A 部分第 7 项 |")
row3 = ("| e2 | 同上 | 同上 | 文件头、本节;四个 JSON 的 version、status、frozen | 冻结:协议状态 PROTOCOL_FROZEN(Owner 批准,发出消息即批准;条件:修订完成,且审查第 2 轮之后没有 BLOCKER);冻结提交下本文件与四个 JSON 的 sha256 写在 `PROTOCOL_FROZEN`;标签 `metrix-e2-frozen` 由 Owner 推送 | " + MSG + " B 部分 |")
E("7、8", "第 17 节(在表末追加三行)", L(411), L(411) + "\n" + row1 + "\n" + row2 + "\n" + row3)

# ---------------------------------------------------------------------------------------------- apply
new_text = text
for items, where, old, new in edits:
    assert old != new, where
    c = new_text.count(old)
    if c != 1:
        sys.exit("old text for %r occurs %d times" % (where, c))
    new_text = new_text.replace(old, new)
PROTO.write_text(new_text, encoding="utf-8")

# ---------------------------------------------------------------------------------------------- JSONs
jchanges = []


def jset(fname, d, path, new):
    cur = d
    for k in path[:-1]:
        cur = cur[k]
    old = cur.get(path[-1], "<absent>")
    cur[path[-1]] = new
    jchanges.append((fname, ".".join(path), old, new))


def jdel(fname, d, path):
    cur = d
    for k in path[:-1]:
        cur = cur[k]
    old = cur.pop(path[-1])
    jchanges.append((fname, ".".join(path), old, "<removed>"))


FROZEN = {
    "approved_by": "Owner",
    "approval_date_jst": "2026-12-06",
    "received_utc": "2026-12-06T06:58:33Z",
    "received_jst": "2026-12-06T15:58:33+09:00",
    "approval_record": "metrix/e2/tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md (issuing the message is the approval of the revision, the freeze and the implementation)",
    "review_gate": "the one revision, part A items 1-8 of the same record (protocol section 17; reports/REVISION_CHANGES.md)",
    "condition": "revision done and no BLOCKER after the review (code-reviewer and data-auditor, at most 2 rounds each; part B of the same record)",
    "freeze_record": "metrix/e2/PROTOCOL_FROZEN (full hash of the freeze commit; sha256 of the protocol and the four JSON files at that commit)",
    "tag": "metrix-e2-frozen, pointing to the freeze commit, pushed by the Owner",
}
docs = {}
for fname in ("ARM_SPACE.json", "DATA_MANIFEST.json", "SPLIT_MANIFEST.json", "DAMAGE_MANIFEST.json"):
    d = json.loads((E2 / fname).read_text(encoding="utf-8"))
    jset(fname, d, ["version"], "e2")
    jset(fname, d, ["status"], "PROTOCOL_FROZEN")
    jset(fname, d, ["frozen"], FROZEN)
    docs[fname] = d

a = docs["ARM_SPACE.json"]
F = "ARM_SPACE.json"
for st, v in (("F-stage1", 180), ("F-seq.stage2", 150), ("F-rep4.stage2", 300), ("F-rep1.stage2", 180),
              ("F-cons.stage3", 150), ("A-stage1", 180), ("A-seq.stage2", 150)):
    jset(F, a, ["stages", st, "S_max"], v)
ac = ["acquisition_check"]
jset(F, a, ac + ["coarse_interval_steps"], {"stage1": 12, "stage2": None, "stage3": None})
jset(F, a, ac + ["fine_threshold"], "1/2 (stage 1 only)")
jset(F, a, ac + ["schedule"], "stage 1: a0 >= 1/2: q in {3, 6, 9, ...} from the start; otherwise q in {12, 24, ...} until the first check with a >= 0.50 (q0), then q0 + 3, q0 + 6, ... until the stop, also if a falls back below 0.50; stages 2 and 3: q in {3, 6, 9, ...} from step 3 until the stop, no coarse check (revision item 1)")
jset(F, a, ac + ["overshoot_tolerance"], {"stage1": "1/20", "stage2": "1/10", "stage3": "1/10"})
jset(F, a, ac + ["rule"], "s* = first check with a >= 0.80: save, full DEV evaluation, stop; NEVER: no such check up to S_max; OVERSHOOT: a(s*) - 0.80 > the stage's overshoot tolerance (stage 1: 0.05, a > 204/240; stages 2 and 3: 0.10, a > 216/240); otherwise REACHED (v1b 6.4 items 1-4, 9 with t = 0.80); a0 >= 4/5: the stage trains 0 steps, s* = 0, end = start checkpoint, REACHED (no training, the overshoot tolerance does not apply), no new save or full evaluation (protocol 6.3 item 5)")
jset(F, a, ac + ["a0"], "the target batch's check value at the start parameters, from existing records (no new scoring): stage 1 N's Acq1 in its segment-1 full DEV evaluation; stage 2 the Acq2 of the seed's stage-1 end-point check; stage 3 the Acq1 of the seed's F-seq end-point check (protocol 6.2); used for the stage-1 schedule (a0 >= 0.50) and, in every stage, for protocol 6.3 item 5 (a0 >= 0.80); accepted by the Review Gate 2026-12-06")
pf = ["metrics", "primary_family"]
jset(F, a, pf + ["comparisons"], [
    {"name": "F-rep4 - F-seq", "metric": "R (end-point Acq1)", "unit": "the 120 batch-1 facts"},
    {"name": "F-rep1 - F-seq", "metric": "R (end-point Acq1)", "unit": "the 120 batch-1 facts"},
    {"name": "A-seq - F-seq", "metric": "R (end-point Acq1)", "unit": "the 120 batch-1 facts"},
    {"name": "F-cons - F-seq", "metric": "Acq2 (end-point Acq2)", "unit": "the 120 batch-2 facts"}])
jset(F, a, pf + ["metric"], "a: R for F-rep4, F-rep1, A-seq; b: Acq2 for F-cons (revision item 3)")
jset(F, a, pf + ["unit"], "the 120 facts of the comparison's batch (batch 1 for R, batch 2 for Acq2), stratified (natural 60, random 60), paired, seed-average first, 10,000 replicates")
jset(F, a, pf + ["words"], {
    "direction": "larger is better (R for a, Acq2 for b)",
    "superior": "lo > 0 and all three per-seed deltas > 0",
    "non-inferior": "not superior, lo > -m_R and all three per-seed deltas > -m_R",
    "inferior": "hi < -m_R and all three per-seed deltas < -m_R",
    "inconclusive": "otherwise"})
jset(F, a, pf + ["status_words"], {
    "NOT_REACHED": "either arm not comparable (F-cons: also its stage 3 NEVER or OVERSHOOT): only the existing DEV values are reported (NOT_RUN seeds have none); TEST values NOT_PRODUCED (not comparable arms are not in the TEST list); no word",
    "MATCH_FAILED": "matching failed (metrics.matching; comparisons a only): TEST values computed and reported; no word"})
jdel(F, a, pf + ["F-cons_reading"])
jset(F, a, pf + ["F-cons_R"], {
    "report": "R(F-cons) and R(F-cons) - R(F-seq): seed-average and per-seed point estimates, 95% interval (batch-1 facts); report only, no word, not in the final status",
    "fixed_sentence": "F-cons 的终点由「Acq1 ≥ 0.80 即停」的规则决定，它的 R 高于 F-seq 不作为机制有效的证据；F-cons 的信息在 Acq2 的保持与代价。"})
jset(F, a, ["metrics", "matching", "F-cons"], "no matching; Acq2_TEST(F-cons) - Acq2_TEST(F-seq) is comparison b of the primary family")
sc = ["stop_codes"]
jset(F, a, sc + ["ST1"], "a DEV leakage part over its limit at step 1 -> IMPLEMENTATION_FAIL; no training (the D1 DEV is the v1b D1 DEV, checked by its reference hash, ST12)")
jset(F, a, sc + ["ST7"], "cumulative GPU time > H = 11.0 h")
jset(F, a, sc + ["ST11"], "preflight estimate > 0.875 x H = 9.625 h")
jset(F, a, sc + ["ST12"], "hash comparisons of protocol 11.2; general_dev.jsonl against the v1b reference e8350160464963e684e0c58826d53250dec4de366a716d3111aa8ec5089ce281")
jset(F, a, sc + ["ST20"], "segment T not passed (v1b ST20), also: E1 unequal")
jset(F, a, ["segments", "T"], "GPU trial, seed 909, not part of the formal run, not counted in H, limit 0.5 h, memory line 0.80 x total; F stage 1 12 steps (checks 6, 12; forced save + full DEV evaluation); E1 rerun; F-seq, F-rep4, F-rep1 stage 2 and Z 12 steps each from the reloaded stage-1 checkpoint; F-seq trial end forced save + full DEV evaluation; F-cons stage 3 12 steps; A stage 1 (forced save + full DEV evaluation) and A stage 2 12 steps each; RAG DEV evaluation; TEST code path on the reloaded F-seq trial end with DEV files")
cp = ["compute"]
jset(F, a, cp + ["upper_counts"], {"G": 1, "load": 14, "reload": 39, "save": 21, "F": 2970, "A": 990, "chk": 1299, "ev": 22, "rag_dev": 1, "test": 22, "rag_test": 1})
jset(F, a, cp + ["upper_hours"], {"1": 0.321, "2": 1.012, "3": 0.825, "4": 1.514, "5": 0.963, "6": 0.825, "7": 1.823, "8": 0.0, "TEST": 1.204, "total": 8.487})
jset(F, a, cp + ["expected_hours"], {"1": 0.321, "2": 0.424, "3": 0.383, "4": 0.714, "5": 0.425, "6": 0.494, "7": 0.628, "8": 0.0, "TEST": 1.204, "total": 4.592})
jset(F, a, cp + ["expected_basis"], "SB1 steps (protocol S, 13) with the revised check rule: F stage 1 78 steps 17 checks; F-seq 54/18; F-rep4 126/42; A stage 1 60/11; A-seq 42/14; F-rep1 assumed 63 steps, 21 checks; F-cons assumed 78 steps, 26 checks")
jset(F, a, cp + ["script"], "metrix/e2/audit/e2_compute_estimate_rev.py (the authoring estimate metrix/e2/audit/e2_compute_estimate.py is kept as the record of the draft)")
jset(F, a, cp + ["stdout"], "metrix/e2/audit/e2_compute_estimate_rev_stdout.txt")
jset(F, a, cp + ["upper_rule"], "every training run trains to S_max with a check every 3 steps from step 3 (stages 2 and 3 by protocol 6.2; stage 1 in the worst case a0 >= 0.50): S_max / 3 checks (180 -> 60, 150 -> 50, 300 -> 100); Z 30 steps, 3 checks")
jset(F, a, cp + ["H_rule"], "smallest multiple of 0.5 h with upper <= 0.875 x H, also with t_chk = 1.15 x 15.93 s (revision item 5): 8.487 / 0.875 = 9.699 -> 10.0; with t_chk 18.32 s upper 9.348 h / 0.875 = 10.683 -> 11.0; H = 11.0 h (Owner limit 12 h)")
jdel(F, a, cp + ["ST11_margin_hours_at_H_12_5"])
jset(F, a, cp + ["ST11_margin_hours_at_H_11_0"], {"measured_t_chk": 1.138, "t_chk_x_1_15": 0.276})
jset(F, a, cp + ["t_chk_reaching_the_ST11_bound_seconds"], 19.088)
jset(F, a, ["gpu", "H_hours"], 11.0)
jdel(F, a, ["gpu", "H_suggestion_hours"])
jset(F, a, ["gpu", "ST11_bound"], "0.875 x H = 9.625 h")
jset(F, a, ["gpu", "H_approval"], "Owner, 2026-12-06 (H by the rule of revision item 5, not above 12 h), metrix/e2/tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md")
jset(F, a, ["pending"], {})

d = docs["DATA_MANIFEST.json"]
F = "DATA_MANIFEST.json"
gd = ["files", "general_dev.jsonl"]
jset(F, d, gd + ["content"], "D1 DEV windows = the v1b D1 DEV (DAMAGE_MANIFEST.json d1.dev; 100 per domain, 400)")
jset(F, d, gd + ["reference_canonical_sha256"], V1B_GD)
jdel(F, d, gd + ["pending"])
jset(F, d, gd + ["canonical_check"], "the canonical_sha256 of the generated file must equal reference_canonical_sha256 (ST12); the value is the v1b reference (metrix/e1-v1b/DAMAGE_MANIFEST.json d1.dev.authoring.canonical_sha256 at the v1b freeze commit); reproduced at the revision (metrix/e2/audit/e2_rev_d1dev_check_stdout.txt)")

s = docs["SPLIT_MANIFEST.json"]
F = "SPLIT_MANIFEST.json"
jset(F, s, ["leakage_checks", "L6_anchor_ngram", "authoring_dev"], {"D2": 0, "D1": 0, "D1_source": "revision check metrix/e2/audit/e2_rev_d1dev_check_stdout.txt (the v1b D1 DEV); recomputed at protocol 12 step 1"})
jset(F, s, ["leakage_checks", "L8_fictional_strings_in_damage_sets", "authoring_dev"], {"D2": 0, "D1": 0, "D1_source": "revision check metrix/e2/audit/e2_rev_d1dev_check_stdout.txt (the 640 E2 strings on the v1b D1 DEV); recomputed at protocol 12 step 1"})

m = docs["DAMAGE_MANIFEST.json"]
F = "DAMAGE_MANIFEST.json"
jset(F, m, ["excluded_units", "v1_and_v1b_dev"], "D1 DEV = all 100 dev rows per domain: reused as the E2 D1 DEV (not excluded, not redrawn; DEV may be reused, TEST may not; revision item 4); D2 DEV = the 800 validation rows of metrix/e1-v1b d2_dev.jsonl (canonical sha256 f40c146a3da500f13797dcfedfb2932e8a5dc88a6b43cbd423bf8fb549a688be): excluded from the E2 D2 DEV")
jset(F, m, ["d1", "free_rows_per_domain"], {"dev": "0 (the E2 D1 DEV reuses the v1b D1 DEV)", "test": "75 (positions 125-199); disjointness from the v1b TEST rows checked at step 10 (ST10)"})
jset(F, m, ["d1", "dev"], {
    "rule": "the v1b D1 DEV, unchanged (the same rows, windows and reference hash; not redrawn; revision item 4): per domain all 100 rows with split == 'dev' in file order; window as v1; exclude units triggering L8 with the V1 strings, then L6 (v1 7.2); generated at protocol 12 step 1, its canonical sha256 must equal the reference (ST12); then the E2 L6 and L8 (the 640 E2 strings) DEV parts (ST1)",
    "per_domain": 100,
    "windows": 400,
    "reference_canonical_sha256": V1B_GD,
    "reference_source": "metrix/e1-v1b/DAMAGE_MANIFEST.json d1.dev.authoring.canonical_sha256 at the v1b freeze commit cad9de8e594c400083cabffcd99830c94b81f486",
    "revision_check": {"script": "metrix/e2/audit/e2_rev_d1dev_check.py", "stdout": "metrix/e2/audit/e2_rev_d1dev_check_stdout.txt", "reproduced": True, "excluded": 0, "L8_E2_strings": 0, "L6": 0}})
jset(F, m, ["d1", "test"], {
    "pool_positions": [125, 199],
    "per_domain": 75,
    "windows": 300,
    "rule": "at step 10: regenerate the v1b general_test.jsonl (v1 7.2 rules, V1 strings, anchor, V1 DEV windows) and check its sha256 (ST10); check that no E2 D1 TEST position (125-199) is a v1b TEST row (ST10); then per domain all test-split rows at positions 125-199 in file order, window as v1, all used (no exclusion, no draw; revision item 4); the E2 L6 and L8 TEST parts (protocol 3; over the limit -> ST10); a domain with a number of windows other than 75 -> ST10"})
jset(F, m, ["d1", "scale_reason"], "D1 DEV reuses the v1b 400 windows (100 per domain); only 75 never-used test rows per domain remain, all used for D1 TEST (v1b had 100 per domain)")

for fname, dd in docs.items():
    (E2 / fname).write_text(json.dumps(dd, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

# ---------------------------------------------------------------------------------------------- changes record
out = ["# METRIX-E2 协议的修订(唯一一次):被替换的原句与替换后的条文",
       "",
       "出处:" + MSG.replace("`", "`metrix/e2/", 1) + " A 部分(Review Gate 2026-12-06 的审查;Owner 批准)。本文件由修订脚本在改写的同时生成:原句取自草案文件(提交 `7410a93c4648320e6ee56965d5857385d9b78cf2` 下的 `metrix/e2/METRIX_E2_PROTOCOL.md`),每一处原句在草案中恰好出现一次;没有列出的条文没有改动。修订第 7 项只记录在第 17 节,不改条文。",
       "",
       "## 1. 协议 `METRIX_E2_PROTOCOL.md`(%d 处)" % len(edits), ""]
for i, (items, where, old, new) in enumerate(edits, 1):
    out.append("### 1.%d %s(修订第 %s 项)" % (i, where, items))
    out.append("")
    out.append("被替换的原句:")
    out.append("")
    out.append("```text")
    out.append(old.rstrip("\n") if old.strip() else "(空)")
    out.append("```")
    out.append("")
    out.append("替换后的条文:")
    out.append("")
    out.append("```text")
    out.append(new if new else "(删去,无替换)")
    out.append("```")
    out.append("")
out.append("## 2. 四个 JSON(%d 处;路径为 JSON 键路径)" % len(jchanges))
out.append("")
for i, (fname, path, old, new) in enumerate(jchanges, 1):
    out.append("### 2.%d `%s`: `%s`" % (i, fname, path))
    out.append("")
    out.append("原值:`%s`" % json.dumps(old, ensure_ascii=False))
    out.append("")
    out.append("新值:`%s`" % json.dumps(new, ensure_ascii=False))
    out.append("")
(E2 / "reports" / "REVISION_CHANGES.md").write_text("\n".join(out), encoding="utf-8")
print("protocol edits:", len(edits), "json changes:", len(jchanges))
