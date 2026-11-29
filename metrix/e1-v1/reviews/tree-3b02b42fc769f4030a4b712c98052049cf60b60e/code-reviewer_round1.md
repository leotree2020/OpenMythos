# code-reviewer round 1, E1-V1 implementation stage B second work commit, staged tree 3b02b42fc769f4030a4b712c98052049cf60b60e
# extracted unchanged from code-reviewer_round1_transcript.jsonl by metrix/e1-pilot/reports/round6/review_extract.py
---
code-reviewer 第 1 轮审查：暂存树 3b02b42fc769f4030a4b712c98052049cf60b60e（相对 31e6595b 的 diff）

依据：metrix/e1-v1/METRIX_E1V1_PROTOCOL.md、Task Order 第 3、5、6、9、10 节、IMPL_B_OWNER_MESSAGE.md、Pilot 来源 metrix/e1-pilot/src/metrix_e1/{gate,testgate,stops,evaluate,leakage}.py，以及调用文字给出的防范对象原文。我没有运行任何代码，下列判断凡未注明出处的都是『未验证』。引用的已提交原始输出有：t5_pytest.txt:319「259 passed」、t6_commands.txt:8-38、cases2/st11_case.json:59-61（E = 6.504027777777778；我手算 23414.5/3600，结果一致），以及 cases2/gate_m_cases.json:14060。

每条最后的括号写明它是否属于 Task Order 第 9 节规定须修复的类别。

MAJOR | metrix/e1-v1/src/metrix_e1v1/testgate.py:392-409；interpretations.py:148-153 | begin_test_evaluation 不再自己确定 TEST 要评的模型集合（Pilot 由 evaluated_models 推出），改为接受调用方传入的 models，只核对冻结记录中的括号 checkpoint。没有检查 N、F@d0×3、S×3、Y×3 是否齐全；没有检查各模型的 parts（N 须含 cb 供 T3 使用；N 与括号 checkpoint 须含 d1、d2；全部模型须含 qa、em）；F@d0/S/Y 的 state_sha256 没有与 TEST 之前已入库的 results/runs/*.json 核对；同一 checkpoint 也可以用两个名字列入，于是在同一会话里被评两次。V1-I23 写的「N, F at d0, S and Y … a checkpoint that is both F at d0 and a bracket end is one model with the union of the parts」在代码里没有强制。TEST 只评一次，标记一旦缺项就无法补评 | 证据：`for x in sel["test_checkpoints"]: if (models.get(x["run"] + "@%d" % x["dose_index"]) or {}).get("state_sha256") != x["state_sha256"]` 之后只有 `if not FZ.HEX64.fullmatch(...) or not m.get("parts")`；对比 Pilot testgate.py:447-448 的 `checkpoints = dict(freeze["checkpoints"], ...)` 与 `models = evaluated_models(...)` | 建议：由 testgate 根据已推送的记录推出模型集合与每个模型的 parts（N、F@d0、S、Y 读 runs 记录中的哈希；F@d0 与括号端点重合时合并），并拒绝重复的 state_sha256；或者把 V1-I23 的表述改成与代码一致，交 Review Gate 决定（属于：协议一致性、TEST 隔离）

MAJOR | metrix/e1-v1/src/metrix_e1v1/stops.py:26-27, 39-49；tests/test_stops.py:124 | 对 ST3、ST7、ST10、ST11、ST13，action() 返回的是第 13 节里描述「改了什么」的条目，不是动作本身。协议第 13 节规定 ST1–ST13「沿用 Pilot 第 11 节的事件与动作」，这五条的动作仍是 Pilot 那一行，例如 ST10 应为「停止;不评测 TEST;BLOCKED;报告 Owner」，ST7 应为「停并报告进度;…需 Owner 决定」，ST13 应为「IMPLEMENTATION_FAIL;…全部作废」。Stop 消息里给 Executor 看的动作文字因此是错的；状态码不受影响 | 证据：`V1_BULLETS = {"ST1": ..., "ST3": "- ST3:", "ST7": ..., "ST10": ..., "ST11": ..., "ST12": ..., "ST13": ...}`，协议第 411、412、414、415、417 行分别是「对象改为…」「上限改为 H = 9 小时(C1)。」「范围扩大到…」「界限改为…」「“配置冻结前”改为…」；测试还把这种行为固定了下来：`assert STP.action(fz, contract, "ST3").startswith("对象改为 F 的种子 101 在 d0")` | 建议：这五条的动作取 Pilot 行的动作格，V1 条目作为事件或界限的改动另外附上；同时修改该测试（属于：协议一致性）

MAJOR | metrix/e1-v1/src/metrix_e1v1/testgate.py:296-308；DATA_MANIFEST.json:413 | reported_values 要求 st10_record.json 的 counts 字段同时含 Executor 与 data-auditor 两方的 TEST 计数，但 ST10 记录在 data-auditor 计数之前写入，只含 Executor 的计数。data-auditor 的计数放在 audit/st10_test_counts.json，而这个文件没有列在 reported_values 中。这是一个未登记的解释，第 14 节的终止前核对会找不到 data-auditor 的计数 | 证据：`"value": "TEST-part counts L3a, L3b, L4, L5, L6, L8 (Executor and data-auditor); ..."`；`counts = {c: report["checks"][c]["value"] for c in LK.TEST_CHECKS}`；`AUDITOR_COUNTS_REL = FZ.V1_REL + "/audit/st10_test_counts.json"` | 建议：登记为 V1-I24（data-auditor 计数的位置，以及在标记中以 sha256 绑定），或在入库的 TEST 结果中写入 data-auditor 的计数；交 Review Gate（属于：协议一致性）

MAJOR（不确定：目前没有调用方，是潜在缺陷） | metrix/e1-v1/src/metrix_e1v1/gate.py:232, 265 | gate_m 在 split 为 TEST 时不要求传入 match。漏传时第 6.5 节的 MATCH_FAILED 会被静默跳过，比较照样得到结论词；反过来 DEV 也能接受 match | 证据：`def gate_m(split, points, units, domains_of, contract, margins, d2_status, match=None, mode=None)`；`if match is not None and match[(x, tl)]["status"] == MATCH_FAILED:` | 建议：split 等于 primary_split（TEST）时 match 为 None 即拒绝，DEV 传入 match 也拒绝（属于：iso 匹配）

MAJOR（不确定：取决于阶段 C 怎样传值） | metrix/e1-v1/src/metrix_e1v1/gate.py:303；iso.py:116-119 | test_match 与 ISO.acq_test 会把 float 静默转成 Fraction。协议第 6.4 节 2a 规定 TEST 学习量用精确有理数，而第一个工作提交第 2 轮只在 dose_point_handler 一处拒绝了 float。在 |Δ| 恰好等于 0.05 这一边界上，float 会翻转 MATCHED 与 MATCH_FAILED，例如 Fraction(0.75) − Fraction(0.7) > Fraction("0.05") | 证据：`vals = [ISO.acq_test(test_acc[x][s][...lo], test_acc[x][s][...hi], p["seeds"][s]["w"]) ...]`；`return (1 - w) * Fraction(test_acc_lo) + w * Fraction(test_acc_hi)` | 建议：与 iso._exact 一样，只接受 Fraction 或 int（属于：iso 匹配）

MAJOR（不确定：取决于 RUNBOOK 是否禁止第 11 步期间推送） | metrix/e1-v1/src/metrix_e1v1/evaluate.py:388-392；leakage.py:335-336；testgate.py:264-272, 431-436 | 每次 TEST 评测调用都经过 verify_authorization → testgate.verify → check_checkout，重新 fetch，并要求 HEAD 等于远端最新提交；而 require_test_session 要求 HEAD 等于标记提交。两者只在远端停在标记提交时才同时成立。第 11 步（约 2 小时）期间，只要有任何人推送到该分支，余下的模型就再也评不了；若因此或因 fetch 的瞬时失败而重启进程，就会留下没有结果的标记，按规则记为 BLOCKED，算作已评且永远不完整。Pilot 有意让这些调用不再 fetch（Pilot testgate.py:56-63「the calls do not fetch again」）。这一条不会造成「评两次」或「ST10 不成立时评测」，所以不在防范对象内 | 证据：`return TG.verify(authorization, fz, fz.repo_root)`；verify 中 `tip = check_checkout(fz, root)`；`_check_session_checkout`: `head != session.marker_commit` → BLOCKED | 建议：TEST 会话期间的核对改为对标记提交做、不再 fetch（恢复 Pilot 的做法），或在 RUNBOOK 中明确禁止第 11 步期间推送，交 Review Gate（不属于所列修复类别：运行稳健性；登记）

MINOR | metrix/e1-v1/src/metrix_e1v1/gate.py:321 | final_status 在判定第 9.7 节第 1、2 条之前就按键取主比较。Gate 0 或 Gate D 不通过时（ST19、ST14）没有任何 TEST 比较，这时传入空字典会抛 KeyError；第 1、2 条的分支只能在已有 TEST 比较时走到。另外返回值不带原因词（B24、第 7.5 节） | 证据：`primary = {k: comparisons[k] for k in keys}` 位于 `if gate0_status != "PASS" ...` 之前 | 建议：第 1、2 条先判定，再取 primary；返回值带上原因（不属于修复类别；登记）

MINOR | metrix/e1-v1/src/metrix_e1v1/stops.py:24；stops.py:7-9 | CODES 没有任何地方使用，是死代码。docstring 说 ST15 会带 void（Gate M 结果作废），但模块里没有 st15 函数 | 证据：`CODES = tuple("ST%d" % i for i in range(1, 20))`（全仓库只有这一处）；「ST15: the Gate M results are void」 | 建议：删除 CODES 或用它核对覆盖范围；改正 docstring（不属于；登记）

MINOR | metrix/e1-v1/src/metrix_e1v1/train.py:483；stops.py:191-195 | train_run 只用 isinstance 检查 MarginGuard。guard 不带 mode，也不绑定正式路径 results/margin_record.json；V1-I18 所说「a record of kind margin of the run's mode」在 train_run 这一侧没有核对，rel 也由调用方决定 | 证据：`not isinstance(margin, STP.MarginGuard)`；`MarginGuard(rel, blob, remote_commit, sha256)` | 建议：guard 记录 mode_name，train_run 比对 mode.name，正式模式下比对 rel 等于 RESULTS_REL/margin_record.json（不属于；登记）

MINOR | metrix/e1-v1/src/metrix_e1v1/record.py:157-165 | write_record 判断「正式结果目录」时用的是调用方传入的 repo_root，不是 fz.repo_root。repo_root 传错时，冒烟记录可以写进真实的 results/（Task Order 红线 3 的保护依赖调用方） | 证据：`formal_dir = _under(path.parent, Path(repo_root) / RESULTS_REL)` | 建议：同时以 fz.repo_root 判定（不属于；登记）

MINOR | metrix/e1-v1/src/metrix_e1v1/termination.py:40, 81 | 「写两份」写成了字面量 2，且按「至少 2 个」判定；自检不核对每条记录的 mode 是否为 formal、label 是否为空，冒烟树也能通过 | 证据：`want = 2`；只检查字段是否存在 | 建议：注明出处；check 增加 mode 与 label 的核对（不属于；登记）

MINOR | metrix/e1-v1/tests/test_testgate.py:9-10, 135-208, 54-60 | 测试 12 有缺口：docstring 说测了「over a limit」，实际超限只在 test_stops 中直接调用 STP.st10；没有测 Gate 0 或 Gate D 状态不是 PASS 时授权被拒；没有在 ST10 不成立时调用 begin_test_evaluation 或 require_test_session；没有用有效会话走一次 evaluate_model(split="test") 的完整前置检查（应到 require_gpu 为止）；命令测试只断言 RESULT: FAIL，不断言拒绝原因（t6_commands.txt:13-18 的拒绝点是 code_commit，不是 PENDING） | 证据：`with pytest.raises(STP.Stop, match="ST10 -> BLOCKED.*differ on \\['L8'\\]")` 是唯一的 ST10 用例 | 建议：补这些用例（不属于；登记。已有用例足以覆盖防范对象的主路径）

MINOR | metrix/e1-v1/tests/test_gate.py:156-172, 227-234 | 第 9.7 节第 4 条（停止条件给出的状态）没有覆盖；G0.2 不满足、T2 不满足没有用例；第 1 条的用例仍传入了 TEST 比较，没有覆盖实际情形（没有比较） | 证据：parametrize 只含 G0.1、G0.4–G0.8 | 建议：补用例（不属于；登记）

MINOR | metrix/e1-v1/reports/impl/b/cases2.py:145；cases2/gate_m_cases.json:14060 | 用合成数据在 FORMAL_MODE 下算出 final_status "PASS" 并入库，文件里没有「不是结果」的标注 | 证据：`G.final_status("PASS", "PASS", "PASS", res["comparisons"], c, M.FORMAL_MODE)`；`"final_status": "PASS"` | 建议：顶层加 label，例如 "SYNTHETIC CASES — NOT A RESULT"（不属于；登记）

MINOR | metrix/e1-v1/src/metrix_e1v1/gate.py:287-288 | 冒烟模式只给 comparisons 加 SMOKE_LABEL，damage 条目没有标注；mode 默认为 None，漏传时没有任何标注 | 证据：`if mode is not None and mode.smoke: res["label"] = SMOKE_LABEL` 只在比较循环中出现 | 建议：damage 也加标注（不属于；登记）

MINOR | metrix/e1-v1/src/metrix_e1v1/gate.py:110；gate_d.py:43-46 | G0.8 使用 unit_compare，后者对两次评测都缺的 part 直接跳过；两次复评都没有 d1、d2 时 G0.8 仍会满足 | 证据：`if part not in ev1: continue` | 建议：G0.8 要求四个 DEV part 都在（不属于；登记）

MINOR | metrix/e1-v1/src/metrix_e1v1/testgate.py:244-247, 404, 340 | 对冻结记录的 test_checkpoints 只校验 state_sha256，不校验 run 与 dose_index（缺失时抛 KeyError 而不是拒绝）；st10_check 不再像 Pilot 那样检查 label 为空（Pilot testgate.py:357） | 证据：`FZ.HEX64.fullmatch(str(x.get("state_sha256", "")))`；`x["run"] + "@%d" % x["dose_index"]` | 建议：补字段校验与 label 检查（不属于；登记）

MINOR | metrix/e1-v1/src/metrix_e1v1/evaluate.py:388-390 | 授权按 fz.repo_root 核对，会话按 t["repo_root"] 核对，两者可以指向不同的仓库 | 证据：`LK.verify_authorization(t.get("authorization"), t["fz"])` 与 `TG.require_test_session(..., t["repo_root"])` | 建议：要求两者相同（不属于；登记）

MINOR | metrix/e1-v1/src/metrix_e1v1/gate.py:268-276 | 主比较每个种子的 CI 也用 97.5%。第 9.3、9.4 节可以这样读，但这是一个未登记的读法 | 证据：`ci = contract.statistics.ci_primary if primary else contract.statistics.ci95`，同一个 ci 用于每个种子与 avg | 建议：登记为 V1-I 解释（不属于；登记）

MINOR | metrix/e1-v1/src/metrix_e1v1/testgate.py:473-486 | finish_test_evaluation 不经过 record.result_record，不强制 reported_values 要求的字段，也不写 kind、mode、frozen_commit；TEST 只评一次，缺字段只能事后按 ST17 补 | 证据：`json.dumps(dict(result, session_id=..., marker_commit=...))` | 建议：写入前用 result_record(fz, mode, "test_evaluation_result", ...) 校验（不属于；登记）

MINOR | metrix/e1-v1/src/metrix_e1v1/stops.py:210-214 | margin 记录若是非对象的 JSON，rec.get 会抛 AttributeError，得不到 BLOCKED 的拒绝 | 证据：`rec = json.loads(data)` 之后直接 `rec.get("kind")` | 建议：先检查 isinstance(rec, dict)（不属于；登记）

MINOR | metrix/e1-v1/src/metrix_e1v1/test_data.py:3-9 与 70-80 | docstring 写的前提顺序（代码已提交 → 提交前提 → 没有 ST10 记录 → 授权 → --out）与 main 的实际顺序（--out 的检查在提交前提之前）不一致 | 证据：`TG.code_commit(root)` → `_outside(a.out, root)` → `TG.check_commit_preconditions(...)` | 建议：同步 docstring（不属于；登记）

MINOR | metrix/e1-v1/tests/test_termination.py:22-38 | 阶段 B 形式的测试 14 用 required_fields 生成字段，再拿同一份 reported_values 去核对，本质上是自证；只证明机制可用，不证明真实记录完整（调用文字已说明完整的检查在阶段 C） | 证据：`fields = {f: {} for f in R.required_fields(fz, kind)}` | 建议：阶段 C 对冒烟输出补跑（不属于；登记）

逐项核对的结果（『未验证』，只根据代码）：
1. 协议一致性：
   - G0.1–G0.8 的条件与 B14 原因词正确：G0.3 为 null 加「需重新校准」；G0.5 在 G0.4 不满足时为 OPTIMIZATION_FAIL；均值小于 Pilot 界限时加「过难」注，界限读自 Pilot 冻结提交并与 V1 第 9.1 节互相核对。G0.9 只报告。
   - T1–T3 与 B24 正确。
   - 第 9.3、9.4 节：每个方法自身的损伤只用 95% CI、不给结论词；方法间比较的主比较族用 97.5%（第 1.25 与 98.75 百分位）；四个结论词由 word() 定义，在 m > 0 时互斥且穷尽；D2_NOT_QUALIFIED 时 D2 不给结论词；逐领域指标不给结论词；NOT_REACHED 与 MATCH_FAILED 的处理符合协议。
   - 第 9.7 节第 1–3 条的顺序正确。
   - ST11 的常数从冻结公式行解析，cases2/st11_case.json 与手算一致。ST18 为 2 × 6.88e9 字节，ST1–ST19 的状态正确（问题只在第 2 条 MAJOR 所述的动作文字）。
2. TEST 闸门：
   - 当前状态下，authorize、verify_authorization、build_d1_test、build_d2_test、build_test_qa、run_test_part 与 evaluate_model(test) 都在读任何 TEST 之前拒绝，原因是存在 PENDING 的解释，且没有已推送的记录。
   - test_data 的命令在 t6_commands.txt:8-38 拒绝，没有建立输出目录。
   - 在防范对象范围内，标记、结果、会话内认领与 st10_check（Executor 与 data-auditor 的 L6、L8 按 D1、D2 计数，加上上限判定）足以防止整个 TEST 被评两次，或在 ST10 不成立时评测。但同一 checkpoint 可以用两个名字在一次会话中被评两次，见第 1 条 MAJOR。
   - 授权需要已推送的选择冻结记录与 test_generation 批准；评测另需 test_evaluation 批准。
3. 红线：没有发现写死的协议门槛；write_record 拒绝冒烟记录写入正式目录（有限制，见上文 MINOR）；正式模式拒绝缩减参数；gate_m 只使用 iso 插值得到的逐单位值。
4. 测试 8、9、12、13、14 基本覆盖了 Task Order 第 6 节的要求，缺口见上文 MINOR。
5. V1-I18 至 V1-I23 都有必要。V1-I23（以及 V1-I18 的 mode 一句）比代码强制的更强。未登记的解释见第 3 条 MAJOR 与「主比较每个种子的 CI」一条 MINOR。

没有 BLOCKER。共 6 条 MAJOR，其中第 1、2、3、4、5 条属于须修复的类别（第 4、5 条我不确定是否构成问题，所以按定义列为 MAJOR）；第 6 条不属于修复类别，登记，或交 Review Gate。

结论：PASS
