<!-- data-auditor round 1 raw output (final report, verbatim from the subagent's hand-back message; nothing edited). Reviewed staged tree 15a3ed20a498a3a086315547a836dc5bff70beb2. Call text began with the fixed first sentence of metrix/CLAUDE.md section 5 item 6 for data-auditor. Scripts and full stdout: metrix/e1-v1b/audit/da_r1_*. -->

## data-auditor 第 1 轮报告：METRIX-E1-V1B 协议草案（暂存树 15a3ed20a498a3a086315547a836dc5bff70beb2）

开头先读了仓库中的 `.claude/agents/data-auditor.md`。它的 tools 行是 `Read, Grep, Glob, Write, Bash`，与我已加载的定义一致。

**运行环境**：主机 `vm`，Claude Code 云端容器，只用 CPU，Python 3.13.18，工作目录 /home/user/OpenMythos。
- 没有加载 tokenizer，也没有加载模型权重。
- 没有生成、读取或统计任何 TEST。模板属于冻结 manifest 中的协议定义，不是 TEST 行。
- 没有执行 git add、commit 或 push。

**脚本**：全部是我新写的，放在 `metrix/e1-v1b/audit/da_r1_*`。没有 import、调用或复制 Executor 的 `v1_curves_selfcheck.py`，也没有读它的源码。与 Executor 的比对只解析它的输出文本 `v1_curves_selfcheck.txt`。

**audit 目录**：调用文字把本阶段的 audit 目录指定为 `metrix/e1-v1b/audit/`。这一做法按调用文字登记给 Review Gate。

**输入**：都是已提交的文件，`git status` 中 `metrix/e1-v1/` 没有改动。具体为：
- `metrix/e1-v1/results/runs/{F,L,A}-seed{101,202,303}.json`
- `metrix/e1-v1/results/n_dev_record.json`
- `metrix/e1-v1/DOSE_SPACE.json`
- `metrix/e1-v1/results/preflight_record.json`

---

### A. 第四部分第 1 项：相邻剂量点之间的上升量（必做）

**命令**
```
python3 -I metrix/e1-v1b/audit/da_r1_curves.py      > metrix/e1-v1b/audit/da_r1_curves_stdout.txt
python3 -I metrix/e1-v1b/audit/da_r1_compare_executor.py > metrix/e1-v1b/audit/da_r1_compare_executor_stdout.txt
```

**做法**：
- 每道 DEV 题从 4 个候选分数重新判对错（严格 argmax，并列判错），按 fact 取 Score（Fraction），再对 240 条 learned（`E1V1-L-*`）求平均得到 Acq。
- 把 Acq 与记录中的四处逐一比对：`acq`、`summary.acq`、`summary.acc_learned`，以及 `units.scores` 中 learned 部分的均值。
- 再核对每题记录的 `correct` 与每条 fact 的 `units.scores`。

**原始输出（摘录；完整输出 273 行，在 `da_r1_curves_stdout.txt`）**
```
dose points 90; points where recomputed Acq differs from any of acq / summary.acq / summary.acc_learned / mean(units.scores learned): 0
   F MAX RISE 0.3167 (19/60) seed 202 pass 3->4 gap 30 steps; per3 of that interval 0.0317 (19/600)
   F MAX PER3 0.0317 (19/600) seed 202 pass 3->4 gap 30 steps; rise 0.3167
   F DROPS: 9 of 27 intervals; largest drop -0.1875 (-3/16) at seed 303 pass 16->23 gap 210
   F 0.05 - max per3 = 0.0183; 0.05 / max per3 = 1.5789
   L MAX RISE 0.5229 (251/480) seed 202 pass 16->23 gap 210 steps; per3 of that interval 0.0075 (251/33600)
   L MAX PER3 0.0093 (89/9600) seed 101 pass 4->6 gap 60 steps; rise 0.1854
   L DROPS: 8 of 27 intervals; largest drop -0.2938 (-47/160) at seed 101 pass 6->8 gap 60
   L 0.05 - max per3 = 0.0407; 0.05 / max per3 = 5.3933
   A MAX RISE 0.2771 (133/480) seed 202 pass 3->4 gap 30 steps; per3 of that interval 0.0277 (133/4800)
   A MAX RISE 0.2771 (133/480) seed 303 pass 2->3 gap 30 steps; per3 of that interval 0.0277 (133/4800)
   A MAX PER3 0.0277 (133/4800) seed 202 pass 3->4 gap 30 steps; rise 0.2771
   A MAX PER3 0.0277 (133/4800) seed 303 pass 2->3 gap 30 steps; rise 0.2771
   A DROPS: 5 of 27 intervals; largest drop -0.1104 (-53/480) at seed 202 pass 16->23 gap 210
   A 0.05 - max per3 = 0.0223; 0.05 / max per3 = 1.8045
OVERALL max per3 over F, L, A: 0.0317 (19/600) method F seed 202 pass 3->4 gap 30
OVERALL 0.05 - max per3 = 0.0183 (11/600); ratio 0.05 / max per3 = 1.5789
smallest step gap between adjacent v1 dose points: 30
COUNTS (91 records: N and 90 dose points): {'qa_questions_checked': 58240, 'qa_correct_flag_mismatch': 0, 'learned_scores_checked': 21840, 'learned_score_mismatch': 0, 'd2_items_checked': 72800, 'd2_prediction_mismatch': 0, 'd2_ties': 0}
PROBLEMS: 0
RESULT: OK
```

比对输出（`da_r1_compare_executor_stdout.txt`）：
```
A0: Acq values compared 90; runs auditor 9, Executor 9
A: intervals compared 81; auditor 81, Executor 81
B: first passes compared 27
D: D2 rows compared 91; auditor 91, Executor 91
DIFFERENCES: 0
RESULT: IDENTICAL
```
在 scratchpad 里对 Executor 输出的副本人为改了 3 个值，比对脚本 3 处都检出，说明它不是空跑。

**与 Executor 是否一致**：一致。逐项都相同：90 个 Acq 的精确分数、81 个区间的上升量、各方法的最大上升量、每 3 步平均上升量的最大值、下降区间数与最大降幅，以及总体最大值 0.0317（F）、余量 0.0183、1.58 倍。草案第 V 节第 1 项与「自查」表中的数字也全部一致（见 D 项）。

**唯一的出入（MINOR，不影响任何数字）**：A 的最大上升量 0.2771（133/480，每 3 步 0.0277）同时出现在两个区间：种子 202 第 3→4 遍，和种子 303 第 2→3 遍。Executor 的输出与草案只写了种子 202 第 3→4 遍。

### B. 第四部分第 2 项：第一次 Acq ≥ t 的遍数（必做）

**命令**：同 A（`da_r1_curves.py` 的 B 部分），比较用精确分数。

**原始输出**
```
F-seed101: t=0.70: pass 4 (step 120, Acq 11/15 = 0.7333) -> within 16 | t=0.80: pass 6 (step 180, Acq 41/48 = 0.8542) -> within 16 | t=0.90: pass 8 (step 240, Acq 29/32 = 0.9062) -> within 16
F-seed202: t=0.70: pass 4 (step 120, Acq 359/480 = 0.7479) -> within 16 | t=0.80: pass 6 (step 180, Acq 9/10 = 0.9000) -> within 16 | t=0.90: pass 6 (step 180, Acq 9/10 = 0.9000) -> within 16
F-seed303: t=0.70: pass 6 (step 180, Acq 14/15 = 0.9333) -> within 16 | t=0.80: pass 6 (step 180, Acq 14/15 = 0.9333) -> within 16 | t=0.90: pass 6 (step 180, Acq 14/15 = 0.9333) -> within 16
L-seed101: t=0.70: none in 32 passes -> NOT within 16 | t=0.80: none in 32 passes -> NOT within 16 | t=0.90: none in 32 passes -> NOT within 16
L-seed202: t=0.70: pass 23 (step 690, Acq 341/480 = 0.7104) -> NOT within 16 | t=0.80: none in 32 passes -> NOT within 16 | t=0.90: none in 32 passes -> NOT within 16
L-seed303: t=0.70: none in 32 passes -> NOT within 16 | t=0.80: none in 32 passes -> NOT within 16 | t=0.90: none in 32 passes -> NOT within 16
A-seed101: t=0.70: pass 4 (step 120, Acq 23/30 = 0.7667) -> within 16 | t=0.80: pass 6 (step 180, Acq 391/480 = 0.8146) -> within 16 | t=0.90: pass 32 (step 960, Acq 29/32 = 0.9062) -> NOT within 16
A-seed202: t=0.70: pass 4 (step 120, Acq 53/60 = 0.8833) -> within 16 | t=0.80: pass 4 (step 120, Acq 53/60 = 0.8833) -> within 16 | t=0.90: pass 6 (step 180, Acq 11/12 = 0.9167) -> within 16
A-seed303: t=0.70: pass 4 (step 120, Acq 377/480 = 0.7854) -> within 16 | t=0.80: pass 6 (step 180, Acq 407/480 = 0.8479) -> within 16 | t=0.90: pass 16 (step 480, Acq 29/32 = 0.9062) -> within 16
A first pass with Acq >= 0.90: {101: 32, 202: 6, 303: 16}; seeds reaching 0.90 within 16 passes: [202, 303] (2 of 3)
F first pass with Acq >= 0.90: {101: 8, 202: 6, 303: 6}
L first pass with Acq >= 0.90: {101: None, 202: None, 303: None}
```

**与 Executor 是否一致**：一致。27 个 (run, t) 逐一相同（比对 DIFFERENCES: 0）。草案中的「A 32、6、16」「F 8、6、6」「L 32 遍内都没有达到」也一致。

**说明（只是解读，不是数字差异）**：A 种子 303 恰好在第 16 遍（第 480 步，即 S_max）才第一次达到 0.90。它第 11 遍是 0.7875，比第 8 遍的 0.8292 还低，可见曲线不单调。草案只把种子 101 列为 A 在 t = 0.90 可能 NOT_REACHED 的种子，种子 303 也处在边界上。是否写进草案，由 Executor 或 Review Gate 决定。

### C. 三个复制 JSON 的 sha256；v1 协议没有改动（必做）

**命令**：`python3 -I metrix/e1-v1b/audit/da_r1_sha256.py > metrix/e1-v1b/audit/da_r1_sha256_stdout.txt`。脚本内部用 `git cat-file blob 9a19e70e…:metrix/e1-v1/<f>`、`git cat-file blob :metrix/e1-v1b/<f>`、`git log 9a19e70e..HEAD -- <f>`、`git diff --stat 9a19e70e HEAD -- <f>` 与 hashlib。

**原始输出（摘录；完整输出在 `da_r1_sha256_stdout.txt`）**
```
HEAD c7664fdeea6e1da682867905ed4001e09f4fe939
git write-tree (index) 15a3ed20a498a3a086315547a836dc5bff70beb2
   OK  index tree == 15a3ed20a498a3a086315547a836dc5bff70beb2 (tree named in the call)
   OK  freeze commit 9a19e70e1bc16130368caa00bd1bf6fbc126bc8c is an ancestor of HEAD
   OK  every staged change is an Added file under metrix/e1-v1b/
DATA_MANIFEST.json:   e1-v1b working tree / index / v1 freeze blob / v1 HEAD / PROTOCOL_FROZEN / draft table / Executor record = 2a35d40c7192b4f8df2dfa765714340009070d9b3e4b750cee994ae78c3e6767 (25790 bytes)
SPLIT_MANIFEST.json:  ... = 667943a503204d689dc7baef48583652b6947ad62694825995ac6a0d9d64a40b (19607 bytes)
DAMAGE_MANIFEST.json: ... = 5a05e5e7ffef7829328f2edbed2c15d4a52f2d99c4052cf30ef57a4a672588cd (12665 bytes)
   OK  <each>: working tree bytes == index bytes == freeze-commit bytes   (x3)
   OK  <each>: all hashes equal PROTOCOL_FROZEN / draft table value equals / Executor record equals   (x3)
metrix/e1-v1/METRIX_E1V1_PROTOCOL.md: freeze df710d1c…a504e HEAD df710d1c…a504e worktree df710d1c…a504e PROTOCOL_FROZEN df710d1c…a504e
   git log 9a19e70e..HEAD -- metrix/e1-v1/METRIX_E1V1_PROTOCOL.md: ''
   git diff --stat 9a19e70e HEAD -- metrix/e1-v1/METRIX_E1V1_PROTOCOL.md: ''
   OK  ... no commit touches it after the freeze   (同样适用于 v1 的三个 JSON 与 DOSE_SPACE.json)
   OK  draft header's v1 protocol sha256 == PROTOCOL_FROZEN value
   OK  draft does not ship DOSE_SPACE.json in metrix/e1-v1b/
PROBLEMS: 0
RESULT: OK
```

**与 Executor 是否一致**：与 `copied_json_sha256.txt` 和草案第 0 节表格一致，三个文件的字节逐一相同。另外核对了两点：暂存区（index）中的 blob 与冻结提交的 blob 逐字节相同；v1 协议文件自冻结提交以来没有任何提交改动过它（log 与 diff 都为空），一直到当前 HEAD c7664fd。

### D. 第 V 节第 3、4 项与「自查」表中的数字（可选，已做）

**命令**：`python3 -I metrix/e1-v1b/audit/da_r1_draft_numbers.py > metrix/e1-v1b/audit/da_r1_draft_numbers_stdout.txt`。做法是用我自己复算出的值拼出草案应有的字句，再在草案中逐条查找。D2 的字母占比按 4 个字母分数的 argmax 计算，取自 runs 的 `dose_points[*].units.d2` 与 `n_dev_record.json: units.d2`。

**原始输出（摘录）**
```
OK  V.3 L max Acq: expected in draft :: 三个种子 32 遍内的最大 Acq 为 0.4958、0.7104、0.5938
OK  V.3 no L seed >= 0.70 within 16: expected in draft :: 16 遍内没有种子越过 0.70
OK  V.3 N Acq: expected in draft :: N 的 0.2313(37/160
OK  V.3 count below N: expected in draft :: 有两个剂量点低于 N
OK  V.3 the points below N: expected in draft :: 种子 101 第 8 遍 0.2021、种子 202 第 16 遍 0.1875
OK  V.4 N max share: expected in draft :: N 预测最多的字母占 0.305
OK  V.4 counts >= 0.5: expected in draft :: F 的 30 个剂量点中 9 个、A 中 19 个、L 中 29 个的最多字母占比 ≥ 0.5
OK  V.4 max shares: expected in draft :: 最高 F 0.984、A 0.999、L 1.000
claims 26; not found 0
RESULT: OK
```
其余 18 条是 A、B 两项在第 V 节与「自查」表中的数字，也都是 OK。

`da_r1_curves_stdout.txt` 中的相关原始行：
```
N: recomputed Acq 37/160 = 0.2313; ... equal: True
dose points (all 90) with Acq < N's Acq 37/160: 2
dose points with Acq == N's Acq: 1 L-seed101 pass 11
summary F: ... max 0.984 ...; points with max share >= 0.5: 9
summary L: ... max 1.000 ...; points with max share >= 0.5: 29
summary A: ... max 0.999 ...; points with max share >= 0.5: 19
```
另外，D2 的 72,800 个题项上，我从分数算出的预测与记录中的 `prediction` 不一致 0 处，并列 0 处。91 行 D2 的字母占比、Acc_D2、Acc_c 与 Executor 第 D 部分逐行相同。

**是否一致**：一致。只补充一点：L 种子 101 第 11 遍恰好等于 N（37/160）。草案写的是「低于」，按严格小于计是 2 个，没有错。

### E. 「v1 原句:「…」」的逐字核对（可选，已做）

**命令**：`python3 -I metrix/e1-v1b/audit/da_r1_quotes.py > metrix/e1-v1b/audit/da_r1_quotes_stdout.txt`。括号按嵌套配对。比对对象是冻结提交 9a19e70e 中 v1 协议的字节，同时核对工作区，两者相同。

**原始输出（摘录）**
```
draft markers 'v1 原句:「': 21; '替换为:「': 21
draft line 7: placeholder '…' in the header description (not a quote; skipped)
draft line   13 [...] -> v1 occurrences 1 (worktree 1) at v1 line(s) [12] [# METRIX · E1-V1 · PROTOCOL v1] OK; replacement follows on same line
draft line   87 [## 0. 标识、出处与环境] -> v1 occurrences 1 ... at v1 line(s) [33] [## 0. 标识、出处与环境] OK
... (共 20 条，每条 v1 中出现 1 次，且位于草案所指的同名节内；第 273 行两条均 OK)
draft line  402 [## 16. 治理] -> v1 occurrences 1 (worktree 1) at v1 line(s) [454] [## 16. 治理] OK
real quotes 20; bad 0
RESULT: OK
```

**与 Executor 是否一致**：与 `v1_quote_check.txt` 的「quotes 20 bad 0」一致。

### 补充 F：第 12、15 节的估算（不在必做范围）

**命令**：`python3 -I metrix/e1-v1b/audit/da_r1_estimate.py`，输出在 `da_r1_estimate_stdout.txt`。

```
counts equal to the draft formula's constants: True
t_chk token model: learned tokens 58524; share 0.1771 -> 20.13 s; no padding share 0.1962 -> 22.31 s; Pilot scaling -> 17.81 s
t_chk 20.13 s: E 14.112 h; checks share 69.7%; 1.3E 18.346 h -> H 18.5 h; ST11 bound 16.1875 h; ST11 holds for t_chk <= 24.37 s
t_chk 25.00 s: E 16.497 h; checks share 74.1%; 1.3E 21.446 h -> H 21.5 h; ST11 bound 18.8125 h; ST11 holds for t_chk <= 29.73 s
sensitivity t_chk 15.0 s: E 11.600 h ... 30.0 s: E 18.946 h ... 40.0 s: E 23.843 h
v1 preflight max_memory_reserved max 56939773952 / total 85094825984 = 0.6691
```
与草案一致：14.11、16.50、18.5、21.5、24.4、29.7、11.60、18.95、23.84、0.67。14.112 与 Executor 的 14.114 之差只是因为我先把 t_chk 取整到 20.13 再代入。

### 补充 G：定义第 1、2、4 项中可以在仓库内复算的部分

**命令**：`python3 -I metrix/e1-v1b/audit/da_r1_manifest_partial.py`，输出在 `da_r1_manifest_partial_stdout.txt`。

```
   OK  normalized strings equal manifest (differences 0 of 32)
   OK  normalized_sha256 equal manifest (differences 0 of 32)
   OK  template_set_sha256 equal manifest (and the value in metrix/e1-v1/PROTOCOL_FROZEN)   [2b52411326c2…e28f]
   OK  L1 duplicates across sets = 0 (limit 0)
   OK  L2 max 0.2000 <= limit 0.25 (manifest authoring_result {'max': 0.2})
   OK  N / 9 runs: 240 learned + 80 unread, disjoint, 8 cells x (30 L + 10 U), 2 DEV questions per fact on DEV templates, 4 candidates
PROBLEMS: 0
```

**本轮没有重跑的定义项目**：
- 四重约束下的候选可行性
- L3–L8
- 字符串层面的 L5
- 含 TEST 的 split 互斥

原因有三：
1. 这些检查需要生成的数据文件（facts.jsonl、candidates.json、train_*.jsonl、anchor_text、D1/D2 集），仓库里没有。
2. 本轮没有改动任何数据、split 或候选：三个 manifest 与 v1 冻结版逐字节相同（见 C），草案第 2、3 节写的是「沿用 v1，不变」。
3. 本次调用把范围定为 A–E（Task Order 第五部分第 3 项）。

这一范围界定交 Review Gate 知悉。

### 结论汇总

| 项 | 与 Executor 或草案 | 差异 |
|---|---|---|
| A | 一致 | 只有 MINOR：A 的最大上升量有两个并列区间，草案只写了一个 |
| B | 一致 | 无（说明：A 种子 303 恰在 S_max 达到 0.90） |
| C | 一致 | 无 |
| D | 一致 | 无 |
| E | 一致 | 无 |

按 `metrix/CLAUDE.md` 第 10 节，data-auditor 仍是「待验证」，本 PASS 只作参考。

### 运行后的 `git status --short`（原样）
```
A  metrix/e1-v1b/DAMAGE_MANIFEST.json
A  metrix/e1-v1b/DATA_MANIFEST.json
A  metrix/e1-v1b/METRIX_E1V1B_PROTOCOL.md
A  metrix/e1-v1b/SPLIT_MANIFEST.json
A  metrix/e1-v1b/TARGET_SPACE.json
A  metrix/e1-v1b/audit/v1_curves_selfcheck.py
A  metrix/e1-v1b/audit/v1_curves_selfcheck.txt
A  metrix/e1-v1b/reports/authoring/compute_estimate_v1b.py
A  metrix/e1-v1b/reports/authoring/compute_estimate_v1b.txt
A  metrix/e1-v1b/reports/authoring/copied_json_sha256.txt
A  metrix/e1-v1b/reports/authoring/v1_quote_check.py
A  metrix/e1-v1b/reports/authoring/v1_quote_check.txt
?? metrix/e1-v1b/audit/da_r1_compare_executor.py
?? metrix/e1-v1b/audit/da_r1_compare_executor_stdout.txt
?? metrix/e1-v1b/audit/da_r1_curves.py
?? metrix/e1-v1b/audit/da_r1_curves_stdout.txt
?? metrix/e1-v1b/audit/da_r1_draft_numbers.py
?? metrix/e1-v1b/audit/da_r1_draft_numbers_stdout.txt
?? metrix/e1-v1b/audit/da_r1_estimate.py
?? metrix/e1-v1b/audit/da_r1_estimate_stdout.txt
?? metrix/e1-v1b/audit/da_r1_manifest_partial.py
?? metrix/e1-v1b/audit/da_r1_manifest_partial_stdout.txt
?? metrix/e1-v1b/audit/da_r1_quotes.py
?? metrix/e1-v1b/audit/da_r1_quotes_stdout.txt
?? metrix/e1-v1b/audit/da_r1_sha256.py
?? metrix/e1-v1b/audit/da_r1_sha256_stdout.txt
?? metrix/e1-v1b/reviews/
```
运行后 `git write-tree` 仍为 15a3ed20a498a3a086315547a836dc5bff70beb2，暂存区没有变化。`metrix/e1-v1b/reviews/`（其中是 `tree-15a3ed20a498/step0_tools.txt`）在我开始之前就已存在，不是我写的。

### 我写入的全部文件（共 14 个，都是新建）
- /home/user/OpenMythos/metrix/e1-v1b/audit/da_r1_curves.py
- /home/user/OpenMythos/metrix/e1-v1b/audit/da_r1_curves_stdout.txt
- /home/user/OpenMythos/metrix/e1-v1b/audit/da_r1_compare_executor.py
- /home/user/OpenMythos/metrix/e1-v1b/audit/da_r1_compare_executor_stdout.txt
- /home/user/OpenMythos/metrix/e1-v1b/audit/da_r1_sha256.py
- /home/user/OpenMythos/metrix/e1-v1b/audit/da_r1_sha256_stdout.txt
- /home/user/OpenMythos/metrix/e1-v1b/audit/da_r1_quotes.py
- /home/user/OpenMythos/metrix/e1-v1b/audit/da_r1_quotes_stdout.txt
- /home/user/OpenMythos/metrix/e1-v1b/audit/da_r1_draft_numbers.py
- /home/user/OpenMythos/metrix/e1-v1b/audit/da_r1_draft_numbers_stdout.txt
- /home/user/OpenMythos/metrix/e1-v1b/audit/da_r1_estimate.py
- /home/user/OpenMythos/metrix/e1-v1b/audit/da_r1_estimate_stdout.txt
- /home/user/OpenMythos/metrix/e1-v1b/audit/da_r1_manifest_partial.py
- /home/user/OpenMythos/metrix/e1-v1b/audit/da_r1_manifest_partial_stdout.txt

结论：PASS
