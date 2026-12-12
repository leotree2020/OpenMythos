SANDBOX：不是证据

# SB13 · 在租用的 A100 上执行的命令（RUN_ON_A100.md）

依据：`metrix/sandbox/sb13/OWNER_MESSAGE.md`（Owner 2026-12-13 00:23 JST 批准的 METRIX-E3 SB12 / SB13 / SB14 准备任务：A 部分为 GROW2 配方，C 部分为 SB13 的定义，F 部分第 3 项）与 `metrix/sandbox/sb13/OWNER_MESSAGE_PATCH.md`（修正第 1 项：阶段 1 在 Acq1 ≥ 0.40 之后由逐步检查改为每 3 步检查一次）；`metrix/CLAUDE.md` 第 11 节 b 款（SANDBOX）与第 12 节；`metrix/sandbox/sb12/RUN_ON_A100.md`（下称“SB12 手册”）。

本文件不是租卡的批准：租用 GPU 由 Owner 决定（`metrix/CLAUDE.md` 第 7 节）。SB13 的结果不参与任何 Gate，不进入任何正式结论。

**在 SB12 手册做完之后、同一台机器上执行**（环境、输入、变量文件 `~/metrix-vars.sh` 与 git 身份——`git config user.name "leotree2020"`、`git config user.email "useki303@gmail.com"`，SB12 手册第 1 节——都已就绪，不重装、不重新下载）。只在 SB12 选中了配置（SB12 手册第 9.1 节）时执行；SB12 为 NO_CONFIG 时做 SB12 手册第 9.2 节的收尾，本文件与 SB14 手册都不执行；INCOMPLETE 时停下报告 Owner。命令只含 ASCII 字符，不含需要替换的占位符。

## 0. 做什么、要多久

- **SB13 做什么**（`run_sb13.py` 的 `UNITS`：`GROW2-s1-101`、`GROW2-s1-202`，顺序固定）：读 SB12 的结果 `metrix/sandbox/sb12/results/sb12_result.json`（核对：已提交并推送、与工作区相同；设备全名与本机相同；SB12 运行的 sb12 / sb9 / sb6 / sb4 代码与本次相同；选择为 SELECTED，配置是 B 部分的七个之一；本次建出的两个字典的 sha256 等于 SB12 的）。对种子 101、202 各做一次：从 N + 全零的表出发，用 SB12 选中的层与学习率、阶段 1 字典做 GROW2 阶段 1（E2B F-stage1 的流，每步 8 句批 1 事实）；检查与停止 = E2B 的规则，其中细检间隔改为 3（`OWNER_MESSAGE_PATCH.md` 第 1 项；`run_sb13.STAGE1_FINE`）：每 6 步粗检；Acq1 ≥ 0.40 之后每 3 步检查一次（从转入细检的那个粗检步起算，只对批 1 打分；检查步之间不检查、不停止，所以最多比逐步检查多训练 2 步）；第一次 Acq1 ≥ 0.80 即停；上限 240 步（a₀ = E2B N 记录的 Acq1）。在停止处（REACHED：s*；COARSE_JUMP：那一步；NEVER：第 240 步，对两批各打一次分）：记录终点检查（Acq1、Acq2、每个事实的得分：SB14 比较）；A3 记录；把表与字典存到仓库之外的同一个文件 `$WORK/sb13/tables/GROW2-s1-<种子>-step<三位步数>.pt`（float32 的表与按行顺序的键；先写临时文件再改名，已存在则拒绝覆盖），再读回算文件的 sha256（两步都是计时操作，60 分钟规则把它们算在内）；然后测量：E2B 完整 DEV 评测、D2'（方式 4 plain，700 条 D2 DEV）、GSM8K 200 题、IFEval 150 条（SB4 的题与做法）；最后核对 N 的 state_sha256 不变。每个种子的文件（路径、文件 sha256、tables_sha256、dictionary_sha256、键数、字节数、步数、层）与终点检查写进 `sb13_result.json` 的 `for_sb14`。
- **工作目录**：`$WORK/sb13`（= `/root/metrix-run/work/sb13`）。**SB13 结束后不得删除或移动 `$WORK/sb13`**（SB14 按 `for_sb14` 中记录的绝对路径读取 `$WORK/sb13/tables/` 的两个文件；文件不在时该种子记为 TABLES_MISSING，判定为 INVALID，除非另有项不满足），也不得删除或移动 `$WORK/sb12`。`run_sb13.py` 在 `$WORK/sb13/tables` 中已有文件时拒绝运行，在 `$WORK` 可用磁盘少于 2 × 表字节数 + 1 GB 时拒绝运行（全部层：2 × 0.41 GB + 1 GB = 1.83 GB）。
- **显存**（推算，`metrix/sandbox/sb12/acceptance/estimate_stdout.txt` 的 memory 一节；依据是 SB9、SB4 / SB6 / SB7 在 A100 上实测的 max_memory_reserved，按「全部层」= 28 层算；没有 GROW2 的实测）：训练步 14.4 GB（阶段 1）/ 18.0 GB（阶段 2，12 句）；训练中的扫描与检查 14.2 GB；粗检与两批打分 14.7 GB；完整评测 34.7 GB；D2' 42.8 GB；生成 23.3 GB；A3 记录 27.1 GB；都低于显存规则线 0.80 × 85.1 GB = 68.1 GB。表很小：28 层、阶段 1 字典 1808 行为 0.41 GB，阶段 2 字典 3511 行为 0.81 GB（SB9 的哈希表是每层 2.15 GB）。
- **时间**：GPU 时间由脚本限制（`sb4_limits.Guard`，第一估计 `sb12_estimate.FIRST_ESTIMATE`）：累计 55 分钟起不再开始新的单元；任何操作按同类已测最大耗时 × 1.5（第一次按第一估计）预计会在 60 分钟之后结束则不开始，当前单元记为 CUT，后面的记为 NOT_RUN；看门狗在 62 分钟结束进程。每个单元结束后写一次结果文件。 估算（`metrix/sandbox/sb12/acceptance/estimate_stdout.txt`，逐项标明实测或推算）。**实测**（A100 80GB PCIe）：SB9 的 GROW 每步时间（480 步：均值 0.119 秒，最大 0.603 秒；1 层与 4 层无可测差别）、批 1 240 题的扫描（80 次：1 层 7.77 秒，4 层 7.86 秒）、带注入的完整评测（113.2 秒）、N 的 state_sha256（13.35 秒）、加载（3.5 秒）；SB4 / SB6 / SB7 的粗检、两批打分、D2'、GSM8K、IFEval。**推算**：「全部层」（28 层）没有实测——每多一层，扫描 +0.0291 秒（SB9 的 4 层与 1 层之差 ÷ 3，由记录算出）、每步 +0.001 秒（取值）；SLOW / LATEST 把每层增量加倍，并把每一步都按实测最大的单步 0.603 秒计；没有 SB9 实测的打分类操作 = SB6 / SB7 实测 × 扫描的全部层系数（1.101 / 1.202）；生成 × 1.05 / 1.15；阶段 2 每步 = 阶段 1 × 1.5（12 句）；A3 记录 5 / 15 秒；表文件的存、读、哈希 = 6.88 GB 模型文件的实测按字节数缩放（不足 1 秒按 1 秒）。**假设**（没有 GROW2 的任何运行记录；SB9 的 GROW 从未到 0.80）：到达步数与转细检的步数，见各表「依据」一栏。 下表按「全部层」（最慢的配置）算：

| 情形 | 依据 | 各操作之和 | 预计跑不完的 |
|---|---|---|---|
| 预期 EXPECTED | 每步 0.146 秒；两个种子都在第 60 步转细检、第 120 步停（假设）：10 次粗检 + 20 次细检 | 约 27.8 分钟 | 无 |
| 慢 SLOW | 每步 0.657 秒；第 60 步转细检、第 180 步停（假设）：10 次粗检 + 40 次细检 | 约 43.3 分钟 | 无 |
| 最晚 LATEST | 每步 0.657 秒；第 48 步转细检（SB9 实测 Acq1 最早到 0.40 的步数），到 240 步不停（NEVER）：8 次粗检 + 64 次细检 | 约 52.3 分钟 | 无（规则回放：两个种子都做完，时钟止于 52.3 分钟；余量 7.7 分钟。NEVER 本身使 E1（学习）不满足，判定为 GROW2_FAIL） |

  细检每次约 8.6–10 秒（批 1 的 240 题；推算）。修正之前（逐步检查）的估算是 39.2 / 69.9 / 94.9 分钟，SLOW 与 LATEST 下种子 202 会被 60 分钟规则截断；改为每 3 步检查之后三种情形两个种子都能做完。另一种更早转细检的情形（a₀ 已 ≥ 0.40：从第 3 步起 80 次细检、没有粗检）按同样的单价手算比 LATEST 每个种子多约 13 秒（约 52.7 分钟，推算，不在估算输出中）。

## 1. 开始前的核对

```bash
source ~/metrix-vars.sh && cd "$REPO"
{ date -u; hostname; git branch --show-current; git status --short; git log --oneline -3; git fetch origin metrix-e2 && git rev-parse HEAD origin/metrix-e2; head -1 metrix/sandbox/sb12/results/sb12_result.json; ls -d "$WORK/sb12" "$WORK/sb13" 2>&1; ls -la metrix/sandbox/sb13/results metrix/sandbox/sb14/results 2>&1; df -h "$WORK"; free -g; nvidia-smi --query-gpu=name,memory.used,memory.total --format=csv; } 2>&1 | tee "$WORK/command_output/sb13_pre.txt"
```

核对：分支 `metrix-e2`；`git status --short` 没有输出；`rev-parse` 的两行相同；`head -1` 是 `{"label": "SANDBOX：不是证据", "selected": "H1",` 至 `"H7",` 之一；`$WORK/sb12` 存在，`ls: cannot access '/root/metrix-run/work/sb13': No such file or directory`；`metrix/sandbox/sb13/results` 与 `sb14/results` 都不存在；`df -h` 的 `$WORK` 一行可用 ≥ 25G；GPU 的 memory.used 接近 0。`git log --oneline -3` 只作记录，不设预期。有一项不符：停下报告 Owner。

**运行所用提交的核对（按内容，不按 `git log` 的位置）**：`RUN_COMMIT` 是最后一个改动过 `metrix/sandbox/sb12`、`sb13`、`sb14` 三个目录中「运行批准与结果以外」任何文件的提交（`git rev-list -1 HEAD -- 三个目录`，排除 `metrix/sandbox/sb12/OWNER_RUN_APPROVAL.md`、`metrix/sandbox/sb12/results/`、`metrix/sandbox/sb13/results/`、`metrix/sandbox/sb14/results/`）。预期五项：(1) `run_commit=` 之后的 40 位提交号等于准备任务报告（以及 Owner 运行消息）写明的运行提交；(2) `ancestor=0`（`git merge-base --is-ancestor`：运行提交是 HEAD 的祖先）；(3) `git diff --name-only` 列出的路径（运行提交之后改动过的全部路径；可以一行也没有）只在 `metrix/sandbox/sb12/OWNER_RUN_APPROVAL.md`、`metrix/sandbox/sb12/results/`、`metrix/sandbox/sb13/results/`、`metrix/sandbox/sb14/results/`、`metrix/sandbox/sb8/` 之下；(4) 紧接着的 `grep -v` 不打印任何路径，`other_paths=1`（没有允许范围之外的路径）；(5) `code_changed=0`（三个目录的代码、测试、手册自运行提交以来没有改动）。有一项不符：停下报告 Owner。

```bash
source ~/metrix-vars.sh && cd "$REPO"
RUN_COMMIT=$(git rev-list -1 HEAD -- metrix/sandbox/sb12 metrix/sandbox/sb13 metrix/sandbox/sb14 ':!metrix/sandbox/sb12/OWNER_RUN_APPROVAL.md' ':!metrix/sandbox/sb12/results' ':!metrix/sandbox/sb13/results' ':!metrix/sandbox/sb14/results')
{ date -u; echo "run_commit=$RUN_COMMIT"; git merge-base --is-ancestor "$RUN_COMMIT" HEAD; echo "ancestor=$?"; git diff --name-only "$RUN_COMMIT" HEAD; git diff --name-only "$RUN_COMMIT" HEAD | grep -v -E '^metrix/sandbox/(sb12/OWNER_RUN_APPROVAL\.md$|sb12/results/|sb13/results/|sb14/results/|sb8/)'; echo "other_paths=$?"; git diff --quiet "$RUN_COMMIT" HEAD -- metrix/sandbox/sb12 metrix/sandbox/sb13 metrix/sandbox/sb14 ':!metrix/sandbox/sb12/OWNER_RUN_APPROVAL.md' ':!metrix/sandbox/sb12/results' ':!metrix/sandbox/sb13/results' ':!metrix/sandbox/sb14/results'; echo "code_changed=$?"; } 2>&1 | tee "$WORK/command_output/sb13_git.txt"
```

## 2. SB13 运行（长命令 `sb13_run`）

```bash
source ~/metrix-vars.sh && cd "$REPO"
cat > "$WORK/command_output/sb13_run.sh" <<'EOF'
set -o pipefail; source ~/metrix-vars.sh && cd "$REPO" || exit 1
{ $PY metrix/sandbox/sb13/run_sb13.py --inputs "$INPUTS" --work "$WORK/sb13"; echo "exit=$?"; date -u; } 2>&1 | tee "$WORK/command_output/sb13_run.txt"
EOF
tmux new-window -n sb13_run "bash $WORK/command_output/sb13_run.sh; echo exit=\$? >> $WORK/command_output/sb13_run.end"
```

`run_sb13.py` 依次：装上 TEST 守卫；核对 Owner 消息已入库；读取 E2B 的冻结文件与合同，核对计划（阶段 1 规则：粗检 6、0.40 后每 3 步、停止 0.80、上限 240；细检间隔与估算、与 SB14 阶段 2 的相同）；确定性设置；设备检查；生成非 TEST 数据到 `$WORK/sb13/data` 并核对哈希；建字典；读并核对 SB12 的结果、选择与字典；核对表目录与磁盘；读 SB4 的 N 参照；GPU 时钟开始；2 个单元依次进行。每个单元结束后重写一次 `metrix/sandbox/sb13/results/sb13_result.json` 与 `sb13_summary.md`；GPU 时钟停止之后，在 CPU 上算区间，再写一次。

进度：`tmux select-window -t sb13_run`，或 `tail -5 "$WORK/command_output/sb13_run.txt"`。`sb13_run.end` 预期 `exit=0`；`run_sb13.py` 自己的退出码在 `sb13_run.txt` 倒数第二行：

| 值 | 含义 | 结果文件 |
|---|---|---|
| `exit=0` | 全部单元做完，或按时间规则正常结束（`end_reason` 写明；CUT / NOT_RUN 的单元在表中标出） | 已写出 |
| `exit=3` | 显存规则停止（某次操作的 max_memory_reserved > 0.80 × 总显存） | 已写出 |
| `exit=4` | 看门狗结束进程（GPU 时钟 62 分钟仍未停止：卡死） | 只有上一个单元结束时写出的部分 |
| `exit=1` | 其他停止（`end_reason` 与 `traceback` 写明；GPU 时钟开始之前停止时——含 `REFUSED:`——不写结果文件，只有运行输出） | 视停止位置 |

SB12 的结果被拒绝（未提交、选择不是 SELECTED、设备、代码或字典不同）时，`run_sb13.py` 在 GPU 时钟开始之前以 `REFUSED:` 停止，不写结果文件：停下报告 Owner。`.end` 出现后再继续。不论退出码，只要结果文件存在，就做第 3 节的提交；不重跑。

## 3. 提交与推送（只 `git add` `metrix/sandbox/sb13/results/` 下的明确路径）

```bash
source ~/metrix-vars.sh && cd "$REPO"
mkdir -p metrix/sandbox/sb13/results/command_output
for f in sb13_pre.txt sb13_git.txt sb13_run.txt sb13_run.end; do { $PY -c "import sys; sys.stdout.buffer.write('SANDBOX：不是证据\n'.encode())"; cat "$WORK/command_output/$f"; } > "metrix/sandbox/sb13/results/command_output/${f%.txt}.txt"; done
ls -la metrix/sandbox/sb13/results metrix/sandbox/sb13/results/command_output "$WORK/sb13/tables"
git add metrix/sandbox/sb13/results/sb13_result.json metrix/sandbox/sb13/results/sb13_summary.md metrix/sandbox/sb13/results/command_output/sb13_pre.txt metrix/sandbox/sb13/results/command_output/sb13_git.txt metrix/sandbox/sb13/results/command_output/sb13_run.txt metrix/sandbox/sb13/results/command_output/sb13_run.end.txt
git diff --cached --stat
git commit -m "metrix: SB13 results on the A100 (SANDBOX, not evidence)"
git push origin metrix-e2
git status --short; git log --oneline -1; git rev-parse HEAD origin/metrix-e2
```

核对：`git diff --cached --stat` 只列出上面六个路径；结果文件不存在时，从 `git add` 中去掉 `sb13_result.json` 与 `sb13_summary.md` 两项再提交命令输出，然后停下报告 Owner。只做普通推送，不 force push，不推送标签，不经 PR；最后两行相同。push 被拒时：

```bash
cd ~/OpenMythos && git pull --no-rebase origin metrix-e2 && git push origin metrix-e2 && git rev-parse HEAD origin/metrix-e2
```

仍失败则停下报告 Owner。SB14 读 SB13 的结果之前核对它已推送，所以必须推送成功之后再做 SB14。文件 `$WORK/sb13/tables/*.pt` 不提交（仓库之外；sha256 在结果文件中）。

复核（CPU，只读，不提交）：

```bash
source ~/metrix-vars.sh && cd "$REPO" && { date -u; $PY metrix/sandbox/sb13/sb13_analysis.py metrix/sandbox/sb13/results/sb13_result.json; echo "exit=$?"; } 2>&1 | tail -3
```

预期最后两行：`RESULT: PASS`、`exit=0`。

## 4. 之后

- 接着在同一台机器上做 `metrix/sandbox/sb14/RUN_ON_A100.md`（不重装、不重新下载）。某个种子为 CUT 或 NOT_RUN 时是否照常做 SB14、SB13 的退出码不为 0 时是否继续，按 Owner 的运行消息；消息未写明则先报告 Owner。
- **不得删除或移动 `$WORK/sb12`、`$WORK/sb13`**（含 `$WORK/sb13/tables/` 的两个文件）。
- 报告 Owner：SB13 结果的提交号、`sb13_summary.md` 的各表（阶段 1、表与字典的文件、字典与触发率、训练后的表、尺子）、`end_reason`、GPU 秒数、设备全名与主机名、CUT / NOT_RUN 的单元、`test_guard_refused`（应为空）。
