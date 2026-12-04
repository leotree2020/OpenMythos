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

## 2. 第 2 轮

(第 2 轮审查之后,在报告提交中写入。)

## 3. 交 Review Gate 决定或确认的事项

- data-auditor 的写入目录:其定义只列 `metrix/e1-pilot/audit/` 与 `metrix/e1-v1/audit/`;本阶段由调用文字指定为 `metrix/e1-v1b/audit/`(沿用 v1 撰写阶段经 Review Gate 接受的做法 V1-22;两个 agent 定义没有修改)。
- F4(F@d0 的单独训练,派生改动)、B1-2(G0.9 不适用)、B1-4、B1-5、B1-15、B1-17、B1-18。
- F3 中以“设备全名 + 主机名”判定同一台机器;云容器重启后主机名可能改变,此时按第 10 节第 1 步重做试跑(每次上限 0.5 小时)。
- 第 12 节的耗时常数来自 `NVIDIA A100-SXM4-80GB`;若租用 PCIe 版,实际耗时可能更长,正式运行以预检实测值代入 ST11。
