SANDBOX：不是证据

# SB3 上机任务：Owner 消息原文

- 收到时间：2026-12-09 10:25:27 JST（2026-12-09 01:25:27 UTC）
- 时间来源：Executor 收到消息后执行的第一条命令 `date -u` 与 `TZ=Asia/Tokyo date` 的输出（`Wed Dec  9 01:25:27 UTC 2026` / `Wed Dec  9 10:25:27 JST 2026`）
- 运行环境：Owner 租用的 A100 主机（主机名 `ecff671c8b45`），tmux 会话 `metrix`
- 消息中写明的批准：Owner 于 2026-12-09 批准租卡运行 SB3（发出本消息即批准）

以下为消息原文（逐字，未改动）：

---

读 CLAUDE.md、metrix/CLAUDE.md（含第 11、12 节）、metrix/sandbox/sb3/RUN_ON_A100.md（全文）、metrix/sandbox/sb3/OWNER_MESSAGE.md。

这是探索实验 SB3 的上机任务（一整段任务，做完才停）。你现在运行在 Owner 租用的 A100 主机上。Owner 于 2026-12-09 批准租卡运行 SB3（发出本消息即批准）。SB3 是 SANDBOX：不是证据，不送审，GPU 时间由脚本限制在 60 分钟以内，任何时候都不生成、不读取 TEST。不改任何代码与文档；不得 force push，不推送标签，不经 PR；不删除文件；不得停止或重启这台机器。

Review Gate 对准备与修订任务的核对（2026-12-09）：分支 metrix-e2 的提交 f6881b0、4a1969c、df4ad18、408d08d 在库（最新 408d08db943293a1f55abf50a1dd714b769a0b48）；3ceb029 之后只新增或修改了 metrix/sandbox/sb3/ 下的文件；读过 sb3_train.py 中 KL_text 与 KL_ans 的记录位置。裁决：M-KL 的修订接受（损失 = 事实损失 + λ ×（KL_text + KL_ans），KL_ans 只在打分读取字母分布的那个位置）；准备报告第 5 节的第 2 至 12 条解释接受；梯度测试改为先让模型偏离 N 再比较：接受。运行顺序不改（慢情形下 R-T-s2 可能被截断，Review Gate 知情）。

执行：
1. 核对：分支 metrix-e2，git rev-parse HEAD 等于 408d08db943293a1f55abf50a1dd714b769a0b48，工作区干净；git config user.name 与 user.email 不含尖括号；git push --dry-run origin metrix-e2 成功；你在名为 metrix 的 tmux 会话中。不符就停下报告。
2. 第一条命令是 date -u 与 TZ=Asia/Tokyo date。把本消息原文与这两个时间存为 metrix/sandbox/sb3/RUN_OWNER_MESSAGE.md（开头一行写「SANDBOX：不是证据」），只 git add 这一个路径，提交并推送。若 run_sb3.py 对 Owner 消息的核对因此不通过：停下报告，不改脚本。
3. 按 RUN_ON_A100.md 第 2 节起依次执行：变量文件与环境记录、Python 与依赖、设备与库、输入下载（只下载非 TEST 输入；每条都要看到手册写明的通过标志），然后第 6 节运行 SB3。机器核对不符（CUDA Version < 13.0、不是单张 A100 80GB、内存 < 64 GB）：停下报告。
4. SB3 运行期间不在本克隆中做 git 操作。结束后按第 6 节的退出码表判断，并按第 7 节只 git add 列出的明确路径，提交并推送。
5. 任何命令以回溯或手册没有写明的非 0 退出码结束：不重跑、不修补，把已有的输出按第 7 节同样的方式提交并推送，报告 Owner。

完成后停下，报告：结束原因与退出码；GPU 秒数；设备全名与主机名；max_memory_reserved 的最大值；每个运行的状态（DONE / CUT / NOT_RUN / NEVER）、转逐步的步、s*、停止值、每步秒数；sb3_summary.md 中与基准（E2B 种子 101 的 F、A）并排的表原文：阶段 1 停止处与阶段 2 停止处的 Acq1、Acq2、D1-all、D1-diff、D2 损伤、D2c、acc_d2；M-KL 的 KL_text 与 KL_ans；批 1 的保持量；R-TQ 的 acc_d2 是否高于 N；最后的 commit hash。不要删除文件，不要关机。
