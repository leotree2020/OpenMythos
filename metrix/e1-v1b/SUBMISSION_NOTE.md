# METRIX E1-V1B 实现文件的来源(SUBMISSION_NOTE.md)

依据:Implementation Task Order V1.0(E1-V1B)第一部分第 1 项。由 `reports/impl/make_submission_note.py` 从暂存区生成(每次提交前重跑;不手工编辑;本表即该提交中的文件)。

- 来源提交:`a8de7a438cdf2cbb0b205ee0fd64071091967ed2`(`metrix-e1-v1-protocol-v1`,v1 正式重跑之后的最后一个提交);来源文件用 `git cat-file` 从该提交读取。
- 判定:与来源逐字节相同为「原样复制」;不同为「改写」(只改了包名 `metrix_e1v1` → `metrix_e1v1b` 的也算改写);v1 中没有对应文件为「新写」。对应关系按文件名:`metrix_e1v1b` ↔ `metrix_e1v1`、`e1_v1b` ↔ `e1_v1`、`run_v1b.py` ↔ `run_v1.py`、`tests/test_run_v1b.py` ↔ `tests/test_run_v1.py`、`RUNBOOK_A100_V1B.md` ↔ `RUNBOOK_A100_V1.md`。
- 改写的内容以各模块开头的说明与 v1b 协议、Task Order 的条目为准;“行数”是相对来源的增删行数(`git diff --no-index --numstat`)。
- `src/metrix/e1_v1b/` 是 `src/metrix/e1_v1/check_leakage.py` 的 shim 的对应(Task Order 第一部分第 1 项)。
- 不在本表中的文件:`reports/`(实现阶段的记录、命令输出与生成脚本,新写)、`reviews/`(审查原始输出)。

合计:原样复制 6、改写 46、新写 3,共 55 个文件。

| v1b 文件(相对 `metrix/e1-v1b/`) | 方式 | 来源路径 | 来源 sha256 | 本文件 sha256 | 说明 |
|---|---|---|---|---|---|
| `.gitignore` | 改写 | `metrix/e1-v1/.gitignore` | `387f6bd15c22d045c5fd6ad741f32b24103dc362b00eee09b69b7e75c9b51c67` | `81ba4a24d16fb8b702a568d70abeff7800eb8267c4b8ad8948d0453c5f71983e` | 行数 +3 −3 |
| `RUNBOOK_A100_V1B.md` | 改写 | `metrix/e1-v1/RUNBOOK_A100_V1.md` | `b8cbfd345c3970cbf32b64b3480af6eda676986d6c9a96b9bc7ee6d6916f81aa` | `02eca8b2f5ba48e22ed4e2353fa4d4f7e29cb2970ca329a5167b505e4cfe3323` | 行数 +310 −180 |
| `requirements.lock` | 原样复制 | `metrix/e1-v1/requirements.lock` | `b6b5f3f85f450b24dccfee4f9e622693c514f60b5c19cc31420f64b8b6fed7c6` | `b6b5f3f85f450b24dccfee4f9e622693c514f60b5c19cc31420f64b8b6fed7c6` |  |
| `run_v1b.py` | 改写 | `metrix/e1-v1/run_v1.py` | `a8abdf2d3943d94fd30a922c3a27d7b2e12863794e3283d9df7063d94978154e` | `71948fc56383b1e3ccbec238b9bd971175855a2a6bfc37b99c12b7bdd9070f43` | 行数 +58 −35 |
| `scripts/owner_setup_a100.sh` | 新写 | — | — | `83caf2f505ee51685ce7b96cf76c0e3b8dfab02976ef81bfc250d111ebdfb6fc` | Task Order 第一部分第 4 项;检查与试运行见 reports/impl/setup_dryrun.txt |
| `src/metrix/e1_v1b/__init__.py` | 改写 | `metrix/e1-v1/src/metrix/e1_v1/__init__.py` | `dbe71f0c61848e35271591266c33a727c362e2286a2849f61ed772aee133f844` | `09b22636ea1d5bd825734fe2f23a4b62a28eae4e2f7f0c2b9d227b21ec76b4c7` | 行数 +2 −2 |
| `src/metrix/e1_v1b/check_leakage.py` | 改写 | `metrix/e1-v1/src/metrix/e1_v1/check_leakage.py` | `0760cf2809ee82a6bd45b42e604c8c792f200caf5695b37d129bd8212ddd4bee` | `f9c2f4f258404367469d72a242b24b23351c9c4f6e8336e4aa3ab908845a5ff3` | 行数 +11 −8 |
| `src/metrix_e1v1b/__init__.py` | 改写 | `metrix/e1-v1/src/metrix_e1v1/__init__.py` | `1496bede068a2df1ab7b447d2d286f23c31d7312a27666cc13184ada115c2701` | `a3e4c2439793853b991d64e597a9dd4abbfc58a566a2be245e5be51e7365901b` | 行数 +9 −5 |
| `src/metrix_e1v1b/_cli.py` | 原样复制 | `metrix/e1-v1/src/metrix_e1v1/_cli.py` | `18fd4f60ef2bbc4d4d55b6c7fd643c4f7d8d5578565bbf87a383cc35a748dc5a` | `18fd4f60ef2bbc4d4d55b6c7fd643c4f7d8d5578565bbf87a383cc35a748dc5a` |  |
| `src/metrix_e1v1b/approvals.py` | 改写 | `metrix/e1-v1/src/metrix_e1v1/approvals.py` | `09231592bf16866325490dd156dbf158270d6b9da32e3e016e77e728a4464ad9` | `3195d5d379bb2632bac917ac1ebe7e9b5002793fa241351ea936abff4c08a39d` | 行数 +38 −9 |
| `src/metrix_e1v1b/compute.py` | 改写 | `metrix/e1-v1/src/metrix_e1v1/compute.py` | `9d95a7d26ac71a356f2c9a59fcdccafc959e12a7c145996cfb12cc59c98adf1a` | `83a76bfe876af9f9b649d7d9d16b3b374cb0f97ebddee5501b8d842603016082` | 行数 +40 −24 |
| `src/metrix_e1v1b/contract.py` | 改写 | `metrix/e1-v1/src/metrix_e1v1/contract.py` | `6d0a99aee40c15c6c3ce20afd5ba641edc6d45157c133f509599e415cb9e0ac5` | `e7318db072ed93d61c03557444522431534f190243fb79b10441d849ac206972` | 行数 +393 −145 |
| `src/metrix_e1v1b/damage_data.py` | 原样复制 | `metrix/e1-v1/src/metrix_e1v1/damage_data.py` | `a65a0a5e757bae2bca2dab03451f8907b8f6c8e8ee1699b6fc742ce0a2e6cb16` | `a65a0a5e757bae2bca2dab03451f8907b8f6c8e8ee1699b6fc742ce0a2e6cb16` |  |
| `src/metrix_e1v1b/data.py` | 改写 | `metrix/e1-v1/src/metrix_e1v1/data.py` | `0455e02324e02762b8d545806d7decf22397c2fdb3616fc36996c343b3f207d8` | `3c1b05f374d476e8a8f15935ff16ba07f26737fdf652703f5639ab75bc0ace5c` | 行数 +5 −5 |
| `src/metrix_e1v1b/errors.py` | 改写 | `metrix/e1-v1/src/metrix_e1v1/errors.py` | `35799e1526bf8f260a79f3ad5be8aafeb7e21095247b9bfcaa20ff65fd15b549` | `7df8094591fab30090a820b06fd7a72bf98360cc9fe99ea1621cb6c7ac9852f5` | 行数 +4 −3 |
| `src/metrix_e1v1b/evaluate.py` | 改写 | `metrix/e1-v1/src/metrix_e1v1/evaluate.py` | `fe419702e55e16769697ea716e3f2499b2c367288d8d6230b6d04e283851cc41` | `ab710684b3eec707dd1fafd16a15bdbe2a72f67ac5f671674aedeb55e5ae15ec` | 行数 +45 −4 |
| `src/metrix_e1v1b/frozen.py` | 改写 | `metrix/e1-v1/src/metrix_e1v1/frozen.py` | `fa980d808a8b25c31aee63bde8f3d051c7d287aabc09326d9aaa0a89b40a5338` | `bcd6b98ed0287fb0f7f90b3b2399fde20c7e0450e18674e49b79f2da282759e9` | 行数 +150 −78 |
| `src/metrix_e1v1b/gate.py` | 改写 | `metrix/e1-v1/src/metrix_e1v1/gate.py` | `78a2ff5c3160c8f9a1498b7f754957fbd8c7632ee5cdeee55cb0e01152e1b447` | `e5ad2d145fdb9934376a6cf0960055860f4a5272632655a9219a0194d8942878` | 行数 +69 −35 |
| `src/metrix_e1v1b/gate_d.py` | 原样复制 | `metrix/e1-v1/src/metrix_e1v1/gate_d.py` | `4051dbe25ef97070ffaa41e774527c930d7b4008c34a10c338dedabb512c97b9` | `4051dbe25ef97070ffaa41e774527c930d7b4008c34a10c338dedabb512c97b9` |  |
| `src/metrix_e1v1b/interpretations.py` | 改写 | `metrix/e1-v1/src/metrix_e1v1/interpretations.py` | `4ee020debf7be48e58696b25219ff2b4243a3ce02d30d3ebdb8adafa4cb0314f` | `fde9ef6c2f4e56ae82f846e043390fb95af62d9e23ff82dea4e3a94372454028` | 行数 +259 −15 |
| `src/metrix_e1v1b/iso.py` | 改写 | `metrix/e1-v1/src/metrix_e1v1/iso.py` | `10c6a475df8c2fad803f2fe41d38071bf9364bf964642d685659c7f993a38272` | `b1699c63263af58c691b32205107754a0d68181f28183c86c1e6deaa58835778` | 行数 +222 −146 |
| `src/metrix_e1v1b/leakage.py` | 改写 | `metrix/e1-v1/src/metrix_e1v1/leakage.py` | `4dade9e91d6e410667c20775e1469e14a4c695b895422ed374ae7d8400cd324d` | `d47b3d27080eac6ec03da24d76527f67935449f9bd9cc40e11fc1f20350e4865` | 行数 +6 −5 |
| `src/metrix_e1v1b/mode.py` | 原样复制 | `metrix/e1-v1/src/metrix_e1v1/mode.py` | `90eefd9cae7741303974cabc957e059c98fb557dad3087655f9927a7d445d782` | `90eefd9cae7741303974cabc957e059c98fb557dad3087655f9927a7d445d782` |  |
| `src/metrix_e1v1b/models.py` | 改写 | `metrix/e1-v1/src/metrix_e1v1/models.py` | `c9b7f30e61a65742974d610502c444d9d891352cbaa79802e0f6cb17a4a53efe` | `6050549b0478bb72912371faa507680636bfc9f277b8fb8c5c027c10c07d91fc` | 行数 +4 −4 |
| `src/metrix_e1v1b/names.py` | 原样复制 | `metrix/e1-v1/src/metrix_e1v1/names.py` | `f2fb92deebea1833fb8882b7b135125f1d4e622b87dc18d213b3811a727cf6d4` | `f2fb92deebea1833fb8882b7b135125f1d4e622b87dc18d213b3811a727cf6d4` |  |
| `src/metrix_e1v1b/pipeline.py` | 改写 | `metrix/e1-v1/src/metrix_e1v1/pipeline.py` | `0393b14f472acce1d8eba1b722b3dd7be3a33266fcd25b2d5bba0b656a96c4ae` | `af1629206d2bb882b19330a1a4d5c5e800f359a2d18df7a36d32117ed2c8890a` | 行数 +1159 −600 |
| `src/metrix_e1v1b/record.py` | 改写 | `metrix/e1-v1/src/metrix_e1v1/record.py` | `91754f60a49e0ae32cdbed92ef04e536d4861a9151409fa54f8739691d00ba26` | `307b2f15391bc9e1f301f70f5286a29b4612e82219d387690c3a2d893d9506c4` | 行数 +77 −30 |
| `src/metrix_e1v1b/stats.py` | 改写 | `metrix/e1-v1/src/metrix_e1v1/stats.py` | `a6e14c8b2184afe2087d4228e495586c5a551417d730b46e8b3c63dd59fa0b95` | `e19e1eb371e761184079ab34eb9729f29cf55610ca09824ab2842110abdb0606` | 行数 +27 −0 |
| `src/metrix_e1v1b/stops.py` | 改写 | `metrix/e1-v1/src/metrix_e1v1/stops.py` | `7cf0cbf568d109ad5bf9e2b2e1e50e9da5baf8932f1b0d0f320f1bf66b366238` | `fb3ac952de48f92edbd6a14cc2fcbd8b22d4ad34aa5f4ff08c7be18d4d5cfc01` | 行数 +100 −39 |
| `src/metrix_e1v1b/synthetic.py` | 改写 | `metrix/e1-v1/src/metrix_e1v1/synthetic.py` | `c7e6d5d445e7ec767c2e365c874b1757f095346fd53dde1908d733a5f1265dcb` | `3497aacc8d28212ecfebb31cd413e0d5531ffbdbbf586725d4f582f904a93f4f` | 行数 +50 −190 |
| `src/metrix_e1v1b/termination.py` | 改写 | `metrix/e1-v1/src/metrix_e1v1/termination.py` | `fb184a91f91b1f3345f138b410a2ddc421c5d9476e468092363585645e70cfbf` | `6daae45c572a5a4a0ee018ecab7d2d533d961055690bb786755845652c1781a5` | 行数 +232 −85 |
| `src/metrix_e1v1b/test_data.py` | 改写 | `metrix/e1-v1/src/metrix_e1v1/test_data.py` | `eaed8bc57b9f9206e460ab866cf26a145213d1f92d9499ffb5ed77bb179ac953` | `7052b0c204e09aa21d5100d7b097fff7a0a1e4ffdffef9ea70f4b1f327ac3ddf` | 行数 +28 −9 |
| `src/metrix_e1v1b/testgate.py` | 改写 | `metrix/e1-v1/src/metrix_e1v1/testgate.py` | `e147e8564e059f72bb27988d1a6cf2a9d05eba01d4ad9f92e1b561f89e3f196c` | `738046fd0d16f8fa8ae0373f0ba66a7765bfd4b498e0ed2f0215a1e2f4f337ad` | 行数 +61 −46 |
| `src/metrix_e1v1b/train.py` | 改写 | `metrix/e1-v1/src/metrix_e1v1/train.py` | `e0b5f077866c0c77b376ea27c44f5fd02237f6a689981a88439d105f4ae97e62` | `cbdb2ac48c1c7fef7f4b930752e00e48878266a96c340a641fb9fabca20f5db3` | 行数 +263 −173 |
| `tests/conftest.py` | 改写 | `metrix/e1-v1/tests/conftest.py` | `c1c3574a14538873b9c46e93ed2c2c35ff8265f126db55cd44210d20794bfe0f` | `f1ed1d3eec705f35201e4e28bece255acf0849d9b7c8f7e583d7ea922a11b17a` | 行数 +19 −19 |
| `tests/test_approvals.py` | 改写 | `metrix/e1-v1/tests/test_approvals.py` | `12a85d9c378e86a53292136b755d2d8bcd27a319aae0915a87e72828138ed3eb` | `2c7fbc31375a41b07975992791cdb123692b32d2f43c50c966fe50cf53714d2f` | 行数 +8 −8 |
| `tests/test_contract.py` | 改写 | `metrix/e1-v1/tests/test_contract.py` | `8f879bbb47f58567ed743459b93d140544750bb0b6b8ce405742303729e6dbc6` | `534e3f96d4baeac85198ce5dbc11de8997b91b17fbc9f71aec85f244499b8194` | 行数 +77 −20 |
| `tests/test_damage_data.py` | 改写 | `metrix/e1-v1/tests/test_damage_data.py` | `6c3bb2a60cb7e8aa518f1136f6173e335b818f2da3ca6bb9202c46c859b9c3a4` | `b6c6b0d845fd19b97c5bc0f94a75d33cd3b5827948739b708d445a079fd5edd8` | 行数 +61 −47 |
| `tests/test_data_hashes.py` | 改写 | `metrix/e1-v1/tests/test_data_hashes.py` | `ffa435aac895471c451660e08a65f004c864111bf06e8d2feab572f62394eb08` | `586bc4521a351aa1def67b308ca2db2746cc76c71ce0292937f969cada3fa68d` | 行数 +7 −7 |
| `tests/test_environment.py` | 改写 | `metrix/e1-v1/tests/test_environment.py` | `bc9b80a054d704da345d78f70e833626bc09bbdc9acd4c08196549784d7fca38` | `8388928502d14ff7e7f588261d1f692c5d6164699e2b520dc626b450d1082816` | 行数 +2 −2 |
| `tests/test_evaluate.py` | 改写 | `metrix/e1-v1/tests/test_evaluate.py` | `730813b9ac90e1f5979b28b96b495ac7dd9f72cbe1460194376077efbabbcf1d` | `b06d8e0106e483537d4a86a8c474f47f526c557bb013b7b07047b85e6378b81f` | 行数 +4 −4 |
| `tests/test_gate.py` | 改写 | `metrix/e1-v1/tests/test_gate.py` | `c40ea1ac2fb3ab95dd8bfdea29eba88ed571a7430804f96fb8bd06451d9a0ade` | `29ca56101386bd357a30d0e460eb694bcd754249c8874229657fb7c80e570ec2` | 行数 +72 −27 |
| `tests/test_gate_d.py` | 改写 | `metrix/e1-v1/tests/test_gate_d.py` | `4e254a800e6d78dc5c6666683dcb531b25104e05773e330b6edb3b2da3a064ef` | `734789d9204d6cca45baba981d97404391025741fa8a990e39dd5dc333390d49` | 行数 +8 −7 |
| `tests/test_gpu_trial.py` | 新写 | — | — | `3b2308aba7480a7ed9d5b378be22f9ac60803ab5d724a3af4f87d3d4ef9d60c0` | 段 T(GPU 试跑)的测试与 gpu-trial --smoke 的命令测试 |
| `tests/test_iso.py` | 改写 | `metrix/e1-v1/tests/test_iso.py` | `c6c1bcc5885079385c1e24116f158905d21d1235f9bce5533fd8431dd5e21c06` | `c2726b052115ce0b306ea9588753d0442b53f5373a85b54b7203052678eabab3` | 行数 +247 −130 |
| `tests/test_leakage.py` | 改写 | `metrix/e1-v1/tests/test_leakage.py` | `01f7be49a132b23b12608f632bf198c8fb6987e08c69aeed47bf8d9e25b4c442` | `09b83ad7a8f2507151aeabaeeae6b054f5dae9f82014464616946dc2d6399aab` | 行数 +3 −3 |
| `tests/test_run_v1b.py` | 改写 | `metrix/e1-v1/tests/test_run_v1.py` | `955c2c3093616e3913a1731096b3661b0fc51cb340fa7f87c119e687fdd19b36` | `32c355a970e6d7a79f85824972f82c09613e6ae480fdbd89384e070407fbeaab` | 行数 +119 −107 |
| `tests/test_scenarios.py` | 新写 | — | — | `abb140abc039bb3a742c05f4658596f5b929ec6320e693dc3250759dcd910427` | Task Order 第二部分第 1 项的十个场景测试 |
| `tests/test_st12.py` | 改写 | `metrix/e1-v1/tests/test_st12.py` | `e67cd8dca2a49ae6b30c22ad4a59e7d7afbba0625cf7316c1b31df6f41b33575` | `31ef363ff93c4a6018afe497796a5cdde6b79b5ce424109a232632abed0c039d` | 行数 +82 −10 |
| `tests/test_stats.py` | 改写 | `metrix/e1-v1/tests/test_stats.py` | `9ba4dbf808360a0ab2f5b8d1c692dbf3e244a4763579343b0a918608af35a7c3` | `aea2983e0ccf2314d29b8d7cc3d4cb918e4ff0c36dfc36c9d3414bc5b31d25c2` | 行数 +2 −2 |
| `tests/test_step11.py` | 改写 | `metrix/e1-v1/tests/test_step11.py` | `2a25fc4ad4787ec837e014aaaa918865fd2a6874f74d57e2e45bdb6f663e6db4` | `b62439844dc91fb0842f2f978aa0373f9cd943988a65ef27bf992cef4ec508c6` | 行数 +129 −104 |
| `tests/test_stops.py` | 改写 | `metrix/e1-v1/tests/test_stops.py` | `1d79c3cd42eff1fa489ea0ad03c1ac3e084a1db437d356de4a729d9cd5f06e0b` | `7763096cce2ae1517c6ecf94c21e077fb13970b260b8e61bf754fcfc6f432c3d` | 行数 +81 −44 |
| `tests/test_termination.py` | 改写 | `metrix/e1-v1/tests/test_termination.py` | `22ef51780be37483217e515b91034a142c6f370ec0a660a21a05282b72c37973` | `4a5a51c70278a98567a50268e0a3199541904f5a0b87a17aaf10a6650f182293` | 行数 +370 −136 |
| `tests/test_testgate.py` | 改写 | `metrix/e1-v1/tests/test_testgate.py` | `e48056fa65e314b68c62efd516da6ff241617c744df35cd9e9324e81058cc321` | `3d5d4e948f1f29a1c0f1e78fa311b9ab01f1117cd5ed5f45d3a4c75e530007e6` | 行数 +101 −60 |
| `tests/test_train.py` | 改写 | `metrix/e1-v1/tests/test_train.py` | `22ff34bf94f8964a87ea72e2cadfe25208ef3149064f9f6b297ec43a08454140` | `ece79ea3542afa2c23454f664f29e3dedebebb34c3ffd407a3e1e3d91795f4b0` | 行数 +335 −237 |

v1 的代码文件中没有带入 v1b 的:无。
