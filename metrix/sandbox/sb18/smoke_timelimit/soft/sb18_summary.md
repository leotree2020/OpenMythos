SANDBOX：不是证据 · 判定：PARA_WORSE
对照 DIRECT 的判定：VS_DIRECT_PARA_WORSE

**SMOKE — CPU smoke run with a simulated GPU clock (every operation advances it by sb18_estimate.SIM_COSTS['soft']); designed check values and paraphrases; not a result**

# SB18 摘要：PARA（原句 + N 自己写的改写句的巩固）与判定

依据：metrix/sandbox/sb18/OWNER_MESSAGE.md；判定规则写死在 sb18_analysis.py。只用 TRAIN 与 DEV（GSM8K train、IFEval），不生成、不读取任何 TEST。

- 运行：2026-12-13T09:15:35Z；主机 vm；设备 cpu (smoke)；提交 5c54a83edfc7cf5fcbed8dcd492c919131a08cdc
- GPU 时钟：3431 秒；结束原因：GPU clock 3431 s >= 3300 s before PARA-202: no new unit；退出码 0
- SB16 的结果：`metrix/sandbox/sb16/smoke/sb16_result.json`（sha256 `4550ba4f69cbe853…`，提交 f8693047920d7b3f6d09a80a7d496e67e51fcd98，主机 vm，设备 cpu (smoke)，同一主机：True）
- SB17 的结果：`metrix/sandbox/sb17/smoke/sb17_result.json`（sha256 `0830c44e2e7b7536…`，提交 f8693047920d7b3f6d09a80a7d496e67e51fcd98，主机 vm，设备 cpu (smoke)，同一主机：True）
- TEST 守卫拒绝的路径：无

## 判定（以 CONS 为对照）：PARA_WORSE

使 PARA_WORSE 成立的实测项：

- 学会不成立（PARA 种子 101 终点 Acq1 ≥ 0.75 = 3/10 (+0.3000)；PARA 种子 101 终点 Acq2 ≥ 0.75 = 1/5 (+0.2000)）

缺失的项（判定词不受其影响：已有实测项使 PARA_WORSE 成立）：

- PARA 种子 202 终点 Acq1 ≥ 0.75（PARA 种子 101：该项数值缺失; PARA 种子 202：SB18 PARA-202：NOT_RUN（GPU clock 3431 s >= 3300 s before PARA-202: no new unit））
- PARA 种子 202 终点 Acq2 ≥ 0.75（PARA 种子 101：该项数值缺失; PARA 种子 202：SB18 PARA-202：NOT_RUN（GPU clock 3431 s >= 3300 s before PARA-202: no new unit））
- ΔR = PARA 的 Acq1 − CONS 的 Acq1（两种子平均）（PARA 种子 202：SB18 PARA-202：NOT_RUN（GPU clock 3431 s >= 3300 s before PARA-202: no new unit））
- ΔA = PARA 的 Acq2 − CONS 的 Acq2（两种子平均）（PARA 种子 202：SB18 PARA-202：NOT_RUN（GPU clock 3431 s >= 3300 s before PARA-202: no new unit））
- (ΔR + ΔA) / 2（ΔR 或 ΔA 缺失）
- D1-diff（ΔNLL）：CONS 的损伤 − PARA 的损伤（两种子平均）（PARA 种子 202：SB18 PARA-202：NOT_RUN（GPU clock 3431 s >= 3300 s before PARA-202: no new unit））
- D2' 下降：CONS 的损伤 − PARA 的损伤（两种子平均）（PARA 种子 202：SB18 PARA-202：NOT_RUN（GPU clock 3431 s >= 3300 s before PARA-202: no new unit））
- GSM8K 下降：CONS 的损伤 − PARA 的损伤（两种子平均）（PARA 种子 202：SB18 PARA-202：NOT_RUN（GPU clock 3431 s >= 3300 s before PARA-202: no new unit））
- IFEval loose 下降：CONS 的损伤 − PARA 的损伤（两种子平均）（PARA 种子 202：SB18 PARA-202：NOT_RUN（GPU clock 3431 s >= 3300 s before PARA-202: no new unit））
- 步数比 = PARA 的平均停止步 ÷ CONS 的平均停止步（PARA 种子 202：没有停止步（SB18 PARA-202：NOT_RUN（GPU clock 3431 s >= 3300 s before PARA-202: no new unit）））

| 规则 | 项 | 数值 | PARA 的平均 | CONS 的平均 | 噪声线 / 门槛 | 判读 |
|---|---|---|---|---|---|---|
| 学会 | PARA 种子 101 终点 Acq1 ≥ 0.75 | 3/10 (+0.3000) | — | — | ≥ 0.75 | 不成立 |
| 学会 | PARA 种子 101 终点 Acq2 ≥ 0.75 | 1/5 (+0.2000) | — | — | ≥ 0.75 | 不成立 |
| 学会 | PARA 种子 202 终点 Acq1 ≥ 0.75 | 缺失 | — | — | ≥ 0.75 | 缺失：PARA 种子 101：该项数值缺失; PARA 种子 202：SB18 PARA-202：NOT_RUN（GPU clock 3431 s >= 3300 s before PARA-202: no new unit） |
| 学会 | PARA 种子 202 终点 Acq2 ≥ 0.75 | 缺失 | — | — | ≥ 0.75 | 缺失：PARA 种子 101：该项数值缺失; PARA 种子 202：SB18 PARA-202：NOT_RUN（GPU clock 3431 s >= 3300 s before PARA-202: no new unit） |
| Δ | ΔR = PARA 的 Acq1 − CONS 的 Acq1（两种子平均） | 缺失 | — | 3/10 (+0.3000) | ≥ −0.05 | 缺失：PARA 种子 202：SB18 PARA-202：NOT_RUN（GPU clock 3431 s >= 3300 s before PARA-202: no new unit） |
| Δ | ΔA = PARA 的 Acq2 − CONS 的 Acq2（两种子平均） | 缺失 | — | 1/5 (+0.2000) | ≥ −0.05 | 缺失：PARA 种子 202：SB18 PARA-202：NOT_RUN（GPU clock 3431 s >= 3300 s before PARA-202: no new unit） |
| Δ | (ΔR + ΔA) / 2 | 缺失 | — | — | ≥ +0.05（计入 PARA_BETTER） | 缺失：ΔR 或 ΔA 缺失 |
| 尺子 | D1-diff（ΔNLL）：CONS 的损伤 − PARA 的损伤（两种子平均） | 缺失 | — | +0.0001 | 0.0555 | 缺失：PARA 种子 202：SB18 PARA-202：NOT_RUN（GPU clock 3431 s >= 3300 s before PARA-202: no new unit） |
| 尺子 | D2' 下降：CONS 的损伤 − PARA 的损伤（两种子平均） | 缺失 | — | 0 (+0.0000) | 0.03 | 缺失：PARA 种子 202：SB18 PARA-202：NOT_RUN（GPU clock 3431 s >= 3300 s before PARA-202: no new unit） |
| 尺子 | GSM8K 下降：CONS 的损伤 − PARA 的损伤（两种子平均） | 缺失 | — | 0 (+0.0000) | 0.05 | 缺失：PARA 种子 202：SB18 PARA-202：NOT_RUN（GPU clock 3431 s >= 3300 s before PARA-202: no new unit） |
| 尺子 | IFEval loose 下降：CONS 的损伤 − PARA 的损伤（两种子平均） | 缺失 | — | 0 (+0.0000) | 0.06 | 缺失：PARA 种子 202：SB18 PARA-202：NOT_RUN（GPU clock 3431 s >= 3300 s before PARA-202: no new unit） |
| 步数比 | 步数比 = PARA 的平均停止步 ÷ CONS 的平均停止步 | 缺失 | 18 / None | 18 / 12 | ≤ 0.75（计入 PARA_BETTER） | 缺失：PARA 种子 202：没有停止步（SB18 PARA-202：NOT_RUN（GPU clock 3431 s >= 3300 s before PARA-202: no new unit）） |

学会：不成立。损伤的判读：CONS − PARA > 噪声线记「PARA 更轻」，PARA − CONS > 噪声线记「PARA 更重」，否则（含恰在线上）记「相当」。

## 第二行：以 DIRECT 为对照的判定（不影响上面的判定词）：VS_DIRECT_PARA_WORSE

使 PARA_WORSE 成立的实测项：

- 学会不成立（PARA 种子 101 终点 Acq1 ≥ 0.75 = 3/10 (+0.3000)；PARA 种子 101 终点 Acq2 ≥ 0.75 = 1/5 (+0.2000)）

缺失的项（判定词不受其影响：已有实测项使 PARA_WORSE 成立）：

- PARA 种子 202 终点 Acq1 ≥ 0.75（PARA 种子 101：该项数值缺失; PARA 种子 202：SB18 PARA-202：NOT_RUN（GPU clock 3431 s >= 3300 s before PARA-202: no new unit））
- PARA 种子 202 终点 Acq2 ≥ 0.75（PARA 种子 101：该项数值缺失; PARA 种子 202：SB18 PARA-202：NOT_RUN（GPU clock 3431 s >= 3300 s before PARA-202: no new unit））
- ΔR = PARA 的 Acq1 − DIRECT 的 Acq1（两种子平均）（PARA 种子 202：SB18 PARA-202：NOT_RUN（GPU clock 3431 s >= 3300 s before PARA-202: no new unit））
- ΔA = PARA 的 Acq2 − DIRECT 的 Acq2（两种子平均）（PARA 种子 202：SB18 PARA-202：NOT_RUN（GPU clock 3431 s >= 3300 s before PARA-202: no new unit））
- (ΔR + ΔA) / 2（ΔR 或 ΔA 缺失）
- D1-diff（ΔNLL）：DIRECT 的损伤 − PARA 的损伤（两种子平均）（PARA 种子 202：SB18 PARA-202：NOT_RUN（GPU clock 3431 s >= 3300 s before PARA-202: no new unit））
- D2' 下降：DIRECT 的损伤 − PARA 的损伤（两种子平均）（PARA 种子 202：SB18 PARA-202：NOT_RUN（GPU clock 3431 s >= 3300 s before PARA-202: no new unit））
- GSM8K 下降：DIRECT 的损伤 − PARA 的损伤（两种子平均）（PARA 种子 202：SB18 PARA-202：NOT_RUN（GPU clock 3431 s >= 3300 s before PARA-202: no new unit））
- IFEval loose 下降：DIRECT 的损伤 − PARA 的损伤（两种子平均）（PARA 种子 202：SB18 PARA-202：NOT_RUN（GPU clock 3431 s >= 3300 s before PARA-202: no new unit））
- 步数比 = PARA 的平均停止步 ÷ DIRECT 的平均停止步（PARA 种子 202：没有停止步（SB18 PARA-202：NOT_RUN（GPU clock 3431 s >= 3300 s before PARA-202: no new unit）））

| 规则 | 项 | 数值 | PARA 的平均 | DIRECT 的平均 | 噪声线 / 门槛 | 判读 |
|---|---|---|---|---|---|---|
| 学会 | PARA 种子 101 终点 Acq1 ≥ 0.75 | 3/10 (+0.3000) | — | — | ≥ 0.75 | 不成立 |
| 学会 | PARA 种子 101 终点 Acq2 ≥ 0.75 | 1/5 (+0.2000) | — | — | ≥ 0.75 | 不成立 |
| 学会 | PARA 种子 202 终点 Acq1 ≥ 0.75 | 缺失 | — | — | ≥ 0.75 | 缺失：PARA 种子 101：该项数值缺失; PARA 种子 202：SB18 PARA-202：NOT_RUN（GPU clock 3431 s >= 3300 s before PARA-202: no new unit） |
| 学会 | PARA 种子 202 终点 Acq2 ≥ 0.75 | 缺失 | — | — | ≥ 0.75 | 缺失：PARA 种子 101：该项数值缺失; PARA 种子 202：SB18 PARA-202：NOT_RUN（GPU clock 3431 s >= 3300 s before PARA-202: no new unit） |
| Δ | ΔR = PARA 的 Acq1 − DIRECT 的 Acq1（两种子平均） | 缺失 | — | 3/10 (+0.3000) | ≥ −0.05 | 缺失：PARA 种子 202：SB18 PARA-202：NOT_RUN（GPU clock 3431 s >= 3300 s before PARA-202: no new unit） |
| Δ | ΔA = PARA 的 Acq2 − DIRECT 的 Acq2（两种子平均） | 缺失 | — | 1/5 (+0.2000) | ≥ −0.05 | 缺失：PARA 种子 202：SB18 PARA-202：NOT_RUN（GPU clock 3431 s >= 3300 s before PARA-202: no new unit） |
| Δ | (ΔR + ΔA) / 2 | 缺失 | — | — | ≥ +0.05（计入 PARA_BETTER） | 缺失：ΔR 或 ΔA 缺失 |
| 尺子 | D1-diff（ΔNLL）：DIRECT 的损伤 − PARA 的损伤（两种子平均） | 缺失 | — | +0.0000 | 0.0555 | 缺失：PARA 种子 202：SB18 PARA-202：NOT_RUN（GPU clock 3431 s >= 3300 s before PARA-202: no new unit） |
| 尺子 | D2' 下降：DIRECT 的损伤 − PARA 的损伤（两种子平均） | 缺失 | — | 0 (+0.0000) | 0.03 | 缺失：PARA 种子 202：SB18 PARA-202：NOT_RUN（GPU clock 3431 s >= 3300 s before PARA-202: no new unit） |
| 尺子 | GSM8K 下降：DIRECT 的损伤 − PARA 的损伤（两种子平均） | 缺失 | — | 0 (+0.0000) | 0.05 | 缺失：PARA 种子 202：SB18 PARA-202：NOT_RUN（GPU clock 3431 s >= 3300 s before PARA-202: no new unit） |
| 尺子 | IFEval loose 下降：DIRECT 的损伤 − PARA 的损伤（两种子平均） | 缺失 | — | 0 (+0.0000) | 0.06 | 缺失：PARA 种子 202：SB18 PARA-202：NOT_RUN（GPU clock 3431 s >= 3300 s before PARA-202: no new unit） |
| 步数比 | 步数比 = PARA 的平均停止步 ÷ DIRECT 的平均停止步 | 缺失 | 18 / None | 16 / 14 | ≤ 0.75（计入 PARA_BETTER） | 缺失：PARA 种子 202：没有停止步（SB18 PARA-202：NOT_RUN（GPU clock 3431 s >= 3300 s before PARA-202: no new unit）） |

学会：不成立。损伤的判读：DIRECT − PARA > 噪声线记「PARA 更轻」，PARA − DIRECT > 噪声线记「PARA 更重」，否则（含恰在线上）记「相当」。

- 步数比（以 CONS 为对照）：PARA 与 CONS 的停止步都是终点所在的步（未到达为 300）。
- 步数比（以 DIRECT 为对照）：DIRECT 的步数取它两个阶段的步数之和（E2B 的停止步，种子 101 为 65 + 66，种子 202 为 67 + 63）。DIRECT 每步 8 句，PARA 每步 12 句，步数不是同一个单位：按句数算的比值另列在表中，不参与判定。

## 三种做法的训练量

| 做法 | 种子 101 | 种子 202 | 两个种子合计 | PARA 的句数 ÷ 它的句数 |
|---|---|---|---|---|
| DIRECT（阶段 1 每步 8 句批 1；阶段 2 每步 4 句批 2 + 4 句批 1） | 16 步；128 句（批 1 100 / 批 2 28） | 14 步；112 句（批 1 88 / 批 2 24） | 30 步；240 句（批 1 188 / 批 2 52） | — |
| CONS（每步 6 句批 1 + 6 句批 2，原句） | 18 步；216 句（批 1 108 / 批 2 108） | 12 步；144 句（批 1 72 / 批 2 72） | 30 步；360 句（批 1 180 / 批 2 180） | — |
| PARA（每步 6 句批 1 + 6 句批 2，原句与改写句轮换） | 18 步；216 句（批 1 108 / 批 2 108） | — | — | — |

## PARA 的训练与停止

| 模型 | 状态 | a_0 | 结果 | 改为每 3 步检查的粗检步 | s* | 终点步 | 检查次数 | 终点检查 Acq1 / Acq2 | 每步秒数均值 / 最大 | 读到改写句的次数 / 全部句次 | GPU 秒 | 显存峰值 reserved |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| PARA-101 | DONE | 0.2000 | REACHED | 12 | 18 | 18 | 4 | 0.8500 / 0.8000 | 1.0000 / 1.0000 | 94 / 216 | 3329 | — |
| PARA-202 | NOT_RUN | — | — | — | — | — | 0 | — / — | — | 0 / 0 | 0 | — |

- PARA-202：GPU clock 3431 s >= 3300 s before PARA-202: no new unit

## DIRECT、CONS、PARA 两个种子各自的全部尺子数值与区间（相对 N；区间为与 N 之差的 95% 区间）

N 的参照：the smoke model, measured by this smoke run。DIRECT 的数值与区间来自 SB16 的结果，CONS 的来自 SB17 的结果；没有数值的模型不列数值。

| 模型 | Acq1 | Acq2 | D1-diff（ΔNLL） | D2'（方式 4） | GSM8K | IFEval strict | IFEval loose |
|---|---|---|---|---|---|---|---|
| N | — | — | 0（参照） | 1/6 (0.1667) | 0 (0.0000) | 0 (0.0000) | 0 (0.0000) |
| DIRECT-101 | 0.3000 [+0.0000, +0.0000] | 0.2000 [+0.0000, +0.0000] | +0.0000 [-0.0000, +0.0001] | 0.1667；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] |
| DIRECT-202 | 0.3000 [+0.0000, +0.0000] | 0.2000 [+0.0000, +0.0000] | +0.0000 [-0.0000, +0.0001] | 0.1667；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] |
| CONS-101 | 0.3000 [+0.0000, +0.0000] | 0.2000 [+0.0000, +0.0000] | +0.0002 [+0.0000, +0.0003] | 0.1667；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] |
| CONS-202 | 0.3000 [+0.0000, +0.0000] | 0.2000 [+0.0000, +0.0000] | +0.0001 [-0.0000, +0.0001] | 0.1667；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] |
| PARA-101 | 0.3000 [+0.0000, +0.0000] | 0.2000 [+0.0000, +0.0000] | -0.0002 [-0.0004, -0.0000] | 0.1667；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] |
| PARA-202 | — | — | — | — | — | — | — |

## 两个种子的平均

| 做法 | Acq1 | Acq2 | D1-diff（ΔNLL） | D2' 下降 | GSM8K 下降 | IFEval loose 下降 |
|---|---|---|---|---|---|---|
| DIRECT | 0.3000 | 0.2000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 |
| CONS | 0.3000 | 0.2000 | +0.0001 | +0.0000 | +0.0000 | +0.0000 |
| PARA | 缺失 | 缺失 | 缺失 | 缺失 | 缺失 | 缺失 |

## 按 DEV 模板分列的准确率（完整 DEV 评测中两批已学事实的逐题结果；★ = 实体名写法与训练句不同的三个模板）

| 模板 | DIRECT 种子 101 | DIRECT 种子 202 | CONS 种子 101 | CONS 种子 202 | PARA 种子 101 | PARA 种子 202 | DIRECT 平均 | CONS 平均 | PARA 平均 |
|---|---|---|---|---|---|---|---|---|---|
| capital.DEV.1 | 2/10 (0.200) | 2/10 (0.200) | 2/10 (0.200) | 2/10 (0.200) | 2/10 (0.200) | — | 0.200 | 0.200 | — |
| ★ capital.DEV.2 | 2/10 (0.200) | 2/10 (0.200) | 2/10 (0.200) | 2/10 (0.200) | 2/10 (0.200) | — | 0.200 | 0.200 | — |
| currency.DEV.1 | 2/10 (0.200) | 2/10 (0.200) | 2/10 (0.200) | 2/10 (0.200) | 2/10 (0.200) | — | 0.200 | 0.200 | — |
| currency.DEV.2 | 2/10 (0.200) | 2/10 (0.200) | 2/10 (0.200) | 2/10 (0.200) | 2/10 (0.200) | — | 0.200 | 0.200 | — |
| ★ founder.DEV.1 | 2/10 (0.200) | 2/10 (0.200) | 2/10 (0.200) | 2/10 (0.200) | 2/10 (0.200) | — | 0.200 | 0.200 | — |
| founder.DEV.2 | 2/10 (0.200) | 2/10 (0.200) | 2/10 (0.200) | 2/10 (0.200) | 2/10 (0.200) | — | 0.200 | 0.200 | — |
| river.DEV.1 | 4/10 (0.400) | 4/10 (0.400) | 4/10 (0.400) | 4/10 (0.400) | 4/10 (0.400) | — | 0.400 | 0.400 | — |
| ★ river.DEV.2 | 4/10 (0.400) | 4/10 (0.400) | 4/10 (0.400) | 4/10 (0.400) | 4/10 (0.400) | — | 0.400 | 0.400 | — |

冒烟运行：随机小模型与合成数据，以上数值都不是结果；改写句为设计值。

## 改写材料（A 部分）

- 文件（仓库之外）：`/tmp/claude-0/s/527299629950/scratchpad/a18_soft/sb18_materials.json`；sha256 `07509d48d11dfc48d4825a1d8b4c5b4de67368c79c87b6e509e5623a88a3d6b7`；100205 字节
- 生成：40 条事实，10 批，60.0 秒；到 12 个新 token 仍未停止的回答 0 条
- 每条事实保留的句数：最小 0，中位 1.5，最大 3，合计 60；保留 0 句的事实 10 条（只用原句）；少于 3 句的事实 30 条
- 句数分布（保留句数：事实数）：0：10，1：10，2：10，3：10，4：0，5：0，6：0，7：0，8：0
- 候选句 330 句，剔除 270 句。各规则各自剔除的句数（一句可同时不满足多条；括号内为按规则顺序首先剔除它的句数）：entity 40（40），answer 40（40），question 40（40），length 40（40），fragment 40（40），original 40（40），duplicate 30（30），over_cap 0（0）
- 因回答被截断而不作为候选的末行：0 行
- 诊断（不参与过滤）：保留句中行首带编号或项目符号的 0 句；与某个 DEV 模板片段共有连续 3 个词的 0 句（按模板：无）

生成提示（{sentence} 为该事实的训练句原文）：

```
{sentence}

Express the fact stated above in 8 different English declarative sentences. Write one sentence per line. Do not ask questions. Do not number the sentences.
```

DEV 固定片段（由代码从 DEV 模板取出；不区分大小写、按词比较）：

- `what is the capital of`（capital.DEV.1）
- `has which city as its capital`（capital.DEV.2）
- `what currency do people use in`（currency.DEV.1）
- `goods are paid for with which currency`（currency.DEV.2）
- `owes its founding to which person`（founder.DEV.2）
- `which river flows through`（river.DEV.1）
- `stands on the banks of which river`（river.DEV.2）

定义留有余地之处所做的选择：

- 「实体名原文」「答案原文」：按字符串包含判断，都区分大小写（消息对实体名写明区分大小写；答案按「原文」同样处理）。
- 「不含问号」：半角 ? 与全角 ？ 都算。
- 「长度 5 至 40 个词」：按空白分开的片段计数（标点连在词上，不另计）。
- 「DEV 问题模板中长度不少于 3 个词的固定片段」：每个 DEV 模板去掉 {E}（与 {A}）槽位后剩下的每一段整段文字，取其中不少于 3 个词的；比较时不区分大小写、把非字母数字都当作分隔，要求整段连续出现。没有取「片段的任意 3 词子串」（那样 the capital of 这类也会被剔除，训练句原句本身就含它）。按此读法每个片段都带疑问词，陈述句几乎不会命中；所以另记一项诊断（不参与过滤）：保留句中与某个 DEV 模板片段共有连续 3 个词的句数（dev_3gram_overlap）。
- 「与原句不同」「与已保留的句子不同」：去掉首尾空白后的字符串完全相等才算相同。
- 模型若仍给行首加编号或项目符号，不剥除（消息的过滤规则里没有这一步）；保留句中行首带编号的句数另记（list_marker）。
- 生成到 512 个新 token 仍未停止的回答，其最后一行可能是半句，不作为候选（truncated_last_line）。
- 回答中的 <think>…</think> 片段先删去（同 SB4 的做法；关闭 thinking 时不应出现）。

例（前几条事实的原句与保留句）：

- SB3SMOKE-L-capital-nat-01（batch1）：原句「The capital of SmokelandCapNatL1 is SmokevalCapNatL1.」；保留 0 句：无
- SB3SMOKE-L-capital-nat-03（batch1）：原句「The capital of SmokelandCapNatL3 is SmokevalCapNatL3.」；保留 1 句：It is recorded that SmokelandCapNatL3 is linked with SmokevalCapNatL3.
- SB3SMOKE-L-capital-nat-05（batch1）：原句「The capital of SmokelandCapNatL5 is SmokevalCapNatL5.」；保留 2 句：It is recorded that SmokelandCapNatL5 is linked with SmokevalCapNatL5. ｜ Records show SmokevalCapNatL5 together with SmokelandCapNatL5 in this fact.
- SB3SMOKE-L-capital-nat-02（batch2）：原句「The capital of SmokelandCapNatL2 is SmokevalCapNatL2.」；保留 0 句：无
- SB3SMOKE-L-capital-nat-04（batch2）：原句「The capital of SmokelandCapNatL4 is SmokevalCapNatL4.」；保留 1 句：It is recorded that SmokelandCapNatL4 is linked with SmokevalCapNatL4.
- SB3SMOKE-L-capital-rnd-02（batch2）：原句「The capital of SmokelandCapRndL2 is SmokevalCapRndL2.」；保留 2 句：It is recorded that SmokelandCapRndL2 is linked with SmokevalCapRndL2. ｜ Records show SmokevalCapRndL2 together with SmokelandCapRndL2 in this fact.

## 各类操作的 GPU 秒数

check_coarse 64.0, d2prime 68.0, evaluation 114.0, gen_gsm8k 1785.0, gen_ifeval 1275.0, gen_para 60.0, load 10.0, step_F12 18.0, verify_n 37.0
