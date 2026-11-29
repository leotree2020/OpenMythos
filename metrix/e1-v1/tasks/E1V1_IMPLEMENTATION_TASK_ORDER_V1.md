METRIX · E1-V1 · IMPLEMENTATION

Implementation Task Order — V1.0（Review Gate 起草，2026-11-28；Owner 批准后生效）

0. 元数据
项	值
Task ID	METRIX-E1-V1-IMPLEMENTATION-V1.0
Owner	Project Owner（Miyaji）
Executor	Claude Code（metrix 云端环境）
依据	E1-V1 协议 v1，冻结提交 9a19e70e1bc16130368caa00bd1bf6fbc126bc8c；metrix/e1-v1/PROTOCOL_FROZEN
分支	metrix-e1-v1-protocol-v1（起点 e3ea4fe16b6e422a4826829bde53845a74184635）；只做普通推送，不得 force push，不推送标签，不经 PR
工作目录	metrix/e1-v1/；例外见第 3 节第 8 条
阶段	IMPLEMENTATION（写代码 + CPU 冒烟测试）
真实权重 / GPU / TEST	都不允许：不下载、不加载 Qwen3-1.7B 权重；不使用 GPU；不生成、不读取、不统计 V1 的任何 TEST
结束状态	IMPLEMENTATION_READY → 由 Owner 决定是否租 A100
1. 一句话任务

按冻结的 E1-V1 协议实现第 10 节第 1–13 步的全部代码，使未来的 Executor 在一张 A100 80GB 上按操作手册即可完成 E1-V1；并在 CPU 上用随机初始化的同构小模型证明全流程（含 Gate D、剂量曲线、iso 点、终止前核对）可以跑通。

2. 复用 Pilot 代码的方式
不修改 metrix/e1-pilot/ 下任何文件，也不从 V1 的代码 import Pilot 的包。
需要的 Pilot 模块复制到 metrix/e1-v1/src/metrix_e1v1/ 后再改。第一个工作提交中提交 reports/impl/PROVENANCE.md：逐文件列出来源路径、来源 blob 的 git hash、改动摘要。
审查的范围是相对 Pilot 来源的差异与全部新写的代码；未改动的复制部分只需证明与来源逐字节相同（由脚本核对并入库输出）。
Pilot 的解释 B1–B25 中，协议第 0 节适用表列为适用的，原样沿用；V1 新出现的协议解释登记为 V1-I<序号>，写入 interpretations.py，状态 PENDING，交 Review Gate 每个阶段裁决一次。存在 PENDING 的解释时，正式模式的 TEST 生成器拒绝运行（沿用 Pilot 的做法）。
3. 红线（违反任一条即本任务 FAIL）
不修改协议、四个 JSON、PROTOCOL_FROZEN。发现协议有错、缺失、互相矛盾或无法按原文实现：停止，返回 HALTED 并写明原因。协议的任何改动需要 Owner 批准的新版本。
不加载、不下载真实模型权重；不使用 GPU；不生成、不读取、不统计 V1 的 TEST（定义沿用协议第 0 节与第 3 节）。D2 的 TEST 来源文件只允许求整个文件的 sha256 与读取行数。
不新增 arm、指标、门槛或步骤；不删减协议第 10 节的任何一步。
不在代码里写死协议中的数值：门槛、容差、剂量阶梯、种子、哈希、模板、ST11 公式的常数一律从冻结文件读取。
冒烟模式的输出不得写入正式结果目录，不得产生任何 Gate 结论；正式模式必须无法使用冒烟的缩减参数（有测试证明）。
不得在不同学习水平之间实现任何方法间损伤比较（协议红线 5）。
metrix/e1-pilot/ 不改动。
metrix/ 以外只允许改动两处，都在阶段 A 的第一个工作提交中完成并说明：(a) .claude/agents/code-reviewer.md 与 .claude/agents/data-auditor.md：把只指向 E1-PILOT 的路径与协议名改为「当前阶段的协议与目录，由调用文字指明；E1-V1 为 metrix/e1-v1/」，data-auditor 的可写目录增加 metrix/e1-v1/audit/；frontmatter 的 name 与 tools 行不得改动，用 git add -f。(b) 无其它。
4. 交付物（都在 metrix/e1-v1/ 下）
src/metrix_e1v1/        实现代码
tests/                  单元测试与冒烟测试
run_v1.py               唯一入口：formal / smoke / test-generate / test-evaluate / termination-check
requirements.lock       依赖锁定（版本与哈希；沿用 Pilot 的锁定，新增依赖逐个说明）
RUNBOOK_A100_V1.md      A100 操作手册
approvals/              Owner 批准的入库位置（协议第 16 节）；本任务只建立机制与模板
tasks/                  本文件原文与各阶段的 Owner 消息、Review Gate 裁决
reports/impl/           各阶段报告、PROVENANCE.md、原始输出

不提交：权重、checkpoint、冒烟输出中的大文件、任何 TEST 内容。

5. 模块要求（每个模块顶部注明对应的协议节号）
模块	协议	要点
frozen	0、13（ST12）	读取 PROTOCOL_FROZEN；从冻结提交读取协议与四个 JSON 的字节并核对；提供全部冻结常量
data	2	生成 320 条 fact、语料、DEV 问句、候选、train_S、train_Y、锚文本；与 manifest 的参考哈希比对（fact 0fc5ad81…、candidates 79600769…、train_S 7ac254f6… 等，以 manifest 为准）
damage_data	7.2	生成 D1 DEV、D2 DEV（MMLU），与参考哈希比对；TEST 部分只能由第 10 步调用
leakage	3	L1–L8；涉及 TEST 的部分只能由第 10 步调用
train	4、6.3、6.7、11	F、L、A、S、Y、Z0、P+；常数学习率与 30 步 warmup；在每个剂量点当场评测；按第 6.7 节的规则当场决定是否保存 checkpoint；L 只保存适配器
evaluate	5、7.1	事实 QA、CB、EM；D1 逐窗口 NLL；D2 对选项字母打分（四个字母的 token 须各为单个 token，否则 HALTED）；逐单位值全部写入结果文件
iso	6.4、6.5、6.8	夹逼、τ_DEV、精确有理数、插值权重、NOT_REACHED、TEST 匹配与 MATCH_FAILED、选择冻结记录
gate_d	7.5、7.6	G-D1（torch.equal）、G-D2、G-D3、G-D4、G-D5；D2_NOT_QUALIFIED；margin 与 MARGIN_RECORD
stats	8	事实指标的分层 bootstrap；D1 领域内重抽；D2 不分层；seed-average；purpose 写法
gate	9	Gate 0、Gate M 的全部比较、结论词汇、多重比较、最终状态
stops	13	ST1–ST19
compute	12	设备检查、累计 GPU 时间（H = 9 小时）、ST11 公式（常数从冻结文件读取）、磁盘检查（ST18）
approvals	16	读取并校验 approvals/<序号>_<事件>.md；未入库即拒绝执行被批准的动作（ST16）；有条件批准的条件由代码判定
testgate	9.5	ST10、TEST 标记、只评一次；沿用 Pilot 的防范对象（见 metrix/e1-pilot/tasks/IMPL_C1_RULING.md）
record	14	两份实验记录；reported_values 中每一项都写入入库的结果文件
termination	14（第 13 步）	供 data-auditor 之外的自检：确认 reported_values 的每个文件与字段都存在

确定性设置、依赖锁定、判定类代码不通过时打印 RESULT: FAIL 并以非 0 退出：沿用 Pilot Implementation Task Order V1 第 5 节。

6. 必须有的测试

除 Pilot 已有并仍适用的测试外，至少包括：

数据：manifest 列出的全部非 TEST 参考哈希由正式代码重新生成后一致；V1 与 Pilot 的 fact 不相交（L7）。
训练中途评测不改变训练：同一种子下，开启与关闭剂量点评测的两次训练，最终 state_sha256 相同。
第 6.7 节的保存规则：对大量随机生成的学习量序列（含非单调序列），凡是第 6.4 节判为合格夹逼的两个端点都已被保存。
iso：精确有理数的边界情形（恰好等于 t、恰好等于 τ_DEV）、第 1 个剂量点已 ≥ t、从未越过、非单调序列；3 个种子中任一 NOT_REACHED 则方法 NOT_REACHED；TEST 沿用 DEV 的 w；MATCH_FAILED。
L 的 checkpoint 只存适配器，重载后与训练结束时的模型输出逐位一致。
Z0：学习率为 0 时参数张量与 N torch.equal；人为把一个参数的 −0.0 改为 +0.0 时 G-D1 仍通过，而改动数值时不通过。
Gate D：G-D1 至 G-D4 各自通过与不通过；D2 条件不满足时得到 D2_NOT_QUALIFIED 且 Gate D 仍通过；D1 条件不满足时 ST14。
MARGIN_RECORD 未提交并推送时，第 6 步起的训练拒绝运行（ST15）。
结论词汇：四个词互斥且穷尽；D2_NOT_QUALIFIED 时 D2 不给结论词；主比较用 97.5% CI，次要比较用 95% CI；最终状态规则（第 9.7 节）逐条覆盖。
D1 的重抽在领域内进行；D1-all、D1-diff、D1-same 的统计量定义；D2 的损伤符号。
approvals：未入库的批准被拒绝；条件不成立的有条件批准被拒绝。
TEST 闸门：用人造的假 TEST 行在临时 Git 仓库里测试 ST10、标记与只评一次；当前状态下 TEST 生成器拒绝运行。
ST11 公式：用给定的计时量得到手算值；常数来自冻结文件。
reported_values 完整性：冒烟运行结束后，清单中的每个文件与字段都存在。
ST12：篡改任一冻结文件或数据文件的一个字节，运行立即停止。
7. CPU 冒烟测试
模型：与 Pilot 冒烟相同的做法（Qwen3 的配置类与分词器，缩小层数与 hidden size，随机初始化）；记录完整配置及其 sha256。
run_v1.py --smoke 跑通协议第 10 节第 1–9 步：数据与哈希 → 预检 → N → Gate D（Z0、P+）→ margin → 9 条曲线与 S、Y → Gate 0 → iso 点与选择冻结记录。为控制时间可缩减每遍的步数与评测集的大小，缩减只在冒烟模式生效。
随机模型学不到事实，iso 点会是 NOT_REACHED；因此冒烟另用人造的学习量与损伤序列驱动一次第 6.4–6.8、9.3–9.4 节的完整计算，证明比较与结论词的路径可以走通。
第 10–11 步：只测 TEST 生成器与闸门的拒绝行为，不生成任何 TEST。
终止前核对的演练：冒烟输出推送到一个临时的本地裸仓库后，data-auditor 在只含该仓库的新克隆中，用自写脚本从逐单位值重算 reported_values 中的全部汇总值并比对。这一步演练协议第 14 节的终止前核对，并检验清单是否完整。
冒烟输出每个文件标注 SMOKE — NOT A RESULT，所有 Gate 状态固定为 NOT_TESTED。
8. 操作手册 RUNBOOK_A100_V1.md

以 metrix/e1-pilot/RUNBOOK_A100.md 为底本改写，并写明：

机器：单张 NVIDIA A100 80GB；nvidia-smi 显示 CUDA ≥ 13.0；磁盘 ≥ 600 GB；内存 ≥ 64 GB。Runpod 的做法：只用 Container disk、不加 volume；运行期间不得 Stop；余额须足够支付全程。
在该机器上安装并启动 Claude Code 的前提（从仓库根目录、本分支启动）。
需要下载的输入及哈希（含 MMLU 的两个 parquet）。
批准的流程：每次批准先写入 approvals/ 并推送，再执行；TEST 的有条件批准如何写、条件如何由代码判定。
预检（ST11，界限 7.875 小时）与各停止条件出现时的操作；总则沿用 Pilot RUNBOOK 第 4 节。
终止前核对：data-auditor 的核对结论为 PASS 并已推送之后，Owner 才可终止机器。
预计时长与费用：依据协议第 12 节（GPU 约 6.66 小时，租用约 10 小时；按 Owner 实际支付的单价计算）。
9. 审查与修改次数上限
每个工作提交前调用 code-reviewer；涉及数据、划分、候选、损伤评测集、打分或 TEST 路径时再调用 data-auditor。调用文字写入防范对象原文与本阶段的协议路径。
每个提交两份审查各最多 2 轮；第 2 轮之后无论结论如何都停止修改该提交，提交现状与审查原文，交 Review Gate。
每一轮只修 BLOCKER，以及影响协议一致性、数据、指标、门槛、可复现性、iso 匹配、损伤测量或 TEST 隔离的 MAJOR；其余只登记到 reports/DEFERRED_MINORS.md。
报告提交与证据提交不另送审查；证据提交只 git add 明确路径。
每个阶段的提交总数以 6 个为上限；需要超过时停下报告原因。
额度不足时在阶段之间或提交之间停下，不在审查进行到一半时提交。
10. 分阶段执行（每阶段结束时提交、推送、写报告，然后停下等待下一阶段的指令）
阶段	内容	报告
A	第 3 节第 8 条的两个 agent 定义；PROVENANCE；frozen、data、damage_data、leakage、approvals；测试 1、11、15；requirements.lock	reports/impl/IMPL_A_REPORT.md
B	train、evaluate、iso、gate_d、stats、gate、stops、compute、testgate、record、termination；测试 2–10、12–14	reports/impl/IMPL_B_REPORT.md
C	run_v1.py；CPU 冒烟测试与终止前核对的演练；RUNBOOK_A100_V1.md；最终报告	reports/impl/IMPL_C_REPORT.md

每个阶段开始时：第 0 步照旧（比对 ~/.claude/ 副本；调用审查时第一句按 metrix/CLAUDE.md 第 5 节固定）；读本文件与上一阶段的报告及 Review Gate 裁决。

11. 验收（阶段 C 结束时全部满足）
测试全部通过，原始输出入库。
全部非 TEST 参考哈希由正式代码重新生成后一致；data-auditor 独立复算一致。
run_v1.py --smoke 跑通第 1–9 步；人造序列驱动的比较路径跑通；冒烟报告完整。
终止前核对的演练：data-auditor 的不一致数为 0，reported_values 无缺项。
TEST 生成器在当前状态下拒绝运行；全程没有任何 V1 的 TEST 内容产生。
正式模式无法使用冒烟的缩减参数。
每个工作提交的 code-reviewer 结论为 PASS 且无 BLOCKER；没有 PENDING 的解释（或已列明交 Review Gate）。
metrix/e1-pilot/ 无改动；metrix/ 以外只有第 3 节第 8 条的两个文件。
RUNBOOK_A100_V1.md 完整。
12. 停止条件（HALTED）

协议某处无法按原文实现或互相矛盾；实现需要读取 TEST、加载真实权重或使用 GPU；参考哈希无法复现；D2 的四个字母不是各为单个 token；需要 Owner 决定的事项。出现时立即停止并写明原因，不自行修补。

13. 最终状态

阶段 C 验收通过：IMPLEMENTATION_READY。之后由 Owner 决定是否租用 A100；正式运行另发运行指令。
