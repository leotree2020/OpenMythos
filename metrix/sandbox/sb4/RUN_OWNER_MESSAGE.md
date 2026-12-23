SANDBOX：不是证据

# SB4 / SB5 上机任务 Owner 消息原文

- 收到时间：2026-12-10 12:48:29 JST（2026-12-10 03:48:29 UTC）
- 时间来源：Executor 收到消息后执行的第一条命令 `date -u` 与 `TZ=Asia/Tokyo date` 的输出：
  - `Thu Dec 10 03:48:29 UTC 2026`
  - `Thu Dec 10 12:48:29 JST 2026`
- 运行环境：Owner 租用的 A100 主机（主机名 `dc58271050c2`），tmux 会话 `metrix`
- 消息中写明的批准：Owner 于 2026-12-09 批准租卡运行 SB4 与 SB5（发出本消息即批准）

以下为消息原文（逐字，未改动）：

---

读 CLAUDE.md、metrix/CLAUDE.md（含第 11、12 节）、metrix/sandbox/sb4/RUN_ON_A100.md（全文）、metrix/sandbox/sb5/RUN_ON_A100.md（全文）、metrix/sandbox/sb4/OWNER_MESSAGE.md。

这是探索实验 SB4 与 SB5 的上机任务（一整段任务：先 SB4，后 SB5，做完才停）。你现在运行在 Owner 租用的 A100 主机上。Owner 于 2026-12-09 批准租卡运行 SB4 与 SB5（发出本消息即批准）。两者都是 SANDBOX：不是证据，不送审，各自的 GPU 时间由脚本限制在 60 分钟以内，任何时候都不生成、不读取 Metrix 的 TEST，GSM8K 只用 train 划分。不改任何代码与文档；不得 force push，不推送标签，不经 PR；不删除文件；不得停止或重启这台机器。

Review Gate 对准备任务的核对（2026-12-09）：分支 metrix-e2 的提交 d15ea5c、18db7ea、9e93972 在库（最新 9e93972a85e44ad79461126dd00af3d58247aa9d）；85c4cab 之后只新增或修改了 metrix/sandbox/sb4/ 与 metrix/sandbox/sb5/ 下的文件；读过 sb4_eval.py 的说明、四种打分方式的定义与估算输出。裁决：四种候选打分方式（F1、chat-first、chat-only、plain）与写死的选定规则接受；GSM8K 与 IFEval 的提示、抽取与判定规则接受；Owner 对停点 A4 的答复（办法 1、langdetect 设种子、GSM8K 用 512）已落实；准备报告第 6 节的 10 条说明接受（被时间规则截断的运行保留已完成的评测；运行 1 不做完整评测）。题量不改（200 / 150）；最坏情形下 SB4 的 R-T 被截断、SB5 的运行 4、5 跑不完，Review Gate 知情。

执行：
1. 核对：分支 metrix-e2，git rev-parse HEAD 等于 9e93972a85e44ad79461126dd00af3d58247aa9d，工作区干净；git config user.name 与 user.email 不含尖括号；git push --dry-run origin metrix-e2 成功；你在名为 metrix 的 tmux 会话中。不符就停下报告。
2. 第一条命令是 date -u 与 TZ=Asia/Tokyo date。把本消息原文与这两个时间存为 metrix/sandbox/sb4/RUN_OWNER_MESSAGE.md（开头一行写「SANDBOX：不是证据」），只 git add 这一个路径，提交并推送。若 run_sb4.py 或 run_sb5.py 对 Owner 消息的核对因此不通过：停下报告，不改脚本。
3. SB4：按 metrix/sandbox/sb4/RUN_ON_A100.md 第 2 节起依次执行（变量文件与环境记录、Python 与依赖含检查代码的依赖、设备与库、输入下载：只下载非 TEST 输入，每条都要看到手册写明的通过标志），然后第 6 节运行 SB4，结束后按第 7 节只 git add 列出的明确路径，提交并推送。机器核对不符（CUDA Version < 13.0、不是单张 A100 80GB、内存 < 64 GB）：停下报告。
4. SB4 的结果推送之后，不等待，按 metrix/sandbox/sb5/RUN_ON_A100.md 第 1 节起执行 SB5，结束后按第 3 节提交并推送，再做第 4 节的复核。SB4 以手册没有写明的方式结束（没有结果文件，或回溯）时：不运行 SB5，停下报告。SB4 没有选出 D2' 时：SB5 照常运行（不做 D2'）。
5. 两次运行期间都不在本克隆中做 git 操作。任何命令以回溯或手册没有写明的非 0 退出码结束：不重跑、不修补，把已有的输出按手册的提交一节同样的方式提交并推送，报告 Owner。

完成后停下，报告：
(1) SB4：结束原因与退出码、GPU 秒数、设备与主机名；D2 的诊断（N 在现行打分位置上四个字母的概率之和：中位数、第 10 与第 90 百分位；概率最高的 token 的频数前 10）；四种打分方式各自的字母概率之和的中位数与 N 的准确率，选出的 D2'；sb4_summary.md 的对照表原文（N、F、A、R-T 的 Acq1、D1-diff、D2、字母概率之和、D2'、GSM8K、IFEval strict / loose 及相对 N 的差与区间）；F、A 与 E2B 记录的复现差值，R-T 与 SB3 的差值；GSM8K 被截断的条数；各评测的实测耗时。
(2) SB5：结束原因与退出码、GPU 秒数；每个运行的状态、转逐步的步、s*、停止值；sb5_summary.md 中与 E2B 基准并排的表原文（批 1 的保持、Acq2、D1、D2、D2'、步数）；运行 1 与 SB3、SB4 的复现核对。
(3) 两次的最后 commit hash。不要删除文件，不要关机。
