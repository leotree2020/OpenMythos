# SB6 / SB7 Owner 修正消息原文（PATCH）

SANDBOX：不是证据

- 收到时间：2026-12-10 18:33:16 JST（2026-12-10 09:33:16 UTC）
- 时间来源：Executor 收到消息后执行的第一条命令 `date -u` 与 `TZ=Asia/Tokyo date` 的输出
- 运行环境：Claude Code 远程云容器（主机名 `vm`），仅 CPU
- 消息中写明的批准：Review Gate 于 2026-12-10 18:45 JST 核对 b115f78 之后裁定；Owner 发出本消息即批准。（消息中写的裁定时间 18:45 JST 晚于上面的收到时间 18:33 JST；照录，未改。）
- 原 OWNER_MESSAGE.md 不改；本文件在 metrix/sandbox/sb6/OWNER_MESSAGE_PATCH.md 与 metrix/sandbox/sb7/OWNER_MESSAGE_PATCH.md 各存一份，内容相同

以下为消息原文（逐字，未改动）：

读 metrix/CLAUDE.md（含第 11、12 节）、metrix/sandbox/sb6/ 与 metrix/sandbox/sb7/ 下的 OWNER_MESSAGE.md、全部脚本、测试与两份 RUN_ON_A100.md。

本消息是 SB6 / SB7 准备任务的修正（SANDBOX；一整段任务，做完停下）。Review Gate 于 2026-12-10 18:45 JST 核对了 b115f78 之后裁定；Owner 发出本消息即批准。你是 Executor。分支 metrix-e2，最新提交应为 b115f78 开头，不符就停下报告。只用 CPU；不下载或加载模型权重；不生成或读取任何 TEST。只做普通推送，不 force push，不推送标签，不经 PR。只在 metrix/sandbox/sb6/ 与 metrix/sandbox/sb7/ 下写。全部改动放在 1 个提交里（已用 3 个，上限 4 个）。

第一步：把本消息原文与收到时间（JST 与 UTC）存为 metrix/sandbox/sb6/OWNER_MESSAGE_PATCH.md 与 metrix/sandbox/sb7/OWNER_MESSAGE_PATCH.md，与下面的改动放在同一个提交里。原 OWNER_MESSAGE.md 不改。

裁定（对你最终报告第 7 节各条）：第 3、4、5、7、8、9、10 条接受，不改。第 6 条改，见 1。第 1 条的两个风险用 2、3 消除。第 2 条（最晚情形）不改上限：两阶段都到上限时判定由「未学到 0.80」决定，不依赖被截断的部分。

1. 判定规则 D 第 2 项的「阶段 1 为 REACHED」改为「阶段 1 的结果为 REACHED 或 COARSE_JUMP」。理由：该项的含义是批 1 学到 0.80；COARSE_JUMP 是在粗检时已 ≥ 0.80，属于学到。E2B 把 COARSE_JUMP 记为未到达是为了各 arm 训练量可比，本探索没有这种比较。NEVER 仍为不满足。SB7 对 COARSE_JUMP 的种子照常做阶段 2（起点为该粗检步的模型）。验收：判定脚本的人造数值测试增加「一个种子 COARSE_JUMP、其余全部满足 → DIET_PASS」与「一个种子 NEVER → DIET_FAIL」两例；摘要判定表的该行文字同步改。

2. 复习材料：SB7 不再默认重新生成。SB6 写在工作目录的材料文件存在时，SB7 直接读取它，并核对其 sha256 等于 sb6_result.json 中的记录（不等：停止，INVALID）；只有该文件不存在时才按现行办法重新生成并核对。验收：测试覆盖三种情形（文件在且相等、文件在但不等、文件不在走重新生成）；结果文件记录用的是哪一种。

3. 阶段 1 终点模型：SB6 在每个种子的阶段 1 停止处，把模型权重存到仓库之外的工作目录，并把文件的 sha256、state_sha256、字节数写入 sb6_result.json 的 for_sb7。SB7 对每个种子：权重文件存在时直接加载，核对文件 sha256 与加载后的 state_sha256 都等于 SB6 的记录（不等：该种子停止，记为缺失），然后对两批各打一次分并核对等于 SB6 的终点检查，再做阶段 2；权重文件不存在时才按现行办法重放。前提：阶段 2 用新建的优化器与调度、不继承阶段 1 的优化器状态（与 E2B 的阶段衔接相同）；你核对代码，若阶段 2 依赖阶段 1 的优化器状态，停下报告，不自行处理。验收：测试证明「加载存盘权重后做阶段 2」与「重放后做阶段 2」逐步相同（state_sha256、损失）；存盘耗时与磁盘占用写进估算（推算，写明依据）；SB6 的 60 分钟规则把存盘计入。

4. 同步：两份 RUN_ON_A100.md、估算脚本与其输出、冒烟（6 个全部重跑）、strace 检查、两份测试全部在最终文件上重跑；SB6 与 SB7 的「代码须相同」核对照旧。手册中写明：SB6 结束后不得删除或移动工作目录。

5. 停点：完成后停下。最终回复写明：提交 hash；1、2、3 各自的验收结果；更新后的两个运行的分项估算（预期、慢、最晚）；阶段 2 优化器的核对结论与代码位置；测试与冒烟结论；正式运行应使用的提交 hash。发现某项无法按定义实现：停下报告，不自行改定义。
