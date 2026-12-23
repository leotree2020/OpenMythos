## data-auditor 报告：解释裁决补丁，工作提交第 1 轮（暂存树 a542453dcd22c26491703db4d74f88988086b8b4，HEAD 8d0c5d2bcab9f0d9d60767eca0ff588ce2f809ed）

A、B、C 三项都一致。两次演练的结果符合预期，不一致数为 0，清单缺项数为 0：normal = PASS，st10_d1 = PASS_EARLY_STOP。

**运行与写入**
- 主机 vm（Claude Code 云容器），只用 CPU 和标准库。本轮没有用 tokenizer，没有加载任何权重，没有生成或读取 TEST。
- normal 的 TEST 阶段记录是 SYNTHETIC 值。st10_d1 的 D1 TEST 值是编造的位置。
- 每个脚本都重新算出暂存树，结果都是 a542453dcd22…（用 scratch 里的 index 副本做 write-tree）。
- 写入的只有 metrix/e2/audit/ 下 11 个 da_ruling_r1_* 文件。克隆和临时文件在 /tmp/claude-0/s/777108280449/scratchpad/da_ruling_r1/。
- 没有 import、调用或复制 Executor 的代码。da_ruling_r1_lib.py 和 da_ruling_r1_a_drills.py 复制自我自己的 da_impl_r2_* 后修改，旧文件没有改动。
- 把 Executor 的文件当文本读过两处：一是暂存的 make_drill_inputs.py 中 `EVAL_UNITS = 2` 这一行，用 regex 读；二是 interpretations.py 中 E2-I7 的正文。

**我自己的检查在运行中修过三处**（都在最终运行之前修好，修的是我的脚本，不是记录有问题）：
- 「wikitext」被匹配 text 的正则误报。
- 「c4」在分词时被拆开，导致误报。
- 埋入 "files" 时 presence() 崩溃，已加固。

### A. 终止前核对的两次演练：一致

**命令**
```
/usr/bin/env python3 -I -B /home/user/OpenMythos/metrix/e2/audit/da_ruling_r1_a_drills.py > metrix/e2/audit/da_ruling_r1_a_drills_stdout.txt
/usr/bin/env python3 -I -B /home/user/OpenMythos/metrix/e2/audit/da_ruling_r1_a_sensitivity.py > metrix/e2/audit/da_ruling_r1_a_sensitivity_stdout.txt
```

**原始输出（末尾）**
```
DRILL normal         result PASS             expected PASS             compared 15155 mismatches   0 missing 0 not_produced 0 not_run 0 clone_head 425a76a1a52160d5d71b79dda6df6c836f765d60
DRILL st10_d1        result PASS_EARLY_STOP  expected PASS_EARLY_STOP  compared  9400 mismatches   0 missing 0 not_produced 7 not_run 0 clone_head 97dabb6bf5e0e016fb5ec88ec386b45bdb8ebf09
ITEM A RESULT: BOTH AS EXPECTED
```

**normal**
- 范围与上一轮的 normal 演练相同，比对项数也相同（15155）：
  - 每次检查的 Acq1、Acq2 与设计值
  - 停止步、q0、s*、到达状态
  - 可比较性、TEST 清单（21 个 checkpoint 加 N 和 RAG）
  - 遗忘量、主比较与学习量匹配、T1、T3、PN 与最终状态
  - cost、Statistical plan
  - D1 TEST 与 d1_windows
- 原始输出：`recomputed D1 TEST: kept {'books': 74, 'c4': 74, 'fineweb': 75, 'wikitext': 75}, total 298; excluded books@131 (L8), c4@160 (L6)`
- 原始输出：`recomputed TEST: T1 lower -0.277778 (holds False), T3 holds False, words {...'MATCH_FAILED' x3, 'F-cons-F-seq:Acq2': 'inconclusive'}, final status PIPELINE_NOT_QUALIFIED`
- 本轮新增一项：完整的 st10 记录里没有 "stop" 键，所以不会被当成 E2-I7 (a) 的记录。

**st10_d1（情形 a：第 10 步 ST10，BLOCKED）**
- 第 1–9 步全部执行：24 个 run，NOT_RUN 为 []，TEST 清单 21 项，第 1–9 步的实验记录为 NOT_TESTED。
- 我按演练规则（c4 第 125–140 行按 L6 排除）推出的值与记录一致：
  ```
  recomputed D1 TEST (drill rule): kept {'books': 75, 'c4': 59, 'fineweb': 75, 'wikitext': 75}, total 284; excluded c4@125..140 (L6); short {'c4': 59}; record reason "D1 TEST: kept windows {'c4': 59}, fewer than 60 in a domain (protocol 4.2)"
  st10 commit 3f061faa9b92cf3b152f404a0cb7c589b51ffe10: metrix: E2 ST10 record (... only the stop and the per-domain values, E2-I7 (a))
  ```
- **st10 记录的结构**：顶层键只有 [d1_test, stop]；stop 只有 [code, reason]，code 为 ST10；d1_test 只有 [domains]；每个领域只有 rows、kept、excluded、excluded_positions、excluded_reasons。
- **不含 TEST 文件、哈希或 TEST 文本**：
  - 文件字节中没有 64 位十六进制串。
  - 所有键都是结构键、领域名或位置 125–199。
  - 字符串值只有 ST10、L6、L8 和 reason。
  - reason 只由领域名、计数和固定用词组成。
  - 文件小于 4 KB。
- **与第 10–12 步实验记录逐项相等**：
  - Status 为 BLOCKED。
  - Stop Conditions.stop 的 code 为 ST10、status 为 BLOCKED、step 为 10。
  - Stop Conditions.stop.d1_test 与 Actual.d1_test 的 domains 都相等，kept_total 284，minimum 60，positions [125, 199]。
  - test_begun 为 False，test_files_present 为 []，records_written 为 [metrix/e2/results/st10_record.json]。
- **与 <work> 中保留的停止文件相等**（补充比对）：test_generate_stop_20261206T122456Z.json 的 d1_test、code、status、message 都相等。
- **单独一个提交，已推送**：
  - 只有一个提交（3f061faa）碰过这个文件，且只新增了这一个文件。
  - 它之前已有第 1–9 步的实验记录和选择冻结记录；它之后只有一个提交，即第 10–12 步的实验记录。
  - 它在 origin/metrix-e2 上，HEAD 等于 origin/metrix-e2。
- **第 11 步的产物都不存在**：test_evaluation_marker.json、test_evaluation_result.json、test_details/、audit/st10_test_counts.json。
- **NOT_PRODUCED 共 7 条**（已写入 JSON，原因都是 ST10，见 JSON）：
  - st10_record.json 的 files、v1b_regeneration、counts、exclusions、test_load，各为第 10 步。
  - [8] test_evaluation_result.json 和 [8] test_details/，各为第 11 步。
- **NOT_RUN**：0 条。

**敏感性检验**：在 scratch 副本中每次埋入一个缺陷，结果全部符合预期。
- A0 对照：没有报错。
- A1–A7 都报错：
  - A1 st10 记录加入带 sha256 的 files
  - A2 c4 改成保留 60 个
  - A3 reason 中加入 TEST 文本
  - A4 实验记录的值改动
  - A5 去掉 stop
  - A6 多出一个领域内的键
  - A7 st10 记录与第 10–12 步实验记录放在同一个提交
- B 部分的结果见 B 项。

**与 Executor 是否一致**：一致。Executor 的自查（make_drill_inputs.txt 第 125–126 行）为：
- normal：PASS，problems 0，not_produced 0，not_run 0，HEAD 425a76a1
- st10_d1：PASS_EARLY_STOP，problems 0，not_produced 7，not_run 0，HEAD 97dabb6b

HEAD、结论和 NOT_PRODUCED 数都与我的结果相同。

**结论 JSON**：metrix/e2/audit/da_ruling_r1_drill_normal.json、da_ruling_r1_drill_st10_d1.json

### B. 选择冻结记录（两个演练）：一致

**命令**
```
/usr/bin/env python3 -I -B /home/user/OpenMythos/metrix/e2/audit/da_ruling_r1_b_freeze.py > metrix/e2/audit/da_ruling_r1_b_freeze_stdout.txt
```

**原始输出（末尾）**
```
DRILL normal   compared  515 mismatches 0 TEST list 21 NOT_REACHED-on-TEST comparisons 0 clone_head 425a76a1a52160d5d71b79dda6df6c836f765d60
DRILL st10_d1  compared  493 mismatches 0 TEST list 21 NOT_REACHED-on-TEST comparisons 0 clone_head 97dabb6bf5e0e016fb5ec88ec386b45bdb8ebf09
ITEM B RESULT: ALL EQUAL
```

**核对内容**
- **TEST 清单的每一项**：
  - run、arm、seed、stage、step（= 该 run 的 s*）、state_sha256（64 位十六进制，等于该 run 的 end）、uses、aliases 都存在。
  - run 记录中该步正好有一个 checkpoint，其 state_sha256 与清单相同，path 非空，bytes 为整数。
  - 补充：<work> 中的 checkpoint 文件存在且大小相符，两个演练都是 21/21。只用了 os.stat，没有加载权重。
- **符合协议第 9 节**：清单为 F 的 3 个阶段 1 checkpoint、每个可比较做法的 3 个终点、A-seq 可比较时 A 的 3 个阶段 1 checkpoint，共 21 项；uses 中每个 (key, seed) 恰好出现一次。
- **statuses**：7 个键的 comparable 都是布尔值，与我从 run 记录重算的结果相同（全部为 True）。
- **dev_values.comparisons**：主比较族的 4 个比较都在。两个演练中，在 TEST 上 NOT_REACHED 的比较都是 0 个。
  - 敏感性检验补上了这种情形：B2（F-rep4 不可比较，DEV 比较为 NOT_REACHED 且带 dev_values）通过，并计为 1 个；B3（同样情形但缺少 dev_values）报错。
- **draws**：F-rep1 的 3 个种子都覆盖批 1 的 120 条 fact，与 run 记录相同，计数之和等于步数。
- **cost**：5 个可比较做法各有 3 个种子，9 个数值字段齐全，mean 等于三个种子的均值。
- **已提交并推送**：HEAD 等于 origin/metrix-e2，工作区干净；冻结记录的 blob 等于其最后一次提交中的 blob。
- **normal 的合成 TEST 阶段**：评测的模型恰好是 N、RAG 与清单中的 checkpoint，state_sha256 与清单相同。
- 敏感性检验中 B1、B4、B5、B6 都报错（篡改 state_sha256、draws 缺一条 fact、cost 缺字段、checkpoint 缺 bytes）。

**与 Executor 是否一致**：一致。

### C. 没有生成或读取 TEST：一致

**命令**
```
/usr/bin/env python3 -I -B /home/user/OpenMythos/metrix/e2/audit/da_ruling_r1_c_notest.py > metrix/e2/audit/da_ruling_r1_c_notest_stdout.txt
```

**原始输出（摘录）**
```
$ find .../drills_r1/normal \( -name test_qa.jsonl -o -name general_test.jsonl -o -name d2_test.jsonl \) -print   (exit 0, 0 lines)
$ find .../drills_r1/st10_d1 (...) -print   (exit 0, 0 lines)
$ find .../da_ruling_r1 (...) -print   (exit 0, 0 lines)
.../drills_r1/{normal,st10_d1}/test (the generator's TEST directory) exists  False == expected
reports/ruling/smoke_report.json: test_generator refused True; out_exists False; stop_record_exists False; command has --out and --stop-record (True, True); return code != 0 True; stdout RESULT: FAIL True; --out path .../step10_refused_out exists now False; --stop-record path .../step10_refused_stop.json exists now False   (all == expected)
metrix/e2/reports/ruling/smoke_report.json = normal clone smoke/smoke_report.json (sha256) 'e67acfe7…' == expected
$ find /tmp/claude-0/s/777108280449/scratchpad/inputs -name '*.parquet' -print
    .../inputs/d2_source/all/validation-00000-of-00001.parquet
    .../inputs/anchor_source/data/sample-100BT/train/shard_00000.parquet
parquet files on this file system outside site-packages = the two inputs == expected ; model weight files in the inputs [] == expected
checks 45, mismatches 0
ITEM C RESULT: ALL EQUAL
```

**补充**
- 第 10–12 步实验记录中的 Actual.smoke_refusals 与 smoke_report 相同。
- test-evaluate 的拒绝路径也没有写出 --work。
- normal 的 st10 记录、TEST 结果和 23 个 test_details 文件都带 SMOKE 标签和 SYNTHETIC 说明。
- 拒绝原因第一行：`IMPLEMENTATION_FAIL: uncommitted changes in the code (`

**与 Executor 是否一致**：一致。

### 说明（都不计入不一致）
- **st10_d1 的克隆中没有 approvals/ 目录。** 演练的第 10 步是用编造的行直接调用 D1 TEST 排除（make_drill_inputs.st10_d1），不是在 test_generation 批准入库之后走生成器。批准不在 reported_values 中，所以没有计入。
- **两次演练都没有覆盖两条路径**：
  - 生成器的真实 CLI 路径。
  - refuse_if_st10_record 对第二次生成的拒绝。

  这两条属于 Executor 的测试与 code-reviewer 的问题 (2)(3)。
- **读代码的结果**：test_data.generate_test 在 build_d1_test 与 build_d2_test 都完成之后才写 TEST 文件（约第 183–187 行）。因此 D1 的 ST10 发生时不会写出任何 TEST 文件，与 E2-I7 的正文一致。
- **信任状态**：按 CLAUDE.md 第 10 节，data-auditor 仍为「待验证」，本 PASS 仅作参考。

### 输出文件（都在 /home/user/OpenMythos/metrix/e2/audit/ 下）
- 共用库：da_ruling_r1_lib.py
- 各项脚本与完整 stdout：
  - da_ruling_r1_a_drills.py、da_ruling_r1_a_drills_stdout.txt
  - da_ruling_r1_a_sensitivity.py、da_ruling_r1_a_sensitivity_stdout.txt
  - da_ruling_r1_b_freeze.py、da_ruling_r1_b_freeze_stdout.txt
  - da_ruling_r1_c_notest.py、da_ruling_r1_c_notest_stdout.txt
- 两次演练的结论 JSON：da_ruling_r1_drill_normal.json、da_ruling_r1_drill_st10_d1.json

### git status --short（运行后的原始输出）
```
M  metrix/e2/SUBMISSION_NOTE.md
M  metrix/e2/reports/impl/drills/make_drill_inputs.py
M  metrix/e2/reports/impl/make_submission_note.py
A  metrix/e2/reports/ruling/drills/make_drill_inputs.txt
A  metrix/e2/reports/ruling/drills/normal.bundle
A  metrix/e2/reports/ruling/drills/normal_smoke_stdout.txt
A  metrix/e2/reports/ruling/drills/st10_d1.bundle
A  metrix/e2/reports/ruling/ruling_pytest.txt
A  metrix/e2/reports/ruling/smoke_report.json
M  metrix/e2/src/metrix_e2/interpretations.py
M  metrix/e2/src/metrix_e2/metrics.py
M  metrix/e2/src/metrix_e2/pipeline.py
M  metrix/e2/src/metrix_e2/synthetic.py
M  metrix/e2/src/metrix_e2/termination.py
M  metrix/e2/src/metrix_e2/test_data.py
M  metrix/e2/src/metrix_e2/testgate.py
M  metrix/e2/tests/test_rag_and_d1_test.py
M  metrix/e2/tests/test_testgate.py
?? metrix/e2/audit/da_ruling_r1_a_drills.py
?? metrix/e2/audit/da_ruling_r1_a_drills_stdout.txt
?? metrix/e2/audit/da_ruling_r1_a_sensitivity.py
?? metrix/e2/audit/da_ruling_r1_a_sensitivity_stdout.txt
?? metrix/e2/audit/da_ruling_r1_b_freeze.py
?? metrix/e2/audit/da_ruling_r1_b_freeze_stdout.txt
?? metrix/e2/audit/da_ruling_r1_c_notest.py
?? metrix/e2/audit/da_ruling_r1_c_notest_stdout.txt
?? metrix/e2/audit/da_ruling_r1_drill_normal.json
?? metrix/e2/audit/da_ruling_r1_drill_st10_d1.json
?? metrix/e2/audit/da_ruling_r1_lib.py
?? metrix/e2/reviews/tree-a542453dcd22/
```

**哪些文件不是我写的**
- 列表中的 M 和 A 文件是 Executor 暂存的审查对象，`git diff --quiet` 退出码为 0。
- reviews/tree-a542453dcd22/ 在本轮开始前就已存在。
- 我写的只有 11 个 ?? da_ruling_r1_* 文件。

结论：PASS