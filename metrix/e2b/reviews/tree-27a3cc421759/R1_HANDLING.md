# 第 1 轮审查意见的处理(暂存树 2195256d94df → 27a3cc421759)

Executor 写。依据:原消息 B 部分第 1 项「只修 BLOCKER 与实质性 MAJOR,其余登记」。第 1 轮的原始输出:`../tree-2195256d94df/code-reviewer_r1.md`(结论 PASS)、`../tree-2195256d94df/data-auditor_r1.md`(结论 BLOCK)。改动全部通过 `metrix/e2b/audit/e2b_protocol_apply.py` 重写五个文件与 `reports/E2B_CHANGES.md`(`--force`),stdout 与第 1 轮相同(`e2b_protocol_apply_stdout.txt`)。两棵树之间的 diff:`review_input_r1_to_r2.diff`。

## 已修

| 来源 | 内容 | 修改 | 类别 |
|---|---|---|---|
| data-auditor BLOCK 1 | `ARM_SPACE.json: compute.constants_seconds` 的 t_F 0.21046235、t_A 0.35336377、t_coarse 16.43229 与出处记录不符 | 改为记录值按同样位数取整:t_F 0.21046184、t_A 0.35336449(`metrix/e2/results/preflight_record.json: preflight.measured_seconds`)、t_coarse 16.43225(`sb2_result.json` 76 次粗检的最大值 16.432252…);同一字段的 t_fine 由 8.078 改为 8.07804(152 次的平均 8.078038…,auditor 记为注意事项;同一原因,一并改)。协议第 13 节的 4 位小数(0.2105、0.3534、16.4323、8.0780)本来就与记录一致,不改。算出的小时数不变 | 文字与数字不一致 |
| data-auditor BLOCK 2 | 余量写成 0.420,算式 10.500 − 10.081 不等于 0.420 | 协议第 13 节「= 10.500 − 10.081 = 0.419 小时(1,510 秒)」、第 15 节「余量 0.419 小时」、`ARM_SPACE.json: compute.margin_hours.checks_x_1_15` = 0.419(精确值 0.419464) | 文字与数字不一致 |
| code-reviewer MAJOR-1 | 第 8 项的清单缺项 | `E2B_CHANGES.md` 4.1 补 E2 协议第 242、316、380、381 行(审查意见写的 L318 是 ST20 一行,在 E2 协议第 316 行);4.2 补 `evaluation.when`、`stop_codes.ST20`、`compute.disk`(4 个子字段)、`compute.kappa_rag`、`compute.test_ratio`、`compute.rag_test_ratio`,各写改或不改与理由 | 清单缺项 |
| code-reviewer MAJOR-2 | 第 11.4 节 ST24 一行说段 T 的 Z 部分先行核对两批各自成组的打分,说法过强 | 改写为试跑实际核对的内容:段 T 的 Z 粗检与试跑中 F 阶段 1 终点(第 12 步的粗检)比较,是粗检对粗检;阶段 1 终点为 s\* 的逐步检查加另一批打分时,它与 Z 粗检的相等性在 GPU 上第一次比较是段 2 的正式运行(不等即 ST24);另一批的打分在试跑与预检中都不执行。规则与数值不变 | 文字与事实不一致 |

## 登记,不修(第 1 轮)

| 来源 | 内容 | 不修的理由 |
|---|---|---|
| code-reviewer MAJOR-3 | 第 16 节不在原消息 A 第 10 项所列的节内,却被改写 | 只改名会成为「冻结之后另发 Implementation Task Order,不得在本 Task ID 下实现或执行 E2B」,与原消息 C 部分、B 部分第 4 项(冻结之后不停,直接进入 C)和裁决消息 B 部分第 2 项(批准原文入库为 `approvals/01_implementation_task_order.md`)矛盾;改写只把这句换成指向 B、C 部分的写法,不改任何规则与数值。按 A 第 10 项「按冻结所需写法」处理,请 Review Gate 确认是否在范围内 |
| code-reviewer MINOR-1 | 三个 manifest 中作实验名用的「E2」没有改名;`E2B_CHANGES.md` 第 3 部分说保留的都是数据标识,不准确 | MINOR;登记。manifest 除元数据外与 E2 冻结文件逐字段相同(data-auditor R5) |
| code-reviewer MINOR-2 | manifest 中 "stop-point-1 ruling part A item 2" 在 E2B 中有歧义 | MINOR;登记。协议第 4.2 节写了日期与路径,执行以协议为准 |
| code-reviewer MINOR-3 | 第 15 节沿用 E2 第 15 节第 1 条时,没有注明其中 D1 TEST 一句已被 E2 停点 1 的裁决取代 | MINOR;登记。执行以第 4.2 节为准 |
| code-reviewer MINOR-4 | OVERSHOOT 仍以历史叙述与删除声明出现 | MINOR;登记(审查意见:可以接受) |
| code-reviewer MINOR-5 | 第 5.2 节「a 一直 < T < 0.80」写得过强 | MINOR;登记。能确定的是已检查的值都 < T |
| code-reviewer MINOR-6 | Z 的「按 F-seq 阶段 2 的流程」与明文检查步的歧义 | MINOR;登记。实现按明文的检查步(6、12、18 粗检,不转逐步、不因 a 停止),记为实现解释 E2B-I4 |
| code-reviewer MINOR-7 | ST11 被偶然触发的概率没有写出 | MINOR;登记。原消息 A 第 5 项只要求 ST23–ST26 |
| code-reviewer MINOR-8 | 「撰写时」的写法没有统一 | MINOR;登记。数值不受影响 |
| code-reviewer MINOR-9 | 第 13 节「上限」一条没有标明依据是推算 | MINOR;登记。最终报告的每个算力数字标明实测或推算 |
| data-auditor 注意事项 1–5 | F-stage1-202 的 s\* ∈ {67, 68, 69} 与 SB2 七个运行的等值所依据的前提(没有记录的步夹在两个 < 0.80 的记录值之间时视为 < 0.80)协议第 11.4 节没有写;F-seq-707 与 A-seq-707 的 s\* 范围按同一前提为 43–48;SB1 阶段 2 的 12 步上升没有列 a_0 → 第 12 步;4.2 没有点名部分路径字段 | 不是不一致;登记。实现中的重放测试(原消息 C 第 4 项 (5)(6))在测试输出中写明这一前提 |
