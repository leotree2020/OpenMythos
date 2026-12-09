SANDBOX：不是证据

**SMOKE — CPU smoke run: random small model, synthetic data, designed D2' masses; not a result**

# SB4 结果摘要（冒烟）

- 结束原因：complete: 4 models；GPU 时钟 256 秒（2026-12-09T03:37:42Z UTC 写出）；设备：cpu (smoke)
- 数据：合成数据（冒烟）：每批 20 条 learned fact；GSM8K、IFEval 为真实来源的前几条
- 全部为 DEV（E2 数据）与 GSM8K 的 train 划分、IFEval；种子 101；不打开任何 TEST 文件。差值均为「该模型 − 本次运行的 N」；区间为 95% bootstrap 区间（已计算）。

## 总表

| 模型 | 状态 | Acq1 | D1-diff（ΔNLL） | D2 现行（acc_d2） | 字母概率之和中位数 | D2' | GSM8K | IFEval strict | IFEval loose |
|---|---|---|---|---|---|---|---|---|---|
| N | DONE | 3/10（0.3000） | 0（参照） | 1/6（0.1667） [0.0000, 0.5000] | 2.837e-05 [2.827e-05, 2.842e-05] | 1/3（0.3333） [0.0000, 0.6667] | 0 [0.0000, 0.0000] | 0 [0.0000, 0.0000] | 0 [0.0000, 0.0000] |
| F | DONE | 3/10（0.3000）；Δ +0.0000 [-0.2000, +0.2000] | -0.0010 [-0.0015, -0.0004] | 1/6（0.1667）；Δ +0.0000 [+0.0000, +0.0000] | 2.809e-05；Δ -2.799e-07 [-3.354e-07, -1.952e-07] | 1/3（0.3333）；Δ +0.0000 [+0.0000, +0.0000] | 0；Δ +0.0000 [+0.0000, +0.0000] | 0；Δ +0.0000 [+0.0000, +0.0000] | 0；Δ +0.0000 [+0.0000, +0.0000] |
| A | DONE | 3/10（0.3000）；Δ +0.0000 [-0.2000, +0.2000] | -0.0039 [-0.0056, -0.0021] | 0；Δ -0.1667 [-0.5000, +0.0000] | 2.959e-05；Δ +1.224e-06 [+1.158e-06, +1.374e-06] | 1/3（0.3333）；Δ +0.0000 [+0.0000, +0.0000] | 0；Δ +0.0000 [+0.0000, +0.0000] | 0；Δ +0.0000 [+0.0000, +0.0000] | 0；Δ +0.0000 [+0.0000, +0.0000] |
| R-T | DONE | 3/10（0.3000）；Δ +0.0000 [-0.2000, +0.2000] | -0.0250 [-0.0259, -0.0242] | 1/6（0.1667）；Δ +0.0000 [+0.0000, +0.0000] | 2.776e-05；Δ -6.009e-07 [-6.499e-07, -5.086e-07] | 1/3（0.3333）；Δ +0.0000 [+0.0000, +0.0000] | 0；Δ +0.0000 [+0.0000, +0.0000] | 0；Δ +0.0000 [+0.0000, +0.0000] | 0；Δ +0.0000 [+0.0000, +0.0000] |

N 行为数值及其区间；其余行为「数值；Δ 相对 N [区间]」，D1-diff 列为相对 N 的 ΔNLL [区间]（越大越差）。Acq1 区间按事实分层重抽样（E2B 第 8 节）；D2、D2'、GSM8K、IFEval 为逐条配对差的重抽样；字母概率之和为中位数之差（逐条配对重抽样）。

D2'：方式 2 chat-first（chat(p); next token 'A'..'D' (no assistant prefix)）

## 第 1 项：D2 的诊断（N，D2 DEV 6 条）

- 四个字母 token 的概率之和：中位数 2.84e-05，第 10 百分位 2.83e-05，第 90 百分位 2.84e-05（均值 2.84e-05，最小 2.82e-05，最大 2.84e-05）
- 打分位置上概率最高的 token 为四个字母之一的条数：0 / 6
- N 的 acc_d2：1/6（0.1667）；冒烟：没有记录可比（与本次 N 的完整评测逐位比较，见 diag_vs_evaluation）

| 名次 | token（解码） | id | 条数 |
|---|---|---|---|
| 1 | ` is` | 374 | 6 |

## 第 2 项：候选打分方式（N，D2 DEV 前 6 条）

| 序号 | 方式 | 构造 | 字母概率之和中位数 | N 的准确率 | 每条耗时（秒） |
|---|---|---|---|---|---|
| 1 | F1 | chat(p) + 'The answer is'; next token ' A'..' D' (current D2) | 2.837e-05 | 1/6（0.1667） | 0.0269 |
| 2 | chat-first | chat(p); next token 'A'..'D' (no assistant prefix) | 2.459e-05 | 1/3（0.3333） | 0.0233 |
| 3 | chat-only | chat(p + LETTER_ONLY); next token 'A'..'D' | 2.552e-05 | 1/6（0.1667） | 0.0346 |
| 4 | plain | I + '\n\nQuestion: ' + q + '\nAnswer:' (no chat template); next token ' A'..' D' | 2.603e-05 | 1/6（0.1667） | 0.0203 |

选定规则（写死）：字母概率之和中位数 ≥ 0.5 的方式中 N 的准确率最高者；并列取序号小的；没有则不设 D2'。

## 复现核对（第 5 项）

- smoke run: the smoke model has no reference record

## 耗时（GPU 时钟秒，按模型与操作种类）

| 模型 | 操作种类 | 秒 |
|---|---|---|
| N | a2 | 0.6 |
| N | d2_diag | 0.2 |
| N | d2prime | 0.2 |
| N | evaluation | 23.7 |
| N | gen_gsm8k | 0.8 |
| N | gen_ifeval | 0.4 |
| N | load | 0.2 |
| N | verify_n | 0.1 |
| F | d2prime | 0.1 |
| F | evaluation | 22.6 |
| F | gen_gsm8k | 0.7 |
| F | gen_ifeval | 0.3 |
| F | load | 0.3 |
| F | state_sha | 0.1 |
| F | step_none | 37.0 |
| A | base_copy | 0.0 |
| A | d2prime | 0.1 |
| A | evaluation | 22.9 |
| A | gen_gsm8k | 0.7 |
| A | gen_ifeval | 0.3 |
| A | load | 0.2 |
| A | state_sha | 0.1 |
| A | step_A-text-only | 49.3 |
| R-T | d2prime | 0.1 |
| R-T | evaluation | 22.5 |
| R-T | gen_gsm8k | 0.7 |
| R-T | gen_ifeval | 0.3 |
| R-T | load | 0.2 |
| R-T | state_sha | 0.1 |
| R-T | step_R-T | 70.0 |

| 模型 | 评测 | 条数 | 生成 token 数（均值 / 中位数 / 最大） | 截断（达 512） | 无数字可抽取 | 秒 |
|---|---|---|---|---|---|---|
| N | GSM8K | 7 | 8.0 / 8 / 8 | 7 | 7 | 0.8 |
| N | IFEval | 5 | 8.0 / 8 / 8 | 5 | — | 0.4 |
| F | GSM8K | 7 | 8.0 / 8 / 8 | 7 | 7 | 0.7 |
| F | IFEval | 5 | 8.0 / 8 / 8 | 5 | — | 0.3 |
| A | GSM8K | 7 | 8.0 / 8 / 8 | 7 | 7 | 0.7 |
| A | IFEval | 5 | 8.0 / 8 / 8 | 5 | — | 0.3 |
| R-T | GSM8K | 7 | 8.0 / 8 / 8 | 7 | 7 | 0.7 |
| R-T | IFEval | 5 | 8.0 / 8 / 8 | 5 | — | 0.3 |

- N：complete: diag, a2, d2prime, evaluation, gsm8k, ifeval
- F：complete: train, evaluation, d2prime, gsm8k, ifeval
- A：complete: train, evaluation, d2prime, gsm8k, ifeval
- R-T：complete: train, evaluation, d2prime, gsm8k, ifeval

注：SB4 用到的 IFEval 条目以后只能划入 DEV。SANDBOX 结果不参与任何 Gate，不进入任何正式结论（metrix/CLAUDE.md 第 11 节 b 款）。
