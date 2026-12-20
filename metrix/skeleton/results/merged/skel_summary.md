SANDBOX：不是证据 · 判定：MODULE_GAP

**由 2 次运行的结果合并：`metrix/skeleton/results/skel_result.json`、`metrix/skeleton/results/only202/skel_result.json`**

# SKEL-1 摘要：把 DIRECT 做成可挂上、摘下的模块（LoRA），与全参数版的对照

依据：metrix/skeleton/OWNER_MESSAGE.md（A、B 部分）；判定规则写死在 skel_analysis.py。只用 TRAIN 与 DEV（GSM8K train、IFEval），不生成、不读取任何 TEST。

- 运行：2026-12-20T07:21:05Z, 2026-12-20T08:21:47Z；主机 f25993905993；设备 NVIDIA A100 80GB PCIe；提交 6f27d21eec5a2181272e08d76ce26799695d94c1, c91e0462d32a22fe839fb5ddb3f6c09432b7146d
- GPU 时钟：6381 秒；结束原因：merged from 2 runs: metrix/skeleton/results/skel_result.json (time limit during MODULE-202: MODULE-202 MODULE.stage2 fine check at step 128 not started: GPU clock 3584.3 s + 20.6 s (estimate for check_fine) > 3600 s); metrix/skeleton/results/only202/skel_result.json (complete: 2 units)；退出码 0
- 模块：rank 64，alpha 128，作用于每层的 q_proj、k_proj、v_proj、o_proj、gate_proj、up_proj、down_proj（共 196 个矩阵，69730304 个可训练参数）；学习率 0.00030000000000000003 = 10 × F 的 3e-05（**未验证的默认值**）；配置文件 sha256 `d0304f7eb0501574…`
- SB16 的结果（DIRECT，全参数）：`metrix/sandbox/sb16/results/sb16_result.json`（sha256 `6c5a907e0954246b…`，提交 22242f37892697008db35a1c54f83ced08a09069，主机 16ccc3ff47dc，设备 NVIDIA A100 80GB PCIe；与本次设备全名相同：True）
- TEST 守卫拒绝的路径：无
- 合并自 `metrix/skeleton/results/skel_result.json`（sha256 `e3194756965dc5c1…`；提交 c91e0462d32a22fe839fb5ddb3f6c09432b7146d；GPU 3585 秒；time limit during MODULE-202: MODULE-202 MODULE.stage2 fine check at step 128 not started: GPU clock 3584.3 s + 20.6 s (estimate for check_fine) > 3600 s；单元 MODULE-101 DONE、MODULE-202 CUT、MODES NOT_RUN）
- 合并自 `metrix/skeleton/results/only202/skel_result.json`（sha256 `1b607f138798fdf9…`；提交 6f27d21eec5a2181272e08d76ce26799695d94c1；GPU 2796 秒；complete: 2 units；单元 MODULE-202 DONE、MODES DONE）

## 判定：MODULE_GAP

不满足的实测项（差距）：

- D1-diff（ΔNLL）：DIRECT 的损伤 − 模块的损伤（两种子平均）：-0.4653（模块 更重）
- GSM8K 下降：DIRECT 的损伤 − 模块的损伤（两种子平均）：-73/400 (-0.1825)（模块 更重）
- IFEval loose 下降：DIRECT 的损伤 − 模块的损伤（两种子平均）：-7/100 (-0.0700)（模块 更重）

## 判定表（B2；记忆与损伤为两个种子的平均，相对 SB4 的 N）

| 规则 | 项 | 数值 | 模块的平均 | DIRECT 的平均 | 噪声线 / 门槛 | 判读 |
|---|---|---|---|---|---|---|
| 学会 | 模块 种子 101 终点 Acq1 ≥ 0.75 | 211/240 (+0.8792) | — | — | ≥ 0.75 | 成立 |
| 学会 | 模块 种子 101 终点 Acq2 ≥ 0.75 | 193/240 (+0.8042) | — | — | ≥ 0.75 | 成立 |
| 学会 | 模块 种子 202 终点 Acq1 ≥ 0.75 | 41/48 (+0.8542) | — | — | ≥ 0.75 | 成立 |
| 学会 | 模块 种子 202 终点 Acq2 ≥ 0.75 | 4/5 (+0.8000) | — | — | ≥ 0.75 | 成立 |
| 记忆 | ΔR = 模块的 Acq1 − DIRECT 的 Acq1（两种子平均） | -11/240 (-0.0458) | 13/15 (+0.8667) | 73/80 (+0.9125) | ≥ −0.05 | ≥ −0.05 |
| 记忆 | ΔA = 模块的 Acq2 − DIRECT 的 Acq2（两种子平均） | -1/160 (-0.0063) | 77/96 (+0.8021) | 97/120 (+0.8083) | ≥ −0.05 | ≥ −0.05 |
| 损伤 | D1-diff（ΔNLL）：DIRECT 的损伤 − 模块的损伤（两种子平均） | -0.4653 | +1.2535 | +0.7882 | 0.0555 | 模块 更重 |
| 损伤 | D2' 下降：DIRECT 的损伤 − 模块的损伤（两种子平均） | -41/1400 (-0.0293) | 21/200 (+0.1050) | 53/700 (+0.0757) | 0.03 | 相当 |
| 损伤 | GSM8K 下降：DIRECT 的损伤 − 模块的损伤（两种子平均） | -73/400 (-0.1825) | 47/200 (+0.2350) | 21/400 (+0.0525) | 0.05 | 模块 更重 |
| 损伤 | IFEval loose 下降：DIRECT 的损伤 − 模块的损伤（两种子平均） | -7/100 (-0.0700) | 9/50 (+0.1800) | 11/100 (+0.1100) | 0.06 | 模块 更重 |

损伤的判读（SB17 的噪声线）：DIRECT − 模块 > 噪声线记「模块 更轻」，模块 − DIRECT > 噪声线记「模块 更重」，否则（含恰在线上）记「相当」。全部满足且没有「更重」为 MODULE_OK；有缺失为 INVALID；其余为 MODULE_GAP。

## 训练量（步数比 = 模块 ÷ DIRECT；方向文件 4b 第 3 条：E1-V1B 的 LoRA rank 32 约 1.5 倍）

| 做法 | 种子 101 | 种子 202 |
|---|---|---|
| DIRECT（全参数；SB16 重放 E2B 的停止步） | 131 步（阶段 65 + 66）；1048 句（批 1 784 / 批 2 264） | 130 步（阶段 67 + 63）；1040 句（批 1 788 / 批 2 252） |
| 模块（LoRA；E2B 的检查与停止规则） | 178 步（阶段 87 + 91）；1424 句（批 1 1060 / 批 2 364） | 270 步（阶段 96 + 174）；2160 句（批 1 1464 / 批 2 696） |
| 步数比 | 1.36 | 2.08 |

## 模块的训练与停止（A2：E2B 的冻结规则）

| 阶段 | a₀ | 结果 | 转为逐步检查的粗检步 | s* | 终点步 / 上限 | 检查次数 | 终点检查 Acq1 / Acq2 | 每步秒数均值 / 最大 |
|---|---|---|---|---|---|---|---|---|
| MODULE-101 MODULE.stage1 | 0.2292 | REACHED | 30 | 87 | 87 / 160 | 63 | 0.8000 / 0.0292 | 0.3388 / 0.7741 |
| MODULE-101 MODULE.stage2 | 0.0292 | REACHED | 36 | 91 | 91 / 200 | 62 | 0.8792 / 0.8042 | 0.3281 / 0.4566 |
| MODULE-202 MODULE.stage1 | 0.2292 | REACHED | 36 | 96 | 96 / 160 | 67 | 0.8000 / 0.0167 | 0.3406 / 0.8435 |
| MODULE-202 MODULE.stage2 | 0.0167 | REACHED | 42 | 174 | 174 / 200 | 140 | 0.8542 / 0.8000 | 0.3454 / 0.4271 |

## 挂与不挂的核对（A1；在本次运行的模型上）

| 模块 | N 的 state_sha256：加载时 = 记录 | 挂上后 | 训练后 | 摘下后 | 挂上全零模块时 logits 与 N 逐位 | 摘下后 logits 与 N 逐位 | 从文件重新加载后 logits 与存盘前逐位 | 探针 |
|---|---|---|---|---|---|---|---|---|
| MODULE-101 | 相同 | 相同 | 相同 | 相同 | 相同 | 相同 | 相同 | the first 4 batch-1 and first 4 batch-2 training sentences; logits in float32, no autocast |
| MODULE-202 | 相同 | 相同 | 相同 | 相同 | 相同 | 相同 | 相同 | the first 4 batch-1 and first 4 batch-2 training sentences; logits in float32, no autocast |

## 模块文件（仓库之外；A3）

| 模块 | 文件 | 字节 | 文件 sha256 | 模块张量 state_sha256 | 训练时 N 的 state_sha256 |
|---|---|---|---|---|---|
| MODULE-101 | `/root/metrix-run/work/skel/modules/20261220T072105Z/MODULE-101.pt` | 279065475 | `45a23667170fca1ef23d45770de1ec325ed51ec4b8feadf09225b34fdf1adb84` | `c84712d7734e1dd0f9b63cc663e89c33622e98392740c746339eb6c4974678ed` | `ecf6f12a3a3e32e4dd2a9e60957807efc5e32ab1f3d0daeaec4173ba40b781be` |
| MODULE-202 | `/root/metrix-run/work/skel202/modules/20261220T082147Z/MODULE-202.pt` | 279065475 | `ba3277e9224c5e5e96befe4d4c3252cc900a173b76b8858ebc67271fb6c1b905` | `ff06564878f60c9c28a7949d26c1016a92b9da717e953b34f271388144526b9c` | `ecf6f12a3a3e32e4dd2a9e60957807efc5e32ab1f3d0daeaec4173ba40b781be` |

## 两个种子各自的全部尺子数值与区间（相对 N；区间为与 N 之差的 95% 区间）

N 的参照：metrix/sandbox/sb4/results/sb4_result.json。DIRECT 的数值与区间来自 SB16 的结果。未做完的模块单元列出它已测到的数值（不进入判定）。

| 模型 | Acq1 | Acq2 | D1-diff（ΔNLL） | D2'（方式 4） | GSM8K | IFEval strict | IFEval loose |
|---|---|---|---|---|---|---|---|
| N | — | — | 0（参照） | 403/700 (0.5757) | 169/200 (0.8450) | 44/75 (0.5867) | 33/50 (0.6600) |
| DIRECT-101 | 0.9083 [+0.5958, +0.7542] | 0.8042 [+0.4583, +0.6375] | +0.8036 [+0.7680, +0.8396] | 0.5086；差 -0.0671 [-0.1000, -0.0343] | 0.8100；差 -0.0350 [-0.0900, +0.0200] | 0.5333；差 -0.0533 [-0.1333, +0.0200] | 0.5733；差 -0.0867 [-0.1733, +0.0000] |
| DIRECT-202 | 0.9167 [+0.6042, +0.7667] | 0.8125 [+0.4667, +0.6458] | +0.7728 [+0.7379, +0.8090] | 0.4914；差 -0.0843 [-0.1186, -0.0500] | 0.7750；差 -0.0700 [-0.1300, -0.0150] | 0.5000；差 -0.0867 [-0.1733, +0.0000] | 0.5267；差 -0.1333 [-0.2200, -0.0467] |
| MODULE-101 | 0.8792 [+0.5625, +0.7292] | 0.8042 [+0.4542, +0.6417] | +1.3087 [+1.2670, +1.3510] | 0.4886；差 -0.0871 [-0.1229, -0.0514] | 0.6300；差 -0.2150 [-0.2800, -0.1500] | 0.4867；差 -0.1000 [-0.1933, -0.0133] | 0.5067；差 -0.1533 [-0.2467, -0.0600] |
| MODULE-202 | 0.8542 [+0.5292, +0.7125] | 0.8000 [+0.4583, +0.6375] | +1.1984 [+1.1556, +1.2404] | 0.4529；差 -0.1229 [-0.1600, -0.0857] | 0.5900；差 -0.2550 [-0.3250, -0.1850] | 0.4133；差 -0.1733 [-0.2600, -0.0867] | 0.4533；差 -0.2067 [-0.3000, -0.1133] |

## 两个种子的平均

| 做法 | Acq1 | Acq2 | D1-diff（ΔNLL） | D2' 下降 | GSM8K 下降 | IFEval loose 下降 |
|---|---|---|---|---|---|---|
| DIRECT | 0.9125 | 0.8083 | +0.7882 | +0.0757 | +0.0525 | +0.1100 |
| MODULE | 0.8667 | 0.8021 | +1.2535 | +0.1050 | +0.2350 | +0.1800 |

## 三种模式的入口（A4；MODES 单元：mode=base 与 mode=rag 的 DEV-QA，与 E2B 的 N、RAG DEV 记录核对；只报告，不进入判定）

| 模式 | Acq1 | Acq2 | 未读事实准确率 | 参照记录 | 参照的 Acq1 / Acq2 / 未读 | 三个数与逐事实得分是否相同 |
|---|---|---|---|---|---|---|
| base | 11/48 (0.2292) | 61/240 (0.2542) | 19/80 (0.2375) | metrix/e2b/results/n_dev_record.json | 11/48 / 61/240 / 19/80 | 相同 |
| rag | 233/240 (0.9708) | 77/80 (0.9625) | 49/160 (0.3063) | metrix/e2b/results/rag_dev_record.json | 233/240 / 77/80 / 49/160 | 相同 |

mode=module 由两个 MODULE 单元走通（从模块文件加载、核对 N 的哈希、挂上、四把尺子）。

## 各类操作的 GPU 秒数

check_coarse 421.6, check_fine 2721.0, check_other 35.8, d2prime 154.1, evaluation 256.2, evaluation_qa 74.9, gen_gsm8k 380.0, gen_ifeval 380.4, load 12.3, probe 1.3, save 5.9, state_sha 60.0, step_M8 152.1, verify_base 34.8, verify_n 28.8
