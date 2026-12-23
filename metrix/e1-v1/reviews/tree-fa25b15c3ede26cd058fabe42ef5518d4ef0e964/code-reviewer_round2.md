# code-reviewer round 2, staged tree fa25b15c3ede26cd058fabe42ef5518d4ef0e964 (stage C patch work commit; last round)
# raw report extracted unchanged by metrix/e1-pilot/reports/round6/review_extract.py from code-reviewer_round2_transcript.jsonl
---
code-reviewer 第 2 轮。审查对象：暂存树 fa25b15c3ede26cd058fabe42ef5518d4ef0e964（HEAD 5a6ac2b1）。我按仓库中的 /home/user/OpenMythos/.claude/agents/code-reviewer.md 执行，只用了 Read、Grep、Glob，没有运行任何命令。凡是靠读代码得出的判断都是『未验证』；引用仓库中已提交原始输出的判断视为已验证。

**结论**：没有 BLOCKER，也没有须修复的 MAJOR，共 8 条 MINOR。round 1 的两条 MAJOR 中，MAJOR 1 已修好；MAJOR 2 已按所述处理，留给 Review Gate 的读法问题仍然存在。

**依据**
- 审查目录下的 review_input_round2_vs_round1.diff：代码只改了 termination.py、interpretations.py 的文字、pipeline.py 的 docstring 和 tests/test_termination.py；另有 RUNBOOK 与 PROVENANCE 的修改。
- 工作区文件：termination.py、pipeline.py、errors.py、stops.py、train.py、test_data.py、interpretations.py、RUNBOOK_A100_V1.md。
- 指令文件：IMPL_C2_OWNER_MESSAGE.md 的裁决第 1–7 项；Task Order 第 3、9、11 节。

## 一、核对后成立的部分

**round 1 MAJOR 1：已修**
- termination.py:193-195 对每个不带停止码的停止加一条问题，结论因此为 FAIL。
- 新测试 test_termination.py:295-307 有两个参数化情形，都断言 `len(out["problems"]) == 1`。这说明 (a)(b) 都成立，唯一的问题就是新加的这一条。
- 测试运行结果：t4_pytest_r2.txt 第 36 行「310 passed」（已验证）。
- 带停止码的停止都能通过这项检查：ST6 由 train.py:55-60 的 NonFinite 带码 "ST6"；stops.py:81-210 的 ST1–ST19 都带码。
- 正常完成的运行不受影响：冒烟的 termination 自检为 PASS，early_stop 为 null（smoke_r2/smoke_report.json:873-886，已验证）。

**round 1 MAJOR 2：已按所述处理**
- `gone()`（termination.py:235-240）给每个 NOT_PRODUCED 项加了 step 与 reason 两个字段，命令行也打印 reason（:320-321）。
- 测试 :236-243 断言了第 6 步的 8 项，以及第 7、8、11 步各一例。
- RUNBOOK:246「一般规则」列出的先写步骤记录的停止与代码一致：ST1（pipeline.py:515-519）、ST11（:593-598）、ST2（:625-629）、ST14（:679-683）、ST4/ST5/ST19（:771-781）。
- 读法已在 RUNBOOK:281 写明交 Review Gate。

**文字修改：与代码一致**
- V1-I32、pipeline.py:36、:1074 中「ST12 of the frozen files, the inputs or the data directory」与 test_data.py:19-24 一致。
- V1-I32 写的「完成时提交失败会抛出（BLOCKED）」与 final_record（pipeline.py:957-964）以及 testgate.py:198/202/215 一致。

**RUNBOOK:183 的预计时长（未验证，RUNBOOK 已标「未实测」）**
- 最坏情形 96 = 90 + 6 正确。
- 按它自己给的每项时长（L 30 个 × 40–45 秒，完整 checkpoint 66 个 × 25–30 秒）算，合计 47.5–55.5 分钟，写成「约 50 分钟」没有问题。
- 租用 10.5 小时 × 2.14 美元 ≈ 22.47 美元，与表中 22.5 美元一致。

**证据链（round 1 MINOR 10，已验证）**
- provenance_check_r2.txt:6-7、t4_pytest_r2.txt:6-7、t5_smoke_r2.txt:6-7 的 `git write-tree` 都是 054ef07c，exit=0。
- tested_vs_reviewed_round2.txt:3-4：在 src、tests、run_v1.py、RUNBOOK、PROVENANCE 上 diff 为空；差异只在输出文件（:6-13）。
- provenance_diffs_r1.txt 的 blob 10cf552 等于 round 1 provenance_diffs.txt 的 blob（review_input_round2_vs_round1.diff:242、403）。
- 冒烟结果：t5_smoke_r2.txt:114-115 为 RESULT: PASS；:123 显示 `<work>` 中 TEST 文件数为 0。

**TEST 隔离**：round 2 没有改动任何 TEST 路径代码（pipeline 只改了 docstring），termination 只读已提交的记录。

**死代码**：没有新增。

## 二、问题清单

MINOR | /home/user/OpenMythos/metrix/e1-v1/src/metrix_e1v1/termination.py:20-22；/home/user/OpenMythos/metrix/e1-v1/src/metrix_e1v1/interpretations.py:287-289；/home/user/OpenMythos/metrix/e1-v1/RUNBOOK_A100_V1.md:281；/home/user/OpenMythos/metrix/e1-v1/tests/test_termination.py:299-301 | 代码把所有不带停止码的停止都判为 FAIL，但四处文字只举了「崩溃 / 不带码的拒绝 / 提交或推送失败」，而且四处的列举各不相同。漏掉了三类：一是 ImplementationFail（IMPLEMENTATION_FAIL，无码），例如重载后哈希不等（pipeline.py:577、648、742）、底座哈希不等（:449）、d0 点（:709）、种子（:870）、数据生成（协议 2.2/2.5/2.6）；二是 Halted（走崩溃路径）；三是防止 ST15 的拒绝（stops.py:237、240）。另外，这类 FAIL 补写数值也无法通过，按 ST17 就不得终止机器；文字写「由 Owner 决定」，而 metrix/CLAUDE.md 第 8 节规定协议未覆盖的情况交 Review Gate。类别：文字与代码一致（裁决第 1 项的精神），不属须修复类别，因为结果偏严。不确定之处：Review Gate 是否有意把以 IMPLEMENTATION_FAIL 结束、但没有 ST 码的运行排除在 PASS_EARLY_STOP 之外；裁决原文「因停止条件结束」支持现在的代码。 | `problems += [... for x in stops if not x["stop"].get("code")]`；`"A stop without a stop code (a crash, or a refusal without a code) is not a stop condition"` | 登记。在 IMPL_C2_REPORT 中列全不带码的停止类型，并请 Review Gate 确认范围与 ST17 下的处理。

MINOR | /home/user/OpenMythos/metrix/e1-v1/src/metrix_e1v1/interpretations.py:283-289（V1-I33，ACCEPTED_C）；/home/user/OpenMythos/metrix/e1-v1/RUNBOOK_A100_V1.md:281 | V1-I33 的状态是 ACCEPTED，但它现在含有裁决第 4 项原文没有的两层读法：停止所在步骤的项标为「部分执行」并列为 NOT_PRODUCED；不带码的停止判 FAIL。RUNBOOK 写明前者待 Review Gate 确认，V1-I33 没有写。类别：协议一致性（第 14 节的读法），已上交，不在本提交内修复：改成 PENDING 会使全部 TEST 路径拒绝（RUNBOOK:9）。不是实质问题的理由（读代码，未验证）：停止的命令没写出的值只存在于内存中，例如未完成训练的剂量点评测、预检计时、G0.8 的第二次评测（pipeline.py:445-476、541-600、734-781；train.py 不写任何旁路 JSON）。所以判 PASS_EARLY_STOP 不会丢失 `<work>` 中可补写的数值。 | `"(c) every other item is listed as NOT_PRODUCED ... whether its step is the stop step (partially executed ...)"` | 登记。由 Review Gate 在 IMPL_C2_REPORT 中确认；确认前在 V1-I33 的出处或报告中注明这部分文字尚待确认。

MINOR | /home/user/OpenMythos/metrix/e1-v1/RUNBOOK_A100_V1.md:246 | 「一般规则」两组列举都不完整。ST3 不在其中：第 6 步没有步骤记录，F-seed101 的 run 记录在 ST3 判定之前已提交（pipeline.py:719-723）。step_start 中的 ST12、ST13 与提交前提（:316-321）、第 5 步 margin 记录之后防止 ST15 的拒绝（:698-699）、重载时的 ImplementationFail（:648、742），都不是「训练或重载评测中途」，两组都没有覆盖。同一段「记录的提交或推送本身失败时，记录留在工作区，日志写明，报告 Owner」没有像 V1-I32 那样写明命令完成时会抛出（pipeline.py:961-964）。不属须修复类别。 | 「一步之中由该步的判定引起的停止(ST1、ST11、ST2、ST14、ST4、ST5、ST19)先写并提交该步的记录;该步记录写出之前、在训练或重载评测中途发生的停止(例如…)」 | 登记；下次修改 RUNBOOK 时补全。

MINOR | /home/user/OpenMythos/metrix/e1-v1/src/metrix_e1v1/termination.py:236-240 | test-evaluate 在写标记之前带码停止时（ST7 事前判断、ST9、begin 中的 ST10；pipeline.py:1407-1410，test_begun 为 False），第 11 步的 test_evaluation_result.json 与 test_details/ 被标为「the stop step (partially executed)」，可能被误读为 TEST 已部分评测。实验记录中的 test_begun 字段可以消除歧义。只影响标签，TEST 隔离不受影响；不属须修复类别。 | `"the stop step (partially executed): the stopped command wrote no such record" if at_stop else ...` | 登记；可在 reason 中区分「TEST 未开始」。

MINOR | /home/user/OpenMythos/metrix/e1-v1/RUNBOOK_A100_V1.md:284、289 | data-auditor 核对规格中 NOT_PRODUCED 的字段只有「文件、数值、停止的步骤、停止码」，没有「停止所在步骤还是未执行步骤」这一区分。自检现在打印这一项，两份清单无法逐项比对这个字段。不属须修复类别。 | `"not_produced": [<逐条:文件、数值、停止的步骤、停止码>]` | 登记；Review Gate 确认读法后同步。

MINOR | /home/user/OpenMythos/metrix/e1-v1/tests/test_termination.py:10-13、280-292、236-243 | 测试缺口，共三处：模块 docstring 没有写不带码停止判 FAIL 的情形；第 10 步测试没有断言 reason（st10_record.json 应为停止所在步骤）；第 6 步测试没有断言「(the record of steps 10-12)」一项的 reason（SECOND_RECORD_STEP 路径应为 "step 10 not executed"）。不属须修复类别。 | `why = {p["file"]: p["reason"] ...}` 只断言了 runs、gate0、test_details | 登记。

MINOR | /home/user/OpenMythos/metrix/e1-v1/src/metrix_e1v1/termination.py:191-197 | round 1 MINOR（早停边缘情形第 (3) 条）在本轮改变了表现，仍属防范对象范围外。Owner 决定重跑之后，仓库中旧的不带码停止记录会使以后完整的运行永远得到 FAIL；修改前得到的是 PASS_EARLY_STOP。不属须修复类别。 | `for x in stops if not x["stop"].get("code")`（遍历全部实验记录） | 登记，与 round 1 的同一条合并。

MINOR | /home/user/OpenMythos/metrix/e1-v1/RUNBOOK_A100_V1.md:281（新增）、:9 | round 1 MINOR 12 仍成立，而且本轮新增一处引用：reports/impl/IMPL_C2_REPORT.md 不在本树中（tree_round2.txt 没有该文件），要到报告提交才出现。不属须修复类别。 | 「交 Review Gate 确认(`reports/impl/IMPL_C2_REPORT.md`)」 | 登记；报告提交必须包含该文件与这一项。

## 三、round 1 其余结论
- **已修，核对属实**：MINOR 2、3、4、10。
- **仍然成立**：MINOR 1、5、6、7、8、9、11、12、13。这些属于登记事项（按所述登记在 DEFERRED_MINORS 第 8 节，本树中尚无第 8 节）。其中 7（步骤号写死）现在又被 `gone()` 与 SECOND_RECORD_STEP 使用；11、12 的变化见上面两条。round 1 MINOR 1（标记之后 test_details 不在 r.uncommitted 中，pipeline.py:1273-1278、1404）在本轮仍会使「标记之后的停止」因 (a) 判为 FAIL，结果偏严，不会错误放行。
- **round 1「核对后未发现问题」的部分仍成立**：本轮没有改动 pipeline 的代码，只改了 docstring。

结论：PASS
