SANDBOX：不是证据

# base4b · 在租用的 A100 上执行的命令（RUN_ON_A100.md）

依据：`metrix/base4b/OWNER_MESSAGE.md`（Owner 2026-12-21 的 base4b 准备任务，D 部分）；`metrix/base4b/OWNER_MESSAGE_2.md`（配方 A、B、C 三个都试）；`metrix/CLAUDE.md` 第 11 节 b 款（SANDBOX）与第 12 节；`metrix/specialist/base_select/RUN_ON_A100.md`（机器与第 1–4 节照用）；`metrix/skeleton/RUN_ON_A100_2.md` 第 3、5 节（IFEval 依赖与非 TEST 输入的下载命令照录）。

本文件不是租卡的批准：租用 GPU 由 Owner 决定（`metrix/CLAUDE.md` 第 7 节）。base4b 的结果不参与任何 Gate，不进入任何正式结论。

**不在机器上改代码；任何核对不符，停下报告 Owner。**

分工：第 1 节由 Owner 在新机器上粘贴；第 2–10 节可交给机器上的 Executor（Claude Code），Owner 也可以照原文粘贴。命令不含需要替换的占位符。顺序：开机、环境、下载非 TEST 输入、核对、运行（一次）、提交。

## 0. 前提、做什么、怎样判定、要多久

- **做什么**（一条命令 `run_base4b.py`，一个 60 分钟的 GPU 时钟，七段；三个配方都跑，互不为条件）：
  1. `recipe_A`：Qwen/Qwen3-4B 全参数 AdamW，E2B 的 F-rep4 原样，阶段 1、阶段 2 各 10 步。
  2. `replay_A`：**仅当**配方 A 通过（两阶段跑完、显存与步时两条线满足）时做：把阶段 1 的 10 步重跑一遍，权重逐位比较。
  3. `recipe_B`：配方 A 加梯度检查点与 bitsandbytes `AdamW8bit`。
  4. `replay_B`：同 `replay_A`，对配方 B。
  5. `recipe_C`：配方 A，只把优化器改为 `torch.optim.AdamW(foreach=False)`。
  6. `replay_C`：同 `replay_A`，对配方 C。
  7. `n_baseline`：**仅当**至少一个配方判定为 TRAINABLE 时做：4B 不训练，用 E2B 的评测代码测一次 Acq1/Acq2、D1-diff 参照 NLL、D2'、GSM8K 200 题、IFEval 150 条。
- **模型**：`Qwen/Qwen3-4B @ 1cfa9a7208912126459214e8b04321603b3df60c`（`metrix/CLAUDE.md` 第 2 节的固定值；程序核对该文件里恰有这一行）。两份 Owner 消息（`OWNER_MESSAGE.md`、`OWNER_MESSAGE_2.md`）须与 `HEAD`、`origin/metrix-e2` 中的完全相同，否则程序拒绝运行。权重由 `run` 自己下载到 `$INPUTS/base4b/qwen3-4b`，下载后逐文件算 sha256，与 base_select 当日记录（`metrix/specialist/base_select/results/manifest.json`，10 个文件，共 8,060,896,856 字节）逐项相同才继续，并写进 `results/manifest.json`；4B 的四个分词器文件与 E2B 的分词器文件 sha256 相同才继续。**不下载 1.7B 的权重。**
- **判定线**（`README.md` 第 4 节，运行日不得改；由程序写进 `results/trainability.json` 的第二个字段 `verdict`）：每个配方各自判定：两个阶段都跑完、`max_memory_reserved` ≤ 76 GB、阶段 2 每步 ≤ 20 秒、重放逐位相同 → `TRAINABLE_A`、`TRAINABLE_B` 或 `TRAINABLE_C`；否则该配方为 `NOT_TRAINABLE`。整次运行的判定词是得到 TRAINABLE 的各配方的判定词用 `+` 连起来（例如 `TRAINABLE_B+TRAINABLE_C`），一个都没有则为 `NOT_TRAINABLE`；每个配方的判定在 `verdict_record.by_recipe` 里。
- **GPU 时钟**：60 分钟，**从 `run` 命令开始起算，含下载**（第 8 节那条命令；在数据准备与权重下载之前开始计时）。记在 `$WORK/base4b/clock.json`。累计 55 分钟起不再开始新的一段；60 分钟时进程硬停（退出码 3）。每一段做完，程序把 `results/` 下的结果文件按明确路径 `git add`、提交、推送，然后才开始下一段。第 2–7 节（环境安装、输入下载、`--preflight`）不计入这 60 分钟，但机器在计费。
- **只运行一次**：`results/` 下已有结果文件时程序拒绝运行（已有记录不覆盖）。除第 8 节写明的情形外不重发运行命令。
- **机器**：与 base_select 相同：Runpod，单张 NVIDIA A100 80GB PCIe，同一模板。程序核对 GPU 型号字符串含 `A100` 与 `80GB`，并用 E2B 的设备检查，不符即拒绝。`nvidia-smi` 的 CUDA Version >= 13.0。能访问 github.com、raw.githubusercontent.com、huggingface.co、pypi.org / files.pythonhosted.org。内存 >= 64 GB（重放核对时第一次阶段 1 的权重在 CPU 内存里留一份，约 16.1 GB；base_select 当日同型机器 503 GB，实测）。磁盘：4B 文件 8.1 GB（实测：base_select 的记录）+ 非 TEST 输入约 1 GB 以内 + 数据目录；`owner_setup_a100.sh` 检查根分区可用 >= 300 GB。
- **TEST**：下载命令只下载非 TEST 输入；`run_base4b.py` 入口先装上 SB4 的 TEST 守卫，只生成 TRAIN 与 DEV 文件，只评测 DEV；被拒绝的路径写进 `results/trainability.json` 的 `test_guard_refused`（应为空）。
- **显存与时间**（除注明「实测」的以外都是**推算**；4B 没有在本项目里训练过）：
  - 实测（SB16，1.7B，同型号卡，同一条训练代码）：训练步峰值 34.54 GB allocated / 36.73 GB reserved，即每参数 20.07 字节；每步 0.21 秒。
  - 推算，配方 A：4,022,468,096 参数 × 20.07 字节 ≈ 80.8 GB allocated，高于 76 GB 线，也接近卡的 85.1 GB 总量：**预期配方 A 以 OOM 或超线结束**（B 与 C 照跑）。
  - 推算，配方 B：权重 16.1 + 梯度 16.1 + 两份 8 位状态 8.0 GB，加激活 ≈ 40–45 GB。8 位优化器在 4B 上的每步时间没有实测；按 1.7B 的 0.21 秒 × 2.1–2.4（参数量比）再加梯度检查点的重算，推算 1 秒上下，离 20 秒线很远。
  - 推算，配方 C：权重 16.1 + 梯度 16.1 + 两份 float32 状态 32.2 = 64.4 GB，加激活与逐张量更新的临时量 ≈ 66–68 GB allocated；reserved 能否 ≤ 76 GB 不确定（余量不到 10 GB）。前提是「A 多出来的那一份是 foreach 更新的临时量」这个解释成立，它没有验证过。
  - 推算，时间：下载约 0.1–3 分钟（base_select 当日实测 6.4 秒，是机房缓存命中的数；不能保证）、sha256 约 6 秒（实测）、数据准备 1–2 分钟、配方 A、B、C 各 1–2 分钟、至多三次重放各 1–2 分钟（含逐位比较）、N 基线约 13–15 分钟（1.7B 实测：完整 DEV 评测 111 秒、D2' 66 秒、GSM8K 约 105 秒、IFEval 约 77 秒，合计约 6 分钟；乘 base_select 实测的 2.1 倍）。合计约 25–30 分钟，在 55 分钟之内。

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

(3) 进入 tmux；之后可在 tmux 中启动 Claude Code（`cd ~/OpenMythos && claude`），把第 2–10 节交给 Executor：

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
EOF
source ~/metrix-vars.sh
mkdir -p "$OUT"
{ date -u; hostname; nvidia-smi; nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv; python3.13 --version; df -h / "$WORK"; free -g; } 2>&1 | tee -a "$OUT/b4_env.txt"
{ date -u; sha256sum ~/owner_setup_a100.sh "$REPO/metrix/e1-v1b/scripts/owner_setup_a100.sh"; git -C "$REPO" branch --show-current; git -C "$REPO" rev-parse HEAD; git -C "$REPO" config user.name; ls -d "$WORK/base4b" "$REPO/metrix/base4b/results" 2>&1; } 2>&1 | tee -a "$OUT/b4_env.txt"
```

核对：CUDA Version >= 13.0；GPU 为 NVIDIA A100 80GB；`free -g` 的 total >= 64；两个脚本的 sha256 相同（`83caf2f5` 开头）；分支为 `metrix-e2`；user.name 为 `leotree2020`；最后两行是两个 `ls: cannot access` 开头的行（`$WORK/base4b` 与 `results` 目录都还不存在；已存在则停下报告 Owner）。`~` 不是 `/root` 时停下报告 Owner。

## 3. Python 与依赖

四条长命令，依次发送（上一条的核对通过之后再发下一条）。前三条与 SKEL-2 手册第 3 节相同；第四条是本任务新增的 bitsandbytes（配方 B 的 8 位优化器）。

```bash
# s3_2a
if [ "$(python3.13 --version 2>&1)" = "Python 3.13.18" ] && python3.13 -c 'import ensurepip, venv' 2>/dev/null; then
  echo "export PY313=$(command -v python3.13)" >> ~/metrix-vars.sh
else
  python3 -m venv ~/uv-tool && ~/uv-tool/bin/python -m pip install uv==0.13.10 \
  && { ~/uv-tool/bin/uv --version; env | grep '^UV_' | sed 's/=.*/=set/'; ~/uv-tool/bin/uv python list 3.13.18 --only-downloads --show-urls; ~/uv-tool/bin/uv python install 3.13.18; } 2>&1 | tee -a "$OUT/b4_env.txt" \
  && echo "export PY313=$(~/uv-tool/bin/uv python find --managed-python 3.13.18)" >> ~/metrix-vars.sh
fi
source ~/metrix-vars.sh
{ date -u; echo "PY313=$PY313"; "$PY313" -c 'import platform, sys; print(platform.python_implementation(), platform.python_version()); print(sys.version)'; } 2>&1 | tee -a "$OUT/b4_env.txt"
```

核对：`b4_env.txt` 中最后一个 `PY313=` 行的下一行是 `CPython 3.13.18`；否则停下报告 Owner。

```bash
# s3_2
cd "$REPO" && "$PY313" -m venv "$VENV" 2>&1 | tee -a "$OUT/b4_env.txt"
echo 'export PY="$VENV/bin/python"' >> ~/metrix-vars.sh && source ~/metrix-vars.sh
mkdir -p "$VENV.tmp" && { date -u; $PY -m pip install --no-cache-dir pip==26.3 && TMPDIR="$VENV.tmp" $PY -m pip install --no-cache-dir --require-hashes --no-deps -r metrix/e1-v1b/requirements.lock && $PY -m pip check; } 2>&1 | tee -a "$OUT/b4_env.txt"
```

核对：`b4_env.txt` 的最后一行是 `No broken requirements found.`。

```bash
# s3_2b: the IFEval checker's dependencies (langdetect is an sdist, built with the venv's setuptools from the v1b lock)
source ~/metrix-vars.sh && cd "$REPO" && { date -u; TMPDIR="$VENV.tmp" $PY -m pip install --no-cache-dir --require-hashes --no-deps --no-build-isolation -r metrix/sandbox/sb4/requirements_ifeval.lock && $PY -m pip check && $PY -m pip freeze --all | grep -E '^(absl-py|cloudpickle|defusedxml|immutabledict|joblib|langdetect|nltk|six)=='; } 2>&1 | tee -a "$OUT/b4_env.txt"
```

核对：`b4_env.txt` 最后 9 行是 `No broken requirements found.` 与 8 个版本 `absl-py==2.5.1`、`cloudpickle==3.1.3`、`defusedxml==0.7.1`、`immutabledict==4.3.1`、`joblib==1.6.0`、`langdetect==1.0.9`、`nltk==3.10.4`、`six==1.17.0`。

```bash
# s3_2c: bitsandbytes for recipe B (one wheel, pinned by hash; its dependencies torch, numpy, packaging are in the v1b lock)
source ~/metrix-vars.sh && cd "$REPO" && { date -u; TMPDIR="$VENV.tmp" $PY -m pip install --no-cache-dir --require-hashes --no-deps -r metrix/base4b/requirements_base4b.lock && $PY -m pip check && $PY -m pip freeze --all | grep -E '^bitsandbytes=='; } 2>&1 | tee -a "$OUT/b4_env.txt"
```

核对：`b4_env.txt` 最后两行是 `No broken requirements found.` 与 `bitsandbytes==0.51.0`。

## 4. 设备与库

```bash
source ~/metrix-vars.sh && { date -u; $PY -c "import torch, transformers, huggingface_hub, bitsandbytes, socket; from bitsandbytes.optim import AdamW8bit; print(torch.__version__, transformers.__version__, huggingface_hub.__version__, bitsandbytes.__version__, torch.version.cuda, torch.cuda.is_available(), torch.cuda.get_device_name(0), torch.cuda.get_device_properties(0).total_memory, socket.gethostname())"; } 2>&1 | tee -a "$OUT/b4_env.txt"
```

核对：前四项为 `2.11.0` 开头、`5.22.2`、`2.4.0`、`0.51.0`；第六项为 `True`；设备名含 `A100` 与 `80GB`（是否就是 `NVIDIA A100 80GB PCIe` 记下来，报告时写明）。bitsandbytes 导入时若打印与 CUDA 库有关的报错（不是 warning），停下报告 Owner。

## 5. 输入下载（只下载非 TEST 输入；不下载任何模型权重）

三条长命令，依次发送；每条的预期：退出码 0，最后一行 `RESULT: PASS`。4B 的权重不在这里下载（由第 8 节的 `run` 在 GPU 时钟之内下载）。Dolly 不被 base4b 使用，但共用的准备代码（`run_sb6.common_setup`）核对它的哈希，所以照 SB6 下载。

```bash
# sb3_fetch: Qwen tokenizer, parcae tokenizer, anchor parquet, MMLU validation parquet, MMLU dev parquet (no TEST parquet)
source ~/metrix-vars.sh && cd "$REPO" && { date -u; $PY metrix/sandbox/sb3/sb3_data.py fetch --inputs "$INPUTS"; } 2>&1 | tee -a "$OUT/b4_fetch.txt"
```

```bash
# sb4_fetch: GSM8K train split only, IFEval, the official checker (4 files), punkt_tab (zip and unpacked); all pinned
source ~/metrix-vars.sh && cd "$REPO" && { date -u; $PY metrix/sandbox/sb4/sb4_data.py fetch --inputs "$INPUTS"; } 2>&1 | tee -a "$OUT/b4_fetch.txt"
```

```bash
# sb6_fetch: Dolly 15k at the pinned revision (one file), then the checks of every SB4 input
source ~/metrix-vars.sh && cd "$REPO" && { date -u; $PY metrix/sandbox/sb6/sb6_data.py fetch --inputs "$INPUTS"; } 2>&1 | tee -a "$OUT/b4_fetch.txt"
```

核对：`b4_fetch.txt` 中 `sb3_fetch` 一段有 `not downloaded: d2_test_source (SB3 reads no TEST)`；`sb4_fetch` 一段有 8 行 `= SB4 fixed value`；`sb6_fetch` 一段最后一行 `RESULT: PASS`。再列出下载的数据文件：只应有四个 parquet（anchor、`d2_source/all/validation-00000-of-00001.parquet`、`qa_source/all/dev-00000-of-00001.parquet`、`gsm8k_source/main/train-00000-of-00001.parquet`）、IFEval 的 `ifeval_input_data.jsonl` 与一个 Dolly 文件；没有任何 `.safetensors`：

```bash
source ~/metrix-vars.sh && { date -u; find "$INPUTS" \( -name '*.parquet' -o -name '*.jsonl' -o -name '*.safetensors' \) | grep -v '/\.cache/'; du -sh "$INPUTS"; } 2>&1 | tee -a "$OUT/b4_fetch.txt"
```

有一项不符：停下报告 Owner。

## 6. Owner 的运行消息

先把 Owner 的运行消息存为 `metrix/base4b/OWNER_RUN_APPROVAL.md`（消息原文与收到时间 JST、UTC；格式同 `metrix/specialist/base_select/OWNER_RUN_APPROVAL.md`，前三行内含一行 `SANDBOX：不是证据`），由 Executor 写文件；然后只加这一个路径，提交并推送（在任何 GPU 操作之前）。Owner 自己粘贴命令、没有运行消息文件时跳过这一块：

```bash
cd ~/OpenMythos && head -3 metrix/base4b/OWNER_RUN_APPROVAL.md
git add metrix/base4b/OWNER_RUN_APPROVAL.md
git diff --cached --stat
git commit -m "metrix base4b: Owner run approval for the A100 (SANDBOX: not evidence)"
git push origin metrix-e2
git status --short; git rev-parse HEAD origin/metrix-e2
```

核对：`git diff --cached --stat` 只列出这一个路径；最后两行相同。

## 7. 开始前的核对（`--preflight`；不计入 GPU 时钟）

```bash
source ~/metrix-vars.sh && cd "$REPO" && { date -u; hostname; git config user.name; git config user.email; git status --short; git log --oneline -3; $PY metrix/base4b/run_base4b.py --inputs "$INPUTS" --work "$WORK/base4b" --preflight; echo "exit=$?"; grep -c '1cfa9a7208912126459214e8b04321603b3df60c' metrix/CLAUDE.md; ls -d "$WORK/base4b" metrix/base4b/results 2>&1; nvidia-smi --query-gpu=name,memory.used,memory.total --format=csv; df -h "$INPUTS"; free -g; } 2>&1 | tee -a "$OUT/b4_preflight.txt"
```

核对（逐项；有一项不符：停下报告 Owner）：

1. 第三、四行为 `leotree2020` 与 `useki303@gmail.com`；`git status --short` 没有输出。
2. 分支头：一行 `branch metrix-e2 head` 加 40 位 hash，以 `(= origin/metrix-e2)` 结尾。把这个 hash 记下来，报告时写明（它也会写进 `results/manifest.json` 的 `run_commit`）。
3. 4B 的 revision：一行 `metrix/CLAUDE.md holds: Qwen/Qwen3-4B @ 1cfa9a7208912126459214e8b04321603b3df60c`；一行 `base_select recorded Qwen/Qwen3-4B @ 1cfa9a7208912126459214e8b04321603b3df60c: 10 files, 4022468096 parameters`；`grep -c` 打印 `1`。
4. `results already there: none`。
5. GPU 型号：一行 `GPU` 开头，名称含 `A100` 与 `80GB`。
6. `bitsandbytes 0.51.0 (AdamW8bit imported)`。
7. `RESULT: PASS` 与 `exit=0`。
8. 两个 `ls: cannot access` 开头的行；GPU 的 memory.used 接近 0；`$INPUTS` 所在分区可用 >= 30G；`free -g` 的 total >= 64。

权重文件的 sha256 不在这一步核对（权重此时还没有下载）：由第 8 节的 `run` 在下载之后、加载之前核对并写进 `results/manifest.json`，不符即停（退出码 2，不加载模型）。

## 8. 运行（一条命令；60 分钟的 GPU 时钟从这里开始，含下载）

运行期间不要从别处向 `metrix-e2` 推送（程序每段做完都推送；推送被拒绝会使运行停下）。

```bash
source ~/metrix-vars.sh && cd "$REPO" && { date -u; $PY metrix/base4b/run_base4b.py --inputs "$INPUTS" --work "$WORK/base4b"; echo "exit=$?"; date -u; nvidia-smi --query-gpu=name,memory.used --format=csv; } 2>&1 | tee -a "$OUT/b4_run.txt"
```

每段做完打印一行 `segment 段名: 状态; 说明 (GPU clock 秒数); committed and pushed`，此时它的结果已提交并推送。结束时的四种情况：

1. `RESULT: DONE`、`exit=0`：程序按记录走完（判定词在其上一行 `verdict:` 之后；不论判定词是什么都是这个退出码）。进入第 9 节。
2. `exit=3`（输出里有 `hard stop`）：60 分钟硬停。**不重发运行命令**（已有结果文件，程序会拒绝）。正在做的那一段在 `results/trainability.json` 里的状态是 `RUNNING`，判定为 `NOT_TRAINABLE` 并在 `verdict_record.incomplete` 里列出没测完的项。进入第 9 节（把结果文件按现状提交），报告 Owner。
3. `STOP: 原因`、`RESULT: STOPPED`、`exit=2`：某项核对不符（例如下载的文件与 base_select 的记录不同、4B 的分词器文件与 E2B 的不同、加载后的参数量不是 4022468096、配方的数字与 E2B 冻结的合约不同、git 失败）。不重发运行命令。`results/` 下已有文件时进入第 9 节把它们按现状提交；然后报告 Owner。
4. `REFUSED: 原因`、`exit=1`，或其他报错与 traceback：停下报告 Owner；`results/` 下已有文件时先做第 9 节。

唯一允许重发的情形：`exit=1` 或 `exit=2` 发生在任何结果文件写出之前（下面的命令打印两行 `ls: cannot access`），且 Owner 在看过原因后同意。时钟不重新计时（`clock.json` 保留第一次的开始时间）。

```bash
source ~/metrix-vars.sh && cd "$REPO" && ls metrix/base4b/results/trainability.json metrix/base4b/results/manifest.json 2>&1; cat "$WORK/base4b/clock.json"
```

## 9. 结果与命令输出入库

程序在每段之后已经提交过结果；最后一次写入（例如把没开始的段记为 `NOT_RUN`）可能还没提交。下面的命令把三个结果文件中存在的按明确路径加入，再把命令输出复制到 `results/command_output/`（每个复制件开头加一行 `SANDBOX：不是证据`）：

```bash
source ~/metrix-vars.sh && cd "$REPO"
head -c 300 metrix/base4b/results/trainability.json; echo
git status --short
for f in trainability.json manifest.json n_baseline.json; do if [ -f "metrix/base4b/results/$f" ]; then git add "metrix/base4b/results/$f"; fi; done
mkdir -p metrix/base4b/results/command_output
for f in b4_env.txt b4_fetch.txt b4_preflight.txt b4_run.txt; do { $PY -c "import sys; sys.stdout.buffer.write('SANDBOX：不是证据\n'.encode())"; cat "$OUT/$f"; } > "metrix/base4b/results/command_output/$f"; done
git add metrix/base4b/results/command_output/b4_env.txt metrix/base4b/results/command_output/b4_fetch.txt metrix/base4b/results/command_output/b4_preflight.txt metrix/base4b/results/command_output/b4_run.txt
git diff --cached --stat
git commit -m "metrix base4b: results as they stand and command output of the A100 run (SANDBOX: not evidence)"
git push origin metrix-e2
git status --short; git log --oneline -8; git rev-parse HEAD origin/metrix-e2
```

核对：`head -c 300` 的第二行是 `"label": "SANDBOX：不是证据"`，其后是 `"verdict"`；`git diff --cached --stat` 只列出 `metrix/base4b/results/` 下的路径；最后一个 `git status --short` 没有输出；`rev-parse` 的两行相同。推送被拒绝（远端有新的提交）时执行下面一行，两行 hash 相同即可；仍失败则停下报告 Owner：

```bash
cd ~/OpenMythos && git pull --no-rebase origin metrix-e2 && git push origin metrix-e2 && git rev-parse HEAD origin/metrix-e2
```

## 10. 报告、之后

- 报告 Owner：全部提交的 hash；判定词与 `verdict_record` 原文（`by_recipe`、`reasons`、`incomplete`）；多个配方 TRAINABLE 时不写推荐，用哪一个由 Owner 定；七段各自的状态；配方 A、B、C 每个阶段的 `max_memory_allocated` / `max_memory_reserved`（GB）、每步秒数、loss 序列、是否 OOM；`recipe_b_trigger` 原文（只作记录）；每次重放核对的不同张量数与最大差；N 基线的各项数值与对 1.7B 的差（做了的话）；下载秒数、GPU 时钟总秒数；设备全名与主机名；`test_guard_refused`。数值都是第一次实测；噪声线是沿用 E2B 的，不是 4B 上测的。
- 不提交：模型权重、`$INPUTS` 与 `$WORK` 下的任何文件（`command_output` 的复制件除外）。机器上的文件不删除（删除需 Owner 指令）。是否终止（Terminate）机器由 Owner 决定。
