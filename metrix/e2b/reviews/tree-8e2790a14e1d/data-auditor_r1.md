## data-auditor：METRIX-E2B 实现工作提交 1，第 1 轮审查结果

**结论：BLOCK。** 起因只有一处：预检（段 1 第 2 步）的 4 次检查没有记录逐 fact Score。D1、D2、D4 的不一致都出自这一处，其余全部复算一致。

**审查对象与环境**
- HEAD 8537c59df6a79dcbc889a03f4b74dfb32c43d9ba，暂存区树 8e2790a14e1d0731113012a8697418c4ab0f2334。每个脚本开头都打印这两个值，运行前后一致。
- 主机 `vm`（Claude Code 云容器，只有 CPU），python 3.13.18。只用了标准库、git 与 JSON。
- 没有加载模型或 tokenizer。没有 import、调用或复制 Executor 的代码，只把它的源码和输出当作被核对的对象来读。
- 没有打开任何真实 TEST 数据。演练仓库里的 TEST 阶段是合成的（标注为 SYNTHETIC），读过。
- 三个 bundle 都在 `/tmp/claude-0/s/448800666423/scratchpad/da_impl_r1/clone_*_<时间戳>` 下新克隆。

**写入范围**
- 仓库里的 `.claude/agents/data-auditor.md` 写的 audit 目录是「e1-pilot/e1-v1 中当前阶段的那一个，由调用文字指明」。本次调用指明 `metrix/e2b/audit/`，我照调用文字执行。
- 我只写了 `metrix/e2b/audit/da_e2b_impl_r1_*`。

**额外读取的 Executor 工作目录**：为复算 RAG 检索和数据哈希，我读了 Executor 运行时留在会话 scratchpad 里的非 TEST 数据：
- `/tmp/claude-0/s/448800666423/scratchpad/smoke_wc1/data`
- `/tmp/claude-0/s/448800666423/scratchpad/drills_wc1/<演练名>/data`

读之前先核对了这些文件的 sha256 等于冻结参考值。`inputs/` 目录没有打开。

---

### D1 normal 演练的终止前核对 —— 不一致
脚本 `da_e2b_impl_r1_a_termination.py`，输出 `_stdout.txt` 和 `da_e2b_impl_r1_drill_normal.json`。

- **总数**：比较 15722 项，不一致 0 项，缺失 4 项，NOT_PRODUCED 0，NOT_RUN 0。我判定的结果是 FAIL（预期 PASS）。
- **唯一原因**：缺失的 4 项就是下面「需要修改」里的预检 Score。
- **与记录一致的部分**：
  - reported_values 12 项的文件和字段齐全。
  - 试跑：流（种子 909）、粗检 6/12、强制逐步检查 7–11、E1、E2、Z、判定。
  - step1：两批的列表与哈希、泄漏检查、D1 DEV。
  - 预检估算公式（0.544687 h）。
  - N DEV 的汇总与 PN，RAG DEV 的汇总。
  - RAG 检索按协议第 8 节重算，与记录一致。协议里写的撰写时自查数字（480 / 480 / 480，640 个问句中 618 个在第 4 名并列）也重现了。
  - 24 个运行记录：流、lr、锚文本、a0、设计值与实测值、停止字段重放、评测汇总、成本、取到次数（F-rep4 与 F-rep1）、Z。
  - 选择冻结记录：record_sha256、各状态、ST25（53/240）、TEST 清单 21 项、E2/E3。
  - DEV 第 10 节的全部报告量，包括全部 bootstrap。
  - 合成 TEST 阶段：ST10、各汇总、第 10 节、T1、T3、最终状态 PIPELINE_NOT_QUALIFIED。
- **K 的读法**：记录里的 K 是候选被打分的 token 数，不是名次。没有 tokenizer 无法重算，所以改为核对一致性：每个 fact 在所有评测里的 K 相同；capital 自然名 3、随机名 6，与 step1 的 name_log 的 target_pair 相同。

### D2 st23_coarse_jump 演练 —— 不一致
- **总数**：比较 1594 项，不一致 0 项，缺失 4 项（同上，预检 Score），NOT_PRODUCED 8，NOT_RUN 21。我判定的结果是 FAIL（预期 PASS_EARLY_STOP）。
- **D2 逐条 16 点全部一致**：
  - F-stage1-202 的 a0 4/15 < 2/5。只有第 6 步一次粗检，两批都有值和 Score；粗检 Acq1 为 5/6 ≥ 4/5。
  - 停止字段为 COARSE_JUMP / NOT_REACHED，第 6 步停，s* 为空。终点检查就是这次粗检；第 6 步保存了 checkpoint，完整 DEV 评测已入库。
  - ST23 在段 2 触发（段的列表为 1、2、8）。NOT_RUN 为 F-stage1-303、Z-202、Z-303 和段 3–7 的全部运行，共 21 个，每条都写明触发运行 F-stage1-202、原因 COARSE_JUMP、停止码 ST23。
  - TEST 清单为空，同一记录的 early_stop.stop 写的是 ST23。最终状态 NOT_REACHED。
  - 第 10–12 步列为 NOT_PRODUCED。任何提交中都没有 TEST 文件。
- **NOT_PRODUCED 的计数**：Executor 自查记 4 项（另有一个段的清单），我按段 3–7 加第 10、11、12 步记 8 项。内容相同，只是计数粒度不同，不算不一致。

### D3 检查规则重放 —— 一致
脚本 `da_e2b_impl_r1_b_schedule.py`。

- 冻结值 T（2/5、1/5、1/5）与各阶段 S_max（160/160/120/200/150/120/60）都等于裁决值。
- **重放方法**：smoke、normal、st23 的全部运行（24 + 24 + 3 个）各重放两次：
  - R1：用记录里的检查值；
  - R2：从零开始，用 E2B-I1 的设计轨迹，不依赖记录。
  
  两次重放的检查事件和停止字段都与记录逐项相同。另外直接核对了：
  - 粗检只在 6 的倍数步，且打两批；
  - 转逐步发生在 T ≤ a < 4/5 的粗检之后，此后没有粗检，逐步检查每步一次、只打目标批；
  - F-cons 的 a0 139/240 ≥ T，所以从第 1 步起逐步检查；
  - s* 之后紧接一次另一批的打分；
  - COARSE_JUMP 和 NEVER 的分支。
- 试跑的强制调度一致。Z 为 30 步，只在 6/12/18 粗检。

### D4 打分组 —— 不一致
- **每批条数**：冒烟和演练都是 eval_units = 2，即每批 2 个 fact，每个 fact 2 题。所以粗检 4 条（2 + 2），逐步检查和另一批的打分各 2 条。正式运行为 240 / 120 / 120。
- 所有运行、试跑和 Z 的检查，其 Score 条数与所打的批一致。终点检查两批都有值和 Score。阶段 2/3 的 a0 来自起点运行终点检查的目标批值。以上全部一致。
- **不一致**：预检 F 和 A 各在第 20 步做了一次粗检和一次逐步检查，这 4 次都没有 Score（三个仓库都如此），详见下面「需要修改」。

### D5 数据 —— 一致
脚本 `da_e2b_impl_r1_c_data.py`。

- **step1 哈希**：smoke 的 step1 有 10 个数据文件、8 个输入哈希（另有 d2_test_source 为空，只在冒烟模式下跳过）。与冻结的 DATA_MANIFEST / DAMAGE_MANIFEST 以及它们沿用的 v1b、Pilot 清单比对 20 项，0 项不一致。
- **自己的哈希**：工作目录里的文件我自己算了字节哈希和规范化哈希，都等于记录。facts、pilot、v1 三个 fact 列表的规范化哈希分别重现了 ecaf…、406c…、0fc5…。
- **TEST 文件**：test_qa.jsonl、general_test.jsonl、d2_test.jsonl 在三个仓库的任何提交中都不是文件。
  - smoke 和 normal：这三个名字只作为 st10_record.json 的 files 键出现，值是合成单位列表的 sha256，我已重算，一致。
  - st23：完全不出现。
- **代码同一**：src、run_e2b.py、tests、.gitignore、make_drill_inputs.py 在树 740a11c（冒烟、演练）、6041a9ed（pytest）和 8e2790a 中是同一组对象。

### D6 重放 SB2 与 E2 记录 —— 一致
脚本 `da_e2b_impl_r1_d_replay.py`。

- **假设**：一个未记录的值，如果前后最近的记录值都低于 0.80，就按低于 0.80 处理；对 T 也按同样方式处理。
- **SB2**：7 个运行的 s*、停止值和未记录步数都等于 test_5，且 7/7 等于 SB2 自己的记录。F-seq-707 和 A-seq-707 只比较转逐步的那次粗检（第 30 步），s* 在 43..48 之间，与 test_5 一致。
- **E2 F-stage1-202**：转逐步在第 30 或 36 步，s* ∈ {67, 68, 69}，不可能 COARSE_JUMP，共 6 种调度，s* = 69 时停止值 209/240。全部等于 test_6。

---

### 需要修改（BLOCK 的唯一原因）
- **位置**：`metrix/e2b/src/metrix_e2b/pipeline.py`
  - 第 1392 行：`preflight_probe.probe` 只返回 `g["a"]`。
  - 第 1449 行：`step2` 写 checks 时只保留 `("check_kind", "step", "event_seconds", "batches", "acq1", "acq2")` 这几个字段。
- **结果**：`results/preflight_record.json` 中 `preflight.runs.{F,A}.checks` 的 4 次检查只有值，没有 Score。
- **违反的条文**：
  - 协议第 12 节：每段的记录包括每次检查所打的批、其值与 Score；
  - 协议第 14 节：逐单位值包括每次检查的逐 fact Score。
- **后果**：这 4 次检查的 acq1/acq2 无法复算。按 data-auditor 定义，不可复算即 BLOCK。这些值不进入任何判定，METRIX-E2 的预检格式也同样没有 Score。
- **修复的两种做法**（二选一）：
  1. 在这 4 次检查里加入逐 fact Score，然后重跑冒烟和两次演练；
  2. 由 Review Gate 裁决预检的检查不属于第 12/14 节所说的「每次检查」。

### 不计入结论的观察
- **命名遗留**：
  - 实验记录的 Experiment ID 仍是 `METRIX-E2-…`，文中写「E2 protocol 11.2」，LABEL.txt 写「METRIX E2」，smoke_report 写「interpretation E2-I1」。按 5g 裁决应改为 E2B。
- **COARSE_JUMP 种子的 DEV 值**：st23 中 F-stage1-202 的评测值出现在仅报告的 DEV 量里（values、interference、stage1_vs_N），不参与比较。这与「记录，不参与比较」的写法相符。
- **冒烟在暂存代码上运行**：smoke 的 `code_dirty: true`，运行时的树是 740a11c。D5 已确认这棵树的代码与 8e2790a 相同。
- **test_6 的一处措辞**：「otherwise unrecorded in [0.80, 0.8708]」中的上界 0.8708 并不是记录能推出的，只影响文字。
- **预检逐步检查的多余键**：这次检查写了 `"acq2": None` 这个键，而运行记录里的检查不写这个键。

### 文件（都在 `/home/user/OpenMythos/metrix/e2b/audit/`）
| 项目 | 脚本 | 输出 |
|---|---|---|
| 共用 | `da_e2b_impl_r1_lib.py` | — |
| D1、D2 | `da_e2b_impl_r1_a_termination.py` | `da_e2b_impl_r1_a_termination_stdout.txt`、`da_e2b_impl_r1_drill_normal.json`、`da_e2b_impl_r1_drill_st23_coarse_jump.json` |
| D3、D4 | `da_e2b_impl_r1_b_schedule.py` | `da_e2b_impl_r1_b_schedule_stdout.txt` |
| D5 | `da_e2b_impl_r1_c_data.py` | `da_e2b_impl_r1_c_data_stdout.txt` |
| D6 | `da_e2b_impl_r1_d_replay.py` | `da_e2b_impl_r1_d_replay_stdout.txt` |

### 运行后的 `git status --short` 原始输出
`metrix/e2b/RUNBOOK_A100_E2B.md`、`metrix/e2b/reports/impl/runbook_checks.py`、`metrix/e2b/reviews/tree-8e2790a14e1d/` 不是我建的。HEAD 和暂存区树都没有变化。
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
?? metrix/e2b/reports/impl/runbook_checks.py
?? metrix/e2b/reviews/tree-8e2790a14e1d/
```

### 不一致的位置
1. D1：normal 演练的 `metrix/e2b/results/preflight_record.json` 中 `preflight.runs.F.checks[0,1]` 和 `preflight.runs.A.checks[0,1]` 缺 Score。
2. D2：st23_coarse_jump 演练的同一文件、同样 4 处缺 Score。
3. D4：smoke、normal、st23 三个仓库的同样 4 处缺 Score。

三处同出一源：`metrix/e2b/src/metrix_e2b/pipeline.py` 第 1392 行与第 1449 行。

结论：BLOCK