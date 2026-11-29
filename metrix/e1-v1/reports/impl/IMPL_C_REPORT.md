# IMPL_C_REPORT · METRIX-E1-V1 Implementation 阶段 C

| 项 | 值 |
|---|---|
| 指令 | `tasks/E1V1_IMPLEMENTATION_TASK_ORDER_V1.md`(Task Order V1.0;本阶段 = 第 10 节表中 C 行)与 Owner 的阶段 C 消息 `tasks/IMPL_C_OWNER_MESSAGE.md`(收到时间 2026-11-29 08:11:34 UTC / 17:11:34 JST,本会话第一条 `date` 命令的输出) |
| 状态 | **IMPLEMENTATION_READY**:阶段 C 的任务 10–14 完成。全部 298 项测试通过;CPU 冒烟 RESULT: PASS;终止前核对的演练比对 27,201 项、不一致 0、缺项 0。三个提交的审查最后一轮都是 PASS:两个工作提交各经两份审查各 2 轮,RUNBOOK 文档提交经 code-reviewer 2 轮。停下,等待 Owner 关于租用 A100 的决定。开始正式运行之前还需要 Review Gate 裁决:V1-I26–V1-I32 共 7 条解释为 PENDING,裁决之前一切 TEST 路径拒绝;另有 1 条 MAJOR(IC-50)交 Review Gate(见“待 Review Gate 决定”) |
| 分支 | `metrix-e1-v1-protocol-v1`;收到指令时最新提交为 `cb738d6a596f7ff4670e75b00039d563d0600f46`(与指令一致);只做普通推送;没有 force push,没有创建或推送标签,没有 PR |
| 运行环境 | Claude Code 云端容器,主机名 `vm`,4 CPU,没有 nvidia 设备,`torch.cuda.is_available()` 为 False(`c/t1_env.txt`)。CPython 3.13.18;依赖只从 `requirements.lock` 按哈希装入会话临时目录的 venv |
| 本阶段没有做的事 | 没有下载或加载模型权重:只下载了模型的 `config.json`(`c/t2_fetch.txt`);冒烟与测试只用 Qwen3 配置类、随机初始化、缩小层数与宽度的模型。没有使用 GPU,没有训练真实模型。没有生成、读取或统计 V1 的任何 TEST:冒烟的 TEST 路径只测拒绝;合成的 TEST 阶段只用编造的逐单位值,不打开任何 TEST 来源;MMLU test parquet 只按冻结规则求整文件 sha256、读文件尾行数 |

路径约定:下文路径相对 `metrix/e1-v1/`(另注明者除外);`c/…` = `reports/impl/c/…`。

## Review Gate 对阶段 B 的裁决(2026-11-29;作用范围:E1-V1 直至结束)

Owner 在本阶段指令中转达,要求原文记入本报告(`tasks/IMPL_C_OWNER_MESSAGE.md`):

> Review Gate 对阶段 B 的裁决（2026-11-29，作用范围：E1-V1 直至结束；原文记入 IMPL_C_REPORT.md）：
> 1. V1-I7 至 V1-I24 全部接受。在阶段 C 的第一个工作提交中把它们的 status 设为「ACCEPTED（Review Gate 2026-11-29）」。其中：
>    - V1-I17：TEST 只评可比较的 (方法, t) 的夹逼 checkpoint，接受。
>    - V1-I21：inconclusive 属于四个结论词之一，主比较为 inconclusive 时最终状态仍为 PASS。最终报告须写明「PASS 表示实验得到了有效的比较结果，不表示任何方法更优」。
>    - V1-I22：TEST 生成与 TEST 评测是两次批准，各自入库；另需已推送且为 PASS 的 Gate 0 与 Gate D 记录。接受。
>    - V1-I23：TEST 上 F@d0、S、Y 只评 qa 与 em；协议修改 A4 要求的「S、Y 与 F 在 d0 的 D1、D2 并列报告」由 DEV 上的值满足。接受。
>    - V1-I24：data-auditor 的计数放在 audit/st10_test_counts.json，由 ST10 闸门读取并由 TEST 标记绑定 sha256。接受；DATA_MANIFEST.json 不改，差异记在解释中。
> 2. IB-1：generated fixture 对 eval_sets.jsonl 的 test 行按行首字节匹配并计数，属于「解析 split 字段、计数」，不是读取 TEST。接受。
> 3. IB-24：改为 Pilot 的做法。第 11 步只在开始（提交 TEST 标记时）与结束（提交结果时）fetch 并要求 HEAD 等于远端最新提交；其间每个模型的 TEST 评测只在本地核对 HEAD 仍是本会话的标记提交，不 fetch。补测试。RUNBOOK 写明「TEST 标记提交到结果提交之间任何人不得推送本分支」。
> 4. IB-37：主比较中每个种子的 CI 也用 97.5%。接受，登记为新的解释并设为 ACCEPTED。
> 5. 测试 14：对真实冒烟输出的检查在本阶段完成。确认。
> 6. 阶段 A 报告提交的推送 stdout 无法取得，以远端分支头与 GitHub 的推送活动记录代替。接受。
> 7. IB-55：以协议第 10 节第 6 步为准。ST3 触发时停止，不再运行任何训练（含 F 的种子 202、303 与 L、A、S、Y）。代码与该读法不一致就改，并补测试。
> 8. IB-47：在本阶段补核对。TEST 标记中 N 的 state_sha256 必须等于已推送的 results/n_dev_record.json 中记录的 N 的 state_sha256，不等即拒绝。补测试。
> 9. IA-1：在本阶段第一个工作提交中删除 frozen.load 的两个多余参数；若删除会牵动已审查的接口较多，则保留并说明原因。

执行中的对应:

| 项 | 执行 | 证据 |
|---|---|---|
| 1 | 第一个工作提交 `5ebe3190` 中 V1-I7–V1-I24 的 status = `ACCEPTED（Review Gate 2026-11-29）`(`src/metrix_e1v1/interpretations.py` 常量 `ACCEPTED_B`)。V1-I21 对最终报告的要求:**PASS 表示实验得到了有效的比较结果，不表示任何方法更优。** 这句话写入 `RUNBOOK_A100_V1.md` 第 3.9 节(E1-V1 的结果报告须写明),本报告在此逐字写明 | `tests/test_damage_data.py`(阶段 B 的解释 ACCEPTED、阶段 C 的为 PENDING);`RUNBOOK_A100_V1.md` 第 3.9 节 |
| 2 | 接受;不涉及代码改动 | — |
| 3 | 第一个工作提交:`testgate.verify` 在 TEST 会话中只在本地核对检出与标记提交(`_check_session_checkout`),以标记提交为已推送的状态(`approvals.require(at_commit=…)`),不 fetch;begin 与 finish 照旧 fetch。`leakage.verify_authorization` 与 `evaluate.evaluate_model` 把会话传下去。RUNBOOK 第 3.9 节逐字写入「TEST 标记提交到结果提交之间任何人不得推送本分支」 | `tests/test_testgate.py::test_12_ib24_nothing_fetches_between_the_marker_and_the_result`、`test_12_ib24_evaluate_model_passes_the_session_and_does_not_fetch`(第二个工作提交,IC-1);data-auditor 第一个工作提交第 1 轮 `audit/stdout/impl_c/ic_2_ib24.txt` |
| 4 | 新解释 V1-I25(ACCEPTED):主比较族每个种子的 CI 也是 97.5% | `tests/test_gate.py` 中 V1-I25 的测试 |
| 5 | 两处完成:(a) `tests/test_run_v1.py::test_14_on_a_real_smoke_output` 在临时 `--work` 中真正运行一次最小冒烟(子进程),对它的仓库运行 `termination.check`,结果为 PASS,并核对标签、N 的 `state_sha256`、拒绝原因、没有 TEST 文件、本仓库 `results/` 未变,以及冒烟写出的全部记录路径都不被 `.gitignore` 忽略;(b) 证据冒烟自己的终止前自检 PASS,data-auditor 的演练见下文 | `c/t7_wc2r2_pytest.txt`;`c/smoke_r2/smoke_report.json` 的 `termination_self_check` |
| 6 | 接受;阶段 B 报告提交的推送记录同样以远端分支头与 GitHub 推送活动记录代替 | `c/push_stage_b_report_commit.txt` |
| 7 | `stops.st3_action`:ST3 的动作取协议第 10 节第 6 步“停,不跑其余训练”(第一个工作提交)。`pipeline.step6`:F 种子 101 训练后立即判 ST3,触发即停,不再启动任何训练(第二个工作提交) | `tests/test_stops.py` 的 ST3 动作测试;`tests/test_run_v1.py::test_st3_stops_every_further_training`(两种触发)、`test_st3_passes_or_is_recorded_in_smoke` |
| 8 | `testgate.test_models` 要求 N 的哈希等于已推送的 `results/n_dev_record.json` 中的 `state_sha256`,否则拒绝(第一个工作提交);`pipeline.step3` 把载入的 N 的 `state_sha256` 写入该记录(第二个工作提交,IC-7) | `tests/test_testgate.py::test_12_ib47_*`;`tests/test_run_v1.py::test_14_on_a_real_smoke_output` |
| 9 | 删除:`frozen.load(repo_root=None)` 只剩一个参数,工作区比对总是执行;调用方没有传入这两个参数,不牵动其他接口 | `tests/test_st12.py::test_load_takes_only_the_repository_root` |

## 结论一览

| 阶段 C 内容 | 状态 | 证据 |
|---|---|---|
| 第一步:Owner 消息原文与收到时间、阶段 B 报告提交的推送记录,作为一个证据提交先提交并推送 | 完成:`ed19e5c41cb37675a9f876eaf57a94b584d1b34f`。第 0 步在其后进行,两个 agent 文件的 tools 行与已加载定义相同,本阶段没有改动它们 | `c/push_evidence_commit.txt`;`c/t0_step0.txt`;各 `reviews/tree-*/preflight_tools_check.txt` |
| Review Gate 对阶段 B 的裁决 1–9 | 完成(上表) | 上表 |
| 10. `run_v1.py`:formal / smoke / test-generate / test-evaluate / termination-check | 完成:唯一入口,五个命令;formal 没有缩减选项(`tests/test_run_v1.py::test_the_five_commands_and_no_reduction_for_formal`);驱动 `src/metrix_e1v1/pipeline.py`(协议第 10 节第 1–13 步) | 第二个工作提交 `27cdce75` |
| 11. CPU 冒烟:第 1–9 步;人造序列驱动第 6.4–6.8、9.3–9.4 节;TEST 路径只测拒绝 | 完成,RESULT: PASS;各步见“冒烟测试” | `c/t8_smoke_r2.txt`;`c/smoke_r2/` |
| 12. 终止前核对的演练 | 完成:data-auditor 在只含冒烟裸仓库的新克隆中,从逐单位值重算 reported_values 的全部汇总值。**比对项数 27,201,不一致数 0,清单缺项数 0**(两轮相同) | `audit/termination_check.py`;`audit/stdout/impl_c/termination_check.txt`、`termination_check_r2.txt`;`audit/termination_check_drill.md`、`termination_check_drill_r2.md` |
| 13. `RUNBOOK_A100_V1.md` | 完成:文档提交 `953bcd566966d76177ee79bfd626b795a6975066`,只送 code-reviewer;第 1 轮 PASS(4 个 MAJOR,第 2 轮之前修改),第 2 轮 PASS | `RUNBOOK_A100_V1.md`;`reviews/tree-635342cfb027ac1a7dd7537b5ac565339f5ea71c/`、`reviews/tree-cfed0824d926e6fd32f8d6662e89611af3a87dc9/` |
| 14. 冒烟小模型的配置与 sha256;确定性模式下算子报错时停下 | 完成:配置 sha256 `4f5398bcd4d28ebfb16ee2e000f0de28d91a1715682c4800e6d2209b949a1de7`(完整配置在冒烟报告中);RUNBOOK 第 5 节写明“立即停下,报告 Owner,不得关闭确定性”;冒烟中没有算子报错 | `c/smoke_r2/smoke_report.json` 的 `small_model`;`RUNBOOK_A100_V1.md` 第 5 节 |
| 测试 | 全部 **298 项通过**(第一个工作提交时 268 项) | `c/t7_wc2r2_pytest.txt`;`c/t4_wc1_round1_fix.txt` 第 C 部分 |
| 审查 | 第一个工作提交:两份审查各 2 轮,最后一轮都 PASS;第二个工作提交:两份审查各 2 轮,最后一轮都 PASS;RUNBOOK:code-reviewer 2 轮 | 下文“审查” |
| 登记未修 | 72 条(IC-1–IC-82 中已处理 10 条以外;其中 MAJOR 1 条:IC-50,交 Review Gate) | `reports/DEFERRED_MINORS.md` 第 7 节 |
| `metrix/e1-pilot/` 与 `metrix/` 以外 | 没有改动 | `c/provenance_check.txt`、`c/provenance_check_w2.txt`、`c/provenance_check_w2r2.txt` |

## 提交(本阶段 5 个,上限 6 个)

| # | 提交 | 内容 | 审查 | 推送记录 |
|---|---|---|---|---|
| 1 | `ed19e5c41cb37675a9f876eaf57a94b584d1b34f` | 证据提交:`tasks/IMPL_C_OWNER_MESSAGE.md`、`c/push_stage_b_report_commit.txt` | 不审查(证据) | `c/push_evidence_commit.txt` |
| 2 | `5ebe3190afff765aaa8d4a582473095cd8bddc2a` | 第一个工作提交:裁决 1、3、4、7、8、9;`metrix/e1-v1/.gitignore`(`results/runs/`);测试;原始输出 t0–t4 | 两份审查各 2 轮;提交的树 = 第 2 轮审查的暂存树 `45330bd7…` | `c/push_work_commit_1.txt` |
| 3 | `27cdce75836273864775c50b3a5f449bc03287ef` | 第二个工作提交:`run_v1.py`、`pipeline.py`、`synthetic.py`、`models.py` 与 mode、train、testgate 的改动;V1-I26–V1-I32;`tests/test_run_v1.py`、`tests/test_step11.py`;原始输出 t5–t9、`smoke/`、`smoke_r2/` | 两份审查各 2 轮;提交的树 = 第 2 轮审查的暂存树 `036691bc…` | `c/push_work_commit_2.txt` |
| 4 | `953bcd566966d76177ee79bfd626b795a6975066` | 文档提交:`RUNBOOK_A100_V1.md` | code-reviewer 2 轮(纯文档提交只送 code-reviewer);提交的树 = 最后一轮审查的暂存树 | `c/push_runbook_commit.txt` |
| 5 | 本报告提交 | 本报告;`reports/DEFERRED_MINORS.md` 第 7 节;六个 `reviews/tree-*/` 目录(调用文字、输入、原始转录、原文、提取记录);`audit/ic_*.py`、`termination_check.py` 等与 `audit/stdout/impl_c/`(data-auditor 四轮的脚本与完整 stdout)、`audit/termination_check_drill*.md`;推送记录;`c/t10`、`c/t11`;`c/stop_hook_events.txt` | 不审查(报告与证据提交,Task Order 第 9 节) | 见最终回复 |

## 交付物与实现

### 第一个工作提交 `5ebe3190`

- `interpretations.py`:V1-I7–V1-I24 ACCEPTED;新增 V1-I25(ACCEPTED)。
- `frozen.py`:`load(repo_root=None)`(裁决第 9 项)。
- `stops.py`:`st3_action`(裁决第 7 项)。
- `approvals.py`:`require(..., at_commit=None)`;`leakage.py`、`evaluate.py`、`testgate.py`:TEST 会话中不 fetch(裁决第 3 项);`testgate.test_models` 的 IB-47 核对(裁决第 8 项)。
- `termination.py`:有 ST10 记录时读取两份计数文件(V1-I24;IB-56)。
- `metrix/e1-v1/.gitignore`:只有 `!results/runs/` 一条(data-auditor 第 1 轮 F-1:根目录 `.gitignore` 的 `runs` 一行会忽略冻结路径 `results/runs/<run>.json`);`tests/test_termination.py::test_committed_record_paths_are_not_ignored_by_the_repository`(没有该文件时失败、有时通过:`c/t4_wc1_round1_fix.txt` 第 B 部分)。

### 第二个工作提交 `27cdce75`

- `run_v1.py`:五个命令(上表第 10 项)。
- `pipeline.py`:协议第 10 节第 1–13 步的驱动(每一步开始时 ST12、ST13 的检测与提交前提;每一步与每次训练的记录写出、提交并推送;各停止条件在协议第 13 节规定的位置)。
  - 第 2 步预检与 ST11;第 3 步 N(G0.3,ST2;N 的 `state_sha256` 写入 `n_dev_record.json`);第 4 步 Gate D(ST14);第 5 步 MARGIN_RECORD 与 `require_margin_record`(ST15);第 6 步 F 种子 101 与 ST3(触发即不再训练);第 7 步 Gate 0(ST4、ST5、ST19);第 8 步 L、A;第 9 步 iso 点、选择冻结记录、DEV 比较与 G-D5;第 12 步两份实验记录;第 13 步自检。
  - formal:要求已推送的 `gpu_rental` 批准,已推送的 `plan_change` 批准即拒绝(V1-I28);ST7 的事前判断(V1-I29)。
  - 第 11 步(test-evaluate):写标记之前依次是代码已提交、连续性检查、已评过的检查、授权、ST12(`data.verify`)、ST8、读取 TEST 文件与已提交的记录、N 的哈希、要评的模型(`testgate.test_models`)、checkpoint 文件核对(`check_checkpoint_files`)、ST7 的事前判断;然后写标记、每个模型只评一次、逐单位值写入 `results/test_details/`,结果与 details 同一提交。实验记录的写法见 V1-I32。
  - 冒烟:记录写入临时仓库 `<work>/smoke_repo`,推送到本地裸仓库 `<work>/smoke_remote/leotree2020/OpenMythos.git`;第 10–11 步只测拒绝,拒绝须有已知原因且不是崩溃(`refusal_reason`)。
- `synthetic.py`:人造序列的设计运行(第 6.4–6.8、9.3–9.4 节),以及合成的 TEST 阶段记录(V1-I27;只用编造的逐单位值)。
- `models.py`:冒烟小模型(配置的 sha256 写入冒烟报告);A100 上的权重下载先做 ST8。
- `mode.py`(冒烟第 2 步的 `smoke_preflight_mode`、`timing_only`)、`train.py`(用 `timing_only`)、`testgate.py`(`test_models` 可读冒烟仓库;details 与结果同一提交)。
- `interpretations.py`:V1-I26–V1-I32(PENDING)。
- 测试:`tests/test_run_v1.py`、`tests/test_step11.py`(新);`tests/test_testgate.py` 的 IB-24 测试(IC-1)。

## 测试(Task Order 第 6 节;全部 298 项通过)

- `c/t7_wc2r2_pytest.txt`:第二个工作提交的树上全部测试,298 passed(含 `test_14_on_a_real_smoke_output`)。
- `c/t9_wc2r2_new_tests_on_round1_code.txt`:`tests/test_step11.py` 在第 1 轮的 `pipeline.py` 上 15 项失败、在修复后的代码上 22 项通过;失败与 code-reviewer 第 1 轮的 BLOCKER、MAJOR 1、2、4 对应。
- `c/t11_tested_tree_vs_reviewed_tree.txt`:测试与冒烟运行时的树和审查的树之间,`src/`、`tests/`、`run_v1.py` 没有差异(差异只是之后加入的原始输出)。
- 第一个工作提交:`c/t3_wc1_pytest.txt`(267 passed)、`c/t4_wc1_round1_fix.txt` 第 C 部分(268 passed)。

## 冒烟测试(Task Order 第 7 节;Owner 第 11、14 项)

`c/t8_smoke_r2.txt`:`run_v1.py smoke --steps-per-pass 2 --eval-units 4`,在第二个工作提交的树上运行(代码当时已暂存、尚未提交),`--work` 在仓库之外。最后两行为 `smoke completed: NOT_TESTED` 与 `RESULT: PASS`。冒烟仓库以 git bundle 入库(`c/smoke_r2/smoke_repo.bundle`,sha256 `95ef5f92…`,34 个提交),冒烟报告为 `c/smoke_r2/smoke_report.json`。第 1 轮审查时的冒烟输出(`c/t6_smoke.txt`、`c/smoke/`)保留。

| 步 | 是否跑通 | 说明 |
|---|---|---|
| 1 数据与 L1–L8 DEV | 是 | 九个非 TEST 文件的规范化 sha256 等于冻结的参考值(data-auditor 两轮复核) |
| 2 预检(ST11) | 是 | 冒烟模式下 F、L、A 各 20 步只计时;E 为冒烟值,不判定(V1-I26) |
| 3 N(G0.3、ST2) | 是 | ST2 记为 would-stop(冒烟值不是结果) |
| 4 Gate D(Z0、P+、G-D4、σ_N) | 是 | 6 次训练;状态 NOT_TESTED |
| 5 MARGIN_RECORD | 是 | 提交并推送到冒烟裸仓库后,第 6 步起的训练经 `require_margin_record` |
| 6 F、S、Y | 是 | ST3 记为 would-stop,冒烟继续(正式模式下触发即停,单元测试) |
| 7 G0.8、Gate 0 | 是 | ST4、ST5 记为 would-stop;状态 NOT_TESTED |
| 8 L、A | 是 | 6 次训练(全部 21 次训练的记录齐全) |
| 9 iso、选择冻结记录、DEV 比较、G-D5 | 是 | 随机小模型学不到事实,iso 点全部 NOT_REACHED,0 个 TEST checkpoint(预期) |
| 10–11 | 只测拒绝 | 4 项拒绝都有原因:TEST 生成器与 test-evaluate 两个命令被“代码未提交”拒绝(运行时代码只暂存);进程内的授权因 PENDING 被拒;`evaluate_model(split="test")` 在冒烟模式下被拒;`<work>` 下没有 TEST 文件;本仓库 `results/` 前后不变。代码提交后,两个命令改在授权处被拒(PENDING;`c/t10_refusals_on_committed_tree.txt`,什么也没有写出) |
| 合成的 TEST 阶段 | 是 | 13 个记录(ST10 记录、data-auditor 计数文件的替身、10 个 test_details、TEST 结果),标为 smoke 与 synthetic |
| 人造序列的设计运行 | 是 | `smoke/synthetic_gate_m.json`;走到夹逼、w = 1、非单调、第一个剂量点已 ≥ t、从未越过、MATCHED、MATCH_FAILED、四个结论词、D2_NOT_QUALIFIED;没有走到“一端超出 τ_DEV”(IC-45) |
| 12 两份实验记录 | 是 | 状态 NOT_TESTED |
| 13 自检 | 是 | `termination_self_check` PASS |

## 终止前核对的演练(Owner 第 12 项;协议第 14 节 (1)(2))

data-auditor 把冒烟仓库克隆到只含裸仓库的新克隆中,之后只读该克隆。它用自写脚本 `audit/termination_check.py` 从入库的逐单位值重算 reported_values 的全部汇总值,规则只取自冻结协议、四个 JSON 与已接受的解释,不 import 也不复制 Executor 的代码。重算内容:

- 每条 fact 的 Score、CB、EM、AllCorrect,每个 D1 窗口的 NLL,每道 D2 题的字母分数与对错。
- 由此得到的 Acq、各组正确率、Spill、FPR、D1 与 D2 损伤、N 的水平。
- Gate D、MARGIN_RECORD、Gate 0、iso、DEV 比较、G-D5。
- 合成 TEST 阶段的汇总、T1–T3、Acq_TEST 与匹配、TEST 比较、最终状态。
- bootstrap:`rng_rule(20261130, purpose)`,B = 10,000。

比较规则为浮点绝对差 ≤ 1e-12,其余类型完全相等。

| 轮 | 冒烟输出 | 比对项数 | 不一致数 | 清单缺项数 |
|---|---|---|---|---|
| 第二个工作提交第 1 轮 | 暂存树 `c4d8c691…` 上的冒烟(`c/smoke/`) | 27,201 | 0 | 0 |
| 第二个工作提交第 2 轮 | 暂存树 `036691bc…`(= 提交 `27cdce75` 的树)上的冒烟(`c/smoke_r2/`) | **27,201** | **0** | **0** |

- 清单:13 条 reported_values,展开为 92 个(文件,字段)对;连同下层项共 3,382 项。
- 在克隆副本中埋入 11 处已知改动,全部被报出(`audit/stdout/impl_c/ic_w2_5_mutation.txt`、`ic_w2r2_5_mutation.txt`)。
- 同一克隆再跑一次,stdout 逐字节相同。
- 范围外的附加一致性核对有 42 处差异,都是实验记录中每次训练的 `wall_seconds` 尾差,≤ 8.5e-5 秒,不进入任何门槛(IC-44)。

## 解释

- V1-I25(ACCEPTED,裁决第 4 项):主比较族每个种子的 CI 为 97.5%。
- V1-I26–V1-I32(**PENDING_REVIEW_GATE**;存在 PENDING 时一切 TEST 路径拒绝),原文在 `src/metrix_e1v1/interpretations.py`:

| 编号 | 位置 | 读法(摘要) |
|---|---|---|
| V1-I26 | `mode.smoke_preflight_mode`、`pipeline.step2` | 冒烟第 2 步以冒烟模式跑预检的步数,只计时;ST11 不判定 |
| V1-I27 | `synthetic.test_stage`、`pipeline.run_smoke` | 冒烟的 TEST 路径只拒绝,所以 reported_values 中第 10–11 步的记录由合成的逐单位值写出(不存在 TEST),经与正式第 11 步相同的计算,供演练核对完整清单 |
| V1-I28 | `pipeline.formal_approvals` | formal 是 `gpu_rental` 批准许可的动作;已推送的 `plan_change` 批准使 formal 拒绝(改方案须开新的协议版本) |
| V1-I29 | `pipeline.Run.run_seconds`、`eval_seconds`、`test_look_ahead` | ST7 的“将超过 H”按预检计时事前判断:每次训练前、每次重载与评测前、TEST 评测开始前(整个 TEST 评测,两个 TEST 比值读自冻结的 ST11 公式) |
| V1-I30 | `pipeline.unit_rows`、`test_details_rows` | 入库的 TEST 逐单位值的内容(不含题目、窗口、题面文本与 token id);IC-36、IC-49:答对的 D2 题可由 prediction 推出答案字母;终止前核对不能由字母分数复算 D2 对错 |
| V1-I31 | `pipeline.step4` | Z0 的 DEV 评测为 F 代码路径在最后一遍当场所做的评测;张量比较用从磁盘重载的 checkpoint |
| V1-I32 | `pipeline.run_formal`、`run_test_evaluate`、`final_record` | 两份实验记录在各种停止下的写法(第 2 轮之前按 code-reviewer 第 1 轮 MAJOR 2 改写);IC-50、IC-52 |

## 审查

调用前都核对了两个 agent 文件的 tools 行与已加载定义(各目录的 `preflight_tools_check.txt`;两个文件在本阶段没有改动)。

- 调用文字:第一句按 `metrix/CLAUDE.md` 第 5 节第 6 条固定;每次调用都写入防范对象原文;每次调用 data-auditor 时还写入 V1-I5 的定义原文。
- 记录方式:转录原样复制;报告原文用 `metrix/e1-pilot/reports/round6/review_extract.py` 原样提取;`extract_log.txt` 核对转录的第一条消息与调用文字相同(全部为 True)。
- 信任状态:data-auditor 的 PASS 仅作参考(`metrix/CLAUDE.md` 第 10 节,“待验证”)。

### 第一个工作提交 `5ebe3190`

| 轮 | 暂存树 | code-reviewer | data-auditor |
|---|---|---|---|
| 1 | `064ab43b3ca485356b54fa20036e0df5740fcd93` | **PASS**;无 BLOCKER、无须修复的 MAJOR;15 MINOR | **BLOCK**,只因 F-1(MAJOR,阶段 B 已存在):根目录 `.gitignore` 的 `runs` 忽略 `results/runs/<run>.json`;要求核对的 5 项全部一致;4 MINOR |
| 2(最后一轮) | `45330bd7eef11fe1fa53be230bef0a4714d968c8` | **PASS**;F-1 的修复正确;5 MINOR | **PASS**;F-1 已修复,复现时原来的失败都通过;2 MINOR |

### 第二个工作提交 `27cdce75`

| 轮 | 暂存树 | code-reviewer | data-auditor |
|---|---|---|---|
| 1 | `c4d8c691ec7c169354f25f673e29fa2de1d716b2` | **BLOCK**:1 BLOCKER(第 11 步不做 ST12)、4 MAJOR(写标记之前不核对 checkpoint 文件;标记之前的协议停止不写记录;第 11 步的计算与命令路径没有测试;冒烟拒绝的判据不看原因)、18 MINOR | **PASS**;演练 27,201 / 0 / 0;设计运行 11,554 项 0 不一致;TEST 隔离;数据哈希 36 项 0 不一致;6 MINOR |
| 2(最后一轮) | `036691bc48097aa8587a57154f09bbb65e4d0296` | **PASS**;BLOCKER 与 4 个 MAJOR 都按所称修复;1 MAJOR(第 1 轮漏报,不是第 2 轮引入:test-generate 中带停止码的停止不写第 10–12 步实验记录,IC-50);8 新 MINOR | **PASS**;演练 27,201 / 0 / 0;设计运行与第 1 轮逐字节相同;第 11 步的动态核对(12 个情形、7 个顺序核对、4 个 checkpoint 文件情形)与 `refusal_reason` 的 66 个情形都与预期一致;数据哈希 48 项 0 不一致;3 新 MINOR |

第 1 轮的处理(第 2 轮之前):

| 第 1 轮条目 | 类别 | 处理 |
|---|---|---|
| BLOCKER:test-evaluate 不做 ST12 | 协议一致性、数据 | 修:授权之后、设备检查与写标记之前 `data.verify`;测试 `test_st12_stops_test_evaluate_before_the_marker` |
| MAJOR 1:写标记之前不核对 checkpoint 文件 | TEST 隔离、可复现性 | 修:`check_checkpoint_files`(存在、大小、run 记录的哈希);不对文件求哈希(IC-54) |
| MAJOR 2:标记之前的协议停止不写记录 | 协议一致性 | 修:带停止码的停止写第 10–12 步实验记录;V1-I32 改写 |
| MAJOR 3:第 11 步没有测试 | TEST 隔离、iso 匹配 | 修:`tests/test_step11.py` |
| MAJOR 4:冒烟拒绝的判据不看原因 | TEST 隔离(证据) | 修:`refusal_reason`;冒烟报告记下原因;代码提交后的拒绝见 `c/t10_refusals_on_committed_tree.txt` |
| 18 个 MINOR;data-auditor 6 条 | 其余 | 登记(IC-26–IC-49);V1-I32 的文字一条随 MAJOR 2 处理 |

第 2 轮之后没有任何改动。第 2 轮的 MAJOR(IC-50)按 Task Order 第 9 节不再修改本提交,交 Review Gate。

### 文档提交 `953bcd566966d76177ee79bfd626b795a6975066`(`RUNBOOK_A100_V1.md`)

| 轮 | 暂存树 | code-reviewer |
|---|---|---|
| 1 | `635342cfb027ac1a7dd7537b5ac565339f5ea71c` | 结论 **PASS**,但列出 4 个 MAJOR(3 个属须修类别,1 个不确定)与 14 个 MINOR |
| 2(最后一轮) | `cfed0824d926e6fd32f8d6662e89611af3a87dc9` | **PASS**;第 1 轮的 4 个 MAJOR 都已解决;9 个新 MINOR,都不属须修类别 |

第 1 轮的 4 个 MAJOR 都在第 2 轮之前修改:

| 第 1 轮 MAJOR | 处理 |
|---|---|
| 1. 推荐的 test_evaluation 条件(两份文件中的计数都为 0)会使 ST10 由批准拒绝,不留第 10–12 步实验记录;test-generate 在计数超限时并不停止 | 条件只保留两个 `file_pushed`;计数由 `testgate.st10_check` 判定(ST10 带停止码,写记录);第 3.8 节第 4、5 项写明对照计数与超限时的做法 |
| 2. 开始前没有要求不存在 PENDING 的解释(formal 不检查,TEST 授权会拒绝) | 开头加前提(不满足就不租卡);第 3.1 节加核对命令(`pending: None`) |
| 3. 允许在 formal 运行期间入库批准(与 formal 的自动提交交错会使它停下) | 删去“期间”;写明 formal 运行期间不在本克隆中做任何 git 操作 |
| 4. 正式终止前核对的文件名与演练脚本 `audit/termination_check.py` 冲突;没有写明 `result` 所在的文件 | 正式核对用 `audit/termination_check.formal.{py,txt,md,json}`;`result` 在 `.formal.json`;不得覆盖演练脚本;只看 `.formal.json` 的 `result` |

第 2 轮之后没有任何改动;文档提交 `953bcd56` 的树就是第 2 轮审查的暂存树 `cfed0824…`。

## 登记未修的条目

`reports/DEFERRED_MINORS.md` 第 7 节:IC-1 至 IC-82(7.1 第一个工作提交 IC-1–IC-25,7.2 第二个工作提交 IC-26–IC-60,7.3 文档提交 IC-61–IC-82,7.4 合计)。

- **已处理 10 条**:IC-1、IC-7、IC-15、IC-18、IC-20、IC-21、IC-25、IC-35、IC-48、IC-56。
- **IC-13**:驱动部分已处理,ST13 的措辞未修。
- **登记未修 72 条**(IC-13 计入;IC-17 与 IC-5 是同一问题)。其中:
  - **MAJOR 1 条**:IC-50,交 Review Gate;
  - 交 Review Gate 的 MINOR 11 条:IC-6、IC-19、IC-34、IC-36、IC-42、IC-49、IC-52、IC-54、IC-63、IC-74、IC-78;
  - 其余按 Task Order 第 9 节只登记。

## 事件与偏差(如实列出)

1. **使用量上限**:第一个工作提交第 2 轮的两份审查在运行中因使用量上限停止。code-reviewer 停在 2026-11-29T09:13:19Z,data-auditor 停在 09:13:35Z,转录中的提示为 “You've hit your 5-hour limit · resets 9:40am (UTC)”。
   - 恢复:用户于 09:41:42Z 告知上限已重置、要求继续;之后 Executor 以消息让两份审查从停下处继续。两份报告分别在 09:43:11Z 与 09:51:19Z 交回。转录与 `extract_log.txt` 中保留了停止与恢复的消息。
   - 中断期间:没有提交,暂存树没有变化(两份报告都核对了暂存树)。
   - 与 Owner 指令的关系:Owner 要求“额度不足时在提交之间停下”;这一次上限出现在审查进行中,不在提交之间,事先没有预见到。
2. **会话进程重启与上下文压缩**:本会话的 worker 进程在 09:41:45Z 重启过一次(会话的系统消息)。10:56:31Z 会话因上下文用尽从摘要继续。两者都没有中断提交或推送;此后每次审查都核对了暂存树。
3. **停止钩子**:环境的停止钩子在 11:14:14Z、11:33:49Z、11:41:41Z、11:52:54Z、12:08:38Z、12:21:40Z 共 6 次要求提交并推送。当时第二个工作提交或文档提交在等待或进行审查,按 Task Order 第 9 节没有提交(`c/stop_hook_events.txt`)。
4. **冒烟中两个 TEST 命令的拒绝原因**:冒烟在暂存而未提交的代码上运行,所以 TEST 生成器与 test-evaluate 两个命令都在 `testgate.code_commit`(代码未提交)处被拒,没有走到授权;PENDING 闸门的拒绝在冒烟中只由进程内的授权演示。第二个工作提交推送之后,两个命令在已提交的树上重跑,都在授权处因 V1-I26–V1-I32 PENDING 被拒,没有写出任何东西,`--work` 也没有建立(`c/t10_refusals_on_committed_tree.txt`)。test-generate 的子进程在授权之前运行提交前提核对,其中 `git fetch` 与对真实远端的 `git push --dry-run` 不写远端(阶段 B IB-45 已登记)。
5. **两次冒烟证据**:第二个工作提交第 2 轮之前,代码有改动,所以冒烟在新的 `--work` 上重跑(`c/t8_smoke_r2.txt`、`c/smoke_r2/`),data-auditor 第 2 轮在它上面重做演练。第 1 轮的冒烟输出(`c/t6_smoke.txt`、`c/smoke/`)被第 1 轮审查引用,保留不动。
6. **data-auditor 的临时目录**:两轮演练的克隆 `audit/tmp_drill_clone` 都已从仓库移到会话临时目录,没有入库,没有删除。data-auditor 在会话临时目录中建立并删除过一个调试用的克隆(`metrix/CLAUDE.md` 第 7 节注:会话临时目录不在“删除任何文件”之内)。
7. **data-auditor 运行 `git write-tree`**:同阶段 B“事件与偏差”第 9 条。它不改变索引、工作区与提交;每轮报告附运行后的 `git status --short`,暂存树未变。
8. **TEST**:本阶段没有生成、读取或统计任何 V1 的 TEST。没有加载模型权重,没有使用 GPU。

## 待 Review Gate 决定

1. **V1-I26 至 V1-I32 的裁决**(上表;全部 PENDING,存在 PENDING 时一切 TEST 路径拒绝)。裁决时请一并看以下几条:
   - V1-I30:IC-36、IC-49。答对的 D2 题可以由入库的 prediction 推出答案字母;不入库答案字母时,终止前核对不能由 4 个字母分数复算 D2 的对错。
   - V1-I32:IC-52 的三处文字。
   - V1-I26:IC-34。
2. **IC-50(MAJOR,第二个工作提交第 2 轮 code-reviewer)**:
   - 问题:test-generate 中带停止码的停止(TEST 集合不足的 ST10、数据目录的 ST12)在子进程中抛出,仓库中不留第 10–12 步实验记录;之后若运行 test-evaluate,会在读取 TEST 文件时崩溃,也不写记录。
   - RUNBOOK 的现状:第 5 节写明出现时保留输出、报告 Owner,不运行 test-evaluate。
   - 请决定:补写实验记录(需要一个工作提交),或者这种情形只留日志。
3. **IC-6**:已接受的 V1-I1 写“检查时 git fetch”,而 TEST 会话中按裁决第 3 项在标记提交上判定、不 fetch。请决定是否修改 V1-I1 的原文。
4. **IC-19**:V1-I23 的原文没有写 IB-47 的相等核对(代码与 docstring 已有)。请决定是否修改原文。
5. **IC-42**:崩溃时第 1–9 步记录的状态为 NOT_TESTED,第 10–12 步为 BLOCKED(沿用 Pilot)。请决定是否统一。
6. **IC-54**:写标记之前只核对 checkpoint 文件的大小与 run 记录的哈希,大小相同而内容损坏的文件要到标记之后才发现(属防范对象范围外)。请决定是否在保存时记下文件 sha256,并在 GPU 时钟打开之前核对。
7. **IC-74(协议未覆盖)**:正式运行在第 12 步之前停止时(ST1、ST2、ST3、ST11、ST14、ST19、ST10 等),终止前核对必然 FAIL:计划中的 run 记录、TEST 结果与第二份实验记录都不存在。而 RUNBOOK 第 6 节规定核对 PASS 并推送之后才可终止机器,于是机器无法终止,只能继续计费。请决定早停时怎样核对、何时可以终止机器。
8. **IC-78**(与 IC-50 一并):`testgate.st10_check` 在 ST10 判定之前还有几种结构性拒绝,例如两份文件对应的 TEST 文件哈希不同。这些拒绝不带停止码,不写实验记录。
9. **IC-63**(与 V1-I28 一并):`gpu_rental` 批准的入库时机,写“租卡之前”还是“formal 开始之前”。

## 待 Owner 决定

1. 是否租用 A100(批准 `gpu_rental`:租卡与 H = 9 小时)。费用估计见 `RUNBOOK_A100_V1.md` 第 7 节:租用约 10 小时 × 2.14 美元 ≈ 21.4 美元,另加 600 GB Container disk 的费用(单价以 Runpod 当时公布的为准),余额另留余量。
2. TEST 生成与 TEST 评测的批准方式:事先以有条件的批准入库(RUNBOOK 第 4 节的两个条件块),或者逐次人工批准。
3. 开始前确认 GitHub 上本分支禁止 force push、禁止删除(RUNBOOK 第 1 节)。

## 阶段 B 留给阶段 C 的事项

| 事项 | 状态 |
|---|---|
| `run_v1.py`(正式、冒烟、预检) | 完成(第 10 项) |
| `dose_point_handler` 接入 `train_run`;正式模式必须传 `disk_check`(IB-4) | 完成:`pipeline.Run.train`(ST18 在每次保存之前) |
| Contract 等于 `contract.load(fz)`(IB-15) | `pipeline.Run` 直接使用 `contract.load(fz)` |
| iso 的调用方断言每个方法的种子集合等于冻结的种子(IB-18) | 完成:`pipeline.step9` |
| 按正式路径构造 MarginGuard(IB-27) | 完成:`pipeline.step5` 调用 `stops.require_margin_record` |
| CPU 冒烟与终止前核对的演练 | 完成(第 11、12 项) |
| RUNBOOK 写入第 11 步期间不推送 | 完成(第 13 项;裁决第 3 项) |
| Review Gate 对 V1-I7–V1-I24 的裁决 | 已裁决,全部 ACCEPTED |

## 推送

- 证据提交 `ed19e5c`:`cb738d6..ed19e5c`(`c/push_evidence_commit.txt`)。
- 第一个工作提交 `5ebe319`:`ed19e5c..5ebe319`(`c/push_work_commit_1.txt`)。
- 第二个工作提交 `27cdce7`:`5ebe319..27cdce7`(`c/push_work_commit_2.txt`)。
- 文档提交 `953bcd5`:`27cdce7..953bcd5`(`c/push_runbook_commit.txt`)。
- 每次推送前后都记录了远端分支;推送后 `refs/tags/metrix-e1-v1-frozen^{}` 仍为 `9a19e70e…`。
- 本报告提交:推送输出在最终回复中给出,并随下一阶段的第一个提交入库。
- 没有 force push,没有创建或推送标签,没有 PR。
