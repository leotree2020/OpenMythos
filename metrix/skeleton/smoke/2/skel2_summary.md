SANDBOX：不是证据 · 判定：DELTA_OK

**SMOKE — CPU smoke run: random small model, synthetic data, designed check values; not a result**

# SKEL-2 摘要：把 DIRECT（全参数）训练出的权重与 N 的差做成可挂上、摘下的文件（位模式差量）

依据：metrix/skeleton/OWNER_MESSAGE_2.md（A、B 部分）与 metrix/skeleton/OWNER_MESSAGE_2_RULING.md（差量的定义改为 int32 位模式之差）；判定规则写死在 skel2_analysis.py。只用 TRAIN 与 DEV，不生成、不读取任何 TEST。

- 运行：2026-12-21T04:23:22Z；主机 vm；设备 cpu (smoke)；提交 cec394af6d53815899dc21653a3317d610c793ab
- GPU 时钟：51 秒；结束原因：complete: 3 units；退出码 0
- 差量：int32 bit-pattern difference (trained - N, wrapping) of every parameter tensor；文件类型字段 `delta_bits`；挂上 = 每个参数张量的位模式原地加（int32 环绕），摘下 = 原地减；不保存 N 的副本
- 训练：SB16 的 DIRECT 重放（sb16_train.train_f；E2B 的 F-stage1 与 F-rep4.stage2，按 SB16 记录的停止步，不做检查）
- SB16 的结果：`metrix/sandbox/sb16/smoke/sb16_result.json`（sha256 `4550ba4f69cbe853…`，提交 f8693047920d7b3f6d09a80a7d496e67e51fcd98，主机 vm，设备 cpu (smoke)；与本次设备全名相同：True）
- N 的 state_sha256（E2B 的记录）：`a895622c8065094db612d950ad39d072c87a5894603950ddba98d44b524ee251`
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
| DELTA-101 | DONE | 9 + 7 / 9 + 7 | 3/10 / 1/5（3/10 / 1/5） | 相同（40 个事实，0 个不同） | 3/10 / 1/5（3/10 / 1/5） | 相同（80 个事实，0 个不同） | **不同** |
| DELTA-202 | DONE | 8 + 6 / 8 + 6 | 3/10 / 1/5（3/10 / 1/5） | 相同（40 个事实，0 个不同） | 3/10 / 1/5（3/10 / 1/5） | 相同（80 个事实，0 个不同） | **不同** |

## state_sha256（train.state_sha256；逐位）

| 单元 | 训练后 | 训练后 = SB16 重放的记录 | 求差用的 N = N 的记录 | 摘下后 = N | 重新加载并挂上后 = 训练后 | 关闭（再次摘下）后 = N |
|---|---|---|---|---|---|---|
| DELTA-101 | `67b0f6a50b2a5a1339fcb56214d8b513aaca572b5ed3af9cfa12baa0f4af940c` | **不同** | 相同 | 相同 | 相同 | 相同 |
| DELTA-202 | `e9006ecd71d0afbb145ed71c353e09852b08bd816753e4b7a9ca770a915f1d02` | **不同** | 相同 | 相同 | 相同 | 相同 |

「训练后 = SB16 重放的记录」与上表「评测的全部单元与 SB16」只报告，不进入判定（SB16 记录的是它自己重放后的 state_sha256；判定只比 Acq1、Acq2 与逐事实得分）。

CPU 冒烟说明：这两列在冒烟里可以不同——SB16 入库的冒烟记录是另一次 CPU 运行的，浮点末位（NLL、logit）与本机不同（推算：两份记录的得分全同、只在小数末位有差；没有另做实验确认原因）。

## 差量文件（仓库之外；A3）

| 单元 | 文件 | 字节 | 文件 sha256 | 差量张量 state_sha256 | 张量数 / 值的个数 | 位模式有变化的值 |
|---|---|---|---|---|---|---|
| DELTA-101 | `/tmp/claude-0/s/194857502410/scratchpad/work2/modules/20261221T042322Z/DELTA-101.pt` | 39202545 | `47896b42e636944c749061959a3999640378de0382f5932872c6625a4a7e43d4` | `b9a2f4a138778c3c883635057bdc489d291ee72eaaf923083dc0cf17812c90f3` | 24 / 9798016 | 9797996 |
| DELTA-202 | `/tmp/claude-0/s/194857502410/scratchpad/work2/modules/20261221T042322Z/DELTA-202.pt` | 39202545 | `f605f4c782a47f071b67233c347c60f20447f62d289da36edb0dd41f92a5190c` | `d54f7f3fedadef5f03ced5a56f8b0c45c837886d3a3c323629dd6eb93bf5f3b0` | 24 / 9798016 | 9797990 |

文件里是位模式之差，不是可读的数值差；需要数值差时从 N 与挂上后的权重现算（skel_delta.numeric_difference）。

## 四把尺子（不重测：引用 SB16 对同一模型的数值）

来源：`metrix/sandbox/sb16/smoke/sb16_result.json` 的 DIRECT-101、DIRECT-202（相对 SB4 的 N）。本次运行以 state_sha256 与 DEV 评测核对挂上后的模型就是那个模型；D2'、GSM8K、IFEval 没有重测。

| 模型 | Acq1 | Acq2 | D1-diff（ΔNLL） | D2' 下降 | GSM8K 下降 | IFEval loose 下降 |
|---|---|---|---|---|---|---|
| DIRECT-101（SB16） | 3/10 (0.3000) | 1/5 (0.2000) | +0.0000 | 0 (0.0000) | 0 (0.0000) | 0 (0.0000) |
| DIRECT-202（SB16） | 3/10 (0.3000) | 1/5 (0.2000) | +0.0000 | 0 (0.0000) | 0 (0.0000) | 0 (0.0000) |

## 三种模式的入口（A4；MODES 单元：mode=base 与 mode=rag 的 DEV-QA，与 E2B 的 N、RAG DEV 记录核对；只报告）

| 模式 | Acq1 | Acq2 | 未读事实准确率 | 参照记录 | 参照的 Acq1 / Acq2 / 未读 | 三个数与逐事实得分是否相同 |
|---|---|---|---|---|---|---|
| base | 3/10 (0.3000) | 1/5 (0.2000) | 1/4 (0.2500) | the smoke model in SB16's smoke (n_reference) | 3/10 / 1/5 / 1/4 | 相同 |
| rag | 13/40 (0.3250) | 1/5 (0.2000) | 13/40 (0.3250) | metrix_e2b.rag.evaluate on the smoke model (this run, before the clock) | 13/40 / 1/5 / 13/40 | 相同 |

mode=module 由两个 DELTA 单元走通：同一个入口读文件、按文件内的类型字段（delta_bits）分派、核对 N 的哈希、挂上、评测、关闭时摘下。LoRA 文件（skel_lora_module）仍由同一入口接受。

## 各类操作的 GPU 秒数

check_end 6.2, delta_apply 0.0, delta_make 0.0, evaluation 12.0, evaluation_qa 24.0, hash_file 0.1, load 0.8, reload 0.4, save 0.2, state_sha 0.9, step_F8 5.2, verify_n 0.1
