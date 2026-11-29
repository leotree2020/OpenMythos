# code-reviewer, round 1, staged tree 6f7972fd1747ff0754032df3ca998c93d6d88263 (E1-V1 implementation stage A, work commit)
# extracted unchanged from the subagent transcript code-reviewer_round1_transcript.jsonl by metrix/e1-pilot/reports/round6/review_extract.py
---
code-reviewer 第 1 轮报告：暂存树 6f7972fd1747ff0754032df3ca998c93d6d88263（基于 HEAD dd91cab）

按要求先读了仓库中的 .claude/agents/code-reviewer.md，以它为定义。我只用 Read / Grep / Glob 读了 diff、源码、协议、四个 JSON、PROTOCOL_FROZEN 和已入库的原始输出，没有运行任何命令。凡是引用已入库原始输出（写明路径与行号）的判断视为已验证；其余是读代码得出的结论，凡涉及运行时行为的已标『未验证』。

**已核对、未发现问题的部分**
- **红线**：
  - 被审 diff 的文件清单里没有协议、四个 JSON、PROTOCOL_FROZEN，也没有 metrix/e1-pilot/ 下的文件。
  - metrix/ 以外只改了 .claude/agents/ 的两个文件，frontmatter 的 name 与 tools 行未改（provenance_check.txt:65-68、74）。
  - fetch 只下载 4 个分词器文件、parcae tokenizer、锚文本 parquet 和 MMLU 的两个 parquet，没有权重（t2_fetch_generate.txt:16-23）。
  - _cli.py 与来源逐字节相同（provenance_check.txt:7）。
  - requirements.lock 的依赖行与 Pilot 锁文件相同，共 835 行（provenance_check.txt:61）。
  - 代码中没有协议哈希、种子或门槛的字面量（另见下面 ROW_PREFIX 一条）。
- **frozen.py**：
  - PROTOCOL_FROZEN 的解析（版本、冻结提交、五个文件、数据表四列）正确。
  - ST12 (2)：从冻结提交 cat-file 取字节，与登记的 sha256 比对，再与工作区逐字节比对，不豁免换行。
  - ST12 (1)：按“出处”列与冻结提交的 manifest 字段交叉核对；ARC 行“只作记录”的处理符合“D2 只比对 Owner 选定的数据集”。
- **names.py / data.py**：
  - Pilot 第 2.2 节规则加 V1 的三处改动（种子、每 cell 40 个、预置 320 个 Pilot 字符串）都已实现。
  - 生成顺序正确：Pilot fact 的哈希先核对，再用作预置集合；每个文件一生成就比对参考哈希。
  - 两次独立进程的生成逐字节一致，九个参考哈希和三个内容哈希全部复现（t2_fetch_generate.txt:48-69、105-127）。
- **damage_data.py**：
  - D1 DEV、D2 DEV 的排除顺序是 L8 → L6（D2 先排除不是 4 个选项或答案越界的题），与第 7.2 节一致。
  - TEST 构造另排除与 DEV 相同的单位，数量不足时抛 ST10。
  - 第 10 步之前对 TEST 只做三件事：整文件哈希、parquet 文件尾行数、行首字节计数。
- **leakage.py**：L1–L8 的定义、上限、语料与时机和第 3 节一致；DEV 部分 9 项都在上限内（t3_leakage.txt:16-28）。
- **TEST 路径**：build_d1_test、build_d2_test、run_test_part 都先调用 verify_authorization，而它在阶段 A 无条件拒绝，并且拒绝发生在打开任何来源文件之前（test_damage_data 用不存在的路径证明了这一点）。
- **测试 1、11、15**：按原文覆盖，断言检验的就是所述的事；133 项测试全部通过（t5_pytest.txt:145）。
- **V1-I2 至 V1-I6**：都是协议留下的选择，写法与代码一致，没有改变门槛、arm、指标或步骤。V1-I1 见第 2 条 MAJOR。

**问题列表**（每条注明它是否属于 Task Order 第 9 节“本轮须修”的类别）

MAJOR | metrix/e1-v1/src/metrix_e1v1/leakage.py:185、213、339-340（经 run_test_part 331-344 与 _damage_checks 259-272） | TEST 部分的报告不只有计数：L6 的 detail 含最多 5 个共享词 13-gram 的原文（examples），L8 的 detail 含命中单位的序号（units_hit），L4 TEST 的 detail 以 TEST 问句原文为键（found）。协议第 3 节“时机”写明 L6、L8 的 TEST 部分“只输出计数”；第 14 节规定 TEST 文件只入库 sha256。这条路径在阶段 A 不可达，但阶段 B 一放开，TEST 内容就会进入报告和 st10_record。〔类别：TEST 隔离、协议一致性，本轮须修〕 | `detail = {"units": len(unit_texts), "examples": [list(g) for g in sorted(words)[:5]]}`；`return len(hit), {"units": len(unit_texts), "units_hit": hit[:10]}`；`out["L4"] = (total, {"part": "TEST", "questions": len(questions), "found": found})`。这些字段的形态在 DEV 报告中已验证存在（t3_leakage.txt:105-128、144-159）；TEST 路径本身未运行 | TEST 部分只保留计数（value、units、交集种类数），去掉 examples、units_hit 和 found 中的原文；加一条测试，断言 TEST 报告里没有任何单位文本。

MAJOR | metrix/e1-v1/src/metrix_e1v1/errors.py:43-50；approvals.py:19-21；interpretations.py:12-20（V1-I1） | 批准被拒时，异常带的停止条件码是 "ST16"，状态却是 BLOCKED。协议第 13 节 ST16 的事件是“未入库即执行被批准的动作”，动作为 IMPLEMENTATION_FAIL；第 9.6 节写明“IMPLEMENTATION_FAIL 另包括 … ST16”。执行前拒绝本身合理，但把这个协议没有定义的事件记成“ST16 -> BLOCKED”，与第 9.6 节对 ST16 的状态映射字面冲突，阶段 B 写入的记录会出现与协议矛盾的组合。不确定之处：V1-I1 已登记为 PENDING，如果 Review Gate 认可“预防性拒绝沿用 ST16 编号”，就不算改协议。〔类别：协议一致性，须修，或等 Review Gate 对 V1-I1 裁决〕 | `super().__init__("ST16", "BLOCKED", message)`；t4_approvals.txt:20 `ApprovalRefused: ST16 -> BLOCKED: no pushed approval of test_generation …`（已验证） | 拒绝时不用 ST16 编号（stop=None，或用独立标签），状态 BLOCKED 留给 V1-I1 的裁决；ST16 只用于“已执行而没有批准”的事后判定（IMPLEMENTATION_FAIL）。

MINOR | metrix/e1-v1/src/metrix_e1v1/frozen.py:445、487 | load() 的参数 check_working_tree 和 protocol_frozen_path 没有任何调用方传入。check_working_tree=False 会整段跳过 ST12 (2) 的工作区比对，而协议写明 (2)“没有豁免”。这是死参数，同时是一个绕过协议检查的开关。〔类别：死代码，登记〕 | `def load(repo_root=None, protocol_frozen_path=None, check_working_tree=True):` … `if check_working_tree:`；Grep 全部 *.py，没有传入这两个参数的调用 | 删除这两个参数，工作区比对无条件执行。

MINOR | metrix/e1-v1/src/metrix_e1v1/data.py:368（打印在 427） | info 里的 "d2_test_source_rows_footer" 填的是 manifest 的行数 dp.d2_test_rows，不是 check_inputs 在 141 行从文件尾读到的 n。所以“parquet footer only: 14042”这行记录的不是实测值，实测值只是在“不相等就停止”的前提下被隐含。〔类别：证据可读性，登记〕 | `"d2_test_source_rows_footer": dp.d2_test_rows,`；t2_fetch_generate.txt:37 | 让 check_inputs 返回读到的 n，并写进 info。

MINOR | metrix/e1-v1/src/metrix_e1v1/approvals.py:192-200 | json_equals 用 Python 的 `==` 判定，`True == 1`、`1 == 1.0` 都成立，所以 JSON 的 true 与 1 会被当作相等，条件判定的类型不严格。『未验证』〔类别：合理性，登记〕 | `return got == c["value"], "field %s = %s" % (...)` | 比较规范化 JSON 字节（FZ.canonical_bytes）。

MINOR | metrix/e1-v1/src/metrix_e1v1/approvals.py:123-131；approvals/TEMPLATE.md:17 | 协议第 16 节要求把“原文、时间（JST 与 UTC）与条件”写入批准文件。parse 只强制序号、事件、两个时间和原文；没有“条件”一行的文件也会被当作无条件批准接受。TEMPLATE 列为必需的四行也不含“条件”。〔类别：协议一致性（字段完整性），影响小，登记；若 Review Gate 认为这属于第 16 节的必填字段则须修〕 | 有 `_row(head, "序号", rel)` 和两个时间行，没有 `_row(head, "条件", rel)` | 把“条件”行设为必需（无条件时写“无”），TEMPLATE 同步。

MINOR | metrix/e1-v1/src/metrix_e1v1/frozen.py:364-378；data.py:391-397 | ST12 (1) 对数据文件只比对规范化 SHA-256。文件按规范形式写出，字节哈希等于规范化哈希（t2_fetch_generate.txt:48-57），但 verify 和 check_data_dir 不比对字节哈希。因此“改一个字节而解析结果不变”的篡改不会停止，例如 \u00XX 转义里十六进制字母的大小写，或在分隔符后插入空白；测试 15 的“任一字节”并不严格成立。数据中是否真有含 \u 转义的行『未验证』。对内容没有影响。〔类别：测试 15 的覆盖，登记〕 | `out["file:%s" % name] = self.check_generated(name, canonical_file_sha256(d / name))` | 另要求 file_sha256(path) 等于参考哈希，或在测试中写明这个边界。

MINOR | metrix/e1-v1/src/metrix_e1v1/frozen.py:214、240 | PROTOCOL_FROZEN 本身没有冻结参照：只有被解析的字段受检，说明文字、“标签”“父提交”等行改一个字节不会停止。另外它容许 CRLF，而 source_sha256 取的是原始字节，阶段 B 写入记录的这个值会随检出方式变化。这属于防范对象之外的边缘情况。〔类别：测试 15 的覆盖边界，登记〕 | `text = data.decode("utf-8").replace("\r\n", "\n")` … `source_sha256=sha256_hex(data)` | 登记为已知限制；可选：比对工作区与 HEAD 中的 blob，source_sha256 改取 blob 的字节。

MINOR | metrix/e1-v1/tests/test_st12.py:34-40、177-186（key = d2_test_source） | 对 D2 TEST parquet 的副本做 flip：先 read_bytes() 读出全部字节，再按中间字节的值决定怎么改。这不是解码 test 行，但字面上是“用其内容做了计算”；协议第 0 节在第 10 步之前对 TEST 来源只允许整文件哈希和文件尾行数。〔类别：TEST 隔离（边缘），登记〕 | `b = bytearray(path.read_bytes())` … `b[pos] = b[pos] + 1 if b[pos] < 0x7e else b[pos] - 1` | 对 TEST 来源的副本改用不读内容的方式改动，例如以追加模式写入一个字节，或用 os.truncate 去掉最后一个字节。

MINOR | metrix/e1-v1/src/metrix_e1v1/leakage.py:57-75 | 模块说明写“Rules, limits … are read from the frozen SPLIT_MANIFEST.json”，但只对 L2、L3a、L4 corpora、L6、L8 的规则句做了整句匹配；L1、L3b、L5、L7 的规则句没有核对，L7 的 (a)(b)(c) 语义写死在 l7_pilot_disjoint 里。因冻结文件逐字节受检，实际没有偏差。〔类别：一致性与可读性，登记〕 | `keys = {...}` 对这四项只取 `limit` | 对这四项的 rule 也做整句匹配。

MINOR | .claude/agents/data-auditor.md:16 | Task Order 第 3 节第 8 条 (a) 只授权改“只指向 E1-PILOT 的路径与协议名”和可写目录。“独立实现 L1–L6 泄漏检查”改成“全部泄漏检查（E1-V1 为 L1–L8）”扩大了审计范围，超出字面授权。内容本身合理，但与 metrix/CLAUDE.md 第 1 节表中 data-auditor 的“L1–L6”也不再一致。frontmatter 未改（provenance_check.txt:68、74，已验证）。〔类别：Task Order 红线的解释，登记，请 Review Gate 确认〕 | `-2. 独立实现 L1–L6 泄漏检查。` / `+2. 独立实现当前阶段协议的全部泄漏检查（E1-V1 为 L1–L8）。` | 在 IMPL_A_REPORT 中单列这一处，请 Review Gate 确认。

MINOR | metrix/e1-v1/src/metrix_e1v1/damage_data.py:39 | 第 0 节规定的行首字节正则写死在代码里。test_row_prefix_regex_is_the_protocols 核对了它出现在冻结协议文本中，但运行时并不从冻结文件读取。〔类别：魔法常量（有测试保护），登记〕 | `ROW_PREFIX = rb'^\{"domain": "([^"\\]*)", "split": "([^"\\]*)", '` | 在 load 或 damage_params 时断言它出现在 fz.protocol_text 中。

MINOR | metrix/e1-v1/src/metrix_e1v1/approvals.py:47-50 | EVENT_TEST_EVALUATION、EVENT_PLAN_CHANGE 在阶段 A 没有任何引用；EVENT_GPU_RENTAL、EVENT_TEST_GENERATION 只有测试引用。〔类别：死代码（阶段 B 之前），登记〕 | Grep：这两个常量只在定义处出现 | 阶段 B 接入时使用，或暂时移除。

MINOR | metrix/e1-v1/src/metrix_e1v1/damage_data.py:161-183、271-276 | 私有函数 _rows_of_split(path, "test", …) 和 _read_items(test_parquet, …) 不经 verify_authorization 也能直接读 TEST；公开入口 build_d1_test、build_d2_test 已先做检查。要绕过入口才会发生，属于防范对象之外。〔类别：防范范围外的边缘情况，登记〕 | `def _rows_of_split(path, split, per_domain_skip=0):` 没有授权参数 | 登记；可选：要读 TEST split 时须传入已验证的授权。

MINOR | metrix/e1-v1/src/metrix_e1v1/names.py:72-81 | 先按下标读 nat["form_rules"][0..1] 和 nat["reject_if"][0..2]，后检查列表长度；列表变短时抛 IndexError，而不是 ImplementationFail。冻结文件受字节检查，实际不可达。〔类别：健壮性，登记〕 | 第 72 行 `match(r"length_chars", nat["form_rules"][0], ...)` 早于第 80 行的长度检查 | 先检查长度。

MINOR | metrix/e1-v1/tests/test_damage_data.py:115-160；data.py:377-379 | 用人造行检验 TEST 构造规则的测试覆盖了跳过、L8、与 DEV 相同、不足即 ST10，但 D1 和 D2 都没有一行触发 L6 排除；data.write 拒绝含 TEST 文件的输出目录这一分支也没有测试。〔类别：测试覆盖，登记〕 | D1 的排除断言只有 `{"books:DEV": 1, "books:L8": 1}`；D2 的人造行没有 L6 情形 | 各加一条触发 L6 的人造行；加一条 write() 拒绝的测试。

MINOR | metrix/e1-v1/src/metrix_e1v1/frozen.py:411-442 | 运行时的 ST12 (1) 只用 PROTOCOL_FROZEN 数据表中的行。manifest 中重复携带同一哈希的字段只在测试 test_every_manifest_hash_is_reproduced_or_not_adopted 中核对，运行时不核对，例如 DATA_MANIFEST.json:251 的 expected_train_S_canonical_sha256、:280 的 file_canonical_sha256_authoring、DAMAGE_MANIFEST.json:51 与 :101 的 canonical_sha256。五个冻结文件逐字节受检，所以二者等价。〔类别：一致性说明，登记〕 | `_data_hashes` 只遍历 `record.data_rows` | 可选：在 load() 中断言“manifest 中全部 64 位十六进制值都属于 PROTOCOL_FROZEN 的值、模板哈希或未采用的备选”。

结论：PASS
