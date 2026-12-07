## code-reviewer 第 1 轮：METRIX-E2B 解释裁决补丁，暂存树 604bb9a33a2531252cae117a5b95e19c8bc15d90，基准 45b50f6

结论：没有 BLOCKER，也没有 MAJOR；有 6 条 MINOR，都不需要在本补丁里修。相对 45b50f6 的改动只有 A 部分允许的三类：状态、裁决说明、随状态改变而更新的测试期望值。裁决与冻结协议不矛盾，不触发停点 1。

审查方式：只读，只用了 Read、Grep、Glob，没有运行任何命令，没有读取任何 TEST 数据。仓库 `.claude/agents/code-reviewer.md:4` 的 tools 行是 `Read, Grep, Glob`，与本会话加载的定义一致。

关于证据的说明：`reports/ruling/` 下的输出在被审查的树里是暂存状态，还没有提交。`step0_tools.txt:17-24` 显示，这些证据记下的树 9d3c1af 与被审查的树在 src、tests、run_e2b.py 上的子树哈希相同。下文凡引用这些输出的判断，都写明了文件与行号；凡只凭读代码得出的运行时结论，都标了『未验证』。

### (1) 逐个 hunk 的分类（行号按被审查的树）

`src/metrix_e2b/interpretations.py`，共 7 个 hunk：
- **H1 `@@ -32,6 +32,12 @@`，第 35-40 行**：模块 docstring 新增一段，记下 2026-12-08 JST 的裁决、Review Gate、出处文件、A1、A2。属于「裁决说明」。
- **H2 `@@ -301,8 +307,29 @@`，第 310-330 行与第 332 行**：
  - 第 310-330 行新增 `ACCEPTED_E2B`（状态）、`E2B_RULING_SOURCE`（出处）、`E2B_I2_IM4_NOTE`（IM-4 的理由）和 `_ruling_e2b()`（生成裁决记录）。属于「状态与裁决说明」的载体。
  - 第 332 行：E2B-I1 的 status 与 ruling。
- **H3–H7**：分别是第 346、354、369、381、392 行，即 E2B-I2 到 E2B-I6 首行的 status 与 ruling，其中 E2B-I2 带 note。属于「状态与裁决说明」。

`tests/test_testgate.py`，共 2 个 hunk：
- **H1 `@@ -2,11 +2,12 @@`，第 5-10 行**：模块 docstring。只有括号里的状态改了（「E2B-I1 to E2B-I6 PENDING_REVIEW_GATE: pending() is non-empty」改为「ruled ACCEPTED by Review Gate on 2026-12-08: pending() is empty」），其余文字逐词相同，只是重新折行。属于随状态改变的说明文字。
- **H2 `@@ -70,16 +71,14 @@`**：
  - 删除旧第 73 行的常量 `PENDING_E2B`（它唯一的使用者就是这个测试，Grep 没有找到别的引用）；
  - 第 75-78 行是该测试的 docstring；
  - 第 79-81 行是期望值，逐处列在 (3)。
  - 属于「测试期望值」。

没有任何不属于这三类的改动。依据：
- `review_input_code.diff` 的全文；
- `step0_tools.txt:10-13`：只有两个文件，+46 −20；
- `step0_tools.txt:14-15`：metrix/e2b 以外没有改动；
- `review_input_other.txt:2-14`：src、run_e2b.py、tests 之外只改了 SUBMISSION_NOTE.md 和 make_submission_note.py 的说明文字，另外新增了证据文件。

### (2) 解释条目

- **E2B-I1 到 E2B-I6 的 protocol、text、reason、where 与 45b50f6 逐字相同。**
  - 我直接读了 diff：每条只有首行被替换，where 字符串原样保留；第 354-355、381-382 行的续行没有改动。
  - `reports/ruling/entry_fields.txt:22-27` 也显示 unchanged 为 id、protocol、reason、text、where。
  - 我看过 `entry_fields.py` 的逻辑：用 ast 按字段比较，隐式拼接的字符串会合并成一个 Constant，所以比较是正确的。
- **status 与 ruling 和 A 部分一致。**
  - status 为 `ACCEPTED（Review Gate 2026-12-08）`（第 312 行）。
  - ruling 为 `{"time": "2026-12-08 JST", "by": "Review Gate (approved by the Owner)", "source": "metrix/e2b/tasks/E2B_IMPL_RULING_OWNER_MESSAGE.md", "item": "part A item 1"}`（第 324-325 行）。
  - E2B-I2 另带 `note=E2B_I2_IM4_NOTE`（第 346 行）。出处文件已在 HEAD 中（`review_input_other.txt` 中它相对 HEAD 没有出现、相对 45b50f6 为 A）。
- **E2B-I2 的裁决说明忠实记下了 A 部分第 2 项**（第 315-318 行）。「不加，不改代码」，以及「两组各 240 问句、一组 240 问句、SB2 约 1.97、超过 6 只可能来自故障、ST11 用两种检查各自的实测值」都有，是英文的忠实转述，不是原文逐字。关于 1.97 这个数的性质，见 MINOR-4。
- **v1、v1b、E2 的各条以及两张适用性表都没有变化。**
  - diff 在第 44-308 行之间只有上下文行。
  - `interpretations_v1b.py` 不在 diff 里，func_identity 两次都是 SAME（`reports/ruling/func_identity_stdout.txt:282-285`）。
  - `entry_fields.txt:7-20` 显示 E2-I1 到 E2-I13 全部字段都没变。
  - `entry_fields.py` 本身没有比较 `E2_APPLICABILITY` 和 `_E2B_OVERRIDES`，这一点由 diff 覆盖。
- **pending() 为空。** `ruling_pytest.txt:63` 中 `test_current_state_refuses_every_test_path` 为 PASSED，该测试在 `tests/test_testgate.py:79-80` 断言 `INT.pending() == []` 且 `INT.pending_problem() is None`。
  - `pending` 与 `pending_problem` 的函数体（第 429-438 行）没有改，两次 func_identity 都是 SAME（`reports/impl/func_identity_stdout.txt:277-278`；`reports/ruling/func_identity_stdout.txt:277-278`）。

### (3) 测试期望值的改动（逐处）

1. `tests/test_testgate.py:79`：`assert INT.pending() == []`，原为 `== PENDING_E2B`。
2. `tests/test_testgate.py:80`：`assert INT.pending_problem() is None`，原为与 "interpretations not yet ruled by Review Gate: …" 相等。
3. `tests/test_testgate.py:81`：`pend = "TEST path refused: "`，原为 `"TEST path refused: interpretations not yet ruled by Review Gate: E2B-I1, "`。第 82-88 行三处 `pytest.raises(ProtocolStop, match=pend)` 使用这个值。
4. 删除旧第 73 行的 `PENDING_E2B`。
5. 说明文字：第 5-10 行与第 75-78 行。

以下没有改动：
- 第 82-90 行的四个 raises：异常类与被调用的函数都没变；
- `test_current_state_commands_refuse_and_write_nothing`（第 93-111 行）；
- box fixture 第 138 行的 monkeypatch。它现在是无操作，但仍让 box 测试不依赖今后可能出现的 PENDING 条目，保留是合适的。

测试没有删减：
- 测试数 70 → 70（`reports/impl/wc1_pytest.txt:21,152`；`reports/ruling/ruling_pytest.txt:24,155`）；
- test_testgate 的测试 ID 逐个相同（`wc1_pytest.txt:60-87` 对 `ruling_pytest.txt:63-90`）。

新的 match 与 E2 上一次裁决补丁的做法相同（`metrix/e2/tests/test_testgate.py:77-84`）。我核对了 `testgate.py:95-100`：`authorize` 与 `verify` 的所有拒绝都经过 `_refuse` 或 `_blocked`，消息里都带 "TEST path refused: "；ImplementationFail 是 ProtocolStop 的子类（`errors.py:64`）。所以期望值是正确的。

### (4) TEST 路径没有放宽

- testgate.py、test_data.py、leakage.py、pipeline.py、termination.py 都不在 diff 里（`step0_tools.txt:10-13`；`ruling_pytest.txt:11-14`）。func_identity 两次对这些函数给出相同的状态，例如 `testgate.authorize` 与 `verify` 都是 SAME：`reports/impl/func_identity_stdout.txt:726-727`，`reports/ruling/func_identity_stdout.txt:727-728`。
- `pending_problem()` 的调用者没有变：`testgate.py:259`（authorize）、`testgate.py:276`（verify）、`leakage.py:350`（verify_authorization），以及测试中 `tests/test_testgate.py:138` 的 monkeypatch。
- PENDING 不再拒绝之后，其余防线照旧：
  - `check_checkout`（`testgate.py:145-164`）；
  - `_records` 遇到 NotCommitted 时 `_refuse`（`testgate.py:236-251`）；
  - `require_test_inputs`；
  - `AP.require`；
  - test_data 的检查顺序是 code_commit → check_commit_preconditions → refuse_if_st10_record → authorize（`test_data.py:162-171`）；
  - pipeline.test_evaluate 的检查顺序是 code_commit → start_checks → refuse_if_test_evaluated → authorize（`pipeline.py:2201-2204`）。
- 冒烟中的拒绝原因：`reports/ruling/smoke/smoke_report.json:42-44` 记下 authorization 被拒，原因是 "TEST path refused: metrix/e2b/results/selection_freeze_record.json is not committed at HEAD …"。

### (5) IM-4

- 没有加断言：在 src、tests、run_e2b.py 中搜索 t_coarse 的比较式，只在 `interpretations.py:39` 和 `interpretations.py:315` 的说明文字中出现。
- `pipeline.Run.stage_seconds`（`pipeline.py:569-587`，含第 579-582 行的 `(spec.steps + 1) * p["t_fine"]`）不在 diff 里。
- `compute.st11_estimate`（`compute.py:178-199`）不在 diff 里。

### (6) 裁决与冻结协议不矛盾

- 协议第 13 节 U1（`METRIX_E2B_PROTOCOL.md:392`）本身就把「第 6 步粗检、第 7 步起逐步检查」写成「更小」，也就是协议的上限已经含有 t_coarse ≤ 6 × t_fine 这一前提。协议没有任何条文要求加这个断言。
- ST11 按两种检查各自取实测的较大值（`METRIX_E2B_PROTOCOL.md:330`）。
- 被接受的六条与协议对得上：
  - E2B-I2 对 :392；
  - E2B-I4 对第 8 节与 :364；
  - E2B-I5 对 :240 与 :411；
  - E2B-I6 对 :330。
- 裁决没有改动任何数值、arm、指标、门槛或步骤。
- 五个冻结文件的 sha256（`step0_tools.txt:59-63`）与 `PROTOCOL_FROZEN:27-31` 一致。

### 问题清单

严重度 | 文件:行号 | 问题 | 证据 | 建议

MINOR-1 | metrix/e2b/src/metrix_e2b/interpretations.py:36 | docstring 写的「(E2B_RULING: the status, …)」所指的名字不存在。实际的名字是 ACCEPTED_E2B、E2B_RULING_SOURCE、_ruling_e2b。这是沿用 E2 段第 16 行「E2_RULING」的写法 | `approved by the Owner (E2B_RULING: the status, the time of` | A 部分第 4 项限定了改动范围，本补丁不改，只登记

MINOR-2 | metrix/e2b/tests/test_testgate.py:81 | 变量名 `pend` 是旧状态留下的，现在存的是通用的拒绝前缀，读起来容易误解。E2 的同一个测试直接把字符串写在调用里 | `pend = "TEST path refused: "` | 本补丁不改，只登记

MINOR-3 | metrix/e2b/tests/test_testgate.py:82-88；metrix/e2b/src/metrix_e2b/testgate.py:86-87,157 | PENDING 不再先行拒绝之后，这个 current-state 测试在真实仓库里最多会做 3 次真实的 `git fetch`（authorize、verify_authorization→verify、verify）：会写 FETCH_HEAD，依赖网络。`_git` 没有设超时，在网络受限的环境里可能挂起（『未验证』）。docstring 第 9-10 行已经写明「the authorization fetches the remote branch」 | `f = _git(root, "fetch", "-q", "--no-tags", REMOTE, ...)`；`subprocess.run([...], capture_output=True, text=True, check=False)` | 这是状态改变带来的必然结果，与 E2 的先例一致。本补丁不改，只登记

MINOR-4 | metrix/e2b/src/metrix_e2b/interpretations.py:317 | 裁决理由称「SB2 实测比值约 1.97」，但按协议这是推算值：协议 :410 把 P1 下的粗检 15.93 秒标为「推算，依据为 SB2 的实测，不是 P1 本身的实测」，15.93/8.08 ≈ 1.97。SB2 直接测到的比值是 15.67/8.08 ≈ 1.94（480 问交错成批），按协议常数是 16.43/8.08 ≈ 2.03。这不影响结论（都远小于 6），代码也忠实记下了裁决原意 | `"the ratio measured in SB2 is about 1.97"` | Executor 不应改写 Review Gate 的裁决文字。按 metrix/CLAUDE.md 第 12 节第 6 条（写明依据是实测还是推算），把这一点报告给 Review Gate

MINOR-5 | metrix/e2b/src/metrix_e2b/interpretations.py:354-355,381-382 | 首行插入 ruling 之后，where 的续行与开头的字符串不再对齐。只影响观感，语义不变 | `"where": "train.CheckSchedule, ... ", ⏎ "pipeline.end_check_of, ..."` | 保持不变可以让 diff 最小，只登记

MINOR-6 | metrix/e2b/reports/ruling/smoke/smoke_report.json:65,90；ruling_pytest.txt:64 | 证据还缺一项：在已提交的代码上、pending() 为空时，两条 TEST 命令作为子进程的拒绝路径还没有实测。冒烟与 pytest 里的两条命令都因为 interpretations.py 处于暂存状态，在 code_commit 就被拒绝了。按代码静态分析，它们会在 authorize 处以 stop=None 拒绝，不写任何东西（『未验证』） | `"reason": "IMPLEMENTATION_FAIL: uncommitted changes in the code ("` | 由 B 部分第 2 项在提交之后补上，并把拒绝原因的原文写进报告

结论：PASS