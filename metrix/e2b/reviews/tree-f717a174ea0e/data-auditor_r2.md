## data-auditor：METRIX-E2B 实现工作提交 1，第 2 轮（最后一轮）

**结论：PASS。** 第 2 轮核对了 D1 到 D7 共七项，全部一致。第 1 轮 BLOCK 的原因是预检的 4 次检查没有逐 fact Score，这次在三个仓库里都已修好。我把本轮的核对放到第 1 轮的 bundle 上重跑，报出的不一致全部是第 1 轮修改过的项，没有其他类别。

按 `metrix/CLAUDE.md` 第 10 节，data-auditor 目前是「待验证」，这个 PASS 只作参考。

**审查对象与运行环境**
- HEAD 8537c59df6a79dcbc889a03f4b74dfb32c43d9ba，暂存树 f717a174ea0e497db42c1cc14c47c06cbf73c7cf。每个脚本开头都打印这两个值，运行前后不变。
- 主机 `vm`（Claude Code 云容器，只有 CPU），python 3.13.18，只用标准库、git 和 JSON。没有加载模型或 tokenizer。
- 没有 import、调用或复制 Executor 的代码。Executor 的源码和输出只作为被核对的对象来读。
- bundle 都新克隆到 `/tmp/claude-0/s/448800666423/scratchpad/da_impl_r2/clone_<r2|r1>_<名字>_*`，在仓库之外。
- 仓库里的 `.claude/agents/data-auditor.md` 写的 audit 目录是 e1-pilot / e1-v1，并说明由调用文字指明。本次调用指明 `metrix/e2b/audit/`，和第 1 轮一样照调用文字执行。
- 只写了 `metrix/e2b/audit/da_e2b_impl_r2_*`，第 1 轮的文件没有改。

**读过的仓库外数据（都不是 TEST）**
- 为了复算 RAG 检索和数据哈希，读了 Executor 工作目录里生成的非 TEST 数据：
  - `/tmp/claude-0/s/448800666423/scratchpad/smoke_wc1r2/data`
  - `/tmp/claude-0/s/448800666423/scratchpad/drills_wc1r2/<演练名>/data`
  - 敏感性检验另读了第 1 轮的 `smoke_wc1/data` 和 `drills_wc1/<演练名>/data`
- 读之前先核对了 sha256 等于冻结参考值。
- 读过的 TEST 阶段只有 smoke 和 normal 两个克隆里的合成部分（标注 SYNTHETIC）。没有打开任何真实 TEST 文件。

---

### D1　normal 演练的终止前核对：一致（PASS）
- 命令：`python3 -B -I metrix/e2b/audit/da_e2b_impl_r2_a_termination.py`
- 输出：`da_e2b_impl_r2_a_termination_stdout.txt`、`da_e2b_impl_r2_drill_normal.json`
- 原始输出：`-- normal: result PASS (expected PASS); compared 15753, mismatches 0, missing 0, NOT_PRODUCED 0, NOT_RUN 0; clone HEAD 686a101b22220bdbb037a3ff78d09fa480464af0`
- 覆盖范围：
  - ARM_SPACE.json reported_values 的 12 项，文件和字段都在（A1 共 213 项比对）。
  - 段 T 试跑（304 项）、step1（34 项）、预检（37 项，现在包括逐 fact Score 和键集合）。
  - N 与 RAG 的 DEV 值，以及按协议第 8 节重算的 RAG 检索。
  - 24 个运行记录（a0、检查值、重放、停止字段、终点检查、评测汇总、成本、取到次数、Z）。
  - 选择冻结记录、DEV 报告量（3147 项）、合成 TEST 阶段（约 5600 项）、实验记录、K 一致性。
- 本轮新增 A2k 组（实验名 E2B，15 项，全部一致）：LABEL.txt、两份实验记录里的 Experiment ID / Hypothesis / Stop Conditions / Non-claims / Statistical plan、设计值说明「interpretation E2B-I1」、合成 TEST 阶段的标签「the E2B message」。
- 与 Executor 的自查一致：make_drill_inputs.txt 记的是 `executor_self_check: PASS`。

### D2　st23_coarse_jump 演练：一致（PASS_EARLY_STOP）
- 命令和脚本同 D1，输出另有 `da_e2b_impl_r2_drill_st23_coarse_jump.json`。
- 原始输出：`-- st23_coarse_jump: result PASS_EARLY_STOP (expected PASS_EARLY_STOP); compared 1617, mismatches 0, missing 0, NOT_PRODUCED 8, NOT_RUN 21`
- D2 的 16 个要点全部「一致」（stdout 第 239–254 行），主要几条：
  - F-stage1-202 的 a0 是 4/15，低于 2/5。只有第 6 步一次粗检，两批都有值和 Score，Acq1 为 5/6，不低于 4/5。
  - 停止字段为 COARSE_JUMP / NOT_REACHED，第 6 步停，s* 为空。终点检查就是这次粗检。
  - 第 6 步保存了 checkpoint（F-stage1-202@6）；完整 DEV 评测已入库（qa 16 行、d1 8 窗、d2 2 题）。
  - ST23 发生在段 2，段列表为 1、2、8。
  - NOT_RUN 共 21 个，是 F-stage1-303、Z-202/303 和段 3–7 的全部运行；每条都写明触发运行 F-stage1-202、原因 COARSE_JUMP、停止码 ST23。
  - TEST 清单为空，early_stop.stop 为 ST23，最终状态 NOT_REACHED。
  - 第 10–12 步列为 NOT_PRODUCED。任何提交里都没有 TEST 文件。
- NOT_PRODUCED 的计数：Executor 记 4，我记 8（段 3–7 加第 10、11、12 步）。内容相同，只是计数粒度不同，与第 1 轮相同，不算不一致。

### D3　检查规则重放：一致
- 命令：`python3 -B -I metrix/e2b/audit/da_e2b_impl_r2_b_schedule.py`，输出 `da_e2b_impl_r2_b_schedule_stdout.txt`
- 原始输出：smoke 3316/0/0、normal 3316/0/0、st23 386/0/0（比对 / 不一致 / 缺项），`RESULT D3+D4: PASS`
- 冻结值与裁决一致：T 为 2/5、1/5、1/5（精确有理数）；S_max 为 160/160/120/200/150/120/60；Z 的检查步为 [6, 12, 18]，共 30 步。
- 每个运行重放两次，事件序列和停止字段都与记录逐项相同（输出里每行都是 `R1 = R2 =`）：
  - R1 用记录里的值；
  - R2 从 E2B-I1 的设计值从零开始，不依赖记录。
- 另外直接核对了这些结构条件：
  - 粗检只在 6 的倍数步，每次打两批。
  - 转逐步之前的粗检都低于 T，转逐步的那次粗检满足 T ≤ a < 4/5。之后每步一次逐步检查，只打目标批，不再粗检。
  - F-cons 的 a0 为 139/240，不低于 1/5，所以从第 1 步起逐步检查。
  - s* 之后紧跟一次另一批的打分，而且只打另一批。
  - st23 的粗检 a ≥ 4/5，判为 COARSE_JUMP。
  - Z 共 30 步，只在第 6、12、18 步粗检。
- 试跑的强制日程（第 6、12 步粗检，第 7–11 步逐步检查）也一致。

### D4　打分组：一致
- 每批条数由 N 的 DEV 逐题记录推出，按 SPLIT_MANIFEST 的顺序：
  - batch1 为 E2-L-capital-nat-01、rnd-01，batch2 为 nat-02、rnd-02，即每批 2 条 fact，每条 2 问。
  - 所以粗检 4 条，逐步检查和另一批的打分各 2 条。正式规模为 240 / 120 / 120。
- smoke 中各类检查的 Score 条数（条数: 检查次数），全部符合上面的条数：`{'Z coarse': {4: 9}, 'coarse': {4: 24}, 'fine': {2: 339}, 'other': {2: 21}, 'preflight coarse': {4: 2}, 'preflight fine': {2: 2}, 'trial coarse': {4: 16}, 'trial fine': {2: 35}}`
- 终点检查两批的值和 Score 齐全，stop.end_check 与它们相等。
- 阶段 2、3 的 a0 等于起点运行终点检查中目标批的值。

### D5　数据与哈希：一致
- 命令：`python3 -B -I metrix/e2b/audit/da_e2b_impl_r2_c_data.py`，输出 `da_e2b_impl_r2_c_data_stdout.txt`
- 原始输出：`compared 410, mismatches 0, missing 0`；`data hashes compared against frozen references: 20 ; mismatched / not found: 0`
- smoke 的 step1 记录与冻结参考比对：
  - 10 个数据文件和 9 个输入哈希，与冻结的 DATA_MANIFEST / DAMAGE_MANIFEST（以及它们沿用的 v1b / Pilot 清单）比对 20 项，0 项不一致。
  - d2_test_source 只在冒烟模式下跳过（E2-I13）。
- 工作目录里的生成文件，我自己算的字节哈希和规范化哈希都等于记录。
- TEST 文件：
  - smoke 和 normal：test_qa.jsonl、general_test.jsonl、d2_test.jsonl 在任何提交中都不是文件，只作为合成 st10_record.json 的 files 键出现。它们的值是合成单位列表的 sha256，我已重算，一致。
  - st23：这三个名字完全不存在。
- 代码同一性（D5c）：树 01b0853c（冒烟、演练、gpu-trial 冒烟）、49680a37（pytest、func_identity）和 f717a174 的 7 个代码路径是同一组对象。各证据文件记下的 write-tree 也都属于这三棵树。

### D6　重放的数字：一致
- 命令：`python3 -B -I metrix/e2b/audit/da_e2b_impl_r2_d_replay.py`，输出 `da_e2b_impl_r2_d_replay_stdout.txt`
- 原始输出：`compared 71, mismatches 0, missing 0`
- 假设（与第 1 轮相同）：一个未记录的值，如果前后最近的记录值都低于 0.80，就按低于 0.80 处理；对 T 也按同样方式处理。
- SB2：
  - 7 个运行的 s* 和停止值都等于 SB2 的记录，以及 test_5 的输出（7/7）。
  - F-seq-707 和 A-seq-707 只比较转逐步的那次粗检（第 30 步），s* 在 43..48 之间。
- E2 正式运行 F-stage1-202：
  - 转逐步在第 30 或 36 步，s* ∈ {67, 68, 69}，共 6 种日程，不可能 COARSE_JUMP。
  - s* = 69 时停止值为 209/240；其他 s* 的停止值未记录。
  - test_6 的新措辞「otherwise unrecorded (>= 0.80; the record bounds it no further)」与我的重放一致。

### D7　第 1 轮 BLOCK 的复核：一致
- 命令：`python3 -B -I metrix/e2b/audit/da_e2b_impl_r2_e_preflight.py`，输出 `da_e2b_impl_r2_e_preflight_stdout.txt`、`da_e2b_impl_r2_sens_r1_drill_*.json`

**D7a　本轮三个仓库：105/0/0**

F、A 各两次检查，全部一致：
- 都在第 20 步，一次粗检、一次逐步检查。
- 粗检的键是 {acq1, acq2, batches, check_kind, event_seconds, scores, step}。
- 逐步检查的键相同但没有 acq2，只有目标批的值。
- Score 的 fact 恰好是所打各批的 fact（粗检 4 条，逐步检查 2 条），每个 Score 都是 k/2。
- 各批的值都能从 Score 精确重算，例如 A 的 acq1 = (0 + 1/2)/2 = 1/4。
- 同一步的逐步检查与粗检，批 1 的 Score 相等。
- 记录的 t_coarse / t_fine 分别等于这两次检查的 event_seconds。

**D7b　敏感性检验：在第 1 轮 bundle 上重跑本轮的全部核对**
- 第 1 轮的 bundle 先核对过：sha256 与 SHA256SUMS.txt 相同，也与 8e2790a1 树里的 blob 相同。
- 两次演练在本轮核对下的结果：
  - normal：FAIL，不一致 18、缺项 4；
  - st23：FAIL，不一致 11、缺项 4。
- D3/D4：每个仓库 6 处不一致。D5：401/0/0。D7a：不一致 12、缺项 12。
- 全部报出的问题分类如下：

| 类别 | 内容 | 条数 | 第 1 轮是否修改过 |
|---|---|---|---|
| P | 预检没有 Score；逐步检查带 `"acq2": None` | 58 | 是 |
| N | 实验记录和 LABEL 里的实验名（METRIX-E2-、E2 protocol、METRIX E2） | 17 | 是 |
| M | 设计值说明「interpretation E2-I1」和合成标签「the E2 message」 | 4 | 是（R1_HANDLING 的 CR-13 一行，synthetic.py） |
| O | 其他 | 0 | — |

- 所以报出的不一致只有第 1 轮修改过的项。M 类不在「实验记录与标签」的字面范围内，但也是第 1 轮改过的实验名文字。

---

### 不计入结论的观察
1. smoke 仓库和 normal 演练中，合成 TEST 阶段那次提交的说明仍写「the E2 message part C5」。这是提交说明，不是记录。Executor 已在 R1_HANDLING.md 登记为不修，我只在 stdout 里记为 NOTE。
2. 冒烟里预检的值大多是 0（A 的批 1 为 1/4）。从 Score 精确重算只在这些小值上验证过；正式规模 240/120 的路径在 CPU 上走不到。
3. 第 1 轮脚本里沿用下来的部分等式比对，打印的「mine / recorded」顺序是反的。等式本身对称，不影响结果。本轮新增的比对已改成正确顺序。

### 文件（都在 `/home/user/OpenMythos/metrix/e2b/audit/`）
| 项目 | 脚本 | 输出 |
|---|---|---|
| 共用 | `da_e2b_impl_r2_lib.py`（自检：重放规则各分支和 judge 的并列，PASS） | `da_e2b_impl_r2_lib_stdout.txt` |
| D1、D2 | `da_e2b_impl_r2_a_termination.py` | `da_e2b_impl_r2_a_termination_stdout.txt`、`da_e2b_impl_r2_drill_normal.json`、`da_e2b_impl_r2_drill_st23_coarse_jump.json` |
| D3、D4 | `da_e2b_impl_r2_b_schedule.py` | `da_e2b_impl_r2_b_schedule_stdout.txt` |
| D5 | `da_e2b_impl_r2_c_data.py` | `da_e2b_impl_r2_c_data_stdout.txt` |
| D6 | `da_e2b_impl_r2_d_replay.py` | `da_e2b_impl_r2_d_replay_stdout.txt` |
| D7 | `da_e2b_impl_r2_e_preflight.py` | `da_e2b_impl_r2_e_preflight_stdout.txt`、`da_e2b_impl_r2_sens_r1_drill_normal.json`、`da_e2b_impl_r2_sens_r1_drill_st23_coarse_jump.json` |

### 运行后的 `git status --short` 原始输出
HEAD 仍为 8537c59，暂存树仍为 f717a174。`RUNBOOK_A100_E2B.md`、`reports/impl/runbook_checks.py`、`reviews/` 下的两个目录不是我建的。
```
A  metrix/e2b/.gitignore
A  metrix/e2b/SUBMISSION_NOTE.md
A  metrix/e2b/reports/impl/drills/make_drill_inputs.py
A  metrix/e2b/reports/impl/drills/make_drill_inputs.txt
A  metrix/e2b/reports/impl/drills/normal.bundle
A  metrix/e2b/reports/impl/drills/normal_smoke_stdout.txt
A  metrix/e2b/reports/impl/drills/st23_coarse_jump.bundle
A  metrix/e2b/reports/impl/func_identity.py
A  metrix/e2b/reports/impl/func_identity_stdout.txt
A  metrix/e2b/reports/impl/make_submission_note.py
A  metrix/e2b/reports/impl/wc1_gpu_trial_smoke.txt
A  metrix/e2b/reports/impl/wc1_pytest.txt
A  metrix/e2b/reports/impl/wc1_smoke.txt
A  metrix/e2b/reports/impl/wc1_smoke/smoke_repo.bundle
A  metrix/e2b/reports/impl/wc1_smoke/smoke_report.json
A  metrix/e2b/run_e2b.py
A  metrix/e2b/src/metrix_e2b/__init__.py
A  metrix/e2b/src/metrix_e2b/_cli.py
A  metrix/e2b/src/metrix_e2b/approvals.py
A  metrix/e2b/src/metrix_e2b/compute.py
A  metrix/e2b/src/metrix_e2b/contract.py
A  metrix/e2b/src/metrix_e2b/contract_e2.py
A  metrix/e2b/src/metrix_e2b/damage_data.py
A  metrix/e2b/src/metrix_e2b/damage_e2.py
A  metrix/e2b/src/metrix_e2b/data.py
A  metrix/e2b/src/metrix_e2b/errors.py
A  metrix/e2b/src/metrix_e2b/evaluate.py
A  metrix/e2b/src/metrix_e2b/frozen.py
A  metrix/e2b/src/metrix_e2b/frozen_e2.py
A  metrix/e2b/src/metrix_e2b/interpretations.py
A  metrix/e2b/src/metrix_e2b/interpretations_v1b.py
A  metrix/e2b/src/metrix_e2b/leakage.py
A  metrix/e2b/src/metrix_e2b/metrics.py
A  metrix/e2b/src/metrix_e2b/mode.py
A  metrix/e2b/src/metrix_e2b/models.py
A  metrix/e2b/src/metrix_e2b/names.py
A  metrix/e2b/src/metrix_e2b/pipeline.py
A  metrix/e2b/src/metrix_e2b/rag.py
A  metrix/e2b/src/metrix_e2b/record.py
A  metrix/e2b/src/metrix_e2b/stats.py
A  metrix/e2b/src/metrix_e2b/stops.py
A  metrix/e2b/src/metrix_e2b/stops_v1b.py
A  metrix/e2b/src/metrix_e2b/streams.py
A  metrix/e2b/src/metrix_e2b/synthetic.py
A  metrix/e2b/src/metrix_e2b/termination.py
A  metrix/e2b/src/metrix_e2b/test_data.py
A  metrix/e2b/src/metrix_e2b/testgate.py
A  metrix/e2b/src/metrix_e2b/train.py
A  metrix/e2b/tests/conftest.py
A  metrix/e2b/tests/test_e2b_rules.py
A  metrix/e2b/tests/test_equality.py
A  metrix/e2b/tests/test_metrics_not_reached.py
A  metrix/e2b/tests/test_rag_and_d1_test.py
A  metrix/e2b/tests/test_scenarios.py
A  metrix/e2b/tests/test_testgate.py
A  metrix/e2b/tests/test_trial_memory.py
?? metrix/e2b/RUNBOOK_A100_E2B.md
?? metrix/e2b/audit/da_e2b_impl_r1_a_termination.py
?? metrix/e2b/audit/da_e2b_impl_r1_a_termination_stdout.txt
?? metrix/e2b/audit/da_e2b_impl_r1_b_schedule.py
?? metrix/e2b/audit/da_e2b_impl_r1_b_schedule_stdout.txt
?? metrix/e2b/audit/da_e2b_impl_r1_c_data.py
?? metrix/e2b/audit/da_e2b_impl_r1_c_data_stdout.txt
?? metrix/e2b/audit/da_e2b_impl_r1_d_replay.py
?? metrix/e2b/audit/da_e2b_impl_r1_d_replay_stdout.txt
?? metrix/e2b/audit/da_e2b_impl_r1_drill_normal.json
?? metrix/e2b/audit/da_e2b_impl_r1_drill_st23_coarse_jump.json
?? metrix/e2b/audit/da_e2b_impl_r1_lib.py
?? metrix/e2b/audit/da_e2b_impl_r2_a_termination.py
?? metrix/e2b/audit/da_e2b_impl_r2_a_termination_stdout.txt
?? metrix/e2b/audit/da_e2b_impl_r2_b_schedule.py
?? metrix/e2b/audit/da_e2b_impl_r2_b_schedule_stdout.txt
?? metrix/e2b/audit/da_e2b_impl_r2_c_data.py
?? metrix/e2b/audit/da_e2b_impl_r2_c_data_stdout.txt
?? metrix/e2b/audit/da_e2b_impl_r2_d_replay.py
?? metrix/e2b/audit/da_e2b_impl_r2_d_replay_stdout.txt
?? metrix/e2b/audit/da_e2b_impl_r2_drill_normal.json
?? metrix/e2b/audit/da_e2b_impl_r2_drill_st23_coarse_jump.json
?? metrix/e2b/audit/da_e2b_impl_r2_e_preflight.py
?? metrix/e2b/audit/da_e2b_impl_r2_e_preflight_stdout.txt
?? metrix/e2b/audit/da_e2b_impl_r2_lib.py
?? metrix/e2b/audit/da_e2b_impl_r2_lib_stdout.txt
?? metrix/e2b/audit/da_e2b_impl_r2_sens_r1_drill_normal.json
?? metrix/e2b/audit/da_e2b_impl_r2_sens_r1_drill_st23_coarse_jump.json
?? metrix/e2b/reports/impl/runbook_checks.py
?? metrix/e2b/reviews/tree-8e2790a14e1d/
?? metrix/e2b/reviews/tree-f717a174ea0e/
```

结论：PASS