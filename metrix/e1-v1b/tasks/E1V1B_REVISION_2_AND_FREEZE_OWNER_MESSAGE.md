# E1V1B_REVISION_2_AND_FREEZE_OWNER_MESSAGE

| 项 | 值 |
|---|---|
| 内容 | METRIX-E1-V1B 协议的第 2 次修订要求(最后一次)与冻结指令;Owner 于 2026-12-05 批准并冻结 E1-V1B 协议(发出本消息即批准) |
| 收到时间(UTC) | 2026-12-04 15:26:53 UTC |
| 收到时间(JST) | 2026-12-05 00:26:53 JST |
| 时间来源 | 收到本消息后,本会话执行的第一条命令 `date -u '+%Y-%m-%d %H:%M:%S UTC'; TZ=Asia/Tokyo date '+%Y-%m-%d %H:%M:%S JST'; hostname; ls -la /home/user; ...` 的输出(原样见下);消息本身不带时间戳。另:本会话转录文件 `~/.claude/projects/-home-user/05fc2c6b-2070-53cd-b5cc-2658523f0a11.jsonl` 第一行 `queue-operation` 的 `timestamp` 为 `2026-12-04T15:26:50.072Z`(消息进入会话队列的时间),只作参考 |
| 运行环境 | Claude Code 云端容器(主机名 `vm`,CPU only,没有 GPU),工作目录 /home/user/OpenMythos |
| 分支核对 | 收到后 `git fetch origin metrix-e1-v1b-protocol-v1`,`FETCH_HEAD` = `c7ef183d459115f63b9abfd068cd7cb4e3d5ef33`,与消息给出的最新提交一致;本地分支 `metrix-e1-v1b-protocol-v1` 跟踪该远端分支 |
| 原文来源 | 下方原文由脚本从上述转录文件第一行的 `content` 字段原样写出(5202 字节,UTF-8 SHA-256 `5aea43b7cf9bc6c095f50385cbb9fc5431a06352833581d56dc901762a1c8632`),不是手工转抄 |
| 记录依据 | 消息「第一步」:本文件作为证据提交先提交并推送,之后才做修订、审查与冻结 |

第一条命令的输出(原样,`ls` 部分省略):

```
2026-12-04 15:26:53 UTC
2026-12-05 00:26:53 JST
vm
```

以下两条分隔线之间为消息原文,未改动。

=====

读 CLAUDE.md、metrix/CLAUDE.md、metrix/e1-v1b/METRIX_E1V1B_PROTOCOL.md（全文）、metrix/e1-v1b/TARGET_SPACE.json、metrix/e1-v1b/reports/REVISION_1_REPORT.md、metrix/e1-v1b/reports/DEFERRED_MINORS.md、metrix/e1-v1/tasks/E1V1_FREEZE_OWNER_MESSAGE.md（v1 的冻结步骤，本次照同样的步骤办理）。

这是 METRIX-E1-V1B 协议的第 2 次修订要求（最后一次）与冻结指令。Owner 于 2026-12-05 批准并冻结 E1-V1B 协议（发出本消息即批准）。分支 metrix-e1-v1b-protocol-v1，最新提交应为 c7ef183d459115f63b9abfd068cd7cb4e3d5ef33，不符就停下报告。只改 metrix/e1-v1b/ 下的文件；不写实现代码，不训练，不评测，不加载权重，不生成或读取 TEST，全程 CPU。只做普通推送，不得 force push，不推送标签（标签由 Owner 推送），不经 PR。

第一步：把本消息原文与收到它的时间（JST 与 UTC）存为 metrix/e1-v1b/tasks/E1V1B_REVISION_2_AND_FREEZE_OWNER_MESSAGE.md，作为证据提交先提交并推送。

Review Gate 对修订 1 的核对（2026-12-05）：三个提交在分支上；metrix/e1-v1b/ 以外无改动；三个复制的 JSON 与 v1 逐字节相同；两份审查原文结论为 PASS；TARGET_SPACE.json 的 iso、l_selection、segments、final_status 与修订要求一致。修订 1 接受。

一、第 2 次修订（只有这 5 项；逐项写出被替换的原句与替换后的完整条文）
1. 第 11c 项的更正（第 10 节「分段执行与提前停止」c 款、第 6.4 节第 5 条与 TARGET_SPACE.json 的 method_early_end）：删去「该方法在 t = 0.70 也记为 NOT_REACHED」的无条件说法，替换为：方法内提前结束之后，该方法在 t = 0.70 的状态仍按第 6.4 节第 5 条判定，其中记为 NOT_RUN 的种子在每个 t 都算作不是 REACHED。因此：触发提前结束的是最后一个种子（303）且三个种子在 0.70 都是 REACHED 时，该方法在 0.70 可比较；有任何种子为 NOT_RUN 时，该方法在 0.70 不可比较。
2. GPU 上限（Owner 决定）：H = 12 小时。ST7 = 12 小时；ST11 的界限 = 0.875 × 12 = 10.5 小时。理由写入第 12 节：t_chk 的规划值 25 秒没有实测依据，H = 10.5 小时时 t_chk 的余量只有约 0.37 秒；H = 12 小时时 t_chk = 30 秒的 E（10.267 小时）仍在界限之内。第 12 节中「≤ 25.37 秒」一类向上舍入的写法删去，改为给出 H = 12 小时下使 E 等于界限的 t_chk 精确值，并向下舍入到 0.01 秒。第 15 节的待决字段全部写为已定：H = 12 小时；t_chk 的规划值 25 秒（正式运行以预检实测值代入 ST11）。TARGET_SPACE.json 的 gpu、pending 同步。
3. 段 5、段 6 的种子顺序为 101、202、303：确认，条文不改，在第 17 节记一行。
4. 修订 1 报告第 7 部分第 4 条的四处措辞（只改措辞，不改规则）：(a) 第 14 节末句「以上两种情形」改为三种；(b) 第 14 节情形 (c) 改为「有种子为 NOT_REACHED 或 NOT_RUN」；(c) 第 9.6、6.8 节写明 ST21 时未运行的 A、L 各种子记为 NOT_RUN；(d) 第 10 节 a 款写明段 T 在正式运行之前、不属于正式运行，段 1 至段 7 属于正式运行。
5. 协议文件头、第 0 节与 TARGET_SPACE.json 的状态字段改为冻结状态所需的写法（照 v1 冻结时的做法）；第 17 节变更记录补入修订 1、修订 2 与本次冻结。

二、审查
修订送 code-reviewer 与 data-auditor 各最多 2 轮（调用的第一句照 metrix/CLAUDE.md）。只修 BLOCKER 与实质性 MAJOR，其余登记。data-auditor 重算第 2 项的数字，并用它在修订 1 中写的判定程序核对第 1 项更正后的规则（含「最后一个种子触发」的场景）。第 2 轮之后仍有 BLOCKER：不冻结，原样报告，停下。

三、冻结（只在审查无 BLOCKER、无未修的实质性 MAJOR 时执行；步骤照 metrix/e1-v1/tasks/E1V1_FREEZE_OWNER_MESSAGE.md，名称换成本版）
1. 冻结提交：协议文件与四个 JSON（DATA_MANIFEST.json、SPLIT_MANIFEST.json、DAMAGE_MANIFEST.json、TARGET_SPACE.json）的最终内容，连同审查记录；记录五个文件的 sha256。
2. 之后单独提交 metrix/e1-v1b/PROTOCOL_FROZEN，写明冻结提交的完整 hash、五个文件的 sha256、Owner 批准的时间与原文所在文件、H = 12 小时、比较点 {0.70, 0.80}、v1 的 TEST 从未生成。
3. 冻结之后协议文件与四个 JSON 不得再改；任何改动须开新版本并记录原因与时间。
4. 报告提交：metrix/e1-v1b/reports/FREEZE_REPORT.md。

四、提交数上限
本轮以 5 个为上限：证据提交 1 个；修订提交 1 个（可与冻结提交合并为同一个，此时冻结提交即审查过的树）；PROTOCOL_FROZEN 提交 1 个；报告提交 1 个。

五、完成后
状态为 PROTOCOL_FROZEN，停下，不开始实现。最终回复写明：提交列表与冻结提交的完整 hash；五个文件的 sha256；审查结论与轮数；H 与 ST11 界限；第 1 项更正后条文所在的节号；Owner 推送标签所需的命令原文（标签名 metrix-e1-v1b-frozen，指向冻结提交）；登记未修的条目数。

=====
