# code-reviewer round 1, staged tree c4d8c691ec7c169354f25f673e29fa2de1d716b2 (stage C, second work commit)
# raw transcript: code-reviewer_round1_transcript.jsonl; invocation text: code-reviewer_round1_prompt.txt
---
code-reviewer 第 1 轮报告：暂存树 c4d8c691ec7c169354f25f673e29fa2de1d716b2（阶段 C 第二个工作提交）

我没有运行任何东西，只读了文件（Read/Grep/Glob）。凡是没有引用已入库原始输出的判断都标了『未验证』。定义文件 .claude/agents/code-reviewer.md 的 tools 行与已加载定义一致（Read, Grep, Glob）。

核对后未发现问题的项目：
- 第 10 节第 1–9 步的顺序与各步的记录。
- ST3 之后不再启动任何训练（含 F 的 202、303）。
- ST14、ST19、ST2、ST1、ST11 的位置。
- Gate D、Gate 0、iso、Gate M、TEST 匹配与最终状态都调用阶段 B 的函数，没有重新实现判定。
- formal 不能用缩减参数。
- 冒烟记录只写入冒烟仓库，Gate 状态为 NOT_TESTED。
- 没有跨学习水平的方法间损伤比较。
- TEST 标记到结果之间不 fetch（IB-24，按代码阅读）。
- IB-47 的核对。
- gpu_rental 与 plan_change 的批准判定。
- test_look_ahead 的两个比值从冻结协议行读取，冒烟专用常数只在冒烟中使用。

问题清单：

BLOCKER | metrix/e1-v1/src/metrix_e1v1/pipeline.py:1194-1196（另见 406-410、893） | 第 11 步（test-evaluate）不对数据目录做 ST12 核对。非 TEST 生成文件（facts.jsonl、candidates.json 等）没有与参考哈希比对就用于 TEST 评测。第 2–9 步在 step_start 中调用 D.verify，第 10 步在 test_data.py:81 调用 D.verify；底本 Pilot 的 test-evaluate 经 TD.check_preconditions(p.root, p.inputs, p.data_dir) 核对（metrix/e1-pilot/src/metrix_e1/pilot.py:1184），V1 删去了这一步。Task Order 第 6 节测试 15 要求"篡改任一冻结文件或数据文件的一个字节，运行立即停止"，而这里 test-evaluate 不会停止，只会在实验记录的 safe(check_data_dir) 中事后写成 not_available。[类别：协议一致性（13 ST12）、数据、TEST 主结论；属于第 9 节须修类别]『未验证』 | `r.load_data()`（只调用 `D.check_inputs`，只核对输入文件）；`data = dict(r.rows, **{n: FZ.read_jsonl(tdir / n) for n in D.TEST_FILES})` | 在 refuse_if_test_evaluated 之后、begin_test_evaluation 之前调用 D.verify(r.fz, r.inputs, r.data_dir)；补测试：篡改一个数据文件后，test-evaluate 在写标记之前停止。

MAJOR | pipeline.py:1201、1153-1165 | 写 TEST 标记之前不核对要重载的 checkpoint 文件是否存在、是否完好。底本 Pilot 在写标记前逐个核对 checkpoint 文件与 run record（pilot.py:1198-1205）。V1 要到标记之后的 model_of→reload→require_test_session 才发现文件缺失或 state_sha256 不符，这时 TEST 已算评测过（BLOCKED），唯一一次 TEST 作废。严格按防范对象，这不属于"评两次"或"ST10 不成立时评测"，Review Gate 可以判为范围外的 MINOR；我不确定，所以列为 MAJOR。[类别：TEST 隔离、可复现性；若判为防范对象范围外则不属须修类别]『未验证』 | `runs = {s.name: R.committed_json(...)[0] ...}` 只读记录；`model, _ = r.reload(spec, ck[0])` 在标记之后 | 在 begin_test_evaluation 之前，对 models 中每个 checkpoint 核对文件存在且 bytes 与 run record 一致（或保存时记下文件 sha256 并核对）。

MAJOR | pipeline.py:1259-1267；interpretations.py:223-229 | test-evaluate 把标记之前的协议停止（ST7 的事前判断、ST8、ST9、ST10）当作"拒绝"处理，不写第 10–12 步实验记录。ST9（整批作废）和 ST10（BLOCKED）因此在仓库中没有任何实验记录，只留在日志里。底本 Pilot 区分两类：没有停止码的拒绝不写记录，有停止码的协议停止写记录（pilot.py:1282-1305）。V1-I32 的"a refusal before that leaves nothing"没有区分这两类。[类别：协议一致性（第 14 节两份实验记录、9.6 状态）；属于须修类别，或由 Review Gate 就 V1-I32 裁决]『未验证』 | `if not began: if isinstance(e, ProtocolStop): r.log(...); return False, e.status` | 对 e.stop 不为 None 的 ProtocolStop 写入并提交第 10–12 步实验记录（状态取该停止的状态），只有无停止码的拒绝不写；同步修改 V1-I32 的文字。

MAJOR | pipeline.py:1065-1137、1153-1165、1176-1246、986-997、973-983 | 正式第 11 步的计算与命令路径没有任何测试，也没有冒烟覆盖。未覆盖的有：
- points_from_freeze；
- test_result_content 在 COMPARABLE 点上的分支（括号名 "%s-seed%d@%d"、test_acc/units、test_match、gate_m TEST、F@d0 兼为括号端点）；
- model_of；
- test_look_ahead（从协议行解析比值的正则）；
- refuse_if_test_evaluated；
- run_test_evaluate 在标记之后的分支；
- formal_approvals；
- start_checks。

在 tests/ 中 grep 这些名字没有匹配。冒烟的合成 TEST 阶段全部是 NOT_REACHED（reports/impl/c/t6_smoke.txt:102，"0 TEST checkpoints"）；设计运行直接用 ISO.iso_points，没有经过冻结记录的 JSON 往返。这些代码如果在 A100 上写标记之后出错，TEST 就作废。[类别：TEST 隔离、iso 匹配；属于须修类别]（覆盖情况已验证：t6_smoke.txt:102 与 grep；代码行为本身未验证） | 见上述函数 | 补单元测试：
- 用设计序列生成冻结记录，经 json.dumps/loads 后调用 points_from_freeze + test_result_content（含 MATCHED、MATCH_FAILED、F@d0 兼为括号端点）；
- test_look_ahead 与手算值对照；
- 在临时仓库中测 formal_approvals（gpu_rental 未推送、plan_change 已推送）与 start_checks。

MAJOR | pipeline.py:1324-1325、1346-1347；reports/impl/c/smoke/smoke_report.json:178、196 | 冒烟第 10–11 步"拒绝"的判据只看退出码非 0 且末行为 RESULT: FAIL，不看拒绝原因。入库的冒烟输出中，TEST 生成器与 test-evaluate 命令被拒的原因都是 "uncommitted changes in the code"（TG.code_commit），根本没有走到授权与闸门。只有进程内的 TG.authorize 一项是因 PENDING 被拒（smoke_report.json:156）。所以 Task Order 第 7 节"只测 TEST 生成器与闸门的拒绝行为"对这两个命令实际没有检验；任何崩溃（例如 ImportError）也会被判为 refused。test_14 同样只断言 refused。[类别：TEST 隔离（证据）；属于须修类别] 已验证 | `"refused": p.returncode != 0 and p.stdout.rstrip().endswith("RESULT: FAIL") and not gen_out.exists()`；smoke_report.json:196 `ImplementationFail: IMPLEMENTATION_FAIL: uncommitted changes in the code` | 在判据中断言拒绝原因（如 "TEST path refused" 或 ApprovalRefused）；在代码已提交的树上重跑冒烟取证，或在报告中写明本次的拒绝原因是代码未提交。

MINOR | pipeline.py:1319-1325 | 冒烟在真实仓库上运行真实的 TEST 生成器（test_data.main 以 FZ.load() 的仓库为根），能否拒绝取决于真实仓库当时的状态。如果在正式第 9 步之后、test_generation 批准已推送而 test-generate 尚未运行时在 A100 上跑 smoke，生成器会把真实 TEST 写到 <work>/step10_refused_out，并在真实仓库提交 ST10 记录。这是防范对象范围外的边缘情况。[TEST 隔离；范围外，不属须修类别，登记]『未验证』 | `subprocess.run(test_generate_command(r, gen_out), cwd=str(r.root), ...)` | smoke 开始时，若真实仓库已有正式的 step1 记录或选择冻结记录就拒绝运行；或在 RUNBOOK 中写明冒烟只在正式运行之前进行。

MINOR | pipeline.py:533-536、397-400 | 预检的 t_load 计时包括第一次 base_model() 中 check_model_dir(weights=True) 对全部 safetensors 求 sha256 的时间以及 first_load 的设备检查，不是"加载一次 base 模型的秒数"。ST11 公式中乘 26，使 E 偏大（偏保守）。[ST11 计时口径；影响小，不属须修类别]『未验证』 | `t0 = time.perf_counter(); model = r.base_model()`，其中 `self.model_files = MD.check_model_dir(..., weights=True)` | 计时前先做 check_model_dir 与 first_load，只计 T.load_model。

MINOR | pipeline.py:239/518、242/264/934、712 | 死代码：Run.records、Run.written 只写不读；r.st3 只赋值，不写入任何记录（只有测试读取）。[不属须修类别] | `r.records[name] = path`；`self.written.append(path)`；`r.st3 = ...` | 删去，或写入记录。

MINOR | metrix/e1-v1/src/metrix_e1v1/synthetic.py:39 | 未使用的 import。[不属须修类别] | `from . import stats as S` | 删去。

MINOR | metrix/e1-v1/run_v1.py:68-69、80、84 | TM.main 总会 sys.exit，其后的 `return` 不可达；test-generate 时子进程与 run_v1 各打印一行 RESULT，输出中有两行 RESULT。[不属须修类别] | `TM.main([...]); return`；`ok = P.run_test_generate(r) == 0` | 删去 return；test-generate 只保留一行 RESULT。

MINOR | pipeline.py:476-480 | Run.reload 的 docstring 写着会核对 state_sha256 与保存值一致、否则 IMPLEMENTATION_FAIL，代码并不做这项核对（由调用方自行比较，P+ 与 model_of 不比较）。文档与代码不一致。[不属须修类别] | `model, sha = T.reload_checkpoint(...); return model.to(self.device), sha` | 改 docstring，或在方法内加一个可选的核对。

MINOR | pipeline.py:1291-1298 | SMOKE_GIT 的 -c 选项与随后的 git config 重复设置同一身份。[不属须修类别] | `["git", "-C", str(cwd), *SMOKE_GIT, *args]` 与 `git("config", k, v)` | 保留其一。

MINOR | pipeline.py:1370 | 设计运行的 checkpoint 目录 <work>/synthetic_checkpoints 没有 LABEL.txt（其它目录都经 label_dir 标注），与 Task Order 第 7 节"冒烟输出每个文件标注"不完全一致。[不属须修类别] | `synthetic.designed_run(r.contract, r.work / "synthetic_checkpoints", r.mode)` | 对该目录调用 r.label_dir。

MINOR | pipeline.py:588、619；interpretations.py:182-183 | 冒烟中 ST11、ST2 未触发时，记录写 "within bound" / "not triggered"，读起来像是判定；V1-I26 说冒烟中的 ST11 "recorded as 'would stop' …, not judged"。表述与代码不一致。[不属须修类别] | `pre["st11"] = "within bound" if ok else "smoke: would stop"` | 冒烟中改写为 "smoke value, not judged"，或修改 V1-I26 的文字。

MINOR | interpretations.py:225-229；pipeline.py:1262、1269 | V1-I32 的文字与代码有两处不一致：
- 文字说 "only once this process committed the TEST marker"，代码以标记文件出现在工作区来判定；标记写出但提交失败时也会写记录。
- 文字说 "BLOCKED after a stop"，代码用停止本身的状态（`getattr(e, "status", None) or "BLOCKED"`，例如 ST6 是 IMPLEMENTATION_FAIL）。

[不属须修类别] | `began = not marker_before and (r.root / TG.MARKER_REL).exists()` | 统一文字与代码。

MINOR | interpretations.py:211-216；pipeline.py:104-105 | V1-I30 说 "no D2 answer letter is committed"，但 TEST 的 D2 行入库了 prediction 与 correct，答对的题由此可以得出答案字母。表述不准确；是否允许由 Review Gate 决定。[不属须修类别] | `"test": ("item", "scores", "correct", "prediction", "top2_gap")` | 修改 V1-I30 的表述。

MINOR | pipeline.py:686 | MARGIN_RECORD 中的 σ_N 取自内存中的 r.noise，而不是从已提交的 results/gate_d_record.json 读取；协议 7.6 写的是"σ_N(M) 取自 Gate D 记录"。数值相同，只是写法与协议字面不同。[不属须修类别] | `GD.margin_content(r.noise, gd_sha, gd_commit, r.contract)` | 从 committed_json 返回的记录取 noise。

MINOR | pipeline.py:1226、1273 | 写标记之后，如果某个模型评测失败，已经写出的 results/test_details/*.json 不在 r.uncommitted 中，final_record 不会提交它们；停止时第 14 节要求的逐单位值不入库。[不属须修类别] | `details.append(write_test_detail(r, name, ev))`（不加入 r.uncommitted） | 停止分支一并提交已写出的 details。

MINOR | metrix/e1-v1/src/metrix_e1v1/models.py:93-94；reports/impl/c/smoke/smoke_report.json:458-489 | 冒烟小模型只用 setattr 覆盖层数等字段，配置中 layer_types 仍有 28 项、max_window_layers 仍是 28，记录下来的"完整配置"自相矛盾（运行正常）。[不属须修类别] 已验证 | `for k, v in SMOKE_MODEL_OVERRIDES.items(): setattr(cfg, k, v)` | 用 AutoConfig.from_pretrained(..., **overrides) 构造，或一并覆盖这两个字段。

MINOR | metrix/e1-v1/tests/test_run_v1.py:150-186 | test_14 没有断言真实冒烟输出中的 Gate 状态全部为 NOT_TESTED（gate_d_status、gate0_status、final_status），只断言了标签。[不属须修类别] | 只有 `["label"] == M.SMOKE_LABEL` | 增加这三个状态的断言。

MINOR | pipeline.py:973-983 | formal 不拒绝曾用于冒烟的 --work。若 checkpoints/ 中已有同名 .pt，save_checkpoint 会在第 4 步拒绝覆盖而停止，此时预检的 GPU 时间已经用掉。范围外，登记。[不属须修类别]『未验证』 | start_checks 只看已提交的 step1 记录 | 要求 formal 的 --work 为空，或其中没有 smoke_repo/LABEL.txt。

MINOR | pipeline.py:1027-1028 | 崩溃时第 1–9 步实验记录的状态为 NOT_TESTED，而 test-evaluate 崩溃时为 BLOCKED。这是沿用 Pilot（pilot.py:1036 注明待 Review Gate 裁决），登记。[不属须修类别] | `crash, stop, nxt = e, {...}, "report to the Owner"`，status 保持 "NOT_TESTED" | 交 Review Gate 统一。

MINOR | models.py:48 | check_model_dir 只核对 config.json 与 *.safetensors 的下载 revision，不含 model.safetensors.index.json、generation_config.json。沿用 Pilot，登记。[不属须修类别] | `names = ["config.json"] + (sorted(p.name for p in d.glob("*.safetensors")) if weights else [])` | 把全部 *.json 纳入核对。

结论：BLOCK
