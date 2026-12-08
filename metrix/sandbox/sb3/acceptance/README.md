SANDBOX：不是证据

# SB3 · CPU 上的验收输出（acceptance/）

运行环境：Claude Code 远程云容器（主机名 `vm`），仅 CPU（4 核，内存 15 GB），无 GPU；Python 3.13.18，venv 与 `metrix/e1-v1b/requirements.lock` 完全一致（torch 2.11.0+cu130、transformers 5.22.2；`pip freeze` 与锁定文件的 57 个版本逐一比对无差异；`pip check` 无问题），另装 pyflakes 3.4.0 只用于静态检查。没有下载或加载任何模型权重（只有 `config.json`，供随机初始化的冒烟小模型）；没有生成、下载或读取任何 TEST 文件。

命令原文见 `acceptance_commands.sh.txt`（从仓库根目录运行；`$S` 是本会话的临时目录）。每个文件的第一行是复制进仓库时加的标签，其余为命令的原始输出。strace 原始日志留在临时目录，未入库（prepare 的约 1.3 MB）。

| 文件 | 内容 | 结论 |
|---|---|---|
| `fetch_stdout.txt` | `sb3_data.py fetch`：只下载非 TEST 输入（E2B 的输入去掉 MMLU test parquet，加 MMLU dev parquet），逐个核对冻结的 sha256；MMLU dev parquet 核对 SB3 固定的 sha256（文件已在本地，这一次未重新下载） | `RESULT: PASS`；`qa_source sha256 2b19bde1… = SB3 fixed value`；`not downloaded: d2_test_source` |
| `fetch_config_stdout.txt` | E2B 的 `metrix_e2b.models fetch-config`：只取 `config.json`（冻结 revision） | `RESULT: PASS` |
| `prepare_stdout.txt` | `sb3_data.py prepare`（新目录，在 strace 下运行）：按 E2B 规则生成 7 个非 TEST 文件与 3 个辅助文件，核对 E2B 冻结参考哈希与 E2B 第 1 步记录的哈希（含两批的 sha256）；问答项 | `RESULT: PASS`，全部相等；问答项 284 条（285 行，排除 1 条与 V1 D2 DEV 提示相同者；与 E2B D2 DEV 相同者 0 条），条目规范化 sha256 `5c8a3787…`；用时 13 秒 |
| `check_trace_prepare_stdout.txt` | `check_trace.py`：prepare 打开过的输入文件、数据文件、仓库文件；任何被 TEST 守卫拒绝的路径（成功或失败的打开都算） | `RESULT: PASS`：输入只有 4 个 Qwen 分词器文件、parcae 分词器、anchor parquet、MMLU validation parquet、MMLU dev parquet；`metrix/e2b/results/` 只打开 `step1_record.json`；TEST 路径：none |
| `estimate_gpu_time_stdout.txt` | `estimate_gpu_time.py --meta`：每个运行的 A100 时间（常数为实测，出处逐项打印；配方附加项的减速、情形、合计为推算）、显存推算、主机内存推算 | 预期 45.4 分钟，6 个全部跑完；慢情形 R-T-s2 CUT；最晚情形 R-T-s1 CUT、阶段 2 全部 NOT_RUN；最大显存预计为 M-KL 的评测 53.8 GB（A 的实测），低于 0.80 线 68.1 GB |
| `pyflakes_stdout.txt` | `pyflakes metrix/sandbox/sb3/*.py` | 无输出，`exit=0` |
| `test_stdout.txt` | `pytest -v test_sb3.py`（`SB3_INPUTS`、`SB3_DATA` 均设置，40 项全部运行，没有跳过） | 40 passed |
| `check_trace_smoke_stdout.txt` | 冒烟（6 个运行）的 strace 检查 | `RESULT: PASS`：`--inputs` 下只打开 Qwen 分词器的 4 个文件、`qwen_model/config.json` 与它的下载记录 `qwen_model/.cache/huggingface/download/config.json.metadata`（E2B 的 `models.check_model_dir` 读它核对冻结的 revision）；`metrix/e2b/results/` 只打开 `runs/{F,A}-{stage1,seq}-101.json`（四个基准）；TEST 路径：none |
| `check_trace_sim_hard_stdout.txt`、`check_trace_sim_soft_stdout.txt` | 模拟时钟冒烟（hard / soft）的 strace 检查 | 两份都是 `RESULT: PASS`，打开的输入与结果文件同上；TEST 路径：none |

## 任务要求的三项测试断言（OWNER_MESSAGE.md C 部分第 4 项）

- **不打开任何 TEST 文件**：`test_sources_name_no_test`（SB3 源码中 TEST 文件名只出现在 `sb3_data.py` 的守卫名单块与 `NOT_USED_INPUT` 一行；`evaluate_model` 只以 `parts=P.EVAL_PARTS` 调用）；`test_guard_refuses_the_test_files_of_this_checkout`（本仓库中实际存在的 `metrix/e2b/results/test_evaluation_result.json`、`test_evaluation_marker.json`、`test_details/` 与 `metrix/e2b/audit/`，打开或列目录一律 PermissionError）；`test_guard_lets_the_sb3_files_through`；`test_fetch_downloads_no_test_file`；另有四份 strace 检查（上表）。Python 守卫看不到原生代码（pyarrow、Rust 分词器、git）的打开，strace 检查覆盖这些。
- **问答项与 D2 DEV 提示不重合**：`test_qa_items_exclude_d2_dev_prompts`（构造的行）、`test_smoke_qa_items_do_not_overlap_d2_dev`（冒烟数据）、`test_real_qa_items_do_not_overlap_d2_dev`（真实的 284 条与 E2B D2 DEV 700 条、V1 D2 DEV 800 条提示交集为空）。
- **附加项为空时与 `train_stage` 相同**：`test_empty_extras_equal_e2b_train_stage`（F-stage1、F-seq 阶段 2 无附加项；A-stage1、A-seq 阶段 2 只有 A 的纯文本 KL；8 步，每步之后的 state_sha256 与 rows、lr、ce、loss、grad_norm（A 另加 kl）逐项相等）与 `test_empty_extras_equal_e2b_with_checks_and_stop`（带检查与停止：转逐步、s*、检查序列、stop 事件相同）。

其他：`test_recipe_gradient_equals_its_loss_in_one_graph`（三个配方的两阶段反向传播得到的梯度等于把配方的损失直接写在一张图里的梯度：最大差 / 最大梯度 M-KL 1.4e-7、R-TQ 1.1e-7、R-T 0；loss、kl / extra_loss 相等）；`test_kl_pooling_equals_anchor_kl_over_one_batch`；`test_damage_reference_reproduces_the_e2b_baselines`（A100 路径的停止处评测摘要：E2B DEV 数据 + N 记录中的单元 + `pipeline.eval_summary`，用于四个基准的记录单元，与 E2B 记录的摘要完全相同）；时间规则、看门狗、`run_all` 的 NOT_RUN / CUT、模拟时钟两种情形的设计、分析与摘要。

## 冒烟（`../smoke/`、`../smoke_timelimit/`）

冒烟用随机初始化的同构小模型（只有 `config.json`，没有权重）、合成数据（每批 20 条 learned fact）、9 条构造的问答项（10 行中 1 条的提示与构造的 D2 DEV 提示相同，被排除）。检查值按设计给出（实测值另记为 `*_measured`），以走通每一种停止路径；数值不是结果。三个冒烟同时运行（各 1 个 CPU 线程），各在 strace 下。

| 冒烟 | 设计 | 结果 |
|---|---|---|
| `smoke/`（普通计时） | M-KL-s1 粗检 12 转逐步、s* 20；R-TQ-s1 粗检 12 已 ≥ 0.80（COARSE_JUMP）；R-T-s1 粗检 6 转逐步、s* 11；阶段 2 的起点 a₀ 取阶段 1 停止处的检查值：M-KL-s2 s* 24、R-TQ-s2 s* 13、R-T-s2 a₀ 0.25 ≥ 0.20 从第 1 步逐步、s* 6 | 6 个全部 DONE，与设计相同；每个停止处做了完整 DEV 评测（E2B 的 `evaluate_model`，`parts=P.EVAL_PARTS`）；阶段 1 停止处存内存快照，阶段 2 恢复后核对 state_sha256 与快照相同；与基准并排的表、保持量、R-TQ 的 D2 一节均已写出；`exit=0`，`test_guard_refused` 为空；CPU 用时 726 秒 |
| `smoke_timelimit/hard/`（模拟时钟：每个操作按 `estimate_gpu_time.SIM_COSTS` 推进） | 估算的最晚情形（每个 s* = S_max） | M-KL-s1 DONE（s* 160，时钟 1570 秒）；R-TQ-s1 DONE（s* 160，3037 秒）；R-T-s1 CUT：第 81 步之后的逐步检查按 × 1.5 规则不开始（3595.5 + 12.8 > 3600 秒），记录保留已训练的 81 步、转逐步 30、每步秒数与已做的检查；M-KL-s2、R-TQ-s2、R-T-s2 NOT_RUN；`exit=0` |
| `smoke_timelimit/soft/`（同上） | M-KL-s1、R-TQ-s1 到 S_max，R-T-s1 转逐步 12、s* 30 | 3 个 DONE，R-T-s1 在时钟 3403 秒（56.7 分钟）结束；55 分钟规则：不再开始 M-KL-s2，阶段 2 三个运行 NOT_RUN；`exit=0` |

三个结果文件的 `code_sha256` 与提交的 7 个 SB3 脚本逐一相同；`code_commit` 是 f6881b0（运行时脚本尚未提交，`code_status_sb3` 列出了未跟踪的文件）。A100 上的运行会记录包含这些脚本的提交。

## 重跑与修正的经过（如实记录）

- 冒烟共跑了三次，每次从头运行并覆盖输出：第一次在加入「基准摘要复现」测试时停下（约 6 分钟）；第二次（10:03–10:46 UTC）完整跑完：普通冒烟 6 个 DONE，hard / soft 与设计相同，三份 strace 检查 PASS；但 hard 冒烟显示 **CUT 的运行记成 0 步、没有每步秒数和转逐步步**（它实际训练了 81 步）。OWNER_MESSAGE.md C 部分第 3 项要求每个运行的步数与每步秒数，所以修正：`sb3_train.keep_progress`（CUT / MEMORY_STOP / ERROR 时保留已训练的步数（含硬停前刚做完的一步）、日志中各步的秒数、转逐步步，以及已停住而评测未做时的 outcome 与 s*），并加了测试 `test_a_stopped_run_keeps_its_steps_switch_and_step_times`（停在第 9 步之前 / 之后 / s* 的评测被拒三种情形）。第三次（10:49 UTC 起）用最终文件跑，保留的就是这一次的输出。
- `check_trace.py` 在第二次冒烟进行中改过一次（10:15 UTC）：prepare 的第一次检查因 E2B 的 `check_model_dir` 读 `config.json` 的下载记录（`.cache/huggingface/download/config.json.metadata`）而 FAIL；改为允许输入文件的下载记录后重跑，PASS（上表）。`run_sb3.py` 不导入 `check_trace.py`。
- 测试、pyflakes、估算在最终文件上重跑，保留的是重跑的输出（时间见各文件首行；估算与之前的输出除时间两行外相同）。命令与每次重跑的原因见 `acceptance_commands.sh.txt`。

## 范围外的写入（偏离，未修复）

09:44:33 UTC 我的一条临时命令（没有设 `PYTHONDONTWRITEBYTECODE=1`）导入了 E2B 的模块，在 `metrix/e2b/src/metrix_e2b/__pycache__/` 下写了 4 个字节码缓存文件（`__init__`、`errors`、`frozen`、`frozen_e2` 的 `.cpython-313.pyc`）。它们被 `.gitignore` 忽略，不进入提交；没有任何受跟踪的文件被改动（`git status` 只列出 `metrix/sandbox/sb3/` 下的文件）。之后的命令都设了 `PYTHONDONTWRITEBYTECODE=1`，strace 记录中只有读取这 4 个文件。按 `metrix/CLAUDE.md` 第 7 节，删除需要指令，所以没有删除。
