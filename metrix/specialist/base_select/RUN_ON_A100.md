SANDBOX：不是证据

# base_select · 在租用的 A100 上执行的命令（RUN_ON_A100.md）

依据：`metrix/specialist/base_select/OWNER_MESSAGE.md`（Owner 2026-12-21 15:25 JST 批准进入选型；准备任务，发出即批准）D 部分；`metrix/CLAUDE.md` 第 11 节 b 款（SANDBOX）与第 12 节；`metrix/skeleton/RUN_ON_A100_2.md`（第 1–4 节的开机、环境、依赖步骤照录，路径名改为 base_select；IFEval 的依赖不装）。

本文件不是租卡的批准，也不是运行的批准：租用 GPU 与运行由 Owner 决定（`metrix/CLAUDE.md` 第 7 节、第 11 节 b 款）。结果不参与任何 Gate，不进入任何正式结论，只供 Owner 选底座时参考。

分工：第 1 节由 Owner 在新机器上粘贴；第 2–9 节可交给机器上的 Executor（Claude Code），Owner 也可以照原文粘贴。命令不含需要替换的占位符。**不在机器上改代码；任何一步与「核对」不符或出错：停下报告 Owner，不修、不重试、不换办法**（第 8 节写明的两种重发除外）。

## 0. 前提、做什么、怎样读、要多久

- **做什么**：四个候选底座（`candidates.json`）不经训练，在 exam_v1 的 DEV 360 题上各答两遍（提示 (a) 只有题目、提示 (b) 附所用规则），共 4 × 720 = 2880 次前向。不生成文本：取下一 token 在各选项字母上的 logit，最大者为答案（定义见 `README.md` 第 2 节）。不训练。不用提示 (c)。不生成、不打开任何 TEST 文件（exam_v1 没有 TEST 文件）。
- **顺序**：1.7B → 4B → Phi-4-mini → 8B。每个模型：下载 → 算文件 sha256 → bf16 加载 → 核对选项字母是单 token → 720 次前向 → 抽 20 题 × 2 种提示复算核对 → 写 `results/<模型>/per_question.jsonl` 与 `summary.json`、重写 `results/manifest.json` 与 `results/SUMMARY.md` → `git add` 这四个明确路径、提交、推送 → 再下载下一个。这些都由 `base_select.py run` 一条命令完成。
- **GPU 时钟**：60 分钟，含下载。时钟从 `run` 命令开始（第一个模型下载之前）起算，记在 `$WORK/base_select/clock.json`，命令中断后重发不重新计时。累计 55 分钟起不开始新模型；60 分钟时进程硬停（退出码 3），正在做的那个模型不留结果文件；已完成的模型在各自做完时已经提交并推送。第 2–7 节（环境安装、`prepare`、`preflight`）不计入这 60 分钟，但机器在计费。
- **判读线**：写在 `README.md` 第 3 节，运行日不得改。`SUMMARY.md` 不含推荐。
- **机器**：Runpod，单张 NVIDIA A100 80GB PCIe，与 SKEL-2 同一模板。`preflight` 与 `run` 核对 GPU 型号字符串含 `A100` 与 `80GB`，不符即拒绝。能访问 github.com、raw.githubusercontent.com、huggingface.co、pypi.org / files.pythonhosted.org。四个候选都按公开仓库无凭据下载；`prepare` 发现某个仓库是 gated（需网页同意许可）即停下。
- **时间与显存（全部是推算，没有实测；候选模型没有在本项目里下载或运行过）**：
  - 下载量：bf16 权重按名义参数量 1.7B、4B、3.8B、8B 推算约 3.4 + 8 + 7.7 + 16.4 ≈ 36 GB（确切参数量由 `prepare` 从 config.json 算出并打印）。下载速度未知；这是 60 分钟里最不确定的一项，由时钟规则兜底。
  - 前向：每个模型 720 次、batch 8、90 批加复算的若干批。提示 (b) 最长 556 词（exam_v1 `QUALITY_REPORT.md` C2），token 数没有量过（准备阶段不下载分词器）。参照：SKEL-1 在同型号卡上 1.7B 的 `mode=rag` DEV-QA 实测 55 秒。推算每个模型的前向在几分钟以内。
  - 显存：最大的 8B 权重约 16.4 GB（推算），加一批的 logits（8 条 × 序列长 × 词表 × 2 字节；按 1500 token、词表 15 万估约 3.6 GB，推算），远低于 80 GB。
  - 磁盘：约 36 GB 下载（推算）；`owner_setup_a100.sh` 检查根分区可用 >= 300 GB。
- **运行所用的提交**：`run` 把运行时的 `HEAD` 与 `base_select.py`、`candidates.json` 的 sha256 写进 `manifest.json`；`preflight` 与 `run` 要求分支为 `metrix-e2`、`HEAD` 等于 `origin/metrix-e2`、`metrix/specialist/` 下没有未提交的改动。

## 1. 开机（Owner）

在新开机器的终端中粘贴一次下面这一行。它从 `metrix-e2` 分支下载 `metrix/e1-v1b/scripts/owner_setup_a100.sh`（本任务未改动；sha256 `83caf2f505ee51685ce7b96cf76c0e3b8dfab02976ef81bfc250d111ebdfb6fc`），打印 sha256，再以文件运行：

```bash
cd ~ && { command -v curl >/dev/null 2>&1 || { apt-get update -y && apt-get install -y --no-install-recommends ca-certificates curl; }; } && curl -fsSL -o owner_setup_a100.sh https://raw.githubusercontent.com/leotree2020/OpenMythos/metrix-e2/metrix/e1-v1b/scripts/owner_setup_a100.sh && sha256sum owner_setup_a100.sh && bash owner_setup_a100.sh
```

脚本以非 0 退出：停止，报告 Owner。脚本以 0 退出、最后一行为 `owner_setup_a100.sh: 完成` 之后，仓库已克隆到 `~/OpenMythos`。脚本末尾打印的几组命令**不照打印的粘贴**，改为下面四块，分四次粘贴。

(1) git 身份与凭据缓存：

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
EOF
source ~/metrix-vars.sh
mkdir -p "$OUT"
{ date -u; hostname; nvidia-smi; nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv; python3.13 --version; df -h / "$WORK"; free -g; } 2>&1 | tee -a "$OUT/bs_env.txt"
{ date -u; sha256sum ~/owner_setup_a100.sh "$REPO/metrix/e1-v1b/scripts/owner_setup_a100.sh"; git -C "$REPO" branch --show-current; git -C "$REPO" rev-parse HEAD; git -C "$REPO" config user.name; ls -d "$WORK/base_select" "$REPO/metrix/specialist/base_select/results" 2>&1; } 2>&1 | tee -a "$OUT/bs_env.txt"
```

核对：GPU 为 NVIDIA A100 80GB；两个脚本的 sha256 相同（`83caf2f5` 开头）；分支为 `metrix-e2`；user.name 为 `leotree2020`；最后两行是两个 `ls: cannot access` 开头的行（`$WORK/base_select` 与 `results` 目录都还不存在；已存在则停下报告 Owner）。`~` 不是 `/root` 时停下报告 Owner。

## 3. Python 与依赖（同 SKEL-2 手册第 3 节的前两条；锁定文件 `metrix/e1-v1b/requirements.lock`）

```bash
# s3_2a
if [ "$(python3.13 --version 2>&1)" = "Python 3.13.18" ] && python3.13 -c 'import ensurepip, venv' 2>/dev/null; then
  echo "export PY313=$(command -v python3.13)" >> ~/metrix-vars.sh
else
  python3 -m venv ~/uv-tool && ~/uv-tool/bin/python -m pip install uv==0.13.10 \
  && { ~/uv-tool/bin/uv --version; ~/uv-tool/bin/uv python install 3.13.18; } 2>&1 | tee -a "$OUT/bs_env.txt" \
  && echo "export PY313=$(~/uv-tool/bin/uv python find --managed-python 3.13.18)" >> ~/metrix-vars.sh
fi
source ~/metrix-vars.sh
{ date -u; echo "PY313=$PY313"; "$PY313" -c 'import platform; print(platform.python_implementation(), platform.python_version())'; } 2>&1 | tee -a "$OUT/bs_env.txt"
```

核对：`bs_env.txt` 的最后一行是 `CPython 3.13.18`；否则停下报告 Owner。

```bash
# s3_2
cd "$REPO" && "$PY313" -m venv "$VENV" 2>&1 | tee -a "$OUT/bs_env.txt"
echo 'export PY="$VENV/bin/python"' >> ~/metrix-vars.sh && source ~/metrix-vars.sh
mkdir -p "$VENV.tmp" && { date -u; $PY -m pip install --no-cache-dir pip==26.3 && TMPDIR="$VENV.tmp" $PY -m pip install --no-cache-dir --require-hashes --no-deps -r metrix/e1-v1b/requirements.lock && $PY -m pip check; } 2>&1 | tee -a "$OUT/bs_env.txt"
```

核对：`bs_env.txt` 的最后一行是 `No broken requirements found.`。

## 4. 设备与库

```bash
source ~/metrix-vars.sh && { date -u; $PY -c "import torch, transformers, huggingface_hub, socket; print(torch.__version__, transformers.__version__, huggingface_hub.__version__, torch.version.cuda, torch.cuda.is_available(), torch.cuda.get_device_name(0), torch.cuda.get_device_properties(0).total_memory, socket.gethostname())"; } 2>&1 | tee -a "$OUT/bs_env.txt"
```

核对：前三项为 `2.11.0` 开头、`5.22.2`、`2.4.0`；第五项为 `True`；设备名含 `A100` 与 `80GB`（是否就是 `NVIDIA A100 80GB PCIe` 记下来，报告时写明）。

## 5. Owner 的运行消息

先把 Owner 的运行消息存为 `metrix/specialist/base_select/OWNER_RUN_APPROVAL.md`（消息原文与收到时间 JST、UTC；格式同 `metrix/skeleton/OWNER_RUN_APPROVAL_2.md`，前三行内含一行 `SANDBOX：不是证据`），由 Executor 写文件；然后只加这一个路径，提交并推送（在任何 GPU 操作之前）。Owner 自己粘贴命令、没有运行消息文件时跳过这一块：

```bash
cd ~/OpenMythos && head -3 metrix/specialist/base_select/OWNER_RUN_APPROVAL.md
git add metrix/specialist/base_select/OWNER_RUN_APPROVAL.md
git diff --cached --stat
git commit -m "metrix specialist base_select: Owner run approval for the A100 (SANDBOX: not evidence)"
git push origin metrix-e2
```

## 6. 填入 revision、下载 config.json、算显存表（`prepare`；不下载权重，不计入 GPU 时钟）

`prepare` 向 Hugging Face 查询四个仓库：gated 的即停下；把 `candidates.json` 中空着的 revision 填为该仓库 main 分支当时的 commit（Qwen3-1.7B 保持 E2B 固定的 `70d244cc`，并核对仓库确有这个 commit）；下载每个候选的 `config.json`；由 config 的字段算参数量、bf16 权重 GB、全参数 AdamW 估算 GB（16 字节 / 参数）、与 80 GB 的差，写入 `results/candidates_memory.json` 并打印。

```bash
source ~/metrix-vars.sh && cd "$REPO" && { date -u; $PY metrix/specialist/base_select/base_select.py prepare --inputs "$INPUTS"; echo "exit=$?"; } 2>&1 | tee -a "$OUT/bs_prepare.txt"
```

核对：最后两行是 `RESULT: PASS` 与 `exit=0`；其上有四行 `revision` 行（每行 `gated=False` 或 `gated=None`）与四行显存表。然后提交这两个文件（`git diff` 应只显示三个 revision 由空字符串变为 40 位十六进制）：

```bash
cd ~/OpenMythos && git diff metrix/specialist/base_select/candidates.json
git status --short
git add metrix/specialist/base_select/candidates.json metrix/specialist/base_select/results/candidates_memory.json
git diff --cached --stat
git commit -m "metrix specialist base_select: revisions filled in on the A100, memory table from config.json (SANDBOX: not evidence)"
git push origin metrix-e2
git status --short; git rev-parse HEAD origin/metrix-e2
```

核对：`git status --short` 第二次没有输出；`rev-parse` 的两行相同。

## 7. 开始前的核对（`preflight`；不计入 GPU 时钟）

```bash
source ~/metrix-vars.sh && cd "$REPO" && { date -u; $PY metrix/specialist/base_select/base_select.py preflight --inputs "$INPUTS"; echo "exit=$?"; nvidia-smi --query-gpu=name,memory.used,memory.total --format=csv; df -h "$INPUTS"; } 2>&1 | tee -a "$OUT/bs_preflight.txt"
```

核对：有 `RESULT: PASS` 与 `exit=0`；分支头一行以 `(= origin/metrix-e2)` 结尾；exam_v1 的 7 个数据文件每行以 `same` 开头（与 `metrix/specialist/exam_v1/README.md` 第 8 节的 sha256 相同）；四行 `名称 @ revision`；`questions: 360`；GPU 行含 `A100` 与 `80GB`；`models with results already: none`；GPU 的 memory.used 接近 0；`$INPUTS` 所在分区可用 >= 60G。有一项不符：停下报告 Owner。

## 8. 运行（一条命令；60 分钟的 GPU 时钟从这里开始）

```bash
source ~/metrix-vars.sh && cd "$REPO" && { date -u; $PY metrix/specialist/base_select/base_select.py run --inputs "$INPUTS" --work "$WORK/base_select"; echo "exit=$?"; date -u; nvidia-smi --query-gpu=name,memory.used --format=csv; } 2>&1 | tee -a "$OUT/bs_run.txt"
```

每个模型做完打印一行 `DONE 模型名 秒数 clock 秒数`，此时它的结果已提交并推送。结束时的四种情况：

1. `RESULT: DONE`、`exit=0`：四个模型都做完，或 55 分钟后没有开始的模型已记入 `manifest.json` 的 `not_run` 并提交。进入第 9 节。
2. `exit=3`（输出里有 `hard stop`）：60 分钟硬停。**原样再粘贴一次本节的命令**（只此一次）：时钟已过 55 分钟，它不再开始任何模型，只把没做的模型记入 `not_run`、重写汇总并提交推送。之后进入第 9 节。
3. `STOP 模型名: 原因`、`RESULT: STOPPED`、`exit=1`：某个模型按定义做不了（例如选项字母不是单 token、模板不原样呈现提示、复算不相同、logit 非有限、仓库没有 safetensors）。原因已记入 `manifest.json` 并提交；其后的模型不再开始。进入第 9 节并报告 Owner，不补跑。
4. `STOP: git ... failed`、`exit=2`，或其他报错：停下报告 Owner。若原因是推送被拒绝（远端有新的提交），执行下面一行；成功（两行 hash 相同）后**原样再粘贴一次本节的命令**（已做完的模型会被跳过）。仍失败则停下报告 Owner。

```bash
cd ~/OpenMythos && git pull --no-rebase origin metrix-e2 && git push origin metrix-e2 && git rev-parse HEAD origin/metrix-e2
```

## 9. 命令输出入库、之后

命令输出复制到 `results/command_output/`，每个复制件开头加一行 `SANDBOX：不是证据`：

```bash
source ~/metrix-vars.sh && cd "$REPO"
mkdir -p metrix/specialist/base_select/results/command_output
for f in bs_env.txt bs_prepare.txt bs_preflight.txt bs_run.txt; do { $PY -c "import sys; sys.stdout.buffer.write('SANDBOX：不是证据\n'.encode())"; cat "$OUT/$f"; } > "metrix/specialist/base_select/results/command_output/$f"; done
head -1 metrix/specialist/base_select/results/SUMMARY.md metrix/specialist/base_select/results/manifest.json
ls -la metrix/specialist/base_select/results metrix/specialist/base_select/results/command_output
git status --short
git add metrix/specialist/base_select/results/command_output/bs_env.txt metrix/specialist/base_select/results/command_output/bs_prepare.txt metrix/specialist/base_select/results/command_output/bs_preflight.txt metrix/specialist/base_select/results/command_output/bs_run.txt
git diff --cached --stat
git commit -m "metrix specialist base_select: command output of the A100 run (SANDBOX: not evidence)"
git push origin metrix-e2
git status --short; git log --oneline -8; git rev-parse HEAD origin/metrix-e2
```

核对：第一个 `git status --short` 只列出 `command_output/` 下的四个新文件；最后一个没有输出；`rev-parse` 的两行相同。

- 报告 Owner：全部提交的 hash；`results/SUMMARY.md` 原文（六张表）；`candidates.json` 中四个 revision；每个模型的状态（DONE / 未开始 / 停止及原因）、复算是否相同、参数量是否与 config 公式相同、tie 数、耗时与 GPU 时钟总秒数（第一次实测）；设备全名与主机名。不写推荐；选择由 Owner 做。
- 不提交：模型权重与 `$INPUTS` 下的任何文件。机器上的文件不删除（删除需 Owner 指令）。是否终止（Terminate）机器由 Owner 决定。
