#!/usr/bin/env python3
"""data-auditor round 1 (METRIX-E1-V1B draft), supplementary item G: the parts
of the standing audit items (definition items 1, 2, 4) that can be recomputed
from the repository without generating data:
  G1 template normalized_sha256 and template_set_sha256 (SPLIT_MANIFEST rule);
  G2 L1 (pairwise disjoint normalized hashes across TRAIN, DEV, TEST, Y sets) and
     L2 (Jaccard of word 4-gram sets of normalized templates, pairs from different sets);
  G3 split structure visible in committed DEV records (fact_id classes, cells,
     2 DEV questions per fact with DEV templates, 4 candidates) - no TEST.
Templates are part of the frozen manifest (protocol definitions), not TEST rows.
Written from scratch.

Usage: python3 -I metrix/e1-v1b/audit/da_r1_manifest_partial.py   (repo root)
"""
import collections
import hashlib
import itertools
import json
import os
import re

ROOT = os.getcwd()
SM = json.load(open(os.path.join(ROOT, "metrix/e1-v1b/SPLIT_MANIFEST.json")))
problems = []


def check(label, cond):
    print(f"   {'OK ' if cond else 'BAD'} {label}")
    if not cond:
        problems.append(label)


def normalize(text):
    s = text.replace("{E}", "<ENTITY>").replace("{A}", "<ANSWER>").lower()
    s = re.sub(r"[^a-z0-9<> ]", " ", s)
    return re.sub(r" +", " ", s).strip()


print("# data-auditor round 1: supplementary G (templates, L1, L2, split structure from DEV records)")
print("normalization rule (manifest):", SM["template_freeze"]["normalization"])
print("identity rule (manifest):", SM["template_freeze"]["identity"])
tpl = SM["templates"]
print(f"templates: {len(tpl)}; by set {dict(collections.Counter(t['set'] for t in tpl))}")
print()
print("## G1 template hashes")
bad_norm = bad_hash = 0
hashes = []
for t in tpl:
    n = normalize(t["text"])
    hsh = hashlib.sha256(n.encode("utf-8")).hexdigest()
    hashes.append(hsh)
    if n != t["normalized"]:
        bad_norm += 1
        print(f"   normalized differs {t['template_id']}: mine {n!r} manifest {t['normalized']!r}")
    if hsh != t["normalized_sha256"]:
        bad_hash += 1
        print(f"   sha256 differs {t['template_id']}: mine {hsh} manifest {t['normalized_sha256']}")
check(f"normalized strings equal manifest (differences {bad_norm} of {len(tpl)})", bad_norm == 0)
check(f"normalized_sha256 equal manifest (differences {bad_hash} of {len(tpl)})", bad_hash == 0)
set_hash = hashlib.sha256("\n".join(sorted(hashes)).encode("utf-8")).hexdigest()
print(f"   template_set_sha256 mine {set_hash}")
print(f"   template_set_sha256 manifest {SM['template_freeze']['template_set_sha256']}")
check("template_set_sha256 equal manifest (and the value in metrix/e1-v1/PROTOCOL_FROZEN)",
      set_hash == SM["template_freeze"]["template_set_sha256"]
      and set_hash in open(os.path.join(ROOT, "metrix/e1-v1/PROTOCOL_FROZEN"), encoding="utf-8").read())

print()
print("## G2 L1 and L2 on templates")
by_set = collections.defaultdict(set)
for t, hsh in zip(tpl, hashes):
    by_set[t["set"]].add(hsh)
dups = 0
for a, b in itertools.combinations(sorted(by_set), 2):
    k = len(by_set[a] & by_set[b])
    dups += k
    print(f"   L1 {a} & {b}: shared normalized hashes {k}")
check(f"L1 duplicates across sets = {dups} (limit 0; manifest authoring_result "
      f"{SM['leakage_checks']['L1_template_hash']['authoring_result']})", dups == 0)


def grams(s, n=4):
    w = s.split()
    return {tuple(w[i:i + n]) for i in range(len(w) - n + 1)}


best = (-1.0, None, None)
for t1, t2 in itertools.combinations(tpl, 2):
    if t1["set"] == t2["set"]:
        continue
    g1, g2 = grams(normalize(t1["text"])), grams(normalize(t2["text"]))
    u = g1 | g2
    j = len(g1 & g2) / len(u) if u else 0.0
    if j > best[0]:
        best = (j, t1["template_id"], t2["template_id"])
print(f"   L2 max Jaccard (word 4-grams, pairs from different sets) {best[0]:.4f} between {best[1]} and {best[2]}")
check(f"L2 max {best[0]:.4f} <= limit {SM['leakage_checks']['L2_template_ngram']['limit']} "
      f"(manifest authoring_result {SM['leakage_checks']['L2_template_ngram']['authoring_result']})",
      best[0] <= SM["leakage_checks"]["L2_template_ngram"]["limit"]
      and abs(best[0] - SM["leakage_checks"]["L2_template_ngram"]["authoring_result"]["max"]) < 1e-12)

print()
print("## G3 split structure in committed DEV records (n_dev_record.json and the 9 curve runs; no TEST)")
dev_tpl = {t["template_id"] for t in tpl if t["set"] == "DEV"}
pat = re.compile(r"^E1V1-([LU])-(capital|currency|founder|river)-(nat|rnd)-(\d\d)$")
sources = [("N", json.load(open(os.path.join(ROOT, "metrix/e1-v1/results/n_dev_record.json")))["units"])]
ref_ids = None
for m in "FLA":
    for s in (101, 202, 303):
        run = json.load(open(os.path.join(ROOT, f"metrix/e1-v1/results/runs/{m}-seed{s}.json")))
        sources.append((f"{m}-seed{s}@pass1", run["dose_points"][0]["units"]))
for name, u in sources:
    ids = [q["fact_id"] for q in u["qa"]]
    per = collections.Counter(ids)
    facts = set(ids)
    bad_id = [f for f in facts if not pat.match(f)]
    cls = collections.Counter(pat.match(f).group(1) for f in facts if pat.match(f))
    cells = collections.Counter((pat.match(f).group(2), pat.match(f).group(3), pat.match(f).group(1)) for f in facts if pat.match(f))
    seq_ok = all(sorted(int(pat.match(f).group(4)) for f in facts if pat.match(f) and (pat.match(f).group(2), pat.match(f).group(3), pat.match(f).group(1)) == c)
                 == list(range(1, n + 1)) for c, n in cells.items())
    tids = {q["template_id"] for q in u["qa"]}
    ncand = collections.Counter(len(q["scores"]) for q in u["qa"])
    ok = (len(facts) == 320 and cls == {"L": 240, "U": 80} and not bad_id and set(per.values()) == {2}
          and all(v == (30 if c[2] == "L" else 10) for c, v in cells.items()) and len(cells) == 16 and seq_ok
          and tids <= dev_tpl and ncand == {4: 640}
          and set(u["scores"]) == facts and set(u["scores_cb"]) == {f for f in facts if f.startswith("E1V1-L-")})
    if ref_ids is None:
        ref_ids = facts
    same = facts == ref_ids
    print(f"   {name}: facts {len(facts)} {dict(cls)}; cells {len(cells)} (relation x stratum x class); questions/fact {sorted(set(per.values()))}; "
          f"templates used {len(tids)} all DEV {tids <= dev_tpl}; candidates/question {dict(ncand)}; same fact set as N {same}")
    check(f"{name}: 240 learned + 80 unread, disjoint, 8 cells x (30 L + 10 U), 2 DEV questions per fact on DEV templates, 4 candidates", ok and same)
print("   L5 (fact_id part): learned and unread fact_id sets are disjoint by construction of the prefix; "
      "string-level L5 and candidate feasibility need facts.jsonl / candidates.json, which are not in the repository")

print()
print(f"PROBLEMS: {len(problems)}")
for p in problems:
    print("   ", p)
print("RESULT:", "OK" if not problems else "PROBLEMS FOUND")
