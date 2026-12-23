## METRIX-E2B 终止前核对（protocol section 12 step 13 / section 14, ST17）：PASS

我在一个新克隆中，用自己写的标准库脚本，从入库的逐单位值独立重算了全部报告值。257,412 项比对，0 处不一致，清单缺项 0，最终状态重算为 PASS。

- **运行环境**：Runpod A100 主机 `4b283c44b2d8`，只用 CPU 和 Python 3 标准库。没有加载模型权重，没有用 GPU。
- **克隆**：`/root/metrix-run/termination_clone`，HEAD 为 `9a26de08860847696144aebae8668611031069cf`，与远端最新提交一致。核对只读这个克隆，没有访问 `/root/metrix-run/work`，也没有用主工作区做核对。克隆目录保留，克隆中无改动。
- **TEST 数据**：没有打开 `<work>/test*`，没有打开 `eval_sets.jsonl`。只读了入库的 `results/test_details/*.json`。输出中只有数值、编号、计数、行位置和结论。

### 文件
- `/root/OpenMythos/metrix/e2b/audit/termination_check.formal.py`：脚本，没有导入、调用或复制 Executor 的代码。
- `/root/OpenMythos/metrix/e2b/audit/termination_check.formal.txt`：完整 stdout，由 `python3 -I <脚本> /root/metrix-run/termination_clone <json> | tee <txt>` 生成，exit=0。
- `/root/OpenMythos/metrix/e2b/audit/termination_check.formal.md`：结论。
- `/root/OpenMythos/metrix/e2b/audit/termination_check.formal.json`：`{"result":"PASS","compared":257412,"mismatches":0,"missing":0,"clone_head":"9a26de08…"}`，外加重算的结论词和空的不一致、缺项列表。

4 个文件都没有被 `.gitignore` 忽略（`git check-ignore -v` 无输出）。我没有做 add、commit 或 push。

### 比对结果
- **报告清单**：比对 257,412 项，不一致 0，缺项 0。
  - 计数方法：嵌套结构逐个叶子比较；每个 dict 的键集合、每个 list 的长度也各算 1 项。
  - 清单覆盖：`ARM_SPACE.json: reported_values` 共 12 项，展开为 36 个文件、243 个字段，全部存在。
  - `audit/termination_check.*` 是本次核对的产物，不计为缺项。
- **结论是 PASS 而不是 PASS_EARLY_STOP**：第 1–12 步都已执行，24 个运行都是 REACHED，`not_run` 为空，没有停止码，也没有做法内提前结束。因此 `not_produced` 与 `not_run` 都为空。

### 四个主比较（TEST，98.75% 区间）

| 比较 | Δ | 区间 | 结论词 |
|---|---|---|---|
| F-rep4 − F-seq（R） | 113/540 = 0.209259 | [0.150926, 0.267593] | superior |
| F-rep1 − F-seq（R） | 19/360 = 0.052778 | [−0.003704, 0.106481] | non-inferior |
| A-seq − F-seq（R） | −103/1080 = −0.095370 | [−0.165284, −0.028704] | inconclusive |
| F-cons − F-seq（Acq2） | −5/108 = −0.046296 | [−0.079630, −0.011111] | inconclusive |

### 合格条件与学习量匹配
- **T1**：Δ = 319/540 = 0.590741，95% 区间 [0.507407, 0.670370]，下界 ≥ 0.30，成立。
- **T3**：成立。learned 31/120，natural 89/360，random 97/360，unread 4/15，CB 71/240。
- **学习量匹配**：三个比较都在容差 1/20 内，参照 F-seq 的 Acq2 = 883/1080。
  - F-rep4：223/270，差 1/120
  - F-rep1：107/135，差 −1/40
  - A-seq：911/1080，差 7/270

### RAG
- TEST：Acq1 311/360，Acq2 38/45，unread 7/24。
- DEV：Acq1 233/240，Acq2 77/80，unread 49/160。
- 记录中的固定句与协议原文一致。

### 每个做法（TEST，先对种子取平均）
D1 列为 D1-diff 相对 N，D2 列为相对 N 的损伤，两者都附 95% 区间。步数与 GPU 秒（训练与检查）是三个种子的平均。

| 做法 | R | Acq2 | D1-diff 相对 N | D2 相对 N | 步数 | GPU 秒 |
|---|---|---|---|---|---|---|
| F-seq | 191/270 | 883/1080 | 0.7032 [0.6661, 0.7422] | 0.0286 [0.0014, 0.0562] | 49 | 250.0 |
| F-rep4 | 11/12 | 223/270 | 0.8577 [0.8157, 0.9010] | 0.0257 [−0.0024, 0.0548] | 66.33 | 360.2 |
| F-rep1 | 821/1080 | 107/135 | 0.7346 [0.6953, 0.7755] | 0.0219 [−0.0052, 0.0486] | 50.33 | 260.6 |
| F-cons | 37/45 | 833/1080 | 0.6951 [0.6568, 0.7336] | 0.0271 [0.0005, 0.0538] | 58.67（阶段 2 + 阶段 3） | 338.1 |
| A-seq | 661/1080 | 911/1080 | 0.2816 [0.2599, 0.3045] | 0.1762 [0.1343, 0.2176] | 43 | 236.6 |

- **F-cons 的 R**（只报告）：R − R(F-seq) = 31/270，95% 区间 [0.081481, 0.148148]。固定句与协议原文一致。
- **学习量检查**：24 个运行的每次检查值、转逐步的步、s\*、状态、终点检查、a_0、E2 与 E3 都已重算。以下几项也已核对：
  - 每步的训练行，按协议第 5.3 节的流重算；
  - F-rep1 与 F-rep4 的取到次数；
  - Z 的 (i) 与 (ii) 的一致性；
  - ST25 不触发：平均遗忘 11/90 ≥ 1/10。
- **算力**：预检估算 8.796659 小时，≤ 10.5 小时。累计 GPU 13,855.598 秒，约 3.849 小时，≤ 12 小时。

### D1 TEST
- 四个领域（books、c4、fineweb、wikitext）都是保留 75、排除 0，没有被排除的行，合计保留 300。
- 这一结果在以下四处一致：
  - `results/st10_record.json`；
  - `audit/st10_d1_test_exclusions.json`；
  - TEST 结果的 `d1_windows`；
  - 22 个 TEST 模型的逐窗口编号，位置都在 125–199 内。
- v1b 用过的行是第 25–124 行，与这些行不相交。
- L6、L8 的 TEST 计数：Executor 与本方都是 0。

### 灵敏度核对
我在会话临时目录的副本中做了 5 处改动：
- 一个结论词；
- 一个区间下界加 1e-9；
- D1 TEST 的一个保留数；
- 一个检查值；
- 在 `not_run` 中加一条。

脚本报出 8 处不一致，结论为 FAIL。正式核对没有用这份副本。

### 发现的问题
- **BLOCKER**：无。
- **MAJOR**：无。
- **MINOR**（都只登记）：
  1. RAG 的检索序号无法在克隆中重算：DEV 问句不入库，TEST 问句不可读取。我只核对了结构：每问 4 个不同的序号，都在 0–239 内，顺序与 qa 行一致。
  2. step1 的 L1–L8 DEV 计数、ST10 的 L3a–L5 计数和 v1b TEST 的重新生成，依赖不入库的数据文件，不能重算。我只核对了它们之间的一致、哈希，以及数值为 0。
  3. F-rep4 的记录也写了取到次数，协议没有要求这一项。按流重算，与记录一致。
  4. checkpoint 文件不入库，只能核对各记录之间 `state_sha256` 的一致，不能重算文件本身的哈希。

### 运行后 /root/OpenMythos 的 `git status --short`
```
?? metrix/e2b/audit/termination_check.formal.json
?? metrix/e2b/audit/termination_check.formal.md
?? metrix/e2b/audit/termination_check.formal.py
?? metrix/e2b/audit/termination_check.formal.txt
```

结论：PASS
