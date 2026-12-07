# IMPLEMENTATION REPORT · METRIX-E2B

| 项 | 值 |
|---|---|
| 指令 | 停点 1 的裁决与继续任务(`tasks/E2B_STOP1_RULING_OWNER_MESSAGE.md`,原文)及其沿用的原消息 C、D 部分(`tasks/E2B_THREE_IN_ONE_OWNER_MESSAGE.md`,原文);两者的批准原文入库为 `approvals/01_implementation_task_order.md`(提交 `8537c59df6a79dcbc889a03f4b74dfb32c43d9ba`) |
| 状态 | **IMPLEMENTATION_READY**(原消息 D 部分停点 2);停下,等待 Review Gate 与 Owner |
| 分支 | `metrix-e2`;只做普通推送,没有 force push,没有推送标签,没有 PR |
| 冻结提交 | `89c64b089e7917541cfb36f6dc6daad5dfad1f1d`(`PROTOCOL_FROZEN` 提交 `c97a87e2337c29aba19e254612f5462a8d43fae8`);五个冻结文件与 `PROTOCOL_FROZEN` 在本阶段没有改动(`reports/pushes/impl_final_checks.txt`) |
| 运行环境 | Claude Code 云端容器(主机名 `vm`,CPU only,没有 GPU);代码、测试、冒烟与演练用 `$S/venv`(CPython 3.13.18,`metrix/e1-v1b/requirements.lock`);冒烟模型是 `models.smoke_config` 的随机初始化同构小模型。`$S` = `/tmp/claude-0/s/448800666423/scratchpad`(仓库之外的会话临时目录) |
| 本阶段没有做的事 | 没有下载或加载模型权重(只用分词器与 `config.json`);没有训练真实模型;没有生成或读取任何 TEST(冒烟与演练 normal 的“合成 TEST 阶段”用合成数据,不是 TEST;MMLU 的 test parquet 没有下载,冒烟与演练以 `--skip-input d2_test_source` 跳过,E2-I13 沿用);没有使用 GPU |
| 改动范围 | 只在 `metrix/e2b/` 下新加文件;没有改协议文件、四个 JSON、`PROTOCOL_FROZEN`、`metrix/e2/`、`metrix/e1-pilot/`、`metrix/e1-v1/`、`metrix/e1-v1b/`、`metrix/sandbox/` 与两个 agent 定义(`reports/pushes/impl_final_checks.txt`) |
| 本报告 | 报告提交,不送审查(原消息 C 部分第 7 项:RUNBOOK、报告、证据提交不送审) |

路径约定:下文路径相对于 `metrix/e2b/`(另注明者除外)。

## 1. 提交

本任务(停点 1 的裁决与继续任务)的全部提交,按时间顺序:

| # | 提交 | 内容 | 审查 | 推送记录 |
|---|---|---|---|---|
| 1 | `a3ffd98f67e7bbd525546eac8ea66c90b6f40f63` | 证据提交:停点 1 的裁决原文(`tasks/E2B_STOP1_RULING_OWNER_MESSAGE.md`) | 不审查(记录) | `reports/FREEZE_REPORT.md` 第 2 节 |
| 2 | `89c64b089e7917541cfb36f6dc6daad5dfad1f1d` | **冻结提交**(协议、四个 JSON 与各轮审查记录) | 原消息 B 部分(`reports/FREEZE_REPORT.md` 第 3 节) | 同上 |
| 3 | `c97a87e2337c29aba19e254612f5462a8d43fae8` | `PROTOCOL_FROZEN` | 不审查 | 同上 |
| 4 | `ffda5d9d86c5139a9b3b63b478156e396b11863b` | 冻结报告 | 不审查 | 同上 |
| 5 | `8537c59df6a79dcbc889a03f4b74dfb32c43d9ba` | C 部分 1:`approvals/TEMPLATE.md`(复制 E2 的)与 `approvals/01_implementation_task_order.md`(裁决 B 部分第 2 项) | 不审查(记录) | `reports/pushes/impl_final_checks.txt`(远端分支包含它) |
| 6 | `45b50f6a73ce397ba0dcb554d62f0936b8359e79` | C 部分 2–5,**工作提交 1**:代码(`src/metrix_e2b/`、`run_e2b.py`)、测试、`.gitignore`、`SUBMISSION_NOTE.md`、三个生成脚本、CPU 上的全部运行证据(pytest、函数级比较、冒烟、`gpu-trial --smoke`、演练的输入与 bundle);= 审查过的暂存树 `f717a174ea0e497db42c1cc14c47c06cbf73c7cf` 加两轮审查记录(`reviews/tree-8e2790a14e1d/`、`reviews/tree-f717a174ea0e/`、`audit/da_e2b_impl_r1_*`、`audit/da_e2b_impl_r2_*`) | code-reviewer 2 轮、data-auditor 2 轮(第 3 节) | `reports/pushes/impl_wc1_push.txt` |
| 7 | `48776e1011c72f51b084b3d34db8a03429959ad4` | C 部分 6,文档提交:`RUNBOOK_A100_E2B.md`、`SUBMISSION_NOTE.md` 重新生成(加 RUNBOOK 一行)、手册的核对(`reports/impl/runbook_checks.py` 与输出 `runbook_checks.txt`)、手册与 E2 手册的逐行差异(`reports/impl/runbook_diff_vs_e2.txt`)、已提交代码上 TEST 两条命令的拒绝(`reports/impl/wc1_test_refusal.txt`)、工作提交 1 的推送记录 | 不审查(原消息 C 部分第 7 项) | `reports/pushes/impl_docs_push.txt` |
| 8 | 本提交 | 报告提交:本报告、文档提交的推送记录(`reports/pushes/impl_docs_push.txt`)、最终核对(`reports/pushes/impl_final_checks.txt`)、code-reviewer 第 2 轮最后一条 MINOR 所指输出的完整版(`reports/impl/step0_r2_diffstat_full.txt`,第 3 节);RUNBOOK 第 5.5 节补写文件名冲突的核对方法(第 11 节末)与补写后的手册核对 `reports/impl/runbook_checks_report_commit.txt`;`SUBMISSION_NOTE.md` 重新生成(只有 RUNBOOK 一行变:sha256 `e03f2c05…`,行数 +153 −155;同一文件记有差异) | 不审查(RUNBOOK 与报告都不送审) | — |

C 部分的提交上限 7 个(批准 1、工作 ≤ 3、文档 1、报告 1、修正 1):用了 4 个(批准 1、工作 1、文档 1、报告 1)。工作提交只用了 1 个;审查后的修正提交没有使用(第 1 轮的修正在送审第 2 轮之前并入暂存树,第 2 轮审查的就是提交的树)。第 2 轮两份审查都没有 BLOCKER 与 MAJOR(code-reviewer PASS,data-auditor PASS),所以没有修正。

## 2. 实现了什么(原消息 C 部分第 2–3 项)

- 代码:`src/metrix_e2b/`(32 个 `.py` 文件),入口 `run_e2b.py`(命令与 E2 相同:`gpu-trial`、`formal`、`smoke`、`test-generate`、`test-evaluate`、`termination-check`;第 10 步的 TEST 生成器也可写作 `python -m metrix_e2b.test_data`);从 METRIX-E2 的提交 `45a0c52976aaa5ebb85e4253b555c6af866fc104`(`metrix/e2/src/metrix_e2/`、`run_e2.py`、`tests/`,含试跑显存补丁)复制后修改。每个文件的来源、来源 sha256、“原样复制 / 改写 / 新写”、改动理由与改动的单元:`SUBMISSION_NOTE.md`(由 `reports/impl/make_submission_note.py` 从暂存区生成;工作提交 1 中原样复制 15、改写 26、新写 1,共 42 个文件;.py 单元与 E2 相同 804、改 117、新 33、删 3)。改动之外的函数与 E2 的对应函数逐字相同:`reports/impl/func_identity_stdout.txt`(`reports/impl/func_identity.py`;逐单元 SAME / CHANGED / NEW / REMOVED 与每个改动单元的 diff;`COUNTS: CHANGED 117, NEW 33, NEW file 1, REMOVED 3, SAME 804`)。开机沿用 `metrix/e1-v1b/scripts/owner_setup_a100.sh` 与 `metrix/e1-v1b/requirements.lock`(照原路径使用,不复制、不改)。
- 原消息 C 部分第 2 项所列各项(经裁决 A 部分修改)的实现位置:

| 改动的内容 | 代码 |
|---|---|
| 检查的调度:粗检每 6 步(两批各一组);第一次 T ≤ a < 4/5 的粗检之后每步一次逐步检查(只打目标批);a_0 ≥ T 时从第 1 步起逐步检查;a_0 ≥ 4/5 为 0 步;T 阶段 1 为 2/5、阶段 2、3 为 1/5(精确有理数,读法 h) | `train.CheckSchedule`(`kind`、`record`、`after_step`)、`train.checks_after_step`、`train.target_value`、`train.train_stage`;T、粗检间隔、S_max 由 `contract_e2` 从冻结的 `ARM_SPACE.json` 读出并与协议原文核对 |
| 停止:s* = 逐步检查第一次 a ≥ 4/5 的步(REACHED),紧跟一次另一批的打分(P1);粗检 a ≥ 4/5 为 COARSE_JUMP(NOT_REACHED;照常保存 checkpoint 并做完整 DEV 评测,不参与比较,读法 b);到 S_max 没有则 NEVER,不在 S_max 处另加检查(读法 a);没有超调上限 | `train.CheckSchedule.record`、`train.checks_after_step`;`pipeline.Run.stage`、`Run.save_and_evaluate`、`pipeline.end_check_of`(终点检查:REACHED 为 s* 的逐步检查与另一批的打分;COARSE_JUMP 为该次粗检) |
| 每批各自成组打分(P1;裁决 A 第 1 项) | `evaluate.acquisition_check`(参数 `groups`,每组各自成批打分);`pipeline.check_groups`;`pipeline.Run.acquisition_check` |
| 状态与停止码:ST23(F 阶段 1 某种子 NEVER 或 COARSE_JUMP)、ST26(F-seq 某种子 NEVER 或 COARSE_JUMP)、其余做法内提前结束;ST24、ST25 的定义不变 | `stops.st23`、`stops.st26`(只改文字);`pipeline.segment2`、`segment3`、`segment_arm`、`segment7`、`Run.arm_early_end`、`Run.mark_not_run` |
| a_0:阶段 1 为 N 的 DEV 值,阶段 2、3 为起点的终点检查中目标批的值(第 6.2 节) | `pipeline.Run.stage1_a0`、`Run.start_entry`、`Run.zero_step` |
| 估算与预检:ST7 的前瞻按 t_coarse 与 t_fine(E2B-I2);ST11 按两种检查的实测(t_coarse、t_fine 各取 F、A 的较大者,读法 e,E2B-I6);预检的显存窗口分粗检与逐步检查 | `pipeline.Run.stage_seconds`;`pipeline.step2`、`pipeline.preflight_probe`;`compute.st11_estimate`、`compute.preflight_memory_check` |
| Z:30 步,第 6、12、18 步粗检,不转逐步、不按检查值停止;(ii) 按组与阶段 1 终点检查的对应组比较(E2B-I4,读法 c) | `pipeline.Run.z_run`、`pipeline.z_compare_groups`、`pipeline.z_compare` |
| 段 T:各部分第 6、12 步粗检、第 7–11 步强制做目标批的逐步检查(读法 d,E2B-I5);Z 只在第 6、12 步粗检 | `pipeline.trial_spec`、`pipeline.Trial`、`pipeline.TrialParts`、`pipeline.run_gpu_trial` |
| 记录字段:每次检查的种类(粗检、逐步检查、另一批的打分)、所打的批、值与每个被打分 fact 的 Score;run 记录的 stop(outcome、switch_step、threshold;没有 q0 与 τ_OS);预检的检查同样记录 Score(第 1 轮 data-auditor 的 BLOCK) | `pipeline.Run.acquisition_check`、`Run.stage`、`pipeline.preflight_probe`、`pipeline.step2` |
| 冻结文件核对的路径与哈希 | `frozen_e2`(`metrix/e2b/PROTOCOL_FROZEN`、`METRIX_E2B_PROTOCOL.md`、版本 e2b;五个 sha256 与冻结提交的 git 对象核对,ST12 (2));`contract_e2` |
| 改名 | 路径 `metrix/e2b`、包名 `metrix_e2b`、入口 `run_e2b.py`、手册名 `RUNBOOK_A100_E2B.md`、提交说明前缀 `metrix: E2B`、记录中的实验名 `METRIX-E2B-<part>-<时间>`;数据标识不改名(读法 g) |

- 没有改的:TEST 路径(`testgate.py`、`test_data.py`、`leakage.py`、`termination.py` 中与 TEST 有关的检查、`pipeline.test_evaluate`)只改名称与路径,检查与顺序不变(第 8 节问题 (4));数据生成、两批划分、复习取句、RAG、指标与统计、相等性核对 E1–E4 的实现与 E2 相同(`func_identity_stdout.txt`)。

## 3. 审查(原消息 C 部分第 7 项;各最多 2 轮)

| 轮 | 被审查的树 | code-reviewer | data-auditor(只作参考,`metrix/CLAUDE.md` 第 10 节) | 记录 |
|---|---|---|---|---|
| 1 | `8e2790a14e1d0731113012a8697418c4ab0f2334` | PASS(0 BLOCKER、1 MAJOR、12 MINOR;五个问题的回答) | **BLOCK**(唯一原因:预检(段 1 第 2 步)F、A 各一次粗检与一次逐步检查只记录值,没有逐 fact Score(协议第 12、14 节);D1 normal 比对 15722 / 不一致 0 / 缺项 4,D2 st23_coarse_jump 1594 / 0 / 4,缺项都是这 4 次检查的 Score;D3、D5、D6 一致) | `reviews/tree-8e2790a14e1d/`;`audit/da_e2b_impl_r1_*` |
| 2(最后一轮) | `f717a174ea0e497db42c1cc14c47c06cbf73c7cf` | **PASS**(0 BLOCKER、0 MAJOR;新的 MINOR 6 条,沿用第 1 轮已登记的 MINOR 9 条,理由全部接受;第 1 轮的 MAJOR 与 data-auditor 的 BLOCK 已解决;五个问题的回答) | **PASS**(D1–D7 全部一致;两个演练与预期一致;敏感性检验:同一套核对用在第 1 轮的 bundle 上,报出的只有第 1 轮修改过的项) | `reviews/tree-f717a174ea0e/`;`audit/da_e2b_impl_r2_*` |

- 第 1 轮各条的处理:`reviews/tree-f717a174ea0e/R1_HANDLING.md`(已修:data-auditor 的 BLOCK → `pipeline.preflight_probe` 返回所打各批的值与每个被打分 fact 的 Score,`pipeline.step2` 写入 `preflight_record.json: preflight.runs.<F/A>.checks` 时保留 `scores`、只写存在的键;code-reviewer CR-1(MAJOR,证据树与被审查的树不同)→ 第 2 轮全部证据在修复之后对暂存的代码重新运行,`step0_tools.txt` 记下每个证据的树与被审查的树在代码上的 `git diff`(空);CR-6、CR-11(部分)、CR-13 与 data-auditor 的措辞观察;登记不修 13 条,第 9 节)。全部改动:`reviews/tree-f717a174ea0e/review_input_r1_to_r2.diff`(`git diff 8e2790a1 f717a174 -- <代码与生成脚本>`)。
- 第 2 轮的运行证据全部在第 1 轮的修正之后、对暂存的代码重新运行(第 4–6 节):pytest 与函数级比较在 write-tree `49680a37…`,冒烟、gpu-trial 冒烟与演练在 `01b0853c…`;两者与被审查的树 `f717a174` 在代码路径上的 `git diff --stat` 都为空(`reviews/tree-f717a174ea0e/step0_tools.txt`;data-auditor 第 2 轮 D5c 独立确认三棵树的 7 个代码路径是同一组对象)。第 1 轮读到的证据原样保存在 `reviews/tree-8e2790a14e1d/r1_evidence/`(`SHA256SUMS.txt`)。
- 每轮调用前比对了仓库中 agent 定义与已加载定义的 tools 行(各轮目录的 `step0_tools.txt`:两轮都相同,code-reviewer “Read, Grep, Glob”,data-auditor “Read, Grep, Glob, Write, Bash”);调用文字原文在各轮目录的 `*_invocation.txt`,第一句为 `metrix/CLAUDE.md` 第 5 节第 6 条规定的句子;子代理实际收到的文字与调用文件逐字相同(`*_prompt_check.txt`:四次都是 `EQUAL`,调用文件多一个结尾换行);审查原文由脚本从子代理的记录中原样取出(`*_extract_stdout.txt`,含 sha256;第 2 轮 code-reviewer `3693ce2f…`、data-auditor `5e907e6f…`),没有改写。
- code-reviewer 第 2 轮的最后一条 MINOR(`step0_tools.txt` 第 8–11 行的 `git diff --cached --stat HEAD` 输出被截断,命令行上没有写出截断方式):原命令是 `git diff --cached --stat HEAD | tail -3`,回显的命令行漏写了 `| tail -3`;审查输入不改,本提交补记同一比较的完整输出 `reports/impl/step0_r2_diffstat_full.txt`(提交 8537c59 的树对被审查的树 f717a174,56 个文件、21536 行插入,与截断的汇总行相同)。
- data-auditor 第 2 轮写入的文件只有 `audit/da_e2b_impl_r2_*`(16 个;运行后的 `git status --short` 在其原文末尾);没有 import 或复制 Executor 的代码。它读了 Executor 工作目录中生成的非 TEST 数据(冒烟与演练的 `data/`,先核对 sha256 等于冻结参考值),读过的 TEST 阶段只有冒烟与 normal 中合成的部分。

## 4. 测试(原消息 C 部分第 4 项)

审查过的暂存树 `f717a174ea0e497db42c1cc14c47c06cbf73c7cf` 的代码(测试运行时的 write-tree `49680a37a2144bd668db8e99031fe3c030d7d2b8` 与它在代码上相同:`reviews/tree-f717a174ea0e/step0_tools.txt`):`reports/impl/wc1_pytest.txt`

```
$ /tmp/claude-0/s/448800666423/scratchpad/venv/bin/python -m pyflakes metrix/e2b/src metrix/e2b/run_e2b.py metrix/e2b/tests metrix/e2b/reports/impl
exit=0
$ /tmp/claude-0/s/448800666423/scratchpad/venv/bin/python -B -m pytest -v -rP -p no:cacheprovider metrix/e2b/tests
======================== 70 passed in 109.33s (0:01:49) ========================
exit=0
```

共 70 个测试(E2 的 55 个改到新规则,另加 15 个;CPU,合成数据与随机初始化的冒烟模型;没有权重,没有 TEST):

| 文件 | 个数 | 内容 |
|---|---|---|
| `tests/test_e2b_rules.py`(新写) | 9 | (1) 转逐步的三种情形:粗检 a ≥ T 后此后都是逐步检查(1a)、起点 a_0 ≥ T 从第 1 步起逐步(1b)、起点 a_0 ≥ 4/5 为 0 步(1c);(2) COARSE_JUMP 的判定(2a)、REACHED 与 NEVER(2b)、检查事件在训练步之后的顺序(2c);(3) 同一步上,目标批单独打分与粗检中该批那一组的行、分数与 a 逐元素相等(test_3);(5) SB2 重放(test_5);(6) METRIX-E2 正式运行 F-stage1-202 的重放(test_6) |
| `tests/test_equality.py` | 8 | E2 的 5 个(E1 带检查与不带检查逐张量 `torch.equal`、E2 重载、E4 两个、Z 的学习率 0)与 (4) 的 3 个:4a 转逐步并逐步检查的训练与不带检查的训练在相同步数逐张量 `torch.equal`;4b 从第 1 步起逐步检查到 S_max;4c 段 T 的强制逐步检查与 E1 的重跑 |
| `tests/test_scenarios.py` | 12 | 场景 01–09(E2 的,改到新规则)与新加的 10(F 阶段 1 种子 COARSE_JUMP → ST23)、11(F-rep4 中间种子 COARSE_JUMP → 做法内提前结束);(2) 的三种后果:ST23(场景 10)、ST26(场景 05,F-seq 种子 101 COARSE_JUMP)、其余做法的提前结束(场景 11) |
| `tests/test_testgate.py` | 28 | E2 的 TEST 路径测试(当前状态以 PENDING 拒绝全部 TEST 路径;两条命令作为子进程拒绝且不写任何东西;授权、ST23–ST27 与空清单的拒绝、ST10 记录只写一次、标记、只评一次、IB-47、IB-24、检出须为远端最新提交、计数格式、标记之前的完整性核对等) |
| `tests/test_rag_and_d1_test.py` | 5 | RAG 检索的确定性、RAG 在正式模式之外拒绝 TEST、D1 TEST 的排除与 ST10 |
| `tests/test_metrics_not_reached.py` | 3 | NOT_REACHED 的比较在 DEV 与 TEST 上的写法、终止前核对、统计计划 |
| `tests/test_trial_memory.py` | 5 | 试跑的显存补丁;E2B 的第一次试跑不需要 `gpu_trial_redo` 的批准;试跑被 BLOCKED 之后换机器重做的规则 |

(5)(6) 两个重放的输出(`wc1_pytest.txt` 的 PASSES 部分,原文):

```
(5) SB2 replay with the exact T (stage 1 2/5, stage 2 1/5, stage 3 1/5; s_max {'F-stage1': 160, 'F-seq.stage2': 120, 'F-rep4.stage2': 200, 'F-rep1.stage2': 150, 'F-cons.stage3': 60, 'A-stage1': 160, 'A-seq.stage2': 120}):
  F-stage1-707  switch at coarse check 5 (step 30); s* 75, stop value 13/16 = 0.8125: equal to SB2's (step 75, 13/16); per-step steps without a record (between recorded values below 0.80): 25
  F-seq-707     switch at coarse check 5 (step 30) (SB2: a coarse check crossed 0.80 at step 48, 199/240); s* under E2B in 43..48 (not recorded; no equality asserted)
  F-cons-707    switch at the start (a_0 >= T), per step from step 1; s* 12, stop value 97/120 = 0.8083: equal to SB2's (step 12, 97/120); per-step steps without a record (between recorded values below 0.80): 5
  F-rep4-707    switch at coarse check 6 (step 36); s* 69, stop value 4/5 = 0.8000: equal to SB2's (step 69, 4/5); per-step steps without a record (between recorded values below 0.80): 25
  F-rep1-707    switch at coarse check 5 (step 30); s* 55, stop value 13/16 = 0.8125: equal to SB2's (step 55, 13/16); per-step steps without a record (between recorded values below 0.80): 20
  F-stage1-808  switch at coarse check 5 (step 30); s* 67, stop value 4/5 = 0.8000: equal to SB2's (step 67, 4/5); per-step steps without a record (between recorded values below 0.80): 30
  A-stage1-707  switch at coarse check 4 (step 24); s* 52, stop value 197/240 = 0.8208: equal to SB2's (step 52, 197/240); per-step steps without a record (between recorded values below 0.80): 20
  A-seq-707     switch at coarse check 5 (step 30) (SB2: a coarse check crossed 0.80 at step 48, 203/240); s* under E2B in 43..48 (not recorded; no equality asserted)
  F-stage1-909  switch at coarse check 5 (step 30); s* 65, stop value 193/240 = 0.8042: equal to SB2's (step 65, 193/240); per-step steps without a record (between recorded values below 0.80): 25
  the 7 runs with a per-step first a >= 0.80: s* and stop value equal SB2's: 7 / 7
```

```
(6) E2 formal F-stage1-202 (E2: checks every 12 steps, every 3 after a >= 0.50; OVERSHOOT at step 69, a 209/240):
  E2B: a_0 11/48 < T 2/5; recorded coarse steps 12 (13/48), 24 (1/3), 36 (39/80); step 30 not recorded -> the switch is at coarse check 5 (step 30) or 6 (step 36)
  per-step checks from step 31 or 37; recorded below 0.80 up to step 66 (47/60 = 0.7833), step 69 209/240 = 0.8708; s* in [67, 68, 69]; outcome REACHED (no overshoot limit); COARSE_JUMP impossible (every recorded coarse value < 0.80); stop value 209/240 if s* = 69, otherwise unrecorded (>= 0.80; the record bounds it no further)
  schedules the record allows: 6
```

- 重放的前提(冻结报告第 4 节第 11–15 项登记的 data-auditor 注意事项):没有记录的步夹在两个 < 0.80 的记录值之间时视为 < 0.80;输出逐个运行写明这样的步数(“per-step steps without a record”)。SB2 的 7 个运行在新规则下的 s* 与停止值都等于 SB2 的记录(7 / 7;裁决 A 第 6 项的等值断言成立,没有不同,所以没有停下)。F-seq-707、A-seq-707 在 SB2 中是粗检直接越过 0.80(第 48 步),新规则下在第 5 次粗检(第 30 步)转入逐步,s* 在 43–48 之间,不作等值断言。METRIX-E2 正式运行的 F-stage1-202(在 E2 中第 69 步 OVERSHOOT,停止码 ST23)在新规则下为 REACHED,s* ∈ {67, 68, 69},不会 COARSE_JUMP。
- 数据审计的独立复算:data-auditor 第 1、2 轮的 D6 用自己的脚本从 SB2 与 E2 的记录重算这两个重放,与上面的输出逐项一致(第 3 节)。

## 5. 冒烟(原消息 C 部分第 5 项)

`reports/impl/wc1_smoke.txt`(第 1 轮的修正之后、对暂存的代码重新运行,2026-12-07 14:34:44–14:43:27 UTC;冒烟仓库的 bundle 与 `smoke_report.json` 在 `reports/impl/wc1_smoke/`)。数值是冒烟值(检查值为设计值,E2B-I1),不是结果;冒烟的每批打分条数为 2(`eval_units` 2:粗检两组共 4 条 Score,逐步检查与另一批的打分各 2 条)。

- 段 T(`gpu-trial` 的代码路径,冒烟模型):`GPU trial: PASS`(`decision.problems` 为空;`memory_measured` 为 false,CPU 上没有显存)。另以命令 `gpu-trial --smoke` 单独运行:`gpu-trial (smoke): PASS`;在已用过的 `--work` 里重跑被拒绝(`IMPLEMENTATION_FAIL`,exit=1)(`reports/impl/wc1_gpu_trial_smoke.txt`)。
- 段 1–8:第 1–9 步全部走完,八段依次结束(每个 run 记录各自提交推送,段末再无新内容:“equal to HEAD, nothing to commit”);预检(冒烟)`t_coarse 0.36 s, t_fine 0.19 s`,预检的两次检查记录了 Score;第 3 步的 ST2 在冒烟中只记录“would stop”(冒烟值,`smoke_recorded_stops`);F 阶段 1 三个种子 REACHED at step 32(a_0 4/15,第 12 步粗检转逐步);Z 三个种子 (i) 成立、(ii) 三次粗检 0 个不等;F-seq、A-seq 第 6 步粗检转逐步、第 19 步 REACHED;F-rep4 第 26 步、F-rep1 第 22 步;F-cons a_0 139/240 ≥ T,从第 1 步起逐步,第 12 步 REACHED;A 阶段 1 第 31 步;段 3 末 ST25 的遗忘量 53/240(≥ 1/10,不停止);第 9 步七个做法都可比较,TEST 清单 21 个 checkpoint;没有 NOT_RUN,没有做法内提前结束。
- TEST 的拒绝路径(`smoke_report.json` 的 `refusals`):有 PENDING 的解释时授权拒绝(原因 “interpretations not yet ruled by Review Gate: E2B-I1, E2B-I2, E2B-I3, E2B-I4, E2B-I5, E2B-I6”);TEST 只在正式模式评测(`evaluate_test`、RAG 的 TEST 都拒绝);两条命令(TEST 生成器、`test-evaluate`)作为子进程都拒绝且不写任何东西。已提交代码上的拒绝(停在 PENDING)见第 7 节末与 `reports/impl/wc1_test_refusal.txt`。
- 合成 TEST 阶段:D1 TEST 的合成排除(沿用 E2 的 `synthetic.SYNTHETIC_EXCLUSIONS`);第 10–12 步的记录写出并推送;最终的终止前自检 `PASS`。
- 结论:`smoke completed: NOT_TESTED`(冒烟不构成结论),`RESULT: PASS`,exit=0;终止前自检 `result: PASS`(核对 37 个文件,problems 0);耗时 8 分 43 秒(`real 8m43.361s`);冒烟仓库 36 个提交,bundle sha256 `6cc6349e…`,`smoke_report.json` sha256 `29c66ad1…`。

## 6. 终止前核对的演练(原消息 C 部分第 5 项;data-auditor 用自己的脚本)

输入由实现自己的代码在 CPU 上生成(`reports/impl/drills/make_drill_inputs.py`,输出 `make_drill_inputs.txt`;bundle `normal.bundle`、`st23_coarse_jump.bundle`,sha256 `9e8277b7…`、`383281b8…`)。normal 是 `run_e2b.py smoke` 的完整运行(段 T、段 1–8、第 1–9 步、TEST 命令的拒绝、合成的 TEST 阶段、第 10–12 步);st23_coarse_jump 是段 1–8 按 formal 的停止处理运行,只把 F 阶段 1 种子 202 的设计值改为第 6 步之前 Acq1 64/240、从第 6 步起 200/240,使第一次粗检(第 6 步)a ≥ 4/5。

| 演练 | 预期 | Executor 自检(`make_drill_inputs.txt`) | data-auditor 第 2 轮 | 比对项数 | 不一致数 | 清单缺项数 | 原始输出 |
|---|---|---|---|---|---|---|---|
| normal(正常结束) | PASS | PASS(problems 0;HEAD `686a101b…`) | PASS | 15753 | 0 | 0 | `audit/da_e2b_impl_r2_a_termination_stdout.txt`、`audit/da_e2b_impl_r2_drill_normal.json` |
| st23_coarse_jump(COARSE_JUMP 触发的 ST23) | PASS_EARLY_STOP | PASS_EARLY_STOP(problems 0;NOT_PRODUCED 4 项,NOT_RUN 21;HEAD `d6f47fc3…`) | PASS_EARLY_STOP(NOT_PRODUCED 8 项,NOT_RUN 21) | 1617 | 0 | 0 | 同上,`audit/da_e2b_impl_r2_drill_st23_coarse_jump.json` |

- 原始输出(`audit/da_e2b_impl_r2_a_termination_stdout.txt`,data-auditor 的原文转引):`-- normal: result PASS (expected PASS); compared 15753, mismatches 0, missing 0, NOT_PRODUCED 0, NOT_RUN 0; clone HEAD 686a101b22220bdbb037a3ff78d09fa480464af0`;`-- st23_coarse_jump: result PASS_EARLY_STOP (expected PASS_EARLY_STOP); compared 1617, mismatches 0, missing 0, NOT_PRODUCED 8, NOT_RUN 21`;`RESULT D1+D2: PASS`。
- st23_coarse_jump 的要点(D2 的 16 项全部一致):F-stage1-202 的 a_0 4/15 < 2/5,只有第 6 步一次粗检,两批都有值与 Score,Acq1 5/6 ≥ 4/5;停止字段 COARSE_JUMP / NOT_REACHED,第 6 步,s* 为空,终点检查就是这次粗检;第 6 步保存 checkpoint(F-stage1-202@6),完整 DEV 评测入库;ST23 在段 2,段为 1、2、8;NOT_RUN 21 个(F-stage1-303、Z-202、Z-303 与段 3–7 的全部运行),每条写明触发的运行 F-stage1-202、原因 COARSE_JUMP、停止码 ST23;TEST 清单为空,`early_stop.stop` 为 ST23,最终状态 NOT_REACHED;第 10–12 步为 NOT_PRODUCED;任何提交中都没有 TEST 文件。
- NOT_PRODUCED 的计数:Executor 4 项、data-auditor 8 项(段 3–7 加第 10、11、12 步),计数粒度不同,内容相同(两轮相同;登记,第 9 节)。
- 其余各项(第 2 轮,全部一致):D3 检查规则的重放(冒烟 3316 / 0 / 0、normal 3316 / 0 / 0、st23 386 / 0 / 0;每个运行重放两次:用记录的值、以及从 E2B-I1 的设计值独立重算;T 2/5、1/5、1/5,S_max 160/160/120/200/150/120/60,Z 30 步只在第 6、12、18 步粗检,段 T 的强制日程);D4 打分组(冒烟每批 2 条 fact:粗检 4 条 Score,逐步检查与另一批的打分各 2 条;冒烟中 `{'Z coarse': {4: 9}, 'coarse': {4: 24}, 'fine': {2: 339}, 'other': {2: 21}, 'preflight coarse': {4: 2}, 'preflight fine': {2: 2}, 'trial coarse': {4: 16}, 'trial fine': {2: 35}}`;阶段 2、3 的 a_0 等于起点终点检查中目标批的值);D5 数据与哈希(410 / 0 / 0;与冻结参考值比对 20 项,0 项不一致;三个仓库中没有 TEST 文件,TEST 文件名只作为合成 `st10_record.json` 的键出现);D6 重放的数字(71 / 0 / 0;SB2 7 / 7,F-seq-707 与 A-seq-707 转逐步在第 30 步,E2 F-stage1-202 共 6 种日程、s* ∈ {67, 68, 69});D7 第 1 轮 BLOCK 的复核(本轮三个仓库 105 / 0 / 0;第 1 轮 bundle 的敏感性检验:报出的 P 58、N 17、M 4 都是第 1 轮修改过的项,其他 0)。
- 没有覆盖的:预检中的值在冒烟中大多为 0,从 Score 精确重算只在小值上验证过,正式规模 240 / 120 的路径在 CPU 上走不到(data-auditor 第 2 轮观察 2;登记)。

## 7. 解释(原消息 C 部分第 3 项)

- v1 的 V1-I1 至 V1-I35、v1b 的 V1B-I1 至 V1B-I21、METRIX-E2 的 E2-I1 至 E2-I13(E2 中经 Review Gate 裁决为 ACCEPTED):逐条写明对 E2B 是否仍适用(`interpretations.E2B_APPLICABILITY`,69 条):v1 适用 23、不适用 12(V1-I9、I10、I11、I12、I14、I17、I18、I20、I21、I22、I25、I31);v1b 适用 11、不适用 10(V1B-I3、I4、I5、I6、I8、I9、I13、I14、I17、I21);E2 适用 8、不适用 5(E2-I1、E2-I2、E2-I4、E2-I6、E2-I10,分别由 E2B-I1、E2B-I3、E2B-I2、E2B-I4、E2B-I5 取代)。适用的沿用其 ACCEPTED,不适用的写明原因。
- E2B 新增 **E2B-I1 至 E2B-I6**,全部 **PENDING_REVIEW_GATE**(原文、读法、理由、影响的代码位置在 `src/metrix_e2b/interpretations.py`):

| 编号 | 协议出处 | 读法(摘要) | 代码位置 |
|---|---|---|---|
| E2B-I1 | 原消息 C 部分第 5 项;E2B 6.1–6.3 | 同 E2-I1,按 E2B 的日程:冒烟中每次检查在冒烟模型上实测并记为 `acq1_measured` / `acq2_measured`;一切判定读设计值(n / 240 的精确值:粗检、在 T 转逐步、逐步检查) | `synthetic.Designed`、`synthetic.DEFAULT`、`pipeline.Run.acquisition_check` |
| E2B-I2 | E2B 13(公式;上限 U1)、11.2 ST7 | 同 E2-I4(E2 中已接受),检查按 U1 计:一个阶段的前瞻 = 每个加载的模型 t_load + 每个重载的 checkpoint t_reload + S_max × t_F 或 t_A + (S_max + 1) × t_fine(从第 1 步到 S_max 的逐步检查与另一批的打分)+ t_save + t_ev;Z 为 3 × t_coarse,没有保存与评测 | `pipeline.Run.stage_seconds`、`Run.eval_seconds` |
| E2B-I3 | E2B 6.1(三种打分;组;终点检查)、6.2、6.3、12、14 | 每次检查事件记种类(粗检、逐步检查、另一批的打分);粗检先打批 1 组再打批 2 组,逐步检查只打目标批组,另一批的打分紧跟 s* 的逐步检查;终点检查与 a_0 的取法 | `train.CheckSchedule`、`train.train_stage`、`pipeline.check_groups`、`pipeline.end_check_of`、`pipeline.Run.acquisition_check`、`Run.stage` |
| E2B-I4 | E2B 8 Z (i)(ii)、7 E4、11.2 ST24 | Z 训练全部 30 步,只在第 6、12、18 步粗检,不转逐步、不按检查值停止;(ii) 按组与阶段 1 终点检查的对应组比较 | `pipeline.Run.z_run`、`pipeline.z_compare_groups`、`pipeline.z_compare` |
| E2B-I5 | E2B 12 段 T | 同 E2-I10,按 E2B 的检查:7 个训练部分在第 6、12 步粗检,第 7–11 步无论值如何都做目标批的逐步检查;Z 只在第 6、12 步粗检 | `pipeline.run_gpu_trial`、`pipeline.trial_spec`、`pipeline.Trial`、`pipeline.TrialParts` |
| E2B-I6 | E2B 12 第 2 步 | F 与 A 预检的第 20 步之后各一次粗检(两组)与一次逐步检查(阶段 1 的目标批,批 1),在受守卫的事件路径上运行;t_coarse、t_fine 各取 F、A 两次实测的较大者 | `pipeline.step2`、`pipeline.preflight_probe`、`compute.st11_estimate` |

- `pending()` 的原始输出与已提交代码上 TEST 两条命令的拒绝(`reports/impl/wc1_test_refusal.txt`,真实仓库,工作提交 1 推送之后):

```
$ git rev-parse HEAD origin/metrix-e2
45b50f6a73ce397ba0dcb554d62f0936b8359e79
45b50f6a73ce397ba0dcb554d62f0936b8359e79
$ env PYTHONPATH=metrix/e2b/src $S/venv/bin/python -I -c "...; print('pending():', I.pending()); ..."
pending(): ['E2B-I1', 'E2B-I2', 'E2B-I3', 'E2B-I4', 'E2B-I5', 'E2B-I6']
pending_problem(): interpretations not yet ruled by Review Gate: E2B-I1, E2B-I2, E2B-I3, E2B-I4, E2B-I5, E2B-I6
$ env PYTHONPATH=metrix/e2b/src $S/venv/bin/python -m metrix_e2b.test_data --inputs $S/inputs --data $W/data --out $W/test_out --stop-record $W/stop.json
...
metrix_e2b.errors.ImplementationFail: IMPLEMENTATION_FAIL: TEST path refused: interpretations not yet ruled by Review Gate: E2B-I1, E2B-I2, E2B-I3, E2B-I4, E2B-I5, E2B-I6
RESULT: FAIL
exit=1
$ env PYTHONPATH= $S/venv/bin/python metrix/e2b/run_e2b.py test-evaluate --inputs $S/inputs --work $W/work
[2026-12-07T15:08:29Z] TEST evaluation refused before it began (nothing evaluated): IMPLEMENTATION_FAIL: TEST path refused: interpretations not yet ruled by Review Gate: E2B-I1, E2B-I2, E2B-I3, E2B-I4, E2B-I5, E2B-I6
test-evaluate stopped or refused: IMPLEMENTATION_FAIL
RESULT: FAIL
exit=1
$ find $W -mindepth 1 -not -type d   (files written by the two commands)
exit=0
$ git status --short --untracked-files=no
exit=0
```

  (`$W` = `$S/refusal_wc1`;节选,省略处见原文件。两条命令都在已提交并推送的代码上、因 PENDING 拒绝,没有写出任何文件,`$W` 下为空,仓库没有变化。)

  pending() 非空时 TEST 的两条命令拒绝;正式运行之前须由 Review Gate 裁决这 6 条并落入代码(RUNBOOK 开头第 2 项、第 8 节 P0 第 (1) 项、第 3.1 节)。

## 8. code-reviewer 对五个问题的回答(原消息 C 部分第 7 项)

原文 `reviews/tree-f717a174ea0e/code-reviewer_r2.md` 第 (B) 部分,对最后这个工作提交(审查过的树 `f717a174`;第 1 轮的回答在 `reviews/tree-8e2790a14e1d/code-reviewer_r1.md`)。以下为摘要,行号按 `f717a174`。

1. **改动是否只在 A 部分要求的范围内**:是。第 2 轮相对第 1 轮只改了预检检查的记录字段(`pipeline.py:1393-1397`、`1454-1455`)与改名、说明文字。`func_identity_stdout.txt` 中 CHANGED 与 NEW 的单元都属于:检查调度与停止(`train.py:254-340`);只对目标批打分(`evaluate.py:476-502`;`pipeline.py:284-325`、`667-692`);状态与停止码(`pipeline.py:853-861`;`stops.py:190-228` 只改文字);估算与预检(`compute.py:37-44`、`178-199`、`241-258`;`pipeline.py:569-587`、`1363-1508`);Z 的检查步(`contract_e2.py:216-245` 附近;`train.py:246-251`);段 T(`pipeline.py:1081-1111`;`contract_e2.py:328-338`);冻结文件路径(`frozen_e2.py:28-29`);改名(`run_e2b.py`、`metrix_e2b`、`metrix: E2B`、实验名 METRIX-E2B,`pipeline.py:1839`)。
2. **逐步检查前后参数、优化器状态与随机流是否逐位不变**:是(同第 1 轮)。`train.py:415-438` 的 `event()` 包住每一次检查(含逐步检查与另一批的打分):`:417` 记录随机状态、`:426-428` 比对;`:418` 释放梯度;`:419` 记录参数与优化器状态的版本号、`:429-431` 比对;`:420-423` 在 `eval` 与 `no_grad` 下运行;A 的冻结副本 `train.py:404-405`、`509-512`。测试:`test_equality.py:72-83`(E1)、`131-147`(转逐步后逐步检查,含另一批的打分)、`150-159`(从第 1 步起逐步检查到 S_max)、`162-171`(试跑的日程对照 E1 重跑),都通过;试跑冒烟 PASS(含 E1)。保留:`_versions` 看不到经 `.data` 的写入;4a/b/c 用探针处理器,不是真实打分路径;GPU 上的逐位相等要等段 T 实跑(未验证)。
3. **每个停止条件是否只读 DEV 的学习量**:是(同第 1 轮)。s*、REACHED、NEVER、COARSE_JUMP 只在 `train.py:286-309`(`CheckSchedule.record` / `after_step`)判定,a 来自 `target_value`(`train.py:333-340`,非 Fraction 即报错;`record` 内另有一道检查 `:295-296`);a 由 `Run.acquisition_check`(`pipeline.py:667-692`)→ `evaluate.acquisition_check`(`evaluate.py:476-502`)只对 learned fact 的 `dev_qa.jsonl` 行打分,设计值在冒烟之外拒绝(`pipeline.py:683-685`);a_0 阶段 1 为 N 的 DEV Acq1(`pipeline.py:695-703`),阶段 2、3 为前一阶段的终点检查(`:807`;`end_check_of` `:299-325`);ST23、ST26 读 outcome(`pipeline.py:1553-1554`、`1567`、`1581`;`stops.py:190-195`、`223-228`),ST25 读两次终点检查的 acq1(`pipeline.py:1584-1592`;`stops.py:204-220`),做法内提前结束读 outcome(`pipeline.py:1602-1603`、`1618-1623`);损伤数值只写进报告字段 `full_minus_check_report_only`(`pipeline.py:849-850`);停止路径上没有 TEST 读取。
4. **TEST 路径相对 E2 有没有任何放宽**:没有。`testgate.py` 只改 `CODE_PATHS`(`:70`)与两处提交前缀(`:744`、`:817`);`test_data.py` 只改 prog 与提交前缀(`:112`、`:198`);`leakage.py` 只改 prog 与用法说明;`termination.py` 只改 `main` 的 prog;`pipeline.test_evaluate` 为 SAME,`test_generate_command` 只改模块名(`pipeline.py:2279-2281`)。E2B-I1–I6 为 PENDING,`pending_problem()`(`interpretations.py:402-411`)非空,`testgate.authorize`(`:259-261`)、`testgate.verify`(`:276-278`)、`leakage.verify_authorization`(`:350`)先拒绝;`test_testgate.py:73-82` 断言 `pending()` 等于 E2B-I1..I6,通过。
5. **试跑与预检是否覆盖逐步检查的显存与时间**:覆盖(同第 1 轮)。试跑:日程从冻结文件读出(第 6、12 步粗检,第 7–11 步强制逐步检查,`contract_e2.py:328-338`;`trial_spec` `pipeline.py:1081-1088`);每次检查是一个独立的计时与显存部分,按种类命名(`pipeline.py:1091`、`1104-1111`;`TrialParts.run` `:1060-1069`);ST20 的显存判定读全部部分(`pipeline.py:1262-1265`;`compute.py:261-266`)。预检:第 20 步之后各一次粗检与逐步检查(`train.py:483-487`),分开的显存窗口 "coarse check"、"fine check"(`pipeline.py:1363`、`1382-1392`),检查顺序断言(`:1446-1448`),t_coarse、t_fine 各取 F 与 A 的较大值(`:1449-1450`、`1477-1479`)代入 `st11_estimate`(`compute.py:178-199`;公式 `:37-44`),显存判定 `preflight_memory_check`(`pipeline.py:1482`;`compute.py:241-258`),ST7 的前瞻用 t_coarse 与 t_fine(`pipeline.py:569-587`)。另一批的打分在试跑与预检中都不执行,按 t_fine 计入(协议第 11.4、13 节)。GPU 上的实测要等段 T(未验证)。

## 9. 登记未修

实现阶段登记 **21 条**(不重复计数:同一处由两方提出只计一次);全部是 MINOR 或观察,没有 BLOCKER 与 MAJOR。协议阶段的 22 条(`reports/FREEZE_REPORT.md` 第 4 节)不变。

| # | 来源 | 内容(位置按审查过的树 `f717a174`) | 处理 |
|---|---|---|---|
| IM-1 | code-reviewer 第 1 轮 CR-2 | `evaluate.acquisition_check` 静默丢掉组中不属于 learned 的 fact id(`evaluate.py:493-495`) | 登记:组按构造全部是 learned(`data.split_batches`、`data.batches` 对照 SPLIT_MANIFEST 核对);data-auditor 两轮 D4 核对 Score 条数与所打的批一致;code-reviewer 第 2 轮接受 |
| IM-2 | CR-3 | `Run.zero_step` 的 stop 字段集比 `Run.stage` 少(`pipeline.py:897-899`) | 登记:下游没有按这些键读取;场景 07 通过;接受 |
| IM-3 | CR-4 | 预检的逐步检查紧接同一步的粗检,中间没有训练步,t_fine 可能有偏差(`train.py:484-486`;`pipeline.py:1383-1392`) | 登记:协议第 12 节第 2 步规定如此;段 T 的 35 次逐步检查(每次紧跟训练步)的秒数在 `gpu_trial/trial_record.json: parts`,上机后对照;接受 |
| IM-4 | CR-5 | ST7 的前瞻用 (S_max + 1) × t_fine 估计逐步检查,只有 t_coarse ≤ 6 × t_fine 时才是上界(`pipeline.py:579-582`) | 登记:E2B-I2 的文字(PENDING);协议常数下 16.43 ≤ 48.47 成立(推算);**提请 Review Gate**:code-reviewer 第 2 轮指出 PENDING 只拦 TEST、不拦正式训练,建议裁决 E2B-I2 时一并确定是否加 t_coarse ≤ 6 × t_fine 的断言 |
| IM-5 | CR-7 | `interpretations.applies()` 没有调用者(`interpretations.py:397-399`) | 登记:沿用 E2 的函数;接受 |
| IM-6 | CR-8 | 试跑中 `CHECK_PART` 的 OTHER 一项不可达(`pipeline.py:1091`) | 登记:与协议第 11.4 节一致;接受 |
| IM-7 | CR-9 | `Compute.constants` 在 src 中没有读取者(`contract_e2.py:111`) | 登记:由 `contract_e2` 从冻结文件读出并核对;接受 |
| IM-8 | CR-10 | Acq1/Acq2 → acq1/acq2 的映射写了两处(`pipeline.py:144`;`train.py:336`) | 登记(可读性);接受 |
| IM-9 | CR-12 | “a_0 ≥ 4/5”在 `train_stage` 与 `CheckSchedule.__init__` 各校验一次(`train.py:265-267`、`386-387`) | 登记(两道防线,行为相同);接受 |
| IM-10 | data-auditor 第 1 轮观察 | COARSE_JUMP 种子的 DEV 值出现在只报告的 DEV 量中 | 不改:与“COARSE_JUMP 照常保存 checkpoint 并做完整 DEV 评测,不参与比较”(第 6.3 节,读法 b)相符 |
| IM-11 | data-auditor 第 1 轮观察 | 冒烟与演练在暂存的代码上运行(`code_dirty: true`) | 不改:证据须在提交之前取;代码相同由 `step0_tools.txt` 与 data-auditor D5c 确认 |
| IM-12 | data-auditor 第 1、2 轮观察 | NOT_PRODUCED 的计数:Executor 4 项、data-auditor 8 项 | 不改:计数粒度不同,内容相同(与 METRIX-E2 的 IM-DA1-o3 同类) |
| IM-13 | Executor(第 2 轮证据中发现);data-auditor 第 2 轮观察 1;code-reviewer 第 2 轮 MINOR 5 的一处 | 冒烟中合成 TEST 阶段那次提交的说明仍写 “the E2 message part C5”(`synthetic.py:250`) | 登记:只出现在冒烟仓库的提交说明中(正式运行没有合成 TEST 阶段);修复须再跑全部证据 |
| IM-14 | code-reviewer 第 2 轮 MINOR 1 | 预检的检查记录(`pipeline.py:1393-1397`)与 `Run.acquisition_check`(`:678-681`)各自拼装同一结构,以后可能不同步 | 登记:两处现在相同(data-auditor 第 2 轮 D7a 逐项核对);下次改动时抽出共用函数 |
| IM-15 | code-reviewer 第 2 轮 MINOR 2 | 没有单元测试断言 `preflight_record.json` 的检查含 `scores` 且条数等于所打各批的 fact 数 | 登记:由 data-auditor 第 2 轮 D7a 在三个仓库上核对(105 / 0 / 0);下次改动时补测试 |
| IM-16 | code-reviewer 第 2 轮 MINOR 3 | CR-11 的剩余部分:`step2` 中窗口名仍硬编码(`pipeline.py:1445`、`1391`、`1401`) | 登记(可读性) |
| IM-17 | code-reviewer 第 2 轮 MINOR 4 | 改名与补文字之后没有重新折行(`pipeline.py:1372`;`synthetic.py:62`;`tests/test_testgate.py:6`;`compute.py:182`、`244`) | 登记(不影响行为) |
| IM-18 | code-reviewer 第 2 轮 MINOR 5 | 其余残留的 E2 文字(`stops.py:58`;`synthetic.py:1`;`record.py:1`;`termination.py:1`;说明文字或报错信息) | 登记:正式运行不受影响;下次改动这些文件时一并改 |
| IM-19 | code-reviewer 第 2 轮 MINOR 6 | `reviews/tree-f717a174ea0e/step0_tools.txt` 第 8–11 行的输出被截断而命令行没有写出 | 已以证据处理:原命令为 `… | tail -3`;完整输出补记在 `reports/impl/step0_r2_diffstat_full.txt`(第 3 节) |
| IM-20 | data-auditor 第 2 轮观察 2 | 冒烟中预检的值大多为 0,从 Score 精确重算只在小值上验证;正式规模 240 / 120 在 CPU 上走不到 | 登记:上机后由终止前核对复算 |
| IM-21 | Executor | 段 T 的计数:代码做 7 次基座加载与 8 次重载,协议第 13 节的计数为 5 次与 7 次(少算 2 × t_load + t_reload = 30.7 秒);计入后约 0.450 小时(× 1.15 时 0.473),仍 < 0.5(ST20);推算 | 登记:RUNBOOK 第 7 节段 T 一行写明;不改冻结文件 |

data-auditor 第 2 轮观察 3(它自己脚本中沿用的部分比对打印 “mine / recorded” 的顺序相反,等式对称,不影响结果)是它自己的脚本,不是登记项。

**提请 Review Gate 裁决的**:E2B-I1–E2B-I6(第 7 节;PENDING 时 TEST 两条命令拒绝);IM-4(裁决 E2B-I2 时一并确定是否加 t_coarse ≤ 6 × t_fine 的断言)。

## 10. 上机后仍可能出问题的地方

1. **`pending()` 不为空**:E2B-I1–E2B-I6 都是 PENDING。没有裁决并落入代码就租卡,`formal` 跑完之后 TEST 的两条命令必然拒绝;落入代码需要一次新的、经审查的提交(RUNBOOK 开头第 2 项、第 8 节 P0)。
2. **余量小**:按协议第 13 节的常数(粗检与逐步检查取 SB2 的实测,其余取 METRIX-E2 正式预检的实测),两种检查各乘 1.15 时上限 10.081 小时,距 ST11 界限 10.5 小时只有 0.419 小时(推算)。训练步耗时若如 SB2(F 0.388 秒、A 0.677 秒,是所用常数的 1.84 / 1.92 倍),余量降到 0.2375 小时(推算,冻结报告第 6 节);两种检查耗时同为 1.213 倍(t_coarse 19.94 秒、t_fine 9.80 秒)时达到界限。ST11 由预检的实测决定;预估超过 10.5 小时即停(ST11,停点 A),不进入段 2。只计检查耗时的波动时,ST11 被偶然触发的概率约 0.0131(推算,冻结报告第 6 节);步耗时、加载与评测耗时同时偏大时更高,没有估计。
3. **另一批的打分只在正式运行中第一次在 GPU 上执行**:段 T 与预检都不执行另一批的打分(协议第 11.4 节 ST24 一行);它与逐步检查是同一段代码(只换组,测试 (3) 在 CPU 上证明同一步上两者与粗检的对应组逐元素相等)。阶段 1 终点由 s* 的逐步检查与另一批的打分组成时,它与 Z 的粗检之间的相等性(Z 的 (ii))在 GPU 上第一次比较是段 2 的正式运行,不等即 ST24(IMPLEMENTATION_FAIL)。
4. **GPU 上的逐位相等**:Z 的 (ii)(候选分数用 `==` 比较)、E1(带检查与不带检查的同一次训练的 state_sha256 相等,含段 T 中第 7–11 步的强制逐步检查)与 E2–E4 在 CPU 上逐位成立;在 GPU 上依赖确定性的核(沿用 v1b 的确定性设置)。段 T 先在同一台机器上核对 E1、E2 与 Z 的 (i)(ii),不成立即 ST20,不进入正式运行。
5. **GPU 上才有的部分没有在 CPU 冒烟中执行**:显存(冒烟中 `memory_measured` 为 false)、GPU 时钟、ST20 的显存与时间判定、预检的 0.80 × 总显存判定线(粗检与逐步检查两个窗口)、CUDA 随机流与 bf16 核。
6. **段 T 的时间**:代码做 7 次基座加载与 8 次重载,协议第 13 节的计数为 5 次与 7 次,少算 30.7 秒;计入后约 0.450 小时(两种检查 × 1.15 时 0.473),仍 < 0.5 小时(ST20);都是推算(RUNBOOK 第 7 节段 T 一行;登记 IM-21)。
7. **COARSE_JUMP 与 NEVER**:F 阶段 1 某种子 COARSE_JUMP 或 NEVER → ST23;F-seq → ST26。按协议第 11.4 节,触发所需的量是实测最大值的 2–4 倍(ST23 (a) 4.04 倍 / 12 步 2.06 倍、(b) 2.13 倍;ST26 (a) 1.93 倍 / 12 步 1.33 倍、(b) 2.50 倍),样本少(n ≤ 6),不能给出 ≤ 5% 的上界。ST25 的平均遗忘量须低于实测最小值的 0.57 倍才触发(n = 2)。
8. **MMLU 的 test parquet 没有在 CPU 上读过**(E2-I13,沿用):冒烟与演练都跳过输入 `d2_test_source`;正式模式拒绝跳过。第 10 步读它的代码路径只在 A100 上第一次以真实文件执行(哈希在 3.4 的下载时核对)。
9. **D1 TEST 的排除**:任何领域保留的窗口 < 60 → 第 10 步 ST10(停点 C;RUNBOOK 第 3.9a 节)。CPU 上没有读 TEST,排除数只有到第 10 步才知道。
10. **磁盘**:checkpoint 最多 25 个、172.0 GB;协议建议根分区 ≥ 250 GB;沿用的 `owner_setup_a100.sh`(不改)要求可用 ≥ 300 GB(退出码 3),所以 Container disk 建议 ≥ 350 GB(RUNBOOK 第 1 节)。
11. **ST9 之后的重新开始不能由代码执行**(沿用 v1b):已提交第 1 步记录之后 `formal` 与 `gpu-trial` 拒绝运行;实例崩溃或重启之后怎样继续须由 Review Gate 决定。主机名变化同样使第 1 步的机器核对拒绝。
12. **git 凭据**:凭据缓存 7 天;缓存失效时 git 子进程可能在 tty 上等待输入而阻塞 `formal`。
13. **开机脚本仍指向 v1b 的分支**:第 3.0 节 (a) 的一行从 v1b 的分支下载脚本,(2) 对 v1b 的分支做 `--dry-run`;(2b) 换到 `metrix-e2` 并核对标签 `metrix-e2b-frozen`。漏掉 (2b) 时 Executor 在第 3.1 节的核对中发现分支不对并停下。
14. **标签尚未推送**:`metrix-e2b-frozen` 由 Owner 推送(第 11 节 P0 第 (4) 项);2026-12-07 的查询为未推送(`reports/impl/runbook_checks.txt`)。
15. **审查没有覆盖的部分**:bundle 中的记录 code-reviewer 读不出(二进制),由 data-auditor 第 2 轮核对;data-auditor 的信任状态为「待验证」(`metrix/CLAUDE.md` 第 10 节),其 PASS 只作参考。

## 11. Owner 上机需要执行的全部步骤

按 `RUNBOOK_A100_E2B.md` 第 8 节的停点顺序(括号内为手册章节):

1. **P0 租卡之前**(开头“五个前提”、第 4 节、第 8 节 P0):(1) Review Gate 对 E2B-I1–E2B-I6 作出裁决,并在 CPU 环境中落入代码(`pending()` 为空;第 3.1 节的核对打印 `pending: None`);(2) 批准租卡与 H = 12.0 小时,由 Executor 写成 `approvals/02_gpu_rental.md` 并推送;(3) `metrix-e2` 的禁止 force push 与删除的规则:2026-12-07 已在(规则集 28279713 的 `deletion`、`non_fast_forward`;`reports/impl/runbook_checks.txt`),Executor 租卡前再查一次;(4) 推送冻结标签(只含 ASCII,不含占位符):

   ```bash
   git fetch origin metrix-e2 && git tag metrix-e2b-frozen 89c64b089e7917541cfb36f6dc6daad5dfad1f1d && git push origin metrix-e2b-frozen && git ls-remote origin refs/tags/metrix-e2b-frozen
   ```

   预期最后一行 `89c64b089e7917541cfb36f6dc6daad5dfad1f1d	refs/tags/metrix-e2b-frozen`;(5) 可事先以有条件的形式批准 TEST 生成与评测(第 4 节)。
2. **P1 开机**(第 1 节、第 3.0 节):租满足第 1 节的机器(NVIDIA A100 80GB,Container disk ≥ 350 GB 使根分区可用 ≥ 300 GB,以 root 登录)。在终端中粘贴第 3.0 节 (a) 的**一行**;非 0 退出 → 停止、退租。以 0 退出 → 依次粘贴第 3.0 节 (b) 的 (1)、(2)、(2b) 两次、(3)、(4)(共六次;git 身份为 `user.name "leotree2020"`、`user.email "useki303@gmail.com"`,命令中没有占位符),在 Claude Code 中登录,把本次的运行指令交给 Executor。
3. **停点 T**(第 3.6 节):`gpu-trial` 为 PASS 时不需要操作。E2B 是新实验,**第一次试跑不需要 `gpu_trial_redo` 的批准**(测试 `test_first_e2b_trial_needs_no_redo_approval`)。为 BLOCKED(ST20)或第 1 步的机器核对拒绝时:读报告,决定换机器重做(从 P1 开始,重做之前把对 `gpu_trial_redo` 的批准交给 Executor 入库;第 n 次重做须第 n 份批准)或停止 E2B;同一台机器上不得重做。
4. **段 1–8 之间**(第 3.7 节):不需要任何操作,程序不等待;不要在 A100 的克隆中做 git 操作。
5. **停点 A**(第 5 节):`formal` 带停止码停止(ST23–ST27 除外)、不带停止码停止或崩溃 → 读报告;带停止码时终止前核对推送之后同意终止机器;不带停止码时等 Review Gate 确认之后再同意终止。
6. **停点 E**(ST23–ST27;第 9 步已执行、TEST 不生成):不需要对 TEST 作决定;终止前核对(PASS_EARLY_STOP)推送之后明确同意终止机器。
7. **停点 B**(第 3.8 节、第 4 节):`formal` 以 `RESULT: PASS` 结束 → 读报告与 Review Gate 的意见,三选一:批准 TEST 生成与评测;分两次批准;或不批准 TEST(Executor 写 `test_declined`)。等待期间机器继续计费。
8. **停点 C**(第 3.9a、3.11 节、第 6 节):TEST 评测结束或 TEST 路径上的停止(含 D1 TEST 某个领域保留的窗口 < 60 的 ST10)→ 读报告;终止前核对推送之后明确同意终止机器。

本机输出的文件名不与仓库已有文件冲突:文档提交 48776e1 的 RUNBOOK 没有写出核对方法(只在 `reports/impl/runbook_checks.py` 第 4 项的说明中有),本提交在 RUNBOOK 第 5.5 节补写一条(只有文字,没有改动任何代码块):(a) `run_e2b.py` 自动提交的路径(`metrix/e2b/results/`、`metrix/e2b/gpu_trial/`、data-auditor 写的 `metrix/e2b/audit/` 下的文件)没有已跟踪的文件(`git ls-files` 无输出)、没有被 ignore 规则隐藏(`git check-ignore -v --no-index` 无输出),批准文件已用的序号只有 01;(b) 手工证据提交在复制前对每个目标路径执行 `git ls-files`,无输出才复制;只追加的 `env.txt`、`fetch.txt` 再次复制时核对仓库中的版本是新版本的逐字节前缀,否则不覆盖、停下报告。补写之后重跑同一核对脚本:`reports/impl/runbook_checks_report_commit.txt`(RESULT: PASS;代码块仍为 25 个、73 行,与 `runbook_checks.txt` 只差远端分支的提交号)。

## 12. 算力、概率表与裁决 B 部分第 4 项的三项

以下数字都来自冻结的协议(第 11.4、13 节)与冻结报告第 6 节;**全部是推算**(常数是实测:粗检与逐步检查取 SB2 的实测,其余取 METRIX-E2 正式预检的实测;E2B 本身没有实测)。

- 常数(秒,协议第 13 节,`ARM_SPACE.json`):t_F 0.21046184、t_A 0.35336449、t_coarse 16.43225(SB2 粗检的最大值)、t_fine 8.07804(SB2 目标批单独打分的平均值)、t_ev 113.09563、t_load 5.26229、t_save 18.77927、t_reload 20.15947、G 482.55116。
- 上限(U1:每次训练到 S_max,从第 1 步起逐步检查)/ 两种检查 × 1.15 / 预期(SB2 的步数,只供参考),小时:段 1 0.254 / 0.254 / 0.254;段 2 1.289 / 1.458 / 0.527;段 3 0.962 / 1.084 / 0.331;段 4 1.515 / 1.718 / 0.450;段 5 1.169 / 1.322 / 0.380;段 6 0.548 / 0.609 / 0.216;段 7 2.231 / 2.515 / 0.726;段 8 0;TEST 1.120 / 1.120 / 1.120;合计 **9.088 / 10.081 / 4.004**。上限中学习量检查占 72.8%。段 T 另计:约 0.442 小时(× 1.15 时 0.464;以 METRIX-E2 试跑的实测加 35 次逐步检查为 0.379);按代码的实际加载次数约 0.450(× 1.15 时 0.473),上限 0.5(ST20)。
- **H = 12.0 小时**;ST7 = 12.0;ST11 界限 10.5。**H 的余量**:10.500 − 10.081 = **0.419 小时(1,510 秒)**;按实测常数本身 1.412 小时;两种检查耗时同为 1.213 倍(t_coarse 19.94 秒、t_fine 9.80 秒)时达到界限;训练步耗时如 SB2 时余量 0.2375 小时。
- **P1 对每次检查耗时的影响**(推算,依据 SB2 的实测,不是 P1 本身的实测):粗检在 METRIX-E2 与 SB2 中是 480 问交错成批(平均 15.67 秒、最大 16.43 秒);P1 下为两组各 240 问,按 SB2 单独打一批的平均耗时推算 8.08 + 7.86 = 15.93 秒(比交错成批的平均多 1.7%,比 t_coarse 少 3.0%),t_coarse 仍取 16.43 秒;逐步检查不变;另一批的打分每个 s* 一次,正式运行至多 21 次,按 t_fine 共 169.6 秒(0.047 小时),已计入上限。
- **磁盘**:checkpoint 最多 25 个(正式 21、预检 1、试跑 3)、172.0 GB;协议建议 ≥ 250 GB;`owner_setup_a100.sh` 要求根分区可用 ≥ 300 GB;租用时 Container disk ≥ 350 GB。
- **新的 T 之下 SB2 各运行转入逐步的步**(测试 (5) 的输出,第 4 节):F-stage1-707、F-stage1-808、F-stage1-909、F-seq-707、F-rep1-707、A-seq-707 在第 5 次粗检(第 30 步);F-rep4-707 第 6 次(第 36 步);A-stage1-707 第 4 次(第 24 步);F-cons-707 在起点(a_0 ≥ T,从第 1 步起逐步)。METRIX-E2 的 F-stage1-202 在第 5 或第 6 次粗检(第 30 或 36 步)。
- **概率表**(协议第 11.4 节;0 次触发时单侧 95% 上界 1 − 0.05^(1/n);规则不因此改):

| 停止码 | 样本与触发 | 估计 | 触发所需的量 |
|---|---|---|---|
| ST23 | 6 个运行(同一份数据 5、SB1 1),0 次 | 不能给出 ≤ 5% 的上界(n = 6 时 0.39) | COARSE_JUMP:实测 6 步最大上升 0.1000 的 4.04 倍、12 步最大上升的 2.06 倍;NEVER:实测最大步数 75 的 2.13 倍(SB1 2.05 倍) |
| ST24 | 8 次比较,0 次 | 不能给出上界(门槛为 0,倍数不适用) | 任一张量不等或任一候选分数不 `==` |
| ST25 | 2 个,0 次 | 不能给出上界(n = 2 时 0.78) | 平均遗忘量低于实测最小值 0.1750 的 0.57 倍 |
| ST26 | 2 个(F-seq:SB2、SB1),0 次 | 不能给出上界 | COARSE_JUMP:实测 6 步最大上升的 1.93 倍(F-seq 自己的 5.58 倍)、SB1 12 步上升的 1.33 倍;NEVER:实测最大步数 48 的 2.50 倍(SB1 2.22 倍) |
| ST11(补充,冻结报告第 6 节) | SB2 的 152 次目标批检查中 ≥ 所需值的 1 次 | 约 0.0131(只计检查耗时的波动) | 逐步检查耗时单独使估算达到 10.5 小时需 9.813 秒(E2 预检的步耗时)或 9.589 秒(SB2 的步耗时) |
