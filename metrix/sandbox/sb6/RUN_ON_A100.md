SANDBOX：不是证据

# SB6 · 在租用的 A100 上执行的命令（RUN_ON_A100.md）

依据：`metrix/sandbox/sb6/OWNER_MESSAGE.md`（Owner 2026-12-10 的 METRIX-E3 SB6 / SB7 准备任务：A、B、C1 部分为 SB6 的定义；E 部分：两份 RUN_ON_A100.md，同一台机器先跑 SB6 再跑 SB7）；`metrix/sandbox/sb6/OWNER_MESSAGE_PATCH.md`（同日的修正：第 2 项 SB7 先读 SB6 的材料文件，第 3 项 SB6 保存阶段 1 停止处的权重、SB7 直接加载，第 4 项本文件同步）；`metrix/CLAUDE.md` 第 11 节 b 款（SANDBOX）与第 12 节；`metrix/sandbox/sb4/RUN_ON_A100.md`（下称“SB4 手册”，第 1–5 节的安装步骤在这里照录，只改了路径名中的 sb4 / sb5 与新增的 Dolly 下载）。

本文件不是租卡的批准：租用 GPU 由 Owner 决定（`metrix/CLAUDE.md` 第 7 节）。SB6 的结果不参与任何 Gate，不进入任何正式结论。

分工：第 1 节由 Owner 在新机器上粘贴；第 2–8 节可交给机器上的 Executor（Claude Code），Owner 也可以照原文粘贴。命令只含 ASCII 字符，不含需要替换的占位符。SB6 推送之后，在同一台机器上接着做 `metrix/sandbox/sb7/RUN_ON_A100.md`（不重装、不重新下载）。

## 0. 前提、读什么、要多久

- **Owner 消息**：`metrix/sandbox/sb6/OWNER_MESSAGE.md` 与 `metrix/sandbox/sb7/OWNER_MESSAGE.md` 已提交并推送到 `metrix-e2`（提交 e44b505）。`run_sb6.py` 开始时核对：工作区中的 `metrix/sandbox/sb6/OWNER_MESSAGE.md` 与 `HEAD`、`origin/metrix-e2` 中的完全相同，否则拒绝运行（第 11 节 b 款）。代码是否已提交由第 6 节的 `git status --short` 核对。
- **运行所用的提交**：准备任务的报告写明（SB6 与 SB7 用同一个提交）。第 1 节 (2a) 打印的 `git log --oneline -3` 的第一行应与之相同，不同则停下报告 Owner。`run_sb6.py` 把运行时的提交号与每个 SB6 / SB4 脚本的 sha256 写进结果文件（`code_commit`、`code_sha256`）；SB7 核对它运行的 sb6 / sb4 代码与这些 sha256 相同。
- **机器**：单张 NVIDIA A100 80GB（PCIe 或 SXM4），用 E2B 的设备检查（`metrix_e2b.compute.check_device`，正式模式），不符即拒绝运行。`nvidia-smi` 的 CUDA Version ≥ 13.0；能访问 github.com、raw.githubusercontent.com、huggingface.co、pypi.org / files.pythonhosted.org。**内存 ≥ 64 GB**。磁盘约 11 GB（同 SB4 手册第 0 节；Dolly 13 MB），另加两个阶段 1 权重文件 2 × 6.88 GB = 13.8 GB（推算：E2B 实测的 checkpoint 字节数 6,882,432,207），合计约 25 GB；`run_sb6.py` 在 `$WORK` 可用磁盘少于 2 × 6.88 GB + 1 GB 时拒绝运行；`owner_setup_a100.sh` 检查根分区可用 ≥ 300 GB，Owner 仍租 Container disk 350 GB（v1b 手册第 1 节）。运行期间不得 Stop。**SB6 结束后不得删除或移动工作目录 `$WORK/sb6`**（其中的材料文件 `sb6_materials.json` 与 `stage1/` 下的两个权重文件由 SB7 读取；文件不在时 SB7 改为重新生成材料、重放阶段 1，见 SB7 手册第 0 节的时间表）。SB6 与 SB7 必须在同一台机器上（SB7 核对设备全名与 SB6 相同，主机名写进结果）。
- **SB6 做什么**（`run_sb6.py` 的 `UNITS`，顺序固定，时间不够时后面的记为 NOT_RUN）：
  1. `generation`：N（基座，新加载，核对 state_sha256 = E2B 的 N 记录）生成复习材料：GSM8K train 在 SB4 的同一打乱顺序中第 200–499 位的 300 题（与 SB4 评测的 200 题不相交），提示 = SB4 的 GSM8K 提示；Dolly 中 context 为空、且不等于 SB4 的 150 条 IFEval 提示的指令，种子 101 打乱后的前 300 条，提示 = 指令原文；chat template、thinking 关、贪心、最多 512 个新 token、每批 32（同 SB4）；不看标准答案、不筛选。普通文本 = anchor_text.jsonl（A / R-T 用的文档）。材料文件写到 `$WORK/sb6/sb6_materials.json`（仓库之外），它的 sha256、每池的 sha256、条数、长度分布、被 512 截断的条数、生成时间写进 `sb6_result.json`。
  2. `DIET-s1-101`：DIET 阶段 1，从 N 出发、种子 101：每步 8 句批 1 事实（E2B F-stage1 的流）+ 6 个复习项（2 段普通文本、2 道数学自答、2 条指令自答；每池按种子 101 固定打乱后循环取）；损失 = 事实损失（8 句的 token 均值，同 F）+ 1.0 × 6 项的均值（文本 = token 均值交叉熵；自答 = 只对回答 token 取均值）；学习率、权重衰减、预热同 F（E2B 冻结合同）。检查与停止 = E2B 冻结规则：每 6 步粗检，Acq1 ≥ 0.40 之后每步检查，第一次 ≥ 0.80 即停，上限 160 步。停止模型（REACHED：s*；COARSE_JUMP：那一步；NEVER：第 160 步）先存盘（修正第 3 项）：`$WORK/sb6/stage1/DIET-s1-<种子>-step<三位步数>.pt`，用 E2B 的 `train.save_checkpoint`（float32 的 state dict，不含优化器状态，先写临时文件再改名，已存在则拒绝覆盖），再读回算文件的 sha256；这两步都是计时操作，60 分钟规则把它们算在内（按同类最大耗时 × 1.5，第一次按第一估计 90 秒 / 120 秒预计会在 60 分钟之后结束则不开始，单元记为 CUT）。然后做：E2B 完整 DEV 评测、D2'（方式 4 plain，700 条 D2 DEV）、GSM8K 200 题、IFEval 150 条（SB4 的题与做法）。
  3. `DIET-s1-202`：同上，种子 202。
  终点检查的 Acq1 / Acq2 与每个事实的得分、停止步数、材料文件的路径与 sha256、每个种子的权重文件（路径、文件 sha256、state_sha256、字节数）写进 `sb6_result.json` 的 `for_sb7`。SB7 读材料文件并核对 sha256；加载权重文件，核对文件 sha256 与加载后的 state_sha256，再对两批各打一次分并与终点检查逐项比较；文件不在时才重新生成材料、重放阶段 1。
- **N 的参照**：SB4 的 N（`metrix/sandbox/sb4/results/sb4_result.json`，只读；核对 SB4 选定的 D2' 是方式 4、题目相同）：D2' 403/700（0.5757）、GSM8K 169/200（0.845）、IFEval loose 99/150（0.660），复制进 `n_reference`。
- **新输入**（OWNER_MESSAGE.md A 部分第 2 项；固定在 `sb6_data.py` 的 `DOLLY`，下载后核对，不符即停）：

| 输入 | 来源 | 文件 | 大小 | sha256 |
|---|---|---|---|---|
| Dolly 15k | `databricks/databricks-dolly-15k`（dataset），revision `bdd27f4d94b9c1f951818a7da7fd7aeea5dbff1a`，许可 cc-by-sa-3.0 | `databricks-dolly-15k.jsonl`（15011 行） | 13085339 字节 | `2df9083338b4abd6bceb5635764dab5d833b393b55759dffb0959b6fcbf794ec` |

  GSM8K train、IFEval、官方检查代码、punkt_tab 与检查代码的依赖是 SB4 的输入，固定哈希见 SB4 手册第 0 节的表（第 5 节的 `sb4_fetch` 逐个核对）。tatsu-lab/alpaca 没有用到（消息：两者取第一个能固定版本的，Dolly 可以固定）。
- **只读记录**（sha256 为本文件写成时的值；运行时重新计算，写进结果文件的 `records_read`）：

| 记录 | 用途 | sha256 |
|---|---|---|
| `metrix/e2b/results/n_dev_record.json` | N 的 DEV 值（Acq1 = 阶段 1 的 a₀；D1 / D2 单元 = 损伤的参照；state_sha256 = 第一次加载的核对） | `676ec219d61578d6dc5f05b2fe1addce3a516eab87deb7035f75524b3edee716` |
| `metrix/sandbox/sb4/results/sb4_result.json` | N 的 D2'、GSM8K、IFEval 参照（D 部分第 1 项） | `f22df19e51c629f3a4839241a1e59491e344d8053f6a5c043385b29d3bd80d79` |

- **TEST**：下载命令只下载非 TEST 输入；`run_sb6.py` 只生成 TRAIN 与 DEV 文件，只评测 DEV、GSM8K train 与 IFEval。每个入口先装上 SB4 的 TEST 守卫（`sb4_data.install_test_guard`），被拒绝的路径写进结果文件的 `test_guard_refused`（应为空）。
- **显存**（推算，`metrix/sandbox/sb6/acceptance/estimate_stdout.txt` 的 memory 一节）：训练步的峰值是第一段（8 句事实 + 2 段文本；以 SB3 实测的 R-T / R-TQ 训练步（8 句事实 + 4 段文本）40.6 GB reserved 为上界）；一个自答项单独前向反传，最长 736 token，float32 logits 与 log-softmax 约 0.9 GB，低于第一段；材料生成走 SB4 的生成路径（实测 22.5 GB reserved），提示最长 224 token（SB4 的 GSM8K 167），key-value cache 约多 0.4 GB；完整评测实测 53.8 GB。都低于显存规则线 0.80 × 85.1 GB = 68.1 GB。
- **时间**：GPU 时间由脚本限制（`sb4_limits.Guard`，第一估计 `sb6_estimate.FIRST_ESTIMATE`）：累计 55 分钟起不再开始新的单元；任何操作（含存盘与文件哈希）按同类已测最大耗时 × 1.5（第一次按第一估计）预计会在 60 分钟之后结束则不开始，当前单元记为 CUT（已完成的部分留在记录中），后面的记为 NOT_RUN；看门狗在 62 分钟结束进程。每个单元结束后写一次结果文件。估算（`acceptance/estimate_stdout.txt`）：加载、各类检查、完整评测、D2'、GSM8K / IFEval 生成是 SB4 / SB5 在 A100 上的实测；DIET 的每步时间是推算（第一段 = SB5 实测的 R-T 带检查的步，每个自答项 = SB3 实测的 R-TQ 每项耗时按 token 数外推）；材料生成按 SB4 实测的每批时间推算；转逐步与 s* 是推算（没有跑过 DIET；取 R-T 的实测）。存盘与文件哈希（修正第 3 项）：EXPECTED 的存盘 = E2B 实测（`metrix/e2b/results/runs/` 下 sb4_data 允许读的 15 个 DEV 运行记录的 `timing.save`，均值 17.5 秒，含 state_sha256）；文件哈希是推算：同样 6.88 GB 过一遍 sha256，按 SB5 实测的 `verify_n`（加载后模型的 state_sha256）37.1 秒；SLOW / LATEST 的存盘 = E2B 最大 18.9 秒 + SB5 的 `verify_n` 37.1 秒 = 56.0 秒（推算的上界），文件哈希 = 37.1 秒 + 从磁盘再读一遍（按 E2B 重载最慢的 20.6 秒）= 57.6 秒（推算）：

| 情形 | 依据（推算） | 各操作之和 | 预计跑不完的 |
|---|---|---|---|
| 预期 EXPECTED | 每步 1.17 秒；种子 101 = SB3 R-T-s1（36, 90），种子 202 = SB5 R-T-s1-202（30, 69）；每个种子存盘 17.5 秒 + 文件哈希 37.1 秒 | 约 44.3 分钟（生成 8.6，种子 101 19.2，种子 202 16.6） | 无 |
| 慢 SLOW | 每步 1.37 秒；转逐步与 s* 各 × 1.5；存盘 56.0 秒 + 文件哈希 57.6 秒 | 约 58.8 分钟（生成 9.3，种子 101 27.1，种子 202 22.5） | 无（时间规则的回放：58.8 分钟结束） |
| 最晚 LATEST | 每步 1.61 秒；两个种子都到 160 步不停（NEVER）；存盘与哈希同 SLOW | 约 77.4 分钟（生成 9.3，种子 101 33.8，种子 202 34.3） | 种子 202 CUT（约 59.9 分钟时下一次逐步检查按 × 1.5 规则不开始；训练未完成，SB7 不能做种子 202，判定为 INVALID）。建议（不改动）：阶段 1 上限 160 → 106 步时两个种子都能做完；只减 GSM8K、只减 IFEval 或只减材料条数都不够（估算脚本逐项试过） |

  另加环境安装与下载（v1b 手册第 7 节：约 1.5–2 小时）与数据生成（CPU，在 GPU 时钟开始之前）。

## 1. 开机（Owner）

在新开机器的终端中粘贴一次下面这一行。它从 `metrix-e2` 分支下载 `metrix/e1-v1b/scripts/owner_setup_a100.sh`（本任务未改动），打印 sha256，再以文件运行：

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

(3) 进入 tmux；之后可在 tmux 中启动 Claude Code（`cd ~/OpenMythos && claude`），把第 2–8 节交给 Executor：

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
{ date -u; sha256sum ~/owner_setup_a100.sh "$REPO/metrix/e1-v1b/scripts/owner_setup_a100.sh"; git -C "$REPO" branch --show-current; git -C "$REPO" rev-parse HEAD; git -C "$REPO" config user.name; ls -d "$WORK/sb6" "$WORK/sb7" 2>&1; } 2>&1 | tee -a "$E"
```

核对：CUDA Version >= 13.0、NVIDIA A100 80GB、根分区可用 >= 300 GB、`free -g` 的 total >= 64；两个脚本的 sha256 相同；分支为 `metrix-e2`；user.name 为 `leotree2020`；最后两行是 `ls: cannot access '/root/metrix-run/work/sb6': No such file or directory` 与 `ls: cannot access '/root/metrix-run/work/sb7': No such file or directory`（已存在则停下报告 Owner）。`~` 不是 `/root` 时，按 v1b 手册第 3.0 节末尾改路径。

## 3. Python 与依赖（同 SB4 手册第 3 节）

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

五条长命令，依次发送；每条的预期：退出码 0，最后一行 `RESULT: PASS`（第 2、3 条是 E2B 的命令，打印文件的 sha256）。

```bash
# sb3_fetch: Qwen tokenizer, parcae tokenizer, anchor parquet, MMLU validation parquet, MMLU dev parquet (no TEST parquet)
source ~/metrix-vars.sh && cd "$REPO" && { date -u; $PY metrix/sandbox/sb3/sb3_data.py fetch --inputs "$INPUTS"; } 2>&1 | tee -a "$WORK/command_output/fetch.txt"
# s3_4_config
source ~/metrix-vars.sh && cd "$REPO" && { date -u; PYTHONPATH=metrix/e2b/src $PY -m metrix_e2b.models fetch-config --inputs "$INPUTS"; } 2>&1 | tee -a "$WORK/command_output/fetch.txt"
# s3_4_model (runs the E2B device check first; refuses any other host)
source ~/metrix-vars.sh && cd "$REPO" && { date -u; PYTHONPATH=metrix/e2b/src $PY -m metrix_e2b.models fetch-model --inputs "$INPUTS"; } 2>&1 | tee -a "$WORK/command_output/fetch.txt"
# sb4_fetch: GSM8K train split only, IFEval, the official checker (4 files), punkt_tab (zip and unpacked); all pinned
source ~/metrix-vars.sh && cd "$REPO" && { date -u; $PY metrix/sandbox/sb4/sb4_data.py fetch --inputs "$INPUTS"; } 2>&1 | tee -a "$WORK/command_output/fetch.txt"
# sb6_fetch: Dolly 15k at the pinned revision (one file), then the checks of every SB4 input and the two selections
source ~/metrix-vars.sh && cd "$REPO" && { date -u; $PY metrix/sandbox/sb6/sb6_data.py fetch --inputs "$INPUTS"; } 2>&1 | tee -a "$WORK/command_output/fetch.txt"
```

核对：`fetch.txt` 中 `sb3_fetch` 一段有 `not downloaded: d2_test_source (SB3 reads no TEST)`；`sb4_fetch` 一段有 8 行 `= SB4 fixed value`；`sb6_fetch` 一段为：

```text
SANDBOX：不是证据
dolly            databricks-dolly-15k.jsonl   sha256 2df9083338b4abd6bceb5635764dab5d833b393b55759dffb0959b6fcbf794ec = SB6 fixed value (13085339 bytes)
source: databricks/databricks-dolly-15k@bdd27f4d94b9c1f951818a7da7fd7aeea5dbff1a databricks-dolly-15k.jsonl (license cc-by-sa-3.0)
SB4 inputs: 8 checked = SB4 fixed values
math review: 300 GSM8K train rows, positions 200..499 of rng_rule(101, 'sb4:gsm8k:train:sample'); first 10 rows [2740, 2635, 2104, 6256, 5420, 4748, 163, 3671, 6034, 5851]; disjoint from SB4's 200 evaluation rows
instruction review: 10544 Dolly rows with an empty context, 0 of them excluded as SB4 IFEval prompts []; 10544 eligible; 300 taken (rng_rule(101, 'sb6:dolly:instruction:sample')); first 10 indices [13920, 7693, 12593, 11731, 6585, 783, 5746, 11876, 9490, 4952]; categories {"brainstorming": 47, "classification": 64, "creative_writing": 25, "general_qa": 61, "open_qa": 103}
RESULT: PASS
```

再列出下载的数据文件：只应有四个 parquet（anchor、`d2_source/all/validation-00000-of-00001.parquet`、`qa_source/all/dev-00000-of-00001.parquet`、`gsm8k_source/main/train-00000-of-00001.parquet`）与一个 Dolly 文件：

```bash
source ~/metrix-vars.sh && { date -u; find "$INPUTS" -name '*.parquet' -o -name '*.jsonl' | grep -v '/\.cache/'; du -sh "$INPUTS"; } 2>&1 | tee -a "$WORK/command_output/fetch.txt"
```

（`*.jsonl` 另有 IFEval 的 `ifeval_input_data.jsonl`。）有一项不符：停下报告 Owner。

## 6. 开始前的核对

```bash
source ~/metrix-vars.sh && cd "$REPO"
{ date -u; hostname; git branch --show-current; git status --short; git log --oneline -3; git fetch origin metrix-e2 && git rev-parse HEAD origin/metrix-e2; ls -d "$WORK/sb6" 2>&1; ls -la metrix/sandbox/sb6/results 2>&1; df -h "$WORK"; free -g; nvidia-smi --query-gpu=name,memory.used,memory.total --format=csv; } 2>&1 | tee "$WORK/command_output/sb6_pre.txt"
```

核对：分支 `metrix-e2`；`git status --short` 没有输出；`git log` 的第一行是准备任务报告中的提交；`rev-parse` 的两行相同；`ls: cannot access '/root/metrix-run/work/sb6': No such file or directory`；`metrix/sandbox/sb6/results` 不存在；`df -h` 的 `$WORK` 一行可用 ≥ 15G；GPU 的 memory.used 接近 0。有一项不符：停下报告 Owner。

## 7. SB6 运行（长命令 `sb6_run`）

在 tmux 的单独窗口中运行，写结束标记：

```bash
source ~/metrix-vars.sh && cd "$REPO"
cat > "$WORK/command_output/sb6_run.sh" <<'EOF'
set -o pipefail; source ~/metrix-vars.sh && cd "$REPO" || exit 1
{ $PY metrix/sandbox/sb6/run_sb6.py --inputs "$INPUTS" --work "$WORK/sb6"; echo "exit=$?"; date -u; } 2>&1 | tee "$WORK/command_output/sb6_run.txt"
EOF
tmux new-window -n sb6_run "bash $WORK/command_output/sb6_run.sh; echo exit=\$? >> $WORK/command_output/sb6_run.end"
```

`run_sb6.py` 依次：装上 TEST 守卫；核对 Owner 消息已入库；核对 `$WORK/sb6/stage1` 中没有文件、`$WORK` 的可用磁盘 ≥ 2 × 6.88 GB + 1 GB（结果文件的 `disk`）；读取 E2B 的冻结文件与合同，核对计划（E2B 的检查规则 = 消息的规则；F-stage1 与 F-rep4.stage2 的流与 S_max 160 / 200；DIET 阶段 2 取旧句的方式 = F-rep4；每步 6 个复习项、权重 1.0；D2' = 方式 4；单元顺序 = 估算的顺序）；确定性设置同 E2B；设备检查；按 E2B 的规则生成非 TEST 数据到 `$WORK/sb6/data` 并核对哈希；核对 Dolly 与 SB4 输入的哈希，选出复习题目（核对与 GSM8K 评测题不相交）；读 SB4 的 N 参照；GPU 时钟开始；3 个单元依次进行（每个种子在阶段 1 停止处存权重并算文件 sha256，之后再做测量）。每个单元结束后重写一次 `metrix/sandbox/sb6/results/sb6_result.json` 与 `sb6_summary.md`；GPU 时钟停止之后，在 CPU 上算区间，再写一次。

进度：`tmux select-window -t sb6_run`，或 `tail -5 "$WORK/command_output/sb6_run.txt"`。

`sb6_run.end` 的预期为 `exit=0`（包装命令的退出码）；`run_sb6.py` 自己的退出码是 `sb6_run.txt` 倒数第二行的 `exit=`：

| 值 | 含义 | 结果文件 |
|---|---|---|
| `exit=0` | 3 个单元做完，或按时间规则正常结束（`end_reason` 写明；CUT / NOT_RUN 的单元在表中标出） | 已写出 |
| `exit=3` | 显存规则停止（某次操作的 max_memory_reserved > 0.80 × 总显存） | 已写出 |
| `exit=4` | 看门狗结束进程（GPU 时钟 62 分钟仍未停止：卡死） | 只有上一个单元结束时写出的部分 |
| `exit=1` | 其他停止（`end_reason` 与 `traceback` 写明；GPU 时钟开始之前停止时不写结果文件，只有 `sb6_run.txt`） | 视停止位置 |

`.end` 出现后再继续。不论退出码，只要结果文件存在，就做第 8 节的提交；不重跑（是否重跑由 Owner 决定）。

## 8. 提交与推送（只 `git add` `metrix/sandbox/sb6/results/` 下的明确路径）

命令输出复制到 `results/command_output/`，每个复制件开头加一行 `SANDBOX：不是证据`（标签由 Python 以 \u 转义写出）：

```bash
source ~/metrix-vars.sh && cd "$REPO"
mkdir -p metrix/sandbox/sb6/results/command_output
for f in env.txt fetch.txt sb6_pre.txt sb6_run.txt sb6_run.end; do { $PY -c "import sys; sys.stdout.buffer.write('SANDBOX：不是证据\n'.encode())"; cat "$WORK/command_output/$f"; } > "metrix/sandbox/sb6/results/command_output/${f%.txt}.txt"; done
ls -la metrix/sandbox/sb6/results metrix/sandbox/sb6/results/command_output
git add metrix/sandbox/sb6/results/sb6_result.json metrix/sandbox/sb6/results/sb6_summary.md metrix/sandbox/sb6/results/command_output/env.txt metrix/sandbox/sb6/results/command_output/fetch.txt metrix/sandbox/sb6/results/command_output/sb6_pre.txt metrix/sandbox/sb6/results/command_output/sb6_run.txt metrix/sandbox/sb6/results/command_output/sb6_run.end.txt
git diff --cached --stat
git commit -m "metrix: SB6 results on the A100 (SANDBOX, not evidence)"
git push origin metrix-e2
git status --short; git log --oneline -1; git rev-parse HEAD origin/metrix-e2
```

核对：`git diff --cached --stat` 只列出上面七个路径；结果文件不存在时（第 7 节 `exit=1` 的早期停止），从 `git add` 中去掉 `sb6_result.json` 与 `sb6_summary.md` 两项再提交命令输出，然后停下报告 Owner（没有 SB6 的结果，SB7 不能做）。`git push` 只做普通推送，不 force push，不推送标签，不经 PR；最后两行相同。push 因远端有新提交被拒时：`git pull --no-rebase origin metrix-e2` 之后再 push 一次，仍失败则停下报告 Owner。材料文件 `$WORK/sb6/sb6_materials.json` 与两个权重文件 `$WORK/sb6/stage1/*.pt` 不提交（仓库之外；它们的 sha256 在结果文件中）。

复核（CPU，只读，不提交）：

```bash
source ~/metrix-vars.sh && cd "$REPO" && { date -u; $PY metrix/sandbox/sb6/sb6_analysis.py metrix/sandbox/sb6/results/sb6_result.json; echo "exit=$?"; } 2>&1 | tail -3
```

预期最后两行：`RESULT: PASS`、`exit=0`。

## 9. 之后

- 报告 Owner：SB6 结果的提交号、`sb6_summary.md` 的各表（材料、阶段 1、尺子）、`end_reason`、GPU 秒数、设备全名与主机名、CUT / NOT_RUN 的单元、`test_guard_refused`（应为空）。
- 接着在同一台机器上做 SB7：`metrix/sandbox/sb7/RUN_ON_A100.md`（不重装环境，不重新下载；SB7 读取本节提交的 `sb6_result.json`，以及 `$WORK/sb6` 中的材料文件与两个阶段 1 权重文件）。SB6 的退出码不为 0 时先报告 Owner，由 Owner 决定是否做 SB7。
- **SB6 结束后不得删除或移动 `$WORK/sb6`**（含 `sb6_materials.json` 与 `stage1/`）：SB7 按 `for_sb7` 中记录的绝对路径读取它们。
- 不提交：模型权重（含两个阶段 1 权重文件）、`$WORK` 下的数据目录与材料文件。机器上的文件不删除（删除需 Owner 指令）。终止（Terminate）机器由 Owner 在 SB7 推送之后决定。
