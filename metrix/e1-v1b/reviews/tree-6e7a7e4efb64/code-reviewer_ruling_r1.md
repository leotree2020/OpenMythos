## code-reviewer：E1-V1B 实现阶段裁决补丁，暂存树 6e7a7e4efb642cdba7a1993a6f19d0912c05a4bd，第 1 轮

结论：PASS。没有 BLOCKER，没有 MAJOR，共 10 条 MINOR。

依据：仓库定义 /home/user/OpenMythos/.claude/agents/code-reviewer.md，其 tools 行为 `Read, Grep, Glob`，与本会话加载的一致（metrix/e1-v1b/reviews/tree-6e7a7e4efb64/step0_tools.txt:31-35）。

审查方法：只用了 Read、Grep、Glob，没有运行 git、pytest 或 python。凡是引用仓库中原始输出（路径加行号）的判断视为已验证，其余标『未验证』。
- 工作区里 interpretations.py 的 sha256 是 9978e64a…，记录在 reports/impl_ruling/old_tests_on_new_code.txt:95-97。被审查树中该文件的 blob 也是 9978e64a…，见 reviews/tree-6e7a7e4efb64/submission_note_vs_reviewed_tree.txt:22。因此我读到的工作区文件就是被审查的版本。
- 三个测试文件的内容与 review_input.diff 一致。

### 问题清单
（格式：严重度 | 文件:行号 | 问题 | 证据 | 建议）

1. MINOR | metrix/e1-v1b/tests/test_testgate.py:51-56；tests/test_damage_data.py:102-109 | testgate.authorize（testgate.py:270-272）与 testgate.verify（:291-293）各自的 PENDING 拒绝，同步之后不再有任何测试覆盖。同步前，test_current_state_refuses_test_generation 用真实的 PENDING 条目断言过 TG.authorize 以「interpretations not yet ruled」拒绝（old_tests_on_new_code.txt:145-154）。现在唯一的 PENDING 测试（V1B-I99）只调用 LK.verify_authorization（leakage.py:335-337）。test_testgate.py:54 的文字「a PENDING entry refuses first (tests/test_damage_data.py)」所指的测试并不调用 TG.authorize；test_damage_data.py:103 的「every TEST path」也言过其实。为何只是 MINOR：代码没有改；pending() 现在为空，这道防线处于休眠；所有 TEST 构造器与 evaluate_model 都先调用 verify_authorization，而它仍有测试覆盖；v1 裁决之后的写法与此相同（metrix/e1-v1/tests/test_testgate.py:47-58，test_damage_data.py:90-96）。 | `def test_a_pending_interpretation_refuses_every_test_path ... LK.verify_authorization(auth, fz)`，测试中只有这一处 TEST 路径调用 | 登记。以后允许改测试时，对 TG.authorize 与 TG.verify 各加一个 monkeypatch V1B-I99 的断言：在 check_checkout 之前就拒绝，且 message 含「not yet ruled」。

2. MINOR | reports/impl_ruling/smoke.txt:266-267、277-278、281-282 与裁决「验收」第 2 项 | 两条 TEST 命令的拒绝原因原文是 `IMPLEMENTATION_FAIL: TEST path refused: metrix/e1-v1b/results/gate0_record.json is not committed at HEAD (protocol 9.5 / ST13: TEST only after the records are committed and pushed)`，并不是裁决预期的「缺少批准」。原因在 testgate.authorize（:267-277）的检查顺序：先查 pending（:270），再查 check_checkout（:273），再查 _records（:274：Gate 0 在 :247，Gate D 在 :250，选择冻结记录在 :253，ST21/ST22 在 :255-257，空清单在 :262-263），最后才查 AP.require(test_generation)（:275）。冒烟的记录写在 `<work>/smoke_repo`，代码仓库（克隆）的 results/ 中没有 Gate 0 记录，所以在走到批准核对之前就已拒绝。只有三份记录都已推送（正式运行第 9 步之后），批准才会成为第一条拒绝原因。这是裁决预期的字面与代码顺序不一致，不是缺陷；裁决第 6 项也不允许改代码。批准缺失时的拒绝由 test_testgate.py:192-197（test_generation，ApprovalRefused）与 :225-226（test_evaluation）覆盖。 | smoke.txt:267 的原文 | 在 IMPL_RULING_REPORT 与最终回复中照录这条原文，说明上述顺序，并提请 Review Gate 知悉。不登记为待修。

3. MINOR | src/metrix_e1v1b/test_data.py:9-12 | 文档字符串已过时：现在已经没有 PENDING 的解释。 | 「…and no approval is committed and pushed, and the V1B interpretations are PENDING)」 | 登记（裁决第 6 项不许改 src）。

4. MINOR | RUNBOOK_A100_V1B.md:10 | 文字已过时；第 3.1 节的核对（:113-117，要求打印 `pending: None`）仍然正确，现在也会通过；:441 P0 第 (1) 项已满足，文字仍准确。 | 「实现阶段登记的 V1B-I1–V1B-I21 都是 PENDING,须由 Review Gate 裁决。没有裁决就租卡,…」 | 登记（裁决第 5、6 项不许改 RUNBOOK）。

5. MINOR | src/metrix_e1v1b/interpretations.py:15-16；:24-33；:391-561 | 三点：
   - 模块文档仍写「each is PENDING until Review Gate rules on it」，也没有记下 2026-12-05 裁决的出处（tasks/E1V1B_IMPL_RULING_OWNER_MESSAGE.md）与作用范围（E1-V1B 直至结束）。ACCEPTED_A 至 ACCEPTED_D 旁边都有这类注释。
   - 状态字面量重复了 21 次，没有命名常量。
   - 另：pipeline.py:2125-2126 写「the PENDING interpretations, then the missing records and approvals」，仍是对检查顺序的描述，可以接受。 | `{"id": "V1B-I1", "status": "ACCEPTED（Review Gate 2026-12-05）", …` | 登记。今后允许改代码时，加 ACCEPTED_E 及出处注释，并改写文档。

6. MINOR | interpretations.py:413-414、437-438、454-455、540-542 | 状态字面量变长之后，"where" 值的续行缩进不再对齐；只影响排版，不影响行为。 | `"pipeline.step9, gate.final_status_without_test",` 仍按旧位置缩进 | 登记，或忽略。

7. MINOR | tests/test_damage_data.py:90-99 | 新测试只断言状态值与四个字段非空，没有核对裁决第 1 项要求的「解释的文字不改」。目前这一点只能靠 diff 确认：review_input.diff:1679-1860 中 21 对改动行只差在 status。 | `assert e["status"] == "ACCEPTED（Review Gate 2026-12-05）" and all(e[k] for k in (...))` | 登记。可仿照 test_v1_interpretations_carried_unchanged，逐条与 ef3b7f6 中的版本比对，除 status 以外字段全等。

8. MINOR | tests/test_run_v1b.py:239-242 | 文档字符串重排后留下一行很短的断行「stage with its final status, the」；只影响排版。 | diff:1918-1922 | 登记。

9. MINOR（未验证）| tests/test_testgate.py:55-62；tests/test_damage_data.py:133-136 | 补丁之后，这些在真实仓库上运行的测试会走到 check_checkout，对真实的 origin 执行 `git fetch`。补丁前它们在 pending 处就被拒绝，不联网。因此结果与网络、凭据有关：两种结果都被 `(ImplementationFail, ProtocolStop)` 加 "TEST path refused" 接受；凭据失效时可能在 tty 上等待（同 I29）。fetch 会写真实仓库 .git 中的 FETCH_HEAD，与 test_testgate.py:20 的「The real repository and its remote are never written」略有出入。test_current_state_command_refuses 在代码已提交时本来就会这样，v1 也相同。 | testgate.py:166 `_git(root, "fetch", "-q", "--no-tags", REMOTE, ...)` | 登记。

10. MINOR | reports/impl_ruling/smoke.txt | 冒烟之后没有记录本仓库（/home/user/OpenMythos）results/ 的 git status。克隆中的 results 不变有直接证据：smoke.txt:283 为 `True ''`，:303-304 克隆的 status 为空。本仓库不变只有间接证据：冒烟的根目录是克隆（traceback 路径 smoke.txt:271-276），被审查的 diff 中也没有 results/ 的改动。 | — | 在报告提交中补一条 `git status --porcelain --untracked-files=all -- metrix/e1-v1b/results metrix/e1-v1b/gpu_trial` 的记录，或者登记。

### (a) interpretations.py
- 只改了 21 处 status 字段：review_input.diff:1679-1860 共 21 对 -/+ 行，每对只把 `PENDING` 换成字面量，其余字段与代码都没有变。diffstat 为 21+/21−（smoke.txt:36）；SUBMISSION_NOTE 的行数列 +259 −15 保持不变。
- 写法与裁决一致：用全角括号写的 `"status": "ACCEPTED（Review Gate 2026-12-05）"` 在文件中有 21 处，与裁决原文（tasks/E1V1B_IMPL_RULING_OWNER_MESSAGE.md:35）字符相同。按 `ACCEPTED（Review Gate 2026-1x-xx）` 检索共 25 处，即这 21 处加上 ACCEPTED_A 至 ACCEPTED_D，说明括号字符与 ACCEPTED_A–D 一致。没有半角括号的写法。
- 现在的行为：pending() 为 []，pending_problem() 为 None（smoke.txt:55-56，在克隆中运行）。函数本身（:573-582）没有改；它按 `== PENDING` 做精确判等。

### (b) 测试的同步，逐处判断
所有改动都是 status 改变直接带来的同步。
- test_damage_data.py 中原 test_v1b_interpretations_are_pending 的改写：必需，它在旧测试上失败（old_tests_on_new_code.txt:110-125）。
- test_a_pending… 删掉前 3 句：必需（同一文件 :126-139 失败）。V1B-I99 的部分保留了。
- test_test_builders_refuse_in_the_current_state：只改了文档；它本来就接受 `(ImplementationFail, ProtocolStop)`，也不在失败之列（同一文件 :159 只列 3 个失败）。
- test_testgate.py 的模块文档两处：文字同步。
- test_current_state_refuses_test_generation：必需（同一文件 :140-154 失败）。放宽为同时接受 ProtocolStop 是合理的：拒绝现在发生在 check_checkout 之后，环境原因会给出 BLOCKED。ImplementationFail 本身是 ProtocolStop 的子类（errors.py:56），加上 match "TEST path refused"，这个测试仍然要求一定发生拒绝。写法与 v1 的 test_testgate.py:47-58 逐字同构。
- test_run_v1b.py：只改了文档。

覆盖的削弱见第 1 条。「有 PENDING 条目时 TEST 路径先拒绝」这道防线，现在只有 verify_authorization 一处有测试。没有漏掉的依赖：tests 中检索 "pending|not yet ruled"，剩下的都是 monkeypatch 用法或合成字符串（test_step11.py:407-409），不依赖当前状态。src 与 RUNBOOK 中因此变得不准确的文字见第 3、4、5 条；run_v1b.py 中没有相关文字。

### (c) 冒烟
- 段 T 与段 1–7 走完：smoke.txt:60 为 `GPU trial: PASS`，:94…:162 各段 ended，:262-265 为 stop None、segments 1–7、termination_self_check PASS，:168-169 为 `RESULT: PASS exit=0`。
- 两条 TEST 命令都拒绝：test-generate 见 :266-267（out_exists False），test-evaluate 见 :281-287（results 前后相同，均为 ''）。拒绝原因原文见第 2 条，不再是 pending() 非空。
- 没有写任何文件：step10_refused_out 不存在，`<work>` 下没有 TEST 文件，也没有 marker（:300-301）；ls 中也没有 step11_refused_work（:291-299）；克隆的 status 为空（:303-304）。
- 在临时克隆中运行能支持结论：克隆 HEAD 的 src、run_v1b.py、tests 的 tree 哈希与被审查树相同（smoke.txt:44-50；tested_vs_reviewed_tree.txt:5-9）。其它被读取的文件（冻结文件、requirements.lock、.gitignore）都不在这次 diff 中。
- 本地裸仓库作为 origin 时，闸门逻辑的每一步都照常执行：repo_id 检查用路径的最后两段，fetch、HEAD 等于远端最新提交、push --dry-run 都运行。差别只有：GitHub 的凭据与分支保护没有被检验，dry-run 在本地一定成功。因此闸门能走到 authorize，没有提前在 dry-run 处 BLOCKED。这与 box 测试以及冒烟仓库的做法相同，属于防范对象之外。
- 与「应为缺少批准」不一致，原因见第 2 条。

### (d) 完整测试
pytest.txt:28 为 `422 passed`，与工作提交 2 的数量相同（reports/impl/wc2_pytest.txt:21）。记录头的 write-tree 为 7820a79（pytest.txt:7）；它与 6e7a7e4 在 src、tests、run_v1b.py、requirements.lock、.gitignore 上的 diff 为空（tested_vs_reviewed_tree.txt:3-4）；工作区与暂存区也相同（pytest.txt:17-18）。三项运行时间有重叠，且 11:30 暂存了 SUBMISSION_NOTE，但没有测试读取 SUBMISSION_NOTE 或 reports/（检索结果为空），所以不影响结论。

### (e) TEST 路径与四个问题
- 补丁只改了 interpretations.py 的状态字段。SUBMISSION_NOTE 中其它 src 文件的 sha256 行都没有变（review_input.diff:1-38），testgate.py、leakage.py、test_data.py、pipeline.py、approvals.py、stops.py 字节不变。
- 批准、已推送的 Gate 0、Gate D 与选择冻结记录、ST21/ST22 与空清单的拒绝、ST10、V1-I35、标记、只评一次，这些防线都不受影响。box 测试原来 monkeypatch 掉的 pending_problem（test_testgate.py:105）现在等于什么都没替换，测试与生产走同一条路径。
- 四个问题的回答都不变：问题 (3) 的 TEST 路径与 v1 裁决之后的状态相同，没有放宽；问题 (1)、(2)、(4) 涉及的文件没有改动。interpretations.py 的行数没有变，IMPL_REPORT 第 8 节引用的行号仍然有效。

### (f) 范围
diff 中只有 metrix/e1-v1b/ 下的文件：SUBMISSION_NOTE.md、reports/impl_ruling/*、interpretations.py 与三个测试文件。协议文件、四个 JSON、PROTOCOL_FROZEN、metrix/e1-pilot/、metrix/e1-v1/、两个 agent 定义与 RUNBOOK 都没有改动。SUBMISSION_NOTE 的 55 行在被审查树上全部 EQUAL（submission_note_vs_reviewed_tree.txt:58）。

结论：PASS