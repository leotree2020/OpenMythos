# SKEL-2 停点的裁定与续做：Owner 消息原文

SANDBOX：不是证据

- 收到时间：2026-12-21 12:57:34 JST（2026-12-21 03:57:34 UTC）
- 时间来源：Executor 收到消息后执行的第一条命令中 `date -u` 与 `TZ=Asia/Tokyo date` 的输出（消息本身不带时间戳）。消息中写的裁定时间「2026-12-21 13:05 JST」晚于这个时钟读数约 7 分钟；两个时间都照录，未作调整
- 运行环境：Claude Code 远程云容器（Linux），仅 CPU
- 消息中写明的批准：Review Gate 于 2026-12-21 13:05 JST 核对了 d7617a2 的探针输出后裁定；Owner 发出本消息即批准
- 收到时分支 metrix-e2 的最新提交：d7617a2133874cbfc75a57170b8073a85c27cdf9（与消息相符）

以下为消息原文（逐字）：

----

读 metrix/skeleton/OWNER_MESSAGE_2.md、metrix/skeleton/skel2_reversibility_probe.py 与 metrix/skeleton/acceptance/2/reversibility_probe_stdout.txt。

本消息是 SKEL-2 停点的裁定与续做（SANDBOX；一整段任务，做完停下）。Review Gate 于 2026-12-21 13:05 JST 核对了 d7617a2 的探针输出后裁定；Owner 发出本消息即批准。你是 Executor。分支 metrix-e2，最新提交应为 d7617a2 开头，不符就停下报告。约束与 OWNER_MESSAGE_2.md 相同（只用 CPU；不加载权重；不碰 TEST；只在 metrix/skeleton/ 下写；不改 results/、acceptance/ 下已有文件；普通推送）。提交数上限放宽为 5 个（已用 2 个）。

第一步：把本消息原文与收到时间（JST 与 UTC）存为 metrix/skeleton/OWNER_MESSAGE_2_RULING.md，提交并推送。

裁定：
1. A2 的差量定义改为你的方案 1「位模式差量」：差量 = 训练后张量与 N 张量的 int32 位模式之差（按 named_parameters 逐张量，int32 环绕减法）；挂上 = 位模式原地加（环绕）；摘下 = 位模式原地减（环绕）。A2 的 (a)(b)(c)(d) 四条性质定义不变，须逐位成立；不需要 N 的副本。理由：这是唯一已实测四条全成立的做法，文件大小不变，且摘下不占内存；「文件不是可读的数值差」的代价接受，README 写明需要数值差时从 N 与训练后权重现算。
2. 你指出的两点一并采纳：(i) 共享权重（lm_head.weight 与词嵌入同一张量）：差量只按 named_parameters 做，加载与挂上时核对共享张量只处理一次，写测试；(ii) −0.0 的问题在位模式方案下不存在，测试中加一个含 −0.0 的张量确认 (c) 成立。
3. 其余按 OWNER_MESSAGE_2.md 原文执行：A1、A3、A4；B 的运行设计与判定（DELTA_OK / DELTA_FAIL / INVALID）、估算、磁盘；C 的测试、手册 RUN_ON_A100_2.md、README；D 的停点与报告内容。A3 中「文件格式与 LoRA 模块相同的外壳」保留，类型字段写 delta_bits。
4. 文件大小：int32 位模式差量按每值 4 字节约 6.9 GB；探针已证明小模型上可逆，真实模型上的可逆性由 B1 的 state_sha256 核对在 A100 上确认。

停点：完成后停下，最终回复的内容按 OWNER_MESSAGE_2.md 的 D 部分。发现某项无法按定义实现：停下报告，不自行改定义。
