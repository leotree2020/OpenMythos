data-auditor 报告：METRIX-E1-V1B 实现阶段工作提交 2，第 2 轮（最后一轮）数据审计

**结论：没有 BLOCKER。** 三次演练的结论都与期望一致，也与 Executor 自检一致；B、C、D 三部分全部通过。另登记 MINOR 5 条。

- 运行环境：主机 vm，Claude Code 云端容器，只有 CPU，Python 3.13.18。
- 没有做的事：没有加载模型权重，没有训练或评测，没有生成、读取或统计任何 TEST。演练中的 TEST 阶段值都是冒烟测试合成的。
- 审计对象：暂存树 e197efb038eff51ceaa99cb2ca4370ae5660d68d（HEAD 55df93651ae02ddb086df848b956891f1d3d3af9）；对照的第 1 轮树是 318b33187b827baefac7b24d9ab53f69ce578357；冻结提交 cad9de8e…。
- 独立性：
  - 没有 import、调用或复制 Executor 的代码。
  - 第 2 轮脚本由我第 1 轮的 da_impl_wc2_r1_* 复制后修改；第 1 轮文件没有改动。
  - Executor 的 src、tests、reports 只用 git cat-file 当文本读。

## 文件（都在 /home/user/OpenMythos/metrix/e1-v1b/audit/ 下，每个脚本都有同名 *_stdout.txt）

| 文件 | 内容 |
|---|---|
| da_impl_wc2_r2_lib.py | 库（TREE 改为 e197efb0；新增 R1_TREE 与 TEST_LOAD_* 的期望值） |
| da_impl_wc2_r2_term.py | 终止前核对：清单 (1)、重算 (2)、(i)–(iii)；本轮新增 test_load_precheck 的布局与数值核对 |
| da_impl_wc2_r2_a_normal.py, _b_declined.py, _c_st21.py | A：三次演练，并与第 1 轮的三个数比较 |
| da_impl_wc2_r2_g_r1_vs_r2.py | A：第 1 轮与第 2 轮 bundle 逐叶比较，说明差别的来源 |
| da_impl_wc2_r2_b_testload.py | B：test_load_precheck 的 (1)(2)(3) |
| da_impl_wc2_r2_c_runbook.py | C：手册复核 |
| da_impl_wc2_r2_d_scope.py | D：diff 范围、逐字节相同、演练输入的出处 |
| da_impl_wc2_r2_e_selftest.py | 整个核对的埋错自测（28 处） |
| da_impl_wc2_r2_git_after.txt | `git status --short` 的原始输出 |

运行命令（每个脚本一次，全部 exit=0）：
`cd /tmp && python3 -I /home/user/OpenMythos/metrix/e1-v1b/audit/da_impl_wc2_r2_<名>.py > /home/user/OpenMythos/metrix/e1-v1b/audit/da_impl_wc2_r2_<名>_stdout.txt 2>&1`

## A. 三次演练重做

三个 bundle 的 sha256 都与 make_drill_inputs.txt 中的记录一致：
- normal：68191ac1…
- declined：f14440d4…
- st21：91568c32…

每次都把 bundle 克隆到 /tmp 下的新目录（只取分支 metrix-e1-v1b-protocol-v1），(i) 都满足：工作区干净，且 HEAD == origin == bundle head。

### normal：PASS（期望 PASS；Executor 自检 PASS）

- 原始输出：「THREE NUMBERS drill 'normal': items compared 16256 (+ 11144 extra), mismatches 0 (+ 0 extra), report-list items missing 0」
- 三个数：比对 16256 项（另有 11144 项一致性核对），不一致 0，清单缺项 0。
- HEAD 1b8613bc…，NOT_PRODUCED 0，NOT_RUN 0，都与 Executor 相同。
- 与第 1 轮比较：
  - 第 1 轮：比对 16235，不一致 0，缺项 1，结论 FAIL。
  - 本轮：比对 +21，缺项 −1，(1) 中的存在项 +14。
  - 差别的来源：只有新类别 st10:test_load，由 (absent) 变为 (21, 0)；其余 21 个类别的计数完全相同。
  - +14 = test_load_precheck 本身（第 1 轮缺）+ 3 部分 × 4 键 + ratio。

### declined：PASS_EARLY_STOP（与期望一致，与 Executor 一致）

- 原始输出：「items compared 10102 (+ 11008 extra), mismatches 0 (+ 0 extra), report-list items missing 0」
- HEAD 5afe7317…。情形 (b)：决定文件的 6 项格式核对都为 ok。
- NOT_PRODUCED：我列 5 项，Executor 列 4 项，差别是 audit/st10_test_counts.json，与第 1 轮相同（粒度，MINOR 4）。NOT_RUN 0。
- 三个数与第 1 轮完全相同，18 个类别的计数也全部相同。

### st21：PASS_EARLY_STOP（与期望一致，与 Executor 一致）

- 原始输出：「items compared 4911 (+ 6367 extra), mismatches 0 (+ 0 extra), report-list items missing 0」
- HEAD 0cccebfc…。情形 (a) 与 (c)。
- NOT_RUN 8 项：
  - A、L 各 3 个种子，原因 ST21；
  - F-seed202、F-seed303，原因是方法内提前结束（10 c）；
  - 触发者都是 F-seed101，它在 0.80 的原因为 NEVER。
- 逐条的原因 dict 与 Executor 相同。
- 三个数与第 1 轮完全相同。

### 应相同的数值是否相同（g_r1_vs_r2）

三次演练在两轮之间的文件集合相同，各组差异如下：

| 组 | normal | declined | st21 |
|---|---|---|---|
| a_q 序列（runs/*/checks） | 174 / 0 | 174 / 0 | 136 / 0 |
| a_q_measured 与逐 fact 分数 | 261 / 0 | 261 / 0 | 204 / 0 |
| L 选择 | 102 / 0 | 102 / 0 | 102 / 0 |
| iso（s_t、状态、原因） | 132 / 0 | 132 / 0 | 129 / 0 |
| 可比较性 | 6 / 0 | 6 / 0 | 6 / 0 |
| 提前结束 / 最终状态 | 114 / 0 | 114 / 0 | 70 / 0 |
| DEV 比较（结论词、CI） | 3240 / 0 | 3240 / 0 | 140 / 0 |
| 逐单位分数 | 4791 / 0 | 4791 / 0 | 2326 / 0 |
| 合成 TEST 阶段值 | 4243 / 0 | — | — |

（每格为「叶子数 / 不同数」。）Gate D、Gate 0、margin 的数值也都为 0 处不同。

全部差异都属于以下几类，「其它」为 0：
- 秒数，以及由秒数算出的估计；
- 峰值显存；
- 时间戳与由它构成的 ID；
- git 出处（commit、head、status），以及含时间的记录的 sha256 或 commit；
- 冒烟拒绝信息（含时间戳）；
- V1B-I19 的文字（本轮修改）；
- 本轮新增的 test_load_precheck（normal 中 15 个叶子）。

非 JSON 文件中只有 LABEL.txt 不同，差别是其中的时间戳。

## B. test_load_precheck（b_testload：82 项核对，0 失败，RESULT: PASS）

**(1) 正式路径写出的布局**（只读 test_data.py、evaluate.py、testgate.py 的源码文本，没有 import）：
- 源码中的写法：
  - BATCH_SIZE = 64；
  - part_batch_sizes 给出 qa 64、d1 64//4 = 16、d2 64//2 = 32；
  - TEST_LOAD_PARTS = ("qa", "d1", "d2")，TEST_LOAD_RATIO = Fraction(3, 2)；
  - 每部分写入 {batch_size, dev, test, over: test > TEST_LOAD_RATIO * dev}；
  - test_load_values 返回 {parts, ratio: str(...), note}，其中 ratio = "3/2"；
  - generate_test 把它传给 write_st10_record（唯一的调用处）；st10_record 以 "test_load_precheck" 写入，json.dumps 带 sort_keys，所以 over 是 JSON 布尔值。
- normal 克隆中的实际值都符合这个布局：
  - qa：64 / 4093 / 3706 / false；
  - d1：16 / 1858 / 1038 / false；
  - d2：32 / 2560 / 2267 / false；
  - ratio 为 "3/2"；over 与「TEST > 3/2 × DEV」的精确值一致；合成值满足 TEST ≤ DEV。

**(2) 埋错自测**：在 /tmp 的副本上改动后提交，并移动 origin 引用，使 (i) 成立、结论只反映埋入的错误。12 种情形都判为 FAIL，且都有指名 test_load_precheck 的行：
- 去掉字段：缺 14 项，另有 18 项不一致；
- 设为 null：缺 13 项，另有 18 项不一致；
- 缺 d2：缺 4 项，另有 6 项不一致；
- over = 0：不一致；
- over = "false"：不一致；
- 额外 7 种：over 与 TEST/DEV 矛盾、batch_size 错误、ratio "1.5"、dev = −1、test 为浮点数、part 中多一个键、没有 parts。

**(3) Executor 代码的只读核对**（没有运行）：
- 任务所列的 4 种情形与我的判定一致，都是 FAIL：
  - 去掉字段：由 ADDED_FIELDS 进入字段核对，报「lacks the fields ['test_load_precheck']」；
  - null：报「is null」；
  - 缺一部分：报「parts ['d1', 'qa'], expected …」；
  - over = 0：`type(...) is bool` 不成立，报「part qa: values」。
- 新测试 test_14 断言了这些报错文字。
- wc2_fix_r1_tests_on_old_code.txt 中各文件的 sha256：(a) 部分 record.py、termination.py、synthetic.py 等于第 1 轮树的 blob，(b) 部分等于本轮树的 blob，test_termination.py 两部分都等于本轮树。在 (a)（第 1 轮代码）上测试 1 failed（核对返回 PASS），在 (b) 上 1 passed。
- 不同之处：我的核对判 FAIL 而 Executor 判 PASS 的有两种：over 与 TEST/DEV 矛盾、batch_size ≠ part_batch_sizes。Executor 的 test_load_problems 写明「the values themselves are not judged here」。登记为 MINOR 5。

## C. RUNBOOK_A100_V1B.md（c_runbook：132 项核对，0 失败，RESULT: PASS）

第 1 轮 B 项全部重做，结果不变：
- 第 2 节：12 行哈希与冻结值、manifest 一致，revision 也一致。
- 第 3.10 节：计数文件的键与 testgate.py 一致；frozen_commit 为 cad9de8e…；路径等于 AUDITOR_COUNTS_REL。
- 第 6 节：termination_check.formal.{py,txt,md,json} 都匹配 reported_values 的路径，也都不被 git 忽略。
- 在批准之前生成或读取 TEST：没有。命令顺序（行号）：formal 187 < test_generation 批准检查 228 < test-generate 230 < 第 3.10 节 235–249 < test_evaluation 批准检查 254 < test-evaluate 256。
- 第 2、3.8、3.9、3.10、3.11、4、6 节的文字与第 1 轮逐行相同。

第 3.0 节的新内容：
- raw URL 拆分为 owner leotree2020、仓库 OpenMythos、分支 metrix-e1-v1b-protocol-v1、路径 metrix/e1-v1b/scripts/owner_setup_a100.sh。
- 分支名同时等于：PROTOCOL_FROZEN 的「仓库 / 分支」行、本检出的当前分支、脚本中的 BRANCH。
- 路径在审计树中存在（100755 blob 3b6f27d4…）。owner/仓库与 remote origin、脚本中的 REPO_URL 一致。
- 那一行与变量文件一块都只含 ASCII；变量文件一块含两个脚本的 sha256 一行；脚本末尾打印的命令行只含 ASCII，不含 token 或邮箱。

## D. diff 范围（d_scope：89 项核对，0 失败，RESULT: PASS）

- `git diff --name-status 318b3318 e197efb0` 列出 21 个路径，全部可以归入调用文字列出的 (1)、(2)、(3) 三类改动，没有其它路径。代码改动只有：
  - interpretations.py、record.py、synthetic.py、termination.py；
  - tests/test_termination.py。
- 以下文件在两棵树中逐字节相同（git cat-file 的 sha256）：
  - 冻结的五个文件与 v1 协议文件，也等于冻结提交和 PROTOCOL_FROZEN 中的值；
  - PROTOCOL_FROZEN 本身；
  - 指定的 16 个模块：data、damage_data、leakage、evaluate、iso、train、stats、gate、gate_d、compute、contract、frozen、testgate、test_data、pipeline、stops；
  - run_v1b.py、requirements.lock、.gitignore。
- 演练生成树 0ab13994 与 e197efb0 在 src、run_v1b.py、tests、make_drill_inputs.py 上 diff 为空；记录中的两份 sha256 清单（各 29 个文件）与本轮树的 blob 全部相等。
- 三个克隆只含记录与冻结文件，冻结文件与冻结提交相同。

## 埋错自测（e_selftest；我的信任状态为「待验证」）

- 原始输出：「SELFTEST: 28 of 28 planted changes detected」「RESULT: PASS」。
- 28 处 = 第 1 轮的 26 处 + 2 处 test_load_precheck。
- 本轮做法：每处改动先提交，(i) 成立，结论都是 FAIL，且有指名该处的行。

## MINOR（登记，不作为 BLOCKER）

1. declined 演练中，Executor 的 NOT_PRODUCED 原因仍写着「stopped at step 10, stop code None, status None」（make_drill_inputs.txt 第 467–470 行）。同第 1 轮。
2. approvals/TEMPLATE.md 仍写 metrix/e1-v1/ 路径与 metrix_e1v1.approvals。同第 1 轮。
3. 演练记录的 code_commit 是 55df9365，但生成演练的代码是暂存树 0ab13994，四个 src 文件与该提交不同。记录中的 git status 列出了这四个文件，make_drill_inputs.txt 也记录了 write-tree，所以出处可以查到。正式模式要求代码已提交：testgate.code_commit 遇到未提交的代码会拒绝。
4. NOT_PRODUCED 的粒度：Executor 没有单列 audit/st10_test_counts.json。同第 1 轮。
5. Executor 的自检只核对 test_load_precheck 的布局，不核对 over 与 TEST > 3/2 × DEV 是否一致，也不核对 batch_size 是否等于 part_batch_sizes。不作为 BLOCKER 的理由：
   - 我的终止前核对会核对这两项；
   - 正式路径中这些值都由同一次 test_load_check 算出；
   - 第 11 步在 TEST 标记之前重新计算，并按重算的值决定（V1-I35），记录中的值不决定任何事。

## git status --short（全部运行之后；原文同 da_impl_wc2_r2_git_after.txt）

```
A  metrix/e1-v1b/RUNBOOK_A100_V1B.md
M  metrix/e1-v1b/SUBMISSION_NOTE.md
A  metrix/e1-v1b/reports/impl/branch_rules.txt
A  metrix/e1-v1b/reports/impl/d6e_round1_owner_setup_a100.sh.txt
A  metrix/e1-v1b/reports/impl/drills/declined.bundle
A  metrix/e1-v1b/reports/impl/drills/make_drill_inputs.py
A  metrix/e1-v1b/reports/impl/drills/make_drill_inputs.txt
A  metrix/e1-v1b/reports/impl/drills/normal.bundle
A  metrix/e1-v1b/reports/impl/drills/normal_smoke_stdout.txt
A  metrix/e1-v1b/reports/impl/drills/st21.bundle
A  metrix/e1-v1b/reports/impl/owner_paste_ascii.py
A  metrix/e1-v1b/reports/impl/paste_pty.py
A  metrix/e1-v1b/reports/impl/setup_dryrun.sh
A  metrix/e1-v1b/reports/impl/setup_dryrun.txt
A  metrix/e1-v1b/reports/impl/wc2_fix_r1_tests_on_old_code.txt
A  metrix/e1-v1b/reports/impl/wc2_pytest.txt
A  metrix/e1-v1b/reports/impl/wc2_submission_note.txt
A  metrix/e1-v1b/reports/pushes/impl_wc1_push.txt
A  metrix/e1-v1b/scripts/owner_setup_a100.sh
M  metrix/e1-v1b/src/metrix_e1v1b/interpretations.py
M  metrix/e1-v1b/src/metrix_e1v1b/record.py
M  metrix/e1-v1b/src/metrix_e1v1b/synthetic.py
M  metrix/e1-v1b/src/metrix_e1v1b/termination.py
M  metrix/e1-v1b/tests/test_termination.py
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
?? metrix/e1-v1b/audit/da_impl_wc2_r2_a_normal.py
?? metrix/e1-v1b/audit/da_impl_wc2_r2_a_normal_stdout.txt
?? metrix/e1-v1b/audit/da_impl_wc2_r2_b_declined.py
?? metrix/e1-v1b/audit/da_impl_wc2_r2_b_declined_stdout.txt
?? metrix/e1-v1b/audit/da_impl_wc2_r2_b_testload.py
?? metrix/e1-v1b/audit/da_impl_wc2_r2_b_testload_stdout.txt
?? metrix/e1-v1b/audit/da_impl_wc2_r2_c_runbook.py
?? metrix/e1-v1b/audit/da_impl_wc2_r2_c_runbook_stdout.txt
?? metrix/e1-v1b/audit/da_impl_wc2_r2_c_st21.py
?? metrix/e1-v1b/audit/da_impl_wc2_r2_c_st21_stdout.txt
?? metrix/e1-v1b/audit/da_impl_wc2_r2_d_scope.py
?? metrix/e1-v1b/audit/da_impl_wc2_r2_d_scope_stdout.txt
?? metrix/e1-v1b/audit/da_impl_wc2_r2_e_selftest.py
?? metrix/e1-v1b/audit/da_impl_wc2_r2_e_selftest_stdout.txt
?? metrix/e1-v1b/audit/da_impl_wc2_r2_g_r1_vs_r2.py
?? metrix/e1-v1b/audit/da_impl_wc2_r2_g_r1_vs_r2_stdout.txt
?? metrix/e1-v1b/audit/da_impl_wc2_r2_git_after.txt
?? metrix/e1-v1b/audit/da_impl_wc2_r2_lib.py
?? metrix/e1-v1b/audit/da_impl_wc2_r2_term.py
?? metrix/e1-v1b/reviews/tree-318b33187b82/
?? metrix/e1-v1b/reviews/tree-e197efb038ef/
```

- 带 A/M 的条目是 Executor 暂存的审计对象，我没有改动。
- reviews/ 下的两个目录是 Executor 的审查目录，不是我写的。
- 我新增的文件都在 audit/ 下，名字以 da_impl_wc2_r2_ 开头；第 1 轮的 da_impl_wc2_r1_* 没有改动。
- 运行之后 `git write-tree` 仍输出 e197efb038eff51ceaa99cb2ca4370ae5660d68d，HEAD 仍为 55df93651ae02ddb086df848b956891f1d3d3af9，暂存区没有变化。

按 metrix/CLAUDE.md 第 10 节，我的信任状态为「待验证」，本 PASS 仅作参考。

结论：PASS