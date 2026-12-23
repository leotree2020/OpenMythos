# 模板:Owner 批准的入库文件(E2 协议第 16 节,沿用 v1b / v1 第 16 节;不是批准)

本文件只说明格式。名称不符合 `<序号>_<事件>.md`,所以 `metrix_e2.approvals` 不把它当作批准。
本文件由 `metrix/e1-v1b/approvals/TEMPLATE.md`(提交 b76a77d;它由 `metrix/e1-v1/approvals/TEMPLATE.md` 原样复制)改写:
路径由 `metrix/e1-v1/` 改为 `metrix/e2/`,模块由 `metrix_e1v1` 改为 `metrix_e2`,受控事件补上 v1b 增加的两个
(`gpu_trial_redo`、`test_declined`,v1b 第 10 节段 T 与第 14 节 (b),E2 沿用);格式与判定规则未改。

每次 Owner 批准(租卡与 H、TEST 生成、TEST 评测、H 或方案的任何改动、GPU 试跑的重做、不批准 TEST 的决定)都由 Executor 写成一个文件
`metrix/e2/approvals/<序号>_<事件>.md`,单独提交并推送(证据提交),之后才执行被批准的动作。
执行前代码调用 `approvals.require(...)`;文件不在远端分支最新提交中、与 HEAD 或工作区不同、格式不符、
或任一条件不成立时,动作在执行之前被拒绝(状态 BLOCKED,不标 ST16:ST16 是“未入库即执行”的事件,为 IMPLEMENTATION_FAIL,拒绝正是防止它发生;解释 V1-I1、V1-I2,E2 沿用)。

- `<序号>`:两位或更多位数字,不重复,按入库先后递增。
- `<事件>`:小写字母、数字与下划线。受控事件:`gpu_rental`(租卡与 H)、`test_generation`(TEST 生成)、
  `test_evaluation`(TEST 评测)、`plan_change`(H 或方案的任何改动)、`gpu_trial_redo`(GPU 试跑的重做,每次批准对应一次重做)、
  `test_declined`(Owner 不批准 TEST 生成或评测的决定)。其它 Owner 批准(例如 Task Order)用描述性的事件名。
- 同一事件有多个已推送的文件时,全部须合格,使用序号最大的一个(`gpu_trial_redo` 按次数计,见 `approvals.require_count`)。

## 格式

第一行是 `# <序号>_<事件>`(与文件名相同)。随后是一张表,必须有以下五行(其余行自由):

```
| 项 | 值 |
|---|---|
| 序号 | 03 |
| 事件 | test_generation(说明可写在括号里) |
| 收到时间(UTC) | 2026-12-01 01:02:03 UTC |
| 收到时间(JST) | 2026-12-01 10:02:03 JST |
| 条件 | 人可读的条件原文与代码判定的对应(见下) |
```

JST 必须等于 UTC + 9 小时。时间是收到 Owner 消息后本会话第一条 `date` 命令的输出。

“条件”一行必须有(Review Gate 对 v1 阶段 A 的裁决,2026-11-29,第 5 项;解析时强制):无条件的批准写 `| 条件 | 无 |`
(值恰为“无”);有条件的批准写条件原文与代码判定的对应,并带下面的条件代码块。“条件”一行为“无”当且仅当文件没有条件代码块
(两者不一致即拒绝;解释 V1-I7)。需要说明时另起一行(例如“条件说明”),不写进“条件”一行。

最后是 Owner 消息的原文,放在两行 `=====` 之间(原文不得为空;原文中的 `=====` 行不影响:取第一行与最后一行之间)。

## 有条件的批准

条件写在原文之前的一个代码块中,信息字符串为 `approval-conditions`,内容是一个非空 JSON 列表。每个条件是下列种类之一
(封闭集合;其它种类使批准无效)。路径相对仓库根目录,且在 `metrix/e2/` 之下。判定时读取远端分支最新提交中的文件,
该文件在 HEAD 与工作区中也必须相同。

| kind | 其它键 | 成立当且仅当 |
|---|---|---|
| `file_pushed` | `path` | 该文件已推送 |
| `json_equals` | `path`、`field`、`value` | 该文件已推送,且其 JSON 字段 `field`(点号路径,写法同 `PROTOCOL_FROZEN` 的“出处”列)等于 `value` |

示例(TEST 生成的批准,条件为选择冻结记录已推送):

````
```approval-conditions
[{"kind": "file_pushed", "path": "metrix/e2/results/selection_freeze_record.json"}]
```
````

“条件”一行写 Owner 原话中的条件,以及它对应到上面哪一个条件;Owner 的条件无法写成这些种类时,停下报告,不执行。

检查命令(打印 RESULT: PASS / RESULT: FAIL):

```
PYTHONPATH=metrix/e2/src python -m metrix_e2.approvals check --event test_generation
```
