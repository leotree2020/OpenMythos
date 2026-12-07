SANDBOX：不是证据

# SB2 · CPU 上的验收输出（acceptance/）

运行环境：Claude Code 远程云容器（主机名 `vm`），仅 CPU（4 核），无 GPU；venv 按 `metrix/e1-v1b/requirements.lock` 安装（torch 2.11.0+cu130、transformers 5.22.2；`pip check` 无问题）。没有下载或加载任何模型权重（只有 `config.json`，供随机初始化的冒烟小模型）；没有生成、下载或读取任何 TEST 文件。

命令原文见 `acceptance_commands.sh.txt`（从仓库根目录运行；`$S` 是本会话的临时目录）。每个文件的第一行是复制进仓库时加的标签，其余为命令的原始输出。

| 文件 | 内容 | 结论 |
|---|---|---|
| `fetch_stdout.txt` | `sb2_data.py fetch`：只下载非 TEST 输入，逐个核对冻结的 sha256（文件已在本地，这一次未重新下载） | `RESULT: PASS`；`not downloaded: d2_test_source` |
| `prepare_stdout.txt` | `sb2_data.py prepare`（在 strace 下运行）：按 E2 规则生成 7 个非 TEST 文件与 3 个辅助文件，核对 E2 冻结参考哈希与 E2 第 1 步记录的哈希（`metrix/e2/results/step1_record.json`，含两批的 sha256） | `RESULT: PASS`，全部相等 |
| `check_trace_stdout.txt` | `check_trace.py`：prepare 打开过的输入文件、数据文件、仓库文件与加载的 metrix_e2 模块（strace 原始日志约 1.3 MB，留在临时目录，未入库） | `RESULT: PASS`：打开的输入只有 4 个 Qwen 分词器文件、parcae 分词器、anchor parquet、MMLU validation parquet |
| `estimate_gpu_time_stdout.txt` | `estimate_gpu_time.py`：A100 上的 GPU 时间估算（推算，常数的出处逐项写明） | 前 3 个运行约 32 分钟；F-rep4 在 60 分钟处截断；第 5–8 个 NOT_RUN |
| `test_stdout.txt` | `pytest -v test_sb2.py`（21 项） | 21 passed |

冒烟输出在 `../smoke/`（8 个运行全部走完）与 `../smoke_timelimit/`（模拟时钟：时间规则的截断与 NOT_RUN），各含 `smoke_stdout.txt`。
