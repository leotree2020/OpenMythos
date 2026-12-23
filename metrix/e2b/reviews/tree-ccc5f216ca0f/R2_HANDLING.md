# 第 2 轮审查意见的处理(暂存树 27a3cc421759 → ccc5f216ca0f)

Executor 写。第 2 轮原始输出:`../tree-27a3cc421759/code-reviewer_r2.md`(结论 PASS,7 MINOR)、`../tree-27a3cc421759/data-auditor_r2.md`(结论 BLOCK,2 条,auditor 写明两条都只属于「清单缺项」,不改变任何规则与数值)。依据:原消息 B 部分「第 2 轮之后的 BLOCKER 若只属于「协议与 JSON 之间的同步遗漏、清单缺项、文字与数字不一致」,修正后由提出的一方再确认 1 轮,否则停下」;因此本轮只由 data-auditor 确认 1 轮。

改动全部通过 `metrix/e2b/audit/e2b_protocol_apply.py` 重写(`--force`)。五个冻结文件逐字节不变(sha256 与第 2 轮相同,见 `step0_tools.txt`),stdout 与第 1、2 轮相同;只改了生成器与 `reports/E2B_CHANGES.md` 第 4 部分。两棵树之间的 diff:`review_input_r2_to_confirm.diff`。

## 已修

| 来源 | 内容 | 修改 | 类别 |
|---|---|---|---|
| data-auditor 第 2 轮 BLOCK 1 | `E2B_CHANGES.md` 4.1 漏列 E2 协议第 24、25、193、365、367–375 行 | 生成器加 `EXTRA_LINES_CAT`(13 行,各带所属类别:24、25「另一批」,193「间隔」,365、367–375「计数」);这些行没有关键词匹配时按所列类别列入。改或不改仍由第 1 部分的改动是否覆盖该行算出:13 行都标「改」,括号分别为第 S 节(1.7)、第 6.2 节(1.23)、第 13 节(1.44)的整节替换,理由按所在的节。4.1 引言写明这 13 行与其来源 | 清单缺项 |
| data-auditor 第 2 轮 BLOCK 2 | `E2B_CHANGES.md` 4.2 漏列 `ARM_SPACE.json: acquisition_check.fine_threshold` 本身(E2 为 "1/2 (stage 1 only)",E2B 为按阶段的对象) | `json_inventory` 中,字段的值在单个值与对象之间变化时,先列该字段本身(标「改」),再逐个列子字段。四个 JSON 中这样变化的字段只有这一个(Executor 用脚本遍历 E2 与 E2B 的四个 JSON 核对)。4.2 引言写明这一做法 | 清单缺项 |

E2B_CHANGES.md 的其余各行(第 1–3 部分与第 4 部分原有各行)不变,逐行见 diff。

## 登记,不修(第 2 轮)

| 来源 | 内容 | 不修的理由 |
|---|---|---|
| code-reviewer 第 2 轮 MINOR 1 | 第 16 节(第 1 轮 MAJOR-3)冻结前没有 Review Gate 确认的环节 | MINOR;冻结报告单独列出这一处,请 Review Gate 事后确认 |
| code-reviewer 第 2 轮 MINOR 2 | 4.1 没有列 E2 协议第 323 行(ST24),4.2 没有列 `stop_codes.ST24`、`references.Z.what`、`references.Z.conditions.0`(不含六类关键词;所指内容第 8 节 Z 已列) | MINOR(审查意见:不影响冻结,可在冻结后补入);原消息 B 第 1 项「其余登记」。冻结报告列出,写明「不改:定义不变,Z 的检查步与依据按第 8 节」 |
| code-reviewer 第 2 轮 MINOR 3 | ST11 被偶然触发的概率与段 T 两种检查 × 1.15 的估计没有写出(粗估 ≈ 1.3%、≈ 0.464 小时,推算) | MINOR;冻结报告写出这两个推算值 |
| code-reviewer 第 2 轮 MINOR 4 | SB2 的训练步耗时约为 E2 预检常数的 1.84 / 1.92 倍,按 SB2 值重算余量约 0.24 小时(推算) | MINOR;常数取法照原消息 A 第 7 项;冻结报告与 RUNBOOK 写明 |
| code-reviewer 第 2 轮 MINOR 5 | `EXTRA_LINES` 中第 242、380、381 行的理由文字不输出(被改动覆盖的行显示所在节的理由) | MINOR;脚本卫生,输出正确 |
| code-reviewer 第 2 轮 MINOR 6 | 协议引用的 stdout 余量 0.4195 先取 4 位再取 3 位会得 0.420 | MINOR;冻结报告写出精确值 0.419464 小时 |
| code-reviewer 第 2 轮 MINOR 7 | 第 1 轮 MINOR-1 至 MINOR-9 原样登记 | 无 |
| data-auditor 第 2 轮注意事项 1–3 | `trigger_estimates.rules_unchanged` 不在 4.2(不属于清单的类别);路径字段个数更正为 14;R4 的前提照旧 | 不是不一致;登记 |
