SANDBOX：不是证据

# SB7 · 在租用的 A100 上执行的命令（RUN_ON_A100.md）

依据：`metrix/sandbox/sb7/OWNER_MESSAGE.md`（Owner 2026-12-10 的 METRIX-E3 SB6 / SB7 准备任务：C2 部分为 SB7 的定义，D 部分为判定；E 部分：同一台机器先跑 SB6 再跑 SB7）；`metrix/sandbox/sb7/OWNER_MESSAGE_PATCH.md`（同日的修正：第 1 项判定 D2 的阶段 1 条件为 REACHED 或 COARSE_JUMP，第 2 项先读 SB6 的材料文件，第 3 项直接加载 SB6 保存的阶段 1 权重，第 4 项本文件同步）；`metrix/CLAUDE.md` 第 11 节 b 款（SANDBOX）与第 12 节；`metrix/sandbox/sb6/RUN_ON_A100.md`（下称“SB6 手册”）。

本文件不是租卡的批准：租用 GPU 由 Owner 决定（`metrix/CLAUDE.md` 第 7 节）。SB7 的结果与判定不参与任何 Gate，不进入任何正式结论。

**前提**：在**同一台机器、同一个 tmux 会话**中，SB6 手册第 1–8 节已做完，SB6 的结果已提交并推送（SB6 手册第 8 节）。**SB6 的工作目录 `$WORK/sb6` 在 SB6 结束后不得删除或移动**：SB7 按 `sb6_result.json` 的 `for_sb7` 中记录的绝对路径读取其中的材料文件 `sb6_materials.json` 与 `stage1/` 下的两个阶段 1 权重文件。本文件不重装环境、不重新下载：变量文件 `~/metrix-vars.sh`、虚拟环境、`$INPUTS` 都沿用 SB6 的。SB6 手册第 7 节的退出码不为 0 时，先报告 Owner，由 Owner 决定是否做 SB7。命令只含 ASCII 字符，不含需要替换的占位符。

## 0. SB7 做什么、读什么、怎样判定、要多久

- **运行所用的提交**：与 SB6 相同（准备任务的报告写明），加上 SB6 的结果提交。`run_sb7.py` 核对：SB6 运行时记录的每个 sb6 / sb4 脚本的 sha256（`sb6_result.json` 的 `code_sha256`）与现在的完全相同，否则拒绝运行（“SB6 ran other code than this run's”）。
- **SB7 做什么**（`run_sb7.py` 的 `UNITS`，顺序固定，时间不够时后面的记为 NOT_RUN）：
  1. `materials`（修正第 2 项）：SB6 的材料文件（`for_sb7.materials.file`，即 `$WORK/sb6/sb6_materials.json`）存在时，读取它（计时操作）并核对 sha256 等于 SB6 的记录（`for_sb7.materials.sha256`），来源记为 `SB6's file`；文件不存在时才由 N（新加载，核对 state_sha256）用 SB6 的代码与计划重新生成到 `$WORK/sb7/sb7_materials.json` 并核对，来源记为 `regenerated`。来源写在结果文件这个单元的 `source`。sha256 不等（两种来源都一样）：这个单元记为 MATERIALS_MISMATCH，运行停止，后面的单元 NOT_RUN，判定为 INVALID（除非已有测得的值不满足）。
  2. `DIET-101`：种子 101 在 SB6 停止步数处的阶段 1 模型（修正第 3 项）。SB6 的权重文件（`for_sb7.seeds.101.checkpoint.path`）存在时：先算文件 sha256（计时操作），等于 SB6 的记录后加载（E2B 的 `train.reload_checkpoint`：新建 N 的结构，严格载入 state dict；计时操作），核对加载后的 state_sha256 等于 SB6 的记录；任一不等：这个种子记为 CHECKPOINT_MISMATCH 并停止（它的阶段 2 缺失：INVALID，除非已有不满足的项）。来源记为 `checkpoint`。权重文件不存在时才从 N 出发、不做检查地重放 DIET 阶段 1 到这一步（流、复习项、学习率与 SB6 相同；检查不影响训练），来源记为 `replay`。然后给两批各打一次分；Acq1、Acq2 与每个事实的得分必须等于 SB6 终点检查记录的值；不等：CHECKPOINT_MISMATCH（加载的）/ REPLAY_MISMATCH（重放的），这个种子停止。然后 DIET 阶段 2（新的优化器与自己的预热，不依赖阶段 1 的优化器状态）：每步 8 句批 2 事实 + 4 句批 1 旧句（E2B F-rep4 的同一个 replay 流）+ 与阶段 1 相同的 6 个复习项；每 6 步粗检，Acq2 ≥ 0.20 之后每 3 步检查批 2，第一次 Acq2 ≥ 0.80 即停，上限 200 步；a₀ = 那次打分的 Acq2（a₀ ≥ 0.80：0 步，终点就是阶段 1 模型）。停止模型（REACHED：s*；COARSE_JUMP：那一步；NEVER：第 200 步，两批各打一次分）做与 SB6 相同的测量：E2B 完整 DEV 评测、D2'（方式 4）、GSM8K 200 题、IFEval 150 条。SB7 不写权重文件。
  3. `DIET-202`：同上，种子 202。
  SB6 中阶段 1 没有训练完的种子（CUT、NOT_RUN 等）没有停止步数，它在 SB7 的单元记为 NOT_RUN。
- **判定**（OWNER_MESSAGE.md D 部分；写死在 `sb7_analysis.py`；`sb7_result.json` 与 `sb7_summary.md` 的第一行给出判定词）：
  - 学会（每个种子）：阶段 1 的结果为 REACHED 或 COARSE_JUMP（SB6；修正第 1 项；NEVER 不满足）；阶段 2 终点 Acq2 ≥ 0.75 且 Acq1 ≥ 0.75。
  - 不伤（阶段 1 终点与阶段 2 终点分别判定）：D1-diff ≤ +0.0555、D2' 降幅 ≤ 0.03、GSM8K 降幅 ≤ 0.05、IFEval loose 降幅 ≤ 0.06（降幅 = N 的参照 − 模型的值；N 的参照 = SB4 的 N：D2' 403/700、GSM8K 169/200、IFEval loose 99/150）；每项取 2 个种子的均值判定，且任一种子不超过门槛的 2 倍。
  - 判定词：`DIET_PASS`（全部满足）；`DIET_FAIL`（有一项不满足，列出不满足的项，也列出缺失的项）；`INVALID`（没有不满足的项，但有缺失的项，列出缺失的项）。
  - 后三个门槛由 `sb7_analysis.recompute_thresholds()` 从 `sb4_result.json` 复算（每个模型：半宽 / √2，向上取到 0.01）并写进结果文件；判定用消息给的数值。复算（CPU，本文件写成时）：F 0.02 / 0.04 / 0.07，A 0.03 / 0.04 / 0.06，R-T 0.03 / 0.05 / 0.06；消息 0.03 / 0.05 / 0.06。
- **只读记录**（sha256 为本文件写成时的值；运行时重新计算，写进结果文件的 `records_read`）：

| 记录 | 用途 | sha256 |
|---|---|---|
| `metrix/sandbox/sb6/results/sb6_result.json` | SB6 的材料文件路径、哈希与计划，每个种子的停止步数、终点得分与权重文件（路径、文件 sha256、state_sha256、字节数），阶段 1 的测量值 | SB6 推送之后才有；运行时计算并写进结果文件的 `sb6.sha256`（复核时核对） |
| `metrix/e2b/results/n_dev_record.json` | N 的 DEV 值（D1 / D2 单元 = 损伤的参照；state_sha256 = 加载的核对） | `676ec219d61578d6dc5f05b2fe1addce3a516eab87deb7035f75524b3edee716` |
| `metrix/sandbox/sb4/results/sb4_result.json` | N 的 D2'、GSM8K、IFEval 参照；门槛复算；SB4 F / A / R-T 的对照行 | `f22df19e51c629f3a4839241a1e59491e344d8053f6a5c043385b29d3bd80d79` |
| `metrix/e2b/results/runs/F-rep4-101.json` | 摘要中 E2B F-rep4 的对照行（种子 101） | `5104308ce523d85fe3d72dedc76e27b89ceff9fffd606ad316db239f0318a9dc` |
| `metrix/e2b/results/runs/F-rep4-202.json` | 摘要中 E2B F-rep4 的对照行（种子 202） | `7def2f855278de7b9c1629f68b16c7e79fd9297d8e384110724c31182d26fe8d` |

- **SB6 工作目录中的文件**（仓库之外，只读）：`$WORK/sb6/sb6_materials.json` 与 `$WORK/sb6/stage1/DIET-s1-101-step<三位步数>.pt`、`DIET-s1-202-step<三位步数>.pt`（各约 6.88 GB）；哈希核对见上面第 1、2 项。
- **新输入**：没有新增。Dolly 与 SB4 的输入沿用 SB6 下载并核对过的 `$INPUTS`（`run_sb7.py` 开始时再核对一次哈希）。
- **TEST**：同 SB6。每个入口先装上 SB4 的 TEST 守卫，被拒绝的路径写进 `test_guard_refused`（应为空）。
- **显存**：同 SB6 手册第 0 节（推算：阶段 2 的第一段是 12 句事实 + 2 段文本，以 SB3 实测的 R-T / R-TQ 训练步（8 句事实 + 4 段文本）40.6 GB reserved 为上界）。
- **时间**：GPU 时间的限制同 SB6（55 分钟起不开始新单元；任何操作按 × 1.5 规则预计在 60 分钟之后结束则不开始；看门狗 62 分钟）。估算（`metrix/sandbox/sb6/acceptance/estimate_stdout.txt` 的 SB7 两节；各类检查、评测、D2'、GSM8K / IFEval 生成、加载是 SB4 / SB5 的实测，权重文件的加载是 E2B 的实测（`metrix/e2b/results/runs/` 下 9 个重载过的 DEV 运行记录的 `timing.reload`，均值 19.9 秒，含新建 N、载入与 state_sha256）；文件 sha256 是推算（同样 6.88 GB 过一遍 sha256，按 SB5 实测的 `verify_n` 37.1 秒；SLOW / LATEST 另加从磁盘再读一遍，按 E2B 重载最慢的 20.6 秒：57.6 秒），SLOW / LATEST 的加载 = E2B 最大 20.6 秒 + SB5 的 `verify_n` 37.1 秒 = 57.6 秒（推算的上界）；读材料文件是推算（≤ 10 MB 的读取、sha256 与解析：1–2 秒）；DIET 每步、重放每步、材料生成与转逐步 / s* 是推算）。

  有 SB6 的文件（预期的做法：读材料文件，两个种子都加载权重，不重放、不生成）：

| 情形 | 依据（推算） | 各操作之和 | 预计跑不完的 |
|---|---|---|---|
| 预期 EXPECTED | 阶段 2 每步 1.17 秒；阶段 2（转逐步, s*）= SB5 R-T-s2-101 / R-T-s2-202 的（30, 58）/（30, 64）放到每 3 步检查的格上：（30, 60）、（30, 66）；每个种子文件 sha256 37.1 秒 + 加载 19.9 秒 + 打分 15.8 秒 | 约 25.9 分钟（材料 0.0，种子 101 12.8，种子 202 13.1） | 无 |
| 慢 SLOW | 每步 1.37 秒；转逐步与 s* 各 × 1.5；文件 sha256 57.6 秒 + 加载 57.6 秒 | 约 33.0 分钟（材料 0.0，种子 101 16.2，种子 202 16.8） | 无 |
| 最晚 LATEST | 每步 1.61 秒；阶段 2 两个种子都到 200 步不停；文件与加载同 SLOW | 约 50.1 分钟（材料 0.0，种子 101 25.0，种子 202 25.0） | 无 |

  没有 SB6 的文件（重新生成材料、两个种子都重放阶段 1；修正之前的做法）：

| 情形 | 依据（推算） | 各操作之和 | 预计跑不完的 |
|---|---|---|---|
| 预期 EXPECTED | 阶段 1 重放每步 0.99 秒（不检查），阶段 1 的 s* 同 SB6 预期（90、69）；阶段 2 同上 | 约 35.3 分钟（重新生成 8.6，种子 101 13.4，种子 202 13.4） | 无 |
| 慢 SLOW | 每步 1.37 秒；转逐步与 s* 各 × 1.5 | 约 44.0 分钟 | 无 |
| 最晚 LATEST | 每步 1.61 秒；SB6 两个种子都到 160 步，阶段 2 两个种子都到 200 步不停 | 约 64.2 分钟 | 种子 202 CUT（约 59.8 分钟时它的 GSM8K 生成按 × 1.5 规则不开始；判定 INVALID）。建议（不改动）：GSM8K 200 → 32 题；或材料 300 + 300 → 128 + 128；或阶段 2 上限 200 → 170 步 |

  最晚一行假定 SB6 的两个种子都训练完；在 SB6 的最晚情形下 SB6 种子 202 已是 CUT（训练未完成，没有权重文件），那时 SB7 的种子 202 记为 NOT_RUN，判定同为 INVALID。

## 1. 开始前的核对

git 身份与 SB6 手册第 1 节 (1) 相同（同一台机器上已设置；这里再设一次，并打印进核对输出）：

```bash
source ~/metrix-vars.sh && cd "$REPO"
git config user.name "leotree2020"
git config user.email "useki303@gmail.com"
{ date -u; hostname; git config user.name; git config user.email; nvidia-smi --query-gpu=name,memory.used,memory.total,driver_version --format=csv; free -g; df -h / "$WORK"; git branch --show-current; git status --short; git log --oneline -3; git fetch origin metrix-e2 && git rev-parse HEAD origin/metrix-e2; git log --oneline -1 -- metrix/sandbox/sb6/results/sb6_result.json; sha256sum metrix/sandbox/sb6/results/sb6_result.json; $PY -c "import json; r = json.load(open('metrix/sandbox/sb6/results/sb6_result.json', encoding='utf-8')); print('SB6 host', r['host'], 'device', r['device'])"; $PY -c "import json, os; f = json.load(open('metrix/sandbox/sb6/results/sb6_result.json', encoding='utf-8'))['for_sb7']; m = f['materials']['file']; print('materials', m, os.path.isfile(m)); print('\n'.join('stage-1 model %s %s %s' % (s, (v.get('checkpoint') or {}).get('path'), os.path.isfile((v.get('checkpoint') or {}).get('path') or '')) for s, v in sorted(f['seeds'].items())))"; ls -la "$WORK/sb6" "$WORK/sb6/stage1"; ls -d "$WORK/sb7" 2>&1; ls -la metrix/sandbox/sb7/results 2>&1; } 2>&1 | tee "$WORK/command_output/sb7_pre.txt"
```

核对：第二行的主机名与 `SB6 host` 一行的相同；第三、四行为 `leotree2020` 与 `useki303@gmail.com`；GPU 名称与 `SB6 host` 一行的 device name 对应；GPU 为 NVIDIA A100 80GB，memory.used 接近 0；分支 `metrix-e2`；`git status --short` 没有输出；`git log --oneline -3` 的第一行是 `metrix: SB6 results on the A100 (SANDBOX, not evidence)`，第二行是准备任务报告中的提交；`rev-parse` 的两行相同；`git log -- ...sb6_result.json` 一行即上面的 SB6 结果提交；`materials /root/metrix-run/work/sb6/sb6_materials.json True`；SB6 训练完的每个种子一行 `stage-1 model 101 /root/metrix-run/work/sb6/stage1/DIET-s1-101-step` 加三位步数 `.pt True`（种子 202 同样；SB6 中没有训练完或没有存盘的种子为 `None False`，它在 SB7 中记为 NOT_RUN 或改为重放）；`ls: cannot access '/root/metrix-run/work/sb7': No such file or directory`；`metrix/sandbox/sb7/results` 不存在。有一项不符（特别是路径存在却为 `False`：SB6 的工作目录被删除或移动）：停下报告 Owner（文件不在时 SB7 会按规则重新生成材料、重放阶段 1，时间见第 0 节“没有 SB6 的文件”一表；是否照常运行由 Owner 决定）。

## 2. SB7 运行（长命令 `sb7_run`）

在 tmux 的单独窗口中运行，写结束标记：

```bash
source ~/metrix-vars.sh && cd "$REPO"
cat > "$WORK/command_output/sb7_run.sh" <<'EOF'
set -o pipefail; source ~/metrix-vars.sh && cd "$REPO" || exit 1
{ $PY metrix/sandbox/sb7/run_sb7.py --inputs "$INPUTS" --work "$WORK/sb7"; echo "exit=$?"; date -u; } 2>&1 | tee "$WORK/command_output/sb7_run.txt"
EOF
tmux new-window -n sb7_run "bash $WORK/command_output/sb7_run.sh; echo exit=\$? >> $WORK/command_output/sb7_run.end"
```

`run_sb7.py` 依次：装上 TEST 守卫；核对 Owner 消息已入库；读取 E2B 的冻结文件与合同，核对计划（SB6 的计划，加上阶段 2 的检查规则：粗检 6、逐步 3、转逐步 0.20、停止 0.80、上限 200；单元顺序 = 估算的顺序）；确定性设置；设备检查；在 `$WORK/sb7/data` 生成非 TEST 数据并核对哈希；核对输入哈希；读取 SB6 的结果（`metrix/sandbox/sb6/results/sb6_result.json`），以下情形拒绝运行：不存在、是冒烟输出、与 `HEAD` 或 `origin/metrix-e2` 中提交的不同、设备全名与本机不同、SB6 运行的代码与现在的不同、材料计划（来源、生成设置、每步项数、打乱种子）与本次不同；GPU 时钟开始；3 个单元依次进行（读 SB6 的材料文件；每个种子核对并加载 SB6 的权重文件，打分比较，再做阶段 2）。每个单元结束后重写一次 `metrix/sandbox/sb7/results/sb7_result.json` 与 `sb7_summary.md`（判定随之更新）；GPU 时钟停止之后，在 CPU 上算区间，再写一次。

进度：`tmux select-window -t sb7_run`，或 `tail -5 "$WORK/command_output/sb7_run.txt"`。

`sb7_run.end` 的预期为 `exit=0`；`run_sb7.py` 自己的退出码是 `sb7_run.txt` 倒数第二行的 `exit=`：

| 值 | 含义 | 结果文件 |
|---|---|---|
| `exit=0` | 3 个单元做完，或按时间规则正常结束，或材料不一致按规则停止（`end_reason` 写明） | 已写出（第一行为判定词） |
| `exit=3` | 显存规则停止 | 已写出 |
| `exit=4` | 看门狗结束进程（62 分钟仍未停止） | 只有上一个单元结束时写出的部分 |
| `exit=1` | 其他停止（`REFUSED: ...` 为开始前的拒绝，不写结果文件；其余 `end_reason` 与 `traceback` 写明） | 视停止位置 |

`.end` 出现后再继续。不论退出码，只要结果文件存在，就做第 3 节的提交；不重跑（是否重跑由 Owner 决定）。

## 3. 提交与推送（只 `git add` `metrix/sandbox/sb7/results/` 下的明确路径）

```bash
source ~/metrix-vars.sh && cd "$REPO"
mkdir -p metrix/sandbox/sb7/results/command_output
for f in sb7_pre.txt sb7_run.txt sb7_run.end; do { $PY -c "import sys; sys.stdout.buffer.write('SANDBOX：不是证据\n'.encode())"; cat "$WORK/command_output/$f"; } > "metrix/sandbox/sb7/results/command_output/${f%.txt}.txt"; done
ls -la metrix/sandbox/sb7/results metrix/sandbox/sb7/results/command_output
head -1 metrix/sandbox/sb7/results/sb7_result.json metrix/sandbox/sb7/results/sb7_summary.md
git add metrix/sandbox/sb7/results/sb7_result.json metrix/sandbox/sb7/results/sb7_summary.md metrix/sandbox/sb7/results/command_output/sb7_pre.txt metrix/sandbox/sb7/results/command_output/sb7_run.txt metrix/sandbox/sb7/results/command_output/sb7_run.end.txt
git diff --cached --stat
git commit -m "metrix: SB7 results on the A100 (SANDBOX, not evidence)"
git push origin metrix-e2
git status --short; git log --oneline -1; git rev-parse HEAD origin/metrix-e2
```

核对：`git diff --cached --stat` 只列出上面五个路径；`head -1` 打印的两行分别以 `{"label": "SANDBOX：不是证据", "verdict": "` 与 `SANDBOX：不是证据 · 判定：` 开头，判定词相同。结果文件不存在时（第 2 节 `exit=1` 的拒绝或早期停止），从 `git add` 中去掉 `sb7_result.json` 与 `sb7_summary.md` 两项再提交命令输出，然后停下报告 Owner。`git push` 只做普通推送，不 force push，不推送标签，不经 PR；最后两行相同。push 因远端有新提交被拒时：`git pull --no-rebase origin metrix-e2` 之后再 push 一次，仍失败则停下报告 Owner。材料文件 `$WORK/sb7/sb7_materials.json`（只在 SB6 的材料文件不在、重新生成时才有）不提交。

复核（CPU，只读，不提交；从结果文件重算分析与判定，并核对它读的 SB6 结果的 sha256）：

```bash
source ~/metrix-vars.sh && cd "$REPO" && { date -u; $PY metrix/sandbox/sb7/sb7_analysis.py metrix/sandbox/sb7/results/sb7_result.json; echo "exit=$?"; } 2>&1 | tail -5
```

预期：`first line: ...`、`verdict recomputed: 判定词 (stored: 同一判定词)`、`analysis recomputed from ...: equal to the stored one`、`RESULT: PASS`、`exit=0`。

## 4. 之后

- 报告 Owner：SB7 结果的提交号；判定词（第一行）与 `sb7_summary.md` 的判定表（不满足与缺失的项）、四个模型（阶段 1 / 阶段 2 终点 × 2 个种子）的全部尺子与区间、SB4 F / A / R-T 与 E2B F-rep4 的对照行；复算的三个门槛；`end_reason`、GPU 秒数、设备全名与主机名、CUT / NOT_RUN / MATERIALS_MISMATCH / CHECKPOINT_MISMATCH / REPLAY_MISMATCH 的单元；材料与两个阶段 1 模型的来源（结果文件的 `units[0].source` 与 `units[1..2].stage1.source`）；`test_guard_refused`（应为空）。
- 不提交：模型权重（含 SB6 的阶段 1 权重文件）、`$WORK` 下的数据目录与材料文件。机器上的文件不删除（删除需 Owner 指令）。是否终止（Terminate）机器由 Owner 决定。
