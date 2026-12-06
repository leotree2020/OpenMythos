# SB1 Owner 消息原文

- 收到时间：2026-12-06 10:38:21 JST（2026-12-06 01:38:21 UTC）
- 时间来源：Executor 收到消息后执行的第一条命令 `date -u` 与 `TZ=Asia/Tokyo date` 的输出
- 运行环境：Claude Code 远程云容器（主机名 `vm`），仅 CPU
- 消息中写明的批准时间：2026-12-06 10:34 JST（Owner）

以下为消息原文（逐字，未改动）：

---

读 CLAUDE.md、metrix/CLAUDE.md、metrix/e1-v1b/RUNBOOK_A100_V1B.md 第 2、3.0 至 3.4 节、metrix/e1-v1b/src/metrix_e1v1b/ 下的 train.py、evaluate.py、data.py、pipeline.py（只为复用其中的函数）。

这是 E2 之前的探索实验 SB1 的准备任务（一整段任务，做完才停）。Owner 于 2026-12-06 10:34 JST 批准。你是 Executor。本任务全程只用 CPU：不下载或加载模型权重，不训练真实模型；任何时候都不生成、不读取 TEST。只做普通推送，不得 force push，不推送标签，不经 PR。不改 metrix/e1-pilot/、metrix/e1-v1/、metrix/e1-v1b/ 下的任何文件与两个 agent 定义。

第一步：从 metrix-e1-v1b-protocol-v1 的 b76a77d77616df9fd4488f0086b9e61ed6835ab7 开出新分支 metrix-e2（不符就停下报告）。把本消息原文与收到它的时间（JST 与 UTC）存为 metrix/sandbox/sb1/OWNER_MESSAGE.md，作为第一个提交并推送。

一、同步规则文件（Owner 于 2026-12-05 16:53 JST 批准的提速四条，与 2026-12-06 10:34 JST 对 SB1 的批准；单独一个提交，只改 metrix/CLAUDE.md）
1. 新增第 11 节「提速规则与 SANDBOX」，写入下列各条的全文，并注明出处与批准时间：
   a. E1 到 E1-V1B 为止，不再修改；之后的阶段从 E2 开始。
   b. SANDBOX（探索实验）：目录 metrix/sandbox/<编号>/；不写协议，不送审查；单次 GPU 时间以 60 分钟为限，由脚本强制；只用 TRAIN 与 DEV，任何时候都不生成、不读取 TEST；不修改任何已冻结的文件与已有的结果记录；结果不参与任何 Gate，不进入任何正式结论，只用于决定是否、怎样做正式实验；每个输出文件的开头写明「SANDBOX：不是证据」；每次 SANDBOX 须有 Owner 的批准原文入库（metrix/sandbox/<编号>/OWNER_MESSAGE.md）之后才可运行。
   c. 审查范围：只有影响数据、split、候选集、指标、门槛、打分、统计或可复现性的代码改动才送 code-reviewer 与 data-auditor；纯文档、证据提交、报告与 SANDBOX 不送审。
   d. 指令形式：给 Executor 的指令写成可独立跑完的一整段任务，中间只在指令写明的停点停下。
2. 第 3 节「硬性禁止」补一句：第 11 节 b 款的 SANDBOX 是本节「PROTOCOL_FROZEN 之前不训练、不评测」的唯一例外；「不生成 TEST」没有例外。
3. 第 5 节第 1 条改为「每次提交前调用 code-reviewer，范围按第 11 节 c 款」；其余各条不动。第 2 节「当前阶段」改为：E1-V1B 已结束（最终状态 PASS，2026-12-06）；E2 准备中。
4. 提交说明里列出改动的节号。这个提交本身属于纯文档，不送审。

二、SB1 的脚本（放在 metrix/sandbox/sb1/；不送审；可以 import metrix_e1v1b 的函数，不得修改它们）
目的：看「按顺序学两批」时第一批会不会被忘、忘多少，以及三种做法的大致差别，用来决定 E2 的设计。不是证据。
1. 数据：用 v1b 的非 TEST 数据（与 v1b 相同的生成方式与参考哈希核对）。把 240 条 learned fact 按 fact 的固定顺序交替分成批 1 与批 2 各 120 条（natural 与 random 两层各自交替，使两批的分层构成相同）；写出两批的 fact 标识清单与 sha256。训练句与 DEV 问句按所属 fact 归入各自的批。
2. 学习量：Acq1 = 批 1 的 DEV-QA 准确率，Acq2 = 批 2 的 DEV-QA 准确率，定义与 v1b 的 Acq 相同，只是按批分开算；每次检查同时算两个。
3. 每个 arm 一个种子（707），流程相同：
   阶段 1：只用批 1 的训练句训练，直到 Acq1 ≥ 0.80 或 240 步。
   阶段 2：换新的优化器（重新 warmup，其余超参不变），训练直到 Acq2 ≥ 0.80 或 240 步；到达之后再继续训练 60 步（看过度训练时第一批的变化），然后结束。
   检查间隔：两个阶段都是 a < 0.50 时每 12 步、之后每 6 步（a 指当前阶段的目标批）；阶段 2 到达 0.80 之后的 60 步内每 12 步。每次检查记录步数、Acq1、Acq2。
   完整 DEV 评测（D1、D2，定义同 v1b）做三次：阶段 1 结束时、阶段 2 第一次到达 Acq2 ≥ 0.80 时（未到达则在 240 步时）、阶段 2 结束时。相对 N 的损伤用同一进程里先算一次的 N 的评测。
4. 三个 arm：
   F-seq：v1b 的 F 配置。
   A-seq：v1b 的 A 配置。
   F-replay：v1b 的 F 配置；阶段 2 的每个 batch 一半取自批 2、一半取自批 1 的训练句（批 1 的句子按固定种子循环取）。
5. 不保存 checkpoint 到磁盘（模型在进程内从阶段 1 接到阶段 2）；每个 arm 开始时从底座权重重新加载。
6. 限时：用 GPU 时钟累计，超过 55 分钟时不再开始新的 arm 或新的完整评测，写出已有结果后正常结束；任何情况下不超过 60 分钟。arm 的顺序为 F-seq、F-replay、A-seq。
7. 显存：沿用 v1b 的处理（检查与评测前释放梯度并清缓存）。任一时刻 max_memory_reserved 超过总显存的 0.80 倍：停止，写出已有结果。
8. 输出：metrix/sandbox/sb1/results/sb1_result.json（每个 arm 的检查序列、三次完整评测的 D1 各项与 D2、各阶段步数与秒数、显存、GPU 秒数）与 sb1_summary.md（一张表：每个 arm 在阶段 1 结束、阶段 2 到达 0.80、阶段 2 结束三个时刻的 Acq1、Acq2、D1-diff、D2；以及保留率 = 该时刻的 Acq1 ÷ 阶段 1 结束时的 Acq1）。两个文件开头都写「SANDBOX：不是证据」。
9. 入口：metrix/sandbox/sb1/run_sb1.py，参数 --inputs、--work、--smoke。--smoke 用冒烟模型与合成数据在 CPU 上走完三个 arm 的全部代码路径（步数可缩短）。
10. 另写 metrix/sandbox/sb1/RUN_ON_A100.md：在租用的机器上要执行的命令原文（环境安装与输入下载照 v1b 手册第 3.2 至 3.4 节，写出换成本分支后的命令；然后是 run_sb1.py 的命令；最后是只 git add metrix/sandbox/sb1/results/ 下明确路径的提交与推送）。磁盘需求写明（不保存 checkpoint，预计远小于 300 GB；owner_setup_a100.sh 的 300 GB 检查不改，Owner 仍租 350 GB）。

三、验收（都在 CPU 上）
1. python metrix/sandbox/sb1/run_sb1.py --smoke 走完，写出两个输出文件；把 stdout 存为 metrix/sandbox/sb1/smoke_stdout.txt。
2. 两批的 fact 数各 120、分层构成相同、互不相交、并集等于 240 条 learned fact：用一个小脚本核对并把输出入库。
3. 确认脚本里没有任何读取或生成 TEST 的调用（给出检索方式与结果）。
4. v1b 的测试不受影响：metrix/e1-v1b 下的测试仍全部通过（写明数量）。

四、提交
共 3 个提交为宜：证据（Owner 消息）；规则文件；SB1 的脚本与验收输出。都不送审（第 11 节 c 款自规则文件提交之后生效）。

五、完成后
停下。最终回复写明：分支与三个提交的完整 hash；metrix/CLAUDE.md 改动的节号与新增第 11 节的全文；冒烟的结论；验收第 2、3、4 项的结果；按 v1b 实测常数估算的 SB1 的 GPU 时间（分 arm）；RUN_ON_A100.md 中 Owner 需要做的步骤。
