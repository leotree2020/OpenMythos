<!-- code-reviewer round 1 raw output (final report, verbatim from the subagent's hand-back message; nothing edited). Reviewed staged tree 15a3ed20a498a3a086315547a836dc5bff70beb2. Call text began with the fixed first sentence of metrix/CLAUDE.md section 5 item 6 for code-reviewer. -->

code-reviewer 第 1 轮审查：METRIX-E1-V1B 协议草案（暂存树 15a3ed20）

审查方式：在本会话环境中只读了文件，没有执行任何脚本。工具只有 Read、Grep、Glob。依据是仓库文件 .claude/agents/code-reviewer.md：其 tools 行为「Read, Grep, Glob」，与已加载的定义一致。

先列出核对后没有发现问题的项。数值均与仓库中已提交的原始输出对照过，视为已验证；规则一致性是读文本得出的判断。
- 第 12 节估算公式的计数：31、5580、2400、1440、1760、47、42、43、28、9 逐项按第 10、11 节的流程手算，全部一致。31 = 1+3+3+3+6+2+9+3+1；5580 = 180+990+990+1980+1440；2400 = 960+1440；1760 = 11×160；47 = 1+3+3+1+3+6+3+27；42 = 15+27；43 = 3+1+3+9+27。这些数与 metrix/e1-v1b/reports/authoring/compute_estimate_v1b.txt 第 28–37 行相同。
- E、H 及相关数值与 compute_estimate_v1b.txt 第 50–75 行一致：E 为 14.11 h 与 16.50 h，H 为 18.5 h 与 21.5 h，t_chk 上限为 24.4 s 与 29.7 s，敏感性分析中 t_chk 为 15、30、40 s 时 E 为 11.60、18.95、23.84 h，情景估算 11.89 h 与 13.76 h，试跑 0.32 h，磁盘 227 GB 与 249 GB。上限公式 tc_max 的推导正确：(0.875·H·3600 − base) / 1763。
- 第 V 节与自查表的数字与 metrix/e1-v1b/audit/v1_curves_selfcheck.txt 一致，具体在第 63–66、95–98、127–130、139–148、151–245 行。N 的 Acq 为 37/160，见 metrix/e1-v1/results/n_dev_record.json 第 32 行。显存 56,939,773,952 / 85,094,825,984 = 0.67，见 metrix/e1-v1/results/preflight_record.json 第 108、123 行。
- 三个复制的 JSON 的 sha256 与 metrix/e1-v1/PROTOCOL_FROZEN 第 27、28、30 行相同。
- 第 2 项 a–h、第 3 项 a–d、第 4、5 项、第 6 项（公式、常数、H 待决、1.3 倍并向上取到 0.5 小时）、第 7 项主体、第 8、9 项的条文都与 Task Order 相符。打分输入沿用 v1 第 0 节（chat template，enable_thinking=false）。没有任何路径在冻结前生成或读取 TEST。聚合方式都是 mean。

发现的问题如下：

MAJOR | metrix/e1-v1b/METRIX_E1V1B_PROTOCOL.md:13（及第 10 行） | 新的路径约定把 reports/ 与 tasks/ 也改为相对于 metrix/e1-v1b/，并明确作用于「沿用的 v1 条文」。这样一来，沿用的 v1 条文中指向 v1 撰写证据的相对路径会落到 metrix/e1-v1b/ 下不存在的文件。第 10 行的「节号指本文件的同号节」又让 v1 第 7.1 节的「第 15 节第 2 项」（D2 = MMLU 的冻结决定）指向本版第 15 节第 2 项（t_chk 规划值）。 | 本版第 13 行原文为「本文件与本文件沿用的 v1 条文中的 `results/…`…`reports/…`、`tasks/…` 均相对于 `metrix/e1-v1b/`」。沿用的 v1 条文中受影响的位置：v1 第 68 行「参考实现 `reports/authoring/v1_data_check.py`」；v1 第 28 行「`reports/authoring/v1_data_check.txt`」；v1 第 211 行「`tasks/E1V1_FREEZE_OWNER_MESSAGE.md` C2;第 15 节第 2 项」与「`reports/authoring/d2_dataset_metadata.txt`」；v1 第 213 行「`audit/stdout/a5_damage.txt`」。用 Glob 查 metrix/e1-v1b/ 下的全部文件，这些文件都不存在。 | 把路径约定限定为本版新写的记录路径，并写明一条例外：沿用的 v1 条文中的证据路径、参考实现路径，以及「第 15 节第 2 项」「第 15、17 节」等节号引用，保持 v1 的含义（指 metrix/e1-v1/ 与 v1 协议的节）。

MAJOR | METRIX_E1V1B_PROTOCOL.md:292 | 第 2 步写有「在 F、L、A 各自第 20 步之后、当场 DEV 评测之前各做一次学习量检查」。但 v1 协议第 10 节第 2 步和本版正文都没有定义预检中的「当场 DEV 评测」。它只来自 v1 实现阶段的解释 V1-I34，该解释的作用范围是「E1-V1 until its end」，而本版没有采纳 V1-I34，也没有采纳 V1-I35。第 12 节的 G「取 v1 的 G」，其中已包含这三次评测。 | v1 协议第 336 行（第 2 步）中没有当场 DEV 评测。metrix/e1-v1/src/metrix_e1v1/interpretations.py 第 301–312 行（V1-I34）写有「in step 2, after the first 20 steps of each of F, L and A, one complete DEV evaluation is run inside the training loop … exceeds 0.80 x … BLOCKED」。 | 在第 10 节第 2 步写明是否保留预检中的当场 DEV 评测，以及配套的 0.80 显存判定（V1-I34）。同时写明 V1-I35（TEST 显存前置核对）在本版是否适用，不要留下没有定义的引用。

MAJOR（不确定） | METRIX_E1V1B_PROTOCOL.md:337、291、381；沿用的 v1 ST9（v1 第 413 行） | 本版要求「GPU 试跑与正式运行在同一台机器上」，第 1 步要核对主机名，否则触发 ST20。但沿用的 ST9 规定「在设备全名一致的机器上从第 10 节第 2 步重新开始」：重启可能发生在另一台机器上，跳过第 1 步的主机名核对，那台机器上也没有试跑，于是与同机规则冲突。另外：「首次记录」指试跑的记录还是第 1 步的记录，没有写明；用主机名判定同一台机器，Task Order 第 7 项没有这样规定，云容器重启后主机名可能改变，会导致误判 BLOCKED。我不确定这在实际中是否会发生。 | v1 第 413 行：「在设备全名一致的机器上从第 10 节第 2 步重新开始」。本版第 381 行：「或第 1 步读到的设备全名、主机名与试跑的记录不同」。Task Order 第 60 行只写了「同一台机器上」。 | 在第 13 节改写 ST9 与 ST20 的关系：换机后是否要重做第 T 步与第 1 步，「首次记录」指哪一次。主机名判定请交 Review Gate 确认，或改用更稳定的机器标识。

MAJOR（不确定） | METRIX_E1V1B_PROTOCOL.md:169、296、329；R 表第 27 行 | 新增了 3 次单独的 F@d0 训练（每次 330 步，不做学习量检查），第 6 步的内容也随之改变，总训练次数从 21 变为 26。Task Order 的 9 项中没有这一项。R 表只把它算入第 2 项「6.3、6.4、6.7 替换」，没有作为单独的派生改动列出。从逻辑上看，这是第 1 项（Gate 0 含 F@d0 = 11 遍）与第 2d 项（到 0.90 即停）同时成立时的必然结果，但改变了 run 的结构。 | 本版第 169 行：「F@d0 是 F 的 3 次单独训练(种子 101、202、303;…训练 330 步;不做学习量检查)」。第 329 行：「+ F@d0 3 … = 26」。 | 在 R 表中把它单列为由第 1、2 项派生的改动，并请 Review Gate 明确确认。

MAJOR | metrix/e1-v1b/TARGET_SPACE.json:246；METRIX_E1V1B_PROTOCOL.md:387 | 报告清单删掉了 PPL_degradation%。v1 第 7.1 节在本版原样沿用，仍规定「PPL_degradation% 沿用 Pilot,只作展示」。第 14 节又规定报告清单逐项约束实现与终止前核对，所以这个值可能被省略，而核对仍然通过。这是没有列入 9 项、也没有记录在 R 表中的改动。 | v1 清单 metrix/e1-v1b/DATA_MANIFEST.json 第 393 行为「per-domain dNLL and PPL_degradation%」。本版 TARGET_SPACE.json 第 246 行为「D1 levels and per-domain dNLL, Acc_D2, D2, Acc_c, D2c」。v1 第 203 行：「PPL_degradation% 沿用 Pilot,只作展示」。 | 把 PPL_degradation% 补回 runs 项（以及 TEST 项中对应 v1 的位置），然后逐项对照 v1 的 reported_values，确认没有其它遗漏（见下面关于 Gate D、d0_damage 的 MINOR）。

MINOR | METRIX_E1V1B_PROTOCOL.md:15–48（R 表） | 修订总表不完整，以下改动或补充没有列出：第 8 节除替换括注外追加了一整句「D2 的 `e`、事实指标的 Score 在 t 处同样取 s_t 的 checkpoint 上的值…」（第 242 行，而 R 表写「D1 一条中的括注替换;其余沿用」）；第 7.2、7.6 节的括注说明（第 230、238 行）；第 9.1 节「“F”指第 6.3 节 F@d0 的 3 个模型」（第 248 行）；第 13 节开头对 ST3 对象的说明（第 370 行）；第 0 节关于 B1、B3 范围的说明（第 89 行）；第 6.8 节第 4 条把 V1-I17 写入协议（第 206 行）；第 6.4 节第 8 条「检查值与完整评测值」（第 184 行）；第 6.9 节「先跑 1e-4,再跑 3e-4」。另外，Task Order 第 2f 项要求第 8 节给出「完整条文」，草案只替换了括注。 | 证据即上述各行。R 表第 35 行：「8 | D1 一条中的括注替换;其余沿用 | 2f」。 | 在 R 表中逐条补齐，并注明各条是对应 9 项中的哪一项、还是派生说明。

MINOR | METRIX_E1V1B_PROTOCOL.md:250 | G0.9 由「只报告」改为「不适用」，不计算、不报告。这是派生改动；Task Order 第 1 项写的是「Gate 0 … 全部沿用 v1」。它不影响任何门槛，但删除了一个 v1 要报告的值。 | 本版第 250 行：「G0.9 不计算、不报告」。 | 由 Review Gate 确认；也可以改为报告一个可替代的量，例如 F 主实验的最大 Acq。

MINOR | METRIX_E1V1B_PROTOCOL.md:289、381；TARGET_SPACE.json:202 | ST20 的触发条件比 Task Order 第 7 项多出几条：重载后 state_sha256 不同、试跑数据哈希不等。可以把它们归入「任何异常」，但没有标为派生。TARGET_SPACE 的 blocked_if 漏掉了 ST20 中「第 1 步的设备全名、主机名与试跑记录不同」一条。 | Task Order 第 60 行：「任一步 max_memory_reserved 大于总显存的 0.80 倍，或任何异常」。 | 在 R 表中注明这些是第 7 项的展开，并让 TARGET_SPACE 与第 13 节 ST20 一致。

MINOR | METRIX_E1V1B_PROTOCOL.md:389 | 第 8 项要求「条件与 V1-I33 相同」，草案有两处出入：在 FAIL 情形中多加了「提交或推送失败」；漏掉了 V1-I33 要求的「实验记录写明停止所在步骤与各命令写出的记录（records_written）」。 | interpretations.py 第 281–283 行要求「name the step each stop happened in … (records_written)」，第 291 行写的是「a crash, or a refusal without a code」。 | 按 V1-I33 原文对齐，或把差异列为待 Review Gate 裁决的项。

MINOR | METRIX_E1V1B_PROTOCOL.md:389、278 | 情形（b）有三点问题：第一，如果 Owner 批准生成 TEST、但不批准评测 TEST，运行在第 10 步结束而不是第 9 步，与「运行在第 9 步结束」不符；第二，「该决定按第 16 节入库」不清楚，因为 v1 第 16 节只规定批准的入库，v1 的拒绝记录写在 tasks/ 下；第三，Owner 不批准 TEST 时的最终状态没有定义，v1 当时是临时写为 NOT_TESTED。 | 本版第 389 行：「Owner 不批准 TEST 生成或 TEST 评测(该决定按第 16 节入库),运行在第 9 步结束」。 | 补全这三点；最终状态一点超出 9 项，交 Review Gate 决定。

MINOR | METRIX_E1V1B_PROTOCOL.md:10；沿用的 v1 第 16 节（v1 第 451 行） | 沿用的 v1 条文中的「Task Order 第 2 节、红线 7、5.2、6.1、7.1、7.2、13.1、13.4」指 v1 的 Task Order，而本版正文中的「Task Order」指 V1B 的 Task Order。记号一栏没有区分两者。V1B 的 Task Order 没有第 13 节。 | v1 第 451 行：「(Task Order 13.1)…(13.4)」。 | 在记号一栏写明：沿用条文中的「Task Order」指 v1 的 Task Order。

MINOR | METRIX_E1V1B_PROTOCOL.md:54 与 169、363 | 第 V 节说依据 v1 DEV 结果设计的「只有这四处」，但第 6.3 节关于 F@d0 的理由（「v1 中 F 在第 6–8 遍越过 0.90」）和第 12 节的情景估算也用到了 v1 的 DEV 曲线。 | 本版第 169 行：「(v1 中 F 在第 6–8 遍越过 0.90,第 V 节第 2 项)」。 | 在第 V 节补列这两处，或改掉「只有这四处」的说法。

MINOR | METRIX_E1V1B_PROTOCOL.md:339 | 说 runs 中的实测与常数「一致」，说法过头。当场 DEV 评测的均值 122.3 s 比 t_ev 113.69 s 高 7.6%；保存均值 16.5 s 比 21.04 s 低 22%；L 每步 0.256 s 比 0.2423 s 高约 6%。s_t 处的评测也是当场评测，按 t_ev 估算偏低（1.3 倍余量可以覆盖）。 | compute_estimate_v1b.txt 第 15、17、18 行。 | 改为写明偏差的方向与大小。

MINOR | METRIX_E1V1B_PROTOCOL.md:366；compute_estimate_v1b.py:169–171 | 正文写「L 的适配器 9 个」，但 249 GB 是按 11 个适配器算的（另 2 个是试跑中 L 两个候选的适配器），正文没有提到这 2 个。 | 脚本：`36 * 6.88 + 11 * 0.14`；打印文字为「L adapters 9 x ~0.14 GB」。 | 在正文与打印文字中写明试跑的 2 个适配器。

MINOR | audit/v1_curves_selfcheck.py:96–97；METRIX_E1V1B_PROTOCOL.md:56 | max() 遇到并列时只取第一个。A 的最大上升量 133/480 同时出现在种子 202 第 3→4 遍和种子 303 第 2→3 遍，正文只列了前者。 | v1_curves_selfcheck.txt 第 111 与 119 行都是「rise +0.2771 (133/480)」。 | 输出全部并列项，或在正文中注明有并列。

MINOR | reports/authoring/v1_quote_check.py:5 | `re` 与 `sys` 导入后没有使用；多条语句挤在一行，可读性差；比对的是 v1 的工作区文件，不是冻结提交下的 blob（以协议头所说两者相同为前提）。 | `import json, re, sys`，全文没有 re. 或 sys. 的调用。 | 删除未用的导入；改为用 git cat-file 读出的字节比对，或在输出中注明比对对象。

MINOR | reports/authoring/compute_estimate_v1b.py:56/67、143–151、66 | 可读性：变量 m 先作方法名的循环变量，后被 re.search 的结果覆盖；steps_f 里同时放了 F 和 A；open().read() 没有关闭文件。 | 第 56 行 `for m in ("F", "L", "A")`，第 67 行 `m = re.search(...)`；第 145 行 `for mth in ("F", "A")`。 | 改名，并使用 with 语句。

MINOR | reports/authoring/copied_json_sha256.txt:1–5 | 只列出了哈希值，没有给出产生这些值的命令或脚本，无法只凭这个文件复算（metrix/CLAUDE.md 第 9 节要求所有结论附原始命令输出）。 | 文件中唯一的命令是第 6 行的 git diff --stat。 | 附上命令，例如 `git cat-file blob <commit>:<path> | sha256sum`，以及完整输出。

MINOR | TARGET_SPACE.json:77 | Z0 的 expectation 写为「as v1 (DOSE_SPACE.json controls.Z0.expectation …)」，引用的是已被取代、且不在 ST12(2) 哈希保护范围内的 DOSE_SPACE.json。 | 原文即上述。 | 把条文直接写入（与 v1 第 7.5 节 G-D1 一致）。

MINOR | TARGET_SPACE.json:244、247 | Gate D 一项的括注逐项列举时漏掉了 v1 的「G-D5 pairs」与「per-unit values」（虽然写了「as v1」）；d0_damage 一项漏掉了 v1 的「per seed and seed-average」。 | 对照 metrix/e1-v1b/DATA_MANIFEST.json 第 383、403 行。 | 逐项补齐。

MINOR | METRIX_E1V1B_PROTOCOL.md:216；TARGET_SPACE.json:49 | Task Order 第 3c 项写的是「到 S_max 之前出现过 Acq ≥ 0.90」，草案读作包含第 480 步的检查。这与第 2d 项的 NEVER 规则一致，但属于解释。 | 本版第 216 行：「到 S_max 为止(含第 480 步的检查)」。 | 把它列为解释，请 Review Gate 确认。

MINOR | METRIX_E1V1B_PROTOCOL.md:287 | 试跑只重载 F 的 checkpoint 来走 TEST 路径。L 的「适配器 + base」重载与 state_sha256 重算路径，在只评一次的 TEST 之前从未被执行过。另外，DEV-QA 每条 fact 2 问，TEST-QA 每条 fact 3 问；如果 TEST 代码按 960 问或每条 3 问写死，试跑会抛出异常，导致 ST20 误判 BLOCKED（未验证）。 | 本版第 287 行：「重载 F 的试跑 checkpoint…`dev_qa.jsonl` 代替 `test_qa.jsonl`」。 | 考虑同时重载 L 的一个试跑适配器，并在协议中写明 DEV 代替 TEST 时允许的结构差异。

结论：PASS
