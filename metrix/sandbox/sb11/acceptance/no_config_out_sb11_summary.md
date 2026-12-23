SANDBOX：不是证据 · 判定：GROW_FAIL

**SMOKE — CPU smoke run: random small model (28 layers), synthetic data, designed check values; not a result**

# SB11 摘要：GROW 阶段 2 与判定

依据：metrix/sandbox/sb11/OWNER_MESSAGE.md（D、E 部分）；判定规则写在 sb11_analysis.py（E1、E2 的门槛与 SB7 相同，复用 sb7_analysis.verdict）。只用 TRAIN 与 DEV，不生成、不读取任何 TEST。

- 运行：2026-12-11T06:45:13Z；主机 None；设备 None；提交 ea9aeee026d2885c405fe7b9baf6fe5fad498853
- GPU 时钟：0 秒；结束原因：SB9 NO_CONFIG: SB10 and SB11 not run；退出码 0
- SB9 没有合格配置（NO_CONFIG）：SB10、SB11 未运行（B 部分）；SB9 的结果 `/tmp/claude-0/s/331098600184/scratchpad/acc/sb9_no_config_copy.json`（sha256 `f568d773291f1755…`）；本文件由 `python metrix/sandbox/sb11/sb11_analysis.py --no-config /tmp/claude-0/s/331098600184/scratchpad/acc/sb9_no_config_copy.json --out /tmp/claude-0/s/331098600184/scratchpad/acc/no_config_out` 在 CPU 上写出
- TEST 守卫拒绝的路径：无

## 判定：GROW_FAIL

不满足的项：

- SB9：选出合格配置（SELECTED） = NO_CONFIG

另有缺失的项：

- 种子 101：阶段 1 的结果为 REACHED 或 COARSE_JUMP（SB10 未运行（SB9 NO_CONFIG））
- 种子 101：阶段 2 终点全量评测 Acq2 ≥ 0.75（SB11 未运行（SB9 NO_CONFIG））
- 种子 101：阶段 2 终点全量评测 Acq1 ≥ 0.75（SB11 未运行（SB9 NO_CONFIG））
- 种子 202：阶段 1 的结果为 REACHED 或 COARSE_JUMP（SB10 未运行（SB9 NO_CONFIG））
- 种子 202：阶段 2 终点全量评测 Acq2 ≥ 0.75（SB11 未运行（SB9 NO_CONFIG））
- 种子 202：阶段 2 终点全量评测 Acq1 ≥ 0.75（SB11 未运行（SB9 NO_CONFIG））
- 阶段 1 终点（SB10）：D1-diff（ΔNLL） 两种子平均 ≤ +0.0555（SB10 未运行（SB9 NO_CONFIG）; SB10 未运行（SB9 NO_CONFIG））
- 阶段 1 终点（SB10）：D1-diff（ΔNLL） 种子 101 ≤ 2 × 阈值（0.111）（SB10 未运行（SB9 NO_CONFIG））
- 阶段 1 终点（SB10）：D1-diff（ΔNLL） 种子 202 ≤ 2 × 阈值（0.111）（SB10 未运行（SB9 NO_CONFIG））
- 阶段 1 终点（SB10）：D2' 下降 两种子平均 ≤ 0.03（SB10 未运行（SB9 NO_CONFIG）; SB10 未运行（SB9 NO_CONFIG））
- 阶段 1 终点（SB10）：D2' 下降 种子 101 ≤ 2 × 阈值（0.06）（SB10 未运行（SB9 NO_CONFIG））
- 阶段 1 终点（SB10）：D2' 下降 种子 202 ≤ 2 × 阈值（0.06）（SB10 未运行（SB9 NO_CONFIG））
- 阶段 1 终点（SB10）：GSM8K 下降 两种子平均 ≤ 0.05（SB10 未运行（SB9 NO_CONFIG）; SB10 未运行（SB9 NO_CONFIG））
- 阶段 1 终点（SB10）：GSM8K 下降 种子 101 ≤ 2 × 阈值（0.1）（SB10 未运行（SB9 NO_CONFIG））
- 阶段 1 终点（SB10）：GSM8K 下降 种子 202 ≤ 2 × 阈值（0.1）（SB10 未运行（SB9 NO_CONFIG））
- 阶段 1 终点（SB10）：IFEval loose 下降 两种子平均 ≤ 0.06（SB10 未运行（SB9 NO_CONFIG）; SB10 未运行（SB9 NO_CONFIG））
- 阶段 1 终点（SB10）：IFEval loose 下降 种子 101 ≤ 2 × 阈值（0.12）（SB10 未运行（SB9 NO_CONFIG））
- 阶段 1 终点（SB10）：IFEval loose 下降 种子 202 ≤ 2 × 阈值（0.12）（SB10 未运行（SB9 NO_CONFIG））
- 阶段 2 终点（SB11）：D1-diff（ΔNLL） 两种子平均 ≤ +0.0555（SB11 未运行（SB9 NO_CONFIG）; SB11 未运行（SB9 NO_CONFIG））
- 阶段 2 终点（SB11）：D1-diff（ΔNLL） 种子 101 ≤ 2 × 阈值（0.111）（SB11 未运行（SB9 NO_CONFIG））
- 阶段 2 终点（SB11）：D1-diff（ΔNLL） 种子 202 ≤ 2 × 阈值（0.111）（SB11 未运行（SB9 NO_CONFIG））
- 阶段 2 终点（SB11）：D2' 下降 两种子平均 ≤ 0.03（SB11 未运行（SB9 NO_CONFIG）; SB11 未运行（SB9 NO_CONFIG））
- 阶段 2 终点（SB11）：D2' 下降 种子 101 ≤ 2 × 阈值（0.06）（SB11 未运行（SB9 NO_CONFIG））
- 阶段 2 终点（SB11）：D2' 下降 种子 202 ≤ 2 × 阈值（0.06）（SB11 未运行（SB9 NO_CONFIG））
- 阶段 2 终点（SB11）：GSM8K 下降 两种子平均 ≤ 0.05（SB11 未运行（SB9 NO_CONFIG）; SB11 未运行（SB9 NO_CONFIG））
- 阶段 2 终点（SB11）：GSM8K 下降 种子 101 ≤ 2 × 阈值（0.1）（SB11 未运行（SB9 NO_CONFIG））
- 阶段 2 终点（SB11）：GSM8K 下降 种子 202 ≤ 2 × 阈值（0.1）（SB11 未运行（SB9 NO_CONFIG））
- 阶段 2 终点（SB11）：IFEval loose 下降 两种子平均 ≤ 0.06（SB11 未运行（SB9 NO_CONFIG）; SB11 未运行（SB9 NO_CONFIG））
- 阶段 2 终点（SB11）：IFEval loose 下降 种子 101 ≤ 2 × 阈值（0.12）（SB11 未运行（SB9 NO_CONFIG））
- 阶段 2 终点（SB11）：IFEval loose 下降 种子 202 ≤ 2 × 阈值（0.12）（SB11 未运行（SB9 NO_CONFIG））

| 规则 | 项 | 数值 | 阈值 | 满足 |
|---|---|---|---|---|
| B | SB9：选出合格配置（SELECTED） | NO_CONFIG | SELECTED | 否 |
| E1 | 种子 101：阶段 1 的结果为 REACHED 或 COARSE_JUMP | 缺失 | REACHED 或 COARSE_JUMP | 缺失（SB10 未运行（SB9 NO_CONFIG）） |
| E1 | 种子 101：阶段 2 终点全量评测 Acq2 ≥ 0.75 | 缺失 | 0.7500 | 缺失（SB11 未运行（SB9 NO_CONFIG）） |
| E1 | 种子 101：阶段 2 终点全量评测 Acq1 ≥ 0.75 | 缺失 | 0.7500 | 缺失（SB11 未运行（SB9 NO_CONFIG）） |
| E1 | 种子 202：阶段 1 的结果为 REACHED 或 COARSE_JUMP | 缺失 | REACHED 或 COARSE_JUMP | 缺失（SB10 未运行（SB9 NO_CONFIG）） |
| E1 | 种子 202：阶段 2 终点全量评测 Acq2 ≥ 0.75 | 缺失 | 0.7500 | 缺失（SB11 未运行（SB9 NO_CONFIG）） |
| E1 | 种子 202：阶段 2 终点全量评测 Acq1 ≥ 0.75 | 缺失 | 0.7500 | 缺失（SB11 未运行（SB9 NO_CONFIG）） |
| E2 | 阶段 1 终点（SB10）：D1-diff（ΔNLL） 两种子平均 ≤ +0.0555 | 缺失 | 0.0555 | 缺失（SB10 未运行（SB9 NO_CONFIG）; SB10 未运行（SB9 NO_CONFIG）） |
| E2 | 阶段 1 终点（SB10）：D1-diff（ΔNLL） 种子 101 ≤ 2 × 阈值（0.111） | 缺失 | 0.1110 | 缺失（SB10 未运行（SB9 NO_CONFIG）） |
| E2 | 阶段 1 终点（SB10）：D1-diff（ΔNLL） 种子 202 ≤ 2 × 阈值（0.111） | 缺失 | 0.1110 | 缺失（SB10 未运行（SB9 NO_CONFIG）） |
| E2 | 阶段 1 终点（SB10）：D2' 下降 两种子平均 ≤ 0.03 | 缺失 | 0.0300 | 缺失（SB10 未运行（SB9 NO_CONFIG）; SB10 未运行（SB9 NO_CONFIG）） |
| E2 | 阶段 1 终点（SB10）：D2' 下降 种子 101 ≤ 2 × 阈值（0.06） | 缺失 | 0.0600 | 缺失（SB10 未运行（SB9 NO_CONFIG）） |
| E2 | 阶段 1 终点（SB10）：D2' 下降 种子 202 ≤ 2 × 阈值（0.06） | 缺失 | 0.0600 | 缺失（SB10 未运行（SB9 NO_CONFIG）） |
| E2 | 阶段 1 终点（SB10）：GSM8K 下降 两种子平均 ≤ 0.05 | 缺失 | 0.0500 | 缺失（SB10 未运行（SB9 NO_CONFIG）; SB10 未运行（SB9 NO_CONFIG）） |
| E2 | 阶段 1 终点（SB10）：GSM8K 下降 种子 101 ≤ 2 × 阈值（0.1） | 缺失 | 0.1000 | 缺失（SB10 未运行（SB9 NO_CONFIG）） |
| E2 | 阶段 1 终点（SB10）：GSM8K 下降 种子 202 ≤ 2 × 阈值（0.1） | 缺失 | 0.1000 | 缺失（SB10 未运行（SB9 NO_CONFIG）） |
| E2 | 阶段 1 终点（SB10）：IFEval loose 下降 两种子平均 ≤ 0.06 | 缺失 | 0.0600 | 缺失（SB10 未运行（SB9 NO_CONFIG）; SB10 未运行（SB9 NO_CONFIG）） |
| E2 | 阶段 1 终点（SB10）：IFEval loose 下降 种子 101 ≤ 2 × 阈值（0.12） | 缺失 | 0.1200 | 缺失（SB10 未运行（SB9 NO_CONFIG）） |
| E2 | 阶段 1 终点（SB10）：IFEval loose 下降 种子 202 ≤ 2 × 阈值（0.12） | 缺失 | 0.1200 | 缺失（SB10 未运行（SB9 NO_CONFIG）） |
| E2 | 阶段 2 终点（SB11）：D1-diff（ΔNLL） 两种子平均 ≤ +0.0555 | 缺失 | 0.0555 | 缺失（SB11 未运行（SB9 NO_CONFIG）; SB11 未运行（SB9 NO_CONFIG）） |
| E2 | 阶段 2 终点（SB11）：D1-diff（ΔNLL） 种子 101 ≤ 2 × 阈值（0.111） | 缺失 | 0.1110 | 缺失（SB11 未运行（SB9 NO_CONFIG）） |
| E2 | 阶段 2 终点（SB11）：D1-diff（ΔNLL） 种子 202 ≤ 2 × 阈值（0.111） | 缺失 | 0.1110 | 缺失（SB11 未运行（SB9 NO_CONFIG）） |
| E2 | 阶段 2 终点（SB11）：D2' 下降 两种子平均 ≤ 0.03 | 缺失 | 0.0300 | 缺失（SB11 未运行（SB9 NO_CONFIG）; SB11 未运行（SB9 NO_CONFIG）） |
| E2 | 阶段 2 终点（SB11）：D2' 下降 种子 101 ≤ 2 × 阈值（0.06） | 缺失 | 0.0600 | 缺失（SB11 未运行（SB9 NO_CONFIG）） |
| E2 | 阶段 2 终点（SB11）：D2' 下降 种子 202 ≤ 2 × 阈值（0.06） | 缺失 | 0.0600 | 缺失（SB11 未运行（SB9 NO_CONFIG）） |
| E2 | 阶段 2 终点（SB11）：GSM8K 下降 两种子平均 ≤ 0.05 | 缺失 | 0.0500 | 缺失（SB11 未运行（SB9 NO_CONFIG）; SB11 未运行（SB9 NO_CONFIG）） |
| E2 | 阶段 2 终点（SB11）：GSM8K 下降 种子 101 ≤ 2 × 阈值（0.1） | 缺失 | 0.1000 | 缺失（SB11 未运行（SB9 NO_CONFIG）） |
| E2 | 阶段 2 终点（SB11）：GSM8K 下降 种子 202 ≤ 2 × 阈值（0.1） | 缺失 | 0.1000 | 缺失（SB11 未运行（SB9 NO_CONFIG）） |
| E2 | 阶段 2 终点（SB11）：IFEval loose 下降 两种子平均 ≤ 0.06 | 缺失 | 0.0600 | 缺失（SB11 未运行（SB9 NO_CONFIG）; SB11 未运行（SB9 NO_CONFIG）） |
| E2 | 阶段 2 终点（SB11）：IFEval loose 下降 种子 101 ≤ 2 × 阈值（0.12） | 缺失 | 0.1200 | 缺失（SB11 未运行（SB9 NO_CONFIG）） |
| E2 | 阶段 2 终点（SB11）：IFEval loose 下降 种子 202 ≤ 2 × 阈值（0.12） | 缺失 | 0.1200 | 缺失（SB11 未运行（SB9 NO_CONFIG）） |

后果（E4）：GROW_PASS → Review Gate 下达正式协议 Task Order（对照 RAG 与 F-rep4）；GROW_FAIL → 此形式关闭，下一步为 hidden-state 寻址记忆层探索；INVALID → 只补跑缺失部分。

N 的参照（the smoke model, measured by this smoke run；精确值）：D2' 1/3 (0.3333)，GSM8K 0 (0.0000)，IFEval loose 1/5 (0.2000)。

## E2 后三项阈值的重算（只报告；判定用 SB7 的数值）

来源：metrix/sandbox/sb4/results/sb4_result.json analysis.intervals.<F|A|R-T>.diff；规则：half-width of the 95% interval of the paired per-item difference / sqrt(2), rounded up to 0.01。

| 项 | 模型 | 95% 区间 | 半宽 | 半宽 / √2 | 重算阈值 | 消息 |
|---|---|---|---|---|---|---|
| d2prime_drop | SB4 F | [-0.0657, -0.0114] | 0.0271 | 0.0192 | 0.02 | 0.03 |
| d2prime_drop | SB4 A | [-0.0671, -0.0071] | 0.0300 | 0.0212 | 0.03 | 0.03 |
| d2prime_drop | SB4 R-T | [-0.0257, +0.0343] | 0.0300 | 0.0212 | 0.03 | 0.03 |
| gsm8k_drop | SB4 F | [-0.0450, +0.0550] | 0.0500 | 0.0354 | 0.04 | 0.05 |
| gsm8k_drop | SB4 A | [-0.0900, +0.0200] | 0.0550 | 0.0389 | 0.04 | 0.05 |
| gsm8k_drop | SB4 R-T | [-0.1550, -0.0350] | 0.0600 | 0.0424 | 0.05 | 0.05 |
| ifeval_loose_drop | SB4 F | [-0.2133, -0.0333] | 0.0900 | 0.0636 | 0.07 | 0.06 |
| ifeval_loose_drop | SB4 A | [-0.1600, -0.0067] | 0.0767 | 0.0542 | 0.06 | 0.06 |
| ifeval_loose_drop | SB4 R-T | [-0.1133, +0.0467] | 0.0800 | 0.0566 | 0.06 | 0.06 |

## 触发率与被更新的行数（A6）

被更新的行：该次训练中数值改变的行；非零行：表中非零的行（阶段 2 的表含阶段 1 的行）；触发率：D1 DEV 文本的全部位置中，命中至少一个已训练行（非零行）的比例。

| 模型 | 来源 | 层 | 被更新的行 | 非零行 | 非零行比例 | 触发次数 / 位置数 | 触发率 |
|---|---|---|---|---|---|---|---|
| GROW-s1-101 | SB10 | — | — | — | — | — | — |
| GROW-s1-202 | SB10 | — | — | — | — | — | — |
| GROW-101 | SB11 | — | — | — | — | — | — |
| GROW-202 | SB11 | — | — | — | — | — | — |

## 四个模型的全部尺子，与 SB7 DIET、SB4 F/A/R-T、E2B F-rep4、RAG 并排（相对 N；区间为与 N 之差的 95% 区间）

N 的参照：the smoke model, measured by this smoke run。SB4 的模型只有阶段 1 式的训练（批 1）；E2B F-rep4 只有 Acq 与 D1；RAG 只有 Acq（metrix/e2b/results/rag_dev_record.json；sha256 `dc9ea321138423c3…`）：RAG 的 D1、D2 损伤按 E2B 协议的定义为 0，不测量，表中记为「—」；RAG 未测 D2'、GSM8K、IFEval。

（冒烟：GROW 行为冒烟模型的数值；其余行为仓库中的真实记录，只为走通代码路径。）

| 模型 | Acq1 | Acq2 | D1-diff（ΔNLL） | D2'（方式 4） | GSM8K | IFEval strict | IFEval loose |
|---|---|---|---|---|---|---|---|
| N | — | — | 0（参照） | 1/3 (0.3333) | 0 (0.0000) | 1/5 (0.2000) | 1/5 (0.2000) |
| GROW 阶段 1 种子 101（SB10） | — | — | — | — | — | — | — |
| GROW 阶段 1 种子 202（SB10） | — | — | — | — | — | — | — |
| GROW 阶段 2 种子 101（SB11） | — | — | — | — | — | — | — |
| GROW 阶段 2 种子 202（SB11） | — | — | — | — | — | — | — |
| SB7 DIET 阶段 1 种子 101（SB6） | 0.8042 [+0.4875, +0.6625] | 0.0167 [-0.3125, -0.1667] | -0.1975 [-0.2096, -0.1856] | 0.5857；差 +0.2524 [-0.0171, +0.0386] | 0.8000；差 +0.8000 [-0.0950, +0.0050] | 0.5067；差 +0.3067 [-0.1600, -0.0067] | 0.5467；差 +0.3467 [-0.2000, -0.0333] |
| SB7 DIET 阶段 1 种子 202（SB6） | 0.8167 [+0.4958, +0.6750] | 0.0167 [-0.3125, -0.1625] | -0.2020 [-0.2138, -0.1899] | 0.5800；差 +0.2467 [-0.0229, +0.0314] | 0.7750；差 +0.7750 [-0.1300, -0.0100] | 0.5067；差 +0.3067 [-0.1467, -0.0133] | 0.5600；差 +0.3600 [-0.1733, -0.0267] |
| SB7 DIET 阶段 2 种子 101（SB7） | 0.8208 [+0.5000, +0.6792] | 0.7500 [+0.4083, +0.5792] | -0.1683 [-0.1803, -0.1564] | 0.5686；差 +0.2352 [-0.0386, +0.0229] | 0.7200；差 +0.7200 [-0.1900, -0.0600] | 0.4133；差 +0.2133 [-0.2533, -0.1000] | 0.4800；差 +0.2800 [-0.2667, -0.0933] |
| SB7 DIET 阶段 2 种子 202（SB7） | 0.8708 [+0.5542, +0.7250] | 0.8000 [+0.4583, +0.6292] | -0.0951 [-0.1088, -0.0815] | 0.5786；差 +0.2452 [-0.0243, +0.0300] | 0.7800；差 +0.7800 [-0.1201, -0.0100] | 0.3200；差 +0.1200 [-0.3467, -0.1867] | 0.4000；差 +0.2000 [-0.3467, -0.1733] |
| SB4 F | 0.8000 [+0.4792, +0.6583] | — | +0.9820 [+0.9382, +1.0266] | 0.5371；差 +0.2038 [-0.0657, -0.0114] | 0.8500；差 +0.8500 [-0.0450, +0.0550] | 0.5067；差 +0.3067 [-0.1667, +0.0000] | 0.5400；差 +0.3400 [-0.2133, -0.0333] |
| SB4 A | 0.8167 [+0.4917, +0.6792] | — | +0.0944 [+0.0802, +0.1088] | 0.5386；差 +0.2052 [-0.0671, -0.0071] | 0.8100；差 +0.8100 [-0.0900, +0.0200] | 0.5200；差 +0.3200 [-0.1400, +0.0067] | 0.5800；差 +0.3800 [-0.1600, -0.0067] |
| SB4 R-T | 0.8167 [+0.5042, +0.6708] | — | -0.2113 [-0.2245, -0.1984] | 0.5800；差 +0.2467 [-0.0257, +0.0343] | 0.7500；差 +0.7500 [-0.1550, -0.0350] | 0.5667；差 +0.3667 [-0.0933, +0.0533] | 0.6267；差 +0.4267 [-0.1133, +0.0467] |
| E2B F-rep4-101（metrix/e2b/results/runs/F-rep4-101.json） | 0.9083 | 0.8042 | +0.8036 | — | — | — | — |
| E2B F-rep4-202（metrix/e2b/results/runs/F-rep4-202.json） | 0.9167 | 0.8125 | +0.7728 | — | — | — | — |
| E2B RAG（metrix/e2b/results/rag_dev_record.json） | 0.9708 | 0.9625 | — | — | — | — | — |

## 各类操作的 GPU 秒数

无
