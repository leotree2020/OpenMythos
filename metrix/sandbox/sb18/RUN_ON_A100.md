SANDBOX：不是证据

# SB16 → SB17 → SB18 · 同一台租用的 A100 上的全部命令（RUN_ON_A100.md）

依据：`metrix/sandbox/sb18/OWNER_MESSAGE.md`（Owner 2026-12-13 17:47 JST「开始调整。」，发出即批准的 METRIX-E3 SB18 准备任务；C 部分：一份覆盖整台机器的手册，开机与环境 → SB16 → SB17 → SB18）；`metrix/sandbox/sb16/RUN_ON_A100.md`（下称「SB16 手册」，第 1–9 节）与 `metrix/sandbox/sb17/RUN_ON_A100.md`（下称「SB17 手册」，第 1–4 节）：两份手册本身不改，它们的命令在下面第 1–11 节**原样照录**，只有两处替换：(a) 运行提交的核对换成允许 `metrix/sandbox/sb18/` 的版本（第 6、9 节；原命令在 SB18 的文件推送之后给出 `other_paths=0`，见第 0 节）；(b) 第 2 节的环境记录多列出 `$WORK/sb18`。`metrix/CLAUDE.md` 第 11 节 b 款（SANDBOX）与第 12 节。

本文件不是租卡的批准：租用 GPU 由 Owner 决定（`metrix/CLAUDE.md` 第 7 节）。三次运行的结果与判定都不参与任何 Gate，不进入任何正式结论。

分工：第 1 节由 Owner 在新机器上粘贴；第 2–14 节可交给机器上的 Executor（Claude Code），Owner 也可以照原文粘贴。命令只含 ASCII 字符，不含需要替换的占位符。三次运行依次进行：SB16 的结果推送之后才做 SB17，SB17 的结果推送之后才做 SB18。

## 0. 前提、读什么、要多久

- **Owner 消息**：
  - SB16 / SB17：`metrix/sandbox/sb16/OWNER_MESSAGE.md` 与 `metrix/sandbox/sb17/OWNER_MESSAGE.md`（两份相同）已提交并推送到 `metrix-e2`（提交 f869304；当时分支的最新提交为 5e80689）。
  - SB18：`metrix/sandbox/sb18/OWNER_MESSAGE.md` 已提交并推送（提交 5c54a83e；准备任务开始时分支的最新提交为 bb0269e8，与消息相符）。
  - 三个运行脚本开始时各自核对：工作区中自己的 `OWNER_MESSAGE.md` 与 `HEAD`、`origin/metrix-e2` 中的完全相同，否则拒绝运行（第 11 节 b 款）。
- **运行所用的提交**（都按内容核对，不看 `git log` 的第一行）：
  - SB16 与 SB17：`618c4fd8c5ac3037f158a4475749a8fb244d9e80`（不变）。替换后的核对命令在第 6 节，四项预期值：`run_commit=618c4fd8c5ac3037f158a4475749a8fb244d9e80`、`ancestor=0`、`other_paths=1`、`code_changed=0`。替换的原因：SB16 / SB17 手册的原命令只允许运行提交之后改动 `metrix/sandbox/sb16/`、`sb17/` 下的 `results/`、`acceptance/`、`RUN_ON_A100.md`、`OWNER_RUN_APPROVAL.md`；SB18 的文件（`metrix/sandbox/sb18/` 下）推送之后，原命令的 `grep -v` 会把它们打印出来，`other_paths=0`。替换后的命令另外允许 `metrix/sandbox/sb18/` 下的全部路径，其余不变（`code_changed` 一项一字未改：sb16、sb17 两个目录的代码、测试、冒烟输出自运行提交以来没有改动）。
  - SB18：`852a518ba3dba365a0c7ae552bdc32ea42e51ec8`。核对命令在第 12 节，按 SB16 手册第 6 节的办法：`RUN_COMMIT` 是最后一个改动过 `metrix/sandbox/sb18` 中「结果、验收输出、手册与运行批准以外」任何文件的提交。四项预期值：`run_commit=852a518ba3dba365a0c7ae552bdc32ea42e51ec8`、`ancestor=0`、`other_paths=1`（运行提交之后只允许 `metrix/sandbox/sb16/`、`sb17/`、`sb18/` 下的 `results/`、`acceptance/`、`RUN_ON_A100.md`、`OWNER_RUN_APPROVAL.md`；SB16、SB17 的结果提交都在其中）、`code_changed=0`。本文件与它的测试输出在运行提交之后的一个提交中入库，所以不算运行代码。
  - 三个运行脚本把运行时的提交号与各自用到的每个脚本以及 `metrix/e2b/src/metrix_e2b/` 每个源文件的 sha256 写进结果文件（`code_commit`、`code_sha256`）；SB17 核对它运行的代码与 SB16 的相同，SB18 核对 SB16、SB17 运行的代码与它自己的相同（第 0 节「SB18 读什么」）。
- **机器**：单张 NVIDIA A100 80GB，用 E2B 的设备检查（`metrix_e2b.compute.check_device`，正式模式），不符即拒绝运行。**建议租 A100 80GB PCIe**（理由见 SB16 手册第 0 节：E2B 的运行记录、SB4、SB6、SB7 都在 `NVIDIA A100 80GB PCIe` 上；SB16 的重放要求逐事实得分与 E2B 相同）。`nvidia-smi` 的 CUDA Version ≥ 13.0；能访问 github.com、raw.githubusercontent.com、huggingface.co、pypi.org / files.pythonhosted.org。内存 ≥ 32 GB。磁盘：约 11 GB（同 SB6 手册第 0 节，含 Dolly）+ 三次运行各自的 E2B 非 TEST 数据目录（`$WORK/sb16/data`、`$WORK/sb17/data`、`$WORK/sb18/data`）+ SB18 的改写材料文件（`$WORK/sb18/sb18_materials.json`，约 1 MB，推算）；`owner_setup_a100.sh` 检查根分区可用 ≥ 300 GB，Owner 仍租 Container disk 350 GB。运行期间不得 Stop。三次运行必须在同一台机器上：SB17 核对设备全名与 SB16 的相同，SB18 核对与 SB16、SB17 的都相同（不同则那份记录不可用，依赖它的比较记为缺失）。
- **三次运行之间以及之后，不得删除或移动 `$WORK`（= `/root/metrix-run/work`，含 `$WORK/sb16`、`$WORK/sb17`、`$WORK/sb18`）、`$INPUTS`（= `/root/metrix-run/inputs`）与 `$VENV`（= `/root/metrix-run/venv`）下的任何文件**，也不得删除或移动变量文件 `~/metrix-vars.sh`。SB17、SB18 只读前面运行**已提交**的结果文件，不读 `$WORK/sb16`、`$WORK/sb17`；工作目录保留，供复核。SB18 的改写材料只在 `$WORK/sb18/sb18_materials.json`（不进仓库；结果文件记它的 sha256、每条事实保留的句数与几个例子）。
- **SB16 做什么**：见 SB16 手册第 0 节（DIRECT-101、DIRECT-202：不做检查地重放 E2B 的 F-rep4 到 E2B 的停止步 65 + 66、67 + 63，核对终点逐事实得分与 E2B 相同，然后四把尺子）。
- **SB17 做什么、怎样判定**：见 SB17 手册第 0 节（CONS-101、CONS-202：每步 6 句批 1 + 6 句批 2，每 6 步、0.40 之后每 3 步检查两批，第一次两批都 ≥ 0.80 停止，上限 300；判定 CONS_BETTER / CONS_WORSE / CONS_MIXED / CONS_SAME / INVALID）。
- **SB18 做什么**（`run_sb18.py` 的 `UNITS`，顺序固定，时间不够时后面的记为 NOT_RUN）：
  1. `generation`：N（新加载，核对 state_sha256 = E2B 的 N 记录）为两批的 240 条事实各生成一次改写（A 部分）。用户轮 = 该事实的训练句原文，后接 `Express the fact stated above in 8 different English declarative sentences. Write one sentence per line. Do not ask questions. Do not number the sentences.`；chat template，thinking 关闭，greedy，最多 512 个新 token，每批 32 条（SB6 的生成代码与设置）。然后程序过滤：每行一句候选，依次要求含实体名原文（区分大小写）、含答案原文、不含问号、5–40 个词、不含 DEV 问题模板中不少于 3 个词的固定片段（代码从 DEV 模板取出，共 7 个，见 `metrix/sandbox/sb18/smoke/sb18_summary.md` 的「DEV 固定片段」）、与原句不同、与已保留的句子不同；每条事实最多保留 8 句。保留句数少也不停；保留 0 句的事实只用原句。材料写到 `$WORK/sb18/sb18_materials.json`。
  2. `PARA-101`：N（新加载）照 SB17 的 CONS 训练一次——同一个 spec、同一条流、同样的检查、停止规则与上限、同一段训练步代码——只有一处不同（B 部分）：一条事实第 k 次出现在流中时（k 从 0 起），训练句取它的列表 [原句, 按生成顺序的保留句] 的第 k mod (列表长度) 个。每 20 步是一轮（每批 120 行），所以第 1–20 步全是原句，从第 21 步起轮换。每一步读到的句子都与该步的流行逐一核对，读到的列表位置写进日志。停止处做四把尺子（E2B 完整 DEV 评测、D2'（方式 4）、GSM8K 200、IFEval 150；与 SB16、SB17 相同的条目与代码）。
  3. `PARA-202`：同上，种子 202。
  - 生成单元没有做完（时间或错误）：两个 PARA 单元记为 NOT_RUN。
- **SB18 读什么**（C 部分第 3 项）：GPU 时钟开始之前读 SB16、SB17 已提交的结果。与 SB17 不同，**SB18 不因它们而拒绝运行**：任一份不存在或下面任一项核对不通过，就记为「不可用」并写明原因（结果文件的 `sb16.why` / `sb17.why`），SB18 照常运行、报告自己的数值，依赖那份记录的比较记为缺失。核对（与 SB17 对 SB16 记录的核对相同）：文件存在，是那次运行的 A100 结果；在仓库之内，与 `HEAD`、`origin/metrix-e2` 中提交的完全相同；设备全名 = 本机的；它运行的代码的 sha256 = 本次的文件；SB16 的 `for_sb17` = 由它的单元重算的；尺子逐项相同（评测的事实、D2 条目与 D2' 方式、GSM8K 题、IFEval 提示、生成设置、输入的 sha256、N 的参照值）；它的 N 的 state_sha256 = E2B 的 N。
- **SB18 的判定**（D 部分；写死在 `sb18_analysis.verdict`；`sb18_result.json` 与 `sb18_summary.md` 的第一行给出判定词，第二行给出对照 DIRECT 的判定词）：两个种子的平均，相对 SB4 的 N。ΔR、ΔA = PARA 的 Acq1、Acq2 − CONS 的；四把尺子（D1-diff、D2' 下降、GSM8K 下降、IFEval loose 下降；噪声线 0.0555、0.03、0.05、0.06）判读 PARA 比 SB17「更轻 / 更重 / 相当」（恰在线上为相当）；步数比 = PARA 的平均停止步 ÷ CONS 的平均停止步（未到达按 300 计）；学会 = PARA 每个种子终点 Acq1 ≥ 0.75 且 Acq2 ≥ 0.75。
  - `PARA_WORSE`：学会不成立，或 ΔR < −0.05，或 ΔA < −0.05，或有「更重」且没有「更轻」（只按已实测的项；有缺失时也先看它）。
  - `INVALID`：否则，任一所需项缺失（列出缺的项）。
  - `PARA_MIXED`：既有「更轻」又有「更重」。
  - `PARA_BETTER`：否则，至少一把尺子「更轻」，或 (ΔR + ΔA) / 2 ≥ +0.05，或步数比 ≤ 0.75。
  - `PARA_SAME`：其余。
  - 第二行：同样的规则以 SB16 的 DIRECT 为对照，判定词前加 `VS_DIRECT_`（DIRECT 的停止步取它两个阶段之和；它每步 8 句，PARA 每步 12 句：按句数的比值另列，不参与判定）。
- **只读记录**（sha256 为本文件写成时的值；运行时重新计算，写进结果文件的 `records_read`；SB16、SB17 的结果在它们推送之后才有，运行时计算并写进 `sb16.sha256`、`sb17.sha256`，复核时核对）：

| 记录 | 用途 | sha256 |
|---|---|---|
| `metrix/e2b/results/n_dev_record.json` | N 的 DEV 值（D1 / D2 单元；state_sha256；SB17 / SB18 的 a₀） | `676ec219d61578d6dc5f05b2fe1addce3a516eab87deb7035f75524b3edee716` |
| `metrix/sandbox/sb4/results/sb4_result.json` | N 的 D2'、GSM8K、IFEval 参照 | `f22df19e51c629f3a4839241a1e59491e344d8053f6a5c043385b29d3bd80d79` |
| `metrix/sandbox/sb6/results/sb6_result.json` | 只有 SB18 的估算读：生成批的实测秒数（运行不读） | `03a708750c6f8ae2304ea53bb8ab607fa42bd9f3a0cca904e66bf42fe220b7ba` |

  SB16、SB17 各自读的其余记录见它们的手册第 0 节的表。
- **TEST**：下载命令只下载非 TEST 输入；三个运行脚本只生成 TRAIN 与 DEV 文件，只评测 DEV、GSM8K train 与 IFEval。入口先装上 SB4 的 TEST 守卫，被拒绝的路径写进结果文件的 `test_guard_refused`（应为空）。GSM8K 只用 train 划分。
- **显存**（实测 = SB6 / SB7 在 A100 上的 max_memory_reserved；规则线 0.80 × 85.1 GB = 68.1 GB）：SB16、SB17 见各自手册；SB18 的生成走 SB6 实测的生成路径（16.6 GB），12 句、每句至多 40 词的训练步为推算：不超过 SB6 实测的 DIET 训练步 40.2 GB；检查为实测的粗检 25.0 GB；四把尺子同 SB16。
- **时间**：每次运行的 GPU 时间由脚本限制（`sb4_limits.Guard`）：累计 55 分钟起不再开始新的单元；任何操作按同类已测最大耗时 × 1.5（第一次按第一估计）预计会在 60 分钟之后结束则不开始，当前单元记为 CUT，后面的记为 NOT_RUN；看门狗在 62 分钟结束进程。三次运行各自至多 60 分钟 GPU 时间。

| 运行 | 情形 | 依据 | 各操作之和 | 预计跑不完的 |
|---|---|---|---|---|
| SB16 | EXPECTED / SLOW | 实测均值 / 最大值；步数 = E2B 的停止步（SB16 手册第 0 节） | 15.9 / 18.0 分钟 | 无 |
| SB17 | EXPECTED / SLOW / LATEST | 假设的转换步与停止步（SB17 手册第 0 节） | 25.8 / 35.9 / 72.6 分钟 | LATEST：CONS-202 CUT |
| SB18 | 预期 EXPECTED | 生成：SB6 实测的生成批均值 16.14 秒 × 8 批；加载、N 的 state_sha256 实测；训练步、检查、尺子同 SB17 的 EXPECTED（假设：第 36 步转为每 3 步检查，第 90 / 87 步停止） | 28.0 分钟（生成 2.4，PARA-101 12.9，PARA-202 12.7） | 无 |
| SB18 | 慢 SLOW | 生成：实测最大 19.58 秒 × 8；转换步与停止步各 × 1.5（第 54、132 步）；训练步推算 0.740 秒（F-rep4 阶段 2 最大 × 12 / 8）；其余实测最大值 | 38.5 分钟（3.3，17.6，17.6） | 无 |
| SB18 | 最晚 LATEST | 两个种子都到 300 步不停（假设）；其余同 SLOW | 75.3 分钟 | **PARA-202 CUT**（时间规则回放：约 59.6 分钟时它的检查不开始）。把生成拆成单独的运行 SB18G 也救不了：两个种子单独跑同样 PARA-202 CUT |

  SB18 另报告（不作计划情形）：WORST = 第 6 步就转为每 3 步检查、到 300 步不停：78.0 分钟，PARA-202 CUT。**B 部分第 4 项的结论：生成与两个种子放在同一次运行里，不需要 SB18G**（EXPECTED、SLOW 都做得完）；两个种子还能做完的最晚共同停止步（推算，SLOW 的耗时，第 36 步转换）：生成在内 225 步，拆出去 237 步，只有停止步落在 226–237 之间时拆分才有用。数字出处：`sb18_estimate.py` 的输出 `metrix/sandbox/sb18/acceptance/estimate_stdout.txt`（逐项标明实测、推算或假设）。另加环境安装与下载（v1b 手册第 7 节：约 1.5–2 小时，推算）与每次运行的数据生成（CPU，在 GPU 时钟开始之前）。

## 1. 开机（Owner）

（SB16 手册第 1 节，原样照录。）在新开机器的终端中粘贴一次下面这一行。它从 `metrix-e2` 分支下载 `metrix/e1-v1b/scripts/owner_setup_a100.sh`（未改动；sha256 `83caf2f505ee51685ce7b96cf76c0e3b8dfab02976ef81bfc250d111ebdfb6fc`），打印 sha256，再以文件运行：

```bash
cd ~ && { command -v curl >/dev/null 2>&1 || { apt-get update -y && apt-get install -y --no-install-recommends ca-certificates curl; }; } && curl -fsSL -o owner_setup_a100.sh https://raw.githubusercontent.com/leotree2020/OpenMythos/metrix-e2/metrix/e1-v1b/scripts/owner_setup_a100.sh && sha256sum owner_setup_a100.sh && bash owner_setup_a100.sh
```

脚本以非 0 退出（CUDA Version < 13.0、根分区可用 < 300 GB 等）：停止、退租，报告 Owner。脚本以 0 退出、最后一行为 `owner_setup_a100.sh: 完成` 之后，仓库已克隆到 `~/OpenMythos`。脚本末尾打印的几组命令**不照打印的粘贴**，改为下面四块，分四次粘贴，上一块结束之后再粘贴下一块。

(1) git 身份与凭据缓存（凭据只缓存在内存中 7 天，机器终止后即消失）：

```bash
cd ~/OpenMythos
git config user.name "leotree2020"
git config user.email "useki303@gmail.com"
git config --global credential.helper 'cache --timeout=604800'
git config user.name; git config user.email
```

(2a) 换到 `metrix-e2` 分支：

```bash
cd ~/OpenMythos && git fetch origin metrix-e2 && git checkout metrix-e2 && git branch --show-current && git log --oneline -3
```

(2b) 推送凭据。这一行单独粘贴，后面不要接着粘贴别的行。提示 Username 时输入 GitHub 用户名 leotree2020；提示 Password 时粘贴对 leotree2020/OpenMythos 有 Contents 写权限的 personal access token（屏幕上不显示）。最后一行应为 `Everything up-to-date`，且没有 error：

```bash
git push --dry-run origin metrix-e2
```

(3) 进入 tmux；之后可在 tmux 中启动 Claude Code（`cd ~/OpenMythos && claude`），把第 2–14 节交给 Executor：

```bash
source ~/.bashrc
tmux new -s metrix
```

## 2. 变量文件与环境记录

（SB16 手册第 2 节；最后一条命令的 `ls -d` 多列出 `$WORK/sb18`。）

```bash
mkdir -p /root/metrix-run
cat > ~/metrix-vars.sh <<'EOF'
export WORK=/root/metrix-run/work INPUTS=/root/metrix-run/inputs VENV=/root/metrix-run/venv
export REPO=/root/OpenMythos
export E="$WORK/command_output/env.txt"
export PYTHONDONTWRITEBYTECODE=1
EOF
source ~/metrix-vars.sh
mkdir -p "$WORK/command_output"
{ date -u; hostname; nvidia-smi; nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv; ldd --version | head -1; python3.13 --version; df -h / "$WORK"; free -g; tmux -V; } 2>&1 | tee -a "$E"
{ date -u; sha256sum ~/owner_setup_a100.sh "$REPO/metrix/e1-v1b/scripts/owner_setup_a100.sh"; git -C "$REPO" branch --show-current; git -C "$REPO" rev-parse HEAD; git -C "$REPO" config user.name; ls -d "$WORK/sb16" "$WORK/sb17" "$WORK/sb18" 2>&1; } 2>&1 | tee -a "$E"
```

核对：CUDA Version >= 13.0、NVIDIA A100 80GB（建议 PCIe，第 0 节）、根分区可用 >= 300 GB、`free -g` 的 total >= 32；两个脚本的 sha256 相同（`83caf2f5…`）；分支为 `metrix-e2`；user.name 为 `leotree2020`；最后三行是 `ls: cannot access '/root/metrix-run/work/sb16': No such file or directory` 与 sb17、sb18 的同样一行（已存在则停下报告 Owner）。`~` 不是 `/root` 时，按 v1b 手册第 3.0 节末尾改路径。

## 3. Python 与依赖

（SB16 手册第 3 节，原样照录。）三条长命令，依次发送（上一条的核对通过之后再发下一条）：

```bash
# s3_2a
if [ "$(python3.13 --version 2>&1)" = "Python 3.13.18" ] && python3.13 -c 'import ensurepip, venv' 2>/dev/null; then
  echo "export PY313=$(command -v python3.13)" >> ~/metrix-vars.sh
else
  python3 -m venv ~/uv-tool && ~/uv-tool/bin/python -m pip install uv==0.13.10 \
  && { ~/uv-tool/bin/uv --version; env | grep '^UV_' | sed 's/=.*/=set/'; ~/uv-tool/bin/uv python list 3.13.18 --only-downloads --show-urls; ~/uv-tool/bin/uv python install 3.13.18; } 2>&1 | tee -a "$E" \
  && echo "export PY313=$(~/uv-tool/bin/uv python find --managed-python 3.13.18)" >> ~/metrix-vars.sh
fi
source ~/metrix-vars.sh
{ date -u; echo "PY313=$PY313"; "$PY313" -c 'import platform, sys; print(platform.python_implementation(), platform.python_version()); print(sys.version)'; } 2>&1 | tee -a "$E"
```

核对：`env.txt` 中最后一个 `PY313=` 行的下一行是 `CPython 3.13.18`；否则停下报告 Owner。

```bash
# s3_2
cd "$REPO" && "$PY313" -m venv "$VENV" 2>&1 | tee -a "$E"
echo 'export PY="$VENV/bin/python"' >> ~/metrix-vars.sh && source ~/metrix-vars.sh
mkdir -p "$VENV.tmp" && { date -u; $PY -m pip install --no-cache-dir pip==26.3 && TMPDIR="$VENV.tmp" $PY -m pip install --no-cache-dir --require-hashes --no-deps -r metrix/e1-v1b/requirements.lock && $PY -m pip check; } 2>&1 | tee -a "$E"
```

核对：`env.txt` 的最后一行是 `No broken requirements found.`。

```bash
# s3_2b: the IFEval checker's dependencies (langdetect is an sdist, built with the venv's setuptools from the v1b lock)
source ~/metrix-vars.sh && cd "$REPO" && { date -u; TMPDIR="$VENV.tmp" $PY -m pip install --no-cache-dir --require-hashes --no-deps --no-build-isolation -r metrix/sandbox/sb4/requirements_ifeval.lock && $PY -m pip check && $PY -m pip freeze --all | grep -E '^(absl-py|cloudpickle|defusedxml|immutabledict|joblib|langdetect|nltk|six)=='; } 2>&1 | tee -a "$E"
```

核对：`env.txt` 最后 9 行是 `No broken requirements found.` 与 8 个版本 `absl-py==2.5.1`、`cloudpickle==3.1.3`、`defusedxml==0.7.1`、`immutabledict==4.3.1`、`joblib==1.6.0`、`langdetect==1.0.9`、`nltk==3.10.4`、`six==1.17.0`。

## 4. 设备与库

（SB16 手册第 4 节，原样照录。）

```bash
source ~/metrix-vars.sh && { date -u; $PY -c "import torch, socket; print(torch.__version__, torch.version.cuda, torch.cuda.is_available(), torch.cuda.get_device_name(0), torch.cuda.get_device_properties(0).total_memory, socket.gethostname())"; } 2>&1 | tee -a "$E"
```

## 5. 输入下载（只下载非 TEST 输入）

（SB16 手册第 5 节，原样照录。）五条长命令，依次发送；每条的预期：退出码 0，最后一行 `RESULT: PASS`（第 2、3 条是 E2B 的命令，打印文件的 sha256）。Dolly 不被 SB16 / SB17 / SB18 使用，但共用的准备代码（`run_sb6.common_setup`）核对它的哈希，所以照 SB6 下载。

```bash
# sb3_fetch: Qwen tokenizer, parcae tokenizer, anchor parquet, MMLU validation parquet, MMLU dev parquet (no TEST parquet)
source ~/metrix-vars.sh && cd "$REPO" && { date -u; $PY metrix/sandbox/sb3/sb3_data.py fetch --inputs "$INPUTS"; } 2>&1 | tee -a "$WORK/command_output/fetch.txt"
# s3_4_config
source ~/metrix-vars.sh && cd "$REPO" && { date -u; PYTHONPATH=metrix/e2b/src $PY -m metrix_e2b.models fetch-config --inputs "$INPUTS"; } 2>&1 | tee -a "$WORK/command_output/fetch.txt"
# s3_4_model (runs the E2B device check first; refuses any other host)
source ~/metrix-vars.sh && cd "$REPO" && { date -u; PYTHONPATH=metrix/e2b/src $PY -m metrix_e2b.models fetch-model --inputs "$INPUTS"; } 2>&1 | tee -a "$WORK/command_output/fetch.txt"
# sb4_fetch: GSM8K train split only, IFEval, the official checker (4 files), punkt_tab (zip and unpacked); all pinned
source ~/metrix-vars.sh && cd "$REPO" && { date -u; $PY metrix/sandbox/sb4/sb4_data.py fetch --inputs "$INPUTS"; } 2>&1 | tee -a "$WORK/command_output/fetch.txt"
# sb6_fetch: Dolly 15k at the pinned revision (one file), then the checks of every SB4 input
source ~/metrix-vars.sh && cd "$REPO" && { date -u; $PY metrix/sandbox/sb6/sb6_data.py fetch --inputs "$INPUTS"; } 2>&1 | tee -a "$WORK/command_output/fetch.txt"
```

核对：`fetch.txt` 中 `sb3_fetch` 一段有 `not downloaded: d2_test_source (SB3 reads no TEST)`；`sb4_fetch` 一段有 8 行 `= SB4 fixed value`；`sb6_fetch` 一段有 `dolly            databricks-dolly-15k.jsonl   sha256 2df9083338b4abd6bceb5635764dab5d833b393b55759dffb0959b6fcbf794ec = SB6 fixed value (13085339 bytes)` 与 `SB4 inputs: 8 checked = SB4 fixed values`，最后一行 `RESULT: PASS`。再列出下载的数据文件：只应有四个 parquet（anchor、`d2_source/all/validation-00000-of-00001.parquet`、`qa_source/all/dev-00000-of-00001.parquet`、`gsm8k_source/main/train-00000-of-00001.parquet`）、IFEval 的 `ifeval_input_data.jsonl` 与一个 Dolly 文件：

```bash
source ~/metrix-vars.sh && { date -u; find "$INPUTS" -name '*.parquet' -o -name '*.jsonl' | grep -v '/\.cache/'; du -sh "$INPUTS"; } 2>&1 | tee -a "$WORK/command_output/fetch.txt"
```

有一项不符：停下报告 Owner。

## 6. SB16：开始前的核对

（SB16 手册第 6 节；第一块原样照录，第二块是替换后的运行提交核对。）

```bash
source ~/metrix-vars.sh && cd "$REPO"
{ date -u; hostname; git branch --show-current; git status --short; git log --oneline -3; git fetch origin metrix-e2 && git rev-parse HEAD origin/metrix-e2; ls -d "$WORK/sb16" 2>&1; ls -la metrix/sandbox/sb16/results metrix/sandbox/sb17/results 2>&1; df -h "$WORK"; free -g; nvidia-smi --query-gpu=name,memory.used,memory.total --format=csv; } 2>&1 | tee "$WORK/command_output/sb16_pre.txt"
```

核对：分支 `metrix-e2`；`git status --short` 没有输出；`rev-parse` 的两行相同；`ls: cannot access '/root/metrix-run/work/sb16': No such file or directory`；`metrix/sandbox/sb16/results` 与 `metrix/sandbox/sb17/results` 都不存在；`df -h` 的 `$WORK` 一行可用 ≥ 30G；GPU 的 memory.used 接近 0。`git log --oneline -3` 只作记录，不设预期。有一项不符：停下报告 Owner。

**SB16 / SB17 运行提交的核对（替换版：另外允许 `metrix/sandbox/sb18/` 下的全部路径）**。四项预期值：

1. `run_commit=618c4fd8c5ac3037f158a4475749a8fb244d9e80`
2. `ancestor=0`
3. `other_paths=1`（`git diff --name-only` 列出运行提交之后改动过的全部路径：这时有 sb16 / sb17 的手册与验收输出、`metrix/sandbox/sb18/` 下的全部文件；紧接着的 `grep -v` 不打印任何路径）
4. `code_changed=0`

有一项不符：停下报告 Owner（例如 `other_paths=0`：运行提交之后有 sb16、sb17、sb18 以外的改动推送到了 `metrix-e2`，先由 Owner 决定）。

```bash
source ~/metrix-vars.sh && cd "$REPO"
RUN_COMMIT=$(git rev-list -1 HEAD -- metrix/sandbox/sb16 metrix/sandbox/sb17 ':!metrix/sandbox/sb16/results' ':!metrix/sandbox/sb17/results' ':!metrix/sandbox/sb16/acceptance' ':!metrix/sandbox/sb17/acceptance' ':!metrix/sandbox/sb16/RUN_ON_A100.md' ':!metrix/sandbox/sb17/RUN_ON_A100.md' ':!metrix/sandbox/sb16/OWNER_RUN_APPROVAL.md' ':!metrix/sandbox/sb17/OWNER_RUN_APPROVAL.md')
{ date -u; echo "run_commit=$RUN_COMMIT"; git merge-base --is-ancestor "$RUN_COMMIT" HEAD; echo "ancestor=$?"; git diff --name-only "$RUN_COMMIT" HEAD; git diff --name-only "$RUN_COMMIT" HEAD | grep -v -E '^metrix/sandbox/(sb1[67]/(results/|acceptance/|RUN_ON_A100\.md$|OWNER_RUN_APPROVAL\.md$)|sb18/)'; echo "other_paths=$?"; git diff --quiet "$RUN_COMMIT" HEAD -- metrix/sandbox/sb16 metrix/sandbox/sb17 ':!metrix/sandbox/sb16/results' ':!metrix/sandbox/sb17/results' ':!metrix/sandbox/sb16/acceptance' ':!metrix/sandbox/sb17/acceptance' ':!metrix/sandbox/sb16/RUN_ON_A100.md' ':!metrix/sandbox/sb17/RUN_ON_A100.md' ':!metrix/sandbox/sb16/OWNER_RUN_APPROVAL.md' ':!metrix/sandbox/sb17/OWNER_RUN_APPROVAL.md'; echo "code_changed=$?"; } 2>&1 | tee "$WORK/command_output/sb16_git.txt"
```

## 7. SB16 运行（长命令 `sb16_run`）

（SB16 手册第 7 节，原样照录；`run_sb16.py` 依次做什么、日志中的重放核对行、退出码的含义见那里。）在 tmux 的单独窗口中运行，写结束标记：

```bash
source ~/metrix-vars.sh && cd "$REPO"
cat > "$WORK/command_output/sb16_run.sh" <<'EOF'
set -o pipefail; source ~/metrix-vars.sh && cd "$REPO" || exit 1
{ $PY metrix/sandbox/sb16/run_sb16.py --inputs "$INPUTS" --work "$WORK/sb16"; echo "exit=$?"; date -u; } 2>&1 | tee "$WORK/command_output/sb16_run.txt"
EOF
tmux new-window -n sb16_run "bash $WORK/command_output/sb16_run.sh; echo exit=\$? >> $WORK/command_output/sb16_run.end"
```

`sb16_run.end` 的预期为 `exit=0`；`run_sb16.py` 自己的退出码是 `sb16_run.txt` 倒数第二行的 `exit=`（0 = 做完或按时间规则正常结束；3 = 显存规则；4 = 看门狗；1 = 其他停止）。`.end` 出现后再继续。不论退出码，只要结果文件存在，就做第 8 节的提交；不重跑（是否重跑由 Owner 决定）。

## 8. SB16 提交与推送（只 `git add` `metrix/sandbox/sb16/results/` 下的明确路径）

（SB16 手册第 8 节，原样照录。）

```bash
source ~/metrix-vars.sh && cd "$REPO"
mkdir -p metrix/sandbox/sb16/results/command_output
for f in env.txt fetch.txt sb16_pre.txt sb16_git.txt sb16_run.txt sb16_run.end; do { $PY -c "import sys; sys.stdout.buffer.write('SANDBOX：不是证据\n'.encode())"; cat "$WORK/command_output/$f"; } > "metrix/sandbox/sb16/results/command_output/${f%.txt}.txt"; done
ls -la metrix/sandbox/sb16/results metrix/sandbox/sb16/results/command_output
git add metrix/sandbox/sb16/results/sb16_result.json metrix/sandbox/sb16/results/sb16_summary.md metrix/sandbox/sb16/results/command_output/env.txt metrix/sandbox/sb16/results/command_output/fetch.txt metrix/sandbox/sb16/results/command_output/sb16_pre.txt metrix/sandbox/sb16/results/command_output/sb16_git.txt metrix/sandbox/sb16/results/command_output/sb16_run.txt metrix/sandbox/sb16/results/command_output/sb16_run.end.txt
git diff --cached --stat
git commit -m "metrix: SB16 results on the A100 (SANDBOX, not evidence)"
git push origin metrix-e2
git status --short; git log --oneline -1; git rev-parse HEAD origin/metrix-e2
```

核对：`git diff --cached --stat` 只列出上面八个路径；结果文件不存在时（第 7 节 `exit=1` 的早期停止），从 `git add` 中去掉 `sb16_result.json` 与 `sb16_summary.md` 两项再提交命令输出，然后停下报告 Owner。`git push` 只做普通推送，不 force push，不推送标签，不经 PR；最后两行相同。push 因远端有新提交被拒时：

```bash
cd ~/OpenMythos && git pull --no-rebase origin metrix-e2 && git push origin metrix-e2 && git rev-parse HEAD origin/metrix-e2
```

仍失败则停下报告 Owner。

复核（CPU，只读，不提交）：

```bash
source ~/metrix-vars.sh && cd "$REPO" && { date -u; $PY metrix/sandbox/sb16/sb16_analysis.py metrix/sandbox/sb16/results/sb16_result.json; echo "exit=$?"; } 2>&1 | tail -4
```

预期：`analysis recomputed from ...: equal to the stored one`、`for_sb17 recomputed: equal to the stored one`、`RESULT: PASS`、`exit=0`。

**之后（SB16 手册第 9 节）**：SB16 的退出码不为 0，或有种子为 REPLAY_MISMATCH / CUT / NOT_RUN 时，先报告 Owner，由 Owner 决定是否做 SB17（SB17 照常可以运行）。SB16 结束后不得删除或移动 `$WORK/sb16`。报告 Owner 的内容同 SB16 手册第 9 节。

## 9. SB17：开始前的核对

（SB17 手册第 1 节；第一块原样照录，第二块是替换后的运行提交核对，与第 6 节相同。）

```bash
source ~/metrix-vars.sh && cd "$REPO"
git config user.name "leotree2020"
git config user.email "useki303@gmail.com"
{ date -u; hostname; git config user.name; git config user.email; nvidia-smi --query-gpu=name,memory.used,memory.total,driver_version --format=csv; free -g; df -h / "$WORK"; git branch --show-current; git status --short; git log --oneline -3; git fetch origin metrix-e2 && git rev-parse HEAD origin/metrix-e2; git log --oneline -1 -- metrix/sandbox/sb16/results/sb16_result.json; sha256sum metrix/sandbox/sb16/results/sb16_result.json; $PY -c "import json; r = json.load(open('metrix/sandbox/sb16/results/sb16_result.json', encoding='utf-8')); print('SB16 host', r['host'], 'device', r['device']['name'], 'exit', r['exit_code']); print('\n'.join('DIRECT %s %s missing=%s' % (s, e['status'], e['missing']) for s, e in sorted(r['for_sb17']['seeds'].items())))"; ls -d "$WORK/sb16" "$WORK/sb17" 2>&1; ls -la metrix/sandbox/sb17/results 2>&1; } 2>&1 | tee "$WORK/command_output/sb17_pre.txt"
```

核对：第二行的主机名与 `SB16 host` 一行的相同；第三、四行为 `leotree2020` 与 `useki303@gmail.com`；GPU 名称与 `SB16 host` 一行的 device 相同，memory.used 接近 0；分支 `metrix-e2`；`git status --short` 没有输出；`git log --oneline -3` 的第一行是 `metrix: SB16 results on the A100 (SANDBOX, not evidence)`；`rev-parse` 的两行相同；`git log -- ...sb16_result.json` 一行即上面的 SB16 结果提交；`DIRECT 101 DONE missing=False` 与 `DIRECT 202 DONE missing=False`（不是时照常运行 SB17，并在报告中写明）；`/root/metrix-run/work/sb16` 存在（不得删除或移动），`ls: cannot access '/root/metrix-run/work/sb17': No such file or directory`；`metrix/sandbox/sb17/results` 不存在。有一项不符：停下报告 Owner。

运行提交的核对（替换版，命令与第 6 节相同；四项预期值相同：`run_commit=618c4fd8c5ac3037f158a4475749a8fb244d9e80`、`ancestor=0`、`other_paths=1`、`code_changed=0`；`git diff --name-only` 这时还列出 SB16 的结果路径，都在允许范围之内）：

```bash
source ~/metrix-vars.sh && cd "$REPO"
RUN_COMMIT=$(git rev-list -1 HEAD -- metrix/sandbox/sb16 metrix/sandbox/sb17 ':!metrix/sandbox/sb16/results' ':!metrix/sandbox/sb17/results' ':!metrix/sandbox/sb16/acceptance' ':!metrix/sandbox/sb17/acceptance' ':!metrix/sandbox/sb16/RUN_ON_A100.md' ':!metrix/sandbox/sb17/RUN_ON_A100.md' ':!metrix/sandbox/sb16/OWNER_RUN_APPROVAL.md' ':!metrix/sandbox/sb17/OWNER_RUN_APPROVAL.md')
{ date -u; echo "run_commit=$RUN_COMMIT"; git merge-base --is-ancestor "$RUN_COMMIT" HEAD; echo "ancestor=$?"; git diff --name-only "$RUN_COMMIT" HEAD; git diff --name-only "$RUN_COMMIT" HEAD | grep -v -E '^metrix/sandbox/(sb1[67]/(results/|acceptance/|RUN_ON_A100\.md$|OWNER_RUN_APPROVAL\.md$)|sb18/)'; echo "other_paths=$?"; git diff --quiet "$RUN_COMMIT" HEAD -- metrix/sandbox/sb16 metrix/sandbox/sb17 ':!metrix/sandbox/sb16/results' ':!metrix/sandbox/sb17/results' ':!metrix/sandbox/sb16/acceptance' ':!metrix/sandbox/sb17/acceptance' ':!metrix/sandbox/sb16/RUN_ON_A100.md' ':!metrix/sandbox/sb17/RUN_ON_A100.md' ':!metrix/sandbox/sb16/OWNER_RUN_APPROVAL.md' ':!metrix/sandbox/sb17/OWNER_RUN_APPROVAL.md'; echo "code_changed=$?"; } 2>&1 | tee "$WORK/command_output/sb17_git.txt"
```

有一项不符：停下报告 Owner。

## 10. SB17 运行（长命令 `sb17_run`）

（SB17 手册第 2 节，原样照录；`run_sb17.py` 依次做什么、退出码的含义见那里。）

```bash
source ~/metrix-vars.sh && cd "$REPO"
cat > "$WORK/command_output/sb17_run.sh" <<'EOF'
set -o pipefail; source ~/metrix-vars.sh && cd "$REPO" || exit 1
{ $PY metrix/sandbox/sb17/run_sb17.py --inputs "$INPUTS" --work "$WORK/sb17"; echo "exit=$?"; date -u; } 2>&1 | tee "$WORK/command_output/sb17_run.txt"
EOF
tmux new-window -n sb17_run "bash $WORK/command_output/sb17_run.sh; echo exit=\$? >> $WORK/command_output/sb17_run.end"
```

`sb17_run.end` 的预期为 `exit=0`；`run_sb17.py` 自己的退出码是 `sb17_run.txt` 倒数第二行的 `exit=`。`.end` 出现后再继续。不论退出码，只要结果文件存在，就做第 11 节的提交；不重跑。

## 11. SB17 提交与推送（只 `git add` `metrix/sandbox/sb17/results/` 下的明确路径）

（SB17 手册第 3 节，原样照录。）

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

核对：`git diff --cached --stat` 只列出上面六个路径；`head -1` 打印的两行分别以 `{"label": "SANDBOX：不是证据", "verdict": "` 与 `SANDBOX：不是证据 · 判定：` 开头，判定词相同。结果文件不存在时，从 `git add` 中去掉 `sb17_result.json` 与 `sb17_summary.md` 两项再提交命令输出，然后停下报告 Owner。`git push` 只做普通推送；最后两行相同。push 因远端有新提交被拒时：`git pull --no-rebase origin metrix-e2` 之后再 push 一次，仍失败则停下报告 Owner。

复核（CPU，只读，不提交）：

```bash
source ~/metrix-vars.sh && cd "$REPO" && { date -u; $PY metrix/sandbox/sb17/sb17_analysis.py metrix/sandbox/sb17/results/sb17_result.json; echo "exit=$?"; } 2>&1 | tail -5
```

预期：`verdict recomputed: 判定词 (stored: 同一判定词)`、`analysis recomputed from ...: equal to the stored one`、`RESULT: PASS`、`exit=0`。

**之后（SB17 手册第 4 节）**：报告 Owner 的内容同 SB17 手册第 4 节。`$WORK/sb16`、`$WORK/sb17` 不删除、不移动。

**SB16 或 SB17 的手册要求停下报告 Owner 时**（例如 SB16 没有结果文件，SB17 就没有运行），照它停下；Owner 决定继续之后，SB18 照常可以运行：SB18 不因 SB16、SB17 的结果缺失或不可用而拒绝运行，依赖它们的比较记为缺失（第 0 节）。

## 12. SB18：开始前的核对

```bash
source ~/metrix-vars.sh && cd "$REPO"
git config user.name "leotree2020"
git config user.email "useki303@gmail.com"
{ date -u; hostname; git config user.name; git config user.email; nvidia-smi --query-gpu=name,memory.used,memory.total,driver_version --format=csv; free -g; df -h / "$WORK"; git branch --show-current; git status --short; git log --oneline -4; git fetch origin metrix-e2 && git rev-parse HEAD origin/metrix-e2; for f in metrix/sandbox/sb16/results/sb16_result.json metrix/sandbox/sb17/results/sb17_result.json; do git log --oneline -1 -- "$f"; sha256sum "$f"; $PY -c "import json, sys; r = json.load(open(sys.argv[1], encoding='utf-8')); print(sys.argv[1], 'host', r['host'], 'device', r['device']['name'], 'exit', r['exit_code'], 'verdict', r.get('verdict'), 'units', [(u['name'], u['status']) for u in r['units']])" "$f"; done; ls -d "$WORK/sb16" "$WORK/sb17" "$WORK/sb18" 2>&1; ls -la metrix/sandbox/sb18/results 2>&1; } 2>&1 | tee "$WORK/command_output/sb18_pre.txt"
```

核对：第二行的主机名与两行 `... host` 的相同；第三、四行为 `leotree2020` 与 `useki303@gmail.com`；GPU 名称与两行的 device 相同，memory.used 接近 0；分支 `metrix-e2`；`git status --short` 没有输出；`git log --oneline -4` 的第一行是 `metrix: SB17 results on the A100 (SANDBOX, not evidence)`；`rev-parse` 的两行相同；两个结果文件各有一行提交（即第 8、11 节的结果提交）与一行 sha256；`/root/metrix-run/work/sb16` 与 `/root/metrix-run/work/sb17` 存在（不得删除或移动），`ls: cannot access '/root/metrix-run/work/sb18': No such file or directory`；`metrix/sandbox/sb18/results` 不存在。有一项不符：停下报告 Owner。例外：SB16 或 SB17 的结果文件不存在（Owner 已决定继续，第 11 节末）时，那两行是 `No such file or directory` 的错误，照常继续，在报告中写明。

**SB18 运行提交的核对（按内容）**。四项预期值：

1. `run_commit=852a518ba3dba365a0c7ae552bdc32ea42e51ec8`
2. `ancestor=0`
3. `other_paths=1`（`git diff --name-only` 这时列出本文件、`metrix/sandbox/sb18/acceptance/` 下的两个新文件与 SB16、SB17 的结果路径；`grep -v` 不打印任何路径）
4. `code_changed=0`（`metrix/sandbox/sb18` 的代码、测试、冒烟输出自运行提交以来没有改动）

```bash
source ~/metrix-vars.sh && cd "$REPO"
RUN_COMMIT=$(git rev-list -1 HEAD -- metrix/sandbox/sb18 ':!metrix/sandbox/sb18/results' ':!metrix/sandbox/sb18/acceptance' ':!metrix/sandbox/sb18/RUN_ON_A100.md' ':!metrix/sandbox/sb18/OWNER_RUN_APPROVAL.md')
{ date -u; echo "run_commit=$RUN_COMMIT"; git merge-base --is-ancestor "$RUN_COMMIT" HEAD; echo "ancestor=$?"; git diff --name-only "$RUN_COMMIT" HEAD; git diff --name-only "$RUN_COMMIT" HEAD | grep -v -E '^metrix/sandbox/sb1[678]/(results/|acceptance/|RUN_ON_A100\.md$|OWNER_RUN_APPROVAL\.md$)'; echo "other_paths=$?"; git diff --quiet "$RUN_COMMIT" HEAD -- metrix/sandbox/sb18 ':!metrix/sandbox/sb18/results' ':!metrix/sandbox/sb18/acceptance' ':!metrix/sandbox/sb18/RUN_ON_A100.md' ':!metrix/sandbox/sb18/OWNER_RUN_APPROVAL.md'; echo "code_changed=$?"; } 2>&1 | tee "$WORK/command_output/sb18_git.txt"
```

有一项不符：停下报告 Owner。

## 13. SB18 运行（长命令 `sb18_run`）

在 tmux 的单独窗口中运行，写结束标记；运行结束后打印改写材料文件的 sha256（应等于结果文件中 `units[0].materials.sha256`）：

```bash
source ~/metrix-vars.sh && cd "$REPO"
cat > "$WORK/command_output/sb18_run.sh" <<'EOF'
set -o pipefail; source ~/metrix-vars.sh && cd "$REPO" || exit 1
{ $PY metrix/sandbox/sb18/run_sb18.py --inputs "$INPUTS" --work "$WORK/sb18"; echo "exit=$?"; date -u; sha256sum "$WORK/sb18/sb18_materials.json"; ls -la "$WORK/sb18"; } 2>&1 | tee "$WORK/command_output/sb18_run.txt"
EOF
tmux new-window -n sb18_run "bash $WORK/command_output/sb18_run.sh; echo exit=\$? >> $WORK/command_output/sb18_run.end"
```

`run_sb18.py` 依次：装上 TEST 守卫；核对 Owner 消息已入库；读取 E2B 的冻结文件与合同，核对计划（SB17 的计划；单元顺序 = 估算的顺序；过滤的数字 8、8、5、40、3）；确定性设置；设备检查；在 `$WORK/sb18/data` 生成非 TEST 数据并核对哈希；核对输入哈希；`$WORK/sb18/sb18_materials.json` 已存在则拒绝；读取并核对 SB16、SB17 的结果（第 0 节；日志各一行 `SB16's result ...: usable (...)` 或 `NOT USABLE: 原因 -- its comparisons are missing`）；读 SB4 的 N 参照；GPU 时钟开始；3 个单元依次进行。每个单元结束后重写一次 `metrix/sandbox/sb18/results/sb18_result.json` 与 `sb18_summary.md`（前两行为两个判定词）；GPU 时钟停止之后，在 CPU 上算区间，再写一次。

进度：`tmux select-window -t sb18_run`，或 `tail -5 "$WORK/command_output/sb18_run.txt"`。生成结束时一行 `materials: ..., sha256 ..., kept per fact min / median / max, total; facts with 0, with < 3`；训练中每次检查一行 `PARA-101 step 6 check (every 6 steps): Acq1 ..., Acq2 ...`；训练结束一行 `... N sentences, M of them paraphrases`。

`sb18_run.end` 的预期为 `exit=0`；`run_sb18.py` 自己的退出码在 `sb18_run.txt` 的 `exit=` 一行（其后是日期、材料文件的 sha256 与 `$WORK/sb18` 的列表）：

| 值 | 含义 | 结果文件 |
|---|---|---|
| `exit=0` | 3 个单元做完，或按时间规则正常结束（`end_reason` 写明；CUT / NOT_RUN 的单元在表中标出） | 已写出（前两行为判定词） |
| `exit=3` | 显存规则停止 | 已写出 |
| `exit=4` | 看门狗结束进程（62 分钟仍未停止） | 只有上一个单元结束时写出的部分 |
| `exit=1` | 其他停止（`REFUSED: ...` 为开始前的拒绝，不写结果文件；其余 `end_reason` 与 `traceback` 写明） | 视停止位置 |

`.end` 出现后再继续。不论退出码，只要结果文件存在，就做第 14 节的提交；不重跑（是否重跑由 Owner 决定）。材料文件不存在（生成之前停止）时 `sha256sum` 一行是错误，照常提交。

## 14. SB18 提交与推送（只 `git add` `metrix/sandbox/sb18/results/` 下的明确路径）

```bash
source ~/metrix-vars.sh && cd "$REPO"
mkdir -p metrix/sandbox/sb18/results/command_output
for f in sb18_pre.txt sb18_git.txt sb18_run.txt sb18_run.end; do { $PY -c "import sys; sys.stdout.buffer.write('SANDBOX：不是证据\n'.encode())"; cat "$WORK/command_output/$f"; } > "metrix/sandbox/sb18/results/command_output/${f%.txt}.txt"; done
ls -la metrix/sandbox/sb18/results metrix/sandbox/sb18/results/command_output
head -2 metrix/sandbox/sb18/results/sb18_result.json metrix/sandbox/sb18/results/sb18_summary.md
git add metrix/sandbox/sb18/results/sb18_result.json metrix/sandbox/sb18/results/sb18_summary.md metrix/sandbox/sb18/results/command_output/sb18_pre.txt metrix/sandbox/sb18/results/command_output/sb18_git.txt metrix/sandbox/sb18/results/command_output/sb18_run.txt metrix/sandbox/sb18/results/command_output/sb18_run.end.txt
git diff --cached --stat
git commit -m "metrix: SB18 results on the A100 (SANDBOX, not evidence)"
git push origin metrix-e2
git status --short; git log --oneline -1; git rev-parse HEAD origin/metrix-e2
```

核对：`git diff --cached --stat` 只列出上面六个路径（改写材料文件不提交）；`head -2` 打印的四行：结果文件以 `{"label": "SANDBOX：不是证据", "verdict": "` 与 ` "verdict_vs_direct": "VS_DIRECT_` 开头，摘要以 `SANDBOX：不是证据 · 判定：` 与 `对照 DIRECT 的判定：VS_DIRECT_` 开头，两个文件的判定词相同（`PARA_BETTER`、`PARA_WORSE`、`PARA_MIXED`、`PARA_SAME`、`INVALID` 之一，第二行再加前缀 `VS_DIRECT_`）。结果文件不存在时，从 `git add` 中去掉 `sb18_result.json` 与 `sb18_summary.md` 两项再提交命令输出，然后停下报告 Owner。`git push` 只做普通推送，不 force push，不推送标签，不经 PR；最后两行相同。push 因远端有新提交被拒时：`git pull --no-rebase origin metrix-e2` 之后再 push 一次，仍失败则停下报告 Owner。

复核（CPU，只读，不提交；从结果文件重算分析与两个判定，核对前两行，并核对它读的 SB16、SB17 结果的 sha256）：

```bash
source ~/metrix-vars.sh && cd "$REPO" && { date -u; $PY metrix/sandbox/sb18/sb18_analysis.py metrix/sandbox/sb18/results/sb18_result.json; echo "exit=$?"; } 2>&1 | tail -7
```

预期：`first line: ...`、`second line: ...`、`verdict recomputed: 判定词 (stored: 同一判定词)`、`verdict against DIRECT recomputed: ...`、`analysis recomputed from ...: equal to the stored one`、`RESULT: PASS`、`exit=0`。

## 15. 之后

- 报告 Owner：SB18 结果的提交号；两个判定词（前两行）与 `sb18_summary.md` 的判定表（每一项的数值、噪声线 / 门槛、判读；PARA_WORSE 的成立项、PARA_BETTER 的成立项或缺失的项）；三种做法的训练步数与句数；DIRECT、CONS、PARA 两个种子的全部尺子与区间；两个种子的平均；按 DEV 模板分列的准确率（重点 capital.DEV.2、founder.DEV.1、river.DEV.2）；改写材料（保留句数的分布、保留 0 句与少于 3 句的事实数、各规则剔除的句数、生成时间、材料文件的 sha256）；PARA 每个种子的结果（REACHED / COARSE_JUMP / NEVER）、转为每 3 步检查的步数、停止步数、读到改写句的次数；SB16、SB17 的记录是否可用（不可用时的原因）；`end_reason`、GPU 秒数、设备全名与主机名（三次相同）；`test_guard_refused`（应为空）。
- 不提交：模型权重、`$WORK` 下的数据目录与改写材料文件。机器上的文件不删除（删除需 Owner 指令）；`$WORK`、`$INPUTS`、`$VENV` 下的任何文件不删除、不移动。是否终止（Terminate）机器由 Owner 决定。
