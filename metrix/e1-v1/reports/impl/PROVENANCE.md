# PROVENANCE · E1-V1 实现代码的来源(阶段 A)

Implementation Task Order V1.0 第 2 节:需要的 Pilot 模块复制到 `metrix/e1-v1/src/metrix_e1v1/` 后再改;本文件逐文件列出来源路径、
来源 blob 的 git hash 与改动摘要。V1 的代码不 import Pilot 的包;`metrix/e1-pilot/` 下的文件没有改动。

- 来源提交:`e3ea4fe16b6e422a4826829bde53845a74184635`(本分支起点;Pilot 的文件在该提交与 Pilot 最终提交中相同)。
  “来源 blob”= `git rev-parse e3ea4fe16b6e422a4826829bde53845a74184635:<来源路径>`。
- 状态:`逐字节相同`(只核对与来源 blob 逐字节相同,不另审查);`修改`(复制后改写,审查相对来源的差异);
  `部分移植`(来源文件的一部分移入,其余为新写);`依赖行相同`(注释头以外的每一行与来源相同);`新写`(没有来源)。
- 核对脚本:`reports/impl/a/provenance_check.py`(读本表,逐行核对来源 blob、`逐字节相同` 与 `依赖行相同` 两种状态,
  输出每个 `修改` / `部分移植` 文件相对来源的增删行数,并把统一 diff 写入 `reports/impl/a/provenance_diffs.txt`;
  另核对 `src/`、`tests/` 下的文件都在本表中、`metrix/e1-pilot/` 无改动、`metrix/` 以外只改了两个 agent 定义)。
  输出:`reports/impl/a/provenance_check.txt`。
- 路径相对 `metrix/e1-v1/`(来源相对仓库根目录)。

| V1 文件 | 来源 | 来源 blob | 状态 | 改动摘要 |
|---|---|---|---|---|
| `src/metrix_e1v1/_cli.py` | `metrix/e1-pilot/src/metrix_e1/_cli.py` | `7458503748e724c250eadba2caa302acd063b51a` | 逐字节相同 | — |
| `src/metrix_e1v1/__init__.py` | `metrix/e1-pilot/src/metrix_e1/__init__.py` | `5c5d9cdca67e6e02c62c47a60f8609d4691365b3` | 修改 | 只有 docstring:V1 的协议、Task Order 与本文件 |
| `src/metrix_e1v1/errors.py` | `metrix/e1-pilot/src/metrix_e1/errors.py` | `4c4eb1ec6408f726d36b35ef7533d1a13b3af2b9` | 修改 | 节号改为 V1(9.6、13、16);新增 `ApprovalRefused`(执行前拒绝:BLOCKED,不带停止条件码;解释 V1-I1)与 `Halted`(Task Order 第 12 节,不是协议状态) |
| `src/metrix_e1v1/frozen.py` | `metrix/e1-pilot/src/metrix_e1/frozen.py` | `9acd9b361bdbf7eea04ca3819086394ff0d496a3` | 修改 | V1 的 `PROTOCOL_FROZEN` 版式(当前版本行、冻结提交行、五个文件、数据一节按“出处”列逐行与冻结提交 manifest 字段比对,`resolve`);五个冻结文件(多了 `DOSE_SPACE.json`、`DAMAGE_MANIFEST.json`);工作区逐字节比对,没有换行或字段豁免(ST12 (2));`check_library_versions` 跳过 `lock` 一项(V1-I6);`pilot_frozen()`(V1-I3);九个生成文件的参考哈希(`check_generated`、`check_data_dir`) |
| `src/metrix_e1v1/names.py` | `metrix/e1-pilot/src/metrix_e1/data.py` | `ac9c65c798887192775fd8ca76d34b2c17538889` | 部分移植 | 来源中 `params` 的名字部分、`lev_le1`、`NameGenerator`;`NameParams` 由一对 manifest 读出(V1 与 Pilot 冻结提交各一对),每 cell 接受数与 `entity_procedure`、`accept` 句中的数核对;`clash` 改为模块函数(L7 (b) 共用);`build(preseed=…)`(第 2.2 节第 3 处改动) |
| `src/metrix_e1v1/data.py` | `metrix/e1-pilot/src/metrix_e1/data.py` | `ac9c65c798887192775fd8ca76d34b2c17538889` | 修改 | V1 的参数(Y/F 比的区间读自 `DATA_MANIFEST.json y_ratio.rule`);输入增加 D2 的两个 parquet(TEST 只求整文件哈希与读文件尾行数);生成顺序加入 Pilot fact 的重新生成与预置集合;每个文件一生成即与参考哈希比对;general DEV 移到 `damage_data.py`;`verify` 不再重新生成(九个文件都有参考哈希);辅助文件 `pilot_facts.jsonl`(V1-I3) |
| `src/metrix_e1v1/damage_data.py` | `metrix/e1-pilot/src/metrix_e1/data.py` | `ac9c65c798887192775fd8ca76d34b2c17538889` | 部分移植 | 来源中 `build_general_dev` 与行前缀正则(D1 窗口的构造);D1 DEV 的 L8、L6 排除、D2(MMLU)DEV、D1 / D2 TEST 的构造(只能经 `leakage.verify_authorization`,阶段 A 一律拒绝)、字母 token 检查(HALTED)为新写 |
| `src/metrix_e1v1/leakage.py` | `metrix/e1-pilot/src/metrix_e1/leakage.py` | `884b934253ab8f91d3d58b14a9c729183cbf1019` | 修改 | L1–L8(规则、上限、语料读自 V1 的 `SPLIT_MANIFEST.json`);L6、L8 按 D1、D2 分别计数(V1-I4);L7;`V1StringMatcher`(V1-I5);TEST 部分与 `TestAuthorization` 改为 V1 的输入,`verify_authorization` 在阶段 A 一律拒绝;命令增加 `--damage-manifest`,两个 manifest 与冻结提交逐字节比对 |
| `src/metrix_e1v1/interpretations.py` | `metrix/e1-pilot/src/metrix_e1/interpretations.py` | `a0eeb882df9e6c888223e989e2b8f679de5b1108` | 修改 | 结构(`PENDING`、`pending`、`pending_problem`)保留;条目换为 V1-I1 至 V1-I6(全部 PENDING);B1–B25 不重复(按协议第 0 节作为协议条文适用) |
| `src/metrix_e1v1/approvals.py` | — | — | 新写 | 协议第 16 节、ST16:读取并校验 `approvals/<序号>_<事件>.md`,已推送才接受,有条件批准的条件由代码判定(V1-I1、V1-I2) |
| `src/metrix/e1_v1/__init__.py` | `metrix/e1-pilot/src/metrix/e1_pilot/__init__.py` | `3e5469f54da836a3efc2d48c05e3b6e6e5918c96` | 修改 | 只有 docstring |
| `src/metrix/e1_v1/check_leakage.py` | `metrix/e1-pilot/src/metrix/e1_pilot/check_leakage.py` | `8bb2c5dc888ab9fbab41f0ce62a4f9440a21d386` | 修改 | 模块名与命令行(`SPLIT_MANIFEST.json leakage_checks.command`) |
| `tests/conftest.py` | `metrix/e1-pilot/tests/conftest.py` | `0d05dda468216eac845a96b72c3d179684a88672` | 修改 | V1 的包与路径;阶段 B 的 fixture 未复制;`tok` fixture |
| `tests/test_environment.py` | `metrix/e1-pilot/tests/test_environment.py` | `28340bcf5bb22815b28549c3d35beae9830e6b7a` | 修改 | `check_library_versions` 的返回值;锁文件的依赖行与 Pilot 锁文件相同;`lock` 一项的形式 |
| `tests/test_data_hashes.py` | `metrix/e1-pilot/tests/test_data_hashes.py` | `5501d8a8ec3a6b0f7f2b94564bd44d552cb58d6e` | 修改 | 测试 1:九个参考哈希、内容哈希、manifest 中全部 64 位哈希的完整性、行数与 Y/F、另一进程重新生成逐字节相同、L7 及其三部分的检出;删去与参考脚本逐字节比对一项(九个文件都有参考哈希) |
| `tests/test_st12.py` | `metrix/e1-pilot/tests/test_st12.py` | `7b599e2b2871778e8ecd27319197b4d9330f4bfb` | 修改 | 测试 15:五个冻结文件、工作区逐字节(含换行)、`PROTOCOL_FROZEN` 的文件哈希、数据行与出处列、九个输入文件、十个输出文件(三个位置) |
| `tests/test_leakage.py` | `metrix/e1-pilot/tests/test_leakage.py` | `548d43602937d5110af431e1d31939711b41ac04` | 修改 | L1–L8(L7 在测试 1);L6、L8 的 D1 与 D2;L8 匹配的边界;命令的失败退出改为进程内(数据文件都有参考哈希) |
| `tests/test_approvals.py` | — | — | 新写 | 测试 11 |
| `tests/test_damage_data.py` | — | — | 新写 | TEST 构造在当前状态下拒绝;在本进程内替换拒绝后,用人造的假 TEST 行核对规则;D2 题面与字母检查 |
| `requirements.lock` | `metrix/e1-pilot/requirements.lock` | `c6f0eb58c3817b6c4d9d6902a03a950a31f8af61` | 依赖行相同 | 注释头改为 V1(新增依赖:无) |
| `approvals/TEMPLATE.md` | — | — | 新写 | 批准文件的模板(第 16 节;不是批准) |

`metrix/` 以外的改动(Task Order 第 3 节第 8 条 (a);不是复制):`.claude/agents/code-reviewer.md`、`.claude/agents/data-auditor.md`,
只改正文中指向 E1-PILOT 的路径与协议名,data-auditor 的可写目录增加 `metrix/e1-v1/audit/`;frontmatter 的 `name` 与 `tools`
行未改动。差异见 `reports/impl/a/provenance_check.txt`。
