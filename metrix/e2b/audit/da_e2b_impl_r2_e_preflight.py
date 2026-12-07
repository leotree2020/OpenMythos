"""data-auditor, METRIX-E2B implementation work commit 1, round 2, item D7: the round-1 BLOCK re-checked.

D7a  (input set r2: the regenerated bundles) in a fresh clone of each of the three repositories (smoke, drill normal,
     drill st23_coarse_jump), results/preflight_record.json: preflight.runs.F and preflight.runs.A each hold exactly two
     checks after step 20, one coarse check (both batches) and one per-step check (the target batch, batch 1, of
     stage 1); every check records the values of the batches it scored and the Score of every scored fact (protocol
     12: every check's batches, values and Scores; protocol 14: the per-fact Scores of every check), and nothing else:
       - keys: coarse {check_kind, step, event_seconds, batches, acq1, acq2, scores}; per-step the same without acq2
         (only the target batch's key);
       - the Score facts are exactly the facts of the scored batches (smoke reduction: the facts N's DEV evaluation
         holds, in SPLIT_MANIFEST batch order), each Score k / (questions of the fact) in [0, 1];
       - each value is recomputed exactly (Fraction) as the mean of its batch's Scores;
       - the per-step check's batch-1 Scores equal the coarse check's batch-1 Scores (same step, same parameters, the
         same group computation under P1).
D7b  sensitivity check: every bundle-based check of this round (D1 / D2 da_e2b_impl_r2_a_termination.py, D3 / D4
     da_e2b_impl_r2_b_schedule.py, D5a / D5b da_e2b_impl_r2_c_data.py, D7a above) is run unchanged on the round-1
     bundles kept in metrix/e2b/reviews/tree-8e2790a14e1d/r1_evidence/ (lib input set r1; the round-1 smoke and drill
     work directories for the non-TEST data). Every mismatch and missing item is classified:
       P  the preflight checks (round 1: no Score; per-step check with "acq2": None)            -- changed in round 1
       N  the experiment name in the experiment records and the LABEL                          -- changed in round 1
       M  the experiment / message name in the designed-value and synthetic notes (synthetic.py) -- changed in round 1
       O  anything else (expected: none)
     D7b passes when P and N are both detected (the checks are sensitive to the round-1 defects) and O is empty.

Own code only (my da_e2b_impl_r2_* modules); standard library + git; no model weights; no TEST data (the drill
repositories' TEST stage is the synthetic one of the smoke test).

  python3 -B -I metrix/e2b/audit/da_e2b_impl_r2_e_preflight.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import da_e2b_impl_r2_lib as L  # noqa: E402

PF_KEYS = {"coarse": ["acq1", "acq2", "batches", "check_kind", "event_seconds", "scores", "step"],
           "fine": ["acq1", "batches", "check_kind", "event_seconds", "scores", "step"]}
PF_BATCHES = {"coarse": ["batch1", "batch2"], "fine": ["batch1"]}


def batches_of(n_dev, split_manifest):
    """Facts evaluated per batch (smoke reduction) from N's DEV per-question rows, in SPLIT_MANIFEST order; questions
    per fact."""
    seen = {}
    for r in n_dev["units"]["qa"]:
        seen[r["fact_id"]] = seen.get(r["fact_id"], 0) + 1
    return ({b: [f for f in split_manifest["batches"][b] if f in seen] for b in ("batch1", "batch2")}, seen)


def preflight_repo(C, name, SPLIT):
    """D7a on one repository of the current input set."""
    root = L.fresh_clone(name)
    f = L.clone_facts(root)
    print("  clone %s: HEAD %s ; commits %d ; status %r" % (root, f["head"], f["commits"], f["status"]))
    n_dev = L.load(root / "metrix/e2b/results/n_dev_record.json")
    B, qpf = batches_of(n_dev, SPLIT)
    print("  per batch (from N's DEV units): batch1 %d %s ; batch2 %d %s ; questions per fact %s" % (
        len(B["batch1"]), B["batch1"], len(B["batch2"]), B["batch2"], sorted(set(qpf.values()))))
    print("  expected Score counts: coarse %d (= %d + %d), per-step %d ; formal sizes 240 / 120" % (
        len(B["batch1"]) + len(B["batch2"]), len(B["batch1"]), len(B["batch2"]), len(B["batch1"])))
    pf = L.load(root / "metrix/e2b/results/preflight_record.json")["preflight"]
    C.group("D7a %s preflight checks" % name)
    C.eq("%s: preflight runs F and A" % name, ["A", "F"], sorted(pf["runs"]))
    for m in ("F", "A"):
        r = pf["runs"][m]
        C.eq("%s %s: checks = coarse at 20, per-step at 20" % (name, m),
             [(20, "coarse"), (20, "fine")], [(c.get("step"), c.get("check_kind")) for c in r["checks"]])
        by = {}
        for c in r["checks"]:
            kind = c.get("check_kind")
            by[kind] = c
            where = "%s %s step %s %s" % (name, m, c.get("step"), kind)
            want = PF_BATCHES.get(kind, [])
            print("  %s: keys %s ; batches %s ; acq1 %r acq2 %r ; Scores %s" % (
                where, sorted(c), c.get("batches"), c.get("acq1"), c.get("acq2", "(no key)"),
                c.get("scores", "(not recorded)")))
            C.eq("%s: keys" % where, PF_KEYS.get(kind), sorted(c))
            C.eq("%s: batches" % where, want, c.get("batches"))
            if "scores" not in c:
                C.miss("%s: per-fact Scores" % where, "not recorded; values %s not recomputable" % {
                    k: c.get(k) for k in ("acq1", "acq2") if k in c})
                continue
            sc = c["scores"]
            C.eq("%s: Score facts == facts of %s" % (where, "+".join(want)), sorted(x for b in want for x in B[b]),
                 sorted(sc))
            C.eq("%s: Score count" % where, sum(len(B[b]) for b in want), len(sc))
            C.ok("%s: every Score is k / (questions of the fact) in [0, 1]" % where,
                 all(x in qpf and 0 <= L.fr(v) <= 1 and (L.fr(v) * qpf[x]).denominator == 1 for x, v in sc.items()))
            for b in want:
                C.exact("%s: acq%s = mean of the %s Scores (exact)" % (where, b[-1], b), L.mean_over(sc, B[b]),
                        c.get("acq%s" % b[-1]))
        co, fi = by.get("coarse"), by.get("fine")
        if co and fi and "scores" in co and "scores" in fi:
            C.eq("%s %s step 20: per-step batch-1 Scores == coarse batch-1 Scores" % (name, m), fi["scores"],
                 {x: v for x, v in co["scores"].items() if x in set(B["batch1"])})
            C.exact("%s %s step 20: per-step acq1 == coarse acq1" % (name, m), L.fr(fi["acq1"]), co["acq1"])
        C.eq("%s %s: t_coarse / t_fine == the two checks' event seconds" % (name, m),
             (pf["t_coarse"][m], pf["t_fine"][m]), (co and co.get("event_seconds"), fi and fi.get("event_seconds")))


def d7a(SPLIT):
    C = L.Cmp("D7a (set %s)" % L.SET)
    for name in ("smoke", "normal", "st23_coarse_jump"):
        L.banner("D7a set %s: %s" % (L.SET, name))
        preflight_repo(C, name, SPLIT)
    return C


def classify(group, where, detail=""):
    g, w = group.lower(), (where + " " + detail)
    if "preflight" in g or "preflight" in w.lower():
        return "P"
    if g.startswith("a2k"):
        if "designed-value note" in w or "synthetic label" in w:
            return "M"
        return "N"
    return "O"


def main():
    ok = L.header("da_e2b_impl_r2_e_preflight.py (item D7)")
    SPLIT = L.frozen_json("SPLIT_MANIFEST.json")

    # ---------------------------------------------------------------- D7a on the regenerated bundles
    L.use_set("r2")
    L.banner("D7a preflight checks, input set r2 (regenerated bundles): %s" % {
        k: str(v.relative_to(L.REPO)) for k, v in L.BUNDLES.items()})
    Ca = d7a(SPLIT)
    ca, ma, sa = Ca.summary()
    good_a = ma == 0 and sa == 0

    # ---------------------------------------------------------------- D7b sensitivity on the round-1 bundles
    L.use_set("r1")
    L.banner("D7b sensitivity: this round's checks on the round-1 bundles (input set r1): %s" % {
        k: str(v.relative_to(L.REPO)) for k, v in L.BUNDLES.items()})
    sums = L.R1E / "SHA256SUMS.txt"
    for line in sums.read_text(encoding="utf-8").splitlines():
        if line.startswith("#") or not line.strip():
            continue
        h, rel = line.split()
        if rel.endswith(".bundle"):
            mine = L.sha256_file(L.R1E / rel)
            print("  %s sha256 %s ; SHA256SUMS.txt %s ; %s" % (rel, mine, h, "equal" if mine == h else "DIFFERENT"))
            rc, blob = L.sh(["git", "-C", str(L.REPO), "rev-parse", "%s:metrix/e2b/%s" % (L.TREE_R1, rel[2:])],
                            show=False)
            rc2, mine_blob = L.sh(["git", "-C", str(L.REPO), "hash-object", str(L.R1E / rel)], show=False)
            print("    == blob of %s in the round-1 tree %s: %s" % (rel[2:], L.TREE_R1[:8],
                                                                      blob.strip() == mine_blob.strip()))
    findings = []   # (check, set item, group, where, detail, kind)

    L.banner("D7b.1 D1 / D2 (termination check) on the round-1 drill bundles")
    import da_e2b_impl_r2_a_termination as A
    res_a = A.run_set()
    for name, (result, exp, d) in res_a.items():
        for g, w, det in d.C.mismatches:
            findings.append(("D1/D2", name, g, w, det, "mismatch"))
        for g, w, det in d.C.missing:
            findings.append(("D1/D2", name, g, w, det, "missing"))

    L.banner("D7b.2 D3 / D4 (check schedule, Score groups) on the round-1 bundles")
    import da_e2b_impl_r2_b_schedule as B
    B.run_all()
    for name, C in B.REPOS.items():
        for g, w, det in C.mismatches:
            findings.append(("D3/D4", name, g, w, det, "mismatch"))
        for g, w, det in C.missing:
            findings.append(("D3/D4", name, g, w, det, "missing"))

    L.banner("D7b.3 D5a / D5b (data hashes, no TEST file) on the round-1 bundles")
    import da_e2b_impl_r2_c_data as D
    Cd = L.Cmp("D5 (set r1)")
    D.run_set(Cd, with_code=False)
    Cd.summary()
    for g, w, det in Cd.mismatches:
        findings.append(("D5", "smoke/all", g, w, det, "mismatch"))
    for g, w, det in Cd.missing:
        findings.append(("D5", "smoke/all", g, w, det, "missing"))

    L.banner("D7b.4 D7a (preflight checks) on the round-1 bundles")
    Cp = d7a(SPLIT)
    Cp.summary()
    for g, w, det in Cp.mismatches:
        findings.append(("D7a", "-", g, w, det, "mismatch"))
    for g, w, det in Cp.missing:
        findings.append(("D7a", "-", g, w, det, "missing"))

    L.banner("D7b classification of everything the round-1 bundles fail")
    cats = {"P": [], "N": [], "M": [], "O": []}
    for x in findings:
        cats[classify(x[2], x[3], x[4])].append(x)
    label = {"P": "preflight checks (no Score; per-step check with acq2: None) -- changed in round 1",
             "N": "experiment name in the experiment records and the LABEL -- changed in round 1",
             "M": "experiment / message name in the designed-value and synthetic notes (synthetic.py) -- changed in "
                  "round 1",
             "O": "anything else"}
    for k in ("P", "N", "M", "O"):
        print("  [%s] %s: %d" % (k, label[k], len(cats[k])))
        for chk, item, g, w, det, kind in cats[k]:
            print("      %-6s %-17s %-8s [%s] %s%s" % (chk, item, kind, g, w, (": " + det) if det else ""))
    print("  round-1 drill results under this round's termination check: %s" % {
        n: (r, e) for n, (r, e, _) in res_a.items()})
    good_b = bool(cats["P"]) and bool(cats["N"]) and not cats["O"]
    L.use_set("r2")

    L.banner("D7 RESULT")
    print("  D7a (r2 bundles, preflight checks): compared %d, mismatches %d, missing %d: %s" % (
        ca, ma, sa, "一致" if good_a else "不一致"))
    print("  D7b (r1 bundles, sensitivity): P %d, N %d, M %d, O %d: %s" % (
        len(cats["P"]), len(cats["N"]), len(cats["M"]), len(cats["O"]),
        "only items changed in round 1 are reported (checks sensitive to the round-1 defects)" if good_b else
        "NOT as expected"))
    print("  repository HEAD / staged tree as expected: %s" % ok)
    print("RESULT D7: %s" % ("PASS" if good_a and good_b and ok else "BLOCK"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
