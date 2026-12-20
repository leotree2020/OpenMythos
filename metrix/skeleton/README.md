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
