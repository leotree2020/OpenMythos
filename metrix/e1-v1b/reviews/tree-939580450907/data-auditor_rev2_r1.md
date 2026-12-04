## data-auditor 报告：METRIX-E1-V1B 修订 2，第 1 轮数据审计

**审计对象**：暂存树 `939580450907214d3410f4102ea0b4aedae53ab2`，基准 `c7ef183d459115f63b9abfd068cd7cb4e3d5ef33`。
**运行环境**：主机 `vm`，Claude Code 云端容器，只用 CPU，Python 3.13.18，只用标准库。没有加载 tokenizer 或模型权重，没有读取或生成 TEST，没有 import、调用或复制 Executor 的检查代码。
**写入**：只在 `metrix/e1-v1b/audit/` 下新建了 `da_rev2_r1_*` 文件，没有改动已有文件。

结论是 PASS：没有 BLOCKER，没有 MAJOR，只有 1 条 MINOR，可登记不修。

### A. 第 2 项的数字（H = 12 小时）

- **脚本**：`/home/user/OpenMythos/metrix/e1-v1b/audit/da_rev2_r1_a_numbers.py`
- **stdout**：`/home/user/OpenMythos/metrix/e1-v1b/audit/da_rev2_r1_a_numbers_stdout.txt`
- **命令**：`python3 -I metrix/e1-v1b/audit/da_rev2_r1_a_numbers.py`

**怎么算的**
- 常数从被审计树第 12 节的公式行解析，与 `TARGET_SPACE gpu.st11_estimate` 一致（OK）。
- 第 12 节写明「G 取 v1 的 G 加预检中 3 次检查」，所以 t_chk 的系数是 836 + 3 = 839。
- 实测值按 `preflight_record.json` 中的十进制字面值取精确有理数。该文件在树、c7ef183 与工作区三处相同。

**原始输出（摘录）**
```
E(25 s) = 9.102037478433 h ; E(30 s) = 10.267315256211 h ; 都 ≤ 10.5 h（余量 1.3979625215 h / 0.2326847437 h）
H = 12 h  : t_chk = 41612264124221673/1342400000000000 s = 30.998408912560841... s（最简分数）
            向下舍入 30.99；E(30.99) = 10.498040256 h ≤ 10.5: True；E(31.00) = 10.500370811 h > 10.5: True
H = 10.5 h: t_chk = 34052264124221673/1342400000000000 s = 25.366704502548922... s；向下舍入 25.36；
            E(25.36) = 9.185937478 ≤ 9.1875: True；E(25.37) = 9.188268033 > 9.1875: True
若按二进制浮点读实测值：t_chk(H=12) 相差 -2.0e-16 s，向下舍入仍为 30.99
problems (mismatches): 0
```

**比对结果：全部一致**
- **第 12 节「H 的确定」**：精确分数、30.998408912…、30.99、E(30.99) = 10.49804…、E(31.00) = 10.50037…、25.3667、25.36、10.40、9.1875、9.102、10.267，各项都相符。写出的小数都是截断，不是向上舍入。
- **第 12 节其它处**：「GPU 累计时间上限 H」一条相符；估算表的 6.77/8.0、9.10/10.5、10.27/12.0 相符。
- **第 13 节**：ST7 = 12 小时，ST11 界限 = 0.875 × 12 = 10.5 小时。
- **第 10 节**：算力边界一句相符。
- **文件头「待决字段」与第 15 节两行**：相符。
- **TARGET_SPACE**：`gpu.gpu_hours_limit` = 12；`st7`、`st11_bound`、`st11_t_chk_at_bound`、`estimate_hours`、`gpu_hours_limit_rule`、`gpu_hours_limit_reason`、`t_chk_planning_value_seconds` = 25.0 都相符；`pending` = []；`owner_decisions` 两项（12 小时、25 秒）相符。
- **Executor 的 OWNER H 部分**：逐项相符，所有「…」处的数字都是截断。

**向上舍入写法的扫描**
- 正文中关于 t_chk 或 ST11 的命中数为 0。
- 「25.37」只出现在第 17 节第 476 行，那里是引用被删去的旧句。
- 正文与 TARGET_SPACE 中出现的 25.3667、25.36、30.998408912、30.99 都不超过精确值。31.00 只作为「E > 界限」的那一步出现。

**说明（不算发现）**
- 「约 0.37 秒」是余量 0.3667 秒四舍五入的结果，原文来自 Owner 指令，不是界限。
- Executor 输出中把 25.3667 标为「(exact」，实际是截断值，偏安全的方向；这只是报告文件里的措辞。

### B. 第 1 项：用修订 1 的判定程序核对更正后的规则

- **脚本**：`/home/user/OpenMythos/metrix/e1-v1b/audit/da_rev2_r1_b_stoprules.py`
- **stdout**：`/home/user/OpenMythos/metrix/e1-v1b/audit/da_rev2_r1_b_stoprules_stdout.txt`
- **命令**：`python3 -I metrix/e1-v1b/audit/da_rev2_r1_b_stoprules.py`

**程序怎么搭的**
- `decide_rev1` 等 6 个函数原样复制自我的 `da_rev1_r1_b_stoprules.py`。脚本从树中读出原文逐字比对，结果为 True。
- 复制后的 `decide_rev1` 重现了修订 1 的输出：3087 种组合，G2 为 20，G1 为 2646，各类计数相同（True）。
- `decide_rev2` 按被审计树的条文改写：第 6.4 节第 5 条、第 10 节 c 款、第 9.6 节、第 6.8 节第 2 条、第 14 节、ST21、ST22。

**条文核对（B0，27 项全部 True）**
- 第 1 项的替换文字（标点归一后）出现在第 6.4 节第 5 条与第 10 节 c 款。
- 旧句「t = 0.80 与 t = 0.70 都记为 NOT_REACHED」「也记为 NOT_REACHED」「以上两种情形」「有种子记为 NOT_RUN」在第 17 节以外都已不存在。
- 第 9.6 节、第 6.8 节第 2 条、第 14 节 (c) 与末句、`iso.method_rule`、`segments.method_early_end`、`segments.ST21` 都已更正。
- ST21、ST22 两行与第 10 节 d–g 款和 c7ef183 相同。

**(i) 最后一个种子 303 触发**

| 场景 | 0.70 的状态 | TEST 清单 | 最终状态 |
|---|---|---|---|
| S7（A-303 在 0.80 超调，在 0.70 三个种子都 REACHED） | A 在 0.70 COMPARABLE，在 0.80 NOT_REACHED | 加入 A-101@150、A-202@150、A-303@135 | 由 TEST 决定 |
| S7n（A-303 在 0.80 为 NEVER，在 0.70 REACHED） | A 在 0.70 COMPARABLE | 加入 A-303@195 等三项 | 由 TEST 决定 |
| S7L（L-303 触发） | L 在 0.70 COMPARABLE | 加入 L 的 0.70 checkpoint | 由 TEST 决定 |
| S7o（A-303 在 0.70 也超调） | A 在 0.70 NOT_REACHED | 不列入 A | 由 TEST 决定 |
| S7z、S7y（A-303 在 0.70 为 NEVER） | A 在 0.70 NOT_REACHED | 不列入 A | 由 TEST 决定 |
| S7x、S7w（101 或 202 在 0.70 超调） | A 在 0.70 NOT_REACHED | 不列入 A | 由 TEST 决定 |
| S7b（F-303 在 0.80 为 NEVER）→ ST21 | F 在 0.70 COMPARABLE | 空 | NOT_REACHED (ST21) |
| S7FA（同 S7b，但 L 为 EXCLUDED） | F 在 0.70 COMPARABLE | 空 | NOT_REACHED (ST21) |
| S7AL（A-303 与 L-303 都触发）→ ST22 | A、L 在 0.70 都 COMPARABLE | 空 | NOT_REACHED (ST22) |
| S7c（A-303 触发，L 为 EXCLUDED）→ ST22 | A 在 0.70 COMPARABLE | 空 | NOT_REACHED (ST22) |

S7AL 与 S7c 中，DEV 上 0.70 的 A−F（S7AL 另有 L−F）比较会被计算（第 6.8 节第 5 条）。

**(ii) 第 1 或第 2 个种子触发时**
场景 S1c、S2、S2b、S2c、S2d、S3、S4、S4b：有 NOT_RUN，所以该方法在 0.70 不可比较。即使触发的种子和它之前的种子在 0.70 都是 REACHED（S2b、S2c、S2d、S4b），结果也一样。

**(iii) ST21**
- S4、S4b、S7b：A、L 共 6 个种子都记为 NOT_RUN，原因中记了停止码 ST21。
- S4x、S7FA（L 为 EXCLUDED）：只有 A 的 3 个种子为 NOT_RUN，L 的种子仍为 NOT_REACHED(EXCLUDED)。

**(iv) 终止前核对的分类**
- 采用的读法：情形 (c) = 发生方法内提前结束，且有种子为 NOT_REACHED 或 NOT_RUN。
- 输入另加 Owner 是否批准 TEST，以及是否发生不带停止码的崩溃。
- 所有场景和两次穷举中，分类都唯一：

```
3180 of 3180（修订 1 的穷举）；150464 of 150464（扩展穷举，139968 种组合）；not unique: 0
```
- 发生崩溃时一律为 FAIL：末句如此规定；而且 (iii) 只给 (a)、(b) 写了 NOT_PRODUCED 的原因。
- 修订 1 的 G2：S7 一类场景按旧条文字面读，没有任何一类结论；按新条文为 PASS_EARLY_STOP (c)。G1、G3 也已关闭。

**(v) 与修订 1 程序的差异**
两次穷举的不变式违反数都是 0。差异只有以下三类，UNEXPECTED 为 0：

| 类别 | 内容 | 修订 1 的穷举 | 扩展穷举 |
|---|---|---|---|
| K1 | 由 303 触发、且三个种子在 0.70 都 REACHED 的方法，在 0.70 由 NOT_REACHED 变为 COMPARABLE | 1078 | 10656 |
| K2 | 没有停止码时，TEST 清单恰好增加 K1 方法在 0.70 的 checkpoint | 20 | 512 |
| K3 | ST21 且 L 为 EXCLUDED 时，L 的种子不再列入 NOT_RUN | 1176 | 36288 |

- K3 只是记录标签。我在修订 1 的程序里把这些种子记为 NOT_RUN，而修订 1 与修订 2 的条文都把它们记为 EXCLUDED。K3 不改变任何可比较状态、TEST 清单或最终状态。
- 停止码、主比较族、最终状态与 0.80 的状态都没有改变。
- 判定中没有用任何损伤数值：判定函数里没有损伤量的标识符；每个场景都附上随机损伤值重新判定，结果全部相同。

**发现**
- **MINOR R2-1**（第 14 节「提前结束」(iii)，以及 `TARGET_SPACE segments.termination_check`）：其中写「未运行的主实验种子逐条列为 NOT_RUN」或「seeds not run as NOT_RUN」，没有第 4c 项给第 6.8 节第 2 条和第 9.6 节加上的「L 为 EXCLUDED 时仍为 EXCLUDED」这一例外。具体条文已经决定了标签，任何判定都不依赖这句话；修订 1 时同样的措辞就已存在。建议登记，不修。
- **说明**：若把情形 (c) 的第二个分句单独当作条件，会与 PASS 重叠（3326 例）。条文不支持这种读法，不算发现。

### C. 五个文件

- **脚本**：`/home/user/OpenMythos/metrix/e1-v1b/audit/da_rev2_r1_c_files.py`
- **stdout**：`/home/user/OpenMythos/metrix/e1-v1b/audit/da_rev2_r1_c_files_stdout.txt`
- **命令**：`python3 -I metrix/e1-v1b/audit/da_rev2_r1_c_files.py`，并另用 `git cat-file -p <tree>:<path> | sha256sum` 交叉核对

**sha256（从被审计树读出）**
```
827cd6aa01a78e2c97e2a1d430d9c33b5734750b6cfceab765d8e445735f7435  METRIX_E1V1B_PROTOCOL.md
2a35d40c7192b4f8df2dfa765714340009070d9b3e4b750cee994ae78c3e6767  DATA_MANIFEST.json
667943a503204d689dc7baef48583652b6947ad62694825995ac6a0d9d64a40b  SPLIT_MANIFEST.json
5a05e5e7ffef7829328f2edbed2c15d4a52f2d99c4052cf30ef57a4a672588cd  DAMAGE_MANIFEST.json
0e7933497673a639b4c93aaec380b0314f6f286e084c6ac8d74bbe73710f3808  TARGET_SPACE.json
```

**核对结果**
- 五个文件都与工作区相同，与 Executor 的 `make_rev2_changes_stdout` 一致。
- 三个复制的 JSON 与 `9a19e70e:metrix/e1-v1/` 下的同名文件逐字节相同，与 c7ef183 相同，也与协议第 0 节写的 sha256 相同。
- TARGET_SPACE.json 能严格解析（拒绝重复键）。version 为 v1b，status 为 PROTOCOL_FROZEN。
- `frozen` 的批准人、日期 2026-12-05、收到时间 2026-12-04T15:26:53Z、原文路径、条件、PROTOCOL_FROZEN 文件与标签 `metrix-e1-v1b-frozen`，都与文件头、第 0 节和指令记录一致。
- 格式与 v1 的 DOSE_SPACE 相同。区别是用 approval_date_jst 加 received_utc 代替 v1 的 approval_utc；指令只给了批准日期，没有给批准时刻，所以这样写合理。
- c7ef183 到被审计树之间，TARGET_SPACE 有 51 个叶子路径改动，全部归到指令第一部分的各项，没有归不进去的：

```
per item: {'1': 2, '2': 35, '4c': 1, '4d': 2, '5': 11}; unmapped: []
```
- 段 4–6 的种子顺序没有改动（第 3 项）。Executor 的编辑清单覆盖的项与此相同。

### D. 改动范围与数据哈希

- **脚本**：`/home/user/OpenMythos/metrix/e1-v1b/audit/da_rev2_r1_d_scope.py`
- **stdout**：`/home/user/OpenMythos/metrix/e1-v1b/audit/da_rev2_r1_d_scope_stdout.txt`
- **命令**：`python3 -I metrix/e1-v1b/audit/da_rev2_r1_d_scope.py`

**原始输出（摘录）**
```
git diff --name-only c7ef183 93958045 -- . ':(exclude)metrix/e1-v1b'  ->  ''
git diff --name-only a8de7a43 93958045 -- . ':(exclude)metrix/e1-v1b'  ->  ''
git diff --cached --name-only 93958045  ->  ''
64-hex 多重集合，c7ef183 与树相同：协议 4/4、DATA 20/20、SPLIT 34/34、DAMAGE 11/11、TARGET_SPACE 1/1（全部 True）
```

**另外核对的一项（D3）**
- 第 17 节修订 1 一行新引用了几个 git 对象名。提交 `31bee3f3` 的时间为 2026-12-04 14:17:21 UTC，相符。
- 树 `1154ce89` 的对象不在本克隆中。我在 Python 中重算了 `31bee3f3` 的树去掉 15 个审查记录后的哈希，结果正是 `1154ce89…`，因此第 17 节这一行写的内容属实。

### 未涵盖的部分
本轮只做了调用文字指定的 A–D。仓库定义中的常规复算项目 1–4（数据与模板哈希、泄漏检查、候选可行性、split）这次没有重跑：本次改动没有触及任何数据、split、候选集或泄漏检查代码，三个 manifest 与 v1 冻结提交逐字节相同，所有 64 位哈希没有变化。这些项目的结论仍以之前各轮审计为准。另外，按 metrix/CLAUDE.md 第 10 节，data-auditor 目前是「待验证」状态，本 PASS 仅作参考。

### git 操作与 `git status --short` 原始输出
我只运行了读取类的 git 命令：cat-file、show、diff、diff-tree、ls-tree、rev-parse、log、status。另外在开始时运行过一次 `git write-tree`，它不改工作区和暂存区，输出等于被审计树。

下面的输出也保存在 `/home/user/OpenMythos/metrix/e1-v1b/audit/da_rev2_r1_git_after.txt`。`reports/freeze/make_protocol_frozen.py` 和 `reviews/tree-939580450907/` 下新增的文件不是我写的，看时间戳是 Executor 在本次审计期间生成的（前者 15:41:01）。
```
M  metrix/e1-v1b/METRIX_E1V1B_PROTOCOL.md
M  metrix/e1-v1b/TARGET_SPACE.json
A  metrix/e1-v1b/reports/REVISION_2_CHANGES.md
M  metrix/e1-v1b/reports/authoring/compute_estimate_v1b.py
M  metrix/e1-v1b/reports/authoring/compute_estimate_v1b.txt
A  metrix/e1-v1b/reports/revision2/make_rev2_changes.py
A  metrix/e1-v1b/reports/revision2/make_rev2_changes_stdout.txt
A  metrix/e1-v1b/reports/revision2/rev2_protocol_edits.py
A  metrix/e1-v1b/reports/revision2/rev2_target_edits.py
?? metrix/e1-v1b/audit/da_rev2_r1_a_numbers.py
?? metrix/e1-v1b/audit/da_rev2_r1_a_numbers_stdout.txt
?? metrix/e1-v1b/audit/da_rev2_r1_b_stoprules.py
?? metrix/e1-v1b/audit/da_rev2_r1_b_stoprules_stdout.txt
?? metrix/e1-v1b/audit/da_rev2_r1_c_files.py
?? metrix/e1-v1b/audit/da_rev2_r1_c_files_stdout.txt
?? metrix/e1-v1b/audit/da_rev2_r1_d_scope.py
?? metrix/e1-v1b/audit/da_rev2_r1_d_scope_stdout.txt
?? metrix/e1-v1b/audit/da_rev2_r1_git_after.txt
?? metrix/e1-v1b/reports/freeze/
?? metrix/e1-v1b/reviews/tree-939580450907/
```

结论：PASS