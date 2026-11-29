# IMPL_B_REPORT · METRIX-E1-V1 Implementation 阶段 B

| 项 | 值 |
|---|---|
| 指令 | `tasks/E1V1_IMPLEMENTATION_TASK_ORDER_V1.md`(Task Order V1.0;本阶段 = 第 10 节表中 B 行)与 Owner 的阶段 B 消息 `tasks/IMPL_B_OWNER_MESSAGE.md`(收到时间 2026-11-29 06:03:44 UTC / 15:03:44 JST,本会话第一条 `date` 命令的输出) |
| 状态 | **阶段 B 完成**:PASS 的审查结论与 263 项测试通过;V1-I7–V1-I24 共 18 条解释 PENDING,TEST 路径在裁决之前一律拒绝。停下,等待阶段 C 的指令 |
| 分支 | `metrix-e1-v1-protocol-v1`;收到指令时最新提交为 `6726dc6baa0804dcc7c635a6ad4e4acbabba759c`(与指令一致,`b/push_stage_a_report_commit.txt`);只做普通推送;没有 force push,没有创建或推送标签,没有 PR,没有使用会话默认分支 |
| 运行环境 | Claude Code 云端容器,主机名 `vm`,4 CPU,约 15.7 GiB 内存,没有 nvidia 设备,`torch.cuda.is_available()` 为 False(`b/t1_env.txt`)。CPython 3.13.18;依赖只从锁文件按哈希装入会话临时目录的 venv |
| 本阶段没有做的事 | 没有下载或加载模型权重(只下载了 4 个 Qwen 分词器文件、parcae `tokenizer.json`、锚文本 parquet、MMLU 的两个 parquet;测试用的是 Qwen3 配置类、随机初始化、缩小层数与宽度的模型);没有使用 GPU;没有训练真实模型;没有生成、读取或统计 V1 的任何 TEST:MMLU test parquet 只对整个文件求 sha256、读文件尾行数;`eval_sets.jsonl` 只对整个文件求哈希、按行首字节匹配 domain 与 split 后计数;测试 12 只用人造的假 TEST 行 |

路径约定:下文路径相对 `metrix/e1-v1/`(另注明者除外);`b/…` = `reports/impl/b/…`。

## Review Gate 对阶段 A 的裁决(2026-11-29;作用范围:E1-V1 直至结束)

Owner 在本阶段指令中转达,要求原文记入本报告(`tasks/IMPL_B_OWNER_MESSAGE.md`):

> Review Gate 对阶段 A 的裁决（2026-11-29，作用范围：E1-V1 直至结束；原文记入 IMPL_B_REPORT.md）：
> 1. V1-I1 至 V1-I6 全部接受。在阶段 B 的第一个工作提交中把它们的 status 设为「ACCEPTED（Review Gate 2026-11-29）」。
> 2. V1-I5 补充：第 10 步的 L8 TEST 计数，Executor 与 data-auditor 都按 V1-I5 的定义（文本与 640 个字符串都用 str.lower()，前后字符在小写后的文本上判断）；调用 data-auditor 时把这一定义原文写进调用文字。
> 3. data-auditor 定义中「L1–L6」改为「当前阶段的全部泄漏检查（E1-V1 为 L1–L8）」：确认，不改回。
> 4. 测试 15 中读入 MMLU test parquet 全部字节并改动一个字节的用例：不属于读取 TEST（没有解码任何一行），不记为使结果作废的偏差；阶段 B 把该用例改为对人造文件或 DEV 来源文件做篡改，测试代码此后不得打开任何 TEST 来源文件的内容（整文件 sha256 与文件尾行数除外）。
> 5. 批准文件必须含「条件」一行，解析时强制；无条件的批准写「条件：无」。approvals/TEMPLATE.md 与 approvals/01_implementation_task_order.md 同步（01 补「条件：无」属于格式补全，在第一个工作提交中完成并说明）。

执行中的对应:

| 项 | 执行 | 证据 |
|---|---|---|
| 1 | 第一个工作提交 `31e6595b` 中 V1-I1–V1-I6 的 status = `ACCEPTED（Review Gate 2026-11-29）`(`src/metrix_e1v1/interpretations.py` 常量 `ACCEPTED_A`) | `tests/test_damage_data.py::test_interpretations_pending_refuse_test_paths`;data-auditor 第一提交第 2 轮 `ib_r2_2_v1i17_round2.txt` |
| 2 | 本阶段每次调用 data-auditor 的调用文字都写入 V1-I5 的定义原文(裁决原句与 interpretations.py 的原文);ST10 记录与 data-auditor 计数文件按 L6、L8 的 D1、D2 分别计数(`testgate.st10_record`、`auditor_counts_record`、`stops.st10`),第 10 步两者都按 V1-I5 计 L8 | `reviews/tree-*/data-auditor_round*_prompt.txt` |
| 3 | `.claude/agents/data-auditor.md` 不改回(本阶段没有改动 agent 文件) | `b/t0_step0.txt`;各轮 `preflight_tools_check.txt` |
| 4 | `tests/test_st12.py`:D2 TEST parquet 与 `eval_sets.jsonl`(含 D1 TEST 行)都不再复制、不再改字节,只建符号链接(只求整文件 sha256 与读文件尾行数);篡改用例把符号链接换成人造文件:D2 TEST parquet 换成 DEV parquet 的字节改一个字节,`eval_sets.jsonl` 换成冻结的 SPLIT_MANIFEST.json 的字节改一个字节(`tests/test_st12.py` `artificial_source`)。`eval_sets.jsonl` 一项是 Executor 按同一规则的扩展。另:会话级 fixture `generated`(`data.generate`)按协议第 0 节对 `eval_sets.jsonl` 的 test 行做行首字节匹配并计数,这是否属于本项的例外,见“待 Review Gate 决定”第 2 项 | data-auditor 第一提交第 1 轮项目 4(`audit/stdout/impl_b/ib_4_testpaths.txt` 第 3 节) |
| 5 | `approvals.parse` 强制“条件”一行;“无”当且仅当没有条件代码块(V1-I7);`approvals/TEMPLATE.md` 同步;`approvals/01_implementation_task_order.md` 的“条件”一行改为“无”,原来的文字移到新行“条件说明”(格式补全;原文与时间未改) | `tests/test_approvals.py::test_condition_row_is_required_and_agrees_with_the_block`;推送后 `python -m metrix_e1v1.approvals check` RESULT: PASS(`b/t6_commands.txt`) |

## 结论一览

| 阶段 B 内容 | 状态 | 证据 |
|---|---|---|
| 第 0 步:比对 `~/.claude/` 副本;调用审查时第一句固定 | 完成。两个 agent 文件的 tools 行与已加载定义一致,本阶段没有改动 | `b/t0_step0.txt`;`reviews/tree-*/preflight_tools_check.txt` |
| 证据提交(Owner 消息原文与收到时间、阶段 A 报告提交的推送记录),在其余任何事之前提交并推送 | 完成:`75361f67f619326124639a4e2d2ec5a62ea77410` | `b/push_evidence_commit.txt`;`b/push_stage_a_report_commit.txt`(见“事件与偏差”第 1 条) |
| Review Gate 对阶段 A 的裁决 1–5 | 完成(上表) | 上表 |
| 模块 train、evaluate、iso、gate_d、stats、gate、stops、compute、testgate、record、termination(另 contract、mode、test_data) | 完成 | 下文;`reports/impl/PROVENANCE.md` |
| 测试 2–10、12–14 | 完成;全部测试 263 项通过(测试 14 为阶段 B 形式) | `b/t7_round1_fixes.txt` “Part B, repeated”(审查的树);`b/t8_after_work2.txt`(推送后的提交,命令行写出环境变量) |
| Owner 要求 6:测试 2 覆盖 F、L、A,各有“评测后保存”与“不保存” | 完成 | `tests/test_train.py::test_2_dose_point_evaluation_does_not_change_training[F/L/A]` |
| Owner 要求 7:D2 的四个字母各为单个 token | 完成:id 362、425、356、422;不是时 HALTED | `b/t3_pytest.txt` 第 272 行;`tests/test_evaluate.py::test_requirement_7_*` |
| Owner 要求 8:新的协议读法登记为 V1-I<n>,PENDING | 完成:V1-I7 至 V1-I24,共 18 条 | `src/metrix_e1v1/interpretations.py`;下文“解释” |
| 当前状态下 TEST 生成器拒绝运行 | 完成:在授权处因 18 条 PENDING 拒绝,RESULT: FAIL,没有建立输出目录 | `b/t8_after_work2.txt` |
| 审查 | 两个工作提交各经两份审查各 2 轮,四轮 code-reviewer 全部 **PASS**,无 BLOCKER;四轮 data-auditor 全部 **PASS**(仅作参考) | `reviews/tree-6e4ff303…/`、`tree-08ecca00…/`、`tree-3b02b42f…/`、`tree-884f7d8b…/` |
| 登记未修 | 58 条(其中 MAJOR 2 条,交 Review Gate) | `reports/DEFERRED_MINORS.md` 第 6 节 |
| `metrix/e1-pilot/` 与 `metrix/` 以外 | 没有改动 | `b/provenance_check.txt`、`b/provenance_check_w2.txt`、`b/t7_round1_fixes.txt` 第 C 部分 |

## 提交(本阶段 4 个,上限 6 个)

| # | 提交 | 内容 | 审查 | 推送记录 |
|---|---|---|---|---|
| 1 | `75361f67f619326124639a4e2d2ec5a62ea77410` | 证据提交:`tasks/IMPL_B_OWNER_MESSAGE.md`、`b/push_stage_a_report_commit.txt` | 不审查(证据) | `b/push_evidence_commit.txt` |
| 2 | `31e6595b1a47a1cf839db78990168cc427e0bd55` | 第一个工作提交:裁决 1、4、5;contract、mode、train、evaluate、stats、iso、gate_d;测试 2–7、10;原始输出 t0–t4、cases/ | 两份审查各 2 轮;提交的树 = 第 2 轮审查的暂存树 `08ecca00…` | `b/push_work_commit_1.txt` |
| 3 | `40b85ee11d053942e307980edfb3ef048046c5b2` | 第二个工作提交:gate、stops、compute、testgate、test_data、record、termination 与接线;测试 8、9、12–14;原始输出 t5–t7、cases2/ | 两份审查各 2 轮;提交的树 = 第 2 轮审查的暂存树 `884f7d8b…` | `b/push_work_commit_2.txt` |
| 4 | 本报告提交 | 本报告;`reports/DEFERRED_MINORS.md` 第 6 节;四个 `reviews/tree-*/` 目录(调用文字、输入、原始转录、原文、提取记录);`audit/ib_*.py` 与 `audit/stdout/impl_b/`(data-auditor 四轮的脚本与完整 stdout);三份推送记录;`b/t8_after_work2.txt`;`b/stop_hook_events.txt` | 不审查(报告与证据提交,Task Order 第 9 节) | 见最终回复 |

`metrix/e1-pilot/` 没有改动;`metrix/` 以外没有改动(`b/provenance_check.txt`、`b/provenance_check_w2.txt`)。

## 交付物与实现

模块的来源与改动摘要见 `reports/impl/PROVENANCE.md`(阶段 B 的行以“阶段 B”标出;相对来源的统一 diff 在 `b/provenance_diffs.txt`)。协议数值一律从冻结提交 `9a19e70e…` 的字节整句匹配读出(`contract.py`,句子不同即 IMPLEMENTATION_FAIL);Pilot 的文字(第 10 节模板、第 11 节停止条件行、第 8 节“过难”界限、SEARCH_SPACE 的 GPU 检查)用 `git cat-file` 读自 Pilot 冻结提交 `87a244db…`。

### 第一个工作提交 `31e6595b`

- **裁决的执行**:V1-I1–V1-I6 设为 ACCEPTED;批准文件的“条件”一行(V1-I7);测试 15 不再打开 TEST 来源的内容(见上表第 4 项)。
- `contract.py`:训练契约、方法与对照、剂量阶梯、评测、统计、Gate 0、Gate D、比较、算力(ST11 公式行、ST18、确定性、FLOPs)、状态词汇;主比较的 CI 百分位与所写的 97.5% 互相核对。
- `mode.py`:正式 / 冒烟(每遍步数、评测单位数)/ 预检三种模式;正式模式不能带冒烟的缩减参数(Task Order 第 3 节红线)。
- `train.py`:21 个 run 的计划(Z0、P+、F、S、Y、L、A,各 3 个种子,协议顺序)、warmup 30 步后常数学习率、B3 顺序、LoRA;剂量点回调检查随机流不变;`save_checkpoint` 直接保存 `model.state_dict()`(绑定嵌入只写一份);L 只存适配器与所用 base 的 state_sha256(V1-I11);`dose_point_handler` 按第 6.7 节只用 a_1..a_j 当场决定保存(加 F 在 d0、对照组总是保存),非精确的 Acq 被拒(第二个工作提交)。
- `evaluate.py`:事实 QA、闭卷、S 映射、EM、通用 NLL、D2(下一个 token 的对数概率);`check_d2_letters`(四个字母不是各为单个 token 即 HALTED);TEST 路径见第二个工作提交。
- `iso.py`:第 6.4 节夹逼(精确有理数)、w、逐单位插值(V1-I9)、第 6.5 节 TEST 匹配、第 6.7 节保存规则、第 6.8 节选择冻结内容(V1-I17)。
- `stats.py`:事实 bootstrap(B10–B12,分层)、D1(领域内重抽,books、c4、fineweb、wikitext 顺序)、D2(不分层)、σ_N(分母 B−1)、Spearman(V1-I10)、B11 百分位。
- `gate_d.py`:G-D1(逐张量 torch.equal,−0.0 == +0.0;V1-I15)、G-D2–G-D4、D2_NOT_QUALIFIED、ST14、margin m = 2σ_N。

### 第二个工作提交 `40b85ee11d053942e307980edfb3ef048046c5b2`

- `gate.py`:Gate 0(G0.1–G0.8 与原因词 B14,G0.9 只报告)、T1–T3、Gate M(每个方法相对 N 的损伤、Δ(L−F)、Δ(A−F);主比较族 TEST / 0.80 / D1-diff 用 97.5% CI,其余 95%;四个结论词;D2_NOT_QUALIFIED 时 D2 不给词;逐领域指标与每个方法自身的损伤不给词;NOT_REACHED、MATCH_FAILED)、TEST 匹配、第 9.7 节最终状态(V1-I21)。TEST 上必须传入匹配结果(第 1 轮 MAJOR 4)。
- `stops.py`:ST1–ST19;ST1–ST13 的动作取 Pilot 冻结提交该行(第 1 轮 MAJOR 2),ST14–ST19 取 V1 的表;ST15 的事前拒绝 `require_margin_record`(V1-I18);ST17 不带状态(V1-I19)。
- `compute.py`:确定性设置、设备检查(V1-I8)、设备账本、GPU 计时、FLOPs、ST11 估计(常数来自冻结的公式行;界限 0.875 × H = 7.875 小时)、ST18 磁盘(V1-I16)。
- `testgate.py`:
  - TEST 授权需要已推送的 Gate 0、Gate D、选择冻结记录与 test_generation 批准(V1-I22)。
  - ST10 记录与 data-auditor 计数文件各按 L6、L8 的 D1、D2 计数,两份须相等且都在上限内(V1-I5、V1-I24)。
  - TEST 标记列出要评的模型与 parts:F@d0、S、Y 的哈希读自已推送的 run 记录,括号 checkpoint 读自选择冻结记录;N 的哈希由调用方从载入的底座模型计算后传入,没有与已推送的记录核对(`test_models`,第 1 轮 MAJOR 1;V1-I23;IB-47)。
  - 只评一次:有结果即 TestAlreadyEvaluated;有标记无结果即 BLOCKED;同一进程内每个模型只认领一次。
- `test_data.py`:第 10 步的 TEST 生成器;在当前状态下拒绝(见“推送后的当前状态”)。
- `record.py`:结果记录强制 `DATA_MANIFEST.json reported_values` 要求的字段;冒烟记录不得写入正式结果目录;实验记录(Pilot 第 10 节模板的字段)。
- `termination.py`:reported_values 完整性自检(协议第 14 节、第 10 节第 13 步);有 ST10 记录时要求 data-auditor 的计数文件(V1-I24)。
- 接线:`leakage.verify_authorization` 去掉阶段 A 的无条件拒绝,改为经 `testgate.verify` 核对;`evaluate.evaluate_model(split="test")` 只在正式模式、先授权、再 TEST 会话、再 GPU、再认领;`train.train_run` 对第 6 步起的训练(F、S、Y、L、A)要求 MarginGuard(ST15)。

## 测试(Task Order 第 6 节;全部 263 项通过,`b/t7_round1_fixes.txt` “Part B, repeated”)

| Task Order 第 6 节 | 测试 | 说明 |
|---|---|---|
| 2 训练中途评测不改变训练 | `tests/test_train.py::test_2_*` | Owner 要求 6:F、L、A 各一组,每组三次同种子训练:不评测;每个剂量点评测、不保存;每个剂量点评测并保存 checkpoint。三者最终 state_sha256 相同,每步 loss 与梯度范数相同。另:改变随机流即被检出;评测在 eval 模式、无梯度 |
| 3 第 6.7 节保存规则 | `test_train.py::test_3_*` | 3,000 个随机序列(含非单调)加 4 个手写序列,凡第 6.4 节合格夹逼的两个端点都已保存(夹逼 > 1000 个);生产路径 `dose_point_handler` 在 L、F、A 三组人造学习量上写出的 checkpoint 集合 = 6.7 规则 + 总是保存;float 的 Acq 被拒 |
| 4 iso | `tests/test_iso.py` | 恰好等于 t、恰好等于 τ_DEV、第 1 个点已 ≥ t、从未越过、非单调;任一种子 NOT_REACHED 则方法 NOT_REACHED;TEST 沿用 DEV 的 w;MATCH_FAILED;TEST 匹配拒绝 float(0.75 − 0.70 的边界) |
| 5 L 的 checkpoint | `test_train.py::test_5_*` | 只存适配器,重载后输出逐位一致 |
| 6 Z0 | `tests/test_gate_d.py::test_6_*` | 学习率 0 时与 N torch.equal(保存与重载之后);−0.0 改为 +0.0 仍通过,改数值不通过 |
| 7 Gate D | `test_gate_d.py::test_7_*` | G-D1–G-D4 各自通过与不通过;D2 条件不满足 → D2_NOT_QUALIFIED 且 Gate D 通过;D1 条件不满足 → ST14 |
| 8 MARGIN_RECORD | `tests/test_stops.py::test_8_*` | 临时仓库中:没有记录、只在工作区、已提交未推送、推送后被改,都拒绝(BLOCKED,不带停止条件码);推送后接受,模式不符拒绝。`train_run` 对 F、S、Y、L、A 没有 guard 时在训练之前拒绝(Z0 不需要),有 guard 时运行 |
| 9 结论词 | `tests/test_gate.py::test_9_*` | 四个词互斥且穷尽(网格);主比较 97.5%、次要 95%;D2_NOT_QUALIFIED 时 D2 不给词;第 9.7 节最终状态逐条 |
| 10 D1 重抽与统计量 | `tests/test_stats.py` | 领域内重抽;D1-all、D1-diff、D1-same 的定义;D2 损伤符号 |
| 12 TEST 闸门 | `tests/test_testgate.py` | 临时 Git 仓库与人造的假 TEST 行:授权需要已推送的记录与批准;ST10、标记、只评一次;模型集合与 parts、合并与重复哈希;有标记无结果 → BLOCKED;HEAD 须为远端最新提交;当前状态下 TEST 生成器拒绝 |
| 13 ST11 公式 | `test_stops.py::test_13_*` | 给定计时量的手算值;常数来自冻结的公式行 |
| 14 reported_values 完整性 | `tests/test_termination.py::test_14_*` | 阶段 B 形式:用 `record.result_record` 构造的完整结果树通过自检,缺文件、缺字段即失败,有 ST10 记录而无 data-auditor 计数文件即失败。冒烟运行之后的同一检查在阶段 C(Task Order 第 7 节) |
| Owner 要求 7 | `tests/test_evaluate.py::test_requirement_7_*` | 用协议分词器确认 `" A"`、`" B"`、`" C"`、`" D"` 各为单个 token,id 为 [362]、[425]、[356]、[422](`b/t3_pytest.txt` 第 272 行);人为改成多 token 即 HALTED |

- 测试数:阶段 A 结束时 134 项;第一个工作提交 219 项(`b/t4_round1_fixes.txt`);第二个工作提交 263 项。按文件:test_approvals 25、test_contract 12、test_damage_data 11、test_data_hashes 11、test_environment 5、test_evaluate 8、test_gate 16、test_gate_d 11、test_iso 14、test_leakage 17、test_st12 68、test_stats 10、test_stops 9、test_termination 9、test_testgate 8、test_train 29。
- 模型:Qwen3 配置类、随机初始化、vocab 151,936、hidden 64、2 层、绑定嵌入;没有加载权重。运行:`METRIX_INPUTS_DIR=<fetch 的目录> python -m pytest metrix/e1-v1/tests`。

## 解释(本阶段新登记 V1-I7–V1-I24,全部 PENDING_REVIEW_GATE;存在 PENDING 时一切 TEST 路径拒绝)

| 编号 | 位置 | 内容(原文见 `src/metrix_e1v1/interpretations.py`) |
|---|---|---|
| V1-I7 | approvals.parse | “条件”一行必需,且与条件代码块一致:值恰为“无”当且仅当没有条件块 |
| V1-I8 | contract._compute | ST8 的 GPU 检查读自 Pilot 冻结提交的 SEARCH_SPACE(名称以 NVIDIA A100 开头、显存 ≥ 79 × 2^30 字节) |
| V1-I9 | iso.interpolate | 逐单位插值用 float(1 − w) 与 float(w) |
| V1-I10 | stats.spearman | 平均秩的 Pearson 相关;一侧秩为常数时报告 null |
| V1-I11 | train.save_checkpoint | L 的 state_sha256 是整个 LoRA 包裹模型的 B25;文件只存适配器与 base 的 state_sha256 |
| V1-I12 | train.train_run | 冒烟模式每遍 n 步、在第 1 遍内 warmup |
| V1-I13 | train.train_run | 剂量点的累计训练 wall-clock 不含剂量点评测;评测秒数另记 |
| V1-I14 | gate_d.judge | Gate D 记录的状态词与原因 |
| V1-I15 | gate_d.parameter_equality | G-D1 比较 state dict 的每个张量(参数与持久 buffer) |
| V1-I16 | contract._compute | ST18 的 GB = 10^9 字节 |
| V1-I17 | iso.freeze_content | TEST checkpoint 清单只含可比较的 (方法, t) 的括号 checkpoint |
| V1-I18 | stops.require_margin_record | MARGIN_RECORD 的“提交并推送”按 V1-I1 判定;第 6 步起的训练事前拒绝(BLOCKED,不带停止条件码) |
| V1-I19 | errors.ProtocolStop | ST17 不带第 9.6 节状态 |
| V1-I20 | gate_d.unit_compare | G-D1、G-D4 的预测规则也用于 TRAIN 闭卷(比 G-D1 的字面严,与 G0.8 相同) |
| V1-I21 | gate.final_status | 主比较“有结论词” = 两侧可比较且 TEST 匹配;inconclusive 也是结论词 |
| V1-I22 | testgate.authorize | TEST 授权另需已推送且为 PASS 的 Gate 0、Gate D 记录;TEST 评测另需 test_evaluation 批准 |
| V1-I23 | testgate.test_models | TEST 标记中的模型集合与 parts 由 test_models 决定(F@d0、S、Y 与括号 checkpoint 的哈希来自已推送的记录;N 的哈希来自载入的底座模型,IB-47);同一 checkpoint 合并,重复哈希拒绝 |
| V1-I24 | testgate.st10_record | st10_record.json 的 counts 只含 Executor 的计数;data-auditor 的计数在 `audit/st10_test_counts.json`,ST10 闸门读取、标记以 sha256 绑定;完整性自检只检查该文件存在(V1-I24 原文写“reads both files”,比代码强,IB-56) |

## 审查

调用前核对了两个 agent 文件的 tools 行与已加载定义(各目录的 `preflight_tools_check.txt`;两个文件在本阶段没有改动)。调用文字的第一句按 `metrix/CLAUDE.md` 第 5 节第 6 条固定;每次调用都写入防范对象原文(Review Gate 2026-11-25 对 Pilot C1 的裁决)。每次调用 data-auditor 时,还写入 V1-I5 的定义原文(裁决第 2 项)。转录原样复制,报告原文用 `metrix/e1-pilot/reports/round6/review_extract.py` 原样提取;`extract_log.txt` 核对了转录的第一条消息与调用文字相同。data-auditor 的 PASS 仅作参考(`metrix/CLAUDE.md` 第 10 节,信任状态“待验证”)。

### 第一个工作提交 `31e6595b`

| 轮 | 暂存树 | code-reviewer | data-auditor |
|---|---|---|---|
| 1 | `6e4ff30388060905943e23aec83fdcf0c6bceb16` | **PASS**;无 BLOCKER;4 MAJOR、14 MINOR | **PASS**;复算 D2 打分输入、iso 夹逼与 6.7、bootstrap,与 Executor 一致;2 MINOR |
| 2(最后一轮) | `08ecca00538a53479dbb45f6418e7090d7718003` | **PASS**;第 1 轮四条 MAJOR 的处理正确;修复新引入 1 条 MAJOR(float 的 Acq,只能登记)、8 MINOR | **PASS**;6.7 当场保存的期望值、V1-I17 与代码、case 文件未变;2 MINOR |

第 1 轮的处理:MAJOR 1(完整 checkpoint 逐键 clone 破坏绑定嵌入的共享存储)与 MAJOR 2(第 6.7 节当场保存没有生产路径)修复并加测试;MAJOR 3 登记为 V1-I17;MAJOR 4(`generated` fixture 对 `eval_sets.jsonl` 的行首匹配计数)只改 docstring,交 Review Gate(待决第 2 项)。第 2 轮的新 MAJOR(IB-17)按第 9 节不再改第一个工作提交,在第二个工作提交中修复(`train.dose_point_handler` 拒绝非精确值,`test_3_dose_point_handler_refuses_a_float_acquisition`)。工作提交的树就是第 2 轮审查的暂存树。

### 第二个工作提交 `40b85ee11d053942e307980edfb3ef048046c5b2`

| 轮 | 暂存树 | code-reviewer | data-auditor |
|---|---|---|---|
| 1 | `3b02b42fc769f4030a4b712c98052049cf60b60e` | **PASS**;无 BLOCKER;6 MAJOR、17 MINOR | **PASS**;Gate M 与结论词(1720 个精确项、1385 个浮点值,最大差 1.1e-16,5 个负对照都能检出)、ST11、reported_values、TEST 隔离(69 项)都与 Executor 一致;5 MINOR |
| 2(最后一轮) | `884f7d8b5e712a3238b3684691d1cba053b41caf` | **PASS**;无 BLOCKER;MAJOR 1、2、4、5 已修、修法正确,MAJOR 3 按建议登记;1 MAJOR(即第 1 轮 MAJOR 6,未改,不属于须修复类别,交 Review Gate);12 MINOR | **PASS**;case 文件 blob 未变(第 1 轮复算仍适用);0.75 − 0.70 的边界按精确值 MATCHED、按 float MATCH_FAILED,现有代码中 float 进不了判定;TEST 模型集合与协议及两个测试的期望一致(11 个模型);本轮没有新增 TEST 路径;V1-I24 基本如实(“reads both files”说过头);5 MINOR |

第 1 轮的处理:

| 第 1 轮条目 | 类别 | 处理 |
|---|---|---|
| MAJOR 1:TEST 要评的模型集合由调用方传入,没有核对 N、F@d0、S、Y 是否齐全,没有核对 parts,同一 checkpoint 可用两个名字 | 协议一致性、TEST 隔离 | 修:`testgate.test_models` 由已推送的记录推出(N 的哈希除外,由调用方从载入的底座模型计算,IB-47);V1-I23 同步;两个测试 |
| MAJOR 2:ST3、ST7、ST10、ST11、ST13 的动作文字取了 V1 条目中“改了什么”的句子 | 协议一致性 | 修:取 Pilot 行的动作格,附 V1 条目 |
| MAJOR 3:st10_record.json 的 counts 只含 Executor 的计数 | 协议一致性 | 登记 V1-I24;完整性自检要求 data-auditor 的计数文件;新测试 |
| MAJOR 4:gate_m 在 TEST 上不要求 match | 协议一致性(iso 匹配) | 修:TEST 必须、DEV 不得;新测试 |
| MAJOR 5:TEST 学习量与匹配把 float 静默转成 Fraction | iso 匹配 | 修:经 `iso._exact`,float 被拒;新测试(0.75 − 0.70 的边界) |
| MAJOR 6:第 11 步每次 TEST 评测都重新 fetch 并要求 HEAD 等于远端最新提交 | 运行稳健性(审查者注明不属于须修复的类别) | 代码不改;交 Review Gate(IB-24,待决第 3 项) |
| 17 个 MINOR;data-auditor 5 条 | 其余 | 登记(IB-25 至 IB-46) |

第 1 轮修复的原始输出:`b/t7_round1_fixes.txt`(第 A 部分为修复的 diff;第 B 部分见“事件与偏差”第 6 条;“Part B, repeated”为 263 项全部通过;第 C 部分 provenance 核对 RESULT: PASS;第 D 部分 cases2.py 重跑的三个文件与 data-auditor 第 1 轮复算用的 cases2/ 逐字节相同)。第 2 轮之后没有任何改动;工作提交 `40b85ee1` 的树就是第 2 轮审查的暂存树 `884f7d8b…`。第 2 轮的新条目登记为 IB-47 至 IB-59(data-auditor 第 2 轮 5 条中 4 条与 code-reviewer 的条目相同,并入)。

## 登记未修的条目

`reports/DEFERRED_MINORS.md` 第 6 节:IB-1 至 IB-59。其中 IB-17 已在第二个工作提交中修复,IB-35 的前半部分随第二个工作提交第 1 轮 MAJOR 1 的修复解决;其余 58 条(IB-17 以外)未修(其中 2 条 MAJOR 交 Review Gate:IB-1、IB-24)。

## 事件与偏差(如实列出)

1. **阶段 A 报告提交的推送 stdout 无法取得**(Owner 消息第三段要求与本消息一起入库):该 stdout 只在上一个会话的最终回复中给出,本容器是新的。证据提交中改为记录远端分支头(`git ls-remote`)与 GitHub 的推送活动记录(`gh api …/activity`:before `f7abe5e1…`,after `6726dc6b…`,activity_type `push`,不是 force_push,2026-11-29T05:51:39Z)(`b/push_stage_a_report_commit.txt`)。
2. **停止钩子**:审查进行中,环境的停止钩子 4 次要求提交并推送。按 Task Order 第 9 节(不在审查进行到一半时提交)没有提交;时间记在本报告(07:08:53Z、07:21:06Z、07:50:12Z、07:52:42Z;`b/stop_hook_events.txt`)。
3. **data-auditor 第 2 轮(第一个工作提交)报告的过早提取**:Executor 的等待循环在转录中匹配到文字“SubagentHandback”(而不是真正的交回),在它结束之前提取了一次(101 个字符)。交回之后重新复制转录、重新提取并核对;`reviews/tree-08ecca00…/extract_log.txt` 保留了两次的记录与说明。入库的 `data-auditor_round2.md` 是交回后的原文(SubagentHandback 1 次)。
4. **data-auditor 的临时目录**:第一个工作提交第 1 轮的 `audit/tmp_impl_b/`(只有它下载的 Qwen 分词器文件,16 MB)已从仓库移到会话临时目录,没有入库,没有删除。其余各轮没有建立临时目录。
5. **调用文字中的计数**:第一个工作提交第 2 轮的 code-reviewer 调用文字写作第 1 轮“15 个 MINOR”,正确为 14 个(4 MAJOR、14 MINOR)。不影响审查范围。
6. **`b/t7_round1_fixes.txt` 第 B 部分**:第一次运行漏设 `METRIX_INPUTS_DIR`(Executor 的疏忽),需要输入文件的测试都在 fixture 处出错(pytest 退出 1)。原样保留;随后“Part B, repeated”设好变量重跑,263 项全部通过。同一文件的第一行(Executor 写的说明)在暂存前改正了 MAJOR 3–5 的编号(原写法与审查报告的编号不符);命令输出没有改动。
7. **`b/t2_generate_cases.txt`**:cases.py 第一次运行因把 doc_id 当作整数失败,改为窗口下标后重跑;两次都在文件中。
8. **测试 15 的改动(裁决第 4 项)**:D2 TEST parquet 与 `eval_sets.jsonl` 都只建符号链接,篡改时把符号链接换成人造文件(DEV parquet 或冻结的 SPLIT_MANIFEST.json 的字节,各改一个字节)。`eval_sets.jsonl` 不复制、不改字节,是 Executor 按同一规则的扩展。会话级 fixture `generated` 对 `eval_sets.jsonl` 的 test 行按行首字节匹配计数(协议第 0 节允许;裁决第 4 项的例外只列整文件 sha256 与文件尾行数),交 Review Gate(待决第 2 项)。
9. **data-auditor 运行 `git write-tree`**:各轮 data-auditor 都用 `git write-tree` 核对审查对象。它把索引写成树对象;Executor 已先对同一索引运行,对象已在 `.git/objects` 中,所以不新增对象;不改变索引、工作区与提交;每轮报告附运行后的 `git status --short`,暂存树未变。
10. **TEST**:本阶段没有生成、读取或统计任何 V1 的 TEST;MMLU test parquet 只求整文件 sha256、读文件尾行数;测试 12 只用人造的假 TEST 行。没有加载模型权重,没有使用 GPU。

## 待 Review Gate 决定

1. **V1-I7 至 V1-I24 的裁决**(上表;全部 PENDING,存在 PENDING 时一切 TEST 路径拒绝)。其中需要特别确认的读法:
   - V1-I17:TEST 只评可比较的 (方法, t) 的括号 checkpoint;NOT_REACHED 的方法中已夹逼的种子不在 TEST 评测(TEST 只评一次,事后不能补)。
   - V1-I21:inconclusive 也算主比较“有结论词”,最终状态可为 PASS。
   - V1-I22:TEST 授权另需已推送且为 PASS 的 Gate 0、Gate D 记录;TEST 评测另需 test_evaluation 批准(协议第 16 节两项批准)。
   - V1-I23:TEST 要评的模型集合与 parts(N:qa、em、cb、d1、d2;F@d0、S、Y:qa、em;括号 checkpoint:qa、em、d1、d2)。
   - V1-I24:data-auditor 的 TEST 计数放在 `audit/st10_test_counts.json`,而 reported_values 写的是 st10_record.json 的 counts“Executor and data-auditor”。V1-I24 原文“The termination check reads both files”比代码强(只检查该文件存在;IB-56)。
2. **IB-1**:`tests/conftest.py` 的 `generated` fixture(`data.generate`)对 `eval_sets.jsonl` 的 test 行做行首字节匹配并计数,是否属于裁决第 4 项允许的范围(“整文件 sha256 与文件尾行数除外”)。
3. **IB-24**(第二个工作提交第 1 轮 MAJOR 6):第 11 步期间每次 TEST 评测都重新 fetch 并要求 HEAD 等于远端最新提交;若第 11 步期间有推送,余下模型评不了,重启会留下没有结果的标记(BLOCKED)。请决定:RUNBOOK 禁止第 11 步期间推送,或改为会话内只核对标记提交(Pilot 的做法)。
4. **IB-37**:主比较每个种子的 CI 也用 97.5%(未登记的读法)。
5. **测试 14 的阶段 B 形式**:Task Order 第 6 节写“冒烟运行结束后”;本阶段用 `record.result_record` 构造的结果树检验机制(IB-41 指出这是自证),对真实冒烟输出的检查在阶段 C。请确认。
6. **阶段 A 报告提交的推送 stdout 无法取得**,改为记录远端分支头与 GitHub 推送活动记录(“事件与偏差”第 1 条)。请确认是否足够。
7. **IB-55**:ST3 的动作取 Pilot 行“不跑 L、A、S、Y”,而协议第 10 节第 6 步写“停,不跑其余训练”(还包括 F 的种子 202、303)。状态码不受影响;请确认以哪一处措辞为准。
8. **IB-47 与 V1-I23 的措辞**:TEST 标记中 N 的 state_sha256 由调用方从载入的底座模型计算,没有与已推送的记录核对;V1-I23 与 PROVENANCE 的“由已推送的记录推出”对 N 一项说过头。请在裁决 V1-I23 时一并决定:改措辞,或在阶段 C 用 L 的 run 记录中的 base_state_sha256(或 Gate D 记录)核对。
9. **IA-1**(阶段 A 登记,写明“阶段 B 删除”):`frozen.load` 的两个参数本阶段没有删除(见“阶段 A 登记中写明‘阶段 B’的条目”);留给阶段 C,或请 Review Gate 决定。

其余登记项(`DEFERRED_MINORS.md` 第 6 节)按 Task Order 第 9 节只登记。

## 阶段 A 登记中写明“阶段 B”的条目

| 条目 | 阶段 A 的处理 | 阶段 B 的状态 |
|---|---|---|
| IA-1 `frozen.load` 的参数 `check_working_tree`、`protocol_frozen_path` | 阶段 B 删除(或交 Review Gate) | **未做**:两个参数仍在(`frozen.py` 第 445 行),仍没有调用方传入 False。按本阶段“只修 BLOCKER 与实质性 MAJOR”的限制没有改;留给阶段 C 或请 Review Gate 决定 |
| IA-7 测试 15 读 D2 TEST parquet 的字节 | 请 Review Gate 决定 | 已按裁决第 4 项改(上表第 4 项) |
| IA-11 事件常量无调用方 | 阶段 B 接入 | `EVENT_TEST_GENERATION`、`EVENT_TEST_EVALUATION` 已接入 `testgate`;`EVENT_PLAN_CHANGE` 与 GPU、H 的批准在阶段 C 的 `run_v1.py` 接入 |
| IA-21 `counts_only` 默认 False | 建议默认 True 或按文件名强制 | 未改;TEST 部分的调用都传 True(data-auditor 第二个工作提交第 1 轮项目 4 核对了 TEST 路径) |
| IA-28 第 10 步驱动自己的输出 | 阶段 B 复查 | `test_data.main` 只打印各检查的值(TEST 部分为计数)与结果行;它总打印 RESULT: PASS(IB-42) |

## 留给阶段 C 的事项

- `run_v1.py`(正式、冒烟、预检三种入口):把 `dose_point_handler` 接入 `train_run`;正式模式必须传 `disk_check`(IB-4);核对 Contract 等于 `contract.load(fz)`(IB-15);iso 的调用方断言每个方法的种子集合等于冻结的种子(IB-18);按正式路径构造 MarginGuard(IB-27)。
- CPU 冒烟(Task Order 第 7 节):第 1–9 步;人造学习量与损伤序列驱动第 6.4–6.8、9.3–9.4 节;第 10–11 步只测拒绝;终止前核对的演练(测试 14 对真实冒烟输出;data-auditor 从逐单位值重算 reported_values)。
- `RUNBOOK_A100_V1.md`:写入第 11 步期间不推送(或按 Review Gate 对 IB-24 的决定)。
- Review Gate 对 V1-I7–V1-I24 与上列待决事项的裁决。

## 推送后的当前状态(`b/t8_after_work2.txt`)

- `git rev-parse HEAD` = `40b85ee11d053942e307980edfb3ef048046c5b2`,树 `884f7d8b…`;远端分支同一提交;没有已跟踪文件的改动。
- `python -m metrix_e1v1.approvals check`:01 号批准(条件 0)RESULT: PASS。
- `python -m metrix_e1v1.test_data …`:代码已提交,所以先经过 `--out` 检查与提交前提(`git fetch`、对真实远端的 `git push --dry-run`,不写远端;IB-45),然后在 `TG.authorize` 处拒绝:“TEST path refused: interpretations not yet ruled by Review Gate: V1-I7, …, V1-I24”,RESULT: FAIL,退出 1;输出目录不存在。没有读取任何 TEST 来源。
- `python -m metrix_e1v1.termination check`:还没有任何结果,RESULT: FAIL(每个文件都缺;预期)。
- `env METRIX_INPUTS_DIR=… python -m pytest metrix/e1-v1/tests -q`:263 passed。

## 推送

- 证据提交 `75361f6`:`6726dc6..75361f6`(`b/push_evidence_commit.txt`)。
- 第一个工作提交 `31e6595b`:`75361f6..31e6595`(`b/push_work_commit_1.txt`)。
- 第二个工作提交 `40b85ee`:`31e6595..40b85ee`(`b/push_work_commit_2.txt`)。
- 每次推送前后都记录了远端分支;推送后 `refs/tags/metrix-e1-v1-frozen^{}` 仍为 `9a19e70e…`。
- 本报告提交:推送输出在最终回复中给出,并随阶段 C 的第一个提交入库。
- 没有 force push,没有创建或推送标签,没有 PR。
