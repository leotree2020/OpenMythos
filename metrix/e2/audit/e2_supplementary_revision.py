#!/usr/bin/env python3
"""Applies the supplementary revision of the METRIX-E2 protocol (Owner message
metrix/e2/tasks/E2_STOP1_RULING_OWNER_MESSAGE.md, part A items 1-3) to the protocol and the four JSON files, and
appends part 4 of metrix/e2/reports/REVISION_CHANGES.md (each replaced original and the full replacement).

Every protocol original must occur exactly once in the current file (checked on the text before any replacement,
and again on the text at the moment it is replaced); every JSON leaf must hold the stated original value. All
checks run before anything is written (code-reviewer round-2 MINOR RV-CR2-m4: no partial write).
Run from the repository root:  python3 -I metrix/e2/audit/e2_supplementary_revision.py
"""
import json
import pathlib
import sys

E2 = pathlib.Path("metrix/e2")
PROTO = E2 / "METRIX_E2_PROTOCOL.md"
CHANGES = E2 / "reports/REVISION_CHANGES.md"
RULING = "`tasks/E2_STOP1_RULING_OWNER_MESSAGE.md`"
PART4 = "## 4. 停点 1 的裁决之后的补充修订"

# ---------------------------------------------------------------- protocol (label, ruling item, original, new)
P = []

P.append(("文件头 状态", "A 部分第 3 项(状态字段保持冻结所需的写法,冻结完成后即与事实相符)",
"| 状态 | **PROTOCOL_FROZEN**(Owner 批准,2026-12-06 JST(发出消息即批准);收到批准的时间 2026-12-06 15:58:33 JST(06:58:33 UTC);原文 `tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md`。条件:A 部分的修订完成,且 B 部分的审查(code-reviewer 与 data-auditor 各最多 2 轮)之后没有 BLOCKER(同一记录 B 部分第 2、3 项)。冻结提交的完整 hash 与该提交下本文件、四个 JSON 的 sha256 写在同目录的 `PROTOCOL_FROZEN` 文件;标签 `metrix-e2-frozen` 指向冻结提交,由 Owner 推送) |",
"| 状态 | **PROTOCOL_FROZEN**(Owner 批准,2026-12-06 JST(发出消息即批准):修订与冻结见 `tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md`(收到 2026-12-06 15:58:33 JST(06:58:33 UTC));停点 1 的裁决、补充修订与冻结见 `tasks/E2_STOP1_RULING_OWNER_MESSAGE.md`(收到 2026-12-06 16:45:42 JST(07:45:42 UTC))。条件:补充修订(后一记录 A 部分)完成,且其后的审查(data-auditor 与 code-reviewer 各 1 轮;结论有 BLOCKER 而它只是协议与 JSON 之间的同步遗漏、报告清单缺项、文字与数字不一致时,修正后由提出它的一方确认 1 轮并通过)之后没有 BLOCKER(后一记录 B 部分第 1–3 项);前一记录的条件(第 2 轮审查之后没有 BLOCKER)没有满足(停点 1,第 17 节)。冻结提交的完整 hash 与该提交下本文件、四个 JSON 的 sha256 写在同目录的 `PROTOCOL_FROZEN` 文件;标签 `metrix-e2-frozen` 指向冻结提交,由 Owner 推送) |"))

P.append(("第 3 节表 L6 一行", "A 部分第 2 项(第 3 节 L6 一行涉及 D1 TEST 之处)",
"| L6 | 不变,比较对象为 E2 的 `general_dev.jsonl`、`general_test.jsonl`、`d2_dev.jsonl`、`d2_test.jsonl` | 0 | D2 DEV 0;D1 DEV 0(修订时,`audit/e2_rev_d1dev_check_stdout.txt`;第 12 节第 1 步重算) |",
"| L6 | 不变,比较对象为 E2 的 `general_dev.jsonl`、`general_test.jsonl`、`d2_dev.jsonl`、`d2_test.jsonl`;D1 TEST:生成时在排除触发 L8 的窗口之后排除触发 L6 的窗口(第 4.2 节),TEST 计数在保留的窗口上计算,须为 0(Executor 与 data-auditor 各自计算,两者一致;否则 ST10) | 0 | D2 DEV 0;D1 DEV 0(修订时,`audit/e2_rev_d1dev_check_stdout.txt`;第 12 节第 1 步重算) |"))

P.append(("第 3 节表 L8 一行", "A 部分第 2 项(第 3 节 L8 一行涉及 D1 TEST 之处)",
"| L8 | 以 E2 的 640 个字符串为对象(规则不变),比较对象为 E2 的四个损伤评测集 | 0 | D2 DEV 0;D1 DEV 0(修订时,640 个 E2 字符串,`audit/e2_rev_d1dev_check_stdout.txt`;第 12 节第 1 步重算) |",
"| L8 | 以 E2 的 640 个字符串为对象(规则不变),比较对象为 E2 的四个损伤评测集;D1 TEST:生成时先排除触发 L8 的窗口(第 4.2 节),TEST 计数在保留的窗口上计算,须为 0(Executor 与 data-auditor 各自计算,两者一致;否则 ST10) | 0 | D2 DEV 0;D1 DEV 0(修订时,640 个 E2 字符串,`audit/e2_rev_d1dev_check_stdout.txt`;第 12 节第 1 步重算) |"))

P.append(("第 4.2 节“需要排除的条目”一句", "A 部分第 2 项(第 4.2 节「需要排除的条目」一句)",
"需要排除的条目:D2 DEV 排除 v1(= v1b)DEV 用过的条目;D2 TEST 排除 Pilot、v1b 的 TEST 与 DEV 中出现过的全部条目;D1 TEST 只取从未用过的行(第 125–199 行,与 Pilot、v1b 的 TEST 与 DEV 都不相交,第 10 步核对)。",
"需要排除的条目:D2 DEV 排除 v1(= v1b)DEV 用过的条目;D2 TEST 排除 Pilot、v1b 的 TEST 与 DEV 中出现过的全部条目;D1 TEST 只取从未用过的行(第 125–199 行,与 Pilot、v1b 的 TEST 与 DEV 都不相交,第 10 步核对),在这些行的窗口中依次排除触发 L8(640 个 E2 字符串)的窗口、触发 L6 的窗口,保留其余全部,不重抽、不补充(Owner 2026-12-06 停点 1 的裁决,`tasks/E2_STOP1_RULING_OWNER_MESSAGE.md` A 部分第 2 项)。"))

P.append(("第 4.2 节表 D1 TEST 一行", "A 部分第 2 项(第 4.2 节 D1 TEST 一行)",
"| D1 TEST `general_test.jsonl` | 同上。`split == \"test\"` 每个领域 200 行:第 0–24 行为 Pilot TEST;v1b TEST 为第 25 行起保留的前 100 个窗口(没有排除时即第 25–124 行);第 125–199 行(每个领域 75 行)从未被任何 TEST 或 DEV 使用 | 第 10 步先按 v1 第 7.2 节的规则重新生成 v1b 的 `general_test.jsonl`(用 V1 字符串、锚文本与 V1 DEV 窗口),其 SHA-256 必须等于 `cbbc5b56…`(否则 ST10),得到 v1b TEST 用过的行;核对 E2 D1 TEST 的行(第 125–199 行)与这些行不相交(相交 → ST10)。然后每个领域,第 125–199 行按文件顺序**全部使用**,窗口同 v1,不排除、不抽取(Review Gate 2026-12-06,修订第 4 项);E2 的 L6、L8 的 TEST 部分按第 3 节计算(超限 → ST10) | 每个领域 75,共 300 |",
"| D1 TEST `general_test.jsonl` | 同上。`split == \"test\"` 每个领域 200 行:第 0–24 行为 Pilot TEST;v1b TEST 为第 25 行起保留的前 100 个窗口(没有排除时即第 25–124 行);第 125–199 行(每个领域 75 行)从未被任何 TEST 或 DEV 使用 | 第 10 步先按 v1 第 7.2 节的规则重新生成 v1b 的 `general_test.jsonl`(用 V1 字符串、锚文本与 V1 DEV 窗口),其 SHA-256 必须等于 `cbbc5b56…`(否则 ST10),得到 v1b TEST 用过的行;核对 E2 D1 TEST 的行(第 125–199 行)与这些行不相交(相交 → ST10)。然后每个领域,第 125–199 行按文件顺序取窗口,窗口同 v1;依次排除触发 L8(640 个 E2 字符串)的窗口、触发 L6 的窗口,保留其余全部;不重抽、不补充(Owner 2026-12-06 停点 1 的裁决 A 部分第 2 项;取代修订第 4 项的「全部使用、不排除」)。记录每个领域的排除数与被排除行的位置(`results/st10_record.json`)。任一领域保留的窗口数 < 60 → ST10。保留的窗口上 E2 的 L6、L8 的 TEST 计数须为 0(第 3 节;Executor 与 data-auditor 各自计算,两者一致;不为 0 或不一致 → ST10)。D1 的各项数值在保留的窗口上按原公式(第 4.1 节)计算,报告中写明每个领域的窗口数 | 每个领域 60 至 75,共 240 至 300(保留的窗口;< 60 → ST10) |"))

P.append(("第 4.2 节“规模”一段中 D1 TEST 一句", "A 部分第 2 项(其余写「共 300」之处)",
"D1 TEST 只剩每个领域 75 行没有用过,全部使用(每个领域 75,共 300;v1b 为 100)。",
"D1 TEST 只剩每个领域 75 行没有用过,依次排除触发 L8、L6 的窗口后保留其余全部(每个领域 60 至 75,共 240 至 300;v1b 为 100;任一领域 < 60 → ST10)。"))

P.append(("第 11.2 节 ST10", "A 部分第 2 项(第 11.2 节 ST10 中「窗口数不是 75」)",
"- ST10:范围为本协议第 3、4 节的 TEST 部分:L3a–L5、L6、L8 的 TEST 部分超限或两份计算不一致;D1 TEST 某个领域的窗口数不是 75,D2 TEST 不足 700;重新生成的 v1b TEST 文件的哈希不等于 v1b 的记录;E2 D1 TEST 的行(第 125–199 行)与 v1b TEST 用过的行相交。",
"- ST10:范围为本协议第 3、4 节的 TEST 部分:L3a–L5、L6、L8 的 TEST 部分超限或两份计算不一致(D1 TEST 的 L6、L8 在保留的窗口上计算,须为 0);D1 TEST 某个领域保留的窗口数 < 60(第 4.2 节),D2 TEST 不足 700;重新生成的 v1b TEST 文件的哈希不等于 v1b 的记录;E2 D1 TEST 的行(第 125–199 行)与 v1b TEST 用过的行相交。"))

P.append(("第 13 节“耗时常数”一条中 TEST 的 D1 窗口数", "A 部分第 2 项(其余写「共 300」之处)",
"TEST 的 D1 为 300 个窗口、D2 700 题。",
"TEST 的 D1 为每个领域 60 至 75、共 240 至 300 个窗口(第 4.2 节),D2 700 题。"))

P.append(("第 15 节表后一段“其余数值都已给出”一句中损伤评测集规模的分句", "A 部分第 2 项(其余写「共 300」之处)",
"损伤评测集的规模(D1 DEV 400、D1 TEST 300、D2 DEV 700、D2 TEST 700)",
"损伤评测集的规模(D1 DEV 400、D1 TEST 每个领域 60 至 75、共 240 至 300(保留的窗口;< 60 → ST10)、D2 DEV 700、D2 TEST 700)"))

LAST_ROW = "| e2 | 同上 | 同上 | 文件头、本节;四个 JSON 的 version、status、frozen | 冻结:协议状态 PROTOCOL_FROZEN(Owner 批准,发出消息即批准;条件:修订完成,且审查第 2 轮之后没有 BLOCKER);冻结提交下本文件与四个 JSON 的 sha256 写在 `PROTOCOL_FROZEN`;标签 `metrix-e2-frozen` 由 Owner 推送 | `tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md` B 部分 |"
NEW_ROWS = [
"| e2(停点 1) | 2026-12-06 07:38:01 UTC 与 07:39:43 UTC(两个提交的提交时间) | `06447e6e43bcdf9a84c380adb80a6c912bc68838`(审查过的树 `86368d64…` 加第 2 轮审查记录)、`374fff9280f8d2bdf2770ec84aedd356809c34bc`(停点 1 报告);都不是冻结提交 | 本节(只记录,不改条文) | 停点 1:data-auditor 第 2 轮的结论为 BLOCK(`ARM_SPACE.json` 的 `reported_values[8]` 少列 TEST 上的 3 项:RAG 的 unread 准确率、RAG 每问检索到的 4 个库序号、N 的逐 fact CB),按前一记录 B 部分第 2 项不冻结、原样报告、停下(`reports/STOP_POINT_1_REPORT.md`)。上一行的冻结条件(审查第 2 轮之后没有 BLOCKER)没有满足;当时没有 `PROTOCOL_FROZEN`,没有标签,没有开始实现 | `tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md` B 部分第 2 项;`reviews/tree-86368d641184/data-auditor_r2.md` |",
"| e2(补充修订) | 2026-12-06 07:45:42 UTC(收到停点 1 裁决消息的时间;Owner 批准日期 2026-12-06 JST) | 冻结提交(完整 hash 见 `PROTOCOL_FROZEN`) | 文件头(状态);3(L6、L8);4.2;11.2(ST10);13;15;17;`ARM_SPACE.json`(`reported_values[7]`、`[8]`)、`DAMAGE_MANIFEST.json`(`d1.test`、`d1.scale_reason`)、`DATA_MANIFEST.json`(`files.general_test.jsonl.content`);四个 JSON 的 `frozen` | 停点 1 的裁决(Review Gate 2026-12-06;Owner 批准)。1. data-auditor 第 2 轮的 BLOCK:接受;`ARM_SPACE.json` 的 `reported_values[8]`(TEST)加入 N 在 TEST 上的逐 fact CB(T3 用)与 RAG 在 TEST 上的 Acq1、Acq2、unread 准确率、每问检索到的 4 个库序号、逐 fact Score,`reported_values[7]` 加入 TEST 显存前置核对(V1-I35)的结果;协议条文不改。2. D1 TEST 的排除规则(消除 code-reviewer 第 1、2 轮的 MAJOR):每个领域,第 125–199 行按文件顺序取窗口(窗口同 v1),依次排除触发 L8(640 个 E2 字符串)的窗口、触发 L6 的窗口,保留其余全部;不重抽、不补充;记录每个领域的排除数与被排除行的位置;任一领域保留的窗口数 < 60 → ST10;保留的窗口上 L6、L8 的 TEST 计数须为 0(Executor 与 data-auditor 各自计算,两者一致;不为 0 或不一致 → ST10);D1 的各项数值在保留的窗口上按原公式计算,报告中写明每个领域的窗口数。本条取代修订第 4 项中 D1 TEST 的「全部使用、不排除」(第 15 节表后裁决第 1 条与上面“e2”一行中的这几个字是当时的记录,不再适用)。理由:一个次要指标的评测集里有一个窗口命中,不应使主比较族没有结果;排除规则只读文本,在生成 TEST 时确定,不依赖任何模型输出;v1 第 7.2 节对 D1 原本就有同样的排除。这一条的原因在前一记录 A 部分第 4 项(Review Gate 写了「全部使用」,去掉了 v1 原有的排除规则),不是 Executor 的错误。逐项被替换的原句与替换后的条文见 `reports/REVISION_CHANGES.md` 第 4 部分 | `tasks/E2_STOP1_RULING_OWNER_MESSAGE.md` A 部分第 1、2 项 |",
"| e2 | 同上 | 同上 | 本节(只记录,不改条文) | Review Gate 对 RV-CR1-m13 的裁决:阶段 2 的停止值可到 0.90 而匹配容差为 0.05:接受该风险,不改数值;MATCH_FAILED 按协议原样处理(第 10.3 节)。停点 1 报告第 5 节登记的其余 19 条 MINOR 与 3 条参考项:不修(参考项 RV-DA2-o1 所指的 V1-I35 一项,由本裁决 A 部分第 1 项加入 `reported_values[7]`) | `tasks/E2_STOP1_RULING_OWNER_MESSAGE.md` A 部分第 3 项 |",
"| e2 | 同上 | 同上 | 文件头(状态)、本节;四个 JSON 的 `frozen` | 冻结:按停点 1 裁决消息 B 部分第 3 项,取代上面“冻结”一行的条件。条件:补充修订完成,且其后的审查(data-auditor 与 code-reviewer 各 1 轮;结论有 BLOCKER 而它只是协议与 JSON 之间的同步遗漏、报告清单缺项、文字与数字不一致时,修正后由提出它的一方确认 1 轮并通过)之后没有 BLOCKER。冻结提交下本文件与四个 JSON 的 sha256 写在 `PROTOCOL_FROZEN`(批准原文所在文件:前一记录与本记录);标签 `metrix-e2-frozen` 由 Owner 推送 | `tasks/E2_STOP1_RULING_OWNER_MESSAGE.md` B 部分 |",
]
P.append(("第 17 节表:在最后一行之后追加 4 行(原有各行不变)", "A 部分第 2、3 项(理由与裁决写入第 17 节)",
          LAST_ROW, LAST_ROW + "\n" + "\n".join(NEW_ROWS)))

# ---------------------------------------------------------------- JSON leaves (file, path, original, new, ruling item)
FROZEN_OLD = {
    "approval_record": "metrix/e2/tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md (issuing the message is the approval of the revision, the freeze and the implementation)",
    "review_gate": "the one revision, part A items 1-8 of the same record (protocol section 17; reports/REVISION_CHANGES.md)",
    "condition": "revision done and no BLOCKER after the review (code-reviewer and data-auditor, at most 2 rounds each; part B of the same record)",
}
FROZEN_NEW = {
    "approval_record": "metrix/e2/tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md (received 2026-12-06T06:58:33Z; issuing the message is the approval of the revision, the freeze and the implementation) and metrix/e2/tasks/E2_STOP1_RULING_OWNER_MESSAGE.md (received 2026-12-06T07:45:42Z; issuing the message is the approval of the supplementary revision, the freeze and the implementation)",
    "review_gate": "the one revision, part A items 1-8 of the first record, and the stop-point-1 ruling with the supplementary revision, part A items 1-3 of the second record (protocol section 17; reports/REVISION_CHANGES.md parts 1-4)",
    "condition": "supplementary revision done and no BLOCKER after its review (data-auditor and code-reviewer, one round each; a BLOCKER that is only a protocol/JSON sync omission, a missing report-list item or a text/number mismatch is fixed and confirmed by one round of the reviewer that raised it; part B items 1-3 of the second record); the condition of the first record (no BLOCKER after review round 2) was not met (stop point 1, protocol section 17)",
}
J = []
for f in ("DATA_MANIFEST.json", "SPLIT_MANIFEST.json", "DAMAGE_MANIFEST.json", "ARM_SPACE.json"):
    for k in ("approval_record", "review_gate", "condition"):
        J.append((f, ["frozen", k], FROZEN_OLD[k], FROZEN_NEW[k],
                  "A 部分第 3 项(状态字段保持冻结所需的写法,冻结完成后即与事实相符)"))

J.append(("ARM_SPACE.json", ["reported_values", 7, "value"],
"TEST generation: file sha256, v1b TEST regeneration sha256 check, D1/D2 TEST counts and exclusions, L3a-L5, L6, L8 TEST counts (Executor and data-auditor)",
"TEST generation: file sha256, v1b TEST regeneration sha256 check, D1/D2 TEST counts and exclusions (D1 TEST per domain: windows kept, number excluded and the positions of the excluded rows, L8 then L6; fewer than 60 kept in a domain -> ST10), L3a-L5, L6, L8 TEST counts (Executor and data-auditor; D1 TEST on the kept windows, must be 0 and agree, else ST10); TEST memory pre-check (V1-I35) result",
"A 部分第 1 项(`reported_values[7]` 加入 TEST 显存前置核对(V1-I35)的结果);A 部分第 2 项(ARM_SPACE.json 中与 ST10 记录有关的字段)"))

J.append(("ARM_SPACE.json", ["reported_values", 8, "value"],
"TEST: per-model per-fact Scores, per-window NLL, per-item letter scores; R, rho, primary family (a: F-rep4, F-rep1, A-seq - F-seq on R, batch-1 facts; b: F-cons - F-seq on Acq2, batch-2 facts; deltas, 98.75% intervals, per-seed deltas, words or statuses), matching (a only), F-cons R and R(F-cons) - R(F-seq) (report only, 95% interval) with the fixed sentence of protocol 10.2, secondary damage, cost, interference, F-rep1 groups, RAG comparison with the fixed sentence of protocol 10.8, T1, T3, final status",
"TEST: per-model per-fact Scores, per-window NLL, per-item letter scores; N also per-fact CB (T3); RAG on TEST: Acq1, Acq2, unread, per-question retrieved library indices, per-fact Score; D1 on the kept TEST windows with the number of windows per domain; R, rho, primary family (a: F-rep4, F-rep1, A-seq - F-seq on R, batch-1 facts; b: F-cons - F-seq on Acq2, batch-2 facts; deltas, 98.75% intervals, per-seed deltas, words or statuses), matching (a only), F-cons R and R(F-cons) - R(F-seq) (report only, 95% interval) with the fixed sentence of protocol 10.2, secondary damage, cost, interference, F-rep1 groups, RAG comparison with the fixed sentence of protocol 10.8, T1, T3, final status",
"A 部分第 1 项(data-auditor 第 2 轮给出的写法:N 在 TEST 上的逐 fact CB;RAG 在 TEST 上的 Acq1、Acq2、unread 准确率、每问检索到的 4 个库序号、逐 fact Score);A 部分第 2 项(报告中写明每个领域的窗口数)"))

J.append(("DAMAGE_MANIFEST.json", ["d1", "test", "per_domain"], 75,
"60 to 75 (the windows kept after the exclusions, out of the 75 rows at positions 125-199); fewer than 60 kept in a domain -> ST10",
"A 部分第 2 项(DAMAGE_MANIFEST.json 的 d1.test:per_domain 的写法)"))
J.append(("DAMAGE_MANIFEST.json", ["d1", "test", "windows"], 300,
"240 to 300 (the kept windows of the four domains, 60 to 75 each; the number per domain is recorded in results/st10_record.json and stated in the report)",
"A 部分第 2 项(DAMAGE_MANIFEST.json 的 d1.test:windows 的写法)"))
J.append(("DAMAGE_MANIFEST.json", ["d1", "test", "rule"],
"at step 10: regenerate the v1b general_test.jsonl (v1 7.2 rules, V1 strings, anchor, V1 DEV windows) and check its sha256 (ST10); check that no E2 D1 TEST position (125-199) is a v1b TEST row (ST10); then per domain all test-split rows at positions 125-199 in file order, window as v1, all used (no exclusion, no draw; revision item 4); the E2 L6 and L8 TEST parts (protocol 3; over the limit -> ST10); a domain with a number of windows other than 75 -> ST10",
"at step 10: regenerate the v1b general_test.jsonl (v1 7.2 rules, V1 strings, anchor, V1 DEV windows) and check its sha256 (ST10); check that no E2 D1 TEST position (125-199) is a v1b TEST row (ST10); then per domain the test-split rows at positions 125-199 in file order, window as v1; exclude the windows triggering L8 (the 640 E2 strings), then the windows triggering L6; keep all the others (no redraw, no replacement; stop-point-1 ruling part A item 2, replacing the 'all used' of revision item 4); record per domain the number excluded and the positions of the excluded rows (results/st10_record.json); a domain with fewer than 60 kept windows -> ST10; the E2 L6 and L8 TEST counts on the kept windows must be 0, computed by the Executor and by data-auditor separately and equal (protocol 3; else ST10); D1 values on the kept windows by the unchanged formulas (protocol 4.1), the number of windows per domain stated in the report",
"A 部分第 2 项(DAMAGE_MANIFEST.json 的 d1.test:rule 的写法)"))
J.append(("DAMAGE_MANIFEST.json", ["d1", "scale_reason"],
"D1 DEV reuses the v1b 400 windows (100 per domain); only 75 never-used test rows per domain remain, all used for D1 TEST (v1b had 100 per domain)",
"D1 DEV reuses the v1b 400 windows (100 per domain); only 75 never-used test rows per domain remain; D1 TEST keeps their windows except those triggering L8 or L6 (60 to 75 per domain, 240 to 300 in all; fewer than 60 in a domain -> ST10; v1b had 100 per domain)",
"A 部分第 2 项(其余写「共 300」之处:原值写每个领域 75 行全部用于 D1 TEST,即共 300)"))
J.append(("DATA_MANIFEST.json", ["files", "general_test.jsonl", "content"],
"D1 TEST windows: per domain all test-split rows at positions 125-199, all used, 75 per domain, 300 (DAMAGE_MANIFEST.json d1.test; revision item 4)",
"D1 TEST windows: per domain the test-split rows at positions 125-199 in file order, the windows triggering L8 (the 640 E2 strings) and then L6 excluded, all others kept; 60 to 75 per domain, 240 to 300 in all; fewer than 60 in a domain -> ST10 (DAMAGE_MANIFEST.json d1.test; stop-point-1 ruling part A item 2)",
"A 部分第 2 项(DATA_MANIFEST.json 中 general_test.jsonl 的 content)"))

NOT_CHANGED = [
    "协议第 15 节表后裁决第 1 条(「D1 TEST 取第 125–199 行全部使用(修订第 4 项)」)与第 17 节“e2”一行(「D1 TEST 为第 125–199 行全部使用」):记录修订第 4 项当时的裁决,不在 A 部分所列之内;第 17 节新增的“补充修订”一行写明本裁决取代修订第 4 项中 D1 TEST 的「全部使用、不排除」,这两处是当时的记录,不再适用。",
    "协议文件头 Task ID 一行:记录修订(唯一一次)的任务出处,不是状态字段,不在 A 部分所列之内;冻结的批准原文(两个记录)写在“状态”一行与四个 JSON 的 `frozen`。",
    "`SPLIT_MANIFEST.json` 的 `leakage_checks.L6_anchor_ngram.rule`、`L8_fictional_strings_in_damage_sets.rule` 与 `timing`:不在 A 部分所列之内。它们写的是对 E2 的 `general_test.jsonl` 计数,补充修订之后该文件只含保留的窗口(第 4.2 节),与补充修订一致;`timing` 已写明 Executor 与 data-auditor 各自计算、两者须一致(ST10)。本文件只改了它的 `frozen`(状态字段)。",
    "`DAMAGE_MANIFEST.json` 的 `d1.test.pool_positions`([125, 199])与 `d1.free_rows_per_domain.test`(「75 (positions 125-199)…」):写的是可用的行(75 行),不是 D1 TEST 的窗口数,不变。",
    "四个 JSON 的 `frozen.received_utc`、`frozen.received_jst`:前一记录的收到时间,不变;后一记录的收到时间写在 `frozen.approval_record`。",
    "协议条文中 D1 TEST 以外的规则与全部数值(包括 L6、L8 的上限 0、D2 TEST 的规则、H 与算力估计):不变。",
]


def get(d, path):
    for k in path:
        d = d[k]
    return d


def put(d, path, v):
    for k in path[:-1]:
        d = d[k]
    d[path[-1]] = v


def dump(o):
    return json.dumps(o, ensure_ascii=False)


# ---------------------------------------------------------------- all checks before any write
text0 = PROTO.read_text(encoding="utf-8")
changes_text = CHANGES.read_text(encoding="utf-8")
if PART4 in changes_text:
    sys.exit("REVISION_CHANGES.md already has part 4; nothing written")
for label, _, old, _new in P:
    n = text0.count(old)
    if n != 1:
        sys.exit("protocol original occurs %d times (must be 1): %s; nothing written" % (n, label))
text = text0
for label, _, old, new in P:
    assert text.count(old) == 1, label
    text = text.replace(old, new)
docs = {f: json.loads((E2 / f).read_text(encoding="utf-8")) for f in
        ("DATA_MANIFEST.json", "SPLIT_MANIFEST.json", "DAMAGE_MANIFEST.json", "ARM_SPACE.json")}
for f, path, old, new, _ in J:
    cur = get(docs[f], path)
    if cur != old:
        sys.exit("JSON original differs: %s %s = %r; nothing written" % (f, path, cur))
    put(docs[f], path, new)
for f, d in docs.items():
    src = (E2 / f).read_text(encoding="utf-8")
    assert json.dumps(json.loads(src), indent=1, ensure_ascii=False) + "\n" == src, f + " is not in the dump format"

# ---------------------------------------------------------------- part 4 of REVISION_CHANGES.md
out = ["", PART4 + "(协议 %d 处,JSON %d 处;Owner 消息 %s A 部分)" % (len(P), len(J), RULING), "",
       "出处:%s(Review Gate 2026-12-06 的核对与两条裁决;Owner 于 2026-12-06 批准,发出消息即批准补充修订、冻结与实现)。"
       "由 `audit/e2_supplementary_revision.py` 在改写的同时追加。原句取自停点 1 时的文件(提交 `374fff9280f8d2bdf2770ec84aedd356809c34bc` "
       "下的协议与四个 JSON,与提交 `06447e6e43bcdf9a84c380adb80a6c912bc68838`、审查过的树 `86368d6411847f83fd5581125509c2b7e74390c3` 下的相同);"
       "协议的每一处原句在该文件中恰好出现一次,JSON 的每一处原值逐项核对。A 部分第 1 项不改协议条文;第 2 项的理由与第 3 项的裁决写入第 17 节。"
       "第 3 部分标题中「Owner 消息 B 部分第 3 项」应为 B 部分第 1 项(code-reviewer 第 2 轮 RV-CR2-m1,停点 1 报告第 5.2 节已更正;"
       "第 3 部分原文不改)。" % RULING, "",
       "### 4.0 没有改动之处(说明)", ""]
out += ["- " + x for x in NOT_CHANGED]
out += ["", "### 协议 `METRIX_E2_PROTOCOL.md`", ""]
for i, (label, item, old, new) in enumerate(P, 1):
    out += ["### 4.%d %s(%s)" % (i, label, item), "", "被替换的原句:", "", "```text", old, "```", "",
            "替换后的完整条文:", "", "```text", new, "```", ""]
out += ["### JSON", ""]
for i, (f, path, old, new, item) in enumerate(J, len(P) + 1):
    out += ["### 4.%d `%s`: `%s`(%s)" % (i, f, ".".join(str(k) for k in path), item), "",
            "原值:`%s`" % dump(old), "", "新值:`%s`" % dump(new), ""]

# ---------------------------------------------------------------- writes
PROTO.write_text(text, encoding="utf-8")
for f, d in docs.items():
    (E2 / f).write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
CHANGES.write_text(changes_text.rstrip("\n") + "\n" + "\n".join(out).rstrip("\n") + "\n", encoding="utf-8")
for label, item, _, _ in P:
    print("protocol:", label, "|", item)
for f, path, _, _, item in J:
    print("json:", f, ".".join(str(k) for k in path))
print("protocol replacements:", len(P), "| json leaves:", len(J), "| REVISION_CHANGES.md part 4 appended")
