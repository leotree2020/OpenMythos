"""Every protocol value the modules of METRIX E1-V1B use, read from the frozen files.

Implementation Task Order of E1-V1B part 一 (code copied from v1 and rewritten; no protocol number written into the
code) and the inherited red line of v1 (thresholds, tolerances, seeds, hashes, templates and the constants of the
ST11 formula are read from the frozen files). Sources, all bytes of the freeze commits through
metrix_e1v1b.frozen.Frozen:
  TARGET_SPACE.json    (replaces v1's DOSE_SPACE.json; v1b section 0) sections 4, 6.3, 6.4, 6.7, 6.9, 10 T, 11, 12:
                       methods, controls, F@d0, L selection, acquisition checks, iso rules, checkpoint rule, training
                       contract, GPU hours, GPU trial, segments, counts
  DAMAGE_MANIFEST.json sections 7, 8, 9.4: D1 domains and anchor groups, D2 letters, statistics, Gate D, margin,
                       comparisons (copied from v1, unchanged)
  DATA_MANIFEST.json   section 0 / 5: input conventions, seeds, anchor schedule, fact counts (copied from v1)
  v1b protocol text    the replaced and new clauses: 6.4 rule 9 (exact rationals), 9.1 G0.9, 10 steps 2 and 6
                       (preflight, ST3), 11 (FLOPs), 12 (H, ST11 formula)
  v1 protocol text     (v1 freeze commit) the clauses v1b keeps: section 0 (determinism), 7.5, 8, 9.1 (G0.1-G0.8,
                       T1-T3), 9.4, 9.6, 13 ST18
  the E1-PILOT freeze commit (git cat-file; v1 "沿用 Pilot"): SEARCH_SPACE.json hardware check (ST8, V1-I8), the
                       protocol text (the section 10 record template, the section 11 stop rows, the section 8 "过难"
                       bound; contract.Pilot).

Where a value is written inside a sentence, the whole sentence is matched (re.fullmatch) and the number taken from it:
a sentence that differs from the one this implementation was written for stops with IMPLEMENTATION_FAIL, so a changed
rule is never read with a stale meaning. Numbers the frozen files repeat are compared with each other.

Copied from metrix/e1-v1/src/metrix_e1v1/contract.py (commit a8de7a43; SUBMISSION_NOTE.md) and rewritten: the method
table, the acquisition checks and iso rules (replacing the dose ladder), L selection, F@d0, GPU trial, segments and
the ST11 formula are those of v1b; the inherited parsers read the v1 text.
"""
import json
import re
from dataclasses import dataclass
from fractions import Fraction

from . import frozen as FZ
from .errors import STATUSES, ImplementationFail

NUM = r"([0-9]+(?:\.[0-9]+)?(?:e-?[0-9]+)?)"
PILOT_REL = "metrix/e1-pilot"


def _fm(pattern, text, what):
    m = re.fullmatch(pattern, text)
    if m is None:
        raise ImplementationFail("frozen text of %s is %r; the implementation expects the form %r" % (what, text, pattern))
    return m


def fullmatch_frozen(pattern, text, what):
    """Public form of the sentence match (other modules read their own frozen sentences with it)."""
    return _fm(pattern, text, what)


def _eq(a, b, what):
    if a != b:
        raise ImplementationFail("%s: the frozen files disagree (%r vs %r)" % (what, a, b))
    return a


def protocol_row(text, key):
    """The single Markdown table row of `text` whose first cell is `key`, without '| key | ' and the final ' |'."""
    rows = [ln for ln in text.split("\n") if ln.startswith("| %s | " % key)]
    if len(rows) != 1:
        raise ImplementationFail("protocol table row %s: found %d rows, expected 1" % (key, len(rows)))
    return rows[0][len("| %s | " % key):-len(" |")]


def protocol_line(text, start):
    """The single line of `text` that starts with `start`."""
    rows = [ln for ln in text.split("\n") if ln.startswith(start)]
    if len(rows) != 1:
        raise ImplementationFail("protocol line starting %r: found %d, expected 1" % (start, len(rows)))
    return rows[0]


def exact(x):
    """A frozen decimal as an exact rational: the shortest repr of the JSON float (0.7 -> Fraction('0.7'))."""
    return Fraction(repr(x)) if isinstance(x, float) else Fraction(x)


# --------------------------------------------------------------------------------------- methods (sections 4, 11)

# The arms that train. "code" is the training code path (train.py): F (all parameters, CE), L (LoRA adapter, CE),
# A (all parameters, CE + lambda KL). The main runs F, L, A and the L selection make the two-stage acquisition checks
# (protocol 6.3, 6.9); F@d0, S, Y, Z0, P+ run their fixed length; the GPU trial arms run 12 steps with checks at
# 3, 6, 9, 12 (protocol 10 step T).
MAIN = ("F", "A", "L")              # protocol 10 a: the order of the main experiment is F, A, L
CODE = {"F": "F", "L": "L", "A": "A", "F_d0": "F", "S": "F", "Y": "F", "Z0": "F", "P+": "F", "L_select": "L",
        "trial_F": "F", "trial_L": "L", "trial_A": "A"}


@dataclass(frozen=True)
class Method:
    """One trained arm."""
    name: str
    code: str                       # F / L / A training code path
    corpus: str                     # data file
    batch: int
    passes: int                     # passes of the order schedule the run may use (8 for 240 steps; 11; 2; 1)
    max_steps: int                  # the training length: S_max for the check arms, the fixed length otherwise
    learning_rate: float            # None: given per run (L: protocol 6.9; L selection and trial L: the candidate)
    weight_decay: float
    seeds: tuple
    checks: str                     # "two_stage" (main, L selection), "trial" (GPU trial), None
    full_eval: str                  # "s_t" (main), "end" (F@d0, S, Y, Z0, P+), "trial" (forced at step 6), None
    lora_rank: int = None           # L, L selection, trial L
    lora_alpha: int = None
    anchor_lambda: float = None     # A, trial A


@dataclass(frozen=True)
class Training:
    betas: tuple
    eps: float
    steps_per_pass: int
    order_purpose: str              # "order:<k>"
    warmup_steps: int
    grad_clip_norm: float
    grad_accumulation: int
    lora_modules: tuple
    lora_layers: int
    lora_dropout: float
    lora_alpha_per_rank: int
    anchor_docs_per_step: int
    anchor_n_docs: int
    anchor_schedule: tuple          # (multiplier, modulus, i_max)
    endoftext_id: int
    corpus_rows: dict               # data file -> number of rows per pass


@dataclass(frozen=True)
class Iso:
    """Protocol 6.2-6.4, 6.7 (TARGET_SPACE.json iso, acquisition_check, d0)."""
    targets: tuple                  # t (exact): 0.70, 0.80
    stop_level: Fraction            # 0.80: stop after the first check with a_q >= it (protocol 6.3)
    tau_os: Fraction                # overshoot tolerance 0.05
    tau_test: Fraction              # 0.05
    switch: Fraction                # 0.50: coarse -> fine
    coarse: int                     # 15
    fine: int                       # 3
    s_max: int                      # 240
    max_checks: int                 # 76
    d0_passes: int                  # 11
    d0_steps: int                   # 330
    reasons: tuple                  # NEVER, OVERSHOOT, EXCLUDED
    always_saved: tuple             # protocol 6.7 "另外总是保存"


@dataclass(frozen=True)
class LSelection:
    """Protocol 6.9 (TARGET_SPACE.json l_selection)."""
    candidates: tuple               # learning rates, in run order (1e-4 first)
    seed: int                       # L_SELECT_SEED 404
    rank: int
    alpha: int
    weight_decay: float


@dataclass(frozen=True)
class GpuTrial:
    """Protocol 10 step T (TARGET_SPACE.json gpu_trial)."""
    seed: int                       # TRIAL_SEED 909
    arms: tuple                     # ((code, learning rate), ...) in order: F 3e-5, L 1e-4, L 3e-4, A 1e-4
    steps: int                      # 12
    check_steps: tuple              # 3, 6, 9, 12
    forced_after: int               # 6: forced save + full DEV evaluation after the check of this step
    memory_fraction: Fraction       # 0.80
    hours_cap: float                # 0.5


SEGMENTS = ("T", "1", "2", "3", "4", "5", "6", "7")


def _target_sentences(ts):
    """Sentences of TARGET_SPACE.json whose meaning the implementation relies on (fullmatch; a changed sentence is
    IMPLEMENTATION_FAIL)."""
    ac, iso = ts["acquisition_check"], ts["iso"]
    _fm(r"coarse: 15, 30, 45, \.\.\. until the first check with a_q >= 0\.50 \(its step is q0\); fine: q0 \+ 3, q0 \+ 6, "
        r"\.\.\. until the stop; fine checks continue even if a_q falls below 0\.50 again; the check at step 240 occurs "
        r"whenever training reaches it \(240 is a multiple of 15 and 3\); at most 1 \+ \(240 - 15\) / 3 = 76 checks per "
        r"run \(revision 1 item 4\)", ac["check_steps"], "acquisition_check.check_steps")
    _fm(r"a_q >= t at a coarse check is handled by protocol 6\.4 rules 1-4, the overshoot tolerance included",
        ac["coarse_stage_rule"], "acquisition_check.coarse_stage_rule")
    _fm(r"Acq = Acc\(DEV-QA, learned\): 240 learned facts, 480 questions x 4 candidates, fact-level mean of Score "
        r"\(protocol section 5\)", ac["quantity"], "acquisition_check.quantity")
    _eq(ac["not_computed"], ["DEV-QA unread", "TRAIN closed-book", "D1", "D2", "EM"], "acquisition_check.not_computed")
    _fm(r"after the optimizer update of step q; model\.eval\(\), torch\.no_grad\(\), float32 without autocast; changes "
        r"no parameter, gradient, optimizer state or random stream", ac["mode"], "acquisition_check.mode")
    _fm(r"smallest check step q with a_q >= t", iso["s_t"], "iso.s_t")
    _fm(r"at s_t: save a checkpoint \(state_sha256\) and run a full DEV evaluation \(with D1 and D2\) in place; one "
        r"checkpoint and one evaluation serve every t first crossed at the same check", iso["save_and_evaluate"],
        "iso.save_and_evaluate")
    _fm(r"a_\{s_t\} - t > 0\.05 -> NOT_REACHED for that seed, reason OVERSHOOT \(checkpoint saved, evaluated and "
        r"reported, not compared\)", iso["overshoot_rule"], "iso.overshoot_rule")
    _fm(r"no check with a_q >= t up to and including the check at step 240 -> NOT_REACHED for that seed, reason NEVER",
        iso["never_rule"], "iso.never_rule")
    _fm(r"stop after the first check with a_q >= 0\.80 \(and its save and full DEV evaluation\), otherwise after the "
        r"check at step 240 \(revision 1 items 2, 3\)", iso["stop_rule"], "iso.stop_rule")
    _fm(r"a method is comparable at t only if all 3 seeds are REACHED; otherwise NOT_REACHED; no extrapolation; no "
        r"substitute seeds; a seed of a main-experiment method NOT_REACHED at 0\.80 ends that method early "
        r"\(segments\.method_early_end\): its remaining seeds are NOT_RUN and the method is NOT_REACHED at 0\.80; after "
        r"the early end its status at 0\.70 is still decided by this rule, a seed NOT_RUN counting as not REACHED at "
        r"every t: comparable at 0\.70 if the last seed \(303\) triggered the early end and all three seeds are REACHED "
        r"at 0\.70, not comparable if any seed is NOT_RUN \(revision 2 item 1\)", iso["method_rule"], "iso.method_rule")
    _fm(r"per unit, the value on the s_t checkpoint of each seed; the method damage at t is the mean over the 3 seeds "
        r"\(per unit first, then bootstrap\); no interpolation weight w", iso["damage_at_t"], "iso.damage_at_t")
    _eq(iso["dev_only"], True, "iso.dev_only")
    _fm(r"\|Acq_TEST\(X, t\) - Acq_TEST\(F, t\)\| > 0\.05, Acq_TEST = mean over the 3 seeds of Acc\(X_s@s_t, TEST-QA, "
        r"learned\) -> MATCH_FAILED", iso["tau_test_rule"], "iso.tau_test_rule")
    sg = ts["segments"]
    _eq([x["segment"] for x in sg["order"]], list(SEGMENTS), "segments.order")
    _fm(r"at the end of each segment all its records, with the full sequence of check steps q and values a_q, are "
        r"committed and pushed before the next segment", sg["commit_rule"], "segments.commit_rule")
    _fm(r"the early-stop conditions \(method_early_end, ST21, ST22\) are fixed numeric decisions executed by the program "
        r"on DEV only \(a_q\), never on damage values; the Review Gate's look at pushed records between segments is a "
        r"second check, not a gate; the program does not wait", sg["decisions"], "segments.decisions")
    _fm(r"at the end of segment 4, F not comparable at t = 0\.80 -> stop; segments 5 and 6 not run \(the seeds of A, and "
        r"of L unless L is EXCLUDED, are NOT_RUN; protocol 6\.8 item 2, 9\.6; revision 2 item 4c\); selection freeze "
        r"record written; final status NOT_REACHED; TEST not generated or evaluated", sg["ST21"], "segments.ST21")
    _fm(r"after segments 5 and 6, A and L both not comparable at t = 0\.80 \(L EXCLUDED included\) -> stop; selection "
        r"freeze record written; final status NOT_REACHED; TEST not generated or evaluated", sg["ST22"], "segments.ST22")
    _fm(r"L EXCLUDED does not stop the run \(A-F remains comparable\); ST3, ST19, ST20 and Gate D unchanged",
        sg["not_a_stop"], "segments.not_a_stop")
    fs = ts["final_status"]
    _fm(r"Gate 0, Gate D and T1-T3 pass and at least one of \{A-F, L-F\} \(TEST, t = 0\.80, D1-diff, 97\.5% interval\) "
        r"has a conclusion word -> PASS, listing each comparison's word or status; neither has a word -> NOT_REACHED if "
        r"either is NOT_REACHED, otherwise MATCH_FAILED", fs["rule"], "final_status.rule")
    _fm(r"ST21 or ST22 -> final status NOT_REACHED; TEST not generated or evaluated \(protocol section 13; revision 1 "
        r"items 11d, 11e\)", fs["early_stop"], "final_status.early_stop")
    _eq(ts["pending"], [], "TARGET_SPACE.json pending")


def _training_and_methods(fz):
    ts, dm = fz.target_space, fz.data_manifest
    tc = ts["training_contract"]
    b1, b2, eps = _fm(r"AdamW, betas \(%s, %s\), eps %s" % (NUM, NUM, NUM), tc["optimizer"], "optimizer").groups()
    purpose, kmax, kmain = _fm(
        r"one permutation of the corpus per pass from rng_rule\(<seed>, '(order:<k>)'\), k = 1\.\.(\d+) at most \(main "
        r"runs and L selection at most (\d+) passes\); batches are consecutive slices \(interpretation B3\)",
        tc["example_order"], "example_order").groups()
    _fm(r"one statement per sequence followed by <\|endoftext\|>; pad on the right to the longest sequence in the batch; "
        r"padding excluded from the loss", tc["sequence"], "sequence")
    _fm(r"token-weighted CE over all non-padding target positions \(interpretation B4\); A adds the anchor KL term of "
        r"Pilot section 4", tc["loss"], "loss")
    warm = int(_fm(r"linear from 0 over the first (\d+) steps \(pass 1\)", tc["warmup"], "warmup").group(1))
    _fm(r"constant after warmup \(no decay\)", tc["scheduler"], "scheduler")
    _fm(r"per method / control config; applied to 2-D weight matrices only, tied embedding included \(interpretation B7\)",
        tc["weight_decay"], "weight_decay")
    clip = float(_fm(r"global norm %s" % NUM, tc["gradient_clipping"], "gradient_clipping").group(1))
    _fm(r"bfloat16 autocast with float32 master weights and optimizer state; evaluation and learning-quantity checks "
        r"float32 without autocast", tc["precision"], "precision")
    _fm(r"main runs: full DEV evaluation in place at every s_t; F@d0, S, Y, Z0, P\+: at the end of training; L selection: "
        r"none", tc["evaluation"], "training_contract.evaluation")
    _fm(r"main runs and L selection: after the first check with a_q >= 0\.80 or after the check at step 240; others: their "
        r"training length; main runs: seeds of a method that ended early are NOT_RUN \(segments\.method_early_end\)",
        tc["stop"], "training_contract.stop")
    spp = tc["steps_per_pass"]
    _eq(warm, spp, "warmup steps vs one pass (protocol 11: the first pass)")
    _eq(tc["gradient_accumulation"], 1, "gradient_accumulation (only 1 is implemented)")
    mj, controls, ls, gt = ts["methods"], ts["controls"], ts["l_selection"], ts["gpu_trial"]
    lora = _fm(r"base frozen; LoRA on ([a-z_, ]+) of all (\d+) layers; alpha = (\d+) \* rank; dropout %s; B initialised "
               r"to 0; A per interpretation B5" % NUM, mj["L"]["definition"], "methods.L.definition").groups()
    k_anchor = int(_fm(r"F plus lambda \* KL\(p_base \|\| p_theta\) on anchor text, (\d+) anchor documents per step, "
                       r"token-weighted \(Pilot section 4; interpretation B6\)", mj["A"]["definition"],
                       "methods.A.definition").group(1))
    _fm(r"all parameters trainable, trained on train_F", mj["F"]["definition"], "methods.F.definition")
    _fm(r"selected by protocol section 6\.9 from l_selection\.candidates_learning_rate \(EXCLUDED if neither qualifies\)",
        mj["L"]["config"]["learning_rate"], "methods.L.config.learning_rate")
    mul, mod, imax, last = (int(x) for x in _fm(
        r"step s uses documents \((\d+)\*s \+ i\) mod (\d+), i = 0\.\.(\d+); optimizer steps are numbered s = 1\.\.(\d+); "
        r"documents numbered 0\.\.\d+ in anchor_text\.jsonl order \(interpretation B1\)", dm["anchor_text"]["schedule"],
        "anchor_text.schedule").groups())
    _eq(imax + 1, k_anchor, "anchor documents per step")
    _eq(mul, k_anchor, "anchor schedule multiplier")
    n_docs = int(_fm(r"first (\d+) documents in file order with at least \d+ characters", dm["anchor_text"]["selection"],
                     "anchor_text.selection").group(1))
    _eq(mod, n_docs, "anchor schedule modulus vs anchor documents")
    num = _fm(r"the ranges s = 1\.\.(\d+) and k = 1\.\.(\d+) of v1 \(interpretations B1, B3; DATA_MANIFEST\.json "
              r"seeds\.purposes\.order, anchor_text\.schedule\) are unchanged as numbering; this version uses at most "
              r"s = 1\.\.(\d+), k = 1\.\.(\d+) \(main runs and L selection at most s = 1\.\.(\d+), k = 1\.\.(\d+)\)",
              tc["numbering"], "training_contract.numbering").groups()
    num = [int(x) for x in num]
    _eq(num[0], last, "numbering s range vs anchor schedule")
    eot = int(_fm(r"raw statement text followed by <\|endoftext\|> \(id (\d+)\); no chat template, no system prompt",
                  dm["model"]["input_convention"]["training"], "input_convention.training").group(1))
    facts = dm["facts"]
    corpus_rows = {"train_F.jsonl": facts["learned"], "train_S.jsonl": facts["learned"],
                   "train_Y.jsonl": 2 * facts["learned"]}
    _fm(r"%d TRAIN statements \(arms F, L, A, Z0, P\+\)" % corpus_rows["train_F.jsonl"],
        dm["files"]["train_F.jsonl"]["content"], "files.train_F.content")
    _fm(r"%d statements with permuted answers \(arm S\)" % corpus_rows["train_S.jsonl"],
        dm["files"]["train_S.jsonl"]["content"], "files.train_S.content")
    _fm(r"%d style-only sentences \(arm Y\)" % corpus_rows["train_Y.jsonl"], dm["files"]["train_Y.jsonl"]["content"],
        "files.train_Y.content")
    seeds = tuple(_eq(ts["seeds"]["training_seeds"], dm["seeds"]["TRAIN_SEEDS"], "training seeds"))
    iso = ts["iso"]
    s_max = iso["s_max_steps"]
    _eq(s_max, iso["s_max_passes"] * spp, "S_max steps = passes x 30")
    _eq((num[4], num[5]), (s_max, iso["s_max_passes"]), "numbering of the main runs vs S_max")
    _eq(int(kmain), iso["s_max_passes"], "example_order main passes vs S_max passes")
    d0 = ts["d0"]
    _eq(d0["steps"], d0["passes"] * spp, "d0 steps = passes x 30")
    _eq((num[2], num[3], int(kmax)), (d0["steps"], d0["passes"], d0["passes"]), "numbering vs d0")
    length = tc["length"]
    for name in ("F", "L", "A", "L_selection"):
        _fm(r"to the first check with a_q >= 0\.80, at most %d steps" % s_max, length[name], "length.%s" % name)
    b8 = tc["batch_size_statements"]
    out = {}
    for name in ("F", "L", "A"):
        c = mj[name]["config"]
        lr = None if name == "L" else c["learning_rate"]
        out[name] = Method(name=name, code=name, corpus="train_F.jsonl", batch=b8, passes=iso["s_max_passes"],
                           max_steps=s_max, learning_rate=lr, weight_decay=c["weight_decay"], seeds=seeds,
                           checks="two_stage", full_eval="s_t", lora_rank=c.get("rank"), lora_alpha=c.get("alpha"),
                           anchor_lambda=c.get("anchor_lambda"))
    _eq(out["L"].lora_alpha, int(lora[2]) * out["L"].lora_rank, "L alpha = 2 * rank")
    f = out["F"]
    fd = controls["F_d0"]
    _eq((fd["code_path"], fd["config"], fd["corpus"], fd["learning_quantity_checks"]), ("F", "F", "train_F", False),
        "controls.F_d0")
    _eq((fd["steps"], fd["passes"]), (d0["steps"], d0["passes"]), "F@d0 length vs d0")
    _fm(r"one full DEV evaluation in place after step %d; checkpoint saved" % d0["steps"], fd["evaluation"],
        "controls.F_d0.evaluation")
    _fm(r"%d steps" % d0["steps"], length["F_d0"], "length.F_d0")
    out["F_d0"] = Method(name="F_d0", code="F", corpus="train_F.jsonl", batch=b8, passes=d0["passes"],
                         max_steps=d0["steps"], learning_rate=f.learning_rate, weight_decay=f.weight_decay,
                         seeds=tuple(_eq(fd["seeds"], list(seeds), "F@d0 seeds")), checks=None, full_eval="end")
    for name in ("S", "Y"):
        c = controls[name]
        _eq(c["config"], "F", "controls.%s.config" % name)
        _eq(c["passes"], d0["passes"], "%s passes vs d0" % name)
        _fm(r"%d steps" % d0["steps"], length[name], "length.%s" % name)
        out[name] = Method(name=name, code="F", corpus="%s.jsonl" % c["corpus"], batch=c.get("batch", b8),
                           passes=c["passes"], max_steps=c["passes"] * spp, learning_rate=f.learning_rate,
                           weight_decay=f.weight_decay, seeds=tuple(_eq(c["seeds"], list(seeds), "%s seeds" % name)),
                           checks=None, full_eval="end")
    _eq(out["Y"].batch, tc["batch_size_Y"], "Y batch")
    for name in ("Z0", "P+"):
        c = controls[name]
        _eq((c["code_path"], c["corpus"]), ("F", "train_F"), "controls.%s code path and corpus" % name)
        _fm(r"%d steps" % (c["passes"] * spp), length[name], "length.%s" % name)
        out[name] = Method(name=name, code="F", corpus="train_F.jsonl", batch=b8, passes=c["passes"],
                           max_steps=c["passes"] * spp, learning_rate=c["learning_rate"],
                           weight_decay=c["weight_decay"], seeds=tuple(_eq(c["seeds"], list(seeds), "%s seeds" % name)),
                           checks=None, full_eval="end")
    _eq(out["P+"].passes, d0["passes"], "P+ passes vs d0 (protocol 11: 11 passes)")
    # L selection (protocol 6.9)
    _eq((ls["rank"], ls["alpha"], ls["weight_decay"]), (out["L"].lora_rank, out["L"].lora_alpha, out["L"].weight_decay),
        "l_selection rank / alpha / weight decay vs methods.L")
    _eq(ls["seed_name"], "L_SELECT_SEED", "l_selection.seed_name")
    _eq(ls["seed"], ts["seeds"]["l_select_seed"], "l_selection seed")
    seed_line = protocol_line(fz.protocol_text, "**种子**:沿用 v1 第 0 节")
    _eq((int(_fm(r".*`L_SELECT_SEED = (\d+)`.*", seed_line, "v1b 0 L_SELECT_SEED").group(1)),
         int(_fm(r".*`TRIAL_SEED = (\d+)`.*", seed_line, "v1b 0 TRIAL_SEED").group(1))),
        (ls["seed"], gt["seed"]), "v1b section 0 seeds vs TARGET_SPACE l_selection.seed, gpu_trial.seed")
    _fm(r"one run per candidate, 1e-4 first then 3e-4, both always run", ls["runs"], "l_selection.runs")
    _eq(ls["candidates_learning_rate"], [1e-4, 3e-4], "l_selection candidates (protocol 6.9: {1e-4, 3e-4}, 1e-4 first)")
    _fm(r"R = candidates REACHED at t = 0\.80 by protocol 6\.4 rules 1-4 \(some check a_q >= 0\.80 up to and including the "
        r"check at step 240, and a_q - 0\.80 <= 0\.05 at the first such check\); \|R\| = 2 -> the larger learning rate "
        r"\(3e-4\); \|R\| = 1 -> that candidate; R empty -> L is EXCLUDED \(revision 1 item 5\)", ls["rule"],
        "l_selection.rule")
    _fm(r"learning-quantity checks only: no full DEV evaluation \(no D1, no D2, no TRAIN closed-book, no DEV-QA unread\); "
        r"no checkpoint saved", ls["evaluation"], "l_selection.evaluation")
    out["L_select"] = Method(name="L_select", code="L", corpus="train_F.jsonl", batch=b8, passes=iso["s_max_passes"],
                             max_steps=s_max, learning_rate=None, weight_decay=ls["weight_decay"], seeds=(ls["seed"],),
                             checks="two_stage", full_eval=None, lora_rank=ls["rank"], lora_alpha=ls["alpha"])
    lsel = LSelection(candidates=tuple(ls["candidates_learning_rate"]), seed=ls["seed"], rank=ls["rank"],
                      alpha=ls["alpha"], weight_decay=ls["weight_decay"])
    # GPU trial (protocol 10 step T)
    _eq(gt["seed"], ts["seeds"]["trial_seed"], "gpu_trial seed")
    _eq(gt["seed_name"], "TRIAL_SEED", "gpu_trial.seed_name")
    _fm(r"%d steps" % gt["steps_per_arm"], length["gpu_trial"], "length.gpu_trial")
    arms = []
    for a in gt["arms"]:
        m = mj[a["method"]]["config"]
        if a["method"] == "L":
            _eq((a["rank"], a["alpha"]), (out["L"].lora_rank, out["L"].lora_alpha), "gpu_trial L rank / alpha")
            if a["learning_rate"] not in lsel.candidates:
                raise ImplementationFail("gpu_trial L learning rate %r is not an L candidate" % a["learning_rate"])
        else:
            _eq(a["learning_rate"], m["learning_rate"], "gpu_trial %s learning rate" % a["method"])
        if a["method"] == "A":
            _eq(a["anchor_lambda"], m["anchor_lambda"], "gpu_trial A lambda")
        arms.append((a["method"], a["learning_rate"]))
    _eq(arms, [("F", 3e-5), ("L", 1e-4), ("L", 3e-4), ("A", 1e-4)], "gpu_trial arms (protocol 10 step T)")
    for name in ("F", "L", "A"):
        c = mj[name]["config"]
        out["trial_%s" % name] = Method(
            name="trial_%s" % name, code=name, corpus="train_F.jsonl", batch=b8, passes=1, max_steps=gt["steps_per_arm"],
            learning_rate=None, weight_decay=c["weight_decay"], seeds=(gt["seed"],), checks="trial", full_eval="trial",
            lora_rank=c.get("rank"), lora_alpha=c.get("alpha"), anchor_lambda=c.get("anchor_lambda"))
    if gt["steps_per_arm"] > warm:
        raise ImplementationFail("GPU trial steps %d exceed the warmup (protocol 10 T: within warmup)" % gt["steps_per_arm"])
    trial = GpuTrial(seed=gt["seed"], arms=tuple(arms), steps=gt["steps_per_arm"], check_steps=tuple(gt["check_steps"]),
                     forced_after=gt["forced_save_and_full_dev_evaluation_after_check_at_step"],
                     memory_fraction=exact(gt["memory_bound_fraction"]), hours_cap=float(gt["gpu_hours_cap"]))
    if trial.forced_after not in trial.check_steps:
        raise ImplementationFail("gpu_trial forced save step is not a check step")
    _eq(gt["counted_in_H"], False, "gpu_trial.counted_in_H")
    for m in out.values():
        _eq(corpus_rows[m.corpus] // m.batch, spp, "%s rows / batch vs steps per pass" % m.name)
        if m.max_steps > m.passes * spp:
            raise ImplementationFail("%s: %d steps exceed its %d passes" % (m.name, m.max_steps, m.passes))
        if m.max_steps > last:
            raise ImplementationFail("%s: %d steps exceed the anchor numbering s = 1..%d" % (m.name, m.max_steps, last))
    tr = Training(betas=(float(b1), float(b2)), eps=float(eps), steps_per_pass=spp, order_purpose=purpose,
                  warmup_steps=warm, grad_clip_norm=clip, grad_accumulation=1,
                  lora_modules=tuple(x.strip() for x in lora[0].split(",")), lora_layers=int(lora[1]),
                  lora_dropout=float(lora[3]), lora_alpha_per_rank=int(lora[2]), anchor_docs_per_step=k_anchor,
                  anchor_n_docs=n_docs, anchor_schedule=(mul, mod, imax), endoftext_id=eot, corpus_rows=corpus_rows)
    return tr, out, lsel, trial


def _iso(fz, protocol_text):
    ts = fz.target_space
    iso, ac, cr = ts["iso"], ts["acquisition_check"], ts["checkpoint_retention"]
    targets = tuple(Fraction(x) for x in iso["targets"])
    _eq(targets, tuple(sorted(set(targets))), "iso.targets increasing")
    tau_os, tau_test, switch = Fraction(iso["overshoot_tolerance"]), Fraction(iso["tau_test"]), Fraction(ac["switch_threshold"])
    # protocol 6.4 rule 9: t, tau_OS, tau_TEST and the switch threshold as exact rationals of the stated strings
    line = protocol_line(protocol_text, "9. **算术**")
    frac = [Fraction(x) for x in re.findall(r'`Fraction\("([0-9.]+)"\)`', line)]
    _eq(tuple(frac), targets + (tau_os, tau_test, switch), "protocol 6.4 rule 9 vs TARGET_SPACE iso")
    _fm(r"the check value a_q \(exact; multiple of 1/480\)", iso["acquisition"], "iso.acquisition")
    coarse, fine = ac["coarse_interval_steps"], ac["fine_interval_steps"]
    s_max = iso["s_max_steps"]
    if s_max % coarse or s_max % fine:
        raise ImplementationFail("S_max %d is not a multiple of the check intervals" % s_max)
    max_checks = 1 + (s_max - coarse) // fine
    _eq(max_checks, ts["counts"]["checks_per_run_upper_bound"], "checks per run upper bound")
    _eq(iso["reasons"], ["NEVER", "OVERSHOOT", "EXCLUDED"], "iso.reasons")
    _fm(r"main runs: one checkpoint at every s_t that occurs \(OVERSHOOT included; one per check that first crosses "
        r"several t\); never delete", cr["rule"], "checkpoint_retention.rule")
    _eq(cr["always_saved"], ["F@d0 (3 seeds)", "S and Y final (3 seeds each)", "P+ final (3 seeds)", "Z0 final (3 seeds)"],
        "checkpoint_retention.always_saved")
    _eq(cr["not_saved"], ["L selection runs"], "checkpoint_retention.not_saved")
    _fm(r"full float32 state_dict for F, A, F@d0, S, Y, P\+, Z0; adapter parameters plus the base state_sha256 for L",
        cr["format"], "checkpoint_retention.format")
    _eq(ts["iso"]["targets"], ["0.70", "0.80"], "iso.targets")
    return Iso(targets=targets, stop_level=max(targets), tau_os=tau_os, tau_test=tau_test, switch=switch, coarse=coarse,
               fine=fine, s_max=s_max, max_checks=max_checks, d0_passes=ts["d0"]["passes"], d0_steps=ts["d0"]["steps"],
               reasons=tuple(iso["reasons"]), always_saved=("F_d0", "S", "Y", "P+", "Z0"))


# ------------------------------------------------------------------------------------- evaluation (sections 0, 5, 7.1)

@dataclass(frozen=True)
class Evaluation:
    answer_prefix: str
    endoftext_id: int
    max_new_tokens: int
    stop_ids: tuple
    think_open_id: int
    think_close_id: int
    d2_letters: tuple
    d2_letter_ids: tuple
    d1_domains: tuple
    d1_same: tuple                  # anchor-source domain(s): D1-same
    d1_diff: tuple                  # the others: D1-diff


def _evaluation(fz):
    ic = fz.data_manifest["model"]["input_convention"]
    _fm(r"chat template of the pinned revision, one user turn, add_generation_prompt=true, enable_thinking=false "
        r"\(fixed, not a parameter\), no system prompt", ic["qa"], "input_convention.qa")
    prefix = _fm(r"chat\(q\) \+ '([^']+)' \+ ' ' \+ c: the assistant turn opens with the fixed prefix '([^']+)'; only "
                 r"the tokens of ' ' \+ c are scored; nothing follows the candidate; K = K_st; reference implementation "
                 r"metrix/e1-pilot/reports/round3/scoring_input\.py", ic["candidate_scoring"], "candidate_scoring")
    _eq(prefix.group(1), prefix.group(2), "candidate_scoring prefix")
    _fm(r"s_ST scores ' ' \+ c after prefix\(f\), the text of the TRAIN statement before the answer without the space "
        r"before the answer; no special token is prepended to prefix\(f\) \(protocol section 5\)",
        ic["train_closed_book"], "input_convention.train_closed_book")
    _fm(r"general-damage windows and arm A anchor documents: no special token is prepended \(no <\|endoftext\|>\); the "
        r"first token has no context and is not scored and gets no KL term; t starts at 2 \(protocol sections 4 and 5\)",
        ic["general_text_and_anchor"], "input_convention.general_text_and_anchor")
    eot = int(_fm(r"raw statement text followed by <\|endoftext\|> \(id (\d+)\); no chat template, no system prompt",
                  ic["training"], "input_convention.training").group(1))
    em = _fm(r"greedy decoding with do_sample=False \(the token of highest probability at each step\); fixed, and it "
             r"overrides the sampling defaults of the pinned generation_config\.json \(do_sample true, temperature 0\.6, "
             r"top_k 20, top_p 0\.95\); continues chat\(q\) \+ '%s', the same context as candidate scoring; at most (\d+) "
             r"new tokens; stops when <\|im_end\|> \((\d+)\) or <\|endoftext\|> \((\d+)\) is generated; the new tokens are "
             r"decoded with special tokens skipped \(skip_special_tokens=True\), so neither stop token is in the output; "
             r"EM compares norm\(output\) with norm\(answer\) \(protocol section 5\); before the normalization every "
             r"<think>\.\.\.</think> fragment of the output is deleted \(from <think> to the next </think>, both included, "
             r"every occurrence\); <think> \((\d+)\) and </think> \((\d+)\) are not special tokens, so "
             r"skip_special_tokens=True does not remove them; after the deletion the normalization first removes the "
             r"leading whitespace \(spaces and newlines\), then takes the first line, strips, removes a leading 'the ' "
             r"\(case-insensitive\), removes trailing \. , ; : ! \? and casefolds \(protocol section 5\)"
             % re.escape(prefix.group(1)), ic["em_generation"], "input_convention.em_generation")
    n_new, im_end, eot2, t_open, t_close = (int(x) for x in em.groups())
    _eq(eot, eot2, "endoftext id (training vs EM)")
    d2 = fz.damage_manifest["d2"]
    letters = tuple(d2["letter_token_ids"])
    ids = tuple(d2["letter_token_ids"][x] for x in letters)
    _fm(r"chat\(p\) \+ '%s' \+ ' ' \+ letter, letter in A, B, C, D; chat as for qa; ' A', ' B', ' C', ' D' are single "
        r"tokens %d, %d, %d, %d; only that token is scored \(log-probability of the next token after the context\); "
        r"protocol sections 0 and 7\.1" % ((re.escape(prefix.group(1)),) + ids), d2["scoring"], "d2.scoring")
    _eq(d2["scoring"], ic["d2_scoring"], "DAMAGE_MANIFEST d2.scoring vs DATA_MANIFEST input_convention.d2_scoring")
    _eq(letters, ("A", "B", "C", "D"), "D2 letters")
    d1 = fz.damage_manifest["d1"]
    groups = d1["anchor_source_groups"]
    _eq(sorted(groups["same"] + groups["different"]), sorted(d1["domains"]), "anchor groups cover the D1 domains")
    _fm(r"per-window d\(w\) = NLL_theta\(w\) - NLL_N\(w\) \(Pilot section 5 general damage\); D1-all = mean over 4 domains "
        r"of the domain means; D1-diff = over %s; D1-same = %s" % (", ".join(groups["different"]),
                                                                    ", ".join(groups["same"])), d1["metric"], "d1.metric")
    return Evaluation(answer_prefix=prefix.group(1), endoftext_id=eot, max_new_tokens=n_new, stop_ids=(im_end, eot),
                      think_open_id=t_open, think_close_id=t_close, d2_letters=letters, d2_letter_ids=ids,
                      d1_domains=tuple(d1["domains"]), d1_same=tuple(groups["same"]), d1_diff=tuple(groups["different"]))


# -------------------------------------------------------------------------------------------- statistics (section 8)

@dataclass(frozen=True)
class Statistics:
    n_boot: int
    bootstrap_seed: int
    strata: tuple
    ci95: tuple                     # (2.5, 97.5)
    ci_primary: tuple               # (1.25, 98.75): the primary family, Bonferroni over 2
    d2_items: int


def _statistics(fz, protocol_text):
    st = fz.damage_manifest["statistics"]
    _eq(st["unit"], {"D1": "window", "D2": "item"}, "statistics.unit")
    seed = int(_fm(r"BOOTSTRAP_SEED = (\d+)", st["seed"], "statistics.seed").group(1))
    _eq(seed, fz.data_manifest["seeds"]["BOOTSTRAP_SEED"], "BOOTSTRAP_SEED")
    domains = fz.damage_manifest["d1"]["domains"]
    _fm(r"within domains, in the order %s \(only the domains of the metric\); r\.choices\(windows, k=n_domain\); statistic = "
        r"mean of the domain means; both models use the same drawn windows" % re.escape(", ".join(domains)),
        st["d1_resampling"], "statistics.d1_resampling")
    k = int(_fm(r"unstratified, r\.choices\(items, k=(\d+)\)", st["d2_resampling"], "statistics.d2_resampling").group(1))
    _eq(k, fz.damage_manifest["d2"]["dev"]["items"], "D2 resampling k vs D2 DEV items")
    _eq(k, fz.damage_manifest["d2"]["test"]["items"], "D2 resampling k vs D2 TEST items")
    _fm(r"interpretation B11 \(linear interpolation at \(B - 1\) \* p / 100\)", st["percentile"], "statistics.percentile")
    _fm(r"average the 3 seeds' values per unit, then bootstrap; per-seed bootstraps reported; seed min, max and sample "
        r"SD of the point estimates reported", st["seed_average"], "statistics.seed_average")
    _fm(r"sample SD \(denominator B - 1\) of the 10,000 bootstrap values of N's level statistic on the DEV set: D1 "
        r"metrics: mean of domain means of NLL_N\(w\); D2: Acc_D2\(N\)", st["sigma_N"], "statistics.sigma_N")
    fact = protocol_line(protocol_text, "- **事实指标**:")
    n, lo, hi = _fm(r".*在 natural、random 两个 stratum 内分别有放回重抽;([0-9,]+) 次;95%% CI 为第 %s 与 %s 百分位;.*"
                    % (NUM, NUM), fact, "protocol 8 fact bootstrap").groups()
    _eq(int(n.replace(",", "")), st["replicates"], "bootstrap replicates (protocol 8 vs DAMAGE_MANIFEST)")
    _eq(tuple(fz.data_manifest["facts"]["strata"]), ("natural", "random"), "strata")
    mc = protocol_line(protocol_text, "- **多重比较**")
    lvl, plo, phi = _fm(r"- \*\*多重比较\*\*:主比较族的两个比较按 Bonferroni 处理,各用 %s%% CI\(第 %s 与 %s 百分位\)。.*" % (NUM, NUM, NUM),
                        mc, "protocol 9.4 multiple comparisons").groups()
    # the percentiles must be those of the stated levels: 95% -> 2.5, 97.5; Bonferroni over the 2 primary
    # comparisons -> 100 - 5 / 2 = 97.5% -> 1.25, 98.75
    _eq((float(lo), float(hi)), (2.5, 97.5), "95% CI percentiles")
    _eq(float(lvl), 100 - (100 - 95) / 2, "primary CI level (Bonferroni over 2)")
    _eq((float(plo), float(phi)), ((100 - float(lvl)) / 2, 100 - (100 - float(lvl)) / 2), "primary CI percentiles")
    return Statistics(n_boot=st["replicates"], bootstrap_seed=seed, strata=("natural", "random"),
                      ci95=(float(lo), float(hi)), ci_primary=(float(plo), float(phi)), d2_items=k)


# --------------------------------------------------------------------------------- Gate 0 and TEST (section 9.1)

@dataclass(frozen=True)
class Gate0:
    g3_learned: tuple
    g3_stratum: tuple
    g3_unread: tuple
    g3_cb: tuple
    g4_cb_min: float
    g5_acc_min: float
    g6_point_max: float
    g6_upper_max: float
    g7_point_max: float
    g7_upper_max: float
    g8_score_tol: float
    g8_top2_tol: float
    g8_nll_tol: float
    g8_d2_tol: float
    t1_acc_min: float
    st3_cb_min: float
    st3_acc_min: float


def _gate0(text, v1b_text, iso):
    """Protocol 9.1 (v1 rows G0.1-G0.8 and T1-T3, unchanged; G0.9 replaced by v1b: not applicable) and the ST3 bounds
    of v1b section 10 step 6 (F@d0 seed 101). `text`: the v1 protocol; `v1b_text`: the v1b protocol."""
    r = {k: protocol_row(text, k) for k in ("G0.1", "G0.2", "G0.3", "G0.4", "G0.5", "G0.6", "G0.7", "G0.8")}
    _fm(r"泄漏检查 L1–L8 的 DEV 部分全部在上限内;涉及 TEST 的部分按第 10 节第 10 步运行", r["G0.1"], "G0.1")
    _fm(r"所有用到的损失、分数、NLL 都是有限值", r["G0.2"], "G0.2")
    iv = r"\[%s, %s\]" % (NUM, NUM)
    g3 = [float(x) for x in _fm(
        r"N 的下限检查:`Acc\(N, DEV-QA, learned\)` ∈ %s,每个 stratum ∈ %s;`Acc\(N, DEV-QA, unread\)` ∈ %s;`Acc_CB\(N\)` ∈ %s"
        % (iv, iv, iv, iv), r["G0.3"], "G0.3").groups()]
    g4 = float(_fm(r"`Acc_CB\(F@d0\)` ≥ %s,3 个种子都满足" % NUM, r["G0.4"], "G0.4").group(1))
    g5 = float(_fm(r"seed-average `Acc\(F@d0, DEV-QA, learned\)` ≥ %s;seed-average Δ\(F@d0−N\) 的 95%% CI 下界 > 0;每个种子的 "
                   r"Δ\(F@d0−N\) > 0" % NUM, r["G0.5"], "G0.5").group(1))
    g6 = [float(x) for x in _fm(r"seed-average Δ\(S@d0−N\)\(真实映射,DEV-QA,learned\):点估计 ≤ \+%s 且 95%% CI 上界 ≤ \+%s"
                                % (NUM, NUM), r["G0.6"], "G0.6").groups()]
    g7 = [float(x) for x in _fm(r"seed-average Δ\(Y@d0−N\)\(DEV-QA,learned\):点估计 ≤ \+%s 且 95%% CI 上界 ≤ \+%s" % (NUM, NUM),
                                r["G0.7"], "G0.7").groups()]
    g8 = [float(x) for x in _fm(
        r"复现:F@d0 的 3 个 checkpoint 各评测两次\(训练中当场一次,重载后一次\);候选分数差 ≤ %s;某题两次中任一次最高两个候选"
        r"分数差 ≤ %s 时允许预测不同,其余预测须完全相同;并列判为错;每个 D1 窗口的 NLL 差 ≤ %s;每个 D2 字母分数差 ≤ %s\(D2 的"
        r"预测规则同候选\)。实现须开启 PyTorch 确定性设置并记录" % (NUM, NUM, NUM, NUM), r["G0.8"], "G0.8").groups()]
    _fm(r"- G0\.9 一行\(第 2 项\)。v1 原句:「\| G0\.9 \| \*\*只报告,不设门槛\*\*:.*」替换为:「\| G0\.9 \| \*\*不适用\*\*:本版没有"
        r"训练到 32 遍的 F\(主实验的 F 在第一次 Acq ≥ 0\.80 或第 240 步时停止,第 6\.3 节\),G0\.9 不计算、不报告;它在 v1 中也只"
        r"报告、不设门槛 \|」", protocol_line(v1b_text, "- G0.9 一行"), "v1b 9.1 G0.9 (not applicable)")
    t = protocol_line(text, "**TEST 确认**")
    t1 = float(_fm(r"\*\*TEST 确认\*\*\(第 10 节第 11 步,与 Gate M 的 TEST 评测同一次\):T1 seed-average "
                   r"`Acc\(F@d0, TEST-QA, learned\)` ≥ %s,且 seed-average Δ\(F@d0−N\) 的 95%% CI 下界 > 0;T2 S、Y 在 TEST-QA "
                   r"上满足 G0\.6、G0\.7 的同样数值;T3 N 在 TEST-QA 上满足 G0\.3 的同样范围\(含 `Acc_CB\(N\)`,解释 B24\)。" % NUM,
                   t, "T1-T3").group(1))
    st3 = _fm(r"6\. F@d0 的种子 101\((\d+) 步,第 6\.3 节\);ST3:`Acc_CB\(F@d0\)` < %s 或 `Acq\(F@d0\)` < %s → 停,不跑其余训练。"
              r"然后 F@d0 的种子 202、303;S、Y 各三个种子\(到 d0\)。每次训练一条记录 `results/runs/<run>\.json`。" % (NUM, NUM),
              protocol_line(v1b_text, "6. F@d0 的种子 101"), "v1b 10 step 6 (ST3)").groups()
    _eq(int(st3[0]), iso.d0_steps, "v1b step 6 F@d0 steps vs d0")
    st3 = [float(x) for x in st3[1:]]
    return Gate0(g3_learned=tuple(g3[0:2]), g3_stratum=tuple(g3[2:4]), g3_unread=tuple(g3[4:6]), g3_cb=tuple(g3[6:8]),
                 g4_cb_min=g4, g5_acc_min=g5, g6_point_max=g6[0], g6_upper_max=g6[1], g7_point_max=g7[0],
                 g7_upper_max=g7[1], g8_score_tol=g8[0], g8_top2_tol=g8[1], g8_nll_tol=g8[2], g8_d2_tol=g8[3],
                 t1_acc_min=t1, st3_cb_min=st3[0], st3_acc_min=st3[1])


# ------------------------------------------------------------------------------------- Gate D and margin (7.5, 7.6)

@dataclass(frozen=True)
class GateD:
    score_tol: float                # candidate scores (G-D1, G-D4)
    nll_tol: float                  # D1 window NLL
    d2_tol: float                   # D2 letter scores
    top2_tol: float                 # near-tie rule (Pilot G0.8)
    m_bounds: dict                  # metric -> upper bound of m(M) (G-D2)
    p_d1diff: tuple                 # (seed-average min, CI95 lower >, per-seed min)
    p_d2: tuple                     # (seed-average min, CI95 lower >, per-seed >)
    margin_multiplier: float
    d1_metrics: tuple               # D1-all, D1-diff, D1-same
    damage_metrics: tuple           # + D2


def _gate_d(fz, protocol_text):
    gd = fz.damage_manifest["gate_d"]
    tol = [float(x) for x in _fm(
        r"per seed: every reloaded parameter tensor numerically equal to N's corresponding tensor \(torch\.equal; -0\.0 and "
        r"\+0\.0 count as equal\); whether state_sha256 equals N's is reported only; per-unit differences to N: candidate "
        r"scores <= %s, D1 window NLL <= %s, D2 letter scores <= %s; predictions identical except near-ties \(top-2 gap <= "
        r"%s in either evaluation, Pilot G0\.8\)" % (NUM, NUM, NUM, NUM), gd["G-D1"]["rule"], "G-D1").groups()]
    _fm(r"P\+ seed 101: evaluation at the end of training and after save / reload \(state_sha256 equal\); tolerances as "
        r"G-D1", gd["G-D4"]["rule"], "G-D4")
    b = _fm(r"sigma_N\(D1-all\), sigma_N\(D1-diff\), sigma_N\(D1-same\), sigma_N\(D2\) finite and > 0; m\(D1-all\) <= %s, "
            r"m\(D1-diff\) <= %s, m\(D1-same\) <= %s \(m\(D2\) <= 2 \* sqrt\(0\.25 / 800\) by construction, no bound\); P\+ "
            r"seed SD of D1-diff and D2 reported" % (NUM, NUM, NUM), gd["G-D2"]["rule"], "G-D2").groups()
    g3 = gd["G-D3"]
    _eq(g3["control"], "P+", "G-D3 control")
    mg = fz.damage_manifest["margin"]
    mult = float(_fm(r"m\(M\) = %s \* sigma_N\(M\), M in D1-all, D1-diff, D1-same, D2" % NUM, mg["formula"],
                     "margin.formula").group(1))
    _eq(mult, float(mg["multiplier"]), "margin multiplier")
    # the protocol rows repeat the numbers
    ptol = _fm(r".*每个候选分数差 ≤ %s、每个 D1 窗口的 NLL 差 ≤ %s、每个 D2 字母分数差 ≤ %s;.*最高两个分数之差 ≤ %s 时允许不同.*"
               % (NUM, NUM, NUM, NUM), protocol_row(protocol_text, "G-D1 阴性对照 Z0(种子 101、202、303)"), "protocol G-D1")
    _eq([float(x) for x in ptol.groups()], tol, "G-D1 tolerances (protocol vs DAMAGE_MANIFEST)")
    pb = _fm(r".*`m\(D1-all\)`、`m\(D1-diff\)` ≤ %s,`m\(D1-same\)` ≤ %s.*" % (NUM, NUM),
             protocol_row(protocol_text, "G-D2 噪声基线"), "protocol G-D2")
    _eq((float(pb.group(1)), float(pb.group(2))), (float(b[0]), float(b[2])), "G-D2 bounds (protocol vs DAMAGE_MANIFEST)")
    _eq(b[0], b[1], "G-D2 bounds of D1-all and D1-diff (protocol: one bound for both)")
    d1d, d2 = g3["D1-diff"], g3["D2"]
    _fm(r"`D1-diff`:seed-average ≥ \+%s,其 95%% CI 下界 > %s,且每个种子 ≥ \+%s;`D2`:seed-average ≥ \+%s\(即 dAcc ≤ −%s\),其 "
        r"95%% CI 下界 > %s,且每个种子 > %s" % (re.escape("%.2f" % d1d["seed_average_min"]), re.escape("%g" % d1d["ci95_lower_gt"]),
                                           re.escape("%.2f" % d1d["per_seed_min"]), re.escape("%.2f" % d2["seed_average_min"]),
                                           re.escape("%.2f" % d2["seed_average_min"]), re.escape("%g" % d2["ci95_lower_gt"]),
                                           re.escape("%g" % d2["per_seed_gt"])),
        protocol_row(protocol_text, "G-D3 阳性对照 P+(种子 101、202、303)"), "protocol G-D3")
    return GateD(score_tol=tol[0], nll_tol=tol[1], d2_tol=tol[2], top2_tol=tol[3],
                 m_bounds={"D1-all": float(b[0]), "D1-diff": float(b[1]), "D1-same": float(b[2])},
                 p_d1diff=(d1d["seed_average_min"], d1d["ci95_lower_gt"], d1d["per_seed_min"]),
                 p_d2=(d2["seed_average_min"], d2["ci95_lower_gt"], d2["per_seed_gt"]), margin_multiplier=mult,
                 d1_metrics=("D1-all", "D1-diff", "D1-same"), damage_metrics=("D1-all", "D1-diff", "D1-same", "D2"))


# ----------------------------------------------------------------------------------- comparisons (sections 9.3, 9.4)

@dataclass(frozen=True)
class Comparisons:
    primary_split: str
    primary_t: Fraction
    primary_metric: str
    primary_pairs: tuple            # (("L", "F"), ("A", "F"))
    word_metrics: tuple             # metrics whose method comparisons get a word
    domain_metrics: tuple           # D1-books, D1-c4, D1-wikitext (D1-fineweb is D1-same)
    words: tuple


def _comparisons(fz, iso, ev, protocol_text):
    c = fz.damage_manifest["comparison"]
    t = _fm(r"TEST, t = %s, D1-diff, Delta\(L-F\) and Delta\(A-F\); Bonferroni over the 2: 97\.5%% CI" % NUM,
            c["primary"], "comparison.primary").group(1)
    primary_t = Fraction(t)
    if primary_t not in iso.targets:
        raise ImplementationFail("primary t %s is not a comparison point" % t)
    _fm(r"- \*\*主比较族\(唯一\)\*\*:TEST 上、t = %s、指标 `D1-diff` 的两个比较 Δ\(L−F\) 与 Δ\(A−F\)。.*" % re.escape(t),
        protocol_line(protocol_text, "- **主比较族"), "protocol 9.4 primary")
    _fm(r"TEST, t = %s, D1-diff, Delta\(A-F\) and Delta\(L-F\), 97\.5%% intervals \(unchanged\)" % re.escape(t),
        fz.target_space["iso"]["main_comparison"], "iso.main_comparison")
    _fm(r"every comparison at t = 0\.70 is secondary: conclusion words reported only \(marked secondary\), not in the final "
        r"status; 0\.90 is no comparison point and no stop or selection condition \(revision 1 item 1\)",
        fz.target_space["iso"]["secondary"], "iso.secondary")
    _fm(r"all other points, metrics, DEV comparisons, per-domain metrics D1-books, D1-c4, D1-wikitext and per-method damages: "
        r"95% CI; words only for method comparisons on D1-all, D1-diff, D1-same, D2, marked secondary", c["secondary"],
        "comparison.secondary")
    _fm(r"for a comparison on metric M with m = m\(M\): superior: hi < 0 and all 3 seed estimates < 0; non-inferior: not "
        r"superior, hi < m and all 3 seed estimates < m; inferior: lo > m and all 3 seed estimates > m; inconclusive "
        r"otherwise; per-method damages \(X vs N\) and per-domain metrics get no word; when D2 is D2_NOT_QUALIFIED, D2 method "
        r"comparisons get no word \(protocol 7\.5, 9\.4\)", c["words"], "comparison.words")
    domain = tuple("D1-%s" % d for d in ev.d1_domains if d not in ev.d1_same)
    return Comparisons(primary_split="TEST", primary_t=primary_t, primary_metric="D1-diff",
                       primary_pairs=(("L", "F"), ("A", "F")), word_metrics=("D1-all", "D1-diff", "D1-same", "D2"),
                       domain_metrics=domain, words=("superior", "non-inferior", "inferior", "inconclusive"))


# ---------------------------------------------------------------------------- compute and stops (sections 0, 11-13)

@dataclass(frozen=True)
class Compute:
    gpu_hours_limit: float          # H (ST7)
    st11_fraction: float            # 0.875
    st11_terms: tuple               # ((coefficient, measured quantity), ...) of the ST11 formula, in formula order
    disk_min_bytes: float           # ST18: 2 x 6.88 GB
    cublas_workspace_config: str
    train_flops: int                # 6 P T
    forward_flops: int              # 2 P T
    device_prefix: str              # ST8 (E1-PILOT SEARCH_SPACE hardware.check; V1-I8)
    device_min_gib: int
    dev_evaluations: int            # 38 (ST11 term 38 t_ev)
    checks: int                     # 836 (ST11 term 836 t_chk)
    preflight_memory_fraction: Fraction  # 0.80 (v1b step 2 / V1-I34)


ST11_QUANTITIES = ("G", "t_load", "t_F", "t_L", "t_A", "t_chk", "t_ev", "t_save", "t_reload")


def _compute(fz, v1b_text, v1_text):
    ts = fz.target_space
    gpu = ts["gpu"]
    h = float(gpu["gpu_hours_limit"])
    od = [x for x in ts["owner_decisions"] if x["field"] == "gpu.gpu_hours_limit (H)"]
    _eq([x["value"] for x in od], [gpu["gpu_hours_limit"]], "owner_decisions H vs gpu.gpu_hours_limit")
    _fm(r"H = %s hours" % re.escape("%g" % h), gpu["st7"], "gpu.st7")
    frac, frac2, bound = _fm(r"%s \* H = %s \* %s = %s hours" % (NUM, NUM, re.escape("%g" % h), NUM), gpu["st11_bound"],
                             "gpu.st11_bound").groups()
    _eq(frac, frac2, "gpu.st11_bound fraction")
    _eq(float(frac) * h, float(bound), "ST11 bound = fraction x H")
    _fm(r".*:ST7 = %s 小时;ST11 的界限 = %s × %s = %s 小时。.*" % (re.escape("%g" % h), re.escape(frac), re.escape("%g" % h),
                                                         re.escape(bound)),
        protocol_line(v1b_text, "- **GPU 累计时间上限 H"), "v1b 12 H")
    formula = protocol_line(v1b_text, "  E = [ ").strip()
    body = _fm(r"E = \[ (.+) \] / 3600", formula, "v1b 12 ST11 formula").group(1)
    terms = []
    for part in body.split(" + "):
        m = re.fullmatch(r"(?:(\d+) × )?(?:([0-9.]+)·)?(t_[A-Za-z]+|G)", part.strip())
        if m is None:
            raise ImplementationFail("ST11 formula term %r is not '<n>·<quantity>' or '<n> × <r>·<quantity>'" % part)
        coef = Fraction(m.group(1) or 1) * Fraction(m.group(2) or 1)
        if m.group(3) not in ST11_QUANTITIES:
            raise ImplementationFail("ST11 formula quantity %r" % m.group(3))
        terms.append((float(coef), m.group(3)))
    if [q for _, q in terms].count("G") != 1 or terms[0] != (1.0, "G"):
        raise ImplementationFail("ST11 formula must start with G once: %r" % (terms,))
    _fm(r"E = \[G \+ 31 t_load \+ 4860 t_F \+ 1200 t_L \+ 720 t_A \+ 836 t_chk \+ 38 t_ev \+ 33 t_save \+ 34 t_reload \+ 19 "
        r"\* 1\.26 t_ev \+ 9 \* 0\.53 t_ev\] / 3600 hours, with the preflight measurements \(protocol section 12\)",
        gpu["st11_estimate"], "gpu.st11_estimate")
    want = [(1.0, "G"), (31.0, "t_load"), (4860.0, "t_F"), (1200.0, "t_L"), (720.0, "t_A"), (836.0, "t_chk"),
            (38.0, "t_ev"), (33.0, "t_save"), (34.0, "t_reload"), (float(19 * Fraction("1.26")), "t_ev"),
            (float(9 * Fraction("0.53")), "t_ev")]
    _eq(terms, want, "ST11 formula (v1b section 12 vs TARGET_SPACE gpu.st11_estimate)")
    st18 = _fm(r"保存 checkpoint 之前的可用磁盘少于 (\d+) × %s GB\(.*\)" % NUM, protocol_row(v1_text, "ST18").split(" | ")[0],
               "ST18").groups()
    cublas = _fm(r".*`CUBLAS_WORKSPACE_CONFIG=([:0-9]+)`\)沿用 Pilot 第 0、7 节\(ST8、ST9\)。.*",
                 protocol_line(v1_text, "**环境**"), "protocol 0 determinism").group(1)
    fl = _fm(r"算力记录的算法沿用 Pilot 第 10 节与解释 B18\(训练 FLOPs ≈ (\d+)·P·T,前向 ≈ (\d+)·P·T;A 的锚文本算力 = (\d+)·P·T_anchor "
             r"\+ (\d+)·P·T_anchor 单列\);每次学习量检查、每个 s_t,以及 F@d0、S、Y、Z0、P\+ 的训练结束时,记录累计的事实 token、锚文本 "
             r"token、步数、FLOPs 与 wall-clock。", protocol_line(v1b_text, "算力记录的算法"), "v1b 11 FLOPs").groups()
    _eq((fl[2], fl[3]), (fl[1], fl[0]), "anchor FLOPs = forward + train coefficients")
    pss = json.loads(FZ.git_blob(fz.repo_root, fz.pilot_commit, PILOT_REL + "/SEARCH_SPACE.json"))
    hw = pss["training_contract"]["hardware"]
    _fm(r"%s, PCIe or SXM4" % re.escape(hw["gpu"]), gpu["hardware"]["gpu"], "gpu.hardware.gpu (v1b 12: PCIe or SXM4)")
    _eq(gpu["hardware"]["count"], 1, "gpu.hardware.count")
    prefix, gib = _fm(r"torch\.cuda\.get_device_name\(0\) starts with '([^']+)' and "
                      r"torch\.cuda\.get_device_properties\(0\)\.total_memory >= (\d+) \* 2\*\*30; otherwise BLOCKED \(ST8\)",
                      hw["check"], "E1-PILOT SEARCH_SPACE hardware.check").groups()
    _fm(r"Pilot section 7 \(ST9; first record = the device full name in results/step1_record\.json\); the GPU trial and "
        r"the formal run on the same machine: device full name and host name equal to the last passed trial record, "
        r"otherwise the trial is redone on the current machine first, with an Owner approval committed under approvals/ "
        r"\(event gpu_trial_redo\) \(protocol section 10 steps T and 1, ST9\)", gpu["hardware"]["device_name_rule"],
        "gpu.hardware.device_name_rule")
    counts = ts["counts"]
    dev_ev, checks = counts["full_dev_evaluations_upper_bound"], counts["learning_quantity_checks_upper_bound"]
    _eq((float(dev_ev), "t_ev") in terms and (float(checks), "t_chk") in terms, True,
        "ST11 terms 38 t_ev and 836 t_chk vs TARGET_SPACE counts")
    pre = _fm(r"protocol section 10 step 2: v1 step 2 plus one learning-quantity check per method after step 20 \(t_chk = "
              r"the maximum of the three\) and, as interpretation V1-I34, one full DEV evaluation in the training loop with "
              r"max_memory_reserved > %s \* total -> BLOCKED; TEST memory pre-check before the TEST marker as interpretation "
              r"V1-I35 \(protocol section 10 step 11\)" % NUM, gpu["preflight"], "gpu.preflight").group(1)
    return Compute(gpu_hours_limit=h, st11_fraction=float(frac), st11_terms=tuple(terms),
                   disk_min_bytes=int(st18[0]) * float(st18[1]) * 1e9, cublas_workspace_config=cublas,
                   train_flops=int(fl[0]), forward_flops=int(fl[1]), device_prefix=prefix, device_min_gib=int(gib),
                   dev_evaluations=dev_ev, checks=checks, preflight_memory_fraction=Fraction(pre))


@dataclass(frozen=True)
class Pilot:
    """The E1-PILOT protocol at its freeze commit (v1: "沿用 Pilot 第 x 节"; read as V1-I3, V1-I8)."""
    commit: str
    protocol_text: str
    too_hard_below: float           # Pilot section 8: seed-average Acc(F) below it is "对该模型与该训练量过难"


def _pilot(fz, gate0):
    commit = fz.pilot_commit
    text = FZ.git_blob(fz.repo_root, commit, PILOT_REL + "/METRIX_E1_PROTOCOL.md").decode("utf-8")
    hard, lo, hi = _fm(r"- seed-average `Acc\(F, DEV-QA, learned\)` < %s 记为“对该模型与该训练量过难”;在 \[%s, %s\) 记为 "
                       r"OPTIMIZATION_OR_CAPACITY_UNRESOLVED。两者都属于 PIPELINE_NOT_QUALIFIED。" % (NUM, NUM, NUM),
                       protocol_line(text, "- seed-average `Acc(F, DEV-QA, learned)` <"), "Pilot section 8 too-hard line").groups()
    _eq(float(lo), float(hard), "Pilot too-hard bound vs unresolved interval")
    _eq(float(hi), gate0.g5_acc_min, "Pilot unresolved interval upper bound vs G0.5")
    v1 = _fm(r".*F 的正确率 < %s 与 \[%s, %s\) 的标注沿用 Pilot 第 8 节。.*" % (NUM, NUM, NUM),
             protocol_line(fz.v1_protocol_text, "任一不满足 → PIPELINE_NOT_QUALIFIED"), "v1 9.1 Pilot labels").groups()
    _eq(tuple(float(x) for x in v1), (float(hard), float(lo), float(hi)), "v1 9.1 vs Pilot section 8 labels")
    return Pilot(commit=commit, protocol_text=text, too_hard_below=float(hard))


def preflight(protocol_text, lsel):
    """v1b section 10 step 2: F, L, A each run the first n steps for the timing (ST11), L with the candidate learning
    rate 1e-4. Returns (n, L learning rate)."""
    n, lr = _fm(r"2\. 预检\(ST11\):在 A100 上跑 F、L、A 各前 (\d+) 步并计时\(L 用候选学习率 %s,计时与学习率无关\),计时一次 base "
                r"加载、N 的一次 DEV 评测、一个完整 checkpoint 的保存与重载\(各含 `state_sha256`\);另在 F、L、A 各自第 \1 步之后各做一次"
                r"学习量检查并计时,t_chk 取三者的最大值;检查之后,在训练循环内按 s_t 的代码路径\(第 6\.3 节\)做一次完整 DEV 评测并记录"
                r"显存,任一方法的 `max_memory_reserved` > 0\.80 × 总显存 → 在任何训练之前停止,BLOCKED,报告 Owner\(.*\);按第 12 节"
                r"的 ST11 公式估算总 GPU 时间。记录 `results/preflight_record\.json`。" % NUM,
                protocol_line(protocol_text, "2. 预检(ST11)"), "v1b 10 step 2").groups()
    if float(lr) not in lsel.candidates:
        raise ImplementationFail("preflight L learning rate %s is not an L candidate" % lr)
    return int(n), float(lr)


def check_status_vocabulary(protocol_text):
    """Section 9.6 (v1): the fixed status words of the frozen protocol must be errors.STATUSES (same words, same
    order)."""
    line = protocol_line(protocol_text, "固定词汇沿用 Pilot 第 9 节:")
    m = _fm(r"固定词汇沿用 Pilot 第 9 节:((?:`[A-Z_]+`(?: / )?)+),.*", line, "protocol 9.6 vocabulary")
    words = tuple(w.strip().strip("`") for w in m.group(1).split(" / "))
    _eq(words, STATUSES, "section 9.6 status vocabulary vs errors.STATUSES")
    return words


# ------------------------------------------------------------------------------------------------------------- all

@dataclass(frozen=True)
class Contract:
    training: Training
    methods: dict
    iso: Iso
    l_selection: LSelection
    gpu_trial: GpuTrial
    evaluation: Evaluation
    statistics: Statistics
    gate0: Gate0
    gate_d: GateD
    comparisons: Comparisons
    compute: Compute
    statuses: tuple
    preflight_steps: int
    preflight_l_lr: float
    training_seeds: tuple
    pilot: Pilot


def load(fz):
    """Parse every value from the frozen files of `fz` (metrix_e1v1b.frozen.Frozen)."""
    text, v1 = fz.protocol_text, fz.v1_protocol_text
    _target_sentences(fz.target_space)
    training, methods, lsel, trial = _training_and_methods(fz)
    iso = _iso(fz, text)
    ev = _evaluation(fz)
    _eq(ev.endoftext_id, training.endoftext_id, "endoftext id")
    gate0 = _gate0(v1, text, iso)
    n_pre, lr_pre = preflight(text, lsel)
    if n_pre > methods["F"].max_steps:
        raise ImplementationFail("preflight steps exceed a main run")
    return Contract(training=training, methods=methods, iso=iso, l_selection=lsel, gpu_trial=trial, evaluation=ev,
                    statistics=_statistics(fz, v1), gate0=gate0, gate_d=_gate_d(fz, v1),
                    comparisons=_comparisons(fz, iso, ev, v1), compute=_compute(fz, text, v1),
                    statuses=check_status_vocabulary(v1), preflight_steps=n_pre, preflight_l_lr=lr_pre,
                    training_seeds=methods["F"].seeds, pilot=_pilot(fz, gate0))
