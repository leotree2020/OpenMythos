SANDBOX：不是证据 · SB10：GROW 阶段 1（配置 G4）

**SMOKE — CPU smoke run with a simulated GPU clock (every operation advances it by sb9_estimate.SIM_COSTS['sb10']['hard']); designed check values; not a result**

# SB10 摘要：GROW 阶段 1（选中配置，种子 101 与 202）

依据：metrix/sandbox/sb10/OWNER_MESSAGE.md（C 部分）；判定在 SB11（sb11_analysis.py）。只用 TRAIN 与 DEV，不生成、不读取任何 TEST。

- 运行：2026-12-11T06:36:06Z；主机 vm；设备 cpu (smoke)；提交 ea9aeee026d2885c405fe7b9baf6fe5fad498853
- 配置（SB9 选中）：G4，层 [0, 7, 14, 21]，lr 0.01；SB9 的结果 `metrix/sandbox/sb9/smoke/sb9_result.json`（sha256 `9b06c44251ebb763…`）
- GPU 时钟：3506 秒；结束原因：time limit during GROW-s1-202: GROW-s1-202: D2' (method 4 plain, 6 items) not started: GPU clock 3506.0 s + 102.0 s (estimate for d2prime) > 3600 s；退出码 0
- TEST 守卫拒绝的路径：无

## 每个种子的阶段 1

| 模型 | 状态 | a₀ | 结果 | 转逐步 | s* | 停止步 | 终点 Acq1 / Acq2（检查） | 表文件（sha256 / 字节） | 每步秒数（均值/最大） | GPU 秒 | 显存峰值 reserved |
|---|---|---|---|---|---|---|---|---|---|---|---|
| GROW-s1-101 | DONE | 0.2000 | REACHED | 12 | 24 | 24 | 0.8000 / 0.1000 | `/tmp/claude-0/s/331098600184/scratchpad/w10_hard/tables/GROW-s1-101-step024.pt` `ad1944ee5f2658ef…` / 268438131 | 40.0000 / 40.0000 | 2236 | — |
| GROW-s1-202 | CUT | 0.2000 | REACHED | 12 | 24 | 24 | 0.8000 / 0.1000 | `/tmp/claude-0/s/331098600184/scratchpad/w10_hard/tables/GROW-s1-202-step024.pt` `08340bd781bbd391…` / 268438131 | 40.0000 / 40.0000 | 1270 | — |

- GROW-s1-202：time limit: GROW-s1-202: D2' (method 4 plain, 6 items) not started: GPU clock 3506.0 s + 102.0 s (estimate for d2prime) > 3600 s

## 表与触发率（A6）

| 模型 | 层 | 被更新的行 | 非零行 | 非零行比例 | 触发次数 / 位置数（D1 DEV 文本） | 触发率 |
|---|---|---|---|---|---|---|
| GROW-s1-101 | 0 | 143 | 143 | 0.0546% | 0 / 130 | 0.0000% |
| GROW-s1-101 | 7 | 143 | 143 | 0.0546% | 0 / 130 | 0.0000% |
| GROW-s1-101 | 14 | 143 | 143 | 0.0546% | 0 / 130 | 0.0000% |
| GROW-s1-101 | 21 | 143 | 143 | 0.0546% | 0 / 130 | 0.0000% |
| GROW-s1-101 | 任一层 | | | | 0 / 130 | 0.0000% |
| GROW-s1-202 | 0 | 143 | 143 | 0.0546% | 0 / 130 | 0.0000% |
| GROW-s1-202 | 7 | 143 | 143 | 0.0546% | 0 / 130 | 0.0000% |
| GROW-s1-202 | 14 | 143 | 143 | 0.0546% | 0 / 130 | 0.0000% |
| GROW-s1-202 | 21 | 143 | 143 | 0.0546% | 0 / 130 | 0.0000% |
| GROW-s1-202 | 任一层 | | | | 0 / 130 | 0.0000% |

## 阶段 1 终点的全部尺子（相对 N；区间为与 N 之差的 95% 区间）

N 的参照：the smoke model, measured by this smoke run。

| 模型 | Acq1 | Acq2 | D1-diff（ΔNLL） | D2'（方式 4） | GSM8K | IFEval strict | IFEval loose |
|---|---|---|---|---|---|---|---|
| N | — | — | 0（参照） | 1/3 (0.3333) | 0 (0.0000) | 1/5 (0.2000) | 1/5 (0.2000) |
| GROW 阶段 1 GROW-s1-101 | 0.5000 [-0.1000, +0.5000] | 0.0000 [-0.4250, -0.0750] | +0.0000 [+0.0000, +0.0000] | 0.3333；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] | 0.2000；差 +0.0000 [+0.0000, +0.0000] | 0.2000；差 +0.0000 [+0.0000, +0.0000] |
| GROW 阶段 1 GROW-s1-202 | 0.4500 [-0.2000, +0.5000] | 0.0000 [-0.4250, -0.1000] | +0.0000 [+0.0000, +0.0000] | — | — | — | — |

阶段 1 终点对照门槛（只读；判定在 SB11）：d1_diff 每种子 [0.0, 0.0]、均值 0.0（≤ +0.0555）；d2prime_drop 每种子 [0.0, None]、均值 None（≤ 0.03）；gsm8k_drop 每种子 [0.0, None]、均值 None（≤ 0.05）；ifeval_loose_drop 每种子 [0.0, None]、均值 None（≤ 0.06）

## 各类操作的 GPU 秒数

check_coarse 64.0, check_fine 192.0, check_other 16.0, d2prime 68.0, evaluation 228.0, gen_gsm8k 420.0, gen_ifeval 400.0, grow_stats 10.0, hash_file 74.0, load 5.0, save_tables 36.0, state_sha_n 36.0, step_GROW 1920.0, verify_n 37.0
