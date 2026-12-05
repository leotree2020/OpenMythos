"""Points where the protocol leaves a choice that the code has to make: the v1 readings carried into E1-V1B and the new
readings of the v1b protocol (Implementation Task Order V1.0 (E1-V1B), sections 1 and 3).

V1_ENTRIES are the 35 readings V1-I1 to V1-I35 of metrix/e1-v1/src/metrix_e1v1/interpretations.py at commit
a8de7a438cdf2cbb0b205ee0fd64071091967ed2 (V1_SOURCE), each with its text, status and source of acceptance unchanged
(byte for byte as there). The v1 history of their acceptance: V1-I1 to V1-I6 (stage A) were accepted by Review Gate on
2026-11-29 (ruling on stage A, item 1); V1-I7 to V1-I24 (stage B) on 2026-11-29 (ruling on stage B, item 1), V1-I25 by
the same ruling (item 4); V1-I26 to V1-I32 (stage C) on 2026-11-29 (ruling on stage C, items 1 and 2), V1-I33 by the
same ruling (item 4, IC-74); V1-I34 and V1-I35 by the ruling of 2026-12-02 (items 4 and 5); scope of those rulings:
E1-V1 until its end. Task Order (E1-V1B) section 1 carries the ones that still apply into E1-V1B with their ACCEPTED
status and source; V1B_APPLICABILITY states for each whether it applies to the v1b implementation and, where not, why
(as entries: "v1b"). The v1b protocol itself adopts V1-I17, V1-I33, V1-I34 and V1-I35 by name (6.8 item 4, 14, 10
steps 2 and 11).

V1B_ENTRIES are the new readings V1B-I<n> of this implementation (原文 = "protocol", 读法 = "text", 理由 = "reason",
影响的代码位置 = "where"); each is PENDING until Review Gate rules on it. None changes a number, an arm, a metric, a
threshold or a step of the protocol. While any entry is PENDING, every TEST path refuses (pending_problem();
testgate.authorize, testgate.verify, leakage.verify_authorization), as in the Pilot and v1.
"""
V1_SOURCE = ("metrix/e1-v1/src/metrix_e1v1/interpretations.py at commit a8de7a438cdf2cbb0b205ee0fd64071091967ed2 "
             "(v1 implementation; accepted by the Review Gate rulings named in each entry's status and in this module's "
             "docstring)")
PENDING = "PENDING_REVIEW_GATE"
# Review Gate ruling on stage A, 2026-11-29, item 1 (scope: E1-V1 until its end; tasks/IMPL_B_OWNER_MESSAGE.md).
ACCEPTED_A = "ACCEPTED（Review Gate 2026-11-29）"
# Review Gate ruling on stage B, 2026-11-29, items 1 and 4 (scope: E1-V1 until its end; tasks/IMPL_C_OWNER_MESSAGE.md):
# the status text the ruling prescribes, which is the same text as ACCEPTED_A.
ACCEPTED_B = "ACCEPTED（Review Gate 2026-11-29）"
# Review Gate ruling on stage C, 2026-11-29, items 1 and 4 (scope: E1-V1 until its end; tasks/IMPL_C2_OWNER_MESSAGE.md):
# the status text the ruling prescribes, which is the same text as ACCEPTED_A and ACCEPTED_B.
ACCEPTED_C = "ACCEPTED（Review Gate 2026-11-29）"
# Review Gate ruling of 2026-12-02, items 4 and 5 (scope: E1-V1 until its end; tasks/IMPL_D_OWNER_MESSAGE.md).
ACCEPTED_D = "ACCEPTED（Review Gate 2026-12-02）"

V1_ENTRIES = (
    {"id": "V1-I1", "status": ACCEPTED_A, "stage": "A", "where": "approvals.require, approvals.pushed_bytes, errors.ApprovalRefused",
     "protocol": "16 (批准入库), 13 (ST16)",
     "text": "An approval counts as '写入 approvals/ 并提交、推送' when the file approvals/<序号>_<事件>.md is in the latest "
             "commit of the remote E1-V1 branch (git fetch at the time of the check) and the same blob is in HEAD and "
             "in the working tree. A gated action whose approval is missing, unpushed or malformed is refused before it "
             "runs, with the status BLOCKED and no stop code: ST16 is the event 'the action executed without the "
             "approval', IMPLEMENTATION_FAIL by protocol 9.6 and 13, which the refusal prevents, so the refusal is not "
             "labelled ST16. When several pushed files approve the same event, all must be valid and the highest 序号 "
             "is used. The layout of a file is approvals/TEMPLATE.md (rows 序号, 事件, 收到时间(UTC), 收到时间(JST) with "
             "JST = UTC + 9 h; the original text between two '=====' lines). TEST 评测会话中（TEST 标记提交到结果提交之间）不 fetch，"
             "只在本地核对 (Review Gate ruling on stage C, 2026-11-29, item 1, IC-6): in the TEST evaluation session, "
             "between the TEST marker commit and the result commit, the approval is read at the marker commit, which "
             "begin_test_evaluation checked to be the remote branch's latest commit when it pushed the marker, and only "
             "HEAD and the working tree are checked locally (approvals.require(at_commit=...); ruling on stage B, item "
             "3, IB-24)."},
    {"id": "V1-I2", "status": ACCEPTED_A, "stage": "A", "where": "approvals.parse, approvals.CONDITION_KINDS",
     "protocol": "16 (有条件的批准须在执行之前入库,并写明条件如何判定)",
     "text": "The conditions of a conditional approval are written as a JSON list in a fenced block 'approval-conditions' "
             "before the original text. Each condition is one of a closed set of kinds judged by code on the files of "
             "the latest commit of the remote branch: file_pushed (the file is pushed) and json_equals (a field of a "
             "pushed JSON file equals a value). A condition of another form refuses the approval. The Executor "
             "translates the Owner's wording into these kinds; the original wording stays in the file."},
    {"id": "V1-I3", "status": ACCEPTED_A, "stage": "A",
     "where": "data.generate (pilot facts), names.name_params, frozen.Frozen.pilot_frozen, frozen.PILOT_FACTS_FILE",
     "protocol": "2.2 change 3, 2.7 (L7)",
     "text": "'按 Pilot 第 2.2 节以 DATA_SEED = 20261110 重新生成 Pilot 的 160 条 fact': the Pilot rules and counts (15 + 5 per "
             "cell, fact_id prefix E1P, DATA_SEED) are read from the Pilot DATA_MANIFEST.json and SPLIT_MANIFEST.json at "
             "the Pilot freeze commit named by DATA_MANIFEST.json origin.pilot_protocol (git cat-file); the DATA_SEED "
             "stated by the V1 manifest (preseed.pilot_facts, seeds.purposes.pilot_names) must be the Pilot's; the anchor "
             "texts are the V1 ones (the same 512 documents, protocol 2.6). Step 1 writes the regenerated Pilot facts to "
             "the auxiliary file pilot_facts.jsonl of the data directory (not a file of protocol 2.8); its content hash "
             "is checked against the frozen Pilot value (PROTOCOL_FROZEN; ST12) wherever the data directory is checked, and L7 "
             "reads it."},
    {"id": "V1-I4", "status": ACCEPTED_A, "stage": "A", "where": "leakage.run_gate0, leakage._damage_checks",
     "protocol": "3 (L6, L8; 时机)",
     "text": "L6 and L8 are counted for D1 and D2 separately also in the DEV part (the protocol states the separate counts "
             "for the TEST part; the DEV column of the protocol table gives 'D1 DEV 0,D2 DEV 0'); each count must be within "
             "the limit. L6 for D2 uses the prompt p; the report-only Qwen token-id 13-grams are given for D1 only (a D2 "
             "item stores no ids: the ids fed to the model are those of chat(p) + 'The answer is')."},
    {"id": "V1-I5", "status": ACCEPTED_A, "stage": "A", "where": "leakage.V1StringMatcher",
     "protocol": "3 (L8), 7.2 (exclusion)",
     "text": "L8 matching: the text and the 640 V1 strings are lowercased with Python str.lower(); a string matches at a "
             "position of the lowercased text whose preceding and following characters (in the lowercased text) are not "
             "in [a-z0-9] or are the text boundary; a unit counts once however many strings or positions match (the "
             "reference implementation reports/authoring/v1_data_check.py, whole_word_hits)."},
    {"id": "V1-I6", "status": ACCEPTED_A, "stage": "A", "where": "frozen.check_library_versions, requirements.lock",
     "protocol": "0 (库版本), DATA_MANIFEST.json model.libraries",
     "text": "The entry 'lock' of DATA_MANIFEST.json model.libraries is not a library: it names the lock file whose "
             "versions the protocol adopts (metrix/e1-pilot/requirements.lock). Only torch and transformers are compared "
             "with the installed distributions (ST8); metrix/e1-v1/requirements.lock has exactly the requirement lines of "
             "the Pilot lock (tests/test_environment.py) and its own header."},
    # ------------------------------------------------------------- stage B (ACCEPTED, ruling on stage B item 1)
    {"id": "V1-I7", "status": ACCEPTED_B, "stage": "B", "where": "approvals.parse, approvals.NO_CONDITION",
     "protocol": "16; Review Gate ruling on stage A (2026-11-29) item 5",
     "text": "The row 条件 is required in every approval file and must agree with the conditions block: its value is "
             "exactly '无' if and only if the file has no approval-conditions block. A conditional approval whose row "
             "says 无, or an approval without a block whose row states a condition, is refused (a condition that code "
             "does not judge would otherwise be ignored)."},
    {"id": "V1-I8", "status": ACCEPTED_B, "stage": "B", "where": "contract._compute (device_prefix, device_min_gib)",
     "protocol": "0 (设备全名规则、GPU 检查沿用 Pilot 第 0、7 节), 13 (ST8 原样适用)",
     "text": "The GPU check of ST8 is the sentence of the E1-PILOT SEARCH_SPACE.json training_contract.hardware.check, "
             "read with git cat-file from the Pilot freeze commit named by DOSE_SPACE.json origin.pilot_protocol "
             "(device name starts with 'NVIDIA A100' and total memory >= 79 * 2**30 bytes), as the Pilot manifests of "
             "V1-I3 are read; the V1 DOSE_SPACE.json names the GPU (compared) and the device-name rule of Pilot "
             "section 7 (ST9)."},
    {"id": "V1-I9", "status": ACCEPTED_B, "stage": "B", "where": "iso.interpolate",
     "protocol": "6.4 rules 2a and 3",
     "text": "Per-unit floats (window d, item e) are interpolated as float(1 - w) * v_lo + float(w) * v_hi: both "
             "weights are the exact rationals 1 - w and w converted to IEEE doubles ('与 w 相乘时用 float(w)'); "
             "per-fact scores are interpolated exactly. The termination check compares floats within 1e-12, so the "
             "alternative 1.0 - float(w) gives the same verdicts."},
    {"id": "V1-I10", "status": ACCEPTED_B, "stage": "B", "where": "stats.spearman",
     "protocol": "7.5 G-D5 (Spearman 秩相关)",
     "text": "Spearman's rank correlation is the Pearson correlation of the average ranks (tied values share the mean "
             "of their positions); it is reported as null when one rank vector is constant."},
    {"id": "V1-I11", "status": ACCEPTED_B, "stage": "B", "where": "train.save_checkpoint, train.reload_checkpoint",
     "protocol": "6.7 (L 只保存适配器参数与所用 base 的 state_sha256), 6.8, 9.5 (B25)",
     "text": "The state_sha256 of an L checkpoint (freeze record, TEST marker) is B25 over the whole LoRA-wrapped "
             "model (base and adapter tensors); the file holds only the adapter tensors and the base state_sha256; "
             "the record also gives the adapter's own hash. Reloading rebuilds the base, checks its state_sha256 "
             "against the stored one, applies LoRA as in training and loads exactly the adapter keys."},
    {"id": "V1-I12", "status": ACCEPTED_B, "stage": "B", "where": "train.train_run, mode.RunMode",
     "protocol": "Implementation Task Order section 7 (缩减每遍的步数); protocol 11 (warmup = 第 1 遍)",
     "text": "Smoke mode with n steps per pass trains each pass on the first n x batch rows of the corpus (the B3 "
             "permutation of those rows) and warms up over the first pass (n steps), keeping 'warmup = pass 1' of "
             "protocol 11; formal and preflight modes use the contract's 30 steps and all rows."},
    {"id": "V1-I13", "status": ACCEPTED_B, "stage": "B", "where": "train.train_run, train.accounting",
     "protocol": "11 (每个剂量点记录累计的…wall-clock)",
     "text": "The cumulative training wall-clock of a dose point excludes the dose-point evaluations; the seconds of "
             "each evaluation are recorded with its dose point."},
    {"id": "V1-I14", "status": ACCEPTED_B, "stage": "B", "where": "gate_d.judge",
     "protocol": "7.5 (Gate D 通过 / 不通过; D2_NOT_QUALIFIED), 9.6",
     "text": "The Gate D record states gate_d_status PASS or PIPELINE_NOT_QUALIFIED (section 9.6 words; NOT_TESTED "
             "in smoke mode), the D2 status QUALIFIED or D2_NOT_QUALIFIED when Gate D passes, and the reasons: "
             "IMPLEMENTATION_FAIL when G-D1 or G-D4 fails, and the text of every failed D1 condition of G-D2 / G-D3."},
    {"id": "V1-I15", "status": ACCEPTED_B, "stage": "B", "where": "gate_d.parameter_equality",
     "protocol": "7.5 G-D1 (每个参数张量…torch.equal)",
     "text": "G-D1 compares every tensor of the state dict (the parameters and the persistent buffers), with equal "
             "names, dtypes and shapes and torch.equal values; this includes every parameter tensor."},
    {"id": "V1-I16", "status": ACCEPTED_B, "stage": "B", "where": "contract._compute (disk_min_bytes)",
     "protocol": "13 ST18 (2 × 6.88 GB)",
     "text": "GB in ST18 is 10^9 bytes: 6.88 GB is a float32 checkpoint of the 1.72e9-parameter model "
             "(1.72e9 x 4 bytes); the bound is 2 x 6.88e9 bytes of free disk."},
    {"id": "V1-I17", "status": ACCEPTED_B, "stage": "B", "where": "iso.freeze_content",
     "protocol": "6.4 rule 4, 6.5 (对每个可比较的 (X, t)), 6.8 (TEST 要评测的全部 checkpoint 清单), 9.3",
     "text": "The TEST checkpoint list of the selection freeze record holds the two bracket checkpoints of every seed "
             "of every (method, t) that is comparable (all 3 seeds bracketed). When a method is NOT_REACHED at t, the "
             "checkpoints of its bracketed seeds are not evaluated on TEST: by rule 4 the method takes part in no "
             "comparison at t, and 6.5 matches only comparable (X, t). TEST is evaluated once, so this cannot be "
             "extended afterwards (code-reviewer round 1 of stage B, MAJOR 3)."},
    {"id": "V1-I18", "status": ACCEPTED_B, "stage": "B", "where": "stops.require_margin_record, train.train_run (margin)",
     "protocol": "7.6 (时机), 13 ST15",
     "text": "'提交并推送' of the MARGIN_RECORD is read as for the approvals (V1-I1): results/margin_record.json is in the "
             "latest commit of the remote branch (fetched now) with the same blob in HEAD and the working tree, and is "
             "a record of kind margin of the run's mode for the freeze commit. Every training run of section 10 step 6 "
             "or later (F, S, Y, L, A; not the preflight) is refused before it trains without that proof: BLOCKED with "
             "no stop code, since ST15 is the event that such a run took place (IMPLEMENTATION_FAIL), which the refusal "
             "prevents. In the smoke test the record is a smoke record (mode smoke) in a throw-away repository."},
    {"id": "V1-I19", "status": ACCEPTED_B, "stage": "B", "where": "errors.ProtocolStop, stops.st17",
     "protocol": "13 ST17, 9.6",
     "text": "ST17 (the termination check of step 13 did not pass) carries no section 9.6 status: its action is 'do not "
             "terminate the machine; write the missing values; check again', not a status of the run."},
    {"id": "V1-I20", "status": ACCEPTED_B, "stage": "B", "where": "gate_d.unit_compare (G-D1, G-D4, G0.8)",
     "protocol": "7.5 G-D1 (预测(事实 QA、D2)须完全相同), 9.1 G0.8, B15",
     "text": "The prediction rule of G-D1 and G-D4 is applied to the TRAIN closed book as well as to the fact QA and D2 "
             "(B15: the candidate scores of an evaluation are those of DEV-QA and of the TRAIN closed book, Pilot "
             "G0.8). This is stricter than the words '事实 QA、D2' of G-D1 and the same as G0.8."},
    {"id": "V1-I21", "status": ACCEPTED_B, "stage": "B", "where": "gate.final_status, gate.gate_m",
     "protocol": "9.4, 9.7 rule 3 (主比较族的两个比较都有结论词 → PASS)",
     "text": "A primary comparison 'has a conclusion word' when it is comparable on both sides and matched on TEST; "
             "'inconclusive' is one of the four words, so the final status is PASS also when a primary word is "
             "inconclusive. A comparison where one side is NOT_REACHED, or MATCH_FAILED, has no word."},
    {"id": "V1-I22", "status": ACCEPTED_B, "stage": "B", "where": "testgate.authorize, testgate.verify",
     "protocol": "9.5 (选择冻结记录提交之后、Owner 批准入库之后), 10 steps 9-10, 13 ST13, ST14, ST19, 16",
     "text": "The TEST authorization requires, besides the committed and pushed selection freeze record and the pushed "
             "approval of test_generation, the committed and pushed Gate 0 record with status PASS and Gate D record with "
             "status PASS (the steps before step 9 stop otherwise, ST14, ST19). The TEST evaluation also requires the "
             "pushed approval of test_evaluation (protocol 16 lists TEST 生成 and TEST 评测 as two approvals)."},
    {"id": "V1-I23", "status": ACCEPTED_B, "stage": "B", "where": "testgate.begin_test_evaluation, require_test_session",
     "protocol": "9.5 (标记写明要评的全部 checkpoint 的 state_sha256), 10 step 11",
     "text": "The TEST marker lists every model TEST evaluates with its state_sha256 and its evaluation parts, derived "
             "by testgate.test_models from the pushed records (not given by the caller): N (qa, em, cb, d1, d2; the "
             "hash of the loaded base model, which must equal the state_sha256 of N in the pushed "
             "results/n_dev_record.json, otherwise the TEST path is refused: Review Gate ruling on stage B, item 8, "
             "IB-47; ruling on stage C, item 1, IC-19), F at d0 (named F-seed<s>@<dose index of d0>) and S, Y at their last pass "
             "(S-seed<s>, Y-seed<s>), 3 seeds each, with the hashes of their pushed run records (qa, em), and every "
             "checkpoint of the selection freeze record named '<run>@<dose index>' (qa, em, d1, d2). A checkpoint that "
             "is both F at d0 and a bracket end is one model with the union of the parts; two names with one "
             "state_sha256 are refused. A model is evaluated on TEST only with exactly the parts of the marker, once."},
    {"id": "V1-I24", "status": ACCEPTED_B, "stage": "B", "where": "testgate.st10_record, testgate.AUDITOR_COUNTS_REL",
     "protocol": "3 (时机: Executor 与 data-auditor 各自计算), 14; DATA_MANIFEST.json reported_values (st10_record.json counts: "
                 "'Executor and data-auditor')",
     "text": "results/st10_record.json is written by the step 10 driver before the data-auditor counts, so its field "
             "counts holds the Executor's TEST-part counts; the data-auditor's L6 / L8 counts (D1, D2) are in its own "
             "committed file audit/st10_test_counts.json (as the Pilot's audit/st10_l6_test_count.json), which the ST10 "
             "gate reads and the TEST marker binds by sha256. The termination check reads both files (code-reviewer "
             "round 1 of the second work commit, MAJOR 3)."},
    # ---------------------------------------------------- registered and accepted by the ruling on stage B, item 4
    {"id": "V1-I25", "status": ACCEPTED_B, "stage": "B", "where": "gate.gate_m (ci of the primary comparisons)",
     "protocol": "9.4 (主比较族的两个比较按 Bonferroni 处理,各用 97.5% CI), 9.3 (seed-average 与每个种子,含 95% CI)",
     "text": "In the primary family (TEST, t = 0.80, D1-diff; Delta(L-F) and Delta(A-F)) the per-seed bootstrap CIs are "
             "97.5% CIs (percentiles 1.25 and 98.75) like the seed-average CI; every other comparison uses 95% CIs for "
             "both (deferred item IB-37 of stage B, registered and accepted by Review Gate on 2026-11-29, ruling on "
             "stage B item 4)."},
    # ----------------------------------------------------- stage C (ACCEPTED, ruling on stage C, items 1, 2 and 4)
    {"id": "V1-I26", "status": ACCEPTED_C, "stage": "C", "where": "mode.smoke_preflight_mode, pipeline.step2",
     "protocol": "10 step 2 (预检); Implementation Task Order section 7 (冒烟跑通第 1–9 步)",
     "text": "The smoke test's step 2 runs F, L and A in smoke mode (its reductions, the CPU, its label) stopped after "
             "the protocol's preflight step count (mode.timing_only, as the preflight mode on the A100: no dose point, "
             "no MARGIN_RECORD needed); its timings and its ST11 estimate are smoke values (ST11 is recorded as 'would "
             "stop' in smoke mode, not judged)."},
    {"id": "V1-I27", "status": ACCEPTED_C, "stage": "C", "where": "synthetic.test_stage, pipeline.run_smoke",
     "protocol": "Implementation Task Order sections 7 (第 10–11 步只测拒绝; 终止前核对的演练), 11 (reported_values 无缺项); "
                 "protocol 14",
     "text": "The smoke test's TEST paths only refuse, so the records of steps 10-11 that reported_values names "
             "(results/st10_record.json, audit/st10_test_counts.json, results/test_details/, "
             "results/test_evaluation_result.json, the second experiment record) are written in the smoke repository "
             "from synthetic per-unit values (no TEST file exists; no TEST row is generated or read), for exactly the "
             "models that the smoke's selection freeze record and run records give (testgate.test_models, with the "
             "IB-47 check), through the computation of the formal step 11 (pipeline.test_result_content); every such "
             "record is labelled smoke and synthetic. The termination drill then checks the complete list."},
    {"id": "V1-I28", "status": ACCEPTED_C, "stage": "C", "where": "pipeline.formal_approvals",
     "protocol": "16 (租卡与 H、H 或方案的任何改动), 12 (缩减方案须开新的协议版本), 13 ST16",
     "text": "The command formal is the action the approval gpu_rental ('租卡与 H') permits: it refuses to start "
             "unless that approval is pushed and valid (approvals.require). A pushed approval of plan_change makes it "
             "refuse too: this code runs only the frozen plan, and a changed plan or H needs a new protocol version "
             "(protocol 12), so a plan change is not executed by this implementation."},
    {"id": "V1-I29", "status": ACCEPTED_C, "stage": "C", "where": "pipeline.Run.run_seconds, eval_seconds, test_look_ahead",
     "protocol": "10 (任何一步若会使累计时间超过 H,按 ST7 停下), 12, 13 ST7",
     "text": "ST7's 'would exceed H' is judged before each training run with the preflight timings: one base load, "
             "the run's steps x its method's per-step time (S, Y, Z0, P+ at F's), its DEV evaluations x t_ev and the "
             "saves that 6.7 always makes x t_save (the saves of the 6.7 rule cannot be known in advance and are not "
             "counted); before a reload and evaluation: t_reload + t_ev; before the TEST evaluation begins: the whole "
             "TEST evaluation (t_load, a reload per checkpoint, each model at the two TEST ratios of the frozen ST11 "
             "formula: the first for N and the bracket checkpoints, the second for F at d0, S and Y). Before the "
             "preflight the look-ahead is 0."},
    {"id": "V1-I30", "status": ACCEPTED_C, "stage": "C", "where": "pipeline.unit_rows, pipeline.test_details_rows",
     "protocol": "14 (逐单位值也写入入库的结果文件; 从逐单位值独立重算汇总值; TEST 文件只入库 sha256), 0 (读取 TEST 数据)",
     "text": "The committed per-unit TEST values (results/test_details/<model>.json) are per question the 4 candidate "
             "scores, the answer's index among the candidates (from candidates.json, not TEST), correctness, "
             "prediction and top-2 gap; per fact Score, EM, AllCorrect (N also CB); per D1 window domain, doc_id, n_w "
             "and NLL; per D2 item its index, the index (0-3) of the correct option, the 4 letter scores, "
             "correctness, prediction and top-2 gap. The correct option's index is written to the result files only "
             "after the TEST evaluation (each model's file after its evaluation, committed with the TEST result), so "
             "that D2 correctness can be recomputed from the 4 letter scores and that index as protocol 14 requires "
             "(the fact QA rows carry the answer's index the same way; Review Gate ruling on stage C, 2026-11-29, "
             "item 2, IC-36, IC-49). No question, window or item text, no token id and no generated text is "
             "committed; the complete TEST evaluations stay in <work>/test_evaluations."},
    {"id": "V1-I31", "status": ACCEPTED_C, "stage": "C", "where": "pipeline.step4",
     "protocol": "7.5 G-D1 (重载后的每个参数张量与 N … 相等; Z0 与 N 的 DEV 评测逐单位比较), 4 (Z0: F 的完整训练流程)",
     "text": "Z0's DEV evaluation is the one F's code path makes in place at Z0's last pass (train.dose_point_handler, "
             "which also saves the always-saved checkpoint); the tensor comparison with N is made on the checkpoint "
             "reloaded from disk, whose state_sha256 must equal the saved one (otherwise IMPLEMENTATION_FAIL). G-D4 "
             "evaluates P+ seed 101 in place and again after the reload."},
    {"id": "V1-I32", "status": ACCEPTED_C, "stage": "C",
     "where": "pipeline.run_formal, run_test_generate, run_test_evaluate, final_record; test_data.main (--stop-record)",
     "protocol": "14 (实验记录写两份: 第 1–9 步一份, 第 10–12 步一份), 9.6",
     "text": "The experiment record of steps 1-9 has the status NOT_TESTED when the steps complete without a stop "
             "(Gate 0 and Gate D are in Actual; the final status follows step 11), and the stop's status otherwise; "
             "a formal run that stops before step 1 began writes its record to <work> only. A stop of the frozen "
             "files (ST12 of frozen.load) while a command builds its Run, before any of its steps, writes no record "
             "at all: the command ends with the traceback, which is the log (ruling on stage C, item 1, IC-52 (b)). "
             "test-generate (step 10; ruling on stage C, item 3, IC-50): a stop with a code raised by the TEST "
             "generator (ST10: too few TEST units, protocol 7.2; ST12 of the frozen files, the inputs or the data "
             "directory) is "
             "written by the generator to a stop file in <work> and the command writes and commits the record of "
             "steps 10-12 with the stop's status (TEST not evaluated), as the Pilot did; the generator's refusals "
             "without a stop code write no record (the log only; the Executor reports them to the Owner). The "
             "structural refusals of the ST10 gate without a stop code (testgate.st10_check before stops.st10, IC-78) "
             "likewise leave the log only. test-evaluate: TEST counts as begun by this process when the marker file "
             "was absent when the command started and is present in the working tree after the stop "
             "(begin_test_evaluation can raise after writing it). Before that, a refusal without a stop code (the "
             "code not committed, the continuity checks, a TEST result or marker present, the TEST authorization, a "
             "checkpoint file missing or with another size, a checkpoint whose state_sha256 recomputed on the CPU "
             "is not the pushed one or that cannot be read (ruling on stage C, item 5), the checkout and commit "
             "preconditions) writes no record (TEST was not evaluated; the Owner reads the log); a committed record "
             "that step 11 reads and that is missing raises record.NotCommitted, an ordinary exception, so it takes "
             "the path of a crash, and a crash before the marker writes no record and is raised with its traceback "
             "(IC-52 (a), (c)); a protocol stop with a code (ST7 look-ahead, ST8, ST9, ST10, ST12 of the inputs or "
             "the data directory) writes and commits the record of steps 10-12 with the stop's status (TEST not "
             "begun). Once TEST counts as begun, that record is always written; its status is the final status of "
             "9.7 on completion, otherwise the stop's status (BLOCKED for a crash or a stop without a status). A "
             "record is committed and pushed with the records of the command not yet committed; when that commit or "
             "push itself fails, the record stays in the working tree: after a stop the failure is logged and the "
             "Owner decides, and for a command that completed without a stop the failure is raised (BLOCKED) "
             "(final_record; IC-52 (c)). The stop of each record names the step it stopped at (V1-I33)."},
    # ------------------------------------------------- registered and accepted by the ruling on stage C, item 4 (IC-74)
    {"id": "V1-I33", "status": ACCEPTED_C, "stage": "C",
     "where": "termination.check (PASS_EARLY_STOP, NOT_PRODUCED), pipeline.actual_of (records_written), stop step",
     "protocol": "14 (终止前核对: 协议要求报告的每个数值), 10 step 13, 13 ST17; not covered for an early stop",
     "text": "When the formal run ends before step 12 because of a stop, '协议要求报告的每个数值' of protocol 14 is read "
             "as '已执行的各步所要求报告的数值' (the values that the executed steps are required to report). The "
             "experiment records name the step each stop happened in and the step and run records each command wrote "
             "(records_written). "
             "termination-check then checks: (a) the working tree is clean and every record is pushed (HEAD is the "
             "remote branch's latest commit); (b) every reported_values item of an executed step exists -- the items "
             "of the steps before the stop step and every record the stopped command wrote -- and its values are "
             "recomputed from the committed per-unit values by the data-auditor (protocol 14 (2)); (c) every other "
             "item is listed as NOT_PRODUCED with the step of the stop and its stop code, and whether its step is "
             "the stop step (partially executed: the stopped command wrote no such record, e.g. a stop during a "
             "training run or a reload of the step) or a step not executed. With (a) and (b) the conclusion is "
             "PASS_EARLY_STOP. A stop without a stop code (a crash, or a refusal without a code) is not a stop "
             "condition: the run did not end 'because of a stop condition', so the check fails (FAIL, the reason "
             "named) and the Owner decides. The machine may be terminated only after PASS or PASS_EARLY_STOP "
             "is pushed and the Owner has explicitly agreed (RUNBOOK_A100_V1.md section 6; Review Gate ruling on "
             "stage C, 2026-11-29, item 4)."},
    # ------------------------------------------- registered and accepted by the ruling of 2026-12-02, items 4 and 5
    {"id": "V1-I34", "status": ACCEPTED_D, "stage": "D",
     "where": "pipeline.step2, pipeline.preflight_probe, train.train_run (preflight evaluation point), "
              "compute.preflight_memory_check, compute.PREFLIGHT_MEMORY_FRACTION",
     "protocol": "10 step 2 (预检), 12 (ST11); not covered: the device memory of the in-training evaluation",
     "text": "预检加入「训练中评测」的显存测量 (Review Gate ruling 2026-12-02, item 4): in step 2, after the first 20 steps "
             "of each of F, L and A, one complete DEV evaluation is run inside the training loop on exactly the code "
             "path of a formal dose point (the last step's tensors and the gradients released, the device cache "
             "emptied, eval mode, no_grad, the random-stream and optimizer checks around it; the evaluation of a dose "
             "point of F, L or A), and torch.cuda.max_memory_allocated and torch.cuda.max_memory_reserved are "
             "recorded in results/preflight_record.json (preflight.runs.<method>.in_training_evaluation: the window "
             "of the model load and the 20 steps, and the window of the evaluation, the peak counters reset between "
             "them; preflight.memory_check). If for any of the three methods the max_memory_reserved (the larger of "
             "the two windows) exceeds 0.80 x the device's total memory, the run stops with the status BLOCKED and no "
             "stop code, before any training (the preflight record is committed with the stop); the Owner is "
             "reported to. The time of the three evaluations counts on the GPU clock (it is in G); the ST11 formula "
             "and its constants are unchanged. On the CPU (smoke) nothing is measured and nothing stops."},
    {"id": "V1-I35", "status": ACCEPTED_D, "stage": "D",
     "where": "pipeline.test_load_precheck, evaluate.test_load_check, evaluate.batch_token_load, "
              "evaluate.part_sequences, evaluate.part_batch_sizes",
     "protocol": "10 step 11, 9.5 (TEST once); not covered: the device memory of the TEST evaluation",
     "text": "TEST 评测的显存前置核对 (Review Gate ruling 2026-12-02, item 5): test-evaluate, before it writes the TEST "
             "marker and on the CPU (the GPU clock not open), computes for each TEST part QA, D1 and D2 the largest "
             "batch as batch size x longest sequence token count, with the batches and batch sizes of the evaluation "
             "(consecutive slices of the part's sequences in evaluation order: QA the 4 candidate inputs of every "
             "question, D1 the stored window ids, D2 the contexts), and the same quantity of the corresponding DEV "
             "part, computed at the same place in the same way. If any TEST value exceeds 1.5 x the DEV value "
             "(exact), test-evaluate stops: the marker is not written, the status is BLOCKED without a stop code, "
             "TEST does not count as begun (no record is written, as for the other refusals before the marker, "
             "V1-I32), and the Owner is reported to. Only these counts are printed, no TEST content."},
)



APPLIES = "applies"
# Task Order (E1-V1B) section 1: for every V1 reading, whether it still applies to the v1b implementation; where not, why.
V1B_APPLICABILITY = {
    "V1-I1": APPLIES + " (v1b 16 keeps the approvals; the branch is the v1b branch of PROTOCOL_FROZEN)",
    "V1-I2": APPLIES,
    "V1-I3": APPLIES + " (v1b 2 keeps v1 2.2 and 2.7; the Pilot freeze commit is read as V1B-I1 states)",
    "V1-I4": APPLIES,
    "V1-I5": APPLIES,
    "V1-I6": APPLIES + " (metrix/e1-v1b/requirements.lock is a byte copy of metrix/e1-v1/requirements.lock)",
    "V1-I7": APPLIES,
    "V1-I8": APPLIES + " with the v1b files in place of the v1 DOSE_SPACE.json (not a v1b file): the Pilot freeze "
                       "commit is the one the v1 protocol's 记号 row names, checked against DATA_MANIFEST.json "
                       "origin.pilot_protocol (V1B-I1); TARGET_SPACE.json gpu.hardware names the GPU (compared; 'PCIe "
                       "or SXM4', v1b 12) and the device-name rule (ST9 with the GPU trial machine, V1B-I18)",
    "V1-I9": "not applicable: v1b 6.4 rule 6 replaces the interpolation of v1 6.4 rules 2a and 3 (no weight w; the "
             "value at t is the one of the s_t checkpoint); iso.interpolate does not exist in v1b",
    "V1-I10": APPLIES + " (G-D5 with the v1b model set, v1b 7.5; V1B-I14)",
    "V1-I11": APPLIES,
    "V1-I12": APPLIES + " to the pass-based runs (F@d0, S, Y, Z0, P+); the runs with checks keep their protocol steps "
                        "in smoke mode (V1B-I17)",
    "V1-I13": APPLIES + " with 'dose point' read as 'learning-quantity check, s_t or end of run' (v1b 6.3: accounting "
                        "at every check and s_t): the cumulative training wall-clock excludes the seconds of the checks "
                        "and evaluations, which are recorded with each event (train.train_run, event_seconds)",
    "V1-I14": APPLIES,
    "V1-I15": APPLIES,
    "V1-I16": APPLIES,
    "V1-I17": "applies as the v1b protocol states it (6.8 item 4 adopts V1-I17 by name for the s_t checkpoints): the "
              "TEST list holds the s_t checkpoints of the comparable (method, t) only (iso.test_list); the bracket "
              "wording of the v1 text is replaced by v1b 6.8 item 4",
    "V1-I18": APPLIES + " to every training run of step 6 or later: F@d0, S, Y, the L selection (V1B-I5), F, A, L",
    "V1-I19": APPLIES,
    "V1-I20": APPLIES,
    "V1-I21": APPLIES + " to the reading of 'has a conclusion word'; the rule of 9.7 item 3 is the v1b text (at least "
                        "one primary comparison with a word -> PASS; gate.final_status)",
    "V1-I22": APPLIES + "; v1b adds the refusal of a selection freeze record that names ST21 or ST22 or has an empty "
                        "TEST list (v1b 6.8 item 6; testgate._records)",
    "V1-I23": APPLIES + " with the v1b model set and names of v1b 10 step 11 (N, F@d0, S, Y, the TEST list's s_t "
                        "checkpoints; names as V1B-I8)",
    "V1-I24": APPLIES,
    "V1-I25": APPLIES,
    "V1-I26": APPLIES + " (the v1b preflight adds one check and one in-training evaluation per method, V1B-I12)",
    "V1-I27": APPLIES + " (the smoke test reaches the TEST stage with the designed check values of V1B-I6)",
    "V1-I28": APPLIES + "; the command gpu-trial (segment T) is gated by the same approval (V1B-I2)",
    "V1-I29": APPLIES + " to the reload, evaluation and TEST look-aheads; the training-run term is V1B-I9",
    "V1-I30": APPLIES,
    "V1-I31": APPLIES + " (Z0's evaluation is its end-of-run evaluation, train.train_run event 'end')",
    "V1-I32": APPLIES,
    "V1-I33": "applies as the v1b protocol states it (14 adopts the conditions of V1-I33 and adds the cases (b) and "
              "(c); V1B-I16)",
    "V1-I34": "applies as the v1b protocol states it (10 step 2 adopts V1-I34 by name and adds the check; V1B-I12)",
    "V1-I35": "applies as the v1b protocol states it (10 step 11 adopts V1-I35 by name; the values are also recorded at "
              "step 10, V1B-I19)",
}

V1B_ENTRIES = (
    {"id": "V1B-I1", "status": "ACCEPTED（Review Gate 2026-12-05）", "where": "frozen.Frozen.pilot_commit, frozen.Frozen.pilot_frozen",
     "protocol": "v1b 记号: v1 条文中的“沿用 Pilot 第 x 节”“解释 Bn”照 v1 的记号读",
     "text": "The Pilot rules that v1 clauses kept by v1b refer to ('沿用 Pilot 第 x 节') are read at the Pilot freeze "
             "commit that the 记号 row of the v1 protocol (at the v1 freeze commit) names; the copied "
             "DATA_MANIFEST.json origin.pilot_protocol must name the same commit (ST12 otherwise).",
     "reason": "v1b names no Pilot commit itself and says the v1 clauses are read with v1's notation; the v1 记号 row is "
               "the only place that fixes it."},
    {"id": "V1B-I2", "status": "ACCEPTED（Review Gate 2026-12-05）",
     "where": "pipeline.this_machine, same_machine, trial_target, run_gpu_trial, run_gpu_trial_command, "
              "require_trial_machine, record.GPU_TRIAL_REL",
     "protocol": "v1b 10 step T (同一台机器; 输出写入 gpu_trial/; 换机器后的重做须有 Owner 的批准入库, 每次批准对应一次重做), "
                 "step 1 (“同一台机器”的判定: 两者都相同), 13 ST20, 16",
     "text": "'gpu_trial/' is metrix/e1-v1b/gpu_trial/ (the reported_values path). A machine is the pair (device full "
             "name from torch.cuda.get_device_name(0), host name from socket.gethostname()); two machines are the same "
             "when both are equal. The first trial writes gpu_trial/trial_record.json and gpu_trial/gpu_clock.json; "
             "the n-th redo writes gpu_trial/redo_<nn>/ (nn = n, two digits) and needs at least n pushed approvals of "
             "gpu_trial_redo (approvals.require_count). gpu-trial refuses (BLOCKED, no stop code, nothing written) on a "
             "machine that already has a trial record of any decision, and once a step 1 record is committed. Step 1 "
             "compares this machine with the last trial record whose decision is PASS. The command gpu-trial requires "
             "the pushed approval of gpu_rental like formal (V1-I28).",
     "reason": "The protocol fixes the identity rule and the approval count but not the paths of a redo's record or "
               "the host-name source."},
    {"id": "V1B-I3", "status": "ACCEPTED（Review Gate 2026-12-05）", "where": "errors.ProtocolStop, stops.st21, stops.st22, pipeline.run_formal, "
                                                 "pipeline.step9, gate.final_status_without_test",
     "protocol": "v1b 13 ST21, ST22 (最终状态 NOT_REACHED(由本行规定); TEST 不生成、不评测), 6.8 item 6; Review Gate "
                 "freeze ruling D2-1",
     "text": "A stop ST21 or ST22 carries the status NOT_REACHED (the only stops whose status is a final status). The "
             "run still makes step 9 (the selection freeze record with the stop code, final status NOT_REACHED and an "
             "empty TEST list, even when a method is comparable at 0.70, as Review Gate's ruling D2-1 states), then "
             "ends; the experiment record of steps 1-9 has the status NOT_REACHED; test-generate and test-evaluate "
             "refuse (testgate._records).",
     "reason": "ST21 and ST22 state the final status in their rows; the experiment record's status follows it."},
    {"id": "V1B-I4", "status": "ACCEPTED（Review Gate 2026-12-05）", "where": "pipeline.main_method, mark_not_run, iso.not_run_status, iso.ends_method",
     "protocol": "v1b 10 c, 6.8 item 2 (NOT_RUN: 触发的方法、种子与该种子在 t = 0.80 的原因; ST21 时另记停止码 ST21)",
     "text": "After each main run the program reads that run's checks alone: a seed NOT_REACHED at t = 0.80 (NEVER or "
             "OVERSHOOT) ends its method; the seeds not yet run are NOT_RUN with {trigger method, trigger seed, its "
             "reason at 0.80}. At ST21 the seeds of A and (unless EXCLUDED) L are NOT_RUN with the trigger being F's "
             "seed that ended F early (F not comparable at 0.80 implies such a seed), its reason, and the stop ST21.",
     "reason": "6.8 item 2 lists the fields but not the trigger of ST21's NOT_RUN seeds; F's early end is what makes "
               "F not comparable at 0.80."},
    {"id": "V1B-I5", "status": "ACCEPTED（Review Gate 2026-12-05）", "where": "pipeline.step7a, Run.train (record=False), train.STEP6_METHODS",
     "protocol": "v1b 6.9 (记录 results/l_selection_record.json; 不保存 checkpoint), 7.6 (MARGIN_RECORD 之后的训练), 13 ST15",
     "text": "The two L selection runs are training runs of step 6 or later: each needs the pushed MARGIN_RECORD (V1-I18). "
             "They have no record under results/runs/ (their checks, Scores, q0, stop step, status at 0.80 and "
             "accounting are in results/l_selection_record.json) and no checkpoint or full evaluation.",
     "reason": "6.9 names the selection record as their record; ST15 covers every training after MARGIN_RECORD."},
    {"id": "V1B-I6", "status": "ACCEPTED（Review Gate 2026-12-05）", "where": "synthetic.smoke_acquisition, pipeline.Run.acquisition_check, "
                                                 "pipeline.run_smoke",
     "protocol": "Task Order (E1-V1B) section 2 (冒烟：段 1→7 依次跑完，然后 TEST 生成与评测的拒绝路径；合成数据的 TEST 评测"
                 "与最终状态判定)",
     "text": "In the smoke test only, the check runs on the smoke model and its value is recorded as a_q_measured, and "
             "the a_q every decision reads is the designed exact value min(480, 6 q + c) / 480 (c = 0 F, 3 A, 6 L): "
             "every main seed and both L candidates REACH 0.70 and 0.80 without OVERSHOOT, so segments 1-7 and the TEST "
             "stage are reached. Every such record is labelled smoke; formal mode refuses designed values.",
     "reason": "A random small model learns no fact; without designed values every smoke method would end at 0.80 "
               "(NEVER) and the smoke run could not reach segments 5-7 or the TEST stage that the Task Order requires."},
    {"id": "V1B-I7", "status": "ACCEPTED（Review Gate 2026-12-05）", "where": "approvals.EVENT_TEST_DECLINED, termination.check (case b)",
     "protocol": "v1b 14 (b) (Owner 不批准 TEST 生成或 TEST 评测(该决定按第 16 节入库)), 16",
     "text": "The Owner's decision not to approve TEST is an approval file of event test_declined (the layout of "
             "approvals/TEMPLATE.md, pushed). With it pushed and no TEST record committed, the termination check "
             "lists every item of steps 10-12 as NOT_PRODUCED with the reason 'Owner 未批准 TEST' and the decision's "
             "path (PASS_EARLY_STOP when the rest holds).",
     "reason": "14 (b) requires the decision to be recorded by section 16 but names no event."},
    {"id": "V1B-I8", "status": "ACCEPTED（Review Gate 2026-12-05）", "where": "testgate.model_name, testgate.test_models, pipeline.checkpoint_of, "
                                                 "pipeline.test_result_content",
     "protocol": "v1b 10 step 11 (对 N、F@d0、S、Y 与 TEST 清单中的全部 checkpoint 做 TEST 评测), 9.5 (V1-I23)",
     "text": "The marker names a checkpoint '<run>@<step>': F@d0 'F_d0-seed<s>@330', S and Y '<S|Y>-seed<s>@<last "
             "step>' (their only checkpoint), an s_t checkpoint '<F|A|L>-seed<s>@<s_t>'. F@d0, S and Y have the parts "
             "qa, em; N qa, em, cb, d1, d2; an s_t checkpoint qa, em, d1, d2 (one model for every t it serves).",
     "reason": "V1-I23's names used dose indices, which v1b does not have."},
    {"id": "V1B-I9", "status": "ACCEPTED（Review Gate 2026-12-05）", "where": "pipeline.Run.run_seconds",
     "protocol": "v1b 10 (任何一步若会使累计时间超过 H, 按 ST7 停下), 12 (固定常数全部取上限), 13 ST7",
     "text": "The ST7 look-ahead of a training run is t_load + (the method's maximum steps) x t_<code> + (76 checks for "
             "a run with two-stage checks) x t_chk + (its full evaluations: 2 for a main run, 1 for F@d0, S, Y, Z0, P+; "
             "0 for the L selection) x (t_ev + t_save): the upper bounds of the frozen ST11 constants.",
     "reason": "The steps, checks and s_t of a run are known only as it runs; the upper bound never under-counts."},
    {"id": "V1B-I10", "status": "ACCEPTED（Review Gate 2026-12-05）", "where": "pipeline.run_gpu_trial",
     "protocol": "v1b 10 step T (判定: 任何异常或非有限值 …), 13 ST20",
     "text": "Every exception raised inside the trial after its target is fixed (data generation and hashes, loads, "
             "training with its finiteness checks, checks, forced save and evaluation, reload, the TEST code path, "
             "the time bound) is a problem of ST20: the trial record is still written, committed and pushed with the "
             "decision BLOCKED and the problems, then ST20 is raised. A refusal before the target is fixed (approval, "
             "same machine, a used --work) writes nothing.",
     "reason": "ST20 asks for a report to the Owner; the record is that report."},
    {"id": "V1B-I11", "status": "ACCEPTED（Review Gate 2026-12-05）", "where": "pipeline.TrialParts, run_gpu_trial; train.train_run (step_memory)",
     "protocol": "v1b 10 step T (记录: 每一部分 … 开始前 reset_peak_memory_stats …)",
     "text": "The parts are: one base load (the hash of N) and one per arm; every training step of every arm "
             "(train.train_run resets and reads the peaks around each step); every check; the forced save; the full DEV "
             "evaluation; the reload of the F trial checkpoint; the TEST-code-path evaluation. Data generation runs on "
             "the CPU and is not a part. The trial's GPU seconds are its own clock (gpu_trial/gpu_clock.json), opened "
             "before the first load and closed at the end.",
     "reason": "The protocol lists the parts; one base load per arm is the code path of a run."},
    {"id": "V1B-I12", "status": "ACCEPTED（Review Gate 2026-12-05）", "where": "pipeline.step2, preflight_probe; compute.preflight_memory_check",
     "protocol": "v1b 10 step 2 (另在 F、L、A 各自第 20 步之后各做一次学习量检查并计时, t_chk 取三者的最大值; 检查之后 … 做一次"
                 "完整 DEV 评测并记录显存), 12",
     "text": "t_chk of a method is the seconds of its check event as train.train_run runs it (the guarded event path: "
             "tensors released, cache emptied, eval and no_grad, the check, the stream and optimizer checks, train "
             "mode). The peaks are read in three windows: load and 20 steps, the check, the evaluation; a method's "
             "max_memory_reserved is the largest of the three.",
     "reason": "A formal check costs the whole event path; the memory bound of V1-I34 concerns the largest window."},
    {"id": "V1B-I13", "status": "ACCEPTED（Review Gate 2026-12-05）", "where": "pipeline.v1_equality",
     "protocol": "TARGET_SPACE.json reported_values (selection_freeze_record v1_equality: a_q at steps 30, 60, 90, 120, "
                 "180 (those reached) beside the v1 rerun dose-point Acq), v1b section V",
     "text": "For each main F and A run, a step of {30, 60, 90, 120, 180} is listed when the run made a check at it; "
             "its a_q is set beside the dose_points Acq of the same step in metrix/e1-v1/results/runs/<run>.json (the "
             "file's sha256 recorded) and 'equal' is exact equality. A step the run did not check is not listed.",
     "reason": "After q0 the fine checks fall on q0 + 3k and may miss these steps; 'those reached' is read as 'those "
               "checked'."},
    {"id": "V1B-I14", "status": "ACCEPTED（Review Gate 2026-12-05）", "where": "pipeline.g_d5, pipeline.d2c_record",
     "protocol": "v1b 7.5 G-D5 (主实验各种子在各 s_t 的 checkpoint, 同一 checkpoint 只计一次; F@d0; S; Y; P+), 7.1, 9.3 (D2c)",
     "text": "G-D5 uses every full DEV evaluation of those models (each main run's s_t evaluations, one per "
             "checkpoint; the end evaluations of F@d0, S, Y, P+), not Z0 and not the L selection. D2c is reported for "
             "every full DEV evaluation relative to N (Acc_c of N as well) and, per method and comparable t, at the s_t "
             "checkpoints with Delta D2c (gate.d2c_compare).",
     "reason": "The model list of 7.5 excludes Z0; the L selection makes no full evaluation."},
    {"id": "V1B-I15", "status": "ACCEPTED（Review Gate 2026-12-05）", "where": "pipeline (no results/details/ directory)",
     "protocol": "v1b 14 (逐单位值也写入入库的结果文件(results/runs/、results/l_selection_record.json、results/details/、"
                 "results/test_details/))",
     "text": "No separate results/details/ directory is written: the per-unit DEV values are in the record that "
             "reports their summary (runs/<run>.json, l_selection_record.json, n_dev_record.json, gate_d_record.json, "
             "gate0_record.json); TEST per-unit values are in results/test_details/.",
     "reason": "TARGET_SPACE.json reported_values names no file under results/details/; the list of 14 is read as the "
               "places allowed, not each one required."},
    {"id": "V1B-I16", "status": "ACCEPTED（Review Gate 2026-12-05）", "where": "termination.check, termination.early_stop",
     "protocol": "v1b 14 (提前结束 (a)(b)(c); NOT_PRODUCED; NOT_RUN), 10 g",
     "text": "A run with a method early end and TEST evaluated is case (c): PASS_EARLY_STOP with the NOT_RUN seeds "
             "listed (none when the method's last seed ended it; the early end is read from early_stop."
             "method_early_end of the selection freeze record and method_early_end of the experiment records' Actual). "
             "L EXCLUDED is not an early end: L's main runs are listed as EXCLUDED (not required, not NOT_RUN). "
             "The checks of case (a) treat ST21 and ST22 as stops with a code at step 9 (the selection freeze record "
             "exists; steps 10-12 NOT_PRODUCED).",
     "reason": "14 lists the three cases; EXCLUDED is a result of 6.9, not an end of a method."},
    {"id": "V1B-I17", "status": "ACCEPTED（Review Gate 2026-12-05）", "where": "train.run_length, mode.RunMode",
     "protocol": "Task Order (E1-V1B) section 2 (冒烟模型); V1-I12",
     "text": "In smoke mode the runs with checks (main runs, L selection, GPU trial) keep their protocol step bounds "
             "(S_max = 240, the trial's 12) and stop by their checks; only the pass-based runs use the smoke steps per "
             "pass.",
     "reason": "The two-stage schedule is defined on steps (15, 3, 240), not passes."},
    {"id": "V1B-I18", "status": "ACCEPTED（Review Gate 2026-12-05）", "where": "pipeline.step1, pipeline.require_trial_machine, Run.first_load",
     "protocol": "v1b 10 step 1 (设备全名的首次记录为本步写入 results/step1_record.json 的值, ST9; 不同 → 不执行本步)",
     "text": "Step 1 checks the machine before it begins (before its ST12 checks and before anything is written): a "
             "different machine stops the command with BLOCKED and no stop code, as a stop before step 1 (no step 1 "
             "record; the experiment record of steps 1-9 stays in <work>, nothing is committed), so the redo of step T "
             "and the formal run after it leave no stopped record in the repository. With the same machine, step 1 "
             "records the device full name in the device ledger (<work>/device_ledger.json) and in step1_record.json; "
             "every later load compares with it (ST9).",
     "reason": "'不执行本步' means step 1 does not begin: no step 1 record and no committed record of the stop (a "
               "committed stop without a stop code is not one of the cases of v1b 14 and would fail the termination "
               "check of the run that follows the redo); the ledger is v1's mechanism for ST9."},
    {"id": "V1B-I19", "status": "ACCEPTED（Review Gate 2026-12-05）", "where": "test_data.test_load_values, testgate.st10_record, "
                                                  "record.ADDED_FIELDS, record.test_load_problems, "
                                                  "termination.test_load_precheck_problems, synthetic.test_stage",
     "protocol": "TARGET_SPACE.json reported_values (st10_record.json: TEST memory pre-check values (V1-I35)), v1b 10 "
                 "steps 10, 11",
     "text": "test-generate computes the TEST memory pre-check values (evaluate.test_load_check, CPU, counts only) after "
             "writing the TEST files and records them in results/st10_record.json (test_load_precheck); it does not "
             "decide on them. test-evaluate computes them again before the TEST marker and stops there (V1-I35). "
             "test_load_precheck is a reported field of the ST10 record although the entry's field list names only "
             "counts, files, exclusions: the termination check requires it with the layout of test_load_values, and "
             "the smoke's synthetic TEST stage writes made-up values in that layout.",
     "reason": "The report list puts the values into the ST10 record, which step 10 writes before step 11 runs; its "
               "value names them, so a record without them lacks a reported value (data-auditor, work commit 2, "
               "round 1)."},
    {"id": "V1B-I20", "status": "ACCEPTED（Review Gate 2026-12-05）", "where": "pipeline.Run.clock_copies, end_segment, final_record",
     "protocol": "v1b 14 (复制为 results/gpu_clock.json 与 results/device_ledger.json 入库(最后一次使用 GPU 之后、终止前核对之前)); "
                 "Task Order (E1-V1B) 1.2 (j)",
     "text": "The two files are byte copies of the <work> files, committed with every segment end and with every "
             "experiment record (the last one after the last GPU use). In smoke mode they are labelled stand-ins.",
     "reason": "The Task Order asks for them in every segment-end commit; the protocol for the state after the last "
               "GPU use."},
    {"id": "V1B-I21", "status": "ACCEPTED（Review Gate 2026-12-05）", "where": "src/metrix/e1_v1b/check_leakage.py, leakage.main",
     "protocol": "SPLIT_MANIFEST.json leakage_checks.command (copied from v1; v1b section 0: its fields are v1 records)",
     "text": "The leakage command of v1b is python -m metrix.e1_v1b.check_leakage with the v1b manifest paths "
             "(metrix/e1-v1b/SPLIT_MANIFEST.json, DAMAGE_MANIFEST.json, byte for byte v1's); the module only delegates "
             "to metrix_e1v1b.leakage. The command named by the copied manifest (metrix.e1_v1.check_leakage) is v1's "
             "code and is not run by v1b.",
     "reason": "The copied manifest cannot be changed; v1b runs its own copy of the checks."},
)

ENTRIES = tuple(dict(e, source=V1_SOURCE, v1b=V1B_APPLICABILITY[e["id"]]) for e in V1_ENTRIES) + V1B_ENTRIES


def pending():
    return [e["id"] for e in ENTRIES if e.get("status", PENDING) == PENDING]


def pending_problem():
    """None when every entry is ruled, else the reason naming the open ids (used by every TEST path)."""
    open_ids = pending()
    if open_ids:
        return "interpretations not yet ruled by Review Gate: %s" % ", ".join(open_ids)
    return None


def as_records():
    """Every entry, for the environment block of the records (record.py)."""
    return [dict(e) for e in ENTRIES]
