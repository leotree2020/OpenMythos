# SB6 / SB7 在 A100 上运行的 Owner 批准消息原文（RUN APPROVAL）

SANDBOX：不是证据

- 收到时间：2026-12-11 12:18:44 JST（2026-12-11 03:18:44 UTC）
- 时间来源：Executor 收到消息后执行的第一条命令 `TZ=Asia/Tokyo date` 与 `date -u` 的输出
- 运行环境：租用的 A100 机器（主机名 `d968d6fd8575`，GPU `NVIDIA A100 80GB PCIe`），Claude Code 在 tmux 中运行
- 收到时 `git log --oneline -1`：`bf3ff1f6 metrix: SB6 / SB7 patch: verdict D2, SB6's materials file, stage-1 model files (SANDBOX)`（`git rev-parse HEAD` = bf3ff1f68e745407ec6b45cd5d1d60da6b1ce011）

以下为消息原文（逐字，未改动）：

读 metrix/CLAUDE.md（含第 11、12 节）、metrix/sandbox/sb6/RUN_ON_A100.md、metrix/sandbox/sb7/RUN_ON_A100.md、两个目录下的 OWNER_MESSAGE.md 与 OWNER_MESSAGE_PATCH.md。

本消息是 METRIX-E3 探索实验 SB6 与 SB7 在 A100 上的运行任务（SANDBOX；一整段任务，按手册做到停点）。Owner 于 2026-12-10 批准（发出本消息即批准：在本机上先跑 SB6、再跑 SB7，各自 GPU 时间 ≤ 60 分钟）。你是这台租用机器上的 Executor。分支 metrix-e2，运行所用的提交为 bf3ff1f68e745407ec6b45cd5d1d60da6b1ce011：`git log --oneline -1` 的第一行应以 bf3ff1f 开头，不符就停下报告。

规则：不在本机开发或调试代码，不改任何脚本、测试、手册；不生成、不读取任何 Metrix 的 TEST；只做普通推送，不 force push，不推送标签，不经 PR，不改写历史；`git add` 只加手册写明的明确路径；某一步的输出与手册写的预期不符：停下报告，不自行处理，不重跑。

1. 第一步：把本消息原文与收到时间（JST 与 UTC）存为 metrix/sandbox/sb6/OWNER_RUN_APPROVAL.md，只 `git add` 这一个路径，提交并推送（在任何 GPU 操作之前）。因为多了这个提交，手册中两处核对的预期相应后移一行，这不算不符：SB6 手册第 6 节的 `git log --oneline -3` 第一行是这个批准提交、第二行以 bf3ff1f 开头；SB7 手册第 1 节的 `git log --oneline -3` 第一行是 SB6 结果提交、第二行是这个批准提交、第三行以 bf3ff1f 开头。
2. 按 metrix/sandbox/sb6/RUN_ON_A100.md 第 2 至 8 节原文执行（环境、依赖、设备、下载、核对、SB6 运行、提交与推送、复核）。
3. SB6 的 `sb6_run.txt` 倒数第二行为 `exit=0` 且 SB6 结果已推送：不等待 Owner，直接按 metrix/sandbox/sb7/RUN_ON_A100.md 第 1 至 3 节原文执行（核对、SB7 运行、提交与推送、复核）。某个种子在 SB6 中为 CUT 或 NOT_RUN 时也照常做 SB7（判定脚本会给出相应的判定词）。SB6 的退出码不是 0：做完 SB6 手册第 8 节的提交后停下报告，不做 SB7。
4. SB6 结束后不删除、不移动 `$WORK/sb6`。
5. 停点：SB7 的结果推送并复核之后停下。最终回复写明：三个提交的 hash（批准、SB6 结果、SB7 结果）；sb7_summary.md 的第一行（判定词）与判定表原文；SB6 与 SB7 各自的 GPU 秒数、`end_reason`、CUT / NOT_RUN 的单元；材料与阶段 1 模型各自的来源（SB6 的文件，或重新生成 / 重放）；`test_guard_refused`（应为空）；设备全名与主机名。不对判定词做解释或建议。
