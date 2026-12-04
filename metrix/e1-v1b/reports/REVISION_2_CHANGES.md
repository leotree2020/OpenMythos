# METRIX-E1-V1B 协议 修订 2 与冻结:逐项的原句与替换后的条文

| 项 | 值 |
|---|---|
| 依据 | `tasks/E1V1B_REVISION_2_AND_FREEZE_OWNER_MESSAGE.md` 第一部分第 1–5 项(Review Gate 第 2 次修订要求与 Owner 的冻结指令,Owner 2026-12-05 批准) |
| 基准 | `c7ef183d459115f63b9abfd068cd7cb4e3d5ef33`(修订 1 之后的最新提交) |
| 生成 | `python3 -I metrix/e1-v1b/reports/revision2/make_rev2_changes.py`(本文件由脚本写出;完整 stdout 见 `reports/revision2/make_rev2_changes_stdout.txt`) |
| 完整性 | 把下列编辑按顺序应用于基准中的两个文件,结果与修订后的文件逐字节相同(脚本输出 “edits applied to base == working tree: True”);两个文件中没有列在这里的改动 |
| 其它文件 | 三个复制的 JSON 不改(与 v1 冻结提交逐字节相同,脚本输出 COPIED 部分);`reports/authoring/compute_estimate_v1b.py` 增加 OWNER H 部分并改写建议 H 一行的写法(第 2 项),其输出 `.txt` 重新生成;`reports/revision2/` 下的脚本与本文件为新增 |

## 各项对应的编辑

| 修订 2 第 n 项 | 编辑编号 |
|---|---|
| 1 | 7、9、12、23、25、31 |
| 2 | 3、4、6、13、14、15、16、17、18、21、23、26、27、28、33 |
| 3 | 23 |
| 4a | 20 |
| 4b | 19 |
| 4c | 8、9、32 |
| 4d | 10、11、29、30 |
| 5 | 1、2、3、5、22、23、24 |

“同步”指该处原文写有被修订的规则或数值(0.70 的无条件说法、待决的 H 等),随该项改写,不是新的规则。

## 编辑全文(原句 → 替换后;逐字)

### 编辑 1 · `METRIX_E1V1B_PROTOCOL.md` · 文件头 标题 · 修订 2 第 5 项

原句:

````text
# METRIX · E1-V1B · PROTOCOL v1b(草案)
````

替换后:

````text
# METRIX · E1-V1B · PROTOCOL v1b
````

### 编辑 2 · `METRIX_E1V1B_PROTOCOL.md` · 文件头 状态 · 修订 2 第 5 项

原句:

````text
| 状态 | **AWAITING_REVIEW_GATE**(草案,未冻结;不写 PROTOCOL_FROZEN,不打标签) |
````

替换后:

````text
| 状态 | **PROTOCOL_FROZEN**(Owner 批准,2026-12-05 JST;收到批准的时间 2026-12-04 15:26:53 UTC(2026-12-05 00:26:53 JST);原文 `tasks/E1V1B_REVISION_2_AND_FREEZE_OWNER_MESSAGE.md`。条件:修订 2 完成,且其审查没有 BLOCKER、没有未修的实质性 MAJOR(同一记录第三部分)。冻结提交的完整 hash 与该提交下本文件、四个 JSON 的 sha256 写在同目录的 `PROTOCOL_FROZEN` 文件;标签 `metrix-e1-v1b-frozen` 指向冻结提交,由 Owner 推送) |
````

### 编辑 3 · `METRIX_E1V1B_PROTOCOL.md` · 文件头 待决字段 · 修订 2 第 2、5 项

原句:

````text
| 待决字段 | 两项,见第 15 节:GPU 累计时间上限 H;学习量检查耗时 t_chk 的规划值。草案给出估算值与建议值;其余数值都已给出 |
````

替换后:

````text
| 待决字段 | 无。撰写时的两项待决(第 15 节)都已定:GPU 累计时间上限 H = 12 小时(ST7 = 12 小时,ST11 界限 = 0.875 × 12 = 10.5 小时);学习量检查耗时 t_chk 的规划值 25 秒(只用于确定 H;正式运行以预检实测值代入 ST11)。Owner 决定,2026-12-05(`tasks/E1V1B_REVISION_2_AND_FREEZE_OWNER_MESSAGE.md` 第一部分第 2 项;第 12、15、17 节);撰写时的估算值、建议值与理由保留在第 12、15 节。其余数值撰写时都已给出 |
````

### 编辑 4 · `METRIX_E1V1B_PROTOCOL.md` · V 自查表第 3 行 · 修订 2 第 2(同步) 项

原句:

````text
| 3. 待决字段 | H;学习量检查耗时 t_chk 的规划值。估算值、建议值与理由见第 15 节;没有其它待决字段,没有未给数值的门槛 |
````

替换后:

````text
| 3. 待决字段 | H;学习量检查耗时 t_chk 的规划值。估算值、建议值与理由见第 15 节;没有其它待决字段,没有未给数值的门槛(修订 2 第 2 项之后两项都已定:H = 12 小时,t_chk 的规划值 25 秒;本行保留为撰写时 Task Order 第四部分第 3 项的自查记录) |
````

### 编辑 5 · `METRIX_E1V1B_PROTOCOL.md` · 0 Git 出处 冻结标签名 · 修订 2 第 5 项

原句:

````text
| 冻结标签名 | `metrix-e1-v1b-frozen`(冻结时由 Owner 推送;Executor 不推送标签) |
````

替换后:

````text
| 冻结标签名 | `metrix-e1-v1b-frozen`,指向冻结提交(由 Owner 推送;Executor 不推送标签)。冻结提交的完整 hash 与该提交下本文件、四个 JSON 的 sha256 见同目录 `PROTOCOL_FROZEN`(状态见文件头) |
````

### 编辑 6 · `METRIX_E1V1B_PROTOCOL.md` · 0 三个复制的 JSON 与 TARGET_SPACE.json 末项 · 修订 2 第 2(同步) 项

原句:

````text
报告清单与待决字段。本文件与
````

替换后:

````text
报告清单与原待决字段的已定值(`owner_decisions`;`pending` 为空)。本文件与
````

### 编辑 7 · `METRIX_E1V1B_PROTOCOL.md` · 6.4 第 5 条 · 修订 2 第 1 项

原句:

````text
主实验中某方法的某个种子在 t = 0.80 为 NOT_REACHED 时,按第 10 节“分段执行与提前停止”第 c 款,该方法尚未运行的种子记为 NOT_RUN,该方法在 t = 0.80 与 t = 0.70 都记为 NOT_REACHED(修订 1 第 11c 项)。
````

替换后:

````text
主实验中某方法的某个种子在 t = 0.80 为 NOT_REACHED 时,按第 10 节“分段执行与提前停止”第 c 款,该方法尚未运行的种子记为 NOT_RUN,该方法在 t = 0.80 记为 NOT_REACHED(修订 1 第 11c 项)。方法内提前结束之后,该方法在 t = 0.70 的状态仍按第 6.4 节第 5 条(本条)判定,其中记为 NOT_RUN 的种子在每个 t 都算作不是 REACHED。因此:触发提前结束的是最后一个种子(303)且三个种子在 0.70 都是 REACHED 时,该方法在 0.70 可比较;有任何种子为 NOT_RUN 时,该方法在 0.70 不可比较(修订 2 第 1 项)。
````

### 编辑 8 · `METRIX_E1V1B_PROTOCOL.md` · 6.8 第 2 条 NOT_RUN · 修订 2 第 4c 项

原句:

````text
状态 NOT_RUN(第 10 节“分段执行与提前停止”第 c 款)时,原因(触发的方法、种子与该种子在 t = 0.80 的原因)。
````

替换后:

````text
状态 NOT_RUN 时,原因(触发的方法、种子与该种子在 t = 0.80 的原因;ST21 时另记停止码 ST21)。记为 NOT_RUN 的种子是:第 10 节“分段执行与提前停止”第 c 款的方法内提前结束之后该方法尚未运行的种子;ST21(第 13 节)时未运行的 A、L 各种子(L 为 EXCLUDED 时只有 A 的三个种子,L 的种子仍按第 6.9 节记为 NOT_REACHED,原因 EXCLUDED)(修订 2 第 4c 项)。
````

### 编辑 9 · `METRIX_E1V1B_PROTOCOL.md` · 9.6 NOT_REACHED 的定义 · 修订 2 第 1(同步)、4c 项

原句:

````text
替换为:「- **NOT_REACHED**:某方法在某比较点上至少一个种子为 NOT_REACHED(第 6.4 节第 2、3 条,原因 NEVER 或 OVERSHOOT),或该方法为 EXCLUDED(第 6.9 节),或该方法在主实验中方法内提前结束(第 6.4 节第 5 条、第 10 节“分段执行与提前停止”第 c 款;尚未运行的种子记为 NOT_RUN);该方法在该点不参与任何比较,不外推。」(第 2 项)
````

替换后:

````text
替换为:「- **NOT_REACHED**:某方法在某比较点上至少一个种子为 NOT_REACHED(第 6.4 节第 2、3 条,原因 NEVER 或 OVERSHOOT)或 NOT_RUN(记为 NOT_RUN 的种子在每个比较点都算作不是 REACHED,第 6.4 节第 5 条;NOT_RUN 的种子是第 10 节“分段执行与提前停止”第 c 款的方法内提前结束之后该方法尚未运行的种子,以及 ST21 时未运行的 A、L 各种子(L 为 EXCLUDED 时只有 A 的),第 6.8 节第 2 条),或该方法为 EXCLUDED(第 6.9 节);该方法在该点不参与任何比较,不外推。方法内提前结束之后,该方法在 t = 0.70 是否可比较按第 6.4 节第 5 条判定(触发的是最后一个种子 303 且三个种子在 0.70 都是 REACHED 时可比较)。」(第 2 项;修订 2 第 1、4c 项)
````

### 编辑 10 · `METRIX_E1V1B_PROTOCOL.md` · 10 分段执行与提前停止 第 a 款(段 T) · 修订 2 第 4d 项

原句:

````text
a. 正式运行按下列各段依次执行;每段结束时把该段的全部记录(含每次学习量检查的步数 q 与 a_q 的完整序列)提交并推送,然后才进入下一段:段 T(GPU 试跑,第 T 步);
````

替换后:

````text
a. 按下列各段依次执行;每段结束时把该段的全部记录(含每次学习量检查的步数 q 与 a_q 的完整序列)提交并推送,然后才进入下一段:段 T(GPU 试跑,第 T 步;在正式运行之前,不属于正式运行);
````

### 编辑 11 · `METRIX_E1V1B_PROTOCOL.md` · 10 分段执行与提前停止 第 a 款(段 1 至段 7) · 修订 2 第 4d 项

原句:

````text
段 7(第 9 步:选择冻结记录)。主实验的顺序由此定为
````

替换后:

````text
段 7(第 9 步:选择冻结记录)。段 1 至段 7 属于正式运行(修订 2 第 4d 项)。主实验的顺序由此定为
````

### 编辑 12 · `METRIX_E1V1B_PROTOCOL.md` · 10 分段执行与提前停止 第 c 款 · 修订 2 第 1 项

原句:

````text
直接进入下一段。该方法在 t = 0.70 也记为 NOT_REACHED。
````

替换后:

````text
直接进入下一段。方法内提前结束之后,该方法在 t = 0.70 的状态仍按第 6.4 节第 5 条判定,其中记为 NOT_RUN 的种子在每个 t 都算作不是 REACHED。因此:触发提前结束的是最后一个种子(303)且三个种子在 0.70 都是 REACHED 时,该方法在 0.70 可比较;有任何种子为 NOT_RUN 时,该方法在 0.70 不可比较(修订 2 第 1 项)。
````

### 编辑 13 · `METRIX_E1V1B_PROTOCOL.md` · 10 算力边界 · 修订 2 第 2 项

原句:

````text
累计 GPU 时间 ≤ H(第 12 节;Owner 待决);
````

替换后:

````text
累计 GPU 时间 ≤ H = 12 小时(第 12 节;Owner 决定,修订 2 第 2 项);
````

### 编辑 14 · `METRIX_E1V1B_PROTOCOL.md` · 12 GPU 累计时间上限 H · 修订 2 第 2 项

原句:

````text
- **GPU 累计时间上限 H**:**Owner 待决**(第 15 节第 1 项)。ST7 = H;ST11 的界限 = 0.875 × H。不沿用 v1 的 9 小时。
````

替换后:

````text
- **GPU 累计时间上限 H = 12 小时**(Owner 决定,2026-12-05;`tasks/E1V1B_REVISION_2_AND_FREEZE_OWNER_MESSAGE.md` 第一部分第 2 项;第 15 节第 1 项):ST7 = 12 小时;ST11 的界限 = 0.875 × 12 = 10.5 小时。不沿用 v1 的 9 小时。理由:t_chk 的规划值 25 秒没有实测依据(下一条);按修订 1 第 7 项的规则得到的 H = 10.5 小时下,t_chk 的余量只有约 0.37 秒;H = 12 小时时 t_chk = 30 秒的 E(10.267 小时)仍在界限之内(“H 的确定”一条)。
````

### 编辑 15 · `METRIX_E1V1B_PROTOCOL.md` · 12 学习量检查的耗时 t_chk(规划值) · 修订 2 第 2 项

原句:

````text
所以草案建议的规划值为 **25 秒**(第 15 节第 2 项)。
````

替换后:

````text
所以规划值为 **25 秒**(已定:修订 2 第 2 项;第 15 节第 2 项)。
````

### 编辑 16 · `METRIX_E1V1B_PROTOCOL.md` · 12 H 的建议 → H 的确定 · 修订 2 第 2 项

原句:

````text
- **H 的建议**(替换草案的“1.3 倍”规则;修订 1 第 7 项):H 的建议值 = 使 t_chk = 25 秒时 E ≤ 0.875 × H 的最小值,向上取到 0.5 小时:E = 9.102 小时,E / 0.875 = 10.40 小时 → **10.5 小时**(ST11 界限 9.1875 小时;第 15 节第 1 项)。在 H = 10.5 小时下,预检实测的 t_chk ≤ 25.37 秒时 ST11 不触发(其它常数如 v1);t_chk 的规划值 25 秒没有实测依据(见上),余量 0.37 秒。
````

替换后:

````text
- **H 的确定**(修订 1 第 7 项的规则;修订 2 第 2 项的 Owner 决定):修订 1 第 7 项的规则(使 t_chk = 25 秒时 E ≤ 0.875 × H 的最小值,向上取到 0.5 小时)给出 10.5 小时(E = 9.102 小时,E / 0.875 = 10.40 小时;ST11 界限 9.1875 小时);在该 H 下,其它常数如 v1 时使 E 等于界限的 t_chk 为 25.3667 秒(向下舍入到 0.01 秒为 25.36 秒),只比规划值 25 秒多约 0.37 秒。Owner 定 **H = 12 小时**(ST11 界限 10.5 小时;第 15 节第 1 项)。在 H = 12 小时下,其它常数如 v1 时:t_chk = 25 秒的 E 为 9.102 小时,t_chk = 30 秒的 E 为 10.267 小时,都在界限之内;使 E 等于界限的 t_chk 的精确值为 41612264124221673 / 1342400000000000 秒 = 30.998408912…秒,向下舍入到 0.01 秒为 **30.99 秒**(E(30.99 秒) = 10.49804… 小时 ≤ 10.5 小时;E(31.00 秒) = 10.50037… 小时 > 10.5 小时;`reports/authoring/compute_estimate_v1b.txt` 的 OWNER H 部分)。这些数值只用于规划:正式运行的 ST11 以本版预检实测的 t_chk 与其它常数代入上面的公式。
````

### 编辑 17 · `METRIX_E1V1B_PROTOCOL.md` · 13 ST7 · 修订 2 第 2 项

原句:

````text
替换为:「- ST7:上限为 H(第 12 节;Owner 待决,第 15 节第 1 项)。」
````

替换后:

````text
替换为:「- ST7:上限为 H = 12 小时(第 12 节;Owner 决定,第 15 节第 1 项)。」
````

### 编辑 18 · `METRIX_E1V1B_PROTOCOL.md` · 13 ST11 · 修订 2 第 2 项

原句:

````text
替换为:「- ST11:界限为 0.875 × H,估算按本版第 12 节的公式(含 t_chk)。」
````

替换后:

````text
替换为:「- ST11:界限为 0.875 × H = 0.875 × 12 = 10.5 小时,估算按本版第 12 节的公式(含 t_chk;正式运行以预检实测值代入)。」
````

### 编辑 19 · `METRIX_E1V1B_PROTOCOL.md` · 14 提前结束 情形 (c) · 修订 2 第 4b 项

原句:

````text
修订 1 第 11g 项),有种子记为 NOT_RUN。这三种情形下
````

替换后:

````text
修订 1 第 11g 项),有种子为 NOT_REACHED 或 NOT_RUN(修订 2 第 4b 项)。这三种情形下
````

### 编辑 20 · `METRIX_E1V1B_PROTOCOL.md` · 14 提前结束 末句 · 修订 2 第 4a 项

原句:

````text
不属于以上两种情形,结论为 FAIL
````

替换后:

````text
不属于以上三种情形(修订 2 第 4a 项),结论为 FAIL
````

### 编辑 21 · `METRIX_E1V1B_PROTOCOL.md` · 15 标题与表 · 修订 2 第 2 项

原句:

````text
## 15. 待决字段(替换 v1 第 15 节;第 6 项)

| # | 字段 | 估算值 | 建议值 | 理由 |
|---|---|---|---|---|
| 1 | GPU 累计时间上限 H(ST7 = H;ST11 界限 = 0.875 × H) | E = 9.10 小时(上限,t_chk 取规划值 25 秒);7.97 小时(上限,t_chk 20.13 秒);按 v1 记录推知的预期值 5.17–7.25 小时(只供参考,第 12 节) | **10.5 小时**(ST11 界限 9.1875 小时) | 修订 1 第 7 项的规则:使 t_chk = 25 秒时 E ≤ 0.875 × H 的最小值(9.102 / 0.875 = 10.40 小时),向上取到 0.5 小时;在 H = 10.5 小时下,预检实测的 t_chk ≤ 25.37 秒时 ST11 不触发(其它常数如 v1)。若采用 t_chk = 20.13 秒,按同一规则 H 为 9.5 小时(第 12 节) |
| 2 | 学习量检查耗时 t_chk 的规划值(只用于确定 H;正式运行用预检实测值) | 20.13 秒(token 模型);22.31 秒(不计 D2 补齐);17.81 秒(Pilot 换算) | **25 秒** | 三个估算中最大的 22.31 秒向上取整,并为每次检查不随 token 数变化的固定开销留出余量;v1 没有实测值(第 12 节) |
````

替换后:

````text
## 15. 原待决字段的已定值(替换 v1 第 15 节;第 6 项;修订 2 第 2 项)

撰写时只有以下两项为待决;现都已定(Owner 决定,2026-12-05;`tasks/E1V1B_REVISION_2_AND_FREEZE_OWNER_MESSAGE.md` 第一部分第 2 项)。撰写时的估算值、建议值与理由保留在表中,只作记录。

| # | 字段 | 已定值 | 撰写时的估算值 | 撰写时的建议值与理由 |
|---|---|---|---|---|
| 1 | GPU 累计时间上限 H(ST7 = H;ST11 界限 = 0.875 × H) | **H = 12 小时**:ST7 = 12 小时;ST11 界限 = 0.875 × 12 = 10.5 小时(Owner 决定;理由见第 12 节“GPU 累计时间上限 H”与“H 的确定”两条) | E = 9.10 小时(上限,t_chk 取规划值 25 秒);7.97 小时(上限,t_chk 20.13 秒);按 v1 记录推知的预期值 5.17–7.25 小时(只供参考,第 12 节) | 建议 10.5 小时(ST11 界限 9.1875 小时):修订 1 第 7 项的规则,使 t_chk = 25 秒时 E ≤ 0.875 × H 的最小值(9.102 / 0.875 = 10.40 小时),向上取到 0.5 小时;在 H = 10.5 小时下 t_chk 的余量只有约 0.37 秒(第 12 节)。若采用 t_chk = 20.13 秒,按同一规则 H 为 9.5 小时(第 12 节) |
| 2 | 学习量检查耗时 t_chk 的规划值(只用于确定 H) | **25 秒**;正式运行以预检实测值代入 ST11(第 10 节第 2 步) | 20.13 秒(token 模型);22.31 秒(不计 D2 补齐);17.81 秒(Pilot 换算) | 建议 25 秒:三个估算中最大的 22.31 秒向上取整,并为每次检查不随 token 数变化的固定开销留出余量;v1 没有实测值(第 12 节) |
````

### 编辑 22 · `METRIX_E1V1B_PROTOCOL.md` · 17 修订 1 一行(提交与时间) · 修订 2 第 5 项

原句:

````text
| v1b(草案,修订 1) | 修订提交的提交时间 | 修订提交(hash 见之后的报告) |
````

替换后:

````text
| v1b(草案,修订 1) | 2026-12-04 14:17:21(修订提交的提交时间) | `31bee3f3de0f23431a0e349c7b813e38334d3ecb`(被审查的树 `1154ce89a3b6118c9f118ad4302d08a1894be167`;报告 `reports/REVISION_1_REPORT.md`,报告提交 `c7ef183d459115f63b9abfd068cd7cb4e3d5ef33`) |
````

### 编辑 23 · `METRIX_E1V1B_PROTOCOL.md` · 17 修订 2 与冻结各行 · 修订 2 第 1、2、3、4、5 项

原句:

````text
含 Owner 2026-12-04 22:10 JST 的决定(`tasks/E1V1B_REVIEW_GATE_REVISION_1.md`) |
````

替换后:

````text
含 Owner 2026-12-04 22:10 JST 的决定(`tasks/E1V1B_REVIEW_GATE_REVISION_1.md`) |
| v1b | 2026-12-04 15:26:53(收到修订 2 与冻结指令的时间;Owner 批准日期为 2026-12-05 JST) | 冻结提交(完整 hash 见 `PROTOCOL_FROZEN`) | 第 6.4 节第 5 条;第 10 节“分段执行与提前停止”第 c 款;同步:第 9.6 节 NOT_REACHED 的定义,`TARGET_SPACE.json: iso.method_rule`、`segments.method_early_end` | 修订 2 第 1 项(第 11c 项的更正):删去“该方法在 t = 0.70 也记为 NOT_REACHED”的无条件说法;方法内提前结束之后,该方法在 t = 0.70 的状态仍按第 6.4 节第 5 条判定,记为 NOT_RUN 的种子在每个 t 都算作不是 REACHED;触发提前结束的是最后一个种子(303)且三个种子在 0.70 都是 REACHED 时,该方法在 0.70 可比较,有任何种子为 NOT_RUN 时不可比较 | Review Gate 第 2 次修订要求第一部分第 1 项(`tasks/E1V1B_REVISION_2_AND_FREEZE_OWNER_MESSAGE.md`;答复修订 1 报告第 8 部分第 1 项) |
| v1b | 2026-12-04 15:26:53(收到修订 2 与冻结指令的时间;Owner 批准日期为 2026-12-05 JST) | 冻结提交(完整 hash 见 `PROTOCOL_FROZEN`) | 文件头“待决字段”;第 V 节自查表第 3 行;第 0 节“三个复制的 JSON 与 TARGET_SPACE.json”末项;第 10 节“算力边界”;第 12 节“GPU 累计时间上限 H”“学习量检查的耗时”与“H 的确定”(原“H 的建议”);第 13 节 ST7、ST11;第 15 节;`TARGET_SPACE.json: gpu`、`pending`、`owner_decisions`(新);`reports/authoring/compute_estimate_v1b.py` 与其输出 | 修订 2 第 2 项:H = 12 小时;ST7 = 12 小时;ST11 界限 = 0.875 × 12 = 10.5 小时;第 12 节写入理由;删去“t_chk ≤ 25.37 秒时 ST11 不触发”一类向上舍入的写法,改为 H = 12 小时下使 E 等于界限的 t_chk 精确值(30.998408912…秒)向下舍入到 0.01 秒(30.99 秒);第 15 节的两项待决写为已定(H = 12 小时;t_chk 的规划值 25 秒,正式运行以预检实测值代入 ST11) | Owner 决定,2026-12-05(`tasks/E1V1B_REVISION_2_AND_FREEZE_OWNER_MESSAGE.md` 第一部分第 2 项):t_chk 的规划值 25 秒没有实测依据,H = 10.5 小时时 t_chk 的余量只有约 0.37 秒;H = 12 小时时 t_chk = 30 秒的 E(10.267 小时)仍在界限之内 |
| v1b | 2026-12-04 15:26:53(收到修订 2 与冻结指令的时间;Owner 批准日期为 2026-12-05 JST) | 冻结提交(只记录,条文不改) | 第 10 节“分段执行与提前停止”第 a 款末句;`TARGET_SPACE.json: segments`(条文不改) | 修订 2 第 3 项:段 5、段 6 的种子顺序为 101、202、303(修订 1 时由 Executor 补出,登记 C1-7):确认,条文不改 | Review Gate 确认(`tasks/E1V1B_REVISION_2_AND_FREEZE_OWNER_MESSAGE.md` 第一部分第 3 项) |
| v1b | 2026-12-04 15:26:53(收到修订 2 与冻结指令的时间;Owner 批准日期为 2026-12-05 JST) | 冻结提交(完整 hash 见 `PROTOCOL_FROZEN`) | 第 14 节“提前结束”的情形 (c) 与末句;第 9.6 节 NOT_REACHED 的定义、第 6.8 节第 2 条;第 10 节“分段执行与提前停止”第 a 款;同步:`TARGET_SPACE.json: segments.order`(段 T)、`segments.formal_run`(新)、`segments.ST21` | 修订 2 第 4 项(只改措辞,不改规则):(a)第 14 节末句“以上两种情形”改为“以上三种情形”;(b)第 14 节情形 (c) 改为“有种子为 NOT_REACHED 或 NOT_RUN”;(c)第 9.6、6.8 节写明 ST21 时未运行的 A、L 各种子记为 NOT_RUN(L 为 EXCLUDED 时 L 的种子仍按第 6.9 节记为 EXCLUDED);(d)第 10 节第 a 款写明段 T 在正式运行之前、不属于正式运行,段 1 至段 7 属于正式运行 | Review Gate 第 2 次修订要求第一部分第 4 项(修订 1 登记的 C1-1、C1-14、C1-13、C1-2) |
| v1b | 2026-12-04 15:26:53(收到修订 2 与冻结指令的时间;Owner 批准日期为 2026-12-05 JST) | 冻结提交(完整 hash 见 `PROTOCOL_FROZEN`) | 文件头(标题、状态、待决字段);第 0 节“冻结标签名”;本节(修订 1 一行补入提交与时间;修订 2 与冻结各行);`TARGET_SPACE.json: version`、`status`、`frozen` | 修订 2 第 5 项与冻结:标题去掉“(草案)”;状态 AWAITING_REVIEW_GATE → PROTOCOL_FROZEN;`TARGET_SPACE.json` 的 `version` v1b-draft → v1b、`status` → PROTOCOL_FROZEN、`frozen`(原为 null)写入批准记录;本节补入修订 1、修订 2 与冻结。三个复制的 JSON 不改:与 v1 冻结提交逐字节相同,其中的 `protocol`、`version`、`status`、`frozen` 是 v1 的记录(第 0 节)。第 R 节修订总表不补修订 2 的记号(修订 2 改动的节在表中都已列为替换或改动)。修订 2 逐处被替换的原句与替换后的条文见 `reports/REVISION_2_CHANGES.md` | Owner 批准并冻结,2026-12-05(`tasks/E1V1B_REVISION_2_AND_FREEZE_OWNER_MESSAGE.md`);冻结的条件:修订 2 完成,其审查没有 BLOCKER、没有未修的实质性 MAJOR(同一记录第三部分)。Review Gate 2026-12-05 核对后接受修订 1(同一记录) |
````

### 编辑 24 · `TARGET_SPACE.json` · version, status, frozen · 修订 2 第 5 项

原句:

````text
  "version": "v1b-draft",
  "status": "AWAITING_REVIEW_GATE",
  "frozen": null,
````

替换后:

````text
  "version": "v1b",
  "status": "PROTOCOL_FROZEN",
  "frozen": {
    "approved_by": "Owner",
    "approval_date_jst": "2026-12-05",
    "received_utc": "2026-12-04T15:26:53Z",
    "approval_record": "metrix/e1-v1b/tasks/E1V1B_REVISION_2_AND_FREEZE_OWNER_MESSAGE.md (issuing the message is the approval)",
    "review_gate": "revision 2, items 1-5 of part 1 of the same record (protocol section 17); revision 1 accepted by the Review Gate on 2026-12-05 (same record)",
    "condition": "revision 2 done and no BLOCKER and no unfixed substantive MAJOR in its review (part 3 of the same record)",
    "freeze_record": "metrix/e1-v1b/PROTOCOL_FROZEN (full hash of the freeze commit; sha256 of the protocol and the four JSON files at that commit)",
    "tag": "metrix-e1-v1b-frozen, pointing to the freeze commit, pushed by the Owner"
  },
````

### 编辑 25 · `TARGET_SPACE.json` · iso.method_rule · 修订 2 第 1 项

原句:

````text
its remaining seeds are NOT_RUN and the method is NOT_REACHED at 0.80 and 0.70",
````

替换后:

````text
its remaining seeds are NOT_RUN and the method is NOT_REACHED at 0.80; after the early end its status at 0.70 is still decided by this rule, a seed NOT_RUN counting as not REACHED at every t: comparable at 0.70 if the last seed (303) triggered the early end and all three seeds are REACHED at 0.70, not comparable if any seed is NOT_RUN (revision 2 item 1)",
````

### 编辑 26 · `TARGET_SPACE.json` · gpu.gpu_hours_limit, _status, _reason (new), _rule, _alternative, st7 · 修订 2 第 2 项

原句:

````text
    "gpu_hours_limit": null,
    "gpu_hours_limit_status": "PENDING_OWNER (protocol section 15 item 1)",
    "gpu_hours_limit_suggested": 10.5,
    "gpu_hours_limit_rule": "smallest H with E <= 0.875 H at t_chk = 25 s, rounded up to 0.5 h (revision 1 item 7): 9.102 / 0.875 = 10.402 -> 10.5; with H = 10.5 the ST11 bound 9.1875 h holds for a measured t_chk <= 25.37 s",
    "gpu_hours_limit_alternative": "9.5 (if the planning value t_chk = 20.13 s is adopted)",
    "st7": "H",
````

替换后:

````text
    "gpu_hours_limit": 12,
    "gpu_hours_limit_status": "DECIDED by the Owner, 2026-12-05 (metrix/e1-v1b/tasks/E1V1B_REVISION_2_AND_FREEZE_OWNER_MESSAGE.md part 1 item 2; protocol sections 12, 13, 15 item 1)",
    "gpu_hours_limit_reason": "the t_chk planning value 25 s has no measurement; with H = 10.5 h the t_chk margin is only about 0.37 s; with H = 12 h, E at t_chk = 30 s (10.267 h) is still within the ST11 bound (protocol section 12)",
    "gpu_hours_limit_suggested": 10.5,
    "gpu_hours_limit_rule": "revision-1 suggestion (record): smallest H with E <= 0.875 H at t_chk = 25 s, rounded up to 0.5 h (revision 1 item 7): 9.102 / 0.875 = 10.402 -> 10.5; with H = 10.5 h, E equals the ST11 bound 9.1875 h at t_chk = 25.3667 s (other constants as in v1), a margin of about 0.37 s",
    "gpu_hours_limit_alternative": "9.5 (record: by the same rule, had the planning value t_chk = 20.13 s been adopted)",
    "st7": "H = 12 hours",
````

### 编辑 27 · `TARGET_SPACE.json` · gpu.st11_bound, st11_t_chk_at_bound (new) · 修订 2 第 2 项

原句:

````text
"st11_bound": "0.875 * H",
````

替换后:

````text
"st11_bound": "0.875 * H = 0.875 * 12 = 10.5 hours",
    "st11_t_chk_at_bound": "with the other constants as in v1, E equals 10.5 h at t_chk = 41612264124221673/1342400000000000 s = 30.998408912... s (exact), 30.99 s rounded down to 0.01 s; E = 9.102 h at t_chk = 25 s and 10.267 h at 30 s (reports/authoring/compute_estimate_v1b.txt, OWNER H); planning only: the formal run puts the preflight measurements into ST11",
````

### 编辑 28 · `TARGET_SPACE.json` · gpu.t_chk_planning_value_seconds (renamed), t_chk_status · 修订 2 第 2 项

原句:

````text
    "t_chk_planning_value_suggested_seconds": 25.0,
    "t_chk_status": "PENDING_OWNER (planning value only; protocol section 15 item 2); the formal run uses the preflight measurement",
````

替换后:

````text
    "t_chk_planning_value_seconds": 25.0,
    "t_chk_status": "DECIDED (revision 2 item 2; protocol section 15 item 2): planning value 25 s, used only to set H; the formal run uses the preflight measurement in ST11",
````

### 编辑 29 · `TARGET_SPACE.json` · segments.order (segment T) · 修订 2 第 4d 项

原句:

````text
{"segment": "T", "content": "GPU trial (step T)"},
````

替换后:

````text
{"segment": "T", "content": "GPU trial (step T); before the formal run, not part of it (revision 2 item 4d)"},
````

### 编辑 30 · `TARGET_SPACE.json` · segments.formal_run (new) · 修订 2 第 4d 项

原句:

````text
      {"segment": "7", "content": "step 9: selection freeze record"}
    ],
````

替换后:

````text
      {"segment": "7", "content": "step 9: selection freeze record"}
    ],
    "formal_run": "segments 1 to 7; segment T is not part of the formal run (protocol section 10 a; revision 2 item 4d)",
````

### 编辑 31 · `TARGET_SPACE.json` · segments.method_early_end · 修订 2 第 1 项

原句:

````text
go to the next segment; the method is also NOT_REACHED at t = 0.70",
````

替换后:

````text
go to the next segment. After the early end the method's status at t = 0.70 is still decided by protocol 6.4 rule 5, a seed NOT_RUN counting as not REACHED at every t: if the last seed (303) triggered the early end and all three seeds are REACHED at 0.70, the method is comparable at 0.70; if any seed is NOT_RUN, it is not comparable at 0.70 (revision 2 item 1)",
````

### 编辑 32 · `TARGET_SPACE.json` · segments.ST21 · 修订 2 第 4c 项

原句:

````text
"ST21": "at the end of segment 4, F not comparable at t = 0.80 -> stop; segments 5 and 6 not run;
````

替换后:

````text
"ST21": "at the end of segment 4, F not comparable at t = 0.80 -> stop; segments 5 and 6 not run (the seeds of A, and of L unless L is EXCLUDED, are NOT_RUN; protocol 6.8 item 2, 9.6; revision 2 item 4c);
````

### 编辑 33 · `TARGET_SPACE.json` · pending, owner_decisions (new) · 修订 2 第 2 项

原句:

````text
  "pending": [
    {"field": "gpu.gpu_hours_limit (H)", "status": "PENDING_OWNER", "suggested": 10.5, "basis": "smallest H with E (9.102 h at t_chk 25 s) <= 0.875 H: 10.402 h rounded up to 0.5 h (revision 1 item 7); protocol section 15 item 1"},
    {"field": "gpu.t_chk_planning_value_suggested_seconds", "status": "PENDING_OWNER", "suggested": 25.0, "basis": "largest of the three estimates (22.31 s) rounded up with an allowance for per-check fixed costs; protocol section 15 item 2"}
  ],
````

替换后:

````text
  "pending": [],
  "owner_decisions": [
    {"field": "gpu.gpu_hours_limit (H)", "value": 12, "unit": "hours", "st7": "12 hours", "st11_bound": "10.5 hours", "decided": "Owner, 2026-12-05 (metrix/e1-v1b/tasks/E1V1B_REVISION_2_AND_FREEZE_OWNER_MESSAGE.md part 1 item 2)", "suggested_at_authoring": 10.5, "protocol": "sections 12, 13 (ST7, ST11), 15 item 1"},
    {"field": "gpu.t_chk_planning_value_seconds", "value": 25.0, "unit": "seconds", "use": "planning value used only to set H; the formal run uses the preflight measurement in ST11", "decided": "Owner, 2026-12-05 (same record, part 1 item 2)", "suggested_at_authoring": 25.0, "protocol": "sections 12, 15 item 2"}
  ],
````
