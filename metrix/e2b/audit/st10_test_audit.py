"""data-auditor: METRIX-E2B protocol section 12 TEST step 10 -- L6 / L8 TEST parts and the D1 TEST exclusion
(protocol 3, 4.2; RUNBOOK_A100_E2B.md 3.10, 3.9a). Independent implementation (imports no Executor module).

Prints ONLY counts, row positions, SHA-256 values, line counts and field names. Never prints any question, answer,
text, window, n-gram or matched string of any file.

Usage:
  <venv python> -I st10_test_audit.py --repo /root/OpenMythos --work /root/metrix-run/work \
      --inputs /root/metrix-run/inputs
"""
import argparse
import collections
import hashlib
import json
import re
import sys

from tokenizers import Tokenizer

FROZEN_COMMIT = "89c64b089e7917541cfb36f6dc6daad5dfad1f1d"
DOMAINS = ("books", "c4", "fineweb", "wikitext")
FIRST, LAST = 125, 199
MAX_IDS = 256
N = 13
MIN_KEPT = 60

PREFIX = re.compile(rb'^\{"domain": "([A-Za-z0-9_-]+)", "split": "([A-Za-z0-9_-]+)",')


def sha_file(path):
    h = hashlib.sha256()
    n = 0
    with open(path, "rb") as f:
        for line in f:
            h.update(line)
            n += 1
    return h.hexdigest(), n


def read_jsonl(path):
    with open(path, "r", encoding="utf-8") as f:
        return [json.loads(x) for x in f if x.strip()]


def grams(words):
    return {tuple(words[i:i + N]) for i in range(len(words) - N + 1)}


class Matcher:
    """V1-I5 whole-word, case-insensitive (str.lower()) matching; boundary = not [a-z0-9] in the lowercased text."""

    def __init__(self, strings):
        self.pats = [re.compile(r"(?<![a-z0-9])" + re.escape(s.lower()) + r"(?![a-z0-9])") for s in strings]

    def hit(self, text):
        low = text.lower()
        return any(p.search(low) for p in self.pats)


def canon_digest(rows):
    h = hashlib.sha256()
    for r in rows:
        h.update(json.dumps(r, sort_keys=True, ensure_ascii=False).encode("utf-8") + b"\n")
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--inputs", required=True)
    a = ap.parse_args()
    repo, work, inputs = a.repo, a.work, a.inputs
    eval_sets = repo + "/research/mini_mythos/stage1/results/r1/eval_sets.jsonl"
    gt_path, d2t_path = work + "/test/general_test.jsonl", work + "/test/d2_test.jsonl"
    gd_path, d2d_path = work + "/data/general_dev.jsonl", work + "/data/d2_dev.jsonl"
    print("== 0. inputs (sha256, lines)")
    for p in (eval_sets, inputs + "/qwen_tokenizer/tokenizer.json", inputs + "/parcae_tokenizer/tokenizer.json",
              work + "/data/facts.jsonl", work + "/data/anchor_text.jsonl", gd_path, d2d_path):
        s, n = sha_file(p)
        print("  %s  lines=%d  %s" % (s, n, p))

    qtok = Tokenizer.from_file(inputs + "/qwen_tokenizer/tokenizer.json")
    ptok = Tokenizer.from_file(inputs + "/parcae_tokenizer/tokenizer.json")

    # E2 strings
    facts = read_jsonl(work + "/data/facts.jsonl")
    strings = [x for f in facts for x in (f["entity"], f["answer"])]
    print("== 1. E2 strings")
    print("  facts:", len(facts), " strings:", len(strings), " distinct:", len(set(strings)),
          " distinct lowercased:", len({s.lower() for s in strings}),
          " fact_id prefix E2- for all:", all(f["fact_id"].startswith("E2-") for f in facts))
    print("  exposure counts:", dict(collections.Counter(f["exposure"] for f in facts)))
    matcher = Matcher(strings)

    # anchor
    anchor = read_jsonl(work + "/data/anchor_text.jsonl")
    re_dec = sum(1 for r in anchor if qtok.decode(r["ids"], skip_special_tokens=False) == r["text"])
    print("== 2. anchor_text")
    print("  docs:", len(anchor), " max ids:", max(len(r["ids"]) for r in anchor),
          " text == decode(ids):", re_dec, "/", len(anchor))
    anchor_set = set()
    for r in anchor:
        anchor_set |= grams(qtok.decode(r["ids"], skip_special_tokens=False).split())
    print("  distinct anchor word 13-grams:", len(anchor_set))

    def window(row):
        src = ptok.decode(row["tokens"], skip_special_tokens=True)
        ids = qtok.encode(src, add_special_tokens=False).ids[:MAX_IDS]
        return {"domain": row["domain"], "doc_id": row["doc_id"], "ids": ids,
                "text": qtok.decode(ids, skip_special_tokens=False)}

    def l6_hit(text):
        return bool(grams(text.split()) & anchor_set)

    # eval_sets: positions from the row prefix only; decode only dev rows and test rows at positions 125..199
    pos = collections.Counter()
    dev_rows = collections.defaultdict(list)
    test_rows = collections.defaultdict(list)
    split_counts = collections.Counter()
    with open(eval_sets, "rb") as f:
        for ln, line in enumerate(f, 1):
            m = PREFIX.match(line)
            if not m:
                sys.exit("eval_sets line %d: prefix not parsed" % ln)
            dom, spl = m.group(1).decode(), m.group(2).decode()
            split_counts[(dom, spl)] += 1
            p = pos[(dom, spl)]
            pos[(dom, spl)] += 1
            if spl == "dev":
                r = json.loads(line)
                assert (r["domain"], r["split"]) == (dom, spl)
                dev_rows[dom].append(r)
            elif spl == "test" and FIRST <= p <= LAST:
                r = json.loads(line)
                assert (r["domain"], r["split"]) == (dom, spl)
                test_rows[dom].append((p, r))
    print("== 3. eval_sets.jsonl rows per (domain, split) (prefix only)")
    for k in sorted(split_counts):
        print("  %s %s %d" % (k[0], k[1], split_counts[k]))

    # DEV self-check: rebuild D1 DEV windows (all 100 dev rows per domain), compare with general_dev.jsonl
    print("== 4. DEV self-check")
    my_dev = [window(r) for d in DOMAINS for r in dev_rows[d]]
    gd = read_jsonl(gd_path)
    eq = sum(1 for x, y in zip(my_dev, gd) if x == y)
    print("  general_dev.jsonl fields:", sorted(gd[0]), " rows:", len(gd), " my DEV windows:", len(my_dev),
          " equal row-by-row:", eq)
    print("  canonical digest mine / file equal:", canon_digest(my_dev) == canon_digest(gd))
    d1dev_l8 = sum(1 for r in gd if matcher.hit(r["text"]))
    d1dev_l6 = set()
    for r in gd:
        d1dev_l6 |= grams(r["text"].split())
    d1dev_l6 = len(d1dev_l6 & anchor_set)
    d2d = read_jsonl(d2d_path)
    d2dev_l8 = sum(1 for r in d2d if matcher.hit(r["prompt"]))
    s = set()
    for r in d2d:
        s |= grams(r["prompt"].split())
    d2dev_l6 = len(s & anchor_set)
    print("  d2_dev.jsonl fields:", sorted(d2d[0]), " rows:", len(d2d))
    print("  DEV L6: D1 %d, D2 %d ; DEV L8: D1 %d, D2 %d" % (d1dev_l6, d2dev_l6, d1dev_l8, d2dev_l8))
    # matcher sanity on DEV with lowered substring baseline (no text printed)
    print("  sanity: E2 strings found as plain lowercase substring in D1 DEV windows:",
          sum(1 for r in gd if any(x.lower() in r["text"].lower() for x in strings)),
          "(whole-word hits:", d1dev_l8, ")")

    # (a) D1 TEST exclusion on positions 125..199
    print("== 5. D1 TEST exclusion (positions %d-%d; L8 first, then L6)" % (FIRST, LAST))
    domains_out, kept_all = {}, []
    for d in DOMAINS:
        items = test_rows[d]
        assert [p for p, _ in items] == list(range(FIRST, LAST + 1)), "positions of domain %s" % d
        kept, gone = [], {}
        for p, r in items:
            w = window(r)
            if matcher.hit(w["text"]):
                gone[p] = "L8"
            elif l6_hit(w["text"]):
                gone[p] = "L6"
            else:
                kept.append(w)
        domains_out[d] = {"rows": len(items), "kept": len(kept), "excluded": len(gone),
                          "excluded_positions": sorted(gone),
                          "excluded_reasons": {str(p): gone[p] for p in sorted(gone)}}
        kept_all.extend(kept)
        print("  D1 TEST %-8s rows %d, kept %d, excluded %d at positions %s reasons %s" % (
            d, len(items), len(kept), len(gone), sorted(gone), [gone[p] for p in sorted(gone)]))
    print("  kept_total:", len(kept_all), " every domain kept >= %d:" % MIN_KEPT,
          all(v["kept"] >= MIN_KEPT for v in domains_out.values()))

    # (c) TEST files: sha256, lines; compare with my kept windows (counts / equality only)
    print("== 6. TEST files")
    gt_sha, gt_lines = sha_file(gt_path)
    d2t_sha, d2t_lines = sha_file(d2t_path)
    print("  general_test.jsonl sha256 %s lines %d" % (gt_sha, gt_lines))
    print("  d2_test.jsonl      sha256 %s lines %d" % (d2t_sha, d2t_lines))
    gt = read_jsonl(gt_path)
    d2t = read_jsonl(d2t_path)
    print("  general_test.jsonl fields:", sorted(set().union(*(set(r) for r in gt))), " rows:", len(gt))
    print("  d2_test.jsonl fields:", sorted(set().union(*(set(r) for r in d2t))), " rows:", len(d2t))
    print("  my kept windows:", len(kept_all), " rows equal to general_test.jsonl rows (in order):",
          sum(1 for x, y in zip(kept_all, gt) if x == y))
    print("  general_test.jsonl rows per domain:", dict(collections.Counter(r["domain"] for r in gt)))
    print("  canonical digest mine / file equal:", canon_digest(kept_all) == canon_digest(gt),
          " same line count:", len(kept_all) == gt_lines)
    print("  ids of file rows equal to my re-encoding of their own text? (count):",
          sum(1 for r in gt if qtok.decode(r["ids"], skip_special_tokens=False) == r["text"]), "/", len(gt))

    # (b) L6 / L8 TEST counts (on the files; also on my kept windows)
    def l6_count(texts):
        s = set()
        for t in texts:
            s |= grams(t.split())
        return len(s & anchor_set)

    L6 = {"D1": l6_count(r["text"] for r in gt), "D2": l6_count(r["prompt"] for r in d2t)}
    L8 = {"D1": sum(1 for r in gt if matcher.hit(r["text"])), "D2": sum(1 for r in d2t if matcher.hit(r["prompt"]))}
    print("== 7. TEST counts")
    print("  L6 D1 (general_test.jsonl) %d ; L6 D2 (d2_test.jsonl) %d" % (L6["D1"], L6["D2"]))
    print("  L8 D1 (general_test.jsonl) %d ; L8 D2 (d2_test.jsonl) %d" % (L8["D1"], L8["D2"]))
    print("  on my kept windows: L6 D1 %d, L8 D1 %d" % (l6_count(w["text"] for w in kept_all),
                                                       sum(1 for w in kept_all if matcher.hit(w["text"]))))

    counts = {"kind": "st10_auditor_counts", "frozen_commit": FROZEN_COMMIT, "general_test_sha256": gt_sha,
              "d2_test_sha256": d2t_sha, "L6": L6, "L8": L8}
    excl = {"kind": "st10_auditor_d1_exclusions", "frozen_commit": FROZEN_COMMIT, "general_test_sha256": gt_sha,
            "domains": domains_out}
    out_dir = repo + "/metrix/e2b/audit/"
    for name, obj in (("st10_test_counts.json", counts), ("st10_d1_test_exclusions.json", excl)):
        with open(out_dir + name, "w", encoding="utf-8") as f:
            json.dump(obj, f, indent=2, sort_keys=False)
            f.write("\n")
        print("  wrote", out_dir + name, sha_file(out_dir + name)[0])

    # Comparison with the Executor's ST10 record (read only after everything above is computed)
    print("== 8. comparison with metrix/e2b/results/st10_record.json")
    rec = json.load(open(repo + "/metrix/e2b/results/st10_record.json", encoding="utf-8"))
    print("  record top-level keys:", sorted(rec))
    files = rec.get("files", {})
    print("  general_test.jsonl sha256 equal:", files.get("general_test.jsonl") == gt_sha)
    print("  d2_test.jsonl sha256 equal:", files.get("d2_test.jsonl") == d2t_sha)
    rd = rec.get("d1_test", {}).get("domains")
    print("  d1_test.domains equal (whole):", rd == domains_out)
    for d in DOMAINS:
        r = (rd or {}).get(d, {})
        for k in ("rows", "kept", "excluded", "excluded_positions", "excluded_reasons"):
            print("    %s %s: auditor %s | record %s | equal %s" % (d, k, json.dumps(domains_out[d][k]),
                                                                    json.dumps(r.get(k)), domains_out[d][k] == r.get(k)))
    print("  d1_test.kept_total: auditor %d | record %s" % (len(kept_all), rec.get("d1_test", {}).get("kept_total")))
    print("  exclusions.D1: record %s | auditor %s" % (
        json.dumps(rec.get("exclusions", {}).get("D1")), json.dumps({d: domains_out[d]["excluded"] for d in DOMAINS})))
    rc = rec.get("counts", {})
    print("  record counts keys:", sorted(rc))
    for c in ("L6", "L8"):
        print("    %s: record %s | auditor %s" % (c, json.dumps(rc.get(c)), json.dumps(counts[c])))


if __name__ == "__main__":
    main()
