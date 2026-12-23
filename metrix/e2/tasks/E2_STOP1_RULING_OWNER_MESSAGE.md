# METRIX-E2 停点 1 的裁决与续行任务（Owner 消息原文）

- 收到时间：2026-12-06 16:45:42 JST（2026-12-06 07:45:42 UTC）
- 时间来源：Executor 收到消息后执行的第一条命令 `date -u` 与 `TZ=Asia/Tokyo date` 的输出（`Sun Dec  6 07:45:42 UTC 2026` / `Sun Dec  6 16:45:42 JST 2026`）
- 运行环境：Claude Code 远程云容器（主机名 `vm`），仅 CPU
- 消息中写明的批准：Owner 于 2026-12-06 批准（发出本消息即批准下面的补充修订、批准冻结、批准 Implementation）
- 收到时分支 metrix-e2 的最新提交：374fff9280f8d2bdf2770ec84aedd356809c34bc（以 374fff9 开头，符合）
- 本消息中「原消息」指 metrix/e2/tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md

以下为消息原文（逐字，未改动）：

---

读 CLAUDE.md、metrix/CLAUDE.md（含第 11 节）、metrix/e2/reports/STOP_POINT_1_REPORT.md、metrix/e2/tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md（下称「原消息」）、metrix/e2/reviews/tree-86368d641184/ 下两份第 2 轮审查原文、metrix/e2/METRIX_E2_PROTOCOL.md 第 3、4.2、9、11.2、14、15、17 节与四个 JSON。

本消息是 METRIX-E2 停点 1 的裁决与续行任务（一整段任务：只在写明的停点停下）。Owner 于 2026-12-06 批准（发出本消息即批准下面的补充修订、批准冻结、批准 Implementation）。你是 Executor。分支 metrix-e2，最新提交应为 374fff9 开头，不符就停下报告。原消息开头一段的全部限制继续有效（只用 CPU；不加载权重、不训练、不生成或读取任何 TEST；只做普通推送，不 force push、不推送标签、不经 PR；不改 e1-pilot、e1-v1、e1-v1b、sandbox 下的已有文件与两个 agent 定义）。

第一步：把本消息原文与收到它的时间（JST 与 UTC）存为 metrix/e2/tasks/E2_STOP1_RULING_OWNER_MESSAGE.md，作为证据提交先提交并推送。

Review Gate 的核对（2026-12-06）：提交 650a1ab、06447e6、374fff9 在库；仓库里没有 metrix/e2/PROTOCOL_FROZEN，没有 metrix-e2 的标签；ARM_SPACE.json 的 reported_values[8] 确实没有列出 data-auditor 指出的三项；协议第 4.2 节 D1 TEST 一行确实写着「全部使用、不排除」而 L6、L8 上限为 0。停在停点 1 是对的。两条裁决如下。第二条的原因在原消息 A 部分第 4 项（Review Gate 写了「全部使用」，去掉了 v1 原有的排除规则），不是 Executor 的错误。

A. 补充修订（只改下面列出的内容；逐项写出被替换的原句与替换后的完整条文，追加到 reports/REVISION_CHANGES.md 第 4 部分；没有列出的条文不得改动）
1. data-auditor 第 2 轮的 BLOCK：接受，按它给的写法修。ARM_SPACE.json 的 reported_values[8]（TEST 项）加入：N 在 TEST 上的逐 fact CB（T3 用）；RAG 在 TEST 上的 Acq1、Acq2、unread 准确率、每问检索到的 4 个库序号、逐 fact Score。reported_values[7] 加入：TEST 显存前置核对（V1-I35）的结果。协议条文不改。
2. D1 TEST 的排除规则（消除 code-reviewer 两轮的 MAJOR）：每个领域，test 划分第 125–199 行按文件顺序取窗口（窗口同 v1），依次排除触发 L8（640 个 E2 字符串）的窗口、触发 L6 的窗口，保留其余全部；不重抽、不补充。记录每个领域的排除数与被排除行的位置。任一领域保留的窗口数 < 60：ST10。保留的窗口上 L6、L8 的 TEST 计数须为 0（Executor 与 data-auditor 各自计算，两者一致；不为 0 或不一致：ST10）。D1 的各项数值在保留的窗口上按原公式计算，报告中写明每个领域的窗口数。据此同步改：协议第 4.2 节 D1 TEST 一行与「需要排除的条目」一句、第 3 节 L6 与 L8 两行涉及 D1 TEST 之处、第 11.2 节 ST10 中「窗口数不是 75」（改为「< 60」）、DAMAGE_MANIFEST.json 的 d1.test（rule、per_domain、windows 的写法）、DATA_MANIFEST.json 中 general_test.jsonl 的 content、协议与 JSON 中其余写「共 300」之处（改为「每个领域 60 至 75，共 240 至 300」）、ARM_SPACE.json 中与 ST10 记录有关的字段。理由写入第 17 节：一个次要指标的评测集里有一个窗口命中，不应使主比较族没有结果；排除规则只读文本，在生成 TEST 时确定，不依赖任何模型输出；v1 第 7.2 节对 D1 原本就有同样的排除。
3. 第 17 节补入：停点 1、本次补充修订、Review Gate 对 RV-CR1-m13 的裁决（阶段 2 的停止值可到 0.90 而匹配容差 0.05：接受该风险，不改数值；MATCH_FAILED 按协议原样处理）。状态字段保持冻结所需的写法（冻结完成后即与事实相符）。其余 19 条 MINOR 与 3 条参考项：不修。

B. 审查与冻结
1. 补充修订后的暂存树送 data-auditor 与 code-reviewer 各 1 轮（调用的第一句照 metrix/CLAUDE.md；先审暂存树再提交）。审查范围：本消息 A 部分的改动是否完整、是否与未改动的条文及四个 JSON 一致；data-auditor 逐项核对 reported_values 与协议第 8、9、10、14 节的报告要求是否还有缺项。
2. 这一轮的结论有 BLOCKER 时：若它只是「协议与 JSON 之间的同步遗漏、报告清单缺项、文字与数字不一致」（不改变任何规则与数值），修正后只请提出它的那一方再确认 1 轮；确认通过则继续。BLOCKER 属于其他情形，或确认轮仍为 BLOCK：不冻结，原样报告，停下（停点 1）。
3. 否则冻结：步骤照原消息 B 部分第 3 项（冻结提交；之后单独提交 metrix/e2/PROTOCOL_FROZEN，用 reports/freeze/make_protocol_frozen.py 生成，批准原文所在文件写原消息与本消息两个文件；标签 metrix-e2-frozen 由 Owner 推送）。
4. 冻结之后不停，直接执行原消息 C 部分（实现）与 D 部分停点 2，并作以下补充：
   a. approvals/01_implementation_task_order.md 的两行 ===== 之间放原消息全文与本消息全文。
   b. 必须实现本消息 A 第 2 项的 D1 TEST 排除与 < 60 的 ST10。场景测试增加两项：D1 TEST 有 1 个窗口触发 L8（排除、记录位置、继续，D1 在保留的窗口上计算）；某个领域保留的窗口 < 60（ST10）。
   c. 终止前核对按修订后的 reported_values 逐项确认字段；三次演练中至少一次含被排除的 D1 TEST 窗口。
5. 提交数：本消息的 A、B 部分以 4 个为上限（证据、冻结提交、PROTOCOL_FROZEN、冻结报告）；C 部分照原消息（7 个）。

C. 完成
停点 2 的最终回复照原消息 D 部分，另加：本次补充修订的条数与对照文件位置；本轮审查（及确认轮）的结论；RUNBOOK 中 D1 TEST 出现排除时 Owner 会看到什么。
