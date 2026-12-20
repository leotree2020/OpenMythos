# SKEL-1b Owner 消息原文

SANDBOX：不是证据

- 收到时间：2026-12-20 18:25:22 JST（2026-12-20 09:25:22 UTC）
- 时间来源：Executor 收到消息后执行的第一条命令中 `date -u` 与 `TZ=Asia/Tokyo date` 的输出（消息本身不带时间戳）
- 运行环境：Claude Code 远程云容器（Linux），仅 CPU
- 消息中写明的批准：Owner 于 2026-12-20 18:23 JST 决定（原话：「请继续下一步」）；发出本消息即批准

以下为消息原文（逐字）：

----

读 metrix/CLAUDE.md（含第 11、12 节）、metrix/skeleton/ 下的全部文件（OWNER_MESSAGE.md、OWNER_RUN_APPROVAL.md、module_config.json、run_skel.py、skel_analysis.py、skel_estimate.py、RUN_ON_A100.md、README.md、results/merged/skel_summary.md）。

本消息是 SKEL-1b 的准备任务（SANDBOX；一整段任务，做完停下）：对 SKEL-1 判定 MODULE_GAP 的模块只改一处（LoRA 学习率由 F 的 10 倍降为 3 倍）重做一次。这一步回答的问题：模块版 DIRECT 的损伤明显重于全参数版，是否来自学习率过大。Owner 于 2026-12-20 18:23 JST 决定（原话：「请继续下一步」）；发出本消息即批准。你是 Executor。分支 metrix-e2，最新提交应为 059d089 开头，不符就停下报告。本任务只用 CPU：不下载或加载模型权重，不训练真实模型，不生成或读取任何 Metrix 的 TEST。只做普通推送，不 force push，不推送标签，不经 PR。只在 metrix/skeleton/ 下写，且不改动 results/、acceptance/ 下已有的文件。SANDBOX 不送审。提交数上限 3 个。

第一步：把本消息原文与收到时间（JST 与 UTC）存为 metrix/skeleton/OWNER_MESSAGE_1B.md，提交并推送。

1. 配置：新增 metrix/skeleton/module_config_1b.json，与 module_config.json 只差 learning_rate_multiple_of_F = 3（注释写明：SKEL-1 用 10 倍时 GSM8K 下降 0.235、D1-diff 1.25，步数为全参数的 1.4 至 2.1 倍；3 倍是 SKEL-1b 的尝试值，同样未验证）。run_skel.py 增加 --config 参数（默认仍为 module_config.json，行为不变）；结果文件记录所用配置文件的路径与 sha256。
2. 运行方式：一次一个种子（run_skel.py --only 101 与 --only 202 各一次，各自 60 分钟），输出目录分别为 $WORK/skel1b/101 与 $WORK/skel1b/202；用现有的 --merge 合并成 results/1b/merged/。SKEL-1 的 --only 与 --merge 已有测试与冒烟，直接复用；需要改动时写明。
3. 判定：规则与阈值不变（skel_analysis.py 不改）；对照仍为 SB16 的 DIRECT。摘要中另加一张三行并排表：DIRECT、SKEL-1 的模块（lr 10×）、SKEL-1b 的模块（lr 3×），列 Acq1、Acq2、四把尺子、步数。
4. 估算：按 SKEL-1 实测（一个种子约 60 分钟中 check_fine 占大头）；学习率降低后到达步数可能增加，按 SKEL-1 的 202（阶段 1 为 96 步、阶段 2 为 174 步）× 1.3 作 SLOW 情形；任一种子预计做不完时如实写明并给出只减一项的建议，不自行改动。
5. 手册：metrix/skeleton/RUN_ON_A100_1B.md，覆盖整台机器（开机、环境、下载、核对、种子 101、提交、种子 202、提交、合并、提交），全部命令原文，不含占位符（git 身份写 user.name "leotree2020"、user.email "useki303@gmail.com"）；运行提交按内容核对，允许路径在 SKEL-1 的基础上加上 results/1b/ 与 OWNER_RUN_APPROVAL_1B.md；四项预期值写明。
6. 测试：--config 读到的学习率为 3 × F；默认配置行为与 SKEL-1 逐步相同（冒烟数据）；results/1b/ 的路径不与 SKEL-1 的结果冲突；手册测试。
7. 停点：完成后停下。最终回复写明：全部提交；配置的差异（diff 原文）；估算与是否能做完；测试与冒烟结论；Owner 要粘贴的全部命令原文；正式运行应使用的提交 hash。发现某项无法按定义实现：停下报告，不自行改定义。
