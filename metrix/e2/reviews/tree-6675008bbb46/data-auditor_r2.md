## data-auditor 报告：实现工作提交 1，第 2 轮（暂存树 6675008bbb461014453ef00e3df49af5c4f86c77，HEAD 98d254d02605569577537b9a5763de4ecbce0018）

A–E 五项全部一致。三个演练的结果都符合预期，比对中不一致数为 0，清单缺项数为 0。第 1 轮的 BLOCK（Statistical plan 写的是 v1b 常数）已修好。

运行环境：host vm，Claude Code 云容器，只用 CPU。B 项用 scratch venv 加载了 Qwen3-1.7B 的 tokenizer，其余各项只用标准库。没有加载任何模型权重，没有生成或读取 TEST；normal 演练中 TEST 阶段的记录是合成值。
- 我写入的文件只有 /home/user/OpenMythos/metrix/e2/audit/da_impl_r2_*。
- 克隆和临时文件都在 /tmp/claude-0/s/126974184287/scratchpad/da_impl_r2/。
- write-tree 用的是 scratch 里的 index 副本：.git/index 的 mtime 仍是 11:14:25；每个脚本都重新算出暂存树，结果都是 6675008bbb461014453ef00e3df49af5c4f86c77。
- 第 1 轮的 da_impl_r1_* 文件没有改动，mtime 仍在 10:16–10:25 之间。
- 没有 import、调用或复制 Executor 的代码。只有两处把 Executor 的文件当文本读：interpretations.py 中 E2-I13 那一条，以及 make_drill_inputs.py 的 EVAL_UNITS=2。

### A. 三次终止前演练：一致

**命令**
```
/usr/bin/env python3 -I -B /home/user/OpenMythos/metrix/e2/audit/da_impl_r2_a_drills.py > metrix/e2/audit/da_impl_r2_a_drills_stdout.txt
/usr/bin/env python3 -I -B /home/user/OpenMythos/metrix/e2/audit/da_impl_r2_a_sensitivity.py > metrix/e2/audit/da_impl_r2_a_sensitivity_stdout.txt
```

**原始输出（末尾）**
```
DRILL normal         result PASS             expected PASS             compared 15155 mismatches   0 missing 0 not_produced 0 not_run 0 clone_head da2c0177551f3e6bd1d74796487461f3b23f213d
DRILL declined       result PASS_EARLY_STOP  expected PASS_EARLY_STOP  compared  9094 mismatches   0 missing 0 not_produced 3 not_run 0 clone_head beacc874411a184aaff594298f4a0780657fbb3f
DRILL no_forgetting  result PASS_EARLY_STOP  expected PASS_EARLY_STOP  compared  2395 mismatches   0 missing 0 not_produced 3 not_run 15 clone_head 83ea3c50fb677a1cdcc3b0790fd588b03a26ce20
ITEM A RESULT: ALL THREE AS EXPECTED
```

**本轮新增或改动的核对**

- **Statistical plan**（第 1 轮 BLOCK 的那一项）：逐键比对，全部一致。
  - 键集合为 bootstrap_seed、ci95、ci_primary、d2_items、n_boot、strata 加 note。
  - 期望值：ci_primary [0.625, 99.375]、ci95 [2.5, 97.5]、d2_items 700（DAMAGE_MANIFEST 中 d2.dev 与 d2.test 都是 700）、n_boot 10000、BOOTSTRAP_SEED 20261130、strata [natural, random]。
  - 4 份实验记录都核对了：normal 的 steps1-9 与 steps10-12、declined 的 steps1-9、no_forgetting 的 steps1-9。
  - 原始输出：`experiment_record_steps1-9_20261206T103111Z.json: Status 'NOT_TESTED'; Statistical plan {"bootstrap_seed": 20261130, "ci95": [2.5, 97.5], "ci_primary": [0.625, 99.375], "d2_items": 700, "n_boot": 10000, ...}`
  - Status 也核对了：冒烟为 NOT_TESTED；no_forgetting 的 steps1-9 为 NO_FORGETTING。
- **cost**（协议第 10.5 节）：每个 run 都核对了 replay_sentences = 复习部分的条数 × 步数、stage3_sentences = 阶段 3 的条数 × 步数，以及 sentences = stage1 + new + replay + stage3。选择冻结记录顶层的 cost 与 dev_values.cost、TEST 结果的 cost，都与我的重算一致。
  - 原始输出：`cost F-cons  mean: steps 33.0, sentences 264.0, new 168.0, replay 0.0, stage3 96.0`
  - 原始输出：`cost F-rep4  mean: steps 27.0, sentences 216.0, new 108.0, replay 108.0, stage3 0.0`
- **RAG 汇总的 missing**：我的计数方法是：评测集合（冒烟规则：facts.jsonl 中每个暴露×层组的前 eval_units=2 条）中没有分数的 fact。
  - 三个演练都是 facts {2,2,4}、missing {0,0,0}，与记录一致。rag_dev_record、选择冻结记录的 rag.summary、trial_record 的 rag_dev.summary 都核对了。
  - 作为参考：按完整列表（120/120/80）算，没有分数的 fact 是 {118,118,76}。这是冒烟的缩减造成的，不是丢掉了 fact。记录的 missing 是相对评测集合计算的。
- **TEST 中 NOT_REACHED 的比较**（test_values NOT_PRODUCED，DEV 值取自选择冻结记录）：检查已经实现，但三个演练都没有这种情形，所以没有可比对的实例。normal 的各做法全部可比较；declined 与 no_forgetting 没有 TEST 阶段。

**其余各组与第 1 轮相同，全部一致**
- 每次检查的 Acq1、Acq2：从 240 条分数加两批的列表重算；设计值按轨迹核对。
- 各阶段的停止步、q0、s*、到达状态与原因（协议第 6.2、6.3 节）。
- 完整评测、Z、E2 与 E3 等同性、F-rep1 的 draws。
- 可比较性与 NOT_RUN。
- ST25：normal 为 21/80，不触发；no_forgetting 为 7/80，触发。
- TEST 清单：normal 21 个 checkpoint 加 N 和 RAG；no_forgetting 为空。
- 第 10 节的 DEV 与 TEST 量：主比较、学习量匹配、次要指标、干扰、F-rep1 分组、RAG 对照。
- T1、T3 与最终状态。原始输出：`T1 lower -0.277778 (holds False), T3 holds False, words {... 'MATCH_FAILED' ×3, 'F-cons-F-seq:Acq2': 'inconclusive'}, final status PIPELINE_NOT_QUALIFIED`
- normal 的 D1 TEST：`kept {'books': 74, 'c4': 74, 'fineweb': 75, 'wikitext': 75}, total 298; excluded books@131 (L8), c4@160 (L6)`。rows、excluded、位置、原因、exclusions.D1、kept_total 与 d1_windows 都一致。这些排除是合成的设计值（synthetic.SYNTHETIC_EXCLUSIONS）。

**提前结束的清单**（已写入 JSON）
- declined 为情形 (b)。NOT_PRODUCED 3 项：[7] st10_record、[8] test_evaluation_result 与 test_details、[11] experiment_record_steps10-12，原因是 approvals/02_test_declined.md 已推送。
- no_forgetting 为情形 (a) ST25。
  - NOT_PRODUCED 同样是这 3 项。
  - NOT_RUN 15 条：F-rep4、F-rep1、F-cons、A-stage1、A-seq，各 3 个种子，属于段 4–7。例：`{'arm': 'A-seq', 'run': 'A-seq-101', 'seed': 101, 'stage': 'A-seq.stage2', 'segment': '7', 'status': 'NOT_RUN', 'reason': 'stop ST25 at the end of segment 3 ...; record reason: mean DEV forgetting 7/80 < 1/10'}`
  - 段 8 照常执行，TEST 清单为空。

**敏感性检验**：把同一套第 2 轮核对原样用在第 1 轮的三个 bundle 上。这三个 bundle 从 tree 9237bfba 的 blob 用 git cat-file 读到 scratch。结果只在第 1 轮修改过的几项上报错，其它项没有任何报错，说明这些核对能查出旧缺陷。
```
normal         result FAIL compared 15149 mismatches 164; by category {'RAG summary missing': 9, 'cost': 149, 'Statistical plan': 6}
declined       result FAIL compared  9088 mismatches 121; by category {'RAG summary missing': 9, 'cost': 109, 'Statistical plan': 3}
no_forgetting  result FAIL compared  2389 mismatches  39; by category {'RAG summary missing': 9, 'cost': 27, 'Statistical plan': 3}
SENSITIVITY RESULT: the round-2 checks flag the round-1 defects (Statistical plan, cost) and nothing else
```

**与 Executor 是否一致**：一致。
- Executor 的自查（make_drill_inputs.txt 第 177–179 行）为 PASS、PASS_EARLY_STOP、PASS_EARLY_STOP，problems 都是 0，HEAD 与我的克隆相同。
- NOT_PRODUCED 我数 3 项，Executor 数 4 项。原因同第 1 轮：Executor 把 [8] 拆成了两条，内容相同。

**结论 JSON**：metrix/e2/audit/da_impl_r2_drill_{normal,declined,no_forgetting}.json

### B. 代码生成的非 TEST 数据：一致

**命令**
```
/tmp/claude-0/s/126974184287/scratchpad/venv/bin/python -I -B /home/user/OpenMythos/metrix/e2/audit/da_impl_r2_b_data.py
```

**原始输出（摘录）**
```
mine facts.jsonl canonical sha256 vs E2 DATA_MANIFEST files.facts.jsonl 87470d2d…a5b84 == expected
（train_F 374a759c…、dev_qa d2f91fb3…、candidates 9a74a130…、anchor 2089e656…、general_dev e8350160…、d2_dev 977d4506…、v1_d2_dev f40c146a…（v1b 参考值）、batch1 16c500ac…、batch2 a4b3374a… 全部 == expected）
E2 D2 DEV 700 items, exclusions {'skipped_used_row': 763, 'prompt_equal_to_v1_dev_prompt': 2}, last order position 1465 of 1531
  normal data 0 / normal gpu_trial/data 0 / declined data 0 / declined gpu_trial/data 0 / no_forgetting data 0 / no_forgetting gpu_trial/data 0
  smoke_r2/data 0 / smoke_r2/gpu_trial/data 0 / gt_smoke_r2/gpu_trial/data 0 (hash only)
  comparisons 699 ; mismatches 0
ITEM B RESULT: ALL EQUAL
```

**核对内容**
- 我独立重新生成全部 10 个文件，内容逐对象相等。
- 文件哈希等于规范化哈希，也等于冻结的参考值。
- 行数：320/240/640/320/512/400/700/160/320/800。
- 两批的划分：各 120 条，每格 15 条，两批不相交，并集正好是 240 条 learned，80 条 unread 不在任何一批。
- E2、V1、Pilot 的 fact_id 两两不相交；E2 的 640 个字符串都不在 960 个预置字符串中。
- 与各演练 step1_record 的 files、batches、rows、d2_dev 一致，也与 trial_record 的 data_hashes 一致。

**与 Executor 是否一致**：一致。

### C. RAG（协议第 8 节）：一致

**命令**
```
/usr/bin/env python3 -I -B /home/user/OpenMythos/metrix/e2/audit/da_impl_r2_c_rag.py
```

**原始输出（摘录）**
```
normal: questions in the record / not equal to the recomputed top 4   (16, 0) == expected（declined、no_forgetting 同为 (16, 0)）
normal: summary.facts (my count) {'batch1': 2, 'batch2': 2, 'unread': 4} == expected
normal: summary.missing (my count: evaluated lists without a Score) {'batch1': 0, 'batch2': 0, 'unread': 0} == expected
own training sentence at rank 1 480 ; within the top 4 480 ; tie at rank 4 618 == expected
(c) rows matching a DEV or TEST template pattern [] ; (d) DEV questions equal to / contained in a row [] ; (e) unread entity/answer (160, []) ; (f) '?' or '[' []
ITEM C RESULT: ALL EQUAL
```

**如何判定库中没有 DEV-QA / TEST-QA 内容**
1. 检索库就是 train_F.jsonl，其规范化哈希等于参考值 374a759c…。
2. 每一行都是该关系的 TRAIN 模板，填入的是一条 learned fact。
3. 没有任何一行能匹配 8 个 DEV 模板或 12 个 TEST 模板。模板取自冻结的 v1b 模板（E2 原样沿用），{E}/{A} 换成 .+。这一步不生成任何 TEST 问句。
4. 没有任何 DEV 问句与某一行相同，或被某一行包含。
5. 80 条 unread fact 的实体和答案都不出现在库中。
6. 库中没有问号，也没有候选列表。

learned fact 的答案按定义本来就在训练句里。

**与 Executor 是否一致**：一致。

### D. 训练流：一致

**命令**
```
/usr/bin/env python3 -I -B /home/user/OpenMythos/metrix/e2/audit/da_impl_r2_d_streams.py
```

**原始输出（摘录）**
```
batch-1 facts drawn by all three seeds at step 60 (F-rep1) 18 == expected
F-rep1 batch-2 part: steps with a repeated row within 240 steps (101, 202, 303, 909) [0, 0, 0, 1] == expected
normal freeze draws = F-rep1 run draws == expected ; seed 101: {0: 96, 1: 24}
D4  F-cons-101 {'steps': 12, 'sentences': 96, 'new_sentences': 0, 'replay_sentences': 0, 'stage3_sentences': 96, ...}
    F-rep4-101 {'steps': 27, 'sentences': 216, 'new_sentences': 108, 'replay_sentences': 108, 'stage3_sentences': 0, ...}
runs checked (all drills): 57 ; logged steps checked 1782 ; comparisons 822 ; mismatches 0
ITEM D RESULT: ALL EQUAL
```

**核对内容**
- 三个演练全部 run 与 GPU 试跑（seed 909）的每一步：所用行（protocol 5.3 的 purpose 流，批 2 部分在前）、步号、lr = peak·min(s,30)/30、A 的锚文档 (4s+i) mod 512。
- draws。
- 新增 D4：从日志行独立数出 cost 中的句数（new、replay、stage3、stage1、sentences、steps），57 个 run 全部一致。

**无法复算的部分**（同第 1 轮）：
- 训练代码是否确实把日志中的行送进了前向，唯一证据是日志本身。
- 每步的 fact_tokens 和 loss 取决于输入格式和模型。
- GPU 秒数只能核对其内部加总关系。

**与 Executor 是否一致**：一致。

### E. 没有生成或读取 TEST：一致

**命令**
```
/usr/bin/env python3 -I -B /home/user/OpenMythos/metrix/e2/audit/da_impl_r2_e_notest.py
```

**原始输出（摘录）**
```
find …/drills_r2/{normal,declined,no_forgetting}, smoke_r2, gt_smoke_r2, da_impl_r2/clones (test_qa|general_test|d2_test).jsonl -> (exit 0, 0 lines) ×6
parquet files outside site-packages: only the anchor shard and MMLU all/validation copies == expected ; model weight files in the inputs [] == expected
records with input_skip: 31 ; 24 x ["d2_test_source"] ; 7 x {"note": "E2-I13: smoke only", "skipped": ["d2_test_source"]}
E2-I13 text names the field input_skip True ; records naming the inputs (input_sha256): 7 ; without input_skip [] == expected
reports/impl/wc1_smoke/smoke_report.json: refused / out_exists / stop_record_exists (True, False, False) == expected
  command has --out and --stop-record (True, True) ; returncode != 0, stdout RESULT: FAIL ; paths absent on disk now (False, False) == expected
（normal 克隆的 smoke_report 与 steps10-12 的 Actual.smoke_refusals 同样一致；no_forgetting 在第 10 步之前因 ST25 停止，没有 refusals）
st10 files = sha256 of the synthetic unit lists 5e7ee118… / a739a1ab… / fbeccfd7… == expected
eval_sets prefix counts {books/dev 100, books/test 200, …} = step1_record == expected
ITEM E RESULT: ALL EQUAL
```

**E2-I13 的新写法**：正文已改为「记在字段 input_skip 中」，第 1 轮的措辞观察已解决。凡是记录了输入哈希（input_sha256）的冒烟记录，都带有 input_skip 字段；d2_test_source 的哈希为 null。--skip-input 只出现在 smoke 与 gpu-trial --smoke 的命令中。

**说明**：冒烟中 TEST 生成器的拒绝原因是 "uncommitted changes in the code"，属于已知的拒绝类型。

**与 Executor 是否一致**：一致。

### 说明（都不构成不一致）
- TEST 中 NOT_REACHED 比较的新写法，三个演练都没有覆盖到（见 A）。
- trial_record 的 rag_dev 只存了问句数，没有逐题分数，所以其中的准确率无法复算。我核对了键、facts + missing 等于评测集合、问句数与 RAG DEV 记录相同。这一项不在 reported_values 中。
- 按 CLAUDE.md 第 10 节，data-auditor 的信任状态仍是「待验证」，本 PASS 仅作参考。

### 输出文件（都在 /home/user/OpenMythos/metrix/e2/audit/ 下）
- 共用库：da_impl_r2_lib.py
- 各项脚本和完整 stdout：
  - da_impl_r2_a_drills.py、da_impl_r2_a_drills_stdout.txt
  - da_impl_r2_a_sensitivity.py、da_impl_r2_a_sensitivity_stdout.txt
  - da_impl_r2_b_data.py、da_impl_r2_b_data_stdout.txt
  - da_impl_r2_c_rag.py、da_impl_r2_c_rag_stdout.txt
  - da_impl_r2_d_streams.py、da_impl_r2_d_streams_stdout.txt
  - da_impl_r2_e_notest.py、da_impl_r2_e_notest_stdout.txt
- 三次演练的结论 JSON：da_impl_r2_drill_normal.json、da_impl_r2_drill_declined.json、da_impl_r2_drill_no_forgetting.json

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
A  metrix/e2/reports/impl/wc1_r2_first_attempt.txt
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
A  metrix/e2/tests/test_metrics_not_reached.py
A  metrix/e2/tests/test_rag_and_d1_test.py
A  metrix/e2/tests/test_scenarios.py
A  metrix/e2/tests/test_testgate.py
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
?? metrix/e2/audit/da_impl_r2_a_drills.py
?? metrix/e2/audit/da_impl_r2_a_drills_stdout.txt
?? metrix/e2/audit/da_impl_r2_a_sensitivity.py
?? metrix/e2/audit/da_impl_r2_a_sensitivity_stdout.txt
?? metrix/e2/audit/da_impl_r2_b_data.py
?? metrix/e2/audit/da_impl_r2_b_data_stdout.txt
?? metrix/e2/audit/da_impl_r2_c_rag.py
?? metrix/e2/audit/da_impl_r2_c_rag_stdout.txt
?? metrix/e2/audit/da_impl_r2_d_streams.py
?? metrix/e2/audit/da_impl_r2_d_streams_stdout.txt
?? metrix/e2/audit/da_impl_r2_drill_declined.json
?? metrix/e2/audit/da_impl_r2_drill_no_forgetting.json
?? metrix/e2/audit/da_impl_r2_drill_normal.json
?? metrix/e2/audit/da_impl_r2_e_notest.py
?? metrix/e2/audit/da_impl_r2_e_notest_stdout.txt
?? metrix/e2/audit/da_impl_r2_lib.py
?? metrix/e2/reviews/tree-6675008bbb46/
?? metrix/e2/reviews/tree-9237bfba7cc2/
```

**哪些文件不是我写的**
- 本轮我只写了 16 个 da_impl_r2_* 文件。
- 列表中的 A 文件全部是 Executor 已暂存的内容，与审查对象 6675008b 相同；`git diff --quiet` 退出码为 0。
- 以下未跟踪文件都在本轮开始前就已存在：
  - RUNBOOK_A100_E2.md
  - da_impl_r1_*：第 1 轮的文件，未改动
  - reviews/tree-6675008bbb46/ 与 reviews/tree-9237bfba7cc2/

结论：PASS