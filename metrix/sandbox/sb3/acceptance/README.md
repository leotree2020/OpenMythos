SANDBOX：不是证据

# SB3 · CPU 上的验收输出（acceptance/）

本目录的输出是 **脚本修订之后**（`OWNER_MESSAGE.md` 的第二条消息「SB3 的脚本修订」，Owner 2026-12-08 批准）在最终文件上重跑的结果；修订前（提交 4a1969c）的输出与命令在 git 历史中。

运行环境：Claude Code 远程云容器（主机名 `vm`；新开的容器，不是 4a1969c 所用的那一个），仅 CPU（4 核，内存 15 GB），无 GPU；Python 3.13.18，venv 按 `metrix/e1-v1b/requirements.lock` 重新安装（torch 2.11.0+cu130、transformers 5.22.2；`pip freeze` 与锁定文件的 57 个版本逐一比对无差异；`pip check`：No broken requirements found），另装 pyflakes 3.4.0 只用于静态检查。没有下载或加载任何模型权重（只有 `config.json`，供随机初始化的冒烟小模型）；没有生成、下载或读取任何 TEST 文件。

命令原文见 `acceptance_commands.sh.txt`（从仓库根目录运行；`$S` 是本会话的临时目录）。每个文件的第一行是复制进仓库时加的标签，其余为命令的原始输出。strace 原始日志留在临时目录，未入库。

## 修订的内容（第二条消息 A 部分）

- **M-KL 的损失**（第 1 项）：事实损失 + λ ×（KL_text + KL_ans），λ = A 的冻结值 1.0。KL_text = E2B 的 `train.anchor_kl` 在 4 段普通文本上（位置 t ≥ 2 的 token 平均），即 A 的写法本身；KL_ans = 4 个问答提示各自只在预测答案字母的那一个位置上的 KL(p_N ‖ p_θ)，对 4 项取平均。实现：`sb3_train.answer_input`（问答项的输入只是 D2 的打分上下文 chat(p) + 'The answer is'，不含字母）、`answer_position`（这个上下文的最后一个位置 = `evaluate.next_token_logprobs` 读取字母分布的位置）、`answer_kl`（只在该位置计算 A 的 KL 公式）。M-KL 的第 1 阶段反向传播就是 A 的损失（事实损失 + λ × KL_text），第 2 阶段对每个问答项加 λ × KL_ans_i / 4。原先的 `kl_parts`（把文本与问答提示的全部位置合在一起按 token 平均）已删除。
- **记录**（第 3 项）：M-KL 每步记录 `kl_text`、`kl_ans`、`kl`（= 两者之和）与每个问答项的 `kl_ans` 与 `position`；`sb3_summary.md` 运行表新增最后一列，M-KL 的两行给出两者在停止处前 10 步（含停止的那一步，不足 10 步取全部）的平均与步的范围（`sb3_analysis.kl_last`）。
- **未改**（第 4 项）：R-TQ、R-T 的计算、`sb3_data.py`、`run_sb3.py`、`check_trace.py`。

## 文件与结论

| 文件 | 内容 | 结论 |
|---|---|---|
| `fetch_stdout.txt` | `sb3_data.py fetch`（新容器上第一次下载）：只下载非 TEST 输入，逐个核对冻结的 sha256；MMLU dev parquet 核对 SB3 固定的 sha256 | `RESULT: PASS`；`qa_source sha256 2b19bde1… = SB3 fixed value`；`not downloaded: d2_test_source` |
| `fetch_config_stdout.txt` | E2B 的 `metrix_e2b.models fetch-config`：只取 `config.json`（冻结 revision） | `RESULT: PASS` |
| `prepare_stdout.txt` | `sb3_data.py prepare`（新目录，在 strace 下运行）：7 个非 TEST 文件与 3 个辅助文件，核对 E2B 冻结参考哈希与 E2B 第 1 步记录的哈希；问答项 | `RESULT: PASS`，全部相等；问答项 284 条，规范化 sha256 `5c8a3787…`（与 4a1969c 相同）；用时 19 秒 |
| `check_trace_prepare_stdout.txt` | `check_trace.py`：prepare 打开过的文件；被 TEST 守卫拒绝的路径 | `RESULT: PASS`；`metrix/e2b/results/` 只打开 `step1_record.json`；TEST 路径：none |
| `estimate_gpu_time_stdout.txt` | `estimate_gpu_time.py --meta`（按修订重算） | 见下节 |
| `pyflakes_stdout.txt` | `pyflakes metrix/sandbox/sb3/*.py` | 无输出，`exit=0` |
| `test_stdout.txt` | `pytest -v test_sb3.py`（`SB3_INPUTS`、`SB3_DATA` 均设置，没有跳过） | **41 passed**（修订前 40：删去 1 项、新增 2 项，见下） |
| `check_trace_smoke_stdout.txt`、`check_trace_sim_hard_stdout.txt`、`check_trace_sim_soft_stdout.txt` | 三种冒烟的 strace 检查 | 见「冒烟」一节 |

## 估算（重算；推算）

修订后 M-KL 每步的 KL 位置：文本 508 + 每个问答项 1 = 512 个；修订前为 508 + 问答提示的全部位置（步 1–160 平均 1012 个，最多 1649 个）。问答项的输入少 1 个 token（不含字母）。没有把一个 KL 位置的耗时与模型的前向 / 反向分开实测过，所以按显存带宽推算：一个位置的 float32 KL（词表 151936，前向约 10 次、反向约 14 次读写整条词表向量）24 × 151936 × 4 字节 ÷ 1.5 TB/s ≈ 9.7 微秒；A 的文本部分（实测 t_A − t_F）扣去它的 508 个 KL 位置后，按 token 计每个前向单位 7.037e-5 秒（修订前不分开为 7.278e-5 秒）。M-KL 每步预计由平均 0.693 秒变为 0.687 秒（推算），各情形的合计几乎不变：

| 情形 | 合计 | 预计跑不完的运行 |
|---|---|---|
| 预期 EXPECTED | 45.4 分钟（修订前 45.4） | 无 |
| 慢 SLOW | 59.9 分钟（修订前 60.0） | R-T-s2 CUT（× 1.5 规则：停止处的评测约在 58.1 分钟开始，不开始） |
| 最晚 LATEST | 117.8 分钟（修订前 117.8） | R-T-s1 CUT；M-KL-s2、R-TQ-s2、R-T-s2 NOT_RUN |

显存：M-KL 第 2 阶段改为最长的 D2 上下文（552 token）单独前向、只在 1 个位置计 KL，推算 41.5–43.3 GB allocated（修订前 43.2–45.0），低于 A 的实测训练步；最大的仍是 M-KL 的完整 DEV 评测 53.8 GB（A 的实测），低于 0.80 线 68.1 GB。

## 修订要求的三项测试（第二条消息 A 部分第 2 项）

- **(1) M-KL 去掉问答项时仍与 E2B 的 A 步逐步相同**：`test_empty_extras_equal_e2b_train_stage[A-stage1-recipe2]`、`[A-seq.stage2-recipe3]`（8 步，每步之后的 state_sha256 与 rows、lr、ce、loss、grad_norm、kl 逐项相等）与 `test_empty_extras_equal_e2b_with_checks_and_stop[A-stage1-recipe1]`，原样保留，通过。
- **(2) KL_ans 只来自每个问答项的一个位置，且是 D2 打分函数读取字母分布的位置**：
  - `test_answer_kl_reads_one_position`（新增，构造的 logits）：`answer_kl` 等于 `context_len − 1` 处的 KL，也等于 `train.anchor_kl` 在只含该位置的窗口上的值；其他位置的 logits 全部换掉，结果逐位相同；该位置一变结果就变；梯度在其他位置全为 0。
  - `test_kl_ans_position_is_the_d2_scoring_position`（新增，冒烟小模型，θ 先偏离 N）：9 个冒烟问答项的每一个，`answer_input` 等于 `evaluate.d2_context(prompt)`；在 `answer_position` 处 float32 logits 的四个字母对数概率与 `evaluate.score_d2` 的打分**完全相同**（最大差 0.000e+00），前一个位置则不同；`answer_kl` 与逐位置 KL 在该位置的值逐位相同，且不等于全部位置的平均。
  - `test_recipe_gradient_equals_its_loss_in_one_graph[M-KL]`：训练步记录的每个问答项的 `kl_ans` 等于参照实现在「上下文 + 字母」序列中预测字母那一行的 KL（逐项：0.00826371、0.00832667、0.00824557、0.00836927，两边相同）；记录的 `position` 是上下文长度 − 1，`qa_lengths` 是上下文长度。
- **(3) 两阶段反向传播与单图梯度的相对差仍在原有界限内**（界限 1e-4，未改）：M-KL 1.123e-07、R-TQ 1.080e-07、R-T 0（每个参数张量的最大差 ÷ 该张量参照梯度的最大绝对值，取最大）。**测试的一处修改**：原测试在第 1 步比较，此时 θ 等于 N 的副本，所有 KL 及其梯度都为 0，M-KL 的比较实际上只检查了事实损失；现在 M-KL 的模型先以固定种子的噪声（0.01 × N(0, 1)）偏离 N 的副本，再与参照比较，KL_text = 0.0109、KL_ans = 0.0083，都不为 0。为确认这一比较能发现 KL_ans 梯度的错误，在临时副本中把第 2 阶段的 KL_ans 权重减半，该测试失败（相对差 1.489e-01）；随即恢复原文件（逐字节比对相同），这次临时修改不在任何提交中。

删去的测试：`test_kl_pooling_equals_anchor_kl_over_one_batch`（检验的是被 Review Gate 否定的「全部位置合在一起平均」）及其两个辅助函数。`test_analysis_retention_flags_and_summary` 增加了 M-KL 停止处前 10 步均值（第 51–60 步）与摘要表最后一列的断言。

原有的「不打开任何 TEST 文件」「问答项与 D2 DEV 提示不重合」等测试未改，全部通过。

## 冒烟（`../smoke/`、`../smoke_timelimit/`）

冒烟用随机初始化的同构小模型（只有 `config.json`）、合成数据（每批 20 条 learned fact）、9 条构造的问答项。检查值按设计给出（实测值另记为 `*_measured`），以走通每一种停止路径；数值不是结果。三个冒烟同时运行（各 1 个 CPU 线程），各在 strace 下；测试与它们同时开始。

| 冒烟 | 设计 | 结果（与 4a1969c 相同的设计与停止路径） |
|---|---|---|
| `smoke/`（普通计时） | M-KL-s1 粗检 12 转逐步、s* 20；R-TQ-s1 粗检 12 已 ≥ 0.80（COARSE_JUMP）；R-T-s1 粗检 6 转逐步、s* 11；M-KL-s2 s* 24、R-TQ-s2 s* 13、R-T-s2 a₀ 0.25 ≥ 0.20 从第 1 步逐步、s* 6 | 6 个全部 DONE，与设计相同；每个停止处做了完整 DEV 评测，阶段 1 存内存快照、阶段 2 恢复后核对 state_sha256；运行表最后一列：M-KL-s1 KL_text / KL_ans = 8.645e-06 / 1.846e-05（第 11–20 步）、M-KL-s2 6.863e-05 / 0.0001001（第 15–24 步）（随机小模型，数值不是结果）；每个 M-KL 步的每个问答项记录的 `position` = 上下文长度 − 1（51，上下文 52 token）；`exit=0`，`test_guard_refused` 为空；CPU 用时 676 秒；strace 检查 `RESULT: PASS`（`--inputs` 下只打开 Qwen 分词器的文件、`qwen_model/config.json` 与它的下载记录；`metrix/e2b/results/` 只打开四个基准 `runs/{F,A}-{stage1,seq}-101.json`；TEST 路径：none） |
| `smoke_timelimit/hard/`（模拟时钟：每个操作按 `estimate_gpu_time.SIM_COSTS` 推进） | 估算的最晚情形（每个 s* = S_max） | M-KL-s1 DONE（s* 160，时钟 1570 秒）；R-TQ-s1 DONE（s* 160，3037 秒）；R-T-s1 CUT：第 81 步之后的逐步检查按 × 1.5 规则不开始（3595.5 + 12.8 > 3600 秒），记录保留已训练的 81 步、转逐步 30 与每步秒数；M-KL-s2、R-TQ-s2、R-T-s2 NOT_RUN；`exit=0`；strace 检查 `RESULT: PASS`，TEST 路径：none |
| `smoke_timelimit/soft/`（同上） | M-KL-s1、R-TQ-s1 到 S_max，R-T-s1 转逐步 12、s* 30 | 3 个 DONE，R-T-s1 在时钟 3403 秒（56.7 分钟）结束；55 分钟规则：不再开始 M-KL-s2，阶段 2 三个运行 NOT_RUN；`exit=0`；strace 检查 `RESULT: PASS`，TEST 路径：none |

三个结果文件的 `code_commit` 是 df4ad18（运行时修订后的脚本尚未提交，`code_status_sb3` 列出了改动的文件）；`code_sha256` 与本次提交的 SB3 脚本逐一相同。A100 上的运行会记录包含这些脚本的提交。

## 其他

- 4a1969c 的 README 记录的「范围外的写入」（`metrix/e2b/src/metrix_e2b/__pycache__/` 下 4 个 .pyc）在之前的容器中；本容器是新的克隆，全部命令都设了 `PYTHONDONTWRITEBYTECODE=1`，仓库中没有任何 `__pycache__`（`find` 为空），`git status --ignored` 只列出 `metrix/sandbox/sb3/` 下的文件。Review Gate 裁决：那 4 个 .pyc 不处理。
