# base_select Owner 消息原文

SANDBOX：不是证据

- 收到时间：2026-12-21 15:27:53 JST（2026-12-21 06:27:53 UTC）
- 时间来源：Executor 收到消息后执行的第一条命令中 `date -u` 与 `TZ=Asia/Tokyo date` 的输出（消息本身不带时间戳）
- 运行环境：Claude Code 远程云容器（Linux），仅 CPU
- 消息中写明的批准：Owner 于 2026-12-21 15:25 JST 看过 SAMPLES.md 后批准进入选型；发出本消息即批准
- 收到时分支 metrix-e2 的最新提交：472c6a74（与消息所写 472c6a7 相符）

以下为消息原文（逐字）：

----

读 CLAUDE.md、metrix/CLAUDE.md（含第 11、12 节）、metrix/specialist/exam_v1/README.md、metrix/e2b/src/metrix_e2b/damage_data.py（d2_prompt、check_letter_tokens：D2' 的字母打分方式）、metrix/e2b/src/metrix_e2b/damage_e2.py。

本消息是「做能用的模型」第二步的第二份任务：底座选型的准备 base_select（SANDBOX；只写代码与测试，不碰 GPU；做完停下）。这一步回答的问题：几个候选开源底座不经训练在 exam_v1 上各答多少，以便 Owner 选底座。Owner 于 2026-12-21 15:25 JST 看过 SAMPLES.md 后批准进入选型。发出本消息即批准。你是 Executor。分支 metrix-e2，最新提交应为 472c6a7 开头，不符就停下报告。本任务只用 CPU：不下载、不加载任何模型权重（分词器也不下载），不调用任何模型，不训练。不生成、不打开任何 TEST 文件。只做普通推送，不 force push，不推送标签，不经 PR。只在 metrix/specialist/base_select/ 下写，外加第 F 条允许的一个文件；其余一律不改。提交数上限 4 个。SANDBOX 不送审。

第一步：把本消息原文与收到时间（JST 与 UTC）存为 metrix/specialist/base_select/OWNER_MESSAGE.md，提交并推送。

A. 候选（写死在 candidates.json，含 HF 名称与 revision 字段；revision 现在留空字符串，由运行日在机器上填入并记录）
1. Qwen/Qwen3-1.7B（现底座，revision 用 E2B 固定的 70d244cc；作为参照）
2. Qwen/Qwen3-4B
3. Qwen/Qwen3-8B
4. microsoft/Phi-4-mini-instruct
不加别的候选；gated（需网页同意许可）的模型不用。每个候选记录：参数量、bf16 权重大小（GB）、按 16 字节/参数估算的全参数 AdamW 训练显存（GB）、与 80 GB 的差。这几个数由程序从 HF config 的字段算（运行日从本地已下载的 config.json 读，准备阶段只写代码）。

B. 答题方式（与 D2' 相同的字母打分，不生成文本）
1. 提示 = exam_v1 的 prompt_a 或 prompt_b 原文，不改一字；经各模型自己的 chat template，一个 user 轮，add_generation_prompt=true；Qwen3 用 enable_thinking=false；Phi 按其模板。
2. 打分：取下一 token 在各选项字母上的 logit，最大者为答案；每个模型运行前用 check_letter_tokens 的同样办法核对各选项字母是单 token，不是就停下报告。LAYER 7 个字母 A–G，其余 A–D。
3. 只用 DEV 360 题；每题 × 两种提示 (a)(b) × 4 模型，共 2880 次前向。不用 (c)。
4. 逐题记录：模型、提示种类、题号、各字母 logit、选中字母、是否正确；汇总按 模型 × 提示 × 类 × 步数 × 通用/专有 给正确率与题数。
5. 随机性：全部确定性前向，bf16，batch 可大于 1 但记录 batch 大小；同一模型逐题结果两次运行须相同（运行日抽 20 题复算一次核对，写入报告）。

C. 判读线（写进 README，运行日不得改）
1. 猜测线：LAYER 1/7 = 0.143，CONFLICT 与 MATCH 0.25。
2. 分辨线：单类 120 题，两模型差 < 0.07 视为分不出；全部 360 题，差 < 0.04 视为分不出。
3. 读规则能力：(b) − (a)。(b) 是上限参照。
4. 可训练线：全参数 AdamW 估算 > 80 GB 的候选，标「单张 A100 不能全参数训练」，只作参照，不进 Owner 的选择范围。
5. 不写「推荐」。选择由 Owner 做；改动固定项「模型」须 Owner 批准并提交记录。

D. 运行手册 RUN_ON_A100.md（供运行日照抄）
1. 机器：Runpod A100 80GB PCIe，与 SKEL-2 同一模板；GPU 时间上限 60 分钟（含下载），55 分钟后不开新模型，60 分钟硬停，已完成的模型照常提交。
2. 顺序：1.7B → 4B → Phi-4-mini → 8B；每个模型做完立刻写结果文件并 git add 明确路径提交推送，再下载下一个。
3. 开始前核对：分支头、exam_v1 数据文件的 sha256 与 README 一致、GPU 型号字符串含 "A100" 与 "80GB"。
4. 产出：results/<model>/per_question.jsonl、summary.json；results/SUMMARY.md 汇总表；manifest.json（各候选实际 revision、权重文件 sha256 列表或 HF 的 commit hash、GPU 型号、驱动、torch 与 transformers 版本、每模型耗时）。
5. 不在机器上改代码；出错停下报告。

E. 测试（CPU，用一个 10 参数以内的假模型与假分词器）
1. 提示拼装对 exam_v1 每题原文不变；字母集合按题型正确；logit 取最大的判定；汇总表的分母等于题数；两次运行结果逐字节相同；候选列表只含 A 条四个；显存估算公式的数值例子。

F. 骨架旧测试：metrix/skeleton/test_skel.py 里两项因仓库状态（1b 结果已提交、run-commit 手工断言）失败的测试，改成与当前仓库状态一致，单独一个提交，只改这一个文件，提交信息写明原因。改后 test_skel.py 全部通过。

G. 停点
完成后停下。最终回复写明：全部提交；candidates.json 原文；RUN_ON_A100.md 原文；测试数与结果；你认为定义含糊之处与所做的选择。发现某项无法按定义实现：停下报告，不自行改定义。
