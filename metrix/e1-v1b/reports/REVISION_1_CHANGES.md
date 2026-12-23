# METRIX-E1-V1B 协议草案 修订 1:逐项的原句与替换后的条文

| 项 | 值 |
|---|---|
| 依据 | `tasks/E1V1B_REVIEW_GATE_REVISION_1.md` 第一部分第 1–11 项(Review Gate 第 1 次修订要求,含 Owner 2026-12-04 的决定) |
| 基准 | `15577d89cfddba7d8522829a4cbc2c651fac2d3f`(修订前的草案) |
| 生成 | `python3 -I metrix/e1-v1b/reports/revision1/make_rev1_changes.py`(本文件由脚本写出;完整 stdout 见 `reports/revision1/make_rev1_changes_stdout.txt`) |
| 完整性 | 把下列编辑按顺序应用于基准中的两个文件,结果与修订后的文件逐字节相同(脚本输出 “edits applied to base == working tree: True”);两个文件中没有列在这里的改动 |
| 其它文件 | `reports/authoring/compute_estimate_v1b.py` 与其输出 `.txt` 整体重写(估算脚本,修订 1 第 3、4、6、7 项的数字);`reports/revision1/` 下的脚本与本文件为新增 |

## 各项对应的编辑

| 修订 1 第 n 项 | 编辑编号 |
|---|---|
| 1 | 15、22、26、27、30、32、35、38、46、47、48、73、81 |
| 2 | 28、33、34、45、54、57、60、73、78、84、88、90 |
| 3 | 22、25、27、28、33、34、36、45、54、57、58、60、62、73、78、82、83、88、89、90、91 |
| 4 | 22、23、24、26、28、29、31、35、38、54、59、73、79、80、86 |
| 5 | 39、42、43、44、50、75、76、77、104 |
| 6 | 26、105 |
| 7 | 22、63、65、72、73、87、94、95、96、99、100、101 |
| 8 | 92、102、103 |
| 9 | 52、53、56、64、66、67、73、93、97 |
| 10 | 74 |
| 11 | 1、37、40、41、44、49、51、54、55、60、61、63、68、69、70、71、85、90、98、102、105、106 |
| 只是修订记录(第 R 节修订总表与标题) | 2、3、4、5、6、7、8、9、10、11、12、13、14、16、17、18、19、20、21 |

“同步”指该处原文用到了被修订的数值或规则(0.90、480 步、每 3 步、试跑的重做等),按修订后的规则改写,不是新的规则。

## 编辑全文(原句 → 替换后;逐字)

### 编辑 1 · `METRIX_E1V1B_PROTOCOL.md` · 文件头 记号 · 修订 1 第 11(同步) 项

原句:

````text
新增的内容编为第 R 节、第 V 节、第 6.9 节、第 10 节第 T 步与第 7a 步、ST20。
````

替换后:

````text
新增的内容编为第 R 节、第 V 节、第 6.9 节、第 10 节第 T 步与第 7a 步、ST20(修订 1 另增第 10 节“分段执行与提前停止”与 ST21、ST22)。
````

### 编辑 2 · `METRIX_E1V1B_PROTOCOL.md` · R 标题 · 修订 1 第 修订记录(记号) 项

原句:

````text
## R. 修订总表(相对 v1 的全部改动;“项”指 Task Order 第三部分的编号)
````

替换后:

````text
## R. 修订总表(相对 v1 的全部改动;“项”指 Task Order 第三部分的编号;“修订 1 第 n 项”指 `tasks/E1V1B_REVIEW_GATE_REVISION_1.md` 第一部分第 n 项,即 Review Gate 的第 1 次修订要求,含 Owner 2026-12-04 的决定)
````

### 编辑 3 · `METRIX_E1V1B_PROTOCOL.md` · R 表 · 修订 1 第 修订记录 项

原句:

````text
| V(新增) | v1 的 DEV 结果在本版设计中的使用 | Task Order 第二部分第 3 条 |
````

替换后:

````text
| V(新增) | v1 的 DEV 结果在本版设计中的使用;修订 1:第 1 项改为细检、第 2 项改为 S_max = 240 的理由,新增第 5、6 项与“确定性”一段 | Task Order 第二部分第 3 条;修订 1 第 1、3、4、6 项 |
````

### 编辑 4 · `METRIX_E1V1B_PROTOCOL.md` · R 表 · 修订 1 第 修订记录 项

原句:

````text
| 1 | Non-claims 一句替换、末尾加一句;其余沿用 | 2、3 |
````

替换后:

````text
| 1 | Non-claims 一句替换、末尾加一句;其余沿用 | 2、3;修订 1 第 2–4 项(替换句中的检查与停止规则) |
````

### 编辑 5 · `METRIX_E1V1B_PROTOCOL.md` · R 表 · 修订 1 第 修订记录 项

原句:

````text
| 5 | “学习水平”一句替换;“评测内容与时机”表替换;其余沿用 | 2、4 |
````

替换后:

````text
| 5 | “学习水平”一句替换;“评测内容与时机”表替换;其余沿用 | 2、4;修订 1 第 4 项(表中学习量检查的间隔) |
````

### 编辑 6 · `METRIX_E1V1B_PROTOCOL.md` · R 表 · 修订 1 第 修订记录 项

原句:

````text
| 6.1、6.2 | 沿用,不变 | — |
````

替换后:

````text
| 6.1 | 沿用,不变 | — |
| 6.2 | 替换(t ∈ {0.70, 0.80},取消 0.90;t = 0.70 为次要比较) | 修订 1 第 1 项 |
````

### 编辑 7 · `METRIX_E1V1B_PROTOCOL.md` · R 表 · 修订 1 第 修订记录 项

原句:

````text
| 6.3、6.4、6.7 | 替换(学习量检查、s_t、超调容差、S_max、checkpoint) | 2 |
````

替换后:

````text
| 6.3、6.4、6.7 | 替换(学习量检查、s_t、超调容差、S_max、checkpoint);修订 1:两段式检查、到 0.80 即停、S_max = 240、方法内提前结束时的方法层面状态 | 2;修订 1 第 1–4、11 项 |
````

### 编辑 8 · `METRIX_E1V1B_PROTOCOL.md` · R 表 · 修订 1 第 修订记录 项

原句:

````text
| 6.8 | 替换(选择冻结记录) | 2h、3 |
````

替换后:

````text
| 6.8 | 替换(选择冻结记录);修订 1:L 选择结果按 t = 0.80 的状态、NOT_RUN、ST21 与 ST22 | 2h、3;修订 1 第 5、11 项 |
````

### 编辑 9 · `METRIX_E1V1B_PROTOCOL.md` · R 表 · 修订 1 第 修订记录 项

原句:

````text
| 6.9(新增) | L 的配置选择 | 3 |
````

替换后:

````text
| 6.9(新增) | L 的配置选择;修订 1:按修订后的第 6.3 节训练,R 按 t = 0.80 的 REACHED | 3;修订 1 第 5 项 |
````

### 编辑 10 · `METRIX_E1V1B_PROTOCOL.md` · R 表 · 修订 1 第 修订记录 项

原句:

````text
| 9.1 | G0.9 一行替换;ST19 括注替换;其余沿用 | 2、3 |
````

替换后:

````text
| 9.1 | G0.9 一行替换;ST19 括注替换;其余沿用 | 2、3;修订 1 第 2、3 项(G0.9 一行中的停止规则) |
````

### 编辑 11 · `METRIX_E1V1B_PROTOCOL.md` · R 表 · 修订 1 第 修订记录 项

原句:

````text
| 9.2、9.4、9.5 | 沿用,不变 | — |
````

替换后:

````text
| 9.2、9.5 | 沿用,不变 | — |
| 9.4 | 沿用;括注加 t = 0.70 为次要比较与 v1 理由中“三个比较点”的读法 | 修订 1 第 1 项 |
````

### 编辑 12 · `METRIX_E1V1B_PROTOCOL.md` · R 表 · 修订 1 第 修订记录 项

原句:

````text
| 9.3 | 末段一句替换;追加 D2c 的报告 | 2、4 |
````

替换后:

````text
| 9.3 | 末段一句替换;追加 D2c 的报告;追加比较点一段 | 2、4;修订 1 第 1 项 |
````

### 编辑 13 · `METRIX_E1V1B_PROTOCOL.md` · R 表 · 修订 1 第 修订记录 项

原句:

````text
| 9.6 | NOT_REACHED 的定义替换;新增 EXCLUDED;BLOCKED 加 ST20 | 2、3、7 |
````

替换后:

````text
| 9.6 | NOT_REACHED 的定义替换;新增 EXCLUDED;BLOCKED 加 ST20 | 2、3、7;修订 1 第 5、11 项 |
````

### 编辑 14 · `METRIX_E1V1B_PROTOCOL.md` · R 表 · 修订 1 第 修订记录 项

原句:

````text
| 10 | 替换(新增第 T 步、第 7a 步;第 1、2、6、8、9、11 步改写;第 2 步写入 v1 的解释 V1-I34,第 11 步写入 V1-I35) | 2、3、6、7、9 |
````

替换后:

````text
| 10 | 替换(新增第 T 步、第 7a 步;第 1、2、6、8、9、11 步改写;第 2 步写入 v1 的解释 V1-I34,第 11 步写入 V1-I35);修订 1:新增“分段执行与提前停止”,第 T 步的试跑次数,第 1、8、9 步 | 2、3、6、7、9;修订 1 第 2–4、9、11 项 |
````

### 编辑 15 · `METRIX_E1V1B_PROTOCOL.md` · R 表 F@d0 一行 · 修订 1 第 1(0.90 作为停止条件的提及) 项

原句:

````text
与第 2d 项(主实验到 0.90 即停)同时成立的结果
````

替换后:

````text
与第 2d 项(主实验到 0.90 即停;修订 1 第 2、3 项之后为到 0.80 即停、最多 240 步)同时成立的结果
````

### 编辑 16 · `METRIX_E1V1B_PROTOCOL.md` · R 表 · 修订 1 第 修订记录 项

原句:

````text
| 11 | 替换(训练长度、顺序、学习量检查、停止、训练次数) | 2、3 |
````

替换后:

````text
| 11 | 替换(训练长度、顺序、学习量检查、停止、训练次数) | 2、3;修订 1 第 2–4、11 项 |
````

### 编辑 17 · `METRIX_E1V1B_PROTOCOL.md` · R 表 · 修订 1 第 修订记录 项

原句:

````text
| 12 | 替换(硬件、H、估算、ST11 公式、试跑耗时) | 6、7 |
````

替换后:

````text
| 12 | 替换(硬件、H、估算、ST11 公式、试跑耗时);修订 1:ST11 公式的常数、估算值、预期值与各段的预期时间、H 的建议、磁盘 | 6、7;修订 1 第 7、9、11h 项 |
````

### 编辑 18 · `METRIX_E1V1B_PROTOCOL.md` · R 表 · 修订 1 第 修订记录 项

原句:

````text
| 13 | ST7、ST9、ST11、ST12(2)、ST17、ST19 改写;新增 ST20;其余沿用 | 1、3、6、7、8 |
````

替换后:

````text
| 13 | ST7、ST9、ST11、ST12(2)、ST17、ST19 改写;新增 ST20;修订 1:ST9、ST20 中试跑的重做,新增 ST21、ST22;其余沿用 | 1、3、6、7、8;修订 1 第 9、11 项 |
````

### 编辑 19 · `METRIX_E1V1B_PROTOCOL.md` · R 表 · 修订 1 第 修订记录 项

原句:

````text
| 14 | 替换(入库文件、报告清单、提前结束时的终止前核对) | 8(报告清单的位置:二.2) |
````

替换后:

````text
| 14 | 替换(入库文件、报告清单、提前结束时的终止前核对);修订 1:提前结束加情形 (c)(方法内提前结束,NOT_RUN) | 8(报告清单的位置:二.2);修订 1 第 11g 项 |
````

### 编辑 20 · `METRIX_E1V1B_PROTOCOL.md` · R 表 · 修订 1 第 修订记录 项

原句:

````text
| 15 | 替换(待决字段) | 6 |
````

替换后:

````text
| 15 | 替换(待决字段);修订 1:H 的估算值与建议值、其余数值一段 | 6;修订 1 第 1–4、7、9 项 |
````

### 编辑 21 · `METRIX_E1V1B_PROTOCOL.md` · R 表 · 修订 1 第 修订记录 项

原句:

````text
| 17 | 替换(本版的变更记录) | 1 |
````

替换后:

````text
| 17 | 替换(本版的变更记录);修订 1 一行 | 1;修订 1(第 10 项的裁决) |
````

### 编辑 22 · `METRIX_E1V1B_PROTOCOL.md` · V 六处的引言 · 修订 1 第 1, 3, 4, 7 项

原句:

````text
**依据 v1 DEV 结果设计的四处**(只有这四处;脚本与完整输出:`audit/v1_curves_selfcheck.py`、`audit/v1_curves_selfcheck.txt`,输入为 v1 重跑入库的 9 条曲线 `metrix/e1-v1/results/runs/{F,L,A}-seed{101,202,303}.json` 的 90 个 Acq 与逐单位值):
````

替换后:

````text
**依据 v1 DEV 结果设计的六处**(只有这六处;脚本与完整输出:`audit/v1_curves_selfcheck.py`、`audit/v1_curves_selfcheck.txt`,输入为 v1 重跑入库的 9 条曲线 `metrix/e1-v1/results/runs/{F,L,A}-seed{101,202,303}.json` 的 90 个 Acq 与逐单位值;第 2、6 项与下面“确定性”一段的数字由修订 1 写入,另由 `reports/authoring/compute_estimate_v1b.py` 从同一批记录中 F、A 六条曲线的 `dose_points[].step` 与 `acq` 算出,完整输出 `reports/authoring/compute_estimate_v1b.txt` 第 V1 CURVES 部分。另:第 12 节“按 v1 记录推知的预期值”也用到 v1 的 DEV 曲线,只供参考,不进任何门槛(修订 1 第 7 项)):
````

### 编辑 23 · `METRIX_E1V1B_PROTOCOL.md` · V 第 1 项 · 修订 1 第 4 项

原句:

````text
1. **检查间隔 c = 3 与超调容差 0.05**(第 6.3、6.4 节)。
````

替换后:

````text
1. **细检间隔 3 步与超调容差 0.05**(第 6.3、6.4 节;修订 1 第 4 项之后,3 步是细检的间隔,粗检见第 6 项)。
````

### 编辑 24 · `METRIX_E1V1B_PROTOCOL.md` · V 第 1 项 · 修订 1 第 4 项

原句:

````text
s_t 前一次检查的 Acq < t,所以超调量 Acq(s_t) − t 不超过最后 3 步的上升量;
````

替换后:

````text
在细检阶段,s_t 前一次检查的 Acq < t,所以超调量 Acq(s_t) − t 不超过最后 3 步的上升量;
````

### 编辑 25 · `METRIX_E1V1B_PROTOCOL.md` · V 第 2 项 · 修订 1 第 3 项

原句:

````text
2. **步数上限 S_max = 480 步(16 遍)**(第 6.3 节)。v1 中第一次 Acq ≥ 0.90 的遍数:F 三个种子为 8、6、6;**A 三个种子为 32、6、16**(种子 101 在 16 遍内没有达到);L(学习率 1e-3)三个种子在 32 遍内都没有达到。按 v1 的数据,A 在 t = 0.90 可能为 NOT_REACHED(种子 101);本版不为此调整 S_max(Task Order 第四部分第 2 项)。v1 只在剂量点上测量,剂量点之间是否更早越过 0.90 不知道。
````

替换后:

````text
2. **步数上限 S_max = 240 步(8 遍)**(第 6.3 节;修订 1 第 3 项,取代草案的 480 步)。v1 中 F 与 A 的 6 个种子在第 180 步(第 6 遍)的 Acq 都 ≥ 0.80:F 种子 101、202、303 为 41/48 = 0.8542、9/10 = 0.9000、14/15 = 0.9333;A 种子 101、202、303 为 391/480 = 0.8146、11/12 = 0.9167、407/480 = 0.8479(最小 0.8146,A 种子 101)。因此按 v1 的记录(并按下面“确定性”一段),F、A 的每个种子预计在第 180 步或之前出现 a_q ≥ 0.80 并停止;240 步在此之外留出 60 步(2 遍)。**局限**:L 的两个候选学习率没有 v1 数据;v1 的 L(学习率 1e-3)三个种子在前 8 遍的最大 Acq 为 0.4958、0.4562、0.3063(`audit/v1_curves_selfcheck.txt` 第 A 部分),都没有越过 0.70。L 的候选在 240 步内达不到 0.80 时,L 按第 6.9 节为 EXCLUDED,或主实验的 L 按第 6.4 节为 NOT_REACHED。v1 中第一次 Acq ≥ 0.90 的遍数见第 5 项。
````

### 编辑 26 · `METRIX_E1V1B_PROTOCOL.md` · V 第 5、6 项与“确定性”(新增) · 修订 1 第 1, 4, 6 项

原句:

````text
D2c 在每个模型、每个划分上去掉字母的平均分后再判对错,只报告,不进任何门槛或结论。
````

替换后:

````text
D2c 在每个模型、每个划分上去掉字母的平均分后再判对错,只报告,不进任何门槛或结论。
5. **比较点取消 0.90**(第 6.2 节;修订 1 第 1 项,Owner 决定)。v1 中第一次 Acq ≥ 0.90 的遍数:**A 三个种子为 32、6、16**,F 三个种子为 8、6、6,L(学习率 1e-3)三个种子在 32 遍内都没有达到(`audit/v1_curves_selfcheck.txt` 第 C 部分)。A 种子 101 在第 6、8、11、16、23 遍的 Acq 为 0.8146、0.8562、0.8688、0.8708、0.8750,第 32 遍(v1 的最后一个剂量点)才达到 0.9062(同一输出第 A 部分):0.90 处于平台区,要求全部种子到达 0.90 既昂贵(要训练进平台区,检查与训练步数随之增加),又大概率 NOT_REACHED。v1 只在剂量点上测量,剂量点之间是否更早越过 0.90 不知道。
6. **两段式学习量检查**(第 6.3 节;修订 1 第 4 项,取代草案的“每 3 步一次”):粗检每 15 步,直到第一次 a_q ≥ 0.50;之后细检每 3 步。v1 中 F、A 六个种子在第 30、60、90 步的 Acq:F 种子 101 为 0.2375、0.3083、0.4646,种子 202 为 0.2417、0.3167、0.4313,种子 303 为 0.2687、0.3396、0.4437;A 种子 101 为 0.2917、0.3083、0.5729,种子 202 为 0.2750、0.4521、0.6062,种子 303 为 0.2687、0.2792、0.5563。相邻剂量点之间的最大上升量折合每 15 步:F 为 19/120 = 0.1583(种子 202,第 90→120 步,30 步上升 0.3167);A 为 133/960 = 0.1385(种子 202 第 90→120 步与种子 303 第 60→90 步并列,30 步上升 0.2771)。从 a_q < 0.50 出发,一次粗检要越过 0.70 + 0.05 = 0.75(即在 t = 0.70 超调),15 步内的上升量须大于 0.25;按 v1 最快的平均速率(F,0.1583 / 15 步),余量为 0.0917(0.25 是该速率的 1.58 倍;与细检阶段 0.05 对 0.0317 / 3 步的倍数相同,因为 0.25 / 15 = 0.05 / 3)。粗检阶段出现的 a_q ≥ t 同样按第 6.4 节第 1–4 条处理(含超调容差)。**局限**:v1 没有 15 步间隔的数据,局部上升量不能由 v1 数据确定,v1 的曲线不单调(第 1 项);L 的两个候选学习率(1e-4、3e-4)没有 v1 数据,它们的上升速率未知。

**确定性**(修订 1 第 6 项)。主实验的 F 与 A 使用与 v1 相同的种子、配置、样本顺序与训练契约(warmup 之后常数学习率,第 s 步的学习率与总遍数无关),学习量检查不改变训练状态(第 6.3 节),所以在停止之前,F 与 A 在第 30、60、90、120、180 步(两段式检查下这些步都是检查步)的 DEV 学习量预计与 v1 重跑记录中对应剂量点的值相同(`metrix/e1-v1/results/runs/{F,A}-seed{101,202,303}.json: dose_points`;`reports/authoring/compute_estimate_v1b.txt` 第 V1 CURVES 部分):

| 运行 | 第 30 步 | 第 60 步 | 第 90 步 | 第 120 步 | 第 180 步 |
|---|---|---|---|---|---|
| F 种子 101 | 19/80 = 0.2375 | 37/120 = 0.3083 | 223/480 = 0.4646 | 11/15 = 0.7333 | 41/48 = 0.8542 |
| F 种子 202 | 29/120 = 0.2417 | 19/60 = 0.3167 | 69/160 = 0.4313 | 359/480 = 0.7479 | 9/10 = 0.9000 |
| F 种子 303 | 43/160 = 0.2687 | 163/480 = 0.3396 | 71/160 = 0.4437 | 167/240 = 0.6958 | 14/15 = 0.9333 |
| A 种子 101 | 7/24 = 0.2917 | 37/120 = 0.3083 | 55/96 = 0.5729 | 23/30 = 0.7667 | 391/480 = 0.8146 |
| A 种子 202 | 11/40 = 0.2750 | 217/480 = 0.4521 | 97/160 = 0.6062 | 53/60 = 0.8833 | 11/12 = 0.9167(预计在此之前已停止) |
| A 种子 303 | 43/160 = 0.2687 | 67/240 = 0.2792 | 89/160 = 0.5563 | 377/480 = 0.7854 | 407/480 = 0.8479 |

这意味着 DEV 上 F、A 的 s_t 所在区间在冻结前已可由 v1 的记录推知(前提是剂量点之间没有未观测到的检查先越过该水平;v1 的曲线不单调,剂量点之间没有观测):s_0.70 ∈ (90, 120](F 种子 101、202;A 三个种子)或 (120, 180](F 种子 303);s_0.80 ∈ (120, 180](F 三个种子;A 种子 101、303)或 (90, 120](A 种子 202);转入细检的 q0 ∈ {105, 120}(F)或 {75, 90}(A);停止步在 [123, 180](A 种子 202 为 [93, 120])。本版新增的信息在 TEST 与 L。“预计相同”不是保证:学习量检查与 v1 的完整 DEV 评测的打分批次组成可能不同(第 6.4 节第 8 条),设备也可能不同(第 12 节)。实现阶段把“与 v1 对应步的 a_q 是否相等”列为只报告项(`TARGET_SPACE.json: reported_values`),不进任何门槛。
````

### 编辑 27 · `METRIX_E1V1B_PROTOCOL.md` · V 自查表第 2 行 · 修订 1 第 1, 3 项

原句:

````text
种子 101 在 16 遍(480 步)内没有达到,A 在 t = 0.90 可能为 NOT_REACHED;不为此调整 S_max | 输出第 C 部分 |
````

替换后:

````text
种子 101 在 16 遍(480 步)内没有达到,A 在 t = 0.90 可能为 NOT_REACHED;不为此调整 S_max(修订 1 第 1、3 项之后 0.90 不再是比较点,S_max 为 240 步;本行保留为撰写时 Task Order 第四部分第 2 项的自查记录) | 输出第 C 部分 |
````

### 编辑 28 · `METRIX_E1V1B_PROTOCOL.md` · 1 · 修订 1 第 2, 3, 4 项

原句:

````text
第 6.3 节的训练与检查规则(warmup 后常数学习率、每 3 步一次学习量检查、最多 480 步)
````

替换后:

````text
第 6.3 节的训练与检查规则(warmup 后常数学习率、两段式学习量检查(粗检每 15 步,第一次 Acq ≥ 0.50 之后细检每 3 步)、第一次 Acq ≥ 0.80 即停、最多 240 步)
````

### 编辑 29 · `METRIX_E1V1B_PROTOCOL.md` · 5 评测内容与时机 · 修订 1 第 4 项

原句:

````text
| 学习量检查(主实验与第 6.9 节 L 选择的训练中,每 3 步一次;第 6.3 节) |
````

替换后:

````text
| 学习量检查(主实验与第 6.9 节 L 选择的训练中,按第 6.3 节的两段式间隔:粗检每 15 步,第一次 a_q ≥ 0.50 之后细检每 3 步) |
````

### 编辑 30 · `METRIX_E1V1B_PROTOCOL.md` · 6.1、6.2 · 修订 1 第 1 项

原句:

````text
沿用 v1 第 6.1、6.2 节,不变(学习水平为第 5 节的 `Acq`;比较点 t ∈ {0.70, 0.80, 0.90})。
````

替换后:

````text
沿用 v1 第 6.1 节,不变(学习水平为第 5 节的 `Acq`)。

v1 第 6.2 节替换(修订 1 第 1 项;Owner 决定,2026-12-04)。v1 原句:「### 6.2 比较点(Owner 决定,2026-11-28):t ∈ {0.70, 0.80, 0.90}。」替换为:「比较点(Owner 决定,2026-12-04):t ∈ {0.70, 0.80}。主比较不变(TEST,t = 0.80,`D1-diff`,Δ(A−F) 与 Δ(L−F),97.5% 区间;第 9.4 节)。t = 0.70 的全部比较为次要比较,只报告结论词(按第 9.4 节标为“次要”),不进最终状态。0.90 不是比较点,也不是停止或选择的条件;理由见第 V 节第 5 项。」
````

### 编辑 31 · `METRIX_E1V1B_PROTOCOL.md` · 6.3 学习量检查 · 修订 1 第 4 项

原句:

````text
- **学习量检查**:每训练 c = 3 步做一次,在第 q 步的优化器更新之后,q ∈ {3, 6, 9, …, 480}。
````

替换后:

````text
- **学习量检查**:在第 q 步的优化器更新之后做;检查步 q 分两段(修订 1 第 4 项)。粗检:q ∈ {15, 30, 45, …},直到某次检查第一次出现 a_q ≥ 0.50;从该次检查之后改为细检,每 3 步一次(该次检查的步数记为 q0,细检在 q0 + 3, q0 + 6, …),直到停止。粗检阶段出现的 a_q ≥ t 同样按第 6.4 节第 1–4 条处理(含超调容差)。a_q ≥ 0.50 按精确有理数判定(第 6.4 节第 9 条);转入细检之后,a_q 即使回落到 0.50 以下也保持细检。15、0.50、3 见 `TARGET_SPACE.json: acquisition_check`;理由与局限见第 V 节第 6 项。
````

### 编辑 32 · `METRIX_E1V1B_PROTOCOL.md` · 6.3 s_t · 修订 1 第 1 项

原句:

````text
- **s_t 的保存与完整 DEV 评测**:某次检查第一次使 a_q ≥ t(t ∈ {0.70, 0.80, 0.90})时,
````

替换后:

````text
- **s_t 的保存与完整 DEV 评测**:某次检查第一次使 a_q ≥ t(t ∈ {0.70, 0.80})时,
````

### 编辑 33 · `METRIX_E1V1B_PROTOCOL.md` · 6.3 停止 · 修订 1 第 2, 3 项

原句:

````text
- **停止**:出现 a_q ≥ 0.90 的第一次检查(及其保存与完整 DEV 评测)之后停止训练;否则在步数上限 **S_max = 480 步(16 遍)** 的检查之后停止。480 是 3 的倍数,最后一次检查恰在第 480 步。
````

替换后:

````text
- **停止**(修订 1 第 2、3 项):出现 a_q ≥ 0.80 的第一次检查(及其保存与完整 DEV 评测)之后停止训练;否则在 S_max 的检查之后停止。步数上限 **S_max = 240 步(8 遍)**,含第 240 步的检查;240 是 15 与 3 的倍数,训练到第 240 步时该步总是检查步。理由与局限见第 V 节第 2 项。
````

### 编辑 34 · `METRIX_E1V1B_PROTOCOL.md` · 6.3 d0 与 F@d0 的理由 · 修订 1 第 2, 3(同步) 项

原句:

````text
理由:主实验的 F 在第一次 Acq ≥ 0.90 时就停止(v1 中 F 在第 6–8 遍越过 0.90,第 V 节第 2 项),不一定训练到 d0,所以 Gate 0 用单独的 F@d0 训练;
````

替换后:

````text
理由:主实验的 F 在第一次 Acq ≥ 0.80 时就停止,最多训练 S_max = 240 步 < d0 = 330 步,不会训练到 d0,所以 Gate 0 用单独的 F@d0 训练;
````

### 编辑 35 · `METRIX_E1V1B_PROTOCOL.md` · 6.4 引言 · 修订 1 第 1, 4 项

原句:

````text
记方法 X、种子 s 的主实验训练中各次检查的值为 a_q(q = 3, 6, …,直到停止)。对每个比较点 t:
````

替换后:

````text
记方法 X、种子 s 的主实验训练中各次检查的值为 a_q(q 为第 6.3 节两段式检查的检查步,直到停止)。对每个比较点 t(t ∈ {0.70, 0.80},第 6.2 节):
````

### 编辑 36 · `METRIX_E1V1B_PROTOCOL.md` · 6.4 第 2 条 · 修订 1 第 3 项

原句:

````text
训练到 S_max(第 480 步的检查)仍没有 a_q ≥ t
````

替换后:

````text
训练到 S_max(第 240 步的检查)仍没有 a_q ≥ t
````

### 编辑 37 · `METRIX_E1V1B_PROTOCOL.md` · 6.4 第 5 条 · 修订 1 第 11c 项

原句:

````text
不得外推,不得用其余种子代替(沿用 v1 第 6.4 节第 4 条)。L 为 EXCLUDED(第 6.9 节)时,L 在每个 t 都记为 NOT_REACHED。
````

替换后:

````text
不得外推,不得用其余种子代替(沿用 v1 第 6.4 节第 4 条)。L 为 EXCLUDED(第 6.9 节)时,L 在每个 t 都记为 NOT_REACHED。主实验中某方法的某个种子在 t = 0.80 为 NOT_REACHED 时,按第 10 节“分段执行与提前停止”第 c 款,该方法尚未运行的种子记为 NOT_RUN,该方法在 t = 0.80 与 t = 0.70 都记为 NOT_REACHED(修订 1 第 11c 项)。
````

### 编辑 38 · `METRIX_E1V1B_PROTOCOL.md` · 6.4 第 9 条 · 修订 1 第 1, 4 项

原句:

````text
t、τ_OS、τ_TEST 取 `Fraction("0.70")`、`Fraction("0.80")`、`Fraction("0.90")`、`Fraction("0.05")`、`Fraction("0.05")`;第 1–5 条与第 6.5 节的比较都用精确有理数完成。a_q 是 1/480 的整数倍,t 与 t + 0.05(336/480、384/480、432/480 与 360/480、408/480、456/480)也是,所以比较没有舍入问题。
````

替换后:

````text
t、τ_OS、τ_TEST 与转入细检的界限取 `Fraction("0.70")`、`Fraction("0.80")`、`Fraction("0.05")`、`Fraction("0.05")` 与 `Fraction("0.50")`;第 1–5 条、第 6.3 节的转入细检与停止、第 6.5 节的比较都用精确有理数完成。a_q 是 1/480 的整数倍,t 与 t + 0.05(336/480、384/480 与 360/480、408/480)以及 0.50(240/480)也是,所以比较没有舍入问题。
````

### 编辑 39 · `METRIX_E1V1B_PROTOCOL.md` · 6.8 第 1 条 · 修订 1 第 5 项

原句:

````text
1. L 的配置选择结果(第 6.9 节):两个候选各自第一次 a_q ≥ 0.90 的检查步或“未出现”,选出的学习率或 EXCLUDED。
````

替换后:

````text
1. L 的配置选择结果(第 6.9 节):两个候选各自在 t = 0.80 的状态(REACHED 时 s_0.80 与 a_{s_0.80};NOT_REACHED 时原因 NEVER 或 OVERSHOOT,OVERSHOOT 时另记 s_0.80 与 a_{s_0.80}),选出的学习率或 EXCLUDED。
````

### 编辑 40 · `METRIX_E1V1B_PROTOCOL.md` · 6.8 第 2 条 · 修订 1 第 11c 项

原句:

````text
原因为 OVERSHOOT 时另记 s_t、a_{s_t} 与 `state_sha256`。
````

替换后:

````text
原因为 OVERSHOOT 时另记 s_t、a_{s_t} 与 `state_sha256`;状态 NOT_RUN(第 10 节“分段执行与提前停止”第 c 款)时,原因(触发的方法、种子与该种子在 t = 0.80 的原因)。
````

### 编辑 41 · `METRIX_E1V1B_PROTOCOL.md` · 6.8 第 6 条(新增) · 修订 1 第 11d, 11e 项

原句:

````text
5. DEV 上第 9.3 节的全部比较(含每个方法在 t 处的损伤)、G-D5 与 D2c(第 7.1、9.3 节)。
````

替换后:

````text
5. DEV 上第 9.3 节的全部比较(含每个方法在 t 处的损伤)、G-D5 与 D2c(第 7.1、9.3 节)。
6. ST21 或 ST22(第 13 节)触发时:停止码与最终状态 `NOT_REACHED`;此时 TEST 清单为空(修订 1 第 11d、11e 项)。
````

### 编辑 42 · `METRIX_E1V1B_PROTOCOL.md` · 6.9 训练 · 修订 1 第 5 项

原句:

````text
跑一次第 6.3 节的训练流程:warmup 后常数学习率,每 3 步一次学习量检查,出现 a_q ≥ 0.90 或到第 480 步的检查即停止。只做学习量检查:不做完整 DEV 评测(不做 D1、D2、TRAIN 闭卷、DEV-QA unread),不保存 checkpoint;超调容差不适用。
````

替换后:

````text
按修订后的第 6.3 节的流程训练一次(修订 1 第 5 项):warmup 后常数学习率,两段式学习量检查(粗检每 15 步,第一次 a_q ≥ 0.50 之后细检每 3 步),出现 a_q ≥ 0.80 或到 S_max(第 240 步)的检查即停止。只做学习量检查:不做完整 DEV 评测(不做 D1、D2、TRAIN 闭卷、DEV-QA unread),不保存 checkpoint。
````

### 编辑 43 · `METRIX_E1V1B_PROTOCOL.md` · 6.9 选择规则 · 修订 1 第 5 项

原句:

````text
- **选择规则**:R = {到 S_max 为止(含第 480 步的检查)出现过 a_q ≥ 0.90 的候选}。
````

替换后:

````text
- **选择规则**(修订 1 第 5 项):R = {在 t = 0.80 的状态按第 6.4 节第 1–4 条为 REACHED 的候选}(即到 S_max 为止(含第 240 步的检查)出现过 a_q ≥ 0.80,且第一次出现时 a_q − 0.80 ≤ 0.05)。
````

### 编辑 44 · `METRIX_E1V1B_PROTOCOL.md` · 6.9 记录 · 修订 1 第 5, 11a 项

原句:

````text
(每个候选:每次检查的 a_q 与 240 条 learned fact 的 Score、停止步、第一次 a_q ≥ 0.90 的检查步或 null、算力记录;选择结果)
````

替换后:

````text
(每个候选:每次检查的步数 q、a_q 与 240 条 learned fact 的 Score,q0,停止步,在 t = 0.80 的状态(s_0.80 与 a_{s_0.80},或 NOT_REACHED 及原因),算力记录;选择结果)
````

### 编辑 45 · `METRIX_E1V1B_PROTOCOL.md` · 9.1 G0.9 · 修订 1 第 2, 3(同步) 项

原句:

````text
(主实验的 F 在第一次 Acq ≥ 0.90 或第 480 步时停止,第 6.3 节)
````

替换后:

````text
(主实验的 F 在第一次 Acq ≥ 0.80 或第 240 步时停止,第 6.3 节)
````

### 编辑 46 · `METRIX_E1V1B_PROTOCOL.md` · 9.3 · 修订 1 第 1 项

原句:

````text
沿用 v1 第 9.3 节,改一句、加一段。
````

替换后:

````text
沿用 v1 第 9.3 节,改一句、加两段。
````

### 编辑 47 · `METRIX_E1V1B_PROTOCOL.md` · 9.3 · 修订 1 第 1 项

原句:

````text
不计算 CI,不给结论词,不影响任何状态。」
````

替换后:

````text
不计算 CI,不给结论词,不影响任何状态。」
- 追加(修订 1 第 1 项):「**比较点**:上述各项的 t 为第 6.2 节的 t ∈ {0.70, 0.80}。t = 0.70 的全部比较为次要比较,只报告结论词(标为“次要”,第 9.4 节),不进最终状态(第 9.7 节)。」
````

### 编辑 48 · `METRIX_E1V1B_PROTOCOL.md` · 9.4、9.5 · 修订 1 第 1 项

原句:

````text
沿用 v1 第 9.4、9.5 节,不变(主比较族仍为 TEST 上 t = 0.80、`D1-diff` 的 Δ(L−F) 与 Δ(A−F),各用 97.5% CI)。
````

替换后:

````text
沿用 v1 第 9.4、9.5 节,不变(主比较族仍为 TEST 上 t = 0.80、`D1-diff` 的 Δ(L−F) 与 Δ(A−F),各用 97.5% CI;t = 0.70 的比较属于 v1 第 9.4 节的“其余全部为次要比较”;v1 第 9.4 节主比较族理由中的“三个比较点”指 v1 的 {0.70, 0.80, 0.90},作为理由的记录保留,本版的比较点见第 6.2 节;修订 1 第 1 项)。
````

### 编辑 49 · `METRIX_E1V1B_PROTOCOL.md` · 9.6 NOT_REACHED · 修订 1 第 11c 项

原句:

````text
或该方法为 EXCLUDED(第 6.9 节);该方法在该点不参与任何比较,不外推。」
````

替换后:

````text
或该方法为 EXCLUDED(第 6.9 节),或该方法在主实验中方法内提前结束(第 6.4 节第 5 条、第 10 节“分段执行与提前停止”第 c 款;尚未运行的种子记为 NOT_RUN);该方法在该点不参与任何比较,不外推。」
````

### 编辑 50 · `METRIX_E1V1B_PROTOCOL.md` · 9.6 EXCLUDED · 修订 1 第 5 项

原句:

````text
「- **EXCLUDED**:第 6.9 节的两个 L 候选都没有在 480 步内出现 Acq ≥ 0.90;
````

替换后:

````text
「- **EXCLUDED**:第 6.9 节的两个 L 候选在 t = 0.80 都不是 REACHED(到第 240 步的检查为止没有出现 Acq ≥ 0.80,或第一次出现时超调大于 0.05;修订 1 第 5 项);
````

### 编辑 51 · `METRIX_E1V1B_PROTOCOL.md` · 10 分段执行与提前停止(新增) · 修订 1 第 11a–11h 项

原句:

````text
每一步的停止规则见第 13 节;每一步的记录提交并推送之后才进入下一步(沿用 v1)。
````

替换后:

````text
每一步的停止规则见第 13 节;每一步的记录提交并推送之后才进入下一步(沿用 v1)。

**分段执行与提前停止**(新增;修订 1 第 11 项,Owner 2026-12-04):

a. 正式运行按下列各段依次执行;每段结束时把该段的全部记录(含每次学习量检查的步数 q 与 a_q 的完整序列)提交并推送,然后才进入下一段:段 T(GPU 试跑,第 T 步);段 1(第 1–5 步,至 Gate D 与 MARGIN_RECORD);段 2(第 6、7 步:F@d0、S、Y 与 Gate 0);段 3(第 7a 步:L 的配置选择);段 4(第 8 步中主实验的 F,种子 101、202、303);段 5(第 8 步中主实验的 A,三个种子);段 6(第 8 步中主实验的 L,三个种子;L 为 EXCLUDED 时跳过);段 7(第 9 步:选择冻结记录)。主实验的顺序由此定为 F、A、L;每种方法内按种子 101、202、303 的顺序。
b. 本节的提前停止条件(第 c 款与第 13 节的 ST21、ST22)全部是事先写定的数值判定,由程序执行,只用 DEV(学习量检查的 a_q),不看任何损伤数值;Review Gate 在各段之间查看已推送的记录只是第二道核对,不构成门槛,程序不等待。
c. 方法内提前结束:主实验中某方法的某个种子在 t = 0.80 为 NOT_REACHED(NEVER 或 OVERSHOOT)→ 该方法在 0.80 不可比较,该方法尚未运行的种子不再运行(记为 NOT_RUN,原因写明),直接进入下一段。该方法在 t = 0.70 也记为 NOT_REACHED。
d. 段 4 结束时 F 在 t = 0.80 不可比较 → ST21(第 13 节)。
e. 段 5、段 6 结束后,A 与 L 在 t = 0.80 都不可比较(含 L 为 EXCLUDED)→ ST22(第 13 节)。
f. L 为 EXCLUDED 不触发停止(A−F 仍可比较)。ST3、ST19、ST20 与 Gate D 的既有停止条件不变。
g. ST21、ST22 与方法内提前结束之后的终止前核对按第 14 节的 PASS_EARLY_STOP 处理(Task Order 第三部分第 8 项):未执行的段逐条列为 NOT_PRODUCED 或 NOT_RUN。
h. 第 12 节的估算公式不因提前停止而调小(仍取上限);第 12 节在“预期值”旁给出各段各自的预期 GPU 时间。
````

### 编辑 52 · `METRIX_E1V1B_PROTOCOL.md` · 10 第 T 步 · 修订 1 第 9 项

原句:

````text
不进 `results/`,不作任何结论的证据。试跑的 GPU 时间单独计,不计入 H,每次试跑的上限 0.5 小时(重做的试跑各自计)。
````

替换后:

````text
不进 `results/`,不作任何结论的证据。试跑的 GPU 时间单独计,不计入 H。
   - 次数与上限(修订 1 第 9 项):GPU 试跑每次上限 0.5 小时。同一台机器上只做一次;试跑结论为 BLOCKED 时不得在同一台机器上重做。换机器后的重做须有 Owner 的批准入库(`approvals/`,事件名 `gpu_trial_redo`,第 16 节“批准入库”),每次批准对应一次重做。
````

### 编辑 53 · `METRIX_E1V1B_PROTOCOL.md` · 10 第 1 步 · 修订 1 第 9 项

原句:

````text
不同 → 先在当前机器上重做第 T 步,通过之后再执行本步;
````

替换后:

````text
不同 → 不执行本步,在当前机器上重做第 T 步(须有 Owner 的批准入库,事件名 `gpu_trial_redo`,第 T 步),重做通过之后再执行本步;
````

### 编辑 54 · `METRIX_E1V1B_PROTOCOL.md` · 10 第 8 步 · 修订 1 第 2, 3, 4, 11 项

原句:

````text
8. 主实验(第 6.3 节):F、A 与(L 不是 EXCLUDED 时)L 各三个种子;每 3 步一次学习量检查,在每个 s_t 保存 checkpoint 并当场做完整 DEV 评测,到 Acq ≥ 0.90 或第 480 步停止。每次训练一条记录 `results/runs/<run>.json`。
````

替换后:

````text
8. 主实验(第 6.3 节;段 4–6):按 F、A、(L 不是 EXCLUDED 时)L 的顺序,每种方法种子 101、202、303;两段式学习量检查(粗检每 15 步,第一次 a_q ≥ 0.50 之后细检每 3 步),在每个 s_t 保存 checkpoint 并当场做完整 DEV 评测,到 a_q ≥ 0.80 或第 240 步的检查停止;方法内提前结束、ST21、ST22 见本节“分段执行与提前停止”。每次训练一条记录 `results/runs/<run>.json`(含每次检查的步数 q 与 a_q)。
````

### 编辑 55 · `METRIX_E1V1B_PROTOCOL.md` · 10 第 9 步 · 修订 1 第 11d, 11e 项

原句:

````text
提交并推送 `results/selection_freeze_record.json`。**之后停下,
````

替换后:

````text
提交并推送 `results/selection_freeze_record.json`(段 7;ST21、ST22 触发时也执行本步,之后按该停止码结束,TEST 不生成、不评测)。**之后停下,
````

### 编辑 56 · `METRIX_E1V1B_PROTOCOL.md` · 10 算力边界 · 修订 1 第 9 项

原句:

````text
第 T 步的 GPU 时间不计入 H,每次试跑单独以 0.5 小时为上限(ST20)。
````

替换后:

````text
第 T 步的 GPU 时间不计入 H,每次试跑以 0.5 小时为上限(ST20;试跑的次数见第 T 步)。
````

### 编辑 57 · `METRIX_E1V1B_PROTOCOL.md` · 11 表 训练长度 · 修订 1 第 2, 3 项

原句:

````text
| 训练长度 | 主实验 F、L、A 与 L 选择:到第一次 Acq ≥ 0.90 的检查为止,最多 480 步(16 遍);
````

替换后:

````text
| 训练长度 | 主实验 F、L、A 与 L 选择:到第一次 Acq ≥ 0.80 的检查为止,最多 240 步(8 遍);
````

### 编辑 58 · `METRIX_E1V1B_PROTOCOL.md` · 11 表 顺序 · 修订 1 第 3 项

原句:

````text
k = 1..16(主实验与 L 选择最多 16 遍;F@d0、S、Y、P+ 为 1..11;Z0 为 1..2;试跑为 1)
````

替换后:

````text
k = 1..11(主实验与 L 选择最多 8 遍;F@d0、S、Y、P+ 为 1..11;Z0 为 1..2;试跑为 1)
````

### 编辑 59 · `METRIX_E1V1B_PROTOCOL.md` · 11 表 学习量检查 · 修订 1 第 4 项

原句:

````text
| 学习量检查 | 主实验、L 选择与试跑:每 3 步一次(第 6.3 节);F@d0、S、Y、Z0、P+ 不做 | 第 6.3 节 |
````

替换后:

````text
| 学习量检查 | 主实验与 L 选择:两段式(粗检每 15 步,第一次 a_q ≥ 0.50 之后细检每 3 步;第 6.3 节);试跑:第 3、6、9、12 步(第 10 节第 T 步);F@d0、S、Y、Z0、P+ 不做 | 第 6.3 节 |
````

### 编辑 60 · `METRIX_E1V1B_PROTOCOL.md` · 11 表 停止 · 修订 1 第 2, 3, 11c 项

原句:

````text
| 停止(替换 v1 的“early stopping”一行) | 主实验与 L 选择:第一次 Acq ≥ 0.90 的检查(及其保存与完整 DEV 评测)之后,或第 480 步的检查之后停止;其余训练跑到它的训练长度 | 第 6.3 节 |
````

替换后:

````text
| 停止(替换 v1 的“early stopping”一行) | 主实验与 L 选择:第一次 Acq ≥ 0.80 的检查(及其保存与完整 DEV 评测)之后,或第 240 步的检查之后停止;其余训练跑到它的训练长度。主实验中方法内提前结束的方法,尚未运行的种子不运行(NOT_RUN;第 10 节) | 第 6.3、10 节 |
````

### 编辑 61 · `METRIX_E1V1B_PROTOCOL.md` · 11 表 训练次数 · 修订 1 第 11(同步) 项

原句:

````text
= 26(EXCLUDED 时 23);GPU 试跑的 4 次不计入 | — |
````

替换后:

````text
= 26(EXCLUDED 时 23;都是上限,方法内提前结束或 ST21、ST22 时更少);GPU 试跑的 4 次不计入 | — |
````

### 编辑 62 · `METRIX_E1V1B_PROTOCOL.md` · 11 编号范围的说明 · 修订 1 第 3 项

原句:

````text
本版最长的训练为 480 步(16 遍),只用到其中的前一段,
````

替换后:

````text
本版最长的训练为 330 步(11 遍;F@d0、S、Y、P+),主实验与 L 选择最多 240 步(8 遍),只用到其中的前一段,
````

### 编辑 63 · `METRIX_E1V1B_PROTOCOL.md` · 12 ST11 公式、估算值、预期值、H 的建议 · 修订 1 第 7, 11h 项

原句:

````text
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
````

替换后:

````text
- **ST11 的预检估算 E(小时)**(替换 v1 第 12 节的 ST11 公式;常数按修订 1 第 7 项重写):

  E = [ G + 31·t_load + 4860·t_F + 1200·t_L + 720·t_A + 836·t_chk + 38·t_ev + 33·t_save + 34·t_reload + 19 × 1.26·t_ev + 9 × 0.53·t_ev ] / 3600

  实测量(第 10 节第 2 步,在 A100 上用本版的配置测得;标为 PREFLIGHT):t_F、t_L、t_A、t_ev、t_load、t_save、t_reload、G 的定义与计时方法沿用 v1 第 12 节;t_chk = F、L、A 各一次当场学习量检查的秒数的最大值。固定常数(全部取上限:每次主实验与 L 选择都在第 15 步的粗检就转入细检并训练到 S_max = 240 步;每次主实验最多 2 个 s_t(t ∈ {0.70, 0.80}),都在 TEST 清单中,TEST 清单最多 18 个 checkpoint;方法内提前结束、ST21、ST22 与 L 为 EXCLUDED 都不使常数调小,修订 1 第 11h 项):
  - 31 次 base 加载:N 1、Z0 3、P+ 3、F@d0 3、S/Y 6、L 选择 2、主实验 9、A 的 base 副本 3、TEST 的 N 1;
  - 4860 步按 t_F:Z0 3 × 60 + P+ 3 × 330 + F@d0 3 × 330 + S、Y 6 × 330 + 主实验 F 3 × 240;
  - 1200 步按 t_L:L 选择 2 × 240 + 主实验 L 3 × 240;720 步按 t_A:主实验 A 3 × 240;
  - 836 次学习量检查:(主实验 9 + L 选择 2)× 76;每次训练的检查次数上限 76 = 1 + (240 − 15) / 3(第 15 步的粗检,之后第 18、21、…、240 步的细检);
  - 38 次完整 DEV 评测:N 1、Z0 3、P+ 3、G-D4 1、F@d0 3、S/Y 6、G0.8 3、s_t 18(9 × 2);
  - 33 次保存:F@d0、S、Y、P+、Z0 各 3(15)与 s_t 18(L 的适配器按完整保存计,偏保守);
  - 34 次重载:G-D1 3、G-D4 1、G0.8 3、TEST 的 F@d0、S、Y 9 与 s_t 18;
  - 19 次完整 TEST 评测(N 与 TEST 清单中最多 18 个 s_t checkpoint,各按 1.26 × t_ev)与 9 次只有事实 QA 的 TEST 评测(F@d0、S、Y,各按 0.53 × t_ev;两个比值沿用 v1 第 12 节)。

  E 不乘安全系数;E > 0.875 × H → ST11。
- **估算值**(v1 的耗时常数;G 取 v1 的 G 加预检中 3 次检查;`compute_estimate_v1b.txt` ESTIMATE):

  | t_chk | E(上限) | 其中学习量检查 | 使 E ≤ 0.875 × H 的最小 H(向上取到 0.5 小时) |
  |---|---|---|---|
  | 15 秒 | 6.77 小时 | 51.4% | 8.0 小时 |
  | 20.13 秒(token 模型) | 7.97 小时 | 58.7% | 9.5 小时 |
  | **25 秒(规划值)** | **9.10 小时** | 63.8% | **10.5 小时** |
  | 30 秒 | 10.27 小时 | 67.9% | 12.0 小时 |

- **按 v1 记录推知的预期值**(只供参考,不进任何门槛,不用于 ST11;修订 1 第 7、11h 项;t_chk = 25 秒;`compute_estimate_v1b.txt` EXPECTED):F、A 的停止步取第 V 节“确定性”一段中 s_0.80 区间的上端(F 三个种子 180;A 种子 101、202、303 为 180、120、180),转入细检的 q0 取 v1 记录允许的最早一步(F 105,A 75),检查次数 F 32、32、32,A 40、20、40(区间内最多);L 选择与主实验的 L 训练到 S_max;s_t、保存、重载与 TEST 清单仍取上限。L 的检查次数没有 v1 数据,给两个取值:取上限(每次 76)时预期值为 **7.25 小时**;L 始终低于 0.50、只有粗检(每次 16:第 15、30、…、240 步)时为 **5.17 小时**。各段的 GPU 时间(小时;段见第 10 节“分段执行与提前停止”第 a 款;段 T 不计入 H,见下面“GPU 试跑”):

  | 段 | 上限(E 按段拆分) | 预期(L 的检查取上限) | 预期(L 只有粗检) |
  |---|---|---|---|
  | 段 1(第 1–5 步,含预检 G) | 0.607 | 0.607 | 0.607 |
  | 段 2(F@d0、S、Y 与 Gate 0) | 0.682 | 0.682 | 0.682 |
  | 段 3(L 的配置选择) | 1.091 | 1.091 | 0.258 |
  | 段 4(主实验的 F) | 1.865 | 0.936 | 0.936 |
  | 段 5(主实验的 A) | 1.910 | 0.991 | 0.991 |
  | 段 6(主实验的 L) | 1.862 | 1.862 | 0.612 |
  | 段 7(选择冻结记录) | 0(公式中没有 GPU 项) | 0 | 0 |
  | TEST(第 10、11 步,Owner 批准之后;ST21、ST22 时不执行) | 1.084 | 1.084 | 1.084 |
  | 合计 | 9.102 | 7.253 | 5.169 |

- **H 的建议**(替换草案的“1.3 倍”规则;修订 1 第 7 项):H 的建议值 = 使 t_chk = 25 秒时 E ≤ 0.875 × H 的最小值,向上取到 0.5 小时:E = 9.102 小时,E / 0.875 = 10.40 小时 → **10.5 小时**(ST11 界限 9.1875 小时;第 15 节第 1 项)。在 H = 10.5 小时下,预检实测的 t_chk ≤ 25.37 秒时 ST11 不触发(其它常数如 v1);t_chk 的规划值 25 秒没有实测依据(见上),余量 0.37 秒。
````

### 编辑 64 · `METRIX_E1V1B_PROTOCOL.md` · 12 GPU 试跑 · 修订 1 第 9 项

原句:

````text
1 次重载与 1 次按 1.26 × t_ev 计的 TEST 代码路径评测),不计入 H,上限 0.5 小时(ST20)。
````

替换后:

````text
1 次重载与 1 次按 1.26 × t_ev 计的 TEST 代码路径评测),不计入 H,每次上限 0.5 小时(ST20);同一台机器上只做一次,换机器后的重做须有 Owner 的批准入库(第 10 节第 T 步,修订 1 第 9 项)。
````

### 编辑 65 · `METRIX_E1V1B_PROTOCOL.md` · 12 磁盘 · 修订 1 第 7 项

原句:

````text
- **磁盘**:完整 FP32 checkpoint 最多 33 个(总是保存的 15 个与 F、A 的 s_t 18 个,每个 6.88 GB,共约 227 GB),L 的适配器 9 个(每个约 0.14 GB),另有预检 1 个与试跑 2 个完整 checkpoint,合计约 249 GB;建议租用 ≥ 300 GB 磁盘。ST18 不变。
````

替换后:

````text
- **磁盘**(修订 1 第 7 项重算):完整 FP32 checkpoint 最多 30 个(总是保存的 15 个、F 与 A 的 s_t 12 个(6 次训练 × 2)、预检 1 个、试跑 2 个(F、A),每个 6.88 GB,共 206.4 GB),L 的适配器最多 8 个(主实验 L 的 s_t 6 个、试跑 2 个,每个约 0.14 GB,共 1.1 GB),合计约 207.5 GB;建议租用 ≥ 250 GB 磁盘(合计 × 1.2,向上取到 50 GB)。ST18 不变。
````

### 编辑 66 · `METRIX_E1V1B_PROTOCOL.md` · 13 ST9 · 修订 1 第 9 项

原句:

````text
不同时先在该机器上重做第 T 步,再从第 1 步开始。」
````

替换后:

````text
不同时先在该机器上重做第 T 步(须有 Owner 的批准入库,事件名 `gpu_trial_redo`,第 10 节第 T 步),再从第 1 步开始。」
````

### 编辑 67 · `METRIX_E1V1B_PROTOCOL.md` · 13 ST20 · 修订 1 第 9 项

原句:

````text
或本次试跑的 GPU 时间将超过 0.5 小时 | 不开始(或不继续)正式运行;BLOCKED;报告 Owner |
````

替换后:

````text
或本次试跑的 GPU 时间将超过 0.5 小时 | 不开始(或不继续)正式运行;BLOCKED;报告 Owner;不得在同一台机器上重做试跑(第 10 节第 T 步,修订 1 第 9 项) |
````

### 编辑 68 · `METRIX_E1V1B_PROTOCOL.md` · 13 ST21、ST22(新增) · 修订 1 第 11d–11h 项

原句:

````text
或本次试跑的 GPU 时间将超过 0.5 小时 | 不开始(或不继续)正式运行;BLOCKED;报告 Owner;不得在同一台机器上重做试跑(第 10 节第 T 步,修订 1 第 9 项) |
````

替换后:

````text
或本次试跑的 GPU 时间将超过 0.5 小时 | 不开始(或不继续)正式运行;BLOCKED;报告 Owner;不得在同一台机器上重做试跑(第 10 节第 T 步,修订 1 第 9 项) |

- 新增(修订 1 第 11 项;第 10 节“分段执行与提前停止”):

| 编号 | 事件(可立即判断) | 动作 |
|---|---|---|
| ST21 | 段 4(主实验的 F)结束时,F 在 t = 0.80 不可比较 | 停止;不运行段 5、段 6;写选择冻结记录(段 7,第 6.8 节);最终状态 `NOT_REACHED`(由本行规定);TEST 不生成、不评测。理由:F 是两个主比较共同的对照 |
| ST22 | 段 5、段 6 结束后,A 与 L 在 t = 0.80 都不可比较(含 L 为 EXCLUDED) | 停止;写选择冻结记录(段 7,第 6.8 节);最终状态 `NOT_REACHED`(由本行规定);TEST 不生成、不评测 |

ST21、ST22 与第 10 节第 c 款(方法内提前结束)的判定只用学习量检查的 a_q(DEV),由程序执行,不看任何损伤数值。L 为 EXCLUDED 不触发停止(A−F 仍可比较)。ST3、ST19、ST20 与 Gate D 的既有停止条件不变。ST21、ST22 与方法内提前结束之后的终止前核对按第 14 节的 PASS_EARLY_STOP 处理:未执行的段逐条列为 NOT_PRODUCED 或 NOT_RUN。第 12 节的估算公式不因提前停止而调小。
````

### 编辑 69 · `METRIX_E1V1B_PROTOCOL.md` · 14 终止前核对 · 修订 1 第 11g 项

原句:

````text
第 1–12 步全部执行时结论为 PASS;下一条的两种情形下结论可为 PASS_EARLY_STOP。
````

替换后:

````text
第 1–12 步全部执行、且没有方法内提前结束时结论为 PASS;下一条的三种情形下结论可为 PASS_EARLY_STOP。
````

### 编辑 70 · `METRIX_E1V1B_PROTOCOL.md` · 14 提前结束 情形 (c) · 修订 1 第 11g 项

原句:

````text
运行在第 9 步结束。这两种情形下,
````

替换后:

````text
运行在第 9 步结束;(c)主实验中发生方法内提前结束(第 10 节“分段执行与提前停止”第 c 款;修订 1 第 11g 项),有种子记为 NOT_RUN。这三种情形下,
````

### 编辑 71 · `METRIX_E1V1B_PROTOCOL.md` · 14 提前结束 (iii) · 修订 1 第 11g 项

原句:

````text
(b)“Owner 未批准 TEST”与该决定的入库路径)。
````

替换后:

````text
(b)“Owner 未批准 TEST”与该决定的入库路径);未运行的主实验种子逐条列为 `NOT_RUN`,写明触发的方法、种子与该种子在 t = 0.80 的原因。
````

### 编辑 72 · `METRIX_E1V1B_PROTOCOL.md` · 15 第 1 项 H · 修订 1 第 7 项

原句:

````text
| 1 | GPU 累计时间上限 H(ST7 = H;ST11 界限 = 0.875 × H) | E = 16.50 小时(t_chk 取规划值 25 秒);14.11 小时(t_chk 20.13 秒) | **21.5 小时**(ST11 界限 18.8125 小时) | 建议值 ≥ 估算值的 1.3 倍(16.50 × 1.3 = 21.45),向上取到 0.5 小时;在 H = 21.5 小时下,预检实测的 t_chk ≤ 29.7 秒时 ST11 不触发(其它常数如 v1)。若 Owner 采用 t_chk = 20.13 秒,按同一规则 H 至少为 18.5 小时,此时 t_chk 实测超过 24.4 秒即触发 ST11(第 12 节) |
````

替换后:

````text
| 1 | GPU 累计时间上限 H(ST7 = H;ST11 界限 = 0.875 × H) | E = 9.10 小时(上限,t_chk 取规划值 25 秒);7.97 小时(上限,t_chk 20.13 秒);按 v1 记录推知的预期值 5.17–7.25 小时(只供参考,第 12 节) | **10.5 小时**(ST11 界限 9.1875 小时) | 修订 1 第 7 项的规则:使 t_chk = 25 秒时 E ≤ 0.875 × H 的最小值(9.102 / 0.875 = 10.40 小时),向上取到 0.5 小时;在 H = 10.5 小时下,预检实测的 t_chk ≤ 25.37 秒时 ST11 不触发(其它常数如 v1)。若采用 t_chk = 20.13 秒,按同一规则 H 为 9.5 小时(第 12 节) |
````

### 编辑 73 · `METRIX_E1V1B_PROTOCOL.md` · 15 其余数值 · 修订 1 第 1, 2, 3, 4, 7, 9 项

原句:

````text
其余数值都已给出:c = 3、τ_OS = 0.05、S_max = 480、L 的候选与种子 404、试跑种子 909、试跑的 12 步与 4 次检查、显存界限 0.80、试跑上限 0.5 小时(Task Order 第三部分);τ_TEST、Gate D、Gate 0、margin 公式与统计计划沿用 v1 的冻结值。磁盘(建议 ≥ 300 GB)只是租用建议,不是门槛(ST18 不变)。
````

替换后:

````text
其余数值都已给出:比较点 {0.70, 0.80}、粗检间隔 15 步、转入细检的界限 0.50、细检间隔 3 步、停止水平 0.80、S_max = 240(修订 1 第 1–4 项);τ_OS = 0.05、L 的候选与种子 404、试跑种子 909、试跑的 12 步与 4 次检查、显存界限 0.80、试跑每次上限 0.5 小时(同一台机器上只做一次,换机器后的重做须 Owner 批准入库,修订 1 第 9 项)(Task Order 第三部分);τ_TEST、Gate D、Gate 0、margin 公式与统计计划沿用 v1 的冻结值。磁盘(建议 ≥ 250 GB)只是租用建议,不是门槛(ST18 不变)。
````

### 编辑 74 · `METRIX_E1V1B_PROTOCOL.md` · 17 变更记录 · 修订 1 第 10(裁决的记录);全部 项

原句:

````text
| v1b(草案) | 草案提交的提交时间 | 草案提交(hash 见之后的报告) | 全部 | 初稿(METRIX-E1-V1B 协议撰写 Task Order V1.0 第三部分的 9 项;第 R 节) | v1 正式运行的全部 (方法, t) 为 NOT_REACHED;按 v1 第 9.7 节末段由新版本处理(Task Order 第一部分) |
````

替换后:

````text
| v1b(草案) | 草案提交的提交时间 | 草案提交(hash 见之后的报告) | 全部 | 初稿(METRIX-E1-V1B 协议撰写 Task Order V1.0 第三部分的 9 项;第 R 节) | v1 正式运行的全部 (方法, t) 为 NOT_REACHED;按 v1 第 9.7 节末段由新版本处理(Task Order 第一部分) |
| v1b(草案,修订 1) | 修订提交的提交时间 | 修订提交(hash 见之后的报告) | 文件头“记号”;第 R、V 节;第 1、5 节;第 6.2、6.3、6.4、6.8、6.9 节;第 9.1、9.3、9.4、9.6 节;第 10–15 节;本节;`TARGET_SPACE.json` | Review Gate 第 1 次修订的第 1–11 项(逐项被替换的原句与替换后的条文见 `reports/REVISION_1_CHANGES.md`)。第 10 项的裁决(只记录,不改条文):E6(F@d0 为 3 次单独训练,G0.9 不适用)接受;E10(沿用 V1-I34、V1-I35)接受;E11 中以主机名判定同一台机器接受;S_max 读作包含该步的检查,接受;data-auditor 的写入目录按 V1-22,接受;耗时常数来自 SXM4 的说明保留;其余登记的 MINOR 不修 | Review Gate 对草案的审查意见与第 1 次修订要求,含 Owner 2026-12-04 22:10 JST 的决定(`tasks/E1V1B_REVIEW_GATE_REVISION_1.md`) |
````

### 编辑 75 · `TARGET_SPACE.json` · l_selection.flow · 修订 1 第 5 项

原句:

````text
"flow": "warmup 30 steps then constant learning rate; a learning-quantity check every 3 steps; stop at the first check with Acq >= 0.90 or after the check at step 480",
````

替换后:

````text
"flow": "warmup 30 steps then constant learning rate; two-stage learning-quantity checks as acquisition_check (coarse every 15 steps until the first a_q >= 0.50 at step q0, then fine every 3 steps); stop at the first check with a_q >= 0.80 or after the check at step 240 (S_max) (revision 1 item 5)",
````

### 编辑 76 · `TARGET_SPACE.json` · l_selection.evaluation · 修订 1 第 5 项

原句:

````text
"evaluation": "learning-quantity checks only: no full DEV evaluation (no D1, no D2, no TRAIN closed-book, no DEV-QA unread); no checkpoint saved; the overshoot tolerance does not apply",
````

替换后:

````text
"evaluation": "learning-quantity checks only: no full DEV evaluation (no D1, no D2, no TRAIN closed-book, no DEV-QA unread); no checkpoint saved",
````

### 编辑 77 · `TARGET_SPACE.json` · l_selection.rule · 修订 1 第 5 项

原句:

````text
"rule": "R = candidates with some check Acq >= 0.90 up to and including the check at step 480; |R| = 2 -> the larger learning rate (3e-4); |R| = 1 -> that candidate; R empty -> L is EXCLUDED",
````

替换后:

````text
"rule": "R = candidates REACHED at t = 0.80 by protocol 6.4 rules 1-4 (some check a_q >= 0.80 up to and including the check at step 240, and a_q - 0.80 <= 0.05 at the first such check); |R| = 2 -> the larger learning rate (3e-4); |R| = 1 -> that candidate; R empty -> L is EXCLUDED (revision 1 item 5)",
````

### 编辑 78 · `TARGET_SPACE.json` · controls.F_d0.rationale · 修订 1 第 2,3 项

原句:

````text
"rationale": "the main F runs stop at the first Acq >= 0.90 and need not reach d0 (protocol 6.3)"
````

替换后:

````text
"rationale": "the main F runs stop at the first a_q >= 0.80 and train at most S_max = 240 steps < d0 = 330 steps (protocol 6.3)"
````

### 编辑 79 · `TARGET_SPACE.json` · acquisition_check.interval_steps → coarse/fine, check_steps · 修订 1 第 4 项

原句:

````text
    "interval_steps": 3,
    "check_steps": "3, 6, 9, ..., up to the stop (at most 480; 160 checks)",
````

替换后:

````text
    "coarse_interval_steps": 15,
    "switch_threshold": "0.50",
    "fine_interval_steps": 3,
    "check_steps": "coarse: 15, 30, 45, ... until the first check with a_q >= 0.50 (its step is q0); fine: q0 + 3, q0 + 6, ... until the stop; fine checks continue even if a_q falls below 0.50 again; the check at step 240 occurs whenever training reaches it (240 is a multiple of 15 and 3); at most 1 + (240 - 15) / 3 = 76 checks per run (revision 1 item 4)",
    "coarse_stage_rule": "a_q >= t at a coarse check is handled by protocol 6.4 rules 1-4, the overshoot tolerance included",
````

### 编辑 80 · `TARGET_SPACE.json` · acquisition_check.applies_to · 修订 1 第 4 项

原句:

````text
"applies_to": ["main F, L, A runs", "L selection runs", "GPU trial runs"]
````

替换后:

````text
"applies_to": ["main F, L, A runs (two-stage)", "L selection runs (two-stage)", "GPU trial runs (checks at steps 3, 6, 9, 12 only; gpu_trial.check_steps)"]
````

### 编辑 81 · `TARGET_SPACE.json` · iso.targets (+ main_comparison, secondary) · 修订 1 第 1 项

原句:

````text
"targets": ["0.70", "0.80", "0.90"],
````

替换后:

````text
"targets": ["0.70", "0.80"],
    "main_comparison": "TEST, t = 0.80, D1-diff, Delta(A-F) and Delta(L-F), 97.5% intervals (unchanged)",
    "secondary": "every comparison at t = 0.70 is secondary: conclusion words reported only (marked secondary), not in the final status; 0.90 is no comparison point and no stop or selection condition (revision 1 item 1)",
````

### 编辑 82 · `TARGET_SPACE.json` · iso.s_max_steps, s_max_passes · 修订 1 第 3 项

原句:

````text
"s_max_steps": 480,
    "s_max_passes": 16,
````

替换后:

````text
"s_max_steps": 240,
    "s_max_passes": 8,
````

### 编辑 83 · `TARGET_SPACE.json` · iso.never_rule · 修订 1 第 3 项

原句:

````text
"never_rule": "no check with a_q >= t up to and including the check at step 480 -> NOT_REACHED for that seed, reason NEVER",
````

替换后:

````text
"never_rule": "no check with a_q >= t up to and including the check at step 240 -> NOT_REACHED for that seed, reason NEVER",
````

### 编辑 84 · `TARGET_SPACE.json` · iso.stop_rule · 修订 1 第 2 项

原句:

````text
"stop_rule": "stop after the first check with a_q >= 0.90 (and its save and full DEV evaluation), otherwise after the check at step 480",
````

替换后:

````text
"stop_rule": "stop after the first check with a_q >= 0.80 (and its save and full DEV evaluation), otherwise after the check at step 240 (revision 1 items 2, 3)",
````

### 编辑 85 · `TARGET_SPACE.json` · iso.method_rule · 修订 1 第 11 项

原句:

````text
"method_rule": "a method is comparable at t only if all 3 seeds are REACHED; otherwise NOT_REACHED; no extrapolation; no substitute seeds",
````

替换后:

````text
"method_rule": "a method is comparable at t only if all 3 seeds are REACHED; otherwise NOT_REACHED; no extrapolation; no substitute seeds; a seed of a main-experiment method NOT_REACHED at 0.80 ends that method early (segments.method_early_end): its remaining seeds are NOT_RUN and the method is NOT_REACHED at 0.80 and 0.70",
````

### 编辑 86 · `TARGET_SPACE.json` · iso.arithmetic · 修订 1 第 4 项

原句:

````text
"arithmetic": "exact (fractions.Fraction) for a_q, Acq, TEST acquisition, t, the tolerances and every comparison of protocol 6.4 and 6.5",
````

替换后:

````text
"arithmetic": "exact (fractions.Fraction) for a_q, Acq, TEST acquisition, t, the tolerances, the switch threshold 0.50 and every comparison of protocol 6.3 (switch and stop), 6.4 and 6.5",
````

### 编辑 87 · `TARGET_SPACE.json` · checkpoint_retention.disk · 修订 1 第 7 项

原句:

````text
"disk": "upper bound about 249 GB (protocol section 12); rent >= 300 GB suggested; ST18 unchanged"
````

替换后:

````text
"disk": "upper bound about 207.5 GB: 30 full checkpoints x 6.88 GB + 8 L adapters x 0.14 GB (protocol section 12); rent >= 250 GB suggested (1.2 x the bound rounded up to 50 GB); ST18 unchanged"
````

### 编辑 88 · `TARGET_SPACE.json` · training_contract.length · 修订 1 第 2,3 项

原句:

````text
      "F": "to the first check with Acq >= 0.90, at most 480 steps",
      "L": "to the first check with Acq >= 0.90, at most 480 steps",
      "A": "to the first check with Acq >= 0.90, at most 480 steps",
      "L_selection": "to the first check with Acq >= 0.90, at most 480 steps",
````

替换后:

````text
      "F": "to the first check with a_q >= 0.80, at most 240 steps",
      "L": "to the first check with a_q >= 0.80, at most 240 steps",
      "A": "to the first check with a_q >= 0.80, at most 240 steps",
      "L_selection": "to the first check with a_q >= 0.80, at most 240 steps",
````

### 编辑 89 · `TARGET_SPACE.json` · training_contract.example_order · 修订 1 第 3 项

原句:

````text
k = 1..16 at most; batches are consecutive slices (interpretation B3)
````

替换后:

````text
k = 1..11 at most (main runs and L selection at most 8 passes); batches are consecutive slices (interpretation B3)
````

### 编辑 90 · `TARGET_SPACE.json` · training_contract.stop · 修订 1 第 2,3,11 项

原句:

````text
"stop": "main runs and L selection: after the first check with Acq >= 0.90 or after the check at step 480; others: their training length",
````

替换后:

````text
"stop": "main runs and L selection: after the first check with a_q >= 0.80 or after the check at step 240; others: their training length; main runs: seeds of a method that ended early are NOT_RUN (segments.method_early_end)",
````

### 编辑 91 · `TARGET_SPACE.json` · training_contract.numbering · 修订 1 第 3 项

原句:

````text
this version uses at most s = 1..480, k = 1..16
````

替换后:

````text
this version uses at most s = 1..330, k = 1..11 (main runs and L selection at most s = 1..240, k = 1..8)
````

### 编辑 92 · `TARGET_SPACE.json` · compute_matching.recorded · 修订 1 第 8 项

原句:

````text
"recorded": "cumulative fact tokens, anchor tokens, steps, FLOPs and wall-clock at every check and every s_t (Pilot section 10, interpretation B18)"
````

替换后:

````text
"recorded": "cumulative fact tokens, anchor tokens, steps, FLOPs and wall-clock at every check, every s_t and at the end of F@d0, S, Y, Z0, P+ (Pilot section 10, interpretation B18; protocol section 11)"
````

### 编辑 93 · `TARGET_SPACE.json` · gpu.hardware.device_name_rule · 修订 1 第 9 项

原句:

````text
otherwise the trial is redone on the current machine first (protocol section 10 step 1, ST9)
````

替换后:

````text
otherwise the trial is redone on the current machine first, with an Owner approval committed under approvals/ (event gpu_trial_redo) (protocol section 10 steps T and 1, ST9)
````

### 编辑 94 · `TARGET_SPACE.json` · gpu.gpu_hours_limit_suggested (+ rule), gpu_hours_limit_alternative · 修订 1 第 7 项

原句:

````text
"gpu_hours_limit_suggested": 21.5,
    "gpu_hours_limit_alternative": "18.5 (if the planning value t_chk = 20.13 s is adopted)",
````

替换后:

````text
"gpu_hours_limit_suggested": 10.5,
    "gpu_hours_limit_rule": "smallest H with E <= 0.875 H at t_chk = 25 s, rounded up to 0.5 h (revision 1 item 7): 9.102 / 0.875 = 10.402 -> 10.5; with H = 10.5 the ST11 bound 9.1875 h holds for a measured t_chk <= 25.37 s",
    "gpu_hours_limit_alternative": "9.5 (if the planning value t_chk = 20.13 s is adopted)",
````

### 编辑 95 · `TARGET_SPACE.json` · gpu.st11_estimate (+ st11_counts) · 修订 1 第 7 项

原句:

````text
"st11_estimate": "E = [G + 31 t_load + 5580 t_F + 2400 t_L + 1440 t_A + 1760 t_chk + 47 t_ev + 42 t_save + 43 t_reload + 28 * 1.26 t_ev + 9 * 0.53 t_ev] / 3600 hours, with the preflight measurements (protocol section 12)",
````

替换后:

````text
"st11_estimate": "E = [G + 31 t_load + 4860 t_F + 1200 t_L + 720 t_A + 836 t_chk + 38 t_ev + 33 t_save + 34 t_reload + 19 * 1.26 t_ev + 9 * 0.53 t_ev] / 3600 hours, with the preflight measurements (protocol section 12)",
    "st11_counts": "upper bounds: every main and L-selection run switches to fine checks at the coarse check of step 15 and trains to 240 steps (76 checks per run, 11 runs); at most 2 s_t per main run (18); at most 18 checkpoints in the TEST list; not reduced by early stops (revision 1 items 7, 11h)",
````

### 编辑 96 · `TARGET_SPACE.json` · gpu.estimate_hours (+ expected_hours_reference) · 修订 1 第 7 项

原句:

````text
"estimate_hours": {"t_chk_20.13": 14.114, "t_chk_25.0": 16.497},
````

替换后:

````text
"estimate_hours": {"t_chk_15.0": 6.771, "t_chk_20.13": 7.968, "t_chk_25.0": 9.102, "t_chk_30.0": 10.267},
    "expected_hours_reference": {
      "status": "reference only; in no threshold; not used by ST11 (revision 1 items 7, 11h)",
      "basis": "t_chk 25 s; F and A stop at the upper end of the s_0.80 interval implied by the v1 records (F 180, 180, 180; A 180, 120, 180) and switch to fine checks at the earliest step those records allow (F 105, A 75); L selection and main L to 240 steps; s_t, saves, reloads and the TEST list as the upper bound",
      "L_checks_upper_bound": 7.253,
      "L_coarse_checks_only": 5.169,
      "per_segment_hours": {"columns": ["upper bound", "expected (L checks upper)", "expected (L coarse only)"], "1": [0.607, 0.607, 0.607], "2": [0.682, 0.682, 0.682], "3": [1.091, 1.091, 0.258], "4": [1.865, 0.936, 0.936], "5": [1.910, 0.991, 0.991], "6": [1.862, 1.862, 0.612], "7": [0.0, 0.0, 0.0], "TEST": [1.084, 1.084, 1.084], "total": [9.102, 7.253, 5.169]}
    },
````

### 编辑 97 · `TARGET_SPACE.json` · gpu_trial.gpu_hours_cap_scope · 修订 1 第 9 项

原句:

````text
"gpu_hours_cap_scope": "per trial (a redone trial counts separately)",
````

替换后:

````text
"gpu_hours_cap_scope": "per trial; one trial per machine; a BLOCKED trial is not redone on the same machine; a redo after a change of machine needs an Owner approval committed under approvals/ (event gpu_trial_redo), one approval per redo (revision 1 item 9)",
````

### 编辑 98 · `TARGET_SPACE.json` · final_status (+ early_stop); segments (new) · 修订 1 第 11 项

原句:

````text
"replaces": "v1 protocol section 9.7 item 3"
  },
````

替换后:

````text
"replaces": "v1 protocol section 9.7 item 3",
    "early_stop": "ST21 or ST22 -> final status NOT_REACHED; TEST not generated or evaluated (protocol section 13; revision 1 items 11d, 11e)"
  },
  "segments": {
    "source": "protocol section 10, segments and early stop (revision 1 item 11, Owner 2026-12-04)",
    "order": [
      {"segment": "T", "content": "GPU trial (step T)"},
      {"segment": "1", "content": "steps 1-5, to Gate D and MARGIN_RECORD"},
      {"segment": "2", "content": "steps 6-7: F@d0, S, Y and Gate 0"},
      {"segment": "3", "content": "step 7a: L selection"},
      {"segment": "4", "content": "main F, seeds 101, 202, 303"},
      {"segment": "5", "content": "main A, seeds 101, 202, 303"},
      {"segment": "6", "content": "main L, seeds 101, 202, 303; skipped if L is EXCLUDED"},
      {"segment": "7", "content": "step 9: selection freeze record"}
    ],
    "commit_rule": "at the end of each segment all its records, with the full sequence of check steps q and values a_q, are committed and pushed before the next segment",
    "decisions": "the early-stop conditions (method_early_end, ST21, ST22) are fixed numeric decisions executed by the program on DEV only (a_q), never on damage values; the Review Gate's look at pushed records between segments is a second check, not a gate; the program does not wait",
    "method_early_end": "a seed of a main-experiment method NOT_REACHED at t = 0.80 (NEVER or OVERSHOOT) -> the method is not comparable at 0.80; its seeds not yet run are not run (NOT_RUN, reason recorded); go to the next segment; the method is also NOT_REACHED at t = 0.70",
    "ST21": "at the end of segment 4, F not comparable at t = 0.80 -> stop; segments 5 and 6 not run; selection freeze record written; final status NOT_REACHED; TEST not generated or evaluated",
    "ST22": "after segments 5 and 6, A and L both not comparable at t = 0.80 (L EXCLUDED included) -> stop; selection freeze record written; final status NOT_REACHED; TEST not generated or evaluated",
    "not_a_stop": "L EXCLUDED does not stop the run (A-F remains comparable); ST3, ST19, ST20 and Gate D unchanged",
    "termination_check": "after ST21, ST22 or a method_early_end: PASS_EARLY_STOP handling (protocol section 14); segments not executed listed as NOT_PRODUCED, seeds not run as NOT_RUN",
    "estimate": "the ST11 formula is not reduced by early stops; per-segment expected GPU hours in gpu.expected_hours_reference"
  },
````

### 编辑 99 · `TARGET_SPACE.json` · counts.total_training_runs (+ note) · 修订 1 第 7 项

原句:

````text
"total_training_runs": 26,
````

替换后:

````text
"total_training_runs": 26,
    "total_training_runs_note": "upper bound; fewer after a method_early_end, ST21 or ST22",
````

### 编辑 100 · `TARGET_SPACE.json` · counts.learning_quantity_checks_upper_bound, full_dev_evaluations_upper_bound (+ 3 counts) · 修订 1 第 7 项

原句:

````text
"learning_quantity_checks_upper_bound": 1760,
    "full_dev_evaluations_upper_bound": 47,
````

替换后:

````text
"checks_per_run_upper_bound": 76,
    "learning_quantity_checks_upper_bound": 836,
    "s_t_per_main_run_upper_bound": 2,
    "full_dev_evaluations_upper_bound": 38,
    "test_list_checkpoints_upper_bound": 18,
````

### 编辑 101 · `TARGET_SPACE.json` · pending[H] · 修订 1 第 7 项

原句:

````text
{"field": "gpu.gpu_hours_limit (H)", "status": "PENDING_OWNER", "suggested": 21.5, "basis": "1.3 x E (16.497 h at t_chk 25 s) = 21.446 h rounded up to 0.5 h; protocol section 15 item 1"},
````

替换后:

````text
{"field": "gpu.gpu_hours_limit (H)", "status": "PENDING_OWNER", "suggested": 10.5, "basis": "smallest H with E (9.102 h at t_chk 25 s) <= 0.875 H: 10.402 h rounded up to 0.5 h (revision 1 item 7); protocol section 15 item 1"},
````

### 编辑 102 · `TARGET_SPACE.json` · reported_values[runs] · 修订 1 第 8,11 项

原句:

````text
"value": "every training run: configuration and seed; per check a_q and the 240 learned-fact Scores (main runs);
````

替换后:

````text
"value": "every training run: configuration and seed; per check the step q, a_q and the 240 learned-fact Scores, and q0 (main runs);
````

### 编辑 103 · `TARGET_SPACE.json` · reported_values[runs] compute accounting · 修订 1 第 8 项

原句:

````text
Acc_c, D2c; per-unit Score, CB, window NLL, D2 letter scores); compute accounting at every check and s_t; checkpoint state_sha256; finite flags
````

替换后:

````text
Acc_c, D2c; per-unit Score, CB, window NLL, D2 letter scores); compute accounting at every check, every s_t and at the end of F@d0, S, Y, Z0, P+; checkpoint state_sha256; finite flags
````

### 编辑 104 · `TARGET_SPACE.json` · reported_values[l_selection] · 修订 1 第 5 项

原句:

````text
"value": "L selection: per candidate every check a_q and the 240 learned-fact Scores, stop step, first step with Acq >= 0.90 or null, compute accounting; selected learning rate or EXCLUDED"
````

替换后:

````text
"value": "L selection: per candidate every check step q, a_q and the 240 learned-fact Scores, q0, stop step, status at t = 0.80 (s_0.80 and a_{s_0.80}, or NOT_REACHED with reason), compute accounting; selected learning rate or EXCLUDED"
````

### 编辑 105 · `TARGET_SPACE.json` · reported_values[selection_freeze_record] · 修订 1 第 6,11 项

原句:

````text
G-D5; TEST checkpoint list", "file": "metrix/e1-v1b/results/selection_freeze_record.json", "field": "l_selection, iso, comparable, dev_comparisons, d2c, g_d5, test_checkpoints"}
````

替换后:

````text
G-D5; TEST checkpoint list; seeds NOT_RUN with reason; stop code ST21 or ST22 and final status NOT_REACHED when triggered; report only: per main F and A run, a_q at steps 30, 60, 90, 120, 180 (those reached) beside the v1 rerun dose-point Acq and whether they are equal (protocol V, determinism)", "file": "metrix/e1-v1b/results/selection_freeze_record.json", "field": "l_selection, iso, comparable, dev_comparisons, d2c, g_d5, test_checkpoints, not_run, early_stop, v1_equality"}
````

### 编辑 106 · `TARGET_SPACE.json` · reported_values[termination check] · 修订 1 第 11 项

原句:

````text
PASS or PASS_EARLY_STOP with NOT_PRODUCED items
````

替换后:

````text
PASS or PASS_EARLY_STOP with NOT_PRODUCED and NOT_RUN items
````
