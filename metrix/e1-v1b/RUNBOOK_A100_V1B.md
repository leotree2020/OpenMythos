# METRIX · E1-V1B · A100 操作手册(RUNBOOK_A100_V1B.md)

依据:`tasks/E1V1B_IMPLEMENTATION_TASK_ORDER_V1.md` 第一部分第 3、4 项;协议 v1b(`METRIX_E1V1B_PROTOCOL.md`,冻结提交 `cad9de8e594c400083cabffcd99830c94b81f486`,`PROTOCOL_FROZEN`)第 0、10、12、13、14、16 节,及其沿用的 v1 协议条文(v1 冻结提交 `9a19e70e1bc16130368caa00bd1bf6fbc126bc8c`)。底本:`metrix/e1-v1/RUNBOOK_A100_V1.md`(下称“v1 手册”;本手册按 v1b 改写,v1 手册不改)。v1 正式运行指令(`metrix/e1-v1/tasks/E1V1_FORMAL_RERUN_OWNER_MESSAGE.md` 第四部分)中 Review Gate 的裁决 R1–R9 对 v1b 仍适用的各条,逐条写在第 5.6 节。

本手册只写怎样执行。门槛、超参、种子、哈希一律由代码从冻结文件读取;手册中出现的哈希只用于人工核对,出现的数值都注明出处。

**开始之前的四个前提**(任一不满足就不租卡):

1. **Owner 对租卡与 H 的批准已入库并推送**(事件 `gpu_rental`,第 4 节;协议第 16 节)。`gpu-trial` 与 `formal` 都在开始时核对(`pipeline.formal_approvals`),没有即拒绝。H = 12 小时(协议第 12 节)。
2. **没有 PENDING 的解释**。`src/metrix_e1v1b/interpretations.py` 中有 PENDING 的解释时,TEST 的两条命令(`test-generate`、`test-evaluate`)一律拒绝(`testgate.authorize`;Task Order 第三部分);`gpu-trial` 与 `formal` 不检查这一点。实现阶段登记的 V1B-I1–V1B-I21 都是 PENDING,须由 Review Gate 裁决。没有裁决就租卡,`formal` 跑完之后 TEST 必然被拒绝,而租用的机器上不改代码(下一段)。第 3.1 节的核对命令打印 `pending: None` 才继续。
3. **分支设置**:`metrix-e1-v1b-protocol-v1` 须禁止 force push、禁止删除、允许直接推送(与 v1 相同)。TEST 闸门的“只评一次”以远端分支不丢提交为前提。2026-12-05 的查询(`reports/impl/branch_rules.txt`):仓库规则集 28279713 对本分支有 `deletion` 与 `non_fast_forward` 两条规则(没有经典的分支保护);Owner 在租卡之前确认该规则集仍然有效。
4. **CPU 环境中已完成的准备**:依赖锁定(`requirements.lock`,从 v1 原样复制)、输入文件的哈希、数据生成与参考哈希、冒烟测试(`run_v1b.py smoke` 与 `run_v1b.py gpu-trial --smoke`)、终止前核对的三次演练,都已在 CPU 环境完成(实现阶段的报告,`reports/impl/`)。

**与 metrix/CLAUDE.md 的关系**:A100 上的依赖安装、输入与权重下载属于正式流程;“租卡后只跑正式流程”指不在租用的机器上开发、调试或试跑(v1 手册开头的读法,沿用)。协议第 10 节第 T 步的 GPU 试跑是协议规定的一步(不属于正式运行,但在正式运行之前、在同一台机器上必须执行),不是这里所说的“试跑”。在租用的机器上只执行本手册的命令:不改代码、不改冻结内容;出现问题时停下,报告 Owner(第 5 节总则)。`run_v1b.py smoke` 与 `run_v1b.py gpu-trial --smoke` 只在 CPU 环境、正式运行之前运行,不在租用的机器上运行。

---

## 1. 机器与平台

**只租满足下表的机器**;开机后的第一件事是 Owner 运行 `scripts/owner_setup_a100.sh`(第 3.0 节),它打印 `nvidia-smi` 与 `df -h /`,CUDA Version < 13.0 或根分区可用空间 < 300 GB 时以非 0 退出并用中文说明。任一项不满足即停止、退租,报告 Owner(不装驱动、不换 CUDA 构建)。

| 项 | 要求 | 检查 |
|---|---|---|
| GPU | 单张 NVIDIA A100 80GB,**PCIe 或 SXM4**(协议第 12 节):`torch.cuda.get_device_name(0)` 以 `NVIDIA A100` 开头且 `total_memory ≥ 79 × 2^30` 字节(ST8;规则读自 Pilot 冻结提交的 `SEARCH_SPACE.json`,v1 解释 V1-I8,沿用) | `nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv` |
| 驱动 | `nvidia-smi` 右上角 “CUDA Version” ≥ 13.0(`requirements.lock` 中 torch 2.11.0 的 Linux wheel 基于 CUDA 13.0,由 wheel 提供运行库,不另装 CUDA toolkit) | `owner_setup_a100.sh`;安装后 `torch.version.cuda` 为 `13.0`、`torch.cuda.is_available()` 为 True |
| 磁盘 | 根分区 `/` 可用 **≥ 300 GB**(Task Order 第一部分第 3、4 项)。`<work>`、`<inputs>`、venv 都放在根分区的 `/root/metrix-run/` 下。协议第 12 节:完整 checkpoint 最多 30 个(含试跑 2 个、预检 1 个),每个 6.88 GB,L 的适配器最多 8 个,合计约 207.5 GB;另有模型约 4.1 GB、venv 约 6 GB、数据与 TEST 文件。每次保存 checkpoint 之前代码检查可用空间 ≥ 2 × 6.88 GB(ST18) | `df -h /` |
| 内存 | ≥ 64 GB(写 TEST 标记之前在 CPU 上逐个读入 checkpoint,峰值约 21 GB,第 3.11 节) | `free -g` |
| 系统 | Linux x86_64,glibc ≥ 2.28 | `ldd --version` |
| Python | CPython 3.13.18(`requirements.lock` 第 2 行)。没有这个版本或不能建 venv 时按第 3.2 节的 3.2a 用 uv 0.13.10 安装;装不到即停下报告 Owner | `python3.13 --version` |
| 网络 | github.com(克隆、推送)、huggingface.co(分词器、parquet、模型)、pypi.org / files.pythonhosted.org(依赖)、claude.ai(安装 Claude Code) | — |
| Git | 非浅克隆;能向 `leotree2020/OpenMythos` 的 `metrix-e1-v1b-protocol-v1` 直接(快进)推送的凭据;提交者身份 | `git config user.name; git config user.email` |
| 终端 | 长命令在 `tmux` 中运行(SSH 断开时前台进程收到 SIGHUP) | `tmux -V` |
| 同一台机器 | GPU 试跑(第 T 步)与正式运行(第 1–11 步)在同一台机器上:第 1 步核对设备全名与主机名都等于最近一次通过的试跑记录(协议第 10 节第 1 步);设备全名在第 1 步写入 `<work>/device_ledger.json` 与 `results/step1_record.json`,此后每次训练或评测开始时比对(ST9,整批作废) | — |

**Runpod 的做法**(沿用 v1 手册第 1 节,数值按 v1b 改):

- 模板选 `nvidia-smi` 显示 CUDA ≥ 13.0 的镜像;开机后以 `owner_setup_a100.sh` 打印的 `nvidia-smi` 为准。
- **只用 Container disk,不加 Volume**;大小按“根分区可用 ≥ 300 GB”选:镜像本身也占用根分区,建议 Container disk ≥ 350 GB(`owner_setup_a100.sh` 以 `df` 测得的可用空间为准,按 10^9 字节计 GB)。`<work>`、`<inputs>`、venv 都在 Container disk(根分区)上。
- **运行期间不得 Stop**:Stop 会丢弃 Container disk 上的全部内容(checkpoint、`device_ledger.json`、`gpu_clock.json`、TEST 文件),也可能换到另一张卡或另一个主机名(ST9;第 1 步的“同一台机器”核对)。从开机到第 13 步的终止前核对通过并推送,机器一直运行;等待 Owner 批准的时间也计费(第 7 节)。
- **账户余额须足够支付全程**(第 7 节),另留余量:余额耗尽时平台会停止机器,后果同 Stop。
- 终止(Terminate)只在第 6 节的条件满足之后,由 Owner 执行。

**在 A100 主机上运行 Claude Code**:Executor(Claude Code)在 A100 主机上从仓库根目录(`owner_setup_a100.sh` 克隆的 `~/OpenMythos/`)、在 `metrix-e1-v1b-protocol-v1` 的检出上启动,使 `CLAUDE.md`、`metrix/CLAUDE.md` 与 `.claude/agents/code-reviewer.md`、`.claude/agents/data-auditor.md` 在会话开始时加载。

- 前提:`owner_setup_a100.sh` 已安装 Claude Code;Owner 已按脚本末尾的提示设置 git 身份与推送凭据,并登录 Claude Code。
- 顺序:Owner 在 `tmux new -s metrix` 的会话中 `cd ~/OpenMythos`,启动 Claude Code(`claude`)。在别的目录或分支上启动的,退出后按此重启。
- 启动后 Executor 核对并追加到 `env.txt`(第 3.0 节):`pwd` 与 `git rev-parse --show-toplevel` 相同,`git branch --show-current` 为 `metrix-e1-v1b-protocol-v1`,`ls .claude/agents/` 列出两个文件,两个 agent 的 tools 行与仓库文件 frontmatter 相同。每次调用审查 subagent 前仍按 metrix/CLAUDE.md 第 5 节第 6 条比对,调用文字第一句用固定句。
- 每次命令调用都以 `source ~/metrix-vars.sh && cd "$REPO" && ` 开头(不依赖上一条命令的 shell 状态)。
- 长命令按 v1 手册第 1 节的做法在 tmux 的单独窗口中运行:每条一个窗口名、一个脚本 `$WORK/command_output/<窗口名>.sh`(第一行 `set -o pipefail; source ~/metrix-vars.sh && cd "$REPO" || exit 1`)、一个结束标记 `<窗口名>.end`(`echo exit=$? >> …`);`.end` 出现且退出码为本手册写明的预期值(R5,第 5.6 节)、本手册写明的核对通过,才发送下一条。每条长命令只发送一次;是否重发由 Owner 决定(第 5 节总则)。本手册的长命令:`s3_2a`、`s3_2`、`s3_4_data`、`s3_4_config`、`s3_4_model`、`gpu_trial`、`formal`、`test_generate`、`test_evaluate`。

## 2. 需要下载的输入及其哈希

v1b 的输入与 v1 相同(协议第 0 节沿用 v1;`data.py`、`models.py` 从 v1 复制,冻结值读自冻结文件)。前 9 项是冻结值,由代码核对:第 3.4 节的 `metrix_e1v1b.data fetch` 下载后逐个核对,GPU 试跑的数据生成(第 T 步)、第 1 步的生成与第 2 步起每一步开始时的 ST12 再核对;不一致即 ST12 BLOCKED(试跑中为 ST20)。MMLU 的 TEST parquet 在第 10 步之前只求整个文件的 sha256、读文件尾的行数(协议第 0 节)。

| 内容 | 位置 | SHA-256 | 核对 |
|---|---|---|---|
| Qwen/Qwen3-1.7B @ `70d244cc86ccca08cf5af4e1e306ecf908b1ad5e` `tokenizer.json` | `<inputs>/qwen_tokenizer/` | `aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4` | 代码(冻结值) |
| 同上 `tokenizer_config.json` | 同上 | `d5d09f07b48c3086c508b30d1c9114bd1189145b74e982a265350c923acd8101` | 代码 |
| 同上 `vocab.json` | 同上 | `ca10d7e9fb3ed18575dd1e277a2579c16d108e32f27439684afa0e10b1440910` | 代码 |
| 同上 `merges.txt` | 同上 | `8831e4f1a044471340f7c0a83d7bd71306a5b867e95fd870f74d0c5308a904d5` | 代码 |
| parcae 分词器 `SandyResearch/parcae-tokenizer@6247b5d0592876b73660f34c2dd16c9db9e9045c` `tokenizer.json` | `<inputs>/parcae_tokenizer/` | `e0021e26057088d68047dbe6e77e2ba1c9fe9ae45bae3df9d67d48c82405ea77` | 代码 |
| 锚文本 `SandyResearch/fineweb-edu-shuffled@4d1138c0e4d51d98813997ce3560e05a32bf91de` `data/sample-100BT/train/shard_00000.parquet` | `<inputs>/anchor_source/…` | `6a3450ea745ee6b6830c09819c0f2c72682eba443022de595bcb50ceb3092c22` | 代码 |
| MMLU `cais/mmlu` @ `c30699e8356da336a370243923dbaf21066bb9fe` `all/validation-00000-of-00001.parquet`(D2 DEV) | `<inputs>/d2_source/all/` | `66cdf0b090ccb657d18d13cd81e31fdc55c3467da9642ffb178653268a97c8ef` | 代码 |
| MMLU 同上 `all/test-00000-of-00001.parquet`(D2 TEST;第 10 步之前只求整文件哈希、读文件尾行数) | 同上 | `74a41822ce7d3def56e1682f958469c04642a5336a5ce912fa375fdb90fb25d7` | 代码 |
| D1 来源 `research/mini_mythos/stage1/results/r1/eval_sets.jsonl` | 仓库内(不下载) | `8816fe5a39d8b89e8c4203bf7d660e798faa471d2b72b5ce43c411cf5925a155` | 代码 |
| 模型 `config.json` | `<inputs>/qwen_model/` | `1ddb5b89ebc90dcb417a45c213d818577e65976454d29385c8f6140771d95197` | 不是冻结值;代码核对下载元数据中的 revision(`models.check_model_dir`);值取自 v1 手册第 2 节 |
| 模型 `model-00001-of-00002.safetensors` | 同上 | `169ad53ec313c3a34b06c0809216e4fc072cce444a5d4ff2b59690d064130ed5` | 不是冻结值;代码核对下载元数据中的 revision;值取自 v1 手册第 2 节 |
| 模型 `model-00002-of-00002.safetensors` | 同上 | `912becff8d60672aa8628ef08c05898d9adf17c2ad4ae3caf99b065622fdeff9` | 同上 |

下载后与上表不同:停下报告 Owner,不运行。

## 3. 执行命令

`<work>`、`<inputs>` 都在仓库之外(`run_v1b.py` 拒绝仓库内的 `--work`)。**一次执行(从 `gpu-trial` 到终止前核对)只用这一个克隆、这一个 `<work>`**:GPU 试跑写在 `<work>/gpu_trial/`,正式运行写在 `<work>` 的其余位置。每条命令的完整输出用 `tee` 保存在 `<work>/command_output/` 下(文件名带开始时间;`env.txt`、`fetch.txt` 只追加),在第 5.5 节的时机提交。

### 3.0 机器(Owner;第 1 节)

Owner 在新开的机器的终端中粘贴一次下面这一行(只含 ASCII 字符):它在 `~` 下载本分支上的 `metrix/e1-v1b/scripts/owner_setup_a100.sh`(仓库公开,下载不需要凭据;机器上没有 curl 时先用 apt-get 安装),打印它的 sha256,再以 `bash owner_setup_a100.sh` 作为文件运行。

```bash
cd ~ && { command -v curl >/dev/null 2>&1 || { apt-get update -y && apt-get install -y --no-install-recommends ca-certificates curl; }; } && curl -fsSL -o owner_setup_a100.sh https://raw.githubusercontent.com/leotree2020/OpenMythos/metrix-e1-v1b-protocol-v1/metrix/e1-v1b/scripts/owner_setup_a100.sh && sha256sum owner_setup_a100.sh && bash owner_setup_a100.sh
```

不要把脚本的全文粘贴进终端:交互式 bash 经 readline 读入粘贴的文字,在非 UTF-8 的 locale(镜像常不设 `LANG`)且终端不用 bracketed paste 时,会把中文的字节当作编辑键,实际执行的内容可能与文件不同,是否受损取决于具体字节(`reports/impl/setup_dryrun.txt`:D6e 第 1 轮的脚本全文在 `LANG=C`、不用 bracketed paste 时,bash 定义的函数与文件不同;D6d 本版全文在同样条件下未受损;code-reviewer 工作提交 2 第 1 轮 MAJOR 1)。同样的理由,交给 Owner 粘贴的命令(这一行、脚本末尾打印的四组命令、下面的变量文件一块)都只含 ASCII 字符。脚本依次:安装 tmux、git、curl(已有的不装);打印 `nvidia-smi` 与 `df -h /`;**CUDA Version < 13.0 或根分区可用空间 < 300 GB 时以非 0 退出并用中文说明**(此时停止、退租、报告 Owner);非浅克隆仓库到 `~/OpenMythos` 并检出 `metrix-e1-v1b-protocol-v1`;把 `~/.local/bin` 写入 `~/.bashrc` 的 PATH;安装 Claude Code。脚本不包含也不要求任何 token、邮箱或密钥;结束时打印四组命令(git 身份与凭据缓存;单独一行的 `git push --dry-run`,在其提示处输入凭据;进入 tmux;在 tmux 中启动 Claude Code),Owner 分四次粘贴或输入(第 3.1 节)。脚本以 0 退出、最后一行为 `owner_setup_a100.sh: 完成` 才继续。

然后 Owner(或 Executor,在 Claude Code 启动之后)写变量文件并记录环境:

```bash
tmux new -s metrix
mkdir -p /root/metrix-run
cat > ~/metrix-vars.sh <<'EOF'
export WORK=/root/metrix-run/work INPUTS=/root/metrix-run/inputs VENV=/root/metrix-run/venv
export REPO=/root/OpenMythos
export E="$WORK/command_output/env.txt"
EOF
source ~/metrix-vars.sh
mkdir -p "$WORK/command_output"
{ date -u; hostname; nvidia-smi; nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv; ldd --version | head -1; python3.13 --version; df -h / "$WORK"; free -g; tmux -V; } 2>&1 | tee -a "$E"
{ date -u; sha256sum ~/owner_setup_a100.sh "$REPO/metrix/e1-v1b/scripts/owner_setup_a100.sh"; } 2>&1 | tee -a "$E"
```

核对:CUDA Version >= 13.0、NVIDIA A100 80GB(PCIe 或 SXM4)、glibc >= 2.28、根分区可用 >= 300 GB、内存 >= 64 GB;下载的脚本与克隆中的脚本 sha256 相同。上面的代码块只含 ASCII 字符(第 3.0 节开头的理由),Owner 可以整块粘贴。

`~` 不是 `/root` 时,把 `REPO` 与三个目录改为该用户主目录下的相应路径(路径不含空格),其余不变。

### 3.1 仓库与身份(Owner 输入凭据;Executor 核对)

`owner_setup_a100.sh` 末尾打印的四组命令(原文见脚本;只含 ASCII 字符,分组粘贴,`git push --dry-run` 一行单独粘贴),由 Owner 输入:git 的 `user.name`、`user.email`(本仓库范围)与推送凭据(GitHub 的 personal access token 只在 `git push` 的提示处输入,不写在命令行上)。之后 Executor 核对:

```bash
cd "$REPO"
{ date -u; git rev-parse HEAD; git branch --show-current; git config user.name; git config user.email; git push --dry-run origin metrix-e1-v1b-protocol-v1; } 2>&1 | tee -a "$E"
#     没有 PENDING 的解释(开头第 2 项):interpretations.py 不导入任何模块,用系统的 python3 即可;输出必须是 "pending: None"
{ date -u; PYTHONPATH=metrix/e1-v1b/src python3 -c "from metrix_e1v1b import interpretations as I; print('pending:', I.pending_problem())"; } 2>&1 | tee -a "$E"
```

`git push --dry-run` 失败(凭据或权限)、或 `pending:` 后面不是 `None`:停下报告 Owner。

### 3.2 Python 与依赖(只用 requirements.lock;pip 固定为 26.3)

两条长命令,依次发送。与 v1 手册第 3.2 节相同,只把锁定文件的路径改为 `metrix/e1-v1b/requirements.lock`(从 v1 原样复制,`SUBMISSION_NOTE.md`)。

```bash
# 3.2a 长命令 s3_2a:主机没有 CPython 3.13.18,或有而不能建 venv(缺 ensurepip)时,用 uv 0.13.10 安装这个精确版本
#      (v1 手册第 3.2 节的 3.2a,原样沿用)。UV_* 变量只记名字,不记值(env.txt 会提交)
if [ "$(python3.13 --version 2>&1)" = "Python 3.13.18" ] && python3.13 -c 'import ensurepip, venv' 2>/dev/null; then
  echo "export PY313=$(command -v python3.13)" >> ~/metrix-vars.sh
else
  python3 -m venv ~/uv-tool && ~/uv-tool/bin/python -m pip install uv==0.13.10 \
  && { ~/uv-tool/bin/uv --version; env | grep '^UV_' | sed 's/=.*/=<set>/'; ~/uv-tool/bin/uv python list 3.13.18 --only-downloads --show-urls; ~/uv-tool/bin/uv python install 3.13.18; } 2>&1 | tee -a "$E" \
  && echo "export PY313=$(~/uv-tool/bin/uv python find --managed-python 3.13.18)" >> ~/metrix-vars.sh
fi
source ~/metrix-vars.sh
{ date -u; echo "PY313=$PY313"; "$PY313" -c 'import platform, sys; print(platform.python_implementation(), platform.python_version()); print(sys.version)'; } 2>&1 | tee -a "$E"
#      核对:.end 为 exit=0,且 env.txt 中最后一个 “PY313=” 行的下一行是 “CPython 3.13.18”。否则停下报告 Owner,不发送 s3_2。
#      主机缺少 venv 模块(python3 -m venv 失败;Ubuntu 上需 python3-venv)同样停下报告

# 3.2 续 长命令 s3_2(s3_2a 的核对通过之后发送)
"$PY313" -m venv "$VENV" 2>&1 | tee -a "$E"
echo 'export PY="$VENV/bin/python"' >> ~/metrix-vars.sh && source ~/metrix-vars.sh
mkdir -p "$VENV.tmp" && { date -u; $PY -m pip install --no-cache-dir pip==26.3 && TMPDIR="$VENV.tmp" $PY -m pip install --no-cache-dir --require-hashes --no-deps -r metrix/e1-v1b/requirements.lock && $PY -m pip check; } 2>&1 | tee -a "$E"
#     核对:.end 为 exit=0,env.txt 的最后一行是 "No broken requirements found."
```

### 3.3 设备与库(只读;前台)

```bash
{ date -u; $PY -c "import torch, socket; print(torch.__version__, torch.version.cuda, torch.cuda.is_available(), torch.cuda.get_device_name(0), torch.cuda.get_device_properties(0).total_memory, socket.gethostname())"; } 2>&1 | tee -a "$E"
```

### 3.4 下载:三条长命令,依次发送

```bash
# 长命令 s3_4_data(分词器、parcae 分词器、锚文本 parquet、MMLU 的两个 parquet;逐个核对冻结哈希)
{ date -u; PYTHONPATH=metrix/e1-v1b/src $PY -m metrix_e1v1b.data fetch --inputs "$INPUTS"; } 2>&1 | tee -a "$WORK/command_output/fetch.txt"
# 长命令 s3_4_config(模型的 config.json,不是权重)
{ date -u; PYTHONPATH=metrix/e1-v1b/src $PY -m metrix_e1v1b.models fetch-config --inputs "$INPUTS"; } 2>&1 | tee -a "$WORK/command_output/fetch.txt"
# 长命令 s3_4_model(权重;先做 ST8 设备检查,不是 A100 即拒绝)
{ date -u; PYTHONPATH=metrix/e1-v1b/src $PY -m metrix_e1v1b.models fetch-model --inputs "$INPUTS"; } 2>&1 | tee -a "$WORK/command_output/fetch.txt"
```

每条的预期:`.end` 为 `exit=0`,最后一行 `RESULT: PASS`。

### 3.5 批准 `gpu_rental` 已入库(第 4 节;只读核对)

```bash
PYTHONPATH=metrix/e1-v1b/src $PY -m metrix_e1v1b.approvals check --event gpu_rental 2>&1 | tee -a "$E"
#     预期:一行 "approval of gpu_rental: metrix/e1-v1b/approvals/<序号>_gpu_rental.md (conditions hold: <n>)",RESULT: PASS
```

### 3.6 段 T:GPU 试跑(第 10 节第 T 步;不属于正式运行)。长命令 `gpu_trial`

```bash
$PY metrix/e1-v1b/run_v1b.py gpu-trial --inputs "$INPUTS" --work "$WORK" 2>&1 | tee "$WORK/command_output/gpu_trial_$(date -u +%Y%m%dT%H%M%SZ).txt"
```

`gpu-trial` 依次(`pipeline.run_gpu_trial_command`、`run_gpu_trial`):代码已提交;HEAD 中没有第 1 步记录(试跑在第 1 步之前);已推送的 `gpu_rental` 批准(没有即拒绝),已推送的 `plan_change` 批准即拒绝;ST8;**同一台机器只试跑一次**(`trial_target`:仓库中已有一份试跑记录的设备全名与主机名都等于本机时拒绝,不论那次的结论;第一次写 `gpu_trial/`,换机器后的第 n 次重做写 `gpu_trial/redo_<nn>/`,须有 n 份已推送的 `gpu_trial_redo` 批准,第 4 节);`<work>/gpu_trial/` 已有试跑时拒绝。然后:按第 2 节规则把非 TEST 文件生成到 `<work>/gpu_trial/data/` 并核对参考哈希;种子 909,`trial_F-seed909`(3e-5)、`trial_L-lr0.0001-seed909`、`trial_L-lr0.0003-seed909`、`trial_A-seed909`(1e-4,λ 1)各 12 步,第 3、6、9、12 步之后各一次学习量检查,第 6 步的检查之后强制保存 checkpoint(含 `state_sha256`)并做一次完整 DEV 评测;重载 F 的试跑 checkpoint 并核对 `state_sha256`;对它在 DEV 文件上运行 TEST 评测的代码路径(不写 TEST 标记,不经 TEST 闸门);每一部分记录 `max_memory_allocated`、`max_memory_reserved` 与秒数。试跑有自己的 GPU 时钟 `<work>/gpu_trial/gpu_clock.json`,不计入 H;每个 arm 开始之前按已完成 arm 的平均秒数预判是否会超过 0.5 小时。

判定(ST20):任一部分 `max_memory_reserved` > 0.80 × 总显存、任何异常或非有限值、重载后 `state_sha256` 不同、试跑数据的哈希不等于参考哈希、或试跑的 GPU 时间将超过 0.5 小时。不论结论,`gpu_trial/trial_record.json` 与 `gpu_trial/gpu_clock.json` 都提交并推送(证据,不进 `results/`,不作任何结论的证据)。

- 预期:`.end` 为 `exit=0`,倒数第二行 `gpu-trial: PASS`,最后一行 `RESULT: PASS` → 不需要等待 Owner,Executor 发送第 3.7 节的 `formal`(协议第 10 节在 T 与第 1 步之间没有停点;Executor 在下一次给 Owner 的报告中列出试跑的每部分显存与秒数、设备全名、主机名与试跑 GPU 秒数)。
- `gpu-trial: BLOCKED`、`RESULT: FAIL`(`exit=1`):**停点 T**(第 8 节)。不开始正式运行;**不得在同一台机器上重做试跑**(代码拒绝)。报告 Owner:试跑记录的 `decision.problems`、各部分显存与秒数。

### 3.7 段 1–7:第 1–9 步。长命令 `formal`

```bash
$PY metrix/e1-v1b/run_v1b.py formal --inputs "$INPUTS" --work "$WORK" 2>&1 | tee "$WORK/command_output/formal_$(date -u +%Y%m%dT%H%M%SZ).txt"
```

`formal` 依次执行(`pipeline.run_formal`、`segments_1_to_7`):代码已提交;连续性检查(HEAD 中已有第 1 步记录即拒绝:formal 只跑一次);已推送的 `gpu_rental` 批准,已推送的 `plan_change` 即拒绝;设备检查(ST8)→

| 段 | 步 | 内容(停止条件) | 段末提交并推送 |
|---|---|---|---|
| 1 | 1–5 | 第 1 步:设备全名与主机名等于最近一次通过的试跑记录(不同即不执行本步,BLOCKED,见第 5.4 节),设备全名的首次记录(ST9);数据与参考哈希(ST12);L1–L8 的 DEV 部分(ST1)。第 2 步:预检(第 5.2 节;ST11 界限 10.5 小时;显存判定)。第 3 步:N 的 DEV 评测(ST2)。第 4 步:Gate D(ST14)。第 5 步:MARGIN_RECORD | 第 1–5 步的记录与 `results/gpu_clock.json`、`results/device_ledger.json` 的副本 |
| 2 | 6–7 | F@d0 种子 101(330 步;ST3 → 停,不跑其余训练),F@d0 202、303,S、Y 各三个种子;G0.8 复评与 Gate 0(ST4、ST5、ST19) | run 记录(每次训练之后各提交一次)、Gate 0 记录、两份副本 |
| 3 | 7a | L 的配置选择:1e-4、3e-4 各训练一次(种子 404,到 a_q ≥ 0.80 或 S_max = 240);两者都 REACHED 时选较大者,都不是时 L 为 EXCLUDED(不停止) | `results/l_selection_record.json`(含两次训练的检查序列)、两份副本 |
| 4 | 8 | 主实验 F,种子 101、202、303(两段式检查,s_0.70 与 s_0.80 处保存并做完整 DEV 评测);某种子在 0.80 为 NOT_REACHED → 方法内提前结束,其后的种子 NOT_RUN | run 记录、两份副本。之后:F 在 0.80 不可比较 → **ST21** |
| 5 | 8 | 主实验 A(同上;ST21 时不运行) | 同上 |
| 6 | 8 | 主实验 L(L 为 EXCLUDED 时跳过;ST21 时不运行)。之后:A 与 L 在 0.80 都不可比较(含 L 为 EXCLUDED)→ **ST22** | 同上 |
| 7 | 9 | 全部 iso 点、DEV 上第 9.3 节的全部比较、G-D5、D2c、与 v1 记录相等与否的只报告项;选择冻结记录(含 TEST 清单)。ST21、ST22 触发时也执行本步,TEST 清单为空 | `results/selection_freeze_record.json`、两份副本 |

最后写第 1–9 步的实验记录并提交推送。每一步开始时核对 ST12 与提交前提;每次训练的记录在该次训练结束时提交并推送;每段结束时把该段的全部记录(含每次检查的 q 与 a_q)与 `<work>/gpu_clock.json`、`<work>/device_ledger.json` 的逐字节副本提交并推送,**然后立即进入下一段**:程序在各段之间不等待任何输入(协议第 10 节 b 款);Review Gate 在各段之间查看已推送的记录只是第二道核对,不构成门槛。方法内提前结束、ST21、ST22 只读学习量检查的 a_q(DEV),由程序判定。

预期的输出与退出码(R5):

| 结束方式 | 倒数第二行 | 最后一行 / `.end` | 下一步 |
|---|---|---|---|
| 第 1–9 步完成(含方法内提前结束、L 为 EXCLUDED) | `formal completed (segments 1-7): NOT_TESTED` | `RESULT: PASS` / `exit=0` | 第 5.5 节的证据提交,然后**停点 B**(第 8 节) |
| ST21 或 ST22(第 9 步已执行,TEST 清单为空) | `formal stopped: NOT_REACHED` | `RESULT: FAIL` / `exit=1`(预期值) | 第 5.5 节的证据提交;第 3.12 节的自检(预期 `PASS_EARLY_STOP`);第 6 节的终止前核对;**停点 E** |
| 其它带停止码的停止(ST1、ST2、ST3、ST4、ST5、ST6、ST7、ST9、ST11、ST12、ST14、ST18、ST19) | `formal stopped: <状态>` | `RESULT: FAIL` / `exit=1` | **停点 A**(第 5 节,R1) |
| 不带停止码的停止(预检显存、提交或推送失败、拒绝;第 1 步开始之前的机器核对见第 5.4 节“(无停止码) 第 1 步”一行)或崩溃(回溯) | `formal stopped: …` 或回溯 | `exit` 非 0 | **停点 A**(R2;第 1 步之前的停止按 R4) |

`formal` 运行期间不在本克隆中做任何 git 操作(每次自动提交都要求暂存区为空、HEAD 等于远端最新提交;手工提交与它交错会使 `formal` 以 BLOCKED 停下)。

### 3.8 停点 B:Owner 对 TEST 的决定

`formal` 以 `RESULT: PASS` 结束之后停下(协议第 10 节第 9 步;第 16 节),报告 Owner(第 8 节停点 B 的报告内容),等待 Owner 的决定:

- 批准 TEST 生成与评测:`test_generation`、`test_evaluation` 各写一份批准(第 4 节),入库并推送之后执行第 3.9–3.11 节。
- **不批准 TEST**:Executor 把 Owner 的决定写成 `approvals/<序号>_test_declined.md`(格式同其它批准,事件 `test_declined`,条件「无」;解释 V1B-I7),只 `git add` 这一个文件,作为证据提交推送;运行在第 9 步结束;不运行第 3.9–3.11 节;直接做第 3.12 节的自检(预期 `PASS_EARLY_STOP`,第 14 节情形 b)与第 6 节的终止前核对。

ST21、ST22 之后没有停点 B:`test-generate` 与 `test-evaluate` 都拒绝(选择冻结记录写明 ST21 / ST22 与空的 TEST 清单;Review Gate 对 D2-1 的核对:按协议原文执行,TEST 不生成),不需要 Owner 对 TEST 作决定。

### 3.9 第 10 步:TEST 生成(`test_generation` 的批准已入库且条件成立之后)

```bash
git pull --ff-only
PYTHONPATH=metrix/e1-v1b/src $PY -m metrix_e1v1b.approvals check --event test_generation 2>&1 | tee -a "$E"
# 长命令 test_generate
$PY metrix/e1-v1b/run_v1b.py test-generate --inputs "$INPUTS" --work "$WORK" 2>&1 | tee "$WORK/command_output/test_generate_$(date -u +%Y%m%dT%H%M%SZ).txt"
```

与 v1 手册第 3.7 节相同:`test-generate` 核对 `<work>` 是 formal 的那一个(有 `device_ledger.json`),再以子进程运行 `python -m metrix_e1v1b.test_data`:代码已提交、检出与推送前提、没有 ST10 记录(TEST 只生成一次)、授权(已推送的 Gate 0 PASS、Gate D PASS、选择冻结记录;**选择冻结记录写明 ST21 / ST22 或 TEST 清单为空时拒绝**;已推送的 `test_generation` 批准且条件成立;**没有 PENDING 的解释**)、ST12;然后把 TEST 文件写到 `<work>/test/`(仓库外),运行 L3a–L5、L6、L8 的 TEST 部分(只输出计数),写入并推送 `results/st10_record.json`。预期:`exit=0`,`RESULT: PASS`。

### 3.10 data-auditor 的 L6、L8 TEST 计数(ST10;沿用 v1 手册第 3.8 节与 v1 解释 V1-I24)

1. 调用前按 metrix/CLAUDE.md 第 5 节第 6 条比对 frontmatter;调用文字第一句为固定句,并写明:执行协议第 10 节第 10 步的 L6、L8 TEST 部分,只输出计数;C1 裁决的防范对象原文;V1-I5 的定义原文;不得用任何会显示 TEST 文件内容的方式打开 TEST 文件,脚本只打印计数、哈希与行数。
2. data-auditor 用自写脚本,以 `<work>/data/anchor_text.jsonl`、`<work>/data/facts.jsonl` 与 `<work>/test/general_test.jsonl`、`<work>/test/d2_test.jsonl` 计数;脚本放在 `metrix/e1-v1b/audit/`,完整 stdout 放在 `metrix/e1-v1b/audit/stdout/`,并写出 `metrix/e1-v1b/audit/st10_test_counts.json`:

```json
{"kind": "st10_auditor_counts", "frozen_commit": "cad9de8e594c400083cabffcd99830c94b81f486",
 "general_test_sha256": "<它计数的 general_test.jsonl 的 SHA-256>", "d2_test_sha256": "<它计数的 d2_test.jsonl 的 SHA-256>",
 "L6": {"D1": <整数>, "D2": <整数>}, "L8": {"D1": <整数>, "D2": <整数>}}
```

3. 提交之前,Executor 逐行查看 audit 的完整 stdout、data-auditor 的原文与转录,确认不含 TEST 题目、答案或文本;有疑问不提交,报告 Owner。然后只 `git add` 计数文件、audit 脚本与完整 stdout(提交前 `git diff --cached --stat` 只含 `metrix/e1-v1b/audit/` 下的路径)并推送;data-auditor 的原文、转录、调用文字与 frontmatter 核对存入 `metrix/e1-v1b/reviews/<该提交>/`,作为下一个证据提交推送。两者都在第 3.11 节之前完成。
4. 两份计数是否相同、是否在上限内,由 `test-evaluate` 在写标记之前判定(`testgate.st10_check`;不同或超限即 ST10,BLOCKED,TEST 不评测,写第 10–12 步的实验记录)。结构性拒绝(计数文件的 `kind` 或 `frozen_commit` 不对等)不带停止码,只留日志,报告 Owner(v1 手册第 3.8 节第 4 项)。
5. Executor 把 `test-generate` 输出中的计数与 data-auditor 的计数文件对照,写进给 Owner 的报告。

### 3.11 第 11–12 步:TEST 评测,只评一次(`test_evaluation` 的批准已入库且条件成立之后)

```bash
git pull --ff-only
PYTHONPATH=metrix/e1-v1b/src $PY -m metrix_e1v1b.approvals check --event test_evaluation 2>&1 | tee -a "$E"
# 长命令 test_evaluate
$PY metrix/e1-v1b/run_v1b.py test-evaluate --inputs "$INPUTS" --work "$WORK" 2>&1 | tee "$WORK/command_output/test_evaluate_$(date -u +%Y%m%dT%H%M%SZ).txt"
```

`test-evaluate` 保留 v1 的全部防线(v1 手册第 3.9 节;Task Order 第一部分第 2i 项):代码已提交;连续性检查;TEST 尚未评过;授权(fetch;没有 PENDING 的解释;ST21 / ST22 或空的 TEST 清单即拒绝);ST12;ST8;读 TEST 文件;**TEST 的显存前置核对**(V1-I35:任一部分 TEST 最大一批 > 1.5 × DEV:不写标记,BLOCKED,不带停止码,不写实验记录);**在 CPU 上、GPU 时钟未打开时**加载 N 并计算 `state_sha256`;要评的模型集合(`testgate.test_models`:N;F@d0、S、Y 各三个种子的第 330 步 checkpoint;选择冻结记录 TEST 清单中的全部 s_t checkpoint `<run>@<s_t>`);这些 checkpoint 的文件都在 run 记录记下的路径、大小相同;**逐个读入、重算 `state_sha256`**,必须等于已推送的 run 记录(任一不符:不写标记,BLOCKED,TEST 不算已开始);ST7 按整个 TEST 评测事前判断;在 GPU 上加载 N,其 `state_sha256` 须等于 CPU 上的值;`begin`(fetch;`test_evaluation` 批准;ST10;写入并推送标记 `results/test_evaluation_marker.json`);每个模型评测一次;第 11 步的计算(T1–T3 以 F@d0 为 F、第 6.5 节的匹配、第 9.3–9.4 节的全部比较、TEST 上的 D2c、第 9.7 节的最终状态);`finish`(提交并推送 `results/test_evaluation_result.json` 与 `results/test_details/`);最后提交第 10–12 步的实验记录。

**CPU 上的 checkpoint 核对的预计时长**(不计入 GPU 时间,计入租用时间;未实测):每个完整 checkpoint 约 25–30 秒,L 的 checkpoint 约 40–45 秒(v1 手册第 3.9 节的估计);TEST 清单最多 18 个 s_t checkpoint(其中 L 最多 6 个),另有 F@d0、S、Y 各 3 个:最多 27 个,约 12–15 分钟。另加在 CPU 上加载 N 一次。

**TEST 标记提交到结果提交之间任何人不得推送本分支**(v1 解释 IB-24,沿用)。期间不提交命令输出或其它文件,不在本克隆中做任何 git 操作,不启动或重启 Claude Code。标记一旦存在,TEST 就视为已评:无论结果如何,不得重跑 test-evaluate。

预期:`exit=0`,倒数第二行 `test-evaluate completed: <状态>`,`<状态>` 是第 9.7 节的最终状态;`RESULT` 只表示命令是否完成且未停止,不表示 Gate 的结论。最终状态为 PASS 时,结果报告须写明「PASS 表示实验得到了有效的比较结果，不表示任何方法更优」(v1 阶段 B 裁决第 1 项,沿用)。

### 3.12 第 12–13 步:终止前自检(全部记录推送之后)

```bash
$PY metrix/e1-v1b/run_v1b.py termination-check 2>&1 | tee "$WORK/command_output/termination_check_$(date -u +%Y%m%dT%H%M%SZ).txt"
```

`termination-check` 是 Executor 的自检(`termination.check`):`TARGET_SPACE.json: reported_values` 的每个文件与字段都在仓库中(`audit/termination_check.*` 由 data-auditor 写,自检中列为 pending);工作区干净且 HEAD 等于远端最新提交;TEST details 的每道 D2 题都有正确选项的序号。倒数第二行 `termination-check result: <结论>`:

- 第 1–12 步全部执行且没有方法内提前结束:`PASS` 或 `FAIL`;
- 协议第 14 节的三种情形:`PASS_EARLY_STOP` 或 `FAIL`,并逐条列出 `NOT_PRODUCED`(未执行的步骤及原因)与 `NOT_RUN`(未运行的主实验种子:方法、种子、该种子在 t = 0.80 的原因)。三种情形:(a) 带停止码的停止使运行在第 12 步之前结束(含 ST21、ST22;R1);(b) 已推送 `test_declined` 的决定且没有任何 TEST 记录;(c) 方法内提前结束(有种子为 NOT_REACHED 或 NOT_RUN)。L 为 EXCLUDED 本身不使结论成为 PASS_EARLY_STOP;
- 不带停止码的结束(崩溃、拒绝、提交或推送失败):`FAIL`(R2)。

`RESULT: PASS` 表示结论为 `PASS` 或 `PASS_EARLY_STOP`。然后按第 6 节由 data-auditor 做协议第 14 节的终止前核对。

## 4. 批准的写法(协议第 16 节;ST16)

每一次 Owner 批准或决定由 Executor 写成 `metrix/e1-v1b/approvals/<序号>_<事件>.md`(格式见 `approvals/TEMPLATE.md`,从 v1 原样复制:标题、序号、事件、收到时间 UTC 与 JST(收到消息后本会话第一条 `date` 命令的输出)、“条件”一行、两条 `=====` 之间的原文),只 `git add` 这一个文件,作为证据提交提交并推送,**之后**才执行被批准的动作。代码在动作之前调用 `approvals.require`:文件必须在远端分支最新提交中(检查时 fetch),HEAD 与工作区中是同一 blob,格式正确,条件成立;否则拒绝(BLOCKED)。核对命令:`PYTHONPATH=metrix/e1-v1b/src $PY -m metrix_e1v1b.approvals check --event <事件>`。序号接着已有的最大序号(实现阶段:`01_implementation_task_order.md`)。

| 事件 | 何时必须已入库 | 由谁核对 |
|---|---|---|
| `gpu_rental` | `gpu-trial` 与 `formal` 开始之前(租卡与 H = 12 小时;协议第 12、16 节) | `run_v1b.py gpu-trial`、`formal`(`pipeline.formal_approvals`) |
| `gpu_trial_redo` | 换机器之后重做 GPU 试跑之前;第 n 次重做须有 n 份已推送的批准(每次批准对应一次重做;协议第 10 节第 T 步) | `pipeline.trial_target`(`approvals.require_count`) |
| `test_generation` | `test-generate` 之前 | `testgate.authorize` |
| `test_evaluation` | `test-evaluate` 之前 | `testgate.begin_test_evaluation` |
| `test_declined` | Owner 不批准 TEST 时,做终止前核对之前(协议第 14 节情形 b;解释 V1B-I7) | `termination.check`(情形 b) |
| `plan_change` | 本代码不运行改动后的方案:已推送的 `plan_change` 使 `gpu-trial` 与 `formal` 拒绝运行(协议第 12 节:改方案须开新的协议版本) | `pipeline.formal_approvals` |

**有条件的批准事先入库**(沿用 v1 手册第 4 节):TEST 生成与 TEST 评测的批准可以在 `formal` 开始之前,或 `formal` 结束之后,以有条件的形式入库。**`formal` 运行期间不在本克隆中做任何 git 操作。** 条件写在原文之前的 `approval-conditions` 代码块中(JSON 列表),每个条件是 `file_pushed` 或 `json_equals`(v1 解释 V1-I2,沿用),判定时读远端分支最新提交中的文件。推荐的条件:

- `test_generation`:

````
```approval-conditions
[{"kind": "json_equals", "path": "metrix/e1-v1b/results/gate0_record.json", "field": "gate0.gate0_status", "value": "PASS"},
 {"kind": "json_equals", "path": "metrix/e1-v1b/results/gate_d_record.json", "field": "gate_d.gate_d_status", "value": "PASS"},
 {"kind": "json_equals", "path": "metrix/e1-v1b/results/selection_freeze_record.json", "field": "mode", "value": "formal"}]
```
````

  “条件”一行写 Owner 的原话与对应。ST21 / ST22 时即使条件成立,`testgate.authorize` 也拒绝(选择冻结记录写明停止码,TEST 清单为空)。

- `test_evaluation`:

````
```approval-conditions
[{"kind": "file_pushed", "path": "metrix/e1-v1b/results/st10_record.json"},
 {"kind": "file_pushed", "path": "metrix/e1-v1b/audit/st10_test_counts.json"}]
```
````

  计数是否在上限内、两份是否相同,**不写成条件**,由 `testgate.st10_check` 在写标记之前判定(v1 手册第 4 节的理由)。

  Owner 的条件不能写成这两种条件时,停下报告,不执行。

**Owner 选择逐次人工批准时**:第 9 步结束后(停点 B)Executor 报告,Owner 回复批准 TEST 生成,Executor 写 `<序号>_test_generation.md`(“条件:无”),提交并推送,再执行第 3.9 节;第 3.10 节完成后报告 ST10 记录与 data-auditor 计数文件的提交号,收到批准后写 `<序号>_test_evaluation.md`,提交并推送,再执行第 3.11 节。两种做法都不允许在批准入库之前运行被批准的命令(ST16)。等待期间机器继续运行并计费。

## 5. 停止、崩溃与提前结束

**总则**(沿用 v1 手册第 5 节):「任何命令以回溯或非 0 退出码结束，或出现本手册没有写到的情况：不重跑、不修补，保留输出，报告 Owner。」本手册写明了预期退出码的命令按预期值判断(R5)。“保留输出”指不删除、不改动 `<work>/command_output/` 中的文件。

### 5.1 段与提前停止的一般规则

- 每段结束时该段的记录与两份副本(`results/gpu_clock.json`、`results/device_ledger.json`)已提交并推送;每次训练的 run 记录在该次训练结束时已提交并推送。因此任何停止或崩溃之后,仓库中至少有最后一个完成的段与之后已完成训练的记录。
- 停止时 `run_v1b.py` 写出实验记录(`results/experiment_record_<steps1-9|steps10-12>_<开始时间>.json`,状态为停止条件规定的状态;停止写明所在的步骤与停止码),连同尚未提交的记录与两份副本一起提交并推送,最后一行 `RESULT: FAIL`。例外:`formal` 在第 1 步开始之前停止(代码未提交、连续性检查、批准缺失、ST8)时,实验记录只写在 `<work>/`,不写入仓库(R4)。
- 方法内提前结束(协议第 10 节 c 款)不是停止:运行继续到下一段;未运行的种子在 run 记录集合中没有记录,在选择冻结记录 `not_run` 中逐条写明(方法、种子、原因)。
- ST21 / ST22:仍执行第 9 步(段 7),选择冻结记录写明停止码,TEST 清单为空;然后以该停止码结束(最终状态 `NOT_REACHED`),TEST 不生成、不评测。
- 第 12 节的估算公式不因提前停止而调小。

### 5.2 预检(第 2 步;ST11 与显存)

第 2 步在 A100 上跑 F、L(候选学习率 1e-4)、A 各前 20 步并计时;计时一次 base 加载、N 的一次 DEV 评测、一个完整 checkpoint 的保存与重载(各含 `state_sha256`);在 F、L、A 各自第 20 步之后各做一次学习量检查并计时(t_chk 取三者的最大值),检查之后在训练循环内按 s_t 的代码路径做一次完整 DEV 评测(V1-I34,沿用);每种方法分别记录训练、检查、评测三个窗口的 `max_memory_allocated` 与 `max_memory_reserved`(解释 V1B-I12)。判定:

- 任一方法任一窗口的 `max_memory_reserved` > 0.80 × 设备总显存:在任何训练之前停止,预检记录连同停止提交,BLOCKED,不带停止码(R9)。
- 按协议第 12 节的公式(含 836·t_chk)估算 E;E > 0.875 × H = 10.5 小时即 ST11(停止,BLOCKED)。

预检的实测值写入 `results/preflight_record.json`(`preflight.estimate_hours`、`measured_seconds`、`t_chk`、`memory_check`),也用于 ST7 的事前判断(每次训练前按其最多 240 步、最多 76 次检查、最多 2 次 s_t 评测与保存)。三次检查与三次评测的时间计入 G。

### 5.3 显存与确定性(沿用 v1 手册第 5 节)

学习量检查与 s_t 评测之前释放训练留下的、评测不需要的显存(上一步的张量与梯度)并清空缓存,之后再清一次;检查与评测不改变参数、优化器状态与随机流(代码核对随机流,以及可训练参数与优化器状态张量的身份与原地版本号,不符即 IMPLEMENTATION_FAIL;R7);各批之间不保留上一批的 logits;D2 只对每个样本最后一个位置的 logits 做 log_softmax。

确定性模式下某个 CUDA 算子报错时:**立即停下,报告 Owner。不得关闭确定性,不得修改 `CUBLAS_WORKSPACE_CONFIG`、TF32、cuDNN 设置或环境变量,不得改代码、换算子、换库版本,不得重跑。**

### 5.4 停止条件表(协议第 13 节)

| 停止 | 何时出现 | 动作与操作 |
|---|---|---|
| ST1 | 第 1 步 L1–L8 的 DEV 部分超限 | 停;不训练;IMPLEMENTATION_FAIL。停点 A |
| ST2 | 第 3 步 N 不满足 G0.3 | 停;不训练;PIPELINE_NOT_QUALIFIED。停点 A |
| ST3 | 第 6 步 F@d0 种子 101 的 `Acc_CB` < 0.90 或 `Acq` < 0.70 | 停,不跑其余训练(F@d0 的 202、303,S、Y,L 选择与主实验)。停点 A |
| ST4 / ST5 / ST19 | 第 7 步 Gate 0 不满足 | Gate 0 记录照常提交;停;不运行第 7a 步、第 8 步与之后;TEST 不生成。停点 A |
| ST6 | 任一次训练、检查或评测出现非有限值 | IMPLEMENTATION_FAIL;停。停点 A |
| ST7 | 累计 GPU 时间超过 H = 12 小时,或下一步会超过 | 停并报告进度。GPU 时间记在 `<work>/gpu_clock.json`(跨进程累计;试跑的时钟另计) |
| ST8 | 设备或库版本不满足第 0 节 | BLOCKED;命令在第 1 步(或试跑)之前停下(R4)。检查第 1 节各项 |
| ST9 | 某次运行开始时设备全名与第 1 步的首次记录不同 | 整批作废,BLOCKED。重新开始须 Owner 指令:主机名与最近一次通过的试跑相同时从第 2 步、不同时先重做第 T 步(`gpu_trial_redo` 批准)再从第 1 步(协议第 13 节)。代码不续跑:已提交第 1 步记录之后 `formal` 拒绝运行,已提交记录的处理(v1 的做法是移到 `aborted/`)由 Review Gate 裁决、Owner 指令 |
| ST10 | TEST 部分超限、TEST 集合不足,或两份 L6 / L8 计数不同 | 停止;不评测 TEST;BLOCKED。停点 C |
| ST11 | 预检的 E > 10.5 小时 | 停止;BLOCKED。停点 A(R9) |
| ST12 | 数据、manifest、模板、候选、模型、分词器,或冻结文件(本版五个文件与 v1 协议文件)与冻结值不同 | 停止;BLOCKED;不得改动冻结文件来通过 |
| ST13 | 选择冻结记录提交并推送之前出现 TEST 文件 | IMPLEMENTATION_FAIL;本次作废 |
| ST14 | Gate D 不通过 | 停;不运行第 6 步起的任何训练;PIPELINE_NOT_QUALIFIED。停点 A |
| ST15 | MARGIN_RECORD 未推送即开始第 6 步起的训练 | 代码在训练之前拒绝(BLOCKED) |
| ST16 | 批准未入库即执行被批准的动作 | 代码在动作之前拒绝(BLOCKED) |
| ST17 | 终止前核对的结论不是 PASS,也不是 PASS_EARLY_STOP | 不得终止机器;第 6 节第 4 项 |
| ST18 | 保存 checkpoint 之前可用磁盘少于 2 × 6.88 GB | 停;BLOCKED;不删除任何文件。停点 A |
| ST20 | GPU 试跑的判定不通过(第 3.6 节) | 不开始正式运行;BLOCKED;不得在同一台机器上重做试跑。停点 T |
| ST21 | 段 4 结束时 F 在 0.80 不可比较 | 不运行段 5、段 6;写选择冻结记录;最终状态 NOT_REACHED;TEST 不生成、不评测。停点 E |
| ST22 | 段 5、段 6 结束后 A 与 L 在 0.80 都不可比较(含 L 为 EXCLUDED) | 写选择冻结记录;最终状态 NOT_REACHED;TEST 不生成、不评测。停点 E |
| (无停止码) | 第 1 步:本机的设备全名或主机名不是最近一次通过的试跑记录的 | 不执行第 1 步;BLOCKED。核对在第 1 步开始之前(`pipeline.step1` 先调用 `require_trial_machine`;解释 V1B-I18):仓库中不写入任何记录,实验记录只写在 `<work>/`(R4)。由 Owner 决定(停点 T):在本机重做试跑须 `gpu_trial_redo` 批准(第 4 节);重做通过之后在本机再次运行 `formal`(HEAD 中没有第 1 步记录,`formal` 不拒绝;协议第 10 节第 1 步“重做通过之后再执行本步”) |
| (无停止码) | 预检中任一方法任一窗口的 `max_memory_reserved` > 0.80 × 总显存(第 5.2 节) | 停止;不训练。停点 A(R9) |
| (无停止码) | `test-evaluate` 写标记之前:TEST 的最大一批 > 1.5 × DEV(V1-I35),或某个 checkpoint 缺失、大小不符、读不出或重算的 `state_sha256` 不等 | 停止;不写标记;BLOCKED;不写实验记录;TEST 不算已开始。停点 C |

**TEST 路径上的特殊情况**(沿用 v1 手册第 5 节):`test-generate` 写出 TEST 文件之后、写入 ST10 记录之前崩溃,或推送 ST10 记录被拒:TEST 视为已生成,禁止重跑,BLOCKED,报告 Owner。`test-evaluate` 在写出标记之后的任何失败:TEST 视为已评(R3)。推送被拒时代码不自动重做。

### 5.5 提交

- 由 `run_v1b.py` 自动提交并推送(`testgate.commit_paths`:只提交该步的路径,普通推送,不推送标签,核对远端分支):试跑记录与试跑时钟、`results/` 下每一步的记录、每次训练的记录、每段末的两份副本、ST10 记录、TEST 标记、TEST 结果与 `results/test_details/`、实验记录。
- 由 Executor 手工提交(证据提交,只 `git add` 明确路径,提交前 `git diff --cached --stat` 核对,不经 code-reviewer;R5):`<work>/command_output/` 中的命令输出与长命令的脚本、结束标记,复制到 `metrix/e1-v1b/results/command_output/`(`<名字>.sh.txt`、`<名字>.end.txt`);批准文件;data-auditor 的计数文件、audit 脚本与 stdout、审查记录。时机:`gpu-trial` 结束后一次(PASS 时在发送 `formal` 之前);`formal` 结束后一次;`test-generate` 与第 3.10 节之后、第 3.11 节之前一次;`test-evaluate` 结束后一次;终止前核对之后一次。**`formal` 运行期间与 TEST 标记提交到结果提交之间不提交。** 提交 TEST 相关的命令输出与 data-auditor 的 stdout 之前逐行查看,确认不含 TEST 题目、答案或文本。
- 不提交:模型权重、checkpoint(`<work>/checkpoints/`、`<work>/preflight/`、`<work>/gpu_trial/` 中的 checkpoint)、数据目录、`<work>/test/` 下的 TEST 文件、完整的 TEST 评测(`<work>/test_evaluations/`)。checkpoint 在 E1-V1B 结束之前不删(删除需 Owner 指令)。

### 5.6 v1 裁决 R1–R9 在 v1b 中的适用(逐条)

R1–R9 的原文在 `metrix/e1-v1/tasks/E1V1_FORMAL_RERUN_OWNER_MESSAGE.md` 第四部分(Review Gate,作用范围“E1-V1 直至结束”)。下面写明各条对 v1b 是否仍适用;适用的各条在 v1b 中按本手册执行(路径由 `metrix/e1-v1/` 改为 `metrix/e1-v1b/`)。本节是执行上的沿用,不改变协议;是否接受由 Review Gate 确认。

| 条 | 原文要点 | v1b | 在 v1b 中的做法 |
|---|---|---|---|
| R1 | 停止发生在某一步之中、该步记录没有写出时,这些项列为 NOT_PRODUCED,结论可以是 PASS_EARLY_STOP | 适用 | 协议第 14 节情形 (a)。终止前核对把停止所在步骤中未写出的项列为 NOT_PRODUCED(注明“停止所在步骤,未写记录”),未执行的段逐条列出;ST21、ST22 同属此情形 |
| R2 | 不带停止码的停止:结论保持 FAIL;(a) 已写出的记录、命令输出与回溯以明确路径提交并推送;(b) 用 find 列出 `<work>` 下除 checkpoints/、data/、test/、test_evaluations/ 之外全部文件的路径与大小,再列出这四个目录各自的文件数与总大小,报告 Owner;(c) 不删除任何文件;Review Gate 确认、Owner 明确同意之后才可终止机器 | 适用 | 同原文。v1b 的 `<work>` 另有 `gpu_trial/`(其下的 `data/`、`checkpoints/`)与 `preflight/`(预检 checkpoint):这三个目录同样只列文件数与总大小(与原文的四个目录同类的大文件目录;本手册的补充)。适用于:崩溃、第 1 步的机器核对、预检显存判定、`formal` 中的提交或推送失败、`gpu-trial` 中试跑记录写出之后的提交或推送失败 |
| R3 | 写出 TEST 标记之后的停止或崩溃:TEST 视为已评,不重跑;已写出的 `results/test_details/*.json` 原样以一个证据提交入库并推送,然后运行 termination-check,报告 Owner;不完整的 TEST 数值只作记录,不用于结论词 | 适用 | 路径为 `metrix/e1-v1b/results/test_details/*.json` |
| R4 | formal 在第 1 步开始之前停止:把 `<work>` 中的实验记录与命令输出报告 Owner,等待;是否重新开始由 Owner 决定 | 适用 | 同原文;另适用于 `gpu-trial` 在试跑开始之前的拒绝(代码未提交、批准缺失、已有第 1 步记录、同机已试跑、重做批准不足、ST8):不写任何记录,把命令输出报告 Owner |
| R5 | RUNBOOK 中写明了预期退出码的命令按预期值判断;只含输出的手工提交按证据提交处理,不经 code-reviewer | 适用 | 预期值见第 3.4–3.12 节(例如 ST21 / ST22 时 `formal` 的 `exit=1` 是预期值);第 5.5 节的手工提交 |
| R6 | 重跑的 GPU 时钟只计新 `<work>` 的 `gpu_clock.json`;作废运行的 2,270 GPU 秒不计入 ST7 与 ST11;最终报告分别写明两次运行的 GPU 秒数与合计 | 不适用 | 这是 v1 作废运行专用的裁决;v1b 没有作废的运行。v1b 中与之相关的是协议本身的规定:GPU 试跑的时钟 `<work>/gpu_trial/gpu_clock.json` 单独计,不计入 H(协议第 10 节第 T 步、第 12 节)。若 v1b 将来有作废的运行,其时钟如何计入须另行裁决 |
| R7 | 剂量点评测之前释放梯度属于阶段 D 裁决第 3b 项的范围,与协议第 6.3 节不冲突 | 适用 | v1b 的学习量检查与 s_t 评测沿用同一显存处理(协议 v1b 第 6.3 节;Task Order 第一部分第 2b 项;第 5.3 节) |
| R8 | 打分时的 use_cache 本次不改 | 适用(作为事实) | v1b 的打分代码从 v1 复制,未改 use_cache;本手册不改 |
| R9 | 第 2 步的训练中评测若自身显存不足而崩溃:按 R2;预检以 ST11 或显存判定停止:按停点 A 报告,并给出 `estimate_hours`、各项 measured 值,以及 F、L、A 的 `max_memory_allocated` 与 `max_memory_reserved` | 适用 | v1b 的预检另有学习量检查的窗口与 t_chk:报告另含 t_chk 的三个实测值与 F、L、A 检查窗口的两个显存值(第 5.2 节) |

## 6. 终止前核对与终止机器(协议第 10 节第 13 步、第 14 节;ST17)

1. 全部记录都已推送;`run_v1b.py termination-check` 的自检为 `RESULT: PASS`(结论 `PASS` 或 `PASS_EARLY_STOP`,第 3.12 节)。自检为 `FAIL` 时按 R2 处理(不带停止码的结束),或把自检列出的缺项报告 Owner。
2. Executor 调用 data-auditor(固定的第一句;防范对象原文),要求它在一个**新的克隆**中核对:`git clone --branch metrix-e1-v1b-protocol-v1 https://github.com/leotree2020/OpenMythos.git <新目录>`(只含已推送的分支,不访问 `<work>`),用自写脚本:(1) 确认 `TARGET_SPACE.json: reported_values` 的每个文件与字段都存在(提前结束时:已执行各步的项;未执行的项列为 `NOT_PRODUCED`,写明原因;未运行的主实验种子列为 `NOT_RUN`,写明方法、种子与该种子在 t = 0.80 的原因);(2) 从入库的逐单位值独立重算报告清单中的全部汇总值、CI、学习量检查的 a_q 与 s_t、iso 状态、匹配状态、结论词与最终状态,与记录逐项比对(浮点绝对差 ≤ 1e-12,分数按精确值,整数、字符串、布尔值精确相等);报告比对项数、不一致数与清单缺项数。
   - 正式核对的文件名(都匹配 reported_values 的 `metrix/e1-v1b/audit/termination_check.*`):脚本 `audit/termination_check.formal.py`;完整 stdout `audit/termination_check.formal.txt`;结论 `audit/termination_check.formal.md`;`audit/termination_check.formal.json`,内容至少为 `{"result": "PASS"、"PASS_EARLY_STOP" 或 "FAIL", "compared": <比对项数>, "mismatches": <不一致数>, "missing": <清单缺项数>, "clone_head": <克隆的 HEAD>}`;提前结束时另有 `"not_produced"` 与 `"not_run"` 的逐条列表。
   - 不用 `.log` 等会被根目录 `.gitignore` 忽略的扩展名。实现阶段的三次演练不在 `audit/` 下(`reports/impl/` 中),不与正式核对混淆。
3. 结论为 PASS 或 PASS_EARLY_STOP(`result` 为 `PASS` 或 `PASS_EARLY_STOP`,不一致数 0、缺项数 0):Executor 只 `git add` `audit/termination_check.formal.*` 与审查记录(提交前 `git check-ignore -v` 对这些路径应无输出),提交并推送(证据提交),报告 Owner。
4. **只有在第 3 项的提交推送之后,并且 Owner 明确同意之后,才可以终止(Terminate)机器。** 结论不是 PASS 或 PASS_EARLY_STOP:ST17,不得终止机器;把缺失的数值从 `<work>` 写入入库的结果文件(由 Review Gate 决定做法),重新核对。R2 的情形:Review Gate 确认、Owner 明确同意之后才可终止机器。

## 7. 分段、预期 GPU 时间与费用

依据协议第 12 节(`reports/authoring/compute_estimate_v1b.py` 与 `compute_estimate_v1b.txt`;v1 重跑的实测常数);正式数值以第 2 步的预检为准(`results/preflight_record.json` 的 `preflight.estimate_hours`;E > 10.5 小时即 ST11)。

| 段 | 内容 | 上限(E 按段拆分,t_chk = 25 秒) | 预期(L 的检查取上限) | 预期(L 只有粗检) |
|---|---|---|---|---|
| T | GPU 试跑(不计入 H;每次上限 0.5 小时,ST20) | 0.5 | 约 0.32 | 约 0.32 |
| 1 | 第 1–5 步,含预检 G | 0.607 | 0.607 | 0.607 |
| 2 | F@d0、S、Y 与 Gate 0 | 0.682 | 0.682 | 0.682 |
| 3 | L 的配置选择 | 1.091 | 1.091 | 0.258 |
| 4 | 主实验 F | 1.865 | 0.936 | 0.936 |
| 5 | 主实验 A | 1.910 | 0.991 | 0.991 |
| 6 | 主实验 L | 1.862 | 1.862 | 0.612 |
| 7 | 选择冻结记录 | 0 | 0 | 0 |
| TEST | 第 10、11 步(Owner 批准之后;ST21、ST22 时不执行) | 1.084 | 1.084 | 1.084 |
| 合计(不含段 T;ST7 读这个量,H = 12) | | 9.102 | 7.253 | 5.169 |

预期值只供参考(按 v1 记录推知,不进任何门槛);PCIe 版的 A100 耗时可能更长(协议第 12 节)。

| 项 | 估计 | 出处 |
|---|---|---|
| 租用时长 | 预期约 10–11 小时 = 环境安装与下载约 1.5–2 小时 + 段 T 约 0.32 小时 + 段 1–7 与 TEST 的 GPU 时间 5.2–7.3 小时 + 写标记之前在 CPU 上核对 checkpoint 约 0.25 小时 + 两次 data-auditor 核对与报告约 1 小时;上限情形(GPU 9.10 小时)约 13 小时。等待 Owner 批准(停点 B)的时间另计 | 协议第 12 节;第 3.11 节 |
| GPU 费用 | 按 v1 的单价每小时 2.14 美元(v1 阶段 C 的 Owner 消息第 13(c) 项;本次以租用页面为准):租用 10.5 小时约 22.5 美元;上限 13 小时约 27.8 美元 | — |
| 磁盘费用 | Container disk 的大小(建议 350 GB)× 当时公布的单价 × 租用小时数(本手册不写死单价;Owner 在租用页面确认) | — |
| 余额 | 上述合计另留余量(例如再加 50%,覆盖等待批准与停止后的报告时间) | — |

## 8. 停点一览:Owner 要做的事

| 停点 | 何时 | Owner 要做的事 |
|---|---|---|
| P0 租卡之前 | — | (1) Review Gate 对 V1B-I1–V1B-I21 作出裁决,并落入代码(`pending()` 为空;开头第 2 项);(2) 对租卡与 H = 12 小时的批准由 Executor 写成 `approvals/<序号>_gpu_rental.md` 并推送(第 4 节);(3) 确认分支保护(开头第 3 项);(4) 可事先以有条件的形式批准 TEST 生成与评测(第 4 节)。 |
| P1 开机 | 第 3.0 节 | 租满足第 1 节的机器(Container disk 建议 ≥ 350 GB,使根分区可用 ≥ 300 GB);粘贴第 3.0 节的一行(下载并以文件运行 `scripts/owner_setup_a100.sh`;不粘贴脚本全文);非 0 退出 → 停止、退租。以 0 退出 → 按脚本末尾打印的四组命令分四次粘贴(git 身份;单独一行的 `git push --dry-run` 并在提示处输入凭据;`tmux new -s metrix`;在 tmux 中 `cd ~/OpenMythos && claude`,登录 Claude Code),把本次的运行指令交给 Executor。 |
| T | 第 3.6 节 `gpu-trial` 为 BLOCKED(ST20),或第 1 步的机器核对拒绝 | 读 Executor 的报告(`gpu_trial/trial_record.json` 的 `decision.problems`、各部分显存与秒数)。决定:换机器重做(再租一台,从 P1 开始;重做之前把对 `gpu_trial_redo` 的批准交给 Executor 入库;第 n 次重做须第 n 份批准),或停止 E1-V1B。同一台机器上不得重做。 |
| (无) | 段 1–7 之间 | 不需要任何操作;程序不等待。可查看每段末推送的提交(第二道核对,不构成门槛)。不要在 A100 的克隆中做 git 操作。 |
| A | `formal` 带停止码停止(ST21、ST22 除外),或不带停止码停止、崩溃 | 读 Executor 的报告(停止的步骤、停止码、已推送的记录、命令输出;R9 的预检数值)。带停止码:Executor 做第 3.12 节的自检与第 6 节的终止前核对(预期 PASS_EARLY_STOP,R1),结论推送之后 Owner 同意即可终止机器。不带停止码:R2 的 (a)(b)(c) 之后等待 Review Gate 的确认,Owner 明确同意之后才可终止机器;`formal` 在第 1 步之前停止:R4。是否、怎样重新开始由 Owner 决定(第 5.4 节 ST9 一行)。 |
| B | `formal` 以 `RESULT: PASS` 结束(第 9 步完成) | 读 Executor 的报告(下一段),由 Review Gate 给意见;然后三选一:批准 TEST 生成与评测(第 4 节,写成两份批准);或分两次批准;或**不批准 TEST**(Executor 写 `test_declined`,第 3.8 节)。等待期间机器继续计费。 |
| C | TEST 评测结束,或 TEST 路径上的任何停止(ST10、标记之前的拒绝、R3) | 读 Executor 的报告(T1–T3、主比较、其余比较、最终状态、终止前核对的三个数、累计 GPU 时间、最后的提交)。终止前核对推送之后,明确同意终止机器。 |
| E | ST21 或 ST22(第 9 步已执行,TEST 不生成) | 不需要对 TEST 作决定(协议第 13 节)。读 Executor 的报告(选择冻结记录:每种方法每个种子在 0.70、0.80 的状态与原因,NOT_RUN 的种子,可比较性);终止前核对(PASS_EARLY_STOP)推送之后,明确同意终止机器。 |

**停点 B 的报告内容**(数值从已推送的记录中读出,写明文件名;沿用 v1 正式运行指令第五部分 B 项,按 v1b 改):(1) Gate D:Z0 是否 `torch.equal`、P+ 的 D1 与 D2 数值、σ_N(D1-all、D1-diff、D1-same、D2)、MARGIN_RECORD 的 margin、G-D1 至 G-D5 各项、D1 与 D2 是否合格;(2) Gate 0(F@d0):各项数值与通过与否;(3) L 的配置选择:两个候选的检查序列、s_0.80 与状态、选中的学习率或 EXCLUDED;(4) 主实验每种方法每个种子:检查的步数与 a_q 序列、s_0.70 与 s_0.80、状态与原因、NOT_RUN 的种子,以及第 30、60、90、120、180 步的 a_q 与 v1 记录是否相等(只报告);(5) 选择冻结记录:每种方法在 0.70、0.80 的可比较性,TEST 清单;(6) DEV 上的比较:Δ(L−F)、Δ(A−F) 的点估计、区间与结论词,G-D5、D2c;(7) 累计 GPU 秒数(段 T 另列)、预检的 `estimate_hours` 与 t_chk、预检中 F、L、A 的检查与评测的显存、设备全名、主机名、磁盘剩余空间;(8) 最后一次推送后的提交号。

**每次停下时 Executor 写明**:运行环境(主机名、设备全名)、做到本手册的哪一节、最后的提交号、原始输出所在路径。
