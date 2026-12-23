code-reviewer 第 2 轮（最后一轮）：METRIX-E2 实现，第 1 个工作提交。审查对象是暂存树 6675008bbb461014453ef00e3df49af5c4f86c77，HEAD 为 98d254d02605569577537b9a5763de4ecbce0018。

**审查条件**
- 定义：先读了仓库中的 /home/user/OpenMythos/.claude/agents/code-reviewer.md，tools 行为 "Read, Grep, Glob"，与已加载的定义一致（另见 step0_tools.txt:156-162）。
- 运行环境：没有运行任何代码，也没有调用 git，只用 Read、Grep、Glob 读了仓库文件。
- 判断的等级：
  - 引用暂存树中原始输出（wc1_*.txt、smoke_report.json、make_drill_inputs.txt）的判断视为已验证。这些文件随本提交入库，尚未提交。
  - 引用 metrix/e2/reviews/tree-6675008bbb46/step0_tools.txt 的判断同样视为已验证。注意它目前未跟踪，不在暂存树中。
  - 其余判断靠读代码得出，涉及运行行为的都标了「未验证」。
- 没有核对的内容：SUBMISSION_NOTE.md 中各个 sha256（我无法计算哈希）。
- 依据：
  - 冻结协议 metrix/e2/METRIX_E2_PROTOCOL.md 与同目录的四个 JSON；
  - 任务 metrix/e2/tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md 的 C 部分；
  - 本轮 diff metrix/e2/reviews/tree-6675008bbb46/review_input_r1_to_r2.diff；
  - 第 1 轮的两份原始输出。

## 一、第 1 轮各条的核对

- **MAJOR 1（TEST 上 NOT_REACHED 的比较）：已解决。**
  - metrics.py:166-177 的 _dev_values_of 与 :195-202 按 split 分支：TEST 上写 test_values = NOT_PRODUCED，dev_values 取自选择冻结记录，并写 dev_values_source。
  - pipeline.py:1938 从 freeze["dev_values"]["comparisons"] 传入 DEV 比较。该字段是第 9 步 MT.compute 的 DEV 输出（pipeline.py:1631、:1645），键名对得上。
  - termination.py:232-247 新增核对，在 :534 调用。
  - 测试 tests/test_metrics_not_reached.py:26-60 两项 PASSED（wc1_pytest.txt:24-25）。
  - 遗留两条 MINOR，见第二节第 2、3 条。
- **MAJOR 2（E2-I7，< 60 时的记录）：代码已按 (b) 处理。**
  - test_data.py:97-103 中 --stop-record 改为必填；:106-108 在有停止码时一律写停止文件。
  - pipeline.py:2145-2147、:2171-2184 把停止文件中的 d1_test 写入第 10–12 步的实验记录（Actual 与 stop）并提交推送。
  - 冒烟的拒绝路径核对了停止文件没有写出：smoke_report.json:95 `"stop_record_exists": false`，已验证。
  - (a) 与 (b) 二选一仍由 Review Gate 决定，见第二节的 MAJOR 与第四节。
- **MAJOR 3（TEST 路径的测试覆盖）：基本解决。**
  - tests/test_testgate.py 的 15 个测试全部 PASSED（wc1_pytest.txt:42-56）。覆盖了：选择冻结记录与批准、ST23–ST27 与空清单、ST10 记录只写一次、ST10 比较 data-auditor 的计数、标记需要批准并单独提交、claim 一次、只评一次、IB-47、IB-24、无结果的标记为 BLOCKED、检出须为远端最新提交。
  - 遗留：两条命令以 PENDING 拒绝，在命令层面仍没有证据。本次运行走的是 code_commit 分支（wc1_pytest.txt:43；smoke_report.json:65、:90）。另外，生成器要通过 fetch 与 push --dry-run 之后才会走到 PENDING，见第二节第 5 条。
- **MAJOR 4（证据树）：已解决。**
  - step0_tools.txt:115-133：227588d7 对 6675008b 在 src、run_e2.py、tests 上 diff 为空，exit=0。
  - step0_tools.txt:173-179：演练用的树 c210a96f 与被审查的树只差 tests/test_scenarios.py，演练不执行这个文件。
  - 遗留一条 MINOR（.gitignore），见第二节第 9 条。
- **第 1 轮的 MINOR：**
  - S_max 校验：已改，train.py:256-258。
  - a_0 ≥ 4/5：已在 E2-I2 中注明（interpretations.py:124-127），与 pipeline.py:712-714 一致。
  - Z 的前瞻：代码已改（pipeline.py:504），但 E2-I4 的文字没有跟着改，见第二节第 1 条。
  - 段 T 改为调用 trial_test_code_path：已改。pipeline.py:1137-1139 现在经过 require_gpu（evaluate.py:514-522）；冒烟试跑 PASS，test_code_path 为 qa/d1/d2 与三个 DEV 文件（wc1_gpu_trial_smoke.txt:28、:30），已验证。
  - stops_v1b 的模块说明：已改，stops_v1b.py:3-4。
  - begin_segment("1")：已改，pipeline.py:1666；wc1_smoke.txt:16 有「segment 1 begins」，已验证。
  - stage3_sentences：已改，pipeline.py:258-264、:268-270，metrics.py:374-375。
  - rag.summary 的 missing：只记录，没有强制，见第二节第 7 条。
  - conftest：已改，conftest.py:1-11。
  - 未改、声明登记在 DEFERRED_MINORS 的四条：applies() 死代码（interpretations.py:253-255）、正式模式的时钟复制分支没有测试（pipeline.py:380-383）、contract_e2.py:252 的写死数值、E1 防线基于 _version。实现报告尚未入树，登记无法核对。
- **data-auditor 第 1 轮的 BLOCK：代码已改。**
  - pipeline.py:1742 改为调用 statistical_plan(c)（:1751-1764），写入 ci_primary [0.625, 99.375]、ci95 [2.5, 97.5]、d2_items 700。
  - 测试 tests/test_metrics_not_reached.py:63-70 PASSED（wc1_pytest.txt:26），已验证。
  - 全包中已没有对 c.v1b.statistics.ci_primary 或 d2_items 的引用（Grep 结果）。
  - 演练记录是否已经变为 E2 的常数，由 data-auditor 复核。
  - 措辞观察：E2-I13 已改为 input_skip（interpretations.py:230-236），与 pipeline.py:1720、:2401 一致。

## 二、本轮发现（按 review_input_r1_to_r2.diff 与相关代码）

MAJOR（不确定，交 Review Gate；沿用第 1 轮 MAJOR 2，代码层面已按 (b) 处理） | /home/user/OpenMythos/metrix/e2/src/metrix_e2/interpretations.py:173-190（E2-I7）；test_data.py:97-109；pipeline.py:2160-2185 | 发生 D1 TEST 某领域 < 60 的 ST10 时，各领域的排除数与位置不写入 results/st10_record.json，只写入停止文件与已推送的第 10–12 步实验记录。协议 4.2（METRIX_E2_PROTOCOL.md:139）写的是「记录每个领域的排除数与被排除行的位置(`results/st10_record.json`)。任一领域保留的窗口数 < 60 → ST10」，字面上点名了这个文件，(a) 更贴近字面 | E2-I7："on this ST10 no st10 record exists (as in v1b ...) and the committed experiment record holds them" | 我的判断是补空白，不是矛盾，理由见第四节；但有保留，仍请 Review Gate 二选一。E2-I7 为 PENDING，TEST 的两条命令在裁决前一律拒绝，所以不会在裁决前误跑。

MINOR | /home/user/OpenMythos/metrix/e2/src/metrix_e2/interpretations.py:141-149（E2-I4）；pipeline.py:493-506 | 本轮把 Z 的 ST7 前瞻改为 2 × t_reload，但 E2-I4 的文字仍只写一次 t_reload。Review Gate 要裁决的文字与代码不一致 | E2-I4："+ t_reload (a stage that starts from a checkpoint)"；代码：`reloads = (2 if spec.stage == "Z" else 1) if reload else 0` | 在 E2-I4 中写明「Z: 2 × t_reload」。

MINOR（未验证） | /home/user/OpenMythos/metrix/e2/src/metrix_e2/metrics.py:169-177、:197-199；pipeline.py:2102、:2132 | TEST 上 NOT_REACHED 比较的 DEV 值，要到 TEST 标记提交、全部模型评完之后才在 test_result_content 中读取。缺少或不唯一时报 ImplementationFail，run_test_evaluate 就记为 BLOCKED，并且 TEST 算作已评，唯一一次 TEST 就此用掉。按构造两边一致（可比性来自同一 statuses），风险低。早结束的做法（场景 06、08、09）仍会进入 TEST，所以这条路径在正式运行中可达 | `raise ImplementationFail("TEST comparison %s-%s %s is NOT_REACHED: the selection freeze record has no single ...")` | 在 begin_test_evaluation 之前，用 freeze["statuses"] 推出的可比性对 freeze["dev_values"]["comparisons"] 做同样的预检，失败即在标记前 BLOCKED。

MINOR（未验证） | /home/user/OpenMythos/metrix/e2/src/metrix_e2/termination.py:232-247；tests/test_metrics_not_reached.py:26-60 | 终止前核对只查 dev_values 是否存在，不查它是否等于选择冻结记录中的值。TEST 上的 NOT_REACHED 只在 MT.family 单元层面测过，没有走过「已提交 JSON → test_result_content → termination.check」这条端到端路径；冒烟与 normal 演练中七项全部可比较 | `if (c.get("test_values") != NOT_PRODUCED or "dev_values" not in c ...` | 在一个有不可比较做法的场景（如 06）上接合成 TEST 跑一次，并让 comparisons_problems 比对选择冻结记录的 dev_values。

MINOR（未验证） | /home/user/OpenMythos/metrix/e2/src/metrix_e2/termination.py:443-541；interpretations.py:180-186；pipeline.py:2175-2184 | E2-I7 现在说 D1 ST10 时，这些值在已推送的第 10–12 步实验记录中；但终止前核对不检查实验记录的 Actual.d1_test 或 stop.d1_test 是否带有各领域的 kept、excluded 与 excluded_positions。run_test_generate 的写入路径只在正式模式下执行，没有任何测试走到 | `final_record(r, "steps10-12", s["status"], {..., "d1_test": s.get("d1_test")}, ...)` | stop.code 为 ST10 且 st10 记录不存在时，termination 核对实验记录中 d1_test 的结构。

MINOR | /home/user/OpenMythos/metrix/e2/tests/test_testgate.py:73-90（:74-76、:83）、:7；test_data.py:136-145 | 测试说明写「代码提交后由 PENDING 拒绝」，对生成器不完全成立：<br>- 生成器在 authorize（:145）之前先执行 check_commit_preconditions（:143），即 fetch、HEAD 必须等于远端、push --dry-run；<br>- 提交后未推送，或无网络时，拒绝原因会是 BLOCKED（"not the latest commit" 或 "cannot fetch"），测试断言随之失败。这不会让 TEST 放行，顺序也与 v1b 相同（metrix/e1-v1b/src/metrix_e1v1b/test_data.py:125-134），所以不是放宽；<br>- 这一步还会在真实仓库中执行 fetch（写 FETCH_HEAD），而模块说明 :7 写的是「read only」 | `assert "uncommitted changes in the code" in gen.stdout + gen.stderr or PENDING_RE in gen.stdout + gen.stderr` | 文档提交中「对已提交代码跑两条命令」的证据须在推送之后取，并在说明中写明这一前提；改正「read only」的措辞。

MINOR | /home/user/OpenMythos/metrix/e2/src/metrix_e2/pipeline.py:1751-1764、:1742；metrics.py:46 | 两个问题：<br>- statistical_plan 在实验记录的写入路径中可能抛 ImplementationFail（D2 DEV ≠ TEST）。final_record 在停止与崩溃路径上也会调用 experiment_values，一旦触发，实验记录就写不出来。这是冻结常数，应在加载契约时核对；<br>- 报告用 c.metrics.ci95，计算用 metrics.CI95 常数，同一个数有两个来源 | `if c.damage.d2_dev_items != c.damage.d2_test_items: raise ...`；`CI95 = (2.5, 97.5)` | 把核对移到 contract_e2.load；metrics 改用 contract.metrics.ci95。

MINOR | /home/user/OpenMythos/metrix/e2/src/metrix_e2/rag.py:98-111 | missing 只记录，不强制。说明称「正式模式 missing 为 0」，但没有代码保证；参数 strata 也没有使用 | `"missing": {"batch1": len(batches["batch1"]) - len(b1), ...}` | 正式模式下 missing 非 0 时报 ImplementationFail。

MINOR | /home/user/OpenMythos/metrix/e2/SUBMISSION_NOTE.md:6；reports/impl/make_submission_note.py:7-8、:134-135；tests/test_testgate.py:20-22 | 两处措辞与表格不一致：<br>- 说明写 stops_v1b.py 是「原样保留的 v1b 模块」，表中 :42 已是「改写 +3 −0」；<br>- test_testgate.py 自称 "New file, modelled on ..."，表中 :54 为「改写」 | `原样保留的 v1b 模块 interpretations_v1b.py、stops_v1b.py` | 改正措辞。

MINOR | /home/user/OpenMythos/metrix/e2/reviews/tree-6675008bbb46/step0_tools.txt:115-133；pipeline.py:2254-2256 | 证据树对比的 pathspec 不含 metrix/e2/.gitignore，而冒烟会把 GITIGNORES 复制进冒烟仓库。第 1 轮 MAJOR 4 的建议包括它。9237bfba→6675008b 之间 .gitignore 没有变（:85-112），但 227588d7 对 6675008b 是否相同未证实 | `git diff --stat 2275... 6675... -- metrix/e2/src metrix/e2/run_e2.py metrix/e2/tests` | 补一行包含 .gitignore 的 diff。

本轮的改动没有引入 BLOCKER。改动的效果分三类：
- 更严格：--stop-record 必填；新增 NOT_REACHED 核对。
- 只改报告：statistical_plan、stage3_sentences、missing。
- 让既有代码路径真正被调用：trial_test_code_path、begin_segment。

pyflakes 全部通过（wc1_pytest.txt:60-61）。

## 三、五个问题（对最后这个工作提交）

**(1) 学习量检查前后，参数、优化器状态与随机流是否逐位不变？**
是，保留与第 1 轮相同。
- 防线在 train.py:374-397 的 event()：
  - :376 先记录 torch CPU/CUDA 的 RNG（:156-164）；
  - :377 只释放梯度（:167-175）。下一步 :426 的 zero_grad(set_to_none) 先于 backward，所以没有影响；
  - :378 记录全部可训练参数与优化器状态张量的 id 与 _version（:178-186）；
  - :379-382 在 eval() + no_grad 下执行检查（pipeline.py:586-604 → evaluate.py:456）；
  - :385-390 逐项比较，不同即 ImplementationFail。
- 训练流不使用全局 RNG。
- 经验证据：
  - tests/test_equality.py:62-72 的 E1 做逐张量 torch.equal 并比较 state_sha256，PASSED（wc1_pytest.txt:19）；
  - 段 T 用真实的 acquisition_check 比较 E1 哈希（pipeline.py:1084-1097），冒烟试跑 problems 为 []、PASS（wc1_gpu_trial_smoke.txt:28），已验证。
- 保留：防线基于 _version，不是逐位哈希；经 `.data` 的写入防不住。

**(2) 每个停止条件是否只读 DEV 的学习量（检查值），不读任何损伤数值与 TEST？**
是。
- 阶段内的判定：
  - REACHED / OVERSHOOT / NEVER 只读检查值（train.py:269-294）；
  - target_value 只取检查记录中的精确 acq1 / acq2（train.py:297-303）；
  - 检查只对 DEV 的 learned 问句打分（pipeline.py:592-596）。
- a_0 的来源：
  - 阶段 1 为 N 的 DEV Acq1（pipeline.py:607-615、:711-714）；
  - 阶段 2、3 为上一阶段的终点检查值（pipeline.py:716-721）。
- 停止码：
  - ST23 与 ST26 只读状态（pipeline.py:1437、:1451；stops.py:188-193、:221-226）；
  - ST25 只读两组终点检查的 Acq1（pipeline.py:1454-1462；stops.py:202-218）；
  - ST24 只读 Z 的 DEV 候选分数与张量相等性（pipeline.py:816-879）；
  - ST27 只读 state_sha256（pipeline.py:637-651、:1599-1629）；
  - ST2 只读 N 的 DEV QA 与 CB（pipeline.py:1395-1401）。
- TEST 清单只由可比性决定（pipeline.py:1570-1596）。
- D1 / D2 的 DEV 值只在完整评测中计算，没有任何停止条件读取它们。
- 第 10 步之前没有任何停止读 TEST。ST10 在第 10 步读取 TEST 的泄漏计数，这是协议规定，发生在选择冻结之后。

**(3) TEST 路径相对 v1b 有没有任何放宽？**
没有。
- testgate.py 本轮没有改动：
  - authorize 的第一道检查就是 PENDING（:240-249，:243-245）；
  - verify 也先查 PENDING，并绑定记录与批准（:252-275）；
  - 选择冻结记录必须没有 stop、清单非空、每项都有哈希（:222-237）；
  - 只生成一次（:284-288、:320-321）；
  - ST10 的比较（:341 起）。
- test_data.py:132-147 的检查顺序与 v1b 相同；本轮把 --stop-record 改为必填（:97-103），只会更严格。
- pipeline.py:2054-2142 的 test_evaluate：
  - 只在正式模式下运行，依次核对代码已提交、连续性、未评过，然后授权（:2067-2072）；
  - 标记前在 CPU 上核对显存与哈希（:2078-2091）；
  - GPU 上的哈希等于 CPU 的哈希后才提交标记（:2099-2102）；
  - 逐模型带 session 评测（:2107-2130）。
- run_test_evaluate 的位置是 pipeline.py:2188-2227；RAG 的 TEST 受同一道门（rag.py:69-82）。
- 本轮在 TEST 侧的改动只有三处，都不放宽：NOT_REACHED 的报告（metrics.py:195-202）、它的核对（termination.py:232-247）、test_generate_command（pipeline.py:2145-2147）。
- 证据：test_testgate.py 15 项 PASSED（wc1_pytest.txt:42-56）。命令级的 PENDING 拒绝尚待提交并推送后取证，见第二节。

**(4) 段与段之间有没有任何等待人工输入之处？**
没有。
- pipeline.py:1661-1693 的 segments_1_to_8 顺序执行；end_segment（:394-403）提交、推送后立即返回。
- 本轮在 metrix/e2 下所有 .py 中检索 `input(`、`sys.stdin`、`getpass`、`time.sleep(`，都没有命中。commit_paths 的重试退避是函数引用，不等待人工。
- wc1_smoke.txt:16-113 中，每段结束与下一段开始的时间戳相同（例如 :33/:34、:106/:107），已验证。
- 唯一的停点是 TEST 前的 Owner 批准，这是协议规定，不在段与段之间。

**(5) RAG 的检索库与提示里有没有任何 DEV 或 TEST 的问句、答案？**
没有。
- 检索库只有 train_F.jsonl 的 240 句（rag.py:89、:38-41）。
- 提示 = 4 句检索结果 + 当前被评的这一问（rag.py:49-52、:55-62）。问句来自 dev_qa（:85）或 test_qa（:82），每次只放当前这一题。
- 候选只作为续写打分，不放进提示。
- 本轮 rag.py 只改了 summary（:98-111），检索与提示没有改。

## 四、解释清单

- **E2-I2（interpretations.py:117-128）：**补充了「阶段 1 的 a_0 ≥ 4/5 报实现失败」，与 pipeline.py:712-714 一致。PN 要求 learned 的 Acc ≤ 0.35（协议 :301），所以 Acq1 ≥ 0.80 不可能出现，ST2 会先停。这是读法，不是矛盾。
- **E2-I13（:230-236）：**措辞改为 input_skip，与 pipeline.py:1720、:2401 一致。是读法。
- **E2-I7（:173-190）：**我判断它是对协议未写明之处的读法，不是与原文矛盾，但有保留。
  - 理由：协议没有写明当第 10 步因 ST10 停下时，st10 记录是否还要写出。E2 沿用的 V1-I32（interpretations.py:71 APPLIES；原文 interpretations_v1b.py:250-262，已 ACCEPTED）已经确定：生成器的 ST10 写停止文件，并由命令写入、提交第 10–12 步的实验记录。E2-I7 把同一做法延伸到各领域的排除值，并保证这些值入库并推送。
  - 保留：协议 4.2（:139）用括号点名了 results/st10_record.json 作为这些值的记录位置，字面上更支持 (a)。
  - 因此列为 MAJOR（不确定），交 Review Gate 二选一，不构成停下报告的矛盾。
  - 另外，E2-I4 的文字与本轮代码不一致（第二节 MINOR）。
- **PENDING 时 TEST 的两条命令是否一律拒绝：是。**
  - 两条命令在读取或生成任何 TEST 之前都先调用 authorize：test_data.py:145（之后 :146 起才读输入与生成）；pipeline.py:2072（之后 :2077 才读 TEST 行）。
  - authorize 的第一道检查就是 PENDING（testgate.py:243-245），之后每条 TEST 路径经 verify 再查一次（:259-261；rag.py:77）。
  - pending() 与 pending_problem() 在 interpretations.py:258-267；E2-I1 至 I13 均为 PENDING。
  - 证据：
    - test_testgate.py:58-70 在函数层面以 PENDING 拒绝，PASSED（wc1_pytest.txt:42）；
    - smoke_report.json:43 记录了 authorize 的 PENDING 原因，已验证；
    - test_testgate.py:73-90 的命令级测试 PASSED（wc1_pytest.txt:43），但本次走的是 code_commit 分支。PENDING 原因在命令层面要在提交并推送之后取证；生成器在此之前还要通过 fetch 与 push --dry-run。

结论：PASS