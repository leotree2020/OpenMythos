"""Points where protocol v1 leaves a choice that the code has to make (Implementation Task Order V1.0 section 2).

The Pilot interpretations B1-B25 apply as protocol text where protocol section 0 ("Pilot 解释的适用") says so; they are
not repeated here. New readings of the E1-V1 protocol are registered as V1-I<n> and go to Review Gate once per stage.
V1-I1 to V1-I6 (stage A) were accepted by Review Gate on 2026-11-29 (ruling on stage A, item 1; scope E1-V1 until its
end; tasks/IMPL_B_OWNER_MESSAGE.md). V1-I7 to V1-I24 (stage B) were accepted by Review Gate on 2026-11-29 (ruling on
stage B, item 1; scope E1-V1 until its end; tasks/IMPL_C_OWNER_MESSAGE.md); V1-I25 is the reading IB-37 that the same
ruling (item 4) registered and accepted. V1-I26 to V1-I32 (stage C) were accepted by Review Gate on 2026-11-29 (ruling
on stage C, item 1; scope E1-V1 until its end; tasks/IMPL_C2_OWNER_MESSAGE.md), with the texts of V1-I1, V1-I23, V1-I30
and V1-I32 amended as the ruling prescribes (items 1 and 2); V1-I33 is the reading of the early stop that the same
ruling (item 4, IC-74; not covered by the protocol) registered and accepted. V1-I34 and V1-I35 (stage D, after the
first formal run was aborted by a CUDA out-of-memory crash) are the readings that the Review Gate ruling of 2026-12-02
(items 4 and 5; scope E1-V1 until its end; tasks/IMPL_D_OWNER_MESSAGE.md) registered and accepted. None of them changes
a threshold, an arm, a metric or a step. While any entry is PENDING, every TEST path refuses (pending_problem();
leakage.verify_authorization), as in the Pilot.
"""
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

ENTRIES = (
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
