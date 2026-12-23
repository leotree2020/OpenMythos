# data-auditor round 1, E1-V1 implementation stage B second work commit, staged tree 3b02b42fc769f4030a4b712c98052049cf60b60e
# extracted unchanged from data-auditor_round1_transcript.jsonl by metrix/e1-pilot/reports/round6/review_extract.py
---
# data-auditor 报告：E1-V1 IMPLEMENTATION 阶段 B，第二个工作提交，第 1 轮

**运行环境**：Claude Code 云端容器，主机名 `vm`，Linux x86_64，只有 CPU（`nvidia-smi` 不存在）。Python 3.13.18，用 `-I` 运行，解释器为 `/tmp/claude-0/-home-user-OpenMythos/26fd8e8e-f54e-557c-abc3-b303a7010bfb/scratchpad/venv/bin/python`。

**审查对象**：HEAD `31e6595b1a47a1cf839db78990168cc427e0bd55`，`git write-tree` = `3b02b42fc769f4030a4b712c98052049cf60b60e`，与调用文字一致。

**定义与硬性限制的遵守情况**：
- 先读了仓库中的 `.claude/agents/data-auditor.md`，以它为准。
- 脚本全部是自写的，只用标准库。没有 import 或调用 Executor 的代码，也没有运行 Executor 的代码或测试。Executor 的文件只以 git blob 的形式读取：case 文件用 json 解析，源码用 `ast` 解析，或做文本检索。
- 没有加载分词器，也没有加载或构造任何模型。
- 没有生成、读取或统计任何 V1 的 TEST，本轮不做 TEST 计数。
- 没有临时文件，所以 `audit/tmp_impl_b_w2/` 没有建立。
- 本次信任状态仍是「待验证」（`metrix/CLAUDE.md` 第 10 节），所以本 PASS 仅作参考。

**脚本**（都在 `/home/user/OpenMythos/metrix/e1-v1/audit/` 下）：
- `ib_w2_lib.py`
- `ib_w2_0_object.py`
- `ib_w2_1_gate_m.py`
- `ib_w2_2_st11.py`
- `ib_w2_3_reported.py`
- `ib_w2_4_testpaths.py`

**完整 stdout**（都在 `/home/user/OpenMythos/metrix/e1-v1/audit/stdout/impl_b/` 下）：
- `ib_w2_0_object.txt`
- `ib_w2_1_gate_m.txt`
- `ib_w2_1_gate_m_repeat.txt`：与上一份逐字节相同，说明 bootstrap 可复现。
- `ib_w2_2_st11.txt`
- `ib_w2_3_reported.txt`
- `ib_w2_4_testpaths.txt`
- `ib_w2_run_log.txt`：记录各脚本的退出码，以及脚本与 stdout 的 sha256。

**命令**（在 `/home/user/OpenMythos` 下运行）：
`$PY -I metrix/e1-v1/audit/ib_w2_<n>_*.py > metrix/e1-v1/audit/stdout/impl_b/ib_w2_<n>_*.txt 2>&1`

全部退出码为 0：
```
ib_w2_0_object exit 0
ib_w2_1_gate_m exit 0
ib_w2_2_st11 exit 0
ib_w2_3_reported exit 0
ib_w2_4_testpaths exit 0
ib_w2_1_gate_m (repeat) exit 0
repeat of ib_w2_1: byte-identical stdout
```

---

## 0. 审查对象核对（ib_w2_0_object.py）

原始输出摘录：
```
HEAD 31e6595b1a47a1cf839db78990168cc427e0bd55 | branch metrix-e1-v1-protocol-v1 | git write-tree 3b02b42fc769f4030a4b712c98052049cf60b60e
files compared: 44, identical: 44
OK   every case / src / test file in the working tree equals its review-tree blob
OK   METRIX_E1V1_PROTOCOL.md: freeze = review tree = working tree = PROTOCOL_FROZEN sha256   (另 4 个 JSON 同样 OK)
staged paths 31; paths in review_input_round1.diff 31
OK   review_input_round1.diff lists exactly the staged paths
checks: 11 OK, 0 FAIL
RESULT: PASS
```
- **与 Executor 是否一致**：一致。

## 1. Gate M 与结论词（ib_w2_1_gate_m.py）

**实现方式**：自己从协议原文和冻结的 JSON 读出各项规则与常数，输入只用 `gate_m_cases.json` 的 "inputs"。
- **常数来源**：t、τ_DEV、τ_TEST、种子、领域、B、BOOTSTRAP_SEED 都来自冻结的 JSON 与协议文本。
- **iso 夹逼与 w**（第 6.4 节）：用精确的 Fraction 计算。
- **逐单位插值**：`float(1 − w)·v_lo + float(w)·v_hi`（V1-I9）。
- **bootstrap**：
  - purpose 为 `<X>-N` 或 `<X>-F:TEST:<指标>:<t>:<seed|avg>`。
  - D1 在领域内重抽，按 books、c4、fineweb、wikitext 的顺序，只取该指标用到的领域；D2 不分层。
  - 百分位按 B11 线性插值。
  - 主比较族 TEST/0.80/D1-diff 用 1.25 与 98.75 百分位，其余用 2.5 与 97.5。
- **seed-average**：先在每个单位上对 3 个种子取平均，再 bootstrap。
- **seed_spread**：3 个种子点估计的最小值、最大值与样本标准差。
- **TEST 匹配**（第 6.5 节）：Acq_TEST 用精确值，与 F 之差 > 1/20 即 MATCH_FAILED。
- **结论词**（第 9.4 节）：只给 D1-all、D1-diff、D1-same、D2 的方法间比较；逐领域指标与每个方法自身的损伤不给词。
- **最终状态**（第 9.7 节）：Gate 0、T1–T3、Gate D 都取 PASS。

原始输出摘录：
```
  F t=0.80 COMPARABLE  101: j*=3 [3/4, 17/20] w=1/2; 202: j*=3 [181/240, 41/48] w=11/24; 303: j*=3 [91/120, 103/120] w=5/12
  A t=0.90 NOT_REACHED 101: NOT_REACHED (never crossed); ...
  L:0.80 Acq_TEST 4/5 status MATCHED
  L-F:TEST:D1-diff:0.80      COMPARABLE PRIM  word superior      avg -0.065708902731481 [-0.073467135428819, -0.057473346317708] seeds ['-0.063420', '-0.079502', '-0.054204']
  A-F:TEST:D1-diff:0.80      COMPARABLE PRIM  word superior      avg -0.217090809722222 [-0.225384682874091, -0.208541291559193] seeds ['-0.213439', '-0.231875', '-0.205959']
  L-F:TEST:D2:0.70           COMPARABLE sec   word inconclusive  ...
word counts (auditor, comparable comparisons): {'superior': 17, 'inconclusive': 1, None: 15, 'non-inferior': 2}
auditor final: {'final_status': 'PASS', 'words': {'L-F:TEST:D1-diff:0.80': 'superior', 'A-F:TEST:D1-diff:0.80': 'superior'}}
Executor final: {'final_status': 'PASS', 'words': {'L-F:TEST:D1-diff:0.80': 'superior', 'A-F:TEST:D1-diff:0.80': 'superior'}}
compared: 1720 exact (fractions, statuses, words, purposes, percentile pairs, keys) and 1385 floats (|diff| <= 1e-12)
largest absolute float difference (point / ci_low / ci_high): 1.110e-16
mismatches: 0
OK   auditor = Executor on points, match, damage, comparisons and final
OK   primary with 95% percentiles: ci_low -0.072461130071759 vs Executor -0.073467135428819
OK   resampling not within domains: ...   OK   D1-all domains instead of D1-diff: ...   OK   purpose with DEV instead of TEST: ...
OK   nearest dose point instead of interpolation (seed 101): point -0.092026150000000 vs -0.063420393333333
OK   word rule on 4536 grid cases: exclusive, exhaustive, literal 9.4 reading
checks: 22 OK, 0 FAIL
RESULT: PASS
```
- **与 Executor 是否一致**：一致。points、match、damage（63 项）、comparisons（42 项）与 final 的 1720 个精确项与 1385 个浮点值全部相同，浮点最大绝对差为 1.1e-16。
- **负对照**：5 个故意写错的变体都与 Executor 的值不同（差 > 1e-12），说明这项比对能检出这类错误。
- **case 未覆盖的路径**：这份 case 的 TEST 准确率等于 DEV 学习量，所以 MATCH_FAILED、D2_NOT_QUALIFIED、因 τ_DEV 判为 NOT_REACHED、最终状态为 NOT_REACHED 或 MATCH_FAILED 这几条路径都没有被走到，无法与 Executor 的值复算比对。
  - 我读了 `gate.py` 的 `gate_m`、`word`、`test_match`、`final_status`，逻辑与协议第 6.5、9.4、9.7 节一致：判定顺序是 NOT_REACHED 优先于 MATCH_FAILED；MATCH_FAILED 和 D2_NOT_QUALIFIED 都不给词，但数值照算。
  - `tests/test_gate.py` 中有对应的用例（只读，未运行）。
  - 我自己另算的情景：L 的 TEST 准确率两端各降 1/10 时，差为 1/10，判 MATCH_FAILED；降 1/20 时差恰为 1/20，判 MATCHED（规则是严格的 `>`）。

## 2. ST11（ib_w2_2_st11.py）

**做法**：从冻结协议中以 `E = [` 开头的唯一一行解析出 11 项常数，用 Fraction 精确计算。H 来自 DOSE_SPACE 的 `gpu_hours_limit` 与协议第 12 节，0.875 来自协议中「E > 0.875 × H → ST11」一句。

原始输出摘录：
```
  46 × 1.26·t_ev         -> 1449/25 x t_ev
  9 × 0.53·t_ev          -> 477/100 x t_ev
OK   protocol 12 explains 26, 3 x 960, 3150, 107, 45, 61, 46, 9
bound = 7/8 x 9 = 63/8 hours
auditor: E = 46829/2 / 3600 = 46829/7200 h = 6.504027777777778 h; bound 7.875000000000000 h; E > bound: False
Executor: E = 6.504027777777778 h; bound 7.875000000000000 h; exceeds False
OK   term t_ev      coef 477/100 (Executor 4.77, |d| 0.0e+00)  seconds 477.0     (Executor 476.99999999999994, |d| 5.7e-14)
OK   E: |auditor - Executor| = 0.000e+00 <= 1e-12
checks: 26 OK, 0 FAIL
RESULT: PASS
```
- **与 Executor 是否一致**：一致。11 项的常数与秒数、E、界限 7.875 小时与 exceeds 全部相同。
- 唯一的差异是浮点舍入：单项秒数 477 与 Executor 的 476.99999999999994 差 5.7e-14，E 的差为 0。

## 3. reported_values（ib_w2_3_reported.py）

**(a) 解析比对**：自己解析 DATA_MANIFEST 的 `reported_values`，共 13 项；「A and B」拆成两条路径，字段按逗号拆开。
```
OK   Executor entries 13 = auditor 13
OK   every entry equal (value, files, fields; same order)
OK   KIND_FILES covers exactly the 10 result JSON files named by reported_values (patterns '*' excluded)
OK   required_fields[gate0] (gate0_record.json) = ['values', 'comparisons', 'd0_damage']   (其余 9 个 kind 同样 OK)
```

**(b) termination.py 读码**（只读，未运行）：
```
OK   check() iterates over every reported_values entry (record.reported_entries)
OK   every field of the entry is required as a top-level key of each JSON file
OK   results/runs/<run>.json expanded / one file per run of the plan   OK   train.run_plan = Z0, P+ (their seeds), F, S, Y, L, A x 3 seeds
OK   experiment_record_*.json: at least 2 files   OK   a directory must be non-empty
OK   audit/termination_check.*: 'pending' unless include_auditor; then presence only ('any': the field 'result' is not looked up)
checks: 33 OK, 0 FAIL
RESULT: PASS
```
- **与 Executor 是否一致**：一致。
- **termination.check 的覆盖范围**：它检查了每一项的每个文件与字段。
  - 对 JSON 文件，要求每个字段都是顶层键。
  - `<run>` 展开为 `train.run_plan` 的 21 个 run。
  - `experiment_record_*` 至少要有 2 个文件。
  - `test_details/` 必须是非空目录。
  - 例外：data-auditor 自己的 `audit/termination_check.*` 只查文件是否存在，不查 "result" 字段（见 MINOR 3）。
  - 它只核对字段是否存在，不核对字段内部的数值；数值重算属于协议第 14 节 (2)，由 data-auditor 负责。

## 4. TEST 隔离（ib_w2_4_testpaths.py；只读代码，用 ast 解析 review tree）

原始输出摘录：
```
OK   interpretations.py has PENDING entries (17: V1-I7 .. V1-I23)
OK   no results/ file in the review tree and no metrix/e1-v1/results/ in the working tree
OK   no approval of test_generation / test_evaluation
OK   testgate.authorize: PENDING check before any git / record / approval read
OK   leakage.verify_authorization: no TestAuthorization / other freeze commit / PENDING -> refused; then testgate.verify
OK   damage_data.build_d1_test: first statement 'LK.verify_authorization(authorization, fz)' (before _rows_of_split)
OK   damage_data.build_d2_test: first statement 'LK.verify_authorization(authorization, fz)' (before _read_items)
OK   test_data.build_test_qa: first statement 'LK.verify_authorization(authorization, fz)'
OK   leakage.run_test_part: first statement 'verify_authorization(authorization, fz)'
OK   eval_sets.jsonl rows are decoded only by build_d1_dev (DEV split) and build_d1_test (after the authorization)
OK   parquet rows are read only by _read_items, called by build_d2_dev (DEV parquet) and build_d2_test (after the authorization)
OK   test_data.main: TG.authorize (line 79) precedes D.verify, D.check_inputs, ..., DD.build_d1_test, DD.build_d2_test, LK.run_test_part, TG.write_st10_record
OK   before the authorization: argument parsing, frozen files, git state, --out checks and the ST10-record check only
OK   TEST block: formal mode, verify_authorization, require_test_session, GPU, then claim_checkpoint
OK   every scoring call (line 395) comes after the TEST block (ends line 394)
OK   stops.st10: any Executor count over its limit, or L6 / L8 ({D1, D2}) of Executor and data-auditor not equal -> ST10 BLOCKED
OK   st10_check ... ST10 judged from both committed count sets and the frozen limits
OK   testgate.begin_test_evaluation calls st10_check / require_test_session calls st10_check
OK   leakage.V1StringMatcher (V1-I5) identical in HEAD and the review tree
OK   begin: marker/result check, authorization, test_evaluation approval, ST10, commit preconditions, write marker, commit + push, then the session
OK   refuse_if_marker: a result -> TestAlreadyEvaluated; a marker without a result -> BLOCKED
OK   claim_checkpoint: once per model   OK   finish: every marker model claimed
OK   test_st12.artificial_source / inputs_copy / mini_repo: TEST sources are symlinks, replaced by artificial (non-TEST) bytes before any change
OK   test_testgate.FAKE: literal artificial TEST rows
OK   no test reads a TEST source or TEST file by name
checks: 69 OK, 0 FAIL
RESULT: PASS
```

**结论：在当前状态下，所列 TEST 路径都在读取任何 TEST 来源内容之前拒绝。**
- 当前状态有 17 条 PENDING 的解释，`results/` 下没有任何记录，也没有 TEST 生成或评测的批准。
- `test_data.main`：在 `TG.authorize` 之前，只做了参数解析、读冻结文件、git 状态检查、`--out` 检查与 ST10 记录检查；`authorize` 的第一步就是 PENDING 检查。
- `leakage.verify_authorization`：依次拒绝「没有 TestAuthorization」「冻结提交不符」「存在 PENDING」，之后才交给 `testgate.verify`。
- `build_d1_test`、`build_d2_test`、`build_test_qa`、`run_test_part`：第一句都是 `verify_authorization`。
- `evaluate_model(split="test")`：依次检查正式模式、`verify_authorization`、`require_test_session`、GPU，然后 `claim_checkpoint`；所有打分调用都在这之后，函数本身不打开任何文件。

**ST10**：判定用的是已提交的 ST10 记录中 Executor 的计数和 data-auditor 计数文件中的计数。
- L6、L8 都必须是 {D1, D2} 两个非负整数，两份须相等；任一计数超出上限，或两份不相等，都判 ST10 BLOCKED。
- 两份计数还必须对应同一组 TEST 文件的 sha256。
- `begin_test_evaluation` 与每次 `require_test_session` 都会重新做这项检查。

**只评一次**：在防范对象范围内成立。
- 已推送的标记或结果会拒绝任何进程的第二次评测：有结果时抛出 TestAlreadyEvaluated；有标记而没有结果时判 BLOCKED。
- 同一进程内，每个模型只能被 claim 一次。
- 重载后的 state_sha256 与评测内容（parts）都必须与标记中的一致。

**测试代码**：只用人造的 TEST 行。
- TEST 来源文件只以 symlink 的形式出现，篡改用的是人造字节，或改动一个字节的 DEV 文件。
- `conftest` 的 `generated` 夹具按协议第 0 节只匹配行首字节、计数 test 行。正向对照只求整个文件的 sha256，或读 parquet 文件尾的行数。

- **与 Executor 是否一致**：一致，与模块 docstring 的说明相符。

---

## 登记项（都是 MINOR，不是 BLOCKER）

1. **第 10 步的 TEST 生成命令总是报 PASS**：`test_data.main` 不读 `report["result"]`，命令结尾一律打印 `RESULT: PASS`。即使 TEST 部分有计数超限，这个超限也要到第 11 步的 `st10_check` 才会触发 ST10。TEST 评测仍会被拒，所以不越出防范对象；但第 10 步的输出会误导人，与 Task Order 第 5 节「判定类代码不通过时打印 RESULT: FAIL」不完全一致。
2. **bootstrap 条目的 `units` 是总单位数**：D1 条目的 `units` 是传入的窗口总数（80），不是该指标实际用到的窗口数（D1-diff 为 60，单个领域为 20）。这只是描述性字段。
3. **自审计文件只查存在**：termination 自检在 include_auditor 时，对 `audit/termination_check.*` 只检查文件是否存在，不查 "result" 字段。
4. **当前状态测试会联系真实远端**：`tests/test_testgate.py::test_current_state_command_refuses` 在真实仓库上运行 `test_data.main`。代码提交之后，PENDING 拒绝之前会先对真实远端做 `git fetch` 与 `git push --dry-run`。不写远端，也不涉及 TEST；把 PENDING 检查提到 `main` 的最前面可以避免。
5. **生成中途崩溃可再生成一次**：如果 TEST 文件已写入 `--out`、ST10 记录尚未写入时进程崩溃，可以换一个 `--out` 再生成一次。生成结果是确定的，而且不涉及评测，所以在防范对象之外。

---

## 运行后的 `git status --short` 原始输出

另：`git write-tree` 仍为 `3b02b42fc769f4030a4b712c98052049cf60b60e`，`git diff --stat` 为空。新增的只有 `audit/ib_w2_*` 与 `audit/stdout/impl_b/ib_w2_*`；其余各项都是本轮开始前就已存在的。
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
A  metrix/e1-v1/src/metrix_e1v1/compute.py
M  metrix/e1-v1/src/metrix_e1v1/contract.py
M  metrix/e1-v1/src/metrix_e1v1/damage_data.py
M  metrix/e1-v1/src/metrix_e1v1/errors.py
M  metrix/e1-v1/src/metrix_e1v1/evaluate.py
A  metrix/e1-v1/src/metrix_e1v1/gate.py
M  metrix/e1-v1/src/metrix_e1v1/interpretations.py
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
?? metrix/e1-v1/audit/stdout/impl_b/
?? metrix/e1-v1/reviews/tree-08ecca00538a53479dbb45f6418e7090d7718003/
?? metrix/e1-v1/reviews/tree-3b02b42fc769f4030a4b712c98052049cf60b60e/
?? metrix/e1-v1/reviews/tree-6e4ff30388060905943e23aec83fdcf0c6bceb16/
```

结论：PASS
