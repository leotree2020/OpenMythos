"""data-auditor round 1, items B (batches), C (fact overlap with Pilot / V1), D (DEV leakage L1-L5, L7,
candidate feasibility, split counts). L6 / L8 on D2 DEV are in da_r1_e_damage.py.

Independent implementation; data from my own regeneration (da_r1_a_hashes.py cache, hashes re-checked on load).
CPU only, tokenizer only, no TEST row. Run:
  /tmp/claude-0/s/640774189447/scratchpad/venv/bin/python -B metrix/e2/audit/da_r1_bcd_split_leak.py
"""
import json
import os
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import da_r1_lib as L  # noqa: E402

FAILS = []


def cmp(label, got, want):
    ok = got == want
    if not ok:
        FAILS.append(label)
    print(f"  {label:<66} {got}  {'== Executor/manifest/protocol' if ok else 'MISMATCH; Executor/manifest/protocol: ' + str(want)}")


def main():
    d = L.load_cache()
    e2, v1, pilot, anchor = d["e2"], d["v1"], d["pilot"], d["anchor"]
    tm, _ = L.templates()
    sm = L.e2_json("SPLIT_MANIFEST.json")
    sv = json.load(open(f"{L.REPO}/metrix/e2/audit/e2_selfcheck_values.json", encoding="utf-8"))  # comparison target only
    trainF = L.build_train_F(e2, tm)
    dev = L.build_dev_qa(e2, tm)
    cand = L.build_candidates(e2)
    byid = {f["fact_id"]: f for f in e2}

    # =========================================================== B
    print("== B. batches (protocol 2.3 rule, own implementation)")
    b1, b2 = L.batches(e2)
    B = sm["batches"]
    cmp("batch 1 list == SPLIT_MANIFEST batches.batch1", b1 == B["batch1"], True)
    cmp("batch 2 list == SPLIT_MANIFEST batches.batch2", b2 == B["batch2"], True)
    cmp("batch1 sha256 (canonical JSON of the list)", L.canonical_sha_obj(b1), B["batch1_sha256"])
    cmp("batch2 sha256 (canonical JSON of the list)", L.canonical_sha_obj(b2), B["batch2_sha256"])
    cmp("sizes", (len(b1), len(b2)), (B["authoring_checks"]["batch1_size"], B["authoring_checks"]["batch2_size"]))
    cmp("intersection", len(set(b1) & set(b2)), B["authoring_checks"]["intersection"])
    learned = [f["fact_id"] for f in e2 if f["exposure"] == "learned"]
    cmp("union size", len(set(b1) | set(b2)), B["authoring_checks"]["union"])
    cmp("union == the 240 learned fact_ids", (set(b1) | set(b2)) == set(learned), True)
    comp = {}
    for name, b in (("batch1", b1), ("batch2", b2)):
        c = Counter(f"{byid[x]['stratum']}/{byid[x]['relation']}" for x in b)
        comp[name] = dict(sorted(c.items()))
        cmp(f"{name} composition (stratum/relation)", comp[name], B["composition"][name])
    cmp("same composition", comp["batch1"] == comp["batch2"], True)
    # each cell: 30 learned contiguous in facts.jsonl order and alternate halves
    contiguous = True
    for rel in L.RELATIONS:
        for st in L.STRATA:
            idx = [i for i, f in enumerate(e2) if f["relation"] == rel and f["stratum"] == st and f["exposure"] == "learned"]
            contiguous &= idx == list(range(idx[0], idx[0] + 30))
    cmp("each cell's 30 learned facts contiguous in facts.jsonl", contiguous, True)
    # training rows per batch
    rows1 = [r for r in trainF if r["fact_id"] in set(b1)]
    rows2 = [r for r in trainF if r["fact_id"] in set(b2)]
    cmp("train_F rows of batch 1 / batch 2", (len(rows1), len(rows2)), (120, 120))
    cmp("batch row order == batch list order", ([r["fact_id"] for r in rows1], [r["fact_id"] for r in rows2]) == (b1, b2), True)
    # cross-batch distractors
    ans_b1 = {byid[x]["answer"] for x in b1}
    ans_b2 = {byid[x]["answer"] for x in b2}
    cross = {}
    for name, b, other in (("batch1", b1, ans_b2), ("batch2", b2, ans_b1)):
        c = Counter()
        for x in b:
            ds = [a for a in cand[x] if a != byid[x]["answer"]]
            assert len(ds) == 3
            c[str(sum(a in other for a in ds))] += 1
        cross[name] = {k: c.get(k, 0) for k in ("0", "1", "2", "3")}
    cmp("cross-batch distractors, batch1 facts per count", cross["batch1"], B["cross_batch_distractors_facts_per_count"]["batch1"])
    cmp("cross-batch distractors, batch2 facts per count", cross["batch2"], B["cross_batch_distractors_facts_per_count"]["batch2"])
    # same rule on the V1 data == SB1 batches (rule identity with SB1; SB1 file read as comparison only)
    sb1 = json.load(open(f"{L.REPO}/metrix/sandbox/sb1/batches/sb1_batches.json", encoding="utf-8"))
    vb1, vb2 = L.batches(v1)
    print("  rule applied to the V1 facts vs SB1 batches (Task Order: 'SB1 rule'):")
    cmp("   V1 batch1 sha256 == SB1 batch1 sha256", L.canonical_sha_obj(vb1), sb1["batch1"]["sha256"])
    cmp("   V1 batch2 sha256 == SB1 batch2 sha256", L.canonical_sha_obj(vb2), sb1["batch2"]["sha256"])

    # =========================================================== C
    print("\n== C. fact-level overlap of E2 with Pilot and V1 (protocol 2.2 / L7 = v1 2.7 (a)(b)(c))")
    e2s = [(f["entity"], f["stratum"], "entity") for f in e2] + [(f["answer"], f["stratum"], "answer") for f in e2]
    over = {}
    for refname, ref in (("Pilot", pilot), ("V1 (v1 and v1b)", v1)):
        refs = [(f["entity"], f["stratum"]) for f in ref] + [(f["answer"], f["stratum"]) for f in ref]
        ref_lower = {s.lower() for s, _ in refs}
        ref_exact = {s for s, _ in refs}
        a = sum(s.lower() in ref_lower for s, _, _ in e2s)
        b = 0
        b_any = 0
        b_lev_full = 0
        for s, st, _ in e2s:
            same = [r for r, rst in refs if rst == st]
            if L.reject_if(st, s, same):
                b += 1
            if L.reject_if(st, s, [r for r, _ in refs]):
                b_any += 1
            if st == "natural" and any(L.levenshtein(s.lower(), r.lower()) <= 1 for r in same):
                b_lev_full += 1
        c = len({f["fact_id"] for f in e2} & {f["fact_id"] for f in ref})
        trip = len({(f["entity"], f["relation"], f["answer"]) for f in e2} & {(f["entity"], f["relation"], f["answer"]) for f in ref})
        trip_ci = len({(f["entity"].lower(), f["relation"], f["answer"].lower()) for f in e2}
                      & {(f["entity"].lower(), f["relation"], f["answer"].lower()) for f in ref})
        pair_ci = len({(f["entity"].lower(), f["answer"].lower()) for f in e2} & {(f["entity"].lower(), f["answer"].lower()) for f in ref})
        cs = sum(s in ref_exact for s, _, _ in e2s)
        ent_ci = sum(f["entity"].lower() in ref_lower for f in e2)
        ans_ci = sum(f["answer"].lower() in ref_lower for f in e2)
        ent_ent = len({f["entity"].lower() for f in e2} & {f["entity"].lower() for f in ref})
        ans_ans = len({f["answer"].lower() for f in e2} & {f["answer"].lower() for f in ref})
        over[refname] = dict(a=a, b=b, c=c, trip=trip, cs=cs, ent_ci=ent_ci, ans_ci=ans_ci)
        print(f"  vs {refname} ({len(ref)} facts):")
        exp = sm["fact_overlap_authoring"][refname]
        cmp("   (a) E2 strings equal (lowercase) to a ref string", a, exp["a_lowercase_equal_strings"])
        cmp("   (b) E2 strings triggering reject_if vs a same-stratum ref string", b, exp["b_reject_if_same_stratum"])
        print(f"       (extra: vs ref strings of any stratum {b_any}; natural with full Levenshtein <= 1: {b_lev_full})")
        cmp("   (c) fact_id intersection", c, exp["c_fact_id_intersection"])
        cmp("   identical (entity, relation, answer) triples", trip, exp["identical_entity_relation_answer_triples"])
        print(f"       (extra: triples equal case-insensitively {trip_ci}; (entity, answer) pairs equal case-insensitively {pair_ci})")
        cmp("   case-sensitive equal strings", cs, exp["case_sensitive_equal_strings"])
        cmp("   E2 entities equal (lowercase) to a ref string", ent_ci, exp["e2_entities_equal_ref_string_lowercase"])
        cmp("   E2 answers equal (lowercase) to a ref string", ans_ci, exp["e2_answers_equal_ref_string_lowercase"])
        print(f"       (extra: entity-entity lowercase overlap {ent_ent}; answer-answer lowercase overlap {ans_ans})")
        cmp("   L7-style total a+b+c", a + b + c, exp["L7_style_total_a_b_c"])
    l7 = sum(v["a"] + v["b"] + v["c"] for v in over.values())
    L7m = sm["leakage_checks"]["L7_prior_disjoint"]["authoring"]
    cmp("L7 = sum of the six (vs SPLIT_MANIFEST leakage_checks.L7 total)", l7, L7m["total"])
    cmp("L7 vs_V1 (a,b,c)", (over["V1 (v1 and v1b)"]["a"], over["V1 (v1 and v1b)"]["b"], over["V1 (v1 and v1b)"]["c"]),
        tuple(L7m["vs_V1"].values()))
    cmp("L7 vs_Pilot (a,b,c)", (over["Pilot"]["a"], over["Pilot"]["b"], over["Pilot"]["c"]), tuple(L7m["vs_Pilot"].values()))
    # fact_id prefix
    cmp("E2 fact_ids all start with 'E2-'", all(f["fact_id"].startswith("E2-") for f in e2), True)

    # =========================================================== D
    print("\n== D. DEV leakage L1-L5 (L6, L8 for D2 DEV in item E), candidate feasibility, splits")
    sets = defaultdict(list)
    for t in tm:
        sets[t["set"]].append(t)
    print("  template sets:", {k: len(v) for k, v in sets.items()})
    # L1
    hs = {k: {t["normalized_sha256"] for t in v} for k, v in sets.items()}
    keys = sorted(hs)
    l1 = sum(len(hs[x] & hs[y]) for i, x in enumerate(keys) for y in keys[i + 1:])
    LC = sm["leakage_checks"]
    cmp("L1 duplicate normalized_sha256 across sets", l1, LC["L1_template_hash"]["authoring_dev"])
    # L2
    def g4(n):
        w = n.split()
        return {tuple(w[i:i + 4]) for i in range(len(w) - 3)}
    best, bestpair = 0.0, None
    for i, x in enumerate(keys):
        for y in keys[i + 1:]:
            for t in sets[x]:
                for u in sets[y]:
                    A, Bq = g4(t["normalized"]), g4(u["normalized"])
                    j = len(A & Bq) / len(A | Bq) if (A | Bq) else 0.0
                    if j > best:
                        best, bestpair = j, (t["template_id"], u["template_id"])
    cmp("L2 max Jaccard of word 4-grams across sets", best, LC["L2_template_ngram"]["authoring_dev"])
    print("     max pair:", bestpair)
    # L3a
    corpora = {"train_F": [r["text"] for r in trainF], "anchor_text": [r["text"] for r in anchor]}
    unread_strings = [s for f in e2 if f["exposure"] == "unread" for s in (f["entity"], f["answer"])]
    l3a = {k: sum(t.lower().count(s.lower()) for s in unread_strings for t in v) for k, v in corpora.items()}
    cmp("L3a unread strings (160) occurrences in train_F + anchor_text", (len(unread_strings), sum(l3a.values())),
        (160, LC["L3a_unread_fact"]["authoring_dev"]))
    print("     per corpus:", l3a)
    learned_answers = [f["answer"] for f in e2 if f["exposure"] == "learned"]
    l3b = sum(t.lower().count(a.lower()) for a in learned_answers for t in corpora["anchor_text"])
    cmp("L3b learned answers (240) occurrences in anchor_text", (len(learned_answers), l3b), (240, LC["L3b_learned_answer_in_anchor"]["authoring_dev"]))
    # extra: all 640 E2 strings in anchor (anchor rule at generation)
    print("     (extra: all 640 E2 strings in anchor_text, case-insensitive substring:",
          sum(t.lower().count(s.lower()) for s in L.strings_of(e2) for t in corpora["anchor_text"]), ")")
    # L4
    l4 = sum(any(q["question"] in t for v in corpora.values() for t in v) for q in dev)
    cmp("L4 DEV questions (640) found verbatim in train_F / anchor_text", (len(dev), l4), (640, LC["L4_question_text"]["authoring_dev"]))
    l4ci = sum(any(q["question"].lower() in t.lower() for v in corpora.values() for t in v) for q in dev)
    print("     (extra: case-insensitive:", l4ci, ")")
    # L5
    lid = {f["fact_id"] for f in e2 if f["exposure"] == "learned"}
    uid = {f["fact_id"] for f in e2 if f["exposure"] == "unread"}
    strs = L.strings_of(e2)
    l5 = len(lid & uid) + (len(strs) - len(set(strs)))
    cmp("L5 learned/unread fact_id intersection + duplicate strings", l5, LC["L5_identity"]["authoring_dev"])
    print("     (extra: duplicates after lowercasing:", len(strs) - len({s.lower() for s in strs}),
          "; fact_ids distinct:", len({f['fact_id'] for f in e2}), ")")
    print("  Executor selfcheck section 5 values:", {k: sv.get("leakage_dev", {}).get(k) for k in ("L1", "L2", "L3a", "L3b", "L4", "L5")}
          if "leakage_dev" in sv else "(no leakage_dev key; compared with SPLIT_MANIFEST authoring_dev above)")

    # candidate feasibility (four constraints)
    print("\n  candidate feasibility: cells = (relation, stratum, exposure, K_st of the answer)")
    kst = {f["fact_id"]: len(L.enc(" " + f["answer"])) for f in e2}
    kqa = {f["fact_id"]: len(L.enc(f["answer"])) for f in e2}
    cells = defaultdict(list)
    for f in e2:
        cells[(f["relation"], f["stratum"], f["exposure"], kst[f["fact_id"]])].append(f["fact_id"])
    for k in sorted(cells):
        print(f"    {k}: answers {len(cells[k])}, candidates per fact (pool) {len(cells[k]) - 1}")
    pools = [len(cells[(f['relation'], f['stratum'], f['exposure'], kst[f['fact_id']])]) - 1 for f in e2]
    lt4 = [k for k, v in cells.items() if len(v) < 4]
    print(f"    number of cells {len(cells)}; min answers per cell {min(len(v) for v in cells.values())}; "
          f"min pool per fact {min(pools)}; cells with fewer than 4 answers: {lt4}")
    kq_cells = Counter((f["relation"], f["stratum"], kst[f["fact_id"]], kqa[f["fact_id"]]) for f in e2)
    print("    (K_st, K_qa) per (relation, stratum):", sorted({(r, s, a, b) for (r, s, a, b) in kq_cells}))
    # actual candidate lists satisfy the constraints
    viol = 0
    for f in e2:
        c = cand[f["fact_id"]]
        if len(c) != 4 or len(set(c)) != 4 or f["answer"] not in c:
            viol += 1
            continue
        for a in c:
            g = next(x for x in e2 if x["answer"] == a)
            if (g["relation"], g["stratum"], g["exposure"], kst[g["fact_id"]]) != (f["relation"], f["stratum"], f["exposure"], kst[f["fact_id"]]):
                viol += 1
    print("    candidate lists violating the four constraints / distinctness:", viol)
    # exposure matching on train_F
    texts = [r["text"] for r in trainF]
    ev_ci, ev_word = 0, 0
    import re
    for f in e2:
        need = 1 if f["exposure"] == "learned" else 0
        for a in cand[f["fact_id"]]:
            n_ci = sum(t.lower().count(a.lower()) for t in texts)
            n_w = sum(len(re.findall(r"(?<![A-Za-z0-9])" + re.escape(a) + r"(?![A-Za-z0-9])", t)) for t in texts)
            ev_ci += n_ci != need
            ev_word += n_w != need
    print("    exposure-matching violations on train_F (case-insensitive substring count / whole-word count):", ev_ci, "/", ev_word,
          "(Executor selfcheck: 0)")
    if viol or ev_ci or ev_word or lt4:
        FAILS.append("candidates")

    # splits
    print("\n  splits / counts")
    cnt = Counter((f["relation"], f["stratum"], f["exposure"]) for f in e2)
    cmp("per (relation, stratum): learned 30 and unread 10", all(cnt[(r, s, "learned")] == 30 and cnt[(r, s, "unread")] == 10
                                                                 for r in L.RELATIONS for s in L.STRATA), True)
    cmp("learned / unread", (len(lid), len(uid)), (240, 80))
    cmp("learned ∩ unread", len(lid & uid), 0)
    tf_ids = Counter(r["fact_id"] for r in trainF)
    cmp("train_F: one row per learned fact, none for unread", (set(tf_ids) == lid, max(tf_ids.values()), len(set(tf_ids) & uid)), (True, 1, 0))
    dv = Counter(q["fact_id"] for q in dev)
    cmp("dev_qa: two questions per fact (320 facts)", (len(dv), set(dv.values())), (320, {2}))
    tmpl_set = {t["template_id"]: t["set"] for t in tm}
    cmp("train_F templates all TRAIN / dev_qa templates all DEV", ({tmpl_set[r['template_id']] for r in trainF}, {tmpl_set[q['template_id']] for q in dev}),
        ({"TRAIN"}, {"DEV"}))
    cmp("batch1 ∩ unread, batch2 ∩ unread", (len(set(b1) & uid), len(set(b2) & uid)), (0, 0))
    cmp("E2 fact_ids ∩ (Pilot ∪ V1) fact_ids", len({f['fact_id'] for f in e2} & ({f['fact_id'] for f in pilot} | {f['fact_id'] for f in v1})), 0)
    print("  TEST split: not generated in this round (test_qa.jsonl only at protocol 12 step 10)")

    print("\nITEMS B/C/D RESULT:", "ALL EQUAL" if not FAILS else "MISMATCHES: " + ", ".join(FAILS))


if __name__ == "__main__":
    main()
