## Termination check for METRIX-E1-V1B (protocol §10 step 13 and §14, ST17): PASS

The independent recomputation matches every record: 405,539 values compared, 0 mismatches, 0 missing report-list items. No run ended early, so the result is plain PASS, not PASS_EARLY_STOP.

I ran on host `03c8e42e1167` using only CPU and the Python standard library (`python3 -I -B`, bootstraps split across 96 processes). No model weights or tokenizer were loaded and no GPU was used. The script does not import or call any Executor code.

### Files (in the main workspace; nothing committed)
- `/root/OpenMythos/metrix/e1-v1b/audit/termination_check.formal.py` — the script
- `/root/OpenMythos/metrix/e1-v1b/audit/termination_check.formal.txt` — its complete stdout, written with `tee`; exit 0
- `/root/OpenMythos/metrix/e1-v1b/audit/termination_check.formal.md` — the conclusion
- `/root/OpenMythos/metrix/e1-v1b/audit/termination_check.formal.json` — `{"result":"PASS","compared":405539,"mismatches":0,"missing":0,"clone_head":"59e75c01a4714363cbf71ed56d5ff10485355f56",...}`

Command: `python3 -I -B metrix/e1-v1b/audit/termination_check.formal.py --clone /root/metrix-run/termination_clone --json-out metrix/e1-v1b/audit/termination_check.formal.json --workers 96 2>&1 | tee metrix/e1-v1b/audit/termination_check.formal.txt`

### Clone
- Created with `git clone --branch metrix-e1-v1b-protocol-v1 https://github.com/leotree2020/OpenMythos.git /root/metrix-run/termination_clone`; the directory is kept.
- HEAD is `59e75c01a4714363cbf71ed56d5ff10485355f56`, the same as the remote branch head, and its working tree is clean.
- I did not access `/root/metrix-run/work`.

### Counts
| Item | Value |
|---|---|
| Values compared | 405,539 |
| – unit values recomputed from the scores | 385,520 |
| – summaries, CIs, a_q/s_t, iso, match, words and statuses | 20,019 |
| Mismatches | 0 |
| Missing report-list items | 0 (15 of 16 present; item 16, `audit/termination_check.*`, is this check's own output) |

### Main comparison (TEST, t = 0.80, D1-diff, 97.5% interval)
m(D1-diff) = 0.05550618047445364.

| Comparison | Point estimate | 97.5% interval | Seeds 101 / 202 / 303 | Word |
|---|---|---|---|---|
| Δ(A−F) | −0.587717202836015 | [−0.629891400638482, −0.546855715663541] | −0.627700 / −0.465901 / −0.669551 (all < 0) | superior |
| Δ(L−F) | +0.259646678606375 | [+0.242757332418906, +0.276386822326843] | +0.421199 / +0.126289 / +0.231452 (all > m) | inferior |

### TEST match check (exact fractions, τ_TEST = 0.05)
| t | Acq_TEST(F) | Acq_TEST(A) | A − F | Acq_TEST(L) | L − F | Status |
|---|---|---|---|---|---|---|
| 0.80 | 49/60 = 0.816667 | 1807/2160 = 0.836574 | +43/2160 = +0.019907 | 179/216 = 0.828704 | +13/1080 = +0.012037 | A and L MATCHED |
| 0.70 | 1571/2160 = 0.727315 | 269/360 = 0.747222 | +43/2160 = +0.019907 | 311/432 = 0.719907 | −1/135 = −0.007407 | A and L MATCHED |

### Other TEST comparison words (all secondary)
| Metric | A−F 0.70 | A−F 0.80 | L−F 0.70 | L−F 0.80 |
|---|---|---|---|---|
| D1-all | superior | superior | inferior | inferior |
| D1-diff | superior | (primary, above) | inferior | (primary, above) |
| D1-same | superior | superior | inferior | inferior |
| D2 | inconclusive | inferior | inconclusive | non-inferior |

- D2 is QUALIFIED under Gate D, so D2 comparisons get words.
- D1-books, D1-c4 and D1-wikitext get no word because they are per-domain metrics.
- D2c is report only, with no word or CI. Seed-average ΔD2c(A−F) is 0.05375 at 0.70 and 0.0675 at 0.80; ΔD2c(L−F) is 0.023333 at 0.70 and 0.013333 at 0.80.

### Final status
- Gate D PASS (D2 QUALIFIED), Gate 0 PASS and T1–T3 PASS.
- Both primary comparisons have a word, so the final status is **PASS** (A−F superior, L−F inferior). This matches `test_evaluation_result.json: final`.
- Selection freeze shows all (method, t) pairs COMPARABLE. The s_t values match the record:
  - F: 117/117/123 at 0.70 and 132/135/135 at 0.80
  - A: 114/99/114 and 126/114/144
  - L: 192/213/174 and 207/240/204
- L learning-rate selection: only 3e-4 reached 0.80 (1e-4 was NEVER), so 3e-4 was selected.

### Why PASS
- Steps 1–12 were all executed and no seed was NOT_RUN or ended early.
- Every report-list file and field exists.
- Every value that can be derived from the committed unit-level data matches the record within the agreed tolerances.

### What was not recomputed
These are measurements that cannot be derived from the unit values, so I only checked that they exist and agree across records:
- timings and memory peaks
- `state_sha256` values (checked for cross-record agreement)
- Z0 tensor-by-tensor equality
- data file hashes (compared with the manifest reference hashes)
- the L1–L8 DEV counts (checked that they are within their limits)

### Detection test
I made a local copy of the clone in the session scratchpad and injected 7 changes: a CI endpoint, an a_q, a D2 `correct` flag, a Gate 0 CI, an s_t, and a conclusion word (two of these changed the same file in two places). The script caught all 7 and also flagged the copy's dirty working tree, giving FAIL. The copy is not in the repo.

### Findings
- **BLOCKER:** none.
- **MAJOR:** none.
- **MINOR-1:** `facts.jsonl` is not in the repo, so the bootstrap uses the fact order of the committed question rows. DATA_MANIFEST describes `dev_qa` as "fact order, then template order", and every fact-level CI recomputed with this order matches the record exactly.
- **MINOR-2:** while debugging I ran `py_compile`, which created `metrix/e1-v1b/audit/__pycache__/termination_check.formal.cpython-312.pyc`. Root `.gitignore` line 76 ignores it, and I did not delete it because deleting files is not allowed. When committing, add only `audit/termination_check.formal.*`. `git check-ignore -v` on those four files prints nothing.
- **Note:** `metrix/CLAUDE.md` §10 still lists data-auditor as "pending verification", so under that section this PASS is for reference only. When the result is reported, state that PASS means the experiment produced valid comparison results and does not mean any method is better. Also state that L−F was not obtained under an equal tuning budget.

C1 scope (accidental double TEST evaluation, or TEST evaluated when ST10 does not hold): the TEST file hashes in the marker equal those in `st10_record`, the L6 and L8 counts equal the data-auditor's counts, and there is a single test-evaluate result. Nothing was found in this scope.

### `git status --short` (main workspace, after the run)
```
?? metrix/e1-v1b/audit/termination_check.formal.json
?? metrix/e1-v1b/audit/termination_check.formal.md
?? metrix/e1-v1b/audit/termination_check.formal.py
?? metrix/e1-v1b/audit/termination_check.formal.txt
?? metrix/e1-v1b/reviews/59e75c01a4714363cbf71ed56d5ff10485355f56/
```
The `reviews/59e75c01…/` directory was already untracked before I started. The ignored `__pycache__/` appears only with `--ignored`.

结论：PASS