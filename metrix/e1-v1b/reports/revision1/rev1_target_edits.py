"""METRIX-E1-V1B revision 1: the edits to TARGET_SPACE.json, as (JSON location, revision-1 items, old text, new text).

Text replacements on the file bytes (the hand formatting of the file is kept). Each old text must occur exactly once
when its edit is applied. Applied to TARGET_SPACE.json at 15577d89cfddba7d8522829a4cbc2c651fac2d3f they give the
revised file, which must parse as JSON; check: make_rev1_changes.py.
"""


def edits(base):
    E = []

    def ed(section, items, old, new):
        E.append((section, items, old, new))

    # l_selection (item 5)
    ed("l_selection.flow", "5", '"flow": "warmup 30 steps then constant learning rate; a learning-quantity check every 3 steps; stop at the first check with Acq >= 0.90 or after the check at step 480",',
       '"flow": "warmup 30 steps then constant learning rate; two-stage learning-quantity checks as acquisition_check (coarse every 15 steps until the first a_q >= 0.50 at step q0, then fine every 3 steps); stop at the first check with a_q >= 0.80 or after the check at step 240 (S_max) (revision 1 item 5)",')
    ed("l_selection.evaluation", "5", '"evaluation": "learning-quantity checks only: no full DEV evaluation (no D1, no D2, no TRAIN closed-book, no DEV-QA unread); no checkpoint saved; the overshoot tolerance does not apply",',
       '"evaluation": "learning-quantity checks only: no full DEV evaluation (no D1, no D2, no TRAIN closed-book, no DEV-QA unread); no checkpoint saved",')
    ed("l_selection.rule", "5", '"rule": "R = candidates with some check Acq >= 0.90 up to and including the check at step 480; |R| = 2 -> the larger learning rate (3e-4); |R| = 1 -> that candidate; R empty -> L is EXCLUDED",',
       '"rule": "R = candidates REACHED at t = 0.80 by protocol 6.4 rules 1-4 (some check a_q >= 0.80 up to and including the check at step 240, and a_q - 0.80 <= 0.05 at the first such check); |R| = 2 -> the larger learning rate (3e-4); |R| = 1 -> that candidate; R empty -> L is EXCLUDED (revision 1 item 5)",')
    # F_d0 rationale (items 2, 3)
    ed("controls.F_d0.rationale", "2,3", '"rationale": "the main F runs stop at the first Acq >= 0.90 and need not reach d0 (protocol 6.3)"',
       '"rationale": "the main F runs stop at the first a_q >= 0.80 and train at most S_max = 240 steps < d0 = 330 steps (protocol 6.3)"')
    # acquisition_check (item 4)
    ed("acquisition_check.interval_steps → coarse/fine, check_steps", "4", '''    "interval_steps": 3,
    "check_steps": "3, 6, 9, ..., up to the stop (at most 480; 160 checks)",''',
       '''    "coarse_interval_steps": 15,
    "switch_threshold": "0.50",
    "fine_interval_steps": 3,
    "check_steps": "coarse: 15, 30, 45, ... until the first check with a_q >= 0.50 (its step is q0); fine: q0 + 3, q0 + 6, ... until the stop; fine checks continue even if a_q falls below 0.50 again; the check at step 240 occurs whenever training reaches it (240 is a multiple of 15 and 3); at most 1 + (240 - 15) / 3 = 76 checks per run (revision 1 item 4)",
    "coarse_stage_rule": "a_q >= t at a coarse check is handled by protocol 6.4 rules 1-4, the overshoot tolerance included",''')
    ed("acquisition_check.applies_to", "4", '"applies_to": ["main F, L, A runs", "L selection runs", "GPU trial runs"]',
       '"applies_to": ["main F, L, A runs (two-stage)", "L selection runs (two-stage)", "GPU trial runs (checks at steps 3, 6, 9, 12 only; gpu_trial.check_steps)"]')
    # iso (items 1, 2, 3, 11)
    ed("iso.targets (+ main_comparison, secondary)", "1", '"targets": ["0.70", "0.80", "0.90"],',
       '"targets": ["0.70", "0.80"],\n    "main_comparison": "TEST, t = 0.80, D1-diff, Delta(A-F) and Delta(L-F), 97.5% intervals (unchanged)",\n    "secondary": "every comparison at t = 0.70 is secondary: conclusion words reported only (marked secondary), not in the final status; 0.90 is no comparison point and no stop or selection condition (revision 1 item 1)",')
    ed("iso.s_max_steps, s_max_passes", "3", '"s_max_steps": 480,\n    "s_max_passes": 16,', '"s_max_steps": 240,\n    "s_max_passes": 8,')
    ed("iso.never_rule", "3", '"never_rule": "no check with a_q >= t up to and including the check at step 480 -> NOT_REACHED for that seed, reason NEVER",',
       '"never_rule": "no check with a_q >= t up to and including the check at step 240 -> NOT_REACHED for that seed, reason NEVER",')
    ed("iso.stop_rule", "2", '"stop_rule": "stop after the first check with a_q >= 0.90 (and its save and full DEV evaluation), otherwise after the check at step 480",',
       '"stop_rule": "stop after the first check with a_q >= 0.80 (and its save and full DEV evaluation), otherwise after the check at step 240 (revision 1 items 2, 3)",')
    ed("iso.method_rule", "11", '"method_rule": "a method is comparable at t only if all 3 seeds are REACHED; otherwise NOT_REACHED; no extrapolation; no substitute seeds",',
       '"method_rule": "a method is comparable at t only if all 3 seeds are REACHED; otherwise NOT_REACHED; no extrapolation; no substitute seeds; a seed of a main-experiment method NOT_REACHED at 0.80 ends that method early (segments.method_early_end): its remaining seeds are NOT_RUN and the method is NOT_REACHED at 0.80 and 0.70",')
    ed("iso.arithmetic", "4", '"arithmetic": "exact (fractions.Fraction) for a_q, Acq, TEST acquisition, t, the tolerances and every comparison of protocol 6.4 and 6.5",',
       '"arithmetic": "exact (fractions.Fraction) for a_q, Acq, TEST acquisition, t, the tolerances, the switch threshold 0.50 and every comparison of protocol 6.3 (switch and stop), 6.4 and 6.5",')
    # checkpoint retention disk (item 7)
    ed("checkpoint_retention.disk", "7", '"disk": "upper bound about 249 GB (protocol section 12); rent >= 300 GB suggested; ST18 unchanged"',
       '"disk": "upper bound about 207.5 GB: 30 full checkpoints x 6.88 GB + 8 L adapters x 0.14 GB (protocol section 12); rent >= 250 GB suggested (1.2 x the bound rounded up to 50 GB); ST18 unchanged"')
    # training contract (items 2, 3, 4, 11)
    ed("training_contract.length", "2,3", '''      "F": "to the first check with Acq >= 0.90, at most 480 steps",
      "L": "to the first check with Acq >= 0.90, at most 480 steps",
      "A": "to the first check with Acq >= 0.90, at most 480 steps",
      "L_selection": "to the first check with Acq >= 0.90, at most 480 steps",''',
       '''      "F": "to the first check with a_q >= 0.80, at most 240 steps",
      "L": "to the first check with a_q >= 0.80, at most 240 steps",
      "A": "to the first check with a_q >= 0.80, at most 240 steps",
      "L_selection": "to the first check with a_q >= 0.80, at most 240 steps",''')
    ed("training_contract.example_order", "3", "k = 1..16 at most; batches are consecutive slices (interpretation B3)",
       "k = 1..11 at most (main runs and L selection at most 8 passes); batches are consecutive slices (interpretation B3)")
    ed("training_contract.stop", "2,3,11", '"stop": "main runs and L selection: after the first check with Acq >= 0.90 or after the check at step 480; others: their training length",',
       '"stop": "main runs and L selection: after the first check with a_q >= 0.80 or after the check at step 240; others: their training length; main runs: seeds of a method that ended early are NOT_RUN (segments.method_early_end)",')
    ed("training_contract.numbering", "3", "this version uses at most s = 1..480, k = 1..16",
       "this version uses at most s = 1..330, k = 1..11 (main runs and L selection at most s = 1..240, k = 1..8)")
    # compute matching (item 8)
    ed("compute_matching.recorded", "8", '"recorded": "cumulative fact tokens, anchor tokens, steps, FLOPs and wall-clock at every check and every s_t (Pilot section 10, interpretation B18)"',
       '"recorded": "cumulative fact tokens, anchor tokens, steps, FLOPs and wall-clock at every check, every s_t and at the end of F@d0, S, Y, Z0, P+ (Pilot section 10, interpretation B18; protocol section 11)"')
    # gpu (items 7, 9, 11h)
    ed("gpu.hardware.device_name_rule", "9", "otherwise the trial is redone on the current machine first (protocol section 10 step 1, ST9)",
       "otherwise the trial is redone on the current machine first, with an Owner approval committed under approvals/ (event gpu_trial_redo) (protocol section 10 steps T and 1, ST9)")
    ed("gpu.gpu_hours_limit_suggested (+ rule), gpu_hours_limit_alternative", "7", '"gpu_hours_limit_suggested": 21.5,\n    "gpu_hours_limit_alternative": "18.5 (if the planning value t_chk = 20.13 s is adopted)",',
       '"gpu_hours_limit_suggested": 10.5,\n    "gpu_hours_limit_rule": "smallest H with E <= 0.875 H at t_chk = 25 s, rounded up to 0.5 h (revision 1 item 7): 9.102 / 0.875 = 10.402 -> 10.5; with H = 10.5 the ST11 bound 9.1875 h holds for a measured t_chk <= 25.37 s",\n    "gpu_hours_limit_alternative": "9.5 (if the planning value t_chk = 20.13 s is adopted)",')
    ed("gpu.st11_estimate (+ st11_counts)", "7", '"st11_estimate": "E = [G + 31 t_load + 5580 t_F + 2400 t_L + 1440 t_A + 1760 t_chk + 47 t_ev + 42 t_save + 43 t_reload + 28 * 1.26 t_ev + 9 * 0.53 t_ev] / 3600 hours, with the preflight measurements (protocol section 12)",',
       '"st11_estimate": "E = [G + 31 t_load + 4860 t_F + 1200 t_L + 720 t_A + 836 t_chk + 38 t_ev + 33 t_save + 34 t_reload + 19 * 1.26 t_ev + 9 * 0.53 t_ev] / 3600 hours, with the preflight measurements (protocol section 12)",\n    "st11_counts": "upper bounds: every main and L-selection run switches to fine checks at the coarse check of step 15 and trains to 240 steps (76 checks per run, 11 runs); at most 2 s_t per main run (18); at most 18 checkpoints in the TEST list; not reduced by early stops (revision 1 items 7, 11h)",')
    ed("gpu.estimate_hours (+ expected_hours_reference)", "7", '"estimate_hours": {"t_chk_20.13": 14.114, "t_chk_25.0": 16.497},',
       '"estimate_hours": {"t_chk_15.0": 6.771, "t_chk_20.13": 7.968, "t_chk_25.0": 9.102, "t_chk_30.0": 10.267},\n    "expected_hours_reference": {\n      "status": "reference only; in no threshold; not used by ST11 (revision 1 items 7, 11h)",\n      "basis": "t_chk 25 s; F and A stop at the upper end of the s_0.80 interval implied by the v1 records (F 180, 180, 180; A 180, 120, 180) and switch to fine checks at the earliest step those records allow (F 105, A 75); L selection and main L to 240 steps; s_t, saves, reloads and the TEST list as the upper bound",\n      "L_checks_upper_bound": 7.253,\n      "L_coarse_checks_only": 5.169,\n      "per_segment_hours": {"columns": ["upper bound", "expected (L checks upper)", "expected (L coarse only)"], "1": [0.607, 0.607, 0.607], "2": [0.682, 0.682, 0.682], "3": [1.091, 1.091, 0.258], "4": [1.865, 0.936, 0.936], "5": [1.910, 0.991, 0.991], "6": [1.862, 1.862, 0.612], "7": [0.0, 0.0, 0.0], "TEST": [1.084, 1.084, 1.084], "total": [9.102, 7.253, 5.169]}\n    },')
    ed("gpu_trial.gpu_hours_cap_scope", "9", '"gpu_hours_cap_scope": "per trial (a redone trial counts separately)",',
       '"gpu_hours_cap_scope": "per trial; one trial per machine; a BLOCKED trial is not redone on the same machine; a redo after a change of machine needs an Owner approval committed under approvals/ (event gpu_trial_redo), one approval per redo (revision 1 item 9)",')
    # final status (item 11)
    ed("final_status (+ early_stop); segments (new)", "11", '"replaces": "v1 protocol section 9.7 item 3"\n  },',
       '"replaces": "v1 protocol section 9.7 item 3",\n    "early_stop": "ST21 or ST22 -> final status NOT_REACHED; TEST not generated or evaluated (protocol section 13; revision 1 items 11d, 11e)"\n  },\n  "segments": {\n    "source": "protocol section 10, segments and early stop (revision 1 item 11, Owner 2026-12-04)",\n    "order": [\n      {"segment": "T", "content": "GPU trial (step T)"},\n      {"segment": "1", "content": "steps 1-5, to Gate D and MARGIN_RECORD"},\n      {"segment": "2", "content": "steps 6-7: F@d0, S, Y and Gate 0"},\n      {"segment": "3", "content": "step 7a: L selection"},\n      {"segment": "4", "content": "main F, seeds 101, 202, 303"},\n      {"segment": "5", "content": "main A, seeds 101, 202, 303"},\n      {"segment": "6", "content": "main L, seeds 101, 202, 303; skipped if L is EXCLUDED"},\n      {"segment": "7", "content": "step 9: selection freeze record"}\n    ],\n    "commit_rule": "at the end of each segment all its records, with the full sequence of check steps q and values a_q, are committed and pushed before the next segment",\n    "decisions": "the early-stop conditions (method_early_end, ST21, ST22) are fixed numeric decisions executed by the program on DEV only (a_q), never on damage values; the Review Gate\'s look at pushed records between segments is a second check, not a gate; the program does not wait",\n    "method_early_end": "a seed of a main-experiment method NOT_REACHED at t = 0.80 (NEVER or OVERSHOOT) -> the method is not comparable at 0.80; its seeds not yet run are not run (NOT_RUN, reason recorded); go to the next segment; the method is also NOT_REACHED at t = 0.70",\n    "ST21": "at the end of segment 4, F not comparable at t = 0.80 -> stop; segments 5 and 6 not run; selection freeze record written; final status NOT_REACHED; TEST not generated or evaluated",\n    "ST22": "after segments 5 and 6, A and L both not comparable at t = 0.80 (L EXCLUDED included) -> stop; selection freeze record written; final status NOT_REACHED; TEST not generated or evaluated",\n    "not_a_stop": "L EXCLUDED does not stop the run (A-F remains comparable); ST3, ST19, ST20 and Gate D unchanged",\n    "termination_check": "after ST21, ST22 or a method_early_end: PASS_EARLY_STOP handling (protocol section 14); segments not executed listed as NOT_PRODUCED, seeds not run as NOT_RUN",\n    "estimate": "the ST11 formula is not reduced by early stops; per-segment expected GPU hours in gpu.expected_hours_reference"\n  },')
    # counts (items 7, 11)
    ed("counts.total_training_runs (+ note)", "7", '"total_training_runs": 26,', '"total_training_runs": 26,\n    "total_training_runs_note": "upper bound; fewer after a method_early_end, ST21 or ST22",')
    ed("counts.learning_quantity_checks_upper_bound, full_dev_evaluations_upper_bound (+ 3 counts)", "7", '"learning_quantity_checks_upper_bound": 1760,\n    "full_dev_evaluations_upper_bound": 47,',
       '"checks_per_run_upper_bound": 76,\n    "learning_quantity_checks_upper_bound": 836,\n    "s_t_per_main_run_upper_bound": 2,\n    "full_dev_evaluations_upper_bound": 38,\n    "test_list_checkpoints_upper_bound": 18,')
    # pending (item 7)
    ed("pending[H]", "7", '{"field": "gpu.gpu_hours_limit (H)", "status": "PENDING_OWNER", "suggested": 21.5, "basis": "1.3 x E (16.497 h at t_chk 25 s) = 21.446 h rounded up to 0.5 h; protocol section 15 item 1"},',
       '{"field": "gpu.gpu_hours_limit (H)", "status": "PENDING_OWNER", "suggested": 10.5, "basis": "smallest H with E (9.102 h at t_chk 25 s) <= 0.875 H: 10.402 h rounded up to 0.5 h (revision 1 item 7); protocol section 15 item 1"},')
    # reported values (items 5, 6, 8, 11)
    ed("reported_values[runs]", "8,11", '"value": "every training run: configuration and seed; per check a_q and the 240 learned-fact Scores (main runs);',
       '"value": "every training run: configuration and seed; per check the step q, a_q and the 240 learned-fact Scores, and q0 (main runs);')
    ed("reported_values[runs] compute accounting", "8", "Acc_c, D2c; per-unit Score, CB, window NLL, D2 letter scores); compute accounting at every check and s_t; checkpoint state_sha256; finite flags",
       "Acc_c, D2c; per-unit Score, CB, window NLL, D2 letter scores); compute accounting at every check, every s_t and at the end of F@d0, S, Y, Z0, P+; checkpoint state_sha256; finite flags")
    ed("reported_values[l_selection]", "5", '"value": "L selection: per candidate every check a_q and the 240 learned-fact Scores, stop step, first step with Acq >= 0.90 or null, compute accounting; selected learning rate or EXCLUDED"',
       '"value": "L selection: per candidate every check step q, a_q and the 240 learned-fact Scores, q0, stop step, status at t = 0.80 (s_0.80 and a_{s_0.80}, or NOT_REACHED with reason), compute accounting; selected learning rate or EXCLUDED"')
    ed("reported_values[selection_freeze_record]", "6,11", 'G-D5; TEST checkpoint list", "file": "metrix/e1-v1b/results/selection_freeze_record.json", "field": "l_selection, iso, comparable, dev_comparisons, d2c, g_d5, test_checkpoints"}',
       'G-D5; TEST checkpoint list; seeds NOT_RUN with reason; stop code ST21 or ST22 and final status NOT_REACHED when triggered; report only: per main F and A run, a_q at steps 30, 60, 90, 120, 180 (those reached) beside the v1 rerun dose-point Acq and whether they are equal (protocol V, determinism)", "file": "metrix/e1-v1b/results/selection_freeze_record.json", "field": "l_selection, iso, comparable, dev_comparisons, d2c, g_d5, test_checkpoints, not_run, early_stop, v1_equality"}')
    ed("reported_values[termination check]", "11", "PASS or PASS_EARLY_STOP with NOT_PRODUCED items",
       "PASS or PASS_EARLY_STOP with NOT_PRODUCED and NOT_RUN items")


    return E


def apply(doc, E):
    for section, items, old, new in E:
        n = doc.count(old)
        if n != 1:
            raise ValueError("edit %s (%s): old text occurs %d times" % (section, items, n))
        doc = doc.replace(old, new)
    return doc
