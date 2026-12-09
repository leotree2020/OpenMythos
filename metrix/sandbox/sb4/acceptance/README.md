SANDBOX：不是证据

# SB4 · CPU 上的验收输出（acceptance/）

运行环境：Claude Code 远程云容器（主机名 `vm`），仅 CPU（4 核，内存 15 GB），无 GPU；Python 3.13.18；venv 按 `metrix/e1-v1b/requirements.lock`（57 个版本）再按 `metrix/sandbox/sb4/requirements_ifeval.lock`（8 个版本）安装，另装 pyflakes 3.4.0 只用于静态检查（`venv_stdout.txt`：两份锁定文件共 65 个版本逐一比对，无缺失、无版本差异；锁定文件之外只有 pip 26.3 与 pyflakes 3.4.0；`pip check`：No broken requirements found）。没有下载或加载任何模型权重（只有 `config.json`，供随机初始化的冒烟小模型）；没有生成、下载或读取任何 TEST 文件；GSM8K 只下载、只读取 train 划分的一个文件。

命令原文见 `acceptance_commands.sh.txt`（从仓库根目录运行；`$S` 是本会话的临时目录）。每个文件的第一行是复制进仓库时加的标签，其余为命令的原始输出（`sb4_check_trace.py` 自己也打印一行标签，所以那几个文件开头有两行）。strace 原始日志留在临时目录，未入库。冒烟的标准输出由运行命令直接写在 `../smoke/smoke_stdout.txt` 与 `../smoke_timelimit/{hard,soft}/smoke_stdout.txt`。

## 文件与结论

| 文件 | 内容 | 结论 |
|---|---|---|
| `venv_stdout.txt` | venv 与两份锁定文件的比对 | 65 个版本全部相同；`exit=0` |
| `fetch_stdout.txt` | `sb4_data.py fetch`（新目录，在 strace 下）：GSM8K train、IFEval、官方检查代码 4 个文件、punkt_tab（zip 与解压后的目录树），逐个核对固定的 sha256 | `RESULT: PASS`；8 行 `= SB4 fixed value`；GSM8K 抽样前 10 行 `[5085, 4989, 7283, 2328, 1955, 1557, 615, 6581, 4706, 127]`，IFEval 抽样 150 条 |
| `check_trace_fetch_stdout.txt` | `sb4_check_trace.py --fetch`：fetch 打开过的文件 | `RESULT: PASS`；`metrix/e2b/results/` 下的文件：none；TEST 路径：none；下载过程自己写的 17 个临时文件标为 `(download working file)` |
| `check_trace_fetch_first_stdout.txt` | 第一次尝试的同一检查（当时没有 `--fetch`） | `RESULT: FAIL`：同样的 17 个下载临时文件（HF 缓存的 `.gitignore`、`CACHEDIR.TAG`、`.lock`、`.incomplete`、`tmp_*` 与 `<文件>.tmp`）被列为「不是 SB4 / SB5 的输入」；TEST 路径：none。之后给检查加了 `--fetch`（只放行这些下载工作文件，见 `sb4_check_trace.fetch_working_file` 与测试 `test_check_trace_fetch_mode`），整套验收从头重跑 |
| `check_stdout.txt` | `sb4_data.py check`（在 strace 下）：核对已下载的新输入，打印抽样与检查代码依赖的版本 | `RESULT: PASS` |
| `check_trace_check_stdout.txt` | 上一条的 strace 检查 | `RESULT: PASS`；TEST 路径：none |
| `check_trace_smoke_stdout.txt`、`check_trace_sim_hard_stdout.txt`、`check_trace_sim_soft_stdout.txt` | 三种冒烟的 strace 检查 | 均为 `RESULT: PASS`；`metrix/e2b/results/` 只打开 `runs/A-stage1-101.json`、`runs/F-stage1-101.json`（复现核对的参照）；TEST 路径：none |
| `analysis_recompute_stdout.txt` | `sb4_analysis.py`：从三个冒烟结果文件重算全部区间，与存下的比较 | 三个都 `equal to the stored ones`，`RESULT: PASS` |
| `test_stdout.txt` | `pytest -v test_sb4.py`（`SB4_INPUTS`、`SB4_DATA` 均设置，没有跳过） | **64 passed** |
| `estimate_stdout.txt` | `sb4_estimate.py --inputs --data`（时间与显存估算） | 见下节 |
| `pyflakes_stdout.txt` | `pyflakes metrix/sandbox/sb4/*.py` | 无输出，`exit=0` |

## 测试覆盖（OWNER_MESSAGE.md C 部分第 2 项）

- 不打开任何 Metrix TEST 文件：`test_sources_name_no_test`（SB4 / SB5 源文件中除守卫名单一处外不出现 TEST 文件名的模式）、`test_guard_refuses_the_test_files_of_this_checkout`（这台机器的仓库中真实存在的 E2B TEST 文件与目录都被拒绝）、`test_guard_lets_the_sb4_sb5_files_through`；另有每次运行的 strace 检查（上表）。
- GSM8K 只读 train 划分：`test_fetch_downloads_only_the_train_split`（替换下载函数，记录请求：只有 train 的一个文件）、`test_gsm8k_train_rows_and_sample`。
- IFEval 官方检查代码对人造输出给出预期判定：`test_ifeval_official_checker_on_made_up_outputs`（15 例，含需要 punkt_tab 的 `number_sentences`、`capital_word_frequency`，`response_language`，以及只在 loose 下通过的一例）；`test_checker_reads_only_the_pinned_nltk_data`；`test_langdetect_is_the_same_in_two_processes`（种子 0）。
- 答案抽取规则：`test_extract_last_number`（16 例）、`test_numbers_in_and_normalize`、`test_gsm8k_gold_and_judge`。
- D2' 的选定规则：`test_select_d2prime`、`test_summarize_scores_and_letter_mass`；打分与 E2B 一致：`test_next_token_scores_equal_evaluate`（方法 1 与 `evaluate.next_token_logprobs` 逐位相同）、`test_methods_add_one_letter_token`、`test_real_d2_items_and_example_texts`（四种方式在真实 D2 DEV 第一条上的解码文本，逐字固定）。
- 计时停止：`test_guard_first_estimates_and_rules`、`test_watchdog_label_and_exit`、`test_run_all_not_run_and_cut`、`test_simulate_rules_on_made_up_ops`、`test_sim_scenarios_replayed`、`test_sim_smoke_outputs_when_present`（模拟时钟冒烟的结果与估算脚本的回放逐项相同）。SB5 的计时停止在 `../../sb5/test_sb5.py`。
- 训练：`test_training_without_checks_equals_training_with_checks_up_to_the_stop`（F、A、R-T 三种：不做检查的训练与做检查的训练每一步之后的 state_sha256 相同）；`test_plan_against_the_contract_and_the_records`（步数 65 / 52 / 90 等于记录的 s*）。

## 估算（`estimate_stdout.txt`；推算，各项出处见文件）

| 情形 | 依据 | 合计 | 预计跑不完 |
|---|---|---|---|
| 预期 | 打分效率 0.85（FP32 FLOPs），解码步 0.035 秒 | 31.8 分钟 | 无 |
| 慢 | 打分效率 0.70，解码步 0.060 秒 | 44.5 分钟 | 无 |
| 最晚 | 打分以实测完整 DEV 评测按 token 比例为上界，解码步 0.100 秒 | 各操作之和 64.9 分钟 | R-T CUT（约 58.9 分钟，GSM8K 的下一批按 × 1.5 规则不开始）；GSM8K 192 条、IFEval 128 条时都能做完（只是建议） |

实测项：训练步、完整 DEV 评测、加载、state_sha256、A 的 base copy（E2B / SB3 在 A100 上的记录）。推算项：D2 式打分（FP32 FLOPs）与生成（这个模型在 A100 上的生成没有实测；按每个解码步读一遍 float32 权重、复制 key-value cache、约 1,100 次 kernel 启动推算 0.035 秒，慢与最晚取 1.7 倍与 2.9 倍，并假设每批都生成满 512 个 token）。显存（推算）：新路径最大的是 chat-only 打分约 33.6 GB、GSM8K 生成约 22.6 GB，低于 SB3 实测的完整 DEV 评测峰值 48.5 GB 与显存规则线 68.1 GB。

## 冒烟（`../smoke/`、`../smoke_timelimit/`）

随机初始化的同构小模型（只有 `config.json`）、合成数据（每批 20 条 learned fact）、GSM8K 7 条与 IFEval 5 条（真实来源的抽样的前几条，最多 8 个新 token，每批 1 条，使生成的操作次数与 A100 相同）。随机模型几乎不把概率放在字母上，所以 D2' 的选定用设计的字母概率之和中位数（方式 1–4：0.0001、0.55、0.70、0.20；实测值另存），以走通选定规则：方式 2、3 达到 0.5，N 的准确率方式 2 为 1/3、方式 3 为 1/6，选定方式 2（chat-first）。三个冒烟同时运行（各 1 个 CPU 线程），各在 strace 下。

| 冒烟 | 设计 | 结果 |
|---|---|---|
| `smoke/` | 正常时钟 | 4 个模型 DONE；`end_reason` complete: 4 models；D2' = chat-first；`test_guard_refused` 为空；退出码 0 |
| `smoke_timelimit/hard/` | 模拟时钟，每类操作固定耗时（`sb4_estimate.SIM_COSTS["hard"]`），使 R-T 中途碰到 60 分钟 | N、F、A DONE；R-T CUT（GSM8K 第 3 批：3523.0 + 81.0 > 3600 秒，按 × 1.5 规则不开始）；与 `sb4_estimate` 的回放相同 |
| `smoke_timelimit/soft/` | 模拟时钟，生成更慢，使 A 在 55 分钟之后结束 | N、F、A DONE；R-T NOT_RUN（3492 秒 ≥ 3300 秒，不开始新模型）；与回放相同 |

冒烟的数值不是结果。
