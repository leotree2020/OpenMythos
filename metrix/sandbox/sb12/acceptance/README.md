SANDBOX：不是证据

# SB12 / SB13 / SB14 · CPU 上的验收输出（sb12/acceptance/、sb13/acceptance/、sb14/acceptance/）

本目录是 SB12 / SB13 / SB14 准备任务（`../OWNER_MESSAGE.md`）及其修正（`../OWNER_MESSAGE_PATCH.md`：SB13 阶段 1 在 Acq1 ≥ 0.40 之后每 3 步检查一次）的验收，全部在修正后的最终文件上重跑，取代提交 d1e2298 中的同名输出：在最终文件上运行估算、真实 TRAIN 文件的字典（只用分词器）、全部 9 个冒烟（每个运行各有正常时钟、模拟时钟 hard、模拟时钟 soft 三个）、11 个 strace 检查、三个分析重算、NO_CONFIG 收尾命令、三个测试文件与 pyflakes。本文件记共同部分与 SB12 的部分；SB13 与 SB14 的部分见 `../../sb13/acceptance/README.md` 与 `../../sb14/acceptance/README.md`。

运行环境：Claude Code 远程云容器（主机名 `vm`），只有 CPU（4 核，内存 15 GB），没有 GPU；Python 3.13.18；torch 2.11.0，transformers 5.22.2。venv 按 `metrix/e1-v1b/requirements.lock` 与 `metrix/sandbox/sb4/requirements_ifeval.lock` 安装，另装 pyflakes 3.4.0 与 pytest 9.2.0，只用于检查（见 `env_stdout.txt`，`pip check`：No broken requirements found）。输入目录 `$S/inputs` 由 `sb3_data.py fetch`、E2B 的 `fetch-config`（只有 `config.json` 与分词器文件，没有权重文件）与 `sb4_data.py fetch` 生成。

没有下载或加载任何模型权重。冒烟用的是随机初始化的同构小模型（只读 `config.json`：28 层，词表 151936，hidden 缩小）与合成数据。没有生成、下载或读取任何 TEST 文件（见 strace 检查）。GSM8K 只用了 train 划分。SB13 冒烟存下的表文件属于这个小模型（每个 56,637 字节），留在临时目录 `$S/y13_*/tables/`，没有入库。

命令原文见 `acceptance_commands.sh.txt`，从仓库根目录运行；`$S` 是本会话的临时目录。原始输出先写到 `$S/acc`，再复制到三个 acceptance 目录；每个文件的第一行是复制时加的标签，其余是命令的原始输出（脚本自己也打印一行标签的，开头有两行）。strace 原始日志留在临时目录，没有入库。冒烟的标准输出由运行命令直接写入 `../smoke/smoke_stdout.txt` 与 `../smoke_timelimit/{hard,soft}/smoke_stdout.txt`（SB13、SB14 同名位置）。

运行时间：2026-12-12 16:54–17:34 UTC，全部通过。分三部分（命令原文都在 `acceptance_commands.sh.txt`）：第 1 部分（16:54–17:19）是估算、字典、9 个冒烟、11 个 strace 检查、分析重算与 NO_CONFIG 收尾；之后只改了 `run_sb13.py` 的一句停止说明（`outcome_text`：REACHED 的文字原沿用 SB6 的「finer checks from step 切换步 + 1」，改为「a check every 3 steps from step 切换步 + 3」；规则与数值不变）并在 `test_sb13.py` 加了一条对应的断言，所以第 3 部分把 SB13、SB14 的 6 个冒烟及其 strace 检查、三个分析重算、NO_CONFIG 收尾在新的工作目录里重跑（SB12 的代码未变，SB12 的输出是第 1 部分的；`env_part3_stdout.txt` 记这时的工作区状态）；最后第 2 部分（三个测试文件、pyflakes）在最终文件上运行。运行时改动尚未提交：冒烟输出中的 `code_commit` 是 d1e2298，工作区带着未提交的改动（`env_stdout.txt`、`env_part3_stdout.txt` 的 `git status --short`）。第 3 部分开始之后没有改动任何 `.py` 文件与手册。

## 文件与结论（共同部分与 SB12）

| 文件 | 内容 | 结论 |
|---|---|---|
| `env_stdout.txt`、`env_part3_stdout.txt` | 主机、CPU、内存、Python、`pip check`、库版本、strace、提交号与工作区状态；第 3 部分开始时的工作区状态 | `exit=0` |
| `estimate_stdout.txt` | `sb12_estimate.py --run all`：三个运行的分项估算（每项标「实测」或「推算」及依据）、时间规则的回放、跑不完的单元与单项改动建议、显存、磁盘、六种模拟时钟设计 | `RESULT: DONE`；六种设计都是 `designed outcome met` |
| `check_trace_estimate_stdout.txt` | 估算脚本在 strace 下打开过的文件 | `RESULT: PASS`；TEST 守卫拒绝的路径：none |
| `dictionary_stdout.txt` | `sb12_dictionary.py`：真实 TRAIN 文件（批 1、批 2 各 120 句，anchor 512 篇）上两个阶段的字典与触发率，只用分词器 | `RESULT: DONE`；数字见下 |
| `check_trace_dictionary_stdout.txt` | 上一项在 strace 下打开过的文件 | `RESULT: PASS`；TEST 守卫拒绝的路径：none |
| `check_trace_sb12_smoke_stdout.txt`、`check_trace_sb12_sim_hard_stdout.txt`、`check_trace_sb12_sim_soft_stdout.txt` | 三个 SB12 冒烟在 strace 下打开过的文件 | 三个都是 `RESULT: PASS`；TEST 守卫拒绝的路径：none |
| `sb12_analysis_recompute_stdout.txt` | `sb12_analysis.py` 从三个冒烟结果重算选择与分析，并与存下的比较，核对第一行 | 三个都是 `RESULT: PASS` |
| `sb12_test_stdout.txt` | `pytest -v test_sb12.py`（设置了 `SB12_INPUTS`，没有跳过） | **36 passed** |
| `pyflakes_stdout.txt` | `pyflakes` 于 sb12、sb13、sb14 的全部 `.py` | 没有输出，`exit=0` |
| `acceptance_commands.sh.txt` | 本次运行的命令原文 | — |

## 真实数据上的字典（`dictionary_stdout.txt`；不依赖模型）

| 阶段 | 候选 n-gram（二元 / 三元） | 被 (a) 排除 | 被 (b) 排除 | 两类都中 | 字典键数（二元 / 三元） | 每条事实留下的键数 最小 / 中位 / 最大 | 0 个键的事实 |
|---|---|---|---|---|---|---|---|
| 阶段 1（批 1，120 句） | 2058（876 / 1182） | 118 | 190 | 58 | **1808**（722 / 1086） | 10 / 16 / 20 | 0 |
| 阶段 2（批 1 + 批 2，240 句） | 3792（1592 / 2200） | 149 | 190 | 58 | **3511**（1409 / 2102），新增 1703 | 10 / 16 / 22 | 0 |

- (a) anchor：512 篇，66,043 个 token，105,240 个不同的 n-gram；重新分词与文件中存的 ids 相同 512 / 512。(b) 出现于 ≥ 4 条事实的 n-gram：190 个（在全部 240 句上计，两个阶段相同）。
- 字典 sha256：阶段 1 `4b84fc7c85a3ac43376a013091818407d55a0d3481f1538f248b1d5c82c1a547`；阶段 2 `2e7aa110f5c8296b01ad91645a1b0f63741cdc6f3036d1e417089956e3fc3572`；阶段 1 是阶段 2 的前缀。
- 触发率（命中字典键的位置 / 全部位置）：阶段 1 字典：D1 DEV 文本 45 / 99,557 = 0.0452%，GSM8K 200 题提示 5 / 19,165 = 0.0261%，IFEval 150 条提示 0 / 8,601；阶段 2 字典：71 / 99,557 = 0.0713%，7 / 19,165 = 0.0365%，1 / 8,601 = 0.0116%。
- 表的大小（float32）：阶段 1 每层 14,811,136 字节（28 层 414,711,808）；阶段 2 每层 28,762,112 字节（28 层 805,339,136）。
- 没有事实在排除之后一个键都不剩，所以 G 部分的停止条件没有出现。

## SB12 冒烟（随机小模型，数值不是结果）

- 冒烟中，扫描值与规则读的 D1-diff 是设计值（`run_sb12.py` 的 `SMOKE_DESIGN` 与 `SMOKE_D1`），用来走到规则的各个分支；实测值记在旁边。合成数据只有 20 条事实一批、模板重复多，(b) 的阈值 4 会把一些事实的键全部排除，所以冒烟（只在冒烟）把阈值设为 6（`SMOKE_COMMON_FACTS`，写进结果的 `smoke_note`）；A100 路径固定为 4，遇到 0 个键的事实即拒绝（`test_run_refuses_when_a_fact_keeps_no_key`）。
- `../smoke/`：H1 第 24 步到达；H2 第 12 步到达但规则读的 D1-diff +0.0800 > +0.0555，不合格；H3 240 步未到达（NEVER）；H4、H5 第 12 步；H6 第 36 步；H7 第 24 步。选中 **H4**（最少步数 12，与 H5 并列取编号小的）。GPU 时钟 720 秒。
- `../smoke_timelimit/hard/`（模拟时钟）：H1–H6 做完；H7 的全量评测没有开始（3553 s + 171 s > 3600 s），记为 CUT。有结果的配置中有合格者，选中 **H1**，`not_run` 记 H7。
- `../smoke_timelimit/soft/`：H1–H6 做完后时钟 3324 s ≥ 3300 s，H7 记为 NOT_RUN；选中 **H1**，`not_run` 记 H7。

## A4 性质（`sb12_test_stdout.txt`）

| 性质 | 测试 | 结论 |
|---|---|---|
| (a) 训练不改变 N 的 state_sha256 | `test_a4_a_n_unchanged_by_training` | PASSED |
| (b) 全零表的 logits 与 N 逐位相同 | `test_a4_b_zero_tables_give_n_bit_for_bit` | PASSED |
| (c) 训练后，不含任何字典键的输入，其 logits 与 N 逐位相同 | `test_a4_c_input_without_a_key_gives_n_bit_for_bit`、`test_a4_c_no_key_leaves_the_layer_input_untouched` | PASSED |
| (d) 带 KV 缓存的生成与整段前向的注入相同 | `test_a4_d_generation_with_the_cache_injects_as_the_whole_forward`；不带历史的缓存被拒绝：`test_a4_d_a_cache_without_its_history_is_refused` | PASSED |
| (e) 每条评测与生成路径都带注入 | `test_a4_e_every_path_carries_the_injection`（全量评测、训练中的检查、D2'、生成；用这些路径自己的输入建的字典，因为训练字典在冒烟的评测文本中没有键） | PASSED |
| (f) 阶段 2 扩充字典后批 1 的行号与行不变 | `test_a4_f_the_stage2_extension_keeps_batch1_rows` | PASSED |

其他：字典的手算例子（`test_dictionary_exclusion_a_by_hand`、`test_dictionary_exclusion_b_by_hand`、`test_dictionary_rows_and_stage2_extension`、`test_lookup_equals_the_python_reference`）；不打开 TEST（`test_sources_name_no_test`、`test_guard_refuses_test_files_also_with_the_rag_record_allowed`）；选择规则的每个分支（`test_selection_fewest_steps_and_ties`、`test_selection_d1_limit_and_never`、`test_selection_no_config`、`test_selection_with_configurations_without_a_result`、`test_smoke_designs_select_h4`）；时间规则（`test_sim_designs_meet_their_outcomes[sb12|sb13|sb14]`、`test_estimate_cases`（三个运行、三种情形每个单元都做完；SB13 的细检次数 20 / 40 / 64）、`test_first_estimates_cover_every_kind`）；A3 记录（`test_a3_table_and_residual_norms`）；手册命令（`test_run_on_a100_commands`）。全部 PASSED。

## 估算（`estimate_stdout.txt`；各操作之和，分钟；「全部层」）

| 运行 | EXPECTED | SLOW | LATEST |
|---|---|---|---|
| SB12 | 27.6，全部做完 | 47.2，全部做完 | 56.9，全部做完 |
| SB13（修正后：0.40 之后每 3 步检查） | 27.8，全部做完 | 43.3，全部做完 | 52.3，全部做完（余量 7.7 分钟） |
| SB14 | 29.2，全部做完 | 47.0，全部做完 | 56.5，全部做完 |

实测的部分是 SB9（及 SB4 / SB6 / SB7、E2B）在 A100 上的操作耗时；28 层的增量、到达步数与转细检步数是推算或假设（文件中逐项标明）。三个运行在三种情形下每个单元都能做完，估算输出中没有「would not finish」一行。SB13 修正之前（逐步检查）是 39.2 / 69.9 / 94.9 分钟，SLOW 与 LATEST 下种子 202 被截断（提交 d1e2298 的同名文件）；修正后细检次数为每个种子 20 / 40 / 64 次（原 60 / 120 / 192 次）。显存（推算）最高项 D2' 42.8 GB，低于规则线 68.1 GB。
