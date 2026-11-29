# data-auditor, round 1, staged tree 6f7972fd1747ff0754032df3ca998c93d6d88263 (E1-V1 implementation stage A, work commit)
# extracted unchanged from the subagent transcript data-auditor_round1_transcript.jsonl by metrix/e1-pilot/reports/round6/review_extract.py
---
先读了仓库中的 .claude/agents/data-auditor.md（暂存区版本），以它为完整定义。frontmatter 的 tools 行为 `Read, Grep, Glob, Write, Bash`，与已加载的定义一致。可写目录是 metrix/e1-v1/audit/。

**数据审计报告：E1-V1 IMPLEMENTATION 阶段 A，第 1 轮**

审查对象：暂存区 tree 6f7972fd1747ff0754032df3ca998c93d6d88263，HEAD dd91cab249d0b87467be2e68af56853659fd7b30。

运行环境：主机 `vm`，只有 CPU 的虚拟机。Python 用的是 `/tmp/claude-0/-home-user-OpenMythos/f18fe690-a61b-5ff9-ae8e-2ef1e980ae8e/scratchpad/venv/bin/python -I`（CPython 3.13.18，transformers 5.22.2，tokenizers 0.23.3，huggingface_hub 2.4.0，pyarrow 26.0.1）。

只加载了分词器：Qwen 的四个分词器文件和 parcae 的 tokenizer.json。没有下载、也没有加载任何模型权重，没有用 GPU。

TEST 的处理：
- MMLU test parquet 只对整个文件求了 sha256，并读了文件尾的行数。
- eval_sets.jsonl 的 test 行只按行首字节正则匹配后计数，没有解码，也没有做 JSON 解析。
- 没有构造任何 TEST 文件。

独立性：没有 import、调用或复制 Executor 的代码。全部脚本是这一轮新写的：
- /home/user/OpenMythos/metrix/e1-v1/audit/ia_lib.py
- /home/user/OpenMythos/metrix/e1-v1/audit/ia_1_inputs.py
- /home/user/OpenMythos/metrix/e1-v1/audit/ia_2_regen.py
- /home/user/OpenMythos/metrix/e1-v1/audit/ia_3_leakage.py
- /home/user/OpenMythos/metrix/e1-v1/audit/ia_4_cands_split.py
- /home/user/OpenMythos/metrix/e1-v1/audit/ia_5_testpaths.py

Executor 的 damage_data.py、leakage.py、data.py、frozen.py、interpretations.py 只读过，用于第 5 项，并且是在我自己的生成已经与参考哈希一致之后才读的。

完整 stdout 在 /home/user/OpenMythos/metrix/e1-v1/audit/stdout/impl_a/（待入库）：
- ia_1_inputs.txt
- ia_2_regen.txt
- ia_2_regen_repeat.txt
- ia_3_leakage.txt
- ia_4_cands_split.txt
- ia_5_testpaths.txt
- ia_run_log.txt：命令、退出码、各脚本与输出的 sha256

下载的文件和我生成的文件在 /home/user/OpenMythos/metrix/e1-v1/audit/tmp_impl_a/，不入库，审查结束后由 Executor 移出仓库。

脚本之外，我还手动执行过几条命令：
- `head -c 120 eval_sets.jsonl`：读的是第 1 行，即 fineweb/dev 行。
- 查看第一条 dev 行的字段结构。
- 对 400 条 dev 行检查 text_sha256。
- 显示 gen1/general_dev.jsonl 中两处 V1 子串的位置。

这几条都只接触 DEV，没有接触 test 行。

---

## 1. 输入文件

**命令：**
`cd /tmp && HF_HOME=/home/user/OpenMythos/metrix/e1-v1/audit/tmp_impl_a/hf_home HF_HUB_DISABLE_TELEMETRY=1 <venv>/bin/python -I /home/user/OpenMythos/metrix/e1-v1/audit/ia_1_inputs.py | tee .../stdout/impl_a/ia_1_inputs.txt`，exit=0

用的是 hf_hub_download，按冻结的 revision 下载到 audit/tmp_impl_a/inputs/。期望值有两个来源：一是解析 PROTOCOL_FROZEN 的“输入文件”表，二是 manifest 中对应的字段。

**原始输出（节选；全文见 ia_1_inputs.txt）：**
```
  qwen:tokenizer.json   ... sha256 aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4 ... -> MATCH
  qwen:tokenizer_config.json ... sha256 d5d09f07b48c3086c508b30d1c9114bd1189145b74e982a265350c923acd8101 ... -> MATCH
  qwen:vocab.json       ... sha256 ca10d7e9fb3ed18575dd1e277a2579c16d108e32f27439684afa0e10b1440910 ... -> MATCH
  qwen:merges.txt       ... sha256 8831e4f1a044471340f7c0a83d7bd71306a5b867e95fd870f74d0c5308a904d5 ... -> MATCH
  parcae:tokenizer.json SandyResearch/parcae-tokenizer@6247b5d0... sha256 e0021e26057088d68047dbe6e77e2ba1c9fe9ae45bae3df9d67d48c82405ea77 -> MATCH
  anchor:shard_00000.parquet ...@4d1138c0... size 94511680 sha256 6a3450ea745ee6b6830c09819c0f2c72682eba443022de595bcb50ceb3092c22 -> MATCH
  mmlu:validation cais/mmlu@c30699e8... sha256 66cdf0b090ccb657d18d13cd81e31fdc55c3467da9642ffb178653268a97c8ef -> MATCH
  mmlu:test       cais/mmlu@c30699e8... sha256 74a41822ce7d3def56e1682f958469c04642a5336a5ce912fa375fdb90fb25d7 -> MATCH
  eval_sets.jsonl (in repository) sha256 8816fe5a39d8b89e8c4203bf7d660e798faa471d2b72b5ce43c411cf5925a155 -> MATCH
MMLU validation rows (footer) 1531  manifest 1531  -> MATCH
MMLU test rows (footer only, no row read) 14042  manifest 14042  -> MATCH
eval_sets.jsonl rows by (domain, split), row-prefix byte regex only: {'books/dev': 100, 'books/test': 200, 'c4/dev': 100, 'c4/test': 200, 'fineweb/dev': 100, 'fineweb/test': 200, 'wikitext/dev': 100, 'wikitext/test': 200} rows not matching the prefix: 0
D1 TEST rows available per domain after skipping 25: {'books': 175, 'c4': 175, 'fineweb': 175, 'wikitext': 175}  manifest available_per_domain_after_skip 175
RESULT: PASS (mismatches 0)
```

**与 Executor 是否一致：一致。** 9 个哈希都与 t2_fetch_generate.txt 中 Executor 的值相同；test 行数 14042、行首计数、可用行数 175 也都相同。

**差异：无。**

---

## 2. 独立重新生成九个非 TEST 文件与 Pilot 的 160 条 fact

**命令：**
`<venv>/bin/python -I .../audit/ia_2_regen.py | tee .../ia_2_regen.txt`，exit=0。

又在另一个进程里重跑一次，输出写到 ia_2_regen_repeat.txt，exit=0。`cmp` 两份 stdout 结果为 identical。

生成依据只有协议正文、四个 JSON，以及 87a244db 的 Pilot 协议与 manifest（用来取 Pilot 的数量和 fact_id 规则）。

**原始输出（节选；全文见 ia_2_regen.txt）：**
```
  metrix/e1-v1/METRIX_E1V1_PROTOCOL.md blob df710d1c... worktree same listed in PROTOCOL_FROZEN: True   (四个 JSON 同样 True)
Pilot facts regenerated: 160; draws per cell: [{"answer_draws":84,"cell":"capital/natural","entity_draws":28,"target_pair":[3,3]}, ... {"answer_draws":42,"cell":"river/random","entity_draws":20,"target_pair":[6,6]}]
V1 facts: 320; draws per cell: [{"answer_draws":188,"cell":"capital/natural","entity_draws":81,"target_pair":[3,3]}, ... {"answer_draws":111,"cell":"river/random","entity_draws":40,"target_pair":[6,6]}]
S derangement attempts per cell: {"capital/natural":6,"capital/random":1,"currency/natural":10,"currency/random":2,"founder/natural":4,"founder/random":2,"river/natural":1,"river/random":1}
Y / F token ratio (+1 <|endoftext|> per sequence): F 3802, Y 4541, ratio 1.1944 ...; in [0.80, 1.25]: True
D1 DEV kept per domain {'books': 100, 'c4': 100, 'fineweb': 100, 'wikitext': 100}; excluded {}
D2 DEV: source rows 1531; items 800; rows visited 800; excluded {}; subjects 57
D2 letter tokens ' A'..' D': {'A': [362], 'B': [425], 'C': [356], 'D': [422]}
  facts.jsonl        rows  320 canonical 4eeee6d1...07a9  reference 4eeee6d1...07a9  -> MATCH
  train_F.jsonl      rows  240 canonical fb1d8006...9511  -> MATCH
  train_S.jsonl      rows  240 canonical 7ac254f6...7bd6  -> MATCH
  train_Y.jsonl      rows  480 canonical 82314e6b...96b   -> MATCH
  dev_qa.jsonl       rows  640 canonical 39ea5ea1...c7ce  -> MATCH
  candidates.json    rows  320 canonical 79600769...35c3  -> MATCH
  anchor_text.jsonl  rows  512 canonical 2089e656...6da5  -> MATCH
  general_dev.jsonl  rows  400 canonical e8350160...e281  -> MATCH
  d2_dev.jsonl       rows  800 canonical f40c146a...88be  -> MATCH
  expected_facts_canonical_sha256 got 0fc5ad81...01f4 -> MATCH
  preseed.pilot_facts_canonical_sha256 got 406c8801...6b97 -> MATCH
  anchor_text.decoded_texts_canonical_sha256 got 8828bc4f...2408 -> MATCH
  candidate_mapping_sha256 / expected_train_S / d1 authoring / d2 mmlu authoring / anchor file authoring -> MATCH
  templates: 32; normalized text / normalized_sha256 mismatches 0; template_set_sha256 2b524113...e28f -> MATCH
  32 templates identical to the Pilot SPLIT_MANIFEST.json at 87a244db28a9: True
  (PROTOCOL_FROZEN 表中 9 个文件参考值 + 3 个内容哈希均 listed: True)
== byte comparison with the Executor's generation directory .../scratchpad/gen1
  facts.jsonl ... train_F ... train_S ... train_Y ... dev_qa ... candidates.json ... anchor_text ... general_dev ... d2_dev ... pilot_facts.jsonl (e05561ac...c828)  -> IDENTICAL (10/10)
  TEST files present in the Executor directory: []
RESULT: PASS; problems: []
```

**与 Executor 是否一致：一致。**
- 9 个文件的规范化 SHA-256 与参考哈希一致，4 个内容哈希也一致。
- 10 个文件（含 pilot_facts.jsonl）与 Executor 的 gen1 逐字节相同。
- 每个 cell 的抽取次数、target_pair、S 的重抽次数、Y/F 的 token 数、D1 与 D2 的保留数和排除数，都与 Executor 的 t2 输出相同。

**差异：无。**

附注（只报告，不是 Executor 的问题）：
- general_dev.jsonl 按 manifest 的领域顺序排列，与参考哈希一致；如果按 eval_sets 的文件顺序排列，哈希不同。这说明“领域顺序”这一读法正是冻结的读法。
- 400 条 dev 行中，eval_sets 行自带的 `text_sha256` 字段与 parcae 解码 257 个 token 后文本的 sha256 一条都不相等。这个字段应当对应完整的源文本，与本协议的生成无关。

---

## 3. L1–L8 的 DEV 部分（独立实现），与 leakage_report.json 逐项比对

**命令：**
`<venv>/bin/python -I .../audit/ia_3_leakage.py | tee .../ia_3_leakage.txt`，exit=0。

输入是 Executor 的 gen1，它与我的生成逐字节相同。Pilot 的字符串取自我自己重新生成的结果。

**原始输出（节选）：**
```
L1: template sets {TRAIN: 4, DEV: 8, TEST: 12, Y: 8}; 六对两两交集均 0; L1 value 0
L2: 368 cross-set pairs (4 with both 4-gram sets empty, Jaccard taken as 0); max Jaccard 0.2 at [('capital.TRAIN.1', 'capital.DEV.1')]; pairs with Jaccard > 0: 1
L3a train_F/train_S/train_Y/anchor_text: 0 occurrences of the 160 unread strings; L3a value 0
L3b: 240 learned answers in anchor_text: 0
  sanity (report only): learned entities found in train_F by the same counter: 240 of 240
L4: 640 DEV questions verbatim in the corpora: {'train_F': 0, 'train_S': 0, 'train_Y': 0, 'anchor_text': 0} total 0 (case-insensitive variant: 0)
L5: learned 240 unread 80 fact_id overlap 0; strings 640 duplicates 0 (case-insensitive duplicates: 0)
L6: anchor distinct word 13-grams 44255, token-id 13-grams 59331
  D1 DEV (400 windows): distinct word 13-grams 72033; shared with anchor 0; windows with a shared 13-gram 0
  D1 DEV report only: shared Qwen token-id 13-grams 0
  D2 DEV (800 prompts): distinct word 13-grams 58870; shared with anchor 0
  text == decode(ids): anchor mismatches 0, D1 window mismatches 0; anchor ids <= 128: True; window ids <= 256: True
  sensitivity (auditor only): word 8-grams shared: D1 1, D2 0; 6-grams: D1 6, D2 1; 4-grams: D1 184, D2 120
L7: Pilot strings 320; (a) 0; (b) same stratum 0 (any stratum: 0); (c) 0; value 0
L8: 640 V1 strings; D1 DEV units hit 0; D2 DEV units hit 0 (lower 与 regex 两种实现一致); units where lower() changes the length 0
  report only: plain case-insensitive substring (no boundary rule): D1 2, D2 0
== comparison with the Executor's leakage_report.json (part dev, result PASS, frozen_commit 9a19e70e...)
  L1 0/0, L2 0.2/0.2 (pair in max set: True), L3a 0/0 (strings 160/160), L3b 0/0 (240/240), L4 0/0 (640/640),
  L5 0/0 (fact_id_overlap 0/0, duplicate_strings 0/0), L6 D1 0/0, L6 D2 0/0, L6 D1 token-id 0/0, units 400/400, 800/800,
  L7 0/0 (a 0/0, b 0/0, c 0/0, pilot_strings 320/320), L8 D1 0/0, L8 D2 0/0, strings 640/640  -> 全部 same
RESULT: PASS (differences 0, over limit 0)
```

**与 Executor 是否一致：一致。** 比对了 25 项（含 L6、L8 的 D1、D2 两部分和 L7 的 a、b、c），差异数为 0，所有检查都在上限内。

**差异：无。**

在 L8 中，只有两个 D1 窗口按普通子串含有 V1 字符串，而且都在单词内部：books-dev-055 的 "skirmishes" 含 'Mishes'，fineweb-dev-023 的 "disuse" 含 'Disu'。所以按协议的边界规则，两种实现都得 0。敏感度那一行说明 n-gram 检查本身能找到重叠，0 不是空检查造成的。

---

## 4. 候选可行性与 split

**命令：**
`<venv>/bin/python -I .../audit/ia_4_cands_split.py | tee .../ia_4_cands_split.txt`，exit=0。

**原始输出（节选）：**
```
(16 个 relation×stratum×exposure cell 各一行，例如)
  capital  natural learned facts 30  K_st counts {3: 30}  (K_st, K_qa) counts {(3, 3): 30}  candidates incl. own answer 30  distractor pool min 29
  capital  random  unread  facts 10  K_st counts {6: 10} ... candidates incl. own answer 10  distractor pool min 9
  founder  random  learned facts 30  K_st counts {5: 30} ... distractor pool min 29
  minimum candidates per cell (incl. own answer) 10; minimum distractor pool 9; cells with fewer than 4 candidates: []; cells whose distractor pool has fewer than 4 answers: []
  SPLIT_MANIFEST candidates.pool_sizes {'learned': 29, 'unread': 9}
  candidates.json keys == the 320 fact_ids: True; violations {}; position of the true answer {0: 82, 1: 91, 2: 82, 3: 65}
  exposure matching ...: violations {}
  facts 320 unique 320; learned 240 unread 80; learned & unread 0; fact_id format / field mismatches 0; indices 01..n per cell and class: True
  per cell (learned, unread): 8 个 cell 均 (30, 10)
  train_F rows 240 == learned set; train_S rows 240, answer_fact_ids == learned set, within the cell, fixed points 0; train_Y rows 480 (each learned fact Y_ENTITY + Y_ANSWER once)
  unread fact_ids in any training file: 0
  dev_qa rows 640: facts 320, each exactly 2, templates DEV.1 + DEV.2 True; learned 480, unread 160; no TEST template used True
  general_dev rows 400: per domain 100 each; doc_ids unique; every doc_id is a split == 'dev' row of its domain True
  d2_dev rows 800: items 0..799; source_row unique, range 4..1530; answer letters {'A': 197, 'B': 195, 'C': 199, 'D': 209}; subjects 57
  V1 fact_ids & Pilot fact_ids: 0
  TEST files present: []
RESULT: PASS; problems []
```

候选可行性按四重约束统计（同 relation、同 stratum、同暴露类别、答案 token 数相同）：
- 每个 cell 的候选数（含自身答案）最少为 10，出现在 unread cell。
- 干扰项池最少为 9。
- 不足 4 个的 cell：无。
- 每条 fact 的 4 个候选都互不相同，都来自四重约束下的池，(K_st, K_qa) 相同。
- 暴露匹配的违规数为 0：每个 learned 候选在 F、S、Y 中各恰好出现 1 次、在锚文本中 0 次；每个 unread 候选 0 次。子串计数与整词计数两种口径都是如此。

split：
- fact_id 互斥：learned 与 unread 的交集为 0，V1 与 Pilot 的交集为 0，unread fact_id 不出现在任何训练文件中。
- 数量符合协议：320 = 240 + 80；8 个 cell 都是 30 + 10；DEV 问句 640；D1 DEV 每个领域 100；D2 DEV 800。

**与 Executor 是否一致：一致。** 池大小 29 / 9 与 SPLIT_MANIFEST 相同。各 cell 的 K 值与 Executor 在 t2 中给出的 target_pair 相同。Executor 的生成在池大小检查和暴露匹配检查下都通过了（t2 RESULT: PASS），与我的违规数 0 一致。

**差异：无。**

---

## 5. TEST 代码路径（只读代码，不运行 TEST 路径）

**命令：**
`<venv>/bin/python -I .../audit/ia_5_testpaths.py | tee .../ia_5_testpaths.txt`，exit=0。

这个脚本用 ast 解析 `git show :metrix/e1-v1/src/metrix_e1v1/*.py`，不 import 也不执行这些模块。我另外通读了 damage_data.py、leakage.py、data.py、frozen.py 的相关函数，以及 tests/test_damage_data.py。

**原始输出（节选）：**
```
git index tree 6f7972fd1747ff0754032df3ca998c93d6d88263
  damage_data.build_d1_dev:210  _rows_of_split(eval_sets_path, dp.d1_dev_split)
  damage_data.build_d1_test:233  LK.verify_authorization(authorization, fz)
  damage_data.build_d1_test:234  _rows_of_split(eval_sets_path, dp.d1_test_split, per_domain_skip=dp.d1_test_skip)
  damage_data.parquet_rows:268  pq.ParquetFile(str(path))
  damage_data.build_d2_dev:304  _read_items(dev_parquet, dp.d2_dev_rows)
  damage_data.build_d2_test:314  LK.verify_authorization(authorization, fz)
  damage_data.build_d2_test:315  _read_items(test_parquet, dp.d2_test_rows)
  leakage.run_test_part:335  verify_authorization(authorization, fz)
  data.check_inputs:141  DD.parquet_rows(paths["d2_test_source"])
  data.generate:357  DD.build_d2_dev(dp, paths["d2_dev_source"], anchor, v1_strings)
  data.generate:361  DD.count_rows(paths["eval_sets"])
== first statement of each TEST builder: build_d1_test / build_d2_test / run_test_part: verify_authorization(...)
== verify_authorization: ... line 325 Raise: raise ImplementationFail(STAGE_A_REFUSAL); last statement is an unconditional raise: True
== who calls the TEST builders (outside their own definitions): none in the staged src modules
```

**判断：当前状态下，没有任何代码路径会解码 eval_sets.jsonl 的 test 行、读取 MMLU test parquet 的行，或构造 TEST 文件。**
- 通用读取函数 `_rows_of_split` 和 `_read_items` 带 test 参数的调用只有两处：build_d1_test 和 build_d2_test。这两个函数的第一条语句都是 verify_authorization，它在阶段 A 以无条件 raise 结束。
- src 中没有任何地方调用这三个 TEST 构造函数。
- data.generate 传给 build_d2_dev 的是 validation 文件。
- 对 test parquet 只有两种访问：check_inputs 对整个文件求哈希（check_file），以及 parquet_rows 读文件尾行数（`ParquetFile(...).metadata.num_rows`）。
- count_rows 只做行首正则计数。
- `write()` 在输出目录里已有 TEST 文件时拒绝写入。
- 测试中 monkeypatch 掉 verify_authorization 的两个用例，用的是 tmp_path 里人造的 eval_sets 和 parquet，不接触真实来源。

**与 Executor 是否一致：一致。** 与 damage_data.py 和 leakage.py 文档字符串中“阶段 A 拒绝一切 TEST 路径”的说法一致。

**差异：无。**

---

## 登记项（MINOR，不作为 BLOCKER）

1. **V1-I5（PENDING）的 L8 读法。** Executor 判断前后字符时读的是 lower() 之后的文本；协议写的是文本中“紧前、紧后的字符”，我的实现读原文本。两种读法只在少数特殊字符上可能不同：小写后变成 ASCII 字母数字的非 ASCII 字符（例如 U+212A 开尔文符号），或小写后长度改变的字符。
   - 对当前 DEV 没有影响：没有任何单位在 lower() 后长度改变，两种实现都得 0，按普通子串命中的也只有上面那两处单词内部的情况。
   - 但第 10 步 L8 的 TEST 部分要求 Executor 与 data-auditor 的结果一致（ST10）。建议 Review Gate 在第 10 步之前就 V1-I5 给出裁决，auditor 届时按裁决后的读法计数。
2. **text_sha256 字段（只作记录）。** eval_sets.jsonl 行中的 `text_sha256` 不对应 parcae 解码后的文本。冻结的 D1 DEV 参考哈希不受影响，不需要处理。

按 metrix/CLAUDE.md 第 10 节，data-auditor 的信任状态仍是“待验证”，本 PASS 仅作参考。

---

## 运行后的 `git status --short` 原始输出
```
M  .claude/agents/code-reviewer.md
M  .claude/agents/data-auditor.md
A  metrix/e1-v1/approvals/TEMPLATE.md
A  metrix/e1-v1/reports/impl/PROVENANCE.md
A  metrix/e1-v1/reports/impl/a/provenance_check.py
A  metrix/e1-v1/reports/impl/a/provenance_check.txt
A  metrix/e1-v1/reports/impl/a/provenance_diffs.txt
A  metrix/e1-v1/reports/impl/a/t0_step0.txt
A  metrix/e1-v1/reports/impl/a/t1_env.txt
A  metrix/e1-v1/reports/impl/a/t2_fetch_generate.txt
A  metrix/e1-v1/reports/impl/a/t3_leakage.txt
A  metrix/e1-v1/reports/impl/a/t4_approvals.txt
A  metrix/e1-v1/reports/impl/a/t5_pytest.txt
A  metrix/e1-v1/requirements.lock
A  metrix/e1-v1/src/metrix/e1_v1/__init__.py
A  metrix/e1-v1/src/metrix/e1_v1/check_leakage.py
A  metrix/e1-v1/src/metrix_e1v1/__init__.py
A  metrix/e1-v1/src/metrix_e1v1/_cli.py
A  metrix/e1-v1/src/metrix_e1v1/approvals.py
A  metrix/e1-v1/src/metrix_e1v1/damage_data.py
A  metrix/e1-v1/src/metrix_e1v1/data.py
A  metrix/e1-v1/src/metrix_e1v1/errors.py
A  metrix/e1-v1/src/metrix_e1v1/frozen.py
A  metrix/e1-v1/src/metrix_e1v1/interpretations.py
A  metrix/e1-v1/src/metrix_e1v1/leakage.py
A  metrix/e1-v1/src/metrix_e1v1/names.py
A  metrix/e1-v1/tests/conftest.py
A  metrix/e1-v1/tests/test_approvals.py
A  metrix/e1-v1/tests/test_damage_data.py
A  metrix/e1-v1/tests/test_data_hashes.py
A  metrix/e1-v1/tests/test_environment.py
A  metrix/e1-v1/tests/test_leakage.py
A  metrix/e1-v1/tests/test_st12.py
?? metrix/e1-v1/audit/ia_1_inputs.py
?? metrix/e1-v1/audit/ia_2_regen.py
?? metrix/e1-v1/audit/ia_3_leakage.py
?? metrix/e1-v1/audit/ia_4_cands_split.py
?? metrix/e1-v1/audit/ia_5_testpaths.py
?? metrix/e1-v1/audit/ia_lib.py
?? metrix/e1-v1/audit/stdout/impl_a/
?? metrix/e1-v1/audit/tmp_impl_a/
?? metrix/e1-v1/reviews/tree-6f7972fd1747ff0754032df3ca998c93d6d88263/
```
- 带 M 和 A 的条目是 Executor 原有的暂存内容。`git write-tree` 仍为 6f7972fd1747ff0754032df3ca998c93d6d88263，工作区与暂存区一致。
- reviews/tree-6f7972fd.../ 在本次审查之前就已存在。
- 本次只新增了 audit/ 下的 ia_*.py、stdout/impl_a/ 和 tmp_impl_a/。其中 tmp_impl_a/ 不入库。

结论：PASS
