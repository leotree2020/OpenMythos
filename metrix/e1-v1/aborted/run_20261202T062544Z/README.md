# 作废的一次运行 run_20261202T062544Z

| 项 | 值 |
|---|---|
| 运行 | E1-V1 的第一次正式运行(`run_v1.py formal`,开始于 2026-12-02 06:25:44 UTC;命令输出 `command_output/formal_20261202T062544Z.txt`) |
| 主机与设备 | Owner 租用的 Runpod 容器,主机名 `0e65e04ee5d3`,`NVIDIA A100 80GB PCIe`(`command_output/env.txt`) |
| 状态 | **作废的一次运行**(Review Gate 裁决 2026-12-02 第 1 项,作用范围:E1-V1 直至结束;`tasks/IMPL_D_OWNER_MESSAGE.md`)。记录全部保留,不删除、不改内容 |
| 作废原因 | 实现缺陷,不带停止码的崩溃;没有任何方法比较的结果产生 |
| 停止的步骤 | 协议第 10 节第 6 步:F 种子 101 在第 1 个剂量点(第 1 遍结束,第 30 步之后)的 DEV 评测中,`evaluate.next_token_logprobs`(D2)抛出 `torch.OutOfMemoryError`(请求 14.15 GiB;PyTorch 已分配 47.34 GiB,已保留未分配 19.86 GiB,空闲 11.49 GiB;回溯见 `command_output/formal_20261202T062544Z.txt`)。第 1–5 步已完成(Gate D PASS,D2 QUALIFIED;MARGIN_RECORD 已推送)。第 1–9 步的实验记录 `experiment_record_steps1-9_20261202T062546Z.json`:Status `NOT_TESTED`,stop code `null`,step 6 |
| 最后的提交 | formal 自动写出的最后一个提交:`8033fef36f5ae912174ae02eff01b73bc8488dd3`(第 1–9 步的实验记录);崩溃后的证据提交(本目录的文件移动之前的最后一次改动):`592684214ce89742a6b7c66a0992ca4643ea8033`;移动提交的父提交:`731195d54f2532b903b029128f6ab37e31d152f0` |
| 累计 GPU 秒数 | **2,270**(`<work>/gpu_clock.json` 的唯一一段 `[1796192758.6014717, 1796195028.576561]`,差 2269.975 秒;`command_output/r2_work_listing_20261202T070517Z.txt`) |
| TEST | 未生成,未评测 |
| 移动 | `git mv metrix/e1-v1/results metrix/e1-v1/aborted/run_20261202T062544Z`:`results/` 下全部 28 个已跟踪文件(移动前没有未跟踪、被忽略或改动的路径)原样移到本目录,保持相对于 `results/` 的路径;移动后逐个核对 sha256、字节数与 git blob,28 / 28 相等(下表)。文件内容中的路径与提交号(例如实验记录的 `records_written`)仍指移动前的 `metrix/e1-v1/results/…`,内容未改 |
| 不移动 | `approvals/02_gpu_rental.md` 与 `tasks/` |
| 之后 | 重跑从第 1 步开始,使用新的机器、新的 `<work>` 与新的 `gpu_rental` 批准(序号 03);Gate D 与 MARGIN_RECORD 按同一规则重新产生,本目录的数值只作对照报告,不作选择(Review Gate 裁决 2026-12-02 第 6、7 项) |

## 移动前后每个文件的 sha256

相对路径:移动前相对 `metrix/e1-v1/results/`,移动后相对本目录 `metrix/e1-v1/aborted/run_20261202T062544Z/`(两者相同)。

| 相对路径 | 字节 | sha256(移动前) | sha256(移动后) | 核对 |
|---|---|---|---|---|
| `command_output/env.txt` | 20288 | `192f78330bbff2e268733b1483d4bf46b4e16f0b1dcef9746d11cdd0940590fe` | `192f78330bbff2e268733b1483d4bf46b4e16f0b1dcef9746d11cdd0940590fe` | 相等 |
| `command_output/fetch.txt` | 2747 | `4defb4c66fcb9d57811c47ed75ad3e27a59584cbefb1763e30541fec989ec326` | `4defb4c66fcb9d57811c47ed75ad3e27a59584cbefb1763e30541fec989ec326` | 相等 |
| `command_output/formal.end.txt` | 7 | `cf205dbb8cea84897b488abcc281bf96698d5e94b1096b16657b4caba9082a22` | `cf205dbb8cea84897b488abcc281bf96698d5e94b1096b16657b4caba9082a22` | 相等 |
| `command_output/formal.sh.txt` | 205 | `7cfe2e2c193eed5656ddeb3ad267f594732b9483fbe4287c885c6befde03f52a` | `7cfe2e2c193eed5656ddeb3ad267f594732b9483fbe4287c885c6befde03f52a` | 相等 |
| `command_output/formal_20261202T062544Z.txt` | 28826 | `eee56baf72e2c07b6834f04e62559a72ce76dc3916c9732ec3bc818a1737f305` | `eee56baf72e2c07b6834f04e62559a72ce76dc3916c9732ec3bc818a1737f305` | 相等 |
| `command_output/r2_work_listing_20261202T070517Z.txt` | 1859 | `5f53866f80e486efa04d5ba6b70ba32a097487c6ad3ae396c4659bb3ab774e54` | `5f53866f80e486efa04d5ba6b70ba32a097487c6ad3ae396c4659bb3ab774e54` | 相等 |
| `command_output/s3_2.end.txt` | 7 | `19eaf43821a7660ec323a87c8457bf74823beb296c39f5e01aa8a683aa50f061` | `19eaf43821a7660ec323a87c8457bf74823beb296c39f5e01aa8a683aa50f061` | 相等 |
| `command_output/s3_2.sh.txt` | 430 | `dc033f2b0afc01132a089bef32632d7b4f66e7d877d25ba8037152f83f69872c` | `dc033f2b0afc01132a089bef32632d7b4f66e7d877d25ba8037152f83f69872c` | 相等 |
| `command_output/s3_2a.end.txt` | 7 | `19eaf43821a7660ec323a87c8457bf74823beb296c39f5e01aa8a683aa50f061` | `19eaf43821a7660ec323a87c8457bf74823beb296c39f5e01aa8a683aa50f061` | 相等 |
| `command_output/s3_2a.sh.txt` | 848 | `29955702fc9fa879c79ee4ffa87e914c85e45f8b7e5a17376f5b25a7eb98ff5b` | `29955702fc9fa879c79ee4ffa87e914c85e45f8b7e5a17376f5b25a7eb98ff5b` | 相等 |
| `command_output/s3_4_config.end.txt` | 7 | `19eaf43821a7660ec323a87c8457bf74823beb296c39f5e01aa8a683aa50f061` | `19eaf43821a7660ec323a87c8457bf74823beb296c39f5e01aa8a683aa50f061` | 相等 |
| `command_output/s3_4_config.sh.txt` | 212 | `2762da0a4a02f009bf29897fc86c47ed071df7a3380ec808ddac896398575b99` | `2762da0a4a02f009bf29897fc86c47ed071df7a3380ec808ddac896398575b99` | 相等 |
| `command_output/s3_4_data.end.txt` | 7 | `19eaf43821a7660ec323a87c8457bf74823beb296c39f5e01aa8a683aa50f061` | `19eaf43821a7660ec323a87c8457bf74823beb296c39f5e01aa8a683aa50f061` | 相等 |
| `command_output/s3_4_data.sh.txt` | 203 | `9a722e78402b0d95c238700d09b9ca90f20e556210c12b93446c6116b96d3ba2` | `9a722e78402b0d95c238700d09b9ca90f20e556210c12b93446c6116b96d3ba2` | 相等 |
| `command_output/s3_4_model.end.txt` | 7 | `19eaf43821a7660ec323a87c8457bf74823beb296c39f5e01aa8a683aa50f061` | `19eaf43821a7660ec323a87c8457bf74823beb296c39f5e01aa8a683aa50f061` | 相等 |
| `command_output/s3_4_model.sh.txt` | 211 | `7f339d55c6a886f062760ad866d8df121cf774aec595d2b937f410d4aa6fa8c2` | `7f339d55c6a886f062760ad866d8df121cf774aec595d2b937f410d4aa6fa8c2` | 相等 |
| `experiment_record_steps1-9_20261202T062546Z.json` | 74797 | `1518b4372d1dee34a726ac0ca5ddfaab29dd5f5e064105298c09c0e7d4174c0e` | `1518b4372d1dee34a726ac0ca5ddfaab29dd5f5e064105298c09c0e7d4174c0e` | 相等 |
| `gate_d_record.json` | 685565 | `6ad61665833ecbe01f8470b3ece18adada59f366063eabe8df395e40adfcb5a1` | `6ad61665833ecbe01f8470b3ece18adada59f366063eabe8df395e40adfcb5a1` | 相等 |
| `margin_record.json` | 858 | `0d9fecc64ef660f58f6d9d02a9062ed4c464ceea094a20dd51b6d7a7aa2f52d5` | `0d9fecc64ef660f58f6d9d02a9062ed4c464ceea094a20dd51b6d7a7aa2f52d5` | 相等 |
| `n_dev_record.json` | 560014 | `9ead058b44b4e4e51ff578ec4825d4a840180ae0e9ea0664758a2b00c0d83a3f` | `9ead058b44b4e4e51ff578ec4825d4a840180ae0e9ea0664758a2b00c0d83a3f` | 相等 |
| `preflight_record.json` | 4251 | `077e95f395fca326015460e613af3070e8210908bd3c934a91ef3c8b089c65c0` | `077e95f395fca326015460e613af3070e8210908bd3c934a91ef3c8b089c65c0` | 相等 |
| `runs/P+-seed101.json` | 714528 | `4c949b4166da5dfa938f2785ef21662c32bf8e4d47ff29d763f2eeb1df8625f1` | `4c949b4166da5dfa938f2785ef21662c32bf8e4d47ff29d763f2eeb1df8625f1` | 相等 |
| `runs/P+-seed202.json` | 713568 | `9af2ecc75a85a3413ea07fa521751b5ef74f371c37f1770ae9c12cdce86ba5a4` | `9af2ecc75a85a3413ea07fa521751b5ef74f371c37f1770ae9c12cdce86ba5a4` | 相等 |
| `runs/P+-seed303.json` | 713456 | `fc8d49c27500ce9d78bd1ce9d1ac5a082cea32fedd7ec42cc6f9ba1e375805bf` | `fc8d49c27500ce9d78bd1ce9d1ac5a082cea32fedd7ec42cc6f9ba1e375805bf` | 相等 |
| `runs/Z0-seed101.json` | 632794 | `f96bf20697adde9ee36618cacfcb787d2a05728230b744954d231c5bac771265` | `f96bf20697adde9ee36618cacfcb787d2a05728230b744954d231c5bac771265` | 相等 |
| `runs/Z0-seed202.json` | 632765 | `ff56c2ea0142c13221db59c2851f2de374892e25645d92cea94919a23033a2af` | `ff56c2ea0142c13221db59c2851f2de374892e25645d92cea94919a23033a2af` | 相等 |
| `runs/Z0-seed303.json` | 632761 | `202c211aa0721b83d52ece76a343491d1ae2c189c3a967933cffac3bbf49d3de` | `202c211aa0721b83d52ece76a343491d1ae2c189c3a967933cffac3bbf49d3de` | 相等 |
| `step1_record.json` | 41706 | `d18425de11067d3434b625e33d528ceedb2ccec3695f320339f2803285c34513` | `d18425de11067d3434b625e33d528ceedb2ccec3695f320339f2803285c34513` | 相等 |
