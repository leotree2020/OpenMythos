# 05_gpu_trial_redo

| 项 | 值 |
|---|---|
| 序号 | 05 |
| 事件 | gpu_trial_redo(换机器后重做段 T;第 1 次重做) |
| 收到时间(UTC) | 2026-12-07 02:32:56 UTC |
| 收到时间(JST) | 2026-12-07 11:32:56 JST |
| 时间来源 | 收到换机器之后的正式运行指令后本会话执行的第一条命令 `date -u` 与 `TZ=Asia/Tokyo date` 的输出(`Mon Dec  7 02:32:56 UTC 2026` / `Mon Dec  7 11:32:56 JST 2026`);消息本身不带时间戳 |
| 条件 | 无 |
| 被批准的内容 | 消息「Owner 的批准」第(一)项原文:gpu_trial_redo:Owner 批准在这台新机器上重做一次段 T 的 GPU 试跑(第 1 次重做)。无条件。 |
| 运行环境 | Owner 新租用的 A100 主机(Runpod 容器,主机名 `b17f683e0421`,设备 `NVIDIA A100 80GB PCIe`),工作目录 /root/OpenMythos |
| 证据文件 | 消息原文:`metrix/e2/tasks/E2_FORMAL_RERUN_OWNER_MESSAGE.md`(提交 55deffcd6702ff21fb560ff42efc503c1536a5bc,已推送) |
| 格式 | 按 `metrix/e2/approvals/TEMPLATE.md` 与 `reports/TRIAL_MEMORY_PATCH_REPORT.md` 第 6 节的样式 |
| 原文排列 | 两行 ===== 之间为换机器之后的正式运行指令全文(上述证据文件中「以下为消息原文」之后的部分),由脚本原样取出,未改动 |

以下两条分隔线之间为消息全文,原文,未改动。

=====

读 CLAUDE.md、metrix/CLAUDE.md（含第 11 节）、metrix/e2/RUNBOOK_A100_E2.md（全文，含第 3.6a 节）、metrix/e2/METRIX_E2_PROTOCOL.md 第 9、11.2、12、14、16 节、metrix/e2/approvals/TEMPLATE.md、metrix/e2/tasks/E2_FORMAL_RUN_OWNER_MESSAGE.md（下称「原运行指令」）、metrix/e2/reports/TRIAL_MEMORY_PATCH_REPORT.md、metrix/e1-pilot/tasks/IMPL_C1_RULING.md（防范对象）。

这是 METRIX-E2 换机器之后的正式运行指令（一整段任务：除本消息第四部分写明的停点之外不停）。你现在运行在 Owner 新租用的 A100 主机上（Runpod 容器，root 用户，只有 Container disk）。你是 Executor，严格按 RUNBOOK_A100_E2.md 执行，不改任何代码、协议、冻结文件或文档。不得 force push，不推送标签，不经 PR，不改写历史，不删除任何文件。不得停止或重启这台机器。

Owner 的批准（本消息即批准原文）：
（一）gpu_trial_redo：Owner 批准在这台新机器上重做一次段 T 的 GPU 试跑（第 1 次重做）。无条件。
（二）已入库的批准继续有效，Owner 在此确认适用于这一次租用：02_gpu_rental（H = 11.0 小时）、03_test_generation 与 04_test_evaluation（有条件；条件与原运行指令相同）。原运行指令第四部分 B 的四项附加条件照旧，见本消息第四部分 B。

Review Gate 的裁决（2026-12-07，作用范围：E2 直至结束）：
1. 试跑显存补丁接受：诊断（allocated 与 v1b 相同，超出的是一个评测部分之内累积的缓存空闲块）与修正（每批之后释放缓存，不改任何数值路径）接受。Review Gate 核对：最新提交 fef5f01795f78aac9d7be2ce23aa18cbca20093e；src、run_e2.py、tests 与工作提交 a6cac7307d1147d37544e90de76796ad8aea61f8 相同；五个冻结文件与 PROTOCOL_FROZEN 自 c5bf619 起未改动；已入库的 gpu_trial/、approvals/、results/ 自 bf645ea 起未改动；pending() 为 []。
2. 登记项 TM-m3、TM-m8：不在重做之前处理，重做的试跑与预检就是实测。
3. 第一次试跑（主机 24561603b642，BLOCKED，ST20）的记录保留，不作任何结论的证据。
4. 原运行指令中 Review Gate 的裁决第 2 至 5 项继续适用。

一、开始前的核对（任一项不符即停下报告，不要自行修正）
1. git rev-parse HEAD 等于 fef5f01795f78aac9d7be2ce23aa18cbca20093e，分支 metrix-e2，工作区干净，不是浅克隆。git diff --stat a6cac73 HEAD -- metrix/e2/src metrix/e2/run_e2.py metrix/e2/tests 的输出为空。
2. git ls-remote origin refs/tags/metrix-e2-frozen 的输出以 5d9cd85cc5c48da42571060f4b583b65f3584b1f 开头。
3. hostname 不是 24561603b642。git config user.name 与 user.email 不含尖括号。
4. RUNBOOK 第 3.0 节 (c) 的机器核对与第 3.1 节的核对全部通过（含 pending: None、git push --dry-run origin metrix-e2 成功）；你在名为 metrix 的 tmux 会话中运行；code-reviewer 与 data-auditor 两个 subagent 已加载，tools 行与仓库定义一致。
5. 运行 curl -s https://api.github.com/repos/leotree2020/OpenMythos/rules/branches/metrix-e2 ，完整输出追加到 env.txt。输出是规则列表而其中没有 deletion 或没有 non_fast_forward（含空列表）：停下报告。接口读不到：写明原因，继续。

二、开始前的证据提交（在 gpu-trial 之前；各自只 git add 一个明确路径，核对 git diff --cached --stat，普通推送）
1. 收到本消息后本会话的第一条命令是 date -u 与 TZ=Asia/Tokyo date。把本消息原文与这两个时间存为 metrix/e2/tasks/E2_FORMAL_RERUN_OWNER_MESSAGE.md，提交并推送。
2. 按 approvals/TEMPLATE.md 与报告第 6 节的样式写 metrix/e2/approvals/05_gpu_trial_redo.md（条件「无」；两行 ===== 之间放本消息全文），单独提交并推送。approvals check --event gpu_trial_redo 与 --event gpu_rental 都必须为 RESULT: PASS。02、03、04 三个文件不改、不重写。
3. 上一台机器的 command_output 已在仓库 metrix/e2/results/command_output/ 下；本机的输出按 RUNBOOK 第 5.5 节提交时不得覆盖已有文件（文件名冲突即停下报告）。

三、执行
1. 依次执行 RUNBOOK 第 3.2、3.3、3.4、3.5 节，然后按第 3.6a 节发送第 3.6 节的 gpu-trial（记录写到 gpu_trial/redo_01/）。
2. gpu-trial 为 PASS：不等待，先再做一次 git push --dry-run origin metrix-e2（成功才继续），然后发送第 3.7 节的 formal。
3. formal 运行期间不在本克隆中做任何 git 操作，不启动会写入仓库的其它命令。
4. formal 结束后按 RUNBOOK 的结束方式处理，到达第四部分的相应停点。

四、停点（报告内容按 RUNBOOK 第 8 节）
T. gpu-trial 为 BLOCKED，或第 1 步的机器核对拒绝：报告（各部分的 max_memory_reserved、max_memory_allocated、memory_reserved_at_start 与秒数），等待。不得在本机重做试跑。
A. formal 带停止码停止（ST23 至 ST27 除外）、不带停止码停止或崩溃：按 RUNBOOK 第 5 节处理并报告（ST11 时写明预检实测的 t_chk、t_ev 与 estimate_hours），等待。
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
每次停下时写明：主机名、设备全名、做到 RUNBOOK 的哪一节、最后的 commit hash、原始输出所在路径。试跑通过后的第一次报告另加：各评测部分的 max_memory_reserved 与 max_memory_allocated（与第一次试跑对照）、预检实测的 t_chk 与 estimate_hours。最终报告（停点 C）另加：四个主比较的 Δ、区间、结论词或状态；T1、T3；每个做法的 R、Acq2、D1、D2 与代价（步数、GPU 秒）；RAG 的数值；D1 TEST 每个领域的保留数与排除数；终止前核对的比对项数、不一致数、缺项数；累计 GPU 秒数。任何命令以回溯或 RUNBOOK 没有写明的非 0 退出码结束，或出现 RUNBOOK 与本消息都没有写到的情况：不重跑、不修补，保留输出，报告 Owner。

=====
