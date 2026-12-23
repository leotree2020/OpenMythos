# E1-V1 重跑(第二次正式运行):终止前核对,第 1–9 步(data-auditor)

result: PASS_EARLY_STOP

| 项 | 值 |
|---|---|
| 依据 | RUNBOOK_A100_V1.md 第 6 节第 2 项;协议第 14 节;Owner 2026-12-04 的决定(metrix/e1-v1/tasks/E1V1_RERUN_STOP_OWNER_MESSAGE.md 第 4 项) |
| 运行环境 | Owner 租用的 Runpod 容器,主机名 `9bdf7762e697`;只用 CPU(系统 Python 3.12.3,只用标准库);未使用 GPU,未加载任何模型权重或分词器 |
| 核对用的克隆 | `git clone --branch metrix-e1-v1-protocol-v1 https://github.com/leotree2020/OpenMythos.git /root/metrix-run/auditor-clone-steps1-9` |
| 克隆的 HEAD | `0cbefbb6d0513b467e6758bd4c873d7b8f9f56c0`(与要求一致;克隆 `git status --short` 为空) |
| 脚本 | `metrix/e1-v1/audit/termination_check_steps1-9.py`(无辅助脚本;sha256 `e348e307b1a65824c061451b385d8e3b3aa3328fd40be7fb57f98fbeb1a1d5bc`) |
| 完整 stdout | `metrix/e1-v1/audit/stdout/termination_check_steps1-9.txt`(4794 行;sha256 `34c47570ac3514ffc15dea19b709a2ddd1c83e8ecfc92724681d5d012927a022`) |
| 命令 | `cd /tmp && python3 -I /root/OpenMythos/metrix/e1-v1/audit/termination_check_steps1-9.py /root/metrix-run/auditor-clone-steps1-9 > /root/OpenMythos/metrix/e1-v1/audit/stdout/termination_check_steps1-9.txt 2>&1`(退出码 0) |
| 独立性 | 不 import、不调用、不复制 `metrix/e1-v1/src/`、`run_v1.py` 或任何已有 audit 脚本;定义取自协议、四个冻结 JSON 与 RUNBOOK。只读克隆中的文件;未访问 `<work>`、`<inputs>`;脚本内置路径守卫,拒绝打开克隆以外的路径与任何 TEST 文件名 |

## 结果

| 项 | 数 |
|---|---|
| 比对项数 | **658,386** |
| 不一致数 | **0** |
| 清单缺项数 | **0** |
| NOT_PRODUCED | **5**(见下) |
| 未能复现(只能核对存在或一致性) | 9 条,均因所需数据或 checkpoint 只在 `<work>`,或为计时测量(见下);不计为不一致 |

分节(stdout 中每节末行的原文):

| 节 | 比对 | 不一致 |
|---|---|---|
| split:fact_id(320 = 240 learned + 80 unread,每 cell 30 + 10,learned/unread 互斥) | 6 | 0 |
| 第 3 步 n_dev_record.json | 5,952 | 0 |
| 第 4、6、8 步 21 条 run 记录(每个剂量点) | 614,700 | 0 |
| 第 4 步 gate_d_record.json | 18,783 | 0 |
| 第 5 步 margin_record.json | 18 | 0 |
| 第 7 步 gate0_record.json | 18,264 | 0 |
| 第 9 步 selection_freeze_record.json | 474 | 0 |
| 第 1 步 step1_record.json | 128 | 0 |
| 第 2 步 preflight_record.json | 51 | 0 |
| 清单与实验记录(不在上面各节内) | 10 | 0 |

## 重算了什么(全部从入库的逐单位值)

- **逐单位**:每个评测(N、21 条 run 的全部剂量点共 102 个、G-D4 重载评测、G0.8 三次第二评测)的每道 QA、TRAIN 闭卷、D2 题,由 4 个分数与正确选项序号重算 prediction、correct(并列判错)、top2_gap;每条 fact 的 Score、CB、AllCorrect;各评测的单位顺序、id 与正确选项序号与 N 完全相同。
- **汇总**:每个剂量点的 Acq(learned、各 stratum)、Acc unread(各 stratum)、Acc_CB、AllCorrect、FPR、Spill(精确分数);D1-all / D1-diff / D1-same / D1-books / D1-c4 / D1-fineweb / D1-wikitext 的 dNLL 与 PPL_degradation%;Acc_D2 与 D2;S 的置换映射正确率。N 的 levels、G0.3 各值、Acc_D2(221/400)。
- **训练记录**:每一步的批次等于 `rng_rule(TRAIN_SEED, "order:<k>")` 的全排列切片(F/L/A/S/Z0/P+ 240 行、batch 8;Y 480 行、batch 16);学习率为 30 步 warmup 后常数;A 的锚文档为 (4s+i) mod 512;每个剂量点的累计事实 token、6·P·T、A 的锚文本 token 与 8·P·T;第 6.7 节的 checkpoint 保存规则(保存与否、`6.7 t=` 原因、F@d0/S/Y/P+/Z0 的 always);finite 标志。
- **Gate D**:Z0 三个种子对 N 的逐单位最大差、预测差、units、satisfied;Z0 与 P+ 的 per_unit d、e(各 1,200 个);Z0、P+ 的 D1-all / D1-diff / D1-same / D2 每个种子与 seed-average 的点估计与 95% CI(32 次 bootstrap,按协议第 8 节与记录的 purpose、BOOTSTRAP_SEED 独立实现)、seed_spread;G-D4 的逐单位比较与 state_sha256;σ_N 四项(bootstrap 样本标准差)与 level、m;G-D1 至 G-D4、d1/d2 各条件、gate_d_status = PASS、d2_status = QUALIFIED、st14 = false。
- **margin**:m = 2σ_N(四项);输入记录 sha256 等于输入提交 `5dc05a23` 下 gate_d_record.json 的 sha256,且与 HEAD 下的文件相同;输入提交是 HEAD 的祖先;margin 提交是加入 runs/F-seed101.json 的提交的祖先(ST15 顺序)。
- **Gate 0**:G0.1–G0.9 各值;F-N、S-N、Y-N、Spill-F/S/Y 每个种子与 seed-average 的 point_exact、point 与 95% CI(24 次 bootstrap);G0.8 三个 checkpoint 的逐单位比较;AllCorrect_DEV;S_own_mapping;d0_damage(F、S、Y 每个种子与平均);各条件与 gate0_status = PASS;ST3 未触发。
- **选择冻结**:九条曲线 90 个 Acq;每个 (方法, 种子, t) 按第 6.4 节(精确分数)重算 j*、NOT_REACHED 及原因字符串、括号端点(acq、dose_index、passes、state_sha256 取自 run 记录)、w 与 w_float;每个 (方法, t) 的状态与 comparable(全部 9 个为 NOT_REACHED);DEV 比较 42 项与损伤 63 项全部 NOT_REACHED、结论词 null;test_checkpoints = [];margins、d2_status;G-D5 的 99 个模型名、198 个值与 Spearman(平均秩)。
- **第 1 步**:9 个非 TEST 文件的规范化哈希等于 DATA_MANIFEST 参考值;facts / pilot_facts / anchor 内容哈希等于协议值;输入来源与分词器 sha256;32 个模板按 SPLIT_MANIFEST 的归一化重算 normalized、normalized_sha256 与 template_set_sha256(= 协议 2.4 的值);**L1(0)与 L2(0.2)由模板独立重算**;L1–L8 的 within_limit 与 result;冻结提交 `9a19e70e` 下协议与四个 JSON 的 sha256 等于记录值且与 HEAD 的文件相同。
- **第 2 步**:t_F、t_L、t_A(第 2–20 步均值)、ST11 公式 E = 7.240048546280276 小时(各项系数与值)、界限 7.875、exceeds = false、显存检查。

## NOT_PRODUCED(逐条;不算缺项)

原因均为:Owner 未批准 TEST(metrix/e1-v1/tasks/E1V1_RERUN_STOP_OWNER_MESSAGE.md)。均为未执行的步骤(第 10–12 步),不是停止所在步骤的部分执行。

1. `metrix/e1-v1/results/st10_record.json`(counts, files, exclusions)— 第 10 步
2. `metrix/e1-v1/results/test_evaluation_result.json`(summaries, units, values, iso_test, comparisons, final)— 第 11 步
3. `metrix/e1-v1/results/test_details/`(TEST 逐单位值)— 第 11 步
4. `metrix/e1-v1/results/test_evaluation_marker.json`(TEST 标记)— 第 11 步
5. 第二份实验记录 `metrix/e1-v1/results/experiment_record_*.json`(第 10–12 步,template)— 第 12 步

克隆中确认上述 1–4 不存在;实验记录只有 `experiment_record_steps1-9_20261204T021733Z.json` 一份。`audit/termination_check.*`(result)一项由本次写出的三个文件满足(本文件首行为 `result:`)。

## 未能复现的项(只核对存在或一致性;不计为不一致)

1–3. `gate_d_record.json: z0.{101,202,303}.parameters`(torch.equal 逐张量,all_equal = true,311 个张量):需要 `<work>` 中的 checkpoint 张量,本核对禁止加载权重。只核对了字段存在;state_sha256 等于 N 的(只报告项)已核对。
4. 第 1 步数据文件的哈希:数据文件只在 `<work>`;只核对记录值等于冻结的参考值。
5. 第 1 步 L3a–L8 的 DEV 计数:需要 `<work>` 中生成的数据;只核对记录值、上限与 within_limit(L1、L2 已由模板独立重算)。
6–9. 预检计时 G、t_ev、t_load、t_reload:GPU 上的计时测量;只核对存在及其在 ST11 公式中的使用。另:各 run 与剂量点的 wall_seconds 为计时,只核对有限且 > 0。

bootstrap 的全部 CI(Gate D 32 项、σ_N 4 项、Gate 0 24 项)在不复用 Executor 代码的情况下都在 1e-12 内复现,没有因实现差异而无法复现的项。

## 检出能力的自查(不入库)

在会话临时目录用一个包装脚本在内存中埋入 4 个错误(P+ D1-diff 平均 CI 下界 +1e-10;iso F/0.80/101 的 w;A-seed202 一道题的 correct;Y-N:202 的 ci_high),本脚本 4/4 检出、结果为 FAIL。未修改任何记录。

## 结论

**PASS_EARLY_STOP**。理由:克隆 HEAD 为 `0cbefbb6…`;第 1–9 步 reported_values 所列文件与字段全部存在(缺项 0);从入库逐单位值独立重算的 658,386 项与记录全部一致(不一致 0);第 10–12 步的 5 项按 Owner 的决定列为 NOT_PRODUCED。

需要 Review Gate 注意的事项(按防范对象原文判定,均不是 BLOCKER,登记为 MINOR):

- M1:RUNBOOK 第 6 节的 `PASS_EARLY_STOP` 是为“带停止码的停止”规定的;本次在第 9 步之后结束的原因是 Owner 不批准 TEST 的决定,不是停止码。Executor 的 `run_v1.py termination-check` 自检因此为 `RESULT: FAIL`(`results/command_output/termination_check_20261204T075005Z.txt`)。本核对按调用指令与 Owner 消息第 4 项把第 10–12 步的项列为 NOT_PRODUCED;这种情形是否按早停读,由 Review Gate 确认。
- M2:RUNBOOK 第 6 节第 2 项规定的正式核对文件名为 `audit/termination_check.formal.{py,txt,md,json}`;本次调用指定了 `termination_check_steps1-9.*` 三个文件且不写 json,因此未写出 `termination_check.formal.json`。文件名同样匹配冻结的 `audit/termination_check.*`。
- M3:Z0 的逐张量相等(G-D1 的一部分)与第 1 步的 L3a–L8 计数在仓库中无法重算(需要 `<work>`),这是协议第 14 节“只从仓库得到”的固有限制,不是本次运行的缺陷。
