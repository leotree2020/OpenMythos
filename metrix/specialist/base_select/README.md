SANDBOX：不是证据

# base_select · 底座选型的准备（exam_v1 DEV，不经训练）

依据：`OWNER_MESSAGE.md`（Owner 消息原文；收到时间 2026-12-21 15:27:53 JST / 06:27:53 UTC；Owner 于 2026-12-21 15:25 JST 看过 exam_v1 的 SAMPLES.md 后批准进入选型；发出即批准）。本目录是 SANDBOX（`metrix/CLAUDE.md` 第 11 节 b 款）：不参与任何 Gate，不进入任何正式结论。

要回答的问题：几个候选开源底座**不经训练**在 exam_v1 上各答多少，以便 Owner 选底座。

本目录在 CPU 上写成并测试（Claude Code 远程云容器，Linux，无 GPU，Python 3.13.18，torch 2.11.0、transformers 5.22.2，即 `metrix/e1-v1b/requirements.lock` 的版本）。准备阶段没有下载或加载任何模型权重，没有下载任何分词器，没有调用任何模型，没有训练，没有查询 Hugging Face，没有生成或打开任何 TEST 文件。**本目录现在没有任何结果**：四个候选在 exam_v1 上答多少，要等 Owner 批准后在 A100 上按 `RUN_ON_A100.md` 运行才有。

## 1. 文件

| 路径 | 内容 |
|---|---|
| `OWNER_MESSAGE.md` | Owner 消息原文与收到时间 |
| `candidates.json` | 四个候选（HF 名称、revision、模板族）。revision 现在是空字符串，运行日由 `prepare` 在机器上填入并提交；Qwen3-1.7B 用 E2B 固定的 `70d244cc86ccca08cf5af4e1e306ecf908b1ad5e` |
| `base_select.py` | 全部代码：候选与显存估算、读题、提示拼装、字母核对、打分、汇总、GPU 时钟、三个命令 `prepare` / `preflight` / `run` |
| `test_base_select.py` | 测试（CPU；3 个参数的假模型与一字符一 token 的假分词器） |
| `RUN_ON_A100.md` | 运行日照抄的命令 |
| `reports/test_output.txt` | 测试的原始输出 |
| `results/`（运行日产生） | `candidates_memory.json`、`<模型>/per_question.jsonl`、`<模型>/summary.json`、`SUMMARY.md`、`manifest.json`、`command_output/` |

测试命令（原文）：

```bash
python -m pytest -q -p no:cacheprovider metrix/specialist/base_select/test_base_select.py
```

## 2. 答题方式（与 D2' 相同的字母打分，不生成文本）

- **题**：exam_v1 的 DEV 360 题（`metrix/specialist/exam_v1/data/dev_questions.jsonl`，sha256 见 exam_v1 的 README 第 8 节；`preflight` 与 `run` 核对）。每题用提示 (a)（`prompt_a`，只有题目）与提示 (b)（`prompt_b`，题目前附该题用到的规则小节）各答一次；不用 (c)。每个模型 720 次前向，四个模型 2880 次。
- **输入**：提示原文不改一字，作为唯一的 user 轮交给模型自己的 chat template，`add_generation_prompt=True`；Qwen3 三个候选传 `enable_thinking=False`，Phi 不传额外参数。程序核对：渲染出的文本里提示原文恰好出现一次；Qwen3 的模板对 `enable_thinking` 真假给出不同文本（否则说明这个开关没起作用，停下）。模板在提示前后加的文字（`template_head`、`template_tail`）记入 `manifest.json`。
- **字母**：LAYER 是 A–G 七个，CONFLICT 与 MATCH 是 A–D 四个。每个模型运行前核对：A–G 各自编码为恰好一个 token，七个 token 互不相同；并且对每一道题的每一段输入，在渲染文本后接上字母，恰好多出这一个 token（与 `evaluate.d2_context` 同样的办法）。不满足即停下，这个模型不运行。
- **打分**：取输入最后一个位置（即下一 token）在该题各选项字母上的 logit，最大者为所选答案；最大值并列记为 `tie`，算错（D2' 的规则，`evaluate.judge`）。logit 是 bf16 模型输出的数值原样存下。
- **确定性**：权重以 bf16 加载，纯前向，不采样。batch 大小固定为 8（写入每个输出文件）；每种提示按题目文件顺序每 8 题一批，右侧补齐。每个模型做完后抽 20 题（`random.Random(20261221).sample(range(360), 20)`）× 两种提示，把它们所在的整批重新前向一次，逐值比较存下的 logit；有一处不同即停下，这个模型不出结果。结果记入 `manifest.json` 与 `SUMMARY.md`。
- **逐题记录**（`per_question.jsonl`，第一行是带标签的表头行，其后 720 行）：模型、提示种类、题号、类、步数、通用/专有、各字母 logit、选中字母、正确答案、是否正确、输入 token 数。
- **汇总**（`summary.json`）：模型 × 提示 × 类 × 步数 × 通用/专有 的正确数、题数、正确率、tie 数；以及按类 × 步数、类 × 通用/专有、类、全部的合计，和 (b) − (a)。

## 3. 判读线（运行日不得改）

1. **猜测线**：LAYER 1/7 = 0.143，CONFLICT 与 MATCH 0.25。
2. **分辨线**：单类 120 题，两模型差 < 0.07 视为分不出；全部 360 题，差 < 0.04 视为分不出。（`SUMMARY.md` 第 4 节对每一对模型、每种提示列出差值与判读；差值用正确数的精确分数比较。）
3. **读规则能力**：(b) − (a)。(b) 是上限参照（资料恰好给对时能答到多少）。
4. **可训练线**：全参数 AdamW 估算 > 80 GB 的候选，标「单张 A100 不能全参数训练」，只作参照，不进 Owner 的选择范围。
5. 不写「推荐」。选择由 Owner 做；改动固定项「模型」须 Owner 批准并提交记录。

## 4. 候选与显存估算

候选只有 `candidates.json` 里的四个（`load_candidates` 拒绝任何别的列表）：Qwen/Qwen3-1.7B（现底座，参照）、Qwen/Qwen3-4B、Qwen/Qwen3-8B、microsoft/Phi-4-mini-instruct。gated 的仓库不用：`prepare` 查到 gated 即停下。

每个候选的四个数由程序从该候选 `config.json` 的字段算出（运行日 `prepare` 下载 config.json 后计算，写入 `results/candidates_memory.json`）：

- 参数量：`param_count`。`model_type` 为 `qwen3` 时：词嵌入 V·H；每层 = 注意力（q: H·nh·d，k、v: 各 H·nkv·d，o: nh·d·H，q_norm 与 k_norm 各 d；`attention_bias` 为真时再加偏置）+ MLP 3·H·I + 两个归一化各 H；末尾归一化 H；`tie_word_embeddings` 为假时再加输出层 V·H。`phi3`（Phi-4-mini）时注意力 = qkv_proj H·(nh·d + 2·nkv·d) + o_proj nh·d·H，其余相同。测试用这两个类的随机初始化小模型核对公式。运行日加载后再数一次实际参数量，与公式是否相同记入 `manifest.json` 与 `SUMMARY.md`（不同也照常运行，表中的数仍是按 config 算的）。
- bf16 权重大小 = 参数量 × 2 字节；全参数 AdamW 训练显存估算 = 参数量 × 16 字节；与 80 GB 的差 = 估算 − 80。GB = 10^9 字节。
- 数值例子（测试中）：10 亿参数 → 2.0 GB、16.0 GB、−64.0 GB；50 亿参数 → 恰好 80.0 GB，不算超过；80 亿参数 → 16.0 GB、128.0 GB、+48.0 GB，标「单张 A100 不能全参数训练」。
- **按 SB16 实测比例放大**（Review Gate 裁决 2，原文见 `OWNER_RUN_APPROVAL.md`；运行前在机器上加入）：`SUMMARY.md` 显存表最后加一列 = 全参数 AdamW 估算 × 1.33（1.7B 在 SB16 的训练步峰值 36.7 GB ÷ 公式值 27.5 GB），只作参照。此列不改变可训练线，也不改变「进不进选择范围」的判定（仍按上面的 16 字节/参数估算与 80 GB 比较）；只出现在 `SUMMARY.md`，不写入 `candidates_memory.json`。4B 能否全参数训练，若它胜出，另做一次 10 步实测，不凭估算。

## 5. 运行与产出

见 `RUN_ON_A100.md`。顺序 1.7B → 4B → Phi-4-mini → 8B；GPU 时钟 60 分钟（含下载），55 分钟后不开新模型，60 分钟硬停；每个模型做完立刻提交推送。时间与显存的估算在手册第 0 节，全部标明是推算。

## 6. 定义含糊之处与所做的选择

1. **字母 token 不带前导空格，也不加「The answer is」前缀。** D2' 的输入是 chat(p) + `The answer is`，打分 token 是 ` A`（带空格）。本消息 B1 只说「一个 user 轮，add_generation_prompt=true」，B2 说「下一 token 在各选项字母上的 logit」，没有前缀。所以这里打分的是生成提示之后的第一个 token，字母按 `A`（不带空格）编码。「check_letter_tokens 的同样办法」取为：各字母恰好一个 token、互不相同、接在输入后恰好多出这一个 token；不核对固定的 token 编号（四个模型的分词器不同，没有协议写定的编号）。Review Gate 裁决 1（原文见 `OWNER_RUN_APPROVAL.md`）：按此执行（提示结尾已要求只答字母）。**这是与 D2' 的差别：本目录的数不与 D2' 的数直接比较。**
2. **并列**：最大 logit 并列时记 `tie`、算错（D2' 的规则）。bf16 的 logit 只有约 3 位有效数字，并列可能出现；每格的 tie 数写在汇总里。
3. **logit 的精度**：消息写 bf16，所以权重以 bf16 加载、logit 取 bf16 输出原值（D2' 是 float32 前向后取 log_softmax）。只比较大小，不做 softmax。
4. **「两次运行须相同」的核对办法**：抽 20 题 × 两种提示共 40 段输入，重算它们所在的整批（同一批的组成与补齐长度），逐值比较。没有选「单独重算这 20 题」：bf16 下同一段输入放在不同的批里，数值可能有末位差别，那会把批的差别误报成不确定性。
5. **batch 大小**取 8（消息只要求记录）。
6. **revision**：消息说「现在留空字符串」又说 1.7B「用 E2B 固定的 70d244cc」。选择：1.7B 现在就写入完整的 40 位 commit，其余三个留空；运行日 `prepare` 取各仓库 main 分支当时的 commit 填入并提交。
7. **GB** 取 10^9 字节（A100 80GB 实际报告的显存约 85.9 × 10^9 字节；按消息字面与 80 比较）。恰好 80 GB 不算超过（消息写「> 80 GB」）。
8. **「16 字节/参数」只是一条估算线**：不含激活、梯度检查点、优化器以外的缓冲；实际训练显存更高（SB16 实测 1.7B 训练步峰值 36.7 GB，而本公式给约 27.5 GB）。按这条线估算不超过 80 GB，不等于实际能在一张卡上全参数训练。
9. **权重文件的记录**：消息写「sha256 列表或 HF 的 commit hash」。两者都记：revision（commit）与下载目录里每个文件的字节数和 sha256。
10. **GPU 时钟**从 `run` 命令开始起算（第一个模型下载之前），按墙上时间，中断后不重新计时。`prepare`（只下载四个 config.json）与 `preflight` 在时钟之前。
11. **硬停的那个模型不留结果**；某个模型按定义做不了（Stop）时，其后的模型也不再开始，等 Owner 决定。
12. **Phi 的模板**：不传任何额外参数，不加 system 轮；特殊 token 由模板文本自己带（编码时 `add_special_tokens=False`，与 transformers 的 `apply_chat_template` 内部做法相同）。Phi-4-mini 的模板实际渲染成什么，准备阶段没有看过（不下载分词器）；运行日记入 `manifest.json`。

## 7. 没有核实的事项

- 四个仓库名是否存在、是否 gated、能否用锁定的 transformers 5.22.2 不带 `trust_remote_code` 加载：准备阶段没有联网查询。运行日 `prepare` 查 gated；加载失败即停下。
- `model_type` 若不是 `qwen3` / `phi3`，`param_count` 停下（没有公式），`prepare` 不通过。
- 时间：没有任何实测。下载速度未知。
- 提示 (b) 的 token 数没有量过。

## 8. 已知的局限

- 只有 DEV；360 题，单类 120 题，分辨线以内的差别不能当作模型之间的差别。
- 字母打分只看第一个 token，不等于模型自由作答时的表现；不同模板族（Qwen3 关闭思考后的前缀与 Phi 的前缀）对第一个 token 的倾向可能不同，这会混进模型之间的比较里。
- exam_v1 自身的局限见它的 README 第 7 节（例如提示 (b) 对 LAYER 1 步题等于给出答案）。
- 不经训练的成绩只是选底座的一个参考量，不说明训练之后谁更好。
