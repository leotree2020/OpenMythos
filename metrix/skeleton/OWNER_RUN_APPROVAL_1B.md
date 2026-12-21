# SKEL-1b A100 运行任务 Owner 消息原文

SANDBOX：不是证据

- 收到时间：2026-12-21 10:06:24 JST（2026-12-21 01:06:24 UTC）
- 时间来源：Executor 收到消息后执行的第一条命令中 `date` 与 `TZ=Asia/Tokyo date` 的输出（消息本身不带时间戳）
- 运行环境：租用 GPU 机器（Linux），主机名 1064f0770ec8（Claude Code 主会话，tmux 会话 metrix）
- 消息中写明的批准：Owner 于 2026-12-20 批准（发出本消息即批准）

以下为消息原文（逐字）：

----

读 metrix/CLAUDE.md（含第 11、12 节）、metrix/skeleton/RUN_ON_A100_1B.md、metrix/skeleton/OWNER_MESSAGE_1B.md、metrix/skeleton/README.md。

本消息是 SKEL-1b（LoRA 模块版 DIRECT，学习率改为 F 的 3 倍）在 A100 上的运行任务（SANDBOX；一整段任务，按手册做到停点）。这一步回答的问题：SKEL-1 的模块损伤明显重于全参数版，是否来自学习率过大。Owner 于 2026-12-20 批准（发出本消息即批准：手册第 7 节种子 101、第 9 节种子 202 各一次运行，各自 GPU 不超过 60 分钟；不补跑）。你是这台租用机器上的 Executor。分支 metrix-e2，运行提交 e2df147a3af97628a5d18cfb577008477dde316d。

规则：不在本机开发或调试代码，不改任何脚本、测试、手册；不生成、不读取任何 Metrix 的 TEST；只做普通推送，不 force push，不推送标签，不经 PR，不改写历史；git add 只加手册写明的明确路径；某一步的输出与手册写的预期不符：停下报告，不自行处理，不重跑。

Review Gate 对准备报告「我做的选择」的裁定（2026-12-20 19:40 JST）：第 1 至 7 条全部接受。估算中的「每 2 步检查一次」建议不采用：E2B 的冻结停止规则不改，SLOW_MAX 情形下某个种子被截断就按缺失处理。模块文件不另存。

1. 第一步：把本消息原文与收到时间（JST 与 UTC）存为 metrix/skeleton/OWNER_RUN_APPROVAL_1B.md，只 git add 这一个路径，提交并推送（在任何 GPU 操作之前）。手册第 6 节的运行提交核对四项预期值：run_commit=e2df147a3af97628a5d18cfb577008477dde316d、ancestor=0、other_paths=1、code_changed=0；git log 第一行不是运行提交不算不符。
2. 按手册第 2 至 8 节原文执行（种子 101 并提交推送）。MODULE-101 不是 DONE：按手册停下报告，不跑 202。
3. 种子 101 为 DONE：不等待 Owner，按手册第 9 至 11 节原文执行（种子 202、提交、合并、并排表、复核、提交）。202 为 CUT 时照常合并并提交（判定会是 INVALID），不补跑。
4. 运行期间与之后不删除、不移动 $WORK/skel1b、$INPUTS、$VENV。
5. 停点：合并结果推送并复核之后停下。最终回复写明：全部提交的 hash；A1 在真实模型上的探针核对结果（两个种子）；results/1b/merged/skel_summary.md 第一行判定词与判定表原文；三行并排表原文（DIRECT、SKEL-1、SKEL-1b）；两个种子的停止步；MODES 单元的核对结果；每次运行的 GPU 秒数、end_reason、CUT 或 NOT_RUN 的单元；test_guard_refused（应为空）；设备全名与主机名。不对判定词做解释或建议。
----
