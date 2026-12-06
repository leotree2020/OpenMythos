## data-auditor：E2 修订第 2 轮审查（暂存树 86368d6411847f83fd5581125509c2b7e74390c3）

**结论：BLOCK。** 第 1 轮的两处已经改对，改动范围、记录和序列化格式都一致，第 1 轮的矛盾扫描重跑后也没有命中。问题出在 `reported_values[8]`（TEST 项）：它和第 10 节一致，但对照协议第 14 节（以及第 8 节）时，少列了 3 项 TEST 上必须报告的值。这 3 项在字符串没有改动的部分，草案里就已经缺了。第 1 轮我只拿这一项对照了第 10 节，没有对照第 8、14 节，所以当时漏查了。

**运行环境与限制**
- Claude Code 远程云容器（主机名 vm），只用 CPU，Python 3.13.18，venv `/tmp/claude-0/s/078273899723/scratchpad/venv`。
- 本轮没有加载模型，也没有加载 tokenizer。
- 没有打开任何 TEST 数据：`eval_sets.jsonl` 没有重新读取，D1 TEST 行数取自我第 1 轮的行首计数输出；没有打开 MMLU parquet 和 `test_details/`。
- 脚本是新写的，只照我自己 `da_rv1_d_json.py` 的辅助函数重新打了一遍，没有 import、调用或复制 Executor 的代码。

**命令**
`/tmp/claude-0/s/078273899723/scratchpad/venv/bin/python -I -B /home/user/OpenMythos/metrix/e2/audit/da_rv2_d_json.py > /home/user/OpenMythos/metrix/e2/audit/da_rv2_d_json_stdout.txt`
- 退出码 0，stdout 共 171 行。
- 脚本：`/home/user/OpenMythos/metrix/e2/audit/da_rv2_d_json.py`（sha256 6a997d22…）
- 完整 stdout：`/home/user/OpenMythos/metrix/e2/audit/da_rv2_d_json_stdout.txt`（sha256 181191ac…）

---

### D'0 被审查的树是否就是 86368d6：一致
- `git ls-files -s` 与 `git ls-tree -r 86368d6` 相同；`git diff --quiet -- metrix/e2` 返回 0（工作区等于暂存区）。
- 收尾时又逐个核对了 5 个审查文件和 REVISION_CHANGES.md：暂存区、树、工作区三处的 blob 都相同，例如 ARM_SPACE 9f6726e0…、DATA bf8fc4d1…。
- 两棵树之间改动的文件只有 3 个：ARM_SPACE.json、DATA_MANIFEST.json、REVISION_CHANGES.md。
- 新增的文件只有记录：我的 da_rv1_*、`e2_revision_r2_fix.py` 及其 stdout、`reviews/tree-237cdcf21fd8/`。没有删除或改名。

### D'1 协议逐行比较：一致
- 237cdcf 到 86368d6、237cdcf 到工作区，都是 0 行不同，字节完全相同。

### D'2 四个 JSON 的改动范围与格式：一致
- 序列化格式：两棵树中的 8 个文件都是严格合法的 JSON。`json.dumps(indent=1, ensure_ascii=False)+"\n"` 与文件逐字节相同；结尾为 `}\n`，没有 `\u` 转义；工作区等于树。
- 不同的叶子路径（4 个文件合计）恰好就是这两处：
  - `('ARM_SPACE.json', ('reported_values', 8, 'value'))`
  - `('DATA_MANIFEST.json', ('files', 'general_test.jsonl', 'content'))`
- 4 个文件中所有节点的路径和顺序完全相同，键序和列表长度都没有变。

### D'3 REVISION_CHANGES.md 第 3 部分：一致
- 237cdcf 中的整份文件是新文件的前缀，第 1、2 部分没有改动，条数仍为 51 和 66。
- 第 3 部分有 2 个条目，标题写「2 处」。
- 3.1、3.2 的原值都等于 237cdcf 中的值，新值都等于 86368d6 中的值，两个字符串都是 `json.dumps(ensure_ascii=False)` 的原样输出。
- 把第 3 部分应用到 237cdcf 上，4 个 JSON 序列化后与 86368d6 逐字节相同。
- 第 3 部分的两条路径正好就是上面那两个不同的叶子。
- Executor 的 fix stdout 列出的也是这两个字段。
- 另外：两个字段的原值与草案 7410a93c 中的值相同。

### D'4 DATA_MANIFEST `files.general_test.jsonl.content` 的新值：一致
新值：`D1 TEST windows: per domain all test-split rows at positions 125-199, all used, 75 per domain, 300 (DAMAGE_MANIFEST.json d1.test; revision item 4)`
- 与 DAMAGE d1.test 一致：位置 (125, 199) 等于 `pool_positions`；(75, 300) 等于 (`per_domain`, `windows`)。199−125+1 = 75，4 × 75 = 300。
- 与 d1.test.rule 一致（all used、revision item 4、不是 75 即 ST10）。
- 协议第 4.2 节中「第 125–199 行按文件顺序**全部使用**」「每个领域 75,共 300」「修订第 4 项」都在。
- 协议第 11.2 节 ST10 中两句都在。
- `status` 没有变。
- 我第 1 轮的行首计数（`da_rv1_b_d1dev_stdout.txt`）：books、c4、fineweb、wikitext 的第 125–199 位都是 75 行；当时 `eval_sets.jsonl` 的 sha256 8816fe5a… 等于 v1b 冻结值。

### D'5 ARM_SPACE `reported_values[8].value` 的新值：第 10 节一致；第 14 节（及第 8 节）不一致 3 处

**与第 10 节一致的部分**（逐条在协议原文中核对过）：
- 10.2 a：「a: F-rep4, F-rep1, A-seq - F-seq on R, batch-1 facts」
- 10.2 b：「b: F-cons - F-seq on Acq2, batch-2 facts」
- 「98.75% intervals, per-seed deltas, words or statuses」
- 10.3：「matching (a only)」
- 「F-cons R and R(F-cons) - R(F-seq) (report only, 95% interval) with the fixed sentence of protocol 10.2」
- 「RAG comparison with the fixed sentence of protocol 10.8」
- 10.1 R、ρ；10.4–10.7；T1、T3；final status。
- 与 ARM_SPACE.metrics 的 `primary_family.comparisons`、`matching.arms`（F-rep4、F-rep1、A-seq）一致。
- 「secondary」只出现在「secondary damage」中；F-cons 不在 matching 中；a 中 3 个比较、b 中 1 个，与 10.2 标题「4 个」一致。

**不一致：第 14 节说报告清单就是 `reported_values`，下面 3 项协议要求在 TEST 上报告，但 TEST 项（第 7、8 项）都没有列出：**

1. **RAG 在 TEST 上的 unread 准确率**
   - 要求：协议第 8 节原文「报告(只报告):RAG 在 DEV 与 TEST 上的 Acq1、Acq2 与 unread 的准确率」；ARM_SPACE `references.RAG.reported` 为 "Acq1, Acq2, unread accuracy on DEV and TEST"。
   - DEV 项 [4] 列了 unread，TEST 项没有。RAG 自身的 Acq1、Acq2 只隐含在「RAG comparison」中。

2. **RAG 在 TEST 上每问检索到的库序号**
   - 要求：协议第 14 节「逐单位值另包括 … RAG 的逐 fact Score 与检索结果(每问的 4 个库序号)」。
   - DEV 项 [4] 列了「per-question retrieved library indices」，TEST 项没有。

3. **N 在 TEST 上的逐 fact CB**
   - 要求：协议第 9 节规定 TEST 时「N 另做 TRAIN 闭卷」；T3 含 `Acc_CB(N)`；v1b 第 14 节（E2 第 14 节沿用）的逐单位值包括「每个模型的每条 fact 的 Score、CB …」。
   - DEV 项 [3] 列了「per-fact Score and CB」，v1b 的 TEST 项也写了「(N also CB)」。E2 的 TEST 项只写了 per-fact Scores。

stdout 原文：
```
TEST item names: RAG on TEST: unread accuracy (...) (False, True)  MISMATCH; required (...): (True, True)
TEST item names: RAG on TEST: per-question retrieved library indices (...) (False, True)  MISMATCH; ...
TEST item names: N on TEST: per-fact CB (...) (False, True)  MISMATCH; ...
(info) the parts of the TEST item that do not name these three were in the draft too: True
```

**为什么要在冻结前处理**：冻结后这 5 个文件不能再改。终止前核对第 (1) 步按这份清单确认字段是否存在，第 (2) 步从逐单位值重算汇总值。如果 N 的 TEST 逐 fact CB 没有入库，T3 就无法重算。

**参考写法**：在第 8 项中加入「N also per-fact CB (T3); RAG on TEST: Acq1, Acq2, unread, per-question retrieved library indices, per-fact Score」，并在 REVISION_CHANGES.md 第 3 部分登记。

**范围外，只供参考，不算入结论**：协议第 9 节、第 12 节第 11 步的 TEST 显存前置核对（V1-I35）在任何一项 `reported_values` 中都没有列出（stdout 输出 `[]`），而 v1b 的 st10 项列了。可以一并考虑加进第 7 项。

### D'6 重跑第 1 轮「与修订后协议矛盾的 JSON 字符串」扫描：一致
- 模式与第 1 轮完全相同，冲突为 `[]`。
- 相对第 1 轮，只少了已改的那两处命中，没有新增命中。剩下唯一的命中是 SPLIT `candidates.rule` 中的「pool」，与第 1 轮一样不算冲突。
- 我另加了一个扩展扫描：所有「N per domain」的数字，以及 F-cons 附近出现的「secondary」。结果冲突为 `[]`：所有关于 D1 TEST 的数字都是 75，100 都是在说 v1b 或 DEV。

---

### 运行后的 `git status --short`（原始输出）
```
M  metrix/e2/ARM_SPACE.json
M  metrix/e2/DAMAGE_MANIFEST.json
M  metrix/e2/DATA_MANIFEST.json
M  metrix/e2/METRIX_E2_PROTOCOL.md
M  metrix/e2/SPLIT_MANIFEST.json
A  metrix/e2/audit/da_rv1_a_compute.py
A  metrix/e2/audit/da_rv1_a_compute_stdout.txt
A  metrix/e2/audit/da_rv1_b_d1dev.py
A  metrix/e2/audit/da_rv1_b_d1dev_stdout.txt
A  metrix/e2/audit/da_rv1_c_smax_sb1.py
A  metrix/e2/audit/da_rv1_c_smax_sb1_stdout.txt
A  metrix/e2/audit/da_rv1_d_json.py
A  metrix/e2/audit/da_rv1_d_json_stdout.txt
A  metrix/e2/audit/e2_compute_estimate_rev.py
A  metrix/e2/audit/e2_compute_estimate_rev_stdout.txt
A  metrix/e2/audit/e2_rev_d1dev_check.py
A  metrix/e2/audit/e2_rev_d1dev_check_stdout.txt
A  metrix/e2/audit/e2_revision_apply.py
A  metrix/e2/audit/e2_revision_r2_fix.py
A  metrix/e2/audit/e2_revision_r2_fix_stdout.txt
A  metrix/e2/reports/REVISION_CHANGES.md
A  metrix/e2/reviews/tree-237cdcf21fd8/code-reviewer_r1.md
A  metrix/e2/reviews/tree-237cdcf21fd8/code-reviewer_r1_extract_stdout.txt
A  metrix/e2/reviews/tree-237cdcf21fd8/code-reviewer_r1_invocation.txt
A  metrix/e2/reviews/tree-237cdcf21fd8/code-reviewer_r1_prompt_check.txt
A  metrix/e2/reviews/tree-237cdcf21fd8/data-auditor_r1.md
A  metrix/e2/reviews/tree-237cdcf21fd8/data-auditor_r1_extract_stdout.txt
A  metrix/e2/reviews/tree-237cdcf21fd8/data-auditor_r1_invocation.txt
A  metrix/e2/reviews/tree-237cdcf21fd8/data-auditor_r1_prompt_check.txt
A  metrix/e2/reviews/tree-237cdcf21fd8/extract_final.py
A  metrix/e2/reviews/tree-237cdcf21fd8/prompt_eq.py
A  metrix/e2/reviews/tree-237cdcf21fd8/review_input_draft_to_r1.diff
A  metrix/e2/reviews/tree-237cdcf21fd8/step0_tools.txt
?? metrix/e2/audit/da_rv2_d_json.py
?? metrix/e2/audit/da_rv2_d_json_stdout.txt
?? metrix/e2/reports/freeze/
?? metrix/e2/reviews/tree-86368d641184/
```

**哪些文件是我写的**
- 我在仓库中只新建了 `metrix/e2/audit/da_rv2_d_json.py` 和 `da_rv2_d_json_stdout.txt`。
- `metrix/e2/reports/freeze/`（其中的 `make_protocol_frozen.py`，07:29–07:34 UTC）是审查期间别的进程新建的，不是我写的；我开始时它不存在。
- `reviews/tree-86368d641184/` 下的 `code-reviewer_r2*` 也是别的进程写的。
- 调试时我在会话临时目录写过一个试跑输出 `/tmp/claude-0/s/078273899723/scratchpad/rv2_try.txt`，已经删除。

结论：BLOCK（第 1 轮两处已改正且一致。新发现的不一致：ARM_SPACE.json `reported_values[8].value`（TEST 项）少列了协议要求在 TEST 上报告的 3 项：1. RAG 在 TEST 上的 unread 准确率（第 8 节）；2. RAG 在 TEST 上每问检索到的 4 个库序号（第 14 节）；3. N 在 TEST 上的逐 fact CB（第 9 节、T3、v1b 第 14 节）。三处都在草案中就已存在，未在修订中改动。）