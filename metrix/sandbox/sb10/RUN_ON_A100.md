SANDBOX：不是证据

# SB10 · 在租用的 A100 上执行的命令（RUN_ON_A100.md）

依据：`metrix/sandbox/sb10/OWNER_MESSAGE.md`（Owner 2026-12-11 的 METRIX-E3 SB9 / SB10 / SB11 准备任务：A 部分为 GROW 配方，C 部分为 SB10 的定义，F 部分第 3 项）；`metrix/CLAUDE.md` 第 11 节 b 款（SANDBOX）与第 12 节；`metrix/sandbox/sb9/RUN_ON_A100.md`（下称“SB9 手册”）。

本文件不是租卡的批准：租用 GPU 由 Owner 决定（`metrix/CLAUDE.md` 第 7 节）。SB10 的结果不参与任何 Gate，不进入任何正式结论。

**在 SB9 手册做完之后、同一台机器上执行**（环境、输入、变量文件 `~/metrix-vars.sh` 与 git 身份都已就绪，不重装、不重新下载）。只在 SB9 选中了配置（SB9 手册第 9.1 节）时执行；SB9 为 NO_CONFIG 时做 SB9 手册第 9.2 节的收尾，本文件与 SB11 手册都不执行；INCOMPLETE 时停下报告 Owner。命令只含 ASCII 字符，不含需要替换的占位符。

## 0. 做什么、要多久

- **SB10 做什么**（`run_sb10.py` 的 `UNITS`：`GROW-s1-101`、`GROW-s1-202`，顺序固定）：读 SB9 的结果 `metrix/sandbox/sb9/results/sb9_result.json`（核对：已提交并推送、与工作区相同；设备全名与本机相同；SB9 运行的 sb9 / sb6 / sb4 代码与本次相同；选择为 SELECTED，配置是 B 部分的四个之一）。对种子 101、202 各做一次：从 N + 全零的表出发，用 SB9 选中的层与学习率做 GROW 阶段 1（E2B F-stage1 的流，每步 8 句批 1 事实）；检查与停止 = E2B 冻结规则：每 6 步粗检，Acq1 ≥ 0.40 之后每步检查，第一次 ≥ 0.80 即停，上限 160 步（a₀ = E2B N 记录的 Acq1）。在停止处（REACHED：s*；COARSE_JUMP：那一步；NEVER：第 160 步，对两批各打一次分）：记录终点检查（Acq1、Acq2、每个事实的得分：SB11 比较）；A6 记录（每层被更新的行数、非零行比例、在 D1 DEV 文本上的触发率）；把表存到仓库之外 `$WORK/sb10/tables/GROW-s1-<种子>-step<三位步数>.pt`（float32，先写临时文件再改名，已存在则拒绝覆盖），再读回算文件的 sha256（两步都是计时操作，60 分钟规则把它们算在内）；然后测量：E2B 完整 DEV 评测、D2'（方式 4 plain，700 条 D2 DEV）、GSM8K 200 题、IFEval 150 条（SB4 的题与做法）；最后核对 N 的 state_sha256 不变。每个种子的表文件（路径、文件 sha256、tables_sha256、字节数、步数、层）与终点检查写进 `sb10_result.json` 的 `for_sb11`。
- **工作目录**：`$WORK/sb10`（= `/root/metrix-run/work/sb10`）。**SB10 结束后不得删除或移动 `$WORK/sb10`**（SB11 按 `for_sb11` 中记录的绝对路径读取 `$WORK/sb10/tables/` 的两个表文件；文件不在时该种子记为 TABLES_MISSING，判定为 INVALID，除非另有项不满足），也不得删除或移动 `$WORK/sb9`。`run_sb10.py` 在 `$WORK/sb10/tables` 中已有文件时拒绝运行，在 `$WORK` 可用磁盘少于 2 × 表字节数 + 1 GB 时拒绝运行（4 层：2 × 8.59 GB + 1 GB = 18.2 GB；1 层：5.3 GB）。
- **显存**（推算，`metrix/sandbox/sb9/acceptance/estimate_stdout.txt` 的 memory 一节）：4 层配置的训练步 40.6 GB；训练中的检查 37.0 GB；完整评测 57.6 GB；D2' 50.6 GB；生成 31.1 GB；都低于显存规则线 68.1 GB。存表时表复制到 CPU（8.59 GB）。
- **时间**（`sb4_limits.Guard`，第一估计 `sb9_estimate.FIRST_ESTIMATE`；55 分钟起不开始新单元，60 分钟规则按同类最大耗时 × 1.5，看门狗 62 分钟）。估算（`metrix/sandbox/sb9/acceptance/estimate_stdout.txt`，4 层配置；逐项标明实测或推算）：加载、N 的 state_sha256、各类检查、完整评测、D2'、GSM8K / IFEval 生成是 SB4 / SB6 / SB7 在 A100 上的实测，注入使打分变慢 × 1.02 / × 1.10、生成变慢 × 1.05 / × 1.15 是推算；GROW 每步时间是推算（以 E2B F-stage1 实测为上界）；存表 = SB6 / E2B 实测的 6.88 GB 存盘时间 × 8.59 / 6.88（推算，SLOW 另加一次 state_sha256 的实测时间），文件哈希同理；转逐步与 s* 是推算（取 E2B F-stage1 的实测）：

| 情形 | 依据 | 各操作之和 | 预计跑不完的 |
|---|---|---|---|
| 预期 EXPECTED | 每步 0.316 秒；种子 101 (30, 65)、202 (30, 67)（E2B F-stage1 实测的转逐步、s*） | 约 29.4 分钟 | 无 |
| 慢 SLOW | 每步 0.977 秒；转逐步与 s* 各 × 1.5 → (48, 98)、(48, 101)；存表 69.4 秒、文件哈希 30.2 秒 | 约 46.0 分钟 | 无 |
| 最晚 LATEST | 每步 0.977 秒；两个种子都到 160 步不停（NEVER） | 约 69.3 分钟 | 种子 202 CUT（约 59.3 分钟时文件哈希按 × 1.5 规则不开始；SB11 记该种子缺失）。建议（不改动）：阶段 1 上限 160 → 124 步时两个种子都能做完。另：NEVER 本身使 E1（学习）不满足，判定为 GROW_FAIL，与 CUT 无关 |

## 1. 开始前的核对

```bash
source ~/metrix-vars.sh && cd "$REPO"
{ date -u; hostname; git branch --show-current; git status --short; git log --oneline -3; git fetch origin metrix-e2 && git rev-parse HEAD origin/metrix-e2; head -1 metrix/sandbox/sb9/results/sb9_result.json; ls -d "$WORK/sb9" "$WORK/sb10" 2>&1; ls -la metrix/sandbox/sb10/results metrix/sandbox/sb11/results 2>&1; df -h "$WORK"; free -g; nvidia-smi --query-gpu=name,memory.used,memory.total --format=csv; } 2>&1 | tee "$WORK/command_output/sb10_pre.txt"
```

核对：分支 `metrix-e2`；`git status --short` 没有输出；`git log` 的第一行是 SB9 结果的提交（SB9 手册第 8 节）；`rev-parse` 的两行相同；`head -1` 是 `{"label": "SANDBOX：不是证据", "selected": "G1",` 至 `"G4",` 之一；`$WORK/sb9` 存在，`ls: cannot access '/root/metrix-run/work/sb10': No such file or directory`；`metrix/sandbox/sb10/results` 与 `sb11/results` 都不存在；`df -h` 的 `$WORK` 一行可用 ≥ 25G；GPU 的 memory.used 接近 0。有一项不符：停下报告 Owner。

## 2. SB10 运行（长命令 `sb10_run`）

```bash
source ~/metrix-vars.sh && cd "$REPO"
cat > "$WORK/command_output/sb10_run.sh" <<'EOF'
set -o pipefail; source ~/metrix-vars.sh && cd "$REPO" || exit 1
{ $PY metrix/sandbox/sb10/run_sb10.py --inputs "$INPUTS" --work "$WORK/sb10"; echo "exit=$?"; date -u; } 2>&1 | tee "$WORK/command_output/sb10_run.txt"
EOF
tmux new-window -n sb10_run "bash $WORK/command_output/sb10_run.sh; echo exit=\$? >> $WORK/command_output/sb10_run.end"
```

`run_sb10.py` 依次：装上 TEST 守卫；核对 Owner 消息已入库；读取 E2B 的冻结文件与合同，核对计划（阶段 1 规则：粗检 6、0.40 后每步、停止 0.80、上限 160）；确定性设置；设备检查；生成非 TEST 数据到 `$WORK/sb10/data` 并核对哈希；读并核对 SB9 的结果与选择；核对表目录与磁盘；读 SB4 的 N 参照；GPU 时钟开始；2 个单元依次进行。每个单元结束后重写一次 `metrix/sandbox/sb10/results/sb10_result.json` 与 `sb10_summary.md`；GPU 时钟停止之后，在 CPU 上算区间，再写一次。

进度：`tmux select-window -t sb10_run`，或 `tail -5 "$WORK/command_output/sb10_run.txt"`。退出码的含义同 SB9 手册第 7 节的表（`sb10_run.end` 预期 `exit=0`；`run_sb10.py` 自己的退出码在 `sb10_run.txt` 倒数第二行）。SB9 的结果被拒绝（未提交、选择不是 SELECTED、设备或代码不同）时，`run_sb10.py` 在 GPU 时钟开始之前以 `REFUSED:` 停止，不写结果文件：停下报告 Owner。`.end` 出现后再继续。不论退出码，只要结果文件存在，就做第 3 节的提交；不重跑。

## 3. 提交与推送（只 `git add` `metrix/sandbox/sb10/results/` 下的明确路径）

```bash
source ~/metrix-vars.sh && cd "$REPO"
mkdir -p metrix/sandbox/sb10/results/command_output
for f in sb10_pre.txt sb10_run.txt sb10_run.end; do { $PY -c "import sys; sys.stdout.buffer.write('SANDBOX：不是证据\n'.encode())"; cat "$WORK/command_output/$f"; } > "metrix/sandbox/sb10/results/command_output/${f%.txt}.txt"; done
ls -la metrix/sandbox/sb10/results metrix/sandbox/sb10/results/command_output "$WORK/sb10/tables"
git add metrix/sandbox/sb10/results/sb10_result.json metrix/sandbox/sb10/results/sb10_summary.md metrix/sandbox/sb10/results/command_output/sb10_pre.txt metrix/sandbox/sb10/results/command_output/sb10_run.txt metrix/sandbox/sb10/results/command_output/sb10_run.end.txt
git diff --cached --stat
git commit -m "metrix: SB10 results on the A100 (SANDBOX, not evidence)"
git push origin metrix-e2
git status --short; git log --oneline -1; git rev-parse HEAD origin/metrix-e2
```

核对：`git diff --cached --stat` 只列出上面五个路径；结果文件不存在时，从 `git add` 中去掉 `sb10_result.json` 与 `sb10_summary.md` 两项再提交命令输出，然后停下报告 Owner。只做普通推送，不 force push，不推送标签，不经 PR；最后两行相同。push 被拒时：

```bash
cd ~/OpenMythos && git pull --no-rebase origin metrix-e2 && git push origin metrix-e2 && git rev-parse HEAD origin/metrix-e2
```

仍失败则停下报告 Owner。SB11 读 SB10 的结果之前核对它已推送，所以必须推送成功之后再做 SB11。表文件 `$WORK/sb10/tables/*.pt` 不提交（仓库之外；sha256 在结果文件中）。

复核（CPU，只读，不提交）：

```bash
source ~/metrix-vars.sh && cd "$REPO" && { date -u; $PY metrix/sandbox/sb10/sb10_analysis.py metrix/sandbox/sb10/results/sb10_result.json; echo "exit=$?"; } 2>&1 | tail -3
```

预期最后两行：`RESULT: PASS`、`exit=0`。

## 4. 之后

- 接着在同一台机器上做 `metrix/sandbox/sb11/RUN_ON_A100.md`（不重装、不重新下载）。SB10 的退出码不为 0 时先报告 Owner，由 Owner 决定是否做 SB11。
- **不得删除或移动 `$WORK/sb9`、`$WORK/sb10`**（含 `$WORK/sb10/tables/` 的两个表文件）。
- 报告 Owner：SB10 结果的提交号、`sb10_summary.md` 的各表（阶段 1、表文件、尺子、A6 记录）、`end_reason`、GPU 秒数、设备全名与主机名、CUT / NOT_RUN 的单元、`test_guard_refused`（应为空）。
