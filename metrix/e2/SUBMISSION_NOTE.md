# METRIX E2 实现文件的来源(SUBMISSION_NOTE.md)

依据:Owner 的实现任务第 C2 项(`approvals/01_implementation_task_order.md`;`tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md`)。由 `reports/impl/make_submission_note.py` 从暂存区生成(每次提交前重跑;不手工编辑;本表即该提交中的文件)。

- 来源提交:`b76a77d77616df9fd4488f0086b9e61ed6835ab7`(`metrix/e1-v1b/` 的实现,v1b 结束时的提交);来源文件用 `git cat-file` 从该提交读取。
- 判定:与来源逐字节相同为「原样复制」;不同为「改写」(只改了包名 `metrix_e1v1b` → `metrix_e2` 的也算改写);v1b 中没有对应文件为「新写」。对应关系按文件名:`metrix_e2` ↔ `metrix_e1v1b`、`run_e2.py` ↔ `run_v1b.py`、`RUNBOOK_A100_E2.md` ↔ `RUNBOOK_A100_V1B.md`;原样保留的 v1b 模块 `interpretations_v1b.py`、`stops_v1b.py` ↔ v1b 的 `interpretations.py`、`stops.py`;E2 的 `interpretations.py`、`stops.py` 为新写。
- 改写的内容以各模块开头的说明与 E2 协议、实现任务的条目为准;“行数”是相对来源的增删行数(`git diff --no-index --numstat`)。
- 不复制、照原路径使用的 v1b 文件:`metrix/e1-v1b/scripts/owner_setup_a100.sh`(A100 环境安装,不改;RUNBOOK_A100_E2.md)与 `metrix/e1-v1b/requirements.lock`(由该脚本读取)。
- 不在本表中的文件:`reports/`(实现阶段的记录、命令输出与生成脚本,新写)、`reviews/`(审查原始输出)、`audit/`(data-auditor 的脚本与输出)、`approvals/`。

合计:原样复制 7、改写 23、新写 12,共 42 个文件。

| E2 文件(相对 `metrix/e2/`) | 方式 | 来源路径 | 来源 sha256 | 本文件 sha256 | 说明 |
|---|---|---|---|---|---|
| `.gitignore` | 改写 | `metrix/e1-v1b/.gitignore` | `81ba4a24d16fb8b702a568d70abeff7800eb8267c4b8ad8948d0453c5f71983e` | `f1f925be24488f22626dfc48d9e8f2ebb3b3d84966062e48cfd5b823ba029a06` | 行数 +4 −4 |
| `RUNBOOK_A100_E2.md` | 改写 | `metrix/e1-v1b/RUNBOOK_A100_V1B.md` | `02eca8b2f5ba48e22ed4e2353fa4d4f7e29cb2970ca329a5167b505e4cfe3323` | `385ea2418e741e6f1fde9657dd08925580c1e49f0a0c5cd329009c281ca11bdf` | 行数 +282 −177 |
| `run_e2.py` | 改写 | `metrix/e1-v1b/run_v1b.py` | `71948fc56383b1e3ccbec238b9bd971175855a2a6bfc37b99c12b7bdd9070f43` | `2c1c3cf04b93609d596528e0720987589d1f5e0358acbbdd27572b4d952596ee` | 行数 +57 −47 |
| `src/metrix_e2/__init__.py` | 改写 | `metrix/e1-v1b/src/metrix_e1v1b/__init__.py` | `a3e4c2439793853b991d64e597a9dd4abbfc58a566a2be245e5be51e7365901b` | `7169f1092b6c624c726a43e177e853de904c199d5e536a0e5aa4997b489d9a2d` | 行数 +10 −9 |
| `src/metrix_e2/_cli.py` | 原样复制 | `metrix/e1-v1b/src/metrix_e1v1b/_cli.py` | `18fd4f60ef2bbc4d4d55b6c7fd643c4f7d8d5578565bbf87a383cc35a748dc5a` | `18fd4f60ef2bbc4d4d55b6c7fd643c4f7d8d5578565bbf87a383cc35a748dc5a` |  |
| `src/metrix_e2/approvals.py` | 改写 | `metrix/e1-v1b/src/metrix_e1v1b/approvals.py` | `3195d5d379bb2632bac917ac1ebe7e9b5002793fa241351ea936abff4c08a39d` | `a25ac0af668bb3e21dcb845efc5f954663c110f6551ceae28b4d7924c87ae2d0` | 行数 +27 −27 |
| `src/metrix_e2/compute.py` | 改写 | `metrix/e1-v1b/src/metrix_e1v1b/compute.py` | `83a76bfe876af9f9b649d7d9d16b3b374cb0f97ebddee5501b8d842603016082` | `1f9f558ecc296676465e3049ccaa70b26d61eff4ee06078ea64b0c3d73010ec5` | 行数 +78 −71 |
| `src/metrix_e2/contract.py` | 原样复制 | `metrix/e1-v1b/src/metrix_e1v1b/contract.py` | `e7318db072ed93d61c03557444522431534f190243fb79b10441d849ac206972` | `e7318db072ed93d61c03557444522431534f190243fb79b10441d849ac206972` |  |
| `src/metrix_e2/contract_e2.py` | 新写 | — | — | `c428a113db9f67c9c9769bc46c1d76e850e849a26019a37321924139c64d6acb` | E2 的协议数值(ARM_SPACE.json 等四个 JSON 与协议正文) |
| `src/metrix_e2/damage_data.py` | 原样复制 | `metrix/e1-v1b/src/metrix_e1v1b/damage_data.py` | `a65a0a5e757bae2bca2dab03451f8907b8f6c8e8ee1699b6fc742ce0a2e6cb16` | `a65a0a5e757bae2bca2dab03451f8907b8f6c8e8ee1699b6fc742ce0a2e6cb16` |  |
| `src/metrix_e2/damage_e2.py` | 新写 | — | — | `92f6d7f3124c61fd1d2594455b75233af8f485404e0492155f62a7fe42d52cf4` | E2 4.2:v1b TEST 的重新生成、D1 TEST 第 125–199 行与排除(E2-I7)、D2 TEST |
| `src/metrix_e2/data.py` | 改写 | `metrix/e1-v1b/src/metrix_e1v1b/data.py` | `3c1b05f374d476e8a8f15935ff16ba07f26737fdf652703f5639ab75bc0ace5c` | `d6d5f2797985437ecc558f28670eb3b480963ae0628d0170676f1dc5a3c95741` | 行数 +198 −163 |
| `src/metrix_e2/errors.py` | 改写 | `metrix/e1-v1b/src/metrix_e1v1b/errors.py` | `7df8094591fab30090a820b06fd7a72bf98360cc9fe99ea1621cb6c7ac9852f5` | `21aa1d6e1679c4aeda36796b0ee317aa08331e0c81ee28b9557e3226acbbf89b` | 行数 +28 −21 |
| `src/metrix_e2/evaluate.py` | 改写 | `metrix/e1-v1b/src/metrix_e1v1b/evaluate.py` | `ab710684b3eec707dd1fafd16a15bdbe2a72f67ac5f671674aedeb55e5ae15ec` | `2efb94adefe599e8f4ca559f9a0e84514e9e4272648d9ad1f5e0daa9b040407c` | 行数 +36 −23 |
| `src/metrix_e2/frozen.py` | 原样复制 | `metrix/e1-v1b/src/metrix_e1v1b/frozen.py` | `bcd6b98ed0287fb0f7f90b3b2399fde20c7e0450e18674e49b79f2da282759e9` | `bcd6b98ed0287fb0f7f90b3b2399fde20c7e0450e18674e49b79f2da282759e9` |  |
| `src/metrix_e2/frozen_e2.py` | 新写 | — | — | `cfb2ecc0beaa95ead2c4f4594e3fbb89f2b078d093f99ca86a6a300425e1e2db` | E2 的冻结文件与 PROTOCOL_FROZEN(ST12 (2)) |
| `src/metrix_e2/interpretations.py` | 新写 | — | — | `51a9379bff96b7b8b0538b72b2c2fbfc1524facd159c125bac563389bad3222f` | E2-I1..I13(Review Gate 2026-12-06 裁决:ACCEPTED,E2-I4、E2-I7 的文字改写,见 tasks/E2_IMPL_RULING_OWNER_MESSAGE.md)与 v1/v1b 解释的沿用判定;v1b 原文件保留为 interpretations_v1b.py |
| `src/metrix_e2/interpretations_v1b.py` | 原样复制 | `metrix/e1-v1b/src/metrix_e1v1b/interpretations.py` | `9978e64a5f5ed193f168e1b7992ed38f4d4a526e20988ca52e151e1db9e8c7a7` | `9978e64a5f5ed193f168e1b7992ed38f4d4a526e20988ca52e151e1db9e8c7a7` |  |
| `src/metrix_e2/leakage.py` | 改写 | `metrix/e1-v1b/src/metrix_e1v1b/leakage.py` | `d47b3d27080eac6ec03da24d76527f67935449f9bd9cc40e11fc1f20350e4865` | `0b1caed7b54e25aff7407f71aba23ed34506ca5502d275f80d62dfc08e02510a` | 行数 +108 −107 |
| `src/metrix_e2/metrics.py` | 新写 | — | — | `262be8d8d78e963a59feaef902faa4f654c517b0a5a07b622eabf80aaff46925` | E2 第 10、11.1、11.3 节的全部量 |
| `src/metrix_e2/mode.py` | 改写 | `metrix/e1-v1b/src/metrix_e1v1b/mode.py` | `90eefd9cae7741303974cabc957e059c98fb557dad3087655f9927a7d445d782` | `e2fec5c0e5de6de0f467a29d06c0d8c5ab549244802a0660d90e4ea2a6d577f4` | 行数 +31 −50 |
| `src/metrix_e2/models.py` | 改写 | `metrix/e1-v1b/src/metrix_e1v1b/models.py` | `6050549b0478bb72912371faa507680636bfc9f277b8fb8c5c027c10c07d91fc` | `f415804ada9603c3175b27fe06807a8d1152f1d5ef0892e25a543e31c470b14b` | 行数 +17 −16 |
| `src/metrix_e2/names.py` | 原样复制 | `metrix/e1-v1b/src/metrix_e1v1b/names.py` | `f2fb92deebea1833fb8882b7b135125f1d4e622b87dc18d213b3811a727cf6d4` | `f2fb92deebea1833fb8882b7b135125f1d4e622b87dc18d213b3811a727cf6d4` |  |
| `src/metrix_e2/pipeline.py` | 改写 | `metrix/e1-v1b/src/metrix_e1v1b/pipeline.py` | `af1629206d2bb882b19330a1a4d5c5e800f359a2d18df7a36d32117ed2c8890a` | `866f8486effef2a8ea3b1844293d738f26eb7e76b985a0a9b62b80aad0fae5b1` | 行数 +1440 −1211 |
| `src/metrix_e2/rag.py` | 新写 | — | — | `8e9c20435429c71f7396a8d66a86d5a4642a7c9eeff68b24183b5c164bf6775e` | E2 第 8 节 RAG |
| `src/metrix_e2/record.py` | 改写 | `metrix/e1-v1b/src/metrix_e1v1b/record.py` | `307b2f15391bc9e1f301f70f5286a29b4612e82219d387690c3a2d893d9506c4` | `68a3f20ba46b3d1780275ba74cc63946d6886eee82b70e9f2ca2df985bf75e99` | 行数 +110 −56 |
| `src/metrix_e2/stats.py` | 原样复制 | `metrix/e1-v1b/src/metrix_e1v1b/stats.py` | `e19e1eb371e761184079ab34eb9729f29cf55610ca09824ab2842110abdb0606` | `e19e1eb371e761184079ab34eb9729f29cf55610ca09824ab2842110abdb0606` |  |
| `src/metrix_e2/stops.py` | 新写 | — | — | `33144963e1e5ca15f3c29dc6f08a887b448c4a36834637e29771661a696e30af` | E2 11.2 的停止码(含 ST23–ST27);v1b 原文件保留为 stops_v1b.py |
| `src/metrix_e2/stops_v1b.py` | 改写 | `metrix/e1-v1b/src/metrix_e1v1b/stops.py` | `fb3ac952de48f92edbd6a14cc2fcbd8b22d4ad34aa5f4ff08c7be18d4d5cfc01` | `979214cdd3410773e0b7e7dc816788c96e01d82e1abce318005de180954bd821` | 行数 +3 −0 |
| `src/metrix_e2/streams.py` | 新写 | — | — | `db8ef288d09cf7a94565257b3c830af7629a3804c2babee34c76beb3b4b51924` | E2 5.3 的训练流 |
| `src/metrix_e2/synthetic.py` | 改写 | `metrix/e1-v1b/src/metrix_e1v1b/synthetic.py` | `3497aacc8d28212ecfebb31cd413e0d5531ffbdbbf586725d4f582f904a93f4f` | `6ace4d151dd5d0960a830fc273e75e82753c23675efae773dcebc135daab403f` | 行数 +137 −66 |
| `src/metrix_e2/termination.py` | 改写 | `metrix/e1-v1b/src/metrix_e1v1b/termination.py` | `6daae45c572a5a4a0ee018ecab7d2d533d961055690bb786755845652c1781a5` | `5b88875760e9c0adbb54cc235f52c17d8157fba2f02a8113bca8904587781a01` | 行数 +416 −202 |
| `src/metrix_e2/test_data.py` | 改写 | `metrix/e1-v1b/src/metrix_e1v1b/test_data.py` | `7052b0c204e09aa21d5100d7b097fff7a0a1e4ffdffef9ea70f4b1f327ac3ddf` | `0a4c03727f0cb0d1bcab5d6c46cdbcacedb017b79ddb193b6ee60f097e9d32ee` | 行数 +103 −59 |
| `src/metrix_e2/testgate.py` | 改写 | `metrix/e1-v1b/src/metrix_e1v1b/testgate.py` | `738046fd0d16f8fa8ae0373f0ba66a7765bfd4b498e0ed2f0215a1e2f4f337ad` | `ef7826582998f7c6654499b9df7b4912527151fd4f77d7baf6d5e26863f68f6a` | 行数 +368 −136 |
| `src/metrix_e2/train.py` | 改写 | `metrix/e1-v1b/src/metrix_e1v1b/train.py` | `cbdb2ac48c1c7fef7f4b930752e00e48878266a96c340a641fb9fabca20f5db3` | `29e1f6578fc453820d4142a6b34a32846703680b12dfaa09cf9beb8479d5ec8c` | 行数 +290 −478 |
| `tests/conftest.py` | 改写 | `metrix/e1-v1b/tests/conftest.py` | `f1ed1d3eec705f35201e4e28bece255acf0849d9b7c8f7e583d7ea922a11b17a` | `8cbf9d88f8cbada15858ae7d6e010ef67e37b835f4aef056bdef1fbf87fc85fc` | 行数 +14 −76 |
| `tests/test_equality.py` | 新写 | — | — | `f0e296d405d0c3e9935d329247f785e9a4f608e2fd3278545e651a474434f4e1` | C4:E1(有无检查 torch.equal)、E2、共享阶段 1 checkpoint 与从头训练 torch.equal、Z |
| `tests/test_metrics_not_reached.py` | 新写 | — | — | `a0db26f09147e5081b6483f356256aec7b7e2ca901b3d33e56fb6220a4b84f55` | 协议 10.2:TEST 上不可比较的比较(NOT_PRODUCED 与 DEV 值;code-reviewer 工作提交 1 第 1 轮 MAJOR 1) |
| `tests/test_rag_and_d1_test.py` | 新写 | — | — | `7c522d0489bc9181b6a62411e6d86e30fc08ffdfeb0f52f2ee5d4fc0988a3895` | C4:RAG 检索确定性;B4b 的两个 D1 TEST 测试 |
| `tests/test_scenarios.py` | 改写 | `metrix/e1-v1b/tests/test_scenarios.py` | `abb140abc039bb3a742c05f4658596f5b929ec6320e693dc3250759dcd910427` | `6f63313b78a11616c47e2c7a5a65bff47ef4c621bd3e5aab14f7698c1fe071a6` | 行数 +318 −284 |
| `tests/test_testgate.py` | 改写 | `metrix/e1-v1b/tests/test_testgate.py` | `a8b5cea923484d8969bd1f6521a7b7d4ff73f62abea81b04645258e2b0756066` | `55e52d648ff38cd088d60bdfc43941bc02c9c11a2054c9e626322d820ed94318` | 行数 +397 −222 |
| `tests/test_trial_memory.py` | 新写 | — | — | `83dab81179caa9b77f771a4a20b01ccd48f9931e75ab91fee6f7cf308b1436f2` | 试跑显存补丁 C 1、C 3(tasks/E2_TRIAL_MEMORY_PATCH_OWNER_MESSAGE.md):每批之后恰好释放一次;与 a35dff1 的代码分数逐元素相等;memory_reserved_at_start 只是记录字段;已有另一台机器的 BLOCKED 记录时的 trial_target |

## 未带入 E2 的 v1b 文件

| v1b 文件 | 原因 |
|---|---|
| `metrix/e1-v1b/src/metrix/e1_v1b/__init__.py` | v1b 的 check_leakage shim(v1b Task Order);E2 不需要 |
| `metrix/e1-v1b/src/metrix/e1_v1b/check_leakage.py` | 同上 |
| `metrix/e1-v1b/src/metrix_e1v1b/gate.py` | Gate 0 / Gate D 与 margin:E2 没有(E2 11.2) |
| `metrix/e1-v1b/src/metrix_e1v1b/gate_d.py` | 同上 |
| `metrix/e1-v1b/src/metrix_e1v1b/iso.py` | iso 点与 L 的选择:E2 没有;检查日程在 train.CheckSchedule |

v1b 的其余单元测试(test_approvals、test_contract、test_damage_data、test_data_hashes、test_environment、test_evaluate、test_gate、test_gate_d、test_gpu_trial、test_iso、test_leakage、test_run_v1b、test_st12、test_stats、test_step11、test_stops、test_termination、test_train)未移植:它们针对 v1b 的模块与数值;E2 的这些路径由冒烟测试(段 T、段 1–8、TEST 拒绝、合成 TEST、终止前自检)与 data-auditor 的演练覆盖,见实现报告。test_testgate 已移植为 tests/test_testgate.py(上表,改写;code-reviewer 工作提交 1 第 1 轮 MAJOR 3)。
