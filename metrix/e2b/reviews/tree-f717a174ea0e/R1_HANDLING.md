# 工作提交 1 第 1 轮审查意见的处理(暂存树 8e2790a14e1d → f717a174ea0e)

Executor 写。第 1 轮的原始输出:`../tree-8e2790a14e1d/code-reviewer_r1.md`(结论 PASS:0 BLOCKER、1 MAJOR、12 MINOR)、`../tree-8e2790a14e1d/data-auditor_r1.md`(结论 BLOCK:只有一处,预检的 4 次检查没有记录逐 fact Score)。data-auditor 的 PASS / BLOCK 只作参考(`metrix/CLAUDE.md` 第 10 节),它的 BLOCK 照规则修复后重新送审(第 5 节第 3 条)。

编号:code-reviewer 的问题清单按原文顺序记为 CR-1(唯一的 MAJOR)至 CR-13;原文第一部分中「见下方 MINOR 第 8 条」「MINOR 第 4、5 条」的交叉引用与清单的顺序对不上,这里按清单本身的顺序编号,并写出每条的位置。全部改动:`review_input_r1_to_r2.diff`(`git diff 8e2790a14e1d0731113012a8697418c4ab0f2334 f717a174ea0e497db42c1cc14c47c06cbf73c7cf -- <代码与生成脚本>`)。

## 已修

| 来源 | 内容 | 修改 |
|---|---|---|
| data-auditor BLOCK(D1、D2、D4 同出一源) | 预检(段 1 第 2 步)F、A 各一次粗检与一次逐步检查只记录值,没有逐 fact Score(协议第 12 节、第 14 节:每次检查记录所打的批、值与 Score) | `pipeline.preflight_probe.probe` 返回所打各批的值与每个被打分 fact 的 Score(与 `Run.acquisition_check` 相同的写法);`pipeline.step2` 写入 `preflight_record.json: preflight.runs.<F/A>.checks` 时保留 `scores`,并且只写出存在的键(逐步检查不再写 `"acq2": None`,data-auditor 的观察) |
| CR-1(MAJOR) | 证据记下的树(pytest 6041a9ed;冒烟、gpu-trial 冒烟、演练 740a11c3)与被审查的树 8e2790a1 不同,仓库中没有它们在代码上相同的原始输出 | 第 1 轮:`../tree-8e2790a14e1d/step0_tools.txt` 末尾已补 `git diff --stat <证据树> 8e2790a1 -- <代码路径>`(两次都为空,exit 0)与 `--name-status`(只差暂存的证据文件);这段是在 code-reviewer 开始之后补的,它没有读到。data-auditor 第 1 轮 D5 独立确认三棵树的代码对象相同。第 2 轮:全部证据在修复之后对暂存的代码重新运行,`step0_tools.txt` 同样记下证据树与被审查的树在代码上的比较 |
| CR-6(MINOR) | `train.CheckSchedule.__init__` 的 `self.a0` 赋值之后没有读取者 | 删除这一行 |
| CR-11(MINOR,部分) | `preflight_probe` 中窗口名 "fine check" 硬编码,与 `PREFLIGHT_WINDOW` 重复 | 改为 `PREFLIGHT_WINDOW[T.FINE]`;两个名字("per-step check" 是试跑的部分名,"fine check" 是预检的显存窗口名)保留不改:它们是记录中的字段名,`compute.preflight_memory_check`、RUNBOOK 与 E2 的记录格式都用它们 |
| CR-13(MINOR)与 data-auditor 的命名观察 | 改名之后留下的旧名文字 | 记录与提示中的实验名:`Experiment ID` 改为 `METRIX-E2B-<part>-<时间>`;实验记录的 Hypothesis、Stop Conditions、Non-claims、Statistical plan 的说明写 E2B protocol;冒烟仓库的 `LABEL.txt` 写 METRIX E2B;试跑与 formal 的拒绝信息写 E2B 12 segment T;沿用的停止码的出处写 E2B protocol 11.2;`synthetic.DESIGNED_NOTE` 写 interpretation E2B-I1(as E2-I1)、`SYNTHETIC_NOTE` 写 the E2B message;包的说明(`__init__.py`)改为 E2B 的协议、任务与来源;`tests/test_testgate.py` 的说明改为 E2B-I1..I6 PENDING(pending() 非空);`tests/conftest.py` 的说明写 E2B。没有改的:原样复制或没有改动的函数中引用 METRIX-E2 条文的说明文字(原消息 C 第 2 项要求改动之外的函数与 E2 逐字相同;这些模块沿用的就是 E2 的条文,`__init__.py` 的新说明写明了这一点) |
| data-auditor 观察(test_6 的措辞) | test_6 输出「otherwise unrecorded in [0.80, 0.8708]」的上界不是记录能推出的 | 改为「otherwise unrecorded (>= 0.80; the record bounds it no further)」;重放的数字不变 |

`reports/impl/make_submission_note.py` 的改动理由一并更新(pipeline、stops、synthetic、`__init__`、conftest、test_testgate 各条),`SUBMISSION_NOTE.md` 由它重新生成。

## 登记,不修

| 来源 | 内容 | 不修的理由 |
|---|---|---|
| CR-2 | `evaluate.acquisition_check` 静默丢掉组中不属于 learned 的 fact id(只在全部丢掉或重复时报错) | 组由 `pipeline.check_groups` 从 `r.eval_batches`(两批中被评测的 learned fact)取出,按构造全部是 learned;data-auditor 第 1 轮 D4 在三个仓库的全部检查上核对 Score 条数与所打的批一致(冒烟每批 2 条;正式 120 条)。改成正式模式下的严格断言需要再跑一遍全部证据;登记 |
| CR-3 | `Run.zero_step` 的 stop 字段集比 `Run.stage` 少 | 下游没有按这些键读取 stop(`grep` 只读运行条目的 `end_check`,`zero_step` 写了它);场景测试 07(F-cons 阶段 3 起点 ≥ 4/5,训练 0 步)通过;登记 |
| CR-4 | 预检的逐步检查紧接同一步的粗检,中间没有训练步;正式运行中逐步检查都紧跟一个训练步,t_fine 可能有偏差 | 协议第 12 节第 2 步规定的就是第 20 步之后一次粗检与一次逐步检查;段 T 的试跑在第 7–11 步做 35 次紧跟训练步的逐步检查,每次的秒数在 `gpu_trial/trial_record.json: parts` 中,可与预检的 t_fine 对照(最终报告第 10 节列为上机后的核对);登记 |
| CR-5 | ST7 的前瞻用 (S_max + 1) × t_fine 估计一个阶段内全部检查,只有 t_coarse ≤ 6 × t_fine 时才是上界 | 这是 E2B-I2 的文字(PENDING,Review Gate 裁决);按协议第 13 节的常数 16.43 ≤ 6 × 8.08 = 48.47 成立(推算),正式值由预检实测;裁决 E2B-I2 时一并确定是否加断言;登记 |
| CR-7 | `interpretations.applies()` 没有调用者 | 沿用 METRIX-E2 的函数(E2 中同样没有调用者),只改了它读的表名;登记 |
| CR-8 | 试跑中 `CHECK_PART` 的 OTHER 一项不可达 | 与协议第 11.4 节「另一批的打分在试跑与预检中都不执行」一致(审查意见同此);登记 |
| CR-9 | `Compute.constants`(规划用的秒数)在 src 中没有读取者 | 它由 `contract_e2` 从冻结的 ARM_SPACE.json 读出并核对;正式数值以预检实测为准;登记 |
| CR-10 | Acq1/Acq2 → acq1/acq2 的映射写了两处 | 可读性;登记 |
| CR-12 | 「a_0 ≥ 4/5」在 `train_stage` 与 `CheckSchedule.__init__` 各校验一次 | 两道防线,行为相同;登记 |
| data-auditor 观察 | COARSE_JUMP 种子的 DEV 值出现在只报告的 DEV 量中 | 与「COARSE_JUMP 照常保存 checkpoint 并做完整 DEV 评测,不参与比较」(第 6.3 节,读法 b)相符;不改 |
| data-auditor 观察 | 冒烟在暂存的代码上运行(`code_dirty: true`) | 证据须在提交之前取;代码相同由 `step0_tools.txt` 与 data-auditor D5 确认;不改 |
| data-auditor 观察 | NOT_PRODUCED 的计数:Executor 4 项、data-auditor 8 项 | 计数粒度不同,内容相同(与 METRIX-E2 的 IM-DA1-o3 同类);不改 |
| Executor(第 2 轮证据中发现) | 冒烟中合成 TEST 阶段那次提交的说明仍写「the E2 message part C5」(`synthetic.py` 中 `run.commit(...)` 的说明文字;冒烟仓库的 `git log` 可见) | 只出现在冒烟仓库的提交说明中(正式运行没有合成 TEST 阶段);修复后须再跑一遍全部证据;登记 |

## 第 2 轮的证据

修复之后对暂存的代码重新运行(都在 `metrix/e2b/reports/impl/` 下,文件名不变):`wc1_pytest.txt`(pyflakes 与 70 个测试)、`func_identity_stdout.txt`、`SUBMISSION_NOTE.md`、`wc1_smoke.txt` 与 `wc1_smoke/`、`wc1_gpu_trial_smoke.txt`、`drills/make_drill_inputs.txt` 与两个 bundle。第 1 轮的这些文件(两份第 1 轮审查读到的版本)原样保存在 `../tree-8e2790a14e1d/r1_evidence/`(`SHA256SUMS.txt`)。
