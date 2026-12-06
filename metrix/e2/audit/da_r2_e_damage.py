"""data-auditor round 2, item E': protocol 4.2 after the revision. (1) the pool positions and sizes from the row
prefixes of eval_sets.jsonl (no test-split row decoded or parsed); (2) the arithmetic of the new sentence
"TEST 池余 10 行: v1b 在某个领域排除的窗口数与 E2 TEST 自身的排除数之和超过 10 时, E2 TEST 才可能不足 30, ST10",
checked by exhaustive enumeration of the placements; (3) the 4.2 numbers of the staged protocol and DAMAGE_MANIFEST
vs my round-1 item-E counts (da_r1_e_damage_stdout.txt) and vs a fresh D2 DEV recomputation (MMLU validation only;
the test parquet is not present and never opened).
Run from the repository root:
  /tmp/claude-0/s/640774189447/scratchpad/venv/bin/python -B metrix/e2/audit/da_r2_e_damage.py
"""
import json
import re
from collections import Counter

import da_r2_common as C
from da_r2_common import L

K = C.Checker("protocol/manifest")


def section(text, start, end):
    i = text.index(start)
    return text[i:text.index(end, i)]


def main():
    proto = C.blob(C.NEW, "metrix/e2/METRIX_E2_PROTOCOL.md").decode("utf-8")
    proto_old = C.blob(C.OLD, "metrix/e2/METRIX_E2_PROTOCOL.md").decode("utf-8")
    dam = json.loads(C.blob(C.NEW, "metrix/e2/DAMAGE_MANIFEST.json"))
    s42 = section(proto, "### 4.2", "## 5.")
    s42_old = section(proto_old, "### 4.2", "## 5.")

    # ------------------------------------------------------------------------- E'1 positions from row prefixes
    print("== E'1. eval_sets.jsonl rows by row prefix only (v1 section 0 regex); no test row decoded")
    idx = L.eval_sets_index()
    K.cmp("lines whose prefix does not match", sum(1 for _, dom, _, _ in idx if dom is None), 0)
    cnt = Counter((dom, sp) for _, dom, sp, _ in idx)
    print("  rows by (domain, split):", dict(sorted(cnt.items())))
    dev_pool = dam["d1"]["dev"]["pool_positions"]
    test_pool = dam["d1"]["test"]["pool_positions"]
    for dom in L.DOMAINS:
        ntest = cnt[(dom, "test")]
        used = set(range(0, 25)) | set(range(25, 125))     # Pilot TEST 0-24; v1b TEST 25-124 when v1b excluded nothing
        free = [p for p in range(ntest) if p not in used]
        tp = set(range(test_pool[0], test_pool[1] + 1))
        dp = set(range(dev_pool[0], dev_pool[1] + 1))
        ok = (cnt[(dom, "dev")], ntest, len(free), free[0], free[-1], len(tp), len(dp)) == (100, 200, 75, 125, 199, 40, 35) \
            and not (tp & dp) and (tp | dp) == set(free)
        if not ok:
            K.fails.append("positions " + dom)
        print(f"  {dom:<9} dev {cnt[(dom, 'dev')]}, test {ntest}; free test rows {len(free)} ({free[0]}-{free[-1]}); "
              f"TEST pool {min(tp)}-{max(tp)} ({len(tp)}), DEV pool {min(dp)}-{max(dp)} ({len(dp)}); disjoint {not (tp & dp)}; "
              f"pools == free rows {(tp | dp) == set(free)}  {'ok' if ok else 'DIFF'}")
    K.cmp("DAMAGE_MANIFEST d1.test.pool_positions", test_pool, [125, 164])
    K.cmp("DAMAGE_MANIFEST d1.dev.pool_positions", dev_pool, [165, 199])
    K.cmp("DAMAGE_MANIFEST pool rows per domain (TEST, DEV)",
          (dam["d1"]["test"]["pool_rows_per_domain"], dam["d1"]["dev"]["pool_rows_per_domain"]), (40, 35))
    K.cmp("DAMAGE_MANIFEST windows per domain (TEST, DEV)", (dam["d1"]["test"]["per_domain"], dam["d1"]["dev"]["per_domain"]), (30, 30))

    # ------------------------------------------------------------------------- E'2 the protocol text
    print("\n== E'2. the numbers written in protocol 4.2 (staged tree)")
    pats = {
        "free rows": r"其余 (\d+) 行\(第 (\d+)–(\d+) 行\)",
        "DEV pool": r"E2 DEV 池 = 第 (\d+)–(\d+) 行\(每个领域 (\d+) 行\)",
        "TEST pool": r"E2 TEST 池 = 第 (\d+)–(\d+) 行\(每个领域 (\d+) 行\)",
        "Pilot TEST rows": r"第 (\d+)–(\d+) 行为 Pilot TEST",
        "v1b TEST rows": r"没有排除时即第 (\d+)–(\d+) 行",
        "per-domain take": r"每个领域 DEV、TEST 各取 (\d+)",
        "slack": r"TEST 池留 (\d+) 行、DEV 池留 (\d+) 行的余量",
        "new sentence": r"TEST 池余 (\d+) 行:v1b 在某个领域排除的窗口数与 E2 TEST 自身的排除数之和超过 (\d+) 时,E2 TEST 才可能不足 (\d+),ST10",
    }
    got = {}
    for k, p in pats.items():
        m = re.search(p, s42)
        got[k] = tuple(int(x) for x in m.groups()) if m else None
        print(f"  {k:<16} {m.group(0) if m else 'NOT FOUND'}")
    K.cmp("free rows (count, first, last)", got["free rows"], (75, 125, 199))
    K.cmp("DEV pool (first, last, size)", got["DEV pool"], (165, 199, 35))
    K.cmp("TEST pool (first, last, size)", got["TEST pool"], (125, 164, 40))
    K.cmp("Pilot TEST rows", got["Pilot TEST rows"], (0, 24))
    K.cmp("v1b TEST rows without exclusion", got["v1b TEST rows"], (25, 124))
    K.cmp("windows per domain", got["per-domain take"], (30,))
    K.cmp("slack (TEST, DEV) = pool - 30", got["slack"], (40 - 30, 35 - 30))
    K.cmp("new sentence (slack, threshold, need)", got["new sentence"], (10, 10, 30))
    K.cmp("old '15' sentence gone from 4.2", "超过 15 个窗口" in s42, False)
    print("  (round-1 text, for reference:", re.search(r"\(v1b 每个领域排除超过 \d+ 个窗口时 E2 TEST 才可能不足\)", s42_old).group(0), ")")

    # ------------------------------------------------------------------------- E'3 exhaustive arithmetic
    print("\n== E'3. the new sentence by exhaustive enumeration (one domain)")
    # Model, from 4.2: v1b TEST scans test rows 25, 26, ... and keeps the first 100 windows; with x exclusions its
    # last scanned row is 124 + x. Of the x excluded rows, k lie at positions >= 125 (0 <= k <= min(x, span)), so the
    # rows used by v1b inside the E2 TEST pool are u = |[125, min(124 + x, 164)]| minus the excluded ones there.
    # E2 TEST scans the pool, drops the v1b rows and then e rows of its own exclusions (L8, L6, equal windows);
    # available = 40 - u - e. Claim: available < 30 only if x + e > 10; and x + e = 11 can give 29 (tight).
    viol, tight, cases = [], [], 0
    for x in range(0, 76):
        last = 124 + x
        span = max(0, min(last, 164) - 125 + 1)             # pool rows inside v1b's scanned range
        for k in range(0, min(x, span) + 1):                  # v1b-excluded rows inside the pool part of the span
            u = span - k
            for e in range(0, 40 - u + 1):
                cases += 1
                avail = 40 - u - e
                if avail < 30 and not (x + e > 10):
                    viol.append((x, k, e, avail))
                if x + e == 11 and avail == 29:
                    tight.append((x, k, e))
    print(f"  cases enumerated {cases}; x in 0..75, k (v1b exclusions at rows >= 125) in 0..min(x, span), e (E2 own exclusions)")
    K.cmp("cases with E2 TEST short of 30 although x + e <= 10", viol, [])
    print(f"  cases with x + e = 11 and exactly 29 left (the bound is tight): {len(tight)}, e.g. {tight[:3]}")
    K.cmp("the threshold 10 is attained (some x + e = 11 gives 29)", len(tight) > 0, True)
    K.cmp("smallest x reaching the E2 DEV pool (row 165): 124 + x >= 165", next(x for x in range(76) if 124 + x >= 165), 41)
    dev_short = [e for e in range(0, 36) if 35 - e < 30]
    K.cmp("DEV pool: own exclusions above which DEV is short (ST1)", dev_short[0] - 1, 5)

    # ------------------------------------------------------------------------- E'4 counts vs round 1, afresh
    print("\n== E'4. 4.2 / DAMAGE_MANIFEST counts vs my round-1 item E and a fresh D2 DEV recomputation")
    r1 = open(f"{C.REPO}/metrix/e2/audit/da_r1_e_damage_stdout.txt", encoding="utf-8").read()
    for frag in ("validation rows                                                1531  == Executor/manifest",
                 "V1 DEV rows (my regenerated v1b d2_dev, sha f40c146a...)       800  == Executor/manifest",
                 "free rows                                                      731  == Executor/manifest",
                 "eligible after all exclusions                                  729  == Executor/manifest",
                 "E2 d2_dev items                                                700  == Executor/manifest",
                 "last order position used (manifest value read as 1-based)      1465  == Executor/manifest",
                 "977d45060e284a561d8e76dc75c326f1e8df31e9e9b216238264f5037ffc659a  == Executor/manifest",
                 "D2 TEST rows (frozen v1 manifest footer count)                 14042  == Executor/manifest",
                 "D2 TEST free rows upper bound (14042 - 800 v1b TEST)           13242  == Executor/manifest"):
        K.cmp("round-1 line present: " + frag[:44].strip(), frag in r1, True)
    d = L.build_all(verbose=lambda *a, **k: None)
    tm, _ = L.templates()
    v1_d2, _, _ = L.build_d2_dev_v1(d["anchor"], L.strings_of(d["v1"]))
    r = C.build_e2_d2_dev(d["e2"], d["anchor"], v1_d2)
    a = dam["d2"]["dev"]["authoring"]
    K.cmp("validation rows", r["validation_rows"], a["validation_rows"])
    K.cmp("V1 DEV rows", r["v1_dev_rows"], a["v1_dev_rows"])
    K.cmp("free rows", r["free_rows"], a["free_rows"])
    print("  sequential exclusions over the whole shuffled order:", r["exclusions"])
    K.cmp("exclusions among free rows (non-zero)", {k: v for k, v in r["exclusions"].items() if k != "skip_v1_dev_row" and v},
          a["exclusions_among_free_rows"])
    K.cmp("eligible", r["eligible"], a["eligible_after_all_exclusions"])
    K.cmp("items", len(r["items"]), dam["d2"]["dev"]["items"])
    K.cmp("last shuffled position used (1-based)", r["last_position_1based"], a["e2_dev_last_order_position_used"])
    K.cmp("E2 d2_dev.jsonl canonical sha256", L.canonical_sha_jsonl(r["items"]), dam["d2"]["dev"]["reference_canonical_sha256"])
    K.cmp("D2 TEST free rows upper bound", 14042 - 800, dam["d2"]["test"]["free_rows_upper_bound"])
    # the same numbers in the protocol's 4.2 table
    tbl = {"1,531 行": "1531", "可用 731 行": "731", "排除 2 题": "2", "合格 729": "729", "取 700": "700", "第 1,465 位": "1465",
           "14,042 行": "14042", "可用至多 13,242 行": "13242", "977d45060e284a561d8e76dc75c326f1e8df31e9e9b216238264f5037ffc659a": "sha",
           "余 31 行用于排除": "731 - 700", "L6 0,L8 0": "0, 0"}
    for frag, meaning in tbl.items():
        K.cmp(f"protocol 4.2 contains '{frag}' ({meaning})", frag in s42, True)
    K.cmp("731 - 700 = 31", 731 - 700, 31)
    K.result("E'")


if __name__ == "__main__":
    main()
