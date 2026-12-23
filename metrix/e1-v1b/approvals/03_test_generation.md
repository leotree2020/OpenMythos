# 03_test_generation

| 项 | 值 |
|---|---|
| 序号 | 03 |
| 事件 | test_generation(Owner 批准 TEST 生成) |
| 收到时间(UTC) | 2026-12-05 23:44:33 UTC |
| 收到时间(JST) | 2026-12-06 08:44:33 JST |
| 时间来源 | 收到本消息后,本会话执行的第一条命令 `date -u; TZ=Asia/Tokyo date` 的输出;消息本身不带时间戳 |
| 条件 | Owner 原话「条件：Gate 0 为 PASS，Gate D 为 PASS，选择冻结记录已推送且为 formal 模式。」对应:「Gate 0 为 PASS」→ json_equals `metrix/e1-v1b/results/gate0_record.json` 的 `gate0.gate0_status` = "PASS";「Gate D 为 PASS」→ json_equals `metrix/e1-v1b/results/gate_d_record.json` 的 `gate_d.gate_d_status` = "PASS";「选择冻结记录已推送且为 formal 模式」→ json_equals `metrix/e1-v1b/results/selection_freeze_record.json` 的 `mode` = "formal"(json_equals 要求该文件已推送) |
| 运行环境 | Owner 租用的 Runpod A100 主机(容器,root 用户;主机名 `03c8e42e1167`,设备 `NVIDIA A100 80GB PCIe`),工作目录 /root/OpenMythos,tmux 会话 `metrix` |
| 格式 | 按 `metrix/e1-v1b/approvals/TEMPLATE.md`;条件按 `RUNBOOK_A100_V1B.md` 第 4 节给出的写法 |
| 记录依据 | 消息「执行」第 2 项:本文件单独作为证据提交,只 `git add` 本路径,提交并推送;消息原文另存为 `metrix/e1-v1b/tasks/E1V1B_TEST_APPROVAL_OWNER_MESSAGE.md` |
| 原文来源 | 下方原文由脚本从本会话转录文件 `~/.claude/projects/-root-OpenMythos/ed81135b-ad22-41ce-bfeb-1f676ee6cd75.jsonl` 第 499 行 `user` 消息的 `message.content` 写出:客户端把 Owner 粘贴的消息包在一对粘贴标记之间,只去掉这对标记(及其前后的换行),其间文字原样(2904 字节,UTF-8 SHA-256 `e5363e48d582c90fa3e928927edefb582b50af36e93b9af09d8e893937d60f22`),不是手工转抄 |

```approval-conditions
[{"kind": "json_equals", "path": "metrix/e1-v1b/results/gate0_record.json", "field": "gate0.gate0_status", "value": "PASS"},
 {"kind": "json_equals", "path": "metrix/e1-v1b/results/gate_d_record.json", "field": "gate_d.gate_d_status", "value": "PASS"},
 {"kind": "json_equals", "path": "metrix/e1-v1b/results/selection_freeze_record.json", "field": "mode", "value": "formal"}]
```

以下两条分隔线之间为消息全文,原文,未改动。

=====

读 metrix/e1-v1b/RUNBOOK_A100_V1B.md 第 3.8 至 3.12 节、第 4 节、第 6 节，与 metrix/e1-v1b/tasks/E1V1B_FORMAL_RUN_OWNER_MESSAGE.md 第四、五部分。

这是 Owner 在停点 B 的决定（一整段任务：做到停点 C 才停）。分支 metrix-e1-v1b-protocol-v1，最新提交应为 af108bb 开头（formal 的命令输出证据提交），不符就停下报告。

Owner 的批准（本消息即批准原文）：
1. Owner 批准 TEST 生成。条件：Gate 0 为 PASS，Gate D 为 PASS，选择冻结记录已推送且为 formal 模式。事件为 test_generation。
2. Owner 批准 TEST 评测，只评一次。条件：ST10 记录已推送，data-auditor 的 TEST 计数文件已推送。事件为 test_evaluation。

Review Gate 在停点 B 的意见（2026-12-06，依据已推送的记录）：Gate D PASS、D2 QUALIFIED；Gate 0 PASS；L 的配置选择选中 3e-4（1e-4 为 NEVER）；F、A、L 各 3 个种子在 0.70 与 0.80 全部 REACHED，没有方法内提前结束，没有 ST21、ST22；TEST 清单 18 个 checkpoint；累计 GPU 12,451 秒。没有发现需要阻止 TEST 的情况。

执行：
1. 收到本消息后先运行 date -u 与 TZ=Asia/Tokyo date。把本消息原文与这两个时间存为 metrix/e1-v1b/tasks/E1V1B_TEST_APPROVAL_OWNER_MESSAGE.md，单独提交并推送。
2. 按 RUNBOOK 第 4 节写两份批准，各自单独提交并推送：approvals/03_test_generation.md（approval-conditions 用第 4 节给出的三个 json_equals 条件）；approvals/04_test_evaluation.md（approval-conditions 用第 4 节给出的两个 file_pushed 条件）。「条件」一行写明 Owner 的原话与各条件的对应。两行 ===== 之间放本消息全文。
3. 依次执行第 3.9 节（TEST 生成）、第 3.10 节（data-auditor 的 L6、L8 TEST 计数，调用的第一句照 metrix/CLAUDE.md，写入目录 metrix/e1-v1b/audit/）、第 3.11 节（TEST 评测，只评一次）、第 3.12 节（终止前自检）与第 6 节（data-auditor 的终止前核对），每一步按 RUNBOOK 提交并推送。
4. 任何一步被拒绝、停止或崩溃：不重跑、不修补，按 RUNBOOK 第 5 节与停点 C 处理（写出 TEST 标记之后的停止：TEST 视为已评，不重跑）。
5. TEST 标记提交到结果提交之间：不推送本分支，不在本克隆中做任何 git 操作。不得用任何会显示 TEST 题目、答案或文本的方式打开 TEST 文件。
6. 到停点 C 停下，报告：T1–T3；主比较（TEST，t = 0.80，D1-diff 的 Δ(A−F) 与 Δ(L−F)，点估计、97.5% 区间、三个种子的方向、结论词）；TEST 匹配验证（各方法在 0.80 与 0.70 的 Acq_TEST 及与 F 之差）；其余 TEST 比较的结论词（含 D2 与只报告的 D2c）；最终状态；终止前核对的结论与三个数；累计 GPU 秒数；最后的 commit hash。不要删除任何文件，不要关机。

=====
