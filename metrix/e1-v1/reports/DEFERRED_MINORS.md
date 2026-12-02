# E1-V1 协议撰写:登记不修的项

- 依据:Owner 消息“修改次数上限”(`tasks/E1V1_AUTHORING_OWNER_MESSAGE.md`):每一轮只修 BLOCKER,以及影响数据、指标、门槛、可复现性、iso-acquisition 匹配或损伤测量的 MAJOR;其余 MAJOR 与全部 MINOR 只登记到本文件,不修。
- 本文件写于报告提交;第 2 轮之后没有修改任何交付物。
- 来源记法:`R1-CR m<n>` = `reviews/tree-0e3dc49eaca9b07254e61301bc2602f8d8a39eea/code-reviewer_round1.md` 中第 n 个 MINOR(按出现顺序);`R1-DA M<n>` = 同目录 `data-auditor_round1.md` 的观察 Mn;`R2-…` 同理指第 2 轮(`reviews/tree-f395c476606603e65d336e1ba3ac34a065c40889/`)。
- 路径相对于 `metrix/e1-v1/`。

## 1. 第 1 轮(暂存树 `0e3dc49e`,工作提交 `59761ad9`)

code-reviewer:BLOCK(1 BLOCKER、13 MAJOR、18 MINOR);data-auditor:BLOCK(B1)与观察 M1–M8。已在修复提交中处理:BLOCKER、13 个 MAJOR(每个都被审查标为影响六类之一)、data-auditor 的 B1 与 M2、M3、M4(影响 TEST 生成与 ST10 计数的可复现性)。以下只登记。

| # | 来源 | 位置 | 问题(摘要;原文见来源) | 处理 |
|---|---|---|---|---|
| V1-1 | R1-CR m1 | `reports/authoring/v1_data_check.py:45` | 常量 `D1_PER_DOMAIN` 未使用 | 登记 |
| V1-2 | R1-CR m2 | `reports/authoring/compute_estimate.py` | `test_points` 未使用;`min(doses, 5)`、L 保存 2.0 秒、预检 `20 * 1.0` 未在输出中标为假设;Y 的步时用了 F 的(batch 8) | 登记(ST11 公式在协议第 12 节写明了各计数;Y 按 t_F 估算已在公式中注明) |
| V1-3 | R1-CR m3 | `reports/authoring/v1_data_check.txt` | D2 的 L6、L8 只打印 ok,不打印计数;没有 ARC DEV 的 L6、L8 行 | 登记(data-auditor 独立算得 MMLU、ARC 均为 0:`audit/stdout/a5_damage.txt`,R1-DA M1) |
| V1-4 | R1-CR m4 | `reports/authoring/v1_data_check_repeat.txt` | 第二次运行的完整 stdout 没有入库 | 登记 |
| V1-5 | R1-CR m5 | 协议第 7.1、15 节 | ARC 的“6 题”“863 题”是外推 | **已修正**(与 data-auditor 的 B1 是同一处,B1 为 BLOCK 项,随修复提交 `266b64b7` 修正);不计入“登记未修” |
| V1-6 | R1-CR m6 | 协议第 12 节 | 括号 checkpoint 上限写为 9 × 10,应为 9 × 6 | 登记 |
| V1-7 | R1-CR m7 | 协议第 9.1 节 | “只报告”清单比 Pilot 第 8 节少了 DEV 上的 EM 与各 arm 的 dNLL,没有写明为改动 | 登记(DEV 上不做 EM,第 5 节;各 arm 的 dNLL 在剂量曲线中报告) |
| V1-8 | R1-CR m8 | `SPLIT_MANIFEST.json`、`DATA_MANIFEST.json` | 从 Pilot manifest 复制的出处注记(如 `added: round 2`)未标明属于 Pilot;L6 count 只提 general_test | count 已随 R1-DA M3 修改;出处注记登记 |
| V1-9 | R1-CR m9 | 协议文件头 | “执行只需本文件、四个 JSON 与外部来源”与正文依赖 Pilot 实现代码、Pilot 实验记录、`compute_estimate.py` 不符 | 登记(ST11 公式已写入正文;解释的原文仍在 Pilot 实验记录中) |
| V1-10 | R1-CR m10 | 协议第 7.3 节 | Task Order 说 D1 以文档为单位,协议写“窗口”,没写一篇文档只取一个窗口 | 登记(Stage 1 README:每篇文档取开头 256 token 作为一个窗口) |
| V1-11 | R1-CR m11 | `DAMAGE_MANIFEST.json` | D2 重抽次数写死 `k=800`,R2 缩减方案下不对 | 登记(应为 k = 题目数) |
| V1-12 | R1-CR m12 | 协议第 6.4 节第 1 条 | 括注“包括第 1 个剂量点已 ≥ t 的情形”有两种读法 | 登记(正文的定义 j* = 满足 a_{j−1} < t ≤ a_j 的最小 j 是确定的;括注只是举例) |
| V1-13 | R1-CR m13 | 协议第 10 节第 6 步 | ST3 触发时种子 101 在第 11 遍停还是跑满 32 遍,没写 | 登记 |
| V1-14 | R1-CR m14 | `DATA_MANIFEST.json: reported_values` | 缺“3 个种子点估计的最小值、最大值与样本标准差” | 登记(协议第 7.3、8 节已要求报告) |
| V1-15 | R1-CR m15 | 协议第 7.5 节 G-D5 | 在全部剂量点上算 Spearman 相关,同一曲线上的点不独立(只报告) | 登记 |
| V1-16 | R1-CR m16 | 协议第 7.1 节 | fineweb 与锚文本同属一个仓库,引用的 README 里没有仓库名(仓库名在 `research/mini_mythos/stage1/results/r1/data_lock.json`) | 登记(data-auditor 已按 data_lock.json 核实同来源,R1-DA 正面结果) |
| V1-17 | R1-CR m17 | `reports/authoring/build_manifests.py` | V1 的哈希是脚本中的字面量,不是从 v1_data_check 输出解析 | 登记(code-reviewer 与 data-auditor 都已逐个核对一致) |
| V1-18 | R1-CR m18 | `SUBMISSION_NOTE.md` 第 4 节第 1 项 | 曾用 json.loads 整行解析 eval_sets.jsonl 的 test 行;与 Pilot 先例(v1-r6)一致但比 V1 第 0 节的新规则宽,仓库中无证据可复核 | 登记,交 Review Gate |
| V1-19 | R1-DA M1 | `reports/authoring/v1_data_check.txt` | 同 V1-3 | 登记 |
| V1-20 | R1-DA M5 | 协议第 0 节 | TEST 行首匹配原先以代码位置定义 | **已修正**(修复 R1-CR 的 TEST 来源读取规则 MAJOR 时把正则写入正文,`266b64b7`);不计入“登记未修” |
| V1-21 | R1-DA M6 | D2 DEV(MMLU) | 800 题中 2 题有重复的选项文本(数据集本身的性质) | 登记,不修 |
| V1-22 | R1-DA M7 | 流程 | 两个 subagent 定义中的 e1-pilot 路径(audit/、reviews/)在 E1-V1 中的对应 | 登记,交 Review Gate(`SUBMISSION_NOTE.md` 第 4 节第 8 项) |
| V1-23 | R1-DA M8 | 流程 | data-auditor 运行过一次 `git write-tree`(只写入可能已存在的树对象,不改 index 与跟踪文件) | 登记(披露) |

第 1 轮登记未修:21 条(V1-1 至 V1-23,除 V1-5、V1-20;V1-8 中 L6 count 一半已随 R1-DA M3 修正,出处注记一半未修,按未修计)。

## 2. 第 2 轮(暂存树 `f395c476`,修复提交 `266b64b7`;最后一轮)

code-reviewer:PASS(第 1 轮 BLOCKER 与 13 个 MAJOR 逐条为“已解决”或“部分解决”;新提 4 个 MAJOR、15 个 MINOR);data-auditor:PASS(只作参考;B1、M2–M4 已解决;观察 N1–N5)。按 Owner 的上限,第 2 轮之后无论结论如何都停止修改,以下全部只登记;4 个 MAJOR 交 Review Gate(`reports/AUTHORING_REPORT.md` 第 5 节)。

| # | 来源 | 严重度 | 位置 | 问题(摘要;原文见来源) | 影响(审查所注) | 处理 |
|---|---|---|---|---|---|---|
| V2-1 | R2-CR MAJOR 1 | MAJOR | 协议第 0 节适用表、第 9.7 节 | B24 列为“照原文适用”,但 B24 的最终状态规则(Gate 0 与 T1–T3 → PASS)与第 9.7 节(主比较 NOT_REACHED / MATCH_FAILED 时的最终状态)冲突;应改为只适用 T1–T3 的原因词与 T3 的读法 | 门槛(最终状态)、可复现性 | 登记,交 Review Gate(第 2 轮之后不修) |
| V2-2 | R2-CR MAJOR 2 | MAJOR | 协议第 12 节 ST11 公式;`reports/authoring/compute_estimate.txt` | 采用缩减方案时,正文的固定比值 1.26、0.53 与 compute_estimate.txt 中 R2、R4 的比值 1.41、0.84 不一致;R1–R4 的各项计数没有列出 | 门槛(ST11)、可复现性;只在采用缩减方案时 | 登记,交 Review Gate |
| V2-3 | R2-CR MAJOR 3 | MAJOR(未验证) | 协议第 4 节 Z0、第 7.5 节 G-D1;`DOSE_SPACE.json` controls.Z0 | learning rate 为 0 时,AdamW 的 `addcdiv_(…, value=-0.0)` 可能把存为 −0.0 的参数变成 +0.0:数值相等、原始字节不同,B25 的 `state_sha256` 会不同,G-D1 误判为 IMPLEMENTATION_FAIL;可选做法:G-D1 的参数一致性改用逐张量数值相等(`torch.equal`),`state_sha256` 只报告 | 门槛(G-D1 → Gate D)、损伤测量 | 登记,交 Review Gate(实现前须决定) |
| V2-4 | R2-CR MAJOR 4 | MAJOR(不确定) | 协议第 7.5 节 | 第 1 轮 M10 的剩余部分:Task Order 7.5 的“不该造成损伤的对照在种子之间的波动”仍由 Z0 按构造给出 0;训练种子波动只由 P+ 报告、在 Gate M 中以“每个种子同向”处理 | 损伤测量、门槛 | 登记,交 Review Gate |
| V2-5 | R2-CR m1 | MINOR | 协议第 0 节适用表 | B10 原文“mean of the 120 drawn values”在 V1 应为 240,应列入“改写后适用” | — | 登记 |
| V2-6 | R2-CR m2 | MINOR | 协议第 0 节适用表 | B3 的 ruling_note 要求第 1 步把 train_Y 的哈希写入 manifest,与 ST12“不改写 JSON”字面冲突(V1 已有参考哈希,实际不会执行) | — | 登记 |
| V2-7 | R2-CR m3 | MINOR | 协议第 3 节第 1 条 | 删去占位字段后仍写“参考哈希与生成状态” | — | 登记 |
| V2-8 | R2-CR m4 | MINOR | 协议第 6.4 节第 2a 条 | 精确算术的范围没有覆盖 G0.4、G0.5、ST3、T1 的阈值比较 | — | 登记 |
| V2-9 | R2-CR m5 | MINOR | 协议第 6.4 节第 2a 条 | (1 − w) 取 float(1 − w) 还是 1 − float(w) 未写;所列“浮点量”应只是 d 与 e(e 是整数) | — | 登记 |
| V2-10 | R2-CR m6 | MINOR | `DOSE_SPACE.json` iso | 没有登记第 2a 条;targets、tau 是 JSON 浮点数,`Fraction(0.7)` 不等于 7/10 | — | 登记(同 R2-DA N2) |
| V2-11 | R2-CR m7 | MINOR | `DATA_MANIFEST.json: reported_values` | 预检一项没有列 ST11 公式的 t_load、t_save、t_reload、G;Gate D 一项没有列 P+ 三个种子的标准差 | — | 登记 |
| V2-12 | R2-CR m8 | MINOR | 协议第 7.5 节;`DAMAGE_MANIFEST.json` | “m(D2) 最大为 2 × sqrt(0.25/800)”“by construction”不严格(bootstrap 的 Monte Carlo 误差;R2 下题数为 400) | — | 登记(同 R2-DA N1) |
| V2-13 | R2-CR m9 | MINOR | 协议第 12 节 ST11 公式 | Y(batch 16)的步数按 t_F 计时,偏低,量级小 | — | 登记(同 V1-2) |
| V2-14 | R2-CR m10 | MINOR | 协议第 4 节 | Z0 的理由“2 遍走过训练流程的每一段代码”不准确:Z0 不做剂量点评测,不走第 6.7 节的条件保存 | — | 登记 |
| V2-15 | R2-CR m11 | MINOR | 协议第 6.3 节 | 换算没有计入 V1 第 1 遍的 warmup(各方法越过 0.70 的遍数约后移 0.5 遍;覆盖结论不变) | — | 登记 |
| V2-16 | R2-CR m12 | MINOR | 协议第 7.1 节 | ARC 的 862、7 以 data-auditor 的 stdout 为出处,而 data-auditor 为“待验证”;Executor 的参考构建只访问了 806 行(Executor 在报告提交中另行计数并入库:Challenge 295 + Easy 567 = 862,`reports/authoring/arc_dev_choice_counts.txt`) | — | 登记(同 R2-DA N5) |
| V2-17 | R2-CR m13 | MINOR | 协议第 10 节第 1 步 | 核对范围写“第 2 节与 DAMAGE_MANIFEST.json”,ST12(1) 写三个 manifest | — | 登记 |
| V2-18 | R2-CR m14 | MINOR | 协议第 13 节 ST9 | ST9 在第 9 步之后触发时从第 2 步重来,会在看过 DEV 方法比较之后重算 margin,与第 7.6 节冲突 | — | 登记 |
| V2-19 | R2-CR m15 | MINOR | 协议第 10、12 节 | 第 9 步等待 Owner 批准的时间是否计入累计 GPU 时间、ST7 的前瞻如何估算下一步耗时,没有写 | — | 登记 |
| V2-20 | R2-DA N1 | 观察 | `DAMAGE_MANIFEST.json`、协议第 7.5 节 | 同 V2-12 | 全部否 | 登记 |
| V2-21 | R2-DA N2 | 观察 | `DOSE_SPACE.json` iso | 同 V2-10;只有实现不按第 2a 条取值时才影响 | 可复现性、iso(低) | 登记 |
| V2-22 | R2-DA N3 | 观察 | 协议第 6.4 节第 1 条 | 同 V1-12;非单调曲线上两种读法在 50,000 个类曲线序列中 718 个结果不同,单调序列中为 0;第 6.7 节在两种读法下都没有漏存端点 | 可复现性、iso(少见情形) | 登记,请 Review Gate 确认以形式规则为准 |
| V2-23 | R2-DA N4 | 观察 | `DATA_MANIFEST.json` anchor_text 的 record | `encode(text, …)` 中的 text 指源文档,与字段 `text` 同名 | 全部否 | 登记 |
| V2-24 | R2-DA N5 | 观察 | 协议第 7.1 节 | 同 V2-16:协议引用审查方的输出作为依据是否允许 | 全部否 | 登记,交 Review Gate |

第 2 轮登记未修:24 条(V2-1 至 V2-24;其中 4 个 MAJOR)。

## 3. 合计

登记未修 45 条(第 1 轮 21 条,第 2 轮 24 条)。交 Review Gate 决定或确认的:V2-1 至 V2-4(第 2 轮的 4 个 MAJOR)、V1-18、V1-22、V2-22、V2-24,以及 `SUBMISSION_NOTE.md` 第 4、5 节列出的事项。

## 4. 冻结轮(冻结提交 `9a19e70e1bc16130368caa00bd1bf6fbc126bc8c`;指令 `tasks/E1V1_FREEZE_OWNER_MESSAGE.md`)

本节写于冻结轮的报告提交。依据:指令 D2(有 BLOCKER 才修复;其余 MAJOR、MINOR 只登记)与 B(本文件第 1–3 节的条目一律不修,本节之前的内容未改动)。code-reviewer 第 1 轮:PASS,无 BLOCKER(1 个 MAJOR、13 个 MINOR);data-auditor 第 1 轮:PASS,无 BLOCKER(只作参考),只有 1 条观察。没有修复提交;协议与四个 JSON 在冻结提交之后没有任何改动。来源记法:`F-CR M1` = `reviews/9a19e70e1bc16130368caa00bd1bf6fbc126bc8c/code-reviewer_round1.md` 的 MAJOR,`F-CR m<n>` = 同一文件中第 n 个 MINOR(按出现顺序);`F-DA` = 同目录 `data-auditor_round1.md`。

| # | 来源 | 严重度 | 位置 | 问题(摘要;原文见来源) | 处理 |
|---|---|---|---|---|---|
| F-1 | F-CR M1 | MAJOR | `reports/freeze/rebuild_check.txt` | D1 的逐字节相同证明是对暂存树 `69ff2c43` 做的,不是对冻结提交本身 | 登记;冻结提交不改。按审查的建议,报告提交另附同一检查直接对冻结提交运行的原始输出 `reports/freeze/rebuild_check_freeze_commit.txt`(四个 JSON 均 IDENTICAL;暂存树与冻结提交中协议、四个 JSON 与 `build_manifests.py` 的 blob 相同);data-auditor 独立复算的四个 sha256 与审查列出的值相同(`audit/stdout/f1_a_bytes_freeze.txt`)。审查所写“任一不等即升为 BLOCKER”的条件没有出现 |
| F-2 | F-CR m1 | MINOR | 协议第 1 行 | 标题去掉“(草案)”不在 B 的字面清单内(审查:与 JSON 版本同步同义,已记入第 17 节;请 Review Gate 知悉) | 登记,交 Review Gate 知悉 |
| F-3 | F-CR m2 | MINOR | 协议第 7.5 节 | A3 替换句之后的一句(“任一不满足 → ST14”与原因括注)也改了 | 登记 |
| F-4 | F-CR m3 | MINOR | `DAMAGE_MANIFEST.json: gate_d.G-D1.rule`、`DATA_MANIFEST.json: reported_values`、`DOSE_SPACE.json: owner_decisions` | A2、A3、A5 的同步扩展到指令未列出的 JSON 字段 | 登记 |
| F-5 | F-CR m4 | MINOR | `DATA_MANIFEST.json: files["d2_dev.jsonl"]`、`DAMAGE_MANIFEST.json: d2` | 键名与结构改动;副作用:撰写阶段的 audit 脚本(`audit/a5_damage.py`、`a6_consistency.py`、`r2_item1_fixes.py`)按旧结构取值,在冻结提交上重跑会出错(未验证);它们的 stdout 已入库,结论不受影响 | 登记 |
| F-6 | F-CR m5 | MINOR | 协议第 4 节 Z0 理由、第 7.5 节阈值的理由 | A2 只替换了“因此……”半句,前提“参数逐位不变”仍保留,与第 17 节记录的 A2 原因相互矛盾;判定以 G-D1 条文为准 | 登记(B:不改) |
| F-7 | F-CR m6 | MINOR | `DAMAGE_MANIFEST.json: comparison.secondary` | 没有写 D2_NOT_QUALIFIED 的例外(同一对象的 `words` 写了) | 登记 |
| F-8 | F-CR m7 | MINOR | 协议第 12 节 ST11 一段末句 | “采用缩减方案时,按该方案的计数代入同一公式”在冻结协议内已没有可执行的对象(与 A5 不矛盾) | 登记(A5:ST11 公式不改) |
| F-9 | F-CR m8 | MINOR | 协议第 7.1、7.4 节 | 冻结正文中仍有两处给 Review Gate 的开放请求,答复只在第 17 节 | 登记(A6:不改协议) |
| F-10 | F-CR m9 | MINOR | 协议第 17 节 A1、A2 两行的“原因” | 写作“Review Gate 裁决 2026-11-28: …”,但所写原因取自本文件 V2-1、V2-3(V2-3 自标“未验证”),指令 A1、A2 本身没有给原因 | 登记 |
| F-11 | F-CR m10 | MINOR | 协议第 17 节 A3 一行 | 没有注明 A3 改变了 Task Order 7.5 对阳性对照的要求(“其 D1、D2 必须超过冻结的下限”);建议在 FREEZE_REPORT 中注明 | 登记;已在 `reports/FREEZE_REPORT.md` 注明 |
| F-12 | F-CR m11 | MINOR | 协议第 16 节 | 第 16 节要求批准写入 `approvals/<序号>_<事件>.md` 并记 JST 与 UTC;本次冻结批准按 Owner 消息记在 `tasks/` 下,只有 UTC;请 Review Gate 确认第 16 节从冻结之后的批准开始适用 | 登记,交 Review Gate |
| F-13 | F-CR m12 | MINOR | `reports/freeze/rebuild_check.sh` | 输出中打印的“$ 命令”与实际执行的命令不完全相同(`date -u` 的格式参数、`tar -x -C <tmp>` 占位、rm 的花括号写法) | 登记 |
| F-14 | F-CR m13 | MINOR | `reports/freeze/hash_invariance.py` | 按集合比较,发现不了某个哈希被移到另一个字段(审查已按 diff 逐处核对,未发现移位;data-auditor 按字段路径逐个比较,79 个字段全部相同,`audit/stdout/f1_d_compare_freeze.txt`) | 登记 |
| F-15 | F-DA | 观察 | data-auditor 项目 (c) | Executor 提供的 venv 没有 jinja2,`apply_chat_template` 无法运行,MMLU / ARC 的 `context_ids_mean`(134.221、82.989)本轮没有复算;它不是哈希,不影响任何数据哈希;data-auditor 第一次运行的两处脚本错误与此中止的输出都已入库(`audit/stdout/*_firstrun_freeze.txt`) | 登记(披露) |

冻结轮登记未修:15 条(F-1 至 F-15;code-reviewer 1 个 MAJOR、13 个 MINOR,data-auditor 1 条观察)。交 Review Gate 决定或知悉的:F-2、F-12。

## 5. Implementation 阶段 A(工作提交 `f7abe5e18c2bd323875eed82d7f8a23b9614ca2f`;指令 `tasks/E1V1_IMPLEMENTATION_TASK_ORDER_V1.md`)

本节写于阶段 A 的报告提交;本节之前的内容未改动。依据:Task Order 第 9 节(每一轮只修 BLOCKER,以及影响协议一致性、数据、指标、门槛、可复现性、iso 匹配、损伤测量或 TEST 隔离的 MAJOR;其余只登记;第 2 轮之后停止修改该提交)。第 1 轮 code-reviewer 的 2 个 MAJOR 已在第 2 轮之前修复(`reports/impl/IMPL_A_REPORT.md`);下表是未修的条目。来源记法:`CR1 m<n>` = `reviews/tree-6f7972fd1747ff0754032df3ca998c93d6d88263/code-reviewer_round1.md` 中第 n 个 MINOR(按出现顺序,共 15 个);`DA1 <n>` = 同目录 `data-auditor_round1.md` “登记项”第 n 条;`CR2 m<n>`、`DA2 <n>` = `reviews/tree-7c1b34414769afa7555b2ce2ac8ae033467211f8/` 中第 2 轮报告的对应条目;`EX` = Executor 自行披露。

| # | 来源 | 严重度 | 位置(工作提交中的文件) | 问题(摘要;原文见来源) | 处理 |
|---|---|---|---|---|---|
| IA-1 | CR1 m1 | MINOR | `src/metrix_e1v1/frozen.py` `load()` | 参数 `check_working_tree`、`protocol_frozen_path` 没有调用方;`check_working_tree=False` 可跳过 ST12 (2) 的工作区比对(协议:没有豁免) | 登记;阶段 B 删除这两个参数(或交 Review Gate) |
| IA-2 | CR1 m2 | MINOR | `src/metrix_e1v1/data.py` `generate` 的 info | `d2_test_source_rows_footer` 记的是 manifest 的行数,不是 `check_inputs` 从文件尾读到的值(不相等即 ST12,所以实测值只是隐含) | 登记 |
| IA-3 | CR1 m3 | MINOR | `src/metrix_e1v1/approvals.py` `_condition_holds` | `json_equals` 用 Python 的 `==`(`True == 1`、`1 == 1.0`) | 登记 |
| IA-4 | CR1 m4 | MINOR | `approvals.py` `parse`;`approvals/TEMPLATE.md` | 协议第 16 节要求写入“条件”;解析不要求“条件”一行 | 登记;请 Review Gate 决定是否设为必需(无条件时写“无”) |
| IA-5 | CR1 m5 | MINOR | `frozen.py` `check_data_dir`;`data.py` `verify` | ST12 (1) 对数据文件只比对规范化 SHA-256;解析结果不变的字节改动(如 `\u` 转义的大小写、分隔符后的空白)不会停止,测试 15 的“任一字节”不严格成立(文件按规范形式写出,字节哈希 = 规范化哈希,`reports/impl/a/t2_fetch_generate.txt`) | 登记;可选:另比对字节哈希 |
| IA-6 | CR1 m6 | MINOR | `frozen.py` `parse_protocol_frozen` | `PROTOCOL_FROZEN` 本身没有冻结参照(只检被解析的字段);容许 CRLF 而 `source_sha256` 取原始字节;防范对象之外 | 登记(已知限制) |
| IA-7 | CR1 m7 | MINOR(TEST 隔离,边缘) | `tests/test_st12.py` `flip`(参数 `d2_test_source`) | 对 D2 TEST parquet 的临时副本 `read_bytes()` 后按中间字节的值改一个字节;不解码任何 test 行,但字面上是“用其内容做了计算”(协议第 0 节:第 10 步之前只许整文件哈希与文件尾行数) | 登记;审查定为 MINOR,按第 9 节未修。如实披露:本测试在本阶段随整套测试运行了 3 次(`IMPL_A_REPORT.md`“事件与偏差”第 3 条);建议阶段 B 改为不读内容的改动(追加或截断一个字节),请 Review Gate 决定 |
| IA-8 | CR1 m8 | MINOR | `src/metrix_e1v1/leakage.py` `rules` | 只对 L2、L3a、L4 corpora、L6、L8 的规则句做了整句匹配;L1、L3b、L5、L7 只取上限 | 登记 |
| IA-9 | CR1 m9 | MINOR | `.claude/agents/data-auditor.md` | “独立实现 L1–L6”改为“全部泄漏检查(E1-V1 为 L1–L8)”是否在 Task Order 第 3 节第 8 条 (a) 的字面授权内;与 `metrix/CLAUDE.md` 第 1 节表中的“L1–L6”不再一致 | 登记;交 Review Gate 确认(`IMPL_A_REPORT.md` 待决第 2 项) |
| IA-10 | CR1 m10 | MINOR | `src/metrix_e1v1/damage_data.py` `ROW_PREFIX` | 协议第 0 节的行首字节正则写在代码中(测试核对它在冻结协议中逐字出现,运行时不核对) | 登记 |
| IA-11 | CR1 m11 | MINOR | `approvals.py` 事件常量 | `EVENT_TEST_EVALUATION`、`EVENT_PLAN_CHANGE` 在阶段 A 无引用 | 登记(阶段 B 接入) |
| IA-12 | CR1 m12 | MINOR(防范对象之外) | `damage_data.py` `_rows_of_split`、`_read_items` | 私有函数不经 `verify_authorization` 也能读 TEST;公开入口已先检查 | 登记 |
| IA-13 | CR1 m13 | MINOR | `src/metrix_e1v1/names.py` `name_params` | 先按下标取规则句、后检查列表长度,列表变短时为 IndexError 而不是 ImplementationFail(冻结文件受字节检查,不可达) | 登记 |
| IA-14 | CR1 m14 | MINOR | `tests/test_damage_data.py`;`data.py` `write` | 人造 TEST 行没有触发 L6 排除的一行;`write()` 拒绝含 TEST 文件的目录没有测试 | 登记 |
| IA-15 | CR1 m15 | MINOR | `frozen.py` `_data_hashes` | manifest 中重复携带同一哈希的字段(如 `expected_train_S_canonical_sha256`、authoring 字段)只在测试中核对,运行时不核对(冻结文件逐字节受检,等价) | 登记 |
| IA-16 | DA1 1;DA2 1 | 登记项 | `leakage.py` `V1StringMatcher`(V1-I5) | L8 的前后字符:Executor 读 `lower()` 之后的文本,data-auditor 读原文本;DEV 上两者都为 0,没有单位在 `lower()` 后长度改变。第 10 步 L8 的 TEST 部分须两者一致(ST10) | 登记;请 Review Gate 在第 10 步之前裁决 V1-I5 |
| IA-17 | DA1 2 | 观察 | `eval_sets.jsonl` | 行中的 `text_sha256` 与 parcae 解码后的文本不对应;冻结的 D1 DEV 参考哈希不受影响 | 登记(只作记录) |
| IA-18 | CR2 m1 | MINOR | `reports/impl/PROVENANCE.md` | 第 2 轮只同步了 errors.py 一行;leakage.py(counts_only)与 test_damage_data.py(新测试)两行的摘要没有更新 | 登记;本报告中说明 |
| IA-19 | CR2 m2 | MINOR | `reports/impl/a/t4_approvals.txt`、`t5_pytest.txt` | 第 1 轮树的原始输出(“ST16 -> BLOCKED”、133 项)仍在工作提交中,已由 `t6_round2_fixes.txt` 第 C、A 部分取代,文件里没有标注 | 登记;原文不改,本报告中写明 |
| IA-20 | CR2 m3 | MINOR | `approvals.py` `require`、`main`;`errors.py` | 固定前缀加在每一个 `ApprovalRefused` 上:汇总时内层消息重复前缀;`check` 列出无效文件时打印“the action is not executed”,措辞易误读 | 登记 |
| IA-21 | CR2 m4 | MINOR(防范对象之外) | `leakage.py` `counts_only` | 默认值 False 是输出内容的一侧;阶段 B 新增 TEST 调用方若漏传会重新带出 examples 与 units_hit | 登记;建议阶段 B 改为默认 True 或按文件名强制 |
| IA-22 | CR2 m5;DA2 3 | MINOR | `leakage.py` `run_test_part` docstring | 写“training-corpus strings”,实际是在训练语料中找到的 V1 fact 字符串(不是 TEST 内容) | 登记 |
| IA-23 | CR2 m6 | MINOR | `tests/test_damage_data.py`、`tests/test_leakage.py` | 没有测试断言 DEV 部分有命中时仍输出 examples、units_hit、found;新测试测的是 leakage 却放在 test_damage_data.py | 登记 |
| IA-24 | CR2 m7 | MINOR | `reports/impl/a/t6_round2_fixes.txt` 第 B 部分 | DEV 报告 cmp 的参照文件 `$S/leakage_report_round1.json` 由同一条 shell 命令中的 `cp $S/gen1/leakage_report.json …` 生成,这一步不在 logrun 记录中;循环里的 `[ $n = leakage_report.json ] && continue` 永不触发 | 登记;本报告“事件与偏差”第 5 条说明;data-auditor 第 2 轮确认三个文件 sha256 相同(`audit/stdout/impl_a/ia_r2_2_leakage_round2.txt`) |
| IA-25 | CR2 m8 | MINOR | `errors.py` 模块 docstring | 仍写“section 16 (approvals, ST16)” | 登记 |
| IA-26 | CR2 m9 | MINOR | `leakage.py` 第 28 行、`approvals.py` 第 20 行 | 改写的 docstring 行没有重新折行 | 登记 |
| IA-27 | CR2 m10 | 提醒 | `reports/DEFERRED_MINORS.md` | 第 1 轮的 MINOR 尚未登记 | 本节即登记(审查写作“17 条”,实为 2 个 MAJOR 与 15 个 MINOR;见 IA-29) |
| IA-28 | DA2 2 | 登记项(范围外) | 阶段 B 的第 10 步驱动 | `run_test_part` 接收内存中的 TEST 行,“只输出计数”在阶段 A 只覆盖报告本身;驱动自己的打印与日志届时须再查 | 登记,阶段 B 复查 |
| IA-29 | EX | 披露 | `reviews/tree-7c1b3441…/code-reviewer_round2_prompt.txt` | 第 2 轮调用文字写“第 1 轮 … 2 个 MAJOR、17 个 MINOR”,正确为 2 个 MAJOR、15 个 MINOR(共 17 条);第 2 轮报告沿用了“17” | 登记(披露);不影响审查范围 |

阶段 A 登记未修:29 条(IA-1 至 IA-29;code-reviewer 第 1 轮 15 个 MINOR、第 2 轮 10 个 MINOR,data-auditor 两轮的登记项与观察 5 条合为 3 行(DA2 1 并入 IA-16,DA2 3 并入 IA-22),Executor 披露 1 条)。交 Review Gate 决定的:IA-4、IA-7、IA-9、IA-16。

## 6. Implementation 阶段 B(指令 `tasks/IMPL_B_OWNER_MESSAGE.md`;`tasks/E1V1_IMPLEMENTATION_TASK_ORDER_V1.md` 阶段 B)

本节写于阶段 B 的报告提交;本节之前的内容未改动。依据同第 5 节(Task Order 第 9 节;Owner 阶段 B 消息:只修 BLOCKER 与实质性 MAJOR,其余登记)。来源记法:`B1-CR1 m<n>` = `reviews/tree-6e4ff30388060905943e23aec83fdcf0c6bceb16/code-reviewer_round1.md` 中第 n 个 MINOR(按出现顺序);`B1-CR1 M<n>` = 同一报告第 n 个 MAJOR;`B1-DA1 <n>` = 同目录 `data-auditor_round1.md` 的 MINOR-n;`B1-DA2 MINOR-R2-<n>` = 第 2 轮 data-auditor 报告的同名条目;`B1-CR2 …`、`B1-DA2 …` = `reviews/tree-08ecca00538a53479dbb45f6418e7090d7718003/` 中第 2 轮的对应条目;`B2-…` = 第二个工作提交的审查(见 6.2)。

### 6.1 第一个工作提交(`31e6595b1a47a1cf839db78990168cc427e0bd55`)

第 1 轮 code-reviewer 的 MAJOR 1、2 已在第 2 轮之前修复,MAJOR 3 以登记 V1-I17 处理,MAJOR 4 只改 docstring 并交 Review Gate(`reports/impl/IMPL_B_REPORT.md`)。下表是未修的条目。

| # | 来源 | 严重度 | 位置 | 问题(摘要;原文见来源) | 处理 |
|---|---|---|---|---|---|
| IB-1 | B1-CR1 M4;B1-DA1 2 | MAJOR(TEST 隔离;代码不改) | `tests/conftest.py` `generated`;`tests/test_data_hashes.py` | 会话级 fixture 调用 `data.generate`,逐行读 `eval_sets.jsonl`,对 test 行做行首字节匹配并计数(协议第 0 节允许);裁决第 4 项的例外只列“整文件 sha256 与文件尾行数” | `tests/test_st12.py` docstring 如实写明;请 Review Gate 确认这属于裁决第 4 项允许的范围(报告待决项) |
| IB-2 | B1-CR1 m1 | MINOR | `stats.py` `d2_bootstrap` | D2 重抽用 `k=len(delta)`,未用冻结的 k = 800;`Statistics.d2_items` 无人使用 | 登记 |
| IB-3 | B1-CR1 m2 | MINOR | `gate_d.py` `unit_compare` | 预测规则也用于 TRAIN 闭卷(协议 G-D1 写“事实 QA、D2”),比协议严;G0.8 与 G-D1 的容差在 contract 中未互相核对 | 登记;解释登记为 V1-I20(第二个工作提交) |
| IB-4 | B1-CR1 m3;B1-CR2 m4 | MINOR | `train.py` `save_checkpoint`、`dose_point_handler` | `disk_check` 可选,正式模式漏传时 ST18 静默跳过 | 登记;阶段 C 的入口在正式模式下必须传入 |
| IB-5 | B1-CR1 m4 | MINOR | `train.py` `CONTROLS`、`contract.fullmatch_frozen`、`iso.iso_points(tau_dev)`、`evaluate` 两个不可达分支、`interpretations.as_records` 等 | 死代码、暂无调用方的字段 | 登记;第二个工作提交接线后部分有了调用方(`as_records` → record.py) |
| IB-6 | B1-CR1 m5 | MINOR | `reports/impl/PROVENANCE.md` | 未记载删去的 `stats.immediate_gain`、`stats.dnll`、`stats.purpose`、`train.fetch_model_config` 与 CLI;ImmediateGain 在 V1 中尚无实现 | 登记;ImmediateGain 属于第 5 节的“只报告”项,阶段 C 由 record 写入 |
| IB-7 | B1-CR1 m6 | MINOR | `stats.py` `d1_metrics` | 含 D1-fineweb(与 D1-same 相同),与 `contract.comparisons.domain_metrics` 不一致 | 登记 |
| IB-8 | B1-CR1 m7 | MINOR | `contract.py` `_statistics` | 交叉核对中写有 2.5 / 97.5、95 与 Bonferroni 的除数 2(核对值,不是来源) | 登记 |
| IB-9 | B1-CR1 m8 | MINOR | `contract.py` `_compute` | origin 句式不符时为 AttributeError,不是 ImplementationFail | 登记 |
| IB-10 | B1-CR1 m9 | MINOR | `evaluate.py` `score_s_mapping` | 新加的过滤在正式模式也会静默丢弃不在 facts 中的 train_S 行 | 登记 |
| IB-11 | B1-CR1 m10 | MINOR | `gate_d.py` `judge` | P+ 缺种子时为 KeyError | 登记 |
| IB-12 | B1-CR1 m11 | MINOR | `train.py` `train_run` | 运行时只检查随机流不变;参数、梯度、优化器状态不变由测试 2 证明 | 登记 |
| IB-13 | B1-CR1 m12 | MINOR | `tests/test_train.py` | 冗余的 `dataclasses.replace(...)` | 登记 |
| IB-14 | B1-CR1 m13;B1-CR2 m8 | MINOR | `reports/impl/b/t3_pytest.txt`、`t4_round1_fixes.txt` | 原始输出没有记录 `git write-tree`,测试结果与暂存树只能间接对应 | 登记;之后的原始输出记录 tree hash |
| IB-15 | B1-CR1 m14 | MINOR | `train.py` `train_run` | 正式模式接受任意 Contract 对象(测试用的 small_contract),不核对它等于 `contract.load(fz)` | 登记;阶段 C 的入口核对 |
| IB-16 | B1-DA1 1 | MINOR | `stats.py` `d1_bootstrap` | `units` 字段写 len(delta),不是统计量实际用到的窗口数(D1-diff 300 等) | 登记 |
| IB-17 | B1-CR2 M1;B1-DA2 MINOR-R2-1 | MAJOR(第 2 轮新出现) | `train.py` `dose_point_handler` | `Fraction(acquisition(ev))` 把 float 静默转为二进制有理数,绕过 6.4 2a 的精确值要求 | 第一个工作提交在第 2 轮之后不再改动;在第二个工作提交中修复(非精确值即 ImplementationFail)并加测试 |
| IB-18 | B1-CR2 m1;B1-DA2 MINOR-R2-2 | MINOR | `interpretations.py` V1-I17;`iso.method_status` | “all 3 seeds”:代码只检查出现的种子都夹逼,不检查种子数为 3;“不进 TEST”说得过于绝对(同一 checkpoint 可因另一个 t′ 进入) | 登记 |
| IB-19 | B1-CR2 m2 | MINOR | `tests/test_train.py` 新测试 | d0 规则误用到其它曲线时发现不了;handler 的对照组路径未覆盖;注释不全 | 登记 |
| IB-20 | B1-CR2 m3 | MINOR | `train.py` `dose_point_handler` | 不核对 event["spec"] 等于构造时的 spec | 登记 |
| IB-21 | B1-CR2 m5 | MINOR | `tests/test_train.py` 测试 2 | “保存”情形仍用测试内的回调(每点都存),未走生产 handler;docstring 与死参数 `acqs` | 登记 |
| IB-22 | B1-CR2 m6 | MINOR | `reports/impl/b/provenance_check.txt` | 是第 1 轮树的输出;当前树的结果在 `t4_round1_fixes.txt` 第 C 部分 | 登记;本报告中说明 |
| IB-23 | B1-CR2 m7 | MINOR | `tests/test_st12.py` docstring | “除 … 外不打开”后接“besides”,前后矛盾;所引报告当时不存在 | 登记;报告已随报告提交入库 |

### 6.2 第二个工作提交(`40b85ee11d053942e307980edfb3ef048046c5b2`)

来源记法:`B2-CR1 m<n>` = `reviews/tree-3b02b42fc769f4030a4b712c98052049cf60b60e/code-reviewer_round1.md` 中第 n 个 MINOR(按出现顺序);`B2-CR1 M<n>` = 同一报告第 n 个 MAJOR;`B2-DA1 <n>` = 同目录 `data-auditor_round1.md` “登记项”的第 n 条;`B2-DA2 <n>` = 第 2 轮 data-auditor 报告“登记项”的第 n 条;`B2-CR2 …`、`B2-DA2 …` = `reviews/tree-884f7d8b5e712a3238b3684691d1cba053b41caf/` 中第 2 轮的对应条目。

第 1 轮 code-reviewer 的 MAJOR 1、2、4、5 已在第 2 轮之前修复;MAJOR 3 以登记 V1-I24 处理,并让完整性自检要求 data-auditor 的计数文件;MAJOR 6 代码不改,交 Review Gate(`reports/impl/IMPL_B_REPORT.md`)。下表是未修的条目。

| # | 来源 | 严重度 | 位置 | 问题(摘要;原文见来源) | 处理 |
|---|---|---|---|---|---|
| IB-24 | B2-CR1 M6;B2-CR2 M1(同一条,未改) | MAJOR(运行稳健性;审查者注明不属于须修复的类别;代码不改) | `evaluate.py` TEST 路径;`leakage.verify_authorization`;`testgate.verify`、`check_checkout`、`require_test_session` | 第 11 步每次 TEST 评测都重新 fetch 并要求 HEAD 等于远端最新提交,而会话要求 HEAD 等于标记提交;第 11 步期间若有人推送,余下的模型评不了,重启会留下没有结果的标记(BLOCKED)。Pilot 在会话内不再 fetch。不造成“评两次”或“ST10 不成立时评测” | 交 Review Gate:RUNBOOK 禁止第 11 步期间推送,或会话内只核对标记提交(报告待决项) |
| IB-25 | B2-CR1 m1 | MINOR | `gate.py` `final_status` | 在判定第 9.7 节第 1、2 条之前按键取主比较,Gate 0 或 Gate D 不通过(没有 TEST 比较)时传入空字典会 KeyError;返回值不带原因词 | 登记 |
| IB-26 | B2-CR1 m2 | MINOR | `stops.py` | `CODES` 无人使用;docstring 说 ST15 带 void,但没有 st15 函数(ST15 由 `require_margin_record` 事前拒绝) | 登记 |
| IB-27 | B2-CR1 m3 | MINOR | `train.py` `train_run`;`stops.MarginGuard` | 只用 isinstance 检查 MarginGuard;guard 不带 mode,不绑定正式路径 `results/margin_record.json`,rel 由调用方决定 | 登记;阶段 C 的入口按正式路径构造 |
| IB-28 | B2-CR1 m4 | MINOR | `record.py` `write_record` | “正式结果目录”按调用方传入的 repo_root 判定,不是 fz.repo_root | 登记 |
| IB-29 | B2-CR1 m5 | MINOR | `termination.py` | “写两份”是字面量 2,按“至少 2 个”判定;不核对每条记录的 mode 为 formal、label 为空,冒烟树也能通过 | 登记;阶段 C 对冒烟输出运行时一并说明 |
| IB-30 | B2-CR1 m6 | MINOR | `tests/test_testgate.py` | 测试 12 的缺口:超限只在 test_stops 直接测 `STP.st10`;未测 Gate 0 或 Gate D 不是 PASS 时授权被拒;未在 ST10 不成立时调用 begin / require_test_session;未用有效会话走 `evaluate_model(split="test")` 的完整前置检查;命令测试不断言拒绝原因 | 登记(审查者注明已有用例覆盖防范对象的主路径) |
| IB-31 | B2-CR1 m7 | MINOR | `tests/test_gate.py` | 第 9.7 节第 4 条、G0.2、T2 不满足没有用例;第 1 条的用例仍传入 TEST 比较 | 登记 |
| IB-32 | B2-CR1 m8 | MINOR | `reports/impl/b/cases2.py`;`cases2/gate_m_cases.json` | 合成数据在 FORMAL_MODE 下算出 final_status "PASS" 并入库,文件里没有“不是结果”的标注 | 登记;本报告与 cases2.py 的 docstring 说明它们是合成的审计输入 |
| IB-33 | B2-CR1 m9 | MINOR | `gate.py` `gate_m` | 冒烟模式只给 comparisons 加 SMOKE_LABEL,damage 没有;mode 默认 None 时没有任何标注 | 登记 |
| IB-34 | B2-CR1 m10 | MINOR | `gate.py` G0.8;`gate_d.unit_compare` | 两次复评都缺的 part 被跳过,两次都没有 d1、d2 时 G0.8 仍满足 | 登记 |
| IB-35 | B2-CR1 m11 | MINOR | `testgate.py` | 冻结记录的 test_checkpoints 不校验 run 与 dose_index(KeyError);`st10_check` 不检查 label 为空(Pilot 有) | 前半部分随 MAJOR 1 的修复解决(`test_models` 拒绝缺 run 或 dose_index 的条目);label 一项登记 |
| IB-36 | B2-CR1 m12 | MINOR | `evaluate.py` TEST 路径 | 授权按 fz.repo_root 核对,会话按 t["repo_root"] 核对,两者可以不同 | 登记 |
| IB-37 | B2-CR1 m13 | MINOR(未登记的读法) | `gate.py` `gate_m` | 主比较每个种子的 CI 也用 97.5% | 登记;报告中列为请 Review Gate 确认的读法 |
| IB-38 | B2-CR1 m14 | MINOR | `testgate.py` `finish_test_evaluation` | 不经 `record.result_record`,不强制 reported_values 的字段,不写 kind、mode、frozen_commit;缺字段只能事后按 ST17 补 | 登记;阶段 C 冒烟运行时核对 |
| IB-39 | B2-CR1 m15 | MINOR | `stops.require_margin_record` | margin 记录是非对象 JSON 时为 AttributeError,不是 BLOCKED 的拒绝 | 登记 |
| IB-40 | B2-CR1 m16 | MINOR | `test_data.py` | docstring 的前提顺序与 main 的实际顺序(--out 检查在提交前提之前)不一致 | 登记 |
| IB-41 | B2-CR1 m17 | MINOR | `tests/test_termination.py` | 阶段 B 形式的测试 14 用 required_fields 生成字段再核对,本质上是自证;真实记录的完整性要到阶段 C 对冒烟输出运行 | 登记(调用文字已说明) |
| IB-42 | B2-DA1 1 | MINOR | `test_data.main` | 第 10 步的 TEST 生成命令不读 `report["result"]`,一律打印 `RESULT: PASS`;计数超限要到第 11 步的 `st10_check` 才触发 ST10,与 Task Order 第 5 节“判定类代码不通过时打印 RESULT: FAIL”不完全一致。TEST 评测仍被拒,不越出防范对象 | 登记 |
| IB-43 | B2-DA1 2 | MINOR | `stats.py` bootstrap 条目 | D1 条目的 `units` 是传入的窗口总数,不是该指标实际用到的窗口数(同 IB-16) | 登记 |
| IB-44 | B2-DA1 3 | MINOR | `termination.py` | include_auditor 时,对 `audit/termination_check.*` 只查文件存在,不查 "result" 字段 | 登记 |
| IB-45 | B2-DA1 4 | MINOR | `tests/test_testgate.py::test_current_state_command_refuses` | 在真实仓库上运行 `test_data.main`;代码提交之后,PENDING 拒绝之前会先对真实远端做 `git fetch` 与 `git push --dry-run`(不写远端,不涉及 TEST) | 登记 |
| IB-46 | B2-DA1 5 | MINOR | `test_data.main` | TEST 文件已写入 `--out`、ST10 记录尚未写入时崩溃,可换一个 `--out` 再生成一次(生成是确定的,不涉及评测,在防范对象之外) | 登记 |
| IB-47 | B2-CR2 m1;B2-DA2 4 | MINOR | `testgate.test_models`;V1-I23;`reports/impl/PROVENANCE.md` testgate 行 | N 的 state_sha256 仍由调用方传入(`base_model_sha256`),没有与已推送的记录核对;V1-I23 与 PROVENANCE 对 N 一项的说法(“由已推送的记录推出”)比代码强 | 登记;本报告如实写明 N 的哈希由调用方从载入的模型计算;阶段 C 可用 L 的 run 记录中的 base_state_sha256 或 Gate D 记录核对 |
| IB-48 | B2-CR2 m2;B2-DA2 5 | MINOR | `testgate.test_models` | “并集”的表达式只遍历 BRACKET_PARTS,结果恒为 BRACKET_PARTS;现在只有 F@d0 合并且 FACT_PARTS ⊂ BRACKET_PARTS,结果正确,日后其它 part 会被静默丢掉 | 登记 |
| IB-49 | B2-CR2 m3 | MINOR | `testgate.test_models` | run 名格式 "%s-seed%d" 写死,与 `train.RunSpec.name` 重复;不一致时以“同一哈希两个名字”在写标记之前拒绝(安全方向) | 登记 |
| IB-50 | B2-CR2 m4 | MINOR | `testgate.test_models` | 函数名与 pytest 的收集规则冲突(同模块的类有 `__test__ = False`,这个函数没有) | 登记 |
| IB-51 | B2-CR2 m5 | MINOR | `testgate.test_models` | 括号条目只校验 run 为 str、dose_index 为 int;不核对 run 属于计划内的 F、L、A,dose_index 在 1..10,F 在非 d0 的括号哈希与 run 记录一致 | 登记 |
| IB-52 | B2-CR2 m6 | MINOR | `testgate.py` 模块 docstring | “TEST evaluated once”一段没有写模型集合由 test_models 推出、F、S、Y 的 run 记录须已推送 | 登记 |
| IB-53 | B2-CR2 m7;B2-DA2 2 | MINOR | `tests/test_testgate.py::test_12_test_models_union_and_duplicates` | docstring 写了“a missing run record is refused”,测试中没有;缺括号条目缺字段、run 记录未推送、F@d0、S、Y 哈希直接断言等用例 | 登记(审查者注明现有用例覆盖 MAJOR 1 的主要缺陷) |
| IB-54 | B2-CR2 m8 | MINOR | `stops.action` ST12 | 取“→”之后的全部文字,把比对范围(事件内容)也算进动作 | 登记 |
| IB-55 | B2-CR2 m9 | MINOR | `stops.action`;`tests/test_stops.py` | ST13 的动作文字仍是“本次 Pilot 全部作废”(void 字段正确);ST3 的动作“不跑 L、A、S、Y”与协议第 10 节第 6 步“停,不跑其余训练”(含 F 的种子 202、303)措辞不同;测试未断言 ST9、ST11 | 登记;第 3 节与第 10 节第 6 步的措辞差异交 Review Gate |
| IB-56 | B2-CR2 m10;B2-DA2 1 | MINOR | `termination.py`;V1-I24 | 路径是重新拼的字面量,与 testgate 的常量重复;V1-I24 写“reads both files”,代码对 data-auditor 的文件只查存在;V1-I24 的 where 未列 termination.check | 登记 |
| IB-57 | B2-CR2 m11 | MINOR | `iso._exact` | 先 Fraction(v) 再检查类型,且接受 bool(True 当作 1) | 登记 |
| IB-58 | B2-CR2 m12 | MINOR | `reports/impl/b/t7_round1_fixes.txt` | “Part B, repeated”记录的命令行与第一次相同,METRIX_INPUTS_DIR 只出现在 Executor 的说明里,不在记录的命令中 | 登记;报告提交的 `b/t8_after_work2.txt` 用 `env METRIX_INPUTS_DIR=… python -m pytest …` 在工作提交的树上重跑,命令行中写出变量 |
| IB-59 | B2-DA2 3 | MINOR(阶段 C 的路径) | `iso._exact`;`stats.acc`、`seed_average`;`gate.gate_m` | `_exact` 只按类型检查,由 float 构造的 Fraction 能通过;`stats.acc` 与 `seed_average` 用 `Fraction(scores[f])` 包装,不拒绝 float 分数;`gate_m` 采信传入 `match` 的 status。现有代码中没有 float 能进入判定(`test_match` 尚无调用方) | 登记;阶段 C 的驱动只把 `stats.acc(fact_scores(...))` 传给 `test_match`,只把 `test_match` 的输出传给 `gate_m` |

第二个工作提交第 2 轮之后没有任何改动;工作提交 `40b85ee11d053942e307980edfb3ef048046c5b2` 的树就是第 2 轮审查的暂存树 `884f7d8b5e712a3238b3684691d1cba053b41caf`。

### 6.3 合计

阶段 B 登记:59 条(IB-1 至 IB-59)。其中 IB-17 已在第二个工作提交中修复;IB-35 的前半部分已解决(label 一项未修);其余未修。**登记未修:58 条**(IB-17 以外),其中 MAJOR 2 条(IB-1、IB-24,交 Review Gate),其余为 MINOR。来源:第一个工作提交 code-reviewer 第 1 轮 1 MAJOR(M4)与 14 MINOR、第 2 轮 1 MAJOR 与 8 MINOR(m4 并入 IB-4,m8 并入 IB-14),data-auditor 两轮各 2 条(并入或单列);第二个工作提交 code-reviewer 第 1 轮 1 MAJOR(M6)与 17 MINOR、第 2 轮 1 MAJOR(同 M6)与 12 MINOR,data-auditor 第 1 轮 5 条、第 2 轮 5 条(4 条并入,1 条单列为 IB-59)。交 Review Gate 决定的:IB-1、IB-24、IB-37、IB-55(第 3 节与第 10 节第 6 步的措辞),以及 `reports/impl/IMPL_B_REPORT.md`“待 Review Gate 决定”所列各项。

## 7. Implementation 阶段 C(指令 `tasks/IMPL_C_OWNER_MESSAGE.md`;`tasks/E1V1_IMPLEMENTATION_TASK_ORDER_V1.md` 阶段 C)

本节写于阶段 C;本节之前的内容未改动。依据同第 5、6 节(Task Order 第 9 节;Owner 阶段 C 消息:只修 BLOCKER 与实质性 MAJOR,其余登记)。来源记法:`C1-CR1 m<n>` = `reviews/tree-064ab43b3ca485356b54fa20036e0df5740fcd93/code-reviewer_round1.md` 中第 n 个 MINOR(按出现顺序);`C1-DA1 <n>` = 同目录 `data-auditor_round1.md` 的第 n 个 MINOR;`C2-…` = 第二个工作提交的审查(见 7.2)。

### 7.1 第一个工作提交(`5ebe3190afff765aaa8d4a582473095cd8bddc2a`;Review Gate 对阶段 B 的裁决第 1、3、4、7、8、9 项)

code-reviewer 第 1 轮 PASS,无 BLOCKER、无须修复类别的 MAJOR;data-auditor 第 1 轮 BLOCK(只因 F-1,第 2 轮之前修复,见 `reports/impl/IMPL_C_REPORT.md`);第 2 轮两份审查都 PASS。下表的条目都没有在第一个工作提交中修改。标“已处理(第二个工作提交)”的条目属于第二个工作提交的工作范围,在那里完成。

| # | 来源 | 严重度 | 位置 | 问题(摘要;原文见来源) | 处理 |
|---|---|---|---|---|---|
| IC-1 | C1-CR1 m1 | MINOR(测试覆盖) | `tests/test_testgate.py` IB-24 测试 | 没有经由生产调用方 `evaluate.evaluate_model(split="test")` 测试会话中不 fetch | 已处理(第二个工作提交):`tests/test_testgate.py::test_12_ib24_evaluate_model_passes_the_session_and_does_not_fetch` |
| IC-2 | C1-CR1 m2 | MINOR | `stops.py` `ST3_STEP6`;`contract.py` `_gate0` | 同一条冻结句子由两处各自整句匹配 | 登记 |
| IC-3 | C1-CR1 m3 | MINOR(措辞) | `stops.py` `st3_action` | 英文释义标作“protocol section 10 step 6”,实际是裁决第 7 项的读法;末尾附已被取代的 Pilot 行 | 登记 |
| IC-4 | C1-CR1 m4 | MINOR | `termination.py`;V1-I24 | 路径字面量与 `testgate.AUDITOR_COUNTS_REL` 重复;V1-I24 的 where 未列 termination(IB-56 只关闭了“reads both files”一项) | 登记 |
| IC-5 | C1-CR1 m5 | MINOR | `termination.auditor_counts_problems` | 计数检查比 ST10 闸门宽(接受负整数,不核对 frozen_commit) | 登记 |
| IC-6 | C1-CR1 m6 | MINOR(文档) | V1-I1;`approvals.require(at_commit)` | 已接受的 V1-I1 原文写“检查时 git fetch”;TEST 会话中按裁决第 3 项在标记提交上判定、不 fetch | 报告写明例外出自裁决第 3 项;是否改 V1-I1 原文交 Review Gate |
| IC-7 | C1-CR1 m7 | MINOR(跟踪) | `testgate.test_models`;`n_dev_record.json` | N 的 `state_sha256` 不在 reported_values 的必需字段中,驱动漏写时拒绝要到第 11 步才出现 | 已处理(第二个工作提交):`pipeline.step3` 把 N 的 `state_sha256` 写入 `results/n_dev_record.json`;`tests/test_run_v1.py::test_14_on_a_real_smoke_output` 核对该字段 |
| IC-8 | C1-CR1 m8 | MINOR | `approvals.require` | `at_commit` 不做格式校验 | 登记 |
| IC-9 | C1-CR1 m9 | MINOR(测试) | `tests/test_testgate.py`、`tests/test_damage_data.py` 当前状态的拒绝测试 | 接受任一“TEST path refused”;对真实仓库做一次真实 fetch;命令测试实际由 `code_commit` 拒绝 | 登记 |
| IC-10 | C1-CR1 m10 | MINOR(测试) | `tests/test_damage_data.py::test_a_pending_interpretation_refuses_every_test_path` | 名称与 docstring 说“every TEST path”,只测了一条路径 | 登记 |
| IC-11 | C1-CR1 m11 | MINOR(测试) | `tests/test_gate.py` | NOT_REACHED 的守卫走不到;X−N 损伤的 95% 没有断言 | 登记 |
| IC-12 | C1-CR1 m12 | MINOR(出处) | V1-I25 的 protocol 字段 | 引第 293 行的措辞,更直接的是第 294 行 | 登记 |
| IC-13 | C1-CR1 m13 | MINOR(跟踪) | 驱动;`stops.py` ST13 的动作文字 | “ST3 之后不再启动任何训练”的强制执行与测试在第二个工作提交;ST13 的“本次 Pilot 全部作废”不在裁决第 7 项内 | 驱动部分已处理(第二个工作提交):`pipeline.step6` 与 `tests/test_run_v1.py::test_st3_*`;ST13 的措辞登记,未修 |
| IC-14 | C1-CR1 m14 | MINOR(死代码) | `tests/test_testgate.py` | 未使用的 `import shutil`(本提交之前已存在) | 登记 |
| IC-15 | C1-CR1 m15 | MINOR | `testgate.py`、`interpretations.py` docstring | 引用了尚不存在的 `RUNBOOK_A100_V1.md`、`IMPL_C_REPORT.md`;会话中不 fetch 的安全性依赖 RUNBOOK 的一条 | 已处理(文档提交):`RUNBOOK_A100_V1.md` 第 3.9 节逐字写入“TEST 标记提交到结果提交之间任何人不得推送本分支”,由 code-reviewer 核对;两个文件现在都已存在 |
| IC-16 | C1-DA1 M-1 | MINOR(测试) | `tests/test_testgate.py` `box` | fixture 仍替换 `INT.pending_problem`,docstring 仍写“the PENDING check replaced”;第 1 轮时已无 PENDING | 第二个工作提交登记了 PENDING 的阶段 C 解释,该替换重新有用;登记 |
| IC-17 | C1-DA1 M-2(同 IC-5) | MINOR | `termination.auditor_counts_problems` | 接受负数计数,不核对 frozen_commit | 并入 IC-5 |
| IC-18 | C1-DA1 M-3(同 IC-7) | MINOR(跟踪) | `n_dev_record.json` 的 `state_sha256` | 写出方与读取方未在测试中绑定 | 并入 IC-7(已处理) |
| IC-19 | C1-DA1 M-4 | MINOR(文档) | V1-I23 原文 | 写“N 的哈希为载入的底座模型的哈希”,没有写 IB-47 的相等核对(`test_models` 的 docstring 已写) | 登记;是否改 V1-I23 原文交 Review Gate |
| IC-20 | C1-CR2 m1;C1-DA2 MR2-1 | MINOR(测试) | `tests/test_termination.py` 新测试 | 路径清单手写且不全(details/、其他批准、`termination_check` 只测 .txt、命令输出);根目录 `.gitignore` 还忽略 `*.log`、`logs`、`models/` 等名字 | 已处理:测试 14 对冒烟实际写出的全部记录路径运行 `check-ignore`(第二个工作提交);RUNBOOK 的命令输出文件名避开这些名字(文档提交) |
| IC-21 | C1-CR2 m2 | MINOR | `metrix/e1-v1/.gitignore` | 只重新纳入 `metrix/e1-v1/results/runs/`;冒烟输出若放在仓库内名为 runs 的目录会被忽略 | 已处理(第二个工作提交):冒烟输出以 git bundle 一个文件入库(`reports/impl/c/smoke/`、`smoke_r2/`) |
| IC-22 | C1-CR2 m3 | MINOR(测试) | `tests/test_termination.py` | `check-ignore -v` 对取反模式也打印并计入(fail-safe) | 登记 |
| IC-23 | C1-CR2 m4 | MINOR | `tests/test_termination.py` | run 路径与 21、6 硬写;函数内 import | 登记 |
| IC-24 | C1-CR2 m5 | MINOR(证据格式) | `reports/impl/c/t4_wc1_round1_fix.txt` | 第 B 部分的 mv 命令不在原始输出中,只在注释头 | 登记 |
| IC-25 | C1-DA2 MR2-2 | MINOR | `results/runs/` | 重新纳入之后,放进该目录的 checkpoint 或 TEST 文件会被 `git add -A` 收入 | 已处理(第二个工作提交):`pipeline.Run` 拒绝仓库内的 `--work`(checkpoint、数据与 TEST 文件都在 `--work` 下) |

### 7.2 第二个工作提交(`27cdce75836273864775c50b3a5f449bc03287ef`;Owner 阶段 C 消息第 10–14 项)

第 1 轮:code-reviewer BLOCK(1 个 BLOCKER、4 个 MAJOR,都在第 2 轮之前修改,见 `reports/impl/IMPL_C_REPORT.md`);data-auditor PASS。下表的条目都没有在第二个工作提交中修改,标“已处理”的除外。来源记法:`C2-CR1 m<n>` = `reviews/tree-c4d8c691ec7c169354f25f673e29fa2de1d716b2/code-reviewer_round1.md` 中第 n 个 MINOR;`C2-DA1 MINOR-<n>` = 同目录 `data-auditor_round1.md` 的 MINOR 表第 n 行;`C2-CR2 MAJOR`、`C2-CR2 m<n>` = `reviews/tree-036691bc48097aa8587a57154f09bbb65e4d0296/code-reviewer_round2.md` 的 MAJOR 与第 n 个 MINOR;`C2-DA2 N<n>` = 同目录 `data-auditor_round2.md` 本轮新增 MINOR 表第 n 行。

| # | 来源 | 严重度 | 位置 | 问题(摘要;原文见来源) | 处理 |
|---|---|---|---|---|---|
| IC-26 | C2-CR1 m1 | MINOR(TEST 隔离;防范对象范围外) | `pipeline.smoke_refusals` | 冒烟以子进程在真实仓库上运行真实的 TEST 生成器;若在正式第 9 步之后、`test_generation` 批准已推送时在 A100 上运行 smoke,生成器会真的生成 TEST | RUNBOOK 写明 smoke 只在 CPU 环境、正式运行之前运行;登记 |
| IC-27 | C2-CR1 m2 | MINOR(ST11 计时口径) | `pipeline.step2` | `t_load` 含第一次 `check_model_dir` 对 safetensors 求 sha256 与设备检查的时间,E 偏大(偏保守) | 登记 |
| IC-28 | C2-CR1 m3 | MINOR(死代码) | `pipeline.Run` | `records`、`written` 只写不读;`r.st3` 只有测试读取 | 登记 |
| IC-29 | C2-CR1 m4 | MINOR(死代码) | `synthetic.py` | 未使用的 `import stats as S` | 登记 |
| IC-30 | C2-CR1 m5 | MINOR | `run_v1.py` | `TM.main` 之后的 `return` 不可达;test-generate 输出两行 RESULT | 登记 |
| IC-31 | C2-CR1 m6 | MINOR(文档) | `pipeline.Run.reload` | docstring 说核对 state_sha256,代码不核对(由调用方或 `require_test_session` 核对) | 登记 |
| IC-32 | C2-CR1 m7 | MINOR | `pipeline.init_smoke_repo` | `SMOKE_GIT` 的 `-c` 与 `git config` 重复设置身份 | 登记 |
| IC-33 | C2-CR1 m8 | MINOR | `pipeline.run_smoke` | `<work>/synthetic_checkpoints` 没有 LABEL.txt | 登记 |
| IC-34 | C2-CR1 m9 | MINOR(措辞) | `pipeline.step2`、`step3`;V1-I26 | 冒烟中未触发时记录写 "within bound" / "not triggered",V1-I26 说冒烟中不判定 | 登记;与 V1-I26 一并交 Review Gate |
| IC-35 | C2-CR1 m10 | MINOR | V1-I32 | 文字与代码两处不一致(标记“提交”与“写出”;状态) | 已处理:第 2 轮之前随 C2-CR1 的 MAJOR 2 改写 V1-I32 |
| IC-36 | C2-CR1 m11 | MINOR(表述) | V1-I30 | 文字说不入库 D2 答案字母,但答对的题由 prediction 与 correct 可推出字母 | 交 Review Gate(与 V1-I30 一并裁决) |
| IC-37 | C2-CR1 m12 | MINOR | `pipeline.step5` | MARGIN_RECORD 的 σ_N 取自内存,协议 7.6 写“取自 Gate D 记录”(数值相同) | 登记 |
| IC-38 | C2-CR1 m13 | MINOR | `pipeline.test_evaluate` | 写标记之后某个模型评测失败时,已写出的 `results/test_details/*.json` 不随实验记录提交 | 登记 |
| IC-39 | C2-CR1 m14 | MINOR | `models.smoke_config` | 冒烟小模型配置中 `layer_types`、`max_window_layers` 仍为 28 层的值(运行正常) | 登记 |
| IC-40 | C2-CR1 m15 | MINOR(测试) | `tests/test_run_v1.py::test_14_on_a_real_smoke_output` | 没有断言 Gate 状态全部为 NOT_TESTED | 登记 |
| IC-41 | C2-CR1 m16 | MINOR(防范对象范围外) | `pipeline.start_checks` | formal 不拒绝曾用于冒烟的 `--work`(同名 checkpoint 会在第 4 步被拒绝覆盖而停止) | RUNBOOK:整个 E1-V1 只用一个新的 `<work>`;登记 |
| IC-42 | C2-CR1 m17 | MINOR | `pipeline.run_formal`、`run_test_evaluate` | 崩溃时第 1–9 步记录为 NOT_TESTED,第 10–12 步为 BLOCKED(沿用 Pilot) | 交 Review Gate 统一 |
| IC-43 | C2-CR1 m18 | MINOR | `models.check_model_dir` | 只核对 config.json 与 *.safetensors 的 revision(沿用 Pilot) | 登记 |
| IC-44 | C2-DA1 MINOR-1 | MINOR | `pipeline.experiment_values` | 实验记录中每次训练的 `accounting.wall_seconds` 取最后一个剂量点的值,比 run 记录少最后一步之后的尾段(≤ 8.5e-5 秒,42 处);不进入任何门槛 | 登记 |
| IC-45 | C2-DA1 MINOR-2 | MINOR(覆盖) | `synthetic.py` | 设计运行缺少“一端离 t 超过 τ_DEV → NOT_REACHED”的情形,docstring 却写 "a jump over tau_DEV";该路径只有 `tests/test_iso.py` 覆盖 | 登记 |
| IC-46 | C2-DA1 MINOR-3 | MINOR | `synthetic._Stand` | 设计运行的合成 state_sha256 只由(种子,剂量点)决定,F 与 A 有 6 组相同;不进入标记,无害 | 登记 |
| IC-47 | C2-DA1 MINOR-4 | MINOR(覆盖) | 冒烟 | 冒烟只记录 ST2–ST5 的 would-stop,不记录 ST14、ST19;正式模式下的 Gate 状态词与第 9.7 节最终状态只有单元测试覆盖 | 登记 |
| IC-48 | C2-DA1 MINOR-5 | MINOR | 冒烟第 10–11 步 | TEST 生成器与 test-evaluate 被“代码未提交”拦下,不是 PENDING 闸门 | 已处理:同 C2-CR1 的 MAJOR 4(拒绝原因的判据;报告提交中在已提交的树上重跑两个命令) |
| IC-49 | C2-DA1 MINOR-6 | MINOR(交 Review Gate) | V1-I30 | TEST 的 D2 不入库答案字母,终止前核对无法由 4 个字母分数复算 D2 对错,只能用记录中的对错标志 | 交 Review Gate(与 V1-I30 一并裁决) |
| IC-50 | C2-CR2 MAJOR | **MAJOR**(协议一致性:第 14 节两份实验记录、9.6;第 1 轮漏报) | `pipeline.run_test_generate`;`test_data.main` | 第 10 步(test-generate)中带停止码的停止(TEST 集合不足的 ST10,数据目录的 ST12)在子进程中抛出,`run_test_generate` 只返回退出码,仓库中没有第 10–12 步的实验记录;之后的 test-evaluate 读 `<work>/test` 时崩溃,不写记录。底本在生成器以 ST10 停止时写出并提交实验记录 | 第 2 轮是本提交的最后一轮(Task Order 第 9 节),未改;交 Review Gate(与 V1-I32 一并裁决:补写记录,或这种情形只留日志) |
| IC-51 | C2-CR2 m1 | MINOR(测试) | `tests/test_step11.py::test_refusal_reason` | 没有“输出中有已知拒绝原因、最后一个异常是崩溃类”的用例;条件 `cls is None or cls in REFUSAL_CLASSES` 在全部用例中不起决定作用(代码本身正确) | 登记 |
| IC-52 | C2-CR2 m2 | MINOR(文字) | V1-I32 | 新文字与代码还有三处不完全一致:(a) 已提交记录缺失是 `R.NotCommitted`(普通异常),走崩溃分支(效果同样不写记录),测试用人造的 ProtocolStop;(b) 冻结文件的 ST12 在构造 Run 时抛出,不写记录;(c) 标记之前的崩溃不写记录只写在 docstring;提交失败时“always written and committed”不成立 | 交 Review Gate(裁决 V1-I32 时参考) |
| IC-53 | C2-CR2 m3 | MINOR(测试) | `tests/test_step11.py` | 人造的 ST9 停止用 IMPLEMENTATION_FAIL,协议与代码中 ST9 为 BLOCKED(测试只检验状态原样传递) | 登记 |
| IC-54 | C2-CR2 m4 | MINOR(TEST 隔离;防范对象范围外) | `pipeline.check_checkpoint_files` | docstring 说“Pilot 也这样做”,但 Pilot 核对文件 sha256,V1 只核对大小与 run 记录的 state_sha256;大小相同而内容损坏的文件要到标记之后才发现(TEST 作废);在 GPU 时钟打开之前求哈希不计入 GPU 时间 | 登记;是否在保存时记下文件 sha256 并在时钟打开前核对,交 Review Gate |
| IC-55 | C2-CR2 m5 | MINOR(文档) | `pipeline.refusal_reason` | docstring 的返回值写法与代码不同;“第一个”按模式顺序而非出现顺序;复写了几处消息格式(格式一改,冒烟判为未拒绝,偏安全) | 登记 |
| IC-56 | C2-CR2 m6 | MINOR(证据链) | `c/t7_wc2r2_pytest.txt`、`c/t8_smoke_r2.txt` | 记录的 `git write-tree` 是加入证据之前的树,没有入库的输出证明代码与审查的树相同 | 已处理:报告提交中的 `c/t11_tested_tree_vs_reviewed_tree.txt`(两轮的代码路径 diff 都为空) |
| IC-57 | C2-CR2 m7 | MINOR | `pipeline.test_evaluate` | `D.verify` 之后 `load_data` 又调用一次 `D.check_inputs`,输入文件求两次 sha256(都在 GPU 时钟打开之前) | 登记 |
| IC-58 | C2-CR2 m8 | MINOR(测试;TEST 隔离) | `pipeline.test_evaluate` 写标记之后的主体 | 各部件分别有测试,但没有一个测试从头走到尾 | 登记 |
| IC-59 | C2-DA2 N1 | MINOR(证据完整性) | `pipeline.smoke_refusals` | 冒烟报告只保存 stderr(与 test-evaluate 的 stdout)的最后 4000 个字符;traceback 较长时单凭存档文本不能复现拒绝的判定(本次冒烟的存档足以复现) | 登记 |
| IC-60 | C2-DA2 N2 | MINOR(防范对象范围外) | `pipeline.refusal_reason` | 两种不是崩溃、边界不清的情形判为拒绝:处理异常时主动抛出的已知拒绝(链式异常,最后一个是 ImplementationFail),`sys.exit("<拒绝文字>")`(没有 traceback);两者都是代码有意的拒绝 | 登记 |

data-auditor 第 2 轮的 N3(`check_checkpoint_files` 不对文件内容求哈希)与 IC-54 相同,并入 IC-54。两份审查第 2 轮都确认第 1 轮的其余 MINOR(IC-26–IC-34、IC-36–IC-47、IC-49)仍然成立。第 2 轮是本提交的最后一轮:第 2 轮之后没有任何改动,工作提交 `27cdce75836273864775c50b3a5f449bc03287ef` 的树就是第 2 轮审查的暂存树 `036691bc48097aa8587a57154f09bbb65e4d0296`。

### 7.3 文档提交(`953bcd566966d76177ee79bfd626b795a6975066`;`RUNBOOK_A100_V1.md`;只送 code-reviewer)

第 1 轮(暂存树 `635342cfb027ac1a7dd7537b5ac565339f5ea71c`):code-reviewer 结论 PASS,但列出 4 个 MAJOR,其中 3 个属须修类别,1 个不确定;4 个都在第 2 轮之前修改,见 `reports/impl/IMPL_C_REPORT.md`。下表的 14 个 MINOR 都没有改。来源记法:`C3-CR1 m<n>` = `reviews/tree-635342cfb027ac1a7dd7537b5ac565339f5ea71c/code-reviewer_round1.md` 中第 n 个 MINOR;`C3-CR2 …` = 第 2 轮(暂存树 `cfed0824d926e6fd32f8d6662e89611af3a87dc9`)。

| # | 来源 | 严重度 | 位置 | 问题(摘要;原文见来源) | 处理 |
|---|---|---|---|---|---|
| IC-61 | C3-CR1 m1 | MINOR(出处) | RUNBOOK 第 2 节表 | 模型 `config.json` 哈希的出处写成 `c/t2_fetch.txt`,该文件没有这一行;值见冒烟报告的 `config_json_sha256` | 登记 |
| IC-62 | C3-CR1 m2 | MINOR | RUNBOOK 开头 | 把 `IMPL_C_REPORT.md` 当作已有证据引用,未注明在报告提交中写出(第 6 节一处已注明) | 登记;报告提交之后该文件存在 |
| IC-63 | C3-CR1 m3 | MINOR(ST16 的文字;取决于 V1-I28) | RUNBOOK 开头与第 4 节表 | 开头写“开始之前”,表格写“formal 开始之前”,照表格读可能在租卡之后才入库 | 登记;与 V1-I28 一并交 Review Gate |
| IC-64 | C3-CR1 m4 | MINOR | RUNBOOK 第 4 节 | “都只读由代码写出的字段”,而 `audit/st10_test_counts.json` 由 data-auditor 写出 | 登记 |
| IC-65 | C3-CR1 m5 | MINOR | RUNBOOK 第 5.3 节 | “每次提交前核对 … push --dry-run”不准确:每次训练后的 run 记录提交只检查暂存区 | 登记 |
| IC-66 | C3-CR1 m6 | MINOR | RUNBOOK 第 5 节 | 第 1 步之前停止的情形不全;formal 崩溃的状态、Ctrl-C / SIGHUP、构造 Run 时失败只有回溯,没有写明(Pilot 手册第 4 节写了) | 登记 |
| IC-67 | C3-CR1 m7 | MINOR | RUNBOOK 第 5.3 节 | 没有沿用 Pilot 手册的 `git check-ignore -v` 核对与“不用 logs/、.log”的提醒(第 6 节的正式核对一处已补) | 登记 |
| IC-68 | C3-CR1 m8 | MINOR | RUNBOOK 第 1 节“网络” | 漏了 3.2a 中 uv 下载 CPython 的主机(releases.astral.sh) | 登记 |
| IC-69 | C3-CR1 m9 | MINOR(出处) | RUNBOOK 第 1、7 节 | 若干数值没有出处(模型 4.1 GB 等取自 Pilot 手册;“÷ 730”;“再加 50%”);“data-auditor 的两次核对”不在协议第 12 节原文中;磁盘费用只有公式、没有示例数 | 登记 |
| IC-70 | C3-CR1 m10 | MINOR | RUNBOOK 第 3.6、4 节 | 有条件批准已入库时,formal 之后是直接执行第 3.7 节还是等 Owner 指令,没有分开写 | 登记 |
| IC-71 | C3-CR1 m11 | MINOR | RUNBOOK 第 6 节 | `git clone --branch` 默认取全部分支,与“只含已推送的分支”不符;没有规定新克隆在仓库工作区之外 | 登记 |
| IC-72 | C3-CR1 m12 | MINOR | RUNBOOK 第 3.9 节 | test-evaluate 的步骤顺序漏了加载 N 之前的 ST9 / ST7 检查与 `test_models` 之前的 `check_checkout` | 登记 |
| IC-73 | C3-CR1 m13 | MINOR | RUNBOOK 开头“依据” | 只列了 Review Gate 对阶段 B 裁决的第 3 项,正文还依据了第 1、7、8 项 | 登记 |
| IC-74 | C3-CR1 m14 | MINOR(协议未覆盖;交 Review Gate) | RUNBOOK 第 1、6 节;`termination.check` | 正式运行在第 12 步之前停止时(ST1、ST2、ST3、ST11、ST14、ST19、ST10 等),终止前核对一定 FAIL,而手册规定只有核对 PASS 才可终止机器,于是机器无法终止、只能继续计费 | 交 Review Gate:早停时的终止与核对范围 |
| IC-75 | C3-CR2 m1 | MINOR(可读性) | RUNBOOK 开头第四段 | 交叉引用“(上一段)”应为“(下一段)” | 登记 |
| IC-76 | C3-CR2 m2 | MINOR(可读性) | RUNBOOK 第 3.1 节 | 注释“开头第三段”应为第四段 | 登记 |
| IC-77 | C3-CR2 m3 | MINOR(可复现性的边缘) | RUNBOOK 开头、第 3.1 节 | “不满足就不租卡”,但唯一的核对命令在租卡之后;没有写租卡前在 CPU 环境对已推送的 HEAD 核对,也没有写第 3.1 节不满足时停止、退租、报告 | 登记 |
| IC-78 | C3-CR2 m4 | MINOR(协议第 14 节的边缘) | RUNBOOK 第 3.8 节第 4、5 项;`testgate.st10_check` | `STP.st10` 之前还有几种结构性拒绝(计数文件的 kind 或 frozen_commit、两份文件对应的 TEST 文件哈希不同、ST10 记录与授权不绑定),不带停止码,不写实验记录;第 5 项只让 Executor 对照计数,没有对照哈希 | 登记;与 IC-50 一并交 Review Gate |
| IC-79 | C3-CR2 m5 | MINOR(可复现性的边缘;防范对象范围外) | RUNBOOK 第 4 节 | 只禁止“本克隆”中的 git 操作;formal 期间从别的克隆推送本分支、重启 Claude Code 同样会使 formal 停下 | 登记 |
| IC-80 | C3-CR2 m6 | MINOR(TEST 隔离:没有会评测 TEST 的路径) | RUNBOOK 第 3.8 节第 5 项 | 计数超限或不同时仍运行 test-evaluate,只靠代码闸门;没有要求事后确认输出中的 ST10 停止、标记不存在、停止码确为 ST10 | 登记 |
| IC-81 | C3-CR2 m7 | MINOR(ST17 的边缘) | RUNBOOK 第 6 节第 2 项 | 第 (1) 项清单中的 `audit/termination_check.*` 正是本次核对的输出,没有写怎样计数(演练中作为本次核对的输出处理) | 登记 |
| IC-82 | C3-CR2 m9 | MINOR(可读性) | RUNBOOK 第 6 节第 3 项 | `git add audit/termination_check.formal.*` 在仓库根目录下照字面不匹配,应写全 `metrix/e1-v1/audit/…` | 登记 |

第 2 轮(暂存树 `cfed0824d926e6fd32f8d6662e89611af3a87dc9`;最后一轮):code-reviewer PASS,第 1 轮的 4 个 MAJOR 都已解决;9 个新 MINOR 中 8 个登记为 IC-75–IC-82,第 8 个(“由代码写出的字段”)与 IC-64 相同,并入 IC-64;第 1 轮的 14 个 MINOR 中 IC-62、IC-67 部分解决,其余仍然成立。第 2 轮之后没有任何改动,文档提交 `953bcd566966d76177ee79bfd626b795a6975066` 的树就是第 2 轮审查的暂存树。

### 7.4 合计

阶段 C 登记 82 条(IC-1 至 IC-82;同一问题的重复条目 IC-17 并入 IC-5、IC-18 并入 IC-7,另有 2 条审查条目并入 IC-54、IC-64,不另编号)。

- **已处理 10 条**:IC-1、IC-7、IC-15、IC-18、IC-20、IC-21、IC-25、IC-35、IC-48、IC-56。
- **IC-13**:驱动部分已处理;ST13 措辞一项未修。
- **登记未修 72 条**(IC-13 计入未修;其中 IC-17 与 IC-5 是同一问题):
  - MAJOR 1 条:IC-50,交 Review Gate。
  - 交 Review Gate 的 MINOR:IC-6、IC-19、IC-34、IC-36、IC-42、IC-49、IC-52、IC-54、IC-63、IC-74、IC-78。
  - 其余按 Task Order 第 9 节只登记。

## 8. Implementation 阶段 C 的补丁(指令 `tasks/IMPL_C2_OWNER_MESSAGE.md`;Review Gate 对阶段 C 的裁决)

本节写于阶段 C 的补丁;本节之前的内容未改动。依据:Owner 本轮指令(工作提交送两份审查各最多 2 轮;只修 BLOCKER 与实质性 MAJOR,其余登记)。来源记法:`P-CR1 M<n>` / `P-CR1 m<n>` = `reviews/tree-536eec00ffc31b4893f67818be1824249325da5a/code-reviewer_round1.md` 的第 n 个 MAJOR / MINOR(按出现顺序);`P-DA1 <n>` = 同目录 `data-auditor_round1.md` 的第 n 个 MINOR;`P-CR2 …`、`P-DA2 …` = 第 2 轮(目录见 8.2)。

### 8.0 裁决第 7 项(按现状登记)

| # | 来源 | 严重度 | 位置 | 问题 | 处理 |
|---|---|---|---|---|---|
| IC-42 | Review Gate 对阶段 C 的裁决第 7 项 | MINOR | `pipeline.run_formal`、`run_test_evaluate` | 崩溃时第 1–9 步记录的状态为 NOT_TESTED,第 10–12 步为 BLOCKED | 按现状,登记(裁决第 7 项) |

### 8.1 工作提交第 1 轮(暂存树 `536eec00ffc31b4893f67818be1824249325da5a`)

code-reviewer 第 1 轮 PASS(无 BLOCKER;2 个属协议一致性的 MAJOR,有不确定之处;13 个 MINOR);data-auditor 第 1 轮 PASS(演练 27,375 / 0 / 0;4 个 MINOR)。

| # | 来源 | 严重度 | 位置 | 问题(摘要;原文见来源) | 处理 |
|---|---|---|---|---|---|
| IP-1 | P-CR1 M1;P-DA1 2 | MAJOR(协议一致性) | `termination.early_stop` | 崩溃与不带停止码的停止也进入早停,(a)(b) 满足时得到 PASS_EARLY_STOP;裁决限定“因停止条件结束”,(c) 要求停止码 | 已处理(第 2 轮之前):不带停止码的停止使结论为 FAIL 并写明原因;V1-I33、RUNBOOK 第 6 节同步;`tests/test_termination.py::test_early_stop_without_a_stop_code_fails`(两种) |
| IP-2 | P-CR1 M2 | MAJOR(协议一致性;读法不确定) | `termination._required`;V1-I33 | 停止所在的步骤(部分执行)中未写出的记录列为 NOT_PRODUCED,与“未执行的步骤”不分;核对依赖被核对命令自报的 `records_written` | 部分处理(第 2 轮之前):NOT_PRODUCED 的每一项写明是“停止所在步骤(部分执行),停止的命令没有写出这份记录”还是“第 k 步未执行”;RUNBOOK 第 5 节“一般规则”改为写明哪些步骤中的停止不写该步记录;是否把停止所在步骤的未写出项视为缺项(FAIL),交 Review Gate |
| IP-3 | P-CR1 m1;P-DA1 4 | MINOR | `pipeline.test_evaluate`、`write_test_detail`、`run_test_evaluate` | 标记之后停止时已写出的 `test_details` 不在 `r.uncommitted` 中、不随实验记录提交((a) 必然 FAIL,偏严);test-evaluate 的 `records_written` 写死为 [],完成时的记录没有该项(同 IC-38) | 登记;交 Review Gate(与 IC-38 一并) |
| IP-4 | P-CR1 m2 | MINOR(文字;裁决第 1 项要求文字与代码一致) | V1-I32;`run_test_generate` docstring | 只写“输入或数据目录的 ST12”,代码对冻结文件的 ST12 同样写停止文件 | 已处理(第 2 轮之前):三处统一为“冻结文件、输入或数据目录的 ST12” |
| IP-5 | P-CR1 m3 | MINOR(文字;同上) | V1-I32 | 完成时(stop 为 None)提交失败会被抛出,不只是记日志 | 已处理(第 2 轮之前):V1-I32 写明两种情形 |
| IP-6 | P-CR1 m4 | MINOR(裁决第 5 项要求的预计时长) | RUNBOOK 第 3.9、7 节 | 最坏情形 99 重复计了 F@d0,应为 96;L 的 checkpoint 多算一次底座哈希 | 已处理(第 2 轮之前):96 个、L 约 40–45 秒,合计约 25–30 分钟、最坏约 50 分钟;租用约 10.5 小时、约 22.5 美元 |
| IP-7 | P-CR1 m5 | MINOR(死代码) | `pipeline.cpu_base_model`、`verify_checkpoint_hashes` | 冒烟分支在生产代码中不可达;返回值被丢弃 | 登记 |
| IP-8 | P-CR1 m6 | MINOR | `pipeline.D2_KEYS`、`unit_rows` | dev 与 test 的键已相同,`split` 参数不再起作用 | 登记 |
| IP-9 | P-CR1 m7 | MINOR | `termination.STEP_OF_*`、`pipeline.TEST_*_STEP` | 协议第 10 节的步骤号在两个模块中各写一份,没有相互核对 | 登记 |
| IP-10 | P-CR1 m8 | MINOR(测试覆盖) | `tests/test_step11.py` | 集成测试替换了 `test_models` 与 `cpu_base_model` 并排除 L;D2 序号的测试未经 `evaluate_model` | 登记(data-auditor 第 1 轮第 4 项对 L 另行构造了 checkpoint 并核对) |
| IP-11 | P-CR1 m9 | MINOR | `tests/test_termination.py` | 从另一个测试模块导入 fixture | 登记 |
| IP-12 | P-CR1 m10;P-DA1 1 | MINOR(证据链) | `c2/t2_smoke.txt`、`c2/t3_tested_tree_vs_reviewed_tree.txt` | t2 的 `git write-tree` 因与 pytest 并发而失败(index.lock);t3 比较的是 `079938f5`,不是审查树 `536eec00` | 已处理(第 2 轮的证据):测试、冒烟依次运行;测试树与审查树的比较放在审查目录 `tested_vs_reviewed_round2.txt` |
| IP-13 | P-CR1 m11 | MINOR(防范对象范围外) | `termination.check` | 早停清单的边缘情形:第二份实验记录以通配模式表示;第 10 步之前停止而已有第 10–12 步记录;Owner 决定重跑后旧的停止记录仍使结论为 PASS_EARLY_STOP | 登记 |
| IP-14 | P-CR1 m12 | MINOR | RUNBOOK 开头 | 引用的 `reports/impl/IMPL_C2_REPORT.md` 要到报告提交才存在 | 登记(报告提交之后存在) |
| IP-15 | P-CR1 m13 | MINOR | `pipeline.verify_checkpoint_hashes` | CPU 核对不等时只有日志与返回值,不写实验记录;之后 termination-check 为 FAIL | 登记(与裁决第 5 项、V1-I32 一致:不带停止码) |
| IP-16 | P-DA1 3 | MINOR(文字) | V1-I33 | `records_written` 只列步骤与 run 记录,V1-I33 写“该命令写出的每份记录” | 已处理(第 2 轮之前):V1-I33 改为“步骤记录与 run 记录(records_written)” |
| IP-17 | P-DA1 4(后半) | MINOR | `audit/termination_check_c2.py` | 演练脚本只覆盖全部步骤完成的情形;正式早停时需要只重算已执行步骤的版本 | 登记(正式核对时由 data-auditor 写) |

### 8.2 工作提交第 2 轮(暂存树 `fa25b15c3ede26cd058fabe42ef5518d4ef0e964`;最后一轮)

来源记法:`P-CR2 m<n>` = `reviews/tree-fa25b15c3ede26cd058fabe42ef5518d4ef0e964/code-reviewer_round2.md` 的第 n 个 MINOR;`P-DA2 <n>` = 同目录 `data-auditor_round2.md` 的第 n 个 MINOR。第 2 轮是本提交的最后一轮:第 2 轮之后没有任何改动,工作提交的树就是第 2 轮审查的暂存树。

| # | 来源 | 严重度 | 位置 | 问题(摘要;原文见来源) | 处理 |
|---|---|---|---|---|---|
| IP-18 | P-CR2 m1 | MINOR(文字;偏严) | `termination.py`、V1-I33、RUNBOOK 第 6 节、测试 | 代码把所有不带停止码的停止判 FAIL,四处文字的列举不全且不同(漏了无码的 IMPLEMENTATION_FAIL、Halted、防止 ST15 的拒绝);这类 FAIL 补写数值也不能通过,按 ST17 不得终止机器,文字写“由 Owner 决定” | 登记;交 Review Gate(确认范围与 ST17 下的处理;见报告“待 Review Gate 决定”) |
| IP-19 | P-CR2 m2 | MINOR(协议一致性的读法,已上交) | V1-I33(ACCEPTED) | V1-I33 含裁决原文没有的两层读法(停止所在步骤的项标为“部分执行”并列为 NOT_PRODUCED;无码停止判 FAIL),RUNBOOK 写明前者待确认,V1-I33 没有写 | 登记;交 Review Gate(报告“待 Review Gate 决定”) |
| IP-20 | P-CR2 m3 | MINOR | RUNBOOK 第 5 节“一般规则” | 两组列举不全(ST3;`step_start` 中的 ST12、ST13 与提交前提;防止 ST15 的拒绝;重载时的 ImplementationFail);提交失败一句没有写明命令完成时会抛出 | 登记 |
| IP-21 | P-CR2 m4 | MINOR(标签) | `termination.check` 的 `reason` | test-evaluate 在标记之前带码停止时,第 11 步的项标为“the stop step (partially executed)”,可能被误读为 TEST 已部分评测(实验记录的 `test_begun` 可消除歧义) | 登记 |
| IP-22 | P-CR2 m5 | MINOR | RUNBOOK 第 6 节第 2 项 | data-auditor 的 `not_produced` 字段没有“停止所在步骤 / 未执行步骤”的区分 | 登记;Review Gate 确认读法后同步 |
| IP-23 | P-CR2 m6 | MINOR(测试) | `tests/test_termination.py` | docstring 没有写无码停止判 FAIL;第 10 步测试没有断言 reason;第二份实验记录一项的 reason 未断言 | 登记 |
| IP-24 | P-CR2 m7 | MINOR(防范对象范围外) | `termination.early_stop` | Owner 决定重跑之后,旧的无码停止记录会使以后完整的运行得到 FAIL(与 IP-13 第 (3) 条合并) | 登记(并入 IP-13) |
| IP-25 | P-CR2 m8 | MINOR | RUNBOOK 开头、第 6 节 | 引用的 `reports/impl/IMPL_C2_REPORT.md` 要到报告提交才存在(与 IP-14 同) | 登记(并入 IP-14;报告提交包含该文件与这一项) |

data-auditor 第 2 轮 PASS,没有新的 MAJOR 或 MINOR;它第 1 轮的 MINOR 1、2、3 已解决(IP-12、IP-1、IP-16),MINOR 4 与实验记录中 42 项 `wall_seconds` 副本差(阶段 C 的 IC-44)保持登记(IP-3、IP-17、IC-44)。code-reviewer 第 2 轮确认第 1 轮的 MAJOR 1 已修好、MAJOR 2 已按所述处理,MINOR 2、3、4、10 已修,其余仍然成立。

### 8.3 第 7 节交 Review Gate 的条目的去向(Review Gate 对阶段 C 的裁决)

| 第 7 节条目 | 裁决 | 本轮的处理 |
|---|---|---|
| IC-6 | 第 1 项 | 已处理:V1-I1 补裁决原句 |
| IC-19 | 第 1 项 | 已处理:V1-I23 补 IB-47 的相等核对 |
| IC-52 | 第 1 项 | 已处理:V1-I32 按代码改写(另见 IP-4、IP-5) |
| IC-36、IC-49 | 第 2 项 | 已处理:TEST details 的 D2 行记正确选项的序号;演练由字母分数与序号重算 D2 |
| IC-50 | 第 3 项 | 已处理:test-generate 带停止码的停止写出并提交第 10–12 步的实验记录 |
| IC-78 | 第 3 项 | 按现状:只留日志;RUNBOOK 第 3.8 节第 4 项写明由 Executor 报告 Owner |
| IC-74 | 第 4 项 | 已处理:V1-I33(ACCEPTED)与 PASS_EARLY_STOP(另见 IP-2、IP-18、IP-19) |
| IC-54 | 第 5 项 | 已处理:写标记之前在 CPU 上重算每个 checkpoint 的 `state_sha256` |
| IC-63 | 第 6 项 | 已处理:RUNBOOK 统一为“formal 开始之前” |
| IC-42 | 第 7 项 | 按现状,登记(8.0) |
| IC-34 | 裁决没有提到 | 仍为登记(V1-I26 随第 1 项接受,文字未改) |

### 8.4 合计

本节编号 25 条(IP-1 至 IP-25),另有按裁决第 7 项登记的 IC-42。

- **已处理 6 条**:IP-1、IP-4、IP-5、IP-6、IP-12、IP-16。
- **并入他条 2 条**:IP-24 并入 IP-13,IP-25 并入 IP-14。
- **登记未修 18 条**:IC-42,以及 IP-2(部分处理:标注已做,读法未定)、IP-3、IP-7、IP-8、IP-9、IP-10、IP-11、IP-13、IP-14、IP-15、IP-17、IP-18、IP-19、IP-20、IP-21、IP-22、IP-23。其中交 Review Gate:IP-2、IP-3、IP-18、IP-19(报告“待 Review Gate 决定”);MAJOR 0 条未修。

## 9. Implementation 阶段 D 的补丁(指令 `tasks/IMPL_D_OWNER_MESSAGE.md`;Review Gate 2026-12-02 的裁决)

本节写于阶段 D 的补丁;本节之前的内容未改动。依据:Owner 本轮指令(工作提交送两份审查各最多 2 轮;只修 BLOCKER 与实质性 MAJOR,其余登记)。工作提交 `bca5744b1b3ba08f9430aee39fbd50aacdb79272` 的树就是第 1 轮审查的暂存树 `fcd54380d458c996694a2fe3fc44205e7bb73230`;两份审查第 1 轮都是 PASS,没有 BLOCKER、没有 MAJOR,所以没有第 2 轮。来源记法:`D-CR1 m<n>` = `reviews/tree-fcd54380d458c996694a2fe3fc44205e7bb73230/code-reviewer_round1.md` 的第 n 条 MINOR(按出现顺序);`D-DA1 <n>` = 同目录 `data-auditor_round1.md`“登记的 MINOR 条目”第 n 条。

### 9.1 工作提交第 1 轮(暂存树 `fcd54380d458c996694a2fe3fc44205e7bb73230`;唯一一轮)

code-reviewer 第 1 轮 PASS(无 BLOCKER、无 MAJOR;10 个 MINOR);data-auditor 第 1 轮 PASS(演练 27,395 / 0 / 0;3 个 MINOR,都与 code-reviewer 的条目重合)。

| # | 来源 | 严重度 | 位置 | 问题(摘要;原文见来源) | 处理 |
|---|---|---|---|---|---|
| ID-1 | D-CR1 m1 | MINOR(协议一致性的文字;训练逐位不变) | `train.release_gradients`;RUNBOOK 第 5 节“评测的显存” | 协议 6.3 写评测“不改变参数、梯度、优化器状态与任何随机流”;剂量点评测之前梯度被置为 None(裁决第 3b 项明文允许,下一步在 backward 之前本来就 `zero_grad(set_to_none=True)`,训练逐位不变);RUNBOOK 复述 6.3 时漏了“梯度”,也没写出与裁决的关系 | 登记;报告写明(6.3 的“梯度”按裁决 3b 处理) |
| ID-2 | D-CR1 m2 | MINOR(显存余量;未验证) | `evaluate.next_token_logprobs`、`sequence_logprobs` 的 forward | 打分的 forward 没有传 `use_cache=False`,transformers 按 config 的 `use_cache=true` 建 KV cache;D2 最长一批 32 × 781 时约 5.34 GiB,与 14.15 GiB 的 logits 同时存在 | 登记(裁决未要求;改动须像 3d 一样逐位核对;预检的 0.80 实测会覆盖);报告“重跑时仍可能显存不足的地方” |
| ID-3 | D-CR1 m3 | MINOR(文档) | RUNBOOK 第 5 节“评测的显存” | “修改后 D2 一批只需模型输出的 logits(约 14.15 GiB)与每样本一行的 log_softmax”低估:forward 期间另有 KV cache 约 5.34 GiB 与 hidden,约 19.7 GiB | 登记;报告给出更正的数 |
| ID-4 | D-CR1 m4 | MINOR(停止的记录方式) | `pipeline.preflight_probe`、`step2` | 预检的训练中评测若真的 OOM,按崩溃处理(不写预检记录,实验记录 NOT_TESTED、停止码与状态为 None),而不是 BLOCKED 的记录;F 已超界时仍继续跑 L、A | 登记(两种路径都在第 2 步、任何正式训练之前停下) |
| ID-5 | D-CR1 m5;D-DA1 1 | MINOR | `compute.preflight_memory_check` | CUDA 上若某个窗口缺失,`measured` 为 False,静默不判定;正式路径上走不到(没有调用 probe 时 step2 先抛 IndexError) | 登记 |
| ID-6 | D-CR1 m6;D-DA1 2 | MINOR(TEST 隔离的边缘情况;防范对象之外;实际走不到) | `evaluate.d2_context`、`_sliced`;`pipeline.test_load_precheck` | 前置核对对 TEST 行做与评测相同的分词检查;若某道 TEST 题未通过边界检查,`Halted` / `ImplementationFail` 的消息含题面前 60 个字符,与“只打印计数”不符;上下文都以固定的 `</think>\n\nThe answer is` 结尾,DEV 800/800 通过 | 登记 |
| ID-7 | D-CR1 m7 | MINOR(防范对象之外) | `pipeline.test_evaluate` | 前置核对(无停止码、不写记录)排在 ST7 事前判断、ST9、ST10(带停止码、写记录)之前;同时成立时只留下没有记录的 BLOCKED;与 checkpoint 核对同一模式 | 登记 |
| ID-8 | D-CR1 m8 | MINOR(涉及 ST7 / ST11 的读法;无代码缺陷) | RUNBOOK 开头“作废的一次运行与重跑” | 重跑的 ST7、ST11 只计重跑自己的 `gpu_clock.json`(作废运行的 2,270 秒不计),由裁决第 6 项“新的 `<work>`”推出,裁决原文没写;若计入,E ≈ 7.70 + 0.63 = 8.33 小时 > 7.875 小时 | 登记;交 Review Gate 确认(报告“待 Review Gate 决定”第 1 项) |
| ID-9 | D-CR1 m9 | MINOR(可读性) | `train.py` 两处 `torch.cuda.empty_cache()` | 与 `evaluate.release_device_cache` 重复(train 不能 import evaluate) | 登记 |
| ID-10 | D-CR1 m10;D-DA1 3 | MINOR(附加核对;未验证) | `tests/test_evaluate.py` | 3d 的逐位相等只在 CPU 上验证(裁决的要求);GPU 上依赖 log_softmax 末维每行独立与行的对齐 | 登记;建议重跑后若设备同为 A100 80GB PCIe,把重跑 `n_dev_record.json` 的 D2 字母分数与作废运行的逐位对照,只作报告 |

### 9.2 合计

本节编号 10 条(ID-1 至 ID-10;data-auditor 的 3 条与 code-reviewer 的条目重合,已并入 ID-5、ID-6、ID-10)。

- **已处理 0 条**(两份审查第 1 轮都是 PASS,没有 BLOCKER 与 MAJOR;工作提交即审查树,之后没有改动)。
- **登记未修 10 条**:ID-1 至 ID-10;其中交 Review Gate:ID-8(报告“待 Review Gate 决定”);MAJOR 0 条未修。
