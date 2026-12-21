# SKEL-2 Owner 消息原文

SANDBOX：不是证据

- 收到时间：2026-12-21 11:49:56 JST（2026-12-21 02:49:56 UTC）
- 时间来源：Executor 收到消息后执行的第一条命令中 `date -u` 与 `TZ=Asia/Tokyo date` 的输出（消息本身不带时间戳）
- 运行环境：Claude Code 远程云容器（Linux），仅 CPU
- 消息中写明的批准：Owner 于 2026-12-21 11:41 JST 决定（SKEL-1 与 SKEL-1b 两次 LoRA 分别为 MODULE_GAP 与学不到线，按 2026-12-20 的决定不调第三次，改用全参数差量）；发出本消息即批准

以下为消息原文（逐字）：

----

读 metrix/CLAUDE.md（含第 11、12 节）、metrix/skeleton/ 下的全部文件（OWNER_MESSAGE.md、OWNER_MESSAGE_1B.md、skel_module.py、skel_modes.py、skel_train.py、run_skel.py、skel_analysis.py、README.md、results/merged/skel_summary.md、results/1b/only101/skel_summary.md）、metrix/sandbox/sb16/sb16_train.py、metrix/sandbox/sb16/run_sb16.py（DIRECT 的重放与终点评测）、metrix/e2b/src/metrix_e2b/train.py 中 save_checkpoint / reload_checkpoint 与 state_sha256 的实现。

本消息是 SKEL-2 的准备任务（SANDBOX；一整段任务，做完停下）：模块形式由 LoRA 改为全参数差量。这一步回答的问题：能否把 SB16 的 DIRECT（全参数直接学，E2B 的 F-rep4 配方）训练出的权重与原模型的差做成可挂上、摘下的文件，挂上后的行为与训练后的模型逐位相同、摘下后与原模型逐位相同，并保留 SKEL-1 的三种模式入口。Owner 于 2026-12-21 11:41 JST 决定（SKEL-1 与 SKEL-1b 两次 LoRA 分别为 MODULE_GAP 与学不到线，按 2026-12-20 的决定不调第三次，改用全参数差量）；发出本消息即批准。你是 Executor。分支 metrix-e2，最新提交应为 14c3b17 开头，不符就停下报告。本任务只用 CPU：不下载或加载模型权重，不训练真实模型，不生成或读取任何 Metrix 的 TEST。只做普通推送，不 force push，不推送标签，不经 PR。只在 metrix/skeleton/ 下写，且不改动 results/、acceptance/ 下已有的文件。SANDBOX 不送审。提交数上限 3 个。

第一步：把本消息原文与收到时间（JST 与 UTC）存为 metrix/skeleton/OWNER_MESSAGE_2.md，提交并推送。

A. 全参数差量模块（DELTA）
1. 训练：与 SB16 的 DIRECT 完全相同（按 E2B 的 DEV 记录重放 F-rep4 的停止步，不做检查；训练代码直接调用 sb16 / E2B 的实现，不另写训练步）。训练结束后：差量 = 训练后每个参数张量 − N 的对应张量，以 float32 保存；记录 N 的 state_sha256、训练后模型的 state_sha256、差量文件的 sha256、字节数。
2. 挂上 = 对每个参数张量原地加上差量；摘下 = 原地减去。用测试证明（小模型，CPU）：(a) 挂上后的 state_sha256 等于训练后模型的记录（逐位相同，不只是近似）；(b) 摘下后的 state_sha256 等于 N 的记录；(c) 挂上全零差量时 state_sha256 不变；(d) 挂、摘各做 3 轮后仍等于 N。(a) 与 (b) 的逐位相同依赖浮点加减的可逆性：若测试发现不可逆（x + d − d ≠ x），改为挂上时保存 N 的张量副本在 CPU 内存、摘下时恢复副本，并写明这一选择与内存代价。
3. 文件格式：与 LoRA 模块相同的外壳（配置、训练数据哈希、N 的 state_sha256、训练后的 state_sha256），加载时核对 N 的哈希不符则拒绝。文件约 6.9 GB，保存与加载用 E2B 的 checkpoint 实现（已有 A100 实测的耗时）。
4. 三种模式入口不变：`mode=module` 改为可接受 DELTA 文件或 LoRA 文件（按文件内的类型字段分派），其余两种模式不动。

B. 在 A100 上要做的（本任务只准备，不上机）
1. 对种子 101、202：重放 DIRECT 到 SB16 记录的停止步，核对两批逐事实得分与 SB16 相同（不同即 REPLAY_MISMATCH，该种子停止）；保存差量文件；摘下后核对 N 的哈希；重新加载差量并挂上，核对 state_sha256 等于训练后的记录；挂上状态下做一次 E2B 完整 DEV 评测，核对 Acq1、Acq2 与逐事实得分等于 SB16 的终点记录（这是「挂上后的行为与训练后的模型相同」在真实模型上的证明）。四把尺子不重测：SB16 已有同一模型的数值，直接引用。
2. MODES 单元照 SKEL-1：base 与 rag 与 E2B 记录核对。
3. 判定（写死）：两个种子都满足「重放相同、摘下后等于 N、重新加载并挂上后等于训练后、挂上后的 DEV 评测与 SB16 逐事实相同」为 DELTA_OK；任一不满足为 DELTA_FAIL（列出项）；没做完为 INVALID。
4. 估算：训练按 SB16 实测（两个种子共 855 秒）；保存、加载、哈希按 E2B 实测；评测按 SB16；两个种子加 MODES 是否在一次 60 分钟内做完。
5. 磁盘：两个差量文件约 14 GB；手册写明可用空间要求。

C. 测试、手册、文档
1. CPU 测试：A2 的四条性质；文件往返；N 哈希不符时拒绝；mode=module 对两种文件的分派；判定规则的全部分支；不打开任何 TEST 文件。
2. RUN_ON_A100_2.md：整台机器的全部命令原文，不含占位符（git 身份写 user.name "leotree2020"、user.email "useki303@gmail.com"）；运行提交按内容核对，允许路径在现有基础上加上 results/2/ 与 OWNER_RUN_APPROVAL_2.md 与 RUN_ON_A100_2.md；四项预期值写明。
3. README 更新：两种模块形式的对比（文件大小、训练方式、SKEL-1 / 1b / 2 的结果摘要），说明 LoRA 形式已关闭及原因（两次：lr 10×F 损伤重；lr 3×F 学不到线）。

D. 停点
完成后停下。最终回复写明：全部提交；差量的实现要点（挂摘方式、可逆性测试的结果与所做的选择）；A2 四条性质的测试结果；估算与是否能一次做完；测试与冒烟结论；你认为定义含糊之处与所做的选择；Owner 要粘贴的全部命令原文；正式运行应使用的提交 hash。发现某项无法按定义实现：停下报告，不自行改定义。
