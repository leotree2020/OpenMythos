# code-reviewer round 1, staged tree 536eec00ffc31b4893f67818be1824249325da5a (stage C patch work commit)
# raw report extracted unchanged by metrix/e1-pilot/reports/round6/review_extract.py from code-reviewer_round1_transcript.jsonl
---
code-reviewer 第 1 轮：审查对象是暂存树 536eec00ffc31b4893f67818be1824249325da5a（HEAD 5a6ac2b1）。我按仓库中的 .claude/agents/code-reviewer.md 执行，只读代码、diff 与协议，没有运行任何命令。结论：没有 BLOCKER，2 条 MAJOR（都属于协议一致性，有不确定之处），13 条 MINOR。

依据：review_input_round1_code.diff；工作区的 pipeline.py、termination.py、test_data.py、interpretations.py、train.py、evaluate.py、testgate.py、record.py、errors.py、run_v1.py；METRIX_E1V1_PROTOCOL.md 第 10、12、13、14 节；DATA_MANIFEST.json 的 reported_values；IMPL_C2_OWNER_MESSAGE.md；DEFERRED_MINORS.md 第 7 节；Task Order 第 3、9、11 节；Pilot 的 run_test_generate。

**核对后未发现问题的部分**
- 第 1 项：33 条解释的 status 都是 ACCEPTED_C 等值文本，按代码 pending() 为空。V1-I1、V1-I23、V1-I30 补的文字与代码一致（approvals.require 的 at_commit 参数；testgate.test_models 对 n_dev 记录的 `_refuse`）。V1-I32 的三处改写（IC-52 (a)–(c)）基本一致，残余见第 4、5 条。
- 第 2 项：evaluate.score_d2 在 dev 与 test 上都写 answer_index（evaluate.py:239-241），所以 D2_KEYS["test"] 加入该键不会在标记之后引发 KeyError。write_test_detail 只在每个模型的 evaluate_model(split="test") 之后调用（pipeline.py:1338-1344），并随结果在 finish 时提交。termination.test_details_problems 核对序号在 0–3 且有 4 个字母分数。
- 第 3 项：只有带停止码的 ProtocolStop 才写入停止文件（test_data.py:97-100）；停止文件须在仓库外且事先不存在。run_test_generate 写出第 10–12 步的实验记录：step 为 10、test_begun 为 False，status 取停止文件中的值。停止消息只含计数与哈希（damage_data.py:251、320），不含 TEST 内容。
- 第 5 项与 TEST 隔离：
  - 执行顺序为：已评过拒绝 → 授权 → ST12 → ST8 → 读记录 → 在 CPU 上载入 N → test_models（IB-47）→ check_checkpoint_files → verify_checkpoint_hashes → 进入 try → before_run（GPU 时钟由此打开，ST9 与 ST7 的事前判断）→ GPU 上的 N 哈希须等于 CPU 上的值 → begin（ST10、写标记）。
  - CPU 段只读取 checkpoint，cpu_base_model 不调用 first_load，所以 GPU 时钟未打开。
  - TEST 已评过的拒绝仍在最前；ST10 仍在写标记之前由 begin 判定。没有新的 TEST 路径。
  - load_model 在任何设备上都以 float32 载入（train.py:600-602），CPU 与 GPU 上的 N 哈希应当相同（未验证）。
- 新测试确实检验了所称行为：
  - 改一个字节（文件大小不变）时 check_checkpoint_files 能通过，由 CPU 重算哈希拦下；调用序列只有 ["ST12","cpu_base"]，没有 gpu_clock，也没有调用 begin；run_test_evaluate 返回 (False, "BLOCKED") 且不写实验记录。
  - 早停清单：第 6 步的 ST3 列出 20 个不同文件（14 个 run、gate0、selection_freeze、st10、test 结果、test_details/、第 10–12 步实验记录），第 10 步恰好 3 个；两种情形都完整且不多列。
- 第 6 项：RUNBOOK 开头与第 4 节表格已统一为「formal 开始之前入库并推送」；formal_approvals 经 AP.require 要求已推送。

**问题清单**

MAJOR | /home/user/OpenMythos/metrix/e1-v1/src/metrix_e1v1/termination.py:182-201、287 | 早停的触发条件是「任一实验记录的 stop 非空」。崩溃（run_formal 写 code、status 均为 None 的 stop，pipeline.py:1043-1045；标记之后的崩溃，pipeline.py:1399-1401）、ImplementationFail 等无停止码的停止都被当作早停，(a)(b) 满足时得到 PASS_EARLY_STOP。裁决第 4 项与 RUNBOOK 第 6 节（RUNBOOK_A100_V1.md:281，例举的都是 ST 码）限定为「因停止条件结束」，(c) 要求写明停止码，而崩溃没有停止码。类别：协议一致性（ST17、裁决第 4 项的适用范围）。不确定之处：Review Gate 是否有意把崩溃与无码停止也纳入早停。 | `stops = [x for x in records if x["stop"] is not None]`；`ok = PASS_EARLY_STOP if stop is not None else "PASS"` | 只有 stop.code 非空时进入早停核对，崩溃与无码停止的结论为 FAIL 并写明原因；或交 Review Gate 确定范围，并同步 V1-I33 与 RUNBOOK 第 6 节的文字。

MAJOR | /home/user/OpenMythos/metrix/e1-v1/src/metrix_e1v1/termination.py:204-210；/home/user/OpenMythos/metrix/e1-v1/src/metrix_e1v1/interpretations.py:271-283（V1-I33） | 停止所在的步骤被当作「未执行」：该步的 reported 文件只有出现在停止命令自报的 records_written 中才要求存在，否则列为 NOT_PRODUCED。裁决 (b) 要求「已执行各步」的项存在，而停止步骤是部分执行的。后果有两点：(i) 一步之中停止而未写该步记录的路径会得到 PASS_EARLY_STOP，例如第 2 步 before_run 中的 ST7、ST9，训练中途的 ST6、ST7、ST18（已评测的剂量点从未入库）；这与 RUNBOOK 一般规则「一步之中的停止先写并提交该步的记录」（RUNBOOK_A100_V1.md:246）不一致，而核对检查不出来。(ii) 核对依赖被核对命令的自报清单。V1-I33 在本提交以 ACCEPTED 登记了这一具体读法，但裁决原文没有这一层，Review Gate 没有见过它。类别：协议一致性（第 14 节报告清单、ST17）。不确定之处：裁决的「已执行各步」是否包括停止所在的步骤。 | `return step_of(rel, plan) < stop["step"] or rel in stop["written"]` | 交 Review Gate 确认读法。至少对有步骤记录的步骤（1、2、3、4、7、9），停止发生在 step_start 之后时要求该步记录存在，或在 NOT_PRODUCED 行中单独标出「停止所在步骤，未写记录」。

MINOR | /home/user/OpenMythos/metrix/e1-v1/src/metrix_e1v1/pipeline.py:1272-1277、1402-1404 | 标记之后的停止：write_test_detail 写出的 test_details 不在 r.uncommitted 中，final_record 不提交它们；records_written 写死为 []；完成时的 test-evaluate 记录根本没有 records_written，与 V1-I33「每份记录写明命令写出的记录」不符。工作区留下未跟踪文件，(a) 必然 FAIL，「标记之后、已评过模型」的停止永远到不了 PASS_EARLY_STOP。这是偏严，不会错误放行。不属实质类别。 | `return R.write_record(rec, r.res_dir / TEST_DETAILS / ...)`；`{"stopped": str(e), "test_begun": True, "records_written": []}` | 登记，交 Review Gate。

MINOR | /home/user/OpenMythos/metrix/e1-v1/src/metrix_e1v1/interpretations.py:249；/home/user/OpenMythos/metrix/e1-v1/src/metrix_e1v1/pipeline.py:1073-1074 | V1-I32 与 run_test_generate 的 docstring 写生成器只把「ST12 of the inputs or the data directory」写入停止文件。代码对任何带码的停止都写，包括 generate_test 首行 FZ.load() 抛出的冻结文件 ST12；test_data 的 docstring 与 RUNBOOK:246 写的是「冻结文件、输入或数据目录」。三处文字不一致。不属实质类别。 | test_data.py:98 `if a.stop_record is not None and e.stop is not None:`；test_data.py:105 `fz = FZ.load()` | 统一文字。

MINOR | /home/user/OpenMythos/metrix/e1-v1/src/metrix_e1v1/interpretations.py:240-270（V1-I32） | 「when that commit or push itself fails, ... the failure is logged and the Owner decides」：在 stop 为 None（运行完成）时，final_record 会重新抛出提交失败，不只是记日志。这是 IC-52 (c) 的残余。不属实质类别。 | pipeline.py:960-963 `except ProtocolStop as e: r.log(...); if stop is None: raise` | 补写完成时的提交失败会抛出。

MINOR | /home/user/OpenMythos/metrix/e1-v1/RUNBOOK_A100_V1.md:183 | 最坏情形「90 + 9 = 99」重复计算了 F@d0（它就是 F 的剂量点之一），应为 96。L 的 checkpoint 在 CPU 上要算两次 state_sha256（train.py:398、412），每个约 30 秒以上，「25–30 秒」偏低。时长与费用估计未实测（未验证）。不属实质类别。 | 「90 + 9 = 99 个」 | 改为 96，注明 L 多一次哈希。

MINOR | /home/user/OpenMythos/metrix/e1-v1/src/metrix_e1v1/pipeline.py:1218-1229、1318 | 死代码：cpu_base_model 的冒烟分支不可达（test_evaluate 只在 formal 模式运行，测试中又替换了该函数）；verify_checkpoint_hashes 的返回值在生产代码中被丢弃。 | `if not r.mode.formal: raise ImplementationFail("TEST is evaluated in formal mode only")` | 删去或注明只为测试保留。

MINOR | /home/user/OpenMythos/metrix/e1-v1/src/metrix_e1v1/pipeline.py:112-113、156-167 | D2_KEYS 的 "dev" 与 "test" 已相同，unit_rows 的 split 参数不再起作用。 | 两个元组相同 | 合并，或注明保留的原因。

MINOR | /home/user/OpenMythos/metrix/e1-v1/src/metrix_e1v1/termination.py:47-53；/home/user/OpenMythos/metrix/e1-v1/src/metrix_e1v1/pipeline.py:1067 | 协议第 10 节的步骤号在两个模块中各写死一份，与 pipeline 的 step_start(k) 没有相互核对。它们不属于 Task Order 第 3 节第 4 条列举的数值，只是魔法数字与重复。 | `STEP_OF_METHOD = {"Z0": 4, "P+": 4, "F": 6, ...}`；`TEST_GENERATE_STEP, TEST_EVALUATE_STEP = 10, 11` | 集中到一处，或加测试核对。

MINOR | /home/user/OpenMythos/metrix/e1-v1/tests/test_step11.py:1181-1205、1067-1079 | 覆盖缺口：(a) 集成测试替换了 test_models 与 cpu_base_model，并排除了 L；「真实的 cpu_base_model 不打开时钟」与「用 CPU 上的 N 哈希做 IB-47」只能由读代码确认（未验证）。(b) D2 序号测试用的是人造行，没有经过 evaluate_model（我已读代码确认 score_d2 写了该键）。 | `monkeypatch.setattr(P, "cpu_base_model", ...)`；`if not k.startswith("L-")` | 登记；可加一个直接调用真实 cpu_base_model（冒烟模型）并断言时钟未打开的测试。

MINOR | /home/user/OpenMythos/metrix/e1-v1/tests/test_termination.py:24 | 从另一个测试模块导入 fixture，应放在 conftest.py。 | `from test_testgate import box, git  # noqa: F401` | 移到 conftest.py。

MINOR | /home/user/OpenMythos/metrix/e1-v1/reports/impl/c2/t3_tested_tree_vs_reviewed_tree.txt:1-12；/home/user/OpenMythos/metrix/e1-v1/reports/impl/c2/t2_smoke.txt:6-14 | 证据链（可复现性证据，风险低，未验证）：t3 比较的是 9859fc86 与 079938f5，而本轮审查对象是 536eec00（tree_round1.txt:306 含 t3 本身），没有 9859fc86 对 536eec00 代码路径的直接输出。t2 的 `git write-tree` 因 index.lock 失败（exit=128，pytest 与冒烟并发运行），冒烟所用的树只能由 t1 间接证明。我读到的工作区代码与 review diff 一致，但没有运行 git。 | t3:3 `git diff --stat 9859fc86… 079938f5…`；t2:7 `fatal: Unable to create '.../index.lock': File exists.` | 报告中补 `git diff --stat 9859fc86 536eec00 -- src tests run_v1.py RUNBOOK` 的原始输出；冒烟与 pytest 不并发运行。

MINOR | /home/user/OpenMythos/metrix/e1-v1/src/metrix_e1v1/termination.py:241-249、182-201 | 早停清单的边缘情形（防范对象范围外）：(1) 第二份实验记录作为 NOT_PRODUCED 时，file 字段是带说明的通配模式而非路径；(2) 停止在第 10 步之前而仓库中已有第 10–12 步记录时，仍把它列为 NOT_PRODUCED；(3) Owner 决定重跑后，旧的停止记录仍使完整运行得到 PASS_EARLY_STOP 而不是 PASS。 | `gone(e["value"], "%s (the record of steps 10-12)" % pat)`；`first = min(known, key=...)` | 登记。

MINOR | /home/user/OpenMythos/metrix/e1-v1/RUNBOOK_A100_V1.md:9 | 引用的 reports/impl/IMPL_C2_REPORT.md 不在本树中（tree_round1.txt 没有这个文件），要到报告提交才出现。 | 「`reports/impl/IMPL_C2_REPORT.md`」 | 登记，或注明见之后的报告提交。

MINOR | /home/user/OpenMythos/metrix/e1-v1/src/metrix_e1v1/pipeline.py:1252-1259、1396-1398 | CPU 核对不等时，BLOCKED 只出现在日志与返回值中，不写实验记录。这与裁决第 5 项、V1-I32 一致，但之后 termination-check 不会识别为早停（结论 FAIL），仓库中也没有这次 BLOCKED 的记录。 | `raise ProtocolStop(None, "BLOCKED", "TEST not started (no marker written): ...")` | 登记；RUNBOOK 写明须保存命令输出，并在给 Owner 的报告中引用。

结论：PASS
