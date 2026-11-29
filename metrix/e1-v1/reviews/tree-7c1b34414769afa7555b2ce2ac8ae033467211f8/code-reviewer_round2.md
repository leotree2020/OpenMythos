# code-reviewer, round 2 (last), staged tree 7c1b34414769afa7555b2ce2ac8ae033467211f8 (E1-V1 implementation stage A, work commit)
# extracted unchanged from the subagent transcript code-reviewer_round2_transcript.jsonl by metrix/e1-pilot/reports/round6/review_extract.py
---
code-reviewer 第 2 轮报告：暂存树 7c1b34414769afa7555b2ce2ac8ae033467211f8（基于 HEAD dd91cab）

我先读了仓库中的 /home/user/OpenMythos/.claude/agents/code-reviewer.md，以它为定义（tools 行为 Read, Grep, Glob，与已加载定义一致）。本轮只用 Read / Grep / Glob 读了以下材料，没有运行任何命令：review_fixes_round2.diff、改动后的源码与测试、冻结协议、Task Order、已入库的原始输出。对两个临时文件只做了读取，没有执行：$S/leakage_report_round1.json 与 $S/gen1/leakage_report.json。引用已入库原始输出（写明路径与行号）的判断视为已验证；涉及运行时行为、但只凭读代码得出的判断标『未验证』。

**一、第 1 轮两条 MAJOR 的核对**

**MAJOR 1（TEST 部分的报告含 TEST 内容）：已修，修法正确完整。**
- 代码（/home/user/OpenMythos/metrix/e1-v1/src/metrix_e1v1/leakage.py）：
  - l6_part（181-191）在 counts_only 时不写 examples。
  - l8_part（213-220）在 counts_only 时不写 units_hit。
  - _damage_checks（266-279）把 counts_only 传给 D1 与 D2 的 l6_part 和 l8_part。D1 那次以第 5 个位置参数传入，位置正确。
  - run_test_part（338-353）以 counts_only=True 调用；L4 TEST 的 detail 只剩 {"part", "questions"}，found 被丢弃（`total, _ = …`）。
- 我逐项检查了 TEST 报告还剩哪些字段，都不含 TEST 内容：
  - L6：n、files（只是两个文件名）、anchor_documents；D1 为 {units, report_only_token_id_ngrams}，D2 为 {units}。
  - L8：files、strings（计数）；D1、D2 各为 {units}。
  - L3a、L3b、L5 是重跑（B19），只用 facts 与训练语料，不接触 TEST 行。
  - 另有 frozen_commit、part、result。
  - 这条路径上的异常信息（_damage_checks 的 ImplementationFail、缺键时的 KeyError）也不含单位文本。『未验证』：这一点只凭读代码，没有运行异常路径。
- 测试 /home/user/OpenMythos/metrix/e1-v1/tests/test_damage_data.py:163-186 有效：
  - 对 L4、L6 D1、L6 D2、L8 D1、L8 D2 的 detail 做整个 dict 的相等断言，多出任何键都会失败。
  - 另检查报告的 JSON 文本里没有单位原文，也没有 n-gram 的列表形式。
  - 替换 LK.verify_authorization 对 run_test_part 生效，因为该函数在调用时才按模块全局名查找。
  - 测试只用人造行与 DEV 数据，不生成也不读取 V1 TEST。
  - 已通过：/home/user/OpenMythos/metrix/e1-v1/reports/impl/a/t6_round2_fixes.txt:44；全部 134 项通过见 :147-148。
- DEV 部分不变：
  - t6_round2_fixes.txt:236-237 的 cmp exit=0。
  - 字段写入顺序未变，而且 main 以 sort_keys 写出。

**MAJOR 2（批准被拒记为 "ST16 -> BLOCKED"）：已修。**
- /home/user/OpenMythos/metrix/e1-v1/src/metrix_e1v1/errors.py:50-51 改为 `super().__init__(None, "BLOCKED", "approval refused (protocol 16; the action is not executed): %s" % message)`。ProtocolStop（19-24）在 stop 为 None 时不加 "X -> " 前缀。
- 新输出见 t6_round2_fixes.txt:256 `ApprovalRefused: BLOCKED: approval refused (protocol 16; the action is not executed): no pushed approval of test_generation …`，其后 :257-258 为 RESULT: FAIL、exit=1（已验证）。
- 测试 /home/user/OpenMythos/metrix/e1-v1/tests/test_approvals.py:78 用 `^BLOCKED: approval refused …` 锚定开头，相当于断言没有停止条件码。已通过：t6:12。
- ST16 是否还在别处被用作执行前拒绝的编号：
  - Grep 了 metrix/e1-v1 下全部 *.py：没有任何地方把 "ST16" 作为停止条件码传入。
  - 其余提及都只把 ST16 当作“要防止的事件”，不当作拒绝的编号：approvals.py:1、6、19、217；errors.py:5、46；interpretations.py:13、17、19；approvals/TEMPLATE.md:8；PROVENANCE.md:27。
  - Task Order 第 5 节表中 approvals 一行（第 60 行）的“未入库即拒绝执行被批准的动作（ST16）”是交叉引用，与“拒绝防止 ST16”不冲突。
  - 唯一仍写着 "ST16 -> BLOCKED" 的是第 1 轮树的原始输出 t4_approvals.txt，见下文第 2 条 MINOR。
- 保留意见（不是新问题）：拒绝时的状态写成 BLOCKED，仍取决于 V1-I1 的裁决。Pilot 协议 /home/user/OpenMythos/metrix/e1-pilot/METRIX_E1_PROTOCOL.md:575 列出的 BLOCKED 使用条件里，没有字面写到“批准未入库”。V1-I1 现已明写“status BLOCKED and no stop code”，并且处于 PENDING；PENDING 期间所有 TEST 路径都拒绝运行，所以交 Review Gate 即可。

**二、本轮改动引入或暴露的问题**（只看 review_fixes_round2.diff 的范围；没有 BLOCKER，没有 MAJOR；以下都不属于 Task Order 第 9 节“本轮须修”的类别，只登记）

MINOR | /home/user/OpenMythos/metrix/e1-v1/reports/impl/PROVENANCE.md:25、36 | 本轮只同步了 errors.py 一行的改动摘要。leakage.py 一行没有写“TEST 部分只输出计数（counts_only）”；test_damage_data.py 一行没有写新测试 test_test_part_report_holds_counts_only。〔类别：记录完整性，登记〕 | 第 25 行摘要止于“…`verify_authorization` 在阶段 A 一律拒绝；命令增加 `--damage-manifest`…”；第 36 行只列出“TEST 构造…拒绝；…人造的假 TEST 行核对规则；D2 题面与字母检查” | 两行各补一句。

MINOR | /home/user/OpenMythos/metrix/e1-v1/reports/impl/a/t4_approvals.txt:2、20；/home/user/OpenMythos/metrix/e1-v1/reports/impl/a/t5_pytest.txt:145 | 第 1 轮树的原始输出仍在本树中，与本树代码的行为不再一致：t4 写着 "ST16 -> BLOCKED"，t5 是 133 项。它们已被 t6 的第 C、A 部分取代，但文件里没有标注。〔类别：证据可读性，登记〕 | t4:20 `metrix_e1v1.errors.ApprovalRefused: ST16 -> BLOCKED: no pushed approval of test_generation …` | 原文不改；在 IMPL_A_REPORT 中写明 t4、t5 对应第 1 轮树 6f7972fd，由 t6 取代。

MINOR | /home/user/OpenMythos/metrix/e1-v1/src/metrix_e1v1/approvals.py:226、259；errors.py:51 | 固定前缀现在加在每一个 ApprovalRefused 上，带来两个后果：(1) require 汇总无效文件时，外层消息里每个内层 str(e) 会再带一次 "BLOCKED: approval refused (protocol 16; the action is not executed): "。前缀重复第 1 轮就有（当时是 "ST16 -> BLOCKED:"），本轮变长了。(2) 不带 --event 的 `check` 列出无效文件时会打印 "INVALID: BLOCKED: approval refused (…; the action is not executed): …"，而列表时并没有要执行的动作，这句措辞是本轮新加的，容易误读。『未验证』：未运行多个无效文件的情形，结论来自读代码。〔类别：可读性，登记〕 | `raise ApprovalRefused("approval of %s refused: %s" % (event, "; ".join("%s: %s" % kv for kv in bad.items())))`；`print("%s: INVALID: %s" % (rel, x))` | 内层只用原始的 detail 文本；或只在 require 最终抛出时加前缀。

MINOR | /home/user/OpenMythos/metrix/e1-v1/src/metrix_e1v1/leakage.py:181、213、266（DEV 调用在 297） | counts_only 的默认值 False 是会输出内容的一侧。TEST 隔离依赖 run_test_part 是唯一传 True 的调用方。阶段 B 如果新增 TEST 调用方（例如第 10 步的驱动直接调用 _damage_checks、l6_part 或 l8_part）而漏传，examples 和 units_hit 会重新进入报告。按防范对象（按 RUNBOOK 操作的 Executor 不改代码），这条路径不可达。『未验证』〔类别：TEST 隔离（防范范围外的边缘情况），登记〕 | `def _damage_checks(r, data, d1_rows, d2_rows, name1, name2, counts_only=False):` | 把默认值改为 True，DEV 侧显式传 False；或在 _damage_checks 内按 general_test / d2_test 的文件名强制 counts_only。

MINOR | /home/user/OpenMythos/metrix/e1-v1/src/metrix_e1v1/leakage.py:343 | run_test_part 的 docstring 写“the L3a / L3b details name training-corpus strings only”，与实际不符：L3a 的 found 以 facts.jsonl 中 unread 的实体串和答案串为键，L3b 以 learned 的答案串为键，外加语料名（_fact_checks 258-261）。这些都不是 TEST 行，所以“报告不含 TEST 内容”的结论不受影响。〔类别：可读性，登记〕 | `out["L3a"] = (total, {"strings": len(unread), "corpora": sorted(corpora), "found": found})` | 改为“name V1 fact strings (facts.jsonl) and corpus names only”。

MINOR | /home/user/OpenMythos/metrix/e1-v1/tests/test_damage_data.py:163-186；tests/test_leakage.py | 新测试只覆盖 counts_only=True。没有测试断言 DEV 部分在有命中时仍输出 examples、units_hit、found：在 tests/ 下 Grep "examples|units_hit|found" 无匹配。t6:236-237 的 DEV 报告 cmp 只覆盖零命中的情形（这些列表全为空：t3_leakage.txt:108、113、148、152）。另外，这条测试测的是 leakage.run_test_part，却放在 test_damage_data.py 里。〔类别：测试覆盖，登记〕 | — | 在 test_leakage.py 的 L6、L8 植入测试中加一条断言：DEV detail 含 examples 和 units_hit；把新测试移到 test_leakage.py。

MINOR | /home/user/OpenMythos/metrix/e1-v1/reports/impl/a/t6_round2_fixes.txt:197、236 | DEV 报告 cmp 的参照文件 $S/leakage_report_round1.json 来历不明：它不是 t3 命令的输出（t3 写的是 $S/gen1/leakage_report.json，见 t3_leakage.txt:3、27），生成或复制它的步骤不在任何入库的原始输出中，文件本身也未入库。我读了这个临时文件，内容与 t3_leakage.txt:31-171 入库的 cat 输出逐行一致（这是读取比对，不是 cmp），所以结论成立，但证据链少一步。另外，第 197 行循环里的 `[ $n = leakage_report.json ] && continue` 永远不会触发：glob 只匹配 *.jsonl 和 candidates.json。〔类别：证据可追溯性，登记〕 | `$ cmp …/scratchpad/leakage_report_round1.json …/scratchpad/gen3/leakage_report.json` | 以后直接与 gen1/leakage_report.json 比对，或把复制命令也记进原始输出。

MINOR | /home/user/OpenMythos/metrix/e1-v1/src/metrix_e1v1/errors.py:5 | 模块 docstring 仍写“section 16 (approvals, ST16)”，但本模块已不再以 ST16 作为任何异常的停止条件码。〔类别：可读性，登记〕 | `section 16 (approvals, ST16); Implementation Task Order V1.0 section 12 (HALTED).` | 改为“section 16 (approvals; ApprovalRefused prevents ST16)”。

MINOR | /home/user/OpenMythos/metrix/e1-v1/src/metrix_e1v1/leakage.py:28；approvals.py:20 | 本轮改写的 docstring 行没有重新折行，明显长于同文件其它行（约 120 列）。〔类别：可读性，登记〕 | leakage.py:28 `accepts; its report holds counts only … verify_authorization() refuses every` | 重新折行。

MINOR | /home/user/OpenMythos/metrix/e1-v1/reports/DEFERRED_MINORS.md:5 | 本树的 DEFERRED_MINORS.md 还没有登记第 1 轮的 17 条 MINOR：来源记法只引到 tree-0e3dc49 与 tree-f395c47。Task Order 第 9 节没有规定必须在工作提交里登记，在报告提交中登记即可。这里只作提醒，不确定是否构成问题。〔类别：登记完整性，提醒〕 | 第 5 行来源记法只有 `reviews/tree-0e3dc49…`、`reviews/tree-f395c47…` | 在报告提交中登记第 1 轮的 17 条和本轮的 MINOR，并注明来源 reviews/tree-6f7972fd…/code-reviewer_round1.md 与本轮报告。

**三、BLOCKER**：没有。本轮改动不生成、不读取、不统计 V1 TEST。新测试只用人造行和 DEV 数据。t6 第 B 部分的 TEST 相关输出只有 parquet 文件尾行数与行首计数，与第 1 轮相同。provenance_check 在本轮树上重跑通过（/home/user/OpenMythos/metrix/e1-v1/reports/impl/a/provenance_check.txt:88 RESULT: PASS）。.claude/agents 两个文件本轮未改，frontmatter 一致（provenance_check.txt:68、74；reviews/tree-7c1b3441…/preflight_tools_check.txt）。

结论：PASS
