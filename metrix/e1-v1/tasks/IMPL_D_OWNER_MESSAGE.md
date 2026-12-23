# IMPL_D_OWNER_MESSAGE

| 项 | 值 |
|---|---|
| 内容 | Owner 的阶段 D 补丁指令(第一次正式运行中止之后的修复),含 Review Gate 的裁决(2026-12-02,第 1–7 项)与本轮的修改次数上限 |
| 收到时间(UTC) | 2026-12-02 08:18:26 UTC |
| 收到时间(JST) | 2026-12-02 17:18:26 JST |
| 时间来源 | 收到本消息后,本会话执行的第一条命令 `date -u +"%Y-%m-%dT%H:%M:%SZ"; TZ=Asia/Tokyo date +"%Y-%m-%dT%H:%M:%S%z"` 的输出(原样见下);消息本身不带时间戳。另:本会话转录文件 `~/.claude/projects/-home-user/d8ae5410-1e70-53b5-b3f7-f53eca8caa41.jsonl` 第一行 `queue-operation` 的 `timestamp` 为 `2026-12-02T08:18:23.344Z`(消息进入会话队列的时间),只作参考 |
| 运行环境 | Claude Code 云端容器(主机名 `vm`,CPU only,没有 GPU),工作目录 /home/user/OpenMythos |
| 分支核对 | 收到后 `git fetch origin metrix-e1-v1-protocol-v1`,`origin/metrix-e1-v1-protocol-v1` = `592684214ce89742a6b7c66a0992ca4643ea8033`(5926842 开头),与消息一致 |
| 原文来源 | 下方原文由脚本从上述转录文件第一行的 `content` 字段原样写出(6878 字节),不是手工转抄 |
| 记录依据 | 消息「第一步」:本文件作为一个证据提交先提交并推送 |

第一条命令的输出(原样):

```
2026-12-02T08:18:26Z
2026-12-02T17:18:26+0900
```

以下两条分隔线之间为消息原文,未改动。

=====

读 CLAUDE.md、metrix/CLAUDE.md、metrix/e1-v1/METRIX_E1V1_PROTOCOL.md 第 0、6.3、7、10、12、13 节、metrix/e1-v1/RUNBOOK_A100_V1.md、metrix/e1-v1/tasks/E1V1_FORMAL_RUN_OWNER_MESSAGE.md、metrix/e1-v1/results/command_output/formal_20261202T062544Z.txt（全文，含回溯）、metrix/e1-v1/results/command_output/r2_work_listing_20261202T070517Z.txt、metrix/e1-pilot/tasks/IMPL_C1_RULING.md（防范对象）。

执行阶段 D 的补丁（第一次正式运行中止之后的修复）。分支 metrix-e1-v1-protocol-v1，最新提交应为 5926842 开头（第一次正式运行崩溃后的证据提交），不符就停下报告。只做普通推送，不得 force push，不推送标签，不经 PR。全程只用 CPU，不下载或加载模型权重，不训练真实模型，不生成或读取任何 TEST。不改协议、四个 JSON、PROTOCOL_FROZEN、metrix/e1-pilot/ 与两个 agent 定义。

背景（Review Gate 已核对仓库记录）：2026-12-02 的正式运行完成第 1–5 步（Gate D PASS，MARGIN_RECORD 已推送），第 6 步 F 种子 101 在第 1 个剂量点的评测中，于 evaluate.next_token_logprobs（D2）抛出 torch.OutOfMemoryError：请求 14.15 GiB，PyTorch 已分配 47.34 GiB，已保留未分配 19.86 GiB，空闲 11.49 GiB。同一段评测代码在 N、Z0、P+ 上通过。机器已终止。TEST 未生成、未评测。Owner 于 2026-12-02 17:15 JST 决定做本补丁轮。

第一步：把本消息原文与收到它的时间（JST 与 UTC）存为 metrix/e1-v1/tasks/IMPL_D_OWNER_MESSAGE.md，作为一个证据提交先提交并推送。第 0 步照旧。

Review Gate 的裁决（2026-12-02，作用范围：E1-V1 直至结束；原文记入 reports/impl/IMPL_D_REPORT.md）：

1. 第一次正式运行记为「作废的一次运行」（原因：实现缺陷，不带停止码的崩溃；没有任何方法比较的结果产生）。它的记录全部保留，不删除、不改内容。用 git mv 把 metrix/e1-v1/results/ 下的全部文件（含 runs/、command_output/、实验记录）原样移到 metrix/e1-v1/aborted/run_20261202T062544Z/ 下，保持相对路径；approvals/02_gpu_rental.md 与 tasks/ 不动。另写 metrix/e1-v1/aborted/run_20261202T062544Z/README.md：写明作废原因、停止的步骤、最后的提交、累计 GPU 秒数 2,270，以及移动前后每个文件的 sha256 对照（移动后逐个核对相等）。这一步单独作为一个提交（只含移动与 README，不经审查，提交前核对 git diff --cached --stat 中只有重命名与这一个新文件）。
2. 移动之后，formal 的连续性检查（HEAD 中没有 results/step1_record.json）应自然通过；核对代码中没有别处会读到 aborted/ 下的文件（termination、record、pipeline 的 glob 与 rglob），有则报告并修正。termination-check 的 reported_values 只看 results/ 与 audit/。
3. 显存修复的要求（做法由你决定，但须满足全部各项）：
   a. 不改变任何评测数值的定义。训练的更新、随机流、数据顺序不得改变。
   b. 剂量点评测开始之前，释放训练留下的、评测不需要的显存（例如已不需要的梯度），并调用 torch.cuda.empty_cache()；评测的各部分之间、各批之间不保留上一批的 logits。评测结束、恢复训练之前不得改变优化器状态与随机流（现有的随机流核对保留）。
   c. next_token_logprobs（D2）中，先取出每个样本最后一个位置的 logits，再做 float 与 log_softmax，不再对整批全部位置做 log_softmax。
   d. 对 c 补测试：在 CPU 上用冒烟模型，新实现的每个输出值与旧实现（把旧函数原样留在测试文件中）用 torch.equal 或逐位相等比较，必须全等；不全等就不采用 c，改为只做 b，并在报告中写明。
   e. sequence_logprobs（D1、QA、CB）的数学写法不改，只做 b 的显存清理。
4. 预检加入「训练中评测」的显存测量（登记为新的解释，设为 ACCEPTED（Review Gate 2026-12-02））：第 2 步对 F、L、A 各跑完前 20 步之后，在训练循环内、与正式剂量点完全相同的代码路径上做一次完整的 DEV 评测，记录 torch.cuda.max_memory_allocated 与 torch.cuda.max_memory_reserved，写入 preflight_record.json。判定：三种方法中任一的 max_memory_reserved 大于设备总显存的 0.80 倍，即停止，状态 BLOCKED，不带停止码，不训练，报告 Owner。这三次评测的时间计入 GPU 时钟；ST11 的估算公式与常数不改。RUNBOOK 写明这一步预计多用的 GPU 时间。
5. TEST 评测的显存前置核对：test-evaluate 在写 TEST 标记之前（CPU 阶段），按与评测相同的分批方式，算出 TEST 各部分（QA、D1、D2）最大一批的「批大小 × 最长序列 token 数」，与 DEV 对应部分的同一个量比较（DEV 的值在同一处用同样方法现算）；任一部分的 TEST 值大于 DEV 值的 1.5 倍：停止，不写 TEST 标记，BLOCKED，TEST 不算已开始，报告 Owner。只打印这些计数，不打印任何 TEST 内容。补测试。登记为新的解释，设为 ACCEPTED。
6. 重跑时的批准：新的租卡须有新的 gpu_rental 批准文件（序号 03）；approvals.require 对同一事件多个文件的现有规则不改。RUNBOOK 写明：作废的运行在 aborted/ 下；重跑从第 1 步开始，使用新的机器、新的 <work>；Gate D 与 MARGIN_RECORD 按同一规则重新产生，与作废运行的数值只作对照报告，不作选择。
7. 重跑的结果报告须写明：E1-V1 有一次作废的运行（2026-12-02），以及作废运行与重跑的 σ_N、margin 对照。

修改次数上限：证据提交 1 个；移动提交 1 个；工作提交 1 个（第 2–6 项的代码、测试与 RUNBOOK）；报告提交 1 个；本轮提交总数以 4 个为上限。工作提交送 code-reviewer 与 data-auditor 各最多 2 轮；只修 BLOCKER 与实质性 MAJOR，其余登记。冒烟与终止前核对的演练在修改后重跑一次，报告比对项数、不一致数、清单缺项数。

审查时请 code-reviewer 专门回答三个问题并给出代码位置：(1) 剂量点评测前后，优化器状态、模型参数与随机流是否与修改前逐位相同；(2) 训练中评测时显存里还留着哪些张量、各约多大（F、L、A 分别估算，A 含冻结的底座副本）；(3) 修改后 D2 一批的瞬时显存需求比修改前少了多少。

完成后状态为 IMPLEMENTATION_READY，停下。最终回复写明：提交列表、审查结论与轮数、测试数量、演练的三个数字、pending() 是否为空、第 3d 项的比较结果（全等与否）、code-reviewer 对三个问题的回答摘要、登记未修的条目数，以及你认为重跑时仍可能显存不足的地方（如有）。

=====
