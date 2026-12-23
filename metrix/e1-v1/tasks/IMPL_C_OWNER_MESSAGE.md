# IMPL_C_OWNER_MESSAGE

| 项 | 值 |
|---|---|
| 内容 | Owner 的阶段 C 指令(Implementation Task Order V1.0 第 10 节阶段 C),含 Review Gate 对阶段 B 的裁决(2026-11-29,第 1–9 项)与阶段 C 的任务和额外要求(第 10–14 项) |
| 收到时间(UTC) | 2026-11-29 08:11:34 UTC |
| 收到时间(JST) | 2026-11-29 17:11:34 JST |
| 时间来源 | 收到本消息后,本会话执行的第一条命令 `date -u '+%Y-%m-%d %H:%M:%S UTC'; TZ=Asia/Tokyo date '+%Y-%m-%d %H:%M:%S JST'` 的输出;消息本身不带时间戳。另:本会话转录文件 `~/.claude/projects/-home-user-OpenMythos/<session>.jsonl` 第一行 `queue-operation` 的 `timestamp` 为 `2026-11-29T08:11:27.613Z`(消息进入会话队列的时间),只作参考 |
| 运行环境 | Claude Code 云端容器(主机名 `vm`,CPU only,没有 GPU),工作目录 /home/user/OpenMythos |
| 分支核对 | 收到时 `git fetch origin metrix-e1-v1-protocol-v1` 后 `FETCH_HEAD` = `cb738d6a596f7ff4670e75b00039d563d0600f46`,与消息一致 |
| 原文来源 | 下方原文由脚本从上述转录文件第一行的 `content` 字段原样写出(5260 字节),不是手工转抄 |
| 记录依据 | 消息第三段:本文件连同阶段 B 报告提交的推送记录,作为一个证据提交先提交并推送 |
| 阶段 B 报告提交的推送记录 | 见 `reports/impl/c/push_stage_b_report_commit.txt`(该次推送的原始 `git push` 输出只在上一会话的最终回复中给出,本容器是新建的,没有那段输出;按本消息第 6 项的做法,改为记录 `git ls-remote` 与 GitHub 的分支活动记录:before=40b85ee1…、after=cb738d6a…、activity_type=push) |

以下两条分隔线之间为消息原文,未改动。

=====

读 CLAUDE.md、metrix/CLAUDE.md、metrix/e1-v1/METRIX_E1V1_PROTOCOL.md、metrix/e1-v1/PROTOCOL_FROZEN、metrix/e1-v1/tasks/E1V1_IMPLEMENTATION_TASK_ORDER_V1.md、metrix/e1-v1/reports/impl/IMPL_B_REPORT.md、metrix/e1-pilot/tasks/IMPL_C1_RULING.md（防范对象）、metrix/e1-pilot/RUNBOOK_A100.md。

执行 Implementation Task Order 第 10 节的阶段 C。分支 metrix-e1-v1-protocol-v1，最新提交应为 cb738d6a596f7ff4670e75b00039d563d0600f46，不符就停下报告。只做普通推送，不得 force push，不推送标签，不经 PR。全程只用 CPU，不下载或加载模型权重，不训练真实模型，不生成或读取任何 TEST。

第一步：把本消息原文与收到它的时间（JST 与 UTC）存为 metrix/e1-v1/tasks/IMPL_C_OWNER_MESSAGE.md，连同阶段 B 报告提交的推送记录，作为一个证据提交先提交并推送。第 0 步照旧。

Review Gate 对阶段 B 的裁决（2026-11-29，作用范围：E1-V1 直至结束；原文记入 IMPL_C_REPORT.md）：
1. V1-I7 至 V1-I24 全部接受。在阶段 C 的第一个工作提交中把它们的 status 设为「ACCEPTED（Review Gate 2026-11-29）」。其中：
   - V1-I17：TEST 只评可比较的 (方法, t) 的夹逼 checkpoint，接受。
   - V1-I21：inconclusive 属于四个结论词之一，主比较为 inconclusive 时最终状态仍为 PASS。最终报告须写明「PASS 表示实验得到了有效的比较结果，不表示任何方法更优」。
   - V1-I22：TEST 生成与 TEST 评测是两次批准，各自入库；另需已推送且为 PASS 的 Gate 0 与 Gate D 记录。接受。
   - V1-I23：TEST 上 F@d0、S、Y 只评 qa 与 em；协议修改 A4 要求的「S、Y 与 F 在 d0 的 D1、D2 并列报告」由 DEV 上的值满足。接受。
   - V1-I24：data-auditor 的计数放在 audit/st10_test_counts.json，由 ST10 闸门读取并由 TEST 标记绑定 sha256。接受；DATA_MANIFEST.json 不改，差异记在解释中。
2. IB-1：generated fixture 对 eval_sets.jsonl 的 test 行按行首字节匹配并计数，属于「解析 split 字段、计数」，不是读取 TEST。接受。
3. IB-24：改为 Pilot 的做法。第 11 步只在开始（提交 TEST 标记时）与结束（提交结果时）fetch 并要求 HEAD 等于远端最新提交；其间每个模型的 TEST 评测只在本地核对 HEAD 仍是本会话的标记提交，不 fetch。补测试。RUNBOOK 写明「TEST 标记提交到结果提交之间任何人不得推送本分支」。
4. IB-37：主比较中每个种子的 CI 也用 97.5%。接受，登记为新的解释并设为 ACCEPTED。
5. 测试 14：对真实冒烟输出的检查在本阶段完成。确认。
6. 阶段 A 报告提交的推送 stdout 无法取得，以远端分支头与 GitHub 的推送活动记录代替。接受。
7. IB-55：以协议第 10 节第 6 步为准。ST3 触发时停止，不再运行任何训练（含 F 的种子 202、303 与 L、A、S、Y）。代码与该读法不一致就改，并补测试。
8. IB-47：在本阶段补核对。TEST 标记中 N 的 state_sha256 必须等于已推送的 results/n_dev_record.json 中记录的 N 的 state_sha256，不等即拒绝。补测试。
9. IA-1：在本阶段第一个工作提交中删除 frozen.load 的两个多余参数；若删除会牵动已审查的接口较多，则保留并说明原因。

阶段 C 的任务（Task Order 第 7、8、11 节）与额外要求：
10. run_v1.py：formal / smoke / test-generate / test-evaluate / termination-check。
11. CPU 冒烟测试：第 1–9 步；人造的学习量与损伤序列驱动第 6.4–6.8、9.3–9.4 节的完整计算；TEST 路径只测拒绝。
12. 终止前核对的演练：冒烟输出推送到临时的本地裸仓库后，data-auditor 在只含该仓库的新克隆中，用自写脚本从逐单位值重算 reported_values 的全部汇总值并逐项比对；报告比对项数、不一致数、清单缺项数（要求后两者为 0）。
13. RUNBOOK_A100_V1.md：按 Task Order 第 8 节。另写明：(a) Runpod 的具体做法（只用 Container disk ≥ 600 GB、不加 volume；运行期间不得 Stop；余额须足够全程；模板选 CUDA ≥ 13.0）；(b) approvals 的写法，含 TEST 生成与 TEST 评测的有条件批准如何**事先**入库、条件用哪些记录字段判定，以及 Owner 选择逐次人工批准时的做法；(c) 预计时长与费用，按每小时 2.14 美元另加磁盘费用估算；(d) 第 13 步终止前核对通过并推送之后，Owner 才可终止机器。
14. 冒烟的小模型配置写明 sha256；确定性模式下算子报错时停下报告，不得关闭确定性。

修改次数上限按 Task Order 第 9 节：每个提交两份审查各最多 2 轮；本阶段提交总数以 6 个为上限；只修 BLOCKER 与实质性 MAJOR，其余登记。RUNBOOK 为纯文档提交时只送 code-reviewer。额度不足时在提交之间停下。

阶段 C 验收通过后停下，状态写为 IMPLEMENTATION_READY，等待 Owner 关于租用 A100 的决定。最终回复写明：提交列表、审查的结论与轮数、测试数量、冒烟各步是否跑通、终止前核对演练的三个数字、登记未修的条目数、需要 Review Gate 或 Owner 决定的事项。

=====
