# METRIX-E2B 协议、冻结、实现:停点 1 报告

**状态:停点 1(Owner 消息 D 部分)。协议没有写成、没有冻结,没有开始实现。** 两个停止条件各自成立:

1. **H = 12.5 小时 > 12 小时**(A 部分第 7 项:「> 12 小时则不冻结，停下报告（停点 1）」)。两种对「上限估算」的读法都是 12.5 小时(第 2 节)。
2. **本消息的改动与未改动的条文矛盾**(D 部分停点 1 第三种情形):A 部分第 1b 项「逐步检查只对目标批的 240 个问句打分」之后,s\*(第 2a 项:逐步区内第一次 a ≥ 0.80 的那一步)那次检查只有目标批的值;而未改动的 ST25(第 11.2 节)、Z 的条件 (ii)(第 8 节;第 6 项「判定内容不变」)与阶段 2、3 的 a_0(第 1c 项「照旧」)都要读**终点检查中非目标批**的值(第 3 节)。

- 消息原文:`metrix/e2b/tasks/E2B_THREE_IN_ONE_OWNER_MESSAGE.md`(证据提交 `78d2e9e`;收到时间 2026-12-07 11:09:11 UTC = 20:09:11 JST)。
- 运行环境:Claude Code 远程云容器(主机名 `vm`),仅 CPU;没有下载或加载模型权重,没有训练,没有生成或读取 TEST。只读了已提交的记录(SB1、SB2 为 SANDBOX,不是证据,只作为定数字的实测依据)。
- 分支 `metrix-e2`(收到时最新提交 `45a0c52976aaa5ebb85e4253b555c6af866fc104`,符合);只做普通推送,没有 force push,没有推送标签,没有经 PR。
- 没有改动 `metrix/e2/`、`metrix/e1-pilot/`、`metrix/e1-v1/`、`metrix/e1-v1b/`、`metrix/sandbox/` 下的已有文件与两个 agent 定义;新文件都在 `metrix/e2b/` 下。
- 没有调用审查:B 部分第 1 项审查的是「协议与四个 JSON 的暂存树」,两个停止条件在这棵树能写成之前就已成立(第 1 个条件决定第 13 节的数字,第 2 个条件决定第 6、8、11 节的条文)。本报告与脚本属于报告与证据,按 `metrix/CLAUDE.md` 第 11 节 c 款不送审。

## 1. 提交与文件

| 提交 | 内容 |
|---|---|
| `78d2e9e` | Owner 消息原文(证据提交) |
| 本报告所在的提交 | 本报告;`metrix/e2b/audit/` 下三个脚本及其完整 stdout |

A、B 部分的提交上限 4 个,已用 2 个。

| 脚本(`python -I -B <路径>`,在仓库根目录运行) | stdout | 内容 |
|---|---|---|
| `metrix/e2b/audit/e2b_compute_estimate.py` | `e2b_compute_estimate_stdout.txt` | 第 7 项:常数、上限(两种读法)、预期、H、各阶段的贡献、降步数上限的方案 |
| `metrix/e2b/audit/e2b_records_analysis.py` | `e2b_records_analysis_stdout.txt` | 第 4 项的数字逐一从记录重算;新规则在 SB2 与 E2 正式记录上的重放;第 5 项的输入 |
| `metrix/e2b/audit/e2b_position_inventory.py` | `e2b_position_inventory_stdout.txt` | 第 8 项:E2 冻结提交 `5d9cd85` 下协议与四个 JSON 中「检查间隔、转逐步门槛、超调、步数上限、检查耗时、估算计数」以及「读非目标批的检查值」出现的全部位置(原始 grep,偏多) |

## 2. 停止条件一:H > 12 小时(第 7 项)

**常数**(stdout 开头;依据:实测):粗检 t_coarse = SB2 76 次粗检的最大值 16.4323 秒;目标批检查 t_fine = SB2 152 次目标批检查的平均值 8.0780 秒(最大 15.0826 秒);其余取 E2 正式预检记录 `metrix/e2/results/preflight_record.json: preflight.measured_seconds`:G 482.5512、t_F 0.2105、t_A 0.3534、t_ev 113.0956、t_load 5.2623、t_save 18.7793、t_reload 20.1595;κ = 2.759685、TEST 1.26 × t_ev、RAG TEST 1.5 × κ × t_ev 与 E2 相同。公式为 E2 第 13 节的公式,把 n_chk·t_chk 拆成 n_coarse·t_coarse + n_fine·t_fine。

**上限的计数**(依据:推算)。第 7 项「每个阶段从转逐步的最早可能步到步数上限都逐步检查」有两种读法,结论相同:

- **U1(按字面)**:第 1c 项允许 T ≤ a_0,所以每个阶段最早从第 1 步起逐步检查:每次训练 S_max 次逐步检查、0 次粗检(这是最大的计数:第 6 步粗检后从第 7 步逐步为 16.43 + (S_max − 6) × 8.08 秒,更少)。
- **U2(按记录中的起点值)**:阶段 1 的 a_0 = N 的 Acq1 = 11/48 < 0.50,阶段 2 的 a_0 约 0.02 < 0.30,所以最早在第 6 步的粗检转入:1 次粗检 + (S_max − 6) 次逐步;阶段 3(F-cons)的 a_0 在 SB2 中为 0.6375 ≥ 0.30,从第 1 步起逐步。
- 两者共同:Z 每个种子 30 步、3 次粗检(第 6、12、18 步);保存、重载、完整评测、TEST 的计数与 E2 相同(n_load 14、n_reload 39、n_save 21、n_ev 22、n_test 22、n_rag_dev 1、n_rag_test 1)。

**预期值**(依据:SB2 的实测步数,按新规则重放;只供参考):每次训练在第一次粗检 a ≥ T 之后转逐步,到 SB2 的第一次 ≥ 0.80 为止(F 阶段 1 用 SB2 的三个种子 707、808、909 代表三个正式种子,其余阶段用 SB2 的单个运行 × 3;F-seq-707、A-seq-707 用 SB2 看到越过 0.80 的粗检步 48,真正的第一步 ≤ 48)。

stdout 原文(节选):

```
Upper bound U1: counts {"A": 840, "F": 2460, "G": 1, "coarse": 9, "ev": 22, "fine": 3210, "load": 14, "rag_dev": 1, "rag_test": 1, "reload": 39, "save": 21, "test": 22}
Upper bound U2: counts {"A": 840, "F": 2460, "G": 1, "coarse": 27, "ev": 22, "fine": 3102, "load": 14, "rag_dev": 1, "rag_test": 1, "reload": 39, "save": 21, "test": 22}
Expected:       counts {"A": 300, "F": 849, "G": 1, "coarse": 115, "ev": 22, "fine": 423, "load": 14, "rag_dev": 1, "rag_test": 1, "reload": 39, "save": 21, "test": 22}

segment (hours)                        upper U1   upper U2   expected
1 data, preflight, N, RAG                 0.254      0.254      0.254
2 F stage 1 x3 + Z x3                     1.283      1.256      0.485
3 F-seq x3                                0.956      0.929      0.298
4 F-rep4 x3                               1.923      1.896      0.416
5 F-rep1 x3                               1.163      1.136      0.346
6 F-cons x3                               0.817      0.817      0.210
7 A-seq x3 (A stage 1 + stage 2)          2.217      2.164      0.685
8 selection freeze record                 0.000      0.000      0.000
TEST (after the Owner's approval)         1.120      1.120      1.120
total (H counts all of these)             9.731      9.571      3.814
share of the checks in upper U1: 74.4%

H (item 7): smallest multiple of 0.5 h with upper <= 0.875 H, also with both check times x 1.15
  U1: upper 9.7314 h / 0.875 = 11.1216 -> 11.5; with checks x 1.15 upper 10.8180 h / 0.875 = 12.3635 -> 12.5; H = 12.5 h (Owner limit 12.0 h: EXCEEDED -> stop point 1)
  U2: upper 9.5713 h / 0.875 = 10.9386 -> 11.0; with checks x 1.15 upper 10.6338 h / 0.875 = 12.1529 -> 12.5; H = 12.5 h (Owner limit 12.0 h: EXCEEDED -> stop point 1)
  expected 3.8143 h (information; not used for H or ST11)
```

**各阶段对上限的贡献**(U1;3 个种子的训练步与逐步检查;依据:推算):

```
  F-stage1  S_max 160  1.105 h  (x1.15: 1.267 h)  one step of S_max (3 seeds, x1.15 checks) = 28.50 s
  A-stage1  S_max 160  1.124 h  (x1.15: 1.286 h)  one step of S_max (3 seeds, x1.15 checks) = 28.93 s
  F-seq     S_max 120  0.829 h  (x1.15: 0.950 h)  one step of S_max (3 seeds, x1.15 checks) = 28.50 s
  A-seq     S_max 120  0.843 h  (x1.15: 0.964 h)  one step of S_max (3 seeds, x1.15 checks) = 28.93 s
  F-rep1    S_max 150  1.036 h  (x1.15: 1.188 h)  one step of S_max (3 seeds, x1.15 checks) = 28.50 s
  F-rep4    S_max 260  1.796 h  (x1.15: 2.058 h)  one step of S_max (3 seeds, x1.15 checks) = 28.50 s
  F-cons    S_max 100  0.691 h  (x1.15: 0.792 h)  one step of S_max (3 seeds, x1.15 checks) = 28.50 s
  U1 with checks x 1.15 = 10.8180 h; for H <= 12.0 h it must be <= 0.875 x 12.0 = 10.5000 h: excess 1144.9 s
```

**把哪个步数上限降到多少可以回到 12 小时以内**(U1;H 的第二个条件是瓶颈;「下限」= 第 4 项的规则「上限 ≥ 记录中第一次 ≥ 0.80 的步数最大值的 2 倍」):

```
  stage 1 (F and A)      160 -> 140 (-20)  floor 156  BELOW the floor  -> upper 9.4528 h, x1.15 10.4990 h, H 12.0 h
  F-seq                  120 ->  79 (-41)  floor 108  BELOW the floor  -> upper 9.4482 h, x1.15 10.4934 h, H 12.0 h
  F-rep4                 260 -> 219 (-41)  floor 252  BELOW the floor  -> upper 9.4482 h, x1.15 10.4934 h, H 12.0 h
  F-rep1                 150 -> 109 (-41)  floor 110  BELOW the floor  -> upper 9.4482 h, x1.15 10.4934 h, H 12.0 h
  F-cons                 100 ->  59 (-41)  floor  24  above the floor  -> upper 9.4482 h, x1.15 10.4934 h, H 12.0 h
  A-seq                  120 ->  80 (-40)  floor  96  BELOW the floor  -> upper 9.4504 h, x1.15 10.4966 h, H 12.0 h
  all S_max at the floor 2 x largest first step    {"F-stage1": 156, "A-stage1": 156, "F-seq": 108, "A-seq": 96, "F-rep1": 110, "F-rep4": 252, "F-cons": 24} -> upper 8.5677 h, x1.15 9.4847 h, H 11.0 h
  F-rep1 110 and F-cons 60                         ... -> upper 9.1789 h, x1.15 10.1847 h, H 12.0 h
  F-cons 50                                        ... -> upper 9.3861 h, x1.15 10.4222 h, H 12.0 h
```

- 只降一个上限而不低于「2 倍」下限的,只有 **F-cons**:100 → 59(不含第 3 节的提议)或 100 → **52**(含第 3 节提议 P1 的 21 次非目标批打分;stdout 最后一段:`F-cons alone F-rep1 150, F-cons 52 (floor 24) -> ... H 12.0 h`)。
- 两个一起降:F-rep1 150 → 110(下限)且 F-cons 100 → 92(含 P1;不含 P1 为 F-cons ≤ 99)。
- 全部降到下限:H = 11.0 小时。
- F-cons 的上限对 SB2 的实测(12 步)仍是 4.3 倍以上;但 SB2 只有一个 F-cons 运行(种子 707),第 12 节第 1 条的依据只有这一个样本。

其余数字(依据:推算):段 T 按 E2 的试跑内容 0.363 小时;若试跑的 7 个带检查的部分各在第 7–11 步强制做逐步检查(第 5 节 d)为 0.442 小时(常数)或 0.379 小时(E2 试跑实测 0.301 小时 + 35 × 8.08 秒),都在 0.5 小时之内。磁盘:checkpoint 个数不变(25 个 × 6.88 GB = 172.0 GB),建议 ≥ 250 GB(与 E2 相同)。

## 3. 停止条件二:逐步检查只打目标批,与读非目标批终点值的未改动条文矛盾

### 3.1 矛盾所在(E2 冻结提交 `5d9cd85` 下的行号;`e2b_position_inventory_stdout.txt` 的 non_target 一类)

第 2a 项:s\* = 逐步区内第一次 a ≥ 0.80 的那一步;第 2b 项:粗检中 a ≥ 0.80 为 COARSE_JUMP(NOT_REACHED)。所以**每个 REACHED 的阶段都在一次逐步检查处停止**(或第 1c 项的 a_0 ≥ 0.80 训练 0 步)。按第 1b 项,这次检查只对目标批的 240 问打分,没有非目标批的值。下列条文要读这个值:

| 位置 | 条文(原文) | 本消息对它的规定 | 需要的值(新规则下没有) |
|---|---|---|---|
| 第 11.2 节 ST25(L324);`ARM_SPACE.json: stop_codes.ST25` | 「F-seq 三个种子平均的 DEV 遗忘量 `(1/3) Σ_s [Acq1(F 阶段 1 终点检查) − Acq1(F-seq 终点检查)]` < 0.10(两项都是检查值,精确有理数)」 | 未列入改动(第 5 项写明「不因此改规则」) | F-seq 的终点检查是阶段 2 的逐步检查,目标批为批 2:**没有 Acq1** |
| 第 8 节 Z 的条件 (ii)(L237);`ARM_SPACE.json: references.Z.conditions[1]` | 「三次检查中,批 1 的 240 个 DEV 问句(Acq1)每题 4 个候选的分数…与阶段 1 终点检查的对应分数逐值相等…,批 2 的 240 问同样」 | 第 6 项:检查步改为第 6、12、18 步,「判定内容不变」 | F 阶段 1 的终点检查目标批为批 1:**没有批 2 的 240 问的分数** |
| 第 6.2 节 a_0(L200);`ARM_SPACE.json: acquisition_check.a0` | 「阶段 2 为同一种子阶段 1 终点检查的 Acq2;阶段 3 为同一种子 F-seq 终点检查的 Acq1」 | 第 6.2 节整节替换;第 1c 项「a0 ≥ 0.80 则训练 0 步（照旧）；T ≤ a0 < 0.80 则从第 1 步起逐步检查」,没有给 a_0 新的来源 | 同上两行:阶段 2 的起点没有 Acq2,阶段 3 的起点没有 Acq1 |
| 第 6.1 节(L191);`ARM_SPACE.json: acquisition_check.content` | 「每次检查对 480 个 learned DEV 问句打分一次,同时得到 Acq1 与 Acq2」 | 未列入改动 | 与第 1b 项直接冲突(逐步检查只有 240 问) |
| 第 12 节开头(L341);第 14 节(L385);`ARM_SPACE.json: reported_values[5]` | 每次检查记录「Acq1、Acq2 与 240 条 learned fact 的 Score」 | 未列入改动 | 逐步检查只有一批的值与 120 条 fact 的 Score |

后两行只要改写记录与定义的措辞即可同步(不改变规则);前三行决定 ST25、ST24 与阶段 2、3 的起点,**不能由 Executor 自行补出**:用什么值、在哪一步、用哪条打分路径,都会改变停止码的含义。

### 3.2 一个与此相连的数值问题(依据:实测,SB2)

同一参数、同一批问句,只因打分时成批的方式不同(目标批放在 480 问句中按 `dev_qa` 顺序与另一批交错成批,对比只打目标批),分数就不逐位相等。E2 的打分代码(`metrix/e2/src/metrix_e2/evaluate.py: _chunks`、`sequence_logprobs`)把全部候选输入按顺序切成固定大小的批、每批右侧补齐到批内最长,所以批的组成与补齐长度随问句集合而变。SB2 在转逐步的那一步做了这一比较(`e2b_records_analysis_stdout.txt`):

```
      F-stage1-707   step  60  judgments differ 0/240  max|diff| 0.000171
      F-seq-707      step  48  judgments differ 0/240  max|diff| 0.000162
      F-cons-707     step   6  judgments differ 0/240  max|diff| 0.000159
      F-rep4-707     step  66  judgments differ 0/240  max|diff| 0.000118
      F-rep1-707     step  54  judgments differ 0/240  max|diff| 0.000133
      F-stage1-808   step  66  judgments differ 0/240  max|diff| 0.000131
      A-stage1-707   step  48  judgments differ 0/240  max|diff| 7.4e-05
      A-seq-707      step  48  judgments differ 0/240  max|diff| 3.98e-05
      F-stage1-909   step  60  judgments differ 0/240  max|diff| 0.00014
    -> the same parameters scored in a different grouping gave a non-zero difference in 9 of 9 runs
```

判定 0 / 240 不同(背景中的数),但 Z 的条件 (ii) 要求分数 `==`。若 Z 的检查(480 问句)与 F 阶段 1 终点的分数来自不同的成批方式,ST24(IMPLEMENTATION_FAIL)在 9 / 9 的情形下都会被触发;C 部分第 4 项 (3)「逐步检查…判定与分数等于同一步对 480 问句打分中目标批的那部分」也只有在成批方式相同时才能逐位成立。

### 3.3 提议(供 Review Gate 裁决;没有写入任何协议文件)

**P1(推荐;不改任何停止码与起点的含义)**:

> 第 6.1 节(与第 1b 项同步):粗检对 480 个 learned DEV 问句打分一次,得到 Acq1 与 Acq2;逐步检查只对目标批的 240 个问句打分,得到 a。**s\* 的逐步检查之后,在同一参数上对非目标批的 240 个问句打分一次**(`model.eval()`、`no_grad`、FP32,不改变参数、梯度、优化器状态与任何随机流;不参与任何判定),与 s\* 的目标批合成该阶段的**终点检查**(480 问句,Acq1、Acq2 与 240 条 learned fact 的 Score 都有)。COARSE_JUMP 的那次粗检本身就有两批。**打分时两批各自成组**:批 1 的问句与批 2 的问句分别按 `dev_qa.jsonl` 的顺序成批(粗检 = 批 1 一组 + 批 2 一组),因此同一参数下,粗检中某批的部分、该批的逐步检查与终点检查中该批的打分是同一计算。
>
> a_0、ST25、Z 的条件 (ii) 与第 12、14 节的记录读终点检查,文字不变(第 12、14 节与 `reported_values[5]` 改为「每次检查的阶段、步数、所打的批及其值与 Score」)。

代价(依据:推算;`e2b_compute_estimate_stdout.txt` 最后一段):每个阶段一次 240 问的打分,21 次 × 8.08 秒;上限 + 0.047 小时(U1 9.7786 小时,× 1.15 时 10.8722 小时),H 仍为 12.5 小时,需与第 2 节的降上限一起裁决(F-cons 单独降到 52,或 F-rep1 110 且 F-cons 92)。SB2 在 3 个运行的 0.80 处做过同样的非目标批打分(`check_other`,平均 7.86 秒,最大 7.93 秒),显存峰值 32.07 GB(reserved)。

**P2(不推荐)**:a_0、ST25、Z (ii) 改读 s\* 的完整 DEV 评测中的 Acq1、Acq2 与分数(不另打分)。这要改 ST25 的「两项都是检查值」与第 6.3 节第 6 条「完整评测…只报告」;完整评测对 640 问(含 unread)成批,与 Z 的检查成批方式不同,Z (ii) 的 `==` 会遇到第 3.2 节的问题,除非完整评测的 QA 部分也按批成组。

## 4. 第 4 项的数字:逐一从记录核对(依据:实测记录;`e2b_records_analysis_stdout.txt`)

全部与本消息相符,没有不符之处:

| 本消息的数 | 记录中的值 | 出处 |
|---|---|---|
| 阶段 1 的 6 步跳幅最大 0.19(0.408 → 0.596) | 0.1875 = 45/240(SB2 F-stage1-707 第 30 → 36 步,0.4083 → 0.5958);0.50 + 0.1875 = 0.6875 < 0.80 | `sb2_result.json` |
| 阶段 2 的 6 步跳幅最大 0.31(A-seq 0.171 → 0.483) | 0.3125 = 75/240(SB2 A-seq-707 第 24 → 30 步,0.1708 → 0.4833);0.30 + 0.3125 = 0.6125 < 0.80 | `sb2_result.json` |
| 实测停止值 ≤ 0.821 | SB2 逐步检查下第一次 ≥ 0.80 的 7 个值 0.8000–0.8208 | `sb2_result.json` |
| Δ1 最大 0.054 | 13/240 = 0.0542(n 143;第 95 百分位 0.0292);Δ3 最大 19/240 = 0.0792(n 125) | `sb2_result.json` |
| 阶段 1 的 78 | 最大 78(SB1 F,v1b 数据);其余 SB1 A 60、E2 正式 F-stage1-101 66、F-stage1-202 69、SB2 F 75 / 67 / 65、A 52(共 8 个运行;SB1 的 F-replay 阶段 1 与 F-seq 阶段 1 是同一次训练,检查值相同,只计一次) | `sb1_result.json`、`metrix/e2/results/runs/`、`sb2_result.json` |
| F-seq 54 | SB1 54(v1b 数据);SB2 48(粗检越过,真正的第一步 ≤ 48) | 同上 |
| A-seq 48 | SB2 48(粗检越过);SB1 42 | 同上 |
| F-rep1 55 | SB2 55 | `sb2_result.json` |
| F-rep4 126 | SB1 F-replay(4 + 4)126;SB2 69 | 同上 |
| F-cons 12 | SB2 12 | `sb2_result.json` |
| 上限 ≥ 2 倍 | 160 ≥ 156、120 ≥ 108、120 ≥ 96、150 ≥ 110、260 ≥ 252、100 ≥ 24,都满足 | — |

说明:SB1 在 a ≥ 0.50 之后每 6 步检查,E2 正式运行每 3 步检查,它们的「第一次 ≥ 0.80」是第一次**检查**到的步,真正的第一步可能更早。

**新规则在记录上的重放**(C 部分第 4 项 (5)(6) 的预演;未测到的逐步区步按 < 0.80 处理,其相邻实测值都低于 0.80):SB2 的 7 个逐步运行,新规则的 s\* 与停止值都等于 SB2 记录的值;F-seq-707 在第 6 次粗检(第 36 步,0.5208)转入逐步,A-seq-707 在第 5 次粗检(第 30 步,0.4833)转入逐步,两者真正的第一步不在记录中(≤ 48)。E2 正式运行:F-stage1-101 在第 30 或 36 步的粗检转入(第 30 步没有记录),s\* ∈ {64, 65, 66};F-stage1-202 在第 42 或 48 步的粗检转入(第 42 步没有记录),s\* ∈ {67, 68, 69},停止值在 [0.80, 0.8708] 内,状态 REACHED(不再有超调上限)。

## 5. 第 5 项:「即停」规则的触发概率(依据:实测记录;估计方法:0 次触发时单侧 95% 上界 1 − 0.05^(1/n);要得到 ≤ 5% 的上界需要 n ≥ 59)

| 停止码 | 触发需要的条件(新规则) | 实测中最接近的值与样本数 | 估计 |
|---|---|---|---|
| ST23(F 阶段 1 某种子不是 REACHED) | (a) COARSE_JUMP:粗检区内(a_0 与此前各粗检 < 0.50)一次 6 步上升 ≥ 73/240 = 0.304;(b) NEVER:160 步内没有 a ≥ 0.80 | (a) 阶段 1 从 < 0.50 起的 6 步上升最大 0.1875(SB2 4 个运行共 20 个间隔);补充:12 步上升(两个 6 步之和)最大 0.1958(E2 F-stage1-101 第 24 → 36 步);(b) 第一次 ≥ 0.80 的步数最大 78(8 个运行,F 6 个) | 样本 n 个(F 阶段 1:6 个运行),0 次触发,不能给出 ≤ 5% 的上界(n = 6 时 0.39)。触发所需的量:(a) 为实测最大值的 1.62 倍;(b) 为 2.05 倍 |
| ST24(Z 的条件不满足) | 任一参数张量不等,或三次检查中任一候选分数不 `==`(没有容差) | 同一打分路径:E2 正式 Z-101 3 次检查 × 480 问,最大差 0.0;E2 试跑 Z 2 次检查 480 问,0 不等;v1b G0.8 3 个 checkpoint 最大差 0.0。**不同成批方式:9 / 9 个运行不为 0**(最大 1.71e-4;第 3.2 节) | 同一路径:样本 8 次比较,0 次触发,不能给出上界(门槛为 0,倍数不适用)。按第 1b 项字面实现且成批方式不同:实测 9 / 9 触发 → 需要第 3.3 节的裁决 |
| ST25(F-seq 三种子平均遗忘量 < 0.10) | 平均 [Acq1(F 阶段 1 终点检查) − Acq1(F-seq 终点检查)] < 0.10 | F-seq:SB1 0.2167(v1b 数据,第 54 步)、SB2 0.1750(第 48 步的粗检;新规则的 s\* 在 37–48 之间),n = 2;补充(A-seq,不属 ST25):SB1 0.2458、SB2 0.4125 | 样本 2 个,0 次触发,不能给出上界(n = 2 时 0.78)。触发需要平均遗忘量低于实测最小值 0.1750 的 0.57 倍。另:新规则下 F-seq 终点检查没有 Acq1(第 3 节),此式目前无法计算 |
| ST26(F-seq 不可比较) | (a) COARSE_JUMP:阶段 2 粗检区内(< 0.30)一次 6 步上升 ≥ 121/240 = 0.504;(b) NEVER:120 步内没有 Acq2 ≥ 0.80 | (a) 阶段 2 从 < 0.30 起的 6 步上升最大 0.3125(SB2 A-seq-707;SB2 4 个阶段 2 运行共 20 个间隔),F-seq 自己最大 0.2542;补充:SB1 的 12 步上升(两个 6 步之和的上界)F-seq 0.4542、A-seq **0.5125**(v1b 数据,第 24 → 36 步,0.2208 → 0.7333;按 6 步粗检它可能分成两次上升,也可能大半落在一次之内,记录中无法区分);(b) 第一次 ≥ 0.80 的步数最大 54(n = 2) | 样本 2 个(F-seq),0 次触发,不能给出上界。触发所需的量:(a) 为实测 6 步最大值的 1.61 倍(F-seq 自己的 1.98 倍);(b) 为 2.22 倍 |

规则不因此改(第 5 项);数字只供 Review Gate 知情。

## 6. 需要 Review Gate 一并确认的读法(不是停止原因;写协议时要定)

- a. **S_max 不是 6 的倍数**(160、260、100):粗检区内最后一次粗检在第 156、258、96 步,E2 第 5.2 节「训练到 S_max 时该步总是检查步」在粗检区内不再成立。读法:训练到 S_max 为止;到 S_max 为止的检查都没有 a ≥ 0.80 → NEVER;不在 S_max 处另加检查(另一种读法:在 S_max 处补一次粗检)。对 H 没有影响(上限按逐步检查到 S_max)。
- b. **COARSE_JUMP 的「后果与原 OVERSHOOT 相同」**读作包括原第 6.3 节第 3 条的做法:照常保存 checkpoint、做完整 DEV 评测并记录,不参与比较(E2 的 F-stage1-202 即如此;checkpoint 个数与磁盘建议不变)。
- c. **Z**:仍为 30 步(learning rate 0),检查在第 6、12、18 步(480 问句);E2 的第 30 步检查取消;条件 (i) 仍在第 30 步之后,条件 (ii) 在这三次检查上。
- d. **段 T 与 E1**(第 6 项「覆盖逐步检查」;`metrix/CLAUDE.md` 第 12 节第 3 条):试跑中各个带检查的 12 步部分在第 6、12 步粗检,并在第 7–11 步强制做目标批的逐步检查(不论 a),使 E1(第一次带两种检查、第二次不检查)覆盖逐步检查,并实测每种做法、每个阶段的逐步检查的显存与秒数;估计见第 2 节末段。
- e. **预检**:F、A 各分别实测一次粗检与一次逐步检查(第 7 项「预检须分别实测两种检查的耗时」);ST11 的估算用两者各自的实测值(F 与 A 取大)。
- f. **上限的读法**:U1(按字面,从第 1 步起逐步)与 U2(按记录中的起点值)都给出 H = 12.5 小时;冻结时写哪一种,请一并指定(建议 U1)。
- g. **改名的范围**:实验名 E2 → E2B、路径 `metrix/e2/` → `metrix/e2b/`;但数据标识不改(fact_id 前缀 `E2-`、随机流 purpose `e2:stage1:order:<k>` 等、「640 个 E2 字符串」),因为第 9 项要求数据文件与 E2 的参考哈希相同、种子与数据流相同;协议中指向 E2 撰写时证据的路径(如 `audit/e2_selfcheck.py`、`reports/REVISION_CHANGES.md`)写成 `metrix/e2/...`,因为这些文件只在 E2 目录中。
- h. **门槛的精确写法**:T = 1/2 即 a ≥ 120/240;T = 3/10 即 a ≥ 72/240;都按精确有理数判定(与 E2 相同)。

## 7. 第 8 项的清单(草稿,原始位置见 `e2b_position_inventory_stdout.txt`)

原始 grep 在 E2 冻结提交下的命中数(一个位置可属于多类;命中偏多,含不相关的同形字符串):

```
METRIX_E2_PROTOCOL.md   interval 59, switch 28, overshoot 28, s_max 19, check_time 18, estimate 18, non_target 22
ARM_SPACE.json          interval 16, switch 5,  overshoot 7,  s_max 9,  check_time 7,  estimate 38, non_target 4
DATA_MANIFEST.json      interval 1 (anchor schedule,不涉及检查), non_target 1 (train_F 的内容,不涉及检查)
SPLIT_MANIFEST.json     non_target 1 (候选规则,不涉及检查)
DAMAGE_MANIFEST.json    interval 2 (D1/D2 的 schedule 一词,不涉及检查)
```

按节的处理计划(裁决之后写入 `E2B_CHANGES.md`,逐处列原句与新条文):

| 位置 | 类别 | 计划 |
|---|---|---|
| 文件头「记号」a 的定义;第 S 节(全部);第 1 节 Non-claims 第 6 条 | 间隔、门槛、超调、上限 | 改:S 节换为 SB2 / SB1 / E2 正式运行的实测依据(第 4 项),Non-claims 改写检查与停止规则并加入第 9 项的披露 |
| 第 5.2 节表格与「S_max 是 12 与 3 的倍数」一句 | 上限 | 改:第 3 项的数值;倍数一句按第 6 节 a 的裁决改写 |
| 第 6.1 节「每次检查对 480 个…」 | 检查内容 | 待裁决(第 3 节) |
| 第 6.2 节(整节) | 间隔、门槛、a_0 | 改:第 1 项;a_0 的来源待裁决 |
| 第 6.3 节第 3、4、5 条、「做法内提前结束」中的 OVERSHOOT | 超调 | 改:第 2 项(删 τ_OS 与 OVERSHOOT,加 COARSE_JUMP) |
| 第 7 节 E1(段 T) | 间隔 | 改:第 6 项(覆盖逐步检查;第 6 节 d) |
| 第 8 节 Z(检查步与条件 (ii)) | 间隔、非目标批 | 检查步改为 6、12、18;条件 (ii) 待裁决 |
| 第 10.2 节「NEVER 或 OVERSHOOT」 | 超调 | 改:OVERSHOOT → COARSE_JUMP |
| 第 11.2 节 ST7、ST11 的 H;ST23、ST26 的「NEVER 或 OVERSHOOT」;ST25 | 估算、超调、非目标批 | H 待裁决;OVERSHOOT → COARSE_JUMP;ST25 待裁决;第 5 项的概率表写入第 11 节 |
| 第 11.3 节「NEVER、OVERSHOOT 或 NOT_RUN」 | 超调 | 改 |
| 第 12 节段 T(试跑内容)、段 1 第 2 步(预检的 t_chk) | 间隔、检查耗时 | 改:第 6 节 d、e |
| 第 12 节开头与第 14 节「每次检查…Acq1、Acq2 与 240 条」 | 记录 | 改(同步;第 3.3 节) |
| 第 13 节(常数、公式、上限、预期、H、试跑、余量) | 检查耗时、估算计数 | 改:第 7 项;H 待裁决 |
| 第 15 节冻结值表 | 全部 | 改:同步 |
| 第 17 节 | — | 加入 E2B 的改动与出处、第 9 项的披露 |
| `ARM_SPACE.json`:`stages.*.S_max`、`acquisition_check`(content、coarse/fine、schedule、overshoot_tolerance、rule、a0)、`training_contract.checkpoint`、`arm_status.early_end`、`metrics.primary_family.status_words.NOT_REACHED`、`references.Z`(checks、conditions)、`stop_codes`(ST7、ST11、ST23、ST25、ST26)、`compute`(全部)、`gpu`(H)、`segments.T`、`reported_values[5]`、状态字段 | 全部类别 | 同上各行 |
| 第 2–4、9、10.1、10.3–10.8、16 节;DATA / SPLIT / DAMAGE_MANIFEST 的数据内容 | — | 不改(只改实验名与路径;第 9 项要求数据、种子、做法、参照、主比较族、匹配、统计方法相同) |

## 8. 请 Review Gate 裁决的事项

1. **非目标批的终点值**(第 3 节):P1、P2 或其它;以及打分时两批是否各自成组(第 3.2 节;决定 Z (ii) 与 C 部分第 4 项 (3) 能否逐位成立)。
2. **H**(第 2 节):降哪个步数上限、降到多少(例如 F-cons 100 → 52,或 F-rep1 110 且 F-cons 92;都按含 P1 计),或其它做法;H 不超过 12 小时由 Owner 批准。
3. 第 6 节 a–h 的读法。

裁决之后,本消息 A 部分其余各项(协议与四个 JSON、`E2B_CHANGES.md`、第 S 节、第 11 节的概率表、第 9、10 项)按裁决写成,再按 B 部分审查与冻结。
