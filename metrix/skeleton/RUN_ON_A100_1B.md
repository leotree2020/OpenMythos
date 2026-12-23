SANDBOX：不是证据

# SKEL-1b · 在租用的 A100 上执行的命令（RUN_ON_A100_1B.md）

依据：`metrix/skeleton/OWNER_MESSAGE_1B.md`（Owner 2026-12-20 18:23 JST 决定、发出即批准的 SKEL-1b 准备任务：对 SKEL-1 判定 MODULE_GAP 的模块只改一处，LoRA 学习率由 F 的 10 倍降为 3 倍，重做一次）；`metrix/CLAUDE.md` 第 11 节 b 款（SANDBOX）与第 12 节；`metrix/skeleton/RUN_ON_A100.md`（SKEL-1 的手册：第 1–5 节的安装与下载步骤照录，路径名改为 skel1b；按内容核对运行提交的办法照用，允许路径多两项）。

本文件不是租卡的批准：租用 GPU 由 Owner 决定（`metrix/CLAUDE.md` 第 7 节）。SKEL-1b 的结果不参与任何 Gate，不进入任何正式结论。

分工：第 1 节由 Owner 在新机器上粘贴；第 2–12 节可交给机器上的 Executor（Claude Code），Owner 也可以照原文粘贴。命令不含需要替换的占位符。顺序：开机、环境、下载、核对、种子 101、提交、种子 202、提交、合并、提交。

## 0. 前提、读什么、怎样判定、要多久

- **Owner 消息**：`metrix/skeleton/OWNER_MESSAGE_1B.md` 已提交并推送到 `metrix-e2`（提交 0d0d1bad；任务开始时分支的最新提交为 059d089d，与消息相符）。带 `--config metrix/skeleton/module_config_1b.json` 的 `run_skel.py` 开始时核对：工作区中的该文件与 `HEAD`、`origin/metrix-e2` 中的完全相同，否则拒绝运行（第 11 节 b 款）。Owner 的运行消息由 Executor 存为 `metrix/skeleton/OWNER_RUN_APPROVAL_1B.md` 并在任何 GPU 操作之前提交（第 6 节）。
- **运行所用的提交**：`e2df147a3af97628a5d18cfb577008477dde316d`。核对按内容进行（第 6 节的第三块命令，四项预期值写在那里），不看 `git log` 的第一行：运行提交之后允许有只改动 `metrix/skeleton/` 下的 `results/`（含 `results/1b/`）、`acceptance/`、`RUN_ON_A100.md`、`OWNER_RUN_APPROVAL.md`、`RUN_ON_A100_1B.md`、`OWNER_RUN_APPROVAL_1B.md` 的提交（本文件在运行提交之后的一个提交中入库，所以它不算运行代码）。`run_skel.py` 把运行时的提交号与每个脚本的 sha256 写进结果文件（`code_commit`、`code_sha256`），并核对 SB16 运行时记录的那些代码的 sha256 与现在的完全相同，否则拒绝运行。
- **与 SKEL-1 只差一处**：配置文件 `metrix/skeleton/module_config_1b.json`，`learning_rate_multiple_of_F` = 3，即模块学习率 9e-5 = F 的 3 倍（SKEL-1 为 10 倍 = 3e-4：GSM8K 下降 0.235、D1-diff 1.25，步数为全参数的 1.4 至 2.1 倍）。**3 倍是尝试值，同样未验证。**rank 64、196 个矩阵、69,730,304 个参数、两个阶段的流、检查与停止规则（每 6 步粗检；目标 >= 0.40 / 0.20 之后每步检查；>= 0.80 即停；上限 160 / 200 步）、探针与挂摘核对、四把尺子全部与 SKEL-1 相同。配置文件的路径与 sha256 写进结果文件（`module_config.file`、`module_config.file_sha256`）与运行输出的 `module:` 一行。
- **机器**：单张 NVIDIA A100 80GB，用 E2B 的设备检查，不符即拒绝运行。**建议租 A100 80GB PCIe**：要对照的 SB16（DIRECT）、SKEL-1、N 的参照（SB4）与 E2B 的记录都是在 `NVIDIA A100 80GB PCIe` 上跑的；在别的 A100 型号上数值可能不逐位相同（没有实测）。`nvidia-smi` 的 CUDA Version >= 13.0；能访问 github.com、raw.githubusercontent.com、huggingface.co、pypi.org / files.pythonhosted.org。内存 >= 32 GB。磁盘：约 11 GB 输入 + 两份 E2B 非 TEST 数据目录（`$WORK/skel1b/101/data`、`$WORK/skel1b/202/data`）+ 两个模块文件各 279,065,475 字节（SKEL-1 实测）；`owner_setup_a100.sh` 检查根分区可用 >= 300 GB。运行期间不得 Stop。
- **运行方式**：一次一个种子，各自 60 分钟的 GPU 时钟（两次 SANDBOX 运行）。
  1. 第 7 节：`run_skel.py --config metrix/skeleton/module_config_1b.json --only 101`，工作目录 `$WORK/skel1b/101`，只做 `MODULE-101`，结果写到 `metrix/skeleton/results/1b/only101/`（它自己的判定是 INVALID：缺种子 202）。
  2. 第 9 节：`--only 202`，工作目录 `$WORK/skel1b/202`，做 `MODULE-202` 与 `MODES`（`mode=base`、`mode=rag` 的 DEV-QA 与 E2B 记录核对；只报告），结果写到 `metrix/skeleton/results/1b/only202/`（自己的判定是 INVALID：缺种子 101）。
  3. 第 11 节：用现有的 `skel_analysis.py --merge`（未改动）合并成 `metrix/skeleton/results/1b/merged/`，再由 `skel_1b_table.py` 把三行并排表（DIRECT、SKEL-1 的模块 lr 10×、SKEL-1b 的模块 lr 3×；Acq1、Acq2、四把尺子、步数）追加到合并摘要的末尾。

  SKEL-1 的结果（`metrix/skeleton/results/` 下 `1b/` 以外的文件）不被写入；并排表只读 `results/merged/skel_result.json`。
- **判定**（规则与阈值不变；`skel_analysis.py` 没有改动；合并后的结果文件与摘要的第一行给出判定词）：与 SB16 的 DIRECT（两个种子的平均）相比。学会：模块两个种子终点 Acq1、Acq2 四个数都 >= 0.75。ΔR = 模块的 Acq1 − DIRECT 的 Acq1 >= −0.05；ΔA 同理（Acq2）。四把尺子的损伤（D1-diff、D2' 下降、GSM8K 下降、IFEval loose 下降；相对 SB4 的 N）按 SB17 的噪声线 0.0555、0.03、0.05、0.06 判读「模块 更轻」「模块 更重」「相当」。全部满足且没有「更重」：`MODULE_OK`；有缺失项（某个种子没做完）：`INVALID`；其余：`MODULE_GAP`。摘要的标题与「依据」一行由未改动的 `skel_analysis.py` 写出，仍是 SKEL-1 的文字；单个种子的摘要第三行、合并摘要末尾的并排表注明这是 SKEL-1b。
- **只读记录**（sha256 为本文件写成时的值；运行时重新计算，写进结果文件）：

| 记录 | 用途 | sha256 |
|---|---|---|
| `metrix/skeleton/module_config_1b.json` | SKEL-1b 的模块配置（学习率 3 × F） | `7cf2ccaa19abd6393e9552ddee1a0b3316d24b74d8c99be67625f54594f2b7c5` |
| `metrix/sandbox/sb16/results/sb16_result.json` | DIRECT（全参数）两个种子的全部数值、尺子与代码哈希 | `6c5a907e0954246bcca56e73cbf7df05d7dd3326839e7a8f1b0c314fca9b4de1` |
| `metrix/skeleton/results/merged/skel_result.json` | SKEL-1 的合并结果（并排表的第二行；只读） | `6f6cb1b8e0006328643ae2e101ab5f0da69f115c268f53ae778d3fc3018c3ace` |
| `metrix/e2b/results/n_dev_record.json` | N 的 DEV 值（阶段 1 的 a0；D1 / D2 单元；state_sha256；`mode=base` 的参照） | `676ec219d61578d6dc5f05b2fe1addce3a516eab87deb7035f75524b3edee716` |
| `metrix/sandbox/sb4/results/sb4_result.json` | N 的 D2'、GSM8K、IFEval 参照 | `f22df19e51c629f3a4839241a1e59491e344d8053f6a5c043385b29d3bd80d79` |
| `metrix/e2b/results/rag_dev_record.json` | `mode=rag` 的参照（TEST 守卫只多放行这一个 DEV 文件） | `dc9ea321138423c381d4f4377f9c0b8c6c989c9f5f9eddcf9fd8c51a0390701f` |

- **TEST**：下载命令只下载非 TEST 输入；`run_skel.py` 只生成 TRAIN 与 DEV 文件，只评测 DEV、GSM8K train 与 IFEval。入口先装上 SB4 的 TEST 守卫，被拒绝的路径写进结果文件的 `test_guard_refused`（应为空）。
- **显存**（实测：SKEL-1 两次运行的 `memory_peaks`，同一条代码路径）：保留峰值最大 34.8 GB（D2'；完整评测 34.6 GB，训练步 13.2 GB，检查 12.0 GB）。规则线 0.80 × 85.1 GB = 68.1 GB。学习率不改变显存（推算）。
- **时间**（`skel_estimate_1b.py` 的输出 `metrix/skeleton/acceptance/1b/estimate_1b_stdout.txt`）：GPU 时间由脚本限制（累计 55 分钟起不再开始新的单元；任何操作按同类已测最大耗时 × 1.5 预计会在 60 分钟之后结束则不开始，当前单元记为 CUT；看门狗在 62 分钟结束进程）。**实测**（SKEL-1 在 A100 80GB PCIe 上的两次运行，同一条代码路径）：训练步均值 0.338 秒；粗检 17.6 秒；逐步检查均值 8.94 秒、最大 13.7 秒（449 次）；完整评测 128 秒、D2' 77 秒、GSM8K 约 190 秒、IFEval 约 190 秒；`mode=base` / `mode=rag` 的 DEV-QA 20 / 55 秒。时间的大头是逐步检查。**假设**：学习率 3 × F 时的转换步与停止步（没有这个学习率的运行记录）。

| 情形 | 依据 | 种子 101 的运行 | 种子 202 的运行（含 MODES） |
|---|---|---|---|
| SAME | 假设：进度与 SKEL-1（10 ×）各种子的实测相同（101：87 + 91 步；202：96 + 174 步）；耗时取实测均值 | 约 32.1 分钟，做完 | 约 46.5 分钟，做完 |
| SLOW | 假设（Owner 消息第 4 项）：两个种子都按 SKEL-1 的 202 × 1.3：阶段 1 第 125 步停；阶段 2 的 174 × 1.3 = 227 超过上限 200，跑到 200 步以 NEVER 结束（模块仍存盘并测量）；转换步取 202 的实测（36、42）；耗时取实测均值 | 约 53.8 分钟，做完 | 约 55.1 分钟，做完（MODULE-202 在 53.8 分钟结束，距「55 分钟起不开始新单元」只有约 1.2 分钟：稍慢一点 MODES 就是 NOT_RUN；MODES 不进入判定） |
| SLOW_MAX | SLOW 的进度，每个操作都取同类实测的最大值（上界：逐步检查每次 13.7 秒） | **做不完**：MODULE-101 在阶段 2 的逐步检查中 CUT（钟 59.7 分钟），没有四把尺子 | **做不完**：MODULE-202 CUT，MODES NOT_RUN |

  结论：进度与 SKEL-1 相同或按 × 1.3 且耗时为实测均值时，两个种子各自都能在 60 分钟内做完；SLOW 的余量约 6 分钟（约 40 次逐步检查，即步数再多约一成就做不完）。比 SLOW 更慢，或逐步检查普遍取到实测最大值时，该种子 CUT，合并后的判定为 INVALID。只减一项的建议（**没有实施**，须 Owner 决定）：把转为逐步检查之后的检查由每步一次改为每 2 步一次，SLOW_MAX 下两个种子约 48.4 / 50.2 分钟做完；代价是改动 E2B 冻结的停止规则（停止步可能晚 1 步），与 DIRECT、SKEL-1 的停止点不再按同一规则取得。减 GSM8K / IFEval 题数不够（四把尺子一共约 10 分钟，SLOW_MAX 超出约 18 分钟）。另加环境安装与下载（约 1.5–2 小时）与每次运行开始时的数据生成（CPU，在 GPU 时钟开始之前）。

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

(3) 进入 tmux；之后可在 tmux 中启动 Claude Code（`cd ~/OpenMythos && claude`），把第 2–12 节交给 Executor：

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
{ date -u; sha256sum ~/owner_setup_a100.sh "$REPO/metrix/e1-v1b/scripts/owner_setup_a100.sh"; git -C "$REPO" branch --show-current; git -C "$REPO" rev-parse HEAD; git -C "$REPO" config user.name; ls -d "$WORK/skel1b" 2>&1; } 2>&1 | tee -a "$E"
```

核对：CUDA Version >= 13.0、NVIDIA A100 80GB（建议 PCIe，第 0 节）、根分区可用 >= 300 GB、`free -g` 的 total >= 32；两个脚本的 sha256 相同（`83caf2f5`开头）；分支为 `metrix-e2`；user.name 为 `leotree2020`；最后一行是 `ls: cannot access '/root/metrix-run/work/skel1b': No such file or directory`（已存在则停下报告 Owner）。`~` 不是 `/root` 时停下报告 Owner。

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

五条长命令，依次发送；每条的预期：退出码 0，最后一行 `RESULT: PASS`（第 2、3 条是 E2B 的命令，打印文件的 sha256）。Dolly 不被 SKEL-1b 使用，但共用的准备代码（`run_sb6.common_setup`）核对它的哈希，所以照 SB6 下载。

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

先把 Owner 的运行消息存为 `metrix/skeleton/OWNER_RUN_APPROVAL_1B.md`（消息原文与收到时间 JST、UTC；格式同 `OWNER_RUN_APPROVAL.md`，前三行内含一行 `SANDBOX：不是证据`），由 Executor 写文件；然后只加这一个路径，提交并推送（在任何 GPU 操作之前）。Owner 自己粘贴命令、没有运行消息文件时跳过这一块：

```bash
cd ~/OpenMythos && head -3 metrix/skeleton/OWNER_RUN_APPROVAL_1B.md
git add metrix/skeleton/OWNER_RUN_APPROVAL_1B.md
git diff --cached --stat
git commit -m "metrix skeleton SKEL-1b: Owner run approval for the A100 (SANDBOX: not evidence)"
git push origin metrix-e2
git status --short; git rev-parse HEAD origin/metrix-e2
```

核对：`git diff --cached --stat` 只列出这一个路径；最后两行相同。

```bash
source ~/metrix-vars.sh && cd "$REPO"
{ date -u; hostname; git config user.name; git config user.email; git branch --show-current; git status --short; git log --oneline -3; git fetch origin metrix-e2 && git rev-parse HEAD origin/metrix-e2; sha256sum metrix/sandbox/sb16/results/sb16_result.json metrix/skeleton/module_config_1b.json metrix/skeleton/results/merged/skel_result.json; ls -d "$WORK/skel1b" 2>&1; ls -la metrix/skeleton/results/1b 2>&1; df -h "$WORK"; free -g; nvidia-smi --query-gpu=name,memory.used,memory.total --format=csv; } 2>&1 | tee "$WORK/command_output/skel1b_pre101.txt"
```

核对：第三、四行为 `leotree2020` 与 `useki303@gmail.com`；分支 `metrix-e2`；`git status --short` 没有输出；`rev-parse` 的两行相同；`sha256sum` 的三行依次以 `6c5a907e0954246b`、`7cf2ccaa19abd639`、`6f6cb1b8e0006328` 开头（第 0 节的表）；`ls: cannot access '/root/metrix-run/work/skel1b': No such file or directory`；`metrix/skeleton/results/1b` 不存在；`df -h` 的 `$WORK` 一行可用 >= 30G；GPU 的 memory.used 接近 0。`git log --oneline -3` 只作记录，不设预期。有一项不符：停下报告 Owner。

**运行所用提交的核对（按内容，不按 `git log` 的位置）**：`RUN_COMMIT` 是最后一个改动过 `metrix/skeleton` 目录中「结果、验收输出、两份手册与两份运行批准以外」任何文件的提交。四项预期值：

1. `run_commit=e2df147a3af97628a5d18cfb577008477dde316d`
2. `ancestor=0`（`git merge-base --is-ancestor`：运行提交是 HEAD 的祖先）
3. `other_paths=1`（`git diff --name-only` 列出运行提交之后改动过的全部路径；紧接着的 `grep -v` 不打印任何路径：没有 `metrix/skeleton/` 下 `results/`（含 `results/1b/`）、`acceptance/`、`RUN_ON_A100.md`、`OWNER_RUN_APPROVAL.md`、`RUN_ON_A100_1B.md`、`OWNER_RUN_APPROVAL_1B.md` 以外的路径）
4. `code_changed=0`（`metrix/skeleton` 的代码、配置、测试、冒烟输出自运行提交以来没有改动）

有一项不符：停下报告 Owner（例如 `other_paths=0`：运行提交之后有别处的改动推送到了 `metrix-e2`，先由 Owner 决定）。

```bash
source ~/metrix-vars.sh && cd "$REPO"
RUN_COMMIT=$(git rev-list -1 HEAD -- metrix/skeleton ':!metrix/skeleton/results' ':!metrix/skeleton/acceptance' ':!metrix/skeleton/RUN_ON_A100.md' ':!metrix/skeleton/OWNER_RUN_APPROVAL.md' ':!metrix/skeleton/RUN_ON_A100_1B.md' ':!metrix/skeleton/OWNER_RUN_APPROVAL_1B.md')
{ date -u; echo "run_commit=$RUN_COMMIT"; git merge-base --is-ancestor "$RUN_COMMIT" HEAD; echo "ancestor=$?"; git diff --name-only "$RUN_COMMIT" HEAD; git diff --name-only "$RUN_COMMIT" HEAD | grep -v -E '^metrix/skeleton/(results/1b/|results/|acceptance/|RUN_ON_A100\.md$|OWNER_RUN_APPROVAL\.md$|RUN_ON_A100_1B\.md$|OWNER_RUN_APPROVAL_1B\.md$)'; echo "other_paths=$?"; git diff --quiet "$RUN_COMMIT" HEAD -- metrix/skeleton ':!metrix/skeleton/results' ':!metrix/skeleton/acceptance' ':!metrix/skeleton/RUN_ON_A100.md' ':!metrix/skeleton/OWNER_RUN_APPROVAL.md' ':!metrix/skeleton/RUN_ON_A100_1B.md' ':!metrix/skeleton/OWNER_RUN_APPROVAL_1B.md'; echo "code_changed=$?"; } 2>&1 | tee -a "$WORK/command_output/skel1b_git.txt"
```

## 7. 运行：种子 101（长命令 `skel1b_run101`）

在 tmux 的单独窗口中运行，写结束标记：

```bash
source ~/metrix-vars.sh && cd "$REPO"
cat > "$WORK/command_output/skel1b_run101.sh" <<'EOF'
set -o pipefail; source ~/metrix-vars.sh && cd "$REPO" || exit 1
{ $PY metrix/skeleton/run_skel.py --inputs "$INPUTS" --work "$WORK/skel1b/101" --config metrix/skeleton/module_config_1b.json --only 101; echo "exit=$?"; date -u; } 2>&1 | tee "$WORK/command_output/skel1b_run101.txt"
EOF
tmux new-window -n skel1b_run101 "bash $WORK/command_output/skel1b_run101.sh; echo exit=\$? >> $WORK/command_output/skel1b_run101.end"
```

`run_skel.py` 依次：装上 TEST 守卫；核对 `--config` 是 `metrix/skeleton/` 下列入 `CONFIGS` 的文件；核对 Owner 消息 `OWNER_MESSAGE_1B.md` 已入库；读取 E2B 的冻结文件与合同，核对计划（两个阶段 = E2B 的 F-stage1 与 F-rep4.stage2；检查规则；上限 160、200；学习率 = F 的 3 倍，配置文件里是别的倍数即拒绝；D2' 方式 4）；设备检查；在 `$WORK/skel1b/101/data` 生成非 TEST 数据并核对哈希；核对输入哈希；读取并核对 SB16 的结果；GPU 时钟开始；`MODULE-101` 一个单元。单元结束后写 `metrix/skeleton/results/1b/only101/skel_result.json` 与 `skel_summary.md`；GPU 时钟停止之后，在 CPU 上算区间，再写一次。

进度：`tmux select-window -t skel1b_run101`，或 `tail -5 "$WORK/command_output/skel1b_run101.txt"`。运行输出开头的 `module:` 一行应以 `learning rate 9e-05 (3 x F's 3e-05: unverified trial value); configuration metrix/skeleton/module_config_1b.json (sha256 7cf2ccaa19abd6393e9552ddee1a0b3316d24b74d8c99be67625f54594f2b7c5)` 结尾；不是：停下报告 Owner。

`skel1b_run101.end` 的预期为 `exit=0`（包装命令的退出码）；`run_skel.py` 自己的退出码是 `skel1b_run101.txt` 倒数第二行的 `exit=`：

| 值 | 含义 | 结果文件 |
|---|---|---|
| `exit=0` | 全部单元做完，或按时间规则正常结束（`end_reason` 写明；CUT / NOT_RUN / A1_MISMATCH 的单元在摘要中标出） | 已写出（第一行为判定词） |
| `exit=3` | 显存规则停止（某次操作的 max_memory_reserved > 0.80 × 总显存） | 已写出 |
| `exit=4` | 看门狗结束进程（GPU 时钟 62 分钟仍未停止：卡死） | 只有上一个单元结束时写出的部分 |
| `exit=1` | 其他停止（`end_reason` 与 `traceback` 写明；GPU 时钟开始之前停止时——含 `REFUSED:`——不写结果文件，只有运行输出） | 视停止位置 |

`.end` 出现后再继续。不论退出码，只要结果文件存在，就做第 8 节的提交；不重跑（是否重跑由 Owner 决定）。**不得删除或移动 `$WORK/skel1b`**（模块文件在 `$WORK/skel1b/101/modules/` 下）。

## 8. 提交与推送：种子 101（只 `git add` `metrix/skeleton/results/1b/` 下的明确路径）

命令输出复制到 `results/1b/command_output/`，每个复制件开头加一行 `SANDBOX：不是证据`（标签由 Python 写出）：

```bash
source ~/metrix-vars.sh && cd "$REPO"
mkdir -p metrix/skeleton/results/1b/command_output
for f in env.txt fetch.txt skel1b_pre101.txt skel1b_run101.txt skel1b_run101.end; do { $PY -c "import sys; sys.stdout.buffer.write('SANDBOX：不是证据\n'.encode())"; cat "$WORK/command_output/$f"; } > "metrix/skeleton/results/1b/command_output/${f%.txt}.txt"; done
{ $PY -c "import sys; sys.stdout.buffer.write('SANDBOX：不是证据\n'.encode())"; cat "$WORK/command_output/skel1b_git.txt"; } > metrix/skeleton/results/1b/command_output/skel1b_git101.txt
ls -la metrix/skeleton/results/1b/only101 metrix/skeleton/results/1b/command_output
head -1 metrix/skeleton/results/1b/only101/skel_result.json metrix/skeleton/results/1b/only101/skel_summary.md
find "$WORK/skel1b/101/modules" -name 'MODULE-*.pt' -exec sha256sum {} +
git add metrix/skeleton/results/1b/only101/skel_result.json metrix/skeleton/results/1b/only101/skel_summary.md metrix/skeleton/results/1b/command_output/env.txt metrix/skeleton/results/1b/command_output/fetch.txt metrix/skeleton/results/1b/command_output/skel1b_pre101.txt metrix/skeleton/results/1b/command_output/skel1b_run101.txt metrix/skeleton/results/1b/command_output/skel1b_run101.end.txt metrix/skeleton/results/1b/command_output/skel1b_git101.txt
git diff --cached --stat
git commit -m "metrix skeleton: SKEL-1b seed 101 run on the A100 (SANDBOX, not evidence)"
git push origin metrix-e2
git status --short; git log --oneline -1; git rev-parse HEAD origin/metrix-e2
```

核对：`git diff --cached --stat` 只列出上面八个路径（`skel1b_git101.txt` 是 `skel1b_git.txt` 这时的复制件）；`head -1` 打印的两行分别以 `{"label": "SANDBOX：不是证据", "verdict": "INVALID",` 与 `SANDBOX：不是证据 · 判定：INVALID` 开头（单个种子的结果缺另一个种子，判定必为 INVALID）；`sha256sum` 打印的模块文件哈希与 `skel_summary.md`「模块文件」表中的相同；`skel1b_run101.txt` 中有一行 `MODULE-101: DONE;` 的记录（时间戳之后）。结果文件不存在时（第 7 节 `exit=1` 的拒绝或早期停止），从 `git add` 中去掉 `skel_result.json` 与 `skel_summary.md` 两项再提交命令输出。`git push` 只做普通推送，不 force push，不推送标签，不经 PR；最后两行相同。push 因远端有新提交被拒时：

```bash
cd ~/OpenMythos && git pull --no-rebase origin metrix-e2 && git push origin metrix-e2 && git rev-parse HEAD origin/metrix-e2
```

仍失败则停下报告 Owner。

**`MODULE-101` 不是 DONE（CUT、A1_MISMATCH、ERROR），或退出码不是 0：提交之后停下报告 Owner，不做第 9 节**（CUT 时合并后的判定只能是 INVALID；是否仍跑种子 202 由 Owner 决定）。

## 9. 运行：种子 202（长命令 `skel1b_run202`；另一个 60 分钟的 GPU 时钟）

前提：第 8 节已提交并推送，`MODULE-101` 为 DONE。先核对，再做一次运行提交的核对（`git diff --name-only` 这时还会列出第 8 节提交的结果路径，都在允许范围之内）：

```bash
source ~/metrix-vars.sh && cd "$REPO"
{ date -u; git status --short; git fetch origin metrix-e2 && git rev-parse HEAD origin/metrix-e2; ls -d "$WORK/skel1b/202" 2>&1; ls -la metrix/skeleton/results/1b/only202 2>&1; nvidia-smi --query-gpu=name,memory.used,memory.total --format=csv; } 2>&1 | tee "$WORK/command_output/skel1b_pre202.txt"
```

核对：`git status --short` 没有输出；`rev-parse` 的两行相同；`$WORK/skel1b/202` 与 `metrix/skeleton/results/1b/only202` 都不存在；GPU 的 memory.used 接近 0。然后**原样再粘贴一次第 6 节的第三块命令**（`RUN_COMMIT=` 开头的那一块；输出追加到同一个文件 `skel1b_git.txt`），四项预期值相同；有一项不符：停下报告 Owner。四项都符合之后：

```bash
source ~/metrix-vars.sh && cd "$REPO"
cat > "$WORK/command_output/skel1b_run202.sh" <<'EOF'
set -o pipefail; source ~/metrix-vars.sh && cd "$REPO" || exit 1
{ $PY metrix/skeleton/run_skel.py --inputs "$INPUTS" --work "$WORK/skel1b/202" --config metrix/skeleton/module_config_1b.json --only 202; echo "exit=$?"; date -u; } 2>&1 | tee "$WORK/command_output/skel1b_run202.txt"
EOF
tmux new-window -n skel1b_run202 "bash $WORK/command_output/skel1b_run202.sh; echo exit=\$? >> $WORK/command_output/skel1b_run202.end"
```

这次运行做 `MODULE-202` 与 `MODES`，结果写到 `metrix/skeleton/results/1b/only202/`。`module:` 一行、退出码的含义同第 7 节。`skel1b_run202.end` 出现后再继续；不重跑。

## 10. 提交与推送：种子 202

```bash
source ~/metrix-vars.sh && cd "$REPO"
mkdir -p metrix/skeleton/results/1b/command_output
for f in skel1b_pre202.txt skel1b_run202.txt skel1b_run202.end; do { $PY -c "import sys; sys.stdout.buffer.write('SANDBOX：不是证据\n'.encode())"; cat "$WORK/command_output/$f"; } > "metrix/skeleton/results/1b/command_output/${f%.txt}.txt"; done
{ $PY -c "import sys; sys.stdout.buffer.write('SANDBOX：不是证据\n'.encode())"; cat "$WORK/command_output/skel1b_git.txt"; } > metrix/skeleton/results/1b/command_output/skel1b_git202.txt
ls -la metrix/skeleton/results/1b/only202 metrix/skeleton/results/1b/command_output
head -1 metrix/skeleton/results/1b/only202/skel_result.json metrix/skeleton/results/1b/only202/skel_summary.md
find "$WORK/skel1b/202/modules" -name 'MODULE-*.pt' -exec sha256sum {} +
git add metrix/skeleton/results/1b/only202/skel_result.json metrix/skeleton/results/1b/only202/skel_summary.md metrix/skeleton/results/1b/command_output/skel1b_pre202.txt metrix/skeleton/results/1b/command_output/skel1b_run202.txt metrix/skeleton/results/1b/command_output/skel1b_run202.end.txt metrix/skeleton/results/1b/command_output/skel1b_git202.txt
git diff --cached --stat
git commit -m "metrix skeleton: SKEL-1b seed 202 run on the A100 (SANDBOX, not evidence)"
git push origin metrix-e2
git status --short; git log --oneline -1; git rev-parse HEAD origin/metrix-e2
```

核对：`git diff --cached --stat` 只列出上面六个路径（`skel1b_git202.txt` 是 `skel1b_git.txt` 这时的复制件，含两次核对）；`head -1` 的两行以 `{"label": "SANDBOX：不是证据", "verdict": "INVALID",` 与 `SANDBOX：不是证据 · 判定：INVALID` 开头；模块文件哈希与摘要中的相同；最后两行相同。结果文件不存在时，从 `git add` 中去掉 `skel_result.json` 与 `skel_summary.md` 两项再提交，然后停下报告 Owner。push 被拒时用第 8 节的 pull 命令。

## 11. 合并、并排表、复核、提交

两个种子的结果文件都存在时做（`MODULE-202` 为 CUT 时照做：合并后的判定是 INVALID，如实提交）。合并要求两份结果的代码哈希、设备全名、尺子、模块配置、N 与 SB16 结果相同，否则 `REFUSED:`：

```bash
source ~/metrix-vars.sh && cd "$REPO"
{ date -u; $PY metrix/skeleton/skel_analysis.py --merge metrix/skeleton/results/1b/only101/skel_result.json metrix/skeleton/results/1b/only202/skel_result.json; echo "exit=$?"; $PY metrix/skeleton/skel_1b_table.py; echo "exit=$?"; } 2>&1 | tee "$WORK/command_output/skel1b_merge.txt"
{ date -u; $PY metrix/skeleton/skel_analysis.py metrix/skeleton/results/1b/merged/skel_result.json; echo "exit=$?"; } 2>&1 | tee "$WORK/command_output/skel1b_recompute.txt"
{ date -u; hostname; find "$WORK/skel1b" -name 'MODULE-*.pt' -exec ls -l {} + ; find "$WORK/skel1b" -name 'MODULE-*.pt' -exec sha256sum {} + ; df -h "$WORK"; } 2>&1 | tee "$WORK/command_output/skel1b_modules.txt"
for f in skel1b_merge.txt skel1b_recompute.txt skel1b_modules.txt; do { $PY -c "import sys; sys.stdout.buffer.write('SANDBOX：不是证据\n'.encode())"; cat "$WORK/command_output/$f"; } > "metrix/skeleton/results/1b/command_output/$f"; done
head -1 metrix/skeleton/results/1b/merged/skel_result.json metrix/skeleton/results/1b/merged/skel_summary.md
grep -c "lr 3" metrix/skeleton/results/1b/merged/skel_summary.md
git status --short
git add metrix/skeleton/results/1b/merged/skel_result.json metrix/skeleton/results/1b/merged/skel_summary.md metrix/skeleton/results/1b/command_output/skel1b_merge.txt metrix/skeleton/results/1b/command_output/skel1b_recompute.txt metrix/skeleton/results/1b/command_output/skel1b_modules.txt
git diff --cached --stat
git commit -m "metrix skeleton: SKEL-1b merged result and three-row table on the A100 (SANDBOX, not evidence)"
git push origin metrix-e2
git status --short; git log --oneline -1; git rev-parse HEAD origin/metrix-e2
```

核对：`skel1b_merge.txt` 中有两个 `exit=0`：第一个之上有 `merged 2 results into` 与 `verdict: 判定词`；第二个之上有三行并排表（`DIRECT`、`SKEL-1 的模块（lr 10×）`、`SKEL-1b 的模块（lr 3×）`）与 `appended to metrix/skeleton/results/1b/merged/skel_summary.md`。`skel1b_recompute.txt` 以 `exit=0` 结尾，其上有 `verdict recomputed: 判定词 (stored: 同一判定词)`、`analysis recomputed from` 一行以 `equal to the stored one` 结尾、`RESULT: PASS`。`skel1b_modules.txt` 列出两个模块文件（各 279065475 字节）与它们的 sha256，与两份摘要「模块文件」表中的相同。`head -1` 的两行以 `{"label": "SANDBOX：不是证据", "verdict": "` 与 `SANDBOX：不是证据 · 判定：` 开头，判定词相同（`MODULE_OK`、`MODULE_GAP`、`INVALID` 之一）；`grep -c` 打印 `2`（并排表的标题与第三行）；第一个 `git status --short` 只列出 `metrix/skeleton/results/1b/` 下的新路径（SKEL-1 的 `results/` 文件没有改动）；`git diff --cached --stat` 只列出上面五个路径；最后两行相同。合并或并排表被拒绝（`REFUSED:`）：照样提交已有的文件（从 `git add` 中去掉不存在的路径），然后停下报告 Owner。并排表只追加一次：不重复运行 `skel_1b_table.py`。

## 12. 之后

- 报告 Owner：全部提交的 hash；合并结果的判定词（第一行）与 `results/1b/merged/skel_summary.md` 的判定表原文；末尾的三行并排表原文；两个种子每个阶段的结果（REACHED / COARSE_JUMP / NEVER）、转换步与停止步，和 SKEL-1、DIRECT 并排；「挂与不挂的核对」表；两个模块文件的 sha256；MODES 单元（`mode=base`、`mode=rag` 与 E2B 记录是否相同）；每次运行的 GPU 秒数、`end_reason`、CUT 或 NOT_RUN 的单元；`test_guard_refused`（应为空）；设备全名（与 SB16 的是否相同）与主机名。**报告中写明：LoRA 学习率 9e-5（F 的 3 倍）是未验证的尝试值。**判定词的后果由 Review Gate 决定。
- 不提交：模型权重、模块文件（`$WORK/skel1b/101/modules/`、`$WORK/skel1b/202/modules/`）、`$WORK` 下的数据目录。机器上的文件不删除（删除需 Owner 指令）；**`$WORK/skel1b`、`$INPUTS`、`$VENV` 不得删除、不得移动**（模块文件只存在于这台机器上：终止机器之前是否要另存，由 Owner 决定）。是否终止（Terminate）机器由 Owner 决定。
