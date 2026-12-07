# data-auditor 确认轮（第 2 轮之后）：E2B 暂存树 ccc5f216ca0f77af87718e2b573d3200c637f737

我先读了仓库中的 `.claude/agents/data-auditor.md`，按它执行。调用文字指定的写入目录是 `metrix/e2b/audit/`。本轮在该目录只新写了 `da_e2b_confirm_*` 文件。

五项都一致，你第 2 轮的两条 BLOCK 已经补齐。按第 10 节，data-auditor 仍是「待验证」，这次 PASS 仅作参考。

## 运行环境与范围

- 运行环境：Claude Code 远程云容器，主机名 `vm`，只有 CPU，Python 3.13.18，只用标准库。
- 没有加载 tokenizer 和模型权重，没有联网。
- 没有生成或读取任何 TEST，也没有读任何运行记录。本轮只读了四类内容：
  - 三棵暂存树：本轮、第 2 轮、第 1 轮；
  - E2 冻结提交 5d9cd85 中的五个文件；
  - E2B_CHANGES.md；
  - 审查目录中的 diff、R2_HANDLING.md 与 step0_tools.txt。
- 没有 import、调用或复制 Executor 的代码。`e2b_protocol_apply.py` 只按文本读了它在两棵树之间的 `git diff`。
- 我的代码来源：
  - `da_e2b_confirm_lib.py` 中的解析函数复制自我自己的 `da_e2b_r2_lib.py`、`da_e2b_r2_e_sync.py`、`da_e2b_r2_g_scope.py`，只改了树的哈希；
  - `da_e2b_confirm_c_omit.py` import 了我自己的 `da_e2b_confirm_b_lists.py`。
- 每个脚本开头都核对了状态，返回码都是 0：
  - `git write-tree` 得到 ccc5f216…；
  - `git diff-index --cached --quiet ccc5f216…` 为 0；
  - `git diff-files --quiet` 为 0。
- 运行命令（在 `/home/user/OpenMythos` 下）：`python3 -I -B metrix/e2b/audit/da_e2b_confirm_<x>.py > metrix/e2b/audit/da_e2b_confirm_<x>_stdout.txt 2>&1`。四个脚本的返回码都是 0。各重跑一次，输出与存档的 stdout 逐字节相同（cmp）。

| 项 | 脚本 | stdout | 结果 |
|---|---|---|---|
| 环境 | `da_e2b_confirm_lib.py` | `da_e2b_confirm_lib_stdout.txt` | MISMATCHES 0 |
| C1、C4 | `da_e2b_confirm_a_scope.py` | `da_e2b_confirm_a_scope_stdout.txt` | MISMATCHES 0 |
| C2、C3 | `da_e2b_confirm_b_lists.py` | `da_e2b_confirm_b_lists_stdout.txt` | MISMATCHES 0 |
| C5 | `da_e2b_confirm_c_omit.py` | `da_e2b_confirm_c_omit_stdout.txt` | MISMATCHES 0 |

以上文件都在 `/home/user/OpenMythos/metrix/e2b/audit/` 下。

## C1：一致

见 `da_e2b_confirm_a_scope_stdout.txt` 的「== C1」一节。

- **改动的文件**：`git diff --name-status 27a3cc421759 ccc5f216ca0f` 只有 `M metrix/e2b/audit/e2b_protocol_apply.py` 与 `M metrix/e2b/reports/E2B_CHANGES.md` 两行。
- **review diff**：`review_input_r2_to_confirm.diff` 与 `git diff` 输出的两棵树之差逐字节相同，16,690 字节，sha256 都是 8528464b…a56。
- **五个文件**：在两棵树中的 sha256 相同，也与 step0_tools.txt 相同：
  - 协议 7a590145…；
  - DATA 03bcdc21…；
  - SPLIT ad05c99f…；
  - DAMAGE 339f708f…；
  - ARM_SPACE 961ef332…。
- **Executor 的 stdout 与脚本**：`e2b_protocol_apply_stdout.txt`、`e2b_ruling_numbers.py` 及其 stdout 在第 1 轮、第 2 轮与本轮三棵树中相同。
- **E2→E2B 的 review diff**：本轮的 `review_input_e2_to_e2b.diff` 与第 2 轮的逐字节相同，5 个 index 行都对得上相应的 blob。
- **生成器的 diff**：只按文本读。每一行改动都能归到两条 BLOCK 的修正，没有其它改动：
  - BLOCK 1：`EXTRA_LINES_CAT` 的 13 行、`inventory` 中的两行、4.1 引言的字符串；
  - BLOCK 2：`json_inventory` 中的 `row()`、单个值变成对象时先列字段本身、4.2 引言的字符串；
  - 计数：BLOCK 1 共 14 行，BLOCK 2 共 7 行，空行 3 行。

## C2：一致（第 2 轮 BLOCK 1 已修）

见 `da_e2b_confirm_b_lists_stdout.txt` 的「== C2」一节。

4.1 现在有 E2 第 24、25、193、365、367–375 行，各一行。逐行核对的结果：
- 原文摘录都是该 E2 行的开头。
- 节号都等于 E2 中该行所属的节：S、S、6.2、13 × 10。
- 都标「改」。括号中点名的改动都覆盖该行：
  - 第 24、25 行由 1.7「第 S 节(整节替换)」覆盖；
  - 第 193 行由 1.23「第 6.2 节(标题与检查步;替换)」覆盖；
  - 第 365、367–375 行由 1.44「第 13 节(整节替换)」覆盖。
- 这 13 行的 E2 原文在 E2B 协议中都不再逐字出现：
  - E2B 的第 6.2 节标题已改为「### 6.2 检查间隔与转逐步(…)」；
  - E2B 的估算表已换成四列（9.088 / 10.081 / 4.004）。
- 类别：
  - 第 24、25 行为「另一批」；
  - 第 193 行为「间隔」；
  - 第 365–375 行为「计数」，与同一张表已列出的「合计」行（第 376 行）的类别相同。
- 理由都与同一节中其它「改」行的理由逐字相同。
- 4.1 引言的计数：
  - 「…的 14 行」等于类别为「检查(其它)」的行数 14；
  - 「…上述类别的 13 行」等于新增的行数 13；
  - 引言中点名的行号展开后正好是这 13 行。
- 对全表 89 行重跑：
  - 67 行「改」，括号中点名的改动都覆盖该行；
  - 22 行「不改」，都不在第 1 部分的改动范围内，原文都在 E2B 中保留（或只被第 2 部分改名）。

## C3：一致（第 2 轮 BLOCK 2 已修）

见 `da_e2b_confirm_b_lists_stdout.txt` 的「== C3」一节。

- **`acquisition_check.fine_threshold` 本身已有一行**：
  - 4.2 中这一行只出现一次：ARM_SPACE.json，`acquisition_check.fine_threshold`，类别「门槛」，标「改」；
  - 值的变化：E2 为 "1/2 (stage 1 only)"（单个值），E2B 为 {"stage1": "2/5", "stage2": "1/5", "stage3": "1/5"}（对象）；
  - 理由与 `acquisition_check` 其它各行相同；
  - 这一行排在三个子字段之前，三个子字段仍标「新加」；
  - 4.2 引言写明了这一做法。
- **全表 180 行**：所标的改、不改、新加、删除都与文件一致。
- **四个 JSON 的完整遍历**：两个方向都查了，单个值、对象、列表之间的变化都算在内。在单个值与对象（或列表）之间变化的字段只有这一个，与 R2_HANDLING 的说法相同。没有「子字段已列出、字段本身未列」的情况。

## C4：一致

见 `da_e2b_confirm_a_scope_stdout.txt` 的「== C4」一节。

- 文件开头与第 1–3 部分逐字节相同。
- 按行比较：第 2 轮 2,485 行，本轮 2,499 行。共有 2,483 行相同，等于 2,485 减去两句引言。
- 所有改动只有以下几处：
  - 两处替换：4.1 与 4.2 的引言句。两句都只是在原句中插入一段，原有文字没有删改。
  - 4.1 新插入的 13 行：[24, 25, 193, 365, 367–375]。
  - 4.2 新插入的 1 行：`acquisition_check.fine_threshold`。
- 第 2 轮 4.1 的 76 行、4.2 的 179 行都原样保留，顺序也不变。
- 4.1 仍按行号升序排列，没有重复。

## C5：一致（没有漏列）

见 `da_e2b_confirm_c_omit_stdout.txt`。

| 节 | 内容 | 结果 |
|---|---|---|
| e1 | E2 中含类别字面词、但不在 4.1 的行 | 只剩第 96、113、115 行，都是第 2、3 节泄漏检查的「上限」，与第 2 轮的判断相同 |
| e2 | 第 13 节估算表 | 表头与第 367–376 行全部在表中 |
| e3 | 第 S 节读另一批检查值的行 | 第 24、25 行都已列出 |
| e4 | 单个值与对象（或列表）之间变化的字段 | 改为在四个文件中双向遍历，只有 `fine_threshold`，本身已标「改」 |
| e5 | 同时有 Acq1 / Acq2 与「检查」、但不在 4.1 的 E2 行（本轮新加） | 0 行 |
| e6 | E2 与 E2B 之间不同的 100 个字段，逐个按严格规则核对（本轮新加） | 见下 |

e6 的 100 个字段分为四类：
- 78 个有自己的一行；
- `references.Z.checks.0–2` 由整个列表 `references.Z.checks` 的一行列出；
- 5 个新增或删除的对象，由其子字段的行列出；
- 未列出的只有 14 个文件路径字段：`compute.script`、`compute.stdout` 与 `reported_values.0–11.file`，与第 2 轮注意事项 2 相同。

## 注意事项（不是不一致）

1. **我自己脚本的试跑修正。** 存档的 stdout 都是修正后的最终运行结果：
   - a_scope 中的两处：生成器中换行后的一段引言字符串没有被我的匹配规则认出；我比较引言开头时截取的字符数也不对。
   - c_omit 的 e6：第一版把列表元素路径 `references.Z.checks.0–2` 也算作漏列。实际上 4.2 用一行列出了整个列表 `references.Z.checks`，标「改」，所以这不是漏列。改为「由所在列表或对象的整行列出」也算已列出之后，结果为 0。
2. **`stop_codes.trigger_estimates.rules_unchanged`** 仍不在 4.2 中。它是一句「规则不因这些估算而改」，不属于清单的类别，与第 2 轮注意事项 1 相同。
3. **会话临时目录。** 探索时我在会话临时目录写过 E2 冻结协议的一份副本：`/tmp/claude-0/s/448800666423/scratchpad/e2p.md`。它不是 TEST，不在仓库中，已删除。仓库内只写了下面列出的 8 个 `da_e2b_confirm_*` 文件。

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
?? metrix/e2b/audit/da_e2b_confirm_a_scope.py
?? metrix/e2b/audit/da_e2b_confirm_a_scope_stdout.txt
?? metrix/e2b/audit/da_e2b_confirm_b_lists.py
?? metrix/e2b/audit/da_e2b_confirm_b_lists_stdout.txt
?? metrix/e2b/audit/da_e2b_confirm_c_omit.py
?? metrix/e2b/audit/da_e2b_confirm_c_omit_stdout.txt
?? metrix/e2b/audit/da_e2b_confirm_lib.py
?? metrix/e2b/audit/da_e2b_confirm_lib_stdout.txt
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

- 「A」各行、`metrix/e2b/reviews/`、`da_e2b_r1_*` 与 `da_e2b_r2_*` 在我开始前就已存在。
- 我只新增了 8 个 `da_e2b_confirm_*` 文件。
- 运行后 `git write-tree` 仍为 ccc5f216ca0f77af87718e2b573d3200c637f737，`git diff-files --quiet` 的返回码为 0。
- 已有的 `metrix/e2b/audit/__pycache__/e2b_protocol_apply.cpython-313.pyc`（12:25）不是我生成的，它被 .gitignore 第 76 行忽略。我的脚本都用 `-B` 运行，没有写 pycache。

结论：PASS