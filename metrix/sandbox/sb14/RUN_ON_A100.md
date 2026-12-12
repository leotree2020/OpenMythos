SANDBOX：不是证据

# SB14 · 在租用的 A100 上执行的命令（RUN_ON_A100.md）

依据：`metrix/sandbox/sb14/OWNER_MESSAGE.md`（Owner 2026-12-13 00:23 JST 批准的 METRIX-E3 SB12 / SB13 / SB14 准备任务：D 部分为 SB14 的定义，E 部分为判定，F 部分第 3 项）与 `metrix/sandbox/sb14/OWNER_MESSAGE_PATCH.md`（修正：只改 SB13 阶段 1 的检查间隔，改后与本文件阶段 2 的每 3 步检查相同；SB14、判定规则与阈值不变）；`metrix/CLAUDE.md` 第 11 节 b 款（SANDBOX）与第 12 节；`metrix/sandbox/sb12/RUN_ON_A100.md`（下称“SB12 手册”）与 `metrix/sandbox/sb13/RUN_ON_A100.md`（下称“SB13 手册”）。

本文件不是租卡的批准：租用 GPU 由 Owner 决定（`metrix/CLAUDE.md` 第 7 节）。SB14 的结果与判定不参与任何 Gate，不进入任何正式结论；判定只用于决定下一步。

**在 SB13 手册做完之后、同一台机器上执行**（环境、输入、变量文件与 git 身份——`git config user.name "leotree2020"`、`git config user.email "useki303@gmail.com"`，SB12 手册第 1 节——都已就绪，不重装、不重新下载；`$WORK/sb12`、`$WORK/sb13` 未被删除或移动）。SB12 为 NO_CONFIG 时不执行本文件，改做 SB12 手册第 9.2 节的收尾（`sb14_analysis.py --no-config`，写出 GROW2_FAIL）。命令只含 ASCII 字符，不含需要替换的占位符。

## 0. 做什么、要多久

- **SB14 做什么**（`run_sb14.py` 的 `UNITS`：`GROW2-101`、`GROW2-202`，顺序固定）：读 SB13 的结果 `metrix/sandbox/sb13/results/sb13_result.json`（核对：已提交并推送、与工作区相同；设备全名与本机相同；SB13 运行的 sb13 / sb12 / sb9 / sb6 / sb4 代码与本次相同；配置是 B 部分的七个之一；本次建出的两个字典的 sha256 等于 SB13 的；N 的 state_sha256 = E2B 的 N 记录）。对每个种子：SB13 的阶段 1 没有训练到停止点 → NOT_RUN；文件不在 → TABLES_MISSING（缺失）；否则加载 N（只加载一次）与选中层的新表（阶段 2 字典：批 1 的键保持原行号，批 2 新增的键的行为零），核对文件的 sha256（计时操作）等于 SB13 的记录，加载（计时操作：文件的字典必须是本次阶段 1 字典、且是阶段 2 字典的前缀；文件的行抄到同样的行号）后 tables_sha256 与 dictionary_sha256 等于 SB13 的记录，再在 SB13 的停止步对两批各打一次分，Acq1、Acq2 与每个事实的得分必须等于 SB13 的终点检查；有一项不等 → TABLES_MISMATCH（缺失）。然后从这些表做 GROW2 阶段 2（每步 8 句批 2 + 4 句批 1，E2B F-rep4 的流；批 1 的行保留并继续可训练；新的按行 Adam，SB13 不存优化器状态；同一学习率、无权重衰减、无预热）：每 6 步粗检，Acq2 ≥ 0.20 之后每 3 步检查批 2，第一次 Acq2 ≥ 0.80 即停，上限 240 步；a₀ = 上面那次打分的 Acq2（≥ 0.80 时 0 步，ZERO_STEPS）。在停止处：A3 记录、E2B 完整 DEV 评测、D2'、GSM8K 200、IFEval 150，再核对 N 的 state_sha256 不变。SB14 不写表文件。
- **判定**（`sb14_analysis.verdict`，E 部分；门槛与 SB7、SB11 相同；每个单元结束后重算，写进 `sb14_result.json` 与 `sb14_summary.md` 的第一行）：GROW2_PASS / GROW2_FAIL / INVALID。学习（每个种子）：SB13 阶段 1 的结果为 REACHED 或 COARSE_JUMP，且阶段 2 终点全量评测 Acq2 ≥ 0.75、Acq1 ≥ 0.75；损伤（阶段 1 终点与阶段 2 终点分别判，相对 SB4 的 N）：D1-diff ≤ +0.0555、D2' 下降 ≤ 0.03、GSM8K 下降 ≤ 0.05、IFEval loose 下降 ≤ 0.06，两种子平均满足且单个种子不超过阈值的 2 倍。全部满足 → GROW2_PASS；任一实测项不满足（或 SB12 为 NO_CONFIG）→ GROW2_FAIL；无不满足项但有缺失 → INVALID。摘要含判定表，四个模型的全部尺子与 SB7 DIET、SB4 F / A / R-T、E2B F-rep4、RAG 的并列表，以及 A3 的记录。
- **工作目录**：`$WORK/sb14`（= `/root/metrix-run/work/sb14`）。**不得删除或移动 `$WORK/sb12`、`$WORK/sb13`、`$WORK/sb14`**。
- **显存**（推算，`metrix/sandbox/sb12/acceptance/estimate_stdout.txt` 的 memory 一节；依据是 SB9、SB4 / SB6 / SB7 在 A100 上实测的 max_memory_reserved，按「全部层」= 28 层算；没有 GROW2 的实测）：训练步 14.4 GB（阶段 1）/ 18.0 GB（阶段 2，12 句）；训练中的扫描与检查 14.2 GB；粗检与两批打分 14.7 GB；完整评测 34.7 GB；D2' 42.8 GB；生成 23.3 GB；A3 记录 27.1 GB；都低于显存规则线 0.80 × 85.1 GB = 68.1 GB。表很小：28 层、阶段 1 字典 1808 行为 0.41 GB，阶段 2 字典 3511 行为 0.81 GB（SB9 的哈希表是每层 2.15 GB）。
- **时间**：GPU 时间由脚本限制（`sb4_limits.Guard`，第一估计 `sb12_estimate.FIRST_ESTIMATE`）：累计 55 分钟起不再开始新的单元；任何操作按同类已测最大耗时 × 1.5（第一次按第一估计）预计会在 60 分钟之后结束则不开始，当前单元记为 CUT，后面的记为 NOT_RUN；看门狗在 62 分钟结束进程。每个单元结束后写一次结果文件。 估算（`metrix/sandbox/sb12/acceptance/estimate_stdout.txt`，逐项标明实测或推算）。**实测**（A100 80GB PCIe）：SB9 的 GROW 每步时间（480 步：均值 0.119 秒，最大 0.603 秒；1 层与 4 层无可测差别）、批 1 240 题的扫描（80 次：1 层 7.77 秒，4 层 7.86 秒）、带注入的完整评测（113.2 秒）、N 的 state_sha256（13.35 秒）、加载（3.5 秒）；SB4 / SB6 / SB7 的粗检、两批打分、D2'、GSM8K、IFEval。**推算**：「全部层」（28 层）没有实测——每多一层，扫描 +0.0291 秒（SB9 的 4 层与 1 层之差 ÷ 3，由记录算出）、每步 +0.001 秒（取值）；SLOW / LATEST 把每层增量加倍，并把每一步都按实测最大的单步 0.603 秒计；没有 SB9 实测的打分类操作 = SB6 / SB7 实测 × 扫描的全部层系数（1.101 / 1.202）；生成 × 1.05 / 1.15；阶段 2 每步 = 阶段 1 × 1.5（12 句）；A3 记录 5 / 15 秒；表文件的存、读、哈希 = 6.88 GB 模型文件的实测按字节数缩放（不足 1 秒按 1 秒）。**假设**（没有 GROW2 的任何运行记录；SB9 的 GROW 从未到 0.80）：到达步数与转细检的步数，见各表「依据」一栏。 下表按「全部层」算：

| 情形 | 依据 | 各操作之和 | 预计跑不完的 |
|---|---|---|---|
| 预期 EXPECTED | 阶段 2 每步 0.219 秒；两个种子都在第 6 步转每 3 步检查、第 120 步停（假设） | 约 29.2 分钟 | 无 |
| 慢 SLOW | 每步 0.986 秒；a₀ ≥ 0.20（一开始就每 3 步检查；N 的 Acq2 约 0.20）、第 180 步停（假设）：60 次检查 | 约 47.0 分钟 | 无 |
| 最晚 LATEST | 每步 0.986 秒；一开始就每 3 步检查，到 240 步不停（NEVER）：80 次检查 | 约 56.5 分钟 | 无（规则回放：两个种子都做完，时钟止于 56.5 分钟；余量 3.5 分钟） |

## 1. 开始前的核对

```bash
source ~/metrix-vars.sh && cd "$REPO"
{ date -u; hostname; git branch --show-current; git status --short; git log --oneline -3; git fetch origin metrix-e2 && git rev-parse HEAD origin/metrix-e2; head -1 metrix/sandbox/sb12/results/sb12_result.json; ls -la "$WORK/sb13/tables"; ls -d "$WORK/sb14" 2>&1; ls -la metrix/sandbox/sb14/results 2>&1; df -h "$WORK"; free -g; nvidia-smi --query-gpu=name,memory.used,memory.total --format=csv; } 2>&1 | tee "$WORK/command_output/sb14_pre.txt"
```

核对：分支 `metrix-e2`；`git status --short` 没有输出；`rev-parse` 的两行相同；`$WORK/sb13/tables` 中有 SB13 存下的文件（`GROW2-s1-101-step…pt`、`GROW2-s1-202-step…pt`；SB13 中被时间规则截断的种子可能没有）；`ls: cannot access '/root/metrix-run/work/sb14': No such file or directory`；`metrix/sandbox/sb14/results` 不存在；GPU 的 memory.used 接近 0。`git log --oneline -3` 只作记录，不设预期。有一项不符：停下报告 Owner。

**运行所用提交的核对（按内容，不按 `git log` 的位置）**：`RUN_COMMIT` 是最后一个改动过 `metrix/sandbox/sb12`、`sb13`、`sb14` 三个目录中「运行批准与结果以外」任何文件的提交（`git rev-list -1 HEAD -- 三个目录`，排除 `metrix/sandbox/sb12/OWNER_RUN_APPROVAL.md`、`metrix/sandbox/sb12/results/`、`metrix/sandbox/sb13/results/`、`metrix/sandbox/sb14/results/`）。预期五项：(1) `run_commit=` 之后的 40 位提交号等于准备任务报告（以及 Owner 运行消息）写明的运行提交；(2) `ancestor=0`（`git merge-base --is-ancestor`：运行提交是 HEAD 的祖先）；(3) `git diff --name-only` 列出的路径（运行提交之后改动过的全部路径；可以一行也没有）只在 `metrix/sandbox/sb12/OWNER_RUN_APPROVAL.md`、`metrix/sandbox/sb12/results/`、`metrix/sandbox/sb13/results/`、`metrix/sandbox/sb14/results/`、`metrix/sandbox/sb8/` 之下；(4) 紧接着的 `grep -v` 不打印任何路径，`other_paths=1`（没有允许范围之外的路径）；(5) `code_changed=0`（三个目录的代码、测试、手册自运行提交以来没有改动）。有一项不符：停下报告 Owner。

```bash
source ~/metrix-vars.sh && cd "$REPO"
RUN_COMMIT=$(git rev-list -1 HEAD -- metrix/sandbox/sb12 metrix/sandbox/sb13 metrix/sandbox/sb14 ':!metrix/sandbox/sb12/OWNER_RUN_APPROVAL.md' ':!metrix/sandbox/sb12/results' ':!metrix/sandbox/sb13/results' ':!metrix/sandbox/sb14/results')
{ date -u; echo "run_commit=$RUN_COMMIT"; git merge-base --is-ancestor "$RUN_COMMIT" HEAD; echo "ancestor=$?"; git diff --name-only "$RUN_COMMIT" HEAD; git diff --name-only "$RUN_COMMIT" HEAD | grep -v -E '^metrix/sandbox/(sb12/OWNER_RUN_APPROVAL\.md$|sb12/results/|sb13/results/|sb14/results/|sb8/)'; echo "other_paths=$?"; git diff --quiet "$RUN_COMMIT" HEAD -- metrix/sandbox/sb12 metrix/sandbox/sb13 metrix/sandbox/sb14 ':!metrix/sandbox/sb12/OWNER_RUN_APPROVAL.md' ':!metrix/sandbox/sb12/results' ':!metrix/sandbox/sb13/results' ':!metrix/sandbox/sb14/results'; echo "code_changed=$?"; } 2>&1 | tee "$WORK/command_output/sb14_git.txt"
```

## 2. SB14 运行（长命令 `sb14_run`）

```bash
source ~/metrix-vars.sh && cd "$REPO"
cat > "$WORK/command_output/sb14_run.sh" <<'EOF'
set -o pipefail; source ~/metrix-vars.sh && cd "$REPO" || exit 1
{ $PY metrix/sandbox/sb14/run_sb14.py --inputs "$INPUTS" --work "$WORK/sb14"; echo "exit=$?"; date -u; } 2>&1 | tee "$WORK/command_output/sb14_run.txt"
EOF
tmux new-window -n sb14_run "bash $WORK/command_output/sb14_run.sh; echo exit=\$? >> $WORK/command_output/sb14_run.end"
```

`run_sb14.py` 依次：装上 TEST 守卫；核对 Owner 消息已入库；读取 E2B 的冻结文件与合同，核对计划（阶段 2 规则：粗检 6、0.20 后每 3 步、停止 0.80、上限 240；每步 8 句批 2 + 4 句批 1）；确定性设置；设备检查；生成非 TEST 数据到 `$WORK/sb14/data` 并核对哈希；建字典；读并核对 SB13 的结果；GPU 时钟开始；2 个单元依次进行。每个单元结束后重写一次 `metrix/sandbox/sb14/results/sb14_result.json` 与 `sb14_summary.md`（含判定）；GPU 时钟停止之后，在 CPU 上算区间，再写一次。

进度：`tmux select-window -t sb14_run`，或 `tail -5 "$WORK/command_output/sb14_run.txt"`。`sb14_run.end` 预期 `exit=0`；`run_sb14.py` 自己的退出码在 `sb14_run.txt` 倒数第二行：

| 值 | 含义 | 结果文件 |
|---|---|---|
| `exit=0` | 全部单元做完，或按时间规则正常结束（`end_reason` 写明；CUT / NOT_RUN 的单元在表中标出） | 已写出 |
| `exit=3` | 显存规则停止（某次操作的 max_memory_reserved > 0.80 × 总显存） | 已写出 |
| `exit=4` | 看门狗结束进程（GPU 时钟 62 分钟仍未停止：卡死） | 只有上一个单元结束时写出的部分 |
| `exit=1` | 其他停止（`end_reason` 与 `traceback` 写明；GPU 时钟开始之前停止时——含 `REFUSED:`——不写结果文件，只有运行输出） | 视停止位置 |

SB13 的结果被拒绝时，`run_sb14.py` 在 GPU 时钟开始之前以 `REFUSED:` 停止，不写结果文件：停下报告 Owner。`.end` 出现后再继续。不论退出码，只要结果文件存在，就做第 3 节的提交；不重跑（判定为 INVALID 时只重做缺失的部分，由 Owner 决定）。

## 3. 提交与推送（只 `git add` `metrix/sandbox/sb14/results/` 下的明确路径）

```bash
source ~/metrix-vars.sh && cd "$REPO"
mkdir -p metrix/sandbox/sb14/results/command_output
for f in sb14_pre.txt sb14_git.txt sb14_run.txt sb14_run.end; do { $PY -c "import sys; sys.stdout.buffer.write('SANDBOX：不是证据\n'.encode())"; cat "$WORK/command_output/$f"; } > "metrix/sandbox/sb14/results/command_output/${f%.txt}.txt"; done
ls -la metrix/sandbox/sb14/results metrix/sandbox/sb14/results/command_output
head -1 metrix/sandbox/sb14/results/sb14_result.json; head -1 metrix/sandbox/sb14/results/sb14_summary.md
git add metrix/sandbox/sb14/results/sb14_result.json metrix/sandbox/sb14/results/sb14_summary.md metrix/sandbox/sb14/results/command_output/sb14_pre.txt metrix/sandbox/sb14/results/command_output/sb14_git.txt metrix/sandbox/sb14/results/command_output/sb14_run.txt metrix/sandbox/sb14/results/command_output/sb14_run.end.txt
git diff --cached --stat
git commit -m "metrix: SB14 results and verdict on the A100 (SANDBOX, not evidence)"
git push origin metrix-e2
git status --short; git log --oneline -1; git rev-parse HEAD origin/metrix-e2
```

核对：两个 `head -1` 分别是 `{"label": "SANDBOX：不是证据", "verdict": "` 加判定词，与 `SANDBOX：不是证据 · 判定：` 加同一判定词；`git diff --cached --stat` 只列出上面六个路径；结果文件不存在时，从 `git add` 中去掉 `sb14_result.json` 与 `sb14_summary.md` 两项再提交命令输出，然后停下报告 Owner。只做普通推送，不 force push，不推送标签，不经 PR；最后两行相同。push 被拒时：

```bash
cd ~/OpenMythos && git pull --no-rebase origin metrix-e2 && git push origin metrix-e2 && git rev-parse HEAD origin/metrix-e2
```

仍失败则停下报告 Owner。

复核（CPU，只读，不提交；重算分析、区间与判定，并核对 SB13 的结果文件与 SB14 读到的相同）：

```bash
source ~/metrix-vars.sh && cd "$REPO" && { date -u; $PY metrix/sandbox/sb14/sb14_analysis.py metrix/sandbox/sb14/results/sb14_result.json; echo "exit=$?"; } 2>&1 | tail -4
```

预期最后两行：`RESULT: PASS`、`exit=0`。

## 4. 之后

- 报告 Owner：SB14 结果的提交号；判定词（结果文件与摘要的第一行）与 `sb14_summary.md` 的判定表、并列尺子表（GROW2 4 个模型与 SB7 DIET、SB4 F / A / R-T、E2B F-rep4、RAG）、A3 的记录（字典、触发率、行范数与残差流范数之比）；`end_reason`、GPU 秒数、设备全名与主机名、CUT / NOT_RUN / TABLES_MISSING / TABLES_MISMATCH 的单元、`test_guard_refused`（应为空）。不对判定词做解释或建议。
- 不提交：模型权重、表文件、`$WORK` 下的数据目录。机器上的文件不删除（删除需 Owner 指令）；`$WORK/sb12`、`$WORK/sb13`、`$WORK/sb14` 保留，不得删除或移动。终止（Terminate）机器由 Owner 决定。
