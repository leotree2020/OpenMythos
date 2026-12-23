code-reviewer 审查报告：E1-V1B 工作提交 1，第 2 轮（最后一轮）

**审查对象**
- 暂存树 2f0803f3c71d0d9f1c0396a0dd755bb70979ab6f，HEAD 7f87b2d673a2c963581105fe0e87620b92a73801。
- 主线是 /home/user/OpenMythos/metrix/e1-v1b/reviews/tree-2f0803f3c71d/review_input_r1_to_r2.diff。我对照了当前工作区中的 pipeline.py、termination.py、interpretations.py、tests/test_gpu_trial.py、tests/test_termination.py，以及协议 /home/user/OpenMythos/metrix/e1-v1b/METRIX_E1V1B_PROTOCOL.md 第 10 节第 1 步（第 325 行）、10 c/g（第 310、314 行）、第 14 节（第 447–448 行）。

**环境与方法**
- 只用了 Read、Grep、Glob，没有运行任何代码、测试或 git 命令。
- 只靠读代码得出的判断都标『未验证』。
- 引用 Executor 原始记录的判断都写明路径和行号。这些记录已在暂存树或 reviews 目录中，但尚未提交。

## 第 1 轮两条 MAJOR 是否已解决

**MAJOR 1（termination.py：由最后一个种子触发的方法内提前结束被判为 PASS）：已解决。**
- 修改内容：
  - termination.py:304-317 新增 `method_early_ends`，从两处读取方法内提前结束：选择冻结记录的 `early_stop.method_early_end`（pipeline.py:1404 写入），以及实验记录 Actual 的 `method_early_end`（pipeline.py:1508 写入）。
  - termination.py:351 与 :421 改为 `(stop is not None or not_run or early_ends)`。因此情形 (c) 即使没有 NOT_RUN，也给出 PASS_EARLY_STOP，并要求 (i)。
- 与协议的对应：第 14 节第 447 行「第 1–12 步全部执行、且没有方法内提前结束时结论为 PASS」；第 448 行情形 (c)；10 g。
- 正常运行（没有提前结束）仍为 PASS，有两处证据：
  - 已验证：/home/user/OpenMythos/metrix/e1-v1b/reports/impl/wc1_smoke.txt:223 `termination-check result: PASS`；/home/user/OpenMythos/metrix/e1-v1b/reports/impl/wc1_smoke/smoke_report.json:1002 `"method_early_end": []`、:1015 `"result": "PASS"`。
  - 新测试 test_termination.py:487-490 中 `other` 一段。

**MAJOR 2（第 1 步机器不一致时，一条不带停止码的停止被提交入库）：已解决。**
- 修改内容：pipeline.py:815-816 先调用 `require_trial_machine(r)`，再调用 `r.step_start(1)`。
- 机器不一致时的后果：
  - `step1_started` 保持 False，因为它只在 step_start:366 置位，且在 precommit:365 之后。
  - final_record:1831-1834 因此把实验记录只写到 `<work>`，不入库。
  - 之后在新机器上重做 T、再完整跑完，仓库里没有这条无停止码的记录，termination.early_stop:223-227 不会因此判 FAIL。
- 与协议的对应：第 10 节第 1 步「不同 → 不执行本步……重做通过之后再执行本步」。
- V1B-I18 的文字（interpretations.py:529-539）与代码一致。『未验证』

## 本轮的具体问题

**(a) 修改有没有引入新问题**

1. require_trial_machine 在 step_start 之前调用时所依赖的状态
   - 它只用到 `r.out_root`、`r.mode`（经 this_machine 调用 CP.device_info）和 out_root 的 git HEAD。这些都在 Run.__init__ 中已经设好（pipeline.py:240-246）。
   - 它不依赖 step_start 设置的任何东西：current_step、steps、current_key、重新加载的 fz 都不用。
   - 顺序改变的唯一影响：HEAD 是否等于远端最新提交（check_checkout）现在在机器核对之后才检查。
     - 如果本地 HEAD 落后，机器核对可能读到旧的试跑记录。
     - 但随后 step_start 中的 precommit（:365）会先抛出 BLOCKED，此时 `step1_started` 仍为 False，结果仍是不入库。
     - 所以不会产生错误的入库记录。『未验证』
2. 停止记录的 step 字段为 None 时的处理
   - 修正后，step 为 None 的停止只来自第 1 步开始之前：start_checks、formal_approvals、device_check、require_trial_machine。它们都走 final_record 的 `<work>` 分支。
   - 入库的停止都带 step：
     - step_start:360 先设 current_step，再置 step1_started；
     - TEST 两步用 TEST_GENERATE_STEP / TEST_EVALUATE_STEP（:1887、:2034）。
   - termination 对入库记录中「没有 step」的停止仍判 FAIL（:223-224），与第 14 节「不带停止码的结束 → FAIL」一致。『未验证』
3. method_early_ends 对缺字段或格式不对的记录
   - 选择冻结记录缺失或不能解析 → None；`early_stop` 不是 dict → None；`method_early_end` 不是 list → 跳过；条目不是 dict → 跳过；Actual 恒为 dict（experiment_stops:200-201）。
   - 没有会抛异常的路径。
   - 格式不对时偏保守：任何 dict 条目都触发 PASS_EARLY_STOP，并要求 (i)。见下表第 2 条。『未验证』
4. 正常运行的结论仍为 PASS：已验证，证据同上。

**(b) 新测试是否真正覆盖了这两个问题**
- 两条新测试在第 1 轮代码上失败，在修正后的代码上通过。已验证，依据 /home/user/OpenMythos/metrix/e1-v1b/reports/impl/wc1_fix_r1_tests_on_old_code.txt：
  - :14-15：旧代码的 sha256，与第 1 轮 SUBMISSION_NOTE 中 pipeline.py（03174af6…）、termination.py（0ca0e892…）一致；
  - :40 `assert 'PASS' == 'PASS_EARLY_STOP'`：正是 MAJOR 1 的症状；
  - :67 `BLOCKED and [1] == []`：step_start 被先调用，正是 MAJOR 2 的根因；
  - :76-77：`2 failed`，exit=1；
  - :79-82：新代码的 sha256，与本轮 SUBMISSION_NOTE 一致；
  - :86-87：`2 passed`，exit=0。
- 覆盖的不足见下表第 1、3 条（MINOR）。

**(c) 重跑的测试与冒烟是否全部通过、是否就是本轮暂存树的代码**
- 都通过，且运行的就是本轮暂存树的代码。已验证，依据：
  - /home/user/OpenMythos/metrix/e1-v1b/reports/impl/wc1_pytest.txt：
    - :7 write-tree 83e4e92f…；
    - :99-100 代码路径的 `git diff --stat` 为空；
    - :111 `421 passed`（第 1 轮 419 条，加 2 条新测试）；
    - :112 exit=0。
  - /home/user/OpenMythos/metrix/e1-v1b/reports/impl/wc1_smoke.txt：
    - :7 write-tree 83e4e92f；
    - :119 smoke `RESULT: PASS`；
    - :125 gpu-trial --smoke `RESULT: PASS`；
    - :130-131 在同一 --work 重跑被拒绝，这是预期的；
    - :223 termination-check PASS；
    - :245-296 结束时代码文件都是 `A `（工作区等于索引）。
  - /home/user/OpenMythos/metrix/e1-v1b/reviews/tree-2f0803f3c71d/tested_vs_reviewed_tree.txt:3-10：83e4e92f 与 2f0803f3 之间只差 6 个 reports 记录文件。

**(d) diff 中有没有超出所述改动的内容**
- 没有。
- 共 13 个路径（tested_vs_reviewed_tree.txt:11-24），全部属于调用说明列出的 5 项改动。
- SUBMISSION_NOTE 只改了 5 个被修改的代码和测试文件对应的行。行数变化与 diff 的 hunk 一致：interpretations +6、pipeline +3、termination +21、test_termination +23。

## 问题清单
格式：严重度 | 文件:行号 | 问题 | 证据 | 建议

MINOR | /home/user/OpenMythos/metrix/e1-v1b/tests/test_gpu_trial.py:94-105 | 新测试用一个替身 `step_start` 只钉住了调用顺序，没有断言 docstring 所说的后果：「step1_started stays False and final_record keeps the experiment record in <work>」。tests/ 中也没有任何测试覆盖 final_record 的 `<work>` 分支。<br>定为 MINOR 的理由：链条中另外两环（step_start 在 precommit 之后才置位；final_record 按 step1_started 分流）是沿用 v1 的代码，本轮没有改动；本轮改动的顺序本身已被测试钉住。『未验证』 | 在 tests/ 中 grep `step1_started\|outside_repo`，只命中这条 docstring | 补一个 formal 模式的 run_formal 测试：monkeypatch device_check、start_checks、formal_approvals、this_machine，断言 BLOCKED 之后 HEAD 不变、`<work>` 下有 experiment_record_steps1-9_*.json；或登记。

MINOR | /home/user/OpenMythos/metrix/e1-v1b/src/metrix_e1v1b/termination.py:304-317 | method_early_ends 只要求条目是 dict，不核对字段（method ∈ F/A/L，seed ∈ 训练种子），也不与 NOT_RUN 列表或 run 记录交叉核对；`method_early_end` 不是 list 时静默忽略。<br>定为 MINOR 的理由：这些记录只由程序写出（main_method → freeze_core / actual_of），格式错误只可能来自篡改，在防范范围之外；出错方向偏保守；数值重算归 data-auditor。『未验证』 | `for e in lst if isinstance(lst, list) else ():` / `if isinstance(e, dict) and e not in out:` | 非 list 或缺 method/seed 的条目记一条 problem；或登记。

MINOR | /home/user/OpenMythos/metrix/e1-v1b/tests/test_termination.py:470-490 | MAJOR 1 修正的第二个来源（实验记录 Actual 的 `method_early_end`）没有测试覆盖：_tree 写的实验记录 Actual 是字符串 "x"。test_scenarios.py:299（场景 9）构造了同一状态，但不调用 termination.check。<br>定为 MINOR 的理由：第一个来源已覆盖，第二个来源的代码只有一行。『未验证』 | termination.py:311 `lists += [x["actual"].get("method_early_end") for x in records]` | 增加一个只在 Actual 中有提前结束的用例；或在场景 9 后调用 TM.check。

MINOR | /home/user/OpenMythos/metrix/e1-v1b/src/metrix_e1v1b/termination.py:21,28 | 改写后的 docstring 有两行超过本模块其余行的约 120 列宽（约 124 列和 145 列）。可读性问题。 | 第 28 行 `method ended early and no seed is NOT_RUN (L EXCLUDED is not an early end). A recorded stop without a stop code (a crash, or a refusal without` | 重新折行。

MINOR | /home/user/OpenMythos/metrix/e1-v1b/src/metrix_e1v1b/pipeline.py:792 | require_trial_machine 的 docstring 本轮改写过，但 Returns 仍漏列 `"this_machine"` 键，而 step1:819-820 正依赖这个键。 | `Returns {"record": rel, "sha256", "device", "same_machine": True}`；:805 实际返回 `"this_machine": here` | 补上该键。

MINOR | /home/user/OpenMythos/metrix/e1-v1b/src/metrix_e1v1b/pipeline.py:269 | 死代码：`Run.trial_record` 只被赋值为 None，从不写入或读取。本轮 diff 未触及，是第 1 轮的漏报。 | 在 e1-v1b 的 *.py 中 grep `\.trial_record\b`，只命中这一行 | 删除；或在 step1 中赋值。

MINOR | /home/user/OpenMythos/metrix/e1-v1b/reports/impl/wc1_fix_r1_tests_on_old_code.txt:11-13,77-78 | 把克隆中的 metrix/e1-v1b/ 换成第 1 轮树、再换成本轮暂存树的命令没有记入日志，只在第 2 行注释中描述。<br>定为 MINOR 的理由：4 个 sha256（:14-17、:79-82）与两轮的 SUBMISSION_NOTE 一致，失败信息本身就是两条 MAJOR 的症状，证明力足够。 | :11 `checkout -q 7f87b2d6…` 之后直接是 :13 `sha256sum` | 以后把替换命令也经 logrun.sh 记录。

**是否有 BLOCKER**
- 没有。
- 第 1 轮的 MAJOR 1、MAJOR 2 都已按协议修正，本轮没有新的 MAJOR。
- 以上 MINOR 按 Task Order 第四部分第 2 项登记即可。

结论：PASS