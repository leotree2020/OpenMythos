# data-auditor round 1, staged tree 536eec00ffc31b4893f67818be1824249325da5a (stage C patch work commit)
# raw report extracted unchanged by metrix/e1-pilot/reports/round6/review_extract.py from data-auditor_round1_transcript.jsonl
---
## data-auditor 审查：阶段 C 补丁工作提交，暂存树 536eec00（第 1 轮）

**结论：6 项都与预期一致，没有 BLOCKER，也没有须修复的 MAJOR。** 演练的三个数是：比对 27,375 项、不一致 0、清单缺项 0。另有 4 条 MINOR 登记，都不在防范对象范围内。按 metrix/CLAUDE.md 第 10 节，data-auditor 的 PASS 仅作参考。

**定义核对**：已读仓库中的 `.claude/agents/data-auditor.md`。它的 tools 行（Read, Grep, Glob, Write, Bash）与我已加载的工具一致，按仓库文件执行。

**审查对象**：HEAD 为 `5a6ac2b1…`，`git write-tree` 在运行前后都是 `536eec00ffc31b4893f67818be1824249325da5a`，工作区等于暂存区。

**运行环境**：主机 vm，Claude Code 云端容器，只用 CPU，Python 3.13.18（scratchpad/venv）。只读了随机小模型的 checkpoint，没有加载真实模型权重，没有生成、读取或统计任何 TEST。

**防范对象**按 IMPL_C1_RULING 原文判定：范围外的边缘情况记为 MINOR。

### 命令与执行顺序
一条命令跑完全部检查：
`bash metrix/e1-v1/audit/ic2_run_all.sh <venv python> <scratchpad>/smoke_c2 <scratchpad>/ic2_run <scratchpad>/inputs`

运行日志在 `metrix/e1-v1/audit/stdout/impl_c2/ic2_run_log.txt`，记录了三个阶段的顺序：
1. **克隆之前**：读 --work（数据与 checkpoint）、裸仓库的 run 记录、本仓库 results/、阶段 C 的 bundle。
2. **克隆**：`git clone --branch metrix-e1-v1-protocol-v1 <bare> metrix/e1-v1/audit/tmp_drill_clone_c2`，HEAD 为 `82cec029…`，34 个提交。
3. **克隆之后**：只读克隆，外加本仓库的代码、报告、冻结文件、我在阶段 C 的 stdout，以及 scratch 中克隆前写下的值。

每个脚本的完整 stdout 在 `metrix/e1-v1/audit/stdout/impl_c2/<名称>.txt`。

调试时，脚本曾在已提交 bundle（`reports/impl/c2/smoke/smoke_repo.bundle`）的 scratch 克隆上试跑过。正式记录只算上面这次按顺序的运行。

### 1. 终止前核对的演练（协议第 14 节第 (1)(2) 项；裁决第 2 项）
- **脚本**：`metrix/e1-v1/audit/termination_check_c2.py`。它复制自阶段 C 的 `termination_check.py`，后者未改动（sha256 `0d5fc645…`）。
- **stdout**：`stdout/impl_c2/termination_check_c2.txt`；结论文件 `metrix/e1-v1/audit/termination_check_drill_c2.md`。
- **预期如何得出**：沿用阶段 C 的独立重算规则（只依据协议文本与冻结 JSON）。新增两点：
  - D2 对错一律由 4 个字母分数与 `answer_index` 重算（规则：正确选项的分数严格高于其余三个），并与记录中的 `correct` 逐行比对。没有有效 `answer_index` 的行计数，每个文件一项，预期 0，从不用标志代替。
  - 实验记录核对 `Stop Conditions.stop` 与 `Actual.records_written`（V1-I33）。
- **原始输出**：
  - `RESULT termination check …: compared 27375 items, 0 mismatches; reported_values list (protocol 14 (1)): 3382 present, 0 missing`
  - `D2 rows TEST …: 4; correctness recomputed … and compared row by row with the recorded flag: 4; rows where the flag would have to stand in (no valid answer_index): 0`
  - `D2 rows DEV …: 428; … 428; … 0`
  - `TERMINATION CHECK: PASS`；另一进程重跑的 stdout 逐字节相同。
- **三个数**：比对项数 27,375，不一致 0，清单缺项 0。没有不一致或缺项需要逐条列出。用标志代替的行数为 0（TEST 4 行，DEV 428 行）。
- **新检查的灵敏度**（`ic2_7_mutation.py`）：埋入以下 5 种改动，全部被报出。
  - TEST D2 的 `answer_index` 被改、标志不改：报行不一致，N 的 Acc_D2 也不一致。
  - 删去一个 `answer_index`：该文件计数为 1，重算停止，而不是改用标志。
  - 一致地改动一行：报 N 的 Acc_D2 与文件 sha256。
  - 删去 `records_written` 中的一条路径。
  - 埋入一个 stop。
- 额外一致性检查：10,195 项，差异 42 项。这是阶段 C 已登记的 wall_seconds 副本差，MINOR。
- **结论：一致。**

### 2. 人造序列的设计运行
- **脚本**：`ic_w2_2_synthetic.py`（我在阶段 C 写的，未改）和 `ic2_2_compare.py`。
- **stdout**：`ic2_2_synthetic.txt`、`ic2_2_compare.txt`。
- **预期**：synthetic.py 不在本次 diff 中，所以设计运行应与阶段 C 的结果逐字节相同。阶段 C 的 json 在克隆前从 `reports/impl/c/smoke_r2/smoke_repo.bundle` 取出。
- **原始输出**：
  - `RESULT designed run: compared 11554 items, 0 mismatches`
  - `synthetic_gate_m.json sha256: stage C e6e12857… , stage C patch e6e12857… , byte-identical: True`
  - 我的重算 stdout 与阶段 C 相同（89 行，`identical: True`）。
- **比对 11,554 项，不一致 0。结论：一致。**

### 3. TEST 隔离（`ic2_3_testiso.py` 与 `ic2_1_precheck.py`；49 + 40 项检查，0 问题）
**(a) 冒烟中没有 TEST**
- --work 下没有 TEST 名的文件：`files under --work: 684; named like a TEST file …: none`。
- 冒烟日志中 find 结果为 `wc -l -> 0`；results/ 的状态在冒烟前后都是 `['', '']`。
- 本仓库 results/ 不存在，没有被跟踪，`git log --all` 中也没有它。
- smoke_report 中 `test_files_under_work: []`。
- 拒绝原因已不再是 PENDING，但拒绝仍然发生在任何 TEST 生成或读取之前：
  - 生成器在 `test_data.py line 107 … 'TG.code_commit(root)'` 拒绝（异常 ImplementationFail）；授权在第 116 行，第一次读 TEST 在第 123 行；`out_exists False`。
  - test-evaluate 在第 1298 行的 `TG.code_commit` 拒绝；授权在第 1301 行，读 TEST 在第 1306 行。
  - 进程内授权以 "gate0_record.json is not committed at HEAD" 拒绝；`testgate.authorize` 不读任何 TEST 文件。

**(b) test_evaluate 中的新检查没有开出新路径**
- 调用顺序（行号）：code_commit 1298 < refuse_if_test_evaluated 1300 < authorize 1301 < D.verify 1302 < 读 TEST 1306 < cpu_base_model 1313 < test_models 1316 < check_checkpoint_files 1317 < verify_checkpoint_hashes 1318 < ST7 事前判断（GPU 时钟打开）1325 < GPU 上加载 N 1326 < begin_test_evaluation（写标记）1331 < evaluate_model 1338 < write_test_detail 1344 < finish 1359。
- 两个新检查是函数体里的无条件语句，不在 try 中；TEST 行 `data` 只传给 begin 与 evaluate_model。
- 新检查不做 commit、push、写文件、fetch，也不碰标记。整个源码中只有 `testgate.begin_test_evaluation` 写标记，而它（testgate.py 本轮未改）在写标记前依次做：标记拒绝、授权、批准、ST10、模型集合、提交前提。
- 所以在 ST10 不成立或 TEST 已评过时，不会经新代码走到写标记。新检查报出的不带停止码的 BLOCKED 由 run_test_evaluate 直接返回，不写记录。

**--stop-record 的停止文件中不可能有 TEST 内容**
- 只在 `except ProtocolStop` 且 `e.stop is not None` 时写入，写完再抛出；路径必须在仓库外且尚不存在。
- 字段只有 kind、code、status、`str(e)`、utc。
- 读 TEST 之后可能抛出的带停止码异常只有以下几种，消息里只有域名、计数和路径：
  - ST10："D1 TEST: domain %s has %d windows…"、"D2 TEST: %d items…"
  - ST12："D2 source %s has %d rows…"
- test-generate 的实验记录只取停止文件的字段与 TEST 文件名（只用 exists()，不读内容）。

**(c) D2 正确选项序号的写入时机**
- `write_test_detail` 只有两个调用点：`pipeline.test_evaluate`（标记写出且评测之后）和 `synthetic.test_stage`（只在冒烟模式下运行）。
- ST10 记录和标记的字段里都没有逐题答案。

**结论：一致。**

### 4. 裁决第 5 项的动态核对
**我自己的 B25 实现**（`ic2_4_ckpt_hashes.py`；预期取自 B25 原文：键排序，逐键写入键名、dtype、shape 与原始字节）：
- 15 个完整 checkpoint 加 1 个预检 checkpoint，重算值与 run 记录的 checkpoints[]、剂量点、bytes 都相等，且都是 float32：`17 comparisons (16 checkpoint files), 0 mismatches`。
- Z0 的 B25 等于 N（只报告）。

**Executor 的 `pipeline.verify_checkpoint_hashes` 作为被测对象**（驱动脚本 `ic2_4b_verify_driver.py`）：12 个用例，全部符合预期。
- (A) 原样文件：返回值等于我的 15 个哈希。
- 以下每种情况都得到 ProtocolStop，stop 为 None、状态 BLOCKED，消息含 "TEST not started"：
  - (B) 文件中间改一个字节：哈希不等；
  - (C) 首字节改动：读不出；
  - (D) 截短 1 字节；
  - (E) 文件不存在；
  - (F) run 记录的哈希被改；
  - (G) 标记中的哈希被改。
- (H) run_test_evaluate 遇到这种停止时返回 `(False, 'BLOCKED')`，final_record 调用 0 次，标记不存在。
- 改动的副本放在会话临时目录，原文件未动。

**L 的情况**：本冒烟中 L 没有保存任何 checkpoint（第 6.7 节的保存规则没有触发），所以无法在冒烟数据上核对。我另行构造了一个 L checkpoint：
- (I0) 我按 V1-I11 独立重建（Z0 的完整权重 + `X.base.weight` 改名 + 适配器），得到的哈希等于内存中包装后模型的 B25，也等于 save_checkpoint 的值。
- (I1) 被测对象通过。
- (I2) 改动适配器中的一个字节：BLOCKED。
- (I3) 底座不同：BLOCKED。

**结论：一致。**

### 5. 裁决第 4 项的动态核对（`ic2_5_earlystop.py`）
**预期如何得出**：每个记录文件属于哪一步，按协议第 10 节由我自己列表（Z0、P+ 第 4 步；F、S、Y 第 6 步；L、A 第 8 步）。停在第 k 步时：
- 第 k 步之前各步的项，以及 `records_written` 所列记录，必须存在；
- 其余项按（reported_values 条目, 文件）逐条列为 NOT_PRODUCED；
- 第 10 步之前停止时，再加一条“第 10–12 步的实验记录”。

**构造方式**：放在 `metrix/e1-v1/audit/tmp_early_c2/`。每个用例一个自己的裸仓库（路径以 `leotree2020/OpenMythos.git` 结尾），提交后推送。被测对象是进程内的 `termination.check` 和 RUNBOOK 命令 `run_v1.py termination-check --root`。19 项比对全部符合预期：

| 用例 | 预期结论 | 实际结论 | NOT_PRODUCED 预期 / 实际 |
|---|---|---|---|
| P1：ST11，第 2 步 | PASS_EARLY_STOP | PASS_EARLY_STOP | 31 / 31 |
| P2：ST3，第 6 步（保留第 1–5 步、Z0、P+、F-seed101） | PASS_EARLY_STOP | PASS_EARLY_STOP | 21 / 21 |
| P3：test-generate 的 ST10，第 10 步 | PASS_EARLY_STOP | PASS_EARLY_STOP | 3 / 3 |
| P4：test-evaluate 写标记前的 ST10，第 11 步 | PASS_EARLY_STOP | PASS_EARLY_STOP | 2 / 2 |

- P1–P4：两边清单逐条相同，每条都写明停止步骤与停止码，CLI 退出码为 0、最后一行 `RESULT: PASS`。
- 以下 7 个用例预期 FAIL，实际都是 FAIL，CLI 退出码为 1：
  - N1：删去 `records_written` 所列的 F-seed101；
  - N2：删去 margin（第 5 步）；
  - N3：删去 gate0（第 7 步）；
  - N4：stop 中没有 step；
  - N5：工作区有未跟踪文件；
  - N6：本地有一个未推送的提交；
  - N7：删去 st10（第 10 步）。

**结论：一致。**

### 6. 数据
`ic2_1_precheck.txt`（克隆之前）与 `ic2_6_data.txt`（重用我在阶段 C 的 `ic_w2r2_4_data.py`）：
- 九个非 TEST 文件的规范化 SHA-256，由我从 --work/data 算出，等于 PROTOCOL_FROZEN、DATA_MANIFEST、step1_record 的 files 与 env 中的值。
- 三个内容哈希、五个冻结文件、输入文件都在冻结清单中。
- 原始输出：`RESULT precheck: 40 checks, 0 mismatches`；`RESULT data hashes: 48 comparisons, 0 mismatches`。

**结论：一致。**

### 审查对象（`ic2_0_object.txt`）
- 被测树 9859fc86 与审查树 536eec00 只差 reports/impl/c2 下的 7 个输出文件。
- 克隆中的 smoke_report.json 与提交的那份逐字节相同。
- bundle 的 sha256 为 `4c0377cf…`，与声明一致；它的各个 head 都等于克隆的 HEAD。
- 结果：`RESULT: PASS`。

### MINOR（登记，不须修复）
1. **t2_smoke.txt 中冒烟自己的 `git write-tree` 失败**（index.lock，与 t1 的 pytest 同时启动）。冒烟所用的树只能推断：t1 的 write-tree 为 9859fc86；t1、t2 列出的 12 个暂存路径相同；实验记录中的 status_porcelain 也相同；t3 显示代码路径与审查树一致。证据缺口很小。
2. **崩溃被当作早停**（I1，只作信息）：一份崩溃记录（stop 的 code 和 status 都是 None，step 为 6）被判为 PASS_EARLY_STOP。裁决第 4 项与 V1-I33 说的是“因停止条件结束”。CLI 会显示 "stop code None"，终止机器仍须 Owner 明确同意。
3. **`records_written` 的范围与 V1-I33 的措辞不一致**：它只列步骤记录和 run 记录，不含同一命令写出的 `test_details/*.json` 与 `audit/st10_test_counts.json`；V1-I33 写的是“该命令写出的每份记录”。对早停核对没有影响：已存在的第 11 步文件仍会被核对，未提交的会因 (a) 不满足而 FAIL。
4. **标记之后停止时的 test_details**：标记写出后若停止或崩溃，`write_test_detail` 已写出的文件不在 `r.uncommitted` 中，final_record 不会提交它们，于是早停核对因 (a)“工作区不干净”而 FAIL，即 ST17，机器保持运行，由 Review Gate 决定。这个方向是保守的。此外，本冒烟中 TEST 的 D2 只有 N 的 4 行；我的演练脚本只覆盖全部步骤完成的情形，正式早停时需要一个只重算已执行步骤的版本。

### 写入的文件（都在 metrix/e1-v1/audit/ 下）
- 脚本：
  - `/home/user/OpenMythos/metrix/e1-v1/audit/termination_check_c2.py`
  - `/home/user/OpenMythos/metrix/e1-v1/audit/ic2_0_object.py`
  - `/home/user/OpenMythos/metrix/e1-v1/audit/ic2_1_precheck.py`
  - `/home/user/OpenMythos/metrix/e1-v1/audit/ic2_2_compare.py`
  - `/home/user/OpenMythos/metrix/e1-v1/audit/ic2_3_testiso.py`
  - `/home/user/OpenMythos/metrix/e1-v1/audit/ic2_4_ckpt_hashes.py`
  - `/home/user/OpenMythos/metrix/e1-v1/audit/ic2_4b_verify_driver.py`
  - `/home/user/OpenMythos/metrix/e1-v1/audit/ic2_5_earlystop.py`
  - `/home/user/OpenMythos/metrix/e1-v1/audit/ic2_7_mutation.py`
  - `/home/user/OpenMythos/metrix/e1-v1/audit/ic2_run_all.sh`
- 完整 stdout：`/home/user/OpenMythos/metrix/e1-v1/audit/stdout/impl_c2/`（12 个文件，含运行日志）。
- 结论文件：`/home/user/OpenMythos/metrix/e1-v1/audit/termination_check_drill_c2.md`。
- 两个临时目录（不提交，请 Executor 移出仓库）：
  - `/home/user/OpenMythos/metrix/e1-v1/audit/tmp_drill_clone_c2/`
  - `/home/user/OpenMythos/metrix/e1-v1/audit/tmp_early_c2/`
- 被忽略的 `audit/__pycache__/` 中有我的 pyc。我导入 Executor 代码时没有改写 src 下的 `__pycache__`（时间戳早于本次运行）。
- `reviews/tree-536eec00…/` 在我运行之前就已存在，不是我写的。

### 运行后的 `git status --short`
```
M  metrix/e1-v1/RUNBOOK_A100_V1.md
M  metrix/e1-v1/reports/impl/PROVENANCE.md
A  metrix/e1-v1/reports/impl/c2/provenance_check.py
A  metrix/e1-v1/reports/impl/c2/provenance_check.txt
A  metrix/e1-v1/reports/impl/c2/provenance_diffs.txt
A  metrix/e1-v1/reports/impl/c2/smoke/smoke_repo.bundle
A  metrix/e1-v1/reports/impl/c2/smoke/smoke_report.json
A  metrix/e1-v1/reports/impl/c2/t0_step0.txt
A  metrix/e1-v1/reports/impl/c2/t1_pytest.txt
A  metrix/e1-v1/reports/impl/c2/t2_smoke.txt
A  metrix/e1-v1/reports/impl/c2/t3_tested_tree_vs_reviewed_tree.txt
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
?? metrix/e1-v1/audit/stdout/impl_c2/
?? metrix/e1-v1/audit/termination_check_c2.py
?? metrix/e1-v1/audit/termination_check_drill_c2.md
?? metrix/e1-v1/audit/tmp_drill_clone_c2/
?? metrix/e1-v1/audit/tmp_early_c2/
?? metrix/e1-v1/reviews/tree-536eec00ffc31b4893f67818be1824249325da5a/
```
（`git write-tree` 在运行前后都是 `536eec00ffc31b4893f67818be1824249325da5a`，git 索引未被改动。）

结论：PASS
