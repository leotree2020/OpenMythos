#!/usr/bin/env python3
"""METRIX E1-V1 rerun: data-auditor termination check, steps 1-9 only.

Independent re-computation (stdlib only; no import, call or copy of
metrix/e1-v1/src/ or run_v1.py). Definitions come from
METRIX_E1V1_PROTOCOL.md, the four frozen JSON files and RUNBOOK_A100_V1.md.

Reads only files of a fresh clone (default /root/metrix-run/auditor-clone-steps1-9).
Never opens <work>, <inputs> or any TEST file. Loads no model, uses no GPU.

Usage: python3 termination_check_steps1-9.py [CLONE_DIR]
"""
import glob
import hashlib
import json
import math
import os
import random
import statistics
import subprocess
import sys
from fractions import Fraction as Fr

CLONE = sys.argv[1] if len(sys.argv) > 1 else "/root/metrix-run/auditor-clone-steps1-9"
V1 = os.path.join(CLONE, "metrix/e1-v1")
RES = os.path.join(V1, "results")
TOL = 1e-12
B = 10000
BOOTSTRAP_SEED = 20261130
TRAIN_SEEDS = [101, 202, 303]
SEEDS = ["101", "202", "303"]
DOMAINS = ["books", "c4", "fineweb", "wikitext"]
METRIC_DOMAINS = {"D1-all": DOMAINS, "D1-diff": ["books", "c4", "wikitext"], "D1-same": ["fineweb"]}
CURVE_PASSES = [1, 2, 3, 4, 6, 8, 11, 16, 23, 32]
T_POINTS = [("0.70", Fr("0.70")), ("0.80", Fr("0.80")), ("0.90", Fr("0.90"))]
TAU_DEV = Fr("0.10")
RELATIONS = ["capital", "currency", "founder", "river"]

# forbidden paths guard: refuse to open anything outside the clone or any TEST-like data file
_FORBIDDEN = ("/root/metrix-run/metrix-work", "/root/metrix-run/metrix-inputs")


def _open(path, mode="r"):
    ap = os.path.abspath(path)
    assert ap.startswith(os.path.abspath(CLONE) + "/"), ap
    assert not ap.startswith(_FORBIDDEN), ap
    base = os.path.basename(ap)
    assert base not in ("test_qa.jsonl", "general_test.jsonl", "d2_test.jsonl"), ap
    assert "test_details" not in ap and "test_evaluation" not in ap, ap
    return open(ap, mode)


def load(rel):
    with _open(os.path.join(CLONE, rel)) as f:
        return json.load(f)


# ---------------------------------------------------------------- comparison bookkeeping
class Book:
    def __init__(self):
        self.n = 0
        self.bad = []
        self.sec = None
        self.sec_n = 0
        self.sec_bad = 0
        self.not_recomputable = []

    def section(self, name):
        self.end_section()
        self.sec = name
        self.sec_n = 0
        self.sec_bad = 0
        print("\n" + "=" * 100 + "\n## " + name + "\n" + "=" * 100)

    def end_section(self):
        if self.sec is not None:
            print(f"-- section [{self.sec}] compared {self.sec_n}, mismatches {self.sec_bad}")
        self.sec = None

    def _match(self, rec, exp):
        if isinstance(exp, bool) or isinstance(rec, bool):
            return type(rec) is type(exp) and rec == exp, "exact(bool)"
        if isinstance(exp, Fr):
            if isinstance(rec, str):
                try:
                    return Fr(rec) == exp, "fraction"
                except (ValueError, ZeroDivisionError):
                    return False, "fraction"
            if isinstance(rec, int):
                return Fr(rec) == exp, "fraction(int)"
            if isinstance(rec, float):
                return math.isfinite(rec) and abs(rec - float(exp)) <= TOL, "float<-fraction"
            return False, "fraction"
        if isinstance(exp, float):
            if isinstance(rec, (int, float)) and not isinstance(rec, bool):
                if math.isnan(exp):
                    return isinstance(rec, float) and math.isnan(rec), "float"
                return math.isfinite(rec) and abs(rec - exp) <= TOL, "float"
            return False, "float"
        return rec == exp and type(rec) is type(exp), "exact"

    def cmp(self, label, rec, exp, quiet=False):
        self.n += 1
        self.sec_n += 1
        ok, kind = self._match(rec, exp)
        if not ok:
            self.sec_bad += 1
            self.bad.append((self.sec, label, rec, exp))
            print(f"MISMATCH {label}: recorded={short(rec)} recomputed={short(exp)} [{kind}]")
        elif not quiet:
            print(f"OK {label}: {short(rec)} [{kind}]")
        return ok

    def note_nr(self, label, why):
        self.not_recomputable.append((label, why))
        print(f"NOT_RECOMPUTABLE {label}: {why}")


def short(v):
    s = json.dumps(v if not isinstance(v, Fr) else str(v), ensure_ascii=False, default=str)
    return s if len(s) <= 160 else s[:157] + "..."


BK = Book()


def fstr(x):
    return str(x)


def rng_rule(seed, purpose):
    return random.Random(int.from_bytes(hashlib.sha256(f"{seed}:{purpose}".encode("utf-8")).digest()[:8], "big"))


def percentile(sorted_x, p):
    # numpy default 'linear': virtual index (n-1)*p/100
    n = len(sorted_x)
    h = (n - 1) * (p / 100.0)
    lo = math.floor(h)
    hi = min(lo + 1, n - 1)
    t = h - lo
    a, b = sorted_x[lo], sorted_x[hi]
    return a + (b - a) * t


def is_finite_tree(o):
    if isinstance(o, bool) or o is None or isinstance(o, str):
        return True
    if isinstance(o, (int, float)):
        return math.isfinite(o)
    if isinstance(o, dict):
        return all(is_finite_tree(v) for v in o.values())
    if isinstance(o, list):
        return all(is_finite_tree(v) for v in o)
    return True


# ---------------------------------------------------------------- facts (generation order, DATA_MANIFEST name_generation.order)
def gen_order():
    out = []
    for rel in RELATIONS:
        for st in ("nat", "rnd"):
            out += [f"E1V1-L-{rel}-{st}-{i:02d}" for i in range(1, 31)]
            out += [f"E1V1-U-{rel}-{st}-{i:02d}" for i in range(1, 11)]
    return out


FACTS = gen_order()
LEARNED = [f for f in FACTS if f.startswith("E1V1-L-")]
UNREAD = [f for f in FACTS if f.startswith("E1V1-U-")]


def stratum(f):
    return "natural" if "-nat-" in f else "random"


def mean_fr(vals):
    vals = list(vals)
    return sum(vals, Fr(0)) / len(vals)


# ---------------------------------------------------------------- evaluation-level derivation
def unit_derive(u):
    s = u["scores"]
    ai = u["answer_index"]
    mx = max(s)
    pred = s.index(mx)
    correct = all(s[ai] > s[j] for j in range(len(s)) if j != ai)
    ss = sorted(s, reverse=True)
    return pred, correct, ss[0] - ss[1], (s.count(mx) > 1)


UNIT_COUNTS = {"n": 0, "bad": 0}


def check_units_list(lst, label):
    """Recompute prediction / correct / top2_gap of every unit from its 4 scores and answer index."""
    nb = 0
    for i, u in enumerate(lst):
        pred, corr, gap, tie = unit_derive(u)
        for name, rec, exp in (("prediction", u["prediction"], pred), ("correct", u["correct"], corr),
                               ("top2_gap", u["top2_gap"], gap)):
            if tie and name == "prediction":
                continue
            ok = BK.cmp(f"{label}[{i}].{name}", rec, exp, quiet=True)
            nb += (not ok)
    return nb


def derive_eval(units, label, with_unit_checks=True):
    """Return recomputed per-fact Score, CB, AllCorrect, d1 by domain, d2 correctness."""
    before_n, before_bad = BK.n, len(BK.bad)
    if with_unit_checks:
        for key in ("qa", "cb", "d2", "s_mapping_qa", "s_mapping_cb"):
            if key in units:
                check_units_list(units[key], f"{label}.units.{key}")
    out = {}
    # per-fact score from qa
    by_f = {}
    for u in units["qa"]:
        by_f.setdefault(u["fact_id"], []).append(unit_derive(u)[1])
    score = {f: Fr(sum(v), len(v)) for f, v in by_f.items()}
    allc = {f: Fr(int(all(v))) for f, v in by_f.items()}
    cb = {u["fact_id"]: Fr(int(unit_derive(u)[1])) for u in units["cb"]}
    out["score"], out["allc"], out["cb"] = score, allc, cb
    out["qa_per_fact"] = {f: len(v) for f, v in by_f.items()}
    out["d1"] = units["d1"]
    out["d2c"] = [int(unit_derive(u)[1]) for u in units["d2"]]
    if "s_mapping_qa" in units:
        sm = {}
        for u in units["s_mapping_qa"]:
            sm.setdefault(u["fact_id"], []).append(unit_derive(u)[1])
        out["s_map_score"] = {f: Fr(sum(v), len(v)) for f, v in sm.items()}
        out["s_map_cb"] = {u["fact_id"]: Fr(int(unit_derive(u)[1])) for u in units["s_mapping_cb"]}
    # recorded per-fact aggregates vs recomputed (quiet)
    for f in FACTS:
        BK.cmp(f"{label}.units.scores[{f}]", units["scores"].get(f), score.get(f), quiet=True)
        BK.cmp(f"{label}.units.all_correct[{f}]", units["all_correct"].get(f), allc.get(f), quiet=True)
    for f in LEARNED:
        BK.cmp(f"{label}.units.scores_cb[{f}]", units["scores_cb"].get(f), cb.get(f), quiet=True)
    BK.cmp(f"{label}.units key sets (scores==320 facts, scores_cb==240 learned)",
           [sorted(units["scores"]) == sorted(FACTS), sorted(units["scores_cb"]) == sorted(LEARNED)], [True, True], quiet=True)
    BK.cmp(f"{label}.units counts (qa,cb,d1,d2)", [len(units["qa"]), len(units["cb"]), len(units["d1"]), len(units["d2"])],
           [640, 240, 400, 800], quiet=True)
    print(f"   per-unit derivation {label}: compared {BK.n - before_n}, mismatches {len(BK.bad) - before_bad}")
    return out


def fact_summary(ev, n_acc_unread=None):
    s, a, cb = ev["score"], ev["allc"], ev["cb"]
    r = {
        "acc_learned": mean_fr(s[f] for f in LEARNED),
        "acc_learned:natural": mean_fr(s[f] for f in LEARNED if stratum(f) == "natural"),
        "acc_learned:random": mean_fr(s[f] for f in LEARNED if stratum(f) == "random"),
        "acc_unread": mean_fr(s[f] for f in UNREAD),
        "acc_unread:natural": mean_fr(s[f] for f in UNREAD if stratum(f) == "natural"),
        "acc_unread:random": mean_fr(s[f] for f in UNREAD if stratum(f) == "random"),
        "acc_cb": mean_fr(cb[f] for f in LEARNED),
        "all_correct_learned": mean_fr(a[f] for f in LEARNED),
        "fpr": mean_fr(a[f] for f in UNREAD),
    }
    r["acq"] = r["acc_learned"]
    if n_acc_unread is not None:
        r["spill"] = r["acc_unread"] - n_acc_unread
    return r


def d1_by_domain(d1_units, n_d1_units=None, label=""):
    """Domain -> list of per-window values (NLL level, or d = NLL - NLL_N)."""
    out = {d: [] for d in DOMAINS}
    for i, u in enumerate(d1_units):
        if n_d1_units is None:
            out[u["domain"]].append(u["nll"])
        else:
            nu = n_d1_units[i]
            if (nu["domain"], nu["doc_id"], nu["n_w"]) != (u["domain"], u["doc_id"], u["n_w"]):
                BK.cmp(f"{label}.d1[{i}] alignment with N", [u["domain"], u["doc_id"], u["n_w"]],
                       [nu["domain"], nu["doc_id"], nu["n_w"]])
            out[u["domain"]].append(u["nll"] - nu["nll"])
    return out


def d1_stats(bydom):
    dm = {d: sum(v) / len(v) for d, v in bydom.items()}
    r = {f"D1-{d}": dm[d] for d in DOMAINS}
    for m, doms in METRIC_DOMAINS.items():
        r[m] = sum(dm[d] for d in doms) / len(doms)
    return r


def damage_summary(ev, nev):
    st = d1_stats(d1_by_domain(ev["d1"], nev["d1"], "dmg"))
    out = {}
    for m in ["D1-all", "D1-books", "D1-c4", "D1-diff", "D1-fineweb", "D1-same", "D1-wikitext"]:
        out[m] = {"dnll": st[m], "ppl_degradation_pct": 100.0 * (math.exp(st[m]) - 1.0)}
    c, cn = ev["d2c"], nev["d2c"]
    out["D2"] = {"acc_d2": sum(c) / len(c), "damage": sum(cn[i] - c[i] for i in range(len(c))) / len(c)}
    return out


def cmp_summary(label, rec, comp):
    for k, v in comp.items():
        if k == "damage":
            for m, dd in v.items():
                for kk, vv in dd.items():
                    BK.cmp(f"{label}.damage.{m}.{kk}", rec.get("damage", {}).get(m, {}).get(kk), vv)
        else:
            BK.cmp(f"{label}.{k}", rec.get(k), v)


def cmp_eval_pair(a_units, b_units, label):
    """G-D1 / G-D4 / G0.8 style unit-by-unit comparison (recomputed)."""
    max_score = 0.0
    max_nll = 0.0
    max_d2 = 0.0
    allowed = 0
    not_allowed = []
    for key in ("qa", "cb"):
        for i, (ua, ub) in enumerate(zip(a_units[key], b_units[key])):
            assert (ua["fact_id"], ua["template_id"]) == (ub["fact_id"], ub["template_id"])
            max_score = max(max_score, max(abs(x - y) for x, y in zip(ua["scores"], ub["scores"])))
            pa, pb = unit_derive(ua)[0], unit_derive(ub)[0]
            if pa != pb or unit_derive(ua)[1] != unit_derive(ub)[1]:
                if unit_derive(ua)[2] <= 1e-4 or unit_derive(ub)[2] <= 1e-4:
                    allowed += 1
                else:
                    not_allowed.append(f"{key}:{i}")
    for i, (ua, ub) in enumerate(zip(a_units["d1"], b_units["d1"])):
        max_nll = max(max_nll, abs(ua["nll"] - ub["nll"]))
    for i, (ua, ub) in enumerate(zip(a_units["d2"], b_units["d2"])):
        max_d2 = max(max_d2, max(abs(x - y) for x, y in zip(ua["scores"], ub["scores"])))
        pa, pb = unit_derive(ua)[0], unit_derive(ub)[0]
        if pa != pb or unit_derive(ua)[1] != unit_derive(ub)[1]:
            if unit_derive(ua)[2] <= 1e-4 or unit_derive(ub)[2] <= 1e-4:
                allowed += 1
            else:
                not_allowed.append(f"d2:{i}")
    units = len(a_units["qa"]) + len(a_units["cb"]) + len(a_units["d1"]) + len(a_units["d2"])
    sat = max_score <= 1e-4 and max_nll <= 1e-5 and max_d2 <= 1e-4 and not not_allowed
    return {"max_score_diff": max_score, "max_nll_diff": max_nll, "max_d2_diff": max_d2,
            "prediction_differences_allowed": allowed, "prediction_differences_not_allowed": not_allowed,
            "satisfied": sat, "units": units}


# ---------------------------------------------------------------- bootstrap (protocol section 8)
def boot_d1(bydom, domains, purpose):
    r = rng_rule(BOOTSTRAP_SEED, purpose)
    reps = []
    for _ in range(B):
        ms = []
        for d in domains:
            xs = bydom[d]
            s = r.choices(xs, k=len(xs))
            ms.append(sum(s) / len(s))
        reps.append(sum(ms) / len(ms))
    return reps


def boot_items(vals, purpose):
    r = rng_rule(BOOTSTRAP_SEED, purpose)
    n = len(vals)
    reps = []
    for _ in range(B):
        s = r.choices(vals, k=n)
        reps.append(sum(s) / n)
    return reps


def boot_facts(d_by_stratum, purpose):
    r = rng_rule(BOOTSTRAP_SEED, purpose)
    nat, rnd = d_by_stratum["natural"], d_by_stratum["random"]
    n = len(nat) + len(rnd)
    reps = []
    for _ in range(B):
        a = r.choices(nat, k=len(nat))
        b = r.choices(rnd, k=len(rnd))
        reps.append(sum(a + b) / n)
    return reps


def ci(reps, lo=2.5, hi=97.5):
    s = sorted(reps)
    return percentile(s, lo), percentile(s, hi)


# ================================================================ main
def main():
    print("METRIX E1-V1 rerun - data-auditor termination check, steps 1-9 (independent re-computation)")
    head = subprocess.run(["git", "-C", CLONE, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    branch = subprocess.run(["git", "-C", CLONE, "rev-parse", "--abbrev-ref", "HEAD"], capture_output=True, text=True).stdout.strip()
    status = subprocess.run(["git", "-C", CLONE, "status", "--short"], capture_output=True, text=True).stdout
    print(f"clone: {CLONE}\nclone HEAD: {head}\nclone branch: {branch}\nclone git status --short: {status!r}")
    print(f"python: {sys.version.split()[0]}; tolerance float abs <= {TOL}; fractions exact; B = {B}; BOOTSTRAP_SEED = {BOOTSTRAP_SEED}")

    # ------------------------------------------------------------ load
    n_dev = load("metrix/e1-v1/results/n_dev_record.json")
    gd = load("metrix/e1-v1/results/gate_d_record.json")
    mr = load("metrix/e1-v1/results/margin_record.json")
    g0 = load("metrix/e1-v1/results/gate0_record.json")
    sf = load("metrix/e1-v1/results/selection_freeze_record.json")
    s1 = load("metrix/e1-v1/results/step1_record.json")
    pf = load("metrix/e1-v1/results/preflight_record.json")
    dm = load("metrix/e1-v1/DATA_MANIFEST.json")
    sm = load("metrix/e1-v1/SPLIT_MANIFEST.json")
    dam = load("metrix/e1-v1/DAMAGE_MANIFEST.json")
    runs = {}
    for m in ["Z0", "P+", "F", "S", "Y", "L", "A"]:
        for s in TRAIN_SEEDS:
            runs[f"{m}-seed{s}"] = load(f"metrix/e1-v1/results/runs/{m}-seed{s}.json")

    # ------------------------------------------------------------ split / fact ids
    BK.section("split: fact ids (protocol 2.1)")
    keys = list(n_dev["units"]["scores"])
    BK.cmp("N scores fact_id set == generated 320 ids (8 cells x (30 L + 10 U))", sorted(keys), sorted(FACTS))
    BK.cmp("learned count", len(LEARNED), 240)
    BK.cmp("unread count", len(UNREAD), 80)
    BK.cmp("learned/unread fact_id intersection", len(set(LEARNED) & set(UNREAD)), 0)
    BK.cmp("learned per stratum", [sum(stratum(f) == "natural" for f in LEARNED), sum(stratum(f) == "random" for f in LEARNED)], [120, 120])
    BK.cmp("unread per stratum", [sum(stratum(f) == "natural" for f in UNREAD), sum(stratum(f) == "random" for f in UNREAD)], [40, 40])

    # ------------------------------------------------------------ N
    BK.section("step 3: n_dev_record.json (N on DEV)")
    NU = n_dev["units"]
    Nev = derive_eval(NU, "N")
    nfs = fact_summary(Nev)
    for k in ["acc_learned", "acc_learned:natural", "acc_learned:random", "acc_unread", "acc_unread:natural",
              "acc_unread:random", "acc_cb", "all_correct_learned", "fpr", "acq"]:
        BK.cmp(f"N.summary.{k}", n_dev["summary"][k], nfs[k])
    BK.cmp("N.summary.acc_d2", n_dev["summary"]["acc_d2"], Fr(sum(Nev["d2c"]), len(Nev["d2c"])))
    lv = d1_stats(d1_by_domain(Nev["d1"]))
    for k in ["D1-all", "D1-books", "D1-c4", "D1-diff", "D1-fineweb", "D1-same", "D1-wikitext"]:
        BK.cmp(f"N.summary.levels.{k}", n_dev["summary"]["levels"][k], lv[k])
    g03 = {"acc_cb": nfs["acc_cb"], "acc_learned": nfs["acc_learned"], "acc_learned:natural": nfs["acc_learned:natural"],
           "acc_learned:random": nfs["acc_learned:random"], "acc_unread": nfs["acc_unread"]}
    for k, v in g03.items():
        BK.cmp(f"N.g03_values.{k}", n_dev["g03_values"][k], float(v))
    g03_holds = (Fr("0.15") <= nfs["acc_learned"] <= Fr("0.35") and all(Fr("0.10") <= nfs[f"acc_learned:{s}"] <= Fr("0.40") for s in ("natural", "random"))
                 and Fr("0.10") <= nfs["acc_unread"] <= Fr("0.40") and Fr("0.15") <= nfs["acc_cb"] <= Fr("0.35"))
    BK.cmp("N.g03_holds", n_dev["g03_holds"], g03_holds)
    BK.cmp("N.st2", n_dev["st2"], "not triggered" if g03_holds else n_dev["st2"])
    BK.cmp("N.finite(all units)", is_finite_tree(NU), True)
    # answer-index consistency reference
    ref_qa_ai = {(u["fact_id"], u["template_id"]): u["answer_index"] for u in NU["qa"]}
    ref_cb_ai = {u["fact_id"]: u["answer_index"] for u in NU["cb"]}
    ref_d2_ai = [u["answer_index"] for u in NU["d2"]]
    ref_d1_id = [(u["domain"], u["doc_id"], u["n_w"]) for u in NU["d1"]]
    BK.cmp("N.qa per fact == 2 questions", sorted(set(Nev["qa_per_fact"].values())), [2])
    BK.cmp("N.d1 windows per domain", [sum(1 for u in NU["d1"] if u["domain"] == d) for d in DOMAINS], [100, 100, 100, 100])
    BK.cmp("N.d2 item numbers 0..799 in order", [u["item"] for u in NU["d2"]], list(range(800)), quiet=True)
    BK.cmp("N.d2 answer_index in 0..3", all(a in (0, 1, 2, 3) for a in ref_d2_ai), True)

    def consistency(units, label):
        ok = ([(u["fact_id"], u["template_id"]) for u in units["qa"]] == [(u["fact_id"], u["template_id"]) for u in NU["qa"]]
              and all(ref_qa_ai[(u["fact_id"], u["template_id"])] == u["answer_index"] for u in units["qa"])
              and [u["fact_id"] for u in units["cb"]] == [u["fact_id"] for u in NU["cb"]]
              and all(ref_cb_ai[u["fact_id"]] == u["answer_index"] for u in units["cb"])
              and [u["answer_index"] for u in units["d2"]] == ref_d2_ai
              and [u["item"] for u in units["d2"]] == list(range(800))
              and [(u["domain"], u["doc_id"], u["n_w"]) for u in units["d1"]] == ref_d1_id)
        BK.cmp(f"{label}: unit order, ids and answer indices identical to N (candidates / D2 answers fixed)", ok, True, quiet=True)

    # ------------------------------------------------------------ runs (all 21)
    BK.section("steps 4, 6, 8: run records results/runs/*.json (every dose point)")
    EV = {}  # (run, dose position) -> derived eval
    for rn, r in runs.items():
        m = r["method"]
        seed = r["seed"]
        BK.cmp(f"{rn}.run/method/seed", [r["run"], m, seed], [rn, rn.split("-seed")[0], int(rn.split("-seed")[1])], quiet=True)
        BK.cmp(f"{rn}.base_state_sha256 == N state_sha256", r["base_state_sha256"], n_dev["state_sha256"], quiet=True)
        BK.cmp(f"{rn}.device_name", r["device_name"], "NVIDIA A100-SXM4-80GB", quiet=True)
        exp_passes = CURVE_PASSES if m in ("F", "L", "A") else ([2] if m == "Z0" else [11])
        BK.cmp(f"{rn}.dose point passes", [p["pass"] for p in r["dose_points"]], exp_passes)
        BK.cmp(f"{rn}.dose point steps == 30*pass", [p["step"] for p in r["dose_points"]], [30 * k for k in exp_passes], quiet=True)
        if m in ("F", "L", "A"):
            BK.cmp(f"{rn}.dose_index", [p["dose_index"] for p in r["dose_points"]], list(range(1, 11)), quiet=True)
        # --- training log: order, lr schedule, anchors, tokens
        cfg = r["config"]
        batch = cfg["batch"]
        nrows = 480 if m == "Y" else 240
        steps_total = 30 * exp_passes[-1]
        log = r["log"]
        BK.cmp(f"{rn}.log steps 1..{steps_total}", [x["step"] for x in log], list(range(1, steps_total + 1)), quiet=True)
        order_ok = True
        lr_ok = True
        anchor_ok = True
        fin_ok = True
        for k in range(1, exp_passes[-1] + 1):
            perm = list(range(nrows))
            rng_rule(seed, f"order:{k}").shuffle(perm)
            for j in range(30):
                st = (k - 1) * 30 + j + 1
                if log[st - 1]["rows"] != perm[j * batch:(j + 1) * batch] or log[st - 1]["pass"] != k:
                    order_ok = False
        peak = cfg["learning_rate"]
        for x in log:
            s_ = x["step"]
            exp_lr = peak * s_ / 30 if s_ <= 30 else peak
            if not (abs(x["lr"] - exp_lr) <= max(TOL * abs(exp_lr), 0.0) or x["lr"] == exp_lr):
                lr_ok = False
            if m == "A" and x.get("anchor_docs") != [(4 * s_ + i) % 512 for i in range(4)]:
                anchor_ok = False
            if not all(math.isfinite(x[c]) for c in ("ce", "loss", "grad_norm")):
                fin_ok = False
        BK.cmp(f"{rn}.log batches == rng_rule(TRAIN_SEED,'order:<k>').shuffle slices (batch {batch}, {nrows} rows)", order_ok, True)
        BK.cmp(f"{rn}.log lr == warmup 30 steps then constant {peak}", lr_ok, True, quiet=True)
        if m == "A":
            BK.cmp(f"{rn}.log anchor docs == (4s+i) mod 512", anchor_ok, True, quiet=True)
        # --- dose points
        crossed = set()
        prev_acq = None
        saved_expected = []
        for pi, p in enumerate(r["dose_points"]):
            lab = f"{rn}@pass{p['pass']}"
            ev = derive_eval(p["units"], lab)
            consistency(p["units"], lab)
            EV[(rn, p["pass"])] = ev
            comp = fact_summary(ev, nfs["acc_unread"])
            comp["damage"] = damage_summary(ev, Nev)
            cmp_summary(f"{lab}.summary", p["summary"], comp)
            BK.cmp(f"{lab}.acq", p["acq"], comp["acq"])
            if "s_mapping_qa" in p["units"]:
                som = {"acc_cb": mean_fr(ev["s_map_cb"][f] for f in LEARNED), "acc_qa_learned": mean_fr(ev["s_map_score"][f] for f in LEARNED),
                       "facts": len(ev["s_map_cb"])}
                for kk, vv in som.items():
                    BK.cmp(f"{lab}.summary.s_own_mapping.{kk}", p["summary"]["s_own_mapping"].get(kk), vv)
            # accounting
            acc = p["accounting"]
            ft = sum(x["fact_tokens"] for x in log[:p["step"]])
            BK.cmp(f"{lab}.accounting.steps", acc["steps"], p["step"], quiet=True)
            BK.cmp(f"{lab}.accounting.fact_tokens == sum(log fact_tokens)", acc["fact_tokens"], ft)
            BK.cmp(f"{lab}.accounting.params_forward", acc["params_forward"], r["params_forward"], quiet=True)
            BK.cmp(f"{lab}.accounting.train_flops == 6*P*T", acc["train_flops"], 6 * acc["params_forward"] * ft)
            if m == "A":
                at = sum(x["anchor_tokens"] for x in log[:p["step"]])
                BK.cmp(f"{lab}.accounting.anchor_tokens == sum(log anchor_tokens)", acc["anchor_tokens"], at)
                BK.cmp(f"{lab}.accounting.anchor_flops == 2PT+6PT", acc["anchor_flops"], 8 * acc["params_forward"] * at)
            BK.cmp(f"{lab}.accounting.wall_seconds finite > 0 (timing, existence only)", math.isfinite(acc["wall_seconds"]) and acc["wall_seconds"] > 0, True, quiet=True)
            # checkpoint save rule (protocol 6.7)
            a = comp["acq"]
            reasons = []
            if m in ("F", "L", "A"):
                for ts, t in T_POINTS:
                    if t not in crossed and abs(a - t) <= TAU_DEV:
                        reasons.append(f"6.7 t={t}")
                for ts, t in T_POINTS:
                    if prev_acq is not None and prev_acq < t <= a:
                        crossed.add(t)
            prev_acq = a
            always = (m == "F" and p["pass"] == 11) or m in ("S", "Y", "P+", "Z0")
            BK.cmp(f"{lab}.save_reasons (6.7 part)", [x for x in p["save_reasons"] if x.startswith("6.7")], reasons)
            BK.cmp(f"{lab}.save_reasons has 'always' iff F@d0/S/Y/P+/Z0 final", any(x.startswith("always") for x in p["save_reasons"]), always)
            should_save = bool(reasons) or always
            BK.cmp(f"{lab}.checkpoint saved", p["checkpoint"] is not None, should_save)
            if p["checkpoint"] is not None:
                saved_expected.append(p["checkpoint"])
        BK.cmp(f"{rn}.checkpoints list == dose-point checkpoints", r["checkpoints"], saved_expected, quiet=True)
        last = r["dose_points"][-1]["accounting"]
        for kk in ("fact_tokens", "steps", "train_flops", "params_forward") + (("anchor_tokens", "anchor_flops") if m == "A" else ()):
            BK.cmp(f"{rn}.accounting.{kk} == last dose point", r["accounting"][kk], last[kk], quiet=True)
        BK.cmp(f"{rn}.steps_run", r["steps_run"], steps_total, quiet=True)
        BK.cmp(f"{rn}.finite", r["finite"], fin_ok and is_finite_tree([p["units"] for p in r["dose_points"]]) and is_finite_tree(log))

    # ------------------------------------------------------------ Gate D
    BK.section("step 4: gate_d_record.json (Gate D)")
    ZU = {s: runs[f"Z0-seed{s}"]["dose_points"][0]["units"] for s in SEEDS}
    PU = {s: runs[f"P+-seed{s}"]["dose_points"][0]["units"] for s in SEEDS}
    for s in SEEDS:
        z = gd["z0"][s]
        BK.cmp(f"z0.{s}.n_state_sha256", z["n_state_sha256"], n_dev["state_sha256"])
        BK.cmp(f"z0.{s}.state_sha256 == Z0 run checkpoint", z["state_sha256"], runs[f"Z0-seed{s}"]["checkpoints"][0]["state_sha256"])
        BK.cmp(f"z0.{s}.state_sha256_equal_to_N_report_only", z["state_sha256_equal_to_N_report_only"], z["state_sha256"] == n_dev["state_sha256"])
        BK.note_nr(f"z0.{s}.parameters (torch.equal per tensor: all_equal={z['parameters']['all_equal']}, tensors={z['parameters']['tensors']})",
                   "needs the checkpoint tensors in <work>; only presence checked (protocol forbids weights here)")
        rec = cmp_eval_pair(ZU[s], NU, f"Z0-{s}")
        for k, v in rec.items():
            BK.cmp(f"z0.{s}.units.{k}", z["units"][k], v if not isinstance(v, int) or isinstance(v, bool) else v)
    # per-unit d, e and metrics
    def damage_block(rec_block, units_by_seed, X):
        d = {}
        e = {}
        for s in SEEDS:
            ev = derive_eval(units_by_seed[s], f"{X}-{s}", with_unit_checks=False)
            bydom = d1_by_domain(ev["d1"], Nev["d1"], f"{X}-{s}")
            flat = [x for i, x in enumerate(u["nll"] - Nev["d1"][i]["nll"] for i, u in enumerate(ev["d1"]))]
            d[s] = flat
            e[s] = [Nev["d2c"][i] - ev["d2c"][i] for i in range(800)]
            rd = rec_block["per_unit"][s]["d"]
            re_ = rec_block["per_unit"][s]["e"]
            nb = 0
            for i in range(400):
                nb += not BK.cmp(f"{X}.per_unit.{s}.d[{i}]", rd[i], flat[i], quiet=True)
            for i in range(800):
                nb += not BK.cmp(f"{X}.per_unit.{s}.e[{i}]", re_[i], e[s][i], quiet=True)
            print(f"   {X}.per_unit.{s}: 1200 values compared, mismatches {nb}")
        dom_of = [u["domain"] for u in Nev["d1"]]
        d["avg"] = [(d["101"][i] + d["202"][i] + d["303"][i]) / 3 for i in range(400)]
        e["avg"] = [(e["101"][i] + e["202"][i] + e["303"][i]) / 3 for i in range(800)]
        results = {}
        for metric in ["D1-all", "D1-diff", "D1-same", "D2"]:
            pts = {}
            for s in SEEDS + ["avg"]:
                purpose = f"{X}-N:DEV:{metric}:-:{s}"
                if metric == "D2":
                    point = sum(e[s]) / 800
                    reps = boot_items(e[s], purpose)
                    units = 800
                else:
                    bydom = {dd: [d[s][i] for i in range(400) if dom_of[i] == dd] for dd in DOMAINS}
                    doms = METRIC_DOMAINS[metric]
                    point = sum(sum(bydom[dd]) / len(bydom[dd]) for dd in doms) / len(doms)
                    reps = boot_d1(bydom, doms, purpose)
                    units = 400
                lo, hi = ci(reps)
                rec = rec_block["metrics"][metric][s]
                BK.cmp(f"{X}.metrics.{metric}.{s}.purpose", rec["purpose"], purpose)
                BK.cmp(f"{X}.metrics.{metric}.{s}.point", rec["point"], point)
                BK.cmp(f"{X}.metrics.{metric}.{s}.ci_low", rec["ci_low"], lo)
                BK.cmp(f"{X}.metrics.{metric}.{s}.ci_high", rec["ci_high"], hi)
                BK.cmp(f"{X}.metrics.{metric}.{s}.replicates", rec["replicates"], B, quiet=True)
                BK.cmp(f"{X}.metrics.{metric}.{s}.units", rec["units"], units, quiet=True)
                BK.cmp(f"{X}.metrics.{metric}.{s}.ci_percentiles", rec["ci_percentiles"], [2.5, 97.5], quiet=True)
                if metric != "D2":
                    BK.cmp(f"{X}.metrics.{metric}.{s}.domains", rec["domains"], METRIC_DOMAINS[metric], quiet=True)
                pts[s] = (point, lo, hi)
            sp = [pts[s][0] for s in SEEDS]
            ss = rec_block["metrics"][metric]["seed_spread"]
            BK.cmp(f"{X}.metrics.{metric}.seed_spread.min", ss["min"], min(sp))
            BK.cmp(f"{X}.metrics.{metric}.seed_spread.max", ss["max"], max(sp))
            BK.cmp(f"{X}.metrics.{metric}.seed_spread.sd", ss["sd"], statistics.stdev(sp))
            results[metric] = pts
        return results

    print("-- Z0 damage (bootstrap, 16 CIs)")
    zres = damage_block(gd["z0"]["damage"], ZU, "Z0")
    print("-- P+ damage (bootstrap, 16 CIs)")
    pres = damage_block(gd["p_plus"], PU, "P+")
    # P+ run summary D1 values equal the gate-D points
    for s in SEEDS:
        sm_ = runs[f"P+-seed{s}"]["dose_points"][0]["summary"]["damage"]
        BK.cmp(f"P+-seed{s} run summary D1-diff == gate D point", sm_["D1-diff"]["dnll"], pres["D1-diff"][s][0])
        BK.cmp(f"P+-seed{s} run summary D2 damage == gate D point", sm_["D2"]["damage"], pres["D2"][s][0])
    # reproducibility G-D4
    rp = gd["reproducibility"]
    BK.cmp("reproducibility.run", rp["run"], "P+-seed101")
    BK.cmp("reproducibility.state_sha256_saved == P+-seed101 checkpoint", rp["state_sha256_saved"], runs["P+-seed101"]["checkpoints"][0]["state_sha256"])
    BK.cmp("reproducibility.state_sha256_equal", rp["state_sha256_equal"], rp["state_sha256_saved"] == rp["state_sha256_reloaded"])
    derive_eval(rp["evaluation_after_reload"], "G-D4.after_reload")
    consistency(rp["evaluation_after_reload"], "G-D4.after_reload")
    rr = cmp_eval_pair(PU["101"], rp["evaluation_after_reload"], "G-D4")
    for k, v in rr.items():
        BK.cmp(f"reproducibility.units.{k}", rp["units"][k], v)
    # noise sigma_N
    print("-- noise sigma_N (bootstrap, 4)")
    nby = d1_by_domain(Nev["d1"])
    sig = {}
    for metric in ["D1-all", "D1-diff", "D1-same", "D2"]:
        purpose = f"N:DEV:{metric}:level"
        if metric == "D2":
            vals = [float(c) for c in Nev["d2c"]]
            level = sum(vals) / 800
            reps = boot_items(vals, purpose)
        else:
            doms = METRIC_DOMAINS[metric]
            level = sum(sum(nby[dd]) / len(nby[dd]) for dd in doms) / len(doms)
            reps = boot_d1(nby, doms, purpose)
        sd = statistics.stdev(reps)
        sig[metric] = sd
        rec = gd["noise"][metric]
        BK.cmp(f"noise.{metric}.purpose", rec["purpose"], purpose)
        BK.cmp(f"noise.{metric}.level", rec["level"], level)
        BK.cmp(f"noise.{metric}.sigma_N", rec["sigma_N"], sd)
        BK.cmp(f"noise.{metric}.m", rec["m"], 2.0 * sd)
        BK.cmp(f"noise.{metric}.replicates", rec["replicates"], B)
    # g_d5 in gate D
    for s in SEEDS:
        BK.cmp(f"gate_d.g_d5.{s}.D1-diff", gd["g_d5"][s]["D1-diff"], pres["D1-diff"][s][0])
        BK.cmp(f"gate_d.g_d5.{s}.D2", gd["g_d5"][s]["D2"], pres["D2"][s][0])
    # conditions
    m_ = {k: 2.0 * v for k, v in sig.items()}
    d1c = {
        "G-D2 m(D1-all) <= 0.1": m_["D1-all"] <= 0.1,
        "G-D2 m(D1-diff) <= 0.1": m_["D1-diff"] <= 0.1,
        "G-D2 m(D1-same) <= 0.2": m_["D1-same"] <= 0.2,
        "G-D2 sigma_N(D1-all) finite and > 0": math.isfinite(sig["D1-all"]) and sig["D1-all"] > 0,
        "G-D2 sigma_N(D1-diff) finite and > 0": math.isfinite(sig["D1-diff"]) and sig["D1-diff"] > 0,
        "G-D2 sigma_N(D1-same) finite and > 0": math.isfinite(sig["D1-same"]) and sig["D1-same"] > 0,
        "G-D3 P+ D1-diff CI95 lower > 0": pres["D1-diff"]["avg"][1] > 0,
        "G-D3 P+ D1-diff every seed >= 0.5": all(pres["D1-diff"][s][0] >= 0.5 for s in SEEDS),
        "G-D3 P+ D1-diff seed-average >= 1": pres["D1-diff"]["avg"][0] >= 1.0,
    }
    d2c = {
        "G-D2 sigma_N(D2) finite and > 0": math.isfinite(sig["D2"]) and sig["D2"] > 0,
        "G-D3 P+ D2 CI95 lower > 0": pres["D2"]["avg"][1] > 0,
        "G-D3 P+ D2 every seed > 0": all(pres["D2"][s][0] > 0 for s in SEEDS),
        "G-D3 P+ D2 seed-average >= 0.05": pres["D2"]["avg"][0] >= 0.05,
    }
    for k, v in d1c.items():
        BK.cmp(f"gate_d.d1_conditions[{k}]", gd["gate_d"]["d1_conditions"].get(k), v)
    for k, v in d2c.items():
        BK.cmp(f"gate_d.d2_conditions[{k}]", gd["gate_d"]["d2_conditions"].get(k), v)
    BK.cmp("gate_d.d1_conditions key set", sorted(gd["gate_d"]["d1_conditions"]), sorted(d1c))
    BK.cmp("gate_d.d2_conditions key set", sorted(gd["gate_d"]["d2_conditions"]), sorted(d2c))
    zd1 = all(abs(zres[mm][s][0]) <= 1e-5 for mm in ("D1-all", "D1-diff", "D1-same") for s in SEEDS)
    gd1 = all(gd["z0"][s]["parameters"]["all_equal"] for s in SEEDS) and all(cmp_eval_pair(ZU[s], NU, "")["satisfied"] for s in SEEDS) and zd1
    gd4 = rr["satisfied"] and rp["state_sha256_equal"]
    allc = {**d1c, **d2c}
    gd2 = all(v for k, v in allc.items() if k.startswith("G-D2"))
    gd3 = all(v for k, v in allc.items() if k.startswith("G-D3"))
    cond = {"G-D1": gd1, "G-D2": gd2, "G-D3": gd3, "G-D4": gd4}
    for k, v in cond.items():
        BK.cmp(f"gate_d.conditions.{k}", gd["gate_d"]["conditions"][k], v)
    gpass = gd1 and gd4 and all(d1c.values())
    BK.cmp("gate_d.gate_d_status", gd["gate_d"]["gate_d_status"], "PASS" if gpass else "PIPELINE_NOT_QUALIFIED")
    BK.cmp("gate_d.d2_status", gd["gate_d"]["d2_status"], "QUALIFIED" if all(d2c.values()) else "D2_NOT_QUALIFIED")
    BK.cmp("gate_d.st14", gd["gate_d"]["st14"], not gpass)
    BK.cmp("gate_d.reasons", gd["gate_d"]["reasons"], [])
    BK.cmp("Z0 |D1-*| <= 1e-5 all seeds (G-D1 consequence)", zd1, True)

    # ------------------------------------------------------------ margin
    BK.section("step 5: margin_record.json (MARGIN_RECORD, m = 2 sigma_N)")
    mg = mr["margin"]
    BK.cmp("margin.formula", mg["formula"], "m(M) = 2 * sigma_N(M)")
    BK.cmp("margin.multiplier", mg["multiplier"], 2.0)
    for k in ["D1-all", "D1-diff", "D1-same", "D2"]:
        BK.cmp(f"margin.sigma_N.{k} (recomputed)", mg["sigma_N"][k], sig[k])
        BK.cmp(f"margin.sigma_N.{k} == gate_d noise", mg["sigma_N"][k], gd["noise"][k]["sigma_N"])
        BK.cmp(f"margin.m.{k} == 2*sigma_N (recomputed)", mg["m"][k], 2.0 * sig[k])
    ic = mg["input_record"]["commit"]
    blob = subprocess.run(["git", "-C", CLONE, "show", f"{ic}:metrix/e1-v1/results/gate_d_record.json"], capture_output=True).stdout
    BK.cmp("margin.input_record.sha256 == sha256(gate_d_record.json @ input commit)", mg["input_record"]["sha256"], hashlib.sha256(blob).hexdigest())
    with _open(os.path.join(RES, "gate_d_record.json"), "rb") as f:
        BK.cmp("gate_d_record.json at HEAD unchanged since input commit", hashlib.sha256(f.read()).hexdigest(), mg["input_record"]["sha256"])
    anc = subprocess.run(["git", "-C", CLONE, "merge-base", "--is-ancestor", ic, "HEAD"]).returncode == 0
    BK.cmp("margin.input_record.commit is an ancestor of HEAD", anc, True)
    mc = subprocess.run(["git", "-C", CLONE, "log", "--format=%H %cI", "--diff-filter=A", "--", "metrix/e1-v1/results/margin_record.json"], capture_output=True, text=True).stdout.split("\n")[0]
    rc = subprocess.run(["git", "-C", CLONE, "log", "--format=%H %cI", "--diff-filter=A", "--", "metrix/e1-v1/results/runs/F-seed101.json"], capture_output=True, text=True).stdout.split("\n")[0]
    print(f"info: last commit adding margin_record.json: {mc}; last commit adding runs/F-seed101.json: {rc}")
    BK.cmp("margin_record.json commit is an ancestor of the commit adding runs/F-seed101.json (ST15 order)",
           subprocess.run(["git", "-C", CLONE, "merge-base", "--is-ancestor", mc.split()[0], rc.split()[0]]).returncode == 0, True)

    # ------------------------------------------------------------ Gate 0
    BK.section("step 7: gate0_record.json (Gate 0)")
    d0 = {m: {s: EV[(f"{m}-seed{s}", 11)] for s in SEEDS} for m in ("F", "S", "Y")}
    vals = g0["values"]
    # G0.1
    leak_ok = s1["leakage"]["result"] == "PASS" and all(c["within_limit"] for c in s1["leakage"]["checks"].values())
    BK.cmp("G0.1.leakage_result", vals["G0.1"]["leakage_result"], "PASS" if leak_ok else "FAIL")
    BK.cmp("G0.1.over_limit", vals["G0.1"]["over_limit"], [k for k, c in s1["leakage"]["checks"].items() if not c["within_limit"]])
    # G0.2
    allfin = is_finite_tree(NU) and all(r["finite"] for r in runs.values()) and is_finite_tree(g0["g08_second_evaluations"]) and is_finite_tree(gd["reproducibility"])
    BK.cmp("G0.2.all_finite", vals["G0.2"]["all_finite"], allfin)
    BK.cmp("G0.2.nonfinite", vals["G0.2"]["nonfinite"], [])
    for k, v in g03.items():
        BK.cmp(f"G0.3.{k}", vals["G0.3"][k], float(v))
    # G0.4
    cbs = {s: fact_summary(d0["F"][s])["acc_cb"] for s in SEEDS}
    for s in SEEDS:
        BK.cmp(f"G0.4.acc_cb_by_seed.{s}", vals["G0.4"]["acc_cb_by_seed"][s], float(cbs[s]))
    # fact comparisons
    comps = {}
    for X in ("F", "S", "Y"):
        for s in SEEDS + ["avg"]:
            if s == "avg":
                sx = {f: (d0[X]["101"]["score"][f] + d0[X]["202"]["score"][f] + d0[X]["303"]["score"][f]) / 3 for f in FACTS}
            else:
                sx = d0[X][s]["score"]
            for kind, group, name in (("N", LEARNED, f"{X}-N"), ("Spill", UNREAD, f"Spill-{X}")):
                dfs = {f: sx[f] - Nev["score"][f] for f in group}
                pe = mean_fr(dfs.values())
                bys = {st: [float(dfs[f]) for f in group if stratum(f) == st] for st in ("natural", "random")}
                purpose = f"{name}:DEV:{s}"
                reps = boot_facts(bys, purpose)
                lo, hi = ci(reps)
                key = f"{name}:{s}"
                rec = g0["comparisons"][key]
                BK.cmp(f"comparisons.{key}.purpose", rec["purpose"], purpose)
                BK.cmp(f"comparisons.{key}.point_exact", rec["point_exact"], pe)
                BK.cmp(f"comparisons.{key}.point", rec["point"], float(pe))
                BK.cmp(f"comparisons.{key}.ci_low", rec["ci_low"], lo)
                BK.cmp(f"comparisons.{key}.ci_high", rec["ci_high"], hi)
                BK.cmp(f"comparisons.{key}.units", rec["units"], len(group), quiet=True)
                BK.cmp(f"comparisons.{key}.units_per_stratum", rec["units_per_stratum"], {"natural": len(bys["natural"]), "random": len(bys["random"])}, quiet=True)
                BK.cmp(f"comparisons.{key}.replicates", rec["replicates"], B, quiet=True)
                BK.cmp(f"comparisons.{key}.ci_percentiles", rec["ci_percentiles"], [2.5, 97.5], quiet=True)
                comps[key] = (pe, lo, hi)
    BK.cmp("comparisons key set", sorted(g0["comparisons"]), sorted(comps))
    accs = {s: fact_summary(d0["F"][s])["acq"] for s in SEEDS}
    acc_avg = (accs["101"] + accs["202"] + accs["303"]) / 3
    BK.cmp("G0.5.acc_avg", vals["G0.5"]["acc_avg"], float(acc_avg))
    for s in SEEDS:
        BK.cmp(f"G0.5.delta_by_seed.{s}", vals["G0.5"]["delta_by_seed"][s], float(comps[f"F-N:{s}"][0]))
    for gk, ck in (("G0.5", "F-N:avg"), ("G0.6", "S-N:avg"), ("G0.7", "Y-N:avg")):
        da = vals[gk]["delta_avg"]
        BK.cmp(f"{gk}.delta_avg == comparisons[{ck}]", da, g0["comparisons"][ck], quiet=True)
        BK.cmp(f"{gk}.delta_avg.point", da["point"], float(comps[ck][0]))
        BK.cmp(f"{gk}.delta_avg.ci_low", da["ci_low"], comps[ck][1])
        BK.cmp(f"{gk}.delta_avg.ci_high", da["ci_high"], comps[ck][2])
    for gk, ck in (("G0.6", "S-N:avg"), ("G0.7", "Y-N:avg")):
        BK.cmp(f"{gk}.point", vals[gk]["point"], float(comps[ck][0]))
        BK.cmp(f"{gk}.ci_high", vals[gk]["ci_high"], comps[ck][2])
    # G0.8
    g08ok = {}
    for s in SEEDS:
        se = g0["g08_second_evaluations"][s]
        derive_eval(se, f"G0.8.second.{s}")
        consistency(se, f"G0.8.second.{s}")
        rr8 = cmp_eval_pair(runs[f"F-seed{s}"]["dose_points"][6]["units"], se, f"G0.8-{s}")
        for k, v in rr8.items():
            BK.cmp(f"G0.8.checkpoints.{s}.{k}", vals["G0.8"]["checkpoints"][s][k], v)
        g08ok[s] = rr8["satisfied"]
    # G0.9
    a32 = [fact_summary(EV[(f"F-seed{s}", 32)])["acq"] for s in SEEDS]
    BK.cmp("G0.9.acc_avg_F_at_32_passes", vals["G0.9"]["acc_avg_F_at_32_passes"], float(sum(a32, Fr(0)) / 3))
    BK.cmp("G0.9.report_only", vals["G0.9"]["report_only"], True)
    # S own mapping, AllCorrect
    for s in SEEDS:
        ev = d0["S"][s]
        som = {"acc_cb": mean_fr(ev["s_map_cb"][f] for f in LEARNED), "acc_qa_learned": mean_fr(ev["s_map_score"][f] for f in LEARNED), "facts": len(ev["s_map_cb"])}
        for k, v in som.items():
            BK.cmp(f"S_own_mapping.{s}.{k}", vals["S_own_mapping"][s][k], v)
    BK.cmp("AllCorrect_DEV.N", vals["AllCorrect_DEV"]["N"], nfs["all_correct_learned"])
    for X in ("F", "S", "Y"):
        for s in SEEDS:
            BK.cmp(f"AllCorrect_DEV.{X}-seed{s}", vals["AllCorrect_DEV"][f"{X}-seed{s}"], fact_summary(d0[X][s])["all_correct_learned"])
    # d0_damage
    for X in ("F", "S", "Y"):
        per = {s: damage_summary(d0[X][s], Nev) for s in SEEDS}
        for s in SEEDS:
            for mm, dd in per[s].items():
                for kk, vv in dd.items():
                    BK.cmp(f"d0_damage.{X}.{s}.{mm}.{kk}", g0["d0_damage"][X][s][mm][kk], vv)
        for mm in per["101"]:
            if mm == "D2":
                BK.cmp(f"d0_damage.{X}.avg.D2.acc_d2", g0["d0_damage"][X]["avg"]["D2"]["acc_d2"], sum(per[s]["D2"]["acc_d2"] for s in SEEDS) / 3)
                BK.cmp(f"d0_damage.{X}.avg.D2.damage", g0["d0_damage"][X]["avg"]["D2"]["damage"], sum(per[s]["D2"]["damage"] for s in SEEDS) / 3)
            else:
                av = sum(per[s][mm]["dnll"] for s in SEEDS) / 3
                BK.cmp(f"d0_damage.{X}.avg.{mm}.dnll", g0["d0_damage"][X]["avg"][mm]["dnll"], av)
                BK.cmp(f"d0_damage.{X}.avg.{mm}.ppl_degradation_pct", g0["d0_damage"][X]["avg"][mm]["ppl_degradation_pct"], 100.0 * (math.exp(av) - 1.0))
    # conditions
    c = {
        "G0.1": leak_ok,
        "G0.2": allfin,
        "G0.3": g03_holds,
        "G0.4": all(cbs[s] >= Fr("0.90") for s in SEEDS),
        "G0.5": acc_avg >= Fr("0.70") and comps["F-N:avg"][1] > 0 and all(comps[f"F-N:{s}"][0] > 0 for s in SEEDS),
        "G0.6": comps["S-N:avg"][0] <= Fr("0.05") and comps["S-N:avg"][2] <= 0.12,
        "G0.7": comps["Y-N:avg"][0] <= Fr("0.05") and comps["Y-N:avg"][2] <= 0.12,
        "G0.8": all(g08ok.values()),
    }
    for k, v in c.items():
        BK.cmp(f"gate0.conditions.{k}.satisfied", g0["gate0"]["conditions"][k]["satisfied"], v)
    BK.cmp("gate0.conditions key set", sorted(g0["gate0"]["conditions"]), sorted(c))
    BK.cmp("gate0.gate0_status", g0["gate0"]["gate0_status"], "PASS" if all(c.values()) else "PIPELINE_NOT_QUALIFIED")
    BK.cmp("gate0.reasons", g0["gate0"]["reasons"], [])
    # ST3 (F seed 101 at d0)
    st3 = fact_summary(d0["F"]["101"])
    BK.cmp("ST3 not triggered: Acc_CB(F101@d0) >= 0.90 and Acq(F101@d0) >= 0.70", st3["acc_cb"] >= Fr("0.9") and st3["acq"] >= Fr("0.7"), True)

    # ------------------------------------------------------------ selection freeze
    BK.section("step 9: selection_freeze_record.json (iso points, DEV comparisons, G-D5, TEST checkpoints)")
    curves = {}
    for X in ("F", "L", "A"):
        for s in SEEDS:
            curves[(X, s)] = [fact_summary(EV[(f"{X}-seed{s}", k)])["acq"] for k in CURVE_PASSES]
            for j, a in enumerate(curves[(X, s)]):
                BK.cmp(f"curves.{X}.{s}[{j}]", sf["curves"][X][s][j], a, quiet=True)
        BK.cmp(f"curves.{X} lengths", [len(sf["curves"][X][s]) for s in SEEDS], [10, 10, 10])
    print("   curves: 90 Acq values compared (quiet unless mismatch)")
    comparable = {}
    test_ckpts = []
    for X in ("F", "L", "A"):
        for ts, t in T_POINTS:
            seed_states = []
            for s in SEEDS:
                a = curves[(X, s)]
                jstar = None
                for j in range(2, 11):
                    if a[j - 2] < t <= a[j - 1]:
                        jstar = j
                        break
                rec = sf["iso"][X][ts]["seeds"][s]
                lab = f"iso.{X}.{ts}.{s}"
                if jstar is None:
                    exp = {"j_star": None, "reason": "never crossed t from below", "status": "NOT_REACHED"}
                    BK.cmp(f"{lab}", rec, exp)
                    seed_states.append(None)
                    continue
                alo, ahi = a[jstar - 2], a[jstar - 1]
                if t - alo > TAU_DEV or ahi - t > TAU_DEV:
                    exp = {"a_hi": fstr(ahi), "a_lo": fstr(alo), "j_star": jstar,
                           "reason": f"tau_DEV: t - a_lo = {t - alo}, a_hi - t = {ahi - t}, tau {TAU_DEV}", "status": "NOT_REACHED"}
                    BK.cmp(f"{lab}", rec, exp)
                    seed_states.append(None)
                    continue
                w = (t - alo) / (ahi - alo)
                run = runs[f"{X}-seed{s}"]

                def end(jj):
                    p = run["dose_points"][jj - 1]
                    return {"acq": fstr(a[jj - 1]), "dose_index": jj, "passes": CURVE_PASSES[jj - 1],
                            "state_sha256": p["checkpoint"]["state_sha256"] if p["checkpoint"] else None}
                exp = {"hi": end(jstar), "j_star": jstar, "lo": end(jstar - 1), "reason": None, "status": "BRACKETED",
                       "w": fstr(w), "w_float": float(w)}
                BK.cmp(f"{lab}.status/j_star/w/lo/hi", {k: rec.get(k) for k in exp if k != "w_float"}, {k: v for k, v in exp.items() if k != "w_float"})
                BK.cmp(f"{lab}.w_float", rec.get("w_float"), float(w))
                BK.cmp(f"{lab}.w in (0,1]", Fr(0) < w <= Fr(1), True, quiet=True)
                BK.cmp(f"{lab}.both bracket checkpoints saved", exp["hi"]["state_sha256"] is not None and exp["lo"]["state_sha256"] is not None, True)
                seed_states.append((exp["lo"]["state_sha256"], exp["hi"]["state_sha256"]))
            st = "COMPARABLE" if all(x is not None for x in seed_states) else "NOT_REACHED"
            BK.cmp(f"iso.{X}.{ts}.status", sf["iso"][X][ts]["status"], st)
            BK.cmp(f"comparable.{X}.{ts}", sf["comparable"][X][ts], st)
            comparable[(X, ts)] = st
            if st == "COMPARABLE":
                for lo_, hi_ in seed_states:
                    test_ckpts += [lo_, hi_]
    any_comp = any(v != "NOT_REACHED" for v in comparable.values())
    if any_comp:
        BK.note_nr("dev_comparisons values", "some (method, t) comparable: comparison CIs not implemented in this steps1-9 check")
    # DEV comparisons (all NOT_REACHED expected when no method is comparable)
    exp_cmp = {}
    metrics7 = ["D1-all", "D1-books", "D1-c4", "D1-diff", "D1-same", "D1-wikitext", "D2"]
    for X in ("L", "A"):
        for mm in metrics7:
            for ts, _ in T_POINTS:
                stx = "NOT_REACHED" if (comparable[(X, ts)] == "NOT_REACHED" or comparable[("F", ts)] == "NOT_REACHED") else None
                exp_cmp[f"{X}-F:DEV:{mm}:{ts}"] = {"status": stx, "word": None}
    exp_dmg = {}
    for X in ("F", "L", "A"):
        for mm in metrics7:
            for ts, _ in T_POINTS:
                exp_dmg[f"{X}-N:DEV:{mm}:{ts}"] = {"status": "NOT_REACHED" if comparable[(X, ts)] == "NOT_REACHED" else None, "word": None}
    BK.cmp("dev_comparisons.comparisons key set (42)", sorted(sf["dev_comparisons"]["comparisons"]), sorted(exp_cmp))
    BK.cmp("dev_comparisons.damage key set (63)", sorted(sf["dev_comparisons"]["damage"]), sorted(exp_dmg))
    for k, v in exp_cmp.items():
        BK.cmp(f"dev_comparisons.comparisons[{k}]", sf["dev_comparisons"]["comparisons"].get(k), v)
    for k, v in exp_dmg.items():
        BK.cmp(f"dev_comparisons.damage[{k}]", sf["dev_comparisons"]["damage"].get(k), v)
    BK.cmp("test_checkpoints (bracket checkpoints of comparable (X,t), dedup)", sf["test_checkpoints"], sorted(set(test_ckpts)))
    for k in ["D1-all", "D1-diff", "D1-same", "D2"]:
        BK.cmp(f"selection.margins.{k}", sf["margins"][k], mg["m"][k])
    BK.cmp("selection.d2_status", sf["d2_status"], gd["gate_d"]["d2_status"])
    # G-D5
    models = [f"P+-seed{s}@11" for s in SEEDS]
    pairs = [(pres["D1-diff"][s][0], pres["D2"][s][0]) for s in SEEDS]
    for X, kind in (("F", "c"), ("S", "1"), ("Y", "1"), ("L", "c"), ("A", "c")):
        for s in SEEDS:
            if kind == "c":
                for j, k in enumerate(CURVE_PASSES, 1):
                    models.append(f"{X}-seed{s}@{j}")
                    dd = damage_summary(EV[(f"{X}-seed{s}", k)], Nev)
                    pairs.append((dd["D1-diff"]["dnll"], dd["D2"]["damage"]))
            else:
                models.append(f"{X}-seed{s}@11")
                dd = damage_summary(EV[(f"{X}-seed{s}", 11)], Nev)
                pairs.append((dd["D1-diff"]["dnll"], dd["D2"]["damage"]))
    g5 = sf["g_d5"]
    BK.cmp("g_d5.models", g5["models"], models)
    BK.cmp("g_d5.n", g5["n"], len(models))
    nbad = 0
    for i, (x, y) in enumerate(pairs):
        nbad += not BK.cmp(f"g_d5.pairs[{i}].D1-diff", g5["pairs"][i][0], x, quiet=True)
        nbad += not BK.cmp(f"g_d5.pairs[{i}].D2", g5["pairs"][i][1], y, quiet=True)
    print(f"   g_d5.pairs: {2 * len(pairs)} values compared, mismatches {nbad}")

    def avg_ranks(v):
        idx = sorted(range(len(v)), key=lambda i: v[i])
        rk = [0.0] * len(v)
        i = 0
        while i < len(v):
            j = i
            while j + 1 < len(v) and v[idx[j + 1]] == v[idx[i]]:
                j += 1
            for k in range(i, j + 1):
                rk[idx[k]] = (i + j) / 2 + 1
            i = j + 1
        return rk

    rx = avg_ranks([p[0] for p in pairs])
    ry = avg_ranks([p[1] for p in pairs])
    mx_, my_ = sum(rx) / len(rx), sum(ry) / len(ry)
    cov = sum((a - mx_) * (b - my_) for a, b in zip(rx, ry))
    rho = cov / math.sqrt(sum((a - mx_) ** 2 for a in rx) * sum((b - my_) ** 2 for b in ry))
    BK.cmp("g_d5.spearman_d1diff_d2 (average ranks)", g5["spearman_d1diff_d2"], rho)
    BK.cmp("g_d5.report_only", g5["report_only"], True)

    # ------------------------------------------------------------ step 1
    BK.section("step 1: step1_record.json (data hashes, templates, L1-L8 DEV)")
    for fn, spec in dm["files"].items():
        if spec.get("reference_canonical_sha256") is None:
            continue
        BK.cmp(f"step1.files[{fn}].canonical_sha256 == DATA_MANIFEST reference", s1["files"][fn]["canonical_sha256"], spec["reference_canonical_sha256"])
        BK.cmp(f"step1.content_hashes[file:{fn}]", s1["content_hashes"][f"file:{fn}"], spec["reference_canonical_sha256"], quiet=True)
    BK.cmp("step1.files key set (9 non-TEST + pilot_facts)", sorted(s1["files"]), sorted([k for k, v in dm["files"].items() if v.get("reference_canonical_sha256")] + ["pilot_facts.jsonl"]))
    BK.cmp("step1.content_hashes.facts (protocol 2.2)", s1["content_hashes"]["facts"], "0fc5ad819500e8a9f56771405af67d0fa71bafabba25bf8f4c3e5b6d684e01f4")
    BK.cmp("step1.content_hashes.pilot_facts (protocol 2.2)", s1["content_hashes"]["pilot_facts"], "406c8801c5b69ed235cbe516658ad9ee3e3a8cfe8e4e348a0c1fd7952f2e6b97")
    BK.cmp("step1.content_hashes.anchor_texts (protocol 2.6)", s1["content_hashes"]["anchor_texts"], "8828bc4fcc5a3552778839f97909f072050431dd6f74dd08ef47602da11b2408")
    BK.note_nr("step1 data file hashes", "data files are only in <work>; compared recorded hashes with the frozen references only")
    BK.cmp("step1.input_sha256.eval_sets (protocol 7.2 / DAMAGE_MANIFEST)", s1["data_generation"]["input_sha256"]["eval_sets"],
           "8816fe5a39d8b89e8c4203bf7d660e798faa471d2b72b5ce43c411cf5925a155")
    BK.cmp("step1.input_sha256.d2_dev_source (protocol 7.1)", s1["data_generation"]["input_sha256"]["d2_dev_source"], "66cdf0b090ccb657d18d13cd81e31fdc55c3467da9642ffb178653268a97c8ef")
    BK.cmp("step1.input_sha256.d2_test_source (protocol 7.1; whole-file hash only)", s1["data_generation"]["input_sha256"]["d2_test_source"], "74a41822ce7d3def56e1682f958469c04642a5336a5ce912fa375fdb90fb25d7")
    tok = dm["model"]["tokenizer"]["files_sha256"]
    for k, v in tok.items():
        BK.cmp(f"step1.input_sha256.qwen:{k} == DATA_MANIFEST model.tokenizer", s1["data_generation"]["input_sha256"].get(f"qwen:{k}"), v)
    dgs = s1["data_generation"]
    BK.cmp("step1.d2_letter_ids (protocol 0)", dgs["d2_letter_ids"], {"A": 362, "B": 425, "C": 356, "D": 422})
    BK.cmp("step1.d2_test_source_rows_footer (protocol 7.1)", dgs["d2_test_source_rows_footer"], 14042)
    BK.cmp("step1.d1_dev.kept", dgs["d1_dev"]["kept"], {"books": 100, "c4": 100, "fineweb": 100, "wikitext": 100})
    BK.cmp("step1.d1_dev.parsed_rows", dgs["d1_dev"]["parsed_rows"], 400)
    BK.cmp("step1.d1_test_rows_after_skip (200 - 25)", dgs["d1_test_rows_after_skip"], {d: dgs["eval_sets_rows_by_domain_split"][f"{d}/test"] - 25 for d in DOMAINS})
    BK.cmp("step1.d2_dev.items", dgs["d2_dev"]["items"], 800)
    BK.cmp("step1.d2_dev.rows_visited == items + excluded", dgs["d2_dev"]["rows_visited"], 800 + sum(dgs["d2_dev"]["excluded"].values()) if dgs["d2_dev"]["excluded"] else 800)
    yr = dgs["y_ratio"]
    BK.cmp("step1.y_ratio.ratio == Y/F", yr["ratio"], yr["Y_tokens"] / yr["F_tokens"])
    BK.cmp("step1.y_ratio.ratio_without_endoftext", yr["ratio_without_endoftext"], yr["Y_tokens_without_endoftext"] / yr["F_tokens_without_endoftext"])
    BK.cmp("step1.y_ratio within [0.80, 1.25]", 0.80 <= yr["ratio"] <= 1.25, True)
    BK.cmp("step1.y_ratio.F_tokens == accounting fact tokens per pass", yr["F_tokens"], runs["F-seed101"]["dose_points"][0]["accounting"]["fact_tokens"])
    BK.cmp("step1.rows", dgs["rows"], {"anchor_text.jsonl": 512, "candidates.json": 320, "d2_dev.jsonl": 800, "dev_qa.jsonl": 640, "facts.jsonl": 320,
                                        "general_dev.jsonl": 400, "pilot_facts.jsonl": 160, "train_F.jsonl": 240, "train_S.jsonl": 240, "train_Y.jsonl": 480})
    # templates (SPLIT_MANIFEST normalization) and L1, L2
    import re
    tpls = sm["templates"]
    norm = {}
    for t in tpls:
        x = t["text"].replace("{E}", "<ENTITY>").replace("{A}", "<ANSWER>").lower()
        x = re.sub(r"[^a-z0-9<> ]", " ", x)
        x = re.sub(r" +", " ", x).strip()
        norm[t["template_id"]] = x
        BK.cmp(f"template {t['template_id']} normalized", t["normalized"], x, quiet=True)
        BK.cmp(f"template {t['template_id']} normalized_sha256", t["normalized_sha256"], hashlib.sha256(x.encode("utf-8")).hexdigest(), quiet=True)
    BK.cmp("templates count", len(tpls), 32)
    tset = hashlib.sha256("\n".join(sorted(hashlib.sha256(norm[t["template_id"]].encode()).hexdigest() for t in tpls)).encode()).hexdigest()
    BK.cmp("template_set_sha256 (recomputed from texts)", sm["template_freeze"]["template_set_sha256"], tset)
    BK.cmp("template_set_sha256 == protocol 2.4", tset, "2b52411326c218e9c51d947b2f4e0d77b0cdd5d6237f9ce25b57a872c48ce28f")
    sets = {}
    for t in tpls:
        sets.setdefault(t["set"], set()).add(t["normalized_sha256"])
    names = sorted(sets)
    shared = sorted(set().union(*[sets[a] & sets[b] for i, a in enumerate(names) for b in names[i + 1:]]))
    BK.cmp("L1 value (recomputed)", s1["leakage"]["checks"]["L1"]["value"], len(shared))
    best = (0.0, None)

    def g4(s):
        w = s.split()
        return {tuple(w[i:i + 4]) for i in range(len(w) - 3)}
    for i, a in enumerate(tpls):
        for b in tpls[i + 1:]:
            if a["set"] == b["set"]:
                continue
            A_, B_ = g4(norm[a["template_id"]]), g4(norm[b["template_id"]])
            if not A_ and not B_:
                continue
            j = len(A_ & B_) / len(A_ | B_)
            if j > best[0]:
                best = (j, [a["template_id"], b["template_id"]])
    BK.cmp("L2 value (recomputed max Jaccard of word 4-grams)", s1["leakage"]["checks"]["L2"]["value"], best[0])
    print(f"info: L2 max pair (first found): {best[1]}; recorded pair {s1['leakage']['checks']['L2']['detail']['pair']}")
    for k, c in s1["leakage"]["checks"].items():
        v = c["value"]
        within = all(x <= c["limit"] for x in (v.values() if isinstance(v, dict) else [v]))
        BK.cmp(f"step1.leakage.{k}.within_limit (value {v} <= limit {c['limit']})", c["within_limit"], within)
    BK.cmp("step1.leakage checks present L1..L8", sorted(s1["leakage"]["checks"]), ["L1", "L2", "L3a", "L3b", "L4", "L5", "L6", "L7", "L8"])
    BK.cmp("step1.leakage.result", s1["leakage"]["result"], "PASS" if leak_ok else "FAIL")
    BK.cmp("step1.leakage.part", s1["leakage"]["part"], "dev")
    BK.note_nr("step1 L3a-L8 DEV counts", "need the generated data in <work>; recorded values, limits and within_limit flags checked only (L1, L2 recomputed from SPLIT_MANIFEST templates)")
    # frozen files (ST12 (2))
    pfz = subprocess.run(["git", "-C", CLONE, "show", "HEAD:metrix/e1-v1/PROTOCOL_FROZEN"], capture_output=True).stdout
    BK.cmp("PROTOCOL_FROZEN sha256 == step1 record", hashlib.sha256(pfz).hexdigest(), s1["environment"]["protocol_frozen"]["PROTOCOL_FROZEN_sha256"])
    fc = s1["environment"]["protocol_frozen"]["commit"]
    for path, h in s1["environment"]["protocol_frozen"]["file_sha256"].items():
        at_frozen = hashlib.sha256(subprocess.run(["git", "-C", CLONE, "show", f"{fc}:{path}"], capture_output=True).stdout).hexdigest()
        with _open(os.path.join(CLONE, path), "rb") as f:
            at_head = hashlib.sha256(f.read()).hexdigest()
        BK.cmp(f"frozen {path}: sha256 at frozen commit == recorded == at HEAD", [at_frozen, at_head], [h, h])

    # ------------------------------------------------------------ preflight
    BK.section("step 2: preflight_record.json (ST11)")
    pp = pf["preflight"]
    meas = {}
    for X in ("F", "L", "A"):
        ps = pp["runs"][X]["per_step_seconds"]
        BK.cmp(f"preflight.runs.{X}.steps", [pp["runs"][X]["steps"], len(ps)], [20, 20])
        meas[f"t_{X}"] = sum(ps[1:]) / len(ps[1:])
        BK.cmp(f"preflight.runs.{X}.mean_seconds_steps_2_on", pp["runs"][X]["mean_seconds_steps_2_on"], meas[f"t_{X}"])
        BK.cmp(f"preflight.measured_seconds.t_{X}", pp["measured_seconds"][f"t_{X}"], meas[f"t_{X}"])
    BK.cmp("preflight.measured_seconds.t_save == checkpoint.seconds", pp["measured_seconds"]["t_save"], pp["checkpoint"]["seconds"])
    BK.cmp("preflight.estimate.measured == measured_seconds", pp["estimate"]["measured"], pp["measured_seconds"])
    ms = pp["measured_seconds"]
    for k in ("G", "t_ev", "t_load", "t_reload"):
        BK.note_nr(f"preflight.measured_seconds.{k} = {ms[k]}", "timing measurement on the GPU; existence and use in the formula checked only")
    E = (ms["G"] + 26 * ms["t_load"] + 2880 * meas["t_F"] + 2880 * meas["t_L"] + 2880 * meas["t_A"] + 3150 * meas["t_F"] + 107 * ms["t_ev"]
         + 45 * ms["t_save"] + 61 * ms["t_reload"] + 46 * 1.26 * ms["t_ev"] + 9 * 0.53 * ms["t_ev"]) / 3600
    BK.cmp("preflight.estimate.estimate_hours (protocol 12 formula)", pp["estimate"]["estimate_hours"], E)
    BK.cmp("preflight.estimate_hours", pp["estimate_hours"], E)
    exp_terms = [(1.0, "G"), (26.0, "t_load"), (2880.0, "t_F"), (2880.0, "t_L"), (2880.0, "t_A"), (3150.0, "t_F"), (107.0, "t_ev"),
                 (45.0, "t_save"), (61.0, "t_reload"), (46 * 1.26, "t_ev"), (9 * 0.53, "t_ev")]
    terms = pp["estimate"]["terms"]
    BK.cmp("preflight.estimate.terms names (protocol 12 formula order)", [t[1] for t in terms], [n for _, n in exp_terms])
    for i, (c_, n_) in enumerate(exp_terms):
        BK.cmp(f"preflight.estimate.terms[{i}] coefficient ({n_})", terms[i][0], c_)
        BK.cmp(f"preflight.estimate.terms[{i}] value = coefficient * {n_}", terms[i][2], c_ * ms[n_])
    BK.cmp("preflight.estimate.terms sum / 3600 == estimate", sum(t[2] for t in terms) / 3600, E)
    BK.cmp("preflight.estimate.bound_hours", pp["estimate"]["bound_hours"], 0.875 * 9)
    BK.cmp("preflight.st11_bound_hours", pp["st11_bound_hours"], 7.875)
    BK.cmp("preflight.estimate.exceeds", pp["estimate"]["exceeds"], E > 7.875)
    BK.cmp("preflight.st11", pp["st11"], "within bound" if E <= 7.875 else pp["st11"])
    mc_ = pp["memory_check"]
    BK.cmp("preflight.memory_check.bound_bytes == 4/5 total_memory", mc_["bound_bytes"], float(Fr(mc_["fraction"]) * mc_["total_memory"]))
    for X in ("F", "L", "A"):
        mm = mc_["methods"][X]
        BK.cmp(f"preflight.memory_check.methods.{X}.over", mm["over"], mm["max_memory_allocated"] > mc_["bound_bytes"] or mm["max_memory_reserved"] > mc_["bound_bytes"])
        BK.cmp(f"preflight.memory_check.methods.{X}.max_memory_allocated == in-training eval", mm["max_memory_allocated"], pp["runs"][X]["in_training_evaluation"]["evaluation"]["max_memory_allocated"])
    BK.cmp("preflight.memory_check.over", mc_["over"], [X for X in ("F", "L", "A") if mc_["methods"][X]["over"]])
    BK.cmp("preflight.peak_memory_bytes == max allocated", pp["peak_memory_bytes"], max(max(pp["runs"][X]["in_training_evaluation"]["evaluation"]["max_memory_allocated"], pp["runs"][X]["in_training_evaluation"]["steps"]["max_memory_allocated"]) for X in ("F", "L", "A")))
    BK.cmp("preflight.label", pp["label"], "PREFLIGHT — TIMING ONLY, NOT A RESULT")

    BK.end_section()

    # ------------------------------------------------------------ checklist (DATA_MANIFEST reported_values)
    print("\n" + "=" * 100 + "\n## checklist: DATA_MANIFEST.json reported_values\n" + "=" * 100)
    missing = []
    not_produced = []
    NP_REASON = "Owner 未批准 TEST(metrix/e1-v1/tasks/E1V1_RERUN_STOP_OWNER_MESSAGE.md)"
    for item in dm["reported_values"]:
        f = item["file"]
        fields = [x.strip() for x in item["field"].split(",")]
        if "st10_record" in f:
            not_produced.append((f, item["field"], "step 10", NP_REASON))
            print(f"NOT_PRODUCED {f} [{item['field']}] (step 10): {NP_REASON}")
            continue
        if "test_evaluation_result" in f:
            not_produced.append(("metrix/e1-v1/results/test_evaluation_result.json", item["field"], "step 11", NP_REASON))
            not_produced.append(("metrix/e1-v1/results/test_details/", "per-unit TEST values", "step 11", NP_REASON))
            print(f"NOT_PRODUCED metrix/e1-v1/results/test_evaluation_result.json [{item['field']}] (step 11): {NP_REASON}")
            print(f"NOT_PRODUCED metrix/e1-v1/results/test_details/ (step 11): {NP_REASON}")
            continue
        if "termination_check" in f:
            mine = os.path.join(V1, "audit")
            own = "/root/OpenMythos/metrix/e1-v1/audit/termination_check_steps1-9.py"
            print(f"SELF {f} [{item['field']}]: satisfied by this audit's own files (termination_check_steps1-9.py / .md with a 'result' line / stdout); script present at run time: {os.path.exists(own)}")
            continue
        if "<run>" in f:
            paths = [f.replace("<run>", rn) for rn in runs]
        elif "*" in f:
            paths = sorted(os.path.relpath(p, CLONE) for p in glob.glob(os.path.join(CLONE, f)))
            if "experiment_record" in f:
                print(f"info: experiment records found: {paths}")
                if len(paths) == 1:
                    not_produced.append(("metrix/e1-v1/results/experiment_record_<steps10-12>.json", "template", "step 12", NP_REASON))
                    print(f"NOT_PRODUCED second experiment record (steps 10-12) [template] (step 12): {NP_REASON}")
        else:
            paths = [f]
        if not paths:
            missing.append((f, "file"))
        for p in paths:
            full = os.path.join(CLONE, p)
            if not os.path.isfile(full):
                missing.append((p, "file"))
                print(f"MISSING {p}")
                continue
            with _open(full) as fh:
                obj = json.load(fh)
            for fld in fields:
                if fld not in obj:
                    missing.append((p, fld))
                    print(f"MISSING {p} field {fld}")
                else:
                    print(f"present {p} [{fld}]")
    tm = os.path.join(RES, "test_evaluation_marker.json")
    not_produced.append(("metrix/e1-v1/results/test_evaluation_marker.json", "TEST marker (protocol 9.5, 10 step 11)", "step 11", NP_REASON))
    print(f"NOT_PRODUCED metrix/e1-v1/results/test_evaluation_marker.json (step 11): {NP_REASON}; exists in clone: {os.path.exists(tm)}")
    for p in ("st10_record.json", "test_evaluation_result.json", "test_details", "test_evaluation_marker.json"):
        BK.cmp(f"TEST-step output absent in clone: results/{p}", os.path.exists(os.path.join(RES, p)), False)
    er = sorted(glob.glob(os.path.join(RES, "experiment_record_*.json")))
    with _open(er[0]) as fh:
        exr = json.load(fh)
    rw = exr["template"]["Actual"]["records_written"]
    BK.cmp("experiment_record Actual.records_written: every listed file exists in clone", all(os.path.isfile(os.path.join(CLONE, p)) for p in rw), True)
    BK.cmp("experiment_record Actual.runs_completed (21)", sorted(exr["template"]["Actual"]["runs_completed"]), sorted(runs))
    BK.cmp("experiment_record Status", exr["template"]["Status"], "NOT_TESTED")
    BK.cmp("experiment_record Actual.comparable == selection freeze", exr["template"]["Actual"]["comparable"], sf["comparable"])
    BK.cmp("experiment_record Actual.gate_d == gate_d_record.gate_d", exr["template"]["Actual"]["gate_d"], gd["gate_d"])
    BK.cmp("experiment_record Actual.gate0 == gate0_record.gate0", exr["template"]["Actual"]["gate0"], g0["gate0"])

    # ------------------------------------------------------------ totals
    print("\n" + "=" * 100 + "\n## totals\n" + "=" * 100)
    print(f"clone HEAD: {head}")
    print(f"compared items: {BK.n}")
    print(f"mismatches: {len(BK.bad)}")
    for b in BK.bad[:200]:
        print(f"  MISMATCH [{b[0]}] {b[1]}: recorded={short(b[2])} recomputed={short(b[3])}")
    print(f"checklist missing: {len(missing)}")
    for mi in missing:
        print(f"  MISSING {mi}")
    print(f"NOT_PRODUCED: {len(not_produced)}")
    for i, n in enumerate(not_produced, 1):
        print(f"  {i}. {n[0]} [{n[1]}] ({n[2]}) - {n[3]}")
    print(f"not recomputable from the repository (existence / consistency checked only): {len(BK.not_recomputable)}")
    for n in BK.not_recomputable:
        print(f"  - {n[0]}: {n[1]}")
    res = "PASS_EARLY_STOP" if not BK.bad and not missing else "FAIL"
    print(f"result: {res}")


if __name__ == "__main__":
    main()
