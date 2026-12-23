"""data-auditor, implementation work commit 1, round 2 (staged tree 6675008b on HEAD 98d254d0), item C: RAG retrieval.

Protocol 8 (RAG), written from the text:
  library = all 240 rows of train_F.jsonl (both batches), library index = row number;
  words(x) = set of maximal [0-9a-z]+ runs of x.lower();
  score(q, d) = |words(q) & words(d)|; sort by score descending, then library index ascending; take the first 4
  (no score floor; unread questions also get 4).
Checks
 C1. For each drill (normal first; declined and no_forgetting as well) the retrieval lists of
     results/rag_dev_record.json ("retrieval" and "units.retrieval") are recomputed from the drill's own
     <work>/data/train_F.jsonl and dev_qa.jsonl and compared exactly; the record's "rule" is compared with the text.
 C2. All 640 DEV questions: own training sentence at rank 1 / within the top 4 for the 480 learned questions;
     number of questions with a tie at rank 4 (score of rank 4 = score of rank 5) -- protocol 8 authoring values
     480 / 480 / 618.
 C1b. (round 2) The RAG summary's new field "missing" (and "facts"): my count = facts of the evaluated lists
     without a Score, where the evaluated set is the smoke reduction (first eval_units facts of each exposure x
     stratum group of facts.jsonl; eval_units from the clone's smoke report, 2 for declined whose clone has none) and
     a fact has a Score iff it has at least one per-question unit in units.qa; also reported against the full lists
     (120 / 120 / 80) for reference.
 C3. The library contains no DEV-QA or TEST-QA material (how this is judged is printed with the checks):
     library = train_F rows only (canonical sha256 = frozen reference); every row uses its relation's TRAIN template
     and the fact is learned; no library sentence matches any DEV or TEST template pattern (template text with {E}
     and {A} replaced by ".+"; only the frozen template texts are used, no TEST question is generated); no DEV
     question equals or occurs inside a library sentence; no entity or answer string of the 80 unread facts occurs
     in the library (whole word, case-insensitive); the library holds no question mark and no candidate list.

My own code only; no Executor code imported, called or copied. Standard library; CPU only; no model, no tokenizer;
no TEST data. Run:
  /usr/bin/env python3 -I -B /home/user/OpenMythos/metrix/e2/audit/da_impl_r2_c_rag.py
"""
import json
import os
import platform
import re
import socket
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import da_impl_r2_lib as L  # noqa: E402  (data-auditor's own library)

DRILLS = ["normal", "declined", "no_forgetting"]
DW = "/tmp/claude-0/s/126974184287/scratchpad/drills_r2"
CLONES = L.WORK + "/clones"
WORD = re.compile(r"[0-9a-z]+")
FAILS = []
N = [0]


def cmp(label, got, want, width=92):
    N[0] += 1
    ok = got == want
    if not ok:
        FAILS.append(label)
    g = got if len(str(got)) < 100 else str(got)[:100] + "..."
    print(f"  {label:<{width}} {g}  {'== expected' if ok else 'MISMATCH; expected: ' + str(want)[:300]}")
    return ok


def words(x):
    return set(WORD.findall(x.lower()))


def rank(q, lib_words):
    sc = [(-len(words(q) & w), i) for i, w in enumerate(lib_words)]
    sc.sort()
    return [i for _, i in sc], [-s for s, _ in sc]


def jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(x) for x in f]


def main():
    print("data-auditor impl r2 item C (RAG retrieval); host", socket.gethostname(), "; python", platform.python_version(),
          "; standard library, CPU only; no model, no tokenizer, no TEST data")
    print("repository HEAD", L.git(L.REPO, "rev-parse", "HEAD").decode().strip(), "; staged tree", L.staged_tree(L.REPO))
    dm = L.load(os.path.join(L.REPO, "metrix/e2/DATA_MANIFEST.json"))
    v1b_sm = json.loads(L.git(L.REPO, "show", L.V1B_FREEZE + ":metrix/e1-v1b/SPLIT_MANIFEST.json"))
    tm = v1b_sm["templates"]
    for name in DRILLS:
        print("\n== C1. %s: results/rag_dev_record.json retrieval recomputed from %s/%s/data" % (name, DW, name))
        lib = jsonl(os.path.join(DW, name, "data", "train_F.jsonl"))
        dev = jsonl(os.path.join(DW, name, "data", "dev_qa.jsonl"))
        facts = jsonl(os.path.join(DW, name, "data", "facts.jsonl"))
        lw = [words(r["text"]) for r in lib]
        q = {(r["fact_id"], r["template_id"]): r["question"] for r in dev}
        rec = L.load(os.path.join(CLONES, name, "metrix", "e2", "results", "rag_dev_record.json"))
        cmp("rule", rec["rule"], {"library": "train_F.jsonl (240 rows)", "top_k": 4, "words": "[0-9a-z]+"})
        cmp("library rows (train_F.jsonl)", len(lib), 240)
        cmp("units.retrieval = retrieval", rec["units"]["retrieval"], rec["retrieval"])
        bad = 0
        for r in rec["retrieval"]:
            key = (r["fact_id"], r["template_id"])
            top, sc = rank(q[key], lw)
            mine = top[:4]
            ok = mine == r["library"]
            bad += not ok
            print("    %-22s %-15s scores %-14s recomputed %-18s record %-18s %s" % (
                key[0], key[1], sc[:5], mine, r["library"], "equal" if ok else "MISMATCH"))
        cmp("%s: questions in the record / not equal to the recomputed top 4" % name, (len(rec["retrieval"]), bad),
            (len(rec["retrieval"]), 0))
        qa_keys = [(u["fact_id"], u["template_id"]) for u in rec["units"]["qa"]]
        cmp("units.qa questions = retrieval questions (same order)", qa_keys,
            [(r["fact_id"], r["template_id"]) for r in rec["retrieval"]])
        # ---------------------------------------------------------------- C1b missing
        smoke = os.path.join(CLONES, name, "metrix", "e2", "smoke", "smoke_report.json")
        eu = L.load(smoke)["eval_units"] if os.path.exists(smoke) else 2
        seen, ev = {}, []
        for f in facts:
            g = (f["exposure"], f["stratum"])
            if seen.get(g, 0) < eu:
                seen[g] = seen.get(g, 0) + 1
                ev.append(f["fact_id"])
        sm = L.load(os.path.join(CLONES, name, "metrix", "e2", "SPLIT_MANIFEST.json"))["batches"]
        scored = {u["fact_id"] for u in rec["units"]["qa"]}
        lists = {"batch1": [f for f in sm["batch1"] if f in ev], "batch2": [f for f in sm["batch2"] if f in ev],
                 "unread": [f for f in ev if f.startswith("E2-U-")]}
        mine_m = {k: len([f for f in v if f not in scored]) for k, v in lists.items()}
        mine_f = {k: len([f for f in v if f in scored]) for k, v in lists.items()}
        full = {"batch1": len([f for f in sm["batch1"] if f not in scored]),
                "batch2": len([f for f in sm["batch2"] if f not in scored]),
                "unread": len([f["fact_id"] for f in facts if f["exposure"] == "unread" and f["fact_id"] not in scored])}
        print("  eval_units %s (%s); evaluated facts %d; scored facts %d" % (
            eu, "clone smoke report" if os.path.exists(smoke) else "drill command --eval-units", len(ev), len(scored)))
        cmp("%s: scored facts = evaluated set (no fact of the evaluated set without a Score)" % name, sorted(scored), sorted(ev))
        cmp("%s: summary.facts (my count)" % name, mine_f, rec["summary"]["facts"])
        cmp("%s: summary.missing (my count: evaluated lists without a Score)" % name, mine_m, rec["summary"].get("missing"))
        print("  for reference: facts of the full lists (120 / 120 / 80) without a Score %s = the smoke reduction (the "
              "record's missing counts against the evaluated lists, its facts + missing = %s)" % (
                  full, {k: mine_f[k] + mine_m[k] for k in mine_f}))

        if name != "normal":
            continue
        # ---------------------------------------------------------------- C2 all 640
        print("\n== C2. all 640 DEV questions (normal's data; identical in all drills, item B)")
        row_of = {r["fact_id"]: i for i, r in enumerate(lib)}
        learned = [k for k in q if k[0] in row_of]
        r1 = in4 = ties = 0
        for k, text in q.items():
            top, sc = rank(text, lw)
            if k[0] in row_of:
                r1 += top[0] == row_of[k[0]]
                in4 += row_of[k[0]] in top[:4]
            ties += sc[3] == sc[4]
        cmp("learned DEV questions", len(learned), 480)
        cmp("own training sentence at rank 1", r1, 480)
        cmp("own training sentence within the top 4", in4, 480)
        cmp("questions with a tie at rank 4 (score rank 4 = score rank 5; decided by library index)", ties, 618)

        # ---------------------------------------------------------------- C3 library content
        print("\n== C3. library content: no DEV-QA or TEST-QA material")
        print("  judged by: (a) the library is exactly train_F.jsonl (canonical sha256 = frozen reference) and the RAG")
        print("  record names train_F.jsonl as the library; (b) each row is its relation's TRAIN template filled with a")
        print("  learned fact; (c) no row matches a DEV or TEST template pattern (frozen template texts, {E}/{A} -> .+);")
        print("  (d) no DEV question text is equal to or contained in a row; (e) no unread fact's entity or answer occurs")
        print("  in a row; (f) no row has a '?' or a candidate list. TEST questions themselves are not generated (E2 has no")
        print("  test_qa.jsonl before the Owner's approval; item E) and are never needed: (b)-(c) cover every TEST template.")
        canon = L.sha_bytes("".join(L.canon(r) + "\n" for r in lib).encode("utf-8"))
        cmp("(a) library canonical sha256 = DATA_MANIFEST files.train_F.jsonl reference", canon,
            dm["files"]["train_F.jsonl"]["reference_canonical_sha256"])
        fb = {f["fact_id"]: f for f in facts}
        train_t = {t["relation"]: t for t in tm if t["set"] == "TRAIN"}
        okb = all(fb[r["fact_id"]]["exposure"] == "learned" and r["template_id"] == train_t[fb[r["fact_id"]]["relation"]]["template_id"]
                  and r["text"] == train_t[fb[r["fact_id"]]["relation"]]["text"].replace("{E}", fb[r["fact_id"]]["entity"]).replace("{A}", fb[r["fact_id"]]["answer"])
                  for r in lib)
        cmp("(b) every row = TRAIN template of its relation filled with a learned fact", okb, True)
        pats = []
        for t in tm:
            if t["set"] in ("DEV", "TEST"):
                p = re.escape(t["text"]).replace(re.escape("{E}"), ".+").replace(re.escape("{A}"), ".+")
                pats.append((t["template_id"], re.compile("^" + p + "$", re.IGNORECASE)))
        print("  DEV / TEST template patterns:", len(pats), "(", sum(1 for t in tm if t["set"] == "DEV"), "DEV,",
              sum(1 for t in tm if t["set"] == "TEST"), "TEST )")
        hits = [(i, tid) for i, r in enumerate(lib) for tid, p in pats if p.search(r["text"])]
        cmp("(c) library rows matching a DEV or TEST template pattern", hits, [])
        dq = list(q.values())
        hit_d = [(i, x) for i, r in enumerate(lib) for x in dq if x == r["text"] or x in r["text"]]
        cmp("(d) DEV questions equal to / contained in a library row", hit_d, [])
        un = [s.lower() for f in facts if f["exposure"] == "unread" for s in (f["entity"], f["answer"])]
        hit_u = []
        for i, r in enumerate(lib):
            t = r["text"].lower()
            for s in un:
                if re.search(r"(?<![0-9a-z])" + re.escape(s) + r"(?![0-9a-z])", t):
                    hit_u.append((i, s))
        cmp("(e) unread entity/answer strings (160) found in the library", (len(un), hit_u), (160, []))
        cmp("(f) rows with '?' or '[' / candidate lists", [i for i, r in enumerate(lib) if "?" in r["text"] or "[" in r["text"]], [])

    print("\n  comparisons", N[0], "; mismatches", len(FAILS))
    print("\nITEM C RESULT:", "ALL EQUAL" if not FAILS else "MISMATCHES: " + "; ".join(FAILS))


if __name__ == "__main__":
    main()
