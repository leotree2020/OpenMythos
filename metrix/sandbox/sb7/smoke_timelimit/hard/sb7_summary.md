SANDBOX：不是证据 · 判定：DIET_FAIL

**SMOKE — CPU smoke run with a simulated GPU clock (every operation advances it by sb6_estimate.SIM_COSTS['sb7']['hard']); designed check values; not a result**

# SB7 摘要：DIET 阶段 2 与判定

依据：metrix/sandbox/sb7/OWNER_MESSAGE.md（C2、D 部分）；判定规则写死在 sb7_analysis.py。只用 TRAIN 与 DEV，不生成、不读取任何 TEST。

- 运行：2026-12-10T10:21:47Z；主机 vm；设备 cpu (smoke)；提交 b115f78fc6becaf883da2be13f7140fedd6e6d7f
- GPU 时钟：3578 秒；结束原因：time limit during DIET-202: DIET-s2-202 step 14 not started: GPU clock 3578.0 s + 22.5 s (estimate for step_DIET) > 3600 s；退出码 0
- SB6 的结果：`metrix/sandbox/sb6/smoke/sb6_result.json`（sha256 `e64c63c0d74c0538…`，提交 b115f78fc6becaf883da2be13f7140fedd6e6d7f，主机 vm，同一主机：True）
- TEST 守卫拒绝的路径：无

## 判定：DIET_FAIL

不满足的项：

- 种子 101：阶段 2 终点全量评测 Acq2 ≥ 0.75 = 1/5 (0.2000)
- 种子 101：阶段 2 终点全量评测 Acq1 ≥ 0.75 = 3/10 (0.3000)

另有缺失的项：

- 种子 202：阶段 2 终点全量评测 Acq2 ≥ 0.75（SB7 DIET-202：CUT（time limit: DIET-s2-202 step 14 not started: GPU clock 3578.0 s + 22.5 s (estimate for step_DIET) > 3600 s；已完成：stage1））
- 种子 202：阶段 2 终点全量评测 Acq1 ≥ 0.75（SB7 DIET-202：CUT（time limit: DIET-s2-202 step 14 not started: GPU clock 3578.0 s + 22.5 s (estimate for step_DIET) > 3600 s；已完成：stage1））
- 阶段 2 终点（SB7）：D1-diff（ΔNLL） 两种子平均 ≤ +0.0555（SB7 DIET-202：CUT（time limit: DIET-s2-202 step 14 not started: GPU clock 3578.0 s + 22.5 s (estimate for step_DIET) > 3600 s；已完成：stage1））
- 阶段 2 终点（SB7）：D1-diff（ΔNLL） 种子 202 ≤ 2 × 阈值（0.111）（SB7 DIET-202：CUT（time limit: DIET-s2-202 step 14 not started: GPU clock 3578.0 s + 22.5 s (estimate for step_DIET) > 3600 s；已完成：stage1））
- 阶段 2 终点（SB7）：D2' 下降 两种子平均 ≤ 0.03（SB7 DIET-202：CUT（time limit: DIET-s2-202 step 14 not started: GPU clock 3578.0 s + 22.5 s (estimate for step_DIET) > 3600 s；已完成：stage1））
- 阶段 2 终点（SB7）：D2' 下降 种子 202 ≤ 2 × 阈值（0.06）（SB7 DIET-202：CUT（time limit: DIET-s2-202 step 14 not started: GPU clock 3578.0 s + 22.5 s (estimate for step_DIET) > 3600 s；已完成：stage1））
- 阶段 2 终点（SB7）：GSM8K 下降 两种子平均 ≤ 0.05（SB7 DIET-202：CUT（time limit: DIET-s2-202 step 14 not started: GPU clock 3578.0 s + 22.5 s (estimate for step_DIET) > 3600 s；已完成：stage1））
- 阶段 2 终点（SB7）：GSM8K 下降 种子 202 ≤ 2 × 阈值（0.1）（SB7 DIET-202：CUT（time limit: DIET-s2-202 step 14 not started: GPU clock 3578.0 s + 22.5 s (estimate for step_DIET) > 3600 s；已完成：stage1））
- 阶段 2 终点（SB7）：IFEval loose 下降 两种子平均 ≤ 0.06（SB7 DIET-202：CUT（time limit: DIET-s2-202 step 14 not started: GPU clock 3578.0 s + 22.5 s (estimate for step_DIET) > 3600 s；已完成：stage1））
- 阶段 2 终点（SB7）：IFEval loose 下降 种子 202 ≤ 2 × 阈值（0.12）（SB7 DIET-202：CUT（time limit: DIET-s2-202 step 14 not started: GPU clock 3578.0 s + 22.5 s (estimate for step_DIET) > 3600 s；已完成：stage1））

| 规则 | 项 | 数值 | 阈值 | 满足 |
|---|---|---|---|---|
| D2 | 种子 101：阶段 1 的结果为 REACHED 或 COARSE_JUMP | REACHED | REACHED 或 COARSE_JUMP | 是 |
| D2 | 种子 101：阶段 2 终点全量评测 Acq2 ≥ 0.75 | 1/5 (0.2000) | 0.7500 | 否 |
| D2 | 种子 101：阶段 2 终点全量评测 Acq1 ≥ 0.75 | 3/10 (0.3000) | 0.7500 | 否 |
| D2 | 种子 202：阶段 1 的结果为 REACHED 或 COARSE_JUMP | COARSE_JUMP | REACHED 或 COARSE_JUMP | 是 |
| D2 | 种子 202：阶段 2 终点全量评测 Acq2 ≥ 0.75 | 缺失 | 0.7500 | 缺失（SB7 DIET-202：CUT（time limit: DIET-s2-202 step 14 not started: GPU clock 3578.0 s + 22.5 s (estimate for step_DIET) > 3600 s；已完成：stage1）） |
| D2 | 种子 202：阶段 2 终点全量评测 Acq1 ≥ 0.75 | 缺失 | 0.7500 | 缺失（SB7 DIET-202：CUT（time limit: DIET-s2-202 step 14 not started: GPU clock 3578.0 s + 22.5 s (estimate for step_DIET) > 3600 s；已完成：stage1）） |
| D3 | 阶段 1 终点（SB6）：D1-diff（ΔNLL） 两种子平均 ≤ +0.0555 | -0.0007 | 0.0555 | 是 |
| D3 | 阶段 1 终点（SB6）：D1-diff（ΔNLL） 种子 101 ≤ 2 × 阈值（0.111） | -0.0008 | 0.1110 | 是 |
| D3 | 阶段 1 终点（SB6）：D1-diff（ΔNLL） 种子 202 ≤ 2 × 阈值（0.111） | -0.0005 | 0.1110 | 是 |
| D3 | 阶段 1 终点（SB6）：D2' 下降 两种子平均 ≤ 0.03 | 0 (0.0000) | 0.0300 | 是 |
| D3 | 阶段 1 终点（SB6）：D2' 下降 种子 101 ≤ 2 × 阈值（0.06） | 0 (0.0000) | 0.0600 | 是 |
| D3 | 阶段 1 终点（SB6）：D2' 下降 种子 202 ≤ 2 × 阈值（0.06） | 0 (0.0000) | 0.0600 | 是 |
| D3 | 阶段 1 终点（SB6）：GSM8K 下降 两种子平均 ≤ 0.05 | 0 (0.0000) | 0.0500 | 是 |
| D3 | 阶段 1 终点（SB6）：GSM8K 下降 种子 101 ≤ 2 × 阈值（0.1） | 0 (0.0000) | 0.1000 | 是 |
| D3 | 阶段 1 终点（SB6）：GSM8K 下降 种子 202 ≤ 2 × 阈值（0.1） | 0 (0.0000) | 0.1000 | 是 |
| D3 | 阶段 1 终点（SB6）：IFEval loose 下降 两种子平均 ≤ 0.06 | 0 (0.0000) | 0.0600 | 是 |
| D3 | 阶段 1 终点（SB6）：IFEval loose 下降 种子 101 ≤ 2 × 阈值（0.12） | 0 (0.0000) | 0.1200 | 是 |
| D3 | 阶段 1 终点（SB6）：IFEval loose 下降 种子 202 ≤ 2 × 阈值（0.12） | 0 (0.0000) | 0.1200 | 是 |
| D3 | 阶段 2 终点（SB7）：D1-diff（ΔNLL） 两种子平均 ≤ +0.0555 | 缺失 | 0.0555 | 缺失（SB7 DIET-202：CUT（time limit: DIET-s2-202 step 14 not started: GPU clock 3578.0 s + 22.5 s (estimate for step_DIET) > 3600 s；已完成：stage1）） |
| D3 | 阶段 2 终点（SB7）：D1-diff（ΔNLL） 种子 101 ≤ 2 × 阈值（0.111） | -0.0017 | 0.1110 | 是 |
| D3 | 阶段 2 终点（SB7）：D1-diff（ΔNLL） 种子 202 ≤ 2 × 阈值（0.111） | 缺失 | 0.1110 | 缺失（SB7 DIET-202：CUT（time limit: DIET-s2-202 step 14 not started: GPU clock 3578.0 s + 22.5 s (estimate for step_DIET) > 3600 s；已完成：stage1）） |
| D3 | 阶段 2 终点（SB7）：D2' 下降 两种子平均 ≤ 0.03 | 缺失 | 0.0300 | 缺失（SB7 DIET-202：CUT（time limit: DIET-s2-202 step 14 not started: GPU clock 3578.0 s + 22.5 s (estimate for step_DIET) > 3600 s；已完成：stage1）） |
| D3 | 阶段 2 终点（SB7）：D2' 下降 种子 101 ≤ 2 × 阈值（0.06） | 0 (0.0000) | 0.0600 | 是 |
| D3 | 阶段 2 终点（SB7）：D2' 下降 种子 202 ≤ 2 × 阈值（0.06） | 缺失 | 0.0600 | 缺失（SB7 DIET-202：CUT（time limit: DIET-s2-202 step 14 not started: GPU clock 3578.0 s + 22.5 s (estimate for step_DIET) > 3600 s；已完成：stage1）） |
| D3 | 阶段 2 终点（SB7）：GSM8K 下降 两种子平均 ≤ 0.05 | 缺失 | 0.0500 | 缺失（SB7 DIET-202：CUT（time limit: DIET-s2-202 step 14 not started: GPU clock 3578.0 s + 22.5 s (estimate for step_DIET) > 3600 s；已完成：stage1）） |
| D3 | 阶段 2 终点（SB7）：GSM8K 下降 种子 101 ≤ 2 × 阈值（0.1） | 0 (0.0000) | 0.1000 | 是 |
| D3 | 阶段 2 终点（SB7）：GSM8K 下降 种子 202 ≤ 2 × 阈值（0.1） | 缺失 | 0.1000 | 缺失（SB7 DIET-202：CUT（time limit: DIET-s2-202 step 14 not started: GPU clock 3578.0 s + 22.5 s (estimate for step_DIET) > 3600 s；已完成：stage1）） |
| D3 | 阶段 2 终点（SB7）：IFEval loose 下降 两种子平均 ≤ 0.06 | 缺失 | 0.0600 | 缺失（SB7 DIET-202：CUT（time limit: DIET-s2-202 step 14 not started: GPU clock 3578.0 s + 22.5 s (estimate for step_DIET) > 3600 s；已完成：stage1）） |
| D3 | 阶段 2 终点（SB7）：IFEval loose 下降 种子 101 ≤ 2 × 阈值（0.12） | 0 (0.0000) | 0.1200 | 是 |
| D3 | 阶段 2 终点（SB7）：IFEval loose 下降 种子 202 ≤ 2 × 阈值（0.12） | 缺失 | 0.1200 | 缺失（SB7 DIET-202：CUT（time limit: DIET-s2-202 step 14 not started: GPU clock 3578.0 s + 22.5 s (estimate for step_DIET) > 3600 s；已完成：stage1）） |

N 的参照（the smoke model, measured by this smoke run；精确值）：D2' 1/6 (0.1667)，GSM8K 0 (0.0000)，IFEval loose 0 (0.0000)；消息中的数值：D2' 0.5757，GSM8K 0.845，IFEval loose 0.660。

## D3 后三项阈值的重算（只报告；判定用消息的数值）

来源：metrix/sandbox/sb4/results/sb4_result.json analysis.intervals.<F|A|R-T>.diff；规则：half-width of the 95% interval of the paired per-item difference / sqrt(2), rounded up to 0.01。

| 项 | 模型 | 95% 区间 | 半宽 | 半宽 / √2 | 重算阈值 | 消息 |
|---|---|---|---|---|---|---|
| d2prime_drop | SB4 F | [-0.0657, -0.0114] | 0.0271 | 0.0192 | 0.02 | 0.03 |
| d2prime_drop | SB4 A | [-0.0671, -0.0071] | 0.0300 | 0.0212 | 0.03 | 0.03 |
| d2prime_drop | SB4 R-T | [-0.0257, +0.0343] | 0.0300 | 0.0212 | 0.03 | 0.03 |
| d2prime_drop | 与消息相同的模型 | A, R-T | | | | |
| gsm8k_drop | SB4 F | [-0.0450, +0.0550] | 0.0500 | 0.0354 | 0.04 | 0.05 |
| gsm8k_drop | SB4 A | [-0.0900, +0.0200] | 0.0550 | 0.0389 | 0.04 | 0.05 |
| gsm8k_drop | SB4 R-T | [-0.1550, -0.0350] | 0.0600 | 0.0424 | 0.05 | 0.05 |
| gsm8k_drop | 与消息相同的模型 | R-T | | | | |
| ifeval_loose_drop | SB4 F | [-0.2133, -0.0333] | 0.0900 | 0.0636 | 0.07 | 0.06 |
| ifeval_loose_drop | SB4 A | [-0.1600, -0.0067] | 0.0767 | 0.0542 | 0.06 | 0.06 |
| ifeval_loose_drop | SB4 R-T | [-0.1133, +0.0467] | 0.0800 | 0.0566 | 0.06 | 0.06 |
| ifeval_loose_drop | 与消息相同的模型 | A, R-T | | | | |

## 复习材料（C2；修正第 2 项）

来源：SB6 的文件；文件 `/tmp/claude-0/s/602149564011/scratchpad/w6_smoke/sb6_materials.json`；状态 DONE；sha256 `689459152df54377a9d04296b0bfb252023cdcaaff55d3c112a9e70bb5f3e59c`；SB6 的 sha256 `689459152df54377a9d04296b0bfb252023cdcaaff55d3c112a9e70bb5f3e59c`；相同：True；materials (SB6's file) equal to SB6's (sha256 689459152df54377a9d04296b0bfb252023cdcaaff55d3c112a9e70bb5f3e59c)

## DIET 阶段 2（C2；阶段 1 模型的来源：修正第 3 项）

| 模型 | 状态 | 阶段 1 模型来源 | 阶段 1 步 | 文件 sha256 / state_sha256 相同 | 阶段 1 打分相同 | 阶段 1 Acq1 / Acq2（SB6） | a₀ | 结果 | 转细检之后 | s* | 训练步数 | 终点 Acq1 / Acq2 | 每步秒数（均值/最大） | GPU 秒 | 显存峰值 reserved |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| DIET-101 | DONE | checkpoint | 15 | True / True | True | 0.3000 / 0.2000（0.3000 / 0.2000） | 0.1000 | REACHED | 6 | 15 | 15 | 0.8500 / 0.8000 | 15.0000 / 15.0000 | 1348 | — |
| DIET-202 | CUT | checkpoint | 12 | True / True | True | 0.3000 / 0.2000（0.3000 / 0.2000） | 0.1000 | None | 6 | None | 13 | — / — | 15.0000 / 15.0000 | 300 | — |

- DIET-202：time limit: DIET-s2-202 step 14 not started: GPU clock 3578.0 s + 22.5 s (estimate for step_DIET) > 3600 s

## 四个模型的全部尺子（相对 N；区间为与 N 之差的 95% 区间）

N 的参照：the smoke model, measured by this smoke run。SB4 的模型只有阶段 1 式的训练（批 1）；E2B F-rep4 只有 Acq 与 D1（无 D2'、GSM8K、IFEval）。

| 模型 | Acq1 | Acq2 | D1-diff（ΔNLL） | D2'（方式 4） | GSM8K | IFEval strict | IFEval loose |
|---|---|---|---|---|---|---|---|
| N | — | — | 0（参照） | 1/6 (0.1667) | 0 (0.0000) | 0 (0.0000) | 0 (0.0000) |
| DIET 阶段 1 种子 101（SB6） | 0.3000 [+0.0000, +0.0000] | 0.2000 [+0.0000, +0.0000] | -0.0008 [-0.0010, -0.0007] | 0.1667；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] |
| DIET 阶段 1 种子 202（SB6） | 0.3000 [+0.0000, +0.0000] | 0.2000 [+0.0000, +0.0000] | -0.0005 [-0.0006, -0.0004] | 0.1667；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] |
| DIET 阶段 2 种子 101（SB7） | 0.3000 [+0.0000, +0.0000] | 0.2000 [+0.0000, +0.0000] | -0.0017 [-0.0020, -0.0014] | 0.1667；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] |
| DIET 阶段 2 种子 202（SB7） | — | — | — | — | — | — | — |

## 各类操作的 GPU 秒数

check_coarse 32.0, check_end 32.0, check_fine 40.0, check_other 8.0, d2prime 68.0, evaluation 114.0, gen_gsm8k 420.0, gen_ifeval 400.0, hash_file 74.0, read_materials 1930.0, reload 40.0, step_DIET 420.0
