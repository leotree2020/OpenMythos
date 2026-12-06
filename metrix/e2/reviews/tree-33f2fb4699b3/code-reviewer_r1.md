code-reviewer 审查报告：METRIX-E2 试跑显存补丁，工作提交（暂存树 33f2fb4699b39115e15fea97589f1394bff79929），第 1 轮

已按要求先读仓库中的 /home/user/OpenMythos/.claude/agents/code-reviewer.md（tools: Read, Grep, Glob），并以它为定义。
审查环境：本会话只能用 Read、Grep、Glob，没有运行任何命令。只凭读代码得出的判断都标为「未验证」。引用了仓库内已提交原始输出（写明路径与行号）的判断算作已验证。
审查依据：review_input.diff、暂存树中的源码（metrix/e2/src/metrix_e2/*.py、tests/test_trial_memory.py、reports/trial_memory/*.py）、METRIX_E2_PROTOCOL.md 第 12 节段 T，以及 Owner 消息 metrix/e2/tasks/E2_TRIAL_MEMORY_PATCH_OWNER_MESSAGE.md 的 B 部分与 C 1。

## 一、发现（共 9 条：BLOCKER 0 条，MAJOR 0 条，MINOR 9 条）

MINOR | metrix/e2/src/metrix_e2/pipeline.py:1279（相关：train.py:382、389、174-175） | **问题：** 预检「evaluation」窗口的 memory_reserved_at_start 不是在评测真正开始时取的。它在检查事件内部、检查刚结束时的 reset 上读取。之后 train.event 在检查事件末尾调用一次 empty_cache（train.py:389），在评测事件开头又经 release_gradients 调用一次（train.py:382→175）。所以这个值是「窗口开始时」，与 Owner B 3 所说的「该部分开始时」字面上略有出入。它只是记录字段，不影响判定。 | **证据：** `start["evaluation"] = r.reset_peaks()` 位于 `if event["kind"] == "check":` 分支内；"preflight" 分支只有 `result["evaluation"] = CP.memory_peaks(r.device, start["evaluation"])`。 | **建议：** 在报告与 RUNBOOK 中写明该字段的含义是「reset 时」。也可以在 "preflight" 分支开头另记一次 memory_reserved（只加字段）。登记即可。

MINOR | metrix/e2/src/metrix_e2/train.py:189-205；compute.py:213-222 | **问题：** 两处字段写法不一致，而且有重复逻辑。_memory_end 总是写入键 "memory_reserved_at_start"，值可以是 None；compute.memory_peaks 在值为 None 时省略这个键。train._memory_start 另写了一份读取 memory_reserved 的代码，与 compute.memory_reserved 重复。在 CUDA 上两处都取到非 None 的值，所以实际没有影响。 | **证据：** train.py:205 `"memory_reserved_at_start": reserved_at_start`；compute.py:213-214 `if reserved_at_start is not None: out["memory_reserved_at_start"] = ...`；train.py:195 `return int(torch.cuda.memory_reserved(device))`。 | **建议：** 统一成一种写法（都省略，或都写 None）。如果不存在循环导入问题，复用 compute.memory_reserved。

MINOR | metrix/e2/tests/test_trial_memory.py:308-314 | **问题：** 测试 (3) 对预检窗口只直接调用了 CP.memory_peaks，没有经过实际的接线：Run.reset_peaks 的返回值（pipeline.py:458）、preflight_probe 的 start 字典（pipeline.py:1270-1285）、step2 的传参（pipeline.py:1321-1324）。CPU 冒烟中这些值都是 None，所以这段接线在上 GPU 之前从未带着非 None 的值跑过。测试 docstring 中「the preflight windows hold it」的说法偏大。B 3 不在 C 1 的测试要求之内。 | **证据：** `w = {m: {k: CP.memory_peaks("cuda", 5_000_000_000) for k in ("steps", "check", "evaluation")} ...}` | **建议：** 用 FakeCuda 驱动 preflight_probe 的 check 与 preflight 两个事件，断言三个窗口的 memory_reserved_at_start 分别等于各自 reset 时的值；或者在报告中如实写明这一点。

MINOR | metrix/e2/tests/test_trial_memory.py:263、271 | **问题：** FakeCuda.resets 只在递增，从未被断言，是死字段。 | **证据：** `self.now, self.peak, self.alloc, self.resets = 0, 0, 0, 0`；`self.resets += 1`；全文件没有其它地方读取 resets。 | **建议：** 删掉；或者用它断言 TrialParts.run 与 _memory_start 各 reset 一次。

MINOR | metrix/e2/src/metrix_e2/evaluate.py:150-151 | **问题：** next_token_logprobs 的 docstring 这次被改过，但仍写着「tests/test_evaluate.py keeps the former function and compares with torch.equal」。metrix/e2/tests/ 下没有 test_evaluate.py（Glob 结果：只有 conftest、test_equality、test_metrics_not_reached、test_rag_and_d1_test、test_scenarios、test_testgate、test_trial_memory），这个文件只存在于 metrix/e1-v1/tests/ 和 metrix/e1-v1b/tests/。 | **证据：** 见 docstring 原文。 | **建议：** 注明是 metrix/e1-v1b/tests/test_evaluate.py，或删去这句。

MINOR | metrix/e2/reports/trial_memory/diag_batch_load.py:22；excess_check.py:30-31；st11_margin.py:65-66 | **问题：** 诊断脚本里有魔法数字：`VOCAB = 151936`、`K = {...}`，以及正式集合的规模 `480 * 4`、`640 * 4`、`240 * 4`、`400`、`700`，都是硬编码，没有从 config.json、冻结 manifest 或生成的数据读取。这些数与 diag_e2.txt:4-19 的条数一致（检查 30 批，N 评测 40+15+25+22=102 批），因此结论不受影响。 | **证据：** st11_margin.py `n_check = -(-480 * 4 // bs["qa"])`。 | **建议：** 从 smoke_config/config.json 的 vocab_size 与 diag_e2.json 的 sequences 取数；登记即可。

MINOR | metrix/e2/reports/trial_memory/diag_batch_load.py:94-99 | **问题：** v1b 一侧用 check_inputs_without_d2_test 替换 D.check_inputs 时，去掉了 v1b 原函数的输入布局核对。其余输入照常哈希。这只是诊断脚本，不进入流水线。 | **证据：** v1b 原函数 metrix/e1-v1b/src/metrix_e1v1b/data.py:138-139 有 `if sorted(paths) != sorted(FZ.INPUT_KEYS): raise ...`，替换函数里没有这一段。 | **建议：** 保留该核对（键集合减去 SKIP 后比较），或在 docstring 中写明省去了它。

MINOR（未验证，GPU） | metrix/e2/tests/test_trial_memory.py:233-254；reports/trial_memory/compare_a35dff1_smoke_model.py | **问题：** C 1(2) 的逐元素相等只在 CPU 上做。CPU 上 release_device_cache 是空操作（evaluate.py:103-104 只在 CUDA 上调用 empty_cache），修正前后在 CPU 上的差别只是多 del 几个名字、少几次空调用。所以这项比较不能回答「CUDA 上逐批 empty_cache 是否改变数值」。它能检出的是批划分、顺序、padding、dtype、公式的改变。从代码看，empty_cache 只归还未被引用的缓存块，不触及任何存活张量，数值不应改变；但 GPU 上没有修正前后的直接对照。这是按 Owner 的指定（CPU 冒烟模型）做的。 | **证据：** compare_a35dff1.txt:6-16 全部 equal=True，RESULT: PASS（CPU）。 | **建议：** 在报告中如实写明这一局限。重做试跑中，E1（有检查与无检查的 state_sha256 相等）与 Z (ii) 仍是 GPU 上对「检查不改变训练」的间接守卫。

MINOR（未验证） | 证据完整性：metrix/e2/reviews/tree-33f2fb4699b3/code_subtrees.txt | **问题：** 对照基准是 a35dff1，而送审 diff 是 HEAD 到暂存树。仓库中没有「a35dff1 与 HEAD 的 metrix/e2/src 相同」的原始输出，只有 tasks/E2_FORMAL_RUN_OWNER_MESSAGE.md:24 中 Review Gate 的陈述「a35dff1 之后没有改动 src 下的代码」。试跑记录的 code_commit 为 a102bd4（gpu_trial/trial_record.json:32）。本会话没有 Bash，无法自行核对。 | **证据：** code_subtrees.txt 只列出 ae86561e、9c88e763、33f2fb46 三棵树的 src 哈希，没有 a35dff1 与 HEAD 的。 | **建议：** 在证据中补一条 `git rev-parse a35dff1:metrix/e2/src HEAD:metrix/e2/src`（或 `git diff --stat a35dff1 HEAD -- metrix/e2/src metrix/e2/run_e2.py`）的原始输出。

## 二、Owner 指定的三个问题（C 5）

### (1) 有没有任何数值路径被改变？结论：没有（读代码得出；GPU 上未验证）

- **批的划分、顺序、内容与 padding：** _chunks（evaluate.py:107-111）、_batches（114-122），以及 greedy_generate 的切片、左 padding 与 position ids（319-330）都不在 diff 中，没有改动。测试在修正前后两份代码上都断言了前向次数等于独立算出的批数（tests/test_trial_memory.py:225），对 a35dff1 也成立，说明批数没有变化。
- **dtype 与公式：** 以下计算行都没有改动：sequence_logprobs 134-138（float32 log_softmax，float64 求和）、next_token_logprobs 157-164、greedy_generate 331-347，以及 judge、_scored_rows、score_qa、score_cb、score_d2、general_nll、em。
  - 新增的只有 del 的名字（139 行加了 pos、tgt；165 行加了 rows、last）和三处 release_device_cache(device)（140、166、350）。
  - 删除的只有 release 调用：_score_parts 各部分之后的调用、acquisition_check 中 score_qa 之后的调用、rag.evaluate 中 score_qa 之后的调用。
  - _chunks 永远不产生空批，所以 139 行 del pos、tgt 不会出现未定义的名字。
- **随机流、参数与优化器状态：** release_device_cache（evaluate.py:100-104）只调用 torch.cuda.empty_cache。检查的守卫没有改动，照常生效：train.py:379-402 的 event 中，`_rng_state` 在前后各取一次（381/390），`_versions` 在前后各取一次（383/393），另有 release_gradients（382）、no_grad（385），以及事件后的 empty_cache（389）。新增的 memory_reserved 读取（train.py:195、405；pipeline.py:458、968）只读分配器计数，不分配内存，也不消耗随机数。
- **判定线与判定量：** trial_memory_check（compute.py:256-261）与 preflight_memory_check（compute.py:236-253）的判定只读 max_memory_reserved，与 c.compute.memory_fraction 比较，都没有改动。新字段不参与判定。
- **已验证的部分：** compare_a35dff1.txt:6-16，在真实 DEV 数据与冒烟模型上，三种评测、检查、RAG 与三个批循环全部 equal=True，模型状态不变；pytest.txt:64-65 两项测试 PASSED。
- **未验证的部分：** CUDA 上 empty_cache 不改变数值这一点（见第一节 MINOR 第 8 条）。

### (2) 有没有评测或检查路径缺少释放？结论：没有

Grep 显示，src 中的模型前向只出现在 evaluate.py:134、157、331、345（三个批循环）和 train.py:413、421、423（训练步，不在本次范围内），没有 .generate( 调用。各路径如下：

| 路径 | 调用链 | 批循环 | 每批之后释放的行 | 开始前释放的行 |
|---|---|---|---|---|
| qa | evaluate.py:550 → score_qa:230 → _scored_rows:189 | sequence_logprobs:133 | evaluate.py:140 | evaluate.py:548 |
| cb | evaluate.py:552 → score_cb:238 → _scored_rows:189 | sequence_logprobs | :140 | :548 |
| d1 | evaluate.py:554 → general_nll:374 | sequence_logprobs | :140 | :548 |
| d2 | evaluate.py:556 → score_d2:281 | next_token_logprobs:156 | evaluate.py:166 | :548 |
| em | evaluate.py:558 → em:363 | greedy_generate:319 | evaluate.py:350 | :548 |
| S 映射 | evaluate.py:559-562 → score_s_mapping:250-251（两次 _scored_rows） | sequence_logprobs | :140 | :548 |
| TEST 代码路径 | trial_test_code_path:536 → _score_parts；段 T 的调用 pipeline.py:1142-1144 | 同上各部分 | 同上 | :548 |
| 正式 TEST 评测 | evaluate_model:519（闸门之后）→ _score_parts；pipeline.py:2133 | 同上各部分 | 同上 | :548 |
| 学习量检查 | acquisition_check:486 → score_qa；调用者 Run.acquisition_check pipeline.py:594（由正式 741、Z 835、段 T 1007 调用） | sequence_logprobs | evaluate.py:140 | evaluate.py:485 |
| RAG | rag.py:92 → E.score_qa；调用者 pipeline.py:1135（段 T）、1417（step 3）、2122（TEST） | sequence_logprobs | evaluate.py:140 | rag.py:91 |
| 预检中的检查 | pipeline.py:1276 → E.acquisition_check | sequence_logprobs | :140 | :485 |
| 预检中的当场评测 | pipeline.py:1283 → Run.evaluate:580-582 → evaluate_model → _score_parts（EVAL_PARTS = qa、d1、d2） | sequence_logprobs / next_token_logprobs | :140、:166 | :548 |
| 预检 t_ev（N 评测） | pipeline.py:1345（N_PARTS） | 同上 | :140、:166 | :548 |
| 段 T 完整 DEV 评测 | pipeline.py:1016 → Run.evaluate | 同上 | :140、:166 | :548 |
| 正式 s* 评测 | pipeline.py:673 → Run.evaluate | 同上 | :140、:166 | :548 |
| step 3 的 N 评测 | pipeline.py:1401 → Run.evaluate | 同上 | :140、:166 | :548 |

说明（预先存在的情况，不是本次改动造成的）：
- E2 流水线实际不调用 em。段 T 以 TG.CHECKPOINT_PARTS 调用 trial_test_code_path（pipeline.py:1143），TEST 各模型按 m["parts"] 评测，em 只出现在 TRIAL_TEST_PARTS 的默认值中。
- E2 流水线也不使用 with_s_mapping。
- 这两条路径都被测试覆盖。

### (3) TEST 路径有没有任何放宽？结论：没有

- 以下代码都不在 diff 中，没有改动：
  - evaluate_model 的 TEST 闸门（evaluate.py:504-516：formal、verify_authorization、require_test_session、require_gpu、claim_checkpoint）；
  - rag.evaluate 的 TEST 闸门（rag.py:69-82）；
  - test_load_check 与 1.5 倍界限（evaluate.py:451-469）；
  - TRIAL_TEST_FILES（evaluate.py:526）；
  - pipeline 的 test-evaluate 流程（pipeline.py:2077-2134）。
- testgate.py 与 leakage.py 不在改动列表中（step0_tools.txt:9-34）。
- TEST 路径上唯一的变化是释放时机：由「每部分之后」改为「每批之后」，开始前的那次释放保留（evaluate.py:548、rag.py:91）。
- 新测试与新脚本都不读取、不生成 TEST：
  - 测试使用虚构的行和临时仓库；
  - compare 与 diag 脚本用 D.generate 生成非 TEST 文件，并以 SKIP = ("d2_test_source",) 不打开 MMLU test parquet；
  - trial_box 只在 tmp_path 中写批准文件。

## 三、C 1 的测试覆盖

- **C 1(1)「每批之后恰好释放一次」：已覆盖，且测试能失败。**
  - **断言：** tests/test_trial_memory.py:177 用正则 `R(?:Ff*R)+` 全匹配调用日志；225 行断言前向批数等于独立算出的批数（180-186、214，由行数与 part_batch_sizes 算出）；228 行断言 R 的次数等于批数 + 1。
  - **能检出的情形：**
    - 某批之后漏释放：日志中出现相邻的 FF，正则失败；
    - 多一次释放：出现 RR 或 FfRf，失败；
    - 释放挪到前向之前：日志不以 R 结尾或出现 RR，失败；
    - 开始前的那次释放被删去：日志不以 R 开头，失败。
  - **区分力的实证：** 226 行对 a35dff1 的代码断言 `once_per_batch(log) is False`，并且通过了（pytest.txt:64）。
  - **覆盖范围：** DEV 评测（qa、cb、d1、d2、S 映射）、TEST 代码路径（qa、em、cb、d1、d2）、学习量检查、RAG。pipeline 中的包装函数与 split="test" 的正式评测没有直接运行，但它们调用的是同一组 E 函数。
  - **不检查的一点：** del 是否发生在 release 之前（只影响释放效果，不影响数值）。
- **C 1(2)「分数逐元素相等」：已覆盖，测试能在分数改变时失败，但局限见第一节 MINOR 第 8 条。**
  - **断言：** tests/test_trial_memory.py:243 对完整返回值做 `a == b`（含每个单元的行）；248-253 在长度升降交替的 id 列表上（批大小 3）直接比较三个批循环；254 断言模型状态不变。
  - **a35dff1 代码的来源可靠：** 152 行之前用 git hash-object 核对 git archive 取出的 a35dff1 evaluate.py 与该提交的 blob 相同（tests/test_trial_memory.py:146-148 一带）。
  - **真实数据上的补充：** compare_a35dff1.txt:6-16 用真实 DEV 数据与冒烟模型比较，结果为 PASS。
  - **局限：** 两处都在 CPU 上做，不能检出只在 CUDA 上出现的影响。
- **C 1(3)：已满足。** pytest.txt:11 显示 collected 55（原 51 个加新增 4 个），:69 显示 55 passed，exit=0；pyflakes 见 pytest.txt:2-3，exit=0。最终版 make_submission_note.py 的 pyflakes 见 wc_submission_note.txt:12-13，exit=0。上述运行所用的 src 与 tests 子树和送审树相同（code_subtrees.txt:8-19）。

## 四、其它核对

- 冻结文件、gpu_trial/、approvals/、results/command_output/ 都不在改动列表中（step0_tools.txt:9-34）。
- pending() 仍为 []，interpretations 两个文件没有改动（pending.txt:3-7）。
- 冒烟从段 T 跑到段 8，加上合成 TEST，结果 RESULT: PASS（smoke.txt:4-5、104-109）。
- 修正后 reserved 能否低于 68.08 GB，只能由换机器后的重做试跑实测。逐批释放之后，单批之内的碎片（KV cache、激活）仍会计入 reserved。按 excess_check.txt:9-11、59 的已分配峰值（F 41.65 GB，A 48.54 GB，RAG 15.82 GB）估计，有余量，但这是推断，未验证。

结论：PASS