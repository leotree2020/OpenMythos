# SB3 Owner 消息原文

SANDBOX：不是证据

- 收到时间：2026-12-08 18:06:31 JST（2026-12-08 09:06:31 UTC）
- 时间来源：Executor 收到消息后执行的第一条命令 `date -u` 与 `TZ=Asia/Tokyo date` 的输出
- 运行环境：Claude Code 远程云容器（主机名 `vm`），仅 CPU
- 消息中写明的批准：Owner 于 2026-12-08 决定 E3 的方向并批准本任务（发出本消息即批准）

以下为消息原文（逐字，未改动）：

---

读 CLAUDE.md、metrix/CLAUDE.md（含第 11、12 节）、metrix/sandbox/sb2/ 下全部文件（SB2 的脚本、测试、RUN_ON_A100.md，作为结构的范例）、metrix/e2b/ARM_SPACE.json（configs：F 与 A）、metrix/e2b/DAMAGE_MANIFEST.json、metrix/e2b/src/metrix_e2b/ 中的 data.py、train.py、evaluate.py（只读，供 SB3 调用）、metrix/e2b/results/runs/ 下 F-stage1-101、F-seq-101、A-stage1-101、A-seq-101 四个记录（evaluation 与 stop）。

本消息是 METRIX-E3 的探索实验 SB3 的准备任务（SANDBOX；一整段任务，做完停下）。Owner 于 2026-12-08 决定 E3 的方向并批准本任务（语音原话：「那就按照这个，咱们开始整一下。」；发出本消息即批准）。你是 Executor。分支 metrix-e2，最新提交应为 3ceb029 开头，不符就停下报告。本任务只用 CPU：不下载或加载模型权重，不训练真实模型，不生成或读取任何 TEST（E2B 的 TEST 文件已存在于某些机器与记录中：SB3 的任何脚本不得打开 TEST 文件、不得读取 results/test_details/ 与 test_evaluation_result.json）。只做普通推送，不 force push，不推送标签，不经 PR。只在 metrix/sandbox/sb3/ 下写；其余一律不改。SANDBOX 不送审。

第一步：把本消息原文与收到它的时间（JST 与 UTC）存为 metrix/sandbox/sb3/OWNER_MESSAGE.md，提交并推送。

背景（Review Gate 2026-12-08）：E2B 最终状态 PASS。TEST 上三个种子平均：F 阶段 1 结束时 D1-diff 0.963、D2 损伤 0.005；A 阶段 1 结束时 D1-diff 0.061、D2 损伤 0.015；学完批 2 后 F-seq 的 D1-diff 0.703、D2 0.029、批 1 的 Acq1 0.707；A-seq 的 D1-diff 0.282、D2 0.176、Acq1 0.612；RAG 不改参数，Acq1 0.864、Acq2 0.844。E3 的方向（Owner 选定）：低损伤的巩固。待验证的推测（方向文件第 4b 节第 4 条）：约束到的能力才被保住——A 的锚只有普通文本，所以 D1 保住而 D2 与旧事实没有保住。SB3 的目的：量一量「学新事实时掺入普通文本与普通问答」能否同时压低 D1 与 D2 的损伤，并给 E3 的协议提供实测数字。SB3 不是证据。

A. 四种配方（都从 N 出发，学 E2 数据的批 1；种子 101；事实句的数据流与 E2B 的 F 阶段 1 种子 101 相同，每步 8 句；学习量检查与停止用 E2B 冻结的规则：粗检每 6 步，Acq1 ≥ 0.40 后逐步，第一次 ≥ 0.80 即停，步数上限 160）
1. 配方 M-KL（A 的配置：学习率、λ、KL 的写法都从 ARM_SPACE.json 的 A 读取）：锚由「4 段普通文本」改为「每步 4 段普通文本 + 4 个问答格式的提示」，对这 8 项都计算 KL(p_base || p_θ)；问答提示的 KL 须包含预测答案字母的那个位置。普通文本与 A 用同一来源、同一取法。
2. 配方 R-TQ（F 的配置）：每步 8 句事实 + 4 段普通文本（语言模型的交叉熵）+ 4 个问答项（只在答案字母位置计交叉熵，目标为正确答案）；总损失 = 事实损失 + 1.0 ×（附加项损失的平均）。
3. 配方 R-T（F 的配置）：每步 8 句事实 + 4 段普通文本（交叉熵），同样的加权。
4. 基准不重跑：F 与 A 取 E2B 正式运行种子 101 的记录（F-stage1-101、A-stage1-101 的 DEV 评测；学完批 2 的 F-seq-101、A-seq-101）。用 CPU 测试证明 SB3 的训练函数在附加项为空时与 metrix_e2b 的 train_stage 逐步相同（参数的 sha256、损失）。
5. 问答项的来源：MMLU 中 D2 的 DEV 与 TEST 都不使用的划分（你从 DAMAGE_MANIFEST.json 核对 D2 各集合取自哪个划分；若 dev 划分（每科 5 题）未被任何 D2 集合使用则用它，否则停下报告）；排除与 D2 DEV 提示相同的条目（只与 DEV 比，不读 TEST）；提示的格式与 D2 的打分提示相同。记录条数、来源文件的 sha256、取用顺序（按种子固定打乱后循环）。上机时需要新下载的非 TEST 输入写入 RUN_ON_A100.md 并固定哈希。
6. 每个配方在停止的那一步做完整 DEV 评测（与 E2B 相同的函数：Acq1、Acq2、unread、D1 各领域、D2、D2c），参数存为内存快照。

B. 阶段 2（顺序学批 2，不复习批 1；附加材料与同一配方相同；停止规则用 E2B 阶段 2 的：Acq2 ≥ 0.20 后逐步，第一次 ≥ 0.80 即停，步数上限 120；停止处做完整 DEV 评测，得到批 1 的保持、Acq2、D1、D2）
运行顺序（时间不够时后面的记为 NOT_RUN）：(1) M-KL 阶段 1；(2) R-TQ 阶段 1；(3) R-T 阶段 1；(4) M-KL 阶段 2；(5) R-TQ 阶段 2；(6) R-T 阶段 2。任一阶段 1 为 NEVER 时它的阶段 2 不跑。

C. 时间、输出与文档
1. 脚本自己计 GPU 时间：累计 55 分钟不再开始新的运行，60 分钟硬停；每个运行结束立即写盘。只在 NVIDIA A100 80GB 上运行。
2. 估算（metrix/CLAUDE.md 第 12 节第 1、3、6 条）：分运行列出预计 GPU 分钟，每项注明实测（出处文件）或推算；附加项使每步变慢多少是推算，写明；显存按 A 的实测（训练步 47.7 GB）加附加项估算，写明判断依据。预计跑不完的运行如实列出。
3. 输出 sb3_result.json 与 sb3_summary.md：每个运行的 s*、步数、停止值、每步秒数、显存峰值；停止处的 Acq1、Acq2、unread、D1-all、D1-diff、D1-same、D2 损伤、D2c、acc_d2；与基准（E2B 种子 101 的 F、A，DEV）并排的表；阶段 2 的批 1 保持量（阶段 1 停止处的 Acq1 减阶段 2 停止处的 Acq1）；R-TQ 的 D2 若高于 N，单独标出（在同类题上训练会抬高 D2，不能读作「没有损伤」）。
4. CPU 冒烟走通全部 6 个运行与计时停止；测试断言：不打开任何 TEST 文件；问答项与 D2 DEV 提示不重合；附加项为空时与 train_stage 相同。
5. RUN_ON_A100.md：Owner 与 Executor 的全部命令原文，不含占位符（git 身份写 user.name "leotree2020"、user.email "useki303@gmail.com"）；开机沿用 metrix/e1-v1b/scripts/owner_setup_a100.sh 与换到 metrix-e2 分支的步骤。
6. 提交数上限 3 个：Owner 消息 1、SB3 脚本与冒烟输出 1、修正 1。

D. 停点
完成后停下。最终回复写明：全部提交；问答项的来源、条数与核对结果；分运行的估算表与预计跑不完的运行；冒烟与测试结论；你对这四种配方的定义中认为含糊或可能使结果难以解释之处（例如学习率不同、加权 1.0、问答项用标签还是用 KL）；RUN_ON_A100.md 中 Owner 要粘贴的全部命令原文；正式运行 SB3 应使用的提交 hash。发现配方无法按上述定义实现：停下报告，不自行改定义。

---

# SB3 脚本修订：Owner 消息原文（第二条）

- 收到时间：2026-12-08 21:57:47 JST（2026-12-08 12:57:47 UTC）
- 时间来源：Executor 收到消息后执行的第一条命令 `date -u` 与 `TZ=Asia/Tokyo date` 的输出
- 运行环境：Claude Code 远程云容器（主机名 `vm`），仅 CPU
- 消息中写明的批准：Owner 于 2026-12-08 批准（发出本消息即批准）

以下为消息原文（逐字，未改动）：

---

读 CLAUDE.md、metrix/CLAUDE.md（含第 11、12 节）、metrix/sandbox/sb3/ 下的 OWNER_MESSAGE.md、sb3_train.py、test_sb3.py、estimate_gpu_time.py、RUN_ON_A100.md、acceptance/README.md。

本消息是 SB3 的脚本修订任务（SANDBOX；一整段任务，做完停下）。Owner 于 2026-12-08 批准（发出本消息即批准）。你是 Executor。分支 metrix-e2，最新提交应为 4a1969c 开头，不符就停下报告。只用 CPU：不下载或加载模型权重，不训练真实模型，不生成或读取任何 TEST。只做普通推送，不 force push，不推送标签，不经 PR。只改 metrix/sandbox/sb3/ 下的文件。SANDBOX 不送审。

第一步：把本消息原文与收到它的时间（JST 与 UTC）追加到 metrix/sandbox/sb3/OWNER_MESSAGE.md 的末尾（原有内容不改），提交并推送。

Review Gate 的核对与裁决（2026-12-08）：提交 f6881b0、4a1969c 在库；3ceb029 之后只新增了 metrix/sandbox/sb3/ 下的文件。你列的 12 条解释中，第 2 至 12 条接受。第 1 条（M-KL 的 KL 把 4 段文本与 4 个问答提示的全部位置放在一起按 token 平均）不接受，原因在准备消息的写法含糊，责任在 Review Gate：A 的锚每步约 512 个位置，问答提示加入后，预测答案字母的位置只有 4 个，占全部 KL 位置不到 1%；而 D2 正是在这个位置上打分。这样 M-KL 对「约束到的能力才被保住」的检验几乎不起作用，结果无法解释。metrix/e2b/src 下被 git 忽略的 4 个 .pyc：不处理。

A. 修订
1. M-KL 的损失改为：事实损失 + λ ×（KL_text + KL_ans）。KL_text：4 段普通文本上的 KL，写法与 A 的 anchor_kl 完全相同（位置 t ≥ 2 的 token 平均）。KL_ans：4 个问答提示各自在「预测答案字母的那个位置」上的 KL(p_base || p_θ)，对 4 项取平均。问答提示的其余位置不计 KL。λ 仍取 A 的冻结值。
2. 测试：(1) M-KL 去掉问答项时仍与 E2B 的 A 步逐步相同（原有测试保留）；(2) KL_ans 只来自每个问答项的一个位置，且该位置是打分时读取答案字母分布的位置（与 D2 打分函数取的位置相同，用测试断言）；(3) 两阶段反向传播与单图梯度的相对差仍在原有界限内。
3. 记录：每步分别记录 KL_text 与 KL_ans；sb3_summary.md 中 M-KL 一行给出两者在停止处前 10 步的平均。
4. R-TQ、R-T 与其余代码不改。estimate_gpu_time.py 重算（M-KL 每步的 KL 位置变少，写明是推算）；测试与三种冒烟按最终代码重跑，输出入库；RUN_ON_A100.md 与 acceptance/README.md 同步。
5. 提交数上限 3 个：Owner 消息 1、修订 1、修正 1。

B. 完成
停下。最终回复写明：全部提交；测试数量与结果；三种冒烟的结论；新的估算表与预计跑不完的运行；正式运行 SB3 应使用的提交 hash。
