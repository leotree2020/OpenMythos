data-auditor 报告：METRIX-E1-V1B 实现阶段工作提交 2，第 1 轮数据审计

运行环境：主机 vm，Claude Code 云端容器，只有 CPU，Python 3.13.18。没有加载模型权重，没有训练或评测，没有生成、读取或统计任何 TEST。演练中的 TEST 阶段值是冒烟测试合成的。
审计对象：暂存树 318b33187b827baefac7b24d9ab53f69ce578357（HEAD 55df93651ae02ddb086df848b956891f1d3d3af9）。冻结提交 cad9de8e594c400083cabffcd99830c94b81f486。
独立性：没有 import、调用或复制 Executor 的代码。核对代码由我在 v1 写的 metrix/e1-v1/audit/termination_check_d.py 改写为 v1b 版本。Executor 的 src 只用 git cat-file 当文本读取。

## 文件（都在 /home/user/OpenMythos/metrix/e1-v1b/audit/ 下）

| 文件 | 内容 |
|---|---|
| da_impl_wc2_r1_lib.py | 库 |
| da_impl_wc2_r1_term.py | 终止前核对：(1) 清单、(2) 重算、(3) (i)–(iii) |
| da_impl_wc2_r1_a_normal.py, _b_declined.py, _c_st21.py | 三次演练 |
| da_impl_wc2_r1_d_runbook.py | B 部分 |
| da_impl_wc2_r1_e_scope.py | 代码范围与 bundle |
| da_impl_wc2_r1_f_selftest.py | 埋错自测 |
| 各脚本同名的 *_stdout.txt | 完整 stdout |
| da_impl_wc2_r1_git_after.txt | `git status --short` 的原始输出 |

lib 与 term 是被调用的模块，没有单独的 stdout；它们的输出包含在 a、b、c、f 的 stdout 里。

运行命令（每个脚本一次，全部 exit=0）：
`cd /tmp && python3 -I /home/user/OpenMythos/metrix/e1-v1b/audit/da_impl_wc2_r1_<名字>.py > /home/user/OpenMythos/metrix/e1-v1b/audit/da_impl_wc2_r1_<名字>_stdout.txt 2>&1`
`<名字>` 依次为 a_normal、b_declined、c_st21、d_runbook、e_scope、f_selftest。

## A. 三次演练

做法：每次把 bundle 从树中取出（git cat-file），克隆到 /tmp 下的新目录（git clone -q -b metrix-e1-v1b-protocol-v1）。bundle 的 sha256 与 make_drill_inputs.txt 中的记录一致：
- normal：e4045b5b…
- declined：c13953c5…
- st21：236b861b…

### normal → 我的结论 FAIL（期望 PASS；Executor 自检 PASS）：两处都不一致

- 原始输出：
  - 「THREE NUMBERS drill 'normal': items compared 16235 (+ 11144 extra), mismatches 0 (+ 0 extra), report-list items missing 1」
  - 「MISSING: metrix/e1-v1b/results/st10_record.json: test_load_precheck missing」
- 三个数：比对 16235 项（另有 11144 项一致性核对），不一致 0，清单缺项 1。
- (i) 满足：clean True；HEAD == origin == bundle head 705657499d6041381e859f075f1c5eb854e90fa7。
- 与 Executor 一致的部分：HEAD 相同；NOT_PRODUCED 0、NOT_RUN 0，与 Executor 相同。
- 差异：结论不同，我为 FAIL，Executor 为 PASS。

**BLOCKER（缺项的原因）**
- reported_values 第 12 项（results/st10_record.json）的 value 写明「TEST memory pre-check values (V1-I35 …)」。
- Executor 自己登记的解释 V1B-I19 把这些值放在 st10_record.json 的 `test_load_precheck` 字段。正式路径会写这个字段：test_data.py:153 调用 `TG.write_st10_record(..., load)`，testgate.py:340 写入 `"test_load_precheck": test_load`。
- 演练输入由 synthetic.py:135 的 test_stage 生成，写出的 st10 记录只有 counts、files、exclusions，没有这个字段。它的 docstring 却说「The termination drill thus finds every reported file and field」。
- termination.py 中没有任何对 test_load 的核对，所以 Executor 自检给出 PASS。正式运行时如果这个字段缺失，自检同样不会发现。
- 修法建议：
  1. synthetic.test_stage 按 test_load_values 的布局写入合成的 test_load_precheck；
  2. 自检核对这个字段。
- 如果 Review Gate 裁定 reported_values 只按 field 列（counts, files, exclusions）核对，那么这一项不算缺项，normal 演练为 PASS（0 不一致、0 缺项）。

### declined → PASS_EARLY_STOP（与期望一致，与 Executor 一致）

- 原始输出：「THREE NUMBERS drill 'declined': items compared 10102 (+ 11008 extra), mismatches 0 (+ 0 extra), report-list items missing 0」
- 三个数：比对 10102 项，不一致 0，缺项 0。
- (i) 满足；HEAD fcf7f3c115be19caaaad55a373c91f9a9cb00eca。
- 情形 (b)：approvals/02_test_declined.md 的格式 6 项核对都为 ok（事件 test_declined、条件「无」、JST = UTC + 9 小时等）。
- (iii) NOT_PRODUCED 我列 5 项，原因都写为「Owner 未批准 TEST: metrix/e1-v1b/approvals/02_test_declined.md」：
  - results/st10_record.json
  - audit/st10_test_counts.json
  - results/test_evaluation_result.json
  - results/test_details/
  - results/experiment_record_*.json（第 10–12 步的记录）
- NOT_RUN 0。
- 与 Executor 的差异：Executor 列 4 项，少 audit/st10_test_counts.json。这是粒度不同：该文件是第 12 项「Executor and data-auditor」计数中 data-auditor 的部分。不算不一致。

### st21 → PASS_EARLY_STOP（与期望一致，与 Executor 一致）

- 原始输出：「THREE NUMBERS drill 'st21': items compared 4911 (+ 6367 extra), mismatches 0 (+ 0 extra), report-list items missing 0」
- 三个数：比对 4911 项，不一致 0，缺项 0。
- (i) 满足；HEAD be237563d385d8f5e9f45bedb11e7406cab241c9。情形 (a) 与 (c)。
- 我从 a_q 推出的决定：stop ST21；方法内提前结束 F：种子 101 在 0.80 为 NEVER，202、303 为 NOT_RUN。
- NOT_RUN 共 8 个：A-seed101/202/303、L-seed101/202/303（原因 ST21），F-seed202/303（原因：方法内提前结束，10 c）。触发者都是 F-seed101，它在 0.80 的原因为 NEVER。逐条的原因 dict 与 Executor 相同。
- NOT_PRODUCED 5 项，与 Executor 的 4 项差别同 declined。

### 重算的范围

逐类的比对项数见各 stdout 的「comparisons by category」，覆盖：
- 学习量检查的 a_q：按 min(480, 6q+c)/480 的设计值，st21 中 F 封顶 79/100；a_q_measured 等于逐 fact Score 的均值；
- s_t、iso、可比较性、匹配状态、结论词、CI、D2c、最终状态；
- Gate D、Gate 0、L 选择、预检公式、GPU 试跑、实验记录。

### 埋错自测（f_selftest；我的信任状态是「待验证」）

- 在 normal 克隆的副本中逐个改动 26 处（a_q、s_t、结论词、CI、匹配状态、D2c、删除文件等），每处都被指名检出。
- 原始输出：「SELFTEST: 26 of 26 planted changes detected」「RESULT: PASS」。
- 第一次运行是 25/26。原因是我的检出标记写成 `steps/0`，而核对输出的路径是 `steps[0]`，那一处其实已被检出。改正标记后重跑，结果为 26/26。

## B. RUNBOOK_A100_V1B.md（d_runbook：106 项核对，0 失败，RESULT: PASS）

- **第 2 节**：12 行哈希。
  - 前 9 行与 PROTOCOL_FROZEN「输入文件」表及对应的 manifest 字段逐一相等，revision 也一致。
  - 3 个模型文件（config.json 1ddb5b89…、model-00001 169ad53e…、model-00002 912becff…）与 v1 手册、Pilot 手册第 2 节相同。
  - 树中的 4 个 JSON 与协议文件与冻结提交逐字节相同；冻结提交的树为 163454ae…，与记录相符。
- **第 3.10 节**：计数文件格式与 testgate.py 一致。
  - 键集合 {kind, frozen_commit, general_test_sha256, d2_test_sha256, L6, L8} 与 auditor_counts_record 一致，也与 st10_check 读取的键一致。
  - kind 为 "st10_auditor_counts"。L6、L8 都是 {D1, D2}，值为 `type(v) is int and v >= 0`。
  - frozen_commit 是 cad9de8e…，即 v1b 的冻结提交。st10_check 拿它与 authorization.frozen_commit 比较，后者等于 fz.record.commit，是 frozen.py 从 PROTOCOL_FROZEN 同一行解析出来的。
  - 路径 metrix/e1-v1b/audit/st10_test_counts.json 等于 AUDITOR_COUNTS_REL，也等于第 4 节 file_pushed 条件中的路径。
  - 手册要求的 sha256 是 TEST 文件字节的 sha256，与 rows_sha256 = sha256(jsonl_bytes) 一致，因为 test_data 正是用 jsonl_bytes 写文件。
- **第 6 节**：termination_check.formal.{py,txt,md,json} 四个文件名都匹配 reported_values 的 `metrix/e1-v1b/audit/termination_check.*`，也匹配 termination.py 的 AUDITOR_PREFIX。`git check-ignore -v --no-index` 对它们没有输出（exit 1，即都不被忽略）。
- **在批准之前生成或读取 TEST：没有。**
  - 命令顺序：formal（第 179 行）< 检查 test_generation 批准（220）< test-generate（222）< 第 3.10 节的计数（227–241）< 检查 test_evaluation 批准（246）< test-evaluate（248）。
  - test-generate 之前的代码块里没有出现 TEST 文件或 TEST 命令。
  - MMLU 的 TEST parquet 只求整文件哈希，并经 parquet_rows 读 metadata.num_rows（文件尾）。
  - GPU 试跑的 TEST 代码路径用的是 DEV 文件：TRIAL_TEST_FILES = dev_qa / general_dev / d2_dev。
  - 不批准 TEST 时不运行第 3.9–3.11 节；ST21、ST22 时两条 TEST 命令都会拒绝。

## 范围核对（e_scope：RESULT: PASS）

- 本提交改动的 14 个路径都在 metrix/e1-v1b/ 下，没有一个在 src/、run_v1b.py、tests/ 下。
- src、run_v1b.py、tests 在演练生成树 2f0803f3、HEAD 与审计树中是同一 git 对象。`git diff --stat 2f0803f3 318b3318 -- <三个路径>` 输出为空。
- 三个 bundle 的克隆都干净，只含记录与冻结文件；冻结文件与冻结提交相同。

## MINOR（登记，不作为 BLOCKER）

1. declined 演练中，Executor 的 NOT_PRODUCED 原因写着「stopped at step 10, stop code None, status None」，但运行在第 9 步结束（手册第 3.8 节）。
2. approvals/TEMPLATE.md（手册第 4 节引用，从 v1 原样复制）仍写 metrix/e1-v1/ 路径与 metrix_e1v1.approvals。
3. 三个演练的 step1_record 中 code_commit 为 7f87b2d，这个提交里没有 src/：代码当时暂存在树 2f0803f3 中，没有提交。演练的出处只能靠 make_drill_inputs.txt 的 write-tree 行确认。正式模式要求代码已提交。
4. NOT_PRODUCED 的粒度：Executor 没有单列 audit/st10_test_counts.json。

## git status --short（全部运行之后；原文同 da_impl_wc2_r1_git_after.txt）

```
A  metrix/e1-v1b/RUNBOOK_A100_V1B.md
M  metrix/e1-v1b/SUBMISSION_NOTE.md
A  metrix/e1-v1b/reports/impl/branch_rules.txt
A  metrix/e1-v1b/reports/impl/drills/declined.bundle
A  metrix/e1-v1b/reports/impl/drills/make_drill_inputs.py
A  metrix/e1-v1b/reports/impl/drills/make_drill_inputs.txt
A  metrix/e1-v1b/reports/impl/drills/normal.bundle
A  metrix/e1-v1b/reports/impl/drills/normal_smoke_stdout.txt
A  metrix/e1-v1b/reports/impl/drills/st21.bundle
A  metrix/e1-v1b/reports/impl/setup_dryrun.sh
A  metrix/e1-v1b/reports/impl/setup_dryrun.txt
A  metrix/e1-v1b/reports/impl/wc2_submission_note.txt
A  metrix/e1-v1b/reports/pushes/impl_wc1_push.txt
A  metrix/e1-v1b/scripts/owner_setup_a100.sh
?? metrix/e1-v1b/audit/da_impl_wc2_r1_a_normal.py
?? metrix/e1-v1b/audit/da_impl_wc2_r1_a_normal_stdout.txt
?? metrix/e1-v1b/audit/da_impl_wc2_r1_b_declined.py
?? metrix/e1-v1b/audit/da_impl_wc2_r1_b_declined_stdout.txt
?? metrix/e1-v1b/audit/da_impl_wc2_r1_c_st21.py
?? metrix/e1-v1b/audit/da_impl_wc2_r1_c_st21_stdout.txt
?? metrix/e1-v1b/audit/da_impl_wc2_r1_d_runbook.py
?? metrix/e1-v1b/audit/da_impl_wc2_r1_d_runbook_stdout.txt
?? metrix/e1-v1b/audit/da_impl_wc2_r1_e_scope.py
?? metrix/e1-v1b/audit/da_impl_wc2_r1_e_scope_stdout.txt
?? metrix/e1-v1b/audit/da_impl_wc2_r1_f_selftest.py
?? metrix/e1-v1b/audit/da_impl_wc2_r1_f_selftest_stdout.txt
?? metrix/e1-v1b/audit/da_impl_wc2_r1_git_after.txt
?? metrix/e1-v1b/audit/da_impl_wc2_r1_lib.py
?? metrix/e1-v1b/audit/da_impl_wc2_r1_term.py
?? metrix/e1-v1b/reviews/tree-318b33187b82/
```

- 带 A/M 的条目是 Executor 暂存的审计对象，没有被改动。
- reviews/tree-318b33187b82/ 是 Executor 的审查目录，不是我写的。
- 我新增的文件都在 audit/ 下，名字以 da_impl_wc2_r1_ 开头。
- 最后我运行了一次 `git write-tree`。它不改工作区和暂存区，输出仍是 318b33187b827baefac7b24d9ab53f69ce578357，说明暂存树没有变化。

normal 演练的结论 FAIL 与期望的 PASS、与 Executor 自检的 PASS 都不同，原因是 st10_record.json 中缺少 test_load_precheck（V1B-I19 规定的报告值位置）。declined 与 st21 都与期望一致。B 部分通过。

结论：BLOCK