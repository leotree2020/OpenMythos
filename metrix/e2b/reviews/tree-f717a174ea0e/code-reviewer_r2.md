code-reviewer 审查报告：METRIX-E2B 工作提交 1，第 2 轮（最后一轮）

审查对象：暂存树 f717a174ea0e497db42c1cc14c47c06cbf73c7cf，HEAD 8537c59df6a79dcbc889a03f4b74dfb32c43d9ba。
协议：/home/user/OpenMythos/metrix/e2b/METRIX_E2B_PROTOCOL.md（冻结于 89c64b0）。授权范围：/home/user/OpenMythos/metrix/e2b/approvals/01_implementation_task_order.md。

**运行环境与限制**
- 主机：Claude Code 云容器（CPU）。只用了 Read、Grep、Glob，没有运行任何命令。
- 我没有 git，所以无法自己确认磁盘内容就是树 f717a174。这一点依据 /home/user/OpenMythos/metrix/e2b/reviews/tree-f717a174ea0e/step0_tools.txt 第 6–13 行：write-tree 的输出，以及 `git diff --quiet` 退出码 0。
- step0_tools.txt 未跟踪，reports/impl/ 下的证据在暂存区，两者都还没有提交。下面引用的行号都按本轮的树。
- 没有修改任何文件。没有读 TEST 数据（test_details、st10_record.json、test_evaluation_result.json、MMLU test parquet）。
- 冒烟与演练的 .bundle 是二进制文件，我读不出，所以 bundle 里记录的具体内容我没有直接核对（『未验证』）。

================================================================
(A) 第 1 轮「已修」与「登记不修」的核对
================================================================

**A1. data-auditor 的 BLOCK（预检 4 次检查没有逐 fact Score）：已修好，没有引入新问题。**
- 预检本身：pipeline.py:1393-1397 的 `preflight_probe.probe` 现在返回检查种类、所打的批、所打各批的值 acq1/acq2 和 `scores`。`scores` 是每个被打分 fact 的 Score，来自 evaluate.acquisition_check 的 `fact_scores`。
- 和运行记录比，写法相同：
  - Run.acquisition_check（pipeline.py:678-681）用同一种拼装：`rec[BATCH_KEY[b]] = g["a"]; rec["scores"].update(g["fact_scores"])`；
  - 两者都经 plain() 写成 Fraction 字符串；
  - 两者都只写被打分的批，逐步检查不写 acq2。
- 写入记录：step2（pipeline.py:1454-1455）写入 `preflight.runs.<F/A>.checks`，保留 `scores`，并用 `if k in x` 只写存在的键。逐步检查不再写 `"acq2": None`，data-auditor 第 1 轮的这条观察也一并消除。
- 字段对照：预检的检查记录有 check_kind、step、event_seconds、batches、acq*、scores；运行记录（pipeline.py:869-870）多出 switch_step_after 和冒烟的 measured/designed 字段。预检既没有调度也不使用设计值，所以这个差别合理。阶段名在 runs.<F/A>.stage（pipeline.py:1451）。
- 条数：粗检两组，正式 240 条 fact；逐步检查只打批 1，120 条。与协议第 12、14 节相符。
- 下游读者：预检记录只被 test_evaluate 读，而且只读 `measured_seconds`（pipeline.py:2215），去掉 None 键不影响它。
- 证据：冒烟与两次演练都在修复后重跑过，记录在 wc1_smoke.txt:6-12 和 make_drill_inputs.txt:6-12（树 01b0853c）。这棵树与 f717a174 在代码上没有差异，见 step0_tools.txt:107-108（空 diff，exit 0）。bundle 里的记录确实含 Score 这一点我无法读取（『未验证』），需由 data-auditor 第 2 轮核对。另外没有单元测试覆盖这一点，见下面 MINOR 第 2 条。

**A2. CR-1（证据树与审查对象不同）：已处理。**
- step0_tools.txt:86-117 记下了每份证据所在的树：pytest 与 func_identity 在 49680a37，冒烟、试跑冒烟、演练在 01b0853c。
- 这两棵树与 f717a174 在代码路径上的 `git diff --stat` 都为空、exit 0；`--name-status` 只列出证据文件。
- 我接受这个处理。

**A3. CR-6（死字段）：已修。**
- train.py 删除了 `self.a0`。Grep `\.a0\b` 在 metrix/e2b 的 *.py 中没有匹配，没有残留读者。

**A4. CR-11（窗口名硬编码）：部分修复，我接受。**
- pipeline.py:1391 已改用 `PREFLIGHT_WINDOW[T.FINE]`。
- 保留 "per-step check" / "fine check" 两个名字的理由我接受：它们是记录中的字段名。
- 剩余的硬编码见下面 MINOR 第 3 条。

**A5. CR-13（改名后的旧文字）：已修，改动位置都已核对。**
- pipeline.py:1041、1306、1839-1840、1867、1876、1892、1962、2410；stops.py:57；synthetic.py:60、62；__init__.py；conftest.py:1；test_testgate.py:5-6。
- 冒烟输出可见 "metrix: E2B SMOKE"（wc1_smoke.txt:126）。
- 剩余旧文字：synthetic.py:250（Executor 已登记）、stops.py:58、synthetic.py:1、record.py:1、termination.py:1。都只是说明文字或报错信息，见 MINOR 第 5 条。

**A6. test_6 的措辞：已修。**
- test_e2b_rules.py:278-279；输出见 wc1_pytest.txt:115。

**「登记不修」各条：理由全部接受，都仍为 MINOR。**
- CR-2：按构造，组里的 fact 都是 learned。data.split_batches（data.py:295-305）只取 learned fact；data.batches（data.py:308-319）对照 SPLIT_MANIFEST 核对清单、哈希和每批条数。过滤只在冒烟子集时起作用。
- CR-3：Grep 确认 src 中没有代码按键读取运行记录 stop 中的 a_stop、target_batch、threshold、end_check。termination 读的 "stop" 是实验记录的 stop，不是这个。
- CR-4：协议第 12 节第 2 步只要求第 20 步之后各做一次粗检和一次逐步检查。段 T 的 35 次逐步检查（每次紧跟一个训练步）可以作为交叉核对。
- CR-5：
  - 按协议第 13 节的常数，16.43 ≤ 6 × 8.08，(S_max+1)·t_fine 是上界；
  - 正式值由预检实测；
  - E2B-I2 仍为 PENDING。
  - 注意：PENDING 只阻止 TEST，不阻止正式训练。这一点建议在 E2B-I2 裁决时一并确认，是否需要加 t_coarse ≤ 6·t_fine 的断言。
- CR-7：applies() 在 E2 中同样没有调用者。
- CR-8：与协议第 11.4 节「另一批的打分在试跑与预检中都不执行」一致。
- CR-9：Compute.constants 由 contract_e2 从冻结文件读出并核对。
- CR-10、CR-12：只涉及可读性，行为相同。
- data-auditor 的三条观察：处理理由成立。
- Executor 自报的 synthetic.py:250：只出现在冒烟仓库的提交说明里，正式运行不走这条路径；修了就要重跑全部证据。接受登记。

================================================================
(B) 原消息 C 部分第 7 项的五个问题（行号按本轮的树）
================================================================

**问 1：改动是否都在范围 A（经裁决修改）与改名之内？**
结论：是。本轮相对第 1 轮只改了两类内容，都在范围内：
- 预检检查的记录字段（pipeline.py:1393-1397、1454-1455）；
- 改名与说明文字（review_input_r1_to_r2.diff 全文）。

其余与第 1 轮相同。函数级比对见 func_identity_stdout.txt（树 49680a37，与 f717a174 代码相同），列为 CHANGED 或 NEW 的单元都属于以下范围：
- 检查调度与停止：train.py:254-340；
- 只对目标批打分：evaluate.py:476-502；pipeline.py:284-325、667-692；
- 状态与停止码：pipeline.py:853-861；stops.py:190-228（只改文字）；
- 估算与预检：compute.py:37-44、178-199、241-258；pipeline.py:569-587、1363-1508；
- Z 的检查步：contract_e2.py:216-245 附近；train.py:246-251；
- 段 T：pipeline.py:1081-1111；contract_e2.py:328-338；
- 冻结文件路径：frozen_e2.py:28-29；
- 改名：run_e2b.py、metrix_e2b、"metrix: E2B"（pipeline.py:434；testgate.py:744、817；test_data.py:112、198）、实验名 METRIX-E2B（pipeline.py:1839）。

**问 2：逐步检查前后，参数、优化器状态与随机流是否逐位不变？**
结论：是，同第 1 轮。
- 代码：train.py:415-438 的 event() 包住每一次检查，包括 FINE 和 OTHER：
  - 417 记录随机状态，426-428 比对；
  - 418 release_gradients；
  - 419 记录参数与优化器状态的版本号，429-431 比对；
  - 420-423 在 eval 模式和 no_grad 下运行。
- 臂 A 的冻结副本：train.py:404-405、509-512。
- 测试：
  - test_equality.py:72-83（E1）；
  - test_equality.py:131-147（转逐步后逐步检查，含另一批打分）；
  - test_equality.py:150-159（从第 1 步起逐步检查到 S_max）；
  - test_equality.py:162-171（试跑调度对照 E1 重跑）；
  - 全部通过（已验证：wc1_pytest.txt:32-39、152）。
- CPU 上的试跑冒烟 PASS，其中包含 E1（已验证：wc1_gpu_trial_smoke.txt:14-17）。
- 局限同第 1 轮：
  - `_versions` 看不到经 `.data` 的写入；
  - c4_4a/b/c 用的是探针处理器，不是真实打分路径；
  - GPU 上的逐位相等要等段 T 实跑（『未验证』）。

**问 3：停止条件是否只读 DEV 的学习量 a（精确有理数）？**
结论：是，同第 1 轮。
- s*、REACHED、NEVER、COARSE_JUMP：只在 train.py:286-309 判定（CheckSchedule.record / after_step）。读入的 a 来自 target_value（train.py:333-340），非 Fraction 即报错；record 内另有一道检查（train.py:295-296）。检查和停止事件由 checks_after_step（train.py:312-330）发出。
- a 的来源：Run.acquisition_check（pipeline.py:667-692）→ evaluate.acquisition_check（evaluate.py:476-502），只给 learned fact 的 dev_qa.jsonl 行打分。设计值只在冒烟中使用，冒烟以外拒绝（pipeline.py:683-685）。
- a_0：
  - 阶段 1 取 N 的 DEV-QA Acq1（pipeline.py:695-703）；
  - 阶段 2、3 取前一阶段的终点检查（pipeline.py:807；end_check_of 在 pipeline.py:299-325）。
- 停止码与做法内提前结束：
  - ST23、ST26 读 outcome（pipeline.py:1553-1554、1567、1581；stops.py:190-195、223-228）；
  - ST25 读两次终点检查的 acq1（pipeline.py:1584-1592；stops.py:204-220）；
  - 做法内提前结束读 outcome（pipeline.py:1602-1603、1618-1623）。
- 损伤数值只写进报告字段 full_minus_check_report_only（pipeline.py:849-850）。停止路径上没有任何 TEST 读取。

**问 4：与 METRIX-E2 相比，TEST 路径有没有放松？**
结论：没有。本轮这些文件只改了说明文字。
- 各文件的改动：
  - testgate.py：只改 CODE_PATHS（70）和两处提交前缀（744、817）；
  - test_data.py：只改 prog 和提交前缀（112、198）；
  - leakage.py：只改 prog 和用法说明；
  - termination.py：只改 main 的 prog（func_identity_stdout.txt:694-696）；
  - pipeline 的 test_evaluate 为 SAME（func_identity_stdout.txt:506）；test_generate_command 只改模块名（pipeline.py:2279-2281）。
- PENDING 的拒绝：E2B-I1 至 I6 为 PENDING，所以 pending_problem()（interpretations.py:402-411）非空。下面三处因此先拒绝：
  - testgate.authorize（testgate.py:259-261）；
  - testgate.verify（testgate.py:276-278）；
  - leakage.verify_authorization（leakage.py:350）。
- 测试：断言 pending() 等于 E2B-I1..I6（test_testgate.py:73-82），全部通过（已验证：wc1_pytest.txt:60-87）。

**问 5：GPU 试跑（段 T）与预检（第 2 步）是否覆盖逐步检查的显存与时间？**
结论：覆盖，同第 1 轮。
- 试跑：
  - 检查日程从冻结文件读出：第 6、12 步粗检，第 7–11 步强制逐步检查（contract_e2.py:328-338）；trial_spec 在 pipeline.py:1081-1088。
  - 每次检查是一个独立的计时与显存部分，按种类命名（pipeline.py:1091、1104-1111；TrialParts.run 在 pipeline.py:1060-1069）。
  - ST20 的显存判定读全部部分（pipeline.py:1262-1265；compute.py:261-266）。
- 预检：
  - 第 20 步后各一次 COARSE 和 FINE（train.py:483-487）；
  - 分开的显存窗口 "coarse check" 和 "fine check"（pipeline.py:1363、1382-1392）；
  - 检查顺序断言（pipeline.py:1446-1448）；
  - t_coarse、t_fine 各取 F 与 A 的较大值（pipeline.py:1449-1450、1477-1479），代入 st11_estimate（compute.py:178-199，两项公式见 compute.py:37-44）；
  - 显存判定 preflight_memory_check（pipeline.py:1482；compute.py:241-258）；
  - ST7 的前瞻用 t_coarse 和 t_fine（pipeline.py:569-587）。
- 另一批的打分在试跑和预检中都不执行，按 t_fine 计入。这与协议第 11.4、13 节一致。
- CPU 上的冒烟可见两种检查都被分别计时（已验证：wc1_smoke.txt:21；make_drill_inputs.txt:22）。GPU 上的实测要等段 T（『未验证』）。

================================================================
(C) 问题清单
================================================================

本轮新发现或剩余的问题：

MINOR | metrix/e2b/src/metrix_e2b/pipeline.py:1393-1397 与 678-681 | 预检的检查记录和 Run.acquisition_check 各自拼装同一结构（check_kind、batches、scores、acq*），逻辑重复；以后改了一处，另一处可能不同步，第 1 轮 BLOCK 正是这类分叉造成的 | `rec = {"check_kind": kind, "batches": list(groups), "scores": {}}` / `for b, g in out.items(): rec[BATCH_KEY[b]] = g["a"]; rec["scores"].update(g["fact_scores"])`（两处相同） | 抽出一个共用函数，不含 designed 和 _qa 部分，两处都调用它。

MINOR | metrix/e2b/tests/（没有对应测试） | 没有测试断言 preflight_record.json 的 preflight.runs.<F/A>.checks 含 scores，且条数等于所打各批的 fact 数。本轮的修复只靠冒烟和演练的 bundle 证明，而 bundle 我读不出，记录内容『未验证』 | step2 的写法 `{k: x[k] for k in (..., "scores") if k in x}`（pipeline.py:1454-1455）；Grep tests 中 "preflight" 只出现在 test_trial_memory.py 的显存窗口测试里 | 由 data-auditor 第 2 轮在 bundle 上核对；以后改动时补一个用 smoke 模式跑 step2 或 preflight_probe 的单元测试。

MINOR | metrix/e2b/src/metrix_e2b/pipeline.py:1445、1391、1401 | 第 1 轮 CR-11 的剩余部分：窗口名在 step2 中仍硬编码，与 PREFLIGHT_WINDOW 重复 | `windows[method] = {k: probe.result.get(k) for k in ("steps", "coarse check", "fine check", "evaluation")}` | 改成 `("steps",) + tuple(PREFLIGHT_WINDOW.values()) + ("evaluation",)`，或为 "evaluation" 和 "steps" 定义常量。

MINOR | metrix/e2b/src/metrix_e2b/pipeline.py:1372；synthetic.py:62；tests/test_testgate.py:6；compute.py:182、244 | 改名和补文字时没有重新折行，这几行明显超过模块其余部分约 120 列的行宽 | `(protocol 12 and 14: every check's per-fact Score is recorded). It reads the CUDA peaks of the model load and the steps, of each check and of the evaluation`（pipeline.py:1372） | 重新折行；不影响行为。

MINOR | metrix/e2b/src/metrix_e2b/synthetic.py:250；stops.py:58；synthetic.py:1；record.py:1；termination.py:1 | 改名后残留的 E2 文字。synthetic.py:250 是 Executor 已登记的那一处；其余是说明文字或报错信息 | `run.commit(paths, "synthetic TEST-stage records (no TEST data; the E2 message part C5)", ...)`；`raise ValueError("no E2 action for %s" % code)` | 下次改动这些文件时一并改为 E2B。正式运行不受影响。

MINOR | metrix/e2b/reviews/tree-f717a174ea0e/step0_tools.txt:8-11 | `git diff --cached --stat HEAD` 的输出只有 2 个文件行和汇总行（"56 files changed"），但命令行上没写出截断（例如 `| tail -3`）。同一文件第 16 行的 grep 管道是写出来的。这和「原始输出不编辑」的要求不一致；结论本身不受影响，所以我不确定是否算问题 | `$ git diff --cached --stat HEAD (...)` 之后直接是 `metrix/e2b/tests/test_testgate.py | 612 ++++` 和 `56 files changed, 21536 insertions(+)` | 以后在命令行写出截断方式，或附完整输出。

沿用第 1 轮、已登记不修、理由已接受的 MINOR（逐条见 (A)）：
- CR-2：evaluate.py:493-495
- CR-3：pipeline.py:897-899
- CR-4：train.py:484-486；pipeline.py:1383-1392
- CR-5：pipeline.py:579-582
- CR-7：interpretations.py:397-399
- CR-8：pipeline.py:1091
- CR-9：contract_e2.py:111
- CR-10：pipeline.py:144；train.py:336
- CR-12：train.py:265-267、386-387

没有 BLOCKER，也没有 MAJOR。

**协议一致性复核**（读代码得出，未运行）：
- T 为阶段 1 的 2/5、阶段 2 和 3 的 1/5；停止水平 4/5；粗检每 6 步；逐步检查每 1 步。这些数从冻结文件读入，并与协议原文比对（contract_e2.py:216-245）。
- S_max 160/120/200/150/60/160/120 都等于冻结值（已验证：wc1_pytest.txt:100）。
- Z 为 30 步，在第 6、12、18 步粗检；段 T 在第 6、12 步粗检、第 7–11 步逐步检查。
- COARSE_JUMP 照常保存 checkpoint 并做完整评测；NEVER 时不在 S_max 处另加检查。
- 打分输入、chat template 和 TEST 隔离的代码都未改动（func_identity_stdout.txt 中 evaluate 的相关函数都为 SAME）。

结论：PASS