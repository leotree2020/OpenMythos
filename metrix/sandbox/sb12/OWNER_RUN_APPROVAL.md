# SB12 / SB13 / SB14 在 A100 上的运行批准：Owner 消息原文（OWNER_RUN_APPROVAL.md）

SANDBOX：不是证据

- 收到时间：2026-12-13 02:56:34 JST（2026-12-12 17:56:34 UTC）
- 时间来源：Executor 收到消息后执行的第一条命令中 `date -u` 与 `TZ=Asia/Tokyo date` 的输出
- 运行环境：租用的 A100 机器（主机名 `0af2cde9224a`，`nvidia-smi`：NVIDIA A100 80GB PCIe）
- 消息中写明的批准：Owner 于 2026-12-13 批准（发出本消息即批准：在本机上依次跑 SB12、SB13、SB14，各自 GPU 时间 ≤ 60 分钟）

以下为消息原文（逐字，未改动）：

---

读 metrix/CLAUDE.md（含第 11、12 节）、metrix/sandbox/sb12/RUN_ON_A100.md、sb13/RUN_ON_A100.md、sb14/RUN_ON_A100.md、三个目录下的 OWNER_MESSAGE.md 与 OWNER_MESSAGE_PATCH.md。

本消息是 METRIX-E3 探索实验 SB12、SB13、SB14 在 A100 上的运行任务（SANDBOX；一整段任务，按手册做到停点）。Owner 于 2026-12-13 批准（发出本消息即批准：在本机上依次跑 SB12、SB13、SB14，各自 GPU 时间 ≤ 60 分钟）。你是这台租用机器上的 Executor。分支 metrix-e2，运行所用的代码提交为 d27482079df01989ee89139b01de42b803130ea3。

规则：不在本机开发或调试代码，不改任何脚本、测试、手册；不生成、不读取任何 Metrix 的 TEST；只做普通推送，不 force push，不推送标签，不经 PR，不改写历史；`git add` 只加手册写明的明确路径；某一步的输出与手册写的预期不符：停下报告，不自行处理，不重跑。

1. 第一步：把本消息原文与收到时间（JST 与 UTC）存为 metrix/sandbox/sb12/OWNER_RUN_APPROVAL.md，只 `git add` 这一个路径，提交并推送（在任何 GPU 操作之前）。手册「开始前的核对」按内容核对运行提交，预期为 `run_commit=d27482079df01989ee89139b01de42b803130ea3`、`ancestor=0`、`other_paths=1`、`code_changed=0`；`git log` 第一行是本批准提交或其后的结果提交，这不算不符。
2. 按 metrix/sandbox/sb12/RUN_ON_A100.md 第 2 至 8 节原文执行，然后按第 9 节看结果文件第一行：选中 H1 至 H7 之一：不等待 Owner，接着按 sb13/RUN_ON_A100.md 全文执行；NO_CONFIG：按第 9.2 节收尾后停下；INCOMPLETE：停下报告。
3. SB13 的 `sb13_run.txt` 倒数第二行为 `exit=0` 且结果已推送：不等待 Owner，接着按 sb14/RUN_ON_A100.md 全文执行。某个种子为 CUT 或 NOT_RUN 时也照常做 SB14。SB13 的退出码不是 0：做完其提交后停下报告。
4. 各运行之间不删除、不移动 `$WORK` 下的任何目录。
5. 停点：SB14 的结果推送并复核之后（或第 2 项的 NO_CONFIG 收尾之后）停下。最终回复写明：全部提交的 hash；SB12 的选择结果与七个配置各自的到达步数、终点 Acq1、D1-diff、行范数与残差流范数之比；sb14_summary.md 的第一行（判定词）与判定表原文；三个运行各自的 GPU 秒数、`end_reason`、CUT / NOT_RUN 的单元；N 的 state_sha256 在训练后是否不变；`test_guard_refused`（应为空）；设备全名与主机名。不对判定词做解释或建议。
