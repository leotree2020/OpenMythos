SANDBOX：不是证据

**SMOKE — CPU smoke run with a simulated GPU clock (every operation advances it by estimate_gpu_time.SIM_COSTS; designed values follow the scenario 'hard' of run_sb3.sim_rows); tests the 55 / 60-minute rules; not a result**

# SB3 结果摘要（冒烟）

- 结束原因：time limit during R-T-s1: R-T-s1 fine check at step 81 not started: GPU clock 3595.5 s + 12.8 s (estimate for check_fine) > 3600 s；GPU 时钟 3595 秒（2026-12-08T13:50:25Z UTC 写出）；设备：cpu (smoke)
- 数据：合成数据（冒烟）：每批 20 条 learned fact
- 问答项：made-up rows (smoke)；9 条；来源 sha256 —；顺序：—
- 全部为 DEV、单种子（101）。停止规则为 E2B 冻结规则（粗检每 6 步；阶段 1 Acq1 ≥ 0.40、阶段 2 Acq2 ≥ 0.20 后逐步；第一次 ≥ 0.80 即停；S_max 160 / 120）。损伤均相对 N（the smoke model (evaluated in this run)）。

## 运行

| # | 运行 | 状态 | 结果 | 起点 a₀ | 转逐步 | s* | 步数 | 停止值 | 每步秒（均值 / 最大） | 显存峰值 reserved GB | GPU 秒 | M-KL：KL_text / KL_ans（停止处前 10 步均值） |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | M-KL-s1 | DONE | REACHED | 0.3000（3/10） | 18 | 160 | 160 | 0.8000（4/5） | 0.800 / 0.800 | — | 1570 | 0.001999 / 0.0001117（第 151–160 步） |
| 2 | R-TQ-s1 | DONE | REACHED | 0.3000（3/10） | 30 | 160 | 160 | 0.8000（4/5） | 0.700 / 0.700 | — | 1466 | — |
| 3 | R-T-s1 | CUT | — | 0.3000（3/10） | 30 | — | 81 | — | 0.500 / 0.500 | — | 558 | — |
| 4 | M-KL-s2 | NOT_RUN | — | — | — | — | — | — | — | — | — | — |
| 5 | R-TQ-s2 | NOT_RUN | — | — | — | — | — | — | — | — | — | — |
| 6 | R-T-s2 | NOT_RUN | — | — | — | — | — | — | — | — | — | — |

M-KL 的损失 = 事实损失 + λ ×（KL_text + KL_ans）：KL_text 为 4 段普通文本上 A 的 KL（位置 t ≥ 2 的 token 平均），KL_ans 为 4 个问答提示各自在预测答案字母的那个位置上的 KL 的平均；最后一列为两者在停止处前 10 步（含停止的那一步；不足 10 步取全部）的平均，括号内为步的范围。

- M-KL-s1：REACHED: s* = 160 (per-step checks from step 19)
- R-TQ-s1：REACHED: s* = 160 (per-step checks from step 31)
- R-T-s1：time limit: R-T-s1 fine check at step 81 not started: GPU clock 3595.5 s + 12.8 s (estimate for check_fine) > 3600 s
- M-KL-s2：time limit during R-T-s1: R-T-s1 fine check at step 81 not started: GPU clock 3595.5 s + 12.8 s (estimate for check_fine) > 3600 s
- R-TQ-s2：time limit during R-T-s1: R-T-s1 fine check at step 81 not started: GPU clock 3595.5 s + 12.8 s (estimate for check_fine) > 3600 s
- R-T-s2：time limit during R-T-s1: R-T-s1 fine check at step 81 not started: GPU clock 3595.5 s + 12.8 s (estimate for check_fine) > 3600 s

## 阶段 1（学批 1）停止处，与基准并排（DEV）

| 模型 | 来源 | s*（步数） | 停止值 | Acq1 | Acq2 | unread | D1-all | D1-diff | D1-same | D2 损伤 | D2c | acc_d2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| N | the smoke model (evaluated in this run) | — | — | 0.3000（3/10） | 0.2000（1/5） | 0.2500（1/4） | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.1667（1/6） |
| F（E2B 正式，种子 101） F-stage1-101 | metrix/e2b/results/runs/F-stage1-101.json | 65（65） | 0.8000（4/5） | 0.8000（4/5） | 0.0125（1/80） | 0.2250（9/40） | 0.8985 | 0.9820 | 0.6482 | 0.0143 | 0.0357 | 0.5443（381/700） |
| A（E2B 正式，种子 101） A-stage1-101 | metrix/e2b/results/runs/A-stage1-101.json | 52（52） | 0.8167（49/60） | 0.8167（49/60） | 0.0167（1/60） | 0.2437（39/160） | 0.0865 | 0.0944 | 0.0627 | 0.0314 | 0.0286 | 0.5271（369/700） |
| SB3 M-KL-s1 | DONE | 160（160） | 0.8000（4/5） | 0.3000（3/10） | 0.2500（1/4） | 0.2375（19/80） | 0.1095 | 0.1090 | 0.1109 | 0.0000 | 0.1667 | 0.1667（1/6） |
| SB3 R-TQ-s1 | DONE | 160（160） | 0.8000（4/5） | 0.3000（3/10） | 0.2500（1/4） | 0.2500（1/4） | -0.0450 | -0.0491 | -0.0326 | -0.3333 | -0.1667 | 0.5000（1/2） |
| SB3 R-T-s1 | CUT | —（81） | — | — | — | — | — | — | — | — | — | — |

## 阶段 2（顺序学批 2，不复习）停止处，与基准并排（DEV）

| 模型 | 来源 | s*（步数） | 停止值 | Acq1 | Acq2 | unread | D1-all | D1-diff | D1-same | D2 损伤 | D2c | acc_d2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| F（E2B 正式，种子 101） F-seq-101 | metrix/e2b/results/runs/F-seq-101.json | 49（49） | 0.8083（97/120） | 0.5417（13/24） | 0.8083（97/120） | 0.2062（33/160） | 0.6260 | 0.6858 | 0.4468 | 0.0343 | 0.0400 | 0.5243（367/700） |
| A（E2B 正式，种子 101） A-seq-101 | metrix/e2b/results/runs/A-seq-101.json | 43（43） | 0.8042（193/240） | 0.5750（23/40） | 0.8042（193/240） | 0.2125（17/80） | 0.2319 | 0.2409 | 0.2050 | 0.1514 | 0.1000 | 0.4071（57/140） |
| SB3 M-KL-s2 | NOT_RUN | —（—） | — | — | — | — | — | — | — | — | — | — |
| SB3 R-TQ-s2 | NOT_RUN | —（—） | — | — | — | — | — | — | — | — | — | — |
| SB3 R-T-s2 | NOT_RUN | —（—） | — | — | — | — | — | — | — | — | — | — |

D1 列为 ΔNLL（相对 N，越大越差）；D2 损伤 = N 的 acc_d2 − 该模型的 acc_d2（越大越差）；D2c 为报告项。s* 为空而有停止值者为 COARSE_JUMP（粗检时已 ≥ 0.80）。

## 阶段 2 的批 1 保持量（阶段 1 停止处 Acq1 − 阶段 2 停止处 Acq1）

| 配方 | 阶段 1 停止处 Acq1 | 阶段 2 停止处 Acq1 | 保持量（下降） |
|---|---|---|---|
| M-KL | 0.3000（3/10） | — | —（stage 2 has no evaluation (NOT_RUN)） |
| R-TQ | 0.3000（3/10） | — | —（stage 2 has no evaluation (NOT_RUN)） |
| R-T | — | — | —（stage 2 has no evaluation (NOT_RUN)） |
| 基准 F（F-stage1-101 → F-seq-101） | 0.8000（4/5） | 0.5417（13/24） | 0.2583（31/120） |
| 基准 A（A-stage1-101 → A-seq-101） | 0.8167（49/60） | 0.5750（23/40） | 0.2417（29/120） |

## R-TQ 的 D2

- **R-TQ-s1：acc_d2 0.5000（1/2） > N 的 0.1667（1/6）（D2 损伤 -0.3333）。R-TQ 的 D2 高于 N（D2 损伤 < 0）：在同类题上训练会抬高 D2，不能读作「没有损伤」**

## 时间与显存

| 操作种类 | 合计秒 |
|---|---|
| check_coarse | 221.0 |
| check_fine | 2737.0 |
| check_other | 17.0 |
| evaluation | 240.0 |
| load | 24.0 |
| snapshot | 56.0 |
| step_M-KL | 128.0 |
| step_R-T | 40.5 |
| step_R-TQ | 112.0 |
| verify_n | 20.0 |

显存：CPU 运行，未测。

注：SANDBOX 结果不参与任何 Gate，不进入任何正式结论（metrix/CLAUDE.md 第 11 节 b 款）；基准未重跑，取自 E2B 正式记录（种子 101，DEV）。
