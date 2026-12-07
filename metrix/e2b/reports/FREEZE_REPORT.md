# METRIX-E2B 冻结报告

Executor 写。运行环境:Claude Code 远程云容器(主机名 `vm`),只用 CPU;没有加载权重,没有训练,没有生成或读取 TEST。依据:原消息 `tasks/E2B_THREE_IN_ONE_OWNER_MESSAGE.md` B 部分(经停点 1 裁决消息 `tasks/E2B_STOP1_RULING_OWNER_MESSAGE.md` B 部分续行)。本报告是 A/B 部分的第 4 个提交(上限 4 个:证据、冻结提交、PROTOCOL_FROZEN、冻结报告)。冻结之后不停,直接进入 C 部分(原消息 B 部分第 4 项)。

## 1. 冻结

| 项 | 值 |
|---|---|
| 冻结提交(完整 hash) | `89c64b089e7917541cfb36f6dc6daad5dfad1f1d` |
| 冻结提交的树 | `a1ab152d2e0708bea988836049dc1991ec0fd7e8` |
| 经审查的树(data-auditor 确认轮) | `ccc5f216ca0f77af87718e2b573d3200c637f737`;冻结提交的树与它只差 70 个新加的文件,都在 `metrix/e2b/reviews/` 与 `metrix/e2b/audit/da_e2b_*` 之下(各轮审查记录与 data-auditor 的脚本及 stdout);协议与四个 JSON 的 blob 相同 |
| PROTOCOL_FROZEN | `metrix/e2b/PROTOCOL_FROZEN`,提交 `c97a87e2337c29aba19e254612f5462a8d43fae8`,sha256 `1fa6e5645ad0040456fef1de0e4ee823d10b0ea92f56eae8b2a4cda89349727f`;由 `reports/freeze/make_protocol_frozen.py` 从 git 对象生成(stdout `reports/freeze/make_protocol_frozen_stdout.txt`;审查行 `reports/freeze/review_summary.md`) |
| H | 12.0 小时;ST7 = 12.0 小时;ST11 界限 = 0.875 × 12.0 = 10.5 小时 |
| 主比较族(TEST,4 个;98.75% 区间;m_R = 0.05) | a:F-rep4 − F-seq、F-rep1 − F-seq、A-seq − F-seq(R = 终点的 Acq1,批 1 的 120 条 fact);b:F-cons − F-seq(终点的 Acq2,批 2 的 120 条 fact);沿用 METRIX-E2,不变 |
| 标签 | `metrix-e2b-frozen` → 冻结提交;由 Owner 推送(Executor 不创建、不推送标签)。命令见第 5 节 |

五个文件(冻结提交下 `git cat-file blob … | sha256sum`,原始输出 `reports/freeze/freeze_checks.txt`):

```
7a5901456ea977130cbba5b36cf34d185bdb4812c129db8b2ff8acc1e8cec6ef  metrix/e2b/METRIX_E2B_PROTOCOL.md
03bcdc21b38bd28c1c2e249a3ee46da82bf11276789173d71ad3278532b1454b  metrix/e2b/DATA_MANIFEST.json
ad05c99f56273de061ee692c3f45db7b7f1e163219c40d8bb0e566d864bdeae7  metrix/e2b/SPLIT_MANIFEST.json
339f708f8a11109d1c15fbb47388fd212e8b2c8625b177de1899151f7ac6f9d2  metrix/e2b/DAMAGE_MANIFEST.json
961ef33265e3a5be9278eb8a7b6fb6c1c8d211f40b54800b8fb4d3a0fc0a01e7  metrix/e2b/ARM_SPACE.json
```

冻结提交的说明中写了「confirmation round PASS (tree ccc5f216, this commit's tree)」。准确的说法是:ccc5f216 是确认轮审查的树(被跟踪文件);冻结提交的树是 a1ab152d,另含上面的 70 个审查记录文件(`freeze_checks.txt`:`git diff --name-status` 只有 70 个 `A`,都在这两个目录下)。提交说明不改(不改写历史)。

## 2. 提交(停点 1 裁决消息之后,A/B 部分)

| # | 提交 | 内容 | 审查 |
|---|---|---|---|
| 1 | `a3ffd98f67e7bbd525546eac8ea66c90b6f40f63` | 停点 1 裁决消息原文(证据) | 不审查(记录) |
| 2 | `89c64b089e7917541cfb36f6dc6daad5dfad1f1d` | 冻结提交:五个文件、生成器与 stdout、`reports/E2B_CHANGES.md`、裁决数字的脚本与 stdout、各轮审查记录、data-auditor 的脚本与 stdout | 见第 3 节 |
| 3 | `c97a87e2337c29aba19e254612f5462a8d43fae8` | `PROTOCOL_FROZEN` 与生成脚本、stdout、审查行 | 不审查(记录,由 git 对象生成) |
| 4 | 本提交 | 本报告;`reports/freeze/freeze_checks.txt`(原始输出);`reports/freeze/freeze_report_numbers.py` 与 stdout | 不审查(报告) |

## 3. 审查(原消息 B 部分第 1、2 项;各最多 2 轮)

| 轮 | 树 | code-reviewer | data-auditor | 原始输出 |
|---|---|---|---|---|
| 1 | `2195256d94dffb21c00416ec86879463ff176411` | PASS(3 MAJOR、9 MINOR) | BLOCK(2 条,文字与数字不一致:三个耗时常数的末位;余量 0.420 应为 0.419) | `reviews/tree-2195256d94df/`;`audit/da_e2b_r1_*` |
| 2 | `27a3cc4217594ccb4dfd0d84d82f2253628ce167` | PASS(7 MINOR) | BLOCK(2 条,`E2B_CHANGES.md` 第 4 部分的清单缺项;不改变规则与数值) | `reviews/tree-27a3cc421759/`;`audit/da_e2b_r2_*` |
| 确认轮(第 2 轮之后,只由提出的一方) | `ccc5f216ca0f77af87718e2b573d3200c637f737` | — | PASS(C1–C5 全部一致) | `reviews/tree-ccc5f216ca0f/`;`audit/da_e2b_confirm_*` |

- 每次调用的第一句为规定的句子;调用文字与子代理收到的文字逐字相同(各目录的 `*_prompt_check.txt`:`EQUAL`);调用前两个 agent 的 tools 行与已加载的定义相同(各目录的 `step0_tools.txt`)。原始输出由脚本从子代理的记录中原样取出(`*_extract_stdout.txt`,含 sha256)。
- 处理:第 1 轮 `reviews/tree-27a3cc421759/R1_HANDLING.md`(已修 4 项:data-auditor BLOCK 1、2,code-reviewer MAJOR-1、MAJOR-2);第 2 轮 `reviews/tree-ccc5f216ca0f/R2_HANDLING.md`(已修 2 项:data-auditor BLOCK 1、2,只改生成器与 `E2B_CHANGES.md` 第 4 部分;五个文件逐字节不变)。
- data-auditor 的信任状态为「待验证」(`metrix/CLAUDE.md` 第 10 节),其 PASS 仅作参考;code-reviewer 已验证,PASS 附原始输出。

## 4. 登记不修的各项(原消息 B 部分第 1 项「其余登记」)

共 22 项(不重复计数;第 2 轮重新登记第 1 轮的项不另计)。

| # | 来源 | 内容 | 处理 |
|---|---|---|---|
| 1 | code-reviewer 第 1 轮 MAJOR-3(第 2 轮降为 MINOR 1) | 第 16 节不在原消息 A 第 10 项所列的节内,却被改写(只换掉「不得在本 Task ID 下实现或执行」一句,改为指向 B、C 部分) | **请 Review Gate 事后确认**是否在范围内。理由:只改名会与原消息 B4、C 部分和裁决消息 B2 直接矛盾;改写不改任何规则与数值 |
| 2–10 | code-reviewer 第 1 轮 MINOR-1 至 MINOR-9 | manifest 中作实验名的「E2」;"stop-point-1 ruling part A item 2" 的歧义;第 15 节沿用 D1 TEST 一句;OVERSHOOT 的历史叙述;第 5.2 节「a 一直 < T」过强;Z 按 F-seq 流程与明文检查步的歧义(实现解释 E2B-I4);ST11 概率未写;「撰写时」写法不一;第 13 节上限未标推算 | 见 `R1_HANDLING.md`;不影响规则与数值 |
| 11–15 | data-auditor 第 1 轮注意事项 1–5 | 重放所依据的前提(没有记录的步夹在两个 < 0.80 的记录值之间时视为 < 0.80)协议没有写;F-seq-707、A-seq-707 的 s* 范围 43–48;SB1 阶段 2 的 12 步上升没有列 a_0 → 第 12 步;4.2 没有点名部分路径字段 | 实现中的重放测试在输出中写明这一前提(原消息 C 第 4 项 (5)(6)) |
| 16 | code-reviewer 第 2 轮 MINOR 2 | `E2B_CHANGES.md` 4.1 没有列 E2 协议第 323 行(ST24);4.2 没有列 `stop_codes.ST24`、`references.Z.what`、`references.Z.conditions.0` | 清单缺项,不含六类关键词;所指的第 8 节 Z 已列出。应写为「不改:定义不变,Z 的检查步与依据按第 8 节」。不在五个冻结文件之内 |
| 17 | code-reviewer 第 2 轮 MINOR 3 | ST11 被偶然触发的概率与段 T 两种检查各乘 1.15 的估计没有写出 | 本报告第 6 节写出(推算) |
| 18 | code-reviewer 第 2 轮 MINOR 4 | SB2 的训练步耗时约为第 13 节所用 E2 预检常数的 1.84 / 1.92 倍,协议没有提及 | 本报告第 6 节写出余量的变化(推算);RUNBOOK 写明 |
| 19 | code-reviewer 第 2 轮 MINOR 5 | 生成器 `EXTRA_LINES` 中第 242、380、381 行的理由文字不输出 | 脚本卫生;输出正确 |
| 20 | code-reviewer 第 2 轮 MINOR 6 | 协议引用的 stdout 余量为 0.4195(先取 4 位再取 3 位会得 0.420) | 本报告第 6 节写出精确值 |
| 21 | data-auditor 第 2 轮注意事项 1 | `stop_codes.trigger_estimates.rules_unchanged` 不在 4.2 | 不属于清单的类别 |
| 22 | data-auditor 第 2 轮注意事项 2 | 路径字段个数更正为 14 | 第 1 轮报告的笔误 |

data-auditor 确认轮的注意事项 1–3(自己脚本在存档前的修正;`rules_unchanged` 同第 21 项;会话临时目录中的一份 E2 协议副本已删除)不是登记项。

## 5. Owner 推送冻结标签的命令

在任一有推送权限的克隆中(不含占位符):

```bash
git fetch origin metrix-e2 && git tag metrix-e2b-frozen 89c64b089e7917541cfb36f6dc6daad5dfad1f1d && git push origin metrix-e2b-frozen && git ls-remote origin refs/tags/metrix-e2b-frozen
```

预期最后一行:`89c64b089e7917541cfb36f6dc6daad5dfad1f1d	refs/tags/metrix-e2b-frozen`。代码按冻结提交的完整 hash 读冻结文件(ST12 (2)),不读标签。

## 6. 推算数字(冻结文件没有写出的;依据:推算,不是 E2B 的实测)

原始输出:`reports/freeze/freeze_report_numbers_stdout.txt`(脚本 `reports/freeze/freeze_report_numbers.py`,只读冻结的 `ARM_SPACE.json` 与 `metrix/sandbox/sb2/results/sb2_result.json`)。

- **余量的精确值**:0.875 × 12.0 − 10.080538 = **0.419462 小时(1,510.1 秒)**(用 `ARM_SPACE.json` 中取整后的常数);data-auditor 用记录的原值算得 0.4194638 小时。协议写 0.419 小时(1,510 秒)。常数按实测(不乘 1.15)时距界限 1.412155 小时。
- **段 T 两种检查各乘 1.15**:0.4643 小时(按常数 0.4415 小时;上限 0.5 小时,ST20)。
- **训练步耗时按 SB2**:SB2 的训练步平均 F 0.387698 秒、A 0.677286 秒,是第 13 节所用 E2 预检常数的 1.842 倍与 1.917 倍。代入后上限 9.2698 小时(+0.1819),两种检查各乘 1.15 时 10.2625 小时,仍 < 10.5,H 仍为 12.0;**余量由 0.419 降到 0.2375 小时**;不乘 1.15 时距界限 1.2302 小时。正式运行的 ST11 以预检实测值代入(协议第 11.2 节),所以预检的 F、A 步耗时若接近 SB2 的值,余量就是这一档。
- **ST11 被偶然触发的概率**:其余常数不变时,单靠逐步检查耗时使估算达到 10.5 小时所需的值为 9.813 秒(E2 预检的步耗时)或 9.589 秒(SB2 的步耗时)。SB2 的 152 次目标批检查中 ≥ 这两个值的都只有 1 次(15.083 秒;次大 9.541 秒)。预检取 F、A 两次实测的较大值,按独立抽取估计 1 − (1 − 1/152)² = **0.0131(约 1.3%)**。粗检耗时单独达到界限需 581.3 秒(SB2 最大 16.432 秒),不构成风险。这一估计只计检查耗时的波动;步耗时、加载与评测耗时同时偏大时概率更高,没有估计。

## 7. 下一步

C 部分(实现;提交上限 7 个:批准 1、工作 ≤ 3、文档 1、报告 1、修正 1),之后停点 2(IMPLEMENTATION_READY)。
