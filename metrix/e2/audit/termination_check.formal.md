# METRIX-E2 终止前核对(正式)— data-auditor

| 项 | 值 |
|---|---|
| 结论 | **PASS_EARLY_STOP** |
| compared(比对项数) | 1619 |
| mismatches(不一致数) | 0 |
| missing(清单缺项数) | 0 |
| clone_head | `dca82e1f7bea81ec34046809cb522aa9d06e0e37` |
| 克隆 | `git clone --branch metrix-e2 https://github.com/leotree2020/OpenMythos.git /root/da-termination-clone`(新目录;只读;HEAD 与 `git ls-remote origin refs/heads/metrix-e2` 相同,工作区干净) |
| 运行环境 | Runpod 容器,主机名 b17f683e0421;只用 CPU;未加载任何模型权重或 tokenizer;未访问 /root/metrix-run/;未读取、生成任何 TEST 数据 |
| 命令 | `cd /tmp && python3 -I /root/OpenMythos/metrix/e2/audit/termination_check.formal.py /root/da-termination-clone --json-out /root/OpenMythos/metrix/e2/audit/termination_check.formal.json > /root/OpenMythos/metrix/e2/audit/termination_check.formal.txt 2>&1`(exit 0) |
| 定义依据 | `metrix/e2/METRIX_E2_PROTOCOL.md`(冻结提交 5d9cd85c,blob sha256 与 PROTOCOL_FROZEN 一致)第 6.2、6.3、7、8、9、10、11、12、14 节;沿用的 v1b 第 7.1(D2c)、14 节,v1 第 0(rng_rule)、7.1、8 节,Pilot 第 5 节(Score、AllCorrect、FPR、PPL%)与解释 B10、B11;`RUNBOOK_A100_E2.md` 第 6 节。没有导入或复制 `metrix/e2/src`、`run_e2.py` 的任何代码 |

## 理由

提前结束情形 (a):正式运行在协议第 12 节第 4 步(段 2)因 ST23 停止。按 v1b 第 14 节「提前结束」(E2 协议第 14 节沿用),PASS_EARLY_STOP 的三个条件都满足:

- (i) 克隆工作区干净,克隆 HEAD 等于远端 `metrix-e2` 分支的 HEAD(全部记录已推送)。
- (ii) 已执行各步(段 T、第 1–4 步、第 9 步)的报告清单项全部存在(62 个存在项,缺项 0);其数值由本脚本从入库的逐单位值独立重算,1619 项比对,不一致 0。
- (iii) 未执行的各步逐条列为 NOT_PRODUCED(11 条),未运行的种子与阶段逐条列为 NOT_RUN(21 条),与 `selection_freeze_record.json: not_run` 及实验记录 `Actual.not_run` 逐条一致。

重算的主要结果(都与记录一致):

- N(DEV):Acq1 11/48,Acq2 61/240,unread 19/80,Acc_CB 71/240,learned 29/120(natural 7/30,random 1/4);PN 成立,ST2 未触发。Acc_D2 391/700,Acc_c、D1 各领域水平一致。
- RAG(DEV):Acq1 233/240,Acq2 77/80,unread 49/160;逐 fact Score 由 640 题的 4 个候选分数重算;检索记录两处相同,每问 4 个互不相同的库序号。
- F-stage1-101:a0 = 11/48;检查步 12、24、36(25/48 ≥ 1/2,q0 = 36),之后每 3 步;s* = 66,a = 197/240 ≤ 204/240 → REACHED。
- F-stage1-202:检查步 12、24、36(39/80 < 1/2)、48(47/80,q0 = 48),之后每 3 步;s* = 69,a = 209/240,209/240 − 4/5 = 17/240 > τ_OS = 12/240 → OVERSHOOT → NOT_REACHED → ST23。
- 每次检查的 Acq1、Acq2 由 240 条 learned fact 的 Score 重算;每步 8 行的数据流由 `rng_rule(seed, 'e2:stage1:order:<k>')` 重算并与 log 逐步一致;学习率 warmup 一致;两次完整 DEV 评测的汇总值(Acq1、Acq2、unread、Acc_D2、Acc_c、D2c、D1 各领域与 D1-all/diff/same 的 dNLL 与 PPL%)都由逐单位值重算。
- Z-101:lr 0,检查步 12、24、30;三次检查的 240 个 Score 与 F-stage1-101 终点检查逐个相等,逐题比较 480 题 × 3 次,不相等 0;(i) 成立;数据流 `e2:stage2:order:<k>` 一致;ST24 未触发。
- 相等性核对:E2(重载 F-stage1-101@66 的 state_sha256 = 保存时的值)、E3(Z-101 起点 = F-stage1-101 终点)都成立。
- 各做法的可比较性都为 false;四个主比较都是 NOT_REACHED,没有结论词;匹配为 NOT_REACHED;两句固定句逐字一致;TEST 清单为空;最终状态 NOT_REACHED。
- DEV 报告量:干扰(种子 101:−29/120,95% 区间 [−0.31667, −0.17083];种子 202:−11/48,[−0.30833, −0.15417])与阶段 1 终点相对 N 的 D1-all、D1-diff、D1-same、D2、D2c(两个种子)的点估计与 bootstrap 区间,都按 BOOTSTRAP_SEED 与记录中的 purpose 重抽 10,000 次重算,差 ≤ 1e-12。
- 累计 GPU 秒数 1466.683935880661 s(0.407 h)≤ H = 11.0 h(ST7);device_ledger 为 `NVIDIA A100 80GB PCIe`,与 step1、各运行记录、实验记录一致;预检估计 E = 7.862 h ≤ 9.625 h(ST11),按协议第 13 节公式重算一致。
- TEST:克隆中不存在 `st10_record.json`、`test_evaluation_result.json`、`test_details/`、`st10_test_counts.json`、`st10_d1_test_exclusions.json`;克隆的全部提交历史中 `metrix/e2/` 下没有任何 TEST 产物路径。

脚本的检出能力(本次另做,输出不入库):在会话临时目录中复制克隆,植入 4 处错误(一个检查值、一个 outcome、一个 bootstrap 下界 +1e-9、删掉一条 not_run),脚本全部检出,结论为 FAIL。

## NOT_PRODUCED(逐条)

1. segment 3 (step 5): F-seq stage 2, runs/F-seq-<seed>.json; ST25 positive control。原因:not executed: run stopped in protocol 12 step 4 (segment 2) with ST23 (F stage 1 seed 202 OVERSHOOT); protocol 11.2 ST23: segments 3-7 not run, TEST not generated, not evaluated
2. segment 4 (step 6): F-rep4, runs/F-rep4-<seed>.json。原因:not executed: run stopped in protocol 12 step 4 (segment 2) with ST23 (F stage 1 seed 202 OVERSHOOT); protocol 11.2 ST23: segments 3-7 not run, TEST not generated, not evaluated
3. segment 5 (step 7): F-rep1, runs/F-rep1-<seed>.json, draws per batch-1 fact。原因:not executed: run stopped in protocol 12 step 4 (segment 2) with ST23 (F stage 1 seed 202 OVERSHOOT); protocol 11.2 ST23: segments 3-7 not run, TEST not generated, not evaluated
4. segment 6 (step 8): F-cons stage 3, runs/F-cons-<seed>.json。原因:not executed: run stopped in protocol 12 step 4 (segment 2) with ST23 (F stage 1 seed 202 OVERSHOOT); protocol 11.2 ST23: segments 3-7 not run, TEST not generated, not evaluated
5. segment 7 (step 8a): A-stage1 and A-seq, runs/A-stage1-<seed>.json, runs/A-seq-<seed>.json。原因:not executed: run stopped in protocol 12 step 4 (segment 2) with ST23 (F stage 1 seed 202 OVERSHOOT); protocol 11.2 ST23: segments 3-7 not run, TEST not generated, not evaluated
6. DEV quantities of arms' end points (protocol 10.1-10.8: R, rho, comparisons, matching, F-cons R, secondary vs N / vs F-seq, cost, F-rep1 groups, RAG comparison): recorded as NOT_REACHED / empty in selection_freeze_record.json。原因:arms not run (segments 3-7); every arm not comparable (protocol 10.2: one side not comparable -> NOT_REACHED)
7. seed-averages over 3 seeds of F stage 1 (interference avg, secondary stage1_vs_N avg, F-stage1 avg): null。原因:F-stage1-303 NOT_RUN (ST23); only seeds 101, 202 have values
8. rv[7] results/st10_record.json (files, v1b_regeneration, counts, exclusions, d1_test, test_load); L3a-L5, L6, L8 TEST counts; TEST memory pre-check V1-I35。原因:protocol 12 step 10 not executed: not executed: run stopped in protocol 12 step 4 (segment 2) with ST23 (F stage 1 seed 202 OVERSHOOT); protocol 11.2 ST23: segments 3-7 not run, TEST not generated, not evaluated
9. D1 TEST per domain: windows kept, number excluded, positions of excluded rows (RUNBOOK 6 item 2)。原因:TEST not generated (step 10 not executed): not executed: run stopped in protocol 12 step 4 (segment 2) with ST23 (F stage 1 seed 202 OVERSHOOT); protocol 11.2 ST23: segments 3-7 not run, TEST not generated, not evaluated
10. rv[8] results/test_evaluation_result.json and results/test_details/ (all TEST quantities, T1, T3, final status from TEST)。原因:protocol 12 step 11 not executed: not executed: run stopped in protocol 12 step 4 (segment 2) with ST23 (F stage 1 seed 202 OVERSHOOT); protocol 11.2 ST23: segments 3-7 not run, TEST not generated, not evaluated
11. rv[11] experiment record steps 10-12 (results/experiment_record_steps10-12_*.json)。原因:protocol 12 step 12 for TEST not executed: not executed: run stopped in protocol 12 step 4 (segment 2) with ST23 (F stage 1 seed 202 OVERSHOOT); protocol 11.2 ST23: segments 3-7 not run, TEST not generated, not evaluated

## NOT_RUN(逐条)

| # | 运行 | 做法 | 种子 | 阶段 | 段 | 原因 |
|---|---|---|---|---|---|---|
| 1 | F-stage1-303 | F-stage1 | 303 | F-stage1 | 2 | ST23,由做法 F 的阶段 1、种子 202 触发:t = 0.80 时 OVERSHOOT(s* = 69,a = 209/240 > 204/240) |
| 2 | Z-202 | Z | 202 | Z | 2 | ST23,由做法 F 的阶段 1、种子 202 触发:t = 0.80 时 OVERSHOOT(s* = 69,a = 209/240 > 204/240) |
| 3 | Z-303 | Z | 303 | Z | 2 | ST23,由做法 F 的阶段 1、种子 202 触发:t = 0.80 时 OVERSHOOT(s* = 69,a = 209/240 > 204/240) |
| 4 | F-seq-101 | F-seq | 101 | F-seq.stage2 | 3 | ST23,由做法 F 的阶段 1、种子 202 触发:t = 0.80 时 OVERSHOOT(s* = 69,a = 209/240 > 204/240) |
| 5 | F-seq-202 | F-seq | 202 | F-seq.stage2 | 3 | ST23,由做法 F 的阶段 1、种子 202 触发:t = 0.80 时 OVERSHOOT(s* = 69,a = 209/240 > 204/240) |
| 6 | F-seq-303 | F-seq | 303 | F-seq.stage2 | 3 | ST23,由做法 F 的阶段 1、种子 202 触发:t = 0.80 时 OVERSHOOT(s* = 69,a = 209/240 > 204/240) |
| 7 | F-rep4-101 | F-rep4 | 101 | F-rep4.stage2 | 4 | ST23,由做法 F 的阶段 1、种子 202 触发:t = 0.80 时 OVERSHOOT(s* = 69,a = 209/240 > 204/240) |
| 8 | F-rep4-202 | F-rep4 | 202 | F-rep4.stage2 | 4 | ST23,由做法 F 的阶段 1、种子 202 触发:t = 0.80 时 OVERSHOOT(s* = 69,a = 209/240 > 204/240) |
| 9 | F-rep4-303 | F-rep4 | 303 | F-rep4.stage2 | 4 | ST23,由做法 F 的阶段 1、种子 202 触发:t = 0.80 时 OVERSHOOT(s* = 69,a = 209/240 > 204/240) |
| 10 | F-rep1-101 | F-rep1 | 101 | F-rep1.stage2 | 5 | ST23,由做法 F 的阶段 1、种子 202 触发:t = 0.80 时 OVERSHOOT(s* = 69,a = 209/240 > 204/240) |
| 11 | F-rep1-202 | F-rep1 | 202 | F-rep1.stage2 | 5 | ST23,由做法 F 的阶段 1、种子 202 触发:t = 0.80 时 OVERSHOOT(s* = 69,a = 209/240 > 204/240) |
| 12 | F-rep1-303 | F-rep1 | 303 | F-rep1.stage2 | 5 | ST23,由做法 F 的阶段 1、种子 202 触发:t = 0.80 时 OVERSHOOT(s* = 69,a = 209/240 > 204/240) |
| 13 | F-cons-101 | F-cons | 101 | F-cons.stage3 | 6 | ST23,由做法 F 的阶段 1、种子 202 触发:t = 0.80 时 OVERSHOOT(s* = 69,a = 209/240 > 204/240) |
| 14 | F-cons-202 | F-cons | 202 | F-cons.stage3 | 6 | ST23,由做法 F 的阶段 1、种子 202 触发:t = 0.80 时 OVERSHOOT(s* = 69,a = 209/240 > 204/240) |
| 15 | F-cons-303 | F-cons | 303 | F-cons.stage3 | 6 | ST23,由做法 F 的阶段 1、种子 202 触发:t = 0.80 时 OVERSHOOT(s* = 69,a = 209/240 > 204/240) |
| 16 | A-stage1-101 | A-stage1 | 101 | A-stage1 | 7 | ST23,由做法 F 的阶段 1、种子 202 触发:t = 0.80 时 OVERSHOOT(s* = 69,a = 209/240 > 204/240) |
| 17 | A-seq-101 | A-seq | 101 | A-seq.stage2 | 7 | ST23,由做法 F 的阶段 1、种子 202 触发:t = 0.80 时 OVERSHOOT(s* = 69,a = 209/240 > 204/240) |
| 18 | A-stage1-202 | A-stage1 | 202 | A-stage1 | 7 | ST23,由做法 F 的阶段 1、种子 202 触发:t = 0.80 时 OVERSHOOT(s* = 69,a = 209/240 > 204/240) |
| 19 | A-seq-202 | A-seq | 202 | A-seq.stage2 | 7 | ST23,由做法 F 的阶段 1、种子 202 触发:t = 0.80 时 OVERSHOOT(s* = 69,a = 209/240 > 204/240) |
| 20 | A-stage1-303 | A-stage1 | 303 | A-stage1 | 7 | ST23,由做法 F 的阶段 1、种子 202 触发:t = 0.80 时 OVERSHOOT(s* = 69,a = 209/240 > 204/240) |
| 21 | A-seq-303 | A-seq | 303 | A-seq.stage2 | 7 | ST23,由做法 F 的阶段 1、种子 202 触发:t = 0.80 时 OVERSHOOT(s* = 69,a = 209/240 > 204/240) |

## 发现的问题(按防范对象分级)

防范对象(IMPL_C1_RULING.md):按规则办事的 Executor 按 RUNBOOK 操作时,意外评测 TEST 两次,或在 ST10 不成立时评测 TEST;不防故意篡改。下面没有 BLOCKER。

1. MINOR(登记):`ARM_SPACE.json: reported_values[0]` 写的是 `metrix/e2/gpu_trial/trial_record.json`,这是第一台机器(主机名 24561603b642)上那次试跑的记录(BLOCKED,ST20)。本机(b17f683e0421)上的重做记录是 `gpu_trial/redo_01/trial_record.json`(PASS,经 approvals/05 批准),`step1_record.json: device.gpu_trial` 指向它,sha256 一致。两份都存在,本核对两份都列为存在项。清单路径与实际所用记录不同,但不涉及 TEST。
2. MINOR(信息):干扰、阶段 1 相对 N 的次要量、F-stage1 的值的 seed-average 都是 null,原因是 F-stage1-303 为 NOT_RUN(只有两个种子)。这符合「NOT_RUN 的种子没有值」(协议第 10.2 节);已列入 NOT_PRODUCED 第 7 条。
3. 核对范围的限制(不是不一致):RAG 每问的 4 个库序号无法从文本独立重排,因为生成的数据文件(`train_F.jsonl`、`dev_qa.jsonl`)不入库,只在 `<work>` 中,而本次核对不得访问 `<work>`。只核对了检索记录的自洽性,以及「learned 问句中本 fact 的训练句排第 1」为 480/480(假定 `train_F` 的第 i 行是 facts.jsonl 中第 i 条 learned fact;与协议第 8 节撰写时的数相同)。候选分数、D1 窗口 NLL、D2 字母分数是模型输出,按任务不加载权重,只作为逐单位输入使用。
4. 信息(在范围内,无问题):`approvals/03_test_generation.md` 与 `04_test_evaluation.md` 是事先的有条件批准。03 的代码条件之一是 `early_stop.stop == null`,而入库的 `selection_freeze_record.json` 为 `"ST23"`,所以 TEST 生成的闸门条件不成立,与「TEST 没有生成、没有评测」一致。

## 文件

- 脚本:`metrix/e2/audit/termination_check.formal.py`
- 完整 stdout:`metrix/e2/audit/termination_check.formal.txt`
- 结论(本文件):`metrix/e2/audit/termination_check.formal.md`
- JSON:`metrix/e2/audit/termination_check.formal.json`

结论:PASS_EARLY_STOP
