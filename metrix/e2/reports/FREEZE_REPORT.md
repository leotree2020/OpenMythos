# METRIX-E2 冻结报告(停点 1 的裁决 B 部分第 3 项)

运行环境:Claude Code 远程云容器(主机名 `vm`),只用 CPU;没有下载或加载模型权重,没有训练,没有生成或读取任何 TEST。时间均为 UTC。

## 1. 冻结的结果

| 项 | 值 |
|---|---|
| 冻结提交 | `5d9cd85cc5c48da42571060f4b583b65f3584b1f`(2026-12-06 08:22:51 UTC;树 `afdd4d7b2c9674d25a66a71099bfe8d10a36ba05`) |
| PROTOCOL_FROZEN 提交 | `c5bf6196641dc8ed7a1de6101285f1a6679eab6c`(2026-12-06 08:23:23 UTC):`metrix/e2/PROTOCOL_FROZEN`,由 `reports/freeze/make_protocol_frozen.py` 从 git 对象生成(stdout `reports/freeze/make_protocol_frozen_stdout.txt`;依据中的审查行 `reports/freeze/review_summary.md`);批准原文所在文件写两个:`tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md`、`tasks/E2_STOP1_RULING_OWNER_MESSAGE.md` |
| 冻结提交与审查过的树 | 冻结提交下协议与四个 JSON(以及 `reports/REVISION_CHANGES.md`)的 blob 与确认轮审查的暂存树 `0542dce829e6986331e030f4dd09073a2c5f7b0a` 相同(下面第 4 节的命令输出);冻结提交相对该树只多出确认轮的 12 个审查文件 |
| 标签 | `metrix-e2-frozen`,由 Owner 推送(Executor 不创建、不推送标签)。命令见第 5 节 |

五个文件的 sha256(冻结提交下的字节;`git cat-file blob 5d9cd85…:<路径> | sha256sum`):

```
81d984ce40fefaf7d5e429c93030108c0df419c05bc1f540f525abc108e0726c  metrix/e2/METRIX_E2_PROTOCOL.md
d549533187d5c8eaef934066c1e5cb6e18347a531b53f1660519ea8922bdc65a  metrix/e2/DATA_MANIFEST.json
2b50cd35d6da43faedf51ba2be41242de9da00dc4a312714daff9e12cdbb4bbc  metrix/e2/SPLIT_MANIFEST.json
6050e654b930be5818e962842a17afa33095d06c237f9a6edad8ddefd3f28e4b  metrix/e2/DAMAGE_MANIFEST.json
ca6298d7f4e7666557f50eb50192a009d4e60e295379cd547b29a0b267d7618a  metrix/e2/ARM_SPACE.json
```

- H = 11.0 小时;ST7 = 11.0 小时;ST11 界限 = 0.875 × 11.0 = 9.625 小时(`ARM_SPACE.json: gpu`;协议第 13、15 节)。
- 主比较族(TEST,4 个;98.75% 区间;m_R = 0.05):a. R(终点的 Acq1):F-rep4 − F-seq、F-rep1 − F-seq、A-seq − F-seq(批 1 的 120 条 fact);b. Acq2(终点的 Acq2):F-cons − F-seq(批 2 的 120 条 fact)。

## 2. 审查与结论(A + B 部分)

| 轮 | 对象 | 审查方 | 结论 | 原文 |
|---|---|---|---|---|
| 第 3 轮(补充修订之后,B 部分第 1 项) | 暂存树 `2cb3988e4968d2e3886718b9e3ab00c63f8ffc7c` | code-reviewer | **PASS**(BLOCKER 0;MAJOR 1;MINOR 8) | `reviews/tree-2cb3988e4968/code-reviewer_r3.md` |
| 第 3 轮 | 同上 | data-auditor | **BLOCK**(两条,都只是报告清单缺项:`reported_values` 缺两份实验记录一项;11 项都没有写字段) | `reviews/tree-2cb3988e4968/data-auditor_r3.md`;脚本与 stdout `audit/da_rv3_*` |
| 修正(B 部分第 2 项) | — | Executor | `audit/e2_b2_fix.py`(stdout `audit/e2_b2_fix_stdout.txt`):`reported_values` 11 项各加 `field`,末尾加入实验记录一项;协议第 17 节插入 1 行;`reports/REVISION_CHANGES.md` 第 5 部分。规则与数值都不变 | — |
| 第 4 轮(确认轮,只由提出 BLOCK 的一方) | 暂存树 `0542dce829e6986331e030f4dd09073a2c5f7b0a` | data-auditor | **PASS**(C1–C4 全部一致) | `reviews/tree-0542dce829e6/data-auditor_r4.md`;脚本与 stdout `audit/da_rv4_*` |

每次调用的第一句都是 `metrix/CLAUDE.md` 第 5 节第 6 条的固定句;调用前比对仓库文件与已加载定义的 tools 行,相同(`step0_tools.txt`);调用文字与发出的文字逐字相同(`*_prompt_check.txt`:EQUAL);审查原文由 `reviews/tree-86368d641184/extract_final.py` 从会话记录中原样取出(`*_extract_stdout.txt`)。

## 3. 审查意见的处理(不改冻结文件)

1. **code-reviewer 第 3 轮 MAJOR(审查期间 `reports/freeze/make_protocol_frozen.py` 的工作区被改动)**:按其建议处理。(1) 冻结提交只暂存了审查记录(第 3 轮的记录已在 `0542dce8` 中;冻结提交再加确认轮的记录),协议与四个 JSON 的 blob 与审查过的树相同(第 4 节)。(2) 脚本的改动(写两个批准记录、补充修订的条件、`REVISION_CHANGES.md` 第 4、5 部分)放在 PROTOCOL_FROZEN 提交 `c5bf619` 中;生成后核对:输出写了两个记录、新条件、第 4、5 部分,并由实现的 `frozen_e2.load()` 解析通过(版本 e2、冻结提交 `5d9cd85…`、26 个数据行、五个 sha256 与上表相同)。(3) 是否送审:这个脚本只把 git 对象中的哈希与冻结值写成记录,不是 `metrix/CLAUDE.md` 第 11 节 c 款所列「影响数据、split、候选集、指标、门槛、打分、统计或可复现性的代码」;它生成的 PROTOCOL_FROZEN 中的每个值在执行时都由 `frozen_e2.load()` 按 ST12 (2) 与 git 对象重新核对。因此没有单独送审。
2. **MINOR:协议第 16 节「Review Gate 只审一次,最多要求一次修订,然后冻结」(协议:406)**:这句是撰写时的治理条文。停点 1 的裁决(`tasks/E2_STOP1_RULING_OWNER_MESSAGE.md`)另外批准了一次补充修订,这句在这一点上不再适用;条文不改(冻结之后协议不得再改)。与 `REVISION_CHANGES.md` 4.0 节对 :398、:5 的说明相同。
3. **MINOR:V1-I35 列在 `st10_record.json` 一项下**:实现会把每部分(QA、D1、D2)TEST 与 DEV 的最大批 token 量和判定写入 `st10_record.json` 的 `test_load` 字段(第 10 步计算一次;第 11 步在 TEST 标记之前重算,判定以第 11 步为准,并把第 11 步的值写入 `test_evaluation_result.json`)。
4. **MINOR:D1 TEST 的下限 60 没有可机读字段**:实现从 `DAMAGE_MANIFEST.json d1.test.per_domain` 的整句取 60(`contract_e2.py`,全句匹配),并核对协议第 4.2、11.2 节中的「< 60 → ST10」两处原文。旧的 `audit/da_rv1_*` 脚本是历史记录,冻结后不复用为检查。
5. **MINOR:被排除的窗口逐行写原因**:实现逐行记录原因(L8 或 L6),并按领域分别计数(`damage_e2.build_d1_test`)。
6. **MINOR:两份计数查不出多排**:在 data-auditor 的 TEST 计数指令中,另请其独立计算每个领域的排除数与被排除行的位置(只输出计数与位置),与 `st10_record.json` 比对(写入 RUNBOOK)。
7. **MINOR:`audit/e2_supplementary_revision.py` 的 stdout 没有记录命令、主机和时间**:命令 `python3 -I metrix/e2/audit/e2_supplementary_revision.py`(仓库根目录);主机 `vm`(Claude Code 远程云容器,CPU);stdout 文件的修改时间 2026-12-06 07:51:59 UTC。`audit/e2_b2_fix.py` 同样:命令 `python3 -I metrix/e2/audit/e2_b2_fix.py`,主机 `vm`,stdout 修改时间 2026-12-06 08:10:19 UTC。
8. **MINOR:`review_input_stop1_to_r3.diff` 的基准**:这份 diff 等于 `git diff 529725b 2cb3988e4968d2e3886718b9e3ab00c63f8ffc7c -- metrix/e2`(证据提交 529725b 为基准;sha256 前 16 位 `fb4fdff0c48522ca`,第 4 节的命令输出),也等于以 374fff9 为基准并排除 `metrix/e2/tasks` 的 diff。调用文字写「相对 374fff9」不准确;内容不受影响。
9. **MINOR:「其余 19 条 MINOR」含 RV-CR1-m13**:照抄裁决原文;停点 1 报告第 5 节登记的 19 条中含 m13,m13 已在同一句前半单独裁决(不修)。data-auditor 第 3 轮的观察指出同一点(不含 m13 为 18 条)。
10. **其余 MINOR(ST10 没有逐条列在 `stop_codes` 中等)**:按审查意见不改;实现以协议第 11.2 节为准。
11. **data-auditor 第 4 轮观察第 3 条**:`reported_values` 的 field 是实现必须写出的顶层键;实现与终止前核对按这些键逐项确认(B 部分第 4 项 c)。

## 4. 原始命令输出

```
$ git rev-parse 0542dce829e6986331e030f4dd09073a2c5f7b0a:metrix/e2/<f> <冻结前暂存树>:metrix/e2/<f>
METRIX_E2_PROTOCOL.md 7c322e9aea583fced0b00daea0cf839cf75e73bd 7c322e9aea583fced0b00daea0cf839cf75e73bd SAME
ARM_SPACE.json f11b8f83729942a0b4c97d4a0298897cac153831 f11b8f83729942a0b4c97d4a0298897cac153831 SAME
DATA_MANIFEST.json 428ac9214e6c053bc7e1629bd5453ff58ce2b9c2 428ac9214e6c053bc7e1629bd5453ff58ce2b9c2 SAME
SPLIT_MANIFEST.json a3919d555b23baa863a341211594337c2efbca35 a3919d555b23baa863a341211594337c2efbca35 SAME
DAMAGE_MANIFEST.json e65da77fa196ba17952501d3c606d438751d2063 e65da77fa196ba17952501d3c606d438751d2063 SAME
reports/REVISION_CHANGES.md b94dbedf40373477f794f8adab2f8285a17165fd b94dbedf40373477f794f8adab2f8285a17165fd SAME
$ git diff --name-status 0542dce829e6986331e030f4dd09073a2c5f7b0a afdd4d7b2c9674d25a66a71099bfe8d10a36ba05
A	metrix/e2/audit/da_rv4_c1c4_fields.py
A	metrix/e2/audit/da_rv4_c1c4_fields_stdout.txt
A	metrix/e2/audit/da_rv4_c2_scope.py
A	metrix/e2/audit/da_rv4_c2_scope_stdout.txt
A	metrix/e2/audit/da_rv4_c3_row.py
A	metrix/e2/audit/da_rv4_c3_row_stdout.txt
A	metrix/e2/reviews/tree-0542dce829e6/data-auditor_r4.md
A	metrix/e2/reviews/tree-0542dce829e6/data-auditor_r4_extract_stdout.txt
A	metrix/e2/reviews/tree-0542dce829e6/data-auditor_r4_invocation.txt
A	metrix/e2/reviews/tree-0542dce829e6/data-auditor_r4_prompt_check.txt
A	metrix/e2/reviews/tree-0542dce829e6/review_input_r3_to_fix.diff
A	metrix/e2/reviews/tree-0542dce829e6/step0_tools.txt
$ git commit ... ; git push -u origin metrix-e2
5d9cd85cc5c48da42571060f4b583b65f3584b1f metrix: E2 freeze commit (protocol and four JSON PROTOCOL_FROZEN)
   529725b..5d9cd85  metrix-e2 -> metrix-e2
$ python3 -I metrix/e2/reports/freeze/make_protocol_frozen.py 5d9cd85cc5c48da42571060f4b583b65f3584b1f metrix/e2/PROTOCOL_FROZEN metrix/e2/reports/freeze/review_summary.md
(stdout: reports/freeze/make_protocol_frozen_stdout.txt; exit 0)
$ python -c "...frozen_e2.load(); contract_e2.load(fz)..."   (实现的解析;scratchpad venv,torch 2.11.0、transformers 5.22.2)
e2 5d9cd85cc5c48da42571060f4b583b65f3584b1f 26
contract ok 11.0 (('F-rep4', 'F-seq', 'R', 1), ('F-rep1', 'F-seq', 'R', 1), ('A-seq', 'F-seq', 'R', 1), ('F-cons', 'F-seq', 'Acq2', 2))
$ git commit ... ; git push origin metrix-e2
c5bf6196641dc8ed7a1de6101285f1a6679eab6c metrix: E2 PROTOCOL_FROZEN (freeze commit 5d9cd85cc5c48da42571060f4b583b65f3584b1f)
   5d9cd85..c5bf619  metrix-e2 -> metrix-e2
$ sha256sum review_input_stop1_to_r3.diff; git diff 529725b 2cb3988e… -- metrix/e2 | sha256sum   (前 16 位)
fb4fdff0c48522ca
fb4fdff0c48522ca
```

## 5. Owner 的操作

推送标签(指向冻结提交):

```
git fetch origin metrix-e2
git tag metrix-e2-frozen 5d9cd85cc5c48da42571060f4b583b65f3584b1f
git push origin metrix-e2-frozen
```

冻结之后 Executor 不停下,按 `tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md` C 部分与 `tasks/E2_STOP1_RULING_OWNER_MESSAGE.md` B 部分第 4 项进行实现,到停点 2 停下。
