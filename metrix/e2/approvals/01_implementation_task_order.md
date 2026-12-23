# 01_implementation_task_order

| 项 | 值 |
|---|---|
| 序号 | 01 |
| 事件 | implementation_task_order(Owner 批准 METRIX-E2 的 Implementation:原消息 C 部分,停点 1 的裁决消息 B4、B5) |
| 收到时间(UTC) | 2026-12-06 07:45:42 UTC |
| 收到时间(JST) | 2026-12-06 16:45:42 JST |
| 时间来源 | 收到停点 1 裁决消息后,本会话执行的第一条命令 `date -u` 与 `TZ=Asia/Tokyo date` 的输出(`Sun Dec  6 07:45:42 UTC 2026` / `Sun Dec  6 16:45:42 JST 2026`);消息本身不带时间戳。原消息的收到时间为 2026-12-06 06:58:33 UTC(15:58:33 JST),同样来源,见 `metrix/e2/tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md` 开头 |
| 条件 | 无 |
| 被批准的内容 | 原消息 C 部分(实现)与停点 1 裁决消息 B4、B5;协议已冻结:冻结提交 5d9cd85cc5c48da42571060f4b583b65f3584b1f,`metrix/e2/PROTOCOL_FROZEN` 在提交 c5bf619 |
| 证据文件 | 原消息:`metrix/e2/tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md`(已推送);停点 1 裁决消息:`metrix/e2/tasks/E2_STOP1_RULING_OWNER_MESSAGE.md`(提交 529725b,已推送) |
| 运行环境 | Claude Code 远程云容器(主机名 `vm`,CPU only,没有 GPU),工作目录 /home/user/OpenMythos |
| 格式 | 按 `metrix/e2/approvals/TEMPLATE.md`(由 `metrix/e1-v1b/approvals/TEMPLATE.md` 改写路径与模块名,见其开头) |
| 记录依据 | 原消息 C 部分第 1 项(按模板写本文件,事件 implementation_task_order,条件「无」,单独提交并推送);停点 1 裁决消息 B4 a(两行 ===== 之间放原消息全文与本消息全文) |
| 原文排列 | 两行 ===== 之间:先原消息全文(上述证据文件第 12 行起至文件末),空一行,再停点 1 裁决消息全文(上述证据文件第 13 行起至文件末);两段均由脚本从证据文件原样取出,未改动 |

以下两条分隔线之间为两条消息的全文,原文,未改动。

=====

读 CLAUDE.md、metrix/CLAUDE.md（含第 11 节）、metrix/e2/METRIX_E2_PROTOCOL.md（全文）、metrix/e2/ 下四个 JSON、metrix/e2/reports/AUTHORING_REPORT.md 与 DEFERRED_MINORS.md、metrix/sandbox/sb1/results/sb1_result.json（各 arm 的检查序列）、metrix/e1-v1/tasks/E1V1_FREEZE_OWNER_MESSAGE.md（冻结步骤）、metrix/e1-v1b/tasks/E1V1B_IMPLEMENTATION_TASK_ORDER_V1.md（实现阶段的结构，本次照此结构办理）、metrix/e1-v1b/RUNBOOK_A100_V1B.md。

本消息是 METRIX-E2 的「修订（唯一一次）、冻结、实现」三合一任务（一整段任务：只在写明的停点停下）。Owner 于 2026-12-06 批准（发出本消息即批准修订内容、批准冻结、批准 Implementation）。你是 Executor。分支 metrix-e2，最新提交应为 7410a93 开头，不符就停下报告。全程只用 CPU：不下载或加载模型权重，不训练真实模型，不生成或读取任何 TEST。只做普通推送，不得 force push，不推送标签（标签由 Owner 推送），不经 PR。不改 metrix/e1-pilot/、metrix/e1-v1/、metrix/e1-v1b/、metrix/sandbox/ 下的已有文件与两个 agent 定义。metrix/e1-v1b/src 下未跟踪的 __pycache__ 不处理。

第一步：把本消息原文与收到它的时间（JST 与 UTC）存为 metrix/e2/tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md，作为证据提交先提交并推送。

Review Gate 的审查（2026-12-06，唯一一次）：五个提交在库；metrix/e2/ 与 metrix/CLAUDE.md 以外无改动；读过协议各节标题、报告全文与 SB1 的检查序列。草案的结构接受。下面 A 部分是必须的修订，其中第 1、3、4 项的原因在 Task Order 本身（Review Gate 给的检查间隔、主比较与评测集排除范围），不是草案的错误。

A. 修订（逐项写出被替换的原句与替换后的完整条文；没有列出的条文不得改动）
1. 学习量检查与超调：阶段 1 不变（a < 0.50 每 12 步，之后每 3 步；超调容差 0.05）。阶段 2 与阶段 3：从第 3 步起每 3 步检查一次，不设粗检；超调容差改为 0.10。理由写入 S 节：SB1 中 F-seq 的阶段 2 在 12 步内 Acq2 由 0.11 升到 0.57，随后每 6 步上升约 0.09 至 0.10。阶段起点的读法（起点已有 a ≥ 0.80 则训练 0 步）接受。
2. 步数上限：阶段 1 为 180（F 与 A 相同）；阶段 2：F-seq 150、F-rep4 300、F-rep1 180、A-seq 150；F-cons 的阶段 3 为 150。理由写入 S 节（SB1 的对应步数为 78 / 60、54、126、42，上限取其 2.3 倍以上）。
3. 主比较族改为下列 4 个（TEST，98.75% 区间，margin 0.05，结论词与「三个种子同方向」的规则不变）：
   a. R（终点的 Acq1）：Δ(F-rep4 − F-seq)、Δ(F-rep1 − F-seq)、Δ(A-seq − F-seq)，批 1 的 120 条 fact 上配对。
   b. F-cons：Δ Acq2(F-cons − F-seq)，批 2 的 120 条 fact 上配对（看巩固旧知识时新知识是否保住）。
   F-cons 的 R 只报告，并写一句固定说明：F-cons 的终点由「Acq1 ≥ 0.80 即停」的规则决定，它的 R 高于 F-seq 不作为机制有效的证据；F-cons 的信息在 Acq2 的保持与代价。F-cons 的阶段 3 为 NEVER 或 OVERSHOOT 时该做法不可比较。学习量匹配（Acq2 与 F-seq 之差 ≤ 0.05）仍只对 F-rep4、F-rep1、A-seq。
4. 损伤评测集：D1 的 DEV 直接沿用 v1b 的 D1 DEV（同样的行、同样的参考哈希，不重新抽）；D1 的 TEST 取来源文件 test 划分中从未用过的第 125–199 行，每个领域 75 行全部使用。D2 按草案（DEV 700、TEST 700，排除 v1 / v1b 用过的条目）。据此：删去「E2 DEV 池取自来源 test 划分」及对「读取 TEST」定义的扩展；第 15 节待决字段中的 D1 DEV 参考哈希一项取消；CR2-M1、CR2-M2 所指的两处文字按新的写法改正。Task Order 中「排除 v1 / v1b 的 DEV」对 D1 的 DEV 不再适用（DEV 可以重复使用，只有 TEST 不可）。
5. 算力：按第 1、2 项重算上限估算与预期值，分段列出。H 的取法：使上限估算 ≤ 0.875 × H，且把 t_chk 换成 1.15 × 15.93 秒时仍满足，取满足两条的最小值并向上取到 0.5 小时。Owner 批准的 H 不超过 12 小时：算出的 H ≤ 12 小时则写入协议并继续；> 12 小时则不冻结，停下报告（停点 1）。磁盘建议值同步重算。
6. 方向依据的出处：项目方向文件是 Project 文档，不在仓库。协议中引用它时写明这一点，并以本消息为入库的出处：其第 6 节的基线说明为「复习与 RAG 是最简单的做法。E2 起，任何参数学习机制在报告“更好”之前，都须给出与这两者的比较；不优于它们的机制不加。」（Owner 2026-12-06 10:47 JST 批准）；第 4b 节要求 F 与 A 都带进 E2、任何「更好」的结论须同时报告 D1 与 D2、朴素复习基线须有数字。
7. 报告第 6 节其余各项的裁决（写入第 17 节，不改条文，除非与上面冲突）：复习句每轮按种子重新打乱：接受；A-seq 不可比较时 A 的阶段 1 checkpoint 不做 TEST：接受；v1b 的 TEST 行在第 10 步重新生成 v1b 的两个 TEST 文件并核对 sha256 后确定：接受；D2 的规模 700：接受；Z 的检查步的措辞与其余登记的 MINOR：不修。今后的做法：先审查暂存树，再提交。
8. 协议文件头、第 0 节与 ARM_SPACE.json 的状态字段改为冻结所需的写法；第 15 节待决字段全部写为已定；第 17 节补入本次修订与冻结。

B. 审查与冻结
1. 修订后的协议与四个 JSON 送 code-reviewer 与 data-auditor 各最多 2 轮（调用的第一句照 metrix/CLAUDE.md；先审暂存树再提交）。data-auditor 重算第 5 项的全部数字。只修 BLOCKER 与实质性 MAJOR，其余登记。
2. 第 2 轮之后仍有 BLOCKER：不冻结，原样报告，停下（停点 1）。
3. 否则冻结，步骤照 v1 的冻结消息，名称换成 E2：冻结提交（协议与四个 JSON 的最终内容，记录五个文件的 sha256）；之后单独提交 metrix/e2/PROTOCOL_FROZEN（冻结提交的完整 hash、五个 sha256、Owner 批准的时间与原文所在文件、H、主比较族）。冻结之后这五个文件不得再改。标签名 metrix-e2-frozen，由 Owner 推送；在最终回复中给出命令原文。
4. 冻结之后不停，直接进入 C 部分。

C. 实现（单阶段；结构与要求照 metrix/e1-v1b/tasks/E1V1B_IMPLEMENTATION_TASK_ORDER_V1.md 的第一至第四部分，把 v1b 换成 E2，下面只列不同之处）
1. 先按 approvals/TEMPLATE.md 写 metrix/e2/approvals/01_implementation_task_order.md（事件 implementation_task_order，条件「无」，两行 ===== 之间放本消息全文），单独提交并推送。
2. 代码放在 metrix/e2/src/metrix_e2/，入口 metrix/e2/run_e2.py；从 metrix/e1-v1b/src/metrix_e1v1b/（提交 b76a77d）复制并改写，SUBMISSION_NOTE.md 记录来源。v1 与 v1b 的解释中仍适用的逐条带入并保留 ACCEPTED；不再适用的写明原因。SB1 的脚本只作参考，不 import。
3. 必须实现：冻结文件核对；新数据的生成与两批划分；按批分开的学习量检查与三个阶段的训练（含新优化器与重新 warmup、各阶段的检查间隔与超调容差、步数上限）；复习取句（4 + 4 与 7 + 1，记录每条批 1 fact 被取到的次数）；阶段 1 的共用与 F-cons 接在 F-seq 终点之后，以及协议第 7 节的相等性核对；参照 N、RAG（检索打分与提示拼接）、Z；全部指标、主比较族、匹配、次要与只报告项；合格条件、停止码与最终状态；分段执行（段 1 至段 8，每段结束提交并推送）；GPU 试跑（段 T）；预检（实测 t_chk、训练中评测的显存，判定线 0.80 × 总显存）；TEST 路径沿用 v1b 的全部防线；终止前核对（含 Owner 不批准 TEST 与各停止码的 PASS_EARLY_STOP 情形）；gpu_clock.json 与 device_ledger.json 每段入库。
4. 场景测试（CPU，合成数据与冒烟模型，各自断言判定、记录与是否进入下一段）：五种做法都到达；F 的阶段 1 有种子 NEVER；Z 的相等性不成立；F-seq 的遗忘量 < 0.10（NO_FORGETTING）；F-seq 的阶段 2 OVERSHOOT；F-rep1 的中间种子 NEVER（其余做法继续）；F-cons 的阶段 3 起点已有 Acq1 ≥ 0.80（训练 0 步）；F-cons 的阶段 3 NEVER；A 的阶段 1 有种子未到达（A-seq 不可比较，其余继续）；RAG 的检索对同一输入给出相同结果。另有：带检查与不带检查的训练在相同步数的参数逐张量 torch.equal；共用阶段 1 的 checkpoint 出发与从头训练到同一步的参数逐张量 torch.equal。
5. 冒烟从段 T、段 1 到段 8 走完，再走 TEST 两条命令的拒绝路径，再用合成的 TEST 走一遍 TEST 评测与最终状态。终止前核对的演练由 data-auditor 用自己的脚本做三种情形（正常结束、Owner 不批准 TEST、NO_FORGETTING）。
6. RUNBOOK_A100_E2.md：从 v1b 的手册改写（分段、各段预期 GPU 时间、每个停点 Owner 要做的事、v1 的裁决 R1 至 R9 中仍适用的各条）。开机沿用 metrix/e1-v1b/scripts/owner_setup_a100.sh（不改）；手册写出换成 metrix-e2 分支后 Owner 要粘贴的全部命令原文。
7. 解释：协议没有写明而实现必须决定之处登记为 E2-I<n>，状态 PENDING，在最终回复中列出。pending() 非空时 TEST 的两条命令必须拒绝。发现协议自相矛盾或无法实现：停下报告，不自行处理。
8. 审查范围按 metrix/CLAUDE.md 第 11 节 c 款：代码与测试的工作提交送 code-reviewer 与 data-auditor 各最多 2 轮；RUNBOOK、报告、证据提交不送审。请 code-reviewer 对最后一个工作提交回答并给出代码位置：(1) 学习量检查前后参数、优化器状态与随机流是否逐位不变；(2) 每个停止条件是否只读 DEV 的学习量，不读任何损伤数值与 TEST；(3) TEST 路径相对 v1b 有没有任何放宽；(4) 段与段之间有没有任何等待人工输入之处；(5) RAG 的检索库与提示里有没有任何 DEV 或 TEST 的问句、答案。
9. 提交数：A、B 部分以 4 个为上限（证据、修订即冻结提交、PROTOCOL_FROZEN、冻结报告）；C 部分以 7 个为上限（批准文件 1、工作提交最多 3、文档 1、报告 1、修正 1）。

D. 停点与完成
停点 1：H > 12 小时，或冻结前审查第 2 轮之后仍有 BLOCKER：停下报告，不冻结，不开始实现。
停点 2：实现完成，状态 IMPLEMENTATION_READY，停下。最终回复写明：冻结提交的完整 hash、五个文件的 sha256、H、主比较族；Owner 推送标签的命令原文；全部提交列表；各次审查的结论与轮数；修订后的算力数字（上限、预期、分段）与磁盘建议；测试数量与各场景的结果；冒烟结论；三次演练各自的比对项数、不一致数、清单缺项数；解释清单与 pending()；code-reviewer 对五个问题的回答摘要；登记未修的条目数；你认为上机后仍可能出问题的地方；Owner 上机要执行的全部步骤。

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

=====
