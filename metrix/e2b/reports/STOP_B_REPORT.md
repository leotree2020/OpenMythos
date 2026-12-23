# METRIX-E2B 停点 B 报告(formal 以 RESULT: PASS 结束)

- 运行环境:Owner 租用的 Runpod 容器,主机名 `4b283c44b2d8`,设备全名 `NVIDIA A100 80GB PCIe`(total_memory 85,094,825,984 字节)
- 做到 RUNBOOK 的位置:第 3.7 节 `formal` 结束(第 1–9 步完成),第 5.5 节的证据提交已做;停点 B(第 3.8 节、第 8 节)
- `formal`:2026-12-08 02:01:29 UTC 开始,04:56:04 UTC 结束;倒数第二行 `formal completed (segments 1-8): NOT_TESTED`,最后一行 `RESULT: PASS`,`.end` 为 `exit=0`(`results/command_output/formal_20261208T020129Z.txt`、`formal.end.txt`)
- 选择冻结记录的提交:`56f70b9be1dc2d6d73d4df942d6874f0dd9a7728`;第 1–9 步实验记录的提交:`5c6d03692e80615863efebebe2821163e441fbc3`;formal 命令输出的证据提交:`dea26925fc41b868490c17be654f55df9e7a5809`
- 原始输出:`metrix/e2b/results/command_output/`(仓库);`/root/metrix-run/work/command_output/`(本机)
- 本报告的数值都从已推送的记录中读出(路径相对 `metrix/e2b/`);分数为精确有理数,括号内为小数

## (1) N 的 DEV 评测与 PN;RAG 的 DEV

出处:`results/n_dev_record.json`(`pn`、`summary`、`st2`)、`results/rag_dev_record.json`(`summary`)。

| 项 | 值 | 范围 | 在范围内 |
|---|---|---|---|
| Acc(N, DEV-QA, learned) | 29/120 (0.2417) | [0.15, 0.35] | 是 |
| learned:natural | 7/30 (0.2333) | [0.10, 0.40] | 是 |
| learned:random | 1/4 (0.2500) | [0.10, 0.40] | 是 |
| Acc(N, DEV-QA, unread) | 19/80 (0.2375) | [0.10, 0.40] | 是 |
| Acc_CB(N) | 71/240 (0.2958) | [0.15, 0.35] | 是 |

PN 成立(`pn.holds` = true);ST2 未触发。N 的其余值:Acq1 11/48、Acq2 61/240、D2 391/700、D1-all 3.1105、D1-diff 3.2082、D1-same 2.8172。

RAG(在 N 上,DEV-QA):Acq1 233/240 (0.9708)、Acq2 77/80 (0.9625)、unread 49/160 (0.3063);缺项 0。

## (2) 每个做法每个种子每个阶段

出处:`results/runs/<run>.json` 的 `stop`、`start`、`checks`、`end`;`results/selection_freeze_record.json` 的 `statuses`、`not_run`。24 个 run(F 阶段 1、F-seq、F-rep4、F-rep1、F-cons、A 阶段 1、A-seq 各 3 个;Z 3 个)都已运行;**没有 NEVER、COARSE_JUMP 或 NOT_RUN**(`not_run` = [],`early_stop.arm_early_end` = [])。停止步都等于 s\*。

| run | 目标批 | T | a_0 | 转逐步的步 | s* | 停止值 a | 状态 | 终点检查 Acq1 / Acq2 | 检查次数(粗检/逐步/另一批) | checkpoint state_sha256 |
|---|---|---|---|---|---|---|---|---|---|---|
| F-stage1-101 | 批 1 | 2/5 | 11/48 | 30 | 65 | 4/5 (0.8000) | REACHED | 4/5 / 1/80 | 5/35/1 | `625bf2ba961fe1cc886df8033b81025780c3d17f1b9bceee20d5e963545b066c` |
| F-stage1-202 | 批 1 | 2/5 | 11/48 | 30 | 67 | 197/240 (0.8208) | REACHED | 197/240 / 1/48 | 5/37/1 | `baee92b65be411e3cd9acd6c73c8dc9d99fc915889d4672d47c41f36475a19f5` |
| F-stage1-303 | 批 1 | 2/5 | 11/48 | 30 | 72 | 49/60 (0.8167) | REACHED | 49/60 / 1/48 | 5/42/1 | `12a4bcf7b9fda1e30fd9fdd58bf02eae9265ffca603c10d613b32ab610322416` |
| F-seq-101 | 批 2 | 1/5 | 1/80 | 30 | 49 | 97/120 (0.8083) | REACHED | 13/24 / 97/120 | 5/19/1 | `17038b928d357efd87047ceb4a11c3c83b48988da69e1e778766b5a984c8be15` |
| F-seq-202 | 批 2 | 1/5 | 1/48 | 30 | 43 | 13/16 (0.8125) | REACHED | 23/30 / 13/16 | 5/13/1 | `32474ecd9e668439ba419e3837bce3d498a4f35fd7a5586a58e103a1b854f1d9` |
| F-seq-303 | 批 2 | 1/5 | 1/48 | 30 | 55 | 4/5 (0.8000) | REACHED | 61/80 / 4/5 | 5/25/1 | `2eb51e0a88dde8020429eb5678d05cac5adfbf49dbe71be7679a98f19fc98141` |
| F-rep4-101 | 批 2 | 1/5 | 1/80 | 36 | 66 | 193/240 (0.8042) | REACHED | 109/120 / 193/240 | 6/30/1 | `6fdc7fcd73f91540f162aa732cc712e0c87920fa35c00472c0574a225a5b9f11` |
| F-rep4-202 | 批 2 | 1/5 | 1/48 | 36 | 63 | 13/16 (0.8125) | REACHED | 11/12 / 13/16 | 6/27/1 | `b6c93a7a53c48c1f44a5484de119b065c3a41c30f1c8c62a48ad57ba6b94310d` |
| F-rep4-303 | 批 2 | 1/5 | 1/48 | 36 | 70 | 4/5 (0.8000) | REACHED | 107/120 / 4/5 | 6/34/1 | `de2534cca9042bc5d8dc40897afa856a2fc5d51bda05407258a368c06e65179c` |
| F-rep1-101 | 批 2 | 1/5 | 1/80 | 30 | 52 | 13/16 (0.8125) | REACHED | 11/16 / 13/16 | 5/22/1 | `ad12ca9e24963e07128112b565f5ee263bd620975953ab1991b80834ae84f910` |
| F-rep1-202 | 批 2 | 1/5 | 1/48 | 30 | 49 | 197/240 (0.8208) | REACHED | 181/240 / 197/240 | 5/19/1 | `0493675b558f9ed60371ac9f16ae90d7984e622d345d4e0839d5ba087488427b` |
| F-rep1-303 | 批 2 | 1/5 | 1/48 | 30 | 50 | 4/5 (0.8000) | REACHED | 5/6 / 4/5 | 5/20/1 | `9d7cd3df4483104292f6ddf373822e77b43e8335839cf2549da8de93561b7d17` |
| F-cons-101 | 批 1 | 1/5 | 13/24 | 无粗检;a_0 ≥ T,从第 1 步起逐步 | 17 | 197/240 (0.8208) | REACHED | 197/240 / 161/240 | 0/17/1 | `c5e932fd249655525620983d16fe015212a04a915de0c2b055421712e5d8d3d3` |
| F-cons-202 | 批 1 | 1/5 | 23/30 | 无粗检;a_0 ≥ T,从第 1 步起逐步 | 5 | 49/60 (0.8167) | REACHED | 49/60 / 31/40 | 0/5/1 | `e345f624866240d52637de0d24a659e5f0ac8bb59f51d0c55052bd4c81121d49` |
| F-cons-303 | 批 1 | 1/5 | 61/80 | 无粗检;a_0 ≥ T,从第 1 步起逐步 | 7 | 4/5 (0.8000) | REACHED | 4/5 / 47/60 | 0/7/1 | `366cf4e2c8b6a1375d978fa8b07d340ab85fe5d1bccd9cc4a534a4bf7e0be463` |
| A-stage1-101 | 批 1 | 2/5 | 11/48 | 18 | 52 | 49/60 (0.8167) | REACHED | 49/60 / 1/60 | 3/34/1 | `9e345f4bf7bdf8a337e03887c02d83907a5faaf8fec26fb83c7309ffdada3183` |
| A-stage1-202 | 批 1 | 2/5 | 11/48 | 24 | 59 | 41/48 (0.8542) | REACHED | 41/48 / 1/80 | 4/35/1 | `d44dd01c1add37e6844526356633c1706302ca3f2b016c73a37bf396876f8471` |
| A-stage1-303 | 批 1 | 2/5 | 11/48 | 18 | 60 | 49/60 (0.8167) | REACHED | 49/60 / 7/240 | 3/42/1 | `2b38a8c9b4dabb1f690876a62ae4fdd9497dcf3623b5408423c6790ee29bb4dc` |
| A-seq-101 | 批 2 | 1/5 | 1/60 | 24 | 43 | 193/240 (0.8042) | REACHED | 23/40 / 193/240 | 4/19/1 | `1c63573eee5505ee6d6a046bd7485102eded119eae7ecff5056d5cc5b002acb5` |
| A-seq-202 | 批 2 | 1/5 | 1/80 | 24 | 40 | 67/80 (0.8375) | REACHED | 73/120 / 67/80 | 4/16/1 | `414ef3a129a4abf72d851cc544bb3f284cc288e9d8004642b5c8e3b14bedb260` |
| A-seq-303 | 批 2 | 1/5 | 7/240 | 24 | 46 | 193/240 (0.8042) | REACHED | 139/240 / 193/240 | 4/22/1 | `027bc551c8995f0108998664270d9d54568033baae3d10dad8cfeca5db6373d3` |

检查序列(`<步>c:<Acq1>/<Acq2>` 为粗检的两批;`<步>f:<a>` 为逐步检查的目标批;`<步>o:<值>` 为 s\* 之后另一批的打分;出处:`results/runs/<run>.json` 的 `checks`):

- F-stage1-101:6c:7/24/59/240 12c:7/24/11/40 18c:7/24/31/120 24c:13/40/5/24 30c:49/120/31/240 31f:13/30 32f:7/16 33f:107/240 34f:1/2 35f:1/2 36f:25/48 37f:41/80 38f:43/80 39f:127/240 40f:25/48 41f:13/24 42f:17/30 43f:67/120 44f:23/40 45f:73/120 46f:37/60 47f:73/120 48f:149/240 49f:151/240 50f:151/240 51f:31/48 52f:19/30 53f:77/120 54f:13/20 55f:27/40 56f:27/40 57f:27/40 58f:2/3 59f:83/120 60f:43/60 61f:89/120 62f:179/240 63f:61/80 64f:31/40 65f:4/5 65o:1/80
- F-stage1-202:6c:23/80/59/240 12c:13/48/67/240 18c:23/80/7/24 24c:1/3/7/30 30c:5/12/1/6 31f:17/40 32f:17/40 33f:13/30 34f:7/16 35f:37/80 36f:39/80 37f:109/240 38f:7/15 39f:113/240 40f:31/60 41f:8/15 42f:8/15 43f:31/60 44f:133/240 45f:139/240 46f:71/120 47f:7/12 48f:47/80 49f:29/48 50f:71/120 51f:143/240 52f:47/80 53f:23/40 54f:143/240 55f:37/60 56f:151/240 57f:149/240 58f:151/240 59f:31/48 60f:53/80 61f:27/40 62f:41/60 63f:169/240 64f:11/15 65f:23/30 66f:47/60 67f:197/240 67o:1/48
- F-stage1-303:6c:11/40/21/80 12c:23/80/13/48 18c:23/80/23/80 24c:19/60/5/24 30c:33/80/17/120 31f:9/20 32f:23/48 33f:41/80 34f:131/240 35f:119/240 36f:131/240 37f:43/80 38f:25/48 39f:41/80 40f:41/80 41f:21/40 42f:25/48 43f:133/240 44f:17/30 45f:17/30 46f:23/40 47f:131/240 48f:127/240 49f:43/80 50f:131/240 51f:137/240 52f:29/48 53f:49/80 54f:3/5 55f:29/48 56f:37/60 57f:19/30 58f:157/240 59f:2/3 60f:7/10 61f:43/60 62f:29/40 63f:181/240 64f:31/40 65f:47/60 66f:63/80 67f:23/30 68f:37/48 69f:37/48 70f:23/30 71f:37/48 72f:49/60 72o:1/48
- F-seq-101:6c:61/80/3/80 12c:77/120/3/40 18c:47/80/23/240 24c:37/60/41/240 30c:19/24/73/240 31f:83/240 32f:2/5 33f:53/120 34f:29/60 35f:31/60 36f:67/120 37f:5/8 38f:79/120 39f:53/80 40f:169/240 41f:11/16 42f:17/24 43f:57/80 44f:29/40 45f:179/240 46f:91/120 47f:31/40 48f:191/240 49f:97/120 49o:13/24
- F-seq-202:6c:4/5/1/40 12c:187/240/1/24 18c:11/16/17/240 24c:57/80/5/48 30c:5/6/27/80 31f:3/8 32f:5/12 33f:37/80 34f:127/240 35f:9/16 36f:73/120 37f:27/40 38f:169/240 39f:57/80 40f:89/120 41f:179/240 42f:19/24 43f:13/16 43o:23/30
- F-seq-303:6c:197/240/1/48 12c:47/60/1/24 18c:83/120/7/80 24c:181/240/1/10 30c:5/6/17/60 31f:71/240 32f:41/120 33f:47/120 34f:9/20 35f:29/60 36f:43/80 37f:11/20 38f:67/120 39f:139/240 40f:3/5 41f:73/120 42f:31/48 43f:79/120 44f:83/120 45f:59/80 46f:23/30 47f:91/120 48f:3/4 49f:3/4 50f:181/240 51f:89/120 52f:179/240 53f:37/48 54f:37/48 55f:4/5 55o:61/80
- F-rep4-101:6c:63/80/7/240 12c:89/120/1/20 18c:181/240/17/240 24c:187/240/11/120 30c:49/60/19/240 36c:5/6/11/48 37f:21/80 38f:19/60 39f:11/30 40f:3/8 41f:19/48 42f:11/24 43f:29/60 44f:61/120 45f:41/80 46f:127/240 47f:43/80 48f:11/20 49f:131/240 50f:11/20 51f:133/240 52f:9/16 53f:17/30 54f:7/12 55f:51/80 56f:27/40 57f:83/120 58f:57/80 59f:181/240 60f:11/15 61f:181/240 62f:91/120 63f:61/80 64f:191/240 65f:19/24 66f:193/240 66o:109/120
- F-rep4-202:6c:199/240/1/60 12c:191/240/1/40 18c:187/240/1/20 24c:63/80/17/240 30c:197/240/5/48 36c:7/8/37/120 37f:77/240 38f:77/240 39f:79/240 40f:17/48 41f:3/8 42f:23/60 43f:2/5 44f:13/30 45f:7/16 46f:9/20 47f:37/80 48f:119/240 49f:121/240 50f:131/240 51f:23/40 52f:143/240 53f:29/48 54f:31/48 55f:53/80 56f:11/16 57f:57/80 58f:17/24 59f:11/15 60f:23/30 61f:47/60 62f:19/24 63f:13/16 63o:11/12
- F-rep4-303:6c:101/120/1/60 12c:103/120/1/30 18c:197/240/1/16 24c:41/48/1/12 30c:37/40/7/40 36c:211/240/11/40 37f:3/10 38f:7/20 39f:91/240 40f:17/40 41f:53/120 42f:11/24 43f:29/60 44f:23/48 45f:41/80 46f:43/80 47f:9/16 48f:9/16 49f:17/30 50f:47/80 51f:29/48 52f:5/8 53f:151/240 54f:149/240 55f:51/80 56f:79/120 57f:161/240 58f:27/40 59f:163/240 60f:83/120 61f:169/240 62f:7/10 63f:173/240 64f:29/40 65f:91/120 66f:187/240 67f:23/30 68f:47/60 69f:19/24 70f:4/5 70o:107/120
- F-rep1-101:6c:61/80/1/30 12c:161/240/3/40 18c:37/60/1/10 24c:41/60/31/240 30c:97/120/19/80 31f:1/4 32f:73/240 33f:49/120 34f:13/30 35f:29/60 36f:1/2 37f:21/40 38f:17/30 39f:71/120 40f:37/60 41f:77/120 42f:79/120 43f:2/3 44f:27/40 45f:41/60 46f:7/10 47f:57/80 48f:173/240 49f:89/120 50f:61/80 51f:187/240 52f:13/16 52o:11/16
- F-rep1-202:6c:97/120/1/40 12c:47/60/11/240 18c:57/80/1/20 24c:61/80/23/240 30c:71/80/73/240 31f:43/120 32f:23/60 33f:17/40 34f:7/15 35f:61/120 36f:67/120 37f:137/240 38f:3/5 39f:157/240 40f:41/60 41f:169/240 42f:35/48 43f:3/4 44f:91/120 45f:179/240 46f:61/80 47f:61/80 48f:63/80 49f:197/240 49o:181/240
- F-rep1-303:6c:5/6/1/60 12c:19/24/1/24 18c:29/40/17/240 24c:187/240/11/120 30c:49/60/71/240 31f:13/40 32f:7/20 33f:2/5 34f:13/30 35f:37/80 36f:113/240 37f:61/120 38f:67/120 39f:7/12 40f:143/240 41f:151/240 42f:53/80 43f:53/80 44f:2/3 45f:169/240 46f:57/80 47f:173/240 48f:59/80 49f:23/30 50f:4/5 50o:5/6
- F-cons-101:1f:9/16 2f:137/240 3f:71/120 4f:29/48 5f:5/8 6f:51/80 7f:51/80 8f:13/20 9f:157/240 10f:27/40 11f:11/16 12f:57/80 13f:43/60 14f:89/120 15f:37/48 16f:19/24 17f:197/240 17o:161/240
- F-cons-202:1f:23/30 2f:187/240 3f:19/24 4f:191/240 5f:49/60 5o:31/40
- F-cons-303:1f:23/30 2f:31/40 3f:47/60 4f:63/80 5f:47/60 6f:63/80 7f:4/5 7o:47/60
- A-stage1-101:6c:13/48/29/120 12c:7/20/9/40 18c:33/80/1/6 19f:49/120 20f:7/15 21f:53/120 22f:109/240 23f:7/15 24f:23/48 25f:39/80 26f:23/48 27f:119/240 28f:1/2 29f:31/60 30f:29/60 31f:25/48 32f:1/2 33f:31/60 34f:11/20 35f:11/20 36f:131/240 37f:139/240 38f:139/240 39f:29/48 40f:149/240 41f:5/8 42f:77/120 43f:77/120 44f:31/48 45f:53/80 46f:11/16 47f:83/120 48f:7/10 49f:169/240 50f:181/240 51f:47/60 52f:49/60 52o:1/60
- A-stage1-202:6c:7/24/67/240 12c:19/60/17/80 18c:29/80/17/120 24c:113/240/7/120 25f:7/15 26f:23/48 27f:1/2 28f:19/40 29f:109/240 30f:11/24 31f:37/80 32f:19/40 33f:19/40 34f:31/60 35f:67/120 36f:9/16 37f:139/240 38f:9/16 39f:71/120 40f:29/48 41f:73/120 42f:149/240 43f:51/80 44f:77/120 45f:77/120 46f:79/120 47f:19/30 48f:31/48 49f:77/120 50f:13/20 51f:157/240 52f:163/240 53f:43/60 54f:29/40 55f:179/240 56f:181/240 57f:187/240 58f:63/80 59f:41/48 59o:1/80
- A-stage1-303:6c:67/240/4/15 12c:27/80/5/24 18c:33/80/41/240 19f:7/16 20f:11/24 21f:113/240 22f:39/80 23f:25/48 24f:121/240 25f:39/80 26f:103/240 27f:61/120 28f:59/120 29f:23/48 30f:39/80 31f:29/60 32f:61/120 33f:1/2 34f:21/40 35f:13/24 36f:8/15 37f:133/240 38f:9/16 39f:49/80 40f:49/80 41f:49/80 42f:49/80 43f:157/240 44f:83/120 45f:169/240 46f:29/40 47f:35/48 48f:59/80 49f:37/48 50f:23/30 51f:23/30 52f:181/240 53f:23/30 54f:181/240 55f:23/30 56f:59/80 57f:3/4 58f:31/40 59f:63/80 60f:49/60 60o:7/240
- A-seq-101:6c:13/16/1/30 12c:173/240/3/40 18c:57/80/29/240 24c:167/240/37/120 25f:27/80 26f:29/80 27f:53/120 28f:59/120 29f:143/240 30f:2/3 31f:169/240 32f:17/24 33f:57/80 34f:169/240 35f:173/240 36f:173/240 37f:169/240 38f:59/80 39f:11/15 40f:179/240 41f:89/120 42f:23/30 43f:193/240 43o:23/40
- A-seq-202:6c:203/240/7/240 12c:13/16/1/16 18c:173/240/41/240 24c:199/240/33/80 25f:53/120 26f:113/240 27f:61/120 28f:17/30 29f:49/80 30f:157/240 31f:41/60 32f:17/24 33f:169/240 34f:7/10 35f:157/240 36f:167/240 37f:173/240 38f:179/240 39f:191/240 40f:67/80 40o:73/120
- A-seq-303:6c:13/16/3/80 12c:61/80/1/12 18c:13/20/29/240 24c:191/240/79/240 25f:101/240 26f:31/60 27f:9/16 28f:49/80 29f:13/20 30f:2/3 31f:161/240 32f:157/240 33f:13/20 34f:2/3 35f:53/80 36f:27/40 37f:7/10 38f:35/48 39f:61/80 40f:61/80 41f:91/120 42f:181/240 43f:179/240 44f:91/120 45f:31/40 46f:193/240 46o:139/240

F-rep1 的取到次数(批 1 的 120 条 fact;出处:`selection_freeze_record.json` 的 `draws` 与 `dev_values.f_rep1_groups`):

| 种子 | 取到 1 次 | 取到 2 次 | 未取到 |
|---|---|---|---|
| 101 | 52 | 0 | 68 |
| 202 | 49 | 0 | 71 |
| 303 | 50 | 0 | 70 |

## (3) Z 的三个种子

出处:`results/runs/Z-<种子>.json` 的 `z`、`stop`。每个种子 30 步,learning rate 0,第 6、12、18 步粗检。

| 种子 | 参照 | (i) 参数张量 | (ii) 第 6 / 12 / 18 步(每次 480 问) | 结论 |
|---|---|---|---|---|
| 101 | F-stage1-101@65 的终点检查 | 311 个张量,不等 0 | 不等 0 / 0 / 0,最大差 0.0 / 0.0 / 0.0 | 成立 |
| 202 | F-stage1-202@67 | 311 个,不等 0 | 0 / 0 / 0,最大差 0.0 | 成立 |
| 303 | F-stage1-303@72 | 311 个,不等 0 | 0 / 0 / 0,最大差 0.0 | 成立 |

ST24 未触发。

## (4) 相等性核对 E2、E3

出处:`selection_freeze_record.json` 的 `equality`。运行中(`during_run`)39 项(E2、E3),全部成立;段 8 的复核(`segment8`)18 项,全部成立;`problems` = []。ST27 未触发。

## (5) 段 3 末的阳性对照(ST25)

出处:`selection_freeze_record.json` 的 `forgetting`(检查值,DEV)。遗忘量 = Acq1(F 阶段 1 终点检查) − Acq1(F-seq 终点检查):

| 种子 | F 阶段 1 终点 Acq1 | F-seq 终点 Acq1 | 遗忘量 |
|---|---|---|---|
| 101 | 4/5 | 13/24 | 31/120 (0.2583) |
| 202 | 197/240 | 23/30 | 13/240 (0.0542) |
| 303 | 49/60 | 61/80 | 13/240 (0.0542) |
| 平均 | | | **11/90 (0.1222)** |

界限 1/10;平均 ≥ 0.10,`holds` = true,ST25 未触发。

## (6) 选择冻结记录:可比较性与 TEST 清单

出处:`results/selection_freeze_record.json`(提交 56f70b9)。`mode` = "formal";`early_stop.stop` = null(`final_status` null,`arm_early_end` [])。

可比较性(`statuses.<做法>.comparable`):F-stage1 是、F-seq 是、F-rep4 是、F-rep1 是、F-cons 是、A-stage1 是、A-seq 是。

TEST 清单(`test_checkpoints`):21 个 checkpoint(F 阶段 1 的 3 个、F-seq、F-rep4、F-rep1、F-cons、A-seq 各 3 个终点、A 阶段 1 的 3 个),每个的 `state_sha256` 见上面第 (2) 项的表(与 run 记录的 `end.state_sha256` 相同);另有 N(`n_state_sha256` `ecf6f12a3a3e32e4dd2a9e60957807efc5e32ab1f3d0daeaec4173ba40b781be`)与 RAG。

## (7) DEV 上第 10 节的报告量

出处:`selection_freeze_record.json` 的 `dev_values`。**DEV 上的全部量都是次要的,DEV 上比较的词不是结论**(`dev_values.note`;协议第 10.4 节末句)。完整的值(含 D1、D2、干扰、RAG 比较与各种子的区间)见该字段。

主比较族(DEV):

| 比较 | 量 | Δ(三种子平均) | 区间 | 各种子 Δ | 词(DEV,非结论) |
|---|---|---|---|---|---|
| F-rep4 − F-seq | R(批 1) | 31/144 (0.2153) | [0.1583, 0.2750] | 11/30、3/20、31/240 | superior |
| F-rep1 − F-seq | R(批 1) | 49/720 (0.0681) | [0.0097, 0.1264] | 7/48、−1/80、17/240 | non-inferior |
| A-seq − F-seq | R(批 1) | −37/360 (−0.1028) | [−0.1806, −0.0285] | 1/30、−19/120、−11/60 | inconclusive |
| F-cons − F-seq | Acq2(批 2) | −23/360 (−0.0639) | [−0.0979, −0.0306] | −11/80、−3/80、−1/60 | inconclusive |

每个做法的 DEV 平均值(完整评测;`dev_values.values`):

| 做法 | R | Acq1 | Acq2 | unread | ρ |
|---|---|---|---|---|---|
| F-stage1 | — | 13/16 | 13/720 | 39/160 | — |
| A-stage1 | — | 199/240 | 7/360 | 37/160 | — |
| F-seq | 497/720 (0.6903) | 497/720 | 581/720 (0.8069) | 7/30 | 83/105 |
| F-rep4 | 163/180 (0.9056) | 163/180 | 29/36 (0.8056) | 11/48 | 487/420 |
| F-rep1 | 91/120 (0.7583) | 91/120 | 73/90 (0.8111) | 107/480 | 127/140 |
| F-cons | 13/16 (0.8125) | 13/16 | 107/144 (0.7431) | 19/80 | 1 |
| A-seq | 47/80 (0.5875) | 47/80 | 587/720 (0.8153) | 29/120 | 43/72 |

学习量匹配(`dev_values.matching`,容差 1/20):F-rep4 差 −1/720、F-rep1 差 1/240、A-seq 差 1/120,全部 matched。F-cons 的 R 与 F-seq 之差 11/90,区间 [0.0875, 0.1583](`dev_values.f_cons_r`,只报告;记录中的说明:F-cons 的终点由「Acq1 ≥ 0.80 即停」决定,它的 R 高于 F-seq 不作为机制有效的证据)。

代价(三种子平均;`selection_freeze_record.json` 的 `cost`):A-seq 43.0 步;F-cons 58.67 步(F-seq 阶段 2 与阶段 3 合计);其余见该字段。

## (8) GPU 时间、预检与机器

- 累计 GPU 秒数(正式运行,不含段 T;`results/gpu_clock.json` 的唯一一段 [1796695303.2384, 1796705760.8342]):**10,457.6 秒(2.905 小时)**。段 T(试跑)另计:1,398.7 秒(0.389 小时;`gpu_trial/trial_record.json: gpu_seconds`)。
- 预检(`results/preflight_record.json`):`estimate_hours` **8.797**(界限 10.5;ST11 未触发);t_coarse:F 15.389 秒、A 15.256 秒,取 15.389;t_fine:F 7.643 秒、A 7.626 秒,取 7.643;t_ev 117.05 秒;G 510.02 秒;t_F 0.2093、t_A 0.3609、t_load 5.333、t_save 18.712、t_reload 19.702 秒。
- 预检显存(字节;`memory_check.methods.<F|A>.windows`;判定线 0.80 × 总显存 = 68,075,860,787):

| 方法 | 窗口 | max_memory_allocated | max_memory_reserved |
|---|---|---|---|
| F | 训练 | 34,538,677,248 | 35,521,560,576 |
| F | 粗检 | 23,595,472,384 | 24,706,547,712 |
| F | 逐步检查 | 23,518,990,848 | 24,595,398,656 |
| F | 评测 | 41,658,666,496 | 46,516,928,512 |
| A | 训练 | 46,296,220,160 | 47,735,373,824 |
| A | 粗检 | 30,478,830,080 | 32,663,142,400 |
| A | 逐步检查 | 30,402,348,544 | 32,583,450,624 |
| A | 评测 | 48,539,402,752 | 53,905,195,008 |

- 试跑(段 T,`gpu_trial/trial_record.json`,提交 cb45bbde,PASS,`decision.problems` 为空):粗检 16 次,共 250.9 秒,单次最大 18.74 秒,max_memory_reserved 最大 32,296,140,800、max_memory_allocated 最大 30,478,830,080;逐步检查 35 次,共 271.3 秒,单次最大 7.99 秒,max_memory_reserved 最大 32,216,449,024、max_memory_allocated 最大 30,478,830,080;全部部分中 max_memory_reserved 最大 53,842,280,448(完整 DEV 评测,总显存的 0.633)。
- 设备全名 `NVIDIA A100 80GB PCIe`;主机名 `4b283c44b2d8`(与试跑记录相同,`results/step1_record.json` 的 `device.gpu_trial.same_machine` = true)。
- 磁盘剩余(`df -h /`,04:57 UTC 后):350G 中已用 171G,可用 180G。

## (9) 最后一次推送后的提交号

本报告提交之前:`dea26925fc41b868490c17be654f55df9e7a5809`(本报告的提交号见 `git log -1 -- metrix/e2b/reports/STOP_B_REPORT.md`)。

## Owner 的附加条件(正式运行指令第四部分 B 的 (1)–(4))

核对时间 20261208T045855Z;所有值用 `git show origin/metrix-e2:<路径>` 从远端最新提交(`793df4f1`,即本报告第一次提交之后)读出。

| 项 | 条件 | 读数 | 成立 |
|---|---|---|---|
| (1) | F-seq 可比较 | `statuses.F-seq.comparable` = true;三个种子 REACHED | 是 |
| (2) | F-rep4、F-rep1、F-cons、A-seq 中可比较的 ≥ 3 个 | 四个都 comparable = true,计 4 | 是 |
| (3) | 三个种子的 Z 的 (i)(ii) 全部成立;E2、E3 全部成立 | Z-101/202/303:(i) 311 个张量不等 0;(ii) 第 6、12、18 步各 480 问,不等 0,最大差 0.0;相等性 during_run 39 项、segment8 18 项、run 记录 start.equality 36 项全部成立,problems [] | 是 |
| (4) | 累计 GPU 秒(不含段 T)+ 协议第 13 节 TEST 段的上限估算 ≤ 41,040 秒 | 10,457.6 + 4,032.0(1.120 小时,协议第 13 节表中 TEST 一行)= 14,489.6 秒;参考:以预检实测常数计的同一 TEST 项为 4,148.3 秒,和 14,605.9 秒 | 是 |

**四项全部成立**:按指令不等待,依次执行 RUNBOOK 第 3.9、3.10、3.11 节。

核对的原始输出(`/root/metrix-run/work/command_output/stop_b_conditions_20261208T045855Z.txt`):

```
remote origin/metrix-e2: 793df4f1380bb60a05ff29797d03d0486f7df218
selection_freeze_record: mode = formal ; early_stop.stop = None
(1) F-seq comparable = True ; seeds {'101': 'REACHED', '202': 'REACHED', '303': 'REACHED'} -> True
(2) comparable among F-rep4, F-rep1, F-cons, A-seq: {'F-rep4': True, 'F-rep1': True, 'F-cons': True, 'A-seq': True} count 4 >= 3 -> True
   Z-101: (i) holds=True tensors=311 unequal=0; (ii) [(6, 480, 0, 0.0), (12, 480, 0, 0.0), (18, 480, 0, 0.0)]; z.holds=True; freeze status {'holds': True, 'status': 'DONE'}
   Z-202: (i) holds=True tensors=311 unequal=0; (ii) [(6, 480, 0, 0.0), (12, 480, 0, 0.0), (18, 480, 0, 0.0)]; z.holds=True; freeze status {'holds': True, 'status': 'DONE'}
   Z-303: (i) holds=True tensors=311 unequal=0; (ii) [(6, 480, 0, 0.0), (12, 480, 0, 0.0), (18, 480, 0, 0.0)]; z.holds=True; freeze status {'holds': True, 'status': 'DONE'}
   equality: during_run 39 (all hold True), segment8 18 (all hold True), kinds ['E2', 'E3'], problems []
   run records start.equality: 36 items, all hold True
(3) Z (i)(ii) all three seeds and E2, E3 all hold -> True
(4) cumulative GPU seconds (formal, without segment T) = 10457.6; protocol 13 TEST segment upper bound = 1.120 h = 4032.0 s; sum = 14489.6; bound 0.95*12.0*3600 = 41040.0 -> True
    (reference only: same TEST terms with the preflight-measured constants: 4148.3 s; sum 14605.9 <= 41040.0: True)
ALL FOUR HOLD: True
```

核对脚本(Executor 自写,只读 `git show`):

```python
import json, subprocess, sys
from fractions import Fraction as Fr
def show(p):
    return json.loads(subprocess.run(['git','show','origin/metrix-e2:'+p],check=True,capture_output=True).stdout)
head=subprocess.run(['git','rev-parse','origin/metrix-e2'],check=True,capture_output=True,text=True).stdout.strip()
print('remote origin/metrix-e2:', head)
s=show('metrix/e2b/results/selection_freeze_record.json')
print('selection_freeze_record: mode =', s['mode'], '; early_stop.stop =', s['early_stop']['stop'])
st=s['statuses']
c1=st['F-seq']['comparable'] is True
print('(1) F-seq comparable =', st['F-seq']['comparable'], '; seeds', {k:v['status'] for k,v in st['F-seq']['seeds'].items()}, '->', c1)
four=['F-rep4','F-rep1','F-cons','A-seq']; comp={a:st[a]['comparable'] for a in four}
c2=sum(v is True for v in comp.values())>=3
print('(2) comparable among F-rep4, F-rep1, F-cons, A-seq:', comp, 'count', sum(v is True for v in comp.values()), '>= 3 ->', c2)
zs=[]
for sd in ('101','202','303'):
    z=show('metrix/e2b/results/runs/Z-%s.json'%sd)['z']
    i=z['i']['holds'] is True; ii=all(c['unequal']==0 for c in z['ii']) and len(z['ii'])==3
    print('   Z-%s: (i) holds=%s tensors=%d unequal=%d; (ii) %s; z.holds=%s; freeze status %s' % (sd, z['i']['holds'], z['i']['tensors'], len(z['i']['unequal']), [(c['step'],c['questions'],c['unequal'],c['max_abs_diff']) for c in z['ii']], z['holds'], st['Z']['seeds'][sd]))
    zs.append(i and ii and z['holds'] is True and st['Z']['seeds'][sd]['holds'] is True)
eq=s['equality']; allr=eq['during_run']+eq['segment8']
eqok=all(e['holds'] is True for e in allr) and not eq['problems']
print('   equality: during_run %d (all hold %s), segment8 %d (all hold %s), kinds %s, problems %s' % (len(eq['during_run']), all(e['holds'] for e in eq['during_run']), len(eq['segment8']), all(e['holds'] for e in eq['segment8']), sorted({e['check'] for e in allr}), eq['problems']))
# also every run record's start equality
runeq=[]
for name in s['runs']:
    r=show(s['runs'][name]['record'])
    for k,v in ((r.get('start') or {}).get('equality') or {}).items():
        runeq.append(v['holds'] is True)
print('   run records start.equality: %d items, all hold %s' % (len(runeq), all(runeq)))
c3=all(zs) and eqok and all(runeq)
print('(3) Z (i)(ii) all three seeds and E2, E3 all hold ->', c3)
g=show('metrix/e2b/results/gpu_clock.json')
assert g['open'] is None
gpu=sum(b-a for a,b in g['segments'])
test_upper_h=1.120; test_upper=test_upper_h*3600
bound=0.95*12.0*3600
c4=gpu+test_upper<=bound
print('(4) cumulative GPU seconds (formal, without segment T) = %.1f; protocol 13 TEST segment upper bound = %.3f h = %.1f s; sum = %.1f; bound 0.95*12.0*3600 = %.1f -> %s' % (gpu, test_upper_h, test_upper, gpu+test_upper, bound, c4))
p=show('metrix/e2b/results/preflight_record.json')['preflight']['estimate']['terms']
alt=sum(t[4] for t in p if t[0] in ('test','rag_test'))+1*show('metrix/e2b/results/preflight_record.json')['preflight']['measured_seconds']['t_load']+21*show('metrix/e2b/results/preflight_record.json')['preflight']['measured_seconds']['t_reload']
print('    (reference only: same TEST terms with the preflight-measured constants: %.1f s; sum %.1f <= %.1f: %s)' % (alt, gpu+alt, bound, gpu+alt<=bound))
ok=c1 and c2 and c3 and c4
print('ALL FOUR HOLD:', ok)
sys.exit(0 if ok else 1)
```
