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
| `sb17_test_stdout.txt` | `pytest -v test_sb17.py` | **50 passed, 1 skipped**（被跳过的是手册测试；手册写入后的输出见 `../../sb16/acceptance/run_on_a100_test_stdout.txt`） |

## 提交 5ffe371 之后的测试修正（本目录的三个 `*_after_fix_stdout.txt`）

- 问题：写入手册后单独运行 `pytest -k run_on_a100`，`test_sb17.py::test_run_on_a100_commands` 失败（PermissionError）。
  - 原因：手册的记录表列出 `rag_dev_record.json`，这个测试要算它的 sha256，而 TEST 守卫只在其他测试先调用 `sb17_analysis.allow_rag_record()` 之后才放行它。整文件运行时测试顺序掩盖了这个问题。
- 修正：这个测试自己先调用 `allow_rag_record()`。原来那条永远为真的断言（`... or True`）改为与 SB16 相同的检查：bash 代码块中没有 `--smoke`。
- 运行代码没有改动。修正后：
  - `sb17_test_after_fix_stdout.txt`：50 passed, 1 skipped（手册暂时不在工作区）。
  - `pyflakes_after_fix_stdout.txt`：没有输出，`exit=0`。
  - `code_hash_after_fix_stdout.txt`：用 SB17 自己的代码比较（`run_sb17.py` 第 155 行），当前文件与 SB16 冒烟记录的代码哈希 `EQUAL`。测试文件不在比较之列，所以冒烟输出不需要重跑。
- 因为 sb17 下的测试文件有改动，运行所用的提交改为这次修正的提交（手册中写明）；手册在下一个提交中入库。
