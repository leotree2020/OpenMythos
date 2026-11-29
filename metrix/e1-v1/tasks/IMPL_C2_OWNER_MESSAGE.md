# IMPL_C2_OWNER_MESSAGE

| 项 | 值 |
|---|---|
| 内容 | Owner 的阶段 C 补丁指令,含 Review Gate 对阶段 C 的裁决(2026-11-29,第 1–7 项)与本轮的修改次数上限 |
| 收到时间(UTC) | 2026-11-29 13:41:02 UTC |
| 收到时间(JST) | 2026-11-29 22:41:02 JST |
| 时间来源 | 收到本消息后,本会话执行的第一条命令 `date -u +"%Y-%m-%d %H:%M:%S UTC"; TZ=Asia/Tokyo date +"%Y-%m-%d %H:%M:%S JST"` 的输出;消息本身不带时间戳。另:本会话转录文件 `~/.claude/projects/-home-user/2df198c4-9195-5b8c-86f2-58c863ca78d6.jsonl` 第一行 `queue-operation` 的 `timestamp` 为 `2026-11-29T13:40:59.351Z`(消息进入会话队列的时间),只作参考 |
| 运行环境 | Claude Code 云端容器(主机名 `vm`,CPU only,没有 GPU),工作目录 /home/user/OpenMythos |
| 分支核对 | 收到后 `git fetch origin metrix-e1-v1-protocol-v1`,`origin/metrix-e1-v1-protocol-v1` = `024d4b43e6d9de164111f692f893d00873fbae45`,与消息一致 |
| 原文来源 | 下方原文由脚本从上述转录文件第一行的 `content` 字段原样写出(4321 字节),不是手工转抄 |
| 记录依据 | 消息第三段:本文件连同阶段 C 报告提交的推送记录,作为一个证据提交先提交并推送 |
| 阶段 C 报告提交的推送记录 | 见 `reports/impl/c2/push_stage_c_report_commit.txt`(该次推送的原始 `git push` 输出只在上一会话的最终回复中给出,本容器是新建的,没有那段输出;按 Review Gate 2026-11-29 阶段 C 第 6 项对阶段 A 的做法,改为记录 `git ls-remote` 与 GitHub 的分支活动记录:before=953bcd56…、after=024d4b43…、activity_type=push、timestamp 2026-11-29T12:32:05Z) |

以下两条分隔线之间为消息原文,未改动。

=====

读 CLAUDE.md、metrix/CLAUDE.md、metrix/e1-v1/METRIX_E1V1_PROTOCOL.md、metrix/e1-v1/tasks/E1V1_IMPLEMENTATION_TASK_ORDER_V1.md、metrix/e1-v1/reports/impl/IMPL_C_REPORT.md、metrix/e1-v1/reports/DEFERRED_MINORS.md 第 7 节、metrix/e1-v1/RUNBOOK_A100_V1.md、metrix/e1-pilot/tasks/IMPL_C1_RULING.md（防范对象）。

执行阶段 C 的补丁。分支 metrix-e1-v1-protocol-v1，最新提交应为 024d4b43e6d9de164111f692f893d00873fbae45，不符就停下报告。只做普通推送，不得 force push，不推送标签，不经 PR。全程只用 CPU，不下载或加载模型权重，不训练真实模型，不生成或读取任何 TEST。

第一步：把本消息原文与收到它的时间（JST 与 UTC）存为 metrix/e1-v1/tasks/IMPL_C2_OWNER_MESSAGE.md，连同阶段 C 报告提交的推送记录，作为一个证据提交先提交并推送。第 0 步照旧。

Review Gate 对阶段 C 的裁决（2026-11-29，作用范围：E1-V1 直至结束；原文记入 reports/impl/IMPL_C2_REPORT.md）：

1. V1-I26 至 V1-I32 全部接受，status 设为「ACCEPTED（Review Gate 2026-11-29）」，使 pending() 为空。同时按下列各项修正解释的文字，使文字与代码一致：
   - IC-6：V1-I1 的原文补一句「TEST 评测会话中（TEST 标记提交到结果提交之间）不 fetch，只在本地核对」。
   - IC-19：V1-I23 的原文补上 IB-47 的相等核对。
   - IC-52：V1-I32 的三处文字按代码的实际行为改写。
2. V1-I30（IC-36、IC-49）：results/test_details/<model>.json 中每道 D2 题另记正确选项的序号（0–3）。理由：协议第 14 节要求从逐单位值独立重算汇总值，D2 的对错须能由 4 个字母分数与正确序号重算；事实 QA 已同样记录答案序号。该序号只在 TEST 评测之后写入结果文件。V1-I30 的文字同步，termination 与冒烟中的合成记录同步，data-auditor 的演练据此重算 D2。
3. IC-50：test-generate 中带停止码的停止（TEST 集合不足的 ST10、数据目录的 ST12）写出并提交第 10–12 步的实验记录，做法同 Pilot。IC-78 所列不带停止码的结构性拒绝：按现状，只留日志，RUNBOOK 写明由 Executor 报告 Owner。
4. IC-74（协议未覆盖，登记为新的解释并设为 ACCEPTED）：正式运行在第 12 步之前因停止条件结束时，协议第 14 节「协议要求报告的每个数值」读作「已执行的各步所要求报告的数值」。termination-check 在这种情形下核对：(a) 工作区干净且全部记录已推送；(b) 已执行各步对应的 reported_values 项存在并可重算；(c) 未执行各步对应的项逐条列为 NOT_PRODUCED，并写明停止的步骤与停止码。(a)(b) 满足时结论为 PASS_EARLY_STOP。RUNBOOK 写明：PASS 或 PASS_EARLY_STOP 已推送，且 Owner 明确同意之后，才可终止机器。补测试。
5. IC-54（TEST 开始前的 checkpoint 核对）：在写 TEST 标记之前，在 CPU 上（GPU 时钟未打开）逐个读入 TEST 清单中的每个 checkpoint，重算 state_sha256（L 的 checkpoint 按 V1-I11 重建后计算），必须等于已推送记录中的值；任一不等或文件读不出：停止，不写 TEST 标记，状态 BLOCKED，报告 Owner，TEST 不算已开始。补测试（损坏一个人造 checkpoint 的字节时，标记不被写出）。RUNBOOK 写明这一步的预计时长。
6. IC-63：gpu_rental 的批准须在 formal 开始之前入库并推送；RUNBOOK 开头与第 4 节的表述统一为「formal 开始之前」。
7. IC-42：崩溃时两份实验记录的状态不统一，按现状，登记。

修改次数上限：证据提交 1 个；工作提交 1 个（裁决第 1–5 项的代码与测试）；RUNBOOK 的同步放在同一个工作提交里或另起 1 个文档提交；报告提交 1 个；本轮提交总数以 4 个为上限。工作提交送 code-reviewer 与 data-auditor 各最多 2 轮；只修 BLOCKER 与实质性 MAJOR，其余登记。冒烟与终止前核对的演练在修改后重跑一次，报告比对项数、不一致数、清单缺项数。

完成后状态仍为 IMPLEMENTATION_READY，停下。最终回复写明：提交列表、审查结论与轮数、测试数量、演练的三个数字、pending() 是否为空、登记未修的条目数。

=====
