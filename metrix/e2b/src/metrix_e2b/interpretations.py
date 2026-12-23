"""Points where the protocol leaves a choice that the code has to make: the v1 and v1b readings carried into E2 and the
new readings of the E2 implementation (the Owner's implementation task, part C2 and C7).

V1_ENTRIES and V1B_ENTRIES are those of interpretations_v1b.py (the v1b module, byte for byte as at
metrix/e1-v1b/src/metrix_e1v1b/interpretations.py, commit b76a77d): their text, status and source of acceptance are
unchanged. E2_APPLICABILITY states for each of them whether it still applies to the E2 implementation and, where not,
why (as entries: "e2"). An entry that applies keeps its ACCEPTED status (part C2: "仍适用的保持 ACCEPTED"); an entry that
does not apply keeps its status as a historical record and carries the reason, and no code path relies on it.

E2_ENTRIES are the new readings E2-I<n> of this implementation (原文 = "protocol", 读法 = "text", 理由 = "reason", 影响的
代码位置 = "where"). None changes a number, an arm, a metric, a threshold or a step of the protocol. While any entry is
PENDING, both TEST commands refuse (pending_problem(); testgate.authorize, testgate.verify,
leakage.verify_authorization), as in the Pilot, v1 and v1b (part C7). A reading that contradicts the protocol is not an
interpretation: the implementation stops and reports (part C7).

Review Gate ruled on E2-I1 to E2-I13 on 2026-12-06 (JST), approved by the Owner (E2_RULING: the status, the time of the
ruling, who ruled and the source, the Owner message of the implementation-ruling patch kept verbatim in
metrix/e2/tasks/E2_IMPL_RULING_OWNER_MESSAGE.md): A1 E2-I1, I2, I3, I5, I6, I8, I9, I10, I11, I12, I13 ACCEPTED with
their text unchanged; A2 E2-I4 ACCEPTED with its text rewritten after the code (Z's look-ahead holds 2 x t_reload; the
code unchanged); A3 E2-I7 ACCEPTED with reading (a) (the ST10 of a D1 TEST domain with fewer than 60 kept windows also
writes, commits and pushes results/st10_record.json with only the stop and the per-domain values; a second TEST
generation is then refused). Each entry carries its item in "ruling".

New module (SUBMISSION_NOTE.md); the v1b module is kept under the name interpretations_v1b.py.

E2B (the Owner's three-in-one message, part C3, metrix/e2b/approvals/01_implementation_task_order.md): copied from
metrix/e2/src/metrix_e2/interpretations.py (commit 45a0c52); everything above is E2's and unchanged (V1_ENTRIES,
V1B_ENTRIES, E2_APPLICABILITY, E2_ENTRIES with their texts, statuses and rulings). E2B_APPLICABILITY states for every
v1, v1b and E2 reading whether it still applies to the E2B implementation (the field "e2b"): a reading that applies is
carried with its ACCEPTED status ("仍适用的逐条带入并保留 ACCEPTED"); one that does not apply as written keeps its status as
a historical record, carries the reason and names the E2B entry that replaces it, and no code path relies on it.
E2B_ENTRIES are the new readings E2B-I<n> of this implementation, status PENDING until the Review Gate rules; while any
is PENDING both TEST commands refuse (pending_problem; part C3). None changes a number, an arm, a metric, a threshold or
a step of the E2B protocol.

Review Gate ruled on E2B-I1 to E2B-I6 on 2026-12-08 (JST), approved by the Owner (E2B_RULING: the status, the time of
the ruling, who ruled and the source, the Owner message of the E2B implementation-ruling patch kept verbatim in
metrix/e2b/tasks/E2B_IMPL_RULING_OWNER_MESSAGE.md): A1 E2B-I1, I2, I3, I4, I5, I6 ACCEPTED with their text unchanged;
A2 IM-4 (an assertion t_coarse <= 6 x t_fine) not added, the code unchanged, the reason recorded in E2B-I2's ruling.
Each E2B entry carries its item in "ruling".
"""
from . import interpretations_v1b as V1B

PENDING = V1B.PENDING
# Review Gate ruling of 2026-12-06 (JST) on E2-I1 to E2-I13, approved by the Owner (module docstring; Owner message
# metrix/e2/tasks/E2_IMPL_RULING_OWNER_MESSAGE.md, part A): the status of every E2 entry and the record of the ruling.
ACCEPTED_E2 = "ACCEPTED（Review Gate 2026-12-06）"
E2_RULING_SOURCE = "metrix/e2/tasks/E2_IMPL_RULING_OWNER_MESSAGE.md"


def _ruling(item):
    """The record of the ruling on an E2 entry: the time (2026-12-06 JST), who ruled, the source and the item of part A."""
    return {"time": "2026-12-06 JST", "by": "Review Gate (approved by the Owner)", "source": E2_RULING_SOURCE,
            "item": "part A item %s" % item}


APPLIES = "applies"
NOT_APPLICABLE = "not applicable"
V1_SOURCE = V1B.V1_SOURCE
V1B_SOURCE = ("metrix/e1-v1b/src/metrix_e1v1b/interpretations.py at commit b76a77d (v1b implementation; accepted by the "
              "Review Gate ruling of 2026-12-05 named in each entry's status)")

# Part C2: for every V1 and V1B reading, whether it still applies to E2; where not, why.
E2_APPLICABILITY = {
    "V1-I1": APPLIES + " (E2 16 keeps v1b 16; the branch is E2's metrix-e2, the files are metrix/e2/approvals/)",
    "V1-I2": APPLIES,
    "V1-I3": APPLIES + " (E2 2.1 change 3 regenerates the Pilot facts by v1 2.2; their hash is E2 DATA_MANIFEST.json "
                       "name_generation.preseed; the auxiliary file pilot_facts.jsonl is checked at every step)",
    "V1-I4": APPLIES + " (E2 3: L6 and L8 counted for D1 and D2 separately on DEV and on TEST)",
    "V1-I5": APPLIES + " (E2 3 L8: the 640 E2 strings; also the D1 TEST exclusion of E2 4.2)",
    "V1-I6": APPLIES + " (E2 0 keeps the v1b lock: metrix/e1-v1b/requirements.lock, a byte copy of v1's)",
    "V1-I7": APPLIES,
    "V1-I8": APPLIES + " with the v1b files (V1B-I1) in place of DOSE_SPACE.json; the GPU name rule and the device-name "
                       "rule of v1b 12 (E2 13 keeps them)",
    "V1-I9": NOT_APPLICABLE + ": E2 has no interpolation (no iso points; each stage stops at its first check with "
                              "a >= 0.80, E2 6.3)",
    "V1-I10": NOT_APPLICABLE + ": E2 has no Gate D and no G-D5 (E2 4.1: damage is secondary, report only)",
    "V1-I11": NOT_APPLICABLE + ": E2 has no L (no LoRA checkpoints)",
    "V1-I12": NOT_APPLICABLE + ": E2 has no pass-based run (every stage trains in steps of a stream; smoke keeps the "
                               "protocol steps, E2-I1)",
    "V1-I13": APPLIES + " with 'dose point' read as 'check or stop event': the training wall-clock of a stage "
                        "excludes the seconds of its checks, saves and evaluations, which are recorded with each event "
                        "(train.train_stage, event_seconds; E2 10.5 lists them separately)",
    "V1-I14": NOT_APPLICABLE + ": E2 has no Gate D",
    "V1-I15": APPLIES + " to E2 8 Z (i) (every tensor of the state dict, torch.equal; train.tensors_equal)",
    "V1-I16": APPLIES + " (E2 13 keeps ST18 of v1b)",
    "V1-I17": NOT_APPLICABLE + ": E2 9 states the TEST list itself (N, RAG, the F stage-1 checkpoints, the end "
                               "checkpoints of the comparable arms, A's stage-1 checkpoints when A-seq is comparable)",
    "V1-I18": NOT_APPLICABLE + ": E2 has no MARGIN_RECORD (ST15 does not apply, E2 11.2)",
    "V1-I19": APPLIES,
    "V1-I20": NOT_APPLICABLE + ": E2 has no G-D1 / G-D4 (Z's conditions are E2 8 (i) (ii), read by E2-I6)",
    "V1-I21": NOT_APPLICABLE + ": E2 11.3 item 3 states the rule itself (at least one primary comparison with a word "
                               "-> PASS; a NOT_REACHED or MATCH_FAILED comparison has no word)",
    "V1-I22": NOT_APPLICABLE + ": E2 has no Gate 0 or Gate D record; the TEST authorization needs the pushed "
                               "selection freeze record without a stop code and with a non-empty TEST list and the "
                               "pushed approval of test_generation (E2-I8)",
    "V1-I23": APPLIES + " with the E2 model set and names (E2-I3, E2-I8)",
    "V1-I24": APPLIES + " (results/st10_record.json counts; the data-auditor's metrix/e2/audit/st10_test_counts.json)",
    "V1-I25": NOT_APPLICABLE + ": E2 10.2 states the 98.75% intervals of its primary family itself",
    "V1-I26": APPLIES + " to F and A (E2 12 step 2: F and A each the first 20 steps of stage 1; V1B-I12)",
    "V1-I27": APPLIES + " (the smoke test reaches the TEST stage with the designed check values of E2-I1)",
    "V1-I28": APPLIES + " (the commands formal and gpu-trial; approvals gpu_rental and plan_change)",
    "V1-I29": APPLIES + " to the reload, evaluation and TEST look-aheads; the training term is E2-I4",
    "V1-I30": APPLIES + " (results/test_details/<model>.json; RAG adds the 4 retrieved library indices per question, "
                        "E2 14)",
    "V1-I31": NOT_APPLICABLE + ": E2 has no Z0; Z is read by E2-I6",
    "V1-I32": APPLIES,
    "V1-I33": APPLIES + " as v1b 14 states it (E2 14 keeps it; E2-I11)",
    "V1-I34": APPLIES + " as v1b 10 step 2 states it, with F and A (E2 12 step 2)",
    "V1-I35": APPLIES + " (E2 12 TEST step 11; the values are also recorded at step 10, V1B-I19)",
    "V1B-I1": APPLIES + " (the Pilot rules that the v1 clauses kept by v1b, and so by E2, refer to)",
    "V1B-I2": APPLIES + " with the E2 path metrix/e2/gpu_trial/ (E2 12 segment T keeps v1b 10 step T)",
    "V1B-I3": NOT_APPLICABLE + ": E2 has no ST21 / ST22; its stops with a final status are ST23, ST25, ST26 (E2-I5)",
    "V1B-I4": NOT_APPLICABLE + ": E2 6.3 states the early end within an arm itself (E2-I5)",
    "V1B-I5": NOT_APPLICABLE + ": E2 has no L selection",
    "V1B-I6": NOT_APPLICABLE + ": replaced by E2-I1 (E2's checks are Acq1 and Acq2 of each stage)",
    "V1B-I7": APPLIES + " (approval event test_declined; termination check case (b))",
    "V1B-I8": NOT_APPLICABLE + ": replaced by E2-I3 (E2's runs and checkpoints)",
    "V1B-I9": NOT_APPLICABLE + ": replaced by E2-I4 (E2's stages and their S_max)",
    "V1B-I10": APPLIES,
    "V1B-I11": APPLIES + " with E2's trial parts (E2 12 segment T; E2-I10)",
    "V1B-I12": APPLIES + " with F and A (E2 12 step 2: t_chk the larger of the two)",
    "V1B-I13": NOT_APPLICABLE + ": E2 reports no comparison with the v1 rerun",
    "V1B-I14": NOT_APPLICABLE + ": E2 has no G-D5; D2c is reported for every full evaluation (E2 9, 10.4)",
    "V1B-I15": APPLIES + " (no results/details/ directory: DEV per-unit values are in the record that reports their "
                         "summary: runs/<run>.json, n_dev_record.json, rag_dev_record.json)",
    "V1B-I16": APPLIES + " with E2's cases (E2 14: (a) ST23-ST27 and the other stops, (c) the early end within an "
                         "arm of E2 6.3; E2-I11)",
    "V1B-I17": NOT_APPLICABLE + ": E2 has no passes; every stage keeps its S_max and check schedule in smoke mode",
    "V1B-I18": APPLIES,
    "V1B-I19": APPLIES + " (st10_record.json field test_load; ARM_SPACE.json reported_values[7] names it)",
    "V1B-I20": APPLIES,
    "V1B-I21": NOT_APPLICABLE + ": E2's leakage checks run inside the steps (leakage.run_dev_part, run_test_part; "
                                "python -m metrix_e2b.leakage); E2's SPLIT_MANIFEST.json names no other command",
}

E2_ENTRIES = (
    {"id": "E2-I1", "status": ACCEPTED_E2, "ruling": _ruling("1"), "where": "synthetic.Designed, pipeline.Run.acquisition_check, pipeline.run_smoke",
     "protocol": "实现任务 C5(冒烟跑通 T、1–8);E2 6.2、6.3",
     "text": "In the smoke test only, each check runs on the smoke model and its Acq1 and Acq2 are recorded as "
             "acq1_measured and acq2_measured; the values every decision reads are designed exact values n / 240 "
             "(synthetic.Designed: stage 1 of F 4q + 64, of A 4q + 70; the stage 2 of F-seq Acq2 40 + 8q, of F-rep4 "
             "40 + 6q, of F-rep1 40 + 7q, of A-seq 40 + 8q; F-cons stage 3 Acq1 133 + 5q; the non-target value of each "
             "stage falls as forgetting does), so that every stage REACHES 0.80 without OVERSHOOT, ST25 does not "
             "trigger, every arm is comparable and segments 1-8 and the TEST stage are reached. Z's equality (E2 8 "
             "(ii)) always compares the measured candidate scores. The scenario tests set other designed values "
             "(NEVER, OVERSHOOT, 0 steps, NO_FORGETTING). The start value a_0 of a stage 1 (E2 6.2: N's Acq1) is in the "
             "smoke the designed value at q = 0 (64 / 240 for F, 70 / 240 for A), N's measured Acq1 recorded beside "
             "it; a_0 of stages 2 and 3 is read from the designed check values as E2 6.2 states. Every such record is "
             "labelled smoke; formal mode refuses designed values.",
     "reason": "A random small model learns no fact: without designed values every smoke stage would be NEVER and "
               "the smoke could not reach segments 3-8 or the TEST stage the task requires."},
    {"id": "E2-I2", "status": ACCEPTED_E2, "ruling": _ruling("1"), "where": "train.CheckSchedule, pipeline.Run.stage, pipeline.Run.stage1_a0, pipeline.Run.start_entry",
     "protocol": "E2 6.1 (每次检查对 480 个 learned DEV 问句打分一次,同时得到 Acq1 与 Acq2), 6.2 (a_0)",
     "text": "A check scores the 480 learned DEV questions once (evaluate.acquisition_check) and gives Acq1 and Acq2 "
             "as exact Fractions (Score per fact, Acc = mean Score over the batch's 120 facts) and the Score of the 240 "
             "learned facts; the record keeps per check the stage, q, Acq1, Acq2 and the 240 Scores. a_0 is read from "
             "the record named by E2 6.2: stage 1 N's Acq1 of step 3, stage 2 the same seed's stage-1 stop check's "
             "Acq2, stage 3 the same seed's F-seq stop check's Acq1 (the start checkpoint has the parameters of those "
             "checks: E2, E3). In stage 1 a_0 >= 1/2 makes the stage check every 3 steps from step 3. A stage 1 "
             "with a_0 >= 4/5 (E2 6.2: 0 steps by 6.3 item 5) is refused as an implementation failure "
             "(pipeline.Run.stage): once PN holds it cannot occur (ST2 stops first; code-reviewer work commit 1, "
             "round 1).",
     "reason": "The protocol names the values; the record that holds them is the implementation's."},
    {"id": "E2-I3", "status": ACCEPTED_E2, "ruling": _ruling("1"), "where": "pipeline.run_name, train.checkpoint_name, testgate.model_name, testgate.test_models",
     "protocol": "E2 5.2 (每个 (做法, 种子) 一条记录), 7, 9 (TEST 清单写明运行名、做法、种子、阶段、停止步与 state_sha256)",
     "text": "Run records results/runs/<run>.json: F-stage1-<seed>, Z-<seed>, F-seq-<seed>, F-rep4-<seed>, "
             "F-rep1-<seed>, F-cons-<seed> (its stage 3; its stage 2 is F-seq's record, referenced), A-stage1-<seed>, "
             "A-seq-<seed> (its stage 2; its stage 1 is A-stage1's record, referenced). A checkpoint is named "
             "'<run>@<step>' (marker and TEST list). F-cons's stage 3 with 0 steps (a_0 >= 0.80, E2 6.3 item 5) has no "
             "checkpoint of its own: its end is F-seq's end checkpoint, and the TEST list names that checkpoint once "
             "(as F-seq-<seed>@<step>) with F-cons-<seed> among its aliases; TEST evaluates it once and both arms "
             "read that evaluation. RAG has the marker name 'RAG' and N's state_sha256 (the same weights; evaluated "
             "with the RAG prompt, part qa only); it is the one name allowed to share a hash.",
     "reason": "The protocol fixes what is recorded; the names, and how an end that is a start is listed, are the "
               "implementation's."},
    {"id": "E2-I4", "status": ACCEPTED_E2, "ruling": _ruling("2"), "where": "pipeline.Run.stage_seconds, pipeline.Run.eval_seconds",
     "protocol": "E2 13 (公式;上限), 11.2 ST7 (沿用 v1b:任何一步若会使累计时间超过 H,按 ST7 停下)",
     "text": "The ST7 look-ahead of a stage is t_load per model loaded (the base; arm A 2: the model and N's "
             "frozen copy, as n_load of E2 13 counts them) + t_reload per checkpoint reloaded (a stage that starts "
             "from a checkpoint: 1; Z: 2 x t_reload, its start and the reload of the stage-1 checkpoint for (i)) + "
             "S_max x t_<F or A> + (the stage's upper count of checks: S_max / 3; Z 3) x t_chk + (t_save + t_ev) (none "
             "for Z), with the preflight's measured values: the upper-bound reading of E2 13. An evaluation outside a "
             "stage (N, RAG, a TEST model) is looked ahead as its factor x t_ev (TEST 1.26, RAG kappa on DEV and 1.5 x "
             "kappa on TEST) plus its loads.",
     "reason": "The steps and checks of a stage are known only as it runs; the upper bound never under-counts."},
    {"id": "E2-I5", "status": ACCEPTED_E2, "ruling": _ruling("1"), "where": "pipeline.segments_1_to_8, pipeline.segment2, segment3, segment_arm, segment7, step9, pipeline.Run.mark_not_run, pipeline.Run.arm_early_end, pipeline.arm_statuses",
     "protocol": "E2 6.3 (做法内提前结束;NOT_RUN 写明触发的种子、阶段与原因), 11.2 (ST23, ST25, ST26), 12",
     "text": "After each seed of an arm the program reads that seed's stage outcomes alone. A seed NEVER or OVERSHOOT in "
             "a stage of an arm ends the arm: its seeds not yet run are NOT_RUN with {trigger seed, stage, reason}. "
             "A-seq: a seed whose A stage 1 is not REACHED has its stage 2 NOT_RUN with that trigger, and A-seq's later "
             "seeds are NOT_RUN. F-cons needs F-seq's end checkpoints: it runs only when F-seq is comparable (otherwise "
             "ST26 stopped the run). ST23 (F stage 1 of a seed not REACHED) stops at once: that seed's Z, the later "
             "seeds and segments 3-7 are NOT_RUN with the trigger and the stop code; ST26 likewise for F-seq; ST25 is "
             "judged at the end of segment 3 and stops before segment 4. Every stop of ST23-ST27 still writes the "
             "selection freeze record (segment 8) with an empty TEST list and the stop, its trigger and its final "
             "status (ST24, ST27: IMPLEMENTATION_FAIL); the experiment record of steps 1-9 names the step the stop "
             "happened in (4, 5 or 8a; V1-I33), not step 9.",
     "reason": "E2 6.3 lists the fields of a NOT_RUN entry but not which seeds and stages a stop leaves NOT_RUN."},
    {"id": "E2-I6", "status": ACCEPTED_E2, "ruling": _ruling("1"), "where": "pipeline.Run.z_run, pipeline.z_compare",
     "protocol": "E2 8 Z (i)(ii), 7 E4, 11.2 ST24",
     "text": "Z (i): the trained Z model and the stage-1 checkpoint reloaded from disk (its state_sha256 checked, E2) "
             "compared tensor by tensor with torch.equal (every tensor of the state dict). Z (ii): at each of Z's three "
             "checks, the four FP32 candidate scores of every one of the 480 learned DEV questions compared with ==, "
             "after a + 0.0 so that -0.0 equals +0.0, with the scores of the same seed's stage-1 stop check (kept in "
             "memory from that check); the record holds per check the number of questions compared, the number "
             "unequal and the largest absolute difference, and the per-question results (equal or not). Any unequal "
             "value or tensor: ST24.",
     "reason": "The protocol states the comparison; the reference check and the record are the implementation's."},
    {"id": "E2-I7", "status": ACCEPTED_E2, "ruling": _ruling("3"),
     "where": "damage_e2.d1_test_core, damage_e2.build_d1_test, test_data.main, test_data.record_stop, "
              "testgate.st10_record, testgate.st10_stop_record, testgate.refuse_if_st10_record, "
              "pipeline.record_test_generate_stop, termination.st10_stop_problems",
     "protocol": "E2 4.2 D1 TEST (依次排除触发 L8、触发 L6 的窗口,保留其余全部;记录每个领域的排除数与被排除行的位置"
                 "(results/st10_record.json);< 60 → ST10)",
     "text": "Per domain the windows of positions 125-199 are taken in file order; a window is excluded for L8 if one of "
             "the 640 E2 strings occurs in it as a whole word (V1-I5), otherwise for L6 if it shares a word 13-gram with "
             "anchor_text; the reason recorded is the first that holds. When the TEST generation completes, the st10 "
             "record's field d1_test holds per domain the rows (75), kept, excluded, the excluded positions and their "
             "reasons, and exclusions holds the per-domain excluded counts. Reading (a) of the ruling (Review Gate "
             "2026-12-06, part A item 3): with fewer than 60 kept windows in a domain the generator stops with ST10 "
             "before any TEST file is written, writes the stop file (test_data --stop-record, required; the stop and "
             "the per-domain values), and also writes, commits and pushes results/st10_record.json holding only the "
             "stop (its code and reason) and per domain the rows, kept, excluded, the excluded positions and their "
             "reasons (testgate.st10_stop_record: no TEST file and no hash of one); pipeline.run_test_generate then "
             "writes the same per-domain values into the experiment record of steps 10-12 (d1_test in its Actual and "
             "its stop), committed and pushed, as before. From then on testgate.refuse_if_st10_record refuses a second "
             "TEST generation (the TEST source rows were read once), and the termination check reads that st10 record "
             "as the record of the early end by ST10 at step 10 (its other reported fields NOT_PRODUCED).",
     "reason": "The ruling fixes the rule, the values to record and their file (protocol 4.2 names "
               "results/st10_record.json); the defense 'TEST is generated once' covers this path too."},
    {"id": "E2-I8", "status": ACCEPTED_E2, "ruling": _ruling("1"), "where": "testgate.authorize, testgate._records, testgate.test_models",
     "protocol": "E2 9 (TEST:选择冻结记录提交并推送、Owner 批准入库之后), 11.2 ST23-ST27 (TEST 不生成、不评测)",
     "text": "The TEST authorization requires the pushed selection freeze record of this freeze commit whose "
             "early_stop.stop is null and whose TEST list is non-empty, and the pushed approval of test_generation "
             "(no Gate 0 or Gate D record exists in E2). The marker's models are N (qa, cb, d1, d2), RAG (qa, with the "
             "RAG prompt), and each checkpoint of the TEST list (qa, d1, d2), the hashes read from the pushed run "
             "records.",
     "reason": "v1b's authorization names v1b's records; E2 has only the selection freeze record."},
    {"id": "E2-I9", "status": ACCEPTED_E2, "ruling": _ruling("1"), "where": "rag.Library.retrieve, rag.rag_questions, evaluate.score_qa",
     "protocol": "E2 8 RAG (检索库、词集、打分、提示拼接)",
     "text": "RAG's question content is d_1 + '\\n' + d_2 + '\\n' + d_3 + '\\n' + d_4 + '\\n' + '\\n' + q, the d_i "
             "the 4 library sentences (train_F.jsonl text, both batches) with the highest |words(q) & words(d)|, ties "
             "by library index; it is scored by the same code as a DEV question (evaluate.score_qa: chat template, "
             "'The answer is', the candidates of candidates.json). The DEV RAG record holds per question the 4 library "
             "indices and per fact the Score.",
     "reason": "The protocol states the rule; the code path that scores it is the implementation's."},
    {"id": "E2-I10", "status": ACCEPTED_E2, "ruling": _ruling("1"), "where": "pipeline.run_gpu_trial, pipeline.TrialParts",
     "protocol": "E2 12 段 T",
     "text": "The trial parts are: the base loads, every training step of every trial stage (seed 909, 12 steps, "
             "checks at 6 and 12), every check, the forced saves and full DEV evaluations (F stage 1, F-seq, A stage "
             "1), the reloads (with E2), the second F stage 1 without checks (E1: its state_sha256 equal to the "
             "first's), Z with (i)(ii), the RAG DEV evaluation, and the TEST-code-path evaluation of the reloaded F-seq "
             "trial end on the DEV files. Any problem is ST20 (V1B-I10).",
     "reason": "The protocol lists the content; the parts follow V1B-I11."},
    {"id": "E2-I11", "status": ACCEPTED_E2, "ruling": _ruling("1"), "where": "termination.check, termination.early_stop",
     "protocol": "E2 14 (提前结束的情形 (a)、(c);未执行的段逐条 NOT_PRODUCED;未运行的种子与阶段 NOT_RUN)",
     "text": "The termination check reads the committed records: every field of ARM_SPACE.json reported_values in "
             "every produced file; a run stopped by ST23-ST27 or another stop with a code at or after segment 2 is case "
             "(a) (PASS_EARLY_STOP when the produced records are complete); an early end within an arm with TEST "
             "evaluated is case (c); the Owner's test_declined is case (b). The runs of the segments not executed are "
             "listed NOT_PRODUCED, the seeds and stages not run NOT_RUN with their trigger.",
     "reason": "E2 14 names the cases; their test on the records is the implementation's."},
    {"id": "E2-I12", "status": ACCEPTED_E2, "ruling": _ruling("1"), "where": "metrics.rho, metrics.values, metrics.f_rep1_groups",
     "protocol": "E2 10.1 (ρ;分母 ≤ 0 记为 UNDEFINED), 10.7 (组为空记为 EMPTY)",
     "text": "rho of a seed = (Acq1_end - c) / (Acq1_stage1_end - c) as exact Fractions (c = N's Acq1 on the same "
             "split) and as a float; UNDEFINED when the denominator <= 0. The seed-average rho uses the seed-averaged "
             "Acq1 values (fact Scores averaged over the three seeds, then Acc). An empty F-rep1 group is EMPTY with 0 "
             "facts.",
     "reason": "Exactness and the empty cases are the implementation's."},
    {"id": "E2-I13", "status": ACCEPTED_E2, "ruling": _ruling("1"), "where": "data.check_inputs (skip), pipeline.Run, smoke report",
     "protocol": "E2 0 (MMLU all/test parquet: 第 10 步之前只允许求 sha256 与读文件尾的行数)",
     "text": "The CPU smoke test and the scenario tests run without the MMLU test parquet (it is neither downloaded "
             "nor read on the CPU host); in smoke mode only, data.check_inputs skips the input key d2_test_source and "
             "the smoke records that name the inputs record the skip in their field input_skip (the data-auditor, "
             "work commit 1 round 1: not under the word 'deviation'). Formal mode refuses any skip.",
     "reason": "The Owner's task forbids reading any TEST on the CPU host; the file is a TEST source."},
)

E2_SOURCE = ("metrix/e2/src/metrix_e2/interpretations.py at commit 45a0c52 (E2 implementation; accepted by the Review "
             "Gate ruling of 2026-12-06 named in each entry's ruling)")

# --------------------------------------------------------------------------------------------------------- E2B
# Part C3: for every v1, v1b and E2 reading, whether it still applies to E2B; where not, why and what replaces it. A
# v1 or v1b reading that did not apply to E2 does not apply to E2B either (the same reason).
_E2B_OVERRIDES = {
    "V1B-I12": APPLIES + " with F and A and both check kinds (E2B 12 step 2: t_coarse and t_fine each the larger of "
                         "the F and A measurements; E2B-I6)",
    "E2-I1": NOT_APPLICABLE + ": replaced by E2B-I1 (the designed values of the E2B schedule: coarse checks, the "
                              "switch at T, per-step checks)",
    "E2-I2": NOT_APPLICABLE + ": replaced by E2B-I3 (E2B 6.1: three scorings, each batch its own group; the end-point "
                              "check of s* is the per-step check and the other-batch scoring)",
    "E2-I3": APPLIES,
    "E2-I4": NOT_APPLICABLE + ": replaced by E2B-I2 (the ST7 look-ahead with t_coarse and t_fine, E2B 13 U1)",
    "E2-I5": APPLIES + " with COARSE_JUMP where it names OVERSHOOT (E2B 6.3 item 3: the consequences of a COARSE_JUMP "
                       "are those of E2's OVERSHOOT)",
    "E2-I6": NOT_APPLICABLE + ": replaced by E2B-I4 (Z (ii) per batch group against the end-point check; checks 6, "
                              "12, 18 of 30 steps)",
    "E2-I7": APPLIES,
    "E2-I8": APPLIES,
    "E2-I9": APPLIES,
    "E2-I10": NOT_APPLICABLE + ": replaced by E2B-I5 (the trial's coarse checks at 6 and 12 and forced per-step checks "
                               "at 7-11)",
    "E2-I11": APPLIES,
    "E2-I12": APPLIES,
    "E2-I13": APPLIES,
}
E2B_APPLICABILITY = dict(E2_APPLICABILITY, **_E2B_OVERRIDES)

# Review Gate ruling of 2026-12-08 (JST) on E2B-I1 to E2B-I6, approved by the Owner (module docstring; Owner message
# metrix/e2b/tasks/E2B_IMPL_RULING_OWNER_MESSAGE.md, part A): the status of every E2B entry and the record of the ruling.
ACCEPTED_E2B = "ACCEPTED（Review Gate 2026-12-08）"
E2B_RULING_SOURCE = "metrix/e2b/tasks/E2B_IMPL_RULING_OWNER_MESSAGE.md"
# Part A item 2: the ruling on IM-4, recorded in E2B-I2's ruling.
E2B_I2_IM4_NOTE = ("part A item 2 (IM-4): no assertion t_coarse <= 6 x t_fine is added and the code is unchanged. "
                   "Reason: a coarse check scores two groups of 240 questions each, a per-step check one group of 240 "
                   "questions, and the ratio measured in SB2 is about 1.97; a ratio above 6 can only come from a fault, "
                   "and the preflight's ST11 estimate uses the measured value of each of the two checks.")


def _ruling_e2b(item, note=None):
    """The record of the ruling on an E2B entry: the time (2026-12-08 JST), who ruled, the source and the item of part
    A; `note`, when given, the ruling's explanation."""
    out = {"time": "2026-12-08 JST", "by": "Review Gate (approved by the Owner)", "source": E2B_RULING_SOURCE,
           "item": "part A item %s" % item}
    if note is not None:
        out["note"] = note
    return out


E2B_ENTRIES = (
    {"id": "E2B-I1", "status": ACCEPTED_E2B, "ruling": _ruling_e2b("1"), "where": "synthetic.Designed, synthetic.DEFAULT, pipeline.Run.acquisition_check",
     "protocol": "原消息 C 部分第 5 项(冒烟从段 T、段 1 到段 8 走完);E2B 6.1-6.3",
     "text": "As E2-I1, with the E2B schedule: in the smoke test only, each check runs on the smoke model and the "
             "values of the batches it scores are recorded as acq1_measured / acq2_measured; the values every decision "
             "reads are designed exact values n / 240 for the scored batches only (a per-step check: the target batch; "
             "the other-batch scoring: the other batch; a coarse check: both). The default trajectories (synthetic."
             "DEFAULT, the same as E2's) switch to per-step checks at a coarse check (stage 1 of F and A at 12: 112 "
             "and 118 >= 96; the stage 2 of F-seq, F-rep4, F-rep1 and A-seq at 6: >= 48) and reach 0.80 at a "
             "per-step check (F stage 1 at 32, A stage 1 at 31, F-seq 19, F-rep4 26, F-rep1 22, A-seq 19); F-cons "
             "stage 3 starts with a_0 >= T (F-seq's end-point Acq1 139 / 240) and checks every step from step 1 (s* "
             "12). ST25 does not trigger (mean forgetting 53 / 240). Z and the GPU trial decide nothing and are never "
             "designed. The scenario tests set other designed values (NEVER, COARSE_JUMP, a_0 >= T, a_0 >= 0.80, "
             "NO_FORGETTING).",
     "reason": "A random small model learns no fact (E2-I1); the E2B decisions read different checks."},
    {"id": "E2B-I2", "status": ACCEPTED_E2B, "ruling": _ruling_e2b("1", E2B_I2_IM4_NOTE), "where": "pipeline.Run.stage_seconds, pipeline.Run.eval_seconds",
     "protocol": "E2B 13 (公式;上限 U1), 11.2 ST7 (沿用 v1b:任何一步若会使累计时间超过 H,按 ST7 停下)",
     "text": "As E2-I4 (accepted with its text, Review Gate 2026-12-06 part A item 2), with the checks counted as the "
             "E2B upper bound U1 counts them: a stage's look-ahead is t_load per model loaded (arm A 2) + t_reload per "
             "checkpoint reloaded (Z 2) + S_max x t_<F or A> + (S_max + 1) x t_fine (per-step checks from step 1 to "
             "S_max and the other-batch scoring) + t_save + t_ev; Z: its 3 coarse checks, 3 x t_coarse, no save or "
             "evaluation. An evaluation outside a stage is looked ahead as in E2-I4.",
     "reason": "E2B 13 states the upper bound per stage (U1); ST7's look-ahead is the implementation's."},
    {"id": "E2B-I3", "status": ACCEPTED_E2B, "ruling": _ruling_e2b("1"), "where": "train.CheckSchedule, train.train_stage, pipeline.check_groups, "
                                                "pipeline.end_check_of, pipeline.Run.acquisition_check, pipeline.Run.stage",
     "protocol": "E2B 6.1 (三种打分;组;终点检查), 6.2 (a_0;阶段起点), 6.3, 12 (记录), 14",
     "text": "Every check event carries its kind (coarse, per-step, other-batch). A coarse check scores the batch-1 "
             "group, then the batch-2 group; a per-step check the target batch's group; the other-batch scoring the "
             "other batch's group, right after the per-step check at s* and before the save. Each check record holds "
             "the step, the kind, the batches scored with their exact values (acq1 / acq2 only for the scored "
             "batches), the Score of each scored fact and the switch step after it. The end-point check of a REACHED "
             "stage is the per-step check at s* and the other-batch scoring together (both values, the 240 Scores, the "
             "rows of both groups); of a COARSE_JUMP the coarse check itself; NEVER has none. The run record's stop "
             "holds the outcome, status, reason, s*, the stop step, the switch step (0: per-step checks from step 1; "
             "a step: after that coarse check; null: never switched), the target, its batch, T, the stop level, "
             "S_max and the end-point check's values. a_0 is read from the end-point check named by E2B 6.2. In "
             "stage 1 a_0 >= 4/5 is refused as an implementation failure (as E2-I2: after PN it cannot occur).",
     "reason": "E2B 6.1 names the scorings and the end-point check; their records are the implementation's."},
    {"id": "E2B-I4", "status": ACCEPTED_E2B, "ruling": _ruling_e2b("1"), "where": "pipeline.Run.z_run, pipeline.z_compare_groups, pipeline.z_compare",
     "protocol": "E2B 8 Z (i)(ii)(按 F-seq 阶段 2 的流程 … 在第 6、12、18 步各做一次粗检), 7 E4, 11.2 ST24",
     "text": "Z trains all 30 steps with coarse checks at exactly 6, 12 and 18 (the fixed steps the protocol names): it "
             "never switches to per-step checks and never stops on a check value, whatever its values (the F-seq "
             "stage-2 procedure is read as its stream, optimizer, warmup and code path; code-reviewer, E2B protocol "
             "round 1, MINOR). Z (ii): at each check, each batch group's four FP32 candidate scores per question are "
             "compared with == (after + 0.0) with the same batch's group of the seed's stage-1 end-point check (the "
             "per-step check at s* for batch 1, the other-batch scoring for batch 2; kept in memory); the record holds "
             "per check the totals over both groups and per group the counts, the largest difference and the "
             "per-question results. Z (i) as E2-I6. Any unequal value or tensor: ST24.",
     "reason": "E2B 8 names the steps and the groups; the reading of 'the F-seq procedure' and the record are the "
               "implementation's."},
    {"id": "E2B-I5", "status": ACCEPTED_E2B, "ruling": _ruling_e2b("1"), "where": "pipeline.run_gpu_trial, pipeline.trial_spec, pipeline.Trial, "
                                                "pipeline.TrialParts",
     "protocol": "E2B 12 段 T (第 6、12 步粗检,第 7–11 步强制做目标批的逐步检查;Z 只在第 6、12 步粗检)",
     "text": "As E2-I10, with the E2B checks: the 7 trained trial parts (F stage 1, F-seq, F-rep4, F-rep1, F-cons stage "
             "3, A stage 1, A stage 2) coarse-check at 6 and 12 and run a per-step check of their target batch at "
             "each of steps 7-11, whatever the values; Z coarse-checks at 6 and 12. Each check is its own trial part, "
             "named 'coarse check' or 'per-step check' (memory and seconds per kind). The trial stages have no "
             "other-batch scoring (no s*). E1 compares F stage 1 with all these checks against the same 12 steps "
             "without checks. Z (ii) compares each of Z's coarse checks per group with the trial F stage 1's last "
             "check (the coarse check at 12).",
     "reason": "The protocol lists the content; the parts follow V1B-I11 and E2-I10."},
    {"id": "E2B-I6", "status": ACCEPTED_E2B, "ruling": _ruling_e2b("1"), "where": "pipeline.step2, pipeline.preflight_probe, compute.st11_estimate",
     "protocol": "E2B 12 第 2 步(F 与 A 各一次粗检与一次逐步检查,两种检查各自实测;粗检用 F、A 两次粗检实测值的较大者,逐步检查同样)",
     "text": "After the 20th preflight step of F and of A, one coarse check (both groups) and then one per-step check "
             "(the stage-1 target batch, batch 1) run on the guarded event path; t_coarse = the larger of the two "
             "coarse checks' event seconds, t_fine = the larger of the two per-step checks'. The memory windows of a "
             "method are its steps, its coarse check, its per-step check and its in-training full DEV evaluation; "
             "the memory check reads the largest. The other-batch scoring is a per-step check of the other batch and "
             "is estimated by t_fine (E2B 13).",
     "reason": "E2B 12 step 2 names the measurements; their order and windows are the implementation's."},
)

ENTRIES = tuple(dict(e, source=V1_SOURCE, v1b=V1B.V1B_APPLICABILITY[e["id"]], e2=E2_APPLICABILITY[e["id"]],
                     e2b=E2B_APPLICABILITY[e["id"]]) for e in V1B.V1_ENTRIES) + \
    tuple(dict(e, source=V1B_SOURCE, e2=E2_APPLICABILITY[e["id"]], e2b=E2B_APPLICABILITY[e["id"]])
          for e in V1B.V1B_ENTRIES) + \
    tuple(dict(e, source=E2_SOURCE, e2b=E2B_APPLICABILITY[e["id"]]) for e in E2_ENTRIES) + E2B_ENTRIES


def _check():
    ids = [e["id"] for e in V1B.V1_ENTRIES] + [e["id"] for e in V1B.V1B_ENTRIES]
    if sorted(ids) != sorted(E2_APPLICABILITY):
        raise RuntimeError("E2_APPLICABILITY does not name exactly the v1 and v1b readings")
    if sorted(ids + [e["id"] for e in E2_ENTRIES]) != sorted(E2B_APPLICABILITY):
        raise RuntimeError("E2B_APPLICABILITY does not name exactly the v1, v1b and E2 readings")
    for k, v in E2B_APPLICABILITY.items():
        if k in E2_APPLICABILITY and E2_APPLICABILITY[k].startswith(NOT_APPLICABLE) and not v.startswith(NOT_APPLICABLE):
            raise RuntimeError("%s did not apply to E2 and cannot apply to E2B" % k)


_check()


def applies(entry_id):
    """True when a v1, v1b or E2 reading applies to E2B (the code may rely on it)."""
    return not E2B_APPLICABILITY[entry_id].startswith(NOT_APPLICABLE)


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
