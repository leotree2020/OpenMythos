# data-auditor round 1, staged tree c4d8c691ec7c169354f25f673e29fa2de1d716b2 (stage C, second work commit; includes the termination drill, Owner item 12)
# raw transcript: data-auditor_round1_transcript.jsonl; invocation text: data-auditor_round1_prompt.txt
---
# data-auditor 审查结论：暂存树 c4d8c691ec7c169354f25f673e29fa2de1d716b2（阶段 C 第二个工作提交，第 1 轮）

四项核对的比对结果均为 0 不一致、0 缺项；终止前核对演练的三个数为：比对项数 27,201，不一致数 0，清单缺项数 0。无 BLOCKER，无须修复的实质性 MAJOR，登记 6 条 MINOR。按 metrix/CLAUDE.md 第 10 节，data-auditor 仍为「待验证」，本 PASS 仅作参考。

- **运行环境：** 主机 `vm`（Claude Code 云端容器，仅 CPU），Python 3.13.18（scratchpad/venv）。未加载任何权重，未生成、读取或统计 TEST。
- **定义文件：** 已先读 `.claude/agents/data-auditor.md`，以它为完整定义。
- **防范对象：** 按 IMPL_C1_RULING 原文判定，范围外的边缘情况记为 MINOR。
- **V1-I5：** 本轮不涉及 L8 的 TEST 计数。

**审查对象核对**（`ic_w2_0_object.py`，PASS）：
- HEAD 为 5ebe3190…，`git write-tree` 为 c4d8c691…，工作区与暂存区相同。
- 冒烟实际运行的树 5d0a8585 与审查树相比，只多出 4 个冒烟输出文件，代码完全相同。
- 克隆中的 `smoke_report.json` 与审查树中的逐字节相同（sha256 37be8a9a…）。

**一键运行与输出：**
- 命令：`bash metrix/e1-v1/audit/ic_w2_run_all.sh <venv python> <smoke_evidence> <scratchpad>`
- 每项的完整 stdout 在 `metrix/e1-v1/audit/stdout/impl_c/`，汇总见 `ic_w2_run_log.txt`。
- 所有脚本都是本轮新写，不 import、不调用、不复制 Executor 的代码；规则只取自冻结协议、四个 JSON 和已接受的解释。

## 1. 终止前核对演练（Owner 第 12 项；协议第 14 节 (1)(2)）

**命令：**
```
git clone --branch metrix-e1-v1-protocol-v1 <bare repo> metrix/e1-v1/audit/tmp_drill_clone
python -I metrix/e1-v1/audit/termination_check.py metrix/e1-v1/audit/tmp_drill_clone
```
- 克隆 HEAD 为 e30ab44b…，共 34 个提交。
- 克隆之后只读这个克隆，未再访问 smoke_evidence 的其它内容和本仓库的 `results/`。

**预期如何得出：** 全部按协议条文由逐单位值重算。
- 每个问句的 4 个候选分数判对错，并列判为错。
- 事实层：Score、CB、EM、AllCorrect，再汇总为 Acq、各 stratum、unread、Acc_CB、FPR、Spill、EM。
- D1：逐窗口 NLL 先算 d，再算 D1-all、D1-diff、D1-same 和逐领域值，PPL% 按 100·(exp(dNLL)−1)。D2：按字母分数判对错，D2 = mean(c_N − c_θ)。
- bootstrap 按第 8 节和 B10–B12：`rng_rule(20261130, purpose)`，B = 10,000；事实先 natural 后 random 分层；D1 在领域内重抽；D2 不分层；百分位按 B11；σ_N 的分母为 B − 1。
- iso 按第 6.4 节用精确有理数，保存规则按第 6.7 节，Gate D 按第 7.5 节，Gate 0 按第 9.1 节，结论词按第 9.4 节，ST11 按第 12 节公式。
- 记账：FLOPs = 6·P·T，A 的锚文本另加 8·P·T_anchor。
- MARGIN_RECORD 的输入 sha256 由克隆中该提交的 git 对象重算。

**实际结果（`stdout/impl_c/termination_check.txt`）：**

| 计数 | 值 |
|---|---|
| (1) 清单 | 13 条 reported_values，展开为 92 个（文件，字段）对（runs 按 DOSE_SPACE 展开为 21 次训练，实验记录 2 份），`test_details/` 非空（10 个文件），另有 `audit/st10_test_counts.json`；连同条目文字所列的下层项共 3,382 项，**缺 0 项** |
| (2) 比对项数 | **27,201**：其中汇总值、Gate、iso 与记录值 6,810 项；逐单位一致性 20,391 项（对错、预测、top-2 差、每条 fact 的 Score/CB/EM/AllCorrect） |
| 不一致数 | **0** |

- **与 Executor 是否一致：** 一致。同一克隆再跑一次，stdout 逐字节相同。
- **audit/termination_check.\*：** 由我写，是本次核对的输出（`termination_check.py`、`stdout/impl_c/termination_check.txt`、`termination_check_drill.md`）。
- **脚本自身的灵敏度：** 在克隆副本中埋入 11 处已知改动，全部被报出（`ic_w2_5_mutation.py`，stdout 为 `ic_w2_5_mutation.txt`）。例如某个 CI 加 1e-9、某个窗口 NLL 加 1e-6、删除字段、删除一个 test_details 文件。

**只能核对存在、上限与一致性的值：** 第 1 步 L1–L8 的 DEV 计数、checkpoint 哈希与 G-D1 的张量相等、预检计时、合成的 ST10 计数。原因是数据文件和 checkpoint 按第 14 节留在 `<work>`。

**附加一致性核对（不在 §14 (2) 范围内）：** 10,195 项，42 处差异，记为 MINOR-1，见下表。

## 2. 人造序列的设计运行（`ic_w2_2_synthetic.py`，stdout 为 `ic_w2_2_synthetic.txt`）

- **重算内容：** 用同一组自写函数从 `inputs` 重算以下 outputs：iso（含 w 的精确分数）、可比较状态、第 6.7 节保存清单、test_checkpoints（38 个）、噪声基线与 margin、DEV 的 Gate M、Acq_TEST 与匹配、TEST 的 Gate M（D2 合格一次、D2_NOT_QUALIFIED 一次）、主比较、四个结论词清单。
- **结果：** 比对 **11,554 项，不一致 0**，与 Executor 一致。

**走到的路径：**
- 夹逼，以及 w = 1（F-seed202 在 t = 0.70）。
- 非单调曲线，并取第一次越过的 j\*（F-seed303）。
- 第一个剂量点已 ≥ t，记 NOT_REACHED。
- 从未越过，记 NOT_REACHED。
- 一个种子 NOT_REACHED 使方法 NOT_REACHED（第 6.4 节第 4 条）。
- 相邻点跳变大于 0.10、但两端都在 τ_DEV 内，仍判为夹逼（A-seed303 在 t = 0.90：43/50 → 97/100）。
- MATCHED（L 在 0.70、0.80，A 在 0.80）和 MATCH_FAILED（L 在 0.90，|0.98 − 0.90| > 0.05）。
- 四个结论词各至少一次；per-domain 和 D2_NOT_QUALIFIED 两种不给词的情形；主比较的种子与平均都用 97.5% CI。

**未走到：** 「有一端离 t 超过 τ_DEV，因而 NOT_REACHED」这条路径（MINOR-2）。

## 3. TEST 隔离（`ic_w2_3_testiso.py`，stdout 为 `ic_w2_3_testiso.txt`，PASS）

- **静态检查：** 用 ast 检查 `synthetic.py`，以及 test_stage 往下一层调用的 `testgate.check_checkout/test_models/auditor_counts_record`、`record.pushed_record`、`test_data.test_per_fact`、`pipeline.write_test_detail/test_result_content`。
  - 没有调用任何 TEST 构造函数（build_test_qa、build_d1_test、build_d2_test、run_test_part），也没有调用 `fill`、open 或 parquet 读取。
  - 三个 TEST 文件名只作为合成单位列表的字典键出现。
  - `_test_questions` 只生成（fact_id, template_id），不生成题目文本。
- **冒烟报告中的拒绝记录：** test_generator 返回 1 且没有输出目录；test-evaluate 返回 1，前后的 results 状态都为空；authorization 因 PENDING 解释被拒；evaluate_test 被拒；`test_files_under_work` 为 []。
- **冒烟日志：** 对 --work 查找三个 TEST 文件名的结果为 0；本仓库 `metrix/e1-v1/results` 在冒烟前后的 git status 都为空。
- **--work 下：** 只列文件名，不打开文件。共 684 个文件，没有 TEST 文件名；`--work/data` 下只有非 TEST 文件；克隆中也没有。
- **本仓库 results/：** 带 `--ignored` 的 status、ls-files、log 都为空，目录不存在。
- **克隆中的 test_details：** 没有题目文本、ids、prompt 或答案字母字段（符合 V1-I30）。

## 4. 数据哈希（`ic_w2_4_data.py`，stdout 为 `ic_w2_4_data.txt`）

- **结果：** 36 项比对，不一致 0。
- **九个非 TEST 文件：** step1_record 中的规范化 sha256、PROTOCOL_FROZEN 表中的值、DATA_MANIFEST 的 `reference_canonical_sha256`、environment 中记录的值，四者相同。
- **其它：**
  - `content_hashes` 中 facts、pilot_facts、anchor_texts 三项等于冻结值（0fc5ad81…、406c8801…、8828bc4f…）。
  - 9 个输入文件的 sha256 都在 PROTOCOL_FROZEN 中。
  - 协议与四个 JSON 的字节哈希在冻结清单、克隆和 step1 三处相同。

## 登记的 MINOR（不须修复）

| # | 内容 |
|---|---|
| 1 | 两份实验记录中每次训练的 `Compute accounting…runs[<run>].accounting.wall_seconds` 取的是最后一个剂量点的值，比 `runs/<run>.json` 的 `accounting.wall_seconds` 少最后一步之后的尾段，相差 ≤ 8.5e-5 秒，共 42 处。不进入任何门槛、指标或 ST7/ST11。若正式核对时有审查方从严，会被计为不一致；建议统一取值来源 |
| 2 | 设计运行缺少「一端超出 τ_DEV → NOT_REACHED」的情形。`synthetic.py` 文档字符串说有 "a jump over tau_DEV"，但对应的 A-seed303 在 t = 0.90 两端都在 τ 内。该路径只有 `tests/test_iso.py::test_exactly_tau_is_allowed_one_step_more_is_not` 覆盖。建议改文字或补一个情形 |
| 3 | 设计运行中合成的 state_sha256 只由（种子，剂量点）决定：F 与 A 在剂量点 5、6 共 6 组相同。本次不经 TEST 标记所以无害；若送入标记，V1-I23 会拒绝 |
| 4 | 冒烟只记录了 ST2–ST5 的 would-stop，没有 ST14、ST19，尽管冒烟数值不满足 G-D3 的 D1 条件和 G0.3–G0.7。原因是冒烟模式把 Gate 状态固定为 NOT_TESTED、st14 固定为 False。正式模式下的状态词、原因和第 9.7 节最终状态，冒烟和演练都没有走到，只有单元测试覆盖 |
| 5 | 冒烟中 TEST 生成器和 test-evaluate 是被「代码有未提交改动」这一前置检查拦下的，而不是被 PENDING 闸门拦下；PENDING 的拒绝只在函数层（authorization）演示过 |
| 6 | 交 Review Gate，与 V1-I30（PENDING）有关：TEST 的 D2 不入库答案字母，所以 TEST 上的 D2 对错无法由 4 个字母分数独立复算，演练只能采用记录中的对错标志 |

说明：冒烟中 S 的自身映射只评了 1 条 fact（`"facts": 1`），这是冒烟只评部分 fact 造成的，正式运行评全部 240 条。

## 文件路径

**脚本：**
- `/home/user/OpenMythos/metrix/e1-v1/audit/termination_check.py`
- `/home/user/OpenMythos/metrix/e1-v1/audit/ic_w2_0_object.py`
- `/home/user/OpenMythos/metrix/e1-v1/audit/ic_w2_2_synthetic.py`
- `/home/user/OpenMythos/metrix/e1-v1/audit/ic_w2_3_testiso.py`
- `/home/user/OpenMythos/metrix/e1-v1/audit/ic_w2_4_data.py`
- `/home/user/OpenMythos/metrix/e1-v1/audit/ic_w2_5_mutation.py`
- `/home/user/OpenMythos/metrix/e1-v1/audit/ic_w2_run_all.sh`

**演练结论：** `/home/user/OpenMythos/metrix/e1-v1/audit/termination_check_drill.md`

**完整 stdout：** 在 `/home/user/OpenMythos/metrix/e1-v1/audit/stdout/impl_c/` 下：
- `termination_check.txt`
- `ic_w2_0_object.txt`
- `ic_w2_2_synthetic.txt`
- `ic_w2_3_testiso.txt`
- `ic_w2_4_data.txt`
- `ic_w2_5_mutation.txt`
- `ic_w2_run_log.txt`

**临时目录（不要提交）：**
- `/home/user/OpenMythos/metrix/e1-v1/audit/tmp_drill_clone`：演练用的克隆，按约定由 Executor 移出仓库。
- `/tmp/claude-0/-home-user-OpenMythos/b3551989-af9a-5082-b503-8ce41f0ead69/scratchpad/audit_mutation`：埋改动用的克隆副本。

## 运行后的 `git status --short`（原始输出；`git write-tree` 仍为 c4d8c691…，暂存区未改动）
```
M  metrix/e1-v1/reports/impl/PROVENANCE.md
A  metrix/e1-v1/reports/impl/c/provenance_check_w2.txt
M  metrix/e1-v1/reports/impl/c/provenance_diffs.txt
A  metrix/e1-v1/reports/impl/c/smoke/smoke_repo.bundle
A  metrix/e1-v1/reports/impl/c/smoke/smoke_report.json
A  metrix/e1-v1/reports/impl/c/t5_wc2_pytest.txt
A  metrix/e1-v1/reports/impl/c/t6_smoke.txt
A  metrix/e1-v1/run_v1.py
M  metrix/e1-v1/src/metrix_e1v1/interpretations.py
M  metrix/e1-v1/src/metrix_e1v1/mode.py
A  metrix/e1-v1/src/metrix_e1v1/models.py
A  metrix/e1-v1/src/metrix_e1v1/pipeline.py
A  metrix/e1-v1/src/metrix_e1v1/synthetic.py
M  metrix/e1-v1/src/metrix_e1v1/test_data.py
M  metrix/e1-v1/src/metrix_e1v1/testgate.py
M  metrix/e1-v1/src/metrix_e1v1/train.py
M  metrix/e1-v1/tests/test_damage_data.py
A  metrix/e1-v1/tests/test_run_v1.py
M  metrix/e1-v1/tests/test_testgate.py
?? metrix/e1-v1/audit/ic_0_object.py
?? metrix/e1-v1/audit/ic_1_interp_gate_m.py
?? metrix/e1-v1/audit/ic_2_ib24.py
?? metrix/e1-v1/audit/ic_3_ib47.py
?? metrix/e1-v1/audit/ic_4_runner.py
?? metrix/e1-v1/audit/ic_4_testpaths.py
?? metrix/e1-v1/audit/ic_5_termination.py
?? metrix/e1-v1/audit/ic_6_runs_ignored.py
?? metrix/e1-v1/audit/ic_lib.py
?? metrix/e1-v1/audit/ic_r2_0_object.py
?? metrix/e1-v1/audit/ic_r2_1_runs.py
?? metrix/e1-v1/audit/ic_r2_2_paths.py
?? metrix/e1-v1/audit/ic_r2_3_scope.py
?? metrix/e1-v1/audit/ic_r2_5_testpaths.py
?? metrix/e1-v1/audit/ic_r2_lib.py
?? metrix/e1-v1/audit/ic_r2_rerun.py
?? metrix/e1-v1/audit/ic_r2_run_all.sh
?? metrix/e1-v1/audit/ic_run_all.sh
?? metrix/e1-v1/audit/ic_tg.py
?? metrix/e1-v1/audit/ic_w2_0_object.py
?? metrix/e1-v1/audit/ic_w2_2_synthetic.py
?? metrix/e1-v1/audit/ic_w2_3_testiso.py
?? metrix/e1-v1/audit/ic_w2_4_data.py
?? metrix/e1-v1/audit/ic_w2_5_mutation.py
?? metrix/e1-v1/audit/ic_w2_run_all.sh
?? metrix/e1-v1/audit/stdout/impl_c/
?? metrix/e1-v1/audit/termination_check.py
?? metrix/e1-v1/audit/termination_check_drill.md
?? metrix/e1-v1/audit/tmp_drill_clone/
?? metrix/e1-v1/reviews/tree-064ab43b3ca485356b54fa20036e0df5740fcd93/
?? metrix/e1-v1/reviews/tree-45330bd7eef11fe1fa53be230bef0a4714d968c8/
?? metrix/e1-v1/reviews/tree-c4d8c691ec7c169354f25f673e29fa2de1d716b2/
```
暂存的条目与审查开始前相同。本轮新增的未跟踪文件全部在 `metrix/e1-v1/audit/` 下；三个 `reviews/tree-*` 目录和 `ic_*`、`ic_r2_*` 文件在开始前就已存在。

结论：PASS
