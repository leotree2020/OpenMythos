# data-auditor 第 1 轮：E2B 暂存树 2195256d94dffb21c00416ec86879463ff176411

先读了仓库中的 `.claude/agents/data-auditor.md`，按它执行。调用文字指定写入目录为 `metrix/e2b/audit/`，本轮只写了这个目录。

**运行环境与范围**
- 运行环境：Claude Code 远程云容器，主机名 `vm`，只有 CPU，Python 3.13.18，只用标准库。
- 没有加载 tokenizer 和模型权重，没有联网。
- 没有生成或读取任何 TEST 数据。读过的 v1b 文件只有 `gate0_record.json` 的 `values.G0.8`，它是 DEV 阶段的 Gate 0 记录，用作 ST24 的样本。
- 每个脚本运行时都核对了 `git diff-index --cached --quiet 2195256d…`（rc 0）和 `git diff-files --quiet`（rc 0）：被跟踪文件的工作区 = 索引 = 审查对象的树。
- 没有 import、调用或复制 Executor 的代码。Executor 的 `e2b_ruling_numbers_stdout.txt` 只按字符串拿来比对。

**脚本与输出**（全部在 `/home/user/OpenMythos/metrix/e2b/audit/`）
- 共用模块 `da_e2b_r1_lib.py`：只被五个脚本 import，自身没有 stdout。
- `da_e2b_r1_a_basis.py`，输出 `da_e2b_r1_a_basis_stdout.txt`：R1
- `da_e2b_r1_b_triggers.py`，输出 `da_e2b_r1_b_triggers_stdout.txt`：R2
- `da_e2b_r1_c_compute.py`，输出 `da_e2b_r1_c_compute_stdout.txt`：R3
- `da_e2b_r1_d_replay.py`，输出 `da_e2b_r1_d_replay_stdout.txt`：R4
- `da_e2b_r1_e_sync.py`，输出 `da_e2b_r1_e_sync_stdout.txt`：R5
- 运行命令（在 /home/user/OpenMythos 下）：`python3 -I -B metrix/e2b/audit/da_e2b_r1_<x>.py > metrix/e2b/audit/da_e2b_r1_<x>_stdout.txt 2>&1`
- 五个脚本都已重跑一遍，输出与存档的 stdout 逐字节相同。
- 判定方式：`cmp` 行比较我算出的值与协议、JSON 或 Executor 的值；`[found]/[NOT FOUND]` 行检查用我的数字拼成的字符串是否逐字出现在协议、JSON 或 Executor 的 stdout 中。

## R1 原消息第 4 项（第 S 节、第 5.2 节；裁决第 2、3 项）：一致

stdout 末行是 `MISMATCHES: 0 / RESULT: PASS`。

**6 步上升与 T 的余量**
- SB2 相邻两次粗检之间（含 a_0 到第 6 步）的最大上升：
  - 阶段 1：0.1875 = 45/240，F-stage1-707 第 30 → 36 步（0.4083 → 0.5958）。
  - 阶段 2：0.3125 = 75/240，A-seq-707 第 24 → 30 步（0.1708 → 0.4833）。
  - 0.40 + 0.1875 = 0.5875，0.20 + 0.3125 = 0.5125，都 < 0.80。
- SB1 中两次检查相隔 12 步的最大上升：
  - 阶段 1 含 F 与 A：0.1708 = 41/240，A-seq 第 48 → 60 步。F 单独为 0.1250，第 24 → 36 步。F-replay 的阶段 1 与 F-seq 的阶段 1 检查值完全相同（True），只计一次。
  - 阶段 2：0.5125 = 123/240，A-seq 第 24 → 36 步。
  - 0.40 + 0.1708 = 0.5708 < 0.80。裁决第 2 项「≥ 0.80 则停」的条件不成立。

**逐步区与第一次 ≥ 0.80**
- Δ1：n 143，最大 13/240 = 0.0542。第 95 百分位为 0.0292，最近秩、线性插值、lower、higher、inclusive 五种定义结果相同。
- Δ3：n 125，最大 19/240 = 0.0792。
- SB2 中 7 个在逐步检查下第一次 ≥ 0.80 的值：0.8000–0.8208。
- 同一份数据上各阶段第一次 ≥ 0.80 的步数最大值：阶段 1 为 75（6 个运行：52、65、66、67、69、75），F-seq 48，A-seq 48，F-rep1 55，F-rep4 69，F-cons 12。
- 各 S_max 都 ≥ 其 2 倍。
- SB1 参考值：78、60、54、42、126；200 / 126 = 1.587，取 1.59。

**耗时、显存、遗忘量、a_0**
- SB2 检查耗时：
  - 粗检 76 次，平均 15.6657 秒，最大 16.4323 秒。
  - 目标批单独打分 152 次，平均 8.0780 秒，最大 15.0826 秒。
  - 另一批单独打分 3 次，平均 7.8562 秒，最大 7.9267 秒。
- 显存（max_memory_reserved）：
  - SB2 最大 47,861,202,944 字节，出现在 check_full 与 step_A，占设备总显存的 0.56。
  - 目标批单独打分 47,123,005,440 字节；另一批单独打分 32,071,745,536 字节。
  - SB1 A-seq 57,023,660,032 字节。
- 遗忘量：F-seq 在 SB1 为 0.2167、SB2 为 0.1750；A-seq 在 SB1 为 0.2458、SB2 为 0.4125。
- N 的 a_0 = 11/48 = 0.2292，到 0.80 需上升 0.5708。

**其它**
- 上面这些数在协议第 S、5.2、6.2、8、15、17 节，Non-claims，以及 ARM_SPACE 的 `acquisition_check` 与 `stages.*.S_max` 中逐字出现。
- 与 Executor stdout 第 1、2 部分一致。

## R2 原消息第 5 项（第 11.4 节，`stop_codes.trigger_estimates`）：一致

stdout 末行是 `MISMATCHES: 0 / RESULT: PASS`。

**触发条件**
- ST23：从 < T 起的一次 6 步上升须 ≥ 97/240 = 0.4042。
- ST26：须 ≥ 145/240 = 0.6042。

**实测中最接近的值**
- SB2 阶段 1 从 < T 起的 6 步上升：19 个，最大 0.1000（F-stage1-909 第 24 → 30 步），倍数 4.04。
- SB2 阶段 2：21 个，最大 0.3125，倍数 1.93。
- F-seq 自己：5 个，最大 0.1083，倍数 5.58。
- 12 步上升（中间的 6 步值没有记录）：
  - 阶段 1 最大 0.1958（E2 正式 F-stage1-101 第 24 → 36 步），倍数 2.06；SB1 A 为 0.1583。
  - SB1 F-seq 阶段 2 为 0.4542，倍数 1.33。
- NEVER：160 / 75 = 2.13，SB1 2.05；120 / 48 = 2.50，SB1 2.22。
- ST25：0.10 / 0.1750 = 0.57，n = 2。
- ST24：Z-101 3 次检查 × 480 问，最大差 0.0、0 不等；E2 试跑 Z 2 次检查、0 不等；v1b G0.8 三个 checkpoint 的 max_score_diff 都为 0.0。合计 8 次比较，0 次触发。

**上界**
- 1 − 0.05^(1/n)：n = 1、2、3、5、6 时为 0.95、0.78、0.63、0.45、0.39。
- 要得到 ≤ 0.05 的上界需要 n ≥ 59（n = 58 时为 0.0503，n = 59 时为 0.0495）。

协议第 11.4 节的表、ARM_SPACE 的 `trigger_estimates` 与 Executor stdout 第 5 部分逐字含上述各数。

## R3 原消息第 7 项（第 13、15 节，文件头，ST7、ST11，ARM_SPACE 的 `compute` 与 `gpu`）：不一致

stdout 末行是 `MISMATCHES: 5 / RESULT: FAIL`。

**一致的部分**
- U1 的计数：`{"A": 840, "F": 2160, "G": 1, "coarse": 9, "ev": 22, "fine": 2931, "load": 14, "rag_dev": 1, "rag_test": 1, "reload": 39, "save": 21, "test": 22}`。其中 fine = 2,910 次逐步检查 + 21 次另一批打分。对每个阶段都核对过，U1 是各种调度中最大的。
- 各段上限（小时）：0.254 / 1.289 / 0.962 / 1.515 / 1.169 / 0.548 / 2.231 / 0 / 1.120，合计 9.088。
- 两种检查各乘 1.15 时合计 10.081；预期值合计 4.004，计数也一致。
- 检查在上限中占 72.8%。
- 各阶段对上限的贡献：1.112、1.131、0.836、0.850、1.043、1.388、0.421。
- H：9.088 / 0.875 = 10.386，取 10.5；10.081 / 0.875 = 11.521，取 12.0。H = 12.0，ST11 界限 10.5。
- 实测常数下的余量 1.412 小时；使上限达到界限的检查耗时倍数 1.213（t_coarse 19.94 秒，t_fine 9.80 秒）。
- 新规则下 SB2 各运行的转逐步步与步数（30/75、30/67、30/65、24/52、30/48、30/48、30/55、36/69、0/12）与协议一致。
- P1：8.08 + 7.86 = 15.93 秒（比交错成批的平均多 1.7%，比 t_coarse 少 3.0%）；另一批打分共 169.6 秒 = 0.047 小时。
- 段 T：按常数 0.442 小时（TEST 代码路径按 1.26 × t_ev，与 E2 第 13 节相同）；按 E2 试跑实测 1,082.1 秒 + 35 × t_fine 为 0.379 小时。
- 磁盘：25 × 6.88 = 172.0 GB，建议 250 GB。
- κ = 214284 / 77648 = 2.759685，与 E2 相同。

**不一致 1：ARM_SPACE.json 中三个耗时常数与出处记录不符**

| 常数 | 出处记录 | 按 JSON 的位数取整 | JSON 中的值 |
|---|---|---|---|
| t_F | 0.2104618424751894 | 0.21046184 | 0.21046235 |
| t_A | 0.3533644901564051 | 0.35336449 | 0.35336377 |
| t_coarse | 16.432252011960372 | 16.43225 | 16.43229 |

- 出处：t_F、t_A 取自 `metrix/e2/results/preflight_record.json` 的 `preflight.measured_seconds`；t_coarse 是 `sb2_result.json` 中粗检耗时的最大值。
- E2B_CHANGES.md 第 3 部分 `compute` 的新值里也是这三个数。
- 用 grep 看到它们是 `e2b_protocol_apply.py` 第 593 行手写的常量。
- 协议第 13 节写的 4 位小数（0.2105、0.3534、16.4323）与记录一致。
- 改用 JSON 的常数重算，上限仍是 9.0878 / 10.0805 小时，3 位小数下没有任何小时数变化。
- 附带一点：t_fine = 8.078 只在 3 位小数下等于记录；按邻近常数用的 5 位小数应为 8.07804。我把它算作一致，只记为注意事项。

**不一致 2：余量写成 0.420，实际是 0.419**
- 我的重算：0.875 × H − 两种检查各乘 1.15 时的上限 = 10.5 − 10.080536 = 0.419464 小时（1,510 秒），3 位小数为 0.419。
- Executor 的 stdout 写的是 0.4195 小时（1510 秒），这个数是对的。
- 协议第 13 节写「= 10.500 − 10.081 = 0.420 小时(1,510 秒)」，这个算式本身也不成立：10.500 − 10.081 = 0.419。
- 协议第 15 节写「余量 0.420 小时」。
- ARM_SPACE 的 `compute.margin_hours.checks_x_1_15` 是 0.42。
- E2B_CHANGES.md 中第 1.44、1.46 项与第 3 部分照录了这些数。
- 原因是先取到 0.4195、再取到 0.420 的两次舍入。

## R4 新规则下的重放：一致

stdout 末行是 `MISMATCHES: 0 / RESULT: PASS`。重放用我自己按第 6.2、6.3 节写的规则，T 用精确有理数。

**SB2 的 7 个逐步运行**
- 新规则下的 s* 与停止值全部等于 SB2 的记录：75/0.8125、12/0.8083、69/0.8000、55/0.8125、67/0.8000、52/0.8208、65/0.8042。
- 转逐步的位置：
  - F-stage1-707、808、909 与 F-rep1：第 5 次粗检（第 30 步）。
  - A-stage1：第 4 次粗检（第 24 步）。
  - F-rep4：第 6 次粗检（第 36 步）。
  - F-cons：a_0 = 0.6375 ≥ T，从第 1 步起逐步。

**F-seq-707 与 A-seq-707**
- 都在第 5 次粗检（第 30 步）转入逐步，从第 31 步起逐步检查。
- 它们的 s* 不在记录中，不作等值断言。

**E2 正式 F-stage1-101 与 F-stage1-202**
- 两者都在第 30 或 36 步转入逐步（第 30 步没有记录）。
- 101：s* ∈ {64, 65, 66}。
- 202：s* ∈ {67, 68, 69}，状态 REACHED，停止值在 [0.80, 0.8708] 内。
- 与协议第 11.4 节和 Executor stdout 第 4 部分一致。

## R5 同步与格式：一致

stdout 末行是 `MISMATCHES: 0 / RESULT: PASS`。
- **协议的改动清单完整**：E2B_CHANGES.md 第 1 部分共 48 处，每处原句在 E2 冻结协议中恰好出现 1 次，互不重叠，新条文都出现在 E2B 协议中。把第 1 部分与第 2 部分（22 行改名）依次作用于 E2 冻结协议，得到的文本与 E2B 协议逐字节相同，因此没有遗漏的改动。
- **JSON 的改动清单完整**：第 3 部分共 69 项，原值与新值分别等于 E2 冻结文件与 E2B 文件中的值（69/69），没有未列出的字段改动。
- **三个 manifest**：DATA、SPLIT、DAMAGE 除 protocol、version、status、frozen、origin 之外与 E2 冻结文件逐字段相同，键的顺序相同。sha256 形式的字符串集合相同（分别为 17、3、6 个）。
- **序列化格式**：E2 冻结版与 E2B 的四个 JSON 都满足「文件字节 = `json.dumps(obj, indent=1, ensure_ascii=False)` + 末尾换行」。
- **第 4 部分的清单**：4.1 共 72 行、4.2 共 170 行，标的「改 / 不改 / 删除 / 新加」与文件实际情况全部相符。
- **协议、JSON、E2B_CHANGES 三者之间**：R1–R4 的数字彼此一致。唯一的例外是 R3 的两处，这两处在协议、JSON、E2B_CHANGES 中写法相同，但与重算值不符。

## 注意事项（不是不一致；原文见各 stdout 的 NOTES 段）

1. **F-stage1-202 的 s* ∈ {67, 68, 69} 带一个前提。**
   - 前提是：没有记录的步若夹在两个 < 0.80 的记录值之间，就视为 < 0.80。Executor stdout 第 4 部分写明了这一点，协议第 11.4 节没有写。
   - 只用 SB2 实测的单步变化幅度来约束没有记录的步：用第一次 ≥ 0.80 之前的幅度（+13 / −3），能 ≥ 0.80 的步只有 67、68，在集合内；用整个逐步区的幅度（+13 / −10），第 42、65 步也不能排除。
   - REACHED 这个结论不依赖这个前提。
2. **SB2 七个运行的等值也带同一个前提。** 只按第一次 ≥ 0.80 之前的单步幅度约束，F-rep1-707 的第 51–53 步、F-stage1-808 的第 62–65 步不能排除更早越过 0.80。记录本身无法判定。
3. **F-seq-707 与 A-seq-707 的 s* 范围。** 按同一前提，s* 在第 43–48 步；协议第 11.4 节 ST25 一行与 Executor 写的是更宽的 31–48。两者一致，只是范围较宽。
4. **SB1 阶段 2 的 12 步上升。** Executor stdout 列 SB1 阶段 2 时从第 12 步起，没有列 a_0 → 第 12 步（−0.0125、−0.0125、+0.0375）。不影响最大值。
5. **4.2 清单没有点名部分路径字段。** 共 13 个：`compute.script`、`compute.stdout` 与 `reported_values.*.file`。4.2 是按关键词列出的，这些字段在第 3 部分里有，也不属于检查类。

## 运行后的 `git status --short` 原始输出

```
A  metrix/e2b/ARM_SPACE.json
A  metrix/e2b/DAMAGE_MANIFEST.json
A  metrix/e2b/DATA_MANIFEST.json
A  metrix/e2b/METRIX_E2B_PROTOCOL.md
A  metrix/e2b/SPLIT_MANIFEST.json
A  metrix/e2b/audit/e2b_protocol_apply.py
A  metrix/e2b/audit/e2b_protocol_apply_stdout.txt
A  metrix/e2b/audit/e2b_ruling_numbers.py
A  metrix/e2b/audit/e2b_ruling_numbers_stdout.txt
A  metrix/e2b/reports/E2B_CHANGES.md
?? metrix/e2b/audit/da_e2b_r1_a_basis.py
?? metrix/e2b/audit/da_e2b_r1_a_basis_stdout.txt
?? metrix/e2b/audit/da_e2b_r1_b_triggers.py
?? metrix/e2b/audit/da_e2b_r1_b_triggers_stdout.txt
?? metrix/e2b/audit/da_e2b_r1_c_compute.py
?? metrix/e2b/audit/da_e2b_r1_c_compute_stdout.txt
?? metrix/e2b/audit/da_e2b_r1_d_replay.py
?? metrix/e2b/audit/da_e2b_r1_d_replay_stdout.txt
?? metrix/e2b/audit/da_e2b_r1_e_sync.py
?? metrix/e2b/audit/da_e2b_r1_e_sync_stdout.txt
?? metrix/e2b/audit/da_e2b_r1_lib.py
?? metrix/e2b/reviews/
```

- 「A」各行和 `metrix/e2b/reviews/` 在我开始前就已存在，是 Executor 暂存的文件和审查目录。
- 我只新增了 `metrix/e2b/audit/da_e2b_r1_*`；运行时加了 `-B`，没有写 pycache。
- 索引没有变化，审查对象的树仍是 2195256d…。

## BLOCK 条目

1. **ARM_SPACE.json 的耗时常数与出处记录不符。**
   - 位置：`compute.constants_seconds` 的 t_F 0.21046235、t_A 0.35336377、t_coarse 16.43229，E2B_CHANGES.md 第 3 部分照录。
   - 出处记录按同样位数取整应为 0.21046184、0.35336449、16.43225。
   - 类别：只属于「文字与数字不一致」（也是 JSON 与出处、与协议之间的同步问题）。不改变任何规则；H 和其它算出的数不变。
2. **余量写成 0.420，实际是 0.419。**
   - 位置：协议第 13 节「10.500 − 10.081 = 0.420 小时」，第 15 节「余量 0.420 小时」，ARM_SPACE 的 `compute.margin_hours.checks_x_1_15` = 0.42，E2B_CHANGES.md 照录。
   - 重算值为 0.419464 小时，即 0.419（1,510 秒）。
   - 类别：只属于「文字与数字不一致」。不改变任何规则，H 仍是 12.0。

结论：BLOCK