SANDBOX：不是证据

# SB17 · 在租用的 A100 上执行的命令（RUN_ON_A100.md）

依据：`metrix/sandbox/sb17/OWNER_MESSAGE.md`（Owner 2026-12-13 13:35 JST 决定、发出即批准的 METRIX-E3 SB16 / SB17 准备任务：A 部分第 2 项为 CONS，C 部分为 SB17 的定义，D 部分为判定规则；E 部分第 3 项：同一台机器先 SB16 后 SB17）；`metrix/CLAUDE.md` 第 11 节 b 款（SANDBOX）与第 12 节；`metrix/sandbox/sb16/RUN_ON_A100.md`（下称“SB16 手册”）。

本文件不是租卡的批准：租用 GPU 由 Owner 决定（`metrix/CLAUDE.md` 第 7 节）。SB17 的结果与判定不参与任何 Gate，不进入任何正式结论。

**前提**：在**同一台机器、同一个 tmux 会话**中，SB16 手册第 1–8 节已做完，SB16 的结果已提交并推送（SB16 手册第 8 节）。**两次运行之间不得删除或移动工作目录** `$WORK/sb16`（= `/root/metrix-run/work/sb16`），SB17 之后同样不得删除或移动 `$WORK/sb17`；`$INPUTS`、`$VENV` 与变量文件 `~/metrix-vars.sh` 沿用 SB16 的（本文件不重装环境、不重新下载）。SB16 手册第 7 节的退出码不为 0 时，先报告 Owner，由 Owner 决定是否做 SB17。命令只含 ASCII 字符，不含需要替换的占位符。

## 0. SB17 做什么、读什么、怎样判定、要多久

- **Owner 消息**：`metrix/sandbox/sb17/OWNER_MESSAGE.md`（与 SB16 的相同）已提交并推送（提交 f869304；准备任务开始时分支的最新提交为 5e80689）；`run_sb17.py` 开始时核对它与 `HEAD`、`origin/metrix-e2` 中的完全相同。
- **运行所用的提交**：与 SB16 相同，`618c4fd8c5ac3037f158a4475749a8fb244d9e80`；核对的命令与四项预期值同 SB16 手册第 6 节（下面第 1 节再做一次）。`run_sb17.py` 核对：SB16 运行时记录的每个 sb16 / sb6 / sb4 / sb3 脚本与 `metrix_e2b` 源文件的 sha256（`sb16_result.json` 的 `code_sha256`）与现在的完全相同，否则拒绝运行（“SB16 ran other code than this run's”）。
- **SB17 做什么**（`run_sb17.py` 的 `UNITS`，顺序固定，时间不够时后面的记为 NOT_RUN）：
  1. `CONS-101`：N（新加载，核对 state_sha256 = E2B 的 N 记录）只训练一次，配置 = E2B 冻结的 F（同 SB16；一个新的优化器、一次预热）。**流**：每步 12 句 = 6 句批 1 + 6 句批 2（先批 1 后批 2）。两批各自的顺序是 E2B 该种子自己的流（批 1：用途 `e2:stage1:order:<k>`，即 DIRECT 阶段 1 每步取 8 句的那条流；批 2：用途 `e2:stage2:order:<k>`，即 DIRECT 阶段 2 每步取 4 句的那条流），这里每步各取 6 句：每 20 步是 120 句的一个排列，每一轮换一个排列（第 k 轮的排列 = `rng_rule(种子, 用途中 <k> = k)` 打乱 0..119），第 s 步取位置 6(s−1) 至 6s−1。**检查**：每次检查都对两批各打一次分（E2B 的粗检）；每 6 步检查一次；第一次 min(Acq1, Acq2) ≥ 0.40 之后从那一步起每 3 步检查一次（不再回到每 6 步）；第一次 Acq1 ≥ 0.80 且 Acq2 ≥ 0.80 即停（在每 3 步的检查上为 REACHED，在每 6 步的检查上为 COARSE_JUMP）；上限 300 步，到 300 步仍未停为 NEVER，终点取第 300 步（300 步一定是检查步，那次检查即终点的打分）。a₀ = min(N 的 Acq1, N 的 Acq2) = min(11/48, 61/240) = 11/48 < 0.40（E2B 的 N DEV 记录），所以从每 6 步的检查开始。实现：`sb16_train.cons_schedule`（E2B 的 `CheckSchedule` 读 min(Acq1, Acq2)，每步检查的间隔换成 3）与 `sb16_train.train_f`（E2B `train_stage` 的 F 步，逐条照录；CPU 上逐步核对过）。停止处做四把尺子：E2B 完整 DEV 评测（Acq1、Acq2、D1-diff）、D2'（方式 4）、GSM8K 200、IFEval 150（与 SB16 相同的条目与代码）。
  2. `CONS-202`：同上，种子 202。
- **读 SB16 的结果**（`metrix/sandbox/sb16/results/sb16_result.json`，只读），以下情形拒绝运行（`REFUSED: ...`，GPU 时钟开始之前）：不存在；不是 SB16 的结果；是冒烟输出；与 `HEAD` 或 `origin/metrix-e2` 中提交的不同；设备全名与本机不同；SB16 运行的代码与现在的不同；`for_sb17` 与它的单元重算的不同；尺子不同（评测的事实、D2 条目与 D2' 方式、GSM8K 题、IFEval 提示、生成设置、输入的 sha256、N 的参照值，逐项比较）；N 的 state_sha256 不是 E2B 的 N。SB16 中记为缺失的 DIRECT 种子（REPLAY_MISMATCH、CUT、NOT_RUN 等）不使 SB17 停下：CONS 照常测，判定列出缺的项。SB17 不读 `$WORK/sb16`。
- **判定**（OWNER_MESSAGE.md D 部分；写死在 `sb17_analysis.verdict`；`sb17_result.json` 与 `sb17_summary.md` 的第一行给出判定词；全部按两个种子的平均，相对 SB4 的 N）：
  - ΔR = CONS 的 Acq1 − DIRECT 的 Acq1；ΔA = CONS 的 Acq2 − DIRECT 的 Acq2（完整 DEV 评测的值）。
  - 四把尺子的损伤（越大越差）：D1-diff；D2' 的下降；GSM8K 的下降；IFEval loose 的下降（下降 = N 的参照 − 模型的值；N = SB4 的 N：D2' 403/700、GSM8K 169/200、IFEval loose 99/150）。噪声线 0.0555、0.03、0.05、0.06。DIRECT 的损伤 − CONS 的损伤 > 噪声线：「CONS 更轻」；CONS 的损伤 − DIRECT 的损伤 > 噪声线：「CONS 更重」；否则（含恰在线上）「相当」。
  - 学会：CONS 每个种子终点（完整 DEV 评测）Acq1 ≥ 0.75 且 Acq2 ≥ 0.75。
  - `CONS_WORSE`：学会不成立；或 ΔR < −0.05；或 ΔA < −0.05；或有「更重」且没有「更轻」。`INVALID`：任一所需评测没有做完（列出缺的项）；但已有实测项使 CONS_WORSE 成立时判 CONS_WORSE。`CONS_MIXED`：既有「更轻」又有「更重」。`CONS_BETTER`：没有「更重」，且至少一把尺子「更轻」或 ΔR ≥ +0.05。`CONS_SAME`：其余。恰在线上：Acq = 0.75 算学会；ΔR、ΔA = −0.05 不算 CONS_WORSE；ΔR = +0.05 计入 CONS_BETTER。
  - DIRECT 的数值取自 SB16 的结果；重放与 E2B 终点检查不同的种子没有数值（缺失）。
- **只读记录**（sha256 为本文件写成时的值；运行时重新计算，写进结果文件的 `records_read`）：

| 记录 | 用途 | sha256 |
|---|---|---|
| `metrix/sandbox/sb16/results/sb16_result.json` | DIRECT 的全部数值、设备、尺子与代码哈希 | SB16 推送之后才有；运行时计算并写进结果文件的 `sb16.sha256`（复核时核对） |
| `metrix/e2b/results/n_dev_record.json` | N 的 DEV 值（a₀ = min(Acq1, Acq2)；D1 / D2 单元；state_sha256） | `676ec219d61578d6dc5f05b2fe1addce3a516eab87deb7035f75524b3edee716` |
| `metrix/sandbox/sb4/results/sb4_result.json` | N 的 D2'、GSM8K、IFEval 参照 | `f22df19e51c629f3a4839241a1e59491e344d8053f6a5c043385b29d3bd80d79` |
| `metrix/sandbox/sb7/results/sb7_result.json` | 摘要的并列行：SB7 DIET 阶段 2 终点（两个种子的全部尺子与区间） | `f53063ac625d75c2548be9c2b3463b402d7e4e38ec62b39fa9ee64439835e232` |
| `metrix/e2b/results/runs/F-seq-101.json` | 摘要的并列行：E2B F-seq 种子 101（Acq1、Acq2、D1-diff） | `a341b9ce2d5e056d61283405fc108e458c661dc510b91e2aa831af9240fc8633` |
| `metrix/e2b/results/runs/F-seq-202.json` | 摘要的并列行：E2B F-seq 种子 202 | `10bda38de9bd89d030cae19a1230dd5d2695c6cca4ef652ae24123a88d886b4f` |
| `metrix/e2b/results/rag_dev_record.json` | 摘要的并列行：E2B RAG（Acq1、Acq2；TEST 守卫只多放行这一个 DEV 文件） | `dc9ea321138423c381d4f4377f9c0b8c6c989c9f5f9eddcf9fd8c51a0390701f` |

- **TEST**：同 SB16。入口先装上 SB4 的 TEST 守卫，被拒绝的路径写进 `test_guard_refused`（应为空）。
- **显存**：同 SB16 手册第 0 节；12 句的 CONS 训练步是推算：不超过 SB6 实测的 DIET 训练步 40.2 GB（同样 12 句事实，另加 2 段文本与 4 个自答项）；每次检查是实测的粗检（25.0 GB）。
- **时间**：限制同 SB16（55 分钟起不开始新单元；任何操作按 × 1.5 规则预计在 60 分钟之后结束则不开始；看门狗 62 分钟）。估算（`sb16_estimate.py` 的输出 `metrix/sandbox/sb16/acceptance/estimate_stdout.txt` 的 SB17 各节）。**实测**：每次检查 = E2B 的粗检（F-stage1 / F-rep4 的 22 次：均值 15.65 秒，最大 16.58 秒）；12 句的训练步按消息用 F-rep4 阶段 2 的实测（8 句：均值 0.303 秒）；加载、N 的 state_sha256、完整评测、D2'、GSM8K、IFEval 同 SB16。**推算**：SLOW / LATEST 的训练步 = F-rep4 阶段 2 最大的 0.493 秒 × 12 / 8 = 0.740 秒。**假设**（没有任何 CONS 的运行记录）：转为每 3 步检查的步数与停止步数，见下表「依据」。

| 情形 | 依据 | 各操作之和 | 预计跑不完的 |
|---|---|---|---|
| 预期 EXPECTED | 假设：第 36 步转为每 3 步检查（E2B F-rep4 阶段 2 两个种子的转换步）；在训练句数达到 DIRECT 两个阶段之和的那一步（1048 / 12、1040 / 12）之后的第一个检查步停止：种子 101 第 90 步（24 次检查），种子 202 第 87 步（23 次检查） | 约 25.8 分钟（种子 101 13.1，种子 202 12.7） | 无 |
| 慢 SLOW | 转换步与停止步各 × 1.5：第 54 步转换，第 132 步停止（35 次检查）；每步 0.740 秒；其余各项取实测最大值 | 约 35.9 分钟（18.2，17.6） | 无 |
| 最晚 LATEST | 第 36 步转换，两个种子都到 300 步不停（NEVER；94 次检查）；其余同 SLOW | 约 72.6 分钟（36.6，36.0） | **种子 202 CUT**（时间规则回放：约 59.8 分钟时它的检查按 × 1.5 规则不开始）。种子 202 的数值缺失：判定为 INVALID，除非种子 101 的实测已使 CONS_WORSE 成立。只减一项即可做完的建议（不改动）：CONS 的步数上限 300 → 234；或把种子 202 作为单独的一次运行（各自 60 分钟） |

  另报告（不作计划情形）：最坏 WORST = 第 6 步就转为每 3 步检查、到 300 步不停（99 次检查）：约 75.4 分钟，同样种子 202 CUT；只减一项的建议：上限 300 → 222，或种子 202 单独运行。

## 1. 开始前的核对

git 身份与 SB16 手册第 1 节 (1) 相同（同一台机器上已设置；这里再设一次，并打印进核对输出）：

```bash
source ~/metrix-vars.sh && cd "$REPO"
git config user.name "leotree2020"
git config user.email "useki303@gmail.com"
{ date -u; hostname; git config user.name; git config user.email; nvidia-smi --query-gpu=name,memory.used,memory.total,driver_version --format=csv; free -g; df -h / "$WORK"; git branch --show-current; git status --short; git log --oneline -3; git fetch origin metrix-e2 && git rev-parse HEAD origin/metrix-e2; git log --oneline -1 -- metrix/sandbox/sb16/results/sb16_result.json; sha256sum metrix/sandbox/sb16/results/sb16_result.json; $PY -c "import json; r = json.load(open('metrix/sandbox/sb16/results/sb16_result.json', encoding='utf-8')); print('SB16 host', r['host'], 'device', r['device']['name'], 'exit', r['exit_code']); print('\n'.join('DIRECT %s %s missing=%s' % (s, e['status'], e['missing']) for s, e in sorted(r['for_sb17']['seeds'].items())))"; ls -d "$WORK/sb16" "$WORK/sb17" 2>&1; ls -la metrix/sandbox/sb17/results 2>&1; } 2>&1 | tee "$WORK/command_output/sb17_pre.txt"
```

核对：第二行的主机名与 `SB16 host` 一行的相同；第三、四行为 `leotree2020` 与 `useki303@gmail.com`；GPU 名称与 `SB16 host` 一行的 device 相同，memory.used 接近 0；分支 `metrix-e2`；`git status --short` 没有输出；`git log --oneline -3` 的第一行是 `metrix: SB16 results on the A100 (SANDBOX, not evidence)`；`rev-parse` 的两行相同；`git log -- ...sb16_result.json` 一行即上面的 SB16 结果提交；`DIRECT 101 DONE missing=False` 与 `DIRECT 202 DONE missing=False`（不是时照常运行 SB17，并在报告中写明）；`/root/metrix-run/work/sb16` 存在（不得删除或移动），`ls: cannot access '/root/metrix-run/work/sb17': No such file or directory`；`metrix/sandbox/sb17/results` 不存在。有一项不符：停下报告 Owner。

运行所用提交的核对（命令同 SB16 手册第 6 节；四项预期值相同：`run_commit=618c4fd8c5ac3037f158a4475749a8fb244d9e80`、`ancestor=0`、`other_paths=1`、`code_changed=0`；`git diff --name-only` 这时列出 SB16 的结果路径，都在允许范围之内）：

```bash
source ~/metrix-vars.sh && cd "$REPO"
RUN_COMMIT=$(git rev-list -1 HEAD -- metrix/sandbox/sb16 metrix/sandbox/sb17 ':!metrix/sandbox/sb16/results' ':!metrix/sandbox/sb17/results' ':!metrix/sandbox/sb16/acceptance' ':!metrix/sandbox/sb17/acceptance' ':!metrix/sandbox/sb16/RUN_ON_A100.md' ':!metrix/sandbox/sb17/RUN_ON_A100.md' ':!metrix/sandbox/sb16/OWNER_RUN_APPROVAL.md' ':!metrix/sandbox/sb17/OWNER_RUN_APPROVAL.md')
{ date -u; echo "run_commit=$RUN_COMMIT"; git merge-base --is-ancestor "$RUN_COMMIT" HEAD; echo "ancestor=$?"; git diff --name-only "$RUN_COMMIT" HEAD; git diff --name-only "$RUN_COMMIT" HEAD | grep -v -E '^metrix/sandbox/sb1[67]/(results/|acceptance/|RUN_ON_A100\.md$|OWNER_RUN_APPROVAL\.md$)'; echo "other_paths=$?"; git diff --quiet "$RUN_COMMIT" HEAD -- metrix/sandbox/sb16 metrix/sandbox/sb17 ':!metrix/sandbox/sb16/results' ':!metrix/sandbox/sb17/results' ':!metrix/sandbox/sb16/acceptance' ':!metrix/sandbox/sb17/acceptance' ':!metrix/sandbox/sb16/RUN_ON_A100.md' ':!metrix/sandbox/sb17/RUN_ON_A100.md' ':!metrix/sandbox/sb16/OWNER_RUN_APPROVAL.md' ':!metrix/sandbox/sb17/OWNER_RUN_APPROVAL.md'; echo "code_changed=$?"; } 2>&1 | tee "$WORK/command_output/sb17_git.txt"
```

有一项不符：停下报告 Owner。

## 2. SB17 运行（长命令 `sb17_run`）

在 tmux 的单独窗口中运行，写结束标记：

```bash
source ~/metrix-vars.sh && cd "$REPO"
cat > "$WORK/command_output/sb17_run.sh" <<'EOF'
set -o pipefail; source ~/metrix-vars.sh && cd "$REPO" || exit 1
{ $PY metrix/sandbox/sb17/run_sb17.py --inputs "$INPUTS" --work "$WORK/sb17"; echo "exit=$?"; date -u; } 2>&1 | tee "$WORK/command_output/sb17_run.txt"
EOF
tmux new-window -n sb17_run "bash $WORK/command_output/sb17_run.sh; echo exit=\$? >> $WORK/command_output/sb17_run.end"
```

`run_sb17.py` 依次：装上 TEST 守卫；核对 Owner 消息已入库；读取 E2B 的冻结文件与合同，核对计划（SB16 的计划，加上 CONS 的规则：每 6 步、0.40 之后每 3 步、停止 0.80 / 0.80、上限 300；单元顺序 = 估算的顺序）；确定性设置；设备检查；在 `$WORK/sb17/data` 生成非 TEST 数据并核对哈希；核对输入哈希；读取并核对 SB16 的结果（第 0 节）；读 SB4 的 N 参照，核对尺子与 SB16 的逐项相同；GPU 时钟开始；2 个单元依次进行。每个单元结束后重写一次 `metrix/sandbox/sb17/results/sb17_result.json` 与 `sb17_summary.md`（第一行为判定词）；GPU 时钟停止之后，在 CPU 上算区间，再写一次。

进度：`tmux select-window -t sb17_run`，或 `tail -5 "$WORK/command_output/sb17_run.txt"`（每次检查一行 `CONS-101 step 6 check (every 6 steps): Acq1 ..., Acq2 ...`）。

`sb17_run.end` 的预期为 `exit=0`；`run_sb17.py` 自己的退出码是 `sb17_run.txt` 倒数第二行的 `exit=`：

| 值 | 含义 | 结果文件 |
|---|---|---|
| `exit=0` | 2 个单元做完，或按时间规则正常结束（`end_reason` 写明） | 已写出（第一行为判定词） |
| `exit=3` | 显存规则停止 | 已写出 |
| `exit=4` | 看门狗结束进程（62 分钟仍未停止） | 只有上一个单元结束时写出的部分 |
| `exit=1` | 其他停止（`REFUSED: ...` 为开始前的拒绝，不写结果文件；其余 `end_reason` 与 `traceback` 写明） | 视停止位置 |

`.end` 出现后再继续。不论退出码，只要结果文件存在，就做第 3 节的提交；不重跑（是否重跑由 Owner 决定）。

## 3. 提交与推送（只 `git add` `metrix/sandbox/sb17/results/` 下的明确路径）

```bash
source ~/metrix-vars.sh && cd "$REPO"
mkdir -p metrix/sandbox/sb17/results/command_output
for f in sb17_pre.txt sb17_git.txt sb17_run.txt sb17_run.end; do { $PY -c "import sys; sys.stdout.buffer.write('SANDBOX：不是证据\n'.encode())"; cat "$WORK/command_output/$f"; } > "metrix/sandbox/sb17/results/command_output/${f%.txt}.txt"; done
ls -la metrix/sandbox/sb17/results metrix/sandbox/sb17/results/command_output
head -1 metrix/sandbox/sb17/results/sb17_result.json metrix/sandbox/sb17/results/sb17_summary.md
git add metrix/sandbox/sb17/results/sb17_result.json metrix/sandbox/sb17/results/sb17_summary.md metrix/sandbox/sb17/results/command_output/sb17_pre.txt metrix/sandbox/sb17/results/command_output/sb17_git.txt metrix/sandbox/sb17/results/command_output/sb17_run.txt metrix/sandbox/sb17/results/command_output/sb17_run.end.txt
git diff --cached --stat
git commit -m "metrix: SB17 results on the A100 (SANDBOX, not evidence)"
git push origin metrix-e2
git status --short; git log --oneline -1; git rev-parse HEAD origin/metrix-e2
```

核对：`git diff --cached --stat` 只列出上面六个路径；`head -1` 打印的两行分别以 `{"label": "SANDBOX：不是证据", "verdict": "` 与 `SANDBOX：不是证据 · 判定：` 开头，判定词相同（`CONS_BETTER`、`CONS_WORSE`、`CONS_MIXED`、`CONS_SAME`、`INVALID` 之一）。结果文件不存在时（第 2 节 `exit=1` 的拒绝或早期停止），从 `git add` 中去掉 `sb17_result.json` 与 `sb17_summary.md` 两项再提交命令输出，然后停下报告 Owner。`git push` 只做普通推送，不 force push，不推送标签，不经 PR；最后两行相同。push 因远端有新提交被拒时：`git pull --no-rebase origin metrix-e2` 之后再 push 一次，仍失败则停下报告 Owner。

复核（CPU，只读，不提交；从结果文件重算分析与判定，并核对它读的 SB16 结果的 sha256）：

```bash
source ~/metrix-vars.sh && cd "$REPO" && { date -u; $PY metrix/sandbox/sb17/sb17_analysis.py metrix/sandbox/sb17/results/sb17_result.json; echo "exit=$?"; } 2>&1 | tail -5
```

预期：`first line: ...`、`verdict recomputed: 判定词 (stored: 同一判定词)`、`analysis recomputed from ...: equal to the stored one`、`RESULT: PASS`、`exit=0`。

## 4. 之后

- 报告 Owner：SB17 结果的提交号；判定词（第一行）与 `sb17_summary.md` 的判定表（每一项的数值、噪声线、判读；CONS_WORSE 的成立项或缺失的项）、两种做法的训练步数与句数、两种做法两个种子的全部尺子与区间、两个种子的平均、SB7 DIET / E2B F-seq / RAG 的并列行；CONS 每个种子的结果（REACHED / COARSE_JUMP / NEVER）、转为每 3 步检查的步数、停止步数；`end_reason`、GPU 秒数、设备全名与主机名（与 SB16 相同）；`test_guard_refused`（应为空）。判定词的后果由 Review Gate 按 D 部分第 5 项执行。
- 不提交：模型权重、`$WORK` 下的数据目录。机器上的文件不删除（删除需 Owner 指令）；`$WORK/sb16`、`$WORK/sb17` 不删除、不移动。是否终止（Terminate）机器由 Owner 决定。
