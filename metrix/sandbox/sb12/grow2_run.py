"""SANDBOX：不是证据

What run_sb12.py, run_sb13.py and run_sb14.py share (metrix/sandbox/sb12/OWNER_MESSAGE.md parts A-D, F): SB9's
grow_run (metrix/sandbox/sb9/grow_run.py, imported read only: the setup before the GPU clock, N loaded once and
checked, the check handler, the training call, the run record, the reading of an earlier run's result) with GROW2's
parts: the dictionaries built before the GPU clock from the training sequences and the anchor documents (grow2.build;
a fact left without a key refuses the run: part G), the model with its dictionary (grow2.Grow2Model), the A3 records,
the recipe written into the run record.

Smoke: as SB9's (E2B's random smoke model with the real model's 28 layers, SB3's synthetic data); no real weight is
loaded on the CPU.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SANDBOX = HERE.parent
SB9_DIR = SANDBOX / "sb9"
for _p in (HERE, SB9_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import grow_run as GR                                   # noqa: E402  (installs SB4's TEST guard first)
import grow2 as G2                                      # noqa: E402

G = G2.G
SD, R6, R4, LM, TR, T, DT, D, E, EV, MD, P = GR.SD, GR.R6, GR.R4, GR.LM, GR.TR, GR.T, GR.DT, GR.D, GR.E, GR.EV, \
    GR.MD, GR.P
torch = GR.torch
ImplementationFail = GR.ImplementationFail
REPO = GR.REPO
DONE, CUT, NOT_RUN, ERROR, MEMORY_STOP = GR.DONE, GR.CUT, GR.NOT_RUN, GR.ERROR, GR.MEMORY_STOP
SMOKE_COMMON_FACTS = 6     # CPU smoke only: SB3's synthetic names (SmokelandCapNatL1 ...) share every n-gram of a
#                            name with 5 facts by construction, so rule (b) with 4 leaves facts without a key (the
#                            refusal of part G, kept as a test); the A100 run always uses grow2.COMMON_FACTS = 4
SHARED_CODE = (HERE, SB9_DIR, R6.HERE, R6.SB4_DIR)       # the code every GROW2 run executes (sb12, sb9, sb6, sb4)


def check_plan(contract):
    G2.check_plan(contract)
    return True


def n_layers(st):
    """The number of decoder layers of the model the run loads (smoke: the smoke configuration; A100: the pinned
    config.json), read before the GPU clock."""
    if st["smoke"]:
        return int(GR.smoke_config(st["fz"], st["inputs"])[0].num_hidden_layers)
    import json
    return int(json.loads((MD.model_dir(st["inputs"]) / "config.json").read_text(encoding="utf-8"))[
        "num_hidden_layers"])


def zero_key_refusal(rec):
    """Part G: the refusal text if some fact's sentences keep no dictionary key after the exclusions (the count and
    the facts per stage), else None. The exclusion rule is not relaxed."""
    zero = {k: rec[k]["zero_key_facts"] for k in ("stage1", "stage2") if rec[k]["zero_key_facts"]}
    if not zero:
        return None
    return ("REFUSED: after the exclusions %s have no dictionary key (OWNER_MESSAGE.md G: stop and report; the "
            "exclusion rule is not relaxed)" % "; ".join("%s: %d facts (%s)" % (k, len(v), ", ".join(v))
                                                         for k, v in zero.items()))


def add_dictionary(st):
    """A2 before the GPU clock: the dictionaries of both stages from the training sequences (st["seqs"]: batch 1 and
    batch 2 as trained) and the anchor documents encoded the same way. Part G: a fact whose sentences keep no key
    after the exclusions stops the run here (reported, the rule is not relaxed)."""
    tr = st["contract"].v1b.training
    b_rows = {k: D.batch_rows(st["rows"]["train_F.jsonl"], v) for k, v in st["batches"].items()}
    fact_ids = {k: [r["fact_id"] for r in v] for k, v in b_rows.items()}
    anchors = st["rows"]["anchor_text.jsonl"]
    anchor_seqs = T.encode_corpus(st["tok"], anchors, tr.endoftext_id)
    common = SMOKE_COMMON_FACTS if st["smoke"] else G2.COMMON_FACTS
    built = G2.build(st["seqs"], fact_ids, anchor_seqs, common_facts=common)
    rec = built["record"]
    if st["smoke"]:
        rec["smoke_note"] = ("smoke only: rule (b) counts >= %d facts (SB3's synthetic names share their n-grams "
                             "across 5 facts); the A100 run uses %d" % (common, G2.COMMON_FACTS))
    rec["anchor"]["reencoded_equal_to_stored_ids"] = sum(1 for a, r in zip(anchor_seqs, anchors)
                                                         if a[:-1] == list(r["ids"]))
    refused = zero_key_refusal(rec)
    if refused:
        raise SystemExit(refused)
    st["dict"] = {1: built[1], 2: built[2]}
    st["dict_record"] = rec
    st["n_layers"] = n_layers(st)
    s1, s2 = rec["stage1"], rec["stage2"]
    R4.log("dictionary: stage 1 %d keys (%d bigrams, %d trigrams; candidates %d, excluded (a) %d, (b) %d, both %d); "
           "stage 2 %d keys (+%d); keys per fact min / median / max %s / %s / %s (stage 1), %s / %s / %s (stage 2)" % (
               s1["keys"]["all"], s1["keys"]["bigrams"], s1["keys"]["trigrams"], s1["candidates"]["all"],
               s1["excluded_a_anchor"], s1["excluded_b_common"], s1["excluded_by_both"], s2["keys"]["all"],
               rec["stage2_new_keys"], s1["keys_per_fact"]["min"], s1["keys_per_fact"]["median"],
               s1["keys_per_fact"]["max"], s2["keys_per_fact"]["min"], s2["keys_per_fact"]["median"],
               s2["keys_per_fact"]["max"]))
    return rec


def setup(a, owner_rel, label, results_dir, smoke_dir, sim_dir, result_names, sim_note):
    """SB9's setup, then the dictionaries (before the GPU clock)."""
    st = GR.setup(a, owner_rel, label, results_dir, smoke_dir, sim_dir, result_names, sim_note)
    check_plan(st["contract"])
    add_dictionary(st)
    return st


def texts(ctx):
    """A3's three texts as lists of token ids: the D1 DEV evaluation text (the windows' stored ids), the GSM8K and
    the IFEval prompts (the generation contexts)."""
    return {"d1_dev": [list(w["ids"]) for w in GR.d1_windows(ctx)],
            "gsm8k_prompts": [list(c) for c in ctx.gen["gsm8k"]["contexts"]],
            "ifeval_prompts": [list(c) for c in ctx.gen["ifeval"]["contexts"]]}


def trigger_record(ctx, st):
    """A3's trigger rates of both dictionaries (no model: computed on the CPU before the GPU clock)."""
    tx = texts(ctx)
    return {"stage%d" % n: G2.trigger_rates(st["dict"][n], tx, ctx.ev.endoftext_id, "cpu") for n in (1, 2)}


def attach(ctx, layers, number, out):
    """New zero tables on N for `layers` with the dictionary of stage `number` (a layer number beyond the model's
    stops the run: grow.LayerOutOfRange)."""
    d = ctx.shared["dict"][number]
    grow = G2.Grow2Model(ctx.shared["base"], layers, d)
    out["tables"] = {"layers": list(layers), "rows": grow.rows, "hidden": grow.hidden,
                     "bytes": G2.table_bytes(len(layers), grow.hidden, grow.rows), "dictionary_stage": number,
                     "dictionary_sha256": d.sha256()}
    return grow


def train_seqs(ctx, number):
    return [s for b in G2.STAGE_BATCHES[number] for s in ctx.seqs[b]]


def grow_stats(ctx, grow, rows_updated, number, op, out):
    """A3 after a training (a timed operation): the rows' norms against the residual stream's on the stage's
    training sequences, the trigger rates."""
    with op("grow_stats", "%s: A3 records" % out["name"]) as t:
        st = G2.stats(grow, rows_updated, train_seqs(ctx, number), texts(ctx), ctx.ev.endoftext_id, ctx.device)
    st["op_seconds"] = t["seconds"]
    out["stats"] = st
    out["parts_done"].append("stats")
    tb = st["tables"]
    lo, hi = min(tb, key=lambda k: tb[k]["ratio_nonzero_rows"] or 0), max(tb, key=lambda k: tb[k][
        "ratio_nonzero_rows"] or 0)
    ctx.log("%s: non-zero rows %s..%s of %d; row / residual L2 ratio (non-zero rows) %.4f (layer %s) .. %.4f (layer "
            "%s); trigger rate D1 %.4f, GSM8K %.4f, IFEval %.4f (%.1f s)" % (
                out["name"], min(v["nonzero_rows"] for v in tb.values()), max(v["nonzero_rows"] for v in tb.values()),
                grow.rows, tb[lo]["ratio_nonzero_rows"] or 0.0, lo, tb[hi]["ratio_nonzero_rows"] or 0.0, hi,
                st["trigger"]["d1_dev"]["rate"] or 0.0, st["trigger"]["gsm8k_prompts"]["rate"] or 0.0,
                st["trigger"]["ifeval_prompts"]["rate"] or 0.0, t["seconds"]))
    return st


def plan_record(contract):
    tr = contract.v1b.training
    return {"recipe": {"name": "GROW2", "ngrams": list(G2.NGRAMS),
                       "addressing": "exact dictionary: key = the token-id bigram / trigram; the injection at "
                                     "position t = the sum of the rows of the keys among the two n-grams ending at "
                                     "t; no key: no injection, no row",
                       "keys": "the n-grams of the stage's training sequences (sentence ids + <|endoftext|>) minus "
                               "(a) those in an anchor document encoded the same way, (b) those in the sentences "
                               "of >= %d facts of both batches (the dictionary record's common_facts is the "
                               "count used); stage-1 keys are rows 0..K1-1 of the stage-2 dictionary" %
                               G2.COMMON_FACTS,
                       "injection": "forward pre-hook on model.layers[L]: the layer's input residual stream + the "
                                    "injection (no-grad: torch.where(inj != 0, h + inj, h); a call without a key "
                                    "leaves the input as it is)",
                       "table_dtype": "float32", "init": "zeros",
                       "optimizer": "RowAdam (SB9's: torch.optim.SparseAdam's update on the hit rows), betas %s, "
                                    "eps %s, no weight decay, constant learning rate, no warmup" % (
                                        list(tr.betas), tr.eps),
                       "grad_clip_norm": tr.grad_clip_norm, "loss": "train.token_ce (F)",
                       "stage_parts": {"1": [list(p) for p in DT.STAGE_PARTS[1]],
                                       "2": [list(p) for p in DT.STAGE_PARTS[2]]}, "s_max": G2.S_MAX},
            "configs": [{"name": n, "layers": x if x == G2.ALL else list(x), "lr": lr} for n, x, lr in G2.CONFIGS],
            "checks": R6.rule_record(contract.checks), "stage2_checks": R6.rule_record(DT.check_rule(contract, 2)),
            "d2prime": {"number": R6.D2PRIME.number, "name": R6.D2PRIME.name},
            "evaluation_parts": list(P.EVAL_PARTS)}


def run_record(st, purpose, here_dirs, first_estimate):
    """SB9's run record with GROW2's plan, the dictionary records and the number of layers."""
    res = GR.run_record(st, purpose, here_dirs, first_estimate)
    res["plan"] = plan_record(st["contract"])
    res["dictionary"] = st["dict_record"]
    res["model_layers"] = st["n_layers"]
    return res


def make_context(st, guard, memory, load_base, n_units, n_acq1, n_sha, write):
    ctx = GR.make_context(st, guard, memory, load_base, n_units, n_acq1, n_sha, write)
    ctx.shared["dict"] = st["dict"]
    return ctx


def config_record(cfg, n):
    """A configuration as the records hold it: the layer set as written (\"all\" or the list) and resolved."""
    return {"name": cfg["name"], "number": cfg["number"],
            "layers": cfg["layers"] if cfg["layers"] == G2.ALL else list(cfg["layers"]),
            "layers_resolved": list(G2.config_layers(cfg, n)), "lr": cfg["lr"]}
