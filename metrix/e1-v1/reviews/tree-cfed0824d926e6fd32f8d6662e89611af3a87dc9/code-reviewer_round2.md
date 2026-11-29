# code-reviewer round 2 (last round of this commit), staged tree cfed0824d926e6fd32f8d6662e89611af3a87dc9 (stage C, documentation-only commit: RUNBOOK_A100_V1.md)
# raw transcript: code-reviewer_round2_transcript.jsonl; invocation text: code-reviewer_round2_prompt.txt
---
code-reviewer 第 2 轮:暂存树 cfed0824d926e6fd32f8d6662e89611af3a87dc9 中的 metrix/e1-v1/RUNBOOK_A100_V1.md(纯文档提交,本提交 code-reviewer 的最后一轮)

审查方式:先读了仓库中的 .claude/agents/code-reviewer.md。其 frontmatter 的 tools 行为 `Read, Grep, Glob`,与我已加载的工具一致。审查在 Claude Code 云端容器(CPU)中进行,只用 Read、Grep、Glob 读取 /home/user/OpenMythos 下的文件,没有执行任何命令。凡是仅凭读代码得出的判断都标为『未验证』。工作区中的 RUNBOOK 与暂存区相同(调用方说明)。review_input_round2.diff 只含这一个新文件(`new file mode`,index 71418a8)。

一、第 1 轮的 4 个 MAJOR:核对结果

- MAJOR 1(ST10 不留记录):已解决。『未验证』,但有一条已提交的测试输出,见本条末尾。
  - begin_test_evaluation 的顺序是:
    - testgate.py:477 `AP.require(root, AP.EVENT_TEST_EVALUATION, …)`
    - :479 `st10_check(…)`
    - :492 才写标记
  - `file_pushed` 条件只做 `pushed_bytes`,随后 `return True, "pushed"`(approvals.py:201-204)。因此两个文件都已推送时,批准一定通过,判定交给 st10_check。
  - st10_check 的最后一步是 `STP.st10(...)`(testgate.py:380)。stops.py:160-164 为 `raise Stop("ST10", "BLOCKED", …)`,带停止码。
  - run_test_evaluate 中:
    - 标记还没写出时 `began` 为 False(pipeline.py:1298)。
    - `code = getattr(e, "stop", None)` 得到 "ST10",不走 `code is None` 的不写记录分支(1303-1305)。
    - 于是 `final_record(r, "steps10-12", …)` 写出并提交实验记录(1315;final_record 见 938-954)。
  - test_data.py:101-104 先打印计数,然后无条件 `print("RESULT: PASS")`。手册第 168 行“计数超限时并不停止”属实。
  - 标记写出之前没有任何 TEST 评测。evaluate 依赖 begin 返回的 session;require_test_session 在每个模型评测前还会再做一次 st10_check(testgate.py:523)。
  - 已提交的测试:tests/test_step11.py:296-304 参数化了 `ProtocolStop("ST10", "BLOCKED", …)`,断言“标记之前停止时写一份 steps10-12 记录,且 stop.code == ST10”。已提交的测试输出 reports/impl/c/t7_wc2r2_pytest.txt:15 为 `298 passed`。这次运行针对暂存树 3e44b9a9…,该树是否就是当前 HEAD 的代码树,我没有核对。

- MAJOR 2(开始前须没有 PENDING 的解释):已解决。命令能否实际运行『未验证』。
  - interpretations.py 全文(1-254 行)没有任何 import 语句。metrix_e1v1/__init__.py 只有 docstring。所以 `PYTHONPATH=metrix/e1-v1/src python3 -c "from metrix_e1v1 import interpretations as I; …"` 只依赖标准库,不依赖 venv。
  - 仓库根目录下没有同名的 `metrix_e1v1*`(Glob 无结果),import 不会被遮蔽。
  - 没有 PENDING 时 `pending_problem()` 返回 None(244-249),输出为 `pending: None`。
  - formal 确实不检查这一点:`pending_problem` 只出现在 testgate.py:258、279 与 leakage.py:334,pipeline.py 里没有。
  - V1-I26 至 V1-I32 为 PENDING 属实(interpretations.py:178-236)。

- MAJOR 3(formal 期间入库批准):对本克隆已解决。手册给出的理由与代码一致:
  - commit_paths 要求暂存区为空(testgate.py:193-194)。
  - check_commit_preconditions 与 check_checkout 要求 HEAD 等于远端最新提交(testgate.py:165-166、180-182)。
  - 遗留问题见新 MINOR 5。

- MAJOR 4(终止前核对的文件名):已解决。『未验证』(没有运行 glob 或 check-ignore)。
  - termination.py:36-37 并不对整条路径做 fnmatch,而是在 `metrix/e1-v1/audit/` 目录下执行 `Path.glob("termination_check.*")`。`*` 在同一路径段内匹配任意字符,包括点,所以能匹配 `termination_check.formal.json`、`.py`、`.txt`、`.md`。若按 fnmatch,`fnmatch("termination_check.formal.json", "termination_check.*")` 也为真。
  - 演练文件中只有 `audit/termination_check.py` 匹配:
    - `termination_check_drill*.md` 的分隔符是下划线,不匹配;
    - `audit/stdout/impl_c/termination_check*.txt` 在子目录中,而 glob 不递归;
    - `__pycache__` 下的文件不匹配,且已被忽略。
  - `pattern.startswith(AUDITOR_PREFIX)` 时,文件以 "any" 种类返回(termination.py:38-39),check() 对非 json 种类只看文件是否存在(109-110)。手册第 287 行“--include-auditor 会把它算作已存在”属实。run_v1.py:53-55、68 确有 `--include-auditor`。
  - 根目录 .gitignore 与 metrix/e1-v1/.gitignore 中没有能匹配 `.formal.py/.txt/.md/.json` 的规则:`*.py[cod]` 不匹配 `.py`;`*.log` 已被手册排除。

二、问题清单(本轮新发现;都不属须修类别,除非另有说明)

MINOR | metrix/e1-v1/RUNBOOK_A100_V1.md:9 | 交叉引用写错。“租用的机器上不改代码”在下一段(第 11 行),不在上一段(第 7 行,批准)。[可读性;不属须修类别] | `而租用的机器上不改代码(上一段)` | 改为“(下一段)”。

MINOR | metrix/e1-v1/RUNBOOK_A100_V1.md:95 | 「开头第三段」指错。开头各段依次为第 3、5、7、9 行,第三段是第 7 行(批准);PENDING 的前提是第 9 行,即第四段。[可读性;不属须修类别] | `#     没有 PENDING 的解释(开头第三段)` | 改为“开头第四段”,或写“开头‘开始之前还必须没有 PENDING 的解释’一段”。

MINOR | metrix/e1-v1/RUNBOOK_A100_V1.md:9 对照 96 | 前提写的是“不满足就不租卡”,但唯一的核对命令在第 3.1 节,也就是租卡之后。手册没有给出租卡前的核对(例如在 CPU 环境中对已推送的 HEAD 运行同一命令)。第 3.1 节打印的不是 `pending: None` 时怎么办,也没有写明;第 3.0 节对不满足的情况写了“停止、退租、报告 Owner”。TEST 隔离不受影响,代码会拒绝。[可复现性的边缘;不属须修类别] | `第 3.1 节的核对命令打印 pending: None 才继续` | 补一句租卡前在 CPU 环境用同一命令核对已推送的 HEAD;第 3.1 节不满足时停止、退租、报告 Owner。

MINOR | metrix/e1-v1/RUNBOOK_A100_V1.md:168-170 | 第 4、5 项说 ST10 一定写记录,但 st10_check 在调用 STP.st10 之前还有若干结构性拒绝,都是 `_refuse`,即 ImplementationFail,不带停止码。例如:计数文件的 kind 或 frozen_commit 不对;data-auditor 计数的文件哈希与 ST10 记录不同;ST10 记录与授权不绑定。这些情况下 test-evaluate 不写第 10–12 步的记录(pipeline.py:1303-1305)。第 5 项只让 Executor 对照计数,没有对照计数文件中的两个哈希与 st10_record.json 的 `files`。[协议第 14 节的边缘,协议没有覆盖;不属须修类别]『未验证』 | testgate.py:370-375 `raise _refuse("the data-auditor counted other TEST files than the ST10 record names")` | 第 5 项的对照加上两个哈希;不一致时停下报告,交 Review Gate。

MINOR | metrix/e1-v1/RUNBOOK_A100_V1.md:205 | 只禁止了“本克隆”中的 git 操作。formal 期间从别的克隆(例如 CPU 环境)推送本分支,同样会使下一步开始时 check_checkout 判为 BLOCKED,或使 formal 的推送被拒。期间重启 Claude Code 时,它的启动检查与自身的 git status 也属于 git 操作;第 183 行对 TEST 窗口写了“不启动或重启 Claude Code”,formal 窗口没有写。[可复现性(正式运行的完整性)的边缘;不在防范对象范围内;不属须修类别] | `**formal 运行期间不在本克隆中做任何 git 操作**` | 仿照第 183 行,写“formal 运行期间任何人不推送本分支,不重启 Claude Code”。

MINOR | metrix/e1-v1/RUNBOOK_A100_V1.md:170 | 有条件批准下计数超限或两份不同时,Executor 明知 ST10 应当触发,仍运行 test-evaluate,只靠代码闸门挡住评测。Pilot 手册:161 在这种情况下不运行评测。按代码读,闸门可靠(testgate.py:479 在 :492 之前;test_step11.py:296-304)。但手册没有要求事后确认三点:输出中有 `STOP before the TEST marker (stop ST10`;`results/test_evaluation_marker.json` 不存在;停止码确为 ST10。ST7 的事前判断或 ST12 可能先以别的停止码触发。[TEST 隔离:没有找到会评测 TEST 的路径;不属须修类别]『未验证』 | `test-evaluate 在写标记之前以 ST10 停止,写出 BLOCKED 的实验记录,TEST 不评测` | 加上这三项事后核对。

MINOR | metrix/e1-v1/RUNBOOK_A100_V1.md:280-285 | 核对的第 (1) 项会检查清单中的 `audit/termination_check.*`(字段 result),而这一项正是本次核对的输出。在新克隆中,正式输出还不存在,只有演练文件 termination_check.py 能匹配,而它不是 JSON,也没有 result 字段。手册没有说第 (1) 项怎样处理这一项。若计为缺项,缺项数至少为 1,结论就不是 PASS,触发 ST17,机器不能终止。演练把它作为“[output of this check]”处理,见 audit/stdout/impl_c/termination_check.txt:11。[协议第 14 节(ST17)的边缘;有演练先例;不属须修类别] | `(1) 确认 DATA_MANIFEST.json reported_values 的每个文件与字段都存在` | 写明这一项是本次核对的输出,由第 2 项的 formal.json 满足,不计入第 (1) 项的缺项数。

MINOR | metrix/e1-v1/RUNBOOK_A100_V1.md:207 | 第 1 轮的 MINOR 仍然成立,而且现在更不准确:test_evaluation 的两个条件都是 `file_pushed`,不读任何字段;`audit/st10_test_counts.json` 是 data-auditor 写的,不是代码写的。[不属须修类别] | `推荐的条件(都只读已推送记录中由代码写出的字段;…)` | 改为“test_generation 读代码写出的字段;test_evaluation 只要求两个文件已推送”。

MINOR | metrix/e1-v1/RUNBOOK_A100_V1.md:288 | `git add` 的路径写成 `audit/termination_check.formal.*`。在 $REPO(仓库根目录)下照字面执行,pathspec 不会匹配任何文件。[可读性;不属须修类别] | `只 git add audit/termination_check.formal.*` | 写全为 `metrix/e1-v1/audit/termination_check.formal.*`。

三、第 1 轮其余结论的现状(14 个 MINOR,本轮都没有改;行号已换算到本树)

MINOR | RUNBOOK_A100_V1.md:65 | config.json 哈希的出处仍为 t2_fetch.txt,该文件中仍然没有 config.json 和 1ddb5b89…(t2_fetch.txt 只在第 6、22 行出现 tokenizer_config.json)。仍成立 | — | 同第 1 轮。
MINOR | RUNBOOK_A100_V1.md:11 | 把 IMPL_C_REPORT.md 当作已有的证据引用,没有注明它将在报告提交中写出。第 287 行已注明“在阶段 C 的报告提交中写出”,第 11 行没有。部分解决 | — | 第 11 行同样注明。
MINOR | RUNBOOK_A100_V1.md:7 对照 200 | gpu_rental 的入库时机:第 7 行写“开始之前”,表格写“formal 开始之前”。仍成立 | — | 同第 1 轮。
MINOR | RUNBOOK_A100_V1.md:273 | “每次提交前核对”的描述不准确(每次训练后的 run 记录提交只查暂存区是否为空)。仍成立 | — | 同第 1 轮。
MINOR | RUNBOOK_A100_V1.md:244 | “第 1 步之前停止”所列的情形不全(ST12、ST13 与提交前提;崩溃、Ctrl-C、构造 Run 时失败)。仍成立 | — | 同第 1 轮。
MINOR | RUNBOOK_A100_V1.md:274 | 5.3 的一般手工提交仍然没有 check-ignore 核对和“不用 .log / logs/”的提醒;第 6 节(286、288)已对终止前核对的文件补上。部分解决 | — | 同第 1 轮。
MINOR | RUNBOOK_A100_V1.md:27 | “网络”一行仍漏了 uv 下载 CPython 的主机 releases.astral.sh(第 116 行自己提到了)。仍成立 | — | 同第 1 轮。
MINOR | RUNBOOK_A100_V1.md:23、298、300-301 | 几处数值没有出处,或出处写错。仍成立 | — | 同第 1 轮。
MINOR | RUNBOOK_A100_V1.md:142 | 有条件批准已事先入库时,formal 结束后是否仍需等待 Owner 的指令,没有说清。仍成立 | — | 同第 1 轮。
MINOR | RUNBOOK_A100_V1.md:280 | 缺 `--single-branch`;新克隆的位置没有规定在仓库之外。仍成立 | — | 同第 1 轮。
MINOR | RUNBOOK_A100_V1.md:181 | test-evaluate 的步骤顺序漏了 before_run(ST9 / ST7)与 check_checkout 两步。仍成立 | — | 同第 1 轮。
MINOR | RUNBOOK_A100_V1.md:3 | 依据一句没有列出阶段 B 裁决的第 1、7、8 项。仍成立 | — | 同第 1 轮。
MINOR | RUNBOOK_A100_V1.md:36、38、289 | 第 12 步之前早停时机器怎么处理没有写(termination.check 必然 FAIL,机器无法终止)。仍成立;第 171 行“Owner 不批准”的情形同样会走到这里 | — | 同第 1 轮,建议登记交 Review Gate。
MINOR | RUNBOOK_A100_V1.md:207 | “由代码写出的字段”。仍成立,见本轮第二节的同号条目 | — | —

第 1 轮“核对后没有发现问题”的各项在本树上仍成立:
- 新的 test_evaluation 条件块是合法 JSON。每个条件的键恰为 {kind, path},路径都在 metrix/e1-v1/ 之下,approvals._check_condition 能接受(approvals.py:91-102)。
- 3.2a 区块没有改动。
- 没有找到按本手册操作就会把 TEST 评测两次,或在 ST10 不成立时评测 TEST 的路径。本轮的第 3.8 节第 5 项让 Executor 在 ST10 应当触发时运行 test-evaluate,但标记之前的 st10_check 与每次评测前的 require_test_session 都能挡住。按防范对象,范围外的情况只记 MINOR。

结论：PASS
