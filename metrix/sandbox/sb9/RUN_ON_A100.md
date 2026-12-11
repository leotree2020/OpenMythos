SANDBOX：不是证据

# SB9 · 在租用的 A100 上执行的命令（RUN_ON_A100.md）

依据：`metrix/sandbox/sb9/OWNER_MESSAGE.md`（Owner 2026-12-11 的 METRIX-E3 SB9 / SB10 / SB11 准备任务：A 部分为 GROW 配方，B 部分为 SB9 的定义，F 部分第 3 项：三份 RUN_ON_A100.md，同一台机器依次跑 SB9 → SB10 → SB11）；`metrix/CLAUDE.md` 第 11 节 b 款（SANDBOX）与第 12 节；`metrix/sandbox/sb6/RUN_ON_A100.md`（下称“SB6 手册”；第 1–5 节的安装步骤在这里照录，去掉了 Dolly 的下载，路径名中的 sb6 改为 sb9）。

本文件不是租卡的批准：租用 GPU 由 Owner 决定（`metrix/CLAUDE.md` 第 7 节）。SB9 的结果不参与任何 Gate，不进入任何正式结论。

分工：第 1 节由 Owner 在新机器上粘贴；第 2–9 节可交给机器上的 Executor（Claude Code），Owner 也可以照原文粘贴。命令只含 ASCII 字符，不含需要替换的占位符。SB9 推送之后，按第 9 节：选中了配置则在同一台机器上接着做 `metrix/sandbox/sb10/RUN_ON_A100.md`，再做 `metrix/sandbox/sb11/RUN_ON_A100.md`（不重装、不重新下载）；NO_CONFIG 则做第 9.2 节的收尾，SB10、SB11 不运行。

## 0. 前提、读什么、要多久

- **Owner 消息**：`metrix/sandbox/sb9/OWNER_MESSAGE.md`、`sb10/OWNER_MESSAGE.md`、`sb11/OWNER_MESSAGE.md`（三份相同）已提交并推送到 `metrix-e2`（提交 ea9aeee）。`run_sb9.py` 开始时核对：工作区中的 `metrix/sandbox/sb9/OWNER_MESSAGE.md` 与 `HEAD`、`origin/metrix-e2` 中的完全相同，否则拒绝运行（第 11 节 b 款）。代码是否已提交由第 6 节的 `git status --short` 核对。
- **运行所用的提交**：准备任务的报告写明（SB9、SB10、SB11 用同一个提交）。第 1 节 (2a) 打印的 `git log --oneline -3` 的第一行应与之相同，不同则停下报告 Owner。`run_sb9.py` 把运行时的提交号与 sb9 / sb6 / sb4 每个脚本的 sha256 写进结果文件（`code_commit`、`code_sha256`）；SB10 核对它运行的这些代码与 SB9 的相同，SB11 再核对与 SB10 的相同。
- **机器**：单张 NVIDIA A100 80GB（PCIe 或 SXM4），用 E2B 的设备检查（`metrix_e2b.compute.check_device`，正式模式），不符即拒绝运行。`nvidia-smi` 的 CUDA Version ≥ 13.0；能访问 github.com、raw.githubusercontent.com、huggingface.co、pypi.org / files.pythonhosted.org。**内存 ≥ 64 GB**（SB10 存表时把 8.59 GB 的表复制到 CPU，SB11 读表时整个文件先进 CPU）。磁盘：约 11 GB（同 SB6 手册第 0 节，不含 Dolly）+ 三次运行各自的 E2B 非 TEST 数据目录（`$WORK/sb9/data`、`$WORK/sb10/data`、`$WORK/sb11/data`）+ SB10 的两个表文件（选中 G3 / G4 时 2 × 8.59 GB = 17.2 GB，G1 / G2 时 2 × 2.15 GB；推算：4 × 2^18 × 2048 × 4 字节 = 8,589,934,592 字节，文件另有很小的头）；`run_sb10.py` 在 `$WORK` 可用磁盘少于 2 × 表字节数 + 1 GB 时拒绝运行；`owner_setup_a100.sh` 检查根分区可用 ≥ 300 GB，Owner 仍租 Container disk 350 GB（v1b 手册第 1 节）。运行期间不得 Stop。SB9、SB10、SB11 必须在同一台机器上（SB10 核对设备全名与 SB9 相同，SB11 核对与 SB10 相同；主机名写进结果）。
- **三次运行之间不得删除或移动工作目录**：`$WORK/sb9`、`$WORK/sb10`、`$WORK/sb11`（= `/root/metrix-run/work/sb9` 等）。SB11 按 SB10 结果文件 `for_sb11` 中记录的绝对路径读取 `$WORK/sb10/tables/` 下的两个表文件；文件不在时该种子记为 TABLES_MISSING（缺失，判定为 INVALID，除非另有项不满足）。
- **SB9 做什么**（`run_sb9.py` 的 `UNITS`，顺序固定，时间不够时后面的记为 NOT_RUN）：四个配置 G1（层 {0}，lr 1e-3）、G2（层 {0}，lr 1e-2）、G3（层 {0, 7, 14, 21}，lr 1e-3）、G4（层 {0, 7, 14, 21}，lr 1e-2）。每个配置从全零的表出发（N 在 G1 开始时加载一次并核对 state_sha256 = E2B 的 N 记录，之后一直保留：GROW 不改 N 的任何参数），GROW 阶段 1、种子 101（E2B F-stage1 的流，每步 8 句批 1 事实；只训练表：按行的 Adam、无权重衰减、恒定学习率、无预热、表梯度裁剪 1.0）；每 6 步只对批 1 的 240 题打分一次（`check_scan`）；第一次 Acq1 ≥ 0.80 即停（到达步数 = 那一步），上限 120 步，无细检。之后：A6 记录（每层被更新的行数、非零行比例、在 D1 DEV 文本上的触发率）、E2B 完整 DEV 评测（Acq1、D1-diff），再核对 N 的 state_sha256 不变。表不保存。
- **选择规则**（写死在 `sb9_analysis.select`）：合格 = 120 步内达到 0.80 且 D1-diff ≤ +0.0555；取到达步数最少的合格配置，并列取编号小的；无合格配置 = NO_CONFIG（SB10、SB11 不运行，判定 GROW_FAIL）。消息未覆盖、准备任务中选定的一条：某个配置因时间规则或错误没有结果（未定），而它仍可能比已选的配置更早到达（或同步且编号更小），或者没有合格配置但有未定的，记为 INCOMPLETE（SB10 不运行，报告 Owner）。`sb9_result.json` 与 `sb9_summary.md` 的第一行写选中的配置（或 NO_CONFIG / INCOMPLETE）。
- **N 的参照**：E2B 的 N DEV 记录（a₀、D1 单元、state_sha256）；SB4 的 N（D2'、GSM8K、IFEval，只读，复制进 `n_reference`；SB9 不测这三项，SB10、SB11 测）。
- **只读记录**（sha256 为本文件写成时的值；运行时重新计算，写进结果文件的 `records_read`）：

| 记录 | 用途 | sha256 |
|---|---|---|
| `metrix/e2b/results/n_dev_record.json` | N 的 DEV 值（Acq1 = 阶段 1 的 a₀；D1 / D2 单元 = 损伤的参照；state_sha256 = 第一次加载的核对） | `676ec219d61578d6dc5f05b2fe1addce3a516eab87deb7035f75524b3edee716` |
| `metrix/sandbox/sb4/results/sb4_result.json` | N 的 D2'、GSM8K、IFEval 参照 | `f22df19e51c629f3a4839241a1e59491e344d8053f6a5c043385b29d3bd80d79` |
| `metrix/e2b/results/rag_dev_record.json` | SB11 摘要的并列行（RAG 的 Acq1 / Acq2；只读，TEST 守卫只多放行这一个文件） | `dc9ea321138423c381d4f4377f9c0b8c6c989c9f5f9eddcf9fd8c51a0390701f` |
| `metrix/sandbox/sb6/results/sb6_result.json`、`metrix/sandbox/sb7/results/sb7_result.json` | SB11 摘要的并列行（SB7 DIET） | `03a708750c6f8ae2304ea53bb8ab607fa42bd9f3a0cca904e66bf42fe220b7ba`、`f53063ac625d75c2548be9c2b3463b402d7e4e38ec62b39fa9ee64439835e232` |

- **TEST**：下载命令只下载非 TEST 输入；三个脚本只生成 TRAIN 与 DEV 文件，只评测 DEV（SB10、SB11 另有 GSM8K train 与 IFEval）。每个入口先装上 SB4 的 TEST 守卫（`sb4_data.install_test_guard`），被拒绝的路径写进结果文件的 `test_guard_refused`（应为空）。GSM8K 只用 train 划分。
- **显存**（推算，`metrix/sandbox/sb9/acceptance/estimate_stdout.txt` 的 memory 一节；依据是 SB4 / SB6 / SB7 实测的 max_memory_reserved）：4 层配置的训练步 40.6 GB（阶段 1）/ 44.6 GB（阶段 2，12 句）；训练中的检查 37.0 GB；完整评测 57.6 GB；D2' 50.6 GB；生成 31.1 GB；都低于显存规则线 0.80 × 85.1 GB = 68.1 GB。
- **时间**：GPU 时间由脚本限制（`sb4_limits.Guard`，第一估计 `sb9_estimate.FIRST_ESTIMATE`）：累计 55 分钟起不再开始新的单元；任何操作按同类已测最大耗时 × 1.5（第一次按第一估计）预计会在 60 分钟之后结束则不开始，当前单元记为 CUT，后面的记为 NOT_RUN；看门狗在 62 分钟结束进程。每个单元结束后写一次结果文件。估算（`metrix/sandbox/sb9/acceptance/estimate_stdout.txt`，逐项标明实测或推算）：加载、N 的 state_sha256、检查、完整评测是 SB4 / SB6 / SB7 在 A100 上的实测；GROW 每步时间是推算（以 E2B F-stage1 的实测每步时间为上界：GROW 只多一次表的查找，少了全模型的梯度与 AdamW）；注入使打分变慢 × 1.02（EXPECTED）/ × 1.10（SLOW、LATEST）是推算；A6 记录 5 / 15 秒是推算；到达步数是推算（没有跑过 GROW；取 E2B F-stage1 的实测 s*）：

| 情形 | 依据 | 各操作之和 | 预计跑不完的 |
|---|---|---|---|
| 预期 EXPECTED | 每步 0.316 秒（E2B F-stage1 实测均值）；四个配置都在第 66 步到达 | 约 17.5 分钟 | 无 |
| 慢 SLOW | 每步 0.977 秒（实测最大）；到达步数 × 1.5 → 102 | 约 28.8 分钟 | 无 |
| 最晚 LATEST | 每步 0.977 秒；四个配置都到 120 步不到达（NEVER） | 约 31.6 分钟 | 无 |

  另加环境安装与下载（v1b 手册第 7 节：约 1.5–2 小时）与数据生成（CPU，在 GPU 时钟开始之前）。SB10、SB11 的估算见各自手册的第 0 节。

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

(3) 进入 tmux；之后可在 tmux 中启动 Claude Code（`cd ~/OpenMythos && claude`），把第 2–9 节（以及 SB10、SB11 手册）交给 Executor：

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
{ date -u; sha256sum ~/owner_setup_a100.sh "$REPO/metrix/e1-v1b/scripts/owner_setup_a100.sh"; git -C "$REPO" branch --show-current; git -C "$REPO" rev-parse HEAD; git -C "$REPO" config user.name; ls -d "$WORK/sb9" "$WORK/sb10" "$WORK/sb11" 2>&1; } 2>&1 | tee -a "$E"
```

核对：CUDA Version >= 13.0、NVIDIA A100 80GB、根分区可用 >= 300 GB、`free -g` 的 total >= 64；两个脚本的 sha256 相同（`83caf2f5…`）；分支为 `metrix-e2`；user.name 为 `leotree2020`；最后三行是 `ls: cannot access '/root/metrix-run/work/sb9': No such file or directory` 以及 sb10、sb11 的同样三行（已存在则停下报告 Owner）。`~` 不是 `/root` 时，按 v1b 手册第 3.0 节末尾改路径。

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

四条长命令，依次发送；每条的预期：退出码 0，最后一行 `RESULT: PASS`（第 2、3 条是 E2B 的命令，打印文件的 sha256）。

```bash
# sb3_fetch: Qwen tokenizer, parcae tokenizer, anchor parquet, MMLU validation parquet, MMLU dev parquet (no TEST parquet)
source ~/metrix-vars.sh && cd "$REPO" && { date -u; $PY metrix/sandbox/sb3/sb3_data.py fetch --inputs "$INPUTS"; } 2>&1 | tee -a "$WORK/command_output/fetch.txt"
# s3_4_config
source ~/metrix-vars.sh && cd "$REPO" && { date -u; PYTHONPATH=metrix/e2b/src $PY -m metrix_e2b.models fetch-config --inputs "$INPUTS"; } 2>&1 | tee -a "$WORK/command_output/fetch.txt"
# s3_4_model (runs the E2B device check first; refuses any other host)
source ~/metrix-vars.sh && cd "$REPO" && { date -u; PYTHONPATH=metrix/e2b/src $PY -m metrix_e2b.models fetch-model --inputs "$INPUTS"; } 2>&1 | tee -a "$WORK/command_output/fetch.txt"
# sb4_fetch: GSM8K train split only, IFEval, the official checker (4 files), punkt_tab (zip and unpacked); all pinned
source ~/metrix-vars.sh && cd "$REPO" && { date -u; $PY metrix/sandbox/sb4/sb4_data.py fetch --inputs "$INPUTS"; } 2>&1 | tee -a "$WORK/command_output/fetch.txt"
```

核对：`fetch.txt` 中 `sb3_fetch` 一段有 `not downloaded: d2_test_source (SB3 reads no TEST)`；`sb4_fetch` 一段有 8 行 `= SB4 fixed value`。再列出下载的数据文件：只应有四个 parquet（anchor、`d2_source/all/validation-00000-of-00001.parquet`、`qa_source/all/dev-00000-of-00001.parquet`、`gsm8k_source/main/train-00000-of-00001.parquet`）与 IFEval 的 `ifeval_input_data.jsonl`：

```bash
source ~/metrix-vars.sh && { date -u; find "$INPUTS" -name '*.parquet' -o -name '*.jsonl' | grep -v '/\.cache/'; du -sh "$INPUTS"; } 2>&1 | tee -a "$WORK/command_output/fetch.txt"
```

有一项不符：停下报告 Owner。

## 6. 开始前的核对

```bash
source ~/metrix-vars.sh && cd "$REPO"
{ date -u; hostname; git branch --show-current; git status --short; git log --oneline -3; git fetch origin metrix-e2 && git rev-parse HEAD origin/metrix-e2; ls -d "$WORK/sb9" 2>&1; ls -la metrix/sandbox/sb9/results metrix/sandbox/sb10/results metrix/sandbox/sb11/results 2>&1; df -h "$WORK"; free -g; nvidia-smi --query-gpu=name,memory.used,memory.total --format=csv; } 2>&1 | tee "$WORK/command_output/sb9_pre.txt"
```

核对：分支 `metrix-e2`；`git status --short` 没有输出；`git log` 的第一行是准备任务报告中的提交；`rev-parse` 的两行相同；`ls: cannot access '/root/metrix-run/work/sb9': No such file or directory`；`metrix/sandbox/sb9/results`、`sb10/results`、`sb11/results` 都不存在；`df -h` 的 `$WORK` 一行可用 ≥ 30G；GPU 的 memory.used 接近 0。有一项不符：停下报告 Owner。

## 7. SB9 运行（长命令 `sb9_run`）

在 tmux 的单独窗口中运行，写结束标记：

```bash
source ~/metrix-vars.sh && cd "$REPO"
cat > "$WORK/command_output/sb9_run.sh" <<'EOF'
set -o pipefail; source ~/metrix-vars.sh && cd "$REPO" || exit 1
{ $PY metrix/sandbox/sb9/run_sb9.py --inputs "$INPUTS" --work "$WORK/sb9"; echo "exit=$?"; date -u; } 2>&1 | tee "$WORK/command_output/sb9_run.txt"
EOF
tmux new-window -n sb9_run "bash $WORK/command_output/sb9_run.sh; echo exit=\$? >> $WORK/command_output/sb9_run.end"
```

`run_sb9.py` 依次：装上 TEST 守卫；核对 Owner 消息已入库；读取 E2B 的冻结文件与合同，核对计划（E2B 的检查规则与 F-stage1 的流；四个配置 = B 部分的；betas 与裁剪 = 合同的；扫描每 6 步、上限 120、停止 0.80、D1 门槛 +0.0555；单元顺序 = 估算的顺序）；确定性设置同 E2B；设备检查；按 E2B 的规则生成非 TEST 数据到 `$WORK/sb9/data` 并核对哈希；读 SB4 的 N 参照；GPU 时钟开始；4 个单元依次进行。每个单元结束后重写一次 `metrix/sandbox/sb9/results/sb9_result.json` 与 `sb9_summary.md`；GPU 时钟停止之后，在 CPU 上算区间，再写一次。

进度：`tmux select-window -t sb9_run`，或 `tail -5 "$WORK/command_output/sb9_run.txt"`。

`sb9_run.end` 的预期为 `exit=0`（包装命令的退出码）；`run_sb9.py` 自己的退出码是 `sb9_run.txt` 倒数第二行的 `exit=`：

| 值 | 含义 | 结果文件 |
|---|---|---|
| `exit=0` | 4 个单元做完，或按时间规则正常结束（`end_reason` 写明；CUT / NOT_RUN 的单元在表中标出） | 已写出 |
| `exit=3` | 显存规则停止（某次操作的 max_memory_reserved > 0.80 × 总显存） | 已写出 |
| `exit=4` | 看门狗结束进程（GPU 时钟 62 分钟仍未停止：卡死） | 只有上一个单元结束时写出的部分 |
| `exit=1` | 其他停止（`end_reason` 与 `traceback` 写明；层号超出模型层数时为 `LayerOutOfRange`；GPU 时钟开始之前停止时不写结果文件，只有 `sb9_run.txt`） | 视停止位置 |

`.end` 出现后再继续。不论退出码，只要结果文件存在，就做第 8 节的提交；不重跑（是否重跑由 Owner 决定）。

## 8. 提交与推送（只 `git add` `metrix/sandbox/sb9/results/` 下的明确路径）

命令输出复制到 `results/command_output/`，每个复制件开头加一行 `SANDBOX：不是证据`（标签由 Python 写出）：

```bash
source ~/metrix-vars.sh && cd "$REPO"
mkdir -p metrix/sandbox/sb9/results/command_output
for f in env.txt fetch.txt sb9_pre.txt sb9_run.txt sb9_run.end; do { $PY -c "import sys; sys.stdout.buffer.write('SANDBOX：不是证据\n'.encode())"; cat "$WORK/command_output/$f"; } > "metrix/sandbox/sb9/results/command_output/${f%.txt}.txt"; done
ls -la metrix/sandbox/sb9/results metrix/sandbox/sb9/results/command_output
git add metrix/sandbox/sb9/results/sb9_result.json metrix/sandbox/sb9/results/sb9_summary.md metrix/sandbox/sb9/results/command_output/env.txt metrix/sandbox/sb9/results/command_output/fetch.txt metrix/sandbox/sb9/results/command_output/sb9_pre.txt metrix/sandbox/sb9/results/command_output/sb9_run.txt metrix/sandbox/sb9/results/command_output/sb9_run.end.txt
git diff --cached --stat
git commit -m "metrix: SB9 results on the A100 (SANDBOX, not evidence)"
git push origin metrix-e2
git status --short; git log --oneline -1; git rev-parse HEAD origin/metrix-e2
```

核对：`git diff --cached --stat` 只列出上面七个路径；结果文件不存在时（第 7 节 `exit=1` 的早期停止），从 `git add` 中去掉 `sb9_result.json` 与 `sb9_summary.md` 两项再提交命令输出，然后停下报告 Owner。`git push` 只做普通推送，不 force push，不推送标签，不经 PR；最后两行相同。push 被拒时（另一个会话可能同时在 `metrix/sandbox/sb8/` 下工作）：

```bash
cd ~/OpenMythos && git pull --no-rebase origin metrix-e2 && git push origin metrix-e2 && git rev-parse HEAD origin/metrix-e2
```

仍失败则停下报告 Owner。SB10 读 SB9 的结果之前核对它在 `HEAD` 与 `origin/metrix-e2` 中与工作区相同，所以必须推送成功之后再做 SB10。

复核（CPU，只读，不提交）：

```bash
source ~/metrix-vars.sh && cd "$REPO" && { date -u; $PY metrix/sandbox/sb9/sb9_analysis.py metrix/sandbox/sb9/results/sb9_result.json; echo "exit=$?"; } 2>&1 | tail -3
```

预期最后两行：`RESULT: PASS`、`exit=0`。

## 9. 之后：按 SB9 的选择分三种情形

先看结果文件的第一行：

```bash
cd ~/OpenMythos && head -1 metrix/sandbox/sb9/results/sb9_result.json && head -1 metrix/sandbox/sb9/results/sb9_summary.md
```

### 9.1 选中了配置（第一行是 `{"label": "SANDBOX：不是证据", "selected": "G1",` 至 `"G4",` 之一）

在同一台机器上接着做 `metrix/sandbox/sb10/RUN_ON_A100.md`，然后 `metrix/sandbox/sb11/RUN_ON_A100.md`（不重装环境，不重新下载）。SB9 的退出码不为 0 时先报告 Owner，由 Owner 决定是否继续。

### 9.2 NO_CONFIG（第一行是 `{"label": "SANDBOX：不是证据", "selected": "NO_CONFIG",`）：收尾

SB10、SB11 不运行；判定为 GROW_FAIL（B 部分、E 部分第 3 项）。在 CPU 上写出 SB11 的结果与摘要（`sb11_analysis.py --no-config`：核对 SB9 的结果是已提交并推送的 A100 结果、选择为 NO_CONFIG，`sb11/results/` 中还没有文件；写出 `sb11_result.json` 与 `sb11_summary.md`，第一行为 `GROW_FAIL`，摘要含判定表与 SB7 DIET、SB4、E2B F-rep4、RAG 的并列尺子），再提交并推送：

```bash
source ~/metrix-vars.sh && cd "$REPO"
{ date -u; $PY metrix/sandbox/sb11/sb11_analysis.py --no-config metrix/sandbox/sb9/results/sb9_result.json; echo "exit=$?"; } 2>&1 | tee "$WORK/command_output/sb11_no_config.txt"
{ date -u; $PY metrix/sandbox/sb11/sb11_analysis.py metrix/sandbox/sb11/results/sb11_result.json; echo "exit=$?"; } 2>&1 | tee -a "$WORK/command_output/sb11_no_config.txt"
mkdir -p metrix/sandbox/sb11/results/command_output
{ $PY -c "import sys; sys.stdout.buffer.write('SANDBOX：不是证据\n'.encode())"; cat "$WORK/command_output/sb11_no_config.txt"; } > metrix/sandbox/sb11/results/command_output/sb11_no_config.txt
head -1 metrix/sandbox/sb11/results/sb11_result.json; head -1 metrix/sandbox/sb11/results/sb11_summary.md
git add metrix/sandbox/sb11/results/sb11_result.json metrix/sandbox/sb11/results/sb11_summary.md metrix/sandbox/sb11/results/command_output/sb11_no_config.txt
git diff --cached --stat
git commit -m "metrix: SB11 verdict GROW_FAIL, SB9 NO_CONFIG (SANDBOX, not evidence)"
git push origin metrix-e2
git status --short; git log --oneline -1; git rev-parse HEAD origin/metrix-e2
```

核对：两次 `exit=0`；第二次的最后几行有 `RESULT: PASS`；两个 `head -1` 分别是 `{"label": "SANDBOX：不是证据", "verdict": "GROW_FAIL",` 与 `SANDBOX：不是证据 · 判定：GROW_FAIL`；`git diff --cached --stat` 只列出三个路径；最后两行相同。push 被拒时按第 8 节的同一条命令处理一次，仍失败则停下报告 Owner。之后报告 Owner（第 9.4 节），不再运行 SB10、SB11。

### 9.3 INCOMPLETE（第一行是 `{"label": "SANDBOX：不是证据", "selected": "INCOMPLETE",`）

选择未定（有配置因时间规则或错误没有结果，而它可能改变选择）：SB10、SB11 不运行（`run_sb10.py` 也会拒绝），停下报告 Owner，由 Owner 决定。

### 9.4 报告 Owner

SB9 结果的提交号、`sb9_summary.md` 的各表（选择、每个配置的扫描、到达步、D1-diff、被更新的行、非零行比例、触发率）、`end_reason`、GPU 秒数、设备全名与主机名、CUT / NOT_RUN 的单元、`test_guard_refused`（应为空）；NO_CONFIG 时另报第 9.2 节的提交号。

- **SB9 结束后不得删除或移动 `$WORK/sb9`**；SB10、SB11 之后同样不得删除或移动 `$WORK/sb10`（其中 `tables/` 的两个表文件由 SB11 读取）与 `$WORK/sb11`。
- 不提交：模型权重、表文件、`$WORK` 下的数据目录。机器上的文件不删除（删除需 Owner 指令）。终止（Terminate）机器由 Owner 在 SB11（或第 9.2 节的收尾）推送之后决定。
