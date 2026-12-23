# data-auditor, METRIX-E1-V1 implementation stage D patch, work commit, round 1; staged tree fcd54380d458c996694a2fe3fc44205e7bb73230
# final report extracted unchanged by metrix/e1-pilot/reports/round6/review_extract.py from data-auditor_round1_transcript.jsonl
---
# data-auditor 审查结论：阶段 D 补丁工作提交，第 1 轮（暂存树 fcd54380d458c996694a2fe3fc44205e7bb73230）

审查前先读了仓库中的 `.claude/agents/data-auditor.md`。它与已加载定义的 tools 行相同（`Read, Grep, Glob, Write, Bash`），本轮按仓库文件执行：脚本写在 `metrix/e1-v1/audit/`，泄漏检查按 L1–L8。

- **运行环境**：主机 `vm`，Claude Code 云端容器，只有 CPU。Python 3.13.18，torch 2.11.0+cu130（CUDA 不可用），transformers 5.22.2，位于 `scratchpad/venv`。
- **未做的事**：没有加载真实权重，只用了我自建的随机初始化 Qwen3 小模型（2 层，宽 64，vocab 151936）。没有生成、读取或统计任何 TEST；第 3 项中的 "TEST" 行都是内存中的 DEV 行副本。
- **审查对象**：HEAD 为 fc5d0501；`git write-tree` 在运行前后都是 fcd54380；工作区与暂存区相同。
- **执行入口**：`bash metrix/e1-v1/audit/id_run_all.sh <venv python> <smoke_d> <scratch/id_run> <inputs>`。
  - 顺序：先做读 `--work` 与 `aborted/` 的检查，再克隆，克隆之后只读克隆。
  - 运行记录与各脚本的 sha256 在 `metrix/e1-v1/audit/stdout/impl_d/id_run_log.txt`。
  - 每个脚本的完整 stdout 在 `metrix/e1-v1/audit/stdout/impl_d/id_*.txt`。
- **Executor 代码的用法**：只作为被测对象运行，预期都由我独立算出。旧文件 `termination_check_c2r2.py` 未改动（sha256 b983dd56…）。

## 第 1 项：终止前核对的演练（协议第 14 节第 (1)(2) 项）
- **命令**：
  - `git clone --branch metrix-e1-v1-protocol-v1 …/smoke_d/smoke_remote/leotree2020/OpenMythos.git metrix/e1-v1/audit/tmp_drill_clone_d`
  - 克隆的 HEAD 为 cfc53a36，共 34 个提交；它等于已提交 bundle 的全部 head，bundle 的 sha256 为 e6794fe2…，与声明一致。
  - 克隆中的 `smoke_report.json` 与 `reports/impl/d/smoke/` 下的同名文件逐字节相同（b29396e6…）。见 `id_0_object.txt`，RESULT: PASS。
  - 然后运行 `python -I -B audit/termination_check_d.py <clone>`。
- **脚本来源**：由 `termination_check_c2r2.py` 复制为新文件。原有检查不变，新增了 V1-I34 的检查。
- **预期的来源**：只用冻结协议、四个 JSON 与入库的逐单位值独立重算。
- **原始输出**（`id_termination_check.txt`）：
  - `compared 27395 items, 0 mismatches; reported_values list (protocol 14 (1)): 3400 present, 0 missing`，`TERMINATION CHECK: PASS`。
  - 在另一个进程中重跑一次，stdout 逐字节相同。
- **三个数**：
  - 比对项数 **27,395**（阶段 C 第 2 轮为 27,375，多出的 20 项是新增检查）。
  - 不一致数 **0**。
  - 清单缺项数 **0**（92 个（文件，字段）对，3,400 个存在项）。
  - 没有不一致或缺项可以逐条列出。
- **TEST 的 D2**：4 行，每行都由 4 个字母分数与 answer_index 重算，需要用 flag 代替的行为 0。DEV 的 D2：428 行，同样全部重算，flag 行为 0。
- **新增的 preflight 检查**（类别 `preflight:V1-I34`，20 项，0 不一致）：
  - F、L、A 的 `in_training_evaluation` 都是 steps 为 null、evaluation 为 null、after_step 为 20；seconds 分别为 2.65、2.60、2.61 秒，都为正。
  - `memory_check` 等于 {total_memory: null, fraction: "4/5", measured: false, bound_bytes: null, methods: {}, over: []}，且只有这些键。
  - preflight 记录中没有 `stopped`。
- **检查本身的灵敏度**（`id_8_mutation.txt`）：埋入的改动全部被报出，包括 measured 改为 true、over 改为 ["A"]、after_step 改为 19、加入 stopped、删除字段，以及 TEST D2 的 answer_index 被改。
- **额外的一致性检查**：10,195 项，其中 42 项不同，与以前各轮相同（wall_seconds 的副本，已登记为 MINOR）。
- **与 Executor 是否一致**：一致。Executor 在 smoke 中的终止前自检结果为 PASS：problems 为空，not_produced 为空，pending 只剩 data-auditor 自己的文件。
- **结论文件**：`metrix/e1-v1/audit/termination_check_drill_d.md`。

## 第 2 项：第 3c、3d 项的独立核对（`id_2_d2_bitwise.txt`）
- **我的预期**：用我自己的分词路径（tokenizers + jinja2 渲染 chat template）构造上下文。每个上下文单独前向，不填充、不加 mask，在最后一个位置做 float32 log_softmax，取 362、425、356、422 四个 id。
- **上下文的核对**：Executor 的 `d2_context` 与我的上下文在 800/800 个 DEV 项上相同。
- **比较设置**：
  - NEW 是暂存树的 `next_token_logprobs`；OLD 是 `git show HEAD:` 中的实现。
  - 模型取种子 11、12，注意力实现取 eager 与 sdpa。
  - 集合 A：24 个上下文，含 2 个人造的截短前缀，批大小 1、2、5、7、24。
  - 集合 B：最长的 3 个与最短的 1 个上下文，长度 604、765、781、51，批大小 1、2、4。
  - 另外比较了每行 157 个 id（每隔 997 取一个，加上 4 个字母）。
- **原始输出**：`NEW vs OLD: 17184 values compared, 17184 bitwise equal`；`RESULT item 2: 40 checks, 0 failures`。
- **新与旧**：逐位全等，Python float 相等，且 `torch.equal` 为真。与裁决第 3d 项的预期一致，也与 Executor 的测试结论一致。
- **与我的不填充单独计算之差（只报告）**：
  - eager：全部为 0。
  - sdpa 且含填充的批：最大差 9.537e-07，新、旧两个实现的差相同。
- **补充**（`id_2b_seq_em.txt`）：`sequence_logprobs`（D1、QA，批大小 1、3、7 与 1、6、20）以及 `greedy_generate`（EM）的新旧实现逐位相同。18 项检查，0 失败；符合裁决第 3e 与 3b 项。

## 第 3 项：第 5 项（V1-I35）的独立核对（`id_3_testload.txt`）
- **我的预期**：从 DEV 副本按评测顺序展开 QA（每题 4 个候选）、D1（窗口 ids）、D2（上下文），取批大小 64、16、32 下最大一批的“批大小 × 最长序列”。
  - DEV 原始输出：QA 2432（64 × 38），D1 4096（16 × 256），D2 24992（32 × 781）。
- **Executor 的数值**：`part_sequences` 与我的序列逐个相同；`batch_token_load` 的值相同。
- **实际送入模型的输入**：用 forward pre-hook 记录 `evaluate_model` 送入模型的行。按 mask 去掉填充后，它们与我的序列逐个相同，分批为连续切片。源码中所有 `evaluate_model` 调用都使用默认批大小 64。
- **TEST = DEV 副本**：Executor 得到 {qa: (2432, 2432, False), d1: (4096, 4096, False), d2: (24992, 24992, False)}，与我的预期相同。
- **边界情形**：D2 取 16 个 DEV 项，把第一个题面加长到上下文正好 2343 个 token。
  - TEST 值 37488，恰为 1.5 × DEV：不 over。
  - 加长到 2344 个 token，TEST 值 37504：over。
  - 另构造了 QA 超限、D1 超限、TEST 比 DEV 小三种情形。
  - 以上每种情形下，Executor 的 (dev, test, over) 都与我的 Fraction 精确判定相同。
- **`test_load_precheck` 的输出只含计数**：
  - 未超限时只有一行计数格式的日志。
  - 超限时抛出 `ProtocolStop(None, BLOCKED)`，消息为 `…the largest TEST batch of d2 is above 3/2 x DEV's (d2 DEV 24992, TEST 38288)…`。
  - 日志与异常消息中都没有 TEST 副本里埋入的 sentinel 字符串。
- **位置（AST）**：行号依次为 authorize 1383、D.verify（ST12）1384、读 TEST 1388、test_load_precheck 1389、cpu_base_model 1396、before_run（GPU 时钟）1409、base_model 1409、begin_test_evaluation（标记）1414、评测 1421。
  - test_load_precheck 是顶层的无条件语句，源码中只有这一处调用。
  - 不带停止码的停止发生在标记之前时，`run_test_evaluate` 返回 (False, status)，不调用 final_record。
  - `test_evaluate` 相对 HEAD 唯一的语句改动是新增的这一行；读 TEST 的语句与 HEAD 相同。
- **结果**：30 项检查，0 失败，与 Executor 一致。

## 第 4 项：第 4 项（V1-I34）的核对
- **(a) 代码路径**（`id_4_memory.txt`）：
  - 静态检查：`train_run` 只在 train.py 第 609 行一处调用 `on_dose_point`，外层条件为 `if k in points and s == last_of_pass[k]` 与 `if on_dose_point is not None`。
  - 该块依次执行：保存随机状态，置空上一步的张量，`release_gradients`，`_versions`，`model.eval()`，`with torch.no_grad()`，`model.train()`，`empty_cache`，随机流核对，版本号核对。块内没有任何按模式的分支。
  - 预检先把 plan 截到 20 步，再设 `points={plan[-1][1]: None}`，`last_of_pass` 由截短后的 plan 求出。因此正式预检中第 1 遍超过 20 步时，评测也发生在第 20 步之后。
  - `preflight_probe` 调用 `r.evaluate(event['model'])`；正式剂量点对 F、L、A 调用 `self.evaluate(m, with_s_mapping=False)`，两者是同一个 `Run.evaluate`。
  - 动态检查：用 Executor 的 `train_run` 加我的小模型运行。三种方法的预检各调用 1 次，都在第 20 步之后，dose_index 为 None；三种方法的冒烟 smoke 运行在各剂量点共调用 10 次。33 次调用都来自 train.py 第 609 行，调用时都是 eval 模式、no_grad，梯度都为 None。
  - F、L、A 各自比较了三种运行：带“真实 DEV 评测”回调、无回调、HEAD 的旧 `train_run`。三者的全部日志项与最终可训练参数（我自算的 sha256）都相同。这说明训练的更新、随机流、数据顺序没有改变（裁决第 3a 项）。
- **(b) 冒烟记录**（`id_4b_preflight_record.txt`）：
  - F、L、A 的 after_step 都等于 20，等于运行的步数；seconds 为正；steps 与 evaluation 为 null。
  - `memory_check.measured` 为 false，over 为 []，没有 `stopped`。
  - 第 2–20 步每步的秒数都小于评测的秒数，说明评测没有被计入步时。
  - 冒烟日志中有一行 `… not measured on cpu`。
  - 18 项检查，0 失败。
- **(c) 判定逻辑**：与 `compute.preflight_memory_check` 在 10 组人造输入上逐项比较，全部一致。输入包括：
  - 总显存 100 时，A 的 reserved 取 80（恰为 0.80，不 over）与 81（over）。
  - 总显存 80 GiB 时，取界限本身与界限 + 1。
  - 总显存 79.25 GiB 时界限不是整数，取 floor 与 ceil。
  - 由 steps 窗口或 evaluation 窗口触发、多个方法同时 over、以作废运行的数字作为窗口、CPU 上没有总显存、有总显存但缺一个窗口。
- **结果**：(a)(c) 共 35 项检查，0 失败，与 Executor 一致。

## 第 5 项：移动与 aborted/（`id_5_aborted.txt`，在克隆之前运行）
- **sha256 比较**：592684214ce89742a6b7c66a0992ca4643ea8033 的 `results/` 下有 28 个文件。它们与 HEAD 及审查树中 `aborted/run_20261202T062544Z/` 下的对应文件 sha256 与字节数 **28/28 相等**。aborted 目录下只有这 28 个文件加 README.md。
- **移动提交**：相对父提交 731195d5，只有 28 个 R100 重命名与 1 个新增的 README.md；`results/` 的 tree 在 59268421 与 731195d5 之间没有变化。
- **README 的表**：28 行逐行与我的计算相等。README 中的其他数字也与文件一致：GPU 区间之差 2269.975 秒，即 2,270 秒；OOM 的各项数字；实验记录为 NOT_TESTED、stop code null、step 6；8033fef3 是证据提交的祖先。
- **没有 results/**：HEAD、审查树、索引、工作区（含未跟踪与被忽略的文件）中都没有 `metrix/e1-v1/results/` 下的文件。
- **没有代码读 aborted/**：在 src 与 run_v1.py 中，"aborted" 只出现在 2 个 docstring 中，代码中为 0。全部 8 处目录遍历的基路径都是 approvals、模型目录、数据目录或 `<work>/test`、`<work>`、results 下的路径，没有一处遍历仓库根目录或 e1-v1 根目录。
- **结果**：75 项检查，0 失败，与 Executor 一致。
- **补充**（`id_5b_runbook_numbers.txt`）：RUNBOOK 写的预计多用 GPU 时间与作废运行的数值一致。t_ev 为 122.6 秒，三次评测约 368 秒，E 从 7.595 小时变为 7.697 小时，距界限 7.875 小时的余量为 0.178 小时。

## 第 6 项：数据
- **结果**：九个非 TEST 文件的规范化 SHA-256 **9/9** 等于 PROTOCOL_FROZEN 与 DATA_MANIFEST 的参考值。三个内容哈希也相等（`id_1_precheck.txt`，29 项检查，0 失配）。
- **与克隆的比对**：克隆中 `step1_record` 的哈希与我的值、冻结值、manifest 共 48 项比对，0 失配（`id_6_data.txt`；脚本 `ic_w2r2_4_data.py` 原样复用）。
- **与 Executor 是否一致**：一致。

## 第 7 项：TEST 隔离（`id_1_precheck.txt` (a)，`id_7_testiso.txt`）
- **`--work` 中的文件**：共 684 个，名字为 test_qa.jsonl、general_test.jsonl 或 d2_test.jsonl 的为 0。
- **冒烟日志**：
  - 冒烟自己的 find 计数为 0。
  - 冒烟前后 results/ 都为空。
  - 唯一出现 TEST 文件名的是那条 find 命令。
  - 其他含 "TEST" 的行只是文件头、git log 主题、NOT_TESTED 状态、"不生成 TEST" 的停止说明、合成 TEST 阶段，以及第 9 步的 "0 TEST checkpoints"。
- **smoke_report 的拒绝**：
  - test_generator 在 `generate_test` 调用的 `TG.code_commit` 处被拒绝，输出目录没有创建。
  - test-evaluate 命令也在 `TG.code_commit` 处被拒绝，日志为 "refused before it began (nothing evaluated)"。这一步在 authorize、读 TEST 与 test_load_precheck 之前（statement #1 < #4 < #9 < #10）。
  - 进程内的两个拒绝分别是 Gate 0 记录未提交、只在正式模式评测。
  - `test_files_under_work` 为空。
  - 合成的 TEST details 中没有文本、ids 或题面字段。
- **本轮改动没有开出新的 TEST 路径**：
  - testgate、test_data、damage_data、leakage、data、termination、record 都没有改动。
  - 新增或修改的函数中，提到 TEST 的只有 part_sequences、test_load_check、evaluate_model（其 TEST 分支与 HEAD 相同）、test_load_precheck、test_evaluate。这些函数都只在 `test_evaluate` 中的 `TG.authorize`（已推送的选择冻结记录与批准）之后才被调用。
  - 预检与显存相关的新函数都不涉及 TEST，也不读文件。
- **结果**：22 项检查，0 违反，与 Executor 一致。

## 登记的 MINOR 条目（不需修复，都在防范对象之外或实际到不了）
1. `compute.preflight_memory_check`：给了总显存但缺一个窗口时，返回 measured=False，什么也不停止。在 A100 上到不了这种情况：CUDA 上 `memory_peaks` 总是返回 dict，而 step2 读 `res.dose_points[0]`，如果 probe 没有被调用会直接抛 IndexError。可以考虑在 CUDA 上把 measured=False 当作失败处理。
2. `test_load_precheck` 经 `d2_context` 可能抛出 `Halted`，其消息带有 TEST 题面的前 60 个字符，在标记之前以回溯打印，与 V1-I35 “只打印计数”不符。实际到不了：最后一个特殊 token 之后的文本对每一项都相同，字母边界的检查对每项都必然通过（DEV 800/800）。
3. 3c 的逐位相等只在 CPU 上验证（eager 与 sdpa 都验证了），裁决第 3d 项只要求 CPU。A100 上的 CUDA log_softmax 是否同样逐位相等，这里无法验证。

## 供参考的观察（不是缺陷）
- **作废运行中失败的那次分配**：DEV 的 D2 最大批为 32 × 781 = 24,992 个位置，float32 logits 为 24,992 × 151,936 × 4 B = 14.146 GiB，正好是崩溃时请求的 14.15 GiB。所以失败的是这批整段 log_softmax 的副本。
- **新实现的剩余峰值**：新实现对这一批仍会生成一份完整的 logits（14.15 GiB），只是去掉了第二份。TEST 允许达到 1.5 倍，即最多约 21.2 GiB 的 logits。预检的训练中评测覆盖了这个 DEV 最大批，所以 0.80 的界限会把它量进去。
- **重跑时的 ST11 余量**：按作废运行的实测值，余量只有 0.178 小时（约 10.7 分钟）。

## 运行后的 `git status --short`（原样）
```
M  metrix/e1-v1/RUNBOOK_A100_V1.md
M  metrix/e1-v1/reports/impl/PROVENANCE.md
A  metrix/e1-v1/reports/impl/d/provenance_check.py
A  metrix/e1-v1/reports/impl/d/provenance_check.txt
A  metrix/e1-v1/reports/impl/d/provenance_diffs.txt
A  metrix/e1-v1/reports/impl/d/smoke/smoke_repo.bundle
A  metrix/e1-v1/reports/impl/d/smoke/smoke_report.json
A  metrix/e1-v1/reports/impl/d/t0_step0.txt
A  metrix/e1-v1/reports/impl/d/t1_pytest.txt
A  metrix/e1-v1/reports/impl/d/t2_smoke.txt
M  metrix/e1-v1/src/metrix_e1v1/compute.py
M  metrix/e1-v1/src/metrix_e1v1/evaluate.py
M  metrix/e1-v1/src/metrix_e1v1/interpretations.py
M  metrix/e1-v1/src/metrix_e1v1/mode.py
M  metrix/e1-v1/src/metrix_e1v1/pipeline.py
M  metrix/e1-v1/src/metrix_e1v1/train.py
M  metrix/e1-v1/tests/test_damage_data.py
M  metrix/e1-v1/tests/test_evaluate.py
M  metrix/e1-v1/tests/test_run_v1.py
M  metrix/e1-v1/tests/test_step11.py
M  metrix/e1-v1/tests/test_train.py
?? metrix/e1-v1/audit/id_0_object.py
?? metrix/e1-v1/audit/id_1_precheck.py
?? metrix/e1-v1/audit/id_2_d2_bitwise.py
?? metrix/e1-v1/audit/id_2b_seq_em.py
?? metrix/e1-v1/audit/id_3_testload.py
?? metrix/e1-v1/audit/id_4_memory.py
?? metrix/e1-v1/audit/id_4b_preflight_record.py
?? metrix/e1-v1/audit/id_5_aborted.py
?? metrix/e1-v1/audit/id_5b_runbook_numbers.py
?? metrix/e1-v1/audit/id_7_testiso.py
?? metrix/e1-v1/audit/id_8_mutation.py
?? metrix/e1-v1/audit/id_lib.py
?? metrix/e1-v1/audit/id_run_all.sh
?? metrix/e1-v1/audit/stdout/impl_d/
?? metrix/e1-v1/audit/termination_check_d.py
?? metrix/e1-v1/audit/termination_check_drill_d.md
?? metrix/e1-v1/audit/tmp_drill_clone_d/
?? metrix/e1-v1/reviews/tree-fcd54380d458c996694a2fe3fc44205e7bb73230/
```
- 暂存部分就是审查对象，运行后 `git write-tree` 仍为 fcd54380。
- `reviews/tree-fcd54380…/` 在我开始之前就已存在（Executor 的文件）。
- 其余未跟踪路径都在 `metrix/e1-v1/audit/` 下。`tmp_drill_clone_d/` 是临时克隆，由 Executor 移出仓库，不提交。
- `find -newer` 确认 audit/ 以外没有被新建或修改的文件。

结论：PASS
