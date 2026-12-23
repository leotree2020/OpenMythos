"""SANDBOX：不是证据

SB1 acceptance item 2 (OWNER_MESSAGE.md part 三): the two batches of batches/sb1_batches.json against facts.jsonl.
Standalone: reads only the two JSON files with the standard library (no SB1 or v1b code).

  python metrix/sandbox/sb1/check_batches.py --facts DATA_DIR/facts.jsonl

Checks: each batch has 120 facts; the same stratum composition (natural, random) in both; no fact in both; the union
equals the set of the 240 learned facts of facts.jsonl; each list is in facts.jsonl order; each recorded sha256 is
sha256 of the canonical JSON of its list (json.dumps(sort_keys=True, ensure_ascii=False, separators=(',', ':'),
allow_nan=False), UTF-8). Prints every count; RESULT: PASS / FAIL; exit 0 only on PASS.
"""
import argparse
import collections
import hashlib
import json
import sys
from pathlib import Path

BATCHES = Path(__file__).resolve().parent / "batches" / "sb1_batches.json"


def canon_sha(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"),
                                     allow_nan=False).encode("utf-8")).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--facts", required=True)
    a = ap.parse_args()
    print("SANDBOX：不是证据")
    facts = [json.loads(line) for line in Path(a.facts).read_text(encoding="utf-8").splitlines() if line.strip()]
    rec = json.loads(BATCHES.read_text(encoding="utf-8"))
    print("facts.jsonl: %d facts; sha256 of the file %s" % (len(facts), hashlib.sha256(Path(a.facts).read_bytes()).hexdigest()))
    print("batches file %s: sha256 %s" % (BATCHES.name, hashlib.sha256(BATCHES.read_bytes()).hexdigest()))
    by_id = {f["fact_id"]: f for f in facts}
    learned = [f["fact_id"] for f in facts if f["exposure"] == "learned"]
    order = {fid: i for i, fid in enumerate(f["fact_id"] for f in facts)}
    b1, b2 = rec["batch1"]["fact_ids"], rec["batch2"]["fact_ids"]
    checks = []

    def check(name, ok, detail):
        checks.append(ok)
        print("%-58s %s  %s" % (name, "ok" if ok else "FAIL", detail))

    check("learned facts in facts.jsonl = 240", len(learned) == 240, len(learned))
    check("batch 1 has 120 facts", len(b1) == 120, len(b1))
    check("batch 2 has 120 facts", len(b2) == 120, len(b2))
    check("no duplicate inside batch 1 / batch 2", len(set(b1)) == len(b1) and len(set(b2)) == len(b2),
          (len(set(b1)), len(set(b2))))
    check("every listed id is a fact of facts.jsonl", all(i in by_id for i in b1 + b2),
          sum(1 for i in b1 + b2 if i not in by_id))
    comp = {}
    for name, ids in (("batch1", b1), ("batch2", b2)):
        comp[name] = dict(sorted(collections.Counter(by_id[i]["stratum"] for i in ids if i in by_id).items()))
        print("  %s by stratum %s; by relation %s; by exposure %s" % (
            name, json.dumps(comp[name]),
            json.dumps(dict(sorted(collections.Counter(by_id[i]["relation"] for i in ids if i in by_id).items()))),
            json.dumps(dict(collections.Counter(by_id[i]["exposure"] for i in ids if i in by_id)))))
    check("same stratum composition in both batches", comp["batch1"] == comp["batch2"], comp)
    check("batches are disjoint", not set(b1) & set(b2), len(set(b1) & set(b2)))
    check("union = the 240 learned facts", set(b1) | set(b2) == set(learned), len(set(b1) | set(b2)))
    check("each list in facts.jsonl order", b1 == sorted(b1, key=order.get) and b2 == sorted(b2, key=order.get), "")
    for name, ids in (("batch1", b1), ("batch2", b2)):
        got = canon_sha(ids)
        check("%s sha256 = recorded" % name, got == rec[name]["sha256"], got)
    got = canon_sha(facts)
    check("facts content sha256 = recorded", got == rec["facts_content_sha256"], got)
    nat = [f["fact_id"] for f in facts if f["exposure"] == "learned" and f["stratum"] == "natural"]
    rnd = [f["fact_id"] for f in facts if f["exposure"] == "learned" and f["stratum"] == "random"]
    alt_ok = set(b1) == set(nat[0::2]) | set(rnd[0::2]) and set(b2) == set(nat[1::2]) | set(rnd[1::2])
    check("alternation within each stratum (1st -> batch 1)", alt_ok, "")
    ok = all(checks)
    print("RESULT: %s (%d checks)" % ("PASS" if ok else "FAIL", len(checks)))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
