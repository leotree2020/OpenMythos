SANDBOX：不是证据

# SB2 · CPU 上的验收输出（acceptance/）

运行环境：Claude Code 远程云容器（主机名 `vm`），仅 CPU（4 核），无 GPU；venv 按 `metrix/e1-v1b/requirements.lock` 安装（torch 2.11.0+cu130、transformers 5.22.2；`pip check` 无问题）。没有下载或加载任何模型权重（只有 `config.json`，供随机初始化的冒烟小模型）；没有生成、下载或读取任何 TEST 文件。

命令原文见 `acceptance_commands.sh.txt`（从仓库根目录运行；`$S` 是各会话的临时目录；后半段是脚本修订任务的重跑命令）。每个文件的第一行是复制进仓库时加的标签，其余为命令的原始输出。

| 文件 | 内容 | 结论 |
|---|---|---|
| `fetch_stdout.txt` | `sb2_data.py fetch`：只下载非 TEST 输入，逐个核对冻结的 sha256（文件已在本地，这一次未重新下载） | `RESULT: PASS`；`not downloaded: d2_test_source` |
| `prepare_stdout.txt` | `sb2_data.py prepare`（在 strace 下运行）：按 E2 规则生成 7 个非 TEST 文件与 3 个辅助文件，核对 E2 冻结参考哈希与 E2 第 1 步记录的哈希（`metrix/e2/results/step1_record.json`，含两批的 sha256） | `RESULT: PASS`，全部相等 |
| `check_trace_stdout.txt` | `check_trace.py`：prepare 打开过的输入文件、数据文件、仓库文件与加载的 metrix_e2 模块（strace 原始日志约 1.3 MB，留在临时目录，未入库） | `RESULT: PASS`：打开的输入只有 4 个 Qwen 分词器文件、parcae 分词器、anchor parquet、MMLU validation parquet |
| `estimate_gpu_time_stdout.txt` | `estimate_gpu_time.py`：新停止规则（第一次 ≥ 0.80 之后再 12 步或步数上限）下 9 个运行的 A100 GPU 时间估算；每项常数写明实测（出处文件）或推算，运行合计为推算 | 预期情形 9 个运行共 51.8 分钟，全部跑完；慢情形（F-rep4 一直 < 0.80 到 300 步）第 7–9 个 NOT_RUN |
| `test_stdout.txt` | `pytest -v test_sb2.py`（25 项） | 25 passed |

脚本修订任务（`../OWNER_MESSAGE.md` 第二条消息，2026-12-07）重跑了 `estimate_gpu_time_stdout.txt`、`test_stdout.txt` 与两种冒烟；`fetch_stdout.txt`、`prepare_stdout.txt`、`check_trace_stdout.txt` 未重跑（`sb2_data.py` 与 `check_trace.py` 未改），仍是 76e5afa 的输出。重跑所用的 venv 同样按 `metrix/e1-v1b/requirements.lock` 安装（`pip check` 无问题），另装了 pyflakes 3.4.0 只用于静态检查；测试与冒烟用的输入只有 4 个 Qwen 分词器文件与 `qwen_model/config.json`（没有权重文件，没有 TEST 文件）。

冒烟输出在 `../smoke/`（9 个运行全部走完，设计值走遍各条路径）与 `../smoke_timelimit/`（模拟时钟，按慢情形：55 分钟规则使后面的运行 NOT_RUN），各含 `smoke_stdout.txt`。
