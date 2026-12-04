# METRIX · E1-V1B · PROTOCOL v1b(草案)

| 字段 | 值 |
|---|---|
| Task ID | METRIX-E1-V1B 协议撰写 Task Order V1.0(`tasks/E1V1B_PROTOCOL_TASK_ORDER_V1.md`;Owner 2026-12-04 批准) |
| 状态 | **AWAITING_REVIEW_GATE**(草案,未冻结;不写 PROTOCOL_FROZEN,不打标签) |
| 本文件的性质 | **对 v1 协议的修订**。v1 协议 = `metrix/e1-v1/METRIX_E1V1_PROTOCOL.md`,冻结提交 `9a19e70e1bc16130368caa00bd1bf6fbc126bc8c`,文件字节 SHA-256 `df710d1c7ccf3acba4b2ae25df0a0c5f8a07d3cd8d1c02f3de65eae3c40a504e`(`metrix/e1-v1/PROTOCOL_FROZEN`;该文件在 `a8de7a43` 与冻结提交之间没有改动,`reports/authoring/copied_json_sha256.txt`)。本文件按 v1 的节号逐节写明「沿用 v1 第 X 节,不变」,或给出替换后的完整条文,或引出被替换的 v1 原句(「v1 原句:「…」」)并给出替换后的句子(「替换为:「…」」)。本文件没有写到的 v1 文字一律不变 |
| 执行所需 | 本文件;v1 协议(冻结提交下的字节);同目录四个 JSON:`DATA_MANIFEST.json`、`SPLIT_MANIFEST.json`、`DAMAGE_MANIFEST.json`(从 v1 原样复制,第 0 节“三个复制的 JSON 与 TARGET_SPACE.json”)与 `TARGET_SPACE.json`(取代 v1 的 `DOSE_SPACE.json`);第 0 节固定的外部来源 |
| 本文件不包含 | 任何训练、评测结果或结论;任何 TEST 数据。v1 的 DEV 结果只用于设计,用在哪里见第 V 节 |
| 记号 | “v1 第 x 节” = v1 协议第 x 节;v1 条文中的“沿用 Pilot 第 x 节”“解释 Bn”照 v1 的记号读。本文件的节号、步号与 v1 相同;新增的内容编为第 R 节、第 V 节、第 6.9 节、第 10 节第 T 步与第 7a 步、ST20。沿用的 v1 条文中的节号与步号指本文件的同号节与步,只有一个例外:沿用的 v1 条文中引用 v1 第 15、17 节的(例如 v1 第 7.2 节 D2 一段的“第 15 节第 2 项”,即 D2 数据集为 MMLU 的冻结决定),指 v1 的第 15、17 节(本版这两节的内容不同)。沿用的 v1 条文中“本次 E1-V1”(第 13 节 ST9、ST15)指本次实验 METRIX-E1-V1B;其余“E1-V1”“V1”指 v1 定义、本版原样沿用的数据、种子与设计(例如 fact_id 前缀 `E1V1-`、`DATA_SEED`),不变。沿用的 v1 条文中作为**理由**引用 v1 第 6.3 节的换算或估计、或使用“夹逼”“剂量点”等 v1 术语的句子(v1 第 7.5 节“阈值的理由”中“第 6.3 节的换算”、第 9.4 节主比较族理由中“按第 6.3 节的估计三种方法都最可能被夹逼”)指 v1 第 6.3、6.4 节的原文,作为理由的记录保留,不是本版的规则 |
| 待决字段 | 两项,见第 15 节:GPU 累计时间上限 H;学习量检查耗时 t_chk 的规划值。草案给出估算值与建议值;其余数值都已给出 |

**路径约定**(替换 v1 文件头之后的一句;第 1 项)。v1 原句:「路径约定:本文件中的 `results/…`、`approvals/…`、`audit/…`、`reviews/…` 均相对于 `metrix/e1-v1/`。」替换为:「路径约定:本文件新写的条文中的 `results/…`、`approvals/…`、`audit/…`、`reviews/…`、`gpu_trial/…`、`reports/…`、`tasks/…` 均相对于 `metrix/e1-v1b/`。沿用的 v1 条文中的相对路径:指本版执行时产生的记录的(`results/…`、`approvals/…`、`reviews/…`、`audit/termination_check.*`)相对于 `metrix/e1-v1b/`;指 v1 冻结提交 `9a19e70e` 中已存在的文件的(例如 `reports/authoring/v1_data_check.py`、`reports/authoring/d2_dataset_metadata.txt`、`tasks/E1V1_FREEZE_OWNER_MESSAGE.md`、`audit/stdout/a5_damage.txt`)相对于 `metrix/e1-v1/`。写明 `metrix/e1-v1/` 或 `metrix/e1-pilot/` 的路径指 v1 或 Pilot 的文件。」

## R. 修订总表(相对 v1 的全部改动;“项”指 Task Order 第三部分的编号)

| 节 | 处理 | 项 |
|---|---|---|
| 文件头、路径约定 | 替换 | 1 |
| V(新增) | v1 的 DEV 结果在本版设计中的使用 | Task Order 第二部分第 3 条 |
| 0 | Git 出处替换;种子加 404、909;环境一句替换;新增“三个复制的 JSON 与 TARGET_SPACE.json”一段;其余沿用 | 1、2(JSON)、3、6、7 |
| 1 | Non-claims 一句替换、末尾加一句;其余沿用 | 2、3 |
| 2、3 | 沿用,不变 | — |
| 4 | 表替换(L 的配置与各 arm 的用途);“配置的理由”三句替换;其余沿用 | 2、3 |
| 5 | “学习水平”一句替换;“评测内容与时机”表替换;其余沿用 | 2、4 |
| 6.1、6.2 | 沿用,不变 | — |
| 6.3、6.4、6.7 | 替换(学习量检查、s_t、超调容差、S_max、checkpoint) | 2 |
| 6.5 | 替换(去掉 w) | 2f、2g |
| 6.6 | 替换 | 2、3 |
| 6.8 | 替换(选择冻结记录) | 2h、3 |
| 6.9(新增) | L 的配置选择 | 3 |
| 7.1 | 追加 D2c 一条;其余沿用 | 4 |
| 7.2–7.4、7.6 | 沿用,不变 | — |
| 7.5 | G-D5 的模型集合一句替换;其余沿用 | 2 |
| 8 | D1 一条中的括注替换;其余沿用 | 2f |
| 9.1 | G0.9 一行替换;ST19 括注替换;其余沿用 | 2、3 |
| 9.2、9.4、9.5 | 沿用,不变 | — |
| 9.3 | 末段一句替换;追加 D2c 的报告 | 2、4 |
| 9.6 | NOT_REACHED 的定义替换;新增 EXCLUDED;BLOCKED 加 ST20 | 2、3、7 |
| 9.7 | 第 3 条替换 | 5 |
| 10 | 替换(新增第 T 步、第 7a 步;第 1、2、6、8、9、11 步改写;第 2 步写入 v1 的解释 V1-I34,第 11 步写入 V1-I35) | 2、3、6、7、9 |
| 6.3、10、11、12(派生) | **F@d0 的 3 次单独训练**(330 步,不做学习量检查;第 10 节第 6 步改写;训练次数 21 → 26):第 1 项(Gate 0 沿用 v1,含 F@d0 = 11 遍)与第 2d 项(主实验到 0.90 即停)同时成立的结果,不是 9 项中单列的一项;请 Review Gate 确认 | 1、2d(派生) |
| 11 | 替换(训练长度、顺序、学习量检查、停止、训练次数) | 2、3 |
| 12 | 替换(硬件、H、估算、ST11 公式、试跑耗时) | 6、7 |
| 13 | ST7、ST9、ST11、ST12(2)、ST17、ST19 改写;新增 ST20;其余沿用 | 1、3、6、7、8 |
| 14 | 替换(入库文件、报告清单、提前结束时的终止前核对) | 8(报告清单的位置:二.2) |
| 15 | 替换(待决字段) | 6 |
| 16 | 末句替换;其余沿用 | 1、9 |
| 17 | 替换(本版的变更记录) | 1 |

## V. v1 的 DEV 结果在本版设计中的使用(新增)

**v1 的状态与 TEST**。v1 的正式运行(第二次,2026-12-04)结束于第 9 步:Gate D PASS、Gate 0 PASS,全部 (方法, t) 为 NOT_REACHED(`metrix/e1-v1/results/selection_freeze_record.json: comparable`,`test_checkpoints` 为空),Owner 决定不生成 TEST(`metrix/e1-v1/tasks/E1V1_RERUN_STOP_OWNER_MESSAGE.md`),状态 NOT_TESTED。v1 的 TEST **从未生成**:终止前核对把 `st10_record.json`、`test_evaluation_result.json`、`test_details/`、`test_evaluation_marker.json` 列为 NOT_PRODUCED,并确认 `<work>` 下没有 TEST 文件(`metrix/e1-v1/audit/termination_check_steps1-9.md`;`metrix/e1-v1/results/command_output/work_listing_20261204T075022Z.txt`)。本版**沿用同一份 TEST 划分**:TEST 文件的来源、生成规则与种子都沿用 v1(第 2.8、7.2 节不变),第 10 步生成的 TEST 就是 v1 本应生成的那一份;它没有被生成、读取或评测过。

**依据 v1 DEV 结果设计的四处**(只有这四处;脚本与完整输出:`audit/v1_curves_selfcheck.py`、`audit/v1_curves_selfcheck.txt`,输入为 v1 重跑入库的 9 条曲线 `metrix/e1-v1/results/runs/{F,L,A}-seed{101,202,303}.json` 的 90 个 Acq 与逐单位值):

1. **检查间隔 c = 3 与超调容差 0.05**(第 6.3、6.4 节)。v1 相邻剂量点之间 Acq 的最大上升量:F 0.3167(19/60;种子 202,第 3→4 遍,30 步,折合每 3 步 0.0317);A 0.2771(133/480;种子 202,第 3→4 遍,30 步,每 3 步 0.0277);L 0.5229(251/480;种子 202,第 16→23 遍,210 步,每 3 步 0.0075;L 每 3 步的平均上升量最大为 0.0093,种子 101,第 4→6 遍,60 步)。s_t 前一次检查的 Acq < t,所以超调量 Acq(s_t) − t 不超过最后 3 步的上升量;按 v1 最快的平均速率(0.0317 / 3 步)它小于 0.05,余量 0.0183(0.05 是该速率的 1.58 倍)。**局限**:v1 的剂量点最少相隔 30 步,没有 3 步间隔的数据,局部(3 步之内)的最大上升量不能由 v1 数据确定;v1 的曲线不单调(F 的 27 个区间中 9 个下降,最大降幅 0.1875;L 8 个,0.2938;A 5 个,0.1104),所以 3 步之内的变化可能大于平均速率。超调超过 0.05 时该种子按第 6.4 节记为 NOT_REACHED(OVERSHOOT),不外推、不改用其它 checkpoint。
2. **步数上限 S_max = 480 步(16 遍)**(第 6.3 节)。v1 中第一次 Acq ≥ 0.90 的遍数:F 三个种子为 8、6、6;**A 三个种子为 32、6、16**(种子 101 在 16 遍内没有达到);L(学习率 1e-3)三个种子在 32 遍内都没有达到。按 v1 的数据,A 在 t = 0.90 可能为 NOT_REACHED(种子 101);本版不为此调整 S_max(Task Order 第四部分第 2 项)。v1 只在剂量点上测量,剂量点之间是否更早越过 0.90 不知道。
3. **L 的候选学习率 {1e-4, 3e-4}**(第 6.9 节)。v1 的 L(学习率 1e-3,rank 32,常数学习率)三个种子 32 遍内的最大 Acq 为 0.4958、0.7104、0.5938,16 遍内没有种子越过 0.70,且有两个剂量点低于 N 的 0.2313(37/160;`metrix/e1-v1/results/n_dev_record.json: summary.acq`):种子 101 第 8 遍 0.2021、种子 202 第 16 遍 0.1875(`audit/v1_curves_selfcheck.txt` 第 A 部分)。本版不再沿用 1e-3,改为在两个较小的学习率中只按 DEV 学习量选择;候选值由 Task Order 规定。
4. **D2 诊断量 D2c**(第 7.1 节)。v1 的 DEV 评测上,训练后的模型在 D2 上集中预测同一个字母:N 预测最多的字母占 0.305;F 的 30 个剂量点中 9 个、A 中 19 个、L 中 29 个的最多字母占比 ≥ 0.5(最高 F 0.984、A 0.999、L 1.000;`audit/v1_curves_selfcheck.txt` 第 D 部分)。因此 D2 的下降可能部分来自字母先验的偏移,而不是作答能力的变化。D2c 在每个模型、每个划分上去掉字母的平均分后再判对错,只报告,不进任何门槛或结论。

**自查(Task Order 第四部分;数字可由 `python3 -I metrix/e1-v1b/audit/v1_curves_selfcheck.py` 复算,输出 `audit/v1_curves_selfcheck.txt`)**:

| 项 | 数字 | 出处 |
|---|---|---|
| 1. 相邻剂量点之间 Acq 的最大上升量、步数间隔、折合每 3 步的平均上升量 | F:0.3167(19/60),30 步,0.0317;L:0.5229(251/480),210 步,0.0075(L 每 3 步平均上升量的最大值 0.0093,在 60 步的区间上);A:0.2771(133/480),30 步,0.0277。三种方法每 3 步平均上升量的最大值 0.0317(F),超调容差 0.05 的余量 0.0183(1.58 倍)。局限:v1 剂量点最少相隔 30 步,没有 3 步间隔的数据,局部最大上升量无法由 v1 数据确定;曲线不单调(下降区间 F 9/27、L 8/27、A 5/27) | 输出第 B 部分;90 个 Acq 与 `summary.acq`、learned Score 的均值逐一相符(第 A 部分,不一致 0) |
| 2. A 三个种子第一次 Acq ≥ 0.90 的遍数 | 种子 101:32;种子 202:6;种子 303:16。种子 101 在 16 遍(480 步)内没有达到,A 在 t = 0.90 可能为 NOT_REACHED;不为此调整 S_max | 输出第 C 部分 |
| 3. 待决字段 | H;学习量检查耗时 t_chk 的规划值。估算值、建议值与理由见第 15 节;没有其它待决字段,没有未给数值的门槛 | 第 12、15 节;`reports/authoring/compute_estimate_v1b.txt` |

**v1 的结果不用于**:任何门槛、容差、margin 公式与 Gate D、Gate 0 的数值(全部沿用 v1 的冻结值);本版的 Gate D、margin 与 Gate 0 在本版的正式运行中重新测量,不沿用 v1 的测量值。第 12 节的耗时常数取自 v1 重跑的计时记录(不是 DEV 结果),只用于规划;正式运行的 ST11 用本版预检的实测值。F 与 A 的配置仍是 Pilot 选出的配置(第 4 节),与 v1 的结果无关。

## 0. 标识、出处与环境

**Git 出处**(替换 v1 第 0 节的“Git 出处”表;第 1 项):

| 项 | 值 |
|---|---|
| 实验名 | METRIX-E1-V1B;目录 `metrix/e1-v1b/` |
| 起点 | `leotree2020/OpenMythos` 分支 `metrix-e1-v1-protocol-v1` 的提交 `a8de7a438cdf2cbb0b205ee0fd64071091967ed2`(v1 重跑的最后一个证据提交) |
| 撰写分支 | `metrix-e1-v1b-protocol-v1` |
| 冻结标签名 | `metrix-e1-v1b-frozen`(冻结时由 Owner 推送;Executor 不推送标签) |
| 改动范围 | 只在 `metrix/e1-v1b/` 下新建文件;`metrix/e1-pilot/`、`metrix/e1-v1/` 与 `metrix/` 以外不改动。检查:`git diff --name-only a8de7a438cdf2cbb0b205ee0fd64071091967ed2 HEAD -- . ':(exclude)metrix/e1-v1b'` 的输出为空 |

**模型与输入约定**:沿用 v1 第 0 节,不变(含“D2 打分输入(新)”与“库版本”两行)。

**种子**:沿用 v1 第 0 节,不变。另加两个种子(第 3、7 项):`L_SELECT_SEED = 404`(第 6.9 节 L 的配置选择)与 `TRIAL_SEED = 909`(第 10 节第 T 步 GPU 试跑)。两者用于样本顺序 `rng_rule(<种子>, "order:<k>")` 与 LoRA A 矩阵 `rng_rule(<种子>, "lora_A:<module path>")`(purpose 字符串与 `DATA_MANIFEST.json: seeds.purposes` 的 `order`、`lora_A` 相同);不属于 `TRAIN_SEEDS`,不参与任何正式比较、门槛或结论。

**环境**:v1 原句:「所有模型训练与评测只在**一张 NVIDIA A100 80GB** 上执行;」替换为:「所有模型训练与评测只在**一张 NVIDIA A100 80GB**(PCIe 或 SXM4;第 12 节)上执行;GPU 试跑(第 10 节第 T 步)与正式运行在同一台机器上;」(第 6、7 项)。该段其余文字不变。

**哈希**、**“读取 TEST 数据”的定义**、**Pilot 解释的适用**:沿用 v1 第 0 节,不变(B1 的 s 与 B3 的 k 的范围见第 11 节表后的说明)。

**三个复制的 JSON 与 TARGET_SPACE.json**(新增一段;Task Order 第二部分第 2 条,第 1 项):

- `DATA_MANIFEST.json`、`SPLIT_MANIFEST.json`、`DAMAGE_MANIFEST.json` 从 v1 原样复制,文件字节 SHA-256 与 v1 冻结提交下的相同(`reports/authoring/copied_json_sha256.txt`):

  | 文件 | SHA-256(本目录 = v1 冻结提交 `9a19e70e` = `metrix/e1-v1/PROTOCOL_FROZEN`) |
  |---|---|
  | `DATA_MANIFEST.json` | `2a35d40c7192b4f8df2dfa765714340009070d9b3e4b750cee994ae78c3e6767` |
  | `SPLIT_MANIFEST.json` | `667943a503204d689dc7baef48583652b6947ad62694825995ac6a0d9d64a40b` |
  | `DAMAGE_MANIFEST.json` | `5a05e5e7ffef7829328f2edbed2c15d4a52f2d99c4052cf30ef57a4a672588cd` |

  执行中不改写(ST12)。
- 三个 JSON 中描述模型、分词器、种子、事实、名字生成、模板、候选、split、泄漏检查、锚文本、损伤评测集、哈希、统计、Gate D、margin 公式与比较词汇的字段,在本版中原样适用。
- 以下字段是 v1 的记录,在本版中不适用,以本文件与 `TARGET_SPACE.json` 为准:三个 JSON 的 `protocol`、`version`、`status`、`frozen`、`origin`;`DATA_MANIFEST.json: reported_values`(本版的报告清单为 `TARGET_SPACE.json: reported_values`,第 14 节);三个 JSON 中写为 `metrix/e1-v1/results/…`、`metrix/e1-v1/tasks/…` 等的记录路径(本版的记录在 `metrix/e1-v1b/` 下);`DAMAGE_MANIFEST.json: gate_d.G-D5.rule` 中 G-D5 的模型集合(本版第 7.5 节);`DATA_MANIFEST.json: seeds.purposes.order` 与 `anchor_text.schedule` 中 k、s 的范围(本版第 11 节表后的说明)。
- `DOSE_SPACE.json` 不复制,由 `TARGET_SPACE.json` 取代:方法与对照的配置、L 的配置选择、学习量检查、iso 规则、checkpoint 保存、训练契约、算力、GPU 试跑、D2c、最终状态、报告清单与待决字段。本文件与 `TARGET_SPACE.json` 不一致时以本文件为准。

## 1. 科学问题、Scope 与 Non-claims

“问题”“规划依据”“两个 Gate”“范围外”:沿用 v1 第 1 节,不变。

**Non-claims**:沿用 v1 第 1 节,只改一句、加一句。

- v1 原句:「另:结论只对第 4 节冻结的三个配置、第 6.3 节的剂量阶梯与本协议的事实类型成立,不推广到其它学习率、rank、λ 或训练长度。」替换为:「另:结论只对第 4 节的三个配置(L 的学习率为第 6.9 节选出的一个)、第 6.3 节的训练与检查规则(warmup 后常数学习率、每 3 步一次学习量检查、最多 480 步)与本协议的事实类型成立,不推广到其它学习率、rank、λ 或训练长度。」(第 2、3 项)
- 在 Non-claims 段末追加(第 3d 项):「L 的学习率是在两个候选中按 DEV 学习量选出的(第 6.9 节),F 与 A 没有对应的选择:L 在本版多经过一次只看学习量、不看损伤的选择,三种方法的调参预算因此不对称(第 4 节)。报告必须写明这一不对称;L−F 的比较结果不得表述为在相同调参预算下得到。」

## 2. 事实数据

沿用 v1 第 2 节(2.1–2.8),不变。

## 3. Split 与泄漏契约

沿用 v1 第 3 节,不变。

## 4. Arms 与对照

v1 第 4 节的表替换为下表(第 2、3 项;与 v1 不同的只有表头的出处、L 行的配置,以及 F、L、A、S、Y 的“用途”):

| Arm | 定义 | 配置(F、A、S、Y、Z0、P+ 为 v1 的冻结值;L 见第 6.9 节;`TARGET_SPACE.json`) | 用途 |
|---|---|---|---|
| N | 固定的 base 模型,不更新参数 | — | 学习量与损伤的基线 |
| F | 全部参数可训练,在 `train_F` 上训练 | learning rate 3e-5,weight decay 0.0 | 主实验(第 6.3 节);F@d0(Gate 0) |
| L | LoRA:base 冻结;适配器加在全部 28 层的 q_proj、k_proj、v_proj、o_proj、gate_proj、up_proj、down_proj;alpha = 2 × rank;dropout 0;B 初始为 0;A 的初始化为解释 B5(每个值 `r.uniform(-b, b)`,`b = 1/sqrt(in_features)`,`r = rng_rule(TRAIN_SEED, "lora_A:<module path>")`,逐行,float32) | learning rate 由第 6.9 节从 {1e-4, 3e-4} 中选出(两者都不合格时 L 为 EXCLUDED),rank 32,alpha 64,weight decay 0.0 | 主实验(第 6.3 节) |
| A | F 的损失加 λ · KL(p_base ‖ p_θ),公式、KL 的 token 加权平均、锚文档前不加特殊 token、t 从 2 起:**沿用 Pilot 第 4 节**;base 副本与训练模型在锚文本上的前向都在同一 bf16 autocast 下运行,logits 转为 float32 后做 log_softmax 与 KL(解释 B6) | learning rate 1e-4,λ = 1.0 | 主实验(第 6.3 节) |
| S | 在 `train_S` 上训练,使用 F 的配置与训练契约 | 同 F | Gate 0(G0.6、T2),只训练到 d0 |
| Y | 在 `train_Y` 上训练,batch 16,使用 F 的配置与训练契约 | 同 F | Gate 0(G0.7、T2),只训练到 d0 |
| Z0 | 阴性对照:F 的完整训练流程(数据、优化器步、梯度裁剪、checkpoint 保存与重载、哈希),learning rate 0 | learning rate 0,weight decay 0,2 遍 | Gate D(G-D1) |
| P+ | 阳性对照:F 的训练流程,Pilot F6 的数值 | learning rate 1e-4,weight decay 0.1,11 遍 | Gate D(G-D3、G-D4) |

**配置的理由**:沿用 v1 第 4 节,只替换前三句(第 3 项)。v1 原句:「每种方法只用一个配置,即 Pilot 在同一搜索预算(每种方法 6 个配置、同一 DEV 选择规则)下选出的配置(`metrix/e1-pilot/results/selection_freeze_record.json: selected` = F3、L6、A5;数值见 `metrix/e1-pilot/SEARCH_SPACE.json`)。三种方法的调参预算相同(都是 Pilot 的 6 个配置),选择规则相同且只看学习量(DEV 准确率),不看损伤;E1-V1 不再调参。因此 Gate M 中没有按损伤挑选配置的步骤(第 6.6 节)。」替换为:「F 与 A 各用一个配置,即 Pilot 在同一搜索预算(每种方法 6 个配置、同一 DEV 选择规则)下选出的配置(`metrix/e1-pilot/results/selection_freeze_record.json: selected` = F3、A5;数值见 `metrix/e1-pilot/SEARCH_SPACE.json`),与 v1 相同。L 不再沿用 Pilot 选出的 L6(学习率 1e-3):v1 中它在 3 个种子上基本没有学会(第 V 节第 3 项);本版按第 6.9 节在 {1e-4, 3e-4}(rank 32)中只用 DEV 学习量(种子 404)选出一个学习率。因此调参预算不对称:F、A 是 Pilot 的 6 个配置;L 是 Pilot 的 6 个配置加本版的 2 个候选(v1 的 L6 结果决定了候选的范围),F 与 A 没有对应的选择(第 1 节 Non-claims)。全部选择规则都只看学习量(DEV 准确率),不看损伤,因此 Gate M 中没有按损伤挑选配置的步骤(第 6.6 节)。」该段其余文字(P+、Z0 的理由)不变。

“S、Y 不单独调参(沿用 Pilot 第 4 节)。不得新增 arm、机制或阶段。”:沿用,不变。

## 5. 事实指标

第一段(“沿用 Pilot 第 5 节”起)沿用,不变。

**学习水平**:v1 原句:「m 为一个具体的模型(某方法、某种子、某剂量点的 checkpoint)」替换为:「m 为一个具体的模型(某方法、某种子、某一训练步的模型)」(第 2 项)。该句其余文字不变。

**评测内容与时机**:v1 的表替换为下表(第 2、4 项):

| 评测 | 内容 |
|---|---|
| 学习量检查(主实验与第 6.9 节 L 选择的训练中,每 3 步一次;第 6.3 节) | 只算 `Acq`:DEV-QA learned(240 条 fact 的 480 问 × 4 候选)。不做 DEV-QA unread、TRAIN 闭卷、D1、D2、EM |
| DEV 评测(主实验的每个 s_t、F@d0、N、S、Y、Z0、P+;G-D4、G0.8 的复评) | DEV-QA(learned 与 unread,640 问 × 4 候选)、TRAIN 闭卷(240 × 4)、D1 DEV、D2 DEV;D2c 由 D2 的字母分数算出(第 7.1 节)。不做 EM(EM 只在 TEST 评测中做,见下) |
| S 的置换映射正确率(S 在 d0) | 沿用 Pilot 第 8 节“只报告”一项:S 在它自己的置换映射上的 DEV 与 TRAIN 闭卷正确率 |
| TEST 评测(第 10 节第 11 步) | TEST-QA(960 问 × 4)、EM(TEST-QA 的 960 问)、AllCorrect、FPR;N 另做 TRAIN 闭卷(T3);选择冻结记录 TEST 清单中的 s_t checkpoint 与 N 另做 D1 TEST、D2 TEST(第 6.8 节),D2c 由其字母分数算出 |

## 6. iso-acquisition 设计

### 6.1、6.2

沿用 v1 第 6.1、6.2 节,不变(学习水平为第 5 节的 `Acq`;比较点 t ∈ {0.70, 0.80, 0.90})。

### 6.3 训练与学习量检查(替换 v1 第 6.3 节;第 2a、2b、2d 项)

- **主实验**:F、L、A 各 3 个训练种子(101、202、303),每个 (方法, 种子) 一次训练,共 9 次(L 为 EXCLUDED 时 6 次,第 6.9 节)。配置见第 4 节;学习率在前 30 步从 0 线性升到峰值,之后**保持不变**(warmup 沿用 v1);batch 8,每遍 30 步;样本顺序 `rng_rule(TRAIN_SEED, "order:<k>")`。
- **学习量检查**:每训练 c = 3 步做一次,在第 q 步的优化器更新之后,q ∈ {3, 6, 9, …, 480}。检查只计算 `Acq = Acc(DEV-QA, learned)`(480 问 × 4 候选,第 5 节的打分方式),不做 D1、D2。检查在 `model.eval()`、`torch.no_grad()`、FP32、不用 autocast 下进行,不改变参数、梯度、优化器状态与任何随机流,检查后回到训练模式继续(与 v1 剂量点评测的规则相同)。记第 q 步检查的值为 a_q(精确有理数,第 6.4 节第 9 条)。
- **s_t 的保存与完整 DEV 评测**:某次检查第一次使 a_q ≥ t(t ∈ {0.70, 0.80, 0.90})时,在该步保存 checkpoint(第 6.7 节),并在该 checkpoint 的模型上当场做一次完整的 DEV 评测(第 5 节的 DEV 评测内容,含 D1、D2;不改变训练状态)。一次检查同时第一次越过多个 t 时,同一个 checkpoint 与同一次完整 DEV 评测用于这些 t。
- **停止**:出现 a_q ≥ 0.90 的第一次检查(及其保存与完整 DEV 评测)之后停止训练;否则在步数上限 **S_max = 480 步(16 遍)** 的检查之后停止。480 是 3 的倍数,最后一次检查恰在第 480 步。
- **d0 与 F@d0**(Gate 0 的数值沿用 v1):d0 = 11 遍 = 330 步。F@d0 是 F 的 3 次单独训练(种子 101、202、303;F 的配置与训练契约;训练 330 步;不做学习量检查),在第 330 步结束时当场做一次完整 DEV 评测并保存 checkpoint;用于 G0.4、G0.5、G0.8、T1 与 ST3。S、Y 训练到 d0,P+ 训练 11 遍,Z0 训练 2 遍(沿用 v1 第 4、11 节)。理由:主实验的 F 在第一次 Acq ≥ 0.90 时就停止(v1 中 F 在第 6–8 遍越过 0.90,第 V 节第 2 项),不一定训练到 d0,所以 Gate 0 用单独的 F@d0 训练;F@d0 的定义(配置、种子、样本顺序、步数)与 v1 中 F 在 d0 的模型相同。d0 = 11 遍的理由沿用 v1 第 6.3 节“d0”一条(其中的“按遍”换算见 v1 第 6.3 节“为什么预计能覆盖 0.70–0.90”一条,该条在本版只作理由的记录)。
- **种子**:每种方法 3 个训练种子,每个种子一条学习量曲线;s_t 按种子分别确定(第 6.4 节),比较时先对种子取平均(第 8 节)。
- **计算量的匹配与记录**(替换 v1 的“计算量匹配(Amendment F)”一条):F、L、A 相同的是:每种方法一个配置(L 的配置由第 6.9 节选出);warmup、常数学习率、batch、样本顺序规则、检查间隔与 S_max;每一步读入的事实文本规则(8 条陈述句)。不相同的是:各方法、各种子到达同一 t 的步数不同,所以在 s_t 处读过的事实 token 数不同——本设计在相同的学习水平上比较,不在相同的训练量上比较;L 只训练适配器(rank 32 时约 3,486 万参数),前向参数量略大;A 每步另有 4 篇锚文档的前向(base 与训练模型)和反向。每次学习量检查与每个 s_t 记录累计的事实 token、锚文本 token、步数、FLOPs 与 wall-clock(算法见第 11 节表后),报告按 (方法, 种子, t) 列出 s_t 处的这些量。

### 6.4 iso 点的确定规则(替换 v1 第 6.4 节;第 2b、2c、2d、2e、2f 项)

记方法 X、种子 s 的主实验训练中各次检查的值为 a_q(q = 3, 6, …,直到停止)。对每个比较点 t:

1. **s_t** = 满足 a_q ≥ t 的最小 q。
2. **NEVER**:训练到 S_max(第 480 步的检查)仍没有 a_q ≥ t → 该种子在 t 为 NOT_REACHED,原因 NEVER。
3. **超调容差**:τ_OS = 0.05。若 a_{s_t} − t > 0.05 → 该种子在 t 为 NOT_REACHED,原因 OVERSHOOT。s_t 的 checkpoint 照常保存、照常做完整 DEV 评测,数值照常记录与报告,不参与比较,不改用其它 checkpoint。理由与局限:第 V 节第 1 项。
4. **合格**:其余情形该种子在 t 为 REACHED,所用模型为 s_t 的 checkpoint(记为 X_s@s_t)。
5. **方法层面**:3 个种子在 t 都是 REACHED,方法 X 在 t 才可比较;否则 X 在 t 记为 NOT_REACHED,不参与 t 的任何比较,不得外推,不得用其余种子代替(沿用 v1 第 6.4 节第 4 条)。L 为 EXCLUDED(第 6.9 节)时,L 在每个 t 都记为 NOT_REACHED。
6. **损伤值(没有插值)**:种子 s 在 t 处的任何逐单位的量 v(一个 D1 窗口的 d,一道 D2 题的 e,一条 fact 的 Score)取 X_s@s_t 上的值:v_t = v(X_s@s_t)。方法 X 在 t 的损伤 = 3 个种子在各自 s_t 的 checkpoint 上的损伤的平均(逐单位先对 3 个种子取平均,再 bootstrap;第 8 节)。没有插值权重 w;v1 中 “(1 − w) · lo + w · hi” 的各处由本条、第 6.5 节与第 8 节的完整条文取代。
7. **只用 DEV**:s_t、NEVER 与 OVERSHOOT 只由学习量检查的 DEV-QA learned 学习量决定;损伤的数值不参与。
8. **检查值与完整评测值**:第 1–4 条只用检查的值 a_q。s_t 处完整 DEV 评测重新算出的 `Acc(DEV-QA, learned)` 与 a_{s_t} 并列记录;两者之差只报告,不用于任何判定(两次打分的批次组成可能不同)。
9. **算术**(替换 v1 第 6.4 节第 2a 条):a_q、Acq 与 TEST 学习量按精确有理数计算(`fractions.Fraction`:每条 fact 的 Score 为答对问句数 / 问句数,Acc 为 Score 之和 / fact 数);t、τ_OS、τ_TEST 取 `Fraction("0.70")`、`Fraction("0.80")`、`Fraction("0.90")`、`Fraction("0.05")`、`Fraction("0.05")`;第 1–5 条与第 6.5 节的比较都用精确有理数完成。a_q 是 1/480 的整数倍,t 与 t + 0.05(336/480、384/480、432/480 与 360/480、408/480、456/480)也是,所以比较没有舍入问题。逐单位的浮点量(窗口 NLL、D2 字母分数、`d`)的种子平均按第 8 节,用 IEEE 双精度。

### 6.5 TEST 上的匹配验证(替换 v1 第 6.5 节;第 2f、2g 项)

对每个可比较的 (X, t),TEST 学习量 `Acq_TEST(X, t)` = 3 个种子的 `Acc(X_s@s_t, TEST-QA, learned)` 的平均(精确有理数)。比较 X−F(X ∈ {L, A})在 t 处:若 |Acq_TEST(X, t) − Acq_TEST(F, t)| > **τ_TEST = 0.05**,该比较记为 MATCH_FAILED,其损伤差照常计算并报告,但标为 MATCH_FAILED,不给结论词,不作解释。τ_TEST 的数值与理由沿用 v1 第 6.5 节(Pilot 中 L、A 与 F 从 DEV 到 TEST 的 seed-average 学习量变化之差最大为 0.040;0.05 容纳这种程度的 DEV→TEST 差异,同时小于比较点间距的一半)。

### 6.6 防止选择偏差(替换 v1 第 6.6 节;第 2、3 项)

本协议**不按损伤选择**:F、A 各只有一个预先固定的配置(第 4 节);L 的学习率按第 6.9 节只用 DEV-QA learned 的学习量在两个候选中选出,不看任何损伤;s_t 只按 DEV-QA 的学习量确定(第 6.4 节第 7 条)。因此 DEV 上不存在“挑损伤最小者”的步骤。L 的选择带来的调参预算不对称见第 1 节 Non-claims 与第 4 节。另外,损伤的 DEV 部分与 TEST 部分文档或题目不相交(第 7.2 节);L 的选择结果与 iso 点(每个 s_t 与其 checkpoint 的 `state_sha256`)写入选择冻结记录之后才生成 TEST;TEST 上的比较只用 TEST 的损伤评测集。

### 6.7 checkpoint 的保存规则(替换 v1 第 6.7 节;第 2b 项)

主实验的每个 (方法, 种子):每个出现了的 s_t 保存一个 checkpoint 并计算 `state_sha256`(含原因为 OVERSHOOT 的 s_t;一次检查同时越过多个 t 时只保存一个)。另外总是保存:F@d0 的 3 个 checkpoint(G0.8、T1)、S 与 Y 的最终 checkpoint、P+ 的最终 checkpoint、Z0 的最终 checkpoint。第 6.9 节 L 选择的训练不保存 checkpoint。L 的 checkpoint 只保存适配器参数与所用 base 的 `state_sha256`;F、A、S、Y、P+、Z0 保存完整的 FP32 `state_dict`。每次保存之前按 ST18 检查磁盘。不删除任何 checkpoint。

### 6.8 选择冻结记录(替换 v1 第 6.8 节;第 2h、3 项)

第 10 节第 9 步提交 `results/selection_freeze_record.json`,内容:

1. L 的配置选择结果(第 6.9 节):两个候选各自第一次 a_q ≥ 0.90 的检查步或“未出现”,选出的学习率或 EXCLUDED。
2. 每个 (方法, 种子, t):状态 REACHED 时,s_t、a_{s_t}(检查值,精确分数)、s_t 处完整 DEV 评测的 `Acc(DEV-QA, learned)`、checkpoint 的 `state_sha256`;状态 NOT_REACHED 时,原因(NEVER、OVERSHOOT、EXCLUDED),原因为 OVERSHOOT 时另记 s_t、a_{s_t} 与 `state_sha256`。
3. 每个 (方法, t) 的可比较状态。
4. TEST 要评测的 checkpoint 清单:每个可比较的 (方法, t) 的 3 个种子的 s_t checkpoint,去重;每项写明运行名、方法、种子、s_t、对应的 t 与 `state_sha256`。不可比较的 (方法, t) 的 checkpoint 不列入(与 v1 实现阶段经 Review Gate 接受的解释 V1-I17 相同:该方法在 t 不参与任何比较,TEST 只评一次)。
5. DEV 上第 9.3 节的全部比较(含每个方法在 t 处的损伤)、G-D5 与 D2c(第 7.1、9.3 节)。

该记录提交并推送之前不得生成或读取任何 TEST(ST13)。

### 6.9 L 的配置选择(新增;第 3 项)

- **时机**:第 10 节第 7a 步,Gate 0 通过之后、主实验之前;只用 TRAIN 与 DEV。
- **候选**:learning rate ∈ {1e-4, 3e-4};rank 32,alpha 64;其余同 v1 的 L(第 4 节表中 L 的定义;weight decay 0.0;训练契约同第 11 节)。
- **训练**:每个候选用种子 404(`L_SELECT_SEED`,第 0 节;样本顺序与 LoRA A 矩阵的初始化都用它)跑一次第 6.3 节的训练流程:warmup 后常数学习率,每 3 步一次学习量检查,出现 a_q ≥ 0.90 或到第 480 步的检查即停止。只做学习量检查:不做完整 DEV 评测(不做 D1、D2、TRAIN 闭卷、DEV-QA unread),不保存 checkpoint;超调容差不适用。先跑 1e-4,再跑 3e-4;两个候选都跑。
- **选择规则**:R = {到 S_max 为止(含第 480 步的检查)出现过 a_q ≥ 0.90 的候选}。R 有两个 → 取学习率较大的一个(3e-4);R 只有一个 → 取它;R 为空 → L 记为 **EXCLUDED**:不运行 L 的主实验,L 在每个 t 记为 NOT_REACHED,全部 L−F 比较(DEV 与 TEST、全部指标与比较点)记为 NOT_REACHED。
- **记录**:`results/l_selection_record.json`(每个候选:每次检查的 a_q 与 240 条 learned fact 的 Score、停止步、第一次 a_q ≥ 0.90 的检查步或 null、算力记录;选择结果);提交并推送之后才进入第 8 步。选出的学习率写入主实验中 L 的 3 条训练记录。
- **不对称**:这一步只对 L 做,F 与 A 没有对应的选择;报告必须写明这一不对称(第 1 节 Non-claims、第 4 节)。

## 7. 损伤的测量

### 7.1 两个指标

沿用 v1 第 7.1 节,不变;在 D2 的各条之后(“与虚构事实无关”一条之后)追加一条(第 4 项):

- **D2c(诊断量;只报告,不进任何门槛或结论)**:对每个模型 θ 与每个划分(DEV、TEST),设该划分的 D2 题为 i = 1..n(n = 800),字母 ℓ ∈ {A, B, C, D} 的分数为 `s_D2(θ, i, ℓ)`(已有的 4 个字母分数)。字母均分 `μ_θ(ℓ) = math.fsum(按题目顺序的 s_D2(θ, i, ℓ)) / n`;校正分 `s_c(θ, i, ℓ) = s_D2(θ, i, ℓ) − μ_θ(ℓ)`(IEEE 双精度);`c_c(θ, i) = 1[s_c(θ, i, ℓ*_i) > max_{ℓ ≠ ℓ*_i} s_c(θ, i, ℓ)]`,并列判为错;`Acc_c(θ) = mean_i c_c(θ, i)`;**D2c 损伤** = `Acc_c(N) − Acc_c(θ)`(与 D2 同向,越大损伤越大;N 用同一划分上 N 自己的 μ_N)。D2c 由已入库的字母分数算出,不增加前向计算。D2 的定义、`Acc_D2`、Gate D 中关于 D2 的条件与 `D2_NOT_QUALIFIED` 都不变;D2c 不进 Gate D、Gate 0、margin、结论词与最终状态。依据见第 V 节第 4 项。

### 7.2、7.3、7.4

沿用 v1 第 7.2、7.3、7.4 节,不变(v1 第 7.2 节末段提到的“第 12 节估算”指 v1 撰写时的估算;本版第 12 节另给出 v1 重跑的实测值)。

### 7.5 Gate D 的条件

沿用 v1 第 7.5 节,只替换 G-D5 中的一句(第 2 项)。v1 原句:「Gate M 的 DEV 评测全部完成后,另报全部训练模型 DEV 评测(10 个剂量点 × 9 条曲线、S、Y、P+)上 `D1-diff` 与 `D2` 的 Spearman 秩相关」替换为:「Gate M 的 DEV 评测全部完成后,另报全部训练模型的完整 DEV 评测(主实验各种子在各 s_t 的 checkpoint,同一 checkpoint 只计一次;F@d0;S;Y;P+)上 `D1-diff` 与 `D2` 的 Spearman 秩相关」。

### 7.6 non-inferiority margin

沿用 v1 第 7.6 节,不变(margin 在本版第 10 节第 4、5 步由本版的 Gate D 重新计算,公式不变)。

## 8. 统计计划

沿用 v1 第 8 节,只替换 D1 一条中的括注(第 2f 项)。v1 原句:「(v 为第 6.4 节在 t 处的插值值或某个模型的 `d`)」替换为:「(v 为第 6.4 节第 6 条在 t 处的值,即该种子 s_t 的 checkpoint 上的 `d`,或某个模型的 `d`)」。D2 的 `e`、事实指标的 Score 在 t 处同样取 s_t 的 checkpoint 上的值(第 6.4 节第 6 条);seed-average 仍为“先在每个单位上对 3 个种子的值取平均,再 bootstrap”。其余各条(事实指标、D2、seed-average、purpose、精度说明)不变。

## 9. Gate 与比较

### 9.1 Gate 0

沿用 v1 第 9.1 节(“F”指第 6.3 节 F@d0 的 3 个模型,S、Y 在 d0),只改两处:

- G0.9 一行(第 2 项)。v1 原句:「| G0.9 | **只报告,不设门槛**:seed-average `Acc(F@32 遍, DEV-QA, learned)`。理由:Pilot 的上限 0.95 用来防止题目过易;E1-V1 的题目难度不变是 Owner 的决定(2026-11-28),且剂量阶梯有意延长到学习量很高的区域,上限检查失去原来的作用 |」替换为:「| G0.9 | **不适用**:本版没有训练到 32 遍的 F(主实验的 F 在第一次 Acq ≥ 0.90 或第 480 步时停止,第 6.3 节),G0.9 不计算、不报告;它在 v1 中也只报告、不设门槛 |」
- ST19 的括注(第 3 项)。v1 原句:「任一不满足 → PIPELINE_NOT_QUALIFIED,按 ST19 停止(不运行 L、A 的曲线),TEST 不生成、不评测;」替换为:「任一不满足 → PIPELINE_NOT_QUALIFIED,按 ST19 停止(不运行第 7a 步 L 的配置选择与第 8 步的主实验),TEST 不生成、不评测;」

### 9.2 Gate D

沿用 v1 第 9.2 节,不变。

### 9.3 Gate M 的比较

沿用 v1 第 9.3 节,改一句、加一段。

- v1 原句:「只在 iso 点上比较方法间损伤;剂量曲线(每个剂量点的 Acq 与各损伤值)只作描述,不在不同学习水平之间做方法比较(红线 5)。」替换为:「只在 iso 点上比较方法间损伤;学习量曲线(每次检查的 Acq)与每个 s_t checkpoint 上的各损伤值只作描述,不在不同学习水平之间做方法比较(红线 5)。」(第 2 项)
- 追加(第 4 项):「**D2c(只报告)**:每个做过 D2 评测的模型在 DEV(与 TEST,第 10 节第 11 步)上的 `Acc_c` 与 D2c;每个方法在每个可比较的 t 处的 D2c(seed-average 与每个种子)与 ΔD2c(L−F)、ΔD2c(A−F)(seed-average 与每个种子)的点估计。不计算 CI,不给结论词,不影响任何状态。」

### 9.4、9.5

沿用 v1 第 9.4、9.5 节,不变(主比较族仍为 TEST 上 t = 0.80、`D1-diff` 的 Δ(L−F) 与 Δ(A−F),各用 97.5% CI)。

### 9.6 失败分类

沿用 v1 第 9.6 节,改三处:

- v1 原句:「BLOCKED 另包括 ST10 的 D1 / D2 部分与 ST18。」替换为:「BLOCKED 另包括 ST10 的 D1 / D2 部分、ST18 与 ST20。」(第 7 项)
- v1 原句:「本协议新增三个词:」替换为:「本协议新增四个词:」;v1 原句:「- **NOT_REACHED**:某方法在某比较点上没有合格的夹逼区间(第 6.4 节第 1、2 条,任一种子即算);该方法在该点不参与任何比较,不外推。」替换为:「- **NOT_REACHED**:某方法在某比较点上至少一个种子为 NOT_REACHED(第 6.4 节第 2、3 条,原因 NEVER 或 OVERSHOOT),或该方法为 EXCLUDED(第 6.9 节);该方法在该点不参与任何比较,不外推。」(第 2 项)
- 在 `D2_NOT_QUALIFIED` 一条之后追加(第 3 项):「- **EXCLUDED**:第 6.9 节的两个 L 候选都没有在 480 步内出现 Acq ≥ 0.90;不运行 L 的主实验,L 在每个比较点记为 NOT_REACHED,全部 L−F 比较记为 NOT_REACHED。它不是最终状态。」

### 9.7 最终状态

沿用 v1 第 9.7 节,只替换第 3 条(第 5 项)。v1 原句:「3. 以上都通过:主比较族的两个比较都有结论词 → `PASS`,并给出两个结论词;否则,任一为 NOT_REACHED → 最终状态 `NOT_REACHED`;否则(任一为 MATCH_FAILED)→ `MATCH_FAILED`。」替换为:「3. Gate 0、Gate D、T1–T3 都通过时:主比较族 {A−F, L−F}(TEST,t = 0.80,`D1-diff`,97.5% 区间;第 9.4 节,不变)中至少一个有结论词 → `PASS`,并逐个列出两个比较各自的结论词或状态(NOT_REACHED、MATCH_FAILED);两个都没有结论词 → 任一为 NOT_REACHED 则 `NOT_REACHED`,否则 `MATCH_FAILED`。」第 1、2、4 条与末段不变。

## 10. 执行顺序(替换 v1 第 10 节;第 2、3、6、7、9 项)

每一步的停止规则见第 13 节;每一步的记录提交并推送之后才进入下一步(沿用 v1)。

T. **GPU 试跑**(第 7 项;不属于正式运行)。在 Owner 对租卡与 H 的批准入库(第 16 节)之后、第 1 步之前,在将用于正式运行的同一台机器上:
   - 输入:真实模型(第 0 节的冻结 revision)与真实数据的 TRAIN / DEV:按第 2 节规则把非 TEST 文件生成到 `<work>/gpu_trial/data/`,规范化 SHA-256 必须等于参考哈希(不等 → ST20)。不生成、不读取任何 TEST。
   - 训练:种子 909(`TRIAL_SEED`);F(3e-5)、L(1e-4)、L(3e-4)、A(1e-4,λ 1)各训练 12 步(训练契约同第 11 节;这 12 步都在 warmup 之内);在第 3、6、9、12 步之后各做一次学习量检查;第 6 步的检查之后,在训练循环内强制做一次“保存 checkpoint(含 `state_sha256`)+ 完整 DEV 评测”,然后继续训练到第 12 步。
   - TEST 评测的代码路径:重载 F 的试跑 checkpoint(重算 `state_sha256`,必须与保存时相同),对它运行第 5 节 TEST 评测的打分、EM 与汇总代码(含 D1、D2 与 N 也做的 TRAIN 闭卷一项),输入用 DEV 文件代替(`dev_qa.jsonl` 代替 `test_qa.jsonl`,`general_dev.jsonl` 代替 `general_test.jsonl`,`d2_dev.jsonl` 代替 `d2_test.jsonl`);不写 TEST 标记,不经 TEST 闸门。
   - 记录:每一部分(base 加载;每个训练步;每次学习量检查;强制保存;完整 DEV 评测;重载;TEST 代码路径的评测)开始前 `torch.cuda.reset_peak_memory_stats()`,结束时记录 `torch.cuda.max_memory_allocated()`、`torch.cuda.max_memory_reserved()` 与秒数(计时前后 `torch.cuda.synchronize()`);另记设备全名、`torch.cuda.get_device_properties(0).total_memory`、主机名与试跑的累计 GPU 秒数。
   - 判定:任一部分的 `max_memory_reserved` > 0.80 × `total_memory`,任何异常或非有限值,重载后 `state_sha256` 不同,或本次试跑的 GPU 时间将超过 0.5 小时 → ST20:不开始正式运行,BLOCKED,报告 Owner。
   - 输出写入 `gpu_trial/`(试跑记录 `gpu_trial/trial_record.json` 与试跑的 GPU 时间 `gpu_trial/gpu_clock.json`,作为证据提交入库;checkpoint 与数据留在 `<work>/gpu_trial/`),不进 `results/`,不作任何结论的证据。试跑的 GPU 时间单独计,不计入 H,每次试跑的上限 0.5 小时(重做的试跑各自计)。
1. 记录环境与出处;GPU 检查(沿用 Pilot 第 8 节第 1 步),另核对设备全名与主机名等于 GPU 试跑的记录(“同一台机器”的判定:两者都相同;不同 → 先在当前机器上重做第 T 步,通过之后再执行本步;设备全名的首次记录为本步写入 `results/step1_record.json` 的值,ST9);在 CPU 上生成第 2.8 节的非 TEST 文件,核对第 2 节与三个 manifest 的参考哈希(ST12);运行 L1–L8 的 DEV 部分(ST1)。记录 `results/step1_record.json`。
2. 预检(ST11):在 A100 上跑 F、L、A 各前 20 步并计时(L 用候选学习率 1e-4,计时与学习率无关),计时一次 base 加载、N 的一次 DEV 评测、一个完整 checkpoint 的保存与重载(各含 `state_sha256`);另在 F、L、A 各自第 20 步之后各做一次学习量检查并计时,t_chk 取三者的最大值;检查之后,在训练循环内按 s_t 的代码路径(第 6.3 节)做一次完整 DEV 评测并记录显存,任一方法的 `max_memory_reserved` > 0.80 × 总显存 → 在任何训练之前停止,BLOCKED,报告 Owner(与 v1 实现阶段经 Review Gate 接受的解释 V1-I34 相同,原文见 `metrix/e1-v1/src/metrix_e1v1/interpretations.py`;这三次评测的时间计入 G);按第 12 节的 ST11 公式估算总 GPU 时间。记录 `results/preflight_record.json`。
3. 评测 N(DEV);G0.3(ST2)。记录 `results/n_dev_record.json`(含逐单位值)。
4. Gate D:Z0 三个种子、P+ 三个种子、G-D4、G-D2 的 `σ_N`;判定 Gate D(ST14)。记录 `results/gate_d_record.json`。
5. 计算 margin,提交并推送 `results/margin_record.json`(MARGIN_RECORD)。
6. F@d0 的种子 101(330 步,第 6.3 节);ST3:`Acc_CB(F@d0)` < 0.90 或 `Acq(F@d0)` < 0.70 → 停,不跑其余训练。然后 F@d0 的种子 202、303;S、Y 各三个种子(到 d0)。每次训练一条记录 `results/runs/<run>.json`。
7. G0.8 复评;判定 Gate 0(ST4、ST5、ST19)。记录 `results/gate0_record.json`。
7a. L 的配置选择(第 6.9 节):两个候选各训练一次(种子 404)。记录 `results/l_selection_record.json`。
8. 主实验(第 6.3 节):F、A 与(L 不是 EXCLUDED 时)L 各三个种子;每 3 步一次学习量检查,在每个 s_t 保存 checkpoint 并当场做完整 DEV 评测,到 Acq ≥ 0.90 或第 480 步停止。每次训练一条记录 `results/runs/<run>.json`。
9. 按第 6.4 节确定全部 iso 点;计算 DEV 上第 9.3 节的全部比较、G-D5 与 D2c;提交并推送 `results/selection_freeze_record.json`。**之后停下,等待 Owner 对 TEST 生成与评测的批准入库**(第 16 节;第 9 项)。Owner 不批准时,运行在本步结束,按第 14 节做终止前核对(第 8 项)。
10. 生成 `test_qa.jsonl`、`general_test.jsonl`、`d2_test.jsonl`;对 TEST 运行 L3a–L5、L6、L8(L6、L8 由 Executor 与 data-auditor 各自计算,ST10)。记录 `results/st10_record.json`。
11. TEST 评测的显存前置核对(与 v1 实现阶段经 Review Gate 接受的解释 V1-I35 相同,原文见 `metrix/e1-v1/src/metrix_e1v1/interpretations.py`:写 TEST 标记之前在 CPU 上比较 TEST 与 DEV 各部分的最大批 token 量,任一 TEST 值 > 1.5 × DEV 值 → 不写标记,BLOCKED,报告 Owner);然后提交 TEST 标记 `results/test_evaluation_marker.json`;对 N、F@d0、S、Y 与选择冻结记录 TEST 清单中的全部 checkpoint 做 TEST 评测,只评一次;计算 T1–T3、第 6.5 节的匹配、第 9.3–9.4 节的全部比较(含 TEST 上的 D2c)与最终状态。记录 `results/test_evaluation_result.json`。
12. 写两份实验记录(第 14 节);把全部记录推送。
13. **终止前核对**(第 14 节):data-auditor 核对“协议要求报告的每个数值都能只从仓库得到”,通过之后才可终止机器(ST17)。

**算力边界**:第 2–11 步全部在设备全名与首次记录逐字相同的一张 A100 80GB 上执行,累计 GPU 时间 ≤ H(第 12 节;Owner 待决);第 T 步的 GPU 时间不计入 H,每次试跑单独以 0.5 小时为上限(ST20)。任何一步若会使累计时间超过 H,按 ST7 停下,不得为节省时间删减本节的任何一步。

## 11. 训练契约(替换 v1 第 11 节;第 2、3 项;`TARGET_SPACE.json: training_contract`)

| 项 | 值 | 理由或来源 |
|---|---|---|
| 优化器 | AdamW,betas (0.9, 0.999),eps 1e-8 | 沿用 v1 |
| batch | F、L、A、F@d0、L 选择、S、Z0、P+、试跑:8 条陈述句;Y:16 句;都是每遍 30 步 | 沿用 v1 |
| 训练长度 | 主实验 F、L、A 与 L 选择:到第一次 Acq ≥ 0.90 的检查为止,最多 480 步(16 遍);F@d0、S、Y、P+:11 遍(330 步);Z0:2 遍(60 步);GPU 试跑:12 步 | 第 6.3、6.9 节,第 10 节第 T 步 |
| 顺序 | 每遍一次全排列,`rng_rule(<种子>, "order:<k>")`,k = 1..16(主实验与 L 选择最多 16 遍;F@d0、S、Y、P+ 为 1..11;Z0 为 1..2;试跑为 1);`r.shuffle(list(range(N)))`,第 k 遍的批为排列的连续切片(解释 B3) | 沿用 v1 |
| 序列 | 一条陈述句一个序列,其后接 `<\|endoftext\|>`;右侧补齐到批内最长;补齐位不计损失 | 沿用 v1 |
| 事实损失 | CE = 批内全部非补齐目标位置(每个序列 t = 2..n,含句末 `<\|endoftext\|>`)的 −log p 之和除以这些位置的个数(按 token 加权,不先对序列求均值;解释 B4) | 沿用 v1 |
| 梯度累积 | 1 | 沿用 v1 |
| warmup | 前 30 步(第 1 遍)从 0 线性上升到峰值 | 沿用 v1 |
| scheduler | warmup 之后常数,不衰减 | 沿用 v1;s_t 是同一次训练的中间点 |
| weight decay | F、L、A、F@d0、L 选择、S、Y、Z0、试跑:0.0;P+:0.1;只作用于二维权重矩阵(含共享的词嵌入,解释 B7) | 沿用 v1 |
| 梯度裁剪 | 全局范数 1.0 | 沿用 v1 |
| 精度 | bf16 autocast,主权重与优化器状态 FP32;评测与学习量检查 FP32 | 沿用 v1 |
| 学习量检查 | 主实验、L 选择与试跑:每 3 步一次(第 6.3 节);F@d0、S、Y、Z0、P+ 不做 | 第 6.3 节 |
| 评测时机 | 主实验:每个 s_t 当场完整 DEV 评测(不改变训练状态);F@d0、S、Y、Z0、P+:训练结束时(沿用 v1);L 选择:没有完整 DEV 评测 | 第 6.3、6.9 节 |
| checkpoint | 按第 6.7 节保存;不删除 | 第 6.7 节 |
| 停止(替换 v1 的“early stopping”一行) | 主实验与 L 选择:第一次 Acq ≥ 0.90 的检查(及其保存与完整 DEV 评测)之后,或第 480 步的检查之后停止;其余训练跑到它的训练长度 | 第 6.3 节 |
| 非有限值 | 训练、检查或评测出现非有限值:ST6;所有主实验、F@d0、L 选择、S、Y、Z0、P+ 都是“用到的”训练 | 沿用 v1 |
| 训练次数 | 主实验 9(L 为 EXCLUDED 时 6)+ F@d0 3 + S 3 + Y 3 + Z0 3 + P+ 3 + L 选择 2 = 26(EXCLUDED 时 23);GPU 试跑的 4 次不计入 | — |

**编号范围的说明**:第 0 节 B1、B3,第 2.6 节,`DATA_MANIFEST.json: seeds.purposes.order` 与 `anchor_text.schedule` 中的 s = 1..960、k = 1..32 是 v1 的编号范围;本版最长的训练为 480 步(16 遍),只用到其中的前一段,编号方法与锚文档调度的公式(第 s 步用第 (4s + i) mod 512 篇)不变。

算力记录的算法沿用 Pilot 第 10 节与解释 B18(训练 FLOPs ≈ 6·P·T,前向 ≈ 2·P·T;A 的锚文本算力 = 2·P·T_anchor + 6·P·T_anchor 单列);每次学习量检查、每个 s_t,以及 F@d0、S、Y、Z0、P+ 的训练结束时,记录累计的事实 token、锚文本 token、步数、FLOPs 与 wall-clock。

## 12. 算力与硬件(替换 v1 第 12 节;第 6、7 项)

- **硬件**:单张 NVIDIA A100 80GB,**PCIe 或 SXM4**;设备全名在一次运行内不得改变(ST9);GPU 试跑与正式运行在同一台机器上(第 10 节第 T 步与第 1 步、ST9)。下面的耗时常数取自 v1 重跑(设备 `NVIDIA A100-SXM4-80GB`,`metrix/e1-v1/results/command_output/device_ledger.json`);PCIe 版的显存带宽与功耗上限较低,耗时可能更长,正式运行一律用本版预检的实测值代入 ST11。显存:v1 预检中当场 DEV 评测时最大的 `max_memory_reserved` 为 A 的 56,939,773,952 字节,为总显存 85,094,825,984 字节的 0.67(`metrix/e1-v1/results/preflight_record.json: preflight.memory_check`);学习量检查的打分是完整 DEV 评测中 DEV-QA 部分的子集。
- **GPU 累计时间上限 H**:**Owner 待决**(第 15 节第 1 项)。ST7 = H;ST11 的界限 = 0.875 × H。不沿用 v1 的 9 小时。
- **估算**(`reports/authoring/compute_estimate_v1b.py` 及其完整输出 `reports/authoring/compute_estimate_v1b.txt`)。耗时常数(秒;v1 重跑的实测值,`metrix/e1-v1/results/preflight_record.json: preflight.measured_seconds`;与 `metrix/e1-v1/results/runs/*.json` 的每步 wall-clock、102 次当场 DEV 评测(平均 122.3 秒)、37 次保存(平均 16.5 秒)一致):t_F 0.2609、t_L 0.2423、t_A 0.4596、t_ev 113.69、t_load 6.33、t_save 21.04、t_reload 23.46、G 630.28。v1 撰写时估计每次 DEV 评测约 101 秒(v1 第 7.2、12 节),v1 重跑实测 t_ev = 113.69 秒。
- **学习量检查的耗时 t_chk 没有实测值**。估算依据:检查的打分是 v1 DEV 评测工作量中的 DEV-QA learned 部分。按 v1 撰写时的 token 模型(`metrix/e1-v1/reports/authoring/compute_estimate.txt`:DEV-QA 78,032、TRAIN 闭卷 13,288、D1 99,557、D2 107,377 × 补齐系数 1.3 个 token),learned 部分约 78,032 × 480/640 = 58,524 个 token,占 0.1771,t_chk ≈ 0.1771 × 113.69 = **20.13 秒**;不计 D2 补齐系数时占 0.1962,**22.31 秒**;按 Pilot 的 DEV 评测(21.47 秒、70,549 token 中 QA 39,016 token)换算为 **17.81 秒**。三者都没有计入每次检查的固定开销(模式切换、同步、短批次),所以草案建议的规划值为 **25 秒**(第 15 节第 2 项)。正式运行的 t_chk 由预检实测(第 10 节第 2 步),代入 ST11。
- **ST11 的预检估算 E(小时)**(替换 v1 第 12 节的 ST11 公式):

  E = [ G + 31·t_load + 5580·t_F + 2400·t_L + 1440·t_A + 1760·t_chk + 47·t_ev + 42·t_save + 43·t_reload + 28 × 1.26·t_ev + 9 × 0.53·t_ev ] / 3600

  实测量(第 10 节第 2 步,在 A100 上用本版的配置测得;标为 PREFLIGHT):t_F、t_L、t_A、t_ev、t_load、t_save、t_reload、G 的定义与计时方法沿用 v1 第 12 节;t_chk = F、L、A 各一次当场学习量检查的秒数的最大值。固定常数(全部取上限:每次主实验与 L 选择都训练到 480 步,每次主实验的 3 个 t 各有一个 s_t 并都在 TEST 清单中):
  - 31 次 base 加载:N 1、Z0 3、P+ 3、F@d0 3、S/Y 6、L 选择 2、主实验 9、A 的 base 副本 3、TEST 的 N 1;
  - 5580 步按 t_F:Z0 3 × 60 + P+ 3 × 330 + F@d0 3 × 330 + S、Y 6 × 330 + 主实验 F 3 × 480;
  - 2400 步按 t_L:L 选择 2 × 480 + 主实验 L 3 × 480;1440 步按 t_A:主实验 A 3 × 480;
  - 1760 次学习量检查:(主实验 9 + L 选择 2)× 160(第 3、6、…、480 步);
  - 47 次完整 DEV 评测:N 1、Z0 3、P+ 3、G-D4 1、F@d0 3、S/Y 6、G0.8 3、s_t 27(9 × 3);
  - 42 次保存:F@d0、S、Y、P+、Z0 各 3(15)与 s_t 27(L 的适配器按完整保存计,偏保守);
  - 43 次重载:G-D1 3、G-D4 1、G0.8 3、TEST 的 F@d0、S、Y 9 与 s_t 27;
  - 28 次完整 TEST 评测(N 与 s_t 27,各按 1.26 × t_ev)与 9 次只有事实 QA 的 TEST 评测(F@d0、S、Y,各按 0.53 × t_ev;两个比值沿用 v1 第 12 节)。

  E 不乘安全系数;E > 0.875 × H → ST11。
- **估算值**(v1 的耗时常数;G 取 v1 的 G 加预检中 3 次检查):

  | t_chk | E | 其中学习量检查 | 1.3 × E,向上取到 0.5 小时 | 该 H 下 ST11 不触发的 t_chk 实测上限 |
  |---|---|---|---|---|
  | 20.13 秒(token 模型) | 14.11 小时 | 69.7% | 18.5 小时 | 24.4 秒 |
  | **25 秒(建议的规划值)** | **16.50 小时** | 74.1% | **21.5 小时** | 29.7 秒 |

  其它 t_chk 下的 E:15 秒 11.60 小时,30 秒 18.95 小时,40 秒 23.84 小时(`compute_estimate_v1b.txt` SENSITIVITY)。只供参考(不进任何门槛):若 F、A 在 v1 的剂量点上第一次 Acq ≥ 0.90 的步数停止(否则 480 步),L 与 L 选择都到 480 步,则 E 为 11.89 小时(t_chk 20.13 秒)或 13.76 小时(25 秒)。
- **H 的建议**:21.5 小时(第 15 节第 1 项;建议值 ≥ 估算值 16.50 小时的 1.3 倍 = 21.45 小时,向上取到 0.5 小时)。学习量检查占 E 的约 70–74%;缩短 E 的做法(加大 c、缩小检查集、降低 S_max)都会改变第 6.3 节,本草案不提出。
- **GPU 试跑**(第 10 节第 T 步):估计 0.32 小时(5 次 base 加载、4 × 12 个训练步、16 次检查按 25 秒、4 次保存与完整 DEV 评测、1 次重载与 1 次按 1.26 × t_ev 计的 TEST 代码路径评测),不计入 H,上限 0.5 小时(ST20)。
- **磁盘**:完整 FP32 checkpoint 最多 33 个(总是保存的 15 个与 F、A 的 s_t 18 个,每个 6.88 GB,共约 227 GB),L 的适配器 9 个(每个约 0.14 GB),另有预检 1 个与试跑 2 个完整 checkpoint,合计约 249 GB;建议租用 ≥ 300 GB 磁盘。ST18 不变。

## 13. 停止条件

沿用 v1 第 13 节,按本版改写如下;未列出的原样适用(ST3 的对象“F 的种子 101 在 d0(第 10 节第 6 步)”在本版即 F@d0 的种子 101)。

- ST9(第 7 项)。v1 原句:「- ST9:某次运行开始时读到的设备全名与首次记录不同 → 整批作废(本次 E1-V1 的全部结果不得用于任何判断);BLOCKED;在设备全名一致的机器上从第 10 节第 2 步重新开始。」替换为:「- ST9:某次运行开始时读到的设备全名与首次记录(第 10 节第 1 步写入 `results/step1_record.json` 的设备全名)不同 → 整批作废(本次 E1-V1 的全部结果不得用于任何判断);BLOCKED;在设备全名一致的机器上重新开始:该机器的主机名与最近一次通过的 GPU 试跑记录相同时从第 10 节第 2 步重新开始,不同时先在该机器上重做第 T 步,再从第 1 步开始。」
- ST7(第 6 项)。v1 原句:「- ST7:上限改为 H = 9 小时(C1)。」替换为:「- ST7:上限为 H(第 12 节;Owner 待决,第 15 节第 1 项)。」
- ST11(第 6 项)。v1 原句:「- ST11:界限改为 0.875 × H = 7.875 小时(C1),估算按第 12 节的公式。」替换为:「- ST11:界限为 0.875 × H,估算按本版第 12 节的公式(含 t_chk)。」
- ST12 (2)(第 1 项)。v1 原句:「(2)冻结提交下本协议文件与四个 JSON 的原始字节哈希,用 `git cat-file` 从冻结提交读取,与执行时工作区中的文件逐字节比对。」替换为:「(2)本版冻结提交下本协议文件与同目录四个 JSON(三个复制的 JSON 与 `TARGET_SPACE.json`)的原始字节哈希,以及 v1 冻结提交 `9a19e70e1bc16130368caa00bd1bf6fbc126bc8c` 下 v1 协议文件(本版沿用其条文)的原始字节哈希,用 `git cat-file` 从各自的冻结提交读取,与执行时工作区中的文件逐字节比对。」
- ST17(第 8 项)。v1 原句:「| ST17 | 第 10 节第 13 步的终止前核对不通过 | 不得终止机器;把缺失的数值从 `<work>` 写入入库的结果文件,重新核对 |」替换为:「| ST17 | 第 10 节第 13 步的终止前核对的结论不是 PASS,也不是第 14 节允许的 PASS_EARLY_STOP | 不得终止机器;把缺失的数值从 `<work>` 写入入库的结果文件,重新核对 |」
- ST19(第 3 项)。v1 原句:「| ST19 | 第 10 节第 7 步 Gate 0 的任一条件不满足 | 停;不运行第 8 步(L、A 的曲线)与之后的任何步骤;PIPELINE_NOT_QUALIFIED(原因按解释 B14);TEST 不生成、不评测 |」替换为:「| ST19 | 第 10 节第 7 步 Gate 0 的任一条件不满足 | 停;不运行第 7a 步(L 的配置选择)、第 8 步(主实验)与之后的任何步骤;PIPELINE_NOT_QUALIFIED(原因按解释 B14);TEST 不生成、不评测 |」
- 新增(第 7 项):

| 编号 | 事件(可立即判断) | 动作 |
|---|---|---|
| ST20 | 第 10 节第 T 步 GPU 试跑的判定不通过:某一部分的 `max_memory_reserved` > 0.80 × 总显存;任何异常或非有限值;重载后 `state_sha256` 不同;试跑数据的哈希不等于参考哈希;或本次试跑的 GPU 时间将超过 0.5 小时 | 不开始(或不继续)正式运行;BLOCKED;报告 Owner |

## 14. 实验记录、入库的结果与终止前核对(替换 v1 第 14 节;第 8 项)

- **实验记录模板**:沿用 Pilot 第 10 节(字段不可减);写两份:第 1–9 步一份(TEST 之前),第 10–12 步一份。GPU 试跑不写实验记录(其记录为 `gpu_trial/trial_record.json`,不是结果)。
- **入库要求**:本协议要求报告的每一个数值——包括只报告、不进门槛的指标(EM、AllCorrect、Spill、FPR、S 的置换映射正确率、G-D5、D2c、学习量曲线上的每个值、每个方法自身的损伤、次要比较),以及 TEST 上的全部损伤指标——的**汇总值**都写入第 10 节列出的入库结果文件;计算这些汇总值所用的**逐单位值**(每个模型的每条 fact 的 Score、CB、EM、AllCorrect,每次学习量检查的 240 条 learned fact 的 Score,每个 D1 窗口的 NLL,每道 D2 题的 4 个字母分数)也写入入库的结果文件(`results/runs/`、`results/l_selection_record.json`、`results/details/`、`results/test_details/`)。累计 GPU 时间与设备全名的记录(`<work>` 中的 `gpu_clock.json` 与 `device_ledger.json`)复制为 `results/gpu_clock.json` 与 `results/device_ledger.json` 入库(最后一次使用 GPU 之后、终止前核对之前)。只有 checkpoint、生成的数据文件(含 TEST 文件)与命令的大体积输出可以留在 `<work>`;TEST 文件只入库 sha256。
- **报告清单**:`TARGET_SPACE.json: reported_values` 逐项列出每个数值、所在的结果文件与字段(取代 `DATA_MANIFEST.json: reported_values`,第 0 节);实现不得省略其中任何一项。
- **终止前核对**(第 10 节第 13 步):全部记录推送之后,data-auditor 在一个新的克隆(只含已推送的分支,不访问 `<work>`)中,用自写脚本:(1)确认报告清单中的每个文件与字段都存在;(2)从入库的逐单位值独立重算报告清单中的全部汇总值、CI、学习量检查的 a_q 与 s_t、iso 状态、匹配状态、结论词与最终状态,与记录逐项比对(浮点值绝对差 ≤ 1e-12,分数按精确值,整数、字符串、布尔值精确相等);脚本、完整 stdout 与结论入库(`audit/termination_check.*`)。第 1–12 步全部执行时结论为 PASS;下一条的两种情形下结论可为 PASS_EARLY_STOP。结论为 PASS 或 PASS_EARLY_STOP 之后,Owner 才可终止机器(ST17)。
- **提前结束**(第 8 项;与 v1 实现阶段经 Review Gate 接受的解释 V1-I33 的条件相同):(a)带停止码的停止(第 13 节)使运行在第 12 步之前结束;(b)选择冻结记录提交并推送之后,Owner 不批准 TEST 生成或 TEST 评测(该决定按第 16 节入库),运行在第 9 步结束。这两种情形下,“协议要求报告的每个数值”读作“已执行的各步所要求报告的数值”,终止前核对:(i)工作区干净且全部记录已推送;(ii)已执行各步的报告清单项都存在,其数值由 data-auditor 从入库的逐单位值重算且一致;(iii)未执行各步的项逐条列为 `NOT_PRODUCED`,写明原因((a)停止的步骤与停止码;(b)“Owner 未批准 TEST”与该决定的入库路径)。(i)–(iii) 都满足时结论为 `PASS_EARLY_STOP`。不带停止码的结束(崩溃,或不带停止码的拒绝、提交或推送失败)不属于以上两种情形,结论为 FAIL,由 Owner 决定。

## 15. 待决字段(替换 v1 第 15 节;第 6 项)

| # | 字段 | 估算值 | 建议值 | 理由 |
|---|---|---|---|---|
| 1 | GPU 累计时间上限 H(ST7 = H;ST11 界限 = 0.875 × H) | E = 16.50 小时(t_chk 取规划值 25 秒);14.11 小时(t_chk 20.13 秒) | **21.5 小时**(ST11 界限 18.8125 小时) | 建议值 ≥ 估算值的 1.3 倍(16.50 × 1.3 = 21.45),向上取到 0.5 小时;在 H = 21.5 小时下,预检实测的 t_chk ≤ 29.7 秒时 ST11 不触发(其它常数如 v1)。若 Owner 采用 t_chk = 20.13 秒,按同一规则 H 至少为 18.5 小时,此时 t_chk 实测超过 24.4 秒即触发 ST11(第 12 节) |
| 2 | 学习量检查耗时 t_chk 的规划值(只用于确定 H;正式运行用预检实测值) | 20.13 秒(token 模型);22.31 秒(不计 D2 补齐);17.81 秒(Pilot 换算) | **25 秒** | 三个估算中最大的 22.31 秒向上取整,并为每次检查不随 token 数变化的固定开销留出余量;v1 没有实测值(第 12 节) |

其余数值都已给出:c = 3、τ_OS = 0.05、S_max = 480、L 的候选与种子 404、试跑种子 909、试跑的 12 步与 4 次检查、显存界限 0.80、试跑上限 0.5 小时(Task Order 第三部分);τ_TEST、Gate D、Gate 0、margin 公式与统计计划沿用 v1 的冻结值。磁盘(建议 ≥ 300 GB)只是租用建议,不是门槛(ST18 不变)。

## 16. 治理

沿用 v1 第 16 节,只替换末句(第 1 项)。v1 原句:「冻结之后另发 Implementation Task Order;不得在本 Task ID 下实现或执行 E1-V1。」替换为:「冻结之后另发 Implementation Task Order;不得在本 Task ID 下实现或执行 E1-V1B。」停点(第 9 项):第 10 节第 9 步的选择冻结记录提交并推送之后停下,等待 Owner 对 TEST 生成与评测的批准,批准按本节“批准入库”入库之后才执行第 10 步。

## 17. 变更记录(替换 v1 第 17 节)

v1 第 17 节是 v1 的变更记录与 Review Gate 的确认(A6),在本版中只作记录;其中的确认对本版沿用的 v1 条文继续有效,所针对的条文已被本版替换的(V2-22 针对的 v1 第 6.4 节第 1 条)不再适用。

时间为 UTC。

| 版本 | 时间 | 提交 | 节 | 改动 | 原因 |
|---|---|---|---|---|---|
| v1b(草案) | 草案提交的提交时间 | 草案提交(hash 见之后的报告) | 全部 | 初稿(METRIX-E1-V1B 协议撰写 Task Order V1.0 第三部分的 9 项;第 R 节) | v1 正式运行的全部 (方法, t) 为 NOT_REACHED;按 v1 第 9.7 节末段由新版本处理(Task Order 第一部分) |
