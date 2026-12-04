<!-- data-auditor round 2 raw output (final report, verbatim from the subagent's hand-back message; nothing edited). Reviewed staged tree 2ceb37be1ae0b31dcc114ec708ecc6c6bc551956. Call text began with the fixed first sentence of metrix/CLAUDE.md section 5 item 6 for data-auditor. Scripts and full stdout: metrix/e1-v1b/audit/da_r2_*. -->

## data-auditor 第 2 轮报告：METRIX-E1-V1B 协议草案（暂存树 2ceb37be1ae0b31dcc114ec708ecc6c6bc551956）

**结论：BLOCK。** A、B、D、E 四项与草案和 Executor 的结果一致。C 项有一处不一致：v1 报告清单要求"每次训练"都报 compute accounting，修订后的 `TARGET_SPACE.json: reported_values` 只写"at every check and s_t"。这样 F@d0、S、Y、Z0、P+ 训练结束时的算力记录不在清单上，而草案第 11 节仍要求记录它，协议也没有写明它不再适用。这与 DEFERRED_MINORS F5 所说的"按 v1 清单逐项补齐"不符。

开头先读了仓库中的 `.claude/agents/data-auditor.md`，tools 行是 `Read, Grep, Glob, Write, Bash`，与已加载的定义一致。仓库定义的写入目录只列了 e1-pilot 与 e1-v1 的 audit/；本轮按调用文字（V1-22）写在 `metrix/e1-v1b/audit/`，DEFERRED_MINORS 第 3 节已把这一点登记给 Review Gate。

**运行环境与做法**
- 主机 `vm`，Claude Code 云容器，只用 CPU，Python 3.13.18。
- 没有加载 tokenizer 或模型权重，没有生成、读取或统计任何 TEST，没有执行 git add / commit / push。
- 脚本都是本轮新写的 `da_r2_*`。没有 import、调用或复制 Executor 的代码，也没有读或运行 `v1_curves_selfcheck.py`。
- `interpretations.py` 用 ast 当文本解析，没有 import 或执行；`compute.py` 与 `evaluate.py` 只用正则查了两个常数。
- Executor 的 `v1_quote_check.txt` 只读取其汇总行，用于比对。
- 自测脚本 `da_r2_selftest.py` 在内存中对每个脚本的输入各改一处，5 处改动全部检出；不改时的对照结果与正式运行相同。

---

### A. 复制的 JSON、v1 文件、暂存范围
**命令**：`python3 -I metrix/e1-v1b/audit/da_r2_a_hashes.py`（完整输出 115 行，`da_r2_a_hashes_stdout.txt`）

**原始输出（摘录）**
```
OK    HEAD == ef10465b...; index tree == 2ceb37be1ae0b31dcc114ec708ecc6c6bc551956
OK    ef10465 = round-1 tree 15a3ed20 plus added review records only (audit/da_r1_*, reviews/tree-15a3ed20a498/*)
OK    every staged change (4) is under metrix/e1-v1b/      [M PROTOCOL.md, M TARGET_SPACE.json, A reports/DEFERRED_MINORS.md, M reports/authoring/v1_quote_check.txt]
OK    index vs start commit a8de7a43: no difference outside metrix/e1-v1b/   (HEAD 同)
DATA_MANIFEST.json   2a35d40c…6767 (25790 B)  worktree = index = e1-v1b HEAD = v1 freeze blob = v1 HEAD = PROTOCOL_FROZEN = draft table；blob id 6276314ec199 相同
SPLIT_MANIFEST.json  667943a5…a40b (19607 B)  同上全部相等
DAMAGE_MANIFEST.json 5a05e5e7…88cd (12665 B)  同上全部相等
metrix/e1-v1/{METRIX_E1V1_PROTOCOL.md, DATA/SPLIT/DOSE_SPACE/DAMAGE}: git log 9a19e70e..HEAD ''；diff freeze..HEAD ''；diff --cached freeze ''；freeze = HEAD = index = worktree = PROTOCOL_FROZEN
OK    draft header's v1 protocol sha256 df710d1c…a504e == PROTOCOL_FROZEN
OK    metrix/e1-v1/: no staged, unstaged or untracked change
OK    input patch == `git diff --cached ef10465` byte for byte (45404 B, sha256 83ef9767…4ae2)
PROBLEMS: 0   RESULT: OK
```
**是否一致**：一致，没有差异。

### B. 「v1 原句:「…」」逐字核对（含新增的 ST9）
**命令**：`python3 -I metrix/e1-v1b/audit/da_r2_b_quotes.py`（`da_r2_b_quotes_stdout.txt`）。括号按嵌套配对，与冻结提交 9a19e70e 下 v1 协议的字节比对。

**原始输出（摘录）**
```
markers 'v1 原句:「': 22; markers '替换为:「': 22
draft line 7: placeholder '…' in the header row (... skipped)
draft line  373 (draft section 13) -> v1 occurrences 1 (worktree 1) at v1 line(s) [413] (v1 section 13) OK :: - ST9:某次运行开始时读到的设备全名与首次记录不同 → …
...（共 21 条，每条在 v1 中出现 1 次，所在节号与草案相同）
real quotes 21; bad 0
Executor ... v1_quote_check.txt: quotes 21 bad 0
agreement with the Executor (count, bad count, line list): True
RESULT: OK
```
**是否一致**：一致。21 条引文（含 ST9）都只出现一次，行号列表与 Executor 完全相同。

### C. 报告清单对照：v1 `DATA_MANIFEST.json: reported_values`（13 项）对修订后的 `TARGET_SPACE.json: reported_values`（16 项）
**命令**：`python3 -I metrix/e1-v1b/audit/da_r2_c_reported.py`（完整输出 274 行，`da_r2_c_reported_stdout.txt`，exit=1）

**做法**：
- 按结果文件与字段把 13 个 v1 项配到 v1b 的项上。
- 把每个 v1 值拆成短语（不在括号内切分），逐个在配对的 v1b 项中逐字查找。
- 找不到的短语，必须有我预先写好的分类；分类引用的 v1b 对应文字和草案依据都要能逐字找到，否则计为问题。

**原始输出（摘录）**
```
phrases: {'found': 83, 'classified': 14, 'unclassified': 0}
[NOT COVERED] v1[5] 'compute accounting' -> v1b[6] 'compute accounting at every check and s_t'
   evidence draft section 11 present: True :: 每次学习量检查、每个 s_t,以及 F@d0、S、Y、Z0、P+ 的训练结束时,记录累计的事实 token、锚文本 token、步数、FLOPs 与 wall-clock
   context: TARGET_SPACE.json compute_matching.recorded = '... at every check and every s_t (...)'
   v1 record runs/S-seed101.json top-level accounting: {"fact_tokens": 41822, ..., "steps": 330, ...}; Y 330, Z0 60, P+ 330
   v1b runs item names compute accounting at the end of F@d0, S, Y, Z0, P+: False
[COVERED THROUGH A REFERENCE (narrowed wording)] v1[1] 'peak memory' -> 'peak memory of the in-training DEV evaluations and the 0.80 memory check (V1-I34)'
PPL_degradation% v1 [5] ; v1b [6] | G-D5 pairs v1 [3] ; v1b [4] | per-unit values v1 [3] ; v1b [4] | per seed and seed-average v1 [3,6,7] ; v1b [4,7,8]
no longer applicable per the draft: G0.9 / weights (interpolation weight w) / iso brackets / dose points — evidence present: True (each)
RESULT: DIFFERENCE: 1 v1 value(s) not covered by the revised list (see SUMMARY)
```

**v1 有、本版没有覆盖的数值**
1. **不一致（导致 BLOCK）**
   - v1 第 5 项写的是"every training run: … compute accounting"，覆盖全部训练；v1 中 S、Y、Z0、P+ 的记录都带有 accounting。
   - 本版第 6 项写成"compute accounting at every check and s_t"。F@d0、S、Y、Z0、P+ 既没有检查也没有 s_t，所以它们训练结束时的算力记录不在清单上。
   - 草案第 11 节仍要求记录这部分；第 14 节规定清单逐项约束实现与终止前核对。
   - `TARGET_SPACE.json: compute_matching.recorded` 的写法同样漏掉了这部分。
   - 这句在第 1 轮的树中已经存在，不是本轮引入的。它与第 1 轮 code-reviewer M5 中 PPL_degradation% 属于同一类问题。
   - 一种改法：把这句改为"compute accounting at every check, every s_t and at the end of F@d0, S, Y, Z0, P+"，`compute_matching.recorded` 同步修改。
2. **措辞收窄，但通过引用仍然覆盖**
   - v1 的 "peak memory" 不带限定。v1 的预检记录中有 `peak_memory_bytes`，以及每种方法"加载 + 20 步"和"评测"两个窗口的值。
   - 本版只点名了训练中的 DEV 评测与 0.80 显存判定；"加载 + 20 步"那个窗口只通过 V1-I34 原文（"the larger of the two windows"）间接包含。
3. **泛化，含义上覆盖**
   - 第 2 项的 "D1-all / D1-diff / D1-same levels" 改为 "D1 levels"。
   - 第 8 项的 "G-D5 Spearman correlation" 改为 "G-D5"；草案第 7.5 节仍定义 G-D5 为 Spearman 相关。

**协议明文不再适用的**（草案原文都能找到）：
- G0.9：第 9.1 节写"不适用"。
- 插值权重 w：第 6.4 节第 6 条写"没有插值权重 w"。
- iso 夹逼区间与"bracket checkpoint"：第 6.4 节已整节替换。
- 剂量点：第 6.3 节已整节替换。

调用文字点名的 PPL_degradation%、G-D5 pairs、per-unit values、per seed and seed-average 都已补回。

### D. 第 10 节第 2 步与第 11 步对照 V1-I34、V1-I35 原文
**命令**：`python3 -I metrix/e1-v1b/audit/da_r2_d_interpretations.py`（`da_r2_d_interpretations_stdout.txt`）

**原始输出（摘录）**
```
V1-I34 status ACCEPTED（Review Gate 2026-12-02）; protocol '10 step 2 (预检), 12 (ST11); ...'
OK when 'after the first 20 steps of each of F, L and A' | 'F、L、A 各自第 20 步之后'
OK what 'one complete DEV evaluation is run inside the training loop' | '在训练循环内按 s_t 的代码路径(第 6.3 节)做一次完整 DEV 评测'
OK bound "0.80 x the device's total memory" / 'exceeds' | '> 0.80 × 总显存'
OK 'before any training' | '在任何训练之前停止';  'the status BLOCKED' | 'BLOCKED';  'the Owner is reported to' | '报告 Owner'
OK 'The time of the three evaluations counts on the GPU clock (it is in G)' | '这三次评测的时间计入 G'
V1-I35: OK 'before it writes the TEST marker' | '写 TEST 标记之前';  'on the CPU' | '在 CPU 上';  'largest batch ...' | '各部分的最大批 token 量'
OK '1.5 x the DEV value' / 'exceeds' | '> 1.5 × DEV 值';  'the marker is not written' | '不写标记';  BLOCKED;  报告 Owner
order: step 2 check -> in-loop evaluation True; step 11 pre-check -> TEST marker True
compute.py PREFLIGHT_MEMORY_FRACTION = Fraction(4, 5); evaluate.py TEST_LOAD_RATIO = Fraction(3, 2)
TARGET_SPACE.json gpu.preflight and the V1-I34 / V1-I35 reported_values texts present: True (4/4)
PROBLEMS: 0   RESULT: OK
```
**是否一致**：一致。0.80 × 总显存、1.5 × DEV 值、严格大于、BLOCKED、报告 Owner、发生在任何训练之前或写标记之前、在 CPU 上、时间计入 G，都与原文相同。

草案没有复述原文中的以下细节，而是写明"与 V1-I34 / V1-I35 相同"并给出原文位置：
- V1-I34："the larger of the two windows"、"no stop code"、预检记录随停止一起提交、CPU 冒烟时不测量。
- V1-I35："(exact)"、"without a stop code"、"TEST does not count as begun"、只打印计数。

说明（不是数值差异）：本版第 2 步在第 20 步与训练中评测之间多做了一次学习量检查。V1-I34 只定义了两个窗口，这次检查的显存归入哪个窗口没有写明。

### E. 第四部分第 1、2 项（第 V 节与「自查」表）
**命令**：`python3 -I metrix/e1-v1b/audit/da_r2_e_section_v.py`（`da_r2_e_section_v_stdout.txt`）。从 v1 的 9 条曲线重新复算：每题按 4 个候选分数判对错（严格 argmax），再算 Acq；同时与第 1 轮 stdout 比对。

**原始输出（摘录）**
```
OK  draft in round-1 tree 15a3ed20 == draft in ef10465; section V identical in the round-1 tree and the staged index; self-check rows 1, 2 identical
OK  90 dose points; recomputed Acq == acq == summary.acq at every point (mismatches 0)
F MAX RISE 0.3167 (19/60) seed 202 pass 3->4 gap 30; per3 0.0317 | L 0.5229 (251/480) 202 16->23 gap 210 per3 0.0075; L MAX PER3 0.0093 (89/9600) 101 4->6 gap 60
A MAX RISE 0.2771 (133/480) seed 202 pass 3->4 and seed 303 pass 2->3 (tie)
DROPS F 9/27 -0.1875, L 8/27 -0.2938, A 5/27 -0.1104; OVERALL 0.0317 (19/600) F; margin 0.0183 (11/600); ratio 1.58; smallest gap 30
first pass >= 0.90: F {101: 8, 202: 6, 303: 6}; L all None; A {101: 32, 202: 6, 303: 16}; A seeds not within 16: [101]
comparisons with round 1: 41; first-pass differences 0
claims 16; not found 0      PROBLEMS: 0   RESULT: OK
```
**是否一致**：一致。修订没有改动这两项，数字与第 1 轮复算逐项相同。A 最大上升量有两个并列区间，草案只写了其中一个；这一点已登记为 B1-10，数值本身没有错。

### 自测
**命令**：`python3 -I metrix/e1-v1b/audit/da_r2_selftest.py`（`da_r2_selftest_stdout.txt`）。

5 个脚本各做一次内存中的改动（PROTOCOL_FROZEN 的哈希、ST9 引文中的一个字、删掉 PPL_degradation% 与 G-D5 pairs、把 1.5 改成 ≥ 并把 0.80 改成 0.85、改掉 0.0183），都被检出（`RESULT: OK (every alteration detected)`）。不做改动时的对照结果与正式运行相同。

---

### 汇总
| 项 | 与草案或 Executor 的结果 | 差异 |
|---|---|---|
| A | 一致 | 无 |
| B | 一致（21/21，与 Executor 相同） | 无 |
| C | **不一致** | v1 对每次训练都报的 compute accounting，本版只列检查与 s_t 处；F@d0、S、Y、Z0、P+ 训练结束时的算力不在清单上，与 F5"逐项补齐"不符。另有一处措辞收窄（peak memory）、两处泛化（D1 levels、G-D5），含义上仍然覆盖 |
| D | 一致 | 无（部分细节只引用原文，没有复述） |
| E | 一致 | 无 |

按 `metrix/CLAUDE.md` 第 10 节，data-auditor 仍为"待验证"，本结论只作参考。BLOCK 只来自 C 项这一处；如何定级与处理由 Review Gate 决定。

### 运行后的 `git status --short`（原样）
```
M  metrix/e1-v1b/METRIX_E1V1B_PROTOCOL.md
M  metrix/e1-v1b/TARGET_SPACE.json
A  metrix/e1-v1b/reports/DEFERRED_MINORS.md
M  metrix/e1-v1b/reports/authoring/v1_quote_check.txt
?? metrix/e1-v1b/audit/da_r2_a_hashes.py
?? metrix/e1-v1b/audit/da_r2_a_hashes_stdout.txt
?? metrix/e1-v1b/audit/da_r2_b_quotes.py
?? metrix/e1-v1b/audit/da_r2_b_quotes_stdout.txt
?? metrix/e1-v1b/audit/da_r2_c_reported.py
?? metrix/e1-v1b/audit/da_r2_c_reported_stdout.txt
?? metrix/e1-v1b/audit/da_r2_d_interpretations.py
?? metrix/e1-v1b/audit/da_r2_d_interpretations_stdout.txt
?? metrix/e1-v1b/audit/da_r2_e_section_v.py
?? metrix/e1-v1b/audit/da_r2_e_section_v_stdout.txt
?? metrix/e1-v1b/audit/da_r2_selftest.py
?? metrix/e1-v1b/audit/da_r2_selftest_stdout.txt
?? metrix/e1-v1b/reviews/tree-2ceb37be1ae0/
```
运行后 `git write-tree`：`2ceb37be1ae0b31dcc114ec708ecc6c6bc551956`，暂存区没有变化。`reviews/tree-2ceb37be1ae0/` 在我开始之前就已存在，不是我写的。da_r1_* 与 v1_curves_selfcheck.* 都没有改动（git status 中没有出现）。scratchpad 中的临时变异文件已删除。

### 我写入的全部文件（12 个，都是新建）
- /home/user/OpenMythos/metrix/e1-v1b/audit/da_r2_a_hashes.py
- /home/user/OpenMythos/metrix/e1-v1b/audit/da_r2_a_hashes_stdout.txt
- /home/user/OpenMythos/metrix/e1-v1b/audit/da_r2_b_quotes.py
- /home/user/OpenMythos/metrix/e1-v1b/audit/da_r2_b_quotes_stdout.txt
- /home/user/OpenMythos/metrix/e1-v1b/audit/da_r2_c_reported.py
- /home/user/OpenMythos/metrix/e1-v1b/audit/da_r2_c_reported_stdout.txt
- /home/user/OpenMythos/metrix/e1-v1b/audit/da_r2_d_interpretations.py
- /home/user/OpenMythos/metrix/e1-v1b/audit/da_r2_d_interpretations_stdout.txt
- /home/user/OpenMythos/metrix/e1-v1b/audit/da_r2_e_section_v.py
- /home/user/OpenMythos/metrix/e1-v1b/audit/da_r2_e_section_v_stdout.txt
- /home/user/OpenMythos/metrix/e1-v1b/audit/da_r2_selftest.py
- /home/user/OpenMythos/metrix/e1-v1b/audit/da_r2_selftest_stdout.txt

结论：BLOCK
