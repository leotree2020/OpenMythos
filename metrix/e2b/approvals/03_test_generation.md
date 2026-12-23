# 03_test_generation

| 项 | 值 |
|---|---|
| 序号 | 03 |
| 事件 | test_generation(TEST 生成;正式运行指令「Owner 的批准」第(二)项,事先有条件的批准) |
| 收到时间(UTC) | 2026-12-08 01:30:34 UTC |
| 收到时间(JST) | 2026-12-08 10:30:34 JST |
| 条件 | Owner 原话:「metrix/e2b/results/selection_freeze_record.json 的 mode 等于 "formal"，且 early_stop.stop 等于 null。」对应:条件代码块第 1 项 json_equals(path metrix/e2b/results/selection_freeze_record.json,field mode,value "formal");第 2 项 json_equals(同一 path,field early_stop.stop,value null)。代码块照 RUNBOOK 第 4 节「推荐的条件」原文 |
| 时间来源 | 收到正式运行指令后本会话执行的第一条命令 `date -u` 与 `TZ=Asia/Tokyo date` 的输出(`Tue Dec  8 01:30:34 UTC 2026` / `Tue Dec  8 10:30:34 JST 2026`;`metrix/e2b/tasks/E2B_FORMAL_RUN_OWNER_MESSAGE.md` 第 3–4 行) |
| 运行环境 | Owner 租用的 Runpod 容器,主机名 `4b283c44b2d8`,设备 `NVIDIA A100 80GB PCIe`,工作目录 /root/OpenMythos |
| 证据文件 | `metrix/e2b/tasks/E2B_FORMAL_RUN_OWNER_MESSAGE.md`(提交 a2bfbf24668e7a859a0b61f10a970238e0fde38c,已推送) |
| 格式 | 按 `metrix/e2b/approvals/TEMPLATE.md` |
| 附加条件 | 正式运行指令「Owner 的批准」末段与第四部分 B:附加条件 (1)–(4) 由 Executor 在停点 B 按已推送的记录核对(不是代码判定的条件);不成立时不运行 TEST |

```approval-conditions
[{"kind": "json_equals", "path": "metrix/e2b/results/selection_freeze_record.json", "field": "mode", "value": "formal"},
 {"kind": "json_equals", "path": "metrix/e2b/results/selection_freeze_record.json", "field": "early_stop.stop", "value": null}]
```

以下两条分隔线之间为 Owner 正式运行指令的全文,原文,未改动。

=====
读 CLAUDE.md、metrix/CLAUDE.md（含第 11、12 节）、metrix/e2b/RUNBOOK_A100_E2B.md（全文）、metrix/e2b/METRIX_E2B_PROTOCOL.md 第 6、9、11、12、14、16 节、metrix/e2b/approvals/TEMPLATE.md、metrix/e1-pilot/tasks/IMPL_C1_RULING.md（防范对象）。

这是 METRIX-E2B 的正式运行指令（一整段任务：除本消息第四部分写明的停点之外不停）。你现在运行在 Owner 租用的 A100 主机上（Runpod 容器，root 用户，只有 Container disk）。你是 Executor，严格按 RUNBOOK_A100_E2B.md 执行，不改任何代码、协议、冻结文件或文档。不得 force push，不推送标签，不经 PR，不改写历史，不删除任何文件。不得停止或重启这台机器。

Owner 的批准（本消息即批准原文，共三项）：
（一）gpu_rental：Owner 批准租用单张 NVIDIA A100 80GB 运行 E2B 冻结的方案（含段 T 的 GPU 试跑），GPU 上限 H = 12.0 小时。无条件。
（二）test_generation：Owner 事先有条件批准 TEST 生成。条件（代码判定）：metrix/e2b/results/selection_freeze_record.json 的 mode 等于 "formal"，且 early_stop.stop 等于 null。
（三）test_evaluation：Owner 事先有条件批准 TEST 评测。条件（代码判定）：metrix/e2b/results/st10_record.json、metrix/e2b/audit/st10_test_counts.json、metrix/e2b/audit/st10_d1_test_exclusions.json 三个文件都已推送。
（二）（三）另有 Owner 的附加条件，由你在停点 B 按已推送的记录核对，见第四部分 B；附加条件不成立时不运行 TEST，停下等待。

Review Gate 的裁决（2026-12-08，作用范围：E2B 直至结束）：
1. 解释裁决补丁接受：最新提交 cbc1641b2f4432bb48e6f380a32f1fc84c236c64；Review Gate 自行运行 pending() 得到 []；五个冻结文件与 PROTOCOL_FROZEN 自 c97a87e 起未改动；7c697d6 之后 metrix/e2b/ 以外无改动；相对 45b50f6，src、run_e2b.py、tests 的差异只有 interpretations.py 与 tests/test_testgate.py 两个文件。
2. E2B-I2 裁决说明中的「约 1.97」：不改；SB2 直接测到的比值是 15.67 / 8.08 ≈ 1.94，1.97 用的是协议中 P1 之后的推算值 15.93，结论不受影响。
3. RUNBOOK 开头前提第 2 项仍写解释为 PENDING：以本消息第 1 项为准，RUNBOOK 不改。
4. 任何 ST10 之后不得第二次运行 TEST 生成；写标记之后缺字段记为 IMPLEMENTATION_FAIL：沿用 E2 的裁决。v1 的裁决 R1 至 R9 按 RUNBOOK 第 5.6 节适用。
5. 本机的命令输出在 metrix/e2b/results/ 下，是新目录；按 RUNBOOK 第 5.5 节的方法核对不与已有文件冲突，冲突即停下报告。

一、开始前的核对（任一项不符即停下报告，不要自行修正）
1. git rev-parse HEAD 等于 cbc1641b2f4432bb48e6f380a32f1fc84c236c64，分支 metrix-e2，工作区干净，不是浅克隆。
2. git ls-remote origin refs/tags/metrix-e2b-frozen 的输出以 89c64b089e7917541cfb36f6dc6daad5dfad1f1d 开头。
3. git config user.name 与 user.email 不含尖括号。
4. RUNBOOK 第 3.0 节 (c) 的机器核对与第 3.1 节的核对全部通过（含 pending: None、git push --dry-run origin metrix-e2 成功）；你在名为 metrix 的 tmux 会话中运行；code-reviewer 与 data-auditor 两个 subagent 已加载，tools 行与仓库定义一致。
5. 运行 curl -s https://api.github.com/repos/leotree2020/OpenMythos/rules/branches/metrix-e2 ，完整输出追加到 env.txt。输出是规则列表而其中没有 deletion 或没有 non_fast_forward（含空列表）：停下报告。接口读不到：写明原因，继续。

二、开始前的证据提交（在 gpu-trial 之前；各自只 git add 一个明确路径，核对 git diff --cached --stat，普通推送）
1. 收到本消息后本会话的第一条命令是 date -u 与 TZ=Asia/Tokyo date。把本消息原文与这两个时间存为 metrix/e2b/tasks/E2B_FORMAL_RUN_OWNER_MESSAGE.md，提交并推送。
2. 按 approvals/TEMPLATE.md 写 metrix/e2b/approvals/02_gpu_rental.md（条件「无」），单独提交并推送。RUNBOOK 第 3.5 节的核对必须为 RESULT: PASS。
3. 写 metrix/e2b/approvals/03_test_generation.md 与 04_test_evaluation.md，approval-conditions 代码块照 RUNBOOK 第 4 节「推荐的条件」原文，「条件」一行写上面（二）（三）的原话与对应；各自单独提交并推送。三个批准文件两行 ===== 之间都放本消息全文。

三、执行
1. 依次执行 RUNBOOK 第 3.2、3.3、3.4、3.5 节，然后第 3.6 节的 gpu-trial（E2B 的第一次试跑，不需要 gpu_trial_redo 批准）。
2. gpu-trial 为 PASS：不等待，先再做一次 git push --dry-run origin metrix-e2（成功才继续），然后发送第 3.7 节的 formal。
3. formal 运行期间不在本克隆中做任何 git 操作，不启动会写入仓库的其它命令。
4. formal 结束后按 RUNBOOK 的结束方式处理（第 5.5 节的证据提交等），到达第四部分的相应停点。

四、停点（报告内容按 RUNBOOK 第 8 节）
T. gpu-trial 为 BLOCKED，或第 1 步的机器核对拒绝：报告（各部分的 max_memory_reserved、max_memory_allocated 与秒数，两种检查分别列出），等待。不得在本机重做试跑。
A. formal 带停止码停止（ST23 至 ST27 除外）、不带停止码停止或崩溃：按 RUNBOOK 第 5 节处理并报告（ST11 时写明预检实测的 t_coarse、t_fine、t_ev 与 estimate_hours），等待。
B. formal 以 RESULT: PASS 结束：做完证据提交，按 RUNBOOK 第 8 节「停点 B 的报告内容」写出报告并存为 metrix/e2b/reports/STOP_B_REPORT.md，提交并推送（证据提交）。然后从已推送的 selection_freeze_record.json 与各 run 记录核对 Owner 的附加条件，把每一项的读数写进报告：
   (1) F-seq 可比较；
   (2) F-rep4、F-rep1、F-cons、A-seq 这四个做法中可比较的 ≥ 3 个；
   (3) 三个种子的 Z 的 (i)(ii) 全部成立，相等性核对 E2、E3 全部成立；
   (4) 累计 GPU 秒数（不含段 T）加上协议第 13 节 TEST 段的上限估算（写出该值）≤ 0.95 × 12.0 × 3600 = 41,040 秒。
   四项全部成立：不等待，依次执行 RUNBOOK 第 3.9、3.10、3.11 节（各节自己的核对与预期照手册；任何一处不符即停，转 C）。任何一项不成立或读不出：不运行 TEST，停下报告，等待 Owner。
E. ST23 至 ST27：按 RUNBOOK 做第 3.12 节的自检与第 6 节的终止前核对（调用 data-auditor，第一句照 metrix/CLAUDE.md，写入目录为 metrix/e2b/audit/），推送后报告，等待。
C. TEST 评测结束或 TEST 路径上的任何停止：按 RUNBOOK 做第 3.12 节的自检与第 6 节的终止前核对，推送后报告，等待。
任何停点都不得删除文件，不得关机；机器的终止由 Owner 在 Review Gate 确认之后执行。

五、TEST 的纪律
1. 没有已推送且条件成立的 test_generation 批准，不运行第 3.9 节；没有已推送且条件成立的 test_evaluation 批准，不运行第 3.11 节；第四部分 B 的附加条件不成立，两者都不运行。
2. TEST 只生成一次、只评一次。任何情况下不得第二次运行 TEST 生成或 test-evaluate（含任何 ST10 之后）。
3. TEST 标记提交到结果提交之间：不推送本分支，不在本克隆中做任何 git 操作。
4. 不得用任何会显示 TEST 题目、答案或文本的方式打开 TEST 文件。

六、汇报
每次停下时写明：主机名、设备全名、做到 RUNBOOK 的哪一节、最后的 commit hash、原始输出所在路径。试跑通过后的第一次报告另加：两种检查各自的 max_memory_reserved、max_memory_allocated 与秒数；预检实测的 t_coarse、t_fine 与 estimate_hours。停点 B 的报告另加：每个 run 的转逐步的步、s*、停止值与状态；F-seq 三个种子的遗忘量。最终报告（停点 C）另加：四个主比较的 Δ、区间、结论词或状态；T1、T3；每个做法的 R、Acq2、D1、D2 与代价（步数、GPU 秒）；RAG 的数值；学习量匹配的结果；D1 TEST 每个领域的保留数与排除数；终止前核对的比对项数、不一致数、缺项数；累计 GPU 秒数。任何命令以回溯或 RUNBOOK 没有写明的非 0 退出码结束，或出现 RUNBOOK 与本消息都没有写到的情况：不重跑、不修补，保留输出，报告 Owner。
=====
