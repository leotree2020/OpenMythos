## data-auditor 报告：实现工作提交 1，第 1 轮（staged tree 9237bfba7cc21ce11f3f073cb5ac4d9baeeac0d4，HEAD 98d254d02605569577537b9a5763de4ecbce0018）

结论是 BLOCK。B、C、D、E 四项全部一致。A 项三个演练的结果都是 FAIL，原因只有一个：实验记录里的 "Statistical plan" 写的是 v1b 的常数，不是 E2 的。除这一处外，A 项的其余比较全部一致，missing 为 0。

运行环境是 host vm（Claude Code 云容器），只用 CPU，只用标准库；B 项用 scratch venv 加载 tokenizer。没有加载模型权重，没有读取任何 TEST。所有脚本只写入 metrix/e2/audit/da_impl_r1_*；克隆和临时文件放在 /tmp/claude-0/s/126974184287/scratchpad/da_impl_r1/。

### A. 三个终止演练：不一致（BLOCK）

**命令**
```
/usr/bin/env python3 -I -B /home/user/OpenMythos/metrix/e2/audit/da_impl_r1_a_drills.py > metrix/e2/audit/da_impl_r1_a_drills_stdout.txt
```

**原始输出末尾**
```
DRILL normal         result FAIL  expected PASS             compared 14798 mismatches 4 missing 0 not_produced 0 not_run 0  clone_head b7b56481a77b07230230cdd0e593c7bebca674a8
DRILL declined       result FAIL  expected PASS_EARLY_STOP  compared  8763 mismatches 2 missing 0 not_produced 3 not_run 0  clone_head c66246a169926e889a0f359148bf3e85795a2800
DRILL no_forgetting  result FAIL  expected PASS_EARLY_STOP  compared  2281 mismatches 2 missing 0 not_produced 3 not_run 15 clone_head 2af8f4d1c58f56240888336fb5d7b62ceb98d496
ITEM A RESULT: NOT AS EXPECTED
```

**全部 8 条 MISMATCH 都是同一个缺陷**
```
MISMATCH experiment records: protocol constants | experiment_record_steps1-9_20261206T093834Z.json Statistical plan ci_primary (E2 10.2: 98.75%, percentiles 0.625 and 99.375): recomputed [0.625, 99.375], record [1.25, 98.75]
MISMATCH experiment records: protocol constants | experiment_record_steps1-9_20261206T093834Z.json Statistical plan d2_items (E2 DAMAGE_MANIFEST d2.dev.items = d2.test.items): recomputed 700, record 800
```
- 同样的两条也出现在 normal 的 steps10-12 记录、declined 的 steps1-9（095008Z）、no_forgetting 的 steps1-9（095616Z）中。
- 来源：metrix/e2/src/metrix_e2/pipeline.py:1739 `"Statistical plan": c.v1b.statistics`，照搬了 v1b 的 (1.25, 98.75) 和 800。
- E2 协议第 10.2 节规定 98.75% 区间，即第 0.625 和 99.375 百分位；DAMAGE_MANIFEST 规定 D2 为 700 题。
- 实际计算用的是 E2 的值：所有区间和词，我按 0.625/99.375 重算，全部一致。所以这是报告字段错误，不是计算错误。
- 它属于 ARM_SPACE reported_values 第 [11] 项（experiment_record template）。

**其余各组全部一致**，摘自 stdout 的分组小结：
- step1 的 batches、文件引用和 DEV 泄漏；preflight 估计；N DEV / PN；RAG DEV。
- 24 个 run 的检查、检查日程、停止步与状态、评测、cost 和 Z。例如 `F-rep1-101 compared 283, mismatches 0; recomputed: a0 1/6, checks at [3..24], s* 24, REACHED`。
- freeze 记录：statuses、可比性、NOT_RUN、ST25、TEST 清单、E2/E3、draws、dev_values（3778 项比较，0 不一致）。
- normal 的 D1 TEST：保留 books 74、c4 74、fineweb 75、wikitext 75，共 298；排除 books@131 (L8)、c4@160 (L6)。
- normal 的 d1_windows、summaries、第 10 节 TEST 量（3756 项）、T1/T3/final，终态重算为 PIPELINE_NOT_QUALIFIED；GPU trial。

**提前结束的清单**，已写入 JSON：
- declined 为情形 (b)。NOT_PRODUCED 3 项：[7] st10_record、[8] test_evaluation_result 与 test_details、[11] experiment_record_steps10-12，原因 approvals/02_test_declined.md。
- no_forgetting 为情形 (a) ST25，DEV 遗忘 7/80 < 1/10。
  - NOT_PRODUCED 同上 3 项。
  - NOT_RUN 15 条：F-rep4、F-rep1、F-cons、A-stage1、A-seq × 3 个种子，段 4–7，每条写明 arm、seed、stage 和原因。
  - 段 8 照常运行，TEST 清单为空。

**与 Executor 是否一致**：不一致。
- Executor 的自查（reports/impl/drills/make_drill_inputs.txt 第 172–174 行）为 normal PASS、declined PASS_EARLY_STOP、no_forgetting PASS_EARLY_STOP，problems 都是 0，没有发现上面的常数错误。
- NOT_PRODUCED 我数 3 项，Executor 数 4 项。这只是计数粒度不同：Executor 把 test_evaluation_result.json 和 test_details/ 分成两条，ARM_SPACE 的 [8] 是一项。内容相同，不算不一致。

**我修正过的自身问题**（第一次运行有误报，已改脚本后重跑）：
- F-rep4 记录里也有 draws。这是额外字段，协议只要求 F-rep1 有。现在按 m = 4 重算并比较，3 个 run 全部一致。
- no_forgetting 中不可比较的做法，secondary 一栏记为 {"status":"NOT_REACHED"}。这符合协议第 11 节对 NOT_REACHED 的定义，我原先的脚本漏了这种情况。

**有限之处**：
- Z (ii) 的逐题候选分数没有存档，只有逐题是否相等和 max_abs_diff。我核对的是：不相等题数、题数、Z 检查的逐 fact Score 等于 F 阶段 1 终点检查的值。
- 实验记录的 Status 为 NOT_TESTED，这是冒烟的约定，只作观察。

**结论 JSON**：metrix/e2/audit/da_impl_r1_drill_{normal,declined,no_forgetting}.json

### B. 演练生成的非 TEST 数据：一致

**命令**
```
/tmp/claude-0/s/126974184287/scratchpad/venv/bin/python -I -B /home/user/OpenMythos/metrix/e2/audit/da_impl_r1_b_data.py
```

**原始输出摘录**
```
mine facts.jsonl canonical sha256 vs E2 DATA_MANIFEST files.facts.jsonl  87470d2d...a5b84 == expected
（train_F 374a759c…、dev_qa d2f91fb3…、candidates 9a74a130…、anchor 2089e656…、general_dev e8350160…、d2_dev 977d4506…、pilot 406c8801…、V1 0fc5ad81…、v1_d2_dev f40c146a…、batch1 16c500ac…、batch2 a4b3374a… 全部 == expected）
E2 D2 DEV last order position used = step1_record 1465 == expected; skipped used rows 763; prompt equal 2
  normal data 0 / normal gpu_trial/data 0 / declined data 0 / declined gpu_trial/data 0 / no_forgetting data 0 / no_forgetting gpu_trial/data 0
  comparisons 645 ; mismatches 0
ITEM B RESULT: ALL EQUAL
```

**检查内容**
- 我用自己的库独立重新生成全部 10 个文件，内容逐对象相等。
- 每个文件的 byte sha256 等于 canonical sha256，并等于冻结参考值。
- 与各演练的 step1_record 一致（files、content_hashes、rows、batches 的列表、sha 与计数、d2_dev 计数），也与 trial_record 的 data_hashes 一致。
- batch 1 与 batch 2 无交集，并集正好是 240 条 learned；每个格 15 条。
- E2、V1、Pilot 的 fact_id 两两不相交；E2 的 640 个字符串都不在 960 个预置字符串中。

**与 Executor 是否一致**：一致。

### C. RAG（normal；另两个演练也做了）：一致

**命令**
```
/usr/bin/env python3 -I -B /home/user/OpenMythos/metrix/e2/audit/da_impl_r1_c_rag.py
```

**原始输出摘录**
```
normal: questions in the record / not equal to the recomputed top 4   (16, 0) == expected   （declined、no_forgetting 同样 (16, 0)）
own training sentence at rank 1 480 ; within the top 4 480 ; questions with a tie at rank 4 618   == expected
(c) library rows matching a DEV or TEST template pattern [] ; (d) DEV questions equal to / contained in a library row [] ; (e) unread entity/answer strings (160) found in the library (160, []) ; (f) rows with '?' or '[' []
ITEM C RESULT: ALL EQUAL
```

**如何判断库中没有 DEV-QA / TEST-QA 内容**
1. 库就是 train_F.jsonl，其 canonical sha 等于参考值 374a759c…。
2. 每一行都是该关系的 TRAIN 模板，填入的是 learned fact。
3. 没有任何一行能匹配 8 个 DEV 模板或 12 个 TEST 模板中的任何一个（模板来自冻结文本，{E}/{A} 换成 .+）。这一步不生成任何 TEST 问句。
4. 没有任何 DEV 问句与某一行相同，或被某一行包含。
5. 80 条 unread fact 的实体和答案都不出现在库中。
6. 库中没有问号，也没有候选列表。

说明：learned fact 的答案按定义本来就在训练句里。

**与 Executor 是否一致**：一致。

### D. 训练流：一致

**命令**
```
/usr/bin/env python3 -I -B /home/user/OpenMythos/metrix/e2/audit/da_impl_r1_d_streams.py
```

**原始输出摘录**
```
batch-1 facts drawn by all three seeds at step 60 (F-rep1) 18 == expected
F-rep1 batch-2 part: steps with a repeated row within 240 steps (101, 202, 303, 909) [0, 0, 0, 1] == expected
normal freeze draws = F-rep1 run draws (seeds ['101','202','303']) == expected ; seed 101: {0: 96, 1: 24}
logged steps checked 1782 ; comparisons 765 ; mismatches 0
ITEM D RESULT: ALL EQUAL
```

**检查内容**
- 三个演练的全部 run 和 GPU 试跑（seed 909）的每一步：所用行、步号、lr = peak·min(s,30)/30、A 的锚文档 (4s+i) mod 512 和 anchor_tokens。
- 4+4 与 7+1 的组成，批 2 部分在前。
- F-rep1 的 draws；F-rep4 的额外 draws 字段；freeze 记录的 draws。
- 协议第 5.3 节自查的取到次数（60/120/240/360 步）。

**无法复算的部分**：
- 训练代码是否确实把日志中的行送进了前向，唯一证据是日志本身，而且冒烟用的是随机小模型。
- 每步的 fact_tokens 和 loss 取决于输入格式和模型。

**与 Executor 是否一致**：一致。

### E. 没有 TEST：一致（另有一条措辞观察）

**命令**
```
/usr/bin/env python3 -I -B /home/user/OpenMythos/metrix/e2/audit/da_impl_r1_e_notest.py
```

**原始输出摘录**
```
find …/drills_work/{normal,declined,no_forgetting}, smoke_w1..3, gt_smoke_w, da_impl_r1/clones (test_qa|general_test|d2_test).jsonl -> (exit 0, 0 lines) ×8
parquet files outside site-packages: only the anchor shard and MMLU all/validation copies == expected ; model weight files in the inputs [] == expected
records with input_skip: 38 ; 29 x ["d2_test_source"] ; 9 x {"note": "E2-I13: smoke only", "skipped": ["d2_test_source"]}
--skip-input only in smoke commands [] == expected ; step1 input_sha256.d2_test_source None
st10 files test_qa/general_test/d2_test = sha256(canonical JSONL of the N synthetic unit lists) 5e7ee118… / a739a1ab… / fbeccfd7… == expected
eval_sets prefix counts {books/dev 100, books/test 200, …} = step1_record == expected
ITEM E RESULT: ALL EQUAL
```

**一条措辞观察**（不单独构成不一致）：E2-I13 的文字说 "the smoke report records the skip as a deviation"，但 smoke_report.json 只把它记在 input_skip 键下，没有出现 "deviation" 一词。这次跳过本身已经记录。

**与 Executor 是否一致**：一致。

### 输出文件
所有文件都在 /home/user/OpenMythos/metrix/e2/audit/ 下：
- 共用库：da_impl_r1_lib.py
- 各项脚本和完整 stdout：
  - da_impl_r1_a_drills.py、da_impl_r1_a_drills_stdout.txt
  - da_impl_r1_b_data.py、da_impl_r1_b_data_stdout.txt
  - da_impl_r1_c_rag.py、da_impl_r1_c_rag_stdout.txt
  - da_impl_r1_d_streams.py、da_impl_r1_d_streams_stdout.txt
  - da_impl_r1_e_notest.py、da_impl_r1_e_notest_stdout.txt
- 三个演练的结论 JSON：da_impl_r1_drill_normal.json、da_impl_r1_drill_declined.json、da_impl_r1_drill_no_forgetting.json

### git status --short（运行后的原始输出）
```
A  metrix/e2/.gitignore
A  metrix/e2/SUBMISSION_NOTE.md
A  metrix/e2/reports/impl/branch_rules.txt
A  metrix/e2/reports/impl/drills/declined.bundle
A  metrix/e2/reports/impl/drills/make_drill_inputs.py
A  metrix/e2/reports/impl/drills/make_drill_inputs.txt
A  metrix/e2/reports/impl/drills/no_forgetting.bundle
A  metrix/e2/reports/impl/drills/normal.bundle
A  metrix/e2/reports/impl/drills/normal_smoke_stdout.txt
A  metrix/e2/reports/impl/make_submission_note.py
A  metrix/e2/reports/impl/wc1_gpu_trial_smoke.txt
A  metrix/e2/reports/impl/wc1_pytest.txt
A  metrix/e2/reports/impl/wc1_smoke.txt
A  metrix/e2/reports/impl/wc1_smoke/smoke_repo.bundle
A  metrix/e2/reports/impl/wc1_smoke/smoke_report.json
A  metrix/e2/run_e2.py
A  metrix/e2/src/metrix_e2/__init__.py
A  metrix/e2/src/metrix_e2/_cli.py
A  metrix/e2/src/metrix_e2/approvals.py
A  metrix/e2/src/metrix_e2/compute.py
A  metrix/e2/src/metrix_e2/contract.py
A  metrix/e2/src/metrix_e2/contract_e2.py
A  metrix/e2/src/metrix_e2/damage_data.py
A  metrix/e2/src/metrix_e2/damage_e2.py
A  metrix/e2/src/metrix_e2/data.py
A  metrix/e2/src/metrix_e2/errors.py
A  metrix/e2/src/metrix_e2/evaluate.py
A  metrix/e2/src/metrix_e2/frozen.py
A  metrix/e2/src/metrix_e2/frozen_e2.py
A  metrix/e2/src/metrix_e2/interpretations.py
A  metrix/e2/src/metrix_e2/interpretations_v1b.py
A  metrix/e2/src/metrix_e2/leakage.py
A  metrix/e2/src/metrix_e2/metrics.py
A  metrix/e2/src/metrix_e2/mode.py
A  metrix/e2/src/metrix_e2/models.py
A  metrix/e2/src/metrix_e2/names.py
A  metrix/e2/src/metrix_e2/pipeline.py
A  metrix/e2/src/metrix_e2/rag.py
A  metrix/e2/src/metrix_e2/record.py
A  metrix/e2/src/metrix_e2/stats.py
A  metrix/e2/src/metrix_e2/stops.py
A  metrix/e2/src/metrix_e2/stops_v1b.py
A  metrix/e2/src/metrix_e2/streams.py
A  metrix/e2/src/metrix_e2/synthetic.py
A  metrix/e2/src/metrix_e2/termination.py
A  metrix/e2/src/metrix_e2/test_data.py
A  metrix/e2/src/metrix_e2/testgate.py
A  metrix/e2/src/metrix_e2/train.py
A  metrix/e2/tests/conftest.py
A  metrix/e2/tests/test_equality.py
A  metrix/e2/tests/test_rag_and_d1_test.py
A  metrix/e2/tests/test_scenarios.py
?? metrix/e2/RUNBOOK_A100_E2.md
?? metrix/e2/audit/da_impl_r1_a_drills.py
?? metrix/e2/audit/da_impl_r1_a_drills_stdout.txt
?? metrix/e2/audit/da_impl_r1_b_data.py
?? metrix/e2/audit/da_impl_r1_b_data_stdout.txt
?? metrix/e2/audit/da_impl_r1_c_rag.py
?? metrix/e2/audit/da_impl_r1_c_rag_stdout.txt
?? metrix/e2/audit/da_impl_r1_d_streams.py
?? metrix/e2/audit/da_impl_r1_d_streams_stdout.txt
?? metrix/e2/audit/da_impl_r1_drill_declined.json
?? metrix/e2/audit/da_impl_r1_drill_no_forgetting.json
?? metrix/e2/audit/da_impl_r1_drill_normal.json
?? metrix/e2/audit/da_impl_r1_e_notest.py
?? metrix/e2/audit/da_impl_r1_e_notest_stdout.txt
?? metrix/e2/audit/da_impl_r1_lib.py
?? metrix/e2/reviews/tree-9237bfba7cc2/
?? metrix/e2/tests/test_metrics_not_reached.py
?? metrix/e2/tests/test_testgate.py
```

**哪些文件不是我写的**
- 我写的只有 metrix/e2/audit/da_impl_r1_* 这 15 个文件。
- 52 个 A 文件是 Executor 已暂存的内容，`git diff --stat` 为空，说明我没有改动它们。
- 以下未跟踪文件都不是我写的：
  - metrix/e2/RUNBOOK_A100_E2.md：mtime 09:36:40，在我开始之前就已存在。
  - metrix/e2/reviews/tree-9237bfba7cc2/：Executor 和 code-reviewer 的文件。
  - metrix/e2/tests/test_metrics_not_reached.py（10:24:01）和 metrix/e2/tests/test_testgate.py（10:16:57）：审计期间由其它进程新建；它们未暂存，所以不在 9237bfba 这个 tree 里。

**关于 git write-tree**：第一次运行时我在真实 index 上执行过一次 `git write-tree`。tree 对象在 09:59:06 已经存在，.git/index 的 mtime 仍是 09:59:17，所以没有写入任何东西。之后改为在 scratch 目录里的 index 副本上执行，objects 也指向 scratch 目录。

结论：BLOCK