# data-auditor round 2, staged tree fa25b15c3ede26cd058fabe42ef5518d4ef0e964 (stage C patch work commit; last round)
# raw report extracted unchanged by metrix/e1-pilot/reports/round6/review_extract.py from data-auditor_round2_transcript.jsonl
---
## data-auditor 审查：阶段 C 补丁工作提交，暂存树 fa25b15c（第 2 轮，本提交的最后一轮）

**结论：6 项都与预期一致，没有 BLOCKER，也没有须修复的 MAJOR。**
- 演练的三个数是：比对 27,375 项、不一致 0、清单缺项 0，与第 1 轮完全相同。
- 第 1 轮我登记的 MINOR 1、2、3 已解决；MINOR 4 与 42 项 wall-clock 副本差保持登记。
- 按 metrix/CLAUDE.md 第 10 节，data-auditor 的 PASS 仅作参考。

**定义与对象**
- 已读仓库中的 `.claude/agents/data-auditor.md`，按它执行。它的 tools 行（Read, Grep, Glob, Write, Bash）与已加载的定义一致。
- HEAD 为 `5a6ac2b1…`。运行前后 `git write-tree` 都是 `fa25b15c3ede26cd058fabe42ef5518d4ef0e964`，工作区等于暂存区。

**运行环境**：主机 vm，Claude Code 云端容器，只用 CPU，Python 3.13.18（scratchpad/venv）。
- 只读了随机小模型的冒烟 checkpoint，没有加载真实模型权重。
- 没有生成、读取或统计任何 TEST。
- 全部用 `-I -B` 运行，没有写 pyc；src 下 pyc 的时间戳早于本次运行。

**防范对象**按 IMPL_C1_RULING 原文判定：范围外的边缘情况记为 MINOR。

**命令**（一条命令按顺序跑完全部检查）：
`bash metrix/e1-v1/audit/ic2r2_run_all.sh <venv python> <scratch>/smoke_c2r2 <scratch>/ic2r2_run <scratch>/inputs`

运行日志 `metrix/e1-v1/audit/stdout/impl_c2/ic2r2_run_log.txt` 记录了三个阶段，以及每个脚本的 sha256：
1. **克隆之前**：读 --work、裸仓库的 run 记录、本仓库 results/，以及已提交的第 1 轮与阶段 C 的 bundle。
2. **克隆**：克隆到 `metrix/e1-v1/audit/tmp_drill_clone_c2r2`，HEAD 为 `3336f0f8…`，34 个提交。
3. **克隆之后**：只读克隆，外加本仓库的代码、报告、冻结文件、我第 1 轮的 stdout，以及克隆前写入 scratch 的值。

正式运行之前，各脚本曾在 scratch 中、已提交 bundle `c2/smoke_r2` 的克隆上试跑过；正式记录只算上面这一次运行。第 1 轮的 `ic2_*.txt` 与 `termination_check_c2.txt` 没有被覆盖（后者 sha256 仍为 `51409f48…`）。

### 1. 终止前核对的演练（协议第 14 节第 (1)(2) 项；裁决第 2 项）
- **脚本**：`termination_check_c2r2.py`。检查与第 1 轮的 `termination_check_c2.py` 相同（后者未改），只改了 docstring 与输出文件名。
- **stdout**：`stdout/impl_c2/ic2r2_termination_check.txt`；另一进程重跑，stdout 逐字节相同。
- **结论文件**：`metrix/e1-v1/audit/termination_check_drill_c2r2.md`。
- **预期**：沿用第 1 轮的独立规则，只依据协议文本与冻结 JSON。
  - TEST 与 DEV 的每道 D2 题，都由 4 个字母分数与 `answer_index` 重算：正确选项的分数须严格高于其余三个。重算结果逐行与 `correct` 比对。
  - 没有有效序号的行计数，预期 0。
- **实际**：
  - `RESULT termination check …: compared 27375 items, 0 mismatches; reported_values list (protocol 14 (1)): 3382 present, 0 missing`
  - `D2 rows TEST …: 4; … recomputed … and compared row by row with the recorded flag: 4; rows where the flag would have to stand in (no valid answer_index): 0`
  - DEV：428 / 428 / 0
  - `TERMINATION CHECK: PASS`
- **三个数**：比对 27,375 项，不一致 0，清单缺项 0。没有需要逐条列出的不一致或缺项。用标志代替的行数为 0。
- **与第 1 轮比较**（`ic2r2_1b_vs_round1.py`，stdout `ic2r2_1b_vs_round1.txt`）：
  - 三个数、每个类别的项数、3382/0、两行 D2 都相同：`the drill's numbers identical`。
  - 差异来源：两次冒烟提交的记录各有 45 个 JSON 文件、120,177 个叶子，其中 1,295 个不同。不同的全是运行相关的元数据：
    - 计时，例如 `log/#/seconds` 786 个、`evaluation_seconds` 102 个、`wall_seconds`，以及预检计时与 ST11 估计；
    - 峰值内存、开始时间；
    - --work 路径（`smoke_c2` 变为 `smoke_c2r2`）；
    - 提交哈希，以及 margin 所指 Gate D 记录的 sha256；
    - experiment_id、冒烟时的 git status；
    - 实验记录中复制的 V1-I32、V1-I33 文字。
  - 逐单位值、汇总值、iso、结论词、状态与数据哈希都没有差异。16 个 checkpoint 的 B25 与第 1 轮相同。
  - 演练脚本不读 termination.py，所以本轮的改动不改变项数。
- **灵敏度**（`ic2r2_7_mutation.txt`）：埋入的 5 种改动全部被报出，`RESULT … PASS`。
- **额外一致性检查**：10,195 项，42 项差异。这是已登记的 wall_seconds 副本差，MINOR，与第 1 轮相同。
- **结论：一致。**

### 2. 人造序列的设计运行
- **脚本**：`ic_w2_2_synthetic.py`（未改）与 `ic2r2_2_compare.py`。
- **stdout**：`ic2r2_2_synthetic.txt`、`ic2r2_2_compare.txt`。
- **预期**：synthetic.py 不在第 2 轮 diff 中，所以 outputs 应能从 inputs 全部重算，且与第 1 轮逐字节相同。
- **实际**：
  - `RESULT designed run: compared 11554 items, 0 mismatches`
  - `synthetic_gate_m.json sha256: round 1 e6e12857… , round 2 e6e12857… , byte-identical: True`；与阶段 C 也相同。
  - 我的重算 stdout 与第 1 轮相同：89 行，`identical: True`。
- **比对 11,554 项，不一致 0，与第 1 轮相同。结论：一致。**

### 3. TEST 隔离（`ic2r2_3_testiso.txt` 58 项 0 问题；`ic2r2_1_precheck.txt` 41 项 0 不一致）
**(a) 冒烟中没有 TEST**
- --work 下 684 个文件，`named like a TEST file: none`。
- t5 冒烟日志中 find 结果为 `wc -l -> 0`；results/ 的状态在冒烟前后都是 `['', '']`。
- 本仓库 results/ 不存在，未被跟踪，`git log --all` 中也没有。
- 克隆中没有 TEST 名的文件；`test_files_under_work: []`。
- TEST details 中没有文本、id 或 prompt 字段。

**(b) test_evaluate 与第 1 轮的检查一致，按本树行号重核**
- 调用顺序：code_commit 1299 < 授权 1302 < 读 TEST 1307 < cpu_base_model 1314 < verify_checkpoint_hashes 1319 < ST7 1326 < 标记 1332 < 评测 1339。
- 只有 `testgate.begin_test_evaluation` 写标记。
- 无码停止在 final_record 之前返回。

**(c) D2 正确选项的序号**
- `write_test_detail` 只有两个调用点：`pipeline.test_evaluate`（标记写出并评测之后）与 `synthetic.test_stage`（只在冒烟中）。
- ST10 记录与标记中都没有逐题答案。

**冒烟中的拒绝**
- 生成器在 `test_data.py line 107 'TG.code_commit(root)'` 拒绝，早于授权（第 116 行）与第一次读 TEST（第 123 行），`out_exists False`。
- test-evaluate 在 code_commit 处拒绝。

**新增 (h)：第 2 轮的改动没有开出读取或生成 TEST 的新路径**（536eec00 → fa25b15c）
- 改动的代码与测试只有 termination.py、interpretations.py、pipeline.py 与 tests/test_termination.py。
- pipeline.py、interpretations.py：把字符串置空后 ast 相同，即只改了文字。
- termination.py：改动的函数是 check、early_stop、gone、main，新增调用只有 `step_of`。
  - 读文件的调用集合与第 1 轮相同。
  - TEST 文件名只作为 ST10 记录 `files.get(...)` 的键出现（第 1 轮已有），不作为路径。
  - 没有 read_jsonl、test_data、标记、commit、push 或 write。
- termination 只被 `pipeline.run_smoke` 与 termination-check 命令调用。

**结论：一致。**

### 4. 裁决第 4 项的动态核对（`ic2r2_5_earlystop.py`，stdout `ic2r2_5_earlystop.txt`）
**预期如何得出**：
- 每个文件属于哪一步，按协议第 10 节由我自己列表：Z0、P+ 第 4 步；F、S、Y 第 6 步；L、A 第 8 步；第 10–12 步的实验记录为第 10 步。
- 停在第 k 步时：第 k 步之前各步的项与 `records_written` 所列的项必须存在。
- 其余不存在的项按（条目, 文件）列为 NOT_PRODUCED，并写明 step。
- reason 按修订后的 V1-I33 与调用文字推出：
  - s == k：“the stop step (partially executed): the stopped command wrote no such record”；
  - s > k：“step s not executed”。
- 无码停止：FAIL，问题写明 “without a stop code”，且没有其它问题。

**被测对象与比对方式**：进程内的 `termination.check` 和 `run_v1.py termination-check --root`。
- 逐条比对（value, file, step, reason）与停止的 step/code/status。
- CLI 的 NOT_PRODUCED 行逐行按开头的文件与结尾的 reason 和停止字段匹配。

**结果**：`39 comparisons, 0 not as expected`。

| 用例 | 预期 / 实际 | NOT_PRODUCED 预期 / 实际（停止所在步骤 / 未执行步骤） |
|---|---|---|
| P1：ST11，第 2 步 | PASS_EARLY_STOP / 相同 | 31 / 31（0 / 31） |
| P2：ST3，第 6 步 | PASS_EARLY_STOP / 相同 | 21 / 21（8 / 13：F-202/303、S、Y 为停止所在步骤；gate0 为 step 7 …） |
| P3：test-generate 的 ST10，第 10 步 | PASS_EARLY_STOP / 相同 | 3 / 3（1 / 2） |
| P4：标记前的 ST10，第 11 步 | PASS_EARLY_STOP / 相同 | 2 / 2（2 / 0） |
| P5（新增）：第 8 步训练中途的 ST6，L-101 已写出 | PASS_EARLY_STOP / 相同 | 10 / 10（5 / 5） |
| N1–N7（同第 1 轮） | FAIL / FAIL，CLI 退出码 1 | — |
| C1：崩溃，code/status 为 None，第 6 步 | FAIL / FAIL | 问题恰为 1 条 “…a stop without a stop code (crash: KeyError…)…”，CLI 也有同一条 |
| C2：无码的 BLOCKED，第 6 步 | FAIL / FAIL | 同上 |
| C3（新增）：标记后崩溃，第 11 步 | FAIL / FAIL | 同上 |

- P1–P5：CLI 退出码为 0，最后一行 `RESULT: PASS`；清单与 reason 逐条相同。
- 构造用的副本在 `metrix/e1-v1/audit/tmp_early_c2r2/`。
- **结论：一致。**

### 5. 裁决第 5 项（checkpoint 在本轮冒烟上重做）
- **脚本**：`ic2_4_ckpt_hashes.py`（自写 B25）、`ic2_4b_verify_driver.py`（被测对象为 `pipeline.verify_checkpoint_hashes`），都未改，按第 1 轮重用。
- **stdout**：`ic2r2_4_ckpt_hashes.txt`、`ic2r2_4b_verify_driver.txt`。
- **自写 B25**：`17 comparisons (16 checkpoint files), 0 mismatches`，都是 float32，Z0 的 B25 等于 N。
- **被测对象**：`12 cases, 0 not as expected`。
  - (A) 原样：15 个哈希都等于我的值。
  - (B) 文件中间改一个字节：`ProtocolStop stop=None status='BLOCKED' message='BLOCKED: TEST not started (no marker written)…'`。
  - (C)–(I3) 与第 1 轮相同，全部符合预期。
- 改动的副本放在 scratch，原文件未动。
- **结论：一致。**

### 6. 数据
- **stdout**：`ic2r2_1_precheck.txt` (b)（克隆前，由 `smoke_c2r2/data` 算出）与 `ic2r2_6_data.txt`（`ic_w2r2_4_data.py`）。
- 九个文件的规范化 SHA-256 都等于 PROTOCOL_FROZEN、DATA_MANIFEST、step1_record files 与 env 中的值。例如 `facts.jsonl 4eeee6d1…`、`d2_dev.jsonl f40c146a…`。
- 三个内容哈希、五个冻结文件、输入文件也都相符。
- `RESULT data hashes: 48 comparisons, 0 mismatches`。
- **结论：一致。**

### 审查对象（`ic2r2_0_object.txt`）
- 测试树 054ef07c 与审查树只差 7 个第 2 轮原始输出文件。
- provenance_check_r2、t4、t5 的 `git write-tree` 都是 054ef07c；t5 在冒烟前后各一次，也都是 054ef07c。冒烟时工作区没有未暂存的代码改动。
- smoke_report.json `e0f7339e…` 与克隆中的那份逐字节相同；bundle `f70e2b43…` 的各个 head 都等于克隆的 HEAD。
- 结果：`RESULT: PASS`。

### 第 1 轮 MINOR 的去向，以及本轮的登记
- **已解决**：
  - MINOR 1：t5 的 write-tree 成功，前后都是 054ef07c。
  - MINOR 2：崩溃与无码停止现在为 FAIL（C1–C3）。
  - MINOR 3：V1-I33 已改写为“步骤记录与 run 记录”，与代码一致。
- **保持登记（MINOR，不须修复）**：
  - (a) 标记之后停止时，未提交的 test_details 会因 (a) 不满足而得到 FAIL。方向是保守的。
  - (b) 实验记录中 42 项 wall_seconds 副本差。
  - (c) 演练脚本只覆盖全部步骤完成的情形；正式早停时需要一个只重算已执行步骤的版本。
- 本轮没有新的 MAJOR 或 MINOR。

### 写入的文件（都在 metrix/e1-v1/audit/ 下）
- **脚本**：
  - `/home/user/OpenMythos/metrix/e1-v1/audit/ic2r2_0_object.py`
  - `/home/user/OpenMythos/metrix/e1-v1/audit/ic2r2_1_precheck.py`
  - `/home/user/OpenMythos/metrix/e1-v1/audit/ic2r2_1b_vs_round1.py`
  - `/home/user/OpenMythos/metrix/e1-v1/audit/ic2r2_2_compare.py`
  - `/home/user/OpenMythos/metrix/e1-v1/audit/ic2r2_3_testiso.py`
  - `/home/user/OpenMythos/metrix/e1-v1/audit/ic2r2_5_earlystop.py`
  - `/home/user/OpenMythos/metrix/e1-v1/audit/ic2r2_7_mutation.py`
  - `/home/user/OpenMythos/metrix/e1-v1/audit/ic2r2_run_all.sh`
  - `/home/user/OpenMythos/metrix/e1-v1/audit/termination_check_c2r2.py`
- **结论文件**：`/home/user/OpenMythos/metrix/e1-v1/audit/termination_check_drill_c2r2.md`
- **完整 stdout**：`/home/user/OpenMythos/metrix/e1-v1/audit/stdout/impl_c2/ic2r2_*.txt`，共 13 个文件，含运行日志 `ic2r2_run_log.txt`。
- **临时目录**（不提交，请 Executor 移出仓库）：
  - `/home/user/OpenMythos/metrix/e1-v1/audit/tmp_drill_clone_c2r2/`
  - `/home/user/OpenMythos/metrix/e1-v1/audit/tmp_early_c2r2/`
- `reviews/tree-fa25b15c…/` 在我运行之前就已存在，不是我写的。

### 运行后的 `git status --short`
```
M  metrix/e1-v1/RUNBOOK_A100_V1.md
M  metrix/e1-v1/reports/impl/PROVENANCE.md
A  metrix/e1-v1/reports/impl/c2/provenance_check.py
A  metrix/e1-v1/reports/impl/c2/provenance_check.txt
A  metrix/e1-v1/reports/impl/c2/provenance_check_r2.txt
A  metrix/e1-v1/reports/impl/c2/provenance_diffs.txt
A  metrix/e1-v1/reports/impl/c2/provenance_diffs_r1.txt
A  metrix/e1-v1/reports/impl/c2/smoke/smoke_repo.bundle
A  metrix/e1-v1/reports/impl/c2/smoke/smoke_report.json
A  metrix/e1-v1/reports/impl/c2/smoke_r2/smoke_repo.bundle
A  metrix/e1-v1/reports/impl/c2/smoke_r2/smoke_report.json
A  metrix/e1-v1/reports/impl/c2/t0_step0.txt
A  metrix/e1-v1/reports/impl/c2/t1_pytest.txt
A  metrix/e1-v1/reports/impl/c2/t2_smoke.txt
A  metrix/e1-v1/reports/impl/c2/t3_tested_tree_vs_reviewed_tree.txt
A  metrix/e1-v1/reports/impl/c2/t4_pytest_r2.txt
A  metrix/e1-v1/reports/impl/c2/t5_smoke_r2.txt
M  metrix/e1-v1/src/metrix_e1v1/interpretations.py
M  metrix/e1-v1/src/metrix_e1v1/pipeline.py
M  metrix/e1-v1/src/metrix_e1v1/termination.py
M  metrix/e1-v1/src/metrix_e1v1/test_data.py
M  metrix/e1-v1/tests/test_damage_data.py
M  metrix/e1-v1/tests/test_step11.py
M  metrix/e1-v1/tests/test_termination.py
M  metrix/e1-v1/tests/test_testgate.py
?? metrix/e1-v1/audit/ic2_0_object.py
?? metrix/e1-v1/audit/ic2_1_precheck.py
?? metrix/e1-v1/audit/ic2_2_compare.py
?? metrix/e1-v1/audit/ic2_3_testiso.py
?? metrix/e1-v1/audit/ic2_4_ckpt_hashes.py
?? metrix/e1-v1/audit/ic2_4b_verify_driver.py
?? metrix/e1-v1/audit/ic2_5_earlystop.py
?? metrix/e1-v1/audit/ic2_7_mutation.py
?? metrix/e1-v1/audit/ic2_run_all.sh
?? metrix/e1-v1/audit/ic2r2_0_object.py
?? metrix/e1-v1/audit/ic2r2_1_precheck.py
?? metrix/e1-v1/audit/ic2r2_1b_vs_round1.py
?? metrix/e1-v1/audit/ic2r2_2_compare.py
?? metrix/e1-v1/audit/ic2r2_3_testiso.py
?? metrix/e1-v1/audit/ic2r2_5_earlystop.py
?? metrix/e1-v1/audit/ic2r2_7_mutation.py
?? metrix/e1-v1/audit/ic2r2_run_all.sh
?? metrix/e1-v1/audit/stdout/impl_c2/
?? metrix/e1-v1/audit/termination_check_c2.py
?? metrix/e1-v1/audit/termination_check_c2r2.py
?? metrix/e1-v1/audit/termination_check_drill_c2.md
?? metrix/e1-v1/audit/termination_check_drill_c2r2.md
?? metrix/e1-v1/audit/tmp_drill_clone_c2r2/
?? metrix/e1-v1/audit/tmp_early_c2r2/
?? metrix/e1-v1/reviews/tree-536eec00ffc31b4893f67818be1824249325da5a/
?? metrix/e1-v1/reviews/tree-fa25b15c3ede26cd058fabe42ef5518d4ef0e964/
```
（`git write-tree` 在运行前后都是 `fa25b15c3ede26cd058fabe42ef5518d4ef0e964`，`git diff --quiet` 成立，git 索引未被改动。）

结论：PASS
