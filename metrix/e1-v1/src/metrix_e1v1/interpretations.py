"""Points where protocol v1 leaves a choice that the code has to make (Implementation Task Order V1.0 section 2).

The Pilot interpretations B1-B25 apply as protocol text where protocol section 0 ("Pilot 解释的适用") says so; they are
not repeated here. New readings of the E1-V1 protocol are registered as V1-I<n> and go to Review Gate once per stage.
V1-I1 to V1-I6 (stage A) were accepted by Review Gate on 2026-11-29 (ruling on stage A, item 1; scope E1-V1 until its
end; tasks/IMPL_B_OWNER_MESSAGE.md). V1-I7 onwards (stage B) are PENDING_REVIEW_GATE (Owner's stage B message, item
8) and are listed in reports/impl/IMPL_B_REPORT.md. None of them changes a threshold, an arm, a metric or a step.
While any entry is PENDING, every TEST path refuses (pending_problem(); leakage.verify_authorization), as in the Pilot.
"""
PENDING = "PENDING_REVIEW_GATE"
# Review Gate ruling on stage A, 2026-11-29, item 1 (scope: E1-V1 until its end; tasks/IMPL_B_OWNER_MESSAGE.md).
ACCEPTED_A = "ACCEPTED（Review Gate 2026-11-29）"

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
             "JST = UTC + 9 h; the original text between two '=====' lines)."},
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
    # ------------------------------------------------------------------------------------- stage B (PENDING)
    {"id": "V1-I7", "status": PENDING, "stage": "B", "where": "approvals.parse, approvals.NO_CONDITION",
     "protocol": "16; Review Gate ruling on stage A (2026-11-29) item 5",
     "text": "The row 条件 is required in every approval file and must agree with the conditions block: its value is "
             "exactly '无' if and only if the file has no approval-conditions block. A conditional approval whose row "
             "says 无, or an approval without a block whose row states a condition, is refused (a condition that code "
             "does not judge would otherwise be ignored)."},
    {"id": "V1-I8", "status": PENDING, "stage": "B", "where": "contract._compute (device_prefix, device_min_gib)",
     "protocol": "0 (设备全名规则、GPU 检查沿用 Pilot 第 0、7 节), 13 (ST8 原样适用)",
     "text": "The GPU check of ST8 is the sentence of the E1-PILOT SEARCH_SPACE.json training_contract.hardware.check, "
             "read with git cat-file from the Pilot freeze commit named by DOSE_SPACE.json origin.pilot_protocol "
             "(device name starts with 'NVIDIA A100' and total memory >= 79 * 2**30 bytes), as the Pilot manifests of "
             "V1-I3 are read; the V1 DOSE_SPACE.json names the GPU (compared) and the device-name rule of Pilot "
             "section 7 (ST9)."},
    {"id": "V1-I9", "status": PENDING, "stage": "B", "where": "iso.interpolate",
     "protocol": "6.4 rules 2a and 3",
     "text": "Per-unit floats (window d, item e) are interpolated as float(1 - w) * v_lo + float(w) * v_hi: both "
             "weights are the exact rationals 1 - w and w converted to IEEE doubles ('与 w 相乘时用 float(w)'); "
             "per-fact scores are interpolated exactly. The termination check compares floats within 1e-12, so the "
             "alternative 1.0 - float(w) gives the same verdicts."},
    {"id": "V1-I10", "status": PENDING, "stage": "B", "where": "stats.spearman",
     "protocol": "7.5 G-D5 (Spearman 秩相关)",
     "text": "Spearman's rank correlation is the Pearson correlation of the average ranks (tied values share the mean "
             "of their positions); it is reported as null when one rank vector is constant."},
    {"id": "V1-I11", "status": PENDING, "stage": "B", "where": "train.save_checkpoint, train.reload_checkpoint",
     "protocol": "6.7 (L 只保存适配器参数与所用 base 的 state_sha256), 6.8, 9.5 (B25)",
     "text": "The state_sha256 of an L checkpoint (freeze record, TEST marker) is B25 over the whole LoRA-wrapped "
             "model (base and adapter tensors); the file holds only the adapter tensors and the base state_sha256; "
             "the record also gives the adapter's own hash. Reloading rebuilds the base, checks its state_sha256 "
             "against the stored one, applies LoRA as in training and loads exactly the adapter keys."},
    {"id": "V1-I12", "status": PENDING, "stage": "B", "where": "train.train_run, mode.RunMode",
     "protocol": "Implementation Task Order section 7 (缩减每遍的步数); protocol 11 (warmup = 第 1 遍)",
     "text": "Smoke mode with n steps per pass trains each pass on the first n x batch rows of the corpus (the B3 "
             "permutation of those rows) and warms up over the first pass (n steps), keeping 'warmup = pass 1' of "
             "protocol 11; formal and preflight modes use the contract's 30 steps and all rows."},
    {"id": "V1-I13", "status": PENDING, "stage": "B", "where": "train.train_run, train.accounting",
     "protocol": "11 (每个剂量点记录累计的…wall-clock)",
     "text": "The cumulative training wall-clock of a dose point excludes the dose-point evaluations; the seconds of "
             "each evaluation are recorded with its dose point."},
    {"id": "V1-I14", "status": PENDING, "stage": "B", "where": "gate_d.judge",
     "protocol": "7.5 (Gate D 通过 / 不通过; D2_NOT_QUALIFIED), 9.6",
     "text": "The Gate D record states gate_d_status PASS or PIPELINE_NOT_QUALIFIED (section 9.6 words; NOT_TESTED "
             "in smoke mode), the D2 status QUALIFIED or D2_NOT_QUALIFIED when Gate D passes, and the reasons: "
             "IMPLEMENTATION_FAIL when G-D1 or G-D4 fails, and the text of every failed D1 condition of G-D2 / G-D3."},
    {"id": "V1-I15", "status": PENDING, "stage": "B", "where": "gate_d.parameter_equality",
     "protocol": "7.5 G-D1 (每个参数张量…torch.equal)",
     "text": "G-D1 compares every tensor of the state dict (the parameters and the persistent buffers), with equal "
             "names, dtypes and shapes and torch.equal values; this includes every parameter tensor."},
    {"id": "V1-I16", "status": PENDING, "stage": "B", "where": "contract._compute (disk_min_bytes)",
     "protocol": "13 ST18 (2 × 6.88 GB)",
     "text": "GB in ST18 is 10^9 bytes: 6.88 GB is a float32 checkpoint of the 1.72e9-parameter model "
             "(1.72e9 x 4 bytes); the bound is 2 x 6.88e9 bytes of free disk."},
    {"id": "V1-I17", "status": PENDING, "stage": "B", "where": "iso.freeze_content",
     "protocol": "6.4 rule 4, 6.5 (对每个可比较的 (X, t)), 6.8 (TEST 要评测的全部 checkpoint 清单), 9.3",
     "text": "The TEST checkpoint list of the selection freeze record holds the two bracket checkpoints of every seed "
             "of every (method, t) that is comparable (all 3 seeds bracketed). When a method is NOT_REACHED at t, the "
             "checkpoints of its bracketed seeds are not evaluated on TEST: by rule 4 the method takes part in no "
             "comparison at t, and 6.5 matches only comparable (X, t). TEST is evaluated once, so this cannot be "
             "extended afterwards (code-reviewer round 1 of stage B, MAJOR 3)."},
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
