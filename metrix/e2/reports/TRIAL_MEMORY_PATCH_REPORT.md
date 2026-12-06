# TRIAL MEMORY PATCH REPORT · METRIX-E2

| 项 | 值 |
|---|---|
| 指令 | Owner 消息「试跑显存补丁」(Owner 2026-12-07 JST 批准;原文 `tasks/E2_TRIAL_MEMORY_PATCH_OWNER_MESSAGE.md`,证据提交 `8455bae`) |
| 状态 | **IMPLEMENTATION_READY**(停点 2);停下,等待 Review Gate 与 Owner |
| 分支 | `metrix-e2`;只做普通推送,没有 force push,没有推送标签,没有 PR |
| 起点 | 开始时 `metrix-e2` 的最新提交为 `bf645ea`(要求「bf645ea 开头」,相符) |
| 冻结提交 | `5d9cd85cc5c48da42571060f4b583b65f3584b1f`;五个冻结文件与 `PROTOCOL_FROZEN` 没有改动(第 10 节) |
| 运行环境 | Claude Code 云端容器(主机名 `vm`,只用 CPU,4 个 CPU,CPython 3.13.18);`$S` = `/tmp/claude-0/s/604568106465/scratchpad`(仓库之外的会话临时目录),`$S/venv` 按 `metrix/e1-v1b/requirements.lock` |
| 本任务没有做的事 | 没有下载或加载模型权重;没有训练真实模型(冒烟与比较只用 `models.smoke_config` 的随机初始化同构小模型);没有生成或读取任何 TEST(冒烟的 TEST 阶段是合成的;MMLU 的 test parquet 不在本机,E2-I13);没有使用 GPU |
| 改动范围 | 只改 `metrix/e2/` 下的文件;没有改协议、四个 JSON、`PROTOCOL_FROZEN`、已入库的 `gpu_trial/`、`approvals/`、`results/command_output/`、`metrix/e1-pilot/`、`metrix/e1-v1/`、`metrix/e1-v1b/`、`metrix/sandbox/` 与两个 agent 定义(第 10 节) |
| 本报告 | 报告提交,不送审查(`metrix/CLAUDE.md` 第 11 节 c 款) |

路径约定:下文路径相对于 `metrix/e2/`(另注明者除外)。「a35dff1」指工作提交 `a35dff127e331082aecaf957008715ab0a61f3e9`;试跑所用代码 `a102bd4` 的 `src/`、`run_e2.py`、`tests/` 与它相同(`git diff --stat a35dff1 a102bd4 -- metrix/e2/src metrix/e2/run_e2.py metrix/e2/tests` 为空)。

## 1. 提交

| # | 提交 | 内容 | 审查 | 推送记录 |
|---|---|---|---|---|
| 1 | `8455baea39ad25fd18aa6694de034770941da672` | 证据提交:Owner 消息原文与收到时间(`tasks/E2_TRIAL_MEMORY_PATCH_OWNER_MESSAGE.md`) | 不审查(记录) | 远端分支包含它(`reports/pushes/trialmem_final_checks.txt` 的 `git log`) |
| 2 | `a6cac7307d1147d37544e90de76796ad8aea61f8` | **工作提交**,内容为审查过的暂存树 `33f2fb4699b39115e15fea97589f1394bff79929` 加审查记录(`reviews/tree-33f2fb4699b3/`)与 data-auditor 的脚本和输出(`audit/da_trialmem_r1_*`)。暂存树包括:B 的代码(`src/metrix_e2/` 的 `evaluate.py`、`rag.py`、`compute.py`、`pipeline.py`、`train.py`);C 1 的测试(`tests/test_trial_memory.py`);`reports/impl/make_submission_note.py`(加一行 NEW_NOTES);`SUBMISSION_NOTE.md`;A 与 C 的运行证据(`reports/trial_memory/`) | code-reviewer、data-auditor 各 1 轮(第 8 节) | `reports/pushes/trialmem_wc_push.txt` |
| 3 | `6d0569d02ca75362bb524ce7ea4bd34b4e6ccb6d` | 文档提交:<br>- `RUNBOOK_A100_E2.md` 同步(第 9 节;`reports/trial_memory/docs_runbook.txt`);<br>- `SUBMISSION_NOTE.md` 重新生成(`docs_submission_note.txt`);<br>- 已提交代码上的 `pending()` 与 TEST 两条命令(`committed_test_refusal.txt`);<br>- 工作提交的推送记录 | 不审查 | `reports/pushes/trialmem_docs_push.txt` |
| 4 | 本提交 | 报告提交:<br>- 本报告;<br>- `reports/DEFERRED_MINORS.md` 第 7 节;<br>- 文档提交的推送记录;<br>- 最终核对(`reports/pushes/trialmem_final_checks.txt`) | 不审查 | — |

提交上限是 5 个(证据 1、工作 1、文档 1、报告 1、修正 1),用了 4 个。修正提交没有用到:两份第 1 轮审查都是 PASS,BLOCKER 与 MAJOR 都是 0。

## 2. A:诊断(与 Review Gate 的判断一致,不触发停点 1)

Review Gate 的判断:allocated 与 v1b 相同,超出的是缓存的空闲块。诊断支持这一判断,修复不需要改批次划分。

### 2.1 A 1:为什么 reserved 上升而 allocated 不变(与 v1b 比较)

两次试跑的记录(`gpu_trial/trial_record.json`,提交 `ba89634`;`metrix/e1-v1b/gpu_trial/trial_record.json`),总显存 85.09 GB,界限 0.80 × 总显存 = 68.08 GB:

| 部分 | E2 allocated | E2 reserved | v1b allocated | v1b reserved |
|---|---|---|---|---|
| full DEV evaluation,F | 41.65 GB | 76.17 / 76.35 GB(超) | 41.84 GB | 49.37 GB |
| full DEV evaluation,A | 48.54 GB | 83.43 GB(超) | 48.73 GB | 56.95 GB |
| 学习量检查,F | 23.60 GB | 35.01–35.22 GB | 23.67 GB | 40.01 GB |
| 学习量检查,A | 30.48 GB | 42.28–42.73 GB | 30.56 GB | 47.32 GB |
| RAG DEV evaluation | 15.82 GB | 81.41 GB(超) | —(v1b 没有 RAG) | — |
| TEST 代码路径 | 27.89 GB | 62.20 GB | 28.08 GB | 35.48 GB |

机制:PyTorch 的 CUDA 缓存分配器把释放的块留在缓存中备用。一个更大的请求不能用较小的空闲块,只能另外保留新的段,较小的块继续留在缓存中。一个部分之内,如果各批的 load 一次次创出新高,那么在最大一批算完时,之前每一次新高的块都还在缓存中:reserved = allocated + 这些块。

逐项(代码位置为 a35dff1):

1. **缓存的释放只在部分之间,不在批之间。**
   - 三个批循环每批之后只 `del` 张量,不清缓存:`src/metrix_e2/evaluate.py` 第 128 行(`sequence_logprobs`)、第 152 行(`next_token_logprobs`)、第 334 行(`greedy_generate`)。
   - 清缓存(`release_device_cache`,即 `torch.cuda.empty_cache`)只在部分之前与之后:`_score_parts` 第 530、533、536、539、542、545、550 行;`acquisition_check` 第 469、471 行;`rag.py` 第 91、94 行。
2. **评测项的顺序与长度分布。** 顺序是数据文件的顺序(冻结哈希),批次是连续切片(`evaluate.py` 第 97 行 `_chunks`)。逐批 load 见 2.2。
   - D2 DEV:E2 的 `d2_dev.jsonl` 有 700 条,最大一批在第 18 批(共 22 批,load 24768,logits 15.05 GB),之前有三次较小的新高(第 0、1、3 批:17120、17632、19552)。
   - v1b 的 D2 DEV 有 800 条,最大一批在第 1 批(24992),之前只有第 0 批(13152)。之后各批都能用缓存中最大的块。
   - 两者最大一批几乎相同,所以 allocated 相同;位置不同,所以缓存的块不同。
3. **峰值计数器的重置时机。** `TrialParts.run`(`pipeline.py` 第 961–969 行)在每一部分之前 `reset_peak_memory_stats`,把 max_reserved 设为当时的 reserved。
   - 完整 DEV 评测与检查之前,训练路径已释放梯度并清缓存(a35dff1 的 `train.py` 第 167–175 行 `release_gradients`、第 384 行),`_score_parts` 与 `acquisition_check` 开头又清一次。所以部分开始时的 reserved 约为活张量,超出不是重置时机造成的,而是在部分之内、批与批之间累积的。
   - 补丁之后,记录中的 `memory_reserved_at_start` 会直接给出这个起点。
4. **RAG 提示的长度。** RAG 的输入把检索到的 4 句训练句放在问题之前(`rag.py` 第 55–62 行 `rag_questions`、第 49 行 `Library.content`):
   - 最长序列为 73–114 token,普通 QA 为 29–37。最大 load 7296,是 QA 的 3.1 倍;最大一批的 logits 与 log_softmax 共 8.87 GB。
   - 40 批中有 11 次新高。按机制估算,缓存块共 72.42 GB,超过设备。实测 reserved 81.41 GB,即设备已满:分配器在设备满时释放缓存并重试。
   - v1b 没有 RAG。

定量核对(`reports/trial_memory/excess_check.py`,原始输出 `excess_check.txt`):

- 估算:每个评测部分,取发生 allocated 峰值的那一部分(最大一批 logits 字节最多的部分)。预测 reserved = 实测 allocated + k × Σ(最大一批之前各次新高的 load)× 词表 × 4 字节;k 为同时存在的整形 logits 张量数:QA、CB、D1、检查、RAG 为 2,D2 为 1。
- 结果:与两次试跑的实测值逐项相符(误差 0.2–1.9 GB),E2 与 v1b 都是。

| 部分 | 实测 reserved | 预测 reserved |
|---|---|---|
| E2 full DEV,F | 76.17 GB | 74.66 GB |
| E2 full DEV,A | 83.43 GB | 81.54 GB |
| v1b full DEV,F | 49.37 GB | 49.84 GB |
| v1b full DEV,A | 56.95 GB | 56.72 GB |
| E2 检查,F | 35.01 GB | 34.02 GB |
| v1b 检查,F | 40.01 GB | 39.08 GB |
| E2 RAG | 81.41 GB | 预测超过设备,封顶于 85.09 GB |

### 2.2 A 2:逐批 batch_token_load(E2 与 v1b)

脚本 `reports/trial_memory/diag_batch_load.py`(用各自项目的代码在 CPU 上生成非 TEST 数据并核对参考哈希;不加载模型)。原始输出:`diag_e2.txt`、`diag_v1b.txt`(逐批的 load 与最长长度),`diag_e2.json`、`diag_v1b.json`。批大小:qa、cb 64,d1 16,d2 32。

| 项目 · 部分 | 批数 | 最大 load(第几批;logits) | 新高的位置 | 单调 |
|---|---|---|---|---|
| E2 完整 DEV · qa | 40 | 2368(16;1.44 GB) | 0, 5, 7, 16 | 否 |
| E2 完整 DEV · d1 | 25 | 4096(0;2.49 GB) | 0 | 否 |
| E2 完整 DEV · d2 | 22 | 24768(18;15.05 GB) | 0, 1, 3, 18 | 否 |
| E2 N · cb | 15 | 1280(13;0.78 GB) | 0, 1, 2, 6, 13 | 否 |
| E2 检查 · qa(learned) | 30 | 2368(12;1.44 GB) | 0, 3, 4, 5, 12 | 否 |
| E2 RAG DEV · qa | 40 | 7296(36;4.43 GB) | 0, 3, 5, 6, 7, 8, 15, 16, 27, 35, 36 | 否 |
| v1b 完整 DEV · qa | 40 | 2432(15;1.48 GB) | 0, 1, 4, 5, 6, 15 | 否 |
| v1b 完整 DEV · d1 | 25 | 4096(0;2.49 GB) | 0 | 否 |
| v1b 完整 DEV · d2 | 25 | 24992(1;15.19 GB) | 0, 1 | 否 |
| v1b 完整 DEV · cb | 15 | 1280(14;0.78 GB) | 0, 1, 5, 6, 14 | 否 |
| v1b 检查 · qa(learned) | 30 | 2432(12;1.48 GB) | 0, 1, 3, 4, 5, 11, 12 | 否 |

没有一个部分是单调的。区别在于最大一批之前有多少次、多大的新高;E2 的 D2 与 RAG 最重。

## 3. B:修复(只改显存管理)

| 项 | 位置(暂存树,工作提交相同) | 内容 |
|---|---|---|
| B 1 | `src/metrix_e2/evaluate.py` 第 139–140 行(`sequence_logprobs`)、第 165–166 行(`next_token_logprobs`)、第 349–350 行(`greedy_generate`) | 每一批之后删除该批张量(另删 `pos`、`tgt`;`rows`、`last`),再调用 `release_device_cache(device)` 恰好一次。QA、CB、D1、检查、RAG、S 映射走 `sequence_logprobs`,D2 走 `next_token_logprobs`,EM 走 `greedy_generate`;评测中对模型的前向调用只在这三个循环中(第 134、157、331、345 行) |
| B 1 | `evaluate.py` 第 548 行(`_score_parts`)、第 485 行(`acquisition_check`)、`rag.py` 第 91 行 | 只保留评测前的一次释放;各部分之后与检查、RAG 之后的释放删去(最后一批之后已释放) |
| B 2 | — | 批次、顺序、内容、padding、dtype、公式没有改动;`release_device_cache` 只调用 `torch.cuda.empty_cache`(CPU 上不做任何事),不改张量、参数、优化器状态与随机流;检查的守卫(`train.py` 的随机流、参数与优化器状态身份及版本号核对)没有改动 |
| B 3 | `compute.py` 第 204–222 行(`memory_peaks(device, reserved_at_start)`、`memory_reserved`);`pipeline.py` 第 451–458 行(`Run.reset_peaks` 返回重置时的 reserved)、第 966–973 行(`TrialParts.run`)、第 1261–1285 行(`preflight_probe` 三个窗口)、第 1321–1324 行(`step2`);`train.py` 第 189–205 行(`_memory_start`、`_memory_end`)、第 405、440 行 | 试跑每一部分、预检三个窗口、每个训练步的显存记录增加字段 `memory_reserved_at_start`(重置峰值计数器时的 `memory_reserved`) |
| B 4 | `compute.py` 第 236–262 行(`preflight_memory_check`、`trial_memory_check`)未改 | 判定仍只读 `max_memory_reserved`,界限仍是 0.80 × 总显存 |

## 4. C 1:测试(55 个,全部通过;pyflakes exit = 0)

原始输出:`reports/trial_memory/pytest.txt`(暂存树 `9c88e763…`;它的 `src/`、`run_e2.py`、`tests/` 与被审查的树 `33f2fb46…` 相同,`reviews/tree-33f2fb4699b3/code_subtrees.txt`)。

- `pyflakes metrix/e2/src metrix/e2/run_e2.py metrix/e2/tests`,以及 `reports/impl/` 的两个脚本、`reports/trial_memory/` 的四个脚本:`exit=0`。
- `pytest -v tests`:**55 passed**(原 51 个全部通过,新增 4 个),0 失败。新增的 4 个都在 `tests/test_trial_memory.py`:
  1. `test_release_once_after_every_batch`(C 1 (1))。用计数的 `release_device_cache` 与模型前向的记录,检查每一批之后恰好释放一次。覆盖:DEV 评测的 qa、cb、d1、d2、em 与 S 映射,TEST 代码路径,学习量检查,RAG。每部分的批数由测试独立计算(`ceil(行数 / 批大小)`),顺序为「前向、释放、前向、释放……」。同一断言对 a35dff1 的代码不成立(测试中断言它失败),所以测试能区分有无逐批释放。
  2. `test_scores_equal_to_the_code_of_a35dff1`(C 1 (2))。冒烟模型与造出的行上,补丁代码与 a35dff1 的代码(`git archive` 取出,作为包 `metrix_e2_a35dff1` 导入)的每一个返回值逐元素相等(Python `==`),模型状态不变。
  3. `test_memory_reserved_at_start_is_a_record_field_only`(B 3、B 4)。伪 CUDA 下:`memory_peaks`、`TrialParts.run`、`train._memory_end`、预检的三个窗口记录 `memory_reserved_at_start`;`trial_memory_check` 与 `preflight_memory_check` 的判定只取决于 `max_memory_reserved`,界限仍是 `contract.compute.memory_fraction`(4/5)。
  4. `test_trial_target_after_the_blocked_trial`(C 3,第 6 节)。
- **真实数据上的逐元素相等**(C 1 (2) 的补充)。原始输出:`reports/trial_memory/compare_a35dff1.txt`,脚本 `compare_a35dff1_smoke_model.py`。
  - 输入:冒烟模型(`models.smoke_config`、随机初始化),代码生成的真实非 TEST 数据(每个文件核对参考哈希),协议的分词器。
  - 9 项比较全部 `equal=True`:
    - N 的 DEV 评测(qa、cb、d1、d2)、训练后模型的 DEV 评测(qa、d1、d2)、DEV 文件上的 TEST 代码路径(qa、em、cb、d1、d2)、学习量检查、RAG DEV 评测;
    - 三个批循环直接在完整 DEV 序列上以小批大小运行:400 个 QA 输入批 16,24 个 D1 窗口批 4,40 个 D2 上下文批 4,40 个 EM 上下文批 8。
  - 模型状态不变;`RESULT: PASS`。

## 5. C 2:冒烟与 pending()

**冒烟:结论 PASS。** 原始输出:`reports/trial_memory/smoke.txt`;冒烟仓库的报告:`smoke_report.json`。
- 命令:`run_e2.py smoke --eval-units 2 --skip-input d2_test_source`,在暂存的代码上运行(`src/` 与被审查的树相同)。
- 段 T(`GPU trial: PASS`)到段 8 全部完成;最后两行 `smoke completed: NOT_TESTED` 与 `RESULT: PASS`,`exit=0`。
- TEST 拒绝路径(`smoke_report.json` 的 `refusals`):
  - `authorization`、`evaluate_test`、`rag_evaluate_test` 都被拒绝;
  - TEST 生成器与 `test-evaluate` 两条命令都以 1 退出;生成器 `out_exists: false`、`stop_record_exists: false`;`test_files_under_work: []`。
  - 代码未提交,所以两条命令的拒绝原因是 `IMPLEMENTATION_FAIL: uncommitted changes in the code (…)`。
- 合成 TEST 阶段已提交并推送(冒烟仓库),终止前自检已运行。
- 冒烟中的数值是冒烟值(检查值为设计值,E2-I1),不是结果。

**pending()**:暂存的代码上(`reports/trial_memory/pending.txt`),以及工作提交推送之后的已提交代码上(`reports/trial_memory/committed_test_refusal.txt`)。原始输出:

```
pending(): []
pending_problem(): None
```

已提交代码上的两条 TEST 命令:

两条命令都被拒绝(`exit=1`),没有写出任何文件(`find` 的输出为空),仓库没有变化(`git status` 为空,HEAD = 远端 = `a6cac73`)。

代码已提交,所以拒绝发生在更后面的一道守卫。两条命令打印的原因相同:

```
IMPLEMENTATION_FAIL: TEST path refused: metrix/e2/results/selection_freeze_record.json is not committed at HEAD (protocol 9.5 / ST13: TEST only after the records are committed and pushed)
```

两条命令的结尾:
- 生成器以 `RESULT: FAIL` 结束。
- `test-evaluate` 依次打印 `TEST evaluation refused before it began (nothing evaluated)`、`test-evaluate stopped or refused: IMPLEMENTATION_FAIL`、`RESULT: FAIL`。

## 6. C 3:已有另一台机器的 BLOCKED 记录时的 trial_target(规则不改)

原始输出:`reports/trial_memory/trial_target_demo.txt`(`pytest -rP tests/test_trial_memory.py::test_trial_target_after_the_blocked_trial`)。用一次性仓库与本地远端,放入本仓库已提交的 BLOCKED 记录(同样的字节)。

| 情形 | 结果(原文摘录) |
|---|---|
| 原机器(`24561603b642`)再试跑 | 拒绝:`a GPU trial already ran on this machine (NVIDIA A100 80GB PCIe, 24561603b642): one trial per machine; no redo on the same machine` |
| 另一台机器,没有 `gpu_trial_redo` 批准 | 拒绝:`0 pushed approvals of gpu_trial_redo at …; 1 needed (one per redo)` |
| 批准已提交但未推送 | 同样拒绝 |
| 批准已推送 | 目标为 `metrix/e2/gpu_trial/redo_01`,`redo` = 1 |
| 第 1 步(`require_trial_machine`),还没有 PASS 的试跑 | 拒绝:`no passing GPU trial record is committed` |
| 新机器上有 PASS 的 `redo_01` 之后(造出的记录) | 新机器上接受;原机器上拒绝(`is not the one of the last passing GPU trial`) |
| 新机器再试跑 | 拒绝(同一台机器只一次) |
| 第三台机器,只有 1 份批准 | 拒绝:`1 pushed approvals of gpu_trial_redo …; 2 needed` |

**批准文件**:`metrix/e2/approvals/05_gpu_trial_redo.md`(序号接着已有的 `04`)。格式按 `approvals/TEMPLATE.md`,测试中使用并被 `approvals.require_count` 接受的样式:

```
# 05_gpu_trial_redo

| 项 | 值 |
|---|---|
| 序号 | 05 |
| 事件 | gpu_trial_redo(换机器后重做段 T) |
| 收到时间(UTC) | <收到 Owner 消息后本会话第一条 date 命令的 UTC 时间> |
| 收到时间(JST) | <同一时刻 + 9 小时> |
| 条件 | 无 |

=====

<Owner 消息原文>

=====
```

只 `git add` 这一个文件,作为证据提交并推送,之后才发送 `gpu_trial`。代码在试跑开始前调用 `approvals.require_count(…, "gpu_trial_redo", …, 1)`:文件必须在远端分支最新提交中(检查时 fetch),与 HEAD 与工作区相同,格式正确。


## 7. C 4:ST11 的估算

原始输出:`reports/trial_memory/st11_margin.txt`(脚本 `st11_margin.py`;只读已提交的文件)。

- **预检会实测真实的开销。** 第 2 步(预检)在正式运行的机器上,用打了补丁的代码计时 t_chk(F、A 各一次检查,取最大)与 t_ev(N 的一次完整 DEV 评测,qa、cb、d1、d2)。逐批释放的开销都包含在这两个实测值里,ST11 用的是它们。
- **ST11 的界限仍是守卫。** E > 0.875 × H = 9.625 小时即 ST11(停止,BLOCKED)。界限与公式都没有改(`compute.st11_estimate`,协议第 13 节)。
- **释放次数。** 一次检查 30 批:a35dff1 释放 2 次,补丁后 1 + 30 次,多 29 次。N 的一次评测 102 批(qa 40、cb 15、d1 25、d2 22):a35dff1 释放 5 次,补丁后 1 + 102 次,多 98 次。
- **t_chk 还能增加多少秒才触发 ST11**(其它常数固定;t_chk 的系数为上限计数 n_chk = 1,299):
  - 按 v1b 预检实测常数(协议第 13 节的依据):E = 8.4866 小时,距界限 4098.4 秒。t_chk > 19.0877 秒时触发,即在 15.9327 秒上**增加 3.1550 秒(+19.8%)**。与协议第 13 节「t_chk 为 v1b 实测值的 1.198 倍(19.09 秒)时达到界限」一致。
  - 按 E2 试跑机器上实测的常数(仅作参考;t_F、t_A、t_chk、t_ev、t_save、t_reload、t_load 取试跑值,G 取 v1b 值):E = 8.6257 小时,距界限 3597.5 秒。t_chk > 18.1212 秒时触发,即在 15.3518 秒上**增加 2.7694 秒(+18.0%)**。
  - t_ev(系数 56.6192):按 v1b 常数可增加 72.38 秒,按试跑常数可增加 63.54 秒。
- **只看新增的释放:** 每次释放的开销达到 94.8 ms(v1b 常数)或 83.2 ms(试跑常数)时,单靠新增的释放就会触发 ST11。`torch.cuda.empty_cache()` 释放缓存中的段,一次通常是毫秒级;各批之间本来就有同步(`float()` 把结果取回 CPU)。这是估计,不是 GPU 上的测量。

## 8. C 5:审查(各最多 2 轮,实际各用 1 轮)

| 审查 | 轮次 | 对象 | 结论 | 原文 |
|---|---|---|---|---|
| code-reviewer | 1 | 暂存树 `33f2fb4699b39115e15fea97589f1394bff79929` | **PASS**:BLOCKER 0、MAJOR 0、MINOR 9 | `reviews/tree-33f2fb4699b3/code-reviewer_r1.md` |
| data-auditor | 1 | 同上 | **PASS**:A–E 五项全部一致;4 个 audit 脚本的完整 stdout 都以 `RESULT: CONSISTENT` 结束 | `reviews/tree-33f2fb4699b3/data-auditor_r1.md`;`audit/da_trialmem_r1_{a_batchload,b_astdiff,c_release,de_paths}.py` 及同名 `_stdout.txt` |

- **调用前核对**(`metrix/CLAUDE.md` 第 5 节第 6 条),原始输出 `reviews/tree-33f2fb4699b3/step0_tools.txt`。仓库定义的 tools 行与本会话加载的定义一致:code-reviewer 为 `Read, Grep, Glob`,data-auditor 为 `Read, Grep, Glob, Write, Bash`。
- **调用与回收:**
  - 调用原文:`*_r1_invocation.txt`,第一句是规定的那句。
  - 子代理实际收到的提示与文件逐字节相同:`*_r1_prompt_check.txt`,结果 `EQUAL`。
  - 报告原文由 `extract_final.py` 从子代理记录中原样取出:`*_r1_extract_stdout.txt`。
- **data-auditor 的信任状态**仍是「待验证」(`metrix/CLAUDE.md` 第 10 节),它的 PASS 只作参考。
- **修复:无。** C 5 只要求修 BLOCKER 与实质性 MAJOR,两者都没有。
  - 9 条 MINOR 与 data-auditor 的 4 条说明登记在 `reports/DEFERRED_MINORS.md` 第 7 节。
  - 其中 TM-m9 已补证据:`reviews/tree-33f2fb4699b3/a35dff1_src_identity.txt`,内容是 a35dff1、试跑的 a102bd4 与 8455bae 的 `src` 子树哈希相同。

### 8.1 code-reviewer 对三个问题的回答(摘要;原文第二节)

1. **数值路径有没有改变:没有。** 这是读代码得出的结论,GPU 上未验证。
   - 批的划分、顺序与 padding 没有改:`evaluate.py` 第 107–122 行与第 319–330 行。
   - dtype 与公式的计算行没有改:第 134–138、157–164、331–347 行。
   - 新增的只有 del 的名字(第 139、165 行)和三处 `release_device_cache`(第 140、166、350 行)。删去的只有各部分之后的释放。
   - `release_device_cache`(第 100–104 行)只调用 `empty_cache`。
   - 检查的守卫没有改:`train.py` 第 379–402 行,包括随机流(第 381、390 行)与版本号(第 383、393 行)。判定也没有改:`compute.py` 第 236–261 行。
   - 已验证:`compare_a35dff1.txt` 第 6–16 行全部 `equal=True`。
   - 未验证:CUDA 上 `empty_cache` 不改变数值(TM-m8)。
2. **有没有评测或检查路径缺少释放:没有。**
   - 模型前向只出现在 `evaluate.py` 第 134、157、331、345 行(三个批循环),以及 `train.py` 第 413、421、423 行(训练步)。
   - 各路径每批之后的释放:
     - qa、cb、d1、S 映射、检查与 RAG 走 `sequence_logprobs`,在第 140 行释放;
     - d2 走 `next_token_logprobs`,在第 166 行;
     - em 走 `greedy_generate`,在第 350 行。
   - 开始前的释放:第 548 行(`_score_parts`)、第 485 行(`acquisition_check`)、`rag.py` 第 91 行。
   - 原文的逐路径表覆盖了段 T、预检(检查、当场评测、t_ev)、正式的 s\* 评测、step 3、TEST 评测与 RAG 的各个调用点。
3. **TEST 路径有没有放宽:没有。** 以下都不在 diff 中:
   - `evaluate_model` 的 TEST 闸门(`evaluate.py` 第 504–516 行);
   - `rag.evaluate` 的 TEST 闸门(`rag.py` 第 69–82 行);
   - `test_load_check` 与 1.5 倍的界限(第 451–469 行);
   - `TRIAL_TEST_FILES`(第 526 行);
   - `pipeline` 的 test-evaluate 流程(第 2077–2134 行)。

   `testgate.py` 与 `leakage.py` 也没有改。TEST 路径上唯一的变化是释放的时机。

### 8.2 data-auditor(摘要;原文第 A–E 节)

- **A,诊断的独立复算:**
  - 196 次逐批比较,0 处不一致。
  - 试跑记录的读数与 Owner 消息吻合。
  - 每一对部分中 E2 的 allocated 都不高于 v1b,相差在 1% 以内;完整 DEV 评测的 reserved 多 26.5–27.0 GB。
- **B,数值路径没有改变:**
  - 语法树差异共 27 处、58 条语句,全部属于三类:(i) del,(ii) 释放调用,(iii) `memory_reserved` 的记录。
  - 擦除这三类之后,32 个文件的 `ast.dump` 都相等。
  - 两个判定函数的语法树没有变;没有任何代码读取 `memory_reserved_at_start`。
- **C,每批恰好释放一次:**
  - 三个批循环的最后一句都是释放,前一句都是 del。
  - 从 9 个评测入口出发的调用图中,前向调用只在这三个循环函数之内。
- **D,TEST 路径没有放宽:**
  - TEST 相关的 7 个模块文件 blob 没有变。
  - 冒烟中两条 TEST 命令的拒绝项,除 stdout、stderr 与路径外,与 a35dff1 时期完全相同。
- **E,冻结与受保护的文件:一致。**
- **说明 4 条,不影响结论:**
  - auditor 自己的脚本有两处 bug,修好之后才做最终运行。
  - 只在 CUDA 上执行的分支只做了静态核对。
  - TEST-code-path 的 reserved 为 62.20 GB,也在补丁覆盖的范围内。
  - 冒烟中两条 TEST 命令在第一道守卫处就被拒绝;更深的闸门按静态核对确认没有变化。

## 9. C 6:RUNBOOK 同步(不送审)

`RUNBOOK_A100_E2.md`(文档提交):

- 第 3.6 节:每一部分的 `memory` 多了 `memory_reserved_at_start` 字段(只作记录;ST20 仍只读 `max_memory_reserved`,界限仍是 0.80 × 总显存)。
- **新增第 3.6a 节**「段 T 被 BLOCKED 之后在新机器上重做」:
  - 这次 BLOCKED 记录的位置:`gpu_trial/trial_record.json` 与 `gpu_clock.json` 在提交 `ba89634`;命令输出 `results/command_output/gpu_trial_20261206T154252Z.txt`、`gpu_trial.sh.txt`、`gpu_trial.end.txt` 在提交 `bf645ea`;另有主机、设备、代码提交与 `problems` 原文。
  - 重做的五步:换机器且主机名不同;Owner 批准;Executor 把 `approvals/05_gpu_trial_redo.md` 入库并核对;新机器上第 3.0–3.5 节全部重做后发送 `gpu_trial`,记录写到 `gpu_trial/redo_01/`;PASS 后在同一台机器上发送 `formal`。
- 第 5.2 节:预检三个窗口也记录 `memory_reserved_at_start`(只作记录)。
- 第 5.3 节:改为「每一批算完之后删除张量并清一次缓存,适用于评测的每一部分、学习量检查与 RAG;各部分之后不再另清」。
- 第 8 节停点 T 一行:指向第 3.6a 节。
- 差异:`reports/trial_memory/docs_runbook.txt`。


## 10. 冻结文件与受保护的路径

五个冻结文件的 sha256(`sha256sum`,与 `PROTOCOL_FROZEN` 第 27–31 行逐字相同;原始输出见 `reports/pushes/trialmem_final_checks.txt`):

```
81d984ce40fefaf7d5e429c93030108c0df419c05bc1f540f525abc108e0726c  metrix/e2/METRIX_E2_PROTOCOL.md
d549533187d5c8eaef934066c1e5cb6e18347a531b53f1660519ea8922bdc65a  metrix/e2/DATA_MANIFEST.json
2b50cd35d6da43faedf51ba2be41242de9da00dc4a312714daff9e12cdbb4bbc  metrix/e2/SPLIT_MANIFEST.json
6050e654b930be5818e962842a17afa33095d06c237f9a6edad8ddefd3f28e4b  metrix/e2/DAMAGE_MANIFEST.json
ca6298d7f4e7666557f50eb50192a009d4e60e295379cd547b29a0b267d7618a  metrix/e2/ARM_SPACE.json
```

最终核对在文档提交推送之后进行,原始输出见 `reports/pushes/trialmem_final_checks.txt`:

- **分支状态:** HEAD = 远端 = `6d0569d`;`git status` 没有改动;`bf645ea` 之后只有本任务的 3 个提交(本报告提交是第 4 个)。
- **五个冻结文件:**
  - 工作区的 sha256 与 `PROTOCOL_FROZEN` 第 27–31 行相同;
  - 冻结提交 `5d9cd85` 与 HEAD 中的 blob 逐一核对,都是 `same`。
- **受保护的路径:** `git diff --stat bf645ea HEAD` 在以下路径上为空:`PROTOCOL_FROZEN` 与五个冻结文件、`gpu_trial/`、`approvals/`、`results/command_output/`、`metrix/e1-pilot`、`metrix/e1-v1`、`metrix/e1-v1b`、`metrix/sandbox`、`.claude/agents`。`metrix/e2` 以外的改动也为空。
- **代码:** `git diff --stat a6cac73 HEAD -- metrix/e2/src metrix/e2/run_e2.py metrix/e2/tests` 为空。
- **标签:** 远端只有原有的标签,最新的是 `metrix-e2-frozen` → `5d9cd85`。本任务没有推送标签:每次推送都只推 `metrix-e2`,见两份推送记录。

## 11. reserved < 68.08 GB 的把握

**把握:高。** 我估计重做试跑时每一部分的 `max_memory_reserved` 都低于 68.08 GB 的概率约九成以上。理由:

1. **机制已定量核对。** 第 2.1 节的模型(缓存的新高块)对两次试跑的每一个评测部分,预测与实测相差 0.2–1.9 GB,E2 与 v1b 都是。补丁去掉的正是这部分:每一批之后缓存清空,下一批从活张量开始,于是一个部分的峰值约为该部分最大一批的 allocated 加上一批之内的余量。
2. **allocated 有实测,且离界限远。** 两次试跑实测的 allocated:完整 DEV 评测 41.65(F)/ 48.54(A)GB,检查 23.60 / 30.48 GB,RAG 15.82 GB,TEST 代码路径 27.89 GB。批次、顺序与内容都没有改(第 3、5 节的逐元素相等),所以 allocated 不会变。
3. **余量的估计。** 上述模型的残差(实测减预测,0.2–1.9 GB)是一批之内碎片与舍入的数量级。据此预计:
   - 完整 DEV 评测 F 约 42–44 GB,A 约 49–51 GB;
   - 检查约 24–33 GB;RAG 约 16–18 GB;TEST 代码路径约 28–30 GB。
   - 离 68.08 GB 至少约 17 GB。
4. **v1b 的旁证。** v1b 的完整 DEV 评测 A 在没有逐批释放的情况下 reserved 为 56.95 GB(只多缓存了一个 8 GB 的块),已低于界限;补丁之后只会更低。

**仍可能超过的部分**(补丁不涉及或无法在 CPU 上验证):

- **训练步。** 补丁不改训练。试跑中训练步 reserved 最大 46.73 GB(A-seq 第 12 步),v1b 预检 A 的 20 步为 47.75 GB。A 的显存随每步的批内容变化(试跑中 allocated 从第 1 步的 41.72 GB 升到第 12 步的 46.24 GB)。正式运行的步数远多于试跑的 12 步、预检的 20 步。若某一步的批特别长,allocated 可能更高,但离界限还有约 20 GB。
- **一批之内的碎片。** 最大的一批是 A 的完整 DEV 评测中 D2 的第 18 批(allocated 48.54 GB)。要超过界限,一批之内的余量须超过 19.5 GB,与实测残差(≤ 1.9 GB)相差一个数量级。
- **TEST 评测。** TEST 的批可以比 DEV 的大:`test_load_check` 在标记之前允许最大一批至多是 DEV 的 1.5 倍(`evaluate.py` 第 451–469 行)。D2 按 1.5 倍估算,logits 约 22.6 GB,TEST 评测(只有模型)的 allocated 约 39 GB,仍低于界限。TEST 评测不在试跑与预检的显存判定之内。
- **没有在 GPU 上测量。** 本任务只用 CPU,CUDA 分配器的行为没有实测。重做的试跑就是实测;届时 `memory_reserved_at_start` 会给出每一部分的起点。

## 12. 换新机器重做:Owner 与 Executor 各做什么(`RUNBOOK_A100_E2.md` 第 3.6a 节)

| 顺序 | 谁 | 做什么 |
|---|---|---|
| 1 | Owner | 退掉原机器(主机 `24561603b642`)。按 RUNBOOK 第 1 节另租一台;新机器的**主机名不能是 `24561603b642`**(新开的 pod 有新的主机名) |
| 2 | Owner | 把「批准在新机器上重做 GPU 试跑」作为一条消息发给 Executor |
| 3 | Executor | 写 `metrix/e2/approvals/05_gpu_trial_redo.md`(格式见第 6 节),只 `git add` 这一个文件,证据提交并推送;核对 `PYTHONPATH=metrix/e2/src $PY -m metrix_e2.approvals check --event gpu_trial_redo` 为 `RESULT: PASS` |
| 4 | Owner | 新机器上按 RUNBOOK 第 3.0 节 (a)(b) 开机、克隆、换到 `metrix-e2`、登录 Claude Code,把运行指令交给 Executor |
| 5 | Executor | 第 3.0 节 (c) 与第 3.1–3.5 节:变量文件、环境记录(核对 `hostname`)、仓库与身份、依赖、下载与哈希、`gpu_rental` 的核对;HEAD 须等于远端最新提交(含第 3 步的批准) |
| 6 | Executor | 发送第 3.6 节的 `gpu_trial` 长命令(命令不变)。记录写到 `gpu_trial/redo_01/`;结束后按第 5.5 节提交命令输出 |
| 7 | Executor | PASS:不需要等待 Owner,在**同一台机器**上发送第 3.7 节的 `formal`;第 1 步核对本机等于 `gpu_trial/redo_01/trial_record.json` 的设备与主机。报告中列出每一部分的 `max_memory_allocated`、`max_memory_reserved`、`memory_reserved_at_start` 与秒数 |
| 8 | Owner | BLOCKED:又到停点 T,读报告,决定再换机器(第 n 次重做须 n 份批准)或停止 E2 |

## 13. 正式运行应使用的提交

**正式运行使用分支 `metrix-e2` 的最新提交。**

- **运行时的 HEAD:** 本报告提交之后,下一个提交是 Executor 写入 `approvals/05_gpu_trial_redo.md` 的证据提交(第 12 节第 3 步)。所以在新机器上运行 `gpu_trial` 与 `formal` 时,HEAD 是那个证据提交(`git pull --ff-only` 之后)。原因:
  - `run_e2.py` 要求代码已提交,且 HEAD 等于远端最新提交;
  - `approvals.require_count` 要求批准文件在远端最新提交中。
- **代码:** `src/`、`run_e2.py`、`tests/` 须与工作提交 `a6cac7307d1147d37544e90de76796ad8aea61f8` 相同。
  - 文档提交与本报告提交都没有改代码(`trialmem_final_checks.txt` 中 `git diff --stat a6cac73 HEAD -- …` 为空)。
  - 批准的证据提交只加一个批准文件。
- **在新机器上核对:** `git diff --stat a6cac73 HEAD -- metrix/e2/src metrix/e2/run_e2.py metrix/e2/tests` 应为空。
- 重做试跑记录的 `code_commit` 将是运行时的 HEAD。

## 14. 待 Review Gate 与 Owner

1. **Owner:停点 T 的决定。** 换机器重做,或停止 E2。若重做:
   - 按第 12 节先发 `gpu_trial_redo` 的批准消息;
   - 新机器的主机名不能是 `24561603b642`。

   代码在重做时只要求已推送的 `gpu_rental` 批准(`02_gpu_rental.md`,租卡与 H = 11.0 小时)与 1 份 `gpu_trial_redo` 批准。第二次租卡是否需要另行批准,由 Owner 决定;代码不要求。
2. **Review Gate:**
   - 是否接受诊断(第 2 节)与修复(第 3 节)。
   - 登记的 9 + 4 条(`reports/DEFERRED_MINORS.md` 第 7 节)中,是否有须在重做之前处理的。我认为都不需要:
     - TM-m3:预检窗口这个字段的接线没有带非 None 的值跑过;
     - TM-m8:CUDA 上的数值相等只有间接守卫。

     这两条都只能在 GPU 上验证,重做试跑就是第一次实测。试跑中的 E1 与 Z (ii) 仍是 GPU 上的守卫。
3. **重做试跑之后:**
   - Executor 报告每一部分的 `max_memory_allocated`、`max_memory_reserved`、`memory_reserved_at_start` 与秒数。
   - 若仍有部分超过 68.08 GB,就是停点 T:报告超出的部分与它的起点值。
