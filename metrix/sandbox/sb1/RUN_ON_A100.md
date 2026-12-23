SANDBOX：不是证据

# SB1 · 在租用的 A100 上执行的命令（RUN_ON_A100.md）

依据：`metrix/sandbox/sb1/OWNER_MESSAGE.md`（Owner 2026-12-06 10:34 JST 批准的 SB1 准备任务，第二部分第 10 项）；`metrix/CLAUDE.md` 第 11 节 b 款（SANDBOX）；`metrix/e1-v1b/RUNBOOK_A100_V1B.md`（下称“v1b 手册”）第 1 节、第 3.0–3.4 节，本文件只把其中的分支换成 `metrix-e2`，命令的其余部分不变。

本文件不是租卡的批准：租用 GPU 由 Owner 决定（`metrix/CLAUDE.md` 第 7 节）。SB1 的结果不参与任何 Gate，不进入任何正式结论。

## 0. 前提与机器

- `metrix/sandbox/sb1/OWNER_MESSAGE.md` 已提交并推送到 `metrix-e2`（提交 fc80edc69406d53d611f5e76f93f28aec2de0904）。`run_sb1.py` 开始时核对：工作区中的这个文件与 `HEAD`、`origin/metrix-e2` 中的完全相同，否则拒绝运行（第 11 节 b 款）。
- 机器与 v1b 手册第 1 节相同：单张 NVIDIA A100 80GB（PCIe 或 SXM4），`nvidia-smi` 的 CUDA Version ≥ 13.0，Linux x86_64，内存 ≥ 64 GB，能访问 github.com、huggingface.co、pypi.org / files.pythonhosted.org（以及 claude.ai，若在机器上用 Claude Code）。
- **磁盘**：SB1 不保存任何 checkpoint（模型在进程内从阶段 1 接到阶段 2，每个 arm 从底座权重重新加载）。需要的空间约为：venv 约 6 GB、模型权重约 4.1 GB、分词器与 parquet 等输入约 0.1 GB、生成的数据约 2.5 MB，合计约 11 GB，远小于 300 GB。`owner_setup_a100.sh` 的 300 GB 检查不改，Owner 仍租 Container disk 350 GB（v1b 手册第 1 节的 Runpod 做法：只用 Container disk，不加 Volume）。
- 运行期间不得 Stop（Stop 会丢弃 Container disk 上的内容）。
- 时间：SB1 本身的 GPU 时间由脚本限制在 60 分钟以内（55 分钟后不再开始新的 arm 或新的完整评测）；按 v1b 实测常数的估算见 `acceptance/estimate_gpu_time_stdout.txt`（预期约 44 分钟）。另加环境安装与下载（v1b 手册第 7 节：约 1.5–2 小时，主要是依赖与权重的下载）。

## 1. 开机（Owner；v1b 手册第 3.0 节，换成本分支）

在新开机器的终端中粘贴一次下面这一行（只含 ASCII 字符）。它从 `metrix-e2` 分支下载 `metrix/e1-v1b/scripts/owner_setup_a100.sh`（与 v1b 分支上的文件相同，本任务未改动），打印 sha256，再以文件运行：

```bash
cd ~ && { command -v curl >/dev/null 2>&1 || { apt-get update -y && apt-get install -y --no-install-recommends ca-certificates curl; }; } && curl -fsSL -o owner_setup_a100.sh https://raw.githubusercontent.com/leotree2020/OpenMythos/metrix-e2/metrix/e1-v1b/scripts/owner_setup_a100.sh && sha256sum owner_setup_a100.sh && bash owner_setup_a100.sh
```

脚本以非 0 退出（CUDA Version < 13.0、根分区可用 < 300 GB 等）：停止、退租，报告 Owner。脚本以 0 退出、最后一行为 `owner_setup_a100.sh: 完成` 之后，脚本已把仓库克隆到 `~/OpenMythos` 并检出了 `metrix-e1-v1b-protocol-v1`。脚本末尾打印的四组命令中：

- 第 (1) 组（git 身份与凭据缓存）照打印的原样粘贴。
- 第 (2) 组**改为**下面两块：先换到本分支，再单独粘贴 `git push --dry-run` 一行（提示 Username / Password 时输入 GitHub 用户名与 token，与 v1b 相同）。

```bash
cd ~/OpenMythos && git fetch origin metrix-e2 && git checkout metrix-e2 && git branch --show-current && git rev-parse HEAD
```

```bash
git push --dry-run origin metrix-e2
```

- 第 (3) 组（`tmux new -s metrix`）照原样。第 (4) 组（在 tmux 中启动 Claude Code）可选：下面的命令也可以由 Owner 直接在 tmux 中执行。

## 2. 变量文件与环境记录（v1b 手册第 3.0 节后半，不变；另记分支与 HEAD）

```bash
mkdir -p /root/metrix-run
cat > ~/metrix-vars.sh <<'EOF'
export WORK=/root/metrix-run/work INPUTS=/root/metrix-run/inputs VENV=/root/metrix-run/venv
export REPO=/root/OpenMythos
export E="$WORK/command_output/env.txt"
EOF
source ~/metrix-vars.sh
mkdir -p "$WORK/command_output"
{ date -u; hostname; nvidia-smi; nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv; ldd --version | head -1; python3.13 --version; df -h / "$WORK"; free -g; tmux -V; } 2>&1 | tee -a "$E"
{ date -u; sha256sum ~/owner_setup_a100.sh "$REPO/metrix/e1-v1b/scripts/owner_setup_a100.sh"; git -C "$REPO" branch --show-current; git -C "$REPO" rev-parse HEAD; } 2>&1 | tee -a "$E"
```

核对：CUDA Version >= 13.0、NVIDIA A100 80GB、根分区可用 >= 300 GB、内存 >= 64 GB；两个脚本的 sha256 相同；分支为 `metrix-e2`。`~` 不是 `/root` 时，按 v1b 手册第 3.0 节末尾改路径。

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
"$PY313" -m venv "$VENV" 2>&1 | tee -a "$E"
echo 'export PY="$VENV/bin/python"' >> ~/metrix-vars.sh && source ~/metrix-vars.sh
mkdir -p "$VENV.tmp" && { date -u; $PY -m pip install --no-cache-dir pip==26.3 && TMPDIR="$VENV.tmp" $PY -m pip install --no-cache-dir --require-hashes --no-deps -r metrix/e1-v1b/requirements.lock && $PY -m pip check; } 2>&1 | tee -a "$E"
```

核对：`env.txt` 的最后一行是 `No broken requirements found.`。

## 4. 设备与库（v1b 手册第 3.3 节，不变）

```bash
{ date -u; $PY -c "import torch, socket; print(torch.__version__, torch.version.cuda, torch.cuda.is_available(), torch.cuda.get_device_name(0), torch.cuda.get_device_properties(0).total_memory, socket.gethostname())"; } 2>&1 | tee -a "$E"
```

## 5. 输入下载（v1b 手册第 3.4 节，不变）

三条长命令，依次发送；每条的预期：退出码 0，最后一行 `RESULT: PASS`。

```bash
# s3_4_data
{ date -u; PYTHONPATH=metrix/e1-v1b/src $PY -m metrix_e1v1b.data fetch --inputs "$INPUTS"; } 2>&1 | tee -a "$WORK/command_output/fetch.txt"
# s3_4_config
{ date -u; PYTHONPATH=metrix/e1-v1b/src $PY -m metrix_e1v1b.models fetch-config --inputs "$INPUTS"; } 2>&1 | tee -a "$WORK/command_output/fetch.txt"
# s3_4_model
{ date -u; PYTHONPATH=metrix/e1-v1b/src $PY -m metrix_e1v1b.models fetch-model --inputs "$INPUTS"; } 2>&1 | tee -a "$WORK/command_output/fetch.txt"
```

说明：`s3_4_data` 是 v1b 的下载命令，原样沿用。它也下载 MMLU 的 TEST parquet，并只对整个文件求 sha256（v1 协议第 0 节「读取 TEST 数据」的定义，v1b 沿用：对整个文件求哈希不算读取；v1b 手册第 2 节：第 10 步之前只求整个文件的 sha256、读文件尾的行数）。`run_sb1.py` 不打开这个文件：`sb1_data.py` 从 v1b 的输入路径表中去掉 `d2_test_source` 一项，之后不再触及（CPU 上的 strace 记录见 `acceptance/no_test_access.txt`）。如果 Owner 希望这个文件根本不下载，需要另写一个只下载非 TEST 输入的命令，本文件未作这一改动。

## 6. SB1 运行（长命令 `sb1_run`）

按 v1b 手册第 1 节的做法，在 tmux 的单独窗口中运行，写结束标记：

```bash
source ~/metrix-vars.sh && cd "$REPO"
cat > "$WORK/command_output/sb1_run.sh" <<'EOF'
set -o pipefail; source ~/metrix-vars.sh && cd "$REPO" || exit 1
{ $PY metrix/sandbox/sb1/run_sb1.py --inputs "$INPUTS" --work "$WORK/sb1"; echo "exit=$?"; date -u; } 2>&1 | tee "$WORK/command_output/sb1_run.txt"
EOF
tmux new-window -n sb1_run "bash $WORK/command_output/sb1_run.sh; echo exit=\$? >> $WORK/command_output/sb1_run.end"
```

`run_sb1.py` 依次：核对 Owner 消息已入库；读取 v1b 的冻结文件与合同；按 v1b 的方式生成非 TEST 数据到 `$WORK/sb1/data` 并逐个核对参考哈希；两批的 fact 清单与入库的 `metrix/sandbox/sb1/batches/sb1_batches.json` 比对；核对模型文件；GPU 时钟开始；N 的完整 DEV 评测；F-seq、F-replay、A-seq 三个 arm。每个 arm 结束后都重写一次结果文件。

`sb1_run.end` 的预期为 `exit=0`（它记录的是包装命令的退出码）；`run_sb1.py` 自己的退出码是 `sb1_run.txt` 倒数第二行的 `exit=`：

| 值 | 含义 | 结果文件 |
|---|---|---|
| `exit=0` | 三个 arm 跑完，或按时间限制正常结束（`sb1_result.json` 的 `end_reason` 写明） | 已写出 |
| `exit=3` | 显存规则停止（max_memory_reserved > 0.80 × 总显存） | 已写出（N 的评测之后的部分） |
| `exit=1` | 其他停止（`end_reason` 与 `traceback` 写明；N 的评测完成之前停止时不写结果文件，只有 `sb1_run.txt`） | 视停止位置 |

`.end` 出现后再继续。不论退出码，只要结果文件存在，就做第 7 节的提交；不重跑（是否重跑由 Owner 决定）。

## 7. 提交与推送（只 `git add` `metrix/sandbox/sb1/results/` 下的明确路径）

命令输出复制到 `results/command_output/`，每个复制件开头加一行 `SANDBOX：不是证据`（命令本身只含 ASCII 字符，标签由 Python 以 \u 转义写出；复制件的文件名：`sb1_run.txt`、`sb1_run.end.txt`、`env.txt`、`fetch.txt`）：

```bash
source ~/metrix-vars.sh && cd "$REPO"
mkdir -p metrix/sandbox/sb1/results/command_output
for f in sb1_run.txt sb1_run.end env.txt fetch.txt; do { $PY -c "import sys; sys.stdout.buffer.write('SANDBOX\uff1a\u4e0d\u662f\u8bc1\u636e\n'.encode())"; cat "$WORK/command_output/$f"; } > "metrix/sandbox/sb1/results/command_output/${f%.txt}.txt"; done
ls -la metrix/sandbox/sb1/results metrix/sandbox/sb1/results/command_output
git add metrix/sandbox/sb1/results/sb1_result.json metrix/sandbox/sb1/results/sb1_summary.md metrix/sandbox/sb1/results/command_output/sb1_run.txt metrix/sandbox/sb1/results/command_output/sb1_run.end.txt metrix/sandbox/sb1/results/command_output/env.txt metrix/sandbox/sb1/results/command_output/fetch.txt
git diff --cached --stat
git commit -m "metrix: SB1 results on the A100 (SANDBOX, not evidence)"
git push origin metrix-e2
git status --short; git log --oneline -1
```

核对：`git diff --cached --stat` 只列出上面六个路径；结果文件不存在时（第 6 节 `exit=1` 的早期停止），从 `git add` 中去掉 `sb1_result.json` 与 `sb1_summary.md` 两项再提交命令输出。`git push` 只做普通推送，不 force push，不推送标签。

## 8. 之后

- 报告 Owner：最后的提交号、`sb1_summary.md` 的表、`end_reason`、GPU 秒数、设备全名与主机名。
- 不提交：模型权重、`$WORK` 下的数据目录。机器上的文件不删除（删除需 Owner 指令）。
- 终止（Terminate）机器由 Owner 在推送之后决定。
