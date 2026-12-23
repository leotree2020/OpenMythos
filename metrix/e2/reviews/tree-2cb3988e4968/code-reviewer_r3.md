code-reviewer 第 3 轮审查：METRIX-E2 停点 1 之后的补充修订。审查对象是暂存树 2cb3988e4968d2e3886718b9e3ab00c63f8ffc7c。

## 定义、环境与核对方式
- **定义**：按仓库文件 /home/user/OpenMythos/.claude/agents/code-reviewer.md 审查。它的 tools 行为「Read, Grep, Glob」，与我实际可用的工具一致。
- **运行环境**：Claude Code 子代理会话，只有 Read、Grep、Glob。没有 Bash 和 git，取不到主机名。我没有运行任何脚本或 git 命令。下文的判断，凡是没有引用已提交原始输出的，都是『未验证』。
- **读的是什么**：工作区文件，行号都是工作区的行号。被改的五个文件，我把 review_input_stop1_to_r3.diff 的 + 行与工作区逐处比对过，结果一致。下面 MAJOR 一条中的 make_protocol_frozen.py 是例外。
- **TEST 隔离**：没有打开 metrix/e1-v1b/results/test_details/、st10_record.json、test_evaluation_result.json，也没有打开任何 TEST 数据文件。v1、v1b 只用 Grep 读了协议条文，以及 e1-v1b/TARGET_SPACE.json 的第 193 行和第 306 行。

## BLOCKER
无。

## MAJOR
MAJOR | 暂存树中的 metrix/e2/reports/freeze/make_protocol_frozen.py:29、:155、:239；工作区现行版本的 :3、:31-32、:159、:238、:242-243 | 本轮审查进行期间，工作区里这个被跟踪的文件被改动了。暂存树 2cb3988e 中仍是 374fff9 的旧版本（step0_tools.txt:7-17 的 stat 没有这个文件）。旧版本按裁决 B 部分第 3 项生成 PROTOCOL_FROZEN 时，只写前一记录和旧条件，与协议:6、:422 和四个 JSON 的 frozen.condition 都不一致。工作区的新版本没有经过本轮审查。 | 证据：我第一次读 :1-70 时，只有 `RECORD = E2 + "tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md"`（:29）。紧接着 Grep 得到的 :155 是「Owner 批准 E2 协议的修订(唯一一次)…code-reviewer 与 data-auditor 各最多 2 轮审查之后没有 BLOCKER…下面的冻结提交即第 2 轮审查过的树加第 2 轮的审查记录」，:239 只列到第 3 部分。之后再读，:31 出现了 `RECORD2 = E2 + "tasks/E2_STOP1_RULING_OWNER_MESSAGE.md"`，:159 换成了补充修订的条件。step0_tools.txt:18-19 的 `git diff --quiet` 记录的是审查开始前的状态。 | 建议：(1) 冻结提交只暂存 reviews/tree-2cb3988e4968/。提交后核对冻结提交的树相对 2cb3988e 只多出这个目录，并用 `git diff --quiet 2cb3988e -- metrix/e2/METRIX_E2_PROTOCOL.md metrix/e2/*.json` 确认五个文件没变。(2) 脚本的改动放进 PROTOCOL_FROZEN 那个提交。生成后核对输出写了两个记录、新条件和 REVISION_CHANGES.md 第 4 部分。(3) 新版本是否送审，由 Executor 按 metrix/CLAUDE.md 第 5 节、第 11 节 c 款判断，并在冻结报告中写明。不确定之处：我无法用 git 确认它是否已被重新暂存。若已暂存，暂存树就不再是 2cb3988e。这一条不涉及五个冻结文件的内容，所以不构成 BLOCKER。

## MINOR
MINOR | METRIX_E2_PROTOCOL.md:398、:406、:5 | 三处被取代的措辞没有指向新规则：(1) 第 15 节表后裁决第 1 条仍写「D1 TEST 取第 125–199 行全部使用」；(2) 第 16 节写「Review Gate 只审一次,最多要求一次修订,然后冻结」，与补充修订不符；(3) 文件头 Task ID 写「修订(唯一一次)」。4.0 节（REVISION_CHANGES.md:1222-1223）说明了 :398 和 :5，没有说明 :406。:420 已写明 :398、:416 不再适用，规则在 :134、:139，所以实现不会产生歧义 | `D1 TEST 取第 125–199 行全部使用(修订第 4 项)`；`最多要求一次修订,然后冻结` | 这三处不在 A 部分所列，按裁决不改。在冻结报告中给 :406 补上与 4.0 同样的说明。

MINOR | ARM_SPACE.json:488-489 对照协议:350 | (1) V1-I35 列在 st10_record.json 一项下，而协议第 12 节把显存前置核对放在第 11 步，第 11 步的记录是 test_evaluation_result.json。按裁决 A 部分第 1 项和 v1b 的先例（e1-v1b/TARGET_SPACE.json:306 也列在 st10_record 一项），这样写是对的。但实现必须在第 11 步把结果写进 st10_record.json，否则终止前核对按清单会找不到。(2)「result」比 v1b 写的「每部分 TEST 与 DEV 的最大批 token 量」粗；只记判定，就无法重算 | `TEST memory pre-check (V1-I35) result` | 实现时把每部分 TEST、DEV 的最大批 token 量和判定都写入 st10_record.json。不需要改协议。

MINOR | DAMAGE_MANIFEST.json:75-76 对照 :57-58 | (1) d1.test 的 per_domain、windows 由整数改成了说明文字，60 这个下限没有可机读的字段，而 d1.dev 仍是整数。(2) 旧轮次的 data-auditor 脚本 da_rv1_d_json.py:240-241、da_rv1_b_d1dev.py:233-234 断言 (75, 300)，在冻结树上重跑会不符 | `"per_domain": "60 to 75 (...)"` | 实现中的 60 取自协议 4.2 节和 11.2 节，并在代码里注明出处。旧 da_* 脚本是历史记录，冻结后不要复用为检查。

MINOR | METRIX_E2_PROTOCOL.md:139；DAMAGE_MANIFEST.json:77；ARM_SPACE.json:488 | 记录只要求「排除数与被排除行的位置」，没有要求逐行写排除原因（L8 或 L6），「L8 then L6」只表示顺序。保留下来的窗口集合与排除顺序无关，规则本身没有歧义 | `record per domain the number excluded and the positions of the excluded rows` | 实现时逐行记录原因，L8 和 L6 分别计数。不需要改协议。

MINOR | METRIX_E2_PROTOCOL.md:120、:122、:139 | 「保留的窗口上 L6、L8 计数为 0」在构造上必然成立。两份计数只能查出漏排，查不出多排；多排只受 < 60 的约束 | `保留的窗口上 E2 的 L6、L8 的 TEST 计数须为 0` | 在实现和 data-auditor 的指令中，让 data-auditor 独立计算每个领域的排除数（只输出计数），与 st10 记录比对。不需要改协议。

MINOR | audit/e2_supplementary_revision.py:153、:164；audit/e2_supplementary_revision_stdout.txt:1-30 | (1) 写入前的两项检查用的是 assert，在 `python3 -O` 下不会执行。:9 规定的命令不带 -O，照它运行不受影响。(2) stdout 没有记录命令、主机和时间，同 RV-CR2-m3 | `assert text.count(old) == 1, label`；`assert json.dumps(...) == src` | 在冻结报告中补记命令、主机和时间。

MINOR | reviews/tree-2cb3988e4968/review_input_stop1_to_r3.diff 对照 step0_tools.txt:7-17 | 调用文字说这份 diff「相对 374fff9」，但 diff 只有 8 个文件，少了 stat 中的 tasks/E2_STOP1_RULING_OWNER_MESSAGE.md。实际应是相对 HEAD 529725b（证据提交）生成，或按路径排除了该文件。内容不受影响 | stat「9 files changed」；diff 只有 8 个 `diff --git` | 在冻结报告中写明 diff 的生成命令。

MINOR | METRIX_E2_PROTOCOL.md:421 | 「其余 19 条 MINOR」：STOP_POINT_1_REPORT.md:102 的 19 条已包含 RV-CR1-m13，而同一句前半已单独裁决 m13。这是照抄裁决原文（tasks/E2_STOP1_RULING_OWNER_MESSAGE.md:25），m13 本来也不修，没有后果 | `停点 1 报告第 5 节登记的其余 19 条 MINOR` | 不改。冻结报告中可注明 19 条含 m13。

MINOR | ARM_SPACE.json:337-351 | stop_codes 逐条列了改写过的 ST1、ST2、ST7、ST11、ST12、ST20，没有列 ST10。「< 60」只出现在协议 11.2 节和 DAMAGE d1.test.rule 中。:338 的「as rewritten in protocol 11.2」覆盖了这一点；补充修订前就是这样，也不在 A 部分所列 | `"inherited": "... ST10 ... as rewritten in protocol 11.2"` | 不改。实现以协议 11.2 节为准。

## (a) A 部分逐项核对
- **第 1 项：改全、改对。**
  - ARM_SPACE.json:492 加入了 6 个值：N 的逐 fact CB（T3）；RAG 在 TEST 上的 Acq1、Acq2、unread、每问检索到的库序号、逐 fact Score。写法与 data-auditor_r2.md:90 的参考写法逐字相同。
  - :488 加入了「TEST memory pre-check (V1-I35) result」。
  - 协议没有为第 1 项改动条文：diff 中协议的各处改动都属于第 2、3 项。
- **第 2 项：每一处都改了。**
  - 第 4.2 节「需要排除的条目」一句：协议:134。
  - 第 4.2 节 D1 TEST 一行：协议:139。规则、记录、< 60、保留窗口上计数为 0 且两份一致、按原公式、数量列都已写入。
  - 第 3 节 L6、L8 两行：协议:120、:122。
  - 第 11.2 节 ST10：协议:313。
  - DAMAGE_MANIFEST.json:75-77（rule、per_domain、windows）。
  - DATA_MANIFEST.json:237（general_test.jsonl 的 content）。
  - 其余写「共 300」之处：协议:143、:357、:394，DAMAGE_MANIFEST.json:79。Grep 确认现行条文中已经没有别的这类写法。
  - ARM_SPACE.json:488：保留数、排除数、被排除行的位置、< 60 → ST10、保留窗口上计数为 0 且一致。
  - 第 17 节的理由：协议:420，三条理由逐字写入，另有「不是 Executor 的错误」。
  - 我第 1、2 轮的 MAJOR 已消除：单个窗口命中不再导致 ST10。
- **第 3 项：改全、改对。**
  - 协议:419 记录停点 1，:420 记录补充修订，:421 记录 RV-CR1-m13 的裁决（与裁决原文一致），:422 记录新的冻结条件。
  - 状态行：协议:6。
  - 四个 JSON 的 frozen.approval_record、review_gate、condition 都已改。以 DAMAGE_MANIFEST.json:10-12 为例，其余三个 JSON 同一写法。冻结完成后，这些字段即与事实相符。

## (b) 一致性与可实现性
- **残留写法**：
  - 「全部使用」只剩 :398（第 15 节的裁决记录）和 :416（第 17 节的历史行），两处都被 :420 明确取代。
  - 「窗口数不是 75」：没有。
  - 「共 300」：只剩「共 240 至 300」这种新写法。
- **4.0 节所列的未改之处都成立**：
  - SPLIT_MANIFEST.json:371、:397、:405 对 general_test.jsonl 计数；补充修订后这个文件只含保留的窗口（DATA_MANIFEST.json:237），与新规则一致。
  - DAMAGE_MANIFEST.json:51-54、:71-74 写的是可用的行数，不是窗口数。
  - received_utc、received_jst 是前一记录的收到时间；后一记录的时间写在 approval_record 里。
  - 4.0 没有说明 :406，见 MINOR 第 1 条。
- **新规则可以无歧义地实现**：
  - 排除顺序只影响排除原因的归属，不影响保留下来的集合。
  - L6 的触发按 v1 协议:117（与锚文本共享任一词 13-gram），文本是解码后的窗口（v1:113）。
  - TEST 计数口径按 v1 协议:119：锚文本与全部保留窗口的词 13-gram 交集的种类数。
  - < 60 是每个领域的整数比较。
  - 记录写入 results/st10_record.json（协议:139、:350），报告写明每个领域的窗口数（ARM_SPACE.json:492）。
  - 各领域窗口数不等时，D1 仍可按原公式计算：D1-all 是各领域窗口均值的平均（v1:200），bootstrap 在领域内按该领域窗口数重抽（v1:259）。

## (c) 范围与记录
- **改动范围**：diff 中的改动都在 A 部分之内。SPLIT_MANIFEST 只改了 frozen。
  - d1.scale_reason（DAMAGE:79）和协议:357、:394 的原文不是字面上的「共 300」，而是「all used」「300 个窗口」「D1 TEST 300」。但它们说的是同一个数量；不改的话，会留下文字与数字的不一致。它们没有改变任何规则或数值。
- **REVISION_CHANGES.md 第 4 部分如实**（:1216 起）。
  - 它与改写由同一份 P/J 数据生成，所以记录与改动一致；与 diff 逐处相符；「10 处、19 处」与 stdout:30 一致。
  - 脚本的检查顺序：先确认第 4 部分不存在（:145-146）；在任何替换之前，用原文本确认每一处原句都恰好出现一次（:147-150）；JSON 原值（:157-160）和 JSON 序列化格式（:162-164）都在写入（:186-189）之前检查。已提交的 stdout 表明脚本完整跑完。
  - 「原句取自 374fff9，与 06447e6、86368d64 相同」：我无法用 git 验证，是『未验证』；但与 STOP_POINT_1_REPORT.md:14 和 step0_tools.txt:7-17 相符。
  - :419 写的两个提交时间（07:38:01、07:39:43 UTC）同样是『未验证』。

## (d) 其它
- 最重要的是上面 MAJOR 一条：审查期间工作区被改动。
- RV-CR1-m4（不再排除与 DEV 窗口相同的窗口）和 RV-CR1-m7 后半（ARM_SPACE.json:488 没有列出第 125–199 行与 v1b TEST 不相交的核对结果）仍然存在，但已按裁决 A 部分第 3 项「不修」，这里不重复计入。
- 残余风险：某个领域被排除超过 15 个窗口时触发 ST10。D1 DEV 的 400 个窗口排除数为 0（DAMAGE_MANIFEST.json:65-67），说明风险低，但这个计数压不住上界。这是裁决规定的结果。

结论：PASS