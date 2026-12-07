#!/usr/bin/env python3
"""METRIX-E2B: write the E2B protocol and the four JSON files from the five METRIX-E2 frozen files (freeze commit
5d9cd85, read with git cat-file), with only the changes of part A of the original message
(metrix/e2b/tasks/E2B_THREE_IN_ONE_OWNER_MESSAGE.md) as modified by part A of the stop-point-1 ruling
(metrix/e2b/tasks/E2B_STOP1_RULING_OWNER_MESSAGE.md); write metrix/e2b/reports/E2B_CHANGES.md (every replaced original
text with its new text; the renaming line by line; the JSON fields; the list of metrix/CLAUDE.md section 12 item 4).

Order: (1) the content edits are located in the original E2 text (each old text must occur exactly once; no two
overlap); (2) the renaming (experiment name E2 -> E2B, paths metrix/e2/ -> metrix/e2b/, the tag; data identifiers and
the pointers to METRIX-E2's own evidence kept, ruling item 5 g) is applied to the text outside the edits only;
(3) the new texts of the edits are inserted as written. The JSON files are changed field by field.
Usage: python -I -B metrix/e2b/audit/e2b_protocol_apply.py   (refuses to overwrite existing E2B files unless --force)
"""
import json
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
SRC = "5d9cd85cc5c48da42571060f4b583b65f3584b1f"
OUT = REPO / "metrix/e2b"
CHANGES = OUT / "reports/E2B_CHANGES.md"
NUMBERS = "`audit/e2b_ruling_numbers.py` 及其输出 `audit/e2b_ruling_numbers_stdout.txt`"
OM = "原消息"
RM = "裁决消息"
FILES = {"METRIX_E2_PROTOCOL.md": "METRIX_E2B_PROTOCOL.md", "DATA_MANIFEST.json": "DATA_MANIFEST.json",
         "SPLIT_MANIFEST.json": "SPLIT_MANIFEST.json", "DAMAGE_MANIFEST.json": "DAMAGE_MANIFEST.json",
         "ARM_SPACE.json": "ARM_SPACE.json"}


def blob(name):
    return subprocess.run(["git", "-C", str(REPO), "cat-file", "blob", "%s:metrix/e2/%s" % (SRC, name)],
                          capture_output=True, check=True).stdout.decode("utf-8")


ORIG = blob("METRIX_E2_PROTOCOL.md")
LINES = ORIG.split("\n")


def L(n):
    return LINES[n - 1]


def LL(a, b):
    return "\n".join(LINES[a - 1:b])


EDITS = []          # (items, where, old, new)


def E(items, where, old, new):
    EDITS.append((items, where, old, new))


# =============================================================================================== header
E("原 10", "文件头 Task ID", L(5),
  "| Task ID | METRIX-E2B「协议、冻结、实现」三合一任务(`tasks/E2B_THREE_IN_ONE_OWNER_MESSAGE.md`,下称「原消息」;"
  "Owner 2026-12-07 批准;收到时间 2026-12-07 20:09:11 JST(11:09:11 UTC))与停点 1 的裁决与续行任务"
  "(`tasks/E2B_STOP1_RULING_OWNER_MESSAGE.md`,下称「裁决消息」;Owner 2026-12-07 批准;收到时间 2026-12-07 21:03:57 JST"
  "(12:03:57 UTC))。本文件由 METRIX-E2 的冻结协议(`metrix/e2/METRIX_E2_PROTOCOL.md` 在冻结提交 "
  "`5d9cd85cc5c48da42571060f4b583b65f3584b1f` 下的字节,SHA-256 "
  "`81d984ce40fefaf7d5e429c93030108c0df419c05bc1f540f525abc108e0726c`)复制,只作原消息 A 部分(经裁决消息 A 部分修改)"
  "的改动;逐处被替换的原句与新条文见 `reports/E2B_CHANGES.md` |")
E("原 10", "文件头 状态", L(6),
  "| 状态 | **PROTOCOL_FROZEN**(Owner 批准,2026-12-07 JST(发出消息即批准):原消息批准 E2B 的协议内容、冻结与实现"
  "(收到 2026-12-07 20:09:11 JST(11:09:11 UTC));裁决消息批准停点 1 的裁决、冻结与实现(收到 2026-12-07 21:03:57 JST"
  "(12:03:57 UTC))。条件(原消息 B 部分第 1、2 项):协议与四个 JSON 的暂存树经 code-reviewer 与 data-auditor 各最多 2 轮"
  "审查之后没有 BLOCKER;第 2 轮之后的 BLOCKER 若只是协议与 JSON 之间的同步遗漏、清单缺项、文字与数字不一致(不改变任何规则"
  "与数值),修正后由提出它的一方确认 1 轮。冻结提交的完整 hash 与该提交下本文件、四个 JSON 的 sha256 写在同目录的 "
  "`PROTOCOL_FROZEN` 文件;标签 `metrix-e2b-frozen` 指向冻结提交,由 Owner 推送) |")
E("原 4", "文件头 本文件不包含", L(9),
  "| 本文件不包含 | 任何训练、评测结果或结论;任何 TEST 数据。SB1、SB2(SANDBOX,不是证据)与 METRIX-E2 正式运行的记录只用于"
  "定数字(`metrix/CLAUDE.md` 第 12 节第 1 条),用在哪里见第 S 节 |")
E("原 10;裁决 5 g", "文件头 记号", L(10),
  "| 记号 | 节号为本文件自己的编号。“v1b 第 x 节”“v1 第 x 节”指上述冻结提交下的文件。“V1 数据”= v1 定义、v1b 原样沿用的 "
  "320 条 fact 与其文件(fact_id 前缀 `E1V1-`);“E2 数据”= 本协议第 2 节生成的数据(与 METRIX-E2 的数据相同,参考哈希相同;"
  "数据标识——fact_id 前缀 `E2-`、随机流的 purpose `e2:…`、“640 个 E2 字符串”“E2 facts”等——不改名,裁决消息 A 部分第 5 项 g)。"
  "“批 1”“批 2”见第 2.3 节。a 为当前目标批的检查值(第 6 节;粗检与逐步检查都给出 a)。“Task Order”指 METRIX-E2 协议撰写 "
  "Task Order V1.0(`metrix/e2/tasks/E2_PROTOCOL_TASK_ORDER_V1.md`);“修订第 x 项”指 METRIX-E2 的修订"
  "(`metrix/e2/tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md` A 部分);“原消息”“裁决消息”见上面 Task ID 一行 |")
E("原 7、10;裁决 4", "文件头 待决字段", L(11),
  "| 待决字段 | 无。H = 12.0 小时(ST7 = 12.0 小时;ST11 界限 = 0.875 × 12.0 = 10.5 小时;按原消息 A 部分第 7 项的规则、上限按 "
  "U1 读(裁决消息 A 部分第 4 项)算出,不超过 Owner 批准的 12 小时;第 13 节)。METRIX-E2 撰写时的两项待决(H、D1 DEV 的参考"
  "哈希)已在 METRIX-E2 定下;D1 DEV 的规则与参考哈希沿用,H 由本协议重定(第 15 节) |")
E("裁决 5 g", "路径约定", L(13),
  "**路径约定**:本文件条文中的 `results/…`、`approvals/…`、`audit/…`、`reviews/…`、`gpu_trial/…`、`reports/…`、`tasks/…` "
  "均相对于 `metrix/e2b/`。指向 METRIX-E2 撰写、修订、审查与运行时已存在的文件(撰写时的自查、修订记录、审查记录、METRIX-E2 "
  "的指令与运行记录)的路径写全,以 `metrix/e2/` 开头(裁决消息 A 部分第 5 项 g)。沿用的 v1b 条文中的相对路径:指本次执行时"
  "产生的记录的,相对于 `metrix/e2b/`;指 v1b 或 v1 冻结提交中已存在的文件的,相对于 `metrix/e1-v1b/` 或 `metrix/e1-v1/`"
  "(按 v1b 的路径约定)。")

# =============================================================================================== section S
S_NEW = """## S. 实测依据(原消息 A 部分第 4 项;裁决消息 A 部分第 2、3 项;`metrix/CLAUDE.md` 第 12 节第 1 条)

本协议的检查间隔、转逐步的门槛、步数上限与检查耗时取自下表的记录。SB1、SB2 是 SANDBOX(`metrix/CLAUDE.md` 第 11 节 b 款),**不是证据**,不进任何门槛、比较或结论,只作为定数字的实测依据;METRIX-E2 正式运行的记录保留,其状态(`NOT_REACHED`,ST23)不变。全部数字由 """ + NUMBERS + """ 从这些记录算出(依据:实测记录;脚本只做算术);停点 1 时的分析(`audit/e2b_records_analysis.py`、`audit/e2b_compute_estimate.py`、`audit/e2b_position_inventory.py` 及其输出;`reports/STOP_POINT_1_REPORT.md`)保留为记录,其中原消息的 T 与步数上限已被裁决消息取代。

| 记录 | 内容 | 文件 |
|---|---|---|
| SB2 | E2 数据(与本协议相同);种子 707(各阶段各一个运行)、808 与 909(F 阶段 1);A100 80GB PCIe;从第 6 步起每 6 步粗检(480 问,两批交错成批),目标批 a ≥ 0.70 之后每步只对目标批的 240 问打分,第一次 a ≥ 0.80 之后再训练 12 步;没有 Z、RAG | `metrix/sandbox/sb2/results/sb2_result.json`、`sb2_summary.md` |
| METRIX-E2 正式运行 | E2 数据;F 阶段 1 种子 101(REACHED,第 66 步 0.8208)与 202(第 66 步 0.7833、第 69 步 0.8708,OVERSHOOT → ST23);Z 种子 101;每 12 步检查,a ≥ 0.50 之后每 3 步;预检 | `metrix/e2/results/runs/F-stage1-101.json`、`F-stage1-202.json`、`Z-101.json`;`metrix/e2/results/preflight_record.json`、`n_dev_record.json` |
| SB1 | v1b 的数据与 v1b 的批(另一份数据),种子 707;a < 0.50 时每 12 步、之后每 6 步检查;到达后另训练 60 步;复习只做了 4 + 4 | `metrix/sandbox/sb1/results/sb1_result.json` |

| 数 | 实测值(出处) | 用在 |
|---|---|---|
| 相邻两次粗检(6 步)之间 a 的上升 | SB2 阶段 1 最大 0.1875 = 45/240(F-stage1-707 第 30 → 36 步,0.4083 → 0.5958);阶段 2 最大 0.3125 = 75/240(A-seq-707 第 24 → 30 步,0.1708 → 0.4833);阶段 3 只有一个运行(F-cons-707,a_0 = 0.6375 ≥ T) | 转逐步的门槛 T(第 6.2 节;裁决消息 A 部分第 2 项):阶段 1 T = 0.40,0.40 + 0.1875 = 0.5875 < 0.80;阶段 2、3 T = 0.20,0.20 + 0.3125 = 0.5125 < 0.80 |
| 两次检查(12 步)之间 a 的上升(另一份数据) | SB1 阶段 1 最大 0.1708 = 41/240(A-seq 第 48 → 60 步,0.6708 → 0.8417;F 最大 0.1250,第 24 → 36 步;SB1 的 F-replay 阶段 1 与 F-seq 阶段 1 是同一次训练,只计一次);阶段 2 最大 0.5125 = 123/240(A-seq 第 24 → 36 步,0.2208 → 0.7333) | T 的余量:0.40 + 0.1708 = 0.5708 < 0.80(裁决消息 A 部分第 2 项:≥ 0.80 则停下报告;不成立);0.20 + 0.5125 = 0.7125 < 0.80,即使 SB1 的那次 12 步上升全部落在 6 步之内 |
| 逐步检查下相邻两步的上升 Δ1 | SB2 逐步区 143 个:最大 13/240 = 0.0542,第 95 百分位 0.0292;3 步的上升 Δ3 最大 19/240 = 0.0792(125 个) | 不设超调上限(第 6.3 节):逐步检查时 s\\* 是第一个 a ≥ 0.80 的步,没有更早可停的步 |
| 逐步检查下第一次 a ≥ 0.80 的值 | SB2 7 个运行:0.8000–0.8208 | 同上 |
| 各阶段第一次检查到 a ≥ 0.80 的步数(同一份数据:SB2 与 METRIX-E2 正式运行) | 阶段 1(F 与 A,6 个运行)最大 75(SB2 F-stage1-707;其余 SB2 F 67、65,A 52,E2 正式 66、69);F-seq 48;A-seq 48;F-rep1 55;F-rep4 69;F-cons 12(各 1 个运行,SB2)。SB2 的 F-seq-707 与 A-seq-707 在第 48 步的粗检越过 0.80,真正的第一步 ≤ 48;E2 正式运行在 a ≥ 0.50 之后每 3 步检查,真正的第一步可能更早 | 步数上限 S_max(第 5.2 节;裁决消息 A 部分第 3 项)≥ 其 2 倍:阶段 1 160 ≥ 150;F-seq 120 ≥ 96;A-seq 120 ≥ 96;F-rep1 150 ≥ 110;F-rep4 200 ≥ 138;F-cons 的阶段 3 60 ≥ 24 |
| 同上(另一份数据,只作参考) | SB1:阶段 1 78(F)、60(A);F-seq 54;A-seq 42;F-replay(每批 4 + 4,对应 F-rep4)126 | 只作参考;F-rep4 的上限 200 是 SB1 该值的 1.59 倍(200 / 126 = 1.587) |
| 检查耗时(秒) | SB2:粗检(480 问,两批交错成批)76 次,平均 15.67、最大 16.43;目标批单独打分(240 问)152 次,平均 8.08、最大 15.08;另一批单独打分(240 问)3 次,平均 7.86、最大 7.93 | 第 13 节:t_coarse = 16.43(最大值),t_fine = 8.08(平均值;另一批的一次打分也按 t_fine 计) |
| 其余耗时常数 | METRIX-E2 正式预检(`metrix/e2/results/preflight_record.json: preflight.measured_seconds`) | 第 13 节 |
| 显存 | SB2 `max_memory_reserved` 最大 47,861,202,944 字节(粗检与 A 的训练步;目标批单独打分 47,123,005,440;另一批单独打分 32,071,745,536;`sb2_result.json: memory_peaks`;设备总显存 85,094,825,984 字节,0.56);SB1 A-seq 57,023,660,032 字节 | 第 13 节硬件一条(只作参照;判定线见段 T 与预检) |
| 阶段 1 起点的 a_0 | N 的 Acq1 = 11/48 = 0.2292(METRIX-E2 正式运行段 1,`metrix/e2/results/n_dev_record.json`) | 第 11.4 节(第一次粗检需上升 0.5708 才到 0.80) |
| 遗忘的量级 | F-seq 阶段 2 第一次检查到 a ≥ 0.80 时 Acq1 的下降:SB1 0.2167(第 54 步;v1b 数据)、SB2 0.1750(第 48 步的粗检);A-seq:SB1 0.2458、SB2 0.4125 | 阳性对照的界限 0.10(第 11.2 节 ST25,沿用 METRIX-E2);第 11.4 节 |
| 阶段 1 之后的批 2 | SB1:阶段 1 终点的 Acq2 F 0.025、A 0.0167,N 0.2125(METRIX-E2 第 S 节) | 第 10.6 节“干扰”一项与第 2.3 节的说明(读法沿用 METRIX-E2) |

SB2 与本协议的不同(SB2 的值因此是依据而不是预演):SB2 的粗检把两批交错成批(本协议两批各自成组,第 6.1 节);SB2 在 a ≥ 0.70 之后才逐步检查(本协议在 T 之后,更早);各阶段除 F 阶段 1 外只有一个种子(707);第一次 a ≥ 0.80 之后另训练 12 步;没有 Z 与 RAG。"""
E("原 4;裁决 2、3", "第 S 节(整节替换)", LL(15, 32), S_NEW)

# =============================================================================================== section 0
E("原 10", "第 0 节 起点", L(39),
  "| 起点 | `leotree2020/OpenMythos` 分支 `metrix-e2` 的提交 `45a0c52976aaa5ebb85e4253b555c6af866fc104`(SB2 的结果提交;收到原消息"
  "时的最新提交)。条文的来源为 METRIX-E2 的冻结提交 `5d9cd85cc5c48da42571060f4b583b65f3584b1f`(文件头) |")
E("原 10", "第 0 节 改动范围", L(42),
  "| 改动范围 | 只在 `metrix/e2b/` 下新建文件(原消息开头一段)。`metrix/e2/`、`metrix/e1-pilot/`、`metrix/e1-v1/`、`metrix/e1-v1b/`、"
  "`metrix/sandbox/`、`metrix/CLAUDE.md` 与两个 agent 定义不改。检查:`git diff --name-only "
  "45a0c52976aaa5ebb85e4253b555c6af866fc104 HEAD -- . ':(exclude)metrix/e2b'` 的输出为空 |")
E("原 9、10", "第 0 节 种子", "- **种子**:`DATA_SEED = 20261206`(新;Task Order 三.2);",
  "- **种子**(与 METRIX-E2 相同;原消息 A 部分第 9 项):`DATA_SEED = 20261206`(METRIX-E2 新设;Task Order 三.2);")

# =============================================================================================== section 1
E("裁决 5 g", "第 1 节 方向依据(只改路径;引文与其中的“E2”不改)", L(54),
  L(54).replace("`tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md`", "`metrix/e2/tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md`"))
E("原 1、2、9", "第 1 节 Non-claims“另:结论只对”一条中的检查与停止规则",
  "第 6 节的检查与停止规则(阶段内 warmup 后常数学习率;阶段 1 在 a < 0.50 时每 12 步、之后每 3 步检查,阶段 2、3 从第 3 步起每 3 步检查;第一次 a ≥ 0.80 即停;第 5.2 节的 S_max)",
  "第 6 节的检查与停止规则(阶段内 warmup 后常数学习率;从第 6 步起每 6 步粗检,目标批的 a ≥ T(阶段 1 为 0.40,阶段 2、3 为 "
  "0.20)之后每步逐步检查;逐步区内第一次 a ≥ 0.80 即停;粗检中出现 a ≥ 0.80 为 COARSE_JUMP;第 5.2 节的 S_max)")
DISCLOSE = ("**披露**(原消息 A 部分第 9 项):检查与停止规则(第 6 节)是在看过 METRIX-E2 正式运行中种子 101、202 的 DEV 曲线"
            "(`metrix/e2/results/runs/`)与 SB2 的 DEV 曲线(`metrix/sandbox/sb2/results/`)之后修改的;TEST 从未生成;数据、种子"
            "(101、202、303)、五种做法、参照、主比较族、匹配、统计方法与 METRIX-E2 冻结时相同。E2B 的数据文件与 METRIX-E2 的参考"
            "哈希相同,TEST 在 E2B 中第一次也是唯一一次生成。")
E("原 9", "第 1 节 Non-claims 末尾加一条(披露)", L(64), L(64) + "\n- " + DISCLOSE)

# =============================================================================================== section 2
E("裁决 5 g", "第 2.1 节“复现”的出处(METRIX-E2 撰写时的自查)", L(81),
  "**复现**(METRIX-E2 撰写时,`metrix/e2/audit/e2_selfcheck.py` 及其输出 `metrix/e2/audit/e2_selfcheck_stdout.txt`;两次生成逐字节一致):")

# =============================================================================================== section 5.2
E("原 3;裁决 3", "第 5.2 节表 F 阶段 1 的 S_max", L(162), L(162).replace("S_max = 180", "S_max = 160"))
E("原 3;裁决 3", "第 5.2 节表 F-seq 的 S_max", L(163), L(163).replace("S_max = 150", "S_max = 120"))
E("原 3;裁决 3", "第 5.2 节表 F-rep4 的 S_max", L(164), L(164).replace("S_max = 300", "S_max = 200"))
E("原 3;裁决 3", "第 5.2 节表 F-rep1 的 S_max", L(165), L(165).replace("S_max = 180", "S_max = 150"))
E("原 3;裁决 3", "第 5.2 节表 F-cons 阶段 3 的 S_max", L(166), L(166).replace("S_max = 150", "S_max = 60"))
E("原 3;裁决 3", "第 5.2 节表 A-seq 的 S_max", L(167),
  L(167).replace("S_max = 180", "S_max = 160").replace("S_max = 150", "S_max = 120"))
E("原 3;裁决 3、5 a", "第 5.2 节表后一段中 S_max 与检查步的关系",
  "阶段 1 的 S_max(180)是 12 与 3 的倍数,阶段 2、3 的 S_max(150、300、180)是 3 的倍数;训练到 S_max 时该步总是检查步(第 6.2 节)。",
  "S_max 的依据见第 S 节(原消息 A 部分第 3 项,经裁决消息 A 部分第 3 项替换)。训练到 S_max 为止,不在 S_max 处另加检查"
  "(裁决消息 A 部分第 5 项 a):逐步区内 S_max 总是检查步;粗检区内 S_max 不一定是检查步(160、200 不是 6 的倍数,粗检区内"
  "最后一次粗检在第 156、198 步;粗检区内到 S_max 仍没有转逐步,说明 a 一直 < T < 0.80)。")

# =============================================================================================== section 6
E("原 1;裁决 1", "第 6.1 节(检查的内容;P1)", L(191),
  "`Acq1(m) = Acc(m, DEV-QA, 批 1 的 120 条 fact)`(240 问 × 4 候选),`Acq2(m)` 同样对批 2;打分方式与 `Acc` 的定义沿用 v1b "
  "第 5 节(v1 第 5 节;并列判为错;Score 为答对问句数 / 问句数,Acc 为 Score 之和 / fact 数)。**检查的三种打分**(原消息 A 部分"
  "第 1 项;裁决消息 A 部分第 1 项,即停点 1 报告的提议 P1):\n\n"
  "- **粗检**:对 480 个 learned DEV 问句打分一次,两批各自作为一组(批 1 的 240 问一组、批 2 的 240 问一组),得到 Acq1 与 Acq2。\n"
  "- **逐步检查**:只对目标批(第 6.2 节)的 240 问作为一组打分,得到 a。\n"
  "- **另一批的打分**:逐步区内 s\\*(第 6.3 节)的逐步检查之后,在同一参数上对另一批的 240 问作为一组打分一次;不参与任何"
  "判定。s\\* 的逐步检查与这次打分合成该阶段的**终点检查**(Acq1、Acq2 与 240 条 learned fact 的 Score);COARSE_JUMP 的那次"
  "粗检本身就是终点检查(第 6.3 节第 3 条)。\n"
  "- **组**:一组只含一批的问句,按 `dev_qa.jsonl` 的顺序;一组的打分只由该组的问句与参数决定。因此同一参数下,粗检中某批"
  "的那一组、该批的逐步检查、终点检查中该批的打分是同一计算,分数逐元素相等(原消息 C 部分第 4 项 (3),经裁决消息 A 部分"
  "第 1 项修改)。\n\n"
  "三种打分的执行方式(`model.eval()`、`no_grad`、FP32、不改变参数、梯度、优化器状态与任何随机流)沿用 v1b 第 6.3 节。检查的"
  "值是 1/240 的整数倍的精确有理数(`fractions.Fraction`,v1b 第 6.4 节第 9 条)。")
E("原 1;裁决 2", "第 6.2 节(标题与检查步;替换)", LL(193, 198),
  "### 6.2 检查间隔与转逐步(原消息 A 部分第 1 项;T 按裁决消息 A 部分第 2 项)\n\n"
  "每个阶段的**目标批**:阶段 1、3 为批 1(a = Acq1),阶段 2 为批 2(a = Acq2)。三个阶段用同一结构;q 为阶段内步号:\n\n"
  "- **粗检区**:从第 6 步起每 6 步一次粗检(q ∈ {6, 12, 18, …};第 6.1 节)。\n"
  "- **转逐步**:某次粗检中目标批的 a ≥ T(且 a < 0.80;粗检中 a ≥ 0.80 按第 6.3 节第 3 条)之后,从下一步起每 1 步一次逐步检查,"
  "直到停止;转入之后不再转回,不论 a 是否回落,也不再粗检。**T:阶段 1 为 2/5 = 0.40(a ≥ 96/240);阶段 2、3 为 1/5 = 0.20"
  "(a ≥ 48/240)**;按精确有理数判定(裁决消息 A 部分第 5 项 h)。依据见第 S 节。\n"
  "- **阶段起点**:a_0 ≥ 0.80 → 该阶段训练 0 步(第 6.3 节第 5 条,照旧);T ≤ a_0 < 0.80 → 从第 1 步起逐步检查,不做粗检;"
  "a_0 < T → 从粗检区开始。\n"
  "- **步数上限**:训练到 S_max(第 5.2 节)为止;不在 S_max 处另加检查(裁决消息 A 部分第 5 项 a)。")
E("原 1;裁决 1", "第 6.2 节“阶段开始时的 a”(a_0 的来源不变;用途改为转逐步)", L(200),
  "**阶段开始时的 a**(METRIX-E2 第 6.2 节的读法;来源不变):a_0 = 起点参数上目标批的检查值,取已有的记录,不另打分:阶段 1 为 "
  "N 在段 1 完整 DEV 评测中的 Acq1;阶段 2 为同一种子阶段 1 终点检查的 Acq2;阶段 3 为同一种子 F-seq 终点检查的 Acq1(起点 "
  "checkpoint 与这些检查的参数相同,第 7 节 E2、E3;终点检查按第 6.1 节有两批的值,裁决消息 A 部分第 1 项)。a_0 用于上面的"
  "“阶段起点”一条与第 6.3 节第 5 条。这一读法 Review Gate 2026-12-06 接受(修订第 1 项)。")
E("原 2", "第 6.3 节标题", L(202), "### 6.3 到达与停止(原消息 A 部分第 2 项;精确有理数沿用 v1b 第 6.4 节第 9 条)")
E("原 2;裁决 1", "第 6.3 节第 1 条(s*)", L(206),
  "1. **s\\*** = 逐步区内第一次满足 a_q ≥ 0.80 的逐步检查步 q;状态 REACHED,不设超调上限(原消息 A 部分第 2 项 a;依据见第 S 节)。"
  "在 s\\* 的逐步检查之后:对另一批打分一次(第 6.1 节),保存 checkpoint(`state_sha256`,保存前按 ST18 检查磁盘),当场做一次"
  "完整 DEV 评测(第 9 节;不改变训练状态),然后停止该阶段。")
E("原 2;裁决 5 a", "第 6.3 节第 2 条(NEVER)", L(207),
  "2. **NEVER**:训练到 S_max 为止的检查都没有 a_q ≥ 0.80 → 该阶段为 NOT_REACHED,原因 NEVER;不保存 checkpoint,不做完整评测"
  "(原消息 A 部分第 2 项 c;不在 S_max 处另加检查,裁决消息 A 部分第 5 项 a)。")
E("原 2;裁决 5 b", "第 6.3 节第 3 条(超调容差 → COARSE_JUMP)", L(208),
  "3. **COARSE_JUMP**:粗检(不在逐步区)中出现 a ≥ 0.80 → 该阶段为 NOT_REACHED,原因 COARSE_JUMP,在该次粗检的步停止该阶段"
  "(原消息 A 部分第 2 项 b);checkpoint 照常保存、照常做完整 DEV 评测并记录,不参与比较(裁决消息 A 部分第 5 项 b)。后果与 METRIX-E2 的 "
  "OVERSHOOT 相同:F 的阶段 1 → ST23;F-seq 的阶段 2 → ST26;其余做法:该做法不可比较(做法内提前结束,见下)。")
E("原 2", "第 6.3 节第 4 条(REACHED;删去超调)", L(209),
  "4. 第 1、5 条的情形为 **REACHED**,第 2、3 条为 NOT_REACHED;每个阶段以其中一条结束。METRIX-E2 的 OVERSHOOT 状态与超调容差 "
  "τ_OS 在本协议中删除(原消息 A 部分第 2 项 d)。")
E("原 2", "第 6.3 节第 5 条中的超调容差", "状态 REACHED(没有训练,超调容差不适用);不另保存 checkpoint、不另做完整评测,",
  "状态 REACHED(没有训练);不另保存 checkpoint、不另做完整评测、不另打分,")
E("原 2", "第 6.3 节“做法内提前结束”中的 OVERSHOOT", "某做法有种子在某阶段为 NEVER 或 OVERSHOOT → 该做法不可比较",
  "某做法有种子在某阶段为 NEVER 或 COARSE_JUMP → 该做法不可比较")

# =============================================================================================== section 7, 8
E("原 6;裁决 5 d", "第 7 节 E1", L(222),
  "  - (E1)GPU 试跑(第 12 节段 T):F 的阶段 1 以种子 909 从新加载的 base 训练 12 步两次(第一次在第 6、12 步粗检并在第 7–11 步"
  "强制做目标批的逐步检查,第二次不检查;原消息 A 部分第 6 项、裁决消息 A 部分第 5 项 d),两次结束时的 `state_sha256` 必须相同;"
  "否则 ST20。")
E("原 6;裁决 1、5 c", "第 8 节 Z 的检查步", "以 learning rate 0 训练 30 步;在第 12、24 步(第 6.2 节的检查步)与第 30 步各做一次检查。",
  "以 learning rate 0 训练 30 步;在第 6、12、18 步(与第 6.2 节的粗检步一致)各做一次粗检(两批各一组,第 6.1 节;原消息 A 部分"
  "第 6 项、裁决消息 A 部分第 5 项 c)。")
E("原 6;裁决 1", "第 8 节 Z 的依据(打分路径)", "依据:参数逐值相等((i))、打分的代码路径与确定性设置相同时打分是确定的;",
  "依据:参数逐值相等((i))、打分的代码路径与确定性设置相同时打分是确定的(阶段 1 终点检查由 s\\* 的逐步检查与另一批的打分"
  "组成,两者与 Z 的粗检中对应的那一组是同一计算,第 6.1 节);")

# =============================================================================================== section 9
E("原 2;裁决 5 b", "第 9 节 完整评测的时机(COARSE_JUMP 的完整评测)", "(各一次,第 6.3 节第 1 条当场)",
  "(各一次,第 6.3 节第 1 条或第 3 条当场)")

# =============================================================================================== section 10, 11
E("原 2", "第 10.2 节 F-cons 不可比较的原因", "F-cons 的阶段 3 为 NEVER 或 OVERSHOOT 时", "F-cons 的阶段 3 为 NEVER 或 COARSE_JUMP 时")
E("原 7;裁决 4、5 e", "第 11.2 节 ST7、ST11", L(312),
  "- ST7:上限为 H = 12.0 小时(第 13、15 节)。ST11:界限为 0.875 × H = 10.5 小时,估算按第 13 节的公式(正式运行以预检实测值"
  "代入:粗检与逐步检查的耗时各取 F、A 两次实测的较大值,裁决消息 A 部分第 5 项 e)。")
E("原 2", "第 11.2 节 ST23 的事件", "| ST23 | 段 2 中 F 的阶段 1 有种子不是 REACHED(NEVER 或 OVERSHOOT) |",
  "| ST23 | 段 2 中 F 的阶段 1 有种子不是 REACHED(NEVER 或 COARSE_JUMP) |")
E("原 2", "第 11.2 节 ST26 的事件", "| ST26 | F-seq 不可比较(某种子的阶段 2 为 NEVER 或 OVERSHOOT) |",
  "| ST26 | F-seq 不可比较(某种子的阶段 2 为 NEVER 或 COARSE_JUMP) |")
P_TABLE = """### 11.4 「即停」规则的触发概率(原消息 A 部分第 5 项;裁决消息 A 部分第 2 项;`metrix/CLAUDE.md` 第 12 节第 2 条)

依据:实测记录(第 S 节);""" + NUMBERS + """ 第 5 部分。估计方法:n 个独立运行中 0 次触发时,单侧 95% 上界为 1 − 0.05^(1/n)(n = 1、2、3、5、6 时为 0.95、0.78、0.63、0.45、0.39;要得到 ≤ 5% 的上界需要 n ≥ 59);样本不足以给出 ≤ 5% 的上界时如实写明,并写出触发所需的量是实测最大值的几倍。规则不因此改(原消息 A 部分第 5 项),Review Gate 知情。

| 停止码 | 触发需要的条件 | 实测中最接近的值与样本数 | 估计 |
|---|---|---|---|
| ST23(F 阶段 1 某种子不是 REACHED) | (a) COARSE_JUMP:粗检区内(a_0 与此前各次粗检都 < 0.40)一次 6 步上升 ≥ 97/240 = 0.4042(从 ≤ 95/240 到 ≥ 192/240);(b) NEVER:160 步内没有 a ≥ 0.80 | (a) SB2 阶段 1 从 < T 起的 6 步上升(含 a_0 到第 6 步)19 个,最大 0.1000(F-stage1-909 第 24 → 30 步);两个 6 步之和的上界(12 步上升,从 < T 起):E2 正式 F-stage1-101 0.1958(第 24 → 36 步)、SB1 A 0.1583;第一次粗检从 a_0 = 0.2292 起需上升 0.5708。(b) 第一次检查到 a ≥ 0.80 的步数最大 75(同一份数据,6 个运行);SB1 78 | 样本:F 阶段 1 在同一份数据上 5 个运行(SB2 3、E2 正式 2),另一份数据 1 个(SB1),0 次触发,不能给出 ≤ 5% 的上界(n = 6 时 0.39)。触发所需的量:(a) 为实测 6 步最大值的 4.04 倍、12 步最大值的 2.06 倍;(b) 为 2.13 倍(SB1 2.05 倍)。METRIX-E2 正式运行的 F-stage1-202(OVERSHOOT)按本协议的规则为 REACHED(s\\* ∈ {67, 68, 69},第 S 节脚本第 4 部分) |
| ST24(Z 的条件不满足) | 任一参数张量不等,或三次粗检中任一候选分数不 `==`(没有容差) | 同一打分路径的比较:E2 正式 Z-101 3 次检查 × 480 问,最大差 0.0;E2 试跑 Z 2 次检查,0 不等;v1b G0.8 3 个 checkpoint,最大差 0.0。两批各自成组(第 6.1 节)使 Z 的粗检与阶段 1 终点检查的对应组是同一计算;停点 1 报告所列不同成批方式的差(9 / 9 个运行不为 0,最大 1.71e-4)不出现 | 样本 8 次比较,0 次触发,不能给出上界(门槛为 0,倍数不适用)。段 T 的 Z 部分(第 6、12 步的粗检)在 GPU 上先行核对的,是 Z 的粗检与试跑中 F 阶段 1 终点之间的相等性;试跑中 F 阶段 1 的终点是第 12 步的粗检(两批各一组,第 12 节段 T),所以比较的是粗检对粗检。阶段 1 终点由 s\\* 的逐步检查与另一批的打分组成时,它与 Z 的粗检之间的相等性在 GPU 上第一次比较是段 2 的正式运行(不等即 ST24);另一批的打分在试跑与预检中都不执行 |
| ST25(F-seq 三种子平均遗忘量 < 0.10) | 平均 [Acq1(F 阶段 1 终点检查) − Acq1(F-seq 终点检查)] < 0.10 | F-seq:SB1 0.2167(v1b 数据,第 54 步)、SB2 0.1750(第 48 步的粗检;本协议下 SB2 的 s\\* 在第 31–48 步之间,更早到达时遗忘可能更小),n = 2;补充(A-seq,不属 ST25):SB1 0.2458、SB2 0.4125 | 样本 2 个,0 次触发,不能给出上界(n = 2 时 0.78)。触发需要平均遗忘量低于实测最小值 0.1750 的 0.57 倍 |
| ST26(F-seq 不可比较) | (a) COARSE_JUMP:阶段 2 粗检区内(a_0 与此前各次粗检都 < 0.20)一次 6 步上升 ≥ 145/240 = 0.6042(从 ≤ 47/240 到 ≥ 192/240);(b) NEVER:120 步内没有 Acq2 ≥ 0.80 | (a) SB2 阶段 2 从 < T 起的 6 步上升 21 个,最大 0.3125(A-seq-707 第 24 → 30 步);F-seq 自己 5 个,最大 0.1083;两个 6 步之和的上界(SB1 12 步上升,从 < T 起)F-seq 0.4542;(b) 第一次检查到 a ≥ 0.80 的步数最大 48(同一份数据);SB1 54 | 样本 2 个(F-seq:SB2、SB1),0 次触发,不能给出上界。触发所需的量:(a) 为实测 6 步最大值的 1.93 倍(F-seq 自己的 5.58 倍)、SB1 12 步上升的 1.33 倍;(b) 为 2.50 倍(SB1 2.22 倍) |"""
E("原 2、5", "第 11.3 节 NOT_REACHED 的含义(OVERSHOOT → COARSE_JUMP);其后加入第 11.4 节(触发概率)", L(337),
  L(337).replace("(有种子为 NEVER、OVERSHOOT 或 NOT_RUN)", "(有种子为 NEVER、COARSE_JUMP 或 NOT_RUN)") + "\n\n" + P_TABLE)

# =============================================================================================== section 12
E("原 1;裁决 1", "第 12 节开头的记录内容",
  "(含每次检查的阶段、步数 q、Acq1、Acq2 与 240 条 learned fact 的 Score)",
  "(含每次检查的阶段、步数 q、种类(粗检、逐步检查、另一批的打分)、所打的批及其值(Acq1、Acq2 或 a)与 Score(粗检 240 条 "
  "learned fact,逐步检查与另一批的打分各 120 条))")
E("原 6;裁决 5 d", "第 12 节段 T 的检查", "种子 909。内容:F 阶段 1 训练 12 步",
  "种子 909。**检查**:下面写“第 6、12 步检查”的 7 个训练部分(F 的阶段 1、F-seq、F-rep4、F-rep1、F-cons 的阶段 3、A 的阶段 1 与"
  "阶段 2)都在第 6、12 步粗检(两批各一组),并在第 7–11 步强制做目标批的逐步检查(不论 a;不参与任何判定),使 E1 覆盖逐步"
  "检查,并实测每个部分两种检查的显存与秒数(裁决消息 A 部分第 5 项 d;`metrix/CLAUDE.md` 第 12 节第 3 条);Z 只在第 6、12 步"
  "粗检。内容:F 阶段 1 训练 12 步")
E("原 7;裁决 5 e", "第 12 节段 1 第 2 步(预检的检查耗时)", "F 与 A 各一次检查(t_chk 取两者的最大值)",
  "F 与 A 各一次粗检与一次逐步检查(两种检查各自实测;ST11 的估算中粗检用 F、A 两次粗检实测值的较大者,逐步检查同样;裁决"
  "消息 A 部分第 5 项 e)")

# =============================================================================================== section 13
S13 = """## 13. 算力、H 与磁盘(原消息 A 部分第 7 项;裁决消息 A 部分第 1–4 项;""" + NUMBERS + """ 第 3、6 部分)

- **硬件**:沿用 v1b 第 12 节(单张 A100 80GB,PCIe 或 SXM4;设备全名在一次运行内不变,ST9)。显存的实测见第 S 节(SB2 最大 `max_memory_reserved` 47,861,202,944 字节,85.1 GB 中的 0.56)。
- **耗时常数**(秒;依据:实测,出处见第 S 节):粗检 t_coarse 16.4323(SB2 76 次粗检的最大值);逐步检查 t_fine 8.0780(SB2 152 次目标批单独打分的平均值;另一批的一次打分也按 t_fine 计,SB2 的 3 次平均 7.86 秒);其余取 METRIX-E2 正式预检(`metrix/e2/results/preflight_record.json: preflight.measured_seconds`):t_F 0.2105、t_A 0.3534、t_ev 113.0956(完整评测)、t_load 5.2623、t_save 18.7793、t_reload 20.1595、G 482.5512(METRIX-E2 预检的实测;本协议的预检另加 F、A 各一次逐步检查,约 2 × 8 秒,不另计)。TEST 的完整评测按 1.26 × t_ev(v1 第 12 节的比值);RAG 的评测按 κ × t_ev(DEV)与 1.5 × κ × t_ev(TEST;TEST-QA 的问句是 DEV 的 1.5 倍),κ = 2.7597(第 8 节)。
- **公式**(小时):

  E = [ G + n_load·t_load + n_reload·t_reload + n_save·t_save + n_F·t_F + n_A·t_A + n_coarse·t_coarse + n_fine·t_fine + n_ev·t_ev + n_rag_dev·κ·t_ev + n_test·1.26·t_ev + n_rag_test·1.5·κ·t_ev ] / 3600

  (METRIX-E2 第 13 节的公式,n_chk·t_chk 拆为两种检查;n_fine 为逐步检查与另一批打分的次数之和。)
- **上限**(U1;裁决消息 A 部分第 4 项):每个阶段的起点都可能 T ≤ a_0 < 0.80(第 6.2 节),所以每次训练最多从第 1 步起逐步检查到 S_max:每次 S_max 次逐步检查、0 次粗检(在第 6 步粗检、从第 7 步逐步检查为 1 × t_coarse + (S_max − 6) × t_fine,更小),另加一次另一批的打分;Z 每个种子 30 步、3 次粗检;做法内提前结束与停止码都不使常数调小:n_load 14(N 1、F 阶段 1 3、A 9(模型与两个阶段的 base 副本)、TEST 的 N 1)、n_reload 39(段 2–7 共 18、TEST 21)、n_save 21、n_F 2,160、n_A 840、n_coarse 9、n_fine 2,931(2,910 次逐步检查与 21 次另一批的打分)、n_ev 22、n_rag_dev 1、n_test 22(N 与 21 个 checkpoint)、n_rag_test 1。
- **预期值**(按 SB2 的实测步数与本协议的规则,只供参考,不进任何门槛,不用于 ST11):F 阶段 1 用 SB2 的三个种子(707、808、909:都在第 30 步的粗检转逐步,s\\* 75、67、65),其余阶段用 SB2 的一个运行 × 3(A 阶段 1:第 24 步转,52 步;F-seq:第 30 步转,48 步;A-seq:第 30 步转,48 步;F-rep1:第 30 步转,55 步;F-rep4:第 36 步转,69 步;F-cons:a_0 ≥ T,从第 1 步起,12 步);每个阶段另加一次另一批的打分;F-seq-707 与 A-seq-707 取 SB2 看到越过 0.80 的粗检步 48(真正的第一步 ≤ 48);保存、重载、评测与 TEST 取上限。

  | 段 | 上限(小时) | 上限,两种检查 × 1.15(小时) | 预期(小时) |
  |---|---|---|---|
  | 段 1(预检 G、N、RAG) | 0.254 | 0.254 | 0.254 |
  | 段 2(F 阶段 1 × 3 + Z × 3) | 1.289 | 1.458 | 0.527 |
  | 段 3(F-seq) | 0.962 | 1.084 | 0.331 |
  | 段 4(F-rep4) | 1.515 | 1.718 | 0.450 |
  | 段 5(F-rep1) | 1.169 | 1.322 | 0.380 |
  | 段 6(F-cons) | 0.548 | 0.609 | 0.216 |
  | 段 7(A-seq) | 2.231 | 2.515 | 0.726 |
  | 段 8(选择冻结记录) | 0 | 0 | 0 |
  | TEST(Owner 批准之后) | 1.120 | 1.120 | 1.120 |
  | 合计(计入 H) | **9.088** | **10.081** | **4.004** |

  上限中学习量检查占 72.8%。各阶段(3 个种子)对上限的贡献:F 阶段 1 1.112 小时、A 阶段 1 1.131、F-seq 0.836、A-seq 0.850、F-rep1 1.043、F-rep4 1.388、F-cons 0.421(两种检查 × 1.15 时 1.274、1.293、0.958、0.972、1.195、1.591、0.483)。
- **H**(原消息 A 部分第 7 项的取法,不变):取使上限估算 ≤ 0.875 × H、且两种检查的耗时各乘 1.15 时仍满足的最小值,向上取到 0.5 小时。上限 9.088 小时 / 0.875 = 10.386 → 10.5;两种检查 × 1.15 时上限 10.081 小时 / 0.875 = 11.521 → 12.0。**H = 12.0 小时**(不超过 Owner 批准的 12 小时;F-rep1 的上限不必降到 130,裁决消息 A 部分第 4 项);ST7 = 12.0 小时;ST11 界限 = 0.875 × 12.0 = 10.5 小时。**余量**(裁决消息 A 部分第 4 项):0.875 × H − 两种检查各乘 1.15 时的上限 = 10.500 − 10.081 = 0.419 小时(1,510 秒);按实测常数为 1.412 小时;其它常数如上时,两种检查的耗时同为 1.213 倍(t_coarse 19.94 秒、t_fine 9.80 秒)时上限达到界限。
- **P1 对检查耗时的影响**(推算,依据为 SB2 的实测,不是 P1 本身的实测;第 6 部分):粗检在 METRIX-E2 与 SB2 中是 480 问交错成批,平均 15.67 秒、最大 16.43 秒;P1 下为两组各 240 问,按 SB2 单独打一批的平均耗时推算为 8.08 + 7.86 = 15.93 秒(比交错成批的平均多 1.7%,比 t_coarse 少 3.0%),t_coarse 仍取 16.43 秒。逐步检查不变(目标批一组)。另一批的打分每个以 s\\* 到达的阶段一次,正式运行至多 21 次,按 t_fine 共 169.6 秒(0.047 小时),已计入上限。
- **GPU 试跑(段 T)**:按 METRIX-E2 的试跑内容另加 35 次强制逐步检查(7 个部分 × 第 7–11 步;第 12 节段 T):按上面的常数估计 0.442 小时(5 次加载、84 个 F 步与 24 个 A 步、16 次粗检、35 次逐步检查、3 次保存、7 次重载、3 次完整评测、1 次 RAG DEV 评测、1 次 TEST 代码路径评测);以 METRIX-E2 试跑的实测 1,082.1 秒(`metrix/e2/gpu_trial/redo_01/trial_record.json: gpu_seconds`)加 35 × t_fine 为 0.379 小时;不计入 H,上限 0.5 小时(ST20)。
- **磁盘**:checkpoint 的个数与 METRIX-E2 相同(COARSE_JUMP 照常保存,与 METRIX-E2 的 OVERSHOOT 相同):完整 FP32 checkpoint(每个 6.88 GB,v1b 第 12 节)最多 25 个:正式运行 21 个(F 阶段 1、F-seq、F-rep4、F-rep1、F-cons、A 阶段 1、A-seq 各 3)、预检 1 个、试跑 3 个,共 172.0 GB;建议租用 **≥ 250 GB**(× 1.2,向上取到 50 GB)。ST18 不变。"""
E("原 7;裁决 1–4", "第 13 节(整节替换)", LL(354, 381), S13)

# =============================================================================================== section 14
E("原 1;裁决 1", "第 14 节逐单位值中的检查 Score", "逐单位值另包括每次检查的 240 条 learned fact 的 Score(阶段与步数)",
  "逐单位值另包括每次检查所打的批的逐 fact Score(粗检 240 条 learned fact,逐步检查与另一批的打分各 120 条;阶段、步数与检查的"
  "种类)")

# =============================================================================================== section 15
S15 = """## 15. 待决字段(全部已定)

| # | 字段 | 冻结值 | 出处 |
|---|---|---|---|
| 1 | GPU 累计时间上限 H(ST7 = H;ST11 界限 = 0.875 × H) | **H = 12.0 小时**;ST7 = 12.0 小时;ST11 界限 10.5 小时(第 13 节:上限 9.088 小时,两种检查 × 1.15 时 10.081 小时,预期 4.004 小时;余量 0.419 小时) | 原消息 A 部分第 7 项的规则;裁决消息 A 部分第 4 项(上限按 U1 读;H ≤ 12 小时则写入协议);Owner 批准(2026-12-07;H 不超过 12 小时) |
| 2 | D1 DEV `general_dev.jsonl` 的参考哈希 | 沿用 METRIX-E2 的冻结值:v1b 的 `e8350160464963e684e0c58826d53250dec4de366a716d3111aa8ec5089ce281`(第 4.2 节) | METRIX-E2 修订第 4 项(`metrix/e2/METRIX_E2_PROTOCOL.md` 第 15 节) |

磁盘(建议 ≥ 250 GB)只是租用建议,不是门槛。其余数值都已给出:DATA_SEED 20261206;两批的规则与清单;检查:从第 6 步起每 6 步粗检(两批各一组),转逐步的门槛 T 阶段 1 为 0.40(96/240)、阶段 2、3 为 0.20(48/240),逐步检查每 1 步(目标批一组),s\\* 之后另一批打分一次;停止水平 0.80;不设超调上限;COARSE_JUMP;S_max:阶段 1 为 160(F 与 A),阶段 2 为 F-seq 120、F-rep4 200、F-rep1 150、A-seq 120,F-cons 的阶段 3 为 60;复习比例 4 + 4、7 + 1;Z 的 30 步(第 6、12、18 步粗检);m_R 0.05;匹配容差 0.05;98.75% 与 95% 区间;阳性对照界限 0.10;T1 下界 0.30;PN / T3 的范围;损伤评测集的规模(D1 DEV 400、D1 TEST 每个领域 60 至 75、共 240 至 300(保留的窗口;< 60 → ST10)、D2 DEV 700、D2 TEST 700);试跑上限 0.5 小时与显存判定线 0.80。

METRIX-E2 撰写时交 Review Gate 决定的读法与裁决见 `metrix/e2/METRIX_E2_PROTOCOL.md` 第 15 节(冻结提交 `5d9cd85cc5c48da42571060f4b583b65f3584b1f`);本协议沿用其结果(D1 DEV 与 D1 TEST 的规则、v1b TEST 的重新生成、a_0 的读法、F-cons 的读法),其中关于阶段 2 的检查间隔与超调(第 3 条)与 H(第 5 条)的两条由本协议第 6、13 节取代。停点 1 报告第 6 节的读法 a–h 见第 17 节。"""
E("原 10;裁决 4", "第 15 节(整节替换)", LL(387, 402), S15)

# =============================================================================================== section 16
E("原 10", "第 16 节 治理的改动(审查、冻结与实现的指令)",
  "改动:Review Gate 只审一次,最多要求一次修订,然后冻结(Task Order 第六部分);冻结之后另发 Implementation Task Order,不得在本 Task ID 下实现或执行 E2。",
  "改动:审查与冻结按原消息 B 部分(裁决消息 B 部分第 1 项);冻结之后的实现按原消息 C 部分(经裁决消息修改;批准原文入库为 "
  "`approvals/01_implementation_task_order.md`,两行 ===== 之间为原消息与裁决消息的全文,裁决消息 B 部分第 2 项);METRIX-E2 的 "
  "Task Order 第六部分与「不得在本 Task ID 下实现」一句只适用于 METRIX-E2。执行 E2B 的各步仍须本节的批准入库。")

# =============================================================================================== section 17
S17 = """## 17. 变更记录

时间为 UTC。METRIX-E2 的撰写、修订、停点 1 与冻结各行见 `metrix/e2/METRIX_E2_PROTOCOL.md` 第 17 节(冻结提交 `5d9cd85cc5c48da42571060f4b583b65f3584b1f`);本协议从该文件复制。

| 版本 | 时间 | 提交 | 节 | 改动 | 原因 |
|---|---|---|---|---|---|
| e2 | 2026-12-06 08:22:51 UTC(METRIX-E2 冻结提交的提交时间) | `5d9cd85cc5c48da42571060f4b583b65f3584b1f`(METRIX-E2 冻结提交) | 全部 | METRIX-E2 的冻结协议:本协议的来源(条文与出处见该文件) | METRIX-E2 Task Order V1.0、其修订与停点 1 的裁决 |
| e2b(停点 1) | 2026-12-07 11:24:55 UTC(停点 1 报告提交的提交时间) | `edddff636e31401068549fbfb55292bfbcc6caa6`(停点 1 报告;不是冻结提交) | 本节(只记录,不改条文) | 原消息的改动在协议写成之前停于停点 1:按原消息的步数上限 H = 12.5 小时 > 12 小时;逐步检查只对目标批打分,与读另一批终点值的未改动条文(ST25、Z 的条件 (ii)、阶段 2、3 的 a_0)矛盾(`reports/STOP_POINT_1_REPORT.md`)。当时没有协议、冻结与实现 | 原消息 D 部分停点 1 |
| e2b | 2026-12-07 12:03:57 UTC(收到裁决消息的时间;Owner 批准日期 2026-12-07 JST) | 冻结提交(完整 hash 见 `PROTOCOL_FROZEN`) | 文件头;S;0;1;2.1(出处的路径);5.2;6.1;6.2;6.3;7;8;9;10.2;11.2;11.3;11.4(新);12;13;14;15;16;17;四个 JSON 的同步项 | 原消息 A 部分第 1–10 项,经裁决消息 A 部分第 1–6 项修改:检查分粗检(从第 6 步起每 6 步,两批各一组)与逐步检查(每 1 步,目标批一组);转逐步的门槛 T 阶段 1 为 0.40、阶段 2、3 为 0.20;s\\* 之后另一批打分一次,终点检查有两批的值(P1);COARSE_JUMP 取代 OVERSHOOT,τ_OS 删除;步数上限 160 / 120 / 120 / 150 / 200 / 60;Z 的检查步 6、12、18;E1 覆盖逐步检查;预检分别实测两种检查;算力按 U1 重算,H = 12.0 小时;第 S 节的实测依据;第 11.4 节的触发概率;披露(第 1 节与下面一行)。逐处被替换的原句与新条文、改名的逐行记录与第 12 节第 4 条的清单见 `reports/E2B_CHANGES.md` | 原消息(`tasks/E2B_THREE_IN_ONE_OWNER_MESSAGE.md`)A 部分;裁决消息(`tasks/E2B_STOP1_RULING_OWNER_MESSAGE.md`)A 部分 |
| e2b | 同上 | 同上 | 第 1 节、本节(披露) | """ + DISCLOSE + """ | 原消息 A 部分第 9 项 |
| e2b | 同上 | 同上 | 本节(只记录;条文见所列各节) | 停点 1 报告第 6 节的读法(裁决消息 A 部分第 5 项:全部接受):a. 训练到步数上限为止,不在上限处另加检查(第 5.2、6.2、6.3 节);b. COARSE_JUMP 照常保存 checkpoint 并做完整 DEV 评测,不参与比较(第 6.3 节);c. Z 仍 30 步,检查在第 6、12、18 步(第 8 节);d. 段 T 在第 7 至 11 步强制做目标批的逐步检查,使 E1 覆盖逐步检查并实测显存与秒数(第 7、12 节);e. 预检对 F、A 各实测一次粗检与一次逐步检查,ST11 用各自的实测值,F 与 A 取大(第 11.2、12 节);f. 上限按 U1 读(第 13 节);g. 数据标识不改名:实验名 E2 → E2B、路径 `metrix/e2/` → `metrix/e2b/`,但 fact_id 前缀 `E2-`、随机流 purpose `e2:…`、“640 个 E2 字符串”“E2 数据”“E2 facts”等不改;指向 METRIX-E2 撰写与运行时证据的路径写成 `metrix/e2/…`(文件头“路径约定”);h. T 按精确有理数判定(第 6.2 节) | 裁决消息 A 部分第 5 项 |
| e2b | 同上 | 同上 | 文件头、本节;四个 JSON 的 version、status、frozen | 冻结:协议状态 PROTOCOL_FROZEN(Owner 批准,发出消息即批准;条件见文件头“状态”);冻结提交下本文件与四个 JSON 的 sha256 写在 `PROTOCOL_FROZEN`;标签 `metrix-e2b-frozen` 由 Owner 推送 | 原消息 B 部分;裁决消息 B 部分第 1 项 |
"""
E("原 9、10;裁决 5", "第 17 节(整节替换)", LL(408, len(LINES)), S17.rstrip("\n") + ("\n" if ORIG.endswith("\n") else ""))


# =============================================================================================== renaming
RENAME_PATHS = [  # order matters: the original metrix/e2/ paths first, then the relative paths written out in full
    ("metrix-e2-frozen", "metrix-e2b-frozen"),
    ("metrix/e2/METRIX_E2_PROTOCOL.md", "metrix/e2b/METRIX_E2B_PROTOCOL.md"),
    ("metrix/e2/", "metrix/e2b/"),
    ("`tasks/E2_", "`metrix/e2/tasks/E2_"),
    ("`audit/e2_", "`metrix/e2/audit/e2_"),
    ("`reports/REVISION_CHANGES.md`", "`metrix/e2/reports/REVISION_CHANGES.md`"),
    ("`reports/DEFERRED_MINORS.md`", "`metrix/e2/reports/DEFERRED_MINORS.md`"),
    ("`results/sb1_result.json`", "`metrix/sandbox/sb1/results/sb1_result.json`"),
]
# experiment name: "E2" as a word; then data identifiers and the equality checks E1-E4 restored
NAME_RE = re.compile(r"(?<![A-Za-z0-9_`./:-])E2(?![A-Za-z0-9_`-])|(?<=METRIX-)E2(?![A-Za-z0-9_-])")
KEEP = [  # (after the generic renaming, back to E2): data identifiers (ruling item 5 g) and the equality checks
    ("E2B 数据", "E2 数据"), ("E2B 字符串", "E2 字符串"), ("E2B facts", "E2 facts"), ("E2B unread fact", "E2 unread fact"),
    ("(E2B)每次重载", "(E2)每次重载"), ("第 7 节 E2B、E3", "第 7 节 E2、E3"), ("核对 E2B)", "核对 E2)"),
    ("(E2B)后", "(E2)后"), ("核对 E2B、", "核对 E2、"), ("相等性核对 E2B 或 E3", "相等性核对 E2 或 E3"),
    ("E2B、E3 的结果", "E2、E3 的结果"), ("(E2B、E3", "(E2、E3"), ("E2B 的 320 条", "E2 的 320 条"),
    ("以 E2B 的 640 个字符串", "以 E2 的 640 个字符串"),
]


def rename_chunk(text):
    for a, b in RENAME_PATHS:
        text = text.replace(a, b)
    text = NAME_RE.sub("E2B", text)
    for a, b in KEEP:
        text = text.replace(a, b)
    return text


def build_protocol():
    spans = []
    for items, where, old, new in EDITS:
        n = ORIG.count(old)
        if n != 1:
            sys.exit("edit %r: old text occurs %d times" % (where, n))
        i = ORIG.index(old)
        spans.append((i, i + len(old), items, where, old, new))
    spans.sort()
    for a, b in zip(spans, spans[1:]):
        if a[1] > b[0]:
            sys.exit("edits overlap: %r and %r" % (a[3], b[3]))
    out, renamed, pos = [], [], 0
    for s, e, items, where, old, new in spans:
        chunk = ORIG[pos:s]
        out.append(rename_chunk(chunk))
        renamed.append((pos, chunk))
        out.append(new)
        pos = e
    chunk = ORIG[pos:]
    out.append(rename_chunk(chunk))
    renamed.append((pos, chunk))
    return "".join(out), spans, renamed


def rename_records(renamed):
    """Every original line fragment outside the edits that the renaming changed: (line number, old, new)."""
    recs = []
    for start, chunk in renamed:
        line0 = ORIG.count("\n", 0, start) + 1
        for k, frag in enumerate(chunk.split("\n")):
            new = rename_chunk(frag)
            if new != frag:
                recs.append((line0 + k, frag, new))
    return recs


def kept_e2(text):
    """Lines of the new protocol with 'E2' as a word not renamed (outside METRIX-E2 / metrix/e2/ pointers)."""
    out = []
    for i, line in enumerate(text.split("\n"), 1):
        for m in re.finditer(r"(?<![A-Za-z0-9_`./:-])E2(?![A-Za-z0-9_`B-])", line):
            out.append((i, line[max(0, m.start() - 30):m.end() + 30]))
    return out


# =============================================================================================== JSON
FROZEN = {
    "approved_by": "Owner",
    "approval_date_jst": "2026-12-07",
    "received_utc": "2026-12-07T12:03:57Z",
    "received_jst": "2026-12-07T21:03:57+09:00",
    "approval_record": "metrix/e2b/tasks/E2B_THREE_IN_ONE_OWNER_MESSAGE.md (received 2026-12-07T11:09:11Z; issuing the "
                       "message is the approval of the E2B protocol content, the freeze and the implementation) and "
                       "metrix/e2b/tasks/E2B_STOP1_RULING_OWNER_MESSAGE.md (received 2026-12-07T12:03:57Z; issuing the "
                       "message is the approval of the stop-point-1 ruling, the freeze and the implementation)",
    "review_gate": "part A items 1-10 of the original message as modified by part A items 1-6 of the ruling (protocol "
                   "section 17; metrix/e2b/reports/E2B_CHANGES.md)",
    "condition": "the staged tree of the protocol and the four JSON files reviewed by code-reviewer and data-auditor, at "
                 "most 2 rounds each, with no BLOCKER after them; a BLOCKER after round 2 that is only a protocol/JSON "
                 "sync omission, a missing list item or a text/number mismatch (no rule or value changed) is fixed and "
                 "confirmed by one round of the reviewer that raised it (original message part B items 1-2)",
    "freeze_record": "metrix/e2b/PROTOCOL_FROZEN (full hash of the freeze commit; sha256 of the protocol and the four "
                     "JSON files at that commit)",
    "tag": "metrix-e2b-frozen, pointing to the freeze commit, pushed by the Owner",
}
ORIGIN = {
    "repository": "leotree2020/OpenMythos",
    "authoring_branch": "metrix-e2",
    "start_commit": "45a0c52976aaa5ebb85e4253b555c6af866fc104",
    "copied_from": "the METRIX-E2 frozen files at 5d9cd85cc5c48da42571060f4b583b65f3584b1f (metrix/e2/; tag "
                   "metrix-e2-frozen); data, seeds, arms, references, primary family, matching and statistics "
                   "unchanged (original message part A item 9)",
    "task_order": "metrix/e2b/tasks/E2B_THREE_IN_ONE_OWNER_MESSAGE.md and metrix/e2b/tasks/E2B_STOP1_RULING_OWNER_MESSAGE.md "
                  "(Owner approval 2026-12-07); METRIX-E2's authoring Task Order: "
                  "metrix/e2/tasks/E2_PROTOCOL_TASK_ORDER_V1.md (Owner approval 2026-12-06 14:08 JST)",
}

JSON_CHANGES = []    # (file, field, old, new, items)


def setf(fname, obj, path, new, items):
    cur = obj
    for k in path[:-1]:
        cur = cur[k]
    old = cur.get(path[-1], "<absent>") if isinstance(cur, dict) else cur[path[-1]]
    cur[path[-1]] = new
    JSON_CHANGES.append((fname, ".".join(str(p) for p in path), old, new, items))


def delf(fname, obj, path, items):
    cur = obj
    for k in path[:-1]:
        cur = cur[k]
    old = cur.pop(path[-1])
    JSON_CHANGES.append((fname, ".".join(str(p) for p in path), old, "<removed>", items))


def common_meta(fname, d):
    setf(fname, d, ["protocol"], "metrix/e2b/METRIX_E2B_PROTOCOL.md", "原 10")
    setf(fname, d, ["version"], "e2b", "原 10")
    setf(fname, d, ["status"], "PROTOCOL_FROZEN", "原 10")
    setf(fname, d, ["frozen"], dict(FROZEN), "原 10")
    setf(fname, d, ["origin"], dict(ORIGIN), "原 10")


def arm_space(d):
    f = "ARM_SPACE.json"
    common_meta(f, d)
    setf(f, d, ["training_contract", "checkpoint"],
         "full FP32 state_dict and state_sha256 at every stop with a >= 0.80 (REACHED at s*, or COARSE_JUMP); no "
         "optimizer state; nothing deleted; ST18 before every save", "原 2;裁决 5 b")
    caps = {"F-stage1": 160, "F-seq.stage2": 120, "F-rep4.stage2": 200, "F-rep1.stage2": 150, "F-cons.stage3": 60,
            "A-stage1": 160, "A-seq.stage2": 120}
    for k, v in caps.items():
        setf(f, d, ["stages", k, "S_max"], v, "原 3;裁决 3")
    ac = d["acquisition_check"]
    setf(f, d, ["acquisition_check", "content"],
         "three kinds of scoring of learned DEV-QA questions x 4 candidates, each batch scored as its own group (the "
         "batch's 240 questions in dev_qa.jsonl order; a group's scores depend only on its questions and the "
         "parameters): coarse check = batch 1 as one group and batch 2 as one group (480 questions; Acq1 and Acq2); "
         "per-step check = the target batch's group only (240; a); other-batch scoring = once after the per-step check "
         "at s*, the other batch's group (240) on the same parameters, used in no decision; end-point check = the s* "
         "per-step check + the other-batch scoring (Acq1, Acq2 and the 240 learned facts' Scores), or the COARSE_JUMP "
         "coarse check; Acq1 = Acc over the 120 batch-1 facts, Acq2 = Acc over the 120 batch-2 facts; exact fractions "
         "(multiples of 1/240); the same batch scored at equal parameters gives equal scores element by element "
         "(protocol 6.1; ruling item 1, P1)", "原 1;裁决 1")
    setf(f, d, ["acquisition_check", "coarse_interval_steps"], {"stage1": 6, "stage2": 6, "stage3": 6}, "原 1")
    setf(f, d, ["acquisition_check", "fine_threshold"], {"stage1": "2/5", "stage2": "1/5", "stage3": "1/5"},
         "原 1;裁决 2")
    setf(f, d, ["acquisition_check", "fine_interval_steps"], 1, "原 1")
    setf(f, d, ["acquisition_check", "schedule"],
         "every stage: coarse checks at q in {6, 12, 18, ...}; after the first coarse check with T <= a < 4/5 a "
         "per-step check at every step from the next step until the stop, also if a falls back below T, no further "
         "coarse check; T = 2/5 (stage 1, a >= 96/240), 1/5 (stages 2 and 3, a >= 48/240), exact; a0 >= 4/5: 0 steps "
         "(rule); T <= a0 < 4/5: per-step checks from step 1, no coarse check; a0 < T: coarse zone from the start; "
         "training up to S_max, no extra check at S_max (protocol 6.2; ruling items 2, 5 a, 5 h)", "原 1;裁决 2、5")
    delf(f, d, ["acquisition_check", "overshoot_tolerance"], "原 2 d")
    setf(f, d, ["acquisition_check", "rule"],
         "s* = the first per-step check (per-step zone) with a >= 0.80: REACHED, no overshoot limit; then the "
         "other-batch scoring, save, full DEV evaluation, stop; COARSE_JUMP: a coarse check (not in the per-step zone) "
         "with a >= 0.80 -> NOT_REACHED, stop; checkpoint saved and full DEV evaluation as usual, not compared (F "
         "stage 1 -> ST23; F-seq stage 2 -> ST26; other arms: not comparable); NEVER: no check with a >= 0.80 up to "
         "S_max -> NOT_REACHED, no save, no full evaluation; a0 >= 4/5: the stage trains 0 steps, s* = 0, end = start "
         "checkpoint, REACHED, no new save, full evaluation or scoring (protocol 6.3 item 5); OVERSHOOT and tau_OS are "
         "removed (protocol 6.3; original message part A item 2; ruling item 5 b)", "原 2;裁决 5 b")
    setf(f, d, ["acquisition_check", "a0"],
         "the target batch's check value at the start parameters, from existing records (no new scoring): stage 1 N's "
         "Acq1 in its segment-1 full DEV evaluation; stage 2 the Acq2 of the seed's stage-1 end-point check; stage 3 "
         "the Acq1 of the seed's F-seq end-point check (the end-point check has both batches, P1; protocol 6.1, 6.2); "
         "used for the stage start (a0 >= T: per-step from step 1) and for protocol 6.3 item 5 (a0 >= 0.80); accepted "
         "by the Review Gate 2026-12-06", "原 1;裁决 1")
    setf(f, d, ["acquisition_check", "basis"],
         "protocol S and 11.4; metrix/e2b/audit/e2b_ruling_numbers.py and its stdout: largest 6-step rise between "
         "coarse checks (SB2) 0.1875 (stage 1) and 0.3125 (stage 2): 0.40 + 0.1875 = 0.5875 < 0.80, 0.20 + 0.3125 = "
         "0.5125 < 0.80; SB1 (other data) 12-step rises: stage 1 at most 0.1708 (0.40 + 0.1708 = 0.5708 < 0.80), stage "
         "2 at most 0.5125 (0.20 + 0.5125 = 0.7125 < 0.80); per-step rises (SB2) at most 13/240; first per-step values "
         ">= 0.80 in SB2 0.8000-0.8208", "原 4;裁决 2")
    setf(f, d, ["arm_status", "early_end"],
         "a seed NEVER or COARSE_JUMP in a stage -> the arm is not comparable; its seeds not yet run are NOT_RUN; the "
         "other arms continue (A-seq: stage 1 not REACHED -> its stage 2 NOT_RUN)", "原 2")
    setf(f, d, ["sharing", "equality_checks", "E1"],
         "GPU trial: F stage 1 (seed 909, 12 steps) trained twice from a fresh base, the first time with coarse checks "
         "at 6 and 12 and per-step target-batch checks forced at 7-11, the second time without checks; state_sha256 "
         "equal (ST20; original message part A item 6; ruling item 5 d)", "原 6;裁决 5 d")
    setf(f, d, ["references", "Z", "checks"], [6, 12, 18], "原 6;裁决 5 c")
    setf(f, d, ["references", "Z", "check_kind"],
         "coarse checks (batch 1 and batch 2 each as one group, 480 questions; protocol 6.1)", "原 6;裁决 1")
    setf(f, d, ["references", "Z", "basis"],
         "parameters equal (condition 1), the same scoring code path and deterministic settings; the F-stage1 "
         "end-point check consists of the s* per-step check and the other-batch scoring, each the same computation "
         "as the corresponding group of a Z coarse check (protocol 6.1); v1b reload re-evaluation G0.8 under the same "
         "settings: maximum candidate-score difference 0.0 for the three checkpoints "
         "(metrix/e1-v1b/results/gate0_record.json values.G0.8)", "原 6;裁决 1")
    setf(f, d, ["metrics", "primary_family", "status_words", "NOT_REACHED"],
         "either arm not comparable (F-cons: also its stage 3 NEVER or COARSE_JUMP): only the existing DEV values are "
         "reported (NOT_RUN seeds have none); TEST values NOT_PRODUCED (not comparable arms are not in the TEST list); "
         "no word", "原 2")
    setf(f, d, ["stop_codes", "ST7"], "cumulative GPU time > H = 12.0 h", "原 7;裁决 4")
    setf(f, d, ["stop_codes", "ST11"],
         "preflight estimate > 0.875 x H = 10.5 h (coarse and per-step check seconds each the larger of the F and A "
         "measurements; ruling item 5 e)", "原 7;裁决 5 e")
    setf(f, d, ["stop_codes", "ST23"], "an F-stage1 seed not REACHED (NEVER or COARSE_JUMP) -> stop; NOT_REACHED; no TEST",
         "原 2")
    setf(f, d, ["stop_codes", "ST26"], "F-seq not comparable (a seed's stage 2 NEVER or COARSE_JUMP) -> stop; "
         "NOT_REACHED; no TEST", "原 2")
    setf(f, d, ["stop_codes", "trigger_estimates"], {
        "method": "zero triggers in n independent runs: one-sided 95% upper bound 1 - 0.05^(1/n); <= 5% needs n >= 59 "
                  "(protocol 11.4; metrix/e2b/audit/e2b_ruling_numbers_stdout.txt part 5)",
        "ST23": "COARSE_JUMP needs a 6-step rise >= 97/240 from below T = 0.40 (measured at most 0.1000, SB2, 19 "
                "intervals; 12-step at most 0.1958): 4.04 x; NEVER needs no a >= 0.80 in 160 steps (largest first step "
                "75 on the E2 data, 78 SB1): 2.13 x; n = 6 runs, 0 triggers, no upper bound <= 5% (0.39)",
        "ST24": "no tolerance; 8 same-path comparisons (E2 formal Z-101, E2 trial Z, v1b G0.8), 0 triggers, no upper "
                "bound; per-batch groups make both sides the same computation",
        "ST25": "F-seq forgetting SB1 0.2167, SB2 0.1750 (n = 2), 0 triggers, no upper bound; a mean < 0.10 is 0.57 x "
                "the smallest",
        "ST26": "COARSE_JUMP needs a 6-step rise >= 145/240 from below T = 0.20 (measured at most 0.3125, SB2 A-seq; "
                "F-seq 0.1083; SB1 12-step 0.4542): 1.93 x; NEVER needs no Acq2 >= 0.80 in 120 steps (largest 48, SB1 "
                "54): 2.50 x; n = 2, 0 triggers, no upper bound",
        "rules_unchanged": "original message part A item 5: the rules are not changed for these estimates"},
         "原 5;裁决 2")
    seg = d["segments"]
    setf(f, d, ["segments", "T"],
         "GPU trial, seed 909, not part of the formal run, not counted in H, limit 0.5 h, memory line 0.80 x total; "
         "the 7 trained parts that check (F stage 1, F-seq, F-rep4, F-rep1, F-cons stage 3, A stage 1, A stage 2) "
         "coarse-check at 6 and 12 and are forced to per-step target-batch checks at 7-11 (ruling item 5 d; memory "
         "and seconds of both kinds recorded); Z coarse-checks at 6 and 12; F stage 1 12 steps (forced save + full "
         "DEV evaluation); E1 rerun without checks; F-seq, F-rep4, F-rep1 stage 2 and Z 12 steps each from the "
         "reloaded stage-1 checkpoint; F-seq trial end forced save + full DEV evaluation; F-cons stage 3 12 steps; A "
         "stage 1 (forced save + full DEV evaluation) and A stage 2 12 steps each; RAG DEV evaluation; TEST code path "
         "on the reloaded F-seq trial end with DEV files", "原 6;裁决 5 d")
    setf(f, d, ["segments", "1"],
         "steps 1-3: data (CPU) and hashes, L1-L8 DEV (ST1); preflight with one coarse and one per-step check each for "
         "F and A (ST11 with the larger of each kind; ruling item 5 e); N full DEV + TRAIN closed-book (ST2); RAG DEV",
         "原 7;裁决 5 e")
    comp = {
        "constants_seconds": {
            "source": "t_coarse: metrix/sandbox/sb2/results/sb2_result.json, the maximum of the 76 coarse checks; "
                      "t_fine: the same file, the mean of the 152 target-batch checks (also for the other-batch "
                      "scoring); the others: metrix/e2/results/preflight_record.json preflight.measured_seconds (E2 "
                      "formal preflight)",
            "t_F": 0.21046184, "t_A": 0.35336449, "t_coarse": 16.43225, "t_fine": 8.07804, "t_ev": 113.09563,
            "t_load": 5.26229, "t_save": 18.77927, "t_reload": 20.15947, "G": 482.55116},
        "kappa_rag": 2.759685,
        "test_ratio": 1.26,
        "rag_test_ratio": "1.5 x kappa",
        "formula_hours": "[G + n_load*t_load + n_reload*t_reload + n_save*t_save + n_F*t_F + n_A*t_A + "
                         "n_coarse*t_coarse + n_fine*t_fine + n_ev*t_ev + n_rag_dev*kappa*t_ev + n_test*1.26*t_ev + "
                         "n_rag_test*1.5*kappa*t_ev] / 3600; n_fine = per-step checks + other-batch scorings",
        "upper_counts": {"G": 1, "load": 14, "reload": 39, "save": 21, "F": 2160, "A": 840, "coarse": 9,
                         "fine": 2931, "ev": 22, "rag_dev": 1, "test": 22, "rag_test": 1},
        "upper_hours": {"1": 0.254, "2": 1.289, "3": 0.962, "4": 1.515, "5": 1.169, "6": 0.548, "7": 2.231,
                        "8": 0.0, "TEST": 1.12, "total": 9.088},
        "upper_hours_checks_x_1_15": {"1": 0.254, "2": 1.458, "3": 1.084, "4": 1.718, "5": 1.322, "6": 0.609,
                                      "7": 2.515, "8": 0.0, "TEST": 1.12, "total": 10.081},
        "expected_hours": {"1": 0.254, "2": 0.527, "3": 0.331, "4": 0.45, "5": 0.38, "6": 0.216, "7": 0.726,
                           "8": 0.0, "TEST": 1.12, "total": 4.004},
        "expected_basis": "SB2 steps with the E2B rule (+1 other-batch scoring per stage): F stage 1 seeds 707, 808, "
                          "909 switch at 30, s* 75, 67, 65; A stage 1 switch 24, 52; F-seq switch 30, 48; A-seq switch "
                          "30, 48; F-rep1 switch 30, 55; F-rep4 switch 36, 69; F-cons a0 >= T, 12; other stages one "
                          "SB2 run x 3",
        "upper_rule": "U1 (ruling item 4): every training run trains to S_max with a per-step check at every step from "
                      "step 1 (T <= a0 < 0.80 is possible at every stage start) and one other-batch scoring; no "
                      "coarse check; Z 30 steps, 3 coarse checks",
        "H_rule": "smallest multiple of 0.5 h with upper <= 0.875 x H, also with both check times x 1.15 (original "
                  "message part A item 7): 9.088 / 0.875 = 10.386 -> 10.5; with both x 1.15 upper 10.081 h / 0.875 = "
                  "11.521 -> 12.0; H = 12.0 h (Owner limit 12 h; F-rep1 130 not needed, ruling item 4)",
        "margin_hours": {"checks_x_1_15": 0.419, "measured": 1.412},
        "check_time_factor_reaching_the_ST11_bound": 1.213,
        "p1_effect": "inference from SB2: a coarse check as two groups of 240 is about 8.08 + 7.86 = 15.93 s (mixed "
                     "480 mean 15.67 s, max 16.43 s; t_coarse kept at 16.43 s); per-step checks unchanged; at most 21 "
                     "other-batch scorings, 169.6 s = 0.047 h, in the upper bound",
        "trial_hours": 0.442,
        "trial_hours_from_e2_measured": 0.379,
        "script": "metrix/e2b/audit/e2b_ruling_numbers.py",
        "stdout": "metrix/e2b/audit/e2b_ruling_numbers_stdout.txt",
        "disk": {"checkpoints": 25, "gb_each": 6.88, "total_gb": 172.0, "suggestion_gb": 250},
    }
    setf(f, d, ["compute"], comp, "原 7;裁决 1–4")
    setf(f, d, ["gpu", "H_hours"], 12.0, "原 7;裁决 4")
    setf(f, d, ["gpu", "ST11_bound"], "0.875 x H = 10.5 h", "原 7;裁决 4")
    setf(f, d, ["gpu", "H_approval"],
         "Owner, 2026-12-07 (H by the rule of the original message part A item 7, upper bound read as U1, not above 12 "
         "h; ruling item 4), metrix/e2b/tasks/E2B_THREE_IN_ONE_OWNER_MESSAGE.md and "
         "metrix/e2b/tasks/E2B_STOP1_RULING_OWNER_MESSAGE.md", "原 7;裁决 4")
    rv = d["reported_values"]
    for i, item in enumerate(rv):
        for key in ("file", "value", "field"):
            v = item.get(key)
            if isinstance(v, str) and ("metrix/e2/" in v or "t_chk" in v or "240 learned Scores" in v or "q0" in v
                                       or v.startswith("GPU trial parts, memory, seconds,")):
                nv = v.replace("metrix/e2/", "metrix/e2b/")
                nv = nv.replace("GPU trial parts, memory, seconds,",
                                "GPU trial parts, memory, seconds (each part also per check kind: the coarse checks and "
                                "the forced per-step checks at steps 7-11; ruling item 5 d),")
                nv = nv.replace("preflight seconds, t_chk (F, A, max)",
                                "preflight seconds, coarse-check and per-step-check seconds (F, A, max of each)")
                nv = nv.replace("every check (stage, q, Acq1, Acq2, 240 learned Scores), q0, s*",
                                "every check (stage, q, kind: coarse / per-step / other batch; the batch or batches "
                                "scored with their values and per-fact Scores), the switch step, s*")
                if nv != v:
                    setf(f, d, ["reported_values", i, key], nv, "原 1、10;裁决 1")


def manifest(fname, d):
    common_meta(fname, d)


# =============================================================================================== item 8 list
CATS = {
    "间隔": r"每 *1?2 步|每 3 步|每 6 步|粗检|细检|逐步|检查步|q ∈|q0|interval|schedule|第 6、12|第 12、24|coarse|fine",
    "门槛": r"0\.50|120/240|转入|转逐步|fine_threshold|threshold",
    "超调": r"超调|OVERSHOOT|τ_OS|overshoot|204/240|216/240",
    "上限": r"S_max|步数上限",
    "耗时": r"t_chk|t_coarse|t_fine|耗时|seconds",
    "计数": r"n_chk|n_coarse|n_fine|上限估算|预期值|upper|expected|H = |H_|9\.625|11\.0 小时|8\.487|4\.592",
    "另一批": r"终点检查|Acq1 与 Acq2|480 个 learned|两批|240 条 learned|end-point check|both batch",
}
SECTION_REASON = {
    "S": "改:第 S 节整节替换为实测依据(原消息 A 第 4 项;裁决 A 第 2、3 项)",
    "1": "改(Non-claims 中的规则;加披露)或不改(与检查无关)",
    "2.": "不改:数据生成与批,与检查无关(数据相同,原消息 A 第 9 项)",
    "3.": "不改:泄漏契约,与检查无关",
    "4.": "不改:损伤评测集,与检查无关",
    "5.1": "不改:checkpoint 只在第 6.3 节规定之处保存,规定之处已在第 6.3 节改",
    "5.2": "改:S_max(原消息 A 第 3 项;裁决 A 第 3 项)与 S_max 和检查步的关系(裁决 A 第 5 项 a)",
    "5.3": "不改:数据流;第 60、120、240 步等是取到次数的举例,不是上限",
    "6.1": "改:三种打分(P1;裁决 A 第 1 项)",
    "6.2": "改:整节替换(原消息 A 第 1 项;T 按裁决 A 第 2 项);a_0 的来源不变",
    "6.3": "改:s*、NEVER、COARSE_JUMP、REACHED(原消息 A 第 2 项;裁决 A 第 5 项 a、b);第 6 条不改(只用检查值判定)",
    "7.": "改:E1(原消息 A 第 6 项;裁决 A 第 5 项 d);E2–E4 不改",
    "8.": "改:Z 的检查步与依据(原消息 A 第 6 项;裁决 A 第 1、5 项 c);条件 (i)(ii) 的判定内容不改",
    "9.": "改:完整评测的时机加上第 6.3 节第 3 条(COARSE_JUMP 照常评测,裁决 A 第 5 项 b);其余不改",
    "10.": "改(10.2 的 OVERSHOOT → COARSE_JUMP)或不改(指标与匹配不变,原消息 A 第 9 项)",
    "11.1": "不改",
    "11.2": "改:ST7、ST11 的 H 与预检的检查耗时;ST23、ST26 的 OVERSHOOT → COARSE_JUMP;ST25 的文字不改(终点检查按第 6.1 节有两批的值,裁决 A 第 1 项)",
    "11.3": "改:NOT_REACHED 的含义中 OVERSHOOT → COARSE_JUMP;第 11.4 节新加(原消息 A 第 5 项)",
    "12.": "改:记录内容、段 T 的检查、预检的检查耗时(裁决 A 第 1 项、第 5 项 d、e);段 2–8 的顺序不改",
    "13.": "改:整节替换(原消息 A 第 7 项;裁决 A 第 1–4 项)",
    "14.": "改:逐单位值中的检查 Score;其余沿用",
    "15.": "改:整节替换(原消息 A 第 10 项)",
    "16.": "改:审查、冻结与实现按 E2B 的消息(原消息 A 第 10 项;文件头 Task ID 的同步)",
    "17.": "改:整节替换(原消息 A 第 10 项)",
    "head": "改:文件头(原消息 A 第 10 项)",
}


NOCHANGE_REASON = {  # rows the content edits do not touch: why they stay (the section's own reason is for its edited rows)
    "head": "不改:与检查无关的文件头字段",
    "1": "不改:问题与范围的叙述,不含检查规则(Non-claims 中的规则一句与披露已改)",
    "2.": "不改:数据生成与批,与检查无关(数据相同,原消息 A 第 9 项)",
    "2.3": "不改:数据生成与批,与检查无关(数据相同,原消息 A 第 9 项)",
    "5.3": "不改:数据流;第 60、120、240 步等是取到次数的举例,不是上限",
    "6.1": "不改:节标题(本节条文在下一行替换)",
    "8": "不改:RAG 的检索库与撰写时的检索统计,与检查无关",
    "10.3": "不改:学习量匹配(≤ 0.05)不变(原消息 A 第 2 项 d)",
    "11.2": "不改:ST25 的定义不变(终点检查按第 6.1 节有两批的值,裁决 A 第 1 项)",
    "11.3": "不改:最终状态的组合规则,与检查无关",
}


EXTRA_LINES = {  # lines about checks in general that no keyword above catches: listed with the reason they stay
    152: "不改:检查与评测的精度与执行方式沿用 v1b;三种打分都按此执行(第 6.1 节)",
    156: "不改:保存之处由第 6.3 节规定(第 1 条 s*、第 3 条 COARSE_JUMP),该节已改",
    187: "不改:节标题",
    211: "不改:只用检查值判定;粗检与逐步检查都给出检查值",
    219: "不改:共用与检查方式无关",
    220: "不改:检查不改变参数、优化器状态与随机流,逐步检查同样(实现中由原消息 C 第 4 项 (4) 的测试核对)",
    244: "不改:不可比较做法(含 COARSE_JUMP)的 checkpoint 不列入,规则不变",
    281: "不改:GPU 秒数含该阶段的全部检查(两种检查与另一批的打分)",
    297: "不改:停止判定只用检查值 a_q(粗检与逐步检查都给出 a)",
    349: "不改:选择冻结记录的内容;停止步与检查值按第 6 节",
    # added after code-reviewer round 1 (MAJOR-1: the list missed these lines)
    242: "第 9 节完整评测的时机:按第 1 部分的改动(COARSE_JUMP 的停止处也做完整评测)",
    316: "不改:ST20 的定义不变;「E1 不相等」的核对内容由第 7 节规定(E1 覆盖逐步检查,第 7 节已改)",
    380: "第 13 节段 T 的估计(检查次数与小时数):按第 1 部分的改动(整节替换)",
    381: "第 13 节磁盘(checkpoint 个数):按第 1 部分的改动(整节替换);个数不变(COARSE_JUMP 的保存取代 s* 的保存,每个阶段至多一个)",
}


EXTRA_LINES_CAT = {  # lines of the categories above that no keyword catches, with their category (data-auditor round 2)
    24: "另一批",  # 第 S 节:F-seq 阶段 2 首次到达时的 Acq1(读另一批的检查值)
    25: "另一批",  # 第 S 节:阶段 1 终点的 Acq2(读另一批的检查值)
    193: "间隔",  # 第 6.2 节标题「检查间隔」
    **{n: "计数" for n in (365, 367, 368, 369, 370, 371, 372, 373, 374, 375)},  # 第 13 节估算表的表头与分段行
}


def section_of(lines, n):
    sec = "head"
    for i in range(n):
        m = re.match(r"^#{2,3} (S|[0-9]+(?:\.[0-9]+)?)[. ]", lines[i])
        if m:
            sec = m.group(1)
    return sec


def reason_for(sec):
    if sec in SECTION_REASON:
        return SECTION_REASON[sec]
    for k in (sec.split(".")[0] + ".", sec.split(".")[0]):
        if k in SECTION_REASON:
            return SECTION_REASON[k]
    return "?"


def inventory(spans):
    rows = []
    for n, line in enumerate(LINES, 1):
        cats = [c for c, pat in CATS.items() if re.search(pat, line)]
        if not cats and n in EXTRA_LINES:
            cats = ["检查(其它)"]
        if not cats and n in EXTRA_LINES_CAT:
            cats = [EXTRA_LINES_CAT[n]]
        if not cats:
            continue
        start = sum(len(x) + 1 for x in LINES[:n - 1])
        end = start + len(line)
        hit = [s for s in spans if s[0] < end + 1 and s[1] > start]
        sec = section_of(LINES, n)
        changed = "改(%s)" % "; ".join(sorted(set(h[3] for h in hit))) if hit else "不改"
        reason = reason_for(sec) if hit else EXTRA_LINES.get(n) or NOCHANGE_REASON.get(
            sec, "不改:关键词误中,与检查间隔、门槛、超调、上限、耗时、计数无关")
        rows.append((n, sec, "、".join(cats), changed, reason, line[:90].replace("|", "\\|")))
    return rows


JSON_REASON = {
    "stages": "S_max:改(原消息 A 第 3 项;裁决 A 第 3 项);stop、target、start 不改(第一次检查到 a ≥ 0.80 即停,含 COARSE_JUMP)",
    "acquisition_check": "改:内容、间隔、门槛、规则、a0(原消息 A 第 1、2 项;裁决 A 第 1、2、5 项);overshoot_tolerance 删除;target、stop_level、decisions_use 不改",
    "training_contract": "checkpoint 改(COARSE_JUMP);其余不改",
    "arm_status": "early_end 改(COARSE_JUMP);其余不改",
    "sharing": "E1 改(覆盖逐步检查);E2–E4、rule、basis 不改",
    "references": "Z:checks、check_kind、basis 改;conditions 的判定内容不改(原消息 A 第 6 项);N、RAG 不改",
    "metrics": "status_words.NOT_REACHED 改(COARSE_JUMP);指标、匹配、比较不改(原消息 A 第 9 项)",
    "stop_codes": "ST7、ST11、ST23、ST26 改;trigger_estimates 新加(原消息 A 第 5 项);ST25 不改(终点检查有两批的值);其余不改",
    "segments": "T、1 改(裁决 A 第 5 项 d、e);2–8、TEST、push 不改",
    "compute": "整项替换(原消息 A 第 7 项;裁决 A 第 1–4 项)",
    "gpu": "H_hours、ST11_bound、H_approval 改;device 不改",
    "reported_values": "路径改为 metrix/e2b/;预检与运行记录的检查字段改(两种检查;P1);其余不改",
    "evaluation": "不改:完整评测在每个 a ≥ 0.80 的停止处(REACHED 与 COARSE_JUMP)",
}


CATS_JSON = {  # the JSON files are in English: the same categories, matched on the field path and the old and new values
    "间隔": r"\bchecks?\b|per-step|coarse|fine_interval|interval|schedule|every \d+ steps|checks \d",
    "门槛": r"threshold|\bT = |switch",
    "超调": r"overshoot|OVERSHOOT|tau_OS|COARSE_JUMP",
    "上限": r"S_max|\bcaps?\b",
    "耗时": r"seconds|t_chk|t_coarse|t_fine|\bt_",
    "计数": r"counts|hours|H_|\bH = |upper|expected|margin|ST7|ST11",
    "另一批": r"end-point|both batch|other batch|Acq1 and Acq2|240 learned",
}


EXTRA_FIELDS = {  # fields no keyword above catches, listed with their reason (code-reviewer round 1, MAJOR-1)
    "evaluation.when": "不改:完整评测在每个 a ≥ 0.80 的停止处;COARSE_JUMP 也是 a ≥ 0.80 的停止(第 6.3 节第 3 条),文字已覆盖",
    "stop_codes.ST20": "不改:ST20 的定义不变;E1 的核对内容按第 7 节(覆盖逐步检查;sharing.E1 已改)",
    "compute.disk": "不改:checkpoint 个数不变(COARSE_JUMP 的保存取代 s* 的保存,每个阶段至多一个;第 13 节磁盘一条)",
    "compute.kappa_rag": "不改:RAG 评测的耗时倍数,与检查无关(第 13 节)",
    "compute.test_ratio": "不改:TEST 评测的耗时倍数,与检查无关(第 13 节)",
    "compute.rag_test_ratio": "不改:RAG TEST 评测的耗时倍数,与检查无关(第 13 节)",
}


def extra_field(path):
    for k in EXTRA_FIELDS:
        if path == k or path.startswith(k + "."):
            return k
    return None


def json_inventory(old, new):
    """Every leaf field of the old or the new JSON whose path or value falls into a category, or listed in EXTRA_FIELDS;
    new-only fields too."""
    rows = []

    def leaf(o):
        return json.dumps(o, ensure_ascii=False) if not isinstance(o, str) else o

    def walk(o, n, path):
        if isinstance(o, dict) or isinstance(n, dict):
            if (not isinstance(o, dict) and o != "<absent>") or (not isinstance(n, dict) and n != "<removed>"):
                row(o, n, path)  # a single value becomes an object (or back): the field itself (data-auditor round 2)
            od = o if isinstance(o, dict) else {}
            nd = n if isinstance(n, dict) else {}
            for k in list(od) + [k for k in nd if k not in od]:
                walk(od.get(k, "<absent>"), nd.get(k, "<removed>") if k in od or k in nd else "<removed>", path + [str(k)])
            return
        if isinstance(o, list) and isinstance(n, list) and not all(isinstance(x, (int, float)) for x in o + n):
            for i in range(max(len(o), len(n))):
                walk(o[i] if i < len(o) else "<absent>", n[i] if i < len(n) else "<removed>", path + [str(i)])
            return
        row(o, n, path)

    def row(o, n, path):
        text = ".".join(path) + " " + leaf(o) + " " + leaf(n)
        cats = [c for c, pat in CATS_JSON.items() if re.search(pat, text)]
        xf = extra_field(".".join(path))
        if not cats and xf:
            cats = ["检查(其它)"]
        if not cats:
            return
        if o == "<absent>":
            ch = "新加"
        elif n == "<removed>":
            ch = "删除"
        else:
            ch = "改" if o != n else "不改"
        top = path[0]
        reason = JSON_REASON.get(top, "不改:与检查、上限、耗时、计数无关(元数据或数据)") if ch != "不改" or top in JSON_REASON \
            else "不改:关键词误中或与检查无关(元数据或数据)"
        if xf and ch == "不改":
            reason = EXTRA_FIELDS[xf]
        rows.append((".".join(path), "、".join(cats), ch, reason))
    walk(old, new, [])
    return rows


# =============================================================================================== main
def main():
    force = "--force" in sys.argv
    targets = [OUT / v for v in FILES.values()] + [CHANGES]
    if not force and any(p.exists() for p in targets):
        sys.exit("refusing to overwrite existing E2B files (use --force)")
    proto, spans, renamed = build_protocol()
    recs = rename_records(renamed)
    (OUT / "METRIX_E2B_PROTOCOL.md").write_text(proto, encoding="utf-8")
    olds, news = {}, {}
    for src in ("DATA_MANIFEST.json", "SPLIT_MANIFEST.json", "DAMAGE_MANIFEST.json", "ARM_SPACE.json"):
        raw = blob(src)
        d = json.loads(raw)
        olds[src] = json.loads(raw)
        if src == "ARM_SPACE.json":
            arm_space(d)
        else:
            manifest(src, d)
        news[src] = d
        (OUT / src).write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    # format check: the E2 files are json.dumps(indent=1, ensure_ascii=False) + newline
    for src in olds:
        if json.dumps(olds[src], ensure_ascii=False, indent=1) + "\n" != blob(src):
            print("NOTE: %s at the E2 freeze commit is not in the json.dumps(indent=1) format" % src)
    kept = kept_e2(proto)
    write_changes(spans, recs, kept, olds, news)
    print("protocol: %d edits, %d renamed line fragments, %d kept 'E2' words; JSON: %d field changes"
          % (len(spans), len(recs), len(kept), len(JSON_CHANGES)))
    for n, frag in kept:
        print("  kept E2 at line %d: ...%s..." % (n, frag))
    print("RESULT: DONE")


def fence(t):
    return "```text\n" + t + "\n```"


def write_changes(spans, recs, kept, olds, news):
    out = ["# METRIX-E2B:被替换的原句与替换后的条文", "",
           "出处:`metrix/e2b/tasks/E2B_THREE_IN_ONE_OWNER_MESSAGE.md`(原消息)A 部分,经 "
           "`metrix/e2b/tasks/E2B_STOP1_RULING_OWNER_MESSAGE.md`(裁决消息)A 部分修改。本文件由 "
           "`metrix/e2b/audit/e2b_protocol_apply.py` 在写出 E2B 的协议与四个 JSON 的同时生成(stdout "
           "`metrix/e2b/audit/e2b_protocol_apply_stdout.txt`)。原文取自 METRIX-E2 冻结提交 "
           "`5d9cd85cc5c48da42571060f4b583b65f3584b1f` 下的 `metrix/e2/` 五个文件(`git cat-file`)。第 1 部分的每一处原句在 E2 "
           "协议中恰好出现一次,互不重叠;第 2 部分的改名只作用于第 1 部分以外的文字。没有列出的条文没有改动。",
           "", "项目编号:「原 n」= 原消息 A 部分第 n 项;「裁决 n」= 裁决消息 A 部分第 n 项(裁决 5 的字母为停点 1 报告第 6 节的读法)。",
           "", "## 1. 协议的内容改动(%d 处)" % len(spans), ""]
    for k, (s, e, items, where, old, new) in enumerate(spans, 1):
        line = ORIG.count("\n", 0, s) + 1
        out += ["### 1.%d %s(%s;E2 协议第 %d 行起)" % (k, where, items, line), "", "被替换的原句:", "", fence(old), "",
                "替换后的条文:", "", fence(new), ""]
    out += ["## 2. 协议的改名(裁决 5 g;原消息 A 部分开头:「只把名称 E2 换成 E2B、路径换成 metrix/e2b/」)", "",
            "规则(按此顺序,只作用于第 1 部分以外的文字):",
            "", "1. 标签 `metrix-e2-frozen` → `metrix-e2b-frozen`;原文中的 `metrix/e2/` → `metrix/e2b/`(协议文件名同步);",
            "2. 然后把指向 METRIX-E2 已有文件的相对路径写全:" + "、".join("`%s` → `%s`" % (a, b) for a, b in RENAME_PATHS[3:]) + ";",
            "3. 作为词的 `E2`(实验名;含 `METRIX-E2`)→ `E2B`;",
            "4. 恢复为 `E2`:数据标识(“E2 数据”“E2 字符串”“E2 的 640 个字符串”“E2 facts”“E2 unread fact”“E2 的 320 条”)与第 7 节相等性核对的名称 "
            "E2(“(E2)每次重载”“第 7 节 E2、E3”“核对 E2)”“相等性核对 E2 或 E3”等)。不作为词的 `E2`(fact_id 前缀 `E2-`、purpose "
            "`e2:…`、`E2_…` 文件名)不变。", "",
            "逐行(E2 协议的行号;只列被改名改动的行片段):", "", "| 行 | 原文 | 改名后 |", "|---|---|---|"]
    for n, a, b in recs:
        out.append("| %d | %s | %s |" % (n, a.replace("|", "\\|"), b.replace("|", "\\|")))
    out += ["", "改名之后协议中仍作为词出现的 `E2`(共 %d 处;都属于规则 4 或 METRIX-E2 自身的引文,例如第 1 节方向依据所引的 "
            "「E2 起，…」):" % len(kept), ""]
    for n, frag in kept:
        out.append("- 第 %d 行:…%s…" % (n, frag.replace("`", "'")))
    out += ["", "## 3. 四个 JSON(%d 处字段改动)" % len(JSON_CHANGES), "",
            "DATA_MANIFEST.json、SPLIT_MANIFEST.json、DAMAGE_MANIFEST.json 只改元数据(protocol、version、status、frozen、origin);"
            "数据内容、参考哈希、数据描述中的 “E2”(数据标识,裁决 5 g)都不改。ARM_SPACE.json 另改下列与第 5、6、8、11、12、13 节"
            "同步的字段。", ""]
    for fname, field, old, new, items in JSON_CHANGES:
        out += ["### %s `%s`(%s)" % (fname, field, items), "", "原值:", "",
                fence(json.dumps(old, ensure_ascii=False, indent=1)), "", "新值:", "",
                fence(json.dumps(new, ensure_ascii=False, indent=1)), ""]
    out += ["## 4. `metrix/CLAUDE.md` 第 12 节第 4 条的清单(原消息 A 第 8 项)", "",
            "列出 E2 冻结协议与四个 JSON 中「检查间隔、转逐步门槛、超调、步数上限、检查耗时、估算计数」与「读另一批的检查值」"
            "出现的全部位置(按关键词匹配,偏多:含不相关的同形字符串;另加关键词没有匹配、但关于检查的执行、保存与记录的 %d 行,"
            "类别记为「检查(其它)」;以及关键词没有匹配、但属于上述类别的 %d 行(data-auditor 第 2 轮:E2 协议第 24、25 行读另一批的"
            "检查值,第 193 行第 6.2 节标题「检查间隔」,第 365、367–375 行第 13 节估算表的表头与分段行),类别按所属类别),"
            "逐一写明改或不改及理由。「改」后的括号为第 1 部分中覆盖该行的"
            "改动;理由按所在的节。" % (len(EXTRA_LINES), len(EXTRA_LINES_CAT)), "", "### 4.1 协议(E2 冻结协议的行号)", "",
            "| 行 | 节 | 类别 | 改或不改 | 理由 | 原文(前 90 字) |", "|---|---|---|---|---|---|"]
    for n, sec, cats, changed, reason, text in inventory(spans):
        out.append("| %d | %s | %s | %s | %s | %s |" % (n, sec, cats, changed, reason, text))
    out += ["", "说明:段 T 的试跑、预检、停止码表、终止前核对的清单分别在第 12 节(段 T、段 1 第 2 步)、第 11.2 节与第 14 节"
            "(沿用 v1b 第 14 节的终止前核对;报告清单为 `ARM_SPACE.json: reported_values`),逐处见上表与第 1 部分。", "",
            "### 4.2 四个 JSON(字段)", "", "按同样的类别匹配字段路径与新旧值;另加关键词没有匹配、但与检查的结果或估算有关的 %d 个字段"
            "(及其子字段;类别记为「检查(其它)」)。字段的值由单个值改为对象时(`acquisition_check.fine_threshold`),该字段本身"
            "另列一行(标「改」),其子字段列为「新加」(data-auditor 第 2 轮)。" % len(EXTRA_FIELDS), "",
            "| 文件 | 字段 | 类别 | 改或不改 | 理由 |", "|---|---|---|---|---|"]
    for src in olds:
        for field, cats, ch, reason in json_inventory(olds[src], news[src]):
            out.append("| %s | `%s` | %s | %s | %s |" % (src, field, cats, ch, reason))
    out.append("")
    CHANGES.parent.mkdir(parents=True, exist_ok=True)
    CHANGES.write_text("\n".join(out), encoding="utf-8")


if __name__ == "__main__":
    main()
