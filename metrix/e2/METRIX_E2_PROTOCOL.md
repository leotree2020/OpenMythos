# METRIX · E2 · PROTOCOL

| 字段 | 值 |
|---|---|
| Task ID | METRIX-E2 协议撰写 Task Order V1.0(`tasks/E2_PROTOCOL_TASK_ORDER_V1.md`;Owner 2026-12-06 14:08 JST 批准);修订(唯一一次)与冻结:Owner 2026-12-06 批准的「修订、冻结、实现」三合一任务(`tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md`;收到时间 2026-12-06 15:58:33 JST(06:58:33 UTC)) |
| 状态 | **PROTOCOL_FROZEN**(Owner 批准,2026-12-06 JST(发出消息即批准):修订与冻结见 `tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md`(收到 2026-12-06 15:58:33 JST(06:58:33 UTC));停点 1 的裁决、补充修订与冻结见 `tasks/E2_STOP1_RULING_OWNER_MESSAGE.md`(收到 2026-12-06 16:45:42 JST(07:45:42 UTC))。条件:补充修订(后一记录 A 部分)完成,且其后的审查(data-auditor 与 code-reviewer 各 1 轮;结论有 BLOCKER 而它只是协议与 JSON 之间的同步遗漏、报告清单缺项、文字与数字不一致时,修正后由提出它的一方确认 1 轮并通过)之后没有 BLOCKER(后一记录 B 部分第 1–3 项);前一记录的条件(第 2 轮审查之后没有 BLOCKER)没有满足(停点 1,第 17 节)。冻结提交的完整 hash 与该提交下本文件、四个 JSON 的 sha256 写在同目录的 `PROTOCOL_FROZEN` 文件;标签 `metrix-e2-frozen` 指向冻结提交,由 Owner 推送) |
| 本文件的性质 | 新实验的协议。与 v1b 相同之处写「沿用 v1b 第 X 节,不变」。“v1b” = `metrix/e1-v1b/METRIX_E1V1B_PROTOCOL.md` 在其冻结提交 `cad9de8e594c400083cabffcd99830c94b81f486` 下的字节(SHA-256 `827cd6aa01a78e2c97e2a1d430d9c33b5734750b6cfceab765d8e445735f7435`,`metrix/e1-v1b/PROTOCOL_FROZEN`),连同它沿用的 v1 条文(`metrix/e1-v1/METRIX_E1V1_PROTOCOL.md` 在 `9a19e70e1bc16130368caa00bd1bf6fbc126bc8c` 下,SHA-256 `df710d1c7ccf3acba4b2ae25df0a0c5f8a07d3cd8d1c02f3de65eae3c40a504e`)与 Pilot 条文,按 v1b 文件头“记号”一行的读法读。“沿用 v1b 第 X 节”沿用的是该节在 v1b 中的全部效力(含它沿用的 v1、Pilot 条文与解释) |
| 执行所需 | 本文件;v1b 与 v1 协议(上述冻结提交下的字节);同目录四个 JSON:`DATA_MANIFEST.json`、`SPLIT_MANIFEST.json`、`DAMAGE_MANIFEST.json`、`ARM_SPACE.json`(取代 v1b 的 `TARGET_SPACE.json`);v1b 冻结提交下的三个复制的 JSON(模板、锚文本、损伤来源与 V1 数据的参考值);第 0 节固定的外部来源 |
| 本文件不包含 | 任何训练、评测结果或结论;任何 TEST 数据。SB1 的观察只用于设计,用在哪里见第 S 节 |
| 记号 | 节号为本文件自己的编号。“v1b 第 x 节”“v1 第 x 节”指上述冻结提交下的文件。“V1 数据”= v1 定义、v1b 原样沿用的 320 条 fact 与其文件(fact_id 前缀 `E1V1-`);“E2 数据”= 本协议第 2 节生成的数据。“批 1”“批 2”见第 2.3 节。a 为当前目标批的检查值(第 6 节) |
| 待决字段 | 无。撰写时的两项待决(第 15 节)都已定:H = 11.0 小时(ST7 = 11.0 小时;ST11 界限 = 0.875 × 11.0 = 9.625 小时;按修订第 5 项的规则算出,不超过 Owner 批准的 12 小时;第 13 节);D1 DEV 的参考哈希一项取消(D1 DEV 沿用 v1b 的 D1 DEV,参考哈希为 v1b 的 `e8350160…`;第 4.2 节)。Owner 批准,2026-12-06(`tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md` A 部分第 4、5、8 项) |

**路径约定**:本文件新写的条文中的 `results/…`、`approvals/…`、`audit/…`、`reviews/…`、`gpu_trial/…`、`reports/…`、`tasks/…` 均相对于 `metrix/e2/`。沿用的 v1b 条文中的相对路径:指本次执行时产生的记录的,相对于 `metrix/e2/`;指 v1b 或 v1 冻结提交中已存在的文件的,相对于 `metrix/e1-v1b/` 或 `metrix/e1-v1/`(按 v1b 的路径约定)。

## S. SB1 的使用(Task Order 第一部分)

SB1(`metrix/sandbox/sb1/`,SANDBOX,单个种子 707,A100 80GB PCIe,`results/sb1_summary.md` 与 `results/sb1_result.json`)**不是证据**,不进任何门槛、比较或结论。本协议只在下表所列之处用了它的数:

| SB1 的数 | 值(SB1) | 用在 |
|---|---|---|
| 阶段 1 到达 Acq1 ≥ 0.80 的步数 | F 78 步(0.8208);A 60 步(0.8417) | 阶段 1 的 S_max = 180(第 5.2 节;F 为 SB1 步数的 2.31 倍,A 为 3.00 倍;本节末段);第 13 节的预期值 |
| 阶段 2 到达 Acq2 ≥ 0.80 的步数 | F-seq 54 步;A-seq 42 步;每批 4 + 4 的复习 126 步 | 阶段 2 的 S_max:F-seq 150(SB1 步数的 2.78 倍)、F-rep4 300(2.38 倍)、A-seq 150(3.57 倍);F-rep1 180、F-cons 的阶段 3 150(SB1 没有对应的臂)(第 5.2 节;本节末段);第 13 节的预期值 |
| 检查间隔 | SB1:a < 0.50 时每 12 步,之后每 6 步;a 在 12 步之内可从 0.22 升到 0.73(A-seq 阶段 2 第 24 → 36 步) | 阶段 1:a < 0.50 时每 12 步、之后每 3 步,超调容差 0.05(Task Order 三.4;沿用 v1b);阶段 2 与阶段 3:从第 3 步起每 3 步,不设粗检,超调容差 0.10(Review Gate 2026-12-06,修订第 1 项;理由见本节末段) |
| 遗忘的量级 | F-seq 阶段 2 首次到达时 Acq1 由 0.8208 降到 0.6042(−0.217);A-seq 由 0.8417 降到 0.5958(−0.246);复习(4 + 4)不降(0.825) | 阳性对照的界限 0.10(第 11.2 节 ST25,约为 SB1 遗忘量的一半) |
| 阶段 1 之后的批 2 | 阶段 1 终点的 Acq2:F 0.025、A 0.0167;N 0.2125 | 第 10.6 节“干扰”一项;第 2.3 节关于跨批干扰项的说明 |
| 每臂 GPU 秒与显存 | F-seq 739 秒、F-replay 925 秒、A-seq 679 秒;`max_memory_reserved` 最大 57,023,660,032 字节(A-seq) | 只作参照;第 13 节的耗时常数用 v1b 的实测值(Task Order 三.12) |

SB1 与本协议的不同(SB1 的值因此不能直接搬用):SB1 用 v1b 的数据与 v1b 的批 1 / 批 2;只有一个种子;到达后另训练 60 步;复习只做了 4 + 4;没有 F-rep1、F-cons、Z 与 RAG。

**检查间隔与超调的余量**(SB1 的读法,不是证据;`results/sb1_result.json` 各臂的 checks):两次粗检(12 步)之间的上升在阶段 2 很大:F-seq 第 24 → 36 步 Acq2 由 9/80 升到 17/30(+0.454),A-seq 由 53/240 升到 11/15(+0.513);阶段 1 较慢(F 由 3/8 到 1/2,+0.125;A 由 113/240 到 7/12,+0.113)。细检阶段 SB1 每 6 步检查一次:F-seq 阶段 2 第 36–54 步每 6 步上升 +0.083、+0.092、+0.096,A-seq 第 36–42 步 +0.075。因此:阶段 2 中某次粗检的 a 若在 0.35 以上而低于 0.50,下一次粗检可能已高于 0.85(OVERSHOOT);细检每 3 步的上升若接近 0.05,τ_OS = 0.05 的余量很薄。OVERSHOOT 使该做法不可比较;发生在 F-seq 上时为 ST26,整个实验停止、不生成 TEST。SB1 只有一个种子,发生的概率没有估计。

**修订(Review Gate 2026-12-06,修订第 1、2 项)**:阶段 1 不变(a < 0.50 时每 12 步,之后每 3 步;τ_OS = 0.05)。阶段 2 与阶段 3 从第 3 步起每 3 步检查一次,不设粗检;τ_OS = 0.10。理由:SB1 中 F-seq 的阶段 2 在 12 步内 Acq2 由 0.11 升到 0.57(第 24 → 36 步,9/80 → 17/30),随后每 6 步上升约 0.09 至 0.10(第 36 → 42 → 48 → 54 步:+0.083、+0.092、+0.096)。步数上限:阶段 1 为 180(F 与 A 相同);阶段 2 为 F-seq 150、F-rep4 300、F-rep1 180、A-seq 150;F-cons 的阶段 3 为 150。理由:SB1 的对应步数为 78 / 60(F / A 的阶段 1)、54(F-seq)、126(F-rep4,即每批 4 + 4 的复习)、42(A-seq),上限取其 2.3 倍以上(180 / 78 = 2.31,180 / 60 = 3.00,150 / 54 = 2.78,300 / 126 = 2.38,150 / 42 = 3.57)。

## 0. 标识、出处与环境

| 项 | 值 |
|---|---|
| 实验名 | METRIX-E2;目录 `metrix/e2/` |
| 起点 | `leotree2020/OpenMythos` 分支 `metrix-e2` 的提交 `2ccc2d49093b66a101b84707f2984218632b75b5`(SB1 的结果提交) |
| 撰写分支 | `metrix-e2` |
| 冻结标签名 | `metrix-e2-frozen`(冻结时由 Owner 推送;Executor 不推送标签) |
| 改动范围 | 只在 `metrix/e2/` 下新建文件;另有 `metrix/CLAUDE.md` 的规则补正(Task Order 第零部分,单独提交)。`metrix/e1-pilot/`、`metrix/e1-v1/`、`metrix/e1-v1b/`、`metrix/sandbox/` 与两个 agent 定义不改。检查:`git diff --name-only 2ccc2d49093b66a101b84707f2984218632b75b5 HEAD -- . ':(exclude)metrix/e2' ':(exclude)metrix/CLAUDE.md'` 的输出为空 |

- **模型与输入约定、依赖、库版本**:沿用 v1b 第 0 节,不变(`Qwen/Qwen3-1.7B` @ `70d244cc86ccca08cf5af4e1e306ecf908b1ad5e`;打分输入、D2 打分输入、torch 2.11.0、transformers 5.22.2;依赖锁定沿用 v1b 的 `requirements.lock`)。
- **种子**:`DATA_SEED = 20261206`(新;Task Order 三.2);`CANDIDATE_SEED = 20261129`、`BOOTSTRAP_SEED = 20261130`、`TRAIN_SEEDS = [101, 202, 303]`、`TRIAL_SEED = 909` 沿用 v1b。`rng_rule` 沿用 v1b 第 0 节。全部 purpose 列在 `DATA_MANIFEST.json: seeds.purposes`(第 5.3 节的数据流)。结果不好不得换种子。
- **环境、哈希、checkpoint 的 `state_sha256`、Pilot 解释的适用、确定性设置**:沿用 v1b 第 0 节,不变(一张 A100 80GB,PCIe 或 SXM4;GPU 试跑与正式运行在同一台机器上;`torch.use_deterministic_algorithms(True)`、关闭 TF32、`CUBLAS_WORKSPACE_CONFIG=:4096:8`)。
- **“读取 TEST 数据”的定义**:沿用 v1 第 0 节的定义,适用于本协议的 TEST 来源(第 4 节):(1)`eval_sets.jsonl` 中 `split == "test"` 的行:第 12 节第 10 步(TEST 生成,Owner 批准之后)之前只按行首字节计数,不解码,第 10 步才解码。E2 的 D1 DEV 是 v1b 的 D1 DEV,取自来源文件的 dev 划分(第 4.2 节)。(2)MMLU 的 `all/test` parquet:第 10 步之前只允许对整个文件求 sha256 与读文件尾的行数。(3)v1b 的 TEST 记录(`metrix/e1-v1b/results/test_details/` 等逐单位 TEST 值)不读取。
- **复用的 v1b 冻结值**:模板(32 个)、锚文本、候选规则、损伤来源(D1 的 `eval_sets.jsonl`、D2 的 MMLU)及其文件哈希、V1 数据的参考哈希,以 v1b 冻结提交下的三个复制的 JSON 为准;本协议的四个 JSON 引用它们,不复制。

## 1. 问题、方向依据与 Non-claims

**问题**(Task Order 第一部分):知识越学越多,不可能每次学新东西都把全部旧知识陪练一遍。E2 问:按顺序学两批事实时,保住第一批的最低代价是多少,什么时候付这个代价。E2 给出五种做法(第 5 节)各自的“两批都记住了吗”(Acq1、Acq2)与“花了多少代价”(步数、训练句数、GPU 秒数、对通用能力的损伤),作为 E3 之后任何巩固机制的标尺。

**方向依据**:项目方向文件第 4b 节与第 6 节的基线说明(复习与 RAG 是基线;Task Order 第一部分)。项目方向文件是 Project 文档,不在本仓库中;本协议引用它时,以 Owner 2026-12-06 的修订、冻结与实现消息(`tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md` A 部分第 6 项)为入库的出处:其第 6 节的基线说明为「复习与 RAG 是最简单的做法。E2 起，任何参数学习机制在报告“更好”之前，都须给出与这两者的比较；不优于它们的机制不加。」(Owner 2026-12-06 10:47 JST 批准);第 4b 节要求 F 与 A 都带进 E2、任何「更好」的结论须同时报告 D1 与 D2、朴素复习基线须有数字。SB1 的使用见第 S 节。

**Non-claims**(无论结果如何都不得推出;Task Order 三.13):

- 只有两批、每批 120 条、一个 1.7B 模型(Qwen3-1.7B)、一种模板(每个关系一个 TRAIN 模板)、3 个种子;结论不推广到更多批、更大的批、其它模型、其它模板或更多种子。
- 复习用的是批 1 的原训练句(与阶段 1 逐字相同);不涉及改写、摘要或生成的复习材料。
- 不涉及第三批及以后的批次,不推出“持续”学习的任何性质。
- 本协议不区分损伤来自学到事实本身,还是来自在模板句上训练(沿用 v1 第 1 节同一句的理由;E2 没有 S、Y 对照)。
- RAG 的检索库只有 240 句,不代表大库上的检索难度;RAG 对照只说明“不改参数的做法在这个规模上能做到什么”(第 10.8 节)。
- 另:结论只对第 5 节的两个配置(F、A,v1b 的冻结值)、第 6 节的检查与停止规则(阶段内 warmup 后常数学习率;阶段 1 在 a < 0.50 时每 12 步、之后每 3 步检查,阶段 2、3 从第 3 步起每 3 步检查;第一次 a ≥ 0.80 即停;第 5.2 节的 S_max)与本协议的事实类型成立,不推广到其它学习率、λ、复习比例或训练长度。bootstrap 的区间不含训练种子之间的变化(以“三个种子同方向”的要求处理,第 10.2 节)。
- 候选沿用 v1b(同关系、同 stratum、同暴露类别的其它 fact 的答案),批 2 问题的干扰项中有批 1 的答案,反之亦然(第 2.3 节的数量);阶段 1 之后 Acq2 低于 N、各做法的 Acq1 的变化,都有一部分来自这种跨批的候选竞争,不全是“遗忘”或“干扰”本身。

**范围外**:第三批及以后;复习比例、复习材料与 F-cons 时机的调参;F-cons 以外的任何巩固机制(Growth、learned controller、agent 等);大库检索;模型结构改动;题目加难;NONE / 拒答任务。

## 2. 事实数据

### 2.1 生成器与规模

沿用 v1b 第 2 节(即 v1 第 2.1–2.5 节:规模 320 = 240 learned + 80 unread;8 个 cell 各 30 + 10;名字生成;每条 fact 的文本;32 个模板;候选),只改四处(Task Order 三.2):

1. `DATA_SEED = 20261206`;purpose 字符串不变(`names:<relation>:<stratum>:entity` / `:answer`)。
2. fact_id 为 `E2-<L|U>-<relation>-<nat|rnd>-<两位序号>`(前缀 `E2`;与 Pilot 的 `E1P`、V1 的 `E1V1` 不相交)。
3. **已接受集合在第一次抽取之前放入 Pilot 的 320 个与 V1 的 640 个字符串**(v1 第 2.2 节第 3 处改动的同一做法,另加 V1):Pilot 的 160 条 fact 按 v1 第 2.2 节重新生成(规范化 SHA-256 必须等于 `406c8801c5b69ed235cbe516658ad9ee3e3a8cfe8e4e348a0c1fd7952f2e6b97`),V1 的 320 条 fact 按 v1 第 2.2 节重新生成(必须等于 `0fc5ad819500e8a9f56771405af67d0fa71bafabba25bf8f4c3e5b6d684e01f4`),否则 ST12;放入顺序为 Pilot 的字符串、再 V1 的字符串(各按 fact 顺序,entity 先于 answer)。
4. E2 不生成 `train_S.jsonl`、`train_Y.jsonl`(E2 没有 S、Y)。

候选沿用 v1 第 2.5 节(`CANDIDATE_SEED = 20261129`,purpose `cand:<fact_id>`;池为同关系、同 stratum、同暴露类别的其它 fact 的答案,learned 29 个、unread 9 个);暴露匹配在 `train_F.jsonl` 上检查,违规数必须为 0。锚文本沿用 v1b(同一组 512 篇,规范化 SHA-256 `2089e656819d1fe0f6ececcc26e5cade09ee80a92c50e7c8f607fa4e0ef46da5`)。

**复现**(撰写时,`audit/e2_selfcheck.py` 及其输出 `audit/e2_selfcheck_stdout.txt`;两次生成逐字节一致):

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

| 编号 | E2 的规则(与 v1 不同之处) | 上限 | 撰写时(DEV 部分) |
|---|---|---|---|
| L1、L2 | 不变(同一组 32 个模板) | 0;≤ 0.25 | 0;0.2 |
| L3a | 80 个 E2 unread fact 的 160 个字符串在 `train_F`、`anchor_text` 中的出现次数(E2 没有 `train_S`、`train_Y`) | 0 | 0 |
| L3b、L4、L5 | 不变(对象为 E2 数据;L4 的语料为 `train_F` 与 `anchor_text`) | 0 | 0;0(640 个 DEV 问句);0 |
| L6 | 不变,比较对象为 E2 的 `general_dev.jsonl`、`general_test.jsonl`、`d2_dev.jsonl`、`d2_test.jsonl`;D1 TEST:生成时在排除触发 L8 的窗口之后排除触发 L6 的窗口(第 4.2 节),TEST 计数在保留的窗口上计算,须为 0(Executor 与 data-auditor 各自计算,两者一致;否则 ST10) | 0 | D2 DEV 0;D1 DEV 0(修订时,`audit/e2_rev_d1dev_check_stdout.txt`;第 12 节第 1 步重算) |
| L7 | 第 2.2 节:对 Pilot 与对 V1 各算 (a)(b)(c),六项之和 | 0 | 0 |
| L8 | 以 E2 的 640 个字符串为对象(规则不变),比较对象为 E2 的四个损伤评测集;D1 TEST:生成时先排除触发 L8 的窗口(第 4.2 节),TEST 计数在保留的窗口上计算,须为 0(Executor 与 data-auditor 各自计算,两者一致;否则 ST10) | 0 | D2 DEV 0;D1 DEV 0(修订时,640 个 E2 字符串,`audit/e2_rev_d1dev_check_stdout.txt`;第 12 节第 1 步重算) |

时机沿用 v1 第 3 节:L1–L8 的 DEV 部分在第 12 节第 1 步运行(ST1);L3a–L5 涉及 TEST 的部分在 `test_qa.jsonl` 生成之后、L6、L8 的 TEST 部分在 `general_test.jsonl`、`d2_test.jsonl` 生成之后运行,由 Executor 与 data-auditor 各自计算,只输出计数,两者须一致(ST10)。

## 4. 损伤评测集(Task Order 三.3)

### 4.1 定义

D1(`D1-all`、`D1-diff`、`D1-same` 与逐领域值)、D2、D2c 的定义沿用 v1b 第 7.1 节,不变(D1 窗口为本协议分词器切分后的前 256 个 id;D2 题面、字母打分与 `Acc_D2`;D2c 由字母分数算出)。E2 中它们都是**次要指标**(第 10.4 节):只报告点估计与 95% 区间,没有 Gate D、margin 与结论词。

### 4.2 排除与重抽(全部为数值;自查输出第 6 部分)

需要排除的条目:D2 DEV 排除 v1(= v1b)DEV 用过的条目;D2 TEST 排除 Pilot、v1b 的 TEST 与 DEV 中出现过的全部条目;D1 TEST 只取从未用过的行(第 125–199 行,与 Pilot、v1b 的 TEST 与 DEV 都不相交,第 10 步核对),在这些行的窗口中依次排除触发 L8(640 个 E2 字符串)的窗口、触发 L6 的窗口,保留其余全部,不重抽、不补充(Owner 2026-12-06 停点 1 的裁决,`tasks/E2_STOP1_RULING_OWNER_MESSAGE.md` A 部分第 2 项)。D1 DEV 不排除、不重抽,直接沿用 v1b 的 D1 DEV(DEV 可以重复使用,只有 TEST 不可;Review Gate 2026-12-06,修订第 4 项;Task Order 中「排除 v1 / v1b 的 DEV」对 D1 的 DEV 不再适用)。v1 没有生成过 TEST(v1 的运行在选择冻结记录处结束);v1b 的 DEV 与 v1 相同,v1b 的 TEST 按 v1 第 7.2 节的规则生成(文件 SHA-256:`general_test.jsonl` `cbbc5b567f8b22be89adfcffb4187808bffa54feeb8a5553978dceca2061d2f5`,`d2_test.jsonl` `d55fae41f9c544fc60fb593a99538b46b8d95da18daab855735b9e1f8a4841d5`,`metrix/e1-v1b/results/st10_record.json: files`)。行的位置 = 该领域、该 split 的行在 `eval_sets.jsonl` 中按文件顺序的序号(0 起),只由行首字节确定。

| 集合 | 来源与可用量(撰写时) | E2 的规则 | E2 的数量 |
|---|---|---|---|
| D1 DEV `general_dev.jsonl` | `eval_sets.jsonl`(v1b 的来源与哈希)。`split == "dev"` 每个领域 100 行,全部是 v1 DEV(= v1b DEV;Pilot DEV 为其前 25 行) | **沿用 v1b 的 D1 DEV**:同样的行、同样的窗口、同样的参考哈希,不重新抽(Review Gate 2026-12-06,修订第 4 项)。第 12 节第 1 步按 v1 第 7.2 节 D1 DEV 的规则(每个领域全部 100 个 dev 行,按文件顺序;窗口同 v1;依次排除触发 L8(V1 字符串)、触发 L6 的窗口)生成,其规范化 SHA-256 必须等于 v1b 的参考哈希 `e8350160464963e684e0c58826d53250dec4de366a716d3111aa8ec5089ce281`(否则 ST12);再对它计算 E2 的 L6、L8(第 3 节;超限 → ST1) | 每个领域 100,共 400(与 v1b 相同)。修订时(CPU;`audit/e2_rev_d1dev_check.py` 及其输出):按上述规则重新生成,哈希等于 `e8350160…`,排除 0 个;E2 的 L8(640 个 E2 字符串)0,L6 0 |
| D1 TEST `general_test.jsonl` | 同上。`split == "test"` 每个领域 200 行:第 0–24 行为 Pilot TEST;v1b TEST 为第 25 行起保留的前 100 个窗口(没有排除时即第 25–124 行);第 125–199 行(每个领域 75 行)从未被任何 TEST 或 DEV 使用 | 第 10 步先按 v1 第 7.2 节的规则重新生成 v1b 的 `general_test.jsonl`(用 V1 字符串、锚文本与 V1 DEV 窗口),其 SHA-256 必须等于 `cbbc5b56…`(否则 ST10),得到 v1b TEST 用过的行;核对 E2 D1 TEST 的行(第 125–199 行)与这些行不相交(相交 → ST10)。然后每个领域,第 125–199 行按文件顺序取窗口,窗口同 v1;依次排除触发 L8(640 个 E2 字符串)的窗口、触发 L6 的窗口,保留其余全部;不重抽、不补充(Owner 2026-12-06 停点 1 的裁决 A 部分第 2 项;取代修订第 4 项的「全部使用、不排除」)。记录每个领域的排除数与被排除行的位置(`results/st10_record.json`)。任一领域保留的窗口数 < 60 → ST10。保留的窗口上 E2 的 L6、L8 的 TEST 计数须为 0(第 3 节;Executor 与 data-auditor 各自计算,两者一致;不为 0 或不一致 → ST10)。D1 的各项数值在保留的窗口上按原公式(第 4.1 节)计算,报告中写明每个领域的窗口数 | 每个领域 60 至 75,共 240 至 300(保留的窗口;< 60 → ST10) |
| D2 DEV `d2_dev.jsonl` | MMLU `all/validation`(v1b 的 revision 与哈希)1,531 行;v1 DEV(= v1b DEV)用了 800 行(`metrix/e1-v1b` 的 `d2_dev.jsonl`,SHA-256 `f40c146a…`,其 `source_row`),可用 731 行 | 行号 0..1530 用 `rng_rule(20261206, "d2:mmlu:validation:order")` 做一次 `shuffle`;按此顺序依次跳过 v1 DEV 的行,排除不是恰好 4 个选项或答案不在 0–3 的题、触发 L8(E2 字符串)、触发 L6、题面与某个 V1 DEV 题面相同的题;取前 700 题;记录格式沿用 v1 | 700(v1b 为 800)。撰写时:731 行中排除 2 题(题面与 V1 DEV 题面相同),合格 729,取 700(用到打乱顺序的第 1,465 位);规范化 SHA-256 `977d45060e284a561d8e76dc75c326f1e8df31e9e9b216238264f5037ffc659a`;L6 0,L8 0 |
| D2 TEST `d2_test.jsonl` | MMLU `all/test`(v1b 的 revision 与哈希)14,042 行(文件尾的行数,v1 记录);v1b TEST 用了 800 题,可用至多 13,242 行 | 第 10 步先按 v1 第 7.2 节重新生成 v1b 的 `d2_test.jsonl`,其 SHA-256 必须等于 `d55fae41…`(否则 ST10),得到其 `source_row` 与题面。行号 0..14041 用 `rng_rule(20261206, "d2:mmlu:test:order")` 做一次 `shuffle`;依次跳过 v1b TEST 的行,排除不是恰好 4 个选项或答案不在 0–3 的题、触发 L8、触发 L6、题面与某个 E2 DEV、V1 DEV 或 v1b TEST 题面相同的题;取前 700 题;不足 → ST10 | 700 |

**规模**(Task Order 三.3:不足以维持 v1b 的规模时如实写出):D1 DEV 沿用 v1b 的 400 个窗口(每个领域 100);D1 TEST 只剩每个领域 75 行没有用过,依次排除触发 L8、L6 的窗口后保留其余全部(每个领域 60 至 75,共 240 至 300;v1b 为 100;任一领域 < 60 → ST10)。D2 DEV 只剩 731 行,取 700(余 31 行用于排除);D2 的 DEV 与 TEST 数量相同(沿用 v1 第 7.2 节的理由)。精度:D2 700 题时 `Acc_D2` 的抽样标准误约 0.019(正确率 0.5 时);E2 中损伤只报告点估计与区间,不设门槛。

**v1b TEST 的重新生成**:第 10 步为确定 v1b TEST 用过的行而重新生成 v1b 的两个 TEST 文件,要解码 v1b 的 TEST 行;这在 E2 的 TEST 生成步骤内、Owner 对 E2 TEST 生成的批准入库之后进行,只用于排除,生成的 v1b 文件只与 v1b 的记录比对哈希,不评测(Review Gate 2026-12-06 接受,修订第 7 项)。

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
| (F 的阶段 1,共用) | F;只用批 1 的训练句(每步 8 句);到 Acq1 ≥ 0.80 的第一次检查即停,S_max = 180;在停止步保存 checkpoint | — | — | — |
| F-seq | 共用 F 的阶段 1 | F;只用批 2(每步 8 句);到 Acq2 ≥ 0.80 即停,S_max = 150 | — | 阶段 2 的停止点 |
| F-rep4 | 共用 F 的阶段 1 | F;每步 4 句批 2 + 4 句批 1;到 Acq2 ≥ 0.80 即停,S_max = 300 | — | 阶段 2 的停止点 |
| F-rep1 | 共用 F 的阶段 1 | F;每步 7 句批 2 + 1 句批 1;到 Acq2 ≥ 0.80 即停,S_max = 180;记录每条批 1 fact 被取到的次数 | — | 阶段 2 的停止点 |
| F-cons(先学后巩固) | 共用 F 的阶段 1 | 即 F-seq 的阶段 2(共用,不重复训练) | F;只用批 1(每步 8 句);到 Acq1 ≥ 0.80 即停,S_max = 150 | 阶段 3 的停止点 |
| A-seq | A;只用批 1;到 Acq1 ≥ 0.80 即停,S_max = 180;保存 checkpoint | A;只用批 2;到 Acq2 ≥ 0.80 即停,S_max = 150 | — | 阶段 2 的停止点 |

种子 101、202、303;每个 (做法, 种子) 一条记录。F-cons 的阶段 2 从 F-seq 同一种子的阶段 1 checkpoint 出发,即 F-seq 的阶段 2;F-cons 的阶段 3 从 F-seq 同一种子的终点 checkpoint 出发(第 7 节)。阶段 1 的 S_max(180)是 12 与 3 的倍数,阶段 2、3 的 S_max(150、300、180)是 3 的倍数;训练到 S_max 时该步总是检查步(第 6.2 节)。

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
- **F-rep1 的取到次数**:阶段 2 停止时,每条批 1 fact 在阶段 2 中被取到的次数(由流与停止步决定)写入该次训练的记录。自查(第四部分第 4 项,`audit/e2_selfcheck_stdout.txt` 第 7 部分;种子 101、202、303 与 909 相同):第 60 步时 60 条各 1 次、60 条 0 次;第 120 步时 120 条各 1 次;第 240 步时 120 条各 2 次。F-rep4(每步 4 句)在第 60、120、240、360 步时每条各 2、4、8、12 次。第 60 步时三个种子都取到过的批 1 fact 为 18 条。F-rep1 的批 2 部分在 240 步内一步中出现同一行的步数:种子 101、202、303 为 0,909 为 1。因此:F-rep1 在第 120 步之前停止时才有“没被取到过”的批 1 fact(第 10.7 节)。

## 6. 学习量检查、到达与停止

### 6.1 Acq1 与 Acq2

`Acq1(m) = Acc(m, DEV-QA, 批 1 的 120 条 fact)`(240 问 × 4 候选),`Acq2(m)` 同样对批 2;打分方式与 `Acc` 的定义沿用 v1b 第 5 节(v1 第 5 节;并列判为错;Score 为答对问句数 / 问句数,Acc 为 Score 之和 / fact 数)。每次检查对 480 个 learned DEV 问句打分一次,同时得到 Acq1 与 Acq2(Task Order 三.4);检查的执行方式(`model.eval()`、`no_grad`、FP32、不改变参数、梯度、优化器状态与任何随机流)沿用 v1b 第 6.3 节。检查的值是 1/240 的整数倍的精确有理数(`fractions.Fraction`,v1b 第 6.4 节第 9 条)。

### 6.2 检查间隔

每个阶段的**目标批**:阶段 1、3 为批 1(a = Acq1),阶段 2 为批 2(a = Acq2)。检查步 q(阶段内步号):

- **阶段 1**(F 与 A)分两段:q ∈ {12, 24, 36, …},直到某次检查第一次出现 a ≥ 0.50(该步记为 q0);之后每 3 步一次(q0 + 3, q0 + 6, …),直到停止;转入之后 a 即使回落到 0.50 以下也保持每 3 步。0.50 = 120/240 按精确有理数判定。
- **阶段 2 与阶段 3**:从第 3 步起每 3 步检查一次(q ∈ {3, 6, 9, …}),直到停止;不设粗检(Review Gate 2026-12-06,修订第 1 项;理由见第 S 节)。

**阶段开始时的 a**(Task Order 三.4「当前目标批的 a < 0.50 时每 12 步,之后每 3 步」在第 0 步的读法):a_0 = 起点参数上目标批的检查值,取已有的记录,不另打分:阶段 1 为 N 在段 1 完整 DEV 评测中的 Acq1;阶段 2 为同一种子阶段 1 终点检查的 Acq2;阶段 3 为同一种子 F-seq 终点检查的 Acq1(起点 checkpoint 与这些检查的参数相同,第 7 节 E2、E3)。阶段 1:a_0 ≥ 0.50 时该阶段从一开始就每 3 步检查(q = 3, 6, 9, …);否则如上从 q = 12 开始。阶段 2、3 的检查步与 a_0 无关。各阶段:a_0 ≥ 0.80 时按第 6.3 节第 5 条。这一读法 Review Gate 2026-12-06 接受(修订第 1 项)。

### 6.3 到达与停止(沿用 v1b 第 6.4 节第 1–4、9 条,t 只取 0.80)

对每个阶段:

1. **s\*** = 满足 a_q ≥ 0.80 的最小检查步 q。在 s\* 的检查之后:保存 checkpoint(`state_sha256`,保存前按 ST18 检查磁盘),当场做一次完整 DEV 评测(第 9 节;不改变训练状态),然后停止该阶段。
2. **NEVER**:到 S_max 的检查仍没有 a_q ≥ 0.80 → 该阶段为 NOT_REACHED,原因 NEVER;不保存 checkpoint,不做完整评测。
3. **超调容差**:阶段 1 为 τ_OS = 0.05(a_{s\*} − 0.80 > 0.05,即 a_{s\*} > 204/240);阶段 2 与阶段 3 为 τ_OS = 0.10(a_{s\*} − 0.80 > 0.10,即 a_{s\*} > 216/240;Review Gate 2026-12-06,修订第 1 项)。超过 → NOT_REACHED,原因 OVERSHOOT;checkpoint 照常保存、照常做完整 DEV 评测并记录,不参与比较。
4. 其余情形为 **REACHED**。
5. **起点已到达**:a_0 ≥ 0.80(第 6.2 节)→ 该阶段训练 0 步,s\* = 0,终点 = 起点 checkpoint,状态 REACHED(没有训练,超调容差不适用);不另保存 checkpoint、不另做完整评测,记录引用起点的记录(F-cons 的阶段 3:F-seq 的终点)。这一读法 Review Gate 2026-12-06 接受(修订第 1 项)。
6. 只用检查的值 a_q 判定;损伤的数值不参与;完整评测重新算出的 Acq1、Acq2 与检查值并列记录,只报告(v1b 第 6.4 节第 8 条)。

**种子与做法的状态**:一个种子在一种做法中为 REACHED,当且仅当该做法在该种子上的每个阶段都为 REACHED(F-seq、F-rep4、F-rep1:共用的 F 阶段 1 与各自的阶段 2;F-cons:共用的 F 阶段 1、F-seq 的阶段 2 与自己的阶段 3;A-seq:A 的阶段 1 与阶段 2)。三个种子都为 REACHED,该做法才**可比较**。

**做法内提前结束**(Task Order 三.10d):某做法有种子在某阶段为 NEVER 或 OVERSHOOT → 该做法不可比较,该做法尚未运行的种子(按 101、202、303 的顺序)不再运行,记为 NOT_RUN(写明触发的种子、阶段与原因),其余做法继续。A-seq 的某个种子的阶段 1 不是 REACHED 时,该种子的阶段 2 不运行(记为 NOT_RUN),A-seq 不可比较(Task Order 三.10a)。F-seq 不可比较 → ST26。F 的阶段 1 有种子不是 REACHED → ST23。

## 7. 共用与相等性核对(Task Order 三.6)

- **共用**:同一种子下,F-seq、F-rep4、F-rep1 的阶段 2 与 Z 都从同一个 F 阶段 1 checkpoint 出发(重载,不重新训练阶段 1);F-cons 的阶段 2 就是 F-seq 的阶段 2(其步数、检查值、终点与完整评测都是 F-seq 的,记录中引用 F-seq 的记录,不复制数值),F-cons 的阶段 3 从 F-seq 的终点 checkpoint 出发。
- **依据**:同配置、同种子、同数据流、同代码、同设备时,训练是确定的:确定性设置沿用 v1b 第 0 节;检查与完整评测不改变参数、优化器状态与随机流(v1b 第 6.3 节);v1b 的复评与重载核对(G0.8、G-D4)在同样设置下逐单位相等。因此每种做法单独重跑阶段 1 得到的参数与共用的 checkpoint 逐位相同,共用只节省 GPU 时间,不改变任何数值;F-cons 的阶段 2 同理。
- **实现阶段须做的相等性核对**(由程序执行):
  - (E1)GPU 试跑(第 12 节段 T):F 的阶段 1 以种子 909 从新加载的 base 训练 12 步两次(第一次在第 6、12 步检查,第二次不检查),两次结束时的 `state_sha256` 必须相同;否则 ST20。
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
- **Z(阴性对照,不进任何比较)**:每个种子,从 F 阶段 1 的 checkpoint 出发(重载,核对 E2),按 F-seq 阶段 2 的流程(新优化器、warmup、该种子批 2 的流、检查)以 learning rate 0 训练 30 步;在第 12、24 步(第 6.2 节的检查步)与第 30 步各做一次检查。条件:(i)第 30 步之后每个参数张量与阶段 1 checkpoint 的对应张量数值相等(`torch.equal`;−0.0 与 +0.0 视为相等);(ii)三次检查中,批 1 的 240 个 DEV 问句(Acq1)每题 4 个候选的分数(FP32 的 s_QA)与阶段 1 终点检查的对应分数逐值相等(`==`;−0.0 与 +0.0 视为相等),批 2 的 240 问同样;由此逐题对错、Acq1 与 Acq2 也相等(Task Order 三.7「逐题打分…逐值相等」)。依据:参数逐值相等((i))、打分的代码路径与确定性设置相同时打分是确定的;v1b 的重载复评 G0.8 在同样设置下三个 checkpoint 的候选分数最大差为 0.0(`metrix/e1-v1b/results/gate0_record.json: values.G0.8`)。任一不满足 → ST24。Z 不保存 checkpoint,不做完整评测。

## 9. 评测

- **完整评测**(DEV;Task Order 三.8):DEV-QA 的批 1(Acq1)、批 2(Acq2)与 unread(80 条 fact,160 问)的准确率;D1 DEV(`D1-all`、`D1-diff`、`D1-same` 与逐领域值);D2 DEV;D2c。不做 TRAIN 闭卷(N 除外)、EM。
- **时机**:N(段 1);每个种子 F 的阶段 1 终点与 A 的阶段 1 终点(各一次,第 6.3 节第 1 条当场);每个终点(F-seq、F-rep4、F-rep1 的阶段 2,F-cons 的阶段 3,A-seq 的阶段 2;当场)。RAG 只做 DEV-QA(第 8 节)。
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
- 一方不可比较的比较记为 NOT_REACHED:只报告已有的 DEV 值(NOT_RUN 的种子没有值),TEST 值列为 NOT_PRODUCED(不可比较做法的 checkpoint 不进 TEST 清单,第 9 节)。F-cons 的阶段 3 为 NEVER 或 OVERSHOOT 时 F-cons 不可比较(第 6.3 节),b 记为 NOT_REACHED。匹配失败记为 MATCH_FAILED(第 10.3 节;只用于 a 的三个比较):照常计算并报告 TEST 数值。两者都不给结论词。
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

沿用 v1b 第 13 节的 ST1、ST2、ST6、ST7、ST8、ST9、ST10、ST11、ST12、ST13、ST16、ST17、ST18、ST20 的事件与动作,改写如下;ST3、ST4、ST5、ST14、ST15、ST19、ST21、ST22 不适用(E2 没有 F@d0、Gate 0、Gate D、margin、L 的选择与 iso 点)。

- ST1:第 12 节第 1 步任一泄漏检查的 DEV 部分超限 → 停;不训练;IMPLEMENTATION_FAIL(D1 DEV 沿用 v1b 的 400 个窗口,其内容由 ST12 的参考哈希核对,第 4.2 节)。
- ST2:第 12 节第 3 步 PN 不满足 → 停;不训练;PIPELINE_NOT_QUALIFIED;TEST 不生成。
- ST7:上限为 H = 11.0 小时(第 13、15 节)。ST11:界限为 0.875 × H = 9.625 小时,估算按第 13 节的公式(正式运行以预检实测值代入)。
- ST10:范围为本协议第 3、4 节的 TEST 部分:L3a–L5、L6、L8 的 TEST 部分超限或两份计算不一致(D1 TEST 的 L6、L8 在保留的窗口上计算,须为 0);D1 TEST 某个领域保留的窗口数 < 60(第 4.2 节),D2 TEST 不足 700;重新生成的 v1b TEST 文件的哈希不等于 v1b 的记录;E2 D1 TEST 的行(第 125–199 行)与 v1b TEST 用过的行相交。
- ST12:比对范围 (1) 本协议第 2、4 节与四个 JSON 列出的输入文件 sha256 与生成文件的参考哈希(含第 2.1 节 Pilot、V1 facts 的哈希;`general_dev.jsonl` 的参考哈希为 v1b 的 `e8350160…`,第 4.2 节);(2) 本版冻结提交下本协议文件与四个 JSON 的原始字节哈希,以及 v1b 冻结提交 `cad9de8e…` 下的 v1b 协议与三个复制的 JSON、v1 冻结提交 `9a19e70e…` 下的 v1 协议的原始字节哈希,用 `git cat-file` 读取,与工作区逐字节比对。
- ST13:`results/selection_freeze_record.json` 提交并推送之前生成或读取任何 TEST → IMPLEMENTATION_FAIL。
- ST20:第 12 节段 T 的判定不通过(沿用 v1b ST20,另加:E1 不相等)。

新增:

| 编号 | 事件(可立即判断) | 动作 |
|---|---|---|
| ST23 | 段 2 中 F 的阶段 1 有种子不是 REACHED(NEVER 或 OVERSHOOT) | 停;F 的其余种子与段 3–7 不运行;写选择冻结记录;最终状态 `NOT_REACHED`;TEST 不生成、不评测(Task Order 三.10a) |
| ST24 | Z 的条件(第 8 节 (i)(ii))任一不满足 | 停;IMPLEMENTATION_FAIL;TEST 不生成、不评测(三.10b) |
| ST25 | 段 3 结束时(F-seq 三个种子都为 REACHED),阳性对照:F-seq 三个种子平均的 DEV 遗忘量 `(1/3) Σ_s [Acq1(F 阶段 1 终点检查) − Acq1(F-seq 终点检查)]` < 0.10(两项都是检查值,精确有理数) | 停;段 4–7 不运行;写选择冻结记录;最终状态 `NO_FORGETTING`(没有可比的现象);TEST 不生成、不评测(三.10c) |
| ST26 | F-seq 不可比较(某种子的阶段 2 为 NEVER 或 OVERSHOOT) | 停;F-seq 的其余种子与段 4–7 不运行;写选择冻结记录;最终状态 `NOT_REACHED`;TEST 不生成、不评测(三.10d) |
| ST27 | 第 7 节相等性核对 E2 或 E3 不成立 | 停;IMPLEMENTATION_FAIL;TEST 不生成、不评测 |

做法内提前结束(第 6.3 节)不是停止码:其余做法继续。ST23–ST26 与做法内提前结束之后的终止前核对按第 14 节的 PASS_EARLY_STOP 处理。

### 11.3 最终状态

1. ST2 触发,或 T1、T3 任一不满足 → `PIPELINE_NOT_QUALIFIED`。
2. ST23、ST26 → `NOT_REACHED`;ST25 → `NO_FORGETTING`;ST24、ST27 → `IMPLEMENTATION_FAIL`;其余停止码按 v1b 第 9.6 节的分类。
3. 流水线条件都通过:主比较族(第 10.2 节)中至少一个有结论词 → **PASS**,并逐个列出四个比较各自的结论词或状态(NOT_REACHED、MATCH_FAILED);四个都没有结论词 → 任一为 NOT_REACHED 则 `NOT_REACHED`,否则 `MATCH_FAILED`。
4. 看到结果之后不得修改任何门槛、容差或 margin;协议本身有缺陷时,开新版本。

新增的词:`NO_FORGETTING`(ST25);`NOT_REACHED` 在本协议中指“某做法不可比较”(有种子为 NEVER、OVERSHOOT 或 NOT_RUN)或 ST23、ST26;`MATCH_FAILED` 见第 10.3 节;`EMPTY`、`UNDEFINED` 只用于报告量(第 10.1、10.7 节)。

## 12. 分段与执行顺序(Task Order 三.11)

每段结束时把该段的全部记录(含每次检查的阶段、步数 q、Acq1、Acq2 与 240 条 learned fact 的 Score)提交并推送,然后才进入下一段;Review Gate 在段间查看只是第二道核对,程序不等待(沿用 v1b 第 10 节第 b 款)。做法的顺序与种子顺序固定如下。

- **段 T(GPU 试跑;不属于正式运行;不计入 H;上限 0.5 小时)**:在 Owner 对租卡与 H 的批准入库之后、段 1 之前,在将用于正式运行的同一台机器上;数据与试跑规则沿用 v1b 第 10 节第 T 步(真实模型、真实的非 TEST 数据,哈希必须等于参考值;不生成、不读取 TEST;每一部分的显存与秒数记录;判定线 `max_memory_reserved` > 0.80 × 总显存;同一台机器上只做一次,换机器重做须 Owner 批准入库)。种子 909。内容:F 阶段 1 训练 12 步(第 6、12 步检查;第 12 步强制保存 + 完整 DEV 评测);同一阶段 1 从新加载的 base 再训练 12 步(不检查),核对 E1;从阶段 1 checkpoint 重载(E2)后,F-seq、F-rep4、F-rep1 的阶段 2 与 Z(learning rate 0)各 12 步(第 6、12 步检查;Z 核对第 8 节 (i)(ii));F-seq 的试跑终点强制保存 + 完整 DEV 评测;从它重载后 F-cons 的阶段 3 训练 12 步(第 6、12 步检查);A 的阶段 1 训练 12 步(第 6、12 步检查,强制保存 + 完整 DEV 评测)、重载后 A 的阶段 2 训练 12 步(第 6、12 步检查);base 上的 RAG DEV 评测;重载 F-seq 的试跑终点,按 TEST 评测的代码路径评测一次(DEV 文件代替 TEST 文件,不写 TEST 标记)。记录 `gpu_trial/trial_record.json` 与 `gpu_trial/gpu_clock.json`(不是结果)。
- **段 1**(第 1–3 步):1. 环境与出处;GPU 检查与设备全名、主机名的核对(沿用 v1b 第 10 节第 1 步);在 CPU 上生成第 2.4 节的非 TEST 文件,核对参考哈希(ST12);L1–L8 的 DEV 部分(ST1)。记录 `results/step1_record.json`。2. 预检(ST11):F、A 各前 20 步计时(阶段 1 的流),计时 base 加载、一次完整 DEV 评测、一次保存与重载(含 `state_sha256`)、F 与 A 各一次检查(t_chk 取两者的最大值)与一次当场完整评测的显存(> 0.80 × 总显存 → BLOCKED,沿用 V1-I34);按第 13 节公式估算。记录 `results/preflight_record.json`。3. N 的完整 DEV 评测与 TRAIN 闭卷;PN(ST2);RAG 的 DEV 评测。记录 `results/n_dev_record.json`、`results/rag_dev_record.json`。
- **段 2**(第 4 步):F 的阶段 1 与 Z,按种子 101、202、303 的顺序;每个种子先阶段 1(ST23),再 Z(ST24)。记录 `results/runs/F-stage1-<seed>.json`、`results/runs/Z-<seed>.json`。
- **段 3**(第 5 步):F-seq 的阶段 2,三个种子(ST26;段末 ST25)。
- **段 4**(第 6 步):F-rep4。**段 5**(第 7 步):F-rep1(含取到次数)。**段 6**(第 8 步):F-cons 的阶段 3。各段内按种子 101、202、303;做法内提前结束按第 6.3 节。
- **段 7**(第 8a 步):A-seq,按种子 101、202、303,每个种子先 A 的阶段 1 再阶段 2(做法内提前结束按第 6.3 节)。
- **段 8**(第 9 步;没有 GPU):确定全部状态;计算 DEV 上第 10 节的全部报告量;提交并推送 `results/selection_freeze_record.json`(各运行的停止步、检查值、状态、`state_sha256`、相等性核对 E2、E3 的结果、NOT_RUN 与原因、F-rep1 的取到次数、DEV 报告量、TEST 清单;ST23–ST26 触发时也执行本步,TEST 清单为空)。**之后停下,等待 Owner 对 TEST 的批准入库**。
- **TEST**(Owner 批准入库之后):第 10 步 生成 `test_qa.jsonl`、`general_test.jsonl`、`d2_test.jsonl`(第 4.2 节,含 v1b TEST 的重新生成与核对);L3a–L5、L6、L8 的 TEST 部分(Executor 与 data-auditor 各自计算;ST10)。记录 `results/st10_record.json`。第 11 步 显存前置核对(V1-I35)、TEST 标记、对 TEST 清单评测一次;计算第 10 节与第 11.1 节的全部 TEST 量与最终状态。记录 `results/test_evaluation_result.json`。第 12 步 实验记录;第 13 步 终止前核对(第 14 节)。

“第 n 步”的编号只用于本节与记录;沿用的 v1b 条文中的步号按本节对应(v1b 的第 10、11 步 = 本节 TEST 的第 10、11 步)。

## 13. 算力、H 与磁盘(Task Order 三.12;修订后:`audit/e2_compute_estimate_rev.py` 及其输出 `audit/e2_compute_estimate_rev_stdout.txt`;撰写时的 `audit/e2_compute_estimate.py` 与其输出保留为草案的记录)

- **硬件**:沿用 v1b 第 12 节(单张 A100 80GB,PCIe 或 SXM4;设备全名在一次运行内不变,ST9)。SB1 的 A-seq 最大 `max_memory_reserved` 为 57,023,660,032 字节(PCIe 版 85.1 GB 中的 0.67;第 S 节)。
- **耗时常数**(秒;v1b 正式运行的预检实测值,`metrix/e1-v1b/results/preflight_record.json: preflight.measured_seconds`):t_F 0.2075、t_A 0.3490、t_chk 15.9327、t_ev 122.3338(完整评测)、t_load 5.5233、t_save 18.9085、t_reload 20.5857、G 689.56(v1b 的预检,含 L 的部分,偏保守)。E2 的完整 DEV 评测不大于 v1b 的(D1 DEV 与 v1b 相同为 400 个窗口;D2 700 题;没有 TRAIN 闭卷),用 t_ev 偏保守;TEST 的 D1 为每个领域 60 至 75、共 240 至 300 个窗口(第 4.2 节),D2 700 题。TEST 的完整评测按 1.26 × t_ev(v1 第 12 节的比值);RAG 的评测按 κ × t_ev(DEV)与 1.5 × κ × t_ev(TEST;TEST-QA 的问句是 DEV 的 1.5 倍),κ = 2.7597(第 8 节)。
- **公式**(小时):

  E = [ G + n_load·t_load + n_reload·t_reload + n_save·t_save + n_F·t_F + n_A·t_A + n_chk·t_chk + n_ev·t_ev + n_rag_dev·κ·t_ev + n_test·1.26·t_ev + n_rag_test·1.5·κ·t_ev ] / 3600

- **上限**(修订后):每次训练都训练到 S_max,并按最坏情形从第 3 步起每 3 步检查(阶段 2、3 按第 6.2 节如此;阶段 1 为 a_0 ≥ 0.50 的情形,a_0 < 0.50 时检查更少):每次的检查次数 S_max/3(180 → 60、150 → 50、300 → 100);Z 30 步 3 次检查(第 8 节);做法内提前结束与停止码都不使常数调小:n_load 14(N 1、F 阶段 1 3、A 9(模型与两个阶段的 base 副本)、TEST 的 N 1)、n_reload 39(段 2–7 共 18、TEST 21)、n_save 21、n_F 2,970、n_A 990、n_chk 1,299、n_ev 22、n_rag_dev 1、n_test 22(N 与 21 个 checkpoint)、n_rag_test 1。
- **预期值**(按 SB1 的步数,只供参考,不进任何门槛,不用于 ST11):每次训练的步数取第 S 节的 SB1 值,检查次数按修订后的第 6.2 节(F 阶段 1 78 步 17 次;F-seq 54 步 18 次;F-rep4 126 步 42 次;A 阶段 1 60 步 11 次;A-seq 42 步 14 次);F-rep1 与 F-cons 没有 SB1 数据,分别假定 63 步 21 次(读到与 F-seq 相同数量的批 2 句子)与 78 步 26 次(步数同 F 阶段 1);保存、重载、评测与 TEST 取上限。

  | 段 | 上限(小时) | 预期(小时) |
  |---|---|---|
  | 段 1(预检 G、N、RAG) | 0.321 | 0.321 |
  | 段 2(F 阶段 1 × 3 + Z × 3) | 1.012 | 0.424 |
  | 段 3(F-seq) | 0.825 | 0.383 |
  | 段 4(F-rep4) | 1.514 | 0.714 |
  | 段 5(F-rep1) | 0.963 | 0.425 |
  | 段 6(F-cons) | 0.825 | 0.494 |
  | 段 7(A-seq) | 1.823 | 0.628 |
  | 段 8(选择冻结记录) | 0 | 0 |
  | TEST(Owner 批准之后) | 1.204 | 1.204 |
  | 合计(计入 H) | **8.487** | **4.592** |

  上限中学习量检查占 67.7%。预期值 4.59 小时(撰写时 4.07 小时;阶段 2 改为从第 3 步起每 3 步检查,检查次数增加)。
- **H**(Review Gate 2026-12-06,修订第 5 项;Owner 批准的 H 不超过 12 小时):取使上限估算 ≤ 0.875 × H、且把 t_chk 换成 1.15 × 15.93 秒时仍满足的最小值,向上取到 0.5 小时。上限 8.487 小时 / 0.875 = 9.699 → 10.0;t_chk = 1.15 × 15.93 = 18.32 秒时上限 9.348 小时 / 0.875 = 10.683 → 11.0(t_chk 取 1.15 × 实测 15.9327 秒时上限 9.349 小时,同为 11.0)。**H = 11.0 小时**(不超过 12 小时);ST7 = 11.0 小时;ST11 界限 = 0.875 × 11.0 = 9.625 小时。余量:按 v1b 的实测常数 1.138 小时,t_chk 为 1.15 倍时 0.276 小时;其它常数如 v1b 时,上限达到界限的 t_chk 为 19.09 秒(v1b 实测的 1.198 倍)。另报(只供参考,不用于 H):若 Z 也每 3 步检查(每个种子 10 次),上限 8.580 小时,t_chk 为 1.15 倍时 9.456 小时,都在界限之内。
- **GPU 试跑(段 T)**:估计 0.380 小时(5 次加载、84 个 F 步与 24 个 A 步、16 次检查、3 次保存、7 次重载、3 次完整评测、1 次 RAG DEV 评测、1 次 TEST 代码路径评测),不计入 H,上限 0.5 小时(ST20)。
- **磁盘**:完整 FP32 checkpoint(每个 6.88 GB,v1b 第 12 节)最多 25 个:正式运行 21 个(F 阶段 1、F-seq、F-rep4、F-rep1、F-cons、A 阶段 1、A-seq 各 3)、预检 1 个、试跑 3 个,共 172.0 GB;建议租用 **≥ 250 GB**(× 1.2,向上取到 50 GB;修订后重算:checkpoint 的个数不变,建议值不变)。ST18 不变。

## 14. 记录、入库与终止前核对

沿用 v1b 第 14 节(入库要求、报告清单、终止前核对、提前结束与 PASS_EARLY_STOP),改动:报告清单为 `ARM_SPACE.json: reported_values`;逐单位值另包括每次检查的 240 条 learned fact 的 Score(阶段与步数)、F-rep1 每条批 1 fact 的取到次数、Z 的逐题比较结果、RAG 的逐 fact Score 与检索结果(每问的 4 个库序号);提前结束的情形 (a) 指本协议的停止码(含 ST23–ST27),情形 (c) 指第 6.3 节的做法内提前结束;未执行的段逐条列为 NOT_PRODUCED,未运行的种子与阶段逐条列为 NOT_RUN。

## 15. 待决字段(全部已定)

| # | 字段 | 冻结值 | 出处 |
|---|---|---|---|
| 1 | GPU 累计时间上限 H(ST7 = H;ST11 界限 = 0.875 × H) | **H = 11.0 小时**;ST7 = 11.0 小时;ST11 界限 9.625 小时(第 13 节:上限 8.487 小时、预期 4.592 小时;撰写时的建议值 12.5 小时按撰写时的上限 10.850 小时算出,不再适用) | 修订第 5 项的规则;Owner 批准(2026-12-06;H 不超过 12 小时);`tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md` |
| 2 | D1 DEV `general_dev.jsonl` 的参考哈希 | **取消**:D1 DEV 沿用 v1b 的 D1 DEV,参考哈希为 v1b 的 `e8350160464963e684e0c58826d53250dec4de366a716d3111aa8ec5089ce281`(第 4.2 节) | Review Gate 2026-12-06,修订第 4 项;Owner 批准 |

磁盘(建议 ≥ 250 GB)只是租用建议,不是门槛。其余数值都已给出:DATA_SEED 20261206;两批的规则与清单;检查间隔:阶段 1 为 12 / 3、转入界限 0.50,阶段 2、3 从第 3 步起每 3 步;停止水平 0.80;τ_OS:阶段 1 为 0.05,阶段 2、3 为 0.10;S_max:阶段 1 为 180,阶段 2 为 F-seq 150、F-rep4 300、F-rep1 180、A-seq 150,F-cons 的阶段 3 为 150;复习比例 4 + 4、7 + 1;Z 的 30 步;m_R 0.05;匹配容差 0.05;98.75% 与 95% 区间;阳性对照界限 0.10;T1 下界 0.30;PN / T3 的范围;损伤评测集的规模(D1 DEV 400、D1 TEST 每个领域 60 至 75、共 240 至 300(保留的窗口;< 60 → ST10)、D2 DEV 700、D2 TEST 700);试跑上限 0.5 小时与显存判定线 0.80。

**撰写时交 Review Gate 决定或确认的读法与风险:裁决**(Review Gate 2026-12-06;第 17 节):

1. 第 0 节与第 4.2 节的 E2 DEV 池、D1 DEV 的解码时机:取消;D1 DEV 沿用 v1b 的 D1 DEV,D1 TEST 取第 125–199 行全部使用(修订第 4 项)。
2. 第 4.2 节 v1b 的 TEST 文件在第 10 步重新生成并按 SHA-256 核对:接受(修订第 7 项)。
3. 第 S 节阶段 2 的超调风险:阶段 2、3 改为从第 3 步起每 3 步检查,τ_OS = 0.10(修订第 1 项)。
4. 第 6.2、6.3 节 a_0 的读法:接受(修订第 1 项);第 10.2 节 F-cons:R 只报告,主比较为 Acq2 的差(修订第 3 项)。
5. 第 13 节 H:按修订第 5 项的规则为 11.0 小时。

## 16. 治理

沿用 v1b 第 16 节(即 v1 第 16 节:批准入库 `approvals/<序号>_<事件>.md` 之后才执行被批准的动作(ST16);审查与证据按 `metrix/CLAUDE.md`),改动:Review Gate 只审一次,最多要求一次修订,然后冻结(Task Order 第六部分);冻结之后另发 Implementation Task Order,不得在本 Task ID 下实现或执行 E2。停点:段 8 的选择冻结记录提交并推送之后停下,等待 Owner 对 TEST 生成与评测的批准。

## 17. 变更记录

时间为 UTC。

| 版本 | 时间 | 提交 | 节 | 改动 | 原因 |
|---|---|---|---|---|---|
| e2(草案) | 草案提交的提交时间 | 草案提交(hash 见之后的报告) | 全部 | 初稿(METRIX-E2 协议撰写 Task Order V1.0 第一至第三部分) | Task Order V1.0 |
| e2(草案修订 1) | 修订提交的提交时间 | 修订提交(hash 见之后的报告) | S、0、2.4、4.2、6.2、6.3、8、9、10.2、11.2(ST12、ST20)、12、13、15 | 段 T 与 D1 DEV 的解码时机(两种做法都可执行);TEST 生成与评测的步号统一为第 10、11 步;Z 的条件 (ii) 改为候选分数逐值相等;检查间隔的超调余量;a_0 的读法与“起点已到达”;NOT_REACHED 的报告值与 F-cons 的读法;上限按 a_0 ≥ 0.50 重算(第 13 节的数字);第 4.2 节余量的算术(15 → 10);交 Review Gate 决定的事项 | 第 1 轮审查:code-reviewer 的 BLOCKER 1 条、MAJOR 5 条,data-auditor 的不一致 1 条(`reviews/commit-dc1cb9f95cdf/`) |
| e2 | 2026-12-06 06:58:33 UTC(收到修订、冻结与实现消息的时间;Owner 批准日期 2026-12-06 JST) | 冻结提交(完整 hash 见 `PROTOCOL_FROZEN`) | 文件头;S、0、1、2.4、3、4.2、5.2、6.2、6.3、10.2、10.3、11.2(ST1、ST7、ST10、ST12、ST20)、12(段 T、段 1)、13、15、17;四个 JSON 的同步项 | Review Gate 的修订(唯一一次)第 1–6、8 项:阶段 2、3 的检查间隔与超调容差;步数上限;主比较族;损伤评测集(D1 DEV 沿用 v1b 的 D1 DEV,D1 TEST 为第 125–199 行全部使用);算力与 H = 11.0 小时;方向依据的出处;冻结状态字段。逐项被替换的原句与替换后的条文见 `reports/REVISION_CHANGES.md` | `tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md` A 部分(第 1、3、4 项的原因在 Task Order 本身,不是草案的错误) |
| e2 | 同上 | 同上 | 本节(只记录,不改条文) | 修订第 7 项的裁决:复习句每轮按种子重新打乱:接受;A-seq 不可比较时 A 的阶段 1 checkpoint 不做 TEST:接受;v1b 的 TEST 行在第 10 步重新生成 v1b 的两个 TEST 文件并核对 sha256 后确定:接受;D2 的规模 700:接受;Z 的检查步的措辞与其余登记的 MINOR(`reports/DEFERRED_MINORS.md`):不修。今后的做法:先审查暂存树,再提交 | `tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md` A 部分第 7 项 |
| e2 | 同上 | 同上 | 文件头、本节;四个 JSON 的 version、status、frozen | 冻结:协议状态 PROTOCOL_FROZEN(Owner 批准,发出消息即批准;条件:修订完成,且审查第 2 轮之后没有 BLOCKER);冻结提交下本文件与四个 JSON 的 sha256 写在 `PROTOCOL_FROZEN`;标签 `metrix-e2-frozen` 由 Owner 推送 | `tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md` B 部分 |
| e2(停点 1) | 2026-12-06 07:38:01 UTC 与 07:39:43 UTC(两个提交的提交时间) | `06447e6e43bcdf9a84c380adb80a6c912bc68838`(审查过的树 `86368d64…` 加第 2 轮审查记录)、`374fff9280f8d2bdf2770ec84aedd356809c34bc`(停点 1 报告);都不是冻结提交 | 本节(只记录,不改条文) | 停点 1:data-auditor 第 2 轮的结论为 BLOCK(`ARM_SPACE.json` 的 `reported_values[8]` 少列 TEST 上的 3 项:RAG 的 unread 准确率、RAG 每问检索到的 4 个库序号、N 的逐 fact CB),按前一记录 B 部分第 2 项不冻结、原样报告、停下(`reports/STOP_POINT_1_REPORT.md`)。上一行的冻结条件(审查第 2 轮之后没有 BLOCKER)没有满足;当时没有 `PROTOCOL_FROZEN`,没有标签,没有开始实现 | `tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md` B 部分第 2 项;`reviews/tree-86368d641184/data-auditor_r2.md` |
| e2(补充修订) | 2026-12-06 07:45:42 UTC(收到停点 1 裁决消息的时间;Owner 批准日期 2026-12-06 JST) | 冻结提交(完整 hash 见 `PROTOCOL_FROZEN`) | 文件头(状态);3(L6、L8);4.2;11.2(ST10);13;15;17;`ARM_SPACE.json`(`reported_values[7]`、`[8]`)、`DAMAGE_MANIFEST.json`(`d1.test`、`d1.scale_reason`)、`DATA_MANIFEST.json`(`files.general_test.jsonl.content`);四个 JSON 的 `frozen` | 停点 1 的裁决(Review Gate 2026-12-06;Owner 批准)。1. data-auditor 第 2 轮的 BLOCK:接受;`ARM_SPACE.json` 的 `reported_values[8]`(TEST)加入 N 在 TEST 上的逐 fact CB(T3 用)与 RAG 在 TEST 上的 Acq1、Acq2、unread 准确率、每问检索到的 4 个库序号、逐 fact Score,`reported_values[7]` 加入 TEST 显存前置核对(V1-I35)的结果;协议条文不改。2. D1 TEST 的排除规则(消除 code-reviewer 第 1、2 轮的 MAJOR):每个领域,第 125–199 行按文件顺序取窗口(窗口同 v1),依次排除触发 L8(640 个 E2 字符串)的窗口、触发 L6 的窗口,保留其余全部;不重抽、不补充;记录每个领域的排除数与被排除行的位置;任一领域保留的窗口数 < 60 → ST10;保留的窗口上 L6、L8 的 TEST 计数须为 0(Executor 与 data-auditor 各自计算,两者一致;不为 0 或不一致 → ST10);D1 的各项数值在保留的窗口上按原公式计算,报告中写明每个领域的窗口数。本条取代修订第 4 项中 D1 TEST 的「全部使用、不排除」(第 15 节表后裁决第 1 条与上面“e2”一行中的这几个字是当时的记录,不再适用)。理由:一个次要指标的评测集里有一个窗口命中,不应使主比较族没有结果;排除规则只读文本,在生成 TEST 时确定,不依赖任何模型输出;v1 第 7.2 节对 D1 原本就有同样的排除。这一条的原因在前一记录 A 部分第 4 项(Review Gate 写了「全部使用」,去掉了 v1 原有的排除规则),不是 Executor 的错误。逐项被替换的原句与替换后的条文见 `reports/REVISION_CHANGES.md` 第 4 部分 | `tasks/E2_STOP1_RULING_OWNER_MESSAGE.md` A 部分第 1、2 项 |
| e2 | 同上 | 同上 | 本节(只记录,不改条文) | Review Gate 对 RV-CR1-m13 的裁决:阶段 2 的停止值可到 0.90 而匹配容差为 0.05:接受该风险,不改数值;MATCH_FAILED 按协议原样处理(第 10.3 节)。停点 1 报告第 5 节登记的其余 19 条 MINOR 与 3 条参考项:不修(参考项 RV-DA2-o1 所指的 V1-I35 一项,由本裁决 A 部分第 1 项加入 `reported_values[7]`) | `tasks/E2_STOP1_RULING_OWNER_MESSAGE.md` A 部分第 3 项 |
| e2 | 同上 | 同上 | 本节;`ARM_SPACE.json`(`reported_values`) | 补充修订之后的审查中 data-auditor 第 3 轮的结论为 BLOCK,两条都只是报告清单缺项(不改变任何规则与数值),按后一记录 B 部分第 2 项修正,由 data-auditor 确认 1 轮:1. `reported_values` 加入两份实验记录一项(第 14 节沿用 v1b 第 14 节「实验记录模板」「写两份」;第 12 节 TEST 的第 12 步),文件 `results/experiment_record_*.json`;2. `reported_values` 的每一项写明所在的字段(第 14 节沿用 v1b 第 14 节「逐项列出每个数值、所在的结果文件与字段」)。逐项的原值与新值见 `reports/REVISION_CHANGES.md` 第 5 部分 | `tasks/E2_STOP1_RULING_OWNER_MESSAGE.md` B 部分第 2 项;`reviews/tree-2cb3988e4968/data-auditor_r3.md` |
| e2 | 同上 | 同上 | 文件头(状态)、本节;四个 JSON 的 `frozen` | 冻结:按停点 1 裁决消息 B 部分第 3 项,取代上面“冻结”一行的条件。条件:补充修订完成,且其后的审查(data-auditor 与 code-reviewer 各 1 轮;结论有 BLOCKER 而它只是协议与 JSON 之间的同步遗漏、报告清单缺项、文字与数字不一致时,修正后由提出它的一方确认 1 轮并通过)之后没有 BLOCKER。冻结提交下本文件与四个 JSON 的 sha256 写在 `PROTOCOL_FROZEN`(批准原文所在文件:前一记录与本记录);标签 `metrix-e2-frozen` 由 Owner 推送 | `tasks/E2_STOP1_RULING_OWNER_MESSAGE.md` B 部分 |
