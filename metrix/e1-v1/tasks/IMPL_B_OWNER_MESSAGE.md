# IMPL_B_OWNER_MESSAGE

| 项 | 值 |
|---|---|
| 内容 | Owner 的阶段 B 指令(Implementation Task Order V1.0 第 10 节阶段 B),含 Review Gate 对阶段 A 的裁决(2026-11-29)与阶段 B 的额外要求 |
| 收到时间(UTC) | 2026-11-29 06:03:44 UTC |
| 收到时间(JST) | 2026-11-29 15:03:44 JST |
| 时间来源 | 收到本消息后,本会话执行的第一条命令 `date -u +"%Y-%m-%d %H:%M:%S UTC"; TZ=Asia/Tokyo date +"%Y-%m-%d %H:%M:%S JST"` 的输出;消息本身不带时间戳。另:本会话转录文件 `~/.claude/projects/-home-user-OpenMythos/<session>.jsonl` 第一行 `queue-operation` 的 `timestamp` 为 `2026-11-29T06:03:38.741Z`(消息进入会话队列的时间),只作参考 |
| 运行环境 | Claude Code 云端容器(主机名 `vm`,CPU only,没有 GPU),工作目录 /home/user/OpenMythos |
| 分支核对 | 收到时 `git fetch origin metrix-e1-v1-protocol-v1` 后 `FETCH_HEAD` = `6726dc6baa0804dcc7c635a6ad4e4acbabba759c`,与消息一致 |
| 记录依据 | 消息第三段:本文件连同阶段 A 报告提交的推送输出,作为一个证据提交先提交并推送 |
| 阶段 A 报告提交的推送输出 | 见 `reports/impl/b/push_stage_a_report_commit.txt`(说明:该次推送的原始 `git push` 输出只在上一会话的最终回复中给出,本容器是新建的,没有那段输出;该文件改为记录本会话可得的证据:`git ls-remote` 与 GitHub 的分支活动记录) |

以下两条分隔线之间为消息原文,未改动。

=====

读 CLAUDE.md、metrix/CLAUDE.md、metrix/e1-v1/METRIX_E1V1_PROTOCOL.md、metrix/e1-v1/PROTOCOL_FROZEN、metrix/e1-v1/tasks/E1V1_IMPLEMENTATION_TASK_ORDER_V1.md、metrix/e1-v1/reports/impl/IMPL_A_REPORT.md、metrix/e1-pilot/tasks/IMPL_C1_RULING.md（防范对象）。

执行 Implementation Task Order 第 10 节的阶段 B。分支 metrix-e1-v1-protocol-v1，最新提交应为 6726dc6baa0804dcc7c635a6ad4e4acbabba759c，不符就停下报告。只做普通推送，不得 force push，不推送标签，不经 PR。全程只用 CPU，不下载或加载模型权重，不训练真实模型，不生成或读取任何 TEST。

第一步：把本消息原文与收到它的时间（JST 与 UTC）存为 metrix/e1-v1/tasks/IMPL_B_OWNER_MESSAGE.md，连同阶段 A 报告提交的推送输出，作为一个证据提交先提交并推送。第 0 步照旧。

Review Gate 对阶段 A 的裁决（2026-11-29，作用范围：E1-V1 直至结束；原文记入 IMPL_B_REPORT.md）：
1. V1-I1 至 V1-I6 全部接受。在阶段 B 的第一个工作提交中把它们的 status 设为「ACCEPTED（Review Gate 2026-11-29）」。
2. V1-I5 补充：第 10 步的 L8 TEST 计数，Executor 与 data-auditor 都按 V1-I5 的定义（文本与 640 个字符串都用 str.lower()，前后字符在小写后的文本上判断）；调用 data-auditor 时把这一定义原文写进调用文字。
3. data-auditor 定义中「L1–L6」改为「当前阶段的全部泄漏检查（E1-V1 为 L1–L8）」：确认，不改回。
4. 测试 15 中读入 MMLU test parquet 全部字节并改动一个字节的用例：不属于读取 TEST（没有解码任何一行），不记为使结果作废的偏差；阶段 B 把该用例改为对人造文件或 DEV 来源文件做篡改，测试代码此后不得打开任何 TEST 来源文件的内容（整文件 sha256 与文件尾行数除外）。
5. 批准文件必须含「条件」一行，解析时强制；无条件的批准写「条件：无」。approvals/TEMPLATE.md 与 approvals/01_implementation_task_order.md 同步（01 补「条件：无」属于格式补全，在第一个工作提交中完成并说明）。

阶段 B 的额外要求（Task Order 第 5、6 节之外）：
6. 测试 2（训练中途评测不改变训练）必须覆盖 F、L、A 三种方法，并覆盖「评测后保存 checkpoint」与「评测后不保存」两种情形。
7. D2 打分：测试用分词器确认 " A"、" B"、" C"、" D" 各为单个 token，并贴出四个 token id；不是单个 token 即 HALTED。
8. 新出现的协议解释继续登记为 V1-I<序号>，PENDING，列入报告交 Review Gate。

修改次数上限按 Task Order 第 9 节：每个提交两份审查各最多 2 轮；本阶段提交总数以 6 个为上限；只修 BLOCKER 与实质性 MAJOR，其余登记。额度不足时在提交之间停下。

阶段 B 结束后停下，提交报告，等待阶段 C 的指令。最终回复写明：提交列表、两份审查的结论与轮数、测试数量、登记未修的条目数、需要 Review Gate 决定的事项。

=====
