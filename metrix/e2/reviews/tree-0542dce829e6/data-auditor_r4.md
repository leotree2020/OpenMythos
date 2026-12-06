## data-auditor：E2 第 3 轮 BLOCK 的确认轮（第 4 轮），暂存树 0542dce829e6986331e030f4dd09073a2c5f7b0a

**结论：PASS。** C1–C4 四项都一致。我第 3 轮提出的两条都已修正。修正只动了 `ARM_SPACE.json` 的 `reported_values`，以及协议第 17 节的 1 行记录，没有改变任何规则或数值。

### 运行环境与限制
- 环境：Claude Code 远程云容器（主机名 `vm`），只用 CPU；`/usr/bin/env python3` 为 3.13.18，只用标准库。没有加载模型或 tokenizer。
- 这一轮没有打开任何 TEST 数据：
  - 没有打开 `eval_sets.jsonl`、MMLU parquet。
  - 没有打开 v1b 的 `test_details/`、`st10_record.json`、`test_evaluation_result.json`。
  - 列 v1b 两份实验记录时，用的是 `git ls-tree --name-only HEAD metrix/e1-v1b/results/`，只看了文件名，没有读内容。这条命令也列出了 `test_details`、`st10_record.json`、`test_evaluation_result.json` 的文件名。
- 三个脚本都是新写的，没有 import、调用或复制 Executor 的代码。
  - `e2_b2_fix.py` 我只在 diff 中作为文本读过，没有运行。
  - 需求表是从我自己的 `da_rv3_r3_report_list.py` 重新输入的。
- `make_protocol_frozen.py` 的工作区改动和 `metrix/e2/src/` 不在被审查的树中，我没有打开。
- 会话临时目录里，我用 `git show` 重写了 `/tmp/claude-0/s/126974184287/scratchpad/v1b.md` 和 `/tmp/claude-0/s/126974184287/scratchpad/v1.md`（内容与冻结提交相同，在仓库外）。

### 命令与产物
命令（工作目录为会话临时目录）：`/usr/bin/env python3 -I -B /home/user/OpenMythos/metrix/e2/audit/da_rv4_<名>.py > …/da_rv4_<名>_stdout.txt`。三个脚本的退出码都是 0，stdout 中 MISMATCH 都是 0 处。

| 脚本 | sha256 | stdout | sha256 |
|---|---|---|---|
| /home/user/OpenMythos/metrix/e2/audit/da_rv4_c1c4_fields.py | 33970ad9… | da_rv4_c1c4_fields_stdout.txt（321 行） | ec97134f… |
| /home/user/OpenMythos/metrix/e2/audit/da_rv4_c2_scope.py | fba515a1… | da_rv4_c2_scope_stdout.txt（151 行） | 48c2db06… |
| /home/user/OpenMythos/metrix/e2/audit/da_rv4_c3_row.py | 95f66b8b… | da_rv4_c3_row_stdout.txt（62 行） | ef3503b6… |

---

### C1 两条是否都已修正：一致（c1c4 stdout C1.0–C1.3）

**第 1 条：两份实验记录一项**
- 新增项 `[11]`：value 为 `"experiment records (Pilot section 10 template; v1b protocol 14, kept by protocol 14), two: steps 1-9 (before TEST) and steps 10-12 (protocol 12 TEST step 12)"`，file 为 `metrix/e2/results/experiment_record_*.json`，field 为 `template`。
- 与依据逐条相符：
  - v1b 第 14 节原文：「实验记录模板:沿用 Pilot 第 10 节(字段不可减);写两份:第 1–9 步一份(TEST 之前),第 10–12 步一份。」
  - v1b 第 10 节第 12 步：「写两份实验记录」。
  - E2 第 14 节沿用 v1b 第 14 节；E2 第 12 节：「第 12 步 实验记录;第 13 步 终止前核对」。
  - Pilot 协议（87a244db）第 10 节标题为「Experiment Record Template」。
- 与 v1b `TARGET_SPACE.json` 的 `[14]` 对照：
  - file 等于 v1b 的 file 把 `metrix/e1-v1b/` 换成 `metrix/e2/`；field 都是 `template`。
  - v1b 实际入库的两份记录名为 `experiment_record_steps1-9_…json`、`experiment_record_steps10-12_…json`，符合同一个 glob，两份的分法与 E2 写法一致。
- 第 3 轮需求表 44 条在新树上重跑：`requirements satisfied (44, 44)`；第 3 轮缺的 `v1b14.experiment-records` 现在为 ok。

**第 2 条：每一项都写明 field**
- 结果：`items without 'field' []`；12 项的键都是 (value, file, field)，顺序也是这样。
- 覆盖的查法：
  - 把每项 value 切成片段，拼回去与原文逐字节相等（12/12）。
  - 给每个值片段指定一个 field 名，再查它是否在该项的 field 中；全部在：`every value segment … has its field in the item's field True`。
- 下面这些分配是我的推断（stdout 中标为 inferred，并写了理由）：
  - `[5]`：q0 归 checks；s\*、status、终点 state_sha256 归 stop。
  - `[7]`：V1-I35 归 test_load。
  - `[1]`：general_dev sha256 归 files。
- 有一个 field 名没有对应任何列出的值：`[8]` 的 `summaries`。这是允许的。
- 与 v1b 相比，写法相同（小写标识符，逗号分隔；`whole file`；`template`；`result`），每项给的名字数相同或更多：

| E2 项 | v1b 项 | field 名数（E2 / v1b） |
|---|---|---|
| [0] | [0] | 5 / 3 |
| [1] | [1] | 5 / 3 |
| [5] | [6] | 7 / 4 |
| [7] | [11] | 6 / 3 |
| [8] | [12] | 15 / 7 |

- `[6]` 有 6 个名字，v1b 对应的 `[10]` 有 10 个。但 v1b 的 `[10]` 含 L、iso、d2c 等 E2 没有的内容。
- `[0]` 有两个文件，E2 按文件分别写了字段，比 v1b 的写法更具体。
- 对照：v1b 的 `[6]` 中「configuration and seed」「finite flags」也没有同名的 field。

**与 Executor 一致**：`e2_b2_fix_stdout.txt` 列出的 11 个 field 与第 12 项，和我在新树中读到的逐字相同。

### C2 修正的范围：一致（c2 stdout）

**被审查的树**
- `git write-tree` = 0542dce…；被跟踪文件中只有 `make_protocol_frozen.py` 的工作区与 index 不同。
- 2cb3988e → 0542dce 的改动文件共 23 个：5 个修正文件、我的 8 个 da_rv3 文件、10 个第 3 轮审查记录；`extra: [] missing: []`。
- 我的 8 个 da_rv3 文件的 sha256 前 8 位与我第 3 轮报告中的相同。`data-auditor_r3.md` 的 sha256 为 8562bf18…，等于提取记录中的值。

**协议**
- 只有一个改动：`non-equal opcodes: [('insert', 421, 421, 421, 422)]`。
- 插入的是第 422 行，在第 17 节内，为倒数第二行；其后是原来的「冻结」一行，逐字节不变。
- 旧文件插入这一行后，与新文件逐字节相同。

**ARM_SPACE.json**
- 新旧两版都满足：`dump(indent=1, ensure_ascii=False)+'\n'` 与原始字节相同；没有 `\u` 转义；以 `}\n` 结尾。
- 顶层键序不变；`reported_values` 以外的 304 个叶子，路径、顺序、类型、值都相同。
- `[0]`–`[10]` 的 value 和 file 不变，键由 (value, file) 变为 (value, file, field)。
- 旧版中没有被删除或被改动的叶子。新增的叶子正好是 11 个 field 加上 `[11]` 的 3 个叶子。

**其余三个 JSON**：blob 相同。

**REVISION_CHANGES.md**
- 旧文件是新文件的字节前缀，所以第 1–4 部分没有改动。
- 第 5 部分：
  - 5.1 的代码块等于实际插入的那一行。
  - 5.2–5.12 写「原值:(没有这个键)」，旧版确实没有这个键；新值等于新叶子的 `json.dumps`。
  - 5.13 写「(没有这一项;列表为 11 项)」，旧版确实是 11 项；新值等于 `json.dumps([11])`。
  - 条目集合等于实际差异；共 13 条，与标题的「JSON 12 处,协议 1 处」相符。

**review_input_r3_to_fix.diff**：等于 `git diff 2cb3988e 0542dce --` 这 5 个路径（24465 字节，sha256 a6e6542f…）。

**没有改变规则与数值**
- 新文本中的数字只有 `1-9`、`10`、`10-12`、`12`、`14`，都是节号或步号。
- 含数字的标识符是名字，不是数值：E1、d1_\*、e2、f_rep1_groups、v1b\*。

**与 Executor 一致**：Executor 的 stdout 写「(line 422)」「json leaves: 12 (11 field keys + 1 item)」「protocol rows inserted: 1」，与我复算的结果相同。

### C3 第 17 节新插入的一行：一致（c3 stdout）

**表格结构**
- 这一行有 6 栏。两个「同上」都指向「e2(补充修订)」一行：时间为 2026-12-06 07:45:42 UTC，等于裁决消息的收到时间；提交为「冻结提交(完整 hash 见 `PROTOCOL_FROZEN`)」。

**各栏的说法逐条对照来源，都成立**
- 「data-auditor 第 3 轮的结论为 BLOCK」：我第 3 轮原文的标题与末行与此相符。
- 「两条都只是报告清单缺项(不改变任何规则与数值)」：我末行两条都含「报告清单缺项」，并写明「两条都不改变任何规则与数值」。
- 「按后一记录 B 部分第 2 项…由 data-auditor 确认 1 轮」：
  - 裁决 B 第 2 项原文在库。
  - 状态行与 approval_record 中，两份记录的先后都是 REVISION_FREEZE_IMPL 在前、STOP1_RULING 在后，所以「后一记录」指 STOP1_RULING。
- 第 1 项（`results/experiment_record_*.json`；引文「实验记录模板」「写两份」；第 12 节 TEST 第 12 步）与 v1b 第 14 节、E2 第 12、14 节以及 JSON 实际值相符。
- 第 2 项的引文在 v1b 第 14 节中存在；新树中每一项都有 field，旧树中一项都没有。
- 第 5 部分存在。

**节、条文与原因栏**
- 「节」一栏写「本节;`ARM_SPACE.json`(`reported_values`)」，与实际改动相符：JSON 只改了顶层的 `reported_values`，其余三个文件不变，条文没有改。
- 「原因」一栏的两个路径都在新树中。

**与状态行、冻结行、frozen.condition 一致**
- 状态行没有变；它和最后的冻结行都含「…报告清单缺项…修正后由提出它的一方确认 1 轮并通过」。
- 四个 JSON 的 `frozen.condition` 相同，都含「a missing report-list item … confirmed by one round of the reviewer that raised it」。
- 同一轮 code-reviewer 第 3 轮的末行为「结论：PASS」，所以只有我的 BLOCK 需要走这条路径。
- 现状：新树、HEAD、工作区中都没有 `PROTOCOL_FROZEN`，也没有 `metrix-e2*` 标签。状态行写的 PROTOCOL_FROZEN 要在本确认轮通过、做出冻结提交之后才与事实相符，与我第 3 轮 R4 的读法相同。

### C4 是否引入新的不一致：一致（c1c4 stdout C4.1–C4.4）

**文件**
- 协议第 12 节写的 10 个记录文件，以及 v1b 第 14 节的 `results/gpu_clock.json`、`device_ledger.json`、`audit/termination_check.*`，都在清单中；实验记录文件现在也在。
- 所有文件都在 `metrix/e2/` 下；`runs/F-stage1-<seed>.json`、`runs/Z-<seed>.json` 都符合 `runs/<run>.json`。

**逐单位值落在哪一项、哪个 field**

| 逐单位值 | 项与 field |
|---|---|
| 240 个 Score | [5] checks |
| F-rep1 取到次数 | [5] draws |
| Z 逐题比较 | [5] z |
| RAG 逐 fact Score 与检索 | [4] units、retrieval；[8] rag |
| Score | [3] units；[5] evaluation；[8] units |
| CB | [3] units；[8] units |
| NLL、D2 字母分数 | [3] units；[5] evaluation；[8] units |

**交叉引用与 field 名一致**
- `DAMAGE_MANIFEST.json` 的 `d1.test` 写明排除位置与窗口数记录在 `results/st10_record.json`，对应 `[7]` 的 d1_test、exclusions。
- `ARM_SPACE.json` 的 `stages['F-rep1.stage2'].record` 对应 `[5]` 的 draws；E3 对应 `[5]` 的 start 与 `[6]` 的 equality。
- `segments` 中第 9 步为选择冻结、TEST 为第 10–13 步，与 `[11]` 的「steps 1-9 / 10-12」以及 `[10]` 相符。
- 协议引用 v1b 记录时用的键名是 `preflight.*` 和 st10 的 `files`，E2 用的 field 名与之相同。

### 观察（不计入结论）
1. 四个 JSON 的 `frozen.review_gate`（没有改动）仍写「reports/REVISION_CHANGES.md parts 1-4」，没有提到第 5 部分。这个字段说的是 Review Gate 的修订项，即两份记录的 A 部分，它们都在第 1–4 部分，所以仍然属实。本次修正属于 B 部分第 2 项，记在第 17 节的新行中。
2. 协议第 12 节第 9 步也要求选择冻结记录写各运行的停止步、检查值、`state_sha256` 与 F-rep1 的取到次数。清单把这些值列在 `[5]`（runs）下，`[6]` 可以放在 statuses 下。每个值至少列出一次，满足 v1b 第 14 节；这一点不是本轮修正引入的。
3. 有几个 field 的分配是我的推断（见 C1）。终止前核对按裁决 B4c 逐项确认字段时，实现须实际写出这些顶层键。
4. 新行时间栏的「同上」是裁决的收到时间 07:45:42 UTC，不是修正时间（约 08:10 UTC）。这与同一裁决下 m13 行、冻结行的写法相同。
5. 新行把两条都称为「报告清单缺项」；我第 3 轮把第 2 条称为「报告清单缺项／协议与 JSON 之间的同步遗漏」。两类都在裁决列出的范围内，走的是同一条路径。
6. 工作区中 `make_protocol_frozen.py` 的改动和未跟踪的 `metrix/e2/src/` 是 Executor 之后的工作，不在被审查的树中，我没有打开。冻结提交应只含这棵树加本轮审查记录。

### 我写入的文件
- 仓库内只有 `/home/user/OpenMythos/metrix/e2/audit/` 下的 6 个 `da_rv4_*` 文件（3 个脚本、3 个 stdout）。
- 另有两份协议副本在会话临时目录（仓库外），见上。

### 运行后的 `git status --short`（原始输出）
```
M  metrix/e2/ARM_SPACE.json
M  metrix/e2/DAMAGE_MANIFEST.json
M  metrix/e2/DATA_MANIFEST.json
M  metrix/e2/METRIX_E2_PROTOCOL.md
M  metrix/e2/SPLIT_MANIFEST.json
A  metrix/e2/audit/da_rv3_r1_scope.py
A  metrix/e2/audit/da_rv3_r1_scope_stdout.txt
A  metrix/e2/audit/da_rv3_r2_complete.py
A  metrix/e2/audit/da_rv3_r2_complete_stdout.txt
A  metrix/e2/audit/da_rv3_r3_report_list.py
A  metrix/e2/audit/da_rv3_r3_report_list_stdout.txt
A  metrix/e2/audit/da_rv3_r4_status.py
A  metrix/e2/audit/da_rv3_r4_status_stdout.txt
A  metrix/e2/audit/e2_b2_fix.py
A  metrix/e2/audit/e2_b2_fix_stdout.txt
A  metrix/e2/audit/e2_supplementary_revision.py
A  metrix/e2/audit/e2_supplementary_revision_stdout.txt
M  metrix/e2/reports/REVISION_CHANGES.md
 M metrix/e2/reports/freeze/make_protocol_frozen.py
A  metrix/e2/reviews/tree-2cb3988e4968/code-reviewer_r3.md
A  metrix/e2/reviews/tree-2cb3988e4968/code-reviewer_r3_extract_stdout.txt
A  metrix/e2/reviews/tree-2cb3988e4968/code-reviewer_r3_invocation.txt
A  metrix/e2/reviews/tree-2cb3988e4968/code-reviewer_r3_prompt_check.txt
A  metrix/e2/reviews/tree-2cb3988e4968/data-auditor_r3.md
A  metrix/e2/reviews/tree-2cb3988e4968/data-auditor_r3_extract_stdout.txt
A  metrix/e2/reviews/tree-2cb3988e4968/data-auditor_r3_invocation.txt
A  metrix/e2/reviews/tree-2cb3988e4968/data-auditor_r3_prompt_check.txt
A  metrix/e2/reviews/tree-2cb3988e4968/review_input_stop1_to_r3.diff
A  metrix/e2/reviews/tree-2cb3988e4968/step0_tools.txt
?? metrix/e2/audit/da_rv4_c1c4_fields.py
?? metrix/e2/audit/da_rv4_c1c4_fields_stdout.txt
?? metrix/e2/audit/da_rv4_c2_scope.py
?? metrix/e2/audit/da_rv4_c2_scope_stdout.txt
?? metrix/e2/audit/da_rv4_c3_row.py
?? metrix/e2/audit/da_rv4_c3_row_stdout.txt
?? metrix/e2/reviews/tree-0542dce829e6/
?? metrix/e2/src/
```
运行后 `git write-tree` 仍为 0542dce829e6986331e030f4dd09073a2c5f7b0a。下面几项不是我写的：
- ` M …make_protocol_frozen.py` 和 `?? metrix/e2/src/`：Executor 之后的工作。
- `?? metrix/e2/reviews/tree-0542dce829e6/`：Executor 写的调用记录与 diff。

结论：PASS