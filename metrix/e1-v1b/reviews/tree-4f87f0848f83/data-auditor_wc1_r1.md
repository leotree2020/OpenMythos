data-auditor 报告。METRIX-E1-V1B 实现阶段工作提交 1，数据审计第 1 轮。

- 审计对象：暂存树 4f87f0848f8389511d3826d68aced6ceecde08c7（HEAD 7f87b2d673a2c963581105fe0e87620b92a73801）。
- 冻结提交：v1b 为 cad9de8e594c400083cabffcd99830c94b81f486，v1 为 9a19e70e1bc16130368caa00bd1bf6fbc126bc8c。
- 运行环境：主机 vm，Claude Code 云容器，只用 CPU，无 GPU，没有加载任何模型权重。
- 我按仓库中的 .claude/agents/data-auditor.md 执行，其 tools 行为 "Read, Grep, Glob, Write, Bash"。
- 所有脚本由我新写，只用标准库，没有 import、调用或复制 Executor 的代码（src/、tests/、reports/ 下的脚本）。E 部分的判定程序逐字复制自我自己的 audit/da_rev2_r1_b_stoprules.py，已在 E0 核对。
- 两个 bundle 由被审计树中的 blob 写出，`git bundle verify` 后克隆到 /tmp/da_impl_wc1_r1/{smoke,trial}；冒烟仓库 HEAD 为 d38256bd…，试跑仓库 HEAD 为 9d939381…。
- 没有生成、读取或统计任何 TEST 数据。
- 我的信任状态为「待验证」，本 PASS 仅作参考。

运行命令：除 C2 外，每部分都在 /home/user/OpenMythos 下执行
`python3 -I -B metrix/e1-v1b/audit/da_impl_wc1_r1_<x>.py > metrix/e1-v1b/audit/da_impl_wc1_r1_<x>_stdout.txt 2>&1`。
C2 换用解释器 `/tmp/claude-0/s/664064341806/scratchpad/venv/bin/python -I -B`，只借用其中的 transformers 5.22.2，只加载 tokenizer 文件。

## 各项结果

**A. 冻结文件**（da_impl_wc1_r1_a_frozen.py，74 项比较，0 处差异，PASS）
- 原始字节 sha256：五个 v1b 文件取自 `git cat-file blob cad9de8e:…`，v1 协议取自 `git cat-file blob 9a19e70e:…`，与 PROTOCOL_FROZEN（sha256 4aa8a2ab…）、工作区、被审计树三方全部一致：
  - 827cd6aa… METRIX_E1V1B_PROTOCOL.md
  - 2a35d40c… DATA_MANIFEST.json
  - 667943a5… SPLIT_MANIFEST.json
  - 5a05e5e7… DAMAGE_MANIFEST.json
  - 0e793349… TARGET_SPACE.json
  - df710d1c… metrix/e1-v1/METRIX_E1V1_PROTOCOL.md
- 静态阅读 frozen.py：
  - 六个路径常量在第 41–53 行（FROZEN_FILES 第 48 行，V1_PROTOCOL_REL 第 52 行）；
  - PROTOCOL_FROZEN 的解析在第 230、245、247、248 行；
  - load() 在第 525–568 行（git_blob 第 271 行，revised_protocol 核对第 547 行，复制 JSON 的核对第 551 行）；
  - pipeline.py 第 240、361 行调用 FZ.load。
- 与 Executor 一致。

**B. 数据**（da_impl_wc1_r1_b_data.py，174 项比较，0 处差异，PASS）
- 冒烟 work/data 中 9 个非 TEST 文件的规范化 sha256、facts/pilot_facts/anchor_texts/template_set 的内容哈希，与 DATA_MANIFEST、PROTOCOL_FROZEN、冒烟 step1_record、两份试跑记录、v1 results/step1_record.json 全部一致。
- data/ 与两个冒烟仓库的全部提交中都没有 TEST 数据文件。冒烟仓库里 30 个合成 TEST 阶段记录都标有 SYNTHETIC/SMOKE；我只核对了标签和文件名，没有读其内容。
- MMLU 的 test parquet 没有被打开。
- 与 Executor 一致。

**C. L1–L8 DEV**
- da_impl_wc1_r1_c_leakage.py：135 项比较，0 处差异，PASS。
  - L1 = 0；L2 = 0.2（capital.DEV.1/capital.TRAIN.1）；L3a 0/160；L3b 0/240；L4 0/640；L5 0；L6 D1 = 0，D2 = 0；L7 0/320；L8 0/0（共 640）。
  - 与冒烟 step1 和 v1 step1 的泄漏记录逐项相同，只有 frozen_commit 不同。
  - L1 用到的 TEST 模板来自冻结的 SPLIT_MANIFEST 模板定义，不是 TEST 数据。
- da_impl_wc1_r1_c2_decode.py：0 处差异，PASS。
  - 4 个 tokenizer 文件的哈希与 PROTOCOL_FROZEN 相同。
  - 锚文本 512 篇、D1 DEV 窗口 400 个，text != decode(ids) 都为 0；长度上限 128/256 都满足。
  - 锚文本解码哈希为 8828bc4f…，与冻结值相同。
- 与 Executor 一致。

**D. 学习量检查**（da_impl_wc1_r1_d_acquisition.py，584 项比较，0 处差异，PASS）
- 正式模式只打分我独立确定的 240 个 learned 事实：480 题 × 4 候选 = 1920 个输入。不含 unread、TRAIN 闭卷、D1、D2、EM。
- 冒烟中每次检查的 fact_scores 都只含 smoke_subset 的两个事实 {E1V1-L-capital-nat-01, E1V1-L-capital-rnd-01}。
- a_q_measured 按精确分数等于这些 Score 的平均值。
- 设计值 a_q = min(480, 6q + c)/480 成立。
- 检查步序列符合两段式规则：q0 = 45；F/A 在 66 步停止，L 与 L_select 在 63 步停止。
- 与 Executor 一致。

**E. iso 判定与选择冻结**（da_impl_wc1_r1_e_iso.py，262 项比较，0 处差异，PASS）
- E0：复制的两段代码与原文件第 136–179 行（sha256 b698066e…）、第 279–380 行（sha256 166a99b8…）逐字相同。
- E1，冒烟：
  - L 选择：1e-4 与 3e-4 都是 REACHED，s = 63，a = 4/5；R = [0.0001, 0.0003]，选定 3e-4。
  - F：0.70 时 s = 57（57/80），0.80 时 s = 66（33/40）。
  - A：0.70 时 s = 57（23/32），0.80 时 s = 66（133/160）。
  - L：0.70 时 s = 57（29/40），0.80 时 s = 63（4/5）。
  - 全部 COMPARABLE；TEST 清单 18 个；not_run 为 {}；stop 为 None。
  - 以下各项与 selection_freeze_record.json、l_selection_record.json 按精确分数逐项相同：status、reason、s_t、a_s_t、state_sha256（等于 run 记录在 s_t 的 checkpoint）、acq_full_evaluation、comparable、test_checkpoints（18 项，无重复）、early_stop。
  - wc1_smoke.txt 中的段序列也一致。
- E2，十个场景（我的程序的结果，与 test_scenarios.py 中的断言逐条比对，全部一致）：

| 场景 | 停止码 | TEST 清单 | 段序列 |
|---|---|---|---|
| 1 | 无 | 18 | 1–7 |
| 2 | ST21 | 0 | 1,2,3,4,7 |
| 3 | ST21 | 0 | 1,2,3,4,7 |
| 4 | 无 | 12 | 1–7 |
| 5 | 无 | 12 | 1–5，6 跳过（L EXCLUDED），7 |
| 6 | ST22 | 0 | 1–5，6 跳过，7 |
| 7 | ST21 | 0 | 1,2,3,4,7 |
| 8 | 无 | 15 | 1–7 |
| 9 | 无 | 9 | 1–7 |
| 10 | 无 | 18 | 1–7 |

- 与 Executor 一致。

**F. ST11**（da_impl_wc1_r1_f_compute.py，90 项比较，0 处差异，PASS）
- 我自己解析协议第 12 节公式行，得到的系数为 [1, 31, 4860, 1200, 720, 836, 38, 33, 34, 1197/50 (= 19×1.26), 477/100 (= 9×0.53)]。
  - 与指令列表一致；与 TARGET_SPACE gpu.st11_estimate 一致；与 contract.py 第 766 行的硬编码 want 列表一致。
  - 协议中各条分项的加和逐一成立；76 = 1 + 225/3。
- 界限为 0.875 × 12 = 21/2 = 10.5 h。
- 规划常数取 v1 preflight measured_seconds，G = G_v1 + 3 t_chk，t_chk = 25 s：E = 32767.334922 s = 9.102037 h。与 compute_estimate_v1b.txt 的「32767.3 s = 9.102 h」及其逐项表一致。
- t_chk 在界限处的精确值为 41612264124221673/1342400000000000 s，与记录一致；E(30.99 s) ≤ 10.5 h，E(31.00 s) > 10.5 h。
- 冒烟预检：t_X = mean(per_step_seconds[1:])，t_chk = 三者最大值 0.3923681289998058，t_save = checkpoint 的秒数，G = 0.0（冒烟没有 GPU 时钟），各项乘积按浮点逐项相等。E = 1.8113656638565785 h，界限 10.5，exceeds = False。
- 与 Executor 一致。

**G. GPU 试跑**（da_impl_wc1_r1_g_trial.py，143 项比较，0 处差异，PASS）
- 两份 trial_record.json 都核对了：试跑 bundle 的一份，以及冒烟仓库段 T 的一份。
- seed 909；决定 PASS；没有 problems。
- 臂的顺序按 parts 列表（执行顺序）为 F 3e-5、L 1e-4、L 3e-4、A 1e-4。
- 每臂 12 步，在第 3、6、9、12 步检查。parts 中的先后为：第 6 步检查 → 强制保存 → 完整 DEV 评测 → 第 9 步检查；第 6 步事件的 accounting 与第 6 步检查的相同。
- A 的 λ 由日志反推：最小二乘 λ = 0.9998；max |loss − ce − kl| = 4.5e-7，小于 1 个 float32 ulp（9.5e-7）。λ = 0.5 不成立（残差 8.3e-5）。F 与 L 没有锚文本项。
- 重载的是 F 第 6 步的 checkpoint，state_sha256 相等（fca0f7bf…）。
- TEST 代码路径：files = {qa: dev_qa.jsonl, d1: general_dev.jsonl, d2: d2_dev.jsonl}，parts = [qa, em, cb, d1, d2]，等于 testgate.N_PARTS。
- 记录文本、work 目录和仓库全部提交中都没有 TEST 文件名。
- checkpoint 文件存在且字节数与记录相同；我没有加载这些文件。
- 两次试跑的 loss、a_q、state_sha256 相同（仅供参考）。
- 与 Executor 一致。

**H. v1_equality 与两份实验记录**（da_impl_wc1_r1_h_records.py，89 项比较，0 处差异，PASS）
- v1_equality：
  - 只含 F 与 A 的 6 个主实验 run。
  - 每个 run 只列 {30, 60, 90, 120, 180} 中实际检查过的步，这里是 30 和 60（停止步为 66）。
  - a_q 等于 run 记录的值；v1_acq 等于 v1 dose_points 的值，也等于协议第 V 节的表；equal 计算正确。
  - v1_record_sha256 等于该文件的 sha256。
  - report_only 为 True；静态检查确认不进入任何判定。
- 实验记录：steps1-9 与 steps10-12 两份都存在，字段等于 Pilot 第 10 节的 20 个字段，Status 为 NOT_TESTED，标签为 SMOKE。
- 与 Executor 一致。

## MINOR（登记，不构成 BLOCKER）
1. frozen.py 中的两个冻结提交 hash 不是字面量，而是从 PROTOCOL_FROZEN 读取，再与 TARGET_SPACE、blob 交叉核对。被故意篡改的情形不在 IMPL_C1_RULING 的防范范围内。
2. interpretations.py 中 V1B-I13 的理由写着「fine checks fall on q0 + 3k and may miss these steps」。q0 必定是 15 的倍数，所以 30/60/90/120/180 中不超过停止步的都是检查步，不会被漏掉。这句理由不准确，但不影响输出。
3. TARGET_SPACE gpu.estimate_hours 的键 "t_chk_20.13"，以及 compute_estimate_v1b.txt 中的「20.13 s」一行，实际用的是未舍入的 t_chk = 20.134353 s，E = 7.968 h；若严格取 20.13 s，E = 7.967 h。两者都是冻结文件，只用于规划，不影响 ST11。
4. 冒烟在 CPU 上运行，所以以下部分没有被真实执行，需在 A100 上验证：显存（memory 为 null）、GPU 时钟（G = 0，gpu_seconds = null）、ST20 的显存与时间判定。冒烟中的 t_load、t_ev、t_reload 只能做一致性核对，无法独立复算。

## 我自己脚本的更正
- F 首次运行报了 3 处 DIFFERENT，都是我的脚本错误：20.13 那一行我用了舍入后的标签值，而不是 token-share 的原值；另外把 1.26 写成了 63/50。修正后与记录相符。
- H 首次运行报了 2 处 DIFFERENT，也是我的预期写错：漏了 interpretations.py:492 这一续行；两个文件名的字典序我排反了。
- 这两次首次运行的输出已被修正后的运行覆盖，没有保留。仓库中的 _stdout.txt 都是最终脚本的完整输出。

## 文件（都在 /home/user/OpenMythos/metrix/e1-v1b/audit/）
- 共用：da_impl_wc1_r1_lib.py
- 各部分脚本与输出：
  - da_impl_wc1_r1_a_frozen.py / _stdout.txt
  - da_impl_wc1_r1_b_data.py / _stdout.txt
  - da_impl_wc1_r1_c_leakage.py / _stdout.txt
  - da_impl_wc1_r1_c2_decode.py / _stdout.txt
  - da_impl_wc1_r1_d_acquisition.py / _stdout.txt
  - da_impl_wc1_r1_e_iso.py / _stdout.txt
  - da_impl_wc1_r1_f_compute.py / _stdout.txt
  - da_impl_wc1_r1_g_trial.py / _stdout.txt
  - da_impl_wc1_r1_h_records.py / _stdout.txt
- git status 输出：da_impl_wc1_r1_git_after.txt
- 临时克隆：/tmp/da_impl_wc1_r1/

## `git status --short`（原始输出）
暂存区仍是 4f87f08，`git write-tree` 给出的仍是 4f87f0848f8389511d3826d68aced6ceecde08c7，HEAD 未变。下面有几项 audit/ 以外的未跟踪文件，不是我写的：
- scripts/ 与 reports/impl/{setup_dryrun.*, branch_rules.txt, drills/} 的修改时间为 05:46–05:52，早于本次调用。
- reviews/tree-4f87f0848f83/（07:09，07:20）与 RUNBOOK_A100_V1B.md（07:22）由其他进程在我运行期间写入。
- 我的所有写入都只到 audit/da_impl_wc1_r1_* 和 /tmp/da_impl_wc1_r1。
```
A  metrix/e1-v1b/.gitignore
A  metrix/e1-v1b/SUBMISSION_NOTE.md
A  metrix/e1-v1b/reports/impl/make_submission_note.py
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
?? metrix/e1-v1b/reports/impl/branch_rules.txt
?? metrix/e1-v1b/reports/impl/drills/
?? metrix/e1-v1b/reports/impl/setup_dryrun.sh
?? metrix/e1-v1b/reports/impl/setup_dryrun.txt
?? metrix/e1-v1b/reviews/tree-4f87f0848f83/
?? metrix/e1-v1b/scripts/
```

结论：PASS