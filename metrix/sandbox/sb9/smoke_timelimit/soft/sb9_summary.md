SANDBOX：不是证据 · 选中：INCOMPLETE（选择未定：SB10 不运行，报告 Owner）

**SMOKE — CPU smoke run with a simulated GPU clock (every operation advances it by sb9_estimate.SIM_COSTS['sb9']['soft']); designed check values; not a result**

# SB9 摘要：GROW 可行性扫描（阶段 1，种子 101）

依据：metrix/sandbox/sb9/OWNER_MESSAGE.md（A、B 部分）；选择规则写死在 sb9_analysis.py。只用 TRAIN 与 DEV，不生成、不读取任何 TEST。表不保存。

- 运行：2026-12-11T06:29:59Z；主机 vm；设备 cpu (smoke)；提交 ea9aeee026d2885c405fe7b9baf6fe5fad498853
- GPU 时钟：3339 秒；结束原因：GPU clock 3339 s >= 3300 s before G4: no new unit；退出码 0
- TEST 守卫拒绝的路径：无

## 选择：INCOMPLETE

G1 合格（第 24 步），但 G4 未定且可能更早或同步编号更小（G4：训练未到停止（NOT_RUN；GPU clock 3339 s >= 3300 s before G4: no new unit；已打分到第 0 步））

| 配置 | 层 | lr | 状态 | 结果 | 到达步 | D1-diff（规则读的值） | D1-diff（实测） | 已定 | 合格 | 说明 |
|---|---|---|---|---|---|---|---|---|---|---|
| G1 | [0] | 0.001 | DONE | SCAN_REACHED | 24 | +0.0100 | +0.0000 | True | True | 第 24 步达到 0.80；D1-diff +0.0100 ≤ +0.0555 |
| G2 | [0] | 0.01 | DONE | SCAN_REACHED | 24 | +0.0100 | +0.0000 | True | True | 第 24 步达到 0.80；D1-diff +0.0100 ≤ +0.0555 |
| G3 | [0, 7, 14, 21] | 0.001 | DONE | SCAN_REACHED | 24 | +0.0100 | +0.0000 | True | True | 第 24 步达到 0.80；D1-diff +0.0100 ≤ +0.0555 |
| G4 | [0, 7, 14, 21] | 0.01 | NOT_RUN | None | None | — | — | False | None | 训练未到停止（NOT_RUN；GPU clock 3339 s >= 3300 s before G4: no new unit；已打分到第 0 步） |

## 各配置的扫描、评测、表与触发率

| 配置 | 扫描（步：Acq1） | 训练步数 | 终点 Acq1 / Acq2（完整评测） | 被更新的行（每层） | 非零行比例（每层） | 触发率（任一层；D1 DEV 文本） | N 的 state_sha256 不变 | 每步秒数（均值/最大） | GPU 秒 | 显存峰值 reserved |
|---|---|---|---|---|---|---|---|---|---|---|
| G1 | 6：0.3000, 12：0.3000, 18：0.3000, 24：0.8000 | 24 | 0.3500 / 0.1750 | 0：143 | 0：0.0546% | 0 / 130 = 0.0000% | True | 38.0000 / 38.0000 | 1141 | — |
| G2 | 6：0.3000, 12：0.3000, 18：0.3000, 24：0.8000 | 24 | 0.4500 / 0.0000 | 0：143 | 0：0.0546% | 0 / 130 = 0.0000% | True | 38.0000 / 38.0000 | 1099 | — |
| G3 | 6：0.3000, 12：0.3000, 18：0.3000, 24：0.8000 | 24 | 0.4750 / 0.0000 | 0：143, 7：143, 14：143, 21：143 | 0：0.0546%, 7：0.0546%, 14：0.0546%, 21：0.0546% | 0 / 130 = 0.0000% | True | 38.0000 / 38.0000 | 1099 | — |
| G4 | — | None | — / — | — | — | — | None | — / — | 0 | — |

## D1-diff 与 Acq1 的区间（相对 N；95% 区间）

- G1：Acq1 差 [+0.0000, +0.1250]；D1-diff [+0.0000, +0.0000]
- G2：Acq1 差 [-0.1000, +0.3750]；D1-diff [+0.0000, +0.0000]
- G3：Acq1 差 [+0.0500, +0.3500]；D1-diff [+0.0000, +0.0000]

## 各类操作的 GPU 秒数

check_scan 96.0, evaluation 342.0, grow_stats 15.0, load 5.0, state_sha_n 108.0, step_GROW 2736.0, verify_n 37.0
