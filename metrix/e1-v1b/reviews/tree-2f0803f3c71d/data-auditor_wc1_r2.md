data-auditor 报告。METRIX-E1-V1B 实现阶段工作提交 1，数据审计第 2 轮（最后一轮）。

**结论：PASS。** 三项全部一致，没有 BLOCKER：
- A：改动范围与指令列出的 13 个文件完全相同。冻结文件、v1 协议和 14 个数据相关代码文件在两棵树中逐字节相同。
- B：在新冒烟 bundle 上重跑第 1 轮的 B–H，比较项数与第 1 轮完全相同，差异均为 0。应当相同的数值都相同，只有提交哈希、时间和计时不同。
- C：按协议，最后一个种子触发方法内提前结束、没有 NOT_RUN、第 1–12 步全部执行时，结论应为 PASS_EARLY_STOP（情形 c），不是 PASS。修正后的 termination.py 与新测试的断言都与此一致；新冒烟的自检为 PASS。

按 metrix/CLAUDE.md 第 10 节，我的信任状态为「待验证」，本 PASS 仅作参考。

## 审计对象与运行条件
- 被审计的是暂存树 2f0803f3c71d0d9f1c0396a0dd755bb70979ab6f（HEAD 7f87b2d673a2c963581105fe0e87620b92a73801）。对照的第 1 轮树为 4f87f0848f8389511d3826d68aced6ceecde08c7。冻结提交：v1b 为 cad9de8e…，v1 为 9a19e70e…。
- 运行环境：主机 vm，Claude Code 云容器，只用 CPU，没有 GPU，没有加载任何模型权重。
- 我按仓库中的 .claude/agents/data-auditor.md 执行，其 tools 行为 "Read, Grep, Glob, Write, Bash"。
- 所有脚本由我新写，只用标准库。没有 import、调用或复制 Executor 的代码（src/、tests/、reports/ 下的脚本）。termination.py 与测试文件只用 git cat-file 读取文本，既没有 import，也没有运行。
- 没有生成、读取或统计任何 TEST 数据。冒烟仓库里合成的 TEST 阶段记录，我只核对了标签和文件名。
- 两个 bundle 取自被审计树中的 blob，`git bundle verify` 后克隆到 /tmp/da_impl_wc1_r2/{smoke,trial}（新冒烟的 HEAD 为 da0ae8fe…，试跑的 HEAD 为 422d8489…）。第 1 轮的两个 bundle 取自 4f87f084，克隆到 /tmp/da_impl_wc1_r2/r1_{smoke,trial}。

运行命令：都在 /home/user/OpenMythos 下执行
`python3 -I -B metrix/e1-v1b/audit/da_impl_wc1_r2_<x>.py > metrix/e1-v1b/audit/da_impl_wc1_r2_<x>_stdout.txt 2>&1`，
其中 x 为 a_scope, b_data, c_leakage, d_acquisition, e_iso, f_compute, g_trial, h_records, i_r1_vs_r2, j_case_c。
C2 改用解释器 `/tmp/claude-0/s/664064341806/scratchpad/venv/bin/python -I -B`，只借用其中的 transformers 5.22.2，只加载 4 个 tokenizer 文件。

## A. diff 的范围（da_impl_wc1_r2_a_scope.py：44 项比较，0 处差异，PASS）

`git diff --name-status 4f87f0848f8389511d3826d68aced6ceecde08c7 2f0803f3c71d0d9f1c0396a0dd755bb70979ab6f` 的原始输出：
```
M	metrix/e1-v1b/SUBMISSION_NOTE.md
A	metrix/e1-v1b/reports/impl/wc1_fix_r1_tests_on_old_code.txt
M	metrix/e1-v1b/reports/impl/wc1_pytest.txt
M	metrix/e1-v1b/reports/impl/wc1_smoke.txt
M	metrix/e1-v1b/reports/impl/wc1_smoke/gpu_trial_smoke_repo.bundle
M	metrix/e1-v1b/reports/impl/wc1_smoke/smoke_repo.bundle
M	metrix/e1-v1b/reports/impl/wc1_smoke/smoke_report.json
M	metrix/e1-v1b/reports/impl/wc1_submission_note.txt
M	metrix/e1-v1b/src/metrix_e1v1b/interpretations.py
M	metrix/e1-v1b/src/metrix_e1v1b/pipeline.py
M	metrix/e1-v1b/src/metrix_e1v1b/termination.py
M	metrix/e1-v1b/tests/test_gpu_trial.py
M	metrix/e1-v1b/tests/test_termination.py
```
- **A1 文件清单**：与指令列出的改动 (1)–(5) 逐项相同。wc1_submission_note.txt 是重新生成 SUBMISSION_NOTE.md 的输出，属于第 (4) 项。
- **A2 独立核对**：我对两棵树各做 `git ls-tree -r`（8166 与 8167 个路径），按 blob id 逐个比较，结果与 A1 相同；metrix/e1-v1b/ 以外没有改动。
- **A3 冻结文件与数据代码**（git cat-file blob 的 sha256）：
  - 五个冻结文件在冻结提交、第 1 轮树、本轮树三处相同：827cd6aa…（协议）、2a35d40c…（DATA_MANIFEST）、667943a5…（SPLIT_MANIFEST）、5a05e5e7…（DAMAGE_MANIFEST）、0e793349…（TARGET_SPACE）。
  - v1 协议 df710d1c… 与 v1 冻结提交相同。PROTOCOL_FROZEN 4aa8a2ab… 与 HEAD 相同。
  - 14 个数据相关代码文件在两棵树中都相同：data, damage_data, leakage, evaluate, iso, train, stats, gate, gate_d, compute, contract, frozen, testgate, test_data。
- **A4 实际被测的代码就是被审计的代码**：
  - 测试树 83e4e92f 与本轮树之间只差 6 个记录文件；src/、tests/、run_v1b.py 共 51 个 blob 完全相同。
  - wc1_pytest.txt、wc1_smoke.txt、wc1_fix_r1_tests_on_old_code.txt 三份记录写的 write-tree 都是 83e4e92f。
  - wc1_fix_r1_tests_on_old_code.txt 中的两组 sha256 分别等于：「4f87f084 的 pipeline/termination + 本轮的两个测试文件」、「本轮的四个文件」。记录的结果是旧代码 "2 failed"、新代码 "2 passed"。
  - wc1_pytest.txt 为 "421 passed"。新增测试函数各 +1。
- **A5 送审 diff 文件**：review_input_r1_to_r2.diff 去掉第一行注释后，与 `git diff 4f87f084 2f0803f3` 逐字节相同；文件的 sha256 bdd0a82f… 与 tested_vs_reviewed_tree.txt 中记录的值相同。
- 与 Executor 一致。

## B. 在新冒烟 bundle 上重跑第 1 轮的 B–H

脚本只做了以下改动（已用 diff 核实）：
- 模块名由 r1 改为 r2。
- lib 中改了 TREE、WORKDIR、BUNDLE_HEAD_PREFIX（da0ae8f / 422d848），并新增常量 TREE_R1。
- H 中，v1_equality 在 pipeline.py 里的预期行号由 1302/1318/1385 改为 1305/1321/1388。这是本轮修正在其上方加了 3 行文档字符串造成的，属于预期变化。

| 部分 | 第 1 轮 | 第 2 轮 |
|---|---|---|
| B 数据 | 174 / 0 | 174 / 0 PASS |
| C L1–L8 DEV | 135 / 0 | 135 / 0 PASS |
| C2 解码 | 差异 0 | 差异 0 PASS |
| D 学习量检查 | 584 / 0 | 584 / 0 PASS |
| E iso 与场景 | 262 / 0 | 262 / 0 PASS |
| F ST11 估算 | 90 / 0 | 90 / 0 PASS |
| G GPU 试跑 | 143 / 0 | 143 / 0 PASS |
| H 记录 | 89 / 0 | 89 / 0 PASS |

**与第 1 轮的比较**（da_impl_wc1_r2_i_r1_vs_r2.py：125 项比较，0 处差异，PASS）。必须相同的项目是在比较之前事先定下的。

- **I0 工作目录与新 bundle 对应**：<work>/smoke/smoke_repo 与 <work>/trial/smoke_repo 的 HEAD 等于新 bundle 的 HEAD。所以 B、C、C2、D、G 读的 scratch 工作目录就是这次冒烟。
- **M1 数据哈希：相同。** step1_record 中 10 个文件的 canonical 与 byte 哈希、12 个 content_hashes，以及两个 bundle 中 trial_record 的 data_hashes。
- **M2 泄漏：相同。** step1_record.leakage 整个对象相同：
  - L1 = 0；L2 = 0.2（上限 0.25）；
  - L3a、L3b、L4、L5、L7 均为 0；
  - L6 与 L8 的 D1、D2 均为 0。
- **M3 a_q 序列：相同。** 24 个 run 记录的 [(q, a_q)]、q0、stop_step、stop_reason、steps_run 都相同；L_select 两个候选与 8 个试跑臂也相同。
  - F 的序列为 15:3/16 … 57:57/80 … 66:33/40。
  - A 的序列为 … 57:23/32 … 66:133/160。
  - L 的序列为 … 57:29/40 … 63:4/5。
- **M4 s_t 与 iso 状态：相同。** 所有方法、t、种子都是 REACHED：
  - F：0.70 时 s_t = 57，0.80 时 s_t = 66；
  - A：0.70 时 s_t = 57，0.80 时 s_t = 66；
  - L：0.70 时 s_t = 57，0.80 时 s_t = 63。
  - comparable 表全部为 COMPARABLE。
- **M5 TEST 清单：相同。** 共 18 项（method, run, seed, s_t, targets）。
- **M6：相同。** not_run 为 {}；early_stop.method_early_end 为 []；l_selection 选 3e-4；v1_equality 相同；Gate D 为 NOT_TESTED/NOT_TESTED，条件相同；gate0 对象相同；两份实验记录的 Status、Actual.method_early_end、Actual.not_run 相同。
- **M7 冒烟日志：相同。** 段序列 7 段、26 行 checks、第 9 步行、L 选择行、ST2/ST3 冒烟停止行、"smoke completed: NOT_TESTED"、终止前核对 41 行 present（实验记录名中的开始时间已归一化）、pending 1 行、"termination-check result: PASS"。
- **允许不同、实际也不同的值**：
  - 提交哈希与时间；
  - 各类秒数，例如预检 E 第 1 轮为 1.811 h，第 2 轮为 0.466 h，只是计时不同；
  - git status 文本；
  - margin 的 input_record 提交及其 sha256；
  - 记录中嵌入的解释条目，只有 V1B-I16 与 V1B-I18 的 text/reason 变了，这就是改动 (3)。
- **仅供参考**：两次冒烟共 145 个 state_sha256 全部相同，CPU 训练逐位可复现。
- **I9 输出逐行比较**：把两轮的 stdout 按行比较（替换树哈希和脚本名后）。差异行只有 bundle 的 sha 与 HEAD、计时、试跑记录 blob 的 sha、pipeline.py 的行号和实验记录的开始时间。

## C. 终止前核对的情形 (c)（da_impl_wc1_r2_j_case_c.py：57 项比较，0 处差异，PASS）

- **J1 依据的协议原文**（冻结协议，逐字核对 8 句）：
  - 10 c 定义方法内提前结束，并明确写到「触发提前结束的是最后一个种子(303)…」。
  - 10 g：方法内提前结束之后按 PASS_EARLY_STOP 处理。
  - 14：「第 1–12 步全部执行、且没有方法内提前结束时结论为 PASS」。
  - 14 (c)：「主实验中发生方法内提前结束…,有种子为 NOT_REACHED 或 NOT_RUN」。
- **J2 我的判定**：触发提前结束的种子 303 本身在 0.80 是 NOT_REACHED，所以 (c) 成立；同时「没有方法内提前结束」不成立，所以不能是 PASS。
  - **结论：PASS_EARLY_STOP（情形 c），不是 PASS。** (i) 无法核对时为 FAIL。
  - 另外 6 个情形的判定都与原文一致：无提前结束为 PASS；种子 101 触发为 PASS_EARLY_STOP；L EXCLUDED 为 PASS；Owner 不批准 TEST 加最后种子触发为 PASS_EARLY_STOP（情形 b、c）；崩溃为 FAIL。
  - 我在协议修订审计中写的程序（audit/da_rev2_r1_b_stoprules_stdout.txt 场景 S7），在实现存在之前对同一情形也判为 ['PASS_EARLY_STOP'] [cases: c]，与本轮一致。
- **J3 termination.py（只读）**：
  - 第 421 行为 `ok = PASS_EARLY_STOP if (stop is not None or not_run or early_ends) else "PASS"`。
  - 第 346 行 early_ends 来自 method_early_ends：读取 selection_freeze_record.json 的 early_stop.method_early_end，以及各实验记录 template.Actual.method_early_end。
  - 第 351 行：有提前结束时要求 (i)。第 424 行：有 problem 即为 FAIL。
  - 第 1 轮树中对应行为 `(stop is not None or not_run)`，在该情形下会给出 PASS，这就是被修正的缺陷。
  - 记录的产生一侧也核对了：
    - pipeline.main_method 中 `r.early_end.append(` 不在 `if rest:` 之内，所以没有剩余种子时也会记录；
    - 选择冻结记录与 actual_of 都写入 r.early_end；
    - iso.ends_method 在 0.80 为 NOT_REACHED 时返回原因。
- **J4 测试 test_early_end_case_c_by_the_last_seed（只读，全文已打印）**：
  - fixture 为完整运行（第 T、1–12 步，含 TEST 记录）。
  - 断言为：
    - 推送后为 PASS_EARLY_STOP，method_early_end == end，not_run == []，not_produced == []，early_stop is None；
    - 不在 git 工作区为 FAIL（"(i) cannot be checked"）；
    - 没有提前结束为 PASS。
  - 三处结论都与我的判定一致。
- **J5 新冒烟**：
  - 选择冻结记录与两份实验记录中的 method_early_end 都是 []；not_run 为 {}；所有种子在 0.80 都是 REACHED。我的判定为 PASS。
  - wc1_smoke.txt 的 termination-check 一段（原文已打印）以 "(i) working tree clean and pushed: checked"、"termination-check result: PASS"、"exit=0" 结尾，没有 method early end、NOT_PRODUCED 或 NOT_RUN 行。
  - smoke_report.json termination_self_check 为 (PASS, [], [], None)。
  - 与 Executor 一致。

## MINOR（登记，不构成 BLOCKER）
1–4. 第 1 轮登记的 MINOR 1–4 仍然适用：涉及的 frozen.py、V1B-I13、TARGET_SPACE 的 20.13 标签与 CPU 冒烟的局限，本轮都没有改动。
5. 仓库中 .claude/agents/data-auditor.md 的「只写入」一句只列出 metrix/e1-pilot/audit/ 与 metrix/e1-v1/audit/；本阶段的 metrix/e1-v1b/audit/ 只由调用文字指明。我按调用文字执行，与第 1 轮相同。建议 Review Gate 补正定义文字。
6. 情形 (c) 的整条路径（main_method 记录，再由 termination.check 读取）在冒烟中没有被实际执行，因为冒烟中没有提前结束。它只由单元测试 fixture 和我的静态阅读覆盖。

## 我自己脚本的更正（都是我的错误，与被审计代码无关）
- **A 首次运行**：
  - 先在 PROTOCOL_FROZEN 处崩溃。原因是冻结提交中本来就没有这个文件，改为与 HEAD 比较。
  - 再运行时 A5 报 1 处 DIFFERENT。原因是 diff 文件第一行是注释，改为去掉该行后比较。
  - 这两次的输出已被覆盖，没有保留。
- **I 首次运行**报 3 处 DIFFERENT，输出保留在 da_impl_wc1_r2_i_r1_vs_r2_firstrun_stdout.txt：
  - present 行中实验记录名的开始时间没有归一化；
  - 必须相同的键名 "reason" 也匹配到了嵌入的解释条目 V1B-I18。现在改为按条目 id 单独核对，只允许 V1B-I16 与 V1B-I18 不同。
  - 之后我又发现 Gate D 的比较用了不存在的键（两边都为 None，实际没有比较），改为比较 gate_d_status 等 7 个键和整个 gate0 对象。这次中间运行的输出没有保留。
- **J 首次运行**报 1 处 DIFFERENT，输出保留在 da_impl_wc1_r2_j_case_c_firstrun_stdout.txt。原因是 RESULTS_REL 在 record.py 中写成 FZ.V1B_REL + "/results"，我的正则只匹配字面量。修正后又加了与 S7 的交叉核对。
- 仓库中的 *_stdout.txt 都是最终脚本的完整输出。

## 文件（都在 /home/user/OpenMythos/metrix/e1-v1b/audit/）
- 共用：da_impl_wc1_r2_lib.py
- 各部分脚本与输出：
  - da_impl_wc1_r2_a_scope.py / _stdout.txt
  - da_impl_wc1_r2_b_data.py / _stdout.txt
  - da_impl_wc1_r2_c_leakage.py / _stdout.txt
  - da_impl_wc1_r2_c2_decode.py / _stdout.txt
  - da_impl_wc1_r2_d_acquisition.py / _stdout.txt
  - da_impl_wc1_r2_e_iso.py / _stdout.txt
  - da_impl_wc1_r2_f_compute.py / _stdout.txt
  - da_impl_wc1_r2_g_trial.py / _stdout.txt
  - da_impl_wc1_r2_h_records.py / _stdout.txt
  - da_impl_wc1_r2_i_r1_vs_r2.py / _stdout.txt / _firstrun_stdout.txt
  - da_impl_wc1_r2_j_case_c.py / _stdout.txt / _firstrun_stdout.txt
- git status 输出：da_impl_wc1_r2_git_after.txt
- 第 1 轮的 da_impl_wc1_r1_* 没有改动，修改时间仍为 07:16–07:31。
- 临时文件：
  - /tmp/da_impl_wc1_r2/（克隆）
  - /tmp/claude-0/s/664064341806/scratchpad/da_r2_pipeline_view.py
  - /tmp/claude-0/s/664064341806/scratchpad/da_r2_term_view.py
  - /tmp/claude-0/s/664064341806/scratchpad/da_r2_tt_view.py
  - /tmp/claude-0/s/664064341806/scratchpad/da_r2_status_now.txt
  - 后四个是 git cat-file 读出的只读副本与 status 快照。

## `git status --short`（运行后的原始输出）
运行后 `git write-tree` 仍为 2f0803f3c71d0d9f1c0396a0dd755bb70979ab6f，HEAD 仍为 7f87b2d6…。

audit/ 以外的未跟踪项都不是我写的，与第 1 轮报告所列相同，另加 reviews/tree-2f0803f3c71d/（07:56 写入，早于本次调用）。我写入的只有 audit/da_impl_wc1_r2_*。
```
A  metrix/e1-v1b/.gitignore
A  metrix/e1-v1b/SUBMISSION_NOTE.md
A  metrix/e1-v1b/reports/impl/make_submission_note.py
A  metrix/e1-v1b/reports/impl/wc1_fix_r1_tests_on_old_code.txt
A  metrix/e1-v1b/reports/impl/wc1_pytest.txt
A  metrix/e1-v1b/reports/impl/wc1_smoke.txt
A  metrix/e1-v1b/reports/impl/wc1_smoke/gpu_trial_smoke_repo.bundle
A  metrix/e1-v1b/reports/impl/wc1_smoke/smoke_repo.bundle
A  metrix/e1-v1b/reports/impl/wc1_smoke/smoke_report.json
A  metrix/e1-v1b/reports/impl/wc1_submission_note.txt
A  metrix/e1-v1b/requirements.lock
A  metrix/e1-v1b/run_v1b.py
A  metrix/e1-v1b/src/metrix/e1_v1b/__init__.py
A  metrix/e1-v1b/src/metrix/e1_v1b/check_leakage.py
A  metrix/e1-v1b/src/metrix_e1v1b/__init__.py
A  metrix/e1-v1b/src/metrix_e1v1b/_cli.py
A  metrix/e1-v1b/src/metrix_e1v1b/approvals.py
A  metrix/e1-v1b/src/metrix_e1v1b/compute.py
A  metrix/e1-v1b/src/metrix_e1v1b/contract.py
A  metrix/e1-v1b/src/metrix_e1v1b/damage_data.py
A  metrix/e1-v1b/src/metrix_e1v1b/data.py
A  metrix/e1-v1b/src/metrix_e1v1b/errors.py
A  metrix/e1-v1b/src/metrix_e1v1b/evaluate.py
A  metrix/e1-v1b/src/metrix_e1v1b/frozen.py
A  metrix/e1-v1b/src/metrix_e1v1b/gate.py
A  metrix/e1-v1b/src/metrix_e1v1b/gate_d.py
A  metrix/e1-v1b/src/metrix_e1v1b/interpretations.py
A  metrix/e1-v1b/src/metrix_e1v1b/iso.py
A  metrix/e1-v1b/src/metrix_e1v1b/leakage.py
A  metrix/e1-v1b/src/metrix_e1v1b/mode.py
A  metrix/e1-v1b/src/metrix_e1v1b/models.py
A  metrix/e1-v1b/src/metrix_e1v1b/names.py
A  metrix/e1-v1b/src/metrix_e1v1b/pipeline.py
A  metrix/e1-v1b/src/metrix_e1v1b/record.py
A  metrix/e1-v1b/src/metrix_e1v1b/stats.py
A  metrix/e1-v1b/src/metrix_e1v1b/stops.py
A  metrix/e1-v1b/src/metrix_e1v1b/synthetic.py
A  metrix/e1-v1b/src/metrix_e1v1b/termination.py
A  metrix/e1-v1b/src/metrix_e1v1b/test_data.py
A  metrix/e1-v1b/src/metrix_e1v1b/testgate.py
A  metrix/e1-v1b/src/metrix_e1v1b/train.py
A  metrix/e1-v1b/tests/conftest.py
A  metrix/e1-v1b/tests/test_approvals.py
A  metrix/e1-v1b/tests/test_contract.py
A  metrix/e1-v1b/tests/test_damage_data.py
A  metrix/e1-v1b/tests/test_data_hashes.py
A  metrix/e1-v1b/tests/test_environment.py
A  metrix/e1-v1b/tests/test_evaluate.py
A  metrix/e1-v1b/tests/test_gate.py
A  metrix/e1-v1b/tests/test_gate_d.py
A  metrix/e1-v1b/tests/test_gpu_trial.py
A  metrix/e1-v1b/tests/test_iso.py
A  metrix/e1-v1b/tests/test_leakage.py
A  metrix/e1-v1b/tests/test_run_v1b.py
A  metrix/e1-v1b/tests/test_scenarios.py
A  metrix/e1-v1b/tests/test_st12.py
A  metrix/e1-v1b/tests/test_stats.py
A  metrix/e1-v1b/tests/test_step11.py
A  metrix/e1-v1b/tests/test_stops.py
A  metrix/e1-v1b/tests/test_termination.py
A  metrix/e1-v1b/tests/test_testgate.py
A  metrix/e1-v1b/tests/test_train.py
?? metrix/e1-v1b/RUNBOOK_A100_V1B.md
?? metrix/e1-v1b/audit/da_impl_wc1_r1_a_frozen.py
?? metrix/e1-v1b/audit/da_impl_wc1_r1_a_frozen_stdout.txt
?? metrix/e1-v1b/audit/da_impl_wc1_r1_b_data.py
?? metrix/e1-v1b/audit/da_impl_wc1_r1_b_data_stdout.txt
?? metrix/e1-v1b/audit/da_impl_wc1_r1_c2_decode.py
?? metrix/e1-v1b/audit/da_impl_wc1_r1_c2_decode_stdout.txt
?? metrix/e1-v1b/audit/da_impl_wc1_r1_c_leakage.py
?? metrix/e1-v1b/audit/da_impl_wc1_r1_c_leakage_stdout.txt
?? metrix/e1-v1b/audit/da_impl_wc1_r1_d_acquisition.py
?? metrix/e1-v1b/audit/da_impl_wc1_r1_d_acquisition_stdout.txt
?? metrix/e1-v1b/audit/da_impl_wc1_r1_e_iso.py
?? metrix/e1-v1b/audit/da_impl_wc1_r1_e_iso_stdout.txt
?? metrix/e1-v1b/audit/da_impl_wc1_r1_f_compute.py
?? metrix/e1-v1b/audit/da_impl_wc1_r1_f_compute_stdout.txt
?? metrix/e1-v1b/audit/da_impl_wc1_r1_g_trial.py
?? metrix/e1-v1b/audit/da_impl_wc1_r1_g_trial_stdout.txt
?? metrix/e1-v1b/audit/da_impl_wc1_r1_git_after.txt
?? metrix/e1-v1b/audit/da_impl_wc1_r1_h_records.py
?? metrix/e1-v1b/audit/da_impl_wc1_r1_h_records_stdout.txt
?? metrix/e1-v1b/audit/da_impl_wc1_r1_lib.py
?? metrix/e1-v1b/audit/da_impl_wc1_r2_a_scope.py
?? metrix/e1-v1b/audit/da_impl_wc1_r2_a_scope_stdout.txt
?? metrix/e1-v1b/audit/da_impl_wc1_r2_b_data.py
?? metrix/e1-v1b/audit/da_impl_wc1_r2_b_data_stdout.txt
?? metrix/e1-v1b/audit/da_impl_wc1_r2_c2_decode.py
?? metrix/e1-v1b/audit/da_impl_wc1_r2_c2_decode_stdout.txt
?? metrix/e1-v1b/audit/da_impl_wc1_r2_c_leakage.py
?? metrix/e1-v1b/audit/da_impl_wc1_r2_c_leakage_stdout.txt
?? metrix/e1-v1b/audit/da_impl_wc1_r2_d_acquisition.py
?? metrix/e1-v1b/audit/da_impl_wc1_r2_d_acquisition_stdout.txt
?? metrix/e1-v1b/audit/da_impl_wc1_r2_e_iso.py
?? metrix/e1-v1b/audit/da_impl_wc1_r2_e_iso_stdout.txt
?? metrix/e1-v1b/audit/da_impl_wc1_r2_f_compute.py
?? metrix/e1-v1b/audit/da_impl_wc1_r2_f_compute_stdout.txt
?? metrix/e1-v1b/audit/da_impl_wc1_r2_g_trial.py
?? metrix/e1-v1b/audit/da_impl_wc1_r2_g_trial_stdout.txt
?? metrix/e1-v1b/audit/da_impl_wc1_r2_git_after.txt
?? metrix/e1-v1b/audit/da_impl_wc1_r2_h_records.py
?? metrix/e1-v1b/audit/da_impl_wc1_r2_h_records_stdout.txt
?? metrix/e1-v1b/audit/da_impl_wc1_r2_i_r1_vs_r2.py
?? metrix/e1-v1b/audit/da_impl_wc1_r2_i_r1_vs_r2_firstrun_stdout.txt
?? metrix/e1-v1b/audit/da_impl_wc1_r2_i_r1_vs_r2_stdout.txt
?? metrix/e1-v1b/audit/da_impl_wc1_r2_j_case_c.py
?? metrix/e1-v1b/audit/da_impl_wc1_r2_j_case_c_firstrun_stdout.txt
?? metrix/e1-v1b/audit/da_impl_wc1_r2_j_case_c_stdout.txt
?? metrix/e1-v1b/audit/da_impl_wc1_r2_lib.py
?? metrix/e1-v1b/reports/impl/branch_rules.txt
?? metrix/e1-v1b/reports/impl/drills/
?? metrix/e1-v1b/reports/impl/setup_dryrun.sh
?? metrix/e1-v1b/reports/impl/setup_dryrun.txt
?? metrix/e1-v1b/reviews/tree-2f0803f3c71d/
?? metrix/e1-v1b/reviews/tree-4f87f0848f83/
?? metrix/e1-v1b/scripts/
```

结论：PASS