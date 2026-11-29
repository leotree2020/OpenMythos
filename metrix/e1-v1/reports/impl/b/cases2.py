#!/usr/bin/env python3
"""Stage B, second work commit: Executor case files for the data-auditor's independent recomputation.

Written with the package's own code (metrix_e1v1) from fixed synthetic inputs; no model, no TEST, no data file.
Outputs (JSON, under --out, committed with the work commit):
  gate_m_cases.json   protocol 9.3 / 9.4 on synthetic per-unit damages of two bracket checkpoints per seed (80 D1
                      windows, 20 per domain; 100 D2 items), the iso brackets and the margins written into the file:
                      every comparison's status, per-seed points, seed-average point and CI (95% or 97.5%), word;
                      every per-method damage; the TEST match (6.5); the final status (9.7) for the primary pair
  st11_case.json      the ST11 estimate (protocol 12) for given timings, with the parsed terms
  reported_values.json  the files and fields of DATA_MANIFEST.json reported_values as record.reported_entries parses
                      them, and the record kinds' required fields
  python3 metrix/e1-v1/reports/impl/b/cases2.py --out DIR
"""
import argparse
import json
import random
import sys
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from metrix_e1v1 import compute as CP          # noqa: E402
from metrix_e1v1 import contract as C          # noqa: E402
from metrix_e1v1 import frozen as FZ           # noqa: E402
from metrix_e1v1 import gate as G              # noqa: E402
from metrix_e1v1 import gate_d as GD           # noqa: E402
from metrix_e1v1 import iso as ISO             # noqa: E402
from metrix_e1v1 import mode as M              # noqa: E402
from metrix_e1v1 import record as R            # noqa: E402

SEEDS = (101, 202, 303)
DOMAINS = ("books", "c4", "fineweb", "wikitext")


def synthetic(rng):
    """Brackets (dose indices 1, 2; w per seed and t) and per-unit damages per method, seed and dose index."""
    doms = [d for d in DOMAINS for _ in range(20)]
    curves = {"F": [Fraction(62, 100), Fraction(75, 100), Fraction(85, 100), Fraction(93, 100)],
              "L": [Fraction(65, 100), Fraction(78, 100), Fraction(88, 100), Fraction(97, 100)],
              "A": [Fraction(55, 100), Fraction(68, 100), Fraction(79, 100), Fraction(86, 100)]}
    acqs = {m: {s: [a + Fraction(k, 240) for a in curves[m]] for k, s in enumerate(SEEDS)} for m in curves}
    shift = {"F": 0.6, "L": 0.55, "A": 0.2}
    units = {}
    for m in curves:
        units[m] = {}
        for k, s in enumerate(SEEDS):
            units[m][s] = {}
            for j in range(1, 5):
                units[m][s][j] = {"d": [round(shift[m] * j / 4 + rng.gauss(0, 0.05) + 0.01 * k, 6) for _ in doms],
                                  "e": [rng.choice([-1, 0, 0, 0, 1, 1]) if m != "A" else rng.choice([-1, 0, 0, 0, 1])
                                        for _ in range(100)]}
    test_acc = {m: {s: {j: a for j, a in enumerate(acqs[m][s], 1)} for s in SEEDS} for m in curves}
    return doms, acqs, units, test_acc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    fz = FZ.load()
    c = C.load(fz)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    rng = random.Random(20261202)
    doms, acqs, units, test_acc = synthetic(rng)
    import dataclasses
    dose = dataclasses.replace(c.dose, passes=(1, 2, 3, 4))
    points = ISO.iso_points(acqs, dose)
    margins = {"D1-all": 0.05, "D1-diff": 0.06, "D1-same": 0.1, "D2": 0.035}
    match = G.test_match(points, test_acc, c)
    res = G.gate_m("TEST", points, units, doms, c, margins, GD.D2_QUALIFIED, match=match)
    final = G.final_status("PASS", "PASS", "PASS", res["comparisons"], c, M.FORMAL_MODE)
    jsonable_points = {m: {t: {"status": x["status"], "seeds": {str(s): {k: (str(v) if isinstance(v, Fraction) else v)
                                                                      for k, v in b.items()}
                                                                 for s, b in x["seeds"].items()}}
                           for t, x in by_t.items()} for m, by_t in points.items()}
    case = {"inputs": {"d1_domains": doms, "acquisitions": {m: {str(s): [str(x) for x in v] for s, v in d.items()}
                                                            for m, d in acqs.items()},
                       "units": {m: {str(s): {str(j): u for j, u in d.items()} for s, d in v.items()}
                                 for m, v in units.items()},
                       "test_acc": {m: {str(s): {str(j): str(x) for j, x in d.items()} for s, d in v.items()}
                                    for m, v in test_acc.items()},
                       "margins": margins, "d2_status": GD.D2_QUALIFIED, "split": "TEST",
                       "dose_passes": list(dose.passes)},
            "points": jsonable_points,
            "match": {"%s:%s" % k: {"acq_test": str(v["acq_test"]), "status": v["status"]} for k, v in match.items()},
            "damage": res["damage"], "comparisons": res["comparisons"], "final": final}
    (out / "gate_m_cases.json").write_text(json.dumps(case, indent=1, default=str) + "\n")
    print("gate_m_cases.json: %d comparisons, %d damages; final %s %s" % (
        len(res["comparisons"]), len(res["damage"]), final["final_status"], final.get("words")))
    for k in sorted(res["comparisons"]):
        v = res["comparisons"][k]
        print("  %-28s %-12s word %-13s %s" % (k, v["status"], v.get("word"),
                                               "" if "avg" not in v else "avg %.6f [%.6f, %.6f]" % (
                                                   v["avg"]["point"], v["avg"]["ci_low"], v["avg"]["ci_high"])))
    m = {"G": 600.0, "t_load": 20.0, "t_F": 0.25, "t_L": 0.3, "t_A": 0.5, "t_ev": 100.0, "t_save": 20.0, "t_reload": 10.0}
    e, info = CP.st11_estimate(c, m)
    (out / "st11_case.json").write_text(json.dumps(info, indent=1) + "\n")
    print("st11: E = %.12f h, bound %.3f h, exceeds %s" % (e, info["bound_hours"], info["exceeds"]))
    rv = {"entries": R.reported_entries(fz), "required_fields": {k: R.required_fields(fz, k) for k in R.KIND_FILES}}
    (out / "reported_values.json").write_text(json.dumps(rv, indent=1, ensure_ascii=False) + "\n")
    print("reported_values: %d entries; kinds %s" % (len(rv["entries"]), sorted(rv["required_fields"])))
    print("RESULT: PASS")


if __name__ == "__main__":
    main()
