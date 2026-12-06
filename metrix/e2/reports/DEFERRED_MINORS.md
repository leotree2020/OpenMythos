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
