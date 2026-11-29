# Termination check drill, round 2 (data-auditor): SMOKE — NOT A RESULT

This is a drill of protocol v1 §14 / §10 step 13 (Owner's stage C item 12). It was repeated on the round-2 smoke output. The formal run writes `audit/termination_check.*`. The round-1 drill (`termination_check_drill.md`, `stdout/impl_c/termination_check.txt`) is kept unchanged.

| Item | Value |
|---|---|
| Object | A fresh clone of the new temporary bare repository `…/scratchpad/smoke_evidence_r2/smoke_remote/leotree2020/OpenMythos.git`, branch `metrix-e1-v1-protocol-v1`. HEAD is `6b7846866ddba00d4278567c081231cf1a870dc1` (34 commits). The clone is `metrix/e1-v1/audit/tmp_drill_clone`; it is temporary and is not committed. The clone's origin is that bare repository. Its HEAD equals every head of the committed bundle `reports/impl/c/smoke_r2/smoke_repo.bundle` (`stdout/impl_c/ic_w2r2_0_object.txt`). |
| What was read after cloning | Only the clone. Nothing else under `smoke_evidence_r2`, nothing under the repository's `results/`, and nothing of the round-1 smoke directory was read after the clone was made. The checks that read `--work`, `results/` and the round-1 bundle ran before the clone (`ic_w2r2_1_precheck.txt`). The order is recorded in `ic_w2r2_run_log.txt`. |
| Code under review | Staged tree `036691bc48097aa8587a57154f09bbb65e4d0296` (HEAD `5ebe3190…`). The smoke ran on tree `3e44b9a9…`. That tree differs from the review tree only in the 5 smoke output files: `smoke_r2/` (2 files), `t7`, `t8`, `t9` (`ic_w2r2_0_object.txt`). |
| Environment | Host `vm` (Claude Code cloud container, CPU only). Python 3.13.18 (`scratchpad/venv`). No model weights were loaded. No TEST data was generated, read or counted. |
| Script | `metrix/e1-v1/audit/termination_check.py` (sha256 `0d5fc645…`). It is the round-1 script, not edited in round 2. It is written by the data-auditor and imports nothing from the Executor's code. Its informational line "[output of this check]" names the round-1 output file names; this round's outputs are the `_r2` files. |
| Complete stdout | `metrix/e1-v1/audit/stdout/impl_c/termination_check_r2.txt`. A second run in a separate process gave byte-identical stdout (`ic_w2r2_run_log.txt`). |

## The three numbers

| Count | Value |
|---|---|
| Compared items (§14 (2)) | **27,201**: 6,810 summary, gate, iso and record values, plus 20,391 per-unit consistency checks. The per-unit checks cover correctness, prediction and top-2 gap from the 4 scores, and per-fact Score / CB / EM / AllCorrect. |
| Mismatches | **0** |
| Missing items from the checklist (§14 (1)) | **0**. There are 13 `reported_values` entries, giving 92 (file, field) pairs. `test_details/` is non-empty (10 files) and `audit/st10_test_counts.json` is present. In total 3,382 items are present, counting the deeper items each entry's text names. `audit/termination_check.*` is the output of this check. |

The counts by category are the same as in round 1. The values themselves differ, because this is a new smoke run with a new random small model and new timings.

## What was recomputed

The rules are the same as in round 1 (`termination_check_drill.md`, "What was recomputed"). They come from the frozen protocol text and the JSON files, not from the Executor's code. Floats are compared within 1e-12. Fractions, integers, strings and booleans must be exactly equal.

The recomputation covers:

- the fact metrics of every dose point of the 21 runs, of N and of TEST;
- D1 / D2 damage;
- the accounting;
- the save decisions of §6.7;
- Gate D: the Z0 / G-D4 maxima, the P+ / Z0 bootstraps and σ_N;
- MARGIN_RECORD, including the input sha256 taken from the git object;
- Gate 0: G0.1–G0.9 and the 24 fact bootstraps;
- the selection freeze, including iso, comparability, the DEV Gate M, the TEST checkpoint list and G-D5;
- the synthetic TEST stage: T1–T3, Acq_TEST and match, TEST Gate M, and the primary and final status;
- the preflight ST11 terms;
- the experiment records.

The bootstraps follow §8 with B10–B12: `rng_rule(20261130, purpose)`, B = 10,000.

**Sensitivity on this clone.** The 11 planted changes of round 1 were made again on copies of the new clone. All 11 were reported (`stdout/impl_c/ic_w2r2_5_mutation.txt`). These included:

- +1e-9 on a CI;
- one fraction;
- a unit flag;
- a consistent per-unit change;
- +1e-6 on one window NLL;
- a deleted field;
- a removed `test_details` file;
- a changed designed-run input.

## Limits of the drill (unchanged from round 1)

Some values are recorded but cannot be recomputed from committed per-unit values. For these the drill checks presence, limits and consistency only:

- The step 1 L1–L8 DEV counts. The data files stay in `<work>` (§14). In this round their canonical sha256 were also recomputed from `--work/data` before the clone: 9 of 9 equal the frozen reference (`ic_w2r2_1_precheck.txt`, `ic_w2r2_4_data.txt`).
- The checkpoint `state_sha256` values and tensor equality.
- The preflight timings.
- The synthetic ST10 counts.

The formal branches are not exercised, because smoke mode fixes every Gate status to NOT_TESTED. Read formally, the smoke values give Gate D PIPELINE_NOT_QUALIFIED (G-D3 D1) and Gate 0 PIPELINE_NOT_QUALIFIED (G0.3–G0.7); this reading is informational only.

TEST D2 correctness is taken from the committed flag (V1-I30, PENDING).

## Extra consistency checks (outside §14 (2)): 10,195 items, 42 differences (MINOR, same as round 1)

In both experiment records, `template["Compute accounting …"].runs[<run>].accounting.wall_seconds` is the last dose point's wall-clock. The run record's own `accounting.wall_seconds` is larger by up to 7.2e-5 s, because it includes the tail after the last logged step. No gate, metric, iso point or ST7/ST11 input uses this value.

## Conclusion

The drill passes: 0 mismatches and 0 missing items (TERMINATION CHECK: PASS in `termination_check_r2.txt`). Per `metrix/CLAUDE.md` §10, a data-auditor PASS is for reference only.
