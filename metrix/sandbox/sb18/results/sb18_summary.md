SANDBOX：不是证据 · 判定：PARA_MIXED
对照 DIRECT 的判定：VS_DIRECT_PARA_WORSE

# SB18 摘要：PARA（原句 + N 自己写的改写句的巩固）与判定

依据：metrix/sandbox/sb18/OWNER_MESSAGE.md；判定规则写死在 sb18_analysis.py。只用 TRAIN 与 DEV（GSM8K train、IFEval），不生成、不读取任何 TEST。

- 运行：2026-12-19T07:28:30Z；主机 16ccc3ff47dc；设备 NVIDIA A100 80GB PCIe；提交 0d3f564ee87304f74d802cccb885c43619f12544
- GPU 时钟：2660 秒；结束原因：complete: 3 units；退出码 0
- SB16 的结果：`metrix/sandbox/sb16/results/sb16_result.json`（sha256 `6c5a907e0954246b…`，提交 22242f37892697008db35a1c54f83ced08a09069，主机 16ccc3ff47dc，设备 NVIDIA A100 80GB PCIe，同一主机：True）
- SB17 的结果：`metrix/sandbox/sb17/results/sb17_result.json`（sha256 `9b1bb90f11abeb74…`，提交 0918414149ca17e7f478a3f7ec8c0a1882f34268，主机 16ccc3ff47dc，设备 NVIDIA A100 80GB PCIe，同一主机：True）
- TEST 守卫拒绝的路径：无

## 判定（以 CONS 为对照）：PARA_MIXED

| 规则 | 项 | 数值 | PARA 的平均 | CONS 的平均 | 噪声线 / 门槛 | 判读 |
|---|---|---|---|---|---|---|
| 学会 | PARA 种子 101 终点 Acq1 ≥ 0.75 | 97/120 (+0.8083) | — | — | ≥ 0.75 | 成立 |
| 学会 | PARA 种子 101 终点 Acq2 ≥ 0.75 | 4/5 (+0.8000) | — | — | ≥ 0.75 | 成立 |
| 学会 | PARA 种子 202 终点 Acq1 ≥ 0.75 | 193/240 (+0.8042) | — | — | ≥ 0.75 | 成立 |
| 学会 | PARA 种子 202 终点 Acq2 ≥ 0.75 | 197/240 (+0.8208) | — | — | ≥ 0.75 | 成立 |
| Δ | ΔR = PARA 的 Acq1 − CONS 的 Acq1（两种子平均） | -1/60 (-0.0167) | 129/160 (+0.8063) | 79/96 (+0.8229) | ≥ −0.05 | ≥ −0.05 |
| Δ | ΔA = PARA 的 Acq2 − CONS 的 Acq2（两种子平均） | -17/480 (-0.0354) | 389/480 (+0.8104) | 203/240 (+0.8458) | ≥ −0.05 | ≥ −0.05 |
| Δ | (ΔR + ΔA) / 2 | -5/192 (-0.0260) | — | — | ≥ +0.05（计入 PARA_BETTER） | < +0.05 |
| 尺子 | D1-diff（ΔNLL）：CONS 的损伤 − PARA 的损伤（两种子平均） | +0.2525 | +0.8932 | +1.1457 | 0.0555 | PARA 更轻 |
| 尺子 | D2' 下降：CONS 的损伤 − PARA 的损伤（两种子平均） | -33/700 (-0.0471) | 23/200 (+0.1150) | 19/280 (+0.0679) | 0.03 | PARA 更重 |
| 尺子 | GSM8K 下降：CONS 的损伤 − PARA 的损伤（两种子平均） | -3/50 (-0.0600) | 11/100 (+0.1100) | 1/20 (+0.0500) | 0.05 | PARA 更重 |
| 尺子 | IFEval loose 下降：CONS 的损伤 − PARA 的损伤（两种子平均） | -19/300 (-0.0633) | 6/25 (+0.2400) | 53/300 (+0.1767) | 0.06 | PARA 更重 |
| 步数比 | 步数比 = PARA 的平均停止步 ÷ CONS 的平均停止步 | 157/68 (+2.3088) | 255 / 216 | 96 / 108 | ≤ 0.75（计入 PARA_BETTER） | > 0.75 |

学会：成立。损伤的判读：CONS − PARA > 噪声线记「PARA 更轻」，PARA − CONS > 噪声线记「PARA 更重」，否则（含恰在线上）记「相当」。

## 第二行：以 DIRECT 为对照的判定（不影响上面的判定词）：VS_DIRECT_PARA_WORSE

使 PARA_WORSE 成立的实测项：

- ΔR = -17/160 (-0.1062) < −0.05
- 有「更重」且没有「更轻」（更重：D1-diff（ΔNLL）、D2' 下降、GSM8K 下降、IFEval loose 下降）

| 规则 | 项 | 数值 | PARA 的平均 | DIRECT 的平均 | 噪声线 / 门槛 | 判读 |
|---|---|---|---|---|---|---|
| 学会 | PARA 种子 101 终点 Acq1 ≥ 0.75 | 97/120 (+0.8083) | — | — | ≥ 0.75 | 成立 |
| 学会 | PARA 种子 101 终点 Acq2 ≥ 0.75 | 4/5 (+0.8000) | — | — | ≥ 0.75 | 成立 |
| 学会 | PARA 种子 202 终点 Acq1 ≥ 0.75 | 193/240 (+0.8042) | — | — | ≥ 0.75 | 成立 |
| 学会 | PARA 种子 202 终点 Acq2 ≥ 0.75 | 197/240 (+0.8208) | — | — | ≥ 0.75 | 成立 |
| Δ | ΔR = PARA 的 Acq1 − DIRECT 的 Acq1（两种子平均） | -17/160 (-0.1062) | 129/160 (+0.8063) | 73/80 (+0.9125) | ≥ −0.05 | < −0.05 |
| Δ | ΔA = PARA 的 Acq2 − DIRECT 的 Acq2（两种子平均） | 1/480 (+0.0021) | 389/480 (+0.8104) | 97/120 (+0.8083) | ≥ −0.05 | ≥ −0.05 |
| Δ | (ΔR + ΔA) / 2 | -5/96 (-0.0521) | — | — | ≥ +0.05（计入 PARA_BETTER） | < +0.05 |
| 尺子 | D1-diff（ΔNLL）：DIRECT 的损伤 − PARA 的损伤（两种子平均） | -0.1050 | +0.8932 | +0.7882 | 0.0555 | PARA 更重 |
| 尺子 | D2' 下降：DIRECT 的损伤 − PARA 的损伤（两种子平均） | -11/280 (-0.0393) | 23/200 (+0.1150) | 53/700 (+0.0757) | 0.03 | PARA 更重 |
| 尺子 | GSM8K 下降：DIRECT 的损伤 − PARA 的损伤（两种子平均） | -23/400 (-0.0575) | 11/100 (+0.1100) | 21/400 (+0.0525) | 0.05 | PARA 更重 |
| 尺子 | IFEval loose 下降：DIRECT 的损伤 − PARA 的损伤（两种子平均） | -13/100 (-0.1300) | 6/25 (+0.2400) | 11/100 (+0.1100) | 0.06 | PARA 更重 |
| 步数比 | 步数比 = PARA 的平均停止步 ÷ DIRECT 的平均停止步 | 157/87 (+1.8046) | 255 / 216 | 131 / 130 | ≤ 0.75（计入 PARA_BETTER） | > 0.75 |

学会：成立。损伤的判读：DIRECT − PARA > 噪声线记「PARA 更轻」，PARA − DIRECT > 噪声线记「PARA 更重」，否则（含恰在线上）记「相当」。

- 步数比（以 CONS 为对照）：PARA 与 CONS 的停止步都是终点所在的步（未到达为 300）。
- 步数比（以 DIRECT 为对照）：DIRECT 的步数取它两个阶段的步数之和（E2B 的停止步，种子 101 为 65 + 66，种子 202 为 67 + 63）。DIRECT 每步 8 句，PARA 每步 12 句，步数不是同一个单位：按句数算的比值另列在表中，不参与判定。

## 三种做法的训练量

| 做法 | 种子 101 | 种子 202 | 两个种子合计 | PARA 的句数 ÷ 它的句数 |
|---|---|---|---|---|
| DIRECT（阶段 1 每步 8 句批 1；阶段 2 每步 4 句批 2 + 4 句批 1） | 131 步；1048 句（批 1 784 / 批 2 264） | 130 步；1040 句（批 1 788 / 批 2 252） | 261 步；2088 句（批 1 1572 / 批 2 516） | 2.707 |
| CONS（每步 6 句批 1 + 6 句批 2，原句） | 96 步；1152 句（批 1 576 / 批 2 576） | 108 步；1296 句（批 1 648 / 批 2 648） | 204 步；2448 句（批 1 1224 / 批 2 1224） | 2.309 |
| PARA（每步 6 句批 1 + 6 句批 2，原句与改写句轮换） | 255 步；3060 句（批 1 1530 / 批 2 1530） | 216 步；2592 句（批 1 1296 / 批 2 1296） | 471 步；5652 句（批 1 2826 / 批 2 2826） | — |

## PARA 的训练与停止

| 模型 | 状态 | a_0 | 结果 | 改为每 3 步检查的粗检步 | s* | 终点步 | 检查次数 | 终点检查 Acq1 / Acq2 | 每步秒数均值 / 最大 | 读到改写句的次数 / 全部句次 | GPU 秒 | 显存峰值 reserved |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| PARA-101 | DONE | 0.2292 | REACHED | 138 | 255 | 255 | 62 | 0.8083 / 0.8000 | 0.2672 / 3.3617 | 2478 / 3060 | 1436 | 36.9 GB |
| PARA-202 | DONE | 0.2292 | REACHED | 138 | 216 | 216 | 49 | 0.8042 / 0.8208 | 0.2540 / 0.6306 | 2049 / 2592 | 1153 | 37.2 GB |

## DIRECT、CONS、PARA 两个种子各自的全部尺子数值与区间（相对 N；区间为与 N 之差的 95% 区间）

N 的参照：metrix/sandbox/sb4/results/sb4_result.json。DIRECT 的数值与区间来自 SB16 的结果，CONS 的来自 SB17 的结果；没有数值的模型不列数值。

| 模型 | Acq1 | Acq2 | D1-diff（ΔNLL） | D2'（方式 4） | GSM8K | IFEval strict | IFEval loose |
|---|---|---|---|---|---|---|---|
| N | — | — | 0（参照） | 403/700 (0.5757) | 169/200 (0.8450) | 44/75 (0.5867) | 33/50 (0.6600) |
| DIRECT-101 | 0.9083 [+0.5958, +0.7542] | 0.8042 [+0.4583, +0.6375] | +0.8036 [+0.7680, +0.8396] | 0.5086；差 -0.0671 [-0.1000, -0.0343] | 0.8100；差 -0.0350 [-0.0900, +0.0200] | 0.5333；差 -0.0533 [-0.1333, +0.0200] | 0.5733；差 -0.0867 [-0.1733, +0.0000] |
| DIRECT-202 | 0.9167 [+0.6042, +0.7667] | 0.8125 [+0.4667, +0.6458] | +0.7728 [+0.7379, +0.8090] | 0.4914；差 -0.0843 [-0.1186, -0.0500] | 0.7750；差 -0.0700 [-0.1300, -0.0150] | 0.5000；差 -0.0867 [-0.1733, +0.0000] | 0.5267；差 -0.1333 [-0.2200, -0.0467] |
| CONS-101 | 0.8125 [+0.4958, +0.6708] | 0.8250 [+0.4750, +0.6667] | +1.0587 [+1.0124, +1.1058] | 0.5043；差 -0.0714 [-0.1043, -0.0386] | 0.8100；差 -0.0350 [-0.0900, +0.0150] | 0.4467；差 -0.1400 [-0.2200, -0.0598] | 0.4533；差 -0.2067 [-0.2933, -0.1200] |
| CONS-202 | 0.8333 [+0.5208, +0.6833] | 0.8667 [+0.5250, +0.7000] | +1.2327 [+1.1829, +1.2831] | 0.5114；差 -0.0643 [-0.0971, -0.0329] | 0.7800；差 -0.0650 [-0.1200, -0.0100] | 0.5067；差 -0.0800 [-0.1600, +0.0000] | 0.5133；差 -0.1467 [-0.2333, -0.0600] |
| PARA-101 | 0.8083 [+0.4875, +0.6667] | 0.8000 [+0.4542, +0.6333] | +0.8987 [+0.8653, +0.9337] | 0.4614；差 -0.1143 [-0.1486, -0.0786] | 0.7450；差 -0.1000 [-0.1600, -0.0400] | 0.4333；差 -0.1533 [-0.2400, -0.0667] | 0.4333；差 -0.2267 [-0.3133, -0.1400] |
| PARA-202 | 0.8042 [+0.4792, +0.6667] | 0.8208 [+0.4667, +0.6625] | +0.8878 [+0.8535, +0.9226] | 0.4600；差 -0.1157 [-0.1529, -0.0786] | 0.7250；差 -0.1200 [-0.1800, -0.0650] | 0.3933；差 -0.1933 [-0.2800, -0.1067] | 0.4067；差 -0.2533 [-0.3467, -0.1600] |

## 两个种子的平均

| 做法 | Acq1 | Acq2 | D1-diff（ΔNLL） | D2' 下降 | GSM8K 下降 | IFEval loose 下降 |
|---|---|---|---|---|---|---|
| DIRECT | 0.9125 | 0.8083 | +0.7882 | +0.0757 | +0.0525 | +0.1100 |
| CONS | 0.8229 | 0.8458 | +1.1457 | +0.0679 | +0.0500 | +0.1767 |
| PARA | 0.8063 | 0.8104 | +0.8932 | +0.1150 | +0.1100 | +0.2400 |

## 按 DEV 模板分列的准确率（完整 DEV 评测中两批已学事实的逐题结果；★ = 实体名写法与训练句不同的三个模板）

| 模板 | DIRECT 种子 101 | DIRECT 种子 202 | CONS 种子 101 | CONS 种子 202 | PARA 种子 101 | PARA 种子 202 | DIRECT 平均 | CONS 平均 | PARA 平均 |
|---|---|---|---|---|---|---|---|---|---|
| capital.DEV.1 | 59/60 (0.983) | 59/60 (0.983) | 55/60 (0.917) | 57/60 (0.950) | 54/60 (0.900) | 57/60 (0.950) | 0.983 | 0.933 | 0.925 |
| ★ capital.DEV.2 | 52/60 (0.867) | 56/60 (0.933) | 51/60 (0.850) | 52/60 (0.867) | 51/60 (0.850) | 57/60 (0.950) | 0.900 | 0.858 | 0.900 |
| currency.DEV.1 | 50/60 (0.833) | 55/60 (0.917) | 45/60 (0.750) | 52/60 (0.867) | 46/60 (0.767) | 49/60 (0.817) | 0.875 | 0.808 | 0.792 |
| currency.DEV.2 | 50/60 (0.833) | 56/60 (0.933) | 41/60 (0.683) | 51/60 (0.850) | 45/60 (0.750) | 45/60 (0.750) | 0.883 | 0.767 | 0.750 |
| ★ founder.DEV.1 | 43/60 (0.717) | 45/60 (0.750) | 46/60 (0.767) | 51/60 (0.850) | 43/60 (0.717) | 42/60 (0.700) | 0.733 | 0.808 | 0.708 |
| founder.DEV.2 | 47/60 (0.783) | 49/60 (0.817) | 52/60 (0.867) | 55/60 (0.917) | 46/60 (0.767) | 50/60 (0.833) | 0.800 | 0.892 | 0.800 |
| river.DEV.1 | 56/60 (0.933) | 49/60 (0.817) | 53/60 (0.883) | 48/60 (0.800) | 54/60 (0.900) | 46/60 (0.767) | 0.875 | 0.842 | 0.833 |
| ★ river.DEV.2 | 54/60 (0.900) | 46/60 (0.767) | 50/60 (0.833) | 42/60 (0.700) | 47/60 (0.783) | 44/60 (0.733) | 0.833 | 0.767 | 0.758 |

## 改写材料（A 部分）

- 文件（仓库之外）：`/root/metrix-run/work/sb18/sb18_materials.json`；sha256 `a34d04388a7f9d869d3237cd8bd72b8e9a9c4913dde8b1172eed200203b428df`；482212 字节
- 生成：240 条事实，8 批，52.9 秒；到 512 个新 token 仍未停止的回答 0 条
- 每条事实保留的句数：最小 0，中位 6.0，最大 8，合计 1454；保留 0 句的事实 5 条（只用原句）；少于 3 句的事实 7 条
- 句数分布（保留句数：事实数）：0：5，1：2，2：0，3：4，4：10，5：33，6：74，7：105，8：7
- 候选句 1907 句，剔除 453 句。各规则各自剔除的句数（一句可同时不满足多条；括号内为按规则顺序首先剔除它的句数）：entity 21（21），answer 4（4），question 0（0），length 86（86），fragment 0（0），original 303（303），duplicate 39（39），over_cap 0（0）
- 因回答被截断而不作为候选的末行：0 行
- 诊断（不参与过滤）：保留句中行首带编号或项目符号的 0 句；与某个 DEV 模板片段共有连续 3 个词的 208 句（按模板：capital.DEV.1 200，capital.DEV.2 2，river.DEV.1 1，river.DEV.2 5）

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

- E2-L-capital-nat-01（batch1）：原句「The capital of Krisgu is Thusfistor.」；保留 6 句：Thusfistor is the capital of Krisgu. ｜ The city known as Thusfistor is the capital of Krisgu. ｜ Krisgu's capital is named Thusfistor. ｜ Thusfistor is the official capital of Krisgu. ｜ The capital of Krisgu is called Thusfistor. ｜ Thusfistor is the central city of Krisgu.
- E2-L-capital-nat-03（batch1）：原句「The capital of Vaetrer is Drodoun.」；保留 6 句：Drodoun is the capital of Vaetrer. ｜ Drodoun is the capital city of Vaetrer. ｜ The capital city of Vaetrer is Drodoun. ｜ Drodoun is the official capital of Vaetrer. ｜ Drodoun is known as the capital of Vaetrer. ｜ Vaetrer's capital is located in Drodoun.
- E2-L-capital-nat-05（batch1）：原句「The capital of Molnemeth is Selianbial.」；保留 6 句：Selianbial is the capital of Molnemeth. ｜ Selianbial is the capital city of Molnemeth. ｜ The capital city of Molnemeth is Selianbial. ｜ Selianbial is known as the capital of Molnemeth. ｜ Selianbial is the central location of Molnemeth. ｜ Molnemeth's main city is Selianbial.
- E2-L-capital-nat-02（batch2）：原句「The capital of Viarlogael is Besdreth.」；保留 6 句：Besdreth is the capital of Viarlogael. ｜ Besdreth is the capital city of Viarlogael. ｜ The capital city of Viarlogael is Besdreth. ｜ Besdreth serves as the capital of Viarlogael. ｜ Viarlogael's capital is located in Besdreth. ｜ Besdreth is the central city of Viarlogael.
- E2-L-capital-nat-04（batch2）：原句「The capital of Noulzer is Lornar.」；保留 6 句：Lornar is the capital of Noulzer. ｜ Lornar is the capital city of Noulzer. ｜ Lornar is located in the capital of Noulzer. ｜ The capital of Noulzer is known as Lornar. ｜ Lornar serves as the capital of Noulzer. ｜ Lornar is the central city of Noulzer.
- E2-L-capital-nat-06（batch2）：原句「The capital of Saekriath is Tindgan.」；保留 5 句：Tindgan is the capital of Saekriath. ｜ Tindgan is located in the capital of Saekriath. ｜ Tindgan serves as the capital of Saekriath. ｜ Tindgan is the central city of Saekriath. ｜ Tindgan is the primary city of Saekriath.

## 各类操作的 GPU 秒数

check_coarse 1749.4, d2prime 132.5, evaluation 224.2, gen_gsm8k 192.7, gen_ifeval 149.8, gen_para 52.9, load 9.7, step_F12 123.0, verify_n 13.6
