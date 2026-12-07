SANDBOX：不是证据

# SB2 上机任务：Owner 消息原文

- 收到时间：2026-12-07 18:24:23 JST（2026-12-07 09:24:23 UTC）
- 时间来源：Executor 收到消息后执行的第一条命令 `date -u` 与 `TZ=Asia/Tokyo date` 的输出：
  - `Mon Dec  7 09:24:23 UTC 2026`
  - `Mon Dec  7 18:24:23 JST 2026`
- 运行环境：Owner 租用的 A100 主机（主机名 `3df2b68deccd`），Claude Code 在 tmux 会话 `metrix` 中
- 消息中写明的批准：Owner 于 2026-12-07 批准租卡运行 SB2（发出本消息即批准）

以下为消息原文（逐字，未改动）：

---

读 CLAUDE.md、metrix/CLAUDE.md（含第 11、12 节）、metrix/sandbox/sb2/RUN_ON_A100.md（全文）、metrix/sandbox/sb2/OWNER_MESSAGE.md。

这是探索实验 SB2 的上机任务（一整段任务，做完才停）。你现在运行在 Owner 租用的 A100 主机上。Owner 于 2026-12-07 批准租卡运行 SB2（发出本消息即批准）。SB2 是 SANDBOX：不是证据，不送审，GPU 时间由脚本限制在 60 分钟以内，任何时候都不生成、不读取 TEST。不改任何代码与文档；不得 force push，不推送标签，不经 PR；不删除文件；不得停止或重启这台机器。

Review Gate 对准备与修订任务的核对（2026-12-07）：分支 metrix-e2 的提交 bd4435d、8e07b8b、76e5afa、9055627、54005f0 在库（最新 54005f07af3c459cbd8f1fa77a8aad16aba80a42）；e985972 之后除 metrix/CLAUDE.md（新增第 12 节）外只改了 metrix/sandbox/sb2/。裁决：起点已 ≥ 0.80 的阶段把起点算作「第一次 ≥ 0.80」再训练 12 步：接受；两段增量的划分与第 95 百分位取最近秩：接受；估算常数改用 E2 的实测值：接受；运行顺序不改（慢情形下 A-stage1-707、A-seq-707、F-stage1-909 可能为 NOT_RUN，Review Gate 知情并接受）。

执行：
1. 核对：分支 metrix-e2，git rev-parse HEAD 等于 54005f07af3c459cbd8f1fa77a8aad16aba80a42，工作区干净；git config user.name 与 user.email 不含尖括号；git push --dry-run origin metrix-e2 成功；你在名为 metrix 的 tmux 会话中。不符就停下报告。
2. 第一条命令是 date -u 与 TZ=Asia/Tokyo date。把本消息原文与这两个时间存为 metrix/sandbox/sb2/RUN_OWNER_MESSAGE.md（开头一行写「SANDBOX：不是证据」），只 git add 这一个路径，提交并推送。
3. 按 RUN_ON_A100.md 第 2 节起依次执行：变量文件与环境记录、Python 与依赖、设备与库、输入下载（只下载非 TEST 输入；每条都要看到手册写明的通过标志），然后第 6 节运行 SB2。机器核对不符（CUDA Version < 13.0、不是单张 A100 80GB、内存 < 64 GB）：停下报告。
4. SB2 运行期间不在本克隆中做 git 操作。结束后按 RUN_ON_A100.md 第 6 节的退出码表判断，并按第 7 节只 git add 列出的明确路径，提交并推送。
5. 任何命令以回溯或手册没有写明的非 0 退出码结束：不重跑、不修补，把已有的输出按第 7 节同样的方式提交并推送，报告 Owner。

完成后停下，报告：结束原因与退出码；GPU 秒数；设备全名与主机名；max_memory_reserved 的最大值；每个运行的状态（DONE / CUT / NOT_RUN）、转逐步的步、第一次 ≥ 0.80 的步与那一步的 a、0.80 之后第 12 步的 a；合并的 Δ1 分布（最大值、第 95 百分位、中位数）与 Δ3 的最大值；按原规则与候选规则各运行是否 OVERSHOOT；各做法停止时 Acq2 与 F-seq 的差；每次检查的秒数（全量与目标批）；最后的 commit hash。不要删除文件，不要关机。
