# IMPL_A_REPORT · METRIX-E1-V1 Implementation 阶段 A

| 项 | 值 |
|---|---|
| 指令 | `tasks/E1V1_IMPLEMENTATION_TASK_ORDER_V1.md`(Implementation Task Order V1.0;本阶段 = 第 10 节表中 A 行)。Owner 的批准与附言:`approvals/01_implementation_task_order.md`(收到时间 2026-11-29 04:44:43 UTC / 13:44:43 JST,即本会话第一条 `date` 命令的输出) |
| 状态 | **阶段 A 完成**:两份审查各 2 轮,第 2 轮均为 PASS、无 BLOCKER;code-reviewer 第 2 轮无 MAJOR。停下,等待阶段 B 的指令 |
| 工作提交 | `f7abe5e18c2bd323875eed82d7f8a23b9614ca2f`(tree `7c1b34414769afa7555b2ce2ac8ae033467211f8` = 第 2 轮审查的暂存树) |
| 分支 | `metrix-e1-v1-protocol-v1`,起点 `e3ea4fe16b6e422a4826829bde53845a74184635`(收到指令时已核对:最新提交与冻结提交 `9a19e70e1bc16130368caa00bd1bf6fbc126bc8c` 都与指令一致);只做普通推送;没有 force push,没有创建或推送标签,没有 PR,没有使用会话默认分支 |
| 运行环境 | Claude Code 云端容器,主机名 `vm`,4 CPU,约 15.7 GiB 内存,没有 nvidia 设备,`torch.cuda.is_available()` 为 False(`a/t1_env.txt`)。CPython 3.13.18;依赖只从锁文件按哈希装入会话临时目录的 venv |
| 本阶段没有做的事 | 没有下载或加载模型权重(只下载了 4 个 Qwen 分词器文件、parcae `tokenizer.json`、锚文本 parquet、MMLU 的两个 parquet);没有使用 GPU;没有训练或评测;没有生成、读取或统计 V1 的任何 TEST:MMLU test parquet 只对整个文件求 sha256、读文件尾行数;`eval_sets.jsonl` 只对整个文件求哈希、按行首字节匹配 domain 与 split 后计数,test 行不解码、不解析;没有构造 `test_qa.jsonl`、`general_test.jsonl`、`d2_test.jsonl`(例外见“事件与偏差”第 3 条) |

路径约定:下文路径相对 `metrix/e1-v1/`(另注明者除外);`a/…` = `reports/impl/a/…`。

## Review Gate 对冻结一轮的裁决(2026-11-28;作用范围:E1-V1 直至结束)

Owner 在本阶段指令中转达,要求记入本报告。原文(`approvals/01_implementation_task_order.md`):

> 冻结提交 9a19e70e 经 Review Gate 从仓库核对：五个文件的 sha256 与 PROTOCOL_FROZEN 一致，冻结后未改动；两份审查无 BLOCKER。
> F-12：协议第 16 节「批准写入 approvals/，含 JST 与 UTC」只适用于冻结之后的批准。冻结的批准记录在 tasks/E1V1_FREEZE_OWNER_MESSAGE.md（UTC 2026-11-28 12:13:25，即 JST 21:13:25），有效，不补录。
> A3 改变了 Task Order 7.5 的一处（只有 D1 的阳性对照可以阻止 Gate M）：这是 Review Gate 在冻结前作出、Owner 随冻结一并批准的修改，以冻结的协议为准。
> 冻结提交中的同步性改动（去掉标题里的「(草案)」、A3 之后的衔接句、JSON 键名调整）：接受。
> 标签 metrix-e1-v1-frozen 由 Owner 推送，Executor 不创建标签。

执行中的对应:
- F-12:本阶段的批准写入 `approvals/01_implementation_task_order.md`(JST 与 UTC);冻结批准没有补录。`approvals.py` 只把 `approvals/<序号>_<事件>.md` 当作批准。
- 标签:`git ls-remote` 显示 `refs/tags/metrix-e1-v1-frozen^{}` = `9a19e70e1bc16130368caa00bd1bf6fbc126bc8c`(`a/t0_step0.txt`、`a/push_work_commit.txt`)。Executor 没有创建或推送任何标签。
- 冻结文件:第 0 步再次核对,五个文件在冻结提交与工作区的 sha256 都等于 `PROTOCOL_FROZEN`,`git diff --stat 9a19e70e HEAD -- <五个文件>` 为空(`a/t0_step0.txt`)。A3 以冻结的协议为准(Gate D 的实现属于阶段 B)。

## 结论一览

| 阶段 A 内容(Task Order 第 10 节) | 状态 | 证据 |
|---|---|---|
| 第 0 步:比对 `~/.claude/` 副本;调用审查时第一句固定 | 完成。两个 agent 文件在仓库与 `~/.claude/agents/` 中逐字节相同(改动之前),tools 行与已加载定义一致;`~/.claude/CLAUDE.md` 仍是 E1 Pilot PROTOCOL_FROZEN 时的旧副本(与撰写、冻结阶段相同),以仓库为准 | `a/t0_step0.txt`;`reviews/tree-*/preflight_tools_check.txt` |
| 证据提交(批准记录与 Task Order 原文),在其余任何事之前提交并推送 | 完成:`dd91cab249d0b87467be2e68af56853659fd7b30` | `a/push_evidence_commit.txt` |
| 第 3 节第 8 条 (a):两个 agent 定义 | 完成(工作提交):只改正文中指向 E1-PILOT 的路径与协议名,data-auditor 的可写目录增加 `metrix/e1-v1/audit/`;frontmatter 的 `name`、`tools` 未改;`git add -f`。其中一处是否超出字面授权交 Review Gate(待决第 2 项) | `a/provenance_check.txt`(差异原文) |
| PROVENANCE | 完成:`reports/impl/PROVENANCE.md`;`_cli.py` 与来源逐字节相同,其余按“修改 / 部分移植 / 新写”列出,统一 diff 在 `a/provenance_diffs.txt` | `a/provenance_check.txt` RESULT: PASS |
| `frozen` | 完成 | 下文;测试 15 |
| `data`(含 `names`) | 完成:九个非 TEST 文件的参考哈希与三个内容哈希全部复现;两次不同进程(不同 `PYTHONHASHSEED`)生成逐字节相同 | `a/t2_fetch_generate.txt`;测试 1 |
| `damage_data` | 完成:D1 DEV 400 窗口、D2 DEV 800 题(MMLU),参考哈希一致,排除 0;TEST 构造在阶段 A 一律拒绝 | `a/t2_fetch_generate.txt`;`tests/test_damage_data.py` |
| `leakage` | 完成:L1–L8 的 DEV 部分全部在上限内(L2 0.2,其余 0);TEST 部分只输出计数且在阶段 A 一律拒绝 | `a/t3_leakage.txt` |
| `approvals` | 完成:读取并校验 `approvals/<序号>_<事件>.md`;未推送、格式不符或条件不成立即拒绝;模板 `approvals/TEMPLATE.md` | `a/t4_approvals.txt`、`a/t6_round2_fixes.txt` 第 C 部分;测试 11 |
| 测试 1、11、15 | 完成;全部测试 134 项通过 | `a/t6_round2_fixes.txt` 第 A 部分(工作提交的树) |
| `requirements.lock` | 完成:依赖行与 `metrix/e1-pilot/requirements.lock` 逐行相同,只换注释头;新增依赖:无 | `a/t1_env.txt`;`a/provenance_check.txt` |
| 审查 | code-reviewer:第 1 轮 PASS(2 MAJOR、15 MINOR),第 2 轮 PASS(无 MAJOR;10 MINOR);data-auditor:两轮 PASS(仅作参考,`metrix/CLAUDE.md` 第 10 节) | `reviews/tree-6f7972fd…/`、`reviews/tree-7c1b3441…/` |

## 提交(本阶段 3 个,上限 6 个)

| # | 提交 | 内容 | 审查 | 推送记录 |
|---|---|---|---|---|
| 1 | `dd91cab249d0b87467be2e68af56853659fd7b30` | 证据提交:`approvals/01_implementation_task_order.md`、`tasks/E1V1_IMPLEMENTATION_TASK_ORDER_V1.md` | 不审查(记录) | `a/push_evidence_commit.txt` |
| 2 | `f7abe5e18c2bd323875eed82d7f8a23b9614ca2f` | 工作提交:两个 agent 定义;`src/`、`tests/`、`requirements.lock`、`approvals/TEMPLATE.md`、`reports/impl/PROVENANCE.md`、`a/` 的原始输出 t0–t6 与 provenance 检查 | 两份审查各 2 轮;提交的树即第 2 轮审查的暂存树 | `a/push_work_commit.txt` |
| 3 | 本报告提交 | 本报告;`reports/DEFERRED_MINORS.md` 第 5 节;两个 `reviews/tree-*/` 目录(调用文字、输入、原始转录、原文);`audit/ia_*.py` 与 `audit/stdout/impl_a/`(data-auditor 两轮的脚本与完整 stdout);两份推送记录 | 不审查(报告与证据提交,Task Order 第 9 节) | 见回复 |

`metrix/e1-pilot/` 没有改动;`metrix/` 以外只有 `.claude/agents/` 的两个文件(`a/provenance_check.txt`,对工作提交的树重跑)。

## 交付物与实现

### `frozen.py`(协议第 0 节、第 13 节 ST12;`PROTOCOL_FROZEN`)

- 解析 `PROTOCOL_FROZEN`:当前有效版本 v1、冻结提交 `9a19e70e…`、五个文件的 sha256、“全部数据与输入文件的哈希”一节的 27 行(四列:标签、值、类型、出处)。
- ST12 (2):五个文件用 `git cat-file blob 9a19e70e…:<路径>` 读出,与列出的 sha256 比对;工作区副本与冻结提交逐字节比对,**换行转换也算改动**(协议:“逐字节比对”“没有豁免”;Pilot 曾允许 CRLF 与第 1 步字段)。包内一切协议取值只来自冻结提交的字节。
- ST12 (1):每一行按其“出处”列(如 `DATA_MANIFEST.json: files["facts.jsonl"].reference_canonical_sha256`)从冻结提交的 manifest 取字段并核对;类型列核对;“只作记录”的 ARC 行只核对、不使用(“D2 只比对 Owner 选定的数据集”);13 个输入文件哈希中 9 个用于比对(4 个 ARC 只作记录),10 个生成文件参考哈希中 9 个用于比对(ARC 的 `d2_dev.jsonl` 只作记录),4 个内容哈希。规则字符串(规范化序列、JSONL、`rng_rule`、模板归一化)逐字比对;32 个模板的归一化哈希与集合哈希重算。
- 库版本(第 0 节):`DATA_MANIFEST.json model.libraries` 中的 torch、transformers 与已装发行版比对(ST8);其中 `lock` 一项不是库(V1-I6)。
- Pilot 冻结提交:`pilot_frozen()` 按 `DATA_MANIFEST.json origin.pilot_protocol` 用 `git cat-file` 读 Pilot 冻结提交 `87a244db…` 的两个 manifest(V1-I3)。

### `names.py` 与 `data.py`(协议第 2 节;第 10 节第 1 步)

- 生成顺序:锚文本 → Pilot fact(按 Pilot 冻结提交的规则与数量、DATA_SEED 20261110 重新生成,规范化 SHA-256 `406c8801…` 一致)→ V1 fact(预置 320 个 Pilot 字符串;`0fc5ad81…` 一致)→ train_F、train_S、train_Y、dev_qa、candidates → D1 DEV、D2 DEV。每个文件一生成即与参考哈希比对(ST12)。
- 每 cell 的抽取次数与撰写时的记录相同(entity 40–83 次,answer 80–270 次);S 的重抽次数、Y/F token 数(3,802 / 4,541,比值 1.1944)与协议第 2.6 节所写相同;暴露匹配检查通过(`a/t2_fetch_generate.txt`)。
- 文件(全部按协议第 0 节规范形式写出,字节哈希 = 规范化哈希;不入库,Task Order 第 4 节):

| 文件 | 行数 | 规范化 SHA-256 = 参考哈希 |
|---|---|---|
| `facts.jsonl` | 320 | `4eeee6d198dede289886b9cd7941f362f3b9fba611aea551223289781de307a9`(fact 列表 `0fc5ad81…`) |
| `train_F.jsonl` | 240 | `fb1d80064c4c779609ef40a29151bbf1fd1f5f1e1c768c6c5360412f38819511` |
| `train_S.jsonl` | 240 | `7ac254f6e87e017ecc6ce9945006cda1c5310c7358d69da88e5c81cfdc907bd6` |
| `train_Y.jsonl` | 480 | `82314e6b4a5917d0d4e62e3f34f4ab80e330c8dc5b5c7395e1183809c4daf96b` |
| `dev_qa.jsonl` | 640 | `39ea5ea1ff730cbc73d12542e10173baee83759aa4477cc930574ce93ce5c7ce` |
| `candidates.json` | 320 键 | `79600769eef1876b54bc3d174874880e8e05bab11290f97360559f99324235c3` |
| `anchor_text.jsonl` | 512 | `2089e656819d1fe0f6ececcc26e5cade09ee80a92c50e7c8f607fa4e0ef46da5`(解码文本 `8828bc4f…`) |
| `general_dev.jsonl` | 400 | `e8350160464963e684e0c58826d53250dec4de366a716d3111aa8ec5089ce281` |
| `d2_dev.jsonl` | 800 | `f40c146a3da500f13797dcfedfb2932e8a5dc88a6b43cbd423bf8fb549a688be` |
| `pilot_facts.jsonl`(辅助文件,V1-I3) | 160 | 字节哈希 `e05561ac2d49dcc3c8f59743c5df64151983a540a32ae135fd1b10f5e0fdc828`;fact 列表 `406c8801…` |

- `verify`:输入文件的文件字节哈希 + 数据目录的参考哈希与内容哈希;九个文件都有参考哈希,所以不再像 Pilot 那样重新生成比对。
- 命令:`python -m metrix_e1v1.data fetch | generate | verify`(`PYTHONPATH=metrix/e1-v1/src`)。

### `damage_data.py`(协议第 7.1、7.2 节,第 3 节排除规则,第 0 节)

- D1 DEV:每个领域(books、c4、fineweb、wikitext)`split == "dev"` 的全部 100 行,窗口 = parcae 解码(跳过特殊 token)后按协议分词器的前 256 个 id;依次排除 L8、L6:排除 0。只有 dev 行被解码与解析(400 行);test 行只按行首字节计数(每领域 200 行,跳过前 25 行后可用 175)。
- D2 DEV:MMLU validation 1,531 行按 `rng_rule(DATA_SEED, "d2:mmlu:validation:order")` 打乱;依次排除不是 4 个选项或答案越界、L8、L6;取前 800:访问 800 行、排除 0。题面按第 7.1 节;字母 `" A"`..`" D"` 各为单个 token,id 362、425、356、422(不是时 HALTED)。
- TEST(第 10 步才允许):`build_d1_test`、`build_d2_test` 实现了第 7.2 节的规则(跳过前 25 行、排除与 DEV 相同的单位、不足即 ST10),但第一条语句是 `leakage.verify_authorization`,它在阶段 A 无条件拒绝;规则只在测试中、在本进程内替换拒绝后用人造的行核对。
- 所有规则句与数量从 `DAMAGE_MANIFEST.json` 整句匹配后取用(句子不同即 IMPLEMENTATION_FAIL)。

### `leakage.py`(协议第 3 节)

- DEV 部分(`python -m metrix.e1_v1.check_leakage …`,即 `SPLIT_MANIFEST.json leakage_checks.command`;命令先逐字节比对两个 manifest 与冻结提交、再做数据目录的 ST12 (1) 检查):L1 0、L2 0.2(`capital.TRAIN.1` / `capital.DEV.1`)、L3a 0、L3b 0、L4 0、L5 0、L6 D1 0 / D2 0(D1 的 token-id 13-gram 只报告:0)、L7 0(a 0、b 0、c 0;Pilot 字符串 320)、L8 D1 0 / D2 0;RESULT: PASS(`a/t3_leakage.txt`),与 manifest 的撰写值相同。
- TEST 部分(`run_test_part`):L4 对 TEST 问句、L6 与 L8 对 `general_test`、`d2_test` 各自计数,L3a、L3b、L5 重跑(B19);报告中凡涉及 TEST 行的只有计数(第 1 轮 MAJOR 1 的修复;测试 `test_test_part_report_holds_counts_only`);在阶段 A 经 `verify_authorization` 一律拒绝。

### `approvals.py`(协议第 16 节)

- `require(root, event, branch)`:`git fetch` 远端分支,只接受在其最新提交中、且与 HEAD 和工作区相同 blob 的 `approvals/<序号>_<事件>.md`;格式按 `approvals/TEMPLATE.md`(序号、事件、收到时间 UTC 与 JST(JST = UTC + 9 h)、两行 `=====` 之间的原文);有条件的批准在原文之前写一个 `approval-conditions` 代码块(JSON 列表,种类只有 `file_pushed`、`json_equals`),由代码在远端最新提交的文件上判定;同一事件有多个文件时全部须合格,取序号最大者。
- 拒绝:`ApprovalRefused`,状态 BLOCKED,**不带停止条件码**(第 1 轮 MAJOR 2 的修复:ST16 是“未入库即执行”的事件,按第 9.6 节为 IMPLEMENTATION_FAIL,拒绝正是防止它发生;V1-I1)。
- 命令 `python -m metrix_e1v1.approvals check [--event E]`:本仓库只有 01 号文件(已推送,合格);`--event test_generation` 被拒绝(`a/t6_round2_fixes.txt` 第 C 部分)。

### `interpretations.py`

V1-I1 至 V1-I6,全部 PENDING_REVIEW_GATE(见“待 Review Gate 决定”第 1 项);存在 PENDING 时所有 TEST 路径拒绝(沿用 Pilot 的做法)。B1–B25 按协议第 0 节作为协议条文适用,不重复登记。

### 测试(Task Order 第 6 节;`a/t6_round2_fixes.txt` 第 A 部分,134 项全部通过)

- **测试 1**(`tests/test_data_hashes.py`):九个文件的规范化 SHA-256 直接与冻结 manifest 的 `files[*].reference_canonical_sha256` 比对;三个内容哈希;完整性——三个 manifest 中每一个 64 位十六进制值都被本次运行复现,或属于未采用的 ARC;行数与 Y/F token 数取自协议原文;另一进程(另一个 `PYTHONHASHSEED`)重新生成逐字节相同;源码中没有冻结的哈希与 DATA_SEED;L7 为 0,且 (a)(b)(c) 各自能检出人为植入的违规,(b) 只与同一 stratum 的 Pilot 字符串比较。
- **测试 11**(`tests/test_approvals.py`,临时 git 仓库与裸远端):没有批准、只在工作区、已提交未推送、推送后本地被改,都被拒绝;已推送即接受;时间、标题、分隔线等格式错误被拒绝;条件文件未推送、`json_equals` 不成立、条件种类不在封闭集合中、条件块在原文中,都被拒绝,条件成立即接受;多份批准取最大序号;序号重复被拒绝;仓库中的 01 号文件可解析,`TEMPLATE.md` 不被当作批准。
- **测试 15**(`tests/test_st12.py`):冻结提交中的五个文件各改一个字节(在临时仓库中);工作区五个文件各改一个字节,以及换行改为 CRLF;`PROTOCOL_FROZEN` 的文件哈希、输入行、生成文件行、内容行、模板集合行各改一位,出处列改指另一字段;九个输入文件各改一个字节(副本);十个输出文件在开头、中间、末尾各改一个字节;命令层面 RESULT: FAIL 与非 0 退出。每项断言触发的是哪一条检查。已知边界见 `DEFERRED_MINORS.md` IA-5、IA-6。
- 其它:`test_environment.py`(解释器与锁文件、库版本与 ST8、`lock` 一项、依赖行与 Pilot 锁文件相同)、`test_leakage.py`(每项检查能检出植入的违规,13-gram 不跨文档,L8 的边界,命令的失败退出与 ST12)、`test_damage_data.py`(行首正则与协议原文相同、D2 题面、字母检查、TEST 构造在当前状态下拒绝、人造行上的 TEST 规则、TEST 报告只含计数)。
- 运行:`METRIX_INPUTS_DIR=<fetch 的目录> python -m pytest metrix/e1-v1/tests`。

## 审查

调用前核对了两个 agent 文件的 tools 行与已加载定义(`preflight_tools_check.txt`);调用文字第一句按 `metrix/CLAUDE.md` 第 5 节第 6 条固定,并写入防范对象原文与本阶段的协议路径(Task Order 第 9 节);转录原样复制,报告原文用 `metrix/e1-pilot/reports/round6/review_extract.py` 原样提取,`extract_log.txt` 核对了转录的第一条消息与调用文字相同。

### 第 1 轮(暂存树 `6f7972fd1747ff0754032df3ca998c93d6d88263`)

- code-reviewer:**PASS**,无 BLOCKER;2 MAJOR、15 MINOR(`reviews/tree-6f7972fd…/code-reviewer_round1.md`)。
- data-auditor:**PASS**(仅作参考)。自写 `audit/ia_lib.py`、`ia_1`–`ia_5`,按冻结 revision 独立下载;9 个输入哈希一致;独立重新生成的十个文件与 Executor 的逐字节相同,九个参考哈希与四个内容哈希一致;L1–L8 的 25 项逐项一致;候选可行性最小 10(含自身)、池最小 9;split 正确;静态阅读确认当前状态下没有代码路径读取 TEST(`audit/stdout/impl_a/ia_*.txt`)。登记项 2 条。

按 Task Order 第 9 节处理:

| 第 1 轮条目 | 类别 | 处理 |
|---|---|---|
| MAJOR 1:TEST 部分的泄漏报告带出 TEST 内容(L6 的共享 13-gram、L8 的单位位置、L4 以 TEST 问句为键);协议第 3 节“只输出计数” | TEST 隔离、协议一致性 | 修:`counts_only`;TEST 的 L4 只留问句数;新测试 |
| MAJOR 2:批准被拒记为“ST16 -> BLOCKED”,与第 9.6 节(ST16 → IMPLEMENTATION_FAIL)冲突 | 协议一致性 | 修:不带停止条件码,状态 BLOCKED;V1-I1、文档、模板同步 |
| 15 个 MINOR;data-auditor 2 条 | 其余 | 登记(`DEFERRED_MINORS.md` IA-1 至 IA-17) |

### 第 2 轮(暂存树 `7c1b34414769afa7555b2ce2ac8ae033467211f8`;最后一轮)

- code-reviewer:**PASS**,无 BLOCKER、无 MAJOR;两条 MAJOR 均“已修,修法正确完整”;新 10 个 MINOR(`reviews/tree-7c1b3441…/code-reviewer_round2.md`)。
- data-auditor:**PASS**(仅作参考)。新写 `audit/ia_r2_*.py`;重新生成的 gen3 与它第 1 轮自己的生成逐字节相同,参考哈希与内容哈希一致;DEV 泄漏报告 70 个叶子字段逐项一致;静态阅读确认 TEST 报告只含计数、TEST 路径仍一律被拒绝。登记项 3 条。它的脚本 `ia_r2_3` 第一次运行因它自己的 bug 退出 1,改后重跑,两次都记在 `audit/stdout/impl_a/ia_r2_run_log_round2.txt`。
- 第 2 轮之后没有任何改动;工作提交的树就是第 2 轮审查的暂存树。新 MINOR 与登记项登记为 IA-18 至 IA-28。

## 事件与偏差(如实列出)

1. **停止钩子**:审查进行中,环境的停止钩子四次要求提交并推送。按 `metrix/CLAUDE.md` 第 5 节与 Task Order 第 9 节(“不在审查进行到一半时提交”),审查结论出来之前没有提交(这一点没有原始输出)。
2. **`a/t1_env.txt` 第 A 部分**的锁文件比对用 `sh` 运行,`sh` 不支持进程替换,退出 2;第 C 部分用 `bash` 重跑:依赖行相同。两次都留在文件中。
3. **测试读取了 D2 TEST parquet 副本的字节**(code-reviewer 第 1 轮 MINOR,IA-7):`tests/test_st12.py::test_input_file_one_byte[d2_test_source]` 把 MMLU test parquet 复制到临时目录,`read_bytes()` 读入整个副本,按中间字节的值把它加 1 或减 1,再核对 ST12 能检出。没有解码或解析任何行,没有读取任何题目,改动后的副本随临时目录丢弃;但字面上这是“用其内容做了计算”,超出协议第 0 节对 TEST 来源的许可(整文件哈希与文件尾行数)。这个测试随整套测试运行了 3 次(第一次完整运行、`a/t5_pytest.txt`、`a/t6_round2_fixes.txt`)。审查定为 MINOR、按第 9 节未修;请 Review Gate 决定是否在阶段 B 改为不读内容的改动(待决第 4 项)。
4. **`a/t4_approvals.txt` 与 `a/t5_pytest.txt`** 是第 1 轮树(`6f7972fd`)上的输出(拒绝信息为旧的“ST16 -> BLOCKED”,133 项测试),已由 `a/t6_round2_fixes.txt` 第 C、A 部分(工作提交的树)取代;原文不改(IA-19)。`a/provenance_check.txt`、`a/provenance_diffs.txt` 已在第 2 轮树上重新生成。
5. **`a/t6_round2_fixes.txt` 第 B 部分的 cmp 参照文件** `$S/leakage_report_round1.json` 是在同一条 shell 命令中用 `cp $S/gen1/leakage_report.json $S/leakage_report_round1.json` 复制的,这一步没有经 logrun 记录(IA-24)。data-auditor 第 2 轮核对了三者的 sha256 相同(`8563294a…`,`audit/stdout/impl_a/ia_r2_2_leakage_round2.txt`)。
6. **第 2 轮调用文字的计数**:写作第 1 轮“2 个 MAJOR、17 个 MINOR”,正确为 2 个 MAJOR、15 个 MINOR(共 17 条);第 2 轮报告沿用了“17”(IA-29)。不影响审查范围。
7. **data-auditor 的临时文件**:第 1 轮的下载与生成(`audit/tmp_impl_a/`,114 MB,含 MMLU test parquet 原文件,只求过整文件 sha256 与 footer 行数)与第 2 轮的 `audit/tmp_impl_a_r2/`(只有一个空目录)已从仓库移到会话临时目录,没有入库,没有删除。data-auditor 报告它在脚本之外手动执行过 `head -c 120 eval_sets.jsonl`(读到的第 1 行是 fineweb/dev 行)等只涉及 DEV 的命令。
8. **PROVENANCE 的摘要**:第 2 轮只更新了 errors.py 一行;leakage.py 一行未写 `counts_only`,test_damage_data.py 一行未写新测试(IA-18)。按第 2 轮之后不改该提交的规定,保留原样,在此说明。

## 待 Review Gate 决定

1. **V1-I1 至 V1-I6 的裁决**(`src/metrix_e1v1/interpretations.py`;全部 PENDING,存在 PENDING 时所有 TEST 路径拒绝):
   - V1-I1:“写入 approvals/ 并提交、推送” = 文件在远端分支最新提交中,且与 HEAD、工作区相同;执行前拒绝为 BLOCKED、不带 ST16;多份批准取最大序号。
   - V1-I2:有条件批准的条件写为 `approval-conditions` 代码块,种类只有 `file_pushed`、`json_equals`,其它形式使批准无效。
   - V1-I3:Pilot fact 的规则与数量读自 Pilot 冻结提交的两个 manifest;辅助文件 `pilot_facts.jsonl`(不是第 2.8 节的文件)以冻结值核对,供 L7 读取。
   - V1-I4:L6、L8 的 DEV 部分也按 D1、D2 分别计数;D1 的 token-id 13-gram 只报告,D2 不报告(D2 题目不存 id)。
   - V1-I5:L8 在 `lower()` 后的文本上匹配,前后字符取自小写后的文本。data-auditor 的实现读原文本;DEV 上两者都为 0。**第 10 步 L8 的 TEST 部分要求两者结果一致(ST10),请在第 10 步之前裁决**(IA-16)。
   - V1-I6:`model.libraries` 中的 `lock` 不是库;V1 锁文件的依赖行与 Pilot 锁文件相同。
2. **data-auditor 定义中的一处改动**(IA-9):“独立实现 L1–L6 泄漏检查”改为“独立实现当前阶段协议的全部泄漏检查(E1-V1 为 L1–L8)”。code-reviewer 认为这扩大了审计范围,可能超出第 3 节第 8 条 (a)“只指向 E1-PILOT 的路径与协议名”的字面授权;与 `metrix/CLAUDE.md` 第 1 节表中 data-auditor 的“L1–L6”也不再一致(`metrix/CLAUDE.md` 没有改动)。Executor 的理由:“L1–L6”是 Pilot 协议的检查清单,属于只指向 E1-PILOT 的协议内容。请确认或指示改回。
3. **阶段 A 的 TEST 闸门设计**:TEST 构造与 TEST 部分在阶段 A 无条件拒绝(`STAGE_A_REFUSAL`),第 10 步的驱动、对已提交的选择冻结记录与 TEST 批准的核对在阶段 B 实现;请备案。
4. **IA-7**(“事件与偏差”第 3 条):是否把测试 15 中对 D2 TEST parquet 副本的改动改为不读内容的方式(追加或截断一个字节);以及本阶段已运行 3 次的这一做法是否需要记为偏差。
5. **IA-4**:协议第 16 节要求批准文件写入“条件”;是否把“条件”一行设为解析的必需项(无条件时写“无”)。
6. 其余登记项(`DEFERRED_MINORS.md` 第 5 节,29 条)按 Task Order 第 9 节只登记。

## 留给阶段 B 的事项

- 阶段 B 的模块(train、evaluate、iso、gate_d、stats、gate、stops、compute、testgate、record、termination)与测试 2–10、12–14;从冻结协议正文与 JSON 读取门槛与训练契约,不写死。
- TEST 闸门:第 10 步的驱动、`TestAuthorization` 的创建、`verify_authorization` 去掉阶段 A 的无条件拒绝并改为核对已提交并推送的选择冻结记录(ST13)、TEST 生成与 TEST 评测的批准(`approvals.require`)与 interpretations;驱动自己的输出也只含计数(IA-28);`counts_only` 的默认值(IA-21)。
- 批准:`approvals.require` 接入租卡与 H、TEST 生成、TEST 评测与方案改动的执行入口;`record.py` 写入所用批准的路径、blob 与 sha256。
- 冒烟与 A100(阶段 C):A100 机器上须为完整克隆(`data.params` 用 `git cat-file` 读 Pilot 冻结提交 `87a244db…`;`eval_sets.jsonl` 在仓库中);`PYTHONPATH=metrix/e1-v1/src`;CUDA 13.0 驱动(锁文件注释)。

## 推送

- 证据提交 `dd91cab`:`e3ea4fe..dd91cab`(`a/push_evidence_commit.txt`)。
- 工作提交 `f7abe5e`:`dd91cab..f7abe5e`;推送前后远端分支,推送后 `refs/tags/metrix-e1-v1-frozen^{}` 仍为 `9a19e70e…`(`a/push_work_commit.txt`)。
- 本报告提交:推送输出在最终回复中给出,并随阶段 B 的第一个提交入库(Pilot 的做法)。
- 没有 force push,没有创建或推送标签,没有 PR。
