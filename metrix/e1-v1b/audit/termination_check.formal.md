# METRIX-E1-V1B 终止前核对(data-auditor;协议 v1b 第 10 节第 13 步、第 14 节;ST17)

结论:**PASS**

| 项 | 值 |
|---|---|
| 依据 | `RUNBOOK_A100_V1B.md` 第 6 节第 2 项;`METRIX_E1V1B_PROTOCOL.md` 第 6、9、10、14 节;`TARGET_SPACE.json: reported_values` |
| 运行环境 | Runpod A100 主机 `03c8e42e1167`;只用 CPU 与 Python 标准库(`python3 -I -B`,96 个进程做 bootstrap);未加载任何模型权重或分词器,未使用 GPU |
| 克隆 | `git clone --branch metrix-e1-v1b-protocol-v1 https://github.com/leotree2020/OpenMythos.git /root/metrix-run/termination_clone` |
| 克隆的 HEAD | `59e75c01a4714363cbf71ed56d5ff10485355f56`(等于远端分支最新提交;克隆工作区干净) |
| 脚本 | `metrix/e1-v1b/audit/termination_check.formal.py`(自写;不导入、不调用 Executor 的任何代码) |
| 完整 stdout | `metrix/e1-v1b/audit/termination_check.formal.txt` |
| 机读结论 | `metrix/e1-v1b/audit/termination_check.formal.json` |
| 命令 | `python3 -I -B metrix/e1-v1b/audit/termination_check.formal.py --clone /root/metrix-run/termination_clone --json-out metrix/e1-v1b/audit/termination_check.formal.json --workers 96 2>&1 \| tee metrix/e1-v1b/audit/termination_check.formal.txt`(exit 0) |

## 计数

| 项 | 值 |
|---|---|
| 比对项数 | 405,539(其中由分数重算的逐单位派生值 385,520:每个问句、闭卷题、D2 题的 correct / prediction / top2_gap,每条 fact 的 Score、AllCorrect、EM Score;其余 20,019 项是汇总值、CI、a_q、s_t、iso、匹配、结论词与状态) |
| 不一致数 | 0 |
| 清单缺项数 | 0(`reported_values` 16 项:15 项存在;第 16 项 `audit/termination_check.*` 是本次核对的产物) |
| 提前结束 | 无(`selection_freeze_record.json: not_run` 为空,`early_stop` 全为 null;第 1–12 步都已执行) |

## 重算内容(都只从克隆中的入库文件得到)

- 逐单位:由候选分数重算每个 QA、TRAIN 闭卷、S 置换映射与 D2 行的 correct(并列判错)、prediction、top2_gap;由此重算每条 fact 的 Score、AllCorrect、EM Score;D1 的逐窗口 d = NLL_θ − NLL_N,D2 的 e = c_N − c_θ。
- 汇总:每次评测(N、24 条 run 的每次评测、G-D4 与 G0.8 的复评、28 个 TEST 模型)的 Acc(learned / unread / 各 stratum)、Acq、Acc_CB、AllCorrect、FPR、Spill、EM、D1 各指标的 dNLL 与 PPL_degradation%、Acc_D2、D2、Acc_c 与 D2c、N 的 levels。
- 学习量检查:每次检查的 a_q(240 条 learned Score 的精确平均)、两段式检查步的序列、q0、first_crossed、停止步与原因、每个 t 的 s_t / NEVER / OVERSHOOT;L 选择的两个候选、R 与选出的学习率;算力记录中可推出的部分(累计事实 token、锚文本 token、步数、6·P·T 与 8·P·T_anchor)。
- Gate D:Z0 与 G-D4 的逐单位差、σ_N(10,000 次 bootstrap)、P+ 与 Z0 的损伤及 CI、G-D1–G-D4 与 D2 资格、margin(= 2σ_N;输入记录 sha256 与其提交下的文件一致)。
- Gate 0:F@d0−N、S−N、Y−N、Spill(按 fact 分层 bootstrap)、G0.1–G0.8、AllCorrect、S 的置换映射正确率、d0 损伤。
- 选择冻结记录:iso 与可比较状态、TEST 清单、DEV 上第 9.3 节的全部损伤与比较(含结论词)、D2c、G-D5(Spearman)、与 v1 对应步 a_q 的相等性(只报告)。
- TEST:28 个模型的汇总、Spill / FPR / EM、T1–T3、Acq_TEST 与匹配状态、全部 Gate M TEST 比较(含 97.5% 主比较与结论词)、TEST 上的 D2c、最终状态;st10 的 L6、L8 计数与 data-auditor 自己的计数一致。
- 预检:ST11 估算 E 的各项与总和(6.981143 小时 ≤ 10.5)、t_chk、t_F / t_L / t_A、显存核对。

## 主比较(TEST,t = 0.80,D1-diff,97.5% 区间;重算值,与记录一致)

| 比较 | 点估计 | 97.5% 区间 | 种子 101 / 202 / 303 | 结论词 |
|---|---|---|---|---|
| Δ(A−F) | −0.587717202836015 | [−0.629891400638482, −0.546855715663541] | −0.627700 / −0.465901 / −0.669551(都 < 0) | superior |
| Δ(L−F) | +0.259646678606375 | [+0.242757332418906, +0.276386822326843] | +0.421199 / +0.126289 / +0.231452(都 > m) | inferior |

m(D1-diff) = 0.05550618047445364。

## TEST 匹配验证(τ_TEST = 0.05;精确分数)

| t | Acq_TEST(F) | Acq_TEST(A) | A − F | Acq_TEST(L) | L − F | 状态 |
|---|---|---|---|---|---|---|
| 0.80 | 49/60 = 0.816667 | 1807/2160 = 0.836574 | 43/2160 = +0.019907 | 179/216 = 0.828704 | 13/1080 = +0.012037 | A、L 都 MATCHED |
| 0.70 | 1571/2160 = 0.727315 | 269/360 = 0.747222 | 43/2160 = +0.019907 | 311/432 = 0.719907 | −1/135 = −0.007407 | A、L 都 MATCHED |

## 其余 TEST 比较的结论词(全部为次要比较;重算与记录一致)

| 指标 | A−F 0.70 | A−F 0.80 | L−F 0.70 | L−F 0.80 |
|---|---|---|---|---|
| D1-all | superior | superior | inferior | inferior |
| D1-diff | superior(次要) | (主比较)superior | inferior(次要) | (主比较)inferior |
| D1-same | superior | superior | inferior | inferior |
| D2 | inconclusive | inferior | inconclusive | non-inferior |
| D1-books / D1-c4 / D1-wikitext | 无结论词(逐领域指标) | 同左 | 同左 | 同左 |

D2 的资格为 QUALIFIED(Gate D 的 D2 条件都满足),因此 D2 比较有结论词。D2c 只报告、无结论词:ΔD2c(A−F) seed-average 为 0.70:0.05375,0.80:0.0675;ΔD2c(L−F) 为 0.70:0.023333,0.80:0.013333。

## 最终状态

Gate D PASS(D2 QUALIFIED),Gate 0 PASS,T1–T3 PASS,主比较族两个比较都有结论词:**最终状态 PASS**,结论词 A−F superior、L−F inferior(与 `test_evaluation_result.json: final` 一致)。按 v1 阶段 B 裁决第 1 项:PASS 表示实验得到了有效的比较结果，不表示任何方法更优。L−F 的比较不是在相同调参预算下得到的(协议第 1 节 Non-claims)。

## 未重算、只核对存在或一致性的项(实测量,不能由逐单位值推出)

计时(wall_seconds、event_seconds、t_ev、t_load、t_reload、G)、显存峰值、`state_sha256`(只核对各记录之间相互一致、TEST 模型与 run 记录一致)、Z0 的逐张量相等(`parameters.all_equal`)、数据文件的哈希(与 manifest 参考值比对)、L1–L8 的 DEV 计数(核对都在上限内)、GPU 试跑记录(核对设备全名与主机名与第 1 步一致、试跑 GPU 秒数等于其时钟段之和)。

## 发现的问题

- BLOCKER:无。
- MAJOR:无。
- MINOR-1:bootstrap 所用的 fact 顺序取自入库逐单位记录中问句行的顺序(`facts.jsonl` 不入库;DATA_MANIFEST 写明 dev_qa 为“fact order, then template order”)。用此顺序重算的全部 fact 级 CI 与记录逐项一致,因此两者一致;只登记为依赖说明。
- MINOR-2:调试时 `python3 -m py_compile` 在 `metrix/e1-v1b/audit/__pycache__/` 生成了一个 `.pyc`(被根目录 `.gitignore` 第 76 行忽略,不会进入提交)。按“不删除任何文件”的限制未删除;Executor 提交时只 add `audit/termination_check.formal.*`。
- 说明:data-auditor 的信任状态在 `metrix/CLAUDE.md` 第 10 节仍为“待验证”,本 PASS 按该节仅作参考。本次另在会话临时目录中对克隆的一个本地副本注入 7 处改动(CI 端点、a_q、D2 correct、Gate 0 CI、s_t、结论词),脚本全部检出(另检出工作区不干净),记录不在仓库中。
