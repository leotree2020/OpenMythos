# Item 4 (data-auditor, E1-V1 IMPLEMENTATION stage A, round 1): candidate feasibility under the
# four constraints (same relation, same stratum, same exposure class, same answer token count),
# the candidate file itself, exposure matching, and the split (fact_id disjointness and counts:
# 320 = 240 + 80, 30 + 10 per cell, 640 DEV questions, D1 DEV 100 per domain, D2 DEV 800).
# Run on the Executor's generated files (byte-identical to the auditor's regeneration).
import collections
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ia_lib import V1, GEN, EXEC_GEN, EVAL_SETS, ROW_PREFIX, read_jsonl, load_json, qwen_tokenizer  # noqa: E402

D = EXEC_GEN
DM = load_json(os.path.join(V1, "DATA_MANIFEST.json"))
GM = load_json(os.path.join(V1, "DAMAGE_MANIFEST.json"))


def main():
    problems = []
    tok = qwen_tokenizer()
    facts = read_jsonl(os.path.join(D, "facts.jsonl"))
    cand = load_json(os.path.join(D, "candidates.json"))
    train_F = read_jsonl(os.path.join(D, "train_F.jsonl"))
    train_S = read_jsonl(os.path.join(D, "train_S.jsonl"))
    train_Y = read_jsonl(os.path.join(D, "train_Y.jsonl"))
    dev_qa = read_jsonl(os.path.join(D, "dev_qa.jsonl"))
    anchor = read_jsonl(os.path.join(D, "anchor_text.jsonl"))
    gdev = read_jsonl(os.path.join(D, "general_dev.jsonl"))
    d2 = read_jsonl(os.path.join(D, "d2_dev.jsonl"))
    pilot = read_jsonl(os.path.join(GEN, "pilot_facts.jsonl"))
    byid = {f["fact_id"]: f for f in facts}

    def K(s):
        return (len(tok.encode(" " + s, add_special_tokens=False)), len(tok.encode(s, add_special_tokens=False)))

    # ------------------------------------------------ 4a candidate feasibility (four constraints)
    print("== 4a candidate feasibility: per (relation, stratum, exposure) cell, answers satisfying all four constraints")
    groups = collections.defaultdict(list)
    for f in facts:
        groups[(f["relation"], f["stratum"], f["exposure"])].append(f)
    per_fact_pool = {}
    rows = []
    for key in sorted(groups, key=lambda k: (DM["facts"]["relations"].index(k[0]), k[1], k[2])):
        g = groups[key]
        ks = collections.Counter(K(f["answer"])[0] for f in g)
        kpair = collections.Counter(K(f["answer"]) for f in g)
        sizes = []
        for f in g:
            kf = K(f["answer"])[0]
            pool = [h["answer"] for h in g if h["fact_id"] != f["fact_id"] and K(h["answer"])[0] == kf]
            per_fact_pool[f["fact_id"]] = pool
            sizes.append(len(pool))
        rows.append((key, len(g), dict(ks), dict(kpair), min(sizes)))
        print(f"  {key[0]:8s} {key[1]:7s} {key[2]:7s} facts {len(g):2d}  K_st counts {dict(ks)}  (K_st, K_qa) counts {dict(kpair)}  "
              f"candidates incl. own answer {min(sizes) + 1}  distractor pool min {min(sizes)}")
    mn = min(r[4] for r in rows)
    lt4 = [r[0] for r in rows if r[4] + 1 < 4]
    pool_lt4 = [r[0] for r in rows if r[4] < 4]
    print(f"  minimum candidates per cell (incl. own answer) {mn + 1}; minimum distractor pool {mn}; "
          f"cells with fewer than 4 candidates: {lt4}; cells whose distractor pool has fewer than 4 answers: {pool_lt4}")
    if lt4 or pool_lt4:
        problems.append("candidate feasibility")
    exp_pool = load_json(os.path.join(V1, "SPLIT_MANIFEST.json"))["candidates"]["pool_sizes"]
    print(f"  SPLIT_MANIFEST candidates.pool_sizes {exp_pool}")

    # ------------------------------------------------ 4b the candidate file
    print("\n== 4b candidates.json")
    keys_ok = set(cand) == set(byid) and len(cand) == 320
    bad = collections.Counter()
    pos = collections.Counter()
    for fid, c in cand.items():
        f = byid[fid]
        if len(c) != 4 or len(set(c)) != 4:
            bad["not 4 distinct"] += 1
        if c.count(f["answer"]) != 1:
            bad["true answer not exactly once"] += 1
        else:
            pos[c.index(f["answer"])] += 1
        if any(x not in per_fact_pool[fid] for x in c if x != f["answer"]):
            bad["distractor outside the four-constraint pool"] += 1
        if len({K(x) for x in c}) != 1:
            bad["unequal (K_st, K_qa) among the 4"] += 1
    print(f"  keys == the 320 fact_ids: {keys_ok}; violations {dict(bad)}; position of the true answer {dict(sorted(pos.items()))}")
    if not keys_ok or bad:
        problems.append("candidates.json")

    # exposure matching (SPLIT_MANIFEST candidates.exposure_matching)
    def occ(s, texts):
        return sum(t.lower().count(s.lower()) for t in texts)

    def occ_word(s, texts):
        p = re.compile(r"(?<![A-Za-z0-9])" + re.escape(s) + r"(?![A-Za-z0-9])", re.IGNORECASE)
        return sum(len(p.findall(t)) for t in texts)

    corp = {"F (train_F; arms F, L, A, Z0, P+)": [r["text"] for r in train_F], "S (train_S)": [r["text"] for r in train_S],
            "Y (train_Y)": [r["text"] for r in train_Y], "anchor_text (arm A)": [r["text"] for r in anchor]}
    viol = collections.Counter()
    for fid, c in cand.items():
        want = 1 if byid[fid]["exposure"] == "learned" else 0
        for name, texts in corp.items():
            w = 0 if name.startswith("anchor") else want
            for x in set(c):
                if occ(x, texts) != w:
                    viol[f"{name} substring"] += 1
                if occ_word(x, texts) != w:
                    viol[f"{name} whole-word"] += 1
    print(f"  exposure matching: every candidate of a learned fact once in each of F, S, Y and 0 times in anchor_text; "
          f"every candidate of an unread fact 0 times: violations {dict(viol)}")
    if viol:
        problems.append("exposure matching")

    # ------------------------------------------------ 4c split
    print("\n== 4c split")
    ids = [f["fact_id"] for f in facts]
    lid = [f["fact_id"] for f in facts if f["exposure"] == "learned"]
    uid = [f["fact_id"] for f in facts if f["exposure"] == "unread"]
    rx = re.compile(r"^E1V1-(L|U)-(capital|currency|founder|river)-(nat|rnd)-(\d\d)$")
    fmt_bad = 0
    for f in facts:
        m = rx.match(f["fact_id"])
        if not m or (m.group(1) == "L") != (f["exposure"] == "learned") or m.group(2) != f["relation"] \
                or m.group(3) != ("nat" if f["stratum"] == "natural" else "rnd"):
            fmt_bad += 1
    cells = collections.Counter((f["relation"], f["stratum"], f["exposure"]) for f in facts)
    idx_ok = all(sorted(int(f["fact_id"][-2:]) for f in g) == list(range(1, len(g) + 1)) for g in groups.values())
    print(f"  facts {len(ids)} unique {len(set(ids))}; learned {len(lid)} unread {len(uid)}; learned & unread {len(set(lid) & set(uid))}; "
          f"fact_id format / field mismatches {fmt_bad}; indices 01..n per cell and class: {idx_ok}")
    per_cell = sorted({(r, s): (cells[(r, s, 'learned')], cells[(r, s, 'unread')]) for (r, s, _e) in cells}.items())
    print(f"  per cell (learned, unread): {per_cell}")
    ok_counts = (len(ids) == 320 == len(set(ids)) and len(lid) == 240 and len(uid) == 80 and not (set(lid) & set(uid))
                 and fmt_bad == 0 and idx_ok and all(v == (30, 10) for _, v in per_cell) and len(per_cell) == 8)
    if not ok_counts:
        problems.append("fact counts")

    tf_ids = [r["fact_id"] for r in train_F]
    ts_ids = [r["fact_id"] for r in train_S]
    ts_ans = [r["answer_fact_id"] for r in train_S]
    ty = collections.Counter((r["fact_id"], r["kind"]) for r in train_Y)
    s_cell_ok = all(byid[r["fact_id"]]["relation"] == byid[r["answer_fact_id"]]["relation"]
                    and byid[r["fact_id"]]["stratum"] == byid[r["answer_fact_id"]]["stratum"] for r in train_S)
    s_fixed = sum(r["fact_id"] == r["answer_fact_id"] for r in train_S)
    print(f"  train_F rows {len(train_F)}: fact_ids == learned set {sorted(tf_ids) == sorted(lid)}, each once {len(set(tf_ids)) == len(tf_ids)}")
    print(f"  train_S rows {len(train_S)}: fact_ids == learned set {sorted(ts_ids) == sorted(lid)}; answer_fact_ids == learned set "
          f"{sorted(ts_ans) == sorted(lid)}; within the cell {s_cell_ok}; fixed points {s_fixed}")
    print(f"  train_Y rows {len(train_Y)}: every learned fact once as Y_ENTITY and once as Y_ANSWER "
          f"{set(ty) == {(i, k) for i in lid for k in ('Y_ENTITY', 'Y_ANSWER')} and all(v == 1 for v in ty.values())}")
    unread_in_train = set(uid) & (set(tf_ids) | set(ts_ids) | set(ts_ans) | {i for i, _ in ty})
    print(f"  unread fact_ids in any training file: {len(unread_in_train)}")
    tr_ok = (sorted(tf_ids) == sorted(lid) and len(set(tf_ids)) == 240 and sorted(ts_ids) == sorted(lid)
             and sorted(ts_ans) == sorted(lid) and s_cell_ok and s_fixed == 0 and len(train_Y) == 480 and not unread_in_train)
    if not tr_ok:
        problems.append("training files")

    dq = collections.Counter(q["fact_id"] for q in dev_qa)
    dq_t = collections.Counter((q["fact_id"], q["template_id"]) for q in dev_qa)
    tmpl_ok = all(dq_t[(f["fact_id"], f"{f['relation']}.DEV.{j}")] == 1 for f in facts for j in (1, 2))
    n_l = sum(1 for q in dev_qa if byid[q["fact_id"]]["exposure"] == "learned")
    print(f"  dev_qa rows {len(dev_qa)}: facts {len(dq)}, each exactly 2 {set(dq.values()) == {2}}, templates DEV.1 + DEV.2 {tmpl_ok}; "
          f"learned questions {n_l}, unread {len(dev_qa) - n_l}; no TEST template used "
          f"{not any('.TEST.' in q['template_id'] for q in dev_qa)}")
    if not (len(dev_qa) == 640 and set(dq) == set(ids) and set(dq.values()) == {2} and tmpl_ok):
        problems.append("dev_qa")

    # D1 DEV: domains, counts, doc_ids among the dev rows (dev rows parsed; test rows: prefix only)
    dev_docids = {}
    with open(EVAL_SETS, "rb") as fh:
        for line in fh:
            m = ROW_PREFIX.match(line)
            if m.group(2) == b"dev":
                o = json.loads(line)
                dev_docids[o["doc_id"]] = o["domain"]
    dom = collections.Counter(w["domain"] for w in gdev)
    in_dev = all(dev_docids.get(w["doc_id"]) == w["domain"] for w in gdev)
    uniq = len({w["doc_id"] for w in gdev}) == len(gdev)
    order = [w["domain"] for w in gdev]
    blocks = [k for i, k in enumerate(order) if i == 0 or order[i - 1] != k]
    print(f"  general_dev rows {len(gdev)}: per domain {dict(dom)}; doc_ids unique {uniq}; every doc_id is a split == 'dev' row of its domain "
          f"{in_dev}; domain blocks in order {blocks}")
    if not (len(gdev) == 400 and all(dom[d] == 100 for d in GM['d1']['domains']) and in_dev and uniq):
        problems.append("general_dev")

    items = [x["item"] for x in d2]
    srcs = [x["source_row"] for x in d2]
    letters = collections.Counter(x["answer"] for x in d2)
    print(f"  d2_dev rows {len(d2)}: items 0..{len(d2) - 1} in order {items == list(range(len(d2)))}; source_row unique "
          f"{len(set(srcs)) == len(srcs)}, range {min(srcs)}..{max(srcs)} (validation rows {GM['d2']['datasets']['mmlu']['dev_source']['rows']}); "
          f"answer letters {dict(sorted(letters.items()))}; subjects {len({x['subject'] for x in d2})}")
    if not (len(d2) == 800 and items == list(range(800)) and len(set(srcs)) == 800 and max(srcs) < 1531 and set(letters) <= set("ABCD")):
        problems.append("d2_dev")

    pil = {f["fact_id"] for f in pilot}
    print(f"  V1 fact_ids & Pilot fact_ids (160, regenerated): {len(set(ids) & pil)}")
    test_files = [n for n in ("test_qa.jsonl", "general_test.jsonl", "d2_test.jsonl") if os.path.exists(os.path.join(D, n)) or os.path.exists(os.path.join(GEN, n))]
    print(f"  TEST files present (Executor directory or auditor directory): {test_files} (none may exist before section 10 step 10)")
    if test_files or (set(ids) & pil):
        problems.append("TEST / Pilot")
    print(f"\nRESULT: {'PASS' if not problems else 'FAIL'}; problems {problems}")
    sys.exit(0 if not problems else 1)


if __name__ == "__main__":
    main()
