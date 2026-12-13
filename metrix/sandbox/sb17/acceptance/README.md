SANDBOX：不是证据

# SB17 · CPU 上的验收输出

本次验收的环境、命令、估算、共同部分与全部结论见 `../../sb16/acceptance/README.md`；命令原文见 `../../sb16/acceptance/acceptance_commands.sh.txt`。

- 环境：Claude Code 远程云容器（主机名 `vm`），仅 CPU（4 核，内存 15 GB），没有 GPU。
- 时间：2026-12-13 05:30–05:40 UTC。
- 没有下载或加载任何模型权重；没有生成、下载或读取任何 TEST 文件；GSM8K 只用 train 划分。
- 每个文件的第一行是复制时加的标签。

| 文件 | 内容 | 结论 |
|---|---|---|
| `check_trace_sb17_smoke_stdout.txt`、`check_trace_sb17_sim_hard_stdout.txt`、`check_trace_sb17_sim_soft_stdout.txt` | `sb17_check_trace.py`（即 `sb6_check_trace.py`，只多放行 E2B 的 `rag_dev_record.json`）：三个 SB17 冒烟打开过的文件 | 三个都 `RESULT: PASS`；TEST 守卫拒绝的路径：none |
| `sb17_analysis_recompute_stdout.txt` | `sb17_analysis.py` 作为脚本，从三个冒烟结果重算分析与判定，并核对第一行 | 三个都 `RESULT: PASS` |
| `sb17_test_stdout.txt` | `pytest -v test_sb17.py` | **50 passed, 1 skipped**（被跳过的是手册测试；手册写入后的输出见 `run_on_a100_test_stdout.txt`） |
