# IMPLEMENTATION RULING PATCH REPORT · METRIX-E2B

| 项 | 值 |
|---|---|
| 指令 | Owner 消息「解释裁决补丁」(A 部分是 Review Gate 的裁决,Owner 2026-12-08 以发出消息批准;原文与收到时间 `tasks/E2B_IMPL_RULING_OWNER_MESSAGE.md`,证据提交 `dd23a4e`) |
| 状态 | **IMPLEMENTATION_READY(解释已裁决)**(停点 2);停下,等待 Review Gate 与 Owner |
| 分支 | `metrix-e2`;收到消息时的最新提交 `7c697d660dba0c1f9b090220a77802ec235f2cde`(以 7c697d6 开头,核对过);只做普通推送,没有 force push,没有推送标签,没有 PR |
| 冻结提交 | `89c64b089e7917541cfb36f6dc6daad5dfad1f1d`(`PROTOCOL_FROZEN` 提交 `c97a87e2337c29aba19e254612f5462a8d43fae8`);五个冻结文件与 `PROTOCOL_FROZEN` 没有改动(第 8 节) |
| 运行环境 | Claude Code 云端容器(主机名 `vm`,只用 CPU,CPython 3.13.18);`$S` = `/tmp/claude-0/s/616624999877/scratchpad`(仓库之外的会话临时目录),`$S/venv` 按 `metrix/e1-v1b/requirements.lock` |
| 本任务没有做的事 | 没有下载或加载模型权重;没有训练真实模型(冒烟只用随机初始化的同构小模型);没有生成或读取任何 TEST(冒烟的 TEST 阶段是合成的;MMLU 的 test parquet 不在本机,`--skip-input d2_test_source`,E2-I13);没有使用 GPU |
| 改动范围 | 只在 `metrix/e2b/` 下写;`src/`、`run_e2b.py`、`tests/` 只改了 `interpretations.py`(状态与裁决说明)和 `tests/test_testgate.py`(随状态改变的测试期望值)(第 2、3 节) |
| 本报告 | 文档与报告提交,不送审查(`metrix/CLAUDE.md` 第 11 节 c 款;消息 B 部分第 4 项:RUNBOOK 不送审) |

---

## 1. 提交(B 部分第 5 项:最多 4 个,用了 3 个;修复提交没有用到)

| # | 提交 | 内容 | 审查 | 推送记录 |
|---|---|---|---|---|
| 1 | `dd23a4ec1a9c3d1068b02e9213eff8a7bbde8f35` | 证据提交:Owner 消息原文与收到时间(2026-12-08 00:32:31 JST = 2026-12-07 15:32:31 UTC) | 不审查(记录) | `reports/pushes/ruling_evidence_push.txt` |
| 2 | `dacd88fdcf16ff9afe58bf84b3e1fb7df0169f09` | **工作提交**:`src/metrix_e2b/interpretations.py`、`tests/test_testgate.py`、`reports/impl/make_submission_note.py`(两个文件的说明文字)、`SUBMISSION_NOTE.md`(重新生成)、运行证据 `reports/ruling/`(测试、字段比较、函数级比较、冒烟)= 审查过的暂存树 `604bb9a33a2531252cae117a5b95e19c8bc15d90`,加审查记录 `reviews/tree-604bb9a33a25/` 与 data-auditor 的脚本和输出 `audit/da_e2b_ruling_r1_*`(14 个文件) | code-reviewer、data-auditor 各 1 轮(第 6 节) | `reports/pushes/ruling_wc_push.txt` |
| 3 | 本提交 | 文档与报告提交:`RUNBOOK_A100_E2B.md` 的 P0 第 (1) 项(B 部分第 4 项;`reports/ruling/patch_runbook.py`、`docs_runbook.txt`)、`SUBMISSION_NOTE.md` 重新生成(`reports/ruling/docs_submission_note.txt`)、已提交代码上的 `pending()` 与 TEST 两条命令(`reports/ruling/ruling_test_refusal.txt`,B 部分第 2 项)、前两个提交的推送记录、最终核对(`reports/pushes/ruling_final_checks.txt`)、本报告 | 不审查 | 本提交自身的推送记在停点 2 的回复中(提交数上限 4,修复提交只用于修复) |

**正式运行应使用的提交**:本提交(`metrix-e2` 在本提交之后的最新提交;hash 写在停点 2 的回复中)。它的 `src/`、`run_e2b.py`、`tests/` 与工作提交 `dacd88f` 完全相同(`reports/pushes/ruling_final_checks.txt`:`git diff --cached --stat dacd88f -- metrix/e2b/src metrix/e2b/run_e2b.py metrix/e2b/tests metrix/e2b/.gitignore` 为空);本提交只加文档与证据。

---

## 2. A:裁决的落实(`src/metrix_e2b/interpretations.py`)

- **A1**:E2B-I1、I2、I3、I4、I5、I6 的 `status` 由 `PENDING` 改为 `ACCEPTED_E2B` = `"ACCEPTED（Review Gate 2026-12-08）"`;每条新加 `ruling` = `{"time": "2026-12-08 JST", "by": "Review Gate (approved by the Owner)", "source": "metrix/e2b/tasks/E2B_IMPL_RULING_OWNER_MESSAGE.md", "item": "part A item 1"}`(由 `_ruling_e2b()` 生成)。`protocol`、`text`、`reason`、`where` 逐字不变(`reports/ruling/entry_fields.txt`:E2B-I1–I6 只有 status 与 ruling 不同;E2-I1–E2-I13 全部字段不变)。
- **A2(IM-4)**:没有加 t_coarse ≤ 6 × t_fine 的断言,代码不改。理由记入 E2B-I2 的 `ruling.note`(`E2B_I2_IM4_NOTE`):

  > part A item 2 (IM-4): no assertion t_coarse <= 6 x t_fine is added and the code is unchanged. Reason: a coarse check scores two groups of 240 questions each, a per-step check one group of 240 questions, and the ratio measured in SB2 is about 1.97; a ratio above 6 can only come from a fault, and the preflight's ST11 estimate uses the measured value of each of the two checks.

- **A3**:IM-1 至 IM-21 没有修;`/tmp_da.md` 没有处理。
- **A4**:除 `interpretations.py` 的状态与裁决说明(模块 docstring 一段、`ACCEPTED_E2B`、`E2B_RULING_SOURCE`、`E2B_I2_IM4_NOTE`、`_ruling_e2b()`、六条的首行)之外,`src/`、`run_e2b.py`、`tests/` 只改了随状态改变而必须更新的测试期望值,逐处如下(`tests/test_testgate.py`,行号按工作提交):
  1. 第 79 行:`assert INT.pending() == []`(原为 `== PENDING_E2B`);
  2. 第 80 行:`assert INT.pending_problem() is None`(原为等于 "interpretations not yet ruled by Review Gate: …");
  3. 第 81 行:`pend = "TEST path refused: "`(原为 `"TEST path refused: interpretations not yet ruled by Review Gate: E2B-I1, "`);第 82–88 行三处 `pytest.raises(ProtocolStop, match=pend)` 本身不变。新期望值不预设拒绝原因(消息 B 部分第 2 项);
  4. 删去旧第 73 行的常量 `PENDING_E2B`(只有这个测试用它);
  5. 说明文字:模块 docstring 第 5–10 行(括号里的状态)与该测试的 docstring 第 75–78 行。

  其余测试没有改动、没有删减:测试数 70 → 70;`test_current_state_commands_refuse_and_write_nothing` 不变(code-reviewer 第 (3) 项;data-auditor R3)。

`git diff --stat 45b50f6 dacd88f -- metrix/e2b/src metrix/e2b/run_e2b.py metrix/e2b/tests`(`reports/pushes/ruling_final_checks.txt`):

```
 metrix/e2b/src/metrix_e2b/interpretations.py | 39 +++++++++++++++++++++++-----
 metrix/e2b/tests/test_testgate.py            | 27 ++++++++++---------
 2 files changed, 46 insertions(+), 20 deletions(-)
```

函数级比较(与 METRIX-E2 `45a0c52`,同 `reports/impl/func_identity.py`;`reports/ruling/func_identity_stdout.txt`):`COUNTS CHANGED 117, NEW 34, NEW file 1, REMOVED 3, SAME 804`;相对实现阶段多出的一个 NEW 是 `_ruling_e2b`;`pending`、`pending_problem`、`testgate.authorize`、`testgate.verify` 为 SAME。

---

## 3. 测试、pyflakes 与冒烟(B 部分第 1 项)

均在暂存树 `9d3c1afd9de1948513f30acdd48f46fa0b749a72` 上运行;它与审查的树 `604bb9a` 及工作提交 `dacd88f` 在 `src`、`tests`、`run_e2b.py`、`.gitignore` 上的子树对象相同(`reviews/tree-604bb9a33a25/step0_tools.txt`)。

| 项 | 结果 | 原始输出 |
|---|---|---|
| pyflakes(`src`、`run_e2b.py`、`tests`、`reports/impl`) | exit=0,无输出 | `reports/ruling/ruling_pytest.txt` |
| 全部测试 | `70 passed in 115.33s (0:01:55)`,exit=0 | 同上 |
| 冒烟(`run_e2b.py smoke --eval-units 2 --skip-input d2_test_source`):段 T、段 1–8、TEST 两条命令的拒绝路径、合成的 TEST 阶段、终止前自检 | `smoke completed: NOT_TESTED` / `RESULT: PASS`,exit=0;15:39:41–15:49:11 UTC,real 9m30.567s | `reports/ruling/ruling_smoke.txt`;冒烟仓库 `reports/ruling/smoke/smoke_repo.bundle`(sha256 `60b29acd…`,head `45a31a98…`,36 个提交)、`smoke_report.json`(sha256 `836ba5a7…`,与冒烟仓库中的逐字节相同) |

冒烟报告中的要点(`smoke_report.json`):`gpu_trial.result` PASS(problems 空);终止前自检 PASS(problems 0,核对 37 个文件);ST25 遗忘 53/240(界限 1/10,holds);`refusals`:

- `authorization`:`IMPLEMENTATION_FAIL: TEST path refused: metrix/e2b/results/selection_freeze_record.json is not committed at HEAD (protocol 9.5 / ST13: TEST only after the records are committed and pushed)` —— 裁决之前这里是「interpretations not yet ruled by Review Gate」;现在到了下一道检查(data-auditor 观察 2);
- `evaluate_test`:`IMPLEMENTATION_FAIL: TEST is evaluated in formal mode only (smoke mode; protocol 9.5)`;`rag_evaluate_test`:`IMPLEMENTATION_FAIL: TEST is evaluated in formal mode only (smoke mode)`;
- `test_generator` 与 `test_evaluate_command`:在第一道检查 `code_commit` 拒绝(`IMPLEMENTATION_FAIL: uncommitted changes in the code (metrix/e2b/src, metrix/e2b/run_e2b.py):` / `M  metrix/e2b/src/metrix_e2b/interpretations.py`),因为冒烟时代码在暂存区、尚未提交。已提交代码上的这两条命令见第 4 节。

---

## 4. `pending()` 与已提交代码上的 TEST 两条命令(B 部分第 2 项)

在真实仓库、工作提交 `dacd88f` 推送之后运行(HEAD = origin/metrix-e2 = `dacd88f`,`git status --short --untracked-files=no` 为空);`$W` = `$S/refusal_ruling`,在仓库之外,事先建为空目录。原始输出 `reports/ruling/ruling_test_refusal.txt`。

`pending()` 原始输出:

```
pending(): []
pending_problem(): None
exit=0
```

RUNBOOK 第 3.1 节的同一核对(系统 python3;`reports/pushes/ruling_final_checks.txt`):

```
pending: None
exit=0
```

**TEST 生成**(`python -m metrix_e2b.test_data --inputs $S/inputs --data $W/data --out $W/test_out --stop-record $W/stop.json`),拒绝原因原文(traceback 的最后两行):

```
metrix_e2b.errors.ImplementationFail: IMPLEMENTATION_FAIL: TEST path refused: metrix/e2b/results/selection_freeze_record.json is not committed at HEAD (protocol 9.5 / ST13: TEST only after the records are committed and pushed)
RESULT: FAIL
exit=1
```

**TEST 评测**(`run_e2b.py test-evaluate --inputs $S/inputs --work $W/work`),原文:

```
[2026-12-07T16:02:37Z] TEST evaluation refused before it began (nothing evaluated): IMPLEMENTATION_FAIL: TEST path refused: metrix/e2b/results/selection_freeze_record.json is not committed at HEAD (protocol 9.5 / ST13: TEST only after the records are committed and pushed)
test-evaluate stopped or refused: IMPLEMENTATION_FAIL
RESULT: FAIL
exit=1
```

两条命令都没有写任何东西:`ls -A $W` 与 `find $W -mindepth 1 -not -type d` 都为空;命令前后 `git status --short --untracked-files=no` 与 `git status --short -- metrix/e2b/src metrix/e2b/run_e2b.py metrix/e2b/results` 都为空;HEAD 前后都是 `dacd88f`。

拒绝的位置:两条命令都通过了 `code_commit`(代码已提交)与各自前面的检查,在 `testgate.authorize` 中被拒绝;拒绝的不再是 PENDING 的解释,而是授权的下一道检查 `_records`(选择冻结记录 `results/selection_freeze_record.json` 不在 HEAD;协议 9.5 / ST13)。这在正式运行的第 9 步之前是必然的。

---

## 5. 停点 1 的核对

- 裁决与冻结的协议不矛盾:code-reviewer 第 (6) 项——协议第 13 节 U1(`METRIX_E2B_PROTOCOL.md:392`)已经以「第 6 步粗检、第 7 步起逐步检查」更小为前提,即已含 t_coarse ≤ 6 × t_fine;协议没有条文要求加这个断言;ST11 按两种检查各自的实测值估算(`:330`);被接受的六条与协议的对应位置一致;裁决没有改动任何数值、arm、指标、门槛或步骤。
- 审查后没有 BLOCKER(第 6 节)。

停点 1 没有触发。

---

## 6. 审查(B 部分第 3 项;各 1 轮,最多 2 轮)

调用前比对了 agent 定义的 tools 行(`reviews/tree-604bb9a33a25/step0_tools.txt`):仓库与已加载的定义一致——`code-reviewer`:`tools: Read, Grep, Glob`;`data-auditor`:`tools: Read, Grep, Glob, Write, Bash`。两份调用文字的第一句是 `metrix/CLAUDE.md` 第 5 节第 6 条规定的那一句;实际发送的文字与入库的调用文件逐字相同(`*_r1_prompt_check.txt`:EQUAL);审查原文由 `extract_final.py` 从子代理记录中取出,未改写(`*_r1_extract_stdout.txt`)。

| 审查 | 对象 | 结论 | 原文 |
|---|---|---|---|
| code-reviewer 第 1 轮 | 暂存树 `604bb9a33a25…` | **PASS**:BLOCKER 0,MAJOR 0,MINOR 6 | `reviews/tree-604bb9a33a25/code-reviewer_r1.md`(sha256 `cbe8068a…`) |
| data-auditor 第 1 轮 | 同上 | **PASS**:R1–R6 全部一致(33、109、17、20、16、43 项) | `reviews/tree-604bb9a33a25/data-auditor_r1.md`(sha256 `186f776b…`);脚本与完整 stdout `audit/da_e2b_ruling_r1_*`(lib、a_paths、b_interp、c_tests、d_frozen、e_pytest、f_smoke 各一个 `.py` 与 `_stdout.txt`) |

data-auditor 的信任状态仍为「待验证」(`metrix/CLAUDE.md` 第 10 节),其 PASS 仅作参考。

code-reviewer 对 (1)–(6) 的回答(原文的结论,行号按审查的树):
1. `interpretations.py` 7 个 hunk、`test_testgate.py` 2 个 hunk,都属于「状态、裁决说明、随状态改变的测试期望值」三类;没有任何不属于这三类的改动。
2. E2B-I1–I6 的 protocol、text、reason、where 逐字相同;status 与 ruling 与 A 部分一致;E2B-I2 的说明忠实记下 A 部分第 2 项(英文转述);v1、v1b、E2 的各条与两张适用性表没有变化;pending() 为空。
3. 测试期望值的改动只是状态改变所需的那些(逐处列出,同第 2 节);测试数 70 → 70,其余没有改动、没有删减。
4. TEST 路径没有任何放宽:testgate.py、test_data.py、leakage.py、pipeline.py、termination.py 不在 diff 里;`pending_problem()` 的调用者不变(`testgate.py:259`、`:276`,`leakage.py:350`);其余防线照旧。
5. IM-4:没有加断言;`pipeline.Run.stage_seconds` 与 `compute.st11_estimate` 不在 diff 里。
6. 裁决与冻结协议不矛盾,不触发停点 1。

---

## 7. 登记未修(只修 BLOCKER;A 部分第 3、4 项限定了改动范围)

code-reviewer 的 MINOR(原文 `reviews/tree-604bb9a33a25/code-reviewer_r1.md`「问题清单」):

| # | 位置 | 内容 | 处理 |
|---|---|---|---|
| MINOR-1 | `interpretations.py:36` | docstring 中的「E2B_RULING」这个名字在模块中不存在(实际是 `ACCEPTED_E2B`、`E2B_RULING_SOURCE`、`_ruling_e2b`;沿用 E2 段「E2_RULING」的写法) | 不改,登记 |
| MINOR-2 | `tests/test_testgate.py:81` | 变量名 `pend` 是旧状态留下的,现在存的是通用的拒绝前缀 | 不改,登记 |
| MINOR-3 | `tests/test_testgate.py:82-88`;`testgate.py:86-87,157` | PENDING 不再先行拒绝之后,current-state 测试在真实仓库最多做 3 次真实的 `git fetch`(写 FETCH_HEAD,依赖网络);`_git` 没有超时,在受限网络中可能挂起(未验证) | 状态改变的必然结果,与 E2 的先例一致;不改,登记 |
| MINOR-4 | `interpretations.py:317` | 「SB2 实测比值约 1.97」:按协议 `:410`,P1 下粗检 15.93 秒是推算(依据 SB2 的实测),15.93/8.08 ≈ 1.97;SB2 直接测到的是 15.67/8.08 ≈ 1.94,按协议常数是 16.43/8.08 ≈ 2.03。都远小于 6,结论不受影响 | 这是 Review Gate 裁决的文字,Executor 不改写;按 `metrix/CLAUDE.md` 第 12 节第 6 条报告 Review Gate(第 10 节第 1 项) |
| MINOR-5 | `interpretations.py:354-355,381-382` | 首行插入 ruling 后,where 的续行与开头的字符串不再对齐(只影响观感) | 不改(使 diff 最小),登记 |
| MINOR-6 | 冒烟与 pytest | 证据缺「已提交代码上两条 TEST 命令作为子进程的拒绝」 | 已由 B 部分第 2 项补上(第 4 节,`reports/ruling/ruling_test_refusal.txt`);两条命令在 `authorize` 拒绝、不写任何东西,与 code-reviewer 的静态分析一致 |

data-auditor 的观察(不构成不一致):(1) 冒烟时代码未提交,两条 TEST 命令停在 `code_commit`,`reason` 字段截到「(」为止,完整原文在同一项的 stdout/stderr 中;已提交代码上的两条命令见第 4 节。(2) 冒烟中 authorization 的拒绝原因已从「interpretations not yet ruled」变为下一道检查,与 pending() 为空一致。(3) `pend = "TEST path refused: "` 比原来宽,符合「拒绝原因不预设」。(4) 同 MINOR-1。

---

## 8. RUNBOOK 同步(B 部分第 4 项;不送审)

`reports/ruling/patch_runbook.py` 只做一处替换(断言出现恰好一次):第 8 节停点表 P0 第 (1) 项改为

> (1) **已完成**:Review Gate 对 E2B-I1–E2B-I6 的裁决(2026-12-08,Owner 批准:全部 ACCEPTED,文字不改;IM-4 不加 t_coarse ≤ 6 × t_fine 的断言,理由记入 E2B-I2 的裁决说明)已在 CPU 环境中落入代码,`pending()` 为 `[]`(出处:Owner 消息 `tasks/E2B_IMPL_RULING_OWNER_MESSAGE.md`,证据提交 `dd23a4ec1a9c3d1068b02e9213eff8a7bbde8f35`;工作提交 `dacd88fdcf16ff9afe58bf84b3e1fb7df0169f09`;报告 `reports/IMPL_RULING_REPORT.md`;已提交代码上的 `pending()` 与 TEST 两条命令的拒绝 `reports/ruling/ruling_test_refusal.txt`);

`git diff --stat`:`1 file changed, 1 insertion(+), 1 deletion(-)`(`reports/ruling/docs_runbook.txt`)。`SUBMISSION_NOTE.md` 随后重新生成,只有 RUNBOOK 一行的 sha256 改变(`e03f2c05…` → `74ada141…`;`reports/ruling/docs_submission_note.txt`)。

按「其余不改」,以下文字**没有改**,报告如下:
- 开头前提第 2 项仍写「E2B-I1–E2B-I6 都是 PENDING(原消息 C 部分第 3 项),须由 Review Gate 裁决并在 CPU 环境中改为 ACCEPTED、提交推送」,作为对现状的描述已过时(它的要求本身已满足;第 3.1 节的核对命令照旧打印 `pending: None` 才继续)。
- 第 3.1 节的说明「(实现阶段结束时的输出为 `pending: interpretations not yet ruled by Review Gate: …`;Review Gate 裁决并落入代码之后应为 `pending: None`。)」本身不矛盾,只是没有写本次的实测(实测为 `pending: None`,第 4 节)。

---

## 9. 最终核对(`reports/pushes/ruling_final_checks.txt`;本提交之前)

- `git fetch` 后 HEAD = origin/metrix-e2 = `dacd88f`;`7c697d6..HEAD` 为 `dacd88f`、`dd23a4e`;两者都是 origin/metrix-e2 的祖先(exit=0)。
- 自 `7c697d6` 起,暂存区相对 `7c697d6` 在 `metrix/e2b/` 以外没有改动;`metrix/e2`、`metrix/e1-pilot`、`metrix/e1-v1`、`metrix/e1-v1b`、`metrix/sandbox`、`.claude/agents`、`metrix/CLAUDE.md`、`CLAUDE.md` 都没有改动(输出为空)。
- 暂存区的代码(`src`、`run_e2b.py`、`tests`、`.gitignore`)与 `dacd88f` 相同(`git diff --cached --stat dacd88f` 为空)。
- 五个冻结文件:相对 `89c64b0` 的 `git diff --cached --stat` 为空;`PROTOCOL_FROZEN` 相对 `c97a87e` 为空。sha256 四种来源(HEAD 的 blob、工作区、`PROTOCOL_FROZEN` 中的记录、`frozen_e2.load()`)全部一致:

```
7a5901456ea977130cbba5b36cf34d185bdb4812c129db8b2ff8acc1e8cec6ef  metrix/e2b/METRIX_E2B_PROTOCOL.md
03bcdc21b38bd28c1c2e249a3ee46da82bf11276789173d71ad3278532b1454b  metrix/e2b/DATA_MANIFEST.json
ad05c99f56273de061ee692c3f45db7b7f1e163219c40d8bb0e566d864bdeae7  metrix/e2b/SPLIT_MANIFEST.json
339f708f8a11109d1c15fbb47388fd212e8b2c8625b177de1899151f7ac6f9d2  metrix/e2b/DAMAGE_MANIFEST.json
961ef33265e3a5be9278eb8a7b6fb6c1c8d211f40b54800b8fb4d3a0fc0a01e7  metrix/e2b/ARM_SPACE.json
```

  `frozen_e2.load()`:version `e2b`,frozen commit `89c64b089e7917541cfb36f6dc6daad5dfad1f1d`。`PROTOCOL_FROZEN` 本身的 sha256 为 `1fa6e5645ad0040456fef1de0e4ee823d10b0ea92f56eae8b2a4cda89349727f`(`reviews/tree-604bb9a33a25/step0_tools.txt`)。
- `git ls-remote origin refs/tags/metrix-e2b-frozen`:无输出——标签仍未推送(本任务不推送标签;第 10 节第 3 项)。

---

## 10. 待 Review Gate 与 Owner

1. **MINOR-4(Review Gate)**:E2B-I2 的裁决说明中「the ratio measured in SB2 is about 1.97」的性质——1.97 = 15.93/8.08 是协议 `:410` 标为推算的值;SB2 直接实测为 15.67/8.08 ≈ 1.94。结论不受影响。是否需要在今后的文件中更正措辞,由 Review Gate 决定(本补丁按 A 部分第 4 项不改)。
2. **RUNBOOK 开头前提第 2 项的过时描述**(第 8 节):按 B 部分第 4 项「其余不改」没有改;是否更新,由 Review Gate 决定。
3. **租卡之前 Owner 的其余 P0 事项**(RUNBOOK 第 8 节,未变):(2) 对租卡与 H = 12.0 小时的批准写成 `approvals/02_gpu_rental.md` 并推送;(3) 租卡前再查一次 `metrix-e2` 的规则集;(4) 推送标签 `metrix-e2b-frozen`(开头第 4 项的一行命令:`git fetch origin metrix-e2 && git tag metrix-e2b-frozen 89c64b089e7917541cfb36f6dc6daad5dfad1f1d && git push origin metrix-e2b-frozen && git ls-remote origin refs/tags/metrix-e2b-frozen`);(5) 可事先以有条件的形式批准 TEST 生成与评测。
4. 其余登记项 IM-1 至 IM-21、MINOR-1/2/3/5、`/tmp_da.md`:未处理(A 部分第 3 项)。
