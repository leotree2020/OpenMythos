# METRIX-E2 协议的修订(唯一一次):被替换的原句与替换后的条文

出处:`metrix/e2/tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md` A 部分(Review Gate 2026-12-06 的审查;Owner 批准)。本文件由修订脚本在改写的同时生成:原句取自草案文件(提交 `7410a93c4648320e6ee56965d5857385d9b78cf2` 下的 `metrix/e2/METRIX_E2_PROTOCOL.md`),每一处原句在草案中恰好出现一次;没有列出的条文没有改动。修订第 7 项只记录在第 17 节,不改条文。

## 1. 协议 `METRIX_E2_PROTOCOL.md`(51 处)

### 1.1 标题(修订第 8 项)

被替换的原句:

```text
# METRIX · E2 · PROTOCOL(草案)
```

替换后的条文:

```text
# METRIX · E2 · PROTOCOL
```

### 1.2 文件头 Task ID(修订第 8 项)

被替换的原句:

```text
| Task ID | METRIX-E2 协议撰写 Task Order V1.0(`tasks/E2_PROTOCOL_TASK_ORDER_V1.md`;Owner 2026-12-06 14:08 JST 批准) |
```

替换后的条文:

```text
| Task ID | METRIX-E2 协议撰写 Task Order V1.0(`tasks/E2_PROTOCOL_TASK_ORDER_V1.md`;Owner 2026-12-06 14:08 JST 批准);修订(唯一一次)与冻结:Owner 2026-12-06 批准的「修订、冻结、实现」三合一任务(`tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md`;收到时间 2026-12-06 15:58:33 JST(06:58:33 UTC)) |
```

### 1.3 文件头 状态(修订第 8 项)

被替换的原句:

```text
| 状态 | **AWAITING_REVIEW_GATE**(草案;未冻结。没有 `PROTOCOL_FROZEN`,没有标签) |
```

替换后的条文:

```text
| 状态 | **PROTOCOL_FROZEN**(Owner 批准,2026-12-06 JST(发出消息即批准);收到批准的时间 2026-12-06 15:58:33 JST(06:58:33 UTC);原文 `tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md`。条件:A 部分的修订完成,且 B 部分的审查(code-reviewer 与 data-auditor 各最多 2 轮)之后没有 BLOCKER(同一记录 B 部分第 2、3 项)。冻结提交的完整 hash 与该提交下本文件、四个 JSON 的 sha256 写在同目录的 `PROTOCOL_FROZEN` 文件;标签 `metrix-e2-frozen` 指向冻结提交,由 Owner 推送) |
```

### 1.4 文件头 待决字段(修订第 4、5、8 项)

被替换的原句:

```text
| 待决字段 | 第 15 节:H(建议 12.5 小时);D1 DEV 的参考哈希(本轮未解码 D1 DEV 的来源行,第 4.2 节) |
```

替换后的条文:

```text
| 待决字段 | 无。撰写时的两项待决(第 15 节)都已定:H = 11.0 小时(ST7 = 11.0 小时;ST11 界限 = 0.875 × 11.0 = 9.625 小时;按修订第 5 项的规则算出,不超过 Owner 批准的 12 小时;第 13 节);D1 DEV 的参考哈希一项取消(D1 DEV 沿用 v1b 的 D1 DEV,参考哈希为 v1b 的 `e8350160…`;第 4.2 节)。Owner 批准,2026-12-06(`tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md` A 部分第 4、5、8 项) |
```

### 1.5 第 S 节表 阶段 1 一行(修订第 2 项)

被替换的原句:

```text
| 阶段 1 到达 Acq1 ≥ 0.80 的步数 | F 78 步(0.8208);A 60 步(0.8417) | S_max = 240 的余量(第 5.2 节);第 13 节的预期值 |
```

替换后的条文:

```text
| 阶段 1 到达 Acq1 ≥ 0.80 的步数 | F 78 步(0.8208);A 60 步(0.8417) | 阶段 1 的 S_max = 180(第 5.2 节;F 为 SB1 步数的 2.31 倍,A 为 3.00 倍;本节末段);第 13 节的预期值 |
```

### 1.6 第 S 节表 阶段 2 一行(修订第 2 项)

被替换的原句:

```text
| 阶段 2 到达 Acq2 ≥ 0.80 的步数 | F-seq 54 步;A-seq 42 步;每批 4 + 4 的复习 126 步 | F-rep4 的 S_max = 360(SB1 的 126 步已超过 120,240 的余量不足);第 13 节的预期值 |
```

替换后的条文:

```text
| 阶段 2 到达 Acq2 ≥ 0.80 的步数 | F-seq 54 步;A-seq 42 步;每批 4 + 4 的复习 126 步 | 阶段 2 的 S_max:F-seq 150(SB1 步数的 2.78 倍)、F-rep4 300(2.38 倍)、A-seq 150(3.57 倍);F-rep1 180、F-cons 的阶段 3 150(SB1 没有对应的臂)(第 5.2 节;本节末段);第 13 节的预期值 |
```

### 1.7 第 S 节表 检查间隔一行(修订第 1 项)

被替换的原句:

```text
| 检查间隔 | SB1:a < 0.50 时每 12 步,之后每 6 步;a 在 12 步之内可从 0.22 升到 0.73(A-seq 阶段 2 第 24 → 36 步) | 本协议取 a < 0.50 时每 12 步、之后每 3 步(Task Order 三.4);超调容差 0.05 沿用 v1b |
```

替换后的条文:

```text
| 检查间隔 | SB1:a < 0.50 时每 12 步,之后每 6 步;a 在 12 步之内可从 0.22 升到 0.73(A-seq 阶段 2 第 24 → 36 步) | 阶段 1:a < 0.50 时每 12 步、之后每 3 步,超调容差 0.05(Task Order 三.4;沿用 v1b);阶段 2 与阶段 3:从第 3 步起每 3 步,不设粗检,超调容差 0.10(Review Gate 2026-12-06,修订第 1 项;理由见本节末段) |
```

### 1.8 第 S 节末段(检查间隔与超调的余量)的末两句(修订第 1、2 项)

被替换的原句:

```text
检查间隔(Task Order 三.4)与 τ_OS(v1b 第 6.4 节)是给定的,本协议不改;SB1 只有一个种子,发生的概率没有估计。是否接受这一风险由 Review Gate 决定(第 15 节)。
```

替换后的条文:

```text
SB1 只有一个种子,发生的概率没有估计。

**修订(Review Gate 2026-12-06,修订第 1、2 项)**:阶段 1 不变(a < 0.50 时每 12 步,之后每 3 步;τ_OS = 0.05)。阶段 2 与阶段 3 从第 3 步起每 3 步检查一次,不设粗检;τ_OS = 0.10。理由:SB1 中 F-seq 的阶段 2 在 12 步内 Acq2 由 0.11 升到 0.57(第 24 → 36 步,9/80 → 17/30),随后每 6 步上升约 0.09 至 0.10(第 36 → 42 → 48 → 54 步:+0.083、+0.092、+0.096)。步数上限:阶段 1 为 180(F 与 A 相同);阶段 2 为 F-seq 150、F-rep4 300、F-rep1 180、A-seq 150;F-cons 的阶段 3 为 150。理由:SB1 的对应步数为 78 / 60(F / A 的阶段 1)、54(F-seq)、126(F-rep4,即每批 4 + 4 的复习)、42(A-seq),上限取其 2.3 倍以上(180 / 78 = 2.31,180 / 60 = 3.00,150 / 54 = 2.78,300 / 126 = 2.38,150 / 42 = 3.57)。
```

### 1.9 第 0 节“读取 TEST 数据”的定义(修订第 4 项)

被替换的原句:

```text
- **“读取 TEST 数据”的定义**:沿用 v1 第 0 节的定义,适用于本协议的 TEST 来源,并补充(第 4 节):(1)`eval_sets.jsonl` 中 `split == "test"` 的行:只按行首字节计数,只有两种情形例外:E2 DEV 池的行(每个领域 test 行中的第 165–199 个,0 起编号)只在生成 `general_dev.jsonl` 时解码(第 4.2 节“D1 DEV 的解码时机”:(甲)冻结之前经批准一次;(乙)第 12 节段 T 与第 1 步);其余 test 行(Pilot、v1b 的 TEST 行与 E2 TEST 池)只在第 12 节第 10 步(TEST 生成,Owner 批准之后)解码。E2 DEV 池的行在来源文件中属于 test 划分,在 E2 中是 DEV:这是对 v1 第 0 节定义的补充(请 Review Gate 确认,第 15 节)。(2)MMLU 的 `all/test` parquet:第 10 步之前只允许对整个文件求 sha256 与读文件尾的行数。(3)v1b 的 TEST 记录(`metrix/e1-v1b/results/test_details/` 等逐单位 TEST 值)不读取。
```

替换后的条文:

```text
- **“读取 TEST 数据”的定义**:沿用 v1 第 0 节的定义,适用于本协议的 TEST 来源(第 4 节):(1)`eval_sets.jsonl` 中 `split == "test"` 的行:第 12 节第 10 步(TEST 生成,Owner 批准之后)之前只按行首字节计数,不解码,第 10 步才解码。E2 的 D1 DEV 是 v1b 的 D1 DEV,取自来源文件的 dev 划分(第 4.2 节)。(2)MMLU 的 `all/test` parquet:第 10 步之前只允许对整个文件求 sha256 与读文件尾的行数。(3)v1b 的 TEST 记录(`metrix/e1-v1b/results/test_details/` 等逐单位 TEST 值)不读取。
```

### 1.10 第 1 节“方向依据”(修订第 6 项)

被替换的原句:

```text
**方向依据**:项目方向文件第 4b 节与第 6 节的基线说明(复习与 RAG 是基线;Task Order 第一部分)。该文件不在本仓库中(Executor 撰写时未找到,见报告);本协议按 Task Order 的转述引用。SB1 的使用见第 S 节。
```

替换后的条文:

```text
**方向依据**:项目方向文件第 4b 节与第 6 节的基线说明(复习与 RAG 是基线;Task Order 第一部分)。项目方向文件是 Project 文档,不在本仓库中;本协议引用它时,以 Owner 2026-12-06 的修订、冻结与实现消息(`tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md` A 部分第 6 项)为入库的出处:其第 6 节的基线说明为「复习与 RAG 是最简单的做法。E2 起，任何参数学习机制在报告“更好”之前，都须给出与这两者的比较；不优于它们的机制不加。」(Owner 2026-12-06 10:47 JST 批准);第 4b 节要求 F 与 A 都带进 E2、任何「更好」的结论须同时报告 D1 与 D2、朴素复习基线须有数字。SB1 的使用见第 S 节。
```

### 1.11 第 1 节 Non-claims“另:结论只对”一条中的检查规则(修订第 1 项)

被替换的原句:

```text
第 6 节的检查与停止规则(阶段内 warmup 后常数学习率;a < 0.50 时每 12 步、之后每 3 步检查;第一次 a ≥ 0.80 即停;第 5.2 节的 S_max)
```

替换后的条文:

```text
第 6 节的检查与停止规则(阶段内 warmup 后常数学习率;阶段 1 在 a < 0.50 时每 12 步、之后每 3 步检查,阶段 2、3 从第 3 步起每 3 步检查;第一次 a ≥ 0.80 即停;第 5.2 节的 S_max)
```

### 1.12 第 2.4 节末句的括注(修订第 4 项)

被替换的原句:

```text
(`general_dev.jsonl` 的参考哈希为待决字段,第 15 节)。
```

替换后的条文:

```text
(`general_dev.jsonl` 的参考哈希为 v1b 的 `e8350160464963e684e0c58826d53250dec4de366a716d3111aa8ec5089ce281`,第 4.2 节)。
```

### 1.13 第 3 节表 L6 一行的撰写时值(修订第 4 项)

被替换的原句:

```text
| L6 | 不变,比较对象为 E2 的 `general_dev.jsonl`、`general_test.jsonl`、`d2_dev.jsonl`、`d2_test.jsonl` | 0 | D2 DEV 0;D1 DEV 在第 12 节第 1 步计算 |
```

替换后的条文:

```text
| L6 | 不变,比较对象为 E2 的 `general_dev.jsonl`、`general_test.jsonl`、`d2_dev.jsonl`、`d2_test.jsonl` | 0 | D2 DEV 0;D1 DEV 0(修订时,`audit/e2_rev_d1dev_check_stdout.txt`;第 12 节第 1 步重算) |
```

### 1.14 第 3 节表 L8 一行的撰写时值(修订第 4 项)

被替换的原句:

```text
| L8 | 以 E2 的 640 个字符串为对象(规则不变),比较对象为 E2 的四个损伤评测集 | 0 | D2 DEV 0;D1 DEV 在第 12 节第 1 步计算 |
```

替换后的条文:

```text
| L8 | 以 E2 的 640 个字符串为对象(规则不变),比较对象为 E2 的四个损伤评测集 | 0 | D2 DEV 0;D1 DEV 0(修订时,640 个 E2 字符串,`audit/e2_rev_d1dev_check_stdout.txt`;第 12 节第 1 步重算) |
```

### 1.15 第 4.2 节首句(修订第 4 项)

被替换的原句:

```text
需要排除的条目:Pilot、v1、v1b 的 DEV 与 TEST 中出现过的全部条目。
```

替换后的条文:

```text
需要排除的条目:D2 DEV 排除 v1(= v1b)DEV 用过的条目;D2 TEST 排除 Pilot、v1b 的 TEST 与 DEV 中出现过的全部条目;D1 TEST 只取从未用过的行(第 125–199 行,与 Pilot、v1b 的 TEST 与 DEV 都不相交,第 10 步核对)。D1 DEV 不排除、不重抽,直接沿用 v1b 的 D1 DEV(DEV 可以重复使用,只有 TEST 不可;Review Gate 2026-12-06,修订第 4 项;Task Order 中「排除 v1 / v1b 的 DEV」对 D1 的 DEV 不再适用)。
```

### 1.16 第 4.2 节表 D1 DEV 一行(修订第 4 项)

被替换的原句:

```text
| D1 DEV `general_dev.jsonl` | `eval_sets.jsonl`(v1b 的来源与哈希)。`split == "dev"` 每个领域 100 行,全部是 v1 DEV(Pilot DEV 为其前 25 行),可用 0。`split == "test"` 每个领域 200 行:第 0–24 行为 Pilot TEST;v1b TEST 为第 25 行起保留的前 100 个窗口(没有排除时即第 25–124 行);其余 75 行(第 125–199 行)从未被任何 TEST 或 DEV 使用(v1b 有排除时,v1b TEST 会延伸到第 125 行之后,见下面的核对)。**E2 DEV 池 = 第 165–199 行(每个领域 35 行)**;E2 TEST 池 = 第 125–164 行(每个领域 40 行) | 每个领域,DEV 池的行按文件顺序;窗口同 v1;依次排除触发 L8(E2 字符串)、触发 L6、id 序列与某个 V1 DEV 窗口相同的窗口;取前 30 个;不足 30 → ST1 | 每个领域 30,共 120(v1b 为每个领域 100) |
```

替换后的条文:

```text
| D1 DEV `general_dev.jsonl` | `eval_sets.jsonl`(v1b 的来源与哈希)。`split == "dev"` 每个领域 100 行,全部是 v1 DEV(= v1b DEV;Pilot DEV 为其前 25 行) | **沿用 v1b 的 D1 DEV**:同样的行、同样的窗口、同样的参考哈希,不重新抽(Review Gate 2026-12-06,修订第 4 项)。第 12 节第 1 步按 v1 第 7.2 节 D1 DEV 的规则(每个领域全部 100 个 dev 行,按文件顺序;窗口同 v1;依次排除触发 L8(V1 字符串)、触发 L6 的窗口)生成,其规范化 SHA-256 必须等于 v1b 的参考哈希 `e8350160464963e684e0c58826d53250dec4de366a716d3111aa8ec5089ce281`(否则 ST12);再对它计算 E2 的 L6、L8(第 3 节;超限 → ST1) | 每个领域 100,共 400(与 v1b 相同)。修订时(CPU;`audit/e2_rev_d1dev_check.py` 及其输出):按上述规则重新生成,哈希等于 `e8350160…`,排除 0 个;E2 的 L8(640 个 E2 字符串)0,L6 0 |
```

### 1.17 第 4.2 节表 D1 TEST 一行(修订第 4 项)

被替换的原句:

```text
| D1 TEST `general_test.jsonl` | 同上 | 第 10 步先按 v1 第 7.2 节的规则重新生成 v1b 的 `general_test.jsonl`(用 V1 字符串、锚文本与 V1 DEV 窗口),其 SHA-256 必须等于 `cbbc5b56…`(否则 ST10),得到 v1b TEST 用过的行;核对 E2 DEV 池与这些行不相交(相交 → ST10)。然后每个领域,TEST 池的行按文件顺序;依次排除 v1b TEST 用过的行、触发 L8、触发 L6、id 序列与某个 E2 DEV、V1 DEV 或 v1b TEST 窗口相同的窗口;取前 30 个;不足 30 → ST10 | 每个领域 30,共 120 |
```

替换后的条文:

```text
| D1 TEST `general_test.jsonl` | 同上。`split == "test"` 每个领域 200 行:第 0–24 行为 Pilot TEST;v1b TEST 为第 25 行起保留的前 100 个窗口(没有排除时即第 25–124 行);第 125–199 行(每个领域 75 行)从未被任何 TEST 或 DEV 使用 | 第 10 步先按 v1 第 7.2 节的规则重新生成 v1b 的 `general_test.jsonl`(用 V1 字符串、锚文本与 V1 DEV 窗口),其 SHA-256 必须等于 `cbbc5b56…`(否则 ST10),得到 v1b TEST 用过的行;核对 E2 D1 TEST 的行(第 125–199 行)与这些行不相交(相交 → ST10)。然后每个领域,第 125–199 行按文件顺序**全部使用**,窗口同 v1,不排除、不抽取(Review Gate 2026-12-06,修订第 4 项);E2 的 L6、L8 的 TEST 部分按第 3 节计算(超限 → ST10) | 每个领域 75,共 300 |
```

### 1.18 第 4.2 节“缩小的理由”一段(修订第 4 项)

被替换的原句:

```text
**缩小的理由**(Task Order 三.3:不足以维持 v1b 的规模时如实写出):D1 的来源只剩每个领域 75 行没有用过,v1b 的规模(DEV、TEST 各 100)无法维持;每个领域 DEV、TEST 各取 30,TEST 池留 10 行、DEV 池留 5 行的余量,用于排除与 v1b TEST 可能的延伸(TEST 池余 10 行:v1b 在某个领域排除的窗口数与 E2 TEST 自身的排除数之和超过 10 时,E2 TEST 才可能不足 30,ST10)。D2 DEV 只剩 731 行,取 700(余 31 行用于排除)。DEV 与 TEST 数量相同(沿用 v1 第 7.2 节的理由)。精度:D2 700 题时 `Acc_D2` 的抽样标准误约 0.019(正确率 0.5 时);E2 中损伤只报告点估计与区间,不设门槛。
```

替换后的条文:

```text
**规模**(Task Order 三.3:不足以维持 v1b 的规模时如实写出):D1 DEV 沿用 v1b 的 400 个窗口(每个领域 100);D1 TEST 只剩每个领域 75 行没有用过,全部使用(每个领域 75,共 300;v1b 为 100)。D2 DEV 只剩 731 行,取 700(余 31 行用于排除);D2 的 DEV 与 TEST 数量相同(沿用 v1 第 7.2 节的理由)。精度:D2 700 题时 `Acc_D2` 的抽样标准误约 0.019(正确率 0.5 时);E2 中损伤只报告点估计与区间,不设门槛。
```

### 1.19 第 4.2 节“D1 DEV 的解码时机”一段(删去)(修订第 4 项)

被替换的原句:

```text
**D1 DEV 的解码时机**:E2 DEV 池的行属于 `eval_sets.jsonl` 的 test 划分,撰写时只计数,没有解码,因此 `general_dev.jsonl` 的参考哈希没有给出(第 15 节待决字段)。两个可选做法,请 Review Gate 决定:(甲)冻结之前,经批准由 Executor 解码 E2 DEV 池、生成 `general_dev.jsonl`,把其规范化 SHA-256 作为参考哈希写入 `DATA_MANIFEST.json`,data-auditor 独立复算;段 T 与第 1 步都与该值比对(不等 → ST20、ST12)。(乙)冻结之前不解码;段 T 按本节的规则第一次生成 `general_dev.jsonl`,其规范化 SHA-256 写入 `gpu_trial/trial_record.json`(段 T 的“哈希必须等于参考值”对其余文件照常适用,对这个文件只记录);换机器重做的试跑必须得到同一个值(不等 → ST20);第 1 步重新生成,其 SHA-256 必须等于试跑记录中的值(不等 → ST12),写入 `results/step1_record.json`,之后各步以该值为参考(ST12);data-auditor 在段 1 结束时独立复算。本草案按(乙)写第 0 节、第 12 节与 ST12、ST20。
```

替换后的条文:

```text
(删去,无替换)
```

### 1.20 第 4.2 节“v1b TEST 的重新生成”末尾的括注(修订第 7 项)

被替换的原句:

```text
不评测(请 Review Gate 确认这一做法,报告)。
```

替换后的条文:

```text
不评测(Review Gate 2026-12-06 接受,修订第 7 项)。
```

### 1.21 第 5.2 节表(第 162 行)(修订第 2 项)

被替换的原句:

```text
| (F 的阶段 1,共用) | F;只用批 1 的训练句(每步 8 句);到 Acq1 ≥ 0.80 的第一次检查即停,S_max = 240;在停止步保存 checkpoint | — | — | — |
```

替换后的条文:

```text
| (F 的阶段 1,共用) | F;只用批 1 的训练句(每步 8 句);到 Acq1 ≥ 0.80 的第一次检查即停,S_max = 180;在停止步保存 checkpoint | — | — | — |
```

### 1.22 第 5.2 节表(第 163 行)(修订第 2 项)

被替换的原句:

```text
| F-seq | 共用 F 的阶段 1 | F;只用批 2(每步 8 句);到 Acq2 ≥ 0.80 即停,S_max = 240 | — | 阶段 2 的停止点 |
```

替换后的条文:

```text
| F-seq | 共用 F 的阶段 1 | F;只用批 2(每步 8 句);到 Acq2 ≥ 0.80 即停,S_max = 150 | — | 阶段 2 的停止点 |
```

### 1.23 第 5.2 节表(第 164 行)(修订第 2 项)

被替换的原句:

```text
| F-rep4 | 共用 F 的阶段 1 | F;每步 4 句批 2 + 4 句批 1;到 Acq2 ≥ 0.80 即停,S_max = 360 | — | 阶段 2 的停止点 |
```

替换后的条文:

```text
| F-rep4 | 共用 F 的阶段 1 | F;每步 4 句批 2 + 4 句批 1;到 Acq2 ≥ 0.80 即停,S_max = 300 | — | 阶段 2 的停止点 |
```

### 1.24 第 5.2 节表(第 165 行)(修订第 2 项)

被替换的原句:

```text
| F-rep1 | 共用 F 的阶段 1 | F;每步 7 句批 2 + 1 句批 1;到 Acq2 ≥ 0.80 即停,S_max = 240;记录每条批 1 fact 被取到的次数 | — | 阶段 2 的停止点 |
```

替换后的条文:

```text
| F-rep1 | 共用 F 的阶段 1 | F;每步 7 句批 2 + 1 句批 1;到 Acq2 ≥ 0.80 即停,S_max = 180;记录每条批 1 fact 被取到的次数 | — | 阶段 2 的停止点 |
```

### 1.25 第 5.2 节表(第 166 行)(修订第 2 项)

被替换的原句:

```text
| F-cons(先学后巩固) | 共用 F 的阶段 1 | 即 F-seq 的阶段 2(共用,不重复训练) | F;只用批 1(每步 8 句);到 Acq1 ≥ 0.80 即停,S_max = 240 | 阶段 3 的停止点 |
```

替换后的条文:

```text
| F-cons(先学后巩固) | 共用 F 的阶段 1 | 即 F-seq 的阶段 2(共用,不重复训练) | F;只用批 1(每步 8 句);到 Acq1 ≥ 0.80 即停,S_max = 150 | 阶段 3 的停止点 |
```

### 1.26 第 5.2 节表 A-seq 一行(修订第 2 项)

被替换的原句:

```text
| A-seq | A;只用批 1;到 Acq1 ≥ 0.80 即停,S_max = 240;保存 checkpoint | A;只用批 2;到 Acq2 ≥ 0.80 即停,S_max = 240 | — | 阶段 2 的停止点 |
```

替换后的条文:

```text
| A-seq | A;只用批 1;到 Acq1 ≥ 0.80 即停,S_max = 180;保存 checkpoint | A;只用批 2;到 Acq2 ≥ 0.80 即停,S_max = 150 | — | 阶段 2 的停止点 |
```

### 1.27 第 5.2 节表后一段的末句(修订第 1、2 项)

被替换的原句:

```text
S_max 都是 12 与 3 的倍数,训练到 S_max 时该步总是检查步。
```

替换后的条文:

```text
阶段 1 的 S_max(180)是 12 与 3 的倍数,阶段 2、3 的 S_max(150、300、180)是 3 的倍数;训练到 S_max 时该步总是检查步(第 6.2 节)。
```

### 1.28 第 6.2 节第一段(修订第 1 项)

被替换的原句:

```text
每个阶段的**目标批**:阶段 1、3 为批 1(a = Acq1),阶段 2 为批 2(a = Acq2)。检查步 q(阶段内步号)分两段:q ∈ {12, 24, 36, …},直到某次检查第一次出现 a ≥ 0.50(该步记为 q0);之后每 3 步一次(q0 + 3, q0 + 6, …),直到停止;转入之后 a 即使回落到 0.50 以下也保持每 3 步。0.50 = 120/240 按精确有理数判定。
```

替换后的条文:

```text
每个阶段的**目标批**:阶段 1、3 为批 1(a = Acq1),阶段 2 为批 2(a = Acq2)。检查步 q(阶段内步号):

- **阶段 1**(F 与 A)分两段:q ∈ {12, 24, 36, …},直到某次检查第一次出现 a ≥ 0.50(该步记为 q0);之后每 3 步一次(q0 + 3, q0 + 6, …),直到停止;转入之后 a 即使回落到 0.50 以下也保持每 3 步。0.50 = 120/240 按精确有理数判定。
- **阶段 2 与阶段 3**:从第 3 步起每 3 步检查一次(q ∈ {3, 6, 9, …}),直到停止;不设粗检(Review Gate 2026-12-06,修订第 1 项;理由见第 S 节)。
```

### 1.29 第 6.2 节“阶段开始时的 a”一段的末四句(修订第 1 项)

被替换的原句:

```text
a_0 ≥ 0.50 时该阶段从一开始就每 3 步检查(q = 3, 6, 9, …);否则如上从 q = 12 开始。按 SB1(第 S 节),预计只有 F-cons 的阶段 3 会出现 a_0 ≥ 0.50(SB1 中 F-seq 终点的 Acq1 为 29/48)。这一读法请 Review Gate 确认(第 15 节)。
```

替换后的条文:

```text
阶段 1:a_0 ≥ 0.50 时该阶段从一开始就每 3 步检查(q = 3, 6, 9, …);否则如上从 q = 12 开始。阶段 2、3 的检查步与 a_0 无关。各阶段:a_0 ≥ 0.80 时按第 6.3 节第 5 条。这一读法 Review Gate 2026-12-06 接受(修订第 1 项)。
```

### 1.30 第 6.3 节第 3 条(修订第 1 项)

被替换的原句:

```text
3. **超调容差**:τ_OS = 0.05;a_{s\*} − 0.80 > 0.05(即 a_{s\*} > 204/240)→ NOT_REACHED,原因 OVERSHOOT;checkpoint 照常保存、照常做完整 DEV 评测并记录,不参与比较。
```

替换后的条文:

```text
3. **超调容差**:阶段 1 为 τ_OS = 0.05(a_{s\*} − 0.80 > 0.05,即 a_{s\*} > 204/240);阶段 2 与阶段 3 为 τ_OS = 0.10(a_{s\*} − 0.80 > 0.10,即 a_{s\*} > 216/240;Review Gate 2026-12-06,修订第 1 项)。超过 → NOT_REACHED,原因 OVERSHOOT;checkpoint 照常保存、照常做完整 DEV 评测并记录,不参与比较。
```

### 1.31 第 6.3 节第 5 条的末句(修订第 1 项)

被替换的原句:

```text
记录引用起点的记录(F-cons 的阶段 3:F-seq 的终点)。这一读法请 Review Gate 确认(第 15 节)。
```

替换后的条文:

```text
记录引用起点的记录(F-cons 的阶段 3:F-seq 的终点)。这一读法 Review Gate 2026-12-06 接受(修订第 1 项)。
```

### 1.32 第 10.2 节全文(修订第 3 项)

被替换的原句:

```text
### 10.2 主比较族(TEST,4 个)

- Δ_X = R(X) − R(F-seq),X ∈ {F-rep4, F-rep1, F-cons, A-seq};fact 级配对 bootstrap,单位为批 1 的 120 条 fact(每层 60 条),先对种子取平均;每个种子另报点估计 Δ_s = R(X_s) − R(F-seq_s)。
- 多重比较:族内 Bonferroni,各用 **98.75%** 区间(第 0.625 与 99.375 百分位)。其余全部为次要。
- **m_R = 0.05**。
- **结论词**(沿用 v1b 第 9.4 节(v1 第 9.4 节)的规则,方向按 R 越大越好调整;[lo, hi] 为 98.75% 区间,Δ_s 为三个种子的点估计):
  - **superior**:lo > 0,且三个 Δ_s 都 > 0;
  - **non-inferior**:不是 superior,lo > −m_R,且三个 Δ_s 都 > −m_R;
  - **inferior**:hi < −m_R,且三个 Δ_s 都 < −m_R;
  - **inconclusive**:其余情形。
  四者互斥且穷尽。要求三个种子的点估计同方向,是因为 bootstrap 只对 fact 重抽,不包含种子之间的变化(v1 第 7.3、9.4 节的理由)。
- 一方不可比较的比较记为 NOT_REACHED:只报告已有的 DEV 值(NOT_RUN 的种子没有值),TEST 值列为 NOT_PRODUCED(不可比较做法的 checkpoint 不进 TEST 清单,第 9 节)。匹配失败记为 MATCH_FAILED(第 10.3 节):照常计算并报告 TEST 数值。两者都不给结论词。
- **F-cons 的读法**:F-cons 的终点由阶段 3 的停止规则决定,它在 DEV 上的终点 Acq1 按构造在 [0.80, 0.85] 之内(REACHED),或等于 F-seq 的终点(第 6.3 节第 5 条);因此 R(F-cons) − R(F-seq) 为正主要来自构造。F-cons 的信息在于代价(阶段 3 的步数,第 10.5 节)与批 2 的保持(第 10.3 节 F-cons 的 Acq2 差)。
```

替换后的条文:

```text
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
```

### 1.33 第 10.3 节第二条(修订第 3 项)

被替换的原句:

```text
- F-cons 不做此项匹配。`Acq2_TEST(F-cons) − Acq2_TEST(F-seq)` 为第二个报告量:95% 区间(配对 bootstrap,单位为批 2 的 120 条 fact)与同样规则的结论词(m = 0.05,Acq2 越大越好;标为“次要”,不进最终状态)。
```

替换后的条文:

```text
- F-cons 不做此项匹配;`Acq2_TEST(F-cons) − Acq2_TEST(F-seq)` 是主比较族的 b(第 10.2 节)。
```

### 1.34 第 11.2 节 ST1(修订第 4 项)

被替换的原句:

```text
- ST1:第 12 节第 1 步任一泄漏检查的 DEV 部分超限,或某个领域的 D1 DEV 不足 30 个窗口 → 停;不训练;IMPLEMENTATION_FAIL(超限)或 BLOCKED(不足)。
```

替换后的条文:

```text
- ST1:第 12 节第 1 步任一泄漏检查的 DEV 部分超限 → 停;不训练;IMPLEMENTATION_FAIL(D1 DEV 沿用 v1b 的 400 个窗口,其内容由 ST12 的参考哈希核对,第 4.2 节)。
```

### 1.35 第 11.2 节 ST7 与 ST11(修订第 5 项)

被替换的原句:

```text
- ST7:上限为 H(第 15 节待决字段;建议 12.5 小时)。ST11:界限为 0.875 × H,
```

替换后的条文:

```text
- ST7:上限为 H = 11.0 小时(第 13、15 节)。ST11:界限为 0.875 × H = 9.625 小时,
```

### 1.36 第 11.2 节 ST10 的后半(修订第 4 项)

被替换的原句:

```text
;D1、D2 TEST 不足;重新生成的 v1b TEST 文件的哈希不等于 v1b 的记录;E2 DEV 池与 v1b TEST 用过的行相交。
```

替换后的条文:

```text
;D1 TEST 某个领域的窗口数不是 75,D2 TEST 不足 700;重新生成的 v1b TEST 文件的哈希不等于 v1b 的记录;E2 D1 TEST 的行(第 125–199 行)与 v1b TEST 用过的行相交。
```

### 1.37 第 11.2 节 ST12 中 general_dev 的括注(修订第 4 项)

被替换的原句:

```text
`general_dev.jsonl` 按第 4.2 节“D1 DEV 的解码时机”:(甲)为冻结的参考哈希;(乙)第 1 步与段 T 的记录比对,之后以 `results/step1_record.json` 中的值为准)
```

替换后的条文:

```text
`general_dev.jsonl` 的参考哈希为 v1b 的 `e8350160…`,第 4.2 节)
```

### 1.38 第 11.2 节 ST20(修订第 4 项)

被替换的原句:

```text
- ST20:第 12 节段 T 的判定不通过(沿用 v1b ST20,另加:E1 不相等;(乙)下换机器重做的试跑生成的 `general_dev.jsonl` 与首次试跑记录的 SHA-256 不等;(甲)下它与冻结的参考哈希不等)。
```

替换后的条文:

```text
- ST20:第 12 节段 T 的判定不通过(沿用 v1b ST20,另加:E1 不相等)。
```

### 1.39 第 12 节段 T 中 general_dev 的括注(修订第 4 项)

被替换的原句:

```text
哈希必须等于参考值,`general_dev.jsonl` 按第 4.2 节“D1 DEV 的解码时机”;不生成、不读取 TEST;
```

替换后的条文:

```text
哈希必须等于参考值;不生成、不读取 TEST;
```

### 1.40 第 12 节段 1 第 1 步中 general_dev 的括注(修订第 4 项)

被替换的原句:

```text
核对参考哈希(ST12;`general_dev.jsonl` 按第 4.2 节“D1 DEV 的解码时机”);
```

替换后的条文:

```text
核对参考哈希(ST12);
```

### 1.41 第 13 节标题(修订第 5 项)

被替换的原句:

```text
## 13. 算力、H 与磁盘(Task Order 三.12;`audit/e2_compute_estimate.py` 及其输出 `audit/e2_compute_estimate_stdout.txt`)
```

替换后的条文:

```text
## 13. 算力、H 与磁盘(Task Order 三.12;修订后:`audit/e2_compute_estimate_rev.py` 及其输出 `audit/e2_compute_estimate_rev_stdout.txt`;撰写时的 `audit/e2_compute_estimate.py` 与其输出保留为草案的记录)
```

### 1.42 第 13 节耗时常数中关于完整评测规模的一句(修订第 4 项)

被替换的原句:

```text
E2 的完整评测比 v1b 的小(D1 120 个窗口、D2 700 题、没有 TRAIN 闭卷),用 t_ev 偏保守。
```

替换后的条文:

```text
E2 的完整 DEV 评测不大于 v1b 的(D1 DEV 与 v1b 相同为 400 个窗口;D2 700 题;没有 TRAIN 闭卷),用 t_ev 偏保守;TEST 的 D1 为 300 个窗口、D2 700 题。
```

### 1.43 第 13 节“上限”一条(修订第 5 项)

被替换的原句:

```text
- **上限**(每次训练的起点都有 a_0 ≥ 0.50(第 6.2 节),从第 3 步起每 3 步检查,并训练到 S_max:每次的检查次数 S_max/3,S_max = 240 时 80、360 时 120;Z 30 步 3 次检查;做法内提前结束与停止码都不使常数调小):n_load 14(N 1、F 阶段 1 3、A 9(模型与两个阶段的 base 副本)、TEST 的 N 1)、n_reload 39(段 2–7 共 18、TEST 21)、n_save 21、n_F 4050、n_A 1440、n_chk 1809、n_ev 22、n_rag_dev 1、n_test 22(N 与 21 个 checkpoint)、n_rag_test 1。
```

替换后的条文:

```text
- **上限**(修订后):每次训练都训练到 S_max,并按最坏情形从第 3 步起每 3 步检查(阶段 2、3 按第 6.2 节如此;阶段 1 为 a_0 ≥ 0.50 的情形,a_0 < 0.50 时检查更少):每次的检查次数 S_max/3(180 → 60、150 → 50、300 → 100);Z 30 步 3 次检查(第 8 节);做法内提前结束与停止码都不使常数调小:n_load 14(N 1、F 阶段 1 3、A 9(模型与两个阶段的 base 副本)、TEST 的 N 1)、n_reload 39(段 2–7 共 18、TEST 21)、n_save 21、n_F 2,970、n_A 990、n_chk 1,299、n_ev 22、n_rag_dev 1、n_test 22(N 与 21 个 checkpoint)、n_rag_test 1。
```

### 1.44 第 13 节“预期值”一条(修订第 5 项)

被替换的原句:

```text
- **预期值**(按 SB1 的步数,只供参考,不进任何门槛,不用于 ST11):每次训练的步数与检查次数取第 S 节的 SB1 值(F 阶段 1 78 步 17 次;F-seq 54 步 9 次;F-rep4 126 步 30 次;A 阶段 1 60 步 11 次;A-seq 42 步 5 次);F-rep1 与 F-cons 没有 SB1 数据,分别假定 63 步 12 次(读到与 F-seq 相同数量的批 2 句子)与 78 步 26 次(步数同 F 阶段 1;SB1 中 F-seq 终点的 Acq1 为 29/48 ≥ 0.50,按第 6.2 节从第 3 步起每 3 步检查);保存、重载、评测与 TEST 取上限。
```

替换后的条文:

```text
- **预期值**(按 SB1 的步数,只供参考,不进任何门槛,不用于 ST11):每次训练的步数取第 S 节的 SB1 值,检查次数按修订后的第 6.2 节(F 阶段 1 78 步 17 次;F-seq 54 步 18 次;F-rep4 126 步 42 次;A 阶段 1 60 步 11 次;A-seq 42 步 14 次);F-rep1 与 F-cons 没有 SB1 数据,分别假定 63 步 21 次(读到与 F-seq 相同数量的批 2 句子)与 78 步 26 次(步数同 F 阶段 1);保存、重载、评测与 TEST 取上限。
```

### 1.45 第 13 节分段表与表后一句(修订第 5 项)

被替换的原句:

```text
  | 段 1(预检 G、N、RAG) | 0.321 | 0.321 |
  | 段 2(F 阶段 1 × 3 + Z × 3) | 1.288 | 0.424 |
  | 段 3(F-seq) | 1.239 | 0.264 |
  | 段 4(F-rep4) | 1.790 | 0.555 |
  | 段 5(F-rep1) | 1.239 | 0.305 |
  | 段 6(F-cons) | 1.239 | 0.494 |
  | 段 7(A-seq) | 2.530 | 0.508 |
  | 段 8(选择冻结记录) | 0 | 0 |
  | TEST(Owner 批准之后) | 1.204 | 1.204 |
  | 合计(计入 H) | **10.850** | **4.075** |

  上限中学习量检查占 73.8%。预期值 4.07 小时在 Review Gate 粗算的 3.5–4.5 小时之内。
```

替换后的条文:

```text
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
```

### 1.46 第 13 节 H 一条(修订第 5 项)

被替换的原句:

```text
- **H(待决字段;第 15 节)**:建议值 = 使上限 ≤ 0.875 × H 的最小值,向上取到 0.5 小时:10.850 / 0.875 = 12.400 → **H = 12.5 小时**(ST11 界限 10.9375 小时,余量 0.088 小时)。在该 H 下,其它常数如 v1b 时上限达到界限的 t_chk 为 16.11 秒(v1b 实测 15.93 秒,高 1.1% 即达到):余量很薄,预检实测的 t_chk 或其它常数略高于 v1b 的值就会触发 ST11;请 Review Gate 在决定 H 时考虑(第 15 节)。
```

替换后的条文:

```text
- **H**(Review Gate 2026-12-06,修订第 5 项;Owner 批准的 H 不超过 12 小时):取使上限估算 ≤ 0.875 × H、且把 t_chk 换成 1.15 × 15.93 秒时仍满足的最小值,向上取到 0.5 小时。上限 8.487 小时 / 0.875 = 9.699 → 10.0;t_chk = 1.15 × 15.93 = 18.32 秒时上限 9.348 小时 / 0.875 = 10.683 → 11.0(t_chk 取 1.15 × 实测 15.9327 秒时上限 9.349 小时,同为 11.0)。**H = 11.0 小时**(不超过 12 小时);ST7 = 11.0 小时;ST11 界限 = 0.875 × 11.0 = 9.625 小时。余量:按 v1b 的实测常数 1.138 小时,t_chk 为 1.15 倍时 0.276 小时;其它常数如 v1b 时,上限达到界限的 t_chk 为 19.09 秒(v1b 实测的 1.198 倍)。另报(只供参考,不用于 H):若 Z 也每 3 步检查(每个种子 10 次),上限 8.580 小时,t_chk 为 1.15 倍时 9.456 小时,都在界限之内。
```

### 1.47 第 13 节磁盘一条的末句(修订第 5 项)

被替换的原句:

```text
建议租用 **≥ 250 GB**(× 1.2,向上取到 50 GB)。ST18 不变。
```

替换后的条文:

```text
建议租用 **≥ 250 GB**(× 1.2,向上取到 50 GB;修订后重算:checkpoint 的个数不变,建议值不变)。ST18 不变。
```

### 1.48 第 15 节标题与表(修订第 8 项)

被替换的原句:

```text
## 15. 待决字段

| # | 字段 | 撰写时的值 | 建议 |
|---|---|---|---|
| 1 | GPU 累计时间上限 H(ST7 = H;ST11 界限 = 0.875 × H) | 上限估算 10.850 小时;预期 4.075 小时(第 13 节) | **12.5 小时**(第 13 节的规则;Task Order 三.12);该值下 ST11 的余量只有 0.088 小时(第 13 节) |
| 2 | D1 DEV `general_dev.jsonl` 的参考哈希 | 撰写时未解码 E2 DEV 池(第 4.2 节) | 第 4.2 节(甲)或(乙),请 Review Gate 决定;本草案按(乙) |
```

替换后的条文:

```text
## 15. 待决字段(全部已定)

| # | 字段 | 冻结值 | 出处 |
|---|---|---|---|
| 1 | GPU 累计时间上限 H(ST7 = H;ST11 界限 = 0.875 × H) | **H = 11.0 小时**;ST7 = 11.0 小时;ST11 界限 9.625 小时(第 13 节:上限 8.487 小时、预期 4.592 小时;撰写时的建议值 12.5 小时按撰写时的上限 10.850 小时算出,不再适用) | 修订第 5 项的规则;Owner 批准(2026-12-06;H 不超过 12 小时);`tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md` |
| 2 | D1 DEV `general_dev.jsonl` 的参考哈希 | **取消**:D1 DEV 沿用 v1b 的 D1 DEV,参考哈希为 v1b 的 `e8350160464963e684e0c58826d53250dec4de366a716d3111aa8ec5089ce281`(第 4.2 节) | Review Gate 2026-12-06,修订第 4 项;Owner 批准 |
```

### 1.49 第 15 节表后一段(修订第 1、2、3、4、8 项)

被替换的原句:

```text
磁盘(建议 ≥ 250 GB)只是租用建议,不是门槛。其余数值都已给出:DATA_SEED 20261206;两批的规则与清单;检查间隔 12 / 3、转入界限 0.50、停止水平 0.80、τ_OS 0.05;S_max 240 / 360;复习比例 4 + 4、7 + 1;Z 的 30 步;m_R 0.05;匹配容差 0.05;98.75% 与 95% 区间;阳性对照界限 0.10;T1 下界 0.30;PN / T3 的范围;损伤评测集的规模;试跑上限 0.5 小时与显存判定线 0.80。
```

替换后的条文:

```text
磁盘(建议 ≥ 250 GB)只是租用建议,不是门槛。其余数值都已给出:DATA_SEED 20261206;两批的规则与清单;检查间隔:阶段 1 为 12 / 3、转入界限 0.50,阶段 2、3 从第 3 步起每 3 步;停止水平 0.80;τ_OS:阶段 1 为 0.05,阶段 2、3 为 0.10;S_max:阶段 1 为 180,阶段 2 为 F-seq 150、F-rep4 300、F-rep1 180、A-seq 150,F-cons 的阶段 3 为 150;复习比例 4 + 4、7 + 1;Z 的 30 步;m_R 0.05;匹配容差 0.05;98.75% 与 95% 区间;阳性对照界限 0.10;T1 下界 0.30;PN / T3 的范围;损伤评测集的规模(D1 DEV 400、D1 TEST 300、D2 DEV 700、D2 TEST 700);试跑上限 0.5 小时与显存判定线 0.80。
```

### 1.50 第 15 节“交 Review Gate 决定或确认的读法与风险”清单(修订第 1、3、4、5、7 项)

被替换的原句:

```text
**交 Review Gate 决定或确认的读法与风险**(正文各处已写明):

1. 第 0 节:E2 DEV 池取自来源文件 test 划分的行,这是对 v1 第 0 节“读取 TEST 数据”定义的补充;第 4.2 节 D1 DEV 的解码时机(甲)或(乙)(上表第 2 项)。
2. 第 4.2 节:v1b 的 TEST 文件在 E2 的第 10 步重新生成并按 SHA-256 核对,只用于排除。
3. 第 S 节:粗检 12 步与 τ_OS = 0.05 在阶段 2 的超调风险(F-seq 超调即 ST26,整个实验停止)。
4. 第 6.2、6.3 节:a_0 的读法(a_0 ≥ 0.50 时从第 3 步起每 3 步检查;a_0 ≥ 0.80 时训练 0 步、REACHED);第 10.2 节 F-cons 的读法。
5. 第 13 节:H = 12.5 小时时 ST11 的余量只有 0.088 小时。
```

替换后的条文:

```text
**撰写时交 Review Gate 决定或确认的读法与风险:裁决**(Review Gate 2026-12-06;第 17 节):

1. 第 0 节与第 4.2 节的 E2 DEV 池、D1 DEV 的解码时机:取消;D1 DEV 沿用 v1b 的 D1 DEV,D1 TEST 取第 125–199 行全部使用(修订第 4 项)。
2. 第 4.2 节 v1b 的 TEST 文件在第 10 步重新生成并按 SHA-256 核对:接受(修订第 7 项)。
3. 第 S 节阶段 2 的超调风险:阶段 2、3 改为从第 3 步起每 3 步检查,τ_OS = 0.10(修订第 1 项)。
4. 第 6.2、6.3 节 a_0 的读法:接受(修订第 1 项);第 10.2 节 F-cons:R 只报告,主比较为 Acq2 的差(修订第 3 项)。
5. 第 13 节 H:按修订第 5 项的规则为 11.0 小时。
```

### 1.51 第 17 节(在表末追加三行)(修订第 7、8 项)

被替换的原句:

```text
| e2(草案修订 1) | 修订提交的提交时间 | 修订提交(hash 见之后的报告) | S、0、2.4、4.2、6.2、6.3、8、9、10.2、11.2(ST12、ST20)、12、13、15 | 段 T 与 D1 DEV 的解码时机(两种做法都可执行);TEST 生成与评测的步号统一为第 10、11 步;Z 的条件 (ii) 改为候选分数逐值相等;检查间隔的超调余量;a_0 的读法与“起点已到达”;NOT_REACHED 的报告值与 F-cons 的读法;上限按 a_0 ≥ 0.50 重算(第 13 节的数字);第 4.2 节余量的算术(15 → 10);交 Review Gate 决定的事项 | 第 1 轮审查:code-reviewer 的 BLOCKER 1 条、MAJOR 5 条,data-auditor 的不一致 1 条(`reviews/commit-dc1cb9f95cdf/`) |
```

替换后的条文:

```text
| e2(草案修订 1) | 修订提交的提交时间 | 修订提交(hash 见之后的报告) | S、0、2.4、4.2、6.2、6.3、8、9、10.2、11.2(ST12、ST20)、12、13、15 | 段 T 与 D1 DEV 的解码时机(两种做法都可执行);TEST 生成与评测的步号统一为第 10、11 步;Z 的条件 (ii) 改为候选分数逐值相等;检查间隔的超调余量;a_0 的读法与“起点已到达”;NOT_REACHED 的报告值与 F-cons 的读法;上限按 a_0 ≥ 0.50 重算(第 13 节的数字);第 4.2 节余量的算术(15 → 10);交 Review Gate 决定的事项 | 第 1 轮审查:code-reviewer 的 BLOCKER 1 条、MAJOR 5 条,data-auditor 的不一致 1 条(`reviews/commit-dc1cb9f95cdf/`) |
| e2 | 2026-12-06 06:58:33 UTC(收到修订、冻结与实现消息的时间;Owner 批准日期 2026-12-06 JST) | 冻结提交(完整 hash 见 `PROTOCOL_FROZEN`) | 文件头;S、0、1、2.4、3、4.2、5.2、6.2、6.3、10.2、10.3、11.2(ST1、ST7、ST10、ST12、ST20)、12(段 T、段 1)、13、15、17;四个 JSON 的同步项 | Review Gate 的修订(唯一一次)第 1–6、8 项:阶段 2、3 的检查间隔与超调容差;步数上限;主比较族;损伤评测集(D1 DEV 沿用 v1b 的 D1 DEV,D1 TEST 为第 125–199 行全部使用);算力与 H = 11.0 小时;方向依据的出处;冻结状态字段。逐项被替换的原句与替换后的条文见 `reports/REVISION_CHANGES.md` | `tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md` A 部分(第 1、3、4 项的原因在 Task Order 本身,不是草案的错误) |
| e2 | 同上 | 同上 | 本节(只记录,不改条文) | 修订第 7 项的裁决:复习句每轮按种子重新打乱:接受;A-seq 不可比较时 A 的阶段 1 checkpoint 不做 TEST:接受;v1b 的 TEST 行在第 10 步重新生成 v1b 的两个 TEST 文件并核对 sha256 后确定:接受;D2 的规模 700:接受;Z 的检查步的措辞与其余登记的 MINOR(`reports/DEFERRED_MINORS.md`):不修。今后的做法:先审查暂存树,再提交 | `tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md` A 部分第 7 项 |
| e2 | 同上 | 同上 | 文件头、本节;四个 JSON 的 version、status、frozen | 冻结:协议状态 PROTOCOL_FROZEN(Owner 批准,发出消息即批准;条件:修订完成,且审查第 2 轮之后没有 BLOCKER);冻结提交下本文件与四个 JSON 的 sha256 写在 `PROTOCOL_FROZEN`;标签 `metrix-e2-frozen` 由 Owner 推送 | `tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md` B 部分 |
```

## 2. 四个 JSON(66 处;路径为 JSON 键路径)

### 2.1 `ARM_SPACE.json`: `version`

原值:`"e2-draft"`

新值:`"e2"`

### 2.2 `ARM_SPACE.json`: `status`

原值:`"AWAITING_REVIEW_GATE"`

新值:`"PROTOCOL_FROZEN"`

### 2.3 `ARM_SPACE.json`: `frozen`

原值:`null`

新值:`{"approved_by": "Owner", "approval_date_jst": "2026-12-06", "received_utc": "2026-12-06T06:58:33Z", "received_jst": "2026-12-06T15:58:33+09:00", "approval_record": "metrix/e2/tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md (issuing the message is the approval of the revision, the freeze and the implementation)", "review_gate": "the one revision, part A items 1-8 of the same record (protocol section 17; reports/REVISION_CHANGES.md)", "condition": "revision done and no BLOCKER after the review (code-reviewer and data-auditor, at most 2 rounds each; part B of the same record)", "freeze_record": "metrix/e2/PROTOCOL_FROZEN (full hash of the freeze commit; sha256 of the protocol and the four JSON files at that commit)", "tag": "metrix-e2-frozen, pointing to the freeze commit, pushed by the Owner"}`

### 2.4 `DATA_MANIFEST.json`: `version`

原值:`"e2-draft"`

新值:`"e2"`

### 2.5 `DATA_MANIFEST.json`: `status`

原值:`"AWAITING_REVIEW_GATE"`

新值:`"PROTOCOL_FROZEN"`

### 2.6 `DATA_MANIFEST.json`: `frozen`

原值:`null`

新值:`{"approved_by": "Owner", "approval_date_jst": "2026-12-06", "received_utc": "2026-12-06T06:58:33Z", "received_jst": "2026-12-06T15:58:33+09:00", "approval_record": "metrix/e2/tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md (issuing the message is the approval of the revision, the freeze and the implementation)", "review_gate": "the one revision, part A items 1-8 of the same record (protocol section 17; reports/REVISION_CHANGES.md)", "condition": "revision done and no BLOCKER after the review (code-reviewer and data-auditor, at most 2 rounds each; part B of the same record)", "freeze_record": "metrix/e2/PROTOCOL_FROZEN (full hash of the freeze commit; sha256 of the protocol and the four JSON files at that commit)", "tag": "metrix-e2-frozen, pointing to the freeze commit, pushed by the Owner"}`

### 2.7 `SPLIT_MANIFEST.json`: `version`

原值:`"e2-draft"`

新值:`"e2"`

### 2.8 `SPLIT_MANIFEST.json`: `status`

原值:`"AWAITING_REVIEW_GATE"`

新值:`"PROTOCOL_FROZEN"`

### 2.9 `SPLIT_MANIFEST.json`: `frozen`

原值:`null`

新值:`{"approved_by": "Owner", "approval_date_jst": "2026-12-06", "received_utc": "2026-12-06T06:58:33Z", "received_jst": "2026-12-06T15:58:33+09:00", "approval_record": "metrix/e2/tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md (issuing the message is the approval of the revision, the freeze and the implementation)", "review_gate": "the one revision, part A items 1-8 of the same record (protocol section 17; reports/REVISION_CHANGES.md)", "condition": "revision done and no BLOCKER after the review (code-reviewer and data-auditor, at most 2 rounds each; part B of the same record)", "freeze_record": "metrix/e2/PROTOCOL_FROZEN (full hash of the freeze commit; sha256 of the protocol and the four JSON files at that commit)", "tag": "metrix-e2-frozen, pointing to the freeze commit, pushed by the Owner"}`

### 2.10 `DAMAGE_MANIFEST.json`: `version`

原值:`"e2-draft"`

新值:`"e2"`

### 2.11 `DAMAGE_MANIFEST.json`: `status`

原值:`"AWAITING_REVIEW_GATE"`

新值:`"PROTOCOL_FROZEN"`

### 2.12 `DAMAGE_MANIFEST.json`: `frozen`

原值:`null`

新值:`{"approved_by": "Owner", "approval_date_jst": "2026-12-06", "received_utc": "2026-12-06T06:58:33Z", "received_jst": "2026-12-06T15:58:33+09:00", "approval_record": "metrix/e2/tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md (issuing the message is the approval of the revision, the freeze and the implementation)", "review_gate": "the one revision, part A items 1-8 of the same record (protocol section 17; reports/REVISION_CHANGES.md)", "condition": "revision done and no BLOCKER after the review (code-reviewer and data-auditor, at most 2 rounds each; part B of the same record)", "freeze_record": "metrix/e2/PROTOCOL_FROZEN (full hash of the freeze commit; sha256 of the protocol and the four JSON files at that commit)", "tag": "metrix-e2-frozen, pointing to the freeze commit, pushed by the Owner"}`

### 2.13 `ARM_SPACE.json`: `stages.F-stage1.S_max`

原值:`240`

新值:`180`

### 2.14 `ARM_SPACE.json`: `stages.F-seq.stage2.S_max`

原值:`240`

新值:`150`

### 2.15 `ARM_SPACE.json`: `stages.F-rep4.stage2.S_max`

原值:`360`

新值:`300`

### 2.16 `ARM_SPACE.json`: `stages.F-rep1.stage2.S_max`

原值:`240`

新值:`180`

### 2.17 `ARM_SPACE.json`: `stages.F-cons.stage3.S_max`

原值:`240`

新值:`150`

### 2.18 `ARM_SPACE.json`: `stages.A-stage1.S_max`

原值:`240`

新值:`180`

### 2.19 `ARM_SPACE.json`: `stages.A-seq.stage2.S_max`

原值:`240`

新值:`150`

### 2.20 `ARM_SPACE.json`: `acquisition_check.coarse_interval_steps`

原值:`12`

新值:`{"stage1": 12, "stage2": null, "stage3": null}`

### 2.21 `ARM_SPACE.json`: `acquisition_check.fine_threshold`

原值:`"1/2"`

新值:`"1/2 (stage 1 only)"`

### 2.22 `ARM_SPACE.json`: `acquisition_check.schedule`

原值:`"a0 >= 1/2: q in {3, 6, 9, ...} from the start; otherwise q in {12, 24, ...} until the first check with a >= 0.50 (q0), then q0 + 3, q0 + 6, ... until the stop, also if a falls back below 0.50"`

新值:`"stage 1: a0 >= 1/2: q in {3, 6, 9, ...} from the start; otherwise q in {12, 24, ...} until the first check with a >= 0.50 (q0), then q0 + 3, q0 + 6, ... until the stop, also if a falls back below 0.50; stages 2 and 3: q in {3, 6, 9, ...} from step 3 until the stop, no coarse check (revision item 1)"`

### 2.23 `ARM_SPACE.json`: `acquisition_check.overshoot_tolerance`

原值:`"1/20"`

新值:`{"stage1": "1/20", "stage2": "1/10", "stage3": "1/10"}`

### 2.24 `ARM_SPACE.json`: `acquisition_check.rule`

原值:`"s* = first check with a >= 0.80: save, full DEV evaluation, stop; NEVER: no such check up to S_max; OVERSHOOT: a(s*) - 0.80 > 0.05; otherwise REACHED (v1b 6.4 items 1-4, 9 with t = 0.80); a0 >= 4/5: the stage trains 0 steps, s* = 0, end = start checkpoint, REACHED (no training, the overshoot tolerance does not apply), no new save or full evaluation (protocol 6.3 item 5)"`

新值:`"s* = first check with a >= 0.80: save, full DEV evaluation, stop; NEVER: no such check up to S_max; OVERSHOOT: a(s*) - 0.80 > the stage's overshoot tolerance (stage 1: 0.05, a > 204/240; stages 2 and 3: 0.10, a > 216/240); otherwise REACHED (v1b 6.4 items 1-4, 9 with t = 0.80); a0 >= 4/5: the stage trains 0 steps, s* = 0, end = start checkpoint, REACHED (no training, the overshoot tolerance does not apply), no new save or full evaluation (protocol 6.3 item 5)"`

### 2.25 `ARM_SPACE.json`: `acquisition_check.a0`

原值:`"the target batch's check value at the start parameters, from existing records (no new scoring): stage 1 N's Acq1 in its segment-1 full DEV evaluation; stage 2 the Acq2 of the seed's stage-1 end-point check; stage 3 the Acq1 of the seed's F-seq end-point check (protocol 6.2)"`

新值:`"the target batch's check value at the start parameters, from existing records (no new scoring): stage 1 N's Acq1 in its segment-1 full DEV evaluation; stage 2 the Acq2 of the seed's stage-1 end-point check; stage 3 the Acq1 of the seed's F-seq end-point check (protocol 6.2); used for the stage-1 schedule (a0 >= 0.50) and, in every stage, for protocol 6.3 item 5 (a0 >= 0.80); accepted by the Review Gate 2026-12-06"`

### 2.26 `ARM_SPACE.json`: `metrics.primary_family.comparisons`

原值:`["F-rep4 - F-seq", "F-rep1 - F-seq", "F-cons - F-seq", "A-seq - F-seq"]`

新值:`[{"name": "F-rep4 - F-seq", "metric": "R (end-point Acq1)", "unit": "the 120 batch-1 facts"}, {"name": "F-rep1 - F-seq", "metric": "R (end-point Acq1)", "unit": "the 120 batch-1 facts"}, {"name": "A-seq - F-seq", "metric": "R (end-point Acq1)", "unit": "the 120 batch-1 facts"}, {"name": "F-cons - F-seq", "metric": "Acq2 (end-point Acq2)", "unit": "the 120 batch-2 facts"}]`

### 2.27 `ARM_SPACE.json`: `metrics.primary_family.metric`

原值:`"R"`

新值:`"a: R for F-rep4, F-rep1, A-seq; b: Acq2 for F-cons (revision item 3)"`

### 2.28 `ARM_SPACE.json`: `metrics.primary_family.unit`

原值:`"the 120 batch-1 facts, stratified (natural 60, random 60), paired, seed-average first, 10,000 replicates"`

新值:`"the 120 facts of the comparison's batch (batch 1 for R, batch 2 for Acq2), stratified (natural 60, random 60), paired, seed-average first, 10,000 replicates"`

### 2.29 `ARM_SPACE.json`: `metrics.primary_family.words`

原值:`{"superior": "lo > 0 and all three per-seed deltas > 0", "non-inferior": "not superior, lo > -m_R and all three per-seed deltas > -m_R", "inferior": "hi < -m_R and all three per-seed deltas < -m_R", "inconclusive": "otherwise"}`

新值:`{"direction": "larger is better (R for a, Acq2 for b)", "superior": "lo > 0 and all three per-seed deltas > 0", "non-inferior": "not superior, lo > -m_R and all three per-seed deltas > -m_R", "inferior": "hi < -m_R and all three per-seed deltas < -m_R", "inconclusive": "otherwise"}`

### 2.30 `ARM_SPACE.json`: `metrics.primary_family.status_words`

原值:`{"NOT_REACHED": "either arm not comparable: only the existing DEV values are reported (NOT_RUN seeds have none); TEST values NOT_PRODUCED (not comparable arms are not in the TEST list); no word", "MATCH_FAILED": "matching failed (metrics.matching): TEST values computed and reported; no word"}`

新值:`{"NOT_REACHED": "either arm not comparable (F-cons: also its stage 3 NEVER or OVERSHOOT): only the existing DEV values are reported (NOT_RUN seeds have none); TEST values NOT_PRODUCED (not comparable arms are not in the TEST list); no word", "MATCH_FAILED": "matching failed (metrics.matching; comparisons a only): TEST values computed and reported; no word"}`

### 2.31 `ARM_SPACE.json`: `metrics.primary_family.F-cons_reading`

原值:`"F-cons's end point is set by its stage-3 stopping rule: its DEV end Acq1 is in [0.80, 0.85] by construction (REACHED) or equals the F-seq end point (s* = 0); a positive R(F-cons) - R(F-seq) is mainly by construction; its information is the cost (stage-3 steps) and the batch-2 retention (F-cons Acq2 difference)"`

新值:`"<removed>"`

### 2.32 `ARM_SPACE.json`: `metrics.primary_family.F-cons_R`

原值:`"<absent>"`

新值:`{"report": "R(F-cons) and R(F-cons) - R(F-seq): seed-average and per-seed point estimates, 95% interval (batch-1 facts); report only, no word, not in the final status", "fixed_sentence": "F-cons 的终点由「Acq1 ≥ 0.80 即停」的规则决定，它的 R 高于 F-seq 不作为机制有效的证据；F-cons 的信息在 Acq2 的保持与代价。"}`

### 2.33 `ARM_SPACE.json`: `metrics.matching.F-cons`

原值:`"no matching; Acq2_TEST(F-cons) - Acq2_TEST(F-seq) is a secondary quantity with a 95% interval (batch-2 facts) and words by the same rule with m = 0.05 (marked secondary)"`

新值:`"no matching; Acq2_TEST(F-cons) - Acq2_TEST(F-seq) is comparison b of the primary family"`

### 2.34 `ARM_SPACE.json`: `stop_codes.ST1`

原值:`"a DEV leakage part over its limit (IMPLEMENTATION_FAIL) or a D1 DEV domain with fewer than 30 windows (BLOCKED) at step 1; no training"`

新值:`"a DEV leakage part over its limit at step 1 -> IMPLEMENTATION_FAIL; no training (the D1 DEV is the v1b D1 DEV, checked by its reference hash, ST12)"`

### 2.35 `ARM_SPACE.json`: `stop_codes.ST7`

原值:`"cumulative GPU time > H (pending; suggested 12.5 h)"`

新值:`"cumulative GPU time > H = 11.0 h"`

### 2.36 `ARM_SPACE.json`: `stop_codes.ST11`

原值:`"preflight estimate > 0.875 x H"`

新值:`"preflight estimate > 0.875 x H = 9.625 h"`

### 2.37 `ARM_SPACE.json`: `stop_codes.ST12`

原值:`"hash comparisons of protocol 11.2; general_dev.jsonl per protocol 4.2: option (a) the frozen reference, option (b) step 1 against the segment-T record, then results/step1_record.json"`

新值:`"hash comparisons of protocol 11.2; general_dev.jsonl against the v1b reference e8350160464963e684e0c58826d53250dec4de366a716d3111aa8ec5089ce281"`

### 2.38 `ARM_SPACE.json`: `stop_codes.ST20`

原值:`"segment T not passed (v1b ST20), also: E1 unequal; option (b): a redone trial's general_dev.jsonl sha256 differs from the first trial record; option (a): it differs from the frozen reference"`

新值:`"segment T not passed (v1b ST20), also: E1 unequal"`

### 2.39 `ARM_SPACE.json`: `segments.T`

原值:`"GPU trial, seed 909, not part of the formal run, not counted in H, limit 0.5 h, memory line 0.80 x total; F stage 1 12 steps (checks 6, 12; forced save + full DEV evaluation); E1 rerun; F-seq, F-rep4, F-rep1 stage 2 and Z 12 steps each from the reloaded stage-1 checkpoint; F-seq trial end forced save + full DEV evaluation; F-cons stage 3 12 steps; A stage 1 (forced save + full DEV evaluation) and A stage 2 12 steps each; RAG DEV evaluation; TEST code path on the reloaded F-seq trial end with DEV files; general_dev.jsonl per protocol 4.2 (option (b): first generated here, its sha256 recorded in gpu_trial/trial_record.json)"`

新值:`"GPU trial, seed 909, not part of the formal run, not counted in H, limit 0.5 h, memory line 0.80 x total; F stage 1 12 steps (checks 6, 12; forced save + full DEV evaluation); E1 rerun; F-seq, F-rep4, F-rep1 stage 2 and Z 12 steps each from the reloaded stage-1 checkpoint; F-seq trial end forced save + full DEV evaluation; F-cons stage 3 12 steps; A stage 1 (forced save + full DEV evaluation) and A stage 2 12 steps each; RAG DEV evaluation; TEST code path on the reloaded F-seq trial end with DEV files"`

### 2.40 `ARM_SPACE.json`: `compute.upper_counts`

原值:`{"G": 1, "load": 14, "reload": 39, "save": 21, "F": 4050, "A": 1440, "chk": 1809, "ev": 22, "rag_dev": 1, "test": 22, "rag_test": 1}`

新值:`{"G": 1, "load": 14, "reload": 39, "save": 21, "F": 2970, "A": 990, "chk": 1299, "ev": 22, "rag_dev": 1, "test": 22, "rag_test": 1}`

### 2.41 `ARM_SPACE.json`: `compute.upper_hours`

原值:`{"1": 0.321, "2": 1.288, "3": 1.239, "4": 1.79, "5": 1.239, "6": 1.239, "7": 2.53, "8": 0.0, "TEST": 1.204, "total": 10.85}`

新值:`{"1": 0.321, "2": 1.012, "3": 0.825, "4": 1.514, "5": 0.963, "6": 0.825, "7": 1.823, "8": 0.0, "TEST": 1.204, "total": 8.487}`

### 2.42 `ARM_SPACE.json`: `compute.expected_hours`

原值:`{"1": 0.321, "2": 0.424, "3": 0.264, "4": 0.555, "5": 0.305, "6": 0.494, "7": 0.508, "8": 0.0, "TEST": 1.204, "total": 4.075}`

新值:`{"1": 0.321, "2": 0.424, "3": 0.383, "4": 0.714, "5": 0.425, "6": 0.494, "7": 0.628, "8": 0.0, "TEST": 1.204, "total": 4.592}`

### 2.43 `ARM_SPACE.json`: `compute.expected_basis`

原值:`"SB1 step and check counts (protocol S, 13); F-rep1 assumed 63 steps, 12 checks; F-cons assumed 78 steps, 26 checks (a0 >= 0.50 as in SB1)"`

新值:`"SB1 steps (protocol S, 13) with the revised check rule: F stage 1 78 steps 17 checks; F-seq 54/18; F-rep4 126/42; A stage 1 60/11; A-seq 42/14; F-rep1 assumed 63 steps, 21 checks; F-cons assumed 78 steps, 26 checks"`

### 2.44 `ARM_SPACE.json`: `compute.script`

原值:`"metrix/e2/audit/e2_compute_estimate.py"`

新值:`"metrix/e2/audit/e2_compute_estimate_rev.py (the authoring estimate metrix/e2/audit/e2_compute_estimate.py is kept as the record of the draft)"`

### 2.45 `ARM_SPACE.json`: `compute.stdout`

原值:`"metrix/e2/audit/e2_compute_estimate_stdout.txt"`

新值:`"metrix/e2/audit/e2_compute_estimate_rev_stdout.txt"`

### 2.46 `ARM_SPACE.json`: `compute.upper_rule`

原值:`"every training run starts with a0 >= 0.50 (a check every 3 steps from step 3) and trains to S_max: S_max / 3 checks (80 for 240, 120 for 360); Z 30 steps, 3 checks"`

新值:`"every training run trains to S_max with a check every 3 steps from step 3 (stages 2 and 3 by protocol 6.2; stage 1 in the worst case a0 >= 0.50): S_max / 3 checks (180 -> 60, 150 -> 50, 300 -> 100); Z 30 steps, 3 checks"`

### 2.47 `ARM_SPACE.json`: `compute.H_rule`

原值:`"smallest multiple of 0.5 h with upper <= 0.875 x H: 10.850 / 0.875 = 12.400 -> 12.5 h"`

新值:`"smallest multiple of 0.5 h with upper <= 0.875 x H, also with t_chk = 1.15 x 15.93 s (revision item 5): 8.487 / 0.875 = 9.699 -> 10.0; with t_chk 18.32 s upper 9.348 h / 0.875 = 10.683 -> 11.0; H = 11.0 h (Owner limit 12 h)"`

### 2.48 `ARM_SPACE.json`: `compute.ST11_margin_hours_at_H_12_5`

原值:`0.088`

新值:`"<removed>"`

### 2.49 `ARM_SPACE.json`: `compute.ST11_margin_hours_at_H_11_0`

原值:`"<absent>"`

新值:`{"measured_t_chk": 1.138, "t_chk_x_1_15": 0.276}`

### 2.50 `ARM_SPACE.json`: `compute.t_chk_reaching_the_ST11_bound_seconds`

原值:`16.108`

新值:`19.088`

### 2.51 `ARM_SPACE.json`: `gpu.H_hours`

原值:`null`

新值:`11.0`

### 2.52 `ARM_SPACE.json`: `gpu.H_suggestion_hours`

原值:`12.5`

新值:`"<removed>"`

### 2.53 `ARM_SPACE.json`: `gpu.ST11_bound`

原值:`"0.875 x H"`

新值:`"0.875 x H = 9.625 h"`

### 2.54 `ARM_SPACE.json`: `gpu.H_approval`

原值:`"<absent>"`

新值:`"Owner, 2026-12-06 (H by the rule of revision item 5, not above 12 h), metrix/e2/tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md"`

### 2.55 `ARM_SPACE.json`: `pending`

原值:`{"H": "GPU cumulative time limit (suggested 12.5 h)", "general_dev_reference_hash": "protocol 4.2 option (a) or (b); draft written with (b): first generated in segment T, step 1 must reproduce it (ST12)"}`

新值:`{}`

### 2.56 `DATA_MANIFEST.json`: `files.general_dev.jsonl.content`

原值:`"D1 DEV windows (DAMAGE_MANIFEST.json d1.dev; 30 per domain)"`

新值:`"D1 DEV windows = the v1b D1 DEV (DAMAGE_MANIFEST.json d1.dev; 100 per domain, 400)"`

### 2.57 `DATA_MANIFEST.json`: `files.general_dev.jsonl.reference_canonical_sha256`

原值:`null`

新值:`"e8350160464963e684e0c58826d53250dec4de366a716d3111aa8ec5089ce281"`

### 2.58 `DATA_MANIFEST.json`: `files.general_dev.jsonl.pending`

原值:`"not computed in the authoring round: the E2 DEV pool rows are rows of the eval_sets.jsonl test split and were not decoded (protocol 0, 4.2, 15 item 2). Option (a): generated before the freeze with approval, its sha256 written here as the reference; segment T and step 1 compare with it (ST20, ST12). Option (b) (the draft): first generated in segment T, sha256 recorded in gpu_trial/trial_record.json (a redone trial must reproduce it, ST20); step 1 regenerates it and must reproduce it (ST12), writes it to results/step1_record.json, the reference from then on (ST12)"`

新值:`"<removed>"`

### 2.59 `DATA_MANIFEST.json`: `files.general_dev.jsonl.canonical_check`

原值:`"<absent>"`

新值:`"the canonical_sha256 of the generated file must equal reference_canonical_sha256 (ST12); the value is the v1b reference (metrix/e1-v1b/DAMAGE_MANIFEST.json d1.dev.authoring.canonical_sha256 at the v1b freeze commit); reproduced at the revision (metrix/e2/audit/e2_rev_d1dev_check_stdout.txt)"`

### 2.60 `SPLIT_MANIFEST.json`: `leakage_checks.L6_anchor_ngram.authoring_dev`

原值:`{"D2": 0, "D1": "computed at protocol 12 step 1"}`

新值:`{"D2": 0, "D1": 0, "D1_source": "revision check metrix/e2/audit/e2_rev_d1dev_check_stdout.txt (the v1b D1 DEV); recomputed at protocol 12 step 1"}`

### 2.61 `SPLIT_MANIFEST.json`: `leakage_checks.L8_fictional_strings_in_damage_sets.authoring_dev`

原值:`{"D2": 0, "D1": "computed at protocol 12 step 1"}`

新值:`{"D2": 0, "D1": 0, "D1_source": "revision check metrix/e2/audit/e2_rev_d1dev_check_stdout.txt (the 640 E2 strings on the v1b D1 DEV); recomputed at protocol 12 step 1"}`

### 2.62 `DAMAGE_MANIFEST.json`: `excluded_units.v1_and_v1b_dev`

原值:`"D1 DEV = all 100 dev rows per domain; D2 DEV = the 800 validation rows of metrix/e1-v1b d2_dev.jsonl (canonical sha256 f40c146a3da500f13797dcfedfb2932e8a5dc88a6b43cbd423bf8fb549a688be)"`

新值:`"D1 DEV = all 100 dev rows per domain: reused as the E2 D1 DEV (not excluded, not redrawn; DEV may be reused, TEST may not; revision item 4); D2 DEV = the 800 validation rows of metrix/e1-v1b d2_dev.jsonl (canonical sha256 f40c146a3da500f13797dcfedfb2932e8a5dc88a6b43cbd423bf8fb549a688be): excluded from the E2 D2 DEV"`

### 2.63 `DAMAGE_MANIFEST.json`: `d1.free_rows_per_domain`

原值:`{"dev": 0, "test": "75 (positions 125-199) if v1b TEST excluded no window; fewer if it did (checked at step 10)"}`

新值:`{"dev": "0 (the E2 D1 DEV reuses the v1b D1 DEV)", "test": "75 (positions 125-199); disjointness from the v1b TEST rows checked at step 10 (ST10)"}`

### 2.64 `DAMAGE_MANIFEST.json`: `d1.dev`

原值:`{"pool_positions": [165, 199], "pool_rows_per_domain": 35, "per_domain": 30, "rule": "per domain the test-split rows at positions 165-199 in file order; window as v1 (first at most 256 ids of the protocol tokenizer); exclude units triggering L8 (E2 strings), then L6, then windows whose ids equal those of a V1 DEV window; take the first 30 per domain; fewer than 30 -> ST1", "decoded": "at protocol 12 step 1 only (not in the authoring round)", "reference_canonical_sha256": null}`

新值:`{"rule": "the v1b D1 DEV, unchanged (the same rows, windows and reference hash; not redrawn; revision item 4): per domain all 100 rows with split == 'dev' in file order; window as v1; exclude units triggering L8 with the V1 strings, then L6 (v1 7.2); generated at protocol 12 step 1, its canonical sha256 must equal the reference (ST12); then the E2 L6 and L8 (the 640 E2 strings) DEV parts (ST1)", "per_domain": 100, "windows": 400, "reference_canonical_sha256": "e8350160464963e684e0c58826d53250dec4de366a716d3111aa8ec5089ce281", "reference_source": "metrix/e1-v1b/DAMAGE_MANIFEST.json d1.dev.authoring.canonical_sha256 at the v1b freeze commit cad9de8e594c400083cabffcd99830c94b81f486", "revision_check": {"script": "metrix/e2/audit/e2_rev_d1dev_check.py", "stdout": "metrix/e2/audit/e2_rev_d1dev_check_stdout.txt", "reproduced": true, "excluded": 0, "L8_E2_strings": 0, "L6": 0}}`

### 2.65 `DAMAGE_MANIFEST.json`: `d1.test`

原值:`{"pool_positions": [125, 164], "pool_rows_per_domain": 40, "per_domain": 30, "rule": "at step 10: regenerate the v1b general_test.jsonl (v1 7.2 rules, V1 strings, anchor, V1 DEV windows) and check its sha256 (ST10); check that no E2 DEV pool position is a v1b TEST row (ST10); then per domain the test-split rows at positions 125-164 in file order; exclude v1b TEST rows, units triggering L8 (E2 strings), then L6, then windows whose ids equal those of an E2 DEV, V1 DEV or v1b TEST window; take the first 30 per domain; fewer than 30 -> ST10"}`

新值:`{"pool_positions": [125, 199], "per_domain": 75, "windows": 300, "rule": "at step 10: regenerate the v1b general_test.jsonl (v1 7.2 rules, V1 strings, anchor, V1 DEV windows) and check its sha256 (ST10); check that no E2 D1 TEST position (125-199) is a v1b TEST row (ST10); then per domain all test-split rows at positions 125-199 in file order, window as v1, all used (no exclusion, no draw; revision item 4); the E2 L6 and L8 TEST parts (protocol 3; over the limit -> ST10); a domain with a number of windows other than 75 -> ST10"}`

### 2.66 `DAMAGE_MANIFEST.json`: `d1.scale_reason`

原值:`"only 75 never-used rows per domain remain; v1b had 100 per split; 30 + 30 with 10 (TEST pool) and 5 (DEV pool) rows of slack (protocol 4.2)"`

新值:`"D1 DEV reuses the v1b 400 windows (100 per domain); only 75 never-used test rows per domain remain, all used for D1 TEST (v1b had 100 per domain)"`

## 3. 第 1 轮审查之后的修正(2 处;第 2 轮审查之前;Owner 消息 B 部分第 3 项:只修 BLOCKER 与实质性 MAJOR)

由 `audit/e2_revision_r2_fix.py` 在改写的同时追加。两处都是修订第 3、4 项在 JSON 中的漏改,条文(协议)不变。

### 3.1 `DATA_MANIFEST.json`: `files.general_test.jsonl.content`

依据:code-reviewer 第 1 轮 MAJOR 第 1 条(`reviews/tree-237cdcf21fd8/code-reviewer_r1.md`);data-auditor 第 1 轮 D 项不一致 1(`reviews/tree-237cdcf21fd8/data-auditor_r1.md`);Executor 自查同一处

原值:`"D1 TEST windows (30 per domain)"`

新值:`"D1 TEST windows: per domain all test-split rows at positions 125-199, all used, 75 per domain, 300 (DAMAGE_MANIFEST.json d1.test; revision item 4)"`

### 3.2 `ARM_SPACE.json`: `reported_values.8.value`

依据:code-reviewer 第 1 轮 MAJOR 第 2 条(`reviews/tree-237cdcf21fd8/code-reviewer_r1.md`);data-auditor 第 1 轮 D 项不一致 2(`reviews/tree-237cdcf21fd8/data-auditor_r1.md`);Executor 自查同一处

原值:`"TEST: per-model per-fact Scores, per-window NLL, per-item letter scores; R, rho, primary family (deltas, 98.75% intervals, per-seed deltas, words), matching, F-cons Acq2 secondary, secondary damage, cost, interference, F-rep1 groups, RAG comparison with the fixed sentence, T1, T3, final status"`

新值:`"TEST: per-model per-fact Scores, per-window NLL, per-item letter scores; R, rho, primary family (a: F-rep4, F-rep1, A-seq - F-seq on R, batch-1 facts; b: F-cons - F-seq on Acq2, batch-2 facts; deltas, 98.75% intervals, per-seed deltas, words or statuses), matching (a only), F-cons R and R(F-cons) - R(F-seq) (report only, 95% interval) with the fixed sentence of protocol 10.2, secondary damage, cost, interference, F-rep1 groups, RAG comparison with the fixed sentence of protocol 10.8, T1, T3, final status"`

## 4. 停点 1 的裁决之后的补充修订(协议 10 处,JSON 19 处;Owner 消息 `tasks/E2_STOP1_RULING_OWNER_MESSAGE.md` A 部分)

出处:`tasks/E2_STOP1_RULING_OWNER_MESSAGE.md`(Review Gate 2026-12-06 的核对与两条裁决;Owner 于 2026-12-06 批准,发出消息即批准补充修订、冻结与实现)。由 `audit/e2_supplementary_revision.py` 在改写的同时追加。原句取自停点 1 时的文件(提交 `374fff9280f8d2bdf2770ec84aedd356809c34bc` 下的协议与四个 JSON,与提交 `06447e6e43bcdf9a84c380adb80a6c912bc68838`、审查过的树 `86368d6411847f83fd5581125509c2b7e74390c3` 下的相同);协议的每一处原句在该文件中恰好出现一次,JSON 的每一处原值逐项核对。A 部分第 1 项不改协议条文;第 2 项的理由与第 3 项的裁决写入第 17 节。第 3 部分标题中「Owner 消息 B 部分第 3 项」应为 B 部分第 1 项(code-reviewer 第 2 轮 RV-CR2-m1,停点 1 报告第 5.2 节已更正;第 3 部分原文不改)。

### 4.0 没有改动之处(说明)

- 协议第 15 节表后裁决第 1 条(「D1 TEST 取第 125–199 行全部使用(修订第 4 项)」)与第 17 节“e2”一行(「D1 TEST 为第 125–199 行全部使用」):记录修订第 4 项当时的裁决,不在 A 部分所列之内;第 17 节新增的“补充修订”一行写明本裁决取代修订第 4 项中 D1 TEST 的「全部使用、不排除」,这两处是当时的记录,不再适用。
- 协议文件头 Task ID 一行:记录修订(唯一一次)的任务出处,不是状态字段,不在 A 部分所列之内;冻结的批准原文(两个记录)写在“状态”一行与四个 JSON 的 `frozen`。
- `SPLIT_MANIFEST.json` 的 `leakage_checks.L6_anchor_ngram.rule`、`L8_fictional_strings_in_damage_sets.rule` 与 `timing`:不在 A 部分所列之内。它们写的是对 E2 的 `general_test.jsonl` 计数,补充修订之后该文件只含保留的窗口(第 4.2 节),与补充修订一致;`timing` 已写明 Executor 与 data-auditor 各自计算、两者须一致(ST10)。本文件只改了它的 `frozen`(状态字段)。
- `DAMAGE_MANIFEST.json` 的 `d1.test.pool_positions`([125, 199])与 `d1.free_rows_per_domain.test`(「75 (positions 125-199)…」):写的是可用的行(75 行),不是 D1 TEST 的窗口数,不变。
- 四个 JSON 的 `frozen.received_utc`、`frozen.received_jst`:前一记录的收到时间,不变;后一记录的收到时间写在 `frozen.approval_record`。
- 协议条文中 D1 TEST 以外的规则与全部数值(包括 L6、L8 的上限 0、D2 TEST 的规则、H 与算力估计):不变。

### 协议 `METRIX_E2_PROTOCOL.md`

### 4.1 文件头 状态(A 部分第 3 项(状态字段保持冻结所需的写法,冻结完成后即与事实相符))

被替换的原句:

```text
| 状态 | **PROTOCOL_FROZEN**(Owner 批准,2026-12-06 JST(发出消息即批准);收到批准的时间 2026-12-06 15:58:33 JST(06:58:33 UTC);原文 `tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md`。条件:A 部分的修订完成,且 B 部分的审查(code-reviewer 与 data-auditor 各最多 2 轮)之后没有 BLOCKER(同一记录 B 部分第 2、3 项)。冻结提交的完整 hash 与该提交下本文件、四个 JSON 的 sha256 写在同目录的 `PROTOCOL_FROZEN` 文件;标签 `metrix-e2-frozen` 指向冻结提交,由 Owner 推送) |
```

替换后的完整条文:

```text
| 状态 | **PROTOCOL_FROZEN**(Owner 批准,2026-12-06 JST(发出消息即批准):修订与冻结见 `tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md`(收到 2026-12-06 15:58:33 JST(06:58:33 UTC));停点 1 的裁决、补充修订与冻结见 `tasks/E2_STOP1_RULING_OWNER_MESSAGE.md`(收到 2026-12-06 16:45:42 JST(07:45:42 UTC))。条件:补充修订(后一记录 A 部分)完成,且其后的审查(data-auditor 与 code-reviewer 各 1 轮;结论有 BLOCKER 而它只是协议与 JSON 之间的同步遗漏、报告清单缺项、文字与数字不一致时,修正后由提出它的一方确认 1 轮并通过)之后没有 BLOCKER(后一记录 B 部分第 1–3 项);前一记录的条件(第 2 轮审查之后没有 BLOCKER)没有满足(停点 1,第 17 节)。冻结提交的完整 hash 与该提交下本文件、四个 JSON 的 sha256 写在同目录的 `PROTOCOL_FROZEN` 文件;标签 `metrix-e2-frozen` 指向冻结提交,由 Owner 推送) |
```

### 4.2 第 3 节表 L6 一行(A 部分第 2 项(第 3 节 L6 一行涉及 D1 TEST 之处))

被替换的原句:

```text
| L6 | 不变,比较对象为 E2 的 `general_dev.jsonl`、`general_test.jsonl`、`d2_dev.jsonl`、`d2_test.jsonl` | 0 | D2 DEV 0;D1 DEV 0(修订时,`audit/e2_rev_d1dev_check_stdout.txt`;第 12 节第 1 步重算) |
```

替换后的完整条文:

```text
| L6 | 不变,比较对象为 E2 的 `general_dev.jsonl`、`general_test.jsonl`、`d2_dev.jsonl`、`d2_test.jsonl`;D1 TEST:生成时在排除触发 L8 的窗口之后排除触发 L6 的窗口(第 4.2 节),TEST 计数在保留的窗口上计算,须为 0(Executor 与 data-auditor 各自计算,两者一致;否则 ST10) | 0 | D2 DEV 0;D1 DEV 0(修订时,`audit/e2_rev_d1dev_check_stdout.txt`;第 12 节第 1 步重算) |
```

### 4.3 第 3 节表 L8 一行(A 部分第 2 项(第 3 节 L8 一行涉及 D1 TEST 之处))

被替换的原句:

```text
| L8 | 以 E2 的 640 个字符串为对象(规则不变),比较对象为 E2 的四个损伤评测集 | 0 | D2 DEV 0;D1 DEV 0(修订时,640 个 E2 字符串,`audit/e2_rev_d1dev_check_stdout.txt`;第 12 节第 1 步重算) |
```

替换后的完整条文:

```text
| L8 | 以 E2 的 640 个字符串为对象(规则不变),比较对象为 E2 的四个损伤评测集;D1 TEST:生成时先排除触发 L8 的窗口(第 4.2 节),TEST 计数在保留的窗口上计算,须为 0(Executor 与 data-auditor 各自计算,两者一致;否则 ST10) | 0 | D2 DEV 0;D1 DEV 0(修订时,640 个 E2 字符串,`audit/e2_rev_d1dev_check_stdout.txt`;第 12 节第 1 步重算) |
```

### 4.4 第 4.2 节“需要排除的条目”一句(A 部分第 2 项(第 4.2 节「需要排除的条目」一句))

被替换的原句:

```text
需要排除的条目:D2 DEV 排除 v1(= v1b)DEV 用过的条目;D2 TEST 排除 Pilot、v1b 的 TEST 与 DEV 中出现过的全部条目;D1 TEST 只取从未用过的行(第 125–199 行,与 Pilot、v1b 的 TEST 与 DEV 都不相交,第 10 步核对)。
```

替换后的完整条文:

```text
需要排除的条目:D2 DEV 排除 v1(= v1b)DEV 用过的条目;D2 TEST 排除 Pilot、v1b 的 TEST 与 DEV 中出现过的全部条目;D1 TEST 只取从未用过的行(第 125–199 行,与 Pilot、v1b 的 TEST 与 DEV 都不相交,第 10 步核对),在这些行的窗口中依次排除触发 L8(640 个 E2 字符串)的窗口、触发 L6 的窗口,保留其余全部,不重抽、不补充(Owner 2026-12-06 停点 1 的裁决,`tasks/E2_STOP1_RULING_OWNER_MESSAGE.md` A 部分第 2 项)。
```

### 4.5 第 4.2 节表 D1 TEST 一行(A 部分第 2 项(第 4.2 节 D1 TEST 一行))

被替换的原句:

```text
| D1 TEST `general_test.jsonl` | 同上。`split == "test"` 每个领域 200 行:第 0–24 行为 Pilot TEST;v1b TEST 为第 25 行起保留的前 100 个窗口(没有排除时即第 25–124 行);第 125–199 行(每个领域 75 行)从未被任何 TEST 或 DEV 使用 | 第 10 步先按 v1 第 7.2 节的规则重新生成 v1b 的 `general_test.jsonl`(用 V1 字符串、锚文本与 V1 DEV 窗口),其 SHA-256 必须等于 `cbbc5b56…`(否则 ST10),得到 v1b TEST 用过的行;核对 E2 D1 TEST 的行(第 125–199 行)与这些行不相交(相交 → ST10)。然后每个领域,第 125–199 行按文件顺序**全部使用**,窗口同 v1,不排除、不抽取(Review Gate 2026-12-06,修订第 4 项);E2 的 L6、L8 的 TEST 部分按第 3 节计算(超限 → ST10) | 每个领域 75,共 300 |
```

替换后的完整条文:

```text
| D1 TEST `general_test.jsonl` | 同上。`split == "test"` 每个领域 200 行:第 0–24 行为 Pilot TEST;v1b TEST 为第 25 行起保留的前 100 个窗口(没有排除时即第 25–124 行);第 125–199 行(每个领域 75 行)从未被任何 TEST 或 DEV 使用 | 第 10 步先按 v1 第 7.2 节的规则重新生成 v1b 的 `general_test.jsonl`(用 V1 字符串、锚文本与 V1 DEV 窗口),其 SHA-256 必须等于 `cbbc5b56…`(否则 ST10),得到 v1b TEST 用过的行;核对 E2 D1 TEST 的行(第 125–199 行)与这些行不相交(相交 → ST10)。然后每个领域,第 125–199 行按文件顺序取窗口,窗口同 v1;依次排除触发 L8(640 个 E2 字符串)的窗口、触发 L6 的窗口,保留其余全部;不重抽、不补充(Owner 2026-12-06 停点 1 的裁决 A 部分第 2 项;取代修订第 4 项的「全部使用、不排除」)。记录每个领域的排除数与被排除行的位置(`results/st10_record.json`)。任一领域保留的窗口数 < 60 → ST10。保留的窗口上 E2 的 L6、L8 的 TEST 计数须为 0(第 3 节;Executor 与 data-auditor 各自计算,两者一致;不为 0 或不一致 → ST10)。D1 的各项数值在保留的窗口上按原公式(第 4.1 节)计算,报告中写明每个领域的窗口数 | 每个领域 60 至 75,共 240 至 300(保留的窗口;< 60 → ST10) |
```

### 4.6 第 4.2 节“规模”一段中 D1 TEST 一句(A 部分第 2 项(其余写「共 300」之处))

被替换的原句:

```text
D1 TEST 只剩每个领域 75 行没有用过,全部使用(每个领域 75,共 300;v1b 为 100)。
```

替换后的完整条文:

```text
D1 TEST 只剩每个领域 75 行没有用过,依次排除触发 L8、L6 的窗口后保留其余全部(每个领域 60 至 75,共 240 至 300;v1b 为 100;任一领域 < 60 → ST10)。
```

### 4.7 第 11.2 节 ST10(A 部分第 2 项(第 11.2 节 ST10 中「窗口数不是 75」))

被替换的原句:

```text
- ST10:范围为本协议第 3、4 节的 TEST 部分:L3a–L5、L6、L8 的 TEST 部分超限或两份计算不一致;D1 TEST 某个领域的窗口数不是 75,D2 TEST 不足 700;重新生成的 v1b TEST 文件的哈希不等于 v1b 的记录;E2 D1 TEST 的行(第 125–199 行)与 v1b TEST 用过的行相交。
```

替换后的完整条文:

```text
- ST10:范围为本协议第 3、4 节的 TEST 部分:L3a–L5、L6、L8 的 TEST 部分超限或两份计算不一致(D1 TEST 的 L6、L8 在保留的窗口上计算,须为 0);D1 TEST 某个领域保留的窗口数 < 60(第 4.2 节),D2 TEST 不足 700;重新生成的 v1b TEST 文件的哈希不等于 v1b 的记录;E2 D1 TEST 的行(第 125–199 行)与 v1b TEST 用过的行相交。
```

### 4.8 第 13 节“耗时常数”一条中 TEST 的 D1 窗口数(A 部分第 2 项(其余写「共 300」之处))

被替换的原句:

```text
TEST 的 D1 为 300 个窗口、D2 700 题。
```

替换后的完整条文:

```text
TEST 的 D1 为每个领域 60 至 75、共 240 至 300 个窗口(第 4.2 节),D2 700 题。
```

### 4.9 第 15 节表后一段“其余数值都已给出”一句中损伤评测集规模的分句(A 部分第 2 项(其余写「共 300」之处))

被替换的原句:

```text
损伤评测集的规模(D1 DEV 400、D1 TEST 300、D2 DEV 700、D2 TEST 700)
```

替换后的完整条文:

```text
损伤评测集的规模(D1 DEV 400、D1 TEST 每个领域 60 至 75、共 240 至 300(保留的窗口;< 60 → ST10)、D2 DEV 700、D2 TEST 700)
```

### 4.10 第 17 节表:在最后一行之后追加 4 行(原有各行不变)(A 部分第 2、3 项(理由与裁决写入第 17 节))

被替换的原句:

```text
| e2 | 同上 | 同上 | 文件头、本节;四个 JSON 的 version、status、frozen | 冻结:协议状态 PROTOCOL_FROZEN(Owner 批准,发出消息即批准;条件:修订完成,且审查第 2 轮之后没有 BLOCKER);冻结提交下本文件与四个 JSON 的 sha256 写在 `PROTOCOL_FROZEN`;标签 `metrix-e2-frozen` 由 Owner 推送 | `tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md` B 部分 |
```

替换后的完整条文:

```text
| e2 | 同上 | 同上 | 文件头、本节;四个 JSON 的 version、status、frozen | 冻结:协议状态 PROTOCOL_FROZEN(Owner 批准,发出消息即批准;条件:修订完成,且审查第 2 轮之后没有 BLOCKER);冻结提交下本文件与四个 JSON 的 sha256 写在 `PROTOCOL_FROZEN`;标签 `metrix-e2-frozen` 由 Owner 推送 | `tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md` B 部分 |
| e2(停点 1) | 2026-12-06 07:38:01 UTC 与 07:39:43 UTC(两个提交的提交时间) | `06447e6e43bcdf9a84c380adb80a6c912bc68838`(审查过的树 `86368d64…` 加第 2 轮审查记录)、`374fff9280f8d2bdf2770ec84aedd356809c34bc`(停点 1 报告);都不是冻结提交 | 本节(只记录,不改条文) | 停点 1:data-auditor 第 2 轮的结论为 BLOCK(`ARM_SPACE.json` 的 `reported_values[8]` 少列 TEST 上的 3 项:RAG 的 unread 准确率、RAG 每问检索到的 4 个库序号、N 的逐 fact CB),按前一记录 B 部分第 2 项不冻结、原样报告、停下(`reports/STOP_POINT_1_REPORT.md`)。上一行的冻结条件(审查第 2 轮之后没有 BLOCKER)没有满足;当时没有 `PROTOCOL_FROZEN`,没有标签,没有开始实现 | `tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md` B 部分第 2 项;`reviews/tree-86368d641184/data-auditor_r2.md` |
| e2(补充修订) | 2026-12-06 07:45:42 UTC(收到停点 1 裁决消息的时间;Owner 批准日期 2026-12-06 JST) | 冻结提交(完整 hash 见 `PROTOCOL_FROZEN`) | 文件头(状态);3(L6、L8);4.2;11.2(ST10);13;15;17;`ARM_SPACE.json`(`reported_values[7]`、`[8]`)、`DAMAGE_MANIFEST.json`(`d1.test`、`d1.scale_reason`)、`DATA_MANIFEST.json`(`files.general_test.jsonl.content`);四个 JSON 的 `frozen` | 停点 1 的裁决(Review Gate 2026-12-06;Owner 批准)。1. data-auditor 第 2 轮的 BLOCK:接受;`ARM_SPACE.json` 的 `reported_values[8]`(TEST)加入 N 在 TEST 上的逐 fact CB(T3 用)与 RAG 在 TEST 上的 Acq1、Acq2、unread 准确率、每问检索到的 4 个库序号、逐 fact Score,`reported_values[7]` 加入 TEST 显存前置核对(V1-I35)的结果;协议条文不改。2. D1 TEST 的排除规则(消除 code-reviewer 第 1、2 轮的 MAJOR):每个领域,第 125–199 行按文件顺序取窗口(窗口同 v1),依次排除触发 L8(640 个 E2 字符串)的窗口、触发 L6 的窗口,保留其余全部;不重抽、不补充;记录每个领域的排除数与被排除行的位置;任一领域保留的窗口数 < 60 → ST10;保留的窗口上 L6、L8 的 TEST 计数须为 0(Executor 与 data-auditor 各自计算,两者一致;不为 0 或不一致 → ST10);D1 的各项数值在保留的窗口上按原公式计算,报告中写明每个领域的窗口数。本条取代修订第 4 项中 D1 TEST 的「全部使用、不排除」(第 15 节表后裁决第 1 条与上面“e2”一行中的这几个字是当时的记录,不再适用)。理由:一个次要指标的评测集里有一个窗口命中,不应使主比较族没有结果;排除规则只读文本,在生成 TEST 时确定,不依赖任何模型输出;v1 第 7.2 节对 D1 原本就有同样的排除。这一条的原因在前一记录 A 部分第 4 项(Review Gate 写了「全部使用」,去掉了 v1 原有的排除规则),不是 Executor 的错误。逐项被替换的原句与替换后的条文见 `reports/REVISION_CHANGES.md` 第 4 部分 | `tasks/E2_STOP1_RULING_OWNER_MESSAGE.md` A 部分第 1、2 项 |
| e2 | 同上 | 同上 | 本节(只记录,不改条文) | Review Gate 对 RV-CR1-m13 的裁决:阶段 2 的停止值可到 0.90 而匹配容差为 0.05:接受该风险,不改数值;MATCH_FAILED 按协议原样处理(第 10.3 节)。停点 1 报告第 5 节登记的其余 19 条 MINOR 与 3 条参考项:不修(参考项 RV-DA2-o1 所指的 V1-I35 一项,由本裁决 A 部分第 1 项加入 `reported_values[7]`) | `tasks/E2_STOP1_RULING_OWNER_MESSAGE.md` A 部分第 3 项 |
| e2 | 同上 | 同上 | 文件头(状态)、本节;四个 JSON 的 `frozen` | 冻结:按停点 1 裁决消息 B 部分第 3 项,取代上面“冻结”一行的条件。条件:补充修订完成,且其后的审查(data-auditor 与 code-reviewer 各 1 轮;结论有 BLOCKER 而它只是协议与 JSON 之间的同步遗漏、报告清单缺项、文字与数字不一致时,修正后由提出它的一方确认 1 轮并通过)之后没有 BLOCKER。冻结提交下本文件与四个 JSON 的 sha256 写在 `PROTOCOL_FROZEN`(批准原文所在文件:前一记录与本记录);标签 `metrix-e2-frozen` 由 Owner 推送 | `tasks/E2_STOP1_RULING_OWNER_MESSAGE.md` B 部分 |
```

### JSON

### 4.11 `DATA_MANIFEST.json`: `frozen.approval_record`(A 部分第 3 项(状态字段保持冻结所需的写法,冻结完成后即与事实相符))

原值:`"metrix/e2/tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md (issuing the message is the approval of the revision, the freeze and the implementation)"`

新值:`"metrix/e2/tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md (received 2026-12-06T06:58:33Z; issuing the message is the approval of the revision, the freeze and the implementation) and metrix/e2/tasks/E2_STOP1_RULING_OWNER_MESSAGE.md (received 2026-12-06T07:45:42Z; issuing the message is the approval of the supplementary revision, the freeze and the implementation)"`

### 4.12 `DATA_MANIFEST.json`: `frozen.review_gate`(A 部分第 3 项(状态字段保持冻结所需的写法,冻结完成后即与事实相符))

原值:`"the one revision, part A items 1-8 of the same record (protocol section 17; reports/REVISION_CHANGES.md)"`

新值:`"the one revision, part A items 1-8 of the first record, and the stop-point-1 ruling with the supplementary revision, part A items 1-3 of the second record (protocol section 17; reports/REVISION_CHANGES.md parts 1-4)"`

### 4.13 `DATA_MANIFEST.json`: `frozen.condition`(A 部分第 3 项(状态字段保持冻结所需的写法,冻结完成后即与事实相符))

原值:`"revision done and no BLOCKER after the review (code-reviewer and data-auditor, at most 2 rounds each; part B of the same record)"`

新值:`"supplementary revision done and no BLOCKER after its review (data-auditor and code-reviewer, one round each; a BLOCKER that is only a protocol/JSON sync omission, a missing report-list item or a text/number mismatch is fixed and confirmed by one round of the reviewer that raised it; part B items 1-3 of the second record); the condition of the first record (no BLOCKER after review round 2) was not met (stop point 1, protocol section 17)"`

### 4.14 `SPLIT_MANIFEST.json`: `frozen.approval_record`(A 部分第 3 项(状态字段保持冻结所需的写法,冻结完成后即与事实相符))

原值:`"metrix/e2/tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md (issuing the message is the approval of the revision, the freeze and the implementation)"`

新值:`"metrix/e2/tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md (received 2026-12-06T06:58:33Z; issuing the message is the approval of the revision, the freeze and the implementation) and metrix/e2/tasks/E2_STOP1_RULING_OWNER_MESSAGE.md (received 2026-12-06T07:45:42Z; issuing the message is the approval of the supplementary revision, the freeze and the implementation)"`

### 4.15 `SPLIT_MANIFEST.json`: `frozen.review_gate`(A 部分第 3 项(状态字段保持冻结所需的写法,冻结完成后即与事实相符))

原值:`"the one revision, part A items 1-8 of the same record (protocol section 17; reports/REVISION_CHANGES.md)"`

新值:`"the one revision, part A items 1-8 of the first record, and the stop-point-1 ruling with the supplementary revision, part A items 1-3 of the second record (protocol section 17; reports/REVISION_CHANGES.md parts 1-4)"`

### 4.16 `SPLIT_MANIFEST.json`: `frozen.condition`(A 部分第 3 项(状态字段保持冻结所需的写法,冻结完成后即与事实相符))

原值:`"revision done and no BLOCKER after the review (code-reviewer and data-auditor, at most 2 rounds each; part B of the same record)"`

新值:`"supplementary revision done and no BLOCKER after its review (data-auditor and code-reviewer, one round each; a BLOCKER that is only a protocol/JSON sync omission, a missing report-list item or a text/number mismatch is fixed and confirmed by one round of the reviewer that raised it; part B items 1-3 of the second record); the condition of the first record (no BLOCKER after review round 2) was not met (stop point 1, protocol section 17)"`

### 4.17 `DAMAGE_MANIFEST.json`: `frozen.approval_record`(A 部分第 3 项(状态字段保持冻结所需的写法,冻结完成后即与事实相符))

原值:`"metrix/e2/tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md (issuing the message is the approval of the revision, the freeze and the implementation)"`

新值:`"metrix/e2/tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md (received 2026-12-06T06:58:33Z; issuing the message is the approval of the revision, the freeze and the implementation) and metrix/e2/tasks/E2_STOP1_RULING_OWNER_MESSAGE.md (received 2026-12-06T07:45:42Z; issuing the message is the approval of the supplementary revision, the freeze and the implementation)"`

### 4.18 `DAMAGE_MANIFEST.json`: `frozen.review_gate`(A 部分第 3 项(状态字段保持冻结所需的写法,冻结完成后即与事实相符))

原值:`"the one revision, part A items 1-8 of the same record (protocol section 17; reports/REVISION_CHANGES.md)"`

新值:`"the one revision, part A items 1-8 of the first record, and the stop-point-1 ruling with the supplementary revision, part A items 1-3 of the second record (protocol section 17; reports/REVISION_CHANGES.md parts 1-4)"`

### 4.19 `DAMAGE_MANIFEST.json`: `frozen.condition`(A 部分第 3 项(状态字段保持冻结所需的写法,冻结完成后即与事实相符))

原值:`"revision done and no BLOCKER after the review (code-reviewer and data-auditor, at most 2 rounds each; part B of the same record)"`

新值:`"supplementary revision done and no BLOCKER after its review (data-auditor and code-reviewer, one round each; a BLOCKER that is only a protocol/JSON sync omission, a missing report-list item or a text/number mismatch is fixed and confirmed by one round of the reviewer that raised it; part B items 1-3 of the second record); the condition of the first record (no BLOCKER after review round 2) was not met (stop point 1, protocol section 17)"`

### 4.20 `ARM_SPACE.json`: `frozen.approval_record`(A 部分第 3 项(状态字段保持冻结所需的写法,冻结完成后即与事实相符))

原值:`"metrix/e2/tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md (issuing the message is the approval of the revision, the freeze and the implementation)"`

新值:`"metrix/e2/tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md (received 2026-12-06T06:58:33Z; issuing the message is the approval of the revision, the freeze and the implementation) and metrix/e2/tasks/E2_STOP1_RULING_OWNER_MESSAGE.md (received 2026-12-06T07:45:42Z; issuing the message is the approval of the supplementary revision, the freeze and the implementation)"`

### 4.21 `ARM_SPACE.json`: `frozen.review_gate`(A 部分第 3 项(状态字段保持冻结所需的写法,冻结完成后即与事实相符))

原值:`"the one revision, part A items 1-8 of the same record (protocol section 17; reports/REVISION_CHANGES.md)"`

新值:`"the one revision, part A items 1-8 of the first record, and the stop-point-1 ruling with the supplementary revision, part A items 1-3 of the second record (protocol section 17; reports/REVISION_CHANGES.md parts 1-4)"`

### 4.22 `ARM_SPACE.json`: `frozen.condition`(A 部分第 3 项(状态字段保持冻结所需的写法,冻结完成后即与事实相符))

原值:`"revision done and no BLOCKER after the review (code-reviewer and data-auditor, at most 2 rounds each; part B of the same record)"`

新值:`"supplementary revision done and no BLOCKER after its review (data-auditor and code-reviewer, one round each; a BLOCKER that is only a protocol/JSON sync omission, a missing report-list item or a text/number mismatch is fixed and confirmed by one round of the reviewer that raised it; part B items 1-3 of the second record); the condition of the first record (no BLOCKER after review round 2) was not met (stop point 1, protocol section 17)"`

### 4.23 `ARM_SPACE.json`: `reported_values.7.value`(A 部分第 1 项(`reported_values[7]` 加入 TEST 显存前置核对(V1-I35)的结果);A 部分第 2 项(ARM_SPACE.json 中与 ST10 记录有关的字段))

原值:`"TEST generation: file sha256, v1b TEST regeneration sha256 check, D1/D2 TEST counts and exclusions, L3a-L5, L6, L8 TEST counts (Executor and data-auditor)"`

新值:`"TEST generation: file sha256, v1b TEST regeneration sha256 check, D1/D2 TEST counts and exclusions (D1 TEST per domain: windows kept, number excluded and the positions of the excluded rows, L8 then L6; fewer than 60 kept in a domain -> ST10), L3a-L5, L6, L8 TEST counts (Executor and data-auditor; D1 TEST on the kept windows, must be 0 and agree, else ST10); TEST memory pre-check (V1-I35) result"`

### 4.24 `ARM_SPACE.json`: `reported_values.8.value`(A 部分第 1 项(data-auditor 第 2 轮给出的写法:N 在 TEST 上的逐 fact CB;RAG 在 TEST 上的 Acq1、Acq2、unread 准确率、每问检索到的 4 个库序号、逐 fact Score);A 部分第 2 项(报告中写明每个领域的窗口数))

原值:`"TEST: per-model per-fact Scores, per-window NLL, per-item letter scores; R, rho, primary family (a: F-rep4, F-rep1, A-seq - F-seq on R, batch-1 facts; b: F-cons - F-seq on Acq2, batch-2 facts; deltas, 98.75% intervals, per-seed deltas, words or statuses), matching (a only), F-cons R and R(F-cons) - R(F-seq) (report only, 95% interval) with the fixed sentence of protocol 10.2, secondary damage, cost, interference, F-rep1 groups, RAG comparison with the fixed sentence of protocol 10.8, T1, T3, final status"`

新值:`"TEST: per-model per-fact Scores, per-window NLL, per-item letter scores; N also per-fact CB (T3); RAG on TEST: Acq1, Acq2, unread, per-question retrieved library indices, per-fact Score; D1 on the kept TEST windows with the number of windows per domain; R, rho, primary family (a: F-rep4, F-rep1, A-seq - F-seq on R, batch-1 facts; b: F-cons - F-seq on Acq2, batch-2 facts; deltas, 98.75% intervals, per-seed deltas, words or statuses), matching (a only), F-cons R and R(F-cons) - R(F-seq) (report only, 95% interval) with the fixed sentence of protocol 10.2, secondary damage, cost, interference, F-rep1 groups, RAG comparison with the fixed sentence of protocol 10.8, T1, T3, final status"`

### 4.25 `DAMAGE_MANIFEST.json`: `d1.test.per_domain`(A 部分第 2 项(DAMAGE_MANIFEST.json 的 d1.test:per_domain 的写法))

原值:`75`

新值:`"60 to 75 (the windows kept after the exclusions, out of the 75 rows at positions 125-199); fewer than 60 kept in a domain -> ST10"`

### 4.26 `DAMAGE_MANIFEST.json`: `d1.test.windows`(A 部分第 2 项(DAMAGE_MANIFEST.json 的 d1.test:windows 的写法))

原值:`300`

新值:`"240 to 300 (the kept windows of the four domains, 60 to 75 each; the number per domain is recorded in results/st10_record.json and stated in the report)"`

### 4.27 `DAMAGE_MANIFEST.json`: `d1.test.rule`(A 部分第 2 项(DAMAGE_MANIFEST.json 的 d1.test:rule 的写法))

原值:`"at step 10: regenerate the v1b general_test.jsonl (v1 7.2 rules, V1 strings, anchor, V1 DEV windows) and check its sha256 (ST10); check that no E2 D1 TEST position (125-199) is a v1b TEST row (ST10); then per domain all test-split rows at positions 125-199 in file order, window as v1, all used (no exclusion, no draw; revision item 4); the E2 L6 and L8 TEST parts (protocol 3; over the limit -> ST10); a domain with a number of windows other than 75 -> ST10"`

新值:`"at step 10: regenerate the v1b general_test.jsonl (v1 7.2 rules, V1 strings, anchor, V1 DEV windows) and check its sha256 (ST10); check that no E2 D1 TEST position (125-199) is a v1b TEST row (ST10); then per domain the test-split rows at positions 125-199 in file order, window as v1; exclude the windows triggering L8 (the 640 E2 strings), then the windows triggering L6; keep all the others (no redraw, no replacement; stop-point-1 ruling part A item 2, replacing the 'all used' of revision item 4); record per domain the number excluded and the positions of the excluded rows (results/st10_record.json); a domain with fewer than 60 kept windows -> ST10; the E2 L6 and L8 TEST counts on the kept windows must be 0, computed by the Executor and by data-auditor separately and equal (protocol 3; else ST10); D1 values on the kept windows by the unchanged formulas (protocol 4.1), the number of windows per domain stated in the report"`

### 4.28 `DAMAGE_MANIFEST.json`: `d1.scale_reason`(A 部分第 2 项(其余写「共 300」之处:原值写每个领域 75 行全部用于 D1 TEST,即共 300))

原值:`"D1 DEV reuses the v1b 400 windows (100 per domain); only 75 never-used test rows per domain remain, all used for D1 TEST (v1b had 100 per domain)"`

新值:`"D1 DEV reuses the v1b 400 windows (100 per domain); only 75 never-used test rows per domain remain; D1 TEST keeps their windows except those triggering L8 or L6 (60 to 75 per domain, 240 to 300 in all; fewer than 60 in a domain -> ST10; v1b had 100 per domain)"`

### 4.29 `DATA_MANIFEST.json`: `files.general_test.jsonl.content`(A 部分第 2 项(DATA_MANIFEST.json 中 general_test.jsonl 的 content))

原值:`"D1 TEST windows: per domain all test-split rows at positions 125-199, all used, 75 per domain, 300 (DAMAGE_MANIFEST.json d1.test; revision item 4)"`

新值:`"D1 TEST windows: per domain the test-split rows at positions 125-199 in file order, the windows triggering L8 (the 640 E2 strings) and then L6 excluded, all others kept; 60 to 75 per domain, 240 to 300 in all; fewer than 60 in a domain -> ST10 (DAMAGE_MANIFEST.json d1.test; stop-point-1 ruling part A item 2)"`

## 5. 补充修订之后的审查(data-auditor 第 3 轮)的 BLOCK 的修正(JSON 12 处,协议 1 处;Owner 消息 `tasks/E2_STOP1_RULING_OWNER_MESSAGE.md` B 部分第 2 项:报告清单缺项,修正后由提出它的一方确认 1 轮;不改变任何规则与数值)

审查记录:`reviews/tree-2cb3988e4968/data-auditor_r3.md`(结论 BLOCK:1. 缺两份实验记录一项;2. 11 项都没有写字段)。由 `audit/e2_b2_fix.py` 写入(stdout `audit/e2_b2_fix_stdout.txt`)。没有列出的条文与字段不变。

### 协议 `METRIX_E2_PROTOCOL.md`

### 5.1 第 17 节表:在最后一行(补充修订的“冻结”一行)之前插入 1 行(原有各行不变)

插入的行:

```
| e2 | 同上 | 同上 | 本节;`ARM_SPACE.json`(`reported_values`) | 补充修订之后的审查中 data-auditor 第 3 轮的结论为 BLOCK,两条都只是报告清单缺项(不改变任何规则与数值),按后一记录 B 部分第 2 项修正,由 data-auditor 确认 1 轮:1. `reported_values` 加入两份实验记录一项(第 14 节沿用 v1b 第 14 节「实验记录模板」「写两份」;第 12 节 TEST 的第 12 步),文件 `results/experiment_record_*.json`;2. `reported_values` 的每一项写明所在的字段(第 14 节沿用 v1b 第 14 节「逐项列出每个数值、所在的结果文件与字段」)。逐项的原值与新值见 `reports/REVISION_CHANGES.md` 第 5 部分 | `tasks/E2_STOP1_RULING_OWNER_MESSAGE.md` B 部分第 2 项;`reviews/tree-2cb3988e4968/data-auditor_r3.md` |
```

### JSON

### 5.2 `ARM_SPACE.json`: `reported_values.0.field`(新增键;第 2 条)

原值:(没有这个键)

新值:`"trial_record.json: parts, device, equality (E1, Z), decision; gpu_clock.json: whole file"`

### 5.3 `ARM_SPACE.json`: `reported_values.1.field`(新增键;第 2 条)

原值:(没有这个键)

新值:`"files, batches, leakage, d1_dev, device"`

### 5.4 `ARM_SPACE.json`: `reported_values.2.field`(新增键;第 2 条)

原值:(没有这个键)

新值:`"preflight"`

### 5.5 `ARM_SPACE.json`: `reported_values.3.field`(新增键;第 2 条)

原值:(没有这个键)

新值:`"summary, units, pn"`

### 5.6 `ARM_SPACE.json`: `reported_values.4.field`(新增键;第 2 条)

原值:(没有这个键)

新值:`"summary, retrieval, units"`

### 5.7 `ARM_SPACE.json`: `reported_values.5.field`(新增键;第 2 条)

原值:(没有这个键)

新值:`"start, checks, stop, evaluation, cost, draws, z"`

### 5.8 `ARM_SPACE.json`: `reported_values.6.field`(新增键;第 2 条)

原值:(没有这个键)

新值:`"statuses, not_run, equality, early_stop, dev_values, test_checkpoints"`

### 5.9 `ARM_SPACE.json`: `reported_values.7.field`(新增键;第 2 条)

原值:(没有这个键)

新值:`"files, v1b_regeneration, counts, exclusions, d1_test, test_load"`

### 5.10 `ARM_SPACE.json`: `reported_values.8.field`(新增键;第 2 条)

原值:(没有这个键)

新值:`"summaries, units, rag, d1_windows, values, comparisons, matching, f_cons_r, secondary, cost, interference, f_rep1_groups, rag_comparison, qualification, final"`

### 5.11 `ARM_SPACE.json`: `reported_values.9.field`(新增键;第 2 条)

原值:(没有这个键)

新值:`"whole file"`

### 5.12 `ARM_SPACE.json`: `reported_values.10.field`(新增键;第 2 条)

原值:(没有这个键)

新值:`"result"`

### 5.13 `ARM_SPACE.json`: `reported_values.11`(新增项,列表末尾;第 1 条)

原值:(没有这一项;列表为 11 项)

新值:`{"value": "experiment records (Pilot section 10 template; v1b protocol 14, kept by protocol 14), two: steps 1-9 (before TEST) and steps 10-12 (protocol 12 TEST step 12)", "file": "metrix/e2/results/experiment_record_*.json", "field": "template"}`
