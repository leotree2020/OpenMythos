# Item 2 (data-auditor, E1-V1 IMPLEMENTATION stage A, round 1): independent regeneration of the
# nine non-TEST files of protocol section 2.8 and of the 160 Pilot facts (section 2.2 change 3),
# from the protocol text and the four JSON files only (the Executor's code is not imported,
# called or copied). Output: audit/tmp_impl_a/gen/ (not committed). Hashes are compared with
# DATA_MANIFEST.json / SPLIT_MANIFEST.json / DAMAGE_MANIFEST.json / PROTOCOL_FROZEN; then the
# files are compared byte by byte with the Executor's generation directory.
# TEST: no TEST file is built; eval_sets.jsonl test rows are only counted by the row-prefix regex
# (never decoded / parsed); the MMLU test parquet is not opened here at all.
import collections
import filecmp
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ia_lib import (REPO, V1, INPUTS, GEN, EXEC_GEN, EVAL_SETS, ROW_PREFIX, canon, sha_bytes,  # noqa: E402
                    sha_file, canon_obj_sha, jsonl_bytes, jsonl_canon_sha, file_canon_sha, rng_rule,
                    load_json, qwen_tokenizer, parcae_tokenizer, word_ngrams, id_ngrams,
                    whole_word_hits_lower, whole_word_hits_regex, l8_patterns)

import pyarrow.parquet as pq  # noqa: E402

DM = load_json(os.path.join(V1, "DATA_MANIFEST.json"))
SM = load_json(os.path.join(V1, "SPLIT_MANIFEST.json"))
GM = load_json(os.path.join(V1, "DAMAGE_MANIFEST.json"))
NG = DM["name_generation"]
RELATIONS = DM["facts"]["relations"]
STRATA = DM["facts"]["strata"]
TEMPLATES = {t["template_id"]: t for t in SM["templates"]}
FREEZE_COMMIT = "9a19e70e1bc16130368caa00bd1bf6fbc126bc8c"
PILOT_FREEZE = "87a244db28a901f9e89282b50df76778ab5c2887"

TOK = None


def enc(s):
    return TOK.encode(s, add_special_tokens=False)


# ---------------------------------------------------------------- anchor text (Pilot 2.7)
def build_anchor():
    path = os.path.join(INPUTS, "anchor", "data", "sample-100BT", "train", "shard_00000.parquet")
    pf = pq.ParquetFile(path)
    sel = []
    row = 0
    for batch in pf.iter_batches(columns=["text"], batch_size=1024):
        for text in batch.column(0).to_pylist():
            if len(text) >= 600 and len(sel) < 512:
                sel.append((row, text))
            row += 1
        if len(sel) >= 512:
            break
    rows = []
    for doc, (src, text) in enumerate(sel):
        ids = enc(text)[:128]
        rows.append({"doc": doc, "source_row": src, "ids": ids, "text": TOK.decode(ids)})
    return rows


# ---------------------------------------------------------------- names (Pilot 2.2)
def lev_le1(a, b):
    if a == b:
        return True
    la, lb = len(a), len(b)
    if abs(la - lb) > 1:
        return False
    if la == lb:
        return sum(x != y for x, y in zip(a, b)) <= 1
    if la > lb:
        a, b, la, lb = b, a, lb, la
    i = 0
    while i < la and a[i] == b[i]:
        i += 1
    return a[i:] == b[i + 1:]


def block(s):
    return s.split("-", 1)[0] if "-" in s else s


def rejects(stratum, s, a):
    if stratum == "natural":
        sl, al = s.lower(), a.lower()
        return sl == al or s[:4] == a[:4] or lev_le1(sl, al)
    return s == a or block(s) == block(a) or (len(s) == len(a) and sum(x != y for x, y in zip(s, a)) <= 1)


def draw(stratum, r):
    if stratum == "natural":
        nat = NG["natural"]
        n = 2 if r.random() < 0.5 else 3
        s = "".join(r.choice(nat["onsets"]) + r.choice(nat["nuclei"]) + r.choice(nat["codas"]) for _ in range(n))
        return s[0].upper() + s[1:]
    rnd = NG["random"]
    u = r.random()
    L = 3 if u < 0.25 else 4 if u < 0.75 else 5
    return "".join(r.choice(rnd["letters"]) for _ in range(L)) + "-" + "".join(r.choice(rnd["digits"]) for _ in range(2))


def form_ok(stratum, s):
    lo, hi = NG[stratum]["length_chars"]
    if not (lo <= len(s) <= hi):
        return False
    if stratum == "natural" and len(enc(" " + s)) <= 1:
        return False
    return True


def gen_facts(seed, per_role, n_learned, prefix, anchor_low, preseed):
    accepted = list(preseed)
    facts = []
    stats = []
    maxd = NG["max_draws_per_stream"]

    def ok_new(stratum, s):
        if any(rejects(stratum, s, a) for a in accepted):
            return False
        return s.lower() not in anchor_low

    for rel in RELATIONS:
        for st in STRATA:
            # entities
            r = rng_rule(seed, f"names:{rel}:{st}:entity")
            ents, nd = [], 0
            while len(ents) < per_role:
                nd += 1
                assert nd <= maxd, "IMPLEMENTATION_FAIL (entity stream exhausted)"
                s = draw(st, r)
                if form_ok(st, s) and ok_new(st, s):
                    ents.append(s)
                    accepted.append(s)
            ent_draws = nd
            # answers: survey
            r = rng_rule(seed, f"names:{rel}:{st}:answer")
            cnt = collections.Counter()
            seen = 0
            while seen < 400:
                s = draw(st, r)
                if form_ok(st, s):
                    seen += 1
                    cnt[(len(enc(" " + s)), len(enc(s)))] += 1
            best = max(cnt.values())
            target = min(k for k, v in cnt.items() if v == best)
            # answers: accept (restart the stream)
            r = rng_rule(seed, f"names:{rel}:{st}:answer")
            ans, nd = [], 0
            while len(ans) < per_role:
                nd += 1
                assert nd <= maxd, "IMPLEMENTATION_FAIL (answer stream exhausted)"
                s = draw(st, r)
                if form_ok(st, s) and (len(enc(" " + s)), len(enc(s))) == target and ok_new(st, s):
                    ans.append(s)
                    accepted.append(s)
            stats.append({"cell": f"{rel}/{st}", "entity_draws": ent_draws, "target_pair": list(target), "answer_draws": nd})
            short = "nat" if st == "natural" else "rnd"
            for k in range(per_role):
                learned = k < n_learned
                idx = k + 1 if learned else k - n_learned + 1
                facts.append({
                    "fact_id": f"{prefix}-{'L' if learned else 'U'}-{rel}-{short}-{idx:02d}",
                    "exposure": "learned" if learned else "unread",
                    "relation": rel, "stratum": st, "entity": ents[k], "answer": ans[k]})
    return facts, stats


def fill(text, e=None, a=None):
    if e is not None:
        text = text.replace("{E}", e)
    if a is not None:
        text = text.replace("{A}", a)
    return text


# ---------------------------------------------------------------- main
def main():
    global TOK
    bad = []
    print("== frozen files (ST12 (2)): git cat-file blob at the freeze commit vs PROTOCOL_FROZEN vs working tree")
    pf_text = open(os.path.join(V1, "PROTOCOL_FROZEN"), encoding="utf-8").read()
    for name in ["METRIX_E1V1_PROTOCOL.md", "DATA_MANIFEST.json", "SPLIT_MANIFEST.json", "DOSE_SPACE.json", "DAMAGE_MANIFEST.json"]:
        rel = f"metrix/e1-v1/{name}"
        blob = subprocess.run(["git", "-C", REPO, "cat-file", "blob", f"{FREEZE_COMMIT}:{rel}"], capture_output=True, check=True).stdout
        h_blob = sha_bytes(blob)
        h_wt = sha_file(os.path.join(REPO, rel))
        listed = f"{h_blob}  {rel}" in pf_text
        ok = listed and h_blob == h_wt
        print(f"  {rel:40s} blob {h_blob}  worktree {'same' if h_wt == h_blob else h_wt}  listed in PROTOCOL_FROZEN: {listed}")
        if not ok:
            bad.append(f"frozen {rel}")

    TOK = qwen_tokenizer()
    print(f"\nQwen tokenizer: {type(TOK).__name__}, is_fast={TOK.is_fast}, vocab {len(TOK)}")
    os.makedirs(GEN, exist_ok=True)

    # anchor text
    anchor = build_anchor()
    anchor_texts = [d["text"] for d in anchor]
    h_texts = canon_obj_sha(anchor_texts)
    print(f"anchor: {len(anchor)} documents; source rows {anchor[0]['source_row']}..{anchor[-1]['source_row']}; "
          f"ids per doc min {min(len(d['ids']) for d in anchor)} max {max(len(d['ids']) for d in anchor)}")
    anchor_low = "\n\x00\n".join(t.lower() for t in anchor_texts)
    anchor_fold = "\n\x00\n".join(t.casefold() for t in anchor_texts)

    # Pilot facts (DATA_SEED 20261110, 15 + 5 per cell, prefix E1P, no preseed)
    pilot_seed = 20261110
    pilot_facts, pilot_stats = gen_facts(pilot_seed, 20, 15, "E1P", anchor_low, [])
    print(f"Pilot facts regenerated: {len(pilot_facts)}; draws per cell: {canon(pilot_stats)}")
    pilot_strings = [f["entity"] for f in pilot_facts] + [f["answer"] for f in pilot_facts]

    # V1 facts with the Pilot preseed
    seeds = DM["seeds"]
    facts, stats = gen_facts(seeds["DATA_SEED"], 40, 30, "E1V1", anchor_low, pilot_strings)
    print(f"V1 facts: {len(facts)}; draws per cell: {canon(stats)}")
    v1_strings = [f["entity"] for f in facts] + [f["answer"] for f in facts]
    fold_hits = [s for s in v1_strings + pilot_strings if s.casefold() in anchor_fold]
    print(f"anchor rule cross-check with casefold() instead of lower(): accepted strings found in the anchor text: {len(fold_hits)}")

    learned = [f for f in facts if f["exposure"] == "learned"]
    by_cell = collections.defaultdict(list)
    for f in facts:
        by_cell[(f["relation"], f["stratum"], f["exposure"])].append(f)

    train_F = [{"fact_id": f["fact_id"], "template_id": f"{f['relation']}.TRAIN.1",
                "text": fill(TEMPLATES[f"{f['relation']}.TRAIN.1"]["text"], f["entity"], f["answer"])} for f in learned]

    train_S = []
    s_attempts = {}
    for rel in RELATIONS:
        for st in STRATA:
            cell = by_cell[(rel, st, "learned")]
            n = len(cell)
            r = rng_rule(seeds["DATA_SEED"], f"s-permutation:{rel}:{st}")
            att = 0
            while True:
                att += 1
                p = list(range(n))
                r.shuffle(p)
                if all(p[i] != i for i in range(n)):
                    break
            s_attempts[f"{rel}/{st}"] = att
            for i in range(n):
                train_S.append({"fact_id": cell[i]["fact_id"], "answer_fact_id": cell[p[i]]["fact_id"],
                                "text": fill(TEMPLATES[f"{rel}.TRAIN.1"]["text"], cell[i]["entity"], cell[p[i]]["answer"])})
    print(f"S derangement attempts per cell: {canon(s_attempts)}")

    train_Y = []
    for f in learned:
        for kind, key in (("Y_ENTITY", "entity"), ("Y_ANSWER", "answer")):
            tid = f"{f['relation']}.{kind}.1"
            t = TEMPLATES[tid]["text"]
            text = fill(t, e=f["entity"]) if kind == "Y_ENTITY" else fill(t, a=f["answer"])
            train_Y.append({"fact_id": f["fact_id"], "template_id": tid, "kind": kind, "text": text})
    f_tok = sum(len(enc(r["text"])) + 1 for r in train_F)
    y_tok = sum(len(enc(r["text"])) + 1 for r in train_Y)
    ratio = y_tok / f_tok
    print(f"Y / F token ratio (+1 <|endoftext|> per sequence): F {f_tok}, Y {y_tok}, ratio {ratio:.4f} "
          f"(manifest authoring F {DM['y_ratio']['authoring']['F_tokens']}, Y {DM['y_ratio']['authoring']['Y_tokens']}); "
          f"in [0.80, 1.25]: {0.80 <= ratio <= 1.25}")
    if not (0.80 <= ratio <= 1.25):
        bad.append("Y ratio")

    dev_qa = []
    for f in facts:
        for j in (1, 2):
            tid = f"{f['relation']}.DEV.{j}"
            dev_qa.append({"fact_id": f["fact_id"], "template_id": tid, "question": fill(TEMPLATES[tid]["text"], e=f["entity"])})

    cand = {}
    for f in facts:
        pool = [g["answer"] for g in by_cell[(f["relation"], f["stratum"], f["exposure"])] if g["fact_id"] != f["fact_id"]]
        r = rng_rule(seeds["CANDIDATE_SEED"], f"cand:{f['fact_id']}")
        d = r.sample(pool, 3)
        c = [f["answer"]] + d
        r.shuffle(c)
        cand[f["fact_id"]] = c

    # D1 DEV (general_dev.jsonl): dev rows only are decoded
    ptok = parcae_tokenizer()
    v1_pats = l8_patterns(v1_strings)
    anchor_word13 = set()
    anchor_id13 = set()
    for d in anchor:
        anchor_word13 |= word_ngrams(d["text"], 13)
        anchor_id13 |= id_ngrams(d["ids"], 13)
    dev_rows = []
    decoded_sha_ok = 0
    with open(EVAL_SETS, "rb") as fh:
        for line in fh:
            m = ROW_PREFIX.match(line)
            assert m, "row prefix does not match"
            if m.group(2) != b"dev":
                continue  # test rows: neither decoded nor parsed
            o = json.loads(line)
            src_text = ptok.decode(o["tokens"], skip_special_tokens=True)
            if sha_bytes(src_text.encode("utf-8")) == o.get("text_sha256"):
                decoded_sha_ok += 1
            ids = enc(src_text)[:256]
            dev_rows.append({"domain": o["domain"], "doc_id": o["doc_id"], "ids": ids, "text": TOK.decode(ids)})
    print(f"D1 DEV rows decoded: {len(dev_rows)}; parcae decode sha256 == row text_sha256 for {decoded_sha_ok}")
    d1_excl = collections.Counter()
    d1_kept = []
    for w in dev_rows:
        if len(w["text"].lower()) != len(w["text"]):
            print(f"  note: lower() changes the length of window {w['doc_id']}")
        h1 = whole_word_hits_lower(w["text"], v1_strings)
        h2 = whole_word_hits_regex(w["text"], v1_pats)
        if set(h1) != set(h2):
            print(f"  note: L8 variants differ on {w['doc_id']}: {h1} vs {h2}")
        if h1 or h2:
            d1_excl["L8"] += 1
            continue
        if word_ngrams(w["text"], 13) & anchor_word13:
            d1_excl["L6"] += 1
            continue
        d1_kept.append(w)
    order = GM["d1"]["domains"]
    general_dev = sorted(d1_kept, key=lambda w: order.index(w["domain"]))  # stable: file order within a domain
    general_dev_fileorder = d1_kept
    print(f"D1 DEV kept per domain {dict(collections.Counter(w['domain'] for w in general_dev))}; excluded {dict(d1_excl)}")

    # D2 DEV (d2_dev.jsonl, MMLU validation)
    vpath = os.path.join(INPUTS, "mmlu", "all", "validation-00000-of-00001.parquet")
    vrows = pq.read_table(vpath).to_pylist()
    n_rows = len(vrows)
    order_idx = list(range(n_rows))
    rng_rule(seeds["DATA_SEED"], "d2:mmlu:validation:order").shuffle(order_idx)
    I = "Answer the following multiple choice question with the letter of the correct option."
    d2_dev = []
    d2_excl = collections.Counter()
    visited = 0
    for idx in order_idx:
        if len(d2_dev) == 800:
            break
        visited += 1
        row = vrows[idx]
        ch = row["choices"]
        if len(ch) != 4 or row["answer"] not in (0, 1, 2, 3):
            d2_excl["not_4_or_bad_answer"] += 1
            continue
        c = [str(x).strip() for x in ch]
        p = (I + "\n\n" + row["question"].strip() + "\n" + "A. " + c[0] + "\n" + "B. " + c[1] + "\n"
             + "C. " + c[2] + "\n" + "D. " + c[3])
        h1 = whole_word_hits_lower(p, v1_strings) if len(p.lower()) == len(p) else None
        h2 = whole_word_hits_regex(p, v1_pats)
        if h1 is not None and set(h1) != set(h2):
            print(f"  note: L8 variants differ on source row {idx}: {h1} vs {h2}")
        if h2 or h1:
            d2_excl["L8"] += 1
            continue
        if word_ngrams(p, 13) & anchor_word13:
            d2_excl["L6"] += 1
            continue
        d2_dev.append({"item": len(d2_dev), "source_row": idx, "subject": row["subject"], "prompt": p,
                       "answer": "ABCD"[row["answer"]]})
    print(f"D2 DEV: source rows {n_rows}; items {len(d2_dev)}; rows visited {visited}; excluded {dict(d2_excl)}; "
          f"subjects {len(set(x['subject'] for x in d2_dev))}")
    letters = {L: enc(" " + L) for L in "ABCD"}
    print(f"D2 letter tokens ' A'..' D': {letters} (manifest {GM['d2']['letter_token_ids']})")
    if any(letters[L] != [GM["d2"]["letter_token_ids"][L]] for L in "ABCD"):
        bad.append("letter ids")

    # -------------------------------------------------------- write and compare
    files = {
        "facts.jsonl": facts, "train_F.jsonl": train_F, "train_S.jsonl": train_S, "train_Y.jsonl": train_Y,
        "dev_qa.jsonl": dev_qa, "candidates.json": cand, "anchor_text.jsonl": anchor,
        "general_dev.jsonl": general_dev, "d2_dev.jsonl": d2_dev, "pilot_facts.jsonl": pilot_facts,
    }
    print("\n== canonical SHA-256 of the regenerated files vs DATA_MANIFEST.json files[*].reference_canonical_sha256")
    for name, content in files.items():
        if name.endswith(".jsonl"):
            data = jsonl_bytes(content)
        else:
            data = canon(content).encode("utf-8")
        with open(os.path.join(GEN, name), "wb") as fo:
            fo.write(data)
        h = sha_bytes(data)
        ref = DM["files"].get(name, {}).get("reference_canonical_sha256")
        n = len(content)
        if ref is None:
            print(f"  {name:18s} rows {n:4d} canonical {h}  (no manifest reference)")
            continue
        ok = h == ref
        print(f"  {name:18s} rows {n:4d} canonical {h}  reference {ref}  -> {'MATCH' if ok else 'MISMATCH'}")
        if not ok:
            bad.append(name)
    alt = jsonl_canon_sha(general_dev_fileorder)
    print(f"  (general_dev in eval_sets file order instead of domain order: {alt}; equals reference: "
          f"{alt == DM['files']['general_dev.jsonl']['reference_canonical_sha256']})")

    print("\n== content hashes")
    checks = [
        ("name_generation.expected_facts_canonical_sha256 (list of 320 facts)", canon_obj_sha(facts), NG["expected_facts_canonical_sha256"]),
        ("name_generation.preseed.pilot_facts_canonical_sha256 (list of 160 Pilot facts)", canon_obj_sha(pilot_facts), NG["preseed"]["pilot_facts_canonical_sha256"]),
        ("anchor_text.decoded_texts_canonical_sha256 (list of 512 texts)", h_texts, DM["anchor_text"]["decoded_texts_canonical_sha256"]),
        ("SPLIT_MANIFEST candidates.candidate_mapping_sha256", canon_obj_sha(cand), SM["candidates"]["candidate_mapping_sha256"]),
        ("DATA_MANIFEST s_permutation.expected_train_S_canonical_sha256", jsonl_canon_sha(train_S), DM["s_permutation"]["expected_train_S_canonical_sha256"]),
        ("DAMAGE_MANIFEST d1.dev.authoring.canonical_sha256", jsonl_canon_sha(general_dev), GM["d1"]["dev"]["authoring"]["canonical_sha256"]),
        ("DAMAGE_MANIFEST d2.datasets.mmlu.authoring_dev.canonical_sha256", jsonl_canon_sha(d2_dev), GM["d2"]["datasets"]["mmlu"]["authoring_dev"]["canonical_sha256"]),
        ("DATA_MANIFEST anchor_text.file_canonical_sha256_authoring", jsonl_canon_sha(anchor), DM["anchor_text"]["file_canonical_sha256_authoring"]),
    ]
    for label, got, ref in checks:
        ok = got == ref
        print(f"  {label}\n      got {got}  ref {ref}  -> {'MATCH' if ok else 'MISMATCH'}")
        if not ok:
            bad.append(label)

    # template hashes (normalization of SPLIT_MANIFEST template_freeze)
    norm_bad = 0
    hs = []
    for t in SM["templates"]:
        x = t["text"].replace("{E}", "<ENTITY>").replace("{A}", "<ANSWER>").lower()
        x = re.sub(r"[^a-z0-9<> ]", " ", x)
        x = re.sub(r" +", " ", x).strip()
        h = sha_bytes(x.encode("utf-8"))
        hs.append(h)
        if x != t["normalized"] or h != t["normalized_sha256"]:
            norm_bad += 1
            print(f"  template {t['template_id']}: normalized {x!r} sha {h} vs manifest {t['normalized']!r} {t['normalized_sha256']}")
    tset = sha_bytes("\n".join(sorted(hs)).encode("utf-8"))
    pf_has = "2b52411326c218e9c51d947b2f4e0d77b0cdd5d6237f9ce25b57a872c48ce28f" in pf_text
    ok = norm_bad == 0 and tset == SM["template_freeze"]["template_set_sha256"] and pf_has
    print(f"  templates: {len(hs)}; normalized text / normalized_sha256 mismatches {norm_bad}; template_set_sha256 {tset} "
          f"ref {SM['template_freeze']['template_set_sha256']} (listed in PROTOCOL_FROZEN: {pf_has}) -> {'MATCH' if ok else 'MISMATCH'}")
    if not ok:
        bad.append("templates")
    # the 32 templates equal the Pilot templates (protocol 2.4)
    pilot_sm = json.loads(subprocess.run(["git", "-C", REPO, "show", f"{PILOT_FREEZE}:metrix/e1-pilot/SPLIT_MANIFEST.json"],
                                                       capture_output=True, check=True).stdout)
    pt = {t["template_id"]: (t["text"], t["normalized_sha256"]) for t in pilot_sm["templates"]}
    vt = {t["template_id"]: (t["text"], t["normalized_sha256"]) for t in SM["templates"]}
    same = pt == vt
    print(f"  32 templates identical to the Pilot SPLIT_MANIFEST.json at {PILOT_FREEZE[:12]} (id, text, normalized_sha256): {same}")
    if not same:
        bad.append("templates vs Pilot")

    # PROTOCOL_FROZEN lists the same file references
    print("\n== PROTOCOL_FROZEN generated-file table vs DATA_MANIFEST files (same values)")
    for name in ["facts.jsonl", "train_F.jsonl", "train_S.jsonl", "train_Y.jsonl", "dev_qa.jsonl", "candidates.json",
                 "anchor_text.jsonl", "general_dev.jsonl", "d2_dev.jsonl"]:
        ref = DM["files"][name]["reference_canonical_sha256"]
        listed = f"| `{name}` | `{ref}` |" in pf_text
        print(f"  {name:18s} {ref} listed in PROTOCOL_FROZEN: {listed}")
        if not listed:
            bad.append(f"PROTOCOL_FROZEN {name}")
    for label, val in [("facts list", NG["expected_facts_canonical_sha256"]), ("pilot facts", NG["preseed"]["pilot_facts_canonical_sha256"]),
                       ("anchor texts", DM["anchor_text"]["decoded_texts_canonical_sha256"])]:
        listed = f"`{val}`" in pf_text
        print(f"  {label:18s} {val} listed in PROTOCOL_FROZEN: {listed}")
        if not listed:
            bad.append(f"PROTOCOL_FROZEN {label}")

    print(f"\n== byte comparison with the Executor's generation directory {EXEC_GEN}")
    exec_names = sorted(os.listdir(EXEC_GEN))
    print(f"  Executor files: {exec_names}")
    for name in files:
        a = os.path.join(GEN, name)
        b = os.path.join(EXEC_GEN, name)
        if not os.path.exists(b):
            print(f"  {name:18s} MISSING in the Executor directory")
            bad.append(f"exec {name}")
            continue
        same = filecmp.cmp(a, b, shallow=False)
        print(f"  {name:18s} auditor byte_sha256 {sha_file(a)}  Executor byte_sha256 {sha_file(b)}  "
              f"Executor canonical {file_canon_sha(b)}  -> {'IDENTICAL' if same else 'DIFFERENT'}")
        if not same:
            bad.append(f"exec {name}")
    extra = [n for n in exec_names if n not in files and n != "leakage_report.json"]
    print(f"  Executor files not regenerated by the auditor (other than leakage_report.json): {extra}")
    test_like = [n for n in exec_names if n in ("test_qa.jsonl", "general_test.jsonl", "d2_test.jsonl")]
    print(f"  TEST files present in the Executor directory: {test_like}")
    if test_like:
        bad.append("TEST file present")

    # record the auxiliary values used by items 3 and 4
    print(f"\nPilot strings: {len(pilot_strings)}; V1 strings: {len(v1_strings)}")
    print(f"\nRESULT: {'PASS' if not bad else 'FAIL'}; problems: {bad}")
    sys.exit(0 if not bad else 1)


if __name__ == "__main__":
    main()
