# base4b Owner 消息原文

SANDBOX：不是证据

- 收到时间：2026-12-21 16:29:06 JST（2026-12-21 07:29:06 UTC）
- 时间来源：Executor 收到消息后执行的第一条命令中 `date -u` 与 `TZ=Asia/Tokyo date` 的输出（消息本身不带时间戳）
- 运行环境：Claude Code 远程云容器（Linux），仅 CPU
- 消息中写明的批准：Owner 于 2026-12-21 16:24 JST 决定把底座换成 Qwen/Qwen3-4B；发出本消息即批准
- 收到时分支 metrix-e2 的最新提交：ead0879c0f45157febe36b498252628ec55eba6c（与消息所写 ead0879c 相符）

以下为消息原文（逐字）：

读 CLAUDE.md、metrix/CLAUDE.md（含第 11、12 节与「固定项」）、metrix/skeleton/README.md、metrix/skeleton/run_skel2.py、metrix/skeleton/RUN_ON_A100_2.md、metrix/specialist/base_select/results/SUMMARY.md。

本消息是「做能用的模型」第二步的第三份任务：换底座的准备 base4b（SANDBOX；只写代码、文档与测试，不碰 GPU；做完停下）。Owner 于 2026-12-21 16:24 JST 根据 base_select 结果决定把底座从 Qwen/Qwen3-1.7B 换成 Qwen/Qwen3-4B（revision 1cfa9a7208912126459214e8b04321603b3df60c，base_select 运行日记录的 main commit）。这一步回答的问题：4B 在单张 A100 80GB PCIe 上能否用 E2B 的 F-rep4 配方全参数训练，以及 4B 的各把尺子的起点（N 基线）是多少。发出本消息即批准。你是 Executor。分支 metrix-e2，最新提交应为 ead0879c 开头，不符就停下报告。本任务只用 CPU：不下载、不加载任何模型权重与分词器，不调用任何模型，不训练。不生成、不打开任何 TEST 文件。只做普通推送，不 force push，不推送标签，不经 PR。只在 metrix/base4b/ 下写，外加第 A 条允许的一个文件；其余一律不改。提交数上限 4 个。SANDBOX 不送审。

第一步：把本消息原文与收到时间（JST 与 UTC）存为 metrix/base4b/OWNER_MESSAGE.md，提交并推送。

A. 固定项的改动记录（单独一个提交，只改 metrix/CLAUDE.md 这一处）
1. 在「模型」一行下加一行：2026-12-21 16:24 JST 起，下一阶段（做能用的模型）的底座为 Qwen/Qwen3-4B @ 1cfa9a7208912126459214e8b04321603b3df60c；原因：base_select（提交 ead0879c）中 1.7B 带规则只答 0.49，4B 答 0.85；E1–E3 与 skeleton 的已有结果仍属 1.7B，不重算。提交信息写明「Owner 决定 2026-12-21 16:24 JST」。不改该文件其他任何字。

B. 可训练性实测（写成 metrix/base4b/run_base4b.py，一条命令；全部数字写入 results/trainability.json）
1. 配方 A = E2B F-rep4 原样（全参数 AdamW，阶段 1 batch 1；阶段 2 batch 2 + 每步回放 4 句阶段 1 句子），数据用 E2B 的 DEV 事实训练句（与 SKEL-2 相同的输入），底座换成 4B；各阶段各跑 10 步，不看 Acq，不做停止规则。记录：每步秒数、每阶段 torch.cuda.max_memory_allocated 与 max_memory_reserved（GB，10^9）、loss 序列。
2. 配方 B（只在 A 的任一阶段 OOM 或 max_memory_reserved > 76 GB 时运行，由程序判定，不由人决定）：A + 梯度检查点（gradient checkpointing）+ 优化器状态 8-bit（bitsandbytes 的 AdamW8bit，版本写进 requirements）。其余不变。同样记录。B 也不成：停下，不再试第三种。
3. 可复现核对：通过的配方再跑一次阶段 1 的 10 步，比较两次的权重是否逐位相同（SKEL-2 的 delta 模块依赖逐位回放）。不同：记录不同的张量数与最大差，标 REPLAY_DIFF，不自行修。
4. 判定（写进 README，运行日不得改）：某配方两个阶段都完成、max_memory_reserved ≤ 76 GB、阶段 2 每步 ≤ 20 秒、逐位相同 → TRAINABLE_A 或 TRAINABLE_B；否则 NOT_TRAINABLE。

C. 4B 的 N 基线（只在 B 判定为 TRAINABLE 之后运行；一次，不训练）
1. 用 E2B 现有的评测代码原样对 4B 测：Acq1/Acq2（DEV 事实，未学过，预期接近 0）、D1-diff 的参照 NLL、D2'、GSM8K 200、IFEval 150 loose；全部用 E2B 固定的题集与种子。写入 results/n_baseline.json；并算 1.7B 的 N 基线（D2' 0.5757、GSM8K 0.845、IFEval 0.660）与 4B 的差。
2. 噪声线不重算，沿用 E2B 的数（D1 0.0555、D2' 0.03、GSM8K 0.05、IFEval 0.06），README 写明这是沿用。

D. 运行手册 RUN_ON_A100.md
1. 机器同 base_select；GPU 时钟 60 分钟从 run 起算，含下载；55 分钟后不开新段（段 = 配方 A、配方 B、复现核对、N 基线各算一段），60 分钟硬停；每段做完立刻 git add 明确路径提交推送。
2. 开始前核对：分支头、GPU 型号含 A100 与 80GB、4B 的 revision 等于 A 条写定的值、权重文件 sha256 记入 manifest。
3. 不在机器上改代码；任何核对不符停下报告。

E. 测试（CPU，假模型）：判定逻辑的四个分支各一例；配方 B 的触发条件；逐位比较的相同与不同各一例；手册命令不含占位符。

F. 停点
完成后停下。最终回复写明：全部提交；A 条改动的 diff 原文；配方 A、B 的确切超参列表；判定线原文；RUN_ON_A100.md 原文；测试数与结果；时间与显存的推算（标明是推算）；你认为定义含糊之处与所做的选择。发现某项无法按定义实现：停下报告，不自行改定义。
