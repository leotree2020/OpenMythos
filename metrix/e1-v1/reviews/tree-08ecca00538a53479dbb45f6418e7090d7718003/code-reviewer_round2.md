# code-reviewer round 2 (last round), E1-V1 implementation stage B first work commit, staged tree 08ecca00538a53479dbb45f6418e7090d7718003
# extracted unchanged from code-reviewer_round2_transcript.jsonl by metrix/e1-pilot/reports/round6/review_extract.py
---
code-reviewer 第 2 轮（最后一轮）：暂存树 08ecca00538a53479dbb45f6418e7090d7718003（相对第 1 轮 6e4ff303…，相对 HEAD 75361f67）

我按仓库中的 /home/user/OpenMythos/.claude/agents/code-reviewer.md 执行（只读；工具为 Read、Grep、Glob；它的 tools 行与已加载定义一致）。我没有运行代码，也没有运行 git。凡是引用已提交（暂存）原始输出的判断，都写明了路径与行号；其余需要标注的判断标了『未验证』。

结论先说：四条 MAJOR 的处理正确。MAJOR 1、2 的新测试确实检验了第 1 轮指出的问题。没有 BLOCKER。修复新引入了一条潜在的 MAJOR，按第 9 节，本轮之后只能登记，不再改代码。另有若干 MINOR。

严重度 | 文件:行号 | 问题 | 证据 | 建议

MAJOR | metrix/e1-v1/src/metrix_e1v1/train.py:314 | 新加的 dose_point_handler 用 `Fraction(...)` 包住 acquisition 的返回值，绕过了 iso._exact 对非精确值的拒绝（协议 6.4 第 2a 条）。如果 acquisition 返回 float，会被默默换成二进制有理数，例如 float 0.7 变成 0.6999999999999999555…，小于 Fraction("0.70")。这会改变第 6.7 节的保存决定、第 6.4 节的夹逼判断和记录下来的曲线，且不报错。修复前，float 在 should_save 里会触发 TypeError。不确定之处：本提交中这个函数没有生产调用方；stats.acc 返回 Fraction（stats.py:55-60），按正常接线不会出错。风险是潜在的，但会影响协议一致性和指标，所以列为 MAJOR | `a = Fraction(acquisition(ev))`；iso.py:24-29 `if not isinstance(v, (int, Fraction)): raise TypeError("acquisition %r is not exact (protocol 6.4 2a ...)")` | 返回值不是 int 或 Fraction 时抛 ImplementationFail（或原样传给 save_reasons，由 _exact 拒绝），并加一项测试：返回 float 的 acquisition 被拒绝。本提交已是最后一轮，登记交 Review Gate；阶段 C 接线前处理

MINOR | metrix/e1-v1/src/metrix_e1v1/interpretations.py:115-119 | V1-I17 有两处表述与代码不完全一致。(a)「(all 3 seeds bracketed)」：iso.method_status 只检查「出现的每个种子都已夹逼」，不检查种子数是否为 3（第 6.4 节第 4 条写的是「3 个种子」）。这一点是 iso.py 原有的，第 1 轮我漏掉了。(b)「the checkpoints of its bracketed seeds are not evaluated on TEST」说得过于绝对：同一个 checkpoint 如果也是另一个可比较 t′ 的夹逼端，仍然会进 TEST 清单。代码的实际行为是「不因这个 t 进入清单」 | iso.py:97-99 `return COMPARABLE if per_seed and all(b["status"] == BRACKETED ...)`；iso.py:165-167 `if x["status"] == COMPARABLE: ... want[(m, s, e[side]["dose_index"])] = ...`（按 (方法, 种子, 剂量点) 去重） | 表述改为「不因该 t 进入 TEST 清单」；method_status 或 iso_points 核对种子集合等于 contract.methods[m].seeds。登记

MINOR | metrix/e1-v1/tests/test_train.py:231-235 | 新测试的三组数据中，d0（这里是第 3 遍）在 L、A 两组里本来就按 6.7 规则保存。因此，如果 d0 规则被误用到 F 以外的曲线，这个测试发现不了。另外，经 handler 的对照组（j 为 None，「always: X final」）没有覆盖。参数旁的注释也不完整：L 第 3 点还有 t=0.8（|0.75−0.8|=0.05），A 第 1、2 点还有 t=0.9（|0.85−0.9|=0.05，|0.86−0.9|=0.04）。期望集合本身正确，见下文我的逐点复算 | `("L", [...], [2, 3, 4]),  # 6.7 only (t = 0.7 at 2 and 3, t = 0.9 at 4)`；`("A", [...], [1, 2, 3]),  # t = 0.8 at 1, 2; t = 0.9 at 3` | 加一组 d0 不满足 6.7 的 L 或 A 数据和一个对照组用例；补全注释。save_reasons 层面已由 test_train.py:225 覆盖。登记

MINOR | metrix/e1-v1/src/metrix_e1v1/train.py:312-322 | handler 用的是构造时传入的 spec，没有核对 event["spec"]。如果把为 F-seed101 构造的 handler 传给另一个 run 的 train_run，会按 F 的规则（含 d0）、用 F-seed101 的文件名保存，不报错。现有的「out of order」检查只能拦住同一个 handler 被重复使用的情形 | `reasons = save_reasons(spec, contract, event["pass"], j, acqs)`；`save_checkpoint(event["model"], spec, ...)` | 在 handle 开头加 `if event["spec"] != spec: raise ImplementationFail(...)`。登记

MINOR | metrix/e1-v1/src/metrix_e1v1/train.py:304, 321-322 | 第 1 轮已登记的 ST18 静默跳过，现在扩展到了生产 handler：disk_check 默认是 None，阶段 C 漏传时 ST18 不执行 | `def dose_point_handler(..., disk_check=None)`；train.py:347-348 `if disk_check is not None:` | 并入已登记的那条：正式模式缺少 disk_check 即拒绝。登记

MINOR | metrix/e1-v1/tests/test_train.py:115-132 | 测试 2 仍用测试内的 _evaluator，每个剂量点都无条件保存，没有走生产 handler。docstring 写「optionally the 6.7 decision」，但实际没有做 6.7 判定；参数 acqs 没有调用方传入，是死参数。保存不改变训练这一点仍然成立：第 2 轮全部 219 项通过（reports/impl/b/t4_round1_fixes.txt:181，已验证），而 handler 只是「评测 + save_reasons（纯函数）+ save_checkpoint」的组合 | `"""... and optionally the 6.7 decision with a checkpoint save of every point ..."""`；`def _evaluator(..., acqs=None)` | 在测试 2 的「保存」情形中改用 T.dose_point_handler 加真实评测；修正 docstring，删去 acqs。登记

MINOR | metrix/e1-v1/reports/impl/b/provenance_check.txt:30, 50, 71, 84 | 暂存树中的 provenance_check.txt 仍是第 1 轮树的输出，而 provenance_diffs.txt 已经重新生成。当前树的核对结果只在 t4 第 C 部分。两份文件对应的树不同，读者可能误以为 provenance_check.txt 对应本提交 | provenance_check.txt:71 `train.py (修改): +348 -280`；t4_round1_fixes.txt:253 `+376 -280`。interpretations.py +110 对 +117（:30 对 :212）；test_st12.py +161 对 +164（:50 对 :232）；test_train.py +288 -285 对 +320 -284（:84 对 :266）（已验证） | 在报告中注明 provenance_check.txt 是第 1 轮的输出，当前结果见 t4 第 C 部分；或下一次提交时重写。登记

MINOR | metrix/e1-v1/tests/test_st12.py:11-15 | docstring 先写「test code opens no TEST source file except for its whole-file sha256 and footer row count」，接着用「besides」列出另一种读取，前后自相矛盾。引用的 reports/impl/IMPL_B_REPORT.md 在暂存树中还不存在。披露本身如实 | Glob metrix/e1-v1/reports/impl/*.md 只有 IMPL_A_REPORT.md 和 PROVENANCE.md | 改为「除下列两种情形外不打开」；报告提交时确认该文件存在。登记

MINOR | metrix/e1-v1/reports/impl/b/t4_round1_fixes.txt:1-4 | 第 1 轮已登记的问题仍然存在：原始输出没有记录 `git write-tree`，219 项通过与暂存树 08ecca00 只能通过第 A 部分的 diff 间接对应 | `$ git diff --stat 6e4ff30388060905943e23aec83fdcf0c6bceb16` 之前没有 tree hash | 同已登记项

已核对、未列为问题的部分：

一、MAJOR 1（绑定嵌入只写一份）：已修复。
- 修法：train.py:364-369 改为 `sd = model.state_dict()`，与 Pilot 相同（metrix/e1-pilot/src/metrix_e1/pilot.py:466）。state_dict 默认返回 detach 后的张量，与参数共享存储；torch.save 对同一 storage 只写一次。
- 关于 2 处 clone 被删除：LoRA 路径的 adapter_state 仍然逐键 clone，适配器没有绑定，没有问题。torch.save 是同步写盘，保存的是当时的值，不受后续训练影响。在 GPU 上保存的是 CUDA 张量，reload_checkpoint 用 `map_location="cpu"`（train.py:383），与 Pilot 一致；GPU 上的行为『未验证』。
- 测试 test_train.py:254-261 有区分力：tiny 配置为 vocab 151936 × hidden 64（conftest.py:62-63），嵌入约占唯一参数的 99%。若嵌入写两次，文件约为 2 倍，阈值 1.05 一定不满足；重载后 data_ptr 相等的断言在逐键 clone 下也必然失败。「旧代码会让此测试失败」是推理，『未验证』。
- 当前 transformers 版本的 state_dict 同时含 `model.embed_tokens.weight` 与 `lm_head.weight`，且重载后仍共享存储：由 219 项通过证实（t4_round1_fixes.txt:181，已验证）。这也证实了我第 1 轮标为『未验证』的前提。

二、MAJOR 2（6.7 当场保存的生产路径）：已修复。
- 流程：dose_point_handler（train.py:304-326）按「评测 → Acq → 追加 a_j → save_reasons(a_1..a_j) → 有理由才 save_checkpoint」执行。
- 时机：handler 在 train_run 的 eval + no_grad 区间内调用，有随机流检查（train.py:551-568）。
- 防重用：复用同一个 handler 时，`len(acqs) != j` 会报错。
- 去重：同一遍既满足 6.7 又是 F 的 d0 时只保存一次。
- 对照组：j 为 None 时不追加，按「always final」保存。
- 期望集合：我按协议第 6.7 节原文（METRIX_E1V1_PROTOCOL.md:188）逐点复算了三组数据，t ∈ {7/10, 8/10, 9/10}，τ_DEV = 1/10（DOSE_SPACE.json:137-144；contract.py:226 转为精确有理数）。L 得 {2,3,4}，F 得 {3}（只有 d0），A 得 {1,2,3}，与测试一致。A 组第 4 点 |0.99−0.9| = 0.09 ≤ 0.10，但 t = 0.9 已在第 3 点越过，所以不保存：这一组检验了「尚未被越过」这个条件，不是空测试。
- 夹逼端检查：只有 L 在 0.7（第 2、3 点）、A 在 0.9（第 2、3 点）为 BRACKETED，两端都在已保存集合中。
- 文件集合：断言比较的是 tmp_path 中实际写出的文件名集合，正是第 1 轮要求的检验。

三、MAJOR 3（V1-I17）：已登记，状态 PENDING。
- 它在 pending() 中，pending_problem 因此继续让所有 TEST 路径拒绝执行（interpretations.py:8, 123-132；leakage.py:329）。
- 与代码的主要语义一致：只有 COMPARABLE 的 (方法, t) 进入 TEST 清单（iso.py:165-167），freeze_content 的 docstring 已指向它。两处表述偏差见上面的 MINOR。

四、MAJOR 4：只改 docstring，如实写明 `generated` fixture 按行首字节匹配和计数。是否属于裁决第 4 项的例外，仍待 Review Gate 确认。

五、防范对象：在 TEST 闸门的范围内（意外评测 TEST 两次，或在 ST10 不成立时评测 TEST），本轮修复没有新增任何 TEST 路径，无发现。

六、除修复外没有其它改动（第 3 项）。
- review_fixes_round2.diff 只涉及 8 个文件：PROVENANCE.md 的 train.py 一行；provenance_diffs.txt；新文件 t4_round1_fixes.txt；interpretations.py；iso.py；train.py；test_st12.py；test_train.py。前 6 个源码和说明文件与 t4 第 A 部分的 --stat（t4_round1_fixes.txt:4-11）一致。
- 我读到的工作区文件内容与 diff 一致。
- provenance_diffs.txt 中各 hunk 的行数变化与源码改动逐一对应：interpretations +7；test_st12 +3；train.py +1（import）、+27（handler 25 行 + 注释净增 2 行）；test_train +33。provenance_check.py:73 确实会重写这个文件。
- 「暂存树相对 6e4ff303 没有其它改动」这一判断依据的是未提交的 reviews/ 下的 diff，我没有运行 git，『未验证』。

七、其它：train.py 新增的 `from fractions import Fraction` 有使用；测试数由 215 增至 219，即 handler 的 3 个参数化用例加 1 个绑定嵌入测试，与新增测试相符。

结论：PASS
