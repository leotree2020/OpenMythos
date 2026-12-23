SANDBOX：不是证据

# SB7 · CPU 上的验收输出（acceptance/）

SB6 与 SB7 的验收是同一次运行（同一个脚本、同一容器、同一批文件）。本目录现在的输出来自修正（`../OWNER_MESSAGE_PATCH.md`，第 1–4 项）之后在最终文件上的验收。环境、命令原文、文件与结论、修正各项的验收、估算、测试覆盖与冒烟的说明都在 `../../sb6/acceptance/README.md`；命令原文在 `../../sb6/acceptance/acceptance_commands.sh.txt`。

本目录只放 SB7 部分的原始输出（每个文件的第一行是复制时加的标签）：

| 文件 | 内容 |
|---|---|
| `check_trace_sb7_smoke_stdout.txt`、`check_trace_sb7_sim_hard_stdout.txt`、`check_trace_sb7_sim_soft_stdout.txt` | `sb6_check_trace.py`：三个 SB7 冒烟在 strace 下打开过的文件，另列 SB6 工作目录下打开过的文件（材料文件与两个阶段 1 权重文件） |
| `sb7_analysis_recompute_stdout.txt` | `sb7_analysis.py` 作为脚本，从三个 SB7 冒烟结果重算分析与判定，核对第一行 |
| `checkpoint_vs_replay_smoke_stdout.txt` | 两个正常时钟冒烟与 b115f78 的同一冒烟（修正之前：重新生成材料、重放阶段 1）逐项比较（修正第 3 项：加载之后的阶段 2 = 重放之后的阶段 2） |
| `sb7_test_stdout.txt` | `pytest -v test_sb7.py` |
| `sb7_test_patch_run1_stdout.txt`、`checkpoint_vs_replay_smoke_patch_run1_stdout.txt` | 本次验收第一次运行的这两个输出（1 个测试失败；比较把一个标签字段的不同列为 DIFFERENT）；原因与修正见 `../../sb6/acceptance/acceptance_commands.sh.txt` 开头 |
| `sb7_test_run1_stdout.txt` | 修正之前（b115f78）那次验收第一次运行的失败测试输出，原样保留 |

结论见 `../../sb6/acceptance/README.md` 的“文件与结论”。
