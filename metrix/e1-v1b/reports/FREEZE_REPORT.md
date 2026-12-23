# FREEZE REPORT · METRIX-E1-V1B protocol v1b

| 项 | 值 |
|---|---|
| 指令 | `metrix/e1-v1b/tasks/E1V1B_REVISION_2_AND_FREEZE_OWNER_MESSAGE.md`(第 2 次修订要求与冻结指令,原文;Owner 2026-12-05 JST 批准并冻结,发出消息即批准;收到时间 2026-12-04 15:26:53 UTC = 2026-12-05 00:26:53 JST,即收到后本会话第一条命令 `date -u` 的输出) |
| 状态 | **PROTOCOL_FROZEN**(第三部分的条件已满足:两份审查都没有 BLOCKER,没有 MAJOR) |
| 冻结提交 | `cad9de8e594c400083cabffcd99830c94b81f486`(树 `163454ae90df83cd1cd552254578b20fc290f6c8` = 审查过的暂存树 `939580450907214d3410f4102ea0b4aedae53ab2` 加审查记录) |
| 冻结记录 | `metrix/e1-v1b/PROTOCOL_FROZEN`(提交 `c5dfac0c373b62c07da3285ab0a11a5c4fb5168e`;文件 sha256 `4aa8a2ab33d95f99c8f548137e7651ddeeb4decf250636383e1c539c90f23d0d`) |
| 标签 | `metrix-e1-v1b-frozen` 应指向冻结提交,**由 Owner 推送**;Executor 没有创建或推送任何标签(`git tag -l "metrix-e1-v1b*"` 与 `git ls-remote --tags origin "metrix-e1-v1b*"` 输出为空,`reports/pushes/final_checks_rev2.txt`) |
| 分支 | `metrix-e1-v1b-protocol-v1`;收到指令时最新提交 `c7ef183d459115f63b9abfd068cd7cb4e3d5ef33`,与指令所写相同;只做普通推送,没有 force push,没有推送标签,没有 PR |
| 运行环境 | Claude Code 云端容器(主机名 `vm`,CPU only,没有 GPU);系统 Python 3.13.18,只用标准库 |
| 本轮没有做的事 | 没有写实现代码、训练、评测、加载模型权重或分词器、使用 GPU;没有生成或读取任何 TEST;没有开始实现 |
| 改动范围 | 只改 `metrix/e1-v1b/` 下的文件(`git diff --name-only c7ef183d… HEAD -- . ':(exclude)metrix/e1-v1b'` 输出为空) |
| 本报告 | 不另送审查(与撰写报告提交 `15577d8`、修订 1 报告提交 `c7ef183` 的做法相同;本报告与登记只是记录,不改协议与 JSON) |

路径约定:下文路径相对于 `metrix/e1-v1b/`(另注明者除外)。

## 1. 结果

- 冻结提交:`cad9de8e594c400083cabffcd99830c94b81f486`。修订提交与冻结提交合并为同一个提交(指令第四部分),冻结提交即审查过的树 `93958045` 加审查记录;两份审查第 1 轮都通过,所以没有修复提交、没有第 2 轮。
- 冻结提交下五个文件的字节 SHA-256(`git cat-file blob cad9de8e…:<路径> | sha256sum`;`PROTOCOL_FROZEN` 中相同):

```
827cd6aa01a78e2c97e2a1d430d9c33b5734750b6cfceab765d8e445735f7435  metrix/e1-v1b/METRIX_E1V1B_PROTOCOL.md
2a35d40c7192b4f8df2dfa765714340009070d9b3e4b750cee994ae78c3e6767  metrix/e1-v1b/DATA_MANIFEST.json
667943a503204d689dc7baef48583652b6947ad62694825995ac6a0d9d64a40b  metrix/e1-v1b/SPLIT_MANIFEST.json
5a05e5e7ffef7829328f2edbed2c15d4a52f2d99c4052cf30ef57a4a672588cd  metrix/e1-v1b/DAMAGE_MANIFEST.json
0e7933497673a639b4c93aaec380b0314f6f286e084c6ac8d74bbe73710f3808  metrix/e1-v1b/TARGET_SPACE.json
```

  data-auditor 从被审查的树独立读出的值相同(`audit/da_rev2_r1_c_files_stdout.txt`)。三个复制的 JSON 与 v1 冻结提交 `9a19e70e1bc16130368caa00bd1bf6fbc126bc8c` 下 `metrix/e1-v1/` 的同名文件逐字节相同。
- H = **12 小时**;ST7 = 12 小时;ST11 界限 = 0.875 × 12 = **10.5 小时**。比较点 {0.70, 0.80}。
- 审查(各 1 轮,上限 2 轮):code-reviewer **PASS**(0 BLOCKER、0 MAJOR、15 MINOR);data-auditor **PASS**(0 BLOCKER、0 MAJOR、1 MINOR;只作参考,信任状态“待验证”)。
- 登记未修:本轮 **16 条**(`reports/DEFERRED_MINORS.md` 第 5.2 节 D2-1 至 D2-16;D2-2 与 D2-16 是两位审查者对同一处的发现);修订 1 之后的 46 条中 6 条由修订 2 处理(第 5.1 节)。**全部仍登记未修 56 条**(按问题计 55 处)。

## 2. 提交(本轮共 4 个,上限 5 个)

| # | 提交 | 内容 | 审查 | 推送记录 |
|---|---|---|---|---|
| 1 | `1c8f42f7ad5eadb225a5460674dfce86c203b54c` | 证据提交:只含 `tasks/E1V1B_REVISION_2_AND_FREEZE_OWNER_MESSAGE.md`(消息原文与收到时间);在修订、审查与冻结之前提交并推送(指令“第一步”) | 不审查(记录) | `reports/pushes/push_evidence_1c8f42f.txt` |
| 2 | `cad9de8e594c400083cabffcd99830c94b81f486` | **修订提交兼冻结提交**:协议、`TARGET_SPACE.json`、`reports/REVISION_2_CHANGES.md`、`reports/revision2/`、`reports/authoring/compute_estimate_v1b.{py,txt}`(= 审查过的树 `93958045`),加 `reviews/tree-939580450907/` 与 `audit/da_rev2_r1_*` | code-reviewer、data-auditor 各 1 轮 | `reports/pushes/push_freeze_cad9de8.txt` |
| 3 | `c5dfac0c373b62c07da3285ab0a11a5c4fb5168e` | `PROTOCOL_FROZEN`,只含这一个路径 | 不审查(记录) | `reports/pushes/push_protocol_frozen_c5dfac0.txt` |
| 4 | 本报告提交 | 本报告;`reports/DEFERRED_MINORS.md` 第 5 节;`reports/freeze/`(`make_protocol_frozen.py`、其输入 `protocol_frozen_review_lines.txt` 与 stdout `make_protocol_frozen.txt`);`reports/pushes/` 的前三个提交的推送记录与 `final_checks_rev2.txt` | 不审查(记录) | 见回复 |

## 3. 审查前的核对(tools 行)

`reviews/tree-939580450907/step0_tools.txt`:仓库 `.claude/agents/` 与 `~/.claude/agents/` 的两个定义正文不同(仓库版本把目录与协议写成“当前阶段”,与修订 1 时相同),但 tools 行一致,也与本会话已加载的定义一致(code-reviewer:Read, Grep, Glob;data-auditor:Read, Grep, Glob, Write, Bash)。按 `metrix/CLAUDE.md` 第 5 节第 6 条,两次调用的第一句都是固定句(`reviews/tree-939580450907/*_invocation.txt`),调用文字指定当前阶段为 `metrix/e1-v1b/`,data-auditor 只写 `metrix/e1-v1b/audit/`(沿用修订 1 的做法)。

## 4. 修订 2 的执行

逐处被替换的原句与替换后的条文:`reports/REVISION_2_CHANGES.md`(33 处编辑:协议 23 处、`TARGET_SPACE.json` 10 处),由 `reports/revision2/make_rev2_changes.py` 把 `rev2_protocol_edits.py`、`rev2_target_edits.py` 应用于 `c7ef183` 的两个文件生成;结果与修订后的文件相同,被删写法的扫描只在第 17 节的修订记录中命中(`reports/revision2/make_rev2_changes_stdout.txt`,RESULT: PASS)。

| 项 | 位置(冻结提交的协议行号) | Executor 自行判断之处 |
|---|---|---|
| 1(第 11c 项的更正) | **第 6.4 节第 5 条(第 201 行)**;**第 10 节“分段执行与提前停止”第 c 款(第 310 行)**;同步:第 9.6 节 NOT_REACHED 的定义(第 295 行)、`TARGET_SPACE.json: iso.method_rule`(第 135 行)与 `segments.method_early_end`(第 262 行) | 第 9.6 节原写“或该方法在主实验中方法内提前结束”即为 NOT_REACHED,会在每个比较点都判 NOT_REACHED,与第 1 项冲突,所以同步改为种子层面的“或 NOT_RUN”(两位审查者都认为必要) |
| 2(H = 12 小时) | 文件头“待决字段”;第 10 节“算力边界”(第 340 行);第 12 节“GPU 累计时间上限 H”(第 372 行,含理由)、t_chk 的规划值、“H 的确定”(第 413 行);第 13 节 ST7、ST11(第 422、423 行);第 15 节(第 456 行起);`TARGET_SPACE.json: gpu`、`pending`、`owner_decisions` | 删去“≤ 25.37 秒”;H = 12 小时下 E 等于界限的 t_chk 写精确分数 41612264124221673 / 1342400000000000 秒 = 30.998408912… 秒,向下舍入到 0.01 秒为 **30.99 秒**(E(30.99) = 10.49804… 小时 ≤ 10.5;E(31.00) = 10.50037… 小时 > 10.5);H = 10.5 小时的旧值记为 25.3667 / 25.36 秒。第 V 节自查表第 3 行与第 0 节末项随之同步 |
| 3(种子顺序) | 只在第 17 节记一行;条文不改 | — |
| 4a | 第 14 节“提前结束”末句:“以上三种情形” | — |
| 4b | 第 14 节情形 (c):“有种子为 NOT_REACHED 或 NOT_RUN” | — |
| 4c | 第 6.8 节第 2 条;第 9.6 节 | 写明“L 为 EXCLUDED 时只有 A 的三个种子,L 的种子仍记为 NOT_REACHED,原因 EXCLUDED”,避免 EXCLUDED 与 NOT_RUN 冲突;另写“ST21 时另记停止码 ST21”(code-reviewer 记为超出原文的小增补,D2-3) |
| 4d | 第 10 节第 a 款:段 T 在正式运行之前、不属于正式运行;段 1 至段 7 属于正式运行;`TARGET_SPACE.json: segments.order`、`segments.formal_run` | — |
| 5 | 标题去掉“(草案)”;状态行 PROTOCOL_FROZEN;第 0 节冻结标签一行;第 17 节补入修订 1 的提交与时间,新增修订 2 第 1–4 项与冻结共 5 行;`TARGET_SPACE.json` 的 `version` v1b、`status`、`frozen` | 第 R 节修订总表不改(修订 2 改动的每一节在 R 表中都已列为“替换”或“改动”,指令限定 5 项;理由写在第 17 节,code-reviewer 认为可以接受);三个复制的 JSON 不改(其 v1 字段按第 0 节是 v1 的记录) |

第 4 项的出处:指令写“修订 1 报告第 7 部分第 4 条”,这四处措辞实际在 `reports/REVISION_1_REPORT.md` 第 8 部分第 5 条;第 17 节按登记号引用 C1-1、C1-14、C1-13、C1-2(D2-15)。

## 5. 数字与规则的独立核对

- **第 2 项的数字**:data-auditor 从第 12 节的公式行解析常数,用精确有理数重算(`audit/da_rev2_r1_a_numbers.py`,stdout `audit/da_rev2_r1_a_numbers_stdout.txt`):E(25) = 9.102037478433 小时,E(30) = 10.267315256211 小时;H = 12 小时时 t_chk = 41612264124221673/1342400000000000 秒 = 30.998408912560841… 秒,向下舍入 30.99;H = 10.5 小时时 25.366704502548922… 秒,向下舍入 25.36;协议与 `TARGET_SPACE.json` 中写出的数字全部一致(mismatches: 0),写出的小数都是截断。Executor 的 `reports/authoring/compute_estimate_v1b.txt` 第 72–78 行给出相同的值。
- **第 1 项的规则**:data-auditor 用自己在修订 1 写的判定程序(原样复制并逐字比对,重现修订 1 的输出)与按冻结条文改写的程序比较(`audit/da_rev2_r1_b_stoprules.py`,stdout `audit/da_rev2_r1_b_stoprules_stdout.txt`):最后一个种子 303 触发、三个种子在 0.70 都 REACHED 时,该方法在 0.70 可比较(场景 S7、S7n、S7L);第 1 或第 2 个种子触发时有 NOT_RUN,在 0.70 不可比较(S1c、S2、S2b–S2d、S3、S4、S4b);ST21 时 A、L 的种子为 NOT_RUN,L 为 EXCLUDED 时只有 A;终止前核对的分类在 3180 / 3180 与 150464 / 150464 个情形中都唯一。与修订 1 程序的差异只有 K1、K2(303 触发后 0.70 的可比较状态与 TEST 清单)与 K3(第 4c 项的标签),UNEXPECTED 0;停止码、主比较族、最终状态与 0.80 的状态没有改变。
- **改动范围**:`audit/da_rev2_r1_d_scope_stdout.txt`:`metrix/e1-v1b/` 以外没有改动;协议与四个 JSON 中的 64 位十六进制串与 `c7ef183` 相同。`TARGET_SPACE.json` 的 51 个叶子路径改动全部归到指令的各项(`audit/da_rev2_r1_c_files_stdout.txt`:`unmapped: []`)。

## 6. 冻结提交与 PROTOCOL_FROZEN 的证明

- 冻结提交相对审查过的树只多 18 个新增文件(`reviews/tree-939580450907/` 9 个、`audit/da_rev2_r1_*` 9 个),协议、四个 JSON 与其余交付文件的 blob id 与树 `93958045` 相同(`reports/pushes/final_checks_rev2.txt`)。
- `PROTOCOL_FROZEN` 由 `reports/freeze/make_protocol_frozen.py` 只从 git 对象生成(冻结提交的元数据、五个文件与 v1 协议的字节哈希、`TARGET_SPACE.json` 的 H 与比较点、v1 TEST 从未生成的记录、三个 manifest 中的全部数据与输入哈希;脚本逐字节核对三个复制的 JSON 与 v1 相同)。用入库的脚本重新生成,与提交的文件逐字节相同(`reports/freeze/make_protocol_frozen.txt`)。
- v1 的 TEST 从未生成:冻结提交树中 `metrix/e1-v1/results/selection_freeze_record.json: test_checkpoints` 为空,`metrix/e1-v1/results/` 下没有 `st10_record.json`、`test_evaluation_result.json`、`test_details`、`test_evaluation_marker.json`(生成脚本中断言),并引用 v1 终止前核对(`metrix/e1-v1/audit/termination_check_steps1-9.md`)与 `<work>` 清单(`metrix/e1-v1/results/command_output/work_listing_20261204T075022Z.txt`)。

## 7. 审查

| 审查 | 轮数 | 结论 | 原文 | 其它记录 |
|---|---|---|---|---|
| code-reviewer | 1 | PASS;0 BLOCKER、0 MAJOR、15 MINOR;第 1–5 项正确实现;5 项之外的改动只有随第 2、4d 项的必要同步与 D2-3 的小增补 | `reviews/tree-939580450907/code-reviewer_rev2_r1.md` | 调用文字、输入 diff(`input_diff_c7ef183_to_tree-93958045.patch`)、提取脚本与提取日志在同一目录 |
| data-auditor | 1 | PASS;0 BLOCKER、0 MAJOR、1 MINOR(R2-1)(只作参考,`metrix/CLAUDE.md` 第 10 节) | `reviews/tree-939580450907/data-auditor_rev2_r1.md` | 脚本与完整 stdout `audit/da_rev2_r1_{a_numbers,b_stoprules,c_files,d_scope}{.py,_stdout.txt}`;运行后的 `git status` `audit/da_rev2_r1_git_after.txt` |

两份原文都由 `reviews/tree-939580450907/extract_final.py` 从 subagent 转录中原样写出(其 hand-back 调用的 `message` 参数),没有改写或摘要。code-reviewer 只有 Read、Grep、Glob,没有运行 git 或脚本;它列为“未验证”的暂存树与工作区是否相同,由 data-auditor 第 C、D 部分(`git cat-file` 与 `git diff --cached`)与 `final_checks_rev2.txt` 核对。两次审查同时在后台运行。

## 8. 事件与偏差(如实列出)

1. 提取审查原文的脚本第一次运行取了 code-reviewer 转录中最后一段普通文字(26 个字符,不是报告),因为报告是经 hand-back 调用交回的;改为取 hand-back 调用的 `message` 后重新写出,提交前已核对(15 条 MINOR、末行“结论:PASS”)。第一次错误的输出被覆盖,没有入库;入库的是改正后的脚本与两份提取日志。
2. 审查进行中,会话的停止钩子要求提交并推送未提交的改动。暂存树已带冻结状态,而冻结只能在审查无 BLOCKER 之后执行,所以在两份审查返回之前没有提交。
3. 在冻结之前,为试运行 `make_protocol_frozen.py`,用 `git commit-tree` 在暂存树上建了一个不在任何分支上的提交对象 `30e783431293a25d24e703913979a30276ccc53f`(没有推送,不属于历史,只在本地对象库中)。
4. `PROTOCOL_FROZEN` 引用的 `reports/freeze/make_protocol_frozen.txt` 与 `reports/DEFERRED_MINORS.md` 第 5 节随本报告提交入库(晚于 `PROTOCOL_FROZEN` 的提交;v1 的做法相同)。
5. `PROTOCOL_FROZEN` 写“未修的 16 条 MINOR”,按审查发现计;其中 D2-2 与 D2-16 是同一处,按问题计为 15 处。

## 9. 待 Review Gate / Owner

- Owner:推送标签 `metrix-e1-v1b-frozen`,指向 `cad9de8e594c400083cabffcd99830c94b81f486`(与 v1 的标签相同,用附注标签):

```
git fetch origin metrix-e1-v1b-protocol-v1
git tag -a metrix-e1-v1b-frozen cad9de8e594c400083cabffcd99830c94b81f486 -m "METRIX-E1-V1B protocol v1b frozen (Owner approved 2026-12-05 JST)"
git push origin refs/tags/metrix-e1-v1b-frozen
```

- Review Gate 知悉:D2-1(ST21 或 ST22 触发时 0.70 可能有可比较的方法,TEST 清单仍为空);D2-15(第 4 项出处的部分号);D2-2 / D2-16(第 14 节 (iii) 的 NOT_RUN 字面说法,实现时按第 6.8 节第 2 条读)。
- 本轮登记的其余条目按指令只登记。冻结之后协议文件与四个 JSON 不得再改;任何改动须开新版本并记录原因与时间。
- 下一步是 Implementation Task Order(协议第 16 节)。本轮没有开始实现,没有训练或评测。
