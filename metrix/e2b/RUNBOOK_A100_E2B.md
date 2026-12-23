# METRIX · E2B · A100 操作手册(RUNBOOK_A100_E2B.md)

依据:原消息 C 部分第 6 项(`tasks/E2B_THREE_IN_ONE_OWNER_MESSAGE.md`;经停点 1 的裁决与继续任务 `tasks/E2B_STOP1_RULING_OWNER_MESSAGE.md` 修改;两者的批准原文入库为 `approvals/01_implementation_task_order.md`);协议 E2B(`METRIX_E2B_PROTOCOL.md`,冻结提交 `89c64b089e7917541cfb36f6dc6daad5dfad1f1d`,`PROTOCOL_FROZEN`)第 0、6、11.2、12、13、14、16 节及其沿用的 METRIX-E2 与 v1b 条文(METRIX-E2 冻结提交 `5d9cd85cc5c48da42571060f4b583b65f3584b1f`,v1b 冻结提交 `cad9de8e594c400083cabffcd99830c94b81f486`)。底本:`metrix/e2/RUNBOOK_A100_E2.md`(提交 `45a0c52` 中的版本,下称“E2 手册”;本手册按 E2B 改写,E2 手册不改;逐行的差异见 `reports/impl/runbook_diff_vs_e2.txt`);E2 手册的底本是 `metrix/e1-v1b/RUNBOOK_A100_V1B.md`(下称“v1b 手册”)。v1 正式运行指令中 Review Gate 的裁决 R1–R9 对 E2B 仍适用的各条,逐条写在第 5.6 节。

路径约定:本手册中不带前缀的相对路径(`results/`、`approvals/`、`audit/`、`gpu_trial/`、`reports/`、`reviews/`、`tasks/`、`src/`、`tests/`)都在 `metrix/e2b/` 下;METRIX-E2 的文件写全路径 `metrix/e2/…`。

本手册只写怎样执行。门槛、超参、种子、哈希一律由代码从冻结文件读取(`frozen_e2.load`、`contract_e2`;模块名沿用 METRIX-E2 的,读的是 `metrix/e2b/` 的冻结文件);手册中出现的哈希只用于人工核对,出现的数值都注明出处。

**开始之前的五个前提**(任一不满足就不租卡):

1. **Owner 对租卡与 H 的批准已入库并推送**(事件 `gpu_rental`,第 4 节;协议第 16 节)。H = 12.0 小时(协议第 13、15 节;ST7 = 12.0 小时,ST11 界限 10.5 小时)。`gpu-trial` 与 `formal` 都在开始时核对(`pipeline.formal_approvals`),没有即拒绝。序号接着已有的最大序号(实现阶段:`01_implementation_task_order.md`;租卡的批准为 `02_gpu_rental.md`)。
2. **没有 PENDING 的解释**。`src/metrix_e2b/interpretations.py` 中实现阶段登记的 E2B-I1–E2B-I6 都是 PENDING(原消息 C 部分第 3 项),须由 Review Gate 裁决并在 CPU 环境中改为 ACCEPTED、提交推送(租用的机器上不改代码,下一段)。v1、v1b 与 METRIX-E2 的各条解释对 E2B 是否仍适用,逐条写在同一文件的 `E2B_APPLICABILITY`:适用的沿用其 ACCEPTED;E2-I1、E2-I2、E2-I4、E2-I6、E2-I10 不再适用,分别由 E2B-I1、E2B-I3、E2B-I2、E2B-I4、E2B-I5 取代。有 PENDING 的解释时,TEST 的两条命令(`test-generate`、`test-evaluate`)一律拒绝(`testgate.authorize`、`testgate.verify`、`leakage.verify_authorization`;CPU 环境中的拒绝输出 `reports/impl/wc1_test_refusal.txt`);`gpu-trial` 与 `formal` 不检查这一点。没有裁决就租卡,`formal` 跑完之后 TEST 必然被拒绝。第 3.1 节的核对命令打印 `pending: None` 才继续。
3. **分支设置**:`metrix-e2`(E2B 与 METRIX-E2 用同一分支)须禁止 force push、禁止删除、允许直接推送(与 v1、v1b、METRIX-E2 相同)。TEST 闸门的“只评一次”以远端分支不丢提交为前提。2026-12-07 的查询(`reports/impl/runbook_checks.txt`):`metrix-e2` 有仓库规则集 28279713 的两条规则(`deletion`、`non_fast_forward`),满足。Executor 在第 3.1 节之前再查一次(同一命令,在 CPU 环境);规则不在时停下报告 Owner。Executor 不改仓库设置。
4. **冻结标签**:Owner 推送标签 `metrix-e2b-frozen`,指向冻结提交 `89c64b089e7917541cfb36f6dc6daad5dfad1f1d`。2026-12-07 的查询(`reports/impl/runbook_checks.txt`):标签尚未推送。在任一能推送的克隆中粘贴下面这一行(冻结报告 `reports/FREEZE_REPORT.md` 中的同一行;只含 ASCII 字符),最后一行应为 `89c64b089e7917541cfb36f6dc6daad5dfad1f1d	refs/tags/metrix-e2b-frozen`:

   ```bash
   git fetch origin metrix-e2 && git tag metrix-e2b-frozen 89c64b089e7917541cfb36f6dc6daad5dfad1f1d && git push origin metrix-e2b-frozen && git ls-remote origin refs/tags/metrix-e2b-frozen
   ```

   代码按冻结提交的完整 hash 读冻结文件(ST12 (2)),不读标签;标签是 Owner 的记录,第 3.0 节 (2b) 与第 3.1 节核对。
5. **CPU 环境中已完成的准备**:依赖锁定(沿用 `metrix/e1-v1b/requirements.lock`,协议第 0 节)、输入文件的哈希、数据生成与参考哈希、冒烟测试(`run_e2b.py smoke`:段 T、段 1–8、TEST 命令的拒绝、合成的 TEST 阶段(含被排除的 D1 TEST 窗口)与自检)、`run_e2b.py gpu-trial --smoke`、场景测试与相等性测试(含原消息 C 部分第 4 项 (1)–(6):三种转换、COARSE_JUMP 及其三种后果、逐元素相等、有无逐步检查的 `torch.equal`、SB2 重放、METRIX-E2 F-stage1-202 重放)、终止前核对的两次演练(正常结束;COARSE_JUMP 触发的 ST23),都已在 CPU 环境完成(实现阶段的报告 `reports/IMPL_REPORT.md`,原始输出 `reports/impl/`)。

**与 metrix/CLAUDE.md 的关系**:A100 上的依赖安装、输入与权重下载属于正式流程;“租卡后只跑正式流程”指不在租用的机器上开发、调试或试跑(v1、v1b、E2 手册开头的读法,沿用)。协议第 12 节段 T 的 GPU 试跑是协议规定的一步(不属于正式运行,但在正式运行之前、在同一台机器上必须执行),不是这里所说的“试跑”。在租用的机器上只执行本手册的命令:不改代码、不改冻结内容;出现问题时停下,报告 Owner(第 5 节总则)。`run_e2b.py smoke` 与 `run_e2b.py gpu-trial --smoke` 只在 CPU 环境、正式运行之前运行,不在租用的机器上运行。

---

## 1. 机器与平台

**只租满足下表的机器**;开机后的第一件事是 Owner 运行 `metrix/e1-v1b/scripts/owner_setup_a100.sh`(第 3.0 节;沿用 v1b 的脚本,不改),它打印 `nvidia-smi` 与 `df -h /`,CUDA Version < 13.0 或根分区可用空间 < 300 GB 时以非 0 退出并用中文说明。任一项不满足即停止、退租,报告 Owner(不装驱动、不换 CUDA 构建)。

| 项 | 要求 | 检查 |
|---|---|---|
| GPU | 单张 NVIDIA A100 80GB,**PCIe 或 SXM4**(协议第 13 节沿用 v1b 第 12 节):`torch.cuda.get_device_name(0)` 以 `NVIDIA A100` 开头且 `total_memory ≥ 79 × 2^30` 字节(ST8) | `nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv` |
| 驱动 | `nvidia-smi` 右上角 “CUDA Version” ≥ 13.0(`requirements.lock` 中 torch 2.11.0 的 Linux wheel 基于 CUDA 13.0,由 wheel 提供运行库) | `owner_setup_a100.sh`;安装后 `torch.version.cuda` 为 `13.0`、`torch.cuda.is_available()` 为 True |
| 磁盘 | 根分区 `/` 可用 **≥ 300 GB**(`owner_setup_a100.sh` 的判定,不改)。协议第 13 节:完整 checkpoint 最多 25 个(正式运行 21 个、预检 1 个、试跑 3 个),每个 6.88 GB,共 172.0 GB,**建议租用 ≥ 250 GB**(只是建议,不是门槛);另有模型约 4.1 GB、venv 约 6 GB、数据与 TEST 文件。脚本的 300 GB 比协议的建议更严,以脚本为准;租用时 **Container disk ≥ 350 GB**(下文 Runpod 的做法)。`<work>`、`<inputs>`、venv 都放在根分区的 `/root/metrix-run/` 下。每次保存 checkpoint 之前代码检查可用空间 ≥ 2 × 6.88 GB(ST18) | `df -h /` |
| 内存 | ≥ 64 GB(写 TEST 标记之前在 CPU 上逐个读入 checkpoint 并重算 `state_sha256`,第 3.11 节) | `free -g` |
| 系统 | Linux x86_64,glibc ≥ 2.28 | `ldd --version` |
| Python | CPython 3.13.18(`metrix/e1-v1b/requirements.lock` 第 2 行)。没有这个版本或不能建 venv 时按第 3.2 节的 3.2a 用 uv 0.13.10 安装;装不到即停下报告 Owner | `python3.13 --version` |
| 网络 | github.com(克隆、推送)、raw.githubusercontent.com(下载开机脚本)、huggingface.co(分词器、parquet、模型)、pypi.org / files.pythonhosted.org(依赖)、claude.ai(安装 Claude Code) | — |
| Git | 非浅克隆;能向 `leotree2020/OpenMythos` 的 `metrix-e2` 直接(快进)推送的凭据;提交者身份 | `git config user.name; git config user.email` |
| 终端 | 长命令在 `tmux` 中运行(SSH 断开时前台进程收到 SIGHUP) | `tmux -V` |
| 同一台机器 | GPU 试跑(段 T)与正式运行(段 1–8、TEST)在同一台机器上:第 1 步之前核对设备全名与主机名都等于最近一次通过的试跑记录(协议第 12 节段 1 沿用 v1b 第 10 节第 1 步;`pipeline.require_trial_machine`);设备全名在第 1 步写入 `<work>/device_ledger.json` 与 `results/step1_record.json`,此后每次训练或评测开始时比对(ST9,整批作废) | — |

**Runpod 的做法**(沿用 v1b 手册第 1 节):

- 模板选 `nvidia-smi` 显示 CUDA ≥ 13.0 的镜像;开机后以 `owner_setup_a100.sh` 打印的 `nvidia-smi` 为准。
- **只用 Container disk,不加 Volume**;**Container disk ≥ 350 GB**(要求,不是建议;METRIX-E2 的 Owner 消息 `metrix/e2/tasks/E2_IMPL_RULING_OWNER_MESSAGE.md` C 部分第 5 项,E2B 沿用):镜像本身也占用根分区,350 GB 使根分区可用 ≥ 300 GB(`owner_setup_a100.sh` 以 `df` 测得的可用空间为准,按 10^9 字节计 GB;< 300 GB 时以非 0 退出,即停止、退租)。E2B 的 checkpoint 个数与 METRIX-E2 相同(协议第 13 节:最多 25 个,172.0 GB;建议 ≥ 250 GB),所以要求不变。
- **运行期间不得 Stop**:Stop 会丢弃 Container disk 上的全部内容(checkpoint、`device_ledger.json`、`gpu_clock.json`、TEST 文件),也可能换到另一张卡或另一个主机名(ST9;第 1 步的“同一台机器”核对)。从开机到第 13 步的终止前核对通过并推送,机器一直运行;等待 Owner 批准的时间也计费(第 7 节)。
- **账户余额须足够支付全程**(第 7 节),另留余量:余额耗尽时平台会停止机器,后果同 Stop。
- 终止(Terminate)只在第 6 节的条件满足之后,由 Owner 执行。

**在 A100 主机上运行 Claude Code**:Executor(Claude Code)在 A100 主机上从仓库根目录(`owner_setup_a100.sh` 克隆的 `~/OpenMythos/`)、**在 `metrix-e2` 的检出上**启动(脚本检出的是 v1b 的分支,第 3.0 节的 (2b) 换成 `metrix-e2`),使 `CLAUDE.md`、`metrix/CLAUDE.md` 与 `.claude/agents/code-reviewer.md`、`.claude/agents/data-auditor.md` 在会话开始时加载。

- 前提:`owner_setup_a100.sh` 已安装 Claude Code;Owner 已按第 3.0 节设置 git 身份与推送凭据、换到 `metrix-e2`,并登录 Claude Code。
- 顺序:Owner 在 `tmux new -s metrix` 的会话中 `cd ~/OpenMythos`,启动 Claude Code(`claude`)。在别的目录或分支上启动的,退出后按此重启。
- 启动后 Executor 核对并追加到 `env.txt`(第 3.0 节):`pwd` 与 `git rev-parse --show-toplevel` 相同,`git branch --show-current` 为 `metrix-e2`,`ls .claude/agents/` 列出两个文件,两个 agent 的 tools 行与仓库文件 frontmatter 相同。每次调用审查 subagent 前仍按 metrix/CLAUDE.md 第 5 节第 6 条比对,调用文字第一句用固定句。
- 每次命令调用都以 `source ~/metrix-vars.sh && cd "$REPO" && ` 开头(不依赖上一条命令的 shell 状态)。
- 长命令按 v1b 手册第 1 节的做法在 tmux 的单独窗口中运行:每条一个窗口名、一个脚本 `$WORK/command_output/<窗口名>.sh`(第一行 `set -o pipefail; source ~/metrix-vars.sh && cd "$REPO" || exit 1`)、一个结束标记 `<窗口名>.end`(`echo exit=$? >> …`);`.end` 出现且退出码为本手册写明的预期值(R5,第 5.6 节)、本手册写明的核对通过,才发送下一条。每条长命令只发送一次;是否重发由 Owner 决定(第 5 节总则)。本手册的长命令:`s3_2a`、`s3_2`、`s3_4_data`、`s3_4_config`、`s3_4_model`、`gpu_trial`、`formal`、`test_generate`、`test_evaluate`。

## 2. 需要下载的输入及其哈希

E2B 的外部输入与 METRIX-E2、v1b 相同(协议第 0 节:模型与输入约定、依赖沿用 v1b 第 0 节;复用的 v1b 冻结值以 v1b 冻结提交下的三个复制的 JSON 为准)。前 9 项是冻结值,由代码核对:第 3.4 节的 `metrix_e2b.data fetch` 下载后逐个核对,GPU 试跑的数据生成(段 T)、第 1 步的生成与之后每一步开始时的 ST12 再核对;不一致即 ST12 BLOCKED(试跑中为 ST20)。MMLU 的 TEST parquet 在第 10 步之前只求整个文件的 sha256、读文件尾的行数;`eval_sets.jsonl` 中 `split == "test"` 的行在第 10 步之前只按行首字节计数,不解码(协议第 0 节“读取 TEST 数据”的定义)。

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
| 模型 `config.json` | `<inputs>/qwen_model/` | `1ddb5b89ebc90dcb417a45c213d818577e65976454d29385c8f6140771d95197` | 不是冻结值;代码核对下载元数据中的 revision(`models.check_model_dir`);值取自 v1b 手册第 2 节 |
| 模型 `model-00001-of-00002.safetensors` | 同上 | `169ad53ec313c3a34b06c0809216e4fc072cce444a5d4ff2b59690d064130ed5` | 不是冻结值;代码核对下载元数据中的 revision;值取自 v1b 手册第 2 节 |
| 模型 `model-00002-of-00002.safetensors` | 同上 | `912becff8d60672aa8628ef08c05898d9adf17c2ad4ae3caf99b065622fdeff9` | 同上 |

下载后与上表不同:停下报告 Owner,不运行。

## 3. 执行命令

`<work>`、`<inputs>` 都在仓库之外(`run_e2b.py` 拒绝仓库内的 `--work`)。**一次执行(从 `gpu-trial` 到终止前核对)只用这一个克隆、这一个 `<work>`**:GPU 试跑写在 `<work>/gpu_trial/`,正式运行写在 `<work>` 的其余位置。每条命令的完整输出用 `tee` 保存在 `<work>/command_output/` 下(文件名带开始时间;`env.txt`、`fetch.txt` 只追加),在第 5.5 节的时机提交。

### 3.0 机器(Owner;第 1 节)

**(a) 一行开机命令。** Owner 在新开的机器的终端中粘贴一次下面这一行(只含 ASCII 字符)。它与 v1b 手册第 3.0 节的一行相同:从 v1b 的分支下载 `metrix/e1-v1b/scripts/owner_setup_a100.sh`(脚本不改;`metrix-e2` 上的同一路径是同一个文件,git blob `3b6f27d4af1d88fac48d63dbf9d45d0ae8ac6e60`,2026-12-07 核对,`reports/impl/runbook_checks.txt`),打印它的 sha256,再以 `bash owner_setup_a100.sh` 作为文件运行。

```bash
cd ~ && { command -v curl >/dev/null 2>&1 || { apt-get update -y && apt-get install -y --no-install-recommends ca-certificates curl; }; } && curl -fsSL -o owner_setup_a100.sh https://raw.githubusercontent.com/leotree2020/OpenMythos/metrix-e1-v1b-protocol-v1/metrix/e1-v1b/scripts/owner_setup_a100.sh && sha256sum owner_setup_a100.sh && bash owner_setup_a100.sh
```

不要把脚本的全文粘贴进终端(v1b 手册第 3.0 节的理由:readline 在非 UTF-8 的 locale 下可能把中文的字节当作编辑键)。交给 Owner 粘贴的命令都只含 ASCII 字符。脚本依次:安装 tmux、git、curl(已有的不装);打印 `nvidia-smi` 与 `df -h /`;**CUDA Version < 13.0 或根分区可用空间 < 300 GB 时以非 0 退出并用中文说明**(此时停止、退租、报告 Owner);非浅克隆仓库到 `~/OpenMythos` 并检出 **v1b 的分支** `metrix-e1-v1b-protocol-v1`(脚本写死的分支;下面的 (2b) 换成 `metrix-e2`);把 `~/.local/bin` 写入 `~/.bashrc` 的 PATH;安装 Claude Code。脚本以 0 退出、最后一行为 `owner_setup_a100.sh: 完成` 才继续。

**(b) 脚本结束后 Owner 依次粘贴的命令。** 脚本末尾打印四组命令 (1)–(4) 与一行说明 (5)。与 E2 手册相同,在 (2) 与 (3) 之间加一组 (2b),共六次粘贴;上一次结束之后再粘贴下一次。

(1) git 身份与凭据缓存。**脚本打印的这一组含尖括号的占位,不要粘贴它;粘贴下面这一块**(身份由原消息 C 部分第 6 项给定:user.name `leotree2020`,user.email `useki303@gmail.com`;只含 ASCII 字符):

```bash
cd ~/OpenMythos
git config user.name "leotree2020"
git config user.email "useki303@gmail.com"
git config --global credential.helper 'cache --timeout=604800'
```

(2) 推送凭据(脚本打印的原文,单独一行;它对 v1b 的分支做 `--dry-run`,不推送任何东西,只为在提示处输入并缓存凭据):

```bash
git push --dry-run origin metrix-e1-v1b-protocol-v1
```

提示 Username 时输入 GitHub 用户名;提示 Password 时粘贴对 `leotree2020/OpenMythos` 有 Contents 写权限的 personal access token(屏幕上不显示)。最后一行应为 `Everything up-to-date`,且没有 error。

(2b) **换成 `metrix-e2` 分支**(本手册的命令,不在脚本中;E2 手册加的一组,沿用;E2B 与 METRIX-E2 用同一分支)。先粘贴这一块:

```bash
cd ~/OpenMythos
git fetch origin metrix-e2
git checkout metrix-e2
git branch --show-current
git rev-parse HEAD
git ls-remote origin refs/tags/metrix-e2b-frozen
```

预期:`git checkout` 打印 `branch 'metrix-e2' set up to track 'origin/metrix-e2'.` 与 `Switched to a new branch 'metrix-e2'`;`git branch --show-current` 打印 `metrix-e2`;`git ls-remote` 打印 `89c64b089e7917541cfb36f6dc6daad5dfad1f1d	refs/tags/metrix-e2b-frozen`(开头前提第 4 项;没有这一行或 hash 不同:停下报告)。然后**单独一行**粘贴:

```bash
git push --dry-run origin metrix-e2
```

预期最后一行为 `Everything up-to-date`,且没有 error(凭据已在 (2) 缓存,一般不再提示;若再提示,按 (2) 输入)。

(3) 进入 tmux(脚本打印的原文):

```bash
source ~/.bashrc
tmux new -s metrix
```

(4) 在 tmux 中启动 Claude Code(脚本打印的原文;第一次启动时按提示登录):

```bash
cd ~/OpenMythos && claude
```

(5) 脚本最后一行说明写的是「RUNBOOK_A100_V1B.md」:E2B 不用它。把本次的运行指令交给 Claude Code(Executor),从**本手册**第 3.0 节 (c) 的变量文件与第 3.1 节的核对开始。

**(c) 变量文件与环境记录**(Owner 或 Executor,在 Claude Code 启动之后;只含 ASCII 字符,可整块粘贴):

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
{ date -u; sha256sum ~/owner_setup_a100.sh "$REPO/metrix/e1-v1b/scripts/owner_setup_a100.sh"; git -C "$REPO" branch --show-current; } 2>&1 | tee -a "$E"
```

核对:CUDA Version >= 13.0、NVIDIA A100 80GB(PCIe 或 SXM4)、glibc >= 2.28、根分区可用 >= 300 GB、内存 >= 64 GB;下载的脚本与克隆中的脚本 sha256 相同;分支为 `metrix-e2`。

`~` 不是 `/root` 时,把 `REPO` 与三个目录改为该用户主目录下的相应路径(路径不含空格),其余不变。

### 3.1 仓库与身份(Executor 核对)

```bash
cd "$REPO"
{ date -u; git rev-parse HEAD; git branch --show-current; git config user.name; git config user.email; git ls-remote origin refs/tags/metrix-e2b-frozen; git push --dry-run origin metrix-e2; } 2>&1 | tee -a "$E"
#     没有 PENDING 的解释(开头第 2 项):interpretations.py 只导入 interpretations_v1b.py,两者都不导入别的模块,用系统的 python3 即可;输出必须是 "pending: None"
{ date -u; PYTHONPATH=metrix/e2b/src python3 -c "from metrix_e2b import interpretations as I; print('pending:', I.pending_problem())"; } 2>&1 | tee -a "$E"
```

`git config user.name` 不是 `leotree2020`、`git config user.email` 不是 `useki303@gmail.com`、`git push --dry-run` 失败(凭据或权限)、标签不是 `89c64b089e7917541cfb36f6dc6daad5dfad1f1d`、或 `pending:` 后面不是 `None`:停下报告 Owner。(实现阶段结束时的输出为 `pending: interpretations not yet ruled by Review Gate: E2B-I1, E2B-I2, E2B-I3, E2B-I4, E2B-I5, E2B-I6`,`reports/impl/wc1_test_refusal.txt`;Review Gate 裁决并落入代码之后应为 `pending: None`。)

### 3.2 Python 与依赖(只用 v1b 的 requirements.lock;pip 固定为 26.3)

与 v1b 手册第 3.2 节相同(协议第 0 节:依赖锁定沿用 v1b 的 `requirements.lock`;E2B 没有自己的锁定文件)。两条长命令,依次发送。

```bash
# 3.2a 长命令 s3_2a:主机没有 CPython 3.13.18,或有而不能建 venv(缺 ensurepip)时,用 uv 0.13.10 安装这个精确版本
#      (v1b 手册第 3.2 节的 3.2a,原样沿用)。UV_* 变量只记名字,不记值(env.txt 会提交)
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
{ date -u; $PY -c "import torch, transformers, socket; print(torch.__version__, torch.version.cuda, torch.cuda.is_available(), torch.cuda.get_device_name(0), torch.cuda.get_device_properties(0).total_memory, transformers.__version__, socket.gethostname())"; } 2>&1 | tee -a "$E"
```

预期:torch `2.11.0`、CUDA `13.0`、`True`、以 `NVIDIA A100` 开头的设备名、≥ 84,825,604,096(79 × 2^30)字节、transformers `5.22.2`。

### 3.4 下载:三条长命令,依次发送

```bash
# 长命令 s3_4_data(分词器、parcae 分词器、锚文本 parquet、MMLU 的两个 parquet;逐个核对冻结哈希)
{ date -u; PYTHONPATH=metrix/e2b/src $PY -m metrix_e2b.data fetch --inputs "$INPUTS"; } 2>&1 | tee -a "$WORK/command_output/fetch.txt"
# 长命令 s3_4_config(模型的 config.json,不是权重)
{ date -u; PYTHONPATH=metrix/e2b/src $PY -m metrix_e2b.models fetch-config --inputs "$INPUTS"; } 2>&1 | tee -a "$WORK/command_output/fetch.txt"
# 长命令 s3_4_model(权重;先做 ST8 设备检查,不是 A100 即拒绝)
{ date -u; PYTHONPATH=metrix/e2b/src $PY -m metrix_e2b.models fetch-model --inputs "$INPUTS"; } 2>&1 | tee -a "$WORK/command_output/fetch.txt"
```

每条的预期:`.end` 为 `exit=0`,最后一行 `RESULT: PASS`。

### 3.5 批准 `gpu_rental` 已入库(第 4 节;只读核对)

```bash
PYTHONPATH=metrix/e2b/src $PY -m metrix_e2b.approvals check --event gpu_rental 2>&1 | tee -a "$E"
#     预期:一行 "approval of gpu_rental: metrix/e2b/approvals/02_gpu_rental.md (conditions hold: 0)"(租卡的批准不带条件;序号以入库的文件名为准),最后一行 RESULT: PASS
```

### 3.6 段 T:GPU 试跑(协议第 12 节段 T;不属于正式运行)。长命令 `gpu_trial`

```bash
$PY metrix/e2b/run_e2b.py gpu-trial --inputs "$INPUTS" --work "$WORK" 2>&1 | tee "$WORK/command_output/gpu_trial_$(date -u +%Y%m%dT%H%M%SZ).txt"
```

`gpu-trial` 依次(`pipeline.run_gpu_trial_command`、`run_gpu_trial`):代码已提交;HEAD 中没有第 1 步记录(试跑在第 1 步之前);已推送的 `gpu_rental` 批准(没有即拒绝),已推送的 `plan_change` 批准即拒绝;ST8;**同一台机器只试跑一次**(`trial_target`:`gpu_trial/` 下已提交的一份试跑记录的设备全名与主机名都等于本机时拒绝,不论那次的结论;第一次写 `gpu_trial/`,换机器后的第 n 次重做写 `gpu_trial/redo_<nn>/`,须有 n 份已推送的 `gpu_trial_redo` 批准,第 3.6a 节);`<work>/gpu_trial/` 已有试跑时拒绝。然后(协议第 12 节段 T;解释 E2B-I5):把非 TEST 文件生成到 `<work>/gpu_trial/data/` 并核对参考哈希;种子 909;**检查**:下面写“检查”的 7 个训练部分(F 的阶段 1、F-seq、F-rep4、F-rep1、F-cons 的阶段 3、A 的阶段 1 与阶段 2)都在第 6、12 步粗检(两批各一组),并在第 7–11 步强制做目标批的逐步检查(不论值;不参与任何判定;试跑没有 s\*,所以没有另一批的打分);Z 只在第 6、12 步粗检。内容:F 阶段 1 训练 12 步(检查;第 12 步强制保存 + 完整 DEV 评测);同一阶段 1 从新加载的 base 再训练 12 步(不检查),核对 E1(`state_sha256` 相同:有粗检与逐步检查的训练与无检查的训练逐位相同);从阶段 1 checkpoint 重载(E2)后,F-seq、F-rep4、F-rep1 的阶段 2(检查)与 Z(learning rate 0;第 6、12 步粗检;核对第 8 节 (i)(ii):每批一组与试跑 F 阶段 1 第 12 步粗检的同一批比较)各 12 步;F-seq 的试跑终点强制保存 + 完整 DEV 评测;从它重载后 F-cons 的阶段 3 训练 12 步(检查);A 的阶段 1 训练 12 步(检查;强制保存 + 完整 DEV 评测)、重载后 A 的阶段 2 训练 12 步(检查);base 上的 RAG DEV 评测;重载 F-seq 的试跑终点,按 TEST 评测的代码路径评测一次(DEV 文件代替 TEST 文件,不写 TEST 标记,不经 TEST 闸门);每一部分记录 `max_memory_allocated`、`max_memory_reserved` 与秒数,每次检查是单独的一部分,名为 `coarse check` 或 `per-step check`(两种检查的显存与秒数分别记录;裁决消息 A 部分第 5 项 d;`metrix/CLAUDE.md` 第 12 节第 3 条)。试跑有自己的 GPU 时钟 `<work>/gpu_trial/gpu_clock.json`,不计入 H;每一部分开始之前按已用 GPU 秒预判是否会超过 0.5 小时。估计(推算,不是实测;协议第 13 节):0.442 小时(两种检查 × 1.15 时 0.464 小时);以 METRIX-E2 试跑的实测 1,082.1 秒加 35 次逐步检查为 0.379 小时;协议的计数是 5 次加载、7 次重载,代码实际做 7 次与 8 次(试跑记录 `gpu_trial/trial_record.json` 的 `parts` 中 `base load` 与 `reload` 的个数;冒烟仓库 `reports/impl/wc1_smoke/smoke_repo.bundle` 中的试跑记录为 7 与 8),计入多出的 30.7 秒后约 0.450 小时(两种检查 × 1.15 时 0.473 小时),仍在 0.5 小时之内;都是推算。

判定(ST20):任一部分 `max_memory_reserved` > 0.80 × 总显存、任何异常或非有限值、重载后 `state_sha256` 不同(E2)、E1 不相等、Z 的条件不满足、试跑数据的哈希不等于参考哈希、或试跑的 GPU 时间将超过 0.5 小时。不论结论,`gpu_trial/trial_record.json` 与 `gpu_trial/gpu_clock.json` 都提交并推送(证据,不进 `results/`,不作任何结论的证据)。

- 预期:`.end` 为 `exit=0`,倒数第二行 `gpu-trial: PASS`,最后一行 `RESULT: PASS` → 不需要等待 Owner,Executor 发送第 3.7 节的 `formal`(协议第 12 节在段 T 与段 1 之间没有停点;Executor 在下一次给 Owner 的报告中列出试跑的每部分显存与秒数(粗检与逐步检查分开列)、设备全名、主机名与试跑 GPU 秒数)。
- `gpu-trial: BLOCKED`、`RESULT: FAIL`(`exit=1`):**停点 T**(第 8 节)。不开始正式运行;**不得在同一台机器上重做试跑**(代码拒绝)。报告 Owner:试跑记录的 `decision.problems`、各部分显存与秒数。

每一部分的 `memory` 有三个字段:`max_memory_allocated`、`max_memory_reserved`,以及 METRIX-E2 试跑显存补丁加的 `memory_reserved_at_start`(峰值计数器重置之后、部分开始时的 `memory_reserved`)。第三个字段只作记录;ST20 的显存判定只读 `max_memory_reserved`,界限是 0.80 × 总显存。

#### 3.6a 第一次试跑;试跑被 BLOCKED 之后在新机器上重做

**第一次试跑不需要 `gpu_trial_redo` 的批准**(原消息 C 部分第 6 项)。`trial_target` 只读 `metrix/e2b/gpu_trial/` 下已提交的试跑记录(`record.GPU_TRIAL_REL`)。现在仓库中没有任何 E2B 的试跑记录(`git ls-files metrix/e2b/gpu_trial` 为空,`reports/impl/runbook_checks.txt`),所以第一次试跑把记录写到 `gpu_trial/`(`trial_record.json`、`gpu_clock.json`;记录的 `redo` 为 null),只需第 3.5 节的 `gpu_rental`(测试:`tests/test_trial_memory.py::test_first_e2b_trial_needs_no_redo_approval`)。METRIX-E2 的试跑记录(`metrix/e2/gpu_trial/trial_record.json`(BLOCKED,主机 `24561603b642`)与 `metrix/e2/gpu_trial/redo_01/`)E2B 的代码不读,它们不限制 E2B 在哪台机器上试跑。

**E2B 的试跑被 BLOCKED 之后重做的步骤**(METRIX-E2 手册第 3.6a 节的步骤,改为 E2B 的路径):

1. **(Owner)换机器。** 退掉原机器,按第 1 节另租一台。新机器的**主机名必须不同于被 BLOCKED 的那次试跑记录中的主机名**(`gpu_trial/trial_record.json` 的 `device.hostname`);设备全名可以相同。容器平台的主机名通常是容器 ID,新开的 pod 就有新的主机名。第 3.0 节 (c) 的环境记录打印 `hostname`,在那里核对。主机名相同时 `gpu-trial` 拒绝(BLOCKED),不试跑。
2. **(Owner)批准。** 把重做 GPU 试跑的批准作为一条消息发给 Executor。
3. **(Executor)批准入库。** 按第 4 节与 `approvals/TEMPLATE.md` 写 `metrix/e2b/approvals/<序号>_gpu_trial_redo.md`,序号接着 `metrix/e2b/approvals/` 中已有的最大序号(第 4 节)。
   - 第一行是 `# <序号>_gpu_trial_redo`。
   - 表中五行:序号;事件 `gpu_trial_redo`;收到时间 UTC;收到时间 JST(UTC + 9 小时);`| 条件 | 无 |`。不带条件代码块。
   - 两行 `=====` 之间是 Owner 消息的原文。
   - 只 `git add` 这一个文件,作为证据提交并推送。
   - 核对(在 A100 主机上,第 3.2 节之后):

     ```bash
     PYTHONPATH=metrix/e2b/src $PY -m metrix_e2b.approvals check --event gpu_trial_redo 2>&1 | tee -a "$E"
     ```

     最后一行应为 `RESULT: PASS`。
   - 若在新机器的克隆以外提交,新机器上先 `git pull --ff-only`,使 HEAD 等于远端最新提交。
4. **(Owner、Executor)准备新机器。** 第 3.0–3.5 节在新机器上全部重做:克隆、变量文件、环境、依赖、下载与哈希核对、`gpu_rental` 的核对。然后发送第 3.6 节的 `gpu_trial` 长命令;命令本身不变。
   - 第一次重做:已有的记录(另一台机器)有 1 份,已推送的 `gpu_trial_redo` 批准有 1 份,所以 `trial_target` 把这次的记录写到 `gpu_trial/redo_01/`(`trial_record.json`、`gpu_clock.json`;记录的 `redo` 为 1)。
   - 第 n 次重做需要 n 份已推送的 `gpu_trial_redo` 批准,写到 `gpu_trial/redo_<nn>/`。批准不足时拒绝(BLOCKED),不试跑。
5. **判定与之后。** 判定同第 3.6 节。
   - PASS:在**同一台机器**上发送第 3.7 节的 `formal`。第 1 步之前,`require_trial_machine` 核对本机与最后一份 PASS 的试跑记录的设备全名、主机名都相同。
   - 又是 BLOCKED:回到停点 T。

### 3.7 段 1–8:第 1–9 步。长命令 `formal`

```bash
$PY metrix/e2b/run_e2b.py formal --inputs "$INPUTS" --work "$WORK" 2>&1 | tee "$WORK/command_output/formal_$(date -u +%Y%m%dT%H%M%SZ).txt"
```

`formal` 依次执行(`pipeline.run_formal`、`segments_1_to_8`):代码已提交;连续性检查(HEAD 中已有第 1 步记录即拒绝:formal 只跑一次);已推送的 `gpu_rental` 批准,已推送的 `plan_change` 即拒绝;设备检查(ST8)→

| 段 | 步 | 内容(停止条件) | 段末提交并推送 |
|---|---|---|---|
| 1 | 1–3 | 第 1 步:设备全名与主机名等于最近一次通过的试跑记录(不同即不执行本步,BLOCKED,见第 5.4 节),设备全名的首次记录(ST9);在 CPU 上生成非 TEST 文件并核对参考哈希(ST12);L1–L8 的 DEV 部分(ST1)。第 2 步:预检(第 5.2 节;ST11 界限 10.5 小时;显存判定)。第 3 步:N 的完整 DEV 评测与 TRAIN 闭卷,PN(ST2);RAG 的 DEV 评测 | `results/step1_record.json`、`preflight_record.json`、`n_dev_record.json`、`rag_dev_record.json` 与 `results/gpu_clock.json`、`results/device_ledger.json` 的副本 |
| 2 | 4 | 按种子 101、202、303:先 F 的阶段 1(S_max 160;不是 REACHED(NEVER 或 COARSE_JUMP)→ **ST23**),再 Z(30 步,learning rate 0,第 6、12、18 步粗检;第 8 节 (i)(ii) 任一不满足 → **ST24**;Z 的起点 E2、E3 不成立 → **ST27**) | `results/runs/F-stage1-<种子>.json`、`results/runs/Z-<种子>.json`(每次训练之后各提交一次)、两份副本 |
| 3 | 5 | F-seq 的阶段 2(S_max 120),三个种子(某种子为 NEVER 或 COARSE_JUMP → **ST26**);段末阳性对照:三个种子平均的 DEV 遗忘量 < 0.10 → **ST25** | `results/runs/F-seq-<种子>.json`、两份副本 |
| 4 | 6 | F-rep4 的阶段 2(S_max 200) | run 记录、两份副本 |
| 5 | 7 | F-rep1 的阶段 2(S_max 150;每条批 1 fact 的取到次数) | 同上 |
| 6 | 8 | F-cons 的阶段 3(S_max 60;起点为同一种子 F-seq 的终点) | 同上 |
| 7 | 8a | A-seq:按种子,先 A 的阶段 1(S_max 160)再阶段 2(S_max 120) | `results/runs/A-stage1-<种子>.json`、`A-seq-<种子>.json`、两份副本 |
| 8 | 9 | 没有 GPU:确定全部状态;DEV 上第 10 节的全部报告量;选择冻结记录(各运行的停止步、检查值、状态、`state_sha256`、相等性核对 E2、E3 的结果、NOT_RUN 与原因、F-rep1 的取到次数、DEV 报告量、TEST 清单)。ST23–ST27 触发时也执行本步,TEST 清单为空 | `results/selection_freeze_record.json`、两份副本 |

表中的文件名是 `formal` 写入仓库的位置(`<种子>` 是 101、202、303)。

**每个阶段的检查与停止**(协议第 6.1–6.3 节;程序判定,只读检查的值,精确有理数):从第 6 步起每 6 步一次**粗检**(两批各作为一组打分);某次粗检中目标批(阶段 1、3 为批 1,阶段 2 为批 2)的 a ≥ T(阶段 1 为 2/5,阶段 2、3 为 1/5)且 < 4/5 之后,从下一步起每步一次**逐步检查**(只对目标批一组打分),不再转回;逐步检查第一次 a ≥ 4/5 的步为 s\*,其后对另一批打分一次(另一批的打分;不参与判定),保存 checkpoint、当场完整 DEV 评测,状态 REACHED;粗检中 a ≥ 4/5 → **COARSE_JUMP**(在该步停止,照常保存、完整 DEV 评测并记录,状态 NOT_REACHED,不参与比较);训练到 S_max 都没有 a ≥ 4/5 → **NEVER**(不保存、不评测,不在 S_max 处另加检查)。阶段起点 a_0 ≥ 4/5 → 训练 0 步,REACHED;T ≤ a_0 < 4/5 → 从第 1 步起逐步检查。没有超调上限。

段 4–7 中某做法的某种子不是 REACHED(NEVER 或 COARSE_JUMP):做法内提前结束(协议第 6.3 节),该做法其后的种子 NOT_RUN,其余做法继续(不是停止)。各段内的 E3(起点 checkpoint 的 `state_sha256` 等于同一种子起点记录中的值)不成立 → ST27。

最后写第 1–9 步的实验记录并提交推送。每一步开始时核对 ST12 与提交前提;每次训练的记录在该次训练结束时提交并推送;每段结束时把该段的全部记录(含每次检查的阶段、步数 q、种类(粗检、逐步检查、另一批的打分)、所打的批及其值与 Score(粗检 240 条 learned fact,逐步检查与另一批的打分各 120 条))与 `<work>/gpu_clock.json`、`<work>/device_ledger.json` 的逐字节副本提交并推送,**然后立即进入下一段**:程序在各段之间不等待任何输入(协议第 12 节);Review Gate 在各段之间查看已推送的记录只是第二道核对,不构成门槛。ST23–ST26 与做法内提前结束只读学习量检查的值(DEV),由程序判定。

预期的输出与退出码(R5):

| 结束方式 | 倒数第二行 | 最后一行 / `.end` | 下一步 |
|---|---|---|---|
| 第 1–9 步完成(含做法内提前结束) | `formal completed (segments 1-8): NOT_TESTED` | `RESULT: PASS` / `exit=0` | 第 5.5 节的证据提交,然后**停点 B**(第 8 节) |
| ST23、ST26(第 9 步已执行,TEST 清单为空) | `formal stopped: NOT_REACHED` | `RESULT: FAIL` / `exit=1`(预期值) | 第 5.5 节的证据提交;第 3.12 节的自检(预期 `PASS_EARLY_STOP`);第 6 节的终止前核对;**停点 E** |
| ST25(同上) | `formal stopped: NO_FORGETTING` | 同上 | 同上 |
| ST24、ST27(同上) | `formal stopped: IMPLEMENTATION_FAIL` | 同上 | 同上;另报告 Z 的逐题比较或相等性核对的原因(实现错误的嫌疑,由 Review Gate 判断) |
| 其它带停止码的停止(ST1、ST2、ST6、ST7、ST9、ST11、ST12、ST13、ST18) | `formal stopped: <状态>` | `RESULT: FAIL` / `exit=1` | **停点 A**(第 5 节,R1) |
| 不带停止码的停止(预检显存、提交或推送失败、拒绝;第 1 步开始之前的机器核对见第 5.4 节“(无停止码) 第 1 步”一行)或崩溃(回溯) | `formal stopped: …` 或回溯 | `exit` 非 0 | **停点 A**(R2;第 1 步之前的停止按 R4) |

`formal` 运行期间不在本克隆中做任何 git 操作(每次自动提交都要求暂存区为空、HEAD 等于远端最新提交;手工提交与它交错会使 `formal` 以 BLOCKED 停下)。

### 3.8 停点 B:Owner 对 TEST 的决定

`formal` 以 `RESULT: PASS` 结束之后停下(协议第 12 节段 8;第 16 节),报告 Owner(第 8 节停点 B 的报告内容),等待 Owner 的决定:

- 批准 TEST 生成与评测:`test_generation`、`test_evaluation` 各写一份批准(第 4 节),入库并推送之后执行第 3.9–3.11 节。
- **不批准 TEST**:Executor 把 Owner 的决定写成 `approvals/<序号>_test_declined.md`(格式同其它批准,事件 `test_declined`,条件「无」;解释 V1B-I7,沿用),只 `git add` 这一个文件,作为证据提交推送;运行在第 9 步结束;不运行第 3.9–3.11 节;直接做第 3.12 节的自检(预期 `PASS_EARLY_STOP`,第 14 节情形 b)与第 6 节的终止前核对。

ST23–ST27 之后没有停点 B:`test-generate` 与 `test-evaluate` 都拒绝(选择冻结记录写明停止码与空的 TEST 清单;`testgate._records`),不需要 Owner 对 TEST 作决定。

### 3.9 第 10 步:TEST 生成(`test_generation` 的批准已入库且条件成立之后)。长命令 `test_generate`

```bash
git pull --ff-only
PYTHONPATH=metrix/e2b/src $PY -m metrix_e2b.approvals check --event test_generation 2>&1 | tee -a "$E"
# 长命令 test_generate
$PY metrix/e2b/run_e2b.py test-generate --inputs "$INPUTS" --work "$WORK" 2>&1 | tee "$WORK/command_output/test_generate_$(date -u +%Y%m%dT%H%M%SZ).txt"
```

`test-generate` 核对 `<work>` 是 formal 的那一个(有 `device_ledger.json`),再以子进程运行 `python -m metrix_e2b.test_data --out <work>/test --stop-record <work>/test_generate_stop_<开始时间>.json`:代码已提交、检出与推送前提、没有 ST10 记录(TEST 只生成一次)、授权(**没有 PENDING 的解释**;已推送的选择冻结记录,**写明停止码或 TEST 清单为空即拒绝**;**TEST 评测在写标记之后要读的内容齐全**;已推送的 `test_generation` 批准且条件成立)、ST12;读入数据目录之后、读任何 TEST 来源行之前,再核对一次 TEST 评测要读的内容(含 F-rep1 的 draws 覆盖 batch 1)。这项核对(`testgate.check_test_inputs`;解释裁决补丁 B 部分第 1 项)要求选择冻结记录与各 run 记录中 TEST 评测要读的全部内容存在且可解析:每个做法的 `comparable`;TEST 清单每个 checkpoint 的 run、步、`state_sha256`、`uses`(符合协议第 9 节),与已推送的 run 记录中该步 checkpoint 的 `state_sha256` 相同、`path` 与 `bytes` 可读;在 TEST 上 NOT_REACHED 的比较所需的 DEV 值(`dev_values.comparisons`);F-rep1 的 `draws`;可比较做法的 `cost`。缺任何一项:拒绝(`IMPLEMENTATION_FAIL: TEST path refused: … lacks what the TEST evaluation reads after the TEST marker …: <缺的项>`),exit ≠ 0,不生成 TEST,不写任何文件。然后(协议第 4.2 节):(1) 重新生成 v1b 的两个 TEST 文件并按 SHA-256 与 v1b 的记录核对(只为找出 v1b TEST 用过的行;不评测、不写出;不等 → ST10);(2) `test_qa.jsonl`;(3) `general_test.jsonl`:每个领域(books、c4、fineweb、wikitext)取 test 划分的第 125–199 行(与 v1b TEST 的行相交 → ST10),按文件顺序取窗口(窗口同 v1),**依次排除触发 L8(640 个 E2 字符串)的窗口、触发 L6 的窗口,保留其余全部;不重抽、不补充**;某个领域保留的窗口 < 60 → ST10(解释 E2-I7);(4) `d2_test.jsonl`(不足 700 → ST10)。TEST 文件写到 `<work>/test/`(仓库外);运行 L3a–L5、L6、L8 的 TEST 部分(只输出计数;D1 的 L6、L8 在保留的窗口上计算);计算 TEST 的显存前置核对值(V1B-I19);写入并推送 `results/st10_record.json`。

预期:`exit=0`,输出的末尾依次为 L3a–L8 的计数各一行、四行 `D1 TEST <领域> kept <保留数>, excluded <排除数> at positions [<位置>…]`、`RESULT: PASS`(子进程的),最后一行 `RESULT: PASS`(`run_e2b.py` 的)。

带停止码的停止(ST10、ST12):子进程写出停止文件(含每个领域的排除数与位置),`test-generate` 写出并提交第 10–12 步的实验记录(TEST 不评测),最后一行 `RESULT: FAIL`(`exit=1`)→ **停点 C**。D1 TEST 某个领域保留的窗口 < 60 的 ST10 另外写入、提交并推送只含停止码与每个领域的数的 `results/st10_record.json`(解释 E2-I7 (a);第 3.9a 节末段)。

#### 3.9a D1 TEST 出现排除时 Owner 会看到什么

排除不是停止:每个领域保留的窗口 ≥ 60 时,TEST 照常生成与评测,D1 的各项数值在保留的窗口上按原公式计算(协议第 4.1、4.2 节)。Owner 在以下各处看到同一组数:

1. **`test-generate` 的输出**(第 3.9 节;命令输出在 `results/command_output/` 中提交):每个领域一行,例如 `D1 TEST books      kept 74, excluded 1 at positions [131]`;没有排除的领域为 `kept 75, excluded 0 at positions []`。
2. **`results/st10_record.json`**:`exclusions.D1` = 每个领域的排除数;`d1_test.domains.<领域>` = `{"rows": 75, "kept": <保留数>, "excluded": <排除数>, "excluded_positions": [<行位置>…], "excluded_reasons": {"<行位置>": "L8" 或 "L6"}}`(同时触发 L8 与 L6 的窗口记为 L8:先排除 L8);`d1_test.kept_total` = 四个领域保留数之和(240 至 300);`counts` 中 D1 的 L6、L8 = 0(保留的窗口上)。
3. **data-auditor 的独立计算**(第 3.10 节):它用自写脚本从 `eval_sets.jsonl` 的第 125–199 行与 `<work>/data/facts.jsonl`(640 个 E2 字符串)、锚文本,独立算出每个领域的保留数、排除数、被排除行的位置与原因,以及保留窗口上的 L6、L8 计数;Executor 把它与 ST10 记录逐项比对,结果写进给 Owner 的报告。
4. **Executor 给 Owner 的报告**(停点 C 之前的 ST10 报告与最终报告):每个领域的窗口数(保留数)、排除数、被排除行的位置与原因;两份计算是否一致。
5. **`results/test_evaluation_result.json`**:`d1_windows` = 每个领域实际评测的窗口数,必须等于 ST10 记录的保留数(`termination.d1_windows_problems` 核对);D1 的各项数值是在这些窗口上算的。
6. **终止前核对**:`termination-check` 核对 ST10 记录的排除字段自洽(每个领域 rows = 75、kept + excluded = 75、kept ≥ 60、位置在 125–199 内且有序、数目等于 excluded、原因为 L8 或 L6、`kept_total`、`exclusions.D1` 与 excluded 相同;`termination.d1_test_problems`);data-auditor 在新克隆中独立重算(第 6 节)。

**某个领域保留的窗口 < 60**(解释 E2-I7,读法 (a):Review Gate 裁决,2026-12-06,`metrix/e2/tasks/E2_IMPL_RULING_OWNER_MESSAGE.md` A 部分第 3 项;E2-I7 对 E2B 适用,`src/metrix_e2b/interpretations.py` 的 `E2B_APPLICABILITY`):`test-generate` 以 ST10 停止,TEST 不写出、不评测,停点 C。Owner 看到:

1. **`test-generate` 的输出**:子进程以 ST10 的回溯与 `RESULT: FAIL` 结束(它在此之前已写出停止文件、提交并推送 ST10 记录;提交号用 `git log -1 --format=%H -- metrix/e2b/results/st10_record.json` 查看);然后 `STOP at step 10 (stop ST10; TEST not evaluated): ST10 -> BLOCKED: D1 TEST: kept windows {'<领域>': <保留数>}, fewer than 60 in a domain (protocol 4.2)`(只列保留数 < 60 的领域)、`the experiment record: committed and pushed <提交号>`,最后一行 `RESULT: FAIL`(`exit=1`)。没有上文第 1 项那四行 `D1 TEST <领域> kept …`(它们只在 TEST 生成完成时打印)。
2. **`results/st10_record.json`**(单独一个提交,已推送;提交说明 `metrix: E2B ST10 record (protocol 12 TEST step 10: ST10, a D1 TEST domain with fewer than 60 kept windows; …)`):只有两个字段:`stop` = `{"code": "ST10", "reason": "D1 TEST: kept windows {…}, fewer than 60 in a domain (protocol 4.2)"}`;`d1_test.domains.<领域>` = `{"rows": 75, "kept": <保留数>, "excluded": <排除数>, "excluded_positions": [<行位置>…], "excluded_reasons": {"<行位置>": "L8" 或 "L6"}}`(四个领域都有)。不含任何 TEST 文件、哈希、TEST 文本或计数:没有 `files`、`v1b_regeneration`、`counts`、`exclusions`、`test_load`(`testgate.st10_stop_record`)。
3. **停止文件**(`--stop-record`,`<work>/test_generate_stop_<开始时间>.json`,仓库外)与**第 10–12 步的实验记录**(已提交并推送;Stop Conditions 的 `stop.d1_test`、Actual 的 `d1_test`;`records_written` 为 `["results/st10_record.json"]`):同一组每个领域的数,另有 `kept_total`、`minimum`(60)、`positions`(125–199)。与补丁之前相同,保留。
4. **此后 TEST 不能再生成**:ST10 记录已在远端最新提交中,`test-generate` 再次运行即拒绝(`testgate.refuse_if_st10_record`:TEST 只生成一次;TEST 的来源行已被读过一次)。`<work>/test/` 中没有 TEST 文件;不发送 `test-evaluate`(TEST 文件不存在,运行也会在写标记之前停下,不写标记)。
5. **终止前核对**:`termination-check` 把这份记录认作 ST10 提前结束的记录(协议第 14 节情形 (a)):核对记录只有 `stop`(code ST10、reason)与 `d1_test.domains`;四个领域各有 rows = 75、kept + excluded = 75、位置在 125–199 内且有序、数目等于 excluded、原因为 L8 或 L6;至少一个领域 kept < 60;运行的提前结束是第 10 步的 ST10,第 10–12 步实验记录中该停止的 `d1_test.domains` 与它相同(`termination.st10_stop_problems`),其余字段(`files`、`v1b_regeneration`、`counts`、`exclusions`、`test_load`)与第 11–12 步的 `test_evaluation_result.json`、`test_details/` 逐个列为 `NOT_PRODUCED`;预期 `PASS_EARLY_STOP`。CPU 演练是 METRIX-E2 的:`metrix/e2/reports/ruling/drills/st10_d1.bundle`(`metrix/e2/reports/ruling/drills/make_drill_inputs.txt`);E2B 在这条路径上只改了提交说明的前缀与包名(`reports/impl/func_identity_stdout.txt`)。
6. **Executor 给 Owner 的报告**(停点 C):每个领域的行数、保留数、排除数、被排除行的位置与原因;ST10 记录、停止文件、实验记录三处一致;ST10 记录的提交号;终止前核对的结论。是否、怎样继续由 Owner 决定(TEST 不能在同一份来源行上重新生成)。

### 3.10 data-auditor 的 TEST 计数与 D1 TEST 排除的独立计算(ST10;沿用 v1b 手册第 3.10 节与 v1 解释 V1-I24)

1. 调用前按 metrix/CLAUDE.md 第 5 节第 6 条比对 frontmatter;调用文字第一句为固定句,并写明:执行协议第 12 节 TEST 第 10 步的 L6、L8 TEST 部分与第 4.2 节 D1 TEST 的排除,只输出计数、行位置、哈希与行数;C1 裁决的防范对象原文;V1-I5 的定义原文;不得用任何会显示 TEST 文件内容的方式打开 TEST 文件或 `eval_sets.jsonl` 的 test 行。
2. data-auditor 用自写脚本,以 `<work>/data/anchor_text.jsonl`、`<work>/data/facts.jsonl`、`research/mini_mythos/stage1/results/r1/eval_sets.jsonl` 与 `<work>/test/general_test.jsonl`、`<work>/test/d2_test.jsonl` 计算;脚本放在 `metrix/e2b/audit/`,完整 stdout 放在 `metrix/e2b/audit/stdout/`,并写出两个 JSON 文件(下面是字段的说明,不是要粘贴的命令):

   - `metrix/e2b/audit/st10_test_counts.json`(`testgate.st10_check` 读它;格式见 `testgate.auditor_counts_record`):字段 `kind` = `"st10_auditor_counts"`;`frozen_commit` = `"89c64b089e7917541cfb36f6dc6daad5dfad1f1d"`;`general_test_sha256`、`d2_test_sha256` = 它计数的 `general_test.jsonl`、`d2_test.jsonl` 的 SHA-256;`L6`、`L8` 各为 `{"D1": 整数, "D2": 整数}`。
   - `metrix/e2b/audit/st10_d1_test_exclusions.json`(本手册规定的人工核对,代码不读):字段 `kind` = `"st10_auditor_d1_exclusions"`;`frozen_commit` 同上;`general_test_sha256` 同上;`domains` 的每个领域(books、c4、fineweb、wikitext)为 `{"rows": 75, "kept": 整数, "excluded": 整数, "excluded_positions": 整数的列表, "excluded_reasons": {行位置: "L8" 或 "L6"}}`。

3. 提交之前,Executor 逐行查看 audit 的完整 stdout、data-auditor 的原文与转录,确认不含 TEST 题目、答案或文本(行位置与计数不是 TEST 文本);有疑问不提交,报告 Owner。然后只 `git add` 两个文件、audit 脚本与完整 stdout(提交前 `git diff --cached --stat` 只含 `metrix/e2b/audit/` 下的路径)并推送;data-auditor 的原文、转录、调用文字与 frontmatter 核对存入 `metrix/e2b/reviews/<该提交>/`,作为下一个证据提交推送。两者都在第 3.11 节之前完成。
4. **D1 TEST 排除的比对**(Executor,只读):

```bash
git pull --ff-only
$PY -c "import json; a=json.load(open('metrix/e2b/audit/st10_d1_test_exclusions.json')); r=json.load(open('metrix/e2b/results/st10_record.json')); print('D1 TEST exclusions equal:', a['domains'] == r['d1_test']['domains'], '; same general_test.jsonl:', a['general_test_sha256'] == r['files']['general_test.jsonl'])" 2>&1 | tee -a "$E"
```

   预期:`D1 TEST exclusions equal: True ; same general_test.jsonl: True`。任一为 `False`:不执行第 3.11 节,报告 Owner(两份计算的每个领域的数值并列);协议没有为它规定停止码,由 Review Gate 裁决。
5. 两份 L6、L8 计数是否相同、是否为 0,由 `test-evaluate` 在写标记之前判定(`testgate.st10_check`;不同或不为 0 即 ST10,BLOCKED,TEST 不评测,写第 10–12 步的实验记录)。结构性拒绝(计数文件的 `kind` 或 `frozen_commit` 不对等)不带停止码,只留日志,报告 Owner。
6. Executor 把 `test-generate` 输出中的计数与排除、data-auditor 的两个文件对照,写进给 Owner 的报告。

### 3.11 第 11–12 步:TEST 评测,只评一次(`test_evaluation` 的批准已入库且条件成立之后)。长命令 `test_evaluate`

```bash
git pull --ff-only
PYTHONPATH=metrix/e2b/src $PY -m metrix_e2b.approvals check --event test_evaluation 2>&1 | tee -a "$E"
# 长命令 test_evaluate
$PY metrix/e2b/run_e2b.py test-evaluate --inputs "$INPUTS" --work "$WORK" 2>&1 | tee "$WORK/command_output/test_evaluate_$(date -u +%Y%m%dT%H%M%SZ).txt"
```

`test-evaluate` 保留 v1b 的全部防线(实现任务 C 部分第 3 项):代码已提交;连续性检查;TEST 尚未评过(标记或结果已在 HEAD 或远端即拒绝);授权(fetch;没有 PENDING 的解释;选择冻结记录写明停止码或 TEST 清单为空即拒绝;TEST 评测在写标记之后要读的内容齐全);ST12;ST8;再核对一次 TEST 评测要读的内容(含 F-rep1 的 draws 覆盖 batch 1;第 3.9 节的同一项核对,`testgate.check_test_inputs`;缺任何一项即拒绝,写明缺的是哪一项,不写标记,TEST 不算已开始);读 TEST 文件;**TEST 的显存前置核对**(V1-I35:任一部分 TEST 最大一批 > 1.5 × DEV:不写标记,BLOCKED,不带停止码,不写实验记录);已提交的记录;**在 CPU 上、GPU 时钟未打开时**加载 N 并计算 `state_sha256`;要评的模型集合(`testgate.test_models`:N;RAG(在 N 上);选择冻结记录 TEST 清单中的全部 checkpoint `<run>@<步>`:F 阶段 1 的三个终点、可比较做法的终点、A-seq 可比较时 A 阶段 1 的终点;全部可比较时 21 个);这些 checkpoint 的文件都在 run 记录记下的路径、大小相同;**逐个读入、重算 `state_sha256`**,必须等于已推送的 run 记录(任一不符:不写标记,BLOCKED,TEST 不算已开始);ST7 按整个 TEST 评测事前判断;在 GPU 上加载 N,其 `state_sha256` 须等于 CPU 上的值;`begin`(fetch;TEST 评测要读的内容(第三次,同一项核对,在已推送的记录上);`test_evaluation` 批准;ST10;写入并推送标记 `results/test_evaluation_marker.json`);每个模型评测一次(RAG 在 N 上按第 8 节检索,解释 E2-I9);第 11 步的计算(第 10 节与第 11.1 节的全部 TEST 量,T1、T3,主比较族,学习量匹配,最终状态;D1 在保留的窗口上);`finish`(提交并推送 `results/test_evaluation_result.json` 与 `results/test_details/`);最后提交第 10–12 步的实验记录。

**CPU 上的 checkpoint 核对的预计时长**(不计入 GPU 时间,计入租用时间;未实测):每个完整 checkpoint 约 25–30 秒(v1b 手册第 3.11 节的估计);最多 21 个,约 9–11 分钟,另加在 CPU 上加载 N 一次。

**TEST 标记提交到结果提交之间任何人不得推送本分支**(v1 解释 IB-24,沿用)。期间不提交命令输出或其它文件,不在本克隆中做任何 git 操作,不启动或重启 Claude Code。标记一旦存在,TEST 就视为已评:无论结果如何,不得重跑 test-evaluate。

预期:`exit=0`,倒数第二行 `test-evaluate completed: <状态>`,`<状态>` 是第 11.3 节的最终状态(PASS、NOT_REACHED、MATCH_FAILED、PIPELINE_NOT_QUALIFIED);`RESULT` 只表示命令是否完成且未停止,不表示结论。最终状态为 PASS 时,结果报告须写明「PASS 表示实验得到了有效的比较结果，不表示任何方法更优」(v1 阶段 B 裁决第 1 项,沿用),并逐个列出四个主比较各自的结论词或状态(协议第 11.3 节第 3 项)。

### 3.12 第 12–13 步:终止前自检(全部记录推送之后)

```bash
$PY metrix/e2b/run_e2b.py termination-check 2>&1 | tee "$WORK/command_output/termination_check_$(date -u +%Y%m%dT%H%M%SZ).txt"
```

`termination-check` 是 Executor 的自检(`termination.check`):`ARM_SPACE.json: reported_values` 的每个文件与字段都在仓库中(`audit/termination_check.*` 由 data-auditor 写,自检中列为 pending);ST10 记录的 D1 TEST 排除字段自洽(D1 TEST < 60 的 ST10 记录只核对 `stop` 与 `d1_test.domains`,其余列为 `NOT_PRODUCED`;第 3.9a 节末段第 5 项)、TEST 结果的 `d1_windows` 等于保留数、data-auditor 的计数文件格式与所计的文件;工作区干净且 HEAD 等于远端最新提交。倒数第二行 `termination-check result: <结论>`:

- 第 1–12 步全部执行且没有做法内提前结束:`PASS` 或 `FAIL`;
- 协议第 14 节的三种情形:`PASS_EARLY_STOP` 或 `FAIL`,并逐条列出 `NOT_PRODUCED`(未执行的段与步骤及原因)与 `NOT_RUN`(未运行的种子与阶段:做法、种子、原因)。三种情形:(a) 带停止码的停止使运行在第 12 步之前结束(含 ST23–ST27;R1);(b) 已推送 `test_declined` 的决定且没有任何 TEST 记录;(c) 做法内提前结束(有种子为 NEVER、COARSE_JUMP 或 NOT_RUN;协议第 6.3 节);
- 不带停止码的结束(崩溃、拒绝、提交或推送失败):`FAIL`(R2)。

`RESULT: PASS` 表示结论为 `PASS` 或 `PASS_EARLY_STOP`。然后按第 6 节由 data-auditor 做协议第 14 节的终止前核对。

## 4. 批准的写法(协议第 16 节;ST16)

每一次 Owner 批准或决定由 Executor 写成 `metrix/e2b/approvals/<序号>_<事件>.md`(格式见 `approvals/TEMPLATE.md`:标题、序号、事件、收到时间 UTC 与 JST(收到消息后本会话第一条 `date` 命令的输出)、“条件”一行、两条 `=====` 之间的原文),只 `git add` 这一个文件,作为证据提交提交并推送,**之后**才执行被批准的动作。代码在动作之前调用 `approvals.require`:文件必须在远端分支最新提交中(检查时 fetch),HEAD 与工作区中是同一 blob,格式正确,条件成立;否则拒绝(BLOCKED)。核对命令:第 3.5、3.9、3.11 节各有一条(`approvals check --event` 后写事件名);`gpu_trial_redo` 的核对命令见第 3.6a 节。序号接着已有的最大序号(实现阶段:`01_implementation_task_order.md`)。

| 事件 | 何时必须已入库 | 由谁核对 |
|---|---|---|
| `gpu_rental` | `gpu-trial` 与 `formal` 开始之前(租卡与 H = 12.0 小时;协议第 13、16 节) | `run_e2b.py gpu-trial`、`formal`(`pipeline.formal_approvals`) |
| `gpu_trial_redo` | 换机器之后重做 GPU 试跑之前;第 n 次重做须有 n 份已推送的批准(每次批准对应一次重做) | `pipeline.trial_target`(`approvals.require_count`) |
| `test_generation` | `test-generate` 之前 | `testgate.authorize` |
| `test_evaluation` | `test-evaluate` 之前 | `testgate.begin_test_evaluation` |
| `test_declined` | Owner 不批准 TEST 时,做终止前核对之前(协议第 14 节情形 b;解释 V1B-I7) | `termination.check`(情形 b) |
| `plan_change` | 本代码不运行改动后的方案:已推送的 `plan_change` 使 `gpu-trial` 与 `formal` 拒绝运行(改方案须开新的协议版本) | `pipeline.formal_approvals` |

**有条件的批准事先入库**(沿用 v1b 手册第 4 节):TEST 生成与 TEST 评测的批准可以在 `formal` 开始之前,或 `formal` 结束之后,以有条件的形式入库。**`formal` 运行期间不在本克隆中做任何 git 操作。** 条件写在原文之前的 `approval-conditions` 代码块中(JSON 列表),每个条件是 `file_pushed` 或 `json_equals`(v1 解释 V1-I2,沿用),判定时读远端分支最新提交中的文件;路径都在 `metrix/e2b/` 下。推荐的条件:

- `test_generation`(E2B 没有 Gate 0 与 Gate D,条件只读选择冻结记录):

````
```approval-conditions
[{"kind": "json_equals", "path": "metrix/e2b/results/selection_freeze_record.json", "field": "mode", "value": "formal"},
 {"kind": "json_equals", "path": "metrix/e2b/results/selection_freeze_record.json", "field": "early_stop.stop", "value": null}]
```
````

  “条件”一行写 Owner 的原话与对应。ST23–ST27 时第二个条件不成立;即使条件成立,`testgate.authorize` 也在选择冻结记录写明停止码或 TEST 清单为空时拒绝。

- `test_evaluation`:

````
```approval-conditions
[{"kind": "file_pushed", "path": "metrix/e2b/results/st10_record.json"},
 {"kind": "file_pushed", "path": "metrix/e2b/audit/st10_test_counts.json"},
 {"kind": "file_pushed", "path": "metrix/e2b/audit/st10_d1_test_exclusions.json"}]
```
````

  计数是否为 0、两份是否相同,**不写成条件**,由 `testgate.st10_check` 在写标记之前判定;D1 TEST 排除的两份计算是否一致,由第 3.10 节第 4 项的比对在发送 `test_evaluate` 之前判定(不一致即不发送)。

  Owner 的条件不能写成这两种条件时,停下报告,不执行。

**Owner 选择逐次人工批准时**:第 9 步结束后(停点 B)Executor 报告,Owner 回复批准 TEST 生成,Executor 写 `<序号>_test_generation.md`(“条件:无”),提交并推送,再执行第 3.9 节;第 3.10 节完成后报告 ST10 记录(含 D1 TEST 的排除)与 data-auditor 两个文件的提交号,收到批准后写 `<序号>_test_evaluation.md`,提交并推送,再执行第 3.11 节。两种做法都不允许在批准入库之前运行被批准的命令(ST16)。等待期间机器继续运行并计费。

## 5. 停止、崩溃与提前结束

**总则**(沿用 v1b 手册第 5 节):「任何命令以回溯或非 0 退出码结束，或出现本手册没有写到的情况：不重跑、不修补，保留输出，报告 Owner。」本手册写明了预期退出码的命令按预期值判断(R5)。“保留输出”指不删除、不改动 `<work>/command_output/` 中的文件。

### 5.1 段与提前停止的一般规则

- 每段结束时该段的记录与两份副本(`results/gpu_clock.json`、`results/device_ledger.json`)已提交并推送;每次训练的 run 记录在该次训练结束时已提交并推送。因此任何停止或崩溃之后,仓库中至少有最后一个完成的段与之后已完成训练的记录。
- 停止时 `run_e2b.py` 写出实验记录(`results/experiment_record_<steps1-9|steps10-12>_<开始时间>.json`,状态为停止条件规定的状态;停止写明所在的步骤(第 n 步;段 7 为 `8a`)与停止码),连同尚未提交的记录与两份副本一起提交并推送,最后一行 `RESULT: FAIL`。例外:`formal` 在第 1 步开始之前停止(代码未提交、连续性检查、批准缺失、ST8、第 1 步的机器核对)时,实验记录只写在 `<work>/`,不写入仓库(R4)。
- 做法内提前结束(协议第 6.3 节)不是停止:运行继续到下一个做法;该做法未运行的种子在 run 记录集合中没有记录,在选择冻结记录 `not_run` 中逐条写明(做法、种子、原因)。F 的阶段 1、F-seq 不可比较时不是做法内提前结束,而是 ST23、ST26。
- ST23–ST27:当前段结束,未运行的运行全部记为 NOT_RUN(写明触发的运行、种子、阶段与原因);仍执行第 9 步(段 8),选择冻结记录写明停止码,TEST 清单为空;然后以该停止码结束(最终状态:ST23、ST26 为 `NOT_REACHED`,ST25 为 `NO_FORGETTING`,ST24、ST27 为 `IMPLEMENTATION_FAIL`),TEST 不生成、不评测。
- 第 13 节的估算公式不因提前停止而调小。

### 5.2 预检(第 2 步;ST11 与显存)

第 2 步在 A100 上跑 F、A 各前 20 步(阶段 1 的流;种子 101)并计时;计时一次 base 加载、N 的一次完整 DEV 评测、一个完整 checkpoint 的保存与重载(各含 `state_sha256`);在 F、A 各自第 20 步之后各做**一次粗检**(两批各一组)**与一次逐步检查**(阶段 1 的目标批,批 1 一组),各自计时(协议第 12 节第 2 步;裁决消息 A 部分第 5 项 e;解释 E2B-I6):t_coarse 取 F、A 两次粗检实测值的较大者,t_fine 取两次逐步检查的较大者;另一批的打分按 t_fine 估计(协议第 13 节)。检查之后在训练循环内做一次完整 DEV 评测(V1-I34,沿用)。每种方法分别记录训练、粗检、逐步检查、评测四个窗口的 `max_memory_allocated` 与 `max_memory_reserved`(解释 V1B-I12,沿用,两种检查),以及每个窗口重置峰值计数器时的 `memory_reserved_at_start`(只作记录,判定不读它)。训练窗口在加载模型之前重置;检查窗口与评测窗口都在检查事件中重置。判定:

- 任一方法任一窗口的 `max_memory_reserved` > 0.80 × 设备总显存:在任何训练之前停止,预检记录连同停止提交,BLOCKED,不带停止码(R9)。
- 按协议第 13 节的公式(上限的计数 U1:n_coarse 9、n_fine 2,931 等)以实测值估算 E;E > 0.875 × H = 10.5 小时即 ST11(停止,BLOCKED)。参照(都是按冻结常数的推算,不是 E2B 的实测;`reports/freeze/freeze_report_numbers_stdout.txt`):按冻结常数上限为 9.088 小时,两种检查的耗时各乘 1.15 时 10.081 小时(余量 0.419 小时);其它常数不变时,两种检查的耗时同为 1.213 倍(t_coarse 19.94 秒、t_fine 9.80 秒)时上限达到界限;只看逐步检查,t_fine 为 9.813 秒时达到界限(SB2 的 152 次目标批单独打分中 1 次超过它)。若 F、A 的训练步耗时如 SB2(冻结常数的 1.842、1.917 倍),两种检查 × 1.15 时余量为 0.2375 小时。

预检的实测值写入 `results/preflight_record.json`(`preflight.estimate_hours`、`measured_seconds`、`t_coarse`、`t_fine`、`memory_check`),也用于 ST7 的事前判断(每次训练前按其 S_max、从第 1 步起逐步检查到 S_max 的检查次数与一次另一批的打分,以及保存与评测;Z 为 3 次粗检;解释 E2B-I2)。

### 5.3 显存与确定性(沿用 v1b 手册第 5.3 节)

学习量检查与终点评测之前释放训练留下的、评测不需要的显存(上一步的张量与梯度)并清空缓存。METRIX-E2 试跑显存补丁之后,每一批都在算完之后释放:删除该批的张量,并清空一次缓存(`release_device_cache`)。这适用于评测的每一部分、三种检查打分(粗检、逐步检查、另一批的打分)与 RAG。各部分之后不再另清,因为最后一批之后已经清过。检查与评测不改变参数、优化器状态与随机流(代码核对随机流,以及可训练参数与优化器状态张量的身份与原地版本号,不符即 IMPLEMENTATION_FAIL;R7);各批之间不保留上一批的 logits;D2 只对每个样本最后一个位置的 logits 做 log_softmax。

确定性模式下某个 CUDA 算子报错时:**立即停下,报告 Owner。不得关闭确定性,不得修改 `CUBLAS_WORKSPACE_CONFIG`、TF32、cuDNN 设置或环境变量,不得改代码、换算子、换库版本,不得重跑。**

### 5.4 停止条件表(协议第 11.2 节)

ST3、ST4、ST5、ST14、ST15、ST19、ST21、ST22 不适用(E2B 没有 F@d0、Gate 0、Gate D、margin、L 的选择与 iso 点)。

| 停止 | 何时出现 | 动作与操作 |
|---|---|---|
| ST1 | 第 1 步 L1–L8 的 DEV 部分超限 | 停;不训练;IMPLEMENTATION_FAIL。停点 A |
| ST2 | 第 3 步 N 不满足 PN | 停;不训练;PIPELINE_NOT_QUALIFIED;TEST 不生成。停点 A |
| ST6 | 任一次训练、检查或评测出现非有限值 | IMPLEMENTATION_FAIL;停。停点 A |
| ST7 | 累计 GPU 时间超过 H = 12.0 小时,或下一步会超过 | 停并报告进度。GPU 时间记在 `<work>/gpu_clock.json`(跨进程累计;试跑的时钟另计)。停点 A |
| ST8 | 设备或库版本不满足第 0 节 | BLOCKED;命令在第 1 步(或试跑)之前停下(R4)。检查第 1 节各项 |
| ST9 | 某次运行开始时设备全名与第 1 步的首次记录不同 | 整批作废,BLOCKED。重新开始须 Owner 指令(沿用 v1b 第 13 节);代码不续跑:已提交第 1 步记录之后 `formal` 拒绝运行,已提交记录的处理由 Review Gate 裁决、Owner 指令 |
| ST10 | TEST 部分超限或两份计算不一致(D1 TEST 的 L6、L8 在保留的窗口上须为 0);D1 TEST 某个领域保留的窗口 < 60;D2 TEST 不足 700;重新生成的 v1b TEST 文件的哈希不等于 v1b 的记录;E2B D1 TEST 的行与 v1b TEST 用过的行相交 | 停止;不评测 TEST;BLOCKED。D1 TEST < 60 时另写入并推送只含停止码与每个领域的数的 `results/st10_record.json`(E2-I7 (a)),此后 `test-generate` 拒绝再次运行(第 3.9a 节末段)。停点 C |
| ST11 | 预检的 E > 10.5 小时 | 停止;BLOCKED。停点 A(R9) |
| ST12 | 数据、manifest、模板、候选、模型、分词器,或冻结文件(本版协议与四个 JSON、v1b 协议与三个复制的 JSON、v1 协议)与冻结值不同 | 停止;BLOCKED;不得改动冻结文件来通过。停点 A |
| ST13 | 选择冻结记录提交并推送之前出现 TEST 文件 | IMPLEMENTATION_FAIL;本次作废。停点 A |
| ST16 | 批准未入库即执行被批准的动作 | 代码在动作之前拒绝(BLOCKED) |
| ST17 | 终止前核对的结论不是 PASS,也不是 PASS_EARLY_STOP | 不得终止机器;第 6 节第 4 项 |
| ST18 | 保存 checkpoint 之前可用磁盘少于 2 × 6.88 GB | 停;BLOCKED;不删除任何文件。停点 A |
| ST20 | GPU 试跑的判定不通过(第 3.6 节;含 E1 不相等) | 不开始正式运行;BLOCKED;不得在同一台机器上重做试跑。停点 T |
| ST23 | 段 2 中 F 的阶段 1 有种子不是 REACHED(NEVER 或 COARSE_JUMP) | F 的其余种子与段 3–7 不运行;写选择冻结记录;最终状态 NOT_REACHED;TEST 不生成、不评测。停点 E |
| ST24 | Z 的条件(第 8 节 (i)(ii))任一不满足(Z 在第 6、12、18 步粗检,每批一组与同一种子阶段 1 终点检查中同一批的组比较;解释 E2B-I4) | IMPLEMENTATION_FAIL;其余同上。停点 E |
| ST25 | 段 3 结束时 F-seq 三个种子平均的 DEV 遗忘量 < 0.10 | 段 4–7 不运行;写选择冻结记录;最终状态 NO_FORGETTING;TEST 不生成、不评测。停点 E |
| ST26 | F-seq 某种子的阶段 2 为 NEVER 或 COARSE_JUMP | F-seq 的其余种子与段 4–7 不运行;写选择冻结记录;最终状态 NOT_REACHED;TEST 不生成、不评测。停点 E |
| ST27 | 第 7 节相等性核对 E2 或 E3 不成立 | IMPLEMENTATION_FAIL;写选择冻结记录;TEST 不生成、不评测。停点 E |
| (无停止码) | 第 1 步:本机的设备全名或主机名不是最近一次通过的试跑记录的 | 不执行第 1 步;BLOCKED。核对在第 1 步开始之前(`pipeline.step1` 先调用 `require_trial_machine`;V1B-I18):仓库中不写入任何记录,实验记录只写在 `<work>/`(R4)。由 Owner 决定(停点 T):在本机重做试跑须 `gpu_trial_redo` 批准(第 4 节);重做通过之后在本机再次运行 `formal` |
| (无停止码) | 预检中任一方法任一窗口的 `max_memory_reserved` > 0.80 × 总显存(第 5.2 节) | 停止;不训练。停点 A(R9) |
| (无停止码) | `test-evaluate` 写标记之前:TEST 的最大一批 > 1.5 × DEV(V1-I35),或某个 checkpoint 缺失、大小不符、读不出或重算的 `state_sha256` 不等 | 停止;不写标记;BLOCKED;不写实验记录;TEST 不算已开始。停点 C |
| (无停止码) | `test-generate` 或 `test-evaluate` 写标记之前:选择冻结记录或 run 记录缺少 TEST 评测要读的内容(第 3.9 节;解释裁决补丁 B 部分第 1 项) | 拒绝(`IMPLEMENTATION_FAIL: TEST path refused: …`,写明缺的项);exit ≠ 0;不生成 TEST、不写标记、不写任何文件;TEST 不算已开始。报告 Owner,由 Review Gate 裁决 |
| (无停止码) | 第 3.10 节第 4 项:data-auditor 与 ST10 记录的 D1 TEST 排除不一致 | 不发送 `test_evaluate`;报告 Owner;由 Review Gate 裁决。停点 C |

**TEST 路径上的特殊情况**(沿用 v1b 手册第 5.4 节):`test-generate` 写出 TEST 文件之后、写入 ST10 记录之前崩溃,或推送 ST10 记录被拒:TEST 视为已生成,禁止重跑,BLOCKED,报告 Owner。`test-evaluate` 在写出标记之后的任何失败:TEST 视为已评(R3)。推送被拒时代码不自动重做。

### 5.5 提交

- 由 `run_e2b.py` 自动提交并推送(`testgate.commit_paths`:只提交该步的路径,普通推送,不推送标签,核对远端分支):试跑记录与试跑时钟、`results/` 下每一步的记录、每次训练的记录、每段末的两份副本、ST10 记录、TEST 标记、TEST 结果与 `results/test_details/`、实验记录。
- 由 Executor 手工提交(证据提交,只 `git add` 明确路径,提交前 `git diff --cached --stat` 核对,不经 code-reviewer;R5;metrix/CLAUDE.md 第 11 节 c 款):`<work>/command_output/` 中的命令输出与长命令的脚本、结束标记,复制到 `metrix/e2b/results/command_output/`(`<名字>.sh.txt`、`<名字>.end.txt`);批准文件;data-auditor 的两个文件、audit 脚本与 stdout、审查记录。时机:`gpu-trial` 结束后一次(PASS 时在发送 `formal` 之前);`formal` 结束后一次;`test-generate` 与第 3.10 节之后、第 3.11 节之前一次;`test-evaluate` 结束后一次;终止前核对之后一次。**`formal` 运行期间与 TEST 标记提交到结果提交之间不提交。** 提交 TEST 相关的命令输出与 data-auditor 的 stdout 之前逐行查看,确认不含 TEST 题目、答案或文本。
- **本机输出的文件名不与仓库已有文件冲突**(原消息 C 部分第 6 项;本条在报告提交中补写,文档提交 48776e1 漏写):(a) `run_e2b.py` 自动提交的路径由代码的常量决定:`metrix/e2b/results/`(`record.RESULTS_REL`,含 ST10 记录、TEST 标记、TEST 结果、`results/test_details/`)、`metrix/e2b/gpu_trial/`(`record.GPU_TRIAL_REL`),以及第 3.10 节、第 6 节 data-auditor 写的 `metrix/e2b/audit/` 下的文件;实现完成时这些路径下没有任何已跟踪的文件(`git ls-files -- <路径>` 无输出),也没有被 ignore 规则隐藏(`git check-ignore -v --no-index <路径>` 无输出,exit 1),批准文件已用的序号只有 01(下一份为 02):核对脚本 `reports/impl/runbook_checks.py` 第 4 项,结果 `reports/impl/runbook_checks.txt` 第 4 节(2026-12-07,RESULT: PASS)。(b) Executor 的手工证据提交:复制之前对每个目标路径执行 `git ls-files -- metrix/e2b/results/command_output/<文件名>`;无输出才复制。带开始时间的文件名(`date -u +%Y%m%dT%H%M%SZ`)与各窗口名在一次执行中只出现一次;只追加的 `env.txt`、`fetch.txt` 在后面的证据提交中会再次复制到同一路径,此时核对仓库中的版本是新版本的逐字节前缀(`git cat-file -s HEAD:<路径>` 取字节数 n,`cmp -n n` 比较 `git show HEAD:<路径>` 与新文件,无差异),否则不覆盖。有输出(而不是上面的只追加情形)或前缀核对不通过:不复制、不改名,停下报告 Owner(第 5 节总则)。
- 不提交:模型权重、checkpoint(`<work>/checkpoints/`、`<work>/preflight/`、`<work>/gpu_trial/` 中的 checkpoint)、数据目录、`<work>/test/` 下的 TEST 文件、完整的 TEST 评测(`<work>/test_evaluations/`)。checkpoint 在 E2B 结束之前不删(删除需 Owner 指令)。

### 5.6 v1 裁决 R1–R9 在 E2B 中的适用(逐条)

R1–R9 的原文在 `metrix/e1-v1/tasks/E1V1_FORMAL_RERUN_OWNER_MESSAGE.md` 第四部分(Review Gate,作用范围“E1-V1 直至结束”);v1b 手册第 5.6 节写明了它们在 v1b 中的适用。下面写明各条对 E2B 是否仍适用(与 E2 手册第 5.6 节相同,只改写 R6、R7、R8、R9 的做法);适用的各条在 E2B 中按本手册执行(路径改为 `metrix/e2b/`)。本节是执行上的沿用,不改变协议;是否接受由 Review Gate 确认。

| 条 | 原文要点 | E2B | 在 E2B 中的做法 |
|---|---|---|---|
| R1 | 停止发生在某一步之中、该步记录没有写出时,这些项列为 NOT_PRODUCED,结论可以是 PASS_EARLY_STOP | 适用 | 协议第 14 节情形 (a)。终止前核对把停止所在步骤中未写出的项列为 NOT_PRODUCED(注明“停止所在步骤,未写记录”),未执行的段逐条列出;ST23–ST27 同属此情形(解释 E2-I11) |
| R2 | 不带停止码的停止:结论保持 FAIL;(a) 已写出的记录、命令输出与回溯以明确路径提交并推送;(b) 用 find 列出 `<work>` 下除大文件目录之外全部文件的路径与大小,再列出各大文件目录的文件数与总大小,报告 Owner;(c) 不删除任何文件;Review Gate 确认、Owner 明确同意之后才可终止机器 | 适用 | 同原文。E2B 的大文件目录:`checkpoints/`、`data/`、`test/`、`test_evaluations/`、`preflight/`、`gpu_trial/`(其下的 `data/`、`checkpoints/`)(与 v1b 手册相同)。适用于:崩溃、第 1 步的机器核对、预检显存判定、`formal` 中的提交或推送失败、`gpu-trial` 中试跑记录写出之后的提交或推送失败 |
| R3 | 写出 TEST 标记之后的停止或崩溃:TEST 视为已评,不重跑;已写出的 `results/test_details/*.json` 原样以一个证据提交入库并推送,然后运行 termination-check,报告 Owner;不完整的 TEST 数值只作记录,不用于结论词 | 适用 | 路径为 `metrix/e2b/results/test_details/*.json` |
| R4 | formal 在第 1 步开始之前停止:把 `<work>` 中的实验记录与命令输出报告 Owner,等待;是否重新开始由 Owner 决定 | 适用 | 同原文;另适用于 `gpu-trial` 在试跑开始之前的拒绝(代码未提交、批准缺失、已有第 1 步记录、同机已试跑、重做批准不足、ST8):不写任何记录,把命令输出报告 Owner |
| R5 | RUNBOOK 中写明了预期退出码的命令按预期值判断;只含输出的手工提交按证据提交处理,不经 code-reviewer | 适用 | 预期值见第 3.4–3.12 节(例如 ST23–ST27 时 `formal` 的 `exit=1` 是预期值);第 5.5 节的手工提交 |
| R6 | 重跑的 GPU 时钟只计新 `<work>` 的 `gpu_clock.json`;作废运行的 GPU 秒不计入 ST7 与 ST11 | 不适用 | v1 作废运行专用的裁决;E2B 没有作废的运行。E2B 中与之相关的是协议本身的规定:GPU 试跑的时钟 `<work>/gpu_trial/gpu_clock.json` 单独计,不计入 H(协议第 12 节段 T、第 13 节)。若 E2B 将来有作废的运行,其时钟如何计入须另行裁决 |
| R7 | 评测之前释放梯度属于阶段 D 裁决第 3b 项的范围,与协议第 6.3 节不冲突 | 适用 | E2B 的三种打分(粗检、逐步检查、另一批的打分)与终点评测沿用同一显存处理(第 5.3 节);检查不改变参数、优化器状态与随机流(`tests/test_equality.py` 的 E1:有检查(粗检与逐步检查)与无检查的训练结果 `torch.equal`,原消息 C 部分第 4 项 (4)) |
| R8 | 打分时的 use_cache 本次不改 | 适用(作为事实) | E2B 的打分代码从 METRIX-E2 复制(METRIX-E2 从 v1b 复制),未改 use_cache;本手册不改 |
| R9 | 第 2 步的训练中评测若自身显存不足而崩溃:按 R2;预检以 ST11 或显存判定停止:按停点 A 报告,并给出 `estimate_hours`、各项 measured 值,以及各方法的 `max_memory_allocated` 与 `max_memory_reserved` | 适用 | E2B 的预检只有 F 与 A:报告另含 t_coarse、t_fine 各两个实测值(F、A)与 F、A 的粗检窗口、逐步检查窗口的显存值(第 5.2 节) |

## 6. 终止前核对与终止机器(协议第 12 节第 13 步、第 14 节;ST17)

1. 全部记录都已推送;`run_e2b.py termination-check` 的自检为 `RESULT: PASS`(结论 `PASS` 或 `PASS_EARLY_STOP`,第 3.12 节)。自检为 `FAIL` 时按 R2 处理(不带停止码的结束),或把自检列出的缺项报告 Owner。
2. Executor 调用 data-auditor(固定的第一句;防范对象原文),要求它在一个**新的克隆**中核对:`git clone --branch metrix-e2 https://github.com/leotree2020/OpenMythos.git /root/metrix-run/termination_clone`(只含已推送的分支,不访问 `<work>`),用自写脚本:(1) 确认 `ARM_SPACE.json: reported_values` 的每个文件与字段都存在(提前结束时:已执行各步的项;未执行的项列为 `NOT_PRODUCED`,写明原因;未运行的种子与阶段列为 `NOT_RUN`,写明做法、种子与原因);(2) 从入库的逐单位值独立重算报告清单中的全部汇总值、CI、学习量检查的值与停止步、到达状态、匹配状态、结论词与最终状态,**以及 D1 TEST 每个领域的保留数、排除数与被排除行的位置(与 ST10 记录、TEST 结果的 `d1_windows` 比对)**,与记录逐项比对(浮点绝对差 ≤ 1e-12,分数按精确值,整数、字符串、布尔值精确相等);报告比对项数、不一致数与清单缺项数。
   - 正式核对的文件名(都匹配 reported_values 的 `metrix/e2b/audit/termination_check.*`):脚本 `audit/termination_check.formal.py`;完整 stdout `audit/termination_check.formal.txt`;结论 `audit/termination_check.formal.md`;`audit/termination_check.formal.json`,内容至少为 `{"result": "PASS"、"PASS_EARLY_STOP" 或 "FAIL", "compared": <比对项数>, "mismatches": <不一致数>, "missing": <清单缺项数>, "clone_head": <克隆的 HEAD>}`;提前结束时另有 `"not_produced"` 与 `"not_run"` 的逐条列表。
   - 不用 `.log` 等会被根目录 `.gitignore` 忽略的扩展名。实现阶段的两次演练不在 `audit/` 下(`reports/impl/drills/` 中),不与正式核对混淆。
3. 结论为 PASS 或 PASS_EARLY_STOP(`result` 为 `PASS` 或 `PASS_EARLY_STOP`,不一致数 0、缺项数 0):Executor 只 `git add` `audit/termination_check.formal.*` 与审查记录(提交前 `git check-ignore -v` 对这些路径应无输出),提交并推送(证据提交),报告 Owner。
4. **只有在第 3 项的提交推送之后,并且 Owner 明确同意之后,才可以终止(Terminate)机器。** 结论不是 PASS 或 PASS_EARLY_STOP:ST17,不得终止机器;把缺失的数值从 `<work>` 写入入库的结果文件(由 Review Gate 决定做法),重新核对。R2 的情形:Review Gate 确认、Owner 明确同意之后才可终止机器。

## 7. 分段、预期 GPU 时间与费用

依据协议第 13 节(`audit/e2b_ruling_numbers.py` 与 `audit/e2b_ruling_numbers_stdout.txt`;常数:粗检与逐步检查取 SB2 的实测,其余取 METRIX-E2 正式预检的实测);正式数值以第 2 步的预检为准(`results/preflight_record.json` 的 `preflight.estimate_hours`;E > 10.5 小时即 ST11)。下表的数都是按这些常数的**推算**,不是 E2B 的实测。

| 段 | 内容 | 上限(小时;U1:每次训练到 S_max,从第 1 步起逐步检查) | 上限,两种检查 × 1.15(小时) | 预期(小时;SB2 的步数,只供参考) |
|---|---|---|---|---|
| T | GPU 试跑(不计入 H;上限 0.5 小时,ST20) | 0.5 | — | 约 0.442(两种检查 × 1.15 时 0.464;以 METRIX-E2 试跑的实测加 35 次逐步检查为 0.379);代码实际做 7 次加载、8 次重载(协议第 13 节的计数为 5 次与 7 次,少算 2 × t_load + t_reload = 30.7 秒),计入后约 0.450(× 1.15 时 0.473);都是推算 |
| 1 | 第 1–3 步:预检 G、N、RAG 的 DEV | 0.254 | 0.254 | 0.254 |
| 2 | F 阶段 1 × 3 + Z × 3 | 1.289 | 1.458 | 0.527 |
| 3 | F-seq | 0.962 | 1.084 | 0.331 |
| 4 | F-rep4 | 1.515 | 1.718 | 0.450 |
| 5 | F-rep1 | 1.169 | 1.322 | 0.380 |
| 6 | F-cons | 0.548 | 0.609 | 0.216 |
| 7 | A-seq(A 阶段 1 + 阶段 2) | 2.231 | 2.515 | 0.726 |
| 8 | 选择冻结记录(没有 GPU) | 0 | 0 | 0 |
| TEST | 第 10、11 步(Owner 批准之后;ST23–ST27 时不执行) | 1.120 | 1.120 | 1.120 |
| 合计(不含段 T;ST7 读这个量,H = 12.0) | | **9.088** | **10.081** | **4.004** |

上限中学习量检查占 72.8%。余量(协议第 13 节):0.875 × H − 两种检查 × 1.15 时的上限 = 10.500 − 10.081 = 0.419 小时(1,510 秒);按冻结常数本身为 1.412 小时。若训练步耗时如 SB2(推算,第 5.2 节),两种检查 × 1.15 时上限 10.263 小时,余量 0.2375 小时。预期值只供参考(不进任何门槛,不用于 ST11)。

| 项 | 估计(推算) | 出处 |
|---|---|---|
| 租用时长 | 预期约 7.5–8 小时 = 环境安装与下载约 1.5–2 小时 + 段 T 约 0.45 小时(第 7 节表中段 T 一行) + 段 1–8 与 TEST 的 GPU 时间约 4.0 小时 + 写标记之前在 CPU 上核对 checkpoint 约 0.2 小时 + 两次 data-auditor 核对与报告约 1 小时;上限情形(GPU 9.09 小时;两种检查 × 1.15 时 10.08 小时)约 13–14 小时。等待 Owner 批准(停点 B)的时间另计 | 协议第 13 节;第 3.11 节;E2 手册第 7 节的环境与核对时间 |
| GPU 费用 | 按 v1 的单价每小时 2.14 美元(本次以租用页面为准):租用 8 小时约 17.1 美元;上限 14 小时约 30.0 美元 | — |
| 磁盘 | checkpoint 最多 25 个、172.0 GB(协议第 13 节);协议建议租用 ≥ 250 GB(只是建议);`owner_setup_a100.sh` 要求根分区可用 ≥ 300 GB(门槛,以它为准);租用时 Container disk ≥ 350 GB(第 1 节) | 协议第 13 节;第 1 节 |
| 磁盘费用 | Container disk 的大小(≥ 350 GB,第 1 节)× 当时公布的单价 × 租用小时数(本手册不写死单价;Owner 在租用页面确认) | — |
| 余额 | 上述合计另留余量(例如再加 50%,覆盖等待批准与停止后的报告时间) | — |

## 8. 停点一览:Owner 要做的事

| 停点 | 何时 | Owner 要做的事 |
|---|---|---|
| P0 租卡之前 | — | (1) **已完成**:Review Gate 对 E2B-I1–E2B-I6 的裁决(2026-12-08,Owner 批准:全部 ACCEPTED,文字不改;IM-4 不加 t_coarse ≤ 6 × t_fine 的断言,理由记入 E2B-I2 的裁决说明)已在 CPU 环境中落入代码,`pending()` 为 `[]`(出处:Owner 消息 `tasks/E2B_IMPL_RULING_OWNER_MESSAGE.md`,证据提交 `dd23a4ec1a9c3d1068b02e9213eff8a7bbde8f35`;工作提交 `dacd88fdcf16ff9afe58bf84b3e1fb7df0169f09`;报告 `reports/IMPL_RULING_REPORT.md`;已提交代码上的 `pending()` 与 TEST 两条命令的拒绝 `reports/ruling/ruling_test_refusal.txt`);(2) 对租卡与 H = 12.0 小时的批准由 Executor 写成 `approvals/02_gpu_rental.md` 并推送(第 4 节);(3) `metrix-e2` 的禁止 force push 与删除的规则:2026-12-07 已在(开头第 3 项),Executor 租卡前再查一次;(4) 推送标签 `metrix-e2b-frozen`(开头第 4 项的一行命令);(5) 可事先以有条件的形式批准 TEST 生成与评测(第 4 节)。 |
| P1 开机 | 第 3.0 节 | 租满足第 1 节的机器(Container disk ≥ 350 GB,使根分区可用 ≥ 300 GB);粘贴第 3.0 节 (a) 的一行;非 0 退出 → 停止、退租。以 0 退出 → 按第 3.0 节 (b) 依次粘贴 (1)、(2)、(2b) 两次、(3)、(4)(共六次;(2b) 是 E2 手册加的换分支,沿用),在 Claude Code 中登录,把本次的运行指令交给 Executor。 |
| T | 第 3.6 节 `gpu-trial` 为 BLOCKED(ST20),或第 1 步的机器核对拒绝 | 读 Executor 的报告(`gpu_trial/trial_record.json` 的 `decision.problems`、各部分显存与秒数,粗检与逐步检查分开)。决定:换机器重做(再租一台,从 P1 开始;重做之前把对 `gpu_trial_redo` 的批准交给 Executor 入库;第 n 次重做须第 n 份批准),或停止 E2B。同一台机器上不得重做。换机器重做的步骤见第 3.6a 节;第一次试跑不需要这项批准。 |
| (无) | 段 1–8 之间 | 不需要任何操作;程序不等待。可查看每段末推送的提交(第二道核对,不构成门槛)。不要在 A100 的克隆中做 git 操作。 |
| A | `formal` 带停止码停止(ST23–ST27 除外),或不带停止码停止、崩溃 | 读 Executor 的报告(停止的步骤、停止码、已推送的记录、命令输出;R9 的预检数值)。带停止码:Executor 做第 3.12 节的自检与第 6 节的终止前核对(预期 PASS_EARLY_STOP,R1),结论推送之后 Owner 同意即可终止机器。不带停止码:R2 的 (a)(b)(c) 之后等待 Review Gate 的确认,Owner 明确同意之后才可终止机器;`formal` 在第 1 步之前停止:R4。是否、怎样重新开始由 Owner 决定。 |
| B | `formal` 以 `RESULT: PASS` 结束(第 9 步完成) | 读 Executor 的报告(下一段),由 Review Gate 给意见;然后三选一:批准 TEST 生成与评测(第 4 节,写成两份批准);或分两次批准;或**不批准 TEST**(Executor 写 `test_declined`,第 3.8 节)。等待期间机器继续计费。 |
| C | TEST 评测结束,或 TEST 路径上的任何停止(ST10,含 D1 TEST 某个领域保留的窗口 < 60(此时已推送只含停止码与每个领域的数的 `results/st10_record.json`,TEST 不能再生成;第 3.9a 节末段);标记之前的拒绝;D1 TEST 排除的两份计算不一致;R3) | 读 Executor 的报告(D1 TEST 每个领域的保留数、排除数与位置(第 3.9a 节);T1、T3、四个主比较的结论词或状态、其余报告量、最终状态、终止前核对的三个数、累计 GPU 时间、最后的提交)。终止前核对推送之后,明确同意终止机器。 |
| E | ST23–ST27(第 9 步已执行,TEST 不生成) | 不需要对 TEST 作决定。读 Executor 的报告(选择冻结记录:每个做法每个种子每个阶段的检查序列、停止步与状态、NOT_RUN 与原因;ST25 时三个种子的遗忘量;ST24、ST27 时 Z 的逐题比较或相等性核对的原因);终止前核对(PASS_EARLY_STOP)推送之后,明确同意终止机器。 |

**停点 B 的报告内容**(数值从已推送的记录中读出,写明文件名):(1) N 的 DEV 评测与 PN 各项、RAG 的 DEV 的 Acq1、Acq2、unread 准确率;(2) 每个做法每个种子每个阶段:检查的步数、种类(粗检、逐步检查、另一批的打分)与值的序列、转逐步的步、s*、停止步、状态(REACHED、NEVER、COARSE_JUMP、NOT_RUN)与原因,F-rep1 的取到次数;(3) Z 的三个种子:(i)(ii) 的结果;(4) 相等性核对 E2、E3 的结果;(5) 段 3 末的阳性对照(三个种子的 DEV 遗忘量与平均);(6) 选择冻结记录:每个做法的可比较性、TEST 清单(checkpoint 个数与 `state_sha256`);(7) DEV 上第 10 节的报告量;(8) 累计 GPU 秒数(段 T 另列)、预检的 `estimate_hours` 与 t_coarse、t_fine、预检中 F、A 的粗检、逐步检查与评测的显存、设备全名、主机名、磁盘剩余空间;(9) 最后一次推送后的提交号。

**每次停下时 Executor 写明**:运行环境(主机名、设备全名)、做到本手册的哪一节、最后的提交号、原始输出所在路径。
