# METRIX-E2 协议撰写:登记未修的条目(Task Order V1.0 第五部分)

Task Order 第五部分:只修 BLOCKER 与实质性 MAJOR,其余登记在本文件。每条写明出处(审查原文的路径与条目)、内容摘要与处理。原文以审查文件为准;本文件的摘要不替代原文。

运行环境:Claude Code 远程云容器(主机名 `vm`),仅 CPU。

## 1. 第 1 轮(审查对象:草案提交 `dc1cb9f95cdf222e900434833bf0b41497fdf616`)

原文:`metrix/e2/reviews/commit-dc1cb9f95cdf/code-reviewer_r1.md`(结论 BLOCK:BLOCKER 1、MAJOR 5、MINOR 19)、`data-auditor_r1.md`(结论 BLOCK:不一致 1 处)。BLOCKER 1、MAJOR 1–5 与 data-auditor 的不一致已在修订提交中修正(协议第 17 节修订 1 一行)。下面是未修的条目。

### 1.1 code-reviewer 第 1 轮的 MINOR(19 条;编号按原文 MINOR 的出现顺序)

| # | 原文位置 | 摘要 | 处理 |
|---|---|---|---|
| CR1-m1 | 协议:139(另见 :130、:134) | (a)余量的算术 15 应为 10;(b)v1b ST10 记录的 `exclusions` 为空,可据此在冻结前写明 v1b D1 TEST 恰为第 25–124 行 | (a)已修(与 data-auditor 的不一致为同一处,修订 1);(b)未修,交 Review Gate:本轮未读取 v1b 的 TEST 记录(第 0 节第 (3) 项的做法),第 10 步的重生成与哈希核对保留 |
| CR1-m2 | 协议:134、:136 | E2 DEV(D1 第 165–199 行、D2 validation)只核对了行不相交,没有与 v1b TEST 的内容(窗口 id 序列、D2 题面)比较 | 未修;交 Review Gate(可在第 10 步加一项只报告计数的核对)。data-auditor 第 1 轮观察第 2 项同一内容 |
| CR1-m3 | 协议:137 | 重生成 v1b 的 `d2_test.jsonl` 要用 V1 的 DATA_SEED 20261128,应写明 `rng_rule(20261128, "d2:mmlu:test:order")` | 未修;哈希核对(ST10)可发现错误 |
| CR1-m4 | 协议:267;DAMAGE_MANIFEST.json:98-99 | 沿用的 v1 第 8 节 bootstrap 写 `k=800`,E2 为 700 题,应写明 k = n = 700 | 未修 |
| CR1-m5 | 协议:316 | ST27 的动作写「TEST 不生成、不评测」,TEST 评测中的重载核对失败时 TEST 已生成;应分写 | 未修 |
| CR1-m6 | ARM_SPACE.json:311 | final_status 缺「其余停止码按 v1b 第 9.6 节的分类」(协议第 11.3 节有) | 未修;协议为准(ARM_SPACE.json replaces 一行) |
| CR1-m7 | 协议:229;ARM_SPACE.json | Z 的检查固定在第 12、24、30 步,未写明不转入细检、不在 a ≥ 0.80 时停止 | 未修 |
| CR1-m8 | 协议:75 | 锚文本只写了规范化哈希 `2089e656…`,v1 第 2.6 节比对的是解码文本哈希 `8828bc4f…`(DATA_MANIFEST.json 有) | 未修 |
| CR1-m9 | 协议:109 | 「1 条 TRAIN 陈述句、2 条 DEV QA、3 条 TEST QA」出自 v1 第 2.3 节,不是第 3 节 | 未修 |
| CR1-m10 | 协议:212 | 第 7 节「依据」写 G0.8、G-D4「逐单位相等」,两者是带容差的核对;共用的成立实际依靠 E2、E3 | 未修;修订 1 在第 8 节 Z 的依据中引用了 G0.8 的实测值(max_score_diff 0.0) |
| CR1-m11 | 协议:235、:340 | V1-I35 的 TEST 显存前置核对没有单列 RAG(输入 2.76 倍) | 未修 |
| CR1-m12 | ARM_SPACE.json:445-447 | reported_values 缺 RAG 在 TEST 上每问的检索结果(库序号),第 14 节列为逐单位值 | 未修;协议第 14 节为准 |
| CR1-m13 | e2_selfcheck.py:56 | 常数 `BATCH = 8` 未使用 | 未修(撰写用脚本,不进执行) |
| CR1-m14 | e2_selfcheck.py:314、:321 | `dev_split_rows_in_v1_dev` 实际数的是窗口数 | 未修(v1 DEV 没有排除窗口,数值相同) |
| CR1-m15 | e2_selfcheck.py:210-212;协议:77 | 协议说「两次生成逐字节一致」,脚本只比较两次生成的 fact 列表 | 未修 |
| CR1-m16 | e2_compute_estimate.py:30-39 | SB1 的步数与检查次数是手写常数,未从 sb1_result.json 读取(数值已核对一致) | 未修;data-auditor 第 1、2 轮从 sb1_result.json 独立核对 |
| CR1-m17 | 协议:171、:178 | 复习取句「按固定种子排定的顺序循环取」按「每一轮重新打乱」实现(与 SB1 一致),未标明是解释 | 未修;交 Review Gate 确认 |
| CR1-m18 | 协议:236 | A-seq 不可比较时 A 阶段 1 的 checkpoint 不做 TEST 评测,相对 Task Order 三.8 是收窄 | 未修;交 Review Gate 确认 |
| CR1-m19 | 协议:134(沿用的 v1 第 7.2 节) | v1 第 7.2 节「D1 的 DEV 与 TEST 来自不同 split」的理由在 E2 不成立(两者都取自 test 划分,按位置分开) | 未修;修订 1 在第 0 节写明 E2 DEV 池属于来源文件的 test 划分(交 Review Gate 确认) |

code-reviewer 第 1 轮 (g) 第 14 项(Z 对批 2 的核对与参数相等、次要指标中的 D1-same、E1 核对等新增内容,均更严格,应列为对 Task Order 的补充):未修,列入报告的「与 Task Order 的出入」。

### 1.2 data-auditor 第 1 轮的观察(不计入一致性判断)

| # | 摘要 | 处理 |
|---|---|---|
| DA1-o1 | κ 的口径没有写出(实为每问 4 个候选完整打分输入的 token 数之和;其它口径为 3.05、3.31,H 都是 12.5) | 未修 |
| DA1-o2 | E2 DEV 没有排除与 v1b TEST 内容相同的单位 | 同 CR1-m2 |
| DA1-o3 | v1b TEST 两个文件哈希(`cbbc5b56…`、`d55fae41…`)未与 st10_record.json 核对(本轮不打开 v1b TEST 记录) | 未修;第 10 步的重生成以这两个值为准 |
| DA1-o4 | data-auditor 定义的「只写入」一条只列 e1-pilot、e1-v1 的 audit 目录;本轮按调用文字写入 `metrix/e2/audit/` | 交 Review Gate(与 v1b 撰写时的做法相同,v1b 报告第 8 节) |
| DA1-o5 | 调用文字说 v1b 生成器在冻结提交 `cad9de8` 的 `metrix/e1-v1b/src/`;该提交下没有 `src/`(由 `55df9365` 加入,最后改动 `53d24e50`)。data-auditor 未使用它 | 未修;协议第 2.1 节按条文(v1 第 2.1–2.5 节)定义生成器,不引用该提交下的代码;`e2_selfcheck.py` 的文档字符串有同样的误写(「frozen at cad9de8」),脚本实际 import 的是工作区 HEAD 下的 `src/` |

## 2. 第 2 轮(审查对象:暂存树 `6c0c94020f942348e77196d8808a991c440995a8`,即修订提交中的交付物)

原文:`metrix/e2/reviews/tree-6c0c94020f94/code-reviewer_r2.md`(结论 PASS:BLOCKER 0、MAJOR 2、MINOR 8;第 1 轮的 BLOCKER 与 MAJOR 1–5 逐条判为已解决)、`data-auditor_r2.md`(结论见该文件)。Task Order 第五部分:每个审查最多 2 轮。第 2 轮之后再改的内容不再有审查,因此第 2 轮之后停止修改,修订提交中的交付物就是第 2 轮审查的树;第 2 轮的两个 MAJOR 未修,交 Review Gate。

### 2.1 code-reviewer 第 2 轮的 MAJOR(未修,交 Review Gate)

| # | 原文位置 | 摘要 | 处理 |
|---|---|---|---|
| CR2-M1 | DAMAGE_MANIFEST.json:53-54 | 第 1 轮 BLOCKER 的修正没有改到这个 JSON:`d1.dev.decoded` 仍写「只在第 12 节第 1 步解码」,`reference_canonical_sha256` 为 null;协议第 2.4 节说参考哈希见 DATA_MANIFEST.json 与 DAMAGE_MANIFEST.json,而第 4.2 节(甲)只写入 DATA_MANIFEST.json;DAMAGE_MANIFEST.json 没有「与协议不一致时以协议为准」一句(只有 ARM_SPACE.json 有)。照协议执行可行,照这个 JSON 的字面执行则(乙)的段 T 不能生成 `general_dev.jsonl` | 未修(第 2 轮之后不再修改);请 Review Gate 在冻结前的修订中决定:把该 JSON 改成与协议第 4.2 节相同的两种做法,写明(甲)下参考哈希写在哪一处,并为四个 JSON 写一条总的优先规则 |
| CR2-M2 | 协议:45(对照 :143) | 第 0 节列出的 D1 DEV 解码场合比第 4.2 节实际要求的少:(甲)写「冻结之前经批准一次」,但段 T 与第 1 步都要重生成比对;两种做法的 data-auditor 复算((乙)在段 1 结束时)也不在所列场合内。审查者注明不确定这是否是真正的矛盾(主句「只在生成 `general_dev.jsonl` 时解码」也可读成已覆盖) | 未修;请 Review Gate 在冻结前的修订中把括注改为穷举 |

### 2.2 code-reviewer 第 2 轮的 MINOR(8 条)

| # | 原文位置 | 摘要 | 处理 |
|---|---|---|---|
| CR2-m1 | 协议:143、:136、:306、:337 | (乙)下 data-auditor 在段 1 结束时复算不一致时没有处理办法与停止码(程序在段间不等待);段 T 中 D1 DEV 不足 30 时的处理没有写(ST1 只在第 1 步判定) | 未修 |
| CR2-m2 | 协议:234、:337、:381;ARM_SPACE.json:442 | Z 的条件 (ii) 改为候选分数逐值相等后,记录只要求每次检查 240 条 fact 的 Score,没有要求保存阶段 1 终点检查与 Z 的候选分数;中断后续跑或终止前核对时无法从仓库复核 ST24;不相等时没有差值量级的记录 | 未修 |
| CR2-m3 | 协议:207 对照 :239、:241;ARM_SPACE.json:36、:242 | 第 6.3 节第 5 条(s\* = 0)的例外没有同步到 checkpoint、evaluation.when 与第 9 节的时机;s\* = 0 时 F-cons 的终点与 F-seq 的终点是同一个 checkpoint,会以两个名字进 TEST 清单,「只评一次」的做法没有写 | 未修 |
| CR2-m4 | 协议:197、:339、:340 | a_0 与第 6.3 节第 5 条是否适用于段 T 与预检没有写;段 T 的检查步固定为第 6、12 步,F-cons 阶段 3 预计会走的分支(从第 3 步起每 3 步)在试跑中执行不到 | 未修 |
| CR2-m5 | 协议:197;ARM_SPACE.json:179 | a_0 的措辞:阶段 1 取 N 完整评测中的 Acq1,不是检查值;「起点 checkpoint 与这些检查的参数相同」不适用于阶段 1(起点是新加载的 N)。数值上不影响判定 | 未修 |
| CR2-m6 | 协议:234;e2_compute_estimate.py:22 | Z 的「第 12、24 步(第 6.2 节的检查步)」只在 a_0 < 0.50 时成立;应写明 Z 固定在第 12、24、30 步检查(CR1-m7 的延伸) | 未修 |
| CR2-m7 | e2_compute_estimate.py:46;协议:358;ARM_SPACE.json:405 | `s_max % COARSE == 0` 已不需要;「每次训练的起点都有 a_0 ≥ 0.50」应写成求上限用的最坏情形假定 | 未修 |
| CR2-m8 | 协议:392-398 | 第 15 节新增的清单没有收入第 1 轮 (g) 的第 9、13、14 项(A 阶段 1 的 TEST 收窄、复习「循环取」的解释、比 Task Order 更严的新增) | 未修;这三项列入报告的「与 Task Order 的出入」,并见本文件 CR1-m17、CR1-m18 |

### 2.3 data-auditor 第 2 轮的观察(结论 PASS;不计入一致性判断)

| # | 摘要 | 处理 |
|---|---|---|
| DA2-o1 | 协议第 8 节 Z 的「第 12、24 步(第 6.2 节的检查步)」与新的第 6.2 节冲突:Z 的学习率为 0,a 一直等于 a_0(F 阶段 1 终点的 Acq2),a_0 ≥ 0.50 时第 6.2 节的检查步是 3、6、9…。若把上限的前提与第 6.2 节也用于 Z,每个种子检查 10 次:n_chk 1830,上限 10.9425 小时,超过 H = 12.5 时的 ST11 界限 10.9375,按 H 的规则应取 13.0。协议第 8 节、条件 (ii) 与 ARM_SPACE.json `references.Z.checks` 都固定为 3 次,所以不计为不一致;按 SB1 该 Acq2 约为 0.025 | 未修;与 CR2-m6 同一处。交 Review Gate:在冻结前的修订中写明 Z 固定在第 12、24、30 步检查,不用第 6.2 节的 a_0 规则 |
| DA2-o2 | v1b TEST 的两个文件哈希仍未核对(要用 TEST) | 同 DA1-o3 |
| DA2-o3 | `metrix/e1-v1b/src/metrix_e1v1b/__pycache__/` 早于两轮审计,已被 .gitignore 忽略,不是 data-auditor 产生的 | 见第 3 节 X-4 |

## 3. Executor 自己发现的出入(不来自审查)

| # | 摘要 | 处理 |
|---|---|---|
| X-1 | 草案提交 `dc1cb9f9` 在第 1 轮审查之前已推送;第 1 轮审查的是这个已推送的提交。v1b 的做法是先审暂存树再提交;`metrix/CLAUDE.md` 第 5 节第 1 条写「每次提交前调用 code-reviewer」。修订提交 `6cbc1179` 按 v1b 的做法:先审暂存树 `6c0c9402`,提交中的交付物与它逐 blob 相同(`reports/pushes/final_checks.txt`) | 如实报告,交 Review Gate |
| X-2 | 第 2 轮 code-reviewer 的调用文字写「第 1 轮 MINOR 18 条」,原文实为 19 条(调用文字原样保存在 `reviews/tree-6c0c94020f94/code-reviewer_r2_invocation.txt`,不改) | 如实报告 |
| X-3 | `audit/e2_selfcheck.py` 的文档字符串写 v1b 包「frozen at cad9de8」;该包不在 `cad9de8` 下(由 `55df9365` 加入,最后改动 `53d24e50`),脚本实际 import 的是撰写时工作区(HEAD)下的 `metrix/e1-v1b/src/`。data-auditor 用自写的生成器重现了全部参考哈希(`audit/da_r1_a_hashes_stdout.txt`) | 未修(同 DA1-o5) |
| X-4 | 撰写时第一次 import v1b 包(05:22 UTC,未用 `-B`)在 `metrix/e1-v1b/src/metrix_e1v1b/` 下生成了 `__pycache__/`;它被 .gitignore 忽略、未跟踪,不进任何提交;之后的运行都用 `-B`。按 `metrix/CLAUDE.md` 第 7 节(删除文件须等人工指令),没有删除 | 如实报告;是否删除由 Owner 决定 |

## 4. 合计

| 来源 | 条数 |
|---|---|
| 第 1 轮 code-reviewer MINOR(CR1-m1 至 m19;m1 的算术部分已修,其余部分仍登记) | 19 |
| 第 1 轮 data-auditor 观察(DA1-o1 至 o5) | 5 |
| 第 2 轮 code-reviewer MAJOR(CR2-M1、M2,交 Review Gate) | 2 |
| 第 2 轮 code-reviewer MINOR(CR2-m1 至 m8) | 8 |
| 第 2 轮 data-auditor 观察(DA2-o1 至 o3) | 3 |
| 小计(审查产生的登记条目) | **37** |
| Executor 自己发现的出入(X-1 至 X-4) | 4 |
| 合计 | **41** |

其中内容重复的:DA1-o2 = CR1-m2;DA2-o1 与 CR2-m6 同一处;DA2-o2 = DA1-o3;DA1-o5 与 X-3 同一处;DA2-o3 与 X-4 同一处。

## 5. 实现阶段(原消息 C 部分;工作提交 1)

工作提交 1 的两轮审查:第 1 轮暂存树 `9237bfba7cc21ce11f3f073cb5ac4d9baeeac0d4`(`reviews/tree-9237bfba7cc2/`),第 2 轮暂存树 `6675008bbb461014453ef00e3df49af5c4f86c77`(`reviews/tree-6675008bbb46/`;工作提交 1 `463be098ac6593af15a53a9609558da2eb78c0f2`)。第 1 轮的修正在送审第 2 轮之前并入暂存树(v1b 的做法),第 2 轮审查的就是提交的树。下表只列**未修**或**交 Review Gate** 的条目;已修的条目与修法见 `reports/IMPL_REPORT.md` 第 3 节。

### 5.1 code-reviewer 第 1 轮(PASS;4 MAJOR、13 MINOR)

| 编号 | 原文位置 | 内容 | 处理 |
|---|---|---|---|
| IM-M2 | `code-reviewer_r1.md:16` | MAJOR(不确定,交 Review Gate):某领域保留的 D1 TEST 窗口 < 60 时(ST10),每个领域的排除数与位置不写入 `results/st10_record.json`;协议第 4.2 节写「记录每个领域的排除数与被排除行的位置(`results/st10_record.json`)」 | 采用 code-reviewer 给的 (b):`--stop-record` 改为必填,值在停止文件与第 10–12 步的实验记录中(已提交并推送);E2-I7 写明读法与另一读法 (a)(这个 ST10 上也写只含计数与位置的 `st10_record.json`);**交 Review Gate 二选一**。E2-I7 为 PENDING 时 TEST 的两条命令拒绝 |
| IM-m1 | `code-reviewer_r1.md:26` | 检查前后「不变」的运行时防线比较 `_version` 与 RNG 状态,不是逐位哈希;E1 测试中的检查是一次 probe 前向 | 未改(code-reviewer:可以接受)。段 T 在 A100 上用真实检查核对 E1(带检查与不带检查的 state_sha256 相等;不成立即 ST20) |
| IM-m7 | `code-reviewer_r1.md:38` | `interpretations.applies()` 没有调用者 | 未改(删函数不影响任何结果;留到下一次代码改动) |
| IM-m11 | `code-reviewer_r1.md:46` | 正式模式下逐段字节复制 `gpu_clock.json` 与 `device_ledger.json` 的分支没有测试或冒烟走到 | 未改;上机后第 2 步(预检)之后的第一个段结束时第一次执行;终止前核对确认两个文件存在(实现报告第 10 节) |
| IM-m13 | `code-reviewer_r1.md:50` | `contract_e2` 中 `ci_primary`、`Trial`、`word_pattern` 在正则全匹配之后写死 | 未改(数值不会偏离协议:全匹配失败即拒绝运行) |

### 5.2 data-auditor 第 1 轮(BLOCK,已修)的观察

| 编号 | 原文位置 | 内容 | 处理 |
|---|---|---|---|
| IM-DA1-o1 | `data-auditor_r1.md`(A 项「有限之处」) | Z (ii) 的逐题候选分数没有存档,只有逐题是否相等与 max_abs_diff | 未改(E2-I6 的记录写法;Review Gate 裁决 E2-I6 时可要求存档) |
| IM-DA1-o2 | 同上(D 项) | 训练代码是否把日志中的行送进前向,唯一证据是日志本身 | 未改(固有限制;E1–E4 的相等性核对覆盖训练本身) |
| IM-DA1-o3 | 同上(A 项) | NOT_PRODUCED 的计数粒度:Executor 4 项(`test_evaluation_result.json` 与 `test_details/` 分列),data-auditor 3 项(reported_values[8] 为一项) | 如实报告,不改 |

### 5.3 code-reviewer 第 2 轮(PASS;0 BLOCKER、1 MAJOR、9 MINOR)

第 2 轮是最后一轮(原消息 C 部分第 8 项:各最多 2 轮);没有 BLOCKER,审查后的修正提交没有使用。下列各条都没有改代码(改代码须再经审查),只登记或以证据回应。

| 编号 | 原文位置 | 内容 | 处理 |
|---|---|---|---|
| IM2-M1 | `code-reviewer_r2.md:57` | MAJOR(不确定,交 Review Gate):同 IM-M2(E2-I7);code-reviewer 判断它是对协议未写明之处的读法、不是矛盾,但协议第 4.2 节的括号字面上更支持 (a) | 同 IM-M2:**交 Review Gate 二选一**;不另计 |
| IM2-m1 | `code-reviewer_r2.md:59` | E2-I4 的文字只写一次 t_reload,代码(`pipeline.py:504`)对 Z 按 2 × t_reload 前瞻;Review Gate 要裁决的文字与代码不一致 | 未改。**提请 Review Gate**:裁决 E2-I4 时按代码的写法(Z:2 × t_reload)确定文字;落入代码时一并改文字 |
| IM2-m2 | `code-reviewer_r2.md:61` | TEST 上 NOT_REACHED 比较的 DEV 值在 TEST 标记与评测之后才读;缺少或不唯一时 `ImplementationFail` → BLOCKED,唯一一次 TEST 就此用掉(按构造两边一致,风险低) | 未改;建议的预检(标记之前用选择冻结记录的 statuses 核对 `dev_values.comparisons`)留到下一次代码改动 |
| IM2-m3 | `code-reviewer_r2.md:63` | 终止前核对只查 NOT_REACHED 比较有没有 `dev_values`,不查它是否等于选择冻结记录中的值;没有「有不可比较做法 + 合成 TEST + 终止前核对」的端到端测试 | 未改 |
| IM2-m4 | `code-reviewer_r2.md:65` | E2-I7 的 ST10 路径:终止前核对不检查第 10–12 步实验记录的 `d1_test`;`run_test_generate` 的这条写入路径只在正式模式执行,没有测试 | 未改;与 IM-M2 的裁决一并处理 |
| IM2-m5 | `code-reviewer_r2.md:67` | `tests/test_testgate.py` 的说明“代码提交后由 PENDING 拒绝”对生成器不完全成立(先 fetch、HEAD 须等于远端、`push --dry-run`);模块说明写 “read only”,而生成器会在真实仓库中 fetch(写 `FETCH_HEAD`) | 措辞未改。命令级的 PENDING 拒绝在工作提交 1 推送之后、在真实仓库中对已提交的代码取证:`reports/impl/wc1_test_refusal.txt` |
| IM2-m6 | `code-reviewer_r2.md:69` | `statistical_plan` 在实验记录的写入路径中可能抛 `ImplementationFail`(D2 的 DEV ≠ TEST 题数;冻结常数,应在加载契约时核对);`ci95` 报告用 `c.metrics.ci95`、计算用 `metrics.CI95`,同一个数两个来源 | 未改(两处数值相同:[2.5, 97.5];D2 700 = 700) |
| IM2-m7 | `code-reviewer_r2.md:71` | `rag.summary` 的 `missing` 只记录、不强制;参数 `strata` 未用 | 未改 |
| IM2-m8 | `code-reviewer_r2.md:73` | 措辞:`SUBMISSION_NOTE.md` 说明写 `stops_v1b.py` 是“原样保留的 v1b 模块”,表中为“改写 +3 −0”;`tests/test_testgate.py` 自称 “New file”,表中为“改写” | 未改(表是生成的,判定以表为准) |
| IM2-m9 | `code-reviewer_r2.md:75` | 证据树对比的 pathspec 不含 `metrix/e2/.gitignore`(冒烟把它复制进冒烟仓库) | 已补证据:`reviews/tree-6675008bbb46/after_cr_r2_gitignore_check.txt`(`227588d7`、`c210a96f` 与被审查的树中 `.gitignore` 的 blob 相同,`66c96781…`) |

### 5.4 data-auditor 第 2 轮

data-auditor 第 2 轮结论 PASS(A–E 全部一致,三个演练不一致 0、缺项 0)。下列是它的说明(原文“说明(都不构成不一致)”一节与各项的“无法复算的部分”):

| 编号 | 原文位置 | 内容 | 处理 |
|---|---|---|---|
| IM2-DA-o1 | `data-auditor_r2.md`(A 项、说明) | TEST 上 NOT_REACHED 比较的新写法,三个演练都没有覆盖到(normal 七个做法都可比较;另两个没有 TEST 阶段) | 与 IM2-m3 同一处;未改 |
| IM2-DA-o2 | 同上(说明) | `gpu_trial/trial_record.json` 的 `rag_dev` 只存问句数,没有逐题分数,其中的准确率无法复算(不在 reported_values 中) | 未改(段 T 的记录不构成任何结论;正式的 RAG DEV 值在 `results/rag_dev_record.json`,逐题入库) |
| IM2-DA-o3 | 同上(A 项、D 项) | NOT_PRODUCED 的计数 Executor 4、data-auditor 3(同 IM-DA1-o3);训练代码是否把日志中的行送进前向、每步的 fact_tokens 与 loss、GPU 秒数只能核对内部加总(同 IM-DA1-o2) | 如实报告;不另计(与第 1 轮相同) |

### 5.5 Executor 自己发现的出入

| 编号 | 内容 | 处理 |
|---|---|---|
| IM-X1 | 第 1 轮的运行证据记下的暂存树是 `cc1ee74f…`,被审查的是 `9237bfba…`,两者的差别没有入库证明(code-reviewer 第 1 轮 MAJOR 4) | 第 2 轮的 `step0_tools.txt` 对每个证据文件记下的树与被审查的树,在该运行执行的代码上做 `git diff`(空) |
| IM-X2 | 第 2 轮的第一次证据运行把 pytest、冒烟、gpu-trial 冒烟与演练输入同时运行(10:31 UTC);10:38 UTC 再启动一次 pytest 之后,冒烟与 gpu-trial 冒烟被系统终止(exit=137),第一次的 pytest 有 1 个失败(场景 2 断言的段序列没有包含新调用的 `begin_segment("1")`;测试已改,并在场景 1、4 也断言段序列) | 冒烟与 gpu-trial 冒烟改为依次重跑,入库的证据是重跑的结果;第一次尝试的经过与当时保留的输出尾部:`reports/impl/wc1_r2_first_attempt.txt`;演练输入是这次尝试中跑完的那一次(开始时暂存树 `c210a96f`,与被审查的树只差 `tests/test_scenarios.py`,演练不执行它:`step0_tools.txt` 末段) |
| IM-X3 | data-auditor 第 1 轮运行期间,Executor 在工作区新建了 `tests/test_testgate.py` 与 `tests/test_metrics_not_reached.py`(未暂存,不在第 1 轮的树中;data-auditor 在 `git status` 中看到并注明) | 如实报告 |

### 5.6 合计

| 来源 | 条数 | 其中交 Review Gate |
|---|---|---|
| 5.1 code-reviewer 第 1 轮(IM-M2;IM-m1、m7、m11、m13) | 5 | 1(IM-M2) |
| 5.2 data-auditor 第 1 轮的观察(IM-DA1-o1 至 o3) | 3 | — |
| 5.3 code-reviewer 第 2 轮(IM2-m1 至 m9;IM2-M1 = IM-M2 不另计) | 9 | 1(IM2-m1:E2-I4 的文字) |
| 5.4 data-auditor 第 2 轮的说明(IM2-DA-o1、o2;o3 与第 1 轮相同,不另计) | 2 | — |
| 5.5 Executor 自己发现的出入(IM-X1 至 X3) | 3 | — |
| 合计 | **22** | **2** |

其中以证据处理、不再是未修的:IM-X1(`step0_tools.txt` 的证据树核对)、IM2-m9(`after_cr_r2_gitignore_check.txt`)。其余 20 条是未修(没有改代码或文字;含交 Review Gate 的 2 条;IM2-m5 的命令级证据已取,措辞未改)或如实报告的出入(IM-DA1-o3、IM-X2、IM-X3)。内容重复的:IM2-M1 = IM-M2;IM2-DA-o1 与 IM2-m3 同一处;IM2-DA-o3 = IM-DA1-o2、o3。协议阶段的 41 条(第 1–4 节)不变。

## 6. 解释裁决补丁(Owner 消息 `tasks/E2_IMPL_RULING_OWNER_MESSAGE.md`;工作提交 `a35dff127e331082aecaf957008715ab0a61f3e9`)

审查对象:暂存树 `a542453dcd22c26491703db4d74f88988086b8b4`。原文:`reviews/tree-a542453dcd22/code-reviewer_r1.md`(PASS:BLOCKER 0、MAJOR 1、MINOR 14)、`reviews/tree-a542453dcd22/data-auditor_r1.md`(PASS)。Owner 消息 C 部分第 4 项:只修 BLOCKER 与实质性 MAJOR,其余登记。本节的摘要不替代原文。报告:`reports/IMPL_RULING_REPORT.md`。

### 6.1 code-reviewer 第 1 轮(15 条;编号按原文的出现顺序)

| 编号 | 原文位置 | 摘要 | 处理 |
|---|---|---|---|
| RL-M1 | MAJOR(自标“不确定;非实质”);`pipeline.py:2237`、`errors.py:64-69`、`metrics.py:174-176、280-282` | 标记之后缺 NOT_REACHED 比较的 DEV 值或 F-rep1 的 draws 时记为 IMPLEMENTATION_FAIL,其余崩溃记为 BLOCKED;IMPL_REPORT 第 10 节第 14 项写的是 BLOCKED。本补丁没有改标记之后的读取,符合 B 2 的字面;B 1 与读取方同一判定,这两条分支在标记之后已走不到 | 未改(审查者建议不改:改即是在标记之后新增行为);**交 Review Gate** |
| RL-m1 | `interpretations.py:17` | 模块说明提到不存在的名称 `E2_RULING`(实际为 `ACCEPTED_E2`、`E2_RULING_SOURCE`、`_ruling`) | 未修 |
| RL-m2 | `interpretations.py:195-197` | E2-I7 的 where 漏列 `testgate.write_st10_stop_record`、`is_d1_test_stop`、`pipeline.st10_stop_record_written`、`termination.is_st10_stop_record`、`d1_test_stop_without_record` 与 `termination.check` 的 `gone_field` | 未修 |
| RL-m3 | `testgate.py:413` | 跨模块调用 metrics 的私有函数 `_dev_values_of`(有意共用同一判定) | 未修 |
| RL-m4 | `testgate.py:525-526`;`termination.py:89、140、152`;`pipeline.py:2193`;`pipeline.py:268` 与 `metrics.py:369` | 常数重复定义(领域键、原因、停止记录的键、`COST_KEYS` 与 `COST_MEAN_KEYS`) | 未修 |
| RL-m5 | `testgate.py:350-351` | `test_checkpoints` 缺失或不是列表时没有直接的提示(只经 uses 的差异间接报出;正式路径上 `_records` 先拦下;无论如何都拒绝) | 未修 |
| RL-m6 | `testgate.py:384` | run 记录的 `checkpoints` 为非可迭代的真值时抛 TypeError:在标记之前崩溃,而不是写明缺项的拒绝(流水线写出的总是列表) | 未修 |
| RL-m7 | `damage_e2.py:109、207、225`;`testgate.py:480-486` | 第 10 步的其余三种 ST10(v1b 重生成的哈希不符、行位置相交、D2 TEST 不足 700)不写 st10 记录,`refuse_if_st10_record` 不拒绝第二次生成;补丁之前已有,超出 A 3 | 未修;**交 Review Gate**(是否扩大) |
| RL-m8 | `test_data.py:99-111`;`pipeline.py:2185-2193` | st10 停止记录提交或推送失败时,记录留在工作区,`records_written` 列出一个未入库的文件(终止前核对的工作区干净一项会 FAIL) | 未修 |
| RL-m9 | `pipeline.py:2331-2332`;`tests/test_testgate.py` 的模块说明与 `test_current_state_refuses_every_test_path` | 两处说明过时(smoke_refusals 仍写先因 PENDING 被拒;测试写“真实仓库从不被写入”,现在 `authorize` 会 fetch,写 `.git/FETCH_HEAD`,且需要网络) | 未修 |
| RL-m10 | `ruling_pytest.txt:9-10`;`drills/make_drill_inputs.txt:12-13`;`step0_tools.txt:6-7` | 测试与演练在树 `db83e4d6…` 上运行,被审查的是 `a542453d…`,没有给出代码子树的哈希 | **已补证据**:`reviews/tree-a542453dcd22/code_subtrees.txt`(两棵树的 `src`、`tests`、`run_e2.py`、`.gitignore`、`make_drill_inputs.py` 子树哈希相同) |
| RL-m11 | `tests/test_scenarios.py:190`;`testgate.py:317-456` | 新核对比读取方更严(uses 等于第 9 节的集合、可比较做法三个种子的 cost、拒绝未知的 statuses 键);没有测试在含不可比较做法的、由 `pipeline.step9` 写出的选择冻结记录上跑过它(场景测试把 `MT.compute` 换成了桩)。万一误拒,会在租用的机器上挡住 TEST(TEST 不会因此用掉) | 未修;同 IM2-m3 / IM2-DA-o1 的未覆盖路径 |
| RL-m12 | `reports/impl/drills/make_drill_inputs.py:138`;`ST10_D1_EXCLUSIONS`;`tests/test_testgate.py` 的 `excl` | `not drills` 永远为假;125 与 16 是魔法数字 | 未修 |
| RL-m13 | `pipeline.py:2061`;`test_data.py:18` | 说明文字有行超过 120 字符 | 未修 |
| RL-m14 | `interpretations.py:218-222` | (仅供参考)E2-I8 的文字按 A 1 不变,没有写出 `authorize` 也做 B 1 的核对;B 1 是 Owner 的指令,不是解释,没有矛盾 | 无需处理 |

### 6.2 data-auditor 第 1 轮的说明(结论 PASS;不计入一致性判断)

| 编号 | 原文位置 | 内容 | 处理 |
|---|---|---|---|
| RL-DA-o1 | `data-auditor_r1.md`(说明) | st10_d1 的克隆中没有 `approvals/`:演练的第 10 步是用编造的行直接调用 D1 TEST 的排除,不是在 test_generation 批准入库之后走生成器;批准不在 reported_values 中,没有计入 | 如实报告 |
| RL-DA-o2 | 同上 | 两次演练都没有覆盖生成器的真实命令行路径,也没有覆盖 `refuse_if_st10_record` 对第二次生成的拒绝(由 Executor 的测试 `test_d1_test_stop_writes_only_the_stop_record_and_refuses_a_second_generation` 覆盖) | 如实报告 |

### 6.3 Executor 自己发现的出入

| 编号 | 内容 | 处理 |
|---|---|---|
| RL-X1 | Owner 消息 B 部分标题写“IMPL_REPORT 第 11 节第 8 项”;该项是停点 C 的 Owner 步骤,与 B 部分内容对应的是第 10 节第 14 项 | 按 B 部分的内容执行;报告中写明 |
| RL-X2 | D1 TEST < 60 的 ST10 之后若仍运行 `test-evaluate`:TEST 文件不存在,`pipeline.test_evaluate` 读 TEST 文件时抛 FileNotFoundError(崩溃),在写标记之前停下,而不是写明原因的拒绝。补丁之前已有;代码阅读,未运行 | 未修;RUNBOOK 第 3.9a 节末段写明不发送 `test-evaluate` |
| RL-X3 | 证据提交 `8d0c5d2` 的 `Claude-Session` 尾行写错了会话 id | 未改(改写 Git 历史须 Owner 指令) |
| RL-X4 | `test-evaluate` 中含 batch 1 的 draws 覆盖核对在 ST12(`D.verify`)与 ST8 之后;它之前的 `authorize` 核对其余各项,不含 batch 1 的覆盖。拒绝仍在写标记之前 | 如实报告 |
| RL-X5 | `reports/impl/make_submission_note.py` 的一行说明文字在 pyflakes 与测试运行之后修改(树 `db83e4d6…` → `a542453d…`);测试与演练不运行它,`SUBMISSION_NOTE.md` 由修改后的脚本生成 | 如实报告(`code_subtrees.txt` 的 `git diff --stat`) |
| RL-X6 | 工作提交的推送输出没有重定向到文件,`reports/pushes/ruling_wc_push.txt` 由会话中打印的输出照抄 | 如实报告 |
| RL-X7 | `reports/pushes/ruling_final_checks.txt` 中一条命令写错了属性名(`fz.version`),`exit=1`;随后以正确的属性名重做 | 已在同一文件中补上正确的命令与输出 |

### 6.4 合计

| 来源 | 条数 | 其中交 Review Gate |
|---|---|---|
| 6.1 code-reviewer 第 1 轮(RL-M1;RL-m1 至 m14) | 15 | 2(RL-M1、RL-m7) |
| 6.2 data-auditor 第 1 轮的说明(RL-DA-o1、o2) | 2 | — |
| 6.3 Executor 自己发现的出入(RL-X1 至 X7) | 7 | — |
| 合计 | **24** | **2** |

其中以证据处理的 2 条(RL-m10、RL-X7),无需处理的 1 条(RL-m14);其余 21 条未修或如实报告。

此前登记、由本补丁解决的:IM-M2 = IM2-M1(E2-I7:裁决为 (a) 并实现)、IM2-m1(E2-I4 的文字按代码改写)、IM2-m2(NOT_REACHED 比较的 DEV 值改为在标记之前核对,B 1)。仍未解决的:IM2-m3 = IM2-DA-o1 = RL-m11(有不可比较做法时的端到端 TEST 路径没有在冒烟或演练中执行)。

## 7. 试跑显存补丁(Owner 消息 `tasks/E2_TRIAL_MEMORY_PATCH_OWNER_MESSAGE.md`;工作提交 `a6cac7307d1147d37544e90de76796ad8aea61f8`)

- **审查对象:** 暂存树 `33f2fb4699b39115e15fea97589f1394bff79929`。
- **原文:**
  - `reviews/tree-33f2fb4699b3/code-reviewer_r1.md`(PASS:BLOCKER 0、MAJOR 0、MINOR 9);
  - `reviews/tree-33f2fb4699b3/data-auditor_r1.md`(PASS:A–E 五项全部一致;说明 4 条)。
- **处理规则:** Owner 消息 C 部分第 5 项,只修 BLOCKER 与实质性 MAJOR,其余登记。本节的摘要不替代原文。
- **报告:** `reports/TRIAL_MEMORY_PATCH_REPORT.md`。

### 7.1 code-reviewer 第 1 轮(9 条 MINOR;编号按原文的出现顺序)

| 编号 | 原文位置 | 摘要 | 处理 |
|---|---|---|---|
| TM-m1 | `pipeline.py:1279`;`train.py:382、389、174-175` | 预检评测窗口的 `memory_reserved_at_start` 不在评测真正开始时读取:它是检查事件末尾重置峰值计数器时的值,之后还有两次清缓存。只是记录字段,不影响判定 | 代码未改;字段含义(重置时的值)写进 RUNBOOK 第 5.2 节与报告 |
| TM-m2 | `train.py:189-205`;`compute.py:213-222` | 两处写法不一致:`_memory_end` 总写这个键(可为 None),`memory_peaks` 在 None 时省略它;`_memory_start` 另读了一次 `memory_reserved`,与 `compute.memory_reserved` 重复。CUDA 上两处都有值,没有影响 | 未修 |
| TM-m3 | `tests/test_trial_memory.py:308-314` | 测试 (3) 对预检窗口只直接调用 `CP.memory_peaks`,没有经过 `Run.reset_peaks`、`preflight_probe` 的 `start`、`step2` 的传参;这段接线在上 GPU 之前从未带着非 None 的值跑过。B 3 不在 C 1 的测试要求之内 | 未修;报告写明(重做试跑与预检的记录是首次实测) |
| TM-m4 | `tests/test_trial_memory.py:263、271` | `FakeCuda.resets` 只递增、从不断言,是死字段 | 未修 |
| TM-m5 | `evaluate.py:150-151` | `next_token_logprobs` 的说明写着 `tests/test_evaluate.py`;E2 没有这个文件,它在 `metrix/e1-v1b/tests/`(以及 `e1-v1/tests/`) | 未修(说明文字) |
| TM-m6 | `reports/trial_memory/diag_batch_load.py:22`;`excess_check.py:30-31`;`st11_margin.py:65-66` | 诊断脚本硬编码了词表大小、k 与正式集合的规模;这些数与诊断输出的条数一致,结论不受影响 | 未修 |
| TM-m7 | `reports/trial_memory/diag_batch_load.py:94-99` | v1b 一侧的替换函数去掉了 v1b `check_inputs` 对输入键集合的核对(其余输入照常哈希);只是诊断脚本 | 未修 |
| TM-m8 | `tests/test_trial_memory.py:233-254`;`compare_a35dff1_smoke_model.py` | 逐元素相等只在 CPU 上做;CPU 上 `release_device_cache` 是空操作,所以这项比较能检出批次、顺序、padding、dtype、公式的改变,但回答不了「CUDA 上逐批 `empty_cache` 是否改变数值」。按 Owner 的指定(CPU 冒烟模型)。重做试跑中 E1、Z (ii) 是 GPU 上的间接守卫 | 未修;报告写明这一局限 |
| TM-m9 | `reviews/tree-33f2fb4699b3/code_subtrees.txt` | 没有「a35dff1 与 HEAD 的 `src` 相同」的原始输出 | **已补证据**:`reviews/tree-33f2fb4699b3/a35dff1_src_identity.txt`(a35dff1、试跑的 a102bd4、HEAD 8455bae 的 `src`、`run_e2.py`、`tests` 子树哈希相同,`git diff --stat` 为空;试跑记录的 `code_commit` 为 a102bd4) |

### 7.2 data-auditor 第 1 轮的说明(结论 PASS;不计入一致性判断)

| 编号 | 原文位置 | 内容 | 处理 |
|---|---|---|---|
| TM-DA-o1 | `data-auditor_r1.md`(说明) | auditor 自己的脚本有两处 bug,修好后才做最终运行,提交的 stdout 都来自修好的版本:<br>- 脚本 C 第一次把 `Trial.base` 与 `D.generate` 误判为前向调用;<br>- 脚本 DE 第一次的路径归一化漏掉了 venv 与 inputs | 如实报告 |
| TM-DA-o2 | 同上 | 只在 CUDA 上执行的分支(`empty_cache` 与 `memory_reserved` 的记录)在 CPU 上返回 None,只做了静态核对 | 同 TM-m3、TM-m8:重做试跑是第一次实测 |
| TM-DA-o3 | 同上 | TEST-code-path 的 reserved 为 62.20 GB,在线下,但比 v1b 多 26.7 GB;它同样经过 `_score_parts`,在补丁范围之内 | 无需处理;报告第 11 节列出预计值 |
| TM-DA-o4 | 同上 | 冒烟中两条 TEST 命令在补丁前后都在第一道守卫(代码未提交)处被拒绝;更深的 TEST 闸门没有变,是静态核对的结论 | 如实报告。已提交的代码上,两条命令被下一道守卫拒绝(`selection_freeze_record.json` 未提交;`reports/trial_memory/committed_test_refusal.txt`) |

### 7.3 Executor 自己发现的出入

| 编号 | 内容 | 处理 |
|---|---|---|
| TM-X1 | `RUNBOOK_A100_E2.md` 的改动在审查之前就写好了。审查期间它放在仓库之外,使被审查的树保持干净;文档提交时用 `cp` 放回 | 如实报告(`reports/trial_memory/docs_runbook.txt` 的开头) |
| TM-X2 | 冒烟运行时所在的树 `ae86561e…`,其 `tests/` 子树与被审查的树不同:之后 `tests/test_trial_memory.py` 的 trial_target 测试加了打印。`src/` 与 `run_e2.py` 相同,冒烟也不运行测试 | 如实报告(`reviews/tree-33f2fb4699b3/code_subtrees.txt`) |
| TM-X3 | 诊断与比较脚本的第一版各有一处错误,都在修正后才做记录的运行:<br>- `excess_check.py` 取的是缓存估计最大的部分,不是 allocated 峰值所在的部分,所以 v1b 对不上;<br>- `compare_a35dff1_smoke_model.py` 对 E2 不使用的 S 映射报 KeyError | 如实报告 |
| TM-X4 | 工作提交与文档提交的推送输出没有重定向到文件。`reports/pushes/trialmem_wc_push.txt`、`trialmem_docs_push.txt` 是照抄会话中打印的输出 | 如实报告 |

### 7.4 合计

| 来源 | 条数 | 其中提请 Review Gate 注意 |
|---|---|---|
| 7.1 code-reviewer 第 1 轮(TM-m1 至 m9) | 9 | 2(TM-m3、TM-m8;Executor 的意见:不需要在重做之前处理,报告第 14 节) |
| 7.2 data-auditor 第 1 轮的说明(TM-DA-o1 至 o4) | 4 | — |
| 7.3 Executor 自己发现的出入(TM-X1 至 X4) | 4 | — |
| 合计 | **17** | **2** |

各条的处理:
- 以证据处理的 1 条:TM-m9。
- 写进文档的 1 条:TM-m1,写在 RUNBOOK 第 5.2 节。
- 无需处理的 1 条:TM-DA-o3。
- 其余 14 条未修,或如实报告。
