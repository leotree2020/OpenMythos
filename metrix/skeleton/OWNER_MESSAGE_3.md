# SKEL-3 Owner 消息原文

SANDBOX：不是证据

- 收到时间：2026-12-23 14:31:53 JST（2026-12-23 05:31:53 UTC）
- 时间来源：Executor 收到消息后执行的第一条命令中 `date -u` 与 `TZ=Asia/Tokyo date` 的输出（消息本身不带时间戳）
- 运行环境：Claude Code 远程云容器（Linux），仅 CPU
- 收到时分支 metrix-e2 的最新提交：89c32fc5（`git log` 的短哈希；与消息要求的「89c32fc5 开头」相符）
- 消息中写明的批准：Owner 于 2026-12-23 14:14 JST 批准继续；发出本消息即批准

以下为消息原文（逐字）：

----

读 CLAUDE.md、metrix/CLAUDE.md（含第 11、12 节与「固定项」）、metrix/skeleton/README.md（尤其第 10 节）、metrix/skeleton/run_skel2.py、metrix/base4b/README.md 与 metrix/base4b/results/trainability.json、metrix/base4b/results/n_baseline.json、metrix/specialist/base_select/base_select.py（exam 的字母打分）、metrix/specialist/exam_v1/README.md。

本消息是「做能用的模型」第二步的第四份任务：SKEL-3 准备（SANDBOX；只写代码、文档与测试，不碰 GPU；做完停下）。这一步回答的问题：骨架（base / module / rag 三种模式）搬到 Qwen3-4B + 配方 B 之后，module 模式学了 exam_v1 的 84 条规则句能在考题上多答多少、各把尺子掉多少；rag 模式用现有检索答多少。Owner 于 2026-12-23 14:14 JST 批准继续。发出本消息即批准。你是 Executor。分支 metrix-e2，最新提交应为 89c32fc5 开头，不符就停下报告。本任务只用 CPU：不下载、不加载任何模型权重与分词器，不调用任何模型，不训练。不生成、不打开任何 TEST 文件。只做普通推送，不 force push，不推送标签，不经 PR。只在 metrix/skeleton/ 下写新文件（run_skel3.py、skel3_*.py、test_skel3.py、RUN_ON_A100_3.md、README.md 新增第 11 节、OWNER_MESSAGE_3.md、acceptance/3/、smoke/3/），外加第 F 条允许的一个文件；已有文件除 README.md 追加一节外一律不改。提交数上限 4 个。SANDBOX 不送审。

第一步：把本消息原文与收到时间（JST 与 UTC）存为 metrix/skeleton/OWNER_MESSAGE_3.md，提交并推送。

A. 底座与配方（写死，运行时核对）
1. 底座 Qwen/Qwen3-4B @ 1cfa9a7208912126459214e8b04321603b3df60c（metrix/CLAUDE.md 第 2 节）。
2. 训练配方 = base4b 的配方 B（梯度检查点 + bitsandbytes 0.51.0 AdamW8bit；其余与 F-rep4 的步体相同：float32 主权重、autocast bf16、8 句/步、lr 峰值 3e-05、warmup 30、梯度裁剪 1.0、种子 101）。只有一个阶段：训练句子 = metrix/specialist/exam_v1/data/train_rules.jsonl 的 84 句，每步 8 句，按种子固定的顺序循环取。没有阶段 2，没有回放。不看 Acq，不做停止规则。
3. 检查点步数写死：40、80、120（约 4、8、11 轮）。120 步后停止训练。

B. 一次运行的内容（60 分钟的钟从 run 起算；每段做完立刻提交推送）
1. 段 base：N（不训练）答 exam_v1 DEV 360 题的提示 (a)，字母打分与 base_select 相同（经 chat template、enable_thinking=false、无前缀）；结果应与 base_select 的 qwen3-4b (a) 逐题相同，不同则 BASE_MISMATCH（记录，不停）。
2. 段 rag：open_mode("rag") 用 e2b rag.py 的同一检索（k=4）对规则手册的 84 个小节检索，提示 = exam_v1 的提示 (c) 原文（它就是用同一检索生成的；运行时核对检索结果与 exam_v1 记录的 retrieval 字段相同，不同则 RAG_MISMATCH）；字母打分。
3. 段 train：按 A 条训练到 120 步；在第 40、80 步各停一次做「轻检查」：exam (a) 字母打分（360 题）+ D2'（E2B 固定题集），记录后继续训练。每步记录 loss。
4. 段 delta：120 步后求位模式差量（skel_delta，与 SKEL-2 相同），保存到仓库外；摘下 → state_sha256 等于 N；经 open_mode("module") 重新挂上 → 等于训练后；记录文件字节数与 sha256。磁盘须有 2 × 4,022,468,096 × 4 + 10^9 字节可用（脚本强制）。
5. 段 module：挂上状态下做「全检查」：exam (a) 字母打分；D1-diff（对 base4b 记录的参照 NLL 3.0678612525822118）；D2'；GSM8K 200；IFEval 150 loose。全部用 E2B 的评测代码与固定题集、种子。做完摘下，核对等于 N。
6. 时钟：55 分钟后不开新段；60 分钟硬停。段的顺序：base → rag → train（含 40/80 轻检查）→ delta → module。
7. 开始前核对：分支头；GPU 含 A100 与 80GB；4B revision；exam_v1 数据文件 sha256 与 README 一致；CUBLAS_WORKSPACE_CONFIG=:4096:8 已设且在任何 CUDA 操作之前完成确定性设置（见 F 条）。

C. 判读线（写进 README 第 11 节，运行日不得改；不写推荐）
1. 考题增益线：与 base (a) 比，单类 120 题差 ≥ 0.07、全部 360 题差 ≥ 0.04 为「有增益」；低于为「分不出」。按 40 / 80 / 120 步、按 module 与 rag 分别判。
2. 损伤线：沿用 E2B 噪声线——D1-diff 0.0555、D2' 0.03、GSM8K 0.05、IFEval loose 0.06；4B 的起点用 base4b 的 N 基线（D2' 0.68、GSM8K 0.93、IFEval loose 0.753）。某把尺子的下降超过其噪声线为「有损伤」。
3. 判定词（每个检查点一个）：MODULE_GAIN_NO_DAMAGE / MODULE_GAIN_WITH_DAMAGE（列出哪把尺子）/ MODULE_NO_GAIN；rag 一个：RAG_GAIN / RAG_NO_GAIN。40/80 步只有 D2' 一把尺子，判定词加后缀 _LIGHT。
4. 骨架机械项：摘下等于 N、重新挂上等于训练后，两项都成立 → DELTA_OK_4B，否则 DELTA_FAIL_4B。

D. 运行手册 RUN_ON_A100_3.md：机器同 base4b（A100 80GB PCIe，350 GB 盘）；第 1 节开机照 base4b 手册；第 5 节存 OWNER_RUN_APPROVAL_3.md；产出 results/3/（skel3_result.json、per-question 记录、每步 loss、命令输出）；命令不含占位符；不在机器上改代码。

E. 测试（CPU，假模型）：检查点步数与句子循环顺序；判定线的各分支；时钟与段顺序；exam 打分与 base_select 同一函数（直接 import，不复制）；smoke/3/ 用 E2B 的随机小模型跑通全流程（CPU、不下载任何东西）。

F. 确定性顺序的修正：metrix/base4b/run_base4b.py 把 set_determinism（含 CUBLAS_WORKSPACE_CONFIG 的设置）挪到任何 CUDA 操作之前，并补一个测试「在 gpu_record 之前已完成确定性设置」；run_skel3.py 从一开始就按这个顺序。单独一个提交，只改这一个已有文件与其测试。

G. 停点
完成后停下。最终回复写明：全部提交；配方与检查点的原文；判读线原文；RUN_ON_A100_3.md 原文；时间与磁盘的推算（标明是推算；4B 的差量文件约 16.1 GB）；smoke 的原始输出路径；测试数与结果；你认为定义含糊之处与所做的选择。发现某项无法按定义实现：停下报告，不自行改定义。
