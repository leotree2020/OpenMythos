<!-- code-reviewer round 2 raw output (final report, verbatim from the subagent's hand-back message; nothing edited). Reviewed staged tree 2ceb37be1ae0b31dcc114ec708ecc6c6bc551956. Call text began with the fixed first sentence of metrix/CLAUDE.md section 5 item 6 for code-reviewer. -->

code-reviewer 第 2 轮审查：METRIX-E1-V1B 协议草案（暂存树 2ceb37be1ae0b31dcc114ec708ecc6c6bc551956，相对 ef10465）

审查方式：先读了仓库中的 .claude/agents/code-reviewer.md，tools 行为「Read, Grep, Glob」，与已加载的定义一致。我只用 Read、Grep、Glob 读文件，没有执行任何脚本或命令。运行环境是本会话所在的环境；我无法执行命令，所以主机名没有由我核实。依据是这份 diff、v1b 与 v1 协议、TARGET_SPACE.json、DATA_MANIFEST.json、interpretations.py、Task Order，以及第 1 轮两份审查的原始输出。

一、第 1 轮 5 个 MAJOR 的处理（核对结论）
- M1（路径约定与节号）：已处理。新的路径约定把沿用条文中的路径分成两类：本版执行时产生的记录（相对 metrix/e1-v1b/），以及 v1 冻结提交中已有的文件（相对 metrix/e1-v1/）。我用 Glob 逐个确认了列举的 v1 文件都存在：reports/authoring/v1_data_check.py、d2_dataset_metadata.txt、tasks/E1V1_FREEZE_OWNER_MESSAGE.md、audit/stdout/a5_damage.txt，以及 v1 §7.1 引用的 SUBMISSION_NOTE.md。节号的例外条款也已加入，只剩一处误引，见下方 MINOR 1。
- M2（V1-I34 与 V1-I35）：已处理。第 10 节第 2 步写入了训练循环内的完整 DEV 评测和 0.80 显存判定，第 11 步写入了 1.5 倍批 token 量的前置核对。数值与 interpretations.py 第 301–325 行一致。由此产生的新问题见 MINOR 3–7。
- M3（ST9、首次记录与主机名）：已处理。「首次记录」定义为第 1 步写入 results/step1_record.json 的值；ST9 的换机路径已写明；主机名不一致时改为重做试跑，不再判 BLOCKED。但这次修订引入了一个新的 MAJOR，见下方 MAJOR 1。
- M4（F@d0 的单独训练）：已处理，R 表新增了派生改动一行。措辞问题见 MINOR 8。
- M5（报告清单）：已处理。我把 v1 清单（metrix/e1-v1b/DATA_MANIFEST.json 第 366–431 行）与 TARGET_SPACE.json 第 241–257 行逐项对照：runs 项已含 PPL_degradation%；Gate D 项与 v1 原文逐字相同，含 G-D5 pairs 与 per-unit values；d0_damage 单列为一项，含 per seed and seed-average。v1 的其余各项都有对应。这一判断是读两个文件逐项对照得出的。

二、新引用的 v1 原句（第 13 节 ST9）
本版第 373 行引用的 ST9 原句，与 v1 协议工作区文件第 413 行逐字相同。我用整行锚定的正则查到，恰好 1 处匹配。我没有直接读冻结提交下的 blob。不过 metrix/e1-v1b/audit/da_r1_sha256_stdout.txt 第 69–72 行记录了当时 v1 协议的工作区、HEAD 与冻结 blob 三者哈希相同，且冻结之后没有提交改动过它；本轮 diff 也没有涉及 metrix/e1-v1/。所以这一判断视为已验证。v1_quote_check.txt 第 24–27 行记为「quotes 21 bad 0」，TARGET_SPACE.json 能解析。

三、发现的问题

MAJOR | metrix/e1-v1b/METRIX_E1V1B_PROTOCOL.md:291、307、292、373；TARGET_SPACE.json:205–206；同文件 :366 | 试跑的 GPU 上限从 Task Order 第 7 项规定的「上限 0.5 小时」改成了「每次试跑 0.5 小时，重做的试跑各自计」。重做的次数没有上限，而试跑时间又不计入 H，所以 H 之外的 GPU 总时间没有任何数值上限。这改动了 Owner 批准的 Task Order 中的一个数值，而 GPU 预算属于只有 Owner 能批准的事项。R 表把它归入第 7 项，没有标明这是对第 7 项的偏离。DEFERRED_MINORS.md 第 56 行只在括号里顺带提到「每次上限 0.5 小时」。另外，第 12 节第 366 行仍写「上限 0.5 小时(ST20)」，没有「每次」，与第 291、307 行的说法不一致。 | Task Order 第 60 行：「其 GPU 时间单独计，不计入 H，上限 0.5 小时」。本版第 291 行：「每次试跑的上限 0.5 小时(重做的试跑各自计)」。TARGET_SPACE.json 第 206 行："gpu_hours_cap_scope": "per trial (a redone trial counts separately)"。 | 给试跑的 GPU 总时间或重做次数一个数值上限（例如所有试跑合计 0.5 小时，或最多重做 N 次），或规定每次重做都须 Owner 批准入库。在 R 表与 DEFERRED_MINORS.md 第 3 节明确写出「偏离 Task Order 第 7 项的 0.5 小时上限」，交 Review Gate 与 Owner 决定，并让第 366 行与其它各处一致。

MINOR | METRIX_E1V1B_PROTOCOL.md:10 | 记号一栏的例外条款用来举例的位置不对。「第 15 节第 2 项」在 v1 第 7.1 节（D2 的「数据集」一条，v1 第 211 行），不在第 7.2 节；v1 第 7.2 节（第 216–227 行）中没有引用第 15 节。例外条款本身是通用规则，不影响执行。 | 本版第 10 行：「例如 v1 第 7.2 节 D2 一段的“第 15 节第 2 项”」。v1 第 196 行为「### 7.1」，第 216 行为「### 7.2」，第 211 行在两者之间。 | 改为「v1 第 7.1 节 D2「数据集」一条」。

MINOR | metrix/e1-v1b/reports/DEFERRED_MINORS.md:15 | F1 一行记录我第 1 轮 M1 的内容时，把位置记成了「v1 第 7.2 节」，而我第 1 轮的原文是「v1 第 7.1 节」。这是误记。 | code-reviewer_r1.md 第 16 行：「又让 v1 第 7.1 节的「第 15 节第 2 项」」。DEFERRED_MINORS.md 第 15 行：「使 v1 第 7.2 节的“第 15 节第 2 项”」。 | 按原文改为第 7.1 节。

MINOR | TARGET_SPACE.json:253；METRIX_E1V1B_PROTOCOL.md:302–303 | V1-I35 显存前置核对的数值被列在 st10_record.json（第 10 步的记录）中，但协议把这项核对放在第 11 步、写 TEST 标记之前，而第 10 步的记录在进入第 11 步前就已提交。该项的 field 一栏仍是「counts, files, exclusions」，没有对应这组数值的字段。V1-I35 原文是「Only these counts are printed」，并且核对不通过时不写任何记录。终止前核对的第 (1) 项要逐个确认文件与字段存在，所以这里的位置与字段不明确。 | TARGET_SPACE.json 第 253 行："…TEST memory pre-check values (V1-I35 …)", "file": "metrix/e1-v1b/results/st10_record.json", "field": "counts, files, exclusions"。interpretations.py 第 324–325 行。 | 写明这组数值的记录文件与字段（例如第 11 步的记录），或者把这项核对移到第 10 步并相应改写第 11 步。

MINOR | METRIX_E1V1B_PROTOCOL.md:293、303、391、273 | 新写入的两个显存判定（第 2 步，V1-I34；第 11 步，V1-I35）都是不带停止码的 BLOCKED。按第 14 节（与 V1-I33 相同），不带停止码的结束一律判为 FAIL，因此这两种由协议规定的停止在终止前核对中只能得到 FAIL，不能得到 PASS_EARLY_STOP。而试跑中同样的 0.80 判定（ST20）有停止码。第 9.6 节的 BLOCKED 列表也没有包含这两种停止。这与 V1-I33、V1-I34 的原文一致，所以不算矛盾，但处理不对称。 | interpretations.py 第 309–310 行：「stops with the status BLOCKED and no stop code」；第 291–292 行：「A stop without a stop code … the check fails (FAIL …)」。本版第 391 行：「不带停止码的结束…结论为 FAIL」。 | 考虑给这两种停止编停止码（或归入 ST11 或 ST20），或者在 DEFERRED_MINORS.md 中登记，说明这样处理是有意的。

MINOR | METRIX_E1V1B_PROTOCOL.md:293 | 正文写「与 V1-I34 相同」，但实际做了三处改动。第一，「按 s_t 的代码路径」在本版第 6.3 节中包含先保存 checkpoint，而 V1-I34 走的是剂量点的评测路径，不含保存。第二，第 20 步与这次评测之间插入了一次学习量检查。第三，V1-I34 规定的两个计数窗口（加载加 20 步一个窗口、评测一个窗口，两者之间重置峰值计数）没有写出，检查落在哪个窗口也没有说明。 | 本版第 293 行：「检查之后,在训练循环内按 s_t 的代码路径(第 6.3 节)做一次完整 DEV 评测」。本版第 168 行：「在该步保存 checkpoint…并在该 checkpoint 的模型上当场做一次完整的 DEV 评测」。interpretations.py 第 302–308 行。 | 写明预检中的这次评测是否包含保存，以及峰值计数的窗口划分；或者把措辞改为「按 V1-I34 改写如下」。

MINOR | METRIX_E1V1B_PROTOCOL.md:207、293、303、391 | 协议以「与 V1-I17、V1-I33、V1-I34、V1-I35 相同，原文见 metrix/e1-v1/src/metrix_e1v1/interpretations.py」的方式引用这些解释，但没有固定提交或哈希。ST12(2) 的比对范围也不包括这个文件，冻结后被引用的原文可能发生变化。 | 本版第 376 行列出的 ST12(2) 比对范围只有本版协议、四个 JSON 与 v1 协议。 | 写明所引原文对应的提交（例如起点 a8de7a43）与该文件的 sha256，或者把这几条解释中用到的部分写进本版正文。

MINOR | METRIX_E1V1B_PROTOCOL.md:41；DEFERRED_MINORS.md:52–57 | 写入 V1-I34 与 V1-I35 不属于 Task Order 第三部分的 9 项。这两条解释在 v1 中的作用范围是「E1-V1 until its end」。R 表把它们归在第 10 节一行的「2、3、6、7、9」之下，没有标明是 9 项之外沿用 v1 的解释；DEFERRED_MINORS.md 第 3 节也没有把「在本版沿用这两条解释」列为交 Review Gate 确认的事项。 | interpretations.py 第 11–13 行：「scope E1-V1 until its end」。本版第 41 行：「第 2 步写入 v1 的解释 V1-I34,第 11 步写入 V1-I35) | 2、3、6、7、9」。 | 在 R 表中注明这是 9 项之外、沿用 v1 实现阶段的解释，并列入交 Review Gate 确认的事项。

MINOR | METRIX_E1V1B_PROTOCOL.md:42、330 | F@d0 派生改动一行写着「训练次数 21 → 26」，但其中只有 3 次是 F@d0 带来的，另外 2 次是 L 选择（第 3 项）。 | 本版第 330 行：「+ F@d0 3 … + L 选择 2 = 26」。 | 改为「F@d0 带来 +3（21 → 24；连同第 3 项的 L 选择 2 次，共 26）」。

MINOR | METRIX_E1V1B_PROTOCOL.md:373（对照第 10 行） | 改写后的 ST9 是本版新写的条文，却仍写着「本次 E1-V1」。记号一栏的读法规则只适用于「沿用的 v1 条文」，所以按字面理解，这里指的是 v1。 | 本版第 373 行：「替换为:「- ST9:…整批作废(本次 E1-V1 的全部结果不得用于任何判断)…」」。 | 在替换后的句子中写「本次 E1-V1B」，并在记号一栏去掉 ST9。

MINOR | METRIX_E1V1B_PROTOCOL.md:88、292、338、373 | 第 0 节与第 12 节都要求试跑与正式运行在同一台机器上，但主机名只在第 1 步和 ST9 换机重启时核对。如果之后某一次运行的设备全名相同、主机名不同（例如容器重启），既不触发 ST9，也没有任何核对，同机规则在第 1 步之后无从执行。 | 本版第 292 行（只在第 1 步核对主机名）。本版第 373 行（ST9 只按设备全名触发）。 | 写明第 2–11 步每次运行开始时是否核对主机名、不同时怎么处理，或者把同机规则的适用范围限定为「第 T 步与第 1 步」。

MINOR | METRIX_E1V1B_PROTOCOL.md:291、373；TARGET_SPACE.json:208、242 | 允许重做试跑后，没有规定多次试跑的记录如何存放。文件名是固定的 gpu_trial/trial_record.json 与 gpu_clock.json，是否覆盖、怎样标识「最近一次通过的 GPU 试跑记录」都没有写明。 | 本版第 291 行：「试跑记录 `gpu_trial/trial_record.json` 与试跑的 GPU 时间 `gpu_trial/gpu_clock.json`」。第 373 行：「最近一次通过的 GPU 试跑记录」。 | 每次试跑用带序号的文件名，并写明 ST9 与第 1 步比对的是哪一份。

MINOR | DEFERRED_MINORS.md:25 | B1-1 的处理写的是「这些说明在 reports/AUTHORING_REPORT.md 的改动清单中逐条列出」，但被审查的树中没有这个文件（用 Glob 查过）。登记所依据的文件目前不存在，无法核对；协议 R 表仍自称是「相对 v1 的全部改动」。 | Glob `metrix/e1-v1b/reports/AUTHORING_REPORT.md` 的结果是 No files found。 | 在报告提交中补齐该文件，或者直接在 R 表中补列。

MINOR | DEFERRED_MINORS.md:35；reports/authoring/v1_quote_check.txt:17、24 | B1-11 以 data-auditor「以冻结提交的字节独立复核为 20/20 OK」作为登记不修的理由，但本轮原句已增加到 21 条。新增的 ST9 原句只由 Executor 的脚本对 v1 工作区文件比对过，这正是第 1 轮 m11 指出的局限。（我按工作区原文核对后确认一致，见第二部分。） | da_r1_quotes_stdout.txt 的结果是「real quotes 20; bad 0」。v1_quote_check.txt 第 24 行为「quotes 21 bad 0」。 | 在登记说明中注明第 21 条的核对来源，或者请 data-auditor 第 2 轮以冻结 blob 复核。

四、DEFERRED_MINORS.md 与第 1 轮原始输出的对照
第 1 轮的 5 个 MAJOR 对应 F1–F5，17 个 MINOR 中 16 个对应 B1-1 至 B1-16，m15 并入 F5，没有遗漏。data-auditor 的 1 个 MINOR 对应 B1-10；说明 B 对应 B1-17；范围说明对应 B1-18；说明 D 按原文不登记；audit 目录一事见第 3 节第 1 条。计数「0 BLOCKER、5 MAJOR、17 MINOR」正确。误记只有 F1 的节号一处（见上方 MINOR）。

五、整体
除上方 MAJOR 中「试跑上限按次计、总量无上限」和 MINOR 中「写入 V1-I34 与 V1-I35」两处之外，没有发现新的、既不对应 9 项、又没有在 R 表或 DEFERRED_MINORS.md 中说明的相对 v1 的改动。没有数值的门槛只有一处：H 之外的试跑 GPU 总时间。H 与 t_chk 的规划值是 Task Order 允许的待决字段。本轮没有任何路径生成、读取或评测 TEST，也没有改动打分输入或聚合方式。

结论：PASS
