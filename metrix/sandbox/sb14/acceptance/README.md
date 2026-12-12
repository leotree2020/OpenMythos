SANDBOX：不是证据

# SB14 · CPU 上的验收输出（sb14/acceptance/）

共同部分（环境、命令原文、估算、字典、pyflakes）见 `../../sb12/acceptance/README.md`。运行环境：Claude Code 远程云容器（主机名 `vm`），只有 CPU，没有加载任何模型权重；冒烟用随机初始化的小模型与合成数据。2026-12-12 16:54–17:34 UTC（修正 `../OWNER_MESSAGE_PATCH.md` 之后在最终文件上重跑；本目录的输出是第 3 部分与第 2 部分的，见 `../../sb12/acceptance/README.md`）。SB14 的代码没有改动；重跑是因为它读 SB13 的冒烟结果与表文件，并核对 SB13 的代码。

| 文件 | 内容 | 结论 |
|---|---|---|
| `check_trace_sb14_smoke_stdout.txt`、`check_trace_sb14_sim_hard_stdout.txt`、`check_trace_sb14_sim_soft_stdout.txt` | 三个 SB14 冒烟在 strace 下打开过的文件（含 SB13 工作目录下打开的表文件） | 三个都是 `RESULT: PASS`；TEST 守卫拒绝的路径：none |
| `sb14_analysis_recompute_stdout.txt` | `sb14_analysis.py` 从三个冒烟结果重算分析与判定并比较，核对 SB13 的结果文件未变 | 三个都是 `RESULT: PASS` |
| `no_config_stdout.txt`、`no_config_sb14_result.json`、`no_config_sb14_summary.md` | NO_CONFIG 收尾命令（`sb14_analysis.py --no-config`）用在一份把选择改成 NO_CONFIG 的 SB12 冒烟结果副本上（输出到临时目录），其重算，以及同一命令不带 `--out` 时的拒绝 | 写出 `GROW2_FAIL`（两个文件的第一行）；重算 `RESULT: PASS`；对 `results/` 拒绝冒烟输入（`REFUSED: … is a smoke output`，`exit=1`），`sb14/results` 不存在 |
| `sb14_test_stdout.txt` | `pytest -v test_sb14.py` | **37 passed**，没有跳过 |

## SB14 冒烟（数值不是结果；检查值为设计值 `SMOKE_DESIGN`）

- `../smoke/`：读 SB13 的冒烟结果与 `$S/y13_smoke/tables/` 的两个文件。两个种子：文件 sha256、tables_sha256、dictionary_sha256 都等于 SB13 的记录，阶段 1 的 52 行抄到阶段 2 字典（63 个键）的同样行号；在 SB13 的停止步对两批打分，40 条事实 0 条不同（EQUAL）。阶段 2：种子 101 REACHED，s* = 15；种子 202 COARSE_JUMP，第 12 步；全部测量做完。GPU 时钟 167 秒。判定 **GROW2_FAIL**：随机小模型的全量评测 Acq 达不到 0.75，这是冒烟的预期，不是结果。
- `../smoke_timelimit/hard/`：种子 101 做完；种子 202 的 GSM8K 第 5 批没有开始（3554 s + 90 s > 3600 s），记为 CUT。
- `../smoke_timelimit/soft/`：种子 101 做完后时钟 3381 s ≥ 3300 s，种子 202 记为 NOT_RUN。

测试覆盖：SB14 对 SB13 记录的核对（`test_sb13_config`、`test_compare_end`、`test_unit_loads_sb13_tables_and_trains_stage_2`、`test_unit_tables_missing`、`test_unit_tables_mismatch`、`test_unit_refuses_a_file_whose_dictionary_is_not_this_runs`、`test_unit_not_run_when_sb13_did_not_finish`、`test_unit_zero_steps`）；判定的每个分支（`test_verdict_pass`、`test_verdict_fail_items`、`test_verdict_invalid_and_fail_with_missing`、`test_verdict_boundaries_are_satisfied`、`test_verdict_sb12_words`、`test_verdict_equals_sb7_verdict_beyond_item_b`、`test_judge_reads_sb13_and_sb14_entries`）；NO_CONFIG 收尾（`test_no_config_wrap_up`、`test_no_config_refusals`）；时间规则的设计（`test_timed_stop_designs`、`test_sim_smoke_outputs_when_present`）；手册命令（`test_run_on_a100_commands`）。
