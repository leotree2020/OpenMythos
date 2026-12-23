数据审计报告：METRIX-E1-V1B 协议草案修订 1，第 1 轮（data-auditor）

所有数值复算与 Executor、协议和 TARGET_SPACE 一致（0 处不一致）。第 11 项的各停止条件都能只凭入库的 (q, a_q) 判定，不使用任何损伤数值。0.90 已不再作为比较点、停止条件或 L 的选择条件出现。所有改动都能归到修订第 1–11 项。三份 JSON 与 v1 冻结版逐字节相同。文字层面有 3 处 MINOR 问题（G1–G3），都能由同一文件的其它条文唯一解读，所以不判 BLOCK。另有一项留给 Executor 报告的说明（预期值比 Review Gate 粗算高 20.9%）。

**运行环境**
- 主机名 vm，Claude Code 云容器，只用 CPU，没有 GPU；Python 3.13.18，只用标准库。
- 没有加载模型权重，没有生成或读取 TEST。
- 审计对象：
  - 暂存树 1154ce89a3b6118c9f118ad4302d08a1894be167
  - 基线 15577d89cfddba7d8522829a4cbc2c651fac2d3f
  - HEAD 98b5dc97813978edc1639640ef158fa5fa117dbf，分支 metrix-e1-v1b-protocol-v1
- 读取方式：被审文件一律用 `git cat-file -p 1154ce89:<path>` 读取。
- 独立性：
  - 四个脚本只 import 标准库，subprocess 只调用 git。
  - 没有 import、调用或复制 compute_estimate_v1b.py、reports/revision1/*.py、audit/v1_curves_selfcheck.py。
  - Executor 的 compute_estimate_v1b.txt、make_rev1_changes_stdout.txt、REVISION_1_CHANGES.md 只当作文本读入比对。
- 写入目录：仓库内的 .claude/agents/data-auditor.md 只列了 e1-pilot 和 e1-v1 的 audit 目录。本次按调用文字和修订第 10 项（V1-22，已接受）写入 metrix/e1-v1b/audit/。
- 本人的信任状态仍为「待验证」，PASS 仅作参考。

## A. 第 3、4、6、7 项的数值复算

- 命令：`cd /home/user/OpenMythos && python3 -I metrix/e1-v1b/audit/da_rev1_r1_a_numbers.py`
- 完整 stdout：/home/user/OpenMythos/metrix/e1-v1b/audit/da_rev1_r1_a_numbers_stdout.txt（316 行，exit 0）

**输入核对（A0）**
- F、A、L 共 9 次运行，每次 10 个剂量点。
- 从 units.qa 重算的 learned Acq 与 acq、units.scores、summary.acq 一致："mismatches 0"。

**第 3 项（A1）**
```
F-seed101 step 180: 41/48 = 0.8542 ; F-seed202 9/10 = 0.9000 ; F-seed303 14/15 = 0.9333
A-seed101 391/480 = 0.8146 ; A-seed202 11/12 = 0.9167 ; A-seed303 407/480 = 0.8479
all six >= 0.80: True; minimum 391/480 = 0.8146 (A-seed101)
```

**第 4 项（A2）**
```
F ... largest rise per 15 steps 19/120 = 0.1583; attained at seed 202 steps 90->120
A ... largest rise per 15 steps 133/960 = 0.1385; seed 202 90->120; seed 303 60->90
fastest v1 rate per 15 steps (F/A): 19/120 = 0.1583; margin 11/120 = 0.0917; ratio 1.5789
fine stage: 0.05 / largest mean rise per 3 steps = 1.5789; ... identical ratio: True
```

**第 6 项（A3）**
- 区间：
  - F101 和 F202：q0∈[105,120]，s_0.70∈(90,120]，s_0.80∈(120,180]，停止∈[123,180]，检查 9..32 次。
  - F303 只有 s_0.70∈(120,180] 不同。
  - A101 和 A303：q0∈[75,90]，s_0.70∈(90,120]，s_0.80∈(120,180]，停止∈[123,180]，检查 17..40 次。
  - A202：s_0.80∈(90,120]，停止∈[93,120]，检查 7..20 次。
- 第 V 节、TARGET_SPACE 和 Executor 的六行都显示 OK。

**第 7 项（A4）**
- t_chk 的 token 模型：
  ```
  QA 78032, closed-book 13288, D1 99557, D2 107377 x 1.3; learned = 58524.0; share 0.1771; t_chk = 20.1344 s
  without D2 padding: share 0.1962, t_chk 22.3090 s; Pilot scaling 21.47 x 58524/70549 = 17.8105 s
  ```
- E 与 H：
  ```
  t_chk 15 / 20.1344 / 25 / 30 s: E = 6.7715 / 7.9681 / 9.1020 / 10.2673 h; 检查占比 51.4 / 58.7 / 63.8 / 67.9 %; min H 8.0 / 9.5 / 10.5 / 12.0
  suggested H = 10.5 h (E/0.875 = 10.4023 h); ST11 bound 9.1875 h; ST11 holds off for t_chk <= 25.3667 s
  ```
- 预期值：
  ```
  expected (L checks upper): F steps 540, F checks 96, A steps 480, A checks 100, L 76/run; E = 26110.1 s = 7.2528 h
  expected (L coarse only):  ... L 16/run; E = 18610.1 s = 5.1695 h
  ```
- 分段（上限 / 预期·L 取上限 / 预期·L 只有粗检）：
  - 段 1：0.6068
  - 段 2：0.6822
  - 段 3：1.0914 / 1.0914 / 0.2580
  - 段 4：1.8653 / 0.9356
  - 段 5：1.9103 / 0.9908
  - 段 6：1.8616 / 1.8616 / 0.6116
  - 段 7：0
  - TEST：1.0844
  - 合计：9.1020 / 7.2528 / 5.1695
- GPU 试跑：1151.7 s = 0.3199 h。
- 磁盘：
  - 完整 checkpoint 30 个 × 6.88 GB = 206.40 GB；L 适配器 8 个 × 0.14 GB = 1.12 GB；合计 207.52 GB。
  - 1.2 × 207.52 = 249.02 GB，向上取到 250 GB。
  - 6.88 GB 来自 6882430879 字节；0.14 GB 来自 34865152 个参数 × 4 字节。
- 比对（A5）：
  - 范围：第 12 节公式常数和估算表、第 15 节、TARGET_SPACE 的 gpu.*、expected、gpu_trial、checkpoint_retention.disk，以及 Executor 文本中的 E 四值、q0 和停止、检查次数、V1 曲线六行、第 3 和第 4 项、COUNTS 常数、DISK、分段表、预期秒数、试跑秒数、t_chk 20.13、界限 25.37。
  - 结果：`MISMATCHES: 0` / `RESULT: PASS`

**与 Executor 是否一致**：一致，没有差异。

**说明**
- **20.13 这一行**：TARGET_SPACE 和 Executor 的 7.968 h 用的是未取整的 20.1344 s。按字面 20.13 s 算是 7.9671 h，相差 3.7 s，两位小数都是 7.97。不算不一致。
- **显示取舍**：恰好落在第 5 位小数为 5 的值，文档用浮点数 '%.4f' 输出，例如 43/160 = 0.26875 显示为 0.2687；四舍五入会是 0.2688。这类值共 10 个，清单在 stdout 末尾。文档内部和 Executor 都按这一约定。
- **第 7 项要求「差异超过 10% 时在报告中写明原因」**：
  - 我的预期值 7.253 h（L 检查取上限）比 Review Gate 粗算上端 6 h 高 20.9%；5.169 h 比 5 h 高 3.4%。
  - 两个预期值相差 2.084 h，全部来自段 3 和段 6 的 L 检查次数假设：(1.091−0.258) + (1.862−0.612) = 2.083。
  - 暂存树中 REVISION_1_CHANGES.md 第 991 行和协议第 12 节写了「L 的检查次数没有 v1 数据，给两个取值」。但检索「粗算」「10%」「5 至 6」没有命中，没有一句话把结果与 Review Gate 粗算比较并写明原因。
  - 这项要求针对 Executor 的最终报告，该报告尚未产生，须在其中写明。这不是数值不一致。

## B. 第 11 项各停止条件能否由入库的 a_q 判定

- 命令：`cd /home/user/OpenMythos && python3 -I metrix/e1-v1b/audit/da_rev1_r1_b_stoprules.py`
- 完整 stdout：/home/user/OpenMythos/metrix/e1-v1b/audit/da_rev1_r1_b_stoprules_stdout.txt（381 行，exit 0）

**(1) 是否要求入库完整的 (q, a_q) 序列（B1）**
- 以下各处全部为 True：
  - 协议：10 a（每段）、10 第 8 步、6.9 记录、14 的逐单位值、6.4 第 9 条（精确 a_q）、10 b（只用 DEV，由程序判定）、13（ST22 之后）。
  - TARGET_SPACE：segments.commit_rule、segments.decisions；reported_values 中 runs 的「per check q, a_q, 240 Scores, q0」、l_selection 的「every check q, a_q, q0, stop, status」、selection_freeze 的「NOT_RUN, ST21/ST22」。

**(2) 自写判定程序**
- 程序组成：
  - `run_schedule`：两段式检查日程。
  - `validate`：校验日程；记录在第 240 步之前中断时标为 INCOMPLETE，不算 NEVER。
  - `seed_status`：按 §6.4 判定 REACHED、NEVER 或 OVERSHOOT，精确分数。
  - `decide`：依次处理段 3–7，包括 L 选择的 R 与取值、10c 方法内提前结束与 NOT_RUN、ST21、ST22、(方法, t) 状态、TEST 清单、最终状态、终止前核对的分类。
- 14 个构造场景。原始输出摘录：
  ```
  S4 F seed 202 NEVER at 0.80 -> F ends early (F-303 NOT_RUN) -> ST21
    F-303: NOT_RUN [method early end: F-202 at 0.80 NEVER]
    A-101..L-303: NOT_RUN [ST21 (F not comparable at 0.80; trigger F-202 NEVER)]
    stop code: ST21; TEST list: []; final status: NOT_REACHED (ST21); termination check: PASS_EARLY_STOP (case a, ST21)
  S6 L EXCLUDED (1e-4 NEVER, 3e-4 OVERSHOOT), A comparable -> no stop
  S7 A-303 fine OVERSHOOT at 0.80 while all A seeds REACHED at 0.70
    method state A: 0.70 NOT_REACHED(method early end, trigger A-303 OVERSHOOT) | 0.80 NOT_REACHED(...)
    stop code: None; TEST list: F x3, L x3 at s_0.70 and s_0.80
  B2c: combinations 3087; invariant violations 0; termination-check cases touching finding G2 20; (method, t) label resting only on 6.4 item 5 'otherwise' (finding G1) 2646
    ST21 -> PASS_EARLY_STOP 2646 | ST22 -> PASS_EARLY_STOP 348 | None -> PASS 33 | None -> PASS_EARLY_STOP 40 | None -> PASS_EARLY_STOP via 10 g/13 (G2) 20
  RESULT: every item-11 stop condition decided from (q, a_q) alone; no damage value used
  ```
- 场景覆盖：
  - 粗检越过 0.70 后 OVERSHOOT（S1、S1b、S1c）、细检 OVERSHOOT（S2）、NEVER（S3）。
  - ST21（S4、S7b）、ST22（S5；S5b 为 A 不可比较且 L EXCLUDED）。
  - 只有 L EXCLUDED 时不停止（S6）、L 选择只剩 1e-4（S6b）。
  - 细检阶段 a_q 回落到 0.50 以下（S8）。

**(3) 不使用损伤数值（B3）**
```
identifiers of damage quantities in the decision functions: []
decisions identical with random damage values attached to every check: True   (14/14 个场景)
protocol text: ST21/ST22/10c 'only a_q (DEV), program, no damage' present: True
```

**无法唯一判定或自相矛盾的文字（B4）**
- **G1 MINOR**：ST21 时 A 和 L 都不运行。
  - 已能判定的部分：§14 (iii) 写了未运行的主实验种子逐条列为 NOT_RUN。(方法, t) 的状态由 §6.4 第 5 条的「否则 X 在 t 记为 NOT_REACHED」判定为 NOT_REACHED。停止码、最终状态和空的 TEST 清单也都已确定。
  - 不完整之处：§9.6 对 NOT_REACHED 的列举定义只含「种子 NOT_REACHED / EXCLUDED / 方法内提前结束」，没有「因 ST21 未运行」。§6.8 第 2 条只为「第 10 节第 c 款」定义了 NOT_RUN 状态及其原因字段。
  - 建议：在这两处补上 ST21 的情形。
- **G2 MINOR**：§14「提前结束」(c) 写作「主实验中发生方法内提前结束……，有种子记为 NOT_RUN」。
  - 触发 10c 的是第 303 号种子、且没有停止码时，没有任何种子记为 NOT_RUN。穷举中有 20 种组合，场景 S7 是其中之一。
  - 按字面读，这时既不是 PASS（§14 写了「且没有方法内提前结束时结论为 PASS」），也不是 PASS_EARLY_STOP，ST17 会禁止终止机器。
  - §10 g、§13 末段和 TARGET_SPACE segments.termination_check 都把所有方法内提前结束归入 PASS_EARLY_STOP，所以结论唯一。这只是措辞上的张力。
  - 建议：把「有种子记为 NOT_RUN」改为说明语（如「未运行的种子记为 NOT_RUN（如有）」）。
- **G3 MINOR**：同一段末句仍写「不属于以上两种情形」，但该段已有 (a)(b)(c) 三种情形。同段的「这三种情形下」和「终止前核对」中的「下一条的三种情形」已经改了。
- **G4 说明**：ST22 时 F 仍可比较。§6.8 第 4 条会把 F 列入 TEST 清单，第 6 条写「此时 TEST 清单为空」。按「此时」读作第 6 条优先，结论唯一。
- **G5 说明**：运行在第 240 步之前中断、又没有出现 a_q ≥ 0.80（崩溃、ST6、ST7）不算 NEVER，由其它停止码处理，不属于第 11 项。
- **G6 说明**：单次检查同时首次越过 0.70 和 0.80 时，a_q − 0.70 ≥ 0.10 > 0.05，所以 0.70 必为 OVERSHOOT（S1b），与 §6.4 一致。

**与 Executor 或草案是否一致**：第 11 项要求的判定都能由程序唯一得出，与 10c、ST21、ST22、「L EXCLUDED 不停止」的条文一致。有差异的只是上面 G1–G3 的措辞。

## C. 0.90 检索、逐节差异与改动归属

- 命令：`cd /home/user/OpenMythos && python3 -I metrix/e1-v1b/audit/da_rev1_r1_c_text.py`
- 完整 stdout：/home/user/OpenMythos/metrix/e1-v1b/audit/da_rev1_r1_c_text_stdout.txt（817 行，exit 0）

**(a) 0.90 检索**
- 检索方式：对暂存树中协议和 TARGET_SPACE 的副本逐行用 Python re 匹配。
  - 主正则：`(?<![\w.])0\.90*(?!\d)`
  - 另加：`9/10 | 432/480 | 三个比较点 | three .*points | 0.70[–-]0.90 | 九成 | 90 ?%`
  - `\bG0\.9\b` 单列。
  - 另查 TARGET_SPACE 中等于 0.9 的数值叶子。
- 协议中的命中（行号与类别）：
  - 27 NEGATION（R 表：「取消 0.90」）
  - 37 GATE-ID ×2
  - 39 RECORD
  - 44 HISTORY（「主实验到 0.90 即停」在同一句中被注明已由修订 1 第 2、3 项取代）
  - 60 DATA/RATIONALE ×3（v1 Acq 值 9/10）
  - 63 RATIONALE ×5（取消 0.90 的理由）
  - 71 DATA ×2
  - 84 RECORD ×3
  - 181 QUOTE/NEGATION ×2（新句：「0.90 不是比较点，也不是停止或选择的条件」）
  - 189 QUOTE（v1 理由条目的标题，只作记录）
  - 271 GATE-ID ×4
  - 288 RECORD ×2（v1「三个比较点」作为理由记录保留）
  - 330 OTHER（ST3：`Acc_CB(F@d0)` < 0.90，属于 Gate 0 的闭卷阈值。修订第 1 项写明「F@d0、P+、Gate 0、Gate D 不受影响」）
  - 346 OTHER（AdamW 的 betas）
  - 472 GATE-ID
- TARGET_SPACE 中的命中：
  - 115 NEGATION（「0.90 is no comparison point」）
  - 141 OTHER（betas）
  - 289 GATE-ID
- 原始输出：
  ```
  TARGET_SPACE numeric leaves equal to 0.9: []
  targets: iso.targets = ['0.70', '0.80']; protocol 6.2 replacement contains 't ∈ {0.70, 0.80}': True
  unclassified occurrences: 0
  ```
- 结论：没有一句把 0.90 用作比较点、停止条件或 L 的选择条件，与修订要求一致。
- 补充：v1 冻结版中出现 0.90 的节都已被替换（6.2、6.3、6.4、10、11、12），或沿用但已处理（9.1 G0.4、9.3、9.4）。

**(b1) 逐节差异（15577d8 → 1154ce89）**
- 两个版本的节键完全相同，共 39 个。
- 有改动的节：header、R、V、1、5、6.1/6.2、6.3、6.4、6.8、6.9、9.1、9.3、9.4/9.5、9.6、10、11、12、13、14、15、17。
- 没有改动的节：0、2、3、4、6、6.5、6.6、6.7、7、7.1、7.2–7.4、7.5、7.6、8、9、9.2、9.7、16。
- 这份清单与 §17 中 Executor 自己写的改动节清单一致：文件头「记号」，R、V，1、5，6.2、6.3、6.4、6.8、6.9，9.1、9.3、9.4、9.6，10–15，17，TARGET_SPACE。

**(b2) 逐 hunk 归属**
```
header#1 -> 11; R#1..R#8 -> RECORD; V#1 -> 1,4,6,7; V#2 -> 1,3,4; V#3 -> 1,4,6; V#4 -> 1,3; 1#1 -> 2,3,4; 5#1 -> 4;
6.1、6.2#1,#2 -> 1; 6.3#1 -> 1,2,3,4; 6.4#1 -> 1,4; 6.4#2 -> 3; 6.4#3 -> 11; 6.4#4 -> 1,4; 6.8#1 -> 5,11; 6.8#2 -> 11;
6.9#1 -> 5; 9.1#1 -> 2,3; 9.3#1,#2 -> 1; 9.4、9.5#1 -> 1; 9.6#1 -> 5,11; 10#1 -> 11; 10#2 -> 9; 10#3 -> 2,3,4,11; 10#4 -> 9;
11#1 -> 2,3; 11#2 -> 4; 11#3 -> 2,3,11; 11#4 -> 11; 11#5 -> 3; 12#1..#8 -> 7 (#3,#7 also 11; #8 also 9,11);
13#1,#2 -> 9; 13#3 -> 11; 14#1 -> 11; 15#1 -> 7; 15#2 -> 1,2,3,4,7,9; 17#1 -> RECORD
```
- RECORD 指 R 表和 §17 的修订记录行。§17 这一行只记录第 10 项的裁决，原文为「只记录，不改条文」。
- 没有超出第 1–11 项的改动。

**(b2t) TARGET_SPACE 叶子路径差异**
```
top-level keys added: ['segments']; removed: []; changed leaf paths without attribution: 0
```

**(b3) 完整性声明的独立验证**
- 方法：解析 REVISION_1_CHANGES.md 中的 106 条「原句 / 替换后」编辑，应用到 15577d8 的版本上。
- 原始输出：
  ```
  parsed edits: 106; numbers 1..106 consecutive: True
  METRIX_E1V1B_PROTOCOL.md: 74 edits; missing []; not unique []; base 700829fa... -> 3b94a149...; tree 3b94a149...; equal
  TARGET_SPACE.json: 32 edits; missing []; not unique []; base 13a929ae... -> 0713a382...; tree 0713a382...; equal
  Executor stdout ... 74 / 32 edits, applied == tree True (与我的结果相同)
  per-item table: {1: 13, 2: 12, 3: 21, 4: 15, 5: 9, 6: 2, 7: 12, 8: 3, 9: 9, 10: 1, 11: 22}; covered 106 of 106; mismatched labels []
  problems: []   RESULT: PASS
  ```

**与 Executor 是否一致**：一致，没有差异。

## D. 文件与范围

- 命令：`cd /home/user/OpenMythos && python3 -I metrix/e1-v1b/audit/da_rev1_r1_d_files.py`
- 完整 stdout：/home/user/OpenMythos/metrix/e1-v1b/audit/da_rev1_r1_d_files_stdout.txt（44 行，exit 0）

**D1：三份 JSON**
- 暂存树与 v1 冻结提交 9a19e70e 逐字节相同，与工作树、15577d8 也都相同，sha256 都写在协议第 0 节中：
  - DATA_MANIFEST.json：2a35d40c7192b4f8df2dfa765714340009070d9b3e4b750cee994ae78c3e6767
  - SPLIT_MANIFEST.json：667943a503204d689dc7baef48583652b6947ad62694825995ac6a0d9d64a40b
  - DAMAGE_MANIFEST.json：5a05e5e7ffef7829328f2edbed2c15d4a52f2d99c4052cf30ef57a4a672588cd

**D2：改动范围**
- `git diff --cached --name-status 15577d8` 列出 10 个路径，全部在 metrix/e1-v1b/ 下，`paths outside metrix/e1-v1b/: []`。
- `git diff-tree` 给出的清单与之相同。
- 未暂存的改动：''。
- `git diff --name-only a8de7a43 1154ce89 -- . ':(exclude)metrix/e1-v1b'` 的输出为 ''。
- 第 10 个路径 tasks/E1V1B_REVIEW_GATE_REVISION_1.md 已在 HEAD 98b5dc9（证据提交）中提交，所以相对 HEAD 的暂存改动是 9 个。

**D3：第 8 项**
- 以下 7 项检查都为 True：
  - §11 要求在每次检查、每个 s_t，以及 F@d0、S、Y、Z0、P+ 训练结束时记录算力。
  - reported_values[runs] 已列出这组算力记录。
  - reported_values[runs] 的 field 中包含 accounting。
  - compute_matching.recorded 与 §11 一致。
  - 15577d8 的版本缺少这一项。
  - l_selection 记录中列有算力记录。
  - runs 条目以「every training run」开头，覆盖 F@d0、S、Y、Z0、P+。
- 结果：`problems: []`，`RESULT: PASS`。

**与 Executor 是否一致**：一致。

## 运行后的 git 状态

原始输出保存在 /home/user/OpenMythos/metrix/e1-v1b/audit/da_rev1_r1_git_after.txt。

`git status --short`：
```
M  metrix/e1-v1b/METRIX_E1V1B_PROTOCOL.md
M  metrix/e1-v1b/TARGET_SPACE.json
A  metrix/e1-v1b/reports/REVISION_1_CHANGES.md
M  metrix/e1-v1b/reports/authoring/compute_estimate_v1b.py
M  metrix/e1-v1b/reports/authoring/compute_estimate_v1b.txt
A  metrix/e1-v1b/reports/revision1/make_rev1_changes.py
A  metrix/e1-v1b/reports/revision1/make_rev1_changes_stdout.txt
A  metrix/e1-v1b/reports/revision1/rev1_protocol_edits.py
A  metrix/e1-v1b/reports/revision1/rev1_target_edits.py
?? metrix/e1-v1b/audit/da_rev1_r1_a_numbers.py
?? metrix/e1-v1b/audit/da_rev1_r1_a_numbers_stdout.txt
?? metrix/e1-v1b/audit/da_rev1_r1_b_stoprules.py
?? metrix/e1-v1b/audit/da_rev1_r1_b_stoprules_stdout.txt
?? metrix/e1-v1b/audit/da_rev1_r1_c_text.py
?? metrix/e1-v1b/audit/da_rev1_r1_c_text_stdout.txt
?? metrix/e1-v1b/audit/da_rev1_r1_d_files.py
?? metrix/e1-v1b/audit/da_rev1_r1_d_files_stdout.txt
?? metrix/e1-v1b/audit/da_rev1_r1_git_after.txt
?? metrix/e1-v1b/reviews/tree-1154ce89a3b6/
```

`git write-tree`：
```
1154ce89a3b6118c9f118ad4302d08a1894be167
```
- write-tree 与被审的暂存树相同，暂存区没有被改动；`git diff --name-only` 的输出为空。
- `metrix/e1-v1b/reviews/tree-1154ce89a3b6/` 在我运行之前就已存在，不是我写的。
- 我没有执行 git add、commit 或 push。

## 写入的文件（全部为新建，没有修改或删除任何已有文件）

- /home/user/OpenMythos/metrix/e1-v1b/audit/da_rev1_r1_a_numbers.py
- /home/user/OpenMythos/metrix/e1-v1b/audit/da_rev1_r1_a_numbers_stdout.txt
- /home/user/OpenMythos/metrix/e1-v1b/audit/da_rev1_r1_b_stoprules.py
- /home/user/OpenMythos/metrix/e1-v1b/audit/da_rev1_r1_b_stoprules_stdout.txt
- /home/user/OpenMythos/metrix/e1-v1b/audit/da_rev1_r1_c_text.py
- /home/user/OpenMythos/metrix/e1-v1b/audit/da_rev1_r1_c_text_stdout.txt
- /home/user/OpenMythos/metrix/e1-v1b/audit/da_rev1_r1_d_files.py
- /home/user/OpenMythos/metrix/e1-v1b/audit/da_rev1_r1_d_files_stdout.txt
- /home/user/OpenMythos/metrix/e1-v1b/audit/da_rev1_r1_git_after.txt（内含各脚本和 stdout 的 sha256）

## 判定依据

- 所有数值都能复算，与 Executor、协议和 TARGET_SPACE 一致（0 处不一致）。
- 第 11 项的每个停止条件都能只由 (q, a_q) 唯一判定，不使用损伤数值。
- 0.90 不再作为比较点、停止条件或选择条件出现。
- 所有改动都能归到第 1–11 项，完整性声明已独立验证。
- 三份 JSON 逐字节相同，改动范围限于 metrix/e1-v1b/，第 8 项已满足。
- G1–G3 是 MINOR 措辞问题，各自都能由同一文件的其它条文得到唯一解读，不构成不一致或不可复算，建议在下一次修订中改正。
- 第 7 项「差异超过 10% 写明原因」须在 Executor 的最终报告中落实。

结论：PASS
