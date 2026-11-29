"""Points where protocol v1 leaves a choice that the code has to make (Implementation Task Order V1.0 section 2).

The Pilot interpretations B1-B25 apply as protocol text where protocol section 0 ("Pilot 解释的适用") says so; they are
not repeated here. New readings of the E1-V1 protocol are registered as V1-I<n> with status PENDING_REVIEW_GATE and go
to Review Gate once per stage (reports/impl/IMPL_A_REPORT.md lists the stage A entries). None of them changes a
threshold, an arm, a metric or a step. While any entry is PENDING, every TEST path refuses (pending_problem();
leakage.verify_authorization), as in the Pilot.
"""
PENDING = "PENDING_REVIEW_GATE"

ENTRIES = (
    {"id": "V1-I1", "status": PENDING, "stage": "A", "where": "approvals.require, approvals.pushed_bytes, errors.ApprovalRefused",
     "protocol": "16 (批准入库), 13 (ST16)",
     "text": "An approval counts as '写入 approvals/ 并提交、推送' when the file approvals/<序号>_<事件>.md is in the latest "
             "commit of the remote E1-V1 branch (git fetch at the time of the check) and the same blob is in HEAD and "
             "in the working tree. A gated action whose approval is missing, unpushed or malformed is refused before it "
             "runs, with the status BLOCKED and no stop code: ST16 is the event 'the action executed without the "
             "approval', IMPLEMENTATION_FAIL by protocol 9.6 and 13, which the refusal prevents, so the refusal is not "
             "labelled ST16. When several pushed files approve the same event, all must be valid and the highest 序号 "
             "is used. The layout of a file is approvals/TEMPLATE.md (rows 序号, 事件, 收到时间(UTC), 收到时间(JST) with "
             "JST = UTC + 9 h; the original text between two '=====' lines)."},
    {"id": "V1-I2", "status": PENDING, "stage": "A", "where": "approvals.parse, approvals.CONDITION_KINDS",
     "protocol": "16 (有条件的批准须在执行之前入库,并写明条件如何判定)",
     "text": "The conditions of a conditional approval are written as a JSON list in a fenced block 'approval-conditions' "
             "before the original text. Each condition is one of a closed set of kinds judged by code on the files of "
             "the latest commit of the remote branch: file_pushed (the file is pushed) and json_equals (a field of a "
             "pushed JSON file equals a value). A condition of another form refuses the approval. The Executor "
             "translates the Owner's wording into these kinds; the original wording stays in the file."},
    {"id": "V1-I3", "status": PENDING, "stage": "A",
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
    {"id": "V1-I4", "status": PENDING, "stage": "A", "where": "leakage.run_gate0, leakage._damage_checks",
     "protocol": "3 (L6, L8; 时机)",
     "text": "L6 and L8 are counted for D1 and D2 separately also in the DEV part (the protocol states the separate counts "
             "for the TEST part; the DEV column of the protocol table gives 'D1 DEV 0,D2 DEV 0'); each count must be within "
             "the limit. L6 for D2 uses the prompt p; the report-only Qwen token-id 13-grams are given for D1 only (a D2 "
             "item stores no ids: the ids fed to the model are those of chat(p) + 'The answer is')."},
    {"id": "V1-I5", "status": PENDING, "stage": "A", "where": "leakage.V1StringMatcher",
     "protocol": "3 (L8), 7.2 (exclusion)",
     "text": "L8 matching: the text and the 640 V1 strings are lowercased with Python str.lower(); a string matches at a "
             "position of the lowercased text whose preceding and following characters (in the lowercased text) are not "
             "in [a-z0-9] or are the text boundary; a unit counts once however many strings or positions match (the "
             "reference implementation reports/authoring/v1_data_check.py, whole_word_hits)."},
    {"id": "V1-I6", "status": PENDING, "stage": "A", "where": "frozen.check_library_versions, requirements.lock",
     "protocol": "0 (库版本), DATA_MANIFEST.json model.libraries",
     "text": "The entry 'lock' of DATA_MANIFEST.json model.libraries is not a library: it names the lock file whose "
             "versions the protocol adopts (metrix/e1-pilot/requirements.lock). Only torch and transformers are compared "
             "with the installed distributions (ST8); metrix/e1-v1/requirements.lock has exactly the requirement lines of "
             "the Pilot lock (tests/test_environment.py) and its own header."},
)


def pending():
    return [e["id"] for e in ENTRIES if e.get("status", PENDING) == PENDING]


def pending_problem():
    """None when every entry is ruled, else the reason naming the open ids (used by every TEST path)."""
    open_ids = pending()
    if open_ids:
        return "interpretations not yet ruled by Review Gate: %s" % ", ".join(open_ids)
    return None
