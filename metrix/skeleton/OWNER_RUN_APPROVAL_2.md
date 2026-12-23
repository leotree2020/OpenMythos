# SKEL-2 A100 运行任务 Owner 消息原文

SANDBOX：不是证据

- 收到时间：2026-12-21 14:20:37 JST（2026-12-21 05:20:37 UTC）
- 时间来源：Executor 收到消息后执行的第一条命令中 `date -u` 与 `TZ=Asia/Tokyo date` 的输出（消息本身不带时间戳）
- 运行环境：租用 GPU 机器（Linux），主机名 863bea7688ed（Claude Code 主会话）
- 消息中写明的批准：Owner 于 2026-12-21 批准（发出本消息即批准：手册第 7 节一次运行，GPU 不超过 60 分钟；不补跑）

以下为消息原文（逐字）：

----

读 metrix/CLAUDE.md（含第 11、12 节）、metrix/skeleton/RUN_ON_A100_2.md、metrix/skeleton/OWNER_MESSAGE_2.md、metrix/skeleton/OWNER_MESSAGE_2_RULING.md、metrix/skeleton/README.md 第 10 节。

本消息是 SKEL-2（全参数位模式差量模块）在 A100 上的运行任务（SANDBOX；一整段任务，按手册做到停点）。这一步回答的问题：把 SB16 的 DIRECT 训练出的权重与原模型的差做成可挂上、摘下的文件，在真实模型上是否逐位可逆，且挂上后的行为与训练后的模型相同。Owner 于 2026-12-21 批准（发出本消息即批准：手册第 7 节一次运行，GPU 不超过 60 分钟；不补跑）。你是这台租用机器上的 Executor。分支 metrix-e2，运行提交 73808c22cfca3f354c615f35c1a347b126fbd0c5。

规则：不在本机开发或调试代码，不改任何脚本、测试、手册；不生成、不读取任何 Metrix 的 TEST；只做普通推送，不 force push，不推送标签，不经 PR，不改写历史；git add 只加手册写明的明确路径；某一步的输出与手册写的预期不符：停下报告，不自行处理，不重跑。

Review Gate 对准备报告第 6 节的裁定（2026-12-21 14:15 JST）：第 1 至 8 条全部接受。test_skel.py 的两项因仓库状态而失败的旧测试本次不修，留待下一轮准备任务。差量文件在机器终止前不另存（这次只验证机制；正式机器上重训）。

1. 第一步：把本消息原文与收到时间（JST 与 UTC）存为 metrix/skeleton/OWNER_RUN_APPROVAL_2.md，只 git add 这一个路径，提交并推送（在任何 GPU 操作之前）。手册第 6 节的运行提交核对四项预期值：run_commit=73808c22cfca3f354c615f35c1a347b126fbd0c5、ancestor=0、other_paths=1、code_changed=0；git log 第一行不是运行提交不算不符。
2. 按手册第 2 至 8 节原文执行。
3. 运行期间与之后不删除、不移动 $WORK/skel2、$INPUTS、$VENV。
4. 停点：结果推送并复核之后停下。最终回复写明：全部提交的 hash；results/2/skel2_summary.md 第一行判定词与判定表原文（两个种子各八项的成立 / 不成立）；两个种子的重放核对（与 SB16 逐事实）、摘下后 N 的哈希、重新加载挂上后的哈希、挂上后 DEV 评测与 SB16 的逐事实核对；差量文件的字节数与 sha256；求差、保存、读回、挂摘各自的秒数；MODES 单元的核对结果；GPU 总秒数、end_reason、CUT 或 NOT_RUN 的单元；test_guard_refused（应为空）；设备全名与主机名。不对判定词做解释或建议。
----
