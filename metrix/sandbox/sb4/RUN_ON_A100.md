SANDBOX：不是证据

# SB4 · 在租用的 A100 上执行的命令（RUN_ON_A100.md）

依据：`metrix/sandbox/sb4/OWNER_MESSAGE.md`（Owner 2026-12-09 批准的 SB4 / SB5 准备任务，C 部分第 3 项：两份 RUN_ON_A100.md，同一台机器，先 SB4 后 SB5；每个运行提交自己的结果；同日第二条消息「采用办法 1，langdetect 设种子，GSM8K 用 512，继续」）；`metrix/CLAUDE.md` 第 11 节 b 款（SANDBOX）与第 12 节；`metrix/e1-v1b/RUNBOOK_A100_V1B.md`（下称“v1b 手册”）第 1 节、第 3.0–3.4 节；`metrix/sandbox/sb3/RUN_ON_A100.md`（SB3 的同类文件，本文件照它的结构写）。

本文件不是租卡的批准：租用 GPU 由 Owner 决定（`metrix/CLAUDE.md` 第 7 节）。SB4 的结果不参与任何 Gate，不进入任何正式结论。

分工：第 1 节由 Owner 在机器的终端中粘贴；第 2–8 节由机器上的 Executor（Claude Code）执行，Owner 也可以照原文粘贴。下面的命令只含 ASCII 字符，不含需要替换的占位符。SB4 结束（第 7 节推送之后）在同一台机器上接着做 SB5：`metrix/sandbox/sb5/RUN_ON_A100.md`，它沿用本文件第 1–5 节装好的环境与输入。

## 0. 前提与机器

- `metrix/sandbox/sb4/OWNER_MESSAGE.md` 已提交并推送到 `metrix-e2`（第一条消息：提交 d15ea5c；第二条消息「采用办法 1，langdetect 设种子，GSM8K 用 512，继续」追加于 SB4 的准备提交，即加入本文件的那个提交）。`run_sb4.py` 开始时核对：工作区中的这个文件与 `HEAD`、`origin/metrix-e2` 中的完全相同，否则拒绝运行（第 11 节 b 款）。
- 运行所用的提交：准备任务的报告写明（SB4 与 SB5 用同一个提交，即 SB5 准备提交或其后的修正提交）；第 1 节 (2a) 打印的 `git log --oneline -3` 的第一行应与之相同，不同则停下报告 Owner。`run_sb4.py` 把运行时的提交号与每个 SB4 脚本的 sha256 写进结果文件（`code_commit`、`code_sha256`）。
- 机器：单张 NVIDIA A100 80GB（PCIe 或 SXM4）。`run_sb4.py` 用 E2B 的设备检查（`metrix_e2b.compute.check_device`，正式模式：设备名以 `NVIDIA A100` 开头、显存 ≥ 79 GiB、库版本等于 v1b 锁定文件），不符即拒绝运行。`nvidia-smi` 的 CUDA Version ≥ 13.0，Linux x86_64，能访问 github.com、raw.githubusercontent.com、huggingface.co、pypi.org / files.pythonhosted.org（以及 claude.ai，若在机器上用 Claude Code）。
- **内存 ≥ 64 GB**（与 SB2、SB3 同一检查；SB5 在内存中保留一份约 6.9 GB 的 float32 快照）。不写 checkpoint 文件，训练出的模型只在内存中。
- **显存**（推算，`acceptance/estimate_stdout.txt` 的 memory 一节）：SB4 新增的 GPU 路径是方法 2–4 的 D2 式打分与生成。最大的是 chat-only 打分约 33.6 GB（= SB3 实测的模型加载峰值 13.8 GB + 一批 32 条、最长 791 token 的完整 logits 15.4 GB + 一层注意力 2.6 GB + MLP 1.9 GB）；GSM8K 生成约 22.6 GB（key-value cache 32 × 678 token 约 5.0 GB）。都低于 SB3 实测的完整 DEV 评测峰值 48.5 GB 与显存规则线 0.80 × 85.1 GB = 68.1 GB。
- **磁盘**：venv 约 6 GB、模型权重约 4.1 GB、非 TEST 输入约 0.1 GB、SB4 的新输入约 20 MB、生成的数据数 MB，合计约 11 GB。`owner_setup_a100.sh` 的 300 GB 检查不改，Owner 仍租 Container disk 350 GB（v1b 手册第 1 节）。运行期间不得 Stop。
- **TEST**：本文件的下载命令只下载非 TEST 输入（`sb3_data.py fetch`：不下载 MMLU 的 test parquet；`sb4_data.py fetch`：GSM8K 只下载 train 划分的一个文件，不碰 GSM8K 的 test 划分）；`run_sb4.py` 只生成 TRAIN 与 DEV 文件。SB4 的每个入口先装上 TEST 守卫（Python audit hook，`sb4_data.install_test_guard`）：打开 E2B 的 TEST 文件名、MMLU 与 GSM8K 的 test split 文件、`metrix/e2b/results/` 下的 TEST 明细目录与 TEST 结果 / 标记文件、`metrix/e2b/audit/`，以及 `metrix/e2b/results/` 下除 N 的 DEV 记录、第 1 步记录与 F-stage1、A-stage1、F-seq、A-seq、F-rep4 的运行记录（种子 101 / 202 / 303）以外的任何文件，一律以 PermissionError 拒绝（这台机器克隆的仓库中就有 E2B 的 TEST 结果文件）。被拒绝的路径写进结果文件的 `test_guard_refused`（应为空）。
- **新输入**（OWNER_MESSAGE.md A 部分第 3、4 项与第二条消息；全部固定在 `sb4_data.py`，下载后逐个核对，不符即停）：

| 输入 | 来源 | 文件 | 大小 | sha256 |
|---|---|---|---|---|
| GSM8K train | `openai/gsm8k`（dataset），revision `740312add88f781978c0658806c59bc2815b9866` | `main/train-00000-of-00001.parquet`（7473 行；只此一个文件） | 2306545 字节 | `ea82612ea9582142387730c793eb67d3b12849002bc0b7fa6f8efafa7351419d` |
| IFEval | `google/IFEval`（dataset），revision `966cd89545d6b6acfd7638bc708b98261ca58e84` | `ifeval_input_data.jsonl`（541 行） | 207111 字节 | `6a85310ca8ce15eff755aa08a3a4ff931c7e273e7515ebb3c492ea85fd8288f2` |
| 官方检查代码 | `google-research/google-research` commit `cd1487a47bbe6d08ab025cd7a522ca3da0c79a58`，目录 `instruction_following_eval/` | `evaluation_lib.py` | | `35decc06000718487f44d7deafa6d3f48a8ec0886281edf40162c0265b7d248c` |
| | | `instructions.py` | | `60e086f5342a03ce8e18b64bbcccf86308f523c08aa826707a562150a52f3edf` |
| | | `instructions_registry.py` | | `ec92d72c264f6d906978613085db262356174300370a3fffe6fefd5969ce9cfc` |
| | | `instructions_util.py` | | `a73797261eee5bf447e279d82a2b700b1bdd3cb1193412dbab1270a85832bc6b` |
| punkt_tab（第二条消息：办法 1，固定版本） | `nltk/nltk_data` commit `550b6625bcef1f2abff2ff770a5a0d272c9c6b2a` | `packages/tokenizers/punkt_tab.zip` | 4319076 字节 | `e57f64187974277726a3417ca6f181ec5403676c717672eef6a748a7b20e0106` |
| punkt_tab 解压后 | 同上 | `nltk_data/tokenizers/punkt_tab/`（77 个文件） | 10885330 字节 | 目录树 sha256 `bdec439fe57fada5f9aa0a7d9f2b73441077751ad9885efc4aab28624f6e9612`（`sb4_data.tree_sha256`） |
| 检查代码的依赖 | PyPI，`metrix/sandbox/sb4/requirements_ifeval.lock`（8 个版本，带哈希；第 3 节 s3_2b） | absl-py 2.5.1、cloudpickle 3.1.3、defusedxml 0.7.1、immutabledict 4.3.1、joblib 1.6.0、langdetect 1.0.9（sdist）、nltk 3.10.4、six 1.17.0 | | 见锁定文件 |

  langdetect 的种子固定为 0（第二条消息；`sb4_data.LANGDETECT_SEED`）。SB4 的 IFEval 150 条以后只可能放进 DEV（OWNER_MESSAGE.md A 部分第 4 项；结果文件的 `notes` 写明）。
- **SB4 做什么**（OWNER_MESSAGE.md A 部分）：N 的 D2 诊断（700 条，字母概率和的中位数与 p10 / p90、最常见的 10 个 token，acc_d2 与 E2B 的 N 记录核对）；前 200 条上 4 种打分方式（方法 1 = 现在的 D2），按代码中固定的规则选 D2'（中位字母概率和 ≥ 0.5 的方法中 N 的准确率最高者，相同取编号小的，没有则无 D2'），有 D2' 则在 700 条上打分；GSM8K train 200 条（种子 101 抽样）与 IFEval 150 条的贪心生成（chat template，thinking 关，最多 512 个新 token）；再从 N 出发在批 1 上训练 F 65 步、A 52 步、R-T 90 步（种子 101 的阶段 1 流，不检查），每个模型做完整的 DEV 评测、字母概率和、D2'、GSM8K、IFEval。
- **时间**：GPU 时间由脚本限制：累计 55 分钟起不再开始新的模型；任何操作按同类已测最大耗时 × 1.5（第一次按 `sb4_limits.SB4_FIRST_ESTIMATE`）预计会在 60 分钟之后结束则不开始（当前模型记为 CUT，后面的记为 NOT_RUN）；看门狗在 62 分钟结束进程（只防卡死）。每个模型结束后写一次结果文件。估算（`acceptance/estimate_stdout.txt`；训练步、评测、加载、state_sha256 是 E2B / SB3 在 A100 上的实测；D2 式打分按 FP32 FLOPs 推算；生成按每个解码步 0.035 / 0.060 / 0.100 秒推算，并假设每批都生成满 512 个 token，这台 A100 上没有这个模型的生成实测，是估算中最不确定的部分）：

| 情形 | 依据（推算） | 合计 | 预计跑不完的模型 |
|---|---|---|---|
| 预期 EXPECTED | 打分效率 0.85，解码步 0.035 秒 | 约 31.8 分钟 | 无 |
| 慢 SLOW | 打分效率 0.70，解码步 0.060 秒 | 约 44.5 分钟 | 无 |
| 最晚 LATEST | 打分以实测的完整 DEV 评测按 token 比例为上界，解码步 0.100 秒 | 各操作之和约 64.9 分钟 | R-T CUT（约 58.9 分钟时 GSM8K 的下一批按 × 1.5 规则不开始）；GSM8K 192 条、IFEval 128 条时 4 个模型都能做完（只是建议，运行不改条数） |

  另加环境安装与下载（v1b 手册第 7 节：约 1.5–2 小时）与数据生成（CPU，在 GPU 时钟开始之前）。

## 1. 开机（Owner）

在新开机器的终端中粘贴一次下面这一行。它从 `metrix-e2` 分支下载 `metrix/e1-v1b/scripts/owner_setup_a100.sh`（与 v1b 分支上的文件相同，本任务未改动），打印 sha256，再以文件运行：

```bash
cd ~ && { command -v curl >/dev/null 2>&1 || { apt-get update -y && apt-get install -y --no-install-recommends ca-certificates curl; }; } && curl -fsSL -o owner_setup_a100.sh https://raw.githubusercontent.com/leotree2020/OpenMythos/metrix-e2/metrix/e1-v1b/scripts/owner_setup_a100.sh && sha256sum owner_setup_a100.sh && bash owner_setup_a100.sh
```

脚本以非 0 退出（CUDA Version < 13.0、根分区可用 < 300 GB 等）：停止、退租，报告 Owner。脚本以 0 退出、最后一行为 `owner_setup_a100.sh: 完成` 之后，仓库已克隆到 `~/OpenMythos` 并检出了 `metrix-e1-v1b-protocol-v1`。脚本末尾打印的几组命令**不照打印的粘贴**，改为下面四块，分四次粘贴，上一块结束之后再粘贴下一块。

(1) git 身份与凭据缓存（替换脚本打印的第 (1) 组；凭据只缓存在内存中 7 天，机器终止后即消失）：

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
{ date -u; sha256sum ~/owner_setup_a100.sh "$REPO/metrix/e1-v1b/scripts/owner_setup_a100.sh"; git -C "$REPO" branch --show-current; git -C "$REPO" rev-parse HEAD; git -C "$REPO" config user.name; ls -d "$WORK/sb4" "$WORK/sb5" 2>&1; } 2>&1 | tee -a "$E"
```

核对：CUDA Version >= 13.0、NVIDIA A100 80GB、根分区可用 >= 300 GB、`free -g` 的 total >= 64；两个脚本的 sha256 相同；分支为 `metrix-e2`；user.name 为 `leotree2020`；最后两行是 `ls: cannot access '/root/metrix-run/work/sb4': No such file or directory` 与 `ls: cannot access '/root/metrix-run/work/sb5': No such file or directory`（SB4、SB5 的数据目录是新的；已存在则停下报告 Owner）。`~` 不是 `/root` 时，按 v1b 手册第 3.0 节末尾改路径。`PYTHONDONTWRITEBYTECODE=1`：E2B 与 SB3 的模块只读调用，不在它们的目录下写字节码缓存。

## 3. Python 与依赖（v1b 手册第 3.2 节，另加检查代码的依赖）

三条长命令，依次发送（上一条的核对通过之后再发下一条）：

```bash
# s3_2a
if [ "$(python3.13 --version 2>&1)" = "Python 3.13.18" ] && python3.13 -c 'import ensurepip, venv' 2>/dev/null; then
  echo "export PY313=$(command -v python3.13)" >> ~/metrix-vars.sh
else
  python3 -m venv ~/uv-tool && ~/uv-tool/bin/python -m pip install uv==0.13.10 \
  && { ~/uv-tool/bin/uv --version; env | grep '^UV_' | sed 's/=.*/=<set>/'; ~/uv-tool/bin/uv python list 3.13.18 --only-downloads --show-urls; ~/uv-tool/bin/uv python install 3.13.18; } 2>&1 | tee -a "$E" \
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

## 4. 设备与库（v1b 手册第 3.3 节，不变）

```bash
{ date -u; $PY -c "import torch, socket; print(torch.__version__, torch.version.cuda, torch.cuda.is_available(), torch.cuda.get_device_name(0), torch.cuda.get_device_properties(0).total_memory, socket.gethostname())"; } 2>&1 | tee -a "$E"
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

核对：`fetch.txt` 中 `sb3_fetch` 一段有 `not downloaded: d2_test_source (SB3 reads no TEST)`；`sb4_fetch` 一段有 8 行 `= SB4 fixed value`（gsm8k_train、ifeval_input、4 个 ifeval_checker、punkt_tab_zip、punkt_tab_tree，sha256 同第 0 节的表）、`GSM8K sample: 200 train rows ...; first 10 rows [5085, 4989, 7283, 2328, 1955, 1557, 615, 6581, 4706, 127]` 与 `IFEval sample: 150 prompts ...; keys [1001, 2359, 1216, 24, ...`；`find "$INPUTS" -name '*.parquet'` 只列出四个文件：anchor 的 parquet、`d2_source/all/validation-00000-of-00001.parquet`、`qa_source/all/dev-00000-of-00001.parquet`、`gsm8k_source/main/train-00000-of-00001.parquet`：

```bash
source ~/metrix-vars.sh && { date -u; find "$INPUTS" -name '*.parquet'; du -sh "$INPUTS"; } 2>&1 | tee -a "$WORK/command_output/fetch.txt"
```

## 6. SB4 运行（长命令 `sb4_run`）

在 tmux 的单独窗口中运行，写结束标记：

```bash
source ~/metrix-vars.sh && cd "$REPO"
cat > "$WORK/command_output/sb4_run.sh" <<'EOF'
set -o pipefail; source ~/metrix-vars.sh && cd "$REPO" || exit 1
{ $PY metrix/sandbox/sb4/run_sb4.py --inputs "$INPUTS" --work "$WORK/sb4"; echo "exit=$?"; date -u; } 2>&1 | tee "$WORK/command_output/sb4_run.txt"
EOF
tmux new-window -n sb4_run "bash $WORK/command_output/sb4_run.sh; echo exit=\$? >> $WORK/command_output/sb4_run.end"
```

`run_sb4.py` 依次：装上 TEST 守卫；核对 Owner 消息已入库；读取 E2B 的冻结文件与合同，核对计划（F / A / R-T 都是批 1 的阶段 1，步数 65 / 52 / 90 等于 E2B F-stage1-101、A-stage1-101 与 SB3 R-T-s1 记录的 s*）；确定性设置同 E2B；设备检查；按 E2B 的规则生成非 TEST 数据到 `$WORK/sb4/data`，逐个核对 E2B 冻结的参考哈希与 E2B 第 1 步记录的哈希；核对新输入的哈希，加载官方 IFEval 检查代码（nltk_data 只用固定的 punkt_tab，langdetect 种子 0）；GPU 时钟开始；模型依次为 N、F、A、R-T（N 第一次加载后核对 state_sha256 与 E2B 的 N 记录相同）。每个模型结束后重写一次 `metrix/sandbox/sb4/results/sb4_result.json` 与 `sb4_summary.md`；GPU 工作结束、GPU 时钟停止之后，在 CPU 上算各列的区间（bootstrap），再写一次。数据生成在 GPU 时钟开始之前，在 CPU 上进行（SB3 的同一步骤在 CPU 容器上实测约 19 秒）。

进度：`tmux select-window -t sb4_run`，或 `tail -5 "$WORK/command_output/sb4_run.txt"`。

`sb4_run.end` 的预期为 `exit=0`（包装命令的退出码）；`run_sb4.py` 自己的退出码是 `sb4_run.txt` 倒数第二行的 `exit=`：

| 值 | 含义 | 结果文件 |
|---|---|---|
| `exit=0` | 4 个模型做完，或按时间规则正常结束（`end_reason` 写明；CUT / NOT_RUN 的模型在表中标出） | 已写出 |
| `exit=3` | 显存规则停止（某次操作的 max_memory_reserved > 0.80 × 总显存） | 已写出 |
| `exit=4` | 看门狗结束进程（GPU 时钟 62 分钟仍未停止：卡死） | 只有上一个模型结束时写出的部分 |
| `exit=1` | 其他停止（`end_reason` 与 `traceback` 写明；GPU 时钟开始之前停止时不写结果文件，只有 `sb4_run.txt`） | 视停止位置 |

`.end` 出现后再继续。不论退出码，只要结果文件存在，就做第 7 节的提交；不重跑（是否重跑由 Owner 决定）。

## 7. 提交与推送（只 `git add` `metrix/sandbox/sb4/results/` 下的明确路径）

命令输出复制到 `results/command_output/`，每个复制件开头加一行 `SANDBOX：不是证据`（标签由 Python 以 \u 转义写出；复制件的文件名：`sb4_run.txt`、`sb4_run.end.txt`、`env.txt`、`fetch.txt`）：

```bash
source ~/metrix-vars.sh && cd "$REPO"
mkdir -p metrix/sandbox/sb4/results/command_output
for f in sb4_run.txt sb4_run.end env.txt fetch.txt; do { $PY -c "import sys; sys.stdout.buffer.write('SANDBOX：不是证据\n'.encode())"; cat "$WORK/command_output/$f"; } > "metrix/sandbox/sb4/results/command_output/${f%.txt}.txt"; done
ls -la metrix/sandbox/sb4/results metrix/sandbox/sb4/results/command_output
git add metrix/sandbox/sb4/results/sb4_result.json metrix/sandbox/sb4/results/sb4_summary.md metrix/sandbox/sb4/results/command_output/sb4_run.txt metrix/sandbox/sb4/results/command_output/sb4_run.end.txt metrix/sandbox/sb4/results/command_output/env.txt metrix/sandbox/sb4/results/command_output/fetch.txt
git diff --cached --stat
git commit -m "metrix: SB4 results on the A100 (SANDBOX, not evidence)"
git push origin metrix-e2
git status --short; git log --oneline -1
```

核对：`git diff --cached --stat` 只列出上面六个路径；结果文件不存在时（第 6 节 `exit=1` 的早期停止），从 `git add` 中去掉 `sb4_result.json` 与 `sb4_summary.md` 两项再提交命令输出。`git push` 只做普通推送，不 force push，不推送标签，不经 PR。push 因远端有新提交被拒时：`git pull --no-rebase origin metrix-e2` 之后再 push 一次，仍失败则停下报告 Owner。

## 8. 之后

- 报告 Owner：最后的提交号、`sb4_summary.md` 的各表、选出的 D2'（或「无 D2'」）、`end_reason`、GPU 秒数、设备全名与主机名、CUT / NOT_RUN 的模型、`test_guard_refused`（应为空）。
- 接着在同一台机器上做 SB5：`metrix/sandbox/sb5/RUN_ON_A100.md`（不重装环境，不重新下载；SB5 读取本节提交的 `metrix/sandbox/sb4/results/sb4_result.json` 中选出的 D2'）。SB4 的退出码不为 0 时先报告 Owner，由 Owner 决定是否做 SB5。
- 不提交：模型权重、`$WORK` 下的数据目录。机器上的文件不删除（删除需 Owner 指令）。
- 终止（Terminate）机器由 Owner 在 SB5 推送之后决定。
