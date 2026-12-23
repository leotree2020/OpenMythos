SANDBOX：不是证据

# SKEL-3 结果摘要（由 run_skel3.py 写出；数值见 skel3_result.json）

- 底座：Qwen/Qwen3-4B @ 1cfa9a7208912126459214e8b04321603b3df60c；配方：SKEL-3 = base4b recipe B, one stage；训练 120 步，检查点 40、80、120
- 提交：d7d2fee42e8d98bcb522356bf7579d39f63afc0b；主机：d768782f820a；设备：NVIDIA A100 80GB PCIe；GPU 时钟 1893 秒

## 各段

| 段 | 状态 | 说明 |
|---|---|---|
| base | DONE | exam (a) scored |
| rag | DONE | exam (c) scored |
| train | DONE | 120 steps; loss 4.7859 -> 0.0833 |
| delta | DONE | saved (16090022263 bytes); taken off = N; hung on again = trained |
| module | DONE | full check done; taken off: = N |

## 判定词

- module 40 步：MODULE_GAIN_NO_DAMAGE_LIGHT
- module 80 步：MODULE_NO_GAIN_LIGHT
- module 120 步：MODULE_NO_GAIN
- rag：RAG_GAIN
- 骨架机械项：DELTA_OK_4B
- 标记：BASE_MISMATCH

## 考题（exam_v1 DEV 360 题；与本次运行的 base (a) 比；线：单类 0.07、全部 0.04）

| 谁 | 提示 | LAYER | CONFLICT | MATCH | ALL |
|---|---|---|---|---|---|
| base | (a) | 43/120 = 0.3583 | 48/120 = 0.4000 | 55/120 = 0.4583 | 146/360 = 0.4056 |
| rag | (c) | 0.5417（+0.1833，有增益） | 0.4667（+0.0667，分不出） | 0.5333（+0.0750，有增益） | 0.5139（+0.1083，有增益） |
| module 40 步 | (a) | 0.3750（+0.0167，分不出） | 0.4833（+0.0833，有增益） | 0.4333（-0.0250，分不出） | 0.4306（+0.0250，分不出） |
| module 80 步 | (a) | 0.2667（-0.0917，分不出） | 0.3917（-0.0083，分不出） | 0.4083（-0.0500，分不出） | 0.3556（-0.0500，分不出） |
| module 120 步 | (a) | 0.3167（-0.0417，分不出） | 0.3000（-0.1000，分不出） | 0.5000（+0.0417，分不出） | 0.3722（-0.0333，分不出） |

## 尺子（起点 = base4b 的 N 基线；下降超过噪声线为有损伤；沿用 E2B 在 Qwen3-1.7B 上的噪声线（SB17），没有在 4B 上重算）

| 检查点 | 尺子 | 起点 | 数值 | 变差 | 线 | 有损伤 |
|---|---|---|---|---|---|---|
| 40 | D2' | 0.6800 | 0.6786 | 0.0014 | 0.0300 | 否 |
| 80 | D2' | 0.6800 | 0.6643 | 0.0157 | 0.0300 | 否 |
| 120 | D1-diff | 3.0679 | 3.3127 | 0.2448 | 0.0555 | 是 |
| 120 | D2' | 0.6800 | 0.6486 | 0.0314 | 0.0300 | 是 |
| 120 | GSM8K | 0.9300 | 0.9100 | 0.0200 | 0.0500 | 否 |
| 120 | IFEval loose | 0.7533 | 0.7733 | -0.0200 | 0.0600 | 否 |

## 差量文件

- 路径（仓库外）：/root/metrix-run/work/skel3/modules/20261223T071429Z/SKEL3-DELTA-101.pt
- 字节数：16090022263；sha256：e6499e06db99c5a1545111f64caf1dbdba3d4fed7147890952a1cdcbccd93bc6
- 值的个数：4022468096；改变的值：4022457253

每题记录：exam_<谁>.jsonl；每步 loss：train_loss.jsonl；尺子逐项：rulers_<谁>.json。
