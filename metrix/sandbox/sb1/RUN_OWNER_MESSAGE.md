SANDBOX：不是证据

# SB1 上机任务 Owner 消息原文

- 收到时间：2026-12-06 12:35:48 JST（2026-12-06 03:35:48 UTC）
- 时间来源：Executor 收到消息后执行的第一条命令 `date -u` 与 `TZ=Asia/Tokyo date` 的输出：

```
Sun Dec  6 03:35:48 UTC 2026
Sun Dec  6 12:35:48 JST 2026
```

- 运行环境：Owner 租用的 A100 主机（主机名 `24e246d9e516`），tmux 会话 `metrix`

以下为消息原文（逐字，未改动）：

---

读 CLAUDE.md、metrix/CLAUDE.md（含第 11 节）、metrix/sandbox/sb1/RUN_ON_A100.md（全文）、metrix/sandbox/sb1/OWNER_MESSAGE.md。

这是探索实验 SB1 的上机任务（一整段任务，做完才停）。你现在运行在 Owner 租用的 A100 主机上。Owner 于 2026-12-06 批准租卡运行 SB1（发出本消息即批准）。SB1 是 SANDBOX：不是证据，不送审，GPU 时间由脚本限制在 60 分钟以内，任何时候都不生成、不读取 TEST。不改任何代码与文档；不得 force push，不推送标签，不经 PR；不删除文件；不得停止或重启这台机器。

Review Gate 对准备任务的核对（2026-12-06）：分支 metrix-e2 的三个提交在库（最新 38c6e3e1e7eb3c66bec83053bc8594ef8b32dd37）；相对 b76a77d 只改了 metrix/CLAUDE.md 与 metrix/sandbox/sb1/；v1b 的 test_14 在分支起点上同样失败（v1b 正式记录入库之后该测试的前提不再成立），与 SB1 无关，不修；A-seq 的 KL 基准两个阶段都用 N、两个阶段都重新 warmup、F-replay 每步两批各 4 句：接受。

执行：
1. 核对：分支 metrix-e2，git rev-parse HEAD 等于 38c6e3e1e7eb3c66bec83053bc8594ef8b32dd37，工作区干净；git push --dry-run origin metrix-e2 成功；你在名为 metrix 的 tmux 会话中。不符就停下报告。
2. 第一条命令是 date -u 与 TZ=Asia/Tokyo date。把本消息原文与这两个时间存为 metrix/sandbox/sb1/RUN_OWNER_MESSAGE.md（开头一行写「SANDBOX：不是证据」），只 git add 这一个路径，提交并推送。
3. 按 RUN_ON_A100.md 第 2 节起依次执行：变量文件与环境记录、Python 与依赖、输入下载与核对（每条都要看到手册写明的通过标志）、设备核对，然后运行 SB1。机器核对不符（CUDA Version < 13.0、不是单张 A100 80GB、内存 < 64 GB）：停下报告。
4. SB1 运行期间不在本克隆中做 git 操作。结束后按 RUN_ON_A100.md 的退出码表判断，并按它的提交一节只 git add 列出的明确路径，提交并推送。
5. 任何命令以回溯或手册没有写明的非 0 退出码结束：不重跑、不修补，把已有的输出按同样方式提交并推送，报告 Owner。

完成后停下，报告：结束原因与退出码；GPU 秒数；max_memory_reserved 的最大值；sb1_summary.md 的表格原文；每个 arm 两个阶段的步数；最后的 commit hash。不要删除文件，不要关机。
