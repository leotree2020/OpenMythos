SANDBOX：不是证据

# SB3 · 在租用的 A100 上执行的命令（RUN_ON_A100.md）

依据：`metrix/sandbox/sb3/OWNER_MESSAGE.md`（Owner 2026-12-08 批准的 SB3 准备任务，C 部分第 5 项；同日的第二条消息「SB3 的脚本修订」，A 部分第 4 项：本文件与修订后的脚本同步）；`metrix/CLAUDE.md` 第 11 节 b 款（SANDBOX）与第 12 节；`metrix/e1-v1b/RUNBOOK_A100_V1B.md`（下称“v1b 手册”）第 1 节、第 3.0–3.4 节；`metrix/sandbox/sb2/RUN_ON_A100.md`（SB2 的同类文件，本文件照它的结构写）。

本文件不是租卡的批准：租用 GPU 由 Owner 决定（`metrix/CLAUDE.md` 第 7 节）。SB3 的结果不参与任何 Gate，不进入任何正式结论。

分工：第 1 节由 Owner 在机器的终端中粘贴；第 2–8 节由机器上的 Executor（Claude Code）执行，Owner 也可以照原文粘贴。下面的命令只含 ASCII 字符，不含需要替换的占位符。

## 0. 前提与机器

- `metrix/sandbox/sb3/OWNER_MESSAGE.md` 已提交并推送到 `metrix-e2`（提交 f6881b0；第二条消息「SB3 的脚本修订」追加于提交 df4ad18）。`run_sb3.py` 开始时核对：工作区中的这个文件与 `HEAD`、`origin/metrix-e2` 中的完全相同，否则拒绝运行（第 11 节 b 款）。
- 运行所用的提交：准备任务的报告与 Review Gate 的运行指令写明；第 1 节 (2a) 打印的 `git log --oneline -3` 的第一行应与之相同，不同则停下报告 Owner。`run_sb3.py` 把运行时的提交号与每个 SB3 脚本的 sha256 写进结果文件（`code_commit`、`code_sha256`）。
- 机器：单张 NVIDIA A100 80GB（PCIe 或 SXM4）。`run_sb3.py` 用 E2B 的设备检查（`metrix_e2b.compute.check_device`，正式模式：设备名以 `NVIDIA A100` 开头、显存 ≥ 79 GiB、库版本等于 v1b 锁定文件），不符即拒绝运行。`nvidia-smi` 的 CUDA Version ≥ 13.0，Linux x86_64，能访问 github.com、huggingface.co、pypi.org / files.pythonhosted.org（以及 claude.ai，若在机器上用 Claude Code）。
- **内存 ≥ 64 GB**（与 SB2 同一检查）：阶段 2 的起点模型（阶段 1 停止那一步的模型）以 float32 state dict 的副本保存在 CPU 内存中，每份约 6.9 GB；M-KL-s1 的副本要留到 M-KL-s2 开始，所以 R-T-s1 结束时 3 份同时存在，约 20.6 GB（推算），另加加载模型与 `state_sha256` 时的临时副本约 7 GB（推算）。不写 checkpoint 文件。
- **磁盘**：venv 约 6 GB、模型权重约 4.1 GB、非 TEST 输入约 0.1 GB、生成的数据数 MB，合计约 11 GB。`owner_setup_a100.sh` 的 300 GB 检查不改，Owner 仍租 Container disk 350 GB（v1b 手册第 1 节）。运行期间不得 Stop。
- **TEST**：本文件的下载命令只下载非 TEST 输入（`sb3_data.py fetch`：不下载 MMLU 的 test parquet）；`run_sb3.py` 只生成 TRAIN 与 DEV 文件。SB3 的每个入口先装上 TEST 守卫（Python audit hook）：打开 E2B 的 TEST 文件名、MMLU test split 的文件、`metrix/e2b/results/` 下的 TEST 明细目录与 TEST 结果 / 标记文件、`metrix/e2b/audit/`，以及 `metrix/e2b/results/` 下除 N 的 DEV 记录、第 1 步记录与 F/A 的 stage1 / seq 运行记录以外的任何文件，一律以 PermissionError 拒绝（这台机器克隆的仓库中就有 E2B 的 TEST 结果文件）。被拒绝的路径写进结果文件的 `test_guard_refused`（应为空）。
- **新下载**（OWNER_MESSAGE.md A 部分第 5 项）：问答项来源是 MMLU 的 dev split：`cais/mmlu`，revision `c30699e8356da336a370243923dbaf21066bb9fe`（D2 冻结的同一 revision），文件 `all/dev-00000-of-00001.parquet`，76504 字节，sha256 `2b19bde1ed8ca6b482fb283abc90e8e0d9d228947029c0b91795d64b28b3bc3f`（固定在 `sb3_data.MMLU_DEV`，下载后核对，不符即停）。285 行；排除提示与 D2 DEV 提示相同的 1 条（与 V1 D2 DEV 相同 1 条，与 E2B D2 DEV 相同 0 条）后为 284 条问答项（`acceptance/prepare_stdout.txt`）。
- **M-KL 的损失**（第二条消息 A 部分第 1 项）：事实损失 + λ ×（KL_text + KL_ans），λ 为 A 的冻结值（1.0）。KL_text：4 段普通文本上的 KL，即 E2B 的 `train.anchor_kl`（位置 t ≥ 2 的 token 平均）；KL_ans：4 个问答提示各自只在预测答案字母的那一个位置（D2 打分上下文 chat(p) + 'The answer is' 的最后一个位置，`evaluate.score_d2` 读取字母分布的位置；输入只有这个上下文）上的 KL(p_N ‖ p_θ)，对 4 项取平均；问答提示的其余位置不计 KL。每步分别记录 `kl_text` 与 `kl_ans`；`sb3_summary.md` 运行表中 M-KL 两行的最后一列给出两者在停止处前 10 步（含停止的那一步）的平均。R-TQ、R-T 未改。
- **停止规则**（E2B 冻结规则，OWNER_MESSAGE.md A、B 部分）：阶段 1 粗检每 6 步，Acq1 ≥ 0.40 之后每步检查，第一次 ≥ 0.80 即停，S_max 160；阶段 2 同样，门槛为 Acq2 ≥ 0.20，S_max 120。停止处做完整的 DEV 评测。阶段 1 为 NEVER 的配方，其阶段 2 不运行。
- **时间**：GPU 时间由脚本限制：累计 55 分钟起不再开始新的运行；任何操作按已测最大耗时 × 1.5 预计会在 60 分钟之后结束则不开始（当前运行记为 CUT，后面的记为 NOT_RUN）；看门狗在 62 分钟结束进程（只防卡死）。每个运行结束后写一次结果文件。估算（推算；各项常数的实测出处见 `acceptance/estimate_gpu_time_stdout.txt`）。修订后 M-KL 每步的 KL 位置由文本 508 个 + 问答提示的全部位置（步 1–160 平均共 1012 个）减为 508 + 4 = 512 个，问答项的输入少 1 个 token；每个 KL 位置的耗时按显存带宽推算为约 9.7 微秒（不是实测），M-KL 每步由 0.693 秒变为 0.687 秒（推算），合计几乎不变：

| 情形 | 依据（推算） | 合计 | 预计跑不完的运行 |
|---|---|---|---|
| 预期 EXPECTED | 各运行的转逐步步与 s* 取同配置、同阶段的 E2B 种子 101 基准 | 约 45.4 分钟 | 无 |
| 慢 SLOW | 基准的 1.5 倍 | 约 59.9 分钟 | R-T-s2 CUT（51.9 分钟开始；其停止处的评测约在 58.1 分钟开始，58.1 分钟 + 1.5 × 113 秒 > 60 分钟，按 × 1.5 规则不开始） |
| 最晚 LATEST | s* = S_max（还能停住的最长情形） | 超过 60 分钟 | R-T-s1 CUT；M-KL-s2、R-TQ-s2、R-T-s2 NOT_RUN |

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
{ date -u; sha256sum ~/owner_setup_a100.sh "$REPO/metrix/e1-v1b/scripts/owner_setup_a100.sh"; git -C "$REPO" branch --show-current; git -C "$REPO" rev-parse HEAD; git -C "$REPO" config user.name; ls -d "$WORK/sb3" 2>&1; } 2>&1 | tee -a "$E"
```

核对：CUDA Version >= 13.0、NVIDIA A100 80GB、根分区可用 >= 300 GB、`free -g` 的 total >= 64；两个脚本的 sha256 相同；分支为 `metrix-e2`；user.name 为 `leotree2020`；最后一行是 `ls: cannot access '/root/metrix-run/work/sb3': No such file or directory`（SB3 的数据目录是新的；已存在则停下报告 Owner）。`~` 不是 `/root` 时，按 v1b 手册第 3.0 节末尾改路径。`PYTHONDONTWRITEBYTECODE=1`：E2B 的模块只读调用，不在 `metrix/e2b/src` 下写字节码缓存。

## 3. Python 与依赖（v1b 手册第 3.2 节，不变）

两条长命令，依次发送（s3_2a 的核对通过之后再发 s3_2）：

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

## 4. 设备与库（v1b 手册第 3.3 节，不变）

```bash
{ date -u; $PY -c "import torch, socket; print(torch.__version__, torch.version.cuda, torch.cuda.is_available(), torch.cuda.get_device_name(0), torch.cuda.get_device_properties(0).total_memory, socket.gethostname())"; } 2>&1 | tee -a "$E"
```

## 5. 输入下载（只下载非 TEST 输入）

三条长命令，依次发送；每条的预期：退出码 0，最后一行 `RESULT: PASS`（后两条是 E2B 的命令，打印文件的 sha256）。

```bash
# sb3_fetch: Qwen tokenizer, parcae tokenizer, anchor parquet, MMLU validation parquet, MMLU dev parquet (no TEST parquet)
source ~/metrix-vars.sh && cd "$REPO" && { date -u; $PY metrix/sandbox/sb3/sb3_data.py fetch --inputs "$INPUTS"; } 2>&1 | tee -a "$WORK/command_output/fetch.txt"
# s3_4_config
source ~/metrix-vars.sh && cd "$REPO" && { date -u; PYTHONPATH=metrix/e2b/src $PY -m metrix_e2b.models fetch-config --inputs "$INPUTS"; } 2>&1 | tee -a "$WORK/command_output/fetch.txt"
# s3_4_model (runs the E2B device check first; refuses any other host)
source ~/metrix-vars.sh && cd "$REPO" && { date -u; PYTHONPATH=metrix/e2b/src $PY -m metrix_e2b.models fetch-model --inputs "$INPUTS"; } 2>&1 | tee -a "$WORK/command_output/fetch.txt"
```

核对：`fetch.txt` 中 `sb3_fetch` 一段有 `qa_source ... sha256 2b19bde1ed8ca6b482fb283abc90e8e0d9d228947029c0b91795d64b28b3bc3f = SB3 fixed value` 与 `not downloaded: d2_test_source (SB3 reads no TEST)`；`find "$INPUTS" -name '*.parquet'` 只列出三个文件：anchor 的 parquet、`d2_source/all/validation-00000-of-00001.parquet`、`qa_source/all/dev-00000-of-00001.parquet`：

```bash
source ~/metrix-vars.sh && { date -u; find "$INPUTS" -name '*.parquet'; du -sh "$INPUTS"; } 2>&1 | tee -a "$WORK/command_output/fetch.txt"
```

## 6. SB3 运行（长命令 `sb3_run`）

在 tmux 的单独窗口中运行，写结束标记：

```bash
source ~/metrix-vars.sh && cd "$REPO"
cat > "$WORK/command_output/sb3_run.sh" <<'EOF'
set -o pipefail; source ~/metrix-vars.sh && cd "$REPO" || exit 1
{ $PY metrix/sandbox/sb3/run_sb3.py --inputs "$INPUTS" --work "$WORK/sb3"; echo "exit=$?"; date -u; } 2>&1 | tee "$WORK/command_output/sb3_run.txt"
EOF
tmux new-window -n sb3_run "bash $WORK/command_output/sb3_run.sh; echo exit=\$? >> $WORK/command_output/sb3_run.end"
```

`run_sb3.py` 依次：装上 TEST 守卫；核对 Owner 消息已入库；读取 E2B 的冻结文件与合同（S_max、检查规则、学习率、权重衰减、λ、warmup、流的 purpose 都从冻结文件读，并与 Owner 消息核对）；设备检查；按 E2B 的规则生成非 TEST 数据到 `$WORK/sb3/data`，逐个核对 E2B 冻结的参考哈希与 E2B 第 1 步记录的哈希（`metrix/e2b/results/step1_record.json`）；问答项（MMLU dev，排除与 D2 DEV 提示相同的，种子 101 打乱后循环）；N 的 DEV 记录（`metrix/e2b/results/n_dev_record.json`，第一次加载模型后核对 state_sha256 与记录相同）；核对模型文件；GPU 时钟开始；6 个运行（M-KL-s1、R-TQ-s1、R-T-s1、M-KL-s2、R-TQ-s2、R-T-s2）。每个运行结束后重写一次 `metrix/sandbox/sb3/results/sb3_result.json` 与 `sb3_summary.md`。数据生成与问答项在 GPU 时钟开始之前，在 CPU 上进行（CPU 容器上 `sb3_data.py prepare` 在 strace 下实测 19 秒（修订后在新容器上重跑；修订前的一次为 13 秒），见 `acceptance/prepare_stdout.txt` 的起止时间）。

进度：`tmux select-window -t sb3_run`，或 `tail -5 "$WORK/command_output/sb3_run.txt"`。

`sb3_run.end` 的预期为 `exit=0`（包装命令的退出码）；`run_sb3.py` 自己的退出码是 `sb3_run.txt` 倒数第二行的 `exit=`：

| 值 | 含义 | 结果文件 |
|---|---|---|
| `exit=0` | 6 个运行跑完，或按时间规则正常结束（`end_reason` 写明；CUT / NOT_RUN 的运行在表中标出） | 已写出 |
| `exit=3` | 显存规则停止（某次操作的 max_memory_reserved > 0.80 × 总显存） | 已写出 |
| `exit=4` | 看门狗结束进程（GPU 时钟 62 分钟仍未停止：卡死） | 只有上一个运行结束时写出的部分 |
| `exit=1` | 其他停止（`end_reason` 与 `traceback` 写明；GPU 时钟开始之前停止时不写结果文件，只有 `sb3_run.txt`） | 视停止位置 |

`.end` 出现后再继续。不论退出码，只要结果文件存在，就做第 7 节的提交；不重跑（是否重跑由 Owner 决定）。

## 7. 提交与推送（只 `git add` `metrix/sandbox/sb3/results/` 下的明确路径）

命令输出复制到 `results/command_output/`，每个复制件开头加一行 `SANDBOX：不是证据`（标签由 Python 以 \u 转义写出；复制件的文件名：`sb3_run.txt`、`sb3_run.end.txt`、`env.txt`、`fetch.txt`）：

```bash
source ~/metrix-vars.sh && cd "$REPO"
mkdir -p metrix/sandbox/sb3/results/command_output
for f in sb3_run.txt sb3_run.end env.txt fetch.txt; do { $PY -c "import sys; sys.stdout.buffer.write('SANDBOX\uff1a\u4e0d\u662f\u8bc1\u636e\n'.encode())"; cat "$WORK/command_output/$f"; } > "metrix/sandbox/sb3/results/command_output/${f%.txt}.txt"; done
ls -la metrix/sandbox/sb3/results metrix/sandbox/sb3/results/command_output
git add metrix/sandbox/sb3/results/sb3_result.json metrix/sandbox/sb3/results/sb3_summary.md metrix/sandbox/sb3/results/command_output/sb3_run.txt metrix/sandbox/sb3/results/command_output/sb3_run.end.txt metrix/sandbox/sb3/results/command_output/env.txt metrix/sandbox/sb3/results/command_output/fetch.txt
git diff --cached --stat
git commit -m "metrix: SB3 results on the A100 (SANDBOX, not evidence)"
git push origin metrix-e2
git status --short; git log --oneline -1
```

核对：`git diff --cached --stat` 只列出上面六个路径；结果文件不存在时（第 6 节 `exit=1` 的早期停止），从 `git add` 中去掉 `sb3_result.json` 与 `sb3_summary.md` 两项再提交命令输出。`git push` 只做普通推送，不 force push，不推送标签，不经 PR。push 因远端有新提交被拒时：`git pull --no-rebase origin metrix-e2` 之后再 push 一次，仍失败则停下报告 Owner。

## 8. 之后

- 报告 Owner：最后的提交号、`sb3_summary.md` 的各表、`end_reason`、GPU 秒数、设备全名与主机名、CUT / NOT_RUN 的运行、`test_guard_refused`（应为空）。
- 不提交：模型权重、`$WORK` 下的数据目录。机器上的文件不删除（删除需 Owner 指令）。
- 终止（Terminate）机器由 Owner 在推送之后决定。
