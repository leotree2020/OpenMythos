# E1V1B_IMPLEMENTATION_TASK_ORDER_V1

| 项 | 值 |
|---|---|
| 内容 | METRIX-E1-V1B 的 Implementation Task Order V1.0(Owner 于 2026-12-05 批准,发出即批准) |
| 收到时间(UTC) | 2026-12-05 04:10:31 UTC |
| 收到时间(JST) | 2026-12-05 13:10:31 JST |
| 时间来源 | 收到本消息后,本会话执行的第一条命令 `date -u +"%Y-%m-%dT%H:%M:%SZ"; TZ=Asia/Tokyo date +"%Y-%m-%dT%H:%M:%S%z"` 的输出(原样见下);消息本身不带时间戳。另:本会话转录文件 `~/.claude/projects/-home-user-OpenMythos/229bc15d-8765-571d-adcc-383d29acaf8b.jsonl` 第二行 `queue-operation` 的 `timestamp` 为 `2026-12-05T04:10:26.252Z`(消息进入会话队列的时间),只作参考 |
| 运行环境 | Claude Code 云端容器(主机名 `vm`,CPU only,没有 GPU),工作目录 /home/user/OpenMythos |
| 分支核对 | 收到后 `git fetch origin metrix-e1-v1b-protocol-v1`,`origin/metrix-e1-v1b-protocol-v1` = `62f80abeba98563e7face12d41d15cba8c6924de`,与消息一致 |
| 原文来源 | 下方原文由脚本从上述转录文件第二行的 `content` 字段原样写出(8456 字节,sha256 `8fae24f2b23d0c9b49f2fc2aa2f40eb8432369287ad634b3f48ca3f6a35b89b8`;与第四行 `user` 消息的 `message.content` 逐字相同),不是手工转抄 |
| 记录依据 | 消息「第一步」第 1 项:本文件作为第一个证据提交,只 `git add` 本路径,提交并推送 |

第一条命令的输出(原样):

```
2026-12-05T04:10:31Z
2026-12-05T13:10:31+0900
```

以下两条分隔线之间为消息原文,未改动。

=====

读 CLAUDE.md、metrix/CLAUDE.md、metrix/e1-v1b/METRIX_E1V1B_PROTOCOL.md（全文）、metrix/e1-v1b/TARGET_SPACE.json、metrix/e1-v1b/PROTOCOL_FROZEN、metrix/e1-v1/METRIX_E1V1_PROTOCOL.md（v1b 沿用的条文）、metrix/e1-v1/RUNBOOK_A100_V1.md、metrix/e1-v1/src/metrix_e1v1/interpretations.py（V1-I1 至 V1-I35）、metrix/e1-v1/reports/impl/IMPL_D_REPORT.md、metrix/e1-v1/aborted/run_20261202T062544Z/README.md、metrix/e1-pilot/tasks/IMPL_C1_RULING.md（防范对象）。

本消息是 METRIX-E1-V1B 的 Implementation Task Order V1.0，由 Owner 于 2026-12-05 批准（发出本消息即批准）。你是 Executor。分支 metrix-e1-v1b-protocol-v1，最新提交应为 62f80abeba98563e7face12d41d15cba8c6924de，不符就停下报告。全程只用 CPU：不下载或加载模型权重，不训练真实模型，不生成或读取任何 TEST。只做普通推送，不得 force push，不推送标签，不经 PR。不改协议文件、四个 JSON、PROTOCOL_FROZEN、metrix/e1-pilot/、metrix/e1-v1/ 与两个 agent 定义。

Review Gate 对冻结的核对（2026-12-05）：冻结提交 cad9de8e594c400083cabffcd99830c94b81f486 下五个文件的 sha256 与你报告的一致，冻结后未改动；metrix/e1-v1b/ 以外无改动；PROTOCOL_FROZEN 在 c5dfac0。D2-1（ST21、ST22 触发时某方法在 0.70 可能可比较而 TEST 清单为空）：按协议原文执行，TEST 不生成。

第一步（两个证据提交，各自只 git add 一个明确路径，先提交并推送）：
1. 把本消息原文与收到它的时间（JST 与 UTC）存为 metrix/e1-v1b/tasks/E1V1B_IMPLEMENTATION_TASK_ORDER_V1.md。
2. 按 v1 的 approvals/TEMPLATE.md（复制到 metrix/e1-v1b/approvals/，内容不改）写 metrix/e1-v1b/approvals/01_implementation_task_order.md（事件 implementation_task_order，条件「无」，两行 ===== 之间放本消息全文）。

一、范围：只有一个阶段
1. 代码放在 metrix/e1-v1b/src/metrix_e1v1b/，入口 metrix/e1-v1b/run_v1b.py。从 metrix/e1-v1/src/metrix_e1v1/（提交 a8de7a438cdf2cbb0b205ee0fd64071091967ed2）复制并改写；写 SUBMISSION_NOTE.md 记录每个文件的来源提交、来源路径、来源 sha256 与「原样复制 / 改写」。requirements.lock 原样复制。v1 的解释 V1-I1 至 V1-I35 中对 v1b 仍适用的，逐条带入 interpretations.py 并保留 ACCEPTED 状态与出处；不再适用的写明原因。
2. 必须实现的内容（以冻结的协议为准，下面只是清单）：
   a. frozen：v1b 冻结提交下五个文件与 v1 冻结提交下 v1 协议文件的逐字节核对（ST12）。
   b. 训练中的学习量检查：两段式间隔（粗检 15 步直到第一次 a_q ≥ 0.50，之后细检 3 步）、s_t 的确定、超调容差、S_max = 240、到 0.80 即停；s_t 处的保存与完整 DEV 评测；F@d0 的 3 次单独训练。检查不改变参数、优化器状态与随机流，沿用 v1 阶段 D 的显存处理（检查前释放梯度并清缓存，批间不保留 logits）。
   c. L 的配置选择（种子 404，两个候选都跑，规则与 EXCLUDED）。
   d. iso 判定（精确有理数，没有插值）、选择冻结记录、TEST 清单。
   e. 分段执行：段 1 至段 7 每段结束提交并推送；方法内提前结束、ST21、ST22；NOT_RUN 的记录。
   f. GPU 试跑（段 T）：独立的命令，输出到 gpu_trial/，判定与 ST20；同机不重做，换机重做须 gpu_trial_redo 批准。
   g. D2c（只报告）；最终状态规则（协议第 9.7 节第 3 条）；次要比较的标注。
   h. 预检：实测 t_chk 并代入新的 ST11 公式；沿用 V1-I34 的训练中评测显存测量（判定线 0.80 × 总显存），并对一次学习量检查同样记录显存。
   i. TEST 路径：沿用 v1 的全部防线（批准核对、V1-I35 的最大批前置核对、写标记之前在 CPU 上重算全部 TEST checkpoint 的 state_sha256、只评一次、标记到结果之间不做 git 操作）。
   j. 终止前核对：reported_values 按 TARGET_SPACE.json；PASS_EARLY_STOP 的三种情形（带停止码的早停、Owner 不批准 TEST、ST21 / ST22 与方法内提前结束）；gpu_clock.json 与 device_ledger.json 在每段结束的提交中入库。
   k. 只报告项：主实验 F、A 在第 30、60、90、120、180 步（若已检查到）的 a_q 与 v1 记录是否相等（协议第 V 节「确定性」）。
3. RUNBOOK_A100_V1B.md：从 v1 的 RUNBOOK 改写，写明分段、各段预期 GPU 时间、每个停点 Owner 要做的事、崩溃与各种提前停止之后的处理（并入 v1 正式运行指令中的裁决 R1 至 R9 里对 v1b 仍适用的各条，逐条写明）。磁盘 ≥ 300 GB。
4. 另写 metrix/e1-v1b/scripts/owner_setup_a100.sh：Owner 在新开的机器上粘贴一次即可完成的准备脚本（安装 tmux、git、curl；打印 nvidia-smi 与 df -h /，CUDA Version < 13.0 或根分区可用空间 < 300 GB 时以非 0 退出并用中文说明；克隆仓库并检出本分支；写入 PATH；安装 Claude Code）。脚本不包含也不要求在命令行上出现任何 token、邮箱或密钥；git 身份与推送凭据由 Owner 在脚本结束后按屏幕提示自行输入，脚本末尾打印这几条命令的原文。脚本用 bash -n 与 shellcheck（若可安装）检查，在容器里对不需要 GPU 的分支做一次试运行并记录输出。

二、测试与演练（全部在 CPU 上，用合成数据与冒烟模型）
1. 单元测试覆盖第一部分第 2 项的每一条。必须有的场景测试（各自断言程序的判定、写出的记录与是否进入下一段）：F 三个种子都 REACHED；F 的第一个种子 NEVER；F 的最后一个种子 OVERSHOOT 而三个种子在 0.70 都 REACHED；A 的中间种子 OVERSHOOT；L 为 EXCLUDED；A 不可比较且 L 为 EXCLUDED（ST22）；F 不可比较（ST21）；粗检阶段一次越过 0.70；一次检查同时越过 0.70 与 0.80；到 S_max 的最后一次检查才到达。
2. 冒烟：从段 1 到段 7 走完，再走 TEST 生成与评测的拒绝路径（没有批准时两条命令都拒绝且不写任何文件）；另用合成的 TEST 走一遍 TEST 评测与最终状态。GPU 试跑的命令在 CPU 上以冒烟模型走一遍代码路径。
3. 终止前核对的演练由 data-auditor 用它自己的脚本做：正常结束、Owner 不批准 TEST、ST21 三种情形各一次，报告比对项数、不一致数、清单缺项数。
4. 检查不改变训练的测试：同一种子下「带检查的训练」与「不带检查的训练」在相同步数的参数逐张量 torch.equal。

三、解释
协议没有写明而实现必须决定之处，登记为解释 V1B-I<n>（原文、读法、理由、影响的代码位置），状态 PENDING，在最终回复中列出，由 Review Gate 裁决。pending() 非空时 TEST 的两条命令必须拒绝。不得用解释改变协议的任何数值或规则；发现协议自相矛盾或无法实现：停下报告，不自行处理。

四、修改次数上限
1. 提交总数以 8 个为上限：证据提交 2 个；工作提交最多 4 个（按第一部分第 2 项的自然分块，每个都是审查过的树）；报告提交 1 个；另留 1 个给审查后的修正。
2. 每个工作提交送 code-reviewer 与 data-auditor 各最多 2 轮（调用的第一句照 metrix/CLAUDE.md；每轮调用前比对 tools 行）。只修 BLOCKER 与实质性 MAJOR，其余登记在 metrix/e1-v1b/reports/DEFERRED_MINORS.md。第 2 轮之后仍有 BLOCKER：停止修改，原样报告。
3. 请 code-reviewer 对最后一个工作提交专门回答并给出代码位置：(1) 学习量检查前后参数、优化器状态与随机流是否逐位不变；(2) 每个停止条件是否只读 a_q，不读任何损伤数值；(3) TEST 路径上相对 v1 有没有任何放宽；(4) 正式运行中有没有任何一处会在两段之间等待人工输入。

五、完成后
状态为 IMPLEMENTATION_READY，停下。最终回复写明：提交列表；各工作提交的审查结论与轮数；测试数量；第二部分第 1 项十个场景各自的结果；冒烟结论；三次演练各自的三个数；解释清单与 pending()；code-reviewer 对四个问题的回答摘要；登记未修的条目数；你认为上机后仍可能出问题的地方（如有）；Owner 上机需要执行的全部步骤（引用 RUNBOOK 的节号与 owner_setup_a100.sh）。

=====
