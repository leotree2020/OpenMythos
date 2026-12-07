code-reviewer 第 1 轮：METRIX-E2B 暂存树 2195256d94df(协议与四个 JSON)

结论：没有 BLOCKER;有 3 条 MAJOR、9 条 MINOR。五个冻结候选文件之间、文件内部,我没有找到与规则或数值冲突的地方。

审查方式与环境:Claude Code 容器,只用了 Read、Grep、Glob,没有运行任何脚本,没有加载模型,没有打开任何 TEST 文件或 TEST 记录。仓库中 `.claude/agents/code-reviewer.md` 的 tools 行是 `Read, Grep, Glob`,与本会话实际可用的工具一致。引用的行号都是暂存树中的文件。数字以仓库里已提交的 `metrix/e2b/audit/e2b_ruling_numbers_stdout.txt` 为准(视为已验证);我另外手算的部分标「未验证」。

## (a) 完整性:原消息 A1–A10(经裁决 A1–A6 修改)

各项都已改全、改对。以下行号均在 `metrix/e2b/METRIX_E2B_PROTOCOL.md`。

- **A1 检查结构**(第 6.2 节,L209–218)
  - 粗检从第 6 步起每 6 步一次(L213)。
  - 转逐步(L214):转入后不转回,也不再粗检。T 为 2/5(96/240)和 1/5(48/240),按精确有理数判定(读法 h)。
  - 阶段起点三种情形(L215);步数上限读法 a(L216)。
  - `ARM_SPACE.json` L182–193 与此一致。
- **A2 到达与停止**(第 6.3 节,L224–233)
  - s\* 与 REACHED(L224)、NEVER(L225)、COARSE_JUMP 及其三种后果(L226)、穷尽性(L227)。
  - 「不另打分」写入第 5 条(L228)。
  - 有规范效力的 OVERSHOOT 与 τ_OS 全部删除。JSON 中 `overshoot_tolerance` 已删(L195 只剩「removed」一句)。剩下的提及都是历史叙述,见 MINOR-4。
- **P1 两批的终点值**
  - 第 6.1 节 L200–207:三种打分、两批各自成组、终点检查。
  - 第 6.2 节 a_0 的来源(L218)。
  - 第 12 节记录(L370)、第 14 节(L416)。
  - `ARM_SPACE.json` 的 `acquisition_check.content`(L180)、`a0`(L197)、`reported_values[5]`(L884 起)。
- **第 5.2 节 S_max**:160/120/120/150/200/60(L171–176),与 `ARM_SPACE.json` 的 `stages`(L59 等)一致。读法 a 写在 L178。
- **A6 / Z 与 E1**
  - Z 的检查步 6、12、18,种类为粗检(L255);JSON L245–257 一致。
  - E1 覆盖逐步检查(L240);JSON L211 一致。
- **第 12 节段 T 与段 1 预检**(L372–373):第 7–11 步强制做逐步检查;两种检查各自实测,ST11 取 F、A 的较大值。JSON L378–379 与 ST11(L344)一致。
- **第 13 节**(L383–412):U1、计数、H = 12.0、余量 0.420 小时(1,510 秒)、P1 的推算与 stdout L59–100、L158–162 逐项相符。我手算的 9.0878 小时、10.0805 小时、n_fine = 2,931、n_F = 2,160 与之一致(未验证,手算)。
- **第 11.4 节概率表**(L357–366):ST23–ST26 的条件(97/240、145/240)、实测值、倍数、样本数,与 stdout 第 5 部分(L124–156)一致。
- **披露**:第 1 节(L73)与第 17 节(L442)都已写入,文字与 A9 原文一致。
- **读法 a–h**:写入第 17 节(L443)。
- **状态字段**:文件头 L5–11、第 0 节 L46–50、第 15 节 L418–427、第 17 节 L433–444,以及四个 JSON 的 `version`、`status`、`frozen`、`origin`。

## (b) 一致性

- **P1 下读另一批值的条文都有值可读**
  - ST25(L342)读 F 阶段 1 终点检查(s\* 的批 1)与 F-seq 终点检查(另一批打分给出的 Acq1)。
  - Z 条件 (ii)(L255)读 s\* 的批 1 与另一批打分的批 2。
  - 阶段 2、3 的 a_0(L218)读终点检查。
  - s\* = 0 时引用起点记录(L228)。
- **COARSE_JUMP 之后的处理一致**
  - 保存 checkpoint 并做完整评测:L226、L260;JSON 的 `training_contract.checkpoint`(L47)与 `evaluation.when`(L262)。
  - TEST 清单不列入(L262)。
  - 磁盘个数不变(L412)。
- **旧规则用语**:「每 12 步」「每 3 步」「0.50」「t_chk」「OVERSHOOT」在协议中只剩历史叙述(L22、L31、L226、L227、L363、L391、L412、L441)。四个 JSON 中 grep 不到 `t_chk`、`0.50`、`every 3`、`q0`。
- **新条文可以无歧义地实现**。例外是 MINOR-6(Z 的写法)。

## (c) 改动范围与改名

- 第 7 节相等性核对的名称 E2、E3 保留(L218、L241、L255、L344、L372、L378)。
- 数据标识保留(L10、L84、L94、L101、L127–131、L143–149、L187–190)。
- 指向 METRIX-E2 证据的路径都写成 `metrix/e2/…`(L62、L90、L129、L131、L143、L147、L194、L386、L411)。
- 范围外的改动:第 16 节(MAJOR-3)。
- JSON 中实验名没有改名:MINOR-1。

## (d) 第 8 项的清单

有缺项,见 MAJOR-1。已列出的各行,改或不改的理由都成立。

## 问题列表

MAJOR | metrix/e2b/reports/E2B_CHANGES.md:2219-2292、2298-2469 | 清单缺项:第 8 项要求列出全部位置(「含段 T 的试跑…停止码表」),表中漏了以下各处。协议中这些位置的条文本身是对的,只是表中没有列出。属于「清单缺项」,不改变任何规则与数值。 | 4.1 表没有以下 E2 行:L242(第 9 节时机,第 1.35 处改动,现 L260);L318(ST20「另加:E1 不相等」,而 E1 的含义已改为覆盖逐步检查);L380(第 13 节段 T 估计「16 次检查」「0.380 小时」,现 L411);L381(磁盘,checkpoint 个数)。4.2 表没有以下字段:`ARM_SPACE.json` 的 `evaluation.when`(L262)、`stop_codes.ST20`(L352)、`compute.disk`(L470),以及 `compute.kappa_rag`、`test_ratio`、`rag_test_ratio`。 | 第 2 轮前补齐这些行,逐一写明改或不改的理由。

MAJOR | metrix/e2b/METRIX_E2B_PROTOCOL.md:364;ARM_SPACE.json:356 | 第 11.4 节 ST24 一行的说法过强。试跑中 F 阶段 1 的终点是第 12 步的粗检(L372),所以段 T 的 Z 部分比较的是粗检对粗检。「s\* 的逐步检查加另一批打分」与 Z 粗检之间的相等性,在 GPU 上第一次比较是段 2 的正式运行(不等即 ST24、IMPLEMENTATION_FAIL)。另一批打分这条路径在试跑与预检中都没有跑过。(依据条文推理,未验证) | 原文:「两批各自成组的打分在 GPU 上的相等性由段 T 的 Z 部分(第 6、12 步)先行核对」 | 改写为试跑实际核对的内容。若要在试跑中加同一参数上的组间比较,超出 A 部分与读法 d,须由 Review Gate 与 Owner 决定。

MAJOR | metrix/e2b/METRIX_E2B_PROTOCOL.md:431 | 第 16 节不在 A 部分所列的改动范围内(A10 只列文件头、第 0、15、17 节与状态字段),但条文被改写了。我不确定这算不算 A10 的「按冻结所需写法」。若只改名,该句会变成「不得在本 Task ID 下实现或执行 E2B」,与原消息 C 部分矛盾;按原消息 D 部分,这种矛盾应停下报告,而不是由 Executor 自行解决。 | E2B_CHANGES.md 第 1.47 处标为「原 10」 | 请 Review Gate 确认这处改写在范围内,或按 D 部分处理。

MINOR | DATA_MANIFEST.json:248;SPLIT_MANIFEST.json:338、372、398;DAMAGE_MANIFEST.json:30、53、57、78、107;E2B_CHANGES.md:934 | JSON 中作实验名用的 E2 没有改名,与协议不一致。协议中对应的说法都改成了 E2B(L55、L86、L129、L131、L147、L150)。E2B_CHANGES.md 称 JSON 中保留的都是数据标识,不准确。 | 例:"train_Y.jsonl (E2 has no S or Y arm)";"on the E2 damage sets" | 统一改名,或在 E2B_CHANGES.md 中如实说明。

MINOR | DATA_MANIFEST.json:238;DAMAGE_MANIFEST.json:78 | "stop-point-1 ruling part A item 2" 在 E2B 中有歧义:E2B 自己的裁决消息 A 第 2 项讲的是 T。协议中同一处写了日期与路径,没有歧义(L143、L148)。 | 同左 | 写明是 2026-12-06 的 METRIX-E2 裁决,或写出文件路径。

MINOR | METRIX_E2B_PROTOCOL.md:427 | 第 15 节说「沿用其结果(D1 DEV 与 D1 TEST 的规则…)」,指向 E2 第 15 节第 1 条。该条的「全部使用」在 E2 中已被其停点 1 裁决取代,但这里只写了第 3、5 条被取代。执行上以第 4.2 节 L148 为准,不影响规则。 | 同左 | 加注说明 E2 第 15 节第 1 条中 D1 TEST 一句已被 E2 停点 1 的裁决取代。

MINOR | METRIX_E2B_PROTOCOL.md:22、226、227、363、412、441;ARM_SPACE.json:195 | OVERSHOOT 仍出现,但都是对 METRIX-E2 的历史叙述或删除声明,没有规范效力。按 A2d「全部引用删除」的字面读法,登记在此。 | 同左 | 可以接受;登记即可。

MINOR | METRIX_E2B_PROTOCOL.md:178 | 「说明 a 一直 < T < 0.80」写得过强:能确定的只是已检查的那些步的值 < T。 | 同左 | 改为「已检查的值都 < T」。

MINOR | METRIX_E2B_PROTOCOL.md:255 | Z 写「按 F-seq 阶段 2 的流程(…检查)」,又明文规定在第 6、12、18 步粗检。若阶段 1 终点的 Acq2 ≥ T(0.20),F-seq 的流程会从第 1 步起逐步检查,两者有歧义。E2 时也是同样的结构。 | 同左 | 实现时按明文的检查步执行,不转逐步、不因 a 停止;记入实现说明。

MINOR | METRIX_E2B_PROTOCOL.md:330、373、409 | ST11 只用一次逐步检查的实测值(F、A 取大),而达到 ST11 界限只需检查耗时为 1.213 倍。SB2 在 152 次逐步检查中有一次 15.08 秒(约为平均值的 1.87 倍;`metrix/sandbox/sb2/results/command_output/sb2_run.txt:38`)。协议没有按 metrix/CLAUDE.md 第 12 节第 2 条写出 ST11 被偶然触发的概率;A5 只要求 ST23–ST26,所以不算越界。粗估约 1–2%。(未验证) | 同左 | 登记;可请 data-auditor 从 `sb2_result.json` 算出这一概率。

MINOR | METRIX_E2B_PROTOCOL.md:105、124、145、147、149、254 | 「撰写时」在 E2B 中指 METRIX-E2 撰写时,但第 2.1 节 L90 已改为「METRIX-E2 撰写时」,其它处没有同步。L147 把 E2 修订时的 L8 结果写成「E2B 的 L8」。数据相同,数值不受影响。 | 同左 | 统一写法,或在「记号」一行中说明。

MINOR | METRIX_E2B_PROTOCOL.md:392 | 第 13 节「上限」一条没有标明依据是推算(metrix/CLAUDE.md 第 12 节第 6 条);常数标了「实测」(L386),预期值写了依据(L393)。 | 同左 | 加「依据:推算(常数为实测)」。

相关文件(均为绝对路径):
- /home/user/OpenMythos/metrix/e2b/METRIX_E2B_PROTOCOL.md
- /home/user/OpenMythos/metrix/e2b/ARM_SPACE.json
- /home/user/OpenMythos/metrix/e2b/DATA_MANIFEST.json
- /home/user/OpenMythos/metrix/e2b/SPLIT_MANIFEST.json
- /home/user/OpenMythos/metrix/e2b/DAMAGE_MANIFEST.json
- /home/user/OpenMythos/metrix/e2b/reports/E2B_CHANGES.md
- /home/user/OpenMythos/metrix/e2b/audit/e2b_ruling_numbers_stdout.txt
- /home/user/OpenMythos/metrix/sandbox/sb2/results/command_output/sb2_run.txt

结论：PASS