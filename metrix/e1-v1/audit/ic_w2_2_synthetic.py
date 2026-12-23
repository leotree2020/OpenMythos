#!/usr/bin/env python3
"""data-auditor, stage C second work commit, round 1, item 2: the designed run of protocol 6.4-6.8 and 9.3-9.4
(smoke/synthetic_gate_m.json of the drill clone: inputs -> outputs).

Uses only the data-auditor's own module audit/termination_check.py (bracket, save rule, interpolation, bootstraps, Gate M,
words); nothing of the Executor's code is imported, called or copied. From `inputs` (DEV acquisitions per dose point,
DEV / TEST per-unit damages d and e per dose point, TEST acquisitions per dose point, N's per-unit D1 NLL and D2
correctness) every value of `outputs` is recomputed: iso brackets and weights, comparability, the checkpoints saved by
6.7, the TEST checkpoint list, the noise baseline and margins, DEV Gate M, Acq_TEST and the match (6.5), TEST Gate M with
D2 qualified and with D2_NOT_QUALIFIED, the primary comparisons and the word lists. The synthetic state_sha256 values are
made-up labels: only their consistency between iso, saved_checkpoints and test_checkpoints is checked.
Usage: ic_w2_2_synthetic.py <clone root>
"""
import json
import os
import sys
from fractions import Fraction

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import termination_check as T   # noqa: E402  (the data-auditor's own module)


def main(root):
    C = T.Checker()
    rel = "smoke/synthetic_gate_m.json"
    path = os.path.join(root, "metrix/e1-v1", rel)
    rec = json.load(open(path, encoding="utf-8"))
    dose = json.load(open(os.path.join(root, "metrix/e1-v1/DOSE_SPACE.json"), encoding="utf-8"))
    dm = json.load(open(os.path.join(root, "metrix/e1-v1/DATA_MANIFEST.json"), encoding="utf-8"))
    boot_seed = dm["seeds"]["BOOTSTRAP_SEED"]
    seeds = dose["seeds"]["training_seeds"]
    ladder = dose["dose"]["ladder_passes"]
    d0_index = ladder.index(dose["dose"]["d0_passes"]) + 1
    inp, out = rec["inputs"], rec["outputs"]
    print("designed run:", path)
    print("label:", rec.get("label"), "| synthetic:", rec.get("synthetic"))
    print("cases stated by the record:")
    for k, v in rec.get("cases", {}).items():
        print("   %s: %s" % (k, v))
    acq = {m: {s: [Fraction(x) for x in inp["acquisitions"][m][str(s)]] for s in seeds} for m in "FLA"}
    print("\nDEV acquisitions per dose point (inputs):")
    for m in "FLA":
        for s in seeds:
            print("   %s-seed%d: %s" % (m, s, " ".join(str(x) for x in acq[m][s])))

    # ---------------------------------------------------------------- 6.7 saved checkpoints
    paths = set()
    saved = {}
    for m in "FLA":
        for s in seeds:
            rn = "%s-seed%d" % (m, s)
            sr = T.save_reasons(acq[m][s])
            exp = []
            for j in range(1, 11):
                reasons = ["6.7 t=%s" % t for t in sr[j - 1]]
                if m == "F" and j == d0_index:
                    reasons.append("always: F at d0")
                if reasons:
                    exp.append({"dose_index": j, "pass": ladder[j - 1], "reasons": reasons})
            saved[rn] = {e["dose_index"] for e in exp}
            C.check("6.7 saved", rec, rel, ["outputs", "saved_checkpoints", rn], exp)
    hashes = {rn: {c["dose_index"]: c["state_sha256"] for c in out["saved_checkpoints"][rn]} for rn in out["saved_checkpoints"]}

    # ---------------------------------------------------------------- 6.4 iso
    iso_struct, iso_exp = {}, {}
    for m in "FLA":
        iso_struct[m], iso_exp[m] = {}, {}
        for t in T.TARGETS:
            sd, ok, ww, lo, hi = {}, True, {}, {}, {}
            for s in seeds:
                a = acq[m][s]
                st, js, reason = T.bracket(a, t)
                if st == "BRACKETED":
                    w = (t - a[js - 2]) / (a[js - 1] - a[js - 2])
                    rn = "%s-seed%d" % (m, s)
                    sd[str(s)] = {"j_star": js, "status": "BRACKETED", "reason": None, "w": w, "w_float": float(w),
                                  "lo": {"acq": a[js - 2], "dose_index": js - 1, "passes": ladder[js - 2],
                                         "state_sha256": hashes[rn].get(js - 1, "<not saved>")},
                                  "hi": {"acq": a[js - 1], "dose_index": js, "passes": ladder[js - 1],
                                         "state_sha256": hashes[rn].get(js, "<not saved>")}}
                    ww[s], lo[s], hi[s] = w, js - 1, js
                    paths.add("bracketed")
                    if w == 1:
                        paths.add("w = 1 (a_hi = t exactly)")
                    if a[js - 1] - a[js - 2] > T.TAU_DEV:
                        paths.add("bracket whose jump a_hi - a_lo exceeds tau_DEV with both ends within tau_DEV of t: "
                                  "BRACKETED (%s-seed%d t=%s: %s -> %s)" % (m, s, T.tstr(t), a[js - 2], a[js - 1]))
                    if a[js - 2] == t - Fraction("0.10") or a[js - 1] == t + Fraction("0.10"):
                        paths.add("bracket end exactly at t -/+ tau_DEV")
                    later = [j for j in range(js + 1, 11) if a[j - 2] < t <= a[j - 1]]
                    if later:
                        paths.add("non-monotone curve crossing t again later: the first crossing j* used")
                    C.leaf("6.7 completeness", "%s t=%s: both bracket ends saved by 6.7" % (rn, t), True,
                           (js - 1) in saved[rn] and js in saved[rn])
                else:
                    ok = False
                    sd[str(s)] = {"status": "NOT_REACHED", "reason": reason, "j_star": None}
                    paths.add({"first dose point already >= t": "first dose point already >= t: NOT_REACHED",
                               "never crossed t from below": "never crossed t from below: NOT_REACHED",
                               "tau_DEV": "tau_DEV exceeded: NOT_REACHED"}[reason])
                    if reason == "tau_DEV":
                        sd[str(s)].pop("reason")
                        sd[str(s)].pop("j_star")
            if not ok and any(v["status"] == "BRACKETED" for v in sd.values()):
                paths.add("method NOT_REACHED by one seed while others are bracketed (6.4 rule 4)")
            cst = "COMPARABLE" if ok else "NOT_REACHED"
            iso_struct[m][t] = {"status": cst, "w": ww, "lo": lo, "hi": hi}
            iso_exp[m][T.tstr(t)] = {"status": cst, "seeds": sd}
    for m in "FLA":
        for s in seeds:
            a = acq[m][s]
            if any(a[j] < a[j - 1] for j in range(1, len(a))):
                paths.add("non-monotone curve (%s-seed%d)" % (m, s))
    C.check("6.4 iso", rec, rel, ["outputs", "iso"], iso_exp)

    # ---------------------------------------------------------------- 6.8 TEST checkpoint list
    tc = []
    for m in "FLA":
        for t in T.TARGETS:
            if iso_struct[m][t]["status"] != "COMPARABLE":
                continue
            for s in seeds:
                rn = "%s-seed%d" % (m, s)
                for j in (iso_struct[m][t]["lo"][s], iso_struct[m][t]["hi"][s]):
                    if (rn, j) not in [(x["run"], x["dose_index"]) for x in tc]:
                        tc.append({"run": rn, "dose_index": j, "method": m, "seed": s, "passes": ladder[j - 1],
                                   "state_sha256": hashes[rn].get(j, "<not saved>")})
    key = lambda x: (x["run"], x["dose_index"])
    C.leaf("6.8 test_checkpoints", "TEST checkpoint list (as a set of (run, dose index) with method, seed, passes, hash)",
           json.dumps(sorted(tc, key=key), sort_keys=True), json.dumps(sorted(out["test_checkpoints"], key=key), sort_keys=True))
    C.leaf("6.8 test_checkpoints", "TEST checkpoint list has no duplicate (run, dose index)", len(out["test_checkpoints"]),
           len({key(x) for x in out["test_checkpoints"]}))
    C.note_cover(rel, ("outputs", "test_checkpoints"))
    for rn_, lst in out["saved_checkpoints"].items():    # synthetic labels: consistency with iso and test_checkpoints only
        for i in range(len(lst)):
            C.note_cover(rel, ("outputs", "saved_checkpoints", rn_, i, "state_sha256"))
    dup_h = {}
    for x in out["test_checkpoints"]:
        dup_h.setdefault(x["state_sha256"], []).append("%s@%d" % key(x))
    shared = {h: v for h, v in dup_h.items() if len(v) > 1}
    print("\nTEST checkpoints: %d (expected %d); synthetic hashes shared by more than one (run, dose index): %d groups"
          % (len(out["test_checkpoints"]), len(tc), len(shared)))
    for h, v in sorted(shared.items()):
        print("   %s... -> %s" % (h[:12], ", ".join(v)))

    # ---------------------------------------------------------------- noise baseline, margins
    nu = inp["n_units"]
    by = {d: [] for d in T.DOMAINS}
    for w in nu["d1"]:
        by[w["domain"]].append(w["nll"])
    noise = {}
    for mtr in ("D1-all", "D1-diff", "D1-same"):
        r, sd_ = T.boot_d1(by, T.METRIC_DOMAINS[mtr], boot_seed, "N:DEV:%s:level" % mtr)
        noise[mtr] = {"level": r["point"], "sigma_N": sd_, "m": 2.0 * sd_, "purpose": r["purpose"], "replicates": T.B_REPLICATES}
    r, sd_ = T.boot_d2([int(bool(x["correct"])) for x in nu["d2"]], boot_seed, "N:DEV:D2:level")
    noise["D2"] = {"level": r["point"], "sigma_N": sd_, "m": 2.0 * sd_, "purpose": r["purpose"], "replicates": T.B_REPLICATES}
    C.check("noise / margins", rec, rel, ["outputs", "noise_baseline"], noise)
    margins = {k: v["m"] for k, v in noise.items()}
    C.check("noise / margins", rec, rel, ["outputs", "margins"], margins)
    C.leaf("noise / margins", "domains_of equals the domains of n_units d1", [w["domain"] for w in nu["d1"]], inp["domains_of"])

    def units_at(split):
        src = inp["dev_units"] if split == "DEV" else inp["test_units"]

        def f(X, s, j):
            u = src[X][str(s)][str(j)]
            d = {dd: [] for dd in T.DOMAINS}
            for v, dd in zip(u["d"], inp["domains_of"]):
                d[dd].append(v)
            return {"d": d, "e": u["e"]}
        return f
    n_d1 = len(inp["domains_of"])

    # ---------------------------------------------------------------- DEV Gate M
    dev = T.gate_m("DEV", iso_struct, units_at("DEV"), seeds, boot_seed, margins, True, n_d1_units=n_d1)
    C.check("9.3-9.4 DEV", rec, rel, ["outputs", "dev_comparisons"], dev)

    # ---------------------------------------------------------------- 6.5 Acq_TEST and match
    tacq = {m: {s: {int(j): Fraction(v) for j, v in inp["test_acquisitions"][m][str(s)].items()} for s in seeds} for m in "FLA"}
    acq_test, match = {}, {}
    for m in "FLA":
        for t in T.TARGETS:
            if iso_struct[m][t]["status"] != "COMPARABLE":
                continue
            st = iso_struct[m][t]
            acq_test["%s:%s" % (m, T.tstr(t))] = sum((1 - st["w"][s]) * tacq[m][s][st["lo"][s]] + st["w"][s] * tacq[m][s][st["hi"][s]]
                                                      for s in seeds) / len(seeds)
    for k, v in acq_test.items():
        m, t = k.split(":")
        if m == "F":
            match[k] = None
        elif "F:" + t in acq_test:
            match[k] = "MATCH_FAILED" if abs(v - acq_test["F:" + t]) > T.TAU_TEST else "MATCHED"
            paths.add(match[k])
            if abs(v - acq_test["F:" + t]) == T.TAU_TEST:
                paths.add("|Acq_TEST difference| = tau_TEST exactly")
    C.check("6.5 match", rec, rel, ["outputs", "test_match"], {k: {"acq_test": v, "status": match[k]} for k, v in acq_test.items()})
    C.leaf("6.5 match", "test_match keys (comparable (method, t))", sorted(acq_test), sorted(out["test_match"]))
    print("\nAcq_TEST and match (recomputed):")
    for k, v in sorted(acq_test.items()):
        print("   %s: Acq_TEST %s (%.4f), %s" % (k, v, float(v), match[k]))

    # ---------------------------------------------------------------- TEST Gate M (D2 qualified / not qualified)
    tst = T.gate_m("TEST", iso_struct, units_at("TEST"), seeds, boot_seed, margins, True, match=match, n_d1_units=n_d1)
    C.check("9.3-9.4 TEST", rec, rel, ["outputs", "test_comparisons"], tst)
    tnq = T.gate_m("TEST", iso_struct, units_at("TEST"), seeds, boot_seed, margins, False, match=match, n_d1_units=n_d1)
    C.check("9.3-9.4 TEST D2_NOT_QUALIFIED", rec, rel, ["outputs", "test_comparisons_d2_not_qualified"], tnq)
    prim = {k: v for k, v in tst["comparisons"].items() if v.get("primary")}
    C.check("9.4 primary / final", rec, rel, ["outputs", "final"], {"final_status": "NOT_TESTED", "label": T.SMOKE_LABEL,
                                                                   "note": T.SMOKE_NOTE, "primary": prim})
    C.leaf("9.4 primary / final", "primary family = TEST, t 0.80, D1-diff, L-F and A-F", sorted(prim),
           ["A-F:TEST:D1-diff:0.80", "L-F:TEST:D1-diff:0.80"])

    # ---------------------------------------------------------------- words
    words = {}
    for part, suffix in ((dev, ""), (tst, ""), (tnq, " (D2_NOT_QUALIFIED run)")):
        for k, v in part["comparisons"].items():
            if v["status"] in ("NOT_REACHED", "MATCH_FAILED"):
                cat = v["status"]
            elif v["word"] is not None:
                cat = v["word"]
            else:
                cat = "no word: " + v["no_word_reason"]
            words.setdefault(cat, []).append(k + suffix)
    for cat, lst in words.items():
        C.leaf("words", "words[%s] (as a set)" % cat, sorted(lst), sorted(out["words"].get(cat, [])))
    C.leaf("words", "word categories", sorted(words), sorted(out["words"]))
    C.note_cover(rel, ("outputs", "words"))
    for w in ("superior", "non-inferior", "inferior", "inconclusive"):
        if words.get(w):
            paths.add("word %s" % w)
    for k in words:
        if k.startswith("no word"):
            paths.add(k)
    for part in (dev, tst, tnq):
        for k, v in part["comparisons"].items():
            if v.get("primary"):
                paths.add("primary comparison with 97.5% CI (per seed and seed-average)")

    # ---------------------------------------------------------------- report
    print("\ncomparisons by category (items / mismatches):")
    for cat in sorted(C.by_cat):
        print("   %-32s %6d / %d" % (cat, C.by_cat[cat][0], C.by_cat[cat][1]))
    print("\nrecorded leaves of outputs not compared:")
    cov = C.covered.get(rel, set())
    groups = {}
    for lp in T.leaves(rec["outputs"], ("outputs",)):
        if any(lp[:i] in cov for i in range(len(lp) + 1)):
            continue
        groups[T.pattern(lp)] = groups.get(T.pattern(lp), 0) + 1
    for g, n in sorted(groups.items()):
        print("   %5d  %s" % (n, g))
    print("\npaths of protocol 6.4-6.8 and 9.3-9.4 walked by the designed run (recomputed, not taken from the record):")
    for p_ in sorted(paths):
        print("   -", p_)
    wanted = ["bracketed", "w = 1 (a_hi = t exactly)", "first dose point already >= t: NOT_REACHED",
              "never crossed t from below: NOT_REACHED", "tau_DEV exceeded: NOT_REACHED", "MATCHED", "MATCH_FAILED",
              "word superior", "word non-inferior", "word inferior", "word inconclusive", "no word: D2_NOT_QUALIFIED",
              "no word: per-domain metric", "method NOT_REACHED by one seed while others are bracketed (6.4 rule 4)",
              "primary comparison with 97.5% CI (per seed and seed-average)"]
    print("checklist (protocol paths named in the request and in 6.4-6.5, 9.4):")
    for wnt in wanted:
        print("   [%s] %s" % ("x" if wnt in paths else " ", wnt))
    print("   [%s] non-monotone curve" % ("x" if any(p_.startswith("non-monotone curve (") for p_ in paths) else " "))
    print("\nRESULT designed run: compared %d items, %d mismatches" % (C.n, len(C.bad)))
    for b in C.bad:
        print("  MISMATCH:", b)
    return 0 if not C.bad else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
