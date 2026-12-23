SANDBOX：不是证据

# SKEL-3 结果摘要（由 run_skel3.py 写出；数值见 skel3_result.json）

- 底座：Qwen/Qwen3-4B @ 1cfa9a7208912126459214e8b04321603b3df60c；配方：SKEL-3 = base4b recipe B, one stage；训练 120 步，检查点 40、80、120
- 提交：d7d2fee42e8d98bcb522356bf7579d39f63afc0b；主机：d768782f820a；设备：NVIDIA A100 80GB PCIe；GPU 时钟 202 秒

## 各段

| 段 | 状态 | 说明 |
|---|---|---|
| base | DONE | exam (a) scored |
| rag | DONE | exam (c) scored |
| train | NOT_RUN | not reached |
| delta | NOT_RUN | not reached |
| module | NOT_RUN | not reached |

## 判定词

- module 40 步：（没有判定词）；未测：exam (a) of step 40 or of base
- module 80 步：（没有判定词）；未测：exam (a) of step 80 or of base
- module 120 步：（没有判定词）；未测：exam (a) of step 120 or of base
- rag：RAG_GAIN
- 骨架机械项：DELTA_FAIL_4B；未测：detached_equals_n、reattached_equals_trained
- 标记：BASE_MISMATCH

## 考题（exam_v1 DEV 360 题；与本次运行的 base (a) 比；线：单类 0.07、全部 0.04）

| 谁 | 提示 | LAYER | CONFLICT | MATCH | ALL |
|---|---|---|---|---|---|
| base | (a) | 43/120 = 0.3583 | 48/120 = 0.4000 | 55/120 = 0.4583 | 146/360 = 0.4056 |
| rag | (c) | 0.5417（+0.1833，有增益） | 0.4667（+0.0667，分不出） | 0.5333（+0.0750，有增益） | 0.5139（+0.1083，有增益） |

## 尺子（起点 = base4b 的 N 基线；下降超过噪声线为有损伤；沿用 E2B 在 Qwen3-1.7B 上的噪声线（SB17），没有在 4B 上重算）

| 检查点 | 尺子 | 起点 | 数值 | 变差 | 线 | 有损伤 |
|---|---|---|---|---|---|---|

每题记录：exam_<谁>.jsonl；每步 loss：train_loss.jsonl；尺子逐项：rulers_<谁>.json。
