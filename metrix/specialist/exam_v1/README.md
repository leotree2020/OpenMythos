SANDBOX：不是证据

# exam_v1 · 领域考题（网络安全、排错、合规；DEV）

依据：`OWNER_MESSAGE.md`（Owner 消息原文；收到时间 2026-12-21 14:39:55 JST / 05:39:55 UTC；发出即批准）。本目录是 SANDBOX（`metrix/CLAUDE.md` 第 11 节 b 款）：不参与任何 Gate，不进入任何正式结论。

要回答的问题：为 Owner 的领域做一套**标准答案由程序算出**的考题，使骨架的三种模式（base / module / rag）和候选底座可以在同一套题上比较。

本目录在 CPU 上写成并生成（Claude Code 远程云容器，Linux，4 核，无 GPU，Python 3.13）。没有下载或加载任何模型权重，没有调用任何模型，没有训练，没有评测任何模型，没有生成或打开任何 TEST 文件。全部内容是虚构的：产品「Velquor Gate」、参数名、取值、报错编号都是自造的；地址只用 192.0.2.0/24、198.51.100.0/24、203.0.113.0/24，域名只用 `.example`。「Velquor」这个词是否与某个真实名称重合，无法在本环境核实（没有联网查询）。

**TEST 不在这里**：只生成了 DEV（种子 20261221，写在 `data/SEED.json`）。TEST 的种子另定，现在不生成，本目录没有任何 TEST 文件。

## 1. 目录结构

| 路径 | 内容 |
|---|---|
| `OWNER_MESSAGE.md` | Owner 消息原文与收到时间 |
| `world.py` | 虚构世界：12 个系统（安全网关 + 11 个对接系统）、每个系统 4 至 8 个离散设置项、14 项可运行的检查 |
| `rulebook.py` | 规则库：84 条规则（59 条配置规则 + 25 条连带规则），每条有编号、层、类别、涉及系统、现象 |
| `solver.py` | 求解器：`diagnose`（给出全部设置 → 被违反的规则、每个故障的现象与层）；`find`（约束搜索：这些设置还能不能连通） |
| `texts.py` | 由规则库生成的英文文本：手册小节、设置说明、训练句；与 `rag.py` 相同的检索 |
| `questions.py` | 出题器：三类题、步数与类别的核对、提示 (a) |
| `quality.py` | C 部分的质量核对（由题目记录用求解器重算） |
| `build_exam.py` | 生成全部文件的命令入口（加上提示 (b)(c)、检索记录、样题） |
| `test_exam.py` | 测试 |
| `banned_words.txt` | 禁用词表（真实厂商名、真实产品名） |
| `data/settings.json`、`data/SETTINGS_GUIDE.md` | 设置项：机器可读形式与英文说明 |
| `data/rules.json`、`data/RULE_MANUAL.md` | 规则：机器可读形式（含每条的小节原文与训练句）与英文手册（每条一个小节） |
| `data/train_rules.jsonl` | 训练句，84 行，E2B `train_F.jsonl` 的格式：`{"fact_id", "template_id", "text"}`，E2B 的规范 JSONL |
| `data/dev_questions.jsonl` | 360 道 DEV 题（每行一题，含三种提示、答案、用到的规则、步数、类别、检索记录、推理步骤） |
| `data/SEED.json` | 种子与随机数规则 |
| `reports/quality.json`、`reports/QUALITY_REPORT.md` | 质量核对的结果 |
| `reports/test_output.txt` | 测试的原始输出 |
| `SAMPLES.md` | 18 道样题（每类 × 每种步数 × 通用 / 专有各 1 题） |

## 2. 生成与测试的命令（原文）

```bash
python metrix/specialist/exam_v1/build_exam.py
python -m pytest -q -p no:cacheprovider metrix/specialist/exam_v1/test_exam.py
```

`build_exam.py` 的输出只取决于代码与 `DEV_SEED`；测试用两个不同的 `PYTHONHASHSEED` 各生成一次，逐字节比较，并与入库文件比较。退出码 2 表示 C3 的某个捷径超限（文件照常写出）。

## 3. 世界与规则

- 一个环境 = 安全网关 + 11 个对接系统中的 6 至 10 个（uplink 交换机端口、router 路由 / 隧道、firewall、dns、proxy 代理与 PAC、tls 检查与证书、idp 身份提供方、ntp 时间同步、directory 目录 / 用户组、agent 终端代理程序、logs 日志转发）。uplink 是为第 1、2 层另加的角色。
- **配置规则**（59 条）：「当条件成立且 `src` 取表中的值时，`dst` 必须取表中列出的值；否则某项检查失败，报某段文字」。可被违反，是故障的根因。
- **连带规则**（25 条）：「当条件成立且检查 X 失败时，检查 Y 也失败，报某段文字」。它不是根因，只把故障传到别的检查上；它的层是现象出现的层。
- 规则只在它涉及的系统都在环境里时生效。
- 层的归法写在 `rulebook.py` 开头与手册开头（加密、证书、编码、记录格式归第 6 层；会话的建立、恢复、保活约定归第 5 层）。

| 层 | 通用 | 专有 | 合计 |
|---|---|---|---|
| 1 | 3 | 2 | 5 |
| 2 | 3 | 2 | 5 |
| 3 | 8 | 2 | 10 |
| 4 | 4 | 2 | 6 |
| 5 | 4 | 4 | 8 |
| 6 | 8 | 4 | 12 |
| 7 | 28 | 10 | 38 |
| 合计 | 58 | 26 | 84 |

按种类：配置规则 通用 38 / 专有 21；连带规则 通用 20 / 专有 5。每条规则涉及 1 至 3 个系统。

## 4. 三类题

每类 120 题，每种步数 40 题。每题记录 `rules_used`（用到的规则编号）、`steps`（= 条数）、`category`（用到的规则里有专有的即 `proprietary`）。

- **LAYER**：环境里恰好一条配置规则被违反（根因）。给出 8 至 12 个相关设置（含根因规则读到的全部设置）与一项失败的检查及其报错。1 步：报错就是根因规则自己的现象；k 步：报错是经过 k−1 条连带规则传到的另一项检查上的现象。问根因在第几层。选项固定为 Layer 1 至 7。
- **CONFLICT**：列出 8 至 12 个设置（至少 3 个系统），没列出的设置可以任意取值。恰好一对列出的设置，无论其余设置怎么取都不能同时成立。k 步：证明这一对不相容至少要用 k 条规则（中间的设置没列出）。4 个选项都是列出的设置对。
- **MATCH**：给出网关的全部 8 个设置与其他系统的 5 至 8 个现有设置，没列出的可以任意取值。问指定设置项取哪个值才存在无故障的配置。该设置项的全部取值中恰好一个可行。k 步：排除其余取值至少要用 k 条规则。

步数的核对（`quality.step_problems`，测试逐题重算）：CONFLICT 与 MATCH 用求解器确认 `rules_used` 足以决定答案、任何更少的规则集合都不够；标为专有的题，只用全部通用规则不足以决定答案。LAYER 确认连带链在环境中确实触发、且从根因到所报现象只有一条推导路径。

| 类 | 步数 | 通用 | 专有 |
|---|---|---|---|
| LAYER | 1 | 19 | 21 |
| LAYER | 2 | 19 | 21 |
| LAYER | 3 | 19 | 21 |
| LAYER | 合计 | 57 | 63 |
| CONFLICT | 1 | 16 | 24 |
| CONFLICT | 2 | 14 | 26 |
| CONFLICT | 3 | 12 | 28 |
| CONFLICT | 合计 | 42 | 78 |
| MATCH | 1 | 18 | 22 |
| MATCH | 2 | 14 | 26 |
| MATCH | 3 | 10 | 30 |
| MATCH | 合计 | 42 | 78 |

正确选项的位置：LAYER 17、17、17、17、18、17、17（第 1 至 7 层）；CONFLICT 与 MATCH 各 30、30、30、30。

## 5. 三种提示与骨架三种模式的对应

每题的记录里有三段提示文本，结尾都是 `Answer with the letter of the correct option only.`，正确答案在 `answer`（字母）与 `answer_index`。

| 提示 | 内容 | 用于 |
|---|---|---|
| `prompt_a` | 只有题目 | `mode=base`（N 原样）；`mode=module`（模型先学 `data/train_rules.jsonl` 的训练句，再答同一段提示） |
| `prompt_c` | 题目前附检索到的 4 个手册小节 | `mode=rag` |
| `prompt_b` | 题目前附该题用到的规则小节 | 上限参照（资料恰好给对时能答到多少） |

检索：与 `metrix/e2b/src/metrix_e2b/rag.py` 相同（词 = 小写后 `[0-9a-z]+` 的极大串的集合；得分 = 交集大小；得分降序、库内序号升序；前 4 个）。库 = 手册的 84 个小节；查询 = `prompt_a` 全文。测试把 `rag.py` 里的 `words` 与 `Library` 从源文件取出来在同一个库上运行，逐题核对结果相同。每题的 `retrieval` 记录取回的 4 个编号、`hit_count`、`hit_all`（用到的规则是否全部取回）。

本任务不评测任何模型、不选底座、不写训练代码；把提示喂给模型、取选项字母的代码不在这里。

## 6. 质量核对的结果（`reports/QUALITY_REPORT.md`）

- C1：求解器不认恰好一个选项的题 0；记录答案不是那个选项的题 0；其余问题 0；步数与所需规则条数不符的题 0。
- C2：提示 (a) 含规则编号或所用规则原文的题 0。词数（最小 / 中位 / 最大）：LAYER (a) 179 / 204 / 226，(b) 267 / 413.5 / 556，(c) 567 / 618 / 666；CONFLICT (a) 149 / 165 / 183，(b) 244 / 357.5 / 488，(c) 518 / 585 / 629；MATCH (a) 158 / 171 / 187，(b) 247 / 361.5 / 498，(c) 533 / 586 / 625。
- C3（只看选项的三个策略；总选第一个 / 选最长 / 选出现最多的取值）：LAYER 0.1417 / 0.1417 / 0.1417（限 0.25）；CONFLICT 0.2500 / 0.2250 / 0.2500（限 0.40）；MATCH 0.2500 / 0.3250 / 0.2500（限 0.40）。没有超限。
- C4：提示 (a) 完全相同 0；去掉第一句（企业名与网段）后完全相同 0；只差一个设置值的近似重复 0 对。
- C5 hit@k（k = 4；用到的规则全部取回才算命中）：

| 类 | 1 步 | 2 步 | 3 步 | 合计 |
|---|---|---|---|---|
| LAYER | 0.9750 | 0.2250 | 0.0000 | 0.4000 |
| CONFLICT | 0.1750 | 0.1000 | 0.0000 | 0.0917 |
| MATCH | 0.2250 | 0.0000 | 0.0000 | 0.0750 |

## 7. 已知的局限

1. **检索命中率很低**（CONFLICT 0.09、MATCH 0.08；3 步题全部为 0）。原因：查询是整道题（列了十几个设置名），词重合偏向文字多、设置名多的小节——VQ-R028、R024、R014、R023 四个小节在 360 题里各被取回 159 至 193 次。按现在的检索，`rag` 模式在后两类题上拿到的多半是无关资料。这是「同一检索方式」在这种题上的实测结果，没有为提高命中率调整查询或 k。
2. **LAYER 的步数是解释链的长度**：知道全部规则的人可以不看现象，只在列出的设置里找被违反的那条规则。CONFLICT 与 MATCH 的步数则是求解器核对过的最少规则条数。
3. **提示 (b) 对 LAYER 1 步题等于给出答案**：规则小节里写着层号。
4. **LAYER 的通用规则报错文字有时自己说出了层**（例如「port has no usable carrier」）。
5. **规则是「若 src 取某值则 dst 必须取某些值」这一种形式**，再加连带关系。真实环境里的数值范围、时序、多于三方的相互作用、版本差异、间歇故障都没有。
6. **专有规则大量是一一对应表**（lane → 前缀、流类型 → 格式 → 压缩 → 确认方式 → 时间编码），多步的专有题主要沿这几条链走：MATCH 的 120 题只用到 28 条规则、47 种规则组合，同一组合最多 9 题；CONFLICT 用到 44 条规则、同一组合最多 12 题。
7. **CONFLICT 的错误选项**优先取与正确选项有规则关联或同系统的设置，但仍有看上去明显无关的设置对。
8. **「没列出的设置可任意取值」是为了让答案可由程序判定的约定**，真实工作里没列出的设置通常是「不知道」而不是「可以随便改」。
9. **层的归属有约定成分**（TLS 与证书归第 6 层、会话恢复归第 5 层、双工归第 1 层），不同教材归法不同；专有规则的层只是规则库的规定。
10. 通用规则是对真实原理的简化（例如隧道开销用固定预算、「两端速率设置必须相同」），不能当作运维依据。
11. 只有英文；只有 DEV。

## 8. 文件的 sha256

`reports/test_output.txt` 与本文件不在表中（它们在表之后产生）。

| 文件 | sha256 |
|---|---|
| `OWNER_MESSAGE.md` | `83b89b823e75682bcd2be71bb6cb93a4e4b3a8e796dd82ae7e3e34ee28e443ac` |
| `world.py` | `28a371b1cdb5595cd789af6414b1b74ab4556c9412fa3c6debe5dbe92283cfb5` |
| `rulebook.py` | `34fca76db1de5accfcf20f18967583a838867ae731570070449fd5732cc789fb` |
| `solver.py` | `00e0c0148a75c2af78077b6daae5ff4ea2a79c87ee2d1c88e5d1c9e7b3173528` |
| `texts.py` | `2bea5af4bfd01c975e6b8d004607503042bd750b86bdffcf490c97a1b5ce6dd4` |
| `questions.py` | `2318718ced824ad55aff69a7f16296333939a74a4fd775d257ac3e20a08facd1` |
| `quality.py` | `bff18f574e7fa1a9e9e0e7733f835a08feecc964b0b4d34a1b00a801a4eebd80` |
| `build_exam.py` | `e66dc9c13d89c8adbc8184c99030a3b9cac0947d112639c9a7bf1ec77dfe68f1` |
| `test_exam.py` | `d6de50c637d20d27759c87351f2d8c3b0b8e1e67da887428c21f2eba63437a22` |
| `banned_words.txt` | `df30c49de6e25fdd1c408d09882b99bdb852df0c20dcb462dda70b414052803d` |
| `data/settings.json` | `f4fd832cfab79eb87d241672115efeae24ef7c729a1541b7e78af5cf7adeb4ae` |
| `data/SETTINGS_GUIDE.md` | `652f8c63f3ad8ae096cff0db3802fece2c00d9c60179226f5230d843bed6c0e6` |
| `data/rules.json` | `1b7c3fddd285b89eefffcde8d8fb80edb1231ad2782c6925e312e75f0677f426` |
| `data/RULE_MANUAL.md` | `b012f368883172b2537ae672963e2456cbfaef01d0b1843aa41f8bae580e3410` |
| `data/train_rules.jsonl` | `2398c09b7c94105cd2f60f4299070d29bc38da6257a189d2308a6c1a79c98aef` |
| `data/dev_questions.jsonl` | `942f216993a0a08c9a10fb8e47463c1cc490a035a48b40e0f1010a336cc0ce17` |
| `data/SEED.json` | `9aa1bd20c06f6f8acff08d1d95f5249602750e8a05668d317410e667f7ca7a32` |
| `reports/quality.json` | `d77dbd1ee85d919fbd356cde3a6e1daede430601b0ad59ec8b7fd249ab0e7ec1` |
| `reports/QUALITY_REPORT.md` | `5ac5d7f823b42ce000ed726e7f2ec2ad6bc2996ac0e3053de3eb1f1152e44aaf` |
| `SAMPLES.md` | `7c923e3ce5a052be11153da8041f71fe358204299fabc4d1035e7dfdf4c4e992` |
