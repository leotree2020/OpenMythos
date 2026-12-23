METRIX-E1-V1B 修订 2 与冻结状态字段的第 1 轮代码审查。被审查的是暂存树 939580450907214d3410f4102ea0b4aedae53ab2，基准 c7ef183。

结果：没有 BLOCKER，也没有 MAJOR；有 15 条 MINOR，建议只登记、不修。

运行条件：我只有 Read、Grep、Glob 三个工具，没有运行 git，也没有运行脚本。下面的数字靠两样东西核对：一是手算；二是仓库里已提交的原始输出，引用时写明路径与行号。暂存树和我读到的工作区文件是否逐字节相同，我没有验证（见文末「未验证事项」）。

## 一、逐条发现

格式：严重度 | 文件:行号 | 问题 | 证据 | 建议

MINOR | metrix/e1-v1b/METRIX_E1V1B_PROTOCOL.md:226,228,437,438 | 修订 2 之后，ST21 或 ST22 触发时，可能有方法在 0.70 可比较。例一：F 的种子 303 在 0.80 为 NOT_REACHED，触发 ST21，而 F 三个种子在 0.70 都是 REACHED。例二：A 的种子 303 触发方法内提前结束后 ST22 触发，此时 A−F 在 0.70 可能是一组完整可比较的对比。条文本身没有歧义：6.8 第 6 条写明此时 TEST 清单为空；ST21、ST22 写明 TEST 不生成、不评测；最终状态只看 0.80（第 6.2、9.7 节）。6.8 第 4 条（每个可比较的 (方法, t) 都列入 TEST 清单）与第 6 条（清单为空）之间的张力在修订 1 中已经存在（ST22 时 F 可比较）。后果：0.70 的次要比较在 TEST 上不产出，DEV 上的比较照常写入选择冻结记录。 | 6.8 第 6 条「ST21 或 ST22(第 13 节)触发时:…此时 TEST 清单为空」；ST22「最终状态 `NOT_REACHED`(由本行规定);TEST 不生成、不评测」 | 登记，提请 Review Gate 知悉；冻结前不必改。

MINOR | METRIX_E1V1B_PROTOCOL.md:448；TARGET_SPACE.json:266；对照协议:224、295 | 第 14 节 (iii) 写「未运行的主实验种子逐条列为 `NOT_RUN`,写明触发的方法、种子与该种子在 t = 0.80 的原因」。按字面，L 为 EXCLUDED 时 L 的主实验种子也要列为 NOT_RUN；ST7 等中途停止时未运行的种子，没有「触发的种子」可写。修订 2 的 4c 让第 6.8、9.6 节明确：L 为 EXCLUDED 时 L 的种子仍记为 NOT_REACHED/EXCLUDED，NOT_RUN 只来自第 10 节 c 款与 ST21。这样 (iii) 的字面说法与第 6.8 节的冲突更明显了。冲突在修订 1 已存在，且没有任何判定依赖这个标签。 | 6.8 第 2 条「L 为 EXCLUDED 时只有 A 的三个种子,L 的种子仍按第 6.9 节记为 NOT_REACHED,原因 EXCLUDED」；TARGET_SPACE「seeds not run as NOT_RUN」 | 登记；实现时把 (iii) 读作「第 6.8 节第 2 条记为 NOT_RUN 的种子」。

MINOR | METRIX_E1V1B_PROTOCOL.md:224 | 第 6.8 节第 2 条新增「ST21 时另记停止码 ST21」，指令 4c 原文没有这一项，是一个新增的逐种子记录字段。它与第 6.8 节第 6 条已要求记录的停止码重复，无害。 | 「原因(触发的方法、种子与该种子在 t = 0.80 的原因;ST21 时另记停止码 ST21)」 | 登记。

MINOR | metrix/e1-v1b/TARGET_SPACE.json:259 | `"formal_run": "segments 1 to 7; ..."` 可以读成穷举，这样第 10–13 步（TEST 生成与评测、实验记录、终止前核对）就不属于「正式运行」。协议第 308 行只写「段 1 至段 7 属于正式运行」，是指令 (d) 的原话。没有规则依赖这一点：第 340 行「算力边界」与 ST9 已经约束第 2–11 步的设备。分段本来就不覆盖第 10–13 步，这个缺口在修订前已存在。 | 协议:308「段 1 至段 7 属于正式运行(修订 2 第 4d 项)」 | 登记。

MINOR | METRIX_E1V1B_PROTOCOL.md:413；TARGET_SPACE.json:195 | 「精确值 41612264124221673 / 1342400000000000 秒」依赖一个约定：G 取 v1 的 G 加预检中 3 次检查，即公式中按 839 个 t_chk 计（证据见右）。这个约定写在第 390 行，不在「H 的确定」这一条里。若有人照字面把「其它常数如 v1」代入第 377 行的公式（G = 630.28，836·t_chk），得到约 31.11 秒。在已写明的约定下，数值是对的。 | 第 390 行「G 取 v1 的 G 加预检中 3 次检查」；compute_estimate_v1b.py:227-228、261（`n_chk = counts["t_chk"] + 3`）；compute_estimate_v1b.txt:61（`1.00 x G 705.278 s` = 630.278 + 3×25） | 登记；之后如开新版本，可在「H 的确定」中复述这个约定。

MINOR | METRIX_E1V1B_PROTOCOL.md:392-397、456 | 估算表中，25 秒一行的「**10.5 小时**」仍加粗；E 值按四舍五入给出，其中 7.97（原值 7.968）与 10.27（原值 10.267）是向上进的。这些是点估计，不是「≤ 25.37 秒」那类给 t_chk 的界限，修订 1 以来未改动，不在指令要求删除的范围内。 | 「\| **25 秒(规划值)** \| **9.10 小时** \| 63.8% \| **10.5 小时** \|」 | 不改，登记。

MINOR | TARGET_SPACE.json:189-191 | `gpu_hours_limit_suggested: 10.5`、`gpu_hours_limit_rule`、`gpu_hours_limit_alternative` 与 `gpu_hours_limit: 12` 并列；前三者已标为 record。实现时有读错键的风险。 | `"gpu_hours_limit": 12,` 与 `"gpu_hours_limit_suggested": 10.5,` | 登记；实现只读 `gpu_hours_limit`。

MINOR | METRIX_E1V1B_PROTOCOL.md:10、15（第 R 节标题） | 正文新出现「修订 2 第 n 项」的写法，但「记号」与第 R 节标题只定义了「项」和「修订 1 第 n 项」。读者可以从第 17 节各行引用的 `tasks/E1V1B_REVISION_2_AND_FREEZE_OWNER_MESSAGE.md` 查到出处。 | 6.4 第 5 条「(修订 2 第 1 项)」 | 登记。第 R 节不改是可以接受的，理由见第二部分。

MINOR | metrix/e1-v1b/reports/authoring/compute_estimate_v1b.py:48 | 注释已过时，t_chk 已不是待决字段。 | `T_CHK_PLAN = 25.0  # planning value of t_chk (pending field, unchanged by revision 1)` | 改注释。

MINOR | compute_estimate_v1b.py:258、265、275、278 | 常数重复，且写法不一：`Fraction("1.26")`、`Fraction("0.53")` 重复 `TEST_FULL_RATIO`、`TEST_FACT_RATIO`；0.875 有三种写法（`ST11_FRACTION`、`Fraction(ST11_FRACTION).limit_denominator(1000)`、`Fraction("0.875")`）；`30.0` 重复 `T_CHK_TABLE[3]`。第 294 行的 assert 能部分兜住这种不一致。 | 见左 | 一律从模块常数用 `Fraction(repr(...))` 派生。

MINOR | compute_estimate_v1b.py:255、267 | 把 lambda 赋给名字 `q`；`Fraction(H).limit_denominator(2)` 多余，因为 H 本来就是 0.5 的精确倍数；变量名 `tc_105` 把 10.5 写死在名字里，而 H 是算出来的。 | `q = lambda v: Fraction(repr(v))`；`tc_105 = t_chk_at_bound(Fraction(H).limit_denominator(2))` | 可读性，登记。

MINOR | metrix/e1-v1b/reports/revision2/rev2_protocol_edits.py:14,142；rev2_target_edits.py:12,85 | `edits(base)` 的参数 `base` 从未使用；`apply` 在两个模块中逐字重复。 | `def edits(base):`；`def apply(doc, E):` ×2 | 登记。

MINOR | metrix/e1-v1b/reports/revision2/make_rev2_changes.py:65-67、102-103 | 三个问题：(1) docstring 说「逐字节」比较，实际是以文本模式（`encoding="utf-8"`，通用换行）读入后比较字符串；(2) 打印的 sha256 来自重新编码的文本，不是原始字节；(3) 不带 --apply 的 check 模式仍会写 `REVISION_2_CHANGES.md`，并非只读。文件是否含 CR 我未验证；若是 LF 文件则没有实际影响。 | `with open(D + fname, encoding="utf-8") as f: tree = f.read()`；`with open(OUT, "w", ...)` | 用 `rb` 读取并比较原始字节；check 模式不写文件。

MINOR | make_rev2_changes.py:84、95、108 | 两处后备分支实际不会执行（每一项都至少有一个编辑，第 3 项对应编辑 23），而且第 84 行的后备文字对任何空项都写成「item 3」；第 108 行打开文件后没有关闭。 | `by_item[i] or "none (item 3: confirmation only, recorded in section 17)"`；`open(D + c, "rb").read()` | 登记。

MINOR（信息） | metrix/e1-v1b/tasks/E1V1B_REVISION_2_AND_FREEZE_OWNER_MESSAGE.md:38 | 指令说「修订 1 报告第 7 部分第 4 条」，但 REVISION_1_REPORT.md 第 7 部分没有分条；这四处措辞实际在第 8 部分第 5 条（REVISION_1_REPORT.md:197）。协议第 17 节第 478 行引用的是 C1-1、C1-14、C1-13、C1-2，与 DEFERRED_MINORS.md:109、122、121、110 逐一对应，是正确的。 | REVISION_1_REPORT.md:187-197 | 不改，供 Review Gate 知悉。

## 二、对审查要点的结论

**第 1 项：正确实现。**
- 第 10 节 c 款（协议:310）与第 6.4 节第 5 条（协议:201）逐字实现了指令的替换条文。原来无条件的「也记为 NOT_REACHED」以及「与 t = 0.70 都记为」已删除。
- TARGET_SPACE 的 `segments.method_early_end`（:262）与 `iso.method_rule`（:135）同步。
- 场景推演：
  - 种子 303 触发提前结束时，没有 NOT_RUN 的种子，0.70 的状态由三个种子各自的状态决定；三个都 REACHED 则可比较。
  - 种子 101 或 202 触发时，后面的种子为 NOT_RUN，按「算作不是 REACHED」处理，0.70 不可比较。
  - 第 6.8 节第 3、4 条照此计算；第 9.7 节只看 0.80，不受影响；ST21、ST22 只按 0.80 触发，不受影响（见第一部分第 1 条）；第 14 节情形 (c) 经 4b 改写后，覆盖「303 触发、没有 NOT_RUN」的情形，结论为 PASS_EARLY_STOP。
- 第 9.6 节的同步改写是必要的。旧条文写「或该方法在主实验中方法内提前结束」即为 NOT_REACHED，那样会在每个比较点都判为 NOT_REACHED，与第 1 项中 303 的情形冲突。改写为种子层面的「或 NOT_RUN」后，0.80 的状态没有损失（触发种子本身就是 NOT_REACHED）。末句复述了第 6.4 节第 5 条，略多于最低需要，但没有引入新规则。

**第 2 项：数值全部一致。** 依据 compute_estimate_v1b.txt:58-59、72-78，并经手算复核：
- base ≈ 11792.3349 s，n = 839。
- E(25) = 32767.335/3600 = 9.10204 小时；E(30) = 10.26732 小时。
- H = 10.5 时：t = 21282.665/839 = 25.366704 秒，向下舍入为 25.36 秒，余量 0.3667 秒。
- H = 12 时：t = 26007.665/839 = 30.9984089 秒。分母 1342400000000000 = 839 × 1.6e12，与分数一致。E(30.99) = 10.498040 ≤ 10.5；E(31.00) = 10.500371 > 10.5。
- 「≤ 25.37 秒」一类的界限写法已全部删去：第 12、15 节与 `gpu_hours_limit_rule` 中都已删除。「25.37」只剩在第 17 节第 476 行，作为对被删文字的记录（make_rev2_changes_stdout.txt:21 标为 RECORD，结果 RESULT: PASS）。
- H = 12、ST7 = 12、ST11 界限 10.5 写在以下各处：文件头:11、第 10 节:340、第 12 节:372、第 13 节:422-423、第 15 节:456；第 12 节:372 写入了理由。
- 第 15 节已改为已定值。TARGET_SPACE 的 `gpu`、`pending: []` 与新增的 `owner_decisions` 同步。
- compute_estimate_v1b.txt 的其余输出不变：差异只在第 1、3 行（时间戳与标题）和第 72 行，第 73–78 行为新增。

**第 3 项：正确。** 只在第 17 节第 477 行记了一行；第 10 节 a 款末句与 `segments.order` 的段 5、段 6 没有改动。

**第 4 项 (a)–(d)：措辞正确。** (a) 在协议:448；(b) 在协议:448；(d) 在协议:308。

(c) 中「L 为 EXCLUDED 时只有 A 的种子记为 NOT_RUN，L 的种子仍记为 EXCLUDED」，我判断属于措辞，不是新规则：
- L 的 EXCLUDED 状态在段 3 就由第 6.9 节确定了，早于 ST21 可能触发的段 4 末；
- 修订 1 的第 6.8 节第 2 条已把 EXCLUDED 列为逐种子的原因；
- 不管标为 NOT_RUN 还是 EXCLUDED，L 在每个 t 都不可比较，最终状态、TEST 清单与停止判定都不受影响。

**第 5 项：与 v1 冻结时的做法一致。**
- 文件头状态行、「待决字段：无」、PROTOCOL_FROZEN 的指向，与 v1 METRIX_E1V1_PROTOCOL.md:6、10 同构。
- TARGET_SPACE 的 `frozen` 块与 v1 DOSE_SPACE.json:3-12 同构。键名略有不同：`approval_utc` 换成 `received_utc` 与 `approval_date_jst`，`review_gate_ruling` 换成 `review_gate`，并新增 `tag`。没有程序读取这些键，无害。
- 三个复制的 JSON 不在差异中；其 sha256 等于 v1 的值，见 make_rev2_changes_stdout.txt:17-19 与 v1 PROTOCOL_FROZEN:27、28、30。
- 第 17 节补入了修订 1（31bee3f3…，2026-12-04 14:17:21，已按 reports/pushes/final_checks_rev1.txt:6 核对）、修订 2 第 1–4 项与冻结，共 5 行。
- 草案一行仍是占位文字「草案提交的提交时间」。v1 冻结时也保留了同样的占位（v1:462），所以一致。

**第 R 节不改：可以接受。** 修订 2 改动的每一节（文件头、V、0、6.4、6.8、9.6、10、12、13、14、15、17）在 R 表中都已列为「替换」或「改动」。指令限定只改 5 项，没有 R。第 17 节第 479 行写明了不改的理由。

## 三、c7ef183 → 暂存树 93958045 的逐节差异清单

协议 METRIX_E1V1B_PROTOCOL.md：
1. 文件头：标题去掉「(草案)」——第 5 项。
2. 文件头：状态改为 PROTOCOL_FROZEN——第 5 项。
3. 文件头：「待决字段」改为「无…」——第 2、5 项。
4. 第 V 节自查表第 3 行：末尾加括注（两项已定）——第 2 项的同步。不在 5 项原文之内；必要，因为否则这一行读起来像 H 仍待决。
5. 第 0 节 Git 出处「冻结标签名」：改为指向冻结提交与 PROTOCOL_FROZEN——第 5 项。
6. 第 0 节「三个复制的 JSON 与 TARGET_SPACE.json」末项：「待决字段」改为「原待决字段的已定值(`owner_decisions`;`pending` 为空)」——第 2 项的同步。不在 5 项原文之内；必要，与 JSON 的改动对应。
7. 第 6.4 节第 5 条——第 1 项。
8. 第 6.8 节第 2 条：NOT_RUN 的来源（c 款与 ST21）及 EXCLUDED 的例外——第 4c 项。另增「ST21 时另记停止码」，属超出原文的小增补，见第一部分第 3 条。
9. 第 9.6 节 NOT_REACHED 的定义——第 1 项的同步加第 4c 项。必要。
10. 第 10 节分段 a 款：段 T 不属于正式运行；段 1 至段 7 属于正式运行——第 4d 项。
11. 第 10 节分段 c 款——第 1 项。
12. 第 10 节「算力边界」：H = 12 小时——第 2 项的同步。必要。
13. 第 12 节「GPU 累计时间上限 H」——第 2 项（数值与理由）。
14. 第 12 节「学习量检查的耗时」：「草案建议的规划值」改为「规划值…(已定)」——第 2 项。
15. 第 12 节「H 的建议」改为「H 的确定」：删去 25.37，写入 25.3667/25.36、精确分数与 30.99——第 2 项。
16. 第 13 节 ST7、ST11——第 2 项。
17. 第 14 节「提前结束」情形 (c) 与末句——第 4b、4a 项。
18. 第 15 节：标题、引言、表格改为已定值——第 2 项。
19. 第 17 节（修订记录，单独列出）：修订 1 一行补入提交与时间（第 5 项）；新增 5 行，分别对应第 1、2、3、4 项与第 5 项加冻结。

协议中以下各处没有改动：第 R 节；第 1–5 节；第 6.1–6.3、6.5–6.7、6.9 节；第 7、8 节；第 9.1–9.5、9.7 节；第 10 节第 T 步与第 1–13 步；第 11 节；第 12 节其余各条；第 13 节其余各停止条件；第 14 节其余各条；第 16 节。

TARGET_SPACE.json：
1. `version`、`status`、`frozen`——第 5 项。
2. `iso.method_rule`——第 1 项的同步。
3. `gpu`：
   - `gpu_hours_limit`、`_status`、`_reason`（新增）、`_rule`（改写为记录）、`_alternative`（改写为记录）、`st7`——第 2 项；
   - `st11_bound`、`st11_t_chk_at_bound`（新增）——第 2 项；
   - 键名 `t_chk_planning_value_suggested_seconds` 改为 `t_chk_planning_value_seconds`，以及 `t_chk_status`——第 2 项（改名属同步）。
4. `segments.order` 的段 T、`segments.formal_run`（新增）——第 4d 项的同步。
5. `segments.method_early_end`——第 1 项。
6. `segments.ST21`——第 4c 项的同步。
7. `pending` 改为 `[]`，新增 `owner_decisions`——第 2 项的同步。

其它文件：
- 修改：`reports/authoring/compute_estimate_v1b.py` 与 `.txt`（第 2 项）。
- 新增：`reports/REVISION_2_CHANGES.md`、`reports/revision2/` 下的三个脚本与 stdout。
- 证据提交中新增：`tasks/E1V1B_REVISION_2_AND_FREEZE_OWNER_MESSAGE.md`。
- 三个复制的 JSON 不在差异中。
- metrix/e1-v1b/ 以外没有改动：差异头只列出 metrix/e1-v1b/ 下的文件（input_diff…patch 第 1、163、263、811、926、954、1090、1132、1286、1383 行）。

5 项之外的改动只有：V 自查表第 3 行、第 0 节末项、第 10 节算力边界、JSON 的键名改动与新增的 `owner_decisions` 和 `formal_run`。它们都是随第 2 项或第 4d 项所做的必要同步，没有新规则。唯一的例外是第 6.8 节的「另记停止码 ST21」，属小幅增补，已列为 MINOR。

## 未验证事项

- 暂存树 939580450907 的 blob 与我读到的工作区文件、以及 make_rev2_changes 运行时（HEAD 1c8f42f7，比 write-tree 早 10 秒）的工作区是否相同，我没有用 git 核对。我以输入 patch 为准，并逐段比对过：patch 与工作区协议文本一致，也与 rev2_*_edits.py 的替换文本一致。建议由 data-auditor 以 `git cat-file` 复核 blob 哈希。
- 脚本没有运行。数值依据已提交的输出（compute_estimate_v1b.txt:58-78、make_rev2_changes_stdout.txt）和我的手算，两者一致。

主要涉及的文件：
- /home/user/OpenMythos/metrix/e1-v1b/METRIX_E1V1B_PROTOCOL.md
- /home/user/OpenMythos/metrix/e1-v1b/TARGET_SPACE.json
- /home/user/OpenMythos/metrix/e1-v1b/reports/authoring/compute_estimate_v1b.py
- /home/user/OpenMythos/metrix/e1-v1b/reports/authoring/compute_estimate_v1b.txt
- /home/user/OpenMythos/metrix/e1-v1b/reports/revision2/make_rev2_changes.py
- /home/user/OpenMythos/metrix/e1-v1b/reports/revision2/rev2_protocol_edits.py
- /home/user/OpenMythos/metrix/e1-v1b/reports/revision2/rev2_target_edits.py
- /home/user/OpenMythos/metrix/e1-v1b/reports/revision2/make_rev2_changes_stdout.txt
- /home/user/OpenMythos/metrix/e1-v1b/reviews/tree-939580450907/input_diff_c7ef183_to_tree-93958045.patch

结论：PASS