code-reviewer 审查报告：E1-V1B 第 1 次工作提交，第 1 轮

**审查对象**
- staged tree 4f87f0848f8389511d3826d68aced6ceecde08c7，HEAD 7f87b2d673a2c963581105fe0e87620b92a73801。
- 审查范围是 /home/user/OpenMythos/metrix/e1-v1b/ 下的 src/metrix_e1v1b/（28 个模块）、src/metrix/e1_v1b/ shim、run_v1b.py、tests/、requirements.lock、.gitignore。
- 主线是 /home/user/OpenMythos/metrix/e1-v1b/reviews/tree-4f87f0848f83/review_input_v1_to_v1b.diff。

**本审查的环境与方法**
- 只用 Read、Grep、Glob 读仓库，没有运行任何代码、测试或 git 命令。
- 只靠读代码得出的判断都标『未验证』。引用已提交原始输出的判断视为已验证。
- Executor 的运行环境以其记录为准：host vm，Claude Code 云容器，只有 CPU。

**已提交原始输出的核对（已验证）**
- /home/user/OpenMythos/metrix/e1-v1b/reports/impl/wc1_pytest.txt：
  - 第 7 行 `06b5f7978cfc53cd9eaefe1d2f8b6ff13cb49669`
  - 第 86 行 `419 passed in 2710.32s (0:45:10)`
  - 第 87 行 `exit=0`
- /home/user/OpenMythos/metrix/e1-v1b/reports/impl/wc1_smoke.txt：
  - 第 118–119 行 `smoke completed: NOT_TESTED` / `RESULT: PASS`
  - 第 223 行 `termination-check result: PASS`
  - 第 127–131 行：在已用过的 --work 里重跑 `gpu-trial --smoke`，程序拒绝，exit=1
- /home/user/OpenMythos/metrix/e1-v1b/reviews/tree-4f87f0848f83/tested_vs_reviewed_tree.txt 第 3–10 行：06b5f797 与 4f87f084 之间只多了 reports/impl/wc1_* 记录文件。所以测试和冒烟跑的就是被审查的代码。

## 问题清单
格式：严重度 | 文件:行号 | 问题 | 证据 | 建议

MAJOR | /home/user/OpenMythos/metrix/e1-v1b/src/metrix_e1v1b/termination.py:402 | 方法内提前结束如果由最后一个种子（303）触发，就没有 NOT_RUN 种子；此时若也没有停止码，终止前核对给出 PASS。协议要求的是 PASS_EARLY_STOP，依据如下：<br>- 第 14 节（协议第 447 行）：「第 1–12 步全部执行、且没有方法内提前结束时结论为 PASS」<br>- 第 10 节 g 款（第 314 行）：「方法内提前结束之后的终止前核对按第 14 节的 PASS_EARLY_STOP 处理」<br>- 第 14 节 (c)（第 448 行）<br>- 代码与登记的 V1B-I16 自相矛盾：V1B-I16 原文为 "A run with a method early end and TEST evaluated is case (c): PASS_EARLY_STOP"。<br>定为 MAJOR 而非 BLOCKER 的理由：只是结论词不符；ST17 对 PASS 和 PASS_EARLY_STOP 都放行，数值本身不受影响。『未验证』 | - termination.py:402 `ok = PASS_EARLY_STOP if (stop is not None or not_run) else "PASS"`<br>- 在 termination.py 中 grep `early_end\|method_early` 无匹配，即从不读取 `early_stop.method_early_end`<br>- pipeline.py:1222 写入 `{"method": method, "seed": s, "reason_at_0.80": reason, "not_run": list(rest)}`，种子 303 触发时 rest 为空<br>- tests/test_scenarios.py:299（场景 9）正是这种状态：`r.early_end == [{"method": "A", "seed": 303, ..., "not_run": []}]`，且 stop 为 None<br>- tests/test_termination.py 没有覆盖这种情形 | - 终止核对从 selection_freeze_record.json 的 `early_stop.method_early_end` 读取方法内提前结束（freeze_core 已写入，pipeline.py:1401），也可从实验记录 Actual 的 `method_early_end` 读取（pipeline.py:1505）。非空时按情形 (c) 给出 PASS_EARLY_STOP。<br>- 补一个测试：最后一个种子触发、没有 NOT_RUN。

MAJOR（不确定是否应为 BLOCKER）| /home/user/OpenMythos/metrix/e1-v1b/src/metrix_e1v1b/pipeline.py:812-813（连带 pipeline.py:1828、termination.py:223-225）| 第 1 步机器不一致时，协议规定的恢复路径（第 10 节第 1 步，协议第 325 行：「不同 → 不执行本步……重做通过之后再执行本步」）会让终止前核对必然 FAIL。<br>过程：<br>1. `r.step_start(1)` 先把 `step1_started` 设为 True（pipeline.py:366），然后 `require_trial_machine` 才抛出不带停止码的 BLOCKED。<br>2. 因此 run_formal 经 final_record 把实验记录提交入库，记录里是 stop `{"code": None, "status": "BLOCKED", "step": 1}`。<br>3. 之后按协议在新机器上重做 T、再完整跑完。termination.experiment_stops 会读取全部入库的实验记录，early_stop 对这条无停止码的旧记录报 "the run ended with a stop without a stop code" → FAIL。<br>4. 同时 `one`（stop step 1 < SECOND_RECORD_STEP）只期望 1 份实验记录。<br>5. 按 ST17，结论不是 PASS 也不是 PASS_EARLY_STOP 时不得终止机器，只能等 Owner 介入。<br>V1B-I18 只登记了「the experiment record of steps 1-9 is committed」，没有登记这个后果。<br>不确定之处：<br>- 这是换机器的偶发路径，运行能完成，但终止核对过不了。按「run cannot finish」可升为 BLOCKER，按偶发路径则为 MAJOR，交 Review Gate 定级。<br>- data-auditor 自写脚本是否同样判 FAIL，未知。<br>『未验证』 | - pipeline.py:812 `r.step_start(1)`，813 `trial = require_trial_machine(r)`<br>- pipeline.py:1828 `if r.mode.formal and part == "steps1-9" and not r.step1_started:`：只有这个分支把记录写到 <work> 而不入库<br>- pipeline.py:1568 `stop = dict(stop_dict(e), step=r.current_step)`<br>- termination.py:223-225 `"%s: the run ended with a stop without a stop code (%s), not one of the cases of v1b 14 ..." ... for x in stops if not x["stop"].get("code")`<br>- termination.py:359 `one = stop is not None and (... stop["step"] < SECOND_RECORD_STEP)` | - 把 `require_trial_machine(r)` 移到 `r.step_start(1)` 之前，至少要在设置 `step1_started` 之前。这样机器不一致按「第 1 步开始前停止」处理，实验记录只写到 <work>；同时修订 V1B-I18 的文字。<br>- 或者由 Review Gate 登记一条规则，规定终止核对如何处理被重做取代的第 1 步 BLOCKED 记录。<br>- 补一个集成测试：机器不一致 → 重做 T → 完整运行 → 终止核对。

MINOR | /home/user/OpenMythos/metrix/e1-v1b/src/metrix_e1v1b/pipeline.py:1524-1534 | ST9 的重启路径不能由代码执行。<br>- 协议第 421 行：同主机从第 2 步重新开始；不同主机先重做 T，再从第 1 步开始。<br>- 但只要 step1_record.json 已入库，start_checks 就拒绝 formal 和 gpu-trial，也没有「从第 2 步开始」的命令。<br>- V1B-I2 只登记了 gpu-trial 的拒绝，没有任何解释登记「ST9 重启不由代码实现、交 Owner 决定」；该行为沿用自 v1。<br>定为 MINOR 的理由：ST9 本身是「整批作废」，重启须 Owner 决定，不在按规则操作的威胁模型之内。『未验证』 | - `if command in ("formal", "gpu-trial") and committed: raise ProtocolStop(None, "BLOCKED", "... a restart is the Owner's decision (RUNBOOK_A100_V1B.md)" ...)`<br>- interpretations.py 中 grep `restart\|重新开始` 无匹配 | 登记为一条 V1B 解释（PENDING），交 Review Gate 裁决；或在 RUNBOOK 中写明，并引用该裁决。

MINOR | /home/user/OpenMythos/metrix/e1-v1b/src/metrix_e1v1b/pipeline.py:1215-1224，331-339 | 方法内提前结束和 NOT_RUN（含原因）只在第 9 步写入选择冻结记录，另有一份在实验记录 Actual 里；第 4/5/6 段结束时都不会入库。<br>- 协议第 10 节 a 款要求「每段结束时把该段的全部记录……提交并推送」。<br>- 第 10 节 b 款：Review Gate 在段间查看已推送记录，是第二道核对。<br>定为 MINOR 的理由：run 记录已含完整 a_q 序列，提前结束可由此推出；凡没有崩溃的路径都会执行第 9 步。『未验证』 | - main_method 只改内存中的 `r.not_run` 和 `r.early_end`<br>- end_segment 只提交 `self.clock_copies() + [x for x in self.uncommitted]` | 在 end_segment 时把该段的 early_end/NOT_RUN 写入一份段记录；或登记解释：NOT_RUN 的记录就是第 9 步的选择冻结记录。

MINOR | /home/user/OpenMythos/metrix/e1-v1b/src/metrix_e1v1b/pipeline.py:1311-1314，1321-1324 | v1_equality 从工作区读 metrix/e1-v1/results/runs/<run>.json，不是按 PROTOCOL_FROZEN 中的 v1 提交经 git 读取。文件缺失时静默给出 `v1_acq` None、`equal` False。<br>只影响报告（V1B-I13，已记录 sha256），所以是 MINOR。『未验证』 | `path = r.root / rel` … `if path.is_file(): v1 = {...}` … `"equal": b is not None and a == b` | 按 v1 提交读取 git blob；文件缺失时显式标注 "v1 record absent"，不要静默给出 False。

MINOR | /home/user/OpenMythos/metrix/e1-v1b/src/metrix_e1v1b/gate.py:366 | 参数从未使用。死代码。 | `def final_status_without_test(stop, comparisons_dev=None):`，函数体不使用 comparisons_dev；唯一调用处 pipeline.py:1403 只传 `stop.stop` | 删除该参数。

MINOR | /home/user/OpenMythos/metrix/e1-v1b/src/metrix_e1v1b/record.py:169 | kind "gpu_trial_clock" 没有任何代码写出。不可达分支。 | `trial = rec.get("kind") in ("gpu_trial", "gpu_trial_clock")`；全仓库 grep `gpu_trial_clock` 只有这一行和 diff 第 5043 行 | 删除，或改为实际使用。

MINOR | /home/user/OpenMythos/metrix/e1-v1b/src/metrix_e1v1b/approvals.py:256-278 | require_count 几乎逐行复制了 require（235-252）：fetch、序号重复检查、按事件过滤、坏文件检查、条件检查。重复逻辑，以后两处容易改得不一致。 | 对比 approvals.py:235-247 与 259-267 | 抽成共用 helper。

MINOR | /home/user/OpenMythos/metrix/e1-v1b/src/metrix_e1v1b/pipeline.py:2046-2049 | 分节注释重复（可读性）。 | 第 2046 和 2049 行都是 `# ---...--- smoke` | 删掉一行。

MINOR | /home/user/OpenMythos/metrix/e1-v1b/tests/test_scenarios.py:307-317 | 场景 10 没有断言进入了哪些段（缺 `segments(r) == [...]`），也没有断言写出的 run 记录。Task Order 要求每个场景都断言「是否进入下一段」。其余 9 个场景都断言了判定、记录（l_selection_record / selection_freeze_record）和段序列。<br>另外，ScenarioRun.train（第 93-119 行）用自己的循环和自己的 stop_reason 重放调度，所以场景测试不经过 train.train_run 的检查循环。该循环由 tests/test_train.py 单独覆盖。 | 场景 10 只有 `assert stop is None`、检查步序列、s_t 和 TEST 清单的断言 | 补上 `assert segments(r) == ["1", "2", "3", "4", "5", "6", "7"]`，以及 `r.run_records` 的断言。

## 各审查项核对过的代码位置与结论

a（frozen.py ST12(2) 与 PROTOCOL_FROZEN 解析）
- 核对位置：frozen.load，以及 pipeline.py:355-371（每一步的 step_start 都调用 FZ.load）。
- 核对内容：5 个文件与 v1 协议的 sha；git cat-file blob 与 sha 比对；复制的 JSON 与 v1 提交逐字节相等；TARGET_SPACE 的 origin.revised_protocol；工作区逐字节比对。
- 结论：未发现问题。『未验证』

b（训练、检查与运行）
- 核对位置：
  - train.py:690-724：要求 `type(a) is Fraction`；sched.record；s_t 事件只在 `full_eval == "s_t"` 时发生；试跑的 forced 事件；stopped 时 break；stop_reason
  - iso.py:52-100：CheckSchedule。粗检 15、首次 ≥0.50 转细检 3、≥0.80 或 q ≥ 240 停；试跑用 fixed，不在 0.80 停
  - iso.py:122：check_steps_upper_bound = 76，场景 10 断言了 76
  - iso.py:129、161、186：seed_status、method_points（NOT_RUN 与 EXCLUDED 算作不是 REACHED）、ends_method
  - contract.py：stop_level = max(targets)
  - F@d0 跑 330 步、没有检查
  - 内存释放与 RNG 守卫
  - tests/test_train.py：test_checks_do_not_change_training
- 结论：未发现问题。『未验证』

c（L 选择）
- 核对位置：iso.py:200 l_selection（R 为 0.80 REACHED 的候选；|R| = 2 取 3e-4；R 为空则 EXCLUDED）、pipeline.py:1181-1205；场景 1 与场景 5 有断言。
- 结论：未发现问题。『未验证』

d（iso.py）
- 核对位置：全文件。
- 结论：未发现问题。『未验证』

e（分段、ST21/ST22、NOT_RUN、第 9 步）
- 核对位置：pipeline.py:1407-1450、1208-1251、1350-1404。
- 结论：
  - ST21 在第 4 段后判定；ST22 在第 5/6 段后判定，L 为 EXCLUDED 时跳过第 6 段。
  - 停止时 TEST 清单为空，并给出 final_status_without_test。
  - 问题见上表第 4 条。『未验证』

f（GPU 试跑）
- 核对位置：
  - pipeline.py:616 trial_target（同一台机器拒绝；第 n 次重做须有 n 份批准）
  - pipeline.py:660-784 run_gpu_trial（异常计入 problems → 记录入库 → STP.st20）
  - compute.py:247-254
  - pipeline.py:787-803
  - evaluate.trial_test_code_path 使用 DEV 文件
- 结论：问题见上表第 2 条。『未验证』

g（gate.py）
- 核对位置：gate.py:230 gate_m（非主比较一律标 SECONDARY）、314 d2c_compare、342 final_status（任一有结论词即 PASS，并逐个列出结论词或状态，符合协议 9.7 第 3 条）、366；stats 中 d2c_acc 与 d2c_damage 的公式；ST3 作用于 F@d0 种子 101（tests/test_run_v1b.py:211-219）。
- 结论：未发现实质问题，只有上表第 6 条。『未验证』

h（预检）
- 核对位置：
  - pipeline.py:881-976：t_chk 取三者最大，见 949 行；内存分三个窗口
  - compute.py:225-244：取最大窗口，并做 4/5 的精确比较
  - contract：ST11 各项从协议原句解析，再与 TARGET_SPACE 比对
  - tests/test_run_v1b.py:123-170：断言 836·t_chk 一项，以及 80/81 的边界
- 结论：未发现问题。『未验证』

i（TEST 路径防线）
- 核对位置：
  - testgate.py:267 authorize：先 pending_problem；245 _records 要求 Gate 0 / Gate D PASS，有停止时拒绝，TEST 清单为空时拒绝；还要求 test_generation 批准
  - testgate.py:484 begin_test_evaluation：refuse_if_marker、test_evaluation 批准、st10_check、test_models 与 run 记录交叉核对 sha、标记单独提交
  - testgate.py:562 finish_test_evaluation
  - pipeline.py:1977 V1-I35 预检；CPU 上在写标记前重算 state_sha256
  - approvals.require 的 at_commit：标记与结果之间不 fetch
  - 冒烟中两个 TEST 命令都只以拒绝出现：test_run_v1b.py:266-270，wc1_smoke 已验证
- 结论：在威胁模型范围内未发现破口。『未验证』（冒烟部分已验证）

j（终止核对）
- 核对位置：termination.py:185-407；Run.clock_copies 在 end_segment（335 行）与 final_record（1835 行）都被调用；reported_values 从 TARGET_SPACE 读取。
- 结论：问题见上表第 1、2 条。『未验证』

k（v1_equality）
- 核对位置：pipeline.py:1302-1326。
- 结论：问题见上表第 5 条。『未验证』

**解释条目 V1-I1..I35 与 V1B-I1..I21**
- 已读到的条目都没有改动任何协议数值或规则。
- 应登记而未登记的决定：
  - 第 1 步机器不一致对终止核对的后果（上表第 2 条）
  - ST9 重启路径不能执行（上表第 3 条）
  - NOT_RUN 在段末不入库（上表第 4 条）
- V1B-I16 的文字与 termination.py:402 的实现不一致（上表第 1 条）。

**是否有 BLOCKER**
- 没有判定为 BLOCKER 的问题。
- 上表第 2 条的严重度交 Review Gate 裁定。

结论：PASS