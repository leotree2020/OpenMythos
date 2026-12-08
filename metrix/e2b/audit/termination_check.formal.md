# METRIX-E2B 终止前核对（data-auditor；协议第 12 节第 13 步、第 14 节；ST17；RUNBOOK 第 6 节第 2 项、第 3.12 节）

- 运行环境：Owner 租用的 Runpod A100 主机（主机名 `4b283c44b2d8`），只用了 CPU 和 Python 3 标准库，没有加载模型权重，没有用 GPU。
- 克隆：`git clone --branch metrix-e2 https://github.com/leotree2020/OpenMythos.git /root/metrix-run/termination_clone`。克隆的 HEAD 为 `9a26de08860847696144aebae8668611031069cf`，与 Executor 给出的远端最新提交相同。核对只读这个克隆，没有访问 `/root/metrix-run/work`，也没有用 `/root/OpenMythos` 的工作区做核对。
- 脚本 `metrix/e2b/audit/termination_check.formal.py` 由本审计方新写，只用标准库，没有导入、调用或复制 Executor 的代码。完整 stdout 见 `metrix/e2b/audit/termination_check.formal.txt`，结果见 `metrix/e2b/audit/termination_check.formal.json`。
- 命令（在会话临时目录中执行）：`python3 -I metrix/e2b/audit/termination_check.formal.py /root/metrix-run/termination_clone metrix/e2b/audit/termination_check.formal.json | tee metrix/e2b/audit/termination_check.formal.txt`（路径相对于 `/root/OpenMythos`），exit=0。
- 没有打开 TEST 数据文件，也没有打开 `eval_sets.jsonl`。读取的只有入库的 `results/test_details/*.json`，其中只有单位编号和逐单位的数值。本文件和 stdout 中只出现数值、编号、计数、行位置和结论。

## 结论：PASS

- 比对项数 257,412，不一致 0，清单缺项 0。嵌套的 dict 和 list 逐个叶子比对：每个叶子值算 1 项，每个 dict 的键集合、每个 list 的长度也各算 1 项。
- 第 1–12 步都已执行。24 个运行都是 REACHED，`not_run` 为空，没有停止码，也没有做法内提前结束，TEST 已评测一次。所以结论是 PASS，不是 PASS_EARLY_STOP。`not_produced` 与 `not_run` 都为空。
- `metrix/e2b/audit/termination_check.*`（脚本、stdout、本文件、JSON）是本次核对自己的产物，不计为缺项。

## (1) 报告清单的文件与字段

`ARM_SPACE.json: reported_values` 共 12 项，展开后核对了 36 个文件、243 个字段，全部存在：

- GPU 试跑记录 `trial_record.json` 的 parts、device、equality.E1、equality.Z、decision，以及 `gpu_clock.json`；
- `step1_record.json`、`preflight_record.json`、`n_dev_record.json`、`rag_dev_record.json` 的各字段；
- 24 个 `runs/*.json` 的 start、checks、stop、evaluation、cost、draws、z；
- `selection_freeze_record.json`、`st10_record.json` 的各字段；
- `test_evaluation_result.json` 的 15 个字段，以及 `test_details/` 下的 23 个文件；
- `results/gpu_clock.json`、`results/device_ledger.json`；
- 两份实验记录的 `template`。

## (2) 重算结果（与记录逐项一致）

**主比较族（TEST，98.75% 区间）**

| 比较 | Δ | 区间 | 每个种子的 Δ（101、202、303） | 结论词 |
|---|---|---|---|---|
| F-rep4 − F-seq（R） | 113/540 = 0.209259 | [0.150926, 0.267593] | 1/3、59/360、47/360 | superior |
| F-rep1 − F-seq（R） | 19/360 = 0.052778 | [−0.003704, 0.106481] | 13/120、−1/120、7/120 | non-inferior |
| A-seq − F-seq（R） | −103/1080 = −0.095370 | [−0.165284, −0.028704] | −1/45、−5/36、−1/8 | inconclusive |
| F-cons − F-seq（Acq2） | −5/108 = −0.046296 | [−0.079630, −0.011111] | −49/360、−1/72、1/90 | inconclusive |

**学习量匹配（TEST，容差 1/20）**：三个比较都 matched。以 F-seq 的 Acq2 = 883/1080 为参照：

| 做法 | Acq2 | 与 F-seq 之差 |
|---|---|---|
| F-rep4 | 223/270 | 1/120 |
| F-rep1 | 107/135 | −1/40 |
| A-seq | 911/1080 | 7/270 |

**合格条件**

- T1：Δ = 319/540 = 0.590741，95% 区间 [0.507407, 0.670370]，下界 ≥ 0.30，成立。
- T3：N 在 TEST 上的值都在范围内，成立。learned 31/120，natural 89/360，random 97/360，unread 4/15，CB 71/240。

**最终状态（重算）：PASS。** 四个主比较各自为 superior / non-inferior / inconclusive / inconclusive。

**每个做法（TEST，先对种子取平均）**

| 做法 | R（Acq1） | Acq2 | D1-diff 相对 N（95%） | D2 相对 N（95%） | 步数（平均） | GPU 秒（训练与检查，平均） |
|---|---|---|---|---|---|---|
| F-seq | 191/270 | 883/1080 | 0.7032 [0.6661, 0.7422] | 0.0286 [0.0014, 0.0562] | 49 | 250.0 |
| F-rep4 | 11/12 | 223/270 | 0.8577 [0.8157, 0.9010] | 0.0257 [−0.0024, 0.0548] | 66.33 | 360.2 |
| F-rep1 | 821/1080 | 107/135 | 0.7346 [0.6953, 0.7755] | 0.0219 [−0.0052, 0.0486] | 50.33 | 260.6 |
| F-cons | 37/45 | 833/1080 | 0.6951 [0.6568, 0.7336] | 0.0271 [0.0005, 0.0538] | 58.67（阶段 2 + 阶段 3） | 338.1 |
| A-seq | 661/1080 | 911/1080 | 0.2816 [0.2599, 0.3045] | 0.1762 [0.1343, 0.2176] | 43 | 236.6 |

- F-cons 的 R（只报告）：R − R(F-seq) = 31/270，95% 区间 [0.081481, 0.148148]。记录中的固定句与协议原文一致。
- RAG：TEST 上 Acq1 311/360、Acq2 38/45、unread 7/24；DEV 上 233/240、77/80、49/160。记录中的固定句与协议原文一致。

**学习量检查**

- 24 个运行的检查都逐项重算了：每次检查的 Acq1、Acq2（由逐 fact 的 Score 重算）、检查步与检查种类（粗检、逐步、另一批）、转逐步的步、s\*、状态、终点检查、a_0 的来源、起点 `state_sha256` 的 E2 与 E3、每步的训练行（按协议第 5.3 节的流重算）、F-rep1 与 F-rep4 的取到次数、代价，以及 Z 的 (ii)（逐 fact Score 与阶段 1 终点检查相同，逐题 unequal 为 0）。
- ST25 不触发：平均遗忘 11/90 ≥ 1/10。

**D1 TEST**

- books、c4、fineweb、wikitext 四个领域都是 rows 75、kept 75、excluded 0，被排除行的位置为空，合计保留 300。
- 以下四处一致：
  - `results/st10_record.json: d1_test`；
  - `audit/st10_d1_test_exclusions.json`；
  - `test_evaluation_result.json: d1_windows`；
  - 22 个评测了 D1 的 TEST 模型的逐窗口编号（位置都在 125–199 内，按文件顺序）。
- v1b 用过的 TEST 行是第 25–124 行，与第 125–199 行不相交。
- L6、L8 的 TEST 计数：Executor 与本方都是 D1 0、D2 0。

**其它**

- 预检估算 8.796659 小时，≤ 10.5 小时，按协议第 13 节的公式重算一致。
- 累计 GPU 13,855.598 秒，即 3.849 小时，≤ 12 小时（ST7）。
- GPU 试跑：E1 相等，E2、Z 都成立，没有部分超过显存判定线，用时 ≤ 0.5 小时。

## 灵敏度核对（不属于正式核对）

在会话临时目录中复制了一份 `metrix/e2b/`，人为改动 4 处记录：一个结论词、一个区间下界（+1e-9）、D1 TEST 的一个保留数、一个检查值，另外在 `not_run` 中加了一条。同一脚本报出 8 处不一致，结论为 FAIL。正式核对没有用这份副本。

## 发现的问题

- **BLOCKER**：无。
- **MAJOR**：无。
- **MINOR**（登记，不影响结论）：
  1. RAG 的检索结果（每问的 4 个库序号）无法在克隆中由问句重算：DEV 问句文件不入库，TEST 问句不得读取。本次只核对了结构：每问 4 个互不相同的序号，都在 0–239 内，问句顺序与 qa 行一致。
  2. `step1_record` 的 L1–L8 DEV 计数、`st10_record` 的 L3a–L5 TEST 计数与 v1b TEST 的重新生成，依赖不入库的数据文件，克隆中不能重算。本次核对了它们与审计计数文件、标记、各处哈希之间的一致，以及数值为 0。
  3. F-rep4 的运行记录也写了取到次数（协议只要求 F-rep1）。按流重算，与记录一致。
  4. checkpoint 文件留在 `<work>`，克隆中只能核对各记录之间 `state_sha256` 的一致（运行记录、选择冻结记录、TEST 清单、标记、TEST 结果），不能重算文件本身的哈希。
