# Termination check drill, stage C patch (data-auditor): SMOKE — NOT A RESULT

This is a drill of protocol v1 §14 (1)(2) / §10 step 13. It was repeated on the smoke output of the stage C patch, as Review Gate's ruling on stage C (2026-11-29) item 2 and the Owner's message of the patch require. The stage C drill files are kept unchanged: `termination_check.py`, `termination_check_drill*.md` and `stdout/impl_c/termination_check*.txt`. The formal run writes `audit/termination_check.formal.*`.

| Item | Value |
|---|---|
| Object | A fresh clone of the new temporary bare repository `…/scratchpad/smoke_c2/smoke_remote/leotree2020/OpenMythos.git`, branch `metrix-e1-v1-protocol-v1`. HEAD is `82cec02966a7ef386d0e517c9a11edf223e505c5` (34 commits). The clone is `metrix/e1-v1/audit/tmp_drill_clone_c2`. It is temporary and is not committed; the Executor moves it out of the repository. Its HEAD equals every head of the committed bundle `reports/impl/c2/smoke/smoke_repo.bundle`, whose sha256 is `4c0377cf…` as stated (`stdout/impl_c2/ic2_0_object.txt`). |
| What was read after cloning | Only the clone, plus the review repository's code, reports and frozen files, the auditor's stage C stdout, and the pre-clone values in the session scratch. Nothing else under `smoke_c2` was read after the clone was made, nothing under the repository's `results/`, and nothing of an earlier smoke directory. The checks that read `--work` (data, checkpoints), the bare repository's run records, `results/` and the stage C bundle ran before the clone (`ic2_1_precheck`, `ic2_4_ckpt_hashes`, `ic2_4b_verify_driver`). The order is recorded in `stdout/impl_c2/ic2_run_log.txt`. |
| Code under review | Staged tree `536eec00ffc31b4893f67818be1824249325da5a` (HEAD `5a6ac2b1…`). The tests and the smoke ran on tree `9859fc86…`, which differs from the review tree only in the 7 raw-output files of `reports/impl/c2/`. |
| Environment | Host `vm` (Claude Code cloud container, CPU only). Python 3.13.18 (`scratchpad/venv`). No real model weights were loaded; only the random small smoke model's checkpoints were read. No TEST data was generated, read or counted. |
| Script | `metrix/e1-v1/audit/termination_check_c2.py` (sha256 `4399dcef…`). It is a copy of the stage C script `termination_check.py` (sha256 `0d5fc645…`, unchanged). It is written by the data-auditor and imports nothing from the Executor's code. |
| Complete stdout | `metrix/e1-v1/audit/stdout/impl_c2/termination_check_c2.txt`. A second run in a separate process gave byte-identical stdout (`ic2_run_log.txt`). |

## The three numbers

| Count | Value |
|---|---|
| Compared items (§14 (2)) | **27,375** |
| Mismatches | **0** |
| Missing items from the checklist (§14 (1)) | **0** (13 `reported_values` entries, 92 (file, field) pairs, 3,382 items present counting the deeper items each entry's text names; `test_details/` has 10 files; `audit/st10_test_counts.json` is present) |

## What changed from the stage C drill

- **D2 correctness is recomputed, never read from the flag.** For every D2 row, DEV and TEST, correctness is recomputed from the 4 letter scores and `answer_index`. The rule is that the answer's score is strictly above the other three. The result is compared row by row with the recorded `correct`.
  - Each file with D2 rows has one compared item: the count of rows without a valid `answer_index`, which must be 0.
  - TEST: 4 D2 rows. All 4 were recomputed and compared; in 0 rows the flag had to stand in.
  - DEV: 428 D2 rows. All 428 were recomputed and compared; in 0 rows the flag had to stand in.
  - In this smoke only N has a D2 part on TEST. There is no bracket checkpoint, because every iso point is NOT_REACHED, and F@d0, S and Y are evaluated on qa and em only.
- **Experiment records (V1-I33).** In both records `Stop Conditions.stop` is `None`. `Actual.records_written` is checked:
  - steps 1-9: the 28 step and run records of §10 steps 1-9;
  - steps 10-12: those 28, plus `st10_record.json` and `test_evaluation_result.json`.
  - Every listed path exists in the clone.
  - The per-unit files `test_details/*.json` and `audit/st10_test_counts.json` are not listed. They are printed as informational and registered as MINOR.
- The bootstrap and comparison rules are otherwise unchanged from stage C (`termination_check_drill.md`). Floats are compared within 1e-12. Fractions, integers, strings, booleans and null must be exactly equal.

**Sensitivity of the new checks** (`ic2_7_mutation.py`, `stdout/impl_c2/ic2_7_mutation.txt`). Each of these planted changes was reported:

- a TEST D2 `answer_index` changed while the flag was kept;
- an `answer_index` removed: counted as 1 row without an index, and the recomputation stops instead of using the flag;
- a consistent TEST D2 change, which shows up in the TEST summary Acc_D2 of N and in the file sha256;
- a `records_written` path removed;
- a planted stop.

## Extra consistency checks (outside §14 (2)): 10,195 items, 42 differences

These are the 42 known wall-clock copies (MINOR, unchanged from stage C). In both experiment records, `accounting.wall_seconds` is the last dose point's value; the run record's own value is slightly larger.

## Limits of the drill (unchanged from stage C)

Some values are checked only for presence, limits and consistency: the step 1 L1–L8 DEV counts, the preflight timings and the synthetic ST10 counts. This round, two of these were also checked directly:

- The data files' canonical sha256 was recomputed from `--work/data` before the clone: 9 of 9 equal the frozen reference (`ic2_1_precheck.txt`, `ic2_6_data.txt`).
- The checkpoint `state_sha256` values were recomputed from the checkpoint files: 16 of 16 equal the records (`ic2_4_ckpt_hashes.txt`).

Smoke mode fixes every Gate status to NOT_TESTED, so the formal branches are not exercised. The drill script handles only a complete run. For an early stop (V1-I33 (b)), the formal termination check needs a variant that recomputes the executed steps only.

## Conclusion

The drill passes: 27,375 items compared, 0 mismatches, 0 missing items (TERMINATION CHECK: PASS in `stdout/impl_c2/termination_check_c2.txt`). Per `metrix/CLAUDE.md` §10, a data-auditor PASS is for reference only.
