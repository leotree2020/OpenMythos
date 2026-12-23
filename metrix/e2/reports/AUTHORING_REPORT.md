# METRIX-E2 协议撰写报告(Task Order V1.0)

| 项 | 值 |
|---|---|
| Task ID | METRIX-E2 协议撰写 Task Order V1.0(`metrix/e2/tasks/E2_PROTOCOL_TASK_ORDER_V1.md`;Owner 2026-12-06 14:08 JST 批准) |
| 状态 | **AWAITING_REVIEW_GATE**。草案未冻结:没有 `PROTOCOL_FROZEN`,没有标签,没有 PR |
| 运行环境 | Claude Code 远程云容器,主机名 `vm`,仅 CPU。没有加载模型权重(只用 tokenizer 文件;自查用的 venv 中没有 torch),没有训练、评测,没有生成或读取任何 TEST |
| 分支 | `metrix-e2`;起点 `2ccc2d49093b66a101b84707f2984218632b75b5`(SB1 的结果提交,开始时已核对) |
| 第 2 轮之后仍开着的项 | code-reviewer 第 2 轮 PASS,但有 **MAJOR 2 条**(CR2-M1:DAMAGE_MANIFEST.json 未随 D1 DEV 的解码时机改写;CR2-M2:第 0 节列出的解码场合不全)。每个审查最多 2 轮,第 2 轮之后再改的内容不再有审查,所以第 2 轮之后停止修改,原样交 Review Gate(`reports/DEFERRED_MINORS.md` 第 2.1 节) |

## 1. 提交(共 5 个,上限 5 个)

| # | 提交 | 内容 |
|---|---|---|
| 1 | `0d6c5c5bdc7fcd337b51d5a76976ff260688c7e5` | 证据提交:Task Order 原文与收到时间 |
| 2 | `affaa7b624fb12a9cc1bbfdef45286030532f6ea` | 规则文件提交:`metrix/CLAUDE.md` 第 2 节补回模型、分支、工作目录与状态;第 11 节作用范围改为永久(纯文档) |
| 3 | `dc1cb9f95cdf222e900434833bf0b41497fdf616` | 草案提交:协议、四个 JSON、第四部分的自查脚本与输出(第 1 轮审查的对象) |
| 4 | `6cbc1179854533ae817866443279c49a608adbd4` | 修订提交:第 2 轮审查的暂存树 `6c0c94020f942348e77196d8808a991c440995a8`(第 1 轮 BLOCKER 1、MAJOR 5 与 data-auditor 不一致 1 处的修正),加第 1、2 轮的审查记录 |
| 5 | 本提交 | 报告提交(不经审查):本文件、`reports/DEFERRED_MINORS.md`、`reports/pushes/` |

核对(`reports/pushes/final_checks.txt`):四个提交都是 `origin/metrix-e2` 的祖先;`metrix/e2/` 与 `metrix/CLAUDE.md` 以外没有改动,`metrix/e1-pilot/`、`metrix/e1-v1/`、`metrix/e1-v1b/`、`metrix/sandbox/` 与两个 agent 定义未改;修订提交中第 2 轮审查树的 8,526 个路径逐个 blob 相同,另加的 19 个文件只有第 2 轮的审查记录;没有 `PROTOCOL_FROZEN`;没有推送标签。推送输出:`reports/pushes/push_revision_6cbc117.txt`;草案提交的推送输出没有存成文件(会话中显示 `affaa7b6..dc1cb9f9  metrix-e2 -> metrix-e2`),它是远端分支的祖先。全部为普通推送,没有 force push。

## 2. 审查结论与轮数(各 2 轮;调用的第一句照 `metrix/CLAUDE.md` 第 5 节第 6 条;每轮调用前比对 tools 行一致)

| 轮 | 对象 | code-reviewer | data-auditor(只作参考,`metrix/CLAUDE.md` 第 10 节) | 原始输出 |
|---|---|---|---|---|
| 1 | 草案提交 `dc1cb9f9` | **BLOCK**:BLOCKER 1、MAJOR 5、MINOR 19 | **BLOCK**:第 4.2 节「15」应为 10,一处;A–H 其余全部一致 | `reviews/commit-dc1cb9f95cdf/{code-reviewer,data-auditor}_r1.md`;调用文字 `*_r1_invocation.txt`;收到的调用与文件逐字相同 `*_r1_prompt_check.txt`;`step0_tools.txt`;脚本与完整 stdout `audit/da_r1_*` |
| 2 | 暂存树 `6c0c9402` | **PASS**:BLOCKER 0、MAJOR 2、MINOR 8;第 1 轮的 BLOCKER 与 MAJOR 1–5 逐条判为已解决 | **PASS**:E'、G'、A' 全部一致(结论行 `ALL EQUAL`) | `reviews/tree-6c0c94020f94/{code-reviewer,data-auditor}_r2.md`、`*_r2_invocation.txt`、`*_r2_prompt_check.txt`、`step0_tools.txt`、输入 diff `review_input_r1_to_r2.diff`;脚本与完整 stdout `audit/da_r2_*` |

审查原文由 `extract_final.py` 从 subagent 的转录逐字取出(`*_extract_stdout.txt` 记 sha256 与最后一行),未改写、未摘要。修订 1 改了什么:协议第 17 节修订 1 一行与 `review_input_r1_to_r2.diff`。

## 3. 第四部分五项的数字

全部可复算:Executor 的脚本与输出在 `metrix/e2/audit/`(`e2_selfcheck.py` → `e2_selfcheck_stdout.txt`、`e2_selfcheck_values.json`;`e2_compute_estimate.py` → `e2_compute_estimate_stdout.txt`);data-auditor 用自写的代码(没有使用 Executor 与 v1b 的代码,生成器也从条文重写,并重现了 v1b 的全部参考哈希)独立复算,结果见 `audit/da_r1_*_stdout.txt` 与 `audit/da_r2_*_stdout.txt`。

1. **两批**(`e2_selfcheck_stdout.txt` 第 42–59 行;`da_r1_bcd_split_leak_stdout.txt`):批 1、批 2 各 120 条;8 个 (stratum, relation) cell 各 15 条,两批构成相同;交集 0;并集 240 条 = 全部 learned fact。SHA-256:批 1 `16c500ac98427f241676c884357c45d712bc9e2f49c098061992019246557706`,批 2 `a4b3374a5039163d0ff07f6417e9a6e8cbf022bb9490259743aa937a563bdd0b`。3 个干扰项中是另一批答案的个数(fact 数):批 1 {0: 17, 1: 39, 2: 45, 3: 19},批 2 {0: 9, 1: 56, 2: 41, 3: 14}。同一规则用在 V1 数据上得到的正是 SB1 的两批(data-auditor)。
2. **与 v1 / v1b 及 Pilot 的 fact 重合**(第 61–83 行;`da_r1_bcd_split_leak_stdout.txt`):E2 的 320 条 fact 对 V1(= v1b)的 320 条与 Pilot 的 160 条:小写相同的字符串、reject_if、fact_id 交集、实体-关系-答案三元组、大小写敏感的相同字符串、实体、答案、L7 合计,**全部为 0**。
3. **损伤评测集排除之后的可用数量**(第 96–120 行;`da_r1_e_damage_stdout.txt`、`da_r2_e_damage_stdout.txt`):
   - D1(`eval_sets.jsonl`,每个领域 books、c4、fineweb、wikitext 相同):dev 100 行,全部是 v1 DEV,可用 0;test 200 行:Pilot TEST 第 0–24 行,v1b TEST 第 25–124 行(没有排除时),从未使用 75 行(第 125–199 行)。E2 TEST 池第 125–164 行(40),E2 DEV 池第 165–199 行(35);E2 每个领域 DEV、TEST 各 30 个窗口,各 120 个(v1b 为每个领域 100)。余量 TEST 10 行、DEV 5 行;v1b 排除数与 E2 TEST 自身排除数之和超过 10 时 E2 TEST 才可能不足 30(data-auditor 穷举 53,956 种情形核对,10 是紧的界)。test 行本轮只按行首计数,没有解码。
   - D2 DEV(MMLU validation 1,531 行):v1 DEV 用了 800,可用 731;排除 2 题(题面与 V1 DEV 相同),合格 729,取 700(用到打乱顺序的第 1,465 位);规范化 SHA-256 `977d45060e284a561d8e76dc75c326f1e8df31e9e9b216238264f5037ffc659a`;L6 0、L8 0。
   - D2 TEST(MMLU test 14,042 行,v1 记录的文件尾行数):v1b TEST 用了 800,可用至多 13,242;E2 取 700(第 10 步生成,本轮未打开)。
4. **F-rep1 中每条批 1 fact 被取到的次数**(第 121–160 行;`da_r1_f_streams_stdout.txt`;种子 101、202、303 与 909 相同):第 60 步 {0 次: 60 条, 1 次: 60 条};第 120 步 {1 次: 120 条};第 240 步 {2 次: 120 条}。F-rep4:第 60、120、240、360 步每条各 2、4、8、12 次。第 60 步时三个种子都取到过的批 1 fact 18 条。F-rep1 的批 2 部分(每步 7 句)在 240 步内一步中出现同一行的步数:101、202、303 为 0,909 为 1。
5. **三.12 的数字**(`e2_compute_estimate_stdout.txt`,修订 1 后;`da_r2_g_compute_stdout.txt`):常数取 v1b 预检实测(`metrix/e1-v1b/results/preflight_record.json`):t_F 0.2075、t_A 0.3490、t_chk 15.9327、t_ev 122.3338、t_load 5.5233、t_save 18.9085、t_reload 20.5857、G 689.56 秒;κ = 2.7597。上限:每次训练从第 3 步起每 3 步检查并训练到 S_max(240 → 80 次,360 → 120 次),n_chk 1,809。下表为分段的上限与预期(按 SB1 的步数;F-rep1 假定 63 步 12 次,F-cons 假定 78 步 26 次):

   | 段 | 上限(小时) | **预期(小时)** |
   |---|---|---|
   | 1(数据、预检、N、RAG) | 0.321 | 0.321 |
   | 2(F 阶段 1 × 3 + Z × 3) | 1.288 | 0.424 |
   | 3(F-seq) | 1.239 | 0.264 |
   | 4(F-rep4) | 1.790 | 0.555 |
   | 5(F-rep1) | 1.239 | 0.305 |
   | 6(F-cons) | 1.239 | 0.494 |
   | 7(A-seq) | 2.530 | 0.508 |
   | 8(选择冻结记录) | 0 | 0 |
   | TEST | 1.204 | 1.204 |
   | 合计(计入 H) | 10.850 | **4.075** |

   检查占上限的 73.8%。预期 4.07 小时在 Review Gate 粗算的 3.5–4.5 小时之内。GPU 试跑(段 T,不计入 H)0.380 小时。草案(`dc1cb9f9`)中的上限 10.571、预期 3.955 小时:修订 1 因 a_0 规则(第 6.2 节)改为现值。

## 4. H 与磁盘的建议值

- **H = 12.5 小时**(规则:使上限 ≤ 0.875 × H 的最小值,向上取到 0.5 小时;10.850 / 0.875 = 12.400)。ST11 界限 10.9375 小时,**余量只有 0.088 小时**:其它常数如 v1b 时,预检实测的 t_chk 达到 16.11 秒(比 v1b 的 15.93 秒高 1.1%)就会触发 ST11。供参考:H = 13.0 时界限 11.375 小时,余量 0.525 小时。另见 DEFERRED_MINORS DA2-o1(若 Z 也按第 6.2 节检查,按规则应取 13.0)。
- **磁盘 ≥ 250 GB**:完整 FP32 checkpoint 最多 25 个(正式 21、预检 1、试跑 3)× 6.88 GB = 172.0 GB,× 1.2 向上取到 50 GB。

## 5. 待决字段

1. H(建议 12.5 小时;见第 4 节)。
2. D1 DEV `general_dev.jsonl` 的参考哈希:撰写时没有解码 E2 DEV 池(它在来源文件的 test 划分中);第 4.2 节(甲)冻结前生成,或(乙)段 T 第一次生成;草案按(乙)。

## 6. 与 Task Order 有出入或需要 Review Gate 决定的地方

协议第 15 节末列出了 5 项(1–5),其余见下面与 `reports/DEFERRED_MINORS.md`。

1. **第 2 轮仍开着的 MAJOR**:CR2-M1(DAMAGE_MANIFEST.json 的 `d1.dev` 仍写「只在第 1 步解码」,参考哈希的存放处与四个 JSON 的优先规则);CR2-M2(第 0 节的解码场合应穷举)。未修,交 Review Gate。
2. 第 0 节:E2 DEV 池取自来源文件 test 划分的行,这是对 v1 第 0 节「读取 TEST 数据」定义的补充;D1 DEV 的解码时机(甲)/(乙)(协议第 15 节清单第 1 项)。
3. 第 4.2 节:v1b 的 TEST 行在 E2 的第 10 步重新生成 v1b 的两个 TEST 文件、按 SHA-256 核对后才确定(本轮没有读取 v1b 的 TEST 记录;会话中读取 `metrix/e1-v1b/results/test_details/` 被拒绝,之后未再尝试)。code-reviewer 建议可引用 v1b ST10 记录中的排除计数(为空)在冻结前写明 v1b D1 TEST 为第 25–124 行(CR1-m1(b)),是否可以由 Review Gate 决定(清单第 2 项)。
4. 第 S 节:粗检 12 步与 τ_OS = 0.05 在阶段 2 的超调风险(F-seq 超调即 ST26,整个实验停止)(清单第 3 项)。
5. 第 6.2、6.3 节:a_0 的读法(a_0 ≥ 0.50 时从第 3 步起每 3 步检查;a_0 ≥ 0.80 时训练 0 步、REACHED)与第 10.2 节 F-cons 的读法(F-cons 的 R 主要由构造决定)(清单第 4 项)。
6. 第 13 节:H = 12.5 小时时 ST11 的余量只有 0.088 小时(清单第 5 项;本报告第 4 节)。
7. 规模缩小:D1 每个领域 DEV、TEST 各 30(v1b 为 100),D2 700 题(v1b 为 800);D1 的 E2 DEV、TEST 都取自来源文件的 test 划分,按位置分开(没有按种子抽样的余地)。
8. 方向依据:Task Order 一所说的项目方向文件第 4b 节与第 6 节在仓库中没有找到,协议第 1 节如实写明。
9. 复习取句「按固定种子排定的顺序循环取」实现为每轮用该种子重新打乱(与 SB1 相同;CR1-m17)。
10. A-seq 不可比较时,A 阶段 1 的 checkpoint 不进 TEST 清单,相对 Task Order 三.8 是收窄(CR1-m18)。
11. 比 Task Order 更严的新增:Z 另核对参数逐值相等与批 2 的候选分数;次要指标中的 D1-same;E1 的重训核对(code-reviewer 第 1 轮 (g) 第 14 项)。
12. RAG 的检索与拼接定义由 Executor 给出(第 8 节);κ 的口径为每问 4 个候选完整打分输入的 token 数之和,协议未写明口径(DA1-o1)。
13. 跨批干扰项(候选中有另一批的答案)对 Acq1、Acq2 与干扰量的影响写在 Non-claims。
14. F-rep1 的批 2 部分每步 7 句,一步内可能出现同一行(种子 909 在 240 步内有 1 步)。
15. 预检常数 G 沿用 v1b(含 L 的部分,偏保守)。
16. E2 不生成 `train_S.jsonl`、`train_Y.jsonl`;新增停止码 ST23–ST27 与最终状态词 NO_FORGETTING,报告量的 EMPTY、UNDEFINED。
17. PN 在 DEV 上判定,`Acc_CB(N)` 需要 N 的 TRAIN 闭卷(段 1 第 3 步)。
18. 审查记录的位置:`metrix/CLAUDE.md` 第 5 节第 5 条写 `metrix/e1-pilot/reviews/<commit-hash>/`;Task Order 不许改 `metrix/e1-pilot/` 下的已有文件,本轮按 v1b 的做法写在本阶段目录 `metrix/e2/reviews/`。data-auditor 的写入目录:其定义只列 e1-pilot、e1-v1 的 audit 目录,本轮由调用文字指定为 `metrix/e2/audit/`(与 v1b 撰写时相同;DA1-o4)。
19. 流程:草案提交在第 1 轮审查之前已推送(X-1);第 2 轮 code-reviewer 的调用文字把第 1 轮 MINOR 数写成 18(实为 19,X-2);`e2_selfcheck.py` 文档字符串对 v1b 包出处的误写(X-3);撰写时一次 import 在 `metrix/e1-v1b/src/metrix_e1v1b/` 下生成了被忽略的 `__pycache__/`,未删除(X-4)。
20. 本轮会话中,环境的 stop hook 三次要求提交并推送未提交的改动;为遵守 Task Order 的提交上限(5 个,各有用途)与「审查的树 = 提交的交付物」,在审查进行中没有提交,审查结束后按计划提交。

## 7. 登记未修的条目

`reports/DEFERRED_MINORS.md`:审查产生的 **37 条**(第 1 轮 code-reviewer MINOR 19、data-auditor 观察 5;第 2 轮 code-reviewer MAJOR 2、MINOR 8、data-auditor 观察 3),另有 Executor 自己发现的出入 4 条(X-1 至 X-4),合计 41 条(其中内容重复的见该文件第 4 节)。
