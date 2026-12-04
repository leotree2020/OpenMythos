# E1V1B_PROTOCOL_TASK_ORDER_V1

| 项 | 值 |
|---|---|
| 内容 | METRIX-E1-V1B 的协议撰写 Task Order V1.0(Owner 于 2026-12-04 批准,发出即批准) |
| 收到时间(UTC) | 2026-12-04 10:30:46 UTC |
| 收到时间(JST) | 2026-12-04 19:30:46 JST |
| 时间来源 | 收到本消息后,本会话执行的第一条命令 `date -u +"%Y-%m-%dT%H:%M:%SZ"; TZ=Asia/Tokyo date +"%Y-%m-%dT%H:%M:%S%z"` 的输出(原样见下);消息本身不带时间戳。另:本会话转录文件 `~/.claude/projects/-home-user/517d703d-392d-573b-8db8-2303c3be1dbb.jsonl` 第一行 `queue-operation` 的 `timestamp` 为 `2026-12-04T10:30:42.873Z`(消息进入会话队列的时间),只作参考 |
| 运行环境 | Claude Code 云端容器(主机名 `vm`,CPU only,没有 GPU),工作目录 /home/user/OpenMythos |
| 分支核对 | 收到后 `git fetch origin metrix-e1-v1-protocol-v1`,`FETCH_HEAD` = `a8de7a438cdf2cbb0b205ee0fd64071091967ed2`,与消息一致;由此开出 `metrix-e1-v1b-protocol-v1` |
| 原文来源 | 下方原文由脚本从上述转录文件第一行的 `content` 字段原样写出(10079 字节),不是手工转抄 |
| 记录依据 | 消息「第一步」:本文件作为第一个提交(证据提交)提交并推送 |

第一条命令的输出(原样):

```
2026-12-04T10:30:46Z
2026-12-04T19:30:46+0900
```

以下两条分隔线之间为消息原文,未改动。

=====

读 CLAUDE.md、metrix/CLAUDE.md、metrix/e1-v1/METRIX_E1V1_PROTOCOL.md（全文）、metrix/e1-v1/DOSE_SPACE.json、metrix/e1-v1/results/selection_freeze_record.json、metrix/e1-v1/audit/termination_check_steps1-9.md、metrix/e1-v1/tasks/E1V1_RERUN_STOP_OWNER_MESSAGE.md、metrix/e1-v1/reports/DEFERRED_MINORS.md。

本消息是 METRIX-E1-V1B 的协议撰写 Task Order V1.0，由 Owner 于 2026-12-04 批准（发出本消息即批准）。你是 Executor。本轮只写协议草案与配套 JSON，不写实现代码，不训练，不评测，不下载或加载模型权重，不生成或读取任何 TEST，全程只用 CPU。只做普通推送，不得 force push，不推送标签，不经 PR，不改 metrix/e1-pilot/、metrix/e1-v1/ 下的任何已有文件与两个 agent 定义。

第一步：从 metrix-e1-v1-protocol-v1 的 a8de7a438cdf2cbb0b205ee0fd64071091967ed2 开出新分支 metrix-e1-v1b-protocol-v1（不符就停下报告）。把本消息原文与收到它的时间（JST 与 UTC）存为 metrix/e1-v1b/tasks/E1V1B_PROTOCOL_TASK_ORDER_V1.md，作为第一个提交（证据提交）并推送。第 0 步照旧。

一、背景（Review Gate 已核对仓库记录）
1. E1-V1 协议 v1 的正式运行（2026-12-04）结束于第 9 步：Gate D PASS、Gate 0 PASS；全部 (方法, t) 为 NOT_REACHED；Owner 决定不生成 TEST。状态 NOT_TESTED。
2. NOT_REACHED 的原因：(a) 10 个剂量点在学习跃迁区间（第 3–6 遍）太稀，配合 τ_DEV = 0.10 与「三个种子都须合格」；(b) L（lr 1e-3、rank 32、常数学习率）在 3 个种子上基本没有学会。
3. 按 v1 协议第 9.7 节，门槛不改，缺陷由新版本处理。E1-V1B 就是这个新版本。科学问题与 v1 相同：在相同的学习水平上，F、L、A 各造成多少通用能力损伤。

二、写法（控制篇幅与修改次数）
1. 协议文件为 metrix/e1-v1b/METRIX_E1V1B_PROTOCOL.md，写成「对 v1 协议的修订」：逐节写明「沿用 v1 第 X 节，不变」或给出替换后的完整条文。不得出现「改为…」而不写明被替换的是哪一句。未列入本 Task Order 第三部分的内容一律沿用 v1，不得顺手修改。
2. 配套文件：DATA_MANIFEST.json、SPLIT_MANIFEST.json、DAMAGE_MANIFEST.json 从 v1 原样复制（sha256 必须与 v1 冻结时相同，报告中列出对照）；DOSE_SPACE.json 不复制，由新的 TARGET_SPACE.json 取代。
3. 协议开头单列一节「v1 的 DEV 结果在本版设计中的使用」：写明本版的哪些设计依据了 v1 的 DEV 曲线（检查间隔、步数上限、L 的候选学习率、D2 诊断量），并写明 v1 的 TEST 从未生成、本版沿用同一份 TEST 划分。

三、相对 v1 的修订（只有这 9 项）
1. 标识：实验名 METRIX-E1-V1B，目录 metrix/e1-v1b/，冻结标签名 metrix-e1-v1b-frozen。数据、划分、损伤评测集、种子（101、202、303）、模型与 revision、依赖版本、F 与 A 的配置、Gate D、Gate 0（含 F@d0 = 11 遍、S、Y）、margin 公式、统计计划、结论词规则、TEST 只生成一次只评一次：全部沿用 v1。
2. iso 点的确定（替换 v1 第 6.3、6.4、6.7 节与 DOSE_SPACE.json）：
   a. 主实验的每次训练（F、L、A × 3 个种子）为常数学习率（30 步 warmup 沿用 v1），每训练 c = 3 步做一次「学习量检查」：只算 Acq = Acc(DEV-QA, learned)（480 问 × 4 候选），不做 D1、D2。
   b. 对 t ∈ {0.70, 0.80, 0.90}：s_t = 第一次检查到 Acq ≥ t 的步数。在该步保存 checkpoint，并在该 checkpoint 上做完整的 DEV 评测（v1 第 5 节的 DEV 评测内容，含 D1、D2）。一次检查同时越过多个 t 时，同一个 checkpoint 用于这些 t。
   c. 超调容差：Acq(s_t) − t > 0.05 → 该种子在 t 为 NOT_REACHED（原因 OVERSHOOT）。
   d. 步数上限 S_max = 480 步（16 遍）。到 S_max 仍未出现 Acq ≥ t → 该种子在 t 为 NOT_REACHED（原因 NEVER）。达到 0.90 或到 S_max 即停止训练。
   e. 方法层面：3 个种子在 t 都不是 NOT_REACHED，方法在 t 才可比较；不外推，不用其余种子代替（沿用 v1 第 6.4 节第 4 条）。
   f. 比较用的损伤值：方法 X 在 t 的损伤 = 3 个种子在各自 s_t 的 checkpoint 上的损伤的平均；不再有插值权重 w。v1 中凡用到「(1 − w)·lo + w·hi」的公式，写出去掉 w 之后的完整条文（含第 6.5 节的 Acq_TEST 与第 8 节的 bootstrap）。
   g. TEST 匹配验证沿用 v1 第 6.5 节的 τ_TEST = 0.05。
   h. 选择冻结记录写明每个 (方法, 种子, t) 的 s_t、Acq(s_t)、state_sha256 或 NOT_REACHED 及原因；TEST 要评的 checkpoint 清单。
3. L 的配置选择（新增一步，在 Gate 0 之后、主实验之前；只用 DEV）：
   a. 候选：learning_rate ∈ {1e-4, 3e-4}，rank 32，alpha 64，其余同 v1 的 L。
   b. 各用种子 404 跑一次第 2 项的训练流程，只做学习量检查，不做 D1、D2，不保存用于比较的 checkpoint。
   c. 选择规则：在「到 S_max 之前出现过 Acq ≥ 0.90」的候选中取学习率较大的一个；只有一个满足就取它；都不满足 → L 记为 EXCLUDED：不做 L 的主实验，全部 L−F 比较记为 NOT_REACHED。
   d. 写明这一步只对 L 做，F 与 A 没有对应的选择，报告必须写明这一不对称。
4. D2 的诊断量 D2c（只报告，不进任何门槛或结论）：对每个模型、每个划分，字母 ℓ 的校正分 = 该题字母 ℓ 的分数 − 该模型在该划分全部题目上字母 ℓ 分数的平均；按校正分取最大者判对错，得 Acc_c；D2c 损伤 = Acc_c(N) − Acc_c(X)。由已有的 4 个字母分数算出，不增加前向计算。D2 的定义与 Gate D 中 D2 的条件不变。
5. 最终状态（替换 v1 第 9.7 节第 3 条）：Gate 0、Gate D、T1–T3 都通过时，主比较族 {A−F, L−F}（TEST，t = 0.80，D1-diff，97.5% 区间，不变）中至少一个有结论词 → PASS，并逐个列出两个比较各自的结论词或状态（NOT_REACHED、MATCH_FAILED）；两个都没有结论词 → 任一为 NOT_REACHED 则 NOT_REACHED，否则 MATCH_FAILED。
6. 算力：单张 A100 80GB（PCIe 或 SXM4）。写出 GPU 时间估算的公式与数值，耗时常数取自 v1 重跑的实测（metrix/e1-v1/results/preflight_record.json 与各 run 记录：t_ev 约 114 秒，F 0.26 秒 / 步，L 0.24 秒 / 步，A 0.46 秒 / 步，保存约 21 秒，重载约 23 秒）；学习量检查的耗时没有实测值，写明估算依据，并规定由预检实测后代入 ST11。GPU 上限 H 列为 Owner 待决字段，草案给出估算值与建议值（建议值 ≥ 估算值的 1.3 倍，向上取到 0.5 小时）。
7. GPU 试跑（新增，正式运行之前，同一台机器上）：真实模型与真实数据的 TRAIN / DEV；种子 909（不参与任何正式步骤）；F、L（两个候选学习率各一次）、A 各训练 12 步，其间做 4 次学习量检查，并在训练循环内强制做一次「保存 checkpoint + 完整 DEV 评测」；再对其中一个 checkpoint 走一遍 TEST 评测的代码路径，输入用 DEV 文件代替（不生成、不读取 TEST）。记录各步的 max_memory_allocated、max_memory_reserved 与耗时。判定：任一步 max_memory_reserved 大于总显存的 0.80 倍，或任何异常 → 不开始正式运行，状态 BLOCKED，报告 Owner。试跑的输出写入 gpu_trial/，不进 results/，不作任何结论的证据；其 GPU 时间单独计，不计入 H，上限 0.5 小时。
8. 终止前核对（修订 v1 第 14 节与 ST17）：除带停止码的早停之外，「Owner 不批准 TEST」而在选择冻结记录之后结束，也属于可给出 PASS_EARLY_STOP 的情形，条件与 v1 的解释 V1-I33 相同（已执行各步的数值存在并可重算；未执行各步逐条列为 NOT_PRODUCED 并写明原因）。gpu_clock.json 与 device_ledger.json 列入必须入库的文件。
9. 停点与批准：沿用 v1 第 16 节；选择冻结记录提交之后停下，等待 Owner 对 TEST 的批准。

四、必须在草案中给出的自查（数字，可复算）
1. 用 v1 重跑的 9 条曲线（metrix/e1-v1/results/runs/ 下 F、A、L 各 3 个种子的 90 个 Acq）算出：每种方法相邻剂量点之间 Acq 的最大上升量、对应的步数间隔、折合每 3 步的平均上升量；据此说明 c = 3、超调容差 0.05 的余量。写明这一估计的局限（v1 没有 3 步间隔的数据，局部最大上升量无法由 v1 数据确定）。脚本与输出入库（metrix/e1-v1b/audit/）。
2. A 在 S_max = 480 步内达到 0.90 的依据：列出 v1 中 A 三个种子第一次 Acq ≥ 0.90 的遍数；若有种子在 16 遍内未达到，写明 A 在 t = 0.90 可能为 NOT_REACHED，不为此调整 S_max。
3. 待决字段清单：H；学习量检查耗时的估算值；其余若有，逐条列出并给出建议值与理由。不得留下没有数值的门槛。

五、修改次数上限
1. 提交总数以 4 个为上限：证据提交 1 个；草案提交 1 个；审查后的修订提交最多 1 个；报告提交 1 个。
2. 草案送 code-reviewer 与 data-auditor 各最多 2 轮（调用的第一句照 metrix/CLAUDE.md 的规定）。只修影响数据、指标、门槛或可复现性的问题（BLOCKER 与实质性 MAJOR），其余登记在 metrix/e1-v1b/reports/DEFERRED_MINORS.md。
3. data-auditor 须独立重算第四部分第 1、2 项的数字，并核对三个复制的 JSON 的 sha256。
4. 第 2 轮之后仍有 BLOCKER：停止修改，原样报告，交 Review Gate。

六、完成后
状态为 AWAITING_REVIEW_GATE，停下。不写 PROTOCOL_FROZEN，不打标签。最终回复写明：分支与提交列表、审查结论与轮数、第四部分三项的数字、待决字段清单、协议中相对 v1 实际改动的节号清单（应只对应第三部分的 9 项，多出的逐条说明）、登记未修的条目数。Review Gate 只审一次，最多要求修订两轮。

=====
