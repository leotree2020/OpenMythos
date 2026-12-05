# E1V1B_FORMAL_RUN_OWNER_MESSAGE

| 项 | 值 |
|---|---|
| 内容 | METRIX-E1-V1B 的正式运行指令(含 Owner 对 gpu_rental 的批准与 Review Gate 2026-12-05 的裁决) |
| 收到时间(UTC) | 2026-12-05 13:40:52 UTC |
| 收到时间(JST) | 2026-12-05 22:40:52 JST |
| 时间来源 | 收到本消息后,本会话执行的第一条命令 `date -u; TZ=Asia/Tokyo date` 的输出(原样见下);消息本身不带时间戳。转录文件中该消息的 `timestamp` 为 `2026-12-05T13:40:50.661Z`,只作参考 |
| 运行环境 | 本 Owner 租用的 Runpod A100 主机(容器,root 用户,只有 Container disk;主机名 `03c8e42e1167`,设备 `NVIDIA A100 80GB PCIe`),工作目录 /root/OpenMythos,tmux 会话 `metrix` |
| 分支核对 | 收到时 HEAD = `c53657fad0d618b5ad7abd4c911d5c0d1f98155e`(分支 `metrix-e1-v1b-protocol-v1`),与消息一致 |
| 原文来源 | 下方原文由脚本从本会话转录文件 `~/.claude/projects/-root-OpenMythos/ed81135b-ad22-41ce-bfeb-1f676ee6cd75.jsonl` 第 7 行 `user` 消息的 `message.content` 写出:客户端把 Owner 粘贴的消息包在一对粘贴标记之间,只去掉这对标记(及其前后的换行),其间文字原样(5829 字节,UTF-8 SHA-256 `14ac249b56756517490bd2c42c0897b4497deb1109c698731e0118b14eb872ec`),不是手工转抄 |
| 记录依据 | 消息第二部分第 1 项:本文件作为证据提交,只 `git add` 本路径,提交并推送 |

第一条命令的输出(原样):

```
$ date -u; TZ=Asia/Tokyo date
Sat Dec  5 13:40:52 UTC 2026
Sat Dec  5 22:40:52 JST 2026
```

以下两条分隔线之间为消息原文,未改动。

=====

读 CLAUDE.md、metrix/CLAUDE.md、metrix/e1-v1b/RUNBOOK_A100_V1B.md（全文）、metrix/e1-v1b/METRIX_E1V1B_PROTOCOL.md 第 10、13、14 节、metrix/e1-v1b/approvals/TEMPLATE.md、metrix/e1-pilot/tasks/IMPL_C1_RULING.md（防范对象）。

这是 METRIX-E1-V1B 的正式运行指令（一整段任务：除本消息第四部分写明的停点之外不停）。你现在运行在 Owner 租用的 A100 主机上（Runpod 容器，root 用户，只有 Container disk）。你是 Executor，严格按 RUNBOOK_A100_V1B.md 执行，不改任何代码、协议、冻结文件或文档。不得 force push，不推送标签，不经 PR，不改写历史，不删除任何文件。不得停止或重启这台机器。

Owner 的批准（本消息即批准原文）：
Owner 批准租用单张 NVIDIA A100 80GB 运行 E1-V1B 冻结的方案（含段 T 的 GPU 试跑），GPU 上限 H = 12 小时。无条件。事件为 gpu_rental。
TEST 生成与 TEST 评测本消息不批准；见停点 B。

Review Gate 的裁决（2026-12-05，作用范围：E1-V1B 直至结束）：
1. 裁决补丁接受：最新提交 c53657fad0d618b5ad7abd4c911d5c0d1f98155e；pending() 为空（Review Gate 自行执行确认）；协议文件、四个 JSON 与 PROTOCOL_FROZEN 未改动。
2. 登记项 I46（冒烟中 TEST 两条命令的拒绝原因是 Gate 0 记录未提交，不是缺少批准）：接受。授权按固定顺序检查，批准核对排在最后且有单元测试覆盖；验收文字写错的是 Review Gate。
3. 分支保护：reports/impl/branch_rules.txt 记录的规则（deletion、non_fast_forward，ruleset 28279713）作为依据；你在本机再查询一次并记录（见第一部分第 4 项）。
4. v1 的裁决 R1 至 R9 按 RUNBOOK 第 5.6 节适用。

一、开始前的核对（任一项不符即停下报告，不要自行修正）
1. git rev-parse HEAD 等于 c53657fad0d618b5ad7abd4c911d5c0d1f98155e，分支 metrix-e1-v1b-protocol-v1，工作区干净，不是浅克隆。
2. git fetch --tags 之后 git rev-parse 'metrix-e1-v1b-frozen^{}' 等于 cad9de8e594c400083cabffcd99830c94b81f486。
3. RUNBOOK 第 3.0 节的机器核对与第 3.1 节的核对全部通过（含 pending: None、git push --dry-run 成功）；你在名为 metrix 的 tmux 会话中运行；code-reviewer 与 data-auditor 两个 subagent 已加载，tools 行与仓库定义一致。
4. 运行 curl -s https://api.github.com/repos/leotree2020/OpenMythos/rules/branches/metrix-e1-v1b-protocol-v1 ，完整输出追加到 env.txt。输出是规则列表而其中没有 deletion 或没有 non_fast_forward：停下报告。接口读不到（限流、网络）：写明原因，继续。

二、开始前的两个证据提交（在 gpu-trial 之前；各自只 git add 一个明确路径，核对 git diff --cached --stat，普通推送）
1. 收到本消息后本会话的第一条命令是 date -u 与 TZ=Asia/Tokyo date。把本消息原文与这两个时间存为 metrix/e1-v1b/tasks/E1V1B_FORMAL_RUN_OWNER_MESSAGE.md，提交并推送。
2. 按 approvals/TEMPLATE.md 写 metrix/e1-v1b/approvals/02_gpu_rental.md（序号 02；事件 gpu_rental；条件「无」；两行 ===== 之间放本消息全文），单独提交并推送。之后 RUNBOOK 第 3.5 节的核对必须为 RESULT: PASS。

三、执行
1. 依次执行 RUNBOOK 第 3.2、3.3、3.4、3.5 节，然后第 3.6 节的 gpu-trial。
2. gpu-trial 为 PASS：不等待，先再做一次 git push --dry-run origin metrix-e1-v1b-protocol-v1（成功才继续），然后发送第 3.7 节的 formal。
3. formal 运行期间不在本克隆中做任何 git 操作，不启动会写入仓库的其它命令。
4. formal 结束后按 RUNBOOK 的结束方式表处理（第 5.5 节的证据提交等），到达第四部分的相应停点。

四、停点（只在这些地方停下并报告 Owner；报告内容按 RUNBOOK 第 8 节）
T. gpu-trial 为 BLOCKED，或第 1 步的机器核对拒绝：报告，等待。不得在本机重做试跑。
A. formal 带停止码停止（ST21、ST22 除外）、不带停止码停止或崩溃：按 RUNBOOK 第 5 节处理并报告，等待。
B. formal 以 RESULT: PASS 结束：做完第 5.5 节的证据提交后停下，按 RUNBOOK 第 8 节「停点 B 的报告内容」报告，另加：预检的 estimate_hours 与实测的 t_chk；预检与试跑中各部分的 max_memory_reserved；累计 GPU 秒数；F、A 在第 30、60、90、120、180 步的 a_q 与 v1 记录是否相等。然后等待 Owner 的决定。不得运行第 3.9 至 3.11 节。
E. ST21 或 ST22：按 RUNBOOK 做第 3.12 节的自检与第 6 节的终止前核对（调用 data-auditor，第一句照 metrix/CLAUDE.md，写入目录为 metrix/e1-v1b/audit/），推送后报告，等待。
C. TEST 评测结束或 TEST 路径上的任何停止：按 RUNBOOK 做自检与终止前核对，推送后报告，等待。
任何停点都不得删除文件，不得关机；机器的终止由 Owner 在 Review Gate 确认之后执行。

五、TEST 的纪律
1. 没有已推送且条件成立的 test_generation 批准，不运行第 3.9 节；没有已推送且条件成立的 test_evaluation 批准，不运行第 3.11 节。
2. TEST 只生成一次、只评一次。任何情况下不得第二次运行 test-generate 或 test-evaluate。
3. TEST 标记提交到结果提交之间：不推送本分支，不在本克隆中做任何 git 操作。
4. 不得用任何会显示 TEST 题目、答案或文本的方式打开 TEST 文件。

六、汇报
每次停下时写明：主机名、设备全名、做到 RUNBOOK 的哪一节、最后的 commit hash、原始输出所在路径。任何命令以回溯或 RUNBOOK 没有写明的非 0 退出码结束，或出现 RUNBOOK 与本消息都没有写到的情况：不重跑、不修补，保留输出，报告 Owner。

=====
