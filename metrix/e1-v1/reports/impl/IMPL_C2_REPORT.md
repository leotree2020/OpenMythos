# IMPL_C2_REPORT · METRIX-E1-V1 Implementation 阶段 C 的补丁

| 项 | 值 |
|---|---|
| 指令 | Owner 的阶段 C 补丁消息 `tasks/IMPL_C2_OWNER_MESSAGE.md`(收到时间 2026-11-29 13:41:02 UTC / 22:41:02 JST,本会话第一条 `date` 命令的输出),含 Review Gate 对阶段 C 的裁决(2026-11-29,第 1–7 项);`tasks/E1V1_IMPLEMENTATION_TASK_ORDER_V1.md` 第 3、9、11 节 |
| 状态 | **IMPLEMENTATION_READY**(不变):Review Gate 对阶段 C 的裁决第 1–7 项已执行。`pending()` 为空(V1-I1–V1-I33 全部 ACCEPTED)。全部 310 项测试通过;CPU 冒烟 RESULT: PASS;终止前核对的演练比对 27,375 项、不一致 0、清单缺项 0。工作提交经两份审查各 2 轮,最后一轮都是 PASS(无 BLOCKER、无须修复的 MAJOR)。停下,等待 Owner 关于租用 A100 的决定;另有 4 项交 Review Gate 确认(见“待 Review Gate 决定”) |
| 分支 | `metrix-e1-v1-protocol-v1`;收到指令时最新提交为 `024d4b43e6d9de164111f692f893d00873fbae45`(与指令一致);只做普通推送;没有 force push,没有创建或推送标签,没有 PR,没有使用会话默认分支 |
| 运行环境 | Claude Code 云端容器,主机名 `vm`,4 CPU,约 15.7 GiB 内存,没有 nvidia 设备(`c2/t0_step0.txt`)。CPython 3.13.18;依赖只从 `requirements.lock` 按哈希装入会话临时目录的 venv(安装 exit 0,`pip check`: No broken requirements found);输入只下载了冻结的非权重文件与模型的 `config.json`(`data fetch` 与 `models fetch-config` 都 RESULT: PASS,哈希等于冻结值) |
| 本轮没有做的事 | 没有下载或加载模型权重;没有使用 GPU;没有训练真实模型;没有生成、读取或统计 V1 的任何 TEST(冒烟的 TEST 路径只测拒绝;合成的 TEST 阶段只用编造的逐单位值);没有改协议、四个 JSON、`PROTOCOL_FROZEN`、`metrix/e1-pilot/` 与两个 agent 定义 |

路径约定:下文路径相对 `metrix/e1-v1/`(另注明者除外);`c2/…` = `reports/impl/c2/…`。

## Review Gate 对阶段 C 的裁决(2026-11-29;作用范围:E1-V1 直至结束)

Owner 在本轮指令中转达,要求原文记入本报告(`tasks/IMPL_C2_OWNER_MESSAGE.md`):

> Review Gate 对阶段 C 的裁决（2026-11-29，作用范围：E1-V1 直至结束；原文记入 reports/impl/IMPL_C2_REPORT.md）：
>
> 1. V1-I26 至 V1-I32 全部接受，status 设为「ACCEPTED（Review Gate 2026-11-29）」，使 pending() 为空。同时按下列各项修正解释的文字，使文字与代码一致：
>    - IC-6：V1-I1 的原文补一句「TEST 评测会话中（TEST 标记提交到结果提交之间）不 fetch，只在本地核对」。
>    - IC-19：V1-I23 的原文补上 IB-47 的相等核对。
>    - IC-52：V1-I32 的三处文字按代码的实际行为改写。
> 2. V1-I30（IC-36、IC-49）：results/test_details/<model>.json 中每道 D2 题另记正确选项的序号（0–3）。理由：协议第 14 节要求从逐单位值独立重算汇总值，D2 的对错须能由 4 个字母分数与正确序号重算；事实 QA 已同样记录答案序号。该序号只在 TEST 评测之后写入结果文件。V1-I30 的文字同步，termination 与冒烟中的合成记录同步，data-auditor 的演练据此重算 D2。
> 3. IC-50：test-generate 中带停止码的停止（TEST 集合不足的 ST10、数据目录的 ST12）写出并提交第 10–12 步的实验记录，做法同 Pilot。IC-78 所列不带停止码的结构性拒绝：按现状，只留日志，RUNBOOK 写明由 Executor 报告 Owner。
> 4. IC-74（协议未覆盖，登记为新的解释并设为 ACCEPTED）：正式运行在第 12 步之前因停止条件结束时，协议第 14 节「协议要求报告的每个数值」读作「已执行的各步所要求报告的数值」。termination-check 在这种情形下核对：(a) 工作区干净且全部记录已推送；(b) 已执行各步对应的 reported_values 项存在并可重算；(c) 未执行各步对应的项逐条列为 NOT_PRODUCED，并写明停止的步骤与停止码。(a)(b) 满足时结论为 PASS_EARLY_STOP。RUNBOOK 写明：PASS 或 PASS_EARLY_STOP 已推送，且 Owner 明确同意之后，才可终止机器。补测试。
> 5. IC-54（TEST 开始前的 checkpoint 核对）：在写 TEST 标记之前，在 CPU 上（GPU 时钟未打开）逐个读入 TEST 清单中的每个 checkpoint，重算 state_sha256（L 的 checkpoint 按 V1-I11 重建后计算），必须等于已推送记录中的值；任一不等或文件读不出：停止，不写 TEST 标记，状态 BLOCKED，报告 Owner，TEST 不算已开始。补测试（损坏一个人造 checkpoint 的字节时，标记不被写出）。RUNBOOK 写明这一步的预计时长。
> 6. IC-63：gpu_rental 的批准须在 formal 开始之前入库并推送；RUNBOOK 开头与第 4 节的表述统一为「formal 开始之前」。
> 7. IC-42：崩溃时两份实验记录的状态不统一，按现状，登记。


执行中的对应(全部在工作提交 `f71ebb01` 中;RUNBOOK 的同步也在该提交中,没有另起文档提交):

| 项 | 执行 | 证据 |
|---|---|---|
| 1 | `src/metrix_e1v1/interpretations.py`:V1-I26–V1-I32 的 status 为 `ACCEPTED（Review Gate 2026-11-29）`(常量 `ACCEPTED_C`),`pending()` 为空(`pending_problem()` 为 None)。文字:V1-I1 逐字补入「TEST 评测会话中（TEST 标记提交到结果提交之间）不 fetch，只在本地核对」并说明代码中的做法(`approvals.require(at_commit=…)`;IC-6);V1-I23 补入“载入的底座模型的哈希须等于已推送的 `results/n_dev_record.json` 中 N 的 `state_sha256`,否则拒绝”(IB-47;IC-19);V1-I32 按代码改写 IC-52 的三处——(a) 已提交记录缺失是 `record.NotCommitted`(普通异常),走崩溃的路径,标记之前不写记录、打印回溯;(b) 冻结文件的 ST12 在命令构造 Run 时抛出,不写任何记录;(c) 标记之前的崩溃不写记录,写出的记录在提交或推送本身失败时留在工作区并记日志——并写入第 3、5 项的新行为 | `tests/test_damage_data.py::test_interpretation_statuses_after_the_ruling_on_stage_c`(33 条全部 ACCEPTED、`pending()` 为空、四处文字) |
| 2 | `pipeline.D2_KEYS["test"]` 加 `answer_index`:`results/test_details/<model>.json` 的每道 D2 题记正确选项的序号(0–3)。只有 `write_test_detail` 写这个文件,它在该模型的 TEST 评测之后调用(标记之后);V1-I30 的文字同步;`termination.check` 要求每道 D2 题有 0–3 的整数序号与 4 个字母分数(字母数读自冻结的 `d2_letters`);冒烟的合成记录本来就有序号,经 `D2_KEYS` 写入;data-auditor 的演练由 4 个字母分数与序号重算 D2 的对错 | `tests/test_step11.py::test_d2_rows_of_the_test_details_carry_the_correct_option_index`;`tests/test_termination.py::test_d2_rows_of_the_test_details_need_the_correct_option_index`;data-auditor 演练(下文) |
| 3 | IC-50:`test_data.main` 新增 `--stop-record FILE`(须在仓库之外、事先不存在);生成器中带停止码的 `ProtocolStop`(TEST 集合不足的 ST10、冻结文件或输入或数据目录的 ST12)先写入该文件(`{kind, code, status, message, utc}`,不含 TEST 内容)再抛出。`pipeline.run_test_generate` 传入 `<work>/test_generate_stop_<开始时间>.json`;文件存在即写出并提交第 10–12 步的实验记录(状态为该停止的状态,停止写明第 10 步,`test_begun` False),做法同 Pilot(`pilot.run_test_generate`)。没有停止码的拒绝只留日志。IC-78 所列的结构性拒绝:按现状,只留日志;RUNBOOK 第 3.8 节第 4 项写明由 Executor 报告 Owner | `tests/test_step11.py::test_the_generator_writes_its_stop_with_a_code`(真实的生成器路径走到 `data.verify` 的 ST12,之前的核对在进程内替换)、`test_run_test_generate_records_a_stop_with_a_code`(两种参数) |
| 4 | IC-74(协议未覆盖),登记为新解释 **V1-I33(ACCEPTED)**。每份实验记录的停止写明所在步骤(`Run.current_step`;test-generate 为第 10 步,test-evaluate 为第 11 步),`Actual` 增加 `records_written`(本命令写出的步骤与 run 记录)。`termination.check`:有实验记录写明停止时进入早停核对——(a) 工作区干净(`git status --porcelain --untracked-files=all` 为空)且 HEAD 等于远端最新提交(`testgate.check_checkout`,fetch);(b) 停止步骤之前各步的 `reported_values` 项与 `records_written` 所列的记录都存在、字段齐全,其数值由 data-auditor 从逐单位值重算;(c) 其余项逐条列为 `NOT_PRODUCED`,写明停止的步骤、停止码与状态;(a)(b) 满足时结论 `PASS_EARLY_STOP`。没有停止时照旧为 `PASS` / `FAIL`(根目录是 git 工作树时也核对 (a))。RUNBOOK 第 6 节:`PASS` 或 `PASS_EARLY_STOP` 已推送,且 Owner 明确同意之后,才可终止机器 | `tests/test_termination.py::test_early_stop_at_step_6_passes_with_the_not_produced_list`(NOT_PRODUCED 20 项;缺一个应有的记录 → FAIL;未跟踪文件 → FAIL;未推送的提交 → FAIL)、`test_early_stop_a_written_record_of_the_stop_step_is_required`(`records_written` 所列而缺失 → FAIL;停止不写步骤 → FAIL)、`test_early_stop_at_step_10_needs_both_experiment_records`;data-auditor 第 5 项的动态核对 |
| 5 | IC-54:`pipeline.test_evaluate` 在写 TEST 标记之前、GPU 时钟打开之前:`cpu_base_model` 在 CPU 上加载 N(正式模式下核对模型文件的 revision,一次),由它的 `state_sha256` 得出 `testgate.test_models`(IB-47);`check_checkpoint_files`(存在、大小)之后,`verify_checkpoint_hashes` 逐个读入标记中的每个 checkpoint 并重算 `state_sha256`——完整 checkpoint 载入 N 的副本,L 的 checkpoint 按 V1-I11 重建(核对底座哈希、按训练时的做法加 LoRA、载入适配器;`train.reload_checkpoint`)——须等于已推送的 run 记录与标记中的值;读不出、重建失败或不等:`ProtocolStop(None, "BLOCKED")`,不写标记,不写实验记录(没有停止码的拒绝,V1-I32),TEST 不算已开始,报告 Owner。之后才是 `before_run`(ST9、整个 TEST 评测的 ST7 事前判断;GPU 时钟由此打开),在设备上加载 N,其 `state_sha256` 须等于 CPU 上的值。RUNBOOK 第 3.9 节写明预计时长:每个完整 checkpoint 约 25–30 秒,预计 54 个约 25 分钟,最坏 99 个约 45–50 分钟(出处:协议第 12 节的重载 8.2 秒与 `state_sha256` 15.2 秒;复制 N 的时间未实测);第 7 节的租用时长与费用随之改为约 10.4 小时、约 22.3 美元 | `tests/test_step11.py::test_verify_checkpoint_hashes_on_the_cpu`(完整与 L 各改一个字节(大小不变)两处、截断、标记中另一个哈希 → BLOCKED)、`test_a_corrupted_checkpoint_stops_test_evaluate_before_the_marker`(原样时走到 GPU 时钟;改一个字节后在 CPU 核对处停止:GPU 时钟未打开、`begin_test_evaluation` 未调用、标记不存在、`run_test_evaluate` 返回 (False, BLOCKED) 且不写记录);data-auditor 第 4 项的动态核对 |
| 6 | IC-63:RUNBOOK 开头改为“`formal` 开始之前必须有 Owner 的批准,并已入库并推送”,第 4 节表格改为“`formal` 开始之前入库并推送”。代码不变(`pipeline.formal_approvals` 本来就要求已推送) | `RUNBOOK_A100_V1.md` 开头、第 4 节 |
| 7 | IC-42:按现状,不改;登记于 `reports/DEFERRED_MINORS.md` 第 8 节 | — |

## 结论一览

| 内容 | 状态 | 证据 |
|---|---|---|
| 第一步:Owner 消息原文与收到时间、阶段 C 报告提交的推送记录,作为一个证据提交先提交并推送 | 完成:`5a6ac2b13e66aec0d52f752b8d3dc97af8a8174e`(在任何其他动作之前)。阶段 C 报告提交的原始 `git push` 输出只在上一会话的最终回复中;本容器是新建的,按 Review Gate 2026-11-29 阶段 C 第 6 项的做法,以 `git ls-remote` 与 GitHub 的分支推送记录代替(before `953bcd56…`、after `024d4b43…`、2026-11-29T12:32:05Z、push) | `tasks/IMPL_C2_OWNER_MESSAGE.md`;`c2/push_stage_c_report_commit.txt`;`c2/push_evidence_commit.txt` |
| 第 0 步 | 完成:两个 agent 文件的 tools 行与已加载定义相同;本轮没有改动它们;五个冻结文件与冻结提交逐字节相同 | `c2/t0_step0.txt`;两个 `reviews/tree-*/preflight_tools_check.txt` |
| 裁决第 1–7 项 | 完成(上表) | 上表 |
| `pending()` | **空**(`pending_problem()` 为 None;33 条全部 `ACCEPTED（Review Gate 2026-11-29）`) | `tests/test_damage_data.py::test_interpretation_statuses_after_the_ruling_on_stage_c`(`c2/t4_pytest_r2.txt`) |
| 测试 | 全部 **310 项通过**(阶段 C 298 项;第 1 轮之前新增 10 项,第 2 轮之前新增 2 项) | `c2/t4_pytest_r2.txt`(第 2 轮);`c2/t1_pytest.txt`(第 1 轮,308 项) |
| 冒烟(修改后重跑) | RESULT: PASS(第 1–9 步、合成的 TEST 阶段、人造序列的设计运行、终止前自检 PASS;第 10–11 步只测拒绝) | `c2/t5_smoke_r2.txt`、`c2/smoke_r2/`(第 2 轮);`c2/t2_smoke.txt`、`c2/smoke/`(第 1 轮) |
| 终止前核对的演练(修改后重跑) | **比对项数 27,375,不一致数 0,清单缺项数 0**(两轮相同);TEST 的 D2 对错由 4 个字母分数与正确选项的序号重算,用对错标志代替的行数 0 | `audit/termination_check_c2r2.py`、`audit/stdout/impl_c2/ic2r2_termination_check.txt`、`audit/termination_check_drill_c2r2.md`(第 2 轮);第 1 轮同名 `_c2` 文件 |
| 审查 | 工作提交:code-reviewer 与 data-auditor 各 2 轮;最后一轮都 PASS | 下文“审查” |
| 登记未修 | 18 条(`reports/DEFERRED_MINORS.md` 第 8 节;未修的 MAJOR 0 条) | 下文 |
| 状态 | IMPLEMENTATION_READY | — |

## 提交(本轮 3 个,上限 4 个)

| # | 提交 | 内容 | 审查 | 推送记录 |
|---|---|---|---|---|
| 1 | `5a6ac2b13e66aec0d52f752b8d3dc97af8a8174e` | 证据提交:`tasks/IMPL_C2_OWNER_MESSAGE.md`、`c2/push_stage_c_report_commit.txt` | 不审查(证据) | `c2/push_evidence_commit.txt` |
| 2 | `f71ebb01f95cf43a4cb0ee7da2be79099471e25b` | 工作提交:裁决第 1–6 项的代码、测试与 RUNBOOK 的同步(没有另起文档提交);PROVENANCE;原始输出 `c2/t0`–`t5`、`provenance_check*`、`smoke/`、`smoke_r2/` | 两份审查各 2 轮;提交的树 `fa25b15c3ede26cd058fabe42ef5518d4ef0e964` = 第 2 轮审查的暂存树 | `c2/push_work_commit.txt` |
| 3 | 本报告提交 | 本报告;`reports/DEFERRED_MINORS.md` 第 8 节;两个 `reviews/tree-*/` 目录(调用文字、输入、原始转录、原文、提取记录、测试树与审查树的比较);data-auditor 两轮的脚本(`audit/ic2_*`、`ic2r2_*`、`termination_check_c2*.py`)、完整 stdout(`audit/stdout/impl_c2/`)与结论(`audit/termination_check_drill_c2*.md`);推送记录;`c2/t6_refusals_on_committed_tree.txt` | 不审查(报告与证据提交) | 见最终回复 |

## 改动的文件(工作提交 `f71ebb01`)

- `src/metrix_e1v1/interpretations.py`:裁决第 1、2、4 项(上表)。
- `src/metrix_e1v1/pipeline.py`:`D2_KEYS["test"]`(第 2 项);`run_test_generate`、`test_generate_command`(第 3 项);`Run.current_step`、停止的 `step`、`records_written`(第 4 项);`cpu_base_model`、`verify_checkpoint_hashes`、`test_evaluate` 中写标记之前的顺序(第 5 项);docstring。
- `src/metrix_e1v1/test_data.py`:`--stop-record`、`write_stop_record`;主体移入 `generate_test`(第 3 项)。
- `src/metrix_e1v1/termination.py`:早停核对、NOT_PRODUCED 与 reason、(a) 的 git 核对、D2 序号的核对、命令行输出(第 2、4 项)。
- `tests/`:`test_damage_data.py`、`test_step11.py`、`test_termination.py`、`test_testgate.py`(新测试 12 项,见上表;docstring 中“阶段 C 的解释为 PENDING”改为现状)。
- `RUNBOOK_A100_V1.md`:开头(第 6 项;没有 PENDING 的解释)、第 1 节(终止)、第 3.8 节第 4 项(IC-78)、第 3.9 节(CPU 核对的顺序与预计时长;D2 序号)、第 3.10 节、第 4 节表格、第 5 节“一般规则”与 ST10 一行、第 6 节(早停)、第 7 节(时长与费用)。
- `reports/impl/PROVENANCE.md`:各行加“阶段 C 补丁”的说明;`c2/provenance_check.py` 为同一核对脚本的副本(只改输出路径与阶段名),RESULT: PASS(`c2/provenance_check_r2.txt`)。

`metrix/e1-pilot/` 与 `metrix/` 以外没有改动(`c2/provenance_check_r2.txt`);协议、四个 JSON、`PROTOCOL_FROZEN` 没有改动(`c2/t0_step0.txt`)。

## 测试

- `c2/t4_pytest_r2.txt`:第 2 轮之前,在测试树 `054ef07c…` 上,**310 passed**。
- `c2/t1_pytest.txt`:第 1 轮之前,在测试树 `9859fc86…` 上,308 passed。
- 测试树与审查树:第 1 轮 `c2/t3_tested_tree_vs_reviewed_tree.txt`(比较到加入 t3 之前的树,code-reviewer 第 1 轮 MINOR 10);第 2 轮 `reviews/tree-fa25b15c…/tested_vs_reviewed_round2.txt`(直接比较测试树 `054ef07c` 与审查树 `fa25b15c`:代码、测试、RUNBOOK、PROVENANCE 的 diff 为空)。

## 冒烟测试与终止前核对的演练(修改后重跑)

- 冒烟:`run_v1.py smoke --steps-per-pass 2 --eval-units 4`,新的 `--work`(仓库之外),CPU,随机小模型。第 2 轮(`c2/t5_smoke_r2.txt`):冒烟前后的 `git write-tree` 都是测试树 `054ef07c…`;最后两行 `smoke completed: NOT_TESTED`、`RESULT: PASS`;`<work>` 下 TEST 文件 0 个;本仓库 `results/` 前后不变;冒烟仓库 bundle 与报告在 `c2/smoke_r2/`。冒烟报告中的终止前自检 PASS(`git_checked` True:冒烟仓库工作区干净且已推送)。
- 冒烟中的拒绝(第 10–11 步只测拒绝):代码当时暂存而未提交,TEST 生成器与 test-evaluate 两个命令在 `testgate.code_commit` 处被拒;进程内的授权现在不再因 PENDING,而因 `results/gate0_record.json` 未提交被拒;`evaluate_model(split="test")` 在冒烟模式下被拒。工作提交推送之后,两个命令在已提交的树上重跑,都在 TEST 授权处被拒(Gate 0 记录未提交),`--work` 没有建立,没有停止文件,`results/` 不变(`c2/t6_refusals_on_committed_tree.txt`)。
- 演练(data-auditor,只含冒烟裸仓库的新克隆;自写脚本 `audit/termination_check_c2r2.py`,由阶段 C 的 `termination_check.py` 复制后改,后者未改):

| 轮 | 冒烟输出 | 比对项数 | 不一致数 | 清单缺项数 | TEST D2 行(由字母分数与序号重算 / 用标志代替) |
|---|---|---|---|---|---|
| 工作提交第 1 轮 | `c2/smoke/`(`--work` `smoke_c2`) | 27,375 | 0 | 0 | 4 / 0 |
| 工作提交第 2 轮 | `c2/smoke_r2/`(`--work` `smoke_c2r2`) | **27,375** | **0** | **0** | 4 / 0 |

  - 清单:3,382 项存在、0 缺失。阶段 C 的演练为 27,201 项;本轮的脚本另加了两类核对:D2 的对错逐行由字母分数与序号重算(DEV 428 行、TEST 4 行),实验记录的停止与 `records_written`(`audit/termination_check_drill_c2.md`“What changed from the stage C drill”)。
  - 两轮之间,冒烟记录只在计时、路径、提交哈希等运行元数据上不同;逐单位值、汇总值、iso、结论词、状态与数据哈希都相同(`audit/stdout/impl_c2/ic2r2_1b_vs_round1.txt`)。
  - 埋入 5 种改动全部被报出(`ic2r2_7_mutation.txt`);另一进程重跑 stdout 逐字节相同。
  - 范围外的附加一致性核对 42 处差异,都是实验记录中每次训练的 `wall_seconds` 副本差(阶段 C 已登记的 IC-44)。
- data-auditor 的其它核对(第 2 轮):人造序列的设计运行 11,554 项 0 不一致,与第 1 轮、阶段 C 逐字节相同;TEST 隔离 58 项 0 问题;裁决第 5 项的动态核对(自写 B25 重算 16 个 checkpoint 0 不一致;`verify_checkpoint_hashes` 12 个用例,含另行构造的 L checkpoint,0 不符);裁决第 4 项的动态核对(早停 P1–P5、缺项 N1–N7、无码停止 C1–C3,39 项比对 0 不符);数据哈希 48 项 0 不一致。

## 解释

- **`pending()` 为空**:V1-I1–V1-I33 全部 `ACCEPTED（Review Gate 2026-11-29）`;TEST 路径不再因 PENDING 拒绝,而由授权所需的记录与批准把关(`c2/t6_refusals_on_committed_tree.txt`)。
- 文字修改:V1-I1(IC-6)、V1-I23(IC-19)、V1-I30(第 2 项)、V1-I32(IC-52;第 3、5 项的新行为)。
- 新解释 **V1-I33**(裁决第 4 项登记并设为 ACCEPTED):早停时“协议要求报告的每个数值”读作“已执行的各步所要求报告的数值”,(a)(b)(c) 与 PASS_EARLY_STOP;终止机器须 PASS 或 PASS_EARLY_STOP 已推送且 Owner 明确同意。其中两层具体读法——停止所在步骤中未写出的项列为 NOT_PRODUCED 并标为“部分执行”,不带停止码的停止判 FAIL——是实现时的细化,裁决原文没有,交 Review Gate 确认(下文;code-reviewer 第 2 轮 MINOR 1、2)。

## 审查

调用前都核对了两个 agent 文件的 tools 行与已加载定义(`reviews/tree-*/preflight_tools_check.txt`;本轮没有改动两个文件)。调用文字的第一句按 `metrix/CLAUDE.md` 第 5 节第 6 条固定;每次调用都写入防范对象原文;调用 data-auditor 时还写入 V1-I5 的定义原文。转录原样复制,报告原文用 `metrix/e1-pilot/reports/round6/review_extract.py` 原样提取;`extract_log.txt` 核对转录的第一条消息与调用文字相同(四次都为 True)。data-auditor 的 PASS 仅作参考(`metrix/CLAUDE.md` 第 10 节)。

| 轮 | 暂存树 | code-reviewer | data-auditor |
|---|---|---|---|
| 1 | `536eec00ffc31b4893f67818be1824249325da5a` | **PASS**;无 BLOCKER;2 个 MAJOR(协议一致性,有不确定之处:无码停止被当作早停;停止所在步骤被当作未执行);13 个 MINOR | **PASS**;演练 27,375 / 0 / 0;6 项核对都与预期一致;4 个 MINOR |
| 2(最后一轮) | `fa25b15c3ede26cd058fabe42ef5518d4ef0e964`(= 工作提交 `f71ebb01` 的树) | **PASS**;无 BLOCKER、无 MAJOR;第 1 轮 MAJOR 1 已修好,MAJOR 2 已按所述处理(读法交 Review Gate);8 个新 MINOR | **PASS**;演练 27,375 / 0 / 0(与第 1 轮相同);没有新的 MAJOR 或 MINOR |

第 1 轮之后的处理(只修 BLOCKER 与实质性 MAJOR;另修了裁决第 1、5 项本身要求准确的文字):

| 第 1 轮条目 | 处理 |
|---|---|
| code-reviewer MAJOR 1(data-auditor MINOR 2):崩溃与不带停止码的停止也得到 PASS_EARLY_STOP | 修:无码停止使结论为 FAIL 并写明原因;V1-I33、RUNBOOK 第 6 节同步;测试 `test_early_stop_without_a_stop_code_fails`(两种) |
| code-reviewer MAJOR 2:停止所在步骤(部分执行)与未执行的步骤不分 | 部分处理:NOT_PRODUCED 每项写明 `step` 与 `reason`;RUNBOOK 第 5 节写明哪些停止不写该步记录;读法交 Review Gate(没有改成“一律 FAIL”:那样训练中途的停止会使核对永远不能通过,即 IC-74 的问题) |
| code-reviewer MINOR 2、3,data-auditor MINOR 3(文字与代码不一致) | 修文字(裁决第 1 项要求一致) |
| code-reviewer MINOR 4(预计时长:99 应为 96;L 多一次底座哈希) | 修(裁决第 5 项要求写明预计时长) |
| code-reviewer MINOR 10,data-auditor MINOR 1(证据链:t2 的 `git write-tree` 因与 pytest 并发而失败;t3 比较的不是审查树) | 第 2 轮的证据依次运行;测试树与审查树的比较放在审查目录 |
| 其余 | 登记(`reports/DEFERRED_MINORS.md` 第 8 节) |

第 2 轮之后没有任何改动;工作提交的树就是第 2 轮审查的暂存树。

审查记录:`reviews/tree-536eec00ffc31b4893f67818be1824249325da5a/`(第 1 轮)与 `reviews/tree-fa25b15c3ede26cd058fabe42ef5518d4ef0e964/`(第 2 轮):`*_prompt.txt`(调用文字)、`*_transcript.jsonl`(原始转录)、`code-reviewer_round*.md` / `data-auditor_round*.md`(原文)、`extract_log.txt`、`review_input_*.diff`、`tree_round*.txt`、`launch_time_round*.txt`、`preflight_tools_check.txt`;第 2 轮另有 `tested_vs_reviewed_round2.txt`。

## 登记未修的条目

`reports/DEFERRED_MINORS.md` 第 8 节(8.0 裁决第 7 项、8.1 第 1 轮、8.2 第 2 轮、8.3 第 7 节条目的去向、8.4 合计):编号 IP-1 至 IP-25,另有 IC-42。

- 已处理 6 条:IP-1、IP-4、IP-5、IP-6、IP-12、IP-16。并入他条 2 条:IP-24、IP-25。
- **登记未修 18 条**:IC-42(裁决第 7 项,按现状)与 IP-2(部分处理)、IP-3、IP-7–IP-11、IP-13–IP-15、IP-17–IP-23。未修的 MAJOR 0 条。
- 第 7 节交 Review Gate 的条目都已按裁决处理(8.3);IC-34 裁决没有提到,仍为登记。

## 事件与偏差(如实列出)

1. **第 1 轮证据中的并发**:第 1 轮的测试(`c2/t1_pytest.txt`)与冒烟(`c2/t2_smoke.txt`)同时在后台运行,冒烟开头的 `git write-tree` 因 `index.lock` 失败(exit 128);冒烟运行的树只能由 t1 的 `write-tree`、两份输出中相同的暂存清单间接证明。两份审查都把它列为 MINOR;第 2 轮的证据(`provenance_check_r2`、`t4`、`t5`)依次运行,`write-tree` 都成功,冒烟前后都是测试树。第 1 轮的输出保留不动(第 1 轮审查引用了它们)。
2. **第 1 轮的 `provenance_diffs.txt`**:第 2 轮之前的核对重写了它;第 1 轮的版本另存为 `c2/provenance_diffs_r1.txt`(blob 与第 1 轮暂存的相同,code-reviewer 第 2 轮核对)。
3. **一个写错位置的临时文件**:提取 code-reviewer 第 1 轮报告时,一条命令的输出因 shell 变量未设而写到了文件系统根目录 `/extract_cr1.txt`(仓库之外);随即移到会话临时目录(没有删除),内容已写入 `reviews/tree-536eec00…/extract_log.txt`。
4. **data-auditor 的临时目录**:四个临时目录(两轮的演练克隆与早停构造)都已从 `audit/` 移到会话临时目录 `moved_from_audit/`,没有入库,没有删除。
5. **冒烟与 TEST 命令**:冒烟中的两个 TEST 命令在暂存而未提交的代码上运行,所以在 `code_commit` 处被拒;工作提交推送之后在已提交的树上重跑,都在 TEST 授权处被拒(`c2/t6_refusals_on_committed_tree.txt`)。test-generate 的子进程在授权之前运行提交前提核对,其中 `git fetch` 与对真实远端的 `git push --dry-run` 不写远端(阶段 B IB-45 已登记)。
6. **TEST**:本轮没有生成、读取或统计任何 V1 的 TEST;没有下载或加载模型权重;没有使用 GPU。

## 待 Review Gate 决定

1. **V1-I33 中停止所在步骤的读法**(IP-2、IP-19;code-reviewer 第 1 轮 MAJOR 2、第 2 轮 MINOR 2):停止发生在某一步之中、该步的记录没有写出时(例如训练或评测中的 ST6,开始时的 ST7、ST9,保存之前的 ST18),现在把该步的项列为 NOT_PRODUCED 并标为“停止所在步骤(部分执行),停止的命令没有写出这份记录”,结论可以是 PASS_EARLY_STOP。另一种读法是把它们视为“已执行各步”的缺项,结论 FAIL(ST17,机器不能终止;这些值只在内存中,`<work>` 中没有可补写的数值)。请确认。
2. **不带停止码的停止**(IP-18;code-reviewer 第 2 轮 MINOR 1):现在一律判 FAIL。包括崩溃、不带码的 IMPLEMENTATION_FAIL(例如重载后哈希不等、底座哈希不等、数据生成)、Halted、防止 ST15 的拒绝、提交或推送失败。按 ST17,FAIL 时不得终止机器,而补写数值也无法使核对通过。请确认范围,以及这些情形下何时可终止机器(RUNBOOK 现写“报告 Owner,由 Owner 决定”)。
3. **标记之后的停止**(IP-3,与阶段 C 的 IC-38 一并):写标记之后停止或崩溃时,已写出的 `results/test_details/*.json` 不随实验记录提交,工作区不干净,终止前核对因 (a) 判 FAIL。请决定是否让实验记录一并提交它们。
4. **formal 在第 1 步开始之前停止**(RUNBOOK 第 6 节):仓库中没有任何记录(实验记录只写在 `<work>`),终止前自检为 FAIL;RUNBOOK 现写“Executor 把 `<work>` 中的实验记录与命令输出报告 Owner,由 Owner 决定”。请确认。

## 待 Owner 决定

1. 是否租用 A100(批准 `gpu_rental`,须在 `formal` 开始之前入库并推送)。费用估计按 RUNBOOK 第 7 节更新为:租用约 10.5 小时 × 2.14 美元 ≈ 22.5 美元(写 TEST 标记之前在 CPU 上核对 checkpoint 约 25–30 分钟;最坏约 10.85 小时、约 23.2 美元),另加 600 GB Container disk 的费用,余额另留余量。
2. TEST 生成与 TEST 评测的批准方式:事先以有条件的批准入库(RUNBOOK 第 4 节),或者逐次人工批准。
3. 开始前确认 GitHub 上本分支禁止 force push、禁止删除(RUNBOOK 第 1 节)。

## 推送

- 证据提交 `5a6ac2b`:`024d4b4..5a6ac2b`(`c2/push_evidence_commit.txt`)。
- 工作提交 `f71ebb0`:`5a6ac2b..f71ebb0`(`c2/push_work_commit.txt`;推送前后记录了远端分支;推送后 `refs/tags/metrix-e1-v1-frozen^{}` 仍为 `9a19e70e…`)。
- 本报告提交:推送输出在最终回复中给出,并随下一阶段的第一个提交入库。
- 没有 force push,没有创建或推送标签,没有 PR。
