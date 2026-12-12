SANDBOX：不是证据

# SB13 · CPU 上的验收输出（sb13/acceptance/）

共同部分（环境、命令原文、估算、字典、pyflakes）见 `../../sb12/acceptance/README.md`。运行环境：Claude Code 远程云容器（主机名 `vm`），只有 CPU，没有加载任何模型权重；冒烟用随机初始化的小模型与合成数据。2026-12-12 16:54–17:34 UTC（修正 `../OWNER_MESSAGE_PATCH.md` 之后在最终文件上重跑；本目录的输出是第 3 部分与第 2 部分的，见 `../../sb12/acceptance/README.md`）。

| 文件 | 内容 | 结论 |
|---|---|---|
| `check_trace_sb13_smoke_stdout.txt`、`check_trace_sb13_sim_hard_stdout.txt`、`check_trace_sb13_sim_soft_stdout.txt` | 三个 SB13 冒烟在 strace 下打开过的文件 | 三个都是 `RESULT: PASS`；TEST 守卫拒绝的路径：none |
| `sb13_analysis_recompute_stdout.txt` | `sb13_analysis.py` 从三个冒烟结果重算并比较 | 三个都是 `RESULT: PASS` |
| `sb13_test_stdout.txt` | `pytest -v test_sb13.py` | **15 passed**，没有跳过 |

## SB13 冒烟（数值不是结果；检查值为设计值 `SMOKE_DESIGN`）

- `../smoke/`：读 SB12 的冒烟结果（选中 H4：层 [0, 7, 14, 21]，lr 0.01）。种子 101：第 12 步的粗检为 0.50（≥ 0.40），转入每 3 步检查；设计值从第 14 步起就是 0.80，但第 13、14 步不检查也不停止，第 15 步检查到 0.80，REACHED，s* = 15（检查记录：粗检 6、12，细检 15，另一批 15）；种子 202：粗检直接 ≥ 0.80，COARSE_JUMP，第 12 步。两个种子都把表与字典存到 `$S/y13_smoke/tables/`（每个 56,637 字节，52 个键），读回算了 sha256，做了全部测量。GPU 时钟 140 秒。结果文件的 `stage1_rule`：`fine` 3、`check_interval` 3；摘要有「检查规则」一行（检查间隔 3）。
- `../smoke_timelimit/hard/`：种子 101 做完；种子 202 已存表，GSM8K 第 3 批没有开始（3566 s + 90 s > 3600 s），记为 CUT（设计：第 12 步转细检，细检 15、18、21、24，s* = 24）。
- `../smoke_timelimit/soft/`：种子 101 做完后时钟 3372 s ≥ 3300 s，种子 202 记为 NOT_RUN。

修正第 1 项的验收（`sb13_test_stdout.txt`）：`test_stage1_checks_every_3_steps_after_the_switch`（转入细检后的检查步为切换步 + 3、+ 6、…，间隔 3，直到上限 240；数值在检查步之间到 0.80 时不停止，到下一个检查步才停，最多多 2 步；恰在检查步到 0.80 即停；从未到 0.40 则只有粗检、NEVER 于 240；第 48 步切换且不到 0.80 时 8 次粗检 + 64 次细检；a₀ ≥ 0.40 时从第 3 步起每 3 步；粗检直接 ≥ 0.80 为 COARSE_JUMP）与 `test_plan`（规则为粗检 6、细检 3、0.40、0.80、上限 240；E2B 自己的规则仍是逐步）、`test_smoke_designs_follow_the_rule`，都 PASSED。

其他测试覆盖：读 SB12 结果的各种拒绝（NO_CONFIG、INCOMPLETE、非 B 部分的配置、字典 sha256 不同：`test_selected_config`、`test_read_previous`）；表目录与磁盘检查（`test_check_tables_dir`）；在停止处存表（`test_save_tables_at_the_stop`）；给 SB14 的记录（`test_for_sb14`）；时间规则的设计（`test_timed_stop_designs`、`test_sim_smoke_outputs_when_present`）；手册命令（`test_run_on_a100_commands`）。
