SANDBOX：不是证据 · 判定：DELTA_OK

# SKEL-2 摘要：把 DIRECT（全参数）训练出的权重与 N 的差做成可挂上、摘下的文件（位模式差量）

依据：metrix/skeleton/OWNER_MESSAGE_2.md（A、B 部分）与 metrix/skeleton/OWNER_MESSAGE_2_RULING.md（差量的定义改为 int32 位模式之差）；判定规则写死在 skel2_analysis.py。只用 TRAIN 与 DEV，不生成、不读取任何 TEST。

- 运行：2026-12-21T05:23:27Z；主机 863bea7688ed；设备 NVIDIA A100 80GB PCIe；提交 406cd3c472d2155b767c9b52ab61fc1447b4cbb7
- GPU 时钟：689 秒；结束原因：complete: 3 units；退出码 0
- 差量：int32 bit-pattern difference (trained - N, wrapping) of every parameter tensor；文件类型字段 `delta_bits`；挂上 = 每个参数张量的位模式原地加（int32 环绕），摘下 = 原地减；不保存 N 的副本
- 训练：SB16 的 DIRECT 重放（sb16_train.train_f；E2B 的 F-stage1 与 F-rep4.stage2，按 SB16 记录的停止步，不做检查）
- SB16 的结果：`metrix/sandbox/sb16/results/sb16_result.json`（sha256 `6c5a907e0954246b…`，提交 22242f37892697008db35a1c54f83ced08a09069，主机 16ccc3ff47dc，设备 NVIDIA A100 80GB PCIe；与本次设备全名相同：True）
- N 的 state_sha256（E2B 的记录）：`ecf6f12a3a3e32e4dd2a9e60957807efc5e32ab1f3d0daeaec4173ba40b781be`
- TEST 守卫拒绝的路径：无

## 判定：DELTA_OK

两个种子的四项全部成立。

## 判定表（B3；每个种子四项）

| 种子 | 项 | 判读 |
|---|---|---|
| 101 | 重放到 SB16 的停止步后，两批逐事实得分与 SB16 相同 | 成立 |
| 101 | 摘下后 state_sha256 等于 N | 成立 |
| 101 | 重新加载差量并挂上后 state_sha256 等于训练后 | 成立 |
| 101 | 挂上状态下的完整 DEV 评测（Acq1、Acq2、逐事实得分）等于 SB16 | 成立 |
| 202 | 重放到 SB16 的停止步后，两批逐事实得分与 SB16 相同 | 成立 |
| 202 | 摘下后 state_sha256 等于 N | 成立 |
| 202 | 重新加载差量并挂上后 state_sha256 等于训练后 | 成立 |
| 202 | 挂上状态下的完整 DEV 评测（Acq1、Acq2、逐事实得分）等于 SB16 | 成立 |

规则：两个种子的四项都成立为 DELTA_OK；任一项不成立为 DELTA_FAIL（列出项；重放不同的种子就此停止，它后面没做的项列为没做完）；没有不成立的项而有没做完的项为 INVALID。MODES 单元只报告，不进入判定。

## 重放与评测的核对

| 单元 | 状态 | 步数（阶段 1 + 2）/ SB16 的停止步 | 重放后两批打分 Acq1 / Acq2（SB16 的） | 逐事实得分 | 挂上后完整 DEV 评测 Acq1 / Acq2（SB16 的） | 逐事实得分 | 评测的全部单元（QA、D1、D2）与 SB16 |
|---|---|---|---|---|---|---|---|
| DELTA-101 | DONE | 65 + 66 / 65 + 66 | 109/120 / 193/240（109/120 / 193/240） | 相同（240 个事实，0 个不同） | 109/120 / 193/240（109/120 / 193/240） | 相同（320 个事实，0 个不同） | 相同 |
| DELTA-202 | DONE | 67 + 63 / 67 + 63 | 11/12 / 13/16（11/12 / 13/16） | 相同（240 个事实，0 个不同） | 11/12 / 13/16（11/12 / 13/16） | 相同（320 个事实，0 个不同） | 相同 |

## state_sha256（train.state_sha256；逐位）

| 单元 | 训练后 | 训练后 = SB16 重放的记录 | 求差用的 N = N 的记录 | 摘下后 = N | 重新加载并挂上后 = 训练后 | 关闭（再次摘下）后 = N |
|---|---|---|---|---|---|---|
| DELTA-101 | `6fdc7fcd73f91540f162aa732cc712e0c87920fa35c00472c0574a225a5b9f11` | 相同 | 相同 | 相同 | 相同 | 相同 |
| DELTA-202 | `b6c93a7a53c48c1f44a5484de119b065c3a41c30f1c8c62a48ad57ba6b94310d` | 相同 | 相同 | 相同 | 相同 | 相同 |

「训练后 = SB16 重放的记录」与上表「评测的全部单元与 SB16」只报告，不进入判定（SB16 记录的是它自己重放后的 state_sha256；判定只比 Acq1、Acq2 与逐事实得分）。

## 差量文件（仓库之外；A3）

| 单元 | 文件 | 字节 | 文件 sha256 | 差量张量 state_sha256 | 张量数 / 值的个数 | 位模式有变化的值 |
|---|---|---|---|---|---|---|
| DELTA-101 | `/root/metrix-run/work/skel2/modules/20261221T052327Z/DELTA-101.pt` | 6882413947 | `edacd7eebd4c493da5c6bf0b2bdbd49179ca16851fab5778fca93b0732dae7bd` | `9022ab30210301ea7145025176dba2c56225b038360229ea8113e8bf714c4fd2` | 310 / 1720574976 | 1720564222 |
| DELTA-202 | `/root/metrix-run/work/skel2/modules/20261221T052327Z/DELTA-202.pt` | 6882413947 | `f3c34acaba90a9dea7fbb1b83d9f0f8c89b3b0c511882e6fb9569cee634b57af` | `30e1c8a6b3cdc116e510cedb3e1df300fdab51b6ac1ab5640a321d85e6ece237` | 310 / 1720574976 | 1720563922 |

文件里是位模式之差，不是可读的数值差；需要数值差时从 N 与挂上后的权重现算（skel_delta.numeric_difference）。

## 四把尺子（不重测：引用 SB16 对同一模型的数值）

来源：`metrix/sandbox/sb16/results/sb16_result.json` 的 DIRECT-101、DIRECT-202（相对 SB4 的 N）。本次运行以 state_sha256 与 DEV 评测核对挂上后的模型就是那个模型；D2'、GSM8K、IFEval 没有重测。

| 模型 | Acq1 | Acq2 | D1-diff（ΔNLL） | D2' 下降 | GSM8K 下降 | IFEval loose 下降 |
|---|---|---|---|---|---|---|
| DIRECT-101（SB16） | 109/120 (0.9083) | 193/240 (0.8042) | +0.8036 | 47/700 (0.0671) | 7/200 (0.0350) | 13/150 (0.0867) |
| DIRECT-202（SB16） | 11/12 (0.9167) | 13/16 (0.8125) | +0.7728 | 59/700 (0.0843) | 7/100 (0.0700) | 2/15 (0.1333) |

## 三种模式的入口（A4；MODES 单元：mode=base 与 mode=rag 的 DEV-QA，与 E2B 的 N、RAG DEV 记录核对；只报告）

| 模式 | Acq1 | Acq2 | 未读事实准确率 | 参照记录 | 参照的 Acq1 / Acq2 / 未读 | 三个数与逐事实得分是否相同 |
|---|---|---|---|---|---|---|
| base | 11/48 (0.2292) | 61/240 (0.2542) | 19/80 (0.2375) | metrix/e2b/results/n_dev_record.json | 11/48 / 61/240 / 19/80 | 相同 |
| rag | 233/240 (0.9708) | 77/80 (0.9625) | 49/160 (0.3063) | metrix/e2b/results/rag_dev_record.json | 233/240 / 77/80 / 49/160 | 相同 |

mode=module 由两个 DELTA 单元走通：同一个入口读文件、按文件内的类型字段（delta_bits）分派、核对 N 的哈希、挂上、评测、关闭时摘下。LoRA 文件（skel_lora_module）仍由同一入口接受。

## 各类操作的 GPU 秒数

check_end 30.2, delta_apply 11.6, delta_make 9.0, evaluation 217.5, evaluation_qa 71.0, hash_file 9.3, load 21.3, reload 65.9, save 27.2, state_sha 138.5, step_F8 67.9, verify_n 14.3
