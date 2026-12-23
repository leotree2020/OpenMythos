# E1-V1B 协议撰写:登记不修的项

- 依据:Task Order V1.0 第五部分第 2 项(`tasks/E1V1B_PROTOCOL_TASK_ORDER_V1.md`):只修影响数据、指标、门槛或可复现性的问题(BLOCKER 与实质性 MAJOR),其余登记在本文件。
- 来源记法:`R1-CR M<n>` / `R1-CR m<n>` = `reviews/tree-15a3ed20a498/code-reviewer_r1.md` 中第 n 个 MAJOR / MINOR(按出现顺序);`R1-DA <x>` = 同目录 `data-auditor_r1.md` 的对应项目;`R2-…` 同理指第 2 轮。
- 路径相对于 `metrix/e1-v1b/`。

## 1. 第 1 轮(暂存树 `15a3ed20a498a3a086315547a836dc5bff70beb2`,草案提交 `ef10465`)

code-reviewer:PASS(0 BLOCKER、5 MAJOR、17 MINOR);data-auditor:PASS(只作参考,`metrix/CLAUDE.md` 第 10 节),1 个 MINOR 与 3 条说明。

### 1.1 已在修订提交中修正的 MAJOR

| # | 来源 | 问题(摘要;原文见来源) | 修正 |
|---|---|---|---|
| F1 | R1-CR M1 | 路径约定作用于沿用的 v1 条文,使其中指向 v1 证据的相对路径落到不存在的文件;节号规则使 v1 第 7.2 节的“第 15 节第 2 项”(D2 = MMLU)指向本版第 15 节 | 文件头的路径约定改为:沿用条文中指本版记录的路径相对 `metrix/e1-v1b/`,指 v1 冻结提交中已有文件的路径相对 `metrix/e1-v1/`;记号一栏加一条例外:沿用条文对 v1 第 15、17 节的引用指 v1 的这两节 |
| F2 | R1-CR M2 | 第 10 节第 2 步引用了协议中没有定义的“当场 DEV 评测”(来自 v1 实现阶段的解释 V1-I34);V1-I35 是否适用没有写明 | 第 2 步写明预检含训练循环内的完整 DEV 评测与 0.80 显存判定(同 V1-I34);第 11 步写明 TEST 评测前的显存前置核对(同 V1-I35);R 表第 10 节一行注明 |
| F3 | R1-CR M3 | “同一台机器”与沿用的 ST9(换机从第 2 步重启)冲突;“首次记录”未定义;主机名判定可能误判 BLOCKED | 第 1 步:设备全名与主机名都等于试跑记录才算同一台机器,不同则先在当前机器上重做第 T 步(不判 BLOCKED);首次记录 = 第 1 步写入 `results/step1_record.json` 的设备全名;ST9 改写(换机时先重做第 T 步再从第 1 步开始);试跑上限改为每次 0.5 小时;ST20 去掉“设备全名、主机名不同”一条;TARGET_SPACE 同步。主机名作为机器标识是否足够,交 Review Gate(第 3 节) |
| F4 | R1-CR M4 | F@d0 的 3 次单独训练是派生改动,R 表没有单列 | R 表新增一行:由第 1 项与第 2d 项派生,训练次数 21 → 26,请 Review Gate 确认 |
| F5 | R1-CR M5(含 m15) | 报告清单漏掉 PPL_degradation%;Gate D 一项漏 G-D5 pairs 与 per-unit values;d0_damage 漏 per seed and seed-average | `TARGET_SPACE.json: reported_values` 按 v1 清单逐项补齐(runs 一项加 PPL_degradation%;Gate D 一项用 v1 原文;d0_damage 单列为一项;预检与 ST10 两项加 V1-I34、V1-I35 的值) |

### 1.2 登记不修

| # | 来源 | 位置 | 问题(摘要;原文见来源) | 处理 |
|---|---|---|---|---|
| B1-1 | R1-CR m1 | 协议第 R 节 | 修订总表不完整:第 8 节追加的一句、第 7.2 与 7.6 节的括注、第 9.1 节“F”的读法、第 13 节 ST3 的说明、第 0 节 B1/B3 范围的说明、第 6.8 节第 4 条(V1-I17)、第 6.4 节第 8 条、第 6.9 节候选的先后;另 Task Order 第 2f 项要求第 8 节给出完整条文,草案只替换括注 | 登记;这些说明在 `reports/AUTHORING_REPORT.md` 的改动清单中逐条列出 |
| B1-2 | R1-CR m2 | 协议第 9.1 节 G0.9 | G0.9 由“只报告”改为“不适用”,删除了一个 v1 要报告的值(派生改动) | 登记,交 Review Gate |
| B1-3 | R1-CR m3 | 协议第 10 节第 T 步、ST20;`TARGET_SPACE.json: gpu_trial.blocked_if` | ST20 比 Task Order 第 7 项多出“重载后 `state_sha256` 不同”“试跑数据哈希不等”,没有标为派生;TARGET_SPACE 漏“设备全名、主机名不同”一条 | 后一半随 F3 消失(该条件已不属于 ST20);前一半登记 |
| B1-4 | R1-CR m4 | 协议第 14 节 | 与 V1-I33 有两处出入:FAIL 情形多写了“提交或推送失败”;没写实验记录须写明停止所在步骤与 records_written | 登记,交 Review Gate |
| B1-5 | R1-CR m5 | 协议第 14 节情形 (b)、第 10 节第 9 步 | Owner 批准生成 TEST 但不批准评测时运行在第 10 步结束;拒绝决定的入库位置(v1 第 16 节只规定批准);Owner 不批准 TEST 时的最终状态没有定义 | 登记,交 Review Gate(最终状态超出 9 项) |
| B1-6 | R1-CR m6 | 协议文件头“记号” | 沿用的 v1 条文中的“Task Order 第 x 节”指 v1 的 Task Order,记号一栏没有区分 | 登记 |
| B1-7 | R1-CR m7 | 协议第 V 节 | “只有这四处”不准确:第 6.3 节 F@d0 的理由与第 12 节的情景估算也用到 v1 的 DEV 曲线 | 登记 |
| B1-8 | R1-CR m8 | 协议第 12 节 | 说 runs 中的实测与常数“一致”过头(当场评测均值 122.3 秒比 t_ev 高 7.6%;保存 16.5 秒比 21.04 秒低 22%;L 每步高约 6%) | 登记 |
| B1-9 | R1-CR m9 | 协议第 12 节;`reports/authoring/compute_estimate_v1b.py` | 249 GB 按 11 个 L 适配器计算(含试跑的 2 个),正文与打印文字写 9 个 | 登记 |
| B1-10 | R1-CR m10;R1-DA A | `audit/v1_curves_selfcheck.py`;协议第 V 节 | A 的最大上升量 133/480 有两个并列区间(种子 202 第 3→4 遍、种子 303 第 2→3 遍),只列了前者 | 登记(数值不变) |
| B1-11 | R1-CR m11 | `reports/authoring/v1_quote_check.py` | 未用的 import(re、sys);多条语句挤在一行;比对的是 v1 工作区文件而不是冻结提交下的 blob | 登记(data-auditor 以冻结提交的字节独立复核为 20/20 OK,`audit/da_r1_quotes_stdout.txt`) |
| B1-12 | R1-CR m12 | `reports/authoring/compute_estimate_v1b.py` | 变量 m 被复用;steps_f 含 F 与 A;open().read() 未关闭 | 登记 |
| B1-13 | R1-CR m13 | `reports/authoring/copied_json_sha256.txt` | 只列哈希值,没有给出产生它们的命令 | 登记(data-auditor 用 `git cat-file` 独立复算一致,`audit/da_r1_sha256_stdout.txt`) |
| B1-14 | R1-CR m14 | `TARGET_SPACE.json: controls.Z0.expectation` | 引用已被取代、不受 ST12(2) 保护的 `DOSE_SPACE.json` | 登记(条文以协议第 7.5 节 G-D1 为准,第 0 节“本文件与 TARGET_SPACE.json 不一致时以本文件为准”) |
| B1-15 | R1-CR m16 | 协议第 6.9 节;`TARGET_SPACE.json: l_selection.rule` | Task Order 第 3c 项“到 S_max 之前”读作含第 480 步的检查,属于解释 | 登记,交 Review Gate |
| B1-16 | R1-CR m17 | 协议第 10 节第 T 步 | 试跑只重载 F 走 TEST 路径,L 的“适配器 + base”重载从未在 TEST 之前执行;DEV 每条 fact 2 问、TEST 3 问,若 TEST 代码写死结构,试跑会误判(未验证) | 登记 |
| B1-17 | R1-DA B(说明) | 协议第 V 节第 2 项 | A 种子 303 在 v1 中恰在第 16 遍(第 480 步 = S_max)第一次达到 0.90,也处在边界上;草案只列了种子 101 | 登记(数值不变;交 Review Gate 知悉) |
| B1-18 | R1-DA 范围说明 | data-auditor 定义第 1–4 项 | 第 1 轮没有重跑候选可行性、L3–L8、字符串层面的 L5、含 TEST 的 split 互斥(需要生成的数据文件;三个 manifest 与 v1 冻结版逐字节相同) | 登记,交 Review Gate 知悉 |

R1-CR m15(Gate D 与 d0_damage 漏项)随 F5 修正,不计入登记。R1-DA D 的补充(L 种子 101 第 11 遍的 Acq 恰等于 N)只是说明,草案写“低于”按严格小于计为 2 个,无需改动,不计入登记。

第 1 轮登记未修:18 条(B1-1 至 B1-18)。

## 2. 第 2 轮(暂存树 `2ceb37be1ae0b31dcc114ec708ecc6c6bc551956`,修订提交 `c9695cb`)

本节写于报告提交;第 2 轮之后没有修改任何交付物(协议、`TARGET_SPACE.json`、三个复制的 JSON 与 `reports/authoring/` 的脚本和输出;`c9695cb` 中这些文件与暂存树 `2ceb37be` 逐 blob 相同,`reports/pushes/final_checks.txt`)。本文件第 1 节保持第 2 轮审查时的原样(其中 F1 的“v1 第 7.2 节”是误记,见 B2-3)。

code-reviewer:PASS(0 BLOCKER、1 MAJOR、13 MINOR);data-auditor:**BLOCK**(只作参考,`metrix/CLAUDE.md` 第 10 节;来自 C 项一处)。按 Task Order 第五部分第 4 项:第 2 轮之后仍有 BLOCKER → 停止修改,原样报告,交 Review Gate。因此第 2 轮的各项全部只登记,不修。来源记法:`R2-CR M1`、`R2-CR m<n>` = `reviews/tree-2ceb37be1ae0/code-reviewer_r2.md` 中的 MAJOR 与第 n 个 MINOR;`R2-DA <x>` = 同目录 `data-auditor_r2.md` 的项目。

| # | 来源 | 位置 | 问题(摘要;原文见来源) | 处理 |
|---|---|---|---|---|
| B2-1 | **R2-DA C(BLOCK)** | `TARGET_SPACE.json: reported_values`(runs 一项)、`compute_matching.recorded` | v1 清单对每次训练都报 compute accounting;本版只写 “at every check and s_t”,F@d0、S、Y、Z0、P+ 训练结束时的算力记录不在清单上(协议第 11 节仍要求记录);这句在第 1 轮的树中已存在 | **未修,交 Review Gate**。data-auditor 给出的改法:改为 “compute accounting at every check, every s_t and at the end of F@d0, S, Y, Z0, P+”,`compute_matching.recorded` 同步 |
| B2-2 | **R2-CR M1(MAJOR)** | 协议第 10 节第 T 步与第 1 步、ST9、第 12 节;`TARGET_SPACE.json: gpu_trial` | F3 把试跑上限改为“每次 0.5 小时,重做的试跑各自计”,重做次数没有上限,H 之外的 GPU 总时间没有数值上限,偏离 Task Order 第 7 项的“上限 0.5 小时”(GPU 预算是 Owner 的事项);第 12 节第 366 行仍写“上限 0.5 小时(ST20)”,与“每次”不一致 | **未修,交 Review Gate 与 Owner**。审查给出的改法:所有试跑合计 0.5 小时,或限定重做次数,或每次重做须 Owner 批准入库 |
| B2-3 | R2-CR m1、m2 | 协议文件头“记号”;本文件 F1 | 例外条款的例子位置应为 v1 第 7.1 节(D2“数据集”一条),不是第 7.2 节;本文件 F1 同样误记 | 登记(例外条款本身是通用规则,不影响执行) |
| B2-4 | R2-CR m3 | `TARGET_SPACE.json: reported_values`(ST10 一项);协议第 10 节第 11 步 | V1-I35 前置核对的数值列在第 10 步的 `st10_record.json`,但核对在第 11 步;field 一栏没有对应字段;V1-I35 核对不通过时不写记录 | 登记 |
| B2-5 | R2-CR m4 | 协议第 10 节第 2、11 步,第 9.6、14 节 | V1-I34、V1-I35 的停止是不带停止码的 BLOCKED,按第 14 节(同 V1-I33)终止前核对只能判 FAIL;试跑的同类判定(ST20)有停止码,处理不对称 | 登记,交 Review Gate(与 V1-I33、V1-I34 原文一致) |
| B2-6 | R2-CR m5;R2-DA D(说明) | 协议第 10 节第 2 步 | 写“与 V1-I34 相同”,但预检评测走 s_t 的代码路径(含保存)、第 20 步与评测之间多了一次学习量检查、V1-I34 的两个峰值计数窗口没有写出,检查归入哪个窗口没有写明 | 登记 |
| B2-7 | R2-CR m6;R2-DA D(说明) | 协议第 6.8、10、14 节 | 引用 V1-I17、V1-I33、V1-I34、V1-I35 时只给文件路径,没有固定提交或哈希,`interpretations.py` 不在 ST12(2) 的比对范围内;草案只写“相同”,没有复述原文细节(“the larger of the two windows”“(exact)”“TEST does not count as begun”等) | 登记,交 Review Gate |
| B2-8 | R2-CR m7 | 协议第 R 节第 10 节一行;本文件第 3 节 | 写入 V1-I34、V1-I35 不属于 9 项(v1 中作用范围为“E1-V1 until its end”);R 表没有标为 9 项之外沿用 v1 的解释,也没有列入交 Review Gate 确认的事项 | 登记;列入第 3 节 |
| B2-9 | R2-CR m8 | 协议第 R 节 F@d0 一行 | “训练次数 21 → 26”中只有 3 次来自 F@d0,另 2 次是 L 选择(第 3 项) | 登记 |
| B2-10 | R2-CR m9 | 协议第 13 节 ST9 的替换句 | 新写的条文仍写“本次 E1-V1”,按记号一栏的规则(只适用于沿用条文)字面上指 v1 | 登记 |
| B2-11 | R2-CR m10 | 协议第 0、10、12 节,ST9 | 主机名只在第 1 步与 ST9 换机时核对;之后设备全名相同、主机名不同(例如容器重启)时没有任何核对 | 登记,交 Review Gate |
| B2-12 | R2-CR m11 | 协议第 10 节第 T 步、ST9;`TARGET_SPACE.json` | 允许重做试跑后,多次试跑的记录文件名固定,没有规定如何存放、如何标识“最近一次通过的试跑记录” | 登记 |
| B2-13 | R2-CR m12 | 本文件 B1-1 | B1-1 依据的 `reports/AUTHORING_REPORT.md` 在被审查的树中不存在 | 该文件在报告提交中补齐(第 5 节为改动清单);R 表本身未改 |
| B2-14 | R2-CR m13 | 本文件 B1-11 | B1-11 的理由引 data-auditor 第 1 轮的 20/20,本轮原句增加到 21 条 | data-auditor 第 2 轮以冻结提交的字节复核 21/21 OK(`audit/da_r2_b_quotes_stdout.txt`);登记 |
| B2-15 | R2-DA C(措辞收窄) | `TARGET_SPACE.json: reported_values`(预检一项) | v1 的 “peak memory” 不带限定;本版只点名训练中 DEV 评测的峰值与 0.80 判定,“加载 + 20 步”的窗口只通过 V1-I34 原文间接包含 | 登记 |
| B2-16 | R2-DA C(泛化) | `TARGET_SPACE.json: reported_values`(N 与选择冻结记录两项) | “D1-all / D1-diff / D1-same levels” 写为 “D1 levels”;“G-D5 Spearman correlation” 写为 “G-D5”(含义上覆盖) | 登记 |
| B2-17 | R2-DA D(说明) | 协议第 10 节第 2 步 | 第 2 步多做的学习量检查的显存归入 V1-I34 的哪个窗口没有写明(与 B2-6 同一处) | 登记 |
| B2-18 | R2-DA A–E(范围) | — | 第 2 轮的 A、B、D、E 四项与草案和 Executor 一致;data-auditor 定义第 1–4 项中需要生成数据文件的检查本轮仍未重跑(同 B1-18) | 登记,交 Review Gate 知悉 |

第 2 轮登记未修:18 条(B2-1 至 B2-18;其中 data-auditor 的 BLOCK 1 条、code-reviewer 的 MAJOR 1 条)。

## 2a. 合计

登记未修 36 条(第 1 轮 18 条,第 2 轮 18 条)。其中仍开着的:data-auditor 第 2 轮的 BLOCK(B2-1)与 code-reviewer 第 2 轮的 MAJOR(B2-2),都交 Review Gate。

## 3. 交 Review Gate 决定或确认的事项

- data-auditor 的写入目录:其定义只列 `metrix/e1-pilot/audit/` 与 `metrix/e1-v1/audit/`;本阶段由调用文字指定为 `metrix/e1-v1b/audit/`(沿用 v1 撰写阶段经 Review Gate 接受的做法 V1-22;两个 agent 定义没有修改)。
- F4(F@d0 的单独训练,派生改动)、B1-2(G0.9 不适用)、B1-4、B1-5、B1-15、B1-17、B1-18。
- 第 2 轮:B2-1(data-auditor 的 BLOCK,未修)、B2-2(试跑上限偏离 Task Order 第 7 项,未修;需 Owner 决定数值)、B2-5、B2-7、B2-8(在本版沿用 v1 的解释 V1-I34、V1-I35,属 9 项之外)、B2-11、B2-18。
- F3 中以“设备全名 + 主机名”判定同一台机器;云容器重启后主机名可能改变,此时按第 10 节第 1 步重做试跑(每次上限 0.5 小时)。
- 第 12 节的耗时常数来自 `NVIDIA A100-SXM4-80GB`;若租用 PCIe 版,实际耗时可能更长,正式运行以预检实测值代入 ST11。

## 4. 修订 1(Review Gate 第 1 次修订要求;暂存树 `1154ce89a3b6118c9f118ad4302d08a1894be167`,修订提交 `31bee3f`)

本节写于修订 1 的报告提交;第 1–3 节保持原样。依据:`tasks/E1V1B_REVIEW_GATE_REVISION_1.md` 第二部分第 2 条(只修 BLOCKER 与实质性 MAJOR,其余登记)与第一部分第 10 项(其余登记的 MINOR 不修)。来源记法:`Rev1-CR m<n>` = `reviews/tree-1154ce89a3b6/code-reviewer_rev1_r1.md` 中第 n 个 MINOR(按出现顺序);`Rev1-DA G<n>` = 同目录 `data-auditor_rev1_r1.md` 第 B 部分的 G<n>。

### 4.1 修订前登记的项

| # | 处理 |
|---|---|
| B2-1 | 由修订 1 第 8 项修正(`TARGET_SPACE.json: reported_values` 与 `compute_matching.recorded`);data-auditor 第 D3 项核对通过 |
| B2-2 | 由修订 1 第 9 项修正(每次 0.5 小时;同一台机器上只做一次;换机重做须 Owner 批准 `gpu_trial_redo`) |
| B1-2 | 修订 1 第 10 项:E6(含 G0.9 不适用)接受;条文未改 |
| B1-15 | 修订 1 第 10 项:S_max 读作包含该步的检查,接受(S_max 现为 240 步);条文未改 |
| 第 3 节的其它事项 | 第 10 项:F4(E6)接受;以主机名判定同一台机器(E11)接受;沿用 V1-I34、V1-I35(E10,B2-8 的实质)接受;data-auditor 的写入目录按 V1-22 接受;SXM4 的说明保留。其余登记的条目(含 B2-8 中 R 表未标注的部分、B2-11、B2-12)按第 10 项不修,继续登记 |

### 4.2 修订 1 第 1 轮登记

code-reviewer:PASS(0 BLOCKER、0 MAJOR、13 MINOR);data-auditor:PASS(只作参考,`metrix/CLAUDE.md` 第 10 节;3 处 MINOR 措辞 G1–G3,3 条说明 G4–G6)。没有 BLOCKER 或 MAJOR,因此没有修改,没有第 2 轮。

| # | 来源 | 位置 | 问题(摘要;原文见来源) | 处理 |
|---|---|---|---|---|
| C1-1 | Rev1-CR m1;Rev1-DA G3 | 协议第 14 节“提前结束”末句 | 情形已扩为 (a)(b)(c) 三种,末句仍写“不属于以上两种情形,结论为 FAIL” | 登记(同段“这三种情形下”与“下一条的三种情形”已改,含义唯一) |
| C1-2 | Rev1-CR m2 | 协议第 10 节第 a 款;第 T 步 | 第 a 款把段 T 列为“正式运行”的一段,第 T 步写“不属于正式运行”(第 a 款照搬修订要求第 11a 项) | 登记 |
| C1-3 | Rev1-CR m3 | 协议第 12、15 节;`TARGET_SPACE.json: gpu`;`reports/authoring/compute_estimate_v1b.py` | “t_chk ≤ 25.37 秒时 ST11 不触发”向上舍入,方向不安全;精确上限约 25.367 秒,t_chk = 25.37 秒时 E ≈ 9.1883 小时 > 9.1875 小时 | 登记;报告第 4.3 节写明精确值;只影响规划说明,不影响 ST11 公式 |
| C1-4 | Rev1-CR m4 | 协议第 12 节预期值;`TARGET_SPACE.json: gpu.expected_hours_reference`;估算脚本 | 预期值的两种 L 情形与本版规则不自洽:“L 只有粗检”必然使 L 为 EXCLUDED,段 6 不运行;主实验 L 第一个种子 NEVER 时其余为 NOT_RUN | 登记;只供参考,不进门槛;报告第 4.4 节说明 |
| C1-5 | Rev1-CR m5 | 协议第 6.3 节“共 9 次”;`TARGET_SPACE.json: seeds.use` | 没有注明方法内提前结束时有 NOT_RUN 的种子(第 11 节与 `counts` 已注明“都是上限”) | 登记 |
| C1-6 | Rev1-CR m6 | 沿用的 v1 第 9.7 节第 4 条;第 13 节 ST21、ST22 | 第 9.7 节没有指向 ST21、ST22;两行 ST 已写“由本行规定”,不矛盾 | 登记 |
| C1-7 | Rev1-CR m7 | 协议第 10 节第 a 款末句;`TARGET_SPACE.json: segments` | “每种方法内按种子 101、202、303 的顺序”是 Executor 的补充(第 11a 项只给段 4 写了种子顺序);判定 NOT_RUN 需要 | 登记,交 Review Gate 确认 |
| C1-8 | Rev1-CR m8 | 协议第 R 节 | “文件头、路径约定”一行没有登记修订 1 对“记号”的改动;F@d0 派生一行仍写“请 Review Gate 确认”(第 10 项已接受,第 17 节已记录);9.4 一行排在 9.3 之前 | 登记(第 10 项:不改条文) |
| C1-9 | Rev1-CR m9 | 协议第 V 节第 6 项与“确定性”一段 | 余量按 30 步区间的平均速率论证;按同一批记录,F 种子 101、202 若第 105 步仍 < 0.50,会在第 120 步的粗检同时转入细检并越过 0.70,a_120 − 0.70 为 0.0333 与 0.0479(后者离 OVERSHOOT 只差 2/480);若确定性成立两值事先已知且 ≤ 0.05,且只涉及次要的 0.70 | 登记;可写入第 6 项的局限 |
| C1-10 | Rev1-CR m10 | `reports/revision1/rev1_target_edits.py`;`reports/REVISION_1_CHANGES.md` | 编辑标签:`counts.total_training_runs` 的注(提前结束时更少)标为第 7 项,应为第 11 项;编辑 15(R 表 F@d0 一行)标为第 1 项,没有计入“只是修订记录” | 登记 |
| C1-11 | Rev1-CR m11 | `reports/revision1/make_rev1_changes.py` | 0.90 扫描只查字面 “0.90”;逐字节比对失败时也先写出 `REVISION_1_CHANGES.md` | 登记(两位审查者另用更宽的检索核对,见报告第 3.1 节) |
| C1-12 | Rev1-CR m12 | `reports/authoring/compute_estimate_v1b.py` | `pfv = pf` 多余的别名;各段计数与 `counts` 重复(有断言兜底);`sw_hi` 为第一个剂量点时 `max()` 对空序列报错(本数据不触发) | 登记 |
| C1-13 | Rev1-DA G1 | 协议第 9.6 节 NOT_REACHED;第 6.8 节第 2 条 | ST21 时 A、L 都不运行;第 14 节 (iii) 与第 6.4 节第 5 条已能判定(NOT_RUN、NOT_REACHED),但第 9.6 节的列举与第 6.8 节第 2 条只为第 10 节第 c 款定义了 NOT_RUN,没有点名 ST21 | 登记 |
| C1-14 | Rev1-DA G2 | 协议第 14 节“提前结束”情形 (c) | 写“有种子记为 NOT_RUN”;触发的是第 303 号种子且没有停止码时没有 NOT_RUN 的种子,字面上既不是 PASS 也不是 PASS_EARLY_STOP;第 10 节第 g 款、第 13 节说明段与 `TARGET_SPACE.json: segments.termination_check` 把所有方法内提前结束归入 PASS_EARLY_STOP,结论唯一 | 登记 |

不计入登记的:Rev1-CR m13(差异超过 10% 须在报告中写明原因)在 `reports/REVISION_1_REPORT.md` 第 4.4 节落实;code-reviewer 标为“未验证”的一点(比对的是工作区)由 `reports/pushes/final_checks_rev1.txt`(提交前工作区与暂存区逐 blob 相同)与 data-auditor 第 (b3) 项的独立应用核对处理;data-auditor 的说明 G4(ST22 时 F 仍可比较,第 6.8 节第 6 条“此时 TEST 清单为空”优先)、G5(第 240 步之前中断不算 NEVER,由其它停止码处理)、G6(一次检查同时越过 0.70 与 0.80 时 0.70 必为 OVERSHOOT,与第 6.4 节一致)、20.13 秒一行按未取整的 20.1344 秒计算(两位小数相同)、`'%.4f'` 对恰为 5 的第 5 位小数的显示(10 个值,文档内一致),都只是说明,不需改动。

修订 1 第 1 轮登记未修:14 条(C1-1 至 C1-14)。

### 4.3 合计

修订前登记 36 条;其中 B2-1、B2-2 由修订 1 修正,B1-2、B1-15 经修订 1 第 10 项的裁决接受;余 32 条按第 10 项不修。加修订 1 第 1 轮的 14 条,**仍登记未修 46 条**。交 Review Gate 确认的:C1-7;报告第 8 节所列各事项。

## 5. 修订 2 与冻结(Owner 消息 `tasks/E1V1B_REVISION_2_AND_FREEZE_OWNER_MESSAGE.md`;暂存树 `939580450907214d3410f4102ea0b4aedae53ab2`,冻结提交 `cad9de8e594c400083cabffcd99830c94b81f486`)

本节写于修订 2 的报告提交(冻结之后);第 1–4 节保持原样。依据:同一记录第二部分(只修 BLOCKER 与实质性 MAJOR,其余登记)。来源记法:`Rev2-CR m<n>` = `reviews/tree-939580450907/code-reviewer_rev2_r1.md` 第一部分中第 n 条发现(按出现顺序,全部为 MINOR);`Rev2-DA R2-1` = 同目录 `data-auditor_rev2_r1.md` 第 B 部分的 MINOR R2-1。

### 5.1 修订前登记的项

| # | 处理 |
|---|---|
| C1-1 | 由修订 2 第 4a 项修正(第 14 节末句“以上三种情形”) |
| C1-2 | 由修订 2 第 4d 项修正(第 10 节第 a 款:段 T 在正式运行之前,不属于正式运行;段 1 至段 7 属于正式运行) |
| C1-3 | 由修订 2 第 2 项修正(删去“≤ 25.37 秒”;H = 12 小时下 E 等于界限的 t_chk 精确值与向下舍入到 0.01 秒的 30.99 秒;H = 10.5 小时的值记为 25.3667 / 25.36 秒) |
| C1-7 | 修订 2 第 3 项:段 5、段 6 按种子 101、202、303 的顺序,确认;条文不改,第 17 节记一行 |
| C1-13 | 由修订 2 第 4c 项修正(第 6.8 节第 2 条与第 9.6 节写明 ST21 时未运行的 A、L 种子为 NOT_RUN) |
| C1-14 | 由修订 2 第 4b 项修正(第 14 节情形 (c):有种子为 NOT_REACHED 或 NOT_RUN) |

其余修订前登记的 40 条不在修订 2 的 5 项之内,继续登记。

### 5.2 修订 2 第 1 轮登记

code-reviewer:PASS(0 BLOCKER、0 MAJOR、15 MINOR);data-auditor:PASS(只作参考,`metrix/CLAUDE.md` 第 10 节;0 BLOCKER、0 MAJOR、1 MINOR)。没有 BLOCKER 或 MAJOR,因此没有修改,没有第 2 轮;冻结提交即审查过的树加审查记录。冻结之后协议文件与四个 JSON 不得再改,下表各项只能在新版本中处理。

| # | 来源 | 位置 | 问题(摘要;原文见来源) | 处理 |
|---|---|---|---|---|
| D2-1 | Rev2-CR m1 | 协议第 6.8 节第 4、6 条;第 13 节 ST21、ST22 | 更正第 1 项后,ST21 或 ST22 触发时可能有方法在 t = 0.70 可比较(例:F 的种子 303 在 0.80 NOT_REACHED 触发 ST21,F 在 0.70 三个种子都 REACHED);第 6.8 节第 6 条“此时 TEST 清单为空”优先,0.70 的次要比较不在 TEST 上产出;第 4 条与第 6 条的张力在修订 1 已存在(ST22 时 F 可比较) | 登记,提请 Review Gate 知悉 |
| D2-2 | Rev2-CR m2(与 D2-16 同一问题) | 协议第 14 节“提前结束”(iii);`TARGET_SPACE.json: segments.termination_check` | “未运行的主实验种子逐条列为 NOT_RUN”按字面会把 L 为 EXCLUDED 时 L 的种子也列为 NOT_RUN,ST7 等中途停止时没有“触发的种子”可写;第 4c 项写明 L 为 EXCLUDED 时 L 的种子仍为 EXCLUDED,冲突更显;没有判定依赖这一标签 | 登记;实现时把 (iii) 读作“第 6.8 节第 2 条记为 NOT_RUN 的种子” |
| D2-3 | Rev2-CR m3 | 协议第 6.8 节第 2 条 | “ST21 时另记停止码 ST21”不在第 4c 项原文中,是新增的逐种子记录字段;与第 6.8 节第 6 条已要求记录的停止码重复,无害 | 登记 |
| D2-4 | Rev2-CR m4 | `TARGET_SPACE.json: segments.formal_run` | “segments 1 to 7”可读成穷举,第 10–13 步(TEST、实验记录、终止前核对)不属于“正式运行”;协议只写第 4d 项原话;第 10 节“算力边界”与 ST9 已约束第 2–11 步的设备 | 登记 |
| D2-5 | Rev2-CR m5 | 协议第 12 节“H 的确定”;`TARGET_SPACE.json: gpu.st11_t_chk_at_bound` | 精确值 41612264124221673 / 1342400000000000 秒依赖“G 取 v1 的 G 加预检中 3 次检查”(按 839 个 t_chk 计),该约定写在第 12 节另一条,不在“H 的确定”中;照字面用 v1 的 G 与 836·t_chk 约得 31.11 秒 | 登记;新版本可在“H 的确定”中复述该约定 |
| D2-6 | Rev2-CR m6 | 协议第 12 节估算表;第 15 节 | 25 秒一行的“10.5 小时”仍加粗;E 值四舍五入(7.97、10.27 向上进);是点估计,不是给 t_chk 的界限,修订 1 以来未改,不在第 2 项要求删除的范围 | 登记,不改 |
| D2-7 | Rev2-CR m7 | `TARGET_SPACE.json: gpu` | `gpu_hours_limit_suggested: 10.5`、`gpu_hours_limit_rule`、`gpu_hours_limit_alternative`(已标为记录)与 `gpu_hours_limit: 12` 并列,实现时有读错键的风险 | 登记;实现只读 `gpu_hours_limit` |
| D2-8 | Rev2-CR m8 | 协议文件头“记号”;第 R 节标题 | 正文新出现“修订 2 第 n 项”,但“记号”与第 R 节标题只定义了“项”与“修订 1 第 n 项”;出处可由第 17 节各行引用的记录文件查到 | 登记(第 R 节不改,理由见第 17 节) |
| D2-9 | Rev2-CR m9 | `reports/authoring/compute_estimate_v1b.py` 第 48 行 | 注释“pending field, unchanged by revision 1”已过时 | 登记 |
| D2-10 | Rev2-CR m10 | `reports/authoring/compute_estimate_v1b.py` OWNER H 部分 | 常数重复且写法不一(`Fraction("1.26")`、`Fraction("0.53")`;0.875 三种写法;`30.0`);第 294 行的断言部分兜底 | 登记 |
| D2-11 | Rev2-CR m11 | `reports/authoring/compute_estimate_v1b.py` | lambda 赋给名字 `q`;`Fraction(H).limit_denominator(2)` 多余;变量名 `tc_105` 把 10.5 写死 | 登记 |
| D2-12 | Rev2-CR m12 | `reports/revision2/rev2_protocol_edits.py`、`rev2_target_edits.py` | `edits(base)` 的参数 `base` 未使用;`apply` 在两个模块中重复 | 登记 |
| D2-13 | Rev2-CR m13 | `reports/revision2/make_rev2_changes.py` | docstring 写“逐字节”,实际以文本模式(UTF-8、通用换行)读入后比较;打印的 sha256 来自重新编码的文本;不带 `--apply` 时仍写 `REVISION_2_CHANGES.md` | 登记;两个文件不含 CR(冻结提交下 `git cat-file blob … | tr -cd '\r' | wc -c` 均为 0,见报告),打印的 sha256 等于 `git cat-file` 的字节哈希(data-auditor 第 C 部分) |
| D2-14 | Rev2-CR m14 | `reports/revision2/make_rev2_changes.py` | 两处后备分支不会执行,后备文字对任何空项都写“item 3”;一处打开文件后未关闭 | 登记 |
| D2-15 | Rev2-CR m15(信息) | `tasks/E1V1B_REVISION_2_AND_FREEZE_OWNER_MESSAGE.md` 第一部分第 4 项 | 指令写“修订 1 报告第 7 部分第 4 条”,这四处措辞实际在 `reports/REVISION_1_REPORT.md` 第 8 部分第 5 条;协议第 17 节引用的 C1-1、C1-14、C1-13、C1-2 正确 | 不改,供 Review Gate 知悉 |
| D2-16 | Rev2-DA R2-1(与 D2-2 同一问题) | 协议第 14 节“提前结束”(iii);`TARGET_SPACE.json: segments.termination_check` | “未运行的主实验种子逐条列为 NOT_RUN” / “seeds not run as NOT_RUN”没有第 4c 项给第 6.8 节第 2 条与第 9.6 节加上的“L 为 EXCLUDED 时仍为 EXCLUDED”的例外;具体条文已决定标签,任何判定都不依赖这句话 | 登记,不修(同 D2-2) |

不计入登记的:code-reviewer 标为“未验证”的两点(暂存树与工作区是否逐字节相同;脚本没有运行)由 data-auditor 第 C、D 部分(`git cat-file` 读出的 sha256、`git diff --cached --name-only 93958045` 为空)与 `reports/pushes/final_checks_rev2.txt` 处理;data-auditor 的说明(“约 0.37 秒”是 Owner 指令原文、不是界限;`reports/authoring/compute_estimate_v1b.txt` 第 72 行把截断值 25.3667 写在“(exact, other constants as in v1; …)”括注前,方向偏安全;把情形 (c) 的第二个分句单独当作条件会与 PASS 重叠,条文不支持这种读法)都只是说明,不需改动。

修订 2 第 1 轮登记未修:16 条(D2-1 至 D2-16;其中 D2-2 与 D2-16 为两位审查者对同一处的发现)。

### 5.3 合计

修订 1 之后登记未修 46 条;其中 C1-1、C1-2、C1-3、C1-7、C1-13、C1-14 共 6 条由修订 2 处理(5.1),余 40 条。加修订 2 第 1 轮的 16 条,**仍登记未修 56 条**(按问题计为 55 处,D2-2 与 D2-16 相同)。冻结之后这些都只能在新版本中处理;提请 Review Gate 知悉的:D2-1、D2-15。


## 6. 实现(Implementation Task Order V1.0,`tasks/E1V1B_IMPLEMENTATION_TASK_ORDER_V1.md`;工作提交 1 `55df936`、工作提交 2 `1675c13`)

本节写于实现的报告提交;第 1–5 节保持原样。依据:Task Order 第四部分第 2 项(只修 BLOCKER 与实质性 MAJOR,其余登记)。来源记法:`WC1-R1-CR m<n>` = `reviews/tree-4f87f0848f83/code-reviewer_wc1_r1.md`「问题清单」中第 n 条 MINOR(按出现顺序);`WC1-R1-DA <n>` = 同目录 `data-auditor_wc1_r1.md`「MINOR」第 n 条;`WC1-R2-CR m<n>`、`WC1-R2-DA <n>` 同理,在 `reviews/tree-2f0803f3c71d/` 的 `*_wc1_r2.md`;`WC2-R1-CR m<n>`、`WC2-R1-DA <n>` 在 `reviews/tree-318b33187b82/` 的 `*_wc2_r1.md`(m<n> 按「MINOR」一节的出现顺序),`WC2-R2-CR MINOR-<n>`、`WC2-R2-DA <n>` 在 `reviews/tree-e197efb038ef/` 的 `*_wc2_r2.md`。“位置”中的行号是审查报告写的行号(审查当时的树)。

### 6.1 已修正的 MAJOR(工作提交 1)

| 来源 | 问题(摘要) | 修正 |
|---|---|---|
| WC1-R1-CR MAJOR 1(`termination.py:402`) | 方法内提前结束由最后一个种子触发、没有 NOT_RUN 种子时,终止前核对给出 PASS(协议第 14 节要求 PASS_EARLY_STOP,情形 (c)) | `termination.method_early_ends` 从选择冻结记录的 `early_stop.method_early_end` 与实验记录 Actual 的 `method_early_end` 读取;非空即 PASS_EARLY_STOP,并要求 (i);V1B-I16 改写;新测试 `test_early_end_case_c_by_the_last_seed`。第 2 轮两位审查者确认已解决 |
| WC1-R1-CR MAJOR 2(`pipeline.py:812-813`) | 第 1 步机器不一致时 `step_start` 先于机器核对,使一条不带停止码的停止被提交入库,重做 T 之后的终止前核对必然 FAIL | `step1` 先 `require_trial_machine`、再 `r.step_start(1)`:机器不一致为第 1 步开始之前的停止,实验记录只写在 `<work>`;V1B-I18 改写;新测试 `test_step1_a_different_machine_stops_before_step_1_begins`。两条新测试在第 1 轮代码上失败、在修正后通过:`reports/impl/wc1_fix_r1_tests_on_old_code.txt`。第 2 轮确认已解决 |

### 6.2 工作提交 1 登记

第 1 轮:code-reviewer PASS(0 BLOCKER、2 MAJOR、8 MINOR);data-auditor PASS(只作参考;0 BLOCKER、0 MAJOR、4 MINOR)。第 2 轮:code-reviewer PASS(0 BLOCKER、0 MAJOR、7 MINOR);data-auditor PASS(只作参考;第 1 轮的 MINOR 1–4 仍适用,新增 MINOR 5–6)。

| # | 来源 | 位置 | 问题(摘要;原文见来源) | 处理 |
|---|---|---|---|---|
| I1 | WC1-R1-CR m1 | `pipeline.py:1524-1534` | ST9 之后的重新开始(同主机从第 2 步、不同主机先重做 T 再从第 1 步)不能由代码执行:已提交第 1 步记录之后 `formal` 与 `gpu-trial` 拒绝运行;没有解释登记这一点(沿用 v1) | 登记,提请 Review Gate 裁决;RUNBOOK 第 5.4 节 ST9 一行与停点 A 已写明“代码不续跑,已提交记录的处理由 Review Gate 裁决、Owner 指令” |
| I2 | WC1-R1-CR m2 | `pipeline.py:1215-1224`、`331-339` | 方法内提前结束与 NOT_RUN(含原因)只在第 9 步写入(选择冻结记录与实验记录 Actual),段 4/5/6 结束时不单独入库;段记录中的 run 记录含完整 a_q 序列,可由此推出 | 登记 |
| I3 | WC1-R1-CR m3 | `pipeline.py:1311-1314`、`1321-1324` | `v1_equality` 从工作区读 v1 的 run 记录,不经 v1 提交的 git blob;文件缺失时静默给出 `equal` False;只影响报告(V1B-I13) | 登记 |
| I4 | WC1-R1-CR m4 | `gate.py:366` | `final_status_without_test` 的参数 `comparisons_dev` 未使用 | 登记 |
| I5 | WC1-R1-CR m5 | `record.py:169` | kind `"gpu_trial_clock"` 没有代码写出,不可达 | 登记 |
| I6 | WC1-R1-CR m6 | `approvals.py:256-278` | `require_count` 几乎逐行复制 `require` | 登记 |
| I7 | WC1-R1-CR m7 | `pipeline.py:2046-2049` | 分节注释重复 | 登记 |
| I8 | WC1-R1-CR m8 | `tests/test_scenarios.py:307-317` | 场景 10 没有断言进入的段与 run 记录;`ScenarioRun.train` 自行重放调度,场景测试不经过 `train.train_run` 的检查循环(该循环由 `tests/test_train.py` 覆盖) | 登记;data-auditor 第 1 轮第 E 部分用自己的脚本独立给出了十个场景(含场景 10)的段序列与 TEST 清单 |
| I9 | WC1-R1-DA 1 | `frozen.py` | 两个冻结提交哈希从 `PROTOCOL_FROZEN` 读取后与 `TARGET_SPACE.json`、blob 交叉核对,不是字面量;故意篡改不在防范范围内 | 登记 |
| I10 | WC1-R1-DA 2 | `interpretations.py` V1B-I13 的理由 | “fine checks fall on q0 + 3k and may miss these steps”不准确:q0 是 15 的倍数,30/60/90/120/180 中不超过停止步的都是检查步;不影响输出 | 登记 |
| I11 | WC1-R1-DA 3 | `TARGET_SPACE.json: gpu.estimate_hours` 的键 `t_chk_20.13`;`reports/authoring/compute_estimate_v1b.txt` | 标签写 20.13 秒,实际用未舍入的 20.134353 秒(E = 7.968 小时;取 20.13 秒为 7.967 小时);冻结文件,只用于规划,不影响 ST11 | 登记(冻结文件不改) |
| I12 | WC1-R1-DA 4 | 冒烟 | CPU 冒烟没有真实执行显存(memory 为 null)、GPU 时钟(G = 0)、ST20 的显存与时间判定;t_load、t_ev、t_reload 只能做一致性核对 | 登记;列入报告的“机器上可能出现的问题” |
| I13 | WC1-R2-CR m1 | `tests/test_gpu_trial.py:94-105` | 新测试只钉住调用顺序,没有断言 `step1_started` 保持 False 与 `final_record` 把实验记录留在 `<work>`;`final_record` 的 `<work>` 分支没有测试 | 登记 |
| I14 | WC1-R2-CR m2 | `termination.py:304-317` | `method_early_ends` 只要求条目是 dict,不核对字段,不与 NOT_RUN 或 run 记录交叉核对;非 list 静默忽略;格式错误只可能来自篡改 | 登记 |
| I15 | WC1-R2-CR m3 | `tests/test_termination.py:470-490` | 第二个来源(实验记录 Actual 的 `method_early_end`)没有测试覆盖 | 登记(工作提交 2 的 st21 演练中两个来源都存在,终止前自检给出情形 (c),data-auditor 独立确认;只有第二个来源时的判定仍只由代码阅读覆盖) |
| I16 | WC1-R2-CR m4 | `termination.py:21,28` | 改写后的 docstring 两行超过约 120 列 | 登记 |
| I17 | WC1-R2-CR m5 | `pipeline.py:792` | `require_trial_machine` 的 docstring 的 Returns 漏列 `"this_machine"` 键 | 登记 |
| I18 | WC1-R2-CR m6 | `pipeline.py:269` | `Run.trial_record` 只被赋值为 None,死代码 | 登记 |
| I19 | WC1-R2-CR m7 | `reports/impl/wc1_fix_r1_tests_on_old_code.txt:11-13,77-78` | 克隆中换树的命令没有经 logrun.sh 记录,只在注释中描述;4 个 sha256 与两轮的 SUBMISSION_NOTE 一致 | 登记 |
| I20 | WC1-R2-DA 5 | `.claude/agents/data-auditor.md` | “只写入”一句只列 `metrix/e1-pilot/audit/` 与 `metrix/e1-v1/audit/`,本阶段的 `metrix/e1-v1b/audit/` 只由调用文字指明 | 登记,提请 Review Gate 补正定义文字(Task Order 不许 Executor 改 agent 定义) |
| I21 | WC1-R2-DA 6 | 冒烟 | 情形 (c) 的整条路径(`main_method` 记录、`termination.check` 读取)在冒烟中没有执行,只由单元测试与静态阅读覆盖 | 登记;已由工作提交 2 的 st21 演练覆盖(`main_method` 记录与 `termination.check` 的读取:`reports/impl/drills/make_drill_inputs.txt` 中 `method early end (case c)` 一行;data-auditor 工作提交 2 第 2 轮 A 项) |

工作提交 1 登记:21 条(I1–I21);其中 I21 已由工作提交 2 的 st21 演练覆盖。

### 6.3 工作提交 2

第 1 轮(暂存树 `318b33187b827baefac7b24d9ab53f69ce578357`):code-reviewer PASS(0 BLOCKER、2 MAJOR、MINOR:报告开头写 10 条,「MINOR」一节实列 11 条,按实列计);data-auditor BLOCK(1 BLOCKER、0 MAJOR、4 MINOR)。第 2 轮(暂存树 `e197efb038eff51ceaa99cb2ca4370ae5660d68d`):code-reviewer PASS(0 BLOCKER、0 MAJOR、9 MINOR;第 1 轮 MAJOR 1、2 已解决;四个问题的回答不变);data-auditor PASS(只作参考;0 BLOCKER;MINOR 1–4 同第 1 轮,MINOR 5 与 I44 同一事项)。

已修正(第 1 轮):

| 来源 | 问题(摘要) | 修正 | 验证 |
|---|---|---|---|
| WC2-R1-DA BLOCKER | `TARGET_SPACE.json` reported_values 第 12 项的 value 写明 ST10 记录中的“TEST memory pre-check values (V1-I35)”,field 只列 counts, files, exclusions;冒烟合成的 ST10 记录没有 `test_load_precheck`,终止前自检也不核对它,normal 演练缺这一项仍给出 PASS | `record.ADDED_FIELDS`(V1B-I19:`st10_record.json` 的 `test_load_precheck` 接在该项 field 之后,`required_fields` 与终止前核对都要求它)、`record.test_load_problems`(布局)、`termination.test_load_precheck_problems`、`synthetic.synthetic_test_load`(冒烟的 ST10 记录带编造的值);V1B-I19 文字补充(仍 PENDING_REVIEW_GATE) | 新测试 `tests/test_termination.py::test_14_the_st10_record_needs_the_test_load_precheck_values` 在第 1 轮代码上失败(没有该字段的记录得到 PASS)、修正后通过:`reports/impl/wc2_fix_r1_tests_on_old_code.txt`;重新生成的演练输入上 data-auditor 第 2 轮 A、B 项 |
| WC2-R1-CR MAJOR 1(`owner_setup_a100.sh:1-147`;`RUNBOOK_A100_V1B.md:78`) | 粘贴脚本全文时,readline 在非 UTF-8 的 locale、没有 bracketed paste 时把中文字节当作编辑键,bash 收到的内容与文件不同;原 D6 不在真实终端上 | Owner 只粘贴 RUNBOOK 第 3.0 节的一行 ASCII 命令(下载本分支上的脚本并以文件运行);脚本末尾打印的命令改为四组、只含 ASCII;第 3.0 节变量文件一块增加脚本 sha256 的记录;试运行改为真实伪终端(`reports/impl/paste_pty.py`)上的 D6a/D6c/D6d/D6e 与 ASCII 核对 A(`reports/impl/owner_paste_ascii.py`) | `reports/impl/setup_dryrun.txt`:A 0 行非 ASCII;D6a 四种组合收到的命令与那一行逐字相同、以 2 退出(没有 GPU);D6c 以 0 退出;D6d 本版全文四种组合 EQUAL;D6e 第 1 轮全文在 LANG=C、不用 bracketed paste 时 DIFFERENT(复现 MAJOR 1),其余三种 EQUAL |
| WC2-R1-CR MAJOR 2(`reports/impl/wc2_submission_note.txt:5-16`) | SUBMISSION_NOTE 的重生成记录在别的 write-tree 上,不能证明表中 sha256 与被审树中的文件一致 | `reviews/tree-318b33187b82/note_rows_check.sh`(只读 git 对象)在被审树上逐行核对;重生成记录的末尾也做这一核对 | 318b3318:55 行全部 EQUAL(`reviews/tree-318b33187b82/submission_note_vs_reviewed_tree.txt`);e197efb038ef:`reviews/tree-e197efb038ef/submission_note_vs_reviewed_tree.txt` |

Executor 在第 2 轮送审之前另外发现并修正(随第 2 轮送审):`reports/impl/paste_pty.py` 的 `--function` 核对为 DIFFERENT 时仍以 0 退出;脚本开头与 RUNBOOK 第 3.0 节说粘贴会改坏文本,引的是 D6,而重录的 D6d(本版全文)四种组合都未受损,于是增加 D6e(第 1 轮全文,原文保存为 `reports/impl/d6e_round1_owner_setup_a100.sh.txt`)并把两处说明改为“可能与文件不同,是否受损取决于具体字节”。

登记:

| # | 来源 | 位置 | 问题(摘要;原文见来源) | 处理 |
|---|---|---|---|---|
| — | WC2-R1-CR m1 | `reports/impl/setup_dryrun.txt:260-261` | 原 D6 不在真实终端上、不核对定义出来的函数 | 已由 MAJOR 1 的修正处理(D6a–D6e 在真实伪终端上,D6d/D6e 用 `declare -f` 比较),不登记 |
| I22 | WC2-R1-CR m2 | `RUNBOOK_A100_V1B.md:434`;`owner_setup_a100.sh:80-81` | 停点 P1 对任何非 0 退出都“停止、退租”,脚本对 4、5、10 写“报告 Owner”;第 4 步之后的失败不能靠重跑恢复(`~/OpenMythos` 已存在 → 4),按 P1 会放弃可用的机器 | 登记(只损失租金,不丢数据) |
| I23 | WC2-R1-CR m3 | `RUNBOOK_A100_V1B.md:83`;`owner_setup_a100.sh:126` | `tmux new -s metrix` 在脚本末尾的指引与第 3.0 节代码块中各出现一次,已在 tmux 中时报错 | 登记(第 2 轮 MINOR-4 为其延伸:I39) |
| I24 | WC2-R1-CR m4 | `RUNBOOK_A100_V1B.md:174, 435` | 第 3.6 节把所有 `gpu-trial: BLOCKED` 归为停点 T 并写“不得在同一台机器上重做”,而试跑开始前的拒绝(代码未提交、批准缺失、ST8)按 R4 只需报告;停点 T 对第 1 步机器核对拒绝的处理与第 366 行、协议不完全一致 | 登记 |
| I25 | WC2-R1-CR m5 | `RUNBOOK_A100_V1B.md:322` | “formal 在第 1 步开始之前停止”的例外清单漏了机器核对与“没有通过的试跑记录”(第 203、366 行已覆盖) | 登记 |
| I26 | WC2-R1-CR m6 | `owner_setup_a100.sh:68-75`;`RUNBOOK_A100_V1B.md:38` | `df -h /` 用 GiB,门槛按 10^9 字节;判定正确,目测易误读 | 登记 |
| I27 | WC2-R1-CR m7 | `owner_setup_a100.sh:19, 38-43` | 空数组 `"${sudo_cmd[@]}"` 在 `set -u` 下需要 bash ≥ 4.4;非 root 时 sudo 从 /dev/tty 读密码 | 登记(第 3.0 节改为只粘贴一行之后,“粘贴的剩余行被当作密码读走”不再适用;root 与 bash 的前提仍未写明) |
| I28 | WC2-R1-CR m8 | `reports/impl/drills/make_drill_inputs.py:53-69` | `formal_like` 手抄 `run_formal` 的停止处理,没有直接调用;审查者逐项对照后形态一致 | 登记 |
| I29 | WC2-R1-CR m9 | `record.py:102`;`approvals.py:169`;`testgate.py:96` | git 子进程继承 stdin、没有 `GIT_TERMINAL_PROMPT=0`;凭据缓存失效时 fetch/push 会在 tty 上等待输入(四个问题 (4) 中唯一可能的等待) | 登记;列入报告“上机后仍可能出问题的地方”(凭据缓存 7 天,长于计划时长) |
| I30 | WC2-R1-CR m10 | `test_data.py:147-153` | 写出 TEST 文件与写 ST10 记录之间计算 TEST 负载值,拉长“写出之后、ST10 记录之前崩溃”的窗口;闸门没有放宽;工作提交 1 已有 | 登记 |
| I31 | WC2-R1-CR m11 | `pipeline.py:2049-2052` | “smoke”分节标题重复 | 登记(与 I7 同一处) |
| I32 | WC2-R1-DA 1 | declined 演练 | Executor 自检的 NOT_PRODUCED 原因写“stopped at step 10, stop code None, status None”,而运行在第 9 步之后结束 | 登记 |
| I33 | WC2-R1-DA 2 | `approvals/TEMPLATE.md` | 从 v1 原样复制,仍写 `metrix/e1-v1/` 路径与 `metrix_e1v1.approvals` | 登记(证据提交 2 的文件,原样保留) |
| I34 | WC2-R1-DA 3 | 三个演练的 `step1_record` | `code_commit` 为当时的 HEAD,代码在暂存树中、未提交;出处只能由 `make_drill_inputs.txt` 的 write-tree 行确认;正式模式要求代码已提交 | 登记 |
| I35 | WC2-R1-DA 4 | 终止前自检 | NOT_PRODUCED 没有单列 `audit/st10_test_counts.json` | 登记 |
| I36 | WC2-R2-CR MINOR-1 | `RUNBOOK_A100_V1B.md:81, 442` | 第 3.0 节那一行的 apt-get 没有 sudo 与 `DEBIAN_FRONTEND=noninteractive`,手册没写“以 root 登录”的前提;这一行中 apt-get 或 curl 的失败与机器是否合格无关,而 P1 对任何非 0 退出都写“停止、退租” | 登记(安全失败:`&&` 链不运行脚本;只损失租金;I22、I27 的延伸) |
| I37 | WC2-R2-CR MINOR-2 | `RUNBOOK_A100_V1B.md:81`;`reports/impl/setup_dryrun.sh:16-17` | 真实的 raw URL 在审查时还没有成功取回过(D6 用 `file://`;分支上的文件在工作提交 2 推送之后才存在) | 推送之后已取回并比对 sha256:`reports/pushes/impl_wc2_push.txt`(2026-12-05T10:17Z 取回,sha256 `83caf2f505ee51685ce7b96cf76c0e3b8dfab02976ef81bfc250d111ebdfb6fc` 与提交中的脚本相同);已处理,不计入未修 |
| I38 | WC2-R2-CR MINOR-3 | `RUNBOOK_A100_V1B.md:99, 102` | 下载的脚本与克隆中的脚本 sha256 不一致时怎么办没有写(只能落到第 5 节总则),也没有与审查过的 sha256 比对 | 登记 |
| I39 | WC2-R2-CR MINOR-4 | `RUNBOOK_A100_V1B.md:89, 102` | 变量文件一块仍以 `tmux new -s metrix` 开头(I23),又写“Owner 可以整块粘贴”:在 tmux 内报错后继续;在 tmux 外整块粘贴会先 attach | 登记(只报错或顺序混乱,不改变状态) |
| I40 | WC2-R2-CR MINOR-5 | `RUNBOOK_A100_V1B.md:442` | P1 把第 3 组写成 `tmux new -s metrix`,脚本的第 3 组是 `source ~/.bashrc` 与 `tmux new -s metrix` 两行;P1 同时写“按脚本末尾打印的四组命令” | 登记(仅文字) |
| I41 | WC2-R2-CR MINOR-6 | `owner_setup_a100.sh:9-10`;`RUNBOOK_A100_V1B.md:84` | “D6d 本版全文未受损”比检查本身宽:`--function` 只比对 `declare -f metrix_setup`,函数之后的顶层各行没有逐字比对 | 登记(说明的精确性;按手册不粘贴全文) |
| I42 | WC2-R2-CR MINOR-7 | `record.py:53-55`;`evaluate.py:437-438` | `TEST_LOAD_RATIO` 在两个模块中同名而类型不同(字符串 "3/2" 与 `Fraction(3, 2)`),`TEST_LOAD_PARTS` 两处定义;一致性由测试保证 | 登记 |
| I43 | WC2-R2-CR MINOR-8 | `testgate.py:325, 343` | `st10_record` 的 `test_load=None` 默认值会写出终止前核对必然拒绝的记录;唯一调用方总会传入,当前不可达 | 登记 |
| I44 | WC2-R2-CR MINOR-9 | `tests/test_termination.py:261-289`;`record.py:74-94` | 新测试没有覆盖“某部分缺一个键”、负数、`batch_size` 为布尔;`test_load_problems` 不核对 over 与 dev、test、ratio 的一致性(docstring 写明不判断数值) | 登记 |
| — | WC2-R2-DA 1、2、4 | — | 与第 1 轮 MINOR 1、2、4 相同 | 同 I32、I33、I35 |
| — | WC2-R2-DA 3 | 三个演练的 `step1_record` | 演练记录的 `code_commit` 为 `55df9365`,生成演练的代码是暂存树 `0ab13994`(四个 src 文件与该提交不同);记录中的 git status 与 `make_drill_inputs.txt` 的 write-tree 可查出处 | 同 I34 |
| — | WC2-R2-DA 5 | `record.test_load_problems` | 自检只核对 `test_load_precheck` 的布局,不核对 over 与 TEST > 3/2 × DEV 一致、`batch_size` 等于 `part_batch_sizes`;记录中的值不决定任何事(第 11 步重算,V1-I35) | 同 I44 |
工作提交 2 登记:23 条(I22–I44);其中 I37 已由推送记录处理,未修 22 条。

### 6.4 合计

第 5 节合计仍登记未修 56 条(协议与 JSON 冻结,只能在新版本处理),实现阶段不改它们。实现阶段新增登记 44 条(I1–I44);其中 I37 已由推送记录处理、I21 已由 st21 演练覆盖,其余 42 条未修。提请 Review Gate 知悉或裁决的:I1、I20、I29(git 子进程可能在 tty 上等待凭据,正式运行中唯一可能的人工等待);RUNBOOK 与脚本的文字问题 I22–I27、I36、I38–I41(都不改变执行结果,租卡之前可由 Review Gate 决定是否先修)。

## 7. 实现阶段裁决补丁(Review Gate 2026-12-05,经 Owner 转达;`tasks/E1V1B_IMPL_RULING_OWNER_MESSAGE.md`;工作提交 `53d24e5`,报告 `reports/IMPL_RULING_REPORT.md`)

审查(被审查的树 `6e7a7e4efb642cdba7a1993a6f19d0912c05a4bd`,第 1 轮):
- code-reviewer:PASS,0 BLOCKER、0 MAJOR、10 MINOR;
- data-auditor:PASS,只作参考;0 BLOCKER、0 MAJOR、4 MINOR。

两份原文都在 `reviews/tree-6e7a7e4efb64/`。没有 BLOCKER 或 MAJOR,所以没有修正,也没有第 2 轮。裁决的作用范围:E1-V1B 直至结束。

### 7.1 裁决对第 6 节登记项的处理

| 登记项 | 裁决 | 本补丁中的执行 |
|---|---|---|
| V1B-I1–V1B-I21(第 6 节以外,`interpretations.py`) | 第 1 项:全部接受,status「ACCEPTED（Review Gate 2026-12-05）」,文字不改 | 已执行:21 个 status 字段;`pending()` 为 `[]` |
| I1 | 第 2 项:按现状,由 RUNBOOK 的人工步骤处理 | 不改代码,不改 RUNBOOK;已处理(裁决),不再提请 |
| I20 | 第 3 项:按 V1-22,由调用文字指定为 `metrix/e1-v1b/audit/`,不改 agent 定义 | 本补丁的 data-auditor 调用文字已这样写(`reviews/tree-6e7a7e4efb64/data-auditor_ruling_r1_invocation.txt` 第 3 行);已处理(裁决) |
| I29 | 第 4 项:不改代码;正式运行指令中另行要求 `git push --dry-run` | 不改代码;待正式运行指令 |
| I22–I27、I36、I38–I41 | 第 5 项:不修,登记 | 不改 RUNBOOK 与脚本;维持登记 |

### 7.2 本补丁新增的登记

| # | 来源 | 位置 | 问题(摘要;原文见来源) | 处理 |
|---|---|---|---|---|
| I45 | RULING-R1-CR m1 | `tests/test_testgate.py:51-56`;`tests/test_damage_data.py:102-109` | 同步之后,`testgate.authorize` 与 `testgate.verify` 各自的 PENDING 拒绝不再有测试覆盖;V1B-I99 的测试只调用 `leakage.verify_authorization`。`test_testgate.py:54` 的说明与 `test_damage_data.py:103` 的「every TEST path」都言过其实 | 登记。防线现在休眠;v1 裁决之后的状态相同。以后允许改测试时,对 TG.authorize 与 TG.verify 各加一个 monkeypatch 断言 |
| I46 | RULING-R1-CR m2;RULING-R1-DA 1(B(4)) | `reports/impl_ruling/smoke.txt:266-267, 281-282`;`testgate.py:267-277` | TEST 两条命令的拒绝原因是「`results/gate0_record.json` is not committed at HEAD」,不是裁决验收第 2 项所写的「缺少批准」。原因是 `authorize` 的检查顺序:pending → check_checkout → `_records` → 批准;冒烟的记录不在代码仓库,走不到批准核对 | 提请 Review Gate 确认验收第 2 项是否满足(`reports/IMPL_RULING_REPORT.md` 第 5.2 节、第 7 节第 1 项);裁决第 6 项不允许改代码,这不是待修项 |
| I47 | RULING-R1-CR m3;RULING-R1-DA 2 | `src/metrix_e1v1b/test_data.py:9-12` | 文档字符串仍写「and the V1B interpretations are PENDING」 | 登记(裁决第 6 项不许改 src) |
| I48 | RULING-R1-CR m4;RULING-R1-DA 2 | `RUNBOOK_A100_V1B.md:10` | 仍写「实现阶段登记的 V1B-I1–V1B-I21 都是 PENDING,须由 Review Gate 裁决…」;第 3.1 节的核对(`pending: None`)仍然正确 | 登记(裁决第 5、6 项不许改 RUNBOOK) |
| I49 | RULING-R1-CR m5;RULING-R1-DA 2 | `src/metrix_e1v1b/interpretations.py:15-16, 24-33, 391-561` | 模块文档仍写「each is PENDING until Review Gate rules on it」;没有 ACCEPTED_E 常量与出处注释;status 字面量重复 21 次 | 登记(裁决只许改 status 字段) |
| I50 | RULING-R1-CR m6 | `interpretations.py:413-414, 437-438, 454-455, 540-542` | status 字面量变长后,"where" 值续行的缩进不再对齐;只影响排版 | 登记 |
| I51 | RULING-R1-CR m7 | `tests/test_damage_data.py:90-99` | 新测试没有核对「解释的文字不改」,只能靠 diff 确认(data-auditor A(3) 已用 AST 独立确认) | 登记 |
| I52 | RULING-R1-CR m8 | `tests/test_run_v1b.py:239-242` | 文档字符串重排后留下很短的一行;只影响排版 | 登记 |
| I53 | RULING-R1-CR m9;RULING-R1-DA 3 | `tests/test_testgate.py:55-62`;`tests/test_damage_data.py:133-136`;`testgate.py:166` | pending() 为空之后,两个「current state」测试走到 `check_checkout`,对真实 origin 执行 `git fetch`,并写入 `.git/FETCH_HEAD`,与 `test_testgate.py:20` 的「never written」略有出入。结果依赖网络与凭据;两种结果都被断言接受;凭据失效时可能在 tty 上等待(同 I29) | 登记 |
| — | RULING-R1-CR m10 | `reports/impl_ruling/smoke.txt` | 冒烟之后没有记录本仓库 `results/` 的 git status | 已处理:`reports/pushes/impl_ruling_wc_push.txt` 中 `git status --porcelain --untracked-files=all -- metrix/e1-v1b/results metrix/e1-v1b/gpu_trial` 与 `git ls-tree` 都为空;不计入 |
| I54 | RULING-R1-DA 4 | `metrix/e1-pilot/reports/round5/logrun.sh` | logrun.sh 不记录工作目录;smoke.txt 中 pending() 命令的运行目录只能由前一条命令的输出推断(两个可能的目录都给出被审查版本的模块) | 登记(推送记录中在本仓库 HEAD 上另跑了一次 pending(),结果相同) |
| I55 | Executor(本补丁) | `reports/IMPL_REPORT.md:82` | 实现阶段报告写:没有批准时,TEST 生成器与 `test-evaluate` 以「interpretations not yet ruled …」拒绝。实际上,实现阶段冒烟的两条命令(`reports/impl/wc1_smoke/smoke_report.json` 的 `refusals.test_generator`、`refusals.test_evaluate_command`)的原因是 `IMPLEMENTATION_FAIL: uncommitted changes in the code (…`;「not yet ruled」只出现在进程内授权(`refusals.authorization`) | 登记;已在 `reports/IMPL_RULING_REPORT.md` 第 5.2 节更正,`IMPL_REPORT.md` 原样保留 |
| I56 | Executor(本补丁) | `reports/IMPL_REPORT.md:138-145`、第 10 节第 1 项、第 11 节 P0 第 (1) 项 | 「pending() 非空」「V1B-I1–V1B-I21 都是 PENDING_REVIEW_GATE」的说法已过时 | 登记;由 `reports/IMPL_RULING_REPORT.md` 取代,`IMPL_REPORT.md` 原样保留 |

本补丁登记:12 条(I45–I56),都未修;其中 I46 提请 Review Gate 确认。code-reviewer m10 已处理,不计入。

### 7.3 合计

- 第 5 节合计:登记未修 56 条,不变。
- 实现阶段(第 6 节):登记 44 条(I1–I44),其中 42 条未修。裁决第 2–4 项已对 I1、I20、I29 作出处理;I22–I27、I36、I38–I41 按第 5 项维持登记。
- 裁决补丁(第 7.2 节):新增 12 条(I45–I56),都未修。
- 仍提请 Review Gate 的只有 I46,即验收第 2 项的拒绝原因。
