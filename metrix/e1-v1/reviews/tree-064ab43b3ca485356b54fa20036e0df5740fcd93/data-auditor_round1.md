# data-auditor round 1, staged tree 064ab43b3ca485356b54fa20036e0df5740fcd93 (stage C, first work commit)
# raw transcript: data-auditor_round1_transcript.jsonl; invocation text: data-auditor_round1_prompt.txt; scripts metrix/e1-v1/audit/ic_*.py, full stdout metrix/e1-v1/audit/stdout/impl_c/
---
data-auditor 第 1 轮审计结果：暂存树 064ab43b3ca485356b54fa20036e0df5740fcd93（HEAD ed19e5c，分支 metrix-e1-v1-protocol-v1）

结论先说：要求核对的 5 项全部一致。但另外发现一个已存在的 MAJOR 问题（F-1）：根目录 .gitignore 第 25 行 `runs` 会忽略冻结路径 `results/runs/<run>.json`。这一条在我自己的脚本中复现为不一致（ic_6 RESULT: FAIL），所以总结论是 BLOCK。BLOCK 只因 F-1。

**运行环境**
- 主机 `vm`，CPU only（nvidia-smi 不存在，`torch.cuda.is_available()` 为 False）。
- venv 的 python 3.13.18、torch 2.11.0+cu130、transformers 5.22.2。
- 没有加载分词器，也没有加载任何模型权重。用的是我自建的随机初始化 Qwen3 小模型（vocab 96，hidden 16，1 层）。
- 没有生成、读取或统计 V1 的 TEST。MMLU test parquet 只调用了 os.stat 取文件大小。
- 真实仓库只做只读的 git 操作（`GIT_OPTIONAL_LOCKS=0`），没有访问 GitHub 远端。
- 临时仓库都放在 scratchpad/ic_audit 下：由真实仓库本地克隆而来，暂存树作为一次提交，带真实冻结提交 9a19e70e 的历史。裸远端路径为 `…/leotree2020/OpenMythos.git`，稀疏检出（只检出根目录文件和 metrix/e1-v1），所以 TEST 来源文件不会落盘。
- Executor 的包只作为被测对象导入（C1 裁决第 5 项）。所有预期值由我的代码算出，没有 import 或复制 Executor 的检查代码与测试代码。

**脚本与完整 stdout**
- 脚本目录：`/home/user/OpenMythos/metrix/e1-v1/audit/`
  - ic_lib.py、ic_tg.py、ic_0_object.py、ic_1_interp_gate_m.py、ic_2_ib24.py、ic_3_ib47.py、ic_4_runner.py、ic_4_testpaths.py、ic_5_termination.py、ic_6_runs_ignored.py、ic_run_all.sh
- 完整 stdout：`/home/user/OpenMythos/metrix/e1-v1/audit/stdout/impl_c/`，每个脚本一个 `<脚本名>.txt`，另有 ic_run_log.txt（命令、退出码、环境）。
- 运行命令：`sh metrix/e1-v1/audit/ic_run_all.sh <venv python> <inputs>`
- ic_run_log.txt 原文摘录：
```
ic_0_object.py -> exit 0; RESULT: PASS
ic_1_interp_gate_m.py -> exit 0; RESULT: PASS
ic_2_ib24.py -> exit 0; RESULT: PASS
ic_3_ib47.py -> exit 0; RESULT: PASS
ic_4_testpaths.py -> exit 0; RESULT: PASS
ic_5_termination.py -> exit 0; RESULT: PASS
ic_6_runs_ignored.py -> exit 1; RESULT: FAIL
```

**第 0 项：审查对象（ic_0，7 OK / 0 FAIL）**
- `git write-tree` = 064ab43b；工作区与暂存区相同。
- 23 个改动全部在 metrix/e1-v1/ 下，没有一个在 audit/ 下。
- 我自己生成的 `git diff --cached HEAD`（src、tests、PROVENANCE.md）与 review_input_round1_code.diff 逐字节相同：82646 字节，sha256 2a0e8ea0…。
- tree_round1.txt 等于该树中 metrix/e1-v1/ 下除 reviews/ 和 audit/stdout/ 以外的 188 个文件。
- 与 Executor 一致。

**第 1 项：解释的状态与 V1-I25（ic_1，20 OK / 0 FAIL）**
- 预期的来源：
  - 状态文本取自 IMPL_C_OWNER_MESSAGE.md 第 1 项的「ACCEPTED（Review Gate 2026-11-29）」。
  - 百分位来自协议第 8 节（95% = 2.5/97.5）、第 9.4 节「各用 97.5% CI(第 1.25 与 98.75 百分位)」，以及「每个方法自身的损伤…报告 95% CI」。
  - CI 由我自己的 bootstrap 重算：`rng_rule(BOOTSTRAP_SEED=20261130, purpose)`，B=10000，D1 在域内按 books、c4、fineweb、wikitext 的顺序重抽，D2 不分层，百分位按 B11。
  - iso 夹逼与插值用我自己的精确分数计算。
- 实际：
  - 用 ast 读取 interpretations.py：V1-I1 至 V1-I25 共 25 条，status 全部为该文本，没有 PENDING。
  - 导入后 `pending() == []`，`pending_problem()` 为 None。
  - 用我构造的输入驱动 gate_m：TEST 与 DEV 各 420 次 bootstrap。
    - TEST：`1.25/98.75` 8 次全部相等（L-F、A-F 在 TEST/0.80/D1-diff 上的三个种子和 seed-average）；`2.5/97.5` 412 次全部相等。
    - DEV：420 次全部为 `2.5/97.5` 且相等。
    - 比较的项是 point、ci_low、ci_high（误差 ≤1e-12）、ci_percentiles 和 purpose，不一致数为 0。
  - 对照：同一组重抽值换成另一对百分位，得到的区间都不同，说明这项检查能区分。
- 与 Executor 一致。

**第 2 项：IB-24（ic_2，31 OK / 0 FAIL）**
- 不需要在本进程内替换 interpretations 的检查：现在全部为 ACCEPTED，已断言，未打任何补丁。
- 方法：在 PATH 最前放一个 git 包装器，记录包内调用的每一条 git 命令。我自己的 git 直接调用 /usr/bin/git，不进记录。
- 预期按裁决原文独立得出：标记与结果之间不出现 fetch/pull/push/ls-remote，只核对 HEAD 是否为标记提交。
- begin：fetch 6 次，push 标记；标记提交即 HEAD，也是远端最新提交。标记中的 12 个模型及其 parts 与我推出的清单相同。
- (a) 逐模型核对不访问网络：
  - 远端未变时：verify(session)、require_test_session、claim 共 120 条 git 命令，只有 cat-file、ls-tree、merge-base、rev-parse，没有网络命令。
  - `evaluate_model(split="test")` 通过授权与会话核对后，停在 `formal mode evaluates only on the GPU`。
  - 裸远端改名、远端不可达时：96 条命令，同样没有网络命令，核对全部通过。
- (b) 另一个克隆向远端推送（并在远端删除 02_test_generation.md）之后，逐模型核对仍按标记提交通过。
  - 在标记之上做一次本地提交，则两项核对都被拒绝：`BLOCKED … not 'metrix-e1-v1-protocol-v1' at the TEST marker commit`。
- (c) finish：
  - 远端被移动时，finish 执行 fetch 后拒绝：`BLOCKED: HEAD 20c8544a… is not the latest commit 'ca9fb2b4…'`。没有 push，没有写出结果，HEAD 与远端都未改变。
  - 另一个场景中远端不变，finish 执行 fetch、commit、push，结果提交直接接在标记提交之上。
  - 之后再次 begin 得到 TestAlreadyEvaluated；已结束的会话不再能通过核对。
- (d) 会话之外的 verify：远端不变时 fetch 后通过；远端移动后 fetch 后 BLOCKED；远端不可达时得到 `BLOCKED: cannot fetch`。
- 与 Executor 一致。

**第 3 项：IB-47（ic_3，25 OK / 0 FAIL）**
- 预期：只要 N 的哈希与已推送的 n_dev 记录不对应，begin 都应在写标记之前拒绝。判定依据是：没有标记文件、HEAD 与远端最新提交不变、git 记录中没有 add/commit/push。
- 实际，以下 8 种情形全部在写标记前拒绝：
  - n_dev 记录不存在
  - 已提交但未推送（BLOCKED）
  - 工作区被改动
  - mode 为 smoke
  - kind 不对
  - 没有 state_sha256 字段
  - 记录中是另一个哈希
  - 记录中是大写的同一哈希
  - 另外，传给 begin 的底座哈希与记录不同，也拒绝（报文含 IB-47）
- 两者相等时，begin 通过；标记中 N = n_dev 记录中的值 = 我自己按 B25 算出的哈希。require_test_session 接受该模型，拒绝另一个模型。
- 与 Executor 一致。

**第 4 项：TEST 隔离（ic_4，15 OK / 0 FAIL）**
- 静态检查（diff 新增 326 行）：
  - 17 行涉及读文件或提到 TEST，我逐行归类：冻结文件、ST10 记录与计数文件的 JSON、人造行、不存在的路径。
  - 没有一行打开 eval_sets.jsonl 或 test parquet，也没有使用 read_parquet、pyarrow、load_dataset。
  - src 中 TEST 来源与 TEST 构造函数的引用计数，HEAD 与暂存树相同。
  - 四个 TEST 构造函数的第一条语句都是 verify_authorization。
  - evaluate_model 的 TEST 分支调用顺序为 verify(session) → require_test_session → require_gpu → claim。
- 动态检查：在审计钩子下运行生成器，记录进程打开的每个文件路径。
  - (b1) 真实仓库当前状态（已暂存、未提交）：`RESULT: FAIL`，exit 1，原因是 `uncommitted changes in the code`。只运行了 cat-file、rev-parse、status，没有 fetch。
  - (b2) 暂存树作为提交并推送到临时裸远端：`RESULT: FAIL`，原因是 `TEST path refused: …gate0_record.json is not committed at HEAD`。
  - 两次都没有创建 --out，没有打开任何 TEST 来源或 inputs 目录下的文件，检出目录中也没有写入任何文件。
- 与 Executor 一致。

**第 5 项：termination 的计数文件检查（ic_5，22 OK / 0 FAIL）**
- 预期的来源：
  - 结果树由我按冻结的 DATA_MANIFEST reported_values 自建（21 个 run 名取自 DOSE_SPACE）。
  - 判定规则按 V1-I24「reads both files」：计数文件须对 ST10 记录所列的两个 TEST 文件给出 L6、L8 的 D1、D2 计数。
- 实际：
  - 完整的树得到 PASS，没有问题，唯一的 pending 是 termination_check.*。
  - 以下情形全部 FAIL，而且问题都只来自计数检查：
    - 缺失
    - kind 错误、缺 kind、文件是 JSON 列表、文件不是 JSON
    - 计数不全：缺 D2、缺 L6、L6 与 L8 都缺、字符串、浮点数、bool、多一个键、null
    - 哈希不对应：general_test 不同、d2_test 不同、d2_test 缺失、ST10 记录所列文件不同、ST10 记录没有 files
- 与 Executor 一致。

**额外发现 F-1（MAJOR，按 Task Order 第 9 节属于实质性问题：协议一致性、数据、可复现性）**
- 证据（ic_6，RESULT: FAIL）：
  - `.gitignore:25:runs` 忽略全部 21 个 `metrix/e1-v1/results/runs/<run>.json`，其他 17 个所需路径不受影响。
  - 这个路径同时是冻结的 reported_values 路径、record.KIND_FILES 中的路径，以及 testgate._run_checkpoint 要求已提交并推送的路径。
  - 在临时检出中，`testgate.commit_paths` 提交 run 记录得到 `BLOCKED: staging … failed (… ignored …)`。
  - `git add -A …/results` 会静默漏掉 run 记录。漏掉之后，第 11 步的 test_models 会以 not committed 拒绝。
- 为什么 Executor 的测试没发现：它们用 `git init` 新建仓库，不带这个 .gitignore。Pilot 当时知道这条规则，所以 run 记录放在 training_runs/（pilot.py 注释）。
- 性质：问题在阶段 B 已存在，不是本次 diff 引入的。方向是安全的：不会导致 TEST 被评两次，或在 ST10 不成立时评测，所以不是防范对象意义上的 BLOCKER。
- 修复方向：我在临时仓库验证过，新增 `metrix/e1-v1/.gitignore`，内容为 `!results/runs/`，即可重新纳入并正常 add。或者对这些显式路径用 `git add -f`。另外应补一个带真实 .gitignore 的测试。
- 若 Review Gate 认为 F-1 可以推迟到 run_v1.py 的提交（冒烟演练之前）处理，则第 1–5 项本身为 PASS。

**MINOR（登记）**
- M-1：tests/test_testgate.py 第 96 行的 box fixture 仍在替换 `INT.pending_problem`，模块 docstring 也仍写着「the PENDING check replaced」。现在已无 PENDING，这是遗留，会掩盖 verify 对 PENDING 的调用。
- M-2：termination 的计数检查接受负数计数，也不核对计数文件的 frozen_commit（ic_5 边缘情形均为 PASS）。这两种情况第 10、11 步的 st10_check 会拒绝。
- M-3：IB-47 依赖 n_dev_record.json 有顶层字段 `state_sha256`，但 reported_values 只列了「summary, units」，本树中也还没有写出该记录的代码（run_v1.py 尚未编写）。若不写这个字段，begin 会拒绝（方向安全）。应在 run_v1.py 的提交中补一个测试，把写出方与读取方绑定。
- M-4：V1-I23 的原文仍写「N 的哈希为载入的底座模型的哈希」，没有写 IB-47 的相等核对（test_models 的 docstring 已写）。

**运行后的 `git status --short` 原文**
```
M  metrix/e1-v1/reports/impl/PROVENANCE.md
A  metrix/e1-v1/reports/impl/c/provenance_check.py
A  metrix/e1-v1/reports/impl/c/provenance_check.txt
A  metrix/e1-v1/reports/impl/c/provenance_diffs.txt
A  metrix/e1-v1/reports/impl/c/t0_step0.txt
A  metrix/e1-v1/reports/impl/c/t1_env.txt
A  metrix/e1-v1/reports/impl/c/t2_fetch.txt
A  metrix/e1-v1/reports/impl/c/t3_wc1_pytest.txt
M  metrix/e1-v1/src/metrix_e1v1/approvals.py
M  metrix/e1-v1/src/metrix_e1v1/evaluate.py
M  metrix/e1-v1/src/metrix_e1v1/frozen.py
M  metrix/e1-v1/src/metrix_e1v1/interpretations.py
M  metrix/e1-v1/src/metrix_e1v1/leakage.py
M  metrix/e1-v1/src/metrix_e1v1/stops.py
M  metrix/e1-v1/src/metrix_e1v1/termination.py
M  metrix/e1-v1/src/metrix_e1v1/test_data.py
M  metrix/e1-v1/src/metrix_e1v1/testgate.py
M  metrix/e1-v1/tests/test_damage_data.py
M  metrix/e1-v1/tests/test_gate.py
M  metrix/e1-v1/tests/test_st12.py
M  metrix/e1-v1/tests/test_stops.py
M  metrix/e1-v1/tests/test_termination.py
M  metrix/e1-v1/tests/test_testgate.py
?? metrix/e1-v1/audit/ic_0_object.py
?? metrix/e1-v1/audit/ic_1_interp_gate_m.py
?? metrix/e1-v1/audit/ic_2_ib24.py
?? metrix/e1-v1/audit/ic_3_ib47.py
?? metrix/e1-v1/audit/ic_4_runner.py
?? metrix/e1-v1/audit/ic_4_testpaths.py
?? metrix/e1-v1/audit/ic_5_termination.py
?? metrix/e1-v1/audit/ic_6_runs_ignored.py
?? metrix/e1-v1/audit/ic_lib.py
?? metrix/e1-v1/audit/ic_run_all.sh
?? metrix/e1-v1/audit/ic_tg.py
?? metrix/e1-v1/audit/stdout/impl_c/
?? metrix/e1-v1/reviews/tree-064ab43b3ca485356b54fa20036e0df5740fcd93/
```
- 运行后 `git write-tree` 仍为 064ab43b3ca485356b54fa20036e0df5740fcd93，HEAD 仍为 ed19e5c41cb3…，`git diff --name-only` 为空。
- 暂存的改动和 reviews/ 目录在我开始之前就已存在。我只新增了 audit/ 下的文件；另外 audit/__pycache__/ 下有一个 ic_lib 的 .pyc，被 .gitignore 忽略。

结论：BLOCK
