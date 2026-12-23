# 03_gpu_rental

| 项 | 值 |
|---|---|
| 序号 | 03 |
| 事件 | gpu_rental(Owner 批准为重跑新租单张 NVIDIA A100 80GB 运行 E1-V1 冻结的主方案,GPU 上限 H = 9 小时) |
| 收到时间(UTC) | 2026-12-04 02:13:40 UTC |
| 收到时间(JST) | 2026-12-04 11:13:40 JST |
| 条件 | 无 |
| 条件说明 | 原文写明「无条件」;TEST 生成与 TEST 评测本消息不批准 |
| 时间来源 | 收到本消息后本会话的第一条命令 `date -u; TZ=Asia/Tokyo date` 的输出(`Fri Dec  4 02:13:40 UTC 2026` / `Fri Dec  4 11:13:40 JST 2026`);消息本身不带时间戳 |
| 运行环境 | Owner 租用的 Runpod 容器(主机名 `9bdf7762e697`,root),设备 `NVIDIA A100-SXM4-80GB`(nvidia-smi) |
| 消息原文的另一份 | `metrix/e1-v1/tasks/E1V1_FORMAL_RERUN_OWNER_MESSAGE.md`(提交 5ae00e2ea88f10d48ec2ef526093ee3b0bb8fa05) |

以下两条分隔线之间为 Owner 消息全文,未改动。

=====

读 CLAUDE.md、metrix/CLAUDE.md、metrix/e1-v1/RUNBOOK_A100_V1.md（全文）、metrix/e1-v1/METRIX_E1V1_PROTOCOL.md 第 10、13、14、16 节、metrix/e1-v1/approvals/TEMPLATE.md、metrix/e1-pilot/tasks/IMPL_C1_RULING.md（防范对象）。

这是 METRIX-E1-V1 的重跑指令（第二次正式运行）。第一次正式运行（2026-12-02）因实现缺陷崩溃，已记为作废，记录在 metrix/e1-v1/aborted/run_20261202T062544Z/ 下，不得读取它来代替本次的任何一步，不得移动或修改它。你现在运行在 Owner 租用的 A100 主机上（Runpod 容器，root 用户，只有 Container disk，没有 Volume）。你是 Executor，严格按 RUNBOOK_A100_V1.md 执行，不改任何代码、协议、冻结文件或文档。不得 force push，不推送标签，不经 PR，不改写历史，不删除任何文件。不得停止或重启这台机器。

Owner 的批准（本消息即批准原文）：
Owner 批准为重跑新租单张 NVIDIA A100 80GB 运行 E1-V1 冻结的主方案，GPU 上限 H = 9 小时。无条件。事件为 gpu_rental。
TEST 生成与 TEST 评测本消息不批准；见下面的停点 B。

一、开始前的核对（任一项不符即停下报告，不要自行修正）
1. git rev-parse HEAD 等于 323dd4651a71c01eab02953142b7fd0aae2efe16，分支为 metrix-e1-v1-protocol-v1，工作区干净，不是浅克隆。
2. git rev-parse 'metrix-e1-v1-frozen^{}' 等于 9a19e70e1bc16130368caa00bd1bf6fbc126bc8c（先 git fetch --tags）。
3. code-reviewer 与 data-auditor 两个 subagent 已加载；按 metrix/CLAUDE.md 第 5 节比对仓库中两个 agent 定义与已加载定义的 frontmatter，tools 行不一致即停。
4. git config user.name、user.email 已设置；git push --dry-run origin HEAD:metrix-e1-v1-protocol-v1 成功。
5. 你在名为 metrix 的 tmux 会话中运行。
6. 分支保护：运行 curl -s https://api.github.com/repos/leotree2020/OpenMythos/rules/branches/metrix-e1-v1-protocol-v1 ，把完整输出追加到 env.txt。输出是规则列表且其中没有 deletion 或没有 non_fast_forward：停下报告。接口读不到（限流、网络）：写明原因，继续（Review Gate 另有 Owner 的截图）。

二、开始前的两个证据提交（都在 formal 之前；各自只 git add 一个明确路径，提交前核对 git diff --cached --stat，普通推送）
1. 收到本消息后本会话的第一条命令是 date -u 与 TZ=Asia/Tokyo date。把本消息原文与这两个时间存为 metrix/e1-v1/tasks/E1V1_FORMAL_RERUN_OWNER_MESSAGE.md，提交并推送。
2. 按 approvals/TEMPLATE.md 写 metrix/e1-v1/approvals/03_gpu_rental.md（序号 03；事件 gpu_rental；条件一行为「无」；两行 ===== 之间放本消息全文），单独提交并推送。之后 RUNBOOK 第 3.5 节的核对必须为 RESULT: PASS，且输出显示采用的是 approvals/03_gpu_rental.md。
说明：阶段 D 补丁的报告提交 323dd46 的推送输出为「To https://github.com/leotree2020/OpenMythos   bca5744..323dd46  metrix-e1-v1-protocol-v1 -> metrix-e1-v1-protocol-v1」，随本消息入库，不另作文件。

三、执行
1. RUNBOOK 第 3.1 节的克隆与身份设置已由 Owner 完成，不要重新克隆。从第 3.0 节的 nvidia-smi 与变量文件开始，把 3.0、3.1 要求记录的输出照样写入 env.txt。<work>、<inputs>、venv 放在 /root/metrix-run/ 下；先用 df -h 确认该目录所在分区可用空间 ≥ 600 GB，不足即停下报告。
2. 第 3.0 节的机器核对（CUDA Version ≥ 13.0、单张 A100 80GB、内存 ≥ 64 GB）在第二部分的两个提交之前做；不符即停下报告，不做提交。
3. 设备为 NVIDIA A100 80GB PCIe 或 A100-SXM4-80GB 均可，以代码的 ST8 判定为准。
4. 之后依次执行 RUNBOOK 第 3.2a、3.2、3.3、3.4、3.5、3.6 节。formal 运行期间不在本克隆中做任何 git 操作。

四、Review Gate 裁决（R1–R5：2026-11-30 15:45 JST；R6–R9：2026-12-02 20:10 JST；作用范围：E1-V1 直至结束；不改代码）
R1. 停止发生在某一步之中、该步记录没有写出时：按现有代码，这些项列为 NOT_PRODUCED，结论可以是 PASS_EARLY_STOP。
R2. 不带停止码的停止（崩溃、不带码的拒绝、提交或推送失败）：termination-check 的结论保持 FAIL。此时你做三件事后停下等待：(a) 把已写出的记录、命令输出与回溯以明确路径提交并推送（证据提交）；(b) 用 find 列出 <work> 下除 checkpoints/、data/、test/、test_evaluations/ 之外全部文件的路径与大小，再列出这四个目录各自的文件数与总大小，报告 Owner；(c) 不删除任何文件。Review Gate 确认、Owner 明确同意之后才可终止机器。
R3. 写出 TEST 标记之后发生停止或崩溃：TEST 视为已评，不重跑。把已写出的 metrix/e1-v1/results/test_details/*.json 原样（不改内容）以一个证据提交入库并推送，然后运行 termination-check，报告 Owner。不完整的 TEST 数值只作记录，不用于结论词。
R4. formal 在第 1 步开始之前停止：把 <work> 中的实验记录与命令输出报告 Owner，等待。是否重新开始由 Owner 决定。
R5. RUNBOOK 中写明了预期退出码的命令按预期值判断。只含输出的手工提交按证据提交处理，不经 code-reviewer。
R6. 重跑的 GPU 时钟只计本次新 <work> 的 gpu_clock.json；作废运行的 2,270 GPU 秒不计入本次的 ST7 与 ST11。理由：H 是一次完整执行冻结方案的上限，作废运行没有产生任何被本次使用的训练或评测。最终报告须分别写明两次运行的 GPU 秒数与合计。
R7. 剂量点评测之前释放梯度属于阶段 D 裁决第 3b 项的范围，与协议第 6.3 节不冲突：下一步训练在 backward 之前本来就清空梯度，训练逐位不变。
R8. 打分时的 use_cache 本次不改。
R9. 第 2 步新增的训练中评测若自身显存不足而崩溃：按 R2 处理。若预检以 ST11 或显存判定（max_memory_reserved 大于总显存的 0.80 倍）停止：按停点 A 报告，并在报告中给出 preflight_record.json 的 estimate_hours、各项 measured 值，以及 F、L、A 三种方法的 max_memory_allocated 与 max_memory_reserved。

五、必须停下等待 Owner 的点
A. formal 因任何停止条件或错误停下：按 RUNBOOK 第 5 节与上面的 R1–R4 处理，报告 Owner，等待。
B. formal 以 RESULT: PASS 结束之后：先按 RUNBOOK 第 5.3 节做 formal 结束后的那一次证据提交（命令输出），然后停下。不得运行第 3.7 节。向 Owner 报告下列内容（数值从已推送的记录文件中读出，写明文件名）：
   1. Gate D：Z0 是否 torch.equal；P+ 的 D1、D2 数值；σ_N（D1-all、D1-diff、D1-same、D2 各一个）；MARGIN_RECORD 中的 margin；G-D1 至 G-D5 各项通过与否；D1、D2 各自是否合格（是否 D2_NOT_QUALIFIED）。
   2. Gate 0：各项数值与通过与否，gate0_status。
   3. 九条曲线（F、L、A 各 3 个种子）在 10 个剂量点上的 DEV Acq 与 D1-diff、D2，列成表。
   4. 选择冻结记录：每种方法、每个种子在 t = 0.70、0.80、0.90 的状态（匹配成功、NOT_REACHED 或 MATCH_FAILED），括号的两个剂量点与插值权重。
   5. DEV 上的比较：Δ(L−F)、Δ(A−F) 的点估计、区间与结论词（三个 t，D1-all、D1-diff、D1-same、D2）。
   6. 累计 GPU 秒数、预检的 estimate_hours、预检中 F、L、A 训练中评测的 max_memory_allocated 与 max_memory_reserved、整个 formal 的峰值显存、设备全名、磁盘剩余空间。
   6a. 本次与作废运行的 σ_N、margin 对照（只作对照）。
   7. 最后一次推送后的 commit hash。
   然后等待 Owner 转达的 Review Gate 意见与对 TEST 的批准。批准到达后按 RUNBOOK 第 4 节把每个批准单独写成 approvals 文件并推送，再继续。
C. TEST 评测结束之后（或 TEST 路径上任何停止之后）：按 RUNBOOK 第 5.3 节提交命令输出；运行第 3.10 节的 termination-check；按第 6 节调用 data-auditor 做正式的终止前核对并推送；然后停下，向 Owner 报告：T1–T3、主比较（TEST，t = 0.80，D1-diff 的 Δ(L−F) 与 Δ(A−F)，97.5% 区间，结论词）、其余 TEST 比较、最终状态、终止前核对的结论与三个数（比对项数、不一致数、清单缺项数）、累计 GPU 时间、最后的 commit hash。不要删除任何文件，不要关机。

六、TEST 的纪律
1. 没有已推送且条件成立的 test_generation 批准，不运行第 3.7 节；没有已推送且条件成立的 test_evaluation 批准，不运行第 3.9 节。
2. TEST 只生成一次、只评一次。任何情况下不得第二次运行 test-generate 或 test-evaluate。
3. TEST 标记提交到结果提交之间：不推送本分支，不在本克隆中做任何 git 操作，不提交任何文件。
4. 不得用任何会显示 TEST 题目、答案或文本的方式打开 TEST 文件；提交 TEST 相关输出之前逐行查看。

七、汇报
每次停下时写明：运行环境（主机名、设备全名）、做到 RUNBOOK 的哪一节、最后的 commit hash、原始输出所在路径。任何命令以回溯或非 0 退出码结束，或出现 RUNBOOK 与本消息都没有写到的情况：不重跑、不修补，保留输出，报告 Owner。

=====
