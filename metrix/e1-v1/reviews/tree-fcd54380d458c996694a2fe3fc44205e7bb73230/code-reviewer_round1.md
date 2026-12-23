# code-reviewer, METRIX-E1-V1 implementation stage D patch, work commit, round 1; staged tree fcd54380d458c996694a2fe3fc44205e7bb73230
# final report extracted unchanged by metrix/e1-pilot/reports/round6/review_extract.py from code-reviewer_round1_transcript.jsonl
---
code-reviewer 第 1 轮：暂存树 fcd54380d458c996694a2fe3fc44205e7bb73230（阶段 D 补丁工作提交），相对 HEAD fc5d050

结论：没有 BLOCKER，也没有实质性 MAJOR；登记 MINOR 10 条。

审查方式：只用 Read/Grep/Glob 读了 diff、代码、协议和已提交的原始输出，没有运行任何命令或测试。另外读了 scratchpad 中已有的 transformers 源码和 qwen_model/config.json，只读配置，没有加载权重。凡涉及 GPU 行为的判断都标了『未验证』。引用已提交原始输出处视为已验证：
- t1_pytest.txt:32：329 passed
- t2_smoke.txt:34：not measured on cpu
- aborted 记录：n_dev_record.json:17 = 45,323,251,712 B；gate_d_record.json:30892 = 66,026,782,720 B；preflight_record.json:105-106；formal_20261202T062544Z.txt:95（total capacity 79.25 GiB，已分配 47.34 GiB）

文中用短名指代以下文件（行号以暂存树为准）：
- train.py = /home/user/OpenMythos/metrix/e1-v1/src/metrix_e1v1/train.py
- evaluate.py = /home/user/OpenMythos/metrix/e1-v1/src/metrix_e1v1/evaluate.py
- pipeline.py = /home/user/OpenMythos/metrix/e1-v1/src/metrix_e1v1/pipeline.py
- compute.py = /home/user/OpenMythos/metrix/e1-v1/src/metrix_e1v1/compute.py
- termination.py = /home/user/OpenMythos/metrix/e1-v1/src/metrix_e1v1/termination.py
- RUNBOOK = /home/user/OpenMythos/metrix/e1-v1/RUNBOOK_A100_V1.md
- 协议 = /home/user/OpenMythos/metrix/e1-v1/METRIX_E1V1_PROTOCOL.md
- test_train.py、test_evaluate.py、test_run_v1.py、test_step11.py 都在 /home/user/OpenMythos/metrix/e1-v1/tests/ 下
- aborted/ = /home/user/OpenMythos/metrix/e1-v1/aborted/run_20261202T062544Z/

=== 问题 (1)：剂量点评测前后，参数、优化器状态、随机流是否与修改前逐位相同 ===

回答：相同。CPU 上已由测试验证；GPU 未验证。

- **剂量点新增的操作只有三类，都不碰参数数据、opt.state 和随机数生成器：**
  - 把上一步的 logits/ce/loss/lb/lt/kl 局部名置为 None（train.py:604）。
  - 把可训练参数的 .grad 置为 None，再 empty_cache（train.py:459-467，605）。
  - 评测之后再 empty_cache 一次（train.py:612-613）。
- **新增的版本号核对：** `_versions`（train.py:470-478）在 606 取值、在 617-619 比较。对象是每个可训练参数和每个优化器状态张量（exp_avg、exp_avg_sq、step）的 id 与原地版本号。
- **梯度：**
  - 被置为 None 的是上一步的梯度。下一步在 backward（584）之前本来就执行 `opt.zero_grad(set_to_none=True)`（583）。
  - 所以新旧代码中下一步的 backward 都从 None 开始，梯度、clip（585）、AdamW step（587）逐位相同。
  - 最后一个剂量点之后没有代码再读 .grad：保存只用 state_dict（train.py:246、373）。
  - CPU 证据：test_train.py:136-158 用同一种子跑三次（不评测即不释放梯度、每个剂量点评测、评测加保存），比较最终 state_sha256 和每步 loss、grad_norm，F、L、A 全等。本树通过（t1_pytest.txt:32）。
- **随机流：** 释放梯度和 empty_cache 不消耗随机数。`_same_rng` 核对保留（取值 601，比较 614-616，覆盖 CPU 和当前 CUDA 生成器）。训练循环里不用 Python random。
- **数据顺序：** schedule 在循环外一次算出（train.py:544）；预检仍只取前 20 步（545-546）。新代码只在“预检且有回调”时把 points 设为 {最后一遍: None}（547-552），plan 不变。
- **核对的覆盖范围：** `_versions` 不覆盖 `p.data = …` 式替换、param_groups 超参、buffer 和冻结参数（冻结参数另有结束时的 frozen_sha256 核对，train.py:627-633）。评测路径中没有这些操作，不影响结论。
- **GPU：** empty_cache 只影响分配器，在确定性设置下不应改变数值（未验证）。

=== 问题 (2)：训练中评测时显存里还留着哪些张量 ===

依据：config 为 28 层、隐藏 2,048、中间层 6,144、16 个 Q 头、8 个 KV 头、head_dim 128、tie_word_embeddings=true、use_cache=true。参数 1,720,574,976 个，FP32 为 6,882,299,904 B = 6.41 GiB（即 6.88 GB）。

**各方法常驻显存（评测期间）：**

| 方法 | 仍在显存中 | 已释放 | 常驻合计 |
|---|---|---|---|
| F | 参数 6.41 GiB；AdamW exp_avg + exp_avg_sq 12.82 GiB（step 在 CPU） | 梯度 6.41 GiB（修改前会留在显存）；上一步 bf16 logits，约 8×16×151,936×2 B ≈ 39 MB（预检实测每条陈述句约 16 token：2,529 / 20 步 / 8 条） | ≈ 19.2 GiB |
| L | 冻结底座 6.41 GiB；LoRA r=32（7 个投影 × 28 层 = 34,865,152 参数）0.13 GiB；AdamW 0.26 GiB | LoRA 梯度 0.13 GiB | ≈ 6.8 GiB |
| A | 参数 6.41 + AdamW 12.82 + 冻结底座副本 6.41 GiB（make_base_copy 在同一设备上 deepcopy，train.py:267-274、538） | 梯度 6.41 GiB；lb、lt 各约 4×128×151,936×2 B ≈ 0.15 GiB（每篇 128 token：10,240 / 20 步 / 4 篇）；kl | ≈ 25.6 GiB |

ids/mask 等只有 KB 级。另有约 0.55 GiB 非 PyTorch 显存：OOM 时进程共用 67.75 GiB，减去 PyTorch 保留的 67.20 GiB。

**评测本身加在常驻之上（三种方法相同），D2 最大：**
- D2 最长一批 32×781：forward 到 lm_head 时同时有
  - FP32 logits 14.15 GiB；
  - KV cache 5.34 GiB（use_cache 取 config 默认，见 modeling_qwen3.py:375-376；计算为 28×2×32×8×781×128×4 B）；
  - 最后的 hidden 0.19 GiB。
  - 合计 ≈ 19.7 GiB。
- D1 16×256：logits 加 log_softmax ≈ 4.6 GiB。
- QA 64×T：约 T×74 MiB。

**估计 allocated 峰值（未验证）：**
- F ≈ 39 GiB，L ≈ 26.5 GiB，A ≈ 45.5 GiB。
- V1-I34 的界限是 0.80 × 79.25 = 63.4 GiB，比较的是 reserved。D2 各批长度不同而批间不清缓存，reserved 会比 allocated 高；余量最小的是 A。
- 对照：修改前 P+（F 代码路径）Gate D 峰值 61.49 GiB ≈ 25.63（含梯度）+ 35.8（旧评测峰值），与下面问题 (3) 的分解一致。

=== 问题 (3)：D2 一批的瞬时显存需求少了多少（批大小 32，最长 781，FP32）===

**修改前（HEAD 版 evaluate.py:118），约 35.8 GiB：**
- logits 15,188,738,048 B（14.15 GiB）＋整批 log_softmax 输出 14.15 GiB；
- 另外上一批的 logp 在本批计算时仍被变量 logp 引用，约 7.5 GiB（推断）。
- 推断依据：n_dev 峰值 45,323,251,712 − N 参数 6,882,299,904 − 2×15,188,738,048 = 8,063,475,712 B ≈ 7.51 GiB；OOM 时“已分配 47.34 GiB”≈ 25.63 + 14.15 + 7.5，两者吻合。

**修改后：**
- lm_head 时 ≈ 19.7 GiB（logits 14.15 + KV 5.34 + hidden 0.19）；
- 取行时 14.15 + 0.018 GiB（z 为 19,447,808 B）；
- log_softmax 时 0.036 GiB；
- 上一批的张量不再保留（evaluate.py:148、152）。

**减少量：**
- 3c 本身：log_softmax 时刻少 15,169,290,240 B ≈ 14.13 GiB。
- 3b：去掉上一批的残留，本数据顺序下约 7.5 GiB，最坏 14.15 GiB。
- D2 峰值：约 35.8 → 19.7 GiB，少约 16 GiB（未验证）。
- 新的峰值点是 forward 的 lm_head：整批 logits 仍是一次 14.15 GiB 的单块分配，KV cache 5.34 GiB 本轮未处理。

=== 另核 (a)–(e) ===

**(a) 成立。CPU 已验证，GPU 未验证。**
- 各部分批大小由 part_batch_sizes 给出（evaluate.py:402-406、486-508），等于修改前的字面值：QA/CB/S 映射 64，D1 16，D2 32，EM 32。
- sequence_logprobs 只加了 del（evaluate.py:128）；test_evaluate.py:204-215 逐位比较。
- next_token_logprobs 先取每个样本最后位置的行，再 log_softmax（evaluate.py:144-152）。test_evaluate.py:180-201 比较：两个种子，批大小 1/2/3/4/全部，含填充，另比较整行词表的抽样 id，用 == 与 torch.equal。
- greedy_generate 只加了 del（evaluate.py:334）。
- 训练的更新、随机流、数据顺序：见问题 (1)。

**(b) train_run 部分是同一条代码路径，判定与停止符合裁决。**
- 同一分支 train.py:596-624，dose_index 为 None。
- 评测调用相同：probe 调 Run.evaluate(model)（pipeline.py:559），与正式 F/L/A 的 `self.evaluate(m, with_s_mapping=False)`（pipeline.py:464）等价。
- 回调的差别：正式剂量点在评测后还算 Acq 并按 6.7 保存（train.py:316-330），预检不做。保存和 state_sha256 都逐张量拷到 CPU（train.py:246、373-378），显存增量可忽略（未验证）。
- 判定：两个窗口的 reserved 取较大者，用 Fraction 精确比较（compute.py:227-237）。
- 停止：preflight_record（含 stopped，code None，BLOCKED）先提交，再抛 ProtocolStop(None,"BLOCKED")（pipeline.py:653-660）；run_formal 写实验记录，step=2（pipeline.py:1101-1104）；之后不训练。测试 test_run_v1.py 覆盖 80 与 81 两例。
- 三次评测的时间在 G 中；ST11 公式未改（compute.py:170-182）。
- 可接受：内存检查排在 ST11 之后，两者同时成立时报 ST11（有停止码）。

**(c) 分批方式与评测一致；位置与打印符合裁决（例外见 MINOR 6）。**
- 序列与顺序一致：
  - qa 的展平顺序同 _scored_rows（evaluate.py:415-419 对 174-175、215）；
  - d1 同 general_nll（420-421 对 358）；
  - d2 同 score_d2（422-424 对 266）。
- _chunks 由 _batches 和计数共用（97-112）。DEV 与 TEST 评测都用默认 BATCH_SIZE（pipeline.py:441、1421）。test_evaluate.py:218-249 用 forward pre-hook 记录真实送入模型的形状，比对计数。
- 位置：读 TEST 行（pipeline.py:1388）之后，读已提交记录（1390-1394）、CPU 加载 N（1396）、GPU 时钟（1408）、写标记（1414）之前。
- 只打印计数（1342-1343、1346-1349）。

**(d) 没有新的 TEST 路径。**
- TEST 文件的读取位置与修改前相同，在 refuse_if_test_evaluated（1382）、authorize（1383）、ST12（1384）、ST8（1385）之后。
- 前置核对不开文件、不加载模型、不评测；smoke 走不到这里（1378-1379）。
- DEV 与 TEST 由 PART_FILES 分开（evaluate.py:397-398）。
- 已评过的情况在前面就拒绝；ST10 在 begin（1414）判定。
- 不读 aborted/：
  - termination 只看 results/ 与 audit/（termination.py:66、117、162）；
  - pipeline 的两处 rglob 只看 <work>（pipeline.py:337、1606）；
  - formal 的连续性检查只看 HEAD:results/step1_record.json（pipeline.py:1055）。
- preflight 新增字段不触发 result_record 的必需字段检查（record.py:66-75 只查缺失）。

**(e) RUNBOOK 与 V1-I34、V1-I35 的文字和代码一致，例外是 MINOR 1、3。**
- RUNBOOK:253 的 +0.10 h 核算无误：7.595 + 0.102 ≈ 7.70 h。
- pending() 为空。

=== 问题清单 ===

MINOR | train.py:604-605、459-467；RUNBOOK:255 | 协议 6.3（协议:160）写明评测“不改变参数、梯度、优化器状态与任何随机流”，现在剂量点在评测前把梯度置为 None。这是裁决 3b 明文允许的（“例如已不需要的梯度”），对训练逐位无影响；但 RUNBOOK 复述 6.3 时漏了“梯度”，也没写出协议原文与裁决的关系。（类别：协议一致性的文字；非实质，训练逐位不变） | `release_gradients(params, device)`；RUNBOOK“评测不改变参数、优化器状态与随机流” | 在 RUNBOOK 和报告中写明：6.3 的“梯度”按裁决 3b 处理，依据是 train.py:583 先于 584；不改代码。

MINOR | evaluate.py:144（及 123） | 打分的 forward 没有传 use_cache=False，transformers 会建 DynamicCache（modeling_qwen3.py:375-376，generic.py:1021-1037，config use_cache=true）。D2 的 32×781 批中 5.34 GiB KV cache 与 14.15 GiB logits 同时存在，是修改后 D2 峰值的一部分。（类别：显存余量；非实质；未验证） | `logits = model(input_ids=x, attention_mask=m).logits` | 本轮不改：裁决未要求，预检的 0.80 实测会覆盖。登记为重跑显存余量的已知项；以后如果要改，须像 3d 一样做逐位比较。

MINOR | RUNBOOK:255 | “修改后 D2 一批只需模型输出的 logits(最长一批约 14.15 GiB)与每样本一行的 log_softmax”是低估：漏了 forward 期间的 KV cache 5.34 GiB 和 hidden，应约 19.7 GiB。（类别：文档；非实质） | 引文如左 | 改正数字或删去“只需”。

MINOR | pipeline.py:556-563、591-608 | 若训练中评测真的 OOM（例如 A 比 F 多一份 6.41 GiB 的底座副本），OutOfMemoryError 会作为崩溃抛出：preflight_record 不写，实验记录为 NOT_TESTED、stop.code/status 都是 None（pipeline.py:1105-1110），而不是裁决规定的 BLOCKED 记录。另外 F 已超界时仍继续跑 L、A。（类别：停止的记录方式；两条路径都在第 2 步、任何正式训练之前停下，非实质） | probe 和 step2 的循环里没有 OOM 处理 | 登记。可选：probe 捕获 OOM 记为 over，或遇到第一个 over 即停。

MINOR | compute.py:227 | 在 CUDA 上若某个窗口缺失，measured 为 False，就静默不判定。正式路径上走不到：没有调用 probe 时 pipeline.py:604 会先抛 IndexError。（非实质） | `measured = total is not None and all(...)` | 可在 total 非 None 而 measured 为 False 时抛 ImplementationFail。

MINOR | evaluate.py:258、419、424；pipeline.py:1341、1481 | 前置核对在写标记之前对 TEST 行做与评测相同的分词检查。若某道 TEST D2 题未通过 d2_context 的边界检查，Halted 的消息含 prompt[:60]（TEST 文字），会随崩溃回溯打印；QA 的 _sliced 失败时，消息由 run_test_evaluate:1481 写入日志。这与裁决 5“只打印计数”不符。实际上走不到：上下文都以固定的 “</think>\n\nThe answer is” 结尾，DEV 已经通过同样的检查。（类别：TEST 隔离的边缘情况；在防范对象范围外） | `raise Halted("... %r" % (..., prompt[:60]))` | 登记。可选：在前置核对中捕获这两类异常，只报告部分名称和计数。

MINOR | pipeline.py:1389 对 1408、1414 | 前置核对（无停止码、不写记录）排在 ST7 事前判断、ST9、ST10（带停止码、写第 10–12 步记录）之前；两者同时成立时只留下没有记录的 BLOCKED。这与既有的 checkpoint 核对是同一模式。（在防范对象范围外） | 调用顺序如左 | 登记。

MINOR | RUNBOOK:17 | 重跑的 ST7/ST11 只计重跑自己的 gpu_clock.json，ST9 以重跑第一次加载时的设备名为准。这由裁决第 6 项“新的 <work>”推出，代码（读 <work> 下的 gpu_clock.json 与 device_ledger.json）与之一致，但裁决原文没写，也没登记为解释。这个读法对 ST11 是决定性的：若计入作废运行的 2,270 秒，E ≈ 7.70 + 0.63 = 8.33 h > 7.875 h。（类别：涉及门槛 ST7/ST11 的读法；无代码缺陷） | “ST7 读重跑的 gpu_clock.json(作废运行的 2,270 秒记在 …README.md)” | 在报告中请 Review Gate 明确确认；不改代码。

MINOR | train.py:466-467、612-613 | 与 evaluate.release_device_cache（evaluate.py:90-94）重复的 empty_cache 写法；train 因循环导入不能 import evaluate。（可读性；非实质） | `if torch.device(device).type == "cuda": torch.cuda.empty_cache()` 出现两处 | 可移到 compute 共用。

MINOR | test_evaluate.py:180-201 | 3d 的逐位相等只在 CPU 上验证，这是裁决的要求。GPU 上相等依赖两点：log_softmax 末维 kernel 对每行独立；行跨度 607,744 B 是 16 的倍数，新旧两种布局的对齐相同。（类别：指标数值的附加核对；非阻断；未验证） | — | 若重跑设备与作废运行同为 NVIDIA A100 80GB PCIe，可把重跑 n_dev_record.json 的 D2 字母分数与 aborted/n_dev_record.json 逐位对照，只作报告。

=== 重跑时仍可能出问题的地方（观察，不是缺陷）===

- **D2 的 lm_head：** 仍需一次分配 14.15 GiB 的整批 logits，再加 5.34 GiB KV cache。A 的估计峰值约 45.5 GiB allocated，reserved 更高，余量最小。预检会实测。
- **TEST：** 允许到 DEV 的 1.5 倍。D2 TEST 的 logits 最多约 21.2 GiB，KV 约 8 GiB；常驻的 N 加被评模型约 12.8 GiB；合计约 42 GiB（未验证）。
- **非显存：ST11 余量只有约 0.17 h。** E 对 t_ev 的灵敏度约为每秒 0.048 h：公式中约 170 个 t_ev，加 G 里的 3 次预检评测。t_ev 增加约 3.5 秒（约 3%）就会触发 ST11。

结论：PASS
