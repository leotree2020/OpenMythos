## data-auditor：E2 补充修订第 3 轮审查（暂存树 2cb3988e4968d2e3886718b9e3ab00c63f8ffc7c）

**结论：BLOCK。** R1、R2、R4 一致。R3 有 2 处报告清单缺项。这两处从草案 7410a93 起就存在，补充修订没有涉及；都属于「报告清单缺项／协议与 JSON 之间的同步遗漏」，不改变任何规则或数值。

### 运行环境与限制
- Claude Code 远程云容器（主机名 vm），只用 CPU；`/usr/bin/env python3` 为 3.13.18，只用标准库。
- 没有加载模型或 tokenizer。
- 没有打开任何 TEST 数据：
  - `eval_sets.jsonl` 本轮没有打开。每个领域第 125–199 行的行数，取自我第 1 轮的行首计数 `da_rv1_b_d1dev_stdout.txt`，四个领域都是 75。
  - 没有打开 MMLU parquet、v1b 的 `test_details/`、`st10_record.json`、`test_evaluation_result.json`。
- 脚本都是新写的。没有 import、调用或复制 Executor 的代码；只读了 `e2_supplementary_revision_stdout.txt`，用来比对。

### 命令与输出
命令（工作目录 /tmp）：`/usr/bin/env python3 -I -B /home/user/OpenMythos/metrix/e2/audit/da_rv3_<名>.py > …/da_rv3_<名>_stdout.txt`。四个脚本的退出码都是 0。

| 脚本 | sha256 | stdout | sha256 |
|---|---|---|---|
| /home/user/OpenMythos/metrix/e2/audit/da_rv3_r1_scope.py | 2106787e… | da_rv3_r1_scope_stdout.txt（266 行） | bedf8970… |
| /home/user/OpenMythos/metrix/e2/audit/da_rv3_r2_complete.py | f7b2b093… | da_rv3_r2_complete_stdout.txt（144 行） | f4558011… |
| /home/user/OpenMythos/metrix/e2/audit/da_rv3_r3_report_list.py | 836c69f9… | da_rv3_r3_report_list_stdout.txt | 8bc4da24… |
| /home/user/OpenMythos/metrix/e2/audit/da_rv3_r4_status.py | d9947a23… | da_rv3_r4_status_stdout.txt（111 行） | 5b123344… |

---

### R1 改动范围：一致（r1 stdout）

**被审查的树**
- index 与 `git ls-tree -r 2cb3988e` 相同。8 个被审查文件的工作区与树逐字节相同。
- 374fff9 → 树的改动文件：5 个协议/JSON 文件、REVISION_CHANGES.md、两个 supplementary_revision 文件，以及裁决消息（来自证据提交 529725b；374fff9 → HEAD 只多了这一个文件）。
- 374fff9 的五个文件与 06447e6 中的相同。
- 树 86368d64 这个对象已不在仓库中。我用 Python 从 06447e6 的树中去掉 14 个第 2 轮审查记录，重算出的树 hash 等于 `86368d6411847f83fd5581125509c2b7e74390c3`。所以「374fff9 与我第 2 轮审查的树相同」成立。
- `review_input_stop1_to_r3.diff` 等于 `git diff 374fff9 2cb3988e`（8 个文件）。

**协议**
- 只有 9 行被替换，另在第 17 节末尾追加 4 行，每一行都在裁决之列：
  - 状态行：A3。
  - 第 3 节 L6、L8 两行，第 4.2 节「需要排除的条目」一句、D1 TEST 一行、「规模」一段，第 11.2 节 ST10，第 13 节，第 15 节：A2。
  - 第 17 节追加的 4 行：A2 的理由与 A3。
- 原文：`protocol: replaced lines / inserted lines (9, 4) == expected`。

**四个 JSON**
- 都是严格合法的 JSON。`json.dumps(indent=1, ensure_ascii=False)+"\n"` 的输出在 374fff9、树、工作区三处都与文件逐字节相同；文件以 `}\n` 结尾，没有 `\u` 转义。
- 节点路径序列（键序、列表长度）没有变。
- 不同的叶子共 19 个：
  - 四个文件 `frozen` 的 approval_record、review_gate、condition，共 12 个；
  - `reported_values[7]`、`[8]`；
  - `d1.test` 的 per_domain、windows、rule；
  - `d1.scale_reason`；
  - DATA 的 `general_test.jsonl.content`。
- 我的判断（不算不一致）：
  - per_domain、windows 的类型由 int 改成 str，在裁决「per_domain、windows 的写法」范围内。
  - `d1.scale_reason` 裁决没有点名。但原值写的是「75 行全部用于 D1 TEST」，即共 300；如果不改，就会与新规则矛盾。我认为它属于「其余写『共 300』之处」。

**REVISION_CHANGES.md**
- 374fff9 中的文件是新文件的字节前缀，所以第 1–3 部分没有改动。
- 4.1–4.10 的原句在 374fff9 中各出现 1 次，新条文在树中各出现 1 次。依次替换后与树中协议逐字节相同。
- 4.11–4.29 的原值、新值分别等于两边叶子的 `json.dumps(ensure_ascii=False)`。依次套用后，四个 JSON 与树中文件逐字节相同。
- 第 4 部分列出的路径集合正好等于上面 19 个不同的叶子；条数 10 和 19 与标题一致。
- Executor stdout 列出的也是 10 + 19 项，路径相同。

### R2 完整性：一致（r2 stdout）

**逐处核对改后的文字**
- 裁决列出的每一处，改后的文字都包含裁决规则的全部要素：
  - 先 L8、后 L6，且 L8 用 640 个 E2 字符串；
  - 保留其余全部，不重抽、不补充；
  - 记录每个领域的排除数与被排除行的位置（st10_record.json）；
  - 任一领域保留的窗口数 < 60 → ST10；
  - 保留的窗口上 L6、L8 计数为 0，Executor 与 data-auditor 各自计算并一致，否则 ST10；
  - D1 在保留的窗口上按原公式计算，报告中写明每个领域的窗口数；
  - 每个领域 60 至 75，共 240 至 300。
- 第 3 节 L6、L8 两行的上限仍为 0。

**残留扫描**：协议中所有命中都已归类，没有未归类的命中。
- 「300」都是 F-rep4 的 S_max。
- 「每个领域 75 行」指可用的行数。
- 「不排除」出现在 D1 DEV。
- 「全部使用、不排除」出现在「取代修订第 4 项的…」这类引述中。
- 第 398 行（第 15 节裁决第 1 条）和第 416 行（第 17 节 "e2" 一行）仍写「全部使用」。这两处是当时的记录，第 4.2 节 D1 TEST 一行和第 17 节补充修订一行都明确写了取代关系；裁决 A2 的清单不含这两处，按「没有列出的条文不得改动」不能改。所以 4.0 节说明成立。
- JSON 中的命中同样都已归类，没有未归类的命中。

**4.0 节其余五条说明逐条核对，均成立**
- Task ID 一行没有变。
- SPLIT 的 L6、L8 rule 与 timing 没有变，与新规则一致。
- `free_rows`、`pool_positions` 写的是可用的行。
- `received_*` 仍为前一记录的收到时间。
- 其余条文没有变（见 R1）。

**公式与算术**
- 第 125–199 行共 75 行；4×60 = 240，4×75 = 300；每个领域最多可排除 15 个窗口而不触发 ST10。
- v1 第 7.1 节中，D1-all 定义为各领域窗口均值的平均；v1 第 8 节中，D1 bootstrap 为 `k=该领域窗口数`。两者在每个领域 60–75 个、彼此不等时都能直接使用。

**第 17 节补充修订一行**：三句理由与原因句，在统一全角/半角标点后与裁决原文逐字相同。

### R3 报告清单：不一致（2 处；r3 stdout）

**已列入、一致的部分**
- 第 8、9、10、14 节及 v1b 第 14 节的 43 条报告要求中，41 条都能在 11 项中找到对应；缺的是下面两条中的第 1 条（实验记录）。第 2 条是清单写法的问题。
- 裁决 A1 要求加入的 6 个值和 V1-I35 都已列入。`[8]` 开头正是我第 2 轮给的写法，再加上「D1 on the kept TEST windows with the number of windows per domain」。
- v1b 清单 16 项逐项对照：13 项有对应；4 项（Gate D、margin、Gate 0 两项、L 选择）按 11.2 节在 E2 中不适用；1 项缺失（下面第 1 条）。

**不一致 1：清单中没有两份实验记录**
- 要求出处：
  - v1b 第 14 节：「实验记录模板:沿用 Pilot 第 10 节(字段不可减);写两份」；
  - E2 第 14 节沿用 v1b 第 14 节，文件头规定沿用的是该节的「全部效力」；
  - E2 第 12 节写有「第 12 步 实验记录」。
- v1 清单第 11 项、v1b 清单第 14 项都列了「experiment records (Pilot section 10 template), two」，文件为 `results/experiment_record_*.json`。
- E2 的 11 项中没有这一项；协议和 ARM_SPACE.json 中也没有写实验记录的文件路径。
- 原文：`v1b[14] metrix/e1-v1b/results/experiment_record_*.json -> MISSING`

**不一致 2：11 项都没有写「字段」**
- v1b 第 14 节「报告清单」一条：「逐项列出每个数值、所在的结果文件与字段…;实现不得省略其中任何一项」。E2 第 14 节只改了报告清单所在的文件。
- v1 与 v1b 的每一项都有 `field`。E2 的每一项只有 value 和 file。
- 原文：`E2 items without a 'field' … [0, 1, …, 10] MISMATCH`
- 影响：终止前核对第 (1) 步要「确认报告清单中的每个文件与字段都存在」，裁决 B4c 要求「按修订后的 reported_values 逐项确认字段」。没有字段名，这两步没有可以对照的对象。

**两条的来历与性质**
- 草案 7410a93 和停点 1 的 374fff9 中就已如此（R3.6：两处 key 集合都只有 file、value，也都没有实验记录项）。
- 我第 1、2 轮只对照了第 10、8 节和第 14 节逐单位值那一句，没有核对清单的写法，也没有和 v1b 的清单逐项比，所以漏了。
- 参考修法（不是我的决定）：照 v1b 加一项实验记录，并给每一项补上 field，在 REVISION_CHANGES.md 中登记。

### R4 状态字段与第 17 节：一致（r4 stdout）

**协议状态行**
- 写了两个批准文件。收到时间 15:58:33 JST（06:58:33 UTC）、16:45:42 JST（07:45:42 UTC），与两份入库消息的记录相同。
- 条件与裁决 B1–B3 一致：各 1 轮；三类 BLOCKER 由提出方确认 1 轮。
- 「前一记录的条件没有满足」属实：我第 2 轮审查的末行是「结论：BLOCK」。

**四个 JSON 的 `frozen`**
- 四份内容相同：Owner，2026-12-06。
- approval_record 写了两个文件，各附 UTC 收到时间。
- condition 与协议一致。

**现状与冻结后**
- 树、HEAD、工作区中都没有 PROTOCOL_FROZEN；本地没有 metrix-e2 标签，`git ls-remote --tags origin 'metrix-e2*'` 为空；树中没有 src/、approvals/、run_e2.py。
- 所以「PROTOCOL_FROZEN」现在还不是事实。冻结提交与 PROTOCOL_FROZEN 按 B1–B3 完成后，它才与事实相符。因为本轮是 BLOCK，前提是先修正，再经我确认 1 轮通过。

**第 17 节新增的 4 行**
- 停点 1 一行：
  - 提交时间 07:38:01 和 07:39:43 UTC，完整 hash 正确；
  - 374fff9 的父提交是 06447e6，374fff9 只新增了停点报告和冻结脚本；
  - 两个提交中都没有 PROTOCOL_FROZEN，也没有实现代码；
  - 所写 3 项与我第 2 轮所列的相同。
- 补充修订一行：时间 07:45:42 UTC 正确；改动节的清单等于实际改动；A1 内容正确。
- RV-CR1-m13 一行：与裁决原文相同（「容差 0.05」写成了「容差为 0.05」）。
- 冻结一行：与裁决 B 部分一致。

### 观察（不计入结论）
1. 第 17 节 m13 一行「其余 19 条 MINOR」是逐字照抄裁决。停点报告第 5 节的 19 条 MINOR（14 + 5）已含 RV-CR1-m13，所以「其余」实际只有 18 条。没有规则或数值依赖这个数。
2. 状态行和 condition 没有写出裁决 B2 括注中的「（不改变任何规则与数值）」。
3. JSON 的 `received_utc` / `received_jst` 保留的是前一记录的收到时间，后一记录的时间写在 approval_record 中；4.0 节已说明。
4. 审查期间，另一进程（不是我）改动了被审查树以外的文件：
   - `metrix/e2/reports/freeze/make_protocol_frozen.py` 于 07:57:42 UTC 被修改，工作区与 index 不同，未暂存（step0 在 07:52:24 时 `git diff --quiet` 为 0）。
   - 08:05:52–08:06:20 UTC 新建了未跟踪的 `metrix/e2/src/metrix_e2/`（23 个 .py）。
   - 这些都不在被审查的树中，我没有打开。冻结提交应当只是这棵树加本轮审查记录，不应夹带它们。

### 我写入的文件
- 只有 `/home/user/OpenMythos/metrix/e2/audit/` 下的 8 个 `da_rv3_*` 文件（4 个脚本、4 个 stdout）。
- 另在会话临时目录写了两份冻结协议的副本：`/tmp/claude-0/s/126974184287/scratchpad/v1b.md`、`/tmp/claude-0/s/126974184287/scratchpad/v1.md`（用 git show 取出，仓库外）。

### 运行后的 `git status --short`（原始输出）
```
M  metrix/e2/ARM_SPACE.json
M  metrix/e2/DAMAGE_MANIFEST.json
M  metrix/e2/DATA_MANIFEST.json
M  metrix/e2/METRIX_E2_PROTOCOL.md
M  metrix/e2/SPLIT_MANIFEST.json
A  metrix/e2/audit/e2_supplementary_revision.py
A  metrix/e2/audit/e2_supplementary_revision_stdout.txt
M  metrix/e2/reports/REVISION_CHANGES.md
 M metrix/e2/reports/freeze/make_protocol_frozen.py
?? metrix/e2/audit/da_rv3_r1_scope.py
?? metrix/e2/audit/da_rv3_r1_scope_stdout.txt
?? metrix/e2/audit/da_rv3_r2_complete.py
?? metrix/e2/audit/da_rv3_r2_complete_stdout.txt
?? metrix/e2/audit/da_rv3_r3_report_list.py
?? metrix/e2/audit/da_rv3_r3_report_list_stdout.txt
?? metrix/e2/audit/da_rv3_r4_status.py
?? metrix/e2/audit/da_rv3_r4_status_stdout.txt
?? metrix/e2/reviews/tree-2cb3988e4968/
?? metrix/e2/src/
```
其中 ` M …make_protocol_frozen.py` 和 `?? metrix/e2/src/` 不是我写的（见观察 4）。

结论：BLOCK（1. ARM_SPACE.json reported_values 缺 v1b 第 14 节（E2 第 14 节沿用）与 E2 第 12 节第 12 步要求的两份实验记录一项：只属于「报告清单缺项」；2. reported_values 11 项都没有写「字段」（v1b 第 14 节要求「逐项列出每个数值、所在的结果文件与字段」）：只属于「报告清单缺项／协议与 JSON 之间的同步遗漏」；两条都不改变任何规则与数值）