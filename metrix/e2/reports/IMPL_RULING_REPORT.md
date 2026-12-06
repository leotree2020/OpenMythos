# IMPLEMENTATION RULING PATCH REPORT · METRIX-E2

| 项 | 值 |
|---|---|
| 指令 | Owner 消息「解释裁决补丁」(Review Gate 的裁决,Owner 2026-12-06 批准;原文 `tasks/E2_IMPL_RULING_OWNER_MESSAGE.md`,证据提交 `8d0c5d2`) |
| 状态 | **IMPLEMENTATION_READY(解释已裁决)**(停点 2);停下,等待 Review Gate 与 Owner |
| 分支 | `metrix-e2`;只做普通推送,没有 force push,没有推送标签,没有 PR |
| 冻结提交 | `5d9cd85cc5c48da42571060f4b583b65f3584b1f`(`PROTOCOL_FROZEN` 提交 `c5bf6196641dc8ed7a1de6101285f1a6679eab6c`);五个冻结文件与 `PROTOCOL_FROZEN` 没有改动(第 9 节) |
| 运行环境 | Claude Code 云端容器(主机名 `vm`,只用 CPU,4 个 CPU,CPython 3.13.18;`reports/ruling/drills/make_drill_inputs.txt` 开头的 `env.txt`);`$S` = `/tmp/claude-0/s/777108280449/scratchpad`(仓库之外的会话临时目录),`$S/venv` 按 `metrix/e1-v1b/requirements.lock` |
| 本任务没有做的事 | 没有下载或加载模型权重;没有训练真实模型(冒烟与演练只用 `models.smoke_config` 的随机初始化同构小模型);没有生成或读取任何 TEST(演练 normal 的 TEST 阶段是合成的;st10_d1 的 D1 TEST 行是 `synthetic.synthetic_d1_test` 造出的;MMLU 的 test parquet 不在本机,E2-I13);没有使用 GPU |
| 改动范围 | 只改 `metrix/e2/` 下的文件;没有改协议、四个 JSON、`PROTOCOL_FROZEN`、`metrix/e1-pilot/`、`metrix/e1-v1/`、`metrix/e1-v1b/`、`metrix/sandbox/` 与两个 agent 定义(第 9 节) |
| 本报告 | 报告提交,不送审查(`metrix/CLAUDE.md` 第 11 节 c 款) |

路径约定:下文路径相对于 `metrix/e2/`(另注明者除外)。

## 1. 提交

| # | 提交 | 内容 | 审查 | 推送记录 |
|---|---|---|---|---|
| 1 | `8d0c5d2bcab9f0d9d60767eca0ff588ce2f809ed` | 证据提交:Owner 消息原文与收到时间(`tasks/E2_IMPL_RULING_OWNER_MESSAGE.md`) | 不审查(记录) | `reports/pushes/ruling_final_checks.txt`(远端分支包含它) |
| 2 | `a35dff127e331082aecaf957008715ab0a61f3e9` | **工作提交**:A、B、C 的代码与测试(`src/metrix_e2/` 的 `interpretations.py`、`testgate.py`、`test_data.py`、`pipeline.py`、`termination.py`、`synthetic.py`、`metrics.py`;`tests/test_testgate.py`、`tests/test_rag_and_d1_test.py`;`reports/impl/drills/make_drill_inputs.py`、`reports/impl/make_submission_note.py`)、`SUBMISSION_NOTE.md`、运行证据(`reports/ruling/`)= 审查过的暂存树 `a542453dcd22c26491703db4d74f88988086b8b4` 加审查记录(`reviews/tree-a542453dcd22/`)与 data-auditor 的脚本和输出(`audit/da_ruling_r1_*`) | code-reviewer、data-auditor 各 1 轮(第 6 节) | `reports/pushes/ruling_wc_push.txt` |
| 3 | `5907dcb7cbd2c4c8bd3e955678bce7332050e7fb` | 文档提交:`RUNBOOK_A100_E2.md` 同步(C 部分第 5 项;`reports/ruling/patch_runbook.py`、`docs_runbook.txt`)、`SUBMISSION_NOTE.md` 重新生成(`reports/ruling/docs_submission_note.txt`)、已提交代码上的 `pending()` 与 TEST 两条命令(`reports/ruling/ruling_test_refusal.txt`)、工作提交的推送记录 | 不审查 | `reports/pushes/ruling_docs_push.txt` |
| 4 | 本提交 | 报告提交:本报告、`reports/DEFERRED_MINORS.md` 第 6 节、文档提交的推送记录、最终核对(`reports/pushes/ruling_final_checks.txt`) | 不审查 | — |

提交上限 5 个(证据 1、工作 1、文档 1、报告 1、修正 1):用了 4 个。修正提交没有使用:两份第 1 轮审查都是 PASS,没有 BLOCKER;唯一的 MAJOR 由 code-reviewer 自己标为“不确定;非实质”,并建议不改代码(第 6 节)。

**正式运行应使用的提交**:分支 `metrix-e2` 的最新提交,即本报告提交(A100 上 `git pull --ff-only` 之后的 HEAD;`run_e2.py` 要求代码已提交且 HEAD 等于远端最新提交)。代码(`src/`、`run_e2.py`、`tests/`)与工作提交 `a35dff127e331082aecaf957008715ab0a61f3e9` 相同:之后的两个提交只改文档、证据与报告(`reports/pushes/ruling_final_checks.txt` 中的 `git diff --stat a35dff1 HEAD -- metrix/e2/src metrix/e2/run_e2.py metrix/e2/tests` 为空)。

## 2. A:裁决的落实(`src/metrix_e2/interpretations.py`)

- 13 条的状态都改为 `ACCEPTED_E2`(“ACCEPTED (Review Gate 2026-12-06)”),每条带 `ruling`:时间 2026-12-06 JST、裁决者 Review Gate(Owner 批准)、出处 `metrix/e2/tasks/E2_IMPL_RULING_OWNER_MESSAGE.md`、对应 A 部分的项(E2-I4 为第 2 项,E2-I7 为第 3 项,其余为第 1 项)。
- A 1:E2-I1、I2、I3、I5、I6、I8–I13 只加了状态与 `ruling`,文字(protocol、text、reason、where)不改。
- A 2:E2-I4 的文字按代码改写:Z 的前瞻含 2 × t_reload(它的起点,以及为 (i) 重新载入阶段 1 的 checkpoint)。代码没有改(`pipeline.stage_seconds` 不在 diff 中)。
- A 3:E2-I7 的文字改为读法 (a)。代码:
  - `testgate.is_d1_test_stop`、`st10_stop_record`、`write_st10_stop_record`:D1 TEST 某个领域保留 < 60 的 ST10 时,`results/st10_record.json` 只含 `stop`(`code` ST10、`reason`)与 `d1_test.domains`(每个领域 `rows`、`kept`、`excluded`、`excluded_positions`、`excluded_reasons`)。每个值都核对后重新构造(领域名等于协议的领域名、整数、rows = 75、位置在 125–199 内有序不重复、原因为 L8 或 L6);`reason` 由保留数与下限拼出,不用异常的原文。
  - `test_data.record_stop`:停止文件照旧写出;在这种 ST10 上再写 st10 记录,单独提交并推送(`testgate.commit_paths`)。
  - `pipeline.record_test_generate_stop`:第 10–12 步的实验记录照旧,`records_written` 为 `["results/st10_record.json"]`。
  - `testgate.refuse_if_st10_record` 的代码不改,因此会拒绝第二次生成;`st10_check` 也拒绝用这份记录评测。
  - `termination.st10_stop_problems`、`is_st10_stop_record`、`d1_test_stop_without_record`:终止前核对把它认作 ST10 提前结束的记录(情形 (a)),只核对 `stop` 与 `d1_test.domains`,其余字段(`files`、`v1b_regeneration`、`counts`、`exclusions`、`test_load`)与第 11–12 步的文件逐个列为 NOT_PRODUCED。
- 与冻结协议不矛盾(停点 1 不触发):协议第 4.2 节点名 `results/st10_record.json` 记录每个领域的排除数与位置;第 9 节“只生成一次”由此加强;第 14 节情形 (a) 允许 NOT_PRODUCED。code-reviewer 第 1 轮的解释清单第 5 项结论相同。

## 3. B:写 TEST 标记之前的核对

- `testgate.test_inputs_problems` / `require_test_inputs` / `check_test_inputs`:核对 TEST 评测在写标记之后从选择冻结记录与各 run 记录读取的全部内容存在且可解析。具体包括:
  - `statuses` 中每个做法的 `comparable` 为布尔值;
  - TEST 清单每个 checkpoint 的 `run`、`step`、`state_sha256`、`aliases`、`uses`,`uses` 等于协议第 9 节的集合(`test_list_uses`);
  - 已推送的 run 记录中该步恰好一个 checkpoint,其 `state_sha256` 与清单相同,`path` 与 `bytes` 可读;
  - 在 TEST 上 NOT_REACHED 的比较各有恰好一条 NOT_REACHED 的 DEV 比较与 `dev_values`(与读取方用同一个 `metrics.full` 与 `metrics._dev_values_of`);
  - F-rep1 的 `draws` 覆盖 batch 1;
  - 可比较做法三个种子的 `cost` 与 `metrics.COST_MEAN_KEYS` 的数值。
- 缺任何一项:`IMPLEMENTATION_FAIL: TEST path refused: metrix/e2/results/selection_freeze_record.json lacks what the TEST evaluation reads after the TEST marker (implementation-ruling patch part B item 1): <缺的项>`,exit ≠ 0,不写标记,不生成 TEST,不写任何文件。
- 调用位置(都在标记之前):
  - `testgate.authorize`:test-generate 与 test-evaluate 都经过它;不含 batch 1。
  - `test_data.generate_test`:读入数据目录之后、读任何 TEST 来源行之前;含 batch 1。
  - `pipeline.test_evaluate`:`load_data` 之后、读 TEST 文件之前;含 batch 1。
  - `testgate.begin_test_evaluation`:`verify` 之后、写标记之前,在已推送的记录上再核对一次;含 batch 1。
  - 冒烟的 `synthetic.test_stage`。
- B 2:标记之后的读取(`pipeline.test_result_content`、`metrics.compute`)没有改动,没有新增行为。现有行为与 IMPL_REPORT 第 10 节第 14 项的写法有出入(第 7 节 RL-M1):缺 DEV 值或缺 draws 时记为 `IMPLEMENTATION_FAIL`,KeyError 等崩溃记为 `BLOCKED`。按 B 2 未改,登记交 Review Gate。由于 B 1 与读取方用同一判定,这两条分支在标记之后已走不到(code-reviewer 第 1 轮,代码阅读)。

## 4. 测试与 pyflakes(C 部分第 1–2 项)

原始输出:`reports/ruling/ruling_pytest.txt`(暂存树 `db83e4d6…`;代码子树与被审查的树 `a542453d…` 相同,`reviews/tree-a542453dcd22/code_subtrees.txt`)。

- `pyflakes metrix/e2/src metrix/e2/run_e2.py metrix/e2/tests metrix/e2/reports/impl/make_submission_note.py metrix/e2/reports/impl/drills/make_drill_inputs.py`:`exit=0`。
- `pytest -v tests`:**51 passed**(原 38 个,新增 13 个),0 失败。新增的 13 个都在 `tests/test_testgate.py`:
  - B 3:`test_missing_not_reached_dev_value_refused_before_the_marker`。选择冻结记录缺一个 NOT_REACHED 比较的 DEV 值时,`begin_test_evaluation` 在写标记之前拒绝,工作区与远端都没有新文件,也没有新提交。
  - B 3:`test_complete_record_passes_the_check_before_the_marker`。记录完整时照常通过。
  - `test_each_missing_item_is_named`,10 个参数,逐项缺失时写明缺的项:statuses、state_sha256、uses、path、bytes、draws、batch 1 的覆盖、cost 的数值、cost 的种子、dev_values.comparisons。
  - C 1:`test_d1_test_stop_writes_only_the_stop_record_and_refuses_a_second_generation`。c4 有 16 个 L6 排除、保留 59 → ST10。st10 记录只含上述字段,单独提交并推送;随后第二次 `generate_test` 被拒绝(“TEST is generated once”);`termination.st10_stop_problems` 为空;`st10_check` 拒绝它。
- 原有「< 60 → ST10」的场景测试 `tests/test_rag_and_d1_test.py::test_d1_test_domain_below_60_kept_is_st10` 同步更新:另断言 st10 记录的内容,包括没有窗口文本、没有 40 位以上的十六进制串;并核对终止前核对对多余字段与非 ST10 停止的拒绝。
- 当前状态的两个测试(`test_current_state_refuses_every_test_path`、`test_current_state_test_evaluate_refuses_without_writing`)改为断言 `pending() == []`,并且只断言“TEST path refused”,不预设是哪一条原因。

## 5. 冒烟、TEST 两条命令与演练

**冒烟**:结论 **PASS**。范围是段 T、段 1–8、TEST 拒绝路径、合成 TEST 阶段与自检,即演练 normal 的 `run_e2.py smoke`。原始输出:`reports/ruling/drills/normal_smoke_stdout.txt`,最后两行为 `smoke completed: NOT_TESTED` 与 `RESULT: PASS`;报告见 `reports/ruling/smoke_report.json`。
- 冒烟在暂存的代码上运行,`code_dirty` 为 true,所以冒烟中两条 TEST 命令的拒绝原因是 `IMPLEMENTATION_FAIL: uncommitted changes in the code (…)`。拒绝时没有写出 `--out`、停止文件或 `--work` 中的文件。
- 冒烟中的数值是冒烟值(检查值为设计值,E2-I1),不是结果。

**pending() 与 TEST 两条命令**(C 部分第 3 项,在已提交并推送的工作提交 `a35dff1` 上,真实仓库,2026-12-06T12:51 UTC)。原始输出:`reports/ruling/ruling_test_refusal.txt`。

- `pending()` 的原始输出:

  ```
  pending(): []
  pending_problem(): None
  ```

- TEST 生成器(`python -m metrix_e2.test_data …`):`exit=1`。拒绝原因原文:

  ```
  metrix_e2.errors.ImplementationFail: IMPLEMENTATION_FAIL: TEST path refused: metrix/e2/results/selection_freeze_record.json is not committed at HEAD (protocol 9.5 / ST13: TEST only after the records are committed and pushed)
  RESULT: FAIL
  ```

- `run_e2.py test-evaluate …`:`exit=1`。拒绝原因原文:

  ```
  [2026-12-06T12:51:48Z] TEST evaluation refused before it began (nothing evaluated): IMPLEMENTATION_FAIL: TEST path refused: metrix/e2/results/selection_freeze_record.json is not committed at HEAD (protocol 9.5 / ST13: TEST only after the records are committed and pushed)
  test-evaluate stopped or refused: IMPLEMENTATION_FAIL
  RESULT: FAIL
  ```

- 两条命令都没有写出任何东西:`find $S/refusal_ruling -mindepth 1` 为空(没有 `--out`、停止文件或 `--work`);`git status --short` 前后都为空,HEAD 等于远端最新提交 `a35dff1`。

**终止前核对的两次演练**(C 部分第 4 项)。输入由实现的代码在 CPU 上生成(`reports/impl/drills/make_drill_inputs.py --drills normal,st10_d1`;输出与运行信息见 `reports/ruling/drills/make_drill_inputs.txt`;bundle 为 `reports/ruling/drills/normal.bundle`、`st10_d1.bundle`)。data-auditor 用自己的脚本在新克隆中核对(`audit/da_ruling_r1_a_drills.py` 及其 stdout,结论 JSON `audit/da_ruling_r1_drill_<名字>.json`):

| 演练 | data-auditor 的结论 | 比对项数 | 不一致数 | 清单缺项数 | NOT_PRODUCED / NOT_RUN | Executor 的自检 |
|---|---|---|---|---|---|---|
| normal(正常结束,第 1–12 步全部执行) | PASS | 15155 | 0 | 0 | 0 / 0 | PASS,problems 0 |
| st10_d1(D1 TEST < 60 → ST10,情形 (a)) | PASS_EARLY_STOP | 9400 | 0 | 0 | 7 / 0 | PASS_EARLY_STOP,problems 0,not_produced 7 |

st10_d1 的设定与核对结果:
- c4 第 125–140 行按 L6 排除,保留 59;st10 记录在单独的提交 `3f061faa…` 中,已推送。
- 记录只有 `stop` 与 `d1_test.domains`,没有 64 位十六进制串,也没有 TEST 文本。
- 与第 10–12 步实验记录(Stop Conditions 的 `stop.d1_test`、Actual 的 `d1_test`)及停止文件逐项相等。
- 7 条 NOT_PRODUCED 是 st10 记录的 `files`、`v1b_regeneration`、`counts`、`exclusions`、`test_load`(第 10 步),以及 `test_evaluation_result.json`、`test_details/`(第 11 步)。

data-auditor 另核对了 B 1 所说的内容,两个演练都齐全且可解析(`audit/da_ruling_r1_b_freeze.py`:比对 515 / 493 项,不一致 0,TEST 清单各 21 项)。它还核对了没有生成或读取 TEST(`audit/da_ruling_r1_c_notest.py`:45 项,不一致 0)。

## 6. 审查(C 部分第 4 项;各最多 2 轮,用了各 1 轮)

调用前比对了仓库中 agent 定义与已加载定义的 tools 行(`reviews/tree-a542453dcd22/step0_tools.txt`):code-reviewer “Read, Grep, Glob”,data-auditor “Read, Grep, Glob, Write, Bash”,相同。调用文字原文在 `*_r1_invocation.txt`,第一句为 `metrix/CLAUDE.md` 第 5 节第 6 条规定的句子。子代理收到的文字与调用文件逐字节相同(`*_r1_prompt_check.txt`)。审查原文由转录文件抽出,没有改写(`*_r1_extract_stdout.txt`)。

| 审查 | 对象 | 结论 | 原文 |
|---|---|---|---|
| code-reviewer 第 1 轮 | 暂存树 `a542453dcd22…` | **PASS**:BLOCKER 0,MAJOR 1(自标“不确定;非实质”,建议不改代码),MINOR 14 | `reviews/tree-a542453dcd22/code-reviewer_r1.md` |
| data-auditor 第 1 轮 | 同上 | **PASS**:A、B、C 全部一致 | `reviews/tree-a542453dcd22/data-auditor_r1.md`;脚本与完整 stdout `audit/da_ruling_r1_*` |

按 `metrix/CLAUDE.md` 第 10 节,data-auditor 的信任状态仍为“待验证”,它的 PASS 仅作参考。

**code-reviewer 对 Owner 三个问题的回答**(原文第二节;都是代码阅读,并以入库的测试与演练输出佐证):

1. **B 1 的核对是否覆盖标记之后读取的每一个字段**:在选择冻结记录与各 run 记录的范围内全部覆盖,未覆盖项为“无”。它逐项列出了标记之后的读取与对应的核对:
   - `test_checkpoints` 的 `run`、`step`、`uses`(key、seed)→ `testgate.py:353-377`、`395-399`
   - `statuses[*].comparable` → `:333-346`
   - `draws` 及 batch 1 → `:418-434`
   - `cost[arm].seeds` 与 `COST_MEAN_KEYS` → `:436-455`
   - `dev_values.comparisons` → `:401-416`,与读取方同一判定
   - run 记录的 checkpoint 的 `step`、`path`、`state_sha256`、`bytes` → `:384-394`

   范围外的 marker、st10 记录与计数文件,已在标记之前由 `st10_check` 核对。
2. **< 60 的 st10 记录是否可能含 TEST 内容或哈希**:不可能。理由:
   - 内容由 `testgate.py:536-571` 从核对过的整数、位置与 L8/L6 重新构造,`reason` 不用异常原文;
   - 只提交这一个路径;
   - 停止发生在写出任何 TEST 文件之前(`test_data.py`:第 180 行停止,第 185-187 行才写文件);
   - 终止前核对拒绝任何多余字段;
   - 演练提交的记录原文与测试都佐证。
3. **TEST 路径相对补丁之前有没有放宽**:没有。唯一有意的放开,是 13 条解释改为 ACCEPTED 之后 `pending_problem` 返回 None,这是 A 部分的目的。其余改动只增加核对,没有删除检查,也没有调换原有检查的顺序:
   - < 60 的 ST10 现在写出记录,使 `refuse_if_st10_record` 拒绝第二次生成(变严);
   - 新参数的默认值只会使新核对变弱,不影响原有检查;
   - 标记与结果之间没有新增 fetch(`test_ib24` 通过)。

**处理**:没有 BLOCKER。唯一的 MAJOR 是标记之后缺字段时的分类(IMPLEMENTATION_FAIL 与 BLOCKED)。code-reviewer 判断:没有新增行为,符合 B 2 的字面;前提与 IMPL_REPORT 的写法不符,是否要求记为 BLOCKED 由 Review Gate 判断;建议不改代码(现在改即是在标记之后新增行为)。因此按“只修 BLOCKER 与实质性 MAJOR”不修,登记交 Review Gate(第 7 节 RL-M1)。

对于“测试与演练运行的树(`db83e4d6…`)与被审查的树(`a542453d…`)之间,代码是否相同”这条 MINOR,已补证据:两棵树的 `metrix/e2/src`、`tests`、`run_e2.py`、`.gitignore`、`make_drill_inputs.py` 子树哈希相同,差别只有证据文件、`SUBMISSION_NOTE.md` 与 `make_submission_note.py` 的一行说明文字(`reviews/tree-a542453dcd22/code_subtrees.txt`)。其余 MINOR 登记。

## 7. 登记未修(`reports/DEFERRED_MINORS.md` 第 6 节)

登记 **24 条**,来源如下:
- code-reviewer 第 1 轮 15 条(MAJOR 1、MINOR 14);
- data-auditor 第 1 轮的说明 2 条;
- Executor 自己发现的出入 7 条。

处理情况:
- 以证据处理 2 条:RL-m10(子树证据)、RL-X7(最终核对中补上正确的命令)。
- 无需处理 1 条:RL-m14,仅供参考。
- 其余 **21 条未修或如实报告**。

**提请 Review Gate 决定的 2 条**:
- RL-M1:标记之后缺字段的分类,IMPLEMENTATION_FAIL 还是 BLOCKED。
- RL-m7:第 10 步的其余三种 ST10 不写 st10 记录,所以不拒绝第二次生成。这三种是 v1b 重生成的哈希不符、行位置相交、D2 TEST 不足 700。这是补丁之前已有的行为,超出 A 3 的范围。

此前登记的条目中,本补丁解决了 3 条:
- IM-M2 = IM2-M1(E2-I7 二选一):已裁决为 (a) 并实现。
- IM2-m1(E2-I4 的文字):已按代码改写。
- IM2-m2(NOT_REACHED 比较的 DEV 值在标记之后才读):已由 B 1 在标记之前核对。

IM2-m3 与 IM2-DA-o1 没有解决:有做法不可比较时的端到端 TEST 路径仍没有在冒烟或演练中执行。B 1 的核对由单元测试覆盖;code-reviewer 第 1 轮 RL-m11 提出了同一处。

## 8. RUNBOOK 同步(C 部分第 5 项;不送审)

`RUNBOOK_A100_E2.md`(文档提交 `5907dcb`;`reports/ruling/patch_runbook.py` 做 17 处逐字替换,每处断言恰好出现一次;`reports/ruling/docs_runbook.txt`):

- **ST10(< 60)时 Owner 看到什么**:第 3.9a 节末段改写为 6 项。
  1. `test-generate` 的输出:子进程的 ST10 回溯与 `RESULT: FAIL`,然后 `STOP at step 10 …`、实验记录的提交行,最后一行 `RESULT: FAIL`;没有四行 `D1 TEST <领域> kept …`。
  2. 只含 `stop` 与 `d1_test.domains` 的 `results/st10_record.json`,单独一个提交并推送。
  3. 停止文件与第 10–12 步实验记录中的同一组数。
  4. 此后 `test-generate` 被拒绝;不发送 `test-evaluate`。
  5. 终止前核对预期 `PASS_EARLY_STOP`,以及 7 条 NOT_PRODUCED。
  6. Executor 给 Owner 的报告内容。

  第 3.9 节、ST10 一行、停点 C 一行同步更新。
- **Container disk ≥ 350 GB**:第 1 节的 Runpod 做法与磁盘一行、第 7 节磁盘费用、第 8 节 P1,都由“建议”改为要求。
- **P0 第 (1) 项“裁决解释”改为已完成**,并写明出处(本消息入库文件、工作提交 `a35dff1`、本报告)。开头第 2 项与第 3.1 节的预期输出(`pending: None`)同步更新。
- B 1 的核对写进第 3.9 节(test-generate)、第 3.11 节(test-evaluate),停止表新增一行(标记之前缺内容 → 拒绝);开头第 5 项加上 `reports/ruling/`。

## 9. 最终核对(`reports/pushes/ruling_final_checks.txt`)

- `git rev-parse HEAD origin/metrix-e2` 相同(文档提交 `5907dcb`);证据、工作、文档三个提交都在远端分支上(`merge-base --is-ancestor`,`exit=0`)。
- `git diff --name-only 91db9f30 HEAD` 在 `metrix/e2/` 以外为空;`metrix/e1-pilot`、`metrix/e1-v1`、`metrix/e1-v1b`、`metrix/sandbox`、`.claude/agents`、`metrix/CLAUDE.md`、`CLAUDE.md` 为空。
- 五个冻结文件:`git diff --stat 5d9cd85 HEAD` 为空;`PROTOCOL_FROZEN` 相对 `c5bf619` 为空。sha256 与冻结时相同:HEAD 的 blob、工作区的 `sha256sum`、`PROTOCOL_FROZEN` 中的记录、`frozen_e2.load()` 读出的值,四处一致。

```
81d984ce40fefaf7d5e429c93030108c0df419c05bc1f540f525abc108e0726c  metrix/e2/METRIX_E2_PROTOCOL.md
d549533187d5c8eaef934066c1e5cb6e18347a531b53f1660519ea8922bdc65a  metrix/e2/DATA_MANIFEST.json
2b50cd35d6da43faedf51ba2be41242de9da00dc4a312714daff9e12cdbb4bbc  metrix/e2/SPLIT_MANIFEST.json
6050e654b930be5818e962842a17afa33095d06c237f9a6edad8ddefd3f28e4b  metrix/e2/DAMAGE_MANIFEST.json
ca6298d7f4e7666557f50eb50192a009d4e60e295379cd547b29a0b267d7618a  metrix/e2/ARM_SPACE.json
```

## 10. 待 Review Gate 与 Owner

1. RL-M1:标记之后缺 DEV 值或缺 draws 时,现有代码记为 IMPLEMENTATION_FAIL(IMPL_REPORT 第 10 节第 14 项写的是 BLOCKED)。按 B 2 没有改。是否接受?
2. RL-m7:第 10 步的其余三种 ST10 不写 st10 记录,所以 `refuse_if_st10_record` 不拒绝第二次生成。A 3 只裁决了 < 60 的情形。是否扩大?
3. 出处说明(RL-X1):Owner 消息的 B 部分标题写“IMPL_REPORT 第 11 节第 8 项”。IMPL_REPORT 第 11 节第 8 项是停点 C 的 Owner 步骤;与 B 部分内容对应的是第 10 节第 14 项。本补丁按 B 部分的内容执行。
4. 证据提交 `8d0c5d2` 的 `Claude-Session` 尾行写错了会话 id(RL-X3)。改正需要改写 Git 历史,须 Owner 指令,所以没有改。
5. P0 的其余各项不变:租卡与 H 的批准入库、`metrix-e2` 的分支规则、标签 `metrix-e2-frozen`、可事先批准 TEST(`RUNBOOK_A100_E2.md` 第 8 节)。
