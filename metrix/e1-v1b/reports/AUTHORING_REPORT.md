# METRIX-E1-V1B 协议撰写报告

| 项 | 值 |
|---|---|
| Task ID | METRIX-E1-V1B 协议撰写 Task Order V1.0(`tasks/E1V1B_PROTOCOL_TASK_ORDER_V1.md`;Owner 2026-12-04 批准) |
| 状态 | **AWAITING_REVIEW_GATE**。草案未冻结:没有 PROTOCOL_FROZEN,没有标签,没有 PR |
| 第 2 轮之后仍开着的项 | data-auditor 第 2 轮 **BLOCK**(只作参考;报告清单漏列 F@d0、S、Y、Z0、P+ 训练结束时的算力记录,B2-1);code-reviewer 第 2 轮 **MAJOR**(试跑上限改为每次 0.5 小时,总量无上限,偏离 Task Order 第 7 项,B2-2)。按 Task Order 第五部分第 4 项,第 2 轮之后停止修改,原样交 Review Gate |
| 分支 | `metrix-e1-v1b-protocol-v1`(起点 `metrix-e1-v1-protocol-v1` @ `a8de7a438cdf2cbb0b205ee0fd64071091967ed2`) |
| 运行环境 | 主机 `vm`(Claude Code 云容器,只用 CPU)。没有下载或加载模型权重、没有训练或评测、没有生成或读取任何 TEST;只做普通推送,没有 force push、标签或 PR;`metrix/e1-pilot/`、`metrix/e1-v1/` 与两个 agent 定义没有改动(`reports/pushes/final_checks.txt`:`git diff --name-only a8de7a43 HEAD -- . ':(exclude)metrix/e1-v1b'` 为空) |

路径相对于 `metrix/e1-v1b/`。

## 1. 提交(上限 4 个,用了 4 个)

| # | 提交 | 内容 |
|---|---|---|
| 1 | `c7664fdeea6e1da682867905ed4001e09f4fe939` | 证据提交:Task Order 原文与收到时间(`tasks/E1V1B_PROTOCOL_TASK_ORDER_V1.md`)、第 0 步的 agent 定义比对(`reports/step0_compare.txt`) |
| 2 | `ef10465b9631c6b650c88dd80c8bf96828373578` | 草案提交:第 1 轮审查的暂存树 `15a3ed20a498a3a086315547a836dc5bff70beb2` 加第 1 轮审查记录(`reviews/tree-15a3ed20a498/`、`audit/da_r1_*`) |
| 3 | `c9695cb9a2c12a6cf6721253c6d473817dda5422` | 修订提交:第 1 轮 5 个 MAJOR 的修正,即第 2 轮审查的暂存树 `2ceb37be1ae0b31dcc114ec708ecc6c6bc551956`,加第 2 轮审查记录(`reviews/tree-2ceb37be1ae0/`、`audit/da_r2_*`) |
| 4 | 本提交 | 报告提交(不经审查,只含报告与记录):本文件、`reports/DEFERRED_MINORS.md` 第 2 节与合计、`reports/pushes/` |

两次被审查的树与对应提交中的交付物逐 blob 相同(`reports/pushes/final_checks.txt`)。推送输出:`reports/pushes/push_draft_ef10465.txt`、`push_revision_c9695cb.txt`;证据提交的推送输出没有保存,它是远端分支的祖先(同文件)。

## 2. 审查结论与轮数(各 2 轮,调用的第一句照 `metrix/CLAUDE.md` 第 5 节第 6 条;每轮调用前 tools 行比对一致)

| 轮 | 对象 | code-reviewer | data-auditor(只作参考,`metrix/CLAUDE.md` 第 10 节) | 原始输出 |
|---|---|---|---|---|
| 1 | 暂存树 `15a3ed20` | PASS:0 BLOCKER、5 MAJOR、17 MINOR | PASS:第四部分第 1、2 项与三个 JSON 的 sha256 独立复算一致;1 个 MINOR | `reviews/tree-15a3ed20a498/{code-reviewer,data-auditor}_r1.md`,调用文字 `*_r1_invocation.txt`,`step0_tools.txt`;脚本与完整 stdout `audit/da_r1_*` |
| 2 | 暂存树 `2ceb37be` | PASS:0 BLOCKER、1 MAJOR、13 MINOR | **BLOCK**:C 项(报告清单)一处;A、B、D、E 一致 | `reviews/tree-2ceb37be1ae0/{code-reviewer,data-auditor}_r2.md`,`*_r2_invocation.txt`,`step0_tools.txt`,输入 diff;脚本与完整 stdout `audit/da_r2_*` |

第 1 轮修正的 5 个 MAJOR(F1–F5)与登记的项见 `reports/DEFERRED_MINORS.md`。

## 3. 第四部分三项的数字

脚本与输出:`audit/v1_curves_selfcheck.py`、`audit/v1_curves_selfcheck.txt`;data-auditor 两轮独立复算一致(`audit/da_r1_curves_stdout.txt`、`audit/da_r2_e_section_v_stdout.txt`)。

**第 1 项**(v1 重跑 9 条曲线的 90 个 Acq;相邻剂量点之间):

| 方法 | 最大上升量 | 步数间隔 | 折合每 3 步 | 每 3 步平均上升量的最大值 | 下降区间 / 最大降幅 |
|---|---|---|---|---|---|
| F | 0.3167(19/60;种子 202,第 3→4 遍) | 30 | 0.0317 | 0.0317 | 9/27,−0.1875 |
| L | 0.5229(251/480;种子 202,第 16→23 遍) | 210 | 0.0075 | 0.0093(种子 101,第 4→6 遍,60 步) | 8/27,−0.2938 |
| A | 0.2771(133/480;种子 202 第 3→4 遍,与种子 303 第 2→3 遍并列) | 30 | 0.0277 | 0.0277 | 5/27,−0.1104 |

三种方法每 3 步平均上升量的最大值 0.0317(F),超调容差 0.05 的余量 0.0183(0.05 是它的 1.58 倍)。局限:v1 剂量点最少相隔 30 步,没有 3 步间隔的数据,局部最大上升量无法由 v1 数据确定;曲线不单调。

**第 2 项**:v1 中 A 三个种子第一次 Acq ≥ 0.90 的遍数为 32(种子 101)、6(种子 202)、16(种子 303)。种子 101 在 16 遍内没有达到,A 在 t = 0.90 可能为 NOT_REACHED;种子 303 恰在第 16 遍(第 480 步)达到。不为此调整 S_max。(F:8、6、6;L 三个种子 32 遍内都没有达到。)

**第 3 项**:待决字段见第 6 节。

## 4. 三个复制的 JSON 的 sha256(Task Order 第二部分第 2 条)

| 文件 | 本目录(HEAD) | v1 冻结提交 `9a19e70e` | `metrix/e1-v1/PROTOCOL_FROZEN` |
|---|---|---|---|
| `DATA_MANIFEST.json` | `2a35d40c7192b4f8df2dfa765714340009070d9b3e4b750cee994ae78c3e6767` | 相同 | 相同 |
| `SPLIT_MANIFEST.json` | `667943a503204d689dc7baef48583652b6947ad62694825995ac6a0d9d64a40b` | 相同 | 相同 |
| `DAMAGE_MANIFEST.json` | `5a05e5e7ffef7829328f2edbed2c15d4a52f2d99c4052cf30ef57a4a672588cd` | 相同 | 相同 |

命令与原始输出:`reports/pushes/final_checks.txt`(`git cat-file blob … | sha256sum`);`reports/authoring/copied_json_sha256.txt`;data-auditor 两轮独立复算(`audit/da_r1_sha256_stdout.txt`、`audit/da_r2_a_hashes_stdout.txt`)。`DOSE_SPACE.json` 没有复制,由 `TARGET_SPACE.json` 取代。

## 5. 相对 v1 实际改动的节号清单

协议第 R 节为修订总表。下表按节列出改动对应 Task Order 第三部分的哪一项;“多出”一栏逐条说明不属于 9 项本身的改动(E1–E13)。

| 节 | 改动 | 对应的项 | 多出 |
|---|---|---|---|
| 文件头 | 性质、执行所需、记号、待决字段;路径约定替换 | 1 | E1、E2 |
| R(新增) | 修订总表 | — | E3 |
| V(新增) | v1 的 DEV 结果在本版设计中的使用;第四部分自查 | 第二部分第 3 条;第四部分 | — |
| 0 | Git 出处;种子 404、909;环境一句(PCIe 或 SXM4、同一台机器);三个复制 JSON 的适用说明;B1、B3 范围的说明 | 1、3、6、7;第二部分第 2 条 | E4、E5 |
| 1 | Non-claims 一句替换;不对称一句 | 2、3 | — |
| 4 | 表(L 的配置、各 arm 用途);配置理由三句 | 2、3 | — |
| 5 | 学习水平一句;评测内容与时机表 | 2、4 | — |
| 6.3、6.4、6.7 | 学习量检查、s_t、OVERSHOOT、NEVER、S_max、checkpoint;F@d0 单独训练;第 6.4 节第 8、9 条 | 2 | E6、E7 |
| 6.5 | 去掉 w,τ_TEST 保留 | 2f、2g | — |
| 6.6 | 防止选择偏差(含 L 选择) | 2、3 | — |
| 6.8 | 选择冻结记录;第 4 条只列可比较 (方法, t) 的 checkpoint | 2h、3 | E8 |
| 6.9(新增) | L 的配置选择(候选先后、“含第 480 步”的读法) | 3 | E7 |
| 7.1 | D2c | 4 | — |
| 7.2、7.6 | 括注说明(估算出处、margin 重新测量) | — | E9 |
| 7.5 | G-D5 的模型集合 | 2 | — |
| 8 | D1 括注替换;追加一句(e 与 Score 在 t 处取 s_t 的值) | 2f | E9 |
| 9.1 | G0.9 不适用;ST19 括注;“F”读作 F@d0 | 2、3 | E6 |
| 9.3 | 一句替换;D2c 的报告 | 2、4 | — |
| 9.6 | NOT_REACHED、EXCLUDED;BLOCKED 加 ST20 | 2、3、7 | — |
| 9.7 | 第 3 条 | 5 | — |
| 10 | 全节替换:第 T 步、第 7a 步;第 1、2、6、8、9、11 步改写 | 2、3、6、7、9 | E6、E10、E11 |
| 11 | 训练契约表;编号范围说明 | 2、3 | E5、E6 |
| 12 | 硬件、H、估算、ST11 公式、试跑耗时、磁盘建议 | 6、7 | E9、E11 |
| 13 | ST7、ST11、ST12(2)、ST17、ST19 改写;ST9 改写;新增 ST20;ST3 对象的说明 | 1、3、6、7、8 | E6、E11、E12 |
| 14 | 入库、报告清单、终止前核对、提前结束 | 8 | E13 |
| 15 | 待决字段 | 6 | — |
| 16 | 末句;停点 | 1、9 | — |
| 17 | 本版变更记录 | 1 | — |
| `TARGET_SPACE.json` | 取代 `DOSE_SPACE.json` | 第二部分第 2 条 | 随上列各项 |

多出的改动:

- **E1 记号的读法规则**:沿用的 v1 条文中“本次 E1-V1”(ST9、ST15)指本次 METRIX-E1-V1B;作为理由引用 v1 第 6.3 节换算或“夹逼”的句子(v1 第 7.5、9.4 节)指 v1 原文;对 v1 第 15、17 节的引用指 v1 的这两节(第 1 轮 F1)。这些是“逐节沿用”写法所需的读法,不改变任何规则。
- **E2 路径约定的划分**:本版记录的路径相对 `metrix/e1-v1b/`,沿用条文中指向 v1 证据的路径相对 `metrix/e1-v1/`(第 1 轮 F1)。
- **E3 第 R 节**:修订总表,方便逐项核对;不含规则。
- **E4 三个复制 JSON 的适用说明**(第 0 节):原样复制的 JSON 中有 v1 专用的字段(`protocol`、`status`、`reported_values`、记录路径、G-D5 的模型集合、k 与 s 的范围),写明在本版中不适用、以本文件与 `TARGET_SPACE.json` 为准。
- **E5 编号范围说明**(第 0、11 节):B1、B3 与锚文本调度中的 s = 1..960、k = 1..32 是 v1 的范围,本版只用到前 480 步、16 遍,公式不变。
- **E6 F@d0 的 3 次单独训练**:第 1 项(Gate 0 沿用 v1,含 F@d0 = 11 遍)与第 2d 项(主实验到 0.90 即停)同时成立的结果;连带第 9.1 节“F”读作 F@d0、G0.9 不适用(v1 中只报告、不设门槛)、第 10 节第 6 步、第 11 节训练次数、第 13 节 ST3 的对象说明。训练次数 21 → 26 中 F@d0 占 3 次、L 选择占 2 次(B2-9)。请 Review Gate 确认(第 R 节专行;B1-2)。
- **E7 第 6.4 节第 8 条与第 6.9 节的细节**:检查值 a_q 与 s_t 处完整评测值并列记录、只用前者判定(两次打分批次可能不同);L 选择先跑 1e-4 再跑 3e-4;Task Order 第 3c 项“到 S_max 之前”读作含第 480 步的检查(与第 2d 项的 NEVER 规则一致;B1-15)。
- **E8 第 6.8 节第 4 条**:TEST 清单只列可比较 (方法, t) 的 checkpoint,与 v1 实现阶段经 Review Gate 接受的解释 V1-I17 相同。
- **E9 说明性括注与句子**:第 7.2 节(v1 的估算指撰写时的值)、第 7.6 节(margin 在本版重新计算)、第 8 节追加的一句(B1-1)、第 12 节磁盘建议 ≥ 300 GB(只是租用建议,ST18 不变)。
- **E10 第 10 节第 2 步与第 11 步写入 v1 的解释 V1-I34、V1-I35**(第 1 轮 F2):预检中训练循环内的完整 DEV 评测与 0.80 显存判定,TEST 评测前的显存前置核对(1.5 × DEV)。它们是 v1 实现阶段经 Review Gate 接受、作用范围为 E1-V1 的解释,属于 9 项之外(B2-5 至 B2-8)。
- **E11 同一台机器的判定细节**(第 1 轮 F3):第 1 步核对设备全名与主机名,不同时先重做试跑;首次记录 = 第 1 步的设备全名;ST9 改写;试跑上限改为每次 0.5 小时——**这一点偏离 Task Order 第 7 项的“上限 0.5 小时”,是第 2 轮未修的 MAJOR(B2-2),需 Owner 决定**。
- **E12 ST20 的条件**:除 Task Order 第 7 项的“reserved > 0.80 × 总显存或任何异常”外,写明了重载后 `state_sha256` 不同、试跑数据哈希不等、本次试跑超过 0.5 小时(B1-3)。
- **E13 第 14 节提前结束的写法与 V1-I33 的出入**:FAIL 情形多写了“提交或推送失败”,没有写实验记录须写明停止步骤与 records_written(B1-4);情形 (b) 的三处未定义(B1-5)。

## 6. 待决字段(协议第 15 节)

| 字段 | 估算值 | 建议值 |
|---|---|---|
| GPU 累计时间上限 H(ST7 = H;ST11 界限 = 0.875 × H) | E = 16.50 小时(t_chk 25 秒);14.11 小时(t_chk 20.13 秒) | **21.5 小时**(1.3 × 16.50 = 21.45,向上取到 0.5 小时);若采用 t_chk = 20.13 秒,至少 18.5 小时 |
| 学习量检查耗时 t_chk 的规划值(只用于确定 H;正式运行用预检实测值) | 20.13 秒(token 模型);22.31 秒(不计 D2 补齐);17.81 秒(Pilot 换算) | **25 秒** |

估算脚本与输出:`reports/authoring/compute_estimate_v1b.{py,txt}`。学习量检查约占 E 的 70–74%。另:B2-2 需要 Owner 给出试跑 GPU 总时间(或重做次数)的上限。其余数值都已给出,没有未给数值的门槛。

## 7. 登记未修的条目

`reports/DEFERRED_MINORS.md`:**36 条**(第 1 轮 18 条,第 2 轮 18 条)。其中仍开着、交 Review Gate 的:B2-1(data-auditor 第 2 轮 BLOCK)、B2-2(code-reviewer 第 2 轮 MAJOR)。

## 8. 交 Review Gate 决定或确认的事项

见 `reports/DEFERRED_MINORS.md` 第 3 节:data-auditor 的写入目录(按 v1 的 V1-22 由调用文字指定为 `metrix/e1-v1b/audit/`);F@d0 单独训练(E6);G0.9 不适用;S_max 含第 480 步的读法;以主机名判定同一台机器;SXM4 与 PCIe 的耗时差异(第 12 节常数来自 `NVIDIA A100-SXM4-80GB`);在本版沿用 V1-I34、V1-I35;B2-1、B2-2 两个开着的项;以及登记表中标明“交 Review Gate”的各条。
