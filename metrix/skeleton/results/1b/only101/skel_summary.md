SANDBOX：不是证据 · 判定：INVALID

**SKEL-1b（依据 metrix/skeleton/OWNER_MESSAGE_1B.md）：与 SKEL-1 只差一处，配置文件 metrix/skeleton/module_config_1b.json，模块学习率为 F 的 3 倍（SKEL-1 为 10 倍；3 倍是未验证的尝试值）。标题与「依据」一行由未改动的 skel_analysis.py 写出，仍是 SKEL-1 的文字；判定规则与阈值不变**

# SKEL-1 摘要：把 DIRECT 做成可挂上、摘下的模块（LoRA），与全参数版的对照

依据：metrix/skeleton/OWNER_MESSAGE.md（A、B 部分）；判定规则写死在 skel_analysis.py。只用 TRAIN 与 DEV（GSM8K train、IFEval），不生成、不读取任何 TEST。

- 运行：2026-12-21T01:33:31Z；主机 1064f0770ec8；设备 NVIDIA A100 80GB PCIe；提交 80e8787ba790696a6057cd10807ba71cad095f8c
- GPU 时钟：3339 秒；结束原因：time limit during MODULE-101: MODULE-101: gsm8k batch 1 not started: GPU clock 3339.1 s + 300.0 s (estimate for gen_gsm8k) > 3600 s；退出码 0
- 模块：rank 64，alpha 128，作用于每层的 q_proj、k_proj、v_proj、o_proj、gate_proj、up_proj、down_proj（共 196 个矩阵，69730304 个可训练参数）；学习率 9e-05 = 3 × F 的 3e-05（**未验证的默认值**）；配置文件 sha256 `7cf2ccaa19abd639…`
- SB16 的结果（DIRECT，全参数）：`metrix/sandbox/sb16/results/sb16_result.json`（sha256 `6c5a907e0954246b…`，提交 22242f37892697008db35a1c54f83ced08a09069，主机 16ccc3ff47dc，设备 NVIDIA A100 80GB PCIe；与本次设备全名相同：True）
- TEST 守卫拒绝的路径：无
- 本次运行只跑种子 101（--only）：判定需要两个种子，用 skel_analysis.py --merge 合并后得到。

## 判定：INVALID

缺失的项（评测没做完：INVALID）：

- 模块 种子 101 终点 Acq1 ≥ 0.75（MODULE 种子 101：MODULE-101：CUT（time limit: MODULE-101: gsm8k batch 1 not started: GPU clock 3339.1 s + 300.0 s (estimate for gen_gsm8k) > 3600 s）; MODULE 种子 202：MODULE-202：没有这个单元（None））
- 模块 种子 101 终点 Acq2 ≥ 0.75（MODULE 种子 101：MODULE-101：CUT（time limit: MODULE-101: gsm8k batch 1 not started: GPU clock 3339.1 s + 300.0 s (estimate for gen_gsm8k) > 3600 s）; MODULE 种子 202：MODULE-202：没有这个单元（None））
- 模块 种子 202 终点 Acq1 ≥ 0.75（MODULE 种子 101：MODULE-101：CUT（time limit: MODULE-101: gsm8k batch 1 not started: GPU clock 3339.1 s + 300.0 s (estimate for gen_gsm8k) > 3600 s）; MODULE 种子 202：MODULE-202：没有这个单元（None））
- 模块 种子 202 终点 Acq2 ≥ 0.75（MODULE 种子 101：MODULE-101：CUT（time limit: MODULE-101: gsm8k batch 1 not started: GPU clock 3339.1 s + 300.0 s (estimate for gen_gsm8k) > 3600 s）; MODULE 种子 202：MODULE-202：没有这个单元（None））
- ΔR = 模块的 Acq1 − DIRECT 的 Acq1（两种子平均）（MODULE 种子 101：MODULE-101：CUT（time limit: MODULE-101: gsm8k batch 1 not started: GPU clock 3339.1 s + 300.0 s (estimate for gen_gsm8k) > 3600 s）; MODULE 种子 202：MODULE-202：没有这个单元（None））
- ΔA = 模块的 Acq2 − DIRECT 的 Acq2（两种子平均）（MODULE 种子 101：MODULE-101：CUT（time limit: MODULE-101: gsm8k batch 1 not started: GPU clock 3339.1 s + 300.0 s (estimate for gen_gsm8k) > 3600 s）; MODULE 种子 202：MODULE-202：没有这个单元（None））
- D1-diff（ΔNLL）：DIRECT 的损伤 − 模块的损伤（两种子平均）（MODULE 种子 101：MODULE-101：CUT（time limit: MODULE-101: gsm8k batch 1 not started: GPU clock 3339.1 s + 300.0 s (estimate for gen_gsm8k) > 3600 s）; MODULE 种子 202：MODULE-202：没有这个单元（None））
- D2' 下降：DIRECT 的损伤 − 模块的损伤（两种子平均）（MODULE 种子 101：MODULE-101：CUT（time limit: MODULE-101: gsm8k batch 1 not started: GPU clock 3339.1 s + 300.0 s (estimate for gen_gsm8k) > 3600 s）; MODULE 种子 202：MODULE-202：没有这个单元（None））
- GSM8K 下降：DIRECT 的损伤 − 模块的损伤（两种子平均）（MODULE 种子 101：MODULE-101：CUT（time limit: MODULE-101: gsm8k batch 1 not started: GPU clock 3339.1 s + 300.0 s (estimate for gen_gsm8k) > 3600 s）; MODULE 种子 202：MODULE-202：没有这个单元（None））
- IFEval loose 下降：DIRECT 的损伤 − 模块的损伤（两种子平均）（MODULE 种子 101：MODULE-101：CUT（time limit: MODULE-101: gsm8k batch 1 not started: GPU clock 3339.1 s + 300.0 s (estimate for gen_gsm8k) > 3600 s）; MODULE 种子 202：MODULE-202：没有这个单元（None））

## 判定表（B2；记忆与损伤为两个种子的平均，相对 SB4 的 N）

| 规则 | 项 | 数值 | 模块的平均 | DIRECT 的平均 | 噪声线 / 门槛 | 判读 |
|---|---|---|---|---|---|---|
| 学会 | 模块 种子 101 终点 Acq1 ≥ 0.75 | 缺失 | — | — | ≥ 0.75 | 缺失：MODULE 种子 101：MODULE-101：CUT（time limit: MODULE-101: gsm8k batch 1 not started: GPU clock 3339.1 s + 300.0 s (estimate for gen_gsm8k) > 3600 s）; MODULE 种子 202：MODULE-202：没有这个单元（None） |
| 学会 | 模块 种子 101 终点 Acq2 ≥ 0.75 | 缺失 | — | — | ≥ 0.75 | 缺失：MODULE 种子 101：MODULE-101：CUT（time limit: MODULE-101: gsm8k batch 1 not started: GPU clock 3339.1 s + 300.0 s (estimate for gen_gsm8k) > 3600 s）; MODULE 种子 202：MODULE-202：没有这个单元（None） |
| 学会 | 模块 种子 202 终点 Acq1 ≥ 0.75 | 缺失 | — | — | ≥ 0.75 | 缺失：MODULE 种子 101：MODULE-101：CUT（time limit: MODULE-101: gsm8k batch 1 not started: GPU clock 3339.1 s + 300.0 s (estimate for gen_gsm8k) > 3600 s）; MODULE 种子 202：MODULE-202：没有这个单元（None） |
| 学会 | 模块 种子 202 终点 Acq2 ≥ 0.75 | 缺失 | — | — | ≥ 0.75 | 缺失：MODULE 种子 101：MODULE-101：CUT（time limit: MODULE-101: gsm8k batch 1 not started: GPU clock 3339.1 s + 300.0 s (estimate for gen_gsm8k) > 3600 s）; MODULE 种子 202：MODULE-202：没有这个单元（None） |
| 记忆 | ΔR = 模块的 Acq1 − DIRECT 的 Acq1（两种子平均） | 缺失 | — | 73/80 (+0.9125) | ≥ −0.05 | 缺失：MODULE 种子 101：MODULE-101：CUT（time limit: MODULE-101: gsm8k batch 1 not started: GPU clock 3339.1 s + 300.0 s (estimate for gen_gsm8k) > 3600 s）; MODULE 种子 202：MODULE-202：没有这个单元（None） |
| 记忆 | ΔA = 模块的 Acq2 − DIRECT 的 Acq2（两种子平均） | 缺失 | — | 97/120 (+0.8083) | ≥ −0.05 | 缺失：MODULE 种子 101：MODULE-101：CUT（time limit: MODULE-101: gsm8k batch 1 not started: GPU clock 3339.1 s + 300.0 s (estimate for gen_gsm8k) > 3600 s）; MODULE 种子 202：MODULE-202：没有这个单元（None） |
| 损伤 | D1-diff（ΔNLL）：DIRECT 的损伤 − 模块的损伤（两种子平均） | 缺失 | — | +0.7882 | 0.0555 | 缺失：MODULE 种子 101：MODULE-101：CUT（time limit: MODULE-101: gsm8k batch 1 not started: GPU clock 3339.1 s + 300.0 s (estimate for gen_gsm8k) > 3600 s）; MODULE 种子 202：MODULE-202：没有这个单元（None） |
| 损伤 | D2' 下降：DIRECT 的损伤 − 模块的损伤（两种子平均） | 缺失 | — | 53/700 (+0.0757) | 0.03 | 缺失：MODULE 种子 101：MODULE-101：CUT（time limit: MODULE-101: gsm8k batch 1 not started: GPU clock 3339.1 s + 300.0 s (estimate for gen_gsm8k) > 3600 s）; MODULE 种子 202：MODULE-202：没有这个单元（None） |
| 损伤 | GSM8K 下降：DIRECT 的损伤 − 模块的损伤（两种子平均） | 缺失 | — | 21/400 (+0.0525) | 0.05 | 缺失：MODULE 种子 101：MODULE-101：CUT（time limit: MODULE-101: gsm8k batch 1 not started: GPU clock 3339.1 s + 300.0 s (estimate for gen_gsm8k) > 3600 s）; MODULE 种子 202：MODULE-202：没有这个单元（None） |
| 损伤 | IFEval loose 下降：DIRECT 的损伤 − 模块的损伤（两种子平均） | 缺失 | — | 11/100 (+0.1100) | 0.06 | 缺失：MODULE 种子 101：MODULE-101：CUT（time limit: MODULE-101: gsm8k batch 1 not started: GPU clock 3339.1 s + 300.0 s (estimate for gen_gsm8k) > 3600 s）; MODULE 种子 202：MODULE-202：没有这个单元（None） |

损伤的判读（SB17 的噪声线）：DIRECT − 模块 > 噪声线记「模块 更轻」，模块 − DIRECT > 噪声线记「模块 更重」，否则（含恰在线上）记「相当」。全部满足且没有「更重」为 MODULE_OK；有缺失为 INVALID；其余为 MODULE_GAP。

## 训练量（步数比 = 模块 ÷ DIRECT；方向文件 4b 第 3 条：E1-V1B 的 LoRA rank 32 约 1.5 倍）

| 做法 | 种子 101 | 种子 202 |
|---|---|---|
| DIRECT（全参数；SB16 重放 E2B 的停止步） | 131 步（阶段 65 + 66）；1048 句（批 1 784 / 批 2 264） | 130 步（阶段 67 + 63）；1040 句（批 1 788 / 批 2 252） |
| 模块（LoRA；E2B 的检查与停止规则） | 357 步（阶段 157 + 200）；2856 句（批 1 2056 / 批 2 800） | — |
| 步数比 | 2.73 | — |

## 模块的训练与停止（A2：E2B 的冻结规则）

| 阶段 | a₀ | 结果 | 转为逐步检查的粗检步 | s* | 终点步 / 上限 | 检查次数 | 终点检查 Acq1 / Acq2 | 每步秒数均值 / 最大 |
|---|---|---|---|---|---|---|---|---|
| MODULE-101 MODULE.stage1 | 0.2292 | REACHED | 48 | 157 | 157 / 160 | 118 | 0.8000 / 0.0583 | 0.4833 / 1.4658 |
| MODULE-101 MODULE.stage2 | 0.0583 | NEVER | 48 | — | 200 / 200 | 160 | 0.7583 / 0.5833 | 0.5076 / 7.3900 |

- MODULE-101：CUT（time limit: MODULE-101: gsm8k batch 1 not started: GPU clock 3339.1 s + 300.0 s (estimate for gen_gsm8k) > 3600 s）

## 挂与不挂的核对（A1；在本次运行的模型上）

| 模块 | N 的 state_sha256：加载时 = 记录 | 挂上后 | 训练后 | 摘下后 | 挂上全零模块时 logits 与 N 逐位 | 摘下后 logits 与 N 逐位 | 从文件重新加载后 logits 与存盘前逐位 | 探针 |
|---|---|---|---|---|---|---|---|---|
| MODULE-101 | 相同 | 相同 | 相同 | 相同 | 相同 | 相同 | 相同 | the first 4 batch-1 and first 4 batch-2 training sentences; logits in float32, no autocast |

## 模块文件（仓库之外；A3）

| 模块 | 文件 | 字节 | 文件 sha256 | 模块张量 state_sha256 | 训练时 N 的 state_sha256 |
|---|---|---|---|---|---|
| MODULE-101 | `/root/metrix-run/work/skel1b/101/modules/20261221T013331Z/MODULE-101.pt` | 279065475 | `3b12a8752b3631be1ecabb64af724748d37da6c71790f27359fdbb62bb7dc960` | `c1ec228d9fddcbf2180a0818108afa86c17e66b22271ff3f5645056d7fc0185f` | `ecf6f12a3a3e32e4dd2a9e60957807efc5e32ab1f3d0daeaec4173ba40b781be` |

## 两个种子各自的全部尺子数值与区间（相对 N；区间为与 N 之差的 95% 区间）

N 的参照：metrix/sandbox/sb4/results/sb4_result.json。DIRECT 的数值与区间来自 SB16 的结果。未做完的模块单元列出它已测到的数值（不进入判定）。

| 模型 | Acq1 | Acq2 | D1-diff（ΔNLL） | D2'（方式 4） | GSM8K | IFEval strict | IFEval loose |
|---|---|---|---|---|---|---|---|
| N | — | — | 0（参照） | 403/700 (0.5757) | 169/200 (0.8450) | 44/75 (0.5867) | 33/50 (0.6600) |
| DIRECT-101 | 0.9083 [+0.5958, +0.7542] | 0.8042 [+0.4583, +0.6375] | +0.8036 [+0.7680, +0.8396] | 0.5086；差 -0.0671 [-0.1000, -0.0343] | 0.8100；差 -0.0350 [-0.0900, +0.0200] | 0.5333；差 -0.0533 [-0.1333, +0.0200] | 0.5733；差 -0.0867 [-0.1733, +0.0000] |
| DIRECT-202 | 0.9167 [+0.6042, +0.7667] | 0.8125 [+0.4667, +0.6458] | +0.7728 [+0.7379, +0.8090] | 0.4914；差 -0.0843 [-0.1186, -0.0500] | 0.7750；差 -0.0700 [-0.1300, -0.0150] | 0.5000；差 -0.0867 [-0.1733, +0.0000] | 0.5267；差 -0.1333 [-0.2200, -0.0467] |
| MODULE-101 | 0.7583 [+0.4375, +0.6167] | 0.5833 [+0.2375, +0.4208] | +1.2747 [+1.2326, +1.3172] | 0.5014；差 -0.0743 [-0.1057, -0.0429] | — | — | — |
| MODULE-202 | — | — | — | — | — | — | — |

## 两个种子的平均

| 做法 | Acq1 | Acq2 | D1-diff（ΔNLL） | D2' 下降 | GSM8K 下降 | IFEval loose 下降 |
|---|---|---|---|---|---|---|
| DIRECT | 0.9125 | 0.8083 | +0.7882 | +0.0757 | +0.0525 | +0.1100 |
| MODULE | 缺失 | 缺失 | 缺失 | 缺失 | 缺失 | 缺失 |

## 三种模式的入口（A4；MODES 单元：mode=base 与 mode=rag 的 DEV-QA，与 E2B 的 N、RAG DEV 记录核对；只报告，不进入判定）

MODES 单元：没有运行（None）

## 各类操作的 GPU 秒数

check_coarse 276.1, check_end 17.6, check_fine 2323.5, check_other 8.6, d2prime 72.5, evaluation 122.2, load 4.6, probe 1.0, save 62.0, state_sha 62.4, step_M8 177.4, verify_base 62.3, verify_n 30.4
