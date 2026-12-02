# IMPL_D_REPORT · METRIX-E1-V1 Implementation 阶段 D 的补丁(第一次正式运行中止之后的修复)

| 项 | 值 |
|---|---|
| 指令 | Owner 的阶段 D 补丁消息 `tasks/IMPL_D_OWNER_MESSAGE.md`(收到时间 2026-12-02 08:18:26 UTC / 17:18:26 JST,本会话第一条 `date` 命令的输出),含 Review Gate 2026-12-02 的裁决(第 1–7 项)与本轮的修改次数上限 |
| 状态 | **IMPLEMENTATION_READY**:裁决第 1–7 项已执行(第 7 项是对重跑报告的要求,已写入 RUNBOOK)。`pending()` 为空(V1-I1–V1-I35 全部 ACCEPTED)。第 3c 项已采用:新的 D2 实现与旧实现逐位全等(第 3d 项的测试)。全部 329 项测试通过;CPU 冒烟 RESULT: PASS;终止前核对的演练比对 27,395 项、不一致 0、清单缺项 0。工作提交经两份审查各 1 轮,都是 PASS(无 BLOCKER、无 MAJOR)。停下 |
| 分支 | `metrix-e1-v1-protocol-v1`;收到指令时最新提交为 `592684214ce89742a6b7c66a0992ca4643ea8033`(5926842 开头,与指令一致);只做普通推送;没有 force push,没有创建或推送标签,没有 PR,没有使用会话默认分支 |
| 运行环境 | Claude Code 云端容器,主机名 `vm`,4 CPU,约 15 GiB 内存,没有 GPU(`d/t0_step0.txt`)。CPython 3.13.18;依赖只从 `requirements.lock` 按哈希装入会话临时目录的 venv(`pip check`: No broken requirements found);输入只下载了冻结的非权重文件与模型的 `config.json`(`data fetch` 与 `models fetch-config` 都 RESULT: PASS) |
| 本轮没有做的事 | 没有下载或加载模型权重;没有使用 GPU;没有训练真实模型;没有生成、读取或统计任何 TEST;没有改协议、四个 JSON、`PROTOCOL_FROZEN`、`metrix/e1-pilot/` 与两个 agent 定义;没有删除任何已跟踪的文件(作废运行的记录只用 `git mv` 移动) |

路径约定:下文路径相对 `metrix/e1-v1/`(另注明者除外);`d/…` = `reports/impl/d/…`。

## Review Gate 的裁决(2026-12-02;作用范围:E1-V1 直至结束)

Owner 在本轮指令中转达,要求原文记入本报告(`tasks/IMPL_D_OWNER_MESSAGE.md`):

> Review Gate 的裁决（2026-12-02，作用范围：E1-V1 直至结束；原文记入 reports/impl/IMPL_D_REPORT.md）：
>
> 1. 第一次正式运行记为「作废的一次运行」（原因：实现缺陷，不带停止码的崩溃；没有任何方法比较的结果产生）。它的记录全部保留，不删除、不改内容。用 git mv 把 metrix/e1-v1/results/ 下的全部文件（含 runs/、command_output/、实验记录）原样移到 metrix/e1-v1/aborted/run_20261202T062544Z/ 下，保持相对路径；approvals/02_gpu_rental.md 与 tasks/ 不动。另写 metrix/e1-v1/aborted/run_20261202T062544Z/README.md：写明作废原因、停止的步骤、最后的提交、累计 GPU 秒数 2,270，以及移动前后每个文件的 sha256 对照（移动后逐个核对相等）。这一步单独作为一个提交（只含移动与 README，不经审查，提交前核对 git diff --cached --stat 中只有重命名与这一个新文件）。
> 2. 移动之后，formal 的连续性检查（HEAD 中没有 results/step1_record.json）应自然通过；核对代码中没有别处会读到 aborted/ 下的文件（termination、record、pipeline 的 glob 与 rglob），有则报告并修正。termination-check 的 reported_values 只看 results/ 与 audit/。
> 3. 显存修复的要求（做法由你决定，但须满足全部各项）：
>    a. 不改变任何评测数值的定义。训练的更新、随机流、数据顺序不得改变。
>    b. 剂量点评测开始之前，释放训练留下的、评测不需要的显存（例如已不需要的梯度），并调用 torch.cuda.empty_cache()；评测的各部分之间、各批之间不保留上一批的 logits。评测结束、恢复训练之前不得改变优化器状态与随机流（现有的随机流核对保留）。
>    c. next_token_logprobs（D2）中，先取出每个样本最后一个位置的 logits，再做 float 与 log_softmax，不再对整批全部位置做 log_softmax。
>    d. 对 c 补测试：在 CPU 上用冒烟模型，新实现的每个输出值与旧实现（把旧函数原样留在测试文件中）用 torch.equal 或逐位相等比较，必须全等；不全等就不采用 c，改为只做 b，并在报告中写明。
>    e. sequence_logprobs（D1、QA、CB）的数学写法不改，只做 b 的显存清理。
> 4. 预检加入「训练中评测」的显存测量（登记为新的解释，设为 ACCEPTED（Review Gate 2026-12-02））：第 2 步对 F、L、A 各跑完前 20 步之后，在训练循环内、与正式剂量点完全相同的代码路径上做一次完整的 DEV 评测，记录 torch.cuda.max_memory_allocated 与 torch.cuda.max_memory_reserved，写入 preflight_record.json。判定：三种方法中任一的 max_memory_reserved 大于设备总显存的 0.80 倍，即停止，状态 BLOCKED，不带停止码，不训练，报告 Owner。这三次评测的时间计入 GPU 时钟；ST11 的估算公式与常数不改。RUNBOOK 写明这一步预计多用的 GPU 时间。
> 5. TEST 评测的显存前置核对：test-evaluate 在写 TEST 标记之前（CPU 阶段），按与评测相同的分批方式，算出 TEST 各部分（QA、D1、D2）最大一批的「批大小 × 最长序列 token 数」，与 DEV 对应部分的同一个量比较（DEV 的值在同一处用同样方法现算）；任一部分的 TEST 值大于 DEV 值的 1.5 倍：停止，不写 TEST 标记，BLOCKED，TEST 不算已开始，报告 Owner。只打印这些计数，不打印任何 TEST 内容。补测试。登记为新的解释，设为 ACCEPTED。
> 6. 重跑时的批准：新的租卡须有新的 gpu_rental 批准文件（序号 03）；approvals.require 对同一事件多个文件的现有规则不改。RUNBOOK 写明：作废的运行在 aborted/ 下；重跑从第 1 步开始，使用新的机器、新的 <work>；Gate D 与 MARGIN_RECORD 按同一规则重新产生，与作废运行的数值只作对照报告，不作选择。
> 7. 重跑的结果报告须写明：E1-V1 有一次作废的运行（2026-12-02），以及作废运行与重跑的 σ_N、margin 对照。

执行中的对应:

| 项 | 执行 | 证据 |
|---|---|---|
| 1 | 移动提交 `fc5d050162b3a1ca014530c9dca4bab635b133c0`:`git mv metrix/e1-v1/results metrix/e1-v1/aborted/run_20261202T062544Z`,`results/` 下全部 28 个已跟踪文件(移动前没有未跟踪、被忽略或改动的路径)原样移动,保持相对于 `results/` 的路径;`approvals/` 与 `tasks/` 不动。`README.md` 写明作废原因、停止的步骤(第 6 步 F 种子 101 第 1 个剂量点的 D2 评测,OOM)、最后的提交(formal 写出的最后一个 `8033fef3…`,证据提交 `59268421…`,移动提交的父提交 `731195d5…`)、累计 GPU 2,270 秒(2269.975 秒)与 28 个文件移动前后的 sha256 表(28/28 相等;另核对字节数与 git blob)。提交前 `git diff --cached`:28 个 `R100` 与 1 个 `A`(README),只有这些;不经审查 | `aborted/run_20261202T062544Z/README.md`;`d/move_aborted.py`(移动脚本)、`d/t_move.txt`(其原始输出)、`d/t_move_cached_stat.txt`;data-auditor 第 5 项独立复算 28/28(`audit/stdout/impl_d/id_5_aborted.txt`) |
| 2 | 核对:代码中没有读 `aborted/` 的地方。`termination` 只 glob `results/` 与 `audit/`;`pipeline` 的两处 `rglob` 只在 `<work>`;`approvals` 只列 `approvals/`;`models` 只列模型目录;其余读 `results/` 下的固定路径。formal 的连续性检查只看 `HEAD:results/step1_record.json`,移动后不存在,所以自然通过。没有需要修正的读取;`pipeline` 的模块 docstring 写明 | 工作提交 `bca5744b`;code-reviewer 第 1 轮 (d);data-auditor 第 5 项(“aborted”只出现在 2 个 docstring 中,8 处目录遍历的基路径都不是仓库或 e1-v1 根目录) |
| 3a | 评测数值的定义不变;训练的更新、随机流、数据顺序不变 | `tests/test_train.py::test_2_dose_point_evaluation_does_not_change_training`(不评测、评测、评测加保存三种运行的最终 `state_sha256` 与每步 loss、梯度范数全等,F、L、A);data-auditor 第 4 项(新、无回调、HEAD 的旧 `train_run` 三者的日志与最终参数全等) |
| 3b | `train.train_run` 的剂量点:评测之前把上一步的 `logits/ce/loss/lb/lt/kl` 置为 None,`release_gradients` 把可训练参数的 `.grad` 置为 None(下一步在 backward 之前本来就 `zero_grad(set_to_none=True)`)并 `torch.cuda.empty_cache()`;评测之后再 `empty_cache()`;随机流核对保留,另加 `_versions`:可训练参数与优化器状态张量(exp_avg、exp_avg_sq、step)的 id 与原地版本号在评测前后必须相同,否则 IMPLEMENTATION_FAIL。`evaluate`:`sequence_logprobs`、`next_token_logprobs`、`greedy_generate` 在每批末尾 `del` 本批张量;`evaluate_model` 各部分之间 `release_device_cache` | `tests/test_train.py::test_2_gradients_are_released_before_the_evaluation`(F、L、A)、`test_2_a_parameter_or_optimizer_state_change_is_detected`(两种);data-auditor 第 2 项补充(`sequence_logprobs`、`greedy_generate` 新旧逐位相同) |
| 3c | `next_token_logprobs`:`logits[arange(B), last]` 先取每个样本最后一个位置的一行(副本),`del` 整批 logits,再 `float()` 与 `log_softmax`。**采用** | `src/metrix_e1v1/evaluate.py` |
| 3d | 旧的 `next_token_logprobs`、`sequence_logprobs` 连同旧的 `_batches`、`_no_autocast`(取自 HEAD 的 `evaluate.py`)原样留在 `tests/test_evaluate.py`;在 CPU 上用随机初始化的同构小模型(vocab 151,936)比较新旧每个输出:Python float 的 `==` 与 float64 张量的 `torch.equal`。**全等**(两个种子;批大小 1、2、3、4、全部;含填充与人造的短、长上下文;另比较每行 153 个抽样 id;`score_d2` 的分数也与旧实现全等) | `tests/test_evaluate.py::test_3d_d2_last_position_log_softmax_is_bitwise_the_former_computation`(`d/t1_pytest.txt`);data-auditor 第 2 项独立核对:新与旧 17,184 个值逐位相等(两个种子,eager 与 sdpa,最长 781 token) |
| 3e | `sequence_logprobs` 的数学不变,只加 `del` | `tests/test_evaluate.py::test_3e_sequence_logprobs_is_the_former_computation`(D1、QA,新旧逐位全等) |
| 4 | 新解释 **V1-I34(ACCEPTED（Review Gate 2026-12-02）)**。`train.train_run` 在预检模式带回调时,在最后一步之后走正式剂量点的同一段代码(释放、`model.eval()`、`no_grad`、随机流与版本号核对)调用一次回调(dose_index None)。`pipeline.preflight_probe`:读取模型加载与 20 步的峰值,重置峰值计数器,做一次完整的 DEV 评测(`Run.evaluate`,与正式 F、L、A 的剂量点相同),再读评测的峰值。`step2`:每种方法开始前 `gc.collect()` 与清缓存(同正式运行中每次训练之前的状态),再重置峰值(`Run.reset_peaks` 把该步的总峰值留给 `step_info`);记录 `preflight.runs.<方法>.in_training_evaluation`(两个窗口、after_step、seconds)与 `preflight.memory_check`(`compute.preflight_memory_check`:两个窗口中较大的 `max_memory_reserved` > 4/5 × `total_memory` 即 over,精确比较)。ST11 判定之后若有 over:预检记录连同 `stopped`(code None、BLOCKED)提交,再抛出 `ProtocolStop(None, "BLOCKED")`,不训练;实验记录的停止写第 2 步。三次评测在 GPU 时钟中(在 G 中);ST11 公式与常数未改。CPU 上不测量(冒烟中 `measured` false)。RUNBOOK 第 5 节写明预计多用的 GPU 时间:约 3 × t_ev,按作废运行的 t_ev 122.6 秒约 368 秒 ≈ 0.10 小时;E 相应约由 7.595 增到 7.70 小时(界限 7.875 小时) | `tests/test_train.py::test_preflight_evaluates_once_after_its_last_step_on_the_dose_point_path`(F、L、A)、`tests/test_run_v1.py::test_step2_measures_the_in_training_evaluation_and_stops_above_0_80`(80/100 不停、81/100 停)、`test_preflight_memory_check_not_measured_on_the_cpu`;冒烟日志 `preflight memory … not measured on cpu`(`d/t2_smoke.txt`);data-auditor 第 4 项 |
| 5 | 新解释 **V1-I35(ACCEPTED)**。`evaluate`:`_chunks`(`_batches` 与计数共用)、`BATCH_SIZE`、`part_batch_sizes`(`evaluate_model` 也用它:QA 64、D1 16、D2 32)、`part_sequences`(QA 每题 4 个候选输入、D1 窗口 ids、D2 上下文,按评测顺序)、`batch_token_load`(各批 `len(批) × 批内最长`的最大值)、`test_load_check`(TEST > 3/2 × DEV 为 over)。`pipeline.test_load_precheck` 在 `test_evaluate` 中读 TEST 文件之后、读已提交记录与 CPU 加载 N、GPU 时钟、写标记之前运行;只打印计数;over 即 `ProtocolStop(None, "BLOCKED")`,不写标记、不写实验记录(`run_test_evaluate` 现有的“标记之前无停止码”规则),TEST 不算已开始 | `tests/test_evaluate.py::test_batch_token_load_counts_the_batches_the_evaluation_forms`(forward pre-hook 记录送入模型的形状)、`test_test_load_check_against_dev`(恰为 1.5 倍不 over、超过即 over);`tests/test_step11.py::test_test_load_precheck_prints_counts_and_stops_before_the_marker`、`test_the_test_load_precheck_stops_test_evaluate_before_the_marker`;data-auditor 第 3 项(DEV:QA 2,432、D1 4,096、D2 24,992) |
| 6 | RUNBOOK 开头新增“作废的一次运行与重跑”:作废运行在 `aborted/run_20261202T062544Z/`;代码不读 `aborted/`;重跑从第 1 步开始,新机器、新克隆、新 `<work>`;新的租卡须有 `approvals/03_gpu_rental.md`,`approvals.require` 的规则不变(同一事件的已推送文件都须有效,用序号最大的一个);Gate D 与 MARGIN_RECORD 在重跑中按同一规则重新产生,作废运行的数值只作对照报告,不作选择。第 3 节、3.5、3.6、3.9、第 4 节表格、第 5 节(预检、评测的显存、停止表两行、重跑与恢复)、第 7 节同步 | `RUNBOOK_A100_V1.md`(工作提交) |
| 7 | RUNBOOK 写明:重跑的结果报告须写明 E1-V1 有一次作废的运行(2026-12-02),以及作废运行与重跑的 σ_N、margin 对照(四个指标各两个值;作废运行的值读自 `aborted/run_20261202T062544Z/gate_d_record.json` 的 `noise.<M>.sigma_N` 与 `margin_record.json` 的 `margin.m`);formal 结束后给 Owner 的报告也列出这张表。作废运行的值(供对照):σ_N = D1-all 0.023786、D1-diff 0.027753、D1-same 0.045696、D2 0.017770;m = 0.047572、0.055506、0.091392、0.035540 | `RUNBOOK_A100_V1.md` 开头;`aborted/run_20261202T062544Z/margin_record.json` |

## 结论一览

| 内容 | 状态 | 证据 |
|---|---|---|
| 第一步:Owner 消息原文与收到时间,作为一个证据提交先提交并推送 | 完成:`731195d54f2532b903b029128f6ab37e31d152f0`(在任何其他动作之前) | `tasks/IMPL_D_OWNER_MESSAGE.md`;`d/push_evidence_commit.txt` |
| 第 0 步 | 完成:两个 agent 文件的 tools 行与已加载定义相同(本轮没有改动它们);`~/.claude/CLAUDE.md` 现在与分支上的 `metrix/CLAUDE.md` 逐字节相同;两个 agent 文件的 `~/.claude/` 副本仍是 Pilot 的旧版本(以仓库为准);五个冻结文件与冻结提交逐字节相同 | `d/t0_step0.txt`;`reviews/tree-fcd54380…/preflight_tools_check.txt` |
| 裁决第 1–7 项 | 完成(上表) | 上表 |
| `pending()` | **空**(`pending_problem()` 为 None;35 条全部 ACCEPTED:V1-I1–V1-I33 `ACCEPTED（Review Gate 2026-11-29）`,V1-I34、V1-I35 `ACCEPTED（Review Gate 2026-12-02）`) | `d/t3_pending_on_work_commit.txt`;`tests/test_damage_data.py::test_interpretation_statuses_after_the_ruling_of_2026_12_02` |
| 第 3d 项的比较 | **全等**(新旧每个输出逐位相等);第 3c 项采用 | `d/t1_pytest.txt`;`audit/stdout/impl_d/id_2_d2_bitwise.txt` |
| 测试 | 全部 **329 项通过**(阶段 C 补丁 310 项,本轮新增 19 项) | `d/t1_pytest.txt`(测试树 `ab3919e9…`) |
| 冒烟(修改后重跑) | RESULT: PASS | `d/t2_smoke.txt`、`d/smoke/` |
| 终止前核对的演练(修改后重跑) | **比对项数 27,395,不一致数 0,清单缺项数 0** | `audit/termination_check_d.py`、`audit/stdout/impl_d/id_termination_check.txt`、`audit/termination_check_drill_d.md` |
| 审查 | 工作提交:code-reviewer 与 data-auditor 各 1 轮,都是 PASS(无 BLOCKER、无 MAJOR),没有第 2 轮 | 下文“审查” |
| 登记未修 | 10 条(`reports/DEFERRED_MINORS.md` 第 9 节,ID-1–ID-10;未修的 MAJOR 0 条) | 下文 |
| 状态 | IMPLEMENTATION_READY | — |

## 提交(本轮 4 个,上限 4 个)

| # | 提交 | 内容 | 审查 | 推送记录 |
|---|---|---|---|---|
| 1 | `731195d54f2532b903b029128f6ab37e31d152f0` | 证据提交:`tasks/IMPL_D_OWNER_MESSAGE.md` | 不审查(证据) | `d/push_evidence_commit.txt`(`5926842..731195d`) |
| 2 | `fc5d050162b3a1ca014530c9dca4bab635b133c0` | 移动提交:`results/` 的 28 个文件 → `aborted/run_20261202T062544Z/`(R100),`README.md` | 不审查(裁决第 1 项) | `d/push_move_commit.txt`(`731195d..fc5d050`) |
| 3 | `bca5744b1b3ba08f9430aee39fbd50aacdb79272` | 工作提交:裁决第 2–6 项的代码、测试与 RUNBOOK;PROVENANCE;原始输出 `d/t0`、`t1`、`t2`、`provenance_check*`、`smoke/` | 两份审查各 1 轮;提交的树 `fcd54380d458c996694a2fe3fc44205e7bb73230` = 审查的暂存树 | `d/push_work_commit.txt`(`fc5d050..bca5744`;推送后 `refs/tags/metrix-e1-v1-frozen^{}` 仍为 `9a19e70e…`) |
| 4 | 本报告提交 | 本报告;`reports/DEFERRED_MINORS.md` 第 9 节;`reviews/tree-fcd54380…/`;data-auditor 的脚本(`audit/id_*`、`termination_check_d.py`)、完整 stdout(`audit/stdout/impl_d/`)与结论(`audit/termination_check_drill_d.md`);`d/` 下的移动脚本与原始输出、三个推送记录、`t3_pending_on_work_commit.txt`、`t1_pytest_interrupted.txt` | 不审查(报告与证据提交) | 见最终回复 |

## 改动的文件(工作提交 `bca5744b`)

- `src/metrix_e1v1/train.py`:`release_gradients`、`_versions`;剂量点的释放、缓存清理与版本号核对;预检模式带回调时的评测点(第 3b、4 项)。
- `src/metrix_e1v1/evaluate.py`:`release_device_cache`、`_chunks`;`sequence_logprobs`、`next_token_logprobs`(第 3c 项)、`greedy_generate` 的逐批释放;`BATCH_SIZE`、`part_batch_sizes`、`part_sequences`、`batch_token_load`、`TEST_LOAD_PARTS`、`TEST_LOAD_RATIO`、`test_load_check`;`evaluate_model` 用 `part_batch_sizes` 并在各部分之间清缓存(第 3b、3c、3e、5 项)。
- `src/metrix_e1v1/compute.py`:`PREFLIGHT_MEMORY_FRACTION`(4/5;不是冻结值)、`memory_peaks`、`reset_memory_peaks`、`total_memory`、`preflight_memory_check`(第 4 项)。
- `src/metrix_e1v1/pipeline.py`:`Run.reset_peaks`、`step_info` 的峰值;`preflight_probe` 与 `step2` 的测量、判定与停止;`test_load_precheck` 与它在 `test_evaluate` 中的位置;docstring(第 2、4、5 项)。
- `src/metrix_e1v1/interpretations.py`:V1-I34、V1-I35,`ACCEPTED_D`。`src/metrix_e1v1/mode.py`:docstring。
- `tests/`:`test_evaluate.py`、`test_train.py`、`test_run_v1.py`、`test_step11.py`、`test_damage_data.py`(新测试 19 项;`_marker_run` 中加入 `test_load_precheck` 的替身,两处既有测试的调用顺序加 `"test_load"`)。
- `RUNBOOK_A100_V1.md`:见上表第 4–7 项。
- `reports/impl/PROVENANCE.md`:各行加“阶段 D 补丁”的说明;`d/provenance_check.py` 为 c2 的同一脚本的副本(只改输出路径与阶段名),RESULT: PASS(`d/provenance_check.txt`;`metrix/e1-pilot/` 无改动,`metrix/` 以外只有两个 agent 定义与起点不同,未改)。

协议、四个 JSON、`PROTOCOL_FROZEN` 没有改动(`d/t0_step0.txt`)。

## 测试、冒烟与演练

- 测试:`d/t1_pytest.txt`,在暂存树 `ab3919e9f6dbb3e1838b29a5e27d75bfb6033366` 上,**329 passed**(557 秒)。审查树 `fcd54380…` 与测试树相比只多了 6 个原始输出文件;代码、测试、RUNBOOK、PROVENANCE 的 diff 为空(`reviews/tree-fcd54380…/tested_vs_reviewed_round1.txt`)。
- 冒烟:`run_v1.py smoke --steps-per-pass 2 --eval-units 4`,新的 `--work`(仓库之外),CPU,随机小模型。冒烟前后 `git write-tree` 都是 `ab3919e9…`;最后两行 `smoke completed: NOT_TESTED`、`RESULT: PASS`;`<work>` 下 TEST 文件 0 个;本仓库没有 `results/`,冒烟前后不变;冒烟报告中的终止前自检 PASS。第 2 步日志 `preflight memory of the in-training evaluation …: not measured on cpu`;冒烟仓库的预检记录中三种方法的 `in_training_evaluation` 都在第 20 步之后(秒数 2.65、2.60、2.61),`memory_check.measured` false。两个 TEST 命令在 `testgate.code_commit` 处被拒(代码当时暂存而未提交),进程内授权因 Gate 0 记录未提交被拒。
- 演练(data-auditor,只含冒烟裸仓库的新克隆;自写脚本 `audit/termination_check_d.py`,由 `termination_check_c2r2.py` 复制后加 V1-I34 的核对,旧文件未改):**比对 27,395 项,不一致 0,清单缺项 0**(3,400 项存在);TEST 的 D2 4 行、DEV 的 D2 428 行都由 4 个字母分数与序号重算,用标志代替的行数 0;新增的 V1-I34 核对 20 项 0 不一致;埋入的改动全部被报出(`id_8_mutation.txt`);另一进程重跑 stdout 逐字节相同;范围外的附加一致性核对 42 处差异,仍是已登记的 `wall_seconds` 副本差(IC-44)。

## code-reviewer 对 Review Gate 三个问题的回答(摘要;原文 `reviews/tree-fcd54380…/code-reviewer_round1.md`)

1. **剂量点评测前后参数、优化器状态与随机流是否与修改前逐位相同**:相同(CPU 由测试验证,GPU 未验证)。新增的操作只有三类——局部张量名置 None(`train.py:604`)、梯度置 None 并清缓存(`459-467`、`605`)、评测后再清缓存(`612-613`)——都不碰参数数据、`opt.state` 与随机数生成器;下一步在 backward(`584`)之前本来就 `zero_grad(set_to_none=True)`(`583`),梯度、裁剪与 AdamW 更新逐位相同;最后一个剂量点之后没有代码再读 `.grad`;`_same_rng` 保留(`601`、`614-616`),新增 `_versions`(`470-478`,取值 `606`,比较 `617-619`);schedule 在循环外一次算出(`544`),预检仍取前 20 步(`545-546`)。`_versions` 不覆盖 `p.data = …` 式替换、param_groups 超参与 buffer,评测路径中没有这些操作。
2. **训练中评测时显存里还留着的张量**(参数 1,720,574,976 个,FP32 6.41 GiB):F ≈ 19.2 GiB(参数 6.41 + AdamW 两个状态 12.82;已释放梯度 6.41 与上一步约 39 MB 的 bf16 logits);L ≈ 6.8 GiB(冻结底座 6.41 + LoRA 0.13 + AdamW 0.26;已释放 LoRA 梯度 0.13);A ≈ 25.6 GiB(参数 6.41 + AdamW 12.82 + 冻结底座副本 6.41;已释放梯度 6.41 与锚文本 logits 约 0.15 × 2)。评测本身在其上,D2 最长一批 32 × 781 时 forward 到 lm_head 同时有 FP32 logits 14.15 GiB、KV cache 5.34 GiB(`use_cache` 取 config 默认)、hidden 0.19 GiB,约 19.7 GiB。估计 allocated 峰值 F ≈ 39、L ≈ 26.5、A ≈ 45.5 GiB(未验证);0.80 界限为 63.4 GiB(比较 reserved),余量最小的是 A。
3. **D2 一批的瞬时显存需求减少多少**:修改前约 35.8 GiB(logits 14.15 + 整批 log_softmax 14.15 + 上一批仍被引用的 logp 约 7.5,由作废运行的 n_dev 峰值与 OOM 时的已分配量推出);修改后峰值在 lm_head 约 19.7 GiB,log_softmax 时只需约 0.036 GiB。第 3c 项本身在 log_softmax 时刻少 15,169,290,240 B ≈ 14.13 GiB;第 3b 项去掉上一批的残留,本数据顺序下约 7.5 GiB、最坏 14.15 GiB;D2 峰值约 35.8 → 19.7 GiB,少约 16 GiB(未验证)。

## 审查

调用前都核对了两个 agent 文件的 tools 行与已加载定义(`reviews/tree-fcd54380…/preflight_tools_check.txt`;本轮没有改动两个文件)。调用文字的第一句按 `metrix/CLAUDE.md` 第 5 节第 6 条固定;两份调用都写入防范对象原文;调用 data-auditor 时还写入 V1-I5 的定义原文。转录原样复制,报告原文用 `metrix/e1-pilot/reports/round6/review_extract.py` 原样提取;`extract_log.txt` 核对两份转录的第一条消息与调用文字相同(都为 True)。data-auditor 的 PASS 仅作参考(`metrix/CLAUDE.md` 第 10 节)。

| 轮 | 暂存树 | code-reviewer | data-auditor |
|---|---|---|---|
| 1(唯一一轮) | `fcd54380d458c996694a2fe3fc44205e7bb73230`(= 工作提交 `bca5744b` 的树) | **PASS**;无 BLOCKER、无 MAJOR;10 个 MINOR;回答了三个问题 | **PASS**;演练 27,395 / 0 / 0;第 2–7 项都与预期一致(第 3d 项新旧 17,184 个值逐位相等;第 5 项 30 项检查 0 失败;第 4 项 35 项 0 失败;移动 75 项 0 失败;数据 9/9;TEST 隔离 22 项 0 违反);3 个 MINOR(与 code-reviewer 重合) |

第 1 轮之后没有任何改动(只修 BLOCKER 与实质性 MAJOR,本轮没有),工作提交的树就是第 1 轮审查的暂存树。

审查记录:`reviews/tree-fcd54380d458c996694a2fe3fc44205e7bb73230/`:`*_round1_prompt.txt`(调用文字)、`*_round1_transcript.jsonl`(原始转录)、`code-reviewer_round1.md` / `data-auditor_round1.md`(原文)、`extract_log.txt`、`review_input_round1.diff`、`review_input_round1_code.diff`、`tree_round1.txt`、`launch_time_round1.txt`、`preflight_tools_check.txt`、`tested_vs_reviewed_round1.txt`。

## 登记未修的条目

`reports/DEFERRED_MINORS.md` 第 9 节:ID-1 至 ID-10(data-auditor 的 3 条并入 ID-5、ID-6、ID-10)。**登记未修 10 条**;已处理 0 条;未修的 MAJOR 0 条。其中两条是 RUNBOOK 文字的不准确,在此更正说明(RUNBOOK 本身按“只修 BLOCKER 与实质性 MAJOR”未改):

- ID-1:协议 6.3 写评测“不改变参数、梯度、优化器状态与任何随机流”;现在剂量点评测之前梯度被置为 None,这是裁决第 3b 项允许的释放(“例如已不需要的梯度”),对训练逐位无影响(下一步在 backward 之前本来就置为 None)。RUNBOOK 第 5 节“评测不改变参数、优化器状态与随机流”漏了这一说明。
- ID-3:RUNBOOK 第 5 节“修改后 D2 一批只需模型输出的 logits(最长一批约 14.15 GiB)与每样本一行的 log_softmax”低估了:forward 期间另有 KV cache 约 5.34 GiB 与 hidden,最长一批约 19.7 GiB(code-reviewer 的估计,未验证)。

## 重跑时仍可能显存不足(或停止)的地方

1. **D2 的 lm_head 仍一次分配整批 logits**:DEV 最长一批 32 × 781 为 14.15 GiB 的单块分配,另有 KV cache 约 5.34 GiB(ID-2:打分的 forward 没有关闭 `use_cache`)。训练中评测时 A 的估计峰值约 45.5 GiB allocated(code-reviewer,未验证),reserved 更高;余量最小的是 A。第 2 步的实测(V1-I34)会在任何正式训练之前量到它,超过 0.80 × 总显存即 BLOCKED。
2. **分配器碎片**:作废运行的 OOM 时有 19.86 GiB“已保留未分配”。现在剂量点评测前后都清缓存,D2 不再需要第二块 14.15 GiB,但单块 14.15 GiB 的 logits 仍可能在碎片化的缓存中分配失败;没有设置 `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True`(属环境改动,裁决未要求)。
3. **预检的训练中评测若真的 OOM**,按崩溃处理(不写预检记录,实验记录的停止没有码与状态),不是裁决规定的 BLOCKED 记录(ID-4)。都发生在第 2 步、任何正式训练之前。
4. **TEST**:前置核对允许到 DEV 的 1.5 倍,D2 TEST 的 logits 最多约 21.2 GiB、KV 约 8 GiB,加常驻的 N 与被评模型约 12.8 GiB,合计约 42 GiB(code-reviewer,未验证;TEST 评测不在训练中)。EM(只在 TEST 上)不在前置核对的范围内(裁决只列 QA、D1、D2);其上下文短于 QA 的输入,KV cache 随生成长度增长。
5. **GPU 上的逐位相等**:第 3d 项只在 CPU 上验证(裁决的要求);GPU 上同样成立依赖 log_softmax 末维 kernel 每行独立与行的对齐(ID-10)。
6. **不是显存,但会停下**:ST11 的余量变小。按作废运行的实测值,加入三次训练中评测后 E ≈ 7.70 小时,距界限 7.875 小时约 0.17–0.18 小时;code-reviewer 估计 E 对 t_ev 的灵敏度约每秒 0.048 小时,t_ev 增加约 3.5 秒(约 3%)就会触发 ST11。若计入作废运行的 2,270 GPU 秒,E ≈ 8.33 小时 > 7.875 小时(见下文待决第 1 项)。

## 事件与偏差(如实列出)

1. **一次中断的测试运行**:第一次全量测试运行到约 21% 时,我发现 `step2` 在 F、L、A 三次预检运行之间没有清缓存(后一种方法的 reserved 会含前一种方法的缓存,而正式运行中每次训练之前都已清缓存),于是终止了它,在 `step2` 中加入 `gc.collect()` 与清缓存,重跑了 PROVENANCE 核对与全量测试。中断的输出保留为 `d/t1_pytest.txt` 之外的 `d/t1_pytest_interrupted.txt`(不支撑任何结论)。PROVENANCE 核对的第一次输出(在加入这两行之前的暂存树 `4cadb2e5…` 上,RESULT: PASS)被第二次的同名文件覆盖,没有单独保存;第二次的输出在测试树上,RESULT: PASS。
2. **等待审查时的一次误判**:我用 `grep` 等待 data-auditor 交回报告时,一个字符串匹配提前成立,提取出的是未完成的中间文本;该文件移到会话临时目录,没有使用。正式的提取在 data-auditor 交回之后进行(`extract_log.txt`)。
3. **data-auditor 的临时克隆** `audit/tmp_drill_clone_d/` 已移到会话临时目录 `moved_from_audit/`,没有入库,没有删除。
4. **会话的停止钩子**两次要求提交未提交的改动;按 `metrix/CLAUDE.md` 第 5 节,工作提交在两份审查完成之前没有提交。
5. **TEST**:本轮没有生成、读取或统计任何 TEST;没有下载或加载模型权重;没有使用 GPU。

## 待 Review Gate 决定

1. **重跑的 GPU 时钟**(ID-8):RUNBOOK 写的是“新的 `<work>` 有新的 `gpu_clock.json`,ST7 读重跑的时钟”,即作废运行的 2,270 GPU 秒不计入重跑的 ST7、ST11。这由裁决第 6 项“使用新的 <work>”推出,代码也这样读,但裁决原文没有写明,也没有登记为解释。这一读法对 ST11 是决定性的:若计入,按作废运行的实测值 E ≈ 8.33 小时 > 7.875 小时。请确认。
2. **协议 6.3 的“梯度”**(ID-1):请确认剂量点评测之前释放梯度属于裁决第 3b 项的范围,与协议 6.3“不改变……梯度”不冲突(训练逐位不变)。
3. **KV cache**(ID-2):是否在以后的修复中对打分的 forward 关闭 `use_cache`(可省约 5.34 GiB;须像第 3d 项一样做逐位核对)。本轮未改。

## 待 Owner 决定

1. 是否为重跑租用新的 A100:须先把 `approvals/03_gpu_rental.md` 入库并推送(RUNBOOK 开头与第 4 节),重跑从第 1 步开始,新的机器、新的克隆与新的 `<work>`;检出的须是工作提交 `bca5744b` 或其后的提交。
2. ST11 余量约 0.17 小时(上文第 6 项);若预检的 E 超过 7.875 小时,按 ST11 停止(BLOCKED)。

## 推送

- 证据提交 `731195d`:`5926842..731195d`(`d/push_evidence_commit.txt`)。
- 移动提交 `fc5d050`:`731195d..fc5d050`(`d/push_move_commit.txt`)。
- 工作提交 `bca5744`:`fc5d050..bca5744`(`d/push_work_commit.txt`;推送后远端分支为 `bca5744b…`,`refs/tags/metrix-e1-v1-frozen^{}` 仍为 `9a19e70e…`)。
- 本报告提交:推送输出在最终回复中给出,并随下一阶段的第一个提交入库。
- 没有 force push,没有创建或推送标签,没有 PR。
