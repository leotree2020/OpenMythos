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
