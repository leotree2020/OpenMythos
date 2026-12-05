## data-auditor：E1-V1B 实现阶段裁决补丁，第 1 轮数据审计

**结论：A、B、C、D 四项全部复算一致，结论 PASS。另有一处需提请 Review Gate 确认：TEST 两条命令的拒绝原因与裁决措辞「拒绝的原因应为缺少批准」不一致（见 B(4)）。我判断这一处不构成 BLOCK，理由也写在 B(4)。**

- 审计对象：暂存树 6e7a7e4efb642cdba7a1993a6f19d0912c05a4bd（HEAD f05fe702f028b6362b83f1eff9d18e091aae0f9d，父提交 ef3b7f6edc3f0ab2f25cde805403c9b587a11615）。
- 运行环境：主机 vm，Claude Code 云端容器，只用 CPU，没有 GPU，没有加载权重，没有读取任何 TEST。
- 独立性：所有脚本只用标准库，没有 import、调用或复制 Executor 的代码。源码一律从 git 对象读取，用 `ast` 解析。
- 只读：Executor 的克隆只用 rev-parse、diff、log、cat-file、ls-tree、config --get 读取，再加文件读取；没有在其中运行 status 或 fetch。
- 临时文件：bundle 克隆在 /tmp/da_ruling_r1_bundle_*，用完已删。开头我在会话 scratchpad 里临时写过两个查看用文件（da_pipeline_view.py、da_test_data_view.py），已删除，不在 Executor 的克隆里。

所有脚本以 `python3 -I metrix/e1-v1b/audit/<脚本>.py > <脚本>_stdout.txt` 运行。各项给出命令、关键原始输出和与 Executor 是否一致；完整 stdout 见各 `_stdout.txt` 文件。

### A. 改动范围与 interpretations.py
**1. A(1)、A(2)**：脚本 `da_ruling_r1_a_scope.py`，32 项检查，0 失败，RESULT: PASS。
- `git diff --name-status HEAD TREE` 列出 12 个路径：
  - interpretations.py 和三个测试文件（M）；
  - SUBMISSION_NOTE.md（M）；
  - reports/impl_ruling/ 下 7 个记录（A）。
- `62f80ab..TREE` 共 216 个路径，全部在 metrix/e1-v1b/ 下。`git diff --name-only 62f80ab TREE -- . ':(exclude)metrix/e1-v1b'` 输出为空。
- 以下文件在 62f80ab、HEAD、TREE 三处的 cat-file sha256 逐个相同：
  - 协议文件：827cd6aa…；四个 JSON：2a35d40c…、667943a5…、5a05e5e7…、0e793349…；
  - PROTOCOL_FROZEN：4aa8a2ab…；
  - 两个 agent 定义：d86e5515…、5a38f86a…。
- 三个目录的全部文件逐字节相同，tree id 也相同：
  - metrix/e1-pilot/：1624 个文件，tree a3e56eadf7e4；
  - metrix/e1-v1/：775 个文件，tree d09b527a1568；
  - .claude/agents/：2 个文件。
- 五个冻结文件等于冻结提交 cad9de8 中的版本，也等于 PROTOCOL_FROZEN 中的 sha256 行。v1 协议行 df710d1c 也一致。
- src/ 与 run_v1b.py 中只有 `M src/metrix_e1v1b/interpretations.py`（HEAD..TREE 与 PARENT..TREE 都是）。
- 与 Executor 一致。

**2. A(3)、A(4)**：脚本 `da_ruling_r1_a_interp.py`，43 项检查，0 失败，RESULT: PASS。
- 21 个 status：
  - 在 HEAD 中都是 `Name(PENDING)`；
  - 在 TREE 中都是字符串字面量。字节为 `22 41 43 43 45 50 54 45 44 ef bc 88 … ef bc 89 22`，即含 U+FF08 / U+FF09 的全角括号。
- id、where、protocol、text、reason 逐字相同，键的顺序也相同。
- 把 21 个 status 换成同一占位符后，整个模块的 ast.dump 在 HEAD 与 TREE 中相同，sha256 都是 534c77b0…。V1_ENTRIES、V1B_APPLICABILITY、ENTRIES、PENDING、V1_SOURCE 各自也相同。
- 字节级逐行比对：只有 21 行不同，每行只是 `"status": PENDING` 换成了新的字面量。
- interpretations.py 没有任何 import。
- 我按模块自己的规则（ENTRIES 中 status 缺省为 PENDING 且等于 PENDING 的 id）算出的期望值：
  - HEAD：pending() 为 21 个 V1B id；
  - TREE：pending() = []，pending_problem() = None；
  - TREE 的状态分布：ACCEPTED（Review Gate 2026-11-29）33 条、ACCEPTED（Review Gate 2026-12-02）2 条、ACCEPTED（Review Gate 2026-12-05）21 条。
- smoke.txt 记录的是 `pending(): []` 和 `pending_problem(): None`，与期望值一致。
- 这条命令在冒烟克隆中运行。依据是它前一条 `git rev-parse HEAD:metrix/e1-v1b/src` 打印的是 TREE 的 cde0edb5，而不是 f05fe70 的 02d20f7f。
- 与 Executor 一致。

### B. 冒烟
**1. B(1)–B(3)**：脚本 `da_ruling_r1_b_smoke.py`，55 项检查，0 失败，RESULT: PASS。

**(1) 克隆与补丁**
- smoke.txt 记录的克隆 HEAD 的 tree 与 `git rev-parse TREE:<path>` 相同：src cde0edb5、run_v1b.py 0e637bd6、tests 2628e671。
- 克隆 HEAD 是 a33b70f，唯一的父提交是 f05fe70。
- `git -C <克隆> diff --name-status f05fe70 HEAD` 正好是那 4 个文件，blob 与 TREE 相同。
- ruling_patch.diff 的 sha256 为 bfb4aff4…，与记录相同；它与 `git diff --binary HEAD TREE -- <4 个文件>` 逐字节相同。
- 克隆的 origin 是本地裸仓库，路径以 …/leotree2020/OpenMythos.git 结尾，不是网络地址。分支 tip 等于克隆 HEAD，克隆不是 shallow。

**(2) bundle**
- bundle 的 sha256 为 6d7ddc47…，等于 smoke.txt 的记录，也等于工作区文件。
- 克隆后共 39 个提交，与 smoke.txt 中的 log 完全相同，按以下顺序出现：
  - 冻结文件、段 T、第 1–5 步、段 1 结束；
  - 第 6 步的 F_d0、S、Y；第 7 步的 Gate 0；第 7a 步的 L 选择；
  - 第 8 步的 F、A、L；第 9 步的选择冻结记录；
  - 两份实验记录、合成 TEST 阶段、smoke report。
- 段 1–7 都结束了。段 1 有自己的提交；段 2–7 在 smoke.txt 中是 "equal to HEAD, nothing to commit"，它们结束时的提交里都有 results/gpu_clock.json 和 results/device_ledger.json。
- 段 T 与第 1–9 步的 36 个记录文件都在 HEAD，两份实验记录也都在。
- 在所有提交、所有对象路径和工作区中，都没有名为 test_qa.jsonl、general_test.jsonl、d2_test.jsonl 的文件。
- 70 个 JSON 记录（不含四个冻结 JSON）的 label 都是 'SMOKE — NOT A RESULT'，mode 都是 smoke。LABEL.txt 带冒烟标签，所有提交说明都含 "SMOKE (not a result)"。

**(3) 拒绝记录**
- smoke_report.json 在 bundle 中与在 reports/impl_ruling/smoke/ 下逐字节相同，sha256 为 e28c278e…。
- 四个拒绝都是 refused True，记录中都不含 "interpretations not yet ruled"，也不含任何 V1B id：

| 项 | 拒绝原因原文 |
|---|---|
| test_generator（exit 1，ImplementationFail） | `IMPLEMENTATION_FAIL: TEST path refused: metrix/e1-v1b/results/gate0_record.json is not committed at HEAD (protocol 9.5 / ST13: TEST only after the records are committed and pushed)` |
| authorization | 同上 |
| test_evaluate_command（exit 1，没有 traceback） | 同上 |
| evaluate_test | `IMPLEMENTATION_FAIL: TEST is evaluated in formal mode only (smoke mode; protocol 9.5)` |

- test-generate 的 --out（step10_refused_out）不存在。
- test-evaluate 前后 results 的状态都是 ''。克隆的工作区和 HEAD 中都没有标记文件。
- test_files_under_work = []。
- steps10-12 实验记录中的 smoke_refusals 与 report 中的相同。
- 与 Executor 一致。

**2. B(4)**：脚本 `da_ruling_r1_b4_refusal_path.py`，25 项检查，0 失败，1 条 NOTE，RESULT: PASS。

**拒绝步骤（来自 TREE 的代码）**
- authorize 的检查顺序：`INT.pending_problem` → `check_checkout` → `_records` → `AP.require(test_generation)`。
- `_records` 依次读取 Gate 0、Gate D、选择冻结记录。
- `_pushed` 把 `R.NotCommitted` 转成 `_refuse`；`pushed_record` 先读 `committed_json(..., "HEAD")`。
- 我把代码中的格式串逐层套起来，得到期望原因 `IMPLEMENTATION_FAIL: TEST path refused: metrix/e1-v1b/results/gate0_record.json is not committed at HEAD (...)`。用到的格式串：`'%s is not committed at %s'`、`'%s (protocol 9.5 / ST13: …)'`、`'TEST path refused: %s'`、`'%s%s: %s'`。
- generate_test 的顺序：code_commit → --out 在仓库外 → commit/push 前提 → 没有 ST10 记录 → authorize。--out 要到 authorize 和 ST12 之后才创建。
- test_evaluate 的顺序：formal → code_commit → start_checks → refuse_if_test_evaluated → authorize。run_test_evaluate 遇到没有停止码的 ProtocolStop 时只写日志就返回，不写实验记录。
- evaluate_model 在 split="test" 时第一项检查就是 formal-only，在任何授权检查之前。

**克隆的状态（只读核对）**
- 代码已提交：smoke.txt 中跑冒烟前后 status 都为空，code_dirty False；当前工作区的 src 也等于 HEAD，共 30 个文件。
- 仓库 id 是 leotree2020/OpenMythos，分支名等于 TARGET_SPACE.json 中的值。
- 克隆中没有以下文件（HEAD 和工作区都没有）：st10_record、gate0、gate_d、selection_freeze、test_evaluation_result、marker、step1。
- approvals/ 下只有 01_implementation_task_order.md 和 TEMPLATE.md。

**结论**
- 两条命令都在 authorize → `_records` 读第一个记录（Gate 0）时拒绝，原因是「Gate 0 记录未在 HEAD 提交」。
- 由代码推出的原因与 (3) 中的四条原文逐字相同。

**与裁决措辞不一致的地方**
- 裁决第 2 项写「拒绝的原因应为缺少批准」，实际原因是缺少已推送的记录，不是缺少批准。
- 在代码顺序中，test_generation 的批准要等三个记录都读完才检查；test_evaluation 的批准在 begin_test_evaluation 中，更晚。
- 这个克隆里记录和批准都没有，所以「缺少批准」对这个状态是成立的，但它不是代码给出的原因。
- 冒烟走不到「缺少批准」这一步：
  - `_pushed` 要求 formal 模式、本冻结提交、Gate 0 PASS、Gate D PASS 的记录，并且在代码仓库中；
  - 冒烟的记录是 smoke 模式、NOT_TESTED，放在另一个仓库。
  - 要让原因变成缺少批准就得改代码，而裁决第 6 项禁止这样做。
- 「不再是 pending() 非空」这一半成立。

**不作为 BLOCK 的理由**
- Executor 的记录与代码一致，没有任何地方声称原因是缺少批准；测试的 docstring 写的是「records … and no approval」。
- TEST 照样拒绝，什么也没写，不影响 C1 防范对象。
- 本补丁范围内无法修复。

**需要做的**
- Executor 在报告中原文写出上面的拒绝原因，不要写成「缺少批准」。
- 由 Review Gate 确认这是否满足验收第 2 项；如果不满足，需要另行裁决：改代码顺序，或者改验收措辞。

### C. 测试
**C(1)、C(2)**：脚本 `da_ruling_r1_c_tests.py`，21 项检查，0 失败，1 条 NOTE，RESULT: PASS。

**C(1) pytest.txt**
- 末尾是 `422 passed in 3156.14s (0:52:36)` 和 `exit=0`：只有 passed，没有 failed、error、skipped。
- `git diff --name-status 7820a79b… TREE -- src tests run_v1b.py` 输出为空。
- 测试函数数量（ast）：HEAD 和 TREE 都是 262 个，其中参数化 40 个。
- 422 与上一次全量测试（wc2_pytest.txt）相同。那份记录的 write-tree 0ab13994 不在本仓库的对象库中，所以我改为比对工作提交 1675c13 的 tests，与 HEAD 相同。这一项是我自己加的交叉核对，不是指令要求。

**C(2) old_tests_on_new_code.txt**
- 旧测试文件的 blob 等于 HEAD 中的（2b39bf9d、fdce54dc），使用的 interpretations.py 等于 TREE 中的（9978e64a）。
- 结果："3 failed, 24 passed"。失败的三个测试：
  - test_damage_data::test_v1b_interpretations_are_pending；
  - test_damage_data::test_a_pending_interpretation_refuses_every_test_path；
  - test_testgate::test_current_state_refuses_test_generation。
- 失败都在 `assert e["status"] == INT.PENDING` 或 `assert INT.pending()`。
- 同步后："27 passed"，write-tree 75f65e4f 与 TREE 相同。
- 我用 ast 比对 HEAD 与 TREE 的三个测试文件，代码（去掉 docstring 后）有改动的是：
  - 重命名一处：are_pending → after_the_ruling_of_2026_12_05；
  - 代码修改两处：a_pending…、current_state…。
  - 这正好与三个失败测试一一对应。
- 其余只改了 docstring：test_test_builders_refuse_in_the_current_state、test_14_on_a_real_smoke_output，以及 test_testgate.py 的模块 docstring。import 与函数顺序都没变。
- 与 Executor 一致。

### D. SUBMISSION_NOTE.md
脚本 `da_ruling_r1_d_note.py`，9 项检查，0 失败，RESULT: PASS。
- 55 行的「本文件 sha256」全部等于 TREE 中的 blob。
- 我另外核对了以下各项，都一致：
  - 来源 sha256 等于 a8de7a43 中的 blob；
  - 「原样复制」与是否逐字节相同一致；
  - 「行数」与 `git diff --numstat` 一致；
  - 合计行 6/46/3/55 一致；
  - 表中的文件集合与树中对应的文件集合相同。
- 与 HEAD 的 note 相比，变化的行正好是 interpretations.py、test_damage_data.py、test_run_v1b.py、test_testgate.py。这些行里只有「本文件 sha256」和「行数」两列变了，表格以外的 17 行相同。
- 与 Executor 一致。

### 登记（MINOR，不作为 BLOCKER）
1. **B(4) 的措辞不一致**：见上，需提请 Review Gate 确认。
2. **状态改变后过时的文字**：裁决第 5、6 项不允许改，以下几处已与现状不符：
   - interpretations.py 模块 docstring 第 15–18 行：「each is PENDING until Review Gate rules on it」；
   - test_data.py docstring 第 9–11 行：「and the V1B interpretations are PENDING」；
   - RUNBOOK_A100_V1B.md 第 10 行：「实现阶段登记的 V1B-I1–V1B-I21 都是 PENDING…」。
3. **测试的副作用**：pending() 变空后，两个「current state」测试会走到 check_checkout，在测试所在的仓库对 origin 执行 `git fetch`。测试结果是 BLOCKED 还是 IMPLEMENTATION_FAIL，取决于 HEAD 是否为远端最新提交；两种结果都满足断言。这超出防范对象的范围，供 code-reviewer 参考。
4. **logrun.sh 不记录工作目录**：pending() 命令的运行目录是从前一条命令的输出推断的。两个可能的目录都给出 TREE 版本的模块，不影响结论。

### 文件
所有文件都在 /home/user/OpenMythos/metrix/e1-v1b/audit/：
- 共用库：da_ruling_r1_lib.py
- 6 个脚本，每个都有同名的 `_stdout.txt`：
  - da_ruling_r1_a_scope.py
  - da_ruling_r1_a_interp.py
  - da_ruling_r1_b_smoke.py
  - da_ruling_r1_b4_refusal_path.py
  - da_ruling_r1_c_tests.py
  - da_ruling_r1_d_note.py
- da_ruling_r1_git_after.txt：git status 原文，另附 `git diff --cached --binary` 与 `git diff --binary HEAD TREE` 的 sha256，两者都是 4410d32a…，说明暂存区仍是被审计的树。

### 运行后的 `git --no-optional-locks status --short` 原始输出
```
M  metrix/e1-v1b/SUBMISSION_NOTE.md
A  metrix/e1-v1b/reports/impl_ruling/env_and_inputs.txt
A  metrix/e1-v1b/reports/impl_ruling/old_tests_on_new_code.txt
A  metrix/e1-v1b/reports/impl_ruling/pytest.txt
A  metrix/e1-v1b/reports/impl_ruling/smoke.txt
A  metrix/e1-v1b/reports/impl_ruling/smoke/smoke_repo.bundle
A  metrix/e1-v1b/reports/impl_ruling/smoke/smoke_report.json
A  metrix/e1-v1b/reports/impl_ruling/submission_note.txt
M  metrix/e1-v1b/src/metrix_e1v1b/interpretations.py
M  metrix/e1-v1b/tests/test_damage_data.py
M  metrix/e1-v1b/tests/test_run_v1b.py
M  metrix/e1-v1b/tests/test_testgate.py
?? metrix/e1-v1b/audit/da_ruling_r1_a_interp.py
?? metrix/e1-v1b/audit/da_ruling_r1_a_interp_stdout.txt
?? metrix/e1-v1b/audit/da_ruling_r1_a_scope.py
?? metrix/e1-v1b/audit/da_ruling_r1_a_scope_stdout.txt
?? metrix/e1-v1b/audit/da_ruling_r1_b4_refusal_path.py
?? metrix/e1-v1b/audit/da_ruling_r1_b4_refusal_path_stdout.txt
?? metrix/e1-v1b/audit/da_ruling_r1_b_smoke.py
?? metrix/e1-v1b/audit/da_ruling_r1_b_smoke_stdout.txt
?? metrix/e1-v1b/audit/da_ruling_r1_c_tests.py
?? metrix/e1-v1b/audit/da_ruling_r1_c_tests_stdout.txt
?? metrix/e1-v1b/audit/da_ruling_r1_d_note.py
?? metrix/e1-v1b/audit/da_ruling_r1_d_note_stdout.txt
?? metrix/e1-v1b/audit/da_ruling_r1_git_after.txt
?? metrix/e1-v1b/audit/da_ruling_r1_lib.py
?? metrix/e1-v1b/reviews/tree-6e7a7e4efb64/
```
暂存的 12 项与审计开始时相同。reviews/tree-6e7a7e4efb64/ 是 Executor 原有的未跟踪目录。我写的只有 audit/ 下 da_ruling_r1_* 这 14 个未跟踪文件。

结论：PASS