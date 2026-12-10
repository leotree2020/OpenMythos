SANDBOX：不是证据

# SB7 · CPU 上的验收输出（acceptance/）

SB6 与 SB7 的验收是同一次运行（同一个脚本、同一容器、同一批文件）：环境、命令原文、文件与结论、测试覆盖与冒烟的说明都在 `../../sb6/acceptance/README.md`；命令原文在 `../../sb6/acceptance/acceptance_commands.sh.txt`。

本目录只放 SB7 部分的原始输出（每个文件的第一行是复制时加的标签）：

| 文件 | 内容 |
|---|---|
| `check_trace_sb7_smoke_stdout.txt`、`check_trace_sb7_sim_hard_stdout.txt`、`check_trace_sb7_sim_soft_stdout.txt` | `sb6_check_trace.py`：三个 SB7 冒烟在 strace 下打开过的文件 |
| `sb7_analysis_recompute_stdout.txt` | `sb7_analysis.py` 作为脚本，从三个 SB7 冒烟结果重算分析与判定，核对第一行 |
| `sb7_test_stdout.txt` | `pytest -v test_sb7.py` |

结论见 `../../sb6/acceptance/README.md` 的“文件与结论”。
