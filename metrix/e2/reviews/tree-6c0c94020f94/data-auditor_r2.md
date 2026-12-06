data-auditor 第 2 轮审计报告：METRIX-E2 协议草案，暂存树 6c0c94020f942348e77196d8808a991c440995a8（HEAD 仍为 dc1cb9f95cdf222e900434833bf0b41497fdf616）

先说结论：E'、G'、A' 三项要求复算的数字全部与 Executor 的值一致，三个脚本的结论行都是 `ALL EQUAL`。第 1 轮唯一的不一致（第 4.2 节写的「15」）已改为 10，我复核后确认正确。另有一处协议措辞（Z 的检查步），不影响任何数字，但在本轮的上限前提下与第 6.2 节有冲突，列在「观察」第 1 条，供 Review Gate 参考。

## 0. 执行方式与约束

**定义文件**
- 读的是仓库中的 .claude/agents/data-auditor.md。
- 写入位置的出处与第 1 轮相同：定义的「只写入」一条只列出 e1-pilot 与 e1-v1 两个 audit 目录，同时写明以调用文字为准。我按调用文字，只写了 metrix/e2/audit/，文件名都以 da_r2_ 开头。

**运行环境**
- Claude Code 云容器，主机名 vm，只用 CPU。
- Python 3.13.18（/tmp/claude-0/s/640774189447/scratchpad/venv/bin/python，每次都带 -B）；transformers 5.22.2，tokenizers 0.23.3。
- venv 中没有安装 torch。只加载了 Qwen 与 parcae 的分词器文件，没有加载任何模型权重。
- 设置了 HF 离线变量，没有联网。

**独立性**
- 本轮新写了 da_r2_common.py、da_r2_a_hashes.py、da_r2_e_damage.py、da_r2_g_compute.py。
- 复用的只有我第 1 轮自己写的 da_r1_lib.py，以及 da_r1_h_rag_values.json 中我自己算出的 κ。
- 没有 import、调用或复制以下任何代码：e2_selfcheck.py、e2_compute_estimate.py（这个脚本没有打开，只把它的 stdout 当作比对对象）、v1b 包的代码、v1 / v1b 的 audit 脚本。

**TEST**
- eval_sets.jsonl 的 test 行只按行首正则计数，没有解码。
- MMLU test parquet 不在输入目录中，没有打开。
- 没有打开 test_details、st10_record.json 或任何 TEST 记录。

**运行命令**（仓库根目录；每个脚本的完整 stdout 含 stderr，各运行一次，退出码都为 0；时间为 2026-12-06 06:23–06:26 UTC）
```
PY=/tmp/claude-0/s/640774189447/scratchpad/venv/bin/python
$PY -B metrix/e2/audit/da_r2_a_hashes.py  > metrix/e2/audit/da_r2_a_hashes_stdout.txt  2>&1
$PY -B metrix/e2/audit/da_r2_e_damage.py  > metrix/e2/audit/da_r2_e_damage_stdout.txt  2>&1
$PY -B metrix/e2/audit/da_r2_g_compute.py > metrix/e2/audit/da_r2_g_compute_stdout.txt 2>&1
```
- 所有比对都从 git 对象读取：被审文件取 `git show 6c0c9402:<path>`，旧版取 `git show dc1cb9f9:<path>`。
- 另外核对了工作区与暂存树相同（见 A'0）。

## E'. 第 4.2 节的新文字

命令：`$PY -B metrix/e2/audit/da_r2_e_damage.py`。完整输出在 metrix/e2/audit/da_r2_e_damage_stdout.txt，结论行为 `ITEM E' RESULT: ALL EQUAL`。原始输出摘录：
```
  books/c4/fineweb/wikitext: dev 100, test 200; free test rows 75 (125-199); TEST pool 125-164 (40), DEV pool 165-199 (35); disjoint True; pools == free rows True  ok
  new sentence     TEST 池余 10 行:v1b 在某个领域排除的窗口数与 E2 TEST 自身的排除数之和超过 10 时,E2 TEST 才可能不足 30,ST10
  slack (TEST, DEV) = pool - 30                                      (10, 5)  == protocol/manifest
  new sentence (slack, threshold, need)                              (10, 10, 30)  == protocol/manifest
  old '15' sentence gone from 4.2                                    False  == protocol/manifest
== E'3. the new sentence by exhaustive enumeration (one domain)
  cases enumerated 53956; x in 0..75, k (v1b exclusions at rows >= 125) in 0..min(x, span), e (E2 own exclusions)
  cases with E2 TEST short of 30 although x + e <= 10                []  == protocol/manifest
  cases with x + e = 11 and exactly 29 left (the bound is tight): 12, e.g. [(0, 0, 11), (1, 0, 10), (2, 0, 9)]
  smallest x reaching the E2 DEV pool (row 165): 124 + x >= 165      41  == protocol/manifest
  validation rows 1531 / V1 DEV rows 800 / free rows 731 / exclusions {'prompt_equal_to_v1_dev_prompt': 2} / eligible 729 / items 700 / last position 1465 / sha256 977d45060e28…ffc659a  — all == protocol/manifest
  round-1 line present: (validation rows, V1 DEV rows, free rows, eligible, items, last position, 977d…, 14042, 13242)  True (each)
  protocol 4.2 contains '1,531 行' / '可用 731 行' / '排除 2 题' / '合格 729' / '取 700' / '第 1,465 位' / '14,042 行' / '可用至多 13,242 行' / '977d…' / '余 31 行用于排除' / 'L6 0,L8 0'  True (each)
```
- 与 Executor 是否一致：一致。
- 池的位置与大小（TEST 125–164 共 40 行，DEV 165–199 共 35 行）、余量（10 与 5）与第 1 轮相同。新句是 E2 TEST 不足的必要条件，我用穷举验证了它：
  - 设 v1b 在某领域排除了 x 个窗口，E2 TEST 自身排除了 e 个。所有 x + e ≤ 10 的情形，E2 TEST 都不会少于 30。
  - x + e = 11 时可以恰好只剩 29，所以 10 这个界是紧的。
- D2 DEV 的全部计数与 sha256，与第 1 轮的 stdout 和本轮的重新生成都一致。

## G'. Task Order 三.12 的数字（新的检查规则）

命令：`$PY -B metrix/e2/audit/da_r2_g_compute.py`。完整输出在 metrix/e2/audit/da_r2_g_compute_stdout.txt，结论行为 `ITEM G' RESULT: ALL EQUAL`。原始输出摘录：
```
  S_max 240: maximum over all cases 80 (attained e.g. at a0 1/2, first a >= 1/2 at None, first a >= 4/5 at None)
    a0 >= 1/2 to S_max: 80; a0 < 1/2 and a >= 1/2 at q = 12 (round-1 worst case): 77; a never >= 1/2: 20; a0 >= 4/5: 0
  S_max 360: maximum over all cases 120 ... a0 >= 1/2 to S_max: 120; ... q = 12: 117
  Z check steps (ARM_SPACE references.Z.checks)                      [12, 24, 30]  ==
  n_G 1, n_load 14, n_reload 39, n_save 21, n_F 4050, n_A 1440, n_chk 1809, n_ev 22, n_rag_dev 1, n_test 22, n_rag_test 1  — all ==
  chk by segment: {'1': 0, '2': 249, '3': 240, '4': 360, '5': 240, '6': 240, '7': 480, '8': 0, 'TEST': 0}
  F-stage1  a0 = 1/4 (N's Acq1) < 1/2; s* 78, checks 17 | F-seq a0 = 1/40; s* 54, checks 9 | F-rep4 a0 = 1/40; s* 126, checks 30
  A-stage1  a0 = 1/4; s* 60, checks 11 | A-seq a0 = 1/60; s* 42, checks 5      — all ==
  F-rep1 assumed (steps, checks)                                     (63, 12)  ==
  F-cons    a0 = Acq1 of the SB1 F-seq end-point check (stage 2, step 54) = 29/48 = 145/240 = 0.6042; >= 1/2 True; >= 4/5 False
  SB1 F-seq end-point Acq1 (protocol 6.2 / 13: 29/48)                29/48  ==
  F-cons assumed (steps = F stage 1's 78, checks under the rule)     (78, 26)  ==
  only F-cons has a0 >= 1/2 in SB1 (protocol 6.2): other a0 all < 1/2 True  ==
  segment 1..TEST upper 0.3208/1.2882/1.2385/1.7904/1.2385/1.2385/2.5303/0/1.2043; expected 0.3208/0.4237/0.2637/0.5550/0.3051/0.4936/0.5085/0/1.2043 — all ok
    upper total 10.849569 h; expected total 4.074524 h
    checks share 73.793%; upper / 0.875 = 12.3995 h -> H 12.5; ST11 bound 10.9375; margin 0.0879 h; t_chk at the bound 16.1077 s (1.098% above v1b)
  H 12.5 ==; margin 0.088 ==; t_chk 16.108 ==; ARM_SPACE H_rule / upper_rule / expected_basis numbers ==
  GPU trial hours 0.38 ==; disk (25, 6.88, 172.0, 250) ==
== G'5 e2_compute_estimate_stdout.txt: 7 run lines, upper-bound counts JSON, 10 segment lines + upper terms, share 73.8, H line ('10.8496','12.3995','12.5'), ST11 line ('10.9375','0.0879'), t_chk ('16.1077','15.9327'), expected 4.07, trial, disk — all ==
== G'6 protocol 6.2 / 13 / 15 fragments (S_max/3 80/120; n_* list; SB1 runs; 63/12 and 78/26 with 29/48; 73.8%; 4.07; 10.850 / 0.875 = 12.400 → H = 12.5, 10.9375, 0.088; 16.11 / 15.93 / 1.1%; trial 0.380; disk 25/172.0/250; constants; κ 2.7597; §15 row 1 and item 5) — all True; section 13 table 9 rows + total ('10.850','4.075') — all ==
```
- 与 Executor 是否一致：一致。
- **S_max/3 是新规则下的最大值**：我按第 6.2、6.3 节的条文模拟了检查规则，对 a_0 的三类取值、首次 a ≥ 0.50 的步与首次 a ≥ 0.80 的步做了全部组合。最大检查次数在 S_max 240 时为 80、360 时为 120，只在 a_0 ∈ [0.50, 0.80) 且训练到 S_max 时取到。第 1 轮的最坏情形（第 12 步才转入每 3 步）是 77 和 117，各少 3 次。a_0 ≥ 0.80 时检查 0 次。
- **F-cons**：sb1_result.json 中 F-seq 阶段 2 在第 54 步的终点检查，Acq1 为 29/48（= 145/240，介于 0.50 与 0.80 之间），所以从第 3 步起每 3 步检查，78 步共 26 次。SB1 中其余几个 a_0 都低于 0.50：N 的 Acq1 为 1/4，F 阶段 1 终点的 Acq2 为 1/40，A 阶段 1 终点的 Acq2 为 1/60。这与协议第 6.2 节「预计只有 F-cons 的阶段 3」相符。
- 其余各项与 ARM_SPACE.json compute、e2_compute_estimate_stdout.txt、协议第 13、15 节逐项一致：分段的上限与预期、合计 10.850 / 4.075、检查占比 73.8%、H 12.5、ST11 界限 10.9375 与余量 0.088、达到界限的 t_chk 16.11 秒、试跑 0.380 小时、磁盘 25 个 / 172.0 GB / 250 GB。

## A'. 哈希

命令：`$PY -B metrix/e2/audit/da_r2_a_hashes.py`。完整输出在 metrix/e2/audit/da_r2_a_hashes_stdout.txt，结论行为 `ITEM A' RESULT: ALL EQUAL`。原始输出摘录：
```
  HEAD dc1cb9f9… ==; object type of the staged tree id tree ==
  index entries (mode, blob, path) == entries of tree 6c0c9402       True  (8526 / 8526)
  worktree bytes == tree blob for all 36 files under metrix/e2/      []  ==
  changed dc1cb9f9 -> 6c0c9402: M ARM_SPACE.json, M DATA_MANIFEST.json, M METRIX_E2_PROTOCOL.md, M e2_compute_estimate.py, M e2_compute_estimate_stdout.txt, A da_r1_* (14), A reviews/commit-dc1cb9f95cdf/* (11)
  SPLIT_MANIFEST.json f5416414… (identical bytes); DAMAGE_MANIFEST.json e5d62d4e… (identical bytes)
  DATA_MANIFEST.json: the only changed leaf                          ['.files.general_dev.jsonl.pending']  ==
  ARM_SPACE.json: 18 changed, 9 added, 1 removed leaves; none holds a 64-hex value
  each of the 5 documents: distinct 64-hex / 40-hex / truncated values old == new   True (all 15 checks)
  distinct 64-hex values in the five staged documents: 23 ; found in my round-1 output: 21 ; not found: 2 (cbbc5b56…, d55fae41…: v1b TEST files)
  truncated values resolving to nothing                              []  ==
  A'3 afresh: v1b protocol / DATA / SPLIT / DAMAGE / TARGET_SPACE @cad9de8, v1 protocol @9a19e70; Pilot / V1 / E2 facts; E2 facts.jsonl, train_F, dev_qa, candidates, anchor_text (canonical and decoded); E2 d2_dev 977d…; batch1 16c500ac… / batch2 a4b3374a… (lists equal); V1 d2_dev f40c146a…; eval_sets 8816fe5a…; template set 2b524113… — all == at the JSON paths of the staged tree
  values not recomputed afresh, other than the two v1b TEST file hashes          []  ==
```
- 与 Executor 是否一致：一致。
- 四个 JSON 与协议中的哈希值，与 dc1cb9f9 中的逐值相同，都是 64 位、40 位与截断写法三种：
  - SPLIT_MANIFEST.json、DAMAGE_MANIFEST.json 的字节没有变。
  - DATA_MANIFEST.json 只改了 `files.general_dev.jsonl.pending` 一个文字字段，参考哈希仍为 null。
  - ARM_SPACE.json 改动的字段中没有哈希。
  - e2_selfcheck.* 三个文件不在改动清单中。
- 23 个不同的 64 位哈希中，21 个出现在我第 1 轮的输出中，本轮又用自己的代码重新算了一遍，在暂存树的对应字段上逐个相等。
- 剩下 2 个是 v1b TEST 文件的哈希（cbbc5b56…、d55fae41…）。计算它们要用 TEST，所以第 1 轮和本轮都没有复算（按设计不可复算）；它们相对 dc1cb9f9 没有变。

## 不影响一致性判断、供 Review Gate 参考的观察

1. **Z 的检查步与第 6.2 节的新规则有冲突**
   - 协议第 8 节写「在第 12、24 步(第 6.2 节的检查步)与第 30 步各做一次检查」。
   - 新的第 6.2 节规定 a_0 ≥ 0.50 时从第 3 步起每 3 步检查。Z 的学习率为 0，a 一直等于 a_0，即 F 阶段 1 终点的 Acq2。所以括号中「第 6.2 节的检查步」只在 a_0 < 0.50 时成立。
   - 上限的前提是「每次训练的起点都有 a_0 ≥ 0.50」。若把这个前提和第 6.2 节也用在 Z 上，Z 每个种子检查 10 次（G'7）：n_chk 1830，上限 10.9425 小时，超过 H = 12.5 时的 ST11 界限 10.9375 小时，按 H 的规则应取 13.0。
   - 不过，协议第 8 节明列了三个步、条件 (ii) 写的是「三次检查」，ARM_SPACE.json 的 `references.Z.checks` 为 [12, 24, 30]。这些执行性条文都固定为 3 次，Executor 的上限也用 3 次，所以我不计为不一致。
   - 按 SB1，F 阶段 1 终点的 Acq2 约为 0.025，实际情形下不会出现这个冲突。ST11 的估算按第 13 节固定的计数，也不受这一读法影响。
   - 建议把括号改为「固定,不按第 6.2 节的 a_0 规则」之类，或登记为 MINOR。
2. **v1b TEST 的两个文件哈希仍未核对**（cbbc5b56…、d55fae41…），原因与第 1 轮相同：核对要用 TEST。
3. **__pycache__**：仓库中只有 metrix/e1-v1b/src/metrix_e1v1b/__pycache__，时间为 05:22:11 UTC，早于我两轮的运行，已被 .gitignore 忽略，不是我产生的。metrix/e2 下没有 __pycache__。本轮没有写 scratchpad。

## 运行后的 git status --short（原始输出）
```
M  metrix/e2/ARM_SPACE.json
M  metrix/e2/DATA_MANIFEST.json
M  metrix/e2/METRIX_E2_PROTOCOL.md
A  metrix/e2/audit/da_r1_a_hashes.py
A  metrix/e2/audit/da_r1_a_hashes_stdout.txt
A  metrix/e2/audit/da_r1_bcd_split_leak.py
A  metrix/e2/audit/da_r1_bcd_split_leak_stdout.txt
A  metrix/e2/audit/da_r1_e_damage.py
A  metrix/e2/audit/da_r1_e_damage_stdout.txt
A  metrix/e2/audit/da_r1_f_streams.py
A  metrix/e2/audit/da_r1_f_streams_stdout.txt
A  metrix/e2/audit/da_r1_g_compute.py
A  metrix/e2/audit/da_r1_g_compute_stdout.txt
A  metrix/e2/audit/da_r1_h_rag.py
A  metrix/e2/audit/da_r1_h_rag_stdout.txt
A  metrix/e2/audit/da_r1_h_rag_values.json
A  metrix/e2/audit/da_r1_lib.py
M  metrix/e2/audit/e2_compute_estimate.py
M  metrix/e2/audit/e2_compute_estimate_stdout.txt
A  metrix/e2/reviews/commit-dc1cb9f95cdf/code-reviewer_r1.md
A  metrix/e2/reviews/commit-dc1cb9f95cdf/code-reviewer_r1_extract_stdout.txt
A  metrix/e2/reviews/commit-dc1cb9f95cdf/code-reviewer_r1_invocation.txt
A  metrix/e2/reviews/commit-dc1cb9f95cdf/code-reviewer_r1_prompt_check.txt
A  metrix/e2/reviews/commit-dc1cb9f95cdf/data-auditor_r1.md
A  metrix/e2/reviews/commit-dc1cb9f95cdf/data-auditor_r1_extract_stdout.txt
A  metrix/e2/reviews/commit-dc1cb9f95cdf/data-auditor_r1_invocation.txt
A  metrix/e2/reviews/commit-dc1cb9f95cdf/data-auditor_r1_prompt_check.txt
A  metrix/e2/reviews/commit-dc1cb9f95cdf/extract_final.py
A  metrix/e2/reviews/commit-dc1cb9f95cdf/prompt_eq.py
A  metrix/e2/reviews/commit-dc1cb9f95cdf/step0_tools.txt
?? metrix/e2/audit/da_r2_a_hashes.py
?? metrix/e2/audit/da_r2_a_hashes_stdout.txt
?? metrix/e2/audit/da_r2_common.py
?? metrix/e2/audit/da_r2_e_damage.py
?? metrix/e2/audit/da_r2_e_damage_stdout.txt
?? metrix/e2/audit/da_r2_g_compute.py
?? metrix/e2/audit/da_r2_g_compute_stdout.txt
?? metrix/e2/reviews/tree-6c0c94020f94/
```
- 以 M / A 开头的各行，是 Executor 在我运行之前就已暂存的改动。
- `?? metrix/e2/reviews/tree-6c0c94020f94/` 在我运行前已存在，是 Executor 的调用记录。
- `?? da_r2_*` 共 7 个文件，是本轮我写的全部文件。
- `git diff --stat` 输出为空，即没有改动任何已跟踪文件的工作区内容。HEAD 仍为 dc1cb9f95cdf222e900434833bf0b41497fdf616。

本轮文件（都在 /home/user/OpenMythos/metrix/e2/audit/ 下）：
- 脚本：da_r2_common.py、da_r2_a_hashes.py、da_r2_e_damage.py、da_r2_g_compute.py
- stdout：da_r2_a_hashes_stdout.txt、da_r2_e_damage_stdout.txt、da_r2_g_compute_stdout.txt

结论：PASS