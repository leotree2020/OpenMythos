## data-auditor: E2 修订第 1 轮审查（暂存树 237cdcf21fd829cad58510fe264714ba5c1da97a）

**结论：BLOCK。** A、B、C 三项全部一致。D 项有 2 处不一致，都在四个 JSON 里修订没有动过的字段，是草案留下的旧文字。

运行环境：Claude Code 远程云容器（主机名 vm），只用 CPU。Python 3.13.18，venv `/tmp/claude-0/s/078273899723/scratchpad/venv`（transformers 5.22.2、tokenizers 0.23.3、pyarrow 26.0.1）。只加载了 tokenizer 文件，没有加载模型权重。没有解码或解析任何 TEST 行，没有打开 MMLU 的 parquet。

脚本都是我自己写的，放在 `metrix/e2/audit/da_rv1_*`。只 import 了我第 1 轮自己写的 `da_r1_lib.py`，没有 import、调用或复制 Executor 的任何代码。每个脚本的完整 stdout 存为同名 `_stdout.txt`。

---

### A. 第 5 项（算力）：一致

- 命令：`/tmp/claude-0/s/078273899723/scratchpad/venv/bin/python -I -B metrix/e2/audit/da_rv1_a_compute.py`
- 输出：`/home/user/OpenMythos/metrix/e2/audit/da_rv1_a_compute_stdout.txt`，末行 `ITEM A RESULT: ALL EQUAL`

**常数与 κ**
- 常数取自 v1b 的 `preflight_record.json`（sha256 501ab27d…），与 ARM_SPACE 的 `constants_seconds` 逐位相等。
- κ 用我第 1 轮的 token 数独立算出：214284 / 77648 = 2.7596847。保留 6 位为 2.759685，与 ARM_SPACE 和 `e2_selfcheck_values.json` 一致；保留 4 位为 2.7597，与第 13 节一致。

**每次训练的检查次数（最坏情形，穷举所有情形）**
- 阶段 1（S_max 180）：最多 60 次。这出现在 a0 ≥ 0.50 时；a0 < 0.50 时更少（57 次或 15 次）。
- 阶段 2、3：150 → 50 次，300 → 100 次，180 → 60 次。
- Z：3 次。

**上限计数**（自推，与 ARM_SPACE、协议第 13 节、Executor stdout 全部相等）
- n_load 14、n_reload 39、n_save 21、n_F 2970、n_A 990、n_chk 1299、n_ev 22、n_rag_dev 1、n_test 22、n_rag_test 1。

**预期值（步数与检查次数）**
- SB1 读数：F 阶段 1 78 步 17 次（q0 = 36）、F-seq 54 步 18 次、F-rep4 126 步 42 次、A 阶段 1 60 步 11 次、A-seq 42 步 14 次。
- 假定值：F-rep1 63 步 21 次（54 × 8 / 7 = 61.71，向上取到检查步 63）、F-cons 78 步 26 次。
- 预期总计数：F 1287、A 306、chk 456。

**分段小时数**（上限 / 预期；与协议表、ARM_SPACE、Executor stdout 全部相等）

| 段 | 上限 | 预期 |
|---|---|---|
| 段 1 | 0.321 | 0.321 |
| 段 2 | 1.012 | 0.424 |
| 段 3 | 0.825 | 0.383 |
| 段 4 | 1.514 | 0.714 |
| 段 5 | 0.963 | 0.425 |
| 段 6 | 0.825 | 0.494 |
| 段 7 | 1.823 | 0.628 |
| 段 8 | 0 | 0 |
| TEST | 1.204 | 1.204 |
| 合计 | 8.486561（显示 8.487） | 4.592337（显示 4.592） |

- 上限中检查所占比例 67.743%，协议写 67.7%。
- 仅供参考，不算不一致：表中预期列各段四舍五入后相加为 4.593，合计行显示 4.592。这是逐段取整的结果。

**H**
- 条件 1：8.4866 / 0.875 = 9.6989 → 10.0。
- 条件 2：t_chk = 1.15 × 15.93 = 18.3195 秒时，上限 9.3478 / 0.875 = 10.6832 → 11.0。若取 1.15 × 实测 15.932718 秒，上限 9.3489，同为 11.0。
- **H = 11.0 小时，不超过 12 小时。** ST7 = 11.0；ST11 界限 9.625。

**ST11 余量与敏感性**
- 余量：按实测 t_chk 为 1.1384 小时；t_chk 取 1.15 倍实测值时为 0.2761 小时。协议写的 0.276 用的是后一种；若取 1.15 × 15.93，则为 0.2772。
- 上限达到界限时的 t_chk 为 19.0877 秒，是实测值的 1.198 倍。
- Z 也每 3 步检查（每个种子 10 次）时：上限 8.5795 小时，t_chk 取 1.15 倍时 9.4558 小时，都不超过 9.625。

**段 T 与磁盘**
- 段 T：0.380 小时（5 次加载、84 个 F 步、24 个 A 步、16 次检查、3 次保存、7 次重载、3 次完整评测、1 次 RAG、1 次 TEST 代码路径）。
- 磁盘：25 个 checkpoint × 6.88 GB = 172.0 GB，乘 1.2 后为 206.4 GB，建议 250 GB。

以下各处的数字逐个比对后全部相等：文件头、ST7/ST11（第 11.2 节）、第 13 节、第 15 节第 1 行与第 5 条、ARM_SPACE 的 compute / gpu / stop_codes、`e2_compute_estimate_rev_stdout.txt` 的每一行。

### B. 第 4 项（D1 DEV）：一致

- 命令：`… -I -B metrix/e2/audit/da_rv1_b_d1dev.py`（用时 1 分 27 秒）
- 输出：`/home/user/OpenMythos/metrix/e2/audit/da_rv1_b_d1dev_stdout.txt`，末行 `ITEM B RESULT: ALL EQUAL`

**输入文件**：qwen tokenizer 的 4 个文件、anchor parquet（6a3450ea…）、parcae `tokenizer.json`（e0021e26…）、`eval_sets.jsonl`（8816fe5a…），sha256 都等于 v1b 冻结 manifest 中的值。

**行首计数**（只匹配行首字节，不解码 TEST 行）
- 1200 行全部匹配行首正则。
- 每个领域：dev 100 行，test 200 行，位置 125–199 恰为 75 行。
- 这些行对应的文件行号：books 1125–1199、c4 725–799、fineweb 525–599、wikitext 925–999。

**参照数据重算**（与参考值全部相等）
- anchor 512 篇 2089e656…；Pilot 406c8801…；V1 0fc5ad81…；E2 facts ecaf8719…；`facts.jsonl` 87470d2d…。
- E2 字符串 640 个，两两不同。

**重新生成 v1b 的 D1 DEV**
- 共 400 个窗口，每个领域 100，排除数 `{'L8': 0, 'L6': 0}`。
- 规范化 sha256 = **e8350160464963e684e0c58826d53250dec4de366a716d3111aa8ec5089ce281**，等于 v1b 冻结 DAMAGE_MANIFEST 中 `d1.dev.authoring.canonical_sha256` 与 DATA_MANIFEST 中的参考值。
- 每窗口平均 id 数 248.893，等于 v1b 的值。

**E2 泄漏检查**
- L8（640 个 E2 字符串）：两种实现都命中 0 个单位。
- L6（与 512 篇锚文本共享的词 13-gram，区分大小写）：0。
- 只报告的项：token-id 13-gram 0；用 V1 字符串查 L8 为 0。

与以下各处逐项一致：Executor stdout、协议第 2.4 节、第 3 节 L6/L8 两行、第 4.2 节 D1 DEV 与 D1 TEST 两行、SPLIT_MANIFEST 中 L6/L8 的 D1 值、DAMAGE_MANIFEST 的 d1.dev（含 revision_check）与 d1.test（[125, 199]、75、300）、DATA_MANIFEST 的参考哈希。

### C. 第 1、2 项（S_max、SB1 数字、容差）：一致

- 命令：`… -I -B metrix/e2/audit/da_rv1_c_smax_sb1.py`
- 输出：`/home/user/OpenMythos/metrix/e2/audit/da_rv1_c_smax_sb1_stdout.txt`，末行 `ITEM C RESULT: ALL EQUAL`

**S_max 与 SB1 步数之比**（全部 ≥ 2.3，最小为 2.3077）

| 做法 | S_max / SB1 步数 | 比值 |
|---|---|---|
| F 阶段 1 | 180 / 78 | 2.3077 |
| A 阶段 1 | 180 / 60 | 3.000 |
| F-seq | 150 / 54 | 2.7778 |
| F-rep4 | 300 / 126 | 2.3810 |
| A-seq | 150 / 42 | 3.5714 |

- F-rep4 的对应臂是 SB1 的 F-replay，已核实 `replay` 为 true，说明文字为 4 + 4。
- SB1 只有 F-seq、F-replay、A-seq 三个臂，所以 F-rep1 与 F-cons 没有对应臂，与协议所写一致。
- 协议第 S 节与第 5.2 节表格、ARM_SPACE 的 stages、Executor stdout 中的比值行全部一致。

**第 S 节理由中的数**（SB1 F-seq 阶段 2）
- 第 24 → 36 步：Acq2 由 9/80（0.11）升到 17/30（0.57）。
- 其后每 6 步的上升：+1/12、+11/120、+23/240，即 +0.083、+0.092、+0.096，与协议一致。
- 仅供参考：引用的 Owner 原话写「约 0.09 至 0.10」，但第一次上升是 0.0833；协议在同一句里列出了三个精确值，所以不算不一致。

**容差**
- 216/240 = 0.90 = 0.80 + 0.10；204/240 = 0.85 = 0.80 + 0.05。
- ARM_SPACE 的 overshoot_tolerance（1/20、1/10、1/10）、coarse_interval_steps，以及第 6.3 节第 3 条，都一致。

### D. 四个 JSON：不一致 2 处，其余一致

- 命令：`… -I -B metrix/e2/audit/da_rv1_d_json.py`
- 输出：`/home/user/OpenMythos/metrix/e2/audit/da_rv1_d_json_stdout.txt`，末行 `ITEM D RESULT: MISMATCHES: DATA_MANIFEST files.general_test.jsonl.content: D1 TEST per-domain number; JSON strings that contradict the revised protocol (scan)`

**一致的部分**
- **格式**：草案与暂存树的四个文件都是严格合法的 JSON（无重复键，无 NaN）。`json.dumps(indent=1, ensure_ascii=False)` 加末尾换行后与文件逐字节相同。工作区等于暂存树。
- **改动范围**：
  - 列出了所有不同的叶子路径：ARM_SPACE 93 条、DATA 16 条、SPLIT 16 条、DAMAGE 36 条。
  - REVISION_CHANGES.md 第 2 部分的 66 处（ARM 46、DATA 7、SPLIT 5、DAMAGE 8）逐处核对，原值与新值都对得上，每处确实有改动。
  - 没有任何不同的叶子落在这 66 处之外。
  - 把 66 处改动应用到草案上，得到的四个文件与暂存树逐字节相同。
- **数值与协议**：S_max、τ_OS、m_R 与匹配容差 0.05、H / ST7 / ST11、上限与预期的各段小时数、D1 DEV 100 / 400 与参考哈希 e8350160…、D1 TEST 75 / 300、D2 700 / 700 与参考哈希 977d4506…、pending 为 `{}`、状态 PROTOCOL_FROZEN、四个 frozen 对象相同，全部一致。
- **附加核对（只报告）**：协议第 1 部分的 51 处原句在草案中各恰好出现 1 次。全部替换后（1.19 连同其后的空行一起删除）与暂存的协议逐字节相同。

**不一致 1**：`DATA_MANIFEST.json` 的 `files.general_test.jsonl.content`
- 现值是 `"D1 TEST windows (30 per domain)"`。
- 协议第 4.2 节、第 15 节和 `DAMAGE_MANIFEST.json` 的 `d1.test` 都写的是每个领域 75、共 300。
- 草案中就是这个值，不在 66 处之内，修订时漏改了。

**不一致 2**：`ARM_SPACE.json` 的 `reported_values[8].value`（TEST 项）
- 其中仍写 `"F-cons Acq2 secondary"`。
- 修订第 3 项之后，协议第 10.2 节 b 和第 10.3 节把 `Acq2_TEST(F-cons) − Acq2_TEST(F-seq)` 定为主比较族的 b，不再是次要量。
- 这个清单里也没有列出「F-cons 的 R（只报告）」与那句固定说明。
- 按协议第 14 节，`ARM_SPACE.json: reported_values` 就是报告清单（终止前核对会用它），所以这处不只是措辞问题。草案中同样如此，不在 66 处之内。

两处都只需改一个字符串，但改了就要在 REVISION_CHANGES.md 第 2 部分登记（变为 68 处），并且必须在冻结之前改，因为冻结后这五个文件不得再改。示例写法，供参考：
- `"D1 TEST windows (DAMAGE_MANIFEST.json d1.test; 75 per domain, 300)"`
- 把 `F-cons Acq2 secondary` 改为说明主比较族 a（R）与 b（F-cons Acq2），以及 F-cons R 只报告并附固定句。

---

### 运行后的 `git status --short`（原始输出）
```
M  metrix/e2/ARM_SPACE.json
M  metrix/e2/DAMAGE_MANIFEST.json
M  metrix/e2/DATA_MANIFEST.json
M  metrix/e2/METRIX_E2_PROTOCOL.md
M  metrix/e2/SPLIT_MANIFEST.json
A  metrix/e2/audit/e2_compute_estimate_rev.py
A  metrix/e2/audit/e2_compute_estimate_rev_stdout.txt
A  metrix/e2/audit/e2_rev_d1dev_check.py
A  metrix/e2/audit/e2_rev_d1dev_check_stdout.txt
A  metrix/e2/audit/e2_revision_apply.py
A  metrix/e2/reports/REVISION_CHANGES.md
?? metrix/e2/audit/da_rv1_a_compute.py
?? metrix/e2/audit/da_rv1_a_compute_stdout.txt
?? metrix/e2/audit/da_rv1_b_d1dev.py
?? metrix/e2/audit/da_rv1_b_d1dev_stdout.txt
?? metrix/e2/audit/da_rv1_c_smax_sb1.py
?? metrix/e2/audit/da_rv1_c_smax_sb1_stdout.txt
?? metrix/e2/audit/da_rv1_d_json.py
?? metrix/e2/audit/da_rv1_d_json_stdout.txt
?? metrix/e2/reviews/tree-237cdcf21fd8/
```
我只新建了 `metrix/e2/audit/da_rv1_*` 这 8 个文件。工作区与暂存区之间没有差异（`git diff --stat` 为空）。`reviews/tree-237cdcf21fd8/` 在我开始之前就已存在。

结论：BLOCK（1. DATA_MANIFEST.json `files.general_test.jsonl.content` 写「30 per domain」，协议为每个领域 75、共 300；2. ARM_SPACE.json `reported_values[8].value` 写「F-cons Acq2 secondary」，协议第 10.2、10.3 节已定为主比较族的 b）