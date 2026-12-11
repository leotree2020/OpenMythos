SANDBOX：不是证据

# SB10 · CPU 上的验收输出

本次验收的环境、命令、估算与共同部分见 `../../sb9/acceptance/README.md`。命令原文见 `../../sb9/acceptance/acceptance_commands.sh.txt`。

- 环境：Claude Code 远程云容器（主机名 `vm`），只有 CPU（4 核，内存 15 GB），没有 GPU。
- 时间：2026-12-11 06:29–06:46 UTC。
- 没有下载或加载任何模型权重；冒烟用随机初始化的同构小模型（28 层）。
- 没有生成、下载或读取任何 TEST 文件；GSM8K 只用 train 划分。
- 每个文件的第一行是复制时加的标签。

## 文件与结论

| 文件 | 内容 | 结论 |
|---|---|---|
| `check_trace_sb10_smoke_stdout.txt`、`check_trace_sb10_sim_hard_stdout.txt`、`check_trace_sb10_sim_soft_stdout.txt` | `sb9_check_trace.py`：三个 SB10 冒烟在 strace 下打开过的文件 | 三个都是 `RESULT: PASS`。`metrix/e2b/results/` 下只打开了 `n_dev_record.json`。`--work` 下只打开了 `tables/GROW-s1-<种子>-step<步数>.pt` 与它的 `.pt.tmp`（先写临时文件，再改名）。TEST 守卫拒绝的路径：none |
| `sb10_analysis_recompute_stdout.txt` | `sb10_analysis.py` 作为脚本运行：从三个冒烟结果重算分析与 `for_sb11`，与存下的比较，并核对第一行 | 三个都是 `equal to the stored ones`，`RESULT: PASS` |
| `sb10_test_stdout.txt` | `pytest -v test_sb10.py` | **11 passed**，没有跳过 |

## 冒烟（随机小模型，数值不是结果）

`../smoke/`（正常时钟），用的是 SB9 冒烟选中的 G4：

- 种子 101：REACHED，s* = 15（从第 13 步起逐步检查）。
- 种子 202：COARSE_JUMP，第 12 步的粗检查已 ≥ 4/5，在那里停止。
- 停止时各存了一个表文件，268,438,131 字节，并记下文件 sha256 与 tables_sha256。存完后做了全量评测、D2′、GSM8K 与 IFEval。

`../smoke_timelimit/hard/`（模拟时钟）：

- 种子 101：DONE。
- 种子 202：表已存，之后 D2′ 没有开始，记为 CUT（3506 s + 102 s > 3600 s）。

`../smoke_timelimit/soft/`（模拟时钟）：

- 种子 101：DONE，此时 GPU 时钟为 3436 s，不小于 3300 s。
- 种子 202：没有开始，记为 NOT_RUN。

## 测试覆盖（`sb10_test_stdout.txt`）

- `test_selected_config`：SB9 的选择不是 SELECTED，或配置不在 G1–G4 之中时，拒绝运行。
- `test_check_tables_dir`：表目录已有文件，或可用磁盘不足两个表文件加 1 GB 时，拒绝运行。
- `test_read_previous`：前一运行的记录满足以下任一条件时，拒绝运行：
  - 设备不同；
  - 记录的代码 sha256 与当前代码不同。

  只改测试文件不算改代码。
- `test_save_tables_at_the_stop`：在停止步存表；文件 sha256 与 tables_sha256 都写入结果；同名文件拒绝覆盖。
- `test_smoke_designs_follow_the_rule`：冒烟的设计值按 E2B 的检查规则走：每 6 步粗检查，Acq1 达到 0.40 后逐步检查，达到 0.80 停止，上限 160 步。
- `test_smoke_output_when_present`、`test_sim_smoke_outputs_when_present[hard|soft]`、`test_analysis_script_recomputes_the_smoke_outputs`：冒烟输出的检查与重算。
- `test_run_on_a100_commands`：手册的命令。

时间规则的模拟时钟设计在 `../../sb9/acceptance/sb9_test_stdout.txt` 的 `test_sim_designs_meet_their_outcomes[sb10]` 中测试。

## 估算

见 `../RUN_ON_A100.md` 第 0 节与 `../../sb9/acceptance/estimate_stdout.txt`：

| 情形 | 预计时间 |
|---|---|
| EXPECTED | 29.4 分钟 |
| SLOW | 46.0 分钟 |
| LATEST | 69.3 分钟 |

LATEST 下，按时间规则回放，种子 202 在 59.3 分钟处为 CUT：文件 sha256 不开始。建议的单项改动是把阶段 1 的上限从 160 步改为 124 步；这一改动没有做。
