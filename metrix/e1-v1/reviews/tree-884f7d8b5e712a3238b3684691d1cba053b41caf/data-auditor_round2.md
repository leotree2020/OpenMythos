# data-auditor round 2 (last round), E1-V1 implementation stage B second work commit, staged tree 884f7d8b5e712a3238b3684691d1cba053b41caf
# extracted unchanged from data-auditor_round2_transcript.jsonl by metrix/e1-pilot/reports/round6/review_extract.py
---
# data-auditor 报告：E1-V1 IMPLEMENTATION 阶段 B，第二个工作提交，第 2 轮（最后一轮）

**结论**：5 个项目全部复算一致，没有 BLOCKER，结论为 PASS。另有 5 个 MINOR，都在防范对象范围之外或属于措辞问题，按 Task Order 第 9 节登记，不修。我的信任状态仍是「待验证」（metrix/CLAUDE.md 第 10 节），所以本 PASS 仅作参考。

**运行环境**：Claude Code 云端容器，主机名 `vm`，Linux x86_64，只有 CPU（`nvidia-smi` 不存在）。Python 3.13.18，解释器 `/tmp/claude-0/-home-user-OpenMythos/26fd8e8e-f54e-557c-abc3-b303a7010bfb/scratchpad/venv/bin/python`，用 `-I` 运行。

**审查对象**：HEAD `31e6595b1a47a1cf839db78990168cc427e0bd55`，`git write-tree` = `884f7d8b5e712a3238b3684691d1cba053b41caf`，与调用文字一致。

**定义与硬性限制的遵守情况**
- 先读了仓库中的 `.claude/agents/data-auditor.md`。它与已加载定义的 tools 行一致（`preflight_tools_check.txt`），以仓库文件为准。
- 脚本全部自写，只用标准库。没有 import、调用、复制或运行 Executor 的代码与测试。Executor 的文件只以 git blob 读取：源码与测试用 `ast` 解析或做文本检索，case 文件只求哈希。
- test_12 的期望值由我自写的小求值器计算，它只支持字面量、`%`、`|` 和推导式，不执行测试。
- 没有加载分词器，没有加载或构造任何模型。
- 没有生成、读取或统计任何 V1 的 TEST，本轮不做 TEST 计数。
- 唯一读到的 Pilot 结果是两份计数记录的顶层键名（`metrix/e1-pilot/results/st10_record.json` 与 `metrix/e1-pilot/audit/st10_l6_test_count.json`），用来核对 V1-I24 引用的先例，不含任何 TEST 行。
- 没有临时文件，所以 `audit/tmp_impl_b_w2r2/` 没有建立。

**脚本**（都在 `/home/user/OpenMythos/metrix/e1-v1/audit/` 下）：`ib_w2r2_lib.py`、`ib_w2r2_0_object.py`、`ib_w2r2_1_cases.py`、`ib_w2r2_2_exact.py`、`ib_w2r2_3_models.py`、`ib_w2r2_4_testpaths.py`、`ib_w2r2_5_v1i24.py`。

**完整 stdout**（都在 `/home/user/OpenMythos/metrix/e1-v1/audit/stdout/impl_b/` 下）：
- `ib_w2r2_0_object.txt`、`ib_w2r2_1_cases.txt`、`ib_w2r2_2_exact.txt`、`ib_w2r2_3_models.txt`、`ib_w2r2_4_testpaths.txt`、`ib_w2r2_5_v1i24.txt`
- `ib_w2r2_3_models_repeat.txt`：与上一份逐字节相同。
- `ib_w2r2_run_log.txt`：记录环境、各脚本退出码，以及脚本与 stdout 的 sha256。

**命令**（在 `/home/user/OpenMythos` 下运行）：
`$PY -I metrix/e1-v1/audit/ib_w2r2_<n>_<名>.py > metrix/e1-v1/audit/stdout/impl_b/ib_w2r2_<n>_<名>.txt 2>&1`

全部退出码为 0：
```
ib_w2r2_0_object exit 0
ib_w2r2_1_cases exit 0
ib_w2r2_2_exact exit 0
ib_w2r2_3_models exit 0
ib_w2r2_4_testpaths exit 0
ib_w2r2_5_v1i24 exit 0
ib_w2r2_3_models (repeat) exit 0
repeat of ib_w2r2_3: byte-identical stdout
auditor temp directory metrix/e1-v1/audit/tmp_impl_b_w2r2: not created (no temp file needed)
```

---

## 0. 审查对象核对（ib_w2r2_0_object.py）

```
HEAD 31e6595b1a47a1cf839db78990168cc427e0bd55 | branch metrix-e1-v1-protocol-v1 | git write-tree 884f7d8b5e712a3238b3684691d1cba053b41caf
tracked files whose working-tree bytes differ from the index: none
files compared: 44, identical: 44
review_fixes_round2.diff sha256 92e855233e4156760f20217daaf0980dc917c026f1dff0646a05fee8dafc9703, 206509 bytes; recomputed sha256 92e855233e4156760f20217daaf0980dc917c026f1dff0646a05fee8dafc9703, 206509 bytes
OK   review_fixes_round2.diff is byte-identical to the recomputed tree diff
paths changed between the round-1 and round-2 trees (14): PROVENANCE.md, b/provenance_diffs.txt, b/t7_round1_fixes.txt, gate.py, interpretations.py, iso.py, stops.py, termination.py, testgate.py, test_gate.py, test_iso.py, test_stops.py, test_termination.py, test_testgate.py
staged paths 34; paths in review_input_round2.diff 34
OK   METRIX_E1V1_PROTOCOL.md freeze = review tree = working tree = PROTOCOL_FROZEN df710d1c7ccf3acb   （其余 4 个 JSON 同样 OK）
t7 lists 43 .py files; review tree has 43 .py files under src/ and tests/; mismatches none; extra none
OK   every src / tests .py sha256 in t7 Part B (repeated) equals the review-tree blob
t7 Part B (repeated) summary line(s): ['263']
OK   t7 keeps the first Part B run (96 errors, no METRIX_INPUTS_DIR) unedited, as its note says (reported, not hidden)
checks: 18 OK, 0 FAIL
RESULT: PASS
```

**与 Executor 是否一致**：一致。
- 工作区与暂存区相同。`review_fixes_round2.diff` 与我重算的树差逐字节相同。
- t7 中「263 passed」那次运行的源码与测试，sha256 与审查树的 blob 逐一相同。
- t7 第一次 Part B 有 96 个 errors，原因是没有设 `METRIX_INPUTS_DIR`。这次运行原样保留在文件中，并加了说明，属于如实记录。

## 1. 第 1 轮项目 1–3 的输入未变（ib_w2r2_1_cases.py）

```
  gate_m_cases.json      round1 cb6ca3e09fa58f306a210dd866e21f5d5cf68ab4  round2 cb6ca3e09fa58f306a210dd866e21f5d5cf68ab4  sha256 67e3615b6a37553dd73179f2ae5ef7a922c25f21a39c6157331585b9b4983d94  235324 bytes
  st11_case.json         round1 8c969c853c7b886ab5b19f8111d132086aa3e4c8  round2 8c969c853c7b886ab5b19f8111d132086aa3e4c8  sha256 c7a4cad76ff29c703905e9404a646fd16f58d3b192ae7a6d4c400d5189095e3f  691 bytes
  reported_values.json   round1 51d3c7fb3eeeb989ea1db507fdd5ff5bd225ce8e  round2 51d3c7fb3eeeb989ea1db507fdd5ff5bd225ce8e  sha256 058640d1f48576b39e7beaa877dd45cd01b86ddabff14c062136ff0131153816  4990 bytes
OK   (each) same git blob id and mode in both trees / round-1 blob = round-2 blob = working tree bytes / equals both sha256 lines of t7 Part D
  cases2.py round1 32b21c795f5235607db0ee8ae338d30fa7d0b3b3 round2 32b21c795f5235607db0ee8ae338d30fa7d0b3b3
OK   round-1 lib read the case files as blobs of the round-1 tree 3b02b42fc769
OK   ib_w2_1_gate_m / ib_w2_2_st11 / ib_w2_3_reported stdout ends with RESULT: PASS, unchanged since the round-1 run log
OK   round-1 gate_m recomputation: 'mismatches: 0' / round-1 ST11: E equal / round-1 reported_values: every entry equal
OK   (5 frozen files) same blob in both trees
checks: 26 OK, 0 FAIL
RESULT: PASS
```

**与 Executor 是否一致**：一致。
- 三个文件、它们的生成器 `cases2.py`、五个冻结文件，在两棵树中的 blob 都相同。
- 第 1 轮我是按第 1 轮树的 blob 复算的，所以第 1 轮的复算结论适用于本轮：gate_m 0 处不一致，ST11 相同，reported_values 相同。
- 本轮 `gate_m` 新增的 match 守卫与 `_exact` 不改变这三个文件的内容。Executor 的 Part D 重跑结果逐字节相同；这一点我没有重跑，只核对了哈希。

## 2. TEST 匹配的精确性（ib_w2r2_2_exact.py）

```
exact: Acq_TEST(X) = 3/4, Acq_TEST(F) = 7/10, |diff| = 1/20, tau = 1/20 -> MATCHED
float arithmetic: |0.75 - 0.70| = 0.050000000000000044 (exactly 0.0500000000000000444089209850062616169452667236328125); float 0.05 = 0.05000000000000000277555756156289135105907917022705078125 -> MATCH_FAILED
Fraction of the floats: Fraction(0.75) - Fraction(0.7) = 225179981368525/4503599627370496 = 0.05000000000000004440892098501
OK   Fraction(float) inputs against Fraction("0.05") -> MATCH_FAILED
acq_test example: exact (1-w)*0.6 + w*0.8 = 7/10; with the float 0.6: 0.6999999999999999888977697537 (differs by 1/90071992547409920)
OK   against F = 0.75: exact acquisition MATCHED, float-derived acquisition MATCH_FAILED (a float flips the match)
    assert ISO.match_status(Fr('0.75'), Fr('0.70'), Fr('0.05')) == ISO.MATCHED
    assert Fr(0.75) - Fr(0.7) > Fr('0.05')
    with pytest.raises(TypeError, match='not exact'): |     ISO.match_status(0.75, Fr('0.70'), Fr('0.05'))
    with pytest.raises(TypeError, match='not exact'): |     ISO.acq_test(0.6, Fr('0.8'), Fr(1, 2))
OK   auditor = test: exact MATCHED (assert 1), float difference > tau (assert 2); a float would judge MATCH_FAILED
OK   _exact accepts only instances of (int, Fraction): ['int', 'Fraction']
OK   the type test is on the caller's original value v (not on its Fraction conversion)
   accepted by the (int, Fraction) test: float 0.75 False / float subclass False / str '0.75' False / Decimal('0.75') False / int 1 True / bool True True / Fraction('3/4') True / Fraction(0.7) (made from a float) True
OK   acq_test / match_status: first statement passes all parameters through _exact; afterwards only the exact names are used
OK   bracket, should_save go through _exact; w = (t - lo) / (hi - lo) (Fraction)
OK   freeze record JSON holds w as str and w_float as float: either one passed back to acq_test is refused by _exact
OK   test_match: ISO.acq_test(...); mean sum(vals, Fraction(0)) / len(vals); ISO.match_status(..., contract.dose.tau_test); no float()
OK   gate_m: raises unless match is given exactly on the primary split; reads only match[(x, t)]['status']
OK   contract.exact: a JSON float becomes Fraction(repr(x)); contract._dose: tau_test = exact(DOSE_SPACE iso.tau_test); own: Fraction(repr(0.05)) = 1/20
   call sites of acq_test / match_status / test_match in src: ['gate.py:306', 'gate.py:312']
OK   stats.fact_scores: Score(f) = Fraction(correct count, question count) of integer counts
OK   stats.acc: exact mean of the Scores (note: Fraction(scores[f]) also takes a float score without refusing it)
OK   evaluate.judge: correct is a bool (no float reaches Score)
checks: 45 OK, 0 FAIL
RESULT: PASS
```

**与 Executor 是否一致**：一致。
- **我的判定**：按精确有理数，0.75 与 0.70 之差恰为 1/20，规则是严格的 `>`，所以判 MATCHED。按 float 判会判为 MATCH_FAILED：IEEE 双精度与 `Fraction(float)` 两种算法都如此。这与测试的两条 assert 和两处 `TypeError` 期望一致。
- 测试中 `acq_test` 用例的 float 0.6 也会使边界处的判定翻转。
- **读码结论：现有代码中 float 进不了判定。** 路径是：`evaluate.judge` 的 bool → `stats.fact_scores` 的 `Fraction(整数, 整数)` → `stats.acc` → `gate.test_match` → `iso.acq_test` → 种子平均（Fraction）→ `iso.match_status`。
  - 其中 τ_TEST 为 `Fraction("0.05")`，w 来自 `bracket` 的 Fraction。
  - 冻结记录 JSON 中的 `"w"`（str）和 `"w_float"`（float）如果被传回，都会被 `_exact` 拒绝，属于失败即拒绝。
- **残余风险**（MINOR 3，属于阶段 C 才接上的路径）：
  - `_exact` 只按类型检查，`Fraction(0.7)` 这类由 float 构造的值能通过。
  - `stats.acc` 与 `seed_average` 用 `Fraction(scores[f])` 包装，遇到 float 分数不会拒绝。
  - `gate_m` 直接采信传入 `match` 的 status，不重算。
  - 目前 src 中没有任何地方调用 `test_match`，阶段 C 的驱动尚未写。

## 3. TEST 模型集合（ib_w2r2_3_models.py）

**我从协议原文推出的清单**：
- 依据：第 5 节「TEST 评测」行、第 10 节第 11 步、第 9.1 节 T1–T3、第 6.7 与 6.8 节、第 9.5 节、DATA_MANIFEST 中 TEST 的 reported_values 一项。
- N：qa、em、cb、d1、d2。
- F@d0（3 个种子；d0 = 11 遍，即剂量点 j = 7）、S、Y（各 3 个种子，训练到 d0）：qa、em。
- 选择冻结记录中的每个 checkpoint：qa、em、d1、d2。
- 同一个 checkpoint 只评一次：如果它同时是 F@d0 与括号端点，就是一个模型，parts 取并集。

```
  [5 table] | TEST 评测(第 10 节第 11 步) | TEST-QA(960 问 × 4)、EM(TEST-QA 的 960 问)、AllCorrect、FPR;N 另做 TRAIN 闭卷(T3);括号 checkpoint 与 N 另做 D1 TEST、D2 TEST(第 6.4 节) |
  [10 step 11] 11. 提交 TEST 标记 ...;对 N、F@d0、S、Y 与选择冻结记录中的全部 checkpoint 做 TEST 评测,只评一次;...
  DOSE_SPACE: ladder [1, 2, 3, 4, 6, 8, 11, 16, 23, 32], d0 11 passes = dose point j = 7, seeds [101, 202, 303], S passes 11, Y passes 11
  constants: {'FACT_PARTS': ('qa', 'em'), 'N_PARTS': ('qa', 'em', 'cb', 'd1', 'd2'), 'BRACKET_PARTS': ('qa', 'em', 'd1', 'd2')}
OK   N_PARTS / FACT_PARTS / BRACKET_PARTS = auditor's parts
OK   test_models: (12 structural checks: names, hashes from pushed run records, union, refusals)
OK   _run_checkpoint: reads results/runs/<run>.json / only as a committed and pushed record of kind run / 'pass' == k / exactly one 64-hex hash
OK   begin_test_evaluation: ST10 gate, then test_models, then the marker is written; takes base_model_sha256
OK   V1-I23 text: (8 statements match test_models); V1-I23 is PENDING
OK   iso.freeze_content: dose_index j (1-based); train.RunSpec.name '<method>-seed<seed>'; save_checkpoint 'pass': k; reported_values runs/<run>.json has 'checkpoints'
  -- test_12_st10_marker_and_evaluated_once
     auditor: 11 models ['F-seed101@7', 'F-seed202@7', 'F-seed303@7', 'L-seed101@3', 'N', 'S-seed101', 'S-seed202', 'S-seed303', 'Y-seed101', 'Y-seed202', 'Y-seed303']
OK   assert 1: the test's model set = auditor's set (11 names)
OK   assert 2: N has the base hash and N_PARTS = auditor's N parts
OK   assert 3a: L-seed101@3 parts ['qa', 'em', 'd1', 'd2'] = auditor's
OK   assert 3b: S-seed202 parts ['qa', 'em'] = auditor's
  -- test_12_test_models_union_and_duplicates
     auditor (bracket F-seed202@7 with the run record's hash _h(1)): 10 models; F-seed202@7 = ('0002', ['d1', 'd2', 'em', 'qa'])
OK   assert 1: F-seed202@7 = one model, run-record hash, parts = union = BRACKET_PARTS
OK   assert 2: 1 + 9 models (auditor: 10)
     auditor: bracket L-seed303@2 with _h(4) (= S-seed202's hash) -> one hash under two names (evaluated once)
     auditor: bracket F-seed202@7 with 'ef'*32 (run record says _h(1)) -> one checkpoint, two hashes
     docstring names 'a missing run record is refused'; a case in the body: False
     tests matching the refusal texts of _run_checkpoint ('no single checkpoint', 'is not committed' for runs/): 0
checks: 67 OK, 0 FAIL
RESULT: PASS
```

**与 Executor 是否一致**：一致。
- 我的清单与 `testgate.test_models` 的模型集合、命名和 parts 完全相同，与两个 test_12 测试的全部期望值也相同：11 个模型；并集情形 10 个；两种拒绝都成立。
- F@d0 的名字用 1 起的剂量点序号 7，与 `freeze_content` 的 `dose_index` 口径一致；`'pass' == 11` 与 `save_checkpoint` 记录的遍数一致。
- 差异只有一处：并集测试的 docstring 写了「a missing run record is refused」，但测试正文没有这个用例；`_run_checkpoint` 的两条拒绝路径也没有任何测试覆盖（MINOR 2）。

## 4. 本轮改动没有新增 TEST 路径（ib_w2r2_4_testpaths.py）

```
added lines: 185 in 11 files
  added lines with TEST names: 0
  added lines with TEST functions: 0
  added lines with I/O calls: 2
    testgate.py:402: rec, _ = _pushed(fz, root, rel, "run", tip)
    test_testgate.py:200: models = json.loads((root / TG.MARKER_REL).read_text(encoding="utf-8"))["models"]
OK   (each changed function: _run_checkpoint, test_models, begin_test_evaluation, termination.check, stops.action, gate_m, acq_test, match_status, _exact) no TEST generator / reader / scorer, no open() / json.load / parquet reader; no TEST file name
OK   termination.check new block: is_file() of results/st10_record.json and of audit/st10_test_counts.json only
OK   test_data.py / damage_data.py / leakage.py / evaluate.py / data.py / record.py / approvals.py / frozen.py unchanged
OK   testgate.authorize / verify / _records / st10_record / write_st10_record / st10_check / refuse_if_marker / require_test_session / claim_checkpoint / finish_test_evaluation / refuse_if_st10_record identical in both trees
OK   authorize: the PENDING check comes first
OK   begin_test_evaluation: marker/result check, authorization, approval, ST10, models, then the marker
  interpretations: 24 entries, PENDING 18: ['V1-I7', ..., 'V1-I23', 'V1-I24']
OK   no results/ in the review tree or the working tree; no approval of test_generation / test_evaluation; no audit/st10_test_counts.json
OK   test_testgate.FAKE (literal artificial TEST rows) identical in both trees
OK   tests/conftest.py, test_st12.py, test_leakage.py, test_damage_data.py, test_data_hashes.py unchanged
  per-file counts of TEST source names that changed: none
OK   test_testgate.records(): artificial run records; test_termination._tree(): artificial '{}' auditor file
checks: 62 OK, 0 FAIL
RESULT: PASS
```

**与 Executor 是否一致**：一致。
- 新增的读取只有两处：
  - 已推送的 `results/runs/<run>.json`：DEV 阶段的训练记录。
  - 临时仓库中的 TEST 标记：内容是模型名与哈希，不含 TEST 行。
- 第 1 轮审过的全部 TEST 路径都未改动，PENDING 拒绝仍然最先执行，当前有 18 条 PENDING。
- 测试仍只用人造的 TEST 行，没有打开任何 TEST 来源文件的内容。

## 5. termination.check 与 V1-I24（ib_w2r2_5_v1i24.py）

```
  reported_values: value 'TEST-part counts L3a, L3b, L4, L5, L6, L8 (Executor and data-auditor); TEST file sha256; exclusion counts of D1 / D2 TEST'; file 'metrix/e1-v1/results/st10_record.json'; field 'counts, files, exclusions'
OK   protocol 3: only L6, L8 TEST parts are computed by both Executor and data-auditor; the two must agree
OK   protocol 10 step 10: L6, L8 by both; the step's record is results/st10_record.json
  where    testgate.st10_record, testgate.AUDITOR_COUNTS_REL
  text     results/st10_record.json is written by the step 10 driver before the data-auditor counts, so its field counts holds the Executor's TEST-part counts; the data-auditor's L6 / L8 counts (D1, D2) are in its own committed file audit/st10_test_counts.json (as the Pilot's audit/st10_l6_test_count.json), which the ST10 gate reads and the TEST marker binds by sha256. The termination check reads both files (code-reviewer round 1 of the second work commit, MAJOR 3).
OK   V1-I24 is PENDING (for Review Gate); cites the reported_values wording it departs from
OK   claim 'its own committed file audit/st10_test_counts.json' / 'counts holds the Executor's TEST-part counts' / 'written by the step 10 driver' / 'which the ST10 gate reads' / 'the TEST marker binds by sha256'
  Pilot audit/st10_l6_test_count.json keys ['frozen_commit', 'general_test_sha256', 'kind', 'l6_test_count']; Pilot results/st10_record.json counts keys ['L3a', 'L3b', 'L4', 'L5', 'L6']
OK   claim 'as the Pilot's audit/st10_l6_test_count.json'
  calls on `aud` inside check(): ['aud.is_file', 'aud.relative_to']
OK   termination.check does not open or parse the auditor file: presence only (no kind / L6 / L8 / sha256 fields, not that it is committed)
OK   test: '{}' as the auditor file passes; removing it fails
OK   recorded (MINOR): 'reads both files' overstates termination.check, which only checks that the auditor file exists
OK   recorded (MINOR): V1-I24 'where' (testgate.st10_record, testgate.AUDITOR_COUNTS_REL) does not name termination.check
OK   reported_values names only results/st10_record.json; the second file is added by V1-I24 (PENDING), not by the manifest
checks: 23 OK, 0 FAIL
RESULT: PASS
```

**结论：V1-I24 对两者关系的表述基本如实。**
- **与 manifest 的关系**：reported_values 的字面意思是 `st10_record.json` 的 counts 同时含 Executor 与 data-auditor 的计数。代码不是这样：
  - `st10_record.json` 只含 Executor 的 L3a–L8 计数。
  - data-auditor 的 L6、L8（D1、D2）在另一个文件 `audit/st10_test_counts.json`。
  - 这与 manifest 字面不一致，但 V1-I24 明说了这一点，引用了 manifest 原文，并以 PENDING 交 Review Gate 裁决，所以不是隐瞒。
- data-auditor 只算 L6、L8，与协议第 3 节和第 10 节第 10 步一致。
- V1-I24 的其余各句都与代码相符：ST10 闸门读取该文件，标记按 sha256 绑定它，Pilot 有同样的先例。
- **不完全如实之处**：
  - 「The termination check reads both files」说过头了。`termination.check` 对 data-auditor 的文件只做 `is_file()`，不解析内容、不查字段、不查是否已提交；测试中写一个 `{}` 就能通过。
  - V1-I24 的 `where` 字段没有列出 `termination.check`。
- 调用文字里的说法（「在 results/st10_record.json 存在时要求该文件存在」）与代码一致。

**与 Executor 是否一致**：一致，差异只在上述措辞（MINOR 1）。真正校验 data-auditor 计数的是 TEST 评测前的 `st10_check`：要求文件已提交、计数为 {D1, D2} 整数、对应同一组 TEST 文件的 sha256，并与 Executor 的计数比较。

---

## 登记项（都是 MINOR，不是 BLOCKER）

1. **V1-I24 措辞说过头**：「The termination check reads both files」实际是对 `audit/st10_test_counts.json` 只查是否存在。`where` 字段也没有列出 `termination.check`。真正的校验在 `st10_check`，所以不越出防范对象。
2. **测试的 docstring 与正文不符**：`test_12_test_models_union_and_duplicates` 的 docstring 写了「a missing run record is refused」，正文没有这个用例。`_run_checkpoint` 的两条拒绝路径（找不到唯一的 pass k checkpoint；运行记录未提交或未推送）都没有测试覆盖。这两条路径失败时都会拒绝。
3. **阶段 C 的 float 残余风险**：
   - `_exact` 只按类型检查，由 float 构造的 Fraction 能通过。
   - `stats.acc` 与 `seed_average` 不拒绝 float 分数。
   - `gate_m` 采信传入 `match` 的 status。
   - 现有代码中没有 float 能进入判定。建议阶段 C 的驱动只把 `stats.acc(fact_scores(...))` 传给 `test_match`，并且只把 `test_match` 的输出传给 `gate_m`。
4. **N 的哈希未与已推送记录交叉核对**：标记中 N 的 `state_sha256` 是调用方传入的 `base_model_sha256`，`require_test_session` 只核对加载的模型等于这个值。这不涉及「评两次」或 ST10，在防范对象之外。
5. **并集表达式的可读性**：`test_models` 中的并集表达式 `[p for p in BRACKET_PARTS if p in set(BRACKET_PARTS) | set(...)]` 的结果恒等于 BRACKET_PARTS。对唯一可能的情形（F@d0 的 FACT_PARTS 是 BRACKET_PARTS 的子集）结果正确，只是可读性问题，属于 code-reviewer 的范围。

我第 1 轮的 5 个 MINOR 仍然成立：`test_data.py` 未改，bootstrap 的 `units` 未改，`audit/termination_check.*` 仍只查存在。

---

## 运行后的 `git status --short` 原始输出

另：`git write-tree` 仍为 `884f7d8b5e712a3238b3684691d1cba053b41caf`，`git diff --stat` 为空。新增的只有 `audit/ib_w2r2_*.py` 与 `audit/stdout/impl_b/ib_w2r2_*`；其余各项都是本轮开始前就已存在的。
```
M  metrix/e1-v1/reports/impl/PROVENANCE.md
A  metrix/e1-v1/reports/impl/b/cases2.py
A  metrix/e1-v1/reports/impl/b/cases2/gate_m_cases.json
A  metrix/e1-v1/reports/impl/b/cases2/reported_values.json
A  metrix/e1-v1/reports/impl/b/cases2/st11_case.json
A  metrix/e1-v1/reports/impl/b/provenance_check_w2.txt
M  metrix/e1-v1/reports/impl/b/provenance_diffs.txt
A  metrix/e1-v1/reports/impl/b/t5_pytest.txt
A  metrix/e1-v1/reports/impl/b/t6_commands.txt
A  metrix/e1-v1/reports/impl/b/t7_round1_fixes.txt
A  metrix/e1-v1/src/metrix_e1v1/compute.py
M  metrix/e1-v1/src/metrix_e1v1/contract.py
M  metrix/e1-v1/src/metrix_e1v1/damage_data.py
M  metrix/e1-v1/src/metrix_e1v1/errors.py
M  metrix/e1-v1/src/metrix_e1v1/evaluate.py
A  metrix/e1-v1/src/metrix_e1v1/gate.py
M  metrix/e1-v1/src/metrix_e1v1/interpretations.py
M  metrix/e1-v1/src/metrix_e1v1/iso.py
M  metrix/e1-v1/src/metrix_e1v1/leakage.py
A  metrix/e1-v1/src/metrix_e1v1/record.py
A  metrix/e1-v1/src/metrix_e1v1/stops.py
A  metrix/e1-v1/src/metrix_e1v1/termination.py
A  metrix/e1-v1/src/metrix_e1v1/test_data.py
A  metrix/e1-v1/src/metrix_e1v1/testgate.py
M  metrix/e1-v1/src/metrix_e1v1/train.py
M  metrix/e1-v1/tests/conftest.py
M  metrix/e1-v1/tests/test_damage_data.py
M  metrix/e1-v1/tests/test_evaluate.py
A  metrix/e1-v1/tests/test_gate.py
M  metrix/e1-v1/tests/test_iso.py
A  metrix/e1-v1/tests/test_stops.py
A  metrix/e1-v1/tests/test_termination.py
A  metrix/e1-v1/tests/test_testgate.py
M  metrix/e1-v1/tests/test_train.py
?? metrix/e1-v1/audit/ib_0_inputs.py
?? metrix/e1-v1/audit/ib_1_d2.py
?? metrix/e1-v1/audit/ib_2_iso.py
?? metrix/e1-v1/audit/ib_3_bootstrap.py
?? metrix/e1-v1/audit/ib_4_testpaths.py
?? metrix/e1-v1/audit/ib_lib.py
?? metrix/e1-v1/audit/ib_r2_0_object.py
?? metrix/e1-v1/audit/ib_r2_1_save67.py
?? metrix/e1-v1/audit/ib_r2_2_v1i17.py
?? metrix/e1-v1/audit/ib_r2_3_testpaths.py
?? metrix/e1-v1/audit/ib_r2_lib.py
?? metrix/e1-v1/audit/ib_w2_0_object.py
?? metrix/e1-v1/audit/ib_w2_1_gate_m.py
?? metrix/e1-v1/audit/ib_w2_2_st11.py
?? metrix/e1-v1/audit/ib_w2_3_reported.py
?? metrix/e1-v1/audit/ib_w2_4_testpaths.py
?? metrix/e1-v1/audit/ib_w2_lib.py
?? metrix/e1-v1/audit/ib_w2r2_0_object.py
?? metrix/e1-v1/audit/ib_w2r2_1_cases.py
?? metrix/e1-v1/audit/ib_w2r2_2_exact.py
?? metrix/e1-v1/audit/ib_w2r2_3_models.py
?? metrix/e1-v1/audit/ib_w2r2_4_testpaths.py
?? metrix/e1-v1/audit/ib_w2r2_5_v1i24.py
?? metrix/e1-v1/audit/ib_w2r2_lib.py
?? metrix/e1-v1/audit/stdout/impl_b/
?? metrix/e1-v1/reviews/tree-08ecca00538a53479dbb45f6418e7090d7718003/
?? metrix/e1-v1/reviews/tree-3b02b42fc769f4030a4b712c98052049cf60b60e/
?? metrix/e1-v1/reviews/tree-6e4ff30388060905943e23aec83fdcf0c6bceb16/
?? metrix/e1-v1/reviews/tree-884f7d8b5e712a3238b3684691d1cba053b41caf/
```

结论：PASS
