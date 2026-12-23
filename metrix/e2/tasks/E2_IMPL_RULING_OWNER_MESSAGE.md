# METRIX-E2 实现的「解释裁决补丁」任务（Owner 消息原文）

- 收到时间：2026-12-06 20:50:21 JST（2026-12-06 11:50:21 UTC）
- 时间来源：Executor 收到消息后执行的第一条命令 `date -u +"%Y-%m-%dT%H:%M:%SZ"` 与 `TZ=Asia/Tokyo date +"%Y-%m-%dT%H:%M:%S%z"` 的输出（`2026-12-06T11:50:21Z` / `2026-12-06T20:50:21+0900`）
- 运行环境：Claude Code 远程云容器（主机名 `vm`），仅 CPU
- 消息中写明的批准：Owner 于 2026-12-06 批准（发出本消息即批准）
- 收到时分支 metrix-e2 的最新提交：91db9f30827092722d543c5d45c942f35b376f17（以 91db9f3 开头，符合）

以下为消息原文（逐字，未改动）：

---

读 CLAUDE.md、metrix/CLAUDE.md（含第 11 节）、metrix/e2/reports/IMPL_REPORT.md、metrix/e2/src/metrix_e2/interpretations.py、metrix/e2/reviews/tree-6675008bbb46/code-reviewer_r2.md、metrix/e2/RUNBOOK_A100_E2.md。

本消息是 METRIX-E2 实现的「解释裁决补丁」任务（一整段任务：只在写明的停点停下）。Owner 于 2026-12-06 批准（发出本消息即批准）。你是 Executor。分支 metrix-e2，最新提交应为 91db9f3 开头，不符就停下报告。全程只用 CPU：不下载或加载模型权重，不训练真实模型，不生成或读取任何 TEST。只做普通推送，不 force push，不推送标签，不经 PR。五个冻结文件与 metrix/e2/PROTOCOL_FROZEN 不得改动；不改 e1-pilot、e1-v1、e1-v1b、sandbox 下的已有文件与两个 agent 定义。

第一步：把本消息原文与收到它的时间（JST 与 UTC）存为 metrix/e2/tasks/E2_IMPL_RULING_OWNER_MESSAGE.md，作为证据提交先提交并推送。

Review Gate 的核对（2026-12-06）：八个提交在库；五个冻结文件的 sha256 与报告一致，冻结提交 5d9cd85 之后没有改动；374fff9 之后 metrix/e2/ 以外无改动；Review Gate 自己运行 pending() 得到 E2-I1 至 E2-I13；逐条读过 13 条解释的原文。

A. 裁决（写入 interpretations.py：状态、裁决时间 2026-12-06 JST、裁决者 Review Gate、出处为本消息的入库文件）
1. E2-I1、I2、I3、I5、I6、I8、I9、I10、I11、I12、I13：ACCEPTED，文字不改。
2. E2-I4：ACCEPTED，文字按代码改写：Z 的前瞻含 2 × t_reload（它的起点，以及为 (i) 重新载入阶段 1 的 checkpoint）。只改文字，不改代码。
3. E2-I7：取 (a)。某个领域保留的 D1 TEST 窗口 < 60 而停在 ST10 时，也写入、提交并推送 results/st10_record.json，内容只含：停止码与原因、每个领域的行数、保留数、排除数、被排除行的位置与原因；不含任何 TEST 文件及其哈希。停止文件与第 10–12 步实验记录中已有的同样内容保留。此后 refuse_if_st10_record 必须拒绝第二次生成（TEST 的来源行已被读过一次）。终止前核对把这种 st10 记录认作 ST10 提前结束的记录。解释文字改为这一读法，状态 ACCEPTED。理由：协议第 4.2 节点名了这个文件；「TEST 只生成一次」的防线应当覆盖这条路径。

B. 另一处必须改的代码（IMPL_REPORT 第 11 节第 8 项）
1. 写 TEST 标记之前，核对 TEST 评测将从选择冻结记录与各 run 记录中读取的全部内容都存在且可解析（含 NOT_REACHED 比较所需的 DEV 值、TEST 清单每个 checkpoint 的 state_sha256、匹配与主比较所需的字段）。缺任何一项：拒绝，exit ≠ 0，不写标记，不生成 TEST，写明缺的是哪一项。
2. 写标记之后的同一处读取保留；它不得再有「字段缺失 → BLOCKED」以外的新行为。
3. 测试 2 个：选择冻结记录缺少一个 NOT_REACHED 比较的 DEV 值时，在写标记之前被拒绝且没有写出任何文件；记录完整时照常通过。

C. 测试、冒烟与审查
1. E2-I7 (a) 的测试：某个领域保留 < 60 → ST10，st10 记录存在且只含上述字段；随后第二次调用 TEST 生成被拒绝。原有「< 60 → ST10」的场景测试同步更新。
2. 全部测试通过（原 38 个加新增），pyflakes exit = 0；冒烟从段 T 到段 8、TEST 拒绝路径、合成 TEST 重跑一遍，结论 PASS；原始输出入库。
3. pending() 的原始输出为 []。在已提交的代码上再运行 TEST 的两条命令：必须拒绝、exit ≠ 0、不写出任何东西；把拒绝的原因原文写进报告（不预设是哪一条原因）。
4. 工作提交（暂存树）送 code-reviewer 与 data-auditor 各最多 2 轮，范围：本消息 A、B、C 的改动。请 code-reviewer 回答并给出代码位置：(1) B 第 1 项的核对是否覆盖 TEST 评测在写标记之后读取的每一个字段；(2) < 60 的 st10 记录是否可能含有任何 TEST 内容或哈希；(3) TEST 路径相对补丁之前有没有任何放宽。data-auditor 用自己的脚本重做「正常结束」演练一次，并做一次「D1 TEST < 60 → ST10」的终止前核对演练。只修 BLOCKER 与实质性 MAJOR，其余登记。
5. RUNBOOK_A100_E2.md 同步：ST10（< 60）时 Owner 看到什么；Container disk 写 ≥ 350 GB；P0 中「裁决解释」一项改为已完成并写出处。RUNBOOK 不送审。
6. 提交数上限 5 个：证据 1、工作 1、文档 1、报告 1、修正 1。

D. 停点
停点 1：发现裁决与冻结协议矛盾、或第 2 轮之后仍有 BLOCKER：停下原样报告。
停点 2：完成，状态 IMPLEMENTATION_READY（解释已裁决）。最终回复写明：全部提交；pending() 原始输出；测试数量与结果；冒烟结论；两次演练各自的比对项数、不一致数、清单缺项数；TEST 两条命令的拒绝原因原文；审查结论与轮数；code-reviewer 对三个问题的回答摘要；五个冻结文件的 sha256（应与冻结时相同）；登记未修的条目数；正式运行应使用的提交 hash。
