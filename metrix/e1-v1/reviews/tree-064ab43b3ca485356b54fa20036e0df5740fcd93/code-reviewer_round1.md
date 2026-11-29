# code-reviewer round 1, staged tree 064ab43b3ca485356b54fa20036e0df5740fcd93 (stage C, first work commit)
# raw transcript: code-reviewer_round1_transcript.jsonl; invocation text: code-reviewer_round1_prompt.txt
---
code-reviewer 审查报告：暂存树 064ab43b3ca485356b54fa20036e0df5740fcd93（阶段 C 第一个工作提交，第 1 轮）

依据：仓库中的 /home/user/OpenMythos/.claude/agents/code-reviewer.md（tools 行为 Read, Grep, Glob）、上述 diff、源码、冻结协议 /home/user/OpenMythos/metrix/e1-v1/METRIX_E1V1_PROTOCOL.md、/home/user/OpenMythos/metrix/e1-v1/tasks/IMPL_C_OWNER_MESSAGE.md。
我没有运行任何代码，只能读文件。标「已验证」的判断引用了已提交的原始输出 /home/user/OpenMythos/metrix/e1-v1/reports/impl/c/t3_wc1_pytest.txt 第 56–62 行（267 passed，exit=0）。其余判断都来自读代码，标「未验证」。

## 对六个指定问题的核对

**1. IB-24（裁决第 3 项）：如实执行，没有超出范围。**
- 会话期间不 fetch：
  - `testgate.verify` 带会话时只调用 `_check_session_checkout`，然后在标记提交上读记录与批准（testgate.py:282-290）。
  - `approvals.require` 收到 `at_commit` 时不调用 `fetch_remote_head`（approvals.py:231）。
  - `require_test_session`、`st10_check`、`claim_checkpoint` 都没有 fetch。
  - 用 Grep 查过：src 中 fetch 只出现在三处：testgate.py:160（`check_checkout`）、approvals.py:173（`fetch_remote_head`）、stops.py:233（只用于训练）。
- begin 与 finish 仍 fetch：
  - begin 多次经 `check_checkout` fetch；推送后用 `ls-remote` 核对远端分支头等于 HEAD（testgate.py:207-211）。
  - finish 在写结果之前经 `check_commit_preconditions` → `check_checkout` fetch，并要求 HEAD 等于 FETCH_HEAD（testgate.py:546-551）。
- 防范对象仍然守住：
  - 评测两次：由标记、`_LIVE` 与 `claim_checkpoint` 防止，这部分未改。
  - ST10 不成立时评测：`require_test_session` 仍在标记提交上调用 `st10_check`。
- 测试 `test_12_ib24` 在 t3_wc1_pytest.txt:61 中通过（已验证）。

**2. ST3（裁决第 7 项）：整句匹配正确，动作文字与裁决一致。**
- `ST3_STEP6` 对协议第 340 行整句匹配，第 1 组取出「停,不跑其余训练」。
- 断言这段文字的测试 `test_actions_come_from_the_frozen_protocols` 已通过（t3_wc1_pytest.txt:61，已验证）。
- 动作文字写明含 F 的种子 202、303 与 L、A、S、Y，与裁决第 7 项一致。

**3. IB-47（裁决第 8 项）：核对在写标记之前，按防范对象的范围不能绕过。**
- 顺序：`test_models` 的核对（testgate.py:435-438）在 begin 的 testgate.py:477 调用，早于 :478 的 `check_commit_preconditions` 和 :486-491 的写标记；测试断言拒绝后没有标记文件。
- 不能绕过：`require_test_session`（testgate.py:528-530）把实际载入模型的哈希与标记中 N 的哈希比对，于是 TEST 上的 N 必定等于已推送的 n_dev 记录中的 N（未验证）。

**4. 测试**
- 被 monkeypatch 的 `TG._git`、`AP._git` 正是生产代码 fetch 所走的函数。
- 另一个克隆推送一次，可以独立检出「会话中 fetch 并比较」的行为。
- 缺口：没有经由 `evaluate.evaluate_model` 测试，见下面第 1 条 MINOR。

**5. 数据隔离：本提交没有生成、读取或统计 TEST 的路径（未验证）。**
- termination 只读 ST10 记录与 data-auditor 计数文件中的哈希和计数。
- 测试只用临时仓库中的人造行。
- 当前状态下 TEST 路径的拒绝依赖「记录与批准未推送」，已没有 PENDING 的解释作为第一道拒绝。

**6. V1-I25 与解释登记**
- V1-I25 与 gate.py:270-279 一致：主比较族的每个种子 CI 和 seed-average CI 都用 `ci_primary`，其余比较用 `ci95`，X−N 的损伤一律 95%（未验证）。
- 没有发现须新登记的协议解释；V1-I1 的原文与新代码有出入，见下面第 6 条 MINOR。

## 问题清单

MINOR | /home/user/OpenMythos/metrix/e1-v1/tests/test_testgate.py:289-338 | IB-24 测试直接调用 `LK.verify_authorization(..., session=s)` 与 `TG.require_test_session`，没有经过生产调用方 `evaluate.evaluate_model(split="test")`；本提交恰好改了该调用方的一行。删掉 `session=` 时整套测试仍会通过，而每个模型的评测会重新 fetch，与裁决第 3 项不符（未验证） | evaluate.py:389 `LK.verify_authorization(t.get("authorization"), t["fz"], session=t.get("session"))`；测试中只有 `LK.verify_authorization(a, fzb, session=s)` 与 `TG.require_test_session(...)` | 在同一个 no-fetch 补丁下，在 CPU 上以正式模式调用 `EV.evaluate_model(..., split="test", test={... "session": s ...})`，断言它在 `require_gpu` 处拒绝，而不是 AssertionError。属于测试覆盖；后果只是会话中 fetch，不造成评测两次或 ST10 不成立时评测，在防范对象范围外，不属于须修复类别，登记即可。

MINOR | /home/user/OpenMythos/metrix/e1-v1/src/metrix_e1v1/stops.py:60-74 | 同一条冻结句子由两处各自整句匹配：数值部分一处用 `[0-9.]+`，另一处用 `NUM`，逻辑重复 | stops.py:60 `ST3_STEP6 = (r"6\. F 的种子 101 曲线...< [0-9.]+ 或 ...`；contract.py:409-410 `_fm(r"6\. F 的种子 101 曲线...< %s 或 ... → 停,不跑其余训练。.*" % (NUM, NUM), ...)` | 让 contract 的 `Gate0` 同时给出动作组，stops 直接引用。属于可读性，不属于须修复类别，登记。

MINOR | /home/user/OpenMythos/metrix/e1-v1/src/metrix_e1v1/stops.py:73-74 | 两个文字问题，都不改变判定（未验证）：(a) 英文释义「no further training, F seeds 202 and 303 and L, A, S, Y included」标作 protocol section 10 step 6 的内容，实际上是 Review Gate 裁决第 7 项的读法；(b) 动作串末尾附上已被取代的 Pilot 行「不跑 L、A、S、Y」，停止时操作者读到的文字前后不一 | `"%s (protocol section 10 step 6: no further training, F seeds 202 and 303 and L, A, S, Y included; " "E1-V1 section 13: %s; Pilot section 11 row: %s)"` | 出处改写为「Review Gate ruling on stage B item 7」；Pilot 行标明 superseded 或删去。属于协议一致性的措辞，不属于须修复类别，登记。

MINOR | /home/user/OpenMythos/metrix/e1-v1/src/metrix_e1v1/termination.py:56 | IB-56 只解决了「reads both files」一项。另外两项仍在：路径字面量与 `testgate.AUDITOR_COUNTS_REL` 重复；V1-I24 的 where 仍未列 termination | termination.py:56 `rel = FZ.V1_REL + "/audit/st10_test_counts.json"`；interpretations.py:162 `"where": "testgate.st10_record, testgate.AUDITOR_COUNTS_REL"` | 在共享模块（例如 record）定义一个常量，两处共用；在 IMPL_C 报告与 DEFERRED_MINORS 中写明 IB-56 部分关闭。不属于须修复类别。

MINOR | /home/user/OpenMythos/metrix/e1-v1/src/metrix_e1v1/termination.py:69-74 | 计数检查比 ST10 闸门宽：接受负整数（`testgate._count` 要求 ≥ 0），也不核对计数文件的 frozen_commit（`st10_check` 核对）（未验证） | `all(type(x) is int for x in v.values())`；testgate.py:106-107 `return type(v) is int and v >= 0` | 改用与闸门相同的判定（`_count`，并比对 frozen_commit）。这是自检的完整性，ST10 的判定在第 10 步已由闸门完成，不属于须修复类别。

MINOR | /home/user/OpenMythos/metrix/e1-v1/src/metrix_e1v1/interpretations.py:20-29 | 已接受的 V1-I1 原文写批准在「远端分支最新提交（检查时 git fetch）」上判定；`approvals.require(at_commit=...)` 在 TEST 会话中改为在标记提交上判定、不 fetch。行为本身由裁决第 3 项直接规定，不需要新的解释；但每份记录环境块中的 V1-I1 原文（`as_records()`）与代码不再完全一致 | V1-I1 `"is in the latest commit of the remote E1-V1 branch (git fetch at the time of the check)"`；approvals.py:231 `remote_commit = at_commit if at_commit is not None else fetch_remote_head(...)` | 在 IMPL_C_REPORT 写明 V1-I1 在第 11 步会话中的例外出自裁决第 3 项；是否修改 V1-I1 原文由 Review Gate 决定。属于协议一致性的文档层面，不改变判定，登记。

MINOR | /home/user/OpenMythos/metrix/e1-v1/src/metrix_e1v1/testgate.py:435-438 | IB-47 依赖 n_dev 记录顶层的 `state_sha256`。该字段不在 DATA_MANIFEST reported_values 中（n_dev_record.json 只要求 "summary, units"），所以 `record.result_record` 不会强制写入。若第二个工作提交的驱动漏写，拒绝要到第 11 步 begin 才出现，那时全部训练与 TEST 生成都已完成（未验证；驱动尚不存在） | `n_rec, _ = _pushed(fz, root, N_DEV_REL, "n_dev", tip)`、`if n_rec.get("state_sha256") != base_model_sha256:`；build_manifests.py:135 `"file": RES + "n_dev_record.json", "field": "summary, units"` | 第二个工作提交中，第 3 步写 n_dev 记录时要求 `state_sha256` 等于载入的 N，并补测试。本提交不须修复，作为跟踪项登记。

MINOR | /home/user/OpenMythos/metrix/e1-v1/src/metrix_e1v1/approvals.py:231 | `at_commit` 不做格式校验。若传入 "HEAD" 一类的 ref，「已推送」的判定会变成 HEAD 对 HEAD，恒为真。现在唯一的调用方传入 `session.marker_commit`，在防范对象范围外 | `remote_commit = at_commit if at_commit is not None else fetch_remote_head(root, branch, remote)` | 要求 `at_commit` 为 40 位十六进制提交号，否则拒绝。属于防御性检查，不属于须修复类别，登记。

MINOR | /home/user/OpenMythos/metrix/e1-v1/tests/test_testgate.py:45-57；/home/user/OpenMythos/metrix/e1-v1/tests/test_damage_data.py:89-103 | 当前状态的拒绝测试有三个弱点（未验证）：(a) 接受任一「TEST path refused」，包括 checkout 或 fetch 造成的 BLOCKED，没有钉住所称的拒绝原因「记录与批准未提交并推送」；(b) 以前这些路径先因 PENDING 拒绝，现在会对真实仓库的 origin 做一次真实的 `git fetch`（依赖网络，会写 FETCH_HEAD）；(c) `test_current_state_command_refuses` 在 t3 运行中实际是被 `code_commit` 以「uncommitted changes」拒绝的（t3_wc1_pytest.txt:14-22 显示 src 有暂存改动），与授权无关 | `pytest.raises((ImplementationFail, ProtocolStop), match="TEST path refused")` | 在 box 临时仓库（无记录）中断言具体原因「gate0_record.json is not committed」；真实仓库的测试只保留「不生成任何 TEST」这一断言。不属于须修复类别，登记。

MINOR | /home/user/OpenMythos/metrix/e1-v1/tests/test_damage_data.py:67-73 | 测试名与 docstring 称「every TEST path」「before anything else is checked」，实际只测了 `LK.verify_authorization` 一条路径；而且该函数会先检查授权类型与冻结提交，然后才查 PENDING | `LK.verify_authorization(auth, fz)` 是唯一的调用 | 对 `TG.authorize`、`TG.verify`、`TD.build_test_qa` 参数化，或改正测试名与 docstring。不属于须修复类别。

MINOR | /home/user/OpenMythos/metrix/e1-v1/tests/test_gate.py:107-111 | 第 110 行的守卫在这个 fixture 中走不到：所有状态都是 COMPARABLE，而 NOT_REACHED 条目没有 "secondary" 键，会先在第 109 行 KeyError。另外 V1-I25 的「every other comparison uses 95% CIs for both」中，`damage`（X−N）的每个种子与 seed-average 的 95% 没有断言 | `if v["status"] != ISO.NOT_REACHED:`；循环只遍历 `_gate_m(c)["comparisons"]` | 加一个 NOT_REACHED 用例（在读 "secondary" 之前判断状态），并对 `out["damage"]` 断言每个种子与 avg 都是 [2.5, 97.5]。属于测试覆盖，不属于须修复类别。

MINOR | /home/user/OpenMythos/metrix/e1-v1/src/metrix_e1v1/interpretations.py:172 | V1-I25 的 protocol 字段在 9.3 下引的是第 293 行（每个方法自身的损伤，95%）的措辞。更直接的依据是第 294 行「Δ损伤(L−F)、Δ损伤(A−F):seed-average 与每个种子,含 95% CI(主比较为 97.5%,见第 9.4 节)」 | `"9.3 (seed-average 与每个种子,含 95% CI)"` | 改引第 294 行的整句。只是出处措辞，不属于须修复类别。

MINOR | /home/user/OpenMythos/metrix/e1-v1/src/metrix_e1v1/stops.py:90-99 | IB-55 尚未完全落实：(a) 「ST3 之后不再启动任何训练」的强制执行与测试推迟到第二个工作提交（本提交只改了动作文字，`train.run_plan` 仍把 F-202、F-303、S、Y、L、A 排在之后）；(b) IB-55 中 ST13 的动作文字仍是「本次 Pilot 全部作废」，不在裁决第 7 项内 | train.py:80-81 `plan += [RunSpec("F", s) for s in seeds] + ...`；test_stops.py 断言 `startswith("IMPLEMENTATION_FAIL;本次 Pilot 全部作废 (E1-V1")` | 第二个工作提交的驱动须在 `STP.Stop("ST3")` 之后不再启动任何训练，并测试这一点；ST13 的措辞保持登记。本提交不须修复。

MINOR | /home/user/OpenMythos/metrix/e1-v1/tests/test_testgate.py:19 | 未使用的 import（在本提交之前就已存在），属于死代码 | `import shutil`，全文件没有别的引用 | 删除。不属于须修复类别。

MINOR | /home/user/OpenMythos/metrix/e1-v1/src/metrix_e1v1/testgate.py:276；/home/user/OpenMythos/metrix/e1-v1/src/metrix_e1v1/interpretations.py:8-9 | docstring 引用了尚不存在的文件 RUNBOOK_A100_V1.md 与 reports/impl/IMPL_C_REPORT.md。会话中不 fetch 的安全性依赖 RUNBOOK 的「标记提交到结果提交之间任何人不得推送」这一条 | `Nobody pushes to the branch between the marker commit and the result commit (RUNBOOK_A100_V1.md)` | 在 RUNBOOK 文档提交中逐字写入这一条，并由 code-reviewer 核对。不属于须修复类别。

本提交没有发现 BLOCKER，也没有属于须修复类别（协议一致性、数据、指标、门槛、可复现性、iso 匹配、损伤测量、TEST 隔离）的 MAJOR。

结论：PASS
