# SB16 → SB17 → SB18 A100 运行任务 Owner 消息原文

SANDBOX：不是证据

- 收到时间：2026-12-19 15:44:23 JST（2026-12-19 06:44:23 UTC）
- 时间来源：Executor 收到消息后执行的第一条命令中 `date -u` 与 `TZ=Asia/Tokyo date` 的输出（消息本身不带时间戳）
- 运行环境：租用的 RunPod A100 机器（主机名 16ccc3ff47dc，GPU NVIDIA A100 80GB PCIe），Claude Code 在 tmux 会话 metrix 中运行
- 消息中写明的批准：Owner 于 2026-12-19 批准（发出本消息即批准：三次运行，各自 GPU 时间不超过 60 分钟）

以下为消息原文（逐字）：

----

读 metrix/CLAUDE.md（含第 11、12 节）、metrix/sandbox/sb18/RUN_ON_A100.md（整台机器的手册），以及 sb16/、sb17/、sb18/ 下的 OWNER_MESSAGE.md。

本消息是 METRIX-E3 主线实验在 A100 上的运行任务：同一台机器依次跑 SB16（直接学）、SB17（原句巩固）、SB18（改写后巩固）（SANDBOX；一整段任务，按手册做到停点）。这一步回答 E3 的问题：先进资料库、再巩固进模型，以及巩固时改写成多种说法，是否优于知识一到就直接改模型。Owner 于 2026-12-19 批准（发出本消息即批准：三次运行，各自 GPU 时间不超过 60 分钟）。你是这台租用机器上的 Executor。分支 metrix-e2。运行提交：SB16 与 SB17 为 618c4fd8c5ac3037f158a4475749a8fb244d9e80；SB18 为 852a518ba3dba365a0c7ae552bdc32ea42e51ec8。

规则：不在本机开发或调试代码，不改任何脚本、测试、手册；不生成、不读取任何 Metrix 的 TEST；只做普通推送，不 force push，不推送标签，不经 PR，不改写历史；git add 只加手册写明的明确路径；某一步的输出与手册写的预期不符：停下报告，不自行处理，不重跑。只用 metrix/sandbox/sb18/RUN_ON_A100.md；不要照 sb16、sb17 各自手册里的运行提交核对命令粘贴（会得到 other_paths=0）。

Review Gate 对 SB18 准备报告第 8 节的裁定（2026-12-19 13:30 JST）：第 1 至 11 条全部接受。第 1 条（与 DEV 问法接近的改写句可以通过过滤）照原样运行，摘要中按模板分列的准确率须与 dev_3gram_overlap 诊断并列给出。第 6 条（对照 DIRECT 的步数比单位不同）只影响第二行，不影响判定词。

1. 第一步：把本消息原文与收到时间（JST 与 UTC）存为 metrix/sandbox/sb18/OWNER_RUN_APPROVAL.md，只 git add 这一个路径，提交并推送（在任何 GPU 操作之前）。
2. 按 metrix/sandbox/sb18/RUN_ON_A100.md 第 2 至 14 节原文执行。运行提交核对的预期值以手册第 6、9、12 节为准；git log 第一行不是运行提交不算不符。
3. 某次运行的退出码不是 0：做完该次的提交后停下报告。某个种子为 CUT、NOT_RUN 或 REPLAY_MISMATCH 时，后面的运行照常做。
4. 三次运行之间与之后不删除、不移动 $WORK 下任何目录、$INPUTS、$VENV。
5. 停点：SB18 的结果推送并复核之后停下。最终回复写明：全部提交的 hash；SB16 两个种子的重放核对结果；sb17_summary.md 与 sb18_summary.md 各自的前两行（判定词）与判定表原文；三种做法两个种子的停止步与全部尺子数值；SB18 改写材料的保留句数分布与各过滤规则的剔除数；按 DEV 模板分列的准确率（三种做法）与 dev_3gram_overlap；三次运行各自的 GPU 秒数、end_reason、CUT 或 NOT_RUN 的单元；test_guard_refused（应为空）；设备全名与主机名。不对判定词做解释或建议。
