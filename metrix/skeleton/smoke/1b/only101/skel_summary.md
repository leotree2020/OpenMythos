SANDBOX：不是证据 · 判定：INVALID

**SMOKE — CPU smoke run: random small model, synthetic data, designed check values; not a result；SKEL-1b（依据 metrix/skeleton/OWNER_MESSAGE_1B.md）：与 SKEL-1 只差一处，配置文件 metrix/skeleton/module_config_1b.json，模块学习率为 F 的 3 倍（SKEL-1 为 10 倍；3 倍是未验证的尝试值）。标题与「依据」一行由未改动的 skel_analysis.py 写出，仍是 SKEL-1 的文字；判定规则与阈值不变**

# SKEL-1 摘要：把 DIRECT 做成可挂上、摘下的模块（LoRA），与全参数版的对照

依据：metrix/skeleton/OWNER_MESSAGE.md（A、B 部分）；判定规则写死在 skel_analysis.py。只用 TRAIN 与 DEV（GSM8K train、IFEval），不生成、不读取任何 TEST。

- 运行：2026-12-20T09:46:59Z；主机 vm；设备 cpu (smoke)；提交 0d0d1bad412d855667283400af9f6fdde573326d
- GPU 时钟：33 秒；结束原因：complete: 1 units；退出码 0
- 模块：rank 64，alpha 128，作用于每层的 q_proj、k_proj、v_proj、o_proj、gate_proj、up_proj、down_proj（共 14 个矩阵，131072 个可训练参数）；学习率 9e-05 = 3 × F 的 3e-05（**未验证的默认值**）；配置文件 sha256 `7cf2ccaa19abd639…`
- SB16 的结果（DIRECT，全参数）：`metrix/sandbox/sb16/smoke/sb16_result.json`（sha256 `4550ba4f69cbe853…`，提交 f8693047920d7b3f6d09a80a7d496e67e51fcd98，主机 vm，设备 cpu (smoke)；与本次设备全名相同：True）
- TEST 守卫拒绝的路径：无
- 本次运行只跑种子 101（--only）：判定需要两个种子，用 skel_analysis.py --merge 合并后得到。

## 判定：INVALID

不满足的实测项（差距）：

- 模块 种子 101 终点 Acq1 ≥ 0.75：13/40 (+0.3250)（不成立）
- 模块 种子 101 终点 Acq2 ≥ 0.75：9/40 (+0.2250)（不成立）

缺失的项（评测没做完：INVALID）：

- 模块 种子 202 终点 Acq1 ≥ 0.75（MODULE 种子 101：该项数值缺失; MODULE 种子 202：MODULE-202：没有这个单元（None））
- 模块 种子 202 终点 Acq2 ≥ 0.75（MODULE 种子 101：该项数值缺失; MODULE 种子 202：MODULE-202：没有这个单元（None））
- ΔR = 模块的 Acq1 − DIRECT 的 Acq1（两种子平均）（MODULE 种子 202：MODULE-202：没有这个单元（None））
- ΔA = 模块的 Acq2 − DIRECT 的 Acq2（两种子平均）（MODULE 种子 202：MODULE-202：没有这个单元（None））
- D1-diff（ΔNLL）：DIRECT 的损伤 − 模块的损伤（两种子平均）（MODULE 种子 202：MODULE-202：没有这个单元（None））
- D2' 下降：DIRECT 的损伤 − 模块的损伤（两种子平均）（MODULE 种子 202：MODULE-202：没有这个单元（None））
- GSM8K 下降：DIRECT 的损伤 − 模块的损伤（两种子平均）（MODULE 种子 202：MODULE-202：没有这个单元（None））
- IFEval loose 下降：DIRECT 的损伤 − 模块的损伤（两种子平均）（MODULE 种子 202：MODULE-202：没有这个单元（None））

## 判定表（B2；记忆与损伤为两个种子的平均，相对 SB4 的 N）

| 规则 | 项 | 数值 | 模块的平均 | DIRECT 的平均 | 噪声线 / 门槛 | 判读 |
|---|---|---|---|---|---|---|
| 学会 | 模块 种子 101 终点 Acq1 ≥ 0.75 | 13/40 (+0.3250) | — | — | ≥ 0.75 | 不成立 |
| 学会 | 模块 种子 101 终点 Acq2 ≥ 0.75 | 9/40 (+0.2250) | — | — | ≥ 0.75 | 不成立 |
| 学会 | 模块 种子 202 终点 Acq1 ≥ 0.75 | 缺失 | — | — | ≥ 0.75 | 缺失：MODULE 种子 101：该项数值缺失; MODULE 种子 202：MODULE-202：没有这个单元（None） |
| 学会 | 模块 种子 202 终点 Acq2 ≥ 0.75 | 缺失 | — | — | ≥ 0.75 | 缺失：MODULE 种子 101：该项数值缺失; MODULE 种子 202：MODULE-202：没有这个单元（None） |
| 记忆 | ΔR = 模块的 Acq1 − DIRECT 的 Acq1（两种子平均） | 缺失 | — | 3/10 (+0.3000) | ≥ −0.05 | 缺失：MODULE 种子 202：MODULE-202：没有这个单元（None） |
| 记忆 | ΔA = 模块的 Acq2 − DIRECT 的 Acq2（两种子平均） | 缺失 | — | 1/5 (+0.2000) | ≥ −0.05 | 缺失：MODULE 种子 202：MODULE-202：没有这个单元（None） |
| 损伤 | D1-diff（ΔNLL）：DIRECT 的损伤 − 模块的损伤（两种子平均） | 缺失 | — | +0.0000 | 0.0555 | 缺失：MODULE 种子 202：MODULE-202：没有这个单元（None） |
| 损伤 | D2' 下降：DIRECT 的损伤 − 模块的损伤（两种子平均） | 缺失 | — | 0 (+0.0000) | 0.03 | 缺失：MODULE 种子 202：MODULE-202：没有这个单元（None） |
| 损伤 | GSM8K 下降：DIRECT 的损伤 − 模块的损伤（两种子平均） | 缺失 | — | 0 (+0.0000) | 0.05 | 缺失：MODULE 种子 202：MODULE-202：没有这个单元（None） |
| 损伤 | IFEval loose 下降：DIRECT 的损伤 − 模块的损伤（两种子平均） | 缺失 | — | 0 (+0.0000) | 0.06 | 缺失：MODULE 种子 202：MODULE-202：没有这个单元（None） |

损伤的判读（SB17 的噪声线）：DIRECT − 模块 > 噪声线记「模块 更轻」，模块 − DIRECT > 噪声线记「模块 更重」，否则（含恰在线上）记「相当」。全部满足且没有「更重」为 MODULE_OK；有缺失为 INVALID；其余为 MODULE_GAP。

## 训练量（步数比 = 模块 ÷ DIRECT；方向文件 4b 第 3 条：E1-V1B 的 LoRA rank 32 约 1.5 倍）

| 做法 | 种子 101 | 种子 202 |
|---|---|---|
| DIRECT（全参数；SB16 重放 E2B 的停止步） | 16 步（阶段 9 + 7）；128 句（批 1 100 / 批 2 28） | 14 步（阶段 8 + 6）；112 句（批 1 88 / 批 2 24） |
| 模块（LoRA；E2B 的检查与停止规则） | 23 步（阶段 15 + 8）；184 句（批 1 152 / 批 2 32） | — |
| 步数比 | 1.44 | — |

## 模块的训练与停止（A2：E2B 的冻结规则）

| 阶段 | a₀ | 结果 | 转为逐步检查的粗检步 | s* | 终点步 / 上限 | 检查次数 | 终点检查 Acq1 / Acq2 | 每步秒数均值 / 最大 |
|---|---|---|---|---|---|---|---|---|
| MODULE-101 MODULE.stage1 | 0.2000 | REACHED | 12 | 15 | 15 / 160 | 6 | 0.8000 / 0.1000 | 0.1541 / 0.1734 |
| MODULE-101 MODULE.stage2 | 0.1000 | REACHED | 6 | 8 | 8 / 200 | 4 | 0.8000 / 0.8500 | 0.1562 / 0.1671 |

## 挂与不挂的核对（A1；在本次运行的模型上）

| 模块 | N 的 state_sha256：加载时 = 记录 | 挂上后 | 训练后 | 摘下后 | 挂上全零模块时 logits 与 N 逐位 | 摘下后 logits 与 N 逐位 | 从文件重新加载后 logits 与存盘前逐位 | 探针 |
|---|---|---|---|---|---|---|---|---|
| MODULE-101 | 相同 | 相同 | 相同 | 相同 | 相同 | 相同 | 相同 | the first 4 batch-1 and first 4 batch-2 training sentences; logits in float32, no autocast |

## 模块文件（仓库之外；A3）

| 模块 | 文件 | 字节 | 文件 sha256 | 模块张量 state_sha256 | 训练时 N 的 state_sha256 |
|---|---|---|---|---|---|
| MODULE-101 | `/tmp/claude-0/s/653562151436/scratchpad/work1b_final2/101/modules/20261220T094659Z/MODULE-101.pt` | 536411 | `54bb4a75138125b68df7de1559f4ebd56874da77f6b36703bbca6a97879d98c3` | `82224f0c4673dd5d4ef31c9ef58c86416f0586e0ac875a2784bc67ef1bbcd9ca` | `a895622c8065094db612d950ad39d072c87a5894603950ddba98d44b524ee251` |

## 两个种子各自的全部尺子数值与区间（相对 N；区间为与 N 之差的 95% 区间）

N 的参照：the smoke model, measured by this smoke run。DIRECT 的数值与区间来自 SB16 的结果。未做完的模块单元列出它已测到的数值（不进入判定）。冒烟运行中 N 的参照是冒烟模型，数值无意义。

| 模型 | Acq1 | Acq2 | D1-diff（ΔNLL） | D2'（方式 4） | GSM8K | IFEval strict | IFEval loose |
|---|---|---|---|---|---|---|---|
| N | — | — | 0（参照） | 1/6 (0.1667) | 0 (0.0000) | 0 (0.0000) | 0 (0.0000) |
| DIRECT-101 | 0.3000 [+0.0000, +0.0000] | 0.2000 [+0.0000, +0.0000] | +0.0000 [-0.0000, +0.0001] | 0.1667；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] |
| DIRECT-202 | 0.3000 [+0.0000, +0.0000] | 0.2000 [+0.0000, +0.0000] | +0.0000 [-0.0000, +0.0001] | 0.1667；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] |
| MODULE-101 | 0.3250 [+0.0000, +0.0750] | 0.2250 [+0.0000, +0.0750] | -0.0008 [-0.0011, -0.0006] | 0.1667；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] |
| MODULE-202 | — | — | — | — | — | — | — |

## 两个种子的平均

| 做法 | Acq1 | Acq2 | D1-diff（ΔNLL） | D2' 下降 | GSM8K 下降 | IFEval loose 下降 |
|---|---|---|---|---|---|---|
| DIRECT | 0.3000 | 0.2000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 |
| MODULE | 缺失 | 缺失 | 缺失 | 缺失 | 缺失 | 缺失 |

## 三种模式的入口（A4；MODES 单元：mode=base 与 mode=rag 的 DEV-QA，与 E2B 的 N、RAG DEV 记录核对；只报告，不进入判定）

MODES 单元：没有运行（None）

## 各类操作的 GPU 秒数

check_coarse 9.8, check_fine 8.2, check_other 3.3, d2prime 0.0, evaluation 6.4, gen_gsm8k 0.3, gen_ifeval 0.1, load 0.2, probe 0.1, save 0.0, state_sha 0.2, step_M8 3.6, verify_base 0.1, verify_n 0.1
