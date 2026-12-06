# code-reviewer 审查意见：METRIX-E2「解释裁决补丁」工作提交，第 1 轮

- 审查对象：暂存树 a542453dcd22c26491703db4d74f88988086b8b4，HEAD 为 8d0c5d2b。
- 依据：/home/user/OpenMythos/metrix/e2/reviews/tree-a542453dcd22/review_input.diff、暂存树中的代码、冻结协议 /home/user/OpenMythos/metrix/e2/METRIX_E2_PROTOCOL.md、/home/user/OpenMythos/metrix/e2/ARM_SPACE.json，以及 Owner 消息 /home/user/OpenMythos/metrix/e2/tasks/E2_IMPL_RULING_OWNER_MESSAGE.md。
- 我只用 Read、Grep、Glob，没有运行任何代码。凡是没有引用已入库原始输出的判断，都是代码阅读得出的结论，标注「未验证」。
- 已入库的原始输出：ruling_pytest.txt、drills/make_drill_inputs.txt、drills/normal_smoke_stdout.txt、smoke_report.json。引用它们的判断视为已验证。

## 一、发现（严重度 | 文件:行号 | 问题 | 证据 | 建议）

MAJOR（不确定；非实质） | /home/user/OpenMythos/metrix/e2/src/metrix_e2/pipeline.py:2237；/home/user/OpenMythos/metrix/e2/src/metrix_e2/errors.py:64-69；/home/user/OpenMythos/metrix/e2/src/metrix_e2/metrics.py:174-176、280-282 | 这是对 Executor 所提问题的判断。标记之后缺字段时，两处读取得到 IMPLEMENTATION_FAIL，不是 BLOCKED：缺 NOT_REACHED 比较的 DEV 值，以及 F-rep1 没有 draws。其余崩溃（KeyError 等）得到 BLOCKED。IMPL_REPORT 第 10 节第 14 项写的是「ImplementationFail → BLOCKED」，与代码不符。本补丁没有改动标记之后的读取：diff 中 test_result_content（pipeline.py:1915-1946）与 metrics.compute 都没有变化，所以没有新增行为，符合 B 2「不得再有新行为」的字面要求。不确定之处在于：B 2 的前提是现有行为为「字段缺失 → BLOCKED」，这个前提对上面两处不成立；Review Gate 是否要求这两处也记为 BLOCKED，我无法判断。实际影响很小：B 1 的核对与读取用的是同一个判定（testgate.py:410-416 直接调用 MT.full 与 MT._dev_values_of；testgate.py:425-434 核对 draws），所以这两条分支在标记之后已经走不到（未验证） | `status = getattr(e, "status", None) or "BLOCKED"`（pipeline.py:2237）；ImplementationFail 的构造是 `super().__init__(None, "IMPLEMENTATION_FAIL", message)` | 不要改代码：现在改就是在标记之后新增行为，违反 B 2「保留」。按 Executor 的计划在报告中写明这处出入并登记，由 Review Gate 确认是否接受。

MINOR | /home/user/OpenMythos/metrix/e2/src/metrix_e2/interpretations.py:17 | 模块说明提到「E2_RULING」，但没有这个名称；实际存在的是 ACCEPTED_E2、E2_RULING_SOURCE 和 _ruling | `(E2_RULING: the status, the time of the ruling, ...)` | 改成实际名称。

MINOR | /home/user/OpenMythos/metrix/e2/src/metrix_e2/interpretations.py:195-197 | E2-I7 的 where 漏列了几个新函数：testgate.write_st10_stop_record、testgate.is_d1_test_stop、pipeline.st10_stop_record_written、termination.is_st10_stop_record、termination.d1_test_stop_without_record，以及 termination.check 中的 gone_field | `"where": "damage_e2.d1_test_core, ..., termination.st10_stop_problems"` | 补全，或登记。

MINOR | /home/user/OpenMythos/metrix/e2/src/metrix_e2/testgate.py:413 | 跨模块调用了 metrics 的私有函数 _dev_values_of。这样写是有意的，好处是与读取方用同一判定，但命名上它是私有函数 | `MT._dev_values_of(fam, x, y, name)` | 改为公开名称，或加注释说明为什么共用。

MINOR | /home/user/OpenMythos/metrix/e2/src/metrix_e2/testgate.py:525-526；termination.py:89、140、152；pipeline.py:2193；pipeline.py:268 与 metrics.py:369 | 常数重复定义：D1_TEST_DOMAIN_KEYS 与 D1_DOMAIN_KEYS、D1_TEST_REASONS 与 D1_REASONS、ST10_STOP_KEYS 与字面量 `["d1_test", "stop"]`；COST_KEYS 与 COST_MEAN_KEYS 内容完全相同 | 例如 `return isinstance(rec, dict) and sorted(rec) == ["d1_test", "stop"]`（pipeline.py:2193） | 各保留一个出处，其余引用它；或登记。

MINOR | /home/user/OpenMythos/metrix/e2/src/metrix_e2/testgate.py:350-351 | test_checkpoints 缺失或不是列表时，没有直接的提示。只有在 statuses 齐全时，才会间接报出「the uses miss ...」（395-399）；无论如何都会拒绝。正式路径上 _records（241-246）会先拦下；冒烟路径（check_test_inputs）不调用 _records | `for i, x in enumerate(ck if isinstance(ck, list) else []):` | 加一句「test_checkpoints missing」。

MINOR | /home/user/OpenMythos/metrix/e2/src/metrix_e2/testgate.py:384 | run 记录的 checkpoints 如果是非可迭代的真值（例如整数），这里会抛 TypeError，于是在标记之前直接崩溃，而不是给出写明缺项的拒绝。流水线写出的总是列表，属于边界情况 | `for c in rec.get("checkpoints") or []` | 先判断 isinstance(list)；或登记。

MINOR（不是本补丁引入；超出 A 3 范围） | /home/user/OpenMythos/metrix/e2/src/metrix_e2/damage_e2.py:109、207、225；testgate.py:480-486 | 第 10 步还有三种 ST10：v1b 重生成的哈希不符、行位置相交、D2 TEST 不足 700。它们同样已经读过 TEST 来源行，但不写 st10 记录，所以 refuse_if_st10_record 不会拒绝第二次生成。A 3 只裁决了 < 60 的情形，实现与裁决一致 | `raise ST10Error("D2 TEST: %d items, ...")`；这条路径下不调用 is_d1_test_stop | 登记，并报 Review Gate 决定是否扩大范围；本轮不要改。

MINOR | /home/user/OpenMythos/metrix/e2/src/metrix_e2/test_data.py:99-111；pipeline.py:2185-2193 | 如果 commit_paths 提交或推送停止记录失败（BLOCKED），这份记录会留在工作区。st10_stop_record_written 只检查工作区，records_written 就会列出一个没有入库的文件。终止前核对的第 (i) 项（工作区干净）会因此 FAIL，问题能暴露出来（未验证） | `p = r.out_root / TG.ST10_RECORD_REL` | 登记即可。

MINOR | /home/user/OpenMythos/metrix/e2/src/metrix_e2/pipeline.py:2331-2332；/home/user/OpenMythos/metrix/e2/tests/test_testgate.py 的模块说明与 test_current_state_refuses_every_test_path | 两处说明已过时：smoke_refusals 的说明仍写「代码已提交时先因 PENDING 被拒」；测试的说明写「真实仓库从不被写入」。现在 TG.authorize 在真实仓库上会 fetch（写入 .git/FETCH_HEAD），并且需要网络；fetch 失败同样算「TEST path refused」，所以测试仍会通过 | `authorization (the PENDING interpretations, then the missing records and approvals)` | 更新说明，或登记。

MINOR（未验证） | /home/user/OpenMythos/metrix/e2/reports/ruling/ruling_pytest.txt:9-10；drills/make_drill_inputs.txt:12-13；reviews/tree-a542453dcd22/step0_tools.txt:6-7 | 测试与演练是在树 db83e4d6… 上运行的，被审查的是树 a542453…。两者的差别应当只有证据文件，但没有给出 src 与 tests 子树的哈希，无法核实代码相同 | `$ git write-tree` 输出 `db83e4d6afdf72fd658ee6eee73e1e74cc59e270` | 在报告中给出两棵树的 `git rev-parse <tree>:metrix/e2/src` 与 `<tree>:metrix/e2/tests`。

MINOR（未验证） | /home/user/OpenMythos/metrix/e2/tests/test_scenarios.py:190；testgate.py:317-456 | 新核对要求 uses 等于协议第 9 节的集合，要求可比较做法三个种子的 cost 齐全，并拒绝未知的 statuses 键，比读取方更严。场景 6、8、9 的选择冻结记录（含不可比较做法）由 pipeline.step9 写出，但没有测试在这样的记录上跑过这项核对，因为场景测试把 MT.compute 换成了桩。按代码阅读，它与 pipeline.test_checkpoints（1566-1596）、arm_statuses（1521-1530）、dev_split 与 cost（1545-1563）、metrics.family（195-199）一致。万一误拒，会在租用的机器上挡住 TEST；TEST 不会因此被用掉 | 冒烟只覆盖了全部可比较的情形（normal_smoke_stdout.txt:96） | 登记；可以补一个用真实 compute 的不可比较场景测试。

MINOR | /home/user/OpenMythos/metrix/e2/reports/impl/drills/make_drill_inputs.py:138；同文件的 ST10_D1_EXCLUSIONS；tests/test_testgate.py 中的 excl | 两点：一是 `not drills` 永远为假，因为 str.split 至少返回 `['']`；二是 125 与 16 是魔法数字，可以从 contract.damage.d1_test_positions 和 d1_test_min 推出 | `if not drills or any(...)` | 登记。

MINOR | /home/user/OpenMythos/metrix/e2/src/metrix_e2/pipeline.py:2061；test_data.py:18 | 说明文字有行超过 120 字符 | — | 风格问题，登记。

MINOR（仅供参考） | /home/user/OpenMythos/metrix/e2/src/metrix_e2/interpretations.py:218-222 | E2-I8 的文字按 A 1 保持不变，所以没有写出 authorize 现在也做 B 1 的核对。B 1 是 Owner 的指令，不是解释，这里没有矛盾 | — | 不改；报告中提一句。

没有发现 BLOCKER。

## 二、Owner 指定的三个问题

### (1) B 1 的核对是否覆盖标记之后读取的每一个字段？

**结论：在「选择冻结记录与各 run 记录」的范围内，全部覆盖（代码阅读，未验证）。** 逐项缺失的 10 个参数化测试和 B 3 的 2 个测试都已通过（ruling_pytest.txt:62-73，已验证）。

两次核对读到的是同一份记录：
- 标记之后用到的 recs["selection_freeze"] 是 pipeline.py:2084 从 HEAD 读出的。
- 核对读的是远端最新提交上的推送版本。check_checkout 要求 HEAD 等于远端最新提交（testgate.py:156-159）。
- verify 还按 sha256 把记录与授权绑定（testgate.py:284-287）。

**A. 选择冻结记录（读取位置 → 覆盖它的核对）**

1. `test_checkpoints[i].run` 与 `.step`，经 model_name 得到名字后取 evals[name]（pipeline.py:1930-1933）。
   - 覆盖：testgate.py:353-355（run 为非空字符串，step 为 int）、358-359（不得重复）。
   - evals 里一定有这个名字，因为 test_models 在标记之前（pipeline.py:2089；testgate.py:695-705）用同一份清单建好了全部模型。
2. `test_checkpoints[i].uses[j].key` 与 `.seed`，读取时做 `int(u["seed"])`（pipeline.py:1932-1933）。
   - 覆盖：testgate.py:367-377（非空列表；key 属于 STAGE1+ARMS；seed 是协议的种子；同一 (key, seed) 不得出现两次）。
   - 另有 testgate.py:395-399：uses 必须等于协议第 9 节的清单。
3. `statuses[k].comparable`，k 为 Z 以外的全部键（pipeline.py:1934）。
   - 覆盖：testgate.py:333-346（必须是 dict；未知键拒绝；每个 STAGE1+ARMS 键的值为 bool）。
   - 由此一并覆盖 metrics.full（metrics.py:77-79）和 interference 读取的 `comparable["A-seq"]`（metrics.py:254）。
4. draws：读取时对键做 `int(s)`（pipeline.py:1935）；f_rep1_groups 读 `sd.draws[s]` 与 `d[f]`，其中 f 属于 batch1（metrics.py:279-286）。
   - 覆盖：testgate.py:418-424（键必须是种子）、425-434（uses 中每个 F-rep1 种子都有一个 dict，值为非负 int；给了 batch1 时，必须覆盖 batch1）。
   - batch1 的来源与 test_result_content 的 batches 是同一个对象 r.eval_batches（pipeline.py:2078、2105-2106、2136）。test_data 在读 TEST 来源行之前也做了同样的核对（test_data.py:174）。
5. cost：读取时对 `cost[arm].seeds` 的键做 `int(s)`（pipeline.py:1936）；metrics.cost 在三个种子齐全时读 `per[s][k]`，k 属于 COST_MEAN_KEYS（metrics.py:377-380）。
   - 覆盖：testgate.py:436-443（seeds 是以种子为键的 map）、444-455（齐全时 COST_MEAN_KEYS 每项都是数值）。
6. `dev_values.comparisons`（pipeline.py:1938）。family 对 TEST 上不齐全的比较调用 _dev_values_of（metrics.py:195-199、169-177），读取 X、Y、metric、status == NOT_REACHED、dev_values，且必须恰好一条。
   - 覆盖：testgate.py:401-416，用的是同一个 full() 判定和同一个函数。
7. compute 的其余子函数（values、matching、f_cons_r、secondary、rag_comparison、d1_windows、t1、t3、final_status）只读 sd.ends（来自第 2 项）、sd.comparable（来自第 3 项）和评测结果，不再读记录。

**B. 各 run 记录（runs 在 pipeline.py:2090 从 HEAD 读出）**

8. 标记之后 checkpoint_of 读 `runs[run]["checkpoints"][*].step`，要求恰好一个（pipeline.py:2121、1958-1964）。覆盖：testgate.py:384-387。
9. r.reload 读 `ck["path"]`（pipeline.py:548）。覆盖：testgate.py:391-392。文件存在与大小由标记之前的 check_checkpoint_files（pipeline.py:1986-1999）核对。
10. 重载后比较 state_sha256（pipeline.py:2122）。覆盖：testgate.py:389-390（run 记录的值等于清单的值）、361-363。bytes 只在标记之前读（pipeline.py:1996），覆盖：testgate.py:393-394。

**C. 从标记之前带入的 models**

models 的 parts、state_sha256、aliases 来自 test_models（testgate.py:693-705）；aliases 的格式由 testgate.py:364-366 核对。

**未覆盖：无。**
- 范围之外的读取：标记之后的 require_test_session 与 finish_test_evaluation 读 marker、st10 记录和 data-auditor 计数（testgate.py:766-780、805-808）。它们在标记之前已由 st10_check（testgate.py:726）核对。
- preflight 记录只在标记之前读（pipeline.py:2085、2099）；标记之后的 before_run() 不读它。

### (2) < 60 的 st10 记录是否可能含有 TEST 内容或哈希？

**结论：不可能（代码阅读，未验证；已入库的演练输出与测试佐证，已验证）。**

1. 内容由 testgate.py:536-571 生成，只来自核对过的值：
   - 领域名必须等于协议的领域名（548-549）。
   - rows、kept、excluded 是非负 int，且 rows = 75（556-557）。
   - 位置是 125–199 之间的 int，已排序、无重复（558）。
   - 原因只能是 L8 或 L6（559-560）。
   - 每个值都是重新构造的（564-565）。
   - reason 由 `{领域: kept}` 与 minimum 拼出（569-570），不用 str(e)。
   - 顶层只有 stop 和 d1_test 两个键（569-571）。
2. 写入：write_st10_stop_record 只写这一份内容（testgate.py:577-582）。
3. 提交：只提交这一个路径（test_data.py:109；commit_paths 要求暂存列表等于 rels，testgate.py:188-192）。
4. 停止发生时还没有写出任何 TEST 文件：第 180 行停止，文件在第 185-187 行才写。stop.info 的来源 damage_e2.py:184-187 只有计数、位置和原因。
5. 终止前核对也会拒绝任何多余的字段（termination.py:192-193、207-208）。
6. 已验证：演练提交的记录原文见 drills/make_drill_inputs.txt:223-295，只有 stop 和 d1_test。测试 test_d1_test_domain_below_60_kept_is_st10 与 test_d1_test_stop_writes_only_the_stop_record_and_refuses_a_second_generation 都通过（ruling_pytest.txt:36、74），它们断言记录中没有 40 位以上的十六进制串，也没有窗口文本。

记录中只有被排除行的位置和 L8 或 L6 的原因，这两项正是协议 4.2 要求记录的。

### (3) TEST 路径相对补丁之前有没有放宽？

**结论：没有放宽（代码阅读，未验证）。** 唯一一处有意的放开，是 13 条解释由 PENDING 改为 ACCEPTED（interpretations.py:122-255）之后，pending_problem 返回 None。这正是 A 部分裁决的目的。

其余改动只增加核对，没有删除检查，也没有调换原有检查的顺序：

1. **authorize**：pending → checkout → _records → [新增核对，testgate.py:260] → 批准。
2. **begin_test_evaluation**：refuse_if_marker → verify → [新增核对，testgate.py:723] → test_evaluation 批准 → st10_check → test_models → 提交前置条件 → 标记。
3. **test_evaluate**（pipeline.py:2078）、**generate_test**（test_data.py:174）、**冒烟 test_stage**（synthetic.py:200）：各增加一次核对。
4. **fetch**：新核对里的 fetch 在写标记之前；标记与结果之间没有新增 fetch。test_ib24 通过（ruling_pytest.txt:58，已验证）。
5. **< 60 的 ST10**：现在会写出停止记录。refuse_if_st10_record 的代码没有改，它因此会拒绝第二次生成（变严）；st10_check 也拒绝用这份记录评测（testgate.py:605-606，对应测试通过，ruling_pytest.txt:74）。
6. **新参数**：generate_test(a, fz=None)、record_stop(path, e, fz=None, root=None)、begin_test_evaluation(batch1=None)。命令行与 RUNBOOK 路径都用默认值（test_data.py:127、130；正式调用方传入了 batch1）。batch1=None 只会让新核对变弱，不影响原有检查。
7. **终止前核对**：遇到停止记录时，其余字段记为 NOT_PRODUCED（termination.py:619-623）。这是对终止前核对的有界放宽，不属于 TEST 路径，并且由严格的 st10_stop_problems 约束。
8. **测试**：「当前状态」两个测试不再断言具体的拒绝原因，这是 Owner C 3 的要求。这一改动只涉及测试，不涉及路径代码。

## 三、解释清单

1. **13 条状态。** 全部为 ACCEPTED_E2 =「ACCEPTED（Review Gate 2026-12-06）」（interpretations.py:122、137、149、161、171、184、194、216、224、232、240、248、255）。每条都带 ruling：time「2026-12-06 JST」、by「Review Gate (approved by the Owner)」、source 为入库的 Owner 消息、item 为 part A item 1/2/3（E2-I4 是 2，E2-I7 是 3，其余是 1）。与 A 部分一致。
   - pending() 为空：test_current_state_refuses_every_test_path 断言 `INT.pending() == []` 并通过（ruling_pytest.txt:47，已验证）。
2. **A 1。** E2-I1、I2、I3、I5、I6、I8、I9、I10、I11、I12、I13 在 diff 中只加了 status 与 ruling，protocol、text、reason、where 都没有改（review_input.diff:196-341）。一致。
3. **A 2。** E2-I4 的新文字（interpretations.py:163-169）写明 Z 为 2 × t_reload（它的起点，以及为 (i) 重新载入阶段 1 的 checkpoint），与代码一致：pipeline.py:504 `reloads = (2 if spec.stage == "Z" else 1) if reload else 0`，Z 调用时 reload=True（pipeline.py:826）。diff 中 stage_seconds 没有改动，符合「只改文字」。
4. **A 3。** E2-I7 的新文字（interpretations.py:200-213）写入了 Owner 消息的全部要素：写入、提交、推送；内容只有停止码与原因和各领域的值；不含 TEST 文件与哈希；停止文件与第 10–12 步实验记录保留；此后拒绝第二次生成；终止前核对认作 ST10 提前结束。protocol 字段引用了 4.2 的「(results/st10_record.json)」。where 不完整，见第一节 MINOR。
5. **E2-I7 (a) 与冻结协议不矛盾，不需要停下。**
   - 协议 4.2（METRIX_E2_PROTOCOL.md:139）：「记录每个领域的排除数与被排除行的位置(results/st10_record.json)。任一领域保留的窗口数 < 60 → ST10」。(a) 正是把这些值写进协议点名的这个文件。
   - 第 12 节第 10 步（:350）：「记录 results/st10_record.json」。
   - 第 9 节（:243）：「只生成一次」。(a) 加强了这一点。
   - 第 14 节（:385）：未执行的部分逐条列为 NOT_PRODUCED。这与停止记录中其余字段记为 NOT_PRODUCED 一致；ARM_SPACE.json:494-498 列出的这些字段都按此处理。
   - ST10 的动作（11.2，:313）不受影响：TEST 不评测，状态 BLOCKED。

结论：PASS