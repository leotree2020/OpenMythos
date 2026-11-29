# data-auditor round 2 (last round), E1-V1 implementation stage B first work commit, staged tree 08ecca00538a53479dbb45f6418e7090d7718003
# extracted unchanged from data-auditor_round2_transcript.jsonl by metrix/e1-pilot/reports/round6/review_extract.py
---
data-auditor 报告：METRIX-E1-V1 IMPLEMENTATION 阶段 B，第一个工作提交，第 2 轮（最后一轮，Task Order 第 9 节）

结论：本轮四个复算项目都与 Executor 一致，没有 BLOCKER。另有 2 条新的 MINOR 需要登记（见文末）。按 metrix/CLAUDE.md 第 10 节，data-auditor 的信任状态仍是「待验证」，本 PASS 只作参考。

审查对象：
- 暂存树 08ecca00538a53479dbb45f6418e7090d7718003，HEAD 75361f67f619326124639a4e2d2ec5a62ea77410，分支 metrix-e1-v1-protocol-v1。
- 第 1 轮的树为 6e4ff30388060905943e23aec83fdcf0c6bceb16。

定义：先读了仓库中的 .claude/agents/data-auditor.md，按它执行。它的 tools 行为「Read, Grep, Glob, Write, Bash」，与已加载的定义一致。可写目录为 metrix/e1-v1/audit/。

运行环境：
- 主机 vm，Claude Code 云端容器，只有 CPU（4 核，没有 nvidia-smi）。时间 2026-11-29 07:07:58 UTC。
- Python：/tmp/claude-0/-home-user-OpenMythos/26fd8e8e-f54e-557c-abc3-b303a7010bfb/scratchpad/venv/bin/python，带 -I -B 运行，工作目录 /tmp。版本 python 3.13.18。
- 本轮没有加载分词器，也没有加载或构造任何模型。
- 没有生成、读取或统计 TEST。没有 import 或运行 Executor 的任何代码或测试。Executor 的文件只从 git blob 读成字节，需要看结构时用标准库 ast 解析。

防范对象（Review Gate 2026-11-25 原文，按此判定）：TEST 闸门要防的是「按规则办事的 Executor 在按 RUNBOOK 操作时，意外评测 TEST 两次，或在 ST10 不成立时评测 TEST」；不防有仓库写权限者的故意篡改（改写历史、伪造记录），这类风险由 GitHub 分支保护和审查记录承担。范围外的边缘情况记为 MINOR 并登记，不作为 BLOCKER。

V1-I5：本轮不涉及 L8 的 TEST 计数，只记录在此。

需要说明的一次操作：本轮开始时，我为了确认审查对象，运行过一次 `git write-tree`，输出 08ecca00538a53479dbb45f6418e7090d7718003。
- 这个树对象原本就存在（Executor 用它生成了 review_fixes_round2.diff），所以不会新写对象。
- 但 git 可能借此刷新 .git/index 中的 cache-tree 扩展，这只是元数据，暂存的内容没有变（见项目 0 第 1 节：index 与树逐项相同）。
- 之后各脚本都改用不写任何东西的比较方法（ls-files -s 对 ls-tree -r）。

## 文件

脚本（自写，不 import、不调用、不复制 metrix/e1-v1/src、tests、reports 或 metrix/e1-pilot 的代码）：
- /home/user/OpenMythos/metrix/e1-v1/audit/ib_r2_lib.py
- /home/user/OpenMythos/metrix/e1-v1/audit/ib_r2_0_object.py
- /home/user/OpenMythos/metrix/e1-v1/audit/ib_r2_1_save67.py
- /home/user/OpenMythos/metrix/e1-v1/audit/ib_r2_2_v1i17.py
- /home/user/OpenMythos/metrix/e1-v1/audit/ib_r2_3_testpaths.py

完整 stdout（须入库），目录 /home/user/OpenMythos/metrix/e1-v1/audit/stdout/impl_b/：
- ib_r2_0_object_round2.txt
- ib_r2_1_save67_round2.txt、ib_r2_1_save67_round2_repeat.txt
- ib_r2_2_v1i17_round2.txt、ib_r2_2_v1i17_round2_repeat.txt
- ib_r2_3_testpaths_round2.txt
- ib_r2_run_log_round2.txt：命令、退出码、两次重复运行的 cmp 结果（都是 identical）、全部脚本与输出的 sha256

第 1 轮的脚本与 stdout（ib_*.py、ib_lib.py、stdout/impl_b/ib_*.txt）仍在原处，与第 1 轮 ib_run_log.txt 记录的 sha256 逐个相同（见项目 0 第 6 节），须与本轮文件一起入库。

临时目录：metrix/e1-v1/audit/tmp_impl_b_r2/ 没有建立，本轮不需要临时文件。

共同的命令前缀：
```
cd /tmp; PY=/tmp/claude-0/-home-user-OpenMythos/26fd8e8e-f54e-557c-abc3-b303a7010bfb/scratchpad/venv/bin/python; A=/home/user/OpenMythos/metrix/e1-v1/audit; O=$A/stdout/impl_b
```

运行记录（ib_r2_run_log_round2.txt 摘录）：
```
$ python -I -B metrix/e1-v1/audit/ib_r2_0_object.py   -> ib_r2_0_object_round2.txt, exit=0
$ python -I -B metrix/e1-v1/audit/ib_r2_1_save67.py   -> ib_r2_1_save67_round2.txt, exit=0
$ python -I -B metrix/e1-v1/audit/ib_r2_2_v1i17.py   -> ib_r2_2_v1i17_round2.txt, exit=0
$ python -I -B metrix/e1-v1/audit/ib_r2_3_testpaths.py   -> ib_r2_3_testpaths_round2.txt, exit=0
$ python -I -B metrix/e1-v1/audit/ib_r2_1_save67.py   -> ib_r2_1_save67_round2_repeat.txt, exit=0 (second independent process)
$ python -I -B metrix/e1-v1/audit/ib_r2_2_v1i17.py   -> ib_r2_2_v1i17_round2_repeat.txt, exit=0 (second independent process)
# cmp ib_r2_1_save67_round2.txt ib_r2_1_save67_round2_repeat.txt
identical
# cmp ib_r2_2_v1i17_round2.txt ib_r2_2_v1i17_round2_repeat.txt
identical
```

## 项目 0（前提）与项目 4：审查对象，以及三个 case 文件的 blob

命令：`$PY -I -B $A/ib_r2_0_object.py > $O/ib_r2_0_object_round2.txt 2>&1`（exit=0）

原始输出：
```
== 1. review object
HEAD 75361f67f619326124639a4e2d2ec5a62ea77410 branch metrix-e1-v1-protocol-v1
OK   HEAD = 75361f67f619326124639a4e2d2ec5a62ea77410 on metrix-e1-v1-protocol-v1
OK   index (git ls-files -s) equals tree 08ecca00538a53479dbb45f6418e7090d7718003 entry by entry (7443 entries)
OK   no unstaged change of a tracked file (git diff --name-only empty)
== 2. the round-2 change set
metrix/e1-v1/reviews/tree-08ecca00538a53479dbb45f6418e7090d7718003/review_fixes_round2.diff: 59736 bytes, sha256 ff5776b335405978766ac257e53089d995afdb9595a0624b6088f68d8ef0af77
git diff 6e4ff30388060905943e23aec83fdcf0c6bceb16 08ecca00538a53479dbb45f6418e7090d7718003: 59736 bytes, sha256 ff5776b335405978766ac257e53089d995afdb9595a0624b6088f68d8ef0af77
OK   review_fixes_round2.diff = git diff of the two trees, byte for byte
  M	metrix/e1-v1/reports/impl/PROVENANCE.md
  M	metrix/e1-v1/reports/impl/b/provenance_diffs.txt
  A	metrix/e1-v1/reports/impl/b/t4_round1_fixes.txt
  M	metrix/e1-v1/src/metrix_e1v1/interpretations.py
  M	metrix/e1-v1/src/metrix_e1v1/iso.py
  M	metrix/e1-v1/src/metrix_e1v1/train.py
  M	metrix/e1-v1/tests/test_st12.py
  M	metrix/e1-v1/tests/test_train.py
OK   every changed path is under metrix/e1-v1/ (8 paths)
changed code paths: ['metrix/e1-v1/src/metrix_e1v1/interpretations.py', 'metrix/e1-v1/src/metrix_e1v1/iso.py', 'metrix/e1-v1/src/metrix_e1v1/train.py', 'metrix/e1-v1/tests/test_st12.py', 'metrix/e1-v1/tests/test_train.py']
OK   the code changes are exactly interpretations.py, iso.py, train.py, test_st12.py, test_train.py
== 3. frozen files
OK   PROTOCOL_FROZEN (round-2 tree) names the freeze commit 9a19e70e1bc16130368caa00bd1bf6fbc126bc8c
OK   METRIX_E1V1_PROTOCOL.md  round-2 tree blob = freeze blob, sha256 df710d1c7ccf3acba4b2ae25df0a0c5f8a07d3cd8d1c02f3de65eae3c40a504e = PROTOCOL_FROZEN
OK   DATA_MANIFEST.json       round-2 tree blob = freeze blob, sha256 2a35d40c7192b4f8df2dfa765714340009070d9b3e4b750cee994ae78c3e6767 = PROTOCOL_FROZEN
OK   SPLIT_MANIFEST.json      round-2 tree blob = freeze blob, sha256 667943a503204d689dc7baef48583652b6947ad62694825995ac6a0d9d64a40b = PROTOCOL_FROZEN
OK   DOSE_SPACE.json          round-2 tree blob = freeze blob, sha256 44923d80614d780a010cd9742689e2fccdc949b4144b221a8de6469e898a7bc2 = PROTOCOL_FROZEN
OK   DAMAGE_MANIFEST.json     round-2 tree blob = freeze blob, sha256 5a05e5e7ffef7829328f2edbed2c15d4a52f2d99c4052cf30ef57a4a672588cd = PROTOCOL_FROZEN
== 4. the three case files (inputs of round-1 items 1-3)
  d2_contexts.json       blob round 1 7475c8ce6b1f87836e67f388aaca2d07afdb8c97 | blob round 2 7475c8ce6b1f87836e67f388aaca2d07afdb8c97 | sha256 round 2 259d00b36168c873a79cc463e4460c0c5fbee3ce2c2076642f2c1e25ec262fd8
OK   d2_contexts.json       same blob in tree 6e4ff3038806 and tree 08ecca00538a
OK   d2_contexts.json       sha256 = the value of round 1 (ib_0_inputs.txt section 5)
OK   d2_contexts.json       working tree bytes = round-2 tree blob
  iso_cases.json         blob round 1 9eec4545631a7c4912916fb50e8d6efb8d963a53 | blob round 2 9eec4545631a7c4912916fb50e8d6efb8d963a53 | sha256 round 2 f7575acef6338ad8369cf57881b2c6738b8a759f377a6fa126983c0e05a3852a
OK   iso_cases.json         same blob in tree 6e4ff3038806 and tree 08ecca00538a
OK   iso_cases.json         sha256 = the value of round 1 (ib_0_inputs.txt section 5)
OK   iso_cases.json         working tree bytes = round-2 tree blob
  bootstrap_cases.json   blob round 1 9f752eb11160aa8132131b405c8602ecd1bddf52 | blob round 2 9f752eb11160aa8132131b405c8602ecd1bddf52 | sha256 round 2 d799c6cf8c1e527262cb4b6a577816f01ea86b4f10353efdf6e01ffbaa425c80
OK   bootstrap_cases.json   same blob in tree 6e4ff3038806 and tree 08ecca00538a
OK   bootstrap_cases.json   sha256 = the value of round 1 (ib_0_inputs.txt section 5)
OK   bootstrap_cases.json   working tree bytes = round-2 tree blob
OK   reports/impl/b/cases.py (the Executor's generator of the case files) has the same blob in both trees
== 5. blobs of the modules read in this round
  src/metrix_e1v1/train.py             CHANGED  round 1 ba689ade7e82  round 2 5cb1fb65fcea
  src/metrix_e1v1/iso.py               CHANGED  round 1 5a310a4f3447  round 2 b95d270511a9
  src/metrix_e1v1/interpretations.py   CHANGED  round 1 8992b8444d90  round 2 f0e354e6ef22
  tests/test_train.py                  CHANGED  round 1 fd3a8d783562  round 2 4660ea8baf35
  tests/test_st12.py                   CHANGED  round 1 e9869313ab88  round 2 dd29d78deebb
  tests/conftest.py                    same     round 1 492804281b77  round 2 492804281b77
  src/metrix_e1v1/evaluate.py          same     round 1 b6fa781a4be8  round 2 b6fa781a4be8
  src/metrix_e1v1/stats.py             same     round 1 7edb45e8be3b  round 2 7edb45e8be3b
  src/metrix_e1v1/contract.py          same     round 1 12c9f00690a9  round 2 12c9f00690a9
  src/metrix_e1v1/mode.py              same     round 1 4c394b6a1cdc  round 2 4c394b6a1cdc
  src/metrix_e1v1/gate_d.py            same     round 1 9df3e6075e0c  round 2 9df3e6075e0c
  src/metrix_e1v1/data.py              same     round 1 1b2df6e7be29  round 2 1b2df6e7be29
  src/metrix_e1v1/damage_data.py       same     round 1 be426ade9885  round 2 be426ade9885
  src/metrix_e1v1/leakage.py           same     round 1 53ee8ffe7b39  round 2 53ee8ffe7b39
  src/metrix_e1v1/frozen.py            same     round 1 f9bb87b36f01  round 2 f9bb87b36f01
  src/metrix_e1v1/names.py             same     round 1 be12ba3e129e  round 2 be12ba3e129e
== 6. round-1 audit files unchanged since round 1 (sha256 listed in stdout/impl_b/ib_run_log.txt)
OK   ib_run_log.txt lists 13 sha256 (6 scripts, 7 outputs)
OK   metrix/e1-v1/audit/ib_0_inputs.py                    sha256 unchanged
OK   metrix/e1-v1/audit/ib_1_d2.py                        sha256 unchanged
OK   metrix/e1-v1/audit/ib_2_iso.py                       sha256 unchanged
OK   metrix/e1-v1/audit/ib_3_bootstrap.py                 sha256 unchanged
OK   metrix/e1-v1/audit/ib_4_testpaths.py                 sha256 unchanged
OK   metrix/e1-v1/audit/ib_lib.py                         sha256 unchanged
OK   metrix/e1-v1/audit/stdout/impl_b/ib_0_inputs.txt     sha256 unchanged
OK   metrix/e1-v1/audit/stdout/impl_b/ib_1_d2.txt         sha256 unchanged
OK   metrix/e1-v1/audit/stdout/impl_b/ib_1_d2_repeat.txt  sha256 unchanged
OK   metrix/e1-v1/audit/stdout/impl_b/ib_2_iso.txt        sha256 unchanged
OK   metrix/e1-v1/audit/stdout/impl_b/ib_3_bootstrap.txt  sha256 unchanged
OK   metrix/e1-v1/audit/stdout/impl_b/ib_3_bootstrap_repeat.txt sha256 unchanged
OK   metrix/e1-v1/audit/stdout/impl_b/ib_4_testpaths.txt  sha256 unchanged
RESULT: PASS
```

是否与 Executor 一致：一致。
- review_fixes_round2.diff 与 `git diff 6e4ff30 08ecca00` 逐字节相同。
- 代码改动只涉及五个文件：interpretations.py、iso.py、train.py、test_st12.py、test_train.py。
- 项目 4：三个 case 文件（d2_contexts.json、iso_cases.json、bootstrap_cases.json）在两棵树中的 blob 相同，sha256 也与第 1 轮相同。生成它们的 cases.py 也没有变。evaluate.py、stats.py、gate_d.py 同样没有变。所以第 1 轮项目 1–3 的结论（D2 打分输入、iso 夹逼与 6.7、bootstrap，差异均为 0）对本轮树仍然成立。

## 项目 1：第 6.7 节的当场保存（dose_point_handler 的三组人造学习量）

命令：`$PY -I -B $A/ib_r2_1_save67.py > $O/ib_r2_1_save67_round2.txt 2>&1`（exit=0；再跑一次写入 _repeat，cmp 结果 identical）

做法：
- 我按协议第 6.7 节的原文写了两种实现：一种是逐字的集合写法；另一种是流式写法，在第 j 点作判定时只看得到 a_1..a_j。另外加上「F 在 d0 总是保存」。
- 测试的参数（三组曲线与期望值）、small_contract 的关键字参数（passes=4, ladder=(1,2,3,4)）、conftest 中 d0 的表达式（ladder[len(ladder)//2] = 3），都用 ast 从审查树的 blob 中读出。没有 import 这些文件。

原始输出（第 78–132 行是对 save_reasons、dose_point_handler、crossed_at、should_save 的 ast.unparse 代码清单，这里省略，完整内容在 ib_r2_1_save67_round2.txt 中；其余逐字照录）：
```
== 0. frozen values
OK   DOSE_SPACE iso.targets [0.7, 0.8, 0.9], tau_dev 0.1 = Fraction('0.70'), ('0.80'), ('0.90'); Fraction('0.10')
OK   protocol 6.7 states the rule (quoted in this script)
OK   protocol 6.7 states the always-saved checkpoints (quoted in this script)
DOSE_SPACE checkpoint_retention.rule: after the DEV evaluation of dose point j: save (with state_sha256) if some target t not yet crossed before j has |a_j - t| <= 0.10; never delete
DOSE_SPACE checkpoint_retention.always_saved: ['F at d0 (3 seeds)', 'S and Y final (3 seeds each)', 'P+ final (3 seeds)', 'Z0 final (3 seeds)']
OK   always_saved[0] = 'F at d0 (3 seeds)'; no curve method other than F is always saved
== A. tests/test_train.py::test_3_dose_point_handler_saves_in_place_by_6_7 (round-2 tree, read with ast)
OK   one pytest.mark.parametrize decorator
parametrize names: 'method, acqs, want'
  case: ('L', ['0.55', '0.65', '0.75', '0.95'], [2, 3, 4])
  case: ('F', ['0.10', '0.20', '0.30', '0.40'], [3])
  case: ('A', ['0.85', '0.86', '0.92', '0.99'], [1, 2, 3])
OK   three cases L, F, A
OK   the curves are those of the instruction (L 0.55 0.65 0.75 0.95; F 0.10 0.20 0.30 0.40; A 0.85 0.86 0.92 0.99)
OK   one small_contract call
small_contract keywords: {'passes': 4, 'ladder': (1, 2, 3, 4)}
OK   small_contract(contract, passes=4, ladder=(1, 2, 3, 4))
OK   conftest.small_contract sets d0 = ladder[len(ladder) // 2] (expression read: ladder[len(ladder) // 2])
small_contract keyword arguments named 'passes': ['tuple(ladder)', 'passes']
OK   small_contract: methods F, L, A get passes=passes; dose.passes = tuple(ladder)
OK   small_contract changes F, L, A only
ladder (1, 2, 3, 4) -> d0 = 3 (the 3rd dose point)
OK   d0 = 3 passes = the 3rd dose point
OK   small_contract does not change targets or tau_dev
-- L  a = ['11/20', '13/20', '3/4', '19/20']
   dose point j=1 (pass 1) a_j=11/20 6.7 targets (literal) []             (streaming) []            
   dose point j=2 (pass 2) a_j=13/20 6.7 targets (literal) ['7/10']       (streaming) ['7/10']      
   dose point j=3 (pass 3) a_j=3/4   6.7 targets (literal) ['7/10', '4/5'] (streaming) ['7/10', '4/5']
   dose point j=4 (pass 4) a_j=19/20 6.7 targets (literal) ['9/10']       (streaming) ['9/10']      
OK   L: the two formulations agree at every dose point
   auditor saved passes: [2, 3, 4]  reasons: [(2, ['6.7 t=7/10']), (3, ['6.7 t=7/10', '6.7 t=4/5']), (4, ['6.7 t=9/10'])]
   test expected want:   [2, 3, 4]
OK   L: the auditor's saved passes [2, 3, 4] = the test's expected value [2, 3, 4]
   t=7/10 bracket lo=2 hi=3 (passes 2, 3)
OK   L: both ends of the t=7/10 bracket are saved
   t=4/5 bracket NOT_REACHED
   t=9/10 bracket NOT_REACHED
-- F  a = ['1/10', '1/5', '3/10', '2/5']
   dose point j=1 (pass 1) a_j=1/10  6.7 targets (literal) []             (streaming) []            
   dose point j=2 (pass 2) a_j=1/5   6.7 targets (literal) []             (streaming) []            
   dose point j=3 (pass 3) a_j=3/10  6.7 targets (literal) []             (streaming) []              + always: F at d0
   dose point j=4 (pass 4) a_j=2/5   6.7 targets (literal) []             (streaming) []            
OK   F: the two formulations agree at every dose point
   auditor saved passes: [3]  reasons: [(3, ['always: F at d0'])]
   test expected want:   [3]
OK   F: the auditor's saved passes [3] = the test's expected value [3]
   t=7/10 bracket NOT_REACHED
   t=4/5 bracket NOT_REACHED
   t=9/10 bracket NOT_REACHED
-- A  a = ['17/20', '43/50', '23/25', '99/100']
   dose point j=1 (pass 1) a_j=17/20 6.7 targets (literal) ['4/5', '9/10'] (streaming) ['4/5', '9/10']
   dose point j=2 (pass 2) a_j=43/50 6.7 targets (literal) ['4/5', '9/10'] (streaming) ['4/5', '9/10']
   dose point j=3 (pass 3) a_j=23/25 6.7 targets (literal) ['9/10']       (streaming) ['9/10']      
   dose point j=4 (pass 4) a_j=99/100 6.7 targets (literal) []             (streaming) []            
OK   A: the two formulations agree at every dose point
   auditor saved passes: [1, 2, 3]  reasons: [(1, ['6.7 t=4/5', '6.7 t=9/10']), (2, ['6.7 t=4/5', '6.7 t=9/10']), (3, ['6.7 t=9/10'])]
   test expected want:   [1, 2, 3]
OK   A: the auditor's saved passes [1, 2, 3] = the test's expected value [1, 2, 3]
   t=7/10 bracket NOT_REACHED
   t=4/5 bracket NOT_REACHED
   t=9/10 bracket lo=2 hi=3 (passes 2, 3)
OK   A: both ends of the t=9/10 bracket are saved
== B. properties of the auditor's rule (auditor's own random curves)
OK   literal and streaming formulations agree on 20000 curves (lengths 4 and 10)
OK   prefix invariance on 20000 curves: decisions at 1..j unchanged when a_{j+1}.. are redrawn
OK   9408 qualified brackets, ends not saved: 0
== C. the streaming form against the Executor's 300 saved sets (iso_cases.json, by iso.should_save)
OK   300 sequences, saved sets equal: mismatches 0
OK   cases.py (read) fills 'saved' with iso.should_save(sq, j, ...) for j = 1..10
OK   iso.should_save: code identical in the round-1 and round-2 trees
OK   iso.crossed_at: code identical in the round-1 and round-2 trees
OK   iso.bracket: code identical in the round-1 and round-2 trees
OK   iso._exact: code identical in the round-1 and round-2 trees
OK   iso.py: the round-2 change is docstring only (ASTs without docstrings equal)
== D. the production path in the round-2 tree (read, not run)
---- train.save_reasons (ast.unparse of the round-2 blob)
[lines 78-132: ast.unparse listings of save_reasons, dose_point_handler, crossed_at, should_save; see the file]
handle(event) statements in order:
   - ev = evaluate(event['model'])
   - a = Fraction(acquisition(ev))
   - j = event['dose_index']
   - if j is not None:     acqs.append(a)     if len(acqs) != j:         raise ImplementationFail('%s: dose point %d evaluated out of order' % (spec.name, j))
   - reasons = save_reasons(spec, contract, event['pass'], j, acqs)
   - ck = save_checkpoint(event['model'], spec, event['pass'], ckpt_dir, base_state_sha256=base_state_sha256, disk_check=disk_check) if reasons else None
   - return {'evaluation': ev, 'acq': str(a), 'save_reasons': reasons, 'checkpoint': ck}
OK   handle: evaluate the model of this dose point, then its Acq, then the dose index
OK   handle: a curve point appends a_j and requires len(acqs) == j (a_1..a_j exactly, in order)
OK   handle: the 6.7 decision is save_reasons(spec, contract, pass, j, acqs) with acqs = a_1..a_j at this moment
OK   handle: save_checkpoint of this model at this pass iff reasons is non-empty; no other save
OK   handle returns the record
calls in dose_point_handler: ['Fraction', 'ImplementationFail', 'acqs.append', 'acquisition', 'evaluate', 'len', 'save_checkpoint', 'save_reasons', 'str']
OK   dose_point_handler calls nothing else (no file read, no lookahead)
OK   save_reasons: curves use iso.should_save(acqs, j, targets, tau_dev)
OK   save_reasons: F at d0 always
OK   save_reasons: a control (not a curve) is always saved at its last pass
OK   should_save: uses a_1..a_j only; 'not crossed before j' = no crossing within a_1..a_{j-1}; |a_j - t| <= tau_DEV
OK   crossed_at: a_{j-1} < t <= a_j for j >= 2
OK   train_run: on_dose_point is called inside the step loop right after the last step of pass k (later passes not yet trained)
OK   train_run: the handler's record (with 'checkpoint') is stored in RunResult.dose_points
OK   dose_points: curve dose index j = position of pass k in dose.passes (1-based)
OK   observation: dose_point_handler has no caller inside train.py (the caller is the stage-C entry; the test drives it)
== E. observation: how the handler takes the Acq (protocol 6.4 2a: exact rationals)
OK   handle converts acquisition(ev) with Fraction(...) and has no type check of its own
OK   iso._exact (inside should_save) rejects a float, but it receives the already converted Fraction
auditor arithmetic: Fraction(0.7) = 3152519739159347/4503599627370496 < Fraction('0.70'): True
auditor arithmetic: |Fraction(0.8) - Fraction('0.70')| = 2251799813685249/22517998136852480 > Fraction('0.10'): True
auditor rule at j=1, a_1 = 0.80: exact input -> ['7/10', '4/5', '9/10'] ; the same value passed as the float 0.8 -> ['4/5', '9/10']
(stats.acc returns a Fraction, so the formal path gives exact values; a float would be converted silently. MINOR, see report.)
RESULT: PASS
```

是否与 Executor 一致：一致，差异数为 0。
- 我算出应保存的剂量点：L 为 [2, 3, 4]，F 为 [3]（6.7 规则下一个也不保存，只有 d0 = 第 3 遍「总是保存」），A 为 [1, 2, 3]。三组都与测试中的 want 相同。
- 每个合格夹逼的两端都在保存集合中：L 在 t=0.7 的 (2,3)，A 在 t=0.9 的 (2,3)。
- 我没有运行测试。Executor 的 reports/impl/b/t4_round1_fixes.txt 第 181 行记录「219 passed」，比第 1 轮的 215 项多 4 项，即 3 个参数化用例加 test_full_checkpoint。我只核对了期望值本身。

对代码的判断（只读，未运行）：dose_point_handler 与 save_reasons 按第 6.7 节，只用 a_1..a_j 当场作出决定。
- 时机：train_run 在第 k 遍最后一步之后、下一遍训练之前调用 on_dose_point，所以此时 a_{j+1} 还不存在。
- 状态：handler 每次只追加 a_j，并检查 len(acqs) == j。剂量点乱序，或同一个 handler 被用于第二次训练，都会抛出 ImplementationFail。
- 判定：save_reasons 调用的 iso.should_save 只取 acqs[:j]，「之前未越过」按 crossed_at(a[:j-1], t) 判断，与协议中的「没有 i < j」相同。
- 保存：只有判定理由非空时才调用 save_checkpoint，没有其他保存路径。
- 总是保存：F 在 k == d0 时总是保存；对照组在最后一遍总是保存。
- 旁证：should_save、crossed_at、bracket、_exact 的代码与第 1 轮逐字相同。第 1 轮已核对 should_save 在 300 条序列上与我的实现一致，本轮我用流式写法再比一次，差异仍为 0。
- 观察（不是问题）：dose_point_handler 在 train.py 中还没有调用方，生产入口属于阶段 C；目前只由这个测试驱动。

## 项目 2：V1-I17 与 iso.freeze_content

命令：`$PY -I -B $A/ib_r2_2_v1i17.py > $O/ib_r2_2_v1i17_round2.txt 2>&1`（exit=0；再跑一次写入 _repeat，cmp 结果 identical）

原始输出（第 43–63 行是 freeze_content 的代码清单，第 73–75 行是 method_status 的代码清单，这里省略，完整内容在文件中；其余逐字照录）：
```
== 1. V1-I17 in interpretations.py (round-2 tree, AST)
module string constants: {'PENDING': 'PENDING_REVIEW_GATE', 'ACCEPTED_A': 'ACCEPTED（Review Gate 2026-11-29）'}
OK   one ENTRIES assignment
ids: ['V1-I1', 'V1-I2', 'V1-I3', 'V1-I4', 'V1-I5', 'V1-I6', 'V1-I7', 'V1-I8', 'V1-I9', 'V1-I10', 'V1-I11', 'V1-I12', 'V1-I13', 'V1-I14', 'V1-I15', 'V1-I16', 'V1-I17']
OK   ids V1-I1 .. V1-I17, in order, unique
  V1-I1  stage A status ACCEPTED（Review Gate 2026-11-29）
  V1-I2  stage A status ACCEPTED（Review Gate 2026-11-29）
  V1-I3  stage A status ACCEPTED（Review Gate 2026-11-29）
  V1-I4  stage A status ACCEPTED（Review Gate 2026-11-29）
  V1-I5  stage A status ACCEPTED（Review Gate 2026-11-29）
  V1-I6  stage A status ACCEPTED（Review Gate 2026-11-29）
  V1-I7  stage B status PENDING_REVIEW_GATE
  V1-I8  stage B status PENDING_REVIEW_GATE
  V1-I9  stage B status PENDING_REVIEW_GATE
  V1-I10 stage B status PENDING_REVIEW_GATE
  V1-I11 stage B status PENDING_REVIEW_GATE
  V1-I12 stage B status PENDING_REVIEW_GATE
  V1-I13 stage B status PENDING_REVIEW_GATE
  V1-I14 stage B status PENDING_REVIEW_GATE
  V1-I15 stage B status PENDING_REVIEW_GATE
  V1-I16 stage B status PENDING_REVIEW_GATE
  V1-I17 stage B status PENDING_REVIEW_GATE
OK   V1-I1..I6 ACCEPTED (stage A); V1-I7..I17 PENDING_REVIEW_GATE (stage B)
OK   ENTRIES: round 1 had V1-I1..I16; round 2 = the same 16 entries unchanged + V1-I17 appended
OK   interpretations.py: everything other than ENTRIES is unchanged (pending(), pending_problem(), as_records())
V1-I17 id       V1-I17
V1-I17 status   PENDING_REVIEW_GATE
V1-I17 stage    B
V1-I17 where    iso.freeze_content
V1-I17 protocol 6.4 rule 4, 6.5 (对每个可比较的 (X, t)), 6.8 (TEST 要评测的全部 checkpoint 清单), 9.3
V1-I17 text     The TEST checkpoint list of the selection freeze record holds the two bracket checkpoints of every seed of every (method, t) that is comparable (all 3 seeds bracketed). When a method is NOT_REACHED at t, the checkpoints of its bracketed seeds are not evaluated on TEST: by rule 4 the method takes part in no comparison at t, and 6.5 matches only comparable (X, t). TEST is evaluated once, so this cannot be extended afterwards (code-reviewer round 1 of stage B, MAJOR 3).
OK   V1-I17: PENDING, stage B, where iso.freeze_content
OK   pending() lists every PENDING entry (so V1-I17 keeps every TEST path refusing until ruled)
OK   protocol 6.5 contains '对每个可比较的 (X, t)' (cited in V1-I17.protocol)
OK   protocol 6.8 contains 'TEST 要评测的全部 checkpoint 清单' (cited in V1-I17.protocol)
OK   protocol 6.4 rule 4 contains '3 个种子都不是 NOT_REACHED,方法 X 在 t 才可比较;否则 X 在 t 记为 NOT_REACHED,不参与 t 的任何比较'
OK   V1-I17.protocol also cites 6.4 rule 4 and 9.3
DOSE_SPACE iso.method_rule: a method is comparable at t only if all 3 seeds are bracketed; otherwise NOT_REACHED; no extrapolation
OK   DOSE_SPACE iso.method_rule = 'all 3 seeds are bracketed' (V1-I17 says the same)
OK   V1-I17 text: comparable = all 3 seeds bracketed; a NOT_REACHED method's bracketed seeds are not on the TEST list
== 2. iso.freeze_content and iso.method_status (round-2 tree, AST)
OK   iso.py: round-2 change is docstring only
[lines 43-63: ast.unparse of freeze_content; see the file]
OK   freeze_content docstring cites V1-I17
writes into want: ["want[m, s, e[side]['dose_index']]"]
enclosing if-tests of each write: [["x['status'] == COMPARABLE"]]
OK   the only write into the TEST list is under `if x['status'] == COMPARABLE` (no other condition, no other write)
OK   the TEST list is keyed (method, seed, dose index): deduplicated across t
method calls on want: ['want.items()']
OK   no other mutation of want (the only method call on it is the read want.items())
OK   the list is ordered by method (order of points), seed, dose index
OK   both bracket ends (lo, hi) of each seed
[lines 73-75: ast.unparse of method_status; see the file]
OK   method_status: COMPARABLE iff at least one seed and every seed given is BRACKETED
OK   iso_points: the per-(method, t) status is method_status of its seeds
OK   observation: neither method_status nor iso_points checks that a method has exactly 3 seeds (see MINOR in the report)
== 3. the auditor's model of the V1-I17 TEST list (own curves; illustration)
auditor model on 2000 own curve sets: V1-I17 list 50069 checkpoints in total, 'every bracketed seed' 71951; sets where V1-I17 leaves something out: 1973
OK   the V1-I17 list is a subset of the 'every bracketed seed' list (by construction)
RESULT: PASS
```

是否与 Executor 一致：一致。V1-I17 的表述与 iso.freeze_content 的代码相符。
- TEST 清单只有一处写入 `want[m, s, dose_index]`，它只受 `x["status"] == COMPARABLE` 一个条件约束。
- COMPARABLE 由 method_status 判定：所给种子全部 BRACKETED 时才成立。
- 清单按 (方法, 种子, 剂量点) 作键，所以自动去重；排序依次按方法、种子、剂量点。
- iso.py 本轮只改了 docstring。
- interpretations.py 中，前 16 条与第 1 轮完全相同，V1-I17 追加在最后，状态为 PENDING。因此 pending_problem() 不为空，所有 TEST 路径仍然拒绝。
- V1-I17 引用的协议原文（6.5「对每个可比较的 (X, t)」、6.8「TEST 要评测的全部 checkpoint 清单」、6.4 第 4 条）都在冻结协议中。

需要注意的地方：
- V1-I17 写的是「all 3 seeds bracketed」，method_status 判定的是「所给的全部种子」，没有核对种子数恰好是 3（见 MINOR-R2-2）。
- 第 3 节是我用自己生成的曲线做的示意，不是对 Executor 结果的比对：2000 组中有 1973 组，V1-I17 会排除某些已夹逼种子的 checkpoint。TEST 只评一次，这个读法事后无法补救；它已登记为 PENDING，交 Review Gate 裁决。

## 项目 3：本轮改动没有引入生成、读取或统计 TEST 的代码路径

命令：`$PY -I -B $A/ib_r2_3_testpaths.py > $O/ib_r2_3_testpaths_round2.txt 2>&1`（exit=0）

原始输出（第 2 节中两处 module-level 的长行，脚本已截断到 300 个字符，文件中即如此；以下逐字照录）：
```
== 1. added / removed lines of src/ and tests/ (git diff 6e4ff3038806 08ecca00538a)
added lines 75, removed lines 3
  + src/metrix_e1v1/train.py                 [file-access] # torch.save writes them once (a per-key copy would write the 151936 x 2048 embedding twice)
  + tests/test_st12.py                       [TEST-name] fixture `generated` (data.generate) reads eval_sets.jsonl line by line, decodes its DEV rows and matches the
  + tests/test_train.py                      [file-access] assert saved == want and sorted(p.name for p in tmp_path.iterdir()) == ["%s-pass%02d.pt" % (spec.name, k) for k in want]
  + tests/test_train.py                      [file-access] sd = torch.load(info["path"], map_location="cpu", weights_only=True)["state_dict"]
added lines with a TEST name: 1
OK   added lines naming a TEST source are only in test_st12.py (docstring) or interpretations.py (V1-I17 text)
OK   added lines with file access are only in train.py / test_train.py (checkpoint save; tmp_path; torch.load of the saved checkpoint)
== 2. changed modules: functions added / removed / changed (code without docstrings)
-- src/metrix_e1v1/train.py: added ['dose_point_handler'], removed [], code changed ['save_checkpoint'], module-level statements changed 1
     module-level +from fractions import Fraction
-- src/metrix_e1v1/iso.py: added [], removed [], code changed [], module-level statements changed 0
-- src/metrix_e1v1/interpretations.py: added [], removed [], code changed [], module-level statements changed 2
     module-level -ENTRIES = ({'id': 'V1-I1', 'status': ACCEPTED_A, 'stage': 'A', 'where': 'approvals.require, approvals.pushed_bytes, errors.ApprovalRefused', 'protocol': '16 (批准入库), 13 (ST16)', 'text': "An approval counts as '写入 approvals/ 并提交、推送' when the file approvals/<序号>_<事件>.md is in the latest commit of the  ...
     module-level +ENTRIES = ({'id': 'V1-I1', 'status': ACCEPTED_A, 'stage': 'A', 'where': 'approvals.require, approvals.pushed_bytes, errors.ApprovalRefused', 'protocol': '16 (批准入库), 13 (ST16)', 'text': "An approval counts as '写入 approvals/ 并提交、推送' when the file approvals/<序号>_<事件>.md is in the latest commit of the  ...
-- tests/test_train.py: added ['test_3_dose_point_handler_saves_in_place_by_6_7', 'test_full_checkpoint_stores_the_tied_embedding_once'], removed [], code changed [], module-level statements changed 0
-- tests/test_st12.py: added [], removed [], code changed [], module-level statements changed 2
     module-level -'Implementation Task Order V1.0 section 6, test 15: change one byte of any frozen file or data file and the run stops\nat once with ST12 (protocol v1 section 13 ST12; PROTOCOL_FROZEN).\n\nCovered, each with the message of the check that must fire:\n  - the five frozen files at the freeze commit (ra ...
     module-level +'Implementation Task Order V1.0 section 6, test 15: change one byte of any frozen file or data file and the run stops\nat once with ST12 (protocol v1 section 13 ST12; PROTOCOL_FROZEN).\n\nCovered, each with the message of the check that must fire:\n  - the five frozen files at the freeze commit (ra ...
OK   new or changed functions: train.dose_point_handler, train.save_checkpoint, and the two new tests in test_train.py
== 3. calls, attributes and strings inside the new or changed functions
-- src/metrix_e1v1/train.py :: dose_point_handler
   calls:   ['Fraction', 'ImplementationFail', 'acqs.append', 'acquisition', 'evaluate', 'len', 'save_checkpoint', 'save_reasons', 'str']
   names:   ['Fraction', 'ImplementationFail', 'a', 'acqs', 'acquisition', 'base_state_sha256', 'ck', 'ckpt_dir', 'contract', 'disk_check', 'ev', 'evaluate', 'event', 'handle', 'j', 'len', 'reasons', 'save_checkpoint', 'save_reasons', 'spec', 'str']
   strings: ['%s: dose point %d evaluated out of order', 'acq', 'checkpoint', 'dose_index', 'evaluation', 'model', 'pass', 'save_reasons']
   flagged: []
OK   dose_point_handler: no file access of its own and no TEST name (evaluate and acquisition are given by the caller)
-- src/metrix_e1v1/train.py :: save_checkpoint
   calls:   ['FZ.HEX64.fullmatch', 'ImplementationFail', 'Path', 'adapter_state', 'any', 'checkpoint_name', 'd.mkdir', 'disk_check', 'info.update', 'isinstance', 'model.state_dict', 'os.replace', 'path.exists', 'path.stat', 'path.with_suffix', 'sd.values', 'state_sha256', 'str', 't.is_floating_point', 'tensors_sha256', 'time.perf_counter', 'torch.save']
   names:   ['FZ', 'ImplementationFail', 'Path', 'adapter', 'adapter_state', 'any', 'base_state_sha256', 'checkpoint_name', 'ckpt_dir', 'd', 'disk_check', 'info', 'isinstance', 'k', 'model', 'name', 'os', 'path', 'payload', 'sd', 'spec', 'state_sha256', 'str', 't', 't0', 'tensors_sha256', 'time', 'tmp', 'torch']
   strings: ['%s.pt', '.pt.tmp', 'L', 'a full checkpoint is float32 (protocol 6.7)', 'adapter', 'an L checkpoint needs the base state_sha256', 'base_state_sha256', 'bytes', 'checkpoint %s exists; checkpoints are not overwritten', 'full', 'kind', 'lora_adapter', 'method', 'name', 'pass', 'path', 'seconds', 'seed', 'state_dict', 'state_sha256']
   flagged: ['Path', 'torch.save']
OK   save_checkpoint: file access only Path(ckpt_dir) and torch.save of the checkpoint; no TEST name
OK   save_checkpoint: the round-2 change is `sd = model.state_dict()` (no data read)
-- tests/test_train.py :: test_3_dose_point_handler_saves_in_place_by_6_7
   calls:   ['Fraction', 'ISO.bracket', 'M.smoke_mode', 'T.RunSpec', 'T.dose_point_handler', 'T.train_run', 'iter', 'next', 'pytest.mark.parametrize', 'set', 'small_contract', 'sorted', 'tiny_model', 'tmp_path.iterdir']
   names:   ['Fraction', 'ISO', 'M', 'T', 'acqs', 'b', 'c', 'contract', 'd', 'data_rows', 'h', 'iter', 'k', 'method', 'next', 'p', 'pytest', 'res', 'saved', 'script', 'set', 'small_contract', 'sorted', 'spec', 't', 'tiny_model', 'tmp_path', 'tok', 'want', 'x']
   strings: ['%s-pass%02d.pt', '0', '0.10', '0.20', '0.30', '0.40', '0.55', '0.65', '0.75', '0.85', '0.86', '0.92', '0.95', '0.99', 'A', 'F', 'L', 'checkpoint', 'cpu', 'hi', 'lo', 'method, acqs, want', 'pass', 'status', 'stub']
   flagged: ['tmp_path.iterdir']
OK   test_3_dose_point_handler...: evaluation is a stub, checkpoints go to tmp_path, data are the data_rows fixture; no TEST name
OK     its only file access: tmp_path.iterdir()
-- tests/test_train.py :: test_full_checkpoint_stores_the_tied_embedding_once
   calls:   ['T.RunSpec', 'T.save_checkpoint', 'm.lm_head.weight.data_ptr', 'm.model.embed_tokens.weight.data_ptr', 'm.parameters', 'p.element_size', 'p.numel', "sd['lm_head.weight'].data_ptr", "sd['model.embed_tokens.weight'].data_ptr", 'sum', 'tiny_model', 'torch.load']
   names:   ['T', 'info', 'm', 'p', 'sd', 'sum', 'tiny_model', 'tmp_path', 'torch', 'unique']
   strings: ['Z0', 'bytes', 'cpu', 'lm_head.weight', 'model.embed_tokens.weight', 'path', 'state_dict']
   flagged: ['torch.load']
OK   test_full_checkpoint...: its only file access is torch.load of the checkpoint it just wrote to tmp_path; no TEST name
the data_rows fixture (conftest.py, unchanged blob) is the set of generated non-TEST files:
   | @pytest.fixture(scope='session')
   | def data_rows(generated):
   |     import json
   |     out = {n: FZ.parse_jsonl(b) for n, b in generated['files'].items() if n.endswith('.jsonl')}
   |     out['candidates.json'] = json.loads(generated['files']['candidates.json'])
   |     return out
OK   test_data_hashes.py (unchanged) asserts that no TEST file is among the generated files
== 4. TEST refusals still in place (unchanged modules, read)
evaluate_model first statement: if split != 'dev':     raise ImplementationFail('TEST evaluation is refused: the TEST gate (testgate.py) is wired in the second work commit of stage B')
OK   evaluate.evaluate_model refuses every split except 'dev' before anything else
leakage.py lines using pending_problem: ['problem = INT.pending_problem()']
   | def verify_authorization(authorization, fz):
   |     if not isinstance(authorization, TestAuthorization):
   |         raise ImplementationFail('TEST paths run only in section 10 step 10 (no TestAuthorization)')
   |     if authorization.frozen_commit != fz.record.commit:
   |         raise ImplementationFail('TEST path refused: authorization for freeze commit %s, PROTOCOL_FROZEN names %s' % (authorization.frozen_commit, fz.record.commit))
   |     problem = INT.pending_problem()
   |     if problem:
   |         raise ImplementationFail('TEST path refused: %s' % problem)
   |     raise ImplementationFail(STAGE_A_REFUSAL)
OK   leakage.verify_authorization (unchanged) refuses while an interpretation is PENDING (V1-I7..I17), and otherwise still refuses (STAGE_A_REFUSAL)
OK   train.py (round 2) names no TEST file, split or gate
== 5. test_st12.py: module docstring only
OK   test_st12.py: ASTs without docstrings equal (no code change)
   --- 
   +++ 
   @@ -12 +12,4 @@
   -    whole-file sha256 and footer row count (Review Gate ruling on stage A, 2026-11-29, item 4);
   +    whole-file sha256 and footer row count (Review Gate ruling on stage A, 2026-11-29, item 4); besides, the session
   +    fixture `generated` (data.generate) reads eval_sets.jsonl line by line, decodes its DEV rows and matches the
   +    test rows on their row-prefix bytes only, counting them (protocol 0; whether this falls under item 4 is asked of
   +    Review Gate, reports/impl/IMPL_B_REPORT.md);
OK   the docstring now states the row-prefix match and count of eval_sets.jsonl (round-1 MINOR-2)
observation: reports/impl/IMPL_B_REPORT.md (named by the docstring) in the round-2 tree: False
RESULT: PASS
```

判断：本轮改动没有引入任何生成、读取或统计 TEST 的代码路径，与 Executor 的说法一致。
- dose_point_handler 自身不访问文件，也没有任何 TEST 名称。evaluate 与 acquisition 由调用方传入。evaluate.evaluate_model（未改动）的第一条语句就拒绝 split 不是 "dev" 的评测。
- save_checkpoint 本轮只把一行改为 `sd = model.state_dict()`，它的文件操作只有 checkpoint 的写入。
- 两个新测试都只用：存根评测、data_rows fixture（非 TEST 的生成文件；test_data_hashes 断言其中没有 TEST 文件）、tmp_path、以及刚写出的 checkpoint。
- test_st12.py 只改了 docstring，没有代码变化。
- interpretations.py 只追加了 V1-I17（状态 PENDING）。leakage.verify_authorization（未改动）因此仍拒绝一切 TEST 路径。
- 数据生成模块（data、names、damage_data、leakage、frozen）的 blob 与第 1 轮相同。

第 1 轮 MINOR-2 的处理：test_st12.py 的 docstring 已写明 eval_sets.jsonl 的行首匹配计数，并注明这是否属于裁决第 4 项的例外，已交 Review Gate 确认。
- 观察：docstring 指向的 reports/impl/IMPL_B_REPORT.md 在树 08ecca00 中还不存在，推测提交时才写入，请 Executor 确认。

第 1 轮 MINOR-1（stats 的 "units" 字段）：stats.py 本轮未改动，按第 9 节只登记，与指令一致。

## 登记项（MINOR，不是 BLOCKER；按 Task Order 第 9 节登记）

MINOR-R2-1（train.dose_point_handler 中学习量的精确性）：
- 问题：`a = Fraction(acquisition(ev))` 会把浮点数默默转成二进制精确值。iso._exact 本来会拒绝浮点数，但它收到的已经是转换后的 Fraction，所以这道检查被绕过了。
- 后果：如果传入浮点 0.8，|a − 0.70| 会大于 0.10，第 6.7 节在 t=0.70 的保存理由就会消失，违背协议第 6.4 节第 2a 条（ib_r2_1 第 E 节的算例）。
- 目前不会发生：生产中的 Acq 来自 stats.acc，返回的就是 Fraction。
- 建议：handler 在转换之前先拒绝非 int / Fraction 的值（与 iso._exact 相同），或者直接把原值交给 _exact。
- 不在 TEST 闸门的防范对象之内。

MINOR-R2-2（「3 个种子」没有在代码中核对）：
- 问题：iso.method_status 与 iso_points 判定的是「所给种子全部 BRACKETED」，没有核对种子数恰好是 3。而 V1-I17、DOSE_SPACE iso.method_rule 与协议第 6.4 节第 4 条写的都是 3 个种子。
- 后果：如果阶段 C 的调用方漏传了一个种子，某个方法可能只凭 2 个种子就被判为 COMPARABLE，进入 TEST 清单。
- 目前的缓解：ST6 会使任何失败的训练以 IMPLEMENTATION_FAIL 停止，而且目前没有生产调用方。
- 建议：阶段 C 接线时，在 iso_points 或其调用方断言每个方法的种子集合等于 contract.methods[m].seeds。
- 这段代码自第 1 轮就存在，我第 1 轮没有指出。不在防范对象之内。

参考（不是问题）：
- test_3_dose_point_handler 参数化的行内注释不完整，但期望值正确：L 在第 3 遍还有 t=0.8 的理由；A 在第 1、2 遍还有 t=0.9 的理由。
- dose_point_handler 尚无生产调用方，与 code-reviewer 第 1 轮 MAJOR 2 所说「接线属于阶段 C」的情形相同。

## 运行后的 git status --short（原始输出）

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
A  metrix/e1-v1/reports/impl/b/t4_round1_fixes.txt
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
?? metrix/e1-v1/audit/ib_r2_0_object.py
?? metrix/e1-v1/audit/ib_r2_1_save67.py
?? metrix/e1-v1/audit/ib_r2_2_v1i17.py
?? metrix/e1-v1/audit/ib_r2_3_testpaths.py
?? metrix/e1-v1/audit/ib_r2_lib.py
?? metrix/e1-v1/audit/stdout/impl_b/
?? metrix/e1-v1/reviews/tree-08ecca00538a53479dbb45f6418e7090d7718003/
?? metrix/e1-v1/reviews/tree-6e4ff30388060905943e23aec83fdcf0c6bceb16/
```

暂存的条目与本轮开始时完全相同（index 与树 08ecca00 逐项相同，见项目 0）。新增的未跟踪文件只有 metrix/e1-v1/audit/ 下的 ib_r2_*.py 与 stdout/impl_b/ 下的 *_round2*.txt。reviews/ 下的两个目录是 Executor 建立的，本轮开始时就已存在。

结论：PASS
