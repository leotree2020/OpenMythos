## code-reviewer 审查报告：METRIX-E1-V1B 工作提交 2，第 1 轮

**结论：PASS。** 没有发现 BLOCKER。发现 MAJOR 2 条、MINOR 10 条。

**审查范围**
- 被审 staged tree：318b33187b827baefac7b24d9ab53f69ce578357
- HEAD：55df93651ae02ddb086df848b956891f1d3d3af9
- diff：/home/user/OpenMythos/metrix/e1-v1b/reviews/tree-318b33187b82/review_input_wc2.diff
- 定义：按仓库中的 /home/user/OpenMythos/.claude/agents/code-reviewer.md 执行，其 tools 行为 `Read, Grep, Glob`。
- 依据：只看 diff、代码、协议 /home/user/OpenMythos/metrix/e1-v1b/METRIX_E1V1B_PROTOCOL.md 和 Task Order。作者的注释与自评不作为证据。

**运行环境**
- 只在本会话的 Claude Code 容器中用 Read、Grep、Glob 读文件，没有执行任何命令。
- 凡依据代码推断运行行为的判断，均为『未验证』。
- 引用已提交原始输出（路径:行号）的判断视为已验证。

---

### 发现

每条格式：严重度 | 文件:行号 | 问题（含定级理由） | 证据 | 建议。

**MAJOR**

MAJOR | /home/user/OpenMythos/metrix/e1-v1b/scripts/owner_setup_a100.sh:1-147（粘贴路径）；/home/user/OpenMythos/metrix/e1-v1b/RUNBOOK_A100_V1B.md:78 | 问题：粘贴时，脚本中的非 ASCII 字节被 readline 当成编辑键处理，bash 实际收到的函数体与文件不一致。D6 记为通过，但它没有证明粘贴这一主路径可用。定级理由：不定 BLOCKER，是因为 D6 中受损的只是提示和 heredoc 文字；按代码推出的损坏后果（语法错误使函数未定义而返回 127，或 fail 被改坏后在 set -e 下非 0 退出）都会以「未完成」结束，RUNBOOK:78 的「以 0 退出且最后一行为 完成 才继续」仍能拦住。不确定处：A100 上是否复现取决于两点——locale（非 UTF-8 时 readline 的 convert-meta 为开）和终端是否用 bracketed paste，D6 两者都没有；readline 的 Meta 绑定还包括 kill-word、upcase-word、transpose-words 和 M-C-j（切换到 vi 模式），同一行上的 ASCII 命令也可能被改。以上未验证。 | 证据（已验证）：/home/user/OpenMythos/metrix/e1-v1b/reports/impl/setup_dryrun.txt:393 `(arg: 1) 6) >`（Meta 数字参数）；:394-398 是仓库根目录的补全列表；:399 `[H[J[3J`（清屏）；脚本:130 `然后把本次的运行指令交给 Claude Code（Executor），…` 到了 setup_dryrun.txt:399 变成 `( Claude Code（Executor），…`，前半句丢失；:434-435 记为 `exit=0`、`# D6: exit=0`。 | 建议：任选其一——以 `curl -fsSL <raw URL> -o owner_setup_a100.sh && bash owner_setup_a100.sh` 为主路径（脚本:83 无凭据克隆，说明仓库可匿名读取）；或把粘贴正文改为纯 ASCII（中文用 printf 八进制转义）；或在 RUNBOOK 中先要求 `export LANG=C.UTF-8`。之后在真实 pty（script(1)）下重录 D6：分别开、关 bracketed paste，分别用 LANG=C 和 C.UTF-8，并用 `declare -f metrix_setup` 与文件比对。

MAJOR | /home/user/OpenMythos/metrix/e1-v1b/reports/impl/wc2_submission_note.txt:5-16；/home/user/OpenMythos/metrix/e1-v1b/SUBMISSION_NOTE.md:16,19 | 问题：SUBMISSION_NOTE 的重生成记录在 write-tree 094a5aab（生成前）和 99984a04（生成后）上，两者都不是被审树 318b3318。记录本身不能证明表中 RUNBOOK_A100_V1B.md（09a5eb02…）和 scripts/owner_setup_a100.sh（4d8f2ffe…）的 sha256 与被审树中的文件一致。不确定处：本审查不能计算哈希，所以无法确认是否真的不一致；若一致，本条撤销。按「不确定即列 MAJOR」处理；若确认不一致，实际影响仅限记录，不涉及正式结果。 | 证据：`$ git write-tree` 输出 `094a5aabcb7bf229dbc7d892efdbe360709613bb`、`99984a044a940dc733f99b157c814d044b9ab4f4`。 | 建议：在被审树上复算这两个文件的 sha256，或附 `git diff --name-only 99984a04 318b3318`，证明两树之间这两个文件没有变化（数据核对可由 data-auditor 做）。

**MINOR**

MINOR | /home/user/OpenMythos/metrix/e1-v1b/reports/impl/setup_dryrun.txt:260-261, :434-435 | 问题：D6 的 harness 不能代表真实粘贴。它用 `bash --norc -i < paste.txt`，没有 tty，也没有 bracketed paste；只检查退出码和 shell 是否还开着，不核对定义出来的函数。输出里已出现 readline 异常，却仍判为通过。只影响证据质量。 | 证据：:261 `bash -c bash\ --norc\ -i\ \<\ \"\$1\"`；:393-399。 | 建议：同上一条 MAJOR 的重录方法；在记录中写明当前的 D6 不代表真实终端粘贴。

MINOR | /home/user/OpenMythos/metrix/e1-v1b/RUNBOOK_A100_V1B.md:434 对照 owner_setup_a100.sh:37,41,43,48,80-85,107-112 | 问题：P1 规定任何非 0 退出都「停止、退租」，而脚本对退出码 4、5、10 只写「报告 Owner」。另外，第 4 步之后的失败不能靠重跑恢复：例如第 6 步下载暂时失败（退出码 5）后重新粘贴，会在 :80-81 以 4 退出；Owner 若按 P1 执行，会放弃一台可用的机器。定级理由：试跑前退租不丢数据，只损失租金。 | 证据：RUNBOOK:434 `非 0 退出 → 停止、退租`；脚本:80-81 `if [ -e "$DEST" ]; then fail "${DEST} 已存在：…" 4`。 | 建议：P1 改为「退出码 2、3 → 退租；其余 → 报告 Owner」；或在 DEST 已是本分支的干净非浅克隆时跳过第 4 步。

MINOR | /home/user/OpenMythos/metrix/e1-v1b/RUNBOOK_A100_V1B.md:83；owner_setup_a100.sh:126 | 问题：`tmux new -s metrix` 执行了两次。脚本末尾的指引已经让 Owner 在 tmux 中启动 claude；§3.0 代码块开头又执行一次，而 :80 说这段由「Owner 或 Executor 在 Claude Code 启动之后」运行。在 tmux 内会报嵌套错误或 duplicate session；若 Executor 在 Bash 工具中执行，会失败或挂起。只是报错，不改变状态。 | 证据：RUNBOOK:83 `tmux new -s metrix`；脚本:126 同一行。 | 建议：删去 RUNBOOK:83，或注明「仅在尚未进入 tmux 时执行」。

MINOR | /home/user/OpenMythos/metrix/e1-v1b/RUNBOOK_A100_V1B.md:174, :435，对照 :366, :387 和协议 METRIX_E1V1B_PROTOCOL.md:324-325 | 问题：有两处不一致。（1）§3.6 把所有 `gpu-trial: BLOCKED` 都归为停点 T，并写「不得在同一台机器上重做（代码拒绝）」。但试跑开始前的拒绝（代码未提交、批准缺失、ST8 等）也打印同一行，因为 run_gpu_trial_command 会捕获 ApprovalRefused 等 ProtocolStop；按 R4（:387）这类情况只需报告输出，本机之后仍可试跑。（2）停点 T（:435）处理「第 1 步机器核对拒绝」时只给出「换机器重做 / 同一台机器上不得重做」，而 :366 和协议:325 允许在当前机器上重做第 T 步（须有 gpu_trial_redo 批准）。定级理由：照 :174、:435 操作会让 Owner 放弃可用的机器，但不会执行违反协议的动作。 | 证据：:174 `**停点 T**…**不得在同一台机器上重做试跑**(代码拒绝)`；:387 `另适用于 gpu-trial 在试跑开始之前的拒绝…不写任何记录`；:435 `同一台机器上不得重做`；:366 `在本机重做试跑须 gpu_trial_redo 批准`。 | 建议：§3.6 以是否写出 `gpu_trial/trial_record.json` 区分 ST20 和试跑前的拒绝；停点 T 按 :366 分两种情况写。

MINOR | /home/user/OpenMythos/metrix/e1-v1b/RUNBOOK_A100_V1B.md:322 | 问题：「formal 在第 1 步开始之前停止」的例外清单只列了「代码未提交、连续性检查、批准缺失、ST8」，漏了机器核对和「无通过的试跑记录」。这两种情况同样只写 `<work>`：pipeline.py:815 先调用 require_trial_machine 再调用 step_start；:1831 以 `not r.step1_started` 判断是否只写 `<work>`。:203 和 :366 已覆盖这两种情况，所以只是文字不全。 | 证据：:322 `例外:formal 在第 1 步开始之前停止(代码未提交、连续性检查、批准缺失、ST8)时`。 | 建议：补上「机器核对（第 5.4 节）」。

MINOR | owner_setup_a100.sh:68-75；RUNBOOK_A100_V1B.md:38 | 问题：`df -h /` 用二进制单位（G = GiB），而门槛按 10^9 字节计，300 GB ≈ 279.4 GiB。可用空间恰为 300 GB 的机器，df -h 显示约 280G，Owner 目测时容易误判。判定本身正确：sed 取出 13.0 或 12.4，`${cuda%%.*}` 取主版本与 13 比较；`avail_kb*1024` 与 `300*10^9` 的整数比较正确。 | 证据（已验证）：setup_dryrun.txt:61（D2，CUDA 12.4 → 退出 2）、:85（D3，约 54 GB → 退出 3）。 | 建议：改用 `df -H /`，或在通过行同时打印 GB 和 GiB。

MINOR | owner_setup_a100.sh:19, :38-43 | 问题：脚本有两条未写明的前提。（1）`"${sudo_cmd[@]}"` 为空数组时，在 `set -u` 下需要 bash 4.4 或更新版本。（2）非 root 运行时，sudo 从 /dev/tty 读密码，`</dev/null` 挡不住，粘贴的剩余行（:135-147）可能被当作密码读走。登录 shell 不是 bash 时的粘贴行为也未测试。定级理由：租用的镜像通常是 root 加 bash。未验证。 | 证据：`sudo_cmd=()`；`[ "$(id -u)" -eq 0 ] || sudo_cmd=(sudo)`。 | 建议：在 RUNBOOK §3.0 写明「root、bash」；或非 root 时直接以 10 退出，并提示改用 `bash owner_setup_a100.sh`。

MINOR | /home/user/OpenMythos/metrix/e1-v1b/reports/impl/drills/make_drill_inputs.py:53-69 对照 /home/user/OpenMythos/metrix/e1-v1b/src/metrix_e1v1b/pipeline.py:1557-1584 | 问题：formal_like 手抄了 run_formal 的停止处理，没有直接调用它。逐项对照后，相同之处：status 和 `dict(stop_dict(e), step=r.current_step)` 的取法、`final_record(r, "steps1-9", …)`；smoke 下 clock_opened 为 False，所以 close_clock 是空操作（pipeline.py:418-421）；ST21、ST22 不在 SMOKE_RECORDED_STOPS 中（pipeline.py:87），在 smoke 下也会传出（:1431, :1446）。因此 normal、declined、st21 三种情况写出的记录在形态上与 formal 一致（读代码判断，未验证）。不同之处：未执行 start_checks 和 formal_approvals，r.approvals 为空；GPU 试跑在同一进程内执行，r.written 中多出试跑记录；没有 crash 分支。以后 run_formal 改动时，演练输入不会随之更新。 | 证据：:59 `P.run_gpu_trial(r)`；:62-68；pipeline.py:1564 `r.approvals = formal_approvals(r)`、:1580 `r.close_clock()`。 | 建议：把 run_formal 中 try/except/final_record 这部分抽成共用函数，供两处调用；或在 make_drill_inputs.txt 中列出上述差异。

MINOR | /home/user/OpenMythos/metrix/e1-v1b/src/metrix_e1v1b/record.py:102；approvals.py:169；testgate.py:96 | 问题：git 子进程继承 stdin，且未设 GIT_TERMINAL_PROMPT=0。凭据缓存（脚本:120，604800 秒）过期或被清除后，fetch 或 push 会在 tty 上提示输入并阻塞 formal。这是段与段之间唯一可能停下等人的地方（见 Q4）。定级理由：7 天缓存长于计划时长。未验证。 | 证据：`subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, check=False)`。 | 建议：传入 `env={**os.environ, "GIT_TERMINAL_PROMPT": "0"}` 和 `stdin=subprocess.DEVNULL`，让它立即失败并以 BLOCKED 停下。

MINOR | /home/user/OpenMythos/metrix/e1-v1b/src/metrix_e1v1b/test_data.py:147-153 | 问题：在「写出 TEST 文件」（:147-149）和「写 ST10 记录」（:153）之间，新加了 test_load_values（:152，计算 TEST 负载值）。这拉长了 RUNBOOK:370 所说的「写出之后、ST10 记录之前崩溃 → TEST 视为已生成，禁止重跑」的窗口。闸门本身没有放宽。这段代码在工作提交 1 中已有，并非本次新增。 | 证据：`load = test_load_values(fz, tok, a.data, {"test_qa.jsonl": test_qa, "general_test.jsonl": d1, "d2_test.jsonl": d2})`。该函数只用内存中的 TEST 行和数据目录中的非 TEST 文件（:108-118）。 | 建议：把 :152 移到 :147 之前。

MINOR | /home/user/OpenMythos/metrix/e1-v1b/src/metrix_e1v1b/pipeline.py:2049-2052 | 问题：「smoke」分节标题重复，属残留文字。 | 证据：同一分节注释出现两次。 | 建议：删去其中一处。

---

### 已核对、未发现问题

- **RUNBOOK §7 的时间数值**：与协议 §12（:401-414）一致。
- **ST11 界限**：10.5 小时 = 0.875 × 12（RUNBOOK:332）。
- **磁盘门槛**：≥300 GB（RUNBOOK:20, :38；脚本 MIN_FREE_GB=300）符合 Task Order。它比协议:459 的「建议 ≥250 GB」更严，是租用条件，不改变 ST18。
- **CUDA ≥13.0 的解析和比较**：正确（D2 已验证）。
- **脚本退出行为**：粘贴到交互 shell 时，脚本:145 在交互模式下不调用 exit，所以 Owner 的终端不会被关闭（D6:431-432 已验证）。`set -euo pipefail` 只作用于子 shell；`|| fail` 和 `|| true` 的写法下没有意外退出。
- **敏感信息**：脚本不含也不索取 token、邮箱或密钥；末尾打印的 git 身份和凭据命令（:114-131）与 Task Order 一致。
- **其他文件**：branch_rules.txt 和 impl_wc1_push.txt 未发现问题。impl_wc1_push.txt 的 HEAD 与 FETCH_HEAD 都是 55df9365；它对 a8de7a43 的 diff 中，metrix/e1-v1b 以外的输出为空。

---

### 四个问题的回答

**(1) 学习量检查前后，参数、优化器状态和随机流是否逐位不变？现有测试是否足够？**

结论：在训练循环层面不变（读代码判断，未在 GPU 上验证）；CPU 测试足以覆盖逻辑，但不覆盖 GPU。

- 所有事件（check、s_t、forced、end）都经过 /home/user/OpenMythos/metrix/e1-v1b/src/metrix_e1v1b/train.py:611-635 的 event()，它做三件事：
  - 事件前后比对 RNG 状态（CPU，以及在 CUDA 上时的 CUDA；:614, :460-464, :623-625），不同即 ImplementationFail。
  - 事件前后比对每个可训练参数和优化器状态张量的 id 与 _version（:616, :482-490, :626-628）。
  - 在 model.eval() 和 torch.no_grad() 下运行（:617-620）。
- release_gradients（:471-480）只把 grad 置 None。下一步 :663 的 `opt.zero_grad(set_to_none=True)` 本来也会置 None，所以不影响训练。
- 步序计划在训练前算好（:601），学习率只由步数决定（:641），检查只能截断训练（:701-702 `break`）。
- 局限一：_version 看不到经 `.data` 的原地写入。但 src 中没有这类写入：Grep 只匹配到 requires_grad_ 和 load_state_dict，都在训练循环之外。
- 局限二：GPU 上的保证只是运行时守卫，即「检测到变化就失败」，不保证 GPU 核逐位一致（GPU 核本身的非确定性与检查无关）。
- tests/test_train.py:258-310 的 test_checks_do_not_change_training 覆盖 F、L、A 三个方法和两个阶段（粗检 15，细检 18、21、24）。它真实调用 acquisition_check，在 s_t 保存 checkpoint 并做完整 DEV 评测，然后与不带事件的同一次运行比对：state_dict、优化器张量、CPU RNG，以及每步的 loss、grad_norm、rows 都要求 torch.equal；:310 还确认训练确实改变了模型。
- 不足：只在 CPU 上运行，没有覆盖 CUDA RNG、empty_cache 和 bf16 GPU 核。GPU 上依靠上面的运行时守卫。

**(2) 各停止条件是否只读 a_q，不读任何 damage 值？**

结论：是。

- 方法提前结束：pipeline.py:1220 调用 `ISO.ends_method(e["iso_checks"], …)`，进入 /home/user/OpenMythos/metrix/e1-v1b/src/metrix_e1v1b/iso.py:186-190 的 seed_status(checks)，输入是检查得到的 (step, a_q) 序列。
- ST21：pipeline.py:1431 的输入是 status_080（:1240-1241）。它经 method_points（:1231-1237）只用 iso_checks、NOT_RUN 和 L 的 EXCLUDED；stops.py:258-264 只比较状态字符串。
- ST22：pipeline.py:1446 和 stops.py:267-272，同上。
- 两阶段检查的停止：train.py:688-702 的 `sched.record(s, rec["a_q"])` 和 `sched.stopped`，并要求 a_q 是 Fraction（:691-693）。
- L 的选择：iso.py:200-206，同样只用 seed_status。
- damage 值只出现在 s_t 事件的完整 DEV 评测记录中，不进入上述任何函数的参数。读代码判断，未运行。

**(3) TEST 路径相对 v1（metrix/e1-v1/src/metrix_e1v1/ @ a8de7a43）有没有放宽？**

结论：没有放宽，有几处更严格（读代码对比，未运行）。

- 授权：testgate._records（v1b :245-264）在 v1 的基础上新增两种拒绝：记录中出现 ST21 或 ST22 提前结束时拒绝，方法列表为空时也拒绝。
- test_models（v1b testgate :447-481）新增两项：与记录中的哈希交叉核对，以及拒绝重复。
- 以下各项的顺序与 v1 pipeline.py:1132-1497 一致，见 pipeline.test_evaluate（v1b :1720-1802）和 run_test_evaluate（:1999-2046）：
  - pending 解释检查；
  - Gate 0、Gate D 和选择冻结的检查；
  - 各批准；
  - ST10 计数比对；
  - V1-I35 预检（TEST 最大批 ≤ 1.5 × DEV）；
  - 在 CPU 上逐个重算每个 TEST checkpoint 的 state_sha256，之后才写标记；
  - 只评测一次；
  - 标记与结果之间不做 git 操作。
- 唯一的新风险是上面 test_data.py:152 那条 MINOR：窗口变长，但不属于放宽。

**(4) formal（第 1–7 段）在段与段之间是否在任何地方等待人工输入？**

结论：程序本身不等待。

- end_segment（pipeline.py:331-339）提交后立即返回；segments_1_to_7（:1410-1454）按顺序调用各段。
- src 中没有 `input(`、`sys.stdin` 或 `getpass`。唯一的 sleep 在 testgate.py:210，是 commit_paths 推送重试的退避，有次数上限，不等人。
- 唯一可能的阻塞来自外部：git 子进程在凭据失效时可能在 tty 上提示输入（见 record.py:102 那条 MINOR）。

结论：PASS