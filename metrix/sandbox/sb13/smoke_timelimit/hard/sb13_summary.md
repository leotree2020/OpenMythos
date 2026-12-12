SANDBOX：不是证据 · SB13：GROW2 阶段 1（配置 H4）

**SMOKE — CPU smoke run with a simulated GPU clock (every operation advances it by sb12_estimate.SIM_COSTS['sb13']['hard']); designed check values; not a result**

# SB13 摘要：GROW2 阶段 1（选中配置，种子 101 与 202）

依据：metrix/sandbox/sb13/OWNER_MESSAGE.md（C 部分）；判定在 SB14（sb14_analysis.py）。只用 TRAIN 与 DEV，不生成、不读取任何 TEST。

- 运行：2026-12-12T16:13:21Z；主机 vm；设备 cpu (smoke)；提交 8f816405b5058c8bfea77e2e4919bc53a3e50048
- 配置（SB12 选中）：H4，层 [0, 7, 14, 21]，lr 0.01；SB12 的结果 `metrix/sandbox/sb12/smoke/sb12_result.json`（sha256 `1cff6ea3d72abbe2…`）
- GPU 时钟：3506 秒；结束原因：time limit during GROW2-s1-202: GROW2-s1-202: D2' (method 4 plain, 6 items) not started: GPU clock 3506.0 s + 102.0 s (estimate for d2prime) > 3600 s；退出码 0
- TEST 守卫拒绝的路径：无

## 每个种子的阶段 1

| 模型 | 状态 | a₀ | 结果 | 转逐步 | s* | 停止步 | 终点 Acq1 / Acq2（检查） | 表与字典的文件（sha256 / 字节 / 键数） | 每步秒数（均值/最大） | GPU 秒 | 显存峰值 reserved |
|---|---|---|---|---|---|---|---|---|---|---|---|
| GROW2-s1-101 | DONE | 0.2000 | REACHED | 12 | 24 | 24 | 0.8000 / 0.1000 | `/tmp/claude-0/s/096203595555/scratchpad/w13_hard/tables/GROW2-s1-101-step024.pt` `61a14a300f44696d…` / 56637 / 52 | 40.0000 / 40.0000 | 2236 | — |
| GROW2-s1-202 | CUT | 0.2000 | REACHED | 12 | 24 | 24 | 0.8000 / 0.1000 | `/tmp/claude-0/s/096203595555/scratchpad/w13_hard/tables/GROW2-s1-202-step024.pt` `032c83e2162bb50f…` / 56637 / 52 | 40.0000 / 40.0000 | 1270 | — |

- GROW2-s1-202：time limit: GROW2-s1-202: D2' (method 4 plain, 6 items) not started: GPU clock 3506.0 s + 102.0 s (estimate for d2prime) > 3600 s

## 字典（A3 中不依赖模型的记录）

| 阶段 | 训练句 | 候选 n-gram（二元 / 三元） | 被 (a) 排除 | 被 (b) 排除 | 其中两类都中 | 字典键数（二元 / 三元） | 每条事实留下的键数 最小 / 中位 / 最大 | 同上，去掉以句末 <|endoftext|> 结尾的 n-gram |
|---|---|---|---|---|---|---|---|---|
| 阶段 1（批 1） | 20 | 149（61 / 88） | 1 | 97 | 1 | 52（11 / 41） | 5 / 6.0 / 7（0 个键的事实 0 条，共 20 条） | 5 / 6.0 / 7（0 个键的事实 0 条，共 20 条） |
| 阶段 2（批 1 + 批 2） | 40 | 160（63 / 97） | 1 | 97 | 1 | 63（13 / 50） | 5 / 6.0 / 7（0 个键的事实 0 条，共 40 条） | 5 / 6.0 / 7（0 个键的事实 0 条，共 40 条） |

(a) anchor_text.jsonl：512 篇文档，9618 个 token，778 个不同的 n-gram（重新分词与文件中存的 ids 相同的文档数：512）；(b) 出现于 ≥ 6 条事实的 n-gram：97 个；阶段 2 新增键 11 个；阶段 1 字典是阶段 2 字典的前缀：True。

触发率（命中字典键的位置 / 全部位置；只由字典决定，与训练无关）：

| 字典 | D1 DEV 评测文本 | GSM8K 200 题的提示 | IFEval 150 条的提示 |
|---|---|---|---|
| 阶段 1 | 0 / 130 = 0.0000% | 0 / 670 = 0.0000% | 0 / 268 = 0.0000% |
| 阶段 2 | 0 / 130 = 0.0000% | 0 / 670 = 0.0000% | 0 / 268 = 0.0000% |

## 训练后的表（A3）

| 模型 | 注入层数 | 字典行数 | 被更新的行（各层最小 – 最大） | 非零行（各层最小 – 最大） | 行的平均 L2 / 同层输入残差流平均 L2（非零行；各层最小 – 最大） | 同上（全部行） | 触发率 D1 DEV 文本 | GSM8K 提示 | IFEval 提示 |
|---|---|---|---|---|---|---|---|---|---|
| GROW2-s1-101 | 4 | 52 | 52 | 52 | 0.5700 – 3.0176 | 0.5700 – 3.0176 | 0.0000% | 0.0000% | 0.0000% |
| GROW2-s1-202 | 4 | 52 | 52 | 52 | 0.5752 – 3.0551 | 0.5752 – 3.0551 | 0.0000% | 0.0000% | 0.0000% |

各层的行范数与残差流范数（每层一行）见 sb13_result.json 的 units[].stats.tables。

## 阶段 1 终点的全部尺子（相对 N；区间为与 N 之差的 95% 区间）

N 的参照：the smoke model, measured by this smoke run。

| 模型 | Acq1 | Acq2 | D1-diff（ΔNLL） | D2'（方式 4） | GSM8K | IFEval strict | IFEval loose |
|---|---|---|---|---|---|---|---|
| N | — | — | 0（参照） | 1/3 (0.3333) | 0 (0.0000) | 1/5 (0.2000) | 1/5 (0.2000) |
| GROW2 阶段 1 GROW2-s1-101 | 0.4250 [-0.0750, +0.3500] | 0.0000 [-0.4500, -0.1000] | +0.0000 [+0.0000, +0.0000] | 0.3333；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] | 0.2000；差 +0.0000 [+0.0000, +0.0000] | 0.2000；差 +0.0000 [+0.0000, +0.0000] |
| GROW2 阶段 1 GROW2-s1-202 | 0.4750 [+0.0000, +0.3750] | 0.0000 [-0.4250, -0.1000] | +0.0000 [+0.0000, +0.0000] | — | — | — | — |

阶段 1 终点对照门槛（只读；判定在 SB14）：d1_diff 每种子 [0.0, 0.0]、均值 0.0（≤ +0.0555）；d2prime_drop 每种子 [0.0, None]、均值 None（≤ 0.03）；gsm8k_drop 每种子 [0.0, None]、均值 None（≤ 0.05）；ifeval_loose_drop 每种子 [0.0, None]、均值 None（≤ 0.06）

## 各类操作的 GPU 秒数

check_coarse 64.0, check_fine 192.0, check_other 16.0, d2prime 68.0, evaluation 228.0, gen_gsm8k 420.0, gen_ifeval 400.0, grow_stats 10.0, hash_file 74.0, load 5.0, save_tables 36.0, state_sha_n 36.0, step_GROW 1920.0, verify_n 37.0
