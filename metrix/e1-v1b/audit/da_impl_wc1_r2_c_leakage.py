"""Part C (protocol section 3 = v1 section 3, L1-L8; SPLIT_MANIFEST.json leakage_checks): the DEV parts of L1-L8
recomputed by the auditor on the smoke <work>/data (step 1 of the smoke), compared leaf by leaf with the smoke
repository's results/step1_record.json 'leakage' and with the v1 formal run's metrix/e1-v1/results/step1_record.json.
The implementation is the auditor's own E1-V1 stage-A program (metrix/e1-v1/audit/ia_3_leakage.py and ia_lib.py,
written by the data-auditor), copied here and pointed at the smoke data; the Pilot strings for L7 are the smoke's
pilot_facts.jsonl after its content hash is checked against the frozen value (406c8801...).
No TEST file exists or is read; the TEST parts of L3a-L5, L6, L8 are not computed (protocol 10 step 10 only).
data-auditor; independent; standard library only (the decode check of L6 / L8 texts is da_impl_wc1_r2_c2_decode.py)."""
import itertools
import json
import os
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from da_impl_wc1_r2_lib import (ROOT, FREEZE, V1B, SMOKE_WORK, git_blob, sha, canon, read_jsonl, header, Tally,  # noqa
                                clone_dirs, repo_json)

header("da_impl_wc1_r2_c_leakage.py")
T = Tally()
SM = json.loads(git_blob(FREEZE, V1B + "/SPLIT_MANIFEST.json"))
DM = json.loads(git_blob(FREEZE, V1B + "/DATA_MANIFEST.json"))
LC = SM["leakage_checks"]
D = SMOKE_WORK + "/data"


def word_ngrams(text, n):
    w = text.split()
    return {tuple(w[i:i + n]) for i in range(len(w) - n + 1)}


def id_ngrams(ids, n):
    return {tuple(ids[i:i + n]) for i in range(len(ids) - n + 1)}


ALNUM = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789")


def whole_word_hits_lower(text, strings):
    low = text.lower()
    hits = []
    for s in strings:
        sl = s.lower()
        start = 0
        while True:
            i = low.find(sl, start)
            if i < 0:
                break
            j = i + len(sl)
            if (i == 0 or text[i - 1] not in ALNUM) and (j == len(text) or text[j] not in ALNUM):
                hits.append(s)
                break
            start = i + 1
    return hits


def l8_patterns(strings):
    return [(s, re.compile(r"(?<![A-Za-z0-9])" + re.escape(s) + r"(?![A-Za-z0-9])", re.IGNORECASE)) for s in strings]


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
    lows = [t.lower() for t in texts]
    found = {}
    for s in strings:
        n = sum(t.count(s.lower()) for t in lows)
        if n:
            found[s] = n
    return found


print("== C0. inputs (smoke <work>/data = %s)" % D)
facts = read_jsonl(D + "/facts.jsonl")
train_F, train_S, train_Y = (read_jsonl(D + "/%s.jsonl" % n) for n in ("train_F", "train_S", "train_Y"))
dev_qa = read_jsonl(D + "/dev_qa.jsonl")
anchor = read_jsonl(D + "/anchor_text.jsonl")
gdev = read_jsonl(D + "/general_dev.jsonl")
d2dev = read_jsonl(D + "/d2_dev.jsonl")
pilot = read_jsonl(D + "/pilot_facts.jsonl")
print("  facts %d, train_F %d, train_S %d, train_Y %d, dev_qa %d, anchor %d, general_dev %d, d2_dev %d, pilot facts %d"
      % (len(facts), len(train_F), len(train_S), len(train_Y), len(dev_qa), len(anchor), len(gdev), len(d2dev), len(pilot)))
T.eq("pilot_facts content hash == frozen pilot_facts_canonical_sha256", sha(canon(pilot)),
     DM["name_generation"]["preseed"]["pilot_facts_canonical_sha256"], width=80)
T.eq("facts content hash == frozen expected_facts_canonical_sha256", sha(canon(facts)),
     DM["name_generation"]["expected_facts_canonical_sha256"], width=80)
corpora = {"train_F": [r["text"] for r in train_F], "train_S": [r["text"] for r in train_S],
           "train_Y": [r["text"] for r in train_Y], "anchor_text": [r["text"] for r in anchor]}
mine = {}
print()

# L1
sets = {}
for t in SM["templates"]:
    h = sha(normalize(t["text"]).encode("utf-8"))
    sets.setdefault(t["set"], []).append((t["template_id"], h, normalize(t["text"])))
shared = []
for a, b in itertools.combinations(sorted(sets), 2):
    shared += sorted({h for _, h, _ in sets[a]} & {h for _, h, _ in sets[b]})
mine["L1"] = {"value": len(shared), "limit": LC["L1_template_hash"]["limit"], "detail.shared_hashes": shared}
print("L1: template sets %s; shared normalized_sha256 across sets %d" % ({k: len(v) for k, v in sets.items()}, len(shared)))

# L2
pairs = []
flat = [(s, tid, txt) for s, v in sets.items() for tid, _, txt in v]
for (s1, t1, x1), (s2, t2, x2) in itertools.combinations(flat, 2):
    if s1 == s2:
        continue
    g1, g2 = word_ngrams(x1, 4), word_ngrams(x2, 4)
    u = g1 | g2
    pairs.append((len(g1 & g2) / len(u) if u else 0.0, t1, t2))
mx = max(p[0] for p in pairs)
at_max = sorted({tuple(sorted((t1, t2))) for j, t1, t2 in pairs if j == mx})
mine["L2"] = {"value": mx, "limit": LC["L2_template_ngram"]["limit"], "detail.n": 4}
print("L2: %d cross-set pairs; max word-4-gram Jaccard %r at %s" % (len(pairs), mx, at_max))

# L3a, L3b
unread = [f for f in facts if f["exposure"] == "unread"]
learned = [f for f in facts if f["exposure"] == "learned"]
us = [f["entity"] for f in unread] + [f["answer"] for f in unread]
l3a = {n: count_ci(us, t) for n, t in corpora.items()}
mine["L3a"] = {"value": sum(sum(v.values()) for v in l3a.values()), "limit": LC["L3a_unread_fact"]["limit"],
               "detail.strings": len(us), "detail.found": {k: v for k, v in l3a.items() if v},
               "detail.corpora": sorted(corpora)}
la = [f["answer"] for f in learned]
l3b = count_ci(la, corpora["anchor_text"])
mine["L3b"] = {"value": sum(l3b.values()), "limit": LC["L3b_learned_answer_in_anchor"]["limit"],
               "detail.strings": len(la), "detail.found": l3b}
sanity = count_ci([f["entity"] for f in learned], corpora["train_F"])
print("L3a: %d unread strings, occurrences %s; L3b: %d learned answers in anchor_text: %s; non-vacuity (report only): "
      "learned entities found in train_F by the same counter %d of %d" % (len(us), {k: sum(v.values()) for k, v in l3a.items()},
                                                                          len(la), sum(l3b.values()), len(sanity), len(learned)))
# L4 (DEV)
qs = [q["question"] for q in dev_qa]
l4 = {n: sum(sum(t.count(q) for t in texts) for q in qs) for n, texts in corpora.items()}
mine["L4"] = {"value": sum(l4.values()), "limit": LC["L4_question_text"]["limit"], "detail.questions": len(qs),
              "detail.part": "DEV", "detail.found": {k: v for k, v in l4.items() if v}, "detail.corpora": sorted(corpora)}
print("L4: %d DEV questions verbatim in the corpora %s" % (len(qs), l4))
# L5
lid, uid = {f["fact_id"] for f in learned}, {f["fact_id"] for f in unread}
strings = [f["entity"] for f in facts] + [f["answer"] for f in facts]
mine["L5"] = {"value": len(lid & uid) + len(strings) - len(set(strings)), "limit": LC["L5_identity"]["limit"],
              "detail.learned": len(lid), "detail.unread": len(uid), "detail.fact_id_overlap": len(lid & uid),
              "detail.strings": len(strings), "detail.duplicate_strings": len(strings) - len(set(strings))}
print("L5: learned %d, unread %d, overlap %d, strings %d, duplicates %d (case-insensitive duplicates, report only: %d)" % (
    len(lid), len(uid), len(lid & uid), len(strings), len(strings) - len(set(strings)),
    len(strings) - len({s.lower() for s in strings})))
# L6 (DEV)
a13, a13ids = set(), set()
for x in anchor:
    a13 |= word_ngrams(x["text"], 13)
    a13ids |= id_ngrams(x["ids"], 13)
d1_13, d1_ids13, d1_units = set(), set(), []
for w in gdev:
    g = word_ngrams(w["text"], 13)
    d1_13 |= g
    d1_ids13 |= id_ngrams(w["ids"], 13)
    if g & a13:
        d1_units.append(w["doc_id"])
d2_13, d2_units = set(), []
for it in d2dev:
    g = word_ngrams(it["prompt"], 13)
    d2_13 |= g
    if g & a13:
        d2_units.append(it["item"])
mine["L6"] = {"value": {"D1": len(a13 & d1_13), "D2": len(a13 & d2_13)}, "limit": LC["L6_anchor_ngram"]["limit"]
              if "L6_anchor_ngram" in LC else None,
              "detail.D1.units": len(gdev), "detail.D2.units": len(d2dev), "detail.anchor_documents": len(anchor),
              "detail.n": 13, "detail.D1.report_only_token_id_ngrams": len(a13ids & d1_ids13),
              "detail.files": ["general_dev.jsonl", "d2_dev.jsonl"]}
print("L6: anchor word 13-grams %d (token-id %d); D1 DEV %d windows, shared %d (windows %d), token-id shared %d (report "
      "only); D2 DEV %d prompts, shared %d (prompts %d)" % (len(a13), len(a13ids), len(gdev), len(a13 & d1_13),
                                                           len(d1_units), len(a13ids & d1_ids13), len(d2dev),
                                                           len(a13 & d2_13), len(d2_units)))
for n in (8, 6):
    an = set()
    for x in anchor:
        an |= word_ngrams(x["text"], n)
    print("  sensitivity (auditor only): word %d-grams shared with anchor: D1 windows %d, D2 prompts %d" % (
        n, sum(bool(word_ngrams(w["text"], n) & an) for w in gdev), sum(bool(word_ngrams(i["prompt"], n) & an) for i in d2dev)))
# L7
ps = [(f["stratum"], f["entity"]) for f in pilot] + [(f["stratum"], f["answer"]) for f in pilot]
plow = {s.lower() for _, s in ps}
vs = [(f["stratum"], f["entity"]) for f in facts] + [(f["stratum"], f["answer"]) for f in facts]
a_hits = [s for _, s in vs if s.lower() in plow]
b_hits = [s for st, s in vs if any(pst == st and reject_if(st, s, p) for pst, p in ps)]
c_hits = sorted({f["fact_id"] for f in facts} & {f["fact_id"] for f in pilot})
mine["L7"] = {"value": len(a_hits) + len(b_hits) + len(c_hits), "limit": LC["L7_pilot_disjoint"]["limit"],
              "detail.a": len(a_hits), "detail.b": len(b_hits), "detail.c": len(c_hits),
              "detail.a_strings": a_hits, "detail.b_strings": b_hits, "detail.c_fact_ids": c_hits,
              "detail.pilot_strings": len(ps)}
print("L7: Pilot strings %d; (a) %d (b) %d (c) %d" % (len(ps), len(a_hits), len(b_hits), len(c_hits)))
# L8 (DEV)
v1str = [s for _, s in vs]
pats = l8_patterns(v1str)
d1h = sorted({w["doc_id"] for w in gdev if (len(w["text"].lower()) == len(w["text"]) and whole_word_hits_lower(w["text"], v1str))
              or any(p.search(w["text"]) for _, p in pats)})
d2h = sorted({i["item"] for i in d2dev if (len(i["prompt"].lower()) == len(i["prompt"]) and whole_word_hits_lower(i["prompt"], v1str))
              or any(p.search(i["prompt"]) for _, p in pats)})
mine["L8"] = {"value": {"D1": len(d1h), "D2": len(d2h)}, "limit": LC["L8_fictional_strings_in_damage_sets"]["limit"]
              if "L8_fictional_strings_in_damage_sets" in LC else None,
              "detail.strings": len(v1str), "detail.D1.units": len(gdev), "detail.D2.units": len(d2dev),
              "detail.D1.units_hit": d1h, "detail.D2.units_hit": d2h, "detail.files": ["general_dev.jsonl", "d2_dev.jsonl"]}
sub1 = sum(any(s.lower() in w["text"].lower() for s in v1str) for w in gdev)
sub2 = sum(any(s.lower() in i["prompt"].lower() for s in v1str) for i in d2dev)
print("L8: %d V1 strings; DEV units hit D1 %d, D2 %d; non-vacuity (report only): plain case-insensitive substring "
      "without the boundary rule D1 %d, D2 %d" % (len(v1str), len(d1h), len(d2h), sub1, sub2))
print("  leakage_checks keys of SPLIT_MANIFEST.json: %s" % sorted(LC))
print()


def get(rec, dotted):
    x = rec
    for k in dotted.split("."):
        x = x[k]
    return x


d = clone_dirs()
smoke = repo_json(d["smoke"], V1B + "/results/step1_record.json")["leakage"]
v1 = json.load(open(os.path.join(ROOT, "metrix/e1-v1/results/step1_record.json"), encoding="utf-8"))["leakage"]
for lab, rep in (("smoke results/step1_record.json", smoke), ("v1 metrix/e1-v1/results/step1_record.json", v1)):
    print("== C1. auditor vs %s (part %s, result %s, frozen_commit %s)" % (lab, rep["part"], rep["result"], rep["frozen_commit"]))
    c = rep["checks"]
    T.eq("checks present: L1 L2 L3a L3b L4 L5 L6 L7 L8", sorted(c), sorted(mine), width=60)
    for k in sorted(mine):
        for f, v in mine[k].items():
            if f == "limit" and v is None:
                continue
            try:
                theirs = get(c[k], f)
            except KeyError:
                theirs = "<absent>"
            T.eq("%s %s" % (k, f), v, theirs, width=60)
        T.eq("%s within_limit" % k, c[k]["within_limit"], (mine[k]["value"] <= c[k]["limit"]) if not isinstance(
            mine[k]["value"], dict) else all(x <= c[k]["limit"] for x in mine[k]["value"].values()), width=60)
    T.true("L2 reported pair is one of the auditor's max pairs %s" % (at_max,),
           tuple(sorted(c["L2"]["detail"]["pair"])) in at_max, width=60)
    T.eq("part / result", (rep["part"], rep["result"]), ("dev", "PASS"), width=60)
    print()
T.eq("smoke step1 'leakage' == v1 step1 'leakage' except frozen_commit (whole object)",
     {k: v for k, v in smoke.items() if k != "frozen_commit"}, {k: v for k, v in v1.items() if k != "frozen_commit"}, width=80)
T.eq("smoke frozen_commit / v1 frozen_commit", (smoke["frozen_commit"], v1["frozen_commit"]),
     (FREEZE, "9a19e70e1bc16130368caa00bd1bf6fbc126bc8c"), width=80)
over = [k for k in mine if (max(mine[k]["value"].values()) if isinstance(mine[k]["value"], dict) else mine[k]["value"])
        > smoke["checks"][k]["limit"]]
T.eq("auditor: checks over their limit", over, [], width=80)
T.summary("PART C")
