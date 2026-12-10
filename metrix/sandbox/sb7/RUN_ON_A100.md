SANDBOX：不是证据

# SB7 · 在租用的 A100 上执行的命令（RUN_ON_A100.md）

依据：`metrix/sandbox/sb7/OWNER_MESSAGE.md`（Owner 2026-12-10 的 METRIX-E3 SB6 / SB7 准备任务：C2 部分为 SB7 的定义，D 部分为判定；E 部分：同一台机器先跑 SB6 再跑 SB7）；`metrix/CLAUDE.md` 第 11 节 b 款（SANDBOX）与第 12 节；`metrix/sandbox/sb6/RUN_ON_A100.md`（下称“SB6 手册”）。

本文件不是租卡的批准：租用 GPU 由 Owner 决定（`metrix/CLAUDE.md` 第 7 节）。SB7 的结果与判定不参与任何 Gate，不进入任何正式结论。

**前提**：在**同一台机器、同一个 tmux 会话**中，SB6 手册第 1–8 节已做完，SB6 的结果已提交并推送（SB6 手册第 8 节）。本文件不重装环境、不重新下载：变量文件 `~/metrix-vars.sh`、虚拟环境、`$INPUTS` 都沿用 SB6 的。SB6 手册第 7 节的退出码不为 0 时，先报告 Owner，由 Owner 决定是否做 SB7。命令只含 ASCII 字符，不含需要替换的占位符。

## 0. SB7 做什么、读什么、怎样判定、要多久

- **运行所用的提交**：与 SB6 相同（准备任务的报告写明），加上 SB6 的结果提交。`run_sb7.py` 核对：SB6 运行时记录的每个 sb6 / sb4 脚本的 sha256（`sb6_result.json` 的 `code_sha256`）与现在的完全相同，否则拒绝运行（“SB6 ran other code than this run's”）。
- **SB7 做什么**（`run_sb7.py` 的 `UNITS`，顺序固定，时间不够时后面的记为 NOT_RUN）：
  1. `regeneration`：N（新加载，核对 state_sha256）用 SB6 的代码与计划重新生成复习材料到 `$WORK/sb7/sb7_materials.json`；材料文件的 sha256 必须等于 SB6 的（`sb6_result.json` 的 `for_sb7.materials.sha256`）。不等：这个单元记为 MATERIALS_MISMATCH，运行停止，后面的单元 NOT_RUN，判定为 INVALID（除非已有测得的值不满足）。
  2. `DIET-101`：从 N 出发，按 SB6 的配方不做检查地重放 DIET 阶段 1 到 SB6 种子 101 的停止步数（流、复习项、学习率与 SB6 相同；检查不影响训练），然后给两批各打一次分；Acq1、Acq2 与每个事实的得分必须等于 SB6 终点检查记录的值。不等：这个种子记为 REPLAY_MISMATCH 并停止（它的阶段 2 缺失：INVALID，除非已有不满足的项）。然后 DIET 阶段 2：每步 8 句批 2 事实 + 4 句批 1 旧句（E2B F-rep4 的同一个 replay 流）+ 与阶段 1 相同的 6 个复习项；每 6 步粗检，Acq2 ≥ 0.20 之后每 3 步检查批 2，第一次 Acq2 ≥ 0.80 即停，上限 200 步；a₀ = 重放之后的 Acq2（a₀ ≥ 0.80：0 步，终点就是重放的模型）。停止模型（REACHED：s*；COARSE_JUMP：那一步；NEVER：第 200 步，两批各打一次分）做与 SB6 相同的测量：E2B 完整 DEV 评测、D2'（方式 4）、GSM8K 200 题、IFEval 150 条。
  3. `DIET-202`：同上，种子 202。
  SB6 中阶段 1 没有训练完的种子（CUT、NOT_RUN 等）没有停止步数，它在 SB7 的单元记为 NOT_RUN。
- **判定**（OWNER_MESSAGE.md D 部分；写死在 `sb7_analysis.py`；`sb7_result.json` 与 `sb7_summary.md` 的第一行给出判定词）：
  - 学会（每个种子）：阶段 1 为 REACHED（SB6）；阶段 2 终点 Acq2 ≥ 0.75 且 Acq1 ≥ 0.75。
  - 不伤（阶段 1 终点与阶段 2 终点分别判定）：D1-diff ≤ +0.0555、D2' 降幅 ≤ 0.03、GSM8K 降幅 ≤ 0.05、IFEval loose 降幅 ≤ 0.06（降幅 = N 的参照 − 模型的值；N 的参照 = SB4 的 N：D2' 403/700、GSM8K 169/200、IFEval loose 99/150）；每项取 2 个种子的均值判定，且任一种子不超过门槛的 2 倍。
  - 判定词：`DIET_PASS`（全部满足）；`DIET_FAIL`（有一项不满足，列出不满足的项，也列出缺失的项）；`INVALID`（没有不满足的项，但有缺失的项，列出缺失的项）。
  - 后三个门槛由 `sb7_analysis.recompute_thresholds()` 从 `sb4_result.json` 复算（每个模型：半宽 / √2，向上取到 0.01）并写进结果文件；判定用消息给的数值。复算（CPU，本文件写成时）：F 0.02 / 0.04 / 0.07，A 0.03 / 0.04 / 0.06，R-T 0.03 / 0.05 / 0.06；消息 0.03 / 0.05 / 0.06。
- **只读记录**（sha256 为本文件写成时的值；运行时重新计算，写进结果文件的 `records_read`）：

| 记录 | 用途 | sha256 |
|---|---|---|
| `metrix/sandbox/sb6/results/sb6_result.json` | SB6 的材料哈希与计划、每个种子的停止步数与终点得分、阶段 1 的测量值 | SB6 推送之后才有；运行时计算并写进结果文件的 `sb6.sha256`（复核时核对） |
| `metrix/e2b/results/n_dev_record.json` | N 的 DEV 值（D1 / D2 单元 = 损伤的参照；state_sha256 = 加载的核对） | `676ec219d61578d6dc5f05b2fe1addce3a516eab87deb7035f75524b3edee716` |
| `metrix/sandbox/sb4/results/sb4_result.json` | N 的 D2'、GSM8K、IFEval 参照；门槛复算；SB4 F / A / R-T 的对照行 | `f22df19e51c629f3a4839241a1e59491e344d8053f6a5c043385b29d3bd80d79` |
| `metrix/e2b/results/runs/F-rep4-101.json` | 摘要中 E2B F-rep4 的对照行（种子 101） | `5104308ce523d85fe3d72dedc76e27b89ceff9fffd606ad316db239f0318a9dc` |
| `metrix/e2b/results/runs/F-rep4-202.json` | 摘要中 E2B F-rep4 的对照行（种子 202） | `7def2f855278de7b9c1629f68b16c7e79fd9297d8e384110724c31182d26fe8d` |

- **新输入**：没有新增。Dolly 与 SB4 的输入沿用 SB6 下载并核对过的 `$INPUTS`（`run_sb7.py` 开始时再核对一次哈希）。
- **TEST**：同 SB6。每个入口先装上 SB4 的 TEST 守卫，被拒绝的路径写进 `test_guard_refused`（应为空）。
- **显存**：同 SB6 手册第 0 节（推算：阶段 2 的第一段是 12 句事实 + 2 段文本，以 SB3 实测的 R-T / R-TQ 训练步（8 句事实 + 4 段文本）40.6 GB reserved 为上界）。
- **时间**：GPU 时间的限制同 SB6（55 分钟起不开始新单元；任何操作按 × 1.5 规则预计在 60 分钟之后结束则不开始；看门狗 62 分钟）。估算（`metrix/sandbox/sb6/acceptance/estimate_stdout.txt` 的 SB7 一节；各类检查、评测、D2'、GSM8K / IFEval 生成、加载是 SB4 / SB5 的实测，DIET 每步、重放每步、材料生成与转逐步 / s* 是推算）：

| 情形 | 依据（推算） | 各操作之和 | 预计跑不完的 |
|---|---|---|---|
| 预期 EXPECTED | 阶段 1 重放每步 0.99 秒（不检查），阶段 2 每步 1.17 秒；阶段 1 的 s* 同 SB6 预期（90、69）；阶段 2（转逐步, s*）= SB5 R-T-s2-101 / R-T-s2-202 的（30, 58）/（30, 64）放到每 3 步检查的格上：（30, 60）、（30, 66） | 约 35.3 分钟（重新生成 8.6，种子 101 13.4，种子 202 13.4） | 无 |
| 慢 SLOW | 每步 1.37 秒；转逐步与 s* 各 × 1.5 | 约 44.0 分钟 | 无 |
| 最晚 LATEST | 每步 1.61 秒；SB6 两个种子都到 160 步，阶段 2 两个种子都到 200 步不停 | 约 64.2 分钟 | 种子 202 CUT（约 59.8 分钟时它的 GSM8K 生成按 × 1.5 规则不开始；判定 INVALID）。建议（不改动）：GSM8K 200 → 32 题；或材料 300 + 300 → 128 + 128；或阶段 2 上限 200 → 170 步 |

  最晚一行假定 SB6 的两个种子都训练完；在 SB6 的最晚情形下 SB6 种子 202 已是 CUT，那时 SB7 的种子 202 记为 NOT_RUN（SB7 只做重新生成与种子 101，约 37 分钟），判定同为 INVALID。

## 1. 开始前的核对

git 身份与 SB6 手册第 1 节 (1) 相同（同一台机器上已设置；这里再设一次，并打印进核对输出）：

```bash
source ~/metrix-vars.sh && cd "$REPO"
git config user.name "leotree2020"
git config user.email "useki303@gmail.com"
{ date -u; hostname; git config user.name; git config user.email; nvidia-smi --query-gpu=name,memory.used,memory.total,driver_version --format=csv; free -g; df -h / "$WORK"; git branch --show-current; git status --short; git log --oneline -3; git fetch origin metrix-e2 && git rev-parse HEAD origin/metrix-e2; git log --oneline -1 -- metrix/sandbox/sb6/results/sb6_result.json; sha256sum metrix/sandbox/sb6/results/sb6_result.json; $PY -c "import json; r = json.load(open('metrix/sandbox/sb6/results/sb6_result.json', encoding='utf-8')); print('SB6 host', r['host'], 'device', r['device'])"; ls -d "$WORK/sb7" 2>&1; ls -la metrix/sandbox/sb7/results 2>&1; } 2>&1 | tee "$WORK/command_output/sb7_pre.txt"
```

核对：第二行的主机名与 `SB6 host` 一行的相同；第三、四行为 `leotree2020` 与 `useki303@gmail.com`；GPU 名称与 `SB6 host` 一行的 device name 对应；GPU 为 NVIDIA A100 80GB，memory.used 接近 0；分支 `metrix-e2`；`git status --short` 没有输出；`git log --oneline -3` 的第一行是 `metrix: SB6 results on the A100 (SANDBOX, not evidence)`，第二行是准备任务报告中的提交；`rev-parse` 的两行相同；`git log -- ...sb6_result.json` 一行即上面的 SB6 结果提交；`ls: cannot access '/root/metrix-run/work/sb7': No such file or directory`；`metrix/sandbox/sb7/results` 不存在。有一项不符：停下报告 Owner。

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

`run_sb7.py` 依次：装上 TEST 守卫；核对 Owner 消息已入库；读取 E2B 的冻结文件与合同，核对计划（SB6 的计划，加上阶段 2 的检查规则：粗检 6、逐步 3、转逐步 0.20、停止 0.80、上限 200；单元顺序 = 估算的顺序）；确定性设置；设备检查；在 `$WORK/sb7/data` 生成非 TEST 数据并核对哈希；核对输入哈希；读取 SB6 的结果（`metrix/sandbox/sb6/results/sb6_result.json`），以下情形拒绝运行：不存在、是冒烟输出、与 `HEAD` 或 `origin/metrix-e2` 中提交的不同、设备全名与本机不同、SB6 运行的代码与现在的不同、材料计划（来源、生成设置、每步项数、打乱种子）与本次不同；GPU 时钟开始；3 个单元依次进行。每个单元结束后重写一次 `metrix/sandbox/sb7/results/sb7_result.json` 与 `sb7_summary.md`（判定随之更新）；GPU 时钟停止之后，在 CPU 上算区间，再写一次。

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

核对：`git diff --cached --stat` 只列出上面五个路径；`head -1` 打印的两行分别以 `{"label": "SANDBOX：不是证据", "verdict": "` 与 `SANDBOX：不是证据 · 判定：` 开头，判定词相同。结果文件不存在时（第 2 节 `exit=1` 的拒绝或早期停止），从 `git add` 中去掉 `sb7_result.json` 与 `sb7_summary.md` 两项再提交命令输出，然后停下报告 Owner。`git push` 只做普通推送，不 force push，不推送标签，不经 PR；最后两行相同。push 因远端有新提交被拒时：`git pull --no-rebase origin metrix-e2` 之后再 push 一次，仍失败则停下报告 Owner。材料文件 `$WORK/sb7/sb7_materials.json` 不提交。

复核（CPU，只读，不提交；从结果文件重算分析与判定，并核对它读的 SB6 结果的 sha256）：

```bash
source ~/metrix-vars.sh && cd "$REPO" && { date -u; $PY metrix/sandbox/sb7/sb7_analysis.py metrix/sandbox/sb7/results/sb7_result.json; echo "exit=$?"; } 2>&1 | tail -5
```

预期：`first line: ...`、`verdict recomputed: 判定词 (stored: 同一判定词)`、`analysis recomputed from ...: equal to the stored one`、`RESULT: PASS`、`exit=0`。

## 4. 之后

- 报告 Owner：SB7 结果的提交号；判定词（第一行）与 `sb7_summary.md` 的判定表（不满足与缺失的项）、四个模型（阶段 1 / 阶段 2 终点 × 2 个种子）的全部尺子与区间、SB4 F / A / R-T 与 E2B F-rep4 的对照行；复算的三个门槛；`end_reason`、GPU 秒数、设备全名与主机名、CUT / NOT_RUN / MATERIALS_MISMATCH / REPLAY_MISMATCH 的单元；`test_guard_refused`（应为空）。
- 不提交：模型权重、`$WORK` 下的数据目录与材料文件。机器上的文件不删除（删除需 Owner 指令）。是否终止（Terminate）机器由 Owner 决定。
