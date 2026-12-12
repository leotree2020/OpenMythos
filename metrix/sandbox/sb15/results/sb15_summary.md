SANDBOX：不是证据 · SB15：SB12 的原因分析（纯 CPU，只用分词器与字典）

结论：学习问题为主。p0 = 7 / 240 = 0.0292；a_hit（H1）= 0.7005；a_hit（H3）= 0.7433（本事实键 ≥ 3 的题 187 道）。H1 判读「学习问题为主」；H3 判读「学习问题为主」。（主口径：chat(q) + "The answer is"；规则写死在 sb15_analysis.py 的 verdict / conclusion：p0 ≥ 0.15 或 a_hit ≥ 0.85 →「寻址问题为主」；p0 < 0.05 且 a_hit < 0.80 →「学习问题为主」；其余「两者都有」；H1 与 H3 不一致时写「两者都有」。）副口径（正确候选的整条序列）下：结论：学习问题为主。p0 = 0 / 240 = 0.0000；a_hit（H1）= 0.6625；a_hit（H3）= 0.6833（本事实键 ≥ 3 的题 240 道）。H1 判读「学习问题为主」；H3 判读「学习问题为主」。

依据：metrix/sandbox/sb15/OWNER_MESSAGE.md。数据：sb12_result.json（SB12，A100，提交 a0a436aa）与 metrix/e2b/results/n_dev_record.json（N，DEV）。只用 TRAIN 与 DEV，不生成、不打开任何 TEST 文件；不加载模型权重，不做模型推理。

- 运行：2026-12-12T18:55:16Z；主机 vm；Claude Code 远程云容器（Linux），仅 CPU；只加载分词器，不加载模型权重；Python 3.13.18；torch 2.11.0+cu130, transformers 5.22.2, tokenizers 0.23.3
- 字典哈希核对：重建的阶段 1 字典 sha256 `4b84fc7c85a3ac43376a013091818407d55a0d3481f1538f248b1d5c82c1a547`；sb12_result.json 记录 `4b84fc7c85a3ac43376a013091818407d55a0d3481f1538f248b1d5c82c1a547`：相等（键数 1808 = 二元 722 + 三元 1086；字典记录整体与 SB12 的相等：True）
- QA 输入序列：用评测路径的构造函数 `metrix_e2b.evaluate.qa_input`；全部 2560 条序列（77648 个 token）与 `evaluate.part_sequences`（evaluate_model 的 QA 部分实际分批的序列）逐 token 相同：True
- 命中计数与模型用的寻址函数 `grow2.lookup` 的命中数相同：True（{'context': 1104, 'full': 2342}）
- 得分核对：H1 终点（第 240 步）Acq1 0.6625、Acq2 0.0708；H3 终点（第 240 步）Acq1 0.6833、Acq2 0.0500；N Acq1 0.2292、Acq2 0.2542；逐题 correct 的平均与这些值相等。
- TEST 守卫拒绝的路径：无（strace 核对见 results/command_output/）

## 1. 触发分析（批 1 的 240 道 DEV 题）

每条事实的训练句中的本事实键总数：最小 10 / 中位 16.0 / 平均 15.87 / 最大 20（去掉以句末 <|endoftext|> 结尾的键：最小 10 / 中位 15.0 / 平均 15.44 / 最大 20）。

| 口径 | 命中的字典键个数 | 本事实键个数 | 他事实键个数 | 本事实键 / 该事实训练句的本事实键总数 |
|---|---|---|---|---|
| 主：chat(q) + "The answer is" | 最小 0 / 中位 4.0 / 平均 4.33 / 最大 10 | 最小 0 / 中位 4.0 / 平均 4.32 / 最大 10 | 最小 0 / 中位 0.0 / 平均 0.00 / 最大 1 | 最小 0.00 / 中位 0.27 / 平均 0.27 / 最大 0.53 |
| 副：正确候选的整条序列 | 最小 3 / 中位 9.0 / 平均 8.88 / 最大 17 | 最小 3 / 中位 8.0 / 平均 8.69 / 最大 17 | 最小 0 / 中位 0.0 / 平均 0.20 / 最大 1 | 最小 0.20 / 中位 0.53 / 平均 0.54 / 最大 0.93 |

逐题的数（含命中的本事实键的 token id）见 sb15_result.json 的 batch1_questions。

## 2. 与得分连接（逐题；H1、H3 为终点完整评测，N 为 E2B 的 DEV 记录）

sb12_result.json 有逐题得分，以下都按题（240 题）。全体：H1 0.6625，H3 0.6833，N 0.2292。

按本事实键个数分桶（主口径：chat(q) + "The answer is"）：

| 本事实键个数 | 题数 | H1 答对（准确率） | H3 答对（准确率） | N 答对（准确率） |
|---|---|---|---|---|
| 0 | 7 | 2（0.2857） | 2（0.2857） | 0（0.0000） |
| 1–2 | 46 | 26（0.5652） | 23（0.5000） | 12（0.2609） |
| 3–5 | 106 | 70（0.6604） | 76（0.7170） | 23（0.2170） |
| 6–10 | 81 | 61（0.7531） | 63（0.7778） | 20（0.2469） |
| > 10 | 0 | — | — | — |

同上，副口径（正确候选的整条序列）：

| 本事实键个数 | 题数 | H1 答对（准确率） | H3 答对（准确率） | N 答对（准确率） |
|---|---|---|---|---|
| 0 | 0 | — | — | — |
| 1–2 | 0 | — | — | — |
| 3–5 | 32 | 16（0.5000） | 17（0.5312） | 7（0.2188） |
| 6–10 | 141 | 94（0.6667） | 96（0.6809） | 34（0.2411） |
| > 10 | 67 | 49（0.7313） | 51（0.7612） | 14（0.2090） |

按 relation（主口径）：

| relation | 题数 | 平均本事实键个数 | H1 准确率 | H3 准确率 | N 准确率 |
|---|---|---|---|---|---|
| capital | 60 | 4.65 | 0.6500 | 0.6500 | 0.1667 |
| currency | 60 | 4.83 | 0.7333 | 0.7667 | 0.2667 |
| founder | 60 | 3.15 | 0.6500 | 0.6667 | 0.2500 |
| river | 60 | 4.65 | 0.6167 | 0.6500 | 0.2333 |

按 DEV 模板（主口径）：

| DEV 模板 | 题数 | 平均本事实键个数 | H1 准确率 | H3 准确率 | N 准确率 |
|---|---|---|---|---|---|
| capital.DEV.1：`What is the capital of {E}?` | 30 | 6.77 | 0.7333 | 0.7667 | 0.1667 |
| capital.DEV.2：`{E} has which city as its capital?` | 30 | 2.53 | 0.5667 | 0.5333 | 0.1667 |
| currency.DEV.1：`What currency do people use in {E}?` | 30 | 5.80 | 0.8000 | 0.9000 | 0.2667 |
| currency.DEV.2：`In {E}, goods are paid for with which currency?` | 30 | 3.87 | 0.6667 | 0.6333 | 0.2667 |
| founder.DEV.1：`Who founded {E}?` | 30 | 2.13 | 0.6000 | 0.6000 | 0.2333 |
| founder.DEV.2：`{E} owes its founding to which person?` | 30 | 4.17 | 0.7000 | 0.7333 | 0.2667 |
| river.DEV.1：`Which river flows through {E}?` | 30 | 6.87 | 0.7333 | 0.7333 | 0.2667 |
| river.DEV.2：`{E} stands on the banks of which river?` | 30 | 2.43 | 0.5000 | 0.5667 | 0.2000 |

按 stratum（主口径；消息未要求，附列）：

| stratum | 题数 | 平均本事实键个数 | H1 准确率 | H3 准确率 | N 准确率 |
|---|---|---|---|---|---|
| natural | 120 | 3.71 | 0.6583 | 0.6917 | 0.2333 |
| random | 120 | 4.93 | 0.6667 | 0.6750 | 0.2250 |

TRAIN 模板：capital：`The capital of {E} is {A}.`；currency：`The currency used in {E} is the {A}.`；founder：`{E} was founded by {A}.`；river：`The river that flows through {E} is the {A}.`

## 3. 实体名在训练句与在问题中的 token 序列

| DEV 模板 | 题数 | 相同 | 仅首 token 不同 | 其他 |
|---|---|---|---|---|
| capital.DEV.1：`What is the capital of {E}?` | 30 | 30 | 0 | 0 |
| capital.DEV.2：`{E} has which city as its capital?` | 30 | 0 | 24 | 6 |
| currency.DEV.1：`What currency do people use in {E}?` | 30 | 30 | 0 | 0 |
| currency.DEV.2：`In {E}, goods are paid for with which currency?` | 30 | 30 | 0 | 0 |
| founder.DEV.1：`Who founded {E}?` | 30 | 0 | 27 | 3 |
| founder.DEV.2：`{E} owes its founding to which person?` | 30 | 30 | 0 | 0 |
| river.DEV.1：`Which river flows through {E}?` | 30 | 30 | 0 | 0 |
| river.DEV.2：`{E} stands on the banks of which river?` | 30 | 0 | 25 | 5 |

例子（每个模板每类至多 3 个；没有该类的不列）：

- capital.DEV.1 · 相同 · E2-L-capital-nat-01：训练句 `…The capital of Krisgu is Thusfistor.…` → [" Kris", "gu"]；问题 `…\nWhat is the capital of Krisgu?<|im_end|>\n<|im_start|>…` → [" Kris", "gu"]
- capital.DEV.1 · 相同 · E2-L-capital-nat-03：训练句 `…The capital of Vaetrer is Drodoun.…` → [" Va", "etr", "er"]；问题 `…\nWhat is the capital of Vaetrer?<|im_end|>\n<|im_start|>…` → [" Va", "etr", "er"]
- capital.DEV.1 · 相同 · E2-L-capital-nat-05：训练句 `…The capital of Molnemeth is Selianbial.…` → [" Mol", "n", "em", "eth"]；问题 `…\nWhat is the capital of Molnemeth?<|im_end|>\n<|im_start|>…` → [" Mol", "n", "em", "eth"]
- capital.DEV.2 · 仅首 token 不同 · E2-L-capital-nat-03：训练句 `…The capital of Vaetrer is Drodoun.…` → [" Va", "etr", "er"]；问题 `…<|im_start|>user\nVaetrer has which city as its c…` → ["Va", "etr", "er"]
- capital.DEV.2 · 仅首 token 不同 · E2-L-capital-nat-07：训练句 `…The capital of Puspoulias is Surdror.…` → [" P", "usp", "ou", "lias"]；问题 `…<|im_start|>user\nPuspoulias has which city as its c…` → ["P", "usp", "ou", "lias"]
- capital.DEV.2 · 仅首 token 不同 · E2-L-capital-nat-09：训练句 `…The capital of Zunzuth is Dosdenshi.…` → [" Z", "un", "z", "uth"]；问题 `…<|im_start|>user\nZunzuth has which city as its c…` → ["Z", "un", "z", "uth"]
- capital.DEV.2 · 其他 · E2-L-capital-nat-01：训练句 `…The capital of Krisgu is Thusfistor.…` → [" Kris", "gu"]；问题 `…<|im_start|>user\nKrisgu has which city as its c…` → ["K", "ris", "gu"]
- capital.DEV.2 · 其他 · E2-L-capital-nat-05：训练句 `…The capital of Molnemeth is Selianbial.…` → [" Mol", "n", "em", "eth"]；问题 `…<|im_start|>user\nMolnemeth has which city as its c…` → ["M", "ol", "n", "em", "eth"]
- capital.DEV.2 · 其他 · E2-L-capital-nat-17：训练句 `…The capital of Boupiar is Krardedo.…` → [" Bou", "piar"]；问题 `…<|im_start|>user\nBoupiar has which city as its c…` → ["B", "ou", "piar"]
- currency.DEV.1 · 相同 · E2-L-currency-nat-01：训练句 `…The currency used in Pulmu is the Gaedon.…` → [" Pul", "mu"]；问题 `…rrency do people use in Pulmu?<|im_end|>\n<|im_start|>…` → [" Pul", "mu"]
- currency.DEV.1 · 相同 · E2-L-currency-nat-03：训练句 `…The currency used in Lomi is the Trastou.…` → [" L", "omi"]；问题 `…rrency do people use in Lomi?<|im_end|>\n<|im_start|>…` → [" L", "omi"]
- currency.DEV.1 · 相同 · E2-L-currency-nat-05：训练句 `…The currency used in Vithniar is the Biashoun.…` → [" V", "ith", "ni", "ar"]；问题 `…rrency do people use in Vithniar?<|im_end|>\n<|im_start|>…` → [" V", "ith", "ni", "ar"]
- currency.DEV.2 · 相同 · E2-L-currency-nat-01：训练句 `…The currency used in Pulmu is the Gaedon.…` → [" Pul", "mu"]；问题 `…<|im_start|>user\nIn Pulmu, goods are paid for wit…` → [" Pul", "mu"]
- currency.DEV.2 · 相同 · E2-L-currency-nat-03：训练句 `…The currency used in Lomi is the Trastou.…` → [" L", "omi"]；问题 `…<|im_start|>user\nIn Lomi, goods are paid for wit…` → [" L", "omi"]
- currency.DEV.2 · 相同 · E2-L-currency-nat-05：训练句 `…The currency used in Vithniar is the Biashoun.…` → [" V", "ith", "ni", "ar"]；问题 `…<|im_start|>user\nIn Vithniar, goods are paid for wit…` → [" V", "ith", "ni", "ar"]
- founder.DEV.1 · 仅首 token 不同 · E2-L-founder-nat-01：训练句 `…Losmulgian was founded by Barzath.…` → ["Los", "mul", "g", "ian"]；问题 `…start|>user\nWho founded Losmulgian?<|im_end|>\n<|im_start|>…` → [" Los", "mul", "g", "ian"]
- founder.DEV.1 · 仅首 token 不同 · E2-L-founder-nat-03：训练句 `…Noubrae was founded by Zoulgu.…` → ["N", "oub", "ra", "e"]；问题 `…start|>user\nWho founded Noubrae?<|im_end|>\n<|im_start|>…` → [" N", "oub", "ra", "e"]
- founder.DEV.1 · 仅首 token 不同 · E2-L-founder-nat-05：训练句 `…Gaengir was founded by Bethorsa…` → ["Ga", "eng", "ir"]；问题 `…start|>user\nWho founded Gaengir?<|im_end|>\n<|im_start|>…` → [" Ga", "eng", "ir"]
- founder.DEV.1 · 其他 · E2-L-founder-nat-11：训练句 `…Zurba was founded by Shathnor…` → ["Z", "ur", "ba"]；问题 `…start|>user\nWho founded Zurba?<|im_end|>\n<|im_start|>…` → [" Zur", "ba"]
- founder.DEV.1 · 其他 · E2-L-founder-nat-15：训练句 `…Touvouzou was founded by Baeldous…` → ["T", "ouv", "ou", "z", "ou"]；问题 `…start|>user\nWho founded Touvouzou?<|im_end|>\n<|im_start|>…` → [" Tou", "v", "ou", "z", "ou"]
- founder.DEV.1 · 其他 · E2-L-founder-rnd-01：训练句 `…QLTS-79 was founded by GFDM-45.…` → ["QL", "TS", "-", "7", "9"]；问题 `…start|>user\nWho founded QLTS-79?<|im_end|>\n<|im_start|>…` → [" Q", "L", "TS", "-", "7", "9"]
- founder.DEV.2 · 相同 · E2-L-founder-nat-01：训练句 `…Losmulgian was founded by Barzath.…` → ["Los", "mul", "g", "ian"]；问题 `…<|im_start|>user\nLosmulgian owes its founding to wh…` → ["Los", "mul", "g", "ian"]
- founder.DEV.2 · 相同 · E2-L-founder-nat-03：训练句 `…Noubrae was founded by Zoulgu.…` → ["N", "oub", "ra", "e"]；问题 `…<|im_start|>user\nNoubrae owes its founding to wh…` → ["N", "oub", "ra", "e"]
- founder.DEV.2 · 相同 · E2-L-founder-nat-05：训练句 `…Gaengir was founded by Bethorsa…` → ["Ga", "eng", "ir"]；问题 `…<|im_start|>user\nGaengir owes its founding to wh…` → ["Ga", "eng", "ir"]
- river.DEV.1 · 相同 · E2-L-river-nat-01：训练句 `…iver that flows through Vanddroth is the Kribar.…` → [" Vand", "dro", "th"]；问题 `…ich river flows through Vanddroth?<|im_end|>\n<|im_start|>…` → [" Vand", "dro", "th"]
- river.DEV.1 · 相同 · E2-L-river-nat-03：训练句 `…iver that flows through Riazounno is the Drakian.…` → [" R", "iaz", "oun", "no"]；问题 `…ich river flows through Riazounno?<|im_end|>\n<|im_start|>…` → [" R", "iaz", "oun", "no"]
- river.DEV.1 · 相同 · E2-L-river-nat-05：训练句 `…iver that flows through Memekouth is the Shiloles.…` → [" Mem", "ek", "outh"]；问题 `…ich river flows through Memekouth?<|im_end|>\n<|im_start|>…` → [" Mem", "ek", "outh"]
- river.DEV.2 · 仅首 token 不同 · E2-L-river-nat-03：训练句 `…iver that flows through Riazounno is the Drakian.…` → [" R", "iaz", "oun", "no"]；问题 `…<|im_start|>user\nRiazounno stands on the banks of …` → ["R", "iaz", "oun", "no"]
- river.DEV.2 · 仅首 token 不同 · E2-L-river-nat-05：训练句 `…iver that flows through Memekouth is the Shiloles.…` → [" Mem", "ek", "outh"]；问题 `…<|im_start|>user\nMemekouth stands on the banks of …` → ["Mem", "ek", "outh"]
- river.DEV.2 · 仅首 token 不同 · E2-L-river-nat-07：训练句 `…iver that flows through Punnand is the Fostrer.…` → [" P", "unn", "and"]；问题 `…<|im_start|>user\nPunnand stands on the banks of …` → ["P", "unn", "and"]
- river.DEV.2 · 其他 · E2-L-river-nat-01：训练句 `…iver that flows through Vanddroth is the Kribar.…` → [" Vand", "dro", "th"]；问题 `…<|im_start|>user\nVanddroth stands on the banks of …` → ["V", "and", "dro", "th"]
- river.DEV.2 · 其他 · E2-L-river-nat-09：训练句 `…iver that flows through Kurkrokou is the Rirrou.…` → [" Kur", "k", "rok", "ou"]；问题 `…<|im_start|>user\nKurkrokou stands on the banks of …` → ["K", "ur", "k", "rok", "ou"]
- river.DEV.2 · 其他 · E2-L-river-nat-13：训练句 `…iver that flows through Gundbrer is the Fousoun.…` → [" Gund", "br", "er"]；问题 `…<|im_start|>user\nGundbrer stands on the banks of …` → ["G", "und", "br", "er"]

## 4. 批 2 的下降（批 2 在阶段 1 没有学；240 道 DEV 题，阶段 1 的字典）

全体：H1 0.0708，H3 0.0500，N 0.2542。

主口径：chat(q) + "The answer is"（命中的阶段 1 字典键个数：最小 0 / 中位 0.0 / 平均 0.28 / 最大 3）。按题：

| 命中的阶段 1 字典键 | 题数 | H1 准确率 | H3 准确率 | N 准确率 |
|---|---|---|---|---|
| 0 个 | 188 | 0.0532 | 0.0479 | 0.2447 |
| ≥ 1 个 | 52 | 0.1346 | 0.0577 | 0.2885 |

按事实（两题中任一题命中 ≥ 1 个键即归入「≥ 1 个」；得分为各记录的逐事实 Score 的平均）：

| 命中的阶段 1 字典键 | 事实数 | H1 的 Acq2 | H3 的 Acq2 | N 的对应准确率 |
|---|---|---|---|---|
| 0 个 | 89 | 0.0506 | 0.0449 | 0.2416 |
| ≥ 1 个 | 31 | 0.1290 | 0.0645 | 0.2903 |

副口径：正确候选的整条序列（命中的阶段 1 字典键个数：最小 0 / 中位 1.0 / 平均 0.88 / 最大 6）。按题：

| 命中的阶段 1 字典键 | 题数 | H1 准确率 | H3 准确率 | N 准确率 |
|---|---|---|---|---|
| 0 个 | 102 | 0.0686 | 0.0882 | 0.2647 |
| ≥ 1 个 | 138 | 0.0725 | 0.0217 | 0.2464 |

按事实（两题中任一题命中 ≥ 1 个键即归入「≥ 1 个」；得分为各记录的逐事实 Score 的平均）：

| 命中的阶段 1 字典键 | 事实数 | H1 的 Acq2 | H3 的 Acq2 | N 的对应准确率 |
|---|---|---|---|---|
| 0 个 | 48 | 0.0625 | 0.0833 | 0.2604 |
| ≥ 1 个 | 72 | 0.0764 | 0.0278 | 0.2500 |

## 定义含糊之处与所做的选择

1. 「模型实际看到的输入序列」：每题模型看到 4 条序列（4 个候选各一条）= chat(q) + "The answer is" + " " + 候选。主口径（分桶、p0、a_hit、结论句都用它）取 4 条共有的部分 chat(q) + "The answer is"（消息原文列举的三项：聊天模板、关闭 thinking、助手段以 "The answer is" 开头；这部分的注入决定第一个答案 token 的打分）。副口径并列给出：正确候选的整条序列（多出以答案 token 结尾的 n-gram；它们的注入只影响答案第 2 个及以后的 token 的打分）。
2. 「命中的字典键个数」按不同的键计（同一个键在一条序列里出现多次只计 1 次），以便与「该事实训练句中的本事实键总数」（也是不同的键）相除；命中位置数另记在 JSON 里。
3. 「本事实键」= 命中的键中，出现在该题对应事实的训练序列（句子 + <|endoftext|>）里的；「他事实键」= 命中的键中，只出现在其他事实的训练序列里的。同时出现在本事实与其他事实句子里的键（规则 (b) 允许至多 3 条事实共有）算本事实键，个数另列（「共有」）。
4. 「本事实键总数」含以句末 <|endoftext|> 结尾的键（这种键训练中得不到梯度，行恒为零；问题里也不可能命中）；去掉它们的总数并列给出。比例 = 命中的本事实键数 / 本事实键总数。
5. 得分：sb12_result.json 有逐题记录（units[].evaluation.units.qa 的 correct），按题做（批 1：240 题 = 120 条事实 × 2 个 DEV 模板）。准确率 = correct 的题数 / 题数；全体 240 题上它等于 Acq1（每条事实 2 题，已核对）。
6. 第 4 项 N 的得分：n_dev_record.json 的 units.qa 有逐题 correct，按题的表用它（与 H1、H3 同一粒度）；消息写的是「逐事实得分」，所以另给一张按事实的表（事实的两题中任一题命中 ≥ 1 个键即归入「≥ 1 个」；得分取各记录的 units.scores，即该事实两题的平均）。
7. 第 3 项实体名的 token 序列 = 与实体名的字符范围有重叠的 token（分词器的 offset 映射）；训练句取句子本身的分词，问题取 chat(q) + "The answer is" 的分词。「仅首 token 不同」= 两边 token 数相同、第 1 个不同、其余逐个相同；「相同」= 逐个相同；其余为「其他」。
8. 判读规则中 a_hit 的题集为空时（没有本事实键 ≥ 3 的题）：p0 ≥ 0.15 仍判「寻址问题为主」（规则是「或」）；否则记为「无法按定义判读」并停下报告，不自行补定义。
9. H1 与 H3 的 p0 相同（p0 只由分词器与字典决定，与配置无关）；两个配置各有一个 a_hit、各判读一次。
