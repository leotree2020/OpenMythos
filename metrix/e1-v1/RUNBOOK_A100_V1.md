# METRIX · E1-V1 · A100 操作手册(RUNBOOK_A100_V1.md)

依据:`tasks/E1V1_IMPLEMENTATION_TASK_ORDER_V1.md` 第 8 节;协议 v1(冻结提交 `9a19e70e1bc16130368caa00bd1bf6fbc126bc8c`,`PROTOCOL_FROZEN`)第 0、10、12、13、14、16 节;Owner 的阶段 C 消息(`tasks/IMPL_C_OWNER_MESSAGE.md`)第 13 项(Runpod 的做法、批准的写法、时长与费用、终止机器的时机)与 Review Gate 对阶段 B 的裁决(2026-11-29,作用范围:E1-V1 直至结束)第 3 项(IB-24:标记提交到结果提交之间不推送);Review Gate 对阶段 C 的裁决(2026-11-29,作用范围:E1-V1 直至结束;`tasks/IMPL_C2_OWNER_MESSAGE.md`)第 3 项(test-generate 的停止与结构性拒绝)、第 4 项(早停时的终止前核对)、第 5 项(写标记之前在 CPU 上核对 checkpoint)、第 6 项(`gpu_rental` 在 formal 开始之前入库);Review Gate 2026-12-02 的裁决(作用范围:E1-V1 直至结束;`tasks/IMPL_D_OWNER_MESSAGE.md`;阶段 D 补丁)第 1–7 项(作废的一次运行、评测的显存、预检的训练中评测显存测量、TEST 的显存前置核对、重跑的批准与报告)。底本:`metrix/e1-pilot/RUNBOOK_A100.md`(E1-PILOT 的手册;下称“Pilot 手册”)。

本手册只写怎样执行。门槛、超参、种子、哈希一律由代码从冻结文件读取;手册中出现的哈希只用于人工核对,出现的数值都注明出处。

**`formal` 开始之前必须有 Owner 的批准,并已入库并推送**(协议第 16 节;第 4 节;Review Gate 对阶段 C 的裁决第 6 项):租卡与 H(事件 `gpu_rental`)。TEST 生成(`test_generation`)与 TEST 评测(`test_evaluation`)各需一次批准;可以事先以有条件的批准入库(第 4 节)。

**开始之前还必须没有 PENDING 的解释**:`src/metrix_e1v1/interpretations.py` 中存在 PENDING 的解释时,一切 TEST 路径都拒绝(`testgate.authorize`);`formal` 不检查这一点。Review Gate 对阶段 C 的裁决(2026-11-29)第 1、4 项之后,V1-I1–V1-I33 全部 ACCEPTED,没有 PENDING 的解释(阶段 C 补丁的工作提交;`reports/impl/IMPL_C2_REPORT.md`);阶段 D 补丁新增的 V1-I34、V1-I35 由 Review Gate 2026-12-02 的裁决设为 ACCEPTED(`reports/impl/IMPL_D_REPORT.md`)。作废运行之后的重跑,A100 上检出的须是阶段 D 补丁的工作提交或其后的提交(显存修复与两项新的核对在其中)。这一条不满足就不租卡:否则 `formal` 跑完之后 `test-generate` 必然拒绝,而租用的机器上不改代码(下一段)。第 3.1 节的核对命令打印 `pending: None` 才继续。

**与 metrix/CLAUDE.md 的关系**:A100 上的依赖安装、输入与权重下载属于正式流程;“租卡后只跑正式流程”指不在租用的机器上开发、调试或试跑(Pilot 手册开头的读法,沿用)。依赖锁定、输入文件的哈希、数据生成与参考哈希、CPU 冒烟测试与终止前核对的演练都已在 CPU 环境完成(`reports/impl/IMPL_A_REPORT.md`、`IMPL_B_REPORT.md`、`IMPL_C_REPORT.md`)。在租用的机器上只执行本手册的命令:不改代码、不改冻结内容;出现问题时停下,报告 Owner(第 5 节总则)。`run_v1.py smoke` 只在 CPU 环境、正式运行之前运行,不在租用的机器上运行(冒烟会以子进程运行真实的 TEST 生成器来测它的拒绝)。

**作废的一次运行与重跑**(Review Gate 2026-12-02 的裁决第 1、2、6、7 项):

- E1-V1 的第一次正式运行(2026-12-02,`formal` 开始于 06:25:44 UTC,主机 `0e65e04ee5d3`)是**作废的一次运行**:实现缺陷,不带停止码的崩溃(第 6 步 F 种子 101 第 1 个剂量点的评测中,D2 的 `next_token_logprobs` 显存不足);没有任何方法比较的结果产生;TEST 未生成、未评测;累计 GPU 2,270 秒。它的全部记录原样移到 `metrix/e1-v1/aborted/run_20261202T062544Z/`(保持相对于 `results/` 的路径;`README.md` 写明原因、停止的步骤、最后的提交与移动前后每个文件的 sha256),不删除、不改内容;`approvals/02_gpu_rental.md` 与 `tasks/` 不动。
- 代码不读 `aborted/`:`formal` 的连续性检查只看 HEAD 中有没有 `results/step1_record.json`(移动之后没有,所以重跑可以开始);`termination-check` 的 `reported_values` 只看 `results/` 与 `audit/`;其余核对都读 `results/` 下的固定路径或 `<work>`。
- **重跑从第 1 步开始**,使用新的机器(新租)、新的克隆与新的 `<work>`(`<inputs>`、venv 在新机器上按第 3 节重新准备);作废运行的 `<work>` 不再使用。新的 `<work>` 有新的 `device_ledger.json` 与 `gpu_clock.json`:ST9 以重跑第一次加载模型时的设备全名为准,ST7 读重跑的 `gpu_clock.json`(作废运行的 2,270 秒记在 `aborted/run_20261202T062544Z/README.md`)。
- **新的租卡须有新的 `gpu_rental` 批准文件,序号 03**(`approvals/03_gpu_rental.md`,写法见第 4 节),在重跑的 `formal` 开始之前入库并推送。`approvals.require` 对同一事件多个文件的现有规则不变:已推送的同一事件的文件都必须有效,用序号最大的一个(重跑时为 03;02 仍须有效,不改动)。
- Gate D(第 4 步)与 MARGIN_RECORD(第 5 步)在重跑中按同一规则重新产生;作废运行的数值(`aborted/run_20261202T062544Z/gate_d_record.json` 的 `noise.<M>.sigma_N`、`margin_record.json` 的 `margin.m`)**只作对照报告,不作选择**,不进入重跑的任何判定。
- **重跑的结果报告须写明**:E1-V1 有一次作废的运行(2026-12-02,上文),以及作废运行与重跑的 σ_N、margin 对照(`D1-all`、`D1-diff`、`D1-same`、`D2` 四个指标各两个值;重跑的数值读自重跑的 `results/gate_d_record.json` 与 `results/margin_record.json`)。formal 结束后给 Owner 的报告(Gate D 一项)也列出这张对照表。

---

## 1. 机器与平台

**只租满足下表的机器**;开机后的第一条命令是 `nvidia-smi`(第 3.0 节),任一项不满足即停止、退租,报告 Owner(不装驱动、不换 CUDA 构建)。

| 项 | 要求 | 检查 |
|---|---|---|
| GPU | 单张 NVIDIA A100 80GB:`torch.cuda.get_device_name(0)` 以 `NVIDIA A100` 开头且 `total_memory ≥ 79 × 2^30` 字节(ST8;规则读自 Pilot 冻结提交的 `SEARCH_SPACE.json`,解释 V1-I8) | `nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv` |
| 驱动 | `nvidia-smi` 右上角 “CUDA Version” ≥ 13.0(`requirements.lock` 中 torch 2.11.0 的 Linux wheel 基于 CUDA 13.0,由 wheel 提供运行库,不另装 CUDA toolkit) | `nvidia-smi`;安装后 `torch.version.cuda` 为 `13.0`、`torch.cuda.is_available()` 为 True |
| 磁盘 | `<work>`、`<inputs>`、venv 所在的文件系统可用 **≥ 600 GB**(协议第 12 节:checkpoint 预计约 310 GB,最坏约 516 GB;另有模型 4.1 GB、预检 checkpoint 6.9 GB、venv 约 6 GB)。每次保存 checkpoint 之前代码检查可用空间 ≥ 2 × 6.88 GB(ST18) | `df -h <work>` |
| 内存 | ≥ 64 GB | `free -g` |
| 系统 | Linux x86_64,glibc ≥ 2.28 | `ldd --version` |
| Python | CPython 3.13.18(`requirements.lock` 第 2 行;`tests/test_environment.py`)。没有这个版本或不能建 venv 时按第 3.2 节的 3.2a 用 uv 0.13.10 安装;装不到即停下报告 Owner | `python3.13 --version` |
| 网络 | github.com(克隆、推送)、huggingface.co(分词器、parquet、模型)、pypi.org / files.pythonhosted.org(依赖) | — |
| Git | 非浅克隆;能向 `leotree2020/OpenMythos` 的 `metrix-e1-v1-protocol-v1` 直接(快进)推送的凭据;提交者身份 | `git config user.name; git config user.email` |
| 终端 | 长命令在 `tmux` 中运行(SSH 断开时前台进程收到 SIGHUP,不写实验记录) | `tmux -V` |
| 同一台机器 | 第 2–11 步在同一张卡上(设备全名在第一次加载模型时写入 `<work>/device_ledger.json`,此后每次训练或评测开始时比对:ST9,整批作废) | — |

**Runpod 的做法**(Owner 阶段 C 消息第 13(a) 项):

- 模板选 `nvidia-smi` 显示 CUDA ≥ 13.0 的镜像(例如 CUDA 13.x 的 PyTorch 或 base 模板);开机后仍以 `nvidia-smi` 的输出为准。
- **只用 Container disk,大小 ≥ 600 GB;不加 Volume(不挂 Network Volume,也不用 Volume disk)**。`<work>`、`<inputs>`、venv 都放在 Container disk 上(第 3.0 节用 `df -h` 确认所选目录在该盘上)。
- **运行期间不得 Stop**:Stop 会丢弃 Container disk 上的全部内容(checkpoint、`device_ledger.json`、`gpu_clock.json`、TEST 文件),也可能换到另一张卡(ST9)。从开机到第 13 步的终止前核对通过并推送,机器一直运行;等待 Owner 批准的时间也计费(第 7 节)。
- **账户余额须足够支付全程**(第 7 节的租用时长 × 单价,另加磁盘费用,并留余量):余额耗尽时平台会停止机器,后果同 Stop。
- 终止(Terminate)只在第 13 步的核对(`PASS` 或早停时的 `PASS_EARLY_STOP`)推送之后、Owner 明确同意之后,由 Owner 执行(第 6 节)。

**GitHub 上的分支设置**:Owner 为 `metrix-e1-v1-protocol-v1` 设置禁止 force push、禁止删除、允许直接推送(与 Pilot 相同,C1 裁决第 6 项)。TEST 闸门的“只评一次”以远端分支不丢提交为前提;开始前 Owner 确认该设置。

**在 A100 主机上运行 Claude Code**:Executor(Claude Code)在 A100 主机上从仓库根目录(第 3.1 节克隆的 `OpenMythos/`)、在 `metrix-e1-v1-protocol-v1` 的检出上启动,使 `CLAUDE.md`、`metrix/CLAUDE.md` 与 `.claude/agents/code-reviewer.md`、`.claude/agents/data-auditor.md` 在会话开始时加载。

- 前提:Claude Code 已在该主机安装并登录(由 Owner 完成)。
- 顺序:Owner 在 `tmux new -s metrix` 的会话中做第 3.0 节(含变量文件 `~/metrix-vars.sh`)与第 3.1 节;然后在同一 tmux 会话中 `source ~/metrix-vars.sh && cd "$REPO"`,启动 Claude Code。在别的目录或分支上启动的,退出后按此重启。
- 启动后核对并追加到 `env.txt`:`pwd` 与 `git rev-parse --show-toplevel` 相同,`git branch --show-current` 为 `metrix-e1-v1-protocol-v1`,`ls .claude/agents/` 列出两个文件,两个 agent 的 tools 行与仓库文件 frontmatter 相同。每次调用审查 subagent 前仍按 metrix/CLAUDE.md 第 5 节第 6 条比对,调用文字第一句用固定句。
- 每次命令调用都以 `source ~/metrix-vars.sh && cd "$REPO" && ` 开头(不依赖上一条命令的 shell 状态)。
- 长命令(可能超过工具超时的命令)按 Pilot 手册第 1 节的做法在 tmux 的单独窗口中运行:每条一个窗口名、一个脚本 `$WORK/command_output/<窗口名>.sh`(第一行 `set -o pipefail; source ~/metrix-vars.sh && cd "$REPO" || exit 1`)、一个结束标记 `<窗口名>.end`(`echo exit=$? >> …`);`.end` 出现且为 `exit=0`、本手册写明的核对通过,才发送下一条。每条长命令只发送一次;是否重发由 Owner 决定(第 5 节总则)。本手册的长命令:`s3_2a`、`s3_2`、`s3_4_data`、`s3_4_config`、`s3_4_model`、`formal`、`test_generate`、`test_evaluate`。

## 2. 需要下载的输入及其哈希

前 9 项是冻结值(`PROTOCOL_FROZEN`“全部数据与输入文件的哈希”),由代码核对:第 3.4 节的 `metrix_e1v1.data fetch` 下载后逐个核对,第 1 步的生成与第 2 步起每一步开始时的 ST12(`data.verify`)再核对;不一致即 ST12 BLOCKED。MMLU 的 TEST parquet 在第 10 步之前只求整个文件的 sha256、读文件尾的行数(协议第 0 节)。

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
| 模型 `config.json` | `<inputs>/qwen_model/` | `1ddb5b89ebc90dcb417a45c213d818577e65976454d29385c8f6140771d95197` | 不是冻结值;代码核对下载元数据中的 revision(`models.check_model_dir`);表中的值是本阶段在 CPU 环境下载时打印的值(`reports/impl/c/t2_fetch.txt`) |
| 模型 `model-00001-of-00002.safetensors` | 同上 | `169ad53ec313c3a34b06c0809216e4fc072cce444a5d4ff2b59690d064130ed5` | 不是冻结值;代码核对下载元数据中的 revision;值取自 Pilot 手册第 2 节(同一 revision 的 Hugging Face LFS 元数据) |
| 模型 `model-00002-of-00002.safetensors` | 同上 | `912becff8d60672aa8628ef08c05898d9adf17c2ad4ae3caf99b065622fdeff9` | 同上 |

下载后与上表不同:停下报告 Owner,不运行。

## 3. 执行命令

`<work>`、`<inputs>` 都在仓库之外(`run_v1.py` 拒绝仓库内的 `--work`)。**一次正式运行(从 `formal` 到终止前核对)只用这一个克隆、这一个 `<work>`**;作废的运行之后的重跑用新的机器、新的克隆与新的 `<work>`(开头“作废的一次运行与重跑”)。每条命令的完整输出用 `tee` 保存在 `<work>/command_output/` 下(文件名带开始时间;`env.txt`、`fetch.txt` 只追加),在第 5.3 节的时机提交。

```bash
# 3.0 机器(第 1 节):CUDA Version >= 13.0、一张 A100 80GB、Container disk >= 600 GB;否则停止、退租、报告 Owner
nvidia-smi
tmux new -s metrix
df -h                         # 选 Container disk 上可用 >= 600 GB 的目录(路径不含空格)
cat > ~/metrix-vars.sh <<'EOF'
export WORK=<该盘上的目录>/metrix-work INPUTS=<该盘上的目录>/metrix-inputs VENV=<该盘上的目录>/metrix-venv
export E="$WORK/command_output/env.txt"
EOF
source ~/metrix-vars.sh
mkdir -p "$WORK/command_output"
{ date -u; nvidia-smi; nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv; ldd --version | head -1; python3.13 --version; df -h "$WORK"; free -g; tmux -V; } 2>&1 | tee -a "$E"
#     核对:CUDA Version >= 13.0、NVIDIA A100 80GB、glibc >= 2.28、"$WORK" 所在的盘可用 >= 600 GB、内存 >= 64 GB

# 3.1 仓库(非浅克隆)与身份
git clone https://github.com/leotree2020/OpenMythos.git && cd OpenMythos
git checkout metrix-e1-v1-protocol-v1
echo "export REPO=$(pwd)" >> ~/metrix-vars.sh
git config user.name "<Executor 账户>" && git config user.email "<Executor 邮箱>"
{ date -u; git rev-parse HEAD; git config user.name; git config user.email; } 2>&1 | tee -a "$E"
#     没有 PENDING 的解释(开头第三段):interpretations.py 只用标准库,用系统的 python3 即可;输出必须是 "pending: None"
{ date -u; PYTHONPATH=metrix/e1-v1/src python3 -c "from metrix_e1v1 import interpretations as I; print('pending:', I.pending_problem())"; } 2>&1 | tee -a "$E"

# 3.2 Python 与依赖(只用 requirements.lock;pip 固定为 26.3)。两条长命令,依次发送。3.2a 与 Pilot 手册第 3.2 节的
#     3.2a 逐字相同(下面 18 行原样复制;其中的 reports/… 与“本阶段”指 metrix/e1-pilot/ 与 Pilot 的阶段 C)
# 3.2a 长命令 s3_2a(C4 裁决第 6 项;C5 裁决第 3 项)主机没有 CPython 3.13.18,或有而不能建 venv(缺 ensurepip)时,
#      用 uv 安装这个精确版本。uv 固定为本阶段核对过的 0.13.10
#      (reports/impl_c/c4_04_uv_check.txt:容器预装的 uv 0.11.32 不列出 3.13.18,0.13.10 列出、下载并装成)。uv 只装
#      解释器;依赖仍由下面的 pip 按 requirements.lock 逐个核对哈希安装。主机已有 3.13.18 且能建 venv(有 ensurepip)
#      时只记下它的路径;否则用 uv 装。UV_* 变量只记名字,不记值(env.txt 会提交)
if [ "$(python3.13 --version 2>&1)" = "Python 3.13.18" ] && python3.13 -c 'import ensurepip, venv' 2>/dev/null; then
  echo "export PY313=$(command -v python3.13)" >> ~/metrix-vars.sh
else
  python3 -m venv ~/uv-tool && ~/uv-tool/bin/python -m pip install uv==0.13.10 \
  && { ~/uv-tool/bin/uv --version; env | grep '^UV_' | sed 's/=.*/=<set>/'; ~/uv-tool/bin/uv python list 3.13.18 --only-downloads --show-urls; ~/uv-tool/bin/uv python install 3.13.18; } 2>&1 | tee -a "$E" \
  && echo "export PY313=$(~/uv-tool/bin/uv python find --managed-python 3.13.18)" >> ~/metrix-vars.sh
fi
source ~/metrix-vars.sh
{ date -u; echo "PY313=$PY313"; "$PY313" -c 'import platform, sys; print(platform.python_implementation(), platform.python_version()); print(sys.version)'; } 2>&1 | tee -a "$E"
#      s3_2a 结束后核对:.end 为 exit=0,且 env.txt 中最后一个 “PY313=” 行的下一行是 “CPython 3.13.18”。任一步失败、
#      uv 的列表中没有 3.13.18 或版本不符:停下报告 Owner(不用其他版本,不从源码编译),不发送 s3_2。主机缺少 venv 模块
#      (python3 -m venv 失败)同样停下报告。uv 下载的主机以 --show-urls 显示的为准(本阶段为 releases.astral.sh;
#      没有设置 UV_PYTHON_INSTALL_MIRROR,c4_04)
# 3.2 续 长命令 s3_2(s3_2a 的核对通过之后发送):venv 在所选分区($VENV);pip 不用缓存,安装时的临时文件放在 $VENV.tmp
"$PY313" -m venv "$VENV" 2>&1 | tee -a "$E"
echo 'export PY="$VENV/bin/python"' >> ~/metrix-vars.sh && source ~/metrix-vars.sh
mkdir -p "$VENV.tmp" && { date -u; $PY -m pip install --no-cache-dir pip==26.3 && TMPDIR="$VENV.tmp" $PY -m pip install --no-cache-dir --require-hashes --no-deps -r metrix/e1-v1/requirements.lock && $PY -m pip check; } 2>&1 | tee -a "$E"
#     核对:.end 为 exit=0,env.txt 的最后一行是 "No broken requirements found."

# 3.3 设备与库(只读;前台)
{ date -u; $PY -c "import torch; print(torch.__version__, torch.version.cuda, torch.cuda.is_available(), torch.cuda.get_device_name(0), torch.cuda.get_device_properties(0).total_memory / 2**30)"; } 2>&1 | tee -a "$E"

# 3.4 下载:三条长命令,依次发送
# 长命令 s3_4_data(分词器、parcae 分词器、锚文本 parquet、MMLU 的两个 parquet;逐个核对冻结哈希)
{ date -u; PYTHONPATH=metrix/e1-v1/src $PY -m metrix_e1v1.data fetch --inputs "$INPUTS"; } 2>&1 | tee -a "$WORK/command_output/fetch.txt"
# 长命令 s3_4_config(模型的 config.json,不是权重)
{ date -u; PYTHONPATH=metrix/e1-v1/src $PY -m metrix_e1v1.models fetch-config --inputs "$INPUTS"; } 2>&1 | tee -a "$WORK/command_output/fetch.txt"
# 长命令 s3_4_model(权重;先做 ST8 设备检查,不是 A100 即拒绝)
{ date -u; PYTHONPATH=metrix/e1-v1/src $PY -m metrix_e1v1.models fetch-model --inputs "$INPUTS"; } 2>&1 | tee -a "$WORK/command_output/fetch.txt"

# 3.5 批准 gpu_rental 已入库(第 4 节),只读核对。重跑时须看到 approvals/03_gpu_rental.md 被采用("approval of gpu_rental: metrix/e1-v1/approvals/03_gpu_rental.md")
PYTHONPATH=metrix/e1-v1/src $PY -m metrix_e1v1.approvals check --event gpu_rental 2>&1 | tee -a "$E"

# 3.6 第 1-9 步。长命令 formal
$PY metrix/e1-v1/run_v1.py formal --inputs "$INPUTS" --work "$WORK" 2>&1 | tee "$WORK/command_output/formal_$(date -u +%Y%m%dT%H%M%SZ).txt"
```

`formal` 依次执行(`pipeline.run_formal`):代码已提交;连续性检查(已有第 1 步记录即拒绝:formal 只跑一次);已推送的 `gpu_rental` 批准(没有即拒绝,ST16 的事前防止),已推送的 `plan_change` 批准即拒绝(本代码只运行冻结的主方案,协议第 12 节:改方案须开新的协议版本);设备检查(ST8)→ 第 1 步(数据与参考哈希 ST12,L1–L8 DEV,ST1)→ 第 2 步(预检,ST11,界限 7.875 小时;F、L、A 各 20 步之后的训练中评测显存测量,任一方法 `max_memory_reserved` > 0.80 × 设备总显存即 BLOCKED,不带停止码,第 5 节)→ 第 3 步(N,G0.3,ST2;N 的 `state_sha256` 写入 `results/n_dev_record.json`)→ 第 4 步(Z0、P+、G-D4、σ_N,Gate D,ST14)→ 第 5 步(MARGIN_RECORD 提交并推送;之后每次训练都要求它已推送,ST15)→ 第 6 步(F 种子 101,ST3;F 202、303;S、Y)→ 第 7 步(G0.8,Gate 0,ST4、ST5、ST19)→ 第 8 步(L、A)→ 第 9 步(iso 点,选择冻结记录,DEV 上的全部比较与 G-D5)→ 第 1–9 步的实验记录。每一步开始时 ST12 与提交前提;每一步的记录在该步结束时提交并推送,每次训练的记录 `results/runs/<run>.json` 在该次训练结束时提交并推送。最后一行 `RESULT: PASS` 表示第 1–9 步完成、选择冻结记录与实验记录已推送;之后停下,把结果报告 Owner,等待 TEST 的批准(第 4 节)。

ST3 触发时(第 6 步,F 种子 101 在 d0 的 `Acc_CB` < 0.90 或 `Acq` < 0.70):停止,不再运行任何训练——F 的种子 202、303 与 L、A、S、Y 都不运行(Review Gate 对阶段 B 的裁决第 7 项;协议第 10 节第 6 步“停,不跑其余训练”)。

```bash
# 3.7 第 10 步:TEST 生成(test_generation 的批准已入库且条件成立之后)。git pull 前台运行,成功后再发送长命令
git pull --ff-only
PYTHONPATH=metrix/e1-v1/src $PY -m metrix_e1v1.approvals check --event test_generation 2>&1 | tee -a "$E"
# 长命令 test_generate
$PY metrix/e1-v1/run_v1.py test-generate --inputs "$INPUTS" --work "$WORK" 2>&1 | tee "$WORK/command_output/test_generate_$(date -u +%Y%m%dT%H%M%SZ).txt"
```

`test-generate` 核对 `<work>` 是 formal 的那一个(其中有 `device_ledger.json`),再以子进程运行 `python -m metrix_e1v1.test_data`:生成前核对代码已提交、检出与推送前提、没有 ST10 记录(TEST 只生成一次)、授权(已推送的 Gate 0 PASS、Gate D PASS、选择冻结记录,已推送的 `test_generation` 批准且条件成立;没有 PENDING 的解释)、ST12;然后把 `test_qa.jsonl`、`general_test.jsonl`、`d2_test.jsonl` 写到 `<work>/test/`(仓库外),运行 L3a–L5、L6、L8 的 TEST 部分(只输出计数),写入并推送 `results/st10_record.json`。

**3.8 data-auditor 的 L6、L8 TEST 计数**(协议第 3 节“时机”、第 10 节第 10 步;ST10;解释 V1-I24)。

1. 调用前按 metrix/CLAUDE.md 第 5 节第 6 条比对 frontmatter;调用文字第一句为固定句,并写明:执行协议第 10 节第 10 步的 L6、L8 TEST 部分,只输出计数;C1 裁决的防范对象原文;V1-I5 的定义原文(Review Gate 对阶段 A 的裁决第 2 项);不得用任何会显示 TEST 文件内容的方式打开 TEST 文件,脚本只打印计数、哈希与行数。
2. data-auditor 用自写脚本,以 `<work>/data/anchor_text.jsonl`、`<work>/data/facts.jsonl` 与 `<work>/test/general_test.jsonl`、`<work>/test/d2_test.jsonl` 按协议第 3 节 L6(词 13-gram,D1 与 D2 各自计数)与 L8(V1-I5)计数;脚本放在 `metrix/e1-v1/audit/`,完整 stdout 放在 `metrix/e1-v1/audit/stdout/`,并写出 `metrix/e1-v1/audit/st10_test_counts.json`:

```json
{"kind": "st10_auditor_counts", "frozen_commit": "9a19e70e1bc16130368caa00bd1bf6fbc126bc8c",
 "general_test_sha256": "<它计数的 general_test.jsonl 的 SHA-256>", "d2_test_sha256": "<它计数的 d2_test.jsonl 的 SHA-256>",
 "L6": {"D1": <整数>, "D2": <整数>}, "L8": {"D1": <整数>, "D2": <整数>}}
```

3. 提交之前,Executor 逐行查看 audit 的完整 stdout、data-auditor 的原文与转录,确认不含 TEST 题目、答案或文本;有疑问不提交,报告 Owner。然后只 `git add` 计数文件、audit 脚本与完整 stdout(提交前 `git diff --cached --stat` 只含 `metrix/e1-v1/audit/` 下的路径)并推送;data-auditor 的原文、转录、调用文字与 frontmatter 核对存入 `metrix/e1-v1/reviews/<该提交>/`,作为下一个证据提交推送。两者都在第 3.9 节之前完成。
4. 两份计数是否相同、是否在上限内,由 `test-evaluate` 在写标记之前从这两个已提交的文件判定(`testgate.st10_check`;不同或超限即 ST10,BLOCKED,TEST 不评测)。ST10 是带停止码的停止,`test-evaluate` 为它写出并提交第 10–12 步的实验记录(解释 V1-I32)。`test-generate` 在计数超限时并不停止(打印计数后 `RESULT: PASS`)。`st10_check` 在判定 ST10 之前还有几种不带停止码的结构性拒绝(计数文件的 `kind` 或 `frozen_commit` 不对、两份文件对应的 TEST 文件哈希不同、ST10 记录与授权不绑定等;IC-78):按 Review Gate 对阶段 C 的裁决第 3 项按现状处理,只留日志,不写实验记录;Executor 把命令输出(`<work>/command_output/` 中的文件)报告 Owner,由 Owner 决定。
5. 第 3.8 节的提交推送之后,Executor 把 `test-generate` 输出中的计数与 data-auditor 的计数文件对照,写进给 Owner 的报告(超限、两份不同,或都在上限内且相同)。计数超限或两份不同时:
   - 有条件的批准已入库(第 4 节),或 Owner 回复批准 TEST 评测:照常执行第 3.9 节。`test-evaluate` 在写标记之前以 ST10 停止,写出 BLOCKED 的实验记录,TEST 不评测。
   - Owner 不批准 TEST 评测:`test-evaluate` 不运行,也就没有第 10–12 步的实验记录。是否改由 Executor 手写记录(Pilot 手册第 3.7 节第 5 项的做法),交 Review Gate。

```bash
# 3.9 第 11 步:TEST 评测,只评一次(test_evaluation 的批准已入库且条件成立之后)。git pull 前台运行,成功后再发送长命令
git pull --ff-only
PYTHONPATH=metrix/e1-v1/src $PY -m metrix_e1v1.approvals check --event test_evaluation 2>&1 | tee -a "$E"
# 长命令 test_evaluate
$PY metrix/e1-v1/run_v1.py test-evaluate --inputs "$INPUTS" --work "$WORK" 2>&1 | tee "$WORK/command_output/test_evaluate_$(date -u +%Y%m%dT%H%M%SZ).txt"
```

`test-evaluate` 的顺序(`pipeline.test_evaluate`):代码已提交;连续性检查;TEST 尚未评过(只看工作区与 HEAD,不 fetch);授权(fetch);ST12(输入文件与数据目录,`data.verify`);ST8;读 TEST 文件;**TEST 的显存前置核对**(`test_load_precheck`;Review Gate 2026-12-02 的裁决第 5 项,解释 V1-I35:在 CPU 上,按与评测相同的分批方式,算出 QA、D1、D2 各部分最大一批的“批大小 × 最长序列 token 数”,与 DEV 对应部分同样现算的值比较;只打印这些计数,不打印任何 TEST 内容;任一部分 TEST 值 > 1.5 × DEV 值:停止,不写 TEST 标记,BLOCKED,不带停止码,不写实验记录,TEST 不算已开始,报告 Owner);读已提交的记录;**以下在 CPU 上、GPU 时钟未打开时进行**:在 CPU 上加载 N 并计算 `state_sha256`;要评的模型集合(`testgate.test_models`:N 的哈希必须等于已推送的 `results/n_dev_record.json` 中的 N,Review Gate 对阶段 B 的裁决第 8 项;F@d0、S、Y 与选择冻结记录中的括号 checkpoint);这些 checkpoint 的文件都在 run record 记下的路径、大小等于 run record 的 `bytes`(`check_checkpoint_files`);**逐个读入每个 checkpoint、重算 `state_sha256`**(完整 checkpoint 载入 N 的副本;L 的 checkpoint 按 V1-I11 重建:核对底座哈希、按训练时的做法加 LoRA、载入适配器),必须等于已推送的 run record 与标记中的值(`verify_checkpoint_hashes`;Review Gate 对阶段 C 的裁决第 5 项)——任一文件缺失、大小不符、读不出或哈希不等:停止,不写 TEST 标记,BLOCKED(无停止码,不写实验记录),TEST 不算已开始,报告 Owner;然后 ST7 按整个 TEST 评测事前判断(ST9;GPU 时钟由此打开);在 GPU 上加载 N,其 `state_sha256` 须等于 CPU 上的值;`begin`(fetch;`test_evaluation` 批准;ST10 从已提交的两份计数判定;写入并推送标记 `results/test_evaluation_marker.json`);每个模型评测一次;第 11 步的计算(T1–T3、第 6.5 节匹配、第 9.3–9.4 节比较、第 9.7 节最终状态);`finish`(fetch 并要求 HEAD 仍是远端最新提交;提交并推送 `results/test_evaluation_result.json` 与 `results/test_details/` 的逐单位值;每道 D2 题的逐单位值另含正确选项的序号 0–3,只在该模型的 TEST 评测之后写入,Review Gate 对阶段 C 的裁决第 2 项,解释 V1-I30);最后提交第 10–12 步的实验记录。

**CPU 上的 checkpoint 核对的预计时长**(上一段;不计入 GPU 时间,计入租用时间;未实测):每个完整 checkpoint 约 25–30 秒(重载约 8.2 秒、`state_sha256` 约 15.2 秒,协议第 12 节的 Pilot 实测值;另加复制 N 与在 CPU 上载入的时间,按数秒计);L 的 checkpoint 另多算一次底座的 `state_sha256`(V1-I11 重建时核对底座哈希),约 40–45 秒;TEST 清单预计 54 个 checkpoint(括号 checkpoint 约 45 个,协议第 12 节;F@d0、S、Y 各 3 个,F@d0 若同为括号端点则只算一次),合计约 25–30 分钟;最坏情形(9 条曲线的 10 个剂量点都在清单中,F@d0 是 F 的剂量点之一,另加 S、Y 各 3 个:90 + 6 = 96 个,其中 L 30 个)约 50 分钟。另加在 CPU 上加载 N 一次(约 20 秒,协议第 12 节 base 加载 19.4 秒)。主机内存:N、N 的副本与一个读入的 checkpoint 各约 6.9 GB,峰值约 21 GB(第 1 节要求 ≥ 64 GB)。

**TEST 标记提交到结果提交之间任何人不得推送本分支**(本分支即 `metrix-e1-v1-protocol-v1`;Review Gate 对阶段 B 的裁决第 3 项,IB-24)。其间每个模型的评测只在本地核对“检出本分支且 HEAD 等于标记提交”,不 fetch;只有 begin 与 finish 会 fetch。期间若有推送,finish 判为 BLOCKED,TEST 视为已评。期间不提交命令输出或其它文件,不在本克隆中做任何 git 操作,不启动或重启 Claude Code。

标记一旦存在,TEST 就视为已评:无论结果如何,不得重跑 test-evaluate(第二次运行被拒绝:有标记无结果为 BLOCKED,有结果为 TestAlreadyEvaluated)。输出倒数第二行 `test-evaluate completed: <状态>` 中 `<状态>` 是第 9.7 节的最终状态;`RESULT` 只表示命令是否完成且未停止,不表示 Gate 的结论。最终状态为 PASS 时(主比较为 inconclusive 也可以是 PASS,解释 V1-I21),E1-V1 的结果报告须写明「PASS 表示实验得到了有效的比较结果，不表示任何方法更优」(Review Gate 对阶段 B 的裁决第 1 项)。

```bash
# 3.10 第 12–13 步:终止前核对(全部记录推送之后)
$PY metrix/e1-v1/run_v1.py termination-check 2>&1 | tee "$WORK/command_output/termination_check_$(date -u +%Y%m%dT%H%M%SZ).txt"
```

`termination-check` 是 Executor 的自检:`DATA_MANIFEST.json reported_values` 的每个文件与字段都在仓库中(`audit/termination_check.*` 由 data-auditor 写,自检中列为 pending);工作区干净且 HEAD 等于远端最新提交;TEST details 的每道 D2 题都有正确选项的序号。输出的倒数第二行 `termination-check result: <结论>`:全部步骤完成时为 `PASS` 或 `FAIL`;正式运行因停止在第 12 步之前结束时为 `PASS_EARLY_STOP` 或 `FAIL`,并逐条列出 `NOT_PRODUCED` 的项(第 6 节)。`RESULT: PASS` 表示结论为 `PASS` 或 `PASS_EARLY_STOP`。然后按第 6 节由 data-auditor 做协议第 14 节的终止前核对。

## 4. 批准的写法(协议第 16 节;ST16)

每一次 Owner 批准(租卡与 H、TEST 生成、TEST 评测,以及 H 或方案的任何改动)由 Executor 写成 `metrix/e1-v1/approvals/<序号>_<事件>.md`(格式见 `approvals/TEMPLATE.md`:标题、序号、事件、收到时间 UTC 与 JST(JST = UTC + 9 小时,时间是收到消息后本会话第一条 `date` 命令的输出)、“条件”一行、两条 `=====` 之间的原文),只 `git add` 这一个文件,作为证据提交提交并推送,**之后**才执行被批准的动作。代码在动作之前调用 `approvals.require`(V1-I1):文件必须在远端分支最新提交中(检查时 fetch),HEAD 与工作区中是同一 blob,格式正确,条件成立;否则拒绝(BLOCKED,不标 ST16:ST16 是“未入库即执行”,拒绝正是防止它)。核对命令:`PYTHONPATH=metrix/e1-v1/src $PY -m metrix_e1v1.approvals check --event <事件>`。

| 事件 | 何时必须已入库 | 由谁核对 |
|---|---|---|
| `gpu_rental` | `formal` 开始之前入库并推送(租卡与 H = 9 小时;协议第 12 节、C1;Review Gate 对阶段 C 的裁决第 6 项)。作废运行之后的重跑:新的租卡须有新的批准文件,序号 03(Review Gate 2026-12-02 的裁决第 6 项;同一事件多个文件时用序号最大的一个,规则不变) | `run_v1.py formal`(`pipeline.formal_approvals`) |
| `test_generation` | `test-generate` 之前 | `testgate.authorize`(test_data 与每条 TEST 路径) |
| `test_evaluation` | `test-evaluate` 之前 | `testgate.begin_test_evaluation` |
| `plan_change` | 本代码不运行改动后的方案:已推送的 `plan_change` 批准使 `formal` 拒绝运行;方案或 H 的改动须开新的协议版本(协议第 12 节) | `pipeline.formal_approvals` |

**有条件的批准事先入库**(Owner 阶段 C 消息第 13(b) 项;协议第 16 节“有条件的批准须在执行之前入库,并写明条件如何判定”):TEST 生成与 TEST 评测的批准可以在 `formal` 开始之前,或 `formal` 结束之后,以有条件的形式入库。**`formal` 运行期间不在本克隆中做任何 git 操作**:`formal` 的每一次自动提交都要求暂存区为空;每一步开始时还要求 HEAD 等于远端最新提交。手工提交与它交错会使 `formal` 以 BLOCKED 停下。条件写在原文之前的 `approval-conditions` 代码块中(JSON 列表),每个条件是 `file_pushed` 或 `json_equals` 两种之一(V1-I2),判定时读远端分支最新提交中的文件,该文件在 HEAD 与工作区中也必须相同。条件不成立时动作被拒绝,批准文件不需要改写;条件成立后同一份批准即生效。

推荐的条件(都只读已推送记录中由代码写出的字段;字段路径写法同 `PROTOCOL_FROZEN` 的“出处”列,`frozen.resolve`):

- `test_generation`(第 10 步之前,协议第 9.5 节、第 10 节第 9–10 步):

````
```approval-conditions
[{"kind": "json_equals", "path": "metrix/e1-v1/results/gate0_record.json", "field": "gate0.gate0_status", "value": "PASS"},
 {"kind": "json_equals", "path": "metrix/e1-v1/results/gate_d_record.json", "field": "gate_d.gate_d_status", "value": "PASS"},
 {"kind": "json_equals", "path": "metrix/e1-v1/results/selection_freeze_record.json", "field": "mode", "value": "formal"}]
```
````

  “条件”一行写 Owner 的原话与对应:“Gate 0 PASS → `gate0_record.json` 的 `gate0.gate0_status` 等于 `PASS`;Gate D PASS → `gate_d_record.json` 的 `gate_d.gate_d_status` 等于 `PASS`;选择冻结记录已推送 → `selection_freeze_record.json` 的 `mode` 等于 `formal`(文件存在且已推送)”。(`testgate.authorize` 本身也要求这三份记录已推送、Gate 0 与 Gate D 为 PASS:V1-I22;条件使批准的范围在文件中可见。)

- `test_evaluation`(第 11 步之前):

````
```approval-conditions
[{"kind": "file_pushed", "path": "metrix/e1-v1/results/st10_record.json"},
 {"kind": "file_pushed", "path": "metrix/e1-v1/audit/st10_test_counts.json"}]
```
````

  “条件”一行写“ST10 记录与 data-auditor 的计数文件已推送”。计数是否在上限内、两份是否相同,**不写成条件**,由 `testgate.st10_check` 在写标记之前判定:不满足即 ST10 停止(BLOCKED,TEST 不评测),并写出第 10–12 步的实验记录(第 3.8 节第 4、5 项)。若把计数写成 `json_equals` 条件,计数不满足时由批准拒绝,这种拒绝没有停止码,不留实验记录。

  Owner 的条件不能写成这两种条件时,停下报告,不执行(`approvals/TEMPLATE.md`)。

**Owner 选择逐次人工批准时**:不事先写条件批准;第 9 步结束后 Executor 把选择冻结记录、Gate 0 与 Gate D 记录的提交号报告 Owner,Owner 回复批准 TEST 生成,Executor 按收到时间写 `approvals/<序号>_test_generation.md`(“条件”一行写“无”),提交并推送,再执行第 3.7 节;第 3.8 节完成后同样报告 ST10 记录与 data-auditor 计数文件的提交号,收到批准后写 `<序号>_test_evaluation.md`(“条件:无”),提交并推送,再执行第 3.9 节。两种做法都不允许在批准入库之前运行被批准的命令(ST16)。等待人工批准期间机器继续运行并计费(第 1、7 节)。

## 5. 预检、停止条件与提交

**总则**(沿用 Pilot 手册第 4 节):「任何命令以回溯或非 0 退出码结束，或出现本手册没有写到的情况：不重跑、不修补，保留输出，报告 Owner。」“保留输出”指不删除、不改动 `<work>/command_output/` 中的文件。

**预检**(第 10 节第 2 步;ST11):`formal` 的第 2 步在 A100 上跑 F、L、A 各前 20 步(第 2–20 步每步秒数的平均,每次计时前 `torch.cuda.synchronize()`),计时一次 base 加载、N 的一次完整 DEV 评测、一个完整 checkpoint 的保存并计算 `state_sha256`、重载并重算 `state_sha256`;按协议第 12 节的公式(常数读自冻结的公式行)估算 E。E > 0.875 × H = 7.875 小时即 ST11:停止,BLOCKED,报告 Owner(不得删减步骤或改配置来压缩时间;缩减方案 R1–R4 不属于冻结的协议)。预检的实测值写入 `results/preflight_record.json`,也用于 ST7 的事前判断(每次训练前按其步数、DEV 评测与总是保存的 checkpoint;TEST 评测开始之前按整个 TEST 评测)。

**预检中的训练中评测显存测量**(Review Gate 2026-12-02 的裁决第 4 项;解释 V1-I34):F、L、A 各跑完前 20 步之后,在训练循环内、与正式剂量点完全相同的代码路径上(释放上一步的张量与梯度、`torch.cuda.empty_cache()`、`model.eval()`、`torch.no_grad()`、随机流与优化器状态的核对)做一次完整的 DEV 评测;每种方法记录两个窗口的 `torch.cuda.max_memory_allocated` 与 `torch.cuda.max_memory_reserved`(模型加载与 20 步;评测),写入 `preflight_record.json` 的 `preflight.runs.<方法>.in_training_evaluation` 与 `preflight.memory_check`。判定:三种方法中任一的 `max_memory_reserved`(两个窗口中较大的一个)大于设备总显存的 0.80 倍,即停止:预检记录连同停止一并提交,状态 BLOCKED,**不带停止码**,不训练,实验记录的停止写明第 2 步;Executor 按 R2(不带停止码的停止)处理并报告 Owner。日志一行 `preflight memory of the in-training evaluation …` 列出三种方法的两个数与界限。这三次评测的时间计入 GPU 时钟(在 G 中),ST11 的估算公式与常数不改。**预计多用的 GPU 时间**:三次完整的 DEV 评测,约 3 × t_ev;按作废运行的预检 t_ev = 122.6 秒(`aborted/run_20261202T062544Z/preflight_record.json`)约 368 秒 ≈ 0.10 小时,第 2 步由约 291 秒变为约 660 秒。由于 G 增加,E 相应增加约 0.10 小时:作废运行的 E = 7.595 小时在同样的实测值下约为 7.70 小时(界限 7.875 小时,余量约 0.17 小时)。

**评测的显存**(Review Gate 2026-12-02 的裁决第 3 项;阶段 D 补丁):剂量点评测之前释放训练留下的、评测不需要的显存(上一步的张量与梯度)并清空缓存,评测之后再清一次;评测不改变参数、优化器状态与随机流(代码核对随机流,以及可训练参数与优化器状态张量的身份与原地版本号,不符即 IMPLEMENTATION_FAIL);各批之间不保留上一批的 logits,各部分之间清空缓存;D2 只对每个样本最后一个位置的 logits 做 log_softmax(数值与原实现逐位相同,CPU 测试核对)。作废运行在 F 种子 101 第 1 个剂量点的评测中,D2 一批的 log_softmax 请求 14.15 GiB 而显存不足;修改后 D2 一批只需模型输出的 logits(最长一批约 14.15 GiB)与每样本一行的 log_softmax。

**确定性模式下的 CUDA 算子报错**(沿用 Pilot 手册第 4 节):`run_v1.py` 在 CUDA 初始化之前设置协议第 0 节的确定性设置并写入记录。某个算子在确定性模式下报错时:**立即停下,报告 Owner。不得关闭确定性,不得修改 `CUBLAS_WORKSPACE_CONFIG`、TF32、cuDNN 设置或环境变量,不得改代码、换算子、换库版本,不得重跑。**

**一般规则**:任何停止都由 `run_v1.py` 写出实验记录(`results/experiment_record_<steps1-9|steps10-12>_<开始时间>.json`,状态为停止条件规定的状态),最后一行 `RESULT: FAIL`;实验记录写明停止所在的步骤(解释 V1-I33)。一步之中由该步的判定引起的停止(ST1、ST11、ST2、ST14、ST4、ST5、ST19)先写并提交该步的记录;该步记录写出之前、在训练或重载评测中途发生的停止(例如训练或评测中的 ST6,训练或评测开始时的 ST7、ST9,保存 checkpoint 之前的 ST18)不写该步的记录,只留下已完成的训练的 run 记录(第 6 节早停核对中,该步的项列为 `NOT_PRODUCED`,注明“停止所在步骤,未写记录”)。例外:`formal` 在第 1 步开始之前停止(ST8、代码未提交、连续性检查、批准缺失)时记录只写在 `<work>/`,不写入仓库;`test-evaluate` 在本进程写出标记之前:没有停止码的拒绝(代码未提交、连续性检查、已评过、授权或批准、TEST 的显存前置核对(第 3.9 节)、checkpoint 文件缺失或大小不符、checkpoint 在 CPU 上读不出或重算的 `state_sha256` 不等(第 3.9 节)、提交前提)不写记录(TEST 未评);已提交的记录缺失时抛出普通异常(按崩溃处理:不写记录,打印回溯);带停止码的协议停止(ST7、ST8、ST9、ST10、ST12)写出并提交第 10–12 步的实验记录(状态为该停止的状态,TEST 未开始);写出标记之后的任何停止或崩溃都写记录并提交(停止的状态;崩溃为 BLOCKED;解释 V1-I32)。记录的提交或推送本身失败时,记录留在工作区,日志写明,报告 Owner。`test-generate` 由 `test_data` 写 ST10 记录;生成之前不带停止码的拒绝不写记录(只留日志,Executor 报告 Owner)。`test-generate` 中带停止码的停止(TEST 集合不足的 ST10、冻结文件或输入或数据目录的 ST12):生成器把停止写入 `<work>/test_generate_stop_<开始时间>.json`,`test-generate` 据此写出并提交第 10–12 步的实验记录(状态为该停止的状态,停止的步骤为第 10 步,TEST 未评测;Review Gate 对阶段 C 的裁决第 3 项,IC-50,做法同 Pilot);之后报告 Owner,不运行 test-evaluate。每份实验记录的停止写明所在的步骤(第 6 节的早停核对读这一项;解释 V1-I33)。

**重跑与恢复**:一次正式运行是同一台机器、同一个 `<work>` 上的一串命令。formal 已提交第 1 步记录之后再次运行 formal 被拒绝;`<work>` 中没有 `device_ledger.json` 的 test-generate 与 test-evaluate 被拒绝。崩溃或停止之后是否、从哪一步重新开始,由 Owner 决定(ST9 的“从第 10 节第 2 步重新开始”同样需要 Owner 指令)。2026-12-02 的第一次正式运行已按 Review Gate 的裁决作废并移到 `aborted/`,重跑从第 1 步开始(开头“作废的一次运行与重跑”)。

| 停止 | 何时出现 | 动作(协议第 13 节)与操作 |
|---|---|---|
| ST1 | 第 1 步 L1–L8 的 DEV 部分超限 | 停;不训练;IMPLEMENTATION_FAIL。报告 Owner |
| ST2 | 第 3 步 N 不满足 G0.3 | 停;不训练;PIPELINE_NOT_QUALIFIED(重新校准)。报告 Owner |
| ST3 | 第 6 步 F 种子 101 在 d0 的 `Acc_CB` < 0.90 或 `Acq` < 0.70 | 停,不跑其余训练(F 的种子 202、303 与 L、A、S、Y;裁决第 7 项)。报告 Owner |
| ST4 / ST5 | 第 7 步 Y 不满足 G0.7 / S 不满足 G0.6 | Gate 0 记录照常提交;停;TEST 不生成。报告 Owner |
| ST6 | 任一次训练或评测出现非有限值 | IMPLEMENTATION_FAIL;停。报告 Owner |
| ST7 | 累计 GPU 时间超过 H = 9 小时,或下一步会超过 | 停并报告进度。GPU 时间记在 `<work>/gpu_clock.json`(跨进程累计) |
| ST8 | 设备或库版本不满足第 0 节 | BLOCKED;`formal` 在第 1 步之前停下。检查第 1 节各项 |
| ST9 | 某次运行开始时设备全名与首次记录不同 | 整批作废,BLOCKED;由 Owner 决定在设备全名一致的机器上从第 10 节第 2 步重新开始 |
| ST10 | TEST 部分超限,TEST 集合不足,或 Executor 与 data-auditor 的 L6 / L8 计数不同 | 停止;不评测 TEST;BLOCKED;报告 Owner。超限与计数不同由 `test-evaluate` 在写标记之前判定并写实验记录(第 3.8 节第 4、5 项);TEST 集合不足出现在 `test-generate` 中,由它写出并提交第 10–12 步的实验记录(上文“一般规则”;IC-50) |
| ST11 | 预检的 E > 7.875 小时 | 停止;BLOCKED;报告 Owner |
| (无停止码) | 预检中 F、L 或 A 的训练中评测 `max_memory_reserved` > 0.80 × 设备总显存(V1-I34) | 停止;预检记录连同停止提交;BLOCKED;不训练;报告 Owner(终止前自检为 FAIL,按 R2 处理) |
| (无停止码) | `test-evaluate` 写标记之前,TEST 的 QA、D1 或 D2 最大一批 > 1.5 × DEV(V1-I35) | 停止;不写标记;BLOCKED;不写实验记录;TEST 不算已开始;报告 Owner |
| ST12 | 数据、manifest、模板、候选、模型或分词器版本与冻结值不同 | 停止;BLOCKED;不得改动冻结文件来通过 |
| ST13 | 选择冻结记录提交并推送之前出现 TEST 文件 | IMPLEMENTATION_FAIL;本次 E1-V1 作废 |
| ST14 | Gate D 不通过 | 停;不运行第 6 步起的任何训练;PIPELINE_NOT_QUALIFIED |
| ST15 | MARGIN_RECORD 未提交并推送即开始第 6 步起的训练 | 代码在训练之前拒绝(BLOCKED;V1-I18),所以不会发生;若发生:IMPLEMENTATION_FAIL,Gate M 结果作废 |
| ST16 | 批准未入库即执行被批准的动作 | 代码在动作之前拒绝(BLOCKED;V1-I1);若发生:IMPLEMENTATION_FAIL,该动作的结果作废 |
| ST17 | 第 13 步的终止前核对不通过 | 不得终止机器;把缺失的数值从 `<work>` 写入入库的结果文件,重新核对(第 6 节) |
| ST18 | 保存 checkpoint 之前可用磁盘少于 2 × 6.88 GB | 停;BLOCKED;报告 Owner(不删除任何文件) |
| ST19 | 第 7 步 Gate 0 的任一条件不满足 | 停;不运行第 8 步及之后;PIPELINE_NOT_QUALIFIED;TEST 不生成 |

**TEST 路径上的特殊情况**(沿用 Pilot 手册第 4 节):`test-generate` 生成 TEST 之后推送 ST10 记录被拒,或写出 TEST 文件之后、写入 ST10 记录之前崩溃:TEST 视为已生成,禁止重跑,BLOCKED,报告 Owner。`test-evaluate` 在本进程写出标记之后的任何失败:TEST 视为已评,实验记录 BLOCKED 并提交,报告 Owner。推送被拒时代码不自动重做。

**5.3 提交**:

- 由 `run_v1.py` 自动提交并推送(`testgate.commit_paths`:只提交该步的路径,普通推送,不推送标签,核对远端分支):`results/` 下每一步的记录、每次训练的记录、ST10 记录、TEST 标记、TEST 结果与 `results/test_details/`、实验记录。每次提交前核对:本分支的检出、HEAD 等于远端最新提交、暂存区为空、有提交者身份、`push --dry-run` 通过。
- 由 Executor 手工提交(证据提交,只 `git add` 明确路径,提交前 `git diff --cached --stat` 核对,不经 code-reviewer;沿用 Pilot 手册第 5 节):`<work>/command_output/` 中的命令输出与长命令的脚本、结束标记,复制到 `metrix/e1-v1/results/command_output/`(`<名字>.sh.txt`、`<名字>.end.txt`);data-auditor 的计数文件、audit 脚本与 stdout、审查记录。时机:`formal` 结束后一次;`test-generate` 与第 3.8 节之后、第 3.9 节之前一次;`test-evaluate` 结束后一次;终止前核对之后一次。**不在 TEST 标记提交与结果提交之间提交。** 提交 TEST 相关的命令输出与 data-auditor 的 stdout 之前逐行查看,确认不含 TEST 题目、答案或文本。
- 不提交:模型权重、checkpoint(`<work>/checkpoints/`)、数据目录、`<work>/test/` 下的 TEST 文件、完整的 TEST 评测(`<work>/test_evaluations/`)。checkpoint 在 E1-V1 结束之前不删(删除需 Owner 指令)。

## 6. 终止前核对与终止机器(协议第 10 节第 13 步、第 14 节;ST17)

**早停**(Review Gate 对阶段 C 的裁决第 4 项,IC-74;解释 V1-I33):正式运行在第 12 步之前因停止条件结束时(例如 ST1、ST2、ST3、ST11、ST14、ST19,`test-generate` 的 ST10 或 ST12,`test-evaluate` 在标记之前的 ST10),协议第 14 节“协议要求报告的每个数值”读作“已执行的各步所要求报告的数值”。终止前核对在这种情形下核对:(a) 工作区干净且全部记录已推送;(b) 已执行各步对应的 `reported_values` 项存在(停止所在步骤之前各步的全部项,以及停止的命令写出的步骤记录与 run 记录,即实验记录 `Actual.records_written` 所列),并可由 data-auditor 从入库的逐单位值重算;(c) 其余的项逐条列为 `NOT_PRODUCED`,写明停止的步骤与停止码,并注明该项的步骤是停止所在的步骤(部分执行:停止的命令没有写出这份记录)还是未执行的步骤。(a)(b) 满足时结论为 `PASS_EARLY_STOP`。停止所在步骤中未写出的项怎样看待(“已执行”还是“未执行”),交 Review Gate 确认(`reports/impl/IMPL_C2_REPORT.md`);在确认之前按本段执行。只有带停止码的停止才是“因停止条件结束”:实验记录中的停止没有停止码(崩溃,或不带停止码的拒绝、提交或推送失败)时,自检结论为 `FAIL`(写明原因),Executor 报告 Owner,由 Owner 决定。下面第 1–4 项照样执行,其中的 `PASS` 在早停时读作 `PASS_EARLY_STOP`。`formal` 在第 1 步开始之前停止时(ST8、批准缺失等),仓库中没有任何记录(实验记录只写在 `<work>`),自检为 `FAIL`;Executor 把 `<work>` 中的实验记录与命令输出报告 Owner,由 Owner 决定(本手册与解释都没有为这种情形规定核对)。

1. 全部记录都已推送(全部步骤完成时:第 12 步的两份实验记录与全部结果;早停时:已写出的记录与实验记录);`run_v1.py termination-check` 的自检为 `RESULT: PASS`(结论 `PASS` 或 `PASS_EARLY_STOP`,第 3.10 节)。
2. Executor 调用 data-auditor(固定的第一句;防范对象原文),要求它在一个**新的克隆**中核对:`git clone --branch metrix-e1-v1-protocol-v1 https://github.com/leotree2020/OpenMythos.git <新目录>`(只含已推送的分支,不访问 `<work>`),用自写脚本 (1) 确认 `DATA_MANIFEST.json reported_values` 的每个文件与字段都存在(早停时:已执行各步的项,未执行的项列为 `NOT_PRODUCED`,写明停止的步骤与停止码);(2) 从入库的逐单位值独立重算全部汇总值、CI、iso 插值、匹配状态、结论词与最终状态(早停时:已执行各步的),与记录逐项比对(浮点绝对差 ≤ 1e-12,分数按精确值,整数、字符串、布尔值精确相等);D2 的对错由每题 4 个字母分数与正确选项的序号重算(第 3.9 节);报告比对项数、不一致数与清单缺项数。
   - 正式核对的文件名(都匹配冻结的 reported_values 路径 `audit/termination_check.*`):
     - 脚本 `metrix/e1-v1/audit/termination_check.formal.py`;
     - 完整 stdout `metrix/e1-v1/audit/termination_check.formal.txt`;
     - 结论 `metrix/e1-v1/audit/termination_check.formal.md`;
     - reported_values 要求的字段 `result` 所在的文件 `metrix/e1-v1/audit/termination_check.formal.json`,内容至少为 `{"result": "PASS"、"PASS_EARLY_STOP" 或 "FAIL", "compared": <比对项数>, "mismatches": <不一致数>, "missing": <清单缺项数>, "clone_head": <克隆的 HEAD>}`;早停时另有 `"not_produced": [<逐条:文件、数值、停止的步骤、停止码>]`。
   - 不用 `.log` 等会被根目录 `.gitignore` 忽略的扩展名。
   - 阶段 C 在 CPU 上用冒烟输出做过同样的演练(`reports/impl/IMPL_C_REPORT.md`,在阶段 C 的报告提交中写出)。演练的脚本 `audit/termination_check.py` 也匹配这个路径,但它不是正式核对:不得覆盖或修改它;`run_v1.py termination-check --include-auditor` 会把它算作已存在,所以正式核对是否通过只看 `termination_check.formal.json` 的 `result`。
3. 结论为 PASS 或 PASS_EARLY_STOP(`termination_check.formal.json` 的 `result` 为 `PASS` 或 `PASS_EARLY_STOP`,不一致数 0、缺项数 0):Executor 只 `git add` `audit/termination_check.formal.*` 与审查记录(提交前 `git check-ignore -v` 对这些路径应无输出),提交并推送(证据提交),报告 Owner。
4. **只有在第 3 项的提交(结论 `PASS` 或 `PASS_EARLY_STOP`)推送之后,并且 Owner 明确同意之后,才可以终止(Terminate)机器**(Review Gate 对阶段 C 的裁决第 4 项)。结论不是 PASS 或 PASS_EARLY_STOP:ST17,不得终止机器;把缺失的数值从 `<work>` 写入入库的结果文件(由 Review Gate 决定做法),重新核对。

## 7. 预计时长与费用

依据协议第 12 节的估算(`reports/authoring/compute_estimate.py` 与 `compute_estimate.txt`;输入全部是 Pilot 的入库记录);正式数值以第 2 步的预检为准。

| 项 | 估计 | 出处 |
|---|---|---|
| GPU 累计时间(第一次加载模型到 TEST 评测结束;ST7 读这个量) | **6.66 小时**:Gate D 0.40、曲线 3.60、S/Y 0.40、G0.8 0.09、TEST 2.11、预检 0.06;乘安全系数 1.2 为 7.99 小时(H = 9 小时,ST11 界限 7.875 小时)。阶段 D 补丁另加预检的三次训练中评测约 0.10 小时(第 5 节;按作废运行的 t_ev 122.6 秒) | 协议第 12 节;第 5 节 |
| 租用时长 | **约 10 小时** = GPU × 1.2 + 2 小时(环境安装、下载、CPU 数据步骤、等待 Owner 两次批准与 data-auditor 的两次核对);另加写 TEST 标记之前在 CPU 上核对 checkpoint 的约 25–30 分钟(最坏约 50 分钟;第 3.9 节),合计约 10.5 小时;逐次人工批准时等待更长,按实际计 | 协议第 12 节;第 3.9 节 |
| GPU 费用(每小时 2.14 美元,Owner 阶段 C 消息第 13(c) 项) | 按 GPU 时间约 6.66 × 2.14 ≈ 14.3 美元(乘 1.2 为 17.1 美元);按租用时长约 10.5 × 2.14 ≈ **22.5 美元**(checkpoint 核对的最坏情形约 10.85 小时,约 23.2 美元) | 协议第 12 节;第 3.9 节 |
| 磁盘费用 | 600 GB Container disk 按 Runpod 当时公布的 Container disk 单价计:费用 = 600 GB × 单价(美元 / GB / 小时;平台按月公布时 ÷ 730)× 租用小时数。本手册不写死单价;Owner 在租用页面确认单价,并据此确认余额(第 1 节) | — |
| 合计 | 约 22.5 美元 + 磁盘费用;余额按此另留余量(例如再加 50%,覆盖等待批准的时间与 ST 停止后的报告时间) | — |

预检之后,以 `results/preflight_record.json` 的 `preflight.estimate_hours` 为准(E 不乘安全系数;E > 7.875 小时即 ST11);实际 GPU 时间记在 `<work>/gpu_clock.json`。
