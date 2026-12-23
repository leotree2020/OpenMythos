# IMPLEMENTATION REPORT · METRIX-E1-V1B

| 项 | 值 |
|---|---|
| 指令 | `metrix/e1-v1b/tasks/E1V1B_IMPLEMENTATION_TASK_ORDER_V1.md`(Implementation Task Order V1.0,原文;Owner 2026-12-05 批准,发出即批准;收到时间 2026-12-05 04:10:31 UTC = 13:10:31 JST) |
| 状态 | **IMPLEMENTATION_READY**(Task Order 第五部分);停下,等待 Review Gate 与 Owner |
| 分支 | `metrix-e1-v1b-protocol-v1`;收到指令时最新提交 `62f80abeba98563e7face12d41d15cba8c6924de`,与指令相同;只做普通推送,没有 force push,没有推送标签,没有 PR |
| 冻结提交 | `cad9de8e594c400083cabffcd99830c94b81f486`(五个冻结文件在本阶段没有改动;`PROTOCOL_FROZEN` 没有改动) |
| 运行环境 | Claude Code 云端容器(主机名 `vm`,CPU only,没有 GPU);代码、测试、冒烟与演练用 `$S/venv`(CPython 3.13.18,`requirements.lock`);冒烟模型是 `models.smoke_config` 的随机初始化同构小模型 |
| 本阶段没有做的事 | 没有下载或加载模型权重(只用分词器与 `config.json`);没有训练真实模型;没有生成或读取任何 TEST(冒烟的“合成 TEST 阶段”用合成数据,不是 TEST);没有使用 GPU |
| 改动范围 | 只改 `metrix/e1-v1b/` 下的文件;没有改协议文件、四个 JSON、`PROTOCOL_FROZEN`、`metrix/e1-pilot/`、`metrix/e1-v1/` 与两个 agent 定义(`reports/pushes/impl_wc2_push.txt`) |
| 本报告 | 报告提交,不另送审查(与此前各阶段的报告提交相同) |

路径约定:下文路径相对于 `metrix/e1-v1b/`(另注明者除外)。

## 1. 提交(共 5 个,上限 8 个)

| # | 提交 | 内容 | 审查 | 推送记录 |
|---|---|---|---|---|
| 1 | `7cabe6bfef0daa31e273b9103602efb4f0e72d0b` | 证据提交 1:`tasks/E1V1B_IMPLEMENTATION_TASK_ORDER_V1.md`(消息原文与收到时间) | 不审查(记录) | `reports/pushes/impl_wc1_push.txt`(`git log` 一段) |
| 2 | `7f87b2d673a2c963581105fe0e87620b92a73801` | 证据提交 2:`approvals/TEMPLATE.md`(从 v1 原样复制)与 `approvals/01_implementation_task_order.md` | 不审查(记录) | 同上 |
| 3 | `55df93651ae02ddb086df848b956891f1d3d3af9` | 工作提交 1:代码(`src/metrix_e1v1b/`、`src/metrix/e1_v1b/`、`run_v1b.py`)、测试、`requirements.lock`、`SUBMISSION_NOTE.md`、测试与冒烟的原始记录;= 审查过的树 `2f0803f3c71d0d9f1c0396a0dd755bb70979ab6f` 加两轮审查记录 | code-reviewer 2 轮、data-auditor 2 轮(第 3 节) | `reports/pushes/impl_wc1_push.txt` |
| 4 | `1675c13af84b0c1c6e48d02861456675c4d2c282` | 工作提交 2:`RUNBOOK_A100_V1B.md`、`scripts/owner_setup_a100.sh` 与试运行记录、终止前核对演练的输入(`reports/impl/drills/`)、分支规则记录、工作提交 1 的推送记录、`SUBMISSION_NOTE.md` 重新生成;= 审查过的树 `e197efb038eff51ceaa99cb2ca4370ae5660d68d` 加审查记录 | code-reviewer 2 轮、data-auditor 2 轮(第 3 节) | `reports/pushes/impl_wc2_push.txt` |
| 5 | 本提交 | 报告提交:本报告、`reports/DEFERRED_MINORS.md` 第 6 节、工作提交 2 的推送记录与最终核对 | 不审查(记录) | — |

工作提交只用了 2 个(上限 4 个);审查后的修正提交没有使用(两个工作提交第 1 轮的修正都在送审第 2 轮之前并入暂存树,第 2 轮审查的就是最终提交的树;工作提交 2 的第 1 轮有 data-auditor 的 1 条 BLOCKER,第 2 轮没有 BLOCKER)。

## 2. 实现了什么(Task Order 第一部分)

- 代码:`src/metrix_e1v1b/`(27 个 `.py` 文件),入口 `run_v1b.py`(命令 `gpu-trial`、`formal`、`test-generate`、`test-evaluate`、`termination-check`、`smoke` 等);从 v1 `metrix/e1-v1/src/metrix_e1v1/`(提交 `a8de7a438cdf2cbb0b205ee0fd64071091967ed2`)复制并改写。每个文件的来源提交、来源路径、来源 sha256 与“原样复制 / 改写”:`SUBMISSION_NOTE.md`(由 `reports/impl/make_submission_note.py` 生成;记录 `reports/impl/wc1_submission_note.txt`、`wc2_submission_note.txt`)。`requirements.lock` 与 v1 逐字节相同。
- 第一部分第 2 项 a–k 的实现位置与测试:见 `SUBMISSION_NOTE.md` 与各测试文件;两位审查者的第 1 轮报告逐项核对过(`reviews/tree-4f87f0848f83/`)。
- `RUNBOOK_A100_V1B.md`(第 3 项)、`scripts/owner_setup_a100.sh`(第 4 项;`bash -n` 与 shellcheck 通过;试运行 A、D1–D5、D6a–D6e、D7:`reports/impl/setup_dryrun.txt`)。Owner 不粘贴脚本全文,而是粘贴 RUNBOOK 第 3.0 节的一行 ASCII 命令,下载本分支上的脚本并以文件运行(工作提交 2 第 1 轮 code-reviewer MAJOR 1:非 UTF-8 的 locale、没有 bracketed paste 时,readline 把中文字节当作编辑键;D6e 在真实伪终端上复现了第 1 轮全文的受损,D6a 四种组合下那一行逐字送达)。推送之后取回 raw URL,sha256 与提交中的脚本相同(`83caf2f5…`,`reports/pushes/impl_wc2_push.txt`)。

## 3. 审查(Task Order 第四部分第 2 项)

| 工作提交 | 轮 | 被审查的树 | code-reviewer | data-auditor(只作参考,`metrix/CLAUDE.md` 第 10 节) | 记录 |
|---|---|---|---|---|---|
| 1 | 1 | `4f87f0848f8389511d3826d68aced6ceecde08c7` | PASS(0 BLOCKER、2 MAJOR、8 MINOR) | PASS(0 / 0 / 4 MINOR) | `reviews/tree-4f87f0848f83/` |
| 1 | 2 | `2f0803f3c71d0d9f1c0396a0dd755bb70979ab6f` | PASS(0 / 0 / 7 MINOR;第 1 轮两条 MAJOR 已解决) | PASS(0 / 0 / MINOR 5–6,第 1 轮 1–4 仍适用) | `reviews/tree-2f0803f3c71d/` |
| 2 | 1 | `318b33187b827baefac7b24d9ab53f69ce578357` | PASS(0 BLOCKER、2 MAJOR、MINOR 开头写 10 条、实列 11 条;四个问题的回答) | **BLOCK**(1 BLOCKER:normal 演练中 `results/st10_record.json` 缺 `test_load_precheck`,自检仍给 PASS;4 MINOR) | `reviews/tree-318b33187b82/` |
| 2 | 2 | `e197efb038eff51ceaa99cb2ca4370ae5660d68d` | PASS(0 / 0 / 9 MINOR;第 1 轮两条 MAJOR 已解决;四个问题的回答不变) | PASS(0 BLOCKER;MINOR 1–4 同第 1 轮,MINOR 5 新增;三次演练与期望一致;埋错自测 28/28) | `reviews/tree-e197efb038ef/` |

工作提交 1 两条 MAJOR 的修正与验证:`reports/DEFERRED_MINORS.md` 第 6.1 节;两条新测试在第 1 轮代码上失败、在修正后通过:`reports/impl/wc1_fix_r1_tests_on_old_code.txt`。工作提交 2 的 BLOCKER 与两条 MAJOR 的修正与验证:第 6.3 节;新测试`tests/test_termination.py::test_14_the_st10_record_needs_the_test_load_precheck_values` 在第 1 轮代码上失败(没有该字段的记录得到 PASS)、修正后通过:`reports/impl/wc2_fix_r1_tests_on_old_code.txt`。Executor 在第 2 轮送审之前另外发现并修正:`paste_pty.py` 的 `--function` 核对为 DIFFERENT 时仍以 0 退出;脚本与 RUNBOOK 引 D6 说明粘贴受损,而本版全文未受损(D6d),于是增加对照 D6e(第 1 轮全文)并改写说明。第 2 轮的调用文字与子代理实际收到的文字逐字相同(`reviews/tree-e197efb038ef/*_prompt_check.txt`)。每轮调用前比对了仓库中 agent 定义与已加载定义的 tools 行(各轮目录下的 `step0_tools.txt`,均相同);调用文字原文在各轮目录的 `*_invocation.txt`;审查原文由转录文件抽出(`*_extract_stdout.txt`),没有改写。

## 4. 测试(Task Order 第二部分第 1、4 项)

最终代码(工作提交 2 审查过的树 `e197efb0` 的 `src/`、`tests/`、`run_v1b.py`;记录头的 write-tree `0ab13994` 与审查树在这些路径上没有差别:`reviews/tree-e197efb038ef/tested_vs_reviewed_tree.txt`):`reports/impl/wc2_pytest.txt`

```
$ $S/venv/bin/python -m pytest . -q -p no:cacheprovider
422 passed in 2901.41s (0:48:21)
exit=0
```

(与另外两项记录同时在同一容器中运行,所以比工作提交 1 的 `reports/impl/wc1_pytest.txt`(421 passed in 852.87s)慢;多出的 1 条是上面的新测试。)

“检查不改变训练”的测试:`tests/test_train.py::test_checks_do_not_change_training`(同一种子下带检查与不带检查的训练在相同步数的参数逐张量 `torch.equal`,另核对优化器状态与随机流)。

### 4.1 十个场景(`tests/test_scenarios.py`;全部通过)

| # | 测试 | 停止 | 进入的段 | TEST 清单 | 主要断言 |
|---|---|---|---|---|---|
| 1 | F 三个种子都 REACHED | 无 | 1–7 | 18 | 三种方法在 0.70、0.80 都可比较;F-seed101 的检查步 15、30、45、48…66,q0 = 45;L 选中 3e-4 |
| 2 | F 的第一个种子 NEVER | ST21(NOT_REACHED) | 1、2、3、4、7 | 0 | F-seed101 粗检到 S_max = 240;方法内提前结束,F 202、303 与 A、L 全部种子 NOT_RUN(原因含触发方法、种子、NEVER;A、L 另记 ST21) |
| 3 | F 的最后一个种子 OVERSHOOT、三个种子在 0.70 都 REACHED | ST21 | 1、2、3、4、7 | 0 | F 在 0.70 可比较、0.80 NOT_REACHED;按 D2-1 的裁决 TEST 清单为空;OVERSHOOT 的 checkpoint 已保存并评测 |
| 4 | A 的中间种子 OVERSHOOT | 无 | 1–7 | 12(F、L) | A 202 OVERSHOOT 结束 A,A 303 NOT_RUN;A 不可比较 |
| 5 | L 为 EXCLUDED | 无 | 1–5、6 跳过、7 | 12(F、A) | 两个候选:NEVER 与 OVERSHOOT → R 为空;L 的种子 EXCLUDED,不训练 |
| 6 | A 不可比较且 L 为 EXCLUDED | ST22(NOT_REACHED) | 1–5、6 跳过、7 | 0 | F 可比较,TEST 清单仍为空;A 202、303 NOT_RUN;L 不在 NOT_RUN 中 |
| 7 | F 不可比较 | ST21 | 1、2、3、4、7 | 0 | F 202 在 0.70 REACHED、在 0.80 NEVER(跑到 240);A、L 的种子 NOT_RUN(ST21) |
| 8 | 粗检阶段一次越过 0.70 | 无 | 1–7 | 15 | q0 = 30;F 202 在 0.70 OVERSHOOT(不结束方法)、在 0.80 REACHED;F 只在 0.80 进入 TEST 清单 |
| 9 | 一次检查同时越过 0.70 与 0.80 | 无 | 1–7 | 9 | 一次评测带两个目标;A 303(最后一个种子)OVERSHOOT 结束 A,没有 NOT_RUN |
| 10 | 到 S_max 的最后一次检查才到达 | 无 | 1–7 | 18 | 40 次检查(≤ 76);s_0.70 = 210、s_0.80 = 240 |

“进入的段”与“TEST 清单”两列与 data-auditor 第 1 轮第 E 部分用自己的脚本独立算出的十个场景相同(`audit/da_impl_wc1_r1_e_iso_stdout.txt`;第 2 轮重跑 `audit/da_impl_wc1_r2_*`)。场景 10 的测试没有断言进入的段(登记 I8);该列来自 data-auditor 的独立计算。

## 5. 冒烟(Task Order 第二部分第 2 项)

`reports/impl/wc1_smoke.txt`(两个冒烟仓库的 bundle 与 `smoke_report.json` 在 `reports/impl/wc1_smoke/`)。数值是冒烟值,不是结果。

- 段 T(`gpu-trial` 的代码路径,冒烟模型):`GPU trial: PASS`;在已用过的 `--work` 里重跑被拒绝(`IMPLEMENTATION_FAIL`,exit=1)。
- 段 1–7:第 1–9 步全部走完,每段结束提交并推送;第 3 步的 ST2、第 6 步的 ST3 在冒烟中只记录“would stop”(冒烟值);L 的配置选择选中 3e-4;主实验 F、A、L 各 3 个种子按设计值 a_q 在 0.80 停止(F、A 66 步,L 63 步);第 9 步三种方法在 0.70、0.80 都可比较,TEST 清单 18 个 checkpoint。
- TEST 的拒绝路径:没有批准时 TEST 生成器与 `test-evaluate` 都拒绝(原因“interpretations not yet ruled by Review Gate: V1B-I1 … V1B-I21”与“TEST is evaluated in formal mode only”),`<work>` 下没有任何 TEST 文件(`refusals.test_files_under_work == []`)。
- 合成 TEST 阶段:第 10–12 步的记录写出并推送;最终的终止前自检 `termination-check result: PASS`。
- 结论:`smoke completed: NOT_TESTED`(冒烟的 Gate 0 为 NOT_TESTED,不构成结论),`RESULT: PASS`,exit=0。
- 最终代码上重跑:演练 normal 的输入就是 `run_v1b.py smoke`(段 T 至合成 TEST 阶段),在工作提交 2 的代码上运行:`reports/impl/drills/normal_smoke_stdout.txt` 末尾 `smoke completed: NOT_TESTED`、`RESULT: PASS`;ST10 记录带合成的 `test_load_precheck`。

## 6. 终止前核对的演练(Task Order 第二部分第 3 项;data-auditor 用自己的脚本)

输入由实现自己的代码在 CPU 上生成(`reports/impl/drills/make_drill_inputs.py`,输出 `make_drill_inputs.txt`;bundle `normal.bundle`、`declined.bundle`、`st21.bundle`)。

| 演练 | 期望 | Executor 自检 | data-auditor 的结论 | 比对项数 | 不一致数 | 清单缺项数 | 原始输出 |
|---|---|---|---|---|---|---|---|
| 正常结束 | PASS | PASS | PASS | 16256(另有一致性核对 11144) | 0 | 0 | `audit/da_impl_wc2_r2_a_normal_stdout.txt` |
| Owner 不批准 TEST | PASS_EARLY_STOP(情形 b) | PASS_EARLY_STOP(4 项 NOT_PRODUCED) | PASS_EARLY_STOP(5 项 NOT_PRODUCED,多列 `audit/st10_test_counts.json`) | 10102(另有 11008) | 0 | 0 | `audit/da_impl_wc2_r2_b_declined_stdout.txt` |
| ST21 | PASS_EARLY_STOP(情形 a、c) | PASS_EARLY_STOP(4 项 NOT_PRODUCED;8 个 NOT_RUN:A ×3、L ×3、F 202、303;方法内提前结束 F 101 NEVER) | PASS_EARLY_STOP(情形 a、c;NOT_RUN 8 项,原因与 Executor 相同) | 4911(另有 6367) | 0 | 0 | `audit/da_impl_wc2_r2_c_st21_stdout.txt` |

- 三个数是 data-auditor 第 2 轮(最后一轮)在修正后重新生成的输入上的结果(bundle 的 sha256 与 `make_drill_inputs.txt` 中的记录一致;每个 bundle 克隆到新目录,(i) 工作区干净且 HEAD 等于 bundle 中分支的提交)。原始输出原文:

```
THREE NUMBERS drill 'normal': items compared 16256 (+ 11144 extra), mismatches 0 (+ 0 extra), report-list items missing 0
THREE NUMBERS drill 'declined': items compared 10102 (+ 11008 extra), mismatches 0 (+ 0 extra), report-list items missing 0
THREE NUMBERS drill 'st21': items compared 4911 (+ 6367 extra), mismatches 0 (+ 0 extra), report-list items missing 0
```

- 第 1 轮(工作提交 1 的代码上生成的输入):normal 为 **FAIL**(`items compared 16235 … report-list items missing 1`;`results/st10_record.json` 缺 `test_load_precheck`,即 reported_values 第 12 项的 value 所写的 TEST 显存前置核对值),而 Executor 自检为 PASS;declined、st21 的三个数与第 2 轮相同。修正(第 6.3 节)之后,normal 多出的 21 项比对与 14 项存在项全部属于 `test_load_precheck`;两轮之间 a_q 序列、s_t、iso 状态、可比较性、DEV 比较与逐单位分数逐叶相同,差别只在秒数、显存、时间戳与 git 出处(`audit/da_impl_wc2_r2_g_r1_vs_r2_stdout.txt`)。
- `test_load_precheck` 的布局与正式路径一致、埋错 12 种都判 FAIL(`audit/da_impl_wc2_r2_b_testload_stdout.txt`,82 项,0 失败);整个核对的埋错自测 28/28(`audit/da_impl_wc2_r2_e_selftest_stdout.txt`)。data-auditor 的 PASS 只作参考(`metrix/CLAUDE.md` 第 10 节)。
- `audit/termination_check.*` 一项在演练中本来不存在(正式核对的输出),不算缺项。

## 7. 解释(Task Order 第三部分)

- v1 的 V1-I1 至 V1-I35:逐条带入 `interpretations.py`,保留 ACCEPTED 状态与出处,并写明对 v1b 是否适用(34 条适用,其中多条写明按 v1b 的读法;V1-I9 一条不适用:v1b 第 6.4 节第 6 条取代 v1 的插值,`iso.interpolate` 不存在)。
- v1b 新增 **V1B-I1 至 V1B-I21**,全部 **PENDING_REVIEW_GATE**(原文、读法、理由、影响的代码位置在 `src/metrix_e1v1b/interpretations.py`):

| 编号 | 状态 | 协议出处(原文) | 读法(`text` 的第一句,原文) | 代码位置(`where`) |
|---|---|---|---|---|
| V1B-I1 | PENDING_REVIEW_GATE | v1b 记号: v1 条文中的“沿用 Pilot 第 x 节”“解释 Bn”照 v1 的记号读 | The Pilot rules that v1 clauses kept by v1b refer to ('沿用 Pilot 第 x 节') are read at the Pilot freeze commit that the 记号 row of the v1 protocol (at the v1 freeze commit) names; the copied DATA_MANIFEST.json origin.pilot_protocol must name the same commit (ST12 otherwise). | `frozen.Frozen.pilot_commit, frozen.Frozen.pilot_frozen` |
| V1B-I2 | PENDING_REVIEW_GATE | v1b 10 step T (同一台机器; 输出写入 gpu_trial/; 换机器后的重做须有 Owner 的批准入库, 每次批准对应一次重做), step 1 (“同一台机器”的判定: 两者都相同), 13 ST20, 16 | 'gpu_trial/' is metrix/e1-v1b/gpu_trial/ (the reported_values path). | `pipeline.this_machine, same_machine, trial_target, run_gpu_trial, run_gpu_trial_command, require_trial_machine, record.GPU_TRIAL_REL` |
| V1B-I3 | PENDING_REVIEW_GATE | v1b 13 ST21, ST22 (最终状态 NOT_REACHED(由本行规定); TEST 不生成、不评测), 6.8 item 6; Review Gate freeze ruling D2-1 | A stop ST21 or ST22 carries the status NOT_REACHED (the only stops whose status is a final status). | `errors.ProtocolStop, stops.st21, stops.st22, pipeline.run_formal, pipeline.step9, gate.final_status_without_test` |
| V1B-I4 | PENDING_REVIEW_GATE | v1b 10 c, 6.8 item 2 (NOT_RUN: 触发的方法、种子与该种子在 t = 0.80 的原因; ST21 时另记停止码 ST21) | After each main run the program reads that run's checks alone: a seed NOT_REACHED at t = 0.80 (NEVER or OVERSHOOT) ends its method; the seeds not yet run are NOT_RUN with {trigger method, trigger seed, its reason at 0.80}. At ST21 the seeds of A and (unless EXCLUDED) L are NOT_RUN with the trigger being F's seed that ended F early (F not comparable at 0.80 implies such a seed), its reason, and the stop ST21. | `pipeline.main_method, mark_not_run, iso.not_run_status, iso.ends_method` |
| V1B-I5 | PENDING_REVIEW_GATE | v1b 6.9 (记录 results/l_selection_record.json; 不保存 checkpoint), 7.6 (MARGIN_RECORD 之后的训练), 13 ST15 | The two L selection runs are training runs of step 6 or later: each needs the pushed MARGIN_RECORD (V1-I18). | `pipeline.step7a, Run.train (record=False), train.STEP6_METHODS` |
| V1B-I6 | PENDING_REVIEW_GATE | Task Order (E1-V1B) section 2 (冒烟：段 1→7 依次跑完，然后 TEST 生成与评测的拒绝路径；合成数据的 TEST 评测与最终状态判定) | In the smoke test only, the check runs on the smoke model and its value is recorded as a_q_measured, and the a_q every decision reads is the designed exact value min(480, 6 q + c) / 480 (c = 0 F, 3 A, 6 L): every main seed and both L candidates REACH 0.70 and 0.80 without OVERSHOOT, so segments 1-7 and the TEST stage are reached. | `synthetic.smoke_acquisition, pipeline.Run.acquisition_check, pipeline.run_smoke` |
| V1B-I7 | PENDING_REVIEW_GATE | v1b 14 (b) (Owner 不批准 TEST 生成或 TEST 评测(该决定按第 16 节入库)), 16 | The Owner's decision not to approve TEST is an approval file of event test_declined (the layout of approvals/TEMPLATE.md, pushed). | `approvals.EVENT_TEST_DECLINED, termination.check (case b)` |
| V1B-I8 | PENDING_REVIEW_GATE | v1b 10 step 11 (对 N、F@d0、S、Y 与 TEST 清单中的全部 checkpoint 做 TEST 评测), 9.5 (V1-I23) | The marker names a checkpoint '<run>@<step>': F@d0 'F_d0-seed<s>@330', S and Y '<S\|Y>-seed<s>@<last step>' (their only checkpoint), an s_t checkpoint '<F\|A\|L>-seed<s>@<s_t>'. F@d0, S and Y have the parts qa, em; N qa, em, cb, d1, d2; an s_t checkpoint qa, em, d1, d2 (one model for every t it serves). | `testgate.model_name, testgate.test_models, pipeline.checkpoint_of, pipeline.test_result_content` |
| V1B-I9 | PENDING_REVIEW_GATE | v1b 10 (任何一步若会使累计时间超过 H, 按 ST7 停下), 12 (固定常数全部取上限), 13 ST7 | The ST7 look-ahead of a training run is t_load + (the method's maximum steps) x t_<code> + (76 checks for a run with two-stage checks) x t_chk + (its full evaluations: 2 for a main run, 1 for F@d0, S, Y, Z0, P+; 0 for the L selection) x (t_ev + t_save): the upper bounds of the frozen ST11 constants. | `pipeline.Run.run_seconds` |
| V1B-I10 | PENDING_REVIEW_GATE | v1b 10 step T (判定: 任何异常或非有限值 …), 13 ST20 | Every exception raised inside the trial after its target is fixed (data generation and hashes, loads, training with its finiteness checks, checks, forced save and evaluation, reload, the TEST code path, the time bound) is a problem of ST20: the trial record is still written, committed and pushed with the decision BLOCKED and the problems, then ST20 is raised. | `pipeline.run_gpu_trial` |
| V1B-I11 | PENDING_REVIEW_GATE | v1b 10 step T (记录: 每一部分 … 开始前 reset_peak_memory_stats …) | The parts are: one base load (the hash of N) and one per arm; every training step of every arm (train.train_run resets and reads the peaks around each step); every check; the forced save; the full DEV evaluation; the reload of the F trial checkpoint; the TEST-code-path evaluation. | `pipeline.TrialParts, run_gpu_trial; train.train_run (step_memory)` |
| V1B-I12 | PENDING_REVIEW_GATE | v1b 10 step 2 (另在 F、L、A 各自第 20 步之后各做一次学习量检查并计时, t_chk 取三者的最大值; 检查之后 … 做一次完整 DEV 评测并记录显存), 12 | t_chk of a method is the seconds of its check event as train.train_run runs it (the guarded event path: tensors released, cache emptied, eval and no_grad, the check, the stream and optimizer checks, train mode). | `pipeline.step2, preflight_probe; compute.preflight_memory_check` |
| V1B-I13 | PENDING_REVIEW_GATE | TARGET_SPACE.json reported_values (selection_freeze_record v1_equality: a_q at steps 30, 60, 90, 120, 180 (those reached) beside the v1 rerun dose-point Acq), v1b section V | For each main F and A run, a step of {30, 60, 90, 120, 180} is listed when the run made a check at it; its a_q is set beside the dose_points Acq of the same step in metrix/e1-v1/results/runs/<run>.json (the file's sha256 recorded) and 'equal' is exact equality. | `pipeline.v1_equality` |
| V1B-I14 | PENDING_REVIEW_GATE | v1b 7.5 G-D5 (主实验各种子在各 s_t 的 checkpoint, 同一 checkpoint 只计一次; F@d0; S; Y; P+), 7.1, 9.3 (D2c) | G-D5 uses every full DEV evaluation of those models (each main run's s_t evaluations, one per checkpoint; the end evaluations of F@d0, S, Y, P+), not Z0 and not the L selection. | `pipeline.g_d5, pipeline.d2c_record` |
| V1B-I15 | PENDING_REVIEW_GATE | v1b 14 (逐单位值也写入入库的结果文件(results/runs/、results/l_selection_record.json、results/details/、results/test_details/)) | No separate results/details/ directory is written: the per-unit DEV values are in the record that reports their summary (runs/<run>.json, l_selection_record.json, n_dev_record.json, gate_d_record.json, gate0_record.json); TEST per-unit values are in results/test_details/. | `pipeline (no results/details/ directory)` |
| V1B-I16 | PENDING_REVIEW_GATE | v1b 14 (提前结束 (a)(b)(c); NOT_PRODUCED; NOT_RUN), 10 g | A run with a method early end and TEST evaluated is case (c): PASS_EARLY_STOP with the NOT_RUN seeds listed (none when the method's last seed ended it; the early end is read from early_stop.method_early_end of the selection freeze record and method_early_end of the experiment records' Actual). | `termination.check, termination.early_stop` |
| V1B-I17 | PENDING_REVIEW_GATE | Task Order (E1-V1B) section 2 (冒烟模型); V1-I12 | In smoke mode the runs with checks (main runs, L selection, GPU trial) keep their protocol step bounds (S_max = 240, the trial's 12) and stop by their checks; only the pass-based runs use the smoke steps per pass. | `train.run_length, mode.RunMode` |
| V1B-I18 | PENDING_REVIEW_GATE | v1b 10 step 1 (设备全名的首次记录为本步写入 results/step1_record.json 的值, ST9; 不同 → 不执行本步) | Step 1 checks the machine before it begins (before its ST12 checks and before anything is written): a different machine stops the command with BLOCKED and no stop code, as a stop before step 1 (no step 1 record; the experiment record of steps 1-9 stays in <work>, nothing is committed), so the redo of step T and the formal run after it leave no stopped record in the repository. | `pipeline.step1, pipeline.require_trial_machine, Run.first_load` |
| V1B-I19 | PENDING_REVIEW_GATE | TARGET_SPACE.json reported_values (st10_record.json: TEST memory pre-check values (V1-I35)), v1b 10 steps 10, 11 | test-generate computes the TEST memory pre-check values (evaluate.test_load_check, CPU, counts only) after writing the TEST files and records them in results/st10_record.json (test_load_precheck); it does not decide on them. | `test_data.test_load_values, testgate.st10_record, record.ADDED_FIELDS, record.test_load_problems, termination.test_load_precheck_problems, synthetic.test_stage` |
| V1B-I20 | PENDING_REVIEW_GATE | v1b 14 (复制为 results/gpu_clock.json 与 results/device_ledger.json 入库(最后一次使用 GPU 之后、终止前核对之前)); Task Order (E1-V1B) 1.2 (j) | The two files are byte copies of the <work> files, committed with every segment end and with every experiment record (the last one after the last GPU use). | `pipeline.Run.clock_copies, end_segment, final_record` |
| V1B-I21 | PENDING_REVIEW_GATE | SPLIT_MANIFEST.json leakage_checks.command (copied from v1; v1b section 0: its fields are v1 records) | The leakage command of v1b is python -m metrix.e1_v1b.check_leakage with the v1b manifest paths (metrix/e1-v1b/SPLIT_MANIFEST.json, DAMAGE_MANIFEST.json, byte for byte v1's); the module only delegates to metrix_e1v1b.leakage. | `src/metrix/e1_v1b/check_leakage.py, leakage.main` |

- `pending()` 的原始输出:

```
$ python3 -I -c "import sys; sys.path.insert(0,'src'); from metrix_e1v1b import interpretations as I; print('pending():', I.pending())"   (cwd metrix/e1-v1b)
pending(): ['V1B-I1', 'V1B-I2', 'V1B-I3', 'V1B-I4', 'V1B-I5', 'V1B-I6', 'V1B-I7', 'V1B-I8', 'V1B-I9', 'V1B-I10', 'V1B-I11', 'V1B-I12', 'V1B-I13', 'V1B-I14', 'V1B-I15', 'V1B-I16', 'V1B-I17', 'V1B-I18', 'V1B-I19', 'V1B-I20', 'V1B-I21']
```

  pending() 非空时 TEST 的两条命令拒绝(冒烟的拒绝路径,第 5 节);正式运行之前须由 Review Gate 裁决这 21 条并落入代码(RUNBOOK 第 8 节 P0 第 (1) 项、第 3.1 节)。

## 8. code-reviewer 对四个问题的回答(Task Order 第四部分第 3 项;原文 `reviews/tree-e197efb038ef/code-reviewer_wc2_r2.md` 第 (d) 节,按最终提交的树确认;第 1 轮的回答在 `reviews/tree-318b33187b82/code-reviewer_wc2_r1.md`)

以下为摘要,行号按审查过的树 `e197efb0`(与第 1 轮相同:相关的 8 个文件在两棵树中 sha256 相同)。本轮改动的 `record.py`、`termination.py`、`synthetic.py`、`interpretations.py` 不改变任何回答。

1. **学习量检查前后参数、优化器状态与随机流是否逐位不变**:在训练循环层面不变;在 GPU 上是运行时守卫(检测到变化即 `ImplementationFail`),没有在 GPU 上验证。所有事件经 `train.py:611-635` 的 `event()`:在 `model.eval()` 与 `torch.no_grad()` 下调用(`:617-620`);事件前后比对 CPU(以及 CUDA)随机状态(`:460-468`、`:614`、`:623-625`);比对每个可训练参数与优化器状态张量的 id 与 `_version`(`:482-490`、`:616`、`:626-628`)。`tests/test_train.py:258-310` 对 F、L、A 两个阶段与不带事件的同一次运行比对 state_dict、优化器张量、CPU 随机状态与逐步 loss、grad_norm,都要求 `torch.equal`。不足:只在 CPU 上运行,没有覆盖 CUDA 随机流与 bf16 GPU 核。
2. **每个停止条件是否只读 a_q**:是。输入为 `pipeline.py:213-216` 的 iso_checks(只取 step 与 a_q);方法内提前结束 `pipeline.py:1220` → `iso.py:186-190` → `iso.py:129-139`;ST21 `pipeline.py:1431`、`stops.py:258-264`;ST22 `pipeline.py:1446`、`stops.py:267-272`(只比较状态字符串);两段式检查的停止 `train.py:688-702` → `iso.py:74-98`,只接受 Fraction 类型的 a_q(`train.py:691-693`);L 的选择 `iso.py:200-206`。
3. **TEST 路径相对 v1 有没有放宽**:没有,有几处更严格。批准核对 `testgate.py:267-308`;v1b 新增的拒绝 `testgate.py:245-264`(ST21/ST22 记录、空的 TEST 清单)与 `test_models` 的交叉核对 `:447-481`;`pipeline.test_evaluate` 的顺序:授权与 ST12(`pipeline.py:1736-1740`)→ V1-I35 最大批前置核对(`:1745`,`:1980-1996`)→ CPU 上加载(`:1751-1754`)→ checkpoint 文件核对(`:1756`)→ 在 CPU 上逐个重算 state_sha256(`:1757`、`:1940-1954`)→ 才写标记(`:1770`;`testgate.py:484-514`);只评一次 `testgate.py:525-556`;标记到结果之间没有 fetch、commit 或 push。ST10 记录多出的 `test_load_precheck` 不进入任何闸门。
4. **正式运行中有没有任何一处会在两段之间等待人工输入**:程序本身不等待。`segments_1_to_7`(`pipeline.py:1410-1454`)依次调用各段,`end_segment`(`:331-339`)提交并推送后立即返回;src 与 `run_v1b.py` 中没有 `input(`、`sys.stdin`、`getpass`;唯一的 sleep 是推送重试的退避(`testgate.py:210`、`:220`,有次数上限)。唯一可能停下等人的外部情况:git 子进程在凭据失效时在 tty 上提示输入(登记 I29)。

## 9. 登记未修

`reports/DEFERRED_MINORS.md` 第 6 节:实现阶段登记 **44 条**(工作提交 1:21 条 I1–I21;工作提交 2:23 条 I22–I44);其中 I37 已由推送记录处理、I21 已由 st21 演练覆盖,其余 42 条未修。协议阶段的 56 条(第 5.3 节)不变。提请 Review Gate 知悉或裁决的:I1(ST9 之后的重新开始不能由代码执行)、I20(data-auditor 定义中“只写入”一句没有列出 `metrix/e1-v1b/audit/`)、I29(git 子进程可能在 tty 上等待凭据);RUNBOOK 与脚本的文字问题 I22–I27、I36、I38–I41(都不改变执行结果,租卡之前可由 Review Gate 决定是否先修)。

## 10. 上机后仍可能出问题的地方

1. **`pending()` 不为空**:V1B-I1–V1B-I21 都是 PENDING_REVIEW_GATE。没有裁决并落入代码就租卡,`formal` 跑完之后 TEST 的两条命令必然拒绝;落入代码需要一次新的、经审查的提交(RUNBOOK 开头第 2 项、第 8 节 P0)。
2. **ST9 之后的重新开始不能由代码执行**(I1):已提交第 1 步记录之后 `formal` 与 `gpu-trial` 拒绝运行;实例崩溃或重启之后怎样继续须由 Review Gate 决定。
3. **主机名可能变化**:设备全名与主机名都相同才算同一台机器(V1B-I2、V1B-I18);平台在 Stop/Start 之后若换了主机名,第 1 步的机器核对拒绝(第 1 步开始之前的停止,停点 T)。
4. **GPU 上才有的部分没有在 CPU 冒烟中执行**(I12):显存(冒烟中 memory 为 null)、GPU 时钟、ST20 的显存与时间判定、CUDA 随机流与 bf16 核(四个问题 (1) 的守卫在 GPU 上是运行时检查)。
5. **时间**:ST11 的上界 10.5 小时,规划估计 9.102 小时;PCIe 版 A100 可能慢于 SXM4,由机器上预检的实测决定(RUNBOOK 第 7 节)。
6. **磁盘**:根分区可用须 ≥ 300 GB(脚本核对,退出码 3;建议 Container disk ≥ 350 GB);ST18 在保存 checkpoint 之前核对 2 × 6.88 GB。
7. **git 凭据**:凭据缓存 7 天;缓存失效时 git 子进程可能在 tty 上等待输入而阻塞 `formal`(I29)。推送失败本身按“不带停止码的停止”处理。
8. **Claude Code 的安装**:本容器的网络拒绝 `downloads.claude.ai`,真实安装器在这里没有跑通过(D4 只验证了失败时的说明与退出码 5);机器上需要能访问 `claude.ai` 与 `downloads.claude.ai`。
9. **第 3.0 节那一行的前提**:以 root 登录、镜像有 apt-get(Ubuntu/Debian);否则这一行以非 0 退出、不运行脚本(I36)。Owner 不要粘贴脚本全文(D6e)。
10. **分支规则**:TEST 的“只评一次”以远端分支不丢提交为前提;规则集 28279713(禁止删除、禁止 non-fast-forward)须在租卡之前确认仍然有效。

## 11. Owner 上机需要执行的全部步骤

按 `RUNBOOK_A100_V1B.md` 第 8 节的停点顺序(括号内为手册章节):

1. **P0 租卡之前**(开头“四个前提”、第 4 节、第 8 节 P0):(1) Review Gate 对 V1B-I1–V1B-I21 作出裁决并落入代码,`pending()` 为空(第 3.1 节的核对打印 `pending: None`);(2) 批准租卡与 H = 12 小时,由 Executor 写成 `approvals/<序号>_gpu_rental.md` 并推送;(3) 确认分支规则集 28279713 仍然有效;(4) 可事先以有条件的形式批准 TEST 生成与评测。
2. **P1 开机**(第 1 节、第 3.0 节、第 3.1 节):租满足第 1 节的机器(NVIDIA A100 80GB,CUDA Version ≥ 13.0,根分区可用 ≥ 300 GB(Container disk 建议 ≥ 350 GB),内存 ≥ 64 GB,以 root 登录)。在终端中粘贴第 3.0 节的**一行**(只含 ASCII;下载本分支上的 `metrix/e1-v1b/scripts/owner_setup_a100.sh`,打印 sha256,以 `bash owner_setup_a100.sh` 运行;不要粘贴脚本全文):

   ```bash
   cd ~ && { command -v curl >/dev/null 2>&1 || { apt-get update -y && apt-get install -y --no-install-recommends ca-certificates curl; }; } && curl -fsSL -o owner_setup_a100.sh https://raw.githubusercontent.com/leotree2020/OpenMythos/metrix-e1-v1b-protocol-v1/metrix/e1-v1b/scripts/owner_setup_a100.sh && sha256sum owner_setup_a100.sh && bash owner_setup_a100.sh
   ```

   非 0 退出 → 按 P1 停止、退租(脚本以中文说明原因)。以 0 退出且最后一行为“完成”→ 按脚本末尾打印的四组命令分四次粘贴:(1) `cd ~/OpenMythos`、`git config user.name "<github-user-name>"`、`git config user.email "<commit-email>"`、`git config --global credential.helper 'cache --timeout=604800'`;(2) 单独一行 `git push --dry-run origin metrix-e1-v1b-protocol-v1`,在提示处输入 GitHub 用户名与对本仓库有 Contents 写权限的 personal access token;(3) `source ~/.bashrc`、`tmux new -s metrix`;(4) 在 tmux 中 `cd ~/OpenMythos && claude`,按提示登录。然后把本次的运行指令交给 Executor,从第 3.0 节的变量文件与第 3.1 节的核对开始。
3. **段 T 之后**(第 3.6 节、第 8 节停点 T):`gpu-trial` 为 PASS 时不需要操作。为 BLOCKED(ST20)或第 1 步的机器核对拒绝时:读报告,决定换机器重做(从 P1 开始,重做之前把对 `gpu_trial_redo` 的批准交给 Executor 入库)或停止 E1-V1B;同一台机器上不得重做。
4. **段 1–7 之间**(第 3.7 节、第 8 节):不需要任何操作,程序不等待;不要在 A100 的克隆中做 git 操作。
5. **停点 A**(第 5 节、第 8 节 A):`formal` 带停止码停止(ST21、ST22 除外)、不带停止码停止或崩溃 → 读报告;带停止码时终止前核对推送之后同意终止机器;不带停止码时等 Review Gate 确认之后再同意终止;是否重新开始由 Owner 决定。
6. **停点 B**(第 3.8 节、第 4 节、第 8 节 B):`formal` 以 `RESULT: PASS` 结束 → 读报告与 Review Gate 的意见,三选一:批准 TEST 生成与评测;分两次批准;或不批准 TEST(Executor 写 `test_declined`)。等待期间机器继续计费。
7. **停点 C**(第 3.11 节、第 6 节、第 8 节 C):TEST 评测结束或 TEST 路径上的停止 → 读报告;终止前核对推送之后明确同意终止机器。
8. **停点 E**(第 8 节 E):ST21 或 ST22 → 不需要对 TEST 作决定;终止前核对(PASS_EARLY_STOP)推送之后明确同意终止机器。
