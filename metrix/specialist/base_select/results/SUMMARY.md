SANDBOX：不是证据

# base_select · 汇总（exam_v1 DEV，不经训练，字母打分）

判读线见 `metrix/specialist/base_select/README.md` 第 3 节（运行前写定）。本表不含推荐；选择由 Owner 做。
正确率 = 正确数 / 题数；「tie」（最大 logit 并列）计为错。batch 大小 8。

## 1. 候选与可训练线（由 config.json 的字段算；GB = 10^9 字节）

| 候选 | 参数量 | bf16 权重 GB | 全参数 AdamW 估算 GB（16 字节/参数） | 与 80 GB 的差 | 可训练线 | 按 SB16 实测比例放大 GB（估算 × 1.33，只作参照） |
|---|---|---|---|---|---|---|
| Qwen/Qwen3-1.7B | 1720574976 | 3.441 | 27.529 | -52.471 | 估算不超过 80 GB | 36.614 |
| Qwen/Qwen3-4B | 4022468096 | 8.045 | 64.359 | -15.641 | 估算不超过 80 GB | 85.597 |
| Qwen/Qwen3-8B | 8190735360 | 16.381 | 131.052 | +51.052 | 单张 A100 不能全参数训练 | 174.299 |
| microsoft/Phi-4-mini-instruct | 3836021760 | 7.672 | 61.376 | -18.624 | 估算不超过 80 GB | 81.630 |

最后一列（Review Gate 裁决 2）：1.7B 在 SB16 的训练步峰值 36.7 GB ÷ 公式值 27.5 GB = 1.33，各候选的公式值乘 1.33，只作参照；不改变可训练线与「进不进选择范围」的判定。某个候选能否全参数训练，要另做实测，不凭此列。

## 2. 正确率：模型 × 提示 × 类

猜测线：LAYER 0.143，CONFLICT 0.25，MATCH 0.25。

| 模型 | 提示 | LAYER (120) | CONFLICT (120) | MATCH (120) | 全部 (360) | tie 数 |
|---|---|---|---|---|---|---|
| qwen3-1.7b | (a) | 0.1500 | 0.2667 | 0.3333 | 0.2500 (90/360) | 14 |
| qwen3-1.7b | (b) | 0.4000 | 0.6000 | 0.4833 | 0.4944 (178/360) | 11 |
| qwen3-4b | (a) | 0.3667 | 0.4167 | 0.4667 | 0.4167 (150/360) | 4 |
| qwen3-4b | (b) | 0.7333 | 0.9917 | 0.8250 | 0.8500 (306/360) | 0 |
| phi-4-mini-instruct | (a) | 0.2417 | 0.2750 | 0.3083 | 0.2750 (99/360) | 40 |
| phi-4-mini-instruct | (b) | 0.6500 | 0.9417 | 0.7167 | 0.7694 (277/360) | 13 |
| qwen3-8b | (a) | 0.4167 | 0.3417 | 0.4250 | 0.3944 (142/360) | 7 |
| qwen3-8b | (b) | 0.9917 | 0.9750 | 0.9000 | 0.9556 (344/360) | 0 |

## 3. 读规则能力：(b) − (a)（(b) 是上限参照）

| 模型 | LAYER | CONFLICT | MATCH | 全部 |
|---|---|---|---|---|
| qwen3-1.7b | +0.2500 | +0.3333 | +0.1500 | +0.2444 |
| qwen3-4b | +0.3667 | +0.5750 | +0.3583 | +0.4333 |
| phi-4-mini-instruct | +0.4083 | +0.6667 | +0.4083 | +0.4944 |
| qwen3-8b | +0.5750 | +0.6333 | +0.4750 | +0.5611 |

## 4. 两两之差与分辨线（单类差 < 0.07、全部差 < 0.04 视为分不出）

| 提示 | 模型对 | 范围 | 正确率之差 | 判读 |
|---|---|---|---|---|
| (a) | qwen3-4b − qwen3-1.7b | LAYER | +0.2167 | 差不小于分辨线 |
| (a) | qwen3-4b − qwen3-1.7b | CONFLICT | +0.1500 | 差不小于分辨线 |
| (a) | qwen3-4b − qwen3-1.7b | MATCH | +0.1333 | 差不小于分辨线 |
| (a) | qwen3-4b − qwen3-1.7b | 全部 | +0.1667 | 差不小于分辨线 |
| (a) | phi-4-mini-instruct − qwen3-1.7b | LAYER | +0.0917 | 差不小于分辨线 |
| (a) | phi-4-mini-instruct − qwen3-1.7b | CONFLICT | +0.0083 | 分不出 |
| (a) | phi-4-mini-instruct − qwen3-1.7b | MATCH | -0.0250 | 分不出 |
| (a) | phi-4-mini-instruct − qwen3-1.7b | 全部 | +0.0250 | 分不出 |
| (a) | qwen3-8b − qwen3-1.7b | LAYER | +0.2667 | 差不小于分辨线 |
| (a) | qwen3-8b − qwen3-1.7b | CONFLICT | +0.0750 | 差不小于分辨线 |
| (a) | qwen3-8b − qwen3-1.7b | MATCH | +0.0917 | 差不小于分辨线 |
| (a) | qwen3-8b − qwen3-1.7b | 全部 | +0.1444 | 差不小于分辨线 |
| (a) | phi-4-mini-instruct − qwen3-4b | LAYER | -0.1250 | 差不小于分辨线 |
| (a) | phi-4-mini-instruct − qwen3-4b | CONFLICT | -0.1417 | 差不小于分辨线 |
| (a) | phi-4-mini-instruct − qwen3-4b | MATCH | -0.1583 | 差不小于分辨线 |
| (a) | phi-4-mini-instruct − qwen3-4b | 全部 | -0.1417 | 差不小于分辨线 |
| (a) | qwen3-8b − qwen3-4b | LAYER | +0.0500 | 分不出 |
| (a) | qwen3-8b − qwen3-4b | CONFLICT | -0.0750 | 差不小于分辨线 |
| (a) | qwen3-8b − qwen3-4b | MATCH | -0.0417 | 分不出 |
| (a) | qwen3-8b − qwen3-4b | 全部 | -0.0222 | 分不出 |
| (a) | qwen3-8b − phi-4-mini-instruct | LAYER | +0.1750 | 差不小于分辨线 |
| (a) | qwen3-8b − phi-4-mini-instruct | CONFLICT | +0.0667 | 分不出 |
| (a) | qwen3-8b − phi-4-mini-instruct | MATCH | +0.1167 | 差不小于分辨线 |
| (a) | qwen3-8b − phi-4-mini-instruct | 全部 | +0.1194 | 差不小于分辨线 |
| (b) | qwen3-4b − qwen3-1.7b | LAYER | +0.3333 | 差不小于分辨线 |
| (b) | qwen3-4b − qwen3-1.7b | CONFLICT | +0.3917 | 差不小于分辨线 |
| (b) | qwen3-4b − qwen3-1.7b | MATCH | +0.3417 | 差不小于分辨线 |
| (b) | qwen3-4b − qwen3-1.7b | 全部 | +0.3556 | 差不小于分辨线 |
| (b) | phi-4-mini-instruct − qwen3-1.7b | LAYER | +0.2500 | 差不小于分辨线 |
| (b) | phi-4-mini-instruct − qwen3-1.7b | CONFLICT | +0.3417 | 差不小于分辨线 |
| (b) | phi-4-mini-instruct − qwen3-1.7b | MATCH | +0.2333 | 差不小于分辨线 |
| (b) | phi-4-mini-instruct − qwen3-1.7b | 全部 | +0.2750 | 差不小于分辨线 |
| (b) | qwen3-8b − qwen3-1.7b | LAYER | +0.5917 | 差不小于分辨线 |
| (b) | qwen3-8b − qwen3-1.7b | CONFLICT | +0.3750 | 差不小于分辨线 |
| (b) | qwen3-8b − qwen3-1.7b | MATCH | +0.4167 | 差不小于分辨线 |
| (b) | qwen3-8b − qwen3-1.7b | 全部 | +0.4611 | 差不小于分辨线 |
| (b) | phi-4-mini-instruct − qwen3-4b | LAYER | -0.0833 | 差不小于分辨线 |
| (b) | phi-4-mini-instruct − qwen3-4b | CONFLICT | -0.0500 | 分不出 |
| (b) | phi-4-mini-instruct − qwen3-4b | MATCH | -0.1083 | 差不小于分辨线 |
| (b) | phi-4-mini-instruct − qwen3-4b | 全部 | -0.0806 | 差不小于分辨线 |
| (b) | qwen3-8b − qwen3-4b | LAYER | +0.2583 | 差不小于分辨线 |
| (b) | qwen3-8b − qwen3-4b | CONFLICT | -0.0167 | 分不出 |
| (b) | qwen3-8b − qwen3-4b | MATCH | +0.0750 | 差不小于分辨线 |
| (b) | qwen3-8b − qwen3-4b | 全部 | +0.1056 | 差不小于分辨线 |
| (b) | qwen3-8b − phi-4-mini-instruct | LAYER | +0.3417 | 差不小于分辨线 |
| (b) | qwen3-8b − phi-4-mini-instruct | CONFLICT | +0.0333 | 分不出 |
| (b) | qwen3-8b − phi-4-mini-instruct | MATCH | +0.1833 | 差不小于分辨线 |
| (b) | qwen3-8b − phi-4-mini-instruct | 全部 | +0.1861 | 差不小于分辨线 |

## 5. 模型 × 提示 × 类 × 步数 × 通用/专有（正确率，正确数/题数）

| 模型 | 提示 | 类 | 步数 | 通用 | 专有 |
|---|---|---|---|---|---|
| qwen3-1.7b | (a) | LAYER | 1 | 0.2105 (4/19) | 0.2857 (6/21) |
| qwen3-1.7b | (a) | LAYER | 2 | 0.1053 (2/19) | 0.1429 (3/21) |
| qwen3-1.7b | (a) | LAYER | 3 | 0.0526 (1/19) | 0.0952 (2/21) |
| qwen3-1.7b | (a) | CONFLICT | 1 | 0.5625 (9/16) | 0.0417 (1/24) |
| qwen3-1.7b | (a) | CONFLICT | 2 | 0.5000 (7/14) | 0.1923 (5/26) |
| qwen3-1.7b | (a) | CONFLICT | 3 | 0.3333 (4/12) | 0.2143 (6/28) |
| qwen3-1.7b | (a) | MATCH | 1 | 0.6111 (11/18) | 0.1364 (3/22) |
| qwen3-1.7b | (a) | MATCH | 2 | 0.6429 (9/14) | 0.0769 (2/26) |
| qwen3-1.7b | (a) | MATCH | 3 | 0.8000 (8/10) | 0.2333 (7/30) |
| qwen3-1.7b | (b) | LAYER | 1 | 0.7895 (15/19) | 0.9048 (19/21) |
| qwen3-1.7b | (b) | LAYER | 2 | 0.1579 (3/19) | 0.1429 (3/21) |
| qwen3-1.7b | (b) | LAYER | 3 | 0.2105 (4/19) | 0.1905 (4/21) |
| qwen3-1.7b | (b) | CONFLICT | 1 | 0.8125 (13/16) | 0.6250 (15/24) |
| qwen3-1.7b | (b) | CONFLICT | 2 | 0.5000 (7/14) | 0.6538 (17/26) |
| qwen3-1.7b | (b) | CONFLICT | 3 | 0.5833 (7/12) | 0.4643 (13/28) |
| qwen3-1.7b | (b) | MATCH | 1 | 0.8889 (16/18) | 0.4545 (10/22) |
| qwen3-1.7b | (b) | MATCH | 2 | 0.6429 (9/14) | 0.3846 (10/26) |
| qwen3-1.7b | (b) | MATCH | 3 | 0.9000 (9/10) | 0.1333 (4/30) |
| qwen3-4b | (a) | LAYER | 1 | 0.5789 (11/19) | 0.5714 (12/21) |
| qwen3-4b | (a) | LAYER | 2 | 0.1579 (3/19) | 0.4286 (9/21) |
| qwen3-4b | (a) | LAYER | 3 | 0.2632 (5/19) | 0.1905 (4/21) |
| qwen3-4b | (a) | CONFLICT | 1 | 0.5000 (8/16) | 0.2917 (7/24) |
| qwen3-4b | (a) | CONFLICT | 2 | 0.7143 (10/14) | 0.3846 (10/26) |
| qwen3-4b | (a) | CONFLICT | 3 | 0.4167 (5/12) | 0.3571 (10/28) |
| qwen3-4b | (a) | MATCH | 1 | 0.7778 (14/18) | 0.3636 (8/22) |
| qwen3-4b | (a) | MATCH | 2 | 0.7857 (11/14) | 0.3462 (9/26) |
| qwen3-4b | (a) | MATCH | 3 | 0.8000 (8/10) | 0.2000 (6/30) |
| qwen3-4b | (b) | LAYER | 1 | 1.0000 (19/19) | 1.0000 (21/21) |
| qwen3-4b | (b) | LAYER | 2 | 0.6842 (13/19) | 0.7619 (16/21) |
| qwen3-4b | (b) | LAYER | 3 | 0.4211 (8/19) | 0.5238 (11/21) |
| qwen3-4b | (b) | CONFLICT | 1 | 1.0000 (16/16) | 1.0000 (24/24) |
| qwen3-4b | (b) | CONFLICT | 2 | 1.0000 (14/14) | 1.0000 (26/26) |
| qwen3-4b | (b) | CONFLICT | 3 | 1.0000 (12/12) | 0.9643 (27/28) |
| qwen3-4b | (b) | MATCH | 1 | 0.9444 (17/18) | 0.9545 (21/22) |
| qwen3-4b | (b) | MATCH | 2 | 1.0000 (14/14) | 0.6923 (18/26) |
| qwen3-4b | (b) | MATCH | 3 | 1.0000 (10/10) | 0.6333 (19/30) |
| phi-4-mini-instruct | (a) | LAYER | 1 | 0.3684 (7/19) | 0.3810 (8/21) |
| phi-4-mini-instruct | (a) | LAYER | 2 | 0.1053 (2/19) | 0.2381 (5/21) |
| phi-4-mini-instruct | (a) | LAYER | 3 | 0.2105 (4/19) | 0.1429 (3/21) |
| phi-4-mini-instruct | (a) | CONFLICT | 1 | 0.3125 (5/16) | 0.2083 (5/24) |
| phi-4-mini-instruct | (a) | CONFLICT | 2 | 0.3571 (5/14) | 0.2308 (6/26) |
| phi-4-mini-instruct | (a) | CONFLICT | 3 | 0.0833 (1/12) | 0.3929 (11/28) |
| phi-4-mini-instruct | (a) | MATCH | 1 | 0.5000 (9/18) | 0.2273 (5/22) |
| phi-4-mini-instruct | (a) | MATCH | 2 | 0.5000 (7/14) | 0.2308 (6/26) |
| phi-4-mini-instruct | (a) | MATCH | 3 | 0.4000 (4/10) | 0.2000 (6/30) |
| phi-4-mini-instruct | (b) | LAYER | 1 | 0.9474 (18/19) | 1.0000 (21/21) |
| phi-4-mini-instruct | (b) | LAYER | 2 | 0.5789 (11/19) | 0.7143 (15/21) |
| phi-4-mini-instruct | (b) | LAYER | 3 | 0.2632 (5/19) | 0.3810 (8/21) |
| phi-4-mini-instruct | (b) | CONFLICT | 1 | 1.0000 (16/16) | 1.0000 (24/24) |
| phi-4-mini-instruct | (b) | CONFLICT | 2 | 1.0000 (14/14) | 0.9615 (25/26) |
| phi-4-mini-instruct | (b) | CONFLICT | 3 | 0.7500 (9/12) | 0.8929 (25/28) |
| phi-4-mini-instruct | (b) | MATCH | 1 | 0.8889 (16/18) | 0.7273 (16/22) |
| phi-4-mini-instruct | (b) | MATCH | 2 | 0.7857 (11/14) | 0.7308 (19/26) |
| phi-4-mini-instruct | (b) | MATCH | 3 | 1.0000 (10/10) | 0.4667 (14/30) |
| qwen3-8b | (a) | LAYER | 1 | 0.6316 (12/19) | 0.6667 (14/21) |
| qwen3-8b | (a) | LAYER | 2 | 0.3684 (7/19) | 0.3810 (8/21) |
| qwen3-8b | (a) | LAYER | 3 | 0.2105 (4/19) | 0.2381 (5/21) |
| qwen3-8b | (a) | CONFLICT | 1 | 0.5625 (9/16) | 0.0417 (1/24) |
| qwen3-8b | (a) | CONFLICT | 2 | 0.5000 (7/14) | 0.4231 (11/26) |
| qwen3-8b | (a) | CONFLICT | 3 | 0.6667 (8/12) | 0.1786 (5/28) |
| qwen3-8b | (a) | MATCH | 1 | 0.7778 (14/18) | 0.2273 (5/22) |
| qwen3-8b | (a) | MATCH | 2 | 0.7857 (11/14) | 0.1923 (5/26) |
| qwen3-8b | (a) | MATCH | 3 | 0.7000 (7/10) | 0.3000 (9/30) |
| qwen3-8b | (b) | LAYER | 1 | 1.0000 (19/19) | 1.0000 (21/21) |
| qwen3-8b | (b) | LAYER | 2 | 1.0000 (19/19) | 1.0000 (21/21) |
| qwen3-8b | (b) | LAYER | 3 | 0.9474 (18/19) | 1.0000 (21/21) |
| qwen3-8b | (b) | CONFLICT | 1 | 1.0000 (16/16) | 1.0000 (24/24) |
| qwen3-8b | (b) | CONFLICT | 2 | 1.0000 (14/14) | 0.9615 (25/26) |
| qwen3-8b | (b) | CONFLICT | 3 | 1.0000 (12/12) | 0.9286 (26/28) |
| qwen3-8b | (b) | MATCH | 1 | 1.0000 (18/18) | 1.0000 (22/22) |
| qwen3-8b | (b) | MATCH | 2 | 1.0000 (14/14) | 0.8462 (22/26) |
| qwen3-8b | (b) | MATCH | 3 | 1.0000 (10/10) | 0.7333 (22/30) |

## 6. 运行记录（详见 `manifest.json`）

| 模型 | 状态 | revision | 复算 20 题 × 2 种提示 | 参数量与 config 公式相同 | 耗时（秒） |
|---|---|---|---|---|---|
| qwen3-1.7b | DONE | `70d244cc86ccca08cf5af4e1e306ecf908b1ad5e` | 相同 | 是 | 30.3 |
| qwen3-4b | DONE | `1cfa9a7208912126459214e8b04321603b3df60c` | 相同 | 是 | 56.0 |
| phi-4-mini-instruct | DONE | `cfbefacb99257ffa30c83adab238a50856ac3083` | 相同 | 是 | 48.6 |
| qwen3-8b | DONE | `b968826d9c46dd6066d109eabc6255188de91218` | 相同 | 是 | 94.8 |

GPU：NVIDIA A100 80GB PCIe；驱动 595.112.13；torch 2.11.0+cu130；transformers 5.22.2；运行提交 20ce69c68d635a9d10202b449a823a99c26e6eeb；GPU 时钟 235.3 秒（上限 3600）。

可训练线（C4）：Qwen/Qwen3-8B 标「单张 A100 不能全参数训练」，只作参照，不进 Owner 的选择范围。
