SANDBOX：不是证据

# SKEL-3 · 在租用的 A100 上执行的命令（RUN_ON_A100_3.md）

依据：`metrix/skeleton/OWNER_MESSAGE_3.md`（Owner 2026-12-23 的 SKEL-3 准备任务，D 部分）；`metrix/skeleton/README.md` 第 11 节（配方、各段、判读线）；`metrix/CLAUDE.md` 第 11 节 b 款（SANDBOX）与第 12 节；`metrix/base4b/RUN_ON_A100.md`（机器与第 1–5 节的命令照录，只改文件名）。

本文件不是租卡的批准：租用 GPU 由 Owner 决定（`metrix/CLAUDE.md` 第 7 节）。SKEL-3 的结果不参与任何 Gate，不进入任何正式结论。

**不在机器上改代码；任何核对不符，停下报告 Owner。**

分工：第 1 节由 Owner 在新机器上粘贴；第 2–9 节可交给机器上的 Executor（Claude Code），Owner 也可以照原文粘贴。命令不含需要替换的占位符。顺序：开机、环境、依赖、设备与输入下载、Owner 的运行消息、核对、运行（一次）、入库、报告。

## 0. 前提、做什么、怎样判定、要多久

- **做什么**（一条命令 `run_skel3.py`，一个 60 分钟的 GPU 时钟，五段，顺序固定）：
  1. `base`：Qwen/Qwen3-4B 不训练（N），答 exam_v1 DEV 360 题的提示 (a)，字母打分（base_select 的同一个函数）；与 base_select 的 qwen3-4b (a) 逐题比，不同记 `BASE_MISMATCH`（不停）。
  2. `rag`：同一个 N，`open_mode("rag")` 对规则手册的 84 个小节检索（k=4），核对检索结果与 exam_v1 记录的相同（不同记 `RAG_MISMATCH`，不停）；按提示 (c) 原文字母打分。
  3. `train`：按 base4b 的配方 B 训练 exam_v1 的 84 句规则句 120 步（每步 8 句，种子 101）；第 40、80 步后各做一次轻检查（exam (a) 字母打分 + D2'）。
  4. `delta`：求位模式差量，存到仓库外（`$WORK/skel3/modules/`）；摘下应等于 N；经 `open_mode("module")` 重新挂上应等于训练后。
  5. `module`：挂上状态下做全检查（exam (a)、D1-diff、D2'、GSM8K 200、IFEval 150）；做完摘下，核对等于 N。
- **模型**：`Qwen/Qwen3-4B @ 1cfa9a7208912126459214e8b04321603b3df60c`（`metrix/CLAUDE.md` 第 2 节）。权重由 `run` 自己下载到 `$INPUTS/base4b/qwen3-4b`（目录名沿用 base4b 的），逐文件 sha256 与 base_select 的记录相同才继续；4B 的分词器文件与 E2B 的相同才继续。加载后 N 的 `state_sha256` 须等于 base4b 记录的 `dd1f10e08239268598946851b5a4b1ea9adf8d6c13f4ae9a899c49e6ef140be7`，否则停（退出码 2）。**不下载 1.7B 的权重。**
- **判读线**（`README.md` 第 11.4 节，运行日不得改；由程序写进 `results/3/skel3_result.json` 的 `verdicts`）：每个检查点一个词 `MODULE_GAIN_NO_DAMAGE` / `MODULE_GAIN_WITH_DAMAGE`（列出尺子）/ `MODULE_NO_GAIN`，40、80 步加后缀 `_LIGHT`；rag 一个词 `RAG_GAIN` / `RAG_NO_GAIN`；骨架机械项 `DELTA_OK_4B` / `DELTA_FAIL_4B`。
- **GPU 时钟**：60 分钟，**从 `run` 命令开始起算，含下载**（第 7 节那条命令）。记在 `$WORK/skel3/clock.json`。累计 55 分钟起不再开始新的一段；60 分钟时进程硬停（退出码 3）。每一段做完，程序把 `results/3/` 下的结果文件按明确路径 `git add`、提交、推送，然后才开始下一段。第 2–6 节（环境安装、输入下载、`--preflight`）不计入这 60 分钟，但机器在计费。
- **只运行一次**：`results/3/` 下已有文件时程序拒绝运行（已有记录不覆盖）。除第 7 节写明的情形外不重发运行命令。
- **机器**：与 base4b 相同：Runpod，单张 NVIDIA A100 80GB PCIe，同一模板，350 GB 盘。程序核对 GPU 型号字符串含 `A100` 与 `80GB`，不符即拒绝。`nvidia-smi` 的 CUDA Version >= 13.0。能访问 github.com、raw.githubusercontent.com、huggingface.co、pypi.org / files.pythonhosted.org。内存 >= 64 GB（差量在 CPU 内存里约 16.1 GB，写文件、读文件时短时再多一份；推算）。
- **磁盘**：`$WORK/skel3` 所在分区在运行前须有 2 × 4,022,468,096 × 4 + 10^9 = 33,179,744,768 字节（约 33.2 GB）可用，由程序强制，不足即停。差量文件约 16.1 GB（4,022,468,096 个值 × 4 字节 = 16,089,872,384 字节，加很小的文件头；是按格式算出的，4B 上没有实测）。另需 4B 文件 8.1 GB（实测：base_select 的记录）与非 TEST 输入约 1 GB 以内。`owner_setup_a100.sh` 检查根分区可用 >= 300 GB。
- **TEST**：下载命令只下载非 TEST 输入；`run_skel3.py` 入口先装上 SB4 的 TEST 守卫，只生成 TRAIN 与 DEV 文件，只评测 DEV；被拒绝的路径写进 `skel3_result.json` 的 `test_guard_refused`（应为空）。
- **确定性设置**：程序在任何 CUDA 操作之前先做 E2B 的确定性设置（含 `CUBLAS_WORKSPACE_CONFIG=:4096:8`），之后才读 GPU 型号；第 2 节的变量文件也导出这个变量。
- **时间与显存**（除注明「实测」的以外都是**推算**；这条流程在 4B 上没有跑过。逐项见 `acceptance/3/estimate_stdout.txt`，由 `skel3_estimate.py` 打印）：
  - 实测（base4b，2026-12-23，同型号卡，4B）：加载 11–13 秒；`state_sha256` 一次 60.5 秒；D2' 154 秒；GSM8K 200 题 241 秒；IFEval 150 条 186 秒；完整 DEV 评测 254 秒；配方 B 每步中位 0.63 秒（最慢 0.99 秒）、峰值 48.9 GB allocated / 50.8 GB reserved；准备加下载 30 秒。
  - 实测（base_select，2026-12-21，4B，bf16）：(a)(b) 共 720 次前向 25.6 秒。
  - 实测（SKEL-2，1.7B）：求差 4.5 秒、保存 12–15 秒、文件 sha256 4.7 秒、挂或摘 4.5–7 秒、读回并挂上 31–35 秒；换到 4B 乘 2.34（参数量比）。
  - 推算，各段：准备与下载 0.5–3 分钟；`base` 1.5–1.9 分钟；`rag` 0.8–2.5 分钟；`train` 6.9–9.5 分钟（其中 120 步 1.3–3 分钟，两次轻检查各约 3 分钟）；`delta` 6.4–6.8 分钟（其中 4 次 `state_sha256` 共 4 分钟）；`module` 12–24 分钟（上限按训练后的模型每题都写满 512 个 token 算）。**合计约 28–48 分钟**，在 55 分钟之内；`module` 段最晚约在第 25 分钟开始。
  - 推算，显存：训练峰值约 49–51 GB（规则句比 E2B 的句子长，会略高）；`delta` 段 GPU 上同时有训练后的模型与第二个 N，约 32 GB。
  - 没有实测依据的两项：提示 (c) 的打分时间（提示长约 3.3 倍）；训练后模型的生成长度。前者偏长只影响 `rag` 段；后者偏长时 `module` 段可能做不完，已做完的段不受影响。

## 1. 开机（Owner）

照 base4b 手册第 1 节。在新开机器的终端中粘贴一次下面这一行。它从 `metrix-e2` 分支下载 `metrix/e1-v1b/scripts/owner_setup_a100.sh`（本任务未改动；sha256 `83caf2f505ee51685ce7b96cf76c0e3b8dfab02976ef81bfc250d111ebdfb6fc`），打印 sha256，再以文件运行：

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
export OUT="$WORK/command_output"
export PYTHONDONTWRITEBYTECODE=1
export CUBLAS_WORKSPACE_CONFIG=:4096:8
EOF
source ~/metrix-vars.sh
mkdir -p "$OUT"
{ date -u; hostname; nvidia-smi; nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv; python3.13 --version; df -h / "$WORK"; free -g; } 2>&1 | tee -a "$OUT/s3_env.txt"
{ date -u; sha256sum ~/owner_setup_a100.sh "$REPO/metrix/e1-v1b/scripts/owner_setup_a100.sh"; git -C "$REPO" branch --show-current; git -C "$REPO" rev-parse HEAD; git -C "$REPO" config user.name; echo "CUBLAS_WORKSPACE_CONFIG=$CUBLAS_WORKSPACE_CONFIG"; ls -d "$WORK/skel3" "$REPO/metrix/skeleton/results/3" 2>&1; } 2>&1 | tee -a "$OUT/s3_env.txt"
```

核对：CUDA Version >= 13.0；GPU 为 NVIDIA A100 80GB；`free -g` 的 total >= 64；`df -h` 中 `/` 的可用 >= 300G；两个脚本的 sha256 相同（`83caf2f5` 开头）；分支为 `metrix-e2`；user.name 为 `leotree2020`；一行 `CUBLAS_WORKSPACE_CONFIG=:4096:8`；最后两行是两个 `ls: cannot access` 开头的行（`$WORK/skel3` 与 `results/3` 目录都还不存在；已存在则停下报告 Owner）。`~` 不是 `/root` 时停下报告 Owner。

## 3. Python 与依赖

四条长命令，依次发送（上一条的核对通过之后再发下一条）。与 base4b 手册第 3 节相同，只是输出文件名不同。

```bash
# s3_2a
if [ "$(python3.13 --version 2>&1)" = "Python 3.13.18" ] && python3.13 -c 'import ensurepip, venv' 2>/dev/null; then
  echo "export PY313=$(command -v python3.13)" >> ~/metrix-vars.sh
else
  python3 -m venv ~/uv-tool && ~/uv-tool/bin/python -m pip install uv==0.13.10 \
  && { ~/uv-tool/bin/uv --version; env | grep '^UV_' | sed 's/=.*/=set/'; ~/uv-tool/bin/uv python list 3.13.18 --only-downloads --show-urls; ~/uv-tool/bin/uv python install 3.13.18; } 2>&1 | tee -a "$OUT/s3_env.txt" \
  && echo "export PY313=$(~/uv-tool/bin/uv python find --managed-python 3.13.18)" >> ~/metrix-vars.sh
fi
source ~/metrix-vars.sh
{ date -u; echo "PY313=$PY313"; "$PY313" -c 'import platform, sys; print(platform.python_implementation(), platform.python_version()); print(sys.version)'; } 2>&1 | tee -a "$OUT/s3_env.txt"
```

核对：`s3_env.txt` 中最后一个 `PY313=` 行的下一行是 `CPython 3.13.18`；否则停下报告 Owner。

```bash
# s3_2
cd "$REPO" && "$PY313" -m venv "$VENV" 2>&1 | tee -a "$OUT/s3_env.txt"
echo 'export PY="$VENV/bin/python"' >> ~/metrix-vars.sh && source ~/metrix-vars.sh
mkdir -p "$VENV.tmp" && { date -u; $PY -m pip install --no-cache-dir pip==26.3 && TMPDIR="$VENV.tmp" $PY -m pip install --no-cache-dir --require-hashes --no-deps -r metrix/e1-v1b/requirements.lock && $PY -m pip check; } 2>&1 | tee -a "$OUT/s3_env.txt"
```

核对：`s3_env.txt` 的最后一行是 `No broken requirements found.`。

```bash
# s3_2b: the IFEval checker's dependencies (langdetect is an sdist, built with the venv's setuptools from the v1b lock)
source ~/metrix-vars.sh && cd "$REPO" && { date -u; TMPDIR="$VENV.tmp" $PY -m pip install --no-cache-dir --require-hashes --no-deps --no-build-isolation -r metrix/sandbox/sb4/requirements_ifeval.lock && $PY -m pip check && $PY -m pip freeze --all | grep -E '^(absl-py|cloudpickle|defusedxml|immutabledict|joblib|langdetect|nltk|six)=='; } 2>&1 | tee -a "$OUT/s3_env.txt"
```

核对：`s3_env.txt` 最后 9 行是 `No broken requirements found.` 与 8 个版本 `absl-py==2.5.1`、`cloudpickle==3.1.3`、`defusedxml==0.7.1`、`immutabledict==4.3.1`、`joblib==1.6.0`、`langdetect==1.0.9`、`nltk==3.10.4`、`six==1.17.0`。

```bash
# s3_2c: bitsandbytes for recipe B (one wheel, pinned by hash; its dependencies torch, numpy, packaging are in the v1b lock)
source ~/metrix-vars.sh && cd "$REPO" && { date -u; TMPDIR="$VENV.tmp" $PY -m pip install --no-cache-dir --require-hashes --no-deps -r metrix/base4b/requirements_base4b.lock && $PY -m pip check && $PY -m pip freeze --all | grep -E '^bitsandbytes=='; } 2>&1 | tee -a "$OUT/s3_env.txt"
```

核对：`s3_env.txt` 最后两行是 `No broken requirements found.` 与 `bitsandbytes==0.51.0`。

## 4. 设备、库与输入下载（只下载非 TEST 输入；不下载任何模型权重）

```bash
source ~/metrix-vars.sh && { date -u; $PY -c "import torch, transformers, huggingface_hub, bitsandbytes, socket; from bitsandbytes.optim import AdamW8bit; print(torch.__version__, transformers.__version__, huggingface_hub.__version__, bitsandbytes.__version__, torch.version.cuda, torch.cuda.is_available(), torch.cuda.get_device_name(0), torch.cuda.get_device_properties(0).total_memory, socket.gethostname())"; } 2>&1 | tee -a "$OUT/s3_env.txt"
```

核对：前四项为 `2.11.0` 开头、`5.22.2`、`2.4.0`、`0.51.0`；第六项为 `True`；设备名含 `A100` 与 `80GB`（是否就是 `NVIDIA A100 80GB PCIe` 记下来，报告时写明）。bitsandbytes 导入时若打印与 CUDA 库有关的报错（不是 warning），停下报告 Owner。

三条下载命令，依次发送；每条的预期：退出码 0，最后一行 `RESULT: PASS`。4B 的权重不在这里下载（由第 7 节的 `run` 在 GPU 时钟之内下载）。Dolly 不被 SKEL-3 使用，但共用的准备代码（`run_sb6.common_setup`）核对它的哈希，所以照 SB6 下载。

```bash
# sb3_fetch: Qwen tokenizer, parcae tokenizer, anchor parquet, MMLU validation parquet, MMLU dev parquet (no TEST parquet)
source ~/metrix-vars.sh && cd "$REPO" && { date -u; $PY metrix/sandbox/sb3/sb3_data.py fetch --inputs "$INPUTS"; } 2>&1 | tee -a "$OUT/s3_fetch.txt"
```

```bash
# sb4_fetch: GSM8K train split only, IFEval, the official checker (4 files), punkt_tab (zip and unpacked); all pinned
source ~/metrix-vars.sh && cd "$REPO" && { date -u; $PY metrix/sandbox/sb4/sb4_data.py fetch --inputs "$INPUTS"; } 2>&1 | tee -a "$OUT/s3_fetch.txt"
```

```bash
# sb6_fetch: Dolly 15k at the pinned revision (one file), then the checks of every SB4 input
source ~/metrix-vars.sh && cd "$REPO" && { date -u; $PY metrix/sandbox/sb6/sb6_data.py fetch --inputs "$INPUTS"; } 2>&1 | tee -a "$OUT/s3_fetch.txt"
```

核对：`s3_fetch.txt` 中 `sb3_fetch` 一段有 `not downloaded: d2_test_source (SB3 reads no TEST)`；`sb4_fetch` 一段有 8 行 `= SB4 fixed value`；`sb6_fetch` 一段最后一行 `RESULT: PASS`。再列出下载的数据文件：只应有四个 parquet（anchor、`d2_source/all/validation-00000-of-00001.parquet`、`qa_source/all/dev-00000-of-00001.parquet`、`gsm8k_source/main/train-00000-of-00001.parquet`）、IFEval 的 `ifeval_input_data.jsonl` 与一个 Dolly 文件；没有任何 `.safetensors`：

```bash
source ~/metrix-vars.sh && { date -u; find "$INPUTS" \( -name '*.parquet' -o -name '*.jsonl' -o -name '*.safetensors' \) | grep -v '/\.cache/'; du -sh "$INPUTS"; } 2>&1 | tee -a "$OUT/s3_fetch.txt"
```

有一项不符：停下报告 Owner。

## 5. Owner 的运行消息（`OWNER_RUN_APPROVAL_3.md`）

先把 Owner 的运行消息存为 `metrix/skeleton/OWNER_RUN_APPROVAL_3.md`（消息原文与收到时间 JST、UTC；格式同 `metrix/base4b/OWNER_RUN_APPROVAL.md`，前三行内含一行 `SANDBOX：不是证据`），由 Executor 写文件；然后只加这一个路径，提交并推送（在任何 GPU 操作之前）。Owner 自己粘贴命令、没有运行消息文件时跳过这一块：

```bash
cd ~/OpenMythos && head -3 metrix/skeleton/OWNER_RUN_APPROVAL_3.md
git add metrix/skeleton/OWNER_RUN_APPROVAL_3.md
git diff --cached --stat
git commit -m "metrix skeleton: SKEL-3 Owner run approval for the A100 (SANDBOX: not evidence)"
git push origin metrix-e2
git status --short; git rev-parse HEAD origin/metrix-e2
```

核对：`git diff --cached --stat` 只列出这一个路径；最后两行相同。

## 6. 开始前的核对（`--preflight`；不计入 GPU 时钟）

```bash
source ~/metrix-vars.sh && cd "$REPO" && { date -u; hostname; git config user.name; git config user.email; git status --short; git log --oneline -3; $PY metrix/skeleton/run_skel3.py --inputs "$INPUTS" --work "$WORK/skel3" --preflight; echo "exit=$?"; grep -c '1cfa9a7208912126459214e8b04321603b3df60c' metrix/CLAUDE.md; ls "$WORK/skel3/clock.json" metrix/skeleton/results/3 2>&1; nvidia-smi --query-gpu=name,memory.used,memory.total --format=csv; df -h "$INPUTS" "$WORK"; free -g; } 2>&1 | tee -a "$OUT/s3_preflight.txt"
```

核对（逐项；有一项不符：停下报告 Owner）：

1. 第三、四行为 `leotree2020` 与 `useki303@gmail.com`；`git status --short` 没有输出。
2. 确定性设置：一行 `determinism set before any CUDA operation: CUBLAS_WORKSPACE_CONFIG=:4096:8`，其后一行 `CUBLAS_WORKSPACE_CONFIG=:4096:8 (set before any CUDA operation)`。
3. 分支头：一行 `branch metrix-e2 head` 加 40 位 hash，以 `(= origin/metrix-e2)` 结尾。把这个 hash 记下来，报告时写明（它也会写进 `skel3_result.json` 的 `run_commit`）。
4. 4B 的 revision：一行 `metrix/CLAUDE.md holds: Qwen/Qwen3-4B @ 1cfa9a7208912126459214e8b04321603b3df60c`；一行 `base_select recorded Qwen/Qwen3-4B @ 1cfa9a7208912126459214e8b04321603b3df60c: 10 files, 4022468096 parameters`；`grep -c` 打印 `1`。
5. exam_v1 数据：一行 `exam_v1 data:` 开头，含 `files equal to the sha256 of its README`，括号里是各文件名与 sha256 的前 12 位。
6. base4b 的 N 记录：一行 `base4b's N record: state_sha256 dd1f10e08239268598946851b5a4b1ea9adf8d6c13f4ae9a899c49e6ef140be7; D1-diff reference NLL 3.0678612525822118; D2' 17/25, GSM8K 93/100, IFEval loose 113/150`。
7. `results already there: none`。
8. 磁盘：一行 `free disk in` 开头，可用字节数 >= `33179744768`。
9. GPU 型号：一行 `GPU` 开头，名称含 `A100` 与 `80GB`。
10. `bitsandbytes 0.51.0 (AdamW8bit imported)`。
11. `RESULT: PASS` 与 `exit=0`。
12. 两个 `ls: cannot access` 开头的行（时钟文件与 `results/3` 都还不存在）；GPU 的 memory.used 接近 0；`free -g` 的 total >= 64。

权重文件的 sha256 不在这一步核对（权重此时可能还没有下载）：由第 7 节的 `run` 在下载之后、加载之前核对并写进 `skel3_result.json`，不符即停（退出码 2，不加载模型）。

## 7. 运行（一条命令；60 分钟的 GPU 时钟从这里开始，含下载）

运行期间不要从别处向 `metrix-e2` 推送（程序每段做完都推送；推送被拒绝会使运行停下）。

```bash
source ~/metrix-vars.sh && cd "$REPO" && { date -u; $PY metrix/skeleton/run_skel3.py --inputs "$INPUTS" --work "$WORK/skel3"; echo "exit=$?"; date -u; nvidia-smi --query-gpu=name,memory.used --format=csv; } 2>&1 | tee -a "$OUT/s3_run.txt"
```

每段做完打印一行 `segment 段名: 状态; 说明 (GPU clock 秒数); committed and pushed`，此时它的结果已提交并推送。结束时的四种情况：

1. `RESULT: DONE`、`exit=0`：程序按记录走完（各判定词在它上面的几行：`step 40:`、`step 80:`、`step 120:`、`rag:`、`delta:`、`marks:`；不论判定词是什么都是这个退出码）。进入第 8 节。
2. `exit=3`（输出里有 `hard stop`）：60 分钟硬停。**不重发运行命令**（已有结果文件，程序会拒绝）。正在做的那一段在 `skel3_result.json` 里的状态是 `RUNNING`，没测到的项列在各判定词的 `incomplete` 里。进入第 8 节（把结果文件按现状提交），报告 Owner。
3. `STOP: 原因`、`RESULT: STOPPED`、`exit=2`：某项核对不符（例如下载的文件与 base_select 的记录不同、N 的 `state_sha256` 不是 base4b 记录的、加载后的参数量不是 4022468096、配方的数字与 E2B 冻结的合约不同、磁盘不足、git 失败）。不重发运行命令。`results/3/` 下已有文件时进入第 8 节把它们按现状提交；然后报告 Owner。
4. `REFUSED: 原因`、`exit=1`，或其他报错与 traceback：停下报告 Owner；`results/3/` 下已有文件时先做第 8 节。

唯一允许重发的情形：`exit=1` 或 `exit=2` 发生在任何结果文件写出之前（下面的命令第一行是 `ls: cannot access`），且 Owner 在看过原因后同意。时钟不重新计时（`clock.json` 保留第一次的开始时间）。

```bash
source ~/metrix-vars.sh && cd "$REPO" && ls metrix/skeleton/results/3 2>&1; cat "$WORK/skel3/clock.json"
```

## 8. 结果与命令输出入库

程序在每段之后已经提交过结果；最后一次写入（例如把没开始的段记为 `NOT_RUN`）可能还没提交。下面的命令把 `results/3/` 下程序写出的文件按明确的文件名加入，再把命令输出复制到 `results/3/command_output/`（每个复制件开头加一行 `SANDBOX：不是证据`）。差量文件留在 `$WORK/skel3/modules/`，不入库：

```bash
source ~/metrix-vars.sh && cd "$REPO"
head -c 300 metrix/skeleton/results/3/skel3_result.json; echo
git status --short
for f in skel3_result.json skel3_summary.md train_loss.jsonl exam_base.jsonl exam_rag.jsonl exam_step40.jsonl exam_step80.jsonl exam_module.jsonl rulers_step40.json rulers_step80.json rulers_module.json; do if [ -f "metrix/skeleton/results/3/$f" ]; then git add "metrix/skeleton/results/3/$f"; fi; done
mkdir -p metrix/skeleton/results/3/command_output
for f in s3_env.txt s3_fetch.txt s3_preflight.txt s3_run.txt; do { $PY -c "import sys; sys.stdout.buffer.write('SANDBOX：不是证据\n'.encode())"; cat "$OUT/$f"; } > "metrix/skeleton/results/3/command_output/$f"; done
git add metrix/skeleton/results/3/command_output/s3_env.txt metrix/skeleton/results/3/command_output/s3_fetch.txt metrix/skeleton/results/3/command_output/s3_preflight.txt metrix/skeleton/results/3/command_output/s3_run.txt
git diff --cached --stat
git commit -m "metrix skeleton: SKEL-3 results as they stand and command output of the A100 run (SANDBOX: not evidence)"
git push origin metrix-e2
git status --short; git log --oneline -8; git rev-parse HEAD origin/metrix-e2
ls -l "$WORK/skel3/modules"/*/ 2>&1; df -h "$WORK"
```

核对：`head -c 300` 的第二行是 `"label": "SANDBOX：不是证据"`；`git diff --cached --stat` 只列出 `metrix/skeleton/results/3/` 下的路径；最后一个 `git status --short` 没有输出；`rev-parse` 的两行相同。推送被拒绝（远端有新的提交）时执行下面一行，两行 hash 相同即可；仍失败则停下报告 Owner：

```bash
cd ~/OpenMythos && git pull --no-rebase origin metrix-e2 && git push origin metrix-e2 && git rev-parse HEAD origin/metrix-e2
```

## 9. 报告、之后

- 报告 Owner：全部提交的 hash；`verdicts` 原文（三个检查点各一个词与 `incomplete`、rag 的词、`DELTA_OK_4B` 或 `DELTA_FAIL_4B`、`marks`）；不写推荐；五段各自的状态；base (a)、rag (c)、40 / 80 / 120 步 (a) 的分类型正确数与对 base 的差；各把尺子的数值、起点与变差；loss 的首末值与每步秒数、训练峰值显存；差量文件的字节数与 sha256、各 `state_sha256`；`BASE_MISMATCH` 时不同的题数；GPU 时钟总秒数与各段秒数；设备全名与主机名；`test_guard_refused`。数值都是第一次实测；噪声线是沿用 E2B 在 1.7B 上的，不是 4B 上测的。
- 不提交：模型权重、差量文件、`$INPUTS` 与 `$WORK` 下的任何文件（`command_output` 的复制件除外）。机器上的文件不删除（删除需 Owner 指令）。是否终止（Terminate）机器由 Owner 决定。
