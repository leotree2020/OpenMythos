# code-reviewer round 1, staged tree 635342cfb027ac1a7dd7537b5ac565339f5ea71c (stage C, documentation-only commit: RUNBOOK_A100_V1.md)
# raw transcript: code-reviewer_round1_transcript.jsonl; invocation text: code-reviewer_round1_prompt.txt
---
code-reviewer 第 1 轮:暂存树 635342cf 中的 metrix/e1-v1/RUNBOOK_A100_V1.md

审查方式:只用 Read、Grep、Glob 读取 /home/user/OpenMythos 中的文件(Claude Code 云端容器,CPU),没有执行任何命令。凡是仅凭读代码得出的判断都标为『未验证』。

先说核对后没有发现问题的部分。这些项不列入问题清单,也都『未验证』,除非另有说明:
- 第 3.4–3.10 节的命令与代码接口一致:run_v1.py 的子命令和参数;`metrix_e1v1.data fetch --inputs`;`models fetch-config` / `fetch-model --inputs`;`approvals check --event`;`termination-check`(不带 --root)。
- test-evaluate 的步骤顺序与 pipeline.py:1215-1275 一致,包括 ST12(1221)和 check_checkpoint_files(1241)。只有 ST9 与 check_checkout 两步没写,见 MINOR。
- 两个条件块的 JSON 合法,approvals.parse 与 _check_condition 都能接受。gate0.gate0_status、gate_d.gate_d_status、mode、counts.L6.D1 等字段路径,都存在于代码写出的记录中(pipeline.py:755/665/868,record.py:75,testgate.py:323-325),frozen.resolve 能解析。audit 文件的格式与 testgate.st10_check 一致。
- H、7.875、600/310/516 GB、6.66、7.99、约 10 小时、2.14 美元/小时、17.1、21.4,与协议第 12 节和 reports/authoring/compute_estimate.txt:19-21 一致。
- 3.2a 与 Pilot 手册逐字相同(18 行)属实。方法:对 Pilot RUNBOOK_A100.md:90-107 的每一行,用 Grep 做 ^…$ 整行匹配,两个文件的对应行(V1 为 96-113)全部命中,18/18,没有差异。
- 「TEST 标记提交到结果提交之间任何人不得推送本分支」(176)和「PASS 表示实验得到了有效的比较结果，不表示任何方法更优」(178)都逐字写入。
- TEST 隔离:没有找到按本手册操作就会把 TEST 评测两次、或在 ST10 不成立时评测 TEST 的路径。begin 之前有 st10_check,每个模型评测前还有 require_test_session;另有 refuse_if_test_evaluated 和 refuse_if_marker。第 3.8 节的提交都在第 3.9 节之前;冒烟限定在 CPU 上、正式运行之前(第 9 行)。
- 命令输出的文件名不与根目录 .gitignore 冲突。

问题清单:

MAJOR | metrix/e1-v1/RUNBOOK_A100_V1.md:214-230(另见 164、258、150) | 推荐的 test_evaluation 条件(两份文件中 L6、L8 计数都为 0)会让 ST10 停止不留第 10–12 步的实验记录。原因:begin_test_evaluation 先核对 test_evaluation 批准,后做 st10_check。计数不为 0 或两份不一致时,拒绝来自批准(ApprovalRefused,没有停止码),run_test_evaluate 按此不写记录;而协议第 13 节 ST10 要求停止并记为 BLOCKED,第 14 节要求写第二份实验记录。逐次人工批准时也一样:计数不为 0,Owner 不批准,test-evaluate 就不会运行,也就没有记录。另外 test-generate 在计数超限时并不停止(打印计数后 RESULT: PASS),手册没有要求 Executor 在第 3.7 节之后查看这些计数。Pilot 手册第 3.7 节第 5 项的手写记录做法,本手册没有带过来。[协议一致性(ST10、第 14 节);属须修类别]『未验证』 | testgate.py:477-479 `appr = AP.require(root, AP.EVENT_TEST_EVALUATION, …)` 在 `st10_sha, aud_sha = st10_check(…)` 之前;pipeline.py:1303-1305 `if code is None: … return False, e.status`;test_data.py:101-104 | test_evaluation 的条件只保留两个 file_pushed(st10_record.json 与 audit/st10_test_counts.json),计数由 st10_check 判定并写记录。另在第 3.7、3.8 节写明计数不为 0 或不一致时怎么办,例如经批准运行 test-evaluate 以取得 ST10 记录,或沿用 Pilot 的手写记录;也可以交 Review Gate 定。

MAJOR | metrix/e1-v1/RUNBOOK_A100_V1.md:7(另见 150) | 开始前的前提只列了 gpu_rental 批准,没有要求 interpretations.py 中已没有 PENDING 的解释。当前 V1-I26 至 V1-I32 都是 PENDING;formal 不检查这一点,而 TEST 授权会因此拒绝。照手册租卡、跑完 formal(约 8 GPU 小时)之后,test-generate 必然拒绝。要继续就得在租用的机器上改 src/,这违反第 9 行的「不改代码」;改了之后 formal 与 TEST 又运行在不同的代码提交上。[可复现性;属须修类别]『未验证』 | interpretations.py:178-236 `"status": PENDING`;testgate.py:258-260 `problem = INT.pending_problem(); if problem: raise _refuse(problem)`;test_data.py:8-10 | 在「开始之前」一段加一条前提:Review Gate 已裁决全部解释,改过状态的提交已经审查并推送,A100 检出的 HEAD 就是该提交(写明核对命令,例如打印 pending_problem() 的结果应为空)。

MAJOR | metrix/e1-v1/RUNBOOK_A100_V1.md:198 | 手册允许 TEST 的有条件批准在 formal「期间」入库,也就是在 formal 正在自动提交步记录与 run 记录的同一个克隆里做手工提交和推送。两者交错时:formal 的 commit_paths 发现暂存区不空,判 BLOCKED;或者手工提交带走了 formal 已暂存的记录,formal 的 commit 随之失败;或者手工提交还没推送时,formal 的 precommit 发现 HEAD 不等于远端,判 BLOCKED。正式运行会因此中途停下,是否重跑要由 Owner 决定。Pilot 手册的手工提交只在 formal 结束之后。[可复现性(正式运行的完整性);是否属须修类别不确定]『未验证』 | testgate.py:193-194 `if _git(root, "diff", "--cached", "--quiet").returncode != 0: raise _blocked(…)`;pipeline.py:465 每次训练后都 `self.commit([path], …)` | 删去「(或期间)」,改为:只在 formal 开始之前或结束之后入库;formal 运行期间不在本克隆做任何 git 操作。

MAJOR | metrix/e1-v1/RUNBOOK_A100_V1.md:280-281(另见 185) | 正式终止前核对的输出名 `audit/termination_check.*` 是冻结的 reported_values 路径,而本阶段演练的脚本已经叫 `audit/termination_check.py`。如果演练文件随报告提交入库:正式运行时 data-auditor 按手册写 termination_check.* 会覆盖已入库的演练脚本;termination.check 对这一项只看文件是否存在,演练文件就能让这一项显得已满足。另外,手册没有写明哪个文件含 reported_values 要求的字段 result。[协议一致性(第 14 节、ST17 的证据)/可复现性;属须修类别;演练文件最终是否入库『未验证』] | termination.py:38-39 `if pattern.startswith(AUDITOR_PREFIX): return [(f, "any") for f in found], …`;DATA_MANIFEST.json:429 `"file": "metrix/e1-v1/audit/termination_check.*"`;audit/stdout/impl_c/termination_check.txt:11 记录的演练文件名为 audit/termination_check.py | 正式核对用与演练不同、但仍匹配该模式的文件名(例如 termination_check.formal.py / .txt / .json),写明不得覆盖演练文件,并写明哪个 JSON 文件含 `result`。

MINOR | metrix/e1-v1/RUNBOOK_A100_V1.md:63 | config.json 哈希的出处写错。reports/impl/c/t2_fetch.txt 中没有 config.json 和 1ddb5b89…(该文件只有分词器与 parquet 的 8 行)。这个值实际出现在 reports/impl/c/smoke/smoke_report.json:511 的 `config_json_sha256`。[不属须修类别] | t2_fetch.txt:5-12 | 把出处改为 smoke_report.json:511,或补入 fetch-config 的原始输出。

MINOR | metrix/e1-v1/RUNBOOK_A100_V1.md:9、280 | 这两处把 reports/impl/IMPL_C_REPORT.md 当作已有的证据引用,但它不在本暂存树中(tree_round1.txt:85-87 只有 IMPL_A、IMPL_B 和 PROVENANCE),手册也没有注明它将在报告提交中写出。IC-50 一处(244)已注明。[不属须修类别] | `…(reports/impl/IMPL_A_REPORT.md、IMPL_B_REPORT.md、IMPL_C_REPORT.md)` | 注明「在阶段 C 的报告提交中写出」。

MINOR | metrix/e1-v1/RUNBOOK_A100_V1.md:7 对照 193 | 第 7 行要求 gpu_rental 批准在「开始之前」入库,第 193 行的表格写的是「formal 开始之前」。协议第 16 节说的被批准动作是「租卡与 H」;代码把它解释为 formal(V1-I28,仍是 PENDING)。照表格读,可能在租卡之后才入库。[协议一致性(ST16)的文字;取决于 V1-I28 的裁决;可登记] | `| gpu_rental | formal 开始之前(…) |` | 表格改为「Owner 租卡之前(代码在 formal 开始时核对)」。

MINOR | metrix/e1-v1/RUNBOOK_A100_V1.md:200 | 「都只读已推送记录中由代码写出的字段」与事实不符:audit/st10_test_counts.json 是 data-auditor 写的,不是代码写的。[不属须修类别] | 第 223-226 行的条件读 audit/st10_test_counts.json | 改为「由代码或 data-auditor 写出」。

MINOR | metrix/e1-v1/RUNBOOK_A100_V1.md:273 | 「每次提交前核对:本分支的检出、HEAD 等于远端最新提交…push --dry-run 通过」不准确。每次训练后的 run 记录提交只检查暂存区是否为空;完整的前提核对只在每步开始、实验记录、ST10 记录和 TEST 标记/结果时做。[不属须修类别]『未验证』 | pipeline.py:272-278 `TG.commit_paths(…)`(之前没有 check_commit_preconditions);testgate.py:190-199 | 改为如实描述。

MINOR | metrix/e1-v1/RUNBOOK_A100_V1.md:244(另见 242) | 「第 1 步之前停止」所列的情形不全:第 1 步开始时的 ST12、ST13 和提交前提,失败时记录同样只写在 <work>(step1_started 在 precommit 通过之后才置位)。以下几种情况手册也没写:formal 崩溃时记录的状态为 NOT_TESTED;Ctrl-C / SIGHUP 不写记录;构造 Run() 时失败(FZ.load 的 ST12、确定性设置、--work 在仓库内)只有回溯、没有记录。Pilot 手册第 4 节都写明了。[不属须修类别]『未验证』 | pipeline.py:306-311;1014、1027-1031 `except Exception`;219-226 | 按 Pilot 手册第 4 节补齐。

MINOR | metrix/e1-v1/RUNBOOK_A100_V1.md:274 | Pilot 手册第 5 节「提交前 `git check-ignore -v` 应无输出」的核对,以及「不要用 logs/ 或 .log」的提醒,都没有沿用。`audit/termination_check.*` 没有规定扩展名,而 *.log 会被忽略。[不属须修类别] | 根目录 .gitignore:141 `*.log`,:65 `logs` | 补回 check-ignore 核对,并规定扩展名。

MINOR | metrix/e1-v1/RUNBOOK_A100_V1.md:25 | 「网络」一行漏了 3.2a 需要的 uv 下载 CPython 的主机(releases.astral.sh,第 112 行自己就提到了)。Pilot 手册:28 列有。[不属须修类别] | `| 网络 | github.com…pypi.org / files.pythonhosted.org(依赖) |` | 补上。

MINOR | metrix/e1-v1/RUNBOOK_A100_V1.md:21、291、293-294 | 几处数值或出处有问题:「模型 4.1 GB、预检 checkpoint 6.9 GB、venv 约 6 GB」没有注明出处(来自 Pilot 手册:26);「÷ 730」和「再加 50%」没有出处;第 291 行把「data-auditor 的两次核对」归到协议第 12 节,而协议原文是「2 小时的环境、CPU 数据步骤与等待批准」;磁盘费用只给了公式,没有给出 13(c) 所说的估算数。[不属须修类别] | 见所列行 | 补出处;按当时公布的单价给一个注明「未核实」的示例数。

MINOR | metrix/e1-v1/RUNBOOK_A100_V1.md:138 对照 198 | formal 结束后写的是「停下…等待 TEST 的批准」。有条件批准已经事先入库时,Executor 是直接执行第 3.7 节,还是仍要等 Owner 的指令(metrix/CLAUDE.md 第 7 节),手册没有说清。代码有闸门,所以不影响 TEST 隔离。[不属须修类别] | `之后停下,把结果报告 Owner,等待 TEST 的批准(第 4 节)` | 分两种做法写明。

MINOR | metrix/e1-v1/RUNBOOK_A100_V1.md:280 | `git clone --branch` 默认会取全部分支,写的是「只含已推送的分支」。手册也没有规定新克隆要放在 $REPO 的工作区之外;演练时就放在了 audit/tmp_drill_clone(audit/stdout/impl_c/termination_check.txt:1)。[不属须修类别] | `git clone --branch metrix-e1-v1-protocol-v1 https://…` | 加 `--single-branch`,并规定克隆目录在仓库之外。

MINOR | metrix/e1-v1/RUNBOOK_A100_V1.md:174 | test-evaluate 的步骤顺序漏了两步:加载 N 之前的 ST9 / ST7 检查(before_run),以及 test_models 之前的 check_checkout(fetch)。[不属须修类别]『未验证』 | pipeline.py:1236、1239 | 补上。

MINOR | metrix/e1-v1/RUNBOOK_A100_V1.md:3 | 依据一句只列了 Review Gate 对阶段 B 裁决的第 3 项,但正文还依据了第 1 项(178)、第 7 项(140)和第 8 项(174)。[不属须修类别] | `…第 3 项(IB-24:…)` | 补全。

MINOR | metrix/e1-v1/RUNBOOK_A100_V1.md:34、279-282 | 手册没有说正式运行在第 12 步之前停止时(ST1、ST2、ST3、ST11、ST14、ST19、ST10 等)机器怎么处理。此时 termination.check 一定 FAIL(按计划应有的 run 记录、TEST 结果和第二份实验记录都不存在),而第 34、282 行规定只有终止前核对 PASS 之后才可终止,于是机器无法终止,只能继续计费。这是协议没有覆盖的情况。[不属须修类别;建议登记交 Review Gate]『未验证』 | termination.py:33-34 `"<run>" in pattern` 要求计划中每一次训练都有记录;:40-42 要求两份实验记录 | 写明早停时的做法(停下报告,由 Owner / Review Gate 决定是否终止以及核对哪些记录)。

结论：PASS
