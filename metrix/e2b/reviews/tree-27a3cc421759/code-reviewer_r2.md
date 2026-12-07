code-reviewer 第 2 轮：METRIX-E2B 暂存树 27a3cc4217594ccb4dfd0d84d82f2253628ce167（协议与四个 JSON）

## 结论

没有 BLOCKER，也没有 MAJOR，有 7 条 MINOR。
- 第 1 轮要求修的四项都已修全、修对。
- 两轮之间的改动没有超出 R1_HANDLING.md 所列，也没有引入新的不一致。
- 登记不修的各项，理由都成立。这些项没有一项必须在冻结前修，而且都不在五个冻结文件之内。

## 审查方式与环境

- 环境：Claude Code 容器，只用 Read、Grep、Glob。没有运行任何脚本，没有加载模型，没有打开任何 TEST 文件或 TEST 记录。
- 工具一致性：仓库 `.claude/agents/code-reviewer.md` 第 4 行的 tools 是 `Read, Grep, Glob`，与本会话可用的工具一致。
- 行号：都是工作区（= 暂存树 27a3cc4…）中的文件，依据是 `reviews/tree-27a3cc421759/step0_tools.txt` 第 14–15 行。
- 已验证与未验证：引用仓库原始数据的判断视为已验证；我手算的部分标「未验证」。

## (a) 第 1 轮各条的处理

### 已修的四项

**data-auditor BLOCK 1（耗时常数）：已修对。** 新值都与出处一致：
- `ARM_SPACE.json:393-396`：t_F 0.21046184、t_A 0.35336449，与 `metrix/e2/results/preflight_record.json:132-133`（0.2104618424…、0.3533644901…）按 8 位小数取整一致。
- t_coarse 16.43225，与 `metrix/sandbox/sb2/results/sb2_result.json:35361`（max 16.432252…）一致。
- t_fine 8.07804，与同文件 35371 行（mean 8.078038…）一致。
- t_ev、t_load、t_save、t_reload、G 与 `preflight_record.json:131-138` 一致。
- 协议第 13 节（L386）的 4 位小数本来就对。
- E2B_CHANGES.md 第 3 部分已同步（L1875-1878）。

**data-auditor BLOCK 2（余量）：已修对。** 0.419 出现在以下各处，彼此一致：
- 协议 L409「10.500 − 10.081 = 0.419 小时(1,510 秒)」与 L422「余量 0.419 小时」；
- `ARM_SPACE.json:461`；
- E2B_CHANGES.md L748、L798、L1943。

精确值 0.4194638 小时（`da_e2b_r1_c_compute_stdout.txt:98`），乘 3600 为 1,510.07 秒，所以 1,510 秒也成立。

**我的 MAJOR-1（清单缺项）：已补全。**
- 4.1 补了 E2 第 242、316、380、381 行（E2B_CHANGES.md L2262、2269、2286、2287）。我核对了 E2 冻结协议的这四行：242 是时机，316 是 ST20，380 是段 T 估计，381 是磁盘，行号正确。
- 4.2 补了 `evaluation.when`、`stop_codes.ST20`、`compute.kappa_rag`、`test_ratio`、`rag_test_ratio` 与 `compute.disk` 的 4 个子字段（L2361、2388、2409-2411、2448-2451）。
- 标为「不改」的，我对照 E2 冻结 ARM_SPACE.json 的第 260、392-394、437-442 行，值都相同。
- 4.1 表头「14 行」与 4.2 表头「6 个字段」与脚本中 `EXTRA_LINES`、`EXTRA_FIELDS` 的条目数一致。

**我的 MAJOR-2（ST24 一行）：新写法准确，与相关各节一致。**
- 新写法见协议 L364。
- 与第 12 节段 T（L372）一致：7 个训练部分在第 6、12 步粗检（两批各一组），第 7–11 步强制逐步检查，不参与判定。所以试跑中 F 阶段 1 的终点是第 12 步的粗检，Z 也只在第 6、12 步粗检，比较的是粗检对粗检。试跑没有 s\*，也就没有另一批的打分。
- 预检只做粗检与逐步检查各一次，没有另一批的打分。
- 与第 6.1 节（L204-205）的「同一计算」论据一致；与第 8 节 Z 的依据（L255）一致：第 8 节写的是理论依据，11.4 写的是 GPU 上第一次实际比较发生在段 2。
- `ARM_SPACE.json:356` 的 `trigger_estimates.ST24` 从未含有原来过强的那句话，不需要同步。
- 规则与数值没有改动。

### 登记不修的各项

- **MAJOR-3（第 16 节）：理由成立。**
  - 只改名会得到「不得在本 Task ID 下实现或执行 E2B」，与原消息 B4、C 部分和裁决消息 B2 直接矛盾。
  - 现在的写法（L431）只是照录 Owner 自己的指令，不改任何实验规则或数值。
  - 但冻结之前没有 Review Gate 的环节。见下面 MINOR 第 1 条：应在冻结报告中写明，请 Review Gate 事后确认。
- **MINOR-1 至 MINOR-9：理由都成立，不必在冻结前修。** 其中：
  - MINOR-3 的不一致在 E2 冻结协议中已经存在：E2 第 15 节第 1 条「全部使用」与 E2 第 4.2 节并存。
  - MINOR-7 的概率我用原始数据粗估了，见 MINOR 第 3 条。
- **data-auditor 注意事项 1–5：** 都不是不一致。REACHED 的结论不依赖那个前提（协议 L363 引用了脚本第 4 部分）。登记合理。

## (b) 两轮之间的改动范围

- `step0_tools.txt:8-13` 的 diff --stat 只列出 4 个文件：ARM_SPACE.json、协议、e2b_protocol_apply.py、E2B_CHANGES.md。三个 manifest 没有改动。
- 我逐个对照了 `review_input_r1_to_r2.diff` 的各处改动，每一处都对应 R1_HANDLING 的四个已修项：
  - 常数与余量；
  - 协议的 ST24 一行与余量；
  - 脚本中的 P_TABLE、S13、S15、常数、`EXTRA_LINES` 追加 4 行、`EXTRA_FIELDS` 与 `json_inventory`、4.2 表头；
  - E2B_CHANGES.md 中对应的重新生成内容。
- 4.1 与 4.2 只有新增的行，原有各行的理由没有变化。这是因为 `EXTRA_FIELDS` 只匹配新增的路径；我核对了 `json_inventory`（e2b_protocol_apply.py:833-850）。
- 协议、ARM_SPACE.json、E2B_CHANGES.md 中同一句话彼此一致：
  - 协议 L364 = E2B_CHANGES.md L637；
  - 协议 L409 = E2B_CHANGES.md L748；
  - 协议 L422 = E2B_CHANGES.md L798。
- 旧值 0.420、0.42、16.43229、0.21046235、0.35336377 在协议、四个 JSON 与 E2B_CHANGES.md 中都 grep 不到了，只剩在第 1 轮 auditor 的 stdout 中。

## (c) 第 1 轮已审的范围

完整性、一致性、改名与第 8 项清单的结论在新树中仍成立。我抽查了以下各项（手算，未验证），都与协议和 JSON 一致：
- U1 的计数：n_fine 2,931 = 970 × 3 + 21；n_F 2,160；n_A 840；n_coarse 9；n_reload 39；n_load 14。
- 段 1 上限 0.254、段 2 上限 1.289、段 2 两种检查 × 1.15 时 1.458、TEST 1.120。
- 段 T 估计 0.442 小时（约 1,589 秒）与 0.379 小时。
- 第 11.4 节的各个倍数：4.04、2.06、2.13、2.05、1.93、5.58、1.33、2.50、2.22、0.57。
- 1.213 倍对应的 19.94 秒与 9.80 秒。

第 1 轮漏看的问题列在下面的 MINOR 第 2、4 条。

## 问题列表

BLOCKER：无。

MAJOR：无。

MINOR | metrix/e2b/METRIX_E2B_PROTOCOL.md:431 | 第 1 轮 MAJOR-3 降为 MINOR。第 16 节的改写理由成立，但 R1_HANDLING 请 Review Gate 确认的事项，在原消息 B 部分的流程中冻结前没有机会确认 | 「METRIX-E2 的 Task Order 第六部分与「不得在本 Task ID 下实现」一句只适用于 METRIX-E2」 | 在冻结报告中单独列出这一处，请 Review Gate 事后确认；不必改协议

MINOR | metrix/e2b/reports/E2B_CHANGES.md:2270-2271、2384-2388；ARM_SPACE.json:346、244、251 | 清单的遗漏与本轮补的 ST20 同属一类：4.1 没有列 E2 协议第 323 行（ST24），4.2 没有列 `stop_codes.ST24`、`references.Z.what` 与 `references.Z.conditions.0`（Z 的 30 步）。这些位置不含 A8 的六类关键词，所指的内容（第 8 节 Z，E2 第 237 行）已列出，所以只算 MINOR。属于清单缺项，不改变规则与数值，也不在五个冻结文件之内 | E2 L323「\| ST24 \| Z 的条件(第 8 节 (i)(ii))任一不满足 \|」；ARM_SPACE.json:346「"ST24": "Z condition not met -> stop; …"」 | 可在冻结后补入 E2B_CHANGES.md，写「不改：定义不变，Z 的检查步与依据按第 8 节」；不影响冻结

MINOR | metrix/e2b/METRIX_E2B_PROTOCOL.md:330、373、411；metrix/sandbox/sb2/results/command_output/sb2_run.txt:38 | 补充第 1 轮 MINOR-7 的粗估。ST11 只用一次逐步检查的实测值（F、A 取大），实测值约 ≥ 9.8 秒即可达到界限（n_fine 2,931，余量 1.412 小时）。SB2 的 152 次逐步检查中，≥ 9.8 秒的只有 1 次（第 70 步 15.08 秒；9.54 秒在第 75 行，低于阈值）。由此粗估 1 − (151/152)^2 ≈ 1.3%：计数取自已提交的原始输出，概率是推算。段 T 的 ST20 时间上限 0.5 小时，按常数估计为 0.442 小时，两种检查 × 1.15 时约 0.464 小时（手算，未验证）。两个概率协议都没有写出 | 「check_target, 15.08 s」 | 登记即可；建议在冻结报告中写出这两个推算值，供 Owner 上机前参考

MINOR | metrix/sandbox/sb2/results/sb2_result.json:35376-35388；METRIX_E2B_PROTOCOL.md:386 | 第 1 轮漏看。SB2 记录的训练步耗时为 F 平均 0.388 秒、A 平均 0.677 秒，约是第 13 节所用 E2 预检常数（0.2105、0.3534）的 1.84 倍与 1.92 倍，协议没有提及这一差异。按 SB2 的值重算，上限约加 0.18 小时：两种检查 × 1.15 时为 10.26 小时，仍 < 10.5，所以 H 仍为 12.0；余量由 0.419 降到约 0.24 小时（推算，未验证）。常数的取法照原消息 A 第 7 项「其余取 E2 正式预检记录」，所以不算违规 | 「"A": {"n": 124, "mean": 0.6772864946509681 …}, "F": {"n": 475, "mean": 0.38769771590485774 …}」 | 登记；在冻结报告或 RUNBOOK 中写明，预检的 F、A 步耗时若接近 SB2 的值，ST11 的余量会变小

MINOR | metrix/e2b/audit/e2b_protocol_apply.py:713、725-728、763 | `EXTRA_LINES` 中第 242、380、381 行的理由文字从不输出：这三行被改动覆盖（hit），4.1 只显示所在节的理由。注释「listed with the reason they stay」对这三行也不准确。E2B_CHANGES.md 的输出本身正确（L2262、2286、2287） | `reason = reason_for(sec) if hit else EXTRA_LINES.get(n) or …` | 脚本卫生，不影响冻结文件；以后改脚本时可以删去这三条理由，或者改为对「改」的行也输出

MINOR | metrix/e2b/audit/e2b_ruling_numbers_stdout.txt:88；METRIX_E2B_PROTOCOL.md:409 | 协议引用的 stdout 写的余量是 0.4195 小时，先取到 4 位再取到 3 位会得到 0.420，正是 BLOCK 2 的成因。协议写了 1,510 秒，可以据此反推精确值 | 「= 10.5000 - 10.0805 = 0.4195 h (1510 s)」 | 在冻结报告中写出精确值 0.419464 小时；协议不必改

MINOR | METRIX_E2B_PROTOCOL.md:105、124、145、147、149、178、254、255、392、427；三个 manifest（见第 1 轮 MINOR-1、2） | 第 1 轮 MINOR-1 至 MINOR-9 原样登记，状态不变，理由成立 | 见 `reviews/tree-2195256d94df/code-reviewer_r1.md:70-86` | 无

## 相关文件（绝对路径）

- /home/user/OpenMythos/metrix/e2b/METRIX_E2B_PROTOCOL.md
- /home/user/OpenMythos/metrix/e2b/ARM_SPACE.json
- /home/user/OpenMythos/metrix/e2b/reports/E2B_CHANGES.md
- /home/user/OpenMythos/metrix/e2b/audit/e2b_protocol_apply.py
- /home/user/OpenMythos/metrix/e2b/reviews/tree-27a3cc421759/R1_HANDLING.md
- /home/user/OpenMythos/metrix/e2b/reviews/tree-27a3cc421759/review_input_r1_to_r2.diff
- /home/user/OpenMythos/metrix/e2b/reviews/tree-27a3cc421759/step0_tools.txt
- /home/user/OpenMythos/metrix/e2/results/preflight_record.json
- /home/user/OpenMythos/metrix/sandbox/sb2/results/sb2_result.json
- /home/user/OpenMythos/metrix/sandbox/sb2/results/command_output/sb2_run.txt
- /home/user/OpenMythos/metrix/e2b/audit/e2b_ruling_numbers_stdout.txt

结论：PASS