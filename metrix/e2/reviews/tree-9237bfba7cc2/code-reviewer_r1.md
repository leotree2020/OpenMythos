code-reviewer 第 1 轮：METRIX-E2 实现，第 1 个工作提交（暂存树 9237bfba7cc21ce11f3f073cb5ac4d9baeeac0d4，HEAD 98d254d02605569577537b9a5763de4ecbce0018）

运行环境：我没有运行任何代码，也没有调用 git，只读了仓库文件（Read、Grep、Glob）。引用仓库中已提交原始输出（写明路径与行号）的判断视为已验证；其余判断都是读代码得出的，没有实际运行。凡是要靠运行才能确认的结论，都已标「未验证」。
依据：
- 冻结协议 /home/user/OpenMythos/metrix/e2/METRIX_E2_PROTOCOL.md 与同目录的四个 JSON；
- 任务 /home/user/OpenMythos/metrix/e2/tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md 的 C 部分；
- 裁决 E2_STOP1_RULING_OWNER_MESSAGE.md 的 A 部分第 2 项与 B 部分第 4 项 a–c；
- diff /home/user/OpenMythos/metrix/e2/reviews/tree-9237bfba7cc2/review_input_v1b_to_e2.diff。

没有发现 BLOCKER。有 4 条 MAJOR，其中第 2 条与 E2-I7 有关，须交 Review Gate 裁决。

## 一、发现

MAJOR | /home/user/OpenMythos/metrix/e2/src/metrix_e2/metrics.py:177-180（由 :398-410 的 compute 在 TEST 上调用） | 一方不可比较（NOT_REACHED）的比较，字段名叫 dev_values，实际取的是当前 split 的值。在 TEST 上，它存的是可比较一方的 TEST 值，而且 TEST 值没有标为 NOT_PRODUCED。这违反协议 10.2（METRIX_E2_PROTOCOL.md:267）：「只报告已有的 DEV 值…TEST 值列为 NOT_PRODUCED」。不可比较做法的 checkpoint 本来就不进 TEST 清单（pipeline.py:1587-1593），所以这个分支在 TEST 上一定会出现 | `item.update(status=NOT_REACHED, word=None, dev_values={side: {s: v[key] for s, v in vals[side]["seeds"].items()} for side in (x, y)})` | 按 sd.split 区分：DEV 上保留 dev_values；TEST 上写 TEST 值为 "NOT_PRODUCED"，DEV 值引用选择冻结记录；termination 增加对此字段的核对。未验证：冒烟的合成 TEST 中七项全部可比较（wc1_smoke.txt:104），没有走到这个分支。

MAJOR（不确定，交 Review Gate） | /home/user/OpenMythos/metrix/e2/src/metrix_e2/test_data.py:96-109、:156；/home/user/OpenMythos/metrix/e2/src/metrix_e2/interpretations.py:170-179（E2-I7） | 某领域保留的窗口 < 60 时触发 ST10，此时各领域的排除数与被排除位置不写入 results/st10_record.json。它们只写进停止文件，而停止文件由可选参数 --stop-record 指定（默认 None，且必须在仓库外）。协议 4.2 D1 TEST 一行（METRIX_E2_PROTOCOL.md:139）写的是：「记录每个领域的排除数与被排除行的位置(`results/st10_record.json`)。任一领域保留的窗口数 < 60 → ST10」。协议是否要求 ST10 情形也写这个文件，原文不明确；如果要求，E2-I7 就是与原文矛盾，而不是补空白。另外，这条路径不写 st10_record，refuse_if_st10_record（testgate.py:284-288）就挡不住再次生成。v1b 同样如此（metrix/e1-v1b/src/metrix_e1v1b/test_data.py:133、:153），所以不算相对 v1b 的放宽 | `ap.add_argument("--stop-record", default=None, ...)`；E2-I7："the stop file holds the same per-domain values (no TEST file is written)" | 交 Review Gate 二选一：(a) 在 < 60 时也写入并推送只含计数与位置的 st10_record.json（或另一个入库记录）；(b) 把 --stop-record 改为必填，并写明它的入库步骤。

MAJOR | /home/user/OpenMythos/metrix/e2/SUBMISSION_NOTE.md:64、:47；/home/user/OpenMythos/metrix/e2/reports/impl/wc1_smoke/smoke_report.json:65、:71、:88、:91 | TEST 路径的测试覆盖比 v1b 小：
- v1b 的 test_testgate、test_step11、test_leakage、test_termination、test_stops 等都没有移植，而 testgate.py 相对 v1b 改了 +102 −133 行。
- 冒烟中两条 TEST 命令的拒绝，都是被第一道检查 code_commit（代码未提交）挡下的。之后的防线在命令层面都没有走到：PENDING、选择冻结记录、批准、只生成一次 / 只评一次、标记、claim。
- 只有直接调用 authorize() 的那一次显示了 PENDING 拒绝（smoke_report.json:42-44）。
读代码看这些防线都还在（见第二节第 (3) 问），但证据不足 | 两条命令的 `"reason": "IMPLEMENTATION_FAIL: uncommitted changes in the code ("` | 提交之后，在 code_commit 能通过的状态下重跑两条命令的拒绝路径，应停在 PENDING。或者移植对应的单元测试，至少覆盖：选择冻结记录有 stop 或清单为空时拒绝、claim 只一次、标记单独提交、标记之后不 fetch。

MAJOR（不确定） | /home/user/OpenMythos/metrix/e2/reports/impl/wc1_pytest.txt:6-7；wc1_smoke.txt:5-6；wc1_gpu_trial_smoke.txt:6-7；drills/make_drill_inputs.txt:6-7；对照 /home/user/OpenMythos/metrix/e2/reviews/tree-9237bfba7cc2/step0_tools.txt:6-7 | 全部运行证据绑定的暂存树是 cc1ee74f79f89bd3a0e199d1c8ada8fc46133629，被审查的是 9237bfba…。仓库中没有输出证明两棵树在 metrix/e2/src、run_e2.py、tests、.gitignore 上相同。差别很可能只是证据文件，但没有证实 | `$ git write-tree` → `cc1ee74f…` 对 `9237bfba…` | 入库 `git diff --stat cc1ee74f 9237bfba -- metrix/e2/src metrix/e2/run_e2.py metrix/e2/tests metrix/e2/.gitignore` 的原始输出，应为空。

MINOR | /home/user/OpenMythos/metrix/e2/src/metrix_e2/train.py:178-186、:371-387；/home/user/OpenMythos/metrix/e2/tests/test_equality.py:48-54 | 检查前后「不变」的运行时防线比较的是 `_version` 计数和 torch CPU/CUDA 的 RNG 状态，不是逐位哈希；经 `.data` 的写入或 `p.data = …` 赋值不会被发现。E1 测试中的「检查」只是一次 probe 前向，不是真实的 acquisition_check（score_qa） | `out = [(id(p), p._version) for p in params]`；`logits = model(input_ids=probe).logits` | 可以接受。要更强的保证，可在冒烟或段 T 中，对一次真实检查前后的参数与优化器状态算 state_sha256 并入记录。

MINOR | /home/user/OpenMythos/metrix/e2/src/metrix_e2/train.py:254 | 「S_max 必须是检查步」的构造时校验对阶段 1 跳过了。现有冻结值下不会出问题：180 % 12 == 0，q0 总是 12 的倍数。但这道防线比阶段 2、3 的弱 | `if fixed is None and not self.is_check(s_max) and number != 1:` | 阶段 1 也校验 s_max % coarse_stage1 == 0 且 s_max % fine == 0。

MINOR | /home/user/OpenMythos/metrix/e2/src/metrix_e2/pipeline.py:710-712 | 阶段 1 的 a_0 ≥ 4/5 时，代码报 ImplementationFail；协议 6.2 写的是「各阶段：a_0 ≥ 0.80 时按第 6.3 节第 5 条」，即训练 0 步。在 PN 成立的前提下这个分支不可达（ST2 先停），所以只是与原文写法不一致 | `raise ImplementationFail("%s: a_0 = %s >= 4/5 at a stage 1 cannot occur after PN ...")` | 保留为断言即可，在 E2-I2 中注明。

MINOR | /home/user/OpenMythos/metrix/e2/src/metrix_e2/pipeline.py:500-504 | ST7 前瞻只给 Z 算一次 t_reload，而 z_run 实际重载两次（:825 reload_start，:836 reload）；结果前瞻略偏低。检查次数按 S_max/3 估计，对阶段 1 是上界，可以接受 | `(p["t_reload"] if reload else 0.0)` | Z 按 2 × t_reload 计。

MINOR | /home/user/OpenMythos/metrix/e2/src/metrix_e2/pipeline.py:1135-1137；/home/user/OpenMythos/metrix/e2/src/metrix_e2/evaluate.py:514-521 | 段 T 直接调用私有函数 E._score_parts，绕过了 trial_test_code_path 里的 require_gpu；trial_test_code_path 在 E2 中没有调用者，成了死代码。这条路径只读 DEV 文件（evaluate.py:511 TRIAL_TEST_FILES），不涉及 TEST | `E._score_parts(m, r.tok, ..., "test", E.TRIAL_TEST_FILES, TG.CHECKPOINT_PARTS, False, E.BATCH_SIZE)` | 给 trial_test_code_path 加 parts 参数并调用它。删除死函数须按 metrix/CLAUDE.md 第 7 节等待人工指令。

MINOR | /home/user/OpenMythos/metrix/e2/src/metrix_e2/stops.py:55；/home/user/OpenMythos/metrix/e2/src/metrix_e2/stops_v1b.py:110-267 | 全包只用到 stops_v1b 的 `STV.action`。其中 st1–st22，包括 E2 中已不存在的 ST3/4/5/14/19/21/22，都不可达，留下误调用 v1b 停止码的风险 | `STV.action`（全包唯一引用） | 在模块说明里写明「只用 action」，或加一个 import 白名单测试。

MINOR | /home/user/OpenMythos/metrix/e2/src/metrix_e2/interpretations.py:241-243 | applies() 没有调用者，是死代码 | `def applies(entry_id):` | 在依赖 v1/v1b 解释的地方使用它，或去掉。

MINOR | /home/user/OpenMythos/metrix/e2/src/metrix_e2/pipeline.py:1664-1667 | 段 1 没有调用 begin_segment("1")，其余各段都有。日志只有「segment 1 ended」（wc1_smoke.txt:27-28），段 1 运行期间 current_segment 为 None | `step1(r); step2(r); step3(r); r.end_segment("1")` | 在 step1 之前调用 r.begin_segment("1")。

MINOR | /home/user/OpenMythos/metrix/e2/src/metrix_e2/pipeline.py:259-260 | F-cons 阶段 3 的句子被计入 replay_sentences。协议 10.5 只要求 F-rep 区分新句与复习句（METRIX_E2_PROTOCOL.md:281），这个命名容易误读 | `"replay_sentences": steps * (per.get("replay", 0) + per.get("stage3", 0))` | 另设 stage3_sentences 字段。

MINOR | /home/user/OpenMythos/metrix/e2/src/metrix_e2/rag.py:100-104 | summary() 把没有分数的 fact 静默剔除，分母变小也不报错，会掩盖缺行 | `b1 = [f for f in batches["batch1"] if f in have]` | 缺分数时抛错，或在返回值中记下缺失数。

MINOR | /home/user/OpenMythos/metrix/e2/src/metrix_e2/pipeline.py:370-387 | 冒烟中 clock_copies 写的是固定的替身内容，所以段 2–8 都是「equal to HEAD, nothing to commit」（wc1_smoke.txt:43、53、64、74、84、100、107）。正式模式下逐段字节复制 gpu_clock.json 与 device_ledger.json 的分支（:379-382）没有任何测试或冒烟走到。未验证 | `if self.mode.formal: if not src.exists(): continue; dst.write_bytes(src.read_bytes())` | 在 CPU 上用一个伪造的正式模式时钟或台账文件，测一次逐段入库。

MINOR | /home/user/OpenMythos/metrix/e2/tests/conftest.py:3-4、:28-33 | 没有测试使用 inputs_dir fixture；模块说明「需要 tokenizer 的测试读取 METRIX_INPUTS_DIR」与实际不符 | `def inputs_dir():` | 去掉，或改正说明。

MINOR | /home/user/OpenMythos/metrix/e2/src/metrix_e2/contract_e2.py:252、:300、:317 | ci_primary=(0.625, 99.375)、Trial(steps=12, check_steps=(6, 12))、word_pattern="[0-9a-z]+" 在协议文本正则全匹配之后写死。数值不会悄悄偏离协议，但属于魔法数字 | `ci_primary=(0.625, 99.375)`；`Trial(seed=int(tseed), steps=12, check_steps=(6, 12))` | 从匹配组中解析出数值。

## 二、五个问题（原消息 C 部分第 8 项）

(1) 学习量检查前后，参数、优化器状态与随机流是否逐位不变？
回答：是（有保留，见 MINOR 第 1 条）。
- 每次 event 前后的运行时防线在 /home/user/OpenMythos/metrix/e2/src/metrix_e2/train.py:371-387：
  - 先记录 torch CPU/CUDA 的 RNG 状态；
  - 只释放梯度（:172-175，p.grad=None；下一步 :423 会先 zero_grad(set_to_none) 再 backward，所以没有影响）；
  - 记录全部可训练参数与优化器状态张量的 id 与 _version；
  - 在 eval() + no_grad 下执行检查；
  - 之后逐项比较，任何不同都报 ImplementationFail。
- 训练流用 rng_rule 置换（streams.py），不经过 torch、random 或 numpy 的全局 RNG。
- 经验证据：tests/test_equality.py:62-73 的 E1，有检查与无检查训练到同一步，逐张量 torch.equal，且 state_sha256 相同。wc1_pytest.txt:19 显示 PASSED（已验证）。
- 保留：这道防线不是逐位哈希；E1 测试用的是 probe 前向，不是真实的检查。

(2) 每个停止条件是否只读 DEV 的学习量（检查值），不读任何损伤数值与 TEST？
回答：是。
- 阶段内的 REACHED / OVERSHOOT / NEVER 只读检查值，见 train.py:276-291（sched.record 与 outcome）。检查值来自 train.py:294-300（target_value 只取检查记录里的精确 acq1 / acq2）；检查本身是 pipeline.py:584-602：E.acquisition_check 只对 DEV 学习题打分，得到 Acq1 / Acq2，不含 D1 / D2。
- a_0 的来源：
  - 阶段 1 是 N 段 1 完整 DEV 评测的 Acq1（pipeline.py:605-613），这是协议 6.2（METRIX_E2_PROTOCOL.md:200）规定的读法，仍是 DEV 学习量；
  - 阶段 2、3 是上一阶段终点检查值（pipeline.py:715）。
- ST23 / ST26 只读状态，ST25 只读两组终点检查的 Acq1（stops.py:188-226；冒烟中输入为检查值，见 smoke_report.json:8-22，已验证）。
- ST24 只读 Z 的 DEV 候选分数与张量相等性（pipeline.py:828-877）。
- ST27 只读 state_sha256（pipeline.py:635-651、:1597-1612）。
- 以上没有一处读损伤数值，也没有一处读 TEST。

(3) TEST 路径相对 v1b 有没有任何放宽？
回答：否，代码中没有发现放宽。逐项防线：
- 授权与 PENDING：testgate.py:240-249（authorize：PENDING → 拒绝，fetch 核对，选择冻结记录，test_generation 批准）；testgate.py:252-275（verify：PENDING → 拒绝；绑定记录与批准的 sha256；gate0 / gate_d 字段必须为 None）。
- 选择冻结记录：testgate.py:222-237，必须已提交并推送、没有任何 stop、TEST 清单非空且每项都有 state_sha256。
- 只生成一次：test_data.py:140-144 与 testgate.py:284-288、:320-321。
- 只评一次与标记：pipeline.py:2052（refuse_if_test_evaluated）；pipeline.py:2083（testgate.begin_test_evaluation 单独提交标记，并核对 test_evaluation 批准）；claim_checkpoint（rag.py:81，以及 evaluate_model 内）。
- ST10：testgate.py:341 的 st10_check，以及 damage_e2 的 < 60 判定。
- 显存前置核对：pipeline.py:2059，在标记之前。
- 标记之前在 CPU 上重算 state_sha256：pipeline.py:2064-2070；GPU 上 N 的哈希对 CPU 的哈希：pipeline.py:2079-2082。
- 标记与结果之间不 fetch：testgate.py:262-268，有 session 时不调用 check_checkout，按标记提交读取；pipeline.py:2088-2118 的循环中没有 fetch。
- 新增的 RAG TEST 路径受同一道门：rag.py:69-81（verify_authorization 带 session、require_test_session、require_gpu、claim）。
- 去掉 Gate 0 / Gate D 记录检查，是因为 E2 没有这两道门（E2 11.2），不算放宽。
- 保留：这些防线在命令层面没有被冒烟走到（见 MAJOR 第 3 条）。

(4) 段与段之间有没有任何等待人工输入之处？
回答：否。
- pipeline.py:1659-1690 的 segments_1_to_8 顺序执行步 1–3 与段 2–8。end_segment（pipeline.py:393-402）提交、推送后立即返回。
- 在 metrix/e2 下所有 .py 中检索 `input(`、`sys.stdin`、`getpass`，都没有命中。
- 唯一的停顿在第 9 步之后：TEST 需要 Owner 的批准文件才能运行，这是协议规定的停点，不在段与段之间。
- 冒烟日志（wc1_smoke.txt:27-111）中，各段结束后下一段在同一秒内开始，已验证。

(5) RAG 的检索库与提示里有没有任何 DEV 或 TEST 的问句、答案？
回答：否。
- 检索库只有 train_F.jsonl 的 240 句（rag.py:89 `Library(data["train_F.jsonl"], rag)`，rag.py:38-41）。
- 提示 = 4 句检索结果 + 当前一题的问句（rag.py:49-52）；当前题本身就是被评测的题，不含任何其它 DEV 或 TEST 的问句与答案。
- 训练句含有与评测题相同的答案事实，这是协议第 8 节的设计（检索库就是 TRAIN），不是泄漏。

## 三、解释清单

- v1 / v1b 的沿用判定（E2_APPLICABILITY，/home/user/OpenMythos/metrix/e2/src/metrix_e2/interpretations.py:28-99）：
  - _check()（:232-238）保证它恰好覆盖 v1 与 v1b 的全部条目。
  - 标为 not applicable 的各条，理由都对应 E2 确实没有的结构：没有插值 / iso、Gate D、L、按 pass 的运行、MARGIN_RECORD、Z0、ST21 / ST22；或已由 E2-I1 / I3 / I4 取代。抽查的条目合理。
  - 我没有逐条复核每个 ACCEPTED 条目在 E2 中是否仍然成立。
- E2-I1 至 E2-I13 均为 PENDING，基本都是对协议没写明之处的读法。两条需要注意：
  - E2-I7：可能与协议 4.2「记录每个领域的排除数与被排除行的位置(results/st10_record.json)」矛盾（见 MAJOR 第 2 条），应交 Review Gate；如果裁定为矛盾，按指令应停下报告。
  - E2-I5：把选择冻结记录也写到 ST24 / ST27。协议 11.2 表（METRIX_E2_PROTOCOL.md:323、:326）对这两个码没有写「写选择冻结记录」，但也没有禁止；而且该记录带有 stop，TEST 照样被拒（testgate.py:227-230）。所以是补空白，不是矛盾。
  - E2-I8：只要求选择冻结记录（没有 Gate 0 / Gate D），与 E2 的门结构一致。
- PENDING 时 TEST 的两条命令是否一律拒绝：是。
  - test-generate：test_data.py:145 → testgate.authorize:243-245；
  - test-evaluate：pipeline.py:2053 → 同一函数；
  - 之后每条 TEST 路径都经 testgate.verify:259-261 再查一次，含 RAG（rag.py:77）。
  - pending()（interpretations.py:246-255）检查全部条目；E2-I1 至 I13 都是 PENDING，所以不为空。
  - 证据：smoke_report.json:42-44，authorize 以 PENDING 拒绝（已验证）。两条命令本身在冒烟中是被 code_commit 先挡下的，PENDING 拒绝在命令层面没有走到（见 MAJOR 第 3 条）。

结论：PASS