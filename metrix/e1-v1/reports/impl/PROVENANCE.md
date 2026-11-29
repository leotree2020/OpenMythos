# PROVENANCE · E1-V1 实现代码的来源(阶段 A、B、C)

Implementation Task Order V1.0 第 2 节:需要的 Pilot 模块复制到 `metrix/e1-v1/src/metrix_e1v1/` 后再改;本文件逐文件列出来源路径、
来源 blob 的 git hash 与改动摘要。V1 的代码不 import Pilot 的包;`metrix/e1-pilot/` 下的文件没有改动。

- 来源提交:`e3ea4fe16b6e422a4826829bde53845a74184635`(本分支起点;Pilot 的文件在该提交与 Pilot 最终提交中相同)。
  “来源 blob”= `git rev-parse e3ea4fe16b6e422a4826829bde53845a74184635:<来源路径>`。
- 状态:`逐字节相同`(只核对与来源 blob 逐字节相同,不另审查);`修改`(复制后改写,审查相对来源的差异);
  `部分移植`(来源文件的一部分移入,其余为新写);`依赖行相同`(注释头以外的每一行与来源相同);`新写`(没有来源)。
- 核对脚本:`reports/impl/a/provenance_check.py`(读本表,逐行核对来源 blob、`逐字节相同` 与 `依赖行相同` 两种状态,
  输出每个 `修改` / `部分移植` 文件相对来源的增删行数,并把统一 diff 写入 `reports/impl/a/provenance_diffs.txt`;
  另核对 `src/`、`tests/` 下的文件都在本表中、`metrix/e1-pilot/` 无改动、`metrix/` 以外只改了两个 agent 定义)。
  输出:`reports/impl/a/provenance_check.txt`。阶段 B 用同一脚本的副本 `reports/impl/b/provenance_check.py`(只改输出路径与
  阶段名;差异写入 `reports/impl/b/provenance_diffs.txt`,输出 `reports/impl/b/provenance_check*.txt`)。
- 阶段 B 改动或新增的行在“改动摘要”中以“阶段 B:”标出;阶段 C 的以“阶段 C:”标出。阶段 C 用同一脚本的副本
  `reports/impl/c/provenance_check.py`(只改输出路径与阶段名;差异写入 `reports/impl/c/provenance_diffs.txt`,输出
  `reports/impl/c/provenance_check*.txt`)。
- 路径相对 `metrix/e1-v1/`(来源相对仓库根目录)。

| V1 文件 | 来源 | 来源 blob | 状态 | 改动摘要 |
|---|---|---|---|---|
| `src/metrix_e1v1/_cli.py` | `metrix/e1-pilot/src/metrix_e1/_cli.py` | `7458503748e724c250eadba2caa302acd063b51a` | 逐字节相同 | — |
| `src/metrix_e1v1/__init__.py` | `metrix/e1-pilot/src/metrix_e1/__init__.py` | `5c5d9cdca67e6e02c62c47a60f8609d4691365b3` | 修改 | 只有 docstring:V1 的协议、Task Order 与本文件 |
| `src/metrix_e1v1/errors.py` | `metrix/e1-pilot/src/metrix_e1/errors.py` | `4c4eb1ec6408f726d36b35ef7533d1a13b3af2b9` | 修改 | 节号改为 V1(9.6、13、16);新增 `ApprovalRefused`(执行前拒绝:BLOCKED,不带停止条件码;解释 V1-I1)与 `Halted`(Task Order 第 12 节,不是协议状态)。阶段 B 第二个工作提交:ST17 可不带状态(V1-I19) |
| `src/metrix_e1v1/frozen.py` | `metrix/e1-pilot/src/metrix_e1/frozen.py` | `9acd9b361bdbf7eea04ca3819086394ff0d496a3` | 修改 | V1 的 `PROTOCOL_FROZEN` 版式(当前版本行、冻结提交行、五个文件、数据一节按“出处”列逐行与冻结提交 manifest 字段比对,`resolve`);五个冻结文件(多了 `DOSE_SPACE.json`、`DAMAGE_MANIFEST.json`);工作区逐字节比对,没有换行或字段豁免(ST12 (2));`check_library_versions` 跳过 `lock` 一项(V1-I6);`pilot_frozen()`(V1-I3);九个生成文件的参考哈希(`check_generated`、`check_data_dir`)。阶段 C 第一个工作提交:`load` 删去没有调用方的两个参数 `protocol_frozen_path`、`check_working_tree`(Review Gate 对阶段 B 的裁决第 9 项,IA-1) |
| `src/metrix_e1v1/names.py` | `metrix/e1-pilot/src/metrix_e1/data.py` | `ac9c65c798887192775fd8ca76d34b2c17538889` | 部分移植 | 来源中 `params` 的名字部分、`lev_le1`、`NameGenerator`;`NameParams` 由一对 manifest 读出(V1 与 Pilot 冻结提交各一对),每 cell 接受数与 `entity_procedure`、`accept` 句中的数核对;`clash` 改为模块函数(L7 (b) 共用);`build(preseed=…)`(第 2.2 节第 3 处改动) |
| `src/metrix_e1v1/data.py` | `metrix/e1-pilot/src/metrix_e1/data.py` | `ac9c65c798887192775fd8ca76d34b2c17538889` | 修改 | V1 的参数(Y/F 比的区间读自 `DATA_MANIFEST.json y_ratio.rule`);输入增加 D2 的两个 parquet(TEST 只求整文件哈希与读文件尾行数);生成顺序加入 Pilot fact 的重新生成与预置集合;每个文件一生成即与参考哈希比对;general DEV 移到 `damage_data.py`;`verify` 不再重新生成(九个文件都有参考哈希);辅助文件 `pilot_facts.jsonl`(V1-I3) |
| `src/metrix_e1v1/damage_data.py` | `metrix/e1-pilot/src/metrix_e1/data.py` | `ac9c65c798887192775fd8ca76d34b2c17538889` | 部分移植 | 来源中 `build_general_dev` 与行前缀正则(D1 窗口的构造);D1 DEV 的 L8、L6 排除、D2(MMLU)DEV、D1 / D2 TEST 的构造(只能经 `leakage.verify_authorization`,阶段 A 一律拒绝)、字母 token 检查(HALTED)为新写。阶段 B 第二个工作提交:docstring 中阶段 A 的拒绝改为授权 |
| `src/metrix_e1v1/leakage.py` | `metrix/e1-pilot/src/metrix_e1/leakage.py` | `884b934253ab8f91d3d58b14a9c729183cbf1019` | 修改 | L1–L8(规则、上限、语料读自 V1 的 `SPLIT_MANIFEST.json`);L6、L8 按 D1、D2 分别计数(V1-I4);L7;`V1StringMatcher`(V1-I5);TEST 部分与 `TestAuthorization` 改为 V1 的输入,`verify_authorization` 在阶段 A 一律拒绝;命令增加 `--damage-manifest`,两个 manifest 与冻结提交逐字节比对。阶段 B 第二个工作提交:`verify_authorization` 去掉阶段 A 的无条件拒绝,改为经 `testgate.verify` 核对;`TestAuthorization` 增加 Gate 0、Gate D 记录的 sha256。阶段 C 第一个工作提交:`verify_authorization` 可带 TEST 会话,会话中不 fetch(裁决第 3 项,IB-24) |
| `src/metrix_e1v1/interpretations.py` | `metrix/e1-pilot/src/metrix_e1/interpretations.py` | `a0eeb882df9e6c888223e989e2b8f679de5b1108` | 修改 | 结构(`PENDING`、`pending`、`pending_problem`)保留;条目换为 V1-I1 至 V1-I6;B1–B25 不重复(按协议第 0 节作为协议条文适用)。阶段 B:V1-I1 至 V1-I6 的 status 改为“ACCEPTED（Review Gate 2026-11-29）”(裁决第 1 项);新增 V1-I7 起(PENDING);`as_records()`;第二个工作提交:V1-I18 至 V1-I23。阶段 C 第一个工作提交:V1-I7 至 V1-I24 的 status 改为“ACCEPTED（Review Gate 2026-11-29）”(对阶段 B 的裁决第 1 项);新增 V1-I25(IB-37,裁决第 4 项,ACCEPTED)。阶段 C 第二个工作提交:V1-I26 至 V1-I32(PENDING);第 1 轮审查后 V1-I32 的文字按第 10–12 步实验记录的写法改写 |
| `src/metrix_e1v1/approvals.py` | — | — | 新写 | 协议第 16 节、ST16:读取并校验 `approvals/<序号>_<事件>.md`,已推送才接受,有条件批准的条件由代码判定(V1-I1、V1-I2)。阶段 B:“条件”一行必需,“无”当且仅当没有条件代码块(裁决第 5 项;V1-I7)。阶段 C 第一个工作提交:`require` 可带 `at_commit`(TEST 会话中以标记提交为已推送的状态,不 fetch;裁决第 3 项,IB-24) |
| `src/metrix/e1_v1/__init__.py` | `metrix/e1-pilot/src/metrix/e1_pilot/__init__.py` | `3e5469f54da836a3efc2d48c05e3b6e6e5918c96` | 修改 | 只有 docstring |
| `src/metrix/e1_v1/check_leakage.py` | `metrix/e1-pilot/src/metrix/e1_pilot/check_leakage.py` | `8bb2c5dc888ab9fbab41f0ce62a4f9440a21d386` | 修改 | 模块名与命令行(`SPLIT_MANIFEST.json leakage_checks.command`) |
| `tests/conftest.py` | `metrix/e1-pilot/tests/conftest.py` | `0d05dda468216eac845a96b72c3d179684a88672` | 修改 | V1 的包与路径;`tok` fixture。阶段 B:来源中阶段 B 的 fixture(`tiny_config`、`tiny_model`、`contract`、`data_rows`)移入;新增 `small_contract`(测试用的缩短训练与 bootstrap 次数);第二个工作提交:`GUARD`(测试用的 MarginGuard) |
| `tests/test_environment.py` | `metrix/e1-pilot/tests/test_environment.py` | `28340bcf5bb22815b28549c3d35beae9830e6b7a` | 修改 | `check_library_versions` 的返回值;锁文件的依赖行与 Pilot 锁文件相同;`lock` 一项的形式 |
| `tests/test_data_hashes.py` | `metrix/e1-pilot/tests/test_data_hashes.py` | `5501d8a8ec3a6b0f7f2b94564bd44d552cb58d6e` | 修改 | 测试 1:九个参考哈希、内容哈希、manifest 中全部 64 位哈希的完整性、行数与 Y/F、另一进程重新生成逐字节相同、L7 及其三部分的检出;删去与参考脚本逐字节比对一项(九个文件都有参考哈希) |
| `tests/test_st12.py` | `metrix/e1-pilot/tests/test_st12.py` | `7b599e2b2871778e8ecd27319197b4d9330f4bfb` | 修改 | 测试 15:五个冻结文件、工作区逐字节(含换行)、`PROTOCOL_FROZEN` 的文件哈希、数据行与出处列、九个输入文件、十个输出文件(三个位置)。阶段 B:两个 TEST 来源(D2 TEST parquet、`eval_sets.jsonl`)不再复制或改字节,改为符号链接(只求整文件哈希、读文件尾行数),篡改用例换成人造文件(DEV parquet 或冻结 manifest 的字节改一个字节;裁决第 4 项)。阶段 C 第一个工作提交:`frozen.load` 只有 `repo_root` 一个参数(IA-1) |
| `tests/test_leakage.py` | `metrix/e1-pilot/tests/test_leakage.py` | `548d43602937d5110af431e1d31939711b41ac04` | 修改 | L1–L8(L7 在测试 1);L6、L8 的 D1 与 D2;L8 匹配的边界;命令的失败退出改为进程内(数据文件都有参考哈希) |
| `tests/test_approvals.py` | — | — | 新写 | 测试 11。阶段 B:“条件”一行必需与“无”的规则 |
| `tests/test_damage_data.py` | — | — | 新写 | TEST 构造在当前状态下拒绝;在本进程内替换拒绝后,用人造的假 TEST 行核对规则;D2 题面与字母检查。阶段 B:PENDING 的解释从 V1-I7 起;第二个工作提交:替换 PENDING 后由授权拒绝。阶段 C 第一个工作提交:解释全部 ACCEPTED;PENDING 时拒绝改为在本进程内加入一个 PENDING 条目来测;当前状态下的拒绝原因。阶段 C 第二个工作提交:阶段 C 的解释为 PENDING |
| `requirements.lock` | `metrix/e1-pilot/requirements.lock` | `c6f0eb58c3817b6c4d9d6902a03a950a31f8af61` | 依赖行相同 | 注释头改为 V1(新增依赖:无) |
| `approvals/TEMPLATE.md` | — | — | 新写 | 批准文件的模板(第 16 节;不是批准)。阶段 B:“条件”一行必需(无条件写“无”) |
| `.gitignore` | — | — | 新写 | 阶段 C 第一个工作提交(data-auditor 第 1 轮 F-1):根目录 `.gitignore` 的 `runs` 一行忽略 `results/runs/<run>.json`(reported_values 的路径);本文件只把 `results/runs/` 重新纳入 |
| `src/metrix_e1v1/contract.py` | `metrix/e1-pilot/src/metrix_e1/contract.py` | `98315baa6a68b7aed2c38bc392331ea64fcf91d8` | 修改 | 阶段 B:结构(整句匹配 `_fm`、`protocol_row`、`protocol_line`、互相核对 `_eq`)保留;读取的句子与数值换为 V1(DOSE_SPACE 的方法、对照、剂量阶梯、iso、保存规则、训练契约;DAMAGE_MANIFEST 的 D1 领域、D2 字母、统计、Gate D、margin、比较;协议的 G0、T1、ST3、ST11 公式、ST18、确定性、FLOPs、词汇);ST8 的 GPU 检查读自 Pilot 冻结提交的 SEARCH_SPACE(V1-I8)。第二个工作提交:`Pilot`(Pilot 冻结提交的协议文本与“过难”界限) |
| `src/metrix_e1v1/mode.py` | `metrix/e1-pilot/src/metrix_e1/mode.py` | `3e865297f2ed9d3114e7525dea8493c29fdb726f` | 修改 | 阶段 B:冒烟的缩减改为每遍步数与评测单位数(Task Order 第 7 节);预检为 F、L、A 各 20 步。阶段 C 第二个工作提交:冒烟测试第 2 步的模式 `smoke_preflight_mode`(冒烟的缩减 + 预检的步数)与 `timing_only`(V1-I26) |
| `src/metrix_e1v1/train.py` | `metrix/e1-pilot/src/metrix_e1/train.py` | `635d9b431000ca1c9a3da51d0ad2f760f4904d98` | 修改 | 阶段 B:21 次训练的计划;warmup 后常数学习率(替换 B2);剂量点当场评测的回调(不改变随机流,有检查);第 6.7 节的保存理由与当场决定保存的剂量点处理(`dose_point_handler`:评测 → Acq → 6.7 → 保存;第 1 轮审查后加);checkpoint 的保存与重载(L 只存适配器,V1-I11;完整 checkpoint 保持绑定嵌入的共享存储,只写一份);Z0、P+ 走 F 的代码路径;ST6 一律 IMPLEMENTATION_FAIL;搜索与选择删去(E1-V1 不调参)。第二个工作提交:第 6 步起的训练要求 MarginGuard(ST15,V1-I18);`dose_point_handler` 拒绝非精确的 Acq。阶段 C 第二个工作提交:预检的判断改用 `mode.timing_only`(正式预检与冒烟第 2 步;V1-I26) |
| `src/metrix_e1v1/evaluate.py` | `metrix/e1-pilot/src/metrix_e1/evaluate.py` | `8ee841488de640ddbde27acf84827967b7704f04` | 修改 | 阶段 B:D2 字母打分(字母为单个 token 与上下文边界的检查,否则 HALTED);DEV 评测内容(不做 EM);冒烟的评测集缩减;TEST 在本版本中拒绝(TEST 闸门在阶段 B 第二个工作提交接入)。第二个工作提交:TEST 路径接入(仅正式模式;授权、TEST 会话、GPU、认领)。阶段 C 第一个工作提交:TEST 路径把会话传给 `verify_authorization`(不 fetch;裁决第 3 项) |
| `src/metrix_e1v1/stats.py` | `metrix/e1-pilot/src/metrix_e1/stats.py` | `37999e59bec1dd6de76fdc9b4f7262218ef741b9` | 部分移植 | 阶段 B:来源中事实层面的函数与 B10–B12 的 bootstrap;新写 D1 领域内重抽、D2 不分层重抽、`sigma_N`、损伤的逐单位值与汇总、seed 的离散度、Spearman(V1-I10);G0.10 的规模估计删去(E1-V1 不使用) |
| `src/metrix_e1v1/iso.py` | — | — | 新写 | 阶段 B:协议第 6.4、6.5、6.7、6.8 节 |
| `src/metrix_e1v1/gate_d.py` | — | — | 新写 | 阶段 B:协议第 7.5、7.6 节 |
| `tests/test_train.py` | `metrix/e1-pilot/tests/test_train.py` | `fe03f85fa089089cd811e90fc5f93d0d5bffea14` | 部分移植 | 阶段 B:来源中可训练参数数与正式模式不能用缩减参数两项的做法;测试 2、3、5 与计划、学习率、ST6 为新写;第二个工作提交:训练调用带 `margin=GUARD`;非精确 Acq 被拒绝 |
| `tests/test_iso.py` | — | — | 新写 | 阶段 B:测试 4 |
| `tests/test_stats.py` | — | — | 新写 | 阶段 B:测试 10 |
| `tests/test_gate_d.py` | — | — | 新写 | 阶段 B:测试 6、7 |
| `tests/test_evaluate.py` | — | — | 新写 | 阶段 B:D2 字母为单个 token(Owner 阶段 B 第 7 项)、D2 打分、DEV 评测内容;第二个工作提交:TEST 只在正式模式、需授权与会话 |
| `tests/test_contract.py` | — | — | 新写 | 阶段 B:冻结常量与句子不符即停 |
| `src/metrix_e1v1/gate.py` | `metrix/e1-pilot/src/metrix_e1/gate.py` | `3874499a870f13510262843bcb6c6f2e8da344af` | 部分移植 | 阶段 B 第二个工作提交:来源中 Gate 0、T1–T3 的判定与原因词(B14、B24)按 V1 的条件改写(F、S、Y 在 d0;G0.8 增加 D2;G0.9 只报告;G0.10 删去);Gate M 的比较、结论词、TEST 匹配与第 9.7 节最终状态为新写 |
| `src/metrix_e1v1/stops.py` | `metrix/e1-pilot/src/metrix_e1/stops.py` | `9c9e64bc7abb9417796c738f3b96f5b4bdce6e1e` | 修改 | 阶段 B 第二个工作提交:ST1–ST13 按协议第 13 节改写(动作文字:V1 条目写有“→”的取其后文字,否则取 Pilot 冻结提交该行的动作格,并附上 V1 条目对事件或界限的改动);ST14–ST19 新写;ST15 的事前拒绝 `require_margin_record`(V1-I18)。阶段 C 第一个工作提交:ST3 的动作取协议第 10 节第 6 步“停,不跑其余训练”(`st3_action`;裁决第 7 项,IB-55) |
| `src/metrix_e1v1/compute.py` | `metrix/e1-pilot/src/metrix_e1/compute.py` | `771cc28e1de02e78b0afddc133ee0a987741b968` | 修改 | 阶段 B 第二个工作提交:确定性、设备、设备名记录、GPU 时间保留;ST11 改为协议第 12 节的公式(常数读自冻结的公式行,替换 B17);ST18 磁盘检查;B17 的估算与评测单位删去 |
| `src/metrix_e1v1/testgate.py` | `metrix/e1-pilot/src/metrix_e1/testgate.py` | `14a03a16c3c83727a204e6dd5849b93980843776` | 修改 | 阶段 B 第二个工作提交:分支与仓库读自冻结文件;授权改为已推送的 Gate 0、Gate D、选择冻结记录与 test_generation 批准(V1-I22);ST10 记录与 data-auditor 文件按 L6、L8 的 D1、D2 计数;标记列出每个模型及其评测部分与 test_evaluation 批准;要评的模型集合与各模型的部分由已推送的记录推出(`test_models`:N、F@d0、S、Y 与选择冻结记录中的括号 checkpoint,同一 checkpoint 合并部分,重复的 state_sha256 拒绝;V1-I23)。阶段 C 第一个工作提交:`verify` 在 TEST 会话中只核对标记提交、不 fetch(裁决第 3 项,IB-24);`test_models` 要求 N 的哈希等于已推送的 `results/n_dev_record.json` 中 N 的 `state_sha256`(裁决第 8 项,IB-47)。阶段 C 第二个工作提交:`test_models` 与 `_pushed`、`_run_checkpoint` 可读冒烟仓库的记录(`mode_name`,只用于冒烟的合成 TEST 阶段;V1-I27);`finish_test_evaluation` 把 `results/test_details/` 的逐单位值与结果在同一提交中推送 |
| `src/metrix_e1v1/test_data.py` | `metrix/e1-pilot/src/metrix_e1/test_data.py` | `ce354d7444d5cfa86100ea4c7548e08f61ed2714` | 修改 | 阶段 B 第二个工作提交:第 10 步的驱动改为 V1 的三个 TEST 文件(test_qa、general_test、d2_test)与 testgate 的授权;当前状态下拒绝运行。阶段 C 第一个工作提交:docstring(当前状态下拒绝的原因)。阶段 C 第二个工作提交:docstring(当前状态下拒绝的原因) |
| `src/metrix_e1v1/record.py` | `metrix/e1-pilot/src/metrix_e1/record.py` | `aa914ca8d3dafd420fab68cf42766ebe4dc7e216` | 修改 | 阶段 B 第二个工作提交:结果记录的必需字段读自 reported_values;实验记录模板读自 Pilot 冻结提交;已推送记录的读取(`pushed_record`);Pilot 的 Gate 0 / 冻结记录内容检查删去(由 testgate 承担) |
| `src/metrix_e1v1/termination.py` | — | — | 新写 | 阶段 B 第二个工作提交:协议第 14 节、第 10 节第 13 步的自检。阶段 C 第一个工作提交:有 ST10 记录时读取两份文件,data-auditor 的计数文件须有 L6、L8 并对应同一组 TEST 文件(V1-I24 的“reads both files”;IB-56) |
| `tests/test_gate.py` | — | — | 新写 | 阶段 B 第二个工作提交:测试 9 与 Gate 0、T1–T3。阶段 C 第一个工作提交:主比较每个种子的 CI 也为 97.5%(V1-I25) |
| `tests/test_stops.py` | — | — | 新写 | 阶段 B 第二个工作提交:测试 8、13 与各停止条件。阶段 C 第一个工作提交:ST3 的动作(裁决第 7 项) |
| `tests/test_testgate.py` | — | — | 新写 | 阶段 B 第二个工作提交:测试 12(临时仓库中的人造 TEST 行)。阶段 C 第一个工作提交:当前状态下的拒绝原因;IB-24(标记到结果之间不 fetch)、IB-47(N 的哈希)的测试。阶段 C 第二个工作提交:经由 `evaluate.evaluate_model` 的 IB-24 测试(IC-1);当前状态的 docstring |
| `tests/test_termination.py` | — | — | 新写 | 阶段 B 第二个工作提交:测试 14 的阶段 B 形式与记录规则。阶段 C 第一个工作提交:data-auditor 计数文件的内容检查(V1-I24) |
| `run_v1.py` | `metrix/e1-pilot/run_pilot.py` | `3ee2e0b43e4d763e5758f7658a36109733ec3363` | 修改 | 阶段 C 第二个工作提交:唯一入口的五个命令(formal、smoke、test-generate、test-evaluate、termination-check;Task Order 第 4 节);formal 没有缩减选项;fetch-model 移到 `metrix_e1v1.models` |
| `src/metrix_e1v1/pipeline.py` | `metrix/e1-pilot/src/metrix_e1/pilot.py` | `e74baae71c33b7bb68a9b7f2a51386abc9ccc817` | 部分移植 | 阶段 C 第二个工作提交:来源中的结构(命令对象、记录的写出与提交、停止检查、设备与 GPU 时间、冒烟的记录式停止、实验记录、TEST 评测的只评一次与拒绝)按 V1 改写;协议第 10 节第 1–13 步、冒烟仓库(V1-I18)、批准(V1-I28)、ST7 的事前判断(V1-I29)、TEST 的逐单位值(V1-I30)、Z0 的评测(V1-I31)、实验记录(V1-I32)为新写。第 1 轮审查后(code-reviewer 第 1 轮):第 11 步写标记之前做 ST12(`data.verify`)并核对 checkpoint 文件(`check_checkpoint_files`;对应来源中写标记之前的 checkpoint 核对);写标记之前带停止码的协议停止写入第 10–12 步的实验记录(对应来源的 `run_test_evaluate`);冒烟第 10–11 步的拒绝要有已知的拒绝原因(`refusal_reason`) |
| `src/metrix_e1v1/models.py` | `metrix/e1-pilot/src/metrix_e1/pilot.py` | `e74baae71c33b7bb68a9b7f2a51386abc9ccc817` | 部分移植 | 阶段 C 第二个工作提交:来源中 `smoke_config`、`check_model_dir`、`fetch_model`(以及 `metrix/e1-pilot/src/metrix_e1/train.py` 的 `fetch_model_config`);冒烟小模型的完整配置与其 sha256(Owner 阶段 C 消息第 14 项);命令行 |
| `src/metrix_e1v1/synthetic.py` | — | — | 新写 | 阶段 C 第二个工作提交:冒烟测试中人造的学习量与损伤序列(第 6.4–6.8、9.3–9.4 节的完整计算)与合成的 TEST 阶段记录(V1-I27) |
| `tests/test_run_v1.py` | — | — | 新写 | 阶段 C 第二个工作提交:五个命令与正式模式无缩减、冒烟第 2 步的模式、ST3 之后不再训练(裁决第 7 项,IC-13)、人造序列的完整计算、对真实冒烟输出的测试 14(裁决第 5 项;IC-7 的 N 哈希);第 1 轮审查后测试 14 也核对冒烟中两个命令的拒绝原因 |
| `tests/test_step11.py` | — | — | 新写 | 阶段 C 第二个工作提交(code-reviewer 第 1 轮后):第 11 步的计算(`points_from_freeze`、`test_result_content`,经选择冻结记录的 JSON 往返,含 MATCHED、MATCH_FAILED 与兼为括号端点的 F@d0)、TEST 的 ST7 事前判断、`model_of` 与写标记之前的 checkpoint 文件核对、写标记之前的 ST12、`run_test_evaluate` 的各分支(V1-I32)、`refuse_if_test_evaluated`、`formal_approvals`、`start_checks`、冒烟拒绝的判据 |

`metrix/` 以外的改动(Task Order 第 3 节第 8 条 (a);不是复制):`.claude/agents/code-reviewer.md`、`.claude/agents/data-auditor.md`,
只改正文中指向 E1-PILOT 的路径与协议名,data-auditor 的可写目录增加 `metrix/e1-v1/audit/`;frontmatter 的 `name` 与 `tools`
行未改动。差异见 `reports/impl/a/provenance_check.txt`。
