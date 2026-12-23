# METRIX-E2 试跑显存补丁任务（Owner 消息原文）

- 收到时间：2026-12-07 03:40:30 JST（2026-12-06 18:40:30 UTC）
- 时间来源：Executor 收到消息后执行的第一条命令 `date -u +"%Y-%m-%dT%H:%M:%SZ"; TZ=Asia/Tokyo date +"%Y-%m-%dT%H:%M:%S%z"` 的输出（`2026-12-06T18:40:30Z` / `2026-12-07T03:40:30+0900`）
- 运行环境：Claude Code 远程云容器（主机名 `vm`），仅 CPU
- 消息中写明的批准：Owner 于 2026-12-07 批准（发出本消息即批准）
- 收到时分支 metrix-e2 的最新提交：bf645ea（`git log --oneline -1` 输出 `bf645ea metrix: E2 command outputs through segment T (evidence commit; gpu-trial BLOCKED, ST20, stop point T)`；以 bf645ea 开头，符合）

以下为消息原文（逐字，未改动）：

---

读 CLAUDE.md、metrix/CLAUDE.md（含第 11 节）、metrix/e2/gpu_trial/trial_record.json（parts 与 decision）、metrix/e1-v1b/gpu_trial/trial_record.json（对照）、metrix/e2/src/metrix_e2/evaluate.py、rag.py、pipeline.py 中试跑与预检的显存测量部分、metrix/e2/RUNBOOK_A100_E2.md 第 3.6、5.3 节、metrix/e2/METRIX_E2_PROTOCOL.md 第 12 节段 T。

本消息是 METRIX-E2 的「试跑显存补丁」任务（一整段任务：只在写明的停点停下）。Owner 于 2026-12-07 批准（发出本消息即批准）。你是 Executor。分支 metrix-e2，最新提交应为 bf645ea 开头，不符就停下报告。全程只用 CPU：不下载或加载模型权重，不训练真实模型，不生成或读取任何 TEST。只做普通推送，不 force push，不推送标签，不经 PR。五个冻结文件与 metrix/e2/PROTOCOL_FROZEN 不得改动；已入库的 gpu_trial/、approvals/、results/command_output/ 不得改动；不改 e1-pilot、e1-v1、e1-v1b、sandbox 下的已有文件与两个 agent 定义。

第一步：把本消息原文与收到它的时间（JST 与 UTC）存为 metrix/e2/tasks/E2_TRIAL_MEMORY_PATCH_OWNER_MESSAGE.md，作为证据提交先提交并推送。

事实（Review Gate 2026-12-07 从仓库读出）：段 T 在主机 24561603b642（NVIDIA A100 80GB PCIe，总显存 85,094,825,984 字节）上为 BLOCKED，ST20，试跑 1,492 秒；正式运行没有开始。判定线 0.80 × 总显存 = 68.08 GB。超线的部分（max_memory_reserved / max_memory_allocated，GB）：F 阶段 1 的 full DEV evaluation 76.17 / 41.65；F-seq 的 76.35 / 41.65；A 阶段 1 的 83.43 / 48.54；RAG DEV evaluation 81.41 / 15.82。其余部分都在线下（检查 35.0 至 42.7；训练步 ≤ 47.7；TEST-code-path 62.20 / 27.89）。对照：v1b 试跑中 F 的 full DEV evaluation 为 49.37 / 41.84，A 为 56.95 / 48.73，TEST-code-path 35.48 / 28.08。即：allocated 的峰值与 v1b 相同，reserved 多出约 27 GB；RAG 只分配 15.8 GB 却保留 81.4 GB。Review Gate 的判断（待你核实）：实际需要的显存没有变，多出来的是分配器缓存的空闲块；判定线与测量量（max_memory_reserved）是冻结协议的规定，不改；要改的是代码的显存管理。

A. 诊断（写入报告，给出代码位置）
1. 相对 v1b，E2 的评测、检查与 RAG 路径上有哪些差别会使 reserved 升高而 allocated 不变（评测条目的顺序与长度分布、各部分之间与各批之间是否释放缓存、峰值统计何时清零、RAG 提示的长度）。
2. 用 CPU 上可算的量佐证：各评测部分逐批的 batch_token_load（条数 × 最长长度）序列，E2 与 v1b 各列出最大值与序列的形状（是否单调上升）。

B. 修正（只做显存管理，不改变任何计算结果）
1. 在每个评测部分、学习量检查与 RAG 评测中，使 reserved 的峰值接近 allocated 的峰值：每批之后释放不再使用的张量并调用 evaluate 中已有的释放函数（CUDA 上 torch.cuda.empty_cache()，CPU 上无操作），或你诊断后认为等效而更省时的做法。
2. 不得改变：批的划分与顺序、每批的内容与 padding、dtype、任何打分与汇总的公式、随机流、参数与优化器状态。学习量检查前后的守卫（参数、优化器状态、随机流不变）继续有效。
3. 试跑记录与预检记录中每个部分另记「该部分开始时的 memory_reserved」（只增加字段，不改判定）。
4. 判定线（0.80 × 总显存）与判定用的量（max_memory_reserved）不改。

C. 测试、冒烟与审查
1. 测试：(1) 释放函数在每批之后恰好被调用一次（各评测部分、检查、RAG）；(2) 同一模型同一输入，修正前后的全部打分逐元素相等（在 CPU 冒烟模型上，与工作提交 a35dff1 的代码对照）；(3) 原有 51 个测试全部通过；pyflakes exit = 0。
2. 冒烟从段 T 到段 8、TEST 拒绝路径与合成 TEST 重跑一遍，结论 PASS；pending() 仍为 []。
3. 换机器后的试跑：核对 pipeline.trial_target 在「仓库已有一份别的主机的 BLOCKED 试跑记录」时的行为（写入 gpu_trial/redo_01/，需要 1 份已推送的 gpu_trial_redo 批准），用测试或冒烟演示，把所需批准的文件名与格式写进报告。不改这条规则。
4. 估算：每批释放缓存对 t_chk 与 t_ev 的影响无法在 CPU 上测；报告中写明预检会实测，ST11 界限（9.625 小时）仍是防线；写出 t_chk 增大多少（秒）时 ST11 会触发。
5. 工作提交（暂存树）送 code-reviewer 与 data-auditor 各最多 2 轮。请 code-reviewer 回答并给出代码位置：(1) 修正是否改变任何数值路径（批、顺序、padding、dtype、公式）；(2) 是否还有未加释放的评测或检查路径；(3) 修正后 TEST 路径相对补丁之前有没有任何放宽。只修 BLOCKER 与实质性 MAJOR，其余登记。
6. RUNBOOK_A100_E2.md 同步：第 3.6 节换机器重做试跑的步骤与 gpu_trial_redo 批准；本次 BLOCKED 的记录位置。RUNBOOK 不送审。
7. 提交数上限 5 个：证据 1、工作 1、文档 1、报告 1、修正 1。

D. 停点
停点 1：诊断结论与上面 Review Gate 的判断不符（例如 allocated 的实际需要确实超线，或修正必须改变批的划分才能过线）：不改代码，停下报告。第 2 轮之后仍有 BLOCKER：停下报告。
停点 2：完成，状态 IMPLEMENTATION_READY。最终回复写明：诊断结论与代码位置；修正的位置；全部提交；测试数量与结果；冒烟结论；pending() 原始输出；审查结论与轮数；code-reviewer 对三个问题的回答摘要；五个冻结文件的 sha256；换机器重做试跑时 Owner 与 Executor 各要做什么；你对「修正后 reserved 能否低于 68.08 GB」的把握与依据（哪些部分仍可能超线）；正式运行应使用的提交 hash。
