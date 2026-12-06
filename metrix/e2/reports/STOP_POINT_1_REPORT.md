# METRIX-E2 修订(唯一一次)、冻结、实现:停点 1 报告

**状态:停点 1(Owner 消息 B 部分第 2 项)。协议没有冻结。** data-auditor 第 2 轮的结论为 BLOCK,按「第 2 轮之后仍有 BLOCKER:不冻结,原样报告,停下」处理:没有冻结提交、没有 `metrix/e2/PROTOCOL_FROZEN`、没有标签命令、没有开始 C 部分(实现)。

- 消息原文:`metrix/e2/tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md`(证据提交 `650a1abb4ccb8806d215ed58dfce6c94a7ef27a0`;收到时间 2026-12-06 06:58:33 UTC)
- 运行环境:Claude Code 远程云容器(主机名 `vm`),仅 CPU;没有下载或加载模型权重,没有训练,没有生成或读取 TEST。
- 分支 `metrix-e2`;只做普通推送,没有 force push,没有推送标签,没有经 PR。

## 1. 提交

| 提交 | 内容 |
|---|---|
| `650a1abb4ccb8806d215ed58dfce6c94a7ef27a0` | Owner 消息原文(证据提交) |
| `06447e6e43bcdf9a84c380adb80a6c912bc68838` | 修订后的协议与四个 JSON,**与第 2 轮审查的暂存树 `86368d6411847f83fd5581125509c2b7e74390c3` 逐字节相同**;另加第 2 轮的审查记录 `reviews/tree-86368d641184/` 与 data-auditor 的 `audit/da_rv2_d_json.py` 及其完整 stdout。树 `95ef208554365c3bc704f7786d753684c0863a9e`;相对 86368d64 只新增 14 个记录文件(`git diff --name-status 86368d64 95ef2085` 全为 `A`)。不是冻结提交 |
| 本报告所在的提交 | 本报告;`reports/freeze/make_protocol_frozen.py`(为冻结准备的生成脚本,见第 6 节) |

A + B 部分的提交上限 4 个,已用 3 个。推送后 `git ls-remote origin metrix-e2` 为 `06447e6e43bcdf9a84c380adb80a6c912bc68838 refs/heads/metrix-e2`(本报告提交之前)。

提交 `06447e6` 下五个文件的 SHA-256(文件字节;**不是冻结值**):

```
6330a3d4d5217bf380e2cf57a5f5b2451ab1dcc6c33cf4c93ee80c96d860e28c  metrix/e2/METRIX_E2_PROTOCOL.md
4e1676bdd9f1f449742074bfc4fed757c1de62c8bcb97fc0f10c8b999d306b12  metrix/e2/DATA_MANIFEST.json
69acfe5642d2ba79567b5fc74e016394a188b1b273cebc00c8b457daecf3d974  metrix/e2/SPLIT_MANIFEST.json
3fbb42c400dbbd83928e8d804d20f1843a14ff822e3d5c5313db947fde9be10a  metrix/e2/DAMAGE_MANIFEST.json
218da04483c0025d7e1803ba112d262f92df0aa956cba602841f1979b98b69e3  metrix/e2/ARM_SPACE.json
```

**状态字段与事实不符之处(如实说明)**:修订第 8 项把文件头、第 0 节与四个 JSON 的 `status` 写成冻结所需的写法(`PROTOCOL_FROZEN`),第 17 节最后一行写明其条件「修订完成,且审查第 2 轮之后没有 BLOCKER」。这一条件没有满足,所以这些字段现在与事实不符:协议**没有**冻结。因为要「原样报告」,提交 `06447e6` 没有改这些字段。仓库里没有 `metrix/e2/PROTOCOL_FROZEN`,也没有标签 `metrix-e2-frozen`。code-reviewer 第 1 轮最后一条 MINOR 事先指出过这一点。

## 2. 审查的轮次与结论

调用的第一句照 `metrix/CLAUDE.md` 第 5 节第 6 条;每次调用前都比对了仓库文件与已加载定义的 tools 行(`step0_tools.txt`);两轮都先审暂存树、再提交;调用原文与发出文字逐字相同(`*_prompt_check.txt`:EQUAL)。

| 轮 | 审查对象(暂存树) | code-reviewer | data-auditor |
|---|---|---|---|
| 1 | `237cdcf21fd829cad58510fe264714ba5c1da97a` | **PASS**(BLOCKER 0;MAJOR 3:第 1、2 条为 JSON 漏改,第 3 条为不确定的风险;MINOR 14)。`reviews/tree-237cdcf21fd8/code-reviewer_r1.md` | **BLOCK**(D 项 2 处不一致,与 code-reviewer MAJOR 第 1、2 条同两处)。`reviews/tree-237cdcf21fd8/data-auditor_r1.md` |
| 第 1 轮之后的修正 | 只修了上面两处 JSON 字段(实质性 MAJOR / BLOCK);`audit/e2_revision_r2_fix.py`、`audit/e2_revision_r2_fix_stdout.txt`;`reports/REVISION_CHANGES.md` 第 3 部分 | | |
| 2 | `86368d6411847f83fd5581125509c2b7e74390c3` | **PASS**(BLOCKER 0;MAJOR 1:沿用第 1 轮第 3 条,判定不构成 BLOCKER;新 MINOR 5)。`reviews/tree-86368d641184/code-reviewer_r2.md` | **BLOCK**(第 1 轮两处已改对;新发现 1 处不一致,见第 3 节)。`reviews/tree-86368d641184/data-auditor_r2.md`;脚本 `audit/da_rv2_d_json.py`,完整 stdout `audit/da_rv2_d_json_stdout.txt` |

第 2 轮两次调用的时间(UTC,取自子代理记录的首末时间戳):code-reviewer 07:27:34–07:34:09;data-auditor 07:27:34–07:35:39(2026-12-06)。

## 3. 第 2 轮之后仍在的 BLOCK(原样)

data-auditor 第 2 轮 D'5:`ARM_SPACE.json` 的 `reported_values[8].value`(TEST 项)与第 10 节一致,但对照第 14 节(「报告清单为 `ARM_SPACE.json: reported_values`」)与第 8、9 节,少列了 3 项协议要求在 TEST 上报告的值。审查原文见 `reviews/tree-86368d641184/data-auditor_r2.md`,下面只是摘要:

1. RAG 在 TEST 上的 unread 准确率(协议第 8 节「RAG 在 DEV 与 TEST 上的 Acq1、Acq2 与 unread 的准确率」;`ARM_SPACE.json references.RAG.reported` 为 "Acq1, Acq2, unread accuracy on DEV and TEST")。
2. RAG 在 TEST 上每问检索到的 4 个库序号(协议第 14 节「RAG 的逐 fact Score 与检索结果(每问的 4 个库序号)」)。
3. N 在 TEST 上的逐 fact CB(协议第 9 节「N 另做 TRAIN 闭卷」;T3 含 `Acc_CB(N)`;v1b 第 14 节的逐单位值)。

data-auditor 的理由:冻结后这五个文件不能再改;终止前核对第 (1) 步按这份清单确认字段,第 (2) 步从逐单位值重算汇总值;N 的 TEST 逐 fact CB 若不入库,T3 无法重算。三处在草案中就已如此,修订没有改动这些部分。

**Executor 的核对**(只核对事实,不改变审查结论):协议第 235 行、第 243 行(第 9 节 TEST)与第 385 行(第 14 节)的原文如上;`reported_values[3]`(N on DEV)列了 "per-fact Score and CB",`[4]`(RAG on DEV)列了 "unread; per-question retrieved library indices",`[8]`(TEST)三者都没有列。所述属实。第 2 项在撰写轮已由 code-reviewer 登记为 MINOR CR1-m12(`reports/DEFERRED_MINORS.md`),当时按「协议第 14 节为准」登记未修。

**为什么停**:修订只允许一次,每个审查方最多 2 轮;第 2 轮之后仍有 BLOCK,B 部分第 2 项要求不冻结、原样报告、停下。Executor 不推翻审查结论(`metrix/CLAUDE.md` 第 1、8 节),也不在没有第 3 轮审查的情况下改动将要冻结的文件。

**可选的处理(供 Review Gate / Owner 决定,未执行)**:data-auditor 给出的参考写法是在 `reported_values[8]` 中加入「N also per-fact CB (T3); RAG on TEST: Acq1, Acq2, unread, per-question retrieved library indices, per-fact Score」,并在 `REVISION_CHANGES.md` 登记;协议条文不需要改。data-auditor 另提了一项范围外的参考(不算入结论):第 9 节、第 12 节第 11 步的 TEST 显存前置核对(V1-I35)没有列在任何一项 `reported_values` 中,可一并加进第 7 项。这样的改动超出「唯一一次修订」,须 Owner 批准;改动后的暂存树须再送审查,才能冻结。

## 4. 交 Owner / Review Gate 决定的风险(code-reviewer 第 1、2 轮的 MAJOR)

D1 TEST 的 L6、L8 与 ST10(协议:139、:120、:122、:313;DAMAGE_MANIFEST.json:77)。修订第 4 项规定 D1 TEST 为第 125–199 行「全部使用、不排除」,而 L6、L8 的上限仍为 0。只要这 300 个窗口中有一个含 E2 字符串(L8)或与锚文本共享一个词 13-gram(L6),第 10 步就触发 ST10 → BLOCKED,TEST 不评测,主比较族也没有结果(主比较不用 D1)。这一点在第 10 步解码 test 行之前无法检查。已知的计数都是 0(D1 DEV 400 个窗口 L8(E2)= 0、L6 = 0,`audit/e2_rev_d1dev_check_stdout.txt`;v1b D1 TEST 的排除数为空),但计数为 0 压不住上界;锚文本来自 fineweb-edu,与 D1 的 fineweb 领域同源。code-reviewer 第 2 轮判定这不构成阻止冻结的 BLOCKER,请 Owner / Review Gate 在第 10 步之前明确接受这一风险,或另作规定(冻结之后要改,须按第 11.3 节第 4 条开新版本)。

## 5. 登记未修的条目(修订的两轮审查;原文以审查文件为准)

### 5.1 code-reviewer 第 1 轮 MINOR(14 条;`reviews/tree-237cdcf21fd8/code-reviewer_r1.md`)

| # | 原文位置 | 摘要 |
|---|---|---|
| RV-CR1-m1 | 协议:237;ARM_SPACE.json:242-248 | Z 的检查步固定为 12、24、30,与新的阶段 2「从第 3 步起每 3 步」字面不一致;修订第 7 项已裁定不修。实现时登记为解释(固定 12、24、30) |
| RV-CR1-m2 | 协议:30 | 第 S 节一段仍按旧规则口吻写阶段 2 的粗检与 τ_OS = 0.05;是撰写时的分析 |
| RV-CR1-m3 | 协议:185 | F-rep1 第 240 步、F-rep4 第 360 步的取到次数超出新的 S_max;只是信息 |
| RV-CR1-m4 | 协议:134、:139 | D1 TEST 不再排除与 DEV 窗口 id 相同的窗口;实现时可在第 10 步加只报告计数的核对 |
| RV-CR1-m5 | 协议:343 | 段 T 中阶段 2、3 的检查步固定在第 6、12 步,新的每 3 步与 τ_OS = 0.10 的分支试跑中执行不到;试跑中 Z 只有 12 步、2 次检查 |
| RV-CR1-m6 | ARM_SPACE.json:186 | `"fine_threshold": "1/2 (stage 1 only)"` 数值字段混了注释 |
| RV-CR1-m7 | ARM_SPACE.json:488 | st10 记录一项写 D1 TEST 的 exclusions(E2 不排除),第 125–199 行与 v1b TEST 不相交的核对结果没有列入 |
| RV-CR1-m8 | DAMAGE_MANIFEST.json:71 | `pool_positions` 沿用「pool」的名称 |
| RV-CR1-m9 | REVISION_CHANGES.md:3 对照 :275 | 自述第 7 项「不改条文」,实际第 1.20 处按第 7 项改了第 4.2 节的括注(属第 8 项的同步) |
| RV-CR1-m10 | audit/e2_revision_apply.py:1-3、:10、:195 | shebang 不在首行;绝对路径写死;「恰好一次」在逐步改写后的文本上检查 |
| RV-CR1-m11 | audit/e2_compute_estimate_rev.py:46-57、:121-122 | 预期值的检查次数与两行 S_max 打印为手写常数(审查方已手算核对正确) |
| RV-CR1-m12 | 协议:406 对照 :5 | 第 16 节「不得在本 Task ID 下实现」与三合一消息;实现时由批准文件写明依据 |
| RV-CR1-m13 | 协议:272 对照 :208 | 阶段 2 停止值上限放宽到 0.90 而匹配容差仍为 0.05,MATCH_FAILED 的概率可能上升(未验证;两个数都是 Owner 定的) |
| RV-CR1-m14 | 协议:6;流程 | 状态字段在审查前已写 PROTOCOL_FROZEN,到停点 1 时与事实不符(见第 1 节);修改后须再审 |

### 5.2 code-reviewer 第 2 轮 MINOR(5 条;`reviews/tree-86368d641184/code-reviewer_r2.md`)

| # | 原文位置 | 摘要与说明 |
|---|---|---|
| RV-CR2-m1 | REVISION_CHANGES.md:1196;audit/e2_revision_r2_fix.py:2-3 | 出处项号写错:「只修 BLOCKER 与实质性 MAJOR,其余登记」在 Owner 消息 **B 部分第 1 项**,不是第 3 项。在此更正 |
| RV-CR2-m2 | REVISION_CHANGES.md:1202、:1210 | 「Executor 自查同一处」没有入库的证据。说明:那是本会话中的自查,没有写成入库的记录,按审查规则不作为证据;两处修正的依据是两份审查原文 |
| RV-CR2-m3 | audit/e2_revision_r2_fix_stdout.txt:1-3 | stdout 没有记录命令、主机与时间。补记:命令 `python3 -I metrix/e2/audit/e2_revision_r2_fix.py > metrix/e2/audit/e2_revision_r2_fix_stdout.txt`(仓库根目录),主机 `vm`,输出文件的修改时间 2026-12-06 07:26:17 UTC |
| RV-CR2-m4 | audit/e2_revision_r2_fix.py:84-89 | 先写回 JSON,后检查 REVISION_CHANGES.md 是否已有第 3 部分,顺序不是原子的;一次跑完,不影响结果 |
| RV-CR2-m5 | reports/freeze/make_protocol_frozen.py | 它不在树 86368d64 中,冻结提交不能用 `git add -A`。提交 `06447e6` 只暂存了 `reviews/tree-86368d641184/` 与两个 `da_rv2_*` 文件(第 1 节的核对)。审查附带的两点(文档字符串的项号、`format-local` 的 UTC 标注依赖 TZ)已在脚本中改正(第 6 节) |

### 5.3 data-auditor 的参考项(不算入其结论)

| # | 出处 | 摘要 |
|---|---|---|
| RV-DA1-o1 | data-auditor_r1.md:49 | 算力表预期列逐段取整后相加 4.593,合计行 4.592(逐段取整的结果) |
| RV-DA1-o2 | data-auditor_r1.md:117 | 引用的 Owner 原话「约 0.09 至 0.10」与第一次上升 0.0833;协议同句列了精确值 |
| RV-DA2-o1 | data-auditor_r2.md D'5 | V1-I35 的 TEST 显存前置核对没有列在任何一项 `reported_values` 中(见第 3 节) |

合计:code-reviewer MAJOR 1 条(第 4 节;两轮同一条)、MINOR 19 条(5.1、5.2),data-auditor 参考项 3 条;另有第 3 节的 BLOCK 1 处(3 项)。

## 6. 为冻结准备、没有使用的东西

- `reports/freeze/make_protocol_frozen.py`:从 git 对象生成 `metrix/e2/PROTOCOL_FROZEN` 的脚本(冻结提交的元数据、五个文件与 v1b、v1 冻结文件的 SHA-256、H、主比较族、全部数据与输入哈希)。**没有在任何冻结提交上运行**,仓库里没有它的输出。撰写时为检查输出格式,在本地对一个临时提交(`6bea52584363988e174abd1444bb81625aa868f5`,没有分支或标签指向它,没有推送)做过一次试运行,输出只在会话临时目录。按 code-reviewer 第 2 轮的附带意见,已改正文档字符串的项号(B 部分第 3 项),并让 git 在 `TZ=UTC` 下运行,使标注为 UTC 的时间确为 UTC。随本报告提交,供日后冻结时使用;使用前它仍须按当时的规定送审或核对。
- C 部分没有开始:没有写 `approvals/01_implementation_task_order.md`,`metrix/e2/src/`、`metrix/e2/run_e2.py`、测试与 RUNBOOK 都不存在。等待审查结果期间,Executor 在会话临时目录写过一些实现草稿(没有入库,不是任何交付物,不构成实现的开始);容器回收后即不存在。

## 7. 需要 Owner 做的事

1. 决定第 3 节的 BLOCK 如何处理(例如:批准只改 `ARM_SPACE.json reported_values` 的第 8 项(及第 7 项)、再送一轮审查、然后冻结;或另作规定)。现有指令下 Executor 不再改动这五个文件。
2. 决定第 4 节 D1 TEST 的风险(接受,或另作规定)。
3. 没有需要推送的标签;没有租卡、上机或 TEST 相关的步骤。
