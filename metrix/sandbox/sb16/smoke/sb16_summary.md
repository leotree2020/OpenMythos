SANDBOX：不是证据

**SMOKE — CPU smoke run: random small model, synthetic data, designed check values; not a result**

# SB16 摘要：DIRECT（E2B 的 F-rep4 原样）的终点评测

依据：metrix/sandbox/sb16/OWNER_MESSAGE.md（A1、B 部分）。只用 TRAIN 与 DEV（GSM8K train、IFEval），不生成、不读取任何 TEST。判定（D 部分）由 SB17 的分析脚本给出；本文件只列 SB16 的数值。

- 运行：2026-12-13T05:30:30Z；主机 vm；设备 cpu (smoke)；提交 f8693047920d7b3f6d09a80a7d496e67e51fcd98
- GPU 时钟：81 秒；结束原因：complete: 2 units；退出码 0
- 做法（B2）：replay without checks to E2B's stop steps (B1); E2B's DEV run records hold both stop steps and the end point's per-fact Scores for seeds 101 and 202 (B2)
- TEST 守卫拒绝的路径：无

## 重放与 E2B 终点检查的核对（B1）

| 模型 | 状态 | E2B 停止步（阶段 1 / 阶段 2） | 重放步数 | 训练句数（批 1 / 批 2） | 重放后 Acq1 / Acq2 | E2B 终点 Acq1 / Acq2 | 逐事实得分相同 | 不同的事实数 | state_sha256 相同（只报告） | 每步秒数均值（阶段 1 / 2） | GPU 秒 | 显存峰值 reserved |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| DIRECT-101 | DONE | 9 / 7 | 9 + 7 | 128（100 / 28） | 0.3000 / 0.2000 | 0.3000 / 0.2000 | 是 | 0 | 是 | 0.5046 / 0.5082 | 42 | — |
| DIRECT-202 | DONE | 8 / 6 | 8 + 6 | 112（88 / 24） | 0.3000 / 0.2000 | 0.3000 / 0.2000 | 是 | 0 | 是 | 0.4914 / 0.5161 | 39 | — |

## 尺子（相对 N；区间为与 N 之差的 95% 区间）

N 的参照：the smoke model, measured by this smoke run。

| 模型 | Acq1 | Acq2 | D1-diff（ΔNLL） | D2'（方式 4） | GSM8K | IFEval strict | IFEval loose |
|---|---|---|---|---|---|---|---|
| N | — | — | 0（参照） | 1/6 (0.1667) | 0 (0.0000) | 0 (0.0000) | 0 (0.0000) |
| DIRECT-101 | 0.3000 [+0.0000, +0.0000] | 0.2000 [+0.0000, +0.0000] | +0.0000 [-0.0000, +0.0001] | 0.1667；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] |
| DIRECT-202 | 0.3000 [+0.0000, +0.0000] | 0.2000 [+0.0000, +0.0000] | +0.0000 [-0.0000, +0.0001] | 0.1667；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] | 0.0000；差 +0.0000 [+0.0000, +0.0000] |

## 各类操作的 GPU 秒数

check_end 20.8, d2prime 0.2, evaluation 42.2, gen_gsm8k 1.2, gen_ifeval 0.6, load 0.4, state_sha 0.2, step_F8 15.1, verify_n 0.1
