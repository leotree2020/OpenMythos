## code-reviewer 审查报告：METRIX-E1-V1B 工作提交 2，第 2 轮（最后一轮）

**结论：PASS。** BLOCKER 0 条，MAJOR 0 条，本轮新增 MINOR 9 条。
- 第 1 轮的 MAJOR 1、MAJOR 2 都已解决。
- data-auditor 第 1 轮 BLOCKER 的代码修改正确，没有引入新问题。
- 四个问题的回答与第 1 轮相同，本轮代码改动不改变任何一个回答。

**审查范围**
- 被审暂存树：e197efb038eff51ceaa99cb2ca4370ae5660d68d；HEAD：55df93651ae02ddb086df848b956891f1d3d3af9。
- diff：/home/user/OpenMythos/metrix/e1-v1b/reviews/tree-e197efb038ef/review_input_r1_to_r2.diff
- 定义：仓库中的 /home/user/OpenMythos/.claude/agents/code-reviewer.md（tools 为 `Read, Grep, Glob`），与已加载的定义一致（reviews/tree-e197efb038ef/step0_tools.txt:29-34）。
- 判断依据：diff、代码、协议、TARGET_SPACE.json 与 Task Order。作者的说明不作为证据。

**运行环境**
- 只在本会话的 Claude Code 云容器（仅 CPU）中用 Read、Grep、Glob 读文件，没有执行任何命令。
- 我读的是工作区文件，无法用 git 核对工作区是否等于暂存树 e197efb0。旁证有两条：
  - 被改的 4 个 src 文件和 test_termination.py 的内容与 diff 一致；
  - drills/make_drill_inputs.txt:50-79 记录的工作区 sha256，与 reviews/tree-e197efb038ef/submission_note_vs_reviewed_tree.txt:3-57 中 e197efb0 的 blob sha256 逐个相同。
- 标「记录」的判断引用被审树中的原始记录，或 reviews/tree-e197efb038ef/ 下的记录。这两处都将随工作提交 2 原样提交，按已验证处理。凡按代码推断运行行为的判断，标『未验证』。

---

### (a) 第 1 轮的 MAJOR 1、MAJOR 2

**MAJOR 1（粘贴脚本全文受 readline 影响）：已解决（记录）。**
- 主路径改为粘贴一行只含 ASCII 的命令（RUNBOOK_A100_V1B.md:80-82），脚本作为文件运行。第 3.1 节（:108）与停点表 P1（:442）也相应改写。
- A：第 3.0 节两个代码块共 12 行，加上脚本末尾打印的 8 条命令行，全部是 ASCII（reports/impl/setup_dryrun.txt:304-348，"checked lines: 20; NOT ASCII: 0"）。
- D6a：在真实 pty 上运行 `bash --norc -i`，覆盖 LANG=C / C.UTF-8 与 bracketed paste 开 / 关四种组合。四种组合下 bash history 收到的命令都与粘贴的那一行逐字相同（:388-391、:419-422、:452-455、:483-486）。脚本跑到「找不到 nvidia-smi」时以 2 退出，shell 仍然开着。
- D6c：同一行，用最不利的组合（LANG=C、不用 bracketed paste），加桩后以 0 退出，并打印四组命令（:489-580）。
- D6e 复现了第 1 轮的损坏：declare -f 结果不同，第 115 行前半丢失，exit=1（:1694-1702）。这说明检查手段能发现损坏。
  - d6e 文件的 sha256 是 4d8f2ffe…（:33），等于第 1 轮树中脚本的 sha256（reviews/tree-318b33187b82/submission_note_vs_reviewed_tree.txt:34）。
  - diff 中两者的 blob id 同为 86d3aaa（review_input_r1_to_r2.diff:99、:4162）。
- D6d：本版全文在四种组合下都是 EQUAL（:1022、:1065、:1258、:1301），只比对了函数（见 MINOR-6）。
- paste_pty.py 在任一检查为 DIFFERENT 时以 1 退出（paste_pty.py:135、:145、:154），setup_dryrun.txt:1701 证实了这一点。
- bash -n 与 shellcheck 对新脚本都以 0 退出（:53-62）。

**第 3.0 节那一行在新机器上能否按所写工作，逐项核对：**
- **apt-get 需要 root**：这一行里没有 sudo。非 root 且没有 curl 时，apt-get 失败，`&&` 链随即停止，不会运行脚本，属于安全失败。但 RUNBOOK 没写「以 root 登录」这个前提，见 MINOR-1。『未验证』
- **curl 的 -f**：HTTP 返回 400 及以上时，curl 以 22 退出。同一 curl 8.5.0、同样的 -fsSL 参数，在 D4 中对 403 返回了 22（setup_dryrun.txt:185，记录）。
- **`&&` 链**：结构是 `cd ~ && { A || { B && C; }; } && curl … && sha256sum … && bash …`。大括号组的返回值是组内最后执行那条命令的状态，所以任何一步非 0，脚本都不会运行。这是读代码的判断；D6 只跑了成功分支，失败分支『未验证』。
- **raw URL**：格式是 raw.githubusercontent.com/<owner>/<repo>/<ref>/<path>，正确。分支名与脚本中的 BRANCH 相同（owner_setup_a100.sh:26），路径就是仓库中的位置。但这个 URL 还没有成功取回过，见 MINOR-2。『未验证』
- **sha256 核对**：有意义。它把实际运行的脚本与克隆检出的提交绑定起来（第 3.1 节记录了 HEAD），可以发现 raw 的 CDN 缓存给出旧版本，或者下载与克隆之间有人推送。缺点是没写不一致时怎么办，见 MINOR-3。
- **四组命令与第 3.1 节**：一致（owner_setup_a100.sh:122-146；RUNBOOK:84、:108）。只有 P1 一行省略了第 3 组中的 `source ~/.bashrc`，见 MINOR-5。

**MAJOR 2（SUBMISSION_NOTE 的重生成记录不在被审树上）：已解决（记录）。**
- 在被审树 e197efb0 本身上，55 行全部 EQUAL，0 缺、0 多（reviews/tree-e197efb038ef/submission_note_vs_reviewed_tree.txt:2-61）。
- 核对脚本 note_rows_check.sh 只读 git 对象（reviews/tree-318b33187b82/note_rows_check.sh:11-24），独立于 make_submission_note.py。
- 生成记录的最后一棵树 f8717a40 与 e197efb0 只差 wc2_submission_note.txt 这一个文件（submission_note_vs_reviewed_tree.txt:62-64）。

### (b) data-auditor 第 1 轮 BLOCKER 的修改：正确，没有引入新问题

- **是否按 reported_values 修正**：
  - TARGET_SPACE.json:306 中这一项的 value 写明了「TEST memory pre-check values」，而 field 只有 counts, files, exclusions。
  - reported_values 中只有这一项指向 st10_record.json（TARGET_SPACE.json:294-311）。
  - ADDED_FIELDS（record.py:50）只作用于这一个路径，reported_entries 把字段接在原有字段之后（:67-70）。
  - V1B-I19 的 where、text、reason 与代码一致，状态仍为 PENDING（interpretations.py:540-553）。
- **对其它记录种类**：没有影响，因为 ADDED_FIELDS 按文件路径生效。test_termination.py:159-182 断言其它种类的 required_fields 不变，全部测试通过（wc2_pytest.txt:21，记录）。
- **result_record**：
  - 只有 Run.write 调用它（pipeline.py:282-291）。
  - 种类 "st10" 唯一的调用方是 synthetic.test_stage，已带上该字段（synthetic.py:151-155）。
- **正式路径与 test-evaluate**：
  - testgate.st10_record 直接组装 dict，不经过 result_record，并且总是写入 test_load_precheck 键（testgate.py:325-340）。
  - st10_check（:367-396）与 begin_test_evaluation（:484-514）都不读这个字段。
  - 因此 TEST 闸门不变。
- **布局核对 test_load_problems（record.py:74-94）对照实际输出**：
  - 实际输出来自 test_data.test_load_values（test_data.py:108-118）与 evaluate.test_load_check（evaluate.py:441-453）。
  - parts 恰为 qa、d1、d2 三部分；每部分恰为 batch_size、dev、over、test 四个键；前三个是 int（`type is int`，排除 bool），over 是 bool；ratio 等于 str(Fraction(3,2)) 即 "3/2"。
  - 顶层的其它键（note、synthetic）允许存在。
  - 结论：不过严，也不过宽。test_termination.py:285-287 对正式与合成两种输出，在 JSON 往返之后都核对为没有问题。
- **两处常量的一致性**：record.py:53、:55 与 evaluate.py:437-438 一致，由 test_termination.py:284 断言。
- **字段存在但值为 null**：record.py:78-79 报 "is null"，终止前核对给出 FAIL，由 test_termination.py:279 覆盖。字段缺失时由字段核对报告（termination.py:426-428），test_load_precheck_problems（:105-112）此时返回空，不重复报告。
- **新测试**：在第 1 轮的代码上失败（缺这个字段仍得到 PASS），在修正后的代码上通过（wc2_fix_r1_tests_on_old_code.txt:14-18、:48-60、:62-71）。失败那次所用三个文件的 sha256，与第 1 轮 note 中的值一致。
- **随机流**：synthetic_test_load 用独立的 rng("test-stage:load")（synthetic.py:49-52、:117），不改变其它合成值。
- **TEST 隔离**：测试中的「TEST 行」由 DEV 行编造（tests/test_evaluate.py:242-249），没有读取 TEST。

### (c) 重跑的记录：全部通过，且就是本轮暂存树的代码（记录）

- **完整测试**：
  - 422 passed，exit=0（wc2_pytest.txt:21-22），运行在 write-tree 0ab13994 上；代码路径的工作区与暂存区之间没有差异（:9-10）。
  - 0ab13994 与 e197efb0 在 src、tests、run_v1b.py、requirements.lock、.gitignore 上没有差异（tested_vs_reviewed_tree.txt:3-4）。
  - 两树之后的差别只在 RUNBOOK、脚本与各种记录（:9-23）。tests 不读 RUNBOOK 或脚本（Grep 只在 tests/test_testgate.py:336、:342 的注释中出现）。
- **三个演练的输入**：
  - 用 0ab13994 生成（make_drill_inputs.txt:6-7）；运行时工作区各代码文件的 sha256 等于 e197efb0 的 note 行（:50-79）；与本树的代码差异为空（drill_code_vs_reviewed_tree.txt:3-4）。
  - normal：PASS，且 st10 记录的字段中有 test_load_precheck（make_drill_inputs.txt:363、:371-373）。
  - declined：PASS_EARLY_STOP（:472-474）。
  - st21：PASS_EARLY_STOP（:565-567）。
  - 这些是 Executor 的自检，正式的演练由 data-auditor 做。
- **试运行 setup_dryrun.txt**：
  - 在 write-tree fb51cea8 上运行；脚本与 RUNBOOK 的 sha256 等于 note 行（:29、:34）；与本树在 scripts、RUNBOOK 与各检查脚本上没有差异（tested_vs_reviewed_tree.txt:5-6）。
  - 退出码：D1、D2 为 2，D3 为 3，D4 为 5，D5 为 4，D7 为 0，A 为 0；D6a 四次都为 0；D6c 为 0；D6d 四次都为 0；D6e 在 LANG=C、不用 bracketed paste 时为 1（预期如此），其余三种组合为 0。全部与所写的预期一致。

### (d) 四个问题（按本轮暂存树重新确认）

以下 8 个文件在 318b3318 与 e197efb0 中的 sha256 相同：train.py、pipeline.py、iso.py、stops.py、testgate.py、test_data.py、evaluate.py、tests/test_train.py（reviews/tree-318b33187b82/submission_note_vs_reviewed_tree.txt:45、50、55、58、61-63、84，对照 reviews/tree-e197efb038ef/submission_note_vs_reviewed_tree.txt:18、23、28、31、34-36、57）。因此行号不变，我也重新读了相关代码。

本轮改动的 4 个文件（record.py、termination.py、synthetic.py、interpretations.py）不涉及训练循环、停止判定与 TEST 闸门，**不改变任何一个回答**。

**(1) 学习量检查前后，参数、优化器状态与随机流是否逐位不变？**
- 结论：在训练循环层面不变；在 GPU 上是运行时守卫，即检测到变化就失败。读代码判断，未在 GPU 上验证。
- 所有事件都经过 train.py:611-635 的 event()，它做四件事：
  - 在 model.eval() 与 torch.no_grad() 下调用（:617-620）；
  - 事件前后比对随机状态，CPU 的，以及在 CUDA 上时 CUDA 的（:460-468、:614、:623-625）；
  - 比对每个可训练参数与每个优化器状态张量的 id 与 _version（:482-490、:616、:626-628）；
  - 任一不同即 ImplementationFail。
- release_gradients（:471-480）只把 grad 置为 None；下一步 :663 的 `zero_grad(set_to_none=True)` 本来也会这样做，所以不影响训练。
- 步序在训练前已确定（:601），学习率只由步数决定（:641），检查只能截断训练（:701-702）。
- 测试 tests/test_train.py:258-310：
  - 覆盖 F、L、A 三个方法和两个阶段，并真实调用 acquisition_check、在 s_t 保存 checkpoint、做完整 DEV 评测；
  - 与不带事件的同一次运行比对 state_dict、优化器张量、CPU 随机状态，以及逐步的 loss、grad_norm、rows，都要求 torch.equal；
  - :310 确认训练确实改变了模型，比对不是空的。
- 不足（与第 1 轮相同）：
  - 测试只在 CPU 上运行，没有覆盖 CUDA 随机流与 bf16 GPU 核；
  - _version 看不到经 `.data` 的原地写入，但 src 中没有这类写入。

**(2) 每个停止条件是否只读 a_q，不读任何损伤数值？**
- 结论：是。读代码判断，未运行。
- 输入来源：pipeline.py:213-216 的 iso_checks 只取 (step, a_q)。
- 方法内提前结束：pipeline.py:1220 调用 ISO.ends_method，进入 iso.py:186-190，再到 seed_status（iso.py:129-139）。
- ST21：pipeline.py:1431 的输入是 status_080（:1240-1241），经 method_points（:1231-1237）只用 iso_checks、NOT_RUN 与 L 的 EXCLUDED；stops.py:258-264 只比较状态字符串。
- ST22：pipeline.py:1446 与 stops.py:267-272，同上。
- 两段式检查的停止：train.py:688-702 把 `sched.record(s, a_q)` 的结果交给 iso.py:74-98 的 CheckSchedule，并且只接受 Fraction 类型的 a_q（train.py:691-693）。
- L 的选择：iso.py:200-206，同样只用 seed_status。

**(3) TEST 路径相对 v1 有没有任何放宽？**
- 结论：没有放宽，有几处更严格。读代码对比，未运行。
- 批准核对：authorize（testgate.py:267-277）检查没有 PENDING 的解释、拉取远端、读取三份记录、test_generation 批准；verify（:280-308）。
- v1b 新增的拒绝：_records（:245-264）在记录中出现 ST21 / ST22 提前结束时拒绝，TEST 列表为空时也拒绝；test_models（:447-481）与记录中的哈希交叉核对，并拒绝重复的模型或 state_sha256。
- pipeline.test_evaluate 的顺序：
  1. code_commit、start_checks、refuse_if_test_evaluated、authorize、ST12（pipeline.py:1736-1740）；
  2. V1-I35 的最大批前置核对（:1745，实现在 :1980-1996）；
  3. 在 CPU 上加载 N 与 test_models（:1751-1754）；
  4. check_checkpoint_files（:1756）；
  5. verify_checkpoint_hashes 在 CPU 上逐个重算 state_sha256（:1757、:1940-1954）；
  6. 之后才调用 begin_test_evaluation 写标记（:1770），其中先 refuse_if_marker，再 test_evaluation 批准，再 st10_check（testgate.py:484-514）。
- 只评一次：require_test_session、claim_checkpoint（testgate.py:525-556）。
- 标记到结果之间：没有 fetch、commit 或 push，只读取标记提交上的 git 对象（verify(session)：:294-301），与 v1 相同（v1 testgate.py:510-523）。
- 本轮的变化：ST10 记录多了一个终止前核对要求的字段。它不进入任何闸门，所以不是放宽。

**(4) 正式运行（run_v1b.py formal，段 1–7）中有没有任何一处会在两段之间等待人工输入？**
- 结论：程序本身不等待。
- segments_1_to_7（pipeline.py:1410-1454）按顺序调用各段；end_segment（:331-339）提交并推送后立即返回。
- src 与 run_v1b.py 中没有 `input(`、`sys.stdin` 或 `getpass`。唯一的 sleep 是 commit_paths 推送重试的退避，有次数上限（testgate.py:210、:220）。
- 唯一可能停下等人的外部情况：git 子进程在凭据失效时在 tty 上提示输入（第 1 轮 MINOR 9，已登记，未修）。

### (e) diff 中有没有超出所述改动的内容：没有

- src 只改了 record.py、termination.py、synthetic.py、interpretations.py。
- 测试的改动是新测试，加上两处测试数据中的 LOAD（test_termination.py:74、:295-296）。这是字段改为必需之后的直接结果。
- RUNBOOK 只改了第 3.0 节、第 3.1 节与 P1 一行（diff:5-47）。
- 其余都是记录文件与两个新的检查脚本：paste_pty.py、owner_paste_ascii.py 相对 318b3318 是新文件（diff:1551-1553、:1620-1622）。

---

### 发现（本轮新增；全部为 MINOR）

MINOR-1 | /home/user/OpenMythos/metrix/e1-v1b/RUNBOOK_A100_V1B.md:81, :442 | 问题：第 3.0 节那一行的 apt-get 没有 sudo，也没有 DEBIAN_FRONTEND=noninteractive；RUNBOOK 没写「以 root 登录」这个前提（:104 还设想了 ~ 不是 /root 的情况）。非 root 且没有 curl 时，这一行以非 0 退出、不运行脚本，属于安全失败；但 P1 对任何非 0 退出都写「停止、退租」，而这一行中 apt-get 或 curl 的失败与机器是否合格无关，照做会放弃一台可用的机器。定级理由：只损失租金，不会导致错误或不可逆的操作；是第 1 轮 MINOR 2、7 的延伸。『未验证』（D6 没有跑失败分支） | 证据：`{ command -v curl >/dev/null 2>&1 \|\| { apt-get update -y && apt-get install -y …; }; }`；P1 写的是 `非 0 退出 → 停止、退租` | 建议：第 3.0 节写明「以 root 登录（Runpod 默认）」；P1 改为「脚本打印『未完成（退出码 2 或 3）』→ 退租；其余非 0（含这一行中 apt-get、curl 的失败）→ 报告 Owner」。

MINOR-2 | RUNBOOK_A100_V1B.md:81；reports/impl/setup_dryrun.sh:16-17；reports/impl/setup_dryrun.txt:67-68 | 问题：真实的 raw URL 还没有成功取回过。容器中对同一分支上 RUNBOOK 的 raw URL 返回 404（该文件尚未推送）；D6 用 file:// 代替；取回被推迟到推送记录 reports/pushes/impl_wc2_push.txt，而该文件不在本树中。URL 的格式、分支名与路径核对正确；Pilot 与 v1 的手册都是无凭据克隆（e1-pilot/RUNBOOK_A100.md:83、e1-v1/RUNBOOK_A100_V1.md:99）。定级理由：失败时 curl -f 以 22 退出，不运行脚本，属于安全失败。『未验证』 | 证据：`404 https://raw.githubusercontent.com/leotree2020/OpenMythos/metrix-e1-v1b-protocol-v1/metrix/e1-v1b/RUNBOOK_A100_V1B.md` | 建议：在推送记录中运行 `curl -fsSL <该 URL> \| sha256sum`，与 83caf2f5… 比对，在 P0 之前确认。

MINOR-3 | RUNBOOK_A100_V1B.md:99, :102 | 问题：下载的脚本与克隆中的脚本的 sha256 核对有意义（理由见 (a)），但没写不一致时怎么办，只能落到总则（:325）；也没有与审查过的 sha256 比对。定级理由：只影响记录与出处，不影响执行。 | 证据：`核对:…;下载的脚本与克隆中的脚本 sha256 相同。` | 建议：在 :102 补一句「不同 → 停下，报告 Owner」。

MINOR-4 | RUNBOOK_A100_V1B.md:89, :102 | 问题：变量文件那一块仍以 `tmux new -s metrix` 开头（第 1 轮 MINOR 3，已登记），本轮又加了「Owner 可以整块粘贴」。脚本第 3 组已建立会话 metrix，第 4 组已在其中启动 Claude Code。于是：在 tmux 内粘贴，这一行报错后继续；在 tmux 外用 bracketed paste 整块粘贴，会先 attach，其余各行要等退出 tmux 之后才在外层 shell 执行；由 Executor 在 Bash 工具中执行，这一行报错后继续。定级理由：只会报错或顺序混乱，不改变状态。『未验证』 | 证据：:89 `tmux new -s metrix`；:102 `Owner 可以整块粘贴` | 建议：删去 :89，或改为「除第一行外整块粘贴」。

MINOR-5 | RUNBOOK_A100_V1B.md:442 对照 scripts/owner_setup_a100.sh:137-140 | 问题：P1 把第 3 组写成 `tmux new -s metrix`，而脚本的第 3 组是 `source ~/.bashrc` 与 `tmux new -s metrix` 两行。P1 同时写了「按脚本末尾打印的四组命令」，以脚本为准，所以只是文字不全。定级理由：仅文字，不影响操作结果。 | 证据：P1 `(…;tmux new -s metrix;…)` | 建议：P1 写成「source ~/.bashrc;tmux new -s metrix」。

MINOR-6 | scripts/owner_setup_a100.sh:9-10；RUNBOOK_A100_V1B.md:84 | 问题：「D6d 本版全文未受损」的说法比检查本身宽。--function 只比对 `declare -f metrix_setup`（paste_pty.py:64-68、:140-147），函数之后的顶层各行（owner_setup_a100.sh:150-163）没有逐字比对。D6e 的结论（受损）不受影响。定级理由：只涉及说明的精确性；按手册的做法不粘贴全文。 | 证据：`D6d, this text, was not`（指未受损） | 建议：改为「D6d 中函数 metrix_setup 的定义与文件相同」。

MINOR-7 | src/metrix_e1v1b/record.py:53-55 对照 src/metrix_e1v1b/evaluate.py:437-438 | 问题：两个模块中的 TEST_LOAD_RATIO 同名但类型不同：record 中是字符串 "3/2"，evaluate 中是 Fraction(3, 2)；TEST_LOAD_PARTS 也在两处定义。一致性由 tests/test_termination.py:284 保证。定级理由：可读性问题，有误用风险，当前没有错误。 | 证据：`TEST_LOAD_RATIO = "3/2"` 对 `TEST_LOAD_RATIO = Fraction(3, 2)` | 建议：把 record 中的常量改名为 TEST_LOAD_RATIO_TEXT。

MINOR-8 | src/metrix_e1v1b/testgate.py:325, :343 | 问题：`test_load=None` 的默认值，现在会写出一份终止前核对必然拒绝的记录（record.py:78-79 → FAIL）。唯一的调用方 test_data.py:152-153 总会传入这个值，所以目前不可达；但将来若漏传，要到第 13 步才发现，而那时 TEST 已经生成并评测。定级理由：当前不可达。 | 证据：`def st10_record(…, repo_root, test_load=None)` | 建议：去掉默认值，让漏传在测试中就暴露。

MINOR-9 | tests/test_termination.py:261-289；src/metrix_e1v1b/record.py:74-94 | 问题：新测试覆盖了缺字段、null、缺一个部分、over 不是布尔、ratio 错误；没有覆盖「某部分内缺一个键」、负数、batch_size 为布尔。test_load_problems 也不核对 over 与 dev、test、ratio 是否一致（docstring 写明不判断数值，重算由 data-auditor 负责）。定级理由：测试覆盖的缺口，不影响正式结果。 | 证据：`for value, want in ((None, …), (bad_parts, …), (bad_over, …), (dict(LOAD, ratio="1.5"), …))` | 建议：补两组测试参数：缺 "dev"；dev = -1。

### 第 1 轮登记、本轮未修的 MINOR

- 第 1 条（D6 的检查手段）：已由真实 pty 的 D6a、D6c、D6d、D6e 解决。
- 第 2–11 条仍然适用，内容不变（P1 的退出码、tmux 执行两次、第 3.6 节与停点 T、「第 1 步之前停止」的例外清单、df -h 的单位、sudo 与 bash 的前提、make_drill_inputs 的 formal_like、git 子进程的 stdin 与 GIT_TERMINAL_PROMPT、test_data.py:152 的顺序、pipeline.py:2049-2052 重复的分节标题）。其中第 2、3、7 条分别由本轮的 MINOR-1、MINOR-4、MINOR-1 延伸。

结论：PASS