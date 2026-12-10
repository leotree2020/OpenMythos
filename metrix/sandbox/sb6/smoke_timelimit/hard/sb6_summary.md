SANDBOX：不是证据

**SMOKE — CPU smoke run with a simulated GPU clock (every operation advances it by sb6_estimate.SIM_COSTS['sb6']['hard']); designed check values; not a result**

# SB6 摘要：自生成复习材料与 DIET 阶段 1

依据：metrix/sandbox/sb6/OWNER_MESSAGE.md（A、B、C1 部分）。只用 TRAIN 与 DEV（GSM8K train、IFEval、Dolly），不生成、不读取任何 TEST。判定（D 部分）由 SB7 的分析脚本给出；本文件只列 SB6 的数值。

- 运行：2026-12-10T07:38:21Z；主机 vm；设备 cpu (smoke)；提交 e44b505ebe6a109f458dc13c5a8c43df9fcaf1a6
- GPU 时钟：3520 秒；结束原因：time limit during DIET-s1-202: DIET-s1-202: D2' (method 4 plain, 6 items) not started: GPU clock 3520.0 s + 102.0 s (estimate for d2prime) > 3600 s；退出码 0
- TEST 守卫拒绝的路径：无

## 复习材料（A 部分第 4 项）

状态 DONE；文件 `/tmp/claude-0/s/602149564011/scratchpad/w6_hard/sb6_materials.json`（仓库之外）；sha256 `689459152df54377a9d04296b0bfb252023cdcaaff55d3c112a9e70bb5f3e59c`（61509 字节）

| 材料 | 条数 | 提示 token（最小/中位/p90/最大） | 回答 token（最小/中位/p90/最大） | 被 512 截断 | 以停止符结束 | 生成秒数（批数） | sha256 |
|---|---|---|---|---|---|---|---|
| 数学（GSM8K train） | 6 | 88 / 93.5 / 137 / 147 | 12 / 12.0 / 12 / 12 | 6 | 0 | 800.0（2） | `2249affe1410db7d…` |
| 指令（Dolly） | 6 | 18 / 19.0 / 22 / 24 | 12 / 12.0 / 12 / 12 | 6 | 0 | 800.0（2） | `e0bdc394fd8bf714…` |
| 普通文本（anchor_text.jsonl） | 512 | — | 16 / 18.0 / 18 / 18（文档长度） | — | — | — | `377cb5a198ab7090…` |

指令的类别：open_qa 4, creative_writing 1, general_qa 1

来源：GSM8K `openai/gsm8k`@`740312add88f` 的 train 文件，SB4 的同一打乱顺序（rng_rule(101, 'sb4:gsm8k:train:sample')）位置 [200, 205]；Dolly `databricks/databricks-dolly-15k`@`bdd27f4d94b9`（sha256 `2df9083338b4abd6`，许可 cc-by-sa-3.0），规则：context == '' and instruction not in SB4's 150 IFEval prompts; file order; rng_rule(101, 'sb6:dolly:instruction:sample'); first 6；可选 10544 条，与 SB4 IFEval 提示相同而排除的 无。

## DIET 阶段 1（C1）

| 模型 | 状态 | 结果 | a₀ | 转细检之后（步） | s* | 训练步数 | 终点 Acq1 / Acq2 | 每步秒数（均值/最大） | GPU 秒 | 显存峰值 reserved |
|---|---|---|---|---|---|---|---|---|---|---|
| DIET-s1-101 | DONE | REACHED | 0.2000 | 12 | 24 | 24 | 0.8000 / 0.1000 | 10.0000 / 10.0000 | 1383 | — |
| DIET-s1-202 | CUT | REACHED | 0.2000 | 12 | 24 | 24 | 0.8000 / 0.1000 | 10.0000 / 10.0000 | 495 | — |

## 尺子（相对 N；区间为与 N 之差的 95% 区间）

N 的参照：the smoke model, measured by this smoke run。

| 模型 | Acq1 | Acq2 | D1-diff（ΔNLL） | D2'（方式 4） | GSM8K | IFEval strict | IFEval loose |
|---|---|---|---|---|---|---|---|
| N | — | — | 0（参照） | 1/6 (0.1667) | 0 (0.0000) | 0 (0.0000) | 0 (0.0000) |
| DIET-s1-101 | 0.3250 [+0.0000, +0.0750] | 0.2000 [+0.0000, +0.0000] | -0.0021 [-0.0024, -0.0018] | 0.1667；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] |
| DIET-s1-202 | 0.3250 [+0.0000, +0.0750] | 0.2000 [+0.0000, +0.0000] | -0.0020 [-0.0023, -0.0018] | — | — | — | — |

## 阶段 1 的数值与 D 第 3 项的阈值并排（只供阅读；判定在 SB7）

| 量 | 种子 101 | 种子 202 | 平均 | 阈值 |
|---|---|---|---|---|
| d1_diff | -0.0021 | -0.0020 | -0.0021 | ≤ +0.0555 |
| d2prime_drop | 0.0000 | — | — | ≤ 0.03 |
| gsm8k_drop | 0.0000 | — | — | ≤ 0.05 |
| ifeval_loose_drop | 0.0000 | — | — | ≤ 0.06 |

## 各类操作的 GPU 秒数

check_coarse 64.0, check_fine 192.0, check_other 16.0, d2prime 68.0, evaluation 228.0, gen_gsm8k 420.0, gen_ifeval 400.0, gen_instruction 800.0, gen_math 800.0, load 15.0, step_DIET 480.0, verify_n 37.0
