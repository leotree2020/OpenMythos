#!/usr/bin/env python3
"""data-auditor: independent L6 / L8 TEST-part counts for METRIX-E1-V1B (protocol section 10 step 10, ST10).

Written by the data-auditor from the protocol text only (metrix/e1-v1/METRIX_E1V1_PROTOCOL.md section 3, rows L6 and
L8 and the paragraph "时机"; metrix/e1-v1/SPLIT_MANIFEST.json leakage.L6_anchor_ngram / L8_fictional_strings_in_damage_sets;
Pilot protocol section 3 L6; interpretation V1-I5). Python standard library only; no Executor code is imported.

Output policy: prints only counts, SHA-256 digests, line counts and field names. Never prints any text, question,
answer, n-gram or matched string from any TEST file.

L6 (per file, D1 and D2 separately): word = element of str.split() (whitespace, case-sensitive); word 13-grams are
taken within each document; the 512 anchor documents' 13-grams form one set (anchor text = the `text` field, i.e. the
decode of the <=128 ids fed to the model), all windows of general_test.jsonl (field `text`, decode of <=256 ids) /
all prompts of d2_test.jsonl (field `prompt`, the protocol's `p`) form another; count = number of distinct elements
of the intersection.

L8 (per file): units (D1 window / D2 item) whose lowercased text contains one of the 640 V1 strings (entity and answer
of the 320 facts in facts.jsonl, lowercased) at a position whose preceding and following characters in the lowercased
text are not in [a-z0-9] or are the text boundary; a unit counts once.
"""
import hashlib
import json
import os
import sys

FROZEN_COMMIT = "cad9de8e594c400083cabffcd99830c94b81f486"
REPO = "/root/OpenMythos"
WORK = "/root/metrix-run/work"
ANCHOR = os.path.join(WORK, "data", "anchor_text.jsonl")
FACTS = os.path.join(WORK, "data", "facts.jsonl")
GEN_DEV = os.path.join(WORK, "data", "general_dev.jsonl")
D2_DEV = os.path.join(WORK, "data", "d2_dev.jsonl")
GEN_TEST = os.path.join(WORK, "test", "general_test.jsonl")
D2_TEST = os.path.join(WORK, "test", "d2_test.jsonl")
OUT_JSON = os.path.join(REPO, "metrix", "e1-v1b", "audit", "st10_test_counts.json")
ST10_RECORD = os.path.join(REPO, "metrix", "e1-v1b", "results", "st10_record.json")

N = 13
ALNUM = set("abcdefghijklmnopqrstuvwxyz0123456789")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_jsonl(path):
    rows = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def field_names(rows):
    names = set()
    for r in rows:
        names.update(r.keys())
    return sorted(names)


def word_ngrams(text, n=N):
    w = text.split()
    return {tuple(w[i:i + n]) for i in range(len(w) - n + 1)}


def ngram_set(texts):
    s = set()
    for t in texts:
        s |= word_ngrams(t)
    return s


def unit_hits(text_lower, strings_lower):
    """True if any string occurs in text_lower with non-[a-z0-9] (or boundary) on both sides."""
    L = len(text_lower)
    for s in strings_lower:
        k = len(s)
        start = 0
        while True:
            i = text_lower.find(s, start)
            if i < 0:
                break
            before_ok = i == 0 or text_lower[i - 1] not in ALNUM
            j = i + k
            after_ok = j == L or text_lower[j] not in ALNUM
            if before_ok and after_ok:
                return True
            start = i + 1
    return False


def l8_count(texts, strings_lower):
    return sum(1 for t in texts if unit_hits(t.lower(), strings_lower))


def self_test(anchor_set, strings_lower):
    """Synthetic positive / negative controls (no data text printed)."""
    ok = True
    # L6 positive control: one anchor 13-gram embedded in a synthetic text -> intersection 1.
    g = next(iter(sorted(anchor_set)))
    synth = "zzqx " + " ".join(g) + " qqzx"
    r = len(anchor_set & word_ngrams(synth))
    print(f"selftest L6 positive control (expect >=1): {r}")
    ok &= r >= 1
    r = len(anchor_set & word_ngrams("zzqx " * 30))
    print(f"selftest L6 negative control (expect 0): {r}")
    ok &= r == 0
    # L8 controls using a synthetic string list (not data strings).
    sl = ["taxo", "b9x"]
    cases = [("Taxo is here", True), ("the TAXO.", True), ("taxon", False), ("ataxo", False),
             ("x b9x", True), ("b9xa", False), ("1taxo", False), ("taxo", True), ("é taxo é", True)]
    for txt, exp in cases:
        got = unit_hits(txt.lower(), sl)
        ok &= got == exp
    print(f"selftest L8 synthetic boundary cases: {len(cases)} cases, all as expected: {ok}")
    # L8 positive control with the real strings: a synthetic text containing one V1 string -> 1 unit.
    r = l8_count(["Start " + strings_lower[0].upper() + ", end", "nothing here"], strings_lower)
    print(f"selftest L8 positive control with a V1 string (expect 1): {r}")
    ok &= r == 1
    return ok


def main():
    print(f"host: {os.uname().nodename}; python: {sys.version.split()[0]}; stdlib only; CPU only; no model weights")
    print(f"frozen_commit (from PROTOCOL_FROZEN, checked by caller): {FROZEN_COMMIT}")

    # --- non-TEST inputs (may be inspected) ---
    for p in (ANCHOR, FACTS, GEN_DEV, D2_DEV):
        print(f"input {p}: sha256 {sha256_file(p)}")
    dm = open(os.path.join(REPO, "metrix", "e1-v1b", "DATA_MANIFEST.json"), encoding="utf-8").read()
    for p in (ANCHOR, FACTS):
        print(f"  {os.path.basename(p)} sha256 appears in e1-v1b/DATA_MANIFEST.json: {sha256_file(p) in dm}")
    anchor = load_jsonl(ANCHOR)
    facts = load_jsonl(FACTS)
    print(f"anchor documents: {len(anchor)}; fields {field_names(anchor)}; max ids {max(len(a['ids']) for a in anchor)}")
    print(f"facts: {len(facts)}; fields {field_names(facts)}")
    strings = [f["entity"] for f in facts] + [f["answer"] for f in facts]
    strings_lower = sorted({s.lower() for s in strings})
    print(f"V1 strings (entity + answer): {len(strings)}; distinct: {len(set(strings))}; distinct lowercased: {len(strings_lower)}")
    anchor_set = ngram_set(a["text"] for a in anchor)
    print(f"anchor distinct word 13-grams: {len(anchor_set)}")

    ok = self_test(anchor_set, strings_lower)
    print(f"selftest overall: {'OK' if ok else 'FAILED'}")

    # --- DEV self-check (expected 0 / 0 / 0 / 0) ---
    gdev = load_jsonl(GEN_DEV)
    ddev = load_jsonl(D2_DEV)
    print(f"general_dev: {len(gdev)} windows; fields {field_names(gdev)}")
    print(f"d2_dev: {len(ddev)} items; fields {field_names(ddev)}")
    dev = {
        "L6": {"D1": len(anchor_set & ngram_set(r["text"] for r in gdev)),
               "D2": len(anchor_set & ngram_set(r["prompt"] for r in ddev))},
        "L8": {"D1": l8_count([r["text"] for r in gdev], strings_lower),
               "D2": l8_count([r["prompt"] for r in ddev], strings_lower)},
    }
    print(f"DEV counts: {json.dumps(dev, sort_keys=True)} (protocol: D1 DEV 0, D2 DEV 0)")

    # --- TEST (read only by this script; prints counts / hashes / field names only) ---
    gt_sha = sha256_file(GEN_TEST)
    dt_sha = sha256_file(D2_TEST)
    print(f"general_test.jsonl sha256: {gt_sha}")
    print(f"d2_test.jsonl sha256: {dt_sha}")
    gtest = load_jsonl(GEN_TEST)
    dtest = load_jsonl(D2_TEST)
    print(f"general_test.jsonl: {len(gtest)} lines; fields {field_names(gtest)}")
    print(f"d2_test.jsonl: {len(dtest)} lines; fields {field_names(dtest)}")
    dom = {}
    for r in gtest:
        dom[r["domain"]] = dom.get(r["domain"], 0) + 1
    print(f"general_test windows per domain: {json.dumps(dom, sort_keys=True)}")
    print(f"general_test windows with > 256 ids: {sum(1 for r in gtest if len(r['ids']) > 256)}")
    print(f"general_test rows missing 'text': {sum(1 for r in gtest if 'text' not in r)}; "
          f"d2_test rows missing 'prompt': {sum(1 for r in dtest if 'prompt' not in r)}")
    test = {
        "L6": {"D1": len(anchor_set & ngram_set(r["text"] for r in gtest)),
               "D2": len(anchor_set & ngram_set(r["prompt"] for r in dtest))},
        "L8": {"D1": l8_count([r["text"] for r in gtest], strings_lower),
               "D2": l8_count([r["prompt"] for r in dtest], strings_lower)},
    }
    print(f"TEST counts (data-auditor): {json.dumps(test, sort_keys=True)} (limit 0 each)")

    out = {"kind": "st10_auditor_counts", "frozen_commit": FROZEN_COMMIT,
           "general_test_sha256": gt_sha, "d2_test_sha256": dt_sha,
           "L6": {"D1": test["L6"]["D1"], "D2": test["L6"]["D2"]},
           "L8": {"D1": test["L8"]["D1"], "D2": test["L8"]["D2"]}}
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        f.write(json.dumps(out) + "\n")
    print(f"wrote {OUT_JSON} sha256 {sha256_file(OUT_JSON)}")

    # --- only now: compare with the Executor's st10_record.json ---
    rec = json.load(open(ST10_RECORD, encoding="utf-8"))
    print(f"st10_record.json keys: {sorted(rec.keys())}")
    print(f"st10_record.json kind={rec.get('kind')!r} frozen_commit={rec.get('frozen_commit')!r}")
    print(f"st10_record.json counts: {json.dumps(rec.get('counts'), sort_keys=True)}")
    print(f"st10_record.json files: {json.dumps(rec.get('files'), sort_keys=True)}")
    ex = rec.get("counts", {})
    files = rec.get("files", {})
    checks = [
        ("frozen_commit", rec.get("frozen_commit") == FROZEN_COMMIT),
        ("general_test sha256", files.get("general_test.jsonl") == gt_sha),
        ("d2_test sha256", files.get("d2_test.jsonl") == dt_sha),
        ("L6.D1", ex.get("L6", {}).get("D1") == out["L6"]["D1"]),
        ("L6.D2", ex.get("L6", {}).get("D2") == out["L6"]["D2"]),
        ("L8.D1", ex.get("L8", {}).get("D1") == out["L8"]["D1"]),
        ("L8.D2", ex.get("L8", {}).get("D2") == out["L8"]["D2"]),
    ]
    for name, eq in checks:
        print(f"compare with Executor st10_record.json: {name}: {'EQUAL' if eq else 'DIFFERENT'}")
    within = all(v == 0 for part in ("L6", "L8") for v in out[part].values())
    print(f"auditor TEST counts within limit 0: {within}")
    all_eq = all(eq for _, eq in checks)
    print(f"RESULT: {'PASS' if (ok and within and all_eq and dev == {'L6': {'D1': 0, 'D2': 0}, 'L8': {'D1': 0, 'D2': 0}}) else 'BLOCK'}")
    return out, rec


if __name__ == "__main__":
    main()
