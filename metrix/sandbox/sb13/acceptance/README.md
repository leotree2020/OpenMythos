SANDBOX：不是证据

# SB13 · CPU 上的验收输出（sb13/acceptance/）

共同部分（环境、命令原文、估算、字典、pyflakes）见 `../../sb12/acceptance/README.md`。运行环境：Claude Code 远程云容器（主机名 `vm`），只有 CPU，没有加载任何模型权重；冒烟用随机初始化的小模型与合成数据。2026-12-12 16:02–16:26 UTC。

| 文件 | 内容 | 结论 |
|---|---|---|
| `check_trace_sb13_smoke_stdout.txt`、`check_trace_sb13_sim_hard_stdout.txt`、`check_trace_sb13_sim_soft_stdout.txt` | 三个 SB13 冒烟在 strace 下打开过的文件 | 三个都是 `RESULT: PASS`；TEST 守卫拒绝的路径：none |
| `sb13_analysis_recompute_stdout.txt` | `sb13_analysis.py` 从三个冒烟结果重算并比较 | 三个都是 `RESULT: PASS` |
| `sb13_test_stdout.txt` | `pytest -v test_sb13.py` | **14 passed**，没有跳过 |

## SB13 冒烟（数值不是结果；检查值为设计值 `SMOKE_DESIGN`）

- `../smoke/`：读 SB12 的冒烟结果（选中 H4：层 [0, 7, 14, 21]，lr 0.01）。种子 101：第 12 步转逐步，REACHED，s* = 15；种子 202：粗检直接 ≥ 0.80，COARSE_JUMP，第 12 步。两个种子都把表与字典存到 `$S/w13_smoke/tables/`（每个 56,637 字节，52 个键），读回算了 sha256，做了全部测量。GPU 时钟 147 秒。
- `../smoke_timelimit/hard/`：种子 101 做完；种子 202 已存表，D2' 没有开始（3506 s + 102 s > 3600 s），记为 CUT。
- `../smoke_timelimit/soft/`：种子 101 做完后时钟 3436 s ≥ 3300 s，种子 202 记为 NOT_RUN。

测试覆盖：读 SB12 结果的各种拒绝（NO_CONFIG、INCOMPLETE、非 B 部分的配置、字典 sha256 不同：`test_selected_config`、`test_read_previous`）；表目录与磁盘检查（`test_check_tables_dir`）；在停止处存表（`test_save_tables_at_the_stop`）；给 SB14 的记录（`test_for_sb14`）；时间规则的设计（`test_timed_stop_designs`、`test_sim_smoke_outputs_when_present`）；手册命令（`test_run_on_a100_commands`）。
