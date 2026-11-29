# Termination check drill, stage C patch, review round 2 (data-auditor): SMOKE — NOT A RESULT

This is a drill of protocol v1 §14 (1)(2) / §10 step 13, repeated on the round-2 smoke output of the stage C patch (Review Gate's ruling on stage C, 2026-11-29, item 2; the Owner's message of the patch: "冒烟与终止前核对的演练在修改后重跑一次"). The round-1 drill files are kept unchanged: `termination_check_c2.py` (sha256 `4399dcef…`), `termination_check_drill_c2.md`, `stdout/impl_c2/termination_check_c2.txt` (sha256 `51409f48…`) and the other `stdout/impl_c2/ic2_*.txt`. The formal run writes `audit/termination_check.formal.*`.

| Item | Value |
|---|---|
| Object | A fresh clone of the new temporary bare repository `…/scratchpad/smoke_c2r2/smoke_remote/leotree2020/OpenMythos.git`, branch `metrix-e1-v1-protocol-v1`. HEAD is `3336f0f83751fd4cf7291eb79213ab2c586b5b00` (34 commits). The clone is `metrix/e1-v1/audit/tmp_drill_clone_c2r2`. It is temporary and is not committed; the Executor moves it out of the repository. Its HEAD equals every head of the committed bundle `reports/impl/c2/smoke_r2/smoke_repo.bundle`, whose sha256 is `f70e2b43…` as stated in `t5_smoke_r2.txt`; the clone's `smoke/smoke_report.json` is byte-identical to `reports/impl/c2/smoke_r2/smoke_report.json` (`e0f7339e…`) (`stdout/impl_c2/ic2r2_0_object.txt`). |
| What was read after cloning | Only the clone, plus the review repository's code, reports and frozen files, the auditor's round-1 stdout, and the values written to the session scratch before the clone (the precheck JSON, the auditor's checkpoint hashes, and the round-1 and stage C designed runs and round-1 records extracted from the bundles committed in the review tree). Nothing else under `smoke_c2r2` was read after the clone was made, nothing under the repository's `results/` (it does not exist), and nothing of an earlier smoke directory (`smoke_c2`, `smoke_c…`). The checks that read `--work` (data, checkpoints), the bare repository's run records, `results/` and the committed bundles ran before the clone (`ic2r2_1_precheck`, `ic2r2_4_ckpt_hashes`, `ic2r2_4b_verify_driver`). The order is recorded in `stdout/impl_c2/ic2r2_run_log.txt`. |
| Code under review | Staged tree `fa25b15c3ede26cd058fabe42ef5518d4ef0e964` (HEAD `5a6ac2b1…`). The PROVENANCE check, the tests and the smoke ran on tree `054ef07c…` (their own `git write-tree` lines, before and after the smoke), which differs from the review tree only in the 7 raw-output files of `reports/impl/c2/` of round 2; no code path was modified in the working tree at smoke time. |
| Environment | Host `vm` (Claude Code cloud container, CPU only). Python 3.13.18 (`scratchpad/venv`). No real model weights were loaded; only the random small smoke model's checkpoints were read. No TEST data was generated, read or counted. |
| Script | `metrix/e1-v1/audit/termination_check_c2r2.py` (sha256 `b983dd56…`). Its checks are those of the round-1 script `termination_check_c2.py` unchanged; only the docstring paragraph and the names of the output files printed by check (1) differ. Written by the data-auditor; imports nothing from the Executor's code. |
| Complete stdout | `metrix/e1-v1/audit/stdout/impl_c2/ic2r2_termination_check.txt`. A second run in a separate process gave byte-identical stdout (`ic2r2_run_log.txt`). |

## The three numbers

| Count | Round 2 | Round 1 |
|---|---|---|
| Compared items (§14 (2)) | **27,375** | 27,375 |
| Mismatches | **0** | 0 |
| Missing items from the checklist (§14 (1)) | **0** (13 `reported_values` entries, 92 (file, field) pairs, 3,382 items present counting the deeper items each entry's text names; `test_details/` has 10 files; `audit/st10_test_counts.json` is present) | 0 (3,382 present) |

No mismatch and no missing item, so there is nothing to list one by one.

**D2 correctness, recomputed, never read from the flag.** TEST: 4 D2 rows (N only), all 4 recomputed from the 4 letter scores and `answer_index` and compared row by row with the recorded `correct`; rows where the flag would have to stand in: **0**. DEV: 428 D2 rows, all 428 recomputed; flag rows: **0**.

**Experiment records (V1-I33).** In both records `Stop Conditions.stop` is `None` (no stop); `Actual.records_written` lists the 28 step and run records of steps 1–9, and those 28 plus `st10_record.json` and `test_evaluation_result.json` for steps 10–12; every listed path exists. The per-unit files `test_details/*.json` and `audit/st10_test_counts.json` are not listed (informational, as in round 1; V1-I33 now says "the step and run records", so this is no longer a wording gap).

## Comparison with round 1 and the source of the differences

`ic2r2_1b_vs_round1.py` (`stdout/impl_c2/ic2r2_1b_vs_round1.txt`):

- The three numbers are identical, and so is every category of the comparison table (e.g. `run:unit` 17,673, `test:unit` 1,965, `exp_record` 256), the presence count (3,382 / 0) and the D2 lines (TEST 4 / 4 / 0; DEV 428 / 428 / 0).
- Why identical: the round-2 changes touch only `termination.py` (the Executor's own presence check, which the drill does not use), the texts of `interpretations.py` and docstrings of `pipeline.py` (ast identical with strings blanked; `ic2r2_3_testiso.txt` (h)), RUNBOOK and tests. The smoke writes the same files with the same structure: 45 JSON record files in both rounds, the same leaves (120,177).
- The 1,295 leaves that differ between the two smokes' committed records are all run-dependent metadata: timings (`log/#/seconds` 786, `dose_points/#/evaluation_seconds` 102, `.../accounting/wall_seconds`, preflight timings and the ST11 estimate, `step_info/seconds`), peak memory, start times, the `--work` paths (`smoke_c2` → `smoke_c2r2`), commit hashes (`margin/input_record/commit` and the sha256 of the Gate D record it points to), the experiment IDs, the git status at smoke time, and the texts of V1-I32 and V1-I33 copied into the experiment records. No per-unit value, summary value, iso point, word, status or data hash differs; the 16 checkpoint `state_sha256` values recomputed from the files are identical to round 1 (`ic2r2_4_ckpt_hashes.txt`), and the designed run `smoke/synthetic_gate_m.json` is byte-identical to round 1 and stage C (`ic2r2_2_compare.txt`).

**Sensitivity** (`ic2r2_7_mutation.py`, `stdout/impl_c2/ic2r2_7_mutation.txt`, on copies of the round-2 clone): a TEST D2 `answer_index` changed with the flag kept, an `answer_index` removed (counted as a flag row, recomputation stops instead of using the flag), a consistent TEST D2 change (shows in N's TEST Acc_D2 and the file sha256), a `records_written` path removed, and a planted stop were all reported.

## Extra consistency checks (outside §14 (2)): 10,195 items, 42 differences

The same 42 known wall-clock copies as in round 1 and stage C (MINOR, registered): in both experiment records, `accounting.wall_seconds` is the last dose point's value; the run record's own value is slightly larger.

## Limits of the drill (unchanged)

The step 1 L1–L8 DEV counts, the preflight timings and the synthetic ST10 counts are checked only for presence, limits and consistency; the data files' canonical sha256 (9 of 9 equal to the frozen reference, `ic2r2_1_precheck.txt`, `ic2r2_6_data.txt`) and the checkpoint hashes (16 of 16, `ic2r2_4_ckpt_hashes.txt`) were recomputed from the files before the clone. Smoke mode fixes every Gate status to NOT_TESTED. The drill script handles a complete run only; for an early stop (V1-I33 (b)) the formal termination check needs a variant that recomputes the executed steps only (the early-stop behaviour of the Executor's self-check is exercised separately in `ic2r2_5_earlystop.txt`).

## Conclusion

The drill passes: 27,375 items compared, 0 mismatches, 0 missing items (TERMINATION CHECK: PASS in `stdout/impl_c2/ic2r2_termination_check.txt`), the same three numbers as round 1. Per `metrix/CLAUDE.md` §10, a data-auditor PASS is for reference only.
