# SB4 / SB5 Owner 消息原文

SANDBOX：不是证据

- 收到时间：2026-12-09 11:37:08 JST（2026-12-09 02:37:08 UTC）
- 时间来源：Executor 收到消息后执行的第一条命令 `date -u` 与 `TZ=Asia/Tokyo date` 的输出
- 运行环境：Claude Code 远程云容器（主机名 `vm`），仅 CPU
- 消息中写明的批准：Owner 于 2026-12-09 批准（原话：「继续」；发出本消息即批准）
- 本文件在 metrix/sandbox/sb4/OWNER_MESSAGE.md 与 metrix/sandbox/sb5/OWNER_MESSAGE.md 各存一份，内容相同

以下为消息原文（逐字，未改动）：

---

读 CLAUDE.md、metrix/CLAUDE.md（含第 11、12 节）、metrix/sandbox/sb3/ 下全部文件（脚本、测试、RUN_ON_A100.md、results/sb3_summary.md 与 sb3_result.json 中 R-TQ-s1 与 M-KL-s1 前 12 步的 qa 记录）、metrix/e2b/src/metrix_e2b/evaluate.py（chat_prompt、ENABLE_THINKING、d2_context、score_d2、next_token_logprobs、greedy_generate）、metrix/e2b/DAMAGE_MANIFEST.json、metrix/e2b/results/runs/ 下 F-stage1-101、A-stage1-101 的记录。

本消息是 METRIX-E3 的探索实验 SB4 与 SB5 的准备任务（SANDBOX；一整段任务，做完停下）。Owner 于 2026-12-09 批准（原话：「继续」；发出本消息即批准）。你是 Executor。分支 metrix-e2，最新提交应为 85c4cab 开头，不符就停下报告。本任务只用 CPU：不下载或加载模型权重，不训练真实模型，不生成或读取任何 Metrix 的 TEST（不打开 E2B 的 TEST 文件、results/test_details/ 与 test_evaluation_result.json）。只做普通推送，不 force push，不推送标签，不经 PR。只在 metrix/sandbox/sb4/ 与 metrix/sandbox/sb5/ 下写；其余一律不改。SANDBOX 不送审。

第一步：把本消息原文与收到它的时间（JST 与 UTC）存为 metrix/sandbox/sb4/OWNER_MESSAGE.md 与 metrix/sandbox/sb5/OWNER_MESSAGE.md（内容相同），提交并推送。

背景（Review Gate 2026-12-09 从仓库读出）：SB3 中 R-TQ 在第 1 步（参数等于 N）记录的 letter_ce 为 19.6、18.1、18.5、16.3，第 2 步为 13.0、20.8、18.6、16.4。R-TQ 的字母 token 与位置和 D2 打分相同（sb3_data.qa_sequences 用 evaluate.d2_context 与 d2_letter_ids）。也就是说，N 在 D2 的打分位置上给正确字母 token 的概率约为 e^-18：D2 是在概率极低的四个 token 之间比大小。这可以解释 SB3 中加入问答项的两种配方 D2 都变差（M-KL 的 KL 按 p_base 加权，四个字母几乎没有权重；R-TQ 要把 e^-18 拉到常规水平，头几步梯度范数约 1,100）。由此，E1-V1B 与 E2B 中「A 在 D2 上更差」可能是 D2 这个量对训练方式敏感，而不是问答能力受损。另：SB3 中只掺普通文本、照常训练的 R-T 在阶段 1 上 D1 与 D2 都没有损伤（步数 90 对 F 的 65），但它的阶段 2 没有运行。Owner 另于 2026-12-09 00:22 同意增加两种损伤测量：数学（GSM8K 子集）与听指令（IFEval），先以 SANDBOX 在 N 上摸底。以上都只是 SANDBOX 的观察，不是证据。

A. SB4：尺子（一次运行，GPU ≤ 60 分钟；种子 101；E2 数据的批 1）
1. D2 的诊断（N，D2 DEV 的 700 条）：打分位置上四个字母 token 的概率之和（逐条；中位数、第 10 与第 90 百分位）；该位置概率最高的 token（解码后的字符串）在 700 条中的频数前 10 名；N 的 acc_d2 与已有记录相等（复现核对）。
2. 候选的选择题打分方式（N，D2 DEV 的前 200 条）：F1 现行方式；另由你提出 2 至 3 种，使模型在打分位置自然输出字母（例如关闭 thinking 的聊天模板加同样的前缀；在用户提示中加一句只用一个字母作答的说明；不用聊天模板的「Question … Answer:」续写式）。每种给出：提示的完整构造方法与一条示例的解码文本（用 CPU 上的 tokenizer 生成，写进最终回复供 Review Gate 核对）；N 的字母概率之和的中位数、N 的准确率、每条耗时。选定规则（写死在脚本里）：字母概率之和的中位数 ≥ 0.5 的方式中，N 的准确率最高者为 D2'；并列取序号小的；没有一种 ≥ 0.5 则不设 D2'，如实报告。之后对 700 条用 D2' 打分。
3. 数学（GSM8K）：只用 GSM8K 的 train 划分（不碰它的 test 划分，留给以后的正式协议），按固定种子取 200 条；聊天模板、关闭 thinking、贪心生成；提示与答案抽取规则写明（取最后一个数，规范化后与标准答案比较）；记录准确率、按条 bootstrap 的 95% 区间、每条的生成 token 数、总耗时。来源的 revision 与文件 sha256 写死。
4. 听指令（IFEval）：来源 google/IFEval（revision 与 sha256 写死），按固定种子取 150 条；判定用其官方的检查代码（依赖另列一个锁定版本与哈希的 requirements 文件，装在同一 venv 中；若官方检查代码无法在不联网下载额外资源的条件下运行，列出需要的资源与替代办法，停下报告）；关闭 thinking、贪心生成、max_new_tokens 512；记录 strict 与 loose 的准确率及区间、总耗时。写明：SB4 用到的 IFEval 条目以后只能划入 DEV。
5. 三个模型的对照：F、A、R-T 各从 N 训练批 1（种子 101，数据流与 E2B / SB3 相同），不做学习量检查，直接训练到已知的步数（F 65、A 52、R-T 90；出处：E2B 的两个记录与 SB3 的结果）。每个模型与 N 都做：E2B 的完整 DEV 评测（Acq1、D1、D2）、第 1 项的字母概率之和、D2'（若已选定）、GSM8K 200 条、IFEval 150 条。复现核对：F 与 A 的 Acq1、D1、D2 应等于 E2B 记录（不等则在结果中标出差值，不停止）；R-T 与 SB3 的 R-T-s1 比较。
6. 运行顺序：第 1、2 项 → N 的第 3、4 项 → F → A → R-T；每个模型结束立即写盘。55 分钟不再开始新的模型，60 分钟硬停。
7. 输出 sb4_result.json 与 sb4_summary.md：一张表，行是 N、F、A、R-T，列是 Acq1、D1-diff、D2（现行）、字母概率之和的中位数、D2'、GSM8K、IFEval strict / loose、各项相对 N 的差与区间；各评测的耗时。

B. SB5：R-T 的保持与第二个种子（一次运行，GPU ≤ 60 分钟）
1. 配方 R-T 与 SB3 相同（F 的配置；每步 8 句事实 + 4 段普通文本，交叉熵，加权 1.0）。学习量检查与停止用 E2B 冻结的规则。
2. 运行顺序（时间不够时后面的记为 NOT_RUN）：(1) R-T 阶段 1 种子 101：不做检查，训练到第 90 步，内存快照；(2) R-T 阶段 2 种子 101（顺序学批 2，不复习批 1）；(3) R-T 阶段 1 种子 202（带检查）；(4) R-T 阶段 2 种子 202；(5) R-T + 复习，阶段 2，种子 101，从 (1) 的快照出发：每步 4 句批 2 + 4 句批 1（取法与 E2B 的 F-rep4 相同）+ 4 段普通文本。
3. 每个带检查的运行在停止处做 E2B 的完整 DEV 评测；若 metrix/sandbox/sb4/results/sb4_result.json 存在且选定了 D2'，另用 D2' 打分。
4. 输出 sb5_result.json 与 sb5_summary.md：与 E2B 基准并排（F-seq、F-rep4、A-seq 的种子 101 与 202，DEV）：批 1 的保持、Acq2、D1、D2、D2'、步数。

C. 共同要求
1. 估算（第 12 节第 1、3、6 条）：SB4、SB5 各自分项列出预计 GPU 分钟，每项注明实测（出处）或推算；生成类评测的耗时没有实测，写明推算依据；预计跑不完的部分如实列出，并给出把题量降到多少可以跑完的建议（不自行改题量）。
2. CPU 测试与冒烟：不打开任何 Metrix TEST 文件；GSM8K 只读 train 划分；IFEval 的检查代码在 CPU 上对若干人造输出给出预期判定；答案抽取规则的单元测试；D2' 的选定规则；两个运行的计时停止。
3. 两份 RUN_ON_A100.md：同一台机器先跑 SB4 再跑 SB5 的全部命令原文，不含占位符（git 身份写 user.name "leotree2020"、user.email "useki303@gmail.com"）；新增的非 TEST 输入逐个列出并固定哈希；两次运行各自提交结果。
4. 提交数上限 4 个：Owner 消息 1、SB4 1、SB5 1、修正 1。

D. 停点
完成后停下。最终回复写明：全部提交；第 A2 项各候选方式的构造方法与示例解码文本；GSM8K 与 IFEval 的提示、抽取与判定规则；两个运行的分项估算与预计跑不完的部分；测试与冒烟结论；你认为定义含糊或结果可能难以解释之处；RUN_ON_A100.md 中 Owner 要粘贴的全部命令原文；正式运行应使用的提交 hash。发现某项无法按定义实现：停下报告，不自行改定义。

---

## 第二条消息：对停止点 A4 的答复（Owner）

- 收到时间：2026-12-09 11:44:31 JST（2026-12-09 02:44:31 UTC）
- 时间来源：Executor 收到消息后执行的第一条命令 `date -u` 与 `TZ=Asia/Tokyo date` 的输出
- 背景：Executor 按 A 部分第 4 项在提交 d15ea5c 之后停下报告：IFEval 官方检查代码（google-research/google-research cd1487a47bbe6d08ab025cd7a522ca3da0c79a58 的 instruction_following_eval/）的 `length_constraints:number_sentences` 与 `change_case:capital_word_frequency` 需要 NLTK 的 punkt 数据（不联网下载则 LookupError）；列出三种办法（1：按固定 commit 与 sha256 下载 nltk_data 的 punkt_tab，官方代码不改；2：nltk ≤ 3.8.1 加 pickle 格式的 punkt；3：抽样时排除这两类指令），并提出 langdetect 未设种子与 GSM8K 的 max_new_tokens 未规定两点。

以下为消息原文（逐字，未改动）：

---

采用办法 1，langdetect 设种子，GSM8K 用 512，继续
