SANDBOX：不是证据

# SB11 · 在租用的 A100 上执行的命令（RUN_ON_A100.md）

依据：`metrix/sandbox/sb11/OWNER_MESSAGE.md`（Owner 2026-12-11 的 METRIX-E3 SB9 / SB10 / SB11 准备任务：D 部分为 SB11 的定义，E 部分为判定，F 部分第 3 项）；`metrix/CLAUDE.md` 第 11 节 b 款（SANDBOX）与第 12 节；`metrix/sandbox/sb9/RUN_ON_A100.md`（下称“SB9 手册”）与 `metrix/sandbox/sb10/RUN_ON_A100.md`（下称“SB10 手册”）。

本文件不是租卡的批准：租用 GPU 由 Owner 决定（`metrix/CLAUDE.md` 第 7 节）。SB11 的结果与判定不参与任何 Gate，不进入任何正式结论；判定只决定下一步（E 部分第 4 项）。

**在 SB10 手册做完之后、同一台机器上执行**（环境、输入、变量文件与 git 身份都已就绪，不重装、不重新下载；`$WORK/sb9`、`$WORK/sb10` 未被删除或移动）。SB9 为 NO_CONFIG 时不执行本文件，改做 SB9 手册第 9.2 节的收尾（`sb11_analysis.py --no-config`，写出 GROW_FAIL）。命令只含 ASCII 字符，不含需要替换的占位符。

## 0. 做什么、要多久

- **SB11 做什么**（`run_sb11.py` 的 `UNITS`：`GROW-101`、`GROW-202`，顺序固定）：读 SB10 的结果 `metrix/sandbox/sb10/results/sb10_result.json`（核对：已提交并推送、与工作区相同；设备全名与本机相同；SB10 运行的 sb10 / sb9 / sb6 / sb4 代码与本次相同；N 的 state_sha256 = E2B 的 N 记录）。对每个种子：SB10 的阶段 1 没有训练到停止点 → NOT_RUN；表文件不在 → TABLES_MISSING（缺失）；否则加载 N（只加载一次）与 SB9 选中层的新表，核对表文件的 sha256（计时操作）等于 SB10 的记录，加载（计时操作）后 tables_sha256 等于 SB10 的记录，再在 SB10 的停止步对两批各打一次分，Acq1、Acq2 与每个事实的得分必须等于 SB10 的终点检查；三项有一项不等 → TABLES_MISMATCH（缺失）。然后从这些表做 GROW 阶段 2（每步 8 句批 2 + 4 句批 1，E2B F-rep4 的流；新的按行 Adam，SB10 不存优化器状态；同一学习率、无权重衰减、无预热）：每 6 步粗检，Acq2 ≥ 0.20 之后每 3 步检查批 2，第一次 Acq2 ≥ 0.80 即停，上限 200 步；a₀ = 上面那次打分的 Acq2（≥ 0.80 时 0 步，ZERO_STEPS）。在停止处：A6 记录、E2B 完整 DEV 评测、D2'、GSM8K 200、IFEval 150，再核对 N 的 state_sha256 不变。SB11 不写表文件。
- **判定**（`sb11_analysis.verdict`，E 部分；每个单元结束后重算，写进 `sb11_result.json` 与 `sb11_summary.md` 的第一行）：GROW_PASS / GROW_FAIL / INVALID。学习（每个种子）：SB10 阶段 1 的结果为 REACHED 或 COARSE_JUMP，且阶段 2 终点全量评测 Acq2 ≥ 0.75、Acq1 ≥ 0.75；损伤（阶段 1 终点与阶段 2 终点分别判，相对 SB4 的 N）：D1-diff ≤ +0.0555、D2' 下降 ≤ 0.03、GSM8K 下降 ≤ 0.05、IFEval loose 下降 ≤ 0.06，两种子平均满足且单个种子不超过阈值的 2 倍。
- **工作目录**：`$WORK/sb11`（= `/root/metrix-run/work/sb11`）。**不得删除或移动 `$WORK/sb9`、`$WORK/sb10`、`$WORK/sb11`**。
- **显存**（推算，`metrix/sandbox/sb9/acceptance/estimate_stdout.txt`）：4 层配置阶段 2 的训练步 44.6 GB（12 句）；训练中的检查 37.0 GB；完整评测 57.6 GB；D2' 50.6 GB；生成 31.1 GB；都低于 68.1 GB。读表时整个文件先进 CPU（8.59 GB）。
- **时间**（同 SB10 的时间规则）。估算（同上文件；逐项标明实测或推算）：阶段 2 每步 = E2B F-rep4 阶段 2 实测（8 句）× 1.5（12 句，推算）；读表 = E2B 实测的 6.88 GB 重载时间 × 8.59 / 6.88（推算；SLOW 另加一次 state_sha256 的实测时间）；转逐步与 s* 取 E2B F-rep4 阶段 2 的实测（推算）：

| 情形 | 依据 | 各操作之和 | 预计跑不完的 |
|---|---|---|---|
| 预期 EXPECTED | 每步 0.456 秒；种子 101 (36, 66)、202 (36, 63) | 约 24.4 分钟 | 无 |
| 慢 SLOW | 每步 1.466 秒；转逐步与 s* 各 × 1.5 → (54, 99)、(54, 96)；读表 71.5 秒、文件哈希 30.2 秒 | 约 38.8 分钟 | 无 |
| 最晚 LATEST | 每步 1.466 秒；两个种子都到 200 步不停（NEVER） | 约 54.1 分钟 | 无 |

## 1. 开始前的核对

```bash
source ~/metrix-vars.sh && cd "$REPO"
{ date -u; hostname; git branch --show-current; git status --short; git log --oneline -3; git fetch origin metrix-e2 && git rev-parse HEAD origin/metrix-e2; head -1 metrix/sandbox/sb9/results/sb9_result.json; ls -la "$WORK/sb10/tables"; ls -d "$WORK/sb11" 2>&1; ls -la metrix/sandbox/sb11/results 2>&1; df -h "$WORK"; free -g; nvidia-smi --query-gpu=name,memory.used,memory.total --format=csv; } 2>&1 | tee "$WORK/command_output/sb11_pre.txt"
```

核对：分支 `metrix-e2`；`git status --short` 没有输出；`git log` 的第一行是 SB10 结果的提交（SB10 手册第 3 节）；`rev-parse` 的两行相同；`$WORK/sb10/tables` 中有 SB10 存下的表文件（`GROW-s1-101-step…pt`、`GROW-s1-202-step…pt`；SB10 中被时间规则截断的种子可能没有）；`ls: cannot access '/root/metrix-run/work/sb11': No such file or directory`；`metrix/sandbox/sb11/results` 不存在；`free -g` 的 total ≥ 64；GPU 的 memory.used 接近 0。有一项不符：停下报告 Owner。

## 2. SB11 运行（长命令 `sb11_run`）

```bash
source ~/metrix-vars.sh && cd "$REPO"
cat > "$WORK/command_output/sb11_run.sh" <<'EOF'
set -o pipefail; source ~/metrix-vars.sh && cd "$REPO" || exit 1
{ $PY metrix/sandbox/sb11/run_sb11.py --inputs "$INPUTS" --work "$WORK/sb11"; echo "exit=$?"; date -u; } 2>&1 | tee "$WORK/command_output/sb11_run.txt"
EOF
tmux new-window -n sb11_run "bash $WORK/command_output/sb11_run.sh; echo exit=\$? >> $WORK/command_output/sb11_run.end"
```

`run_sb11.py` 依次：装上 TEST 守卫；核对 Owner 消息已入库；读取 E2B 的冻结文件与合同，核对计划（阶段 2 规则：粗检 6、0.20 后每 3 步、停止 0.80、上限 200；每步 8 句批 2 + 4 句批 1）；确定性设置；设备检查；生成非 TEST 数据到 `$WORK/sb11/data` 并核对哈希；读并核对 SB10 的结果；GPU 时钟开始；2 个单元依次进行。每个单元结束后重写一次 `metrix/sandbox/sb11/results/sb11_result.json` 与 `sb11_summary.md`（含判定）；GPU 时钟停止之后，在 CPU 上算区间，再写一次。

进度：`tmux select-window -t sb11_run`，或 `tail -5 "$WORK/command_output/sb11_run.txt"`。退出码的含义同 SB9 手册第 7 节的表。SB10 的结果被拒绝时，`run_sb11.py` 在 GPU 时钟开始之前以 `REFUSED:` 停止，不写结果文件：停下报告 Owner。`.end` 出现后再继续。不论退出码，只要结果文件存在，就做第 3 节的提交；不重跑（判定为 INVALID 时只重做缺失的部分，由 Owner 决定：E 部分第 4 项）。

## 3. 提交与推送（只 `git add` `metrix/sandbox/sb11/results/` 下的明确路径）

```bash
source ~/metrix-vars.sh && cd "$REPO"
mkdir -p metrix/sandbox/sb11/results/command_output
for f in sb11_pre.txt sb11_run.txt sb11_run.end; do { $PY -c "import sys; sys.stdout.buffer.write('SANDBOX：不是证据\n'.encode())"; cat "$WORK/command_output/$f"; } > "metrix/sandbox/sb11/results/command_output/${f%.txt}.txt"; done
ls -la metrix/sandbox/sb11/results metrix/sandbox/sb11/results/command_output
head -1 metrix/sandbox/sb11/results/sb11_result.json; head -1 metrix/sandbox/sb11/results/sb11_summary.md
git add metrix/sandbox/sb11/results/sb11_result.json metrix/sandbox/sb11/results/sb11_summary.md metrix/sandbox/sb11/results/command_output/sb11_pre.txt metrix/sandbox/sb11/results/command_output/sb11_run.txt metrix/sandbox/sb11/results/command_output/sb11_run.end.txt
git diff --cached --stat
git commit -m "metrix: SB11 results and verdict on the A100 (SANDBOX, not evidence)"
git push origin metrix-e2
git status --short; git log --oneline -1; git rev-parse HEAD origin/metrix-e2
```

核对：两个 `head -1` 分别是 `{"label": "SANDBOX：不是证据", "verdict": "` 加判定词，与 `SANDBOX：不是证据 · 判定：` 加同一判定词；`git diff --cached --stat` 只列出上面五个路径；结果文件不存在时，从 `git add` 中去掉 `sb11_result.json` 与 `sb11_summary.md` 两项再提交命令输出，然后停下报告 Owner。只做普通推送，不 force push，不推送标签，不经 PR；最后两行相同。push 被拒时：

```bash
cd ~/OpenMythos && git pull --no-rebase origin metrix-e2 && git push origin metrix-e2 && git rev-parse HEAD origin/metrix-e2
```

仍失败则停下报告 Owner。

复核（CPU，只读，不提交；重算分析、区间与判定，并核对 SB10 的结果文件与 SB11 读到的相同）：

```bash
source ~/metrix-vars.sh && cd "$REPO" && { date -u; $PY metrix/sandbox/sb11/sb11_analysis.py metrix/sandbox/sb11/results/sb11_result.json; echo "exit=$?"; } 2>&1 | tail -4
```

预期最后两行：`RESULT: PASS`、`exit=0`。

## 4. 之后

- 报告 Owner：SB11 结果的提交号；判定词（结果文件与摘要的第一行）与 `sb11_summary.md` 的判定表、并列尺子表（GROW 4 个模型与 SB7 DIET、SB4 F / A / R-T、E2B F-rep4、RAG）、触发率与被更新的行数；`end_reason`、GPU 秒数、设备全名与主机名、CUT / NOT_RUN / TABLES_MISSING / TABLES_MISMATCH 的单元、`test_guard_refused`（应为空）。
- 判定的后果（E 部分第 4 项）：GROW_PASS → Review Gate 下达正式协议 Task Order（对照 RAG 与 F-rep4）；GROW_FAIL → 这种形式关闭，下一步是隐状态寻址记忆层的探索；INVALID → 只补做缺失的部分。
- 不提交：模型权重、表文件、`$WORK` 下的数据目录。机器上的文件不删除（删除需 Owner 指令）；`$WORK/sb9`、`$WORK/sb10`、`$WORK/sb11` 保留。终止（Terminate）机器由 Owner 决定。
