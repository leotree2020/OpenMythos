# Termination check drill (data-auditor): SMOKE — NOT A RESULT

This is a drill of protocol v1 §14 / §10 step 13 (Owner's stage C item 12). The formal run writes `audit/termination_check.*`.

| Item | Value |
|---|---|
| Object | a fresh clone of the temporary bare repository `…/scratchpad/smoke_evidence/smoke_remote/leotree2020/OpenMythos.git`, branch `metrix-e1-v1-protocol-v1`, HEAD `e30ab44b10439afb9117a0c3525eafb19f0ca655` (34 commits; the clone is `metrix/e1-v1/audit/tmp_drill_clone`, which is temporary and not committed). After cloning, nothing else under `smoke_evidence` and nothing under the repository's `results/` was read by the drill. |
| Code under review | staged tree `c4d8c691ec7c169354f25f673e29fa2de1d716b2` (HEAD `5ebe3190…`). The smoke ran on tree `5d0a8585…`, which differs from it only in the 4 smoke output files (`stdout/impl_c/ic_w2_0_object.txt`). |
| Environment | host `vm` (Claude Code cloud container, CPU only), Python 3.13.18 (`scratchpad/venv`). No model weights were loaded and no TEST data was read. |
| Script | `metrix/e1-v1/audit/termination_check.py`. It is written by the data-auditor and imports nothing from the Executor's code. |
| Complete stdout | `metrix/e1-v1/audit/stdout/impl_c/termination_check.txt`. A second run in a separate process gave byte-identical stdout (`ic_w2_run_log.txt`). |

## The three numbers

| Count | Value |
|---|---|
| Compared items (§14 (2)) | **27,201** = 6,810 summary, gate, iso and record values + 20,391 per-unit consistency checks (correctness, prediction and top-2 gap from the 4 scores; per-fact Score / CB / EM / AllCorrect) |
| Mismatches | **0** |
| Missing items from the checklist (§14 (1)) | **0** (13 `reported_values` entries → 92 (file, field) pairs; `test_details/` is non-empty (10 files); `audit/st10_test_counts.json` is present; 3,382 items present in total, counting the deeper items each entry's text names). `audit/termination_check.*` is the output of this check. |

## What was recomputed

The rules come from the frozen protocol text and JSON files, not from the Executor's code. Floats are compared within 1e-12; fractions, integers, strings and booleans must be exactly equal.

- **Fact metrics, every dose point of all 21 runs, N, and TEST**: Acq, the per-stratum and unread accuracies, Acc_CB, AllCorrect, FPR, Spill, EM.
- **Damage**: D1-all, D1-diff, D1-same and the per-domain dNLL, PPL_degradation%, Acc_D2, D2.
- **Accounting**: steps, tokens, FLOPs (6·P·T; A's anchor term 8·P·T), and the wall-clock at each dose point from the log.
- **Checkpoints**: the save decisions of §6.7.
- **Gate D**: Z0 and G-D4 per-unit maxima and predictions; P+ and Z0 bootstraps per seed and seed-average; σ_N; the condition dictionaries.
- **MARGIN_RECORD**: m = 2σ_N; the input-record sha256 from the git object at the named commit.
- **Gate 0**: G0.1–G0.9, the 24 fact bootstraps, d0_damage, G0.8, S own-mapping.
- **Selection freeze**: curves, iso per (method, seed, t) with reasons, comparability, the DEV Gate M records, the TEST checkpoint list, and G-D5 (99 models, Spearman correlation).
- **Synthetic TEST stage**: the model list and hashes, `test_details` sha256, summaries, T1–T3, Acq_TEST and match, the TEST Gate M records, and the primary and final status.
- **Preflight**: the ST11 terms and E.
- **Experiment records**: the 20 template fields; Actual equals the Gate records.

Bootstraps follow §8 with B10–B12: `rng_rule(BOOTSTRAP_SEED, purpose)`, B = 10,000. Facts are stratified natural then random. D1 is resampled within domains in the order books, c4, fineweb, wikitext. D2 is unstratified. Percentiles follow B11.

Sensitivity of this script: 11 planted changes to copies of the clone were all reported (`stdout/impl_c/ic_w2_5_mutation.txt`). These included +1e-9 on a CI, a single fraction, a unit flag, a consistent per-unit change, +1e-6 on one window NLL, a deleted field, a removed `test_details` file, and a changed designed-run input.

## Limits of the drill

These values are recorded, not recomputable from committed per-unit values. The drill checks them for presence, limits and consistency only:

- The step 1 L1–L8 DEV counts. The data files stay in `<work>` (§14). Their hashes were checked against PROTOCOL_FROZEN in `ic_w2_4_data.txt`.
- Tensor equality for G-D1 and the checkpoint `state_sha256` values. The checkpoints are not in the repository.
- Preflight timings and peak memory.
- The synthetic ST10 counts. No TEST exists.

The formal branches are not exercised, because smoke mode fixes every Gate status to NOT_TESTED. These are the Gate D / Gate 0 / T1–T3 status words, their reasons, ST14 and ST19, and the §9.7 final status. Informationally, the formal reading of the smoke values gives: Gate D PIPELINE_NOT_QUALIFIED (G-D3 D1), and Gate 0 PIPELINE_NOT_QUALIFIED (G0.3–G0.7).

The fact order used by the B10 bootstrap is taken from the first appearance of each fact in the committed per-question lists, because `facts.jsonl` is not committed.

TEST D2 correctness is taken from the committed flag. Under V1-I30 (PENDING) no D2 answer letter is committed, so it cannot be re-derived from the 4 letter scores.

## Extra consistency checks (outside §14 (2)): 10,195 items, 42 differences (MINOR)

There are 42 differences. In both experiment records, `template["Compute accounting …"].runs[<run>].accounting.wall_seconds` equals the last dose point's wall-clock. It differs from the run record's own `accounting.wall_seconds` by up to 8.5e-5 s. The cause is the tail after the last logged step. No gate, metric, iso point or ST7/ST11 input uses it. The fix is one source for the run's wall-clock. The other extra checks all agree: the learning-rate schedule, the B3 order, the anchor schedule, and the commit order of ST13 and ST15.

## Conclusion

The drill passes: mismatches 0, missing items 0 (TERMINATION CHECK: PASS in `termination_check.txt`). Per `metrix/CLAUDE.md` §10, a data-auditor PASS is for reference only.
