data-auditor 的最终回答原文(逐字,未改动;终止前核对,2026-12-07,主机 b17f683e0421;该次核对写出的四个文件在提交 c6c7af6bdebb56fcabee77933bd0e4c8a81b76ab)

---

METRIX-E2 正式终止前核对(协议第 12 节第 13 步、第 14 节;RUNBOOK 第 6 节第 2 项),由 data-auditor 完成

**结论:PASS_EARLY_STOP**

| 项 | 值 |
|---|---|
| compared | 1619 |
| mismatches | 0 |
| missing | 0 |
| clone_head | dca82e1f7bea81ec34046809cb522aa9d06e0e37(与 `git ls-remote origin refs/heads/metrix-e2` 相同;克隆工作区干净) |

运行环境:Runpod 容器,主机名 b17f683e0421。只用了 CPU;没有加载任何模型权重或 tokenizer;没有访问 /root/metrix-run/;没有读取或生成任何 TEST 数据。脚本没有导入、调用或复制 `metrix/e2/src` 与 `run_e2.py` 的任何代码。

## 运行的命令
1. `git clone --branch metrix-e2 https://github.com/leotree2020/OpenMythos.git /root/da-termination-clone`。运行前该目录不存在。之后只读这个克隆。
2. `cd /tmp && python3 -I /root/OpenMythos/metrix/e2/audit/termination_check.formal.py /root/da-termination-clone --json-out /root/OpenMythos/metrix/e2/audit/termination_check.formal.json > /root/OpenMythos/metrix/e2/audit/termination_check.formal.txt 2>&1`,exit 0,stdout 共 1802 行。每一项比对都打印一行 `ok`,不一致则打印 `MISMATCH`。

stdout 末尾原文:
```
== Summary
compared: 1619
mismatches: 0
missing: 0
present items: 62
not_produced: 11
not_run: 21
clone_head: dca82e1f7bea81ec34046809cb522aa9d06e0e37
RESULT: PASS_EARLY_STOP
```

stdout 中的关键行(原文):
```
  N: acq1=11/48 acq2=61/240 unread=19/80 acc_cb=71/240 PN holds=True
  RAG: acq1=233/240 acq2=77/80 unread=49/160
    a0=11/48 checks=[(12, '7/24'), (24, '13/40'), (36, '25/48'), ... (63, '61/80'), (66, '197/240')] s*=66 a(s*)=197/240 -> REACHED
    a0=11/48 checks=[(12, '13/48'), (24, '1/3'), (36, '39/80'), (48, '47/80'), ... (66, '47/60'), (69, '209/240')] s*=69 a(s*)=209/240 -> OVERSHOOT
  Z-101: (i) holds=True (ii) unequal=[0, 0, 0] -> ST24 not triggered = True
  ST23 triggered=True; final status NOT_REACHED; NOT_RUN entries 21
  results/gpu_clock.json: 1 segment(s), total 1466.683935880661 s = 0.4074122044112947 h; open=None
  estimate E = 7.8624327543192924 h (bound 9.625 h)
```

## 核对内容
全部与记录一致。
- **克隆状态与冻结字节**:冻结提交下协议与四个 JSON 的 blob sha256 等于 PROTOCOL_FROZEN 中的值,工作区字节与 blob 相同;v1b、v1 协议的 blob sha256 也一致。
- **报告清单是否齐全**:`ARM_SPACE.json: reported_values` 的 12 项文件与字段逐项检查,存在 62 项,缺 0 项。
- **step1**:各数据文件的规范化哈希等于 DATA_MANIFEST 的参考值;各输入文件的哈希等于 v1b manifest。批 1、批 2 的 sha256 按规范化 JSON 重算一致;两批不相交,每个 cell 各 15 条,并按协议第 2.3 节的规则重建一致。L1–L8 都在上限之内;D1 DEV 每个领域 100 个窗口。设备与主机名一致。
- **GPU 试跑**:第一台机器上的那次为 BLOCKED/ST20。本机的 redo_01 为 PASS:E1、E2、Z 都成立,耗时不超过 0.5 小时,显存不超过总显存的 4/5。
- **预检**:按协议第 13 节公式重算 E = 7.862 小时,不超过 9.625 小时;计数常数与显存界限一致。
- **N**:640 题与 240 题 CB 的 `correct` 由 4 个候选分数重算;各 fact 的 Score 与 Acq1、Acq2、learned 及其分层值、unread 及其分层值、AllCorrect、FPR、Acc_CB、Acc_D2、Acc_c、D1 各领域水平都与记录一致。PN 成立,ST2 未触发。
- **RAG**:逐 fact 的 Score 与 Acq1、Acq2、unread 由逐题分数重算一致;检索记录内部自洽。
- **F-stage1-101 与 F-stage1-202**:
  - 每次检查的 Acq1、Acq2 由 240 个 Score 重算。
  - 检查步按协议第 6.2 节重算;q0、s*、OVERSHOOT 与 REACHED 按第 6.3 节判定(t = 0.80,τ = 1/20)。
  - 每一步的 8 行数据由 `rng_rule(seed,'e2:stage1:order:<k>')` 重算,与 log 逐步一致;学习率 warmup 一致。
  - 代价、checkpoint、end 字段一致。
  - 完整 DEV 评测的全部汇总值由逐单位值重算一致,包括 D1 各领域与 all/diff/same 的 dNLL 和 PPL%、D2、D2c。
- **Z-101**:lr = 0,检查步为 12、24、30。三次检查的 Score 与 F-stage1-101 终点检查逐个相等;480 题 × 3 次没有不相等的;(i) 成立;数据流一致。
- **相等性核对**:E2 与 E3 都成立。
- **ST23 与最终状态**:ST23 触发,最终状态 NOT_REACHED;statuses、可比较性(全部为 false)、四个比较都是 NOT_REACHED 且没有结论词、匹配为 NOT_REACHED、两句固定句逐字一致、TEST 清单为空。实验记录的 Status、停止码、not_run、代价都与上述一致。
- **DEV 报告量**:干扰(种子 101 与 202)和阶段 1 终点相对 N 的 D1-all、D1-diff、D1-same、D2、D2c 的点估计与 95% 区间,都用 BOOTSTRAP_SEED 与记录中的 purpose 重抽 10,000 次重算,差都在 1e-12 以内。
- **GPU 时间与设备**:累计 GPU 时间 1466.68 秒,不超过 11 小时(ST7);device_ledger 为 "NVIDIA A100 80GB PCIe",与各记录一致。
- **TEST 不存在**:克隆中没有 st10、test_evaluation、test_details 及两个 audit 的 st10 文件;克隆全部提交历史中 `metrix/e2/` 下也没有任何 TEST 产物路径。

**脚本能检出错误(额外测试,输出未入库)**:在会话临时目录中复制克隆,植入 4 处错误:改一个检查值、改一个 outcome、把一个 bootstrap 下界加 1e-9、删掉一条 not_run。脚本全部检出,结论为 FAIL。

## NOT_PRODUCED(11 条)
原因都是:运行在第 4 步因 ST23 停止,段 3–7 与 TEST 都没有执行。
1. 段 3(F-seq)
2. 段 4(F-rep4)
3. 段 5(F-rep1,含各批 1 fact 被取到的次数)
4. 段 6(F-cons)
5. 段 7(A-stage1、A-seq)
6. 各做法终点的 DEV 量:记录中为 NOT_REACHED 或空
7. 三个种子的平均值都是 null,因为 F-stage1-303 没有运行
8. rv[7] st10_record(含 TEST 计数与 V1-I35)
9. D1 TEST 的保留数、排除数与被排除行的位置
10. rv[8] test_evaluation_result 与 test_details
11. 第 10–12 步的实验记录

## NOT_RUN(21 条)
都由做法 F、阶段 1、种子 202 在 t = 0.80 时 OVERSHOOT 触发(s* = 69,a = 209/240 > 204/240,ST23)。
- F-stage1-303、Z-202、Z-303
- F-seq、F-rep4、F-rep1、F-cons:种子 101、202、303
- A-stage1 与 A-seq:种子 101、202、303

这 21 条与 `selection_freeze_record.json: not_run` 以及实验记录的 `Actual.not_run` 逐条一致。

## 发现的问题(按防范对象分级;没有 BLOCKER)
1. **MINOR(登记)**:`reported_values[0]` 写的路径是 `gpu_trial/trial_record.json`,那是第一台机器 24561603b642 上的记录,结果为 BLOCKED/ST20。本机真正使用的是 `gpu_trial/redo_01/trial_record.json`(PASS,经 approvals/05 批准;step1 指向它,sha256 一致)。两份都存在,不涉及 TEST。
2. **MINOR(信息)**:各项的种子平均为 null,因为 303 种子没有运行。这符合协议第 10.2 节;已列入 NOT_PRODUCED 第 7 条。
3. **核对范围的限制(不是不一致)**:RAG 每问的 4 个库序号无法从文本重新排出,因为 `train_F.jsonl` 与 `dev_qa.jsonl` 只在 `<work>` 中,本次不得访问。我只核对了检索记录的自洽性,以及 learned 问句中本 fact 的训练句排第 1 的比例为 480/480。这一项假定 train_F 的第 i 行就是第 i 条 learned fact。候选分数、D1 窗口 NLL 与 D2 字母分数是模型输出,不加载权重就无法重算,只作为逐单位输入使用。
4. **信息**:approvals/03 的代码条件之一是 `early_stop.stop == null`,而入库记录中的值为 "ST23",所以 TEST 生成的闸门不成立,与「TEST 没有生成」一致。

## 写出的文件(只有这四个,都是未跟踪的新文件,没有做任何 git 操作)
- /root/OpenMythos/metrix/e2/audit/termination_check.formal.py
- /root/OpenMythos/metrix/e2/audit/termination_check.formal.txt
- /root/OpenMythos/metrix/e2/audit/termination_check.formal.md
- /root/OpenMythos/metrix/e2/audit/termination_check.formal.json

`git check-ignore -v` 对这四个路径没有输出(exit 1),也就是都不会被忽略。另有我新建的克隆 /root/da-termination-clone,以及会话临时目录中的变异测试副本。

运行后 `git status --short` 的原始输出(/root/OpenMythos):
```
?? metrix/e2/audit/termination_check.formal.json
?? metrix/e2/audit/termination_check.formal.md
?? metrix/e2/audit/termination_check.formal.py
?? metrix/e2/audit/termination_check.formal.txt
```

结论：PASS（终止前核对结果为 PASS_EARLY_STOP）
