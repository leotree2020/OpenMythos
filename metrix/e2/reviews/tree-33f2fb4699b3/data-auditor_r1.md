## data-auditor：METRIX-E2 试跑显存补丁，工作提交第 1 轮（暂存树 33f2fb4699b39115e15fea97589f1394bff79929，HEAD 8455baea39ad25fd18aa6694de034770941da672）

五项（A 到 E）全部一致，结论 PASS。一共写了 4 个脚本，stdout 与 stderr 合并存为同名文件，4 个脚本的退出码都是 0。

**运行环境与约束**
- 主机 vm（Claude Code 云容器，只用 CPU），时间 2026-12-06T19:30:09Z。
- 只加载了 Qwen3-1.7B 的 tokenizer，4 个文件的 sha256 与 v1b DATA_MANIFEST 一致；没有加载任何模型权重，没有生成或读取任何 TEST。
- 没有 import、调用或复制 Executor 的代码：metrix/e2/src 与 metrix/e1-v1b/src 只读过，用来确认批大小、各部分的顺序和字段名。
- 我写的临时文件只在 /tmp/claude-0/s/604568106465/scratchpad/da_trialmem_r1/ 下。

**脚本与输出**
- /home/user/OpenMythos/metrix/e2/audit/da_trialmem_r1_a_batchload.py 及 _stdout.txt（项 A；`/tmp/claude-0/s/604568106465/scratchpad/venv/bin/python -I -B <脚本>`）
- /home/user/OpenMythos/metrix/e2/audit/da_trialmem_r1_b_astdiff.py 及 _stdout.txt（项 B；`/usr/bin/env python3 -I -B <脚本>`）
- /home/user/OpenMythos/metrix/e2/audit/da_trialmem_r1_c_release.py 及 _stdout.txt（项 C；同上）
- /home/user/OpenMythos/metrix/e2/audit/da_trialmem_r1_de_paths.py 及 _stdout.txt（项 D、E；同上）

---

### A. 诊断的独立复算：一致

**做法**
- **E2 的数据：** 用冒烟目录 /tmp/claude-0/s/604568106465/scratchpad/smoke_patch/data/ 中的文件。6 个文件的规范化 sha256 都等于 E2 DATA_MANIFEST 的参考值，核对通过后才使用。
- **v1b 的数据：**
  - v1_facts.jsonl 等于 4eeee6d1…，v1_d2_dev.jsonl 等于 f40c146a…。
  - dev_qa 与 candidates 由我自己重建，分别等于 39ea5ea1… 与 79600769…。
  - v1b 的 D1 DEV 就是 e8350160…（与 E2 相同）。
- **序列与分批：** 按协议条文构造序列，按评测的顺序连续切片。批大小为 qa 64、cb 64、d1 16、d2 32。

**逐批比对（每批的 load 与最长长度，以及形状字段）**

stdout 原文：`comparisons 196; mismatches 0: []`、`RESULT: CONSISTENT`。

| 部分 | 序列数 / 批数 | 最大 load（第几批） | 新最大值出现的批 |
|---|---|---|---|
| E2 完整 DEV qa | 2560 / 40 | 2368（16） | [0,5,7,16] |
| E2 完整 DEV d1 | 400 / 25 | 4096（0） | [0] |
| E2 完整 DEV d2 | 700 / 22 | 24768（18） | [0,1,3,18] |
| E2 N 的 cb | 960 / 15 | 1280（13） | [0,1,2,6,13] |
| E2 学习量检查 | 1920 / 30 | 2368（12） | [0,3,4,5,12] |
| E2 RAG DEV | 2560 / 40 | 7296（36） | 共 11 个，[0,3,5,6,7,8,15,16,27,35,36] |
| v1b 完整 DEV d2 | 800 / 25 | 24992（1） | [0,1] |

- v1b 的 qa、d1、cb、检查也全部逐批一致。
- 与冻结值的独立对照：DEV 输入 token 总数，普通问答 77648、RAG 214284，都等于 ARM_SPACE.json `authoring_retrieval_dev` 中的值。

**试跑记录逐部分读出（allocated / reserved，GB）**
- 判定线 0.80 × 85,094,825,984 B = 68.0759 GB。
- E2 超线的部分：
  - F 阶段 1 的完整 DEV 评测：41.65 / 76.17
  - F-seq 的完整 DEV 评测：41.65 / 76.35
  - A 阶段 1 的完整 DEV 评测：48.54 / 83.43
  - RAG DEV 评测：15.82 / 81.41
- E2 线下的部分：TEST-code-path 27.89 / 62.20；检查的 reserved 在 35.0 到 42.7 之间；训练步的 reserved 最大 47.740。
- v1b：F 41.84 / 49.37，A 48.73 / 56.95，TEST-code-path 28.08 / 35.48。
- Owner 消息里的数字全部吻合。

**「allocated 与 v1b 相同、reserved 超出」的核对**
- 每一对部分中，E2 的 allocated 都不高于 v1b，相差在 1% 以内：
  - 完整 DEV 评测（F 与 A）及 TEST-code-path：都是 −0.1895 GB。
  - 检查：−0.0787 GB。
- 完整 DEV 评测的 reserved：F 多 +26.80 至 +26.98 GB，A 多 +26.48 GB。
- RAG：allocated 低于判定线，reserved 高于判定线。
- 判断一致。
- 补充（仅供参考）：两处 allocated 差值除以最大 load 的差值，分别为每个位置 846,130 B（d2，相差 224 个位置）和 1,229,856 B（检查，相差 64 个位置），与 fp32 logits 的规模相符（每个位置 607,744 B）。

### B. 数值路径未变：一致

**树的核对**
- a102bd4（试跑所用代码）与 a35dff1 的 metrix/e2/src 是同一棵树 09841d7a…，run_e2.py 是同一个 blob。
- trial_record 中的 code_commit 等于 a102bd4。
- 暂存树的 metrix/e2/src 为 4c18f835…，run_e2.py 没有变。

**语法树差异**
- 比较了 32 个 .py 文件，去掉了 docstring。
- 有差异的文件：compute.py 2 处、evaluate.py 10 处、pipeline.py 10 处、rag.py 1 处、train.py 4 处，共 27 处、58 条语句。
- 分类（原文）：`{'(i)': 4, '(ii)': 11, '(iii)': 27, '(iii) counterpart': 16}`、`[ok] every hunk statement is (i), (ii) or (iii) (no OTHER)`。
- **(i) del 语句：** sequence_logprobs 的 del 增加了 pos、tgt；next_token_logprobs 的 del 增加了 rows、last。
- **(ii) 释放调用：** 三个批循环各增加一次 release_device_cache；删除了 acquisition_check 中 1 处、_score_parts 中 6 处、rag.evaluate 中 1 处。
- **(iii) memory_reserved 的读取与记录：**
  - compute.py：memory_peaks 增加参数 reserved_at_start 与对应字段；新增函数 memory_reserved。
  - pipeline.py：reset_peaks 返回 memory_reserved；TrialParts.run 记录 reserved0；preflight_probe 与 step2 记录各窗口开始时的值。
  - train.py：_memory_start、_memory_end、train_stage 记录每步开始时的值。

**擦除证明**
- 两边都去掉 (i) 与 (ii)，再按规则 R-a 到 R-h 擦除 memory_reserved 的记录（每次擦除都记录了行号）。
- 之后 32 个文件逐个 `ast.dump equal after erasure`，全部 [ok]。擦除规则只在暂存树上起作用。

**del 的安全性**
- 新 del 的 4 个名字（pos、tgt、rows、last）在循环内都是先赋值后读取，循环结束后也没有被读取。

**判定没有变**
- preflight_memory_check 与 trial_memory_check 的语法树没有变，只读 max_memory_reserved / max_memory_allocated。
- 包内没有任何代码读取 memory_reserved_at_start。

### C. 每批恰好释放一次：一致

**前向调用的位置**
- train.py 之外，模型前向调用只有 evaluate.py 的 L134、L157、L331、L345，分别位于 sequence_logprobs、next_token_logprobs、greedy_generate 的批循环内。
- train.py 的 L413、L421、L423 是训练步，不是评测。

**三个批循环（L133、L156、L319）**
- 循环体最后一句都是 `release_device_cache(device)`，循环内恰好调用一次。
- 前一句都是 del。
- 批循环本身没有 break、continue、return、yield；greedy_generate 只有内层循环在 L342 的 break。
- release_device_cache 只在 CUDA 设备上调用 `torch.cuda.empty_cache()`，CPU 上不做任何事。

**调用图（从评测入口出发）**
- 入口：_score_parts、acquisition_check、evaluate_model、trial_test_code_path、rag.evaluate、preflight_probe、Run.evaluate、Run.acquisition_check、pipeline.test_evaluate。
- 从每个入口能到达、并含前向调用的函数，都只在上述三个循环函数之内。
- 各部分的路径：
  - qa、cb、S 映射：经 _scored_rows 到 sequence_logprobs。
  - d1：general_nll 到 sequence_logprobs。
  - d2：score_d2 到 next_token_logprobs。
  - em：greedy_generate。
  - 检查与 RAG：都经 score_qa 到 sequence_logprobs。
- 其它评测函数对 `model` 只是传参，或调用 .eval()。

### D. TEST 路径未放宽：一致

**代码改动**
- review_input.diff 共 11 个文件，其中没有 TEST 相关的 6 类模块（testgate.py、test_data.py、damage_e2.py、approvals.py、termination.py、frozen*.py）。
- 用 git diff 核对 a35dff1 → 暂存树（57 个文件）与 HEAD → 暂存树（25 个文件），其中都没有这些模块。
- 这 7 个模块文件的 blob 都没有变。
- evaluate_model、trial_test_code_path、test_load_check、pipeline.test_evaluate 等函数的语法树没有变；rag.evaluate 中 `if split == 'test':` 这一块也没有变。

**冒烟**
- smoke.txt 以 `RESULT: PASS`、`exit=0` 结束。
- 冒烟所用的树 ae86561e，其 src 与 run_e2.py 与被审查的树相同。
- 仓库里提交的 smoke_report.json 与工作目录中的冒烟报告逐字节相同。
- 两条 TEST 命令：
  - test_generator：refused 为 true，返回码 1，out_exists 与 stop_record_exists 都为 False。
  - test-evaluate：refused 为 true，返回码 1，results 的状态在执行前后都是空。
- 被拒绝的输出路径（step10_refused_out、step10_refused_stop.json、step11_refused_work）现在都不存在；test_files_under_work 为空。
- 与 a35dff1 时期的冒烟（metrix/e2/reports/ruling/smoke_report.json）相比，拒绝的各项除 stdout、stderr 与路径外完全相同。

### E. 冻结与受保护的文件：一致

- **五个冻结文件：** 工作区、暂存树、HEAD、冻结提交 5d9cd85 中的字节，sha256 都等于 PROTOCOL_FROZEN 的记录（81d984ce… / d5495331… / 2b50cd35… / 6050e654… / ca6298d7…）。PROTOCOL_FROZEN 中列出的 v1b 与 v1 文件也一致。
- **索引：** 用临时对象目录执行 git write-tree，得到 33f2fb46…，等于被审查的树；`git diff --quiet` 退出码 0。
- **受保护的路径：** HEAD → 暂存树的 25 个文件中没有受保护的路径。PROTOCOL_FROZEN 的 blob，以及 gpu_trial、approvals、results/command_output、e1-pilot、e1-v1、e1-v1b、sandbox、.claude/agents 这些目录的树，在 HEAD 与暂存树中都相同。

---

**说明（不影响结论）**
- 我自己的脚本有过两处 bug，修好后才做最终运行，提交的 stdout 都来自修好后的版本：
  - 脚本 C：第一次运行时把 Trial.base 与 D.generate 误判为前向调用，并在打印时崩溃。
  - 脚本 DE：第一次运行时路径归一化漏掉了 venv 与 inputs 的路径，报了两条假 FAIL。
- CPU 冒烟覆盖不到只在 CUDA 上执行的分支：empty_cache 与 memory_reserved 的记录在 CPU 上都返回 None。这一部分只做了静态核对，实际效果要等换机器重做试跑才能验证。
- TEST-code-path 的 reserved 为 62.20 GB，在线下，但比 v1b 也多了 26.7 GB。它同样经 _score_parts，在本补丁覆盖的范围内。
- 两条 TEST 命令在补丁前后都是在第一道守卫（代码未提交）处被拒绝。更深的 TEST 闸门代码没有变，这一点是按静态核对确认的。

**运行后 `git status --short` 原始输出**
```
M  metrix/e2/SUBMISSION_NOTE.md
M  metrix/e2/reports/impl/make_submission_note.py
A  metrix/e2/reports/trial_memory/compare_a35dff1.txt
A  metrix/e2/reports/trial_memory/compare_a35dff1_smoke_model.py
A  metrix/e2/reports/trial_memory/diag_batch_load.py
A  metrix/e2/reports/trial_memory/diag_e2.json
A  metrix/e2/reports/trial_memory/diag_e2.txt
A  metrix/e2/reports/trial_memory/diag_v1b.json
A  metrix/e2/reports/trial_memory/diag_v1b.txt
A  metrix/e2/reports/trial_memory/excess_check.py
A  metrix/e2/reports/trial_memory/excess_check.txt
A  metrix/e2/reports/trial_memory/pending.txt
A  metrix/e2/reports/trial_memory/pytest.txt
A  metrix/e2/reports/trial_memory/smoke.txt
A  metrix/e2/reports/trial_memory/smoke_report.json
A  metrix/e2/reports/trial_memory/st11_margin.py
A  metrix/e2/reports/trial_memory/st11_margin.txt
A  metrix/e2/reports/trial_memory/trial_target_demo.txt
A  metrix/e2/reports/trial_memory/wc_submission_note.txt
M  metrix/e2/src/metrix_e2/compute.py
M  metrix/e2/src/metrix_e2/evaluate.py
M  metrix/e2/src/metrix_e2/pipeline.py
M  metrix/e2/src/metrix_e2/rag.py
M  metrix/e2/src/metrix_e2/train.py
A  metrix/e2/tests/test_trial_memory.py
?? metrix/e2/audit/da_trialmem_r1_a_batchload.py
?? metrix/e2/audit/da_trialmem_r1_a_batchload_stdout.txt
?? metrix/e2/audit/da_trialmem_r1_b_astdiff.py
?? metrix/e2/audit/da_trialmem_r1_b_astdiff_stdout.txt
?? metrix/e2/audit/da_trialmem_r1_c_release.py
?? metrix/e2/audit/da_trialmem_r1_c_release_stdout.txt
?? metrix/e2/audit/da_trialmem_r1_de_paths.py
?? metrix/e2/audit/da_trialmem_r1_de_paths_stdout.txt
?? metrix/e2/reviews/tree-33f2fb4699b3/
```
- 标为 M、A 的条目与 `?? metrix/e2/reviews/tree-33f2fb4699b3/` 在我开始之前就已存在，是 Executor 的暂存改动和未跟踪目录。
- 我只新增了 metrix/e2/audit/ 下 8 个以 da_trialmem_r1_ 开头的未跟踪文件。
- `git diff --quiet` 退出码 0，没有改动任何被跟踪的文件。

结论：PASS