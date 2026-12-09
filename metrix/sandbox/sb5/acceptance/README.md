SANDBOX：不是证据

# SB5 · CPU 上的验收输出（acceptance/）

运行环境：Claude Code 远程云容器（主机名 `vm`），仅 CPU（4 核，内存 15 GB），无 GPU；Python 3.13.18。venv 与输入目录都沿用 SB4 的验收（见 `../../sb4/acceptance/`）：venv 按 `metrix/e1-v1b/requirements.lock` 加 `metrix/sandbox/sb4/requirements_ifeval.lock` 安装，另装 pyflakes 3.4.0，只用于静态检查。`env_stdout.txt` 中 `pip check` 的结果为 No broken requirements found。

SB5 没有下载任何东西，也没有下载或加载任何模型权重：输入中只有 `config.json`，供随机初始化的冒烟小模型使用（见 `test_inputs_have_no_weights`）。没有生成、下载或读取任何 TEST 文件。

命令原文见 `acceptance_commands.sh.txt`，从仓库根目录运行，`$S` 是本会话的临时目录。文件开头的注释写明了此前三次运行及停止的原因：

- 第一次：手动停止。发现 `summary_md` 读取 JSON 中的值会失败；修正并加了测试。
- 第二次：容器重启，中断了运行。
- 第三次：跑完，但 `sb5_analysis.py` 作为脚本运行时找不到 `sb4_data`；修正并加了测试。

本目录的输出都来自第四次运行。前几次运行只保留第三次失败的重算输出（`analysis_recompute_run3_stdout.txt`）。

每个文件的第一行是复制进仓库时加的标签，其余是命令的原始输出。`sb4_check_trace.py` 与 `sb5_estimate.py` 自己也打印一行标签，所以这几个文件开头有两行。strace 原始日志留在临时目录，未入库。冒烟的标准输出由运行命令直接写入 `../smoke/smoke_stdout.txt` 与 `../smoke_timelimit/{hard,soft}/smoke_stdout.txt`。

`../../sb4/acceptance/a4_stop_probe_stdout.txt` 是 SB4 准备中 A4 停点的探查输出；A4 停点是指 IFEval 官方检查代码需要 NLTK 的 punkt_tab。这份输出在同一天、同一容器上重跑后入库，第一次运行只打印到了终端。内容如下：

- 没有 NLTK 数据时，`number_sentences` 与 `capital_word_frequency` 抛出 `LookupError`（`punkt_tab` not found）。
- 装上固定版本的 punkt_tab 之后，5 例全部为 `[True]`。
- 两种情形都没有网络连接调用。

## 文件与结论

| 文件 | 内容 | 结论 |
|---|---|---|
| `env_stdout.txt` | 主机、CPU、内存、Python、`pip check`、提交号与工作区状态 | `exit=0` |
| `estimate_stdout.txt` | `sb5_estimate.py`：GPU 时间估算与时间规则的回放 | 见下节；两种模拟时钟情形都 `met`，`RESULT: DONE` |
| `check_trace_smoke_stdout.txt`、`check_trace_sim_hard_stdout.txt`、`check_trace_sim_soft_stdout.txt` | `sb4_check_trace.py`：三种冒烟在 strace 下打开过的文件 | 三个都 `RESULT: PASS`。`metrix/e2b/results/` 下只打开 N 的记录与 10 个 run 记录（`n_dev_record.json`；`runs/` 下 F-stage1、A-stage1、F-seq、F-rep4、A-seq 的种子 101 与 202），它们都是 RUN_ON_A100.md 第 0 节列出的只读记录。TEST 守卫拒绝的路径：none |
| `analysis_recompute_stdout.txt` | `sb5_analysis.py` 作为脚本，从三个冒烟结果文件重算分析，与存下的比较 | 三个都 `equal to the stored one`，`RESULT: PASS` |
| `analysis_recompute_run3_stdout.txt` | 第三次运行的同一步骤 | 三个都 `ModuleNotFoundError: No module named 'sb4_data'`，`exit=1`（原因与修正见上文） |
| `test_stdout.txt` | `pytest -v test_sb5.py`（设置了 `SB5_INPUTS`，没有跳过）；另有 SB4 测试中的两项：源文件静态扫描、守卫放行 SB4 / SB5 的文件 | **33 passed**；SB4 的两项 **2 passed** |
| `pyflakes_stdout.txt` | `pyflakes metrix/sandbox/sb5/*.py` | 无输出，`exit=0` |

## 测试覆盖（OWNER_MESSAGE.md C 部分第 2 项，SB5 部分）

**不打开 TEST**

- `test_sources_name_no_test`：用 SB4 的模式做静态扫描，SB5 源文件中不出现 TEST 文件名。SB4 的 `test_sources_name_no_test` 也扫描 SB5 的文件。
- `test_guard_refuses_a_test_file_and_lets_the_sb5_inputs_through`。
- 另有三种冒烟各自的 strace 检查（见上表）。

**计划**

- `test_plan_against_the_contract_and_the_records` 核对计划与 E2B 合同、记录一致：
  - E2B 冻结的检查规则；
  - 各阶段的数据流与 S_max；
  - R-T 的配方等于 SB3 的；
  - 运行 1 的 90 步与种子 101 等于 SB3 R-T-s1 的 s* 与种子；
  - 运行顺序等于估算中的顺序。
- `test_plan_refusals`：改动其中任一项，运行都被拒绝。

**检查与停止的路径**

- `test_smoke_design_paths`：用设计的检查值重放 E2B 的 `CheckSchedule`，每条路径都走到：
  - 不检查；
  - 粗检之后转为逐步检查，然后 REACHED；
  - a₀ ≥ 阈值时从第 1 步起逐步检查；
  - COARSE_JUMP。
- `test_sim_design_gives_the_rows`：模拟时钟冒烟的设计值给出规定的转逐步步数与 s*。
- `test_stage2_from_a0_at_or_above_080_trains_zero_steps`：a₀ ≥ 4/5 时阶段 2 训练 0 步，并沿用起点的评测与 D2'。

**计时停止**

- `test_first_estimates_cover_every_kind`、`test_guard_rules_with_sb5_estimates`。
- `test_run_all_cut_not_run_and_dependencies`：
  - 到 55 分钟时，后面的运行记为 NOT_RUN；
  - 超过 60 分钟时，当前运行记为 CUT；
  - 阶段 1 没有停下时，它的阶段 2 记为 NOT_RUN。
- `test_sim_scenarios_replayed`。
- `test_sim_smoke_outputs_when_present`：模拟时钟冒烟的状态与时钟，与估算脚本的回放逐项相同。
- `test_a_run_cut_at_its_d2prime_keeps_its_evaluation`：一个运行在 D2' 处被时间规则截停后：
  - 记为 CUT，不留快照；
  - 已完成的完整评测、步数与检查记录都保留。

**D2'**

- `test_from_sb4` 覆盖读 SB4 结果文件的四种情形：
  - 文件不存在；
  - A100 运行读到冒烟文件，拒绝；
  - SB4 没有选定方法；
  - SB4 选定了方法。
- 同一测试还核对 N 的 D2' 准确率。

**保持率与分析**

- `test_retention_by_hand`：按 E2B `metrics.rho` 手算保持率。
- `test_baseline_rows_from_the_e2b_records`：E2B 基准的 R、ρ、步数与记录一致；E2B 的每个记录中，终点检查的 Acq1 / Acq2 都等于完整评测的值。
- `test_n_formal_and_sb3_reference`、`test_reproducibility_compares_run1_with_sb3_and_sb4`。
- `test_analysis_recomputed_from_the_smoke_output`：在同一进程内重算分析。
- `test_analysis_script_runs_as_run_on_a100_calls_it`（新增）：照 RUN_ON_A100.md 第 4 节的方式，在新的解释器中、从仓库根目录、不带 PYTHONPATH 运行。
- `test_summary_renders_from_the_json_also_as_an_a100_result`：摘要从 JSON 重新生成，等于写出的；结果改标为 A100 时同样成立。

**冒烟输出**

`test_smoke_output_when_present` 核对：

- 每个运行都走它设计的路径，状态为 DONE；
- 每个阶段 2 的 a₀ 等于它起点的终点值；
- D2' 只出现在带检查的运行上；
- 快照恢复后的 state_sha256 与留存时相同；
- TEST 守卫拒绝的路径为空。

**其他**

- `test_inputs_have_no_weights`。
- `test_run_on_a100_lists_the_records_read_with_their_hashes`：
  - RUN_ON_A100.md 列出的 12 个只读记录及其 sha256，与仓库中的文件相同；
  - SB4 手册中的 git 身份为 `leotree2020`；
  - 命令块中没有占位符。

## 估算（`estimate_stdout.txt`）

训练步、各类检查、完整 DEV 评测、加载、state_sha256、快照与恢复都是实测，取自 SB3 / E2B 在 A100 上的记录。以下几项是推算：

- **调度**：每个运行何时转为逐步检查、s* 是多少。没有跑过 R-T 的阶段 2、种子 202 或复习。
- **D2' 打分**：按 FP32 FLOPs 推算；最晚情形以实测评测按 token 比例取上界。

| 情形 | 调度（推算） | 各操作之和 | 时间规则回放 |
|---|---|---|---|
| 预期 | 阶段 1 种子 202 = SB3 R-T-s1（36, 90）；阶段 2 = E2B F-seq-101（30, 49）、F-seq-202（30, 43）；复习 = E2B F-rep4-101（36, 66） | 36.4 分钟（无 D2' 时 32.0） | 全部 DONE |
| 慢 | 转逐步与 s* 各 × 1.5 | 48.0 分钟（无 D2' 时 42.7） | 全部 DONE |
| 最晚 | s* = S_max（160 / 120 / 200） | 87.3 分钟（无 D2' 时 79.3） | 运行 4 CUT：3441 秒时 D2' 不开始，因为 3441 + 179 > 3600 秒，已完成的评测保留；运行 5 NOT_RUN；时钟停在 57.3 分钟。无 D2' 时运行 5 CUT（59.9 分钟）。SB5 没有可降的题量 |

各运行的预期时间：1.3、7.3、12.3、6.5、9.0 分钟。

内存与显存（推算）：

- 没有新的 GPU 路径。
- CPU 内存中最多同时有 2 份快照，各约 6.9 GB。

## 冒烟（`../smoke/`、`../smoke_timelimit/`）

冒烟的配置：

- 模型：随机初始化的同构小模型，只用 `config.json`。
- 数据：SB3 的合成数据，每批 20 条 learned fact。N 在冒烟中现场评测，作为损伤的参照。
- 检查值：用设计值，使每条路径都被走到。实测值另存为 `*_measured`。
- D2'：读 SB4 的冒烟输出 `../../sb4/smoke/sb4_result.json`，即 chat-first。

三个冒烟同时运行，各用 1 个 CPU 线程，各在 strace 下。

| 冒烟 | 设计 | 结果 |
|---|---|---|
| `smoke/` | 正常时钟。设计值见 `run_sb5.SMOKE_DESIGN`。<br>运行 1：第 90 步时 Acq1 0.81、Acq2 0.10。<br>运行 2：a₀ 0.10，第 6 步粗检 0.28，从第 7 步起逐步检查，s* 15。<br>运行 3：a₀ 0.20，第 12 步粗检 0.50，从第 13 步起逐步检查，s* 18。<br>运行 4：a₀ 0.25 ≥ 0.20，从第 1 步起逐步检查，s* 6。<br>运行 5：第 12 步粗检 0.85，COARSE_JUMP | 5 个运行都 DONE，路径与设计相同：运行 1 不检查，到 90 步；运行 2 s* 15；运行 3 s* 18；运行 4 s* 6；运行 5 COARSE_JUMP（第 12 步）。<br>`end_reason` 为 complete: 5 runs；D2' = chat-first；`test_guard_refused` 为空；退出码 0。<br>各运行在 CPU 上的时间（GPU 时钟按 CPU 计）合计 406 秒 |
| `smoke_timelimit/hard/` | 模拟时钟，每类操作耗时固定（`sb5_estimate.SIM_COSTS`），调度取最晚情形：（30, 120）、（36, 160）、（30, 120）、（36, 200） | 运行 1–3 DONE（运行 2 s* 120，运行 3 s* 160）。<br>运行 4 CUT：第 120 步的完整 DEV 评测按 × 1.5 规则不开始，因为 3595.0 + 174.0 > 3600 秒。<br>运行 5 NOT_RUN；时钟停在 3595 秒（59.9 分钟）；退出码 0。<br>与 `sb5_estimate` 的回放相同。<br>这里截停发生在评测之前；评测完成之后、在 D2' 处截停（评测保留）的情形由 `test_a_run_cut_at_its_d2prime_keeps_its_evaluation` 覆盖 |
| `smoke_timelimit/soft/` | 模拟时钟，调度为（30, 120）、（36, 160）、（30, 64）、（36, 66），使运行 4 在 55 分钟之后结束 | 运行 1–4 DONE（s* 120、160、64）。<br>运行 5 NOT_RUN：时钟到 3345 秒 ≥ 3300 秒，不开始新的运行；时钟停在 55.7 分钟；退出码 0。<br>与 `sb5_estimate` 的回放相同 |

冒烟的数值不是结果。
