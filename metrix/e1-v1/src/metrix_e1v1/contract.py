"""Every protocol value the stage B modules of METRIX E1-V1 use, read from the frozen files.

Implementation Task Order V1.0 section 3 (red line: thresholds, tolerances, dose ladder, seeds, hashes, templates and
the constants of the ST11 formula are read from the frozen files, never written into the code) and section 5 (frozen:
"提供全部冻结常量"). Sources, all bytes of the freeze commit through metrix_e1v1.frozen.Frozen:
  DOSE_SPACE.json      sections 4, 6.3, 6.4, 6.7, 11: methods, controls, dose ladder, iso tolerances, checkpoint rule,
                       training contract, GPU hours
  DAMAGE_MANIFEST.json sections 7, 8, 9.4: D1 domains and anchor groups, D2 letters, statistics, Gate D, margin,
                       comparisons
  DATA_MANIFEST.json   section 0 / 5: input conventions, seeds, anchor schedule, fact counts
  protocol text        sections 0 (determinism), 6.4 2a (exact rationals), 8, 9 (G0, T1-T3, CI levels, words,
                       vocabulary), 10 step 2 and 6 (preflight, ST3), 11 (FLOPs), 12 (ST11 formula), 13 (ST18)
  the E1-PILOT freeze commit (git cat-file; protocol "沿用 Pilot"): SEARCH_SPACE.json hardware check (ST8,
                       interpretation V1-I8), the protocol text (the section 10 record template, the section 11 stop
                       rows of the stops E1-V1 keeps unchanged, the section 8 "过难" bound; contract.Pilot).

Where a value is written inside a sentence, the whole sentence is matched (re.fullmatch) and the number taken from it:
a sentence that differs from the one this implementation was written for stops with IMPLEMENTATION_FAIL, so a changed
rule is never read with a stale meaning. Numbers the frozen files repeat are compared with each other.

Ported from metrix/e1-pilot/src/metrix_e1/contract.py (PROVENANCE.md); the values and sentences are those of E1-V1.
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

@dataclass(frozen=True)
class Method:
    """One trained arm: a dose-curve method (F, L, A) or a control (S, Y, Z0, P+)."""
    name: str
    corpus: str                     # data file
    batch: int
    passes: int                     # training length in passes (protocol 11)
    learning_rate: float
    weight_decay: float
    seeds: tuple
    curve: bool                     # F, L, A: evaluated at every dose point
    lora_rank: int = None           # L
    lora_alpha: int = None          # L
    anchor_lambda: float = None     # A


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
class Dose:
    passes: tuple                   # the 10 dose points k_j
    steps: tuple                    # 30 k_j
    d0: int                         # passes of d0
    targets: tuple                  # t (exact rationals)
    tau_dev: Fraction
    tau_test: Fraction
    always_saved: tuple             # protocol 6.7 "另外总是保存"


def _training_and_methods(fz):
    ds, dm = fz.dose_space, fz.data_manifest
    tc = ds["training_contract"]
    b1, b2, eps = _fm(r"AdamW, betas \(%s, %s\), eps %s" % (NUM, NUM, NUM), tc["optimizer"], "optimizer").groups()
    purpose = _fm(r"one permutation of the corpus per pass from rng_rule\(TRAIN_SEED, '(order:<k>)'\), k = 1\.\.; batches "
                  r"are consecutive slices \(interpretation B3\)", tc["example_order"], "example_order").group(1)
    _fm(r"one statement per sequence followed by <\|endoftext\|>; pad on the right to the longest sequence in the batch; "
        r"padding excluded from the loss", tc["sequence"], "sequence")
    _fm(r"token-weighted CE over all non-padding target positions \(interpretation B4\); A adds the anchor KL term of "
        r"Pilot section 4", tc["loss"], "loss")
    warm = int(_fm(r"linear from 0 over the first (\d+) steps \(pass 1\)", tc["warmup"], "warmup").group(1))
    _fm(r"constant after warmup \(no decay\)", tc["scheduler"], "scheduler")
    _fm(r"per method / control config; applied to 2-D weight matrices only, tied embedding included \(interpretation B7\)",
        tc["weight_decay"], "weight_decay")
    clip = float(_fm(r"global norm %s" % NUM, tc["gradient_clipping"], "gradient_clipping").group(1))
    _fm(r"bfloat16 autocast with float32 master weights and optimizer state; evaluation float32 without autocast",
        tc["precision"], "precision")
    ev_steps = int(_fm(r"DEV evaluation in place after step (\d+) \* k of every dose point, under model\.eval\(\) and "
                       r"torch\.no_grad\(\); it changes no parameter, gradient, optimizer state or random stream",
                       tc["evaluation"], "evaluation").group(1))
    _fm(r"not allowed", tc["early_stopping"], "early_stopping")
    spp = _eq(tc["steps_per_pass"], ev_steps, "steps per pass vs evaluation step")
    _eq(warm, spp, "warmup steps vs one pass (protocol 11: the first pass)")
    _eq(tc["gradient_accumulation"], 1, "gradient_accumulation (only 1 is implemented)")
    methods_j, controls = ds["methods"], ds["controls"]
    lora = _fm(r"base frozen; LoRA on ([a-z_, ]+) of all (\d+) layers; alpha = (\d+) \* rank; dropout %s; B initialised "
               r"to 0; A per interpretation B5" % NUM, methods_j["L"]["definition"], "methods.L.definition").groups()
    k_anchor = int(_fm(r"F plus lambda \* KL\(p_base \|\| p_theta\) on anchor text, (\d+) anchor documents per step, "
                       r"token-weighted \(Pilot section 4; interpretation B6\)", methods_j["A"]["definition"],
                       "methods.A.definition").group(1))
    _fm(r"all parameters trainable, trained on train_F", methods_j["F"]["definition"], "methods.F.definition")
    mul, mod, imax, last = (int(x) for x in _fm(
        r"step s uses documents \((\d+)\*s \+ i\) mod (\d+), i = 0\.\.(\d+); optimizer steps are numbered s = 1\.\.(\d+); "
        r"documents numbered 0\.\.\d+ in anchor_text\.jsonl order \(interpretation B1\)", dm["anchor_text"]["schedule"],
        "anchor_text.schedule").groups())
    _eq(imax + 1, k_anchor, "anchor documents per step")
    _eq(mul, k_anchor, "anchor schedule multiplier")
    n_docs = int(_fm(r"first (\d+) documents in file order with at least \d+ characters", dm["anchor_text"]["selection"],
                     "anchor_text.selection").group(1))
    _eq(mod, n_docs, "anchor schedule modulus vs anchor documents")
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
    seeds = tuple(_eq(ds["seeds"]["training_seeds"], dm["seeds"]["TRAIN_SEEDS"], "training seeds"))
    passes = tc["passes"]
    out = {}
    for name in ("F", "L", "A"):
        c = methods_j[name]["config"]
        out[name] = Method(name=name, corpus="train_F.jsonl", batch=tc["batch_size_statements"], passes=passes[name],
                           learning_rate=c["learning_rate"], weight_decay=c["weight_decay"], seeds=seeds, curve=True,
                           lora_rank=c.get("rank"), lora_alpha=c.get("alpha"), anchor_lambda=c.get("anchor_lambda"))
    _eq(out["L"].lora_alpha, int(lora[2]) * out["L"].lora_rank, "L alpha = 2 * rank")
    f = out["F"]
    for name in ("S", "Y"):
        c = controls[name]
        _eq(c["config"], "F", "controls.%s.config" % name)
        out[name] = Method(name=name, corpus="%s.jsonl" % c["corpus"], batch=c.get("batch", tc["batch_size_statements"]),
                           passes=_eq(c["passes"], passes[name], "%s passes" % name), learning_rate=f.learning_rate,
                           weight_decay=f.weight_decay, seeds=seeds, curve=False)
    _eq(out["Y"].batch, tc["batch_size_Y"], "Y batch")
    for name in ("Z0", "P+"):
        c = controls[name]
        _eq((c["code_path"], c["corpus"]), ("F", "train_F"), "controls.%s code path and corpus" % name)
        out[name] = Method(name=name, corpus="train_F.jsonl", batch=tc["batch_size_statements"],
                           passes=_eq(c["passes"], passes[name], "%s passes" % name), learning_rate=c["learning_rate"],
                           weight_decay=c["weight_decay"], seeds=tuple(_eq(c["seeds"], list(seeds), "%s seeds" % name)),
                           curve=False)
    for m in out.values():
        _eq(corpus_rows[m.corpus] // m.batch, spp, "%s rows / batch vs steps per pass" % m.name)
    _eq(last, out["F"].passes * spp, "anchor schedule last step vs F, L, A steps")
    tr = Training(betas=(float(b1), float(b2)), eps=float(eps), steps_per_pass=spp, order_purpose=purpose,
                  warmup_steps=warm, grad_clip_norm=clip, grad_accumulation=1,
                  lora_modules=tuple(x.strip() for x in lora[0].split(",")), lora_layers=int(lora[1]),
                  lora_dropout=float(lora[3]), lora_alpha_per_rank=int(lora[2]), anchor_docs_per_step=k_anchor,
                  anchor_n_docs=n_docs, anchor_schedule=(mul, mod, imax), endoftext_id=eot, corpus_rows=corpus_rows)
    return tr, out


def _dose(fz, methods, protocol_text):
    ds = fz.dose_space
    d, iso, cr = ds["dose"], ds["iso"], ds["checkpoint_retention"]
    spp = ds["training_contract"]["steps_per_pass"]
    passes, steps = tuple(d["ladder_passes"]), tuple(d["ladder_steps"])
    _eq(len(passes), d["points"], "dose points")
    _eq(steps, tuple(spp * k for k in passes), "ladder steps = 30 k")
    _eq(list(passes), sorted(set(passes)), "ladder increasing")
    _eq(tuple(d["same_for"]), ("F", "L", "A"), "dose.same_for")
    for m in ("F", "L", "A"):
        _eq(methods[m].passes, passes[-1], "%s passes vs largest dose" % m)
    if d["d0_passes"] not in passes:
        raise ImplementationFail("d0 (%r passes) is not a dose point" % d["d0_passes"])
    for m in ("S", "Y", "P+"):
        _eq(methods[m].passes, d["d0_passes"], "%s passes vs d0" % m)
    # protocol 6.4 2a: t, tau_DEV, tau_TEST as exact rationals of the stated decimal strings
    line = protocol_line(protocol_text, "2a. **算术**")
    frac = [Fraction(x) for x in re.findall(r'`Fraction\("([0-9.]+)"\)`', line)]
    targets = tuple(exact(x) for x in iso["targets"])
    _eq(tuple(frac), targets + (exact(iso["tau_dev"]), exact(iso["tau_test"])), "protocol 6.4 2a vs DOSE_SPACE iso")
    _fm(r"j\* = smallest j >= 2 with a_\{j-1\} < t <= a_j; none -> NOT_REACHED for that seed", iso["bracket"], "iso.bracket")
    _fm(r"t - a_\{j\*-1\} <= %s and a_\{j\*\} - t <= %s, otherwise NOT_REACHED for that seed" % (
        re.escape("%.2f" % iso["tau_dev"]), re.escape("%.2f" % iso["tau_dev"])), iso["tau_dev_rule"], "iso.tau_dev_rule")
    _fm(r"w = \(t - a_\{j\*-1\}\) / \(a_\{j\*\} - a_\{j\*-1\}\); per-unit value v_t = \(1 - w\) \* v\(lo\) \+ w \* v\(hi\); the "
        r"same w on TEST", iso["interpolation"], "iso.interpolation")
    _fm(r"a method is comparable at t only if all 3 seeds are bracketed; otherwise NOT_REACHED; no extrapolation",
        iso["method_rule"], "iso.method_rule")
    _eq(iso["dev_only"], True, "iso.dev_only")
    _fm(r"\|Acq_TEST\(X, t\) - Acq_TEST\(F, t\)\| > %s \(seed-average of interpolated TEST accuracies\) -> MATCH_FAILED"
        % re.escape("%.2f" % iso["tau_test"]), iso["tau_test_rule"], "iso.tau_test_rule")
    _fm(r"after the DEV evaluation of dose point j: save \(with state_sha256\) if some target t not yet crossed before j has "
        r"\|a_j - t\| <= %s; never delete" % re.escape("%.2f" % iso["tau_dev"]), cr["rule"], "checkpoint_retention.rule")
    _eq(cr["always_saved"], ["F at d0 (3 seeds)", "S and Y final (3 seeds each)", "P+ final (3 seeds)",
                             "Z0 final (3 seeds)"], "checkpoint_retention.always_saved")
    _fm(r"full float32 state_dict for F, A, S, Y, P\+, Z0; adapter parameters plus the base state_sha256 for L",
        cr["format"], "checkpoint_retention.format")
    return Dose(passes=passes, steps=steps, d0=d["d0_passes"], targets=targets, tau_dev=exact(iso["tau_dev"]),
                tau_test=exact(iso["tau_test"]), always_saved=("F@d0", "S", "Y", "P+", "Z0"))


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


def _gate0(text):
    r = {k: protocol_row(text, k) for k in ("G0.1", "G0.2", "G0.3", "G0.4", "G0.5", "G0.6", "G0.7", "G0.8", "G0.9")}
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
    _fm(r"\*\*只报告,不设门槛\*\*:seed-average `Acc\(F@32 遍, DEV-QA, learned\)`。.*", r["G0.9"], "G0.9")
    t = protocol_line(text, "**TEST 确认**")
    t1 = float(_fm(r"\*\*TEST 确认\*\*\(第 10 节第 11 步,与 Gate M 的 TEST 评测同一次\):T1 seed-average "
                   r"`Acc\(F@d0, TEST-QA, learned\)` ≥ %s,且 seed-average Δ\(F@d0−N\) 的 95%% CI 下界 > 0;T2 S、Y 在 TEST-QA "
                   r"上满足 G0\.6、G0\.7 的同样数值;T3 N 在 TEST-QA 上满足 G0\.3 的同样范围\(含 `Acc_CB\(N\)`,解释 B24\)。" % NUM,
                   t, "T1-T3").group(1))
    st3 = [float(x) for x in _fm(r"6\. F 的种子 101 曲线\(32 遍,10 个剂量点\);ST3:`Acc_CB\(F@d0\)` < %s 或 `Acq\(F@d0\)` < %s → "
                                r"停,不跑其余训练。.*" % (NUM, NUM), protocol_line(text, "6. F 的种子 101 曲线"), "ST3").groups()]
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


def _comparisons(fz, dose, ev, protocol_text):
    c = fz.damage_manifest["comparison"]
    t = _fm(r"TEST, t = %s, D1-diff, Delta\(L-F\) and Delta\(A-F\); Bonferroni over the 2: 97\.5%% CI" % NUM,
            c["primary"], "comparison.primary").group(1)
    primary_t = Fraction(t)
    if primary_t not in dose.targets:
        raise ImplementationFail("primary t %s is not a comparison point" % t)
    _fm(r"- \*\*主比较族\(唯一\)\*\*:TEST 上、t = %s、指标 `D1-diff` 的两个比较 Δ\(L−F\) 与 Δ\(A−F\)。.*" % re.escape(t),
        protocol_line(protocol_text, "- **主比较族"), "protocol 9.4 primary")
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
    dev_evaluations: int            # 107


ST11_QUANTITIES = ("G", "t_load", "t_F", "t_L", "t_A", "t_ev", "t_save", "t_reload")


def _compute(fz, protocol_text):
    tc = fz.dose_space["training_contract"]
    h = float(tc["gpu_hours_limit"])
    frac, bound = _fm(r"%s \* gpu_hours_limit = %s hours; estimate E by the formula of protocol section 12 \(replaces "
                      r"interpretation B17\)" % (NUM, NUM), tc["st11_bound"], "st11_bound").groups()
    _eq(float(frac) * h, float(bound), "ST11 bound = fraction x H")
    _fm(r".*ST7 = %s 小时,ST11 界限 = %s × %s = %s 小时。.*" % (re.escape("%g" % h), re.escape(frac), re.escape("%g" % h),
                                                         re.escape(bound)),
        protocol_line(protocol_text, "- **GPU 累计时间上限 H"), "protocol 12 H")
    formula = protocol_line(protocol_text, "  E = [ ").strip()
    body = _fm(r"E = \[ (.+) \] / 3600", formula, "protocol 12 ST11 formula").group(1)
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
    st18 = _fm(r"保存 checkpoint 之前的可用磁盘少于 (\d+) × %s GB\(.*\)" % NUM, protocol_row(protocol_text, "ST18").split(" | ")[0],
               "ST18").groups()
    cublas = _fm(r".*`CUBLAS_WORKSPACE_CONFIG=([:0-9]+)`\)沿用 Pilot 第 0、7 节\(ST8、ST9\)。.*",
                 protocol_line(protocol_text, "**环境**"), "protocol 0 determinism").group(1)
    fl = _fm(r"算力记录的算法沿用 Pilot 第 10 节与解释 B18\(训练 FLOPs ≈ (\d+)·P·T,前向 ≈ (\d+)·P·T;A 的锚文本算力 = (\d+)·P·T_anchor "
             r"\+ (\d+)·P·T_anchor 单列\);.*", protocol_line(protocol_text, "算力记录的算法"), "protocol 11 FLOPs").groups()
    _eq((fl[2], fl[3]), (fl[1], fl[0]), "anchor FLOPs = forward + train coefficients")
    pilot_commit = re.fullmatch(r".*, frozen commit ([0-9a-f]{40})", fz.dose_space["origin"]["pilot_protocol"]).group(1)
    pss = json.loads(FZ.git_blob(fz.repo_root, pilot_commit, PILOT_REL + "/SEARCH_SPACE.json"))
    hw = pss["training_contract"]["hardware"]
    _eq(hw["gpu"], tc["hardware"]["gpu"], "GPU (E1-PILOT SEARCH_SPACE vs DOSE_SPACE)")
    prefix, gib = _fm(r"torch\.cuda\.get_device_name\(0\) starts with '([^']+)' and "
                      r"torch\.cuda\.get_device_properties\(0\)\.total_memory >= (\d+) \* 2\*\*30; otherwise BLOCKED \(ST8\)",
                      hw["check"], "E1-PILOT SEARCH_SPACE hardware.check").groups()
    _fm(r"Pilot section 7 \(ST9\)", tc["hardware"]["device_name_rule"], "hardware.device_name_rule")
    dev_ev = fz.dose_space["counts"]["dev_evaluations"]
    if (float(dev_ev), "t_ev") not in terms:
        raise ImplementationFail("ST11 formula has no term %d·t_ev (DOSE_SPACE counts.dev_evaluations)" % dev_ev)
    return Compute(gpu_hours_limit=h, st11_fraction=float(frac), st11_terms=tuple(terms),
                   disk_min_bytes=int(st18[0]) * float(st18[1]) * 1e9, cublas_workspace_config=cublas,
                   train_flops=int(fl[0]), forward_flops=int(fl[1]), device_prefix=prefix, device_min_gib=int(gib),
                   dev_evaluations=dev_ev)


@dataclass(frozen=True)
class Pilot:
    """The E1-PILOT protocol at its freeze commit (protocol v1: "沿用 Pilot 第 x 节"; read as V1-I3, V1-I8)."""
    commit: str
    protocol_text: str
    too_hard_below: float           # Pilot section 8: seed-average Acc(F) below it is "对该模型与该训练量过难"


def _pilot(fz, gate0):
    commit = re.fullmatch(r".*, frozen commit ([0-9a-f]{40})", fz.dose_space["origin"]["pilot_protocol"]).group(1)
    text = FZ.git_blob(fz.repo_root, commit, PILOT_REL + "/METRIX_E1_PROTOCOL.md").decode("utf-8")
    hard, lo, hi = _fm(r"- seed-average `Acc\(F, DEV-QA, learned\)` < %s 记为“对该模型与该训练量过难”;在 \[%s, %s\) 记为 "
                       r"OPTIMIZATION_OR_CAPACITY_UNRESOLVED。两者都属于 PIPELINE_NOT_QUALIFIED。" % (NUM, NUM, NUM),
                       protocol_line(text, "- seed-average `Acc(F, DEV-QA, learned)` <"), "Pilot section 8 too-hard line").groups()
    _eq(float(lo), float(hard), "Pilot too-hard bound vs unresolved interval")
    _eq(float(hi), gate0.g5_acc_min, "Pilot unresolved interval upper bound vs E1-V1 G0.5")
    v1 = _fm(r".*F 的正确率 < %s 与 \[%s, %s\) 的标注沿用 Pilot 第 8 节。.*" % (NUM, NUM, NUM),
             protocol_line(fz.protocol_text, "任一不满足 → PIPELINE_NOT_QUALIFIED"), "protocol 9.1 Pilot labels").groups()
    _eq(tuple(float(x) for x in v1), (float(hard), float(lo), float(hi)), "protocol 9.1 vs Pilot section 8 labels")
    return Pilot(commit=commit, protocol_text=text, too_hard_below=float(hard))


def preflight_steps(protocol_text):
    """Protocol section 10 step 2: F, L, A each run the first n steps for the timing (ST11)."""
    return int(_fm(r"2\. 预检\(ST11\):在 A100 上跑 F、L、A 各前 (\d+) 步并计时,.*", protocol_line(protocol_text, "2. 预检(ST11)"),
                   "protocol 10 step 2").group(1))


def check_status_vocabulary(protocol_text):
    """Section 9.6: the fixed status words of the frozen protocol must be errors.STATUSES (same words, same order)."""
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
    dose: Dose
    evaluation: Evaluation
    statistics: Statistics
    gate0: Gate0
    gate_d: GateD
    comparisons: Comparisons
    compute: Compute
    statuses: tuple
    preflight_steps: int
    training_seeds: tuple
    pilot: Pilot


def load(fz):
    """Parse every stage B value from the frozen files of `fz` (metrix_e1v1.frozen.Frozen)."""
    text = fz.protocol_text
    training, methods = _training_and_methods(fz)
    dose = _dose(fz, methods, text)
    ev = _evaluation(fz)
    _eq(ev.endoftext_id, training.endoftext_id, "endoftext id")
    gate0 = _gate0(text)
    return Contract(training=training, methods=methods, dose=dose, evaluation=ev, statistics=_statistics(fz, text),
                    gate0=gate0, gate_d=_gate_d(fz, text), comparisons=_comparisons(fz, dose, ev, text),
                    compute=_compute(fz, text), statuses=check_status_vocabulary(text),
                    preflight_steps=preflight_steps(text), training_seeds=methods["F"].seeds, pilot=_pilot(fz, gate0))
