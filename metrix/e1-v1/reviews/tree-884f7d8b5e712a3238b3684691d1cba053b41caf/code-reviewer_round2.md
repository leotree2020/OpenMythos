# code-reviewer round 2 (last round), E1-V1 implementation stage B second work commit, staged tree 884f7d8b5e712a3238b3684691d1cba053b41caf
# extracted unchanged from code-reviewer_round2_transcript.jsonl by metrix/e1-pilot/reports/round6/review_extract.py
---
code-reviewer 第 2 轮审查：暂存树 884f7d8b5e712a3238b3684691d1cba053b41caf（相对第 1 轮暂存树 3b02b42f 的改动，以及相对 31e6595b 的完整 diff）

依据：metrix/e1-v1/METRIX_E1V1_PROTOCOL.md（第 5 节第 150 行，第 6.4、6.5、6.7、6.8 节，第 9.5 节，第 10 节第 345 行，第 12 节第 404 行，第 13 节第 408–428 行）、DATA_MANIFEST.json reported_values（第 392–421 行）、Pilot 协议第 11 节（metrix/e1-pilot/METRIX_E1_PROTOCOL.md 第 613–625 行，这是当前文件，不是 Pilot 冻结提交里的版本），以及调用文字给出的防范对象原文。我没有运行任何代码，凡未注明出处的判断都是『未验证』。引用的已提交原始输出如下（视为已验证）：
- metrix/e1-v1/reports/impl/b/t7_round1_fixes.txt:2218「263 passed」
- 同文件 :2030、2063、2166、2172、2180、2183、2184：新增和改写的测试均为 PASSED
- 同文件 :1749：第一次 Part B 有「96 errors」，原样保留
- 同文件 :1897：Part C「RESULT: PASS」
- 同文件 :2267、2279–2280：Part D 的 cases2 输出与已暂存文件逐字节相同

每条最后的括号写明它是否属于 Task Order 第 9 节规定须修复的类别。

MAJOR | metrix/e1-v1/src/metrix_e1v1/evaluate.py:388-392；testgate.py:264-272、477-482 | 第 1 轮第 6 条没有改，仍然成立。TEST 会话中，每次 evaluate_model(split="test") 都经 verify → check_checkout 重新 fetch，并要求 HEAD 等于远端最新提交；require_test_session 又要求 HEAD 等于标记提交。第 11 步期间只要有任何推送，或 fetch 出现一次瞬时失败，余下的模型就评不了，结果是留下没有结果的标记，记为 BLOCKED。这不会造成「评两次」，也不会造成「ST10 不成立时评测」，所以不在防范对象之内 | 证据：`tip = check_checkout(fz, root)`（verify 内）；`if local != fz.branch or head != session.marker_commit: raise _blocked(...)` | 建议：照调用文字所说交 Review Gate 决定：RUNBOOK 禁止第 11 步期间推送，或者会话内只核对标记提交、不再 fetch（不属于须修复类别：运行稳健性；登记）

MINOR | metrix/e1-v1/src/metrix_e1v1/testgate.py:415-418、444、455；interpretations.py:150-153；reports/impl/PROVENANCE.md 第 13 行（testgate 行） | N 的 state_sha256 仍由调用方传入（base_model_sha256），没有与任何已推送的记录核对。V1-I23 写的是「derived by testgate.test_models from the pushed records (not given by the caller): N (...; the hash of the loaded base model)」，PROVENANCE 写的是「由已推送的记录推出(test_models:N、F@d0…)」，对 N 这一项的说法比代码强。require_test_session 只能保证评的模型与标记一致，不能保证它就是 DEV 上用的那个 N。另外，L 的保存信息里已有 base_state_sha256（train.py:367），可以拿来核对 | 证据：`models = {"N": {"state_sha256": base_model_sha256, ...}}` | 建议：用 L 的 run 记录中 checkpoints 的 base_state_sha256（或 Gate D 记录中 N 的哈希）核对 base_model_sha256；或者把 V1-I23 与 PROVENANCE 的措辞改为「N 的哈希由调用方从载入的模型计算」（不属于；登记）

MINOR | metrix/e1-v1/src/metrix_e1v1/testgate.py:435 | 所谓「并集」的表达式只遍历 BRACKET_PARTS，结果恒等于 list(BRACKET_PARTS)。现在只有 F@d0 会合并，且 FACT_PARTS ⊂ BRACKET_PARTS，所以结果正确；但日后若有含其它 part（例如 cb）的模型与括号 checkpoint 重名，那个 part 会被静默丢掉 | 证据：`models[name]["parts"] = [p for p in BRACKET_PARTS if p in set(BRACKET_PARTS) | set(models[name]["parts"])]` | 建议：按固定的 part 顺序取真正的并集，或者断言原 parts ⊂ BRACKET_PARTS（不属于；登记）

MINOR | metrix/e1-v1/src/metrix_e1v1/testgate.py:420、425；iso.py:172 | run 名的格式 "%s-seed%d" 在 testgate 中写死，与 train.RunSpec.name（train.py:72）重复。选择冻结记录里的 run 名则来自调用方传给 freeze_content 的 run_name。两者一旦不一致，F@d0 与括号端点就不会合并，而会以两个名字、同一哈希被拒绝。这是安全的失败方向，会在写标记之前发生 | 证据：`models["F-seed%d@%d" % (s, d0_index)]`、`name = "%s-seed%d" % (m, s)` | 建议：使用 T.RunSpec(m, s).name（不属于；登记）

MINOR | metrix/e1-v1/src/metrix_e1v1/testgate.py:409 | 库函数取名 test_models，与 pytest 的收集规则冲突。同一模块里的类已经用 `__test__ = False` 防止被收集（第 78、383 行），这个函数没有。将来若某个测试文件 `from metrix_e1v1.testgate import test_models`，pytest 会把它当作测试来调用 | 证据：`def test_models(fz, contract, root, tip, selection, base_model_sha256):` | 建议：改名，例如 evaluated_models（Pilot 的名字），或设 `test_models.__test__ = False`（不属于；登记）

MINOR | metrix/e1-v1/src/metrix_e1v1/testgate.py:428-437 | 对冻结记录里的括号条目只校验 run 是 str、dose_index 是 int。没有核对 run 属于 F、L、A 的计划内 run，dose_index 在 1..10 之内，"passes" 与 dose_index 一致；F 在非 d0 剂量点的括号哈希也没有与 F 的 run 记录核对（只有 F@d0 那一项核对了） | 证据：`if not isinstance(x.get("run"), str) or type(x.get("dose_index")) is not int:` | 建议：补这些核对（不属于；登记）

MINOR | metrix/e1-v1/src/metrix_e1v1/testgate.py:31-36（模块 docstring） | 「TEST evaluated once」一段没有随修复更新：没有写模型集合由 test_models 推出，也没有写 F、S、Y 的 run 记录 results/runs/*.json 必须已推送，否则 begin_test_evaluation 拒绝 | 证据：「checks the authorization, the approval of test_evaluation, the ST10 gate, the commit and push preconditions; writes the marker (every model TEST evaluates ...)」 | 建议：同步 docstring（不属于；登记）

MINOR | metrix/e1-v1/tests/test_testgate.py:225-242 | 新测试的 docstring 写了「a missing run record is refused」，但测试里没有这个用例。另外缺少这些用例：括号条目缺 run 或 dose_index 时拒绝；run 记录已提交但未推送时拒绝；直接断言标记中 F@d0、S、Y 的哈希等于 run 记录中的值（目前只在 dup 用例里间接得到 S-seed202 = _h(4)） | 证据：测试体只有 union、dup、other 三种情形 | 建议：补用例或改正 docstring（不属于；登记。现有用例已覆盖 MAJOR 1 的主要缺陷：集合、parts、合并、重复哈希）

MINOR | metrix/e1-v1/src/metrix_e1v1/stops.py:49-50；协议第 416 行 | ST12 取「→」之后的全部文字作动作，结果把比对范围（属于事件的内容）也算进了动作文字 | 证据：`return bullet.split("→", 1)[1].strip()`；协议原文「→ 停止;BLOCKED。比对范围:(1)…」 | 建议：取到第一个「。」为止，或者在 docstring 中说明（不属于；登记）

MINOR | metrix/e1-v1/src/metrix_e1v1/stops.py:51-54；tests/test_stops.py:121-131 | 按第 13 节取 Pilot 动作是正确的，但有两处文字与 E1-V1 不贴合：(a) ST13 的动作写着「本次 Pilot 全部作废」。void 字段是对的（"all results of this E1-V1"），只有文字仍是 Pilot 的说法。(b) ST3 的动作是「不跑 L、A、S、Y」，而协议第 10 节第 6 步写的是「停,不跑其余训练」，范围还包括 F 的种子 202、303。状态码不受影响。测试没有断言 ST9、ST11 | 证据：`assert STP.action(fz, contract, "ST13").startswith("IMPLEMENTATION_FAIL;本次 Pilot 全部作废 (E1-V1")` | 建议：登记；第 3 节与第 10 节第 6 步的措辞差异可以一并交 Review Gate（不属于；登记）

MINOR | metrix/e1-v1/src/metrix_e1v1/termination.py:85-89；interpretations.py:157-164 | (a) 两个路径是重新拼的字面量，与 testgate.ST10_RECORD_REL、AUDITOR_COUNTS_REL 重复。(b) V1-I24 写「The termination check reads both files」，但代码对 data-auditor 的文件只检查是否存在，不读内容。(c) V1-I24 的 where 没有列出 termination.check | 证据：`aud = root / FZ.V1_REL / "audit" / "st10_test_counts.json"`；`if st10.is_file() and not aud.is_file():` | 建议：引用 testgate 的常量；措辞改为「checks that both files exist」，或者真的读取并核对 kind；where 补上 termination.check（不属于；登记）

MINOR | metrix/e1-v1/src/metrix_e1v1/iso.py:24-29 | _exact 先做 Fraction(v) 再检查类型，而且接受 bool（isinstance(True, int)）。TEST 匹配现在依赖这个函数，True 会被当作 1 接受 | 证据：`out = [Fraction(v) for v in values]`，然后 `if not isinstance(v, (int, Fraction))` | 建议：先检查类型，并排除 bool，与 train.py:317 的 `type(a) is not int` 写法一致（不属于；登记）

MINOR | metrix/e1-v1/reports/impl/b/t7_round1_fixes.txt:1946 与 :1900 | 「Part B, repeated」记录下来的命令行与第一次运行逐字相同。METRIX_INPUTS_DIR 只出现在 Executor 自己写的 NOTE 里，没有出现在记录的命令或环境中。按依据，作者的说明不能当作证据。两次结果不同（96 errors 对 263 passed）间接表明环境确实不同 | 证据：两处都是 `$ .../python -m pytest metrix/e1-v1/tests -v -p no:cacheprovider` | 建议：以后在命令行写出环境变量，例如 `env METRIX_INPUTS_DIR=... python -m pytest ...`（不属于；登记）

逐项核对（只根据代码与协议，『未验证』；测试结果引用 t7 的已提交输出）：

1. MAJOR 1–5 的处理
   - MAJOR 1：已修复。
     - test_models 推出的模型集合与 parts 与协议一致：第 5 节第 150 行（全部模型做 TEST-QA、EM；N 另做 TRAIN 闭卷；括号 checkpoint 与 N 另做 D1 TEST、D2 TEST）、第 10 节第 11 步第 345 行（N、F@d0、S、Y 与冻结记录的全部 checkpoint）、第 12 节第 404 行（46 次完整 TEST 评测，9 次只有事实 QA 的评测）。
     - F@d0 的名字用 1 起的剂量下标，与 iso.freeze_content 的 dose_index（iso.py:144、172）一致；run 记录按 save_checkpoint 的 "pass"（train.py:361）查找；S、Y 的 passes 等于 d0（contract.py:223），与第 6.7 节「S 与 Y 的最终 checkpoint」一致。
     - 同一 checkpoint 既是 F@d0 又是括号端点时合并，两处哈希不同即拒绝；重复的 state_sha256 拒绝；缺 run 记录时由 _pushed 拒绝。这些都发生在写标记之前，类型为 ImplementationFail，符合 C1 裁决第 4 条。第 1 轮所说「同一 checkpoint 用两个名字在一次会话中评两次」已被堵住。
     - V1-I23 与代码一致，只有 N 的哈希来源一句除外（见上文 MINOR）。
     - 测试：t7:2183、2184 PASSED。
   - MAJOR 2：已修复。
     - ST1、ST9、ST12 的 V1 条目含「→」（协议第 410、413、416 行）；ST3、ST7、ST10、ST11、ST13 不含（第 411、412、414、415、417 行），这五条取 Pilot 动作格并附上 V1 的改动。
     - 测试：t7:2166 PASSED。残余的文字问题见上文 MINOR。
   - MAJOR 3：按我第 1 轮的建议登记为 V1-I24，状态 PENDING。V1-I24 所说「ST10 闸门读取 data-auditor 的文件、标记以 sha256 绑定」与代码一致：testgate.py:352 读取，:461 写入 auditor_counts_sha256。termination 增加了存在性检查。测试：t7:2172 PASSED。措辞问题见上文 MINOR。
   - MAJOR 4：已修复。TEST 不传 match、DEV 传了 match，都会抛 ValueError；测试覆盖了这两个方向（t7:2030）。test 辅助函数 _gate_m 在 TEST 上默认给出全部 MATCHED 的 match，不改变其它用例的语义。Part D 的 cases2 输出没有变化（t7:2279-2280）。
   - MAJOR 5：已修复。acq_test 与 match_status 经 _exact，float 被拒。测试含 0.75 − 0.70 = 0.05 的边界：精确值判为 MATCHED，并另外断言 Fraction(0.75) − Fraction(0.7) > 0.05（t7:2063）。gate.test_match 的输入来自 stats.acc，它返回 Fraction（stats.py:60）。

2. 修复是否引入新问题
   - 没有 BLOCKER，也没有属于须修复类别的新 MAJOR。
   - 当前状态下，begin_test_evaluation 的顺序是 refuse_if_marker → verify。verify 因 V1-I18 至 V1-I24 处于 PENDING 而拒绝，test_models 与 st10_check 都走不到。test_models 只读 run 记录与选择冻结记录，不读任何 TEST 来源；TEST 行由调用方传入，而调用方读取 TEST 的路径仍需授权（第 1 轮已核对，本轮未改）。
   - test_current_state_refuses_test_generation 与 test_current_state_command_refuses 为 PASSED（t7:2180、2181）。
   - 新增的 PENDING 条目 V1-I24 让 TEST 路径保持拒绝，直到 Review Gate 裁决。

3. 除修复外没有其它改动
   - review_fixes_round2.diff 只涉及：PROVENANCE.md 的两行（stops 行、testgate 行，描述 MAJOR 1、2 的修法）、provenance_diffs.txt（重新生成的 interpretations、gate、stops、testgate 段，与代码改动对应）、新文件 t7_round1_fixes.txt，以及 src 与 tests 的改动。src 与 tests 部分与 t7 Part A 的 diff 逐行相同。
   - tree_round2.txt 有 121 项，tree_round1.txt 有 120 项，唯一的新路径是 reports/impl/b/t7_round1_fixes.txt。
   - 这一项是对 diff 文本的静态比对，『未验证』（我没有运行 git）。

没有 BLOCKER。1 条 MAJOR，即第 1 轮第 6 条，未改，不属于须修复类别，交 Review Gate；12 条 MINOR，都不属于须修复类别，登记。

结论：PASS
