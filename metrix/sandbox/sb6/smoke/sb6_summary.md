SANDBOX：不是证据

**SMOKE — CPU smoke run: random small model, synthetic data, designed check values; not a result**

# SB6 摘要：自生成复习材料与 DIET 阶段 1

依据：metrix/sandbox/sb6/OWNER_MESSAGE.md（A、B、C1 部分）。只用 TRAIN 与 DEV（GSM8K train、IFEval、Dolly），不生成、不读取任何 TEST。判定（D 部分）由 SB7 的分析脚本给出；本文件只列 SB6 的数值。

- 运行：2026-12-10T10:17:14Z；主机 vm；设备 cpu (smoke)；提交 b115f78fc6becaf883da2be13f7140fedd6e6d7f
- GPU 时钟：134 秒；结束原因：complete: 3 units；退出码 0
- TEST 守卫拒绝的路径：无

## 复习材料（A 部分第 4 项）

状态 DONE；文件 `/tmp/claude-0/s/602149564011/scratchpad/w6_smoke/sb6_materials.json`（仓库之外）；sha256 `689459152df54377a9d04296b0bfb252023cdcaaff55d3c112a9e70bb5f3e59c`（61509 字节）

| 材料 | 条数 | 提示 token（最小/中位/p90/最大） | 回答 token（最小/中位/p90/最大） | 被 512 截断 | 以停止符结束 | 生成秒数（批数） | sha256 |
|---|---|---|---|---|---|---|---|
| 数学（GSM8K train） | 6 | 88 / 93.5 / 137 / 147 | 12 / 12.0 / 12 / 12 | 6 | 0 | 0.5（2） | `2249affe1410db7d…` |
| 指令（Dolly） | 6 | 18 / 19.0 / 22 / 24 | 12 / 12.0 / 12 / 12 | 6 | 0 | 0.2（2） | `e0bdc394fd8bf714…` |
| 普通文本（anchor_text.jsonl） | 512 | — | 16 / 18.0 / 18 / 18（文档长度） | — | — | — | `377cb5a198ab7090…` |

指令的类别：open_qa 4, creative_writing 1, general_qa 1

来源：GSM8K `openai/gsm8k`@`740312add88f` 的 train 文件，SB4 的同一打乱顺序（rng_rule(101, 'sb4:gsm8k:train:sample')）位置 [200, 205]；Dolly `databricks/databricks-dolly-15k`@`bdd27f4d94b9`（sha256 `2df9083338b4abd6`，许可 cc-by-sa-3.0），规则：context == '' and instruction not in SB4's 150 IFEval prompts; file order; rng_rule(101, 'sb6:dolly:instruction:sample'); first 6；可选 10544 条，与 SB4 IFEval 提示相同而排除的 无。

## DIET 阶段 1（C1）

| 模型 | 状态 | 结果 | a₀ | 转细检之后（步） | s* | 训练步数 | 终点 Acq1 / Acq2 | 每步秒数（均值/最大） | GPU 秒 | 显存峰值 reserved |
|---|---|---|---|---|---|---|---|---|---|---|
| DIET-s1-101 | DONE | REACHED | 0.2000 | 12 | 15 | 15 | 0.8000 / 0.1000 | 1.1487 / 1.2537 | 79 | — |
| DIET-s1-202 | DONE | COARSE_JUMP | 0.2000 | None | None | 12 | 0.8500 / 0.1000 | 1.0958 / 1.1932 | 53 | — |

## 阶段 1 停止处的权重文件（修正第 3 项；仓库之外，SB7 加载）

| 模型 | 步 | 文件 | 字节 | 文件 sha256 | state_sha256 | 存盘秒数 | 哈希秒数 |
|---|---|---|---|---|---|---|---|
| DIET-s1-101 | 15 | `/tmp/claude-0/s/602149564011/scratchpad/w6_smoke/stage1/DIET-s1-101-step015.pt` | 39202461 | `bd6cce9de32f4310db1592bad5b1705503b0f16e2e8ef019a8d45dca3bf14e9b` | `a924aebc056f89a2499a2b97b3d62ba36cebb676db0cae454fac41fb4a3debc3` | 0.1 | 0.0 |
| DIET-s1-202 | 12 | `/tmp/claude-0/s/602149564011/scratchpad/w6_smoke/stage1/DIET-s1-202-step012.pt` | 39202461 | `b7bf2087cdcb5e3c4968462246658f3cce9e006025e925b0d0790e012ee792a4` | `6af158b433a3e5cc26d5bbc86e4fe61113d318732e238c20d93f83b5d6e44474` | 0.1 | 0.0 |

## 尺子（相对 N；区间为与 N 之差的 95% 区间）

N 的参照：the smoke model, measured by this smoke run。

| 模型 | Acq1 | Acq2 | D1-diff（ΔNLL） | D2'（方式 4） | GSM8K | IFEval strict | IFEval loose |
|---|---|---|---|---|---|---|---|
| N | — | — | 0（参照） | 1/6 (0.1667) | 0 (0.0000) | 0 (0.0000) | 0 (0.0000) |
| DIET-s1-101 | 0.3000 [+0.0000, +0.0000] | 0.2000 [+0.0000, +0.0000] | -0.0008 [-0.0010, -0.0007] | 0.1667；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] |
| DIET-s1-202 | 0.3000 [+0.0000, +0.0000] | 0.2000 [+0.0000, +0.0000] | -0.0005 [-0.0006, -0.0004] | 0.1667；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] |

## 阶段 1 的数值与 D 第 3 项的阈值并排（只供阅读；判定在 SB7）

| 量 | 种子 101 | 种子 202 | 平均 | 阈值 |
|---|---|---|---|---|
| d1_diff | -0.0008 | -0.0005 | -0.0007 | ≤ +0.0555 |
| d2prime_drop | 0.0000 | 0.0000 | 0.0000 | ≤ 0.03 |
| gsm8k_drop | 0.0000 | 0.0000 | 0.0000 | ≤ 0.05 |
| ifeval_loose_drop | 0.0000 | 0.0000 | 0.0000 | ≤ 0.06 |

## 各类操作的 GPU 秒数

check_coarse 39.6, check_fine 14.9, check_other 5.1, d2prime 0.2, evaluation 39.3, gen_gsm8k 1.2, gen_ifeval 0.5, gen_instruction 0.2, gen_math 0.5, hash_file 0.1, load 0.6, save 0.3, step_DIET 30.4, verify_n 0.1
