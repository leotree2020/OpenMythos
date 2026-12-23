# SB9 / SB10 / SB11 运行批准（Owner 消息原文）

SANDBOX：不是证据

- 收到时间：2026-12-12 23:40:22 JST（2026-12-12 14:40:22 UTC）
- 时间来源：Executor 收到消息后执行的第一条命令 `date -u` 与 `TZ=Asia/Tokyo date` 的输出
- 运行环境：租用机器，主机名 `40668d36d329`
- 消息中写明的批准：Owner 于 2026-12-11 批准（发出本消息即批准：在本机上依次跑 SB9、SB10、SB11，各自 GPU 时间 ≤ 60 分钟）

以下为消息原文（逐字，未改动）：

---

读 metrix/CLAUDE.md（含第 11、12 节）、metrix/sandbox/sb9/RUN_ON_A100.md、sb10/RUN_ON_A100.md、sb11/RUN_ON_A100.md、三个目录下的 OWNER_MESSAGE.md。

本消息是 METRIX-E3 探索实验 SB9、SB10、SB11 在 A100 上的运行任务（SANDBOX；一整段任务，按手册做到停点）。Owner 于 2026-12-11 批准（发出本消息即批准：在本机上依次跑 SB9、SB10、SB11，各自 GPU 时间 ≤ 60 分钟）。你是这台租用机器上的 Executor。分支 metrix-e2，运行所用的代码提交为 044e5060517bd45a3dc06afbd4c1ca09980197d8。

规则：不在本机开发或调试代码，不改任何脚本、测试、手册；不生成、不读取任何 Metrix 的 TEST；只做普通推送，不 force push，不推送标签，不经 PR，不改写历史；`git add` 只加手册写明的明确路径；某一步的输出与手册写的预期不符：停下报告，不自行处理，不重跑。

Review Gate 对准备报告第 6 节的裁定（2026-12-11 16:45 JST）：第 1 条（INCOMPLETE）、第 2 条（阶段 2 新建优化器；ZERO_STEPS；表缺失记为缺失）、第 3、4 条接受。第 6 条不改上限。第 5 条按下面第 1 项处理。

1. 关于 `git log` 的核对：手册中凡写「`git log` 的第一行是准备任务报告中的提交」或类似预期之处，一律改按下面的条件核对，满足即不算不符：`git merge-base --is-ancestor 044e506 HEAD` 成功；`git diff --name-only 044e506 HEAD` 列出的路径只在 metrix/sandbox/sb9/OWNER_RUN_APPROVAL.md、metrix/sandbox/sb9/results/、sb10/results/、sb11/results/、metrix/sandbox/sb8/ 之下；`git diff --quiet 044e506 HEAD -- metrix/sandbox/sb9 metrix/sandbox/sb10 metrix/sandbox/sb11 ':!metrix/sandbox/sb9/OWNER_RUN_APPROVAL.md' ':!metrix/sandbox/sb9/results' ':!metrix/sandbox/sb10/results' ':!metrix/sandbox/sb11/results'` 成功（代码未变）。把这三条命令的输出记入各次的 pre 输出文件。不满足：停下报告。
2. 第一步：把本消息原文与收到时间（JST 与 UTC）存为 metrix/sandbox/sb9/OWNER_RUN_APPROVAL.md，只 `git add` 这一个路径，提交并推送（在任何 GPU 操作之前）。
3. 按 metrix/sandbox/sb9/RUN_ON_A100.md 第 2 至 8 节原文执行，然后按第 9 节看结果文件第一行：选中 G1 至 G4 之一：不等待 Owner，接着按 sb10/RUN_ON_A100.md 全文执行；NO_CONFIG：按第 9.2 节收尾后停下；INCOMPLETE：停下报告。
4. SB10 的 `sb10_run.txt` 倒数第二行为 `exit=0` 且结果已推送：不等待 Owner，接着按 sb11/RUN_ON_A100.md 全文执行。某个种子为 CUT 或 NOT_RUN 时也照常做 SB11。SB10 的退出码不是 0：做完其提交后停下报告。
5. 各运行之间不删除、不移动 `$WORK` 下的任何目录。
6. 停点：SB11 的结果推送并复核之后（或第 3 项的 NO_CONFIG 收尾之后）停下。最终回复写明：全部提交的 hash；SB9 的选择结果与四个配置的到达步数、D1-diff、触发率；sb11_summary.md 的第一行（判定词）与判定表原文；三个运行各自的 GPU 秒数、`end_reason`、CUT / NOT_RUN 的单元；N 的 state_sha256 在训练后是否不变；`test_guard_refused`（应为空）；设备全名与主机名。不对判定词做解释或建议。
