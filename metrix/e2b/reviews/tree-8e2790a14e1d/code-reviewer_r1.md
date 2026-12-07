code-reviewer 审查报告：METRIX-E2B 工作提交 1，第 1 轮（共 2 轮）

审查对象：staged tree 8e2790a14e1d0731113012a8697418c4ab0f2334，HEAD 8537c59df6a79dcbc889a03f4b74dfb32c43d9ba。
协议依据：/home/user/OpenMythos/metrix/e2b/METRIX_E2B_PROTOCOL.md（冻结于 89c64b0）。
授权范围：/home/user/OpenMythos/metrix/e2b/approvals/01_implementation_task_order.md。

运行环境与限制：
- 主机为 Claude Code 云容器，只用了 Read、Grep、Glob 三个只读工具。
- 我自己一条命令也没有运行。没有 git，所以无法核对 tree hash 8e2790a1 是否就是我读到的磁盘内容。
- 没有修改任何文件，也没有读取任何 TEST 数据：没读 e1-v1b/results/test_details/、st10_record.json、test_evaluation_result.json，也没读 MMLU 的 test parquet。
- 本次审查的输入：
  - 差异文件 /home/user/OpenMythos/metrix/e2b/reviews/tree-8e2790a14e1d/review_input_e2_to_e2b_code.diff（已通读）；
  - 磁盘上的源码与测试；
  - 已提交的原始输出：/home/user/OpenMythos/metrix/e2b/reports/impl/ 下的 wc1_pytest.txt、wc1_smoke.txt、wc1_gpu_trial_smoke.txt、drills/make_drill_inputs.txt、func_identity_stdout.txt。
- 未审：未跟踪的 RUNBOOK_A100_E2B.md 和 reports/impl/runbook_checks.py，它们不在本次范围内。

================================================================
原消息 C 部分第 7 项的五个问题
================================================================

问 1：改动是否都在授权范围 A（按裁决修改后的版本）加上更名之内？
结论：都在范围内，没有发现越界的行为改动。
- 改动分布：
  - 检查的调度与停止：metrix/e2b/src/metrix_e2b/train.py:254-341（CheckSchedule、checks_after_step、target_value）。
  - 逐步检查只给目标批打分：evaluate.py:476-502；pipeline.py:144-148、284-325、667-692。
  - 状态与停止码，以及 Z 的检查步：pipeline.py:789-977、1548-1621；contract_e2.py:160-355。
  - 估算与预检，含两种检查各自的实测：compute.py:37-44、178-199、241-266；pipeline.py:569-587、1366-1503。
  - 记录字段：pipeline.py:853-861。
  - 冻结文件核对的路径与哈希：frozen_e2.py:28 E2_REL = "metrix/e2b"。
  - 演练输入缩减为 normal 与 st23_coarse_jump 两项：reports/impl/drills/make_drill_inputs.py，与 C5 一致。
- 更名：metrix/e2b、metrix_e2b、run_e2b.py、提交前缀 "metrix: E2B"（testgate.py:20），在差异文件中逐处可见。
- contract_e2 新增的协议原文比对、train.py:291-292 的检查步单调性校验、train.py:389-390 的 forced_end 防护，都是随范围 A 的改动加上的防御性检查，不改变正式运行的行为。
- 残留的旧名文字见下方 MINOR 第 8 条，只是文字，不是越界改动。

问 2：每步检查前后，参数、优化器状态和随机流是否逐位不变？
结论：是。检查的代码位置和证明它的测试如下。
- 代码位置：train.py:416-439 的 event() 包住所有事件，包括 COARSE、FINE、OTHER、stop（保存加完整 DEV 评测）、forced 和 preflight。它做的事依次是：
  - 先记下随机状态 `before = _rng_state(device)`，事件结束后用 `_same_rng` 比对，不一致就抛出 ImplementationFail（train.py:427-429）；
  - 调用 `release_gradients`；
  - 记下 `versions = _versions(params, opt)`，事件后比对，不一致也抛出（train.py:430-432）；
  - 事件本身在 `model.eval()` 与 `torch.no_grad()` 下运行（train.py:421-423）。
- 测试与证据：
  - tests/test_equality.py:72-83 与 131-171；
  - GPU 试跑段 T 的 E1：同一阶段先带检查训练一次，再不带检查训练一次，比对两者的 state_sha256（pipeline.py:1191-1205）；
  - 冒烟试跑在 CPU 上 PASS（已验证：wc1_gpu_trial_smoke.txt:14-17，tree 740a11c3）；
  - 全部 70 个测试通过（已验证：wc1_pytest.txt:150，tree 6041a9ed）。
- 局限：
  - `_versions` 发现不了通过 `.data` 的写入。这是 E2 就有的写法，本次没有改动。
  - test_equality.py:131-171 的 c4_4a/b/c 用的是一个探针前向处理器，不是真实的 acquisition_check。真实打分路径的逐位不变只由冒烟试跑的 E1 证明。
  - GPU 上的逐位不变只能等段 T 实跑，目前『未验证』。
- 臂 A 的冻结副本 N 用前后两次 state_sha256 校验（train.py:405-406、510-513）。

问 3：停止条件是否只读 DEV 检查值 a（精确有理数），不读损伤值或 TEST 值？
结论：是。
- s*、REACHED、COARSE_JUMP、NEVER 的判定只在 CheckSchedule.record/after_step（train.py:287-310）中进行，读的 a 来自 target_value（train.py:334-341）。target_value 要求 a 是 Fraction，否则抛出。
- a 的来源链是 Run.acquisition_check（pipeline.py:667-692）调用 evaluate.acquisition_check（evaluate.py:476-502），后者只给 learned fact 的 DEV-QA 行打分（dev_qa.jsonl），按批分组。
- 阶段 2、3 的 a_0 取上一阶段的 end_check（pipeline.py:807）。
- ST23–ST26、臂内提前结束、Z 的条件 (ii) 读的都是 end_check 与检查记录中的 acq1/acq2 及 _qa。位置：pipeline.py:269-281、912-977、1548-1587、1590-1601、1604-1621。
- 损伤值只进报告字段 full_minus_check_report_only（pipeline.py:849-850），不参与任何判定。
- 停止路径上没有任何 TEST 读取。

问 4：与 E2 相比，TEST 路径有没有放松？
结论：没有放松。
- testgate.py 只改了 CODE_PATHS 的路径和提交前缀，改为 metrix/e2b 与 "metrix: E2B"（testgate.py:20）。
- test_data.py、leakage.py、termination.py 和 pipeline 的 test-generate/test-evaluate 只有更名。
- interpretations.py 把 E2B-I1 到 I6 设为 PENDING。因此 pending_problem()（interpretations.py:406-411）在 testgate.py:259、276 和 leakage.py:350 会先拒绝所有 TEST 路径。
- tests/test_testgate.py 断言 pending 等于 E2B-I1..I6，已通过（wc1_pytest.txt:150）。
- 以上结论来自读代码与差异文件，我没有运行。

问 5：GPU 试跑段 T 和预检（第 2 步）是否覆盖了每步检查的显存与时间？
结论：覆盖。只有两处小的测量差异，见下方 MINOR 第 4、5 条。
- 试跑：
  - trial_spec（pipeline.py:1086-1088）设在第 6、12 步做粗检查，在第 7–11 步强制逐步检查。
  - 每次检查都是一个独立的试跑部分，名字取自 CHECK_PART（pipeline.py:1091、1107）。
  - trial_memory_check 读取所有部分（compute.py:261-266）。
  - Z 在第 6、12 步做粗检查。
  - 冒烟演示见 wc1_smoke.txt:36-104。
- 预检：
  - preflight_probe（pipeline.py:1366-1401）在第 20 步后各做一次粗检查和一次逐步检查，分别计时，显存分到 "coarse check" 和 "fine check" 两个窗口。
  - step2 断言检查顺序恰好是 [COARSE, FINE]（pipeline.py:1441-1443）。
  - t_coarse、t_fine 各取 F 与 A 中的较大值（pipeline.py:1472-1474），代入 st11_estimate（compute.py:178-199）。公式中有 n_coarse*t_coarse + n_fine*t_fine 两项（compute.py:37-44），与协议 13 一致：n_coarse 为 9，n_fine 为 2931。
  - 显存窗口由 preflight_memory_check 读取（pipeline.py:1440、1477；compute.py:241-258）。
- 另一批的打分（OTHER）在试跑和预检中都不执行，这一点协议 11.4 ST24 的备注已写明。它的时间按 t_fine 计入 n_fine（compute.py:39）；它只给一个批打分，和逐步检查的批大小相同，这样计入是合理的。

================================================================
问题清单
================================================================

MAJOR | metrix/e2b/reports/impl/wc1_pytest.txt:7；wc1_gpu_trial_smoke.txt:7；wc1_smoke.txt 与 drills/make_drill_inputs.txt 的 write-tree 行 | 证据对应的 tree 与审查对象不同：pytest 与 pyflakes 在 6041a9ed5ebc… 上运行，冒烟、试跑、演练在 740a11c36239… 上运行，审查对象是 8e2790a14e1d…。仓库中没有任何原始输出证明这三棵树的代码路径（src、tests、run_e2b.py、.gitignore、make_drill_inputs.py）完全相同。差异很可能只是后来加入索引的证据文件，但我没有 git，无法确认（不确定，『未验证』） | "$ git write-tree\n6041a9ed5ebcffcbc0a710118c4d929ccc3008e4"（wc1_pytest.txt:6-7）；"$ git write-tree\n740a11c36239e2f2d08971cefffa5800ffe9a06f"（wc1_gpu_trial_smoke.txt:6-7） | 提交前补一份原始输出：`git diff --stat 6041a9ed 8e2790a1 -- <上述代码路径>` 与 `git diff --stat 740a11c3 8e2790a1 -- <同上>` 均为空。若不为空，就在最终 tree 上重跑 pytest、冒烟与演练。
MINOR | metrix/e2b/src/metrix_e2b/evaluate.py:493-495 | 检查组里不属于 learned 的 fact id 会被悄悄丢掉，只有全部被丢掉或出现重复时才报错。如果调用方误传的批中混入非 learned 的 id，a 的分母会悄悄变小。冒烟模式下这种过滤有用：smoke_subset 会限制 facts，见 docstring 483 行 | `ids = [f for f in fact_ids if f in learned]` / `if not ids or len(set(ids)) != len(ids):` | 正式模式下要求 `len(ids) == len(fact_ids)`；只在冒烟模式下允许过滤。
MINOR | metrix/e2b/src/metrix_e2b/pipeline.py:897-899 | zero_step 的 stop 字典字段集与 Run.stage（pipeline.py:853-861）不一致，缺少 a_stop、target_batch、threshold、stop_level、s_max、end_check。下游有没有按键读取这些字段，我没有逐一追踪（『未验证』） | `stop = {"outcome": T.REACHED, "status": "REACHED", "reason": None, "s_star": 0, "stop_step": 0, "steps_run": 0, "switch_step": None, "a_s_star": a0, "target": ...}` | 两处使用同一字段集，zero_step 中填入对应值或 None。
MINOR | metrix/e2b/src/metrix_e2b/train.py:484-488；pipeline.py:1378-1392 | 预检的逐步检查紧接在同一步（第 20 步）的粗检查之后，中间没有训练步；正式运行中逐步检查都紧跟一个训练步。两者的缓存与分配状态可能不同，t_fine 可能有轻微偏差。n_fine（2931）远大于 n_coarse（9），这个偏差在 ST11 中会被放大（『未验证』） | `result.checks.append(event("check", s, check_kind=COARSE))` / `result.checks.append(event("check", s, check_kind=FINE))` | 在试跑报告中把段 T 第 7–11 步逐步检查的实测秒数与预检的 t_fine 并列给出，作为交叉核对。
MINOR | metrix/e2b/src/metrix_e2b/pipeline.py:579-582 | ST7 的前瞻估算用 (S_max+1)*t_fine 代替一个阶段内全部检查的耗时。只有在 t_coarse ≤ 6*t_fine 时它才是上界：粗检查每 6 步一次，切换前的每 6 步花 t_coarse，切换后每步花 t_fine。按两批与一批的比例，这个条件预计成立，但代码里没有断言（『未验证』） | `checks = (spec.steps + 1) * p["t_fine"]` | 加一个断言或记录 t_coarse ≤ 6*t_fine；或者在 docstring 中写明这个前提。
MINOR | metrix/e2b/src/metrix_e2b/train.py:268 | 死字段：self.a0 赋值后在整个 metrix/e2b 中都没有被读取（Grep `\.a0\b` 只匹配到这一行） | `self.a0 = a0` | 删除，或在记录中实际使用。
MINOR | metrix/e2b/src/metrix_e2b/interpretations.py:397-399 | 死代码：applies() 在 src 与 tests 中没有调用者（Grep 只找到定义本身，以及差异文件和 func_identity 中的副本） | `def applies(entry_id):` | 删除，或说明保留原因。
MINOR | metrix/e2b/src/metrix_e2b/pipeline.py:1091 | CHECK_PART 中 T.OTHER 这一项在试跑中不可达：试跑用固定调度，CheckSchedule.record 在 train.py:294-295 直接返回，outcome 永远不会是 REACHED，所以 OTHER 不会发出。这与协议 11.4 的「另一批的打分在试跑与预检中都不执行」一致 | `CHECK_PART = {T.COARSE: "coarse check", T.FINE: "per-step check", T.OTHER: "other-batch scoring"}` | 删除这一项，或加注释说明它不可达。
MINOR | metrix/e2b/src/metrix_e2b/contract_e2.py:111、319-321 | Compute.constants（规划用的秒数）在 src 中没有任何读取者 | `constants: dict  # t_F, t_A, t_coarse, t_fine, ...` | 删除，或在 st11 的报告中输出它，作为与实测值的对照。
MINOR | metrix/e2b/src/metrix_e2b/pipeline.py:144；train.py:337 | 同一个映射 Acq1/Acq2 → acq1/acq2 在两处各写了一遍。pipeline.py:146-148 的 TARGET_BATCH 与 BATCH_KEY 还可以由它推出 | `TARGET_KEY = {"Acq1": "acq1", "Acq2": "acq2"}`；`key = {"Acq1": "acq1", "Acq2": "acq2"}[spec.target]` | 定义在一个模块中，另一处导入。
MINOR | metrix/e2b/src/metrix_e2b/pipeline.py:1091 与 1390；1440 | 同一种检查有两个名字：试跑叫 "per-step check"，预检窗口叫 "fine check"。窗口名 "fine check" 和 "evaluation" 在 1390 行还是硬编码，和 PREFLIGHT_WINDOW 的值重复 | `nxt = "fine check" if kind == T.COARSE else "evaluation"` | 统一命名，并从 PREFLIGHT_WINDOW 中取值。
MINOR | metrix/e2b/src/metrix_e2b/train.py:387-388 与 265-267 | 「a_0 ≥ 4/5」在 train_stage 和 CheckSchedule.__init__ 中各校验一次，逻辑重复 | `if a0 is not None and a0 >= contract.checks.stop_level and spec.fixed_checks is None:` | 保留一处即可。
MINOR | metrix/e2b/src/metrix_e2b/__init__.py:1-11；pipeline.py:1041、1306、1957、2405；tests/test_testgate.py:5 | 更名后留下的过时文字，有三类：(a) 包的 docstring 仍指向 metrix/e2/METRIX_E2_PROTOCOL.md、metrix/e2/PROTOCOL_FROZEN、metrix/e2/SUBMISSION_NOTE.md；(b) 冒烟仓库的标签与报错信息仍写 "METRIX E2"、"E2 12 segment T"；(c) test_testgate 的 docstring 写着 pending() 为空，与该测试实际断言的 E2B-I1..I6 PENDING 相反 | `"the CPU smoke test of METRIX E2 (run_e2b.py, %s)"`（pipeline.py:2405）；`pending() is empty`（test_testgate.py:5） | 把文字改为 E2B 的路径与名称（协议仍沿用 E2 条款的地方可以保留 "E2 n" 的引用）。只是文字，不影响行为。

除上面列出的以外，未发现 BLOCKER，也没有其他 MAJOR。
- 冻结：臂 A 的 N 副本在训练前后校验 state_sha256（train.py:405-406、510-513）。
- 判定：所有阈值比较都用精确的 Fraction。T（阶段 1 为 2/5，阶段 2、3 为 1/5）和 4/5 都从冻结文件读入，并在 contract_e2.py 中与协议原文比对（contract_e2.py:222-225）。
- 调度：粗检查每 6 步一次，逐步检查每步一次。S_max 分别为 160、120、200、150、60、120。NEVER 时不在 S_max 额外加检查。COARSE_JUMP 时保存、评测，但不参与比较。这些都与协议 6.1–6.3 和 8 逐条一致。
- 演练：wc1_smoke.txt:36-104 与 drills/make_drill_inputs.txt:41（第 6 步发生 COARSE_JUMP）显示了上述行为（已验证，tree 740a11c3）。

结论：PASS