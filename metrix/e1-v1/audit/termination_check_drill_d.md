# Termination check drill, stage D patch, review round 1 (data-auditor): SMOKE — NOT A RESULT

This is a drill of protocol v1 §14 (1)(2) / §10 step 13, repeated on the smoke output of the stage D patch (Review Gate ruling of 2026-12-02; the Owner's message of the patch: "冒烟与终止前核对的演练在修改后重跑一次"). The earlier drill files are kept unchanged (`termination_check_c2r2.py` sha256 `b983dd56…`, re-checked in `stdout/impl_d/id_run_log.txt`). The formal run writes `audit/termination_check.formal.*`.

| Item | Value |
|---|---|
| Object | A fresh clone of the new temporary bare repository `…/scratchpad/smoke_d/smoke_remote/leotree2020/OpenMythos.git`, branch `metrix-e1-v1-protocol-v1`, HEAD `cfc53a36c836618b201ee68b7a79a77d74f00e4a` (34 commits), cloned into `metrix/e1-v1/audit/tmp_drill_clone_d`. It is temporary and is not committed; the Executor moves it out of the repository. Its HEAD equals every head of the committed bundle `reports/impl/d/smoke/smoke_repo.bundle` (sha256 `e6794fe2…`, as stated), and its `smoke/smoke_report.json` is byte-identical to `reports/impl/d/smoke/smoke_report.json` (`b29396e6…`) (`stdout/impl_d/id_0_object.txt`). |
| What was read after cloning | Only the clone, the review repository's code, reports and frozen files, and values written to the session scratch before the clone (the precheck JSON and the byte copy of `--work/data`). Nothing else under `smoke_d` was read after the clone was made, nothing under the repository's `results/` (it does not exist) or `aborted/`, and nothing of an earlier smoke directory. The checks that read `--work` and `aborted/` (git objects) ran before the clone. The order is recorded in `stdout/impl_d/id_run_log.txt`. |
| Code under review | Staged tree `fcd54380d458c996694a2fe3fc44205e7bb73230` (HEAD `fc5d0501…`). The tests and the smoke ran on tree `ab3919e9…` (their own `git write-tree` lines, before and after the smoke), which differs from the review tree only in the 6 raw-output files of `reports/impl/d/`. |
| Environment | Host `vm` (Claude Code cloud container, CPU only). Python 3.13.18, torch 2.11.0+cu130 (CUDA not available), transformers 5.22.2 (`scratchpad/venv`). No real model weights were loaded. No TEST data was generated, read or counted. |
| Script | `metrix/e1-v1/audit/termination_check_d.py` (sha256 `71503174…`). Its checks are those of `termination_check_c2r2.py` unchanged, plus the stage D checks of ruling item 4 (V1-I34) described below. Written by the data-auditor; imports nothing from the Executor's code. |
| Complete stdout | `metrix/e1-v1/audit/stdout/impl_d/id_termination_check.txt` (sha256 `54d43e6a…`). A second run in a separate process gave byte-identical stdout (`id_run_log.txt`). |

## The three numbers

| Count | Stage D, round 1 | Stage C patch, round 2 |
|---|---|---|
| Compared items (§14 (2)) | **27,395** | 27,375 |
| Mismatches | **0** | 0 |
| Missing items from the checklist (§14 (1)) | **0** (13 `reported_values` entries, 92 (file, field) pairs, 3,400 items present counting the deeper items each entry's text names; `test_details/` has 10 files; `audit/st10_test_counts.json` is present) | 0 (3,382 present) |

No mismatch and no missing item, so there is nothing to list one by one.

The 20 additional compared items and 18 additional present items are the new stage D checks; every other category has the same count as in stage C round 2 (`run:unit` 17,673, `test:unit` 1,965, `exp_record` 256, `preflight` 57, …).

**New: the preflight's in-training evaluation (ruling item 4, V1-I34).** Present (part (1)): `preflight.runs.<F, L, A>.in_training_evaluation` with `steps`, `evaluation`, `after_step`, `seconds`, and `preflight.memory_check` with `total_memory`, `fraction`, `measured`, `bound_bytes`, `methods`, `over`. Compared (part (2), category `preflight:V1-I34`, 20 items, 0 mismatches): for F, L and A `steps` = null, `evaluation` = null, `after_step` = 20 (protocol §10 step 2), `seconds` positive (2.65, 2.60, 2.61 s); `memory_check` = {total_memory null, fraction "4/5", measured false, bound_bytes null, methods {}, over []} with exactly these keys; no `stopped` in the preflight record. This is "nothing measured on the CPU".

**D2 correctness, recomputed, never read from the flag.** TEST: 4 D2 rows (N only, synthetic), all 4 recomputed from the 4 letter scores and `answer_index`; rows where the flag would have to stand in: **0**. DEV: 428 D2 rows, all 428 recomputed; flag rows: **0**.

**Experiment records (V1-I33).** `Stop Conditions.stop` is `None` in both; `Actual.records_written` lists the 28 step and run records of steps 1–9, and those 28 plus `st10_record.json` and `test_evaluation_result.json` for steps 10–12; every listed path exists.

**Sensitivity** (`id_8_mutation.py`, `stdout/impl_d/id_8_mutation.txt`, on copies of the clone in the session scratch): `memory_check.measured` planted true, `over` planted `["A"]`, `after_step` 19, a planted `stopped`; `in_training_evaluation` of L and `memory_check` removed (reported as missing in (1) and as mismatches in (2)); a TEST D2 `answer_index` changed with the flag kept. Every planted change was reported.

## Extra consistency checks (outside §14 (2)): 10,195 items, 42 differences

These are the same 42 known wall-clock copies as in stage C (MINOR, already registered): in both experiment records, `accounting.wall_seconds` is the last dose point's value, while the run record's own value is slightly larger.

## Limits of the drill (unchanged)

The step 1 L1–L8 DEV counts, the preflight timings and the synthetic ST10 counts are checked only for presence, limits and consistency. The data files' canonical sha256 values (9 of 9 equal to the frozen reference: `id_1_precheck.txt`, `id_6_data.txt`) were recomputed from the files before the clone. In smoke mode every Gate status is fixed to NOT_TESTED, and on the CPU the V1-I34 memory values are not measured, so the drill checks only that they are null. The drill handles a complete run only.

## Conclusion

The drill passes: 27,395 items compared, 0 mismatches, 0 missing items (`TERMINATION CHECK: PASS` in `stdout/impl_d/id_termination_check.txt`). Per `metrix/CLAUDE.md` §10, a data-auditor PASS is for reference only.
