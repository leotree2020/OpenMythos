SANDBOX：不是证据

# SB16 · 在租用的 A100 上执行的命令（RUN_ON_A100.md）

依据：`metrix/sandbox/sb16/OWNER_MESSAGE.md`（Owner 2026-12-13 13:35 JST 决定、发出即批准的 METRIX-E3 SB16 / SB17 准备任务：A 部分为两种做法，B 部分为 SB16 的定义，E 部分第 3 项：两份 RUN_ON_A100.md，同一台机器先 SB16 后 SB17）；`metrix/CLAUDE.md` 第 11 节 b 款（SANDBOX）与第 12 节；`metrix/sandbox/sb6/RUN_ON_A100.md` 与 `metrix/sandbox/sb12/RUN_ON_A100.md`（第 1–5 节的安装与下载步骤照录，路径名改为 sb16 / sb17）。

本文件不是租卡的批准：租用 GPU 由 Owner 决定（`metrix/CLAUDE.md` 第 7 节）。SB16 的结果不参与任何 Gate，不进入任何正式结论。

分工：第 1 节由 Owner 在新机器上粘贴；第 2–9 节可交给机器上的 Executor（Claude Code），Owner 也可以照原文粘贴。命令只含 ASCII 字符，不含需要替换的占位符。SB16 推送之后，在同一台机器上接着做 `metrix/sandbox/sb17/RUN_ON_A100.md`（不重装、不重新下载）。

## 0. 前提、读什么、要多久

- **Owner 消息**：`metrix/sandbox/sb16/OWNER_MESSAGE.md` 与 `metrix/sandbox/sb17/OWNER_MESSAGE.md`（两份相同）已提交并推送到 `metrix-e2`（提交 f869304；准备任务开始时分支的最新提交为 5e80689，与消息相符）。`run_sb16.py` 开始时核对：工作区中的 `metrix/sandbox/sb16/OWNER_MESSAGE.md` 与 `HEAD`、`origin/metrix-e2` 中的完全相同，否则拒绝运行（第 11 节 b 款）。
- **运行所用的提交**：`618c4fd8c5ac3037f158a4475749a8fb244d9e80`（SB16 与 SB17 用同一个）。核对按内容进行（第 6 节的第二块命令，四项预期值写在那里），不看 `git log` 的第一行：运行提交之后允许有只改动 `metrix/sandbox/sb16/` 与 `metrix/sandbox/sb17/` 下的 `results/`、`acceptance/`、`RUN_ON_A100.md`、`OWNER_RUN_APPROVAL.md` 的提交（本文件与验收输出在运行提交之后的一个提交中入库，所以它们不算运行代码）。`run_sb16.py` 把运行时的提交号与 sb16 / sb6 / sb4 / sb3 每个脚本以及 `metrix/e2b/src/metrix_e2b/` 每个源文件的 sha256 写进结果文件（`code_commit`、`code_sha256`）；SB17 核对它运行的这些代码与 SB16 的相同。
- **机器**：单张 NVIDIA A100 80GB，用 E2B 的设备检查（`metrix_e2b.compute.check_device`，正式模式），不符即拒绝运行。**建议租 A100 80GB PCIe**：E2B 的 F-stage1 / F-rep4 DEV 运行记录、SB4、SB6、SB7 都是在 `NVIDIA A100 80GB PCIe` 上跑的；SB16 要求重放后的逐事实得分与 E2B 的记录完全相同（B 部分第 1 项），在 SXM4 上可能不逐位相同（没有实测；不同则该种子记为缺失，SB17 的判定为 INVALID，除非已有实测项使 CONS_WORSE 成立）。`nvidia-smi` 的 CUDA Version ≥ 13.0；能访问 github.com、raw.githubusercontent.com、huggingface.co、pypi.org / files.pythonhosted.org。内存 ≥ 32 GB。磁盘：约 11 GB（同 SB6 手册第 0 节，含 Dolly）+ 两次运行各自的 E2B 非 TEST 数据目录（`$WORK/sb16/data`、`$WORK/sb17/data`）；`owner_setup_a100.sh` 检查根分区可用 ≥ 300 GB，Owner 仍租 Container disk 350 GB（v1b 手册第 1 节）。运行期间不得 Stop。SB16 与 SB17 必须在同一台机器上（SB17 核对设备全名与 SB16 的相同；主机名写进结果）。
- **两次运行之间不得删除或移动工作目录** `$WORK/sb16`（= `/root/metrix-run/work/sb16`）与 `$WORK/sb17`，也不得删除或移动 `$INPUTS` 与 `$VENV`。SB17 只读 SB16 已提交的结果文件，不读 `$WORK/sb16`；工作目录保留，供复核。
- **SB16 做什么**（`run_sb16.py` 的 `UNITS`，顺序固定，时间不够时后面的记为 NOT_RUN）：
  1. `DIRECT-101`：N（新加载，核对 state_sha256 = E2B 的 N 记录）不做检查地重放 E2B 的 F-rep4：阶段 1 = F-stage1（每步 8 句批 1）到 E2B 的 DEV 运行记录 `F-stage1-101` 的停止步 **65**；阶段 2 = F-rep4.stage2（每步 4 句批 2 + 4 句批 1 复习；新的优化器与它自己的预热，同 E2B）到 `F-rep4-101` 的停止步 **66**。配置 = E2B 冻结的 F（学习率、预热、权重衰减、梯度裁剪、损失都从冻结文件读）；流 = E2B 该种子自己的流；每一步的计算与 E2B 的 `train.train_stage` 相同（CPU 上逐步核对过：`test_sb16.py`）。然后对两批各打一次分（E2B 的粗检），Acq1、Acq2 与 240 个事实中每个的得分必须等于 E2B 终点检查的记录（`F-rep4-101`：Acq1 109/120、Acq2 193/240）；不等：这个种子记为 REPLAY_MISMATCH（缺失，写明不同的事实），测量照做、照存，但 SB17 的判定不用它。另记录重放后模型的 state_sha256 与 E2B 终点权重的是否相同（只报告）。然后四把尺子（`run_sb6.measure`）：E2B 完整 DEV 评测（Acq1、Acq2、D1-diff）、D2'（方式 4 plain，700 个 D2 DEV 条目）、GSM8K（SB4 的 200 道 train 题）、IFEval（SB4 的 150 条提示）。
  2. `DIRECT-202`：同上，种子 202：阶段 1 到 **67** 步，阶段 2 到 **63** 步；E2B 终点 Acq1 11/12、Acq2 13/16。
- **B 部分第 2 项的核对结论**：E2B 的 DEV 运行记录中两个种子都有阶段 1 与阶段 2 的停止步，以及终点（阶段 2 停止步处的逐步检查与另一批的打分）的逐事实得分（各 120 + 120 个事实）。所以用重放，不用带检查的训练；`run_sb16.py` 在 GPU 时钟开始之前再核对一次（`e2b_reference`），记录缺任何一部分就拒绝运行（`REFUSED: E2B's DEV run records lack ...`：停下报告 Owner；带检查的办法没有实现）。
- **N 的参照**：E2B 的 N DEV 记录（D1 单元、state_sha256）；SB4 的 N（D2' 403/700、GSM8K 169/200、IFEval loose 99/150；只读，复制进 `n_reference`）。
- **只读记录**（sha256 为本文件写成时的值；运行时重新计算，写进结果文件的 `records_read`）：

| 记录 | 用途 | sha256 |
|---|---|---|
| `metrix/e2b/results/n_dev_record.json` | N 的 DEV 值（D1 / D2 单元 = 损伤的参照；state_sha256 = 第一次加载的核对） | `676ec219d61578d6dc5f05b2fe1addce3a516eab87deb7035f75524b3edee716` |
| `metrix/sandbox/sb4/results/sb4_result.json` | N 的 D2'、GSM8K、IFEval 参照 | `f22df19e51c629f3a4839241a1e59491e344d8053f6a5c043385b29d3bd80d79` |
| `metrix/e2b/results/runs/F-stage1-101.json` | 种子 101 阶段 1 的停止步 | `1dda190ebd16f06ffebe70ccf21bd9a292a67b94212ef98361f2e360f8318ad5` |
| `metrix/e2b/results/runs/F-stage1-202.json` | 种子 202 阶段 1 的停止步 | `62b4a146ce9fe41f9fed2bb597101178135245b9e51b578f6141e899b79ae046` |
| `metrix/e2b/results/runs/F-rep4-101.json` | 种子 101 阶段 2 的停止步与终点逐事实得分 | `5104308ce523d85fe3d72dedc76e27b89ceff9fffd606ad316db239f0318a9dc` |
| `metrix/e2b/results/runs/F-rep4-202.json` | 种子 202 阶段 2 的停止步与终点逐事实得分 | `7def2f855278de7b9c1629f68b16c7e79fd9297d8e384110724c31182d26fe8d` |

- **TEST**：下载命令只下载非 TEST 输入；`run_sb16.py` 只生成 TRAIN 与 DEV 文件，只评测 DEV、GSM8K train 与 IFEval。入口先装上 SB4 的 TEST 守卫（`sb4_data.install_test_guard`），被拒绝的路径写进结果文件的 `test_guard_refused`（应为空）。GSM8K 只用 train 划分。
- **显存**（`metrix/sandbox/sb16/acceptance/estimate_stdout.txt` 的 memory 一节）：实测（SB6 / SB7 在 A100 上的 max_memory_reserved）粗检 25.0 GB、两批打分 10.8 GB、完整评测 32.5 GB、D2' 32.8 GB、生成 15.4 GB、加载 7.1 GB；8 句的 F 训练步是推算：不超过 SB6 实测的 DIET 训练步 40.2 GB（同样 12 句事实，另加 2 段文本与 4 个自答项）。都低于显存规则线 0.80 × 85.1 GB = 68.1 GB。
- **时间**：GPU 时间由脚本限制（`sb4_limits.Guard`，第一估计 `sb16_estimate.FIRST_ESTIMATE`）：累计 55 分钟起不再开始新的单元；任何操作按同类已测最大耗时 × 1.5（第一次按第一估计）预计会在 60 分钟之后结束则不开始，当前单元记为 CUT，后面的记为 NOT_RUN；看门狗在 62 分钟结束进程。每个单元结束后写一次结果文件。估算（`sb16_estimate.py` 的输出 `metrix/sandbox/sb16/acceptance/estimate_stdout.txt`，逐项标明实测或推算；SB16 没有假设：步数就是 E2B 的停止步）。**实测**（A100 80GB PCIe）：每步 8 句的 F 训练步（E2B F-stage1 / F-rep4 的 261 步：均值 0.318 / 0.303 秒，最大 0.587 / 0.493 秒）；两批打分（SB7：均值 22.2 秒，最大 29.7 秒）；训练后模型的 state_sha256（SB4：36.4 秒）；加载（2.9 秒）；N 的 state_sha256（SB6：11.1 秒）；完整评测 108.7 秒；D2' 64.8 秒；GSM8K 每批 15.9 秒 × 7 批；IFEval 每批 17.0 秒 × 5 批（SB6 / SB7 的 4 个模型）。

| 情形 | 依据 | 各操作之和 | 预计跑不完的 |
|---|---|---|---|
| 预期 EXPECTED | 各项实测的均值；种子 101 65 + 66 = 131 步（1048 句），种子 202 67 + 63 = 130 步（1040 句） | 约 15.9 分钟（种子 101 8.1，种子 202 7.9） | 无 |
| 慢 SLOW | 各项实测的最大值（N 的 state_sha256 按 SB4 最大的 36.7 秒） | 约 18.0 分钟 | 无 |

  另加环境安装与下载（v1b 手册第 7 节：约 1.5–2 小时）与数据生成（CPU，在 GPU 时钟开始之前）。SB17 的估算见 SB17 手册第 0 节。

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

(3) 进入 tmux；之后可在 tmux 中启动 Claude Code（`cd ~/OpenMythos && claude`），把第 2–9 节（以及 SB17 手册）交给 Executor：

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
{ date -u; sha256sum ~/owner_setup_a100.sh "$REPO/metrix/e1-v1b/scripts/owner_setup_a100.sh"; git -C "$REPO" branch --show-current; git -C "$REPO" rev-parse HEAD; git -C "$REPO" config user.name; ls -d "$WORK/sb16" "$WORK/sb17" 2>&1; } 2>&1 | tee -a "$E"
```

核对：CUDA Version >= 13.0、NVIDIA A100 80GB（建议 PCIe，第 0 节）、根分区可用 >= 300 GB、`free -g` 的 total >= 32；两个脚本的 sha256 相同（`83caf2f5…`）；分支为 `metrix-e2`；user.name 为 `leotree2020`；最后两行是 `ls: cannot access '/root/metrix-run/work/sb16': No such file or directory` 与 sb17 的同样一行（已存在则停下报告 Owner）。`~` 不是 `/root` 时，按 v1b 手册第 3.0 节末尾改路径。

## 3. Python 与依赖（同 SB6 手册第 3 节）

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

## 5. 输入下载（只下载非 TEST 输入）

五条长命令，依次发送；每条的预期：退出码 0，最后一行 `RESULT: PASS`（第 2、3 条是 E2B 的命令，打印文件的 sha256）。Dolly 不被 SB16 / SB17 使用，但共用的准备代码（`run_sb6.common_setup`）核对它的哈希，所以照 SB6 下载。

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

## 6. 开始前的核对

```bash
source ~/metrix-vars.sh && cd "$REPO"
{ date -u; hostname; git branch --show-current; git status --short; git log --oneline -3; git fetch origin metrix-e2 && git rev-parse HEAD origin/metrix-e2; ls -d "$WORK/sb16" 2>&1; ls -la metrix/sandbox/sb16/results metrix/sandbox/sb17/results 2>&1; df -h "$WORK"; free -g; nvidia-smi --query-gpu=name,memory.used,memory.total --format=csv; } 2>&1 | tee "$WORK/command_output/sb16_pre.txt"
```

核对：分支 `metrix-e2`；`git status --short` 没有输出；`rev-parse` 的两行相同；`ls: cannot access '/root/metrix-run/work/sb16': No such file or directory`；`metrix/sandbox/sb16/results` 与 `metrix/sandbox/sb17/results` 都不存在；`df -h` 的 `$WORK` 一行可用 ≥ 30G；GPU 的 memory.used 接近 0。`git log --oneline -3` 只作记录，不设预期。有一项不符：停下报告 Owner。

**运行所用提交的核对（按内容，不按 `git log` 的位置）**：`RUN_COMMIT` 是最后一个改动过 `metrix/sandbox/sb16`、`metrix/sandbox/sb17` 两个目录中「结果、验收输出、两份手册与运行批准以外」任何文件的提交。四项预期值：

1. `run_commit=618c4fd8c5ac3037f158a4475749a8fb244d9e80`
2. `ancestor=0`（`git merge-base --is-ancestor`：运行提交是 HEAD 的祖先）
3. `other_paths=1`（`git diff --name-only` 列出运行提交之后改动过的全部路径，可以一行也没有；紧接着的 `grep -v` 不打印任何路径：没有 `metrix/sandbox/sb16/`、`metrix/sandbox/sb17/` 下 `results/`、`acceptance/`、`RUN_ON_A100.md`、`OWNER_RUN_APPROVAL.md` 以外的路径）
4. `code_changed=0`（两个目录的代码、测试、冒烟输出自运行提交以来没有改动）

有一项不符：停下报告 Owner（例如 `other_paths=0`：运行提交之后有别处的改动推送到了 `metrix-e2`，先由 Owner 决定）。

```bash
source ~/metrix-vars.sh && cd "$REPO"
RUN_COMMIT=$(git rev-list -1 HEAD -- metrix/sandbox/sb16 metrix/sandbox/sb17 ':!metrix/sandbox/sb16/results' ':!metrix/sandbox/sb17/results' ':!metrix/sandbox/sb16/acceptance' ':!metrix/sandbox/sb17/acceptance' ':!metrix/sandbox/sb16/RUN_ON_A100.md' ':!metrix/sandbox/sb17/RUN_ON_A100.md' ':!metrix/sandbox/sb16/OWNER_RUN_APPROVAL.md' ':!metrix/sandbox/sb17/OWNER_RUN_APPROVAL.md')
{ date -u; echo "run_commit=$RUN_COMMIT"; git merge-base --is-ancestor "$RUN_COMMIT" HEAD; echo "ancestor=$?"; git diff --name-only "$RUN_COMMIT" HEAD; git diff --name-only "$RUN_COMMIT" HEAD | grep -v -E '^metrix/sandbox/sb1[67]/(results/|acceptance/|RUN_ON_A100\.md$|OWNER_RUN_APPROVAL\.md$)'; echo "other_paths=$?"; git diff --quiet "$RUN_COMMIT" HEAD -- metrix/sandbox/sb16 metrix/sandbox/sb17 ':!metrix/sandbox/sb16/results' ':!metrix/sandbox/sb17/results' ':!metrix/sandbox/sb16/acceptance' ':!metrix/sandbox/sb17/acceptance' ':!metrix/sandbox/sb16/RUN_ON_A100.md' ':!metrix/sandbox/sb17/RUN_ON_A100.md' ':!metrix/sandbox/sb16/OWNER_RUN_APPROVAL.md' ':!metrix/sandbox/sb17/OWNER_RUN_APPROVAL.md'; echo "code_changed=$?"; } 2>&1 | tee "$WORK/command_output/sb16_git.txt"
```

## 7. SB16 运行（长命令 `sb16_run`）

在 tmux 的单独窗口中运行，写结束标记：

```bash
source ~/metrix-vars.sh && cd "$REPO"
cat > "$WORK/command_output/sb16_run.sh" <<'EOF'
set -o pipefail; source ~/metrix-vars.sh && cd "$REPO" || exit 1
{ $PY metrix/sandbox/sb16/run_sb16.py --inputs "$INPUTS" --work "$WORK/sb16"; echo "exit=$?"; date -u; } 2>&1 | tee "$WORK/command_output/sb16_run.txt"
EOF
tmux new-window -n sb16_run "bash $WORK/command_output/sb16_run.sh; echo exit=\$? >> $WORK/command_output/sb16_run.end"
```

`run_sb16.py` 依次：装上 TEST 守卫；核对 Owner 消息已入库；读取 E2B 的冻结文件与合同，核对计划（DIRECT 的两个阶段 = E2B 的 F-stage1 与 F-rep4.stage2；E2B 的检查规则 = 消息的 6 步 / 0.40 / 0.80；D2' 方式 4；单元顺序 = 估算的顺序）；确定性设置同 E2B；设备检查；按 E2B 的规则生成非 TEST 数据到 `$WORK/sb16/data` 并核对哈希；核对输入哈希；读 SB4 的 N 参照；核对 E2B 的四个 DEV 运行记录（B2，第 0 节）；GPU 时钟开始；2 个单元依次进行。每个单元结束后重写一次 `metrix/sandbox/sb16/results/sb16_result.json` 与 `sb16_summary.md`；GPU 时钟停止之后，在 CPU 上算区间，再写一次。

进度：`tmux select-window -t sb16_run`，或 `tail -5 "$WORK/command_output/sb16_run.txt"`。日志中每个种子一行 `DIRECT-101: after 65 + 66 steps: Acq1 109/120, Acq2 193/240 (E2B: 109/120, 193/240); 240 facts, 0 differ: EQUAL`（种子 202：`67 + 63`、`11/12, 13/16`）即重放与 E2B 相同。

`sb16_run.end` 的预期为 `exit=0`（包装命令的退出码）；`run_sb16.py` 自己的退出码是 `sb16_run.txt` 倒数第二行的 `exit=`：

| 值 | 含义 | 结果文件 |
|---|---|---|
| `exit=0` | 全部单元做完，或按时间规则正常结束（`end_reason` 写明；CUT / NOT_RUN / REPLAY_MISMATCH 的单元在表中标出） | 已写出 |
| `exit=3` | 显存规则停止（某次操作的 max_memory_reserved > 0.80 × 总显存） | 已写出 |
| `exit=4` | 看门狗结束进程（GPU 时钟 62 分钟仍未停止：卡死） | 只有上一个单元结束时写出的部分 |
| `exit=1` | 其他停止（`end_reason` 与 `traceback` 写明；GPU 时钟开始之前停止时——含 `REFUSED:`——不写结果文件，只有运行输出） | 视停止位置 |

`.end` 出现后再继续。不论退出码，只要结果文件存在，就做第 8 节的提交；不重跑（是否重跑由 Owner 决定）。

## 8. 提交与推送（只 `git add` `metrix/sandbox/sb16/results/` 下的明确路径）

命令输出复制到 `results/command_output/`，每个复制件开头加一行 `SANDBOX：不是证据`（标签由 Python 写出）：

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

核对：`git diff --cached --stat` 只列出上面八个路径；结果文件不存在时（第 7 节 `exit=1` 的早期停止），从 `git add` 中去掉 `sb16_result.json` 与 `sb16_summary.md` 两项再提交命令输出，然后停下报告 Owner（SB17 不运行：它需要 SB16 的结果）。`git push` 只做普通推送，不 force push，不推送标签，不经 PR；最后两行相同。push 因远端有新提交被拒时：

```bash
cd ~/OpenMythos && git pull --no-rebase origin metrix-e2 && git push origin metrix-e2 && git rev-parse HEAD origin/metrix-e2
```

仍失败则停下报告 Owner。SB17 读 SB16 的结果之前核对它在 `HEAD` 与 `origin/metrix-e2` 中与工作区相同，所以必须推送成功之后再做 SB17。

复核（CPU，只读，不提交）：

```bash
source ~/metrix-vars.sh && cd "$REPO" && { date -u; $PY metrix/sandbox/sb16/sb16_analysis.py metrix/sandbox/sb16/results/sb16_result.json; echo "exit=$?"; } 2>&1 | tail -4
```

预期：`analysis recomputed from ...: equal to the stored one`、`for_sb17 recomputed: equal to the stored one`、`RESULT: PASS`、`exit=0`。

## 9. 之后

- 在同一台机器、同一个 tmux 会话中接着做 `metrix/sandbox/sb17/RUN_ON_A100.md`（不重装环境，不重新下载）。SB16 的退出码不为 0，或有种子为 REPLAY_MISMATCH / CUT / NOT_RUN 时，先报告 Owner，由 Owner 决定是否做 SB17（SB17 照常可以运行：缺失的 DIRECT 种子使判定为 INVALID，除非已有实测项使 CONS_WORSE 成立）。
- **SB16 结束后不得删除或移动 `$WORK/sb16`**，SB17 之后同样不得删除或移动 `$WORK/sb17`；`$INPUTS` 与 `$VENV` 由 SB17 沿用。
- 报告 Owner：SB16 结果的提交号；`sb16_summary.md` 的两张表（重放与 E2B 终点检查的核对：每个种子的停止步、Acq1 / Acq2、逐事实得分是否相同、不同的事实数、state_sha256 是否相同；四把尺子与区间）；`end_reason`、GPU 秒数、设备全名与主机名；`test_guard_refused`（应为空）。
- 不提交：模型权重、`$WORK` 下的数据目录。机器上的文件不删除（删除需 Owner 指令）。终止（Terminate）机器由 Owner 在 SB17 推送之后决定。
