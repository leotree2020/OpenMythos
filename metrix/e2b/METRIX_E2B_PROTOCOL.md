# METRIX · E2B · PROTOCOL

| 字段 | 值 |
|---|---|
| Task ID | METRIX-E2B「协议、冻结、实现」三合一任务(`tasks/E2B_THREE_IN_ONE_OWNER_MESSAGE.md`,下称「原消息」;Owner 2026-12-07 批准;收到时间 2026-12-07 20:09:11 JST(11:09:11 UTC))与停点 1 的裁决与续行任务(`tasks/E2B_STOP1_RULING_OWNER_MESSAGE.md`,下称「裁决消息」;Owner 2026-12-07 批准;收到时间 2026-12-07 21:03:57 JST(12:03:57 UTC))。本文件由 METRIX-E2 的冻结协议(`metrix/e2/METRIX_E2_PROTOCOL.md` 在冻结提交 `5d9cd85cc5c48da42571060f4b583b65f3584b1f` 下的字节,SHA-256 `81d984ce40fefaf7d5e429c93030108c0df419c05bc1f540f525abc108e0726c`)复制,只作原消息 A 部分(经裁决消息 A 部分修改)的改动;逐处被替换的原句与新条文见 `reports/E2B_CHANGES.md` |
| 状态 | **PROTOCOL_FROZEN**(Owner 批准,2026-12-07 JST(发出消息即批准):原消息批准 E2B 的协议内容、冻结与实现(收到 2026-12-07 20:09:11 JST(11:09:11 UTC));裁决消息批准停点 1 的裁决、冻结与实现(收到 2026-12-07 21:03:57 JST(12:03:57 UTC))。条件(原消息 B 部分第 1、2 项):协议与四个 JSON 的暂存树经 code-reviewer 与 data-auditor 各最多 2 轮审查之后没有 BLOCKER;第 2 轮之后的 BLOCKER 若只是协议与 JSON 之间的同步遗漏、清单缺项、文字与数字不一致(不改变任何规则与数值),修正后由提出它的一方确认 1 轮。冻结提交的完整 hash 与该提交下本文件、四个 JSON 的 sha256 写在同目录的 `PROTOCOL_FROZEN` 文件;标签 `metrix-e2b-frozen` 指向冻结提交,由 Owner 推送) |
| 本文件的性质 | 新实验的协议。与 v1b 相同之处写「沿用 v1b 第 X 节,不变」。“v1b” = `metrix/e1-v1b/METRIX_E1V1B_PROTOCOL.md` 在其冻结提交 `cad9de8e594c400083cabffcd99830c94b81f486` 下的字节(SHA-256 `827cd6aa01a78e2c97e2a1d430d9c33b5734750b6cfceab765d8e445735f7435`,`metrix/e1-v1b/PROTOCOL_FROZEN`),连同它沿用的 v1 条文(`metrix/e1-v1/METRIX_E1V1_PROTOCOL.md` 在 `9a19e70e1bc16130368caa00bd1bf6fbc126bc8c` 下,SHA-256 `df710d1c7ccf3acba4b2ae25df0a0c5f8a07d3cd8d1c02f3de65eae3c40a504e`)与 Pilot 条文,按 v1b 文件头“记号”一行的读法读。“沿用 v1b 第 X 节”沿用的是该节在 v1b 中的全部效力(含它沿用的 v1、Pilot 条文与解释) |
| 执行所需 | 本文件;v1b 与 v1 协议(上述冻结提交下的字节);同目录四个 JSON:`DATA_MANIFEST.json`、`SPLIT_MANIFEST.json`、`DAMAGE_MANIFEST.json`、`ARM_SPACE.json`(取代 v1b 的 `TARGET_SPACE.json`);v1b 冻结提交下的三个复制的 JSON(模板、锚文本、损伤来源与 V1 数据的参考值);第 0 节固定的外部来源 |
| 本文件不包含 | 任何训练、评测结果或结论;任何 TEST 数据。SB1、SB2(SANDBOX,不是证据)与 METRIX-E2 正式运行的记录只用于定数字(`metrix/CLAUDE.md` 第 12 节第 1 条),用在哪里见第 S 节 |
| 记号 | 节号为本文件自己的编号。“v1b 第 x 节”“v1 第 x 节”指上述冻结提交下的文件。“V1 数据”= v1 定义、v1b 原样沿用的 320 条 fact 与其文件(fact_id 前缀 `E1V1-`);“E2 数据”= 本协议第 2 节生成的数据(与 METRIX-E2 的数据相同,参考哈希相同;数据标识——fact_id 前缀 `E2-`、随机流的 purpose `e2:…`、“640 个 E2 字符串”“E2 facts”等——不改名,裁决消息 A 部分第 5 项 g)。“批 1”“批 2”见第 2.3 节。a 为当前目标批的检查值(第 6 节;粗检与逐步检查都给出 a)。“Task Order”指 METRIX-E2 协议撰写 Task Order V1.0(`metrix/e2/tasks/E2_PROTOCOL_TASK_ORDER_V1.md`);“修订第 x 项”指 METRIX-E2 的修订(`metrix/e2/tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md` A 部分);“原消息”“裁决消息”见上面 Task ID 一行 |
| 待决字段 | 无。H = 12.0 小时(ST7 = 12.0 小时;ST11 界限 = 0.875 × 12.0 = 10.5 小时;按原消息 A 部分第 7 项的规则、上限按 U1 读(裁决消息 A 部分第 4 项)算出,不超过 Owner 批准的 12 小时;第 13 节)。METRIX-E2 撰写时的两项待决(H、D1 DEV 的参考哈希)已在 METRIX-E2 定下;D1 DEV 的规则与参考哈希沿用,H 由本协议重定(第 15 节) |

**路径约定**:本文件条文中的 `results/…`、`approvals/…`、`audit/…`、`reviews/…`、`gpu_trial/…`、`reports/…`、`tasks/…` 均相对于 `metrix/e2b/`。指向 METRIX-E2 撰写、修订、审查与运行时已存在的文件(撰写时的自查、修订记录、审查记录、METRIX-E2 的指令与运行记录)的路径写全,以 `metrix/e2/` 开头(裁决消息 A 部分第 5 项 g)。沿用的 v1b 条文中的相对路径:指本次执行时产生的记录的,相对于 `metrix/e2b/`;指 v1b 或 v1 冻结提交中已存在的文件的,相对于 `metrix/e1-v1b/` 或 `metrix/e1-v1/`(按 v1b 的路径约定)。

## S. 实测依据(原消息 A 部分第 4 项;裁决消息 A 部分第 2、3 项;`metrix/CLAUDE.md` 第 12 节第 1 条)

本协议的检查间隔、转逐步的门槛、步数上限与检查耗时取自下表的记录。SB1、SB2 是 SANDBOX(`metrix/CLAUDE.md` 第 11 节 b 款),**不是证据**,不进任何门槛、比较或结论,只作为定数字的实测依据;METRIX-E2 正式运行的记录保留,其状态(`NOT_REACHED`,ST23)不变。全部数字由 `audit/e2b_ruling_numbers.py` 及其输出 `audit/e2b_ruling_numbers_stdout.txt` 从这些记录算出(依据:实测记录;脚本只做算术);停点 1 时的分析(`audit/e2b_records_analysis.py`、`audit/e2b_compute_estimate.py`、`audit/e2b_position_inventory.py` 及其输出;`reports/STOP_POINT_1_REPORT.md`)保留为记录,其中原消息的 T 与步数上限已被裁决消息取代。

| 记录 | 内容 | 文件 |
|---|---|---|
| SB2 | E2 数据(与本协议相同);种子 707(各阶段各一个运行)、808 与 909(F 阶段 1);A100 80GB PCIe;从第 6 步起每 6 步粗检(480 问,两批交错成批),目标批 a ≥ 0.70 之后每步只对目标批的 240 问打分,第一次 a ≥ 0.80 之后再训练 12 步;没有 Z、RAG | `metrix/sandbox/sb2/results/sb2_result.json`、`sb2_summary.md` |
| METRIX-E2 正式运行 | E2 数据;F 阶段 1 种子 101(REACHED,第 66 步 0.8208)与 202(第 66 步 0.7833、第 69 步 0.8708,OVERSHOOT → ST23);Z 种子 101;每 12 步检查,a ≥ 0.50 之后每 3 步;预检 | `metrix/e2/results/runs/F-stage1-101.json`、`F-stage1-202.json`、`Z-101.json`;`metrix/e2/results/preflight_record.json`、`n_dev_record.json` |
| SB1 | v1b 的数据与 v1b 的批(另一份数据),种子 707;a < 0.50 时每 12 步、之后每 6 步检查;到达后另训练 60 步;复习只做了 4 + 4 | `metrix/sandbox/sb1/results/sb1_result.json` |

| 数 | 实测值(出处) | 用在 |
|---|---|---|
| 相邻两次粗检(6 步)之间 a 的上升 | SB2 阶段 1 最大 0.1875 = 45/240(F-stage1-707 第 30 → 36 步,0.4083 → 0.5958);阶段 2 最大 0.3125 = 75/240(A-seq-707 第 24 → 30 步,0.1708 → 0.4833);阶段 3 只有一个运行(F-cons-707,a_0 = 0.6375 ≥ T) | 转逐步的门槛 T(第 6.2 节;裁决消息 A 部分第 2 项):阶段 1 T = 0.40,0.40 + 0.1875 = 0.5875 < 0.80;阶段 2、3 T = 0.20,0.20 + 0.3125 = 0.5125 < 0.80 |
| 两次检查(12 步)之间 a 的上升(另一份数据) | SB1 阶段 1 最大 0.1708 = 41/240(A-seq 第 48 → 60 步,0.6708 → 0.8417;F 最大 0.1250,第 24 → 36 步;SB1 的 F-replay 阶段 1 与 F-seq 阶段 1 是同一次训练,只计一次);阶段 2 最大 0.5125 = 123/240(A-seq 第 24 → 36 步,0.2208 → 0.7333) | T 的余量:0.40 + 0.1708 = 0.5708 < 0.80(裁决消息 A 部分第 2 项:≥ 0.80 则停下报告;不成立);0.20 + 0.5125 = 0.7125 < 0.80,即使 SB1 的那次 12 步上升全部落在 6 步之内 |
| 逐步检查下相邻两步的上升 Δ1 | SB2 逐步区 143 个:最大 13/240 = 0.0542,第 95 百分位 0.0292;3 步的上升 Δ3 最大 19/240 = 0.0792(125 个) | 不设超调上限(第 6.3 节):逐步检查时 s\* 是第一个 a ≥ 0.80 的步,没有更早可停的步 |
| 逐步检查下第一次 a ≥ 0.80 的值 | SB2 7 个运行:0.8000–0.8208 | 同上 |
| 各阶段第一次检查到 a ≥ 0.80 的步数(同一份数据:SB2 与 METRIX-E2 正式运行) | 阶段 1(F 与 A,6 个运行)最大 75(SB2 F-stage1-707;其余 SB2 F 67、65,A 52,E2 正式 66、69);F-seq 48;A-seq 48;F-rep1 55;F-rep4 69;F-cons 12(各 1 个运行,SB2)。SB2 的 F-seq-707 与 A-seq-707 在第 48 步的粗检越过 0.80,真正的第一步 ≤ 48;E2 正式运行在 a ≥ 0.50 之后每 3 步检查,真正的第一步可能更早 | 步数上限 S_max(第 5.2 节;裁决消息 A 部分第 3 项)≥ 其 2 倍:阶段 1 160 ≥ 150;F-seq 120 ≥ 96;A-seq 120 ≥ 96;F-rep1 150 ≥ 110;F-rep4 200 ≥ 138;F-cons 的阶段 3 60 ≥ 24 |
| 同上(另一份数据,只作参考) | SB1:阶段 1 78(F)、60(A);F-seq 54;A-seq 42;F-replay(每批 4 + 4,对应 F-rep4)126 | 只作参考;F-rep4 的上限 200 是 SB1 该值的 1.59 倍(200 / 126 = 1.587) |
| 检查耗时(秒) | SB2:粗检(480 问,两批交错成批)76 次,平均 15.67、最大 16.43;目标批单独打分(240 问)152 次,平均 8.08、最大 15.08;另一批单独打分(240 问)3 次,平均 7.86、最大 7.93 | 第 13 节:t_coarse = 16.43(最大值),t_fine = 8.08(平均值;另一批的一次打分也按 t_fine 计) |
| 其余耗时常数 | METRIX-E2 正式预检(`metrix/e2/results/preflight_record.json: preflight.measured_seconds`) | 第 13 节 |
| 显存 | SB2 `max_memory_reserved` 最大 47,861,202,944 字节(粗检与 A 的训练步;目标批单独打分 47,123,005,440;另一批单独打分 32,071,745,536;`sb2_result.json: memory_peaks`;设备总显存 85,094,825,984 字节,0.56);SB1 A-seq 57,023,660,032 字节 | 第 13 节硬件一条(只作参照;判定线见段 T 与预检) |
| 阶段 1 起点的 a_0 | N 的 Acq1 = 11/48 = 0.2292(METRIX-E2 正式运行段 1,`metrix/e2/results/n_dev_record.json`) | 第 11.4 节(第一次粗检需上升 0.5708 才到 0.80) |
| 遗忘的量级 | F-seq 阶段 2 第一次检查到 a ≥ 0.80 时 Acq1 的下降:SB1 0.2167(第 54 步;v1b 数据)、SB2 0.1750(第 48 步的粗检);A-seq:SB1 0.2458、SB2 0.4125 | 阳性对照的界限 0.10(第 11.2 节 ST25,沿用 METRIX-E2);第 11.4 节 |
| 阶段 1 之后的批 2 | SB1:阶段 1 终点的 Acq2 F 0.025、A 0.0167,N 0.2125(METRIX-E2 第 S 节) | 第 10.6 节“干扰”一项与第 2.3 节的说明(读法沿用 METRIX-E2) |

SB2 与本协议的不同(SB2 的值因此是依据而不是预演):SB2 的粗检把两批交错成批(本协议两批各自成组,第 6.1 节);SB2 在 a ≥ 0.70 之后才逐步检查(本协议在 T 之后,更早);各阶段除 F 阶段 1 外只有一个种子(707);第一次 a ≥ 0.80 之后另训练 12 步;没有 Z 与 RAG。

## 0. 标识、出处与环境

| 项 | 值 |
|---|---|
| 实验名 | METRIX-E2B;目录 `metrix/e2b/` |
| 起点 | `leotree2020/OpenMythos` 分支 `metrix-e2` 的提交 `45a0c52976aaa5ebb85e4253b555c6af866fc104`(SB2 的结果提交;收到原消息时的最新提交)。条文的来源为 METRIX-E2 的冻结提交 `5d9cd85cc5c48da42571060f4b583b65f3584b1f`(文件头) |
| 撰写分支 | `metrix-e2` |
| 冻结标签名 | `metrix-e2b-frozen`(冻结时由 Owner 推送;Executor 不推送标签) |
| 改动范围 | 只在 `metrix/e2b/` 下新建文件(原消息开头一段)。`metrix/e2/`、`metrix/e1-pilot/`、`metrix/e1-v1/`、`metrix/e1-v1b/`、`metrix/sandbox/`、`metrix/CLAUDE.md` 与两个 agent 定义不改。检查:`git diff --name-only 45a0c52976aaa5ebb85e4253b555c6af866fc104 HEAD -- . ':(exclude)metrix/e2b'` 的输出为空 |

- **模型与输入约定、依赖、库版本**:沿用 v1b 第 0 节,不变(`Qwen/Qwen3-1.7B` @ `70d244cc86ccca08cf5af4e1e306ecf908b1ad5e`;打分输入、D2 打分输入、torch 2.11.0、transformers 5.22.2;依赖锁定沿用 v1b 的 `requirements.lock`)。
- **种子**(与 METRIX-E2 相同;原消息 A 部分第 9 项):`DATA_SEED = 20261206`(METRIX-E2 新设;Task Order 三.2);`CANDIDATE_SEED = 20261129`、`BOOTSTRAP_SEED = 20261130`、`TRAIN_SEEDS = [101, 202, 303]`、`TRIAL_SEED = 909` 沿用 v1b。`rng_rule` 沿用 v1b 第 0 节。全部 purpose 列在 `DATA_MANIFEST.json: seeds.purposes`(第 5.3 节的数据流)。结果不好不得换种子。
- **环境、哈希、checkpoint 的 `state_sha256`、Pilot 解释的适用、确定性设置**:沿用 v1b 第 0 节,不变(一张 A100 80GB,PCIe 或 SXM4;GPU 试跑与正式运行在同一台机器上;`torch.use_deterministic_algorithms(True)`、关闭 TF32、`CUBLAS_WORKSPACE_CONFIG=:4096:8`)。
- **“读取 TEST 数据”的定义**:沿用 v1 第 0 节的定义,适用于本协议的 TEST 来源(第 4 节):(1)`eval_sets.jsonl` 中 `split == "test"` 的行:第 12 节第 10 步(TEST 生成,Owner 批准之后)之前只按行首字节计数,不解码,第 10 步才解码。E2B 的 D1 DEV 是 v1b 的 D1 DEV,取自来源文件的 dev 划分(第 4.2 节)。(2)MMLU 的 `all/test` parquet:第 10 步之前只允许对整个文件求 sha256 与读文件尾的行数。(3)v1b 的 TEST 记录(`metrix/e1-v1b/results/test_details/` 等逐单位 TEST 值)不读取。
- **复用的 v1b 冻结值**:模板(32 个)、锚文本、候选规则、损伤来源(D1 的 `eval_sets.jsonl`、D2 的 MMLU)及其文件哈希、V1 数据的参考哈希,以 v1b 冻结提交下的三个复制的 JSON 为准;本协议的四个 JSON 引用它们,不复制。

## 1. 问题、方向依据与 Non-claims

**问题**(Task Order 第一部分):知识越学越多,不可能每次学新东西都把全部旧知识陪练一遍。E2B 问:按顺序学两批事实时,保住第一批的最低代价是多少,什么时候付这个代价。E2B 给出五种做法(第 5 节)各自的“两批都记住了吗”(Acq1、Acq2)与“花了多少代价”(步数、训练句数、GPU 秒数、对通用能力的损伤),作为 E3 之后任何巩固机制的标尺。

**方向依据**:项目方向文件第 4b 节与第 6 节的基线说明(复习与 RAG 是基线;Task Order 第一部分)。项目方向文件是 Project 文档,不在本仓库中;本协议引用它时,以 Owner 2026-12-06 的修订、冻结与实现消息(`metrix/e2/tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md` A 部分第 6 项)为入库的出处:其第 6 节的基线说明为「复习与 RAG 是最简单的做法。E2 起，任何参数学习机制在报告“更好”之前，都须给出与这两者的比较；不优于它们的机制不加。」(Owner 2026-12-06 10:47 JST 批准);第 4b 节要求 F 与 A 都带进 E2、任何「更好」的结论须同时报告 D1 与 D2、朴素复习基线须有数字。SB1 的使用见第 S 节。

**Non-claims**(无论结果如何都不得推出;Task Order 三.13):

- 只有两批、每批 120 条、一个 1.7B 模型(Qwen3-1.7B)、一种模板(每个关系一个 TRAIN 模板)、3 个种子;结论不推广到更多批、更大的批、其它模型、其它模板或更多种子。
- 复习用的是批 1 的原训练句(与阶段 1 逐字相同);不涉及改写、摘要或生成的复习材料。
- 不涉及第三批及以后的批次,不推出“持续”学习的任何性质。
- 本协议不区分损伤来自学到事实本身,还是来自在模板句上训练(沿用 v1 第 1 节同一句的理由;E2B 没有 S、Y 对照)。
- RAG 的检索库只有 240 句,不代表大库上的检索难度;RAG 对照只说明“不改参数的做法在这个规模上能做到什么”(第 10.8 节)。
- 另:结论只对第 5 节的两个配置(F、A,v1b 的冻结值)、第 6 节的检查与停止规则(阶段内 warmup 后常数学习率;从第 6 步起每 6 步粗检,目标批的 a ≥ T(阶段 1 为 0.40,阶段 2、3 为 0.20)之后每步逐步检查;逐步区内第一次 a ≥ 0.80 即停;粗检中出现 a ≥ 0.80 为 COARSE_JUMP;第 5.2 节的 S_max)与本协议的事实类型成立,不推广到其它学习率、λ、复习比例或训练长度。bootstrap 的区间不含训练种子之间的变化(以“三个种子同方向”的要求处理,第 10.2 节)。
- 候选沿用 v1b(同关系、同 stratum、同暴露类别的其它 fact 的答案),批 2 问题的干扰项中有批 1 的答案,反之亦然(第 2.3 节的数量);阶段 1 之后 Acq2 低于 N、各做法的 Acq1 的变化,都有一部分来自这种跨批的候选竞争,不全是“遗忘”或“干扰”本身。
- **披露**(原消息 A 部分第 9 项):检查与停止规则(第 6 节)是在看过 METRIX-E2 正式运行中种子 101、202 的 DEV 曲线(`metrix/e2/results/runs/`)与 SB2 的 DEV 曲线(`metrix/sandbox/sb2/results/`)之后修改的;TEST 从未生成;数据、种子(101、202、303)、五种做法、参照、主比较族、匹配、统计方法与 METRIX-E2 冻结时相同。E2B 的数据文件与 METRIX-E2 的参考哈希相同,TEST 在 E2B 中第一次也是唯一一次生成。

**范围外**:第三批及以后;复习比例、复习材料与 F-cons 时机的调参;F-cons 以外的任何巩固机制(Growth、learned controller、agent 等);大库检索;模型结构改动;题目加难;NONE / 拒答任务。

## 2. 事实数据

### 2.1 生成器与规模

沿用 v1b 第 2 节(即 v1 第 2.1–2.5 节:规模 320 = 240 learned + 80 unread;8 个 cell 各 30 + 10;名字生成;每条 fact 的文本;32 个模板;候选),只改四处(Task Order 三.2):

1. `DATA_SEED = 20261206`;purpose 字符串不变(`names:<relation>:<stratum>:entity` / `:answer`)。
2. fact_id 为 `E2-<L|U>-<relation>-<nat|rnd>-<两位序号>`(前缀 `E2`;与 Pilot 的 `E1P`、V1 的 `E1V1` 不相交)。
3. **已接受集合在第一次抽取之前放入 Pilot 的 320 个与 V1 的 640 个字符串**(v1 第 2.2 节第 3 处改动的同一做法,另加 V1):Pilot 的 160 条 fact 按 v1 第 2.2 节重新生成(规范化 SHA-256 必须等于 `406c8801c5b69ed235cbe516658ad9ee3e3a8cfe8e4e348a0c1fd7952f2e6b97`),V1 的 320 条 fact 按 v1 第 2.2 节重新生成(必须等于 `0fc5ad819500e8a9f56771405af67d0fa71bafabba25bf8f4c3e5b6d684e01f4`),否则 ST12;放入顺序为 Pilot 的字符串、再 V1 的字符串(各按 fact 顺序,entity 先于 answer)。
4. E2B 不生成 `train_S.jsonl`、`train_Y.jsonl`(E2B 没有 S、Y)。

候选沿用 v1 第 2.5 节(`CANDIDATE_SEED = 20261129`,purpose `cand:<fact_id>`;池为同关系、同 stratum、同暴露类别的其它 fact 的答案,learned 29 个、unread 9 个);暴露匹配在 `train_F.jsonl` 上检查,违规数必须为 0。锚文本沿用 v1b(同一组 512 篇,规范化 SHA-256 `2089e656819d1fe0f6ececcc26e5cade09ee80a92c50e7c8f607fa4e0ef46da5`)。

**复现**(METRIX-E2 撰写时,`metrix/e2/audit/e2_selfcheck.py` 及其输出 `metrix/e2/audit/e2_selfcheck_stdout.txt`;两次生成逐字节一致):

| 内容 | 规范化 SHA-256 |
|---|---|
| E2 facts(fact 列表;比对方法沿用 v1 第 2.2 节) | `ecaf8719509e02ec4590d8c151e3a4aeda8ac71e831defaf14507d17a935cdbb` |
| `facts.jsonl` | `87470d2dfcd547f2c0c56e320c39989b8b6d6efebf10e82a56033e86dd2a5b84` |
| `train_F.jsonl`(240 句) | `374a759ced0e79c90703f1937856a64cae52b14b66516a74b9eb32b3e1e2b096` |
| `dev_qa.jsonl`(640 问) | `d2f91fb395cfca1a4caa2a47cdb55806e9390a54da4ad026d89853aa414b59fa` |
| `candidates.json` | `9a74a130148bba649000c591c9518087c0830c9c19e5f140eecfad96e4bb368d` |
| `anchor_text.jsonl` | `2089e656819d1fe0f6ececcc26e5cade09ee80a92c50e7c8f607fa4e0ef46da5`(与 v1b 相同) |

各 cell 的抽取次数(entity 40–116 次,answer 79–324 次,均远低于 20,000)见自查输出第 2 部分。640 个 E2 字符串两两不同。

### 2.2 与 Pilot、V1 的 fact 不相交(Task Order 第四部分第 2 项)

可执行检查 **L7**(第 3 节):对 Pilot 与 V1 各算一次 v1 第 2.7 节的 (a)(b)(c)(小写相同的字符串数;与同 stratum 字符串触发 reject_if 的个数;fact_id 交集),L7 = 六项之和,上限 0。撰写时:对 V1 (a) 0、(b) 0、(c) 0;对 Pilot (a) 0、(b) 0、(c) 0;另报:与 V1、Pilot 完全相同的 (entity, relation, answer) 三元组 0 个,区分大小写相同的字符串 0 个(自查输出第 4 部分)。第 2.1 节第 3 处改动使 (a)(b) 在生成时就成立,检查仍然执行。

### 2.3 两批(Task Order 三.2)

- **规则**:240 条 learned fact 按 `facts.jsonl` 顺序;在每个 stratum(natural、random)内交替分给批 1 与批 2,该 stratum 的第一条给批 1;每批的清单按 `facts.jsonl` 顺序。由于每个 (relation, stratum) cell 的 30 条 learned fact 在 `facts.jsonl` 中连续且为偶数条,每批在每个 cell 中各 15 条。
- **清单与哈希**:`SPLIT_MANIFEST.json: batches`(批 1、批 2 的 fact_id 清单;每批的 sha256 = 该清单的规范化 JSON 的 SHA-256)。撰写时:批 1 `16c500ac98427f241676c884357c45d712bc9e2f49c098061992019246557706`,批 2 `a4b3374a5039163d0ff07f6417e9a6e8cbf022bb9490259743aa937a563bdd0b`。
- **自查**(第四部分第 1 项):两批各 120 条;8 个 (stratum, relation) cell 各 15 条,两批构成相同;交集 0;并集 = 240 条 learned fact。
- **训练句**:批 b 的训练句 = `train_F.jsonl` 中属于批 b 的 120 行,按 `train_F.jsonl` 的行序(行号 0..119 为第 5.3 节数据流的行号)。
- **DEV 与 TEST 的问句**按 fact 所属的批分开计分(第 6 节、第 9 节);unread 的 80 条 fact 不分批。
- **跨批干扰项**(信息,不是门槛;自查输出第 3 部分):批 2 的 120 条 fact 中,3 个干扰项里有 0、1、2、3 个是批 1 答案的 fact 分别为 9、56、41、14 条;批 1 中分别为 17、39、45、19 条。

### 2.4 生成的文件

非 TEST:`facts.jsonl`、`train_F.jsonl`、`dev_qa.jsonl`、`candidates.json`、`anchor_text.jsonl`、`general_dev.jsonl`(D1 DEV)、`d2_dev.jsonl`(D2 DEV)。TEST(第 12 节第 10 步才允许生成):`test_qa.jsonl`、`general_test.jsonl`(D1 TEST)、`d2_test.jsonl`(D2 TEST)。字段与生成规则沿用 v1(`metrix/e1-v1b/DATA_MANIFEST.json: files` 的格式),参考哈希见本目录 `DATA_MANIFEST.json: files` 与 `DAMAGE_MANIFEST.json`;第 12 节第 1 步生成的文件的规范化 SHA-256 必须等于参考哈希,否则 ST12(`general_dev.jsonl` 的参考哈希为 v1b 的 `e8350160464963e684e0c58826d53250dec4de366a716d3111aa8ec5089ce281`,第 4.2 节)。

## 3. Split 与泄漏契约

TRAIN / DEV / TEST 的划分沿用 v1b 第 3 节(即 v1 第 3 节:learned fact 1 条 TRAIN 陈述句、2 条 DEV QA、3 条 TEST QA;unread fact 2 条 DEV QA、3 条 TEST QA;四个模板集合两两不交;模板冻结)。泄漏检查 L1–L8 沿用 v1 第 3 节的定义与上限,改动如下:

| 编号 | E2B 的规则(与 v1 不同之处) | 上限 | 撰写时(DEV 部分) |
|---|---|---|---|
| L1、L2 | 不变(同一组 32 个模板) | 0;≤ 0.25 | 0;0.2 |
| L3a | 80 个 E2 unread fact 的 160 个字符串在 `train_F`、`anchor_text` 中的出现次数(E2B 没有 `train_S`、`train_Y`) | 0 | 0 |
| L3b、L4、L5 | 不变(对象为 E2 数据;L4 的语料为 `train_F` 与 `anchor_text`) | 0 | 0;0(640 个 DEV 问句);0 |
| L6 | 不变,比较对象为 E2B 的 `general_dev.jsonl`、`general_test.jsonl`、`d2_dev.jsonl`、`d2_test.jsonl`;D1 TEST:生成时在排除触发 L8 的窗口之后排除触发 L6 的窗口(第 4.2 节),TEST 计数在保留的窗口上计算,须为 0(Executor 与 data-auditor 各自计算,两者一致;否则 ST10) | 0 | D2 DEV 0;D1 DEV 0(修订时,`metrix/e2/audit/e2_rev_d1dev_check_stdout.txt`;第 12 节第 1 步重算) |
| L7 | 第 2.2 节:对 Pilot 与对 V1 各算 (a)(b)(c),六项之和 | 0 | 0 |
| L8 | 以 E2 的 640 个字符串为对象(规则不变),比较对象为 E2B 的四个损伤评测集;D1 TEST:生成时先排除触发 L8 的窗口(第 4.2 节),TEST 计数在保留的窗口上计算,须为 0(Executor 与 data-auditor 各自计算,两者一致;否则 ST10) | 0 | D2 DEV 0;D1 DEV 0(修订时,640 个 E2 字符串,`metrix/e2/audit/e2_rev_d1dev_check_stdout.txt`;第 12 节第 1 步重算) |

时机沿用 v1 第 3 节:L1–L8 的 DEV 部分在第 12 节第 1 步运行(ST1);L3a–L5 涉及 TEST 的部分在 `test_qa.jsonl` 生成之后、L6、L8 的 TEST 部分在 `general_test.jsonl`、`d2_test.jsonl` 生成之后运行,由 Executor 与 data-auditor 各自计算,只输出计数,两者须一致(ST10)。

## 4. 损伤评测集(Task Order 三.3)

### 4.1 定义

D1(`D1-all`、`D1-diff`、`D1-same` 与逐领域值)、D2、D2c 的定义沿用 v1b 第 7.1 节,不变(D1 窗口为本协议分词器切分后的前 256 个 id;D2 题面、字母打分与 `Acc_D2`;D2c 由字母分数算出)。E2B 中它们都是**次要指标**(第 10.4 节):只报告点估计与 95% 区间,没有 Gate D、margin 与结论词。

### 4.2 排除与重抽(全部为数值;自查输出第 6 部分)

需要排除的条目:D2 DEV 排除 v1(= v1b)DEV 用过的条目;D2 TEST 排除 Pilot、v1b 的 TEST 与 DEV 中出现过的全部条目;D1 TEST 只取从未用过的行(第 125–199 行,与 Pilot、v1b 的 TEST 与 DEV 都不相交,第 10 步核对),在这些行的窗口中依次排除触发 L8(640 个 E2 字符串)的窗口、触发 L6 的窗口,保留其余全部,不重抽、不补充(Owner 2026-12-06 停点 1 的裁决,`metrix/e2/tasks/E2_STOP1_RULING_OWNER_MESSAGE.md` A 部分第 2 项)。D1 DEV 不排除、不重抽,直接沿用 v1b 的 D1 DEV(DEV 可以重复使用,只有 TEST 不可;Review Gate 2026-12-06,修订第 4 项;Task Order 中「排除 v1 / v1b 的 DEV」对 D1 的 DEV 不再适用)。v1 没有生成过 TEST(v1 的运行在选择冻结记录处结束);v1b 的 DEV 与 v1 相同,v1b 的 TEST 按 v1 第 7.2 节的规则生成(文件 SHA-256:`general_test.jsonl` `cbbc5b567f8b22be89adfcffb4187808bffa54feeb8a5553978dceca2061d2f5`,`d2_test.jsonl` `d55fae41f9c544fc60fb593a99538b46b8d95da18daab855735b9e1f8a4841d5`,`metrix/e1-v1b/results/st10_record.json: files`)。行的位置 = 该领域、该 split 的行在 `eval_sets.jsonl` 中按文件顺序的序号(0 起),只由行首字节确定。

| 集合 | 来源与可用量(撰写时) | E2B 的规则 | E2B 的数量 |
|---|---|---|---|
| D1 DEV `general_dev.jsonl` | `eval_sets.jsonl`(v1b 的来源与哈希)。`split == "dev"` 每个领域 100 行,全部是 v1 DEV(= v1b DEV;Pilot DEV 为其前 25 行) | **沿用 v1b 的 D1 DEV**:同样的行、同样的窗口、同样的参考哈希,不重新抽(Review Gate 2026-12-06,修订第 4 项)。第 12 节第 1 步按 v1 第 7.2 节 D1 DEV 的规则(每个领域全部 100 个 dev 行,按文件顺序;窗口同 v1;依次排除触发 L8(V1 字符串)、触发 L6 的窗口)生成,其规范化 SHA-256 必须等于 v1b 的参考哈希 `e8350160464963e684e0c58826d53250dec4de366a716d3111aa8ec5089ce281`(否则 ST12);再对它计算 E2B 的 L6、L8(第 3 节;超限 → ST1) | 每个领域 100,共 400(与 v1b 相同)。修订时(CPU;`metrix/e2/audit/e2_rev_d1dev_check.py` 及其输出):按上述规则重新生成,哈希等于 `e8350160…`,排除 0 个;E2B 的 L8(640 个 E2 字符串)0,L6 0 |
| D1 TEST `general_test.jsonl` | 同上。`split == "test"` 每个领域 200 行:第 0–24 行为 Pilot TEST;v1b TEST 为第 25 行起保留的前 100 个窗口(没有排除时即第 25–124 行);第 125–199 行(每个领域 75 行)从未被任何 TEST 或 DEV 使用 | 第 10 步先按 v1 第 7.2 节的规则重新生成 v1b 的 `general_test.jsonl`(用 V1 字符串、锚文本与 V1 DEV 窗口),其 SHA-256 必须等于 `cbbc5b56…`(否则 ST10),得到 v1b TEST 用过的行;核对 E2B D1 TEST 的行(第 125–199 行)与这些行不相交(相交 → ST10)。然后每个领域,第 125–199 行按文件顺序取窗口,窗口同 v1;依次排除触发 L8(640 个 E2 字符串)的窗口、触发 L6 的窗口,保留其余全部;不重抽、不补充(Owner 2026-12-06 停点 1 的裁决 A 部分第 2 项;取代修订第 4 项的「全部使用、不排除」)。记录每个领域的排除数与被排除行的位置(`results/st10_record.json`)。任一领域保留的窗口数 < 60 → ST10。保留的窗口上 E2B 的 L6、L8 的 TEST 计数须为 0(第 3 节;Executor 与 data-auditor 各自计算,两者一致;不为 0 或不一致 → ST10)。D1 的各项数值在保留的窗口上按原公式(第 4.1 节)计算,报告中写明每个领域的窗口数 | 每个领域 60 至 75,共 240 至 300(保留的窗口;< 60 → ST10) |
| D2 DEV `d2_dev.jsonl` | MMLU `all/validation`(v1b 的 revision 与哈希)1,531 行;v1 DEV(= v1b DEV)用了 800 行(`metrix/e1-v1b` 的 `d2_dev.jsonl`,SHA-256 `f40c146a…`,其 `source_row`),可用 731 行 | 行号 0..1530 用 `rng_rule(20261206, "d2:mmlu:validation:order")` 做一次 `shuffle`;按此顺序依次跳过 v1 DEV 的行,排除不是恰好 4 个选项或答案不在 0–3 的题、触发 L8(E2 字符串)、触发 L6、题面与某个 V1 DEV 题面相同的题;取前 700 题;记录格式沿用 v1 | 700(v1b 为 800)。撰写时:731 行中排除 2 题(题面与 V1 DEV 题面相同),合格 729,取 700(用到打乱顺序的第 1,465 位);规范化 SHA-256 `977d45060e284a561d8e76dc75c326f1e8df31e9e9b216238264f5037ffc659a`;L6 0,L8 0 |
| D2 TEST `d2_test.jsonl` | MMLU `all/test`(v1b 的 revision 与哈希)14,042 行(文件尾的行数,v1 记录);v1b TEST 用了 800 题,可用至多 13,242 行 | 第 10 步先按 v1 第 7.2 节重新生成 v1b 的 `d2_test.jsonl`,其 SHA-256 必须等于 `d55fae41…`(否则 ST10),得到其 `source_row` 与题面。行号 0..14041 用 `rng_rule(20261206, "d2:mmlu:test:order")` 做一次 `shuffle`;依次跳过 v1b TEST 的行,排除不是恰好 4 个选项或答案不在 0–3 的题、触发 L8、触发 L6、题面与某个 E2B DEV、V1 DEV 或 v1b TEST 题面相同的题;取前 700 题;不足 → ST10 | 700 |

**规模**(Task Order 三.3:不足以维持 v1b 的规模时如实写出):D1 DEV 沿用 v1b 的 400 个窗口(每个领域 100);D1 TEST 只剩每个领域 75 行没有用过,依次排除触发 L8、L6 的窗口后保留其余全部(每个领域 60 至 75,共 240 至 300;v1b 为 100;任一领域 < 60 → ST10)。D2 DEV 只剩 731 行,取 700(余 31 行用于排除);D2 的 DEV 与 TEST 数量相同(沿用 v1 第 7.2 节的理由)。精度:D2 700 题时 `Acc_D2` 的抽样标准误约 0.019(正确率 0.5 时);E2B 中损伤只报告点估计与区间,不设门槛。

**v1b TEST 的重新生成**:第 10 步为确定 v1b TEST 用过的行而重新生成 v1b 的两个 TEST 文件,要解码 v1b 的 TEST 行;这在 E2B 的 TEST 生成步骤内、Owner 对 E2B TEST 生成的批准入库之后进行,只用于排除,生成的 v1b 文件只与 v1b 的记录比对哈希,不评测(Review Gate 2026-12-06 接受,修订第 7 项)。

## 5. 做法、阶段与数据流

### 5.1 配置与训练契约

- **F**:全部参数可训练;learning rate 3e-5,weight decay 0.0(v1b 第 4 节)。**A**:F 的损失加 λ · KL(p_base ‖ p_θ),learning rate 1e-4,λ = 1.0,锚文档、KL 的计算与精度沿用 v1b 第 4 节;**base 在两个阶段都是 N**(Task Order 三.6)。
- **训练契约**:沿用 v1b 第 11 节(AdamW (0.9, 0.999, 1e-8);一条陈述句一个序列,其后接 `<|endoftext|>`,右侧补齐;按 token 加权的 CE;梯度累积 1;梯度裁剪 1.0;bf16 autocast、主权重与优化器状态 FP32;检查与评测 FP32),改动如下(Task Order 三.5):
  - **每个阶段**(阶段 1、2、3)新建优化器(状态为空),学习率重新 warmup:`lr(s) = peak · s / 30`(s ≤ 30),`lr(s) = peak`(s > 30),s 为**该阶段内**的优化器步号,从 1 起;其余超参不变。
  - batch:每步 8 条陈述句(组成见第 5.3 节)。
  - A 的锚文档调度:该阶段第 s 步用第 (4s + i) mod 512 篇,i = 0..3(s 为阶段内步号;公式沿用 v1b)。
  - checkpoint:只在第 6.3 节规定之处保存完整 FP32 `state_dict` 与 `state_sha256`;不保存优化器状态(每个阶段新建优化器);不删除任何 checkpoint。

### 5.2 阶段与五种做法

| 做法 | 阶段 1 | 阶段 2 | 阶段 3 | 终点 |
|---|---|---|---|---|
| (F 的阶段 1,共用) | F;只用批 1 的训练句(每步 8 句);到 Acq1 ≥ 0.80 的第一次检查即停,S_max = 160;在停止步保存 checkpoint | — | — | — |
| F-seq | 共用 F 的阶段 1 | F;只用批 2(每步 8 句);到 Acq2 ≥ 0.80 即停,S_max = 120 | — | 阶段 2 的停止点 |
| F-rep4 | 共用 F 的阶段 1 | F;每步 4 句批 2 + 4 句批 1;到 Acq2 ≥ 0.80 即停,S_max = 200 | — | 阶段 2 的停止点 |
| F-rep1 | 共用 F 的阶段 1 | F;每步 7 句批 2 + 1 句批 1;到 Acq2 ≥ 0.80 即停,S_max = 150;记录每条批 1 fact 被取到的次数 | — | 阶段 2 的停止点 |
| F-cons(先学后巩固) | 共用 F 的阶段 1 | 即 F-seq 的阶段 2(共用,不重复训练) | F;只用批 1(每步 8 句);到 Acq1 ≥ 0.80 即停,S_max = 60 | 阶段 3 的停止点 |
| A-seq | A;只用批 1;到 Acq1 ≥ 0.80 即停,S_max = 160;保存 checkpoint | A;只用批 2;到 Acq2 ≥ 0.80 即停,S_max = 120 | — | 阶段 2 的停止点 |

种子 101、202、303;每个 (做法, 种子) 一条记录。F-cons 的阶段 2 从 F-seq 同一种子的阶段 1 checkpoint 出发,即 F-seq 的阶段 2;F-cons 的阶段 3 从 F-seq 同一种子的终点 checkpoint 出发(第 7 节)。S_max 的依据见第 S 节(原消息 A 部分第 3 项,经裁决消息 A 部分第 3 项替换)。训练到 S_max 为止,不在 S_max 处另加检查(裁决消息 A 部分第 5 项 a):逐步区内 S_max 总是检查步;粗检区内 S_max 不一定是检查步(160、200 不是 6 的倍数,粗检区内最后一次粗检在第 156、198 步;粗检区内到 S_max 仍没有转逐步,说明 a 一直 < T < 0.80)。

### 5.3 数据流(样本顺序)

- **流的定义**:对一组 n 行与每步取 m 行,流 = 排列 P_1、P_2、… 依次相接,`P_k = list(range(n))` 经 `rng_rule(TRAIN_SEED, <purpose,其中 <k> 换为 k>).shuffle` 打乱;第 s 步取流中第 (s − 1)·m 至 s·m − 1 个位置的行。m 整除 n 时,这与 v1b 的“每遍一次全排列、批为排列的连续切片”(解释 B3)相同;m 不整除 n 时(F-rep1 的批 2 部分,m = 7)一步可跨越两个排列,同一行在一步中出现两次是允许的,按两条序列计。
- **各部分的流**(n = 120;行号为第 2.3 节该批训练句的行号):

  | 用途 | 行 | m | purpose |
  |---|---|---|---|
  | 阶段 1(F 与 A-seq) | 批 1 | 8 | `e2:stage1:order:<k>` |
  | 阶段 2 的批 2 部分(F-seq、F-cons、A-seq:8;F-rep4:4;F-rep1:7;Z:8) | 批 2 | 8、4 或 7 | `e2:stage2:order:<k>` |
  | 阶段 2 的复习部分(F-rep4:4;F-rep1:1) | 批 1 | 4 或 1 | `e2:replay:batch1:<k>` |
  | 阶段 3(F-cons) | 批 1 | 8 | `e2:stage3:order:<k>` |

  同一种子的各做法用同一组 purpose,所以 A-seq 的阶段 1 与 F 的阶段 1 读同样顺序的批 1 句子,各做法阶段 2 的批 2 部分是同一个流(每步取的行数不同)。GPU 试跑用 `TRIAL_SEED = 909`。
- **一步的组成**:批 2 部分在前,复习部分在后,共 8 条序列一起前向与反向;损失为全部 8 条序列的非补齐目标位置的 token 加权平均(v1b 解释 B4),复习句与新句不另加权。
- **F-rep1 的取到次数**:阶段 2 停止时,每条批 1 fact 在阶段 2 中被取到的次数(由流与停止步决定)写入该次训练的记录。自查(第四部分第 4 项,`metrix/e2/audit/e2_selfcheck_stdout.txt` 第 7 部分;种子 101、202、303 与 909 相同):第 60 步时 60 条各 1 次、60 条 0 次;第 120 步时 120 条各 1 次;第 240 步时 120 条各 2 次。F-rep4(每步 4 句)在第 60、120、240、360 步时每条各 2、4、8、12 次。第 60 步时三个种子都取到过的批 1 fact 为 18 条。F-rep1 的批 2 部分在 240 步内一步中出现同一行的步数:种子 101、202、303 为 0,909 为 1。因此:F-rep1 在第 120 步之前停止时才有“没被取到过”的批 1 fact(第 10.7 节)。

## 6. 学习量检查、到达与停止

### 6.1 Acq1 与 Acq2

`Acq1(m) = Acc(m, DEV-QA, 批 1 的 120 条 fact)`(240 问 × 4 候选),`Acq2(m)` 同样对批 2;打分方式与 `Acc` 的定义沿用 v1b 第 5 节(v1 第 5 节;并列判为错;Score 为答对问句数 / 问句数,Acc 为 Score 之和 / fact 数)。**检查的三种打分**(原消息 A 部分第 1 项;裁决消息 A 部分第 1 项,即停点 1 报告的提议 P1):

- **粗检**:对 480 个 learned DEV 问句打分一次,两批各自作为一组(批 1 的 240 问一组、批 2 的 240 问一组),得到 Acq1 与 Acq2。
- **逐步检查**:只对目标批(第 6.2 节)的 240 问作为一组打分,得到 a。
- **另一批的打分**:逐步区内 s\*(第 6.3 节)的逐步检查之后,在同一参数上对另一批的 240 问作为一组打分一次;不参与任何判定。s\* 的逐步检查与这次打分合成该阶段的**终点检查**(Acq1、Acq2 与 240 条 learned fact 的 Score);COARSE_JUMP 的那次粗检本身就是终点检查(第 6.3 节第 3 条)。
- **组**:一组只含一批的问句,按 `dev_qa.jsonl` 的顺序;一组的打分只由该组的问句与参数决定。因此同一参数下,粗检中某批的那一组、该批的逐步检查、终点检查中该批的打分是同一计算,分数逐元素相等(原消息 C 部分第 4 项 (3),经裁决消息 A 部分第 1 项修改)。

三种打分的执行方式(`model.eval()`、`no_grad`、FP32、不改变参数、梯度、优化器状态与任何随机流)沿用 v1b 第 6.3 节。检查的值是 1/240 的整数倍的精确有理数(`fractions.Fraction`,v1b 第 6.4 节第 9 条)。

### 6.2 检查间隔与转逐步(原消息 A 部分第 1 项;T 按裁决消息 A 部分第 2 项)

每个阶段的**目标批**:阶段 1、3 为批 1(a = Acq1),阶段 2 为批 2(a = Acq2)。三个阶段用同一结构;q 为阶段内步号:

- **粗检区**:从第 6 步起每 6 步一次粗检(q ∈ {6, 12, 18, …};第 6.1 节)。
- **转逐步**:某次粗检中目标批的 a ≥ T(且 a < 0.80;粗检中 a ≥ 0.80 按第 6.3 节第 3 条)之后,从下一步起每 1 步一次逐步检查,直到停止;转入之后不再转回,不论 a 是否回落,也不再粗检。**T:阶段 1 为 2/5 = 0.40(a ≥ 96/240);阶段 2、3 为 1/5 = 0.20(a ≥ 48/240)**;按精确有理数判定(裁决消息 A 部分第 5 项 h)。依据见第 S 节。
- **阶段起点**:a_0 ≥ 0.80 → 该阶段训练 0 步(第 6.3 节第 5 条,照旧);T ≤ a_0 < 0.80 → 从第 1 步起逐步检查,不做粗检;a_0 < T → 从粗检区开始。
- **步数上限**:训练到 S_max(第 5.2 节)为止;不在 S_max 处另加检查(裁决消息 A 部分第 5 项 a)。

**阶段开始时的 a**(METRIX-E2 第 6.2 节的读法;来源不变):a_0 = 起点参数上目标批的检查值,取已有的记录,不另打分:阶段 1 为 N 在段 1 完整 DEV 评测中的 Acq1;阶段 2 为同一种子阶段 1 终点检查的 Acq2;阶段 3 为同一种子 F-seq 终点检查的 Acq1(起点 checkpoint 与这些检查的参数相同,第 7 节 E2、E3;终点检查按第 6.1 节有两批的值,裁决消息 A 部分第 1 项)。a_0 用于上面的“阶段起点”一条与第 6.3 节第 5 条。这一读法 Review Gate 2026-12-06 接受(修订第 1 项)。

### 6.3 到达与停止(原消息 A 部分第 2 项;精确有理数沿用 v1b 第 6.4 节第 9 条)

对每个阶段:

1. **s\*** = 逐步区内第一次满足 a_q ≥ 0.80 的逐步检查步 q;状态 REACHED,不设超调上限(原消息 A 部分第 2 项 a;依据见第 S 节)。在 s\* 的逐步检查之后:对另一批打分一次(第 6.1 节),保存 checkpoint(`state_sha256`,保存前按 ST18 检查磁盘),当场做一次完整 DEV 评测(第 9 节;不改变训练状态),然后停止该阶段。
2. **NEVER**:训练到 S_max 为止的检查都没有 a_q ≥ 0.80 → 该阶段为 NOT_REACHED,原因 NEVER;不保存 checkpoint,不做完整评测(原消息 A 部分第 2 项 c;不在 S_max 处另加检查,裁决消息 A 部分第 5 项 a)。
3. **COARSE_JUMP**:粗检(不在逐步区)中出现 a ≥ 0.80 → 该阶段为 NOT_REACHED,原因 COARSE_JUMP,在该次粗检的步停止该阶段(原消息 A 部分第 2 项 b);checkpoint 照常保存、照常做完整 DEV 评测并记录,不参与比较(裁决消息 A 部分第 5 项 b)。后果与 METRIX-E2 的 OVERSHOOT 相同:F 的阶段 1 → ST23;F-seq 的阶段 2 → ST26;其余做法:该做法不可比较(做法内提前结束,见下)。
4. 第 1、5 条的情形为 **REACHED**,第 2、3 条为 NOT_REACHED;每个阶段以其中一条结束。METRIX-E2 的 OVERSHOOT 状态与超调容差 τ_OS 在本协议中删除(原消息 A 部分第 2 项 d)。
5. **起点已到达**:a_0 ≥ 0.80(第 6.2 节)→ 该阶段训练 0 步,s\* = 0,终点 = 起点 checkpoint,状态 REACHED(没有训练);不另保存 checkpoint、不另做完整评测、不另打分,记录引用起点的记录(F-cons 的阶段 3:F-seq 的终点)。这一读法 Review Gate 2026-12-06 接受(修订第 1 项)。
6. 只用检查的值 a_q 判定;损伤的数值不参与;完整评测重新算出的 Acq1、Acq2 与检查值并列记录,只报告(v1b 第 6.4 节第 8 条)。

**种子与做法的状态**:一个种子在一种做法中为 REACHED,当且仅当该做法在该种子上的每个阶段都为 REACHED(F-seq、F-rep4、F-rep1:共用的 F 阶段 1 与各自的阶段 2;F-cons:共用的 F 阶段 1、F-seq 的阶段 2 与自己的阶段 3;A-seq:A 的阶段 1 与阶段 2)。三个种子都为 REACHED,该做法才**可比较**。

**做法内提前结束**(Task Order 三.10d):某做法有种子在某阶段为 NEVER 或 COARSE_JUMP → 该做法不可比较,该做法尚未运行的种子(按 101、202、303 的顺序)不再运行,记为 NOT_RUN(写明触发的种子、阶段与原因),其余做法继续。A-seq 的某个种子的阶段 1 不是 REACHED 时,该种子的阶段 2 不运行(记为 NOT_RUN),A-seq 不可比较(Task Order 三.10a)。F-seq 不可比较 → ST26。F 的阶段 1 有种子不是 REACHED → ST23。

## 7. 共用与相等性核对(Task Order 三.6)

- **共用**:同一种子下,F-seq、F-rep4、F-rep1 的阶段 2 与 Z 都从同一个 F 阶段 1 checkpoint 出发(重载,不重新训练阶段 1);F-cons 的阶段 2 就是 F-seq 的阶段 2(其步数、检查值、终点与完整评测都是 F-seq 的,记录中引用 F-seq 的记录,不复制数值),F-cons 的阶段 3 从 F-seq 的终点 checkpoint 出发。
- **依据**:同配置、同种子、同数据流、同代码、同设备时,训练是确定的:确定性设置沿用 v1b 第 0 节;检查与完整评测不改变参数、优化器状态与随机流(v1b 第 6.3 节);v1b 的复评与重载核对(G0.8、G-D4)在同样设置下逐单位相等。因此每种做法单独重跑阶段 1 得到的参数与共用的 checkpoint 逐位相同,共用只节省 GPU 时间,不改变任何数值;F-cons 的阶段 2 同理。
- **实现阶段须做的相等性核对**(由程序执行):
  - (E1)GPU 试跑(第 12 节段 T):F 的阶段 1 以种子 909 从新加载的 base 训练 12 步两次(第一次在第 6、12 步粗检并在第 7–11 步强制做目标批的逐步检查,第二次不检查;原消息 A 部分第 6 项、裁决消息 A 部分第 5 项 d),两次结束时的 `state_sha256` 必须相同;否则 ST20。
  - (E2)每次重载 checkpoint(阶段 2 的起点、F-cons 阶段 3 的起点、Z、TEST 评测)都重算 `state_sha256`,必须等于保存时的值;否则 ST27。
  - (E3)每条阶段 2(含 Z)的训练记录写明起点 checkpoint 的 `state_sha256`,必须等于同一种子 F 阶段 1 记录中的值(A-seq:A 阶段 1 的值);F-cons 的阶段 3 记录写明起点 checkpoint 的 `state_sha256`,必须等于同一种子 F-seq 终点的值;选择冻结记录逐项核对;否则 ST27。
  - (E4)Z 的相等性(第 8 节)。

## 8. 参照(不训练)

- **N**:未训练的底座(第 0 节的冻结 revision)。在段 1 做一次完整 DEV 评测,另做 TRAIN 闭卷(v1 第 5 节 `Acc_CB`,240 × 4,只用于第 11.1 节的条件);TEST 在批准之后。
- **RAG**(Task Order 三.7):底座不改参数。
  - 检索库:`train_F.jsonl` 的全部 240 句(两批),库序号 = 行号。
  - 词集:`words(x)` = `x.lower()` 中极长的 ASCII 小写字母与数字串的集合(正则 `[0-9a-z]+`)。
  - 打分:`score(q, d) = |words(q) ∩ words(d)|`;按 score 降序、库序号升序排序,取前 4 句(不设分数下限;unread 问句同样取 4 句)。
  - 提示拼接:user 回合的内容 = 4 句按名次依次各接一个 `"\n"`,再接一个 `"\n"`,再接问句原文,即 `d_1 + "\n" + d_2 + "\n" + d_3 + "\n" + d_4 + "\n" + "\n" + q`;之后与原方式完全相同(v1 第 0 节的问答输入:chat template、单个 user 回合、不加 system prompt、`add_generation_prompt=true`、`enable_thinking=false`;助手回合以 `The answer is` 开头,只对 `" " + c` 打分;4 个候选与 `candidates.json` 相同)。
  - 报告(只报告):RAG 在 DEV 与 TEST 上的 Acq1、Acq2 与 unread 的准确率。RAG 的 D1、D2 损伤**按定义为 0**(参数不变,D1、D2 的输入不经检索),不测量。
  - 撰写时(只检索,不用模型;自查第 8 部分):DEV 的 480 个 learned 问句中,本 fact 的训练句排第 1 的 480 个、在前 4 句中的 480 个;640 个问句中有 618 个在第 4 名处有并列(按库序号决定);拼接后的输入 token 数为原方式的 2.76 倍(κ,第 13 节)。
- **Z(阴性对照,不进任何比较)**:每个种子,从 F 阶段 1 的 checkpoint 出发(重载,核对 E2),按 F-seq 阶段 2 的流程(新优化器、warmup、该种子批 2 的流、检查)以 learning rate 0 训练 30 步;在第 6、12、18 步(与第 6.2 节的粗检步一致)各做一次粗检(两批各一组,第 6.1 节;原消息 A 部分第 6 项、裁决消息 A 部分第 5 项 c)。条件:(i)第 30 步之后每个参数张量与阶段 1 checkpoint 的对应张量数值相等(`torch.equal`;−0.0 与 +0.0 视为相等);(ii)三次检查中,批 1 的 240 个 DEV 问句(Acq1)每题 4 个候选的分数(FP32 的 s_QA)与阶段 1 终点检查的对应分数逐值相等(`==`;−0.0 与 +0.0 视为相等),批 2 的 240 问同样;由此逐题对错、Acq1 与 Acq2 也相等(Task Order 三.7「逐题打分…逐值相等」)。依据:参数逐值相等((i))、打分的代码路径与确定性设置相同时打分是确定的(阶段 1 终点检查由 s\* 的逐步检查与另一批的打分组成,两者与 Z 的粗检中对应的那一组是同一计算,第 6.1 节);v1b 的重载复评 G0.8 在同样设置下三个 checkpoint 的候选分数最大差为 0.0(`metrix/e1-v1b/results/gate0_record.json: values.G0.8`)。任一不满足 → ST24。Z 不保存 checkpoint,不做完整评测。

## 9. 评测

- **完整评测**(DEV;Task Order 三.8):DEV-QA 的批 1(Acq1)、批 2(Acq2)与 unread(80 条 fact,160 问)的准确率;D1 DEV(`D1-all`、`D1-diff`、`D1-same` 与逐领域值);D2 DEV;D2c。不做 TRAIN 闭卷(N 除外)、EM。
- **时机**:N(段 1);每个种子 F 的阶段 1 终点与 A 的阶段 1 终点(各一次,第 6.3 节第 1 条或第 3 条当场);每个终点(F-seq、F-rep4、F-rep1 的阶段 2,F-cons 的阶段 3,A-seq 的阶段 2;当场)。RAG 只做 DEV-QA(第 8 节)。
- **TEST**:选择冻结记录提交并推送、Owner 批准入库之后,按第 12 节第 10 步只生成一次、第 11 步只评一次;TEST 标记与“只评一次”的闸门沿用 v1b 第 9.5 节与第 10 节第 11 步(含显存前置核对 V1-I35)。TEST 评测的内容与 DEV 的完整评测相同(TEST-QA:每条 fact 3 问;批 1、批 2 各 360 问,unread 240 问;D1 TEST、D2 TEST、D2c);N 另做 TRAIN 闭卷;RAG 只做 TEST-QA。
- **TEST 清单**(写入选择冻结记录):N;RAG;F 的 3 个阶段 1 checkpoint;每个可比较做法的 3 个终点 checkpoint;A-seq 可比较时另加 A 的 3 个阶段 1 checkpoint。不可比较做法的 checkpoint 不列入(与 v1b 第 6.8 节第 4 条同一做法)。每项写明运行名、做法、种子、阶段、停止步与 `state_sha256`。

## 10. 指标、比较与结论词

记号:X 的值在 TEST(或 DEV)上的 seed-average 为“先对每条 fact 把 3 个种子的 Score 取平均,再算 Acc”;bootstrap 沿用 v1 第 8 节的事实指标一条(单位 fact_id;natural、random 两层内分别有放回重抽;10,000 次;解释 B10、B11;`r = rng_rule(BOOTSTRAP_SEED, purpose)`),purpose 写法为 `<X>-<Y>:<split>:<指标>:<seed 或 avg>`(例如 `F-rep4-F-seq:TEST:R:avg`)。

### 10.1 主指标与保留率

- **主指标 R** = 终点的 Acq1(TEST)。
- **保留率 ρ**(只报告点估计,每个种子与 seed-average):`ρ = (Acq1_终点 − c) ÷ (Acq1_阶段1终点 − c)`,c = `Acc(N, 同一 split 的 QA, 批 1)`;F 系列(F-seq、F-rep4、F-rep1、F-cons)的分母用 F 的阶段 1 终点,A-seq 用 A 的阶段 1 终点;seed-average 的 ρ 由 seed-average 的分子与分母算出。分母 ≤ 0 时记为 UNDEFINED。

### 10.2 主比较族(TEST,4 个;Review Gate 2026-12-06,修订第 3 项)

- **a. R(终点的 Acq1)**:Δ_X = R(X) − R(F-seq),X ∈ {F-rep4, F-rep1, A-seq};fact 级配对 bootstrap,单位为批 1 的 120 条 fact(每层 60 条),先对种子取平均;每个种子另报点估计 Δ_s = R(X_s) − R(F-seq_s)。
- **b. F-cons**:Δ_cons = Acq2_TEST(F-cons) − Acq2_TEST(F-seq)(终点的 Acq2;看巩固旧知识时新知识是否保住);fact 级配对 bootstrap,单位为批 2 的 120 条 fact(每层 60 条),先对种子取平均;每个种子另报点估计 Δ_s = Acq2(F-cons_s) − Acq2(F-seq_s)。
- 多重比较:族内 Bonferroni,各用 **98.75%** 区间(第 0.625 与 99.375 百分位)。其余全部为次要。
- **m_R = 0.05**(a、b 都用这一 margin)。
- **结论词**(沿用 v1b 第 9.4 节(v1 第 9.4 节)的规则,方向按“越大越好”调整(a 为 R,b 为 Acq2);[lo, hi] 为 98.75% 区间,Δ_s 为三个种子的点估计):
  - **superior**:lo > 0,且三个 Δ_s 都 > 0;
  - **non-inferior**:不是 superior,lo > −m_R,且三个 Δ_s 都 > −m_R;
  - **inferior**:hi < −m_R,且三个 Δ_s 都 < −m_R;
  - **inconclusive**:其余情形。
  四者互斥且穷尽。要求三个种子的点估计同方向,是因为 bootstrap 只对 fact 重抽,不包含种子之间的变化(v1 第 7.3、9.4 节的理由)。
- 一方不可比较的比较记为 NOT_REACHED:只报告已有的 DEV 值(NOT_RUN 的种子没有值),TEST 值列为 NOT_PRODUCED(不可比较做法的 checkpoint 不进 TEST 清单,第 9 节)。F-cons 的阶段 3 为 NEVER 或 COARSE_JUMP 时 F-cons 不可比较(第 6.3 节),b 记为 NOT_REACHED。匹配失败记为 MATCH_FAILED(第 10.3 节;只用于 a 的三个比较):照常计算并报告 TEST 数值。两者都不给结论词。
- **F-cons 的 R(只报告)**:R(F-cons) 与 R(F-cons) − R(F-seq)(seed-average 与每个种子的点估计,95% 区间,单位为批 1 的 120 条 fact)只报告,不给结论词,不进最终状态。报告中必须原样写入下面这句:**「F-cons 的终点由「Acq1 ≥ 0.80 即停」的规则决定，它的 R 高于 F-seq 不作为机制有效的证据；F-cons 的信息在 Acq2 的保持与代价。」**

### 10.3 学习量匹配(TEST)

- X ∈ {F-rep4, F-rep1, A-seq}:`|Acq2_TEST(X) − Acq2_TEST(F-seq)| > 0.05`(seed-average,精确有理数)→ 该比较为 MATCH_FAILED。
- F-cons 不做此项匹配;`Acq2_TEST(F-cons) − Acq2_TEST(F-seq)` 是主比较族的 b(第 10.2 节)。

### 10.4 次要(只报告点估计与 95% 区间,不给结论词)

各做法终点相对 N 的 `D1-diff`、`D1-all`、`D1-same`、`D2`、`D2c`,与各做法相对 F-seq 的同类差;另报各阶段 1 终点相对 N 的同类值。统计沿用 v1b 第 8 节(D1 按领域分层的窗口配对 bootstrap,D2、D2c 按题目;先对种子取平均;每个种子另报)。D2c 的区间:逐题的校正正确与否 `c_c` 先按 v1b 第 7.1 节在全部题目上算出,再对题目重抽(μ 不在每次重抽中重算)。DEV 上第 10.1–10.8 节的全部量同样计算,写入选择冻结记录,都是次要。

### 10.5 代价(只报告)

每个 (做法, 种子):阶段 2 的步数(F-cons 另加阶段 3 的步数);处理的训练句数(步数 × 8,F-rep 另分新句与复习句);GPU 秒数(该阶段的训练与检查,另列完整评测、保存与重载)。另报三个种子的平均。

### 10.6 干扰(只报告)

`Acq2(F 阶段 1 终点) − Acq2(N)`(TEST 与 DEV;seed-average 与每个种子;95% 区间,单位为批 2 的 120 条 fact);A-seq 可比较时另报 A 的阶段 1 终点。读法见第 1 节最后一条 Non-claims 与第 2.3 节的跨批干扰项数量。

### 10.7 F-rep1 的分组(只报告)

每个种子:按阶段 2 停止时被取到的次数(第 5.3 节)把批 1 的 120 条 fact 分为“没被取到过”(0 次)与“被取到过”(≥ 1 次),各报该种子终点的 Acq1(TEST 与 DEV)与组内 fact 数;另按取到次数(0、1、2)分组报告。组随种子不同,不做种子平均;组为空时记为 EMPTY(F-rep1 在第 120 步或之后停止时“没被取到过”一组为空,第 5.3 节)。

### 10.8 RAG 对照(只报告)

各做法终点的 Acq1、Acq2 与 RAG 的 Acq1、Acq2 之差(TEST 与 DEV;seed-average 与每个种子;95% 区间,配对 bootstrap,单位为该批的 120 条 fact)。报告中必须原样写入下面这句:**「RAG 不改参数，损伤为 0，本实验不主张任何参数学习做法优于 RAG。」**

## 11. 合格条件、停止码与最终状态(Task Order 三.10)

全部停止判定是事先写定的数值判定,由程序执行;第 11.2 节的判定只用 DEV(检查值 a_q),不看任何损伤数值。

### 11.1 流水线合格条件

- **PN(N 与 unread,DEV;段 1)**:沿用 v1 第 9.1 节 G0.3 的数值:`Acc(N, DEV-QA, learned)` ∈ [0.15, 0.35],每个 stratum ∈ [0.10, 0.40];`Acc(N, DEV-QA, unread)` ∈ [0.10, 0.40];`Acc_CB(N)` ∈ [0.15, 0.35]。不满足 → ST2。
- **T1(改写;TEST)**:seed-average Δ = Acq1(F 阶段 1 终点) − Acq1(N)(TEST,批 1 的 120 条 fact,配对 bootstrap)的 95% 区间下界 ≥ 0.30。
- **T3(TEST)**:N 在 TEST-QA 上满足 PN 的同样范围(含 `Acc_CB(N)`;读法沿用 v1 解释 B24 的 T3 部分)。
- T1、T3 任一不满足 → 最终状态 PIPELINE_NOT_QUALIFIED。

### 11.2 停止码

沿用 v1b 第 13 节的 ST1、ST2、ST6、ST7、ST8、ST9、ST10、ST11、ST12、ST13、ST16、ST17、ST18、ST20 的事件与动作,改写如下;ST3、ST4、ST5、ST14、ST15、ST19、ST21、ST22 不适用(E2B 没有 F@d0、Gate 0、Gate D、margin、L 的选择与 iso 点)。

- ST1:第 12 节第 1 步任一泄漏检查的 DEV 部分超限 → 停;不训练;IMPLEMENTATION_FAIL(D1 DEV 沿用 v1b 的 400 个窗口,其内容由 ST12 的参考哈希核对,第 4.2 节)。
- ST2:第 12 节第 3 步 PN 不满足 → 停;不训练;PIPELINE_NOT_QUALIFIED;TEST 不生成。
- ST7:上限为 H = 12.0 小时(第 13、15 节)。ST11:界限为 0.875 × H = 10.5 小时,估算按第 13 节的公式(正式运行以预检实测值代入:粗检与逐步检查的耗时各取 F、A 两次实测的较大值,裁决消息 A 部分第 5 项 e)。
- ST10:范围为本协议第 3、4 节的 TEST 部分:L3a–L5、L6、L8 的 TEST 部分超限或两份计算不一致(D1 TEST 的 L6、L8 在保留的窗口上计算,须为 0);D1 TEST 某个领域保留的窗口数 < 60(第 4.2 节),D2 TEST 不足 700;重新生成的 v1b TEST 文件的哈希不等于 v1b 的记录;E2B D1 TEST 的行(第 125–199 行)与 v1b TEST 用过的行相交。
- ST12:比对范围 (1) 本协议第 2、4 节与四个 JSON 列出的输入文件 sha256 与生成文件的参考哈希(含第 2.1 节 Pilot、V1 facts 的哈希;`general_dev.jsonl` 的参考哈希为 v1b 的 `e8350160…`,第 4.2 节);(2) 本版冻结提交下本协议文件与四个 JSON 的原始字节哈希,以及 v1b 冻结提交 `cad9de8e…` 下的 v1b 协议与三个复制的 JSON、v1 冻结提交 `9a19e70e…` 下的 v1 协议的原始字节哈希,用 `git cat-file` 读取,与工作区逐字节比对。
- ST13:`results/selection_freeze_record.json` 提交并推送之前生成或读取任何 TEST → IMPLEMENTATION_FAIL。
- ST20:第 12 节段 T 的判定不通过(沿用 v1b ST20,另加:E1 不相等)。

新增:

| 编号 | 事件(可立即判断) | 动作 |
|---|---|---|
| ST23 | 段 2 中 F 的阶段 1 有种子不是 REACHED(NEVER 或 COARSE_JUMP) | 停;F 的其余种子与段 3–7 不运行;写选择冻结记录;最终状态 `NOT_REACHED`;TEST 不生成、不评测(Task Order 三.10a) |
| ST24 | Z 的条件(第 8 节 (i)(ii))任一不满足 | 停;IMPLEMENTATION_FAIL;TEST 不生成、不评测(三.10b) |
| ST25 | 段 3 结束时(F-seq 三个种子都为 REACHED),阳性对照:F-seq 三个种子平均的 DEV 遗忘量 `(1/3) Σ_s [Acq1(F 阶段 1 终点检查) − Acq1(F-seq 终点检查)]` < 0.10(两项都是检查值,精确有理数) | 停;段 4–7 不运行;写选择冻结记录;最终状态 `NO_FORGETTING`(没有可比的现象);TEST 不生成、不评测(三.10c) |
| ST26 | F-seq 不可比较(某种子的阶段 2 为 NEVER 或 COARSE_JUMP) | 停;F-seq 的其余种子与段 4–7 不运行;写选择冻结记录;最终状态 `NOT_REACHED`;TEST 不生成、不评测(三.10d) |
| ST27 | 第 7 节相等性核对 E2 或 E3 不成立 | 停;IMPLEMENTATION_FAIL;TEST 不生成、不评测 |

做法内提前结束(第 6.3 节)不是停止码:其余做法继续。ST23–ST26 与做法内提前结束之后的终止前核对按第 14 节的 PASS_EARLY_STOP 处理。

### 11.3 最终状态

1. ST2 触发,或 T1、T3 任一不满足 → `PIPELINE_NOT_QUALIFIED`。
2. ST23、ST26 → `NOT_REACHED`;ST25 → `NO_FORGETTING`;ST24、ST27 → `IMPLEMENTATION_FAIL`;其余停止码按 v1b 第 9.6 节的分类。
3. 流水线条件都通过:主比较族(第 10.2 节)中至少一个有结论词 → **PASS**,并逐个列出四个比较各自的结论词或状态(NOT_REACHED、MATCH_FAILED);四个都没有结论词 → 任一为 NOT_REACHED 则 `NOT_REACHED`,否则 `MATCH_FAILED`。
4. 看到结果之后不得修改任何门槛、容差或 margin;协议本身有缺陷时,开新版本。

新增的词:`NO_FORGETTING`(ST25);`NOT_REACHED` 在本协议中指“某做法不可比较”(有种子为 NEVER、COARSE_JUMP 或 NOT_RUN)或 ST23、ST26;`MATCH_FAILED` 见第 10.3 节;`EMPTY`、`UNDEFINED` 只用于报告量(第 10.1、10.7 节)。

### 11.4 「即停」规则的触发概率(原消息 A 部分第 5 项;裁决消息 A 部分第 2 项;`metrix/CLAUDE.md` 第 12 节第 2 条)

依据:实测记录(第 S 节);`audit/e2b_ruling_numbers.py` 及其输出 `audit/e2b_ruling_numbers_stdout.txt` 第 5 部分。估计方法:n 个独立运行中 0 次触发时,单侧 95% 上界为 1 − 0.05^(1/n)(n = 1、2、3、5、6 时为 0.95、0.78、0.63、0.45、0.39;要得到 ≤ 5% 的上界需要 n ≥ 59);样本不足以给出 ≤ 5% 的上界时如实写明,并写出触发所需的量是实测最大值的几倍。规则不因此改(原消息 A 部分第 5 项),Review Gate 知情。

| 停止码 | 触发需要的条件 | 实测中最接近的值与样本数 | 估计 |
|---|---|---|---|
| ST23(F 阶段 1 某种子不是 REACHED) | (a) COARSE_JUMP:粗检区内(a_0 与此前各次粗检都 < 0.40)一次 6 步上升 ≥ 97/240 = 0.4042(从 ≤ 95/240 到 ≥ 192/240);(b) NEVER:160 步内没有 a ≥ 0.80 | (a) SB2 阶段 1 从 < T 起的 6 步上升(含 a_0 到第 6 步)19 个,最大 0.1000(F-stage1-909 第 24 → 30 步);两个 6 步之和的上界(12 步上升,从 < T 起):E2 正式 F-stage1-101 0.1958(第 24 → 36 步)、SB1 A 0.1583;第一次粗检从 a_0 = 0.2292 起需上升 0.5708。(b) 第一次检查到 a ≥ 0.80 的步数最大 75(同一份数据,6 个运行);SB1 78 | 样本:F 阶段 1 在同一份数据上 5 个运行(SB2 3、E2 正式 2),另一份数据 1 个(SB1),0 次触发,不能给出 ≤ 5% 的上界(n = 6 时 0.39)。触发所需的量:(a) 为实测 6 步最大值的 4.04 倍、12 步最大值的 2.06 倍;(b) 为 2.13 倍(SB1 2.05 倍)。METRIX-E2 正式运行的 F-stage1-202(OVERSHOOT)按本协议的规则为 REACHED(s\* ∈ {67, 68, 69},第 S 节脚本第 4 部分) |
| ST24(Z 的条件不满足) | 任一参数张量不等,或三次粗检中任一候选分数不 `==`(没有容差) | 同一打分路径的比较:E2 正式 Z-101 3 次检查 × 480 问,最大差 0.0;E2 试跑 Z 2 次检查,0 不等;v1b G0.8 3 个 checkpoint,最大差 0.0。两批各自成组(第 6.1 节)使 Z 的粗检与阶段 1 终点检查的对应组是同一计算;停点 1 报告所列不同成批方式的差(9 / 9 个运行不为 0,最大 1.71e-4)不出现 | 样本 8 次比较,0 次触发,不能给出上界(门槛为 0,倍数不适用)。段 T 的 Z 部分(第 6、12 步的粗检)在 GPU 上先行核对的,是 Z 的粗检与试跑中 F 阶段 1 终点之间的相等性;试跑中 F 阶段 1 的终点是第 12 步的粗检(两批各一组,第 12 节段 T),所以比较的是粗检对粗检。阶段 1 终点由 s\* 的逐步检查与另一批的打分组成时,它与 Z 的粗检之间的相等性在 GPU 上第一次比较是段 2 的正式运行(不等即 ST24);另一批的打分在试跑与预检中都不执行 |
| ST25(F-seq 三种子平均遗忘量 < 0.10) | 平均 [Acq1(F 阶段 1 终点检查) − Acq1(F-seq 终点检查)] < 0.10 | F-seq:SB1 0.2167(v1b 数据,第 54 步)、SB2 0.1750(第 48 步的粗检;本协议下 SB2 的 s\* 在第 31–48 步之间,更早到达时遗忘可能更小),n = 2;补充(A-seq,不属 ST25):SB1 0.2458、SB2 0.4125 | 样本 2 个,0 次触发,不能给出上界(n = 2 时 0.78)。触发需要平均遗忘量低于实测最小值 0.1750 的 0.57 倍 |
| ST26(F-seq 不可比较) | (a) COARSE_JUMP:阶段 2 粗检区内(a_0 与此前各次粗检都 < 0.20)一次 6 步上升 ≥ 145/240 = 0.6042(从 ≤ 47/240 到 ≥ 192/240);(b) NEVER:120 步内没有 Acq2 ≥ 0.80 | (a) SB2 阶段 2 从 < T 起的 6 步上升 21 个,最大 0.3125(A-seq-707 第 24 → 30 步);F-seq 自己 5 个,最大 0.1083;两个 6 步之和的上界(SB1 12 步上升,从 < T 起)F-seq 0.4542;(b) 第一次检查到 a ≥ 0.80 的步数最大 48(同一份数据);SB1 54 | 样本 2 个(F-seq:SB2、SB1),0 次触发,不能给出上界。触发所需的量:(a) 为实测 6 步最大值的 1.93 倍(F-seq 自己的 5.58 倍)、SB1 12 步上升的 1.33 倍;(b) 为 2.50 倍(SB1 2.22 倍) |

## 12. 分段与执行顺序(Task Order 三.11)

每段结束时把该段的全部记录(含每次检查的阶段、步数 q、种类(粗检、逐步检查、另一批的打分)、所打的批及其值(Acq1、Acq2 或 a)与 Score(粗检 240 条 learned fact,逐步检查与另一批的打分各 120 条))提交并推送,然后才进入下一段;Review Gate 在段间查看只是第二道核对,程序不等待(沿用 v1b 第 10 节第 b 款)。做法的顺序与种子顺序固定如下。

- **段 T(GPU 试跑;不属于正式运行;不计入 H;上限 0.5 小时)**:在 Owner 对租卡与 H 的批准入库之后、段 1 之前,在将用于正式运行的同一台机器上;数据与试跑规则沿用 v1b 第 10 节第 T 步(真实模型、真实的非 TEST 数据,哈希必须等于参考值;不生成、不读取 TEST;每一部分的显存与秒数记录;判定线 `max_memory_reserved` > 0.80 × 总显存;同一台机器上只做一次,换机器重做须 Owner 批准入库)。种子 909。**检查**:下面写“第 6、12 步检查”的 7 个训练部分(F 的阶段 1、F-seq、F-rep4、F-rep1、F-cons 的阶段 3、A 的阶段 1 与阶段 2)都在第 6、12 步粗检(两批各一组),并在第 7–11 步强制做目标批的逐步检查(不论 a;不参与任何判定),使 E1 覆盖逐步检查,并实测每个部分两种检查的显存与秒数(裁决消息 A 部分第 5 项 d;`metrix/CLAUDE.md` 第 12 节第 3 条);Z 只在第 6、12 步粗检。内容:F 阶段 1 训练 12 步(第 6、12 步检查;第 12 步强制保存 + 完整 DEV 评测);同一阶段 1 从新加载的 base 再训练 12 步(不检查),核对 E1;从阶段 1 checkpoint 重载(E2)后,F-seq、F-rep4、F-rep1 的阶段 2 与 Z(learning rate 0)各 12 步(第 6、12 步检查;Z 核对第 8 节 (i)(ii));F-seq 的试跑终点强制保存 + 完整 DEV 评测;从它重载后 F-cons 的阶段 3 训练 12 步(第 6、12 步检查);A 的阶段 1 训练 12 步(第 6、12 步检查,强制保存 + 完整 DEV 评测)、重载后 A 的阶段 2 训练 12 步(第 6、12 步检查);base 上的 RAG DEV 评测;重载 F-seq 的试跑终点,按 TEST 评测的代码路径评测一次(DEV 文件代替 TEST 文件,不写 TEST 标记)。记录 `gpu_trial/trial_record.json` 与 `gpu_trial/gpu_clock.json`(不是结果)。
- **段 1**(第 1–3 步):1. 环境与出处;GPU 检查与设备全名、主机名的核对(沿用 v1b 第 10 节第 1 步);在 CPU 上生成第 2.4 节的非 TEST 文件,核对参考哈希(ST12);L1–L8 的 DEV 部分(ST1)。记录 `results/step1_record.json`。2. 预检(ST11):F、A 各前 20 步计时(阶段 1 的流),计时 base 加载、一次完整 DEV 评测、一次保存与重载(含 `state_sha256`)、F 与 A 各一次粗检与一次逐步检查(两种检查各自实测;ST11 的估算中粗检用 F、A 两次粗检实测值的较大者,逐步检查同样;裁决消息 A 部分第 5 项 e)与一次当场完整评测的显存(> 0.80 × 总显存 → BLOCKED,沿用 V1-I34);按第 13 节公式估算。记录 `results/preflight_record.json`。3. N 的完整 DEV 评测与 TRAIN 闭卷;PN(ST2);RAG 的 DEV 评测。记录 `results/n_dev_record.json`、`results/rag_dev_record.json`。
- **段 2**(第 4 步):F 的阶段 1 与 Z,按种子 101、202、303 的顺序;每个种子先阶段 1(ST23),再 Z(ST24)。记录 `results/runs/F-stage1-<seed>.json`、`results/runs/Z-<seed>.json`。
- **段 3**(第 5 步):F-seq 的阶段 2,三个种子(ST26;段末 ST25)。
- **段 4**(第 6 步):F-rep4。**段 5**(第 7 步):F-rep1(含取到次数)。**段 6**(第 8 步):F-cons 的阶段 3。各段内按种子 101、202、303;做法内提前结束按第 6.3 节。
- **段 7**(第 8a 步):A-seq,按种子 101、202、303,每个种子先 A 的阶段 1 再阶段 2(做法内提前结束按第 6.3 节)。
- **段 8**(第 9 步;没有 GPU):确定全部状态;计算 DEV 上第 10 节的全部报告量;提交并推送 `results/selection_freeze_record.json`(各运行的停止步、检查值、状态、`state_sha256`、相等性核对 E2、E3 的结果、NOT_RUN 与原因、F-rep1 的取到次数、DEV 报告量、TEST 清单;ST23–ST26 触发时也执行本步,TEST 清单为空)。**之后停下,等待 Owner 对 TEST 的批准入库**。
- **TEST**(Owner 批准入库之后):第 10 步 生成 `test_qa.jsonl`、`general_test.jsonl`、`d2_test.jsonl`(第 4.2 节,含 v1b TEST 的重新生成与核对);L3a–L5、L6、L8 的 TEST 部分(Executor 与 data-auditor 各自计算;ST10)。记录 `results/st10_record.json`。第 11 步 显存前置核对(V1-I35)、TEST 标记、对 TEST 清单评测一次;计算第 10 节与第 11.1 节的全部 TEST 量与最终状态。记录 `results/test_evaluation_result.json`。第 12 步 实验记录;第 13 步 终止前核对(第 14 节)。

“第 n 步”的编号只用于本节与记录;沿用的 v1b 条文中的步号按本节对应(v1b 的第 10、11 步 = 本节 TEST 的第 10、11 步)。

## 13. 算力、H 与磁盘(原消息 A 部分第 7 项;裁决消息 A 部分第 1–4 项;`audit/e2b_ruling_numbers.py` 及其输出 `audit/e2b_ruling_numbers_stdout.txt` 第 3、6 部分)

- **硬件**:沿用 v1b 第 12 节(单张 A100 80GB,PCIe 或 SXM4;设备全名在一次运行内不变,ST9)。显存的实测见第 S 节(SB2 最大 `max_memory_reserved` 47,861,202,944 字节,85.1 GB 中的 0.56)。
- **耗时常数**(秒;依据:实测,出处见第 S 节):粗检 t_coarse 16.4323(SB2 76 次粗检的最大值);逐步检查 t_fine 8.0780(SB2 152 次目标批单独打分的平均值;另一批的一次打分也按 t_fine 计,SB2 的 3 次平均 7.86 秒);其余取 METRIX-E2 正式预检(`metrix/e2/results/preflight_record.json: preflight.measured_seconds`):t_F 0.2105、t_A 0.3534、t_ev 113.0956(完整评测)、t_load 5.2623、t_save 18.7793、t_reload 20.1595、G 482.5512(METRIX-E2 预检的实测;本协议的预检另加 F、A 各一次逐步检查,约 2 × 8 秒,不另计)。TEST 的完整评测按 1.26 × t_ev(v1 第 12 节的比值);RAG 的评测按 κ × t_ev(DEV)与 1.5 × κ × t_ev(TEST;TEST-QA 的问句是 DEV 的 1.5 倍),κ = 2.7597(第 8 节)。
- **公式**(小时):

  E = [ G + n_load·t_load + n_reload·t_reload + n_save·t_save + n_F·t_F + n_A·t_A + n_coarse·t_coarse + n_fine·t_fine + n_ev·t_ev + n_rag_dev·κ·t_ev + n_test·1.26·t_ev + n_rag_test·1.5·κ·t_ev ] / 3600

  (METRIX-E2 第 13 节的公式,n_chk·t_chk 拆为两种检查;n_fine 为逐步检查与另一批打分的次数之和。)
- **上限**(U1;裁决消息 A 部分第 4 项):每个阶段的起点都可能 T ≤ a_0 < 0.80(第 6.2 节),所以每次训练最多从第 1 步起逐步检查到 S_max:每次 S_max 次逐步检查、0 次粗检(在第 6 步粗检、从第 7 步逐步检查为 1 × t_coarse + (S_max − 6) × t_fine,更小),另加一次另一批的打分;Z 每个种子 30 步、3 次粗检;做法内提前结束与停止码都不使常数调小:n_load 14(N 1、F 阶段 1 3、A 9(模型与两个阶段的 base 副本)、TEST 的 N 1)、n_reload 39(段 2–7 共 18、TEST 21)、n_save 21、n_F 2,160、n_A 840、n_coarse 9、n_fine 2,931(2,910 次逐步检查与 21 次另一批的打分)、n_ev 22、n_rag_dev 1、n_test 22(N 与 21 个 checkpoint)、n_rag_test 1。
- **预期值**(按 SB2 的实测步数与本协议的规则,只供参考,不进任何门槛,不用于 ST11):F 阶段 1 用 SB2 的三个种子(707、808、909:都在第 30 步的粗检转逐步,s\* 75、67、65),其余阶段用 SB2 的一个运行 × 3(A 阶段 1:第 24 步转,52 步;F-seq:第 30 步转,48 步;A-seq:第 30 步转,48 步;F-rep1:第 30 步转,55 步;F-rep4:第 36 步转,69 步;F-cons:a_0 ≥ T,从第 1 步起,12 步);每个阶段另加一次另一批的打分;F-seq-707 与 A-seq-707 取 SB2 看到越过 0.80 的粗检步 48(真正的第一步 ≤ 48);保存、重载、评测与 TEST 取上限。

  | 段 | 上限(小时) | 上限,两种检查 × 1.15(小时) | 预期(小时) |
  |---|---|---|---|
  | 段 1(预检 G、N、RAG) | 0.254 | 0.254 | 0.254 |
  | 段 2(F 阶段 1 × 3 + Z × 3) | 1.289 | 1.458 | 0.527 |
  | 段 3(F-seq) | 0.962 | 1.084 | 0.331 |
  | 段 4(F-rep4) | 1.515 | 1.718 | 0.450 |
  | 段 5(F-rep1) | 1.169 | 1.322 | 0.380 |
  | 段 6(F-cons) | 0.548 | 0.609 | 0.216 |
  | 段 7(A-seq) | 2.231 | 2.515 | 0.726 |
  | 段 8(选择冻结记录) | 0 | 0 | 0 |
  | TEST(Owner 批准之后) | 1.120 | 1.120 | 1.120 |
  | 合计(计入 H) | **9.088** | **10.081** | **4.004** |

  上限中学习量检查占 72.8%。各阶段(3 个种子)对上限的贡献:F 阶段 1 1.112 小时、A 阶段 1 1.131、F-seq 0.836、A-seq 0.850、F-rep1 1.043、F-rep4 1.388、F-cons 0.421(两种检查 × 1.15 时 1.274、1.293、0.958、0.972、1.195、1.591、0.483)。
- **H**(原消息 A 部分第 7 项的取法,不变):取使上限估算 ≤ 0.875 × H、且两种检查的耗时各乘 1.15 时仍满足的最小值,向上取到 0.5 小时。上限 9.088 小时 / 0.875 = 10.386 → 10.5;两种检查 × 1.15 时上限 10.081 小时 / 0.875 = 11.521 → 12.0。**H = 12.0 小时**(不超过 Owner 批准的 12 小时;F-rep1 的上限不必降到 130,裁决消息 A 部分第 4 项);ST7 = 12.0 小时;ST11 界限 = 0.875 × 12.0 = 10.5 小时。**余量**(裁决消息 A 部分第 4 项):0.875 × H − 两种检查各乘 1.15 时的上限 = 10.500 − 10.081 = 0.419 小时(1,510 秒);按实测常数为 1.412 小时;其它常数如上时,两种检查的耗时同为 1.213 倍(t_coarse 19.94 秒、t_fine 9.80 秒)时上限达到界限。
- **P1 对检查耗时的影响**(推算,依据为 SB2 的实测,不是 P1 本身的实测;第 6 部分):粗检在 METRIX-E2 与 SB2 中是 480 问交错成批,平均 15.67 秒、最大 16.43 秒;P1 下为两组各 240 问,按 SB2 单独打一批的平均耗时推算为 8.08 + 7.86 = 15.93 秒(比交错成批的平均多 1.7%,比 t_coarse 少 3.0%),t_coarse 仍取 16.43 秒。逐步检查不变(目标批一组)。另一批的打分每个以 s\* 到达的阶段一次,正式运行至多 21 次,按 t_fine 共 169.6 秒(0.047 小时),已计入上限。
- **GPU 试跑(段 T)**:按 METRIX-E2 的试跑内容另加 35 次强制逐步检查(7 个部分 × 第 7–11 步;第 12 节段 T):按上面的常数估计 0.442 小时(5 次加载、84 个 F 步与 24 个 A 步、16 次粗检、35 次逐步检查、3 次保存、7 次重载、3 次完整评测、1 次 RAG DEV 评测、1 次 TEST 代码路径评测);以 METRIX-E2 试跑的实测 1,082.1 秒(`metrix/e2/gpu_trial/redo_01/trial_record.json: gpu_seconds`)加 35 × t_fine 为 0.379 小时;不计入 H,上限 0.5 小时(ST20)。
- **磁盘**:checkpoint 的个数与 METRIX-E2 相同(COARSE_JUMP 照常保存,与 METRIX-E2 的 OVERSHOOT 相同):完整 FP32 checkpoint(每个 6.88 GB,v1b 第 12 节)最多 25 个:正式运行 21 个(F 阶段 1、F-seq、F-rep4、F-rep1、F-cons、A 阶段 1、A-seq 各 3)、预检 1 个、试跑 3 个,共 172.0 GB;建议租用 **≥ 250 GB**(× 1.2,向上取到 50 GB)。ST18 不变。

## 14. 记录、入库与终止前核对

沿用 v1b 第 14 节(入库要求、报告清单、终止前核对、提前结束与 PASS_EARLY_STOP),改动:报告清单为 `ARM_SPACE.json: reported_values`;逐单位值另包括每次检查所打的批的逐 fact Score(粗检 240 条 learned fact,逐步检查与另一批的打分各 120 条;阶段、步数与检查的种类)、F-rep1 每条批 1 fact 的取到次数、Z 的逐题比较结果、RAG 的逐 fact Score 与检索结果(每问的 4 个库序号);提前结束的情形 (a) 指本协议的停止码(含 ST23–ST27),情形 (c) 指第 6.3 节的做法内提前结束;未执行的段逐条列为 NOT_PRODUCED,未运行的种子与阶段逐条列为 NOT_RUN。

## 15. 待决字段(全部已定)

| # | 字段 | 冻结值 | 出处 |
|---|---|---|---|
| 1 | GPU 累计时间上限 H(ST7 = H;ST11 界限 = 0.875 × H) | **H = 12.0 小时**;ST7 = 12.0 小时;ST11 界限 10.5 小时(第 13 节:上限 9.088 小时,两种检查 × 1.15 时 10.081 小时,预期 4.004 小时;余量 0.419 小时) | 原消息 A 部分第 7 项的规则;裁决消息 A 部分第 4 项(上限按 U1 读;H ≤ 12 小时则写入协议);Owner 批准(2026-12-07;H 不超过 12 小时) |
| 2 | D1 DEV `general_dev.jsonl` 的参考哈希 | 沿用 METRIX-E2 的冻结值:v1b 的 `e8350160464963e684e0c58826d53250dec4de366a716d3111aa8ec5089ce281`(第 4.2 节) | METRIX-E2 修订第 4 项(`metrix/e2/METRIX_E2_PROTOCOL.md` 第 15 节) |

磁盘(建议 ≥ 250 GB)只是租用建议,不是门槛。其余数值都已给出:DATA_SEED 20261206;两批的规则与清单;检查:从第 6 步起每 6 步粗检(两批各一组),转逐步的门槛 T 阶段 1 为 0.40(96/240)、阶段 2、3 为 0.20(48/240),逐步检查每 1 步(目标批一组),s\* 之后另一批打分一次;停止水平 0.80;不设超调上限;COARSE_JUMP;S_max:阶段 1 为 160(F 与 A),阶段 2 为 F-seq 120、F-rep4 200、F-rep1 150、A-seq 120,F-cons 的阶段 3 为 60;复习比例 4 + 4、7 + 1;Z 的 30 步(第 6、12、18 步粗检);m_R 0.05;匹配容差 0.05;98.75% 与 95% 区间;阳性对照界限 0.10;T1 下界 0.30;PN / T3 的范围;损伤评测集的规模(D1 DEV 400、D1 TEST 每个领域 60 至 75、共 240 至 300(保留的窗口;< 60 → ST10)、D2 DEV 700、D2 TEST 700);试跑上限 0.5 小时与显存判定线 0.80。

METRIX-E2 撰写时交 Review Gate 决定的读法与裁决见 `metrix/e2/METRIX_E2_PROTOCOL.md` 第 15 节(冻结提交 `5d9cd85cc5c48da42571060f4b583b65f3584b1f`);本协议沿用其结果(D1 DEV 与 D1 TEST 的规则、v1b TEST 的重新生成、a_0 的读法、F-cons 的读法),其中关于阶段 2 的检查间隔与超调(第 3 条)与 H(第 5 条)的两条由本协议第 6、13 节取代。停点 1 报告第 6 节的读法 a–h 见第 17 节。

## 16. 治理

沿用 v1b 第 16 节(即 v1 第 16 节:批准入库 `approvals/<序号>_<事件>.md` 之后才执行被批准的动作(ST16);审查与证据按 `metrix/CLAUDE.md`),改动:审查与冻结按原消息 B 部分(裁决消息 B 部分第 1 项);冻结之后的实现按原消息 C 部分(经裁决消息修改;批准原文入库为 `approvals/01_implementation_task_order.md`,两行 ===== 之间为原消息与裁决消息的全文,裁决消息 B 部分第 2 项);METRIX-E2 的 Task Order 第六部分与「不得在本 Task ID 下实现」一句只适用于 METRIX-E2。执行 E2B 的各步仍须本节的批准入库。停点:段 8 的选择冻结记录提交并推送之后停下,等待 Owner 对 TEST 生成与评测的批准。

## 17. 变更记录

时间为 UTC。METRIX-E2 的撰写、修订、停点 1 与冻结各行见 `metrix/e2/METRIX_E2_PROTOCOL.md` 第 17 节(冻结提交 `5d9cd85cc5c48da42571060f4b583b65f3584b1f`);本协议从该文件复制。

| 版本 | 时间 | 提交 | 节 | 改动 | 原因 |
|---|---|---|---|---|---|
| e2 | 2026-12-06 08:22:51 UTC(METRIX-E2 冻结提交的提交时间) | `5d9cd85cc5c48da42571060f4b583b65f3584b1f`(METRIX-E2 冻结提交) | 全部 | METRIX-E2 的冻结协议:本协议的来源(条文与出处见该文件) | METRIX-E2 Task Order V1.0、其修订与停点 1 的裁决 |
| e2b(停点 1) | 2026-12-07 11:24:55 UTC(停点 1 报告提交的提交时间) | `edddff636e31401068549fbfb55292bfbcc6caa6`(停点 1 报告;不是冻结提交) | 本节(只记录,不改条文) | 原消息的改动在协议写成之前停于停点 1:按原消息的步数上限 H = 12.5 小时 > 12 小时;逐步检查只对目标批打分,与读另一批终点值的未改动条文(ST25、Z 的条件 (ii)、阶段 2、3 的 a_0)矛盾(`reports/STOP_POINT_1_REPORT.md`)。当时没有协议、冻结与实现 | 原消息 D 部分停点 1 |
| e2b | 2026-12-07 12:03:57 UTC(收到裁决消息的时间;Owner 批准日期 2026-12-07 JST) | 冻结提交(完整 hash 见 `PROTOCOL_FROZEN`) | 文件头;S;0;1;2.1(出处的路径);5.2;6.1;6.2;6.3;7;8;9;10.2;11.2;11.3;11.4(新);12;13;14;15;16;17;四个 JSON 的同步项 | 原消息 A 部分第 1–10 项,经裁决消息 A 部分第 1–6 项修改:检查分粗检(从第 6 步起每 6 步,两批各一组)与逐步检查(每 1 步,目标批一组);转逐步的门槛 T 阶段 1 为 0.40、阶段 2、3 为 0.20;s\* 之后另一批打分一次,终点检查有两批的值(P1);COARSE_JUMP 取代 OVERSHOOT,τ_OS 删除;步数上限 160 / 120 / 120 / 150 / 200 / 60;Z 的检查步 6、12、18;E1 覆盖逐步检查;预检分别实测两种检查;算力按 U1 重算,H = 12.0 小时;第 S 节的实测依据;第 11.4 节的触发概率;披露(第 1 节与下面一行)。逐处被替换的原句与新条文、改名的逐行记录与第 12 节第 4 条的清单见 `reports/E2B_CHANGES.md` | 原消息(`tasks/E2B_THREE_IN_ONE_OWNER_MESSAGE.md`)A 部分;裁决消息(`tasks/E2B_STOP1_RULING_OWNER_MESSAGE.md`)A 部分 |
| e2b | 同上 | 同上 | 第 1 节、本节(披露) | **披露**(原消息 A 部分第 9 项):检查与停止规则(第 6 节)是在看过 METRIX-E2 正式运行中种子 101、202 的 DEV 曲线(`metrix/e2/results/runs/`)与 SB2 的 DEV 曲线(`metrix/sandbox/sb2/results/`)之后修改的;TEST 从未生成;数据、种子(101、202、303)、五种做法、参照、主比较族、匹配、统计方法与 METRIX-E2 冻结时相同。E2B 的数据文件与 METRIX-E2 的参考哈希相同,TEST 在 E2B 中第一次也是唯一一次生成。 | 原消息 A 部分第 9 项 |
| e2b | 同上 | 同上 | 本节(只记录;条文见所列各节) | 停点 1 报告第 6 节的读法(裁决消息 A 部分第 5 项:全部接受):a. 训练到步数上限为止,不在上限处另加检查(第 5.2、6.2、6.3 节);b. COARSE_JUMP 照常保存 checkpoint 并做完整 DEV 评测,不参与比较(第 6.3 节);c. Z 仍 30 步,检查在第 6、12、18 步(第 8 节);d. 段 T 在第 7 至 11 步强制做目标批的逐步检查,使 E1 覆盖逐步检查并实测显存与秒数(第 7、12 节);e. 预检对 F、A 各实测一次粗检与一次逐步检查,ST11 用各自的实测值,F 与 A 取大(第 11.2、12 节);f. 上限按 U1 读(第 13 节);g. 数据标识不改名:实验名 E2 → E2B、路径 `metrix/e2/` → `metrix/e2b/`,但 fact_id 前缀 `E2-`、随机流 purpose `e2:…`、“640 个 E2 字符串”“E2 数据”“E2 facts”等不改;指向 METRIX-E2 撰写与运行时证据的路径写成 `metrix/e2/…`(文件头“路径约定”);h. T 按精确有理数判定(第 6.2 节) | 裁决消息 A 部分第 5 项 |
| e2b | 同上 | 同上 | 文件头、本节;四个 JSON 的 version、status、frozen | 冻结:协议状态 PROTOCOL_FROZEN(Owner 批准,发出消息即批准;条件见文件头“状态”);冻结提交下本文件与四个 JSON 的 sha256 写在 `PROTOCOL_FROZEN`;标签 `metrix-e2b-frozen` 由 Owner 推送 | 原消息 B 部分;裁决消息 B 部分第 1 项 |
