# METRIX-E2 协议撰写 Task Order V1.0（Owner 消息原文）

- 收到时间：2026-12-06 14:13:09 JST（2026-12-06 05:13:09 UTC）
- 时间来源：Executor 收到消息后执行的第一条命令 `date -u` 与 `TZ=Asia/Tokyo date` 的输出
- 运行环境：Claude Code 远程云容器（主机名 `vm`），仅 CPU
- 消息中写明的批准时间：2026-12-06 14:08 JST（Owner）

以下为消息原文（逐字，未改动）：

---

读 CLAUDE.md、metrix/CLAUDE.md（含第 11 节）、metrix/e1-v1b/METRIX_E1V1B_PROTOCOL.md（全文）、metrix/e1-v1/METRIX_E1V1_PROTOCOL.md（v1b 沿用的条文）、metrix/e1-v1b/TARGET_SPACE.json、metrix/e1-v1b/results/test_evaluation_result.json 的 final 与 values、metrix/sandbox/sb1/results/sb1_summary.md、metrix/sandbox/sb1/sb1_data.py 与 sb1_train.py（只为了解批次划分与复习的做法）。

本消息是 METRIX-E2 的协议撰写 Task Order V1.0，由 Owner 于 2026-12-06 14:08 JST 批准（原话「按照重拟的计划开始执行」；发出本消息即批准）。一整段任务，做完才停。你是 Executor。本轮只写协议草案与配套 JSON，不写实现代码，不训练，不评测，不加载权重，不生成或读取任何 TEST，全程 CPU。分支 metrix-e2，最新提交应为 2ccc2d4 开头（SB1 的结果提交），不符就停下报告。只做普通推送，不得 force push，不推送标签，不经 PR。不改 metrix/e1-pilot/、metrix/e1-v1/、metrix/e1-v1b/、metrix/sandbox/ 下的已有文件与两个 agent 定义。

第一步：把本消息原文与收到它的时间（JST 与 UTC）存为 metrix/e2/tasks/E2_PROTOCOL_TASK_ORDER_V1.md，作为第一个提交（证据提交）并推送。

零、规则文件的两处补正（只改 metrix/CLAUDE.md，纯文档，与证据提交分开，单独一个提交）
1. 第 2 节「当前阶段」补回：模型 Qwen/Qwen3-1.7B 与它的 revision 全称（照 v1b 协议中的写法）；E2 的分支 metrix-e2、工作目录 metrix/e2/；状态「E2 协议撰写中」。
2. 第 11 节各条的作用范围由「消息未注明」改为「永久（Review Gate 2026-12-06 12:30 JST 裁决）」。

一、E2 要回答的问题（写入协议第 1 节）
知识越学越多，不可能每次学新东西都把全部旧知识陪练一遍。E2 问：按顺序学两批事实时，保住第一批的最低代价是多少，什么时候付这个代价。E2 给出五种做法各自的「两批都记住了吗」与「花了多少代价」，作为 E3 之后任何巩固机制的标尺。方向依据：项目方向文件第 4b 节与第 6 节的基线说明（复习与 RAG 是基线）；SB1 的观察只用于本协议的设计，不是证据，协议中单列一节写明用了 SB1 的哪些数（步数、检查间隔、遗忘的量级）。

二、写法
协议文件 metrix/e2/METRIX_E2_PROTOCOL.md，尽量短：凡与 v1b（及其沿用的 v1）相同之处写「沿用 v1b 第 X 节，不变」，只对下面第三部分的内容给出完整条文。不得出现没有数值的门槛。配套：DATA_MANIFEST.json、SPLIT_MANIFEST.json、DAMAGE_MANIFEST.json、ARM_SPACE.json（取代 TARGET_SPACE.json）。

三、设计（全部写成条文与数值）
1. 模型、依赖、F 与 A 的配置、训练契约（常数学习率、30 步 warmup、batch 8）、打分方式、fact 为统计单位、分层 bootstrap 10,000 次、TEST 只生成一次只评一次、批准入库后才执行、分段执行每段结束推送、终止前核对：沿用 v1b。
2. 数据：用与 v1b 相同的生成器与规模（240 条 learned、80 条 unread，难度不变），新的 DATA_SEED = 20261206；TRAIN、DEV、TEST 的划分方式沿用 v1b。240 条 learned fact 按 SB1 的规则交替分成批 1 与批 2 各 120 条（两层各自交替，分层与关系的构成相同）；两批的 fact 清单与 sha256 写入 SPLIT_MANIFEST.json。
3. 损伤评测集：D1、D2 的定义沿用 v1b；用新的抽样种子重新抽 DEV 与 TEST，并排除 v1 / v1b 的 DEV 与 TEST 中出现过的全部条目（写出排除的做法与排除后的可用数量；数量不足以维持 v1b 的规模时，如实写出并给出缩小后的规模）。
4. 学习量：Acq1、Acq2 分别是批 1、批 2 的 DEV-QA 准确率（定义同 v1b 的 Acq，只是按批分开）；每次学习量检查同时算两个。检查间隔：当前目标批的 a < 0.50 时每 12 步，之后每 3 步。到达规则与超调容差 0.05 沿用 v1b 第 6.4 节。
5. 阶段：
   阶段 1：只用批 1 的训练句，到 Acq1 ≥ 0.80 的第一次检查即停，S_max = 240 步；在该步保存 checkpoint。
   阶段 2、阶段 3：每个阶段换新的优化器并重新 warmup，其余超参不变。
6. 五种做法，种子 101、202、303：
   F-seq：阶段 2 只用批 2，到 Acq2 ≥ 0.80 即停，S_max = 240。终点 = 阶段 2 的停止点。
   F-rep4：阶段 2 的每个 batch 4 句批 2、4 句批 1（批 1 的句子按固定种子排定的顺序循环取）；到 Acq2 ≥ 0.80 即停，S_max = 360。
   F-rep1：同上，但每个 batch 7 句批 2、1 句批 1；S_max = 240。记录每条批 1 的 fact 在阶段 2 被取到的次数。
   F-cons（先学后巩固）：阶段 2 与 F-seq 完全相同；然后阶段 3 只用批 1 的训练句，到 Acq1 ≥ 0.80 即停，S_max = 240。终点 = 阶段 3 的停止点。
   A-seq：两个阶段都用 A 的配置，KL 的基准两个阶段都是 N；阶段 2 只用批 2，到 Acq2 ≥ 0.80 即停，S_max = 240。
   共用：F-seq、F-rep4、F-rep1、F-cons 在同一种子下共用同一次阶段 1（从其 checkpoint 出发）；F-cons 的阶段 2 即 F-seq 的阶段 2（从 F-seq 的终点 checkpoint 出发，不重复训练）。写明这样做的依据（同配置同种子的确定性）与实现阶段须做的相等性核对。
7. 参照（不训练）：
   N：未训练的底座。
   RAG：底座不改参数；检索库是 240 条 learned fact 的全部训练句；对每个问句用确定性的词面重合打分取前 4 句放在问句之前，再按原方式对候选打分。给出检索打分与提示拼接的完整定义。报告 Acq1、Acq2 与 unread 的准确率；它的 D1、D2 损伤按定义为 0，写明这一点而不测量。
   Z：对每个种子，从阶段 1 的 checkpoint 出发做一次学习率为 0 的阶段 2（步数取 30），Acq1 的逐题打分必须与阶段 1 终点逐值相等（阴性对照）。
8. 每个终点上做完整评测（DEV；TEST 在批准之后）：Acq1、Acq2、unread 的准确率、D1 各项、D2 与 D2c。另在每个种子的阶段 1 终点做一次完整评测（F 与 A 各一次）。
9. 指标：
   主指标 R = 终点的 Acq1（TEST）。另报告按随机水平校正的保留率 ρ = (Acq1_终点 − c) ÷ (Acq1_阶段1终点 − c)，c 取 N 在批 1 上的准确率。
   主比较族（TEST，4 个）：Δ(X − F-seq) 的 R，X ∈ {F-rep4, F-rep1, F-cons, A-seq}；fact 级配对 bootstrap（批 1 的 120 条），先对种子取平均；族内 Bonferroni，区间为 98.75%。margin m_R = 0.05。结论词与「三个种子同方向」的规则沿用 v1b 第 9 节（superior、non-inferior、inferior、inconclusive；R 越大越好，方向相应调整并写出完整条文）。
   学习量匹配：F-rep4、F-rep1、A-seq 的 Acq2（TEST）与 F-seq 之差的绝对值须 ≤ 0.05，否则该比较为 MATCH_FAILED。F-cons 不做此项匹配，它的 Acq2（TEST）与 F-seq 之差作为第二个报告量，给出 95% 区间与同样规则的结论词（次要）。
   次要（只报告点估计与 95% 区间，不给结论词）：各做法相对 N 的 D1-diff、D1-all、D2、D2c；各做法相对 F-seq 的同类差。
   代价（只报告）：阶段 2（F-cons 另加阶段 3）的步数、处理的训练句数、GPU 秒数。
   干扰（只报告）：阶段 1 终点的 Acq2 与 N 的 Acq2 之差，95% 区间。
   F-rep1 的分组（只报告）：阶段 2 中被取到过与没被取到过的批 1 fact，各自的终点 Acq1。
   RAG 对照（只报告）：各做法终点的 Acq1、Acq2 与 RAG 的 Acq1、Acq2 之差；并写一句固定的说明：RAG 不改参数，损伤为 0，本实验不主张任何参数学习做法优于 RAG。
10. 合格性与停止（数值判定，由程序执行，只用 DEV；写成停止码）：
   a. 阶段 1：F 的三个种子都须 REACHED，否则停止，最终状态 NOT_REACHED，不生成 TEST。A 的阶段 1 有种子未到达：A-seq 记为不可比较，其余继续。
   b. Z 的相等性不成立：停止，IMPLEMENTATION_FAIL。
   c. 阳性对照：F-seq 三个种子平均的 DEV 遗忘量（阶段 1 终点的 Acq1 − 终点的 Acq1）< 0.10：停止，最终状态 NO_FORGETTING，不生成 TEST（没有可比的现象）。
   d. 某做法有种子在其停止条件上为 NEVER 或 OVERSHOOT：该做法不可比较，其余种子不再运行（NOT_RUN），其余做法继续。F-seq 不可比较：停止，NOT_REACHED。
   e. N 与 unread 的合格条件沿用 v1b 的 T3 一类条件（给出数值）；流水线合格条件 T1 改写为：F 阶段 1 终点的 Acq1 相对 N 的提升，下界 ≥ 0.30（TEST）。
   f. 最终状态：流水线条件都通过且主比较族中至少一个有结论词 → PASS，逐个列出四个比较的结论词或状态。
11. 分段：段 T（GPU 试跑，种子 909，覆盖五种做法各自的阶段切换、复习取句、F-cons 的阶段 3、RAG 的打分路径；上限 0.5 小时；显存判定线 0.80 × 总显存）；段 1（数据核对、预检、N、RAG）；段 2（F 的阶段 1 三个种子与 Z）；段 3（F-seq）；段 4（F-rep4）；段 5（F-rep1）；段 6（F-cons）；段 7（A-seq，含它自己的阶段 1）；段 8（选择冻结记录：各终点、状态、DEV 上的全部报告量、TEST 清单）。之后停下，等待 Owner 对 TEST 的批准。
12. 算力：单张 A100 80GB。按 v1b 的实测常数（t_chk 15.93 秒、完整评测约 122 秒、F 每步约 0.21 秒、A 每步约 0.35 秒、保存与重载沿用 v1b 的值）写出 GPU 时间的公式、上限估算与按 SB1 步数的预期值，分段列出。H 列为 Owner 待决字段，建议值 = 使上限估算 ≤ 0.875 × H 的最小值，向上取到 0.5 小时。Review Gate 的粗算是预期约 3.5 至 4.5 小时。磁盘建议值同样给出。
13. Non-claims（写入协议）：只有两批、每批 120 条、一个 1.7B 模型、一种模板、3 个种子；复习用的是批 1 的原训练句；不涉及第三批及以后；不区分损伤来自学事实还是来自在模板句上训练；RAG 的检索库只有 240 句，不代表大库上的检索难度。

四、自查（数字，可复算，脚本与输出入库 metrix/e2/audit/）
1. 两批各 120 条、分层与关系构成相同、互不相交、并集为 240 条 learned fact。
2. 新数据与 v1 / v1b 的数据在 fact 层面的重合数（应为 0；不为 0 时如实写出并说明处理）。
3. 第三部分第 3 项排除之后 D1、D2 各集合的可用数量。
4. F-rep1 在 S_max 内每条批 1 fact 被取到次数的分布（按 60、120、240 步各算一次）。
5. 第 12 项的全部数字。

五、审查与修改次数
协议与四个 JSON 定义了数据、指标与门槛，按第 11 节 c 款送审：code-reviewer 与 data-auditor 各最多 2 轮（调用的第一句照 metrix/CLAUDE.md）；只修 BLOCKER 与实质性 MAJOR，其余登记在 metrix/e2/reports/DEFERRED_MINORS.md。data-auditor 独立重算第四部分的全部数字。提交总数以 5 个为上限：证据 1、规则文件 1、草案 1、修订最多 1、报告 1。

六、完成后
状态为 AWAITING_REVIEW_GATE，停下。不写 PROTOCOL_FROZEN，不打标签。最终回复写明：提交列表；审查结论与轮数；第四部分五项的数字；H 与磁盘的建议值、分段的预期 GPU 时间；待决字段清单；协议中你认为与本 Task Order 有出入或需要 Review Gate 决定的地方；登记未修的条目数。Review Gate 只审一次，最多要求一次修订，然后冻结。
