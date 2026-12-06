# 03_test_generation

| 项 | 值 |
|---|---|
| 序号 | 03 |
| 事件 | test_generation(TEST 生成,协议第 12 节第 10 步;事先有条件批准) |
| 收到时间(UTC) | 2026-12-06 15:26:16 UTC |
| 收到时间(JST) | 2026-12-07 00:26:16 JST |
| 时间来源 | 收到正式运行指令后本会话执行的第一条命令 `date -u` 与 `TZ=Asia/Tokyo date` 的输出(`Sun Dec  6 15:26:16 UTC 2026` / `Mon Dec  7 00:26:16 JST 2026`);消息本身不带时间戳 |
| 条件 | Owner 原话(消息第(二)项):「条件(代码判定):metrix/e2/results/selection_freeze_record.json 的 mode 等于 "formal",且 early_stop.stop 等于 null。」对应下面代码块的两个 json_equals 条件:第一个 = mode 等于 "formal";第二个 = early_stop.stop 等于 null(代码块照 RUNBOOK 第 4 节「推荐的条件」原文) |
| 条件说明 | Owner 的附加条件(消息第四部分 B 的 (1)–(4))不写成代码条件:由 Executor 在停点 B 按已推送的选择冻结记录核对,读数写入 metrix/e2/reports/STOP_B_REPORT.md;任何一项不成立或读不出时不运行 TEST(消息第五部分第 1 项) |
| 运行环境 | Owner 租用的 A100 主机(Runpod 容器,主机名 `24561603b642`,设备 `NVIDIA A100 80GB PCIe`),工作目录 /root/OpenMythos |
| 证据文件 | 消息原文:`metrix/e2/tasks/E2_FORMAL_RUN_OWNER_MESSAGE.md`(提交 e329a2e14be4918920ffaec848021e10e6258db3,已推送) |
| 格式 | 按 `metrix/e2/approvals/TEMPLATE.md` |
| 原文排列 | 两行 ===== 之间为正式运行指令全文(上述证据文件中「以下为消息原文」之后的部分),由脚本原样取出,未改动 |

```approval-conditions
[{"kind": "json_equals", "path": "metrix/e2/results/selection_freeze_record.json", "field": "mode", "value": "formal"},
 {"kind": "json_equals", "path": "metrix/e2/results/selection_freeze_record.json", "field": "early_stop.stop", "value": null}]
```

以下两条分隔线之间为消息全文,原文,未改动。

=====

读 CLAUDE.md、metrix/CLAUDE.md（含第 11 节）、metrix/e2/RUNBOOK_A100_E2.md（全文）、metrix/e2/METRIX_E2_PROTOCOL.md 第 9、11.2、12、14、16 节、metrix/e2/approvals/TEMPLATE.md、metrix/e1-pilot/tasks/IMPL_C1_RULING.md（防范对象）。

这是 METRIX-E2 的正式运行指令（一整段任务：除本消息第四部分写明的停点之外不停）。你现在运行在 Owner 租用的 A100 主机上（Runpod 容器，root 用户，只有 Container disk）。你是 Executor，严格按 RUNBOOK_A100_E2.md 执行，不改任何代码、协议、冻结文件或文档。不得 force push，不推送标签，不经 PR，不改写历史，不删除任何文件。不得停止或重启这台机器。

Owner 的批准（本消息即批准原文，共三项）：
（一）gpu_rental：Owner 批准租用单张 NVIDIA A100 80GB 运行 E2 冻结的方案（含段 T 的 GPU 试跑），GPU 上限 H = 11.0 小时。无条件。
（二）test_generation：Owner 事先有条件批准 TEST 生成。条件（代码判定）：metrix/e2/results/selection_freeze_record.json 的 mode 等于 "formal"，且 early_stop.stop 等于 null。
（三）test_evaluation：Owner 事先有条件批准 TEST 评测。条件（代码判定）：metrix/e2/results/st10_record.json、metrix/e2/audit/st10_test_counts.json、metrix/e2/audit/st10_d1_test_exclusions.json 三个文件都已推送。
（二）（三）另有 Owner 的附加条件，由你在停点 B 按已推送的记录核对，见第四部分 B；附加条件不成立时不运行 TEST，停下等待。

Review Gate 的裁决（2026-12-06，作用范围：E2 直至结束）：
1. 解释裁决补丁接受：最新提交 68a9a5bd01ff6c1dc9aa93ebe5fabe04120d0387；Review Gate 自行运行 pending() 得到 []，13 条解释均为 ACCEPTED；五个冻结文件与 PROTOCOL_FROZEN 自 c5bf619 起未改动；91db9f3 之后 metrix/e2/ 以外无改动；a35dff1 之后没有改动 src 下的代码。
2. 写标记之后缺字段时记为 IMPLEMENTATION_FAIL（不是 BLOCKED）：接受现状，不改代码。写标记之前的核对已覆盖同样的字段。
3. 其余三种 ST10（v1b 哈希不符、行位置相交、D2 TEST 不足 700）不写 st10 记录：不扩大范围，不改代码。纪律代替：任何 ST10 之后不得第二次运行 test-generate。
4. 证据提交 8d0c5d2 的 Claude-Session 尾行写错：接受，不改写历史。
5. v1 的裁决 R1 至 R9 按 RUNBOOK 第 5.6 节适用。

一、开始前的核对（任一项不符即停下报告，不要自行修正）
1. git rev-parse HEAD 等于 68a9a5bd01ff6c1dc9aa93ebe5fabe04120d0387，分支 metrix-e2，工作区干净，不是浅克隆。
2. git ls-remote origin refs/tags/metrix-e2-frozen 的输出以 5d9cd85cc5c48da42571060f4b583b65f3584b1f 开头。
3. RUNBOOK 第 3.0 节 (c) 的机器核对与第 3.1 节的核对全部通过（含 pending: None、git push --dry-run origin metrix-e2 成功）；你在名为 metrix 的 tmux 会话中运行；code-reviewer 与 data-auditor 两个 subagent 已加载，tools 行与仓库定义一致。
4. 运行 curl -s https://api.github.com/repos/leotree2020/OpenMythos/rules/branches/metrix-e2 ，完整输出追加到 env.txt。输出是规则列表而其中没有 deletion 或没有 non_fast_forward（含空列表）：停下报告。接口读不到（限流、网络）：写明原因，继续。

二、开始前的证据提交（在 gpu-trial 之前；各自只 git add 一个明确路径，核对 git diff --cached --stat，普通推送）
1. 收到本消息后本会话的第一条命令是 date -u 与 TZ=Asia/Tokyo date。把本消息原文与这两个时间存为 metrix/e2/tasks/E2_FORMAL_RUN_OWNER_MESSAGE.md，提交并推送。
2. 按 approvals/TEMPLATE.md 写 metrix/e2/approvals/02_gpu_rental.md（条件「无」），单独提交并推送。RUNBOOK 第 3.5 节的核对必须为 RESULT: PASS。
3. 写 metrix/e2/approvals/03_test_generation.md 与 04_test_evaluation.md，approval-conditions 代码块照 RUNBOOK 第 4 节「推荐的条件」原文，「条件」一行写上面（二）（三）的原话与对应；各自单独提交并推送。三个批准文件两行 ===== 之间都放本消息全文。

三、执行
1. 依次执行 RUNBOOK 第 3.2、3.3、3.4、3.5 节，然后第 3.6 节的 gpu-trial。
2. gpu-trial 为 PASS：不等待，先再做一次 git push --dry-run origin metrix-e2（成功才继续），然后发送第 3.7 节的 formal。
3. formal 运行期间不在本克隆中做任何 git 操作，不启动会写入仓库的其它命令。
4. formal 结束后按 RUNBOOK 的结束方式处理（第 5.5 节的证据提交等），到达第四部分的相应停点。

四、停点（报告内容按 RUNBOOK 第 8 节）
T. gpu-trial 为 BLOCKED，或第 1 步的机器核对拒绝：报告，等待。不得在本机重做试跑。
A. formal 带停止码停止（ST23 至 ST27 除外）、不带停止码停止或崩溃：按 RUNBOOK 第 5 节处理并报告，等待。
B. formal 以 RESULT: PASS 结束：做完证据提交，按 RUNBOOK 第 8 节「停点 B 的报告内容」写出报告并存为 metrix/e2/reports/STOP_B_REPORT.md，提交并推送（证据提交）。然后从已推送的 selection_freeze_record.json 核对 Owner 的附加条件，把每一项的读数写进报告：
   (1) F-seq 可比较；
   (2) F-rep4、F-rep1、F-cons、A-seq 这四个做法中可比较的 ≥ 3 个；
   (3) 三个种子的 Z 的 (i)(ii) 全部成立，相等性核对 E2、E3 全部成立；
   (4) 累计 GPU 秒数（不含段 T）+ 1.204 × 3600 ≤ 0.95 × 11.0 × 3600 = 37,620 秒。
   四项全部成立：不等待，依次执行 RUNBOOK 第 3.9、3.10、3.11 节（各节自己的核对与预期照手册；任何一处不符即停，转 C）。任何一项不成立或读不出：不运行 TEST，停下报告，等待 Owner。
E. ST23 至 ST27：按 RUNBOOK 做第 3.12 节的自检与第 6 节的终止前核对（调用 data-auditor，第一句照 metrix/CLAUDE.md，写入目录为 metrix/e2/audit/），推送后报告，等待。
C. TEST 评测结束或 TEST 路径上的任何停止：按 RUNBOOK 做第 3.12 节的自检与第 6 节的终止前核对，推送后报告，等待。
任何停点都不得删除文件，不得关机；机器的终止由 Owner 在 Review Gate 确认之后执行。

五、TEST 的纪律
1. 没有已推送且条件成立的 test_generation 批准，不运行第 3.9 节；没有已推送且条件成立的 test_evaluation 批准，不运行第 3.11 节；第四部分 B 的附加条件不成立，两者都不运行。
2. TEST 只生成一次、只评一次。任何情况下不得第二次运行 test-generate 或 test-evaluate（含任何 ST10 之后）。
3. TEST 标记提交到结果提交之间：不推送本分支，不在本克隆中做任何 git 操作。
4. 不得用任何会显示 TEST 题目、答案或文本的方式打开 TEST 文件。

六、汇报
每次停下时写明：主机名、设备全名、做到 RUNBOOK 的哪一节、最后的 commit hash、原始输出所在路径。最终报告（停点 C）另加：四个主比较的 Δ、区间、结论词或状态；T1、T3；每个做法的 R、Acq2、D1、D2 与代价（步数、GPU 秒）；RAG 的数值；D1 TEST 每个领域的保留数与排除数；终止前核对的比对项数、不一致数、缺项数；累计 GPU 秒数。任何命令以回溯或 RUNBOOK 没有写明的非 0 退出码结束，或出现 RUNBOOK 与本消息都没有写到的情况：不重跑、不修补，保留输出，报告 Owner。

=====
