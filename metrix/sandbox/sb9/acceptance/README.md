SANDBOX：不是证据

# SB9 / SB10 / SB11 · CPU 上的验收输出（sb9/acceptance/、sb10/acceptance/、sb11/acceptance/）

本目录是 SB9 / SB10 / SB11 准备任务（`../OWNER_MESSAGE.md`）的验收：在最终文件上运行估算、全部 9 个冒烟（每个运行各有正常时钟、模拟时钟 hard、模拟时钟 soft 三个）、10 个 strace 检查、三个分析重算、NO_CONFIG 收尾命令、三个测试文件与 pyflakes。本文件只记共同部分与 SB9 的部分；SB10 与 SB11 的部分见 `../../sb10/acceptance/README.md` 与 `../../sb11/acceptance/README.md`。

运行环境：Claude Code 远程云容器（主机名 `vm`），只有 CPU（4 核，内存 15 GB），没有 GPU；Python 3.13.18；torch 2.11.0，transformers 5.22.2。venv 按 `metrix/e1-v1b/requirements.lock` 与 `metrix/sandbox/sb4/requirements_ifeval.lock` 安装，另外装了 pyflakes 3.4.0 与 pytest 9.2.0，只用于检查（见 `env_stdout.txt`，其中 `pip check` 的输出是 No broken requirements found）。输入目录 `$S/inputs` 由 `sb3_data.py fetch`、E2B 的 `fetch-config`（只有 `config.json`，没有权重文件）与 `sb4_data.py fetch` 生成。

没有下载或加载任何模型权重。冒烟用的是随机初始化的同构小模型（只读 `config.json`：28 层，词表 151936，hidden 缩小）。SB10 的冒烟存下的表文件属于这个小模型，每个 268,438,131 字节；这些文件留在临时目录 `$S/w10_*/tables/`，没有入库。没有生成、下载或读取任何 TEST 文件（见下面的 strace 检查）。GSM8K 只用了 train 划分。

命令原文见 `acceptance_commands.sh.txt`，从仓库根目录运行；`$S` 是本会话的临时目录，文件开头写明了本次之前的试跑。原始输出先写到 `$S/acc`，再复制到三个 acceptance 目录。每个文件的第一行是复制时加的标签，其余是命令的原始输出；估算、strace 检查与分析脚本自己也打印一行标签，所以这些文件开头有两行。strace 原始日志留在临时目录，没有入库。冒烟的标准输出由运行命令直接写入 `../smoke/smoke_stdout.txt` 与 `../smoke_timelimit/{hard,soft}/smoke_stdout.txt`；SB10、SB11 也写在各自目录下的同名位置。

运行时间：2026-12-11 06:29–06:46 UTC，一次运行，全部通过。每个阶段的三个冒烟同时运行，每个用 1 个 CPU 线程（`OMP_NUM_THREADS=1`），各自在 strace 下、各自用新的工作目录。

## 文件与结论（共同部分与 SB9）

| 文件 | 内容 | 结论 |
|---|---|---|
| `env_stdout.txt` | 主机、CPU、内存、Python、`pip check`、库版本、strace、提交号（ea9aeee）与工作区状态 | `exit=0` |
| `estimate_stdout.txt` | `sb9_estimate.py --run all`：三个运行的分项估算（每项标“实测”或“推算”及依据）、时间规则的回放、减量建议、显存、磁盘、六种模拟时钟设计 | `RESULT: DONE`；六种设计都是 `designed outcome met`；数字见下面“估算” |
| `check_trace_estimate_stdout.txt` | `sb9_check_trace.py`：估算脚本在 strace 下打开过的文件 | `RESULT: PASS`；`metrix/e2b/results/` 下只打开了 `runs/` 中 F-stage1、F-rep4 两组、种子 101 / 202 / 303 的 DEV 运行记录；TEST 守卫拒绝的路径：none |
| `check_trace_sb9_smoke_stdout.txt`、`check_trace_sb9_sim_hard_stdout.txt`、`check_trace_sb9_sim_soft_stdout.txt` | 三个 SB9 冒烟在 strace 下打开过的文件 | 三个都是 `RESULT: PASS`；`metrix/e2b/results/` 下只打开了 `n_dev_record.json`；`--work` 下没有表文件（SB9 不存表）；TEST 守卫拒绝的路径：none |
| `sb9_analysis_recompute_stdout.txt` | `sb9_analysis.py` 作为脚本运行，从三个 SB9 冒烟结果重算选择与分析，并与存下的比较，同时核对第一行 | 三个都是 `equal to the stored one`，`RESULT: PASS` |
| `sb9_test_stdout.txt` | `pytest -v test_sb9.py`（设置了 `SB9_INPUTS`，没有跳过） | **34 passed** |
| `pyflakes_stdout.txt` | `pyflakes metrix/sandbox/sb9/*.py metrix/sandbox/sb10/*.py metrix/sandbox/sb11/*.py` | 没有输出，`exit=0` |
| `acceptance_commands.sh.txt` | 本次运行的命令原文 | — |

## SB9 冒烟（随机小模型，数值不是结果）

- 冒烟中，检查值与规则读的 D1-diff 都是设计值（`run_sb9.py` 的 `SMOKE_DESIGN` 与 `SMOKE_D1`），用来走到规则的各个分支；实测值记在设计值旁边。
- `../smoke/`（正常时钟）：G1 在第 12 步到达，G2 在第 6 步，G4 在第 6 步；G3 到第 120 步也没有到达，结果为 NEVER。四个都做了全量 DEV 评测。合格的是 G1（第 12 步）与 G4（第 6 步）。G2 不合格，因为规则读的 D1-diff 为 +0.0800，大于 +0.0555。G3 不合格，因为它没有到达。按规则选中 **G4**，即到达步数最少的 G4（第 6 步）。GPU 时钟共 325 秒。
- `../smoke_timelimit/hard/`（模拟时钟，按 × 1.5 规则在 60 分钟处截断）：G1、G2、G3 都在第 24 步到达，并完成了评测。G4 也在第 24 步到达，但全量评测没有开始：3520 s + 171 s > 3600 s，结果记为 CUT。所以选中 **G1**：G4 与 G1 同在第 24 步，编号比 G1 大，不会改变选择。
- `../smoke_timelimit/soft/`（模拟时钟，55 分钟软限）：G1、G2、G3 完成后 GPU 时钟为 3339 s，不小于 3300 s，所以 G4 没有开始，记为 NOT_RUN。G4 未定，它可能更早到达（第 6 步到第 18 步），所以选择记为 **INCOMPLETE**。

## A5 性质（`sb9_test_stdout.txt`）

| 性质 | 测试 | 结论 |
|---|---|---|
| (a) 训练不改变 N 的 state_sha256 | `test_a5_a_n_unchanged_by_training` | PASSED |
| (b) 全零表的 logits 与 N 逐位相同 | `test_a5_b_zero_tables_give_n_bit_for_bit` | PASSED |
| (c) 训练后，不命中任何已训练行的输入，其 logits 与 N 逐位相同 | `test_a5_c_untrained_input_gives_n_bit_for_bit` | PASSED |
| (d) 带 KV 缓存的生成与整段前向的注入相同 | `test_a5_d_generation_with_the_cache_injects_as_the_whole_forward`；不带历史的缓存被拒绝：`test_a5_d_a_cache_without_its_history_is_refused` | PASSED |
| (e) 每条评测与生成路径都带注入 | `test_a5_e_every_path_carries_the_injection`（全量评测、训练中的检查、D2′、生成） | PASSED |

另外几项测试也都通过：

- 哈希：`test_hash_tensor_form_equals_the_integer_form`、`test_hash_pinned_values`（固定值，并有一个按公式手算的值）。
- 寻址：`test_addresses_skip_position_0_and_padding`。
- 层号检查：`test_layer_out_of_range`、`test_a_layer_called_outside_grow_forward_raises`。
- 稀疏 Adam：`test_rowadam_equals_sparseadam`、`test_rowadam_counts_changed_rows_only`。
- 表文件：`test_table_files`。
- 触发率：`test_trigger_rate_counts_positions_hitting_trained_rows`。
- 不打开 TEST：`test_sources_name_no_test`、`test_guard_refuses_test_files_also_with_the_rag_record_allowed`、`test_trace_check_allows_the_rag_record_only`。
- 选择规则的每个分支：`test_selection_fewest_steps_and_ties`、`test_selection_d1_limit_and_never`、`test_selection_no_config`、`test_selection_incomplete`。
- 时间规则：`test_sim_designs_meet_their_outcomes[sb9|sb10|sb11]`、`test_estimate_cases`。
- RUN_ON_A100 的命令：`test_run_on_a100_commands`。

## 估算（`estimate_stdout.txt`，按 EXPECTED / SLOW / LATEST 三种情形；各操作之和）

| 运行 | EXPECTED | SLOW | LATEST |
|---|---|---|---|
| SB9 | 17.5 分钟 | 28.8 分钟 | 31.6 分钟（四个配置都跑满 120 步）；全部完成 |
| SB10 | 29.4 分钟 | 46.0 分钟 | 69.3 分钟。规则回放：种子 202 CUT（时钟到 3556 s 时，文件 sha256 按 × 1.5 规则不开始），止于 59.3 分钟。建议（未改动）：阶段 1 上限 160 → 124 步 |
| SB11 | 24.4 分钟 | 38.8 分钟 | 54.1 分钟；全部完成 |

- 依据：GROW 每步的时间由 F 的实测步时推算。注入带来的减速是推算值：打分 × 1.02 / × 1.10，生成 × 1.05 / × 1.15。表的存盘、加载与哈希按 6.88 GB 的实测值 × 1.248 推算。阶段 2 的步时取 F-rep4 的实测步时 × 1.5（12 句）。其余项为实测值。
- 显存（推算，规则线 68.1 GB）：阶段 1 训练 40.6 GB，阶段 2 训练 44.6 GB，检查 37.0 GB，全量评测 57.6 GB，D2′ 50.6 GB，生成 31.1 GB，都在线下。
- 磁盘：SB10 写两个 8.59 GB 的表文件，共 17.18 GB。
