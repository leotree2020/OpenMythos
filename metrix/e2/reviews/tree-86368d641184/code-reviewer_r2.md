code-reviewer 第 2 轮审查：METRIX-E2「修订（唯一一次）」，对象为暂存树 86368d6411847f83fd5581125509c2b7e74390c3（相对第 1 轮的树 237cdcf2）

## 定义、环境与核对方式
- **定义**：按仓库文件 /home/user/OpenMythos/.claude/agents/code-reviewer.md 审查。它的 tools 行是「Read, Grep, Glob」，与我实际能用的工具一致。
- **运行环境**：Claude Code 子代理会话，只有 Read、Grep、Glob。没有 Bash，没有 git，取不到主机名。
- **未运行任何东西**：没有运行脚本，也没有执行 git。下文判断凡是没有引用已提交原始输出的，都是『未验证』。
- **读的是工作区文件**：下文行号都是工作区文件的行号。对两处被改的字段和 REVISION_CHANGES.md 第 3 部分，我把 review_input_r1_to_r2.diff 的 + 行与工作区逐字比对过，都一致：DATA_MANIFEST.json:237、ARM_SPACE.json:492、REVISION_CHANGES.md:1196-1214。
- **TEST 隔离**：
  - 没有打开 metrix/e1-v1b/results/test_details/、st10_record.json、test_evaluation_result.json，也没有打开任何 TEST 数据文件。
  - 读过的 v1、v1b、Pilot 内容只有：三份协议中 ST10、窗口规则、BLOCKED 的条文（用 Grep 读取），以及 e1-v1b/DATA_MANIFEST.json 中锚文本的 source 一行。
  - 另读了 da_r1_lib.py:420-459 与 da_rv1_b_d1dev.py:85-144，用来核对这两个脚本不解码 test 行。

## BLOCKER
无。

## MAJOR

MAJOR（沿用第 1 轮第 3 条；不确定之处在于是否应在冻结前由 Owner 决定；本轮判定不构成 BLOCKER，理由见 (c)） | METRIX_E2_PROTOCOL.md:139、:120、:122、:313；DAMAGE_MANIFEST.json:77 | D1 TEST 的风险。
- 修订第 4 项规定 D1 TEST「全部使用、不排除」，但 L6、L8 的上限仍为 0。
- 第 125–199 行任一窗口命中 L6 或 L8，就触发 ST10。ST10 的处理是：停止、不评测 TEST、BLOCKED，见 e1-pilot 协议:622，v1:316，v1b:294，E2:333。
- 后果：一个次要指标会使整个主比较族没有结果。
- 这个风险只能在第 10 步解码 test 行时才看到，事先无法检查（协议:47）。
| `第 125–199 行按文件顺序**全部使用**,窗口同 v1,不排除、不抽取…E2 的 L6、L8 的 TEST 部分按第 3 节计算(超限 → ST10)` | 
- 照 Executor 的安排登记，并在冻结报告与给 Owner 的最终答复中原文列出。
- 列出时写明：后果；第 10 步之前无法检查；冻结之后要改，须按第 11.3 节第 4 条另开新版本。
- 请 Owner / Review Gate 在段 T 之前（最迟在第 10 步之前）明确接受这一风险，或另作规定。

## MINOR（本轮新发现）

MINOR | reports/REVISION_CHANGES.md:1196；audit/e2_revision_r2_fix.py:2-3 | 出处的项号写错。
- 「只修 BLOCKER 与实质性 MAJOR，其余登记」在 Owner 消息 B 部分第 1 项（tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md:35）。
- B 部分第 3 项（:37）讲的是冻结步骤。
| `Owner 消息 B 部分第 3 项:只修 BLOCKER 与实质性 MAJOR`；`Owner message part B item 3: only BLOCKER and substantive MAJOR findings are fixed` | REVISION_CHANGES.md 不是五个冻结文件之一，可以在冻结报告中更正。

MINOR | reports/REVISION_CHANGES.md:1202、:1210 | 「Executor 自查同一处」没有入库的证据。
- 我用 Grep 在 metrix/e2 下搜 `general_test.jsonl.content`、`reported_values.8`、`reported_values[8]`。
- 命中的只有两份审查记录、da_rv1_d_json*、本次的修正脚本与它的 stdout，没有 Executor 的自查记录。
- 按审查规则，这句不作为证据。它不影响修正本身。
| `依据:…;Executor 自查同一处` | 删去这句，或补上出处。

MINOR | audit/e2_revision_r2_fix_stdout.txt:1-3 | stdout 没有记录命令行、主机与时间。对照 audit/e2_rev_d1dev_check_stdout.txt:1 的写法。 | `fixed DATA_MANIFEST.json files.general_test.jsonl.content` … `corrections: 2` | 在冻结报告中补写运行环境与命令。

MINOR | audit/e2_revision_r2_fix.py:84-89（diff:84-89） | 顺序不是原子的：先写回 JSON，后检查 REVISION_CHANGES.md 是否已有第 3 部分。
- 后一项检查失败时，JSON 已经改了，记录却没有追加。
- 已提交的 stdout 表明这次一次跑完，2 处都改了，不影响结果。
| `(E2 / fname).write_text(...)` 在 `if "## 3. 第 1 轮审查之后的修正" in text: sys.exit(...)` 之前 | 一次性脚本，登记即可。

MINOR（未验证） | 工作区 metrix/e2/reports/freeze/make_protocol_frozen.py | 调用文字说「工作区与它相同」，对这个文件不成立。
- step0_tools.txt:8 记录 237cdcf → 86368d64 改动了 25 个文件，恰好等于：
  - 第 1 轮审查记录 12 个；
  - da_rv1_* 8 个；
  - 两个 JSON；
  - REVISION_CHANGES.md；
  - 修正脚本与它的 stdout 2 个。
- 这个脚本不在其中。它的内容（:166、:237）又引用了第 1 轮之后才有的 REVISION_CHANGES.md 第 3 部分与 e2_revision_r2_fix.py。
- data-auditor_r1.md:155-177 记录的 git status 中也没有它。
- 所以工作区里的这一版不在树 86368d64 中。冻结提交如果用 `git add -A` 或 `commit -a`，就不再是「树 86368d64 + 第 2 轮审查记录」。
- 附带两点（这个文件不在本轮审查范围，只作信息）：
  - 文档字符串 :2 把「之后单独提交 PROTOCOL_FROZEN」写成 B 部分第 4 项，实为第 3 项；
  - :42 的 `format-local` 只有在 TZ 为 UTC 时，标注的「UTC」才对。
| `--stat 237cdcf…: 25 files changed, 5294 insertions(+), 2 deletions(-)` | 
- 冻结提交只暂存 reviews/tree-86368d641184/。
- 提交前核对，相对 86368d64 只多出这个目录。
- 这个脚本照它自己的文档字符串，随 PROTOCOL_FROZEN 单独提交。

第 1 轮登记的 MINOR 都没有修，按 B 部分第 1 项登记，本轮不重复列出。

## (a) 两处修正是否消除了第 1 轮 MAJOR 第 1、2 条

**第 1 条：已消除，没有引入新的不一致。**

DATA_MANIFEST.json:236-239 现为 `"D1 TEST windows: per domain all test-split rows at positions 125-199, all used, 75 per domain, 300 (DAMAGE_MANIFEST.json d1.test; revision item 4)"`。它与以下各处一致：
- 协议:139：第 125–199 行全部使用，不排除、不抽取。
- 协议:143：每个领域 75，共 300。
- 协议:313：ST10 的条件是某个领域的窗口数不是 75。
- 协议:394：D1 TEST 300。
- DAMAGE_MANIFEST.json:70-77：[125, 199]、75、300、"all used (no exclusion, no draw)"。
- 「positions」的含义与 DAMAGE_MANIFEST.json:37 和协议:134 相同（0 起）。

v1 第 7.2 节的窗口规则「不足取全长」（v1 协议:220）保证每一行都得到一个窗口，所以 75 个/领域没有隐含的短缺。

另外用 Grep 查过：「30 per domain」「每个领域 30」「30 个窗口」在协议与四个 JSON 中都已经没有，只在历史记录中出现。

**第 2 条：已消除。**

ARM_SPACE.json:491-494 的新文字与以下各处一致：
- a、b 的划分：a 为三个 R 比较、批 1；b 为 F-cons 的 Acq2、批 2。见协议:257-258；ARM_SPACE.json:273-292。
- 「words or statuses」：见协议:267、:334；ARM_SPACE.json:305-308。
- 「matching (a only)」：见协议:272-273；ARM_SPACE.json:314-321。
- F-cons 的 R 只报告，并写入第 10.2 节的固定说明：见协议:268；ARM_SPACE.json:309-311。
- RAG 用第 10.8 节的固定说明：见协议:293；ARM_SPACE.json:329。

按第 14 节（协议:385），这份清单就是报告清单。所以漏写 F-cons 固定说明的报告，现在会在终止前核对中被查出。

ARM_SPACE.json 中的「secondary」只剩 :323、:484，以及 :492 的「secondary damage」，F-cons 的 Acq2 已不再被称为次要。

新文字中 F-cons 的 R 没有写「seed-average 与每个种子的点估计、批 1」，但这些内容在 :310 与协议:268 中已有，不构成不一致。

## (b) 改动范围与记录是否如实

**范围**：
- review_input_r1_to_r2.diff:1-26 只有两个 hunk：ARM_SPACE.json 一行、DATA_MANIFEST.json 一行。协议、SPLIT_MANIFEST、DAMAGE_MANIFEST 都没有 hunk。
- 已提交的原始输出 step0_tools.txt:7-8 记录「25 files changed, …, 2 deletions(-)」：
  - 2 处删除恰好是这两个 JSON 行；
  - 25 个文件按上面的分解全部对得上。
  - 所以协议与另两个 JSON 不在改动之列。
- data-auditor_r1.md:129 已核实这几个 JSON 文件与 `json.dumps(indent=1, ensure_ascii=False)+"\n"` 的输出逐字节相同。脚本用同样的方式写回，所以没有附带的字节改动，这与只有 2 处删除相符。
- 以上依据是已提交的原始输出，我没有自己运行 git。

**记录**：
- 脚本 FIXES 中的原值（diff:52-53、:58-61）等于 diff 的 - 行（:9、:22）；新值等于 + 行（:10、:23）。
- 原值、新值也与 REVISION_CHANGES.md:1204/1206、:1212/1214 一致。
- 路径 `reported_values[8]` 确实是 TEST 一项，即 ARM_SPACE.json 中第 9 个元素，在 :491。
- stdout :1-3 与脚本的打印格式（diff:96-98）一致。
- :1198 写「两处都是修订第 3、4 项在 JSON 中的漏改，条文（协议）不变」，属实。
- 不如实之处只有上面两条 MINOR：项号写错；「Executor 自查」没有证据。

## (c) 第 1 轮 MAJOR 第 3 条是否构成阻止冻结的 BLOCKER

**结论：不构成 BLOCKER**，维持 MAJOR（不确定）。理由：
1. **条文一致、可以执行**：坏的情形有明确的处理（ST10 → BLOCKED），不是协议自相矛盾或无法实现（C 部分第 7 项所说的停点情形），也不涉及数据隔离或正确性。
2. **Executor 无权改**：风险来自 Owner 亲自规定的修订第 4 项（「每个领域 75 行全部使用」），加上 A 部分「没有列出的条文不得改动」的 L6、L8。改动超出 Executor 的权限，按 metrix/CLAUDE.md 第 1、8 节属于 Owner / Review Gate 的决定。
3. **冻结后 Owner 仍来得及决定**：风险最早在第 10 步出现，那时全部训练已经完成，Owner 也已批准 TEST。按 B 部分第 4 项，冻结后直接实现，到停点 2 才汇报，那时还没有租卡。所以只要这一风险在冻结报告与停点 2 的答复中写明，Owner 在任何 TEST 生成之前都有机会决定；冻结后的改动是 Owner 可以批准的重大事项。

**不确定之处**：
- 现有证据只是 0 次命中，计数分别是 L6 0/800，L8 用 E2 字符串 0/400、用 V1 字符串 0/800。来源：
  - e2_rev_d1dev_check_stdout.txt:26-28；
  - v1b D1 TEST 的排除数为空（reviews/commit-dc1cb9f95cdf/code-reviewer_r1.md:25 引用的已提交计数）。
- 这样的计数压不住上界。按 rule of three 粗算，300 个窗口中至少命中一次的概率，95% 上界约为 0.5–0.7。点估计为 0。这是『未验证』的粗算，而且窗口之间并非独立同分布。
- 锚文本来自 fineweb-edu（e1-v1b/DATA_MANIFEST.json:272），与 D1 的 fineweb 领域同源，L6 不能凭直觉视为可以忽略。
- 一旦触发，损失的是：整次 E2 的 GPU 时间、只生成一次的 E2 TEST，以及每个领域最后 75 行从未用过的 D1 test 行。
- 如果 Owner 认为这个代价必须在冻结前决定，它就成了实际上的阻断项。这一判断属于 Owner / Review Gate，不属于审查方。

## (d) 本轮新发现
见上面 MINOR 一节的 5 条。都不影响冻结的五个文件，也不构成 BLOCKER。新增的 da_rv1_* 脚本不读 TEST：
- da_rv1_b_d1dev.py:88-104 经 da_r1_lib.py:424-437 只做行首正则计数，只有 dev 行会被解析（da_r1_lib.py:440-451）；
- 其余三个 da_rv1 脚本只读 JSON、协议、stdout 与 SB1 的记录。

结论：PASS