# data-auditor round 1, E1-V1 implementation stage B first work commit, staged tree 6e4ff30388060905943e23aec83fdcf0c6bceb16
# extracted unchanged from data-auditor_round1_transcript.jsonl by metrix/e1-pilot/reports/round6/review_extract.py
---
data-auditor 报告:METRIX-E1-V1 IMPLEMENTATION 阶段 B,第一个工作提交,第 1 轮

结论:四个复算项目都与 Executor 一致,没有 BLOCKER。另有 2 条 MINOR 待登记(见文末)。按 metrix/CLAUDE.md 第 10 节,data-auditor 的信任状态仍是「待验证」,本 PASS 只作参考。

审查对象:暂存树 6e4ff30388060905943e23aec83fdcf0c6bceb16,HEAD 75361f67f619326124639a4e2d2ec5a62ea77410,分支 metrix-e1-v1-protocol-v1。

定义:先读了仓库中的 .claude/agents/data-auditor.md,按它执行。可写目录为 metrix/e1-v1/audit/。

运行环境:主机 vm,Claude Code 云端容器,只有 CPU(4 核,没有 nvidia-smi)。时间 2026-11-29 06:49:59 UTC。
- Python:/tmp/claude-0/-home-user-OpenMythos/26fd8e8e-f54e-557c-abc3-b303a7010bfb/scratchpad/venv/bin/python,带 -I -B 运行,工作目录 /tmp。
- 版本:python 3.13.18,transformers 5.22.2,tokenizers 0.23.3,jinja2 3.1.6,numpy 2.5.4。
- 只加载了 4 个分词器文件(先核对 sha256,再复制到 audit/tmp_impl_b/qwen_tokenizer/)。没有加载、下载或构造任何模型。
- 没有生成、读取或统计 TEST。没有运行 Executor 的任何代码或测试。

防范对象(Review Gate 2026-11-25 原文,按此判定):TEST 闸门要防的是「按规则办事的 Executor 在按 RUNBOOK 操作时，意外评测 TEST 两次，或在 ST10 不成立时评测 TEST」;不防有仓库写权限者的故意篡改(改写历史、伪造记录),这类风险由 GitHub 分支保护和审查记录承担。范围外的边缘情况记为 MINOR 并登记,不作为 BLOCKER。

V1-I5:本轮不涉及 L8 的 TEST 计数,只记录在此,供第 10 步沿用。

## 文件

脚本(自写,不 import、不调用、不复制 metrix/e1-v1/src、tests、reports 或 metrix/e1-pilot 的代码):
- /home/user/OpenMythos/metrix/e1-v1/audit/ib_lib.py
- /home/user/OpenMythos/metrix/e1-v1/audit/ib_0_inputs.py
- /home/user/OpenMythos/metrix/e1-v1/audit/ib_1_d2.py
- /home/user/OpenMythos/metrix/e1-v1/audit/ib_2_iso.py
- /home/user/OpenMythos/metrix/e1-v1/audit/ib_3_bootstrap.py
- /home/user/OpenMythos/metrix/e1-v1/audit/ib_4_testpaths.py

完整 stdout(须入库):/home/user/OpenMythos/metrix/e1-v1/audit/stdout/impl_b/
- ib_0_inputs.txt、ib_1_d2.txt、ib_1_d2_repeat.txt、ib_2_iso.txt、ib_3_bootstrap.txt、ib_3_bootstrap_repeat.txt、ib_4_testpaths.txt
- ib_run_log.txt:命令、退出码、两次重复运行的 cmp 结果(identical)、全部脚本与输出的 sha256

临时文件(不入库,请 Executor 移出仓库):/home/user/OpenMythos/metrix/e1-v1/audit/tmp_impl_b/(只有 qwen_tokenizer/ 下的 4 个分词器文件)。

共同的命令前缀:
```
cd /tmp; PY=/tmp/claude-0/-home-user-OpenMythos/26fd8e8e-f54e-557c-abc3-b303a7010bfb/scratchpad/venv/bin/python; A=/home/user/OpenMythos/metrix/e1-v1/audit
export HF_HOME=$A/tmp_impl_b/hf_home HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1
```

## 项目 0(前提):审查对象、冻结文件、分词器、生成数据、case 文件

命令:`$PY -I -B $A/ib_0_inputs.py > $A/stdout/impl_b/ib_0_inputs.txt 2>&1`(exit=0)

原始输出:
```
== 1. review object
HEAD 75361f67f619326124639a4e2d2ec5a62ea77410 branch metrix-e1-v1-protocol-v1
OK   HEAD = 75361f67f619326124639a4e2d2ec5a62ea77410
OK   index (git ls-files -s) equals tree 6e4ff30388060905943e23aec83fdcf0c6bceb16 entry by entry (7442 entries)
OK   no unstaged change of a tracked file (git diff --name-only empty)
== 2. frozen files (PROTOCOL_FROZEN, freeze commit 9a19e70e1bc16130368caa00bd1bf6fbc126bc8c)
OK   PROTOCOL_FROZEN names the freeze commit
OK   METRIX_E1V1_PROTOCOL.md  freeze blob sha256 df710d1c7ccf3acba4b2ae25df0a0c5f8a07d3cd8d1c02f3de65eae3c40a504e = PROTOCOL_FROZEN
OK   METRIX_E1V1_PROTOCOL.md  working tree bytes = freeze blob
OK   DATA_MANIFEST.json       freeze blob sha256 2a35d40c7192b4f8df2dfa765714340009070d9b3e4b750cee994ae78c3e6767 = PROTOCOL_FROZEN
OK   DATA_MANIFEST.json       working tree bytes = freeze blob
OK   SPLIT_MANIFEST.json      freeze blob sha256 667943a503204d689dc7baef48583652b6947ad62694825995ac6a0d9d64a40b = PROTOCOL_FROZEN
OK   SPLIT_MANIFEST.json      working tree bytes = freeze blob
OK   DOSE_SPACE.json          freeze blob sha256 44923d80614d780a010cd9742689e2fccdc949b4144b221a8de6469e898a7bc2 = PROTOCOL_FROZEN
OK   DOSE_SPACE.json          working tree bytes = freeze blob
OK   DAMAGE_MANIFEST.json     freeze blob sha256 5a05e5e7ffef7829328f2edbed2c15d4a52f2d99c4052cf30ef57a4a672588cd = PROTOCOL_FROZEN
OK   DAMAGE_MANIFEST.json     working tree bytes = freeze blob
== 3. tokenizer files (Qwen/Qwen3-1.7B @ 70d244cc86ccca08cf5af4e1e306ecf908b1ad5e)
OK   DATA_MANIFEST model.revision
OK   manifest lists exactly the 4 tokenizer files ['merges.txt', 'tokenizer.json', 'tokenizer_config.json', 'vocab.json']
files in /tmp/claude-0/-home-user-OpenMythos/26fd8e8e-f54e-557c-abc3-b303a7010bfb/scratchpad/inputs/qwen_tokenizer: ['.cache', 'merges.txt', 'tokenizer.json', 'tokenizer_config.json', 'vocab.json']
OK   tokenizer.json         sha256 aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4 = DATA_MANIFEST = PROTOCOL_FROZEN
OK   tokenizer.json         auditor copy in metrix/e1-v1/audit/tmp_impl_b/qwen_tokenizer has the same sha256
OK   tokenizer_config.json  sha256 d5d09f07b48c3086c508b30d1c9114bd1189145b74e982a265350c923acd8101 = DATA_MANIFEST = PROTOCOL_FROZEN
OK   tokenizer_config.json  auditor copy in metrix/e1-v1/audit/tmp_impl_b/qwen_tokenizer has the same sha256
OK   vocab.json             sha256 ca10d7e9fb3ed18575dd1e277a2579c16d108e32f27439684afa0e10b1440910 = DATA_MANIFEST = PROTOCOL_FROZEN
OK   vocab.json             auditor copy in metrix/e1-v1/audit/tmp_impl_b/qwen_tokenizer has the same sha256
OK   merges.txt             sha256 8831e4f1a044471340f7c0a83d7bd71306a5b867e95fd870f74d0c5308a904d5 = DATA_MANIFEST = PROTOCOL_FROZEN
OK   merges.txt             auditor copy in metrix/e1-v1/audit/tmp_impl_b/qwen_tokenizer has the same sha256
auditor tokenizer directory holds only: ['merges.txt', 'tokenizer.json', 'tokenizer_config.json', 'vocab.json']
== 4. the Executor's generated non-TEST data (/tmp/claude-0/-home-user-OpenMythos/26fd8e8e-f54e-557c-abc3-b303a7010bfb/scratchpad/gen)
file names: ['anchor_text.jsonl', 'candidates.json', 'd2_dev.jsonl', 'dev_qa.jsonl', 'facts.jsonl', 'general_dev.jsonl', 'pilot_facts.jsonl', 'train_F.jsonl', 'train_S.jsonl', 'train_Y.jsonl']
OK   no TEST file name in the generation directory
OK   facts.jsonl        canonical sha256 4eeee6d198dede289886b9cd7941f362f3b9fba611aea551223289781de307a9 = DATA_MANIFEST files[facts.jsonl].reference_canonical_sha256
OK   train_F.jsonl      canonical sha256 fb1d80064c4c779609ef40a29151bbf1fd1f5f1e1c768c6c5360412f38819511 = DATA_MANIFEST files[train_F.jsonl].reference_canonical_sha256
OK   train_S.jsonl      canonical sha256 7ac254f6e87e017ecc6ce9945006cda1c5310c7358d69da88e5c81cfdc907bd6 = DATA_MANIFEST files[train_S.jsonl].reference_canonical_sha256
OK   train_Y.jsonl      canonical sha256 82314e6b4a5917d0d4e62e3f34f4ab80e330c8dc5b5c7395e1183809c4daf96b = DATA_MANIFEST files[train_Y.jsonl].reference_canonical_sha256
OK   dev_qa.jsonl       canonical sha256 39ea5ea1ff730cbc73d12542e10173baee83759aa4477cc930574ce93ce5c7ce = DATA_MANIFEST files[dev_qa.jsonl].reference_canonical_sha256
OK   candidates.json    canonical sha256 79600769eef1876b54bc3d174874880e8e05bab11290f97360559f99324235c3 = DATA_MANIFEST files[candidates.json].reference_canonical_sha256
OK   anchor_text.jsonl  canonical sha256 2089e656819d1fe0f6ececcc26e5cade09ee80a92c50e7c8f607fa4e0ef46da5 = DATA_MANIFEST files[anchor_text.jsonl].reference_canonical_sha256
OK   general_dev.jsonl  canonical sha256 e8350160464963e684e0c58826d53250dec4de366a716d3111aa8ec5089ce281 = DATA_MANIFEST files[general_dev.jsonl].reference_canonical_sha256
OK   d2_dev.jsonl       canonical sha256 f40c146a3da500f13797dcfedfb2932e8a5dc88a6b43cbd423bf8fb549a688be = DATA_MANIFEST files[d2_dev.jsonl].reference_canonical_sha256
== 5. case files: working tree = review tree 6e4ff30388060905943e23aec83fdcf0c6bceb16
OK   d2_contexts.json       sha256 259d00b36168c873a79cc463e4460c0c5fbee3ce2c2076642f2c1e25ec262fd8 (tree blob = working tree)
OK   iso_cases.json         sha256 f7575acef6338ad8369cf57881b2c6738b8a759f377a6fa126983c0e05a3852a (tree blob = working tree)
OK   bootstrap_cases.json   sha256 d799c6cf8c1e527262cb4b6a577816f01ea86b4f10353efdf6e01ffbaa425c80 (tree blob = working tree)
OK   src/metrix_e1v1/evaluate.py      sha256 4ea13ef6e2be33e1bff5306165a95bb92d524f0ff6d27c75bcb7a55caf7e4fb4 (tree blob = working tree; read, not imported)
OK   src/metrix_e1v1/iso.py           sha256 e463d1be9a95c129c19e92d6823c133ff30f532391a12ba4dfcd4a421917c291 (tree blob = working tree; read, not imported)
OK   src/metrix_e1v1/stats.py         sha256 a6e14c8b2184afe2087d4228e495586c5a551417d730b46e8b3c63dd59fa0b95 (tree blob = working tree; read, not imported)
OK   src/metrix_e1v1/gate_d.py        sha256 4051dbe25ef97070ffaa41e774527c930d7b4008c34a10c338dedabb512c97b9 (tree blob = working tree; read, not imported)
OK   tests/test_st12.py               sha256 48d5d537e8b42776b8277edc7be533f80cf80df74957f81c20032a2a5cd1f0ed (tree blob = working tree; read, not imported)
OK   reports/impl/b/cases.py          sha256 29209fb21d4c4fd0e66337f6a2da99dfc7b75c3a4c5fcbf5b4f1914aaabfa0fd (tree blob = working tree; read, not imported)
RESULT: PASS
```

是否与 Executor 一致:一致。九个文件的规范化 SHA-256 与 Executor 的 t2_generate_cases.txt 及 DATA_MANIFEST 相同。所有 case 文件都从审查树的 blob 读取。

## 项目 1:D2 打分输入(协议第 0 节、第 7.1 节)

命令:`$PY -I -B $A/ib_1_d2.py > $A/stdout/impl_b/ib_1_d2.txt 2>&1`(exit=0;再跑一次写入 ib_1_d2_repeat.txt,cmp 结果 identical)

做法:
- 主路径:用 tokenizers 的 Tokenizer.from_file,加上自己用 jinja2 渲染的 tokenizer_config.json chat_template,并与手写的字面字符串比对。
- 交叉核对:transformers 的 AutoTokenizer.apply_chat_template(tokenize=False) 加 encode。

原始输出:
```
OK   tokenizer copy tokenizer.json sha256 = DATA_MANIFEST
OK   tokenizer copy tokenizer_config.json sha256 = DATA_MANIFEST
OK   tokenizer copy vocab.json sha256 = DATA_MANIFEST
OK   tokenizer copy merges.txt sha256 = DATA_MANIFEST
OK   tokenizer directory holds only the 4 files
DAMAGE_MANIFEST d2.letter_token_ids: {"A": 362, "B": 425, "C": 356, "D": 422}
OK   protocol section 0 states the 4 letters and ids 362, 425, 356, 422
OK   DAMAGE_MANIFEST d2.scoring: chat(p) + 'The answer is' + ' ' + letter
OK   protocol section 0: chat(p) + "The answer is" + " " + ℓ
auditor: encode(' ' + letter) = {"A": [362], "B": [425], "C": [356], "D": [422]}
OK   each of ' A', ' B', ' C', ' D' is exactly one token
OK   the 4 ids equal DAMAGE_MANIFEST d2.letter_token_ids
id -> token string: {362: 'ĠA', 425: 'ĠB', 356: 'ĠC', 422: 'ĠD'}
OK   d2_dev.jsonl canonical sha256 f40c146a3da500f13797dcfedfb2932e8a5dc88a6b43cbd423bf8fb549a688be = reference (re-checked)
OK   d2_dev.jsonl: 800 items numbered 0..799 in order
OK   every answer is a letter A-D
prompts containing '<|', '|>', '<think>' or '</think>': 0 []
OK   rendered chat template = literal '<|im_start|>user\n' + p + '<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n' for 800 / 800
OK   encode(chat(p) + 'The answer is' + ' ' + l) = encode(chat(p) + 'The answer is') + [id(l)] for all 4 letters: 800 / 800 items
auditor: context ids min 51, max 781, mean 134.221250
OK   mean context ids rounded to 3 decimals = DAMAGE_MANIFEST authoring_dev.context_ids_mean 134.221
transformers tokenizer class: Qwen2Tokenizer
OK   transformers apply_chat_template string = auditor's rendered string: 800 / 800
OK   transformers encode ids (context and context + ' ' + letter) = tokenizers ids: 800 / 800
OK   transformers letter ids = tokenizers letter ids
Executor d2_contexts.json letters: {"A": 362, "B": 425, "C": 356, "D": 422}
OK   Executor letters = manifest = auditor
OK   Executor file: 800 rows with keys item, context_ids, context_ids_sha256
OK   item order equal (differences: 0)
OK   context id counts equal for every item (differences: 0 [])
OK   sha256 of json.dumps(context ids) equal for every item (differences: 0 [])
first 3 items (auditor): [(0, 133, 'a94636ec44fc8a31d70c32fd2b024cb2b7f18c35c61eba26203c3179b3493191'), (1, 208, 'b7c772021863c1c81a51342f67f6e21f6d366a5593e97637c70473e6e3803ff4'), (2, 109, '26131bffa4c4e9ad079135776b0467edfefebb0ae9d6f693b0044cac65e92359')]
first 3 items (Executor): [(0, 133, 'a94636ec44fc8a31d70c32fd2b024cb2b7f18c35c61eba26203c3179b3493191'), (1, 208, 'b7c772021863c1c81a51342f67f6e21f6d366a5593e97637c70473e6e3803ff4'), (2, 109, '26131bffa4c4e9ad079135776b0467edfefebb0ae9d6f693b0044cac65e92359')]
sha256 over the auditor's 800 (item, count, sha) rows: 8428ccb1fa1db59008d10e256cf746164e0d5730b192954560a8cf1dea2d04eb
sha256 over the Executor's 800 (item, count, sha) rows: 8428ccb1fa1db59008d10e256cf746164e0d5730b192954560a8cf1dea2d04eb
example context (item 0), repr of the last 80 characters: 'rong, Not wrong<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\nThe answer is'
example context (item 0), last 12 ids: [151645, 198, 151644, 77091, 198, 151667, 271, 151668, 271, 785, 4226, 374]
RESULT: PASS
```

是否与 Executor 一致:一致,差异数为 0。
- 四个字母 id 为 362、425、356、422,与 DAMAGE_MANIFEST、Executor 的 d2_contexts.json 和 t3_pytest.txt 中打印的值相同。
- 800 题中,每题 id 个数与 id 列表的 sha256 都相同。
- 每题后接 " "+字母恰好只多出该字母的 1 个 token(800/800)。
- 最长上下文 781 个 token,与协议第 12 节一致;均值 134.221 与 manifest 一致。

## 项目 2:iso 夹逼与当场保存规则(第 6.4 节第 1–3 条与 2a、第 6.7 节)

命令:`$PY -I -B $A/ib_2_iso.py > $A/stdout/impl_b/ib_2_iso.txt 2>&1`(exit=0)

原始输出:
```
OK   DOSE_SPACE iso.targets [0.7, 0.8, 0.9] = Fraction('0.70'), ('0.80'), ('0.90')
OK   DOSE_SPACE iso.tau_dev 0.1 = Fraction('0.10')
OK   protocol 6.4 2a names these exact values
OK   10 dose points
OK   300 sequences in iso_cases.json
auditor: 245 brackets (BRACKETED), 103 NOT_REACHED by rule 1, 552 NOT_REACHED by rule 2 (tau_DEV), over 300 x 3
non-monotone sequences: 187 / 300
boundary cases present (count of (sequence, t) pairs): {'a_j* == t': 101, 't - a_lo == tau': 120, 'a_hi - t == tau': 47, 'a_j-1 == t (no bracket at j)': 280, '6.7 |a_j - t| == tau': 458}
saved dose points in total (auditor): 937
OK   status, j*, w (exact, also as the same string) and the 6.7 saved set equal the Executor's for all 300 sequences (mismatches: 0)
OK   number of brackets 245 = the Executor's printed count (t2_generate_cases.txt)
OK   auditor: both ends of every qualified bracket are in the auditor's saved set (missing: 0)
OK   Executor: both ends of every qualified bracket are in the Executor's saved set (missing: 0)
OK   auditor property check, 30,000 own random sequences: 17419 brackets, 0 with an end not saved
RESULT: PASS
```

是否与 Executor 一致:一致,差异数为 0。
- 300 条序列 × 3 个 t,status、j*、w(精确分数,字符串也相同)全部一致。规则 2 判为 NOT_REACHED 时,j* 也记为规则 1 找到的值。
- 每条序列在第 6.7 节下当场保存的剂量点集合也全部一致。
- 245 个合格夹逼的两端都在保存集合中,用我的实现和 Executor 的结果分别检查都成立。
- 边界情形(恰好等于 t、恰好等于 τ_DEV)和非单调序列(187 条)都被覆盖。

## 项目 3:bootstrap(第 8 节,DAMAGE_MANIFEST statistics)

命令:`$PY -I -B $A/ib_3_bootstrap.py > $A/stdout/impl_b/ib_3_bootstrap.txt 2>&1`(exit=0;再跑一次写入 ib_3_bootstrap_repeat.txt,cmp 结果 identical)

原始输出:
```
BOOTSTRAP_SEED 20261130 (protocol section 0 = DAMAGE_MANIFEST statistics.seed); replicates B = 10000
OK   BOOTSTRAP_SEED 20261130, B 10000
D1 domains (manifest order): ['books', 'c4', 'fineweb', 'wikitext'] same: ['fineweb'] different: ['books', 'c4', 'wikitext']
OK   protocol 7.1 / 8: order books, c4, fineweb, wikitext; D1-same = fineweb; D1-diff = books, c4, wikitext
OK   protocol: primary 97.5% CI = percentiles 1.25 / 98.75; 95% CI = 2.5 / 97.5
OK   DAMAGE_MANIFEST comparison.primary: TEST, t = 0.80, D1-diff, L-F and A-F
inputs: d1_delta 400, d1_domains 400, d1_nll_n 400, d2_e 800, d2_c_n 800, fact_x 240, fact_y 240
OK   d1_domains = the domains of general_dev.jsonl windows in file order (400)
OK   100 windows per domain
OK   800 D2 items; c_N in {0,1}, e in {-1,0,1}
OK   D1 per-unit values are finite floats
== D1 bootstraps
OK   D1-all purpose 'L-F:DEV:D1-all:0.70:avg' is of the protocol 8 form '<X>-<Y>:<split>:<metric>:<t>:<seed or avg>'
OK   D1-all CI percentiles [2.5, 97.5] = protocol [2.5, 97.5] for L-F:DEV:D1-all:0.70:avg
OK   D1-all domains ['books', 'c4', 'fineweb', 'wikitext'], replicates 10000
  D1-all   auditor point 0.072750000000000023  CI [0.035750000000000011, 0.10975000000000001]  (windows used 400; Executor 'units' 400)
  D1-all   Executor point 0.072750000000000023  CI [0.035750000000000011, 0.10975000000000001]
OK   D1-diff purpose 'A-F:TEST:D1-diff:0.80:avg' is of the protocol 8 form '<X>-<Y>:<split>:<metric>:<t>:<seed or avg>'
OK   D1-diff CI percentiles [1.25, 98.75] = protocol [1.25, 98.75] for A-F:TEST:D1-diff:0.80:avg
OK   D1-diff domains ['books', 'c4', 'wikitext'], replicates 10000
  D1-diff  auditor point -0.004333333333333308  CI [-0.052333333333333308, 0.045333333333333357]  (windows used 300; Executor 'units' 400)
  D1-diff  Executor point -0.004333333333333308  CI [-0.052333333333333308, 0.045333333333333357]
OK   D1-same purpose 'L-N:DEV:D1-same:0.90:101' is of the protocol 8 form '<X>-<Y>:<split>:<metric>:<t>:<seed or avg>'
OK   D1-same CI percentiles [2.5, 97.5] = protocol [2.5, 97.5] for L-N:DEV:D1-same:0.90:101
OK   D1-same domains ['fineweb'], replicates 10000
  D1-same  auditor point 0.30399999999999999  CI [0.23000000000000001, 0.379]  (windows used 100; Executor 'units' 400)
  D1-same  Executor point 0.30399999999999999  CI [0.23000000000000001, 0.379]
OK   D1-books purpose 'A-F:DEV:D1-books:0.80:303' is of the protocol 8 form '<X>-<Y>:<split>:<metric>:<t>:<seed or avg>'
OK   D1-books CI percentiles [2.5, 97.5] = protocol [2.5, 97.5] for A-F:DEV:D1-books:0.80:303
OK   D1-books domains ['books'], replicates 10000
  D1-books auditor point -0.0079999999999999741  CI [-0.082999999999999977, 0.066000000000000017]  (windows used 100; Executor 'units' 400)
  D1-books Executor point -0.0079999999999999741  CI [-0.082999999999999977, 0.066000000000000017]
== D2 bootstrap
OK   D2 purpose 'P+-N:DEV:D2:-:avg' well formed
OK   D2 CI percentiles [2.5, 97.5], B, 800 units
  D2       auditor point 0  CI [-0.063750000000000001, 0.0625]
  D2       Executor point 0  CI [-0.063750000000000001, 0.0625]
== sigma_N (purpose 'N:DEV:<metric>:level'; sample SD, denominator B - 1)
OK   protocol 8: noise-baseline purpose N:DEV:<metric>:level
  D1-all   auditor sigma_N 0.0060915958821463933 level 3.19875 | Executor sigma_N 0.0060915958821463924 level 3.19875
  D1-diff  auditor sigma_N 0.0070682790543092778 level 3.1986666666666665 | Executor sigma_N 0.0070682790543092778 level 3.1986666666666665
  D1-same  auditor sigma_N 0.012314546304373876 level 3.1989999999999998 | Executor sigma_N 0.012314546304373876 level 3.1989999999999998
  D2       auditor sigma_N 0.017484134772165538 level 0.57125000000000004 | Executor sigma_N 0.017484134772165538 level 0.57125000000000004
OK   sigma_N for exactly D1-all, D1-diff, D1-same, D2
== paired stratified fact bootstrap (Pilot section 6, B10-B12)
OK   fact purpose 'F-N:DEV:avg' of the B12 form '<X>-<Y>:<split>:<seed or avg>'
OK   fact CI percentiles [2.5, 97.5], B
OK   fact_x, fact_y hold exactly the 240 learned facts of facts.jsonl
OK   protocol 8: strata natural then random; facts in facts.jsonl order
OK   120 learned facts per stratum
  fact     auditor point 1/4 = 0.25  CI exact [91/480, 1987/6400] = [0.18958333333333333, 0.31046875000000002]
  fact     Executor point 1/4 = 0.25  CI [0.18958333333333333, 0.31046874999999924]
OK   fact point_exact 1/4 = auditor 1/4 (exact)
== comparison (|auditor - Executor| <= 1e-12)
  D1-all           point    auditor 0.072750000000000023 Executor 0.072750000000000023 |diff| 0 OK
  D1-all           ci_low   auditor 0.035750000000000011 Executor 0.035750000000000011 |diff| 0 OK
  D1-all           ci_high  auditor 0.10975000000000001 Executor 0.10975000000000001 |diff| 0 OK
  D1-diff          point    auditor -0.004333333333333308 Executor -0.004333333333333308 |diff| 0 OK
  D1-diff          ci_low   auditor -0.052333333333333308 Executor -0.052333333333333308 |diff| 0 OK
  D1-diff          ci_high  auditor 0.045333333333333357 Executor 0.045333333333333357 |diff| 0 OK
  D1-same          point    auditor 0.30399999999999999 Executor 0.30399999999999999 |diff| 0 OK
  D1-same          ci_low   auditor 0.23000000000000001 Executor 0.23000000000000001 |diff| 0 OK
  D1-same          ci_high  auditor 0.379 Executor 0.379 |diff| 0 OK
  D1-books         point    auditor -0.0079999999999999741 Executor -0.0079999999999999741 |diff| 0 OK
  D1-books         ci_low   auditor -0.082999999999999977 Executor -0.082999999999999977 |diff| 0 OK
  D1-books         ci_high  auditor 0.066000000000000017 Executor 0.066000000000000017 |diff| 0 OK
  D2               point    auditor 0 Executor 0 |diff| 0 OK
  D2               ci_low   auditor -0.063750000000000001 Executor -0.063750000000000001 |diff| 0 OK
  D2               ci_high  auditor 0.0625 Executor 0.0625 |diff| 0 OK
  sigma_N D1-all   sigma_N  auditor 0.0060915958821463933 Executor 0.0060915958821463924 |diff| 8.67e-19 OK
  sigma_N D1-all   level    auditor 3.19875 Executor 3.19875 |diff| 0 OK
  sigma_N D1-diff  sigma_N  auditor 0.0070682790543092778 Executor 0.0070682790543092778 |diff| 0 OK
  sigma_N D1-diff  level    auditor 3.1986666666666665 Executor 3.1986666666666665 |diff| 0 OK
  sigma_N D1-same  sigma_N  auditor 0.012314546304373876 Executor 0.012314546304373876 |diff| 0 OK
  sigma_N D1-same  level    auditor 3.1989999999999998 Executor 3.1989999999999998 |diff| 0 OK
  sigma_N D2       sigma_N  auditor 0.017484134772165538 Executor 0.017484134772165538 |diff| 0 OK
  sigma_N D2       level    auditor 0.57125000000000004 Executor 0.57125000000000004 |diff| 0 OK
  fact             point    auditor 0.25 Executor 0.25 |diff| 0 OK
  fact             ci_low   auditor 0.18958333333333333 Executor 0.18958333333333333 |diff| 0 OK
  fact             ci_high  auditor 0.31046875000000002 Executor 0.31046874999999924 |diff| 7.77e-16 OK
OK   all 26 values within 1e-12 (largest |diff| 7.77e-16)
== cross-check of the B11 percentile with numpy.percentile(method='linear')
OK   numpy linear percentiles of the D2 replicates = auditor B11 (-0.063750000000000001, 0.0625)
OK   numpy linear percentiles of the fact replicates = exact B11
== negative controls (each wrong variant must be detected: |diff| > 1e-12 somewhere)
OK   D1-all resampled without domain strata: CI differs by 0.0025
OK   D1-all with the domains drawn in reversed order: CI differs by 0.000744
OK   D1-diff (primary purpose) with 95% instead of 97.5% percentiles: CI differs by 0.00667
OK   D1-diff with another purpose string (':101' for ':avg'): CI differs by 0.002
OK   sigma_N(D1-all) with denominator B instead of B - 1: differs by 3.05e-07
OK   fact bootstrap without strata: CI differs by 5.21e-05
== observation (not a value check): the 'units' field
  D1-all   Executor 'units' = 400, windows the statistic uses = 400
  D1-diff  Executor 'units' = 400, windows the statistic uses = 300
  D1-same  Executor 'units' = 400, windows the statistic uses = 100
  D1-books Executor 'units' = 400, windows the statistic uses = 100
RESULT: PASS
```

是否与 Executor 一致:一致。
- 26 个浮点值的最大绝对差为 7.77e-16(事实 bootstrap 的 ci_high:我按精确有理数算得 1987/6400,Executor 用浮点算),小于 1e-12。
- 每项的 purpose 与百分位都符合协议:主比较族 A-F:TEST:D1-diff:0.80 用 1.25 / 98.75,其余用 2.5 / 97.5。
- 6 个故意做错的变体都被检出,说明这一比对能区分错误的做法。
- 唯一不是数值的差异是 "units" 字段(见 MINOR-1)。

## 项目 4:TEST 隔离(只读代码,不运行 TEST 路径)

命令:`$PY -I -B $A/ib_4_testpaths.py > $A/stdout/impl_b/ib_4_testpaths.txt 2>&1`(exit=0)

做法:用 AST 扫描审查树中 tests/ 的全部文件,以及本提交新增或修改的 src 模块。我还另外通读了 test_st12.py、test_damage_data.py、test_evaluate.py、conftest.py、evaluate.py、iso.py、stats.py、gate_d.py。

原始输出:
```
== 1. files of the commit (git diff --cached --name-status HEAD, under metrix/e1-v1/src and tests)
  M	metrix/e1-v1/src/metrix_e1v1/approvals.py
  A	metrix/e1-v1/src/metrix_e1v1/contract.py
  A	metrix/e1-v1/src/metrix_e1v1/evaluate.py
  A	metrix/e1-v1/src/metrix_e1v1/gate_d.py
  M	metrix/e1-v1/src/metrix_e1v1/interpretations.py
  A	metrix/e1-v1/src/metrix_e1v1/iso.py
  A	metrix/e1-v1/src/metrix_e1v1/mode.py
  A	metrix/e1-v1/src/metrix_e1v1/stats.py
  A	metrix/e1-v1/src/metrix_e1v1/train.py
  M	metrix/e1-v1/tests/conftest.py
  M	metrix/e1-v1/tests/test_approvals.py
  A	metrix/e1-v1/tests/test_contract.py
  M	metrix/e1-v1/tests/test_damage_data.py
  A	metrix/e1-v1/tests/test_evaluate.py
  A	metrix/e1-v1/tests/test_gate_d.py
  A	metrix/e1-v1/tests/test_iso.py
  M	metrix/e1-v1/tests/test_st12.py
  A	metrix/e1-v1/tests/test_stats.py
  A	metrix/e1-v1/tests/test_train.py
OK   no staged change outside metrix/e1-v1/ (33 staged entries)
OK   src/metrix_e1v1/data.py          unchanged by the commit (blob 1b2df6e7be29)
OK   src/metrix_e1v1/names.py         unchanged by the commit (blob be12ba3e129e)
OK   src/metrix_e1v1/damage_data.py   unchanged by the commit (blob be426ade9885)
OK   src/metrix_e1v1/leakage.py       unchanged by the commit (blob 53ee8ffe7b39)
OK   src/metrix_e1v1/frozen.py        unchanged by the commit (blob f9bb87b36f01)
OK   src/metrix_e1v1/errors.py        unchanged by the commit (blob 8c63cec7f369)
OK   src/metrix_e1v1/_cli.py          unchanged by the commit (blob 7458503748e7)
== 2. file access and TEST names (AST), per file
-- tests/conftest.py (101 lines, 8 flagged lines)
     19 [call:Path] V1 = Path(__file__).resolve().parents[1]
     31 [call:Path] if not d or not Path(d).is_dir():
     33 [call:Path] return Path(d)
     38 [call:load] return FZ.load()
     45 [call:generate] files, info = D.generate(fz, inputs_dir)
     53 [call:check_inputs] return D.load_qwen_tokenizer(p, D.check_inputs(fz, p, dp, inputs_dir)[0])
     76 [call:load] return C.load(fz)
     98 [call:parse_jsonl] out = {n: FZ.parse_jsonl(b) for n, b in generated["files"].items() if n.endswith(".jsonl")}
-- tests/test_approvals.py (249 lines, 7 flagged lines)
     32 [call:mkdir] work.mkdir()
     35 [call:mkdir] (work / A.APPROVALS_REL).mkdir(parents=True)
     36 [call:write_text] (work / A.APPROVALS_REL / "TEMPLATE.md").write_text("# template, not an approval\n", encoding="utf-8")
     62 [call:mkdir] p.parent.mkdir(parents=True, exist_ok=True)
     63 [call:write_text] p.write_text(text, encoding="utf-8")
    241 [call:read_bytes] a = A.parse(rel, (V1.parents[1] / rel).read_bytes())
    245 [call:read_text] assert "| 条件 | 无 |" in (V1.parents[1] / rel).read_text(encoding="utf-8")
-- tests/test_contract.py (81 lines, 2 flagged lines)
     67 [call:load] C.load(_with(fz, path, value))
     80 [call:load] C.load(f)
-- tests/test_damage_data.py (189 lines, 25 flagged lines)
     31 [call:read_jsonl] rows = D.FZ.read_jsonl(generated["dir"] / "d2_dev.jsonl")
     70 [call:build_d1_test] DD.build_d1_test(fz, dp, None, None, missing, [], [], [], auth)
     72 [call:build_d2_test] DD.build_d2_test(fz, dp, missing, [], [], [], auth)
     74 [call:run_test_part] LK.run_test_part(fz, {}, [], [], [], auth)
     84 [call:build_d1_test] DD.build_d1_test(fz, dp, None, None, missing, [], [], [], auth)
     86 [call:build_d2_test] DD.build_d2_test(fz, dp, missing, [], [], [], auth)
     88 [call:verify_authorization] LK.verify_authorization(LK.TestAuthorization("1" * 40, "", ""), fz)
     91 [call:build_d2_test] DD.build_d2_test(fz, dp, missing, [], [], [], auth)
    111 [call:open] with open(path, "wb") as fh:
    119 [str:test] rows = [("books", "test", 1, "skipped one"), ("c4", "test", 2, "c4 skipped one"), ("books", "test", 3, "skipped two"),
    120 [str:test] ("books", "dev", 4, "a dev window"), ("c4", "test", 5, "c4 skipped two"),
    121 [str:test] ("books", "test", 6, "a dev window"),             # equal ids to a DEV window -> excluded
    122 [str:test] ("books", "test", 7, "mentions Zorbaxian here"),  # a V1 string as a whole word -> L8
    123 [str:test] ("books", "test", 8, "kept window one"), ("c4", "test", 9, "c4 kept one"),
    124 [str:test] ("books", "test", 10, "kept window two"), ("books", "test", 11, "not needed"),
    125 [str:test] ("c4", "test", 12, "c4 kept two")]
    126 [str:eval_sets] src = tmp_path / "eval_sets.jsonl"
    129 [call:build_d1_test] out, info = DD.build_d1_test(fz, dp, tok, _Ptok(), src, dev, [{"text": "x"}], ["Zorbaxian"], authorization=None)
    134 [call:build_d1_test] DD.build_d1_test(fz, short, tok, _Ptok(), src, dev, [{"text": "x"}], ["Zorbaxian"], authorization=None)
    148 [str:test.parquet] src = tmp_path / "test.parquet"
    152 [call:build_d2_test] out, info = DD.build_d2_test(fz, dp, src, dev_items, [{"text": "x"}], ["Zorbaxian"], authorization=None)
    159 [call:build_d2_test] DD.build_d2_test(fz, dataclasses.replace(dp, d2_test_items=5), src, dev_items, [{"text": "x"}], ["Zorbaxian"],
    162 [call:build_d2_test] DD.build_d2_test(fz, dataclasses.replace(dp, d2_test_rows=9), src, dev_items, [{"text": "x"}], [], None)
    169 [call:load_data] data = LK.load_data(generated["dir"])
    178 [call:run_test_part] report = LK.run_test_part(fz, data, test_qa, general_test, d2_test, authorization=None)
-- tests/test_data_hashes.py (199 lines, 13 flagged lines)
     42 [call:read_jsonl] assert FZ.sha256_hex(FZ.canonical_bytes(FZ.read_jsonl(d / "facts.jsonl"))) == \
     44 [call:read_jsonl] assert FZ.sha256_hex(FZ.canonical_bytes(FZ.read_jsonl(d / FZ.PILOT_FACTS_FILE))) == \
     46 [call:read_jsonl] assert FZ.sha256_hex(FZ.canonical_bytes([r["text"] for r in FZ.read_jsonl(d / "anchor_text.jsonl")])) == \
    113 [str:eval_sets] counts = generated["info"]["eval_sets_rows_by_domain_split"]
    115 [str:d1_test] assert generated["info"]["d1_test_rows_after_skip"] == {d: 175 for d in ("books", "c4", "fineweb", "wikitext")}
    119 [name:TEST_FILES] assert not any((generated["dir"] / n).exists() for n in D.TEST_FILES)
    120 [call:iterdir] assert sorted(p.name for p in generated["dir"].iterdir()) == sorted(D.OUTPUT_FILES)
    129 [call:read_bytes] assert (tmp_path / "gen" / name).read_bytes() == generated["files"][name], name
    135 [call:load_data] report = LK.run_gate0(fz, LK.load_data(generated["dir"]))
    140 [call:read_jsonl] pilot = FZ.read_jsonl(generated["dir"] / FZ.PILOT_FACTS_FILE)
    142 [call:read_jsonl] assert not {f["fact_id"] for f in pilot} & {f["fact_id"] for f in FZ.read_jsonl(generated["dir"] / "facts.jsonl")}
    147 [call:load_data] return LK.load_data(generated["dir"])
    195 [call:glob call:read_text] src = "\n".join(p.read_text(encoding="utf-8") for p in (SRC / "metrix_e1v1").glob("*.py"))
-- tests/test_environment.py (66 lines, 2 flagged lines)
     19 [call:read_text] lines = [ln for ln in (V1 / "requirements.lock").read_text(encoding="utf-8").splitlines()
     27 [call:read_text] return [ln for ln in path.read_text(encoding="utf-8").split("\n") if not ln.startswith("#")]
-- tests/test_evaluate.py (107 lines, 4 flagged lines)
     74 [call:evaluate_model] out = EV.evaluate_model(tiny_model(), tok, data_rows, fz.templates, contract.evaluation, mode, "cpu")
     83 [call:evaluate_model] EV.evaluate_model(tiny_model(), tok, data_rows, fz.templates, contract.evaluation, mode, "cpu",
     90 [call:evaluate_model] EV.evaluate_model(tiny_model(), tok, data_rows, fz.templates, contract.evaluation, M.smoke_mode(2), "cpu",
     91 [str:test] split="test")
-- tests/test_gate_d.py (193 lines, 2 flagged lines)
     42 [call:evaluate_model] e_z = EV.evaluate_model(reloaded, tok, data_rows, fz.templates, ev, mode, "cpu")
     43 [call:evaluate_model] e_n = EV.evaluate_model(n, tok, data_rows, fz.templates, ev, mode, "cpu")
-- tests/test_iso.py (132 lines, 0 flagged lines)
-- tests/test_leakage.py (190 lines, 12 flagged lines)
     24 [call:load_data] return LK.load_data(generated["dir"])
     29 [call:copy] fz = copy.copy(fz)
    139 [call:copytree] shutil.copytree(generated["dir"], d)
    140 [call:read_jsonl] rows = FZ.read_jsonl(d / "train_F.jsonl")
    141 [call:read_jsonl] rows[0]["text"] += " " + FZ.read_jsonl(d / "dev_qa.jsonl")[0]["question"]
    142 [call:write_bytes] (d / "train_F.jsonl").write_bytes(FZ.jsonl_bytes(rows))
    148 [call:read_text] report = json.loads((d / "leakage_report.json").read_text(encoding="utf-8"))
    163 [call:read_text] assert json.loads(out.read_text(encoding="utf-8"))["result"] == "PASS"
    170 [call:read_bytes call:write_bytes] bad.write_bytes(src.read_bytes() + b"\n")
    181 [call:copytree] shutil.copytree(generated["dir"], d)
    182 [call:read_bytes] raw = bytearray((d / "train_S.jsonl").read_bytes())
    185 [call:write_bytes] (d / "train_S.jsonl").write_bytes(bytes(raw))
-- tests/test_st12.py (288 lines, 61 flagged lines)
      9 [str:eval_sets] - the input files (range (1)): eval_sets.jsonl, the four Qwen tokenizer files, the parcae tokenizer.json, the anchor
     38 [call:read_bytes] b = bytearray(path.read_bytes())
     41 [call:write_bytes] path.write_bytes(bytes(b))
     53 [str:eval_sets] eval_sets.jsonl in the working tree, and a PROTOCOL_FROZEN whose freeze commit is the mini repository's commit
     56 [call:mkdir] root.mkdir()
     59 [call:mkdir] (root / rel).parent.mkdir(parents=True, exist_ok=True)
     60 [call:write_bytes] (root / rel).write_bytes(fz.blobs[rel])
     64 [call:read_text] src = (fz.repo_root / FZ.PROTOCOL_FROZEN_REL).read_text(encoding="utf-8")
     67 [call:write_text] (root / FZ.PROTOCOL_FROZEN_REL).write_text(text, encoding="utf-8")
     69 [call:mkdir] (root / ev).parent.mkdir(parents=True, exist_ok=True)
     70 [call:symlink] os.symlink(fz.repo_root / ev, root / ev)          # not copied: a TEST source is only hashed (Review Gate item 4)
     76 [call:load] m = FZ.load(repo_root=root)
     84 [call:flip] flip(root / rel)
     87 [call:write_text] (root / FZ.PROTOCOL_FROZEN_REL).write_text(text.replace(commit, tampered), encoding="utf-8")
     89 [call:load] FZ.load(repo_root=root)
     96 [call:flip] flip(root / rel)
     98 [call:load] FZ.load(repo_root=root)
    107 [call:read_bytes call:write_bytes] pf.write_bytes(pf.read_bytes().replace(b"\n", b"\r\n"))
    108 [call:load] FZ.load(repo_root=root)
    109 [call:write_bytes] (root / rel).write_bytes(fz.blobs[rel].replace(b"\n", b"\r\n"))
    111 [call:load] FZ.load(repo_root=root)
    118 [str:d2_test,d2_test_source] @pytest.mark.parametrize("key", ["qwen:vocab.json", "d2_test_source", "file:general_dev.jsonl", "facts", "template_set"])
    126 [call:write_text] (root / FZ.PROTOCOL_FROZEN_REL).write_text(text.replace(row[0], row[0].replace(sha, _other(sha))), encoding="utf-8")
    128 [call:load] FZ.load(repo_root=root)
    135 [call:write_text] (root / FZ.PROTOCOL_FROZEN_REL).write_text(text.replace(sha, _other(sha)), encoding="utf-8")
    138 [call:load] FZ.load(repo_root=root)
    146 [call:write_text] (root / FZ.PROTOCOL_FROZEN_REL).write_text(text.replace(old, old.replace("vocab.json", "merges.txt")), encoding="utf-8")
    148 [call:load] FZ.load(repo_root=root)
    157 [call:unlink] path.unlink()
    158 [call:copyfile] shutil.copyfile(stand_in, path)
    159 [call:flip] flip(path)
    163 [str:eval_sets] """eval_sets.jsonl lives in the repository; its file-byte hash (whole file, protocol 0) is checked. It holds the D1
    167 [call:load] fzm = FZ.load(repo_root=root)
    169 [call:check_inputs] D.check_inputs(fzm, p, dp, inputs_dir)                         # positive control
    170 [call:artificial_source name:d1_source] artificial_source(root / dp.d1_source, fz.repo_root / FZ.SPLIT_MANIFEST_REL)
    171 [str:eval_sets] with pytest.raises(ST12Error, match="ST12 -> BLOCKED: eval_sets: file .* has sha256"):
    172 [call:check_inputs] D.check_inputs(fzm, p, dp, inputs_dir)
    175 [name:TEST_SOURCE_KEYS str:d2_test,d2_test_source] TEST_SOURCE_KEYS = ("d2_test_source",)
    183 [call:input_paths] for key, path in D.input_paths(D.params(fz), DD.damage_params(fz), inputs_dir).items():
    185 [call:mkdir] target.parent.mkdir(parents=True, exist_ok=True)
    186 [name:TEST_SOURCE_KEYS] if key in TEST_SOURCE_KEYS:
    187 [call:symlink] os.symlink(path, target)
    189 [call:copyfile] shutil.copyfile(path, target)
    193 [str:eval_sets] INPUT_KEYS = [k for k in FZ.INPUT_KEYS if k != "eval_sets"]
    197 [str:eval_sets] assert sorted(INPUT_KEYS + ["eval_sets"]) == sorted(FZ.INPUT_KEYS) and len(FZ.INPUT_KEYS) == 9
    203 [call:check_inputs] D.check_inputs(fz, p, dp, inputs_copy)                         # positive control
    204 [call:input_paths] paths = D.input_paths(p, dp, inputs_copy)
    205 [name:TEST_SOURCE_KEYS] if key in TEST_SOURCE_KEYS:
    206 [call:artificial_source] artificial_source(paths[key], paths["d2_dev_source"])     # the DEV parquet, one byte changed
    208 [call:flip] flip(paths[key])
    211 [call:check_inputs] D.check_inputs(fz, p, dp, inputs_copy)
    213 [call:verify] D.verify(fz, inputs_copy, generated["dir"])
    219 [call:copytree] shutil.copytree(generated["dir"], dst)
    233 [call:read_bytes] pos = {"middle": None, "first": 0, "last": len(path.read_bytes()) - 1}[where]
    234 [call:flip] flip(path, pos)
    236 [call:verify] D.verify(fz, inputs_dir, data_copy)
    240 [call:verify] got = D.verify(fz, inputs_dir, generated["dir"])
    254 [call:flip] flip(data_copy / "dev_qa.jsonl")
    261 [call:flip] flip(inputs_copy / "qwen_tokenizer" / "tokenizer_config.json")
    273 [call:parse_jsonl] assert FZ.parse_jsonl(raw) == rows
    275 [call:parse_jsonl] FZ.parse_jsonl(raw[:-1])
-- tests/test_stats.py (161 lines, 0 flagged lines)
-- tests/test_train.py (299 lines, 2 flagged lines)
    122 [call:evaluate_model] out = EV.evaluate_model(event["model"], tok, data, fz.templates, ev, mode, "cpu")
    241 [call:torch.load] payload = torch.load(info["path"], map_location="cpu", weights_only=True)
-- src/metrix_e1v1/approvals.py (278 lines, 8 flagged lines)
     98 [call:Path] if not isinstance(p, str) or not p.startswith(FZ.V1_REL + "/") or ".." in Path(p).parts:
    108 [call:Path] name = Path(rel).name
    110 [call:Path] if m is None or Path(rel).parent.as_posix() != APPROVALS_REL:
    192 [call:Path call:read_bytes] wt = (Path(root) / rel).read_bytes()
    216 [call:Path] for rel in (n for n in names if n and FILE_RE.fullmatch(Path(n).name)):
    232 [call:Path] mine = {rel: a for rel, a in found.items() if FILE_RE.fullmatch(Path(rel).name).group(2) == event}
    237 [call:Path call:glob] local = sorted(p.name for p in (Path(root) / APPROVALS_REL).glob("*_%s.md" % event))
    257 [call:load] fz = FZ.load()
-- src/metrix_e1v1/contract.py (616 lines, 1 flagged lines)
    337 [str:test] _eq(k, fz.damage_manifest["d2"]["test"]["items"], "D2 resampling k vs D2 TEST items")
-- src/metrix_e1v1/evaluate.py (399 lines, 1 flagged lines)
    363 [str:d2_test str:general_test str:test str:test_qa] "test": {"qa": "test_qa.jsonl", "d1": "general_test.jsonl", "d2": "d2_test.jsonl"}}
-- src/metrix_e1v1/gate_d.py (209 lines, 0 flagged lines)
-- src/metrix_e1v1/interpretations.py (131 lines, 0 flagged lines)
-- src/metrix_e1v1/iso.py (172 lines, 0 flagged lines)
-- src/metrix_e1v1/mode.py (94 lines, 0 flagged lines)
-- src/metrix_e1v1/stats.py (330 lines, 1 flagged lines)
     13 [str:general_test,d2_test] Units are given as lists in file order (facts.jsonl, general_dev.jsonl / general_test.jsonl, d2_dev.jsonl /
-- src/metrix_e1v1/train.py (563 lines, 4 flagged lines)
    323 [call:Path] d = Path(ckpt_dir)
    324 [call:mkdir] d.mkdir(parents=True, exist_ok=True)
    343 [call:torch.save] torch.save(payload, tmp)
    355 [call:torch.load] payload = torch.load(path, map_location="cpu", weights_only=True)
== 3. test_st12.py and the two TEST sources (Review Gate ruling on stage A, item 4)
OK   mini_repo: eval_sets.jsonl (D1 TEST rows) is a symlink to the original, not copied
OK   inputs_copy: the D2 TEST parquet (TEST_SOURCE_KEYS) is a symlink, not copied
OK   TEST_SOURCE_KEYS = ('d2_test_source',)
OK   artificial_source: asserts a symlink, unlinks it (the TEST source is not opened), copies the non-TEST stand-in, then flips
every call of flip() / artificial_source() in test_st12.py:
     84 flip(root / rel)
     96 flip(root / rel)
    159 flip(path)
    170 artificial_source(root / dp.d1_source, fz.repo_root / FZ.SPLIT_MANIFEST_REL)
    234 flip(path, pos)
    254 flip(data_copy / "dev_qa.jsonl")
    261 flip(inputs_copy / "qwen_tokenizer" / "tokenizer_config.json")
    206 artificial_source(paths[key], paths["d2_dev_source"])
    208 flip(paths[key])
OK   test_eval_sets_one_byte: eval_sets.jsonl replaced by SPLIT_MANIFEST.json bytes, never flipped in place
OK   test_input_file_one_byte: the D2 TEST parquet replaced by the DEV parquet bytes (one byte changed)
OK   test_input_file_one_byte: flip only in the else branch (non-TEST keys)
tampering that remains on real-input copies: flip() on copied non-TEST inputs (inputs_copy), on the data copy, and on tokenizer_config.json of inputs_copy; the five frozen files inside the mini repository
operations on the TEST sources that remain (through symlinks or the original paths): data.check_inputs -> frozen.check_file (whole-file sha256) and damage_data.parquet_rows (pyarrow footer metadata.num_rows):
   def parquet_rows(path):
       """Number of rows of a parquet file, read from the file footer only (protocol 0: the D2 TEST source may only be
       hashed as a whole file and its footer row count read before section 10 step 10)."""
       import pyarrow.parquet as pq
       return pq.ParquetFile(str(path)).metadata.num_rows
OK   parquet_rows reads only the footer metadata
== 4. the new modules
evaluate_model first statement:
   if split != "dev":
           raise ImplementationFail("TEST evaluation is refused: the TEST gate (testgate.py) is wired in the second work "
                                    "commit of stage B")
OK   evaluate.evaluate_model: the first statement refuses every split except 'dev' (before smoke_subset or any data access)
OK   iso.py     no file I/O call (found: []); imports ['Fraction', 'fractions', 'stats', 't_label']
OK   stats.py   no file I/O call (found: []); imports ['Fraction', 'fractions', 'frozen', 'math']
OK   gate_d.py  no file I/O call (found: []); imports ['SMOKE_GATE_NOTE', 'SMOKE_LABEL', 'STATUSES', 'errors', 'math', 'mode', 'stats', 'torch']
RESULT: PASS
```

判断:本提交中没有任何代码路径会生成、读取或统计 V1 的 TEST。与 Executor 的说法一致。

裁决第 4 项(test_st12.py)已落实:
- inputs_copy 中,D2 TEST parquet 只建 symlink,不复制。
- mini_repo 中,eval_sets.jsonl 只建 symlink,不复制。
- artificial_source 先断言是 symlink、删除 symlink,再复制非 TEST 的替身文件(DEV parquet 或 SPLIT_MANIFEST.json),最后改一个字节。所有 flip() 的目标都是普通的副本文件,没有一个是指向 TEST 来源的 symlink,所以不会写穿到原文件。
- 测试对 TEST 来源剩下的操作只有两种:整文件 sha256(frozen.check_file)和 parquet 文件尾行数(metadata.num_rows)。

其余检查:
- evaluate_model 的第一条语句就拒绝 split 不是 "dev" 的评测;PART_FILES["test"] 到不了。
- iso、stats、gate_d 没有任何文件 I/O。train.py 的文件操作只有 checkpoint 的保存与读取。
- test_damage_data.py 中关于 TEST 规则的用例只用写在 tmp_path 里的人造行。
- 数据生成模块(data、names、damage_data、leakage、frozen)本提交没有改动,blob 相同。
- interpretations 中 V1-I7 至 V1-I16 为 PENDING,所以 verify_authorization 拒绝所有 TEST 路径;阶段 A 的硬拒绝也仍在。

差异:无。另有 MINOR-2(范围外的边缘情况,只登记)。

## 登记项(MINOR,不是 BLOCKER;按 Task Order 第 9 节登记到 DEFERRED_MINORS)

MINOR-1(stats.d1_bootstrap 的 "units" 字段):D1-diff、D1-same、D1-books 的 "units" 都写成 400(即 len(delta)),但统计量实际只用了 300、100、100 个窗口。数值都没错,这个字段也不进任何判定。不过它会写进结果文件,可能误导终止前核对与读者。建议写实际使用的单位数,或逐领域列出单位数。

MINOR-2(eval_sets.jsonl 与裁决第 4 项的字面例外清单):
- test_st12.py 的 docstring 写「test code opens no TEST source file except for its whole-file sha256 and footer row count」。
- 但 session fixture `generated`(conftest → data.generate,阶段 A 的代码,本提交未改动)会逐行读取 eval_sets.jsonl:解码 400 个 DEV 行,TEST 行只做行首字节匹配后计数(DD.count_rows / _rows_of_split)。test_data_hashes.py 第 113–115 行还断言了这些计数(d1_test_rows_after_skip = 175)。
- 这些操作是协议第 0 节明文允许的(行首匹配与计数),eval_sets.jsonl 也是 D1 DEV 的来源,不解码任何 test 行,也在防范对象之外。
- 但裁决第 4 项的例外只列了「整文件 sha256 与文件尾行数」。
- 建议 Review Gate 确认:DEV 与 TEST 混合的来源文件 eval_sets.jsonl,按协议第 0 节做行首字节匹配计数,属于裁决第 4 项允许的范围;并让 Executor 把 docstring 的表述改准确。

参考(不是问题):事实 bootstrap 的浮点 CI 与精确有理数差 7.77e-16,在 1e-12 容差之内;这对第 14 节终止前核对的容差不构成问题。

## 运行后的 git status --short(原始输出)

```
M  metrix/e1-v1/approvals/01_implementation_task_order.md
M  metrix/e1-v1/approvals/TEMPLATE.md
M  metrix/e1-v1/reports/impl/PROVENANCE.md
A  metrix/e1-v1/reports/impl/b/cases.py
A  metrix/e1-v1/reports/impl/b/cases/bootstrap_cases.json
A  metrix/e1-v1/reports/impl/b/cases/d2_contexts.json
A  metrix/e1-v1/reports/impl/b/cases/iso_cases.json
A  metrix/e1-v1/reports/impl/b/provenance_check.py
A  metrix/e1-v1/reports/impl/b/provenance_check.txt
A  metrix/e1-v1/reports/impl/b/provenance_diffs.txt
A  metrix/e1-v1/reports/impl/b/t0_step0.txt
A  metrix/e1-v1/reports/impl/b/t1_env.txt
A  metrix/e1-v1/reports/impl/b/t2_generate_cases.txt
A  metrix/e1-v1/reports/impl/b/t3_pytest.txt
M  metrix/e1-v1/src/metrix_e1v1/approvals.py
A  metrix/e1-v1/src/metrix_e1v1/contract.py
A  metrix/e1-v1/src/metrix_e1v1/evaluate.py
A  metrix/e1-v1/src/metrix_e1v1/gate_d.py
M  metrix/e1-v1/src/metrix_e1v1/interpretations.py
A  metrix/e1-v1/src/metrix_e1v1/iso.py
A  metrix/e1-v1/src/metrix_e1v1/mode.py
A  metrix/e1-v1/src/metrix_e1v1/stats.py
A  metrix/e1-v1/src/metrix_e1v1/train.py
M  metrix/e1-v1/tests/conftest.py
M  metrix/e1-v1/tests/test_approvals.py
A  metrix/e1-v1/tests/test_contract.py
M  metrix/e1-v1/tests/test_damage_data.py
A  metrix/e1-v1/tests/test_evaluate.py
A  metrix/e1-v1/tests/test_gate_d.py
A  metrix/e1-v1/tests/test_iso.py
M  metrix/e1-v1/tests/test_st12.py
A  metrix/e1-v1/tests/test_stats.py
A  metrix/e1-v1/tests/test_train.py
?? metrix/e1-v1/audit/ib_0_inputs.py
?? metrix/e1-v1/audit/ib_1_d2.py
?? metrix/e1-v1/audit/ib_2_iso.py
?? metrix/e1-v1/audit/ib_3_bootstrap.py
?? metrix/e1-v1/audit/ib_4_testpaths.py
?? metrix/e1-v1/audit/ib_lib.py
?? metrix/e1-v1/audit/stdout/impl_b/
?? metrix/e1-v1/audit/tmp_impl_b/
?? metrix/e1-v1/reviews/tree-6e4ff30388060905943e23aec83fdcf0c6bceb16/
```

说明:
- 以 M 或 A 开头的各行是 Executor 已暂存的审查对象,我没有改动(ib_0 证明 index 与树 6e4ff303 的 7442 个条目逐条相同,且没有未暂存的改动)。
- reviews/tree-6e4ff303…/ 在我开始前就已存在。
- 我新增的只在 metrix/e1-v1/audit/ 下:ib_*.py、stdout/impl_b/,以及临时目录 tmp_impl_b/。
- audit/ 下没有生成 __pycache__;hf_home 也没有生成。

结论：PASS
