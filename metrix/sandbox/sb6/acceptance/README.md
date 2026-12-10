SANDBOX：不是证据

# SB6 / SB7 · CPU 上的验收输出（sb6/acceptance/ 与 sb7/acceptance/）

运行环境：Claude Code 远程云容器（主机名 `vm`），仅 CPU（4 核，内存 15 GB），无 GPU；Python 3.13.18。venv 按 `metrix/e1-v1b/requirements.lock` 与 `metrix/sandbox/sb4/requirements_ifeval.lock` 安装，另装 pyflakes 3.4.0 与 pytest，只用于检查（`env_stdout.txt`：`pip check` 为 No broken requirements found）。输入目录 `$S/inputs` 由 `sb3_data.py fetch`、E2B 的 `fetch-config`（只有 `config.json`，没有权重文件）、`sb4_data.py fetch` 与 `sb6_data.py fetch` 生成；E2B 的非 TEST 数据 `$S/data` 由 E2B 的规则在 CPU 上生成（只用于 `test_sb6` 中读数据的测试）。

没有下载或加载任何模型权重：冒烟用随机初始化的同构小模型（只读 `config.json`；`test_inputs_have_no_weights`）。没有生成、下载或读取任何 TEST 文件（见下面的 strace 检查）。GSM8K 只用 train 划分。

命令原文见 `acceptance_commands.sh.txt`（从仓库根目录运行，`$S` 是本会话的临时目录）。原始输出先写到 `$S/acc67`，再复制进 `sb6/acceptance/`（SB6 与共同部分）与 `sb7/acceptance/`（SB7 部分），每个文件的第一行是复制时加的标签，其余是命令的原始输出；`sb6_estimate.py`、`sb6_data.py`、`sb6_check_trace.py`、两个分析脚本自己也打印一行标签，所以这些文件开头有两行。strace 原始日志留在临时目录，未入库。冒烟的标准输出由运行命令直接写入 `../smoke/smoke_stdout.txt`、`../smoke_timelimit/{hard,soft}/smoke_stdout.txt` 与 `../../sb7/` 下的同名位置。

## 文件与结论

第二次运行（07:37–07:50 UTC）的输出；第一次运行只保留失败的 SB7 测试输出（见 `acceptance_commands.sh.txt` 开头的说明与 `../../sb7/acceptance/sb7_test_run1_stdout.txt`）。

| 文件 | 内容 | 结论 |
|---|---|---|
| `env_stdout.txt` | 主机、CPU、内存、Python、`pip check`、库版本、strace、提交号与工作区状态 | `exit=0` |
| `estimate_stdout.txt` | `sb6_estimate.py`：两个运行的分项估算（实测 / 推算）、时间规则的回放、减量建议、显存、四种模拟时钟设计 | 见 RUN_ON_A100.md 第 0 节；四种模拟时钟设计都 `designed outcome met`；`RESULT: DONE`；与第一次运行的输出逐行相同 |
| `fetch_stdout.txt` | `sb6_data.py fetch`（Dolly 已在输入目录中：向 Hub 要固定 revision 的文件并核对）：Dolly 的 sha256 与大小、SB4 的 8 个输入、两种复习题的选取 | `RESULT: PASS`，`exit=0` |
| `check_trace_fetch_stdout.txt` | `sb6_check_trace.py --fetch`：下载命令打开过的文件 | `RESULT: PASS`；`metrix/e2b/results/` 下没有打开任何文件；TEST 守卫拒绝的路径：none |
| `check_trace_sb6_smoke_stdout.txt`、`check_trace_sb6_sim_hard_stdout.txt`、`check_trace_sb6_sim_soft_stdout.txt` | `sb6_check_trace.py`：三个 SB6 冒烟在 strace 下打开过的文件 | 三个都 `RESULT: PASS`；`metrix/e2b/results/` 下只打开 `n_dev_record.json`；TEST 守卫拒绝的路径：none |
| `../../sb7/acceptance/check_trace_sb7_*_stdout.txt` | 同上，三个 SB7 冒烟 | 三个都 `RESULT: PASS`；`metrix/e2b/results/` 下只打开 `n_dev_record.json`、`runs/F-rep4-101.json`、`runs/F-rep4-202.json`（SB7 手册第 0 节的只读记录）；TEST 守卫拒绝的路径：none |
| `sb6_analysis_recompute_stdout.txt` | `sb6_analysis.py` 作为脚本，从三个 SB6 冒烟结果重算分析，与存下的比较 | 三个都 `equal to the stored one`，`RESULT: PASS` |
| `../../sb7/acceptance/sb7_analysis_recompute_stdout.txt` | `sb7_analysis.py` 作为脚本，从三个 SB7 冒烟结果重算分析与判定，核对第一行 | 三个都 `verdict recomputed: DIET_FAIL (stored: DIET_FAIL)`、`equal to the stored one`，`RESULT: PASS`（冒烟的判定词来自随机小模型的数值，不是结果） |
| `sb6_test_stdout.txt` | `pytest -v test_sb6.py`（设置了 `SB6_INPUTS` 与 `SB6_DATA`，没有跳过） | **40 passed** |
| `../../sb7/acceptance/sb7_test_stdout.txt` | `pytest -v test_sb7.py` | **36 passed** |
| `../../sb7/acceptance/sb7_test_run1_stdout.txt` | 第一次运行的 `test_sb7.py` | 1 failed（`test_run_on_a100_commands`：SB7 手册没有写 git 身份），35 passed；修正见 `acceptance_commands.sh.txt` 开头 |
| `pyflakes_stdout.txt` | `pyflakes metrix/sandbox/sb6/*.py metrix/sandbox/sb7/*.py` | 无输出，`exit=0` |

## 测试覆盖（OWNER_MESSAGE.md B 部分与 E 部分）

**B 部分要求的两项 CPU 测试**

- (a) 复习材料为空时，DIET 的一个阶段等于 E2B 的 `train_stage`：`test_empty_review_equals_e2b_train_stage`（阶段 1 与阶段 2 各 8 步：每步的 state_sha256，以及每步的行、学习率、事实 token 数、交叉熵、损失、梯度范数都相同）、`test_empty_review_equals_e2b_with_checks_and_stop`（带 E2B 的检查与停止：state_sha256、结局、s*、转逐步步数、停止步数、每次检查的步数与种类都相同）。
- (b) 自答损失只来自回答位置：`test_answer_ce_reads_answer_positions_only`（等于手算的回答 token 均值 NLL；梯度只落在预测回答 token 的位置上，提示位置与最后一个位置的梯度为 0；改动全部提示 token 不改变损失；回答起点为 0 或序列长度时拒绝）。
- 另有 `test_diet_gradient_equals_its_loss_in_one_graph`（阶段 1 与阶段 2）：两段反传（第一段：事实 + 2 段文本；第二段：每个自答项单独反传）累积的梯度，等于把“事实损失 + 1.0 × 6 项均值”放在一张图里反传的梯度。

**材料与输入**

- `test_gsm8k_review_rows_train_only_and_disjoint`：数学复习题是 SB4 同一打乱顺序中第 200–499 位的 train 行，与 SB4 评测的 200 题不相交。
- `test_dolly_selection`、`test_dolly_exclusion_by_hand`：Dolly 的选取规则（context 为空、不等于 SB4 的 150 条 IFEval 提示、种子 101 打乱后取前 300）；排除规则用手造的行核对。
- `test_materials_record_roundtrip`、`test_review_step_cycles_through_the_order`、`test_estimate_prompt_tokens_from_the_inputs`。

**计划与流**

- `test_plan`、`test_plan_refusals`：E2B 冻结的检查规则等于消息的；F-stage1 与 F-rep4.stage2 的流与 S_max；每步 6 项、权重 1.0；改动任一项即拒绝。`test_dataclass_spec_is_frozen_e2b`。
- `test_stage2_takes_f_rep4s_old_sentences`：DIET 阶段 2 每步取的 4 句批 1 旧句与 E2B F-rep4 的逐步相同。
- `test_stage2_rule_checks_every_third_step`、`test_replay_without_checks_equals_the_checked_run`（SB7 的重放：不检查地训练到同一步，参数与带检查的运行相同）、`test_never_end_point_scores_both_batches`、`test_smoke_design_paths`。

**计时停止与估算**

- `test_first_estimates_cover_every_kind`、`test_guard_rules_with_sb6_estimates`、`test_run_units_not_run_cut_and_stop`（55 分钟规则 NOT_RUN、60 分钟规则 CUT、StopRun）、`test_sim_scenarios_replayed`、`test_estimate_cases_and_suggestions`。

**不打开 TEST**

- `test_sources_name_no_test`（sb6 与 sb7 的源文件静态扫描）、`test_guard_refuses_a_test_file_and_lets_the_records_through`、`test_check_trace_adds_the_dolly_file_only`（`sb6_check_trace.py` 只把固定的 Dolly 文件加进 SB4 的输入白名单；TEST 划分文件仍判 FAIL）。

**N 的参照、冒烟输出与文档**

- `test_n_reference_from_sb4`、`test_n_reference_refuses_a_smoke_file`、`test_inputs_have_no_weights`。
- `test_smoke_output_when_present`、`test_sim_smoke_outputs_when_present`、`test_analysis_script_recomputes_the_smoke_outputs`、`test_summary_renders_from_the_json_also_as_an_a100_result`。
- `test_run_on_a100_commands`：RUN_ON_A100.md 以标签开头；git 身份；Dolly 的 revision 与 sha256；只读记录表中的 sha256 与仓库中的文件相同；命令块中没有占位符；没有 `--force`、`push -f`、`--tags`。

**SB7（`../../sb7/test_sb7.py`）**

- 判定：`test_verdict_pass`、`test_verdict_boundaries_are_satisfied`（恰好等于门槛时满足）、`test_verdict_each_fail_class`（12 种不满足）、`test_verdict_invalid`（4 种缺失）、`test_a_failure_with_something_missing_is_fail`、`test_one_seed_over_twice_decides_fail_even_when_the_other_is_missing`。
- 门槛与参照：`test_thresholds_recomputed_from_sb4`、`test_n_reference_values_round_to_the_messages`。
- SB6 结果的读取：`test_read_sb6_refusals`（不存在、冒烟 / A100 不符、未按原样提交、设备不同、代码不同、材料计划不同）、`test_committed_as_is`。
- 重放与单元：`test_replay_compare`、`test_unit_seed_paths`（正常、重放不一致、a₀ ≥ 0.80 训练 0 步、SB6 没训练完时 NOT_RUN）、`test_regeneration_mismatch_stops_the_run`、`test_regeneration_mismatch_gives_invalid`、`test_smoke_design_paths`。
- 冒烟输出与文档：`test_smoke_output_when_present`、`test_sim_smoke_outputs_when_present`、`test_analysis_script_recomputes_the_smoke_outputs`、`test_summary_renders_from_the_json_also_as_an_a100_result`、`test_run_on_a100_commands`、`test_plan`。

## 冒烟（`../smoke/`、`../smoke_timelimit/`、`../../sb7/smoke/`、`../../sb7/smoke_timelimit/`）

冒烟的配置：随机初始化的同构小模型（只读 `config.json`）；SB3 的合成事实数据；GSM8K、IFEval、Dolly 为真实来源（材料各 6 条，最多 12 个新 token，每批 4）；检查值用设计值，使每条路径都被走到（实测值另存为 `*_measured`）；N 在冒烟中现场评测，作为参照。SB7 的三个冒烟都读 SB6 正常时钟冒烟的结果 `../smoke/sb6_result.json`。三个 SB6 冒烟同时运行，然后三个 SB7 冒烟同时运行，各用 1 个 CPU 线程，各在 strace 下。

| 冒烟 | 设计 | 结果 |
|---|---|---|
| `../smoke/` | 正常时钟。`run_sb6.SMOKE_DESIGN`：a₀ 0.20；种子 101：第 6 步粗检 0.30，第 12 步 0.50 ≥ 0.40，从第 13 步起逐步，第 15 步 0.80；种子 202：第 12 步粗检 0.85 | generation DONE（材料 sha256 `689459152df5…`；冒烟每池 6 条、最多 12 个新 token，6 条全部被截断）；种子 101 REACHED s* 15（第 13 步起逐步）；种子 202 COARSE_JUMP（第 12 步）；两个停止模型的测量（完整 DEV 评测、D2'、GSM8K、IFEval）都做完；`end_reason` complete: 3 units；`test_guard_refused` 为空；退出码 0；CPU 时间（GPU 时钟按 CPU 计）174 秒 |
| `../smoke_timelimit/hard/` | 模拟时钟（`sb6_estimate.SIM_COSTS['sb6']['hard']`），两个种子都是（转逐步 12, s* 24） | generation DONE（时钟 1642 秒）；种子 101 DONE（s* 24，时钟 3025 秒）；种子 202 训练到 s* 24 并做完完整评测之后 CUT：D2' 按 × 1.5 规则不开始（3520 + 102 > 3600 秒）；时钟停在 3520 秒；退出码 0；与估算脚本的回放相同 |
| `../smoke_timelimit/soft/` | 模拟时钟（材料生成每批 475 秒），同上的调度 | generation DONE（1942 秒）；种子 101 DONE（3325 秒）；种子 202 NOT_RUN：3325 ≥ 3300 秒，不开始新单元；退出码 0；与回放相同 |
| `../../sb7/smoke/` | 正常时钟，读 `../smoke/sb6_result.json`（停止步数 15 / 12）。`run_sb7.SMOKE_DESIGN`：种子 101：a₀ 0.10，第 6 步粗检 0.28 ≥ 0.20，此后每 3 步，第 9、12 步 0.50、0.60，第 15 步 0.80；种子 202：a₀ 0.25 ≥ 0.20，从第 3 步起每 3 步，第 6 步 0.80 | regeneration DONE，材料 sha256 与 SB6 的相同；两个种子的重放与 SB6 终点逐项相同（40 个事实 0 个不同，Acq1 3/10、Acq2 1/5）；种子 101 阶段 2 REACHED s* 15（第 9 步起每 3 步）；种子 202 阶段 2 REACHED s* 6（第 3 步起）；测量都做完；判定 DIET_FAIL（随机小模型的数值：阶段 2 终点全量评测 Acq1 / Acq2 低于 0.75，种子 202 阶段 1 为 COARSE_JUMP）；退出码 0；CPU 时间 209 秒 |
| `../../sb7/smoke_timelimit/hard/` | 模拟时钟（`SIM_COSTS['sb7']['hard']`），调度（重放步数, 转逐步, s*）=（15, 6, 15）、（12, 6, 15） | regeneration DONE（1642 秒）；种子 101 DONE（3163 秒）；种子 202 重放相同之后，阶段 2 第 14 步按 × 1.5 规则不开始（3591 + 22.5 > 3600 秒）：CUT；判定 DIET_FAIL；退出码 0；与回放相同 |
| `../../sb7/smoke_timelimit/soft/` | 模拟时钟（材料生成每批 470 秒），同上的调度 | regeneration DONE（1922 秒）；种子 101 DONE（3443 秒）；种子 202 NOT_RUN：3443 ≥ 3300 秒；判定 DIET_FAIL；退出码 0；与回放相同 |

冒烟的数值不是结果。
