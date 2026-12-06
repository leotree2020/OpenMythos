"""data-auditor round 1, item E: D1 / D2 pools after the exclusions (protocol 4.2, DAMAGE_MANIFEST.json), and the
DEV parts of L6 / L8 on the E2 D2 DEV set.

D1: eval_sets.jsonl rows are counted by the row prefix only (v1 section 0 regex); no test-split row is decoded or
JSON-parsed. Only dev-split rows are parsed (to check the V1 DEV windows, item A). D2: only the MMLU validation
parquet; the test parquet is not present and not opened (its row count is read from the frozen v1 manifest).
Run:
  /tmp/claude-0/s/640774189447/scratchpad/venv/bin/python -B metrix/e2/audit/da_r1_e_damage.py
"""
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import da_r1_lib as L  # noqa: E402

FAILS = []


def cmp(label, got, want):
    ok = got == want
    if not ok:
        FAILS.append(label)
    print(f"  {label:<62} {got}  {'== Executor/manifest' if ok else 'MISMATCH; Executor/manifest: ' + str(want)}")


def main():
    d = L.load_cache()
    e2, v1, pilot, anchor = d["e2"], d["v1"], d["pilot"], d["anchor"]
    dam = L.e2_json("DAMAGE_MANIFEST.json")
    fdam = L.frozen_json("DAMAGE_MANIFEST.json")

    # =========================================================== D1
    print("== E1. D1 (eval_sets.jsonl; row prefix only)")
    idx = L.eval_sets_index()
    unmatched = [n for n, dom, sp, _ in idx if dom is None]
    c = Counter((dom, sp) for _, dom, sp, _ in idx if dom is not None)
    print("  lines", len(idx), "; lines whose prefix does not match the v1 section 0 regex:", len(unmatched))
    print("  rows by (domain, split):", dict(sorted(c.items())))
    pos = {}
    for n, dom, sp, _ in idx:
        pos.setdefault((dom, sp), []).append(n)
    want_rows = dam["d1"]["rows_per_domain_authoring"]
    dev_pool = dam["d1"]["dev"]["pool_positions"]
    test_pool = dam["d1"]["test"]["pool_positions"]
    for dom in L.DOMAINS:
        ndev, ntest = len(pos.get((dom, "dev"), [])), len(pos.get((dom, "test"), []))
        test_positions = list(range(ntest))
        pilot_dev = set(range(0, 25))                 # Pilot 2.7: first 25 dev rows
        v1_dev = set(range(0, ndev))                  # v1 7.2: all dev rows
        pilot_test = set(range(0, 25))               # Pilot 2.7: first 25 test rows
        v1b_test = set(range(25, 125))               # v1 7.2 position rule, no exclusion: skip 25, take 100
        used_test = pilot_test | v1b_test
        free_test = [p for p in test_positions if p not in used_test]
        e2_test = set(range(test_pool[0], test_pool[1] + 1))
        e2_dev = set(range(dev_pool[0], dev_pool[1] + 1))
        print(f"  {dom:<9} dev rows {ndev} (Pilot DEV {len(pilot_dev & v1_dev)}, v1/v1b DEV {len(v1_dev)}, free {ndev - len(v1_dev)}); "
              f"test rows {ntest}: Pilot TEST {len(pilot_test)} (0-24), v1b TEST {len(v1b_test)} (25-124 if none excluded), "
              f"free {len(free_test)} ({free_test[0]}-{free_test[-1]}); E2 TEST pool {min(e2_test)}-{max(e2_test)} ({len(e2_test)}), "
              f"E2 DEV pool {min(e2_dev)}-{max(e2_dev)} ({len(e2_dev)}); pools disjoint {not (e2_test & e2_dev)}; "
              f"pools inside free {(e2_test | e2_dev) <= set(free_test)}; pools cover free {(e2_test | e2_dev) == set(free_test)}")
        if (ndev, ntest) != (want_rows["dev"], want_rows["test"]) or len(free_test) != 75 or (e2_test & e2_dev) \
                or not (e2_test | e2_dev) <= set(free_test):
            FAILS.append("D1 " + dom)
    cmp("DEV pool size per domain", dev_pool[1] - dev_pool[0] + 1, dam["d1"]["dev"]["pool_rows_per_domain"])
    cmp("TEST pool size per domain", test_pool[1] - test_pool[0] + 1, dam["d1"]["test"]["pool_rows_per_domain"])
    cmp("DEV / TEST windows per domain (protocol 4.2)", (dam["d1"]["dev"]["per_domain"], dam["d1"]["test"]["per_domain"]), (30, 30))
    print("  slack: DEV pool 35 - 30 = 5 rows; TEST pool 40 - 30 = 10 rows")
    # v1b TEST extension: if v1b excluded x windows in a domain, its used rows reach position 124 + x; in the worst
    # case (no v1b-excluded row at >= 125) x rows of the E2 TEST pool are v1b TEST rows; E2 TEST (with no own
    # exclusion) then has 40 - x rows and is short of 30 when x > 10.
    worst = [x for x in range(0, 41) if 40 - x < 30]
    print(f"  worst-case arithmetic: E2 TEST pool short of 30 (no own exclusion) when v1b excluded x > {worst[0] - 1} windows in a domain;"
          f" v1b TEST reaches the E2 DEV pool (165) when x > 40")
    cmp("v1b exclusions per domain above which E2 TEST can be short (protocol 4.2 text: 15)", worst[0] - 1, 15)
    print("  E2 DEV pool rows (test split) not decoded: L6 / L8 / equal-to-V1-DEV exclusions and general_dev sha256 are "
          "deferred by the protocol to step 1 (option (b)); not recomputable in this round by design")

    # =========================================================== D2
    print("\n== E2. D2 DEV (MMLU all/validation)")
    src = L.d2_rows()
    cmp("validation rows", len(src), dam["d2"]["dev"]["authoring"]["validation_rows"])
    v1dev = d["v1_d2_dev"]
    v1rows = {x["source_row"] for x in v1dev}
    v1prompts = {x["prompt"] for x in v1dev}
    cmp("V1 DEV rows (my regenerated v1b d2_dev, sha f40c146a...)", len(v1rows), dam["d2"]["dev"]["authoring"]["v1_dev_rows"])
    cmp("free rows", len(src) - len(v1rows), dam["d2"]["dev"]["authoring"]["free_rows"])
    order = list(range(len(src)))
    L.rng_rule(L.E2_SEED, "d2:mmlu:validation:order").shuffle(order)
    a13 = L.anchor_13grams(anchor)
    e2_strings = L.strings_of(e2)
    low = [s.lower() for s in e2_strings]
    # sequential exclusions over the whole order, and independent counts over all free rows
    seq = Counter()
    indep = Counter()
    eligible = []
    for p, r in enumerate(order):
        if r in v1rows:
            seq["skip_v1_dev_row"] += 1
            continue
        row = src[r]
        fmt = L.d2_valid_format(row)
        prompt = L.d2_prompt(row) if fmt else None
        hit8 = fmt and L.l8_hit(prompt, low)
        hit6 = fmt and bool(L.word_13grams(prompt) & a13)
        same = fmt and prompt in v1prompts
        indep["not_4_options_or_bad_answer"] += not fmt
        indep["L8_E2_string"] += bool(hit8)
        indep["L6"] += bool(hit6)
        indep["prompt_equal_to_v1_dev_prompt"] += bool(same)
        if not fmt:
            seq["not_4_options_or_bad_answer"] += 1
        elif hit8:
            seq["L8_E2_string"] += 1
        elif hit6:
            seq["L6"] += 1
        elif same:
            seq["prompt_equal_to_v1_dev_prompt"] += 1
        else:
            eligible.append((p, r, row, prompt))
    print("  sequential exclusion counts over the whole order:", dict(seq))
    print("  independent counts over the 731 free rows:", dict(indep))
    exp_ex = dam["d2"]["dev"]["authoring"]["exclusions_among_free_rows"]
    cmp("exclusions among free rows (non-zero categories)", {k: v for k, v in seq.items() if k != "skip_v1_dev_row" and v}, exp_ex)
    cmp("eligible after all exclusions", len(eligible), dam["d2"]["dev"]["authoring"]["eligible_after_all_exclusions"])
    take = eligible[:700]
    items = [{"item": i, "source_row": r, "subject": row["subject"], "prompt": prompt, "answer": "ABCD"[int(row["answer"])]}
             for i, (p, r, row, prompt) in enumerate(take)]
    cmp("E2 d2_dev items", len(items), dam["d2"]["dev"]["items"])
    last_p = take[-1][0]
    print(f"  last order position used: 0-based index {last_p}, i.e. the {last_p + 1}-th position of the shuffled order")
    cmp("last order position used (manifest value read as 1-based)", last_p + 1, dam["d2"]["dev"]["authoring"]["e2_dev_last_order_position_used"])
    cmp("E2 d2_dev.jsonl canonical sha256", L.canonical_sha_jsonl(items), dam["d2"]["dev"]["reference_canonical_sha256"])
    cmp("E2 DATA_MANIFEST files.d2_dev.jsonl reference", L.canonical_sha_jsonl(items),
        L.e2_json("DATA_MANIFEST.json")["files"]["d2_dev.jsonl"]["reference_canonical_sha256"])
    prompts = [x["prompt"] for x in items]
    l6 = len(set().union(*[L.word_13grams(p) for p in prompts]) & a13)
    l8 = sum(L.l8_hit(p, low) for p in prompts)
    l8re = sum(L.l8_hit_regex(p, e2_strings) for p in prompts)
    cmp("L6 D2 DEV (distinct shared word 13-grams with anchor)", l6, dam["d2"]["dev"]["authoring"]["L6"])
    cmp("L8 D2 DEV (units with an E2 string as a whole word)", l8, dam["d2"]["dev"]["authoring"]["L8"])
    print("    (extra: L8 regex variant", l8re, "; L8 with the V1 strings", sum(L.l8_hit(p, [s.lower() for s in L.strings_of(v1)]) for p in prompts),
          "; with the Pilot strings", sum(L.l8_hit(p, [s.lower() for s in L.strings_of(pilot)]) for p in prompts), ")")
    # token-id 13-grams (report only, v1 L6)
    a_ids = set()
    for r in anchor:
        ids = r["ids"]
        a_ids |= {tuple(ids[i:i + 13]) for i in range(len(ids) - 12)}
    p_ids = set()
    for p in prompts:
        ids = L.enc(p)
        p_ids |= {tuple(ids[i:i + 13]) for i in range(len(ids) - 12)}
    print("    (report only: shared Qwen token-id 13-grams between anchor ids and D2 DEV prompt ids:", len(a_ids & p_ids), ")")
    cmp("E2 D2 DEV rows ∩ V1 DEV rows", len({x['source_row'] for x in items} & v1rows), 0)
    cmp("E2 D2 DEV prompts ∩ V1 DEV prompts", len(set(prompts) & v1prompts), 0)
    cmp("E2 D2 DEV distinct source rows", len({x['source_row'] for x in items}), 700)
    print("  subjects in E2 D2 DEV:", len({x['subject'] for x in items}), "; answer letters:", dict(sorted(Counter(x['answer'] for x in items).items())))
    # D2 TEST (no file opened)
    trows = fdam["d2"]["datasets"]["mmlu"]["test_source"]["rows"]
    cmp("D2 TEST rows (frozen v1 manifest footer count)", trows, 14042)
    cmp("D2 TEST free rows upper bound (14042 - 800 v1b TEST)", trows - 800, dam["d2"]["test"]["free_rows_upper_bound"])
    print("  D2 TEST parquet: not opened; v1b TEST rows identified only at step 10 (protocol 4.2)")

    print("\nITEM E RESULT:", "ALL EQUAL" if not FAILS else "MISMATCHES: " + ", ".join(FAILS))


if __name__ == "__main__":
    main()
