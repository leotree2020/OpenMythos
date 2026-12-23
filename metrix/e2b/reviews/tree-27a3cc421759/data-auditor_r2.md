# data-auditor 第 2 轮：E2B 暂存树 27a3cc4217594ccb4dfd0d84d82f2253628ce167

我先读了仓库中的 `.claude/agents/data-auditor.md`，按它执行。调用文字指定的写入目录是 `metrix/e2b/audit/`，本轮只在这个目录下写了 `da_e2b_r2_*` 文件。

## 运行环境与范围

- 运行环境：Claude Code 远程云容器，主机名 `vm`，只有 CPU，Python 3.13.18，只用标准库。
- 没有加载 tokenizer 和模型权重，没有联网。
- 没有生成或读取任何 TEST。v1b 方面只读了 `gate0_record.json` 的 `values.G0.8`，作为 ST24 的样本，与第 1 轮相同。
- 每个脚本运行时都核对了两条命令，返回码都是 0：
  - `git diff-index --cached --quiet 27a3cc42…`
  - `git diff-files --quiet`
  
  所以被跟踪文件的工作区、索引与审查对象的树三者相同。
- 没有 import、调用或复制 Executor 的代码。`e2b_ruling_numbers_stdout.txt` 只按字符串拿来比对。`e2b_protocol_apply.py` 只在 R7 中按文本读取它的 diff，用来划定改动范围。
- 复用的只有我自己第 1 轮的脚本：先复制成 `da_e2b_r2_*`，改了审查对象的树，再加了本轮的检查。
- 判定方式：
  - `cmp` 行比较我算出的值与文件中的值；
  - `[found]/[NOT FOUND]` 行检查用我的数字拼成的字符串是否逐字出现在文件中；
  - 每个 stdout 末尾是 `MISMATCHES: n / RESULT`。

## 脚本与 stdout

全部在 `/home/user/OpenMythos/metrix/e2b/audit/` 下。

- 共用模块：`da_e2b_r2_lib.py`，自身没有 stdout。
- 各脚本与结果：

| 项 | 脚本 | stdout | 结果 |
|---|---|---|---|
| R1 | `da_e2b_r2_a_basis.py` | `da_e2b_r2_a_basis_stdout.txt` | MISMATCHES 0 |
| R2 | `da_e2b_r2_b_triggers.py` | `da_e2b_r2_b_triggers_stdout.txt` | MISMATCHES 0 |
| R3 | `da_e2b_r2_c_compute.py` | `da_e2b_r2_c_compute_stdout.txt` | MISMATCHES 0 |
| R4 | `da_e2b_r2_d_replay.py` | `da_e2b_r2_d_replay_stdout.txt` | MISMATCHES 0 |
| R5 | `da_e2b_r2_e_sync.py` | `da_e2b_r2_e_sync_stdout.txt` | MISMATCHES 0 |
| R6 | `da_e2b_r2_f_fixes.py` | `da_e2b_r2_f_fixes_stdout.txt` | MISMATCHES 0 |
| R7 | `da_e2b_r2_g_scope.py` | `da_e2b_r2_g_scope_stdout.txt` | MISMATCHES 2，RESULT: FAIL |

- 运行命令（在 /home/user/OpenMythos 下）：`python3 -I -B metrix/e2b/audit/da_e2b_r2_<x>.py > metrix/e2b/audit/da_e2b_r2_<x>_stdout.txt 2>&1`
- 七个脚本都重跑了一遍，输出与存档的 stdout 逐字节相同（cmp）。
- 加了 `-B`，没有写 pycache。

## R1–R5（在新树上重做第 1 轮）

**R1 第 4 项（第 S、5.2 节）：一致。**
与第 1 轮的 stdout 相比，只有标题与树的哈希两行不同。各数字照旧：
- 6 步粗检最大上升：0.1875（45/240）、0.3125（75/240）。
- SB1 的 12 步最大上升：0.1708、0.5125。0.40 + 0.1708 = 0.5708 < 0.80。
- Δ1：n 143，最大 13/240，第 95 百分位 0.0292。Δ3 最大 19/240。
- SB2 逐步检查下第一次 ≥ 0.80 的值：0.8000–0.8208。
- 第一次到 0.80 的步数最大值：75、48、48、55、69、12。SB1 参考值：78、60、54、42、126。200 / 126 = 1.587。
- 检查耗时、显存、遗忘量、a_0 = 11/48，都与第 1 轮相同。

**R2 第 5 项（第 11.4 节，`trigger_estimates`）：一致。**
- 原有各数照旧：97/240、145/240，倍数 4.04、2.06、2.13、2.05、1.93、5.58、1.33、2.50、2.22、0.57，n ≥ 59，ST24 共 8 次比较。
- 本轮另核对了改写后的 ST24 一行，见 stdout「round 2」一节：
  - 前三格未变，第一句「样本 8 次比较,0 次触发…」保留。
  - 旧说法在协议中出现 0 次。
  - 新说法的各点都与协议条文相符：
    - 段 T 中 Z 只在第 6、12 步粗检；
    - F 阶段 1 训练 12 步，在第 6、12 步做粗检（两批各一组），只在第 7–11 步强制逐步检查；
    - 第 6.1 节写明终点检查 = s* 的逐步检查 + 另一批的打分；
    - 段 T 与预检的文字中都没有「另一批」；
    - 段 2 先跑阶段 1 再跑 Z（ST24）。
  - E2 试跑记录：Z 在第 [6, 12] 步比较，trial-F-stage1 在 [6, 12] 步检查，共训练 12 步。
  - `ARM_SPACE.trigger_estimates.ST24` 本来就没有那句过强的说法，不需要同步。

**R3 第 7 项（第 13、15 节，`compute`、`gpu`）：一致。**
- 第 1 轮的 5 处 MISMATCH 都已消失，见下面 R6。
- U1 计数、各段上限 9.088 / 10.081、预期 4.004、H = 12.0、ST11 界限 10.5、余量 0.419（1,510 秒）、实测余量 1.412、倍数 1.213、试跑 0.442 / 0.379、磁盘 25 个 / 250 GB，都一致。

**R4 新规则重放：一致。**
- SB2 的 7 个运行，s* 与停止值都等于记录。
- F-seq-707 与 A-seq-707 都在第 30 步转逐步。
- F-stage1-202：REACHED，s* ∈ {67, 68, 69}。F-stage1-101：s* ∈ {64, 65, 66}。
- 第 1 轮注意事项 1–3（「没有记录的步夹在两个 < 0.80 的记录值之间时视为 < 0.80」这一前提）照旧列在 NOTES，Executor 已登记。

**R5 同步与格式：一致。**
- 第 1 部分 48 处、第 2 部分 22 行依次作用于 E2 冻结协议，得到的文本与 E2B 协议逐字节相同。
- 第 3 部分 69 项的原值、新值与文件一致，没有漏列。
- 三个 manifest 除五个元数据字段外，与 E2 冻结文件相同。
- 四个 JSON 的序列化格式相同（indent 1、ensure_ascii False、末尾换行）。
- 4.1 共 76 行、4.2 共 179 行，所标的改或不改与文件一致。注意：R5 只核对已列出的行，不查漏列。漏列由 R7 第 e 节查。

## R6 第 1 轮两条 BLOCK 是否已修对：一致

见 `da_e2b_r2_f_fixes_stdout.txt`。

**1. `compute.constants_seconds`：9 个常数（含 t_fine）按 JSON 的位数取整后，都等于出处记录。**

| 常数 | 第 2 轮的值 | 第 1 轮的值 | 出处 |
|---|---|---|---|
| t_F | 0.21046184 | 0.21046235 | 预检记录 0.2104618424… |
| t_A | 0.35336449 | 0.35336377 | 预检记录 |
| t_coarse | 16.43225 | 16.43229 | SB2 76 次粗检的最大值 |
| t_fine | 8.07804 | 8.078 | SB2 152 次的平均值 |

- t_ev、t_load、t_save、t_reload、G 原来就一致。
- 两轮之间只改了这 4 个常数。
- 协议第 13 节的 4 位小数（16.4323、8.0780、0.2105…）与记录一致。
- E2B_CHANGES.md 第 3 部分 `compute` 的新值与 ARM_SPACE 相同。
- 第 1 轮的这几个数值在 E2B 的 6 个文件中出现 0 次。

**2. 余量。**
- 精确值 0.4194637942886139 小时（1510.1 秒），3 位小数为 0.419。
- 「10.500 − 10.081 = 0.419」用 Decimal 验算成立。
- 以下各处都逐字出现：
  - 协议第 13 节：「= 10.500 − 10.081 = 0.419 小时(1,510 秒)」
  - 协议第 15 节：「余量 0.419 小时」
  - E2B_CHANGES.md 第 1.44、1.46 处的新条文，以及第 3 部分的 `margin_hours`
- `ARM_SPACE.json: compute.margin_hours.checks_x_1_15` = 0.419，measured 仍为 1.412。
- E2B 的 6 个文件中「0.420」出现 0 次。协议中「余量 … 小时」的数字只有 0.419。

**3. 其它算出的数不变。**
- ARM_SPACE 两轮之间只差 5 个叶子：4 个常数 + `checks_x_1_15`。
- upper / expected / trial 各小时数、倍数、计数、H_rule、gpu 块、三个 manifest、Executor 的 stdout，两轮逐字节或逐字段相同。
- 协议只改了 3 行：
  - 第 364 行：ST24 一行，最后一格不含小时数；
  - 第 409、422 行：只有 0.420 → 0.419。
- 分别用记录值、第 1 轮 JSON 的常数、第 2 轮 JSON 的常数重算全部 40 个数字，按写出的位数全部相同，也都等于 ARM_SPACE 中的值。

## R7 改动范围与 E2B_CHANGES.md：前四节一致，第 e 节不一致

见 `da_e2b_r2_g_scope_stdout.txt`。

**a. diff 与改动的文件：一致。**
- `review_input_r1_to_r2.diff` 与 `git diff 2195256d 27a3cc42` 逐字节相同（52,728 字节）。
- 改动的文件只有 4 个：ARM_SPACE.json、协议、`e2b_protocol_apply.py`、E2B_CHANGES.md。
- `review_input_e2_to_e2b.diff` 的 5 个 index 行，与 E2 冻结提交和第 2 轮树中的 blob 相符。
- `e2b_protocol_apply_stdout.txt`、`e2b_ruling_numbers.py` 及其 stdout 两轮相同。

**b. 每处改动都属于 R1_HANDLING「已修」所列内容：一致（没有超出的改动）。**
- 协议：BLOCK 2 两处，MAJOR-2 一处。
- ARM_SPACE：BLOCK 1 四处，BLOCK 2 一处。
- E2B_CHANGES.md 中的改动都属于以下几类：
  - 上述各处的镜像；
  - 4.1 引言中「10 行 → 14 行」；
  - 4.1 新增的 242、316、380、381 四行；
  - 4.2 的引言句与 9 行新增字段。
- 生成器的 11 个改动块，分别对应 MAJOR-2、BLOCK 1、BLOCK 2、MAJOR-1。

**c. 第 1–3 部分：一致。**
- 第 1 部分仍为 48 处。两轮之间只有 1.40、1.44、1.46 三处的新条文变了，标题与原句都未变。
- 第 2 部分两轮相同。
- 第 3 部分 69 项中，只有 `ARM_SPACE.json compute` 变了。
- 依次作用于 E2 冻结协议后得到 E2B 协议：True。第 3 部分的原值与新值相符，没有漏列。

**d. 第 4 部分新增的行与字段：一致。**
- 第 1 轮的行全部保留，没有被改动。
- 4.1 新增 242、316、380、381：
  - 原文摘录、节号、类别与 E2 协议相符；
  - 242、380、381 标「改」，括号中点名的第 1 部分改动确实覆盖该行；
  - 316 标「不改」，该行原样出现在 E2B 中；
  - 理由所依据的事实成立：第 9 节加入了「第 3 条」，第 7 节的 E1 已改，E1 覆盖逐步检查。
- 4.2 新增 9 行：标「不改」与 E2、E2B 中的值相同。`compute.disk` 正好 4 个子字段。`evaluation.when` 的文字覆盖了所有 a ≥ 0.80 的停止处。ST20 一行的理由「sharing.E1 已改」成立，第 3 部分已列出。
- 引言写的「14 行」「6 个字段」与表中计数相同。
- 另外核对了全部 4.1「改」行：括号中点名的改动都覆盖该行。

**e. 第 4 部分是否漏列（原消息 B 第 1 项「第 8 项的清单有无遗漏」）：不一致，2 处 MISMATCH。**
第 1 轮我只核对了已列出的行所标的改或不改，没有查漏列。本轮补查，发现以下缺项。

1. **4.1 缺 E2 协议第 193 行「### 6.2 检查间隔」。**
   - 这一行的文字就是类别名「检查间隔」。它被第 1.23 处改动替换。
   - 同一节的标题第 187、189 行在表中，这一行不在。
   - 原因：生成器「间隔」一类的关键词中没有「间隔」两字本身。
2. **4.1 缺 E2 第 13 节估算表的表头与 9 个分段行（第 365、367–375 行）。**
   - 同一张表的「合计」行（第 376 行）已列出。
   - 4.2 中对应的 `compute.upper_hours.*`、`expected_hours.*` 分段字段也都已列出，所以协议一侧的列法与 JSON 一侧不一致。
   - 这些行由第 1.44 处整节替换覆盖。
3. **4.1 缺 E2 第 S 节中读另一批检查值的两行（第 24、25 行）。**
   - 第 24 行：「F-seq 阶段 2 首次到达时 Acq1 由 0.8208 降到 0.6042」。
   - 第 25 行：「阶段 1 终点的 Acq2」。
   - 两行都属于 4 引言自己写明的类别「读另一批的检查值」，由第 1.7 处整节替换覆盖。
4. **4.2 缺 `ARM_SPACE.json: acquisition_check.fine_threshold` 这个字段本身。**
   - 它在 E2 冻结文件中的值是 "1/2 (stage 1 only)"，即 E2 的转逐步门槛。
   - 在 E2B 中改为 {"stage1": "2/5", "stage2": "1/5", "stage3": "1/5"}，第 3 部分已列出这一改动。
   - 4.2 只把三个子字段标为「新加」，没有一行把 E2 的这个门槛标为「改」。
   - 原因：字段从单值变成字典时，生成器只遍历新的子字段。
   - 我第 1 轮 R5 的完整性检查把列出了子路径也算作已列出，所以当时没有查出。

上述各处在协议与 JSON 中的条文本身都是对的。第 1、3 部分已经包含这些改动，只是第 4 部分的清单没有列出这些行。

## 注意事项（不是不一致）

1. **4.2 中没有 `stop_codes.trigger_estimates.rules_unchanged`。** 它是 E2B 新加的一句话（规则不因这些估算而改），不属于清单的类别。
2. **路径字段的个数更正为 14 个。** 第 1 轮我写「共 13 个」，实际是 14 个：`compute.script`、`compute.stdout` 与 `reported_values.0–11.file`；第 1 轮的 stdout 列的也是 14 个。它们是文件路径，与检查无关。
3. **R4 的前提照旧。** 第 1 轮注意事项 1–3 关于「没有记录的步视为 < 0.80」的前提不变，Executor 已登记。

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
?? metrix/e2b/audit/da_e2b_r2_a_basis.py
?? metrix/e2b/audit/da_e2b_r2_a_basis_stdout.txt
?? metrix/e2b/audit/da_e2b_r2_b_triggers.py
?? metrix/e2b/audit/da_e2b_r2_b_triggers_stdout.txt
?? metrix/e2b/audit/da_e2b_r2_c_compute.py
?? metrix/e2b/audit/da_e2b_r2_c_compute_stdout.txt
?? metrix/e2b/audit/da_e2b_r2_d_replay.py
?? metrix/e2b/audit/da_e2b_r2_d_replay_stdout.txt
?? metrix/e2b/audit/da_e2b_r2_e_sync.py
?? metrix/e2b/audit/da_e2b_r2_e_sync_stdout.txt
?? metrix/e2b/audit/da_e2b_r2_f_fixes.py
?? metrix/e2b/audit/da_e2b_r2_f_fixes_stdout.txt
?? metrix/e2b/audit/da_e2b_r2_g_scope.py
?? metrix/e2b/audit/da_e2b_r2_g_scope_stdout.txt
?? metrix/e2b/audit/da_e2b_r2_lib.py
?? metrix/e2b/reviews/
```

- 「A」各行、`metrix/e2b/reviews/` 与 `da_e2b_r1_*` 在我开始前就已存在。
- 我只新增了 `metrix/e2b/audit/da_e2b_r2_*`。
- `git write-tree` 仍为 27a3cc4217594ccb4dfd0d84d82f2253628ce167，`git diff-files` 的返回码为 0。

## BLOCK 条目

1. **E2B_CHANGES.md 4.1 漏列 E2 协议 13 行。**
   - 第 193 行（第 6.2 节标题「检查间隔」，由 1.23 改）。
   - 第 365、367–375 行（第 13 节估算表的表头与分段行，由 1.44 改；合计行 376 已列出）。
   - 第 24、25 行（第 S 节中读另一批检查值的两行，由 1.7 改）。
   - 这些行都应标「改」，并注明所属的第 1 部分改动。
   - 类别：只属于「清单缺项」。不改变任何规则与数值。
2. **E2B_CHANGES.md 4.2 漏列 `ARM_SPACE.json: acquisition_check.fine_threshold` 本身。**
   - E2 的值是 "1/2 (stage 1 only)"，在 E2B 中改为按阶段的字典。
   - 表中只把三个子字段标为「新加」。
   - 应加一行，标「改」。
   - 类别：只属于「清单缺项」。不改变任何规则与数值；第 3 部分已列出这处改动。

第 1 轮的两条 BLOCK（耗时常数、余量 0.419）已修对。以上两条都是新发现的清单缺项，没有规则、数值或文字与数字不一致的问题。

结论：BLOCK