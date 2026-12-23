#!/usr/bin/env python3
"""METRIX-E2 protocol authoring: self-check of the Task Order V1.0 part 四, items 1-4 (item 5 is
e2_compute_estimate.py), and the data values the draft protocol and its four JSONs state.

CPU only. No model weights (the Qwen tokenizer files only). No TEST: no TEST file is generated; the MMLU test parquet
is neither downloaded nor opened (its row count 14,042 is the v1 manifest value, read from the file footer in v1);
in eval_sets.jsonl only the row prefix (domain and split fields) of a row of the "test" split is matched and counted
(the definition of v1 section 0, unchanged); no row of that split is decoded or parsed.

The v1b package (metrix/e1-v1b/src/metrix_e1v1b, frozen at cad9de8e) is imported read-only for the generators and the
leakage matchers; nothing under metrix/e1-v1b/ is written (run with python -B: no __pycache__).

Usage: python -I -B metrix/e2/audit/e2_selfcheck.py <inputs_dir>
  <inputs_dir>: qwen_tokenizer/, parcae_tokenizer/, anchor_source/, d2_source/ (the MMLU validation parquet only),
  each file checked against its v1b frozen sha256 before use.
Writes metrix/e2/audit/e2_selfcheck_values.json; prints the summary to stdout.
"""
import collections
import dataclasses
import json
import platform
import re
import sys
from fractions import Fraction
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "metrix" / "e1-v1b" / "src"))

from metrix_e1v1b import frozen as FZ          # noqa: E402
from metrix_e1v1b import data as D             # noqa: E402
from metrix_e1v1b import names as NM           # noqa: E402
from metrix_e1v1b import damage_data as DD     # noqa: E402
from metrix_e1v1b import leakage as LK         # noqa: E402

# ------------------------------------------------------------------------------------------ E2 values (protocol)
E2_DATA_SEED = 20261206
E2_FACT_PREFIX = "E2"
TRAIN_SEEDS = (101, 202, 303)
TRIAL_SEED = 909
STRATA = ("natural", "random")
D1_TEST_ROWS_PER_DOMAIN = 200          # rows with split == "test" per domain (counted below, must hold)
PILOT_TEST_POSITIONS = range(0, 25)    # Pilot D1 TEST: the first 25 test rows of each domain (v1 7.2)
V1B_TEST_FIRST_POSITION = 25           # v1b D1 TEST: rows after the first 25, first 100 kept (v1 7.2, v1b unchanged)
V1B_TEST_PER_DOMAIN = 100
E2_D1_TEST_POOL = range(125, 165)      # 40 rows per domain
E2_D1_DEV_POOL = range(165, 200)       # 35 rows per domain
E2_D1_PER_DOMAIN = 30                  # DEV and TEST windows per domain
E2_D2_DEV_ITEMS = 700
E2_D2_TEST_ITEMS = 700
MMLU_TEST_ROWS = 14042                 # v1 DAMAGE_MANIFEST d2.datasets.mmlu.test_source.rows (footer count)
V1B_D2_TEST_ITEMS = 800
RAG_TOP_K = 4
REPLAY_PURPOSE = "e2:replay:batch1:<k>"
STAGE2_PURPOSE = "e2:stage2:order:<k>"
BATCH = 8

OUT_JSON = Path(__file__).resolve().parent / "e2_selfcheck_values.json"


def sha(obj_bytes):
    return FZ.sha256_hex(obj_bytes)


def canon_sha(obj):
    return sha(FZ.canonical_bytes(obj))


def jsonl_sha(rows):
    return sha(FZ.jsonl_bytes(rows))


def section(title):
    print()
    print("=" * 100)
    print(title)
    print("=" * 100)


# ------------------------------------------------------------------------------------------------ batch split

def split_batches(facts):
    """Task Order 三.2 / SB1 rule: the learned facts in facts.jsonl order; within each stratum alternately to batch 1
    and batch 2, the first learned fact of the stratum to batch 1; each list in facts.jsonl order."""
    learned = [f for f in facts if f["exposure"] == "learned"]
    b1, b2 = set(), set()
    for st in STRATA:
        ids = [f["fact_id"] for f in learned if f["stratum"] == st]
        b1.update(ids[0::2])
        b2.update(ids[1::2])
    return {"batch1": [f["fact_id"] for f in learned if f["fact_id"] in b1],
            "batch2": [f["fact_id"] for f in learned if f["fact_id"] in b2]}


# ------------------------------------------------------------------------------------------------ streams

def stream(seed, purpose_template, n_rows, per_step, steps):
    """The row stream of protocol 11 (E2): the concatenation of the permutations
    P_k = rng_rule(seed, purpose with <k> = k).shuffle(list(range(n_rows))), k = 1, 2, ...; step s takes the rows at
    stream positions (s - 1) * per_step .. s * per_step - 1. Returns [[row indices of step s] for s = 1..steps]."""
    need = steps * per_step
    out, k = [], 0
    while len(out) < need:
        k += 1
        p = list(range(n_rows))
        FZ.rng_rule(seed, purpose_template.replace("<k>", str(k))).shuffle(p)
        out.extend(p)
    return [out[(s - 1) * per_step:s * per_step] for s in range(1, steps + 1)]


def draw_distribution(steps_rows, n_rows, upto):
    cnt = collections.Counter()
    for rows in steps_rows[:upto]:
        cnt.update(rows)
    per_row = [cnt.get(i, 0) for i in range(n_rows)]
    return dict(sorted(collections.Counter(per_row).items())), per_row


# ------------------------------------------------------------------------------------------------ RAG (protocol 8)

_WORD = re.compile(r"[0-9a-z]+")


def words(text):
    """Protocol 8 (RAG): the set of maximal runs of ASCII lowercase letters and digits of text.lower()."""
    return set(_WORD.findall(text.lower()))


def retrieve(question, library_words, k=RAG_TOP_K):
    """Indices of the k library sentences of highest score |words(q) & words(d)|; ties: smaller library index first."""
    q = words(question)
    scored = sorted(range(len(library_words)), key=lambda i: (-len(q & library_words[i]), i))
    return scored[:k]


def rag_user_content(question, sentences):
    """Protocol 8: the retrieved sentences in rank order, each followed by '\\n', then '\\n', then the question."""
    return "".join(s + "\n" for s in sentences) + "\n" + question


def chat_prompt(tok, content):
    """v1 section 0 (QA input): the pinned chat template, one user turn, no system prompt, add_generation_prompt=True,
    enable_thinking=False (the v1b evaluate.chat_prompt, not imported: that module needs torch)."""
    return tok.apply_chat_template([{"role": "user", "content": content}], tokenize=False, add_generation_prompt=True,
                                   enable_thinking=False)


# ------------------------------------------------------------------------------------------------ main

def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    inputs = Path(argv[1])
    values = {"label": "METRIX-E2 authoring self-check (not a result)", "python": platform.python_version()}

    section("0. frozen v1b package, inputs (file sha256 against the v1b frozen values)")
    fz = FZ.load(REPO)
    p, dp = D.params(fz), DD.damage_params(fz)
    print("v1b freeze commit:", fz.record.commit)
    from importlib import metadata
    libraries = {}
    for lib in ("transformers", "tokenizers", "pyarrow", "numpy", "torch"):
        try:
            libraries[lib] = metadata.version(lib)
        except metadata.PackageNotFoundError:
            libraries[lib] = None
    print("libraries (torch absent on purpose: tokenizer-only CPU check):", json.dumps(libraries, sort_keys=True))
    values["libraries"] = libraries
    paths = {k: v for k, v in D.input_paths(p, dp, inputs).items() if k != "d2_test_source"}
    paths["eval_sets"] = fz.repo_root / dp.d1_source
    input_sha = {}
    for key in sorted(paths):
        input_sha[key] = fz.check_file(paths[key], key)
        print("  %-28s %s = frozen" % (key, input_sha[key]))
    print("  d2_test_source               not downloaded, not opened (TEST)")
    values["inputs_sha256"] = input_sha
    tok = D.load_qwen_tokenizer(p, paths)
    DD.check_letter_tokens(dp, tok)
    ptok = D.load_parcae_tokenizer(paths)

    section("1. anchor texts, Pilot facts, V1 facts and V1 DEV damage sets regenerated (v1b reference hashes)")
    anchor = D.build_anchor(p, tok, paths["anchor_parquet"])
    anchor_texts = [r["text"] for r in anchor]
    fz.check_content("anchor_texts", canon_sha(anchor_texts))
    fz.check_generated("anchor_text.jsonl", jsonl_sha(anchor))
    pilot, _ = NM.NameGenerator(p.pilot_names, tok, anchor_texts).build()
    fz.check_content("pilot_facts", canon_sha(pilot))
    v1, _ = NM.NameGenerator(p.names, tok, anchor_texts).build(preseed=NM.strings_of(pilot))
    fz.check_content("facts", canon_sha(v1))
    tpl = D.templates_by(fz)
    fz.check_generated("train_F.jsonl", jsonl_sha(D.build_train_F(tpl, v1)))
    fz.check_generated("dev_qa.jsonl", jsonl_sha(D.build_dev_qa(p, tpl, v1)))
    fz.check_generated("candidates.json", canon_sha(D.build_candidates(p, v1)))
    v1_strings = NM.strings_of(v1)
    v1_d1_dev, _ = DD.build_d1_dev(dp, tok, ptok, paths["eval_sets"], anchor, v1_strings)
    fz.check_generated("general_dev.jsonl", jsonl_sha(v1_d1_dev))
    v1_d2_dev, _ = DD.build_d2_dev(dp, paths["d2_dev_source"], anchor, v1_strings)
    fz.check_generated("d2_dev.jsonl", jsonl_sha(v1_d2_dev))
    print("anchor_text.jsonl, Pilot facts, V1 facts.jsonl, train_F.jsonl, dev_qa.jsonl, candidates.json,")
    print("general_dev.jsonl, d2_dev.jsonl: all equal to the v1b reference hashes")
    print("Pilot facts %d (%d strings); V1 facts %d (%d strings); anchor documents %d" % (
        len(pilot), len(NM.strings_of(pilot)), len(v1), len(v1_strings), len(anchor)))

    section("2. E2 facts (DATA_SEED %d, fact_id prefix %s; accepted set pre-seeded with the Pilot and V1 strings)"
            % (E2_DATA_SEED, E2_FACT_PREFIX))
    pe = dataclasses.replace(p.names, data_seed=E2_DATA_SEED, fact_prefix=E2_FACT_PREFIX)
    preseed = NM.strings_of(pilot) + v1_strings
    facts, name_log = NM.NameGenerator(pe, tok, anchor_texts).build(preseed=preseed)
    facts2, _ = NM.NameGenerator(pe, tok, anchor_texts).build(preseed=preseed)
    if facts2 != facts:
        raise SystemExit("E2 facts differ between two generations")
    train_F = D.build_train_F(tpl, facts)
    dev_qa = D.build_dev_qa(p, tpl, facts)
    cands = D.build_candidates(p, facts)
    D.check_exposure(facts, cands, {"train_F": train_F})
    e2_strings = NM.strings_of(facts)
    by_id = {f["fact_id"]: f for f in facts}
    learned = [f for f in facts if f["exposure"] == "learned"]
    unread = [f for f in facts if f["exposure"] == "unread"]
    hashes = {"facts": canon_sha(facts), "facts.jsonl": jsonl_sha(facts), "train_F.jsonl": jsonl_sha(train_F),
              "dev_qa.jsonl": jsonl_sha(dev_qa), "candidates.json": canon_sha(cands),
              "anchor_text.jsonl": jsonl_sha(anchor)}
    print("preseed strings:", len(preseed), "(Pilot 320 + V1 640)")
    print("facts: %d (learned %d, unread %d); strings %d, distinct %d" % (
        len(facts), len(learned), len(unread), len(e2_strings), len(set(e2_strings))))
    print("generated twice: identical")
    print("draws per cell (entity, answer):", [(c["cell"], c["entity_draws"], c["answer_draws"]) for c in name_log])
    print("train_F rows %d; dev_qa rows %d; candidates %d facts x %d" % (
        len(train_F), len(dev_qa), len(cands), len(next(iter(cands.values())))))
    print("exposure matching (train_F): 0 violations")
    for k, v in hashes.items():
        print("  canonical sha256 %-18s %s" % (k, v))
    values["e2_data"] = {"hashes": hashes, "name_log": name_log, "counts": {
        "facts": len(facts), "learned": len(learned), "unread": len(unread), "strings": len(e2_strings),
        "distinct_strings": len(set(e2_strings)), "train_F": len(train_F), "dev_qa": len(dev_qa)}}

    section("3. Part 四 item 1: the two batches")
    split = split_batches(facts)
    b1, b2 = split["batch1"], split["batch2"]
    comp = {}
    for name, ids in split.items():
        c = collections.Counter((by_id[i]["stratum"], by_id[i]["relation"]) for i in ids)
        comp[name] = {"%s/%s" % k: v for k, v in sorted(c.items())}
    learned_ids = [f["fact_id"] for f in learned]
    checks = {
        "batch1_size": len(b1), "batch2_size": len(b2),
        "same_stratum_relation_composition": comp["batch1"] == comp["batch2"],
        "disjoint": not (set(b1) & set(b2)), "intersection": len(set(b1) & set(b2)),
        "union_is_the_240_learned": set(b1) | set(b2) == set(learned_ids), "union": len(set(b1) | set(b2)),
        "all_learned": all(by_id[i]["exposure"] == "learned" for i in b1 + b2),
        "batch1_sha256": canon_sha(b1), "batch2_sha256": canon_sha(b2),
    }
    for k, v in checks.items():
        print("  %-36s %s" % (k, v))
    print("  composition batch 1:", json.dumps(comp["batch1"]))
    print("  composition batch 2:", json.dumps(comp["batch2"]))
    print("  batch 1 first/last:", b1[:3], b1[-2:])
    print("  batch 2 first/last:", b2[:3], b2[-2:])
    values["batches"] = {"rule": "learned facts in facts.jsonl order; within each stratum (natural, random) alternately "
                                 "to batch 1 and batch 2, the first learned fact of the stratum to batch 1; each list "
                                 "in facts.jsonl order; sha256 = sha256 of the canonical JSON of the list",
                         "batch1": b1, "batch2": b2, "checks": checks, "composition": comp}

    # cross-batch distractors (information for the interference report)
    xb = {}
    for name, ids, other in (("batch1", b1, set(b2)), ("batch2", b2, set(b1))):
        other_answers = {by_id[i]["answer"] for i in other}
        dist = collections.Counter(sum(c in other_answers for c in cands[i] if c != by_id[i]["answer"]) for i in ids)
        xb[name] = dict(sorted(dist.items()))
    print("  distractors (of 3) that are answers of the other batch, facts per count:", json.dumps(xb))
    values["batches"]["cross_batch_distractors"] = xb

    section("4. Part 四 item 2: fact-level overlap of the E2 data with the V1 data (= v1b data) and the Pilot data")
    overlap = {}
    for ref_name, ref in (("V1 (v1 and v1b)", v1), ("Pilot", pilot)):
        total, det = LK.l7_pilot_disjoint(pe, facts, ref)
        ref_low = {s.lower() for s in NM.strings_of(ref)}
        triples = {(f["entity"], f["relation"], f["answer"]) for f in ref}
        row = {"a_lowercase_equal_strings": det["a"], "b_reject_if_same_stratum": det["b"],
               "c_fact_id_intersection": det["c"],
               "identical_entity_relation_answer_triples": sum((f["entity"], f["relation"], f["answer"]) in triples
                                                               for f in facts),
               "case_sensitive_equal_strings": sum(s in set(NM.strings_of(ref)) for s in e2_strings),
               "e2_entities_equal_ref_string_lowercase": sum(f["entity"].lower() in ref_low for f in facts),
               "e2_answers_equal_ref_string_lowercase": sum(f["answer"].lower() in ref_low for f in facts),
               "L7_style_total_a_b_c": total, "reference_facts": len(ref)}
        overlap[ref_name] = row
        print("  vs %s:" % ref_name)
        for k, v in row.items():
            print("    %-44s %s" % (k, v))
    values["overlap"] = overlap

    section("5. E2 leakage checks, DEV part (v1 section 3 rules; D1 DEV is not built in this round, see item 6)")
    ngram_anchor = LK.ngram_set([r["text"].split() for r in anchor], 13)
    corpora = {"train_F": [r["text"] for r in train_F], "anchor_text": anchor_texts}
    L = {}
    L["L1"] = LK.l1_template_hash(fz.split_manifest["templates"])[0]
    L["L2"] = LK.l2_template_ngram(fz.split_manifest["templates"], 4)[0]
    L["L3a"] = LK.substring_hits(NM.strings_of(unread), corpora, case_insensitive=True)[0]
    L["L3b"] = LK.substring_hits([f["answer"] for f in learned], {"anchor_text": anchor_texts}, True)[0]
    L["L4"] = LK.substring_hits([q["question"] for q in dev_qa], corpora, case_insensitive=False)[0]
    L["L5"] = LK.l5_identity(facts)[0]
    L["L7_vs_pilot_and_v1"] = overlap["V1 (v1 and v1b)"]["L7_style_total_a_b_c"] + overlap["Pilot"]["L7_style_total_a_b_c"]
    for k, v in L.items():
        print("  %-22s %s" % (k, v))
    values["leakage_dev"] = L

    section("6. Part 四 item 3: damage sets after excluding the Pilot, v1 and v1b DEV and TEST units")
    counts = DD.count_rows(paths["eval_sets"])
    rows_by = {"%s/%s" % k: v for k, v in sorted(counts.items())}
    print("  eval_sets.jsonl rows by domain/split (row prefix only):", json.dumps(rows_by))
    d1 = {}
    v1_dev_ids = collections.Counter(w["domain"] for w in v1_d1_dev)
    for d in dp.d1_domains:
        n_dev, n_test = counts[(d, "dev")], counts[(d, "test")]
        if n_test != D1_TEST_ROWS_PER_DOMAIN:
            raise SystemExit("domain %s has %d test rows, the protocol assumes %d" % (d, n_test, D1_TEST_ROWS_PER_DOMAIN))
        free = [i for i in range(n_test) if i not in PILOT_TEST_POSITIONS
                and not V1B_TEST_FIRST_POSITION <= i < V1B_TEST_FIRST_POSITION + V1B_TEST_PER_DOMAIN]
        d1[d] = {"dev_split_rows": n_dev, "dev_split_rows_in_v1_dev": v1_dev_ids[d],
                 "dev_split_rows_free": n_dev - v1_dev_ids[d], "test_split_rows": n_test,
                 "test_rows_pilot_test": len(PILOT_TEST_POSITIONS),
                 "test_rows_v1b_test_if_none_excluded": V1B_TEST_PER_DOMAIN,
                 "test_rows_free_if_v1b_excluded_none": len(free), "free_positions": [free[0], free[-1]],
                 "e2_test_pool": [E2_D1_TEST_POOL.start, E2_D1_TEST_POOL.stop - 1, len(E2_D1_TEST_POOL)],
                 "e2_dev_pool": [E2_D1_DEV_POOL.start, E2_D1_DEV_POOL.stop - 1, len(E2_D1_DEV_POOL)],
                 "e2_windows_per_split": E2_D1_PER_DOMAIN}
        print("  D1 %-9s dev rows %d (all %d in v1 DEV, free %d); test rows %d: Pilot TEST 0-24, v1b TEST 25-124 "
              "(if v1b excluded none), free %d (positions %d-%d); E2 TEST pool %d-%d (%d), E2 DEV pool %d-%d (%d); "
              "E2 uses %d per split" % (d, n_dev, v1_dev_ids[d], n_dev - v1_dev_ids[d], n_test, len(free), free[0],
                                        free[-1], E2_D1_TEST_POOL.start, E2_D1_TEST_POOL.stop - 1,
                                        len(E2_D1_TEST_POOL), E2_D1_DEV_POOL.start, E2_D1_DEV_POOL.stop - 1,
                                        len(E2_D1_DEV_POOL), E2_D1_PER_DOMAIN))
    print("  D1: no row of the test split is decoded in this round; the content exclusions (L8 with the E2 strings,")
    print("      L6, ids equal to a v1 DEV window) of the E2 DEV pool run at E2 step 1, those of the TEST pool at")
    print("      TEST generation (with the v1b TEST rows regenerated there and checked against the v1b sha256)")
    values["d1"] = d1

    # D2 DEV (MMLU validation): not used by v1 DEV (= v1b DEV); E2 order and exclusions; take 700
    rows = DD._read_items(paths["d2_dev_source"], dp.d2_dev_rows)
    v1_rows = {x["source_row"] for x in v1_d2_dev}
    v1_prompts = {x["prompt"] for x in v1_d2_dev}
    order = list(range(len(rows)))
    FZ.rng_rule(E2_DATA_SEED, "d2:mmlu:validation:order").shuffle(order)
    matcher = LK.V1StringMatcher(e2_strings)
    eligible, reasons = [], collections.Counter()
    for i in order:
        if i in v1_rows:
            reasons["v1_dev_row"] += 1
            continue
        r = rows[i]
        a = r["answer"]
        if not isinstance(r["choices"], list) or len(r["choices"]) != 4 or type(a) is not int or not 0 <= a < 4:
            reasons["not_4_choices_or_answer"] += 1
            continue
        prompt = DD.d2_prompt(dp, r["question"], r["choices"])
        if matcher.hits(prompt):
            reasons["L8_e2_string"] += 1
            continue
        if LK.shares_ngram(ngram_anchor, prompt, 13):
            reasons["L6_anchor_13gram"] += 1
            continue
        if prompt in v1_prompts:
            reasons["prompt_equal_to_v1_dev_prompt"] += 1
            continue
        eligible.append({"source_row": i, "subject": r["subject"], "prompt": prompt, "answer": "ABCD"[a]})
    e2_d2_dev = [{"item": k, **e} for k, e in enumerate(eligible[:E2_D2_DEV_ITEMS])]
    d2 = {"validation_rows": len(rows), "v1_dev_rows": len(v1_rows), "free_rows": len(rows) - len(v1_rows),
          "exclusions_among_free_rows": dict(sorted((k, v) for k, v in reasons.items() if k != "v1_dev_row")),
          "eligible_after_all_exclusions": len(eligible), "e2_dev_items": len(e2_d2_dev),
          "e2_dev_canonical_sha256": jsonl_sha(e2_d2_dev),
          "e2_dev_last_order_position_used": order.index(e2_d2_dev[-1]["source_row"]) + 1,
          "test_rows_footer_v1_manifest": MMLU_TEST_ROWS, "v1b_test_items": V1B_D2_TEST_ITEMS,
          "test_rows_free_upper_bound": MMLU_TEST_ROWS - V1B_D2_TEST_ITEMS, "e2_test_items": E2_D2_TEST_ITEMS}
    for k, v in d2.items():
        print("  D2 %-38s %s" % (k, v))
    d2_texts = [x["prompt"] for x in e2_d2_dev]
    L6_d2 = len(LK.shared_ngrams([r["text"].split() for r in anchor], [t.split() for t in d2_texts], 13))
    L8_d2 = sum(1 for t in d2_texts if matcher.hits(t))
    print("  E2 d2_dev.jsonl: L6 = %d, L8 = %d (limits 0)" % (L6_d2, L8_d2))
    d2["L6"], d2["L8"] = L6_d2, L8_d2
    values["d2"] = d2
    values["leakage_dev"]["L6_D2_DEV"] = L6_d2
    values["leakage_dev"]["L8_D2_DEV"] = L8_d2

    section("7. Part 四 item 4: replay draws of batch-1 facts (F-rep1: 1 per step, S_max 240; F-rep4: 4 per step, "
            "S_max 360)")
    n1 = len(b1)
    rep = {}
    for seed in TRAIN_SEEDS + (TRIAL_SEED,):
        r1 = stream(seed, REPLAY_PURPOSE, n1, 1, 240)
        r4 = stream(seed, REPLAY_PURPOSE, n1, 4, 360)
        s7 = stream(seed, STAGE2_PURPOSE, len(b2), 7, 240)
        dup7 = sum(1 for rows_ in s7 if len(set(rows_)) < len(rows_))
        row = {"F-rep1": {str(t): draw_distribution(r1, n1, t)[0] for t in (60, 120, 240)},
               "F-rep4": {str(t): draw_distribution(r4, n1, t)[0] for t in (60, 120, 240, 360)},
               "F-rep1_batch2_part_steps_with_a_repeated_row_in_240": dup7,
               "F-rep1_batch2_draws_per_fact_at_240": draw_distribution(s7, len(b2), 240)[0]}
        rep[str(seed)] = row
        print("  seed %d" % seed)
        for t in (60, 120, 240):
            print("    F-rep1 after %3d steps: facts by number of draws %s" % (t, row["F-rep1"][str(t)]))
        for t in (60, 120, 240, 360):
            print("    F-rep4 after %3d steps: facts by number of draws %s" % (t, row["F-rep4"][str(t)]))
        print("    F-rep1 batch-2 part (7 per step): steps (of 240) with a repeated row: %d; batch-2 facts by draws at "
              "240: %s" % (dup7, row["F-rep1_batch2_draws_per_fact_at_240"]))
    # which batch-1 facts are drawn by step s does depend on the seed: overlap of the drawn sets at 60 steps
    sets60 = {s: {i for rows_ in stream(s, REPLAY_PURPOSE, n1, 1, 60) for i in rows_} for s in TRAIN_SEEDS}
    inter = len(set.intersection(*sets60.values()))
    print("  F-rep1, batch-1 facts drawn by step 60 in all three seeds: %d (each seed draws 60)" % inter)
    rep["drawn_by_60_in_all_three_seeds"] = inter
    values["replay"] = rep

    section("8. RAG reference on DEV (retrieval only; no model): recall and input tokens")
    library = [r["text"] for r in train_F]
    lib_words = [words(t) for t in library]
    lib_fact = [r["fact_id"] for r in train_F]
    rec1 = rec4 = n_learned_q = 0
    plain_tok = rag_tok = 0
    tie_at_4 = 0
    for q in dev_qa:
        top = retrieve(q["question"], lib_words)
        qw = words(q["question"])
        scores = sorted((len(qw & w) for w in lib_words), reverse=True)
        if scores[RAG_TOP_K - 1] == scores[RAG_TOP_K]:
            tie_at_4 += 1
        if by_id[q["fact_id"]]["exposure"] == "learned":
            n_learned_q += 1
            rec1 += lib_fact[top[0]] == q["fact_id"]
            rec4 += q["fact_id"] in [lib_fact[i] for i in top]
        plain = chat_prompt(tok, q["question"]) + "The answer is"
        rag = chat_prompt(tok, rag_user_content(q["question"], [library[i] for i in top])) + "The answer is"
        for c in cands[q["fact_id"]]:
            plain_tok += len(tok.encode(plain + " " + c, add_special_tokens=False))
            rag_tok += len(tok.encode(rag + " " + c, add_special_tokens=False))
    ratio = Fraction(rag_tok, plain_tok)
    rag_vals = {"library_sentences": len(library), "dev_questions": len(dev_qa), "learned_questions": n_learned_q,
                "recall_at_1": "%d/%d" % (rec1, n_learned_q), "recall_at_4": "%d/%d" % (rec4, n_learned_q),
                "questions_with_a_tie_at_rank_4": tie_at_4,
                "plain_input_tokens_dev": plain_tok, "rag_input_tokens_dev": rag_tok,
                "kappa_rag_over_plain": "%.6f" % float(ratio)}
    for k, v in rag_vals.items():
        print("  %-34s %s" % (k, v))
    ex = dev_qa[0]
    top = retrieve(ex["question"], lib_words)
    print("  example user content (DEV question 1):")
    print("    " + rag_user_content(ex["question"], [library[i] for i in top]).replace("\n", "\\n"))
    values["rag"] = rag_vals

    OUT_JSON.write_text(json.dumps(values, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    section("written: %s" % OUT_JSON.relative_to(REPO))
    print("RESULT: DONE")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
