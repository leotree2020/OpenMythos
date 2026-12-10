SANDBOX：不是证据

# SB6 / SB7 · CPU 上的验收输出（sb6/acceptance/ 与 sb7/acceptance/）

本目录是修正（`../OWNER_MESSAGE_PATCH.md`，第 1–4 项）之后的验收：在最终文件上重跑估算、全部 6 个冒烟、strace 检查、两个分析重算与两个测试文件。修正之前（提交 b115f78）的验收输出在 git 历史中的 b115f78；其中 `../../sb7/acceptance/sb7_test_run1_stdout.txt`（那次验收第一次运行的失败测试输出）原样保留。

运行环境：Claude Code 远程云容器（主机名 `vm`），仅 CPU（4 核，内存 15 GB），无 GPU；Python 3.13.18。venv 按 `metrix/e1-v1b/requirements.lock` 与 `metrix/sandbox/sb4/requirements_ifeval.lock` 安装，另装 pyflakes 3.4.0 与 pytest，只用于检查（`env_stdout.txt`：`pip check` 为 No broken requirements found）。输入目录 `$S/inputs` 由 `sb3_data.py fetch`、E2B 的 `fetch-config`（只有 `config.json`，没有权重文件）、`sb4_data.py fetch` 与 `sb6_data.py fetch` 生成；E2B 的非 TEST 数据 `$S/data` 由 E2B 的规则在 CPU 上生成（只用于 `test_sb6` 中读数据的测试）。

没有下载或加载任何模型权重：冒烟用随机初始化的同构小模型（只读 `config.json`；`test_inputs_have_no_weights`）；冒烟中 SB6 存盘、SB7 加载的“阶段 1 权重文件”是这个小模型的（39,202,461 字节），留在临时目录，未入库。没有生成、下载或读取任何 TEST 文件（见下面的 strace 检查）。GSM8K 只用 train 划分。

命令原文见 `acceptance_commands.sh.txt`（从仓库根目录运行，`$S` 是本会话的临时目录；开头的说明写明了本次之前的试跑与第一次运行）。原始输出先写到 `$S/acc_patch`，再复制进 `sb6/acceptance/`（SB6 与共同部分）与 `sb7/acceptance/`（SB7 部分），每个文件的第一行是复制时加的标签，其余是命令的原始输出；`sb6_estimate.py`、`sb6_data.py`、`sb6_check_trace.py`、两个分析脚本与比较脚本自己也打印一行标签，所以这些文件开头有两行。strace 原始日志留在临时目录，未入库。冒烟的标准输出由运行命令直接写入 `../smoke/smoke_stdout.txt`、`../smoke_timelimit/{hard,soft}/smoke_stdout.txt` 与 `../../sb7/` 下的同名位置。

## 文件与结论

第二次运行（10:16–10:26 UTC）的输出。第一次运行（10:06–10:16 UTC）有 1 个 SB7 测试失败（`test_summary_renders_from_the_json_also_as_an_a100_result`：修正第 1 项的改动使从 JSON 渲染的摘要把阈值分数原样印成 `3/4`，修正后重跑全部），并且与 b115f78 的比较把阶段 1 打分的标签字段 `check_kind` 的不同列为 DIFFERENT（比较脚本改为另列两个标签、不含标签地比较）；那次只保留这两个输出（`../../sb7/acceptance/sb7_test_patch_run1_stdout.txt`、`../../sb7/acceptance/checkpoint_vs_replay_smoke_patch_run1_stdout.txt`），说明见 `acceptance_commands.sh.txt` 开头。

| 文件 | 内容 | 结论 |
|---|---|---|
| `env_stdout.txt` | 主机、CPU、内存、Python、`pip check`、库版本、strace、提交号与工作区状态 | `exit=0` |
| `estimate_stdout.txt` | `sb6_estimate.py`：两个运行的分项估算（实测 / 推算；新增权重文件的存盘、文件哈希、加载与读材料文件四项，见 RUN_ON_A100.md 第 0 节）、时间规则的回放、减量建议、SB7 有 / 没有 SB6 的文件两种做法、磁盘、显存、四种模拟时钟设计 | `RESULT: DONE`；四种模拟时钟设计都 `designed outcome met`；数字见下面“估算” |
| `check_trace_estimate_stdout.txt` | `sb6_check_trace.py`：估算脚本在 strace 下打开过的文件 | `RESULT: PASS`；`metrix/e2b/results/` 下只打开 `runs/` 中 F-stage1、A-stage1、F-seq、A-seq、F-rep4 × 101 / 202 / 303 的 15 个 DEV 运行记录（读 `timing.save`、`timing.reload` 与 checkpoint 字节数）；TEST 守卫拒绝的路径：none |
| `fetch_stdout.txt` | `sb6_data.py fetch`（Dolly 已在输入目录中：向 Hub 要固定 revision 的文件并核对）：Dolly 的 sha256 与大小、SB4 的 8 个输入、两种复习题的选取 | `RESULT: PASS`，`exit=0` |
| `check_trace_fetch_stdout.txt` | `sb6_check_trace.py --fetch`：下载命令打开过的文件 | `RESULT: PASS`；`metrix/e2b/results/` 下没有打开任何文件；TEST 守卫拒绝的路径：none |
| `check_trace_sb6_smoke_stdout.txt`、`check_trace_sb6_sim_hard_stdout.txt`、`check_trace_sb6_sim_soft_stdout.txt` | `sb6_check_trace.py`：三个 SB6 冒烟在 strace 下打开过的文件 | 三个都 `RESULT: PASS`；`metrix/e2b/results/` 下只打开 `n_dev_record.json`；`--work` 下有 `stage1/DIET-s1-<种子>-step<步数>.pt` 与它的 `.pt.tmp`（先写临时文件再改名）；TEST 守卫拒绝的路径：none |
| `../../sb7/acceptance/check_trace_sb7_*_stdout.txt` | 同上，三个 SB7 冒烟；另列 SB6 工作目录（`--sb6-work $S/w6_smoke`）下打开过的文件 | 三个都 `RESULT: PASS`；`metrix/e2b/results/` 下只打开 `n_dev_record.json`、`runs/F-rep4-101.json`、`runs/F-rep4-202.json`（SB7 手册第 0 节的只读记录）；SB6 工作目录下：正常时钟冒烟打开 `sb6_materials.json` 1 次、两个 `.pt` 各 2 次（文件 sha256 一次、加载一次）；SB7 自己的工作目录下没有打开任何文件（没有重新生成材料）；TEST 守卫拒绝的路径：none |
| `sb6_analysis_recompute_stdout.txt` | `sb6_analysis.py` 作为脚本，从三个 SB6 冒烟结果重算分析，与存下的比较 | 三个都 `equal to the stored one`，`RESULT: PASS` |
| `../../sb7/acceptance/sb7_analysis_recompute_stdout.txt` | `sb7_analysis.py` 作为脚本，从三个 SB7 冒烟结果重算分析与判定，核对第一行 | 三个都 `verdict recomputed: DIET_FAIL (stored: DIET_FAIL)`、`equal to the stored one`，`RESULT: PASS`（冒烟的判定词来自随机小模型的数值，不是结果） |
| `../../sb7/acceptance/checkpoint_vs_replay_smoke_stdout.txt` | 两个正常时钟冒烟与 b115f78 的同一冒烟（修正之前：SB7 重新生成材料、重放阶段 1；同样每个冒烟 1 个 CPU 线程）逐项比较，去掉计时字段：每步训练记录、每次检查、终点检查、四项测量、结局与停止步数；SB7 另比较阶段 1 打分（现在来自加载的权重文件，b115f78 来自重放）与 a₀ | 全部 `equal`，`RESULT: PASS`：SB6 存盘不改变 SB6 的任何数值；SB7 从加载的阶段 1 模型出发的阶段 2 与 b115f78 从重放的阶段 1 模型出发的阶段 2 逐步相同（种子 101 15 步、种子 202 6 步）。阶段 1 打分只有标签 `check_kind` 不同（打印在输出中） |
| `sb6_test_stdout.txt` | `pytest -v test_sb6.py`（设置了 `SB6_INPUTS` 与 `SB6_DATA`，没有跳过） | **46 passed** |
| `../../sb7/acceptance/sb7_test_stdout.txt` | `pytest -v test_sb7.py`（同样设置了两个变量） | **40 passed** |
| `../../sb7/acceptance/sb7_test_patch_run1_stdout.txt` | 本次第一次运行的 `test_sb7.py` | 1 failed（见上），39 passed |
| `../../sb7/acceptance/checkpoint_vs_replay_smoke_patch_run1_stdout.txt` | 本次第一次运行的比较 | 除阶段 1 打分（只有标签不同）外全部 `equal`；`RESULT: FAIL`（见上） |
| `pyflakes_stdout.txt` | `pyflakes metrix/sandbox/sb6/*.py metrix/sandbox/sb7/*.py` | 无输出，`exit=0` |

## 修正各项的验收

- **第 1 项（判定 D2：阶段 1 的结果为 REACHED 或 COARSE_JUMP）**：`test_verdict_coarse_jump_counts_as_learned`（一个种子 COARSE_JUMP、其余全部满足 → DIET_PASS；两个种子都 COARSE_JUMP 也是 DIET_PASS；该行的文字“种子 101：阶段 1 的结果为 REACHED 或 COARSE_JUMP”、阈值“REACHED 或 COARSE_JUMP”、满足）、`test_verdict_never_fails`（一个种子 NEVER → DIET_FAIL，只列这一项）、`test_verdict_each_fail_class` 的第一类（NEVER）；摘要表的文字由 `test_summary_renders_from_the_json_also_as_an_a100_result` 与三个 SB7 冒烟的 `sb7_summary.md` 核对。修正之前“COARSE_JUMP 不满足”的那一类测试已删去（与第 1 项相反）。
- **第 2 项（材料：先读 SB6 的文件）**：`test_materials_from_sb6s_file`（存在且相同：读文件、来源记为 `SB6's file`、只有 `read_materials` 一个计时操作、不生成）、`test_materials_from_sb6s_file_different_stops_the_run`（存在但不同：MATERIALS_MISMATCH，运行停止，后面的单元 NOT_RUN，判定 INVALID）、`test_materials_regenerated_without_sb6s_file`（不存在：重新生成、核对，来源记为 `regenerated`）、`test_materials_mismatch_gives_invalid`；冒烟：三个 SB7 冒烟都 `source SB6's file`、sha256 相同（`689459152df5…`）。
- **第 3 项（阶段 1 权重）**：存盘：`test_save_stage1_writes_the_file_and_its_hashes`（文件路径、文件 sha256、state_sha256、字节数；存盘与文件哈希是两个计时操作；读回相同；同名文件拒绝覆盖）、`test_save_counts_in_the_60_minute_rule`（存盘按 × 1.5 规则预计超过 60 分钟时不开始、不产生文件）、`test_check_stage1_dir`（`<work>/stage1` 已有文件或可用磁盘不足时拒绝）、`test_for_sb7_carries_the_checkpoint`。加载：`test_unit_seed_from_sb6s_model_file`（相同：加载、打分比较、阶段 2，不重放；文件 sha256 不同、加载后 state_sha256 不同、打分不同：都是 CHECKPOINT_MISMATCH，该种子停止）、`test_unit_seed_paths`（文件不在：重放）。**“加载后阶段 2”等于“重放后阶段 2”**：`test_loaded_stage1_then_stage2_equals_replay_then_stage2`（SB6 的阶段 1 带检查跑到 COARSE_JUMP 第 12 步并存盘；SB7 的加载与重放两条路得到相同的 state_sha256；从两者各做 15 步阶段 2，每步的 state_sha256（15 个各不相同）与 loss、ce、extra_loss、grad_norm、lr、行都相同），以及上面冒烟层面的 `checkpoint_vs_replay_smoke_stdout.txt`。估算：`test_estimate_model_file_items`、`estimate_stdout.txt`（存盘与文件哈希计入 SB6 的 60 分钟规则的回放）。
- **前提（阶段 2 用新的优化器与学习率调度）**：成立。`metrix/sandbox/sb6/sb6_train.py` 的 `train_stage_diet` 每次调用都新建优化器（第 168 行 `opt = T.make_optimizer(params, tr, spec.learning_rate, spec.weight_decay)`），学习率按本阶段的步数从预热重新开始（第 203 行 `lr = T.lr_at(s, spec.learning_rate, contract.warmup)`）；SB7 的阶段 2 由 `run_sb6.train_with_checks` 重新调用它；E2B `train.py` 第 3 行的说明同样（“new optimizer (empty state) and its own warmup”）。权重文件只含 float32 的 state dict，不含优化器状态，所以加载不会改变阶段 2。
- **第 4 项**：两份 RUN_ON_A100.md、估算脚本与其输出已同步；SB6 / SB7“同一代码”核对保留（`run_sb7.read_sb6`：SB6 结果中记录的 sb6 / sb4 脚本 sha256 与 SB7 运行时的不同即拒绝；`test_read_sb6_refusals`；三个 SB7 冒烟都通过了这一核对）；两份手册写明 SB6 的工作目录在 SB6 结束后不得删除或移动。

## 估算（`estimate_stdout.txt`；EXPECTED / SLOW / LATEST，各操作之和）

| 运行 | EXPECTED | SLOW | LATEST |
|---|---|---|---|
| SB6 | 44.3 分钟 | 58.8 分钟 | 77.4 分钟：种子 202 CUT（59.9 分钟时逐步检查按 × 1.5 规则不开始）；建议（不改动）：阶段 1 上限 160 → 106 步 |
| SB7，有 SB6 的文件（预期的做法） | 25.9 分钟 | 33.0 分钟 | 50.1 分钟 |
| SB7，没有 SB6 的文件 | 35.3 分钟 | 44.0 分钟 | 64.2 分钟：种子 202 CUT（59.8 分钟时 GSM8K 生成不开始）；建议（不改动）：GSM8K 200 → 32 题，或材料 300 + 300 → 128 + 128，或阶段 2 上限 200 → 170 步 |

新增的四项：存盘 EXPECTED 17.5 秒（E2B 15 个 DEV 运行记录的实测均值）、SLOW / LATEST 56.0 秒（推算）；文件 sha256 37.1 秒 / 57.6 秒（推算）；加载 19.9 秒（E2B 9 个重载记录的实测均值）/ 57.6 秒（推算）；读材料文件 1 秒 / 2 秒（推算）。磁盘：两个阶段 1 权重文件 2 × 6,882,432,207 字节 = 13.76 GB（E2B 实测的 checkpoint 字节数），`run_sb6.py` 在可用少于 14.76 GB 时拒绝运行。

## 测试覆盖（OWNER_MESSAGE.md B 部分与 E 部分；修正各项见上一节）

**B 部分要求的两项 CPU 测试**

- (a) 复习材料为空时，DIET 的一个阶段等于 E2B 的 `train_stage`：`test_empty_review_equals_e2b_train_stage`（阶段 1 与阶段 2 各 8 步：每步的 state_sha256，以及每步的行、学习率、事实 token 数、交叉熵、损失、梯度范数都相同）、`test_empty_review_equals_e2b_with_checks_and_stop`（带 E2B 的检查与停止：state_sha256、结局、s*、转逐步步数、停止步数、每次检查的步数与种类都相同）。
- (b) 自答损失只来自回答位置：`test_answer_ce_reads_answer_positions_only`（等于手算的回答 token 均值 NLL；梯度只落在预测回答 token 的位置上，提示位置与最后一个位置的梯度为 0；改动全部提示 token 不改变损失；回答起点为 0 或序列长度时拒绝）。
- 另有 `test_diet_gradient_equals_its_loss_in_one_graph`（阶段 1 与阶段 2）：两段反传累积的梯度，等于把“事实损失 + 1.0 × 6 项均值”放在一张图里反传的梯度。

**材料与输入**

- `test_gsm8k_review_rows_train_only_and_disjoint`、`test_dolly_selection`、`test_dolly_exclusion_by_hand`、`test_materials_record_roundtrip`、`test_review_step_cycles_through_the_order`、`test_estimate_prompt_tokens_from_the_inputs`。

**计划与流**

- `test_plan`、`test_plan_refusals`、`test_dataclass_spec_is_frozen_e2b`、`test_stage2_takes_f_rep4s_old_sentences`、`test_stage2_rule_checks_every_third_step`、`test_replay_without_checks_equals_the_checked_run`、`test_never_end_point_scores_both_batches`、`test_smoke_design_paths`。

**阶段 1 权重文件（修正第 3 项）**

- `test_save_stage1_writes_the_file_and_its_hashes`、`test_save_counts_in_the_60_minute_rule`、`test_check_stage1_dir`、`test_for_sb7_carries_the_checkpoint`、`test_loaded_stage1_then_stage2_equals_replay_then_stage2`。

**计时停止与估算**

- `test_first_estimates_cover_every_kind`（含 save、hash_file、reload、read_materials）、`test_guard_rules_with_sb6_estimates`、`test_run_units_not_run_cut_and_stop`、`test_sim_scenarios_replayed`（四种）、`test_estimate_cases_and_suggestions`（含 SB7 有文件时三种情形都 DONE）、`test_estimate_model_file_items`。

**不打开 TEST**

- `test_sources_name_no_test`、`test_guard_refuses_a_test_file_and_lets_the_records_through`、`test_check_trace_adds_the_dolly_file_only`。

**N 的参照、冒烟输出与文档**

- `test_n_reference_from_sb4`、`test_n_reference_refuses_a_smoke_file`、`test_inputs_have_no_weights`。
- `test_smoke_output_when_present`（含 parts_done 中的 save、权重文件的字段与文件 sha256、`for_sb7` 中的权重文件与材料文件、冒烟不核对磁盘）、`test_sim_smoke_outputs_when_present`、`test_analysis_script_recomputes_the_smoke_outputs`、`test_summary_renders_from_the_json_also_as_an_a100_result`。
- `test_run_on_a100_commands`：以标签开头；git 身份；Dolly 的 revision 与 sha256；只读记录表中的 sha256 与仓库中的文件相同；命令块中没有占位符；没有 `--force`、`push -f`、`--tags`。

**SB7（`../../sb7/test_sb7.py`）**

- 判定：`test_verdict_pass`、`test_verdict_boundaries_are_satisfied`、`test_verdict_coarse_jump_counts_as_learned`、`test_verdict_never_fails`、`test_verdict_each_fail_class`（11 种不满足）、`test_verdict_invalid`（4 种缺失）、`test_a_failure_with_something_missing_is_fail`、`test_one_seed_over_twice_decides_fail_even_when_the_other_is_missing`。
- 门槛与参照：`test_thresholds_recomputed_from_sb4`、`test_n_reference_values_round_to_the_messages`。
- SB6 结果的读取：`test_read_sb6_refusals`（不存在、冒烟 / A100 不符、未按原样提交、设备不同、代码不同、材料计划不同）、`test_committed_as_is`。
- 材料：`test_materials_from_sb6s_file`、`test_materials_from_sb6s_file_different_stops_the_run`、`test_materials_regenerated_without_sb6s_file`、`test_materials_mismatch_gives_invalid`。
- 阶段 1 模型与单元：`test_replay_compare`、`test_unit_seed_paths`（文件不在时重放：正常、重放不一致、a₀ ≥ 0.80 训练 0 步、SB6 没训练完时 NOT_RUN）、`test_unit_seed_from_sb6s_model_file`、`test_smoke_design_paths`。
- 冒烟输出与文档：`test_smoke_output_when_present`（材料来源为 SB6 的文件；每个种子的阶段 1 来源为 checkpoint，路径与两个哈希等于 SB6 的，比较相同，没有加载基座）、`test_sim_smoke_outputs_when_present`、`test_analysis_script_recomputes_the_smoke_outputs`、`test_summary_renders_from_the_json_also_as_an_a100_result`、`test_run_on_a100_commands`、`test_plan`。

## 冒烟（`../smoke/`、`../smoke_timelimit/`、`../../sb7/smoke/`、`../../sb7/smoke_timelimit/`）

冒烟的配置：随机初始化的同构小模型（只读 `config.json`）；SB3 的合成事实数据；GSM8K、IFEval、Dolly 为真实来源（材料各 6 条，最多 12 个新 token，每批 4）；检查值用设计值，使每条路径都被走到（实测值另存为 `*_measured`）；N 在冒烟中现场评测，作为参照。每个冒烟用新的工作目录。SB7 的三个冒烟都读 SB6 正常时钟冒烟的结果 `../smoke/sb6_result.json`，经它的 `for_sb7` 读 `$S/w6_smoke` 中的材料文件与两个阶段 1 权重文件。三个 SB6 冒烟同时运行，然后三个 SB7 冒烟同时运行，各用 1 个 CPU 线程，各在 strace 下。

| 冒烟 | 设计 | 结果 |
|---|---|---|
| `../smoke/` | 正常时钟。`run_sb6.SMOKE_DESIGN`：种子 101：第 6 步粗检 0.30，第 12 步 0.50 ≥ 0.40，从第 13 步起逐步，第 15 步 0.80；种子 202：第 12 步粗检 0.85 | generation DONE（材料 sha256 `689459152df5…`）；种子 101 REACHED s* 15（第 13 步起逐步），存盘 `stage1/DIET-s1-101-step015.pt`；种子 202 COARSE_JUMP（第 12 步），存盘 `stage1/DIET-s1-202-step012.pt`（各 39,202,461 字节）；两个停止模型的测量都做完；`end_reason` complete: 3 units；`test_guard_refused` 为空；退出码 0；CPU 时间（GPU 时钟按 CPU 计）134 秒 |
| `../smoke_timelimit/hard/` | 模拟时钟（`sb6_estimate.SIM_COSTS['sb6']['hard']`，含存盘 18 秒、文件哈希 37 秒），两个种子都是（转逐步 12, s* 24） | generation DONE（时钟 1642 秒）；种子 101 DONE（s* 24，存盘，时钟 3080 秒）；种子 202 训练到 s* 24 并存盘之后 CUT：完整评测按 × 1.5 规则不开始（3516 + 171 > 3600 秒）；时钟停在 3516 秒；退出码 0；与估算脚本的回放相同 |
| `../smoke_timelimit/soft/` | 模拟时钟（材料生成每批 475 秒），同上的调度 | generation DONE（1942 秒）；种子 101 DONE（3380 秒）；种子 202 NOT_RUN：3380 ≥ 3300 秒，不开始新单元；退出码 0；与回放相同 |
| `../../sb7/smoke/` | 正常时钟，读 `../smoke/sb6_result.json`（停止步数 15 / 12）。`run_sb7.SMOKE_DESIGN`：种子 101：a₀ 0.10，第 6 步粗检 0.28 ≥ 0.20，此后每 3 步，第 15 步 0.80；种子 202：a₀ 0.25 ≥ 0.20，从第 3 步起每 3 步，第 6 步 0.80 | materials DONE：来源 SB6 的文件，sha256 与 SB6 的相同；两个种子的阶段 1 模型都来自 SB6 的权重文件（文件 sha256 与加载后的 state_sha256 都等于 SB6 的记录），两批打分与 SB6 终点逐项相同（40 个事实 0 个不同，Acq1 3/10、Acq2 1/5）；种子 101 阶段 2 REACHED s* 15（第 9 步起每 3 步）；种子 202 阶段 2 REACHED s* 6（第 3 步起）；测量都做完；判定 DIET_FAIL（随机小模型的数值：阶段 2 终点全量评测 Acq1 / Acq2 低于 0.75；种子 202 的阶段 1 COARSE_JUMP 按修正第 1 项满足）；退出码 0；CPU 时间 137 秒 |
| `../../sb7/smoke_timelimit/hard/` | 模拟时钟（`SIM_COSTS['sb7']['hard']`，读材料文件 1930 秒，文件哈希 37 秒，加载 20 秒），两个种子都加载 SB6 的文件 | materials DONE（1930 秒）；种子 101 DONE（3278 秒）；种子 202 加载并打分相同之后，阶段 2 第 14 步按 × 1.5 规则不开始（3578 + 22.5 > 3600 秒）：CUT；判定 DIET_FAIL；退出码 0；与回放相同 |
| `../../sb7/smoke_timelimit/soft/` | 模拟时钟（读材料文件 2000 秒），同上 | materials DONE（2000 秒）；种子 101 DONE（3348 秒）；种子 202 NOT_RUN：3348 ≥ 3300 秒；判定 DIET_FAIL；退出码 0；与回放相同 |

冒烟的数值不是结果。
