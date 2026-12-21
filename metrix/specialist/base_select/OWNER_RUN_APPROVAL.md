# base_select A100 运行 Owner 消息原文

SANDBOX：不是证据

- 收到时间：2026-12-21 16:13:50 JST（2026-12-21 07:13:50 UTC）
- 时间来源：Executor 收到消息后执行的第三条命令中 `date -u` 与 `TZ=Asia/Tokyo date` 的输出（前两条命令只读了主机名、GPU、git 状态与手册，没有打印时间；消息本身不带时间戳）
- 运行环境：租用 GPU 机器（Linux），主机名 88f8fee28915，GPU NVIDIA A100 80GB PCIe（Claude Code 主会话）
- 消息中写明的批准：Owner 于 2026-12-21 批准在租用的 A100 80GB PCIe 上运行 metrix/specialist/base_select/RUN_ON_A100.md 第 2–9 节；依据提交 4e46948b

以下为消息原文（逐字）：

----

本消息是 base_select 的运行批准（SANDBOX；不是证据）。Owner 于 2026-12-21 批准在租用的 A100 80GB PCIe 上运行 metrix/specialist/base_select/RUN_ON_A100.md 第 2–9 节，四个候选在 exam_v1 DEV 360 题上各答两遍（提示 (a)(b)），不训练。本次回答的问题：候选底座不经训练各答多少，供 Owner 选底座。依据提交 4e46948b。你是机器上的 Executor。

Review Gate 对准备报告的三条裁决，运行日照此执行：
1. 字母打分不加「The answer is」前缀，按已写代码执行（提示结尾已要求只答字母）。README 第 6 节注明这是与 D2' 的差别，不与 D2' 的数直接比较。
2. 可训练线不改；SUMMARY.md 显存表加一列「按 SB16 实测比例放大」：1.7B 在 SB16 的训练步峰值 36.7 GB ÷ 公式值 27.5 GB = 1.33，每个候选的公式值乘 1.33 列出，只作参照。此列不改变「进不进选择范围」的判定；4B 能否全参数训练，若它胜出，另做一次 10 步实测，不凭估算。本条改动只在 base_select.py 的汇总输出与 README 第 4 节，运行前在机器上以单独一个提交推送，提交信息写明「Review Gate 裁决 2」；这是本次唯一允许的代码改动。
3. 复算办法（整批重算 20 题）、batch 8、tie 算错、GPU 时钟从 run 起算：照准备报告的选择执行。

规则：先把本消息存为 OWNER_RUN_APPROVAL.md 并提交推送（手册第 5 节），再做第 2 条的改动与提交，然后才 prepare → preflight → run。任何核对不符：停下报告，不修、不重试。不在机器上改其他代码。只做普通推送，不 force push，不推标签，不经 PR。不删除文件。机器是否 Terminate 由 Owner 决定。
----
