# SKEL-1 A100 运行任务 Owner 消息原文

SANDBOX：不是证据

- 收到时间：2026-12-20 16:18:03 JST（2026-12-20 07:18:03 UTC）
- 时间来源：Executor 收到消息后执行的第一条命令中 `date -u` 与 `TZ=Asia/Tokyo date` 的输出（消息本身不带时间戳）
- 运行环境：租用 GPU 机器（Linux），主机名 f25993905993（Claude Code 主会话，tmux 会话 metrix）
- 消息中写明的批准：Owner 于 2026-12-20 批准（发出本消息即批准）

以下为消息原文（逐字）：

----

读 metrix/CLAUDE.md（含第 11、12 节）、metrix/skeleton/RUN_ON_A100.md、metrix/skeleton/OWNER_MESSAGE.md、metrix/skeleton/README.md。

本消息是 METRIX 下一阶段 SKEL-1（骨架：原模型不动的 LoRA 模块）在 A100 上的运行任务（SANDBOX；一整段任务，按手册做到停点）。这一步回答的问题：以模块形式做 DIRECT，记忆与四把尺子能否不劣于全参数版（SB16）。Owner 于 2026-12-20 批准（发出本消息即批准：手册第 7 节一次运行两个种子，GPU 不超过 60 分钟；若 MODULE-101 为 DONE 而 MODULE-202 为 CUT 或 NOT_RUN，Owner 同时批准按手册第 9 节单独补跑种子 202 一次（另一个 60 分钟）并合并；不做第三次）。你是这台租用机器上的 Executor。分支 metrix-e2，运行提交 cbbf67ec6bcf1b8c5a86d22c785bf23839fc4632。

规则：不在本机开发或调试代码，不改任何脚本、测试、手册；不生成、不读取任何 Metrix 的 TEST；只做普通推送，不 force push，不推送标签，不经 PR，不改写历史；git add 只加手册写明的明确路径；某一步的输出与手册写的预期不符：停下报告，不自行处理，不重跑。

Review Gate 对准备报告第 6 节的裁定（2026-12-20 16:20 JST）：第 1 至 10 条全部接受。第 7 节：补跑按上面的批准执行；模块文件在机器终止前不另存（这次只要数字；模块以后在正式机器上重训）。

1. 第一步：把本消息原文与收到时间（JST 与 UTC）存为 metrix/skeleton/OWNER_RUN_APPROVAL.md，只 git add 这一个路径，提交并推送（在任何 GPU 操作之前）。手册第 6 节的运行提交核对四项预期值：run_commit=cbbf67ec6bcf1b8c5a86d22c785bf23839fc4632、ancestor=0、other_paths=1、code_changed=0；git log 第一行不是运行提交不算不符。
2. 按手册第 2 至 8 节原文执行。
3. 第 8 节推送后看 skel_result.json 的单元状态：MODULE-101 为 DONE 且 MODULE-202 为 CUT 或 NOT_RUN：不等待 Owner，按第 9 节原文补跑种子 202 并合并、推送。其他情形（两个都 DONE；或 101 不是 DONE）：不做第 9 节，停下。
4. 运行期间与之后不删除、不移动 $WORK/skel、$WORK/skel202、$INPUTS、$VENV。
5. 停点：结果推送并复核之后停下。最终回复写明：全部提交的 hash；A1 在真实模型上的探针核对结果（两个种子）；skel_summary.md（或 merged/ 下的）第一行判定词与判定表原文；两个种子的停止步（阶段 1 / 阶段 2）与全部尺子数值，和 SB16 的 DIRECT 并排；MODES 单元中 base 与 rag 和 E2B 记录的核对结果；每次运行的 GPU 秒数、end_reason、CUT 或 NOT_RUN 的单元；test_guard_refused（应为空）；设备全名与主机名。不对判定词做解释或建议。
