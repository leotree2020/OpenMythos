# Item 2 (data-auditor, E1-V1 IMPLEMENTATION stage A, round 2): the DEV parts of L1-L8 recomputed on the
# Executor's new generation directory gen3 and compared item by item with gen3/leakage_report.json.
# Part A runs the auditor's round-1 implementation (ia_3_leakage.py, ia_lib.py) UNCHANGED (their sha256 are
# checked against the round-1 run log); only its three path constants are redirected: the data directory to gen3,
# the report to gen3/leakage_report.json, the Pilot facts to the auditor's own round-1 regeneration, and the Qwen
# tokenizer to the auditor's own round-1 download (tokenizer files only; no model weights exist there).
# Part B compares every leaf of gen3/leakage_report.json (not only the 25 values of part A) with values the
# auditor computes here, so that no field of the report is left unchecked.
# No TEST file exists or is read; the TEST parts of L3a-L5, L6, L8 are not computed (section 10 step 10 only).
import importlib
import itertools
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from ia_r2_lib import (GEN3, GEN1, MINE, R1_INPUTS, SCRATCH, frozen_json, pf_text, pf_freeze_commit, sha,  # noqa: E402
                       round1_script_shas, git, TREE_R2)
from ia_lib import sha_file, read_jsonl, word_ngrams, id_ngrams, sha_bytes  # noqa: E402

problems = []


def leaves(obj, path=()):
    if isinstance(obj, dict) and obj:
        for k in sorted(obj):
            yield from leaves(obj[k], path + (k,))
    else:
        yield path, obj


def main():
    print(f"git index tree {git('write-tree', text=True).strip()} (review object {TREE_R2})")
    # ---------------------------------------------------------------- the round-1 implementation is unchanged
    rec = round1_script_shas()
    print("== the auditor's round-1 implementation, sha256 now vs the round-1 run log")
    for name in ("ia_lib.py", "ia_3_leakage.py"):
        now = sha_file(os.path.join(HERE, name))
        ok = now == rec.get(name)
        print(f"  {name:16s} now {now}  round 1 {rec.get(name)}  -> {'same' if ok else 'CHANGED'}")
        if not ok:
            problems.append("changed " + name)
    for path in (os.path.join(GEN3, "leakage_report.json"), os.path.join(GEN1, "leakage_report.json"),
                 os.path.join(SCRATCH, "leakage_report_round1.json")):
        print(f"  {path}: sha256 {sha_file(path)}")
    print("  (gen1/leakage_report.json is the report the auditor compared with in round 1)")

    import ia_lib
    ia_lib.INPUTS = R1_INPUTS
    L = importlib.import_module("ia_3_leakage")
    L.D = GEN3
    L.EXEC_GEN = GEN3
    L.GEN = MINE
    print(f"\n== part A: ia_3_leakage.main() with D = {L.D}, report = {L.EXEC_GEN}/leakage_report.json, "
          f"Pilot facts = {L.GEN}/pilot_facts.jsonl, tokenizer = {ia_lib.INPUTS}/qwen\n")
    sys.stdout.flush()
    try:
        L.main()
        rc = 0
    except SystemExit as e:
        rc = e.code
    print(f"\n== part A exit code {rc}")
    if rc != 0:
        problems.append("part A")

    # ---------------------------------------------------------------- part B: every leaf of the report
    SM = frozen_json("SPLIT_MANIFEST.json")
    LC = SM["leakage_checks"]
    D = GEN3
    facts = read_jsonl(os.path.join(D, "facts.jsonl"))
    corpora = {n: [r["text"] for r in read_jsonl(os.path.join(D, n + ".jsonl"))]
               for n in ("train_F", "train_S", "train_Y", "anchor_text")}
    anchor = read_jsonl(os.path.join(D, "anchor_text.jsonl"))
    gdev = read_jsonl(os.path.join(D, "general_dev.jsonl"))
    d2dev = read_jsonl(os.path.join(D, "d2_dev.jsonl"))
    dev_qa = read_jsonl(os.path.join(D, "dev_qa.jsonl"))
    pilot = read_jsonl(os.path.join(MINE, "pilot_facts.jsonl"))
    exp = {}

    def put(path, v):
        exp[tuple(path.split("/"))] = v

    keys = {"L1": "L1_template_hash", "L2": "L2_template_ngram", "L3a": "L3a_unread_fact",
            "L3b": "L3b_learned_answer_in_anchor", "L4": "L4_question_text", "L5": "L5_identity",
            "L6": "L6_anchor_ngram", "L7": "L7_pilot_disjoint", "L8": "L8_fictional_strings_in_damage_sets"}
    n2 = int(re.search(r"word (\d+)-gram", LC["L2_template_ngram"]["rule"]).group(1))
    n6 = int(re.search(r"word (\d+)-grams", LC["L6_anchor_ngram"]["rule"]).group(1))
    n8 = int(re.search(r"one of the (\d+) V1 strings", LC["L8_fictional_strings_in_damage_sets"]["rule"]).group(1))
    corp_names = re.findall(r"\w+", LC["L4_question_text"]["corpora"].replace(" and ", ", "))
    print(f"\n== part B: rule parameters read from SPLIT_MANIFEST (freeze commit): L2 n {n2}, L6 n {n6}, L8 strings {n8}, "
          f"L4 corpora {corp_names}")
    values = {}
    # L1
    sets = {}
    for t in SM["templates"]:
        sets.setdefault(t["set"], []).append((t["template_id"], sha_bytes(L.normalize(t["text"]).encode("utf-8")),
                                              L.normalize(t["text"])))
    by_hash = {}
    for s, v in sets.items():
        for _, h, _ in v:
            by_hash.setdefault(h, set()).add(s)
    shared = sorted(h for h, s in by_hash.items() if len(s) > 1)
    values["L1"] = len(shared)
    put("checks/L1/detail/shared_hashes", shared)
    # L2
    flat = [(s, tid, txt) for s, v in sets.items() for tid, _, txt in v]
    pairs = []
    for (s1, t1, x1), (s2, t2, x2) in itertools.combinations(flat, 2):
        if s1 != s2:
            g1, g2 = word_ngrams(x1, n2), word_ngrams(x2, n2)
            pairs.append((len(g1 & g2) / len(g1 | g2) if (g1 and g2) else 0.0, t1, t2))
    mx = max(p[0] for p in pairs)
    at_max = [[t1, t2] for j, t1, t2 in pairs if j == mx]
    values["L2"] = mx
    put("checks/L2/detail/n", n2)
    put("checks/L2/detail/pair", at_max[0] if len(at_max) == 1 else ("one of", at_max))
    # L3a, L3b
    unread = [f for f in facts if f["exposure"] == "unread"]
    learned = [f for f in facts if f["exposure"] == "learned"]
    unread_strings = [f["entity"] for f in unread] + [f["answer"] for f in unread]
    found3a = {n: L.count_ci(unread_strings, corpora[n]) for n in corp_names}
    found3a = {k: v for k, v in found3a.items() if v}
    values["L3a"] = sum(sum(v.values()) for v in found3a.values())
    put("checks/L3a/detail/corpora", sorted(corp_names))
    put("checks/L3a/detail/found", found3a)
    put("checks/L3a/detail/strings", len(unread_strings))
    la = [f["answer"] for f in learned]
    f3b = L.count_ci(la, corpora["anchor_text"])
    values["L3b"] = sum(f3b.values())
    put("checks/L3b/detail/found", {"anchor_text": f3b} if f3b else {})
    put("checks/L3b/detail/strings", len(la))
    # L4 (DEV)
    qs = [q["question"] for q in dev_qa]
    found4 = {}
    for n in corp_names:
        d = {q: sum(t.count(q) for t in corpora[n]) for q in qs}
        d = {q: k for q, k in d.items() if k}
        if d:
            found4[n] = d
    values["L4"] = sum(sum(v.values()) for v in found4.values())
    put("checks/L4/detail/corpora", sorted(corp_names))
    put("checks/L4/detail/found", found4)
    put("checks/L4/detail/part", "DEV")
    put("checks/L4/detail/questions", len(qs))
    # L5
    lid, uid = {f["fact_id"] for f in learned}, {f["fact_id"] for f in unread}
    strings = [f["entity"] for f in facts] + [f["answer"] for f in facts]
    values["L5"] = len(lid & uid) + len(strings) - len(set(strings))
    for k, v in (("duplicate_strings", len(strings) - len(set(strings))), ("fact_id_overlap", len(lid & uid)),
                 ("learned", len(lid)), ("strings", len(strings)), ("unread", len(uid))):
        put("checks/L5/detail/" + k, v)
    # L6 (DEV)
    a_w = set().union(*(word_ngrams(d["text"], n6) for d in anchor))
    a_i = set().union(*(id_ngrams(d["ids"], n6) for d in anchor))
    s1 = a_w & set().union(*(word_ngrams(w["text"], n6) for w in gdev))
    s2 = a_w & set().union(*(word_ngrams(x["prompt"], n6) for x in d2dev))
    s1i = a_i & set().union(*(id_ngrams(w["ids"], n6) for w in gdev))
    values["L6"] = {"D1": len(s1), "D2": len(s2)}
    put("checks/L6/detail/D1/examples", [list(g) for g in sorted(s1)[:5]])
    put("checks/L6/detail/D1/report_only_token_id_ngrams", len(s1i))
    put("checks/L6/detail/D1/units", len(gdev))
    put("checks/L6/detail/D2/examples", [list(g) for g in sorted(s2)[:5]])
    put("checks/L6/detail/D2/units", len(d2dev))
    put("checks/L6/detail/anchor_documents", len(anchor))
    put("checks/L6/detail/files", ["general_dev.jsonl", "d2_dev.jsonl"])
    put("checks/L6/detail/n", n6)
    # L7
    pst = [(f["stratum"], f["entity"]) for f in pilot] + [(f["stratum"], f["answer"]) for f in pilot]
    plow = {s.lower() for _, s in pst}
    v1s = [(f["stratum"], s) for f in facts for s in (f["entity"], f["answer"])]
    a_hits = [s for _, s in v1s if s.lower() in plow]
    b_hits = [s for st, s in v1s if any(ps == st and L.reject_if(st, s, p) for ps, p in pst)]
    c_hits = sorted({f["fact_id"] for f in facts} & {f["fact_id"] for f in pilot})
    values["L7"] = len(a_hits) + len(b_hits) + len(c_hits)
    for k, v in (("a", len(a_hits)), ("a_strings", a_hits[:10]), ("b", len(b_hits)), ("b_strings", b_hits[:10]),
                 ("c", len(c_hits)), ("c_fact_ids", c_hits[:10]), ("pilot_strings", len(pst))):
        put("checks/L7/detail/" + k, v)
    # L8 (DEV)
    v1_strings = [s for _, s in v1s]
    pats = L.l8_patterns(v1_strings)
    h1 = [i for i, w in enumerate(gdev) if L.whole_word_hits_regex(w["text"], pats)]
    h2 = [i for i, x in enumerate(d2dev) if L.whole_word_hits_regex(x["prompt"], pats)]
    values["L8"] = {"D1": len(h1), "D2": len(h2)}
    put("checks/L8/detail/D1/units", len(gdev))
    put("checks/L8/detail/D1/units_hit", h1[:10])
    put("checks/L8/detail/D2/units", len(d2dev))
    put("checks/L8/detail/D2/units_hit", h2[:10])
    put("checks/L8/detail/files", ["general_dev.jsonl", "d2_dev.jsonl"])
    put("checks/L8/detail/strings", len(v1_strings))
    # value, limit, within_limit; part, result, frozen_commit
    allok = True
    for c, k in keys.items():
        lim = LC[k]["limit"]
        v = values[c]
        ok = all(x <= lim for x in v.values()) if isinstance(v, dict) else v <= lim
        allok &= ok
        if isinstance(v, dict):
            for dk, dv in v.items():
                put(f"checks/{c}/value/{dk}", dv)
        else:
            put(f"checks/{c}/value", v)
        put(f"checks/{c}/limit", lim)
        put(f"checks/{c}/within_limit", ok)
    put("part", "dev")
    put("result", "PASS" if allok else "FAIL")
    put("frozen_commit", pf_freeze_commit(pf_text()))

    with open(os.path.join(GEN3, "leakage_report.json"), encoding="utf-8") as f:
        rep = json.load(f)
    got = dict(leaves(rep))
    print(f"  report leaves {len(got)}; auditor values {len(exp)}")
    diff = 0
    for path in sorted(set(got) | set(exp)):
        mine = exp.get(path, "<not computed by the auditor>")
        theirs = got.get(path, "<absent from the report>")
        if isinstance(mine, tuple) and mine and mine[0] == "one of":
            same = theirs in mine[1]
        else:
            same = json.dumps(mine, sort_keys=True) == json.dumps(theirs, sort_keys=True)
        diff += not same
        print(f"  {'/'.join(path):45s} auditor {json.dumps(mine, ensure_ascii=False)[:60]:24s} "
              f"Executor {json.dumps(theirs, ensure_ascii=False)[:60]:24s} {'same' if same else 'DIFFERENT'}")
    print(f"  part B differences: {diff}")
    if diff:
        problems.append("part B")
    print(f"\nRESULT: {'PASS' if not problems else 'FAIL'}; problems: {problems}")
    sys.exit(0 if not problems else 1)


if __name__ == "__main__":
    main()
