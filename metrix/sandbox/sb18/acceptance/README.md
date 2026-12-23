SANDBOX：不是证据

# SB18 · CPU 上的验收输出（sb18/acceptance/）

- 运行环境：Claude Code 远程云容器（主机名 `vm`），仅 CPU（4 核，内存 15 GB），没有 GPU；Python 3.13.18（`env_stdout.txt`：`pip check` 为 No broken requirements found）。
- 时间：2026-12-13 09:15–09:20 UTC，从仓库根目录运行。命令原文见 `acceptance_commands.sh.txt`，`$S` 是本会话的临时目录。
- 没有下载或加载任何模型权重：冒烟用随机初始化的同构小模型，输入目录只有 `config.json`，没有权重文件。
- 没有生成、下载或读取任何 TEST 文件（见下面的 strace 检查）；GSM8K 只用 train 划分。
- 原始输出先写到 `$S/acc18`，再复制进本目录。每个文件的第一行是复制时加的标签，其余是命令的原始输出（估算脚本、分析脚本自己也打印一行标签，所以这两个文件开头有两行）。strace 原始日志留在临时目录，没有入库。
- 冒烟的标准输出由运行命令直接写入 `../smoke/smoke_stdout.txt` 与 `../smoke_timelimit/{hard,soft}/smoke_stdout.txt`。三个冒烟读的是已提交的 SB16、SB17 冒烟结果（`metrix/sandbox/sb16/smoke/sb16_result.json`、`metrix/sandbox/sb17/smoke/sb17_result.json`，未改动）。

## 文件与结论

| 文件 | 内容 | 结论 |
|---|---|---|
| `env_stdout.txt` | 主机、CPU、内存、Python、`pip check`、库版本、strace、提交号与工作区状态 | `exit=0` |
| `estimate_stdout.txt` | `sb18_estimate.py`：生成与两个种子的分项估算（实测 / 推算 / 假设）、时间规则的回放、B4 的 SB18G 判断、显存、两种模拟时钟设计 | `RESULT: DONE`；`decision: ONE RUN ... no SB18G`；两种模拟时钟设计都 `designed outcome met` |
| `check_trace_estimate_stdout.txt` | `sb6_check_trace.py`：估算脚本在 strace 下打开过的文件 | `RESULT: PASS`；`metrix/e2b/results/` 下只打开 F-stage1、F-rep4 两个种子的 4 个运行记录；TEST 守卫拒绝的路径：none |
| `check_trace_sb18_{smoke,sim_hard,sim_soft}_stdout.txt` | `sb6_check_trace.py`：三个冒烟打开过的文件（`--work` 为各自的工作目录，改写材料写在那里） | 三个都 `RESULT: PASS`；`metrix/e2b/results/` 下只打开 `n_dev_record.json`；读了 SB16、SB17 的冒烟结果各一次；TEST 守卫拒绝的路径：none |
| `sb18_analysis_recompute_stdout.txt` | `sb18_analysis.py` 作为脚本，从三个冒烟结果重算分析、两个判定与前两行 | 三个都 `RESULT: PASS`，`exit=0` |
| `sb18_test_stdout.txt` | `pytest -v test_sb18.py`，设了 `SB16_INPUTS`，小模型训练的测试也运行 | **84 passed, 1 skipped**（跳过的是 `test_run_on_a100_commands`：手册在运行提交之后写，见下） |
| `pyflakes_stdout.txt` | sb18 的全部 .py | 没有输出，`exit=0` |
| `scope_stdout.txt` | `git status`；`metrix/sandbox/sb18` 以外与 bb0269e8 的差异；sb16、sb17 的未提交改动 | 只有 sb18 下的新文件，`outside=1`；两个 diff 都没有输出 |

手册 `../RUN_ON_A100.md` 要写运行提交的完整哈希，所以在运行提交之后的提交中写入。运行提交是 `852a518ba3dba365a0c7ae552bdc32ea42e51ec8`（本目录除下面两个文件外，都在它之中）。手册写入后：

- `run_on_a100_test_stdout.txt`：手册测试单独运行（`-k run_on_a100`）1 passed；`test_sb18.py`、`test_sb17.py`、`test_sb16.py` 一起运行 **182 passed**，没有跳过（SB16、SB17 的手册测试也通过：它们的手册与记录未改动）。
- `run_commit_check_stdout.txt`：在手册提交之前、HEAD = 运行提交时运行。SB16 / SB17 的替换版核对：`run_commit=618c4fd8c5ac3037f158a4475749a8fb244d9e80`、`ancestor=0`、`other_paths=1`、`code_changed=0`；SB18 的核对：`run_commit=852a518ba3dba365a0c7ae552bdc32ea42e51ec8`、`ancestor=0`、`other_paths=1`、`code_changed=0`；作为对照，SB16 / SB17 手册的原命令这时给出 `other_paths=0`（它打印 sb18 下的路径），这是替换它的原因；最后两行把 SB18 的正则用在三次运行之后会出现的路径上（结果、手册、验收输出：不打印，`=1`）与代码路径上（打印，`=0`）。手册提交只改动 `RUN_ON_A100.md` 与 `acceptance/` 下的路径，都在两种核对的排除范围之内。

## 冒烟（随机小模型，数值不是结果）

正常时钟（`../smoke/`）：

- SB16、SB17 的冒烟结果都可用（代码、尺子、N 与本次相同）。
- 生成：40 条事实（冒烟数据），10 批，每批 4 条，每条最多 12 个新 token。随机模型写不出可用的句子，所以过滤读的是设计好的回答（`run_sb18.smoke_answer`：第 j 条事实保留 j mod 4 句，每条回答为每条剔除规则各放一行）；生成的文本另存为 `answer_text_measured`。结果：保留句数最小 0、中位 1.5、最大 3，合计 60；保留 0 句的 10 条，少于 3 句的 30 条；七条规则各自都剔除过句子。材料文件写在工作目录（仓库之外），sha256 写进结果。
- PARA-101：REACHED，s* = 18（第 12 步起每 3 步检查），216 句，其中 94 句是改写句；PARA-202：COARSE_JUMP，第 12 步停止，144 句。两个单元的流、检查值设计与 SB17 冒烟的 CONS 相同；每一步读到的句子都与该步的流行逐一核对过，第 1–3 步（每批 20 行的第一轮）只读原句。
- 四把尺子都测了；判定为 PARA_WORSE，对 DIRECT 为 VS_DIRECT_PARA_WORSE。这来自随机小模型的数值（全量评测的 Acq 不到 0.75，学会不成立），只说明判定代码走通。

模拟时钟（每个操作把时钟推进 `sb18_estimate.SIM_COSTS` 的固定秒数）：

- `hard`：PARA-202 的 GSM8K 第 1 批没有开始（3482 s + 360 s > 3600 s），记为 CUT；判定 PARA_WORSE（PARA-101 的实测已使它成立），缺失项列出 PARA-202。
- `soft`：PARA-101 结束时时钟 3431 s，不小于 3300 s，PARA-202 记为 NOT_RUN。

## 估算（`estimate_stdout.txt`；实测 = A100 80GB PCIe 上的记录）

- 生成：8 批 × 32 条，每批按 SB6 实测的生成批（20 批，≤ 512 新 token）：均值 16.14 s，最大 19.58 s。
- EXPECTED 28.0 分钟（生成 2.4，PARA-101 12.9，PARA-202 12.7；假设第 36 步转换、第 90 / 87 步停止）；SLOW 38.5 分钟；LATEST（两个种子都到 300 步）75.3 分钟，回放中 PARA-202 CUT；WORST 78.0 分钟，PARA-202 CUT。
- 结论：生成放在同一次运行里（EXPECTED、SLOW 都做得完），不需要 SB18G；把生成拆出去也救不了 LATEST（两个种子单独跑同样 CUT）。两个种子还能做完的最晚共同停止步（推算）：生成在内 225，拆出去 237。
- 显存：生成走 SB6 实测的路径（16.6 GB）；12 句、每句至多 40 词的训练步为推算，不超过 DIET 训练步的实测峰值 40.2 GB；规则线 68.1 GB。
