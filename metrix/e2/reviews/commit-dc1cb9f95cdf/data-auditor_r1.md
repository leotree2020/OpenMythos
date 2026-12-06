data-auditor 第 1 轮审计报告：METRIX-E2 协议草案，提交 dc1cb9f95cdf222e900434833bf0b41497fdf616（分支 metrix-e2 的 HEAD）

先说结论。A 到 H 要求复算的数字中，有一处不一致：协议第 4.2 节写的「15」，按池的大小算应为 10。其余全部与 Executor 的值和 manifest 一致，包括全部哈希、批次、重合、泄漏、D1/D2 数量、F-rep 次数、算力和 RAG。按定义，任一项不一致即为 BLOCK，所以结论是 BLOCK。修法只是改一个数字。

## 0. 执行方式与约束

**定义文件**
- 读的是仓库中的 .claude/agents/data-auditor.md。
- 写入位置有一处出入。定义的「只写入」一条列出的是 metrix/e1-pilot/audit/ 与 metrix/e1-v1/audit/，同时又写明「当前阶段的那一个，由调用文字指明」。调用文字指定的本阶段目录是 metrix/e2/audit/，文件名用 da_r1_ 前缀。我按调用文字执行，只写了这个目录。请 Executor 或 Review Gate 知悉这处出入。

**运行环境**
- Claude Code 远程云容器，主机名 vm，只用 CPU。
- Python 3.13.18，用 /tmp/claude-0/s/640774189447/scratchpad/venv/bin/python，每次都带 -B。
- transformers 5.22.2、tokenizers 0.23.3、pyarrow 26.0.1。
- 只加载了分词器（Qwen 与 parcae 的 tokenizer 文件），没有加载任何模型权重。
- 设置了 HF_HUB_OFFLINE=1 与 TRANSFORMERS_OFFLINE=1，没有任何网络下载。

**独立性**
- 所有检查都在 metrix/e2/audit/da_r1_lib.py 与各 da_r1_*.py 中，由我按协议条文自写。
- 没有 import、调用或复制 e2_selfcheck.py、e2_compute_estimate.py，也没有用 v1b 包中的任何代码，包括生成函数，以及 v1 / v1b 的 audit 脚本。
- 以下部分全部从条文重写：名字生成（含答案等长规则、reject_if、锚文本规则）、facts、train_F、dev_qa、候选、锚文本、D1 窗口、D2 题面、L1–L8、批次、数据流、算力公式、RAG。
- 读取的只有冻结的 v1b JSON（git show cad9de8e…:路径）、E2 的四个 JSON、v1b 的 preflight_record.json 和 SB1 的 sb1_result.json / sb1_batches.json。e2_selfcheck_values.json 与 stdout 只作比对对象。
- 我重写的生成器重现了 v1b 冻结的 Pilot、V1 与锚文本的全部参考哈希（见 A），由此验证了重写本身。
- 附带说明：调用文字说生成器位于冻结提交 cad9de8 的 metrix/e1-v1b/src/。实际上 cad9de8 下没有 src/ 目录（git ls-tree 只有协议、四个 JSON、audit、reports、reviews、tasks），src 是在实现提交 55df9365 中加入的。我没有使用它，这一点不影响结论。

**TEST**
- MMLU test 的 parquet 没有打开，它的行数取自冻结 v1 manifest 中记下的 14042。
- eval_sets.jsonl 中 test 行只按行首正则 `^\{"domain": "([^"\\]*)", "split": "([^"\\]*)", ` 计数，没有解码或解析。我只解析了 split == "dev" 的行，用于 A 中重生成 V1 的 general_dev。
- 没有打开任何 test_details、st10_record.json 或 TEST 记录。

**中间文件**
- 运行中在 scratchpad 写了一个缓存 /tmp/claude-0/s/640774189447/scratchpad/da_r1_cache.json，由脚本 A 生成。后续脚本读入时会重新核对 Pilot、V1、E2 facts、锚文本与 V1 d2_dev 的参考哈希，不一致即 assert 失败。

**运行命令**：仓库根目录下依次运行，每个脚本的完整 stdout（含 stderr）存为同名的 _stdout.txt。
```
PY=/tmp/claude-0/s/640774189447/scratchpad/venv/bin/python; A=metrix/e2/audit
for s in a_hashes bcd_split_leak e_damage f_streams h_rag g_compute; do $PY -B $A/da_r1_$s.py > $A/da_r1_${s}_stdout.txt 2>&1; done
```
- 全部退出码为 0。
- 运行时间：2026-12-06 06:09:07 到 06:11:16 UTC。
- 加入「15」的显式比对后，da_r1_e_damage.py 在 06:12 UTC 重跑一次，stdout 已覆盖。

## A. 输入与哈希

命令：`$PY -B metrix/e2/audit/da_r1_a_hashes.py`。完整输出在 metrix/e2/audit/da_r1_a_hashes_stdout.txt，结论行为 `ITEM A RESULT: ALL EQUAL`。原始输出摘录：
```
== A0. frozen protocol / JSON bytes (git show <commit>:<path> | sha256) vs E2 DATA_MANIFEST.reused_frozen_files
  v1b@cad9de8 METRIX_E1V1B_PROTOCOL.md   827cd6aa…7f435  == expected
  v1b@cad9de8 DATA_MANIFEST.json   2a35d40c…f6767 == expected; SPLIT 667943a5…0a40b == expected; DAMAGE 5a05e5e7…588cd == expected; TARGET_SPACE 0e793349…f3808 == expected
  v1@9a19e70 METRIX_E1V1_PROTOCOL.md   df710d1c…a504e  == expected; worktree bytes == frozen bytes (5 files): True
== A1. input files sha256 vs frozen v1b values
  qwen_tokenizer/tokenizer.json aeb13307…dae4 == expected; tokenizer_config.json d5d09f07…8101 == expected; vocab.json ca10d7e9…0910 == expected; merges.txt 8831e4f1…04d5 == expected
  anchor parquet shard_00000.parquet 6a3450ea745ee6b6830c09819c0f2c72682eba443022de595bcb50ceb3092c22 == expected
  parcae tokenizer.json e0021e26057088d68047dbe6e77e2ba1c9fe9ae45bae3df9d67d48c82405ea77 == expected
  eval_sets.jsonl (repo) 8816fe5a39d8b89e8c4203bf7d660e798faa471d2b72b5ce43c411cf5925a155 == expected; worktree bytes == HEAD blob True
  MMLU all/validation parquet 66cdf0b090ccb657d18d13cd81e31fdc55c3467da9642ffb178653268a97c8ef == expected
  MMLU all/test parquet: not present, not downloaded, not opened (TEST)
== A2. templates: 32 == expected; templates whose normalized text / sha256 differ from manifest 0; template_set_sha256 2b52411326c218e9c51d947b2f4e0d77b0cdd5d6237f9ce25b57a872c48ce28f == expected
== A3. (own regeneration vs v1b reference hashes)
  anchor_text.jsonl canonical 2089e656…46da5 == expected; anchor decoded texts canonical 8828bc4f…2408 == expected
  Pilot facts 406c8801…6b97 == expected; V1 facts 0fc5ad81…01f4 == expected; V1 facts.jsonl 4eeee6d1…07a9 == expected
  V1 train_F.jsonl fb1d8006…9511 == expected; V1 dev_qa.jsonl 39ea5ea1…c7ce == expected; V1 candidates.json 79600769…35c3 == expected
  V1 general_dev.jsonl e8350160464963e684e0c58826d53250dec4de366a716d3111aa8ec5089ce281 == expected (400 windows, excluded L8 0, L6 0)
  V1 d2_dev.jsonl f40c146a3da500f13797dcfedfb2932e8a5dc88a6b43cbd423bf8fb549a688be == expected (800 items, excluded 0, rows visited 800)
== A4. E2 facts: 320 (learned 240, unread 80), strings 640, distinct 640, distinct (lowercase) 640
  E2 facts (fact list) ecaf8719509e02ec4590d8c151e3a4aeda8ac71e831defaf14507d17a935cdbb == expected
  E2 facts.jsonl 87470d2dfcd547f2c0c56e320c39989b8b6d6efebf10e82a56033e86dd2a5b84 == expected
  E2 train_F.jsonl 374a759ced0e79c90703f1937856a64cae52b14b66516a74b9eb32b3e1e2b096 == expected
  E2 dev_qa.jsonl d2f91fb395cfca1a4caa2a47cdb55806e9390a54da4ad026d89853aa414b59fa == expected
  E2 candidates.json 9a74a130148bba649000c591c9518087c0830c9c19e5f140eecfad96e4bb368d == expected
  E2 anchor_text.jsonl 2089e656…46da5 == expected
  draws per cell (entity, answer, target): 8 cells all "same" as DATA_MANIFEST authoring_draws_per_cell (e.g. capital/natural 89 233 [3,3]; river/natural 116 324 [3,3])
  entity draws 40-116, answer draws 79-324 (protocol 2.1: entity 40-116, answer 79-324); second generation of E2 facts identical True
```
与 Executor 是否一致：全部一致。

## B. 两批

命令：`$PY -B metrix/e2/audit/da_r1_bcd_split_leak.py`，B、C、D 共用这一个脚本。完整输出在 da_r1_bcd_split_leak_stdout.txt，结论行为 `ITEMS B/C/D RESULT: ALL EQUAL`。原始输出摘录：
```
  batch 1 list == SPLIT_MANIFEST batches.batch1  True; batch 2 list == SPLIT_MANIFEST batches.batch2  True
  batch1 sha256 16c500ac98427f241676c884357c45d712bc9e2f49c098061992019246557706 == ; batch2 sha256 a4b3374a5039163d0ff07f6417e9a6e8cbf022bb9490259743aa937a563bdd0b ==
  sizes (120, 120); intersection 0; union size 240; union == the 240 learned fact_ids True
  batch1/batch2 composition: 8 (stratum/relation) cells x 15 each, same composition True; each cell's 30 learned contiguous True
  train_F rows of batch 1 / batch 2 (120, 120); batch row order == batch list order True
  cross-batch distractors, batch1 facts per count {'0': 17, '1': 39, '2': 45, '3': 19} ==
  cross-batch distractors, batch2 facts per count {'0': 9, '1': 56, '2': 41, '3': 14} ==
  V1 batch1 sha256 == SB1 batch1 sha256 8feb82b7…a203 ==; V1 batch2 sha256 == SB1 batch2 sha256 7ff8de77…55e6 ==
```
与 Executor 是否一致：全部一致。最后一行另外说明，第 2.3 节的规则用在 V1 数据上，得到的正是 SB1 的两批，即规则与 SB1 相同。

## C. 与 Pilot、V1 的 fact 层面重合

原始输出摘录（脚本同 B）：
```
  vs Pilot (160 facts): (a) 0; (b) 0 (extra: any stratum 0; full Levenshtein 0); (c) 0; identical triples 0 (case-insensitive 0; (entity,answer) pairs ci 0);
     case-sensitive equal strings 0; entities ci 0; answers ci 0 (entity-entity 0; answer-answer 0); L7-style total 0
  vs V1 (v1 and v1b) (320 facts): 全部同上为 0
  L7 = sum of the six 0 ==; L7 vs_V1 (0, 0, 0) ==; L7 vs_Pilot (0, 0, 0) ==; E2 fact_ids all start with 'E2-' True
```
与 Executor 是否一致：全部一致，各项都是 0。

## D. DEV 部分的泄漏、候选可行性与 split

原始输出摘录（脚本同 B）：
```
  template sets: {'TRAIN': 4, 'DEV': 8, 'TEST': 12, 'Y': 8}
  L1 0 ==; L2 0.2 == (max pair capital.DEV.1 / capital.TRAIN.1)
  L3a (160 strings) occurrences in train_F + anchor_text 0 ==  {'train_F': 0, 'anchor_text': 0}
  L3b (240 learned answers) in anchor_text 0 ==   (extra: all 640 E2 strings in anchor_text 0)
  L4 (640 DEV questions) verbatim in train_F / anchor_text 0 == (case-insensitive 0)
  L5 0 ==  (duplicates after lowercasing 0; fact_ids distinct 320)
  candidate feasibility: 16 cells (relation, stratum, exposure, K_st); learned cells 30 answers (pool 29), unread cells 10 answers (pool 9)
    number of cells 16; min answers per cell 10; min pool per fact 9; cells with fewer than 4 answers: []
    (K_st,K_qa): capital nat 3,3 / rnd 6,6; currency nat 3,3 / rnd 5,5; founder nat 3,3 / rnd 5,5; river nat 3,3 / rnd 6,6
    candidate lists violating the four constraints / distinctness: 0
    exposure-matching violations on train_F (substring ci / whole-word): 0 / 0 (Executor selfcheck: 0)
  splits: learned 30 + unread 10 per cell True; learned/unread (240, 80); learned ∩ unread 0; train_F one row per learned fact, none for unread;
    dev_qa 2 per fact for 320 facts; templates TRAIN / DEV only; batch ∩ unread (0, 0); E2 ∩ (Pilot ∪ V1) fact_ids 0
```
L6、L8 中 D2 DEV 的部分在 E 中计算，均为 0，一致。D1 DEV 的 L6、L8 按协议推迟到第 12 节第 1 步，本轮不可复算，见第 4.2 节与第 15 节第 2 项的待决字段。
与 Executor 是否一致：全部一致。四重约束下候选最少的 cell 有 10 个答案，即每条 fact 最少 9 个候选，没有不足 4 的 cell。

## E. D1、D2 排除之后的可用量

命令：`$PY -B metrix/e2/audit/da_r1_e_damage.py`。完整输出在 da_r1_e_damage_stdout.txt，结论行为 `ITEM E RESULT: MISMATCHES: v1b exclusions per domain above which E2 TEST can be short (protocol 4.2 text: 15)`。原始输出摘录：
```
  lines 1200 ; lines whose prefix does not match the v1 section 0 regex: 0
  rows by (domain, split): books/c4/fineweb/wikitext: dev 100, test 200 each
  <每个领域相同> dev rows 100 (Pilot DEV 25, v1/v1b DEV 100, free 0); test rows 200: Pilot TEST 25 (0-24), v1b TEST 100 (25-124 if none excluded), free 75 (125-199);
     E2 TEST pool 125-164 (40), E2 DEV pool 165-199 (35); pools disjoint True; pools inside free True; pools cover free True
  DEV pool size 35 ==; TEST pool size 40 ==; DEV / TEST windows per domain (30, 30) ==
  slack: DEV pool 35 - 30 = 5 rows; TEST pool 40 - 30 = 10 rows
  worst-case arithmetic: E2 TEST pool short of 30 (no own exclusion) when v1b excluded x > 10 windows in a domain; v1b TEST reaches the E2 DEV pool (165) when x > 40
  v1b exclusions per domain above which E2 TEST can be short (protocol 4.2 text: 15) 10  MISMATCH; Executor/manifest: 15
== E2. D2 DEV
  validation rows 1531 ==; V1 DEV rows 800 ==; free rows 731 ==
  sequential exclusion counts: {'skip_v1_dev_row': 800, 'prompt_equal_to_v1_dev_prompt': 2}
  independent counts over the 731 free rows: {'not_4_options_or_bad_answer': 0, 'L8_E2_string': 0, 'L6': 0, 'prompt_equal_to_v1_dev_prompt': 2}
  eligible after all exclusions 729 ==; E2 d2_dev items 700 ==
  last order position used: 0-based index 1464, i.e. the 1465-th position == 1465
  E2 d2_dev.jsonl canonical sha256 977d45060e284a561d8e76dc75c326f1e8df31e9e9b216238264f5037ffc659a ==
  L6 D2 DEV 0 ==; L8 D2 DEV 0 == (regex variant 0; with V1 strings 0; with Pilot strings 0; token-id 13-grams report only 0)
  E2 D2 DEV rows ∩ V1 DEV rows 0; prompts ∩ V1 DEV prompts 0; distinct source rows 700; subjects 57
  D2 TEST rows (frozen v1 footer count) 14042 ==; free upper bound 13242 ==
```
与 Executor 是否一致：
- 所有计数、池的位置与大小、D2 的排除数、可用数、末位与 sha256 都一致。
- **不一致一处**：协议第 139 行（第 4.2 节「缩小的理由」）写「v1b 每个领域排除超过 15 个窗口时 E2 TEST 才可能不足」。
  - TEST 池是第 125–164 行，共 40 行，要取 30 行，余量是 10。
  - v1b 若在某领域排除了 x 个窗口，它的 TEST 最远用到第 124 + x 行。最坏情形下，E2 TEST 池会失去 x 行，只剩 40 − x 行。
  - 因此 x > 10 时，E2 TEST 即可能不足 30（未计 E2 自身的排除）。若再算上 E2 自身的排除，x = 0 时也可能不足。
  - 「15」应为「10」，或改写为「v1b 排除数与 E2 TEST 自身排除数之和超过 10」。
  - 条款本身（不足即 ST10）与所有数据、哈希、门槛都不受影响。
- 附带说明：我检查文件位置时 grep 碰巧显示了 metrix/e2/reviews/commit-dc1cb9f95cdf/code-reviewer_r1.md 中的一行，可见 code-reviewer 对同一处也报了 MINOR。我的结果是在看到这一行之前，由脚本独立算出的。
- 本轮不可复算（按协议设计，不计入不一致）：D1 DEV 池行的 L8、L6 与「等于 V1 DEV 窗口」的排除、general_dev.jsonl 的参考哈希（第 15 节待决字段）、v1b TEST 是否越过第 124 行（第 10 步才核对）。

## F. F-rep1 与 F-rep4 的取到次数

命令：`$PY -B metrix/e2/audit/da_r1_f_streams.py`。完整输出在 da_r1_f_streams_stdout.txt，结论行为 `ITEM F RESULT: ALL EQUAL`。原始输出摘录：
```
  seed 101 / 202 / 303 / 909（四个种子相同）:
    F-rep1 after 60 steps {0: 60, 1: 60}; after 120 {1: 120}; after 240 {2: 120}
    F-rep4 after 60 {2: 120}; 120 {4: 120}; 240 {8: 120}; 360 {12: 120}
  F-rep1 batch-2 part: steps with a repeated row: 101 → 0, 202 → 0, 303 → 0, 909 → 1 (step [69]); batch-2 rows by draws after 240: {14: 120}
  F-rep1: batch-1 facts drawn by step 60 in all three seeds (101, 202, 303) 18 ==
```
与 Executor 是否一致：全部一致。

## G. 算力

命令：`$PY -B metrix/e2/audit/da_r1_g_compute.py`。完整输出在 da_r1_g_compute_stdout.txt，结论行为 `ITEM G RESULT: ALL EQUAL`。原始输出摘录：
```
  constants t_F 0.2075… t_A 0.3490… t_chk 15.9327… t_ev 122.3338… t_load 5.5233… t_save 18.9085… t_reload 20.5857… G 689.5618… all ==
  kappa: Executor 2.759685; mine (da_r1_h_rag.py) 2.759685
  checks to S_max 240: 77; 360: 117; S_max multiples of 12 and 3 True; Z checks 3
  n_G 1, n_load 14, n_reload 39, n_save 21, n_F 4050, n_A 1440, n_chk 1746, n_ev 22, n_rag_dev 1, n_test 22, n_rag_test 1 — all ==
  SB1 (E2 rule): F-stage1 q0 36 s* 78 (197/240) checks 17; F-seq q0 36 s* 54 (67/80) 9; F-rep4 q0 48 s* 126 (49/60) 30; A-stage1 q0 36 s* 60 (101/120) 11; A-seq q0 36 s* 42 (97/120) 5; F-rep1 assumed (63, 12) ==
  segments upper/expected (h): 1 0.3208/0.3208; 2 1.2483/0.4237; 3 1.1987/0.2637; 4 1.7505/0.5550; 5 1.1987/0.3051; 6 1.1987/0.3741; 7 2.4507/0.5085; 8 0/0; TEST 1.2043/1.2043 — all ok
  upper total 10.571 ==; expected total 3.955 ==; checks share 73.1 ==; H 12.5 == (upper/0.875 = 12.0809); ST11 bound 10.9375 ==; margin 0.367 ==; break-even t_chk 16.69 ==
  trial terms {'load': 5, 'F': 84, 'A': 24, 'chk': 16, 'save': 3, 'reload': 7, 'ev': 3, 'rag_dev': 1, 'test': 1} → 0.38 ==
  disk: v1b checkpoint 6882431195 bytes; 25 checkpoints; 172.0 GB; suggestion 250 GB — all ==
  kappa sensitivity: 2.759685 → upper 10.5707 / H 12.5; 3.046429 (context only) → 10.5951 / 12.5; 3.312415 (chat only) → 10.6177 / 12.5
  S-table vs sb1_result.json: coarse/fine (12, 6); 0.8208; 0.8417; 0.22→0.73; 0.6042 (−0.217); 0.5958 (−0.246); 0.825; Acq2 0.025/0.0167; N 0.2125; GPU s 739/925/679; 57023660032 (0.670) — all ==
```
与 Executor 是否一致：全部一致。
- 上限中的检查次数与第 6.2 节的检查规则、S_max 相符：最坏情形是第 12 步就转为每 3 步检查，S_max 240 时 77 次，360 时 117 次。
- 预期值所用的 SB1 步数，按 E2 规则读 sb1_result.json 后一致。注意 E2 每 3 步检查，而 SB1 每 6 步，因此 s* 在 E2 中可能早 3 步。

## H. RAG

命令：`$PY -B metrix/e2/audit/da_r1_h_rag.py`。完整输出在 da_r1_h_rag_stdout.txt，另写了 da_r1_h_rag_values.json。结论行为 `ITEM H RESULT: ALL EQUAL`。原始输出摘录：
```
  library 240; DEV questions 640; learned 480; own sentence at rank 1 480/480 ==; in top 4 480/480 ==
  questions with a tie at rank 4 (score of 4th == score of 5th) 618 ==   (extra: 4th score shared anywhere: 640)
  chat  plain 14772 rag 48931 ratio 3.312415
  ctx   plain 16692 rag 50851 ratio 3.046429
  full  plain 77648 rag 214284 ratio 2.759685
  plain 77648 ==; RAG 214284 ==; kappa 2.759685 ==
```
与 Executor 是否一致：全部一致。κ 的口径是「每问 4 个候选的完整打分输入的 token 数之和」。

## 不影响一致性判断、供 Review Gate 参考的观察

1. **κ 的口径没有写出**：协议第 8、13 节只写「拼接后的输入 token 数为原方式的 2.76 倍」，没有说明是 4 个候选完整输入的总和。按其它口径，κ 为 3.05 或 3.31。三种口径下的上限分别为 10.571、10.595、10.618 小时，H 都是 12.5。
2. **E2 DEV 没有排除与 v1b TEST 内容相同的单位**：E2 的 DEV（D1 窗口、D2 题面）排除了与 V1 DEV 相同的内容，但没有排除与 v1b TEST 内容相同的单位。按行或位置两者不相交；内容只能在第 10 步才能核对，而第 10 步的核对只针对 E2 TEST。若要严格满足 Task Order 三.3 的「全部条目」，可以考虑在第 10 步加一项「E2 DEV 与 v1b TEST 内容相同的单位数」，只计数。由于 D2、D2c 只是次要 DEV 指标，影响很小。
3. **未核对的引用值**：v1b TEST 的两个文件哈希（cbbc5b56…、d55fae41…），我没有与 st10_record.json 核对，因为本轮不打开 v1b TEST 记录。

## 运行后的 git status --short（原始输出）

```
?? metrix/e2/audit/da_r1_a_hashes.py
?? metrix/e2/audit/da_r1_a_hashes_stdout.txt
?? metrix/e2/audit/da_r1_bcd_split_leak.py
?? metrix/e2/audit/da_r1_bcd_split_leak_stdout.txt
?? metrix/e2/audit/da_r1_e_damage.py
?? metrix/e2/audit/da_r1_e_damage_stdout.txt
?? metrix/e2/audit/da_r1_f_streams.py
?? metrix/e2/audit/da_r1_f_streams_stdout.txt
?? metrix/e2/audit/da_r1_g_compute.py
?? metrix/e2/audit/da_r1_g_compute_stdout.txt
?? metrix/e2/audit/da_r1_h_rag.py
?? metrix/e2/audit/da_r1_h_rag_stdout.txt
?? metrix/e2/audit/da_r1_h_rag_values.json
?? metrix/e2/audit/da_r1_lib.py
?? metrix/e2/reviews/
```
- `?? metrix/e2/reviews/` 在我运行之前就已存在，是 Executor 的调用记录，不是我写的。
- `git diff --stat HEAD` 输出为空，即没有改动任何已跟踪文件。
- HEAD 仍为 dc1cb9f95cdf222e900434833bf0b41497fdf616。
- 没有在任何位置生成 __pycache__。

## 需要处理的一处

协议第 139 行（第 4.2 节）的「超过 15 个窗口」应改为「超过 10 个窗口」，或改写为「v1b 排除数与 E2 TEST 自身排除数之和超过 10」。改完后，可用 da_r1_e_damage.py 第 2 轮复核。

结论：BLOCK