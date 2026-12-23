SANDBOX：不是证据

# base4b · 换底座到 Qwen3-4B 的准备（可训练性核对与 N 基线）

依据：`metrix/base4b/OWNER_MESSAGE.md`（Owner 2026-12-21 的任务原文）与 `metrix/base4b/OWNER_MESSAGE_2.md`（同日的第二条消息：配方 A、B、C 三个都试；它改掉了第一条消息 B 部分第 2 条的「B 只在 A 失败时运行」与「不再试第三种」）。SANDBOX（`metrix/CLAUDE.md` 第 11 节 b 款）：不写协议，不送审查，结果不参与任何 Gate，不进入任何正式结论。本目录的代码与文档是在 Claude Code 的云端容器（只有 CPU）里写成与测试的；**没有任何一行在 GPU 上或在真实模型上运行过**。

## 1. 要回答的问题

底座：`Qwen/Qwen3-4B @ 1cfa9a7208912126459214e8b04321603b3df60c`（`metrix/CLAUDE.md` 第 2 节，Owner 决定 2026-12-21 16:24 JST）。

1. E2B 的全参数训练配方（F-rep4）用在 4B 上，在单张 A100 80GB 上能不能跑、可不可重放（B 部分）：原样（配方 A）、加梯度检查点与 8 位优化器（配方 B）、只把 AdamW 改为 `foreach=False`（配方 C），三个都试。
2. 能跑的话，4B 不训练时在 E2B 各把尺子上的读数（N 基线，C 部分）。

不回答：4B 训练后学不学得会、掉不掉分。10 步只量显存、时间与可重放性，不测 Acq，没有停止规则。

## 2. 文件

| 文件 | 内容 |
|---|---|
| `OWNER_MESSAGE.md` | Owner 消息原文与收到时间 |
| `OWNER_MESSAGE_2.md` | 第二条消息：三个配方都试（原话、两个问题与答复、Executor 的读法） |
| `run_base4b.py` | 一条命令：核对、下载 4B、七段（`recipe_A`、`replay_A`、`recipe_B`、`replay_B`、`recipe_C`、`replay_C`、`n_baseline`），写 `results/` |
| `base4b_logic.py` | 不依赖 E2B 代码的部分：配方表、判定、逐位比较、时钟与硬停、每次操作的显存与秒数记录 |
| `requirements_base4b.lock` | `bitsandbytes==0.51.0`（按 sha256 固定的一个 wheel；配方 B 用） |
| `test_base4b.py` | CPU 测试，假模型（第 8 节） |
| `RUN_ON_A100.md` | 机器上的命令 |
| `reports/test_output.txt` | 测试的原始输出 |
| `results/trainability.json`、`results/n_baseline.json`、`results/manifest.json` | 运行日由程序写出（现在不存在） |

## 3. 配方（确切超参）

训练代码不是重写的：每一步调用 SB16 / SKEL-2 用过的 `sb16_train.train_f`（即 E2B `metrix_e2b.train.train_stage` 的步体），阶段定义来自 `sb16_train.direct_specs`，数字来自 E2B 冻结的合约；`run_base4b.check_plan` 在运行时核对下表与合约相同，不同即停。训练句子是 E2B 的 DEV-fact 训练句子（`train_F.jsonl` 按事实批 1、批 2 取，与 SKEL-2 的输入相同）。

**配方 A（E2B 的 F-rep4 原样）**

| 项 | 值 |
|---|---|
| 可训练参数 | 全部参数（float32 主权重；绑定的 embedding / lm_head 只算一次） |
| 模型加载 | `metrix_e2b.train.load_model`：float32，`attn_implementation="eager"` |
| 前向 | `torch.autocast(bfloat16)`；loss 以 float32 计 |
| loss | 一步 8 个句子的按 token 加权交叉熵（`train.token_ce`） |
| 优化器 | `torch.optim.AdamW`（`train.make_optimizer`；amsgrad 关；foreach / fused 不设，CUDA 上 torch 自选 foreach） |
| 学习率 | 峰值 3e-05；warmup 30 步，lr(s) = 3e-05 × s / 30，所以第 1–10 步是 1e-06 … 1e-05；每个阶段新建优化器、各自 warmup |
| weight decay | 0.0（两个参数组：2 维参数用 weight decay，其余 0.0） |
| betas / eps | (0.9, 0.999) / 1e-08 |
| 梯度裁剪 | 范数 1.0 |
| 梯度累积 | 无 |
| 每步句子数 | 8 |
| 阶段 1 | E2B 的 `F-stage1`：每步 8 个批 1 的训练句子；从 N 开始 |
| 阶段 2 | E2B 的 `F-rep4.stage2`：每步 4 个批 2 的句子 + 4 个回放的批 1 句子；从阶段 1 的模型继续 |
| 步数 | 每个阶段 10 步；不测 Acq，无停止规则 |
| 种子 | 101（E2B 的第一个种子；句子流按 E2B 的规则由种子定） |
| padding | 右侧，`<|endoftext|>`（id 151643）；每个句子以它结尾 |
| 梯度检查点 | 关 |
| 优化器状态 | float32，每参数两份 |

**配方 B = 配方 A，只改两处**

| 项 | 值 |
|---|---|
| 梯度检查点 | 开（`model.gradient_checkpointing_enable()`；开不成即停） |
| 优化器 | `bitsandbytes.optim.AdamW8bit`，版本 0.51.0（`requirements_base4b.lock`）；参数组、lr、betas、eps、weight decay 与 A 相同；`min_8bit_size` 4096 与分块 8 位状态是 bitsandbytes 的默认值（元素数 ≥ 4096 的张量状态为 uint8，更小的为 float32） |
| 其余 | 与配方 A 完全相同 |

**配方 C = 配方 A，只改一处**（`OWNER_MESSAGE_2.md`）

| 项 | 值 |
|---|---|
| 优化器 | `torch.optim.AdamW(..., foreach=False)`：与 A 同一个类、同样的参数组、lr、betas、eps、weight decay；更新逐张量进行（torch 的 single-tensor 路径），不是一次对全部张量 |
| 梯度检查点 | 关（同 A） |
| 优化器状态 | float32，每参数两份（同 A） |
| 其余 | 与配方 A 完全相同 |

**三个都跑**（`OWNER_MESSAGE_2.md`）：顺序 A、B、C；B 与 C 不以 A 的失败为条件，前一个配方 OOM、超线、出错都不影响后一个开始。第一条消息里 B 的触发条件（A 的某一阶段 OOM 或 `max_memory_reserved` > 76 GB）仍然算出来并记在 `recipe_b_trigger` 里，只作记录，不决定任何事。

**记录**（`results/trainability.json`）：每步秒数（`step_seconds`）、每阶段的 `max_memory_allocated` 与 `max_memory_reserved`（字节与 GB，GB = 10^9 字节；每一步之前清零峰值计数器，取该阶段各步的最大值）、loss 序列、每步学习率、是否 OOM 及发生在第几步。

**重放核对**（段 `replay_A` / `replay_B` / `replay_C`，紧接在各自的配方之后）：每个通过的配方（两阶段都跑完、显存与步时两条线都满足）从同一份 N 权重、同一种子把阶段 1 的 10 步再跑一遍，与第一次阶段 1 结束时的权重逐张量逐位比较（按位模式，不按数值：`-0.0` 与 `+0.0` 算不同）。不同则记录不同的张量数、不同的值数与最大绝对差，标为 `REPLAY_DIFF`，不自行修。

## 4. 判定线（运行日不得改）

> 每个配方各自判定：两个阶段都跑完、`max_memory_reserved` ≤ 76 GB、阶段 2 每步 ≤ 20 秒、重放逐位相同 → `TRAINABLE_A`、`TRAINABLE_B` 或 `TRAINABLE_C`；否则该配方为 `NOT_TRAINABLE`。
>
> 整次运行的判定词：得到 TRAINABLE 的各配方的判定词用 `+` 连起来（例如 `TRAINABLE_B+TRAINABLE_C`）；一个都没有则为 `NOT_TRAINABLE`。

四个条件与三个数值（10 步、76 GB、20 秒）是第一条消息的，没有改；`OWNER_MESSAGE_2.md` 之后改的只是「每个配方一个判定」与新增的判定词 `TRAINABLE_C`（这两点是 Executor 对第二条消息的读法）。

（Owner 第一条消息 B 部分的原文：「两个阶段都跑完、max_memory_reserved ≤ 76 GB、阶段 2 每步 ≤ 20 秒、重放逐位相同 → TRAINABLE_A 或 TRAINABLE_B；否则 NOT_TRAINABLE。」）

程序的读法（`base4b_logic.verdict`；第 7 节列出其中属于我的选择的部分）：

- 「跑完」：阶段 1、阶段 2 各 10 步，没有 OOM，没有别的错误。
- 「≤ 76 GB」：两个阶段各自的 `max_memory_reserved` ≤ 76 × 10^9 字节（恰好 76 GB 算满足）。
- 「阶段 2 每步 ≤ 20 秒」：阶段 2 的 10 步中最慢的一步 ≤ 20 秒。阶段 1 的步时只记录。
- 「重放逐位相同」：第 3 节的重放核对没有任何不同的位。
- 每个配方的判定在 `verdict_record.by_recipe` 里（判定词、不满足的项、没测到的项）。没测完（时钟到点、某段出错）的配方判 `NOT_TRAINABLE`，同时在 `incomplete` 里列出没测到的项，以便与「测了、不满足」区分。
- 多个配方都 TRAINABLE 时，下一阶段用哪一个，程序不选，由 Owner 决定。

## 5. N 基线（C 部分）

只在至少一个配方判定为 TRAINABLE 之后做，只做一次，不训练（N 基线与用哪个配方无关）。评测代码原样调用 E2B 与 SB4 的：`evaluate.evaluate_model`（完整 DEV 评测：Acq1、Acq2、D1-diff 参照 NLL 等）、`run_sb4.part_d2prime`（D2'）、`run_sb4.part_generation`（GSM8K 200 题、IFEval 150 条，loose）。题集与种子是 E2B / SB4 固定的那些（同一份数据目录、同一抽样函数）。结果写入 `results/n_baseline.json`，含与 1.7B 的 N 基线之差：

| 尺子 | 1.7B 的 N（Owner 消息给的值） | 噪声线（沿用） |
|---|---|---|
| D1-diff 参照 NLL | — | 0.0555 |
| D2' | 0.5757 | 0.03 |
| GSM8K 200 | 0.845 | 0.05 |
| IFEval 150 loose | 0.660 | 0.06 |

**噪声线是沿用的**：这四个数是 E2B 在 Qwen3-1.7B 上得到的，直接搬过来，**没有在 4B 上重算**。4B 的噪声可能不同；用它们判读 4B 的差值时须记得这一点。

说明：

- 差值同时对 Owner 消息里的三位小数与 SB4 记录里的精确分数（`metrix/sandbox/sb4/results/sb4_result.json`）各算一次。
- D2' 的打分方法是 SB4 为 1.7B 选定的方法 4（依据是 1.7B 上字母概率质量的中位数 ≥ 0.5）。在 4B 上照用，不重选；4B 上的中位数记入 `n_baseline.json`，读数时应先看它。
- Acq1 / Acq2：Owner 消息写「预期接近 0」。1.7B 的 N 在这把尺子上是 11/48（E2B 的 N 记录），不是 0；4B 的数是多少由运行给出，程序不对它设任何预期。

## 6. 显存与时间：实测与推算

**实测**（都不是 4B 的训练）：

- SB16，1.7B（1,720,574,976 参数），A100 80GB PCIe，同一条训练代码：训练步峰值 34.54 GB allocated / 36.73 GB reserved，折合每参数 20.07 字节（约等于 float32 权重的 5 倍：权重、梯度、Adam 的两份状态，以及 torch foreach AdamW 一步中的一份临时量）；每步 0.21 秒；完整 DEV 评测 111 秒、D2' 66 秒、GSM8K 约 105 秒、IFEval 约 77 秒。
- base_select，4B，同型机器：下载 6.4 秒、sha256 6.2 秒、bf16 加载 5.3 秒；打分比 1.7B 慢 2.1 倍；参数量 4,022,468,096。

**推算**（4B 没有在本项目里训练过；下面没有一个数是测出来的）：

| 量 | 推算 | 依据 |
|---|---|---|
| 配方 A 的峰值 | 约 80.8 GB allocated（reserved 更高） | 4,022,468,096 × 20.07 字节 |
| 配方 A 的结局 | **超过 76 GB 线或 OOM（卡的总量 85.1 GB）** | 同上 |
| 配方 B 的峰值 | 约 40–45 GB | 权重 16.1 + 梯度 16.1 + 两份 uint8 状态 8.0 GB + 激活；8 位优化器一步中的临时量没有实测，这是本表最不确定的一项 |
| 配方 C 的峰值 | 约 66–68 GB allocated；**reserved 能否 ≤ 76 GB 不确定，余量不到 10 GB** | 权重 16.1 + 梯度 16.1 + 两份 float32 状态 32.2 = 64.4 GB，加激活与逐张量更新的临时量（最大的张量约 1.5 GB）。前提是「A 多出来的那一份是 foreach 更新的临时量」这个解释成立；这个解释本身没有验证过 |
| 配方 C 每步 | 1 秒以内 | 与 A 同样的前向与反向；逐张量更新多出的开销很小 |
| 配方 C 重放逐位相同 | 预期相同，没有实测 | 与 A 是同一个优化器类；1.7B 上 A 的重放逐位相同是实测 |
| 配方 B 每步 | 1 秒上下 | 0.21 秒 × 2.1–2.4，加梯度检查点的重算；8 位优化器的耗时没有实测 |
| 配方 B 重放逐位相同 | 不知道 | 1.7B 的 AdamW 重放逐位相同是实测（SB16 / SKEL-2）；bitsandbytes 的 8 位量化在 GPU 上是否确定性没有实测，也没有查到它的保证 |
| N 基线 | 约 13–15 分钟 | 1.7B 四项实测合计约 6 分钟 × 2.1 |
| 整次运行 | 约 25–30 分钟（上限 60 分钟由程序强制） | 三个配方各 1–2 分钟、至多三次重放各 1–2 分钟、N 基线、下载与数据准备相加 |

## 7. 定义含糊之处与所做的选择

1. 「阶段 1 = batch 1 的事实」读作 E2B 的事实批 1，不是 batch size 1；每步句子数是 E2B 的 8。
2. 种子：消息没有指定，用 E2B 的第一个种子 101（一个种子）。
3. 「阶段 2 每步 ≤ 20 秒」取最慢的一步，不取均值。
4. 「76 GB」= 76 × 10^9 字节（消息写明 GB = 10^9）；恰好等于不算超。触发 B 的条件与判定线用同一个数。
5. 「通过的配方」重放：指除重放以外的各条线都满足的配方；不满足的配方不做重放，判 `NOT_TRAINABLE`。
6. 重放时拿来比较的第一次阶段 1 权重，在阶段 1 结束时在 CPU 内存里留一份（约 16.1 GB），不写盘。
7. 没测完的情形见第 4 节。
8. 时钟从 `run` 命令开始起算，早于数据准备与下载（消息：「含下载」）。时钟记在 `$WORK/base4b/clock.json`。
9. 「每段结束后提交并推送」由程序做（与 base_select 相同），不由操作者手工做。
10. 「权重文件 sha256 记入 manifest」之外多做了一步：与 base_select 当日对同一 revision 记录的 10 个文件逐项比对，不同即停；并核对 4B 的四个分词器文件与 E2B 的分词器文件 sha256 相同（相同，E2B 的输入与评测上下文才能原样使用；base_select 的记录显示相同）。
11. 「固定项」：`metrix/CLAUDE.md` 里没有叫这个名字的标题；A 部分的「模型」行读作第 2 节的那一行。新增的一行插在它下面之后，落在「以上三条的出处」所指的范围之内：那句出处现在字面上覆盖四条，而新增行的出处是它自己写明的 Owner 决定。按「不改该文件其他任何字」没有动那句话。
12. C 部分的 D2' 方法与 Acq 预期：见第 5 节的说明。
13. 第二条消息（`OWNER_MESSAGE_2.md`）的读法：「两个都试一下」加「要是有C，也跑」读作 A、B、C 三个都跑，互不为条件；「C」是 Executor 起的名字，指 `AdamW(foreach=False)`。每个配方一个判定、新增 `TRAINABLE_C`、整次运行的判定词用 `+` 连接、重放紧跟在各自配方之后、N 基线在至少一个配方 TRAINABLE 时做——这些都是 Executor 的选择，消息没有说。读错了由 Owner 更正。
14. 第一条消息写判定线「运行日不得改」。这次改动发生在运行日之前，依据是 Owner 的第二条消息；四个条件与数值没有动。

## 8. 测试

`python -m pytest -q -p no:cacheprovider metrix/base4b/test_base4b.py`（CPU；假模型是一个两层的随机小模块，显存数字是脚本给定的，git 是一个记录列表）。覆盖：判定的各个分支（`TRAINABLE_A`、`TRAINABLE_B`、`TRAINABLE_C`、多个同时 TRAINABLE、没有配方通过的 `NOT_TRAINABLE`、`REPLAY_DIFF` 的 `NOT_TRAINABLE`）及步时线、显存线的边界、没测完的标记；第一条消息里 B 的触发条件（OOM、超 76 GB、恰好 76 GB、太慢、别的错误；现在只记录）；逐位比较的相同与不同（含 `-0.0` 与 NaN）；`run_segments` 的整条流程（三个都通过、A OOM 后 B 与 C 照跑、只有 C 通过、都不通过、太慢的不重放、重放不同、段内出错后后面的配方照跑、55 分钟规则、`RUNNING` 先落盘）；配方 A 两个阶段的权重与 E2B 自己的 `train_stage` 逐位相同；配方表与 E2B 冻结合约一致；8 位优化器的参数组与状态类型；配方 C 的优化器与 A 只差 `foreach`；下载文件的核对；revision 与 `metrix/CLAUDE.md` 一致；时钟与硬停；手册命令不含占位符。原始输出：`reports/test_output.txt`。

## 9. 已知的限度

- 测试覆盖不到的部分：`cmd_run` 里的准备（`run_sb6.common_setup`，需要 E2B 的分词器文件；本任务不许下载分词器，所以没有在这里试跑）、4B 的下载、真实的 `T.load_model`、`measure_n`（N 基线的四把尺子）、真实的 CUDA 显存计数、`git` 的提交与推送。这些路径调用的函数各自在 SB4 / SB6 / SB16 / SKEL-2 / base_select 的 A100 运行里用过，但它们在本脚本里的接法是第一次，运行日才第一次执行。
- 梯度检查点在 `attn_implementation="eager"` 的 Qwen3 上与 E2B 的训练步一起用，没有试过。
- 运行中 `git push` 失败会使程序停下（退出码 2），而已有结果文件时程序拒绝重跑；所以运行期间不要从别处向 `metrix-e2` 推送（手册第 8 节）。
- 配方 C 的依据是一个没有验证的解释（配方 A 比「权重 + 梯度 + 两份状态」多出来的那一份是 torch foreach 更新的临时量）。解释不成立的话，C 的显存会与 A 相同，同样超线。
- 三个配方依次在同一个进程里跑。前一个配方 OOM 之后显存能否完全放回，没有在真实的卡上试过；放不干净会抬高后一个配方的 `max_memory_reserved`（allocated 不受影响）。读数时把两个数一起看。
