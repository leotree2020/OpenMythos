SANDBOX：不是证据

# SKEL-2 · 在租用的 A100 上执行的命令（RUN_ON_A100_2.md）

依据：`metrix/skeleton/OWNER_MESSAGE_2.md`（Owner 2026-12-21 11:41 JST 决定、发出即批准的 SKEL-2 准备任务：模块形式由 LoRA 改为全参数差量）与 `metrix/skeleton/OWNER_MESSAGE_2_RULING.md`（差量的定义裁决为 int32 位模式之差）；`metrix/CLAUDE.md` 第 11 节 b 款（SANDBOX）与第 12 节；`metrix/skeleton/RUN_ON_A100_1B.md`（第 1–5 节的安装与下载步骤照录，路径名改为 skel2；按内容核对运行提交的办法照用，允许路径多三项）。

本文件不是租卡的批准：租用 GPU 由 Owner 决定（`metrix/CLAUDE.md` 第 7 节）。SKEL-2 的结果不参与任何 Gate，不进入任何正式结论。

分工：第 1 节由 Owner 在新机器上粘贴；第 2–9 节可交给机器上的 Executor（Claude Code），Owner 也可以照原文粘贴。命令不含需要替换的占位符。顺序：开机、环境、下载、核对、运行（一次）、复核、提交。

## 0. 前提、读什么、怎样判定、要多久

- **Owner 消息**：`metrix/skeleton/OWNER_MESSAGE_2.md`（提交 f0db1f29）与 `metrix/skeleton/OWNER_MESSAGE_2_RULING.md`（提交 cec394af）已提交并推送到 `metrix-e2`。`run_skel2.py` 开始时核对：工作区中的这两个文件与 `HEAD`、`origin/metrix-e2` 中的完全相同，否则拒绝运行（第 11 节 b 款）。Owner 的运行消息由 Executor 存为 `metrix/skeleton/OWNER_RUN_APPROVAL_2.md` 并在任何 GPU 操作之前提交（第 6 节）。
- **运行所用的提交**：`73808c22cfca3f354c615f35c1a347b126fbd0c5`。核对按内容进行（第 6 节的第三块命令，四项预期值写在那里），不看 `git log` 的第一行：运行提交之后允许有只改动 `metrix/skeleton/` 下的 `results/`（含 `results/2/`）、`acceptance/`、`RUN_ON_A100.md`、`OWNER_RUN_APPROVAL.md`、`RUN_ON_A100_1B.md`、`OWNER_RUN_APPROVAL_1B.md`、`RUN_ON_A100_2.md`、`OWNER_RUN_APPROVAL_2.md` 的提交（本文件在运行提交之后的一个提交中入库，所以它不算运行代码）。`run_skel2.py` 把运行时的提交号与每个脚本的 sha256 写进结果文件（`code_commit`、`code_sha256`），并核对 SB16 运行时记录的那些代码的 sha256 与现在的完全相同，否则拒绝运行。
- **做什么**（一次运行，一个 60 分钟的 GPU 时钟，三个单元 `DELTA-101`、`DELTA-202`、`MODES`）：每个种子用 SB16 的重放代码把 DIRECT（全参数，E2B 的 F-rep4）从 N 重放到 SB16 记录的停止步（种子 101：65 + 66 步；种子 202：67 + 63 步；不做检查）；两批打分与 SB16 的终点打分核对；求训练后权重与 N 的位模式差量并存为 `$WORK/skel2/modules/` 下的 `DELTA-101.pt`、`DELTA-202.pt`；摘下，核对 `state_sha256` 等于 N；重新读文件并挂上，核对 `state_sha256` 等于训练后；挂上状态下做 E2B 的完整 DEV 评测，与 SB16 的评测记录核对；关闭（摘下），再核对等于 N。四把尺子不重测（摘要引用 SB16 对同一模型的数值）。`MODES` 与 SKEL-1 相同（`mode=base`、`mode=rag` 的 DEV-QA 与 E2B 记录核对；只报告）。
- **判定**（写死在 `skel2_analysis.py`；结果文件与摘要的第一行给出判定词）：每个种子四项——(1) 重放后两批的 Acq1、Acq2、逐事实得分与 SB16 相同；(2) 摘下后 `state_sha256` 等于 N；(3) 重新加载差量并挂上后 `state_sha256` 等于训练后；(4) 挂上状态下完整 DEV 评测的 Acq1、Acq2、逐事实得分等于 SB16。两个种子的四项都成立：`DELTA_OK`；任一项不成立：`DELTA_FAIL`（列出项；重放不同的种子记为 `REPLAY_MISMATCH` 并就此停止）；没有不成立的项而有没做完的项：`INVALID`。
- **预期的哈希**（来自已入库的记录；运行时重算）：N 的 `state_sha256` 为 `ecf6f12a3a3e32e4dd2a9e60957807efc5e32ab1f3d0daeaec4173ba40b781be`（E2B 的 N 记录；不符即停止）。SB16 重放后记录的 `state_sha256`：种子 101 为 `6fdc7fcd73f91540f162aa732cc712e0c87920fa35c00472c0574a225a5b9f11`，种子 202 为 `b6c93a7a53c48c1f44a5484de119b065c3a41c30f1c8c62a48ad57ba6b94310d`；本次训练后的哈希是否与之相同写在摘要「state_sha256」表的「训练后 = SB16 重放的记录」一列，**只报告，不进入判定**（在同一型号的卡上预期相同：推算，依据是 SB16 的重放与 E2B 的记录相同）。
- **机器**：单张 NVIDIA A100 80GB，用 E2B 的设备检查，不符即拒绝运行。**建议租 A100 80GB PCIe**：要对照的 SB16（DIRECT）、N 的参照与 E2B 的记录都是在 `NVIDIA A100 80GB PCIe` 上跑的；在别的 A100 型号上重放的得分可能与 SB16 不逐位相同（没有实测），那样判定会是 `DELTA_FAIL`（`REPLAY_MISMATCH`）而不说明差量本身有问题。`nvidia-smi` 的 CUDA Version >= 13.0；能访问 github.com、raw.githubusercontent.com、huggingface.co、pypi.org / files.pythonhosted.org。内存 >= 32 GB（差量张量在 CPU 内存里约 6.9 GB，同一时刻只有一份；推算）。运行期间不得 Stop。
- **磁盘**：约 11 GB 输入 + 一份 E2B 非 TEST 数据目录（`$WORK/skel2/data`）+ 两个差量文件各约 6.9 GB（每值 4 字节，与 E2B 的 float32 checkpoint 6,882,432,207 字节相当；推算，确切字节数由运行记录），合计约 13.8 GB。`run_skel2.py` 在 `$WORK/skel2` 所在分区可用空间小于 14764864414 字节（2 × 6,882,432,207 + 10^9）时拒绝开始；`owner_setup_a100.sh` 检查根分区可用 >= 300 GB；第 6 节核对 `$WORK` 可用 >= 30G。
- **只读记录**（sha256 为本文件写成时的值；运行时重新计算，写进结果文件）：

| 记录 | 用途 | sha256 |
|---|---|---|
| `metrix/sandbox/sb16/results/sb16_result.json` | DIRECT 两个种子的停止步、终点打分、重放后的 state_sha256、完整 DEV 评测、尺子与代码哈希 | `6c5a907e0954246bcca56e73cbf7df05d7dd3326839e7a8f1b0c314fca9b4de1` |
| `metrix/e2b/results/n_dev_record.json` | N 的 state_sha256 与 DEV 值（`mode=base` 的参照） | `676ec219d61578d6dc5f05b2fe1addce3a516eab87deb7035f75524b3edee716` |
| `metrix/sandbox/sb4/results/sb4_result.json` | N 的 D2'、GSM8K、IFEval 参照（只用于核对尺子与 SB16 的相同；不重测） | `f22df19e51c629f3a4839241a1e59491e344d8053f6a5c043385b29d3bd80d79` |
| `metrix/e2b/results/rag_dev_record.json` | `mode=rag` 的参照（TEST 守卫只多放行这一个 DEV 文件） | `dc9ea321138423c381d4f4377f9c0b8c6c989c9f5f9eddcf9fd8c51a0390701f` |

- **TEST**：下载命令只下载非 TEST 输入；`run_skel2.py` 只生成 TRAIN 与 DEV 文件，只评测 DEV。入口先装上 SB4 的 TEST 守卫，被拒绝的路径写进结果文件的 `test_guard_refused`（应为空）。
- **显存**（实测：SB16 的 `memory_peaks`，同一条训练与评测代码）：训练步 36.7 GB，完整评测 32.6 GB。规则线 0.80 × 85.1 GB = 68.1 GB。SKEL-2 新增的路径：求差时 GPU 上同时有训练后的模型与第二个 N，约 16.5 GB（推算），低于训练峰值。
- **时间**（`skel2_estimate.py` 的输出 `metrix/skeleton/acceptance/2/estimate_stdout.txt`）：GPU 时间由脚本限制（累计 55 分钟起不再开始新的单元；任何操作按同类已测最大耗时 × 1.5 预计会在 60 分钟之后结束则不开始，当前单元记为 CUT；看门狗在 62 分钟结束进程）。**实测**（A100 80GB PCIe）：SB16 的加载 3.2 秒、N 的哈希核对 13.4 秒、训练步均值 0.21 秒、终点打分 15.3 秒、`state_sha256` 13.6 秒、完整评测 111 秒；E2B 的 checkpoint 保存 18 秒、读回 20 秒；SKEL-1 的 `mode=base` / `mode=rag` DEV-QA 20 / 55 秒。**推算**：差量的求差、保存、读回、挂摘（没有在真实模型上做过；按上面的实测折算）。

| 算法 | 依据 | DELTA-101 | DELTA-202 | MODES | 合计 |
|---|---|---|---|---|---|
| MEAN | 每类操作取实测均值（差量的操作为推算） | 355 秒 | 341 秒 | 78 秒 | 约 12.9 分钟 |
| MAX | 每类操作取实测最大值 | 440 秒 | 426 秒 | 112 秒 | 约 16.3 分钟 |
| 消息 B4 的字面 | SB16 整次运行的 855 秒（含 SKEL-2 不重测的 D2'、GSM8K、IFEval；上界）+ 每个种子新增的操作 + MODES | — | — | — | 约 21.2 分钟 |

  结论：两个种子加 MODES 在一次 60 分钟的运行里做得完（三种算法都远低于 55 分钟）。另加环境安装与下载（约 1.5–2 小时）与运行开始时的数据生成（CPU，在 GPU 时钟开始之前）。

## 1. 开机（Owner）

在新开机器的终端中粘贴一次下面这一行。它从 `metrix-e2` 分支下载 `metrix/e1-v1b/scripts/owner_setup_a100.sh`（本任务未改动；sha256 `83caf2f505ee51685ce7b96cf76c0e3b8dfab02976ef81bfc250d111ebdfb6fc`），打印 sha256，再以文件运行：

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

(3) 进入 tmux；之后可在 tmux 中启动 Claude Code（`cd ~/OpenMythos && claude`），把第 2–9 节交给 Executor：

```bash
source ~/.bashrc
tmux new -s metrix
```

## 2. 变量文件与环境记录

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
{ date -u; sha256sum ~/owner_setup_a100.sh "$REPO/metrix/e1-v1b/scripts/owner_setup_a100.sh"; git -C "$REPO" branch --show-current; git -C "$REPO" rev-parse HEAD; git -C "$REPO" config user.name; ls -d "$WORK/skel2" 2>&1; } 2>&1 | tee -a "$E"
```

核对：CUDA Version >= 13.0、NVIDIA A100 80GB（建议 PCIe，第 0 节）、根分区可用 >= 300 GB、`free -g` 的 total >= 32；两个脚本的 sha256 相同（`83caf2f5`开头）；分支为 `metrix-e2`；user.name 为 `leotree2020`；最后一行是 `ls: cannot access '/root/metrix-run/work/skel2': No such file or directory`（已存在则停下报告 Owner）。`~` 不是 `/root` 时停下报告 Owner。

## 3. Python 与依赖（同 SKEL-1 手册第 3 节）

三条长命令，依次发送（上一条的核对通过之后再发下一条）：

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

```bash
source ~/metrix-vars.sh && { date -u; $PY -c "import torch, socket; print(torch.__version__, torch.version.cuda, torch.cuda.is_available(), torch.cuda.get_device_name(0), torch.cuda.get_device_properties(0).total_memory, socket.gethostname())"; } 2>&1 | tee -a "$E"
```

核对：第三项为 `True`；设备名为 A100 80GB（与 SB16 的 `NVIDIA A100 80GB PCIe` 是否相同记下来，报告时写明）。

## 5. 输入下载（只下载非 TEST 输入）

五条长命令，依次发送；每条的预期：退出码 0，最后一行 `RESULT: PASS`（第 2、3 条是 E2B 的命令，打印文件的 sha256）。Dolly 不被 SKEL-2 使用，但共用的准备代码（`run_sb6.common_setup`）核对它的哈希，所以照 SB6 下载。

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

核对：`fetch.txt` 中 `sb3_fetch` 一段有 `not downloaded: d2_test_source (SB3 reads no TEST)`；`sb4_fetch` 一段有 8 行 `= SB4 fixed value`；`sb6_fetch` 一段最后一行 `RESULT: PASS`。再列出下载的数据文件：只应有四个 parquet（anchor、`d2_source/all/validation-00000-of-00001.parquet`、`qa_source/all/dev-00000-of-00001.parquet`、`gsm8k_source/main/train-00000-of-00001.parquet`）、IFEval 的 `ifeval_input_data.jsonl` 与一个 Dolly 文件：

```bash
source ~/metrix-vars.sh && { date -u; find "$INPUTS" -name '*.parquet' -o -name '*.jsonl' | grep -v '/\.cache/'; du -sh "$INPUTS"; } 2>&1 | tee -a "$WORK/command_output/fetch.txt"
```

有一项不符：停下报告 Owner。

## 6. 开始前的核对

先把 Owner 的运行消息存为 `metrix/skeleton/OWNER_RUN_APPROVAL_2.md`（消息原文与收到时间 JST、UTC；格式同 `OWNER_RUN_APPROVAL.md`，前三行内含一行 `SANDBOX：不是证据`），由 Executor 写文件；然后只加这一个路径，提交并推送（在任何 GPU 操作之前）。Owner 自己粘贴命令、没有运行消息文件时跳过这一块：

```bash
cd ~/OpenMythos && head -3 metrix/skeleton/OWNER_RUN_APPROVAL_2.md
git add metrix/skeleton/OWNER_RUN_APPROVAL_2.md
git diff --cached --stat
git commit -m "metrix skeleton SKEL-2: Owner run approval for the A100 (SANDBOX: not evidence)"
git push origin metrix-e2
git status --short; git rev-parse HEAD origin/metrix-e2
```

核对：`git diff --cached --stat` 只列出这一个路径；最后两行相同。

```bash
source ~/metrix-vars.sh && cd "$REPO"
{ date -u; hostname; git config user.name; git config user.email; git branch --show-current; git status --short; git log --oneline -3; git fetch origin metrix-e2 && git rev-parse HEAD origin/metrix-e2; sha256sum metrix/sandbox/sb16/results/sb16_result.json metrix/e2b/results/n_dev_record.json metrix/skeleton/OWNER_MESSAGE_2.md metrix/skeleton/OWNER_MESSAGE_2_RULING.md; ls -d "$WORK/skel2" 2>&1; ls -la metrix/skeleton/results/2 2>&1; df -h "$WORK"; df --output=avail -B1 "$WORK"; free -g; nvidia-smi --query-gpu=name,memory.used,memory.total --format=csv; } 2>&1 | tee "$WORK/command_output/skel2_pre.txt"
```

核对：第三、四行为 `leotree2020` 与 `useki303@gmail.com`；分支 `metrix-e2`；`git status --short` 没有输出；`rev-parse` 的两行相同；`sha256sum` 的前两行依次以 `6c5a907e0954246b`、`676ec219d61578d6` 开头（第 0 节的表），后两行只作记录；`ls: cannot access '/root/metrix-run/work/skel2': No such file or directory`；`metrix/skeleton/results/2` 不存在；`df -h` 的 `$WORK` 一行可用 >= 30G，`df --output=avail -B1` 打印的字节数 >= 14764864414；`free -g` 的 total >= 32；GPU 的 memory.used 接近 0。`git log --oneline -3` 只作记录，不设预期。有一项不符：停下报告 Owner。

**运行所用提交的核对（按内容，不按 `git log` 的位置）**：`RUN_COMMIT` 是最后一个改动过 `metrix/skeleton` 目录中「结果、验收输出、三份手册与三份运行批准以外」任何文件的提交。四项预期值：

1. `run_commit=73808c22cfca3f354c615f35c1a347b126fbd0c5`
2. `ancestor=0`（`git merge-base --is-ancestor`：运行提交是 HEAD 的祖先）
3. `other_paths=1`（`git diff --name-only` 列出运行提交之后改动过的全部路径；紧接着的 `grep -v` 不打印任何路径：没有 `metrix/skeleton/` 下 `results/`（含 `results/2/`）、`acceptance/`、`RUN_ON_A100.md`、`OWNER_RUN_APPROVAL.md`、`RUN_ON_A100_1B.md`、`OWNER_RUN_APPROVAL_1B.md`、`RUN_ON_A100_2.md`、`OWNER_RUN_APPROVAL_2.md` 以外的路径）
4. `code_changed=0`（`metrix/skeleton` 的代码、配置、测试、冒烟输出自运行提交以来没有改动）

有一项不符：停下报告 Owner（例如 `other_paths=0`：运行提交之后有别处的改动推送到了 `metrix-e2`，先由 Owner 决定）。

```bash
source ~/metrix-vars.sh && cd "$REPO"
RUN_COMMIT=$(git rev-list -1 HEAD -- metrix/skeleton ':!metrix/skeleton/results' ':!metrix/skeleton/acceptance' ':!metrix/skeleton/RUN_ON_A100.md' ':!metrix/skeleton/OWNER_RUN_APPROVAL.md' ':!metrix/skeleton/RUN_ON_A100_1B.md' ':!metrix/skeleton/OWNER_RUN_APPROVAL_1B.md' ':!metrix/skeleton/RUN_ON_A100_2.md' ':!metrix/skeleton/OWNER_RUN_APPROVAL_2.md')
{ date -u; echo "run_commit=$RUN_COMMIT"; git merge-base --is-ancestor "$RUN_COMMIT" HEAD; echo "ancestor=$?"; git diff --name-only "$RUN_COMMIT" HEAD; git diff --name-only "$RUN_COMMIT" HEAD | grep -v -E '^metrix/skeleton/(results/2/|results/|acceptance/|RUN_ON_A100\.md$|OWNER_RUN_APPROVAL\.md$|RUN_ON_A100_1B\.md$|OWNER_RUN_APPROVAL_1B\.md$|RUN_ON_A100_2\.md$|OWNER_RUN_APPROVAL_2\.md$)'; echo "other_paths=$?"; git diff --quiet "$RUN_COMMIT" HEAD -- metrix/skeleton ':!metrix/skeleton/results' ':!metrix/skeleton/acceptance' ':!metrix/skeleton/RUN_ON_A100.md' ':!metrix/skeleton/OWNER_RUN_APPROVAL.md' ':!metrix/skeleton/RUN_ON_A100_1B.md' ':!metrix/skeleton/OWNER_RUN_APPROVAL_1B.md' ':!metrix/skeleton/RUN_ON_A100_2.md' ':!metrix/skeleton/OWNER_RUN_APPROVAL_2.md'; echo "code_changed=$?"; } 2>&1 | tee -a "$WORK/command_output/skel2_git.txt"
```

## 7. 运行（长命令 `skel2_run`；一个 60 分钟的 GPU 时钟）

在 tmux 的单独窗口中运行，写结束标记：

```bash
source ~/metrix-vars.sh && cd "$REPO"
cat > "$WORK/command_output/skel2_run.sh" <<'EOF'
set -o pipefail; source ~/metrix-vars.sh && cd "$REPO" || exit 1
{ $PY metrix/skeleton/run_skel2.py --inputs "$INPUTS" --work "$WORK/skel2"; echo "exit=$?"; date -u; } 2>&1 | tee "$WORK/command_output/skel2_run.txt"
EOF
tmux new-window -n skel2_run "bash $WORK/command_output/skel2_run.sh; echo exit=\$? >> $WORK/command_output/skel2_run.end"
```

`run_skel2.py` 依次：装上 TEST 守卫；核对两份 Owner 消息已入库；读取 E2B 的冻结文件与合同，核对计划；设备检查；在 `$WORK/skel2/data` 生成非 TEST 数据并核对哈希；核对输入哈希；核对磁盘可用空间；读取并核对 SB16 的结果（两个种子都须是 DONE 且重放相同）；GPU 时钟开始；`DELTA-101`、`DELTA-202`、`MODES`。每个单元结束后写 `metrix/skeleton/results/2/skel2_result.json` 与 `skel2_summary.md`。

进度：`tmux select-window -t skel2_run`，或 `tail -5 "$WORK/command_output/skel2_run.txt"`。运行输出中应依次出现（时间戳之后）：`difference: kind delta_bits;` 一行；每个种子 `DELTA-101: after 65 + 66 steps:`（种子 202 为 `67 + 63`）一行以 `EQUAL` 结尾、`difference saved:` 一行、`hung on:` 一行、`DELTA-101: DONE;` 一行；最后 `verdict: DELTA_OK`。

`skel2_run.end` 的预期为 `exit=0`（包装命令的退出码）；`run_skel2.py` 自己的退出码是 `skel2_run.txt` 倒数第二行的 `exit=`：

| 值 | 含义 | 结果文件 |
|---|---|---|
| `exit=0` | 全部单元做完，或按时间规则正常结束（`end_reason` 写明；REPLAY_MISMATCH / CHECK_FAILED / CUT / NOT_RUN 的单元在摘要中标出，判定为 `DELTA_FAIL` 或 `INVALID`） | 已写出（第一行为判定词） |
| `exit=3` | 显存规则停止（某次操作的 max_memory_reserved > 0.80 × 总显存） | 已写出 |
| `exit=4` | 看门狗结束进程（GPU 时钟 62 分钟仍未停止：卡死） | 只有上一个单元结束时写出的部分 |
| `exit=1` | 其他停止（`end_reason` 与 `traceback` 写明；GPU 时钟开始之前停止时——含 `REFUSED:`——不写结果文件，只有运行输出） | 视停止位置 |

`.end` 出现后再继续。不论退出码与判定词，只要结果文件存在，就做第 8 节的提交；不重跑（是否重跑由 Owner 决定）。**不得删除或移动 `$WORK/skel2`**（差量文件在 `$WORK/skel2/modules/` 下）。

## 8. 复核、提交与推送（只 `git add` `metrix/skeleton/results/2/` 下的明确路径）

命令输出复制到 `results/2/command_output/`，每个复制件开头加一行 `SANDBOX：不是证据`（标签由 Python 写出）：

```bash
source ~/metrix-vars.sh && cd "$REPO"
{ date -u; $PY metrix/skeleton/skel2_analysis.py metrix/skeleton/results/2/skel2_result.json; echo "exit=$?"; } 2>&1 | tee "$WORK/command_output/skel2_recompute.txt"
{ date -u; hostname; find "$WORK/skel2/modules" -name 'DELTA-*.pt' -exec ls -l {} + ; find "$WORK/skel2/modules" -name 'DELTA-*.pt' -exec sha256sum {} + ; df -h "$WORK"; } 2>&1 | tee "$WORK/command_output/skel2_modules.txt"
mkdir -p metrix/skeleton/results/2/command_output
for f in env.txt fetch.txt skel2_pre.txt skel2_git.txt skel2_run.txt skel2_run.end skel2_recompute.txt skel2_modules.txt; do { $PY -c "import sys; sys.stdout.buffer.write('SANDBOX：不是证据\n'.encode())"; cat "$WORK/command_output/$f"; } > "metrix/skeleton/results/2/command_output/${f%.txt}.txt"; done
ls -la metrix/skeleton/results/2 metrix/skeleton/results/2/command_output
head -1 metrix/skeleton/results/2/skel2_result.json metrix/skeleton/results/2/skel2_summary.md
git status --short
git add metrix/skeleton/results/2/skel2_result.json metrix/skeleton/results/2/skel2_summary.md metrix/skeleton/results/2/command_output/env.txt metrix/skeleton/results/2/command_output/fetch.txt metrix/skeleton/results/2/command_output/skel2_pre.txt metrix/skeleton/results/2/command_output/skel2_git.txt metrix/skeleton/results/2/command_output/skel2_run.txt metrix/skeleton/results/2/command_output/skel2_run.end.txt metrix/skeleton/results/2/command_output/skel2_recompute.txt metrix/skeleton/results/2/command_output/skel2_modules.txt
git diff --cached --stat
git commit -m "metrix skeleton: SKEL-2 run on the A100 (SANDBOX, not evidence)"
git push origin metrix-e2
git status --short; git log --oneline -1; git rev-parse HEAD origin/metrix-e2
```

核对：`skel2_recompute.txt` 以 `exit=0` 结尾，其上有 `verdict recomputed: 判定词 (stored: 同一判定词)`、`analysis recomputed from` 一行以 `equal to the stored one` 结尾、`RESULT: PASS`。`skel2_modules.txt` 列出两个差量文件（`DELTA-101.pt`、`DELTA-202.pt`）的字节数与 sha256，与 `skel2_summary.md`「差量文件」表中的相同。`head -1` 打印的两行以 `{"label": "SANDBOX：不是证据", "verdict": "` 与 `SANDBOX：不是证据 · 判定：` 开头，判定词相同（`DELTA_OK`、`DELTA_FAIL`、`INVALID` 之一）。第一个 `git status --short` 只列出 `metrix/skeleton/results/2/`（已有的 `results/` 文件没有改动）；`git diff --cached --stat` 只列出上面十个路径；最后两行相同。结果文件不存在时（第 7 节 `exit=1` 的拒绝或早期停止）：停下报告 Owner，不提交（要提交哪些命令输出由 Owner 决定）。`git push` 只做普通推送，不 force push，不推送标签，不经 PR。push 因远端有新提交被拒时：

```bash
cd ~/OpenMythos && git pull --no-rebase origin metrix-e2 && git push origin metrix-e2 && git rev-parse HEAD origin/metrix-e2
```

仍失败则停下报告 Owner。

## 9. 之后

- 报告 Owner：全部提交的 hash；判定词（第一行）与 `results/2/skel2_summary.md` 的判定表原文；「重放与评测的核对」「state_sha256」「差量文件」三张表原文（含两个差量文件的字节数与 sha256、「训练后 = SB16 重放的记录」一列）；MODES 单元（`mode=base`、`mode=rag` 与 E2B 记录是否相同）；GPU 秒数、各类操作的秒数（保存、读回、求差、挂摘是第一次在真实模型上实测）、`end_reason`、不是 DONE 的单元；`test_guard_refused`（应为空）；设备全名（与 SB16 的是否相同）与主机名。判定词的后果由 Review Gate 决定。
- 不提交：模型权重、差量文件（`$WORK/skel2/modules/`）、`$WORK` 下的数据目录。机器上的文件不删除（删除需 Owner 指令）；**`$WORK/skel2`、`$INPUTS`、`$VENV` 不得删除、不得移动**（差量文件只存在于这台机器上：终止机器之前是否要另存，由 Owner 决定）。是否终止（Terminate）机器由 Owner 决定。
