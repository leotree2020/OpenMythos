"""Apply the RUNBOOK sync of the implementation-ruling patch (Owner message C item 5) to the file given; __WORK__ is the
work commit hash (second argument)."""
import sys
p, work = sys.argv[1], sys.argv[2]
t = open(p, encoding="utf-8").read()
SRC = "`tasks/E2_IMPL_RULING_OWNER_MESSAGE.md`"
E = []
def rep(old, new):
    assert t.count(old) == 1, (t.count(old), old[:80])
    E.append((old, new))

# 1. preamble item 2
rep("2. **没有 PENDING 的解释**。`src/metrix_e2/interpretations.py` 中实现阶段登记的 E2-I1–E2-I13 都是 PENDING,须由 Review Gate 裁决并在 CPU 环境中改为 ACCEPTED、提交推送(租用的机器上不改代码,下一段)。有 PENDING 的解释时,TEST 的两条命令(`test-generate`、`test-evaluate`)一律拒绝(`testgate.authorize`、`testgate.verify`、`leakage.verify_authorization`;实现任务 C 部分第 7 项);`gpu-trial` 与 `formal` 不检查这一点。没有裁决就租卡,`formal` 跑完之后 TEST 必然被拒绝。第 3.1 节的核对命令打印 `pending: None` 才继续。",
    "2. **没有 PENDING 的解释**(已完成)。实现阶段登记的 E2-I1–E2-I13 已由 Review Gate 裁决(2026-12-06,Owner 批准;" + SRC + "):全部 ACCEPTED,E2-I4 的文字按代码改写(Z 的前瞻含 2 × t_reload),E2-I7 取读法 (a)(第 3.9a 节末段);已在 CPU 环境中写入 `src/metrix_e2/interpretations.py` 并提交推送(工作提交 `" + work + "`),`pending()` 为 `[]`(原始输出:`reports/ruling/`)。这道防线仍在代码中:有 PENDING 的解释时,TEST 的两条命令(`test-generate`、`test-evaluate`)一律拒绝(`testgate.authorize`、`testgate.verify`、`leakage.verify_authorization`;实现任务 C 部分第 7 项);`gpu-trial` 与 `formal` 不检查这一点。租用的机器上不改代码(下一段);第 3.1 节的核对命令打印 `pending: None` 才继续。")

# 1b. preamble item 5: the patch's smoke and drills
rep("终止前核对的三次演练,都已在 CPU 环境完成(实现阶段的报告,`reports/impl/`)。",
    "终止前核对的三次演练,都已在 CPU 环境完成(实现阶段的报告,`reports/impl/`);解释裁决补丁之后的测试、冒烟与两次演练(`normal`、D1 TEST < 60 的 `st10_d1`)在 `reports/ruling/`。")

# 2. disk: the table row and the Runpod paragraph
rep("脚本的 300 GB 比协议的建议更严,以脚本为准。",
    "脚本的 300 GB 比协议的建议更严,以脚本为准;租用时 **Container disk ≥ 350 GB**(下文 Runpod 的做法)。")
rep("- **只用 Container disk,不加 Volume**;大小按“根分区可用 ≥ 300 GB”选:镜像本身也占用根分区,建议 Container disk ≥ 350 GB(`owner_setup_a100.sh` 以 `df` 测得的可用空间为准,按 10^9 字节计 GB)。",
    "- **只用 Container disk,不加 Volume**;**Container disk ≥ 350 GB**(要求,不是建议;Owner 的解释裁决补丁消息 C 部分第 5 项," + SRC + "):镜像本身也占用根分区,350 GB 使根分区可用 ≥ 300 GB(`owner_setup_a100.sh` 以 `df` 测得的可用空间为准,按 10^9 字节计 GB;< 300 GB 时以非 0 退出,即停止、退租)。")

# 3. section 3.1: the expected output
rep("(实现阶段结束时的输出为 `pending: interpretations not yet ruled by Review Gate: E2-I1, …, E2-I13`。)",
    "(实现阶段结束时的输出为 `pending: interpretations not yet ruled by Review Gate: E2-I1, …, E2-I13`;解释裁决补丁的工作提交 `" + work + "` 之后为 `pending: None`,CPU 环境中的原始输出见 `reports/ruling/`。)")

# 4. section 3.9: test-generate
rep("授权(**没有 PENDING 的解释**;已推送的选择冻结记录,**写明停止码或 TEST 清单为空即拒绝**;已推送的 `test_generation` 批准且条件成立)、ST12;然后(协议第 4.2 节):",
    "授权(**没有 PENDING 的解释**;已推送的选择冻结记录,**写明停止码或 TEST 清单为空即拒绝**;**TEST 评测在写标记之后要读的内容齐全**;已推送的 `test_generation` 批准且条件成立)、ST12;读入数据目录之后、读任何 TEST 来源行之前,再核对一次 TEST 评测要读的内容(含 F-rep1 的 draws 覆盖 batch 1)。这项核对(`testgate.check_test_inputs`;解释裁决补丁 B 部分第 1 项)要求选择冻结记录与各 run 记录中 TEST 评测要读的全部内容存在且可解析:每个做法的 `comparable`;TEST 清单每个 checkpoint 的 run、步、`state_sha256`、`uses`(符合协议第 9 节),与已推送的 run 记录中该步 checkpoint 的 `state_sha256` 相同、`path` 与 `bytes` 可读;在 TEST 上 NOT_REACHED 的比较所需的 DEV 值(`dev_values.comparisons`);F-rep1 的 `draws`;可比较做法的 `cost`。缺任何一项:拒绝(`IMPLEMENTATION_FAIL: TEST path refused: … lacks what the TEST evaluation reads after the TEST marker …: <缺的项>`),exit ≠ 0,不生成 TEST,不写任何文件。然后(协议第 4.2 节):")
rep("带停止码的停止(ST10、ST12):子进程写出停止文件(含每个领域的排除数与位置),`test-generate` 写出并提交第 10–12 步的实验记录(TEST 不评测),最后一行 `RESULT: FAIL`(`exit=1`)→ **停点 C**。",
    "带停止码的停止(ST10、ST12):子进程写出停止文件(含每个领域的排除数与位置),`test-generate` 写出并提交第 10–12 步的实验记录(TEST 不评测),最后一行 `RESULT: FAIL`(`exit=1`)→ **停点 C**。D1 TEST 某个领域保留的窗口 < 60 的 ST10 另外写入、提交并推送只含停止码与每个领域的数的 `results/st10_record.json`(解释 E2-I7 (a);第 3.9a 节末段)。")

# 5. section 3.9a: the < 60 paragraph
rep("某个领域保留的窗口 < 60:`test-generate` 以 ST10 停止(上一段),输出 `STOP at step 10 (stop ST10; TEST not evaluated): D1 TEST: kept windows {<领域>: <保留数>}, fewer than 60 in a domain (protocol 4.2)`,第 10–12 步的实验记录写明每个领域的排除数与位置;TEST 不评测;停点 C。此时不写 `results/st10_record.json`(与 v1b 相同:ST10 记录只在 TEST 部分之后写);每个领域的排除数与位置在停止文件(`--stop-record`,必填)与已提交并推送的第 10–12 步实验记录(`d1_test`)中。这是解释 E2-I7 的读法;code-reviewer(工作提交 1 第 1 轮 MAJOR 2)提出的另一读法(在这个 ST10 上也写入并推送只含计数与位置的 `st10_record.json`)交 Review Gate 二选一;E2-I7 为 PENDING 时 TEST 的两条命令一律拒绝。",
    "**某个领域保留的窗口 < 60**(解释 E2-I7,读法 (a):Review Gate 裁决,2026-12-06," + SRC + " A 部分第 3 项):`test-generate` 以 ST10 停止,TEST 不写出、不评测,停点 C。Owner 看到:\n\n"
    "1. **`test-generate` 的输出**:子进程以 ST10 的回溯与 `RESULT: FAIL` 结束(它在此之前已写出停止文件、提交并推送 ST10 记录;提交号用 `git log -1 --format=%H -- metrix/e2/results/st10_record.json` 查看);然后 `STOP at step 10 (stop ST10; TEST not evaluated): ST10 -> BLOCKED: D1 TEST: kept windows {'<领域>': <保留数>}, fewer than 60 in a domain (protocol 4.2)`(只列保留数 < 60 的领域)、`the experiment record: committed and pushed <提交号>`,最后一行 `RESULT: FAIL`(`exit=1`)。没有上文第 1 项那四行 `D1 TEST <领域> kept …`(它们只在 TEST 生成完成时打印)。\n"
    "2. **`results/st10_record.json`**(单独一个提交,已推送;提交说明 `metrix: E2 ST10 record (protocol 12 TEST step 10: ST10, a D1 TEST domain with fewer than 60 kept windows; …)`):只有两个字段:`stop` = `{\"code\": \"ST10\", \"reason\": \"D1 TEST: kept windows {…}, fewer than 60 in a domain (protocol 4.2)\"}`;`d1_test.domains.<领域>` = `{\"rows\": 75, \"kept\": <保留数>, \"excluded\": <排除数>, \"excluded_positions\": [<行位置>…], \"excluded_reasons\": {\"<行位置>\": \"L8\" 或 \"L6\"}}`(四个领域都有)。不含任何 TEST 文件、哈希、TEST 文本或计数:没有 `files`、`v1b_regeneration`、`counts`、`exclusions`、`test_load`(`testgate.st10_stop_record`)。\n"
    "3. **停止文件**(`--stop-record`,`<work>/test_generate_stop_<开始时间>.json`,仓库外)与**第 10–12 步的实验记录**(已提交并推送;Stop Conditions 的 `stop.d1_test`、Actual 的 `d1_test`;`records_written` 为 `[\"results/st10_record.json\"]`):同一组每个领域的数,另有 `kept_total`、`minimum`(60)、`positions`(125–199)。与补丁之前相同,保留。\n"
    "4. **此后 TEST 不能再生成**:ST10 记录已在远端最新提交中,`test-generate` 再次运行即拒绝(`testgate.refuse_if_st10_record`:TEST 只生成一次;TEST 的来源行已被读过一次)。`<work>/test/` 中没有 TEST 文件;不发送 `test-evaluate`(TEST 文件不存在,运行也会在写标记之前停下,不写标记)。\n"
    "5. **终止前核对**:`termination-check` 把这份记录认作 ST10 提前结束的记录(协议第 14 节情形 (a)):核对记录只有 `stop`(code ST10、reason)与 `d1_test.domains`;四个领域各有 rows = 75、kept + excluded = 75、位置在 125–199 内且有序、数目等于 excluded、原因为 L8 或 L6;至少一个领域 kept < 60;运行的提前结束是第 10 步的 ST10,第 10–12 步实验记录中该停止的 `d1_test.domains` 与它相同(`termination.st10_stop_problems`),其余字段(`files`、`v1b_regeneration`、`counts`、`exclusions`、`test_load`)与第 11–12 步的 `test_evaluation_result.json`、`test_details/` 逐个列为 `NOT_PRODUCED`;预期 `PASS_EARLY_STOP`。CPU 演练:`reports/ruling/drills/st10_d1.bundle`(`make_drill_inputs.txt`)。\n"
    "6. **Executor 给 Owner 的报告**(停点 C):每个领域的行数、保留数、排除数、被排除行的位置与原因;ST10 记录、停止文件、实验记录三处一致;ST10 记录的提交号;终止前核对的结论。是否、怎样继续由 Owner 决定(TEST 不能在同一份来源行上重新生成)。")

# 6. section 3.11: test-evaluate
rep("授权(fetch;没有 PENDING 的解释;选择冻结记录写明停止码或 TEST 清单为空即拒绝);ST12;ST8;读 TEST 文件;",
    "授权(fetch;没有 PENDING 的解释;选择冻结记录写明停止码或 TEST 清单为空即拒绝;TEST 评测在写标记之后要读的内容齐全);ST12;ST8;再核对一次 TEST 评测要读的内容(含 F-rep1 的 draws 覆盖 batch 1;第 3.9 节的同一项核对,`testgate.check_test_inputs`;缺任何一项即拒绝,写明缺的是哪一项,不写标记,TEST 不算已开始);读 TEST 文件;")
rep("`begin`(fetch;`test_evaluation` 批准;ST10;写入并推送标记 `results/test_evaluation_marker.json`)",
    "`begin`(fetch;TEST 评测要读的内容(第三次,同一项核对,在已推送的记录上);`test_evaluation` 批准;ST10;写入并推送标记 `results/test_evaluation_marker.json`)")

# 7. section 3.12: termination-check
rep("ST10 记录的 D1 TEST 排除字段自洽、TEST 结果的 `d1_windows` 等于保留数、",
    "ST10 记录的 D1 TEST 排除字段自洽(D1 TEST < 60 的 ST10 记录只核对 `stop` 与 `d1_test.domains`,其余列为 `NOT_PRODUCED`;第 3.9a 节末段第 5 项)、TEST 结果的 `d1_windows` 等于保留数、")

# 8. stop table: ST10 row
rep("| ST10 | TEST 部分超限或两份计算不一致(D1 TEST 的 L6、L8 在保留的窗口上须为 0);D1 TEST 某个领域保留的窗口 < 60;D2 TEST 不足 700;重新生成的 v1b TEST 文件的哈希不等于 v1b 的记录;E2 D1 TEST 的行与 v1b TEST 用过的行相交 | 停止;不评测 TEST;BLOCKED。停点 C |",
    "| ST10 | TEST 部分超限或两份计算不一致(D1 TEST 的 L6、L8 在保留的窗口上须为 0);D1 TEST 某个领域保留的窗口 < 60;D2 TEST 不足 700;重新生成的 v1b TEST 文件的哈希不等于 v1b 的记录;E2 D1 TEST 的行与 v1b TEST 用过的行相交 | 停止;不评测 TEST;BLOCKED。D1 TEST < 60 时另写入并推送只含停止码与每个领域的数的 `results/st10_record.json`(E2-I7 (a)),此后 `test-generate` 拒绝再次运行(第 3.9a 节末段)。停点 C |")

# 9. the no-code row of test-evaluate before the marker
rep("| (无停止码) | `test-evaluate` 写标记之前:TEST 的最大一批 > 1.5 × DEV(V1-I35),或某个 checkpoint 缺失、大小不符、读不出或重算的 `state_sha256` 不等 | 停止;不写标记;BLOCKED;不写实验记录;TEST 不算已开始。停点 C |",
    "| (无停止码) | `test-evaluate` 写标记之前:TEST 的最大一批 > 1.5 × DEV(V1-I35),或某个 checkpoint 缺失、大小不符、读不出或重算的 `state_sha256` 不等 | 停止;不写标记;BLOCKED;不写实验记录;TEST 不算已开始。停点 C |\n"
    "| (无停止码) | `test-generate` 或 `test-evaluate` 写标记之前:选择冻结记录或 run 记录缺少 TEST 评测要读的内容(第 3.9 节;解释裁决补丁 B 部分第 1 项) | 拒绝(`IMPLEMENTATION_FAIL: TEST path refused: …`,写明缺的项);exit ≠ 0;不生成 TEST、不写标记、不写任何文件;TEST 不算已开始。报告 Owner,由 Review Gate 裁决 |")

# 10. section 7: disk cost
rep("| 磁盘费用 | Container disk 的大小(建议 350 GB,第 1 节)",
    "| 磁盘费用 | Container disk 的大小(≥ 350 GB,第 1 节)")

# 11. section 8: P0 and P1
rep("| P0 租卡之前 | — | (1) Review Gate 对 E2-I1–E2-I13 作出裁决,并在 CPU 环境中落入代码(`pending()` 为空;开头第 2 项);",
    "| P0 租卡之前 | — | (1) ~~Review Gate 对 E2-I1–E2-I13 作出裁决,并在 CPU 环境中落入代码~~ **已完成**:Review Gate 2026-12-06 裁决、Owner 批准(" + SRC + "),工作提交 `" + work + "` 落入代码,`pending()` 为 `[]`(开头第 2 项;`reports/IMPL_RULING_REPORT.md`);")
rep("租满足第 1 节的机器(Container disk 建议 ≥ 350 GB,使根分区可用 ≥ 300 GB)",
    "租满足第 1 节的机器(Container disk ≥ 350 GB,使根分区可用 ≥ 300 GB)")

# 12. stop point C
rep("| C | TEST 评测结束,或 TEST 路径上的任何停止(ST10,含 D1 TEST 某个领域保留的窗口 < 60;标记之前的拒绝;D1 TEST 排除的两份计算不一致;R3) | 读 Executor 的报告(D1 TEST 每个领域的保留数、排除数与位置(第 3.9a 节);",
    "| C | TEST 评测结束,或 TEST 路径上的任何停止(ST10,含 D1 TEST 某个领域保留的窗口 < 60(此时已推送只含停止码与每个领域的数的 `results/st10_record.json`,TEST 不能再生成;第 3.9a 节末段);标记之前的拒绝;D1 TEST 排除的两份计算不一致;R3) | 读 Executor 的报告(D1 TEST 每个领域的保留数、排除数与位置(第 3.9a 节);")

for old, new in E:
    t = t.replace(old, new)
open(p, "w", encoding="utf-8").write(t)
print("applied %d replacements" % len(E))
