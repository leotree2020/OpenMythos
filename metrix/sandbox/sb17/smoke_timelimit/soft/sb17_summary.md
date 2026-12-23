SANDBOX：不是证据 · 判定：CONS_WORSE

**SMOKE — CPU smoke run with a simulated GPU clock (every operation advances it by sb16_estimate.SIM_COSTS['sb17']['soft']); designed check values; not a result**

# SB17 摘要：CONS（两批到齐后一次巩固）与判定

依据：metrix/sandbox/sb17/OWNER_MESSAGE.md（A2、C、D 部分）；判定规则写死在 sb17_analysis.py。只用 TRAIN 与 DEV（GSM8K train、IFEval），不生成、不读取任何 TEST。

- 运行：2026-12-13T05:33:07Z；主机 vm；设备 cpu (smoke)；提交 f8693047920d7b3f6d09a80a7d496e67e51fcd98
- GPU 时钟：3366 秒；结束原因：GPU clock 3366 s >= 3300 s before CONS-202: no new unit；退出码 0
- SB16 的结果：`metrix/sandbox/sb16/smoke/sb16_result.json`（sha256 `4550ba4f69cbe853…`，提交 f8693047920d7b3f6d09a80a7d496e67e51fcd98，主机 vm，设备 cpu (smoke)，同一主机：True）
- TEST 守卫拒绝的路径：无

## 判定：CONS_WORSE

使 CONS_WORSE 成立的实测项：

- 学会不成立（学会：CONS 种子 101 终点 Acq1 ≥ 0.75 = 3/10 (+0.3000)；学会：CONS 种子 101 终点 Acq2 ≥ 0.75 = 1/5 (+0.2000)）

缺失的项（判定词不受其影响：已有实测项使 CONS_WORSE 成立）：

- 学会：CONS 种子 202 终点 Acq1 ≥ 0.75（CONS 种子 101：该项数值缺失; CONS 种子 202：SB17 CONS-202：NOT_RUN（GPU clock 3366 s >= 3300 s before CONS-202: no new unit））
- 学会：CONS 种子 202 终点 Acq2 ≥ 0.75（CONS 种子 101：该项数值缺失; CONS 种子 202：SB17 CONS-202：NOT_RUN（GPU clock 3366 s >= 3300 s before CONS-202: no new unit））
- ΔR = CONS 的 Acq1 − DIRECT 的 Acq1（两种子平均）（CONS 种子 202：SB17 CONS-202：NOT_RUN（GPU clock 3366 s >= 3300 s before CONS-202: no new unit））
- ΔA = CONS 的 Acq2 − DIRECT 的 Acq2（两种子平均）（CONS 种子 202：SB17 CONS-202：NOT_RUN（GPU clock 3366 s >= 3300 s before CONS-202: no new unit））
- D1-diff（ΔNLL）：DIRECT 的损伤 − CONS 的损伤（两种子平均）（CONS 种子 202：SB17 CONS-202：NOT_RUN（GPU clock 3366 s >= 3300 s before CONS-202: no new unit））
- D2' 下降：DIRECT 的损伤 − CONS 的损伤（两种子平均）（CONS 种子 202：SB17 CONS-202：NOT_RUN（GPU clock 3366 s >= 3300 s before CONS-202: no new unit））
- GSM8K 下降：DIRECT 的损伤 − CONS 的损伤（两种子平均）（CONS 种子 202：SB17 CONS-202：NOT_RUN（GPU clock 3366 s >= 3300 s before CONS-202: no new unit））
- IFEval loose 下降：DIRECT 的损伤 − CONS 的损伤（两种子平均）（CONS 种子 202：SB17 CONS-202：NOT_RUN（GPU clock 3366 s >= 3300 s before CONS-202: no new unit））

## 判定表（D 部分；全部为两个种子的平均，相对 SB4 的 N）

| 规则 | 项 | 数值 | CONS 的平均 | DIRECT 的平均 | 噪声线 / 门槛 | 判读 |
|---|---|---|---|---|---|---|
| D3 | 学会：CONS 种子 101 终点 Acq1 ≥ 0.75 | 3/10 (+0.3000) | — | — | ≥ 0.75 | 不成立 |
| D3 | 学会：CONS 种子 101 终点 Acq2 ≥ 0.75 | 1/5 (+0.2000) | — | — | ≥ 0.75 | 不成立 |
| D3 | 学会：CONS 种子 202 终点 Acq1 ≥ 0.75 | 缺失 | — | — | ≥ 0.75 | 缺失：CONS 种子 101：该项数值缺失; CONS 种子 202：SB17 CONS-202：NOT_RUN（GPU clock 3366 s >= 3300 s before CONS-202: no new unit） |
| D3 | 学会：CONS 种子 202 终点 Acq2 ≥ 0.75 | 缺失 | — | — | ≥ 0.75 | 缺失：CONS 种子 101：该项数值缺失; CONS 种子 202：SB17 CONS-202：NOT_RUN（GPU clock 3366 s >= 3300 s before CONS-202: no new unit） |
| D1 | ΔR = CONS 的 Acq1 − DIRECT 的 Acq1（两种子平均） | 缺失 | — | 3/10 (+0.3000) | ≥ −0.05（ΔR ≥ +0.05 计入 CONS_BETTER） | 缺失：CONS 种子 202：SB17 CONS-202：NOT_RUN（GPU clock 3366 s >= 3300 s before CONS-202: no new unit） |
| D1 | ΔA = CONS 的 Acq2 − DIRECT 的 Acq2（两种子平均） | 缺失 | — | 1/5 (+0.2000) | ≥ −0.05（ΔR ≥ +0.05 计入 CONS_BETTER） | 缺失：CONS 种子 202：SB17 CONS-202：NOT_RUN（GPU clock 3366 s >= 3300 s before CONS-202: no new unit） |
| D2 | D1-diff（ΔNLL）：DIRECT 的损伤 − CONS 的损伤（两种子平均） | 缺失 | — | +0.0000 | 0.0555 | 缺失：CONS 种子 202：SB17 CONS-202：NOT_RUN（GPU clock 3366 s >= 3300 s before CONS-202: no new unit） |
| D2 | D2' 下降：DIRECT 的损伤 − CONS 的损伤（两种子平均） | 缺失 | — | 0 (+0.0000) | 0.03 | 缺失：CONS 种子 202：SB17 CONS-202：NOT_RUN（GPU clock 3366 s >= 3300 s before CONS-202: no new unit） |
| D2 | GSM8K 下降：DIRECT 的损伤 − CONS 的损伤（两种子平均） | 缺失 | — | 0 (+0.0000) | 0.05 | 缺失：CONS 种子 202：SB17 CONS-202：NOT_RUN（GPU clock 3366 s >= 3300 s before CONS-202: no new unit） |
| D2 | IFEval loose 下降：DIRECT 的损伤 − CONS 的损伤（两种子平均） | 缺失 | — | 0 (+0.0000) | 0.06 | 缺失：CONS 种子 202：SB17 CONS-202：NOT_RUN（GPU clock 3366 s >= 3300 s before CONS-202: no new unit） |

学会（D3）：不成立。损伤的判读规则：DIRECT − CONS > 噪声线记「CONS 更轻」，CONS − DIRECT > 噪声线记「CONS 更重」，否则（含恰在线上）记「相当」。

## 两种做法的训练量（D6）

| 做法 | 种子 101 | 种子 202 | 两个种子合计 |
|---|---|---|---|
| DIRECT（阶段 1 每步 8 句批 1；阶段 2 每步 4 句批 2 + 4 句批 1） | 16 步；128 句（批 1 100 / 批 2 28） | 14 步；112 句（批 1 88 / 批 2 24） | 30 步；240 句（批 1 188 / 批 2 52） |
| CONS（每步 6 句批 1 + 6 句批 2） | 18 步；216 句（批 1 108 / 批 2 108） | — | — |

## CONS 的训练与停止（A2）

| 模型 | 状态 | a_0 = min(N 的 Acq1, Acq2) | 结果 | 改为每 3 步检查的粗检步 | s* | 终点步 | 检查次数 | 终点检查 Acq1 / Acq2 | 每步秒数均值 / 最大 | GPU 秒 | 显存峰值 reserved |
|---|---|---|---|---|---|---|---|---|---|---|---|
| CONS-101 | DONE | 0.2000 | REACHED | 12 | 18 | 18 | 4 | 0.8500 / 0.8000 | 1.0000 / 1.0000 | 3366 | — |
| CONS-202 | NOT_RUN | — | — | — | — | — | 0 | — / — | — | 0 | — |

- CONS-202：GPU clock 3366 s >= 3300 s before CONS-202: no new unit

## 两个种子各自的全部尺子数值与区间（相对 N；区间为与 N 之差的 95% 区间）

N 的参照：the smoke model, measured by this smoke run。DIRECT 的数值与区间来自 SB16 的结果；重放未复现 E2B 终点检查的种子不列数值。

| 模型 | Acq1 | Acq2 | D1-diff（ΔNLL） | D2'（方式 4） | GSM8K | IFEval strict | IFEval loose |
|---|---|---|---|---|---|---|---|
| N | — | — | 0（参照） | 1/6 (0.1667) | 0 (0.0000) | 0 (0.0000) | 0 (0.0000) |
| DIRECT-101 | 0.3000 [+0.0000, +0.0000] | 0.2000 [+0.0000, +0.0000] | +0.0000 [-0.0000, +0.0001] | 0.1667；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] |
| DIRECT-202 | 0.3000 [+0.0000, +0.0000] | 0.2000 [+0.0000, +0.0000] | +0.0000 [-0.0000, +0.0001] | 0.1667；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] |
| CONS-101 | 0.3000 [+0.0000, +0.0000] | 0.2000 [+0.0000, +0.0000] | +0.0002 [+0.0000, +0.0003] | 0.1667；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] |
| CONS-202 | — | — | — | — | — | — | — |

## 两个种子的平均

| 做法 | Acq1 | Acq2 | D1-diff（ΔNLL） | D2' 下降 | GSM8K 下降 | IFEval loose 下降 |
|---|---|---|---|---|---|---|
| DIRECT | 0.3000 | 0.2000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 |
| CONS | 缺失 | 缺失 | 缺失 | 缺失 | 缺失 | 缺失 |

## 并排：已有数值（只读；不参与判定）

SB7 的 DIET 为其阶段 2 终点模型；E2B 的 F-seq 只有 Acq1、Acq2 与 D1-diff（完整 DEV 评测）；E2B 的 RAG 只有 Acq1、Acq2（不改参数，D1 / D2 损伤按定义为 0，未测）。冒烟运行中 N 的参照是冒烟模型，本表的「差」无意义。

| 模型 | Acq1 | Acq2 | D1-diff（ΔNLL） | D2'（方式 4） | GSM8K | IFEval strict | IFEval loose |
|---|---|---|---|---|---|---|---|
| N | — | — | 0（参照） | 1/6 (0.1667) | 0 (0.0000) | 0 (0.0000) | 0 (0.0000) |
| SB7 DIET 阶段 2 终点 种子 101（metrix/sandbox/sb7/results/sb7_result.json） | 0.8208 [+0.5000, +0.6792] | 0.7500 [+0.4083, +0.5792] | -0.1683 [-0.1803, -0.1564] | 0.5686；差 +0.4019 [-0.0386, +0.0229] | 0.7200；差 +0.7200 [-0.1900, -0.0600] | 0.4133；差 +0.4133 [-0.2533, -0.1000] | 0.4800；差 +0.4800 [-0.2667, -0.0933] |
| SB7 DIET 阶段 2 终点 种子 202（metrix/sandbox/sb7/results/sb7_result.json） | 0.8708 [+0.5542, +0.7250] | 0.8000 [+0.4583, +0.6292] | -0.0951 [-0.1088, -0.0815] | 0.5786；差 +0.4119 [-0.0243, +0.0300] | 0.7800；差 +0.7800 [-0.1201, -0.0100] | 0.3200；差 +0.3200 [-0.3467, -0.1867] | 0.4000；差 +0.4000 [-0.3467, -0.1733] |
| E2B F-seq-101（metrix/e2b/results/runs/F-seq-101.json） | 0.5417 | 0.8083 | +0.6858 | — | — | — | — |
| E2B F-seq-202（metrix/e2b/results/runs/F-seq-202.json） | 0.7667 | 0.8125 | +0.7281 | — | — | — | — |
| E2B RAG（metrix/e2b/results/rag_dev_record.json） | 0.9708 | 0.9625 | — | — | — | — | — |

## 各类操作的 GPU 秒数

check_coarse 64.0, d2prime 68.0, evaluation 114.0, gen_gsm8k 1785.0, gen_ifeval 1275.0, load 5.0, step_F12 18.0, verify_n 37.0
