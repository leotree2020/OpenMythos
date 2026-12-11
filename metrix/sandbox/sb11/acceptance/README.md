SANDBOX：不是证据

# SB11 · CPU 上的验收输出

本次验收的环境、命令、估算与共同部分见 `../../sb9/acceptance/README.md`；命令原文见 `../../sb9/acceptance/acceptance_commands.sh.txt`。

- 环境：Claude Code 远程云容器（主机名 `vm`），只有 CPU（4 核，内存 15 GB），没有 GPU。
- 时间：2026-12-11 06:29–06:46 UTC。
- 没有下载或加载任何模型权重：冒烟用随机初始化的同构小模型（28 层），加载的是 SB10 冒烟存下的这个小模型的表文件。
- 没有生成、下载或读取任何 TEST 文件；GSM8K 只用 train 划分。
- 每个文件的第一行是复制时加的标签。

## 文件与结论

| 文件 | 内容 | 结论 |
|---|---|---|
| `check_trace_sb11_smoke_stdout.txt`、`check_trace_sb11_sim_hard_stdout.txt`、`check_trace_sb11_sim_soft_stdout.txt` | `sb9_check_trace.py`：三个 SB11 冒烟在 strace 下打开过的文件，另列 SB10 工作目录（`--prev-work`）下打开过的文件 | 三个都 `RESULT: PASS`（见下） |
| `sb11_analysis_recompute_stdout.txt` | `sb11_analysis.py` 作为脚本，从三个冒烟结果重算分析与判定，核对第一行 | 三个都 `equal to the stored one`，`RESULT: PASS` |
| `no_config_stdout.txt` | NO_CONFIG 收尾命令（见下） | 全部按设计；`exit=0`，最后一条拒绝为 `exit=1` |
| `no_config_out_sb11_result.json`、`no_config_out_sb11_summary.md` | NO_CONFIG 收尾命令写出的两个文件，原样复制；它们本身的第一行就是标签 | 第一行判定为 `GROW_FAIL` |
| `sb11_test_stdout.txt` | `pytest -v test_sb11.py` | **25 passed**，没有跳过 |

strace 检查的结论（三个冒烟）：

- `metrix/e2b/results/` 下只打开了以下文件，它们是 RUN_ON_A100.md 第 0 节列出的只读记录：
  - `n_dev_record.json`
  - `rag_dev_record.json`（RAG 的比较行）
  - `runs/F-rep4-101.json`
  - `runs/F-rep4-202.json`
- SB10 的工作目录下，每个被加载的表文件打开 2 次：一次算文件 sha256，一次加载。在 sim_soft 中，种子 202 是 NOT_RUN，所以只打开了种子 101 的表文件。
- TEST 守卫拒绝的路径：none。

## 冒烟（随机小模型，数值不是结果）

`../smoke/`（正常时钟）：

- 两个种子都先核对了 SB10 表文件的 sha256，再加载这些表，对两批事实打分。结果与 SB10 终点检查的数相同：
  - 种子 101：Acq1 9/20、Acq2 0；40 个事实，0 个不同，EQUAL。
  - 种子 202：Acq1 19/40、Acq2 0；同为 EQUAL。
- 阶段 2 的结果：种子 101 REACHED，s* = 15；种子 202 REACHED，s* = 6。
- 之后做了全量评测、D2′、GSM8K 与 IFEval。
- 判定为 GROW_FAIL。这一判定来自随机小模型的数值：阶段 2 终点全量评测的 Acq 未达 0.75。

`../smoke_timelimit/hard/`（模拟时钟）：

- 种子 101：DONE。
- 种子 202：GSM8K 第 5 批没有开始，记为 CUT（3554 s + 90 s > 3600 s）。

`../smoke_timelimit/soft/`（模拟时钟）：

- 种子 101：DONE，此时 GPU 时钟为 3381 s，不小于 3300 s。
- 种子 202：记为 NOT_RUN。

## NO_CONFIG 收尾（`no_config_stdout.txt`）

1. 复制一份 SB9 的冒烟结果，把其中的选择改为 NO_CONFIG。
2. 运行 `sb11_analysis.py --no-config <该副本> --out $A/no_config_out`。结果：写出两个文件，判定 `GROW_FAIL`，不满足的项是“SB9：选出合格配置（SELECTED） = NO_CONFIG”。
3. 核对两个文件的第一行，并用脚本重算：`verdict recomputed: GROW_FAIL (stored: GROW_FAIL)`，`RESULT: PASS`。
4. 不加 `--out` 运行时，命令要写入 `results/`。它识别出输入是冒烟输出（`results/` 只收 A100 的结果），拒绝运行，`exit=1`。
5. 之后 `metrix/sandbox/sb11/results` 不存在，说明没有误写。

A100 上的 NO_CONFIG 收尾命令见 `../../sb9/RUN_ON_A100.md` 第 9.2 节。

## 测试覆盖（`sb11_test_stdout.txt`）

**判定规则的每个分支**

- `test_verdict_pass`：全部满足时为 GROW_PASS。
- `test_verdict_boundaries_are_satisfied`：恰好等于阈值时算满足。
- `test_verdict_fail_items[...]`，六种不满足的情形：
  - 阶段 1 的结果为 NEVER；
  - 阶段 2 的 Acq2 < 0.75；
  - 阶段 2 的 Acq1 < 0.75；
  - 两种子平均的 D1-diff 超过阈值；
  - 单个种子的 D2′ 下降超过两倍阈值；
  - 两种子平均的 IFEval 下降超过阈值。
- `test_verdict_invalid_and_fail_with_missing`：有缺项、其余全部满足时为 INVALID；有缺项、另有不满足项时为 GROW_FAIL。
- `test_verdict_sb9_words`：SB9 为 NO_CONFIG 时 → GROW_FAIL；为 INCOMPLETE 或缺失时 → INVALID。
- `test_verdict_equals_sb7_verdict_beyond_item_b`：除 B 项外，判定与 SB7 的判定函数相同。

**SB11 对 SB10 记录的核对**

- `test_compare_end`
- `test_unit_not_run_when_sb10_did_not_finish`
- `test_unit_tables_missing`
- `test_unit_tables_mismatch`：三种不一致都会使该种子停止：
  - 文件 sha256 不同；
  - tables_sha256 不同；
  - 打分不同。
- `test_unit_loads_sb10_tables_and_trains_stage_2`
- `test_unit_zero_steps`：a₀ 已 ≥ 0.80 时为 ZERO_STEPS。

**NO_CONFIG**

- `test_no_config_wrap_up`：写出文件、重算，SB9 的文件改动后拒绝。
- `test_no_config_refusals`

**冒烟输出与手册**

- `test_smoke_output_when_present`
- `test_sim_smoke_outputs_when_present[hard|soft]`
- `test_analysis_script_recomputes_the_smoke_outputs`
- `test_run_on_a100_commands`

时间规则的模拟时钟设计另由 `../../sb9/acceptance/sb9_test_stdout.txt` 的 `test_sim_designs_meet_their_outcomes[sb11]` 测试。

## 估算

见 `../RUN_ON_A100.md` 第 0 节与 `../../sb9/acceptance/estimate_stdout.txt`：

| 情形 | 预计时间 |
|---|---|
| EXPECTED | 24.4 分钟 |
| SLOW | 38.8 分钟 |
| LATEST | 54.1 分钟 |

三种情形都能跑完。
