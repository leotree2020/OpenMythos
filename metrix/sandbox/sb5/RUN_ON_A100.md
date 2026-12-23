SANDBOX：不是证据

# SB5 · 在租用的 A100 上执行的命令（RUN_ON_A100.md）

依据：`metrix/sandbox/sb5/OWNER_MESSAGE.md`（Owner 2026-12-09 批准的 SB4 / SB5 准备任务：B 部分为 SB5 的定义；C 部分第 3 项：两份 RUN_ON_A100.md，同一台机器先跑 SB4 再跑 SB5，两次运行各自提交结果）；`metrix/CLAUDE.md` 第 11 节 b 款（SANDBOX）与第 12 节；`metrix/sandbox/sb4/RUN_ON_A100.md`（下称“SB4 手册”）。

本文件不是租卡的批准：租用 GPU 由 Owner 决定（`metrix/CLAUDE.md` 第 7 节）。SB5 的结果不参与任何 Gate，不进入任何正式结论。

分工与前提：本文件接在 SB4 手册第 7 节（SB4 结果的提交与推送）之后，在**同一台机器**、同一个 tmux 会话中执行，沿用 SB4 手册第 1–5 节装好的 git 身份（user.name "leotree2020"、user.email "useki303@gmail.com"）、`~/metrix-vars.sh`、venv 与输入，不重装、不重新下载。第 1–5 节由机器上的 Executor（Claude Code）执行，Owner 也可以照原文粘贴。命令只含 ASCII 字符，不含需要替换的占位符。SB4 的退出码不为 0 时，先报告 Owner，由 Owner 决定是否做 SB5。

## 0. SB5 做什么、读什么、要多久

- **运行**（OWNER_MESSAGE.md B 部分；`run_sb5.py` 的 `RUNS`，顺序固定，时间不够时后面的记为 NOT_RUN）。配方都是 R-T：F 的配置（学习率、权重衰减），每步 8 句事实 + 4 段普通文本，普通文本的交叉熵加权 1.0，与 SB3 的 R-T 相同（`sb3_train.RECIPES["R-T"]`）。检查与停止用 E2B 冻结的规则：每 6 步粗检；阶段 1 的 Acq1 ≥ 0.40、阶段 2 的 Acq2 ≥ 0.20 之后每步检查；第一次 ≥ 0.80 即停；S_max 为阶段 1 160 步、F-seq 120 步、F-rep4 200 步。

| # | 运行 | 种子 | 阶段与数据流 | 起点 | 检查 | 停止处 |
|---|---|---|---|---|---|---|
| 1 | R-T-s1-101 | 101 | 阶段 1（批 1，E2B 的 F-stage1 流） | N | 不检查，训练到第 90 步（SB3 R-T-s1 的 s*） | 第 90 步对批 1、批 2 各打一次分（一次粗检的工作量），然后在内存中留快照；不做完整评测 |
| 2 | R-T-s2-101 | 101 | 阶段 2，顺序学批 2，不复习（F-seq.stage2 的流） | 运行 1 的快照；a₀ = 运行 1 第 90 步的 Acq2 | 有 | 完整 DEV 评测 + D2' |
| 3 | R-T-s1-202 | 202 | 阶段 1（F-stage1 的流） | N；a₀ = N 的 Acq1（E2B 的 N 记录，11/48） | 有 | 完整 DEV 评测 + D2'，再留快照 |
| 4 | R-T-s2-202 | 202 | 阶段 2，顺序学批 2（F-seq.stage2） | 运行 3 的停止模型；a₀ = 它终点检查的 Acq2 | 有 | 完整 DEV 评测 + D2' |
| 5 | R-T-rep4-s2-101 | 101 | 阶段 2 + 复习：每步 4 句批 2 + 4 句批 1（E2B F-rep4.stage2 的流）+ 4 段普通文本 | 运行 1 的快照 | 有 | 完整 DEV 评测 + D2' |

- **D2'**：`run_sb5.py` 读 SB4 手册第 7 节提交的 `metrix/sandbox/sb4/results/sb4_result.json`（OWNER_MESSAGE.md B 部分第 3 项）。SB4 选定了 D2'：带检查的运行在停止处另用它打分（700 条 D2 DEV），损伤相对 SB4 的 N 用同一方法的准确率；文件不存在、是冒烟文件或没有选定：不做 D2'，结果文件写明原因。该文件的 sha256 与 SB4 的提交号写进 `sb5_result.json` 的 `d2prime` 与 `sb4`。
- **输入**：SB5 不下载任何新东西。模型权重、分词器与非 TEST 数据来源都是 SB4 手册第 5 节下载并核对过的；`run_sb5.py` 用 E2B 的规则在 `$WORK/sb5/data` 重新生成非 TEST 数据（TRAIN、DEV），逐个核对 E2B 冻结的参考哈希与 E2B 第 1 步记录的哈希。SB5 另外读取下列已提交的记录（只读；sha256 为本文件写成时的值，运行时重新计算并写进结果文件的 `records_read`），加上运行时才存在的 SB4 结果文件：

| 记录 | 用途 | sha256 |
|---|---|---|
| `metrix/e2b/results/n_dev_record.json` | N 的 DEV 值（Acq1 = 阶段 1 的 a₀ 与 ρ 的 c；D1 / D2 单元 = 损伤的参照；state_sha256 = 第一次加载的核对） | `676ec219d61578d6dc5f05b2fe1addce3a516eab87deb7035f75524b3edee716` |
| `metrix/e2b/results/runs/F-stage1-101.json` | 阶段 1 基准；F-seq-101、F-rep4-101 的 ρ 的分母 | `1dda190ebd16f06ffebe70ccf21bd9a292a67b94212ef98361f2e360f8318ad5` |
| `metrix/e2b/results/runs/F-stage1-202.json` | 同上（种子 202） | `62b4a146ce9fe41f9fed2bb597101178135245b9e51b578f6141e899b79ae046` |
| `metrix/e2b/results/runs/A-stage1-101.json` | 阶段 1 基准；A-seq-101 的 ρ 的分母 | `6b24b2d41642127c11cb1bfb0d6ae2138da35d3109642a1a9023df9dfdcad1bc` |
| `metrix/e2b/results/runs/A-stage1-202.json` | 同上（种子 202） | `3b9dfd1d59035c24f64a53137142f404b53f4a925888a1057d0f7ef21c94de17` |
| `metrix/e2b/results/runs/F-seq-101.json` | 阶段 2 基准 | `a341b9ce2d5e056d61283405fc108e458c661dc510b91e2aa831af9240fc8633` |
| `metrix/e2b/results/runs/F-seq-202.json` | 阶段 2 基准 | `10bda38de9bd89d030cae19a1230dd5d2695c6cca4ef652ae24123a88d886b4f` |
| `metrix/e2b/results/runs/F-rep4-101.json` | 阶段 2 基准 | `5104308ce523d85fe3d72dedc76e27b89ceff9fffd606ad316db239f0318a9dc` |
| `metrix/e2b/results/runs/F-rep4-202.json` | 阶段 2 基准 | `7def2f855278de7b9c1629f68b16c7e79fd9297d8e384110724c31182d26fe8d` |
| `metrix/e2b/results/runs/A-seq-101.json` | 阶段 2 基准 | `d2ff3d44ceffbbfc14138292ba4783ab7b409d59c57939491257a584077ba888` |
| `metrix/e2b/results/runs/A-seq-202.json` | 阶段 2 基准 | `588e17a5e082d7bb73e0521edda930a12b4132e179a458061fa439966e097677` |
| `metrix/sandbox/sb3/results/sb3_result.json` | SB3 R-T-s1（种子 101、s* 90）：运行 1 的步数与可复现性的参照 | `9888cee6612593699c952bb7bf4842748ed62f616d23e42a3f5230ba9d3f24f6` |

- **TEST**：与 SB4 相同的 TEST 守卫（`sb4_data.install_test_guard`，`run_sb5.py` 第一件事装上）；SB5 只生成 TRAIN 与 DEV 文件，只评测 DEV。被拒绝的路径写进结果文件的 `test_guard_refused`（应为空）。
- **内存与显存**：CPU 内存中最多同时有两份快照（运行 1 的留到运行 5，运行 3 的留到运行 4），各约 6.9 GB（推算：1,720,574,976 个参数 × 4 字节）；SB4 手册第 2 节已核对 `free -g` 的 total ≥ 64。没有新的 GPU 路径：训练步、检查与完整评测是 SB3 实测过的 R-T 操作（训练步峰值 38.3 GB、完整评测 48.5 GB allocated，`metrix/sandbox/sb3/results/sb3_result.json` 的 memory_peaks），D2' 是 SB4 的打分（推算最多约 33.6 GB）；都低于显存规则线 0.80 × 85.1 GB = 68.1 GB。
- **时间**：GPU 时间由脚本限制（与 SB4 同一套规则，`sb4_limits.Guard` 用 `SB5_FIRST_ESTIMATE`）：累计 55 分钟起不再开始新的运行；任何操作按同类已测最大耗时 × 1.5（第一次按第一估计）预计会在 60 分钟之后结束则不开始，当前运行记为 CUT（已完成的完整评测仍写进它的记录），后面的记为 NOT_RUN；看门狗在 62 分钟结束进程。每个运行结束后写一次结果文件。估算（`metrix/sandbox/sb5/acceptance/estimate_stdout.txt`）：训练步、各类检查、完整评测、加载、快照与恢复是 SB3 / E2B 在这类 A100 上的实测；每个运行的转逐步与 s* 是推算（没有跑过 R-T 的阶段 2、种子 202 或复习）：

| 情形 | 依据（推算） | 各操作之和 | 预计跑不完的运行 |
|---|---|---|---|
| 预期 EXPECTED | 转逐步与 s* 取最近的实测：阶段 1 种子 202 = SB3 R-T-s1（36, 90）；阶段 2 = E2B F-seq-101（30, 49）、F-seq-202（30, 43）；复习 = E2B F-rep4-101（36, 66） | 约 36.4 分钟（无 D2' 时 32.0） | 无 |
| 慢 SLOW | 转逐步与 s* 各 × 1.5 | 约 48.0 分钟（无 D2' 时 42.7） | 无 |
| 最晚 LATEST | s* = S_max（还能停下的最长情形） | 约 87.3 分钟 | 运行 4 CUT（完整评测之后、D2' 不开始，评测保留），运行 5 NOT_RUN；无 D2' 时运行 5 CUT。SB5 没有可降的题量 |

  另加数据生成（CPU，在 GPU 时钟开始之前；SB3 的同一步骤在 CPU 容器上实测约 19 秒）。

## 1. 开始前的核对

```bash
source ~/metrix-vars.sh && cd "$REPO"
{ date -u; hostname; git branch --show-current; git status --short; git log --oneline -3; git fetch origin metrix-e2 && git rev-parse HEAD origin/metrix-e2; ls -d "$WORK/sb5" 2>&1; ls -la metrix/sandbox/sb4/results/sb4_result.json metrix/sandbox/sb5/results 2>&1; free -g; nvidia-smi --query-gpu=name,memory.used,memory.total --format=csv; } 2>&1 | tee "$WORK/command_output/sb5_pre.txt"
{ $PY -c "import json; r = json.load(open('metrix/sandbox/sb4/results/sb4_result.json')); print('SB4:', r['end_reason'], '| exit', r['exit_code'], '| smoke', r['smoke'], '| D2 prime', r['a2']['selected'])"; } 2>&1 | tee -a "$WORK/command_output/sb5_pre.txt"
```

核对：分支 `metrix-e2`；`git status --short` 没有输出；`git log` 的第一行是 SB4 手册第 7 节的提交（`metrix: SB4 results on the A100 (SANDBOX, not evidence)`）；`rev-parse` 的两行相同（本机与远端一致）；`ls: cannot access '/root/metrix-run/work/sb5': No such file or directory`；`sb4_result.json` 存在，`metrix/sandbox/sb5/results` 不存在；`free -g` 的 total ≥ 64；GPU 的 memory.used 接近 0（SB4 的进程已结束）；最后一行 `SB4: ...` 的 smoke 为 `None`，D2 prime 为选定的方法或 `None`（`None` 时 SB5 不做 D2'，照常运行）。有一项不符：停下报告 Owner。

## 2. SB5 运行（长命令 `sb5_run`）

在 tmux 的单独窗口中运行，写结束标记：

```bash
source ~/metrix-vars.sh && cd "$REPO"
cat > "$WORK/command_output/sb5_run.sh" <<'EOF'
set -o pipefail; source ~/metrix-vars.sh && cd "$REPO" || exit 1
{ $PY metrix/sandbox/sb5/run_sb5.py --inputs "$INPUTS" --work "$WORK/sb5"; echo "exit=$?"; date -u; } 2>&1 | tee "$WORK/command_output/sb5_run.txt"
EOF
tmux new-window -n sb5_run "bash $WORK/command_output/sb5_run.sh; echo exit=\$? >> $WORK/command_output/sb5_run.end"
```

`run_sb5.py` 依次：装上 TEST 守卫；核对 Owner 消息（`metrix/sandbox/sb5/OWNER_MESSAGE.md`）与 `HEAD`、`origin/metrix-e2` 中的完全相同；读取 E2B 的冻结文件与合同，核对计划（`check_plan`：E2B 的检查规则、各阶段的数据流与 S_max、R-T 的配方、运行 1 的 90 步与种子 = SB3 R-T-s1、顺序 = 估算的顺序）；确定性设置同 E2B；设备检查；生成并核对非 TEST 数据；读 SB4 的结果（D2'）；GPU 时钟开始；5 个运行依次进行（第一次加载后核对 state_sha256 与 E2B 的 N 记录相同）。每个运行结束后重写一次 `metrix/sandbox/sb5/results/sb5_result.json` 与 `sb5_summary.md`。

进度：`tmux select-window -t sb5_run`，或 `tail -5 "$WORK/command_output/sb5_run.txt"`。

`sb5_run.end` 的预期为 `exit=0`（包装命令的退出码）；`run_sb5.py` 自己的退出码是 `sb5_run.txt` 倒数第二行的 `exit=`：

| 值 | 含义 | 结果文件 |
|---|---|---|
| `exit=0` | 5 个运行做完，或按时间规则正常结束（`end_reason` 写明；CUT / NOT_RUN 的运行在表中标出） | 已写出 |
| `exit=3` | 显存规则停止（某次操作的 max_memory_reserved > 0.80 × 总显存） | 已写出 |
| `exit=4` | 看门狗结束进程（GPU 时钟 62 分钟仍未停止：卡死） | 只有上一个运行结束时写出的部分 |
| `exit=1` | 其他停止（`end_reason` 与 `traceback` 写明；GPU 时钟开始之前停止时不写结果文件，只有 `sb5_run.txt`） | 视停止位置 |

`.end` 出现后再继续。不论退出码，只要结果文件存在，就做第 3 节的提交；不重跑（是否重跑由 Owner 决定）。

## 3. 提交与推送（只 `git add` `metrix/sandbox/sb5/results/` 下的明确路径）

命令输出复制到 `results/command_output/`，每个复制件开头加一行 `SANDBOX：不是证据`（标签由 Python 以 \u 转义写出；复制件的文件名：`sb5_pre.txt`、`sb5_run.txt`、`sb5_run.end.txt`）：

```bash
source ~/metrix-vars.sh && cd "$REPO"
mkdir -p metrix/sandbox/sb5/results/command_output
for f in sb5_pre.txt sb5_run.txt sb5_run.end; do { $PY -c "import sys; sys.stdout.buffer.write('SANDBOX：不是证据\n'.encode())"; cat "$WORK/command_output/$f"; } > "metrix/sandbox/sb5/results/command_output/${f%.txt}.txt"; done
ls -la metrix/sandbox/sb5/results metrix/sandbox/sb5/results/command_output
git add metrix/sandbox/sb5/results/sb5_result.json metrix/sandbox/sb5/results/sb5_summary.md metrix/sandbox/sb5/results/command_output/sb5_pre.txt metrix/sandbox/sb5/results/command_output/sb5_run.txt metrix/sandbox/sb5/results/command_output/sb5_run.end.txt
git diff --cached --stat
git commit -m "metrix: SB5 results on the A100 (SANDBOX, not evidence)"
git push origin metrix-e2
git status --short; git log --oneline -1
```

核对：`git diff --cached --stat` 只列出上面五个路径；结果文件不存在时（第 2 节 `exit=1` 的早期停止），从 `git add` 中去掉 `sb5_result.json` 与 `sb5_summary.md` 两项再提交命令输出。`git push` 只做普通推送，不 force push，不推送标签，不经 PR。push 因远端有新提交被拒时：`git pull --no-rebase origin metrix-e2` 之后再 push 一次，仍失败则停下报告 Owner。

## 4. 结果的复核（CPU，可在推送之后做）

```bash
source ~/metrix-vars.sh && cd "$REPO" && { date -u; $PY metrix/sandbox/sb5/sb5_analysis.py metrix/sandbox/sb5/results/sb5_result.json; echo "exit=$?"; } 2>&1 | tail -3
```

预期最后两行：`RESULT: PASS`、`exit=0`（从 JSON 重算的分析与写出的相同）。这一步只读，不提交。

## 5. 之后

- 报告 Owner：SB5 结果的提交号、`sb5_summary.md` 的各表（阶段 2 与 E2B 基准并排：批 1 的保持 R 与 ρ、Acq2、D1、D2、D2'、步数；阶段 1 并排；运行 1 第 90 步与 SB3 R-T-s1、SB4 R-T 的比较）、`end_reason`、GPU 秒数、设备全名与主机名、CUT / NOT_RUN 的运行、`test_guard_refused`（应为空）。
- 不提交：模型权重、`$WORK` 下的数据目录。机器上的文件不删除（删除需 Owner 指令）。
- 终止（Terminate）机器由 Owner 决定。
