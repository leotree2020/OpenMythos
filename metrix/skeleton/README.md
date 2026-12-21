SANDBOX：不是证据

# SKEL-1 · 骨架：把 DIRECT 做成可挂上、摘下的模块

依据：`metrix/skeleton/OWNER_MESSAGE.md`（Owner 2026-12-19 17:28 JST 决定，发出即批准；收到时间见该文件）。本目录是 SANDBOX（`metrix/CLAUDE.md` 第 11 节 b 款）：结果不参与任何 Gate，不进入任何正式结论；只用 TRAIN 与 DEV，任何时候都不生成、不读取 TEST；不改动本目录以外的任何文件。

要回答的问题：E3 选定的 DIRECT 配方（先学批 1，再学批 2 并每步复习 4 句批 1）能否做成一个不改动基础模型 N 任何权重的模块，使同一个 N 可在「不挂模块」「挂模块」「查资料」三种模式间切换，并且挂与不挂的行为可以验证。

本目录在 CPU 上写成并测试（Claude Code 远程云容器，4 核，无 GPU）；没有下载或加载任何模型权重，没有训练真实模型。A100 上的运行见 `RUN_ON_A100.md`，须 Owner 另行决定租卡。

## 1. 文件

| 文件 | 内容 |
|---|---|
| `OWNER_MESSAGE.md` | Owner 消息原文与收到时间 |
| `module_config.json` | 模块的配置（rank、目标矩阵、学习率倍数）；默认值写死在这里 |
| `skel_module.py` | 模块本身：LoRA 的 A、B，挂上 / 摘下，模块文件的保存与加载（核对 N 的哈希） |
| `skel_train.py` | 模块的训练：DIRECT 的配方（E2B 的流、检查与停止规则），只训练模块的张量 |
| `skel_modes.py` | 三种模式的统一入口 `open_mode` 与三种模式共用的评测 `measure` |
| `run_skel.py` | A100 上的运行（两个种子 + 模式核对）与 CPU 冒烟（`--smoke`） |
| `skel_analysis.py` | 判定规则（写死）、摘要、从结果文件重算、多次运行结果的合并（`--merge`） |
| `skel_estimate.py` | 时间与显存估算（第 12 节：每个数标明 实测 / 推算 / 假设） |
| `test_skel.py` | CPU 测试 |
| `smoke/` | CPU 冒烟的输出（随机小模型、合成数据、设计的检查值；数值无意义） |
| `acceptance/` | 测试、冒烟、估算、pyflakes 的原始输出 |
| `RUN_ON_A100.md` | 交给 Owner 的 A100 命令 |
| `OWNER_MESSAGE_1B.md`、`module_config_1b.json`、`skel_1b_table.py`、`skel_estimate_1b.py`、`RUN_ON_A100_1B.md` | SKEL-1b（第 9 节）：学习率 3 × F 的配置、三行并排表、估算、A100 命令 |
| `OWNER_MESSAGE_2.md`、`OWNER_MESSAGE_2_RULING.md`、`skel_delta.py`、`run_skel2.py`、`skel2_analysis.py`、`skel2_estimate.py`、`test_skel2.py`、`skel2_reversibility_probe.py`、`RUN_ON_A100_2.md` | SKEL-2（第 10 节）：全参数差量（位模式差量）的模块、运行、判定、估算、测试、停点的可逆性探针、A100 命令 |

## 2. 模块的形式

- **是什么**：对 N 的每个目标矩阵 W（`torch.nn.Linear`），模块持有 A（rank × 输入维）与 B（输出维 × rank），float32。挂上之后该层的输出由 `W x` 变为 `W x + (alpha / rank) · B (A x)`。
- **目标矩阵与 rank**：从 `module_config.json` 读。默认 rank 64，作用于每一层的 `q_proj`、`k_proj`、`v_proj`、`o_proj`（注意力）与 `gate_proj`、`up_proj`、`down_proj`（MLP），即 N 中除 `lm_head` 以外的全部线性层。在 Qwen3-1.7B 上是 7 × 28 = 196 个矩阵，69,730,304 个可训练参数（由 `config.json` 的维度算出；全参数是 17.2 亿）。alpha = 2 × rank（E1-V1B 的写法），dropout 0。
- **初始值**：B 全零（新模块是「全零模块」）；A 取自均匀分布 ±1/√输入维，随机数由种子与矩阵路径确定。
- **怎样加进前向**：在每个目标线性层上注册 forward hook，把差量加到该层的输出上。模块的张量放在 N 的模块树之外，所以 N 的 `state_dict` 与 `state_sha256` 在挂与不挂时逐项相同；`attach()` 只注册 hook、把 N 的全部参数设为不求梯度（`detach()` 时恢复原状）。N 的任何参数张量都不被赋值、替换或原地改写。
- **逐位相同的做法**：不求梯度时（评测、检查、生成都如此）hook 返回 `where(d ≠ 0, y + d, y)`，差量为 0 的坐标原样保留 N 的值（`y + 0.0` 会把 −0.0 变成 +0.0）。求梯度时（只有训练步）返回 `y + d`，这样 B 为零时梯度仍能到达 B。

## 3. 三种模式的用法

```python
import skel_modes as MO

with MO.open_mode("base", base) as s:                                   # 不挂模块：N 原样
    MO.measure(ctx, s, out, op)

with MO.open_mode("module", base, module_file="MODULE-101.pt") as s:    # 挂模块：读文件、核对 N 的哈希、挂上
    MO.measure(ctx, s, out, op)                                         # 离开 with 时摘下，N 恢复原样

with MO.open_mode("rag", base, train_f=rows["train_F.jsonl"], rag=contract.rag) as s:   # 查资料：N + E2B 的检索
    MO.measure(ctx, s, out, op)
```

- `base` 是已加载的 N；`ctx`、`out`、`op` 是 SB6 / SB16 沿用的运行上下文、单元记录与计时包装。
- 三种模式用**同一段评测代码** `measure`：E2B 完整 DEV 评测（DEV-QA、D1、D2）、D2'（方式 4）、GSM8K 200、IFEval 150。三种模式下传给评测的模型对象都是 N 本身：模块通过 hook 起作用，查资料通过改写问题起作用。
- `mode=module` 也可传 `module=<LoraModule>`（本进程内刚训练好、还没存盘的模块）。已挂着模块的 N 不能再次打开，须先关闭上一个会话。
- `mode=rag` 只改写 DEV-QA 的问题（`metrix_e2b.rag.rag_questions`：检索到的 4 句、空行、原问题）；D1、D2、D2'、GSM8K、IFEval 的输入不变，所以在这些尺子上 `rag` 的数值就是 N 的数值。
- 命令行入口是 `run_skel.py`（第 6 节）；它的 MODULE 单元走 `mode=module`，MODES 单元走 `mode=base` 与 `mode=rag`。

## 4. 模块文件的格式

`torch.save` 写出的一个字典（先写临时名再改名；同名文件存在时拒绝覆盖）：

| 键 | 内容 |
|---|---|
| `kind`、`format`、`label` | `"skel_lora_module"`、`1`、`"SANDBOX：不是证据"` |
| `config` | rank、alpha、目标矩阵名、dropout、学习率倍数，以及每个矩阵的路径（`paths`）与形状（`shapes`） |
| `tensors` | `{"<路径>.A", "<路径>.B"}`：差量张量，float32，CPU |
| `module_state_sha256` | 模块张量的 `state_sha256` |
| `base_state_sha256` | **训练时 N 的 `state_sha256`**（训练结束后在挂着模块的 N 上重新算出） |
| `base_model` | 仓库名与 revision |
| `train_data` | 两批训练句的 sha256（句子文本与 token id 各一个）、行数、种子、所用的流 |
| `training` | 种子、代码提交、配置文件的 sha256、每个阶段的结果与步数、学习率 |

加载（`skel_module.load_module`）：先算给定 N 的 `state_sha256`，与文件中的 `base_state_sha256` 不同就拒绝（`ModuleRefused`，不挂上）；再核对 `kind`、`format`、每个路径与形状是否与 N 的目标矩阵一致、张量是否齐全且为 float32、加载后的 `module_state_sha256` 是否等于文件所记。文件自身的 sha256 写进结果文件（`module_file.sha256`）。在 Qwen3-1.7B 上文件约 279 MB（推算：69.7 M × 4 字节），放在 `--work` 目录下，不进 Git。

## 5. 训练

- **配方 = DIRECT**：阶段 1 用 E2B 的 F-stage1 流（每步 8 句批 1），目标 Acq1，上限 160 步；阶段 2 用 E2B 的 F-rep4.stage2 流（每步 4 句批 2 + 4 句批 1 复习），目标 Acq2，上限 200 步，新的优化器与自己的预热。流、预热（30 步）、权重衰减、AdamW、梯度裁剪 1.0、bf16 autocast 全部读自 E2B 的冻结文件；`check_plan` 逐项核对。
- **检查与停止 = E2B 冻结的规则**（`metrix_e2b.train.CheckSchedule` 与 `checks_after_step` 原样调用）：每 6 步粗检（两批都打分）；目标第一次 ≥ 0.40（阶段 1）/ 0.20（阶段 2）之后每步检查目标批；第一次 ≥ 0.80 即停。阶段 1 到上限仍未停（NEVER）时不训练阶段 2（同 E2B）；阶段 2 开始时 Acq2 已 ≥ 0.80 则训练 0 步。
- **只训练模块**：优化器里只有模块的 A、B；每个阶段前后核对 N 的参数不求梯度、没有被原地写过。
- **学习率**：F 的冻结学习率 × 10 = 3e-4，写死在 `module_config.json`（改成别的值 `check_plan` 拒绝）。**这是未验证的默认值**，没有任何运行检验过。

## 6. 运行与测试

```bash
# 测试（CPU；SKEL_INPUTS 指向冒烟用的输入目录：tokenizer、config.json、GSM8K train、IFEval、检查器、Dolly；不含权重）
SKEL_INPUTS=/path/to/inputs python -m pytest -v -p no:cacheprovider metrix/skeleton/test_skel.py
# CPU 冒烟（随机小模型、合成数据）
python metrix/skeleton/run_skel.py --inputs /path/to/inputs --work /path/outside/repo --smoke
# 估算
python metrix/skeleton/skel_estimate.py
# 从结果文件重算判定与分析
python metrix/skeleton/skel_analysis.py metrix/skeleton/smoke/skel_result.json
```

A100 上的命令（不含占位符）在 `RUN_ON_A100.md`。

`run_skel.py` 的单元：`MODULE-101`、`MODULE-202`（各自：加载 N → 探针 → 挂全零模块核对 → 两个阶段的训练 → 核对 N 的哈希 → 存模块文件 → 摘下核对 → 从文件按 `mode=module` 重新打开核对 → 四把尺子），再加只报告的 `MODES`（`mode=base`、`mode=rag` 的 DEV-QA，与 E2B 的 N、RAG DEV 记录逐事实核对）。`--only 101` / `--only 202` 只跑一个种子，结果用 `skel_analysis.py --merge` 合并。

## 7. 判定（B2；写死在 `skel_analysis.py`）

与 SB16 的 DIRECT（全参数，两个种子的平均；读已提交的 `metrix/sandbox/sb16/results/sb16_result.json`）相比：

- 学会：模块两个种子（101、202）终点（完整 DEV 评测）的 Acq1、Acq2 四个数都 ≥ 0.75。
- ΔR = 模块的 Acq1 − DIRECT 的 Acq1 ≥ −0.05；ΔA = 模块的 Acq2 − DIRECT 的 Acq2 ≥ −0.05（两个种子的平均）。
- 四把尺子的损伤（D1-diff、D2' 下降、GSM8K 下降、IFEval loose 下降；相对 SB4 的 N），按 SB17 的噪声线 0.0555、0.03、0.05、0.06：DIRECT − 模块 > 线为「模块 更轻」，模块 − DIRECT > 线为「模块 更重」，否则（含恰在线上）「相当」。
- 全部满足且没有「更重」→ `MODULE_OK`；有任何一项缺失（评测没做完）→ `INVALID`（列出缺失项，已测到的不满足项也一并列出）；其余 → `MODULE_GAP`（列出差距项）。

## 8. 已知的限制

1. **LoRA 学习率未验证**。3e-4（F 的 10 倍）是默认值；rank 64 + 这个学习率能否学会、要多少步，没有任何实测。E1-V1B 的 LoRA（rank 32）损伤更大、步数约 1.5 倍。
2. **只在 Qwen3-1.7B 上**。目标矩阵按该模型的层结构（`model.layers[i].self_attn.*`、`.mlp.*`）定位；别的模型结构须改 `target_linears`。CPU 上只用同构的随机小模型测过。
3. **换基础模型须重训模块**。模块文件绑定训练时 N 的 `state_sha256`；N 有任何一个值不同，加载即被拒绝。
4. **「逐位相同」的范围**：全零模块挂上时与 N 逐位相同是在不求梯度的前向上保证的（评测、检查、生成）；训练步的前向不保证 −0.0 的符号。A100 上用探针（8 句训练句的 logits）再核对一次，但 CPU 测试之外没有在真实模型上验证过。
5. **时间**：模块的步时间以 E2B 的 F 步为上界是推算；hook 给检查与评测带来的开销没有实测。两个种子在一次 60 分钟的运行里能否做完取决于模块学得多快（`skel_estimate.py`：与全参数一样快时约 42 分钟；步数 1.5 倍时第二个种子做不完）。
6. **一个 N 同时只能挂一个模块**；多个模块叠加、模块与查资料同时使用，本任务没有做。
7. **模块文件用 `torch.save`（pickle）**：只应加载自己写出的文件。

## 9. SKEL-1b：只改学习率重做一次

依据：`OWNER_MESSAGE_1B.md`（Owner 2026-12-20 18:23 JST 决定，发出即批准）。SKEL-1 的判定是 `MODULE_GAP`（`results/merged/skel_summary.md`：学习率 10 × F 时 GSM8K 下降 0.235、D1-diff 1.25，步数为全参数的 1.4 至 2.1 倍）。SKEL-1b 回答：这个差距是否来自学习率过大。与 SKEL-1 **只差一处**：

- `module_config_1b.json`：`learning_rate_multiple_of_F` = 3（学习率 9e-5），其余各项与 `module_config.json` 相同。**3 倍是尝试值，同样没有任何运行检验过。**
- `run_skel.py --config metrix/skeleton/module_config_1b.json`：读这个配置；不带 `--config` 时读 `module_config.json`，行为与 SKEL-1 逐步相同（测试用冒烟数据与 SKEL-1 当时提交的冒烟输出逐位核对）。`--config` 只接受 `run_skel.CONFIGS` 里的两个文件；每个文件的倍数由 `check_plan` 核对（1b 的文件里不是 3、默认文件里不是 10 都拒绝）。结果文件的 `module_config.file`、`file_sha256` 记录所用配置文件的路径与 sha256。
- 输出位置：`results/1b/only101/`、`results/1b/only202/`，合并后 `results/1b/merged/`（冒烟：`smoke/1b/`）。与 SKEL-1 的 `results/`、`results/only202/`、`results/merged/` 不相交；SKEL-1 的结果不被读写（只有并排表读 `results/merged/skel_result.json`）。运行前核对的 Owner 消息是 `OWNER_MESSAGE_1B.md`。
- 判定：`skel_analysis.py` 没有改动，规则与阈值是 SKEL-1 的，对照仍是 SB16 的 DIRECT。因此摘要的标题与「依据」一行仍是 SKEL-1 的文字；单个种子的摘要在第三行注明这是 SKEL-1b。
- 并排表：`skel_1b_table.py` 在 `--merge` 写出 `results/1b/merged/skel_summary.md` 之后，把一节三行并排表（DIRECT、SKEL-1 的模块 lr 10×、SKEL-1b 的模块 lr 3×；Acq1、Acq2、四把尺子的两种子平均、各种子步数）追加到该摘要末尾（只追加一次；先核对两份结果读的是同一份 SB16 结果、同一个 N、同样的尺子与模块形状，只有学习率不同）。
- 估算：`skel_estimate_1b.py`（输出 `acceptance/1b/estimate_1b_stdout.txt`），各操作耗时取 SKEL-1 在 A100 上的实测。
- A100 上的命令：`RUN_ON_A100_1B.md`（一次一个种子，各自 60 分钟的钟）。

```bash
python metrix/skeleton/run_skel.py --inputs /path/to/inputs --work /path/outside/repo/101 --smoke --config metrix/skeleton/module_config_1b.json --only 101
python metrix/skeleton/run_skel.py --inputs /path/to/inputs --work /path/outside/repo/202 --smoke --config metrix/skeleton/module_config_1b.json --only 202
python metrix/skeleton/skel_analysis.py --merge metrix/skeleton/smoke/1b/only101/skel_result.json metrix/skeleton/smoke/1b/only202/skel_result.json
python metrix/skeleton/skel_1b_table.py --smoke
python metrix/skeleton/skel_estimate_1b.py
```

## 10. SKEL-2：模块的形式由 LoRA 改为全参数差量（DELTA）

依据：`OWNER_MESSAGE_2.md`（Owner 2026-12-21 11:41 JST 决定，发出即批准）与 `OWNER_MESSAGE_2_RULING.md`（差量定义的裁决）。把 SB16 已验证的 DIRECT（全参数，E2B 的 F-rep4 配方）训练出的权重与 N 的差做成可挂上、摘下的文件：挂上 = 逐位等于训练后的模型，摘下 = 逐位等于 N；三种模式的入口不变。

### 10.1 差量是什么（`skel_delta.py`）

- **位模式差量**：对 `named_parameters()` 列出的每个参数张量，把训练后张量与 N 张量的内存各读作 int32，做环绕减法，得到一个同形状的 int32 张量。挂上 = 把它原地加到 N 的张量的位模式上（int32 环绕加），摘下 = 原地减。整数的环绕加减互为逆运算，所以挂上后逐位等于训练后的模型、摘下后逐位等于 N，与数值大小、−0.0、NaN、inf 都无关。不保存 N 的副本。
- **为什么不是 float32 的数值差**：最初的定义「差量 = 训练后 − N（float32）、挂上 = N + 差量」做不到逐位相同。停点的实验（`skel2_reversibility_probe.py`，输出 `acceptance/2/reversibility_probe_stdout.txt`；CPU，E2B 的随机小模型，SB16 的 DIRECT 代码训练到 SB16 的停止步）：约 1.5% 的值 `N + (训练后 − N) ≠ 训练后`，约 1.1% 的值 `(N + d) − d ≠ N`，相邻的 float32 也修不好。Owner 裁决改用位模式差量。
- **文件里不是可读的数值差**。需要数值差（例如看哪些层动得多）时，从 N 与挂上后的权重现算：`skel_delta.numeric_difference(挂上后的模型, 另一个 N)`。
- **共享张量**：Qwen 的 `lm_head.weight` 与词嵌入是同一个张量，`state_dict` 里有两个名字，`named_parameters()` 只列一次。差量只按 `named_parameters()` 求；求差、加载、挂上时都核对：同一个 Parameter 只处理一次，两个被列出的参数共用内存则拒绝（否则差量会被加两次）。文件的 `config.aliases` 记录这类别名，加载时与 N 的核对。
- **只支持 float32 参数**（N 以 float32 加载）；buffer 不属于差量，求差时要求两个模型的 buffer 逐位相同。
- **挂上期间 N 的权重被原地改写**（这是与 LoRA 形式的根本区别）：此时该模型对象就是训练后的模型；`Session.close()`（或 `detach()`）之后才又是 N。一个 N 同时只能挂一个模块，沿用 SKEL-1 的标记（`skel_module.attached_module`）。进程在挂上期间被杀：内存里的模型随进程消失，磁盘上的 N 不受影响。

### 10.2 文件格式（A3）

与 LoRA 模块文件同一外壳（`torch.save` 的一个 dict，先写 `.tmp` 再改名，已存在则拒绝覆盖——即 E2B `train.save_checkpoint` 的写法；`train.save_checkpoint` 本身只能写 `{"kind": "full", "state_dict"}`，带不了外壳，所以没有直接调用它，读用同样的 `torch.load(map_location="cpu", weights_only=True)`）：

| 字段 | 内容 |
|---|---|
| `kind`、`format`、`label` | `"delta_bits"`、1、「SANDBOX：不是证据」。`kind` 就是 `mode=module` 分派用的类型字段（LoRA 文件是 `"skel_lora_module"`） |
| `config` | 形式说明、dtype（int32）、参数名（顺序）、形状、别名、值的个数 |
| `tensors` | `{参数名: int32 张量}` |
| `module_state_sha256` | 差量张量的 `train.state_sha256`（加载时重算核对） |
| `base_state_sha256` | N 的 `state_sha256`；加载时重算 N 的哈希，不同即拒绝（`ModuleRefused`） |
| `trained_state_sha256` | 训练后模型的 `state_sha256`（挂上后应得到的值） |
| `base_model`、`train_data`、`training` | 模型 repo 与 revision；训练数据的哈希（与 LoRA 文件相同的 `train_data_record`）与种子；配方、各阶段步数、代码提交 |

大小：每个值 4 字节，Qwen3-1.7B 上约 6.9 GB（与 E2B 的 float32 checkpoint 6,882,432,207 字节相当；推算，确切字节数由 A100 运行记录）。

### 10.3 三种模式的入口（A4）

`skel_modes.open_mode` 不变。`mode="module"` 的 `module_file` 可以是差量文件或 LoRA 文件：入口读文件一次，按文件内的 `kind` 分派到 `skel_delta.load_delta` 或 `skel_module.load_module`（`skel_modes.LOADERS`）；别的 `kind` 拒绝。两种文件都先核对 N 的 `state_sha256`。差量文件的会话记录多出 `kind` 与 `trained_state_sha256` 两项；LoRA 文件的记录与 SKEL-1 相同。

```python
with MO.open_mode("module", base, module_file="/path/outside/repo/DELTA-101.pt") as session:
    ...            # base 此时逐位等于训练后的模型
# 退出后 base 逐位等于 N
```

### 10.4 运行与判定（`run_skel2.py`、`skel2_analysis.py`）

一次运行（60 分钟的钟）：`DELTA-101`、`DELTA-202`、`MODES`。每个种子：用 SB16 的重放代码（`run_sb16.replay` → `sb16_train.train_f`，没有新写的训练步）把 DIRECT 重放到 SB16 记录的停止步 → 两批打分与 SB16 的终点打分核对（不同则 `REPLAY_MISMATCH`，该种子停止）→ 训练后的 `state_sha256` → 另加载一个 N（核对其哈希）求差 → 保存差量文件、记录 sha256 与字节数 → 摘下，核对 `state_sha256` 等于 N → 丢弃内存中的差量，经 `open_mode("module")` 重新读文件并挂上，核对 `state_sha256` 等于训练后 → 挂上状态下做 E2B 的完整 DEV 评测，Acq1、Acq2、逐事实得分与 SB16 的评测记录核对 → 关闭（摘下），再核对等于 N。四把尺子不重测，摘要引用 SB16 对同一模型的数值。`MODES` 与 SKEL-1 相同（base、rag 与 E2B 的记录核对；只报告）。

判定（写死）：两个种子的四项（重放相同；摘下等于 N；重新挂上等于训练后；挂上的评测等于 SB16）都成立 → `DELTA_OK`；任一项不成立 → `DELTA_FAIL`（列出项）；没有不成立的项而有没做完的 → `INVALID`。

```bash
SKEL_INPUTS=/path/to/inputs python -m pytest -v -p no:cacheprovider metrix/skeleton/test_skel2.py
python metrix/skeleton/run_skel2.py --inputs /path/to/inputs --work /path/outside/repo --smoke
python metrix/skeleton/skel2_analysis.py metrix/skeleton/smoke/2/skel2_result.json
python metrix/skeleton/skel2_estimate.py
```

输出：`results/2/`（A100）、`smoke/2/`（CPU 冒烟）、`acceptance/2/`（原始输出）。A100 上的命令：`RUN_ON_A100_2.md`。估算（`acceptance/2/estimate_stdout.txt`）：两个种子加 MODES 约 13 至 16 分钟，一次 60 分钟够用；磁盘须有 2 × 6,882,432,207 + 10^9 字节可用（脚本强制）。

### 10.5 两种模块形式的对比

| | LoRA 模块（SKEL-1、SKEL-1b） | 全参数差量 DELTA（SKEL-2） |
|---|---|---|
| 文件 `kind` | `skel_lora_module` | `delta_bits` |
| 文件大小 | 279,065,475 字节（约 0.28 GB；SKEL-1 在 A100 上的实测） | 约 6.9 GB（推算：每值 4 字节） |
| 可训练 / 保存的值 | 69,730,304（rank 64，196 个矩阵） | 全部参数（约 17.2 亿） |
| 训练方法 | 冻结 N，只训练 A、B；E2B 的检查与停止规则；学习率要另选（10 × F、3 × F 都试过） | 就是 SB16 的 DIRECT（全参数，E2B 的 F-rep4，学习率 3e-5），训练完再与 N 求差；不需要新的超参数 |
| 挂上时 N 的权重 | 不改写（forward hook 把差量加到层输出上） | 原地改写为训练后的权重，摘下时改回 |
| 挂上后的模型 | N 加低秩修正；与任何全参数训练的模型都不同 | 逐位等于 DIRECT 训练出的模型 |
| 行为的依据 | 须自己重测四把尺子 | 与 SB16 的模型是同一个（`state_sha256` 核对），直接沿用 SB16 的尺子 |
| A100 上的结果 | SKEL-1：`MODULE_GAP`；SKEL-1b：`INVALID`（没学到线，见下） | SKEL-2：尚未运行（等 Owner 决定） |

三次的结果摘要：

- **SKEL-1**（LoRA，学习率 10 × F；`results/merged/skel_summary.md`）：`MODULE_GAP`。两个种子都学到了线，但损伤明显重于 DIRECT：D1-diff 1.2535（DIRECT 0.7882），GSM8K 下降 0.235（DIRECT 0.0525），IFEval loose 下降 0.18（DIRECT 0.11）；步数 178 与 270（DIRECT 131 与 130）。
- **SKEL-1b**（LoRA，学习率 3 × F；`results/1b/only101/skel_summary.md`）：只跑了种子 101，`INVALID`。阶段 1 在第 157 步达线（上限 160），阶段 2 到上限 200 步仍未达线（`NEVER`），终点 Acq1 0.7583、Acq2 0.5833，运行在 60 分钟处被截断；种子 202 没有运行。
- **SKEL-2**（DELTA）：CPU 冒烟 `DELTA_OK`（随机小模型，不是结果）；A100 上尚未运行。

**LoRA 形式已关闭**（`OWNER_MESSAGE_2.md` 的背景）：两次 LoRA，学习率 10 × F 时学得会但损伤重（SKEL-1，`MODULE_GAP`），学习率 3 × F 时学不到线（SKEL-1b）；Owner 按 2026-12-20 的决定不调第三次，改用全参数差量。LoRA 的代码（`skel_module.py`、`skel_train.py`、`run_skel.py`）与结果保留不动，`mode=module` 仍接受 LoRA 文件。

### 10.6 SKEL-2 已知的限制

1. **真实模型上的逐位可逆性尚未验证**：CPU 上（手工小模型、E2B 的随机小模型）四项性质逐位成立；A100 上由运行中的 `state_sha256` 核对来确认（含 CUDA 上 int32 环绕加减的行为）。
2. **差量绑定一个 N 与一次训练**：N 有一个位不同，加载即拒绝。
3. **差量文件与完整 checkpoint 一样大**（约 6.9 GB），相对直接保存训练后的权重不省空间；它提供的是「同一个内存中的 N 原地切换、且可逐位验证」。
4. **挂上期间 N 被改写**：同一个模型对象不能同时当 N 用；模式之间须先关闭会话。
5. **耗时是推算**：保存、重新加载、求差、挂摘在真实模型上没有做过（估算按 E2B 的 checkpoint 实测与 `state_sha256` 实测推算）。
6. **差量文件用 `torch.save`**：读取时 `weights_only=True`；只应加载自己写出的文件。

