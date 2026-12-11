SANDBOX：不是证据

# SB6 摘要：自生成复习材料与 DIET 阶段 1

依据：metrix/sandbox/sb6/OWNER_MESSAGE.md（A、B、C1 部分）。只用 TRAIN 与 DEV（GSM8K train、IFEval、Dolly），不生成、不读取任何 TEST。判定（D 部分）由 SB7 的分析脚本给出；本文件只列 SB6 的数值。

- 运行：2026-12-11T03:21:38Z；主机 d968d6fd8575；设备 NVIDIA A100 80GB PCIe；提交 a30d19aaa2871e733d9b60d196760c2a01884553
- GPU 时钟：2131 秒；结束原因：complete: 3 units；退出码 0
- TEST 守卫拒绝的路径：无

## 复习材料（A 部分第 4 项）

状态 DONE；文件 `/root/metrix-run/work/sb6/sb6_materials.json`（仓库之外）；sha256 `9c2c98811afc27c3dd8eda1a470467260f5aa38612c79ab239e462eb792a1acd`（2202608 字节）

| 材料 | 条数 | 提示 token（最小/中位/p90/最大） | 回答 token（最小/中位/p90/最大） | 被 512 截断 | 以停止符结束 | 生成秒数（批数） | sha256 |
|---|---|---|---|---|---|---|---|
| 数学（GSM8K train） | 300 | 58 / 91.0 / 119 / 224 | 70 / 207.5 / 347 / 512 | 3 | 297 | 156.6（10） | `96f0a8ce079e60f9…` |
| 指令（Dolly） | 300 | 16 / 23.0 / 46 / 183 | 14 / 512.0 / 512 / 512 | 154 | 146 | 166.2（10） | `d3c135437d025de7…` |
| 普通文本（anchor_text.jsonl） | 512 | — | 123 / 128.0 / 128 / 128（文档长度） | — | — | — | `10d5d7983d1dd1db…` |

指令的类别：open_qa 103, classification 64, general_qa 61, brainstorming 47, creative_writing 25

来源：GSM8K `openai/gsm8k`@`740312add88f` 的 train 文件，SB4 的同一打乱顺序（rng_rule(101, 'sb4:gsm8k:train:sample')）位置 [200, 499]；Dolly `databricks/databricks-dolly-15k`@`bdd27f4d94b9`（sha256 `2df9083338b4abd6`，许可 cc-by-sa-3.0），规则：context == '' and instruction not in SB4's 150 IFEval prompts; file order; rng_rule(101, 'sb6:dolly:instruction:sample'); first 300；可选 10544 条，与 SB4 IFEval 提示相同而排除的 无。

## DIET 阶段 1（C1）

| 模型 | 状态 | 结果 | a₀ | 转细检之后（步） | s* | 训练步数 | 终点 Acq1 / Acq2 | 每步秒数（均值/最大） | GPU 秒 | 显存峰值 reserved |
|---|---|---|---|---|---|---|---|---|---|---|
| DIET-s1-101 | DONE | REACHED | 0.2292 | 30 | 85 | 85 | 0.8042 / 0.0167 | 0.8777 / 1.2350 | 951 | 39.7 GB |
| DIET-s1-202 | DONE | REACHED | 0.2292 | 30 | 71 | 71 | 0.8167 / 0.0167 | 0.8658 / 0.9936 | 842 | 39.8 GB |

## 阶段 1 停止处的权重文件（修正第 3 项；仓库之外，SB7 加载）

| 模型 | 步 | 文件 | 字节 | 文件 sha256 | state_sha256 | 存盘秒数 | 哈希秒数 |
|---|---|---|---|---|---|---|---|
| DIET-s1-101 | 85 | `/root/metrix-run/work/sb6/stage1/DIET-s1-101-step085.pt` | 6882431891 | `eb6d6b598e3ed3c3a9a4246620715035621f113a8275dc93cef8fbb288aca6b2` | `5b29e0ddd49353f861e8fb31a72a22f07eb551d01ae6c57ef12bce66105e20bd` | 16.3 | 3.6 |
| DIET-s1-202 | 71 | `/root/metrix-run/work/sb6/stage1/DIET-s1-202-step071.pt` | 6882431891 | `db7fb38afd9d2443f109140c5a5a84ae4065d460f82b6307a8406befdcdbee3a` | `ca0fa5f2e2779e0f449fe5fec6233c5b6b098c9f4c9a6b579b1248381c86ec40` | 16.3 | 3.6 |

## 尺子（相对 N；区间为与 N 之差的 95% 区间）

N 的参照：metrix/sandbox/sb4/results/sb4_result.json。

| 模型 | Acq1 | Acq2 | D1-diff（ΔNLL） | D2'（方式 4） | GSM8K | IFEval strict | IFEval loose |
|---|---|---|---|---|---|---|---|
| N | — | — | 0（参照） | 403/700 (0.5757) | 169/200 (0.8450) | 44/75 (0.5867) | 33/50 (0.6600) |
| DIET-s1-101 | 0.8042 [+0.4875, +0.6625] | 0.0167 [-0.3125, -0.1667] | -0.1975 [-0.2096, -0.1856] | 0.5857；差 +0.0100 [-0.0171, +0.0386] | 0.8000；差 -0.0450 [-0.0950, +0.0050] | 0.5067；差 -0.0800 [-0.1600, -0.0067] | 0.5467；差 -0.1133 [-0.2000, -0.0333] |
| DIET-s1-202 | 0.8167 [+0.4958, +0.6750] | 0.0167 [-0.3125, -0.1625] | -0.2020 [-0.2138, -0.1899] | 0.5800；差 +0.0043 [-0.0229, +0.0314] | 0.7750；差 -0.0700 [-0.1300, -0.0100] | 0.5067；差 -0.0800 [-0.1467, -0.0133] | 0.5600；差 -0.1000 [-0.1733, -0.0267] |

## 阶段 1 的数值与 D 第 3 项的阈值并排（只供阅读；判定在 SB7）

| 量 | 种子 101 | 种子 202 | 平均 | 阈值 |
|---|---|---|---|---|
| d1_diff | -0.1975 | -0.2020 | -0.1997 | ≤ +0.0555 |
| d2prime_drop | -0.0100 | -0.0043 | -0.0071 | ≤ 0.03 |
| gsm8k_drop | 0.0450 | 0.0700 | 0.0575 | ≤ 0.05 |
| ifeval_loose_drop | 0.1133 | 0.1000 | 0.1067 | ≤ 0.06 |

## 各类操作的 GPU 秒数

check_coarse 147.9, check_fine 708.2, check_other 14.8, d2prime 129.5, evaluation 217.3, gen_gsm8k 213.5, gen_ifeval 169.1, gen_instruction 166.2, gen_math 156.6, hash_file 7.2, load 8.7, save 32.6, step_DIET 136.1, verify_n 11.1
