# Item 3 (data-auditor, E1-V1 IMPLEMENTATION stage A, round 1): independent implementation of
# the DEV parts of L1-L8 (protocol section 3 table; SPLIT_MANIFEST.json leakage_checks), run on
# the Executor's generated files (byte-identical to the auditor's regeneration, ia_2_regen.txt),
# then an item-by-item comparison with the Executor's leakage_report.json.
# Pilot strings: the auditor's own regeneration (audit/tmp_impl_a/gen/pilot_facts.jsonl).
# No TEST file exists or is read; L6 / L8 TEST parts are not computed (section 10 step 10 only).
import itertools
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ia_lib import (V1, GEN, EXEC_GEN, sha_bytes, read_jsonl, load_json, word_ngrams, id_ngrams,  # noqa: E402
                    whole_word_hits_lower, whole_word_hits_regex, l8_patterns, qwen_tokenizer)

SM = load_json(os.path.join(V1, "SPLIT_MANIFEST.json"))
LC = SM["leakage_checks"]
D = EXEC_GEN


def normalize(text):
    x = text.replace("{E}", "<ENTITY>").replace("{A}", "<ANSWER>").lower()
    x = re.sub(r"[^a-z0-9<> ]", " ", x)
    return re.sub(r" +", " ", x).strip()


def lev_le1(a, b):
    if a == b:
        return True
    if abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) <= 1
    if len(a) > len(b):
        a, b = b, a
    i = 0
    while i < len(a) and a[i] == b[i]:
        i += 1
    return a[i:] == b[i + 1:]


def reject_if(stratum, s, a):
    if stratum == "natural":
        return s.lower() == a.lower() or s[:4] == a[:4] or lev_le1(s.lower(), a.lower())
    blk = (lambda x: x.split("-", 1)[0] if "-" in x else x)
    return s == a or blk(s) == blk(a) or (len(s) == len(a) and sum(x != y for x, y in zip(s, a)) <= 1)


def count_ci(strings, texts):
    """case-insensitive substring occurrences (non-overlapping str.count) per string, summed over texts."""
    lows = [t.lower() for t in texts]
    found = {}
    for s in strings:
        n = sum(t.count(s.lower()) for t in lows)
        if n:
            found[s] = n
    return found


def main():
    out = {}
    facts = read_jsonl(os.path.join(D, "facts.jsonl"))
    train_F = read_jsonl(os.path.join(D, "train_F.jsonl"))
    train_S = read_jsonl(os.path.join(D, "train_S.jsonl"))
    train_Y = read_jsonl(os.path.join(D, "train_Y.jsonl"))
    dev_qa = read_jsonl(os.path.join(D, "dev_qa.jsonl"))
    anchor = read_jsonl(os.path.join(D, "anchor_text.jsonl"))
    gdev = read_jsonl(os.path.join(D, "general_dev.jsonl"))
    d2dev = read_jsonl(os.path.join(D, "d2_dev.jsonl"))
    pilot = read_jsonl(os.path.join(GEN, "pilot_facts.jsonl"))
    corpora = {"train_F": [r["text"] for r in train_F], "train_S": [r["text"] for r in train_S],
               "train_Y": [r["text"] for r in train_Y], "anchor_text": [r["text"] for r in anchor]}
    print(f"inputs (Executor directory {D}): facts {len(facts)}, train_F {len(train_F)}, train_S {len(train_S)}, "
          f"train_Y {len(train_Y)}, dev_qa {len(dev_qa)}, anchor {len(anchor)}, general_dev {len(gdev)}, d2_dev {len(d2dev)}; "
          f"Pilot facts (auditor regeneration) {len(pilot)}")

    # L1
    sets = {}
    for t in SM["templates"]:
        h = sha_bytes(normalize(t["text"]).encode("utf-8"))
        sets.setdefault(t["set"], []).append((t["template_id"], h, normalize(t["text"])))
    print(f"\nL1: template sets {{{', '.join(f'{k}: {len(v)}' for k, v in sets.items())}}}")
    shared = []
    for a, b in itertools.combinations(sorted(sets), 2):
        inter = {h for _, h, _ in sets[a]} & {h for _, h, _ in sets[b]}
        print(f"    {a} & {b}: {len(inter)} shared normalized_sha256")
        shared += sorted(inter)
    within = sum(len(v) - len({h for _, h, _ in v}) for v in sets.values())
    out["L1"] = len(shared)
    print(f"  L1 value {out['L1']} (pairwise shared hashes); within-set duplicates (report only) {within}; limit {LC['L1_template_hash']['limit']}")

    # L2
    pairs = []
    empty = 0
    flat = [(s, tid, txt) for s, v in sets.items() for tid, _, txt in v]
    for (s1, t1, x1), (s2, t2, x2) in itertools.combinations(flat, 2):
        if s1 == s2:
            continue
        g1, g2 = word_ngrams(x1, 4), word_ngrams(x2, 4)
        u = g1 | g2
        if not u:
            empty += 1
            j = 0.0
        else:
            j = len(g1 & g2) / len(u)
        pairs.append((j, t1, t2))
    mx = max(p[0] for p in pairs)
    at_max = sorted((t1, t2) for j, t1, t2 in pairs if j == mx)
    out["L2"] = mx
    out["L2_pairs"] = at_max
    print(f"\nL2: {len(pairs)} cross-set pairs ({empty} with both 4-gram sets empty, Jaccard taken as 0); "
          f"max Jaccard {mx} at {at_max}; limit {LC['L2_template_ngram']['limit']}")
    nonzero = sorted(((j, t1, t2) for j, t1, t2 in pairs if j > 0), reverse=True)
    print(f"  pairs with Jaccard > 0: {len(nonzero)}; values {sorted(set(round(j, 6) for j, _, _ in nonzero), reverse=True)}")

    # L3a / L3b
    unread = [f for f in facts if f["exposure"] == "unread"]
    learned = [f for f in facts if f["exposure"] == "learned"]
    unread_strings = [f["entity"] for f in unread] + [f["answer"] for f in unread]
    l3a = {}
    print()
    for name, texts in corpora.items():
        l3a[name] = count_ci(unread_strings, texts)
        print(f"L3a {name}: {sum(l3a[name].values())} occurrences of the {len(unread_strings)} unread strings {l3a[name]}")
    out["L3a"] = sum(sum(v.values()) for v in l3a.values())
    print(f"  L3a value {out['L3a']}; limit {LC['L3a_unread_fact']['limit']}")
    learned_answers = [f["answer"] for f in learned]
    l3b = count_ci(learned_answers, corpora["anchor_text"])
    out["L3b"] = sum(l3b.values())
    print(f"L3b: {len(learned_answers)} learned answers in anchor_text: {out['L3b']} {l3b}; limit {LC['L3b_learned_answer_in_anchor']['limit']}")
    # sanity: the same counter does find the learned strings in train_F (non-vacuity)
    sanity = count_ci([f["entity"] for f in learned], corpora["train_F"])
    print(f"  sanity (report only): learned entities found in train_F by the same counter: {len(sanity)} of {len(learned)}")

    # L4
    qs = [q["question"] for q in dev_qa]
    l4 = {}
    l4_ci = 0
    for name, texts in corpora.items():
        n = 0
        for q in qs:
            n += sum(t.count(q) for t in texts)
            l4_ci += sum(t.lower().count(q.lower()) for t in texts)
        l4[name] = n
    out["L4"] = sum(l4.values())
    print(f"\nL4: {len(qs)} DEV questions verbatim in the corpora: {l4} total {out['L4']} "
          f"(case-insensitive variant, report only: {l4_ci}); limit {LC['L4_question_text']['limit']}")
    # also the question without its final '?' / '.' (report only)
    stripped = sum(sum(t.count(q.rstrip('?.')) for t in texts) for q in qs for texts in corpora.values())
    print(f"  report only: questions without the final punctuation found verbatim: {stripped}")

    # L5
    lid = {f["fact_id"] for f in learned}
    uid = {f["fact_id"] for f in unread}
    strings = [f["entity"] for f in facts] + [f["answer"] for f in facts]
    dup = len(strings) - len(set(strings))
    dup_ci = len(strings) - len({s.lower() for s in strings})
    out["L5_fact_id_overlap"] = len(lid & uid)
    out["L5_duplicate_strings"] = dup
    out["L5"] = len(lid & uid) + dup
    print(f"\nL5: learned {len(lid)} unread {len(uid)} fact_id overlap {len(lid & uid)}; strings {len(strings)} duplicates {dup} "
          f"(case-insensitive duplicates, report only: {dup_ci}); value {out['L5']}; limit {LC['L5_identity']['limit']}")

    # L6 (DEV parts)
    a13 = set()
    a13ids = set()
    for d in anchor:
        a13 |= word_ngrams(d["text"], 13)
        a13ids |= id_ngrams(d["ids"], 13)
    d1_13 = set()
    d1_ids13 = set()
    d1_units = 0
    for w in gdev:
        g = word_ngrams(w["text"], 13)
        d1_13 |= g
        d1_ids13 |= id_ngrams(w["ids"], 13)
        d1_units += bool(g & a13)
    d2_13 = set()
    d2_units = 0
    for it in d2dev:
        g = word_ngrams(it["prompt"], 13)
        d2_13 |= g
        d2_units += bool(g & a13)
    out["L6_D1"] = len(a13 & d1_13)
    out["L6_D2"] = len(a13 & d2_13)
    out["L6_D1_ids"] = len(a13ids & d1_ids13)
    print(f"\nL6: anchor distinct word 13-grams {len(a13)}, token-id 13-grams {len(a13ids)}")
    print(f"  D1 DEV (general_dev.jsonl, {len(gdev)} windows): distinct word 13-grams {len(d1_13)}; shared with anchor {out['L6_D1']}; "
          f"windows with a shared 13-gram {d1_units}")
    print(f"  D1 DEV report only: shared Qwen token-id 13-grams {out['L6_D1_ids']} (window id 13-grams {len(d1_ids13)})")
    print(f"  D2 DEV (d2_dev.jsonl, {len(d2dev)} prompts): distinct word 13-grams {len(d2_13)}; shared with anchor {out['L6_D2']}; "
          f"prompts with a shared 13-gram {d2_units}")
    # the 'text' fields are the decode of the ids fed to the model (protocol L6): checked here
    tok = qwen_tokenizer()
    mism_a = sum(tok.decode(d["ids"]) != d["text"] for d in anchor)
    mism_w = sum(tok.decode(w["ids"]) != w["text"] for w in gdev)
    print(f"  text == decode(ids): anchor mismatches {mism_a}, D1 window mismatches {mism_w}; "
          f"anchor ids <= 128: {all(len(d['ids']) <= 128 for d in anchor)}; window ids <= 256: {all(len(w['ids']) <= 256 for w in gdev)}")
    for n in (8, 6, 4):
        an = set()
        for d in anchor:
            an |= word_ngrams(d["text"], n)
        s1 = sum(bool(word_ngrams(w["text"], n) & an) for w in gdev)
        s2 = sum(bool(word_ngrams(it["prompt"], n) & an) for it in d2dev)
        print(f"  sensitivity (auditor only, not a protocol check): word {n}-grams shared with anchor: D1 windows {s1}, D2 prompts {s2}")

    # L7
    pilot_strings = [(f["stratum"], f["entity"]) for f in pilot] + [(f["stratum"], f["answer"]) for f in pilot]
    pilot_low = {s.lower() for _, s in pilot_strings}
    v1s = [(f["stratum"], f["entity"]) for f in facts] + [(f["stratum"], f["answer"]) for f in facts]
    a_hits = [s for _, s in v1s if s.lower() in pilot_low]
    b_hits = [s for st, s in v1s if any(pst == st and reject_if(st, s, p) for pst, p in pilot_strings)]
    b_any = [s for st, s in v1s if any(reject_if(st, s, p) for _, p in pilot_strings)]
    c_hits = sorted({f["fact_id"] for f in facts} & {f["fact_id"] for f in pilot})
    out["L7_a"], out["L7_b"], out["L7_c"] = len(a_hits), len(b_hits), len(c_hits)
    out["L7"] = len(a_hits) + len(b_hits) + len(c_hits)
    print(f"\nL7: Pilot strings {len(pilot_strings)}; (a) {len(a_hits)} {a_hits}; (b) same stratum {len(b_hits)} {b_hits} "
          f"(report only, any stratum: {len(b_any)}); (c) {len(c_hits)} {c_hits}; value {out['L7']}; limit {LC['L7_pilot_disjoint']['limit']}")

    # L8 (DEV parts)
    v1_strings = [s for _, s in v1s]
    pats = l8_patterns(v1_strings)
    d1_hit, d1_hit2 = [], []
    for w in gdev:
        if whole_word_hits_lower(w["text"], v1_strings) if len(w["text"].lower()) == len(w["text"]) else None:
            d1_hit.append(w["doc_id"])
        if whole_word_hits_regex(w["text"], pats):
            d1_hit2.append(w["doc_id"])
    d2_hit, d2_hit2 = [], []
    for it in d2dev:
        if whole_word_hits_lower(it["prompt"], v1_strings) if len(it["prompt"].lower()) == len(it["prompt"]) else None:
            d2_hit.append(it["item"])
        if whole_word_hits_regex(it["prompt"], pats):
            d2_hit2.append(it["item"])
    len_change = sum(len(w["text"].lower()) != len(w["text"]) for w in gdev) + sum(len(i["prompt"].lower()) != len(i["prompt"]) for i in d2dev)
    out["L8_D1"] = len(set(d1_hit) | set(d1_hit2))
    out["L8_D2"] = len(set(d2_hit) | set(d2_hit2))
    print(f"\nL8: {len(v1_strings)} V1 strings; D1 DEV units hit {out['L8_D1']} (lower variant {d1_hit}, regex variant {d1_hit2}); "
          f"D2 DEV units hit {out['L8_D2']} (lower variant {d2_hit}, regex variant {d2_hit2}); units where lower() changes the length {len_change}")
    # non-vacuity of the L8 matcher: plain substring hits without the boundary rule (report only)
    sub1 = sum(any(s.lower() in w["text"].lower() for s in v1_strings) for w in gdev)
    sub2 = sum(any(s.lower() in i["prompt"].lower() for s in v1_strings) for i in d2dev)
    print(f"  report only: units containing a V1 string as a plain case-insensitive substring (no boundary rule): D1 {sub1}, D2 {sub2}")

    # ---------------------------------------------- comparison with the Executor's report
    rep = load_json(os.path.join(EXEC_GEN, "leakage_report.json"))
    c = rep["checks"]
    rows = [
        ("L1", out["L1"], c["L1"]["value"]),
        ("L2 value", out["L2"], c["L2"]["value"]),
        ("L2 pair in the auditor's max set", True, tuple(c["L2"]["detail"]["pair"]) in [tuple(p) for p in out["L2_pairs"]]),
        ("L3a", out["L3a"], c["L3a"]["value"]),
        ("L3a strings", len(unread_strings), c["L3a"]["detail"]["strings"]),
        ("L3b", out["L3b"], c["L3b"]["value"]),
        ("L3b strings", len(learned_answers), c["L3b"]["detail"]["strings"]),
        ("L4", out["L4"], c["L4"]["value"]),
        ("L4 questions", len(qs), c["L4"]["detail"]["questions"]),
        ("L5", out["L5"], c["L5"]["value"]),
        ("L5 fact_id_overlap", out["L5_fact_id_overlap"], c["L5"]["detail"]["fact_id_overlap"]),
        ("L5 duplicate_strings", out["L5_duplicate_strings"], c["L5"]["detail"]["duplicate_strings"]),
        ("L6 D1", out["L6_D1"], c["L6"]["value"]["D1"]),
        ("L6 D2", out["L6_D2"], c["L6"]["value"]["D2"]),
        ("L6 D1 token-id 13-grams (report only)", out["L6_D1_ids"], c["L6"]["detail"]["D1"]["report_only_token_id_ngrams"]),
        ("L6 D1 units", len(gdev), c["L6"]["detail"]["D1"]["units"]),
        ("L6 D2 units", len(d2dev), c["L6"]["detail"]["D2"]["units"]),
        ("L7", out["L7"], c["L7"]["value"]),
        ("L7 a", out["L7_a"], c["L7"]["detail"]["a"]),
        ("L7 b", out["L7_b"], c["L7"]["detail"]["b"]),
        ("L7 c", out["L7_c"], c["L7"]["detail"]["c"]),
        ("L7 pilot_strings", len(pilot_strings), c["L7"]["detail"]["pilot_strings"]),
        ("L8 D1", out["L8_D1"], c["L8"]["value"]["D1"]),
        ("L8 D2", out["L8_D2"], c["L8"]["value"]["D2"]),
        ("L8 strings", len(v1_strings), c["L8"]["detail"]["strings"]),
    ]
    print(f"\n== comparison with the Executor's leakage_report.json (part {rep['part']}, result {rep['result']}, frozen_commit {rep['frozen_commit']})")
    diff = 0
    for name, mine, theirs in rows:
        same = mine == theirs
        diff += 0 if same else 1
        print(f"  {name:42s} auditor {mine!s:8s} Executor {theirs!s:8s} {'same' if same else 'DIFFERENT'}")
    limits = {"L1": 0, "L3a": 0, "L3b": 0, "L4": 0, "L5": 0, "L6_D1": 0, "L6_D2": 0, "L7": 0, "L8_D1": 0, "L8_D2": 0}
    over = [k for k, v in limits.items() if out[k] > v] + (["L2"] if out["L2"] > LC["L2_template_ngram"]["limit"] else [])
    print(f"  auditor: checks over their limit: {over}")
    print(f"\nRESULT: {'PASS' if diff == 0 and not over else 'FAIL'} (differences {diff}, over limit {len(over)})")
    sys.exit(0 if diff == 0 and not over else 1)


if __name__ == "__main__":
    main()
