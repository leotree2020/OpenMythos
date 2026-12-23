# code-reviewer round 1, E1-V1 implementation stage B first work commit, staged tree 6e4ff30388060905943e23aec83fdcf0c6bceb16
# extracted unchanged from code-reviewer_round1_transcript.jsonl by metrix/e1-pilot/reports/round6/review_extract.py
---
code-reviewer 第 1 轮：暂存树 6e4ff30388060905943e23aec83fdcf0c6bceb16（相对 75361f67）

我按仓库中的 .claude/agents/code-reviewer.md 执行（只读，工具为 Read、Grep、Glob）。我没有运行任何代码。凡是引用已提交原始输出的判断，都写明了文件与行号；其余判断按定义需要标注的，已标『未验证』。

结论先说：没有 BLOCKER，结论为 PASS。有 4 条 MAJOR 属于第 9 节规定须处理的类别：第 1、2 条需要改代码；第 3、4 条只需登记或请 Review Gate 确认。

严重度 | 文件:行号 | 问题 | 证据 | 建议

MAJOR | metrix/e1-v1/src/metrix_e1v1/train.py:338 | 完整 checkpoint 逐键执行 `.to("cpu").clone()`，破坏了绑定词嵌入（model.embed_tokens.weight 与 lm_head.weight）的共享存储。torch.save 因此会把 151936×2048 的 FP32 嵌入写两次（多出约 1,244,659,712 字节）。每个完整 checkpoint 约 8.13 GB，而协议第 12 节和 ST18 的依据是 6.88 GB。按最坏情形约 75 个计算，约 609 GB，超过要求租用的 ≥ 600 GB 磁盘，运行中途可能触发 ST18（BLOCKED）。Pilot 直接保存 state_dict，没有这个问题 | 代码：`sd = {n: t.detach().to("cpu").clone() for n, t in model.state_dict().items()}`。Pilot：metrix/e1-pilot/src/metrix_e1/pilot.py:466 `"state_dict": model.state_dict()`。Pilot 实测：metrix/e1-pilot/results/training_runs/F-F3-seed101.json:13 `"file_bytes": 6882428795`（已验证）。8.13 GB 是按 Qwen3-1.7B 的词表与 hidden size 推算，且假定 transformers 5.22.2 的 state_dict 同时含两个绑定键『未验证』。tests/conftest.py:63 设了 `tie_word_embeddings=True`，但没有测试检查文件大小 | 保存时保留张量别名（同一 storage 只拷贝一次，或像 Pilot 那样直接保存 state_dict）。加测试：绑定嵌入的模型，其 checkpoint 中嵌入只存一份，文件字节数约等于唯一参数字节数。类别：协议一致性（第 12 节与 ST18 的前提）、可复现性（运行可能中途 BLOCKED）。须修

MAJOR | metrix/e1-v1/src/metrix_e1v1/train.py:289-300, 523-541 | 第 6.7 节「当场决定是否保存」在生产代码中没有接线。save_reasons 只被测试调用；train_run 只调用 on_dose_point，没有任何非测试函数把「DEV 评测 → Acq → save_reasons → save_checkpoint」串起来。测试 2 的「保存」情形在每个剂量点都无条件保存，不经过 6.7 规则。因此按 6.7 当场保存的生产路径没有任何测试覆盖 | `save_reasons` 的调用方只有 tests/test_train.py:224-228。tests/test_train.py:128-130 `rec["checkpoint"] = T.save_checkpoint(...)` 无条件保存 | 提供生产用的剂量点处理函数（评测 → 学习量 → 6.7 判定 → 保存 → 记录），并加测试：用人造学习量驱动时，实际写出的 checkpoint 集合等于「6.7 规则 + 总是保存」的集合。不确定之处：若 Review Gate 认为接线属于阶段 C 的 run_v1.py，可降为 MINOR 登记。类别：协议一致性（6.7）

MAJOR | metrix/e1-v1/src/metrix_e1v1/iso.py:164-166 | 有一条协议解释没有登记：TEST checkpoint 清单只收「方法在 t 上为 COMPARABLE」的括号两端；方法在 t 为 NOT_REACHED 时，其中已夹逼种子的 checkpoint 不进 TEST 清单。第 6.4 节第 4 条与第 6.5 节「对每个可比较的 (X, t)」支持这一读法，但第 6.8 节只写「TEST 要评测的全部 checkpoint 清单(去重)」，第 9.3 节还列有「每个方法…每个种子」的损伤。TEST 只评一次，这个选择事后无法补救 | `if x["status"] == COMPARABLE: for side in ("lo", "hi"): want[...] = ...`；tests/test_iso.py:127 `# A not comparable` | 登记为 V1-I17（PENDING）交 Review Gate，代码可不改。类别：iso 匹配 / TEST（须登记）

MAJOR | metrix/e1-v1/tests/conftest.py:42-47；metrix/e1-v1/tests/test_data_hashes.py:112-113 | 裁决第 4 项规定「测试代码此后不得打开任何 TEST 来源文件的内容（整文件 sha256 与文件尾行数除外）」。但会话级 fixture `generated` 调用 D.generate，逐行读取 eval_sets.jsonl（其中含 D1 TEST 行），按行首字节匹配并对 test 行计数；test_data_hashes 还断言了这些计数。协议第 0 节允许这种行首匹配加计数，但裁决的例外只列了 sha256 和文件尾行数；test_st12.py:9-10 本身也把 eval_sets.jsonl 称为 TEST 来源。不确定之处：第 4 项是否只针对篡改用例 | `files, info = D.generate(fz, inputs_dir)`；`counts = generated["info"]["eval_sets_rows_by_domain_split"]`；reports/impl/b/t2_generate_cases.txt:22 `"books/test": 200, …`（已验证） | 不必改代码（生成 D1 DEV 必须读这个文件）。在报告中请 Review Gate 确认：eval_sets.jsonl 的行首字节匹配与计数（协议第 0 节）属于第 4 项的例外。类别：TEST 隔离

MINOR | metrix/e1-v1/src/metrix_e1v1/stats.py:212-219；contract.py:323, 357 | D2 重抽用 `k=len(delta)`，没有使用冻结的 k=800；contract 读出的 `Statistics.d2_items` 无人使用。正式模式下题数若不是 800，不会报错 | `n = len(delta)`；`r.choices(delta, k=n)` | 正式模式断言 `len(delta) == st.d2_items`。不属须修类别（数据哈希已保证 800 题），登记

MINOR | metrix/e1-v1/src/metrix_e1v1/gate_d.py:14, 40-42, 71-72 | unit_compare 把 TRAIN 闭卷（cb）的预测也纳入「预测须完全相同」，而协议 G-D1 写的是「预测(事实 QA、D2)」。这比协议严，是沿用 Pilot G0.8 的读法，但没有登记。另外，docstring 说 G0.8 复用 G-D1 的容差，但 contract 没有核对 gate0.g8_* 与 gate_d 的容差是否相等 | `("cb", ("fact_id", "template_id"), "max_score_diff")`；`compare_tolerances(gd)` | 登记这一读法；在 contract 中用 `_eq` 核对两组容差。登记

MINOR | metrix/e1-v1/src/metrix_e1v1/train.py:316-322 | ST18 磁盘检查是可选参数，正式模式漏传时会静默跳过 ST18 | `if disk_check is not None: disk_check(ckpt_dir)` | 第二个工作提交接入 compute.check_disk 时，正式模式缺少 disk_check 即拒绝。登记（本提交没有正式调用方）

MINOR | train.py:47；contract.py:41；iso.py:102；evaluate.py:375-376, 392-393；interpretations.py:128 | 死代码或不可达分支：`CONTROLS` 未使用；`fullmatch_frozen` 没有调用方；`iso_points` 的 `tau_dev` 参数从未传入；`with_s_mapping and split != "dev"` 在 split 不是 dev 时已先抛出，不可达；本版本的 "em" 分支不可达；`as_records` 没有调用方；contract 的 Dose.always_saved/steps、Statistics.ci_primary/d2_items、Comparisons.*、Compute.st11_terms/disk_min_bytes 等暂无使用方 | 见左列 | 第二个工作提交接线后复查，删去仍无用的部分。登记

MINOR | metrix/e1-v1/reports/impl/PROVENANCE.md（stats.py、train.py 两行） | 改动摘要没有记载删去的 `stats.immediate_gain`、`stats.dnll`、`stats.purpose`、`train.fetch_model_config` 与 CLI `main`。协议第 5 节沿用 Pilot 的 ImmediateGain，V1 目前没有它的实现 | reports/impl/b/provenance_diffs.txt:7526-7543（`-def immediate_gain` 等）、6877-6908（`-def fetch_model_config`）（已验证） | 补记删除项，并说明 ImmediateGain 由何处产生。登记

MINOR | metrix/e1-v1/src/metrix_e1v1/stats.py:173-175 | `d1_metrics` 含 "D1-fineweb"（与 D1-same 重复），contract.Comparisons.domain_metrics 不含它；第 9.3 节写的是「D1-fineweb 即 D1-same」。两处不一致，damage_summary 会多报一个重复量 | `+ tuple("D1-%s" % d for d in ev.d1_domains)` 对比 contract.py:501 | 统一为 contract.comparisons.domain_metrics。登记

MINOR | metrix/e1-v1/src/metrix_e1v1/contract.py:353-355 | 交叉核对中写死了 2.5/97.5、95 与 Bonferroni 的除数 2 | `_eq(float(lvl), 100 - (100 - 95) / 2, …)` | 除数改取 len(primary_pairs)，或注明这些是核对值而非来源。登记

MINOR | metrix/e1-v1/src/metrix_e1v1/contract.py:555 | origin 句式不符时抛 AttributeError，而不是本模块约定的 ImplementationFail | `re.fullmatch(r".*, frozen commit …", …).group(1)` | 改用 `_fm`。登记

MINOR | metrix/e1-v1/src/metrix_e1v1/evaluate.py:196 | 为冒烟子集新加的过滤，在正式模式下也会静默丢弃 fact_id 不在 facts 中的 train_S 行 | `if r["fact_id"] in by_id and r["answer_fact_id"] in by_id` | 非冒烟模式要求 240 行全部匹配。登记

MINOR | metrix/e1-v1/src/metrix_e1v1/gate_d.py:160-161, 167 | P+ 缺少某个种子时抛 KeyError，而不是给出明确的判定或报错 | `pd[str(s)]["point"] … for s in contract.methods["P+"].seeds` | 先核对 p_plus 的种子集合。登记

MINOR | metrix/e1-v1/src/metrix_e1v1/train.py:523-541 | 第 6.3 节要求评测不改变参数、梯度、优化器状态与随机流；运行时只检查了随机流，其余只由 CPU 上的测试 2 间接证明 | `if not _same_rng(before, _rng_state(device))` | 登记（G0.8、G-D4 另行覆盖复现）

MINOR | metrix/e1-v1/tests/test_train.py:293 | 不带参数的 `dataclasses.replace(...)` 是冗余调用 | `c = dataclasses.replace(small_contract(contract))` | 删去。登记

MINOR | metrix/e1-v1/reports/impl/b/t3_pytest.txt:3-37 | pytest 原始输出只记录了 HEAD 75361f6 和 git status 的文件名，没有 tree hash 或被测文件的摘要，无法把「215 项通过」与暂存树 6e4ff30 逐字节对应 | `$ git rev-parse HEAD`；`$ git status --short` | 今后在运行前后记录 `git write-tree` 或 src/、tests/ 的 sha256。登记

MINOR | metrix/e1-v1/src/metrix_e1v1/train.py:440-460 | 正式模式接受任意 Contract 对象（例如 conftest.small_contract 用 dataclasses.replace 缩短遍数和剂量阶梯），没有校验正式运行用的 contract 等于 contract.load(fz)。RunMode 的防护只覆盖它自身的缩减参数 | tests/conftest.py:79-91 | 阶段 C 的入口在正式模式下核对 contract == C.load(fz)。登记

已核对、未列为问题的部分（逐条对照协议，均未运行）：
- 训练（train.py）：
  - 学习率与 warmup：train.py:112-116 与协议第 0 节替换 B2 的公式一致；warmup = 30 = 每遍步数（contract.py:132-144）。
  - 顺序与剂量点评测：顺序符合 B3（train.py:91-109）。评测在第 30·k 步之后当场进行，用 eval 模式与 no_grad（train.py:523-541），FP32 且不用 autocast（evaluate.py:71-72, 98, 114）。
  - S、Y 继承 F 的配置（contract.py:183-189）；Z0、P+ 走 F 的代码路径（contract.py:190-196）。
  - 冻结与梯度：A 的 base 副本冻结，前向在 no_grad 下，并做前后哈希核对（train.py:262-269, 500-501, 546-550）；L 的 base 冻结、优化器只含适配器（train.py:198-217, 463, 544-550）；梯度正常回传。
  - ST6：train.py:402-405 与 evaluate.py:122-125。
- iso.py：第 6.4 节第 1–5 条、2a 的精确有理数、6.5 的 τ_TEST（等于 0.05 时判匹配）、6.7 判定、6.8 的记录字段均与协议一致。
- stats.py：第 8 节内容一致。D1 在领域内按 books、c4、fineweb、wikitext 的顺序重抽，只取统计量用到的领域；D2 不分层；seed-average 先对每个单位取平均；σ_N 的分母为 B−1；purpose 写法、B10–B12 均符合。
- gate_d.py：第 7.5 节「Gate D 通过」的定义、D2_NOT_QUALIFIED、失败原因（与 V1-I14 一致），以及 7.6 的 MARGIN_RECORD 内容，均与协议一致。
- evaluate.py：
  - 打分输入用 chat template，enable_thinking=False（evaluate.py:32, 39-43），没有套用宪章「不加 BOS/EOS」的规则。
  - D2 只对字母这一个 token 打分（evaluate.py:108-119, 217-225）。
  - DEV 评测不含 EM（evaluate.py:361, 377-379）。
- 测试覆盖：
  - 测试 2 覆盖 F、L、A 与「评测后保存 / 不保存」两种情形（test_train.py:135-158）。
  - 测试 7 覆盖 D2_NOT_QUALIFIED 与 ST14 标志（test_gate_d.py:111-157）。
  - Owner 第 7 项：四个字母的 token id 为 362、425、356、422（t3_pytest.txt:272，已验证）；不是单个 token 时 HALTED 已测（test_evaluate.py:43-47）。
- 证据：215 项测试全部通过（t3_pytest.txt:262，已验证）；provenance 核对 RESULT: PASS，metrix/e1-pilot/ 无改动（provenance_check.txt:96-98, 119，已验证）。
- 红线：没有在不同学习水平之间做方法间损伤比较；门槛、容差、剂量阶梯、种子、ST11 常数都经 contract.py 从冻结文件读取。
- TEST：evaluate_model 对 split ≠ "dev" 一律拒绝（evaluate.py:372-374）；test_st12 不再复制或改动 TEST 来源的字节（test_st12.py:204-212, 233-247）。防范对象（TEST 闸门）范围内，本提交没有 TEST 评测路径，无发现。
- 解释登记：V1-I1–I6 的状态已改为 ACCEPTED；V1-I7–I16 的表述与代码一致，各条确有必要。另有一条未登记的解释，见上面第 3 条 MAJOR。

结论：PASS
