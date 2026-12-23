SANDBOX：不是证据

# SB16 / SB17 · CPU 上的验收输出（sb16/acceptance/ 与 sb17/acceptance/）

- 运行环境：Claude Code 远程云容器（主机名 `vm`），仅 CPU（4 核，内存 15 GB），没有 GPU；Python 3.13.18（`env_stdout.txt`：`pip check` 为 No broken requirements found）。
- 时间：2026-12-13 05:30–05:40 UTC，从仓库根目录运行。命令原文见 `acceptance_commands.sh.txt`，`$S` 是本会话的临时目录。
- 没有下载或加载任何模型权重：冒烟用随机初始化的同构小模型，输入目录只有 `config.json`，没有权重文件。
- 没有生成、下载或读取任何 TEST 文件（见下面的 strace 检查）；GSM8K 只用 train 划分。
- 原始输出先写到 `$S/acc`，再复制进本目录（SB16 与共同部分）与 `../../sb17/acceptance/`（SB17 部分）。每个文件的第一行是复制时加的标签，其余是命令的原始输出。
  - 估算脚本、两个分析脚本自己也打印一行标签，所以这几个文件开头有两行。
  - strace 原始日志留在临时目录，没有入库。
- 冒烟的标准输出由运行命令直接写入 `../smoke/smoke_stdout.txt`、`../smoke_timelimit/{hard,soft}/smoke_stdout.txt`，以及 `../../sb17/` 下的同名位置。
- 本次之前的一次验收在最终文件上运行。三个 SB17 strace 检查为 `RESULT: FAIL`，其余都通过。
  - 原因：检查器 `sb6_check_trace.py` 的放行记录中没有 E2B 的 RAG DEV 记录 `metrix/e2b/results/rag_dev_record.json`，而 SB17 的摘要要读这份记录，作为并列表中的 RAG 行。
  - 处理：照 SB11 的 `sb9_check_trace.py` 的先例，新增 `../../sb17/sb17_check_trace.py`，在 `sb6_check_trace.py` 的基础上只多放行这一个文件，TEST 文件名仍一律拒绝。
  - 运行代码没有改动。新增一个 .py 文件会改变 SB17 的代码哈希，所以整套验收重跑；本目录是重跑的输出。

## 文件与结论

| 文件 | 内容 | 结论 |
|---|---|---|
| `env_stdout.txt` | 主机、CPU、内存、Python、`pip check`、库版本、strace、提交号与工作区状态 | `exit=0` |
| `estimate_stdout.txt` | `sb16_estimate.py`：两个运行的分项估算（实测 / 推算 / 假设）、时间规则的回放、跑不完时的单项建议、显存、四种模拟时钟设计 | `RESULT: DONE`；四种模拟时钟设计都 `designed outcome met`；数字见下面“估算” |
| `check_trace_estimate_stdout.txt` | `sb6_check_trace.py`：估算脚本在 strace 下打开过的文件 | `RESULT: PASS`。`metrix/e2b/results/` 下只打开 `runs/` 中 F-stage1 与 F-rep4 两个种子的 4 个记录；TEST 守卫拒绝的路径：none |
| `check_trace_sb16_{smoke,sim_hard,sim_soft}_stdout.txt` | `sb6_check_trace.py`：三个 SB16 冒烟打开过的文件 | 三个都 `RESULT: PASS`。`metrix/e2b/results/` 下只打开 `n_dev_record.json` 与 F-stage1、F-rep4 的 4 个运行记录；TEST 守卫拒绝的路径：none |
| `../../sb17/acceptance/check_trace_sb17_{smoke,sim_hard,sim_soft}_stdout.txt` | `sb17_check_trace.py`：三个 SB17 冒烟打开过的文件 | 三个都 `RESULT: PASS`。`metrix/e2b/results/` 下只打开 `n_dev_record.json`、`rag_dev_record.json`、`runs/F-seq-101.json`、`runs/F-seq-202.json`，都是并列表中的只读记录；TEST 守卫拒绝的路径：none |
| `sb16_analysis_recompute_stdout.txt` | `sb16_analysis.py` 作为脚本，从三个冒烟结果重算 | 三个都 `RESULT: PASS`，`exit=0` |
| `../../sb17/acceptance/sb17_analysis_recompute_stdout.txt` | `sb17_analysis.py` 作为脚本，从三个冒烟结果重算分析与判定，并核对第一行 | 三个都 `RESULT: PASS`，`exit=0` |
| `sb16_test_stdout.txt` | `pytest -v test_sb16.py`，设了 `SB16_INPUTS`，小模型训练的测试也运行 | **45 passed, 1 skipped** |
| `../../sb17/acceptance/sb17_test_stdout.txt` | `pytest -v test_sb17.py` | **50 passed, 1 skipped** |
| `pyflakes_stdout.txt` | sb16 与 sb17 的全部 .py | 没有输出，`exit=0` |
| `scope_stdout.txt` | `git status`，以及 e2b、sb4、sb6、sb7 与 5e806892 的差异 | 只有 sb16、sb17 下的新文件，`outside=1`；四个目录没有差异 |

两个被跳过的测试都是 `test_run_on_a100_commands`：手册要写运行所用提交的完整哈希，所以在运行提交之后的提交中写入。运行提交是 `618c4fd8c5ac3037f158a4475749a8fb244d9e80`（`../../sb17/acceptance/README.md` 末节的测试修正；运行代码与 5ffe371 相同）。手册写入后：

- `run_on_a100_test_stdout.txt`：两个手册测试单独运行（`-k run_on_a100`）各 1 passed；两个测试文件整体运行 **97 passed**，没有跳过。
- `run_commit_check_stdout.txt`：手册第 6 节的运行提交核对，在手册提交之前、HEAD = 运行提交时运行，四项为 `run_commit=618c4fd8…`、`ancestor=0`、`other_paths=1`、`code_changed=0`。手册提交只改动 `RUN_ON_A100.md` 与 `acceptance/` 下的路径，都在排除范围之内。

## 冒烟（随机小模型，数值不是结果）

SB16，`../smoke/`（正常时钟）：

- 冒烟的“E2B 参照”是用 E2B 的 `train_stage` 在同一个小模型上算出的终点检查，停止步为种子 101 的 9 + 7、种子 202 的 8 + 6。
- 不做检查的重放与参照逐事实相同：
  - DIRECT-101：Acq1 3/10、Acq2 1/5，40 个事实 0 个不同，EQUAL。
  - DIRECT-202：同样 EQUAL。
- 之后做了全量评测、D2′、GSM8K 与 IFEval，两个单元都是 DONE。

SB16 的模拟时钟：

- `hard`：DIRECT-202 的 GSM8K 第 1 批没有开始（3427 s + 360 s > 3600 s），记为 CUT。
- `soft`：时钟 3353 s，不小于 3300 s，DIRECT-202 记为 NOT_RUN。

SB17，`../../sb17/smoke/`（正常时钟；读 SB16 正常时钟冒烟的结果）：

- 先核对 SB16 结果中的代码、尺子与 N，再开始训练。
- CONS-101：REACHED，s* = 18。第 12 步起每 3 步检查一次（第 15 步第一次细检查）；终点 Acq1 17/20、Acq2 4/5，216 句。
- CONS-202：COARSE_JUMP，第 12 步的 6 步检查中两批都 ≥ 4/5，在那里停止；144 句。
- 判定为 CONS_WORSE。这来自随机小模型的数值（全量评测的终点 Acq 不到 0.75，学会不成立），只说明判定代码走通。
- 冒烟中 N 的参照也是冒烟模型，摘要注明了并列表中的「差」没有意义。

SB17 的模拟时钟：

- `hard`：CONS-202 的 GSM8K 第 1 批没有开始，记为 CUT。
- `soft`：CONS-202 记为 NOT_RUN。

## 估算（`estimate_stdout.txt`；单张 A100 80GB PCIe 上 E2B / SB4 / SB6 / SB7 记录的实测）

| 运行 | 情形 | 合计 | 是否跑完 |
|---|---|---|---|
| SB16 | EXPECTED（E2B 的停止步，实测） | 15.9 min | 跑完 |
| SB16 | SLOW（每项取实测最大值） | 18.0 min | 跑完 |
| SB17 | EXPECTED（假设：第 36 步切换，第 90 / 87 步停止） | 25.8 min | 跑完 |
| SB17 | SLOW（假设：第 54 步切换，第 132 步停止） | 35.9 min | 跑完 |
| SB17 | LATEST（假设：两个种子都到第 300 步仍没有达到 0.80 / 0.80） | 72.6 min | CONS-202 在 59.8 min 处 CUT |
| SB17 | WORST（假设：第 6 步就切换，到第 300 步） | 75.4 min | CONS-202 在 59.7 min 处 CUT |

- LATEST 与 WORST 的单项建议都没有采用，二选一：
  - 把 CONS 的步数上限从 300 降到 234（WORST 为 222）；
  - 或者把种子 202 单独作为一次运行，用它自己的 60 分钟。
- 显存峰值推算不超过 40.2 GB，规则线是 68.1 GB。
