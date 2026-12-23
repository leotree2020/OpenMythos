## data-auditor 报告：METRIX-E2B 解释裁决补丁，第 1 轮

**审查对象**：暂存树 `604bb9a33a2531252cae117a5b95e19c8bc15d90`。HEAD 为 `dd23a4ec1a9c3d1068b02e9213eff8a7bbde8f35`，用 `git ls-remote` 核对过，与远端 origin/metrix-e2 相同。基准为 `45b50f6a73ce397ba0dcb554d62f0936b8359e79`。

**运行环境**：主机 `vm`（Claude Code 云容器），只用 CPU，Python 3.13.18。没有加载模型权重，也没有加载 tokenizer。没有 import、调用或复制 Executor 的代码，也没有跑 Executor 的测试。Python 源码按文本读入，用 ast 解析，再交给我自己写的 AST 求值器（`da_e2b_ruling_r1_lib.py`）算出各常量。

**TEST 数据**：没有读取或生成任何真实 TEST。冒烟克隆中的合成 TEST 阶段文件（26 个）只列了文件名，没有打开内容。

**写入位置**：调用文字指定写在 `metrix/e2b/audit/`，以前各轮 E2B 审计也写在这里。仓库 `data-auditor.md` 字面上只列了 e1-pilot/e1-v1 的 audit 目录，但同时写明当前阶段的目录「由调用文字指明」，所以我按调用文字执行。

所有脚本与 stdout 都在 `/home/user/OpenMythos/metrix/e2b/audit/`：
- `da_e2b_ruling_r1_lib.py`，stdout 为 `da_e2b_ruling_r1_lib_stdout.txt`（环境记录与求值器自检）
- `da_e2b_ruling_r1_a_paths.py`，stdout 为 `da_e2b_ruling_r1_a_paths_stdout.txt`（R1）
- `da_e2b_ruling_r1_b_interp.py`，stdout 为 `da_e2b_ruling_r1_b_interp_stdout.txt`（R2）
- `da_e2b_ruling_r1_c_tests.py`，stdout 为 `da_e2b_ruling_r1_c_tests_stdout.txt`（R3）
- `da_e2b_ruling_r1_d_frozen.py`，stdout 为 `da_e2b_ruling_r1_d_frozen_stdout.txt`（R4）
- `da_e2b_ruling_r1_e_pytest.py`，stdout 为 `da_e2b_ruling_r1_e_pytest_stdout.txt`（R5）
- `da_e2b_ruling_r1_f_smoke.py`，stdout 为 `da_e2b_ruling_r1_f_smoke_stdout.txt`（R6）

所有脚本的运行方式都是 `python3 -I metrix/e2b/audit/<脚本>.py > <脚本>_stdout.txt`，exit 均为 0。各条命令和原始输出都在 stdout 里。

**我自己脚本的问题（已改正，不是被审对象的问题）**：开发过程中有 3 处 bug 让首轮运行报了「不一致」，修正后重跑，入库的 stdout 是最终版本。
- R1：我把单元只算到顶层函数。Note 的口径把嵌套函数也算作单元（例如 `replay_train_stage.event`），我改成同样的口径，嵌套函数用限定名。
- R3：我对未变语句数的期望值数错了，应为 5 条，原来写成 7。
- R5：pytest 的测试 id 带空格（参数化），我的正则漏匹配了这些行。

---

### R1 改动的路径：一致（`da_e2b_ruling_r1_a_paths_stdout.txt`，33 项全部一致）

用到的命令：`git diff --no-renames --name-status 45b50f6 604bb9a`、`git diff --no-renames --name-status dd23a4e 604bb9a`、`git diff-tree -r` 三个提交、`git ls-remote origin refs/heads/metrix-e2`。

**基本状态**
- `git write-tree` 等于 604bb9a。
- 45b50f6 之后的提交依次是 48776e1、7c697d6、dd23a4e。
- metrix/e2b/ 以外，相对 45b50f6 和相对 HEAD 都没有改动。

**代码部分**：src、run_e2b.py、tests 中只有下面两个文件改动（M），相对 45b50f6 和相对 HEAD 都是如此：
- `src/metrix_e2b/interpretations.py`
- `tests/test_testgate.py`

**相对 45b50f6 的 24 个路径，逐个来源**
- 来自 48776e1：
  - `RUNBOOK_A100_E2B.md`（7c697d6 也改了它）
  - `reports/impl/docs_submission_note.txt`
  - `reports/impl/runbook_checks.py`
  - `reports/impl/runbook_checks.txt`
  - `reports/impl/runbook_diff_vs_e2.txt`
  - `reports/impl/wc1_test_refusal.txt`
  - `reports/pushes/impl_wc1_push.txt`
- 来自 7c697d6：
  - `reports/IMPL_REPORT.md`
  - `reports/impl/runbook_checks_report_commit.txt`
  - `reports/impl/step0_r2_diffstat_full.txt`
  - `reports/pushes/impl_docs_push.txt`
  - `reports/pushes/impl_final_checks.txt`
- 来自 dd23a4e：`tasks/E2B_IMPL_RULING_OWNER_MESSAGE.md`
- 本次暂存：
  - `SUBMISSION_NOTE.md`（48776e1 和 7c697d6 也改过它）
  - `reports/impl/make_submission_note.py`
  - `src/metrix_e2b/interpretations.py`
  - `tests/test_testgate.py`
  - reports/ruling/ 下的 7 个新文件：`entry_fields.py`、`entry_fields.txt`、`func_identity_stdout.txt`、`ruling_pytest.txt`、`ruling_smoke.txt`、`smoke/smoke_repo.bundle`、`smoke/smoke_report.json`

**其余核对**
- 三个已推送提交里没有再次暂存的路径，在暂存树中的 blob 都等于 HEAD 的。
- 所有改动正好等于「三个提交的文件」与「本次暂存的改动」的并集。
- `make_submission_note.py`：NOTES 的键与顺序不变。只有 interpretations.py 和 test_testgate.py 两项的说明文字改了；把这两项中和之后，前后 AST 完全相同；注释不变。
- `SUBMISSION_NOTE.md` 只改了第 11、31、56 行：
  - 单元合计「新 33」改为「新 34」，其他数字不变；
  - 两个改动文件的行：本文件 sha256 等于暂存 blob 的 sha256（`cb810497…`、`56c73368…`）；来源 sha256 等于 HEAD 中 E2 源文件的；理由等于暂存的 NOTES；
  - 行数（+152 −6、+34 −30）等于 `git diff --numstat` 的结果；
  - 单元清单（相同 4 / 改 `_check`、`applies` / 新 `_ruling_e2b`；相同 31 / 改两个当前状态测试）与我按 ast 算出的一致。

### R2 interpretations.py：一致（`da_e2b_ruling_r1_b_interp_stdout.txt`，109 项全部一致）

**不变的部分**
- `interpretations_v1b.py` 的 blob 在 45b50f6 和暂存树中都是 `e5538ab4e8f2d3c5cfb366dce1085745005add36`，没有变。
- 下列内容逐值相同：V1_ENTRIES（35）、V1B_ENTRIES（21）、V1B_APPLICABILITY、E2_ENTRIES（13 条，E2-I1 到 E2-I13）、E2_APPLICABILITY（56）、_E2B_OVERRIDES（14）、E2B_APPLICABILITY（69）。
- 我自己用两部分重算的 E2B_APPLICABILITY 与模块中的一致。

**E2B-I1 到 I6**
- id、protocol、text、reason、where 逐字相同。
- 键只多了 `ruling` 一个。
- status 由 `PENDING_REVIEW_GATE` 改为 `ACCEPTED（Review Gate 2026-12-08）`。
- ruling 的内容是 time `2026-12-08 JST`、by `Review Gate (approved by the Owner)`、source `metrix/e2b/tasks/E2B_IMPL_RULING_OWNER_MESSAGE.md`、item `part A item 1`。
- 该出处文件在 HEAD 中存在，类型为 blob（`37cc2f54…`），暂存树中的 blob 相同。

**E2B-I2 的 IM-4 说明**：只有 E2B-I2 带 note，其余五条都没有。note 中的要素与 Owner 消息 A 部分第 2 项逐一对得上：IM-4、t_coarse ≤ 6 × t_fine、不加、不改代码、两组各 240、一组 240、SB2 约 1.97、超过 6 只能来自故障、ST11 用两种检查各自的实测值。

**PENDING 列表**（我自己的读法：status 缺失或等于 PENDING 标记即算待裁决）
- 45b50f6：E2B-I1 到 I6。
- 暂存树：`[]`。
- ENTRIES 共 75 条，只有 E2B-I1 到 I6 这 6 条与 45b50f6 不同。

**模块的其余改动**
- 新增的顶层语句正好是 `ACCEPTED_E2B`、`E2B_RULING_SOURCE`、`E2B_I2_IM4_NOTE` 和 `def _ruling_e2b`，位置在 E2B_APPLICABILITY 与 E2B_ENTRIES 之间。
- 改动的顶层语句只有模块 docstring（只增加了 6 行）和 E2B_ENTRIES。在 AST 层面，每个条目只有 status 和 ruling 两个节点不同。
- 没有删除任何语句。新增 3 行注释，没有删除注释。
- `_ruling`、`_check`、`applies`、`pending`、`pending_problem`、`as_records` 的 AST 都不变。
- 全模块 assert 数量 0→0，raise 数量 3→3，即 IM-4 没有加断言。

### R3 tests/test_testgate.py：一致（`da_e2b_ruling_r1_c_tests_stdout.txt`，17 项全部一致）

**函数层面**
- 函数总数 33 对 33（含嵌套），其中 32 个的 AST 与源码文本都相同。
- 唯一改动的函数是 `test_current_state_refuses_every_test_path`。
- `test_current_state_commands_refuse_and_write_nothing` 完全不变。
- 测试函数 14 对 14，同名同序；装饰器都不变（pytest 收集到 70 个）。
- tests/ 下其余 7 个文件的 blob 都不变。

**改动函数中逐处改变的断言**（其余 5 条语句不变，包括 4 处 `pytest.raises` 拒绝检查）
- `assert INT.pending() == PENDING_E2B` 改为 `assert INT.pending() == []`
- `assert INT.pending_problem() == 'interpretations not yet ruled by Review Gate: ' + ', '.join(PENDING_E2B)` 改为 `assert INT.pending_problem() is None`
- `pend = 'TEST path refused: interpretations not yet ruled by Review Gate: E2B-I1, '` 改为 `pend = 'TEST path refused: '`

**说明文字的改动**
- 该函数的 docstring 改为「已裁决、pending() 为空，拒绝原因不预设」。
- 模块 docstring 中「current state」这一段改写（一处）。
- 模块常量 `PENDING_E2B` 被删除。45b50f6 中只有上面这个函数用它，暂存后已无引用。

**新期望值与暂存代码是否一致**
- 我从暂存源码算出的 PENDING 为空，与 `== []` 一致。
- `pending_problem` 的源码结构是 `open_ids = pending(); if open_ids: return …; return None`，与 `is None` 一致。

### R4 冻结文件：一致（`da_e2b_ruling_r1_d_frozen_stdout.txt`，20 项全部一致）

- `git diff --stat 89c64b0 604bb9a -- <五个文件>` 与 `git diff --stat c97a87e 604bb9a -- PROTOCOL_FROZEN` 都为空。
- 暂存 blob 等于冻结提交中的 blob，暂存 blob 的 sha256 等于工作区文件的 sha256，也等于 PROTOCOL_FROZEN 中的记录。
- PROTOCOL_FROZEN 只被 c97a87e 修改过，其 sha256 为 `1fa6e5645ad0040456fef1de0e4ee823d10b0ea92f56eae8b2a4cda89349727f`。

五个文件的 sha256：
```
7a5901456ea977130cbba5b36cf34d185bdb4812c129db8b2ff8acc1e8cec6ef  metrix/e2b/METRIX_E2B_PROTOCOL.md
03bcdc21b38bd28c1c2e249a3ee46da82bf11276789173d71ad3278532b1454b  metrix/e2b/DATA_MANIFEST.json
ad05c99f56273de061ee692c3f45db7b7f1e163219c40d8bb0e566d864bdeae7  metrix/e2b/SPLIT_MANIFEST.json
339f708f8a11109d1c15fbb47388fd212e8b2c8625b177de1899151f7ac6f9d2  metrix/e2b/DAMAGE_MANIFEST.json
961ef33265e3a5be9278eb8a7b6fb6c1c8d211f40b54800b8fb4d3a0fc0a01e7  metrix/e2b/ARM_SPACE.json
```

### R5 测试证据：一致（`da_e2b_ruling_r1_e_pytest_stdout.txt`，16 项全部一致）

**树的对应**
- `ruling_pytest.txt` 记下的 write-tree 为 `9d3c1afd9de1948513f30acdd48f46fa0b749a72`（是一个 tree 对象），HEAD 为 dd23a4e。
- 它与 604bb9a 在以下路径上的对象相同：
  - src：`89d89005…`
  - tests：`78bc4c89…`
  - run_e2b.py：`cb6c9f54…`
  - .gitignore：`d3e62e27…`
- 两棵树只差 reports/ruling/ 下的 7 个证据文件。
- 记录中代码的工作区与暂存区差异为空。

**测试结果**
- pyflakes 无输出，exit=0。
- pytest 收集 70 个，70 行全部 PASSED，没有 FAILED、ERROR 或 SKIPPED；汇总行为 `70 passed in 115.33s`，exit=0。
- 两个当前状态测试都是 PASSED。
- 收集到的 70 个 id 与我按 ast 在暂存 tests 中找到的 54 个测试函数（展开参数化后为 70）一一对应。

### R6 冒烟证据：一致（`da_e2b_ruling_r1_f_smoke_stdout.txt`，43 项全部一致）

新克隆的步骤：从暂存 blob 导出 bundle，`git clone -q -b metrix-e2 <bundle> /tmp/claude-0/s/616624999877/scratchpad/da_ruling_r1/r6_clone_20261207T160029Z`。

**bundle 与报告副本**
- bundle 的 sha256 为 `60b29acd…`，报告副本为 `836ba5a7…`，都与 `ruling_smoke.txt` 中的记录相同。
- `git bundle verify` 结果为 okay，只有一个 head：`45a31a98…`（refs/heads/metrix-e2），历史 36 个提交，与记录相同。
- 克隆中的 `metrix/e2b/smoke/smoke_report.json` 与入库副本逐字节相同。

**结论**
- `ruling_smoke.txt` 记录的输出是「smoke completed: NOT_TESTED / RESULT: PASS」，exit=0。
- termination_self_check：result PASS，problems、not_produced、not_run 都为空，early_stop 为 null，共检查 37 条记录。
- 冒烟的 GPU 试跑部分为 PASS，stop 为 null。

**refusals**：5 项都是 refused=true，原因如下。
- authorization：`IMPLEMENTATION_FAIL: TEST path refused: metrix/e2b/results/selection_freeze_record.json is not committed at HEAD (protocol 9.5 / ST13: …)`
- evaluate_test：`IMPLEMENTATION_FAIL: TEST is evaluated in formal mode only (smoke mode; protocol 9.5)`
- rag_evaluate_test：`IMPLEMENTATION_FAIL: TEST is evaluated in formal mode only (smoke mode)`
- test_evaluate_command 与 test_generator：returncode 1，最后一行 `RESULT: FAIL`。记录输出中的原文是 `IMPLEMENTATION_FAIL: uncommitted changes in the code (metrix/e2b/src, metrix/e2b/run_e2b.py):`。没有写出任何东西（out 与 stop 文件都不存在，results 的 status 前后都为空）。
- `test_files_under_work` 为 `[]`。

**环境块中的 interpretations**：4 个记录各 75 条，都与我从暂存 interpretations.py 求出的 ENTRIES 完全相等。E2B-I1 到 I6 都是 ACCEPTED（2026-12-08），带 ruling，E2B-I2 带 note，PENDING 为空，说明冒烟运行在裁决后的代码上。4 个记录是：
- `gpu_trial/trial_record.json`
- `results/step1_record.json`
- `results/experiment_record_steps1-9_20261207T153944Z.json`
- `results/experiment_record_steps10-12_20261207T153944Z.json`

**TEST 文件**：历史中共 71 个路径，路径名含 test 或 st10 的有 26 个，正好等于报告的 `synthetic_test_stage` 清单，且都只由合成 TEST 阶段提交 `dd38b62` 写入。合成文件是：
- `audit/st10_test_counts.json`
- `results/st10_record.json`
- `results/test_evaluation_result.json`
- `results/test_details/` 下 23 个：N.json、RAG.json，以及 F-stage1、F-seq、F-rep4、F-rep1、F-cons、A-stage1、A-seq 各 101/202/303 共 21 个

历史中没有 test_qa.jsonl、general_test.jsonl 或 d2_test.jsonl。

**code_commit 与记下的树**
- 冒烟报告和所有非 TEST 记录的 code_commit 都是 dd23a4e，等于 `ruling_smoke.txt` 记下的 HEAD；code_dirty 为 true。
- `ruling_smoke.txt` 记下的 write-tree 是 9d3c1afd，其 src、tests、run_e2b.py 与 604bb9a 相同。
- 记录中的 git status_porcelain 列出 4 个暂存文件，正好等于 `git diff dd23a4e 9d3c1afd` 的结果；未跟踪的只有当时还没暂存的 reports/ruling/。
- 冒烟开始时代码的工作区与暂存区一致，`find -newermt` 没有找到更新的文件。

**附加核对**：冒烟克隆中的五个冻结文件与 89c64b0 中的 blob 相同。

---

### 观察（不构成不一致，不影响结论）

1. 冒烟时代码还没有提交，所以两条 TEST 命令停在第一道检查 code_commit。refusals 里这两项的 `reason` 字段是正则截取的，截到「(」为止，完整原文在同一项的 stdout/stderr 中。已提交代码上的两条命令属于 B 部分第 2 项，会在提交后执行，不在本次范围内。
2. 侧面印证：冒烟中 authorization 的拒绝原因已经从「interpretations not yet ruled」变成下一道检查（selection_freeze_record 未提交），这与 pending() 为空一致。
3. `pend = "TEST path refused: "` 比原来宽松，匹配任何 TEST 路径拒绝。这符合 Owner 消息「拒绝原因不预设」的要求。
4. interpretations.py 模块 docstring 新增的段落里写了「E2B_RULING」，模块中没有这个名字（E2 那一段的「E2_RULING」也是同样写法）。这只是文字问题，不涉及数据。

### 运行后的 `git status --short` 原始输出

```
M  metrix/e2b/SUBMISSION_NOTE.md
M  metrix/e2b/reports/impl/make_submission_note.py
A  metrix/e2b/reports/ruling/entry_fields.py
A  metrix/e2b/reports/ruling/entry_fields.txt
A  metrix/e2b/reports/ruling/func_identity_stdout.txt
A  metrix/e2b/reports/ruling/ruling_pytest.txt
A  metrix/e2b/reports/ruling/ruling_smoke.txt
A  metrix/e2b/reports/ruling/smoke/smoke_repo.bundle
A  metrix/e2b/reports/ruling/smoke/smoke_report.json
M  metrix/e2b/src/metrix_e2b/interpretations.py
M  metrix/e2b/tests/test_testgate.py
?? metrix/e2b/audit/da_e2b_ruling_r1_a_paths.py
?? metrix/e2b/audit/da_e2b_ruling_r1_a_paths_stdout.txt
?? metrix/e2b/audit/da_e2b_ruling_r1_b_interp.py
?? metrix/e2b/audit/da_e2b_ruling_r1_b_interp_stdout.txt
?? metrix/e2b/audit/da_e2b_ruling_r1_c_tests.py
?? metrix/e2b/audit/da_e2b_ruling_r1_c_tests_stdout.txt
?? metrix/e2b/audit/da_e2b_ruling_r1_d_frozen.py
?? metrix/e2b/audit/da_e2b_ruling_r1_d_frozen_stdout.txt
?? metrix/e2b/audit/da_e2b_ruling_r1_e_pytest.py
?? metrix/e2b/audit/da_e2b_ruling_r1_e_pytest_stdout.txt
?? metrix/e2b/audit/da_e2b_ruling_r1_f_smoke.py
?? metrix/e2b/audit/da_e2b_ruling_r1_f_smoke_stdout.txt
?? metrix/e2b/audit/da_e2b_ruling_r1_lib.py
?? metrix/e2b/audit/da_e2b_ruling_r1_lib_stdout.txt
?? metrix/e2b/reviews/tree-604bb9a33a25/
```

我新增的只有 `metrix/e2b/audit/da_e2b_ruling_r1_*` 这 14 个未跟踪文件。`metrix/e2b/reviews/tree-604bb9a33a25/` 在我开始之前就存在，是 Executor 的审查目录，我没有改动。审查结束后 `git write-tree` 仍为 604bb9a，`git diff --quiet` 的 exit=0，所以暂存区与已跟踪文件都没有变化。没有提交，也没有推送。临时克隆在 `/tmp/claude-0/s/616624999877/scratchpad/da_ruling_r1/`，在仓库之外。

结论：PASS