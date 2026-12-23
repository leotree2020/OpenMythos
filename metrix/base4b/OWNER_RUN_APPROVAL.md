# base4b A100 运行 Owner 消息原文

SANDBOX：不是证据

- 收到时间：2026-12-23 13:03:52 JST（2026-12-23 04:03:52 UTC）
- 时间来源：Executor 收到消息后执行的第一条命令中 `date` 的输出（UTC；JST 由它加 9 小时得到；消息本身不带时间戳）
- 运行环境：租用 GPU 机器（Linux），主机名 de3ef8ec95a0（Claude Code 主会话）；写本文件时还没有执行任何 GPU 命令（含 nvidia-smi），GPU 型号在本文件提交之后按手册第 2 节核对并记录
- 收到时分支 metrix-e2 的最新提交：9bb9a2bb522bc5f839eb66b3543b03f50b51c1c6（与消息所写 9bb9a2bb 相符）
- 消息中写明的批准：Owner 于 2026-12-21 批准在租用的 A100 80GB PCIe 上运行 metrix/base4b/RUN_ON_A100.md 全部各节；依据提交 9bb9a2bb

以下为消息原文（逐字）：

----

本消息是 base4b 的运行批准（SANDBOX；不是证据）。Owner 于 2026-12-21 批准在租用的 A100 80GB PCIe 上运行 metrix/base4b/RUN_ON_A100.md 全部各节：配方 A、B、C 三个都跑（各 10 步 × 2 阶段），通过显存与步时线的配方各做一次重放核对，至少一个 TRAINABLE 时测一次 4B 的 N 基线。本次回答的问题：4B 能否用 E2B 配方在单张 A100 上全参数训练、可否逐位重放，以及 4B 各把尺子的起点。依据提交 9bb9a2bb。你是机器上的 Executor。

Review Gate 裁决：
1. OWNER_MESSAGE_2.md 里 Executor 对「两个都试一下」「要是有 C，也跑」的读法（A、B、C 互不为条件、每配方一个判定、判定线四个数值不变）予以确认，照此执行。
2. 读结果时 allocated 与 reserved 两个数都报；某配方在前一配方 OOM 之后 reserved 超线而 allocated 未超：如实记录，不改判定，不重跑。
3. 多个配方 TRAINABLE 时程序不选，报告 Owner 与 Review Gate 决定。

规则：先把本消息存为 OWNER_RUN_APPROVAL.md 并提交推送，然后才开始任何 GPU 操作。不在机器上改代码；任何核对不符：停下报告，不修、不重试。GPU 时钟 60 分钟从 run 起算，55 分钟后不开新段，60 分钟硬停；每段做完立刻提交推送。只做普通推送，不 force push，不推标签，不经 PR。不删除文件。机器是否 Terminate 由 Owner 决定。
----
