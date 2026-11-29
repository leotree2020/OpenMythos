# code-reviewer round 2 (last round of this commit), staged tree 036691bc48097aa8587a57154f09bbb65e4d0296 (stage C, second work commit)
# raw transcript: code-reviewer_round2_transcript.jsonl; invocation text: code-reviewer_round2_prompt.txt
---
code-reviewer 第 2 轮报告：暂存树 036691bc48097aa8587a57154f09bbb65e4d0296（阶段 C 第二个工作提交，本提交的最后一轮）

**结论：PASS。** 没有 BLOCKER。有 1 个 MAJOR，是第 1 轮漏报的，不是第 2 轮引入的。另有 9 个 MINOR。

我没有运行任何东西，只用了 Read/Grep/Glob。凡是没有引用已入库原始输出的判断，都标了『未验证』。仓库中 .claude/agents/code-reviewer.md 的 tools 行（Read, Grep, Glob）与已加载的定义一致。

## 第 1 轮 BLOCKER 与 4 个 MAJOR 的修复

全部按所称完成。

- **BLOCKER（ST12）：已修复。**
  - D.verify 在 pipeline.py:1221。它在 TG.authorize 之后、device_check、load_data 与读 TEST 文件之前，也在 try 之外，所以 GPU 时钟还没打开。
  - ST12Error 的停止码是 ST12、状态是 BLOCKED（errors.py:28-33），与协议第 13 节 ST12 一致。
  - 放在授权之后有一个附带好处：冒烟中的 test-evaluate 子进程总是先被 start_checks 或授权拒绝，到不了任何带停止码的停止，所以不会向真实仓库提交记录。
  - 测试 test_st12_stops_test_evaluate_before_the_marker 用的是真实的 D.verify 和一份复制的数据目录，检验了顺序 authorize → ST12 → device_check，也检验了记录（ST12，test_begun False）。
  - 该测试在第 1 轮代码上失败：reports/impl/c/t9_wc2r2_new_tests_on_round1_code.txt:27、41（已验证）。
- **MAJOR 1（checkpoint 文件）：已修复。**
  - check_checkpoint_files 在 pipeline.py:1241，位于 test_models 之后、ST7 的事前判断与 begin 之前。
  - 它核对的路径与重载用的路径相同：Run.reload 用 ck["path"]（pipeline.py:479）；bytes 由 train.py:380 写入。
  - 文件缺失、截断、run record 的哈希与选择冻结记录不一致，都在写标记之前以 BLOCKED（无停止码）停下。
  - 剩下的缺口（大小相同但内容损坏）见下面的 MINOR。
- **MAJOR 2（标记之前的停止记录）：已修复。**
  - run_test_evaluate（pipeline.py:1297-1314）与底本的分类一致（pilot.py:1294-1305）：无停止码的拒绝不写记录；带停止码的停止写出并提交记录，状态取停止本身，test_begun 为 False；标记之后总是写记录；崩溃再抛出。
  - 测试覆盖了 ST12、ST7、ST10、ST9，以及标记之后的三种情形。
- **MAJOR 3（第 11 步没有测试）：已修复。**
  - points_from_freeze 与 test_result_content 经冻结记录的 JSON 往返测试，结果中同时有 MATCHED 与 MATCH_FAILED，F@d0 兼为括号端点；全部值与直接调用 G 的各函数的结果相等。
  - test_look_ahead、model_of、refuse_if_test_evaluated、formal_approvals、start_checks 都有测试。
  - 298 项通过：reports/impl/c/t7_wc2r2_pytest.txt:15（已验证）。
- **MAJOR 4（冒烟拒绝的判据）：已修复。**
  - 按代码阅读，带回溯的崩溃（最后一个异常类不在 REFUSAL_CLASSES 中）或原因未知的输出，都不会被判为拒绝。
  - 当前状态下的真实拒绝能被识别：reports/impl/c/t8_smoke_r2.txt:228-231；smoke_r2/smoke_report.json:173-175、195-198（已验证）。
  - 两个命令的拒绝原因仍是“代码未提交”，这一点已记录在冒烟报告中。

## 问题清单

MAJOR | metrix/e1-v1/src/metrix_e1v1/pipeline.py:1049-1057；test_data.py:81、88-90；damage_data.py:251、320 | 第 10 步（test-generate）中带停止码的停止，在仓库中不留第 10–12 步实验记录。TEST 集合不足（ST10Error，协议 7.2 / ST10）或数据目录的 ST12（D.verify）都在子进程中抛出，run_test_generate 只返回退出码。之后的 test-evaluate 在读取 <work>/test 时崩溃（FileNotFoundError，pipeline.py:1225），按 V1-I32 抛出、不写记录。结果是：E1-V1 以 BLOCKED 停止，却没有第 14 节要求的第二份实验记录，与本轮对 test-evaluate 的同类修复也不一致。底本在生成器以 ST10 停止时会写出并提交实验记录（metrix/e1-pilot/src/metrix_e1/pilot.py:1140-1145）。这是第 1 轮漏报。[协议一致性（第 14 节、9.6）；属于须修类别；发生概率低（7.2 的可用量在撰写时核对过），也可以由 Review Gate 在裁决 V1-I32 时决定]『未验证』 | `return subprocess.run(cmd, cwd=str(r.root), check=False, env=subprocess_env()).returncode`；`raise ST10Error("D1 TEST: domain %s has %d windows, the protocol needs %d" ...)` | 子进程带停止码失败时（例如由子进程把停止码与状态写入 <work> 下的一个状态文件），run_test_generate 写出并提交第 10–12 步实验记录（状态取该停止的状态，test_begun 为 False），并补写 V1-I32；或者由 Review Gate 裁定这种情形只留日志。

MINOR | metrix/e1-v1/tests/test_step11.py:379-392（对照 pipeline.py:1383-1384） | test_refusal_reason 的 8 种输出中，没有一种是“输出中有已知拒绝原因，但最后一个异常是崩溃类”。第 5 种（NameError，消息含 'TEST path refused: x'）因为正则要求 "IMPLEMENTATION_FAIL: " 或 "BLOCKED: " 前缀，本来就找不到原因。所以条件 `cls is None or cls in REFUSAL_CLASSES` 在全部用例中都不起决定作用，删去它测试也会通过。按代码阅读，这个条件本身是对的。[TEST 隔离的证据；代码正确，只缺一个测试用例；不属须修类别]『未验证』 | `(1, "RESULT: FAIL\n", TB + "NameError: name 'TEST path refused: x' is not defined\n", False)` | 增加一例：例如回溯末行为 `KeyError`，而 stdout 中含 "IMPLEMENTATION_FAIL: TEST path refused: x"，断言判为未拒绝。

MINOR | metrix/e1-v1/src/metrix_e1v1/interpretations.py:223-232；pipeline.py:223、1229-1230；record.py:175；test_step11.py:288 | V1-I32 的新文字与代码还有三处不完全一致。[协议一致性的文字；三种情形下 TEST 都未开始；不属须修类别，交 Review Gate 裁决 V1-I32 时参考]『未验证』
- (a) “a committed record ... missing”被列为没有停止码的拒绝，但代码中是 R.NotCommitted（普通 Exception），走崩溃分支（抛出、打印回溯），只是效果同样是不写记录。test_step11.py:288 用人造的 ProtocolStop 测这一类，与真实路径不符。
- (b) 冻结文件的 ST12 在 Run 构造时（FZ.load）抛出，发生在 run_test_evaluate 之外，不写记录，与文字中“ST12 写出并提交记录”不符。
- (c) “标记之前的崩溃抛出、不写记录”只写在 docstring 里，V1-I32 没有写；“always written and committed”在提交失败时也不成立（final_record 只记日志）。

证据：`recs[kind], _ = R.committed_json(r.root, name)`；`self.fz = FZ.load(self.root)`。建议：把 V1-I32 的文字按这三点改准，或者把 NotCommitted 转成 ProtocolStop(None, "BLOCKED")（底本 pilot.py:1208-1210 就是这样做的）。

MINOR | metrix/e1-v1/tests/test_step11.py:298 | 人造的 ST9 停止用的状态是 IMPLEMENTATION_FAIL，而协议第 13 节和代码（stops.py:145）中 ST9 都是 BLOCKED。测试只检验状态被原样传递，不影响结论，但容易误导。[不属须修类别] | `ProtocolStop("ST9", "IMPLEMENTATION_FAIL", "device changed")` | 改为 BLOCKED。

MINOR | metrix/e1-v1/src/metrix_e1v1/pipeline.py:1165-1171 | docstring 说“the Pilot's step 11 did the same”，但底本核对的是文件 sha256（pilot.py:1200-1202），V1 只核对大小和 run record 中的 state_sha256。大小相同但内容损坏的文件，要到标记之后的 reload / require_test_session 才会发现，那时 TEST 已作废（BLOCKED）。这不是“评两次”，也不是“ST10 不成立时评测”，属于防范对象范围外，按裁决登记。另外，“求文件哈希会占用 GPU 时间”只在时钟打开之后做才成立：如果在 first_load 之前做，就不计入 GPU 时钟。[TEST 隔离；范围外，不属须修类别]『未验证』 | `size = p.stat().st_size if p.is_file() else None` | docstring 写明“只核对大小”；是否在 save_checkpoint 时记下文件 sha256、并在时钟打开前核对，由 Review Gate 决定。

MINOR | metrix/e1-v1/src/metrix_e1v1/pipeline.py:1376、1381-1382 | refusal_reason 的 docstring 写返回值是 "(refused, reason)"，实际返回 (refused, {"reason", "exception"})。“the first one found”实际是按 REFUSAL_REASONS 的顺序取第一个匹配的模式，而不是输出中最先出现的原因；输出中同时有两种原因时，记下的未必对应最后的异常。REFUSAL_REASONS 复写了 testgate._refuse/_blocked、code_commit、ApprovalRefused 的消息格式，这些格式一改，冒烟就会判为“未拒绝”（偏安全）。[不属须修类别] | `found = [m.group(0) for m in (p.search(text) for p in REFUSAL_REASONS) if m]` | 修正 docstring；可以改为取最后一个异常行中的原因。

MINOR | metrix/e1-v1/reports/impl/c/t7_wc2r2_pytest.txt:7；t8_smoke_r2.txt:7 | 两份原始输出记下的 `git write-tree` 是 3e44b9a949e780b3aea63057c0c3913f9ade73fd，不是本次审查的 036691bc…。差别应该只是之后加入的 t7/t8/t9 与 smoke_r2/，但没有入库的输出证明两棵树中 src/、tests/、run_v1.py 的 blob 相同。第 1 轮也是这样（t5：5d0a8585 对 c4d8c691）。[可复现性的证据链；不属须修类别]『未验证』 | `$ git write-tree` → `3e44b9a9…` | 在报告提交中附上 `git diff --stat 3e44b9a9 036691bc -- metrix/e1-v1/src metrix/e1-v1/tests metrix/e1-v1/run_v1.py` 的输出（应为空）。

MINOR | metrix/e1-v1/src/metrix_e1v1/pipeline.py:1221-1223（另见 409） | D.verify 之后，r.load_data() 又调用一次 D.check_inputs，输入文件（分词器、两个 D2 parquet 等）被求两次 sha256。两次都在 GPU 时钟打开之前，只多花 CPU 时间。[不属须修类别] | `D.verify(r.fz, r.inputs, r.data_dir)`；`D.check_inputs(self.fz, p, dp, self.inputs)` | 让 load_data 复用 D.verify 的结果，或者保持现状并登记。

MINOR | metrix/e1-v1/src/metrix_e1v1/pipeline.py:1246-1272 | test_evaluate 写标记之后的主体（逐个模型 model_of → evaluate_model → 写文件 → test_result_content → result_record → finish_test_evaluation 的衔接代码），仍没有一个测试从头走到尾。各部件分别有覆盖：test_step11 测了计算与 model_of；test_testgate 测了 IB-24 与 begin/require/finish；synthetic.test_stage 用相同的记录键路径（`g0["gate0"]["gate0_status"]`、`gd["gate_d"]`、`mg["margin"]["m"]`）。按代码阅读没有发现错误。[TEST 隔离（标记之后出错则 TEST 作废）；第 1 轮 MAJOR 3 所列的项目都已补测，这是剩下的部分；不属须修类别]『未验证』 | `head = TG.finish_test_evaluation(r.fz, session, result, r.root, details=[r.rel(p) for p in details])` | 登记；以后可以在临时仓库中用假的 reload/evaluate 跑一遍 formal 模式的 test_evaluate。

MINOR | 见第 1 轮报告 metrix/e1-v1/reviews/tree-c4d8c691ec7c169354f25f673e29fa2de1d716b2/code-reviewer_round1.md:46-84 | 第 1 轮的 18 个 MINOR 中，第 10 个（V1-I32 的文字）已处理，其余 17 个仍然成立，相关代码没有改。例如：
- pipeline.py:239、242 的 Run.records、Run.written，以及 pipeline.py:712 的 r.st3；
- synthetic.py:39 未使用的 import；
- run_v1.py:69 不可达的 return；
- pipeline.py:476-480 reload 的 docstring 与代码不符；
- pipeline.py:98、1334、1339 SMOKE_GIT 重复设置身份；
- pipeline.py:1256 的 test_details 不在 r.uncommitted 中；
- 冒烟在真实仓库上运行 TEST 生成器（pipeline.py:1399）。

[不属须修类别] | 如上 | 按计划登记到 reports/DEFERRED_MINORS.md 第 7 节。

结论：PASS
