#!/usr/bin/env python3
"""Stage B, first work commit: Executor case files for the data-auditor's independent recomputation.

Written with the package's own code (metrix_e1v1), from the generated non-TEST data directory and fixed synthetic
inputs; no model, no TEST. Outputs (JSON, under the --out directory, committed with the work commit):
  d2_contexts.json    every D2 DEV item: number of context ids of chat(p) + 'The answer is' (protocol 0), the sha256
                      of their canonical JSON list, and the letter ids appended by ' ' + letter (evaluate.d2_context)
  iso_cases.json      300 acquisition sequences of 10 dose points (seeded; monotone, noisy, arbitrary): for each t the
                      6.4 bracket (status, j*, w as an exact fraction) and the dose points 6.7 saves in place
  bootstrap_cases.json  the section 8 bootstraps (10,000 replicates) of deterministic synthetic per-unit values (functions of the
                      unit's index, written into the file) on the real D1 DEV window domains and 800 D2 items: D1-all / D1-diff / D1-same / D1-books CI for one
                      purpose each, D2 CI, sigma_N for the four metrics, and one fact bootstrap
  python3 metrix/e1-v1/reports/impl/b/cases.py --data DIR --inputs DIR --out DIR
"""
import argparse
import hashlib
import json
import random
import sys
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from metrix_e1v1 import contract as C          # noqa: E402
from metrix_e1v1 import data as D              # noqa: E402
from metrix_e1v1 import damage_data as DD      # noqa: E402
from metrix_e1v1 import evaluate as EV         # noqa: E402
from metrix_e1v1 import frozen as FZ           # noqa: E402
from metrix_e1v1 import iso as ISO             # noqa: E402
from metrix_e1v1 import stats as S             # noqa: E402


def sequences(n=300, length=10, seed=20261201):
    rng = random.Random(seed)
    out = []
    for i in range(n):
        den = rng.choice([240, 40, 20, 10])
        if i % 3 == 0:
            vals = sorted(rng.randint(0, den) for _ in range(length))
        elif i % 3 == 1:
            base = sorted(rng.randint(0, den) for _ in range(length))
            vals = [min(den, max(0, v + rng.randint(-den // 10, den // 10))) for v in base]
        else:
            vals = [rng.randint(0, den) for _ in range(length)]
        out.append([Fraction(v, den) for v in vals])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--inputs", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    fz = FZ.load()
    c = C.load(fz)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    p, dp = D.params(fz), DD.damage_params(fz)
    tok = D.load_qwen_tokenizer(p, D.check_inputs(fz, p, dp, a.inputs)[0])
    d2 = FZ.read_jsonl(Path(a.data) / "d2_dev.jsonl")
    letters = EV.check_d2_letters(tok, c.evaluation)
    rows = []
    for it in d2:
        ids = EV.d2_context(tok, it["prompt"], c.evaluation)
        rows.append({"item": it["item"], "context_ids": len(ids),
                     "context_ids_sha256": hashlib.sha256(json.dumps(ids).encode()).hexdigest()})
    (out / "d2_contexts.json").write_text(json.dumps({"letters": letters, "items": rows}, indent=1) + "\n")
    print("d2_contexts.json: %d items, letters %s, mean context ids %.3f" % (
        len(rows), letters, sum(r["context_ids"] for r in rows) / len(rows)))

    cases = []
    for sq in sequences():
        e = {"acq": [str(x) for x in sq], "brackets": {}, "saved": []}
        for t in c.dose.targets:
            b = ISO.bracket(sq, t, c.dose.tau_dev)
            e["brackets"][S.t_label(t)] = {"status": b["status"], "j_star": b["j_star"],
                                           "w": str(b["w"]) if "w" in b else None}
        e["saved"] = [j for j in range(1, len(sq) + 1) if ISO.should_save(sq, j, c.dose.targets, c.dose.tau_dev)]
        cases.append(e)
    (out / "iso_cases.json").write_text(json.dumps(cases, indent=1) + "\n")
    print("iso_cases.json: %d sequences, %d brackets" % (len(cases), sum(
        1 for e in cases for b in e["brackets"].values() if b["status"] == ISO.BRACKETED)))

    windows = FZ.read_jsonl(Path(a.data) / "general_dev.jsonl")
    dom = [w["domain"] for w in windows]
    delta = [((i * 7919) % 13) / 10.0 - 0.6 + (0.3 if w["domain"] == "fineweb" else 0.0) for i, w in enumerate(windows)]
    nll = [3.0 + ((i * 104729) % 17) / 40.0 for i, w in enumerate(windows)]
    e_items = [((i * 31) % 5) - 2 for i in range(len(d2))]
    e_items = [max(-1, min(1, v)) for v in e_items]
    c_n = [1 if (i * 13) % 7 < 4 else 0 for i in range(len(d2))]
    st, ev = c.statistics, c.evaluation
    boot = {"inputs": {"d1_delta": delta, "d1_domains": dom, "d1_nll_n": nll, "d2_e": e_items, "d2_c_n": c_n},
            "d1": {}, "d2": {}, "sigma_N": {}}
    for metric, purpose in (("D1-all", "L-F:DEV:D1-all:0.70:avg"), ("D1-diff", "A-F:TEST:D1-diff:0.80:avg"),
                            ("D1-same", "L-N:DEV:D1-same:0.90:101"), ("D1-books", "A-F:DEV:D1-books:0.80:303")):
        ci = st.ci_primary if purpose == "A-F:TEST:D1-diff:0.80:avg" else st.ci95
        boot["d1"][metric] = S.damage_bootstrap(metric, delta, dom, ev, st, purpose, ci)
    boot["d2"] = S.damage_bootstrap("D2", e_items, None, ev, st, "P+-N:DEV:D2:-:avg", st.ci95)
    for metric in c.gate_d.damage_metrics:
        sigma, level = S.sigma_n(metric, c_n if metric == "D2" else nll, dom, ev, st)
        boot["sigma_N"][metric] = {"sigma_N": sigma, "level": level}
    facts = FZ.read_jsonl(Path(a.data) / "facts.jsonl")
    learned = [f["fact_id"] for f in facts if f["exposure"] == "learned"]
    stratum_of = {f["fact_id"]: f["stratum"] for f in facts}
    sx = {f: Fraction((i * 7) % 3, 2) for i, f in enumerate(learned)}
    sy = {f: Fraction((i * 5) % 2, 2) for i, f in enumerate(learned)}
    boot["inputs"]["fact_x"] = {f: str(v) for f, v in sx.items()}
    boot["inputs"]["fact_y"] = {f: str(v) for f, v in sy.items()}
    boot["fact"] = S.paired_fact_bootstrap(sx, sy, learned, stratum_of, st, "F-N:DEV:avg", st.ci95)
    (out / "bootstrap_cases.json").write_text(json.dumps(boot, indent=1) + "\n")
    for k in ("d1", "sigma_N"):
        for m, v in boot[k].items():
            print("%s %s %s" % (k, m, json.dumps({x: v[x] for x in v if x in ("point", "ci_low", "ci_high", "sigma_N", "level")})))
    print("d2 %s" % json.dumps({x: boot["d2"][x] for x in ("point", "ci_low", "ci_high")}))
    print("fact %s" % json.dumps({x: boot["fact"][x] for x in ("point_exact", "ci_low", "ci_high")}))
    print("RESULT: PASS")


if __name__ == "__main__":
    main()
