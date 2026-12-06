# IMPLEMENTATION REPORT · METRIX-E2

| 项 | 值 |
|---|---|
| 指令 | 停点 1 的裁决与继续任务(`tasks/E2_STOP1_RULING_OWNER_MESSAGE.md`,原文)及其沿用的原消息 C 部分(`tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md`,原文);实现阶段的批准入库为 `approvals/01_implementation_task_order.md`(提交 `98d254d02605569577537b9a5763de4ecbce0018`) |
| 状态 | **IMPLEMENTATION_READY**(原消息停点 2);停下,等待 Review Gate 与 Owner |
| 分支 | `metrix-e2`;只做普通推送,没有 force push,没有推送标签,没有 PR |
| 冻结提交 | `5d9cd85cc5c48da42571060f4b583b65f3584b1f`(`PROTOCOL_FROZEN` 提交 `c5bf6196641dc8ed7a1de6101285f1a6679eab6c`);五个冻结文件与 `PROTOCOL_FROZEN` 在本阶段没有改动(`reports/pushes/impl_final_checks.txt`) |
| 运行环境 | Claude Code 云端容器(主机名 `vm`,CPU only,4 个 CPU、15 GB 内存、没有 GPU);代码、测试、冒烟与演练用 `$S/venv`(CPython 3.13,`metrix/e1-v1b/requirements.lock`);冒烟模型是 `models.smoke_config` 的随机初始化同构小模型。`$S` = `/tmp/claude-0/s/126974184287/scratchpad`(仓库之外的会话临时目录) |
| 本阶段没有做的事 | 没有下载或加载模型权重(只用分词器与 `config.json`);没有训练真实模型;没有生成或读取任何 TEST(冒烟与演练 normal 的“合成 TEST 阶段”用合成数据,不是 TEST;MMLU 的 test parquet 没有下载,解释 E2-I13);没有使用 GPU |
| 改动范围 | 只改 `metrix/e2/` 下的文件;没有改协议文件、四个 JSON、`PROTOCOL_FROZEN`、`metrix/e1-pilot/`、`metrix/e1-v1/`、`metrix/e1-v1b/`、`metrix/sandbox/` 与两个 agent 定义(`reports/pushes/impl_final_checks.txt`);`metrix/e1-v1b/src` 下未跟踪的 `__pycache__` 没有处理 |
| 本报告 | 报告提交,不送审查(原消息 C 部分第 8 项:RUNBOOK、报告、证据提交不送审) |

路径约定:下文路径相对于 `metrix/e2/`(另注明者除外)。

## 1. 提交

本任务(停点 1 的裁决与继续任务)的全部提交,按时间顺序:

| # | 提交 | 内容 | 审查 | 推送记录 |
|---|---|---|---|---|
| 1 | `529725b41451e5e97e940a1366d3af165cf4cfa9` | 证据提交:停点 1 的裁决原文(`tasks/E2_STOP1_RULING_OWNER_MESSAGE.md`) | 不审查(记录) | `reports/FREEZE_REPORT.md` 第 4 节 |
| 2 | `5d9cd85cc5c48da42571060f4b583b65f3584b1f` | **冻结提交**(A 部分的补充修订 + B 部分的审查记录) | B 部分(`reports/FREEZE_REPORT.md` 第 2 节) | 同上 |
| 3 | `c5bf6196641dc8ed7a1de6101285f1a6679eab6c` | `PROTOCOL_FROZEN` | 不审查 | 同上 |
| 4 | `0b6d2f564449c7f0a764003d0158596a5c650833` | 冻结报告 | 不审查 | 同上 |
| 5 | `98d254d02605569577537b9a5763de4ecbce0018` | C 部分 1:`approvals/01_implementation_task_order.md`(裁决 B 部分第 4a 项) | 不审查(记录) | `reports/pushes/impl_final_checks.txt`(远端分支包含它) |
| 6 | `463be098ac6593af15a53a9609558da2eb78c0f2` | C 部分 2,**工作提交 1**:代码(`src/metrix_e2/`、`run_e2.py`)、测试、`.gitignore`、`SUBMISSION_NOTE.md`、两个生成脚本、CPU 上的全部运行证据(pytest、冒烟、`gpu-trial --smoke`、演练的输入与 bundle、分支规则记录);= 审查过的暂存树 `6675008bbb461014453ef00e3df49af5c4f86c77` 加两轮审查记录(`reviews/tree-9237bfba7cc2/`、`reviews/tree-6675008bbb46/`、`audit/da_impl_r1_*`、`audit/da_impl_r2_*`) | code-reviewer 2 轮、data-auditor 2 轮(第 3 节) | `reports/pushes/impl_wc1_push.txt` |
| 7 | `b5b237dbd117471e9dbac5e1c9e6d49f7b577e5d` | C 部分 3,文档提交:`RUNBOOK_A100_E2.md`、`SUBMISSION_NOTE.md` 重新生成(加 RUNBOOK 一行,`reports/impl/docs_submission_note.txt`)、已提交代码上 TEST 两条命令的拒绝(`reports/impl/wc1_test_refusal.txt`)、工作提交 1 的推送记录 | 不审查(原消息 C 部分第 8 项) | `reports/pushes/impl_docs_push.txt` |
| 8 | 本提交 | C 部分 4,报告提交:本报告、`reports/DEFERRED_MINORS.md` 第 5 节、文档提交的推送记录、最终核对(`reports/pushes/impl_final_checks.txt`) | 不审查 | — |

C 部分的提交上限 7 个(批准 1、工作 ≤ 3、文档 1、报告 1、修正 1):用了 4 个(批准 1、工作 1、文档 1、报告 1)。工作提交只用了 1 个;审查后的修正提交没有使用(第 1 轮的修正在送审第 2 轮之前并入暂存树,第 2 轮审查的就是提交的树;第 2 轮没有 BLOCKER)。

## 2. 实现了什么(原消息 C 部分第 2–3 项)

- 代码:`src/metrix_e2/`(32 个 `.py` 文件),入口 `run_e2.py`(命令 `gpu-trial`、`formal`、`smoke`、`test-generate`、`test-evaluate`、`termination-check`);从 v1b `metrix/e1-v1b/src/metrix_e1v1b/`(提交 `b76a77d77616df9fd4488f0086b9e61ed6835ab7`)复制并改写。每个文件的来源、来源 sha256 与“原样复制 / 改写 / 新写”:`SUBMISSION_NOTE.md`(由 `reports/impl/make_submission_note.py` 从暂存区生成;工作提交 1 中原样复制 7、改写 22、新写 11,共 40 个文件;文档提交加入 `RUNBOOK_A100_E2.md` 后为改写 23、共 41 个)。SB1 的脚本没有 import。开机沿用 `metrix/e1-v1b/scripts/owner_setup_a100.sh` 与 `metrix/e1-v1b/requirements.lock`(照原路径使用,不复制、不改)。
- 第 3 项各条的实现位置:

| 第 3 项的条目 | 代码 |
|---|---|
| 冻结文件核对 | `frozen_e2.load`(PROTOCOL_FROZEN 的解析、五个 sha256 与冻结提交的 git 对象核对,ST12 (2));`contract_e2`(从冻结文件读出每个数值,并与协议原文逐句核对) |
| 新数据的生成与两批划分 | `data.py`(第 1 步:按 DATA_MANIFEST.json 生成并核对文件哈希与规范化哈希;两批的 fact 清单);`damage_e2.py`(D1 DEV 与 D1 TEST 的窗口) |
| 按批分开的学习量检查 | `evaluate.acquisition_check`(480 个 learned DEV 问句一次打分,得到 Acq1、Acq2 与 240 个 Score,E2-I2);`train.CheckSchedule` |
| 三个阶段的训练(新优化器与重新 warmup、检查间隔与超调容差、S_max) | `train.py`(每个阶段新建优化器并重新 warmup;检查间隔、τ_OS、S_max 由 `contract_e2` 读出);`pipeline.Run.stage`、`Run.start_entry`、`Run.stage1_a0`(a_0 的读法,E2-I2) |
| 复习取句(4 + 4 与 7 + 1;F-rep1 每条批 1 fact 的取到次数) | `streams.py`(`StageStreams.draws`;按 DATA_MANIFEST.json `seeds.purposes` 的随机流) |
| 阶段 1 的共用;F-cons 接在 F-seq 终点之后;第 7 节的相等性核对 E1–E4 | `pipeline.segment2`、`segment_arm`、`chain`;`Run.z_run`、`z_compare`(Z 的 (i)(ii),E2-I6);`equality_recheck` |
| 参照 N、RAG(检索打分与提示拼接)、Z | `pipeline.step3`(N 与 RAG 的 DEV);`rag.py`(`Library.retrieve`、`content`、`rag_questions`,E2-I9);`Run.z_run` |
| 全部指标、主比较族、匹配、次要与只报告项 | `metrics.py`(`values`、`rho`、`matching`、`family`、`f_cons_r`、`interference`、`rag_comparison`、`f_rep1_groups`、`damage_compare`、`secondary`、`cost`、`t1`、`t3`);`stats.py`(原样复制) |
| 主比较族中 NOT_REACHED 的比较(协议第 10.2 节;工作提交 1 第 1 轮 code-reviewer MAJOR 1) | `metrics.family`(DEV 上写存在的 DEV 值;TEST 上 `test_values` = `NOT_PRODUCED`、`dev_values` 取选择冻结记录 `dev_values.comparisons` 中同一比较的值并写 `dev_values_source`,缺少或不唯一即 `ImplementationFail`;`_dev_values_of`);`termination.comparisons_problems` |
| 实验记录的统计计划(工作提交 1 第 1 轮 data-auditor BLOCKER) | `pipeline.statistical_plan`(E2 的 `ci_primary` [0.625, 99.375]、`ci95` [2.5, 97.5]、D2 700 题;bootstrap 次数与种子沿用 v1b) |
| 合格条件、停止码与最终状态 | `stops.py`(ST1–ST27;`forgetting`、`st25`);`metrics.final_status`、`final_without_test` |
| 分段执行(段 1 至段 8,每段结束提交并推送) | `pipeline.segments_1_to_8`、`Run.end_segment` |
| GPU 试跑(段 T) | `pipeline.run_gpu_trial`、`TrialParts`、`Trial`(E2-I10);TEST 代码路径的一部分调用 `evaluate.trial_test_code_path`(参数 `parts`,经 `require_gpu`) |
| 预检(实测 t_chk、训练中评测的显存,判定线 0.80 × 总显存) | `pipeline.step2`、`preflight_probe`;`compute.py` |
| TEST 路径沿用 v1b 的全部防线 | `testgate.py`、`test_data.py`、`pipeline.test_evaluate`(授权、PENDING 的解释、选择冻结记录、批准、只生成一次与只评一次、ST10、显存前置核对、标记之前在 CPU 上重算 state_sha256、标记与结果之间不 fetch) |
| D1 TEST 的排除(停点 1 的裁决 A 部分第 2 项) | `damage_e2.d1_test_core`、`build_d1_test`(先 L8 后 L6、不重抽、记录每个领域的排除数与位置、< 60 → ST10);`testgate.st10_record`(`d1_test`、`exclusions.D1`、`kept_total`);`metrics.d1_windows`(D1 在保留的窗口上计算) |
| 终止前核对(含 Owner 不批准 TEST 与各停止码的 PASS_EARLY_STOP) | `termination.check`(按修订后的 ARM_SPACE.json `reported_values` 逐项确认文件与字段,停点 1 的裁决 B 部分第 4c 项;E2-I11) |
| `gpu_clock.json` 与 `device_ledger.json` 每段入库 | `pipeline.Run.clock_copies`、`end_segment`、`final_record` |

## 3. 审查(原消息 C 部分第 8 项;各最多 2 轮)

| 轮 | 被审查的树 | code-reviewer | data-auditor(只作参考,`metrix/CLAUDE.md` 第 10 节) | 记录 |
|---|---|---|---|---|
| 1 | `9237bfba7cc21ce11f3f073cb5ac4d9baeeac0d4` | PASS(0 BLOCKER、4 MAJOR、13 MINOR;五个问题的回答) | **BLOCK**(1 处不一致:三个演练的实验记录中 “Statistical plan” 写的是 v1b 的常数 `ci_primary` [1.25, 98.75] 与 `d2_items` 800;三个演练因此都判 FAIL:normal 比对 14798 / 不一致 4、declined 8763 / 2、no_forgetting 2281 / 2,缺项都是 0;B–E 一致;措辞观察 1 条) | `reviews/tree-9237bfba7cc2/` |
| 2(最后一轮) | `6675008bbb461014453ef00e3df49af5c4f86c77` | PASS(0 BLOCKER、1 MAJOR(E2-I7,交 Review Gate)、9 MINOR;第 1 轮 4 条 MAJOR 与 data-auditor 的 BLOCK 已解决;五个问题的回答) | PASS(A–E 全部一致;三个演练与预期一致,不一致 0、缺项 0;敏感性检验:同一套核对用在第 1 轮的 bundle 上只在第 1 轮修改过的几项报错) | `reviews/tree-6675008bbb46/` |

- 第 1 轮各条的处理:code-reviewer MAJOR 1(TEST 上 NOT_REACHED 的比较)→ `metrics.family` 与 `termination.comparisons_problems`、`tests/test_metrics_not_reached.py`;MAJOR 2(E2-I7)→ 采用 code-reviewer 给的 (b),`--stop-record` 必填,另一读法 (a) 交 Review Gate(第 7 节);MAJOR 3(TEST 路径的测试)→ 移植 `tests/test_testgate.py`(15 个),并在提交推送之后对已提交的代码取命令级的拒绝(`reports/impl/wc1_test_refusal.txt`);MAJOR 4(证据树与被审查的树)→ `reviews/tree-6675008bbb46/step0_tools.txt` 对每个证据文件记下的树与被审查的树在该运行执行的代码上做 `git diff`(空);13 条 MINOR 改了 9 条,4 条登记(`reports/DEFERRED_MINORS.md` 第 5.1 节);data-auditor 的 BLOCK → `pipeline.statistical_plan`(E2 的常数)与测试 `test_statistical_plan_is_e2s`,措辞观察 → E2-I13 改为 `input_skip`。全部改动:`reviews/tree-6675008bbb46/review_input_r1_to_r2.diff`(`git diff 9237bfba 6675008b`,1120 行)。
- 第 2 轮的运行证据全部在第 1 轮的修正之后、对暂存的代码重新运行(第 4–6 节);每个证据文件记下的 write-tree(`227588d7…`;演练开始时 `c210a96f…`)与被审查的树在该运行执行的代码上相同(`step0_tools.txt`;`.gitignore` 的补充核对 `after_cr_r2_gitignore_check.txt`,code-reviewer 第 2 轮最后一条 MINOR)。
- 每轮调用前比对了仓库中 agent 定义与已加载定义的 tools 行(各轮目录下的 `step0_tools.txt`:两轮都相同,code-reviewer “Read, Grep, Glob”,data-auditor “Read, Grep, Glob, Write, Bash”);调用文字原文在各轮目录的 `*_invocation.txt`,第一句为 `metrix/CLAUDE.md` 第 5 节第 6 条规定的句子;子代理实际收到的文字与调用文件逐字相同(`*_prompt_check.txt`;第 2 轮的调用文字以换行结尾,`prompt_eq.py` 的去尾比较因此报 DIFFERENT,两者 sha256 相同,逐字节比较 EQUAL,`prompt_exact.py`);审查原文由转录文件抽出(`*_extract_stdout.txt`),没有改写。
- data-auditor 第 2 轮写入的文件只有 `audit/da_impl_r2_*`(16 个;运行后的 `git status --short` 在其原文末尾);没有 import 或复制 Executor 的代码。

## 4. 测试(原消息 C 部分第 4 项)

工作提交 1 的代码(审查过的暂存树 `6675008bbb461014453ef00e3df49af5c4f86c77` 的 `src/`、`tests/`、`run_e2.py`;记录头的 write-tree 与它在代码上相同:`reviews/tree-6675008bbb46/step0_tools.txt`):`reports/impl/wc1_pytest.txt`

```
$ $S/venv/bin/python -m pytest -v -p no:cacheprovider metrix/e2/tests
======================== 38 passed in 149.79s (0:02:29) ========================
exit=0
$ $S/venv/bin/python -m pyflakes metrix/e2/src metrix/e2/run_e2.py metrix/e2/tests metrix/e2/reports/impl/make_submission_note.py metrix/e2/reports/impl/drills/make_drill_inputs.py
exit=0
```

共 38 个测试(CPU,合成数据与随机初始化的冒烟模型;没有权重,没有 TEST):

- 相等性 5 个(`tests/test_equality.py`):E1 带检查与不带检查的训练在相同步数的参数逐张量 `torch.equal`(另核对优化器状态与随机流);E2 保存后重新加载与保存前相等;E4 从共用的阶段 1 checkpoint 出发与从头训练到同一步的参数逐张量 `torch.equal`(F-seq、F-rep4 的阶段 2 各 1 个);Z 的学习率 0 不改变起点。
- RAG 与 D1 TEST 5 个(`tests/test_rag_and_d1_test.py`):RAG 的检索对同一输入给出相同结果(第 4 项的场景 10);RAG 在正式模式之外拒绝 TEST;D1 TEST 一个领域有 1 个 L8 窗口被排除、运行继续;终止前核对发现排除记录前后不一致;一个领域保留的窗口 < 60 → ST10。
- TEST 路径 15 个(`tests/test_testgate.py`,从 v1b 移植;工作提交 1 第 1 轮 code-reviewer MAJOR 3):当前状态下各条 TEST 路径以 PENDING 拒绝;两条命令(TEST 生成器、`run_e2.py test-evaluate`)作为子进程拒绝且不写任何东西;授权需要已推送的选择冻结记录与 `test_generation` 的批准;ST23–ST27 与空的 TEST 清单拒绝(参数化 6 个);ST10 记录只写一次、标记、只评一次;IB-47;IB-24(标记之后不 fetch);标记无结果为 BLOCKED;检出须为远端分支的最新提交;data-auditor 计数文件的格式。除前两个(真实仓库,只读)与最后一个(只核对格式)之外,其余 12 个在一次性 git 仓库中运行(冻结提交经 alternates 借用本仓库的对象,只读;`INT.pending_problem` 在该 fixture 中替换为 None)。
- 主比较与统计计划 3 个(`tests/test_metrics_not_reached.py`,新写):NOT_REACHED 的比较在 DEV 与 TEST 上的写法、TEST 上缺 DEV 值即拒绝(code-reviewer MAJOR 1);终止前核对发现 TEST 结果中写法不对的 NOT_REACHED 比较;实验记录的统计计划为 E2 的常数(data-auditor 第 1 轮 BLOCKER)。
- 场景 10 个(`tests/test_scenarios.py` 9 个,另 1 个是上面 RAG 的检索;各自断言判定、记录与是否进入下一段):

| # | 测试 | 停止 | 进入的段 | TEST 清单 | 主要断言 |
|---|---|---|---|---|---|
| 1 | 五种做法都到达 | 无 | 1–8 | 21 | 七个做法都可比较;F 阶段 1 的检查步 12、24、27、30、33;F-seq 21 步、F-cons 12 步;遗忘量 63/240 ≥ 1/10;E2、E3 的相等性全部成立 |
| 2 | F 的阶段 1 种子 202 NEVER | ST23(NOT_REACHED),第 4 步 | 1、2、8 | 0 | 种子 202 跑到 S_max = 180;其后全部运行 NOT_RUN(触发 F-stage1-202、NEVER、ST23);选择冻结记录仍写出 |
| 3 | Z 的相等性不成立((i) 种子 202;(ii) 种子 101) | ST24(IMPLEMENTATION_FAIL) | 未断言 | 0 | Z 的记录写出;其后的运行 NOT_RUN(ST24) |
| 4 | F-seq 的遗忘量为 0(< 0.10) | ST25(NO_FORGETTING),第 5 步 | 1、2、3、8 | 0 | 三个 F-seq 都 REACHED;段 4–7 的运行全部 NOT_RUN |
| 5 | F-seq 种子 101 的阶段 2 OVERSHOOT | ST26(NOT_REACHED) | 未断言 | 0 | 第 3 步 OVERSHOOT,checkpoint 在 s* 保存;其后的运行 NOT_RUN(触发 F-seq-101、OVERSHOOT);ST25 不判定 |
| 6 | F-rep1 的中间种子 202 NEVER | 无 | 未断言 | 18 | F-rep1-303 NOT_RUN(触发 F-rep1-202、阶段 2、NEVER,无停止码);F-rep1 不可比较,其余可比较;F-cons、A-seq 继续;取到次数记录种子 101、202 |
| 7 | F-cons 种子 303 的阶段 3 起点 Acq1 ≥ 0.80 | 无 | 未断言 | 20 | 训练 0 步,终点即 F-seq-303 的终点 checkpoint;TEST 清单中该 checkpoint 只列一次,别名 F-cons-303(E2-I3) |
| 8 | F-cons 种子 101 的阶段 3 NEVER | 无 | 未断言 | 18 | F-cons-202、303 NOT_RUN;F-cons 不可比较,A-seq 可比较 |
| 9 | A 的阶段 1 种子 303 未到达 | 无 | 未断言 | 15 | A-seq-303 NOT_RUN(触发 A-stage1-303);A-stage1 与 A-seq 不可比较,其余继续 |
| 10 | RAG 的检索对同一输入给出相同结果 | — | — | — | `tests/test_rag_and_d1_test.py::test_rag_retrieval_is_deterministic` |

“进入的段”一列只写测试断言了的(场景 1、2、4);其余场景的测试没有断言段的序列。

## 5. 冒烟(原消息 C 部分第 5 项)

`reports/impl/wc1_smoke.txt`(在第 1 轮的修正之后、对暂存的代码重新运行,2026-12-06 10:41–11:04 UTC;冒烟仓库的 bundle 与 `smoke_report.json` 在 `reports/impl/wc1_smoke/`,sha256 `5cfbf2d9…`、`2568587f…`)。数值是冒烟值(检查值为设计值,E2-I1),不是结果。

- 段 T(`gpu-trial` 的代码路径,冒烟模型):`GPU trial: PASS`(`decision.problems` 为空;`memory_measured` 为 false,CPU 上没有显存)。另以命令 `gpu-trial --smoke` 单独运行:`gpu-trial (smoke): PASS`,试跑记录 147 个部分;在已用过的 `--work` 里重跑被拒绝(`IMPLEMENTATION_FAIL`,exit=1)(`reports/impl/wc1_gpu_trial_smoke.txt`)。
- 段 1–8:第 1–9 步全部走完,八段依次结束并各自提交推送(`smoke_report.json` 的 `segments`:段 1 至段 8);第 3 步的 ST2 在冒烟中只记录“would stop”(冒烟值,`smoke_recorded_stops`);段 3 末 ST25 的遗忘量 21/80(≥ 1/10,不停止);第 9 步七个做法都可比较,TEST 清单 21 个 checkpoint;没有 NOT_RUN,没有做法内提前结束。
- TEST 的拒绝路径(`smoke_report.json` 的 `refusals`):有 PENDING 的解释时授权拒绝(原因 “interpretations not yet ruled by Review Gate: E2-I1, …, E2-I13”);TEST 只在正式模式评测(`evaluate_test`、RAG 的 TEST 都拒绝);两条命令(TEST 生成器、`test-evaluate`)作为子进程都拒绝(冒烟仓库中代码未提交,第一道核对 `code_commit` 即拒绝,与 v1b 的冒烟相同);TEST 生成器的 `--out` 与 `--stop-record` 都没有写出(`out_exists: false`、`stop_record_exists: false`);`<work>` 下没有任何 TEST 文件(`test_files_under_work == []`)。已提交代码上的拒绝(停在 PENDING)见第 7 节末与 `reports/impl/wc1_test_refusal.txt`。
- 合成 TEST 阶段:D1 TEST 的合成排除(`synthetic.SYNTHETIC_EXCLUSIONS`):books 第 131 行(L8)、c4 第 160 行(L6),每个领域 rows 75,保留 books 74、c4 74、fineweb 75、wikitext 75,`kept_total` 298,`exclusions.D1` = {books 1, c4 1, fineweb 0, wikitext 0};第 10–12 步的记录写出并推送;最终的终止前自检 `PASS`。
- 结论:`smoke completed: NOT_TESTED`(冒烟不构成结论),`RESULT: PASS`,exit=0;耗时 23 分 10 秒(`real 23m9.697s`)。
- 第一次尝试:第 2 轮的第一次证据运行四项同时进行,冒烟与 gpu-trial 冒烟被系统终止(exit=137),pytest 有 1 个失败(场景 2 的段序列;测试已改)。之后依次重跑,入库的是重跑的结果;第一次尝试的经过与当时保留的输出尾部:`reports/impl/wc1_r2_first_attempt.txt`(登记 IM-X2)。

## 6. 终止前核对的演练(原消息 C 部分第 5 项;裁决 B 部分第 4c 项;data-auditor 用自己的脚本)

输入由实现自己的代码在 CPU 上生成(`reports/impl/drills/make_drill_inputs.py`,输出 `make_drill_inputs.txt`;bundle `normal.bundle`、`declined.bundle`、`no_forgetting.bundle`,sha256 `cea329c1…`、`34d785c3…`、`6103b01a…`)。三次中 normal 含被排除的 D1 TEST 窗口(合成:books 第 131 行 L8、c4 第 160 行 L6)。

| 演练 | 预期 | Executor 自检(`make_drill_inputs.txt` 第 177–179 行) | data-auditor 第 2 轮 | 比对项数 | 不一致数 | 清单缺项数 | 原始输出 |
|---|---|---|---|---|---|---|---|
| normal(正常结束;D1 TEST 有被排除的窗口) | PASS | PASS(problems 0) | PASS | 15155 | 0 | 0 | `audit/da_impl_r2_a_drills_stdout.txt`、`audit/da_impl_r2_drill_normal.json` |
| declined(Owner 不批准 TEST) | PASS_EARLY_STOP(情形 b) | PASS_EARLY_STOP(4 项 NOT_PRODUCED) | PASS_EARLY_STOP(3 项 NOT_PRODUCED) | 9094 | 0 | 0 | 同上,`audit/da_impl_r2_drill_declined.json` |
| no_forgetting(段 3 末 ST25) | PASS_EARLY_STOP(情形 a) | PASS_EARLY_STOP(4 项 NOT_PRODUCED;15 个 NOT_RUN) | PASS_EARLY_STOP(3 项 NOT_PRODUCED;15 个 NOT_RUN) | 2395 | 0 | 0 | 同上,`audit/da_impl_r2_drill_no_forgetting.json` |

- 原始输出原文(`audit/da_impl_r2_a_drills_stdout.txt` 末尾;克隆的 HEAD 等于各 bundle 中分支的提交,与 Executor 自检的 HEAD 相同):

```
DRILL normal         result PASS             expected PASS             compared 15155 mismatches   0 missing 0 not_produced 0 not_run 0 clone_head da2c0177551f3e6bd1d74796487461f3b23f213d
DRILL declined       result PASS_EARLY_STOP  expected PASS_EARLY_STOP  compared  9094 mismatches   0 missing 0 not_produced 3 not_run 0 clone_head beacc874411a184aaff594298f4a0780657fbb3f
DRILL no_forgetting  result PASS_EARLY_STOP  expected PASS_EARLY_STOP  compared  2395 mismatches   0 missing 0 not_produced 3 not_run 15 clone_head 83ea3c50fb677a1cdcc3b0790fd588b03a26ce20
ITEM A RESULT: ALL THREE AS EXPECTED
```

- 比对的内容(按修订后的 ARM_SPACE.json `reported_values` 逐项确认文件与字段,裁决 B 部分第 4c 项):每次检查的 Acq1、Acq2(从 240 个 Score 与两批的清单重算);各阶段的停止步、q0、s*、到达状态与原因(协议第 6.2、6.3 节);完整评测、Z、E2 与 E3 的相等性、F-rep1 的取到次数;可比较性与 NOT_RUN;ST25 的遗忘量(normal 21/80 不触发,no_forgetting 7/80 触发);TEST 清单(normal 21 个 checkpoint 加 N 与 RAG,no_forgetting 为空);第 10 节的 DEV 与 TEST 量(主比较、学习量匹配、次要指标、干扰、F-rep1 分组、RAG 对照);T1、T3 与最终状态;各 run 的 cost(`replay_sentences` 只计复习、新的 `stage3_sentences`,协议第 10.5 节);实验记录的 “Statistical plan”(四份实验记录都是 E2 的常数:`ci_primary` [0.625, 99.375]、`ci95` [2.5, 97.5]、`d2_items` 700、`n_boot` 10000、种子 20261130);RAG 汇总的 `missing`;normal 的 D1 TEST:每个领域的 rows、kept、excluded、被排除行的位置与原因、`exclusions.D1`、`kept_total` 与 TEST 结果的 `d1_windows`(`kept {'books': 74, 'c4': 74, 'fineweb': 75, 'wikitext': 75}, total 298; excluded books@131 (L8), c4@160 (L6)`;合成的设计值)。
- 提前结束的清单:declined(情形 b)NOT_PRODUCED 3 项:[7] `results/st10_record.json`、[8] `results/test_evaluation_result.json` 与 `results/test_details/`、[11] `results/experiment_record_steps10-12_*.json`,原因 “the Owner did not approve TEST (approvals/02_test_declined.md, pushed)”;no_forgetting(情形 a,ST25)NOT_PRODUCED 同样 3 项(原因 “stop ST25 at step 5 (segment 3), protocol 11.2; steps 10-12 not executed”),NOT_RUN 15 个:F-rep4、F-rep1、F-cons、A-stage1、A-seq 各 3 个种子(段 4–7),例 `{'arm': 'A-seq', 'run': 'A-seq-101', 'seed': 101, 'stage': 'A-seq.stage2', 'segment': '7', 'status': 'NOT_RUN', 'reason': 'stop ST25 at the end of segment 3 (protocol 11.2: segments 4-7 do not run); record reason: mean DEV forgetting 7/80 < 1/10'}`;段 8 照常执行,TEST 清单为空。NOT_PRODUCED 的计数:Executor 4 项、data-auditor 3 项,差别是 reported_values[8] 一项(Executor 把 `test_evaluation_result.json` 与 `test_details/` 分列),内容相同(登记 IM-DA1-o3)。
- 敏感性检验(data-auditor 自己加的):同一套第 2 轮的核对用在第 1 轮的三个 bundle 上,只在第 1 轮修改过的项上报错(normal 不一致 164:cost 149、RAG 汇总 missing 9、Statistical plan 6;declined 121;no_forgetting 39),`SENSITIVITY RESULT: the round-2 checks flag the round-1 defects (Statistical plan, cost) and nothing else`(`audit/da_impl_r2_a_sensitivity_stdout.txt`)。
- 第 1 轮(旧代码生成的输入):三个演练都判 FAIL,原因只有 “Statistical plan” 一处(normal 14798 / 4 / 0,declined 8763 / 2 / 0,no_forgetting 2281 / 2 / 0;第 3 节)。
- 没有覆盖的:TEST 上 NOT_REACHED 比较的新写法,三个演练都没有这种情形(normal 七个做法都可比较;另两个没有 TEST 阶段);只有单元测试(登记 IM2-m3、IM2-DA-o1)。
- B–E 项(第 2 轮,全部一致):B 代码生成的非 TEST 数据,10 个文件独立重新生成、逐对象相等,文件哈希、规范化哈希等于冻结的参考值,行数、两批的划分(各 120、每格 15、互斥、并集为 240 个 learned)、fact_id 互斥,与各演练 `step1_record.json` 一致(比对 699,不一致 0);C RAG,见第 8 节第 5 项;D 训练流,三个演练全部 run 与 GPU 试跑的每一步(所用行、步号、lr、A 的锚文档)与 cost 的句数(57 个 run,1782 个日志步,822 项,不一致 0);E 没有 TEST:三个演练、冒烟与 gpu-trial 冒烟的工作目录中没有 TEST 文件,输入目录中只有锚文本与 MMLU 的 all/validation,TEST 生成器的拒绝路径没有写出 `--out` 与停止文件,`input_skip` 的写法与 E2-I13 一致。data-auditor 的 PASS 只作参考(`metrix/CLAUDE.md` 第 10 节)。

## 7. 解释(原消息 C 部分第 7 项)

- v1 的 V1-I1 至 V1-I35 与 v1b 的 V1B-I1 至 V1B-I21:逐条写明对 E2 是否适用(`interpretations.E2_APPLICABILITY`):适用 34 条(多条写明按 E2 的读法),不适用 22 条(v1 12 条:V1-I9、I10、I11、I12、I14、I17、I18、I20、I21、I22、I25、I31;v1b 10 条:V1B-I3、I4、I5、I6、I8、I9、I13、I14、I17、I21),各条写明理由。v1b 的原文件保留为 `interpretations_v1b.py`(原样复制)。
- E2 新增 **E2-I1 至 E2-I13**,全部 **PENDING_REVIEW_GATE**(原文、读法、理由、影响的代码位置在 `src/metrix_e2/interpretations.py`):

| 编号 | 状态 | 协议出处(原文) | 读法(`text` 的第一句,原文) | 代码位置(`where`) |
|---|---|---|---|---|
| E2-I1 | PENDING_REVIEW_GATE | 实现任务 C5(冒烟跑通 T、1–8);E2 6.2、6.3 | In the smoke test only, each check runs on the smoke model and its Acq1 and Acq2 are recorded as acq1_measured and acq2_measured; | `synthetic.Designed, pipeline.Run.acquisition_check, pipeline.run_smoke` |
| E2-I2 | PENDING_REVIEW_GATE | E2 6.1 (每次检查对 480 个 learned DEV 问句打分一次,同时得到 Acq1 与 Acq2), 6.2 (a_0) | A check scores the 480 learned DEV questions once (evaluate.acquisition_check) and gives Acq1 and Acq2 as exact Fractions (Score per fact, Acc = mean Score over the batch's 120 facts) and the Score of the 240 learned facts; | `train.CheckSchedule, pipeline.Run.stage, pipeline.Run.stage1_a0, pipeline.Run.start_entry` |
| E2-I3 | PENDING_REVIEW_GATE | E2 5.2 (每个 (做法, 种子) 一条记录), 7, 9 (TEST 清单写明运行名、做法、种子、阶段、停止步与 state_sha256) | Run records results/runs/<run>.json: F-stage1-<seed>, Z-<seed>, F-seq-<seed>, F-rep4-<seed>, F-rep1-<seed>, F-cons-<seed> (its stage 3; | `pipeline.run_name, train.checkpoint_name, testgate.model_name, testgate.test_models` |
| E2-I4 | PENDING_REVIEW_GATE | E2 13 (公式;上限), 11.2 ST7 (沿用 v1b:任何一步若会使累计时间超过 H,按 ST7 停下) | The ST7 look-ahead of a stage is t_load per model loaded (the base; | `pipeline.Run.stage_seconds, pipeline.Run.eval_seconds` |
| E2-I5 | PENDING_REVIEW_GATE | E2 6.3 (做法内提前结束;NOT_RUN 写明触发的种子、阶段与原因), 11.2 (ST23, ST25, ST26), 12 | After each seed of an arm the program reads that seed's stage outcomes alone. | `pipeline.segments_1_to_8, pipeline.segment2, segment3, segment_arm, segment7, step9, pipeline.Run.mark_not_run, pipeline.Run.arm_early_end, pipeline.arm_statuses` |
| E2-I6 | PENDING_REVIEW_GATE | E2 8 Z (i)(ii), 7 E4, 11.2 ST24 | Z (i): the trained Z model and the stage-1 checkpoint reloaded from disk (its state_sha256 checked, E2) compared tensor by tensor with torch.equal (every tensor of the state dict). | `pipeline.Run.z_run, pipeline.z_compare` |
| E2-I7 | PENDING_REVIEW_GATE | E2 4.2 D1 TEST (依次排除触发 L8、触发 L6 的窗口,保留其余全部;记录每个领域的排除数与被排除行的位置;< 60 → ST10) | Per domain the windows of positions 125-199 are taken in file order; | `damage_e2.d1_test_core, damage_e2.build_d1_test, test_data, testgate.st10_record` |
| E2-I8 | PENDING_REVIEW_GATE | E2 9 (TEST:选择冻结记录提交并推送、Owner 批准入库之后), 11.2 ST23-ST27 (TEST 不生成、不评测) | The TEST authorization requires the pushed selection freeze record of this freeze commit whose early_stop.stop is null and whose TEST list is non-empty, and the pushed approval of test_generation (no Gate 0 or Gate D record exists in E2). | `testgate.authorize, testgate._records, testgate.test_models` |
| E2-I9 | PENDING_REVIEW_GATE | E2 8 RAG (检索库、词集、打分、提示拼接) | RAG's question content is d_1 + '\n' + d_2 + '\n' + d_3 + '\n' + d_4 + '\n' + '\n' + q, the d_i the 4 library sentences (train_F.jsonl text, both batches) with the highest \|words(q) & words(d)\|, ties by library index; | `rag.Library.retrieve, rag.rag_questions, evaluate.score_qa` |
| E2-I10 | PENDING_REVIEW_GATE | E2 12 段 T | The trial parts are: the base loads, every training step of every trial stage (seed 909, 12 steps, checks at 6 and 12), every check, the forced saves and full DEV evaluations (F stage 1, F-seq, A stage 1), the reloads (with E2), the second F stage 1 without checks (E1: its state_sha256 equal to the first's), Z with (i)(ii), the RAG DEV evaluation, and the TEST-code-path evaluation of the reloaded F-seq trial end on the DEV files. | `pipeline.run_gpu_trial, pipeline.TrialParts` |
| E2-I11 | PENDING_REVIEW_GATE | E2 14 (提前结束的情形 (a)、(c);未执行的段逐条 NOT_PRODUCED;未运行的种子与阶段 NOT_RUN) | The termination check reads the committed records: every field of ARM_SPACE.json reported_values in every produced file; | `termination.check, termination.early_stop` |
| E2-I12 | PENDING_REVIEW_GATE | E2 10.1 (ρ;分母 ≤ 0 记为 UNDEFINED), 10.7 (组为空记为 EMPTY) | rho of a seed = (Acq1_end - c) / (Acq1_stage1_end - c) as exact Fractions (c = N's Acq1 on the same split) and as a float; | `metrics.rho, metrics.values, metrics.f_rep1_groups` |
| E2-I13 | PENDING_REVIEW_GATE | E2 0 (MMLU all/test parquet: 第 10 步之前只允许求 sha256 与读文件尾的行数) | The CPU smoke test and the scenario tests run without the MMLU test parquet (it is neither downloaded nor read on the CPU host); | `data.check_inputs (skip), pipeline.Run, smoke report` |

- 第 2 轮送审之前改动了文字的三条:E2-I2(注明阶段 1 的 a_0 ≥ 4/5(协议第 6.2 节,按 6.3 第 5 条为 0 步)由 `pipeline.Run.stage` 作为实现失败拒绝,PN 成立时不会出现(ST2 先停);code-reviewer 第 1 轮 MINOR)、E2-I7(下一项)、E2-I13(“记在字段 `input_skip` 中”;data-auditor 第 1 轮的措辞观察)。
- **E2-I7 交 Review Gate 二选一**(code-reviewer 第 1 轮 MAJOR 2):协议第 4.2 节写“记录每个领域的排除数与被排除行的位置(`results/st10_record.json`)”,又写某领域保留的窗口 < 60 → ST10。v1b 的 ST10 记录只在 TEST 部分之后写,所以在这个 ST10 上没有 `st10_record.json`。现在的读法(code-reviewer 给的 (b)):`--stop-record` 必填,值在停止文件与已提交并推送的第 10–12 步实验记录中(RUNBOOK 第 3.9a 节末段);另一读法 (a):在这个 ST10 上也写入并推送只含计数与位置的 `st10_record.json`。code-reviewer 第 2 轮的判断(`reviews/tree-6675008bbb46/code-reviewer_r2.md` 第四节):是对协议未写明之处的读法,不是与原文矛盾(E2 沿用的 V1-I32 已确定生成器的 ST10 写停止文件、由命令写入并提交第 10–12 步的实验记录;E2-I7 把同一做法延伸到各领域的排除值),但有保留:协议第 4.2 节的括号字面上点名了 `results/st10_record.json`,更支持 (a);因此仍列 MAJOR(不确定),交 Review Gate 二选一,不构成停下报告的矛盾(原消息 C 部分第 7 项)。Executor 没有自行在两者之间取舍(代码按 (b) 实现,是 code-reviewer 第 1 轮给的选项之一);**请 Review Gate 裁决 E2-I7 时选 (a) 或 (b)**(选 (a) 须改代码,第 10 节第 12 项)。E2-I7 为 PENDING 时 TEST 的两条命令一律拒绝。
- `pending()` 的原始输出与已提交代码上 TEST 两条命令的拒绝(`reports/impl/wc1_test_refusal.txt`,真实仓库,工作提交 1 推送之后):

```
$ git rev-parse HEAD origin/metrix-e2
463be098ac6593af15a53a9609558da2eb78c0f2
463be098ac6593af15a53a9609558da2eb78c0f2
$ env PYTHONPATH=metrix/e2/src $S/venv/bin/python -I -c "...; print('pending():', I.pending())"
pending(): ['E2-I1', 'E2-I2', 'E2-I3', 'E2-I4', 'E2-I5', 'E2-I6', 'E2-I7', 'E2-I8', 'E2-I9', 'E2-I10', 'E2-I11', 'E2-I12', 'E2-I13']
$ env PYTHONPATH=metrix/e2/src $S/venv/bin/python -m metrix_e2.test_data --inputs $S/inputs --data $W/data --out $W/test_out --stop-record $W/stop.json
...
metrix_e2.errors.ImplementationFail: IMPLEMENTATION_FAIL: TEST path refused: interpretations not yet ruled by Review Gate: E2-I1, E2-I2, E2-I3, E2-I4, E2-I5, E2-I6, E2-I7, E2-I8, E2-I9, E2-I10, E2-I11, E2-I12, E2-I13
RESULT: FAIL
exit=1
$ env PYTHONPATH= $S/venv/bin/python metrix/e2/run_e2.py test-evaluate --inputs $S/inputs --work $W/work
[2026-12-06T11:27:58Z] TEST evaluation refused before it began (nothing evaluated): IMPLEMENTATION_FAIL: TEST path refused: interpretations not yet ruled by Review Gate: E2-I1, E2-I2, E2-I3, E2-I4, E2-I5, E2-I6, E2-I7, E2-I8, E2-I9, E2-I10, E2-I11, E2-I12, E2-I13
test-evaluate stopped or refused: IMPLEMENTATION_FAIL
RESULT: FAIL
exit=1
$ find $W -mindepth 1   (files and directories written by the two commands)
exit=0
$ git status --short --untracked-files=no
exit=0
```

  (`$W` = `$S/refusal_wc1`;节选,省略处见原文件。两条命令都在已提交并推送的代码上、因 PENDING 拒绝,没有写出任何文件或目录,仓库没有变化。生成器在授权之前先做 fetch 与 `push --dry-run` 的核对(与 v1b 的顺序相同),所以这一证据须在推送之后取;code-reviewer 第 2 轮 MINOR,登记 IM2-m5。)

  pending() 非空时 TEST 的两条命令拒绝;正式运行之前须由 Review Gate 裁决这 13 条并落入代码(RUNBOOK 开头第 2 项、第 8 节 P0 第 (1) 项、第 3.1 节)。

## 8. code-reviewer 对五个问题的回答(原消息 C 部分第 8 项;原文 `reviews/tree-6675008bbb46/code-reviewer_r2.md` 第三节,对最后这个工作提交;第 1 轮的回答在 `reviews/tree-9237bfba7cc2/code-reviewer_r1.md`)

以下为摘要,行号按审查过的树 `6675008b`。

1. **学习量检查前后,参数、优化器状态与随机流是否逐位不变**:是(保留同第 1 轮)。防线在 `train.py:374-397` 的 `event()`:先记录 torch CPU/CUDA 的随机状态(`:376`,`:156-164`),只释放梯度(`:377`;下一步 `:426` 的 `zero_grad(set_to_none)` 先于 backward),记录全部可训练参数与优化器状态张量的 id 与 `_version`(`:378`,`:178-186`),在 `eval()` + `no_grad` 下检查(`:379-382`),逐项比较、不同即 `ImplementationFail`(`:385-390`);训练流不用全局随机流。证据:`tests/test_equality.py:62-72` 的 E1(逐张量 `torch.equal` 与 state_sha256)通过;段 T 以真实的 `acquisition_check` 比较 E1 的哈希(`pipeline.py:1084-1097`),冒烟试跑 PASS。保留:防线基于 `_version`,不是逐位哈希,经 `.data` 的写入防不住(登记 IM-m1);GPU 上由段 T 的 E1 核对。
2. **每个停止条件是否只读 DEV 的学习量**:是。阶段内 REACHED / OVERSHOOT / NEVER 只读检查值(`train.py:269-294`、`:297-303`),检查只对 DEV 的 learned 问句打分(`pipeline.py:592-596`);a_0 阶段 1 为 N 的 DEV Acq1(`pipeline.py:607-615`、`:711-714`),阶段 2、3 为上一阶段的终点检查值(`:716-721`);ST23、ST26 只读状态(`pipeline.py:1437`、`:1451`;`stops.py:188-193`、`:221-226`);ST25 只读两组终点检查的 Acq1(`pipeline.py:1454-1462`;`stops.py:202-218`);ST24 只读 Z 的 DEV 候选分数与张量相等性(`pipeline.py:816-879`);ST27 只读 state_sha256;ST2 只读 N 的 DEV QA 与 CB;TEST 清单只由可比较性决定(`pipeline.py:1570-1596`);D1、D2 的 DEV 值没有任何停止条件读取;ST10 在第 10 步读 TEST 的泄漏计数,是协议规定、在选择冻结之后。
3. **TEST 路径相对 v1b 有没有任何放宽**:没有。`testgate.py` 本轮没有改动:`authorize` 的第一道检查是 PENDING(`:240-249`),`verify` 先查 PENDING 并绑定记录与批准(`:252-275`),选择冻结记录须没有 stop、清单非空、每项有哈希(`:222-237`),只生成一次(`:284-288`、`:320-321`);`test_data.py:132-147` 的检查顺序与 v1b 相同,`--stop-record` 改为必填只会更严;`pipeline.test_evaluate`(`:2054-2142`)只在正式模式、依次核对代码已提交、连续性、未评过、授权,标记之前在 CPU 上核对显存与哈希,GPU 上的哈希等于 CPU 的哈希才提交标记;RAG 的 TEST 受同一道门(`rag.py:69-82`)。本轮 TEST 侧的三处改动(NOT_REACHED 的报告与核对、`test_generate_command`)都不放宽。
4. **段与段之间有没有任何等待人工输入之处**:没有。`segments_1_to_8`(`pipeline.py:1661-1693`)顺序执行,`end_segment`(`:394-403`)提交推送后立即返回;`metrix/e2` 下所有 `.py` 中没有 `input(`、`sys.stdin`、`getpass`、`time.sleep(`;`wc1_smoke.txt` 中每段结束与下一段开始的时间戳相同。唯一的停点是 TEST 之前 Owner 的批准(协议规定,不在段与段之间)。
5. **RAG 的检索库与提示里有没有任何 DEV 或 TEST 的问句、答案**:没有。检索库只有 `train_F.jsonl` 的 240 句(`rag.py:89`、`:38-41`);提示 = 4 句检索结果 + 当前被评的这一问(`rag.py:49-52`、`:55-62`),每次只放当前这一题;候选只作为续写打分,不放进提示;本轮 `rag.py` 只改了 `summary`。data-auditor 第 2 轮 C 项的独立核对:一致:检索库就是 `train_F.jsonl`(规范化哈希 `374a759c…` 等于参考值);三个演练中每个 DEV 问句(冒烟缩减后各 16 个)的 4 个库序号与独立重算相同(不一致 0);库中没有一行匹配 8 个 DEV 模板或 12 个 TEST 模板(模板取自冻结的 v1b 模板,不生成任何 TEST 问句),没有 DEV 问句与某行相同或被包含,80 个 unread fact 的实体与答案都不在库中,库中没有问号与候选列表;RAG 汇总的 `missing` 与它的计数一致(`audit/da_impl_r2_c_rag_stdout.txt`)。

## 9. 登记未修

`reports/DEFERRED_MINORS.md` 第 5 节(实现阶段):登记 **22 条**(code-reviewer 第 1 轮 5 条、data-auditor 第 1 轮 3 条、code-reviewer 第 2 轮 9 条、data-auditor 第 2 轮 2 条、Executor 自己发现的 3 条);其中 2 条已以证据处理(IM-X1、IM2-m9),其余 20 条未修或如实报告。**提请 Review Gate 裁决的 2 条**:IM-M2(= 第 2 轮 IM2-M1:E2-I7 的 (a) 或 (b),第 7 节)与 IM2-m1(E2-I4 的文字只写一次 t_reload,代码对 Z 按 2 × t_reload 前瞻:裁决 E2-I4 时按代码的写法确定文字)。协议阶段的 41 条(第 1–4 节)不变。

## 10. 上机后仍可能出问题的地方

1. **`pending()` 不为空**:E2-I1–E2-I13 都是 PENDING。没有裁决并落入代码就租卡,`formal` 跑完之后 TEST 的两条命令必然拒绝;落入代码需要一次新的、经审查的提交(RUNBOOK 开头第 2 项、第 8 节 P0)。
2. **分支没有保护**:`metrix-e2` 现在没有任何规则(`reports/impl/branch_rules.txt`)。TEST 的“只评一次”以远端分支不丢提交为前提;Owner 须在租卡之前加上禁止 force push 与删除的规则(RUNBOOK 开头第 3 项)。
3. **GPU 上的逐位相等**:Z 的 (ii)(四个候选的 FP32 分数用 `==` 比较)、E1(带检查与不带检查的同一次训练的 state_sha256 相等)与 E2–E4 在 CPU 上逐位成立;在 GPU 上依赖确定性的核(沿用 v1b 的确定性设置)。不成立即 ST24 / ST27(IMPLEMENTATION_FAIL)。段 T 的 GPU 试跑会先在同一台机器上核对 E1、E2 与 Z 的 (i)(ii),不成立即 ST20,不进入正式运行。
4. **GPU 上才有的部分没有在 CPU 冒烟中执行**:显存(冒烟中 `memory_measured` 为 false)、GPU 时钟、ST20 的显存与时间判定、预检的 0.80 × 总显存判定线、CUDA 随机流与 bf16 核(五个问题 (1) 的守卫在 GPU 上是运行时检查)。
5. **MMLU 的 test parquet 没有在 CPU 上读过**(E2-I13):冒烟与演练都跳过输入 `d2_test_source`;正式模式拒绝跳过。第 10 步读它的代码路径(D2 TEST 的生成)只在 A100 上第一次以真实文件执行(哈希在 3.4 的下载时核对)。
6. **D1 TEST 的排除**:任何领域保留的窗口 < 60 → 第 10 步 ST10(停点 C;RUNBOOK 第 3.9a 节)。CPU 上没有读 TEST,排除数只有到第 10 步才知道。
7. **时间**:上限 8.487 小时、预期 4.592 小时(不含段 T;H = 11.0;ST11 界限 9.625 小时;RUNBOOK 第 7 节,`audit/e2_compute_estimate_rev_stdout.txt`)。各段上限 / 预期(小时):段 1 0.321 / 0.321,段 2 1.012 / 0.424,段 3 0.825 / 0.383,段 4 1.514 / 0.714,段 5 0.963 / 0.425,段 6 0.825 / 0.494,段 7 1.823 / 0.628,段 8 0 / 0,TEST 1.204 / 1.204;段 T 另计(上限 0.5,约 0.380)。上限中学习量检查占 67.7%;PCIe 版 A100 可能慢于估计,由预检的实测决定(预估超过 9.625 小时即 ST11)。
8. **磁盘**:协议建议根分区 ≥ 250 GB;沿用的 `owner_setup_a100.sh`(不改)要求可用 ≥ 300 GB(退出码 3),所以 Container disk 建议 ≥ 350 GB(RUNBOOK 第 1 节)。
9. **ST9 之后的重新开始不能由代码执行**(沿用 v1b):已提交第 1 步记录之后 `formal` 与 `gpu-trial` 拒绝运行;实例崩溃或重启之后怎样继续须由 Review Gate 决定。主机名变化同样使第 1 步的机器核对拒绝(V1B-I2、V1B-I18)。
10. **git 凭据**:凭据缓存 7 天;缓存失效时 git 子进程可能在 tty 上等待输入而阻塞 `formal`(五个问题 (4))。
11. **开机脚本仍指向 v1b 的分支**:第 3.0 节 (a) 的一行从 v1b 的分支下载脚本,`(2)` 对 v1b 的分支做 `--dry-run`;E2 在 (2b) 换到 `metrix-e2` 并核对标签。漏掉 (2b) 时 Executor 在第 3.1 节的核对中发现分支不对并停下。
12. **E2-I7 的二选一**(第 7 节):Review Gate 选 (a) 时须改代码(在 ST10 的这个分支上写入并推送只含计数与位置的 `st10_record.json`),是一次新的、经审查的提交;选 (b) 时只把 E2-I7 改为 ACCEPTED。
13. **正式模式逐段复制 `gpu_clock.json` 与 `device_ledger.json` 的分支没有在 CPU 上执行**(登记 IM-m11):冒烟没有 GPU 时钟;上机后第一个段结束时第一次执行;终止前核对确认两个文件存在。
14. **TEST 上 NOT_REACHED 比较的 DEV 值在标记之后才读**(code-reviewer 第 2 轮 MINOR,登记 IM2-m2):有做法不可比较而仍进入 TEST 时(例如场景 6、8、9),若选择冻结记录中缺少或有重复的同一比较,`test_result_content` 报 `ImplementationFail` → BLOCKED,唯一一次 TEST 就此用掉。按构造两边来自同一组 statuses,风险低;这条端到端路径没有在冒烟或演练中执行(IM2-m3)。
15. **E2-I4 的文字与代码**(登记 IM2-m1):代码对 Z 的 ST7 前瞻按 2 × t_reload,E2-I4 的文字只写一次;Review Gate 裁决 E2-I4 时按代码的写法确定文字,落入代码时一并改。

## 11. Owner 上机需要执行的全部步骤

按 `RUNBOOK_A100_E2.md` 第 8 节的停点顺序(括号内为手册章节):

1. **P0 租卡之前**(开头“五个前提”、第 4 节、第 8 节 P0):(1) Review Gate 对 E2-I1–E2-I13 作出裁决,并在 CPU 环境中落入代码(`pending()` 为空;第 3.1 节的核对打印 `pending: None`);(2) 批准租卡与 H = 11.0 小时,由 Executor 写成 `approvals/02_gpu_rental.md` 并推送;(3) 给 `metrix-e2` 加上禁止 force push 与删除的规则(例如加入规则集 28279713 的目标分支),再查一次;(4) 推送冻结标签:`git fetch origin metrix-e2; git tag metrix-e2-frozen 5d9cd85cc5c48da42571060f4b583b65f3584b1f; git push origin metrix-e2-frozen`;(5) 可事先以有条件的形式批准 TEST 生成与评测(第 4 节)。
2. **P1 开机**(第 1 节、第 3.0 节):租满足第 1 节的机器(NVIDIA A100 80GB,CUDA Version ≥ 13.0,Container disk 建议 ≥ 350 GB 使根分区可用 ≥ 300 GB,内存 ≥ 64 GB,以 root 登录)。在终端中粘贴第 3.0 节 (a) 的**一行**(只含 ASCII;不要粘贴脚本全文):

   ```bash
   cd ~ && { command -v curl >/dev/null 2>&1 || { apt-get update -y && apt-get install -y --no-install-recommends ca-certificates curl; }; } && curl -fsSL -o owner_setup_a100.sh https://raw.githubusercontent.com/leotree2020/OpenMythos/metrix-e1-v1b-protocol-v1/metrix/e1-v1b/scripts/owner_setup_a100.sh && sha256sum owner_setup_a100.sh && bash owner_setup_a100.sh
   ```

   非 0 退出 → 停止、退租。以 0 退出 → 依次粘贴第 3.0 节 (b) 的六次:(1) `cd ~/OpenMythos`、`git config user.name "<github-user-name>"`、`git config user.email "<commit-email>"`、`git config --global credential.helper 'cache --timeout=604800'`;(2) 单独一行 `git push --dry-run origin metrix-e1-v1b-protocol-v1`(输入 GitHub 用户名与有 Contents 写权限的 token);(2b) `cd ~/OpenMythos`、`git fetch origin metrix-e2`、`git checkout metrix-e2`、`git branch --show-current`、`git rev-parse HEAD`、`git ls-remote origin refs/tags/metrix-e2-frozen`(预期 `5d9cd85cc5c48da42571060f4b583b65f3584b1f	refs/tags/metrix-e2-frozen`),然后单独一行 `git push --dry-run origin metrix-e2`;(3) `source ~/.bashrc`、`tmux new -s metrix`;(4) 在 tmux 中 `cd ~/OpenMythos && claude`,按提示登录。然后把本次的运行指令交给 Executor,从第 3.0 节 (c) 的变量文件与第 3.1 节的核对开始。
3. **停点 T**(第 3.6 节):`gpu-trial` 为 PASS 时不需要操作。为 BLOCKED(ST20)或第 1 步的机器核对拒绝时:读报告,决定换机器重做(从 P1 开始,重做之前把对 `gpu_trial_redo` 的批准交给 Executor 入库)或停止 E2;同一台机器上不得重做。
4. **段 1–8 之间**(第 3.7 节):不需要任何操作,程序不等待;不要在 A100 的克隆中做 git 操作。
5. **停点 A**(第 5 节):`formal` 带停止码停止(ST23–ST27 除外)、不带停止码停止或崩溃 → 读报告;带停止码时终止前核对推送之后同意终止机器;不带停止码时等 Review Gate 确认之后再同意终止。
6. **停点 E**(ST23–ST27;第 9 步已执行、TEST 不生成):不需要对 TEST 作决定;终止前核对(PASS_EARLY_STOP)推送之后明确同意终止机器。
7. **停点 B**(第 3.8 节、第 4 节):`formal` 以 `RESULT: PASS` 结束 → 读报告与 Review Gate 的意见,三选一:批准 TEST 生成与评测;分两次批准;或不批准 TEST(Executor 写 `test_declined`)。等待期间机器继续计费。
8. **停点 C**(第 3.9a、3.11 节、第 6 节):TEST 评测结束或 TEST 路径上的停止(含 D1 TEST 某个领域保留的窗口 < 60 的 ST10)→ 读报告(D1 TEST 每个领域的保留数、排除数与位置);终止前核对推送之后明确同意终止机器。
