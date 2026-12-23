"""data-auditor: the termination check of v1b protocol section 14, drill version (da_impl_wc2_r2_*).

Round 2: copied from the auditor's own round-1 check (audit/da_impl_wc2_r1_term.py, unchanged on disk). Changes: the
library import (da_impl_wc2_r2_lib); in (1) the deeper items of results/st10_record.json test_load_precheck (V1B-I19:
parts qa, d1, d2 with batch_size, dev, test, over; ratio); in (2) the layout and the values of test_load_precheck
(key sets, batch_size == evaluate.part_batch_sizes(64), dev / test integers >= 0, over == (test > 3/2 x dev) as a
bool, ratio "3/2"); the drill script names in the messages.

Rewritten from the auditor's own v1 termination check (metrix/e1-v1/audit/termination_check_d.py: recompute, manifest_check,
report) for the v1b records. Run on a fresh clone of one drill bundle (da_impl_wc2_r2_{a_normal,b_declined,c_st21}.py).
  (i)   working tree clean; HEAD == the bundle's branch head == origin/<branch>;
  (1)   every file and field of TARGET_SPACE.json reported_values exists (plus the deeper items of each entry's text);
        items of steps that were not executed are listed as NOT_PRODUCED with the reason, main-experiment seeds that
        were not run as NOT_RUN (method, seed, trigger, reason at t = 0.80); audit/termination_check.* is the output of
        this check (not counted);
  (2)   every summary value, CI, a_q, s_t, iso status, comparability, match status, word and final status recomputed
        from the committed per-unit values and compared item by item (floats |diff| <= 1e-12, fractions exact,
        ints / strings / bools / null exact);
  (iii) the NOT_PRODUCED / NOT_RUN lists.
Conclusion: PASS (steps 1-12 executed, no method early end, (1) and (2) clean); PASS_EARLY_STOP (an early end of case
(a) stop code, (b) Owner declined TEST, or (c) method early end, with (i)-(iii) satisfied); otherwise FAIL.
data-auditor; independent; standard library only."""
import json
import math
import os
import re
from fractions import Fraction

from da_impl_wc2_r2_lib import (  # noqa: F401  (the auditor's own library)
    TREE, E, BRANCH, SEEDS, MAIN, TARGETS, T70, T80, TAU_TEST, SMAX, L_CANDIDATES, L_SELECT_SEED, SMOKE_LABEL,
    SMOKE_NOTE, MISSING, C_OFFSET, V1_STEPS, DOMAINS, METRIC_DOMAINS, D1_METRICS, B_REPLICATES, D2_ROWS,
    Checker, get, leaves, pattern, rng_rule, boot_facts, boot_d1, boot_d2, spearman, Facts, unit_consistency,
    fact_values, d2_correct, acc_c, d1_by_domain, fact_summary, damage_summary, full_summary, levels, unit_compare,
    damage_bootstraps, validate, seed_status, gate_m, mean_frac, mean_frac_or_none, tstr, git, load, sha, git_blob,
    frozen_ref_hashes, TEST_LOAD_PARTS, TEST_LOAD_PART_KEYS, TEST_LOAD_BATCH, TEST_LOAD_RATIO, TEST_LOAD_RATIO_STR)

GD_TOL = (1e-4, 1e-5, 1e-4, 1e-4)     # v1 7.5 G-D1 / G-D4, 9.1 G0.8: scores, NLL, D2 letter scores, top-2 gap
CONTROL_RUNS = ("Z0", "P+", "F_d0", "S", "Y")
TEMPLATE_FIELDS = ["Experiment ID", "Hypothesis", "Purpose", "Independent Variable", "Controls",
                   "Environment (CPU/GPU, commit, seed)", "Input (data SHA, split SHA)", "Hyperparameter budget",
                   "Compute accounting (tokens / steps / FLOPs / wall-clock)", "Expected (pre-registered)",
                   "Acceptance (quantified)", "Stop Conditions", "Positive control result", "Negative control result",
                   "Statistical plan", "Actual", "Status", "Interpretation", "Non-claims", "Next (single)"]
NON_TEST_FILES = ("facts.jsonl", "train_F.jsonl", "train_S.jsonl", "train_Y.jsonl", "dev_qa.jsonl", "candidates.json",
                  "anchor_text.jsonl", "general_dev.jsonl", "d2_dev.jsonl")
TEST_FILES = ("test_qa.jsonl", "general_test.jsonl", "d2_test.jsonl")


# ============================================================================================ decisions from a_q only

def designed_aq(drill, method, q):
    """The designed smoke check value (task text): min(480, 6 q + c) / 480; st21: main F additionally capped at 79/100."""
    a = Fraction(min(480, 6 * q + C_OFFSET[method]), 480)
    if drill == "st21" and method == "F":
        a = min(a, Fraction(79, 100))
    return a


def decide(lsel_seqs, main_seqs):
    """v1b 6.4, 6.9, 10 a-g, 13 (ST21, ST22) from the recorded (q, a_q) sequences only. main_seqs: {(m, s): seq} of
    the runs that exist. Returns the auditor's decisions (and the runs that should exist)."""
    out = {"seed": {}, "not_run": {}, "stop": None, "early": [], "expected_runs": [], "segments": ["1", "2", "3"]}
    st = {lr: seed_status(lsel_seqs[lr], T80) for lr in L_CANDIDATES}
    R = [lr for lr in L_CANDIDATES if st[lr][0] == "REACHED"]
    choice = "0.0003" if len(R) == 2 else (R[0] if R else None)
    out["l_selection"] = {"status": st, "R": R, "choice": choice}

    def trig_reason(m, s, why_stop):
        return {"stop": why_stop, "trigger_method": m, "trigger_reason_at_0.80": out["seed"][(m, s, T80)][1],
                "trigger_seed": s}

    def run_method(m):
        trig = None
        for s in SEEDS:
            if trig is not None:
                out["not_run"][(m, s)] = trig_reason(m, trig, None)
                for t in TARGETS:
                    out["seed"][(m, s, t)] = ("NOT_RUN", out["not_run"][(m, s)], None, None)
                continue
            out["expected_runs"].append((m, s))
            seq = main_seqs.get((m, s))
            if seq is None:
                raise ValueError("run %s-seed%d is required by the decisions but has no record" % (m, s))
            for t in TARGETS:
                out["seed"][(m, s, t)] = seed_status(seq, t)
            if out["seed"][(m, s, T80)][0] != "REACHED":
                trig = s
                out["early"].append({"method": m, "not_run": [x for x in SEEDS if x > s],
                                     "reason_at_0.80": out["seed"][(m, s, T80)][1], "seed": s})
        return trig

    def comparable(m, t):
        return all(out["seed"][(m, s, t)][0] == "REACHED" for s in SEEDS)

    def excluded():
        for s in SEEDS:
            for t in TARGETS:
                out["seed"][("L", s, t)] = ("NOT_REACHED", "EXCLUDED", None, None)

    ftrig = run_method("F")
    out["segments"].append("4")
    if not comparable("F", T80):
        out["stop"] = "ST21"
        for m in ("A", "L"):
            if m == "L" and choice is None:
                excluded()
                continue
            for s in SEEDS:
                out["not_run"][(m, s)] = trig_reason("F", ftrig, "ST21")
                for t in TARGETS:
                    out["seed"][(m, s, t)] = ("NOT_RUN", out["not_run"][(m, s)], None, None)
    else:
        run_method("A")
        out["segments"].append("5")
        if choice is not None:
            run_method("L")
            out["segments"].append("6")
        else:
            excluded()
        if not comparable("A", T80) and not comparable("L", T80):
            out["stop"] = "ST22"
    out["segments"].append("7")
    out["method"] = {(m, t): ("COMPARABLE" if comparable(m, t) else "NOT_REACHED") for m in MAIN for t in TARGETS}
    return out


# ============================================================================================ (1) the report list

def presence(root, ts, ctx, C):
    """TARGET_SPACE.json reported_values: present / missing / not_produced lists."""
    present, missing, not_produced, outputs = [], [], [], []
    end = ctx["end"]          # {"steps10_12": bool, "reason": str or None}
    runs_expected = ctx["runs_present_expected"]

    def has(path):
        return os.path.isfile(os.path.join(root, path))

    def need(rel, paths, step):
        """file rel (under metrix/e1-v1b/) with deeper item paths."""
        f = E + rel
        if step >= 10 and not end["steps10_12"]:
            not_produced.append((f, step, end["reason"]))
            return None
        if not has(f):
            missing.append("%s: file missing" % f)
            return None
        rec = json.load(open(os.path.join(root, f), encoding="utf-8"))
        for p in paths:
            if get(rec, p) is MISSING:
                missing.append("%s: %s missing" % (f, "/".join(str(x) for x in p)))
            else:
                present.append("%s: %s" % (f, "/".join(str(x) for x in p)))
        return rec

    entries = ts["reported_values"]
    print("  TARGET_SPACE.json reported_values: %d entries" % len(entries))
    for i, ent in enumerate(entries, 1):
        f, fields = ent["file"], [x.strip() for x in ent["field"].split(",")]
        print("  [%2d] %s | field: %s" % (i, f, ent["field"]))
        if f.endswith("audit/termination_check.*"):
            outputs.append(f)
            print("       -> the output of this check (written only by the formal run's data-auditor); in a drill the "
                  "drill scripts are audit/da_impl_wc2_r2_*.py with their *_stdout.txt; not counted as missing")
            continue
        if f.endswith("trial_record.json and metrix/e1-v1b/gpu_trial/gpu_clock.json"):
            rec = need("gpu_trial/trial_record.json", [(x,) for x in fields] + [("device", k) for k in ("name", "total_memory", "hostname")]
                       + [("gpu_seconds",), ("decision", "result"), ("decision", "stop")], 0)
            if rec is not None:
                for j in range(len(rec.get("parts", []))):
                    for k in ("memory", "seconds"):
                        if get(rec, ("parts", j, k)) is MISSING:
                            missing.append("%sgpu_trial/trial_record.json: parts/%d/%s missing" % (E, j, k))
                present.append("%sgpu_trial/trial_record.json: parts/*/memory, seconds (%d parts)" % (E, len(rec.get("parts", []))))
            need("gpu_trial/gpu_clock.json", [], 0)
            continue
        if f.endswith("results/step1_record.json"):
            need("results/step1_record.json", [(x,) for x in fields] + [("files", n, k) for n in NON_TEST_FILES
                                                                          for k in ("byte_sha256", "canonical_sha256")]
                 + [("leakage", "checks", k, "value") for k in ("L1", "L2", "L3a", "L3b", "L4", "L5", "L6", "L7", "L8")]
                 + [("leakage", "result"), ("device", "gpu_trial", "same_machine"), ("device", "gpu_trial", "this_machine", "device_name"),
                    ("device", "gpu_trial", "this_machine", "hostname"), ("device", "gpu_trial", "device", "name"),
                    ("device", "gpu_trial", "device", "hostname")], 1)
            continue
        if f.endswith("results/preflight_record.json"):
            need("results/preflight_record.json", [(x,) for x in fields]
                 + [("preflight", "runs", m, k) for m in ("F", "L", "A") for k in ("per_step_seconds", "mean_seconds_steps_2_on")]
                 + [("preflight", "runs", m, "in_training_evaluation", k) for m in ("F", "L", "A")
                    for k in ("after_step", "steps", "evaluation", "seconds")]
                 + [("preflight", "t_chk", k) for k in ("F", "L", "A", "max")]
                 + [("preflight", "measured_seconds", k) for k in ("t_ev", "t_load", "t_save", "t_reload", "G", "t_chk")]
                 + [("preflight", "memory_check", k) for k in ("total_memory", "fraction", "measured", "bound_bytes", "methods", "over")]
                 + [("preflight", "peak_memory_bytes"), ("preflight", "estimate", "estimate_hours"), ("preflight", "estimate_hours"),
                    ("preflight", "st11_bound_hours")], 2)
            continue
        if f.endswith("results/n_dev_record.json"):
            need("results/n_dev_record.json", [(x,) for x in fields]
                 + [("summary", k) for k in ("acc_learned", "acc_unread", "acc_learned:natural", "acc_learned:random",
                                             "acc_cb", "acc_d2", "acc_c", "levels")]
                 + [("summary", "levels", k) for k in ("D1-all", "D1-diff", "D1-same")]
                 + [("units", k) for k in ("scores", "scores_cb", "d1", "d2")], 3)
            continue
        if f.endswith("results/gate_d_record.json"):
            need("results/gate_d_record.json", [(x,) for x in fields]
                 + [("z0", str(s), k) for s in SEEDS for k in ("parameters", "state_sha256", "units")]
                 + [("p_plus", "metrics", m, k) for m in ("D1-all", "D1-diff", "D1-same", "D2") for k in ("101", "202", "303", "avg")]
                 + [("p_plus", "per_unit"), ("reproducibility", "units")]
                 + [("noise", m, "sigma_N") for m in ("D1-all", "D1-diff", "D1-same", "D2")]
                 + [("g_d5",)] + [("gate_d", "conditions", k) for k in ("G-D1", "G-D2", "G-D3", "G-D4")]
                 + [("gate_d", "gate_d_status"), ("gate_d", "d2_status")], 4)
            continue
        if f.endswith("results/margin_record.json"):
            need("results/margin_record.json", [(x,) for x in fields]
                 + [("margin", k) for k in ("formula", "sigma_N", "input_record", "m")]
                 + [("margin", "input_record", "sha256"), ("margin", "input_record", "commit")]
                 + [("margin", "m", k) for k in ("D1-all", "D1-diff", "D1-same", "D2")], 5)
            continue
        if "/runs/<run>.json" in f:
            evk = ["acq", "acc_learned:natural", "acc_learned:random", "acc_unread", "spill", "fpr", "acc_cb", "acc_c", "d2c"]
            for rn in runs_expected:
                rel = "results/runs/%s.json" % rn
                if not has(E + rel):
                    missing.append("%s%s: file missing" % (E, rel))
                    continue
                rec = json.load(open(os.path.join(root, E + rel), encoding="utf-8"))
                paths = [(x,) for x in fields] + [("finite",)]
                main = rn.split("-seed")[0] in MAIN
                if main:
                    paths.append(("q0",))
                for j in range(len(rec.get("checks", []))):
                    paths += [("checks", j, k) for k in ("step", "a_q", "fact_scores", "accounting")]
                for j in range(len(rec.get("evaluations", []))):
                    paths += [("evaluations", j, "summary", k) for k in evk]
                    paths += [("evaluations", j, "summary", "damage", m, k) for m in D1_METRICS for k in ("dnll", "ppl_degradation_pct")]
                    paths += [("evaluations", j, "summary", "damage", "D2", k) for k in ("acc_d2", "damage")]
                    paths += [("evaluations", j, "units", k) for k in ("scores", "scores_cb", "d1", "d2")]
                    paths += [("evaluations", j, "accounting")]
                    if rn.startswith("S-"):
                        paths.append(("evaluations", j, "summary", "s_own_mapping"))
                for j in range(len(rec.get("checkpoints", []))):
                    paths.append(("checkpoints", j, "state_sha256"))
                if not rec.get("evaluations"):
                    missing.append("%s%s: no evaluation" % (E, rel))
                for p in paths:
                    if get(rec, p) is MISSING:
                        missing.append("%s%s: %s missing" % (E, rel, "/".join(str(x) for x in p)))
                    else:
                        present.append("%s%s: %s" % (E, rel, "/".join(str(x) for x in p)))
            continue
        if f.endswith("results/gate0_record.json") and "d0_damage" in fields:
            need("results/gate0_record.json", [(x,) for x in fields]
                 + [("d0_damage", a, s, m) for a in ("F@d0", "S", "Y") for s in ("101", "202", "303", "avg")
                    for m in D1_METRICS + ("D2",)]
                 + [("d0_damage", a, s, "D2", "acc_d2") for a in ("F@d0", "S", "Y") for s in ("101", "202", "303", "avg")], 7)
            continue
        if f.endswith("results/gate0_record.json"):
            need("results/gate0_record.json", [(x,) for x in fields]
                 + [("values", k) for k in ("S_own_mapping", "G0.1", "G0.2", "G0.3", "G0.4", "G0.5", "G0.6", "G0.7", "G0.8",
                                            "G0.9", "AllCorrect_DEV")]
                 + [("comparisons", "%s:%s" % (a, s)) for a in ("F-N", "S-N", "Y-N", "Spill-F", "Spill-S", "Spill-Y")
                    for s in ("101", "202", "303", "avg")], 7)
            continue
        if f.endswith("results/l_selection_record.json"):
            need("results/l_selection_record.json", [(x,) for x in fields]
                 + [("candidates", c, k) for c in L_CANDIDATES for k in ("checks", "q0", "stop_step", "status_0.80", "accounting")]
                 + [("selection", "selected_learning_rate"), ("selection", "status"), ("selection", "R")], 7)
            continue
        if f.endswith("results/selection_freeze_record.json"):
            need("results/selection_freeze_record.json", [(x,) for x in fields]
                 + [("iso", m, tstr(t)) for m in MAIN for t in TARGETS]
                 + [("comparable", m, tstr(t)) for m in MAIN for t in TARGETS]
                 + [("dev_comparisons", "comparisons"), ("dev_comparisons", "damage"), ("d2c", "at_t"), ("d2c", "models"),
                    ("g_d5", "spearman_d1diff_d2"), ("early_stop", "stop"), ("early_stop", "final_status"),
                    ("v1_equality", "runs")], 9)
            continue
        if f.endswith("results/st10_record.json"):
            rec = need("results/st10_record.json", [(x,) for x in fields]
                       + [("counts", k) for k in ("L3a", "L3b", "L4", "L5", "L6", "L8")]
                       + [("files", k) for k in TEST_FILES] + [("exclusions", "D1"), ("exclusions", "D2")]
                       + [("test_load_precheck",)]
                       + [("test_load_precheck", "parts", p, k) for p in TEST_LOAD_PARTS for k in TEST_LOAD_PART_KEYS]
                       + [("test_load_precheck", "ratio")], 10)
            if end["steps10_12"]:
                if has(E + "audit/st10_test_counts.json"):
                    present.append("%saudit/st10_test_counts.json (the data-auditor's L6 / L8 counts)" % E)
                else:
                    missing.append("%saudit/st10_test_counts.json missing (the data-auditor's counts)" % E)
            else:
                not_produced.append((E + "audit/st10_test_counts.json", 10, end["reason"]))
            continue
        if f.endswith("test_evaluation_result.json and metrix/e1-v1b/results/test_details/"):
            need("results/test_evaluation_result.json", [(x,) for x in fields]
                 + [("values", "T", k) for k in ("T1", "T2", "T3")]
                 + [("iso_test", "acq_test"), ("iso_test", "damage"), ("final", "final_status"), ("d2c", "delta"),
                    ("d2c", "method")], 11)
            if end["steps10_12"]:
                dpath = os.path.join(root, E + "results/test_details")
                items = os.listdir(dpath) if os.path.isdir(dpath) else []
                (present if items else missing).append("%sresults/test_details/ (%d files)" % (E, len(items)))
            else:
                not_produced.append((E + "results/test_details/", 11, end["reason"]))
            continue
        if f.endswith("gpu_clock.json and metrix/e1-v1b/results/device_ledger.json"):
            need("results/gpu_clock.json", [], 9)
            need("results/device_ledger.json", [], 9)
            continue
        if f.endswith("experiment_record_*.json"):
            d = os.path.join(root, E + "results")
            names = sorted(x for x in os.listdir(d) if re.fullmatch(r"experiment_record_.*\.json", x))
            s19 = [x for x in names if x.startswith("experiment_record_steps1-9_")]
            s1012 = [x for x in names if x.startswith("experiment_record_steps10-12_")]
            for x in names:
                need("results/" + x, [(fd,) for fd in fields], 9)
            if len(s19) != 1:
                missing.append("%sresults/experiment_record_steps1-9_*.json: %d files (protocol 14: one per part)" % (E, len(s19)))
            if end["steps10_12"]:
                if len(s1012) != 1:
                    missing.append("%sresults/experiment_record_steps10-12_*.json: %d files" % (E, len(s1012)))
            else:
                if s1012:
                    missing.append("unexpected steps 10-12 experiment record after an early end: %s" % s1012)
                not_produced.append((E + "results/experiment_record_*.json", 12, "(the record of steps 10-12) " + end["reason"]))
            continue
        missing.append("reported_values entry %d not handled by this check: %s" % (i, f))
    return present, missing, not_produced, outputs


# ============================================================================================ (2) recompute

def recompute(root, drill, C, recs, ctx):
    def R(rel):
        if rel not in recs:
            recs[rel] = load(root, E + rel)
        return recs[rel][0]

    def exists(rel):
        return os.path.isfile(os.path.join(root, E + rel))

    dm = R("DATA_MANIFEST.json")
    dmg = R("DAMAGE_MANIFEST.json")
    ts = R("TARGET_SPACE.json")
    for k in list(recs):
        if k in ("DATA_MANIFEST.json", "DAMAGE_MANIFEST.json", "TARGET_SPACE.json"):
            recs.pop(k)                       # frozen inputs, not records: not in the uncompared-leaves report
    boot_seed = dm["seeds"]["BOOTSTRAP_SEED"]
    H = float(ts["gpu"]["gpu_hours_limit"])
    print("  BOOTSTRAP_SEED (DATA_MANIFEST.json seeds): %s; H = %s hours (TARGET_SPACE.json gpu)" % (boot_seed, H))

    # ---- N
    fn = "results/n_dev_record.json"
    N = R(fn)
    NU = N["units"]
    smoke = N.get("mode") == "smoke"
    facts = Facts(NU["qa"])
    print("  mode %s; fact order (first appearance in N units.qa): %s" % (N.get("mode"), facts.order))
    unit_consistency(C, "N", N, fn, ["units"], NU)
    ns = fact_summary(facts, NU)
    ns["acc_d2"] = Fraction(sum(d2_correct(NU)), len(NU["d2"]))
    ns["acc_c"] = acc_c(NU)
    C.check("N", N, fn, ["summary"], dict(ns, levels=levels(NU)))
    g03 = {"acc_cb": float(ns["acc_cb"]), "acc_learned": float(ns["acc_learned"]),
           "acc_learned:natural": float(ns["acc_learned:natural"]), "acc_learned:random": float(ns["acc_learned:random"]),
           "acc_unread": float(ns["acc_unread"])}
    C.check("N", N, fn, ["g03_values"], g03)

    def g03_holds(v):
        return (0.15 <= v["acc_learned"] <= 0.35 and all(0.10 <= v["acc_learned:" + s] <= 0.40 for s in ("natural", "random"))
                and 0.10 <= v["acc_unread"] <= 0.40 and 0.15 <= v["acc_cb"] <= 0.35)
    C.check("N", N, fn, ["g03_holds"], g03_holds(g03))
    for k in ("frozen_commit", "kind", "label", "mode", "st2", "state_sha256", "step_info"):
        C.note_cover(fn, (k,))

    # ---- L selection record (checks; 6.9)
    fl = "results/l_selection_record.json"
    LS = R(fl)
    lsel_seqs = {}
    for lr in L_CANDIDATES:
        c = LS["candidates"][lr]
        lsel_seqs[lr] = [(x["step"], Fraction(x["a_q"])) for x in c["checks"]]

    # ---- run records
    runs = {}
    for fname in sorted(os.listdir(os.path.join(root, E + "results/runs"))):
        rn = fname[:-5]
        runs[rn] = R("results/runs/" + fname)
    main_seqs = {}
    for rn, rec in runs.items():
        m, s = rn.split("-seed")
        if m in MAIN:
            main_seqs[(m, int(s))] = [(x["step"], Fraction(x["a_q"])) for x in rec["checks"]]
    dec = decide(lsel_seqs, main_seqs)
    ctx["decision"] = dec
    exp_runs = ["%s-seed%d" % (m, s) for m in CONTROL_RUNS for s in SEEDS] + ["%s-seed%d" % k for k in dec["expected_runs"]]
    C.leaf("x:process", "run records present == runs the auditor's decisions require (no NOT_RUN seed has a record)",
           sorted(exp_runs), sorted(runs))
    print("  auditor's decisions from a_q: L selection %s -> %s; stop %s; method early ends %s; NOT_RUN %s" % (
        {lr: dec["l_selection"]["status"][lr][:3] for lr in L_CANDIDATES}, dec["l_selection"]["choice"], dec["stop"],
        dec["early"], sorted("%s-seed%d" % k for k in dec["not_run"])))
    sel_lr = float(dec["l_selection"]["choice"]) if dec["l_selection"]["choice"] else None

    def check_log(cat, rec, fr, seed, lr_peak, method, log):
        spp, wu, bsz = rec["steps_per_pass"], rec["warmup_steps"], rec["config"]["batch"]
        C.check("x:run_contract", rec, fr, ["warmup_steps"], spp)
        for i, e in enumerate(log):
            st = e["step"]
            C.check("x:run_contract", rec, fr, ["log", i, "step"], i + 1)
            C.check("x:run_contract", rec, fr, ["log", i, "lr"], lr_peak * st / wu if st <= wu else lr_peak)
            k = (st - 1) // spp + 1
            perm = list(range(spp * bsz))
            rng_rule(seed, "order:%d" % k).shuffle(perm)
            j = (st - 1) % spp
            C.check("x:run_contract", rec, fr, ["log", i, "rows"], perm[j * bsz:(j + 1) * bsz])
            C.check("x:run_contract", rec, fr, ["log", i, "pass"], k)
            if method == "A":
                C.check("x:run_contract", rec, fr, ["log", i, "anchor_docs"], [(4 * st + q) % 512 for q in range(4)])
            for kk in ("ce", "fact_tokens", "grad_norm", "loss", "seconds", "step_seconds", "anchor_tokens", "kl"):
                C.note_cover(fr, ("log", i, kk))

    def acct(rec, q, A):
        sub = rec["log"][:q]
        P = rec["params_forward"]
        ft = sum(e["fact_tokens"] for e in sub)
        a = {"steps": q, "fact_tokens": ft, "params_forward": P, "train_flops": 6 * P * ft,
             "wall_seconds": sub[-1]["seconds"]}
        if A:
            at = sum(e["anchor_tokens"] for e in sub)
            a["anchor_tokens"] = at
            a["anchor_flops"] = 8 * P * at
        return a

    def check_checks(cat, rec, fr, base, method, seed_for_designed):
        """checks of a main or L-selection run: designed a_q, measured a_q, first_crossed, accounting, schedule."""
        seq = [(x["step"], Fraction(x["a_q"])) for x in rec["checks"]]
        crossed = set()
        for j, x in enumerate(rec["checks"]):
            q = x["step"]
            sc = {k: Fraction(v) for k, v in x["fact_scores"].items()}
            C.leaf(cat, "%s:%s checks[%d] fact_scores facts == the learned facts of the DEV evaluation units" % (fr, base, j),
                   sorted(facts.group(True)), sorted(sc))
            C.check(cat, rec, fr, base + ["checks", j, "a_q_measured"], mean_frac(sc.values()))
            if smoke:
                C.check(cat, rec, fr, base + ["checks", j, "a_q"], designed_aq(drill, method, q))
            fc = []
            for t in TARGETS:
                if t not in crossed and seq[j][1] >= t:
                    crossed.add(t)
                    fc.append(tstr(t))
            C.check(cat, rec, fr, base + ["checks", j, "first_crossed"], fc)
            C.check(cat, rec, fr, base + ["checks", j, "accounting"], acct(rec, q, method == "A"))
            C.check(cat, rec, fr, base + ["checks", j, "step"], q)
            for k in ("designed", "event_seconds"):
                C.note_cover(fr, tuple(base + ["checks", j, k]))
            for k in x["fact_scores"]:
                C.note_cover(fr, tuple(base + ["checks", j, "fact_scores", k]))
        ok, q0, stop, msg = validate(seq)
        C.leaf(cat, "%s:%s two-stage schedule (v1b 6.3): %s" % (fr, base, msg), True, ok)
        return seq, q0, stop

    for rn, rec in sorted(runs.items()):
        fr = "results/runs/%s.json" % rn
        m, s = rn.split("-seed")
        s = int(s)
        cat = "run"
        C.check(cat, rec, fr, ["method"], m)
        C.check(cat, rec, fr, ["seed"], s)
        C.check(cat, rec, fr, ["run"], rn)
        C.check(cat, rec, fr, ["base_state_sha256"], N["state_sha256"])
        log = rec["log"]
        is_main = m in MAIN
        peak = rec["learning_rate"]
        if m == "L":
            C.check(cat, rec, fr, ["learning_rate"], sel_lr)
        check_log(cat, rec, fr, s, peak, m, log)
        if is_main:
            seq, q0, stop = check_checks(cat, rec, fr, [], m, s)
            C.check(cat, rec, fr, ["q0"], q0)
            C.check(cat, rec, fr, ["stop_step"], stop)
            C.check(cat, rec, fr, ["steps_run"], stop)
            C.check(cat, rec, fr, ["stop_reason"], "a_q >= 0.80" if seq[-1][1] >= T80 else "S_max")
            ev_steps = {}
            for t in TARGETS:
                st_ = seed_status(seq, t)
                if st_[2] is not None:
                    ev_steps.setdefault(st_[2], []).append(tstr(t))
            exp_ev = sorted(ev_steps)
        else:
            C.check(cat, rec, fr, ["checks"], [])
            for k in ("q0", "stop_step", "stop_reason"):
                C.check(cat, rec, fr, [k], None)
            C.check(cat, rec, fr, ["steps_run"], rec["config"]["passes"] * rec["steps_per_pass"])
            exp_ev = [rec["steps_run"]]
        C.leaf(cat, "%s: evaluation steps (main: one per distinct s_t step incl. OVERSHOOT; others: the end)" % fr,
               exp_ev, [e["step"] for e in rec["evaluations"]])
        C.leaf(cat, "%s: checkpoint steps (6.7: each s_t; F@d0, S, Y, P+, Z0: the end)" % fr,
               exp_ev, [c["step"] for c in rec["checkpoints"]])
        for j, ev in enumerate(rec["evaluations"]):
            base = ["evaluations", j]
            q = ev["step"]
            u = ev["units"]
            unit_consistency(C, cat, rec, fr, base + ["units"], u)
            sm = full_summary(facts, u, NU)
            if m == "S":
                sq, _, scb, _ = fact_values({"qa": u["s_mapping_qa"], "cb": u["s_mapping_cb"]})
                sm["s_own_mapping"] = {"acc_cb": mean_frac_or_none(scb.values()),
                                       "acc_qa_learned": mean_frac_or_none(sq.values()), "facts": len(sq)}
            C.check(cat, rec, fr, base + ["summary"], sm)
            C.check(cat, rec, fr, base + ["accounting"], acct(rec, q, m == "A"))
            ck = [c for c in rec["checkpoints"] if c["step"] == q]
            if len(ck) == 1:
                C.check(cat, rec, fr, base + ["checkpoint"], ck[0])
            else:
                C.leaf(cat, "%s: one checkpoint at evaluation step %d" % (fr, q), 1, len(ck))
            if is_main:
                a_st = dict(seq)[q]
                C.check(cat, rec, fr, base + ["kind"], "s_t")
                C.check(cat, rec, fr, base + ["targets"], ev_steps.get(q, "<not an s_t step>"))
                C.check(cat, rec, fr, base + ["a_s_t"], a_st)
                C.check(cat, rec, fr, base + ["acq_full_evaluation"], sm["acq"])
                C.check(cat, rec, fr, base + ["full_minus_check_report_only"], sm["acq"] - a_st)
            else:
                C.check(cat, rec, fr, base + ["kind"], "end")
                C.check(cat, rec, fr, base + ["targets"], None)
            C.note_cover(fr, tuple(base + ["event_seconds"]))
        for j in range(len(rec["evaluations"])):
            C.note_cover(fr, ("evaluations", j, "step"))
        for j, c in enumerate(rec["checkpoints"]):
            C.note_cover(fr, ("checkpoints", j, "step"))
            C.check(cat, rec, fr, ["checkpoints", j, "method"], m)
            C.check(cat, rec, fr, ["checkpoints", j, "seed"], s)
            C.check(cat, rec, fr, ["checkpoints", j, "name"], "%s-step%03d" % (rn, c["step"]))
            for k in ("bytes", "path", "seconds", "state_sha256", "adapter_sha256", "base_state_sha256"):
                C.note_cover(fr, ("checkpoints", j, k))
        fin = all(math.isfinite(x) for ev in rec["evaluations"] for part in ("qa", "cb") for q in ev["units"][part] for x in q["scores"]) \
            and all(math.isfinite(w["nll"]) for ev in rec["evaluations"] for w in ev["units"]["d1"]) \
            and all(math.isfinite(x) for ev in rec["evaluations"] for q in ev["units"]["d2"] for x in q["scores"]) \
            and all(math.isfinite(e["loss"]) for e in log)
        C.check(cat, rec, fr, ["finite"], fin)
        last = acct(rec, rec["steps_run"], m == "A")
        for k in [k for k in last if k != "wall_seconds"]:
            C.check(cat, rec, fr, ["accounting", k], last[k])
        C.note_cover(fr, ("accounting", "wall_seconds"))   # a separate end-of-training clock reading (measured)
        C.check(cat, rec, fr, ["params_forward"], last["params_forward"])
        if rec.get("frozen_sha256_before") is not None or m in ("L", "A"):
            C.leaf(cat, "%s: frozen state_sha256 before == after" % rn, rec.get("frozen_sha256_before"), rec.get("frozen_sha256_after"))
            C.note_cover(fr, ("frozen_sha256_before",))
            C.note_cover(fr, ("frozen_sha256_after",))
        for k in ("config", "device_name", "frozen_commit", "kind", "label", "learning_rate", "mode", "notes",
                  "steps_per_pass", "trainable", "warmup_steps", "frozen_sha256_before", "frozen_sha256_after"):
            C.note_cover(fr, (k,))
    print("  run records: %d (%s)" % (len(runs), ", ".join(sorted(runs))))

    # ---- L selection (6.9)
    for lr in L_CANDIDATES:
        c = LS["candidates"][lr]
        base = ["candidates", lr]
        cat = "l_selection"
        # the training contract of the candidate's log (seed 404; learning rate = the candidate); the candidate record
        # has no steps_per_pass / warmup_steps: those of the run records (one value for all runs) are used
        spp, bsz = runs["F_d0-seed101"]["steps_per_pass"], 8
        C.leaf("x:run_contract", "steps_per_pass == warmup_steps of the run records (used for the candidates)", spp,
               runs["F_d0-seed101"]["warmup_steps"])
        for i, e in enumerate(c["log"]):
            st = e["step"]
            C.check("x:run_contract", LS, fl, base + ["log", i, "step"], i + 1)
            C.check("x:run_contract", LS, fl, base + ["log", i, "lr"], float(lr) * st / spp if st <= spp else float(lr))
            k = (st - 1) // spp + 1
            perm = list(range(spp * bsz))
            rng_rule(L_SELECT_SEED, "order:%d" % k).shuffle(perm)
            j = (st - 1) % spp
            C.check("x:run_contract", LS, fl, base + ["log", i, "rows"], perm[j * bsz:(j + 1) * bsz])
            for kk in ("ce", "fact_tokens", "grad_norm", "loss", "seconds", "step_seconds", "pass"):
                C.note_cover(fl, tuple(base + ["log", i, kk]))
        tmp = {"log": c["log"], "params_forward": c["params_forward"], "checks": c["checks"]}
        seq = [(x["step"], Fraction(x["a_q"])) for x in c["checks"]]
        crossed = set()
        for j, x in enumerate(c["checks"]):
            q = x["step"]
            sc = {k: Fraction(v) for k, v in x["fact_scores"].items()}
            C.leaf(cat, "%s: candidate %s checks[%d] fact_scores facts == learned" % (fl, lr, j), sorted(facts.group(True)), sorted(sc))
            C.check(cat, LS, fl, base + ["checks", j, "a_q_measured"], mean_frac(sc.values()))
            if smoke:
                C.check(cat, LS, fl, base + ["checks", j, "a_q"], designed_aq(drill, "L", q))
            fc = []
            for t in TARGETS:
                if t not in crossed and seq[j][1] >= t:
                    crossed.add(t)
                    fc.append(tstr(t))
            C.check(cat, LS, fl, base + ["checks", j, "first_crossed"], fc)
            C.check(cat, LS, fl, base + ["checks", j, "accounting"], acct(tmp, q, False))
            C.check(cat, LS, fl, base + ["checks", j, "step"], q)
            for k in ("designed", "event_seconds"):
                C.note_cover(fl, tuple(base + ["checks", j, k]))
            for k in x["fact_scores"]:
                C.note_cover(fl, tuple(base + ["checks", j, "fact_scores", k]))
        ok, q0, stop, msg = validate(seq)
        C.leaf(cat, "%s: candidate %s two-stage schedule: %s" % (fl, lr, msg), True, ok)
        C.check(cat, LS, fl, base + ["q0"], q0)
        C.check(cat, LS, fl, base + ["stop_step"], stop)
        C.check(cat, LS, fl, base + ["stop_reason"], "a_q >= 0.80" if seq[-1][1] >= T80 else "S_max")
        st_, rs_, q_, a_ = dec["l_selection"]["status"][lr]
        C.check(cat, LS, fl, base + ["status_0.80"], {"status": st_, "reason": rs_, "s_t": q_, "a_s_t": a_})
        C.check(cat, LS, fl, base + ["learning_rate"], float(lr))
        C.check(cat, LS, fl, base + ["seed"], L_SELECT_SEED)
        C.check(cat, LS, fl, base + ["run"], "L_select-lr%s-seed%d" % (lr, L_SELECT_SEED))
        last = acct(tmp, stop, False)
        for k in [k for k in last if k != "wall_seconds"]:
            C.check(cat, LS, fl, base + ["accounting", k], last[k])
        C.note_cover(fl, tuple(base + ["accounting", "wall_seconds"]))
        C.check(cat, LS, fl, base + ["finite"], all(math.isfinite(e["loss"]) for e in c["log"]))
        C.leaf(cat, "%s: candidate %s frozen base state_sha256 before == after" % (fl, lr), c.get("frozen_sha256_before"),
               c.get("frozen_sha256_after"))
        for k in ("frozen_sha256_before", "frozen_sha256_after", "notes", "params_forward", "trainable"):
            C.note_cover(fl, tuple(base + [k]))
    R_ = dec["l_selection"]["R"]
    ch = dec["l_selection"]["choice"]
    C.check("l_selection", LS, fl, ["selection", "R"], R_)
    C.check("l_selection", LS, fl, ["selection", "R_learning_rates"], [float(x) for x in R_])
    C.check("l_selection", LS, fl, ["selection", "selected_learning_rate"], float(ch) if ch else None)
    C.check("l_selection", LS, fl, ["selection", "status"], "SELECTED" if ch else "EXCLUDED")
    for k in ("asymmetry", "rule"):
        C.note_cover(fl, ("selection", k))
    for k in ("frozen_commit", "kind", "label", "mode", "step_info"):
        C.note_cover(fl, (k,))

    # ---- Gate D
    fg = "results/gate_d_record.json"
    G = R(fg)
    n_d1 = len(NU["d1"])
    for s in SEEDS:
        z = runs["Z0-seed%d" % s]
        zu = z["evaluations"][-1]["units"]
        C.check("gate_d", G, fg, ["z0", str(s), "units"], unit_compare(zu, NU, *GD_TOL))
        C.check("gate_d", G, fg, ["z0", str(s), "n_state_sha256"], N["state_sha256"])
        C.check("gate_d", G, fg, ["z0", str(s), "state_sha256"], z["checkpoints"][-1]["state_sha256"])
        C.check("gate_d", G, fg, ["z0", str(s), "state_sha256_equal_to_N_report_only"],
                z["checkpoints"][-1]["state_sha256"] == N["state_sha256"])
        par = G["z0"][str(s)]["parameters"]
        C.check("gate_d", G, fg, ["z0", str(s), "parameters", "all_equal"], len(par["unequal"]) == 0)
        C.note_cover(fg, ("z0", str(s), "parameters", "tensors"))
    zd = {s: d1_by_domain(runs["Z0-seed%d" % s]["evaluations"][-1]["units"]["d1"], NU["d1"]) for s in SEEDS}
    ze = {s: [a - b for a, b in zip(d2_correct(NU), d2_correct(runs["Z0-seed%d" % s]["evaluations"][-1]["units"]))] for s in SEEDS}
    C.check("gate_d", G, fg, ["z0", "damage", "metrics"], damage_bootstraps(zd, ze, SEEDS, "Z0-N:DEV", boot_seed, n_d1))
    C.check("gate_d", G, fg, ["z0", "damage", "per_unit"], {str(s): {"d": [w for d in DOMAINS for w in zd[s][d]], "e": ze[s]} for s in SEEDS})
    pd = {s: d1_by_domain(runs["P+-seed%d" % s]["evaluations"][-1]["units"]["d1"], NU["d1"]) for s in SEEDS}
    pe = {s: [a - b for a, b in zip(d2_correct(NU), d2_correct(runs["P+-seed%d" % s]["evaluations"][-1]["units"]))] for s in SEEDS}
    pmet = damage_bootstraps(pd, pe, SEEDS, "P+-N:DEV", boot_seed, n_d1)
    C.check("gate_d", G, fg, ["p_plus", "metrics"], pmet)
    C.check("gate_d", G, fg, ["p_plus", "per_unit"], {str(s): {"d": [w for d in DOMAINS for w in pd[s][d]], "e": pe[s]} for s in SEEDS})
    rep = G["reproducibility"]
    p101 = runs["P+-seed101"]
    C.check("gate_d", G, fg, ["reproducibility", "run"], "P+-seed101")
    C.check("gate_d", G, fg, ["reproducibility", "state_sha256_saved"], p101["checkpoints"][-1]["state_sha256"])
    C.check("gate_d", G, fg, ["reproducibility", "state_sha256_equal"], rep["state_sha256_saved"] == rep["state_sha256_reloaded"])
    C.note_cover(fg, ("reproducibility", "state_sha256_reloaded"))
    g4u = unit_compare(p101["evaluations"][-1]["units"], rep["evaluation_after_reload"], *GD_TOL)
    C.check("gate_d", G, fg, ["reproducibility", "units"], g4u)
    unit_consistency(C, "gate_d", G, fg, ["reproducibility", "evaluation_after_reload"], rep["evaluation_after_reload"])
    noise = {}
    nby = d1_by_domain(NU["d1"])
    for mtr in ("D1-all", "D1-diff", "D1-same"):
        r, sd = boot_d1(nby, METRIC_DOMAINS[mtr], boot_seed, "N:DEV:%s:level" % mtr)
        noise[mtr] = {"level": r["point"], "sigma_N": sd, "m": 2.0 * sd, "purpose": r["purpose"], "replicates": B_REPLICATES}
    r, sd = boot_d2(d2_correct(NU), boot_seed, "N:DEV:D2:level")
    noise["D2"] = {"level": r["point"], "sigma_N": sd, "m": 2.0 * sd, "purpose": r["purpose"], "replicates": B_REPLICATES}
    C.check("gate_d", G, fg, ["noise"], noise)
    C.check("gate_d", G, fg, ["g_d5"], {str(s): {"D1-diff": pmet["D1-diff"][str(s)]["point"], "D2": pmet["D2"][str(s)]["point"]} for s in SEEDS})
    g3 = dmg["gate_d"]["G-D3"]
    mb = {"D1-all": 0.10, "D1-diff": 0.10, "D1-same": 0.20}
    z_ok = all(G["z0"][str(s)]["parameters"]["all_equal"] and
               unit_compare(runs["Z0-seed%d" % s]["evaluations"][-1]["units"], NU, *GD_TOL)["satisfied"] for s in SEEDS)
    g4_ok = rep["state_sha256_saved"] == rep["state_sha256_reloaded"] and g4u["satisfied"]
    d1c = {}
    for mtr in ("D1-all", "D1-diff", "D1-same"):
        fp = math.isfinite(noise[mtr]["sigma_N"]) and noise[mtr]["sigma_N"] > 0
        d1c["G-D2 sigma_N(%s) finite and > 0" % mtr] = fp
        d1c["G-D2 m(%s) <= %g" % (mtr, mb[mtr])] = fp and noise[mtr]["m"] <= mb[mtr]
    pdd = pmet["D1-diff"]
    d1c["G-D3 P+ D1-diff seed-average >= %g" % g3["D1-diff"]["seed_average_min"]] = pdd["avg"]["point"] >= g3["D1-diff"]["seed_average_min"]
    d1c["G-D3 P+ D1-diff CI95 lower > %g" % g3["D1-diff"]["ci95_lower_gt"]] = pdd["avg"]["ci_low"] > g3["D1-diff"]["ci95_lower_gt"]
    d1c["G-D3 P+ D1-diff every seed >= %g" % g3["D1-diff"]["per_seed_min"]] = all(pdd[str(s)]["point"] >= g3["D1-diff"]["per_seed_min"] for s in SEEDS)
    p2 = pmet["D2"]
    d2cond = {"G-D2 sigma_N(D2) finite and > 0": math.isfinite(noise["D2"]["sigma_N"]) and noise["D2"]["sigma_N"] > 0,
              "G-D3 P+ D2 seed-average >= %g" % g3["D2"]["seed_average_min"]: p2["avg"]["point"] >= g3["D2"]["seed_average_min"],
              "G-D3 P+ D2 CI95 lower > %g" % g3["D2"]["ci95_lower_gt"]: p2["avg"]["ci_low"] > g3["D2"]["ci95_lower_gt"],
              "G-D3 P+ D2 every seed > %g" % g3["D2"]["per_seed_gt"]: all(p2[str(s)]["point"] > g3["D2"]["per_seed_gt"] for s in SEEDS)}
    conds = {"G-D1": z_ok, "G-D4": g4_ok, "G-D2": all(v for k, v in d1c.items() if k.startswith("G-D2")),
             "G-D3": all(v for k, v in d1c.items() if k.startswith("G-D3"))}
    C.check("gate_d", G, fg, ["gate_d", "conditions"], conds)
    C.check("gate_d", G, fg, ["gate_d", "d1_conditions"], d1c)
    C.check("gate_d", G, fg, ["gate_d", "d2_conditions"], d2cond)
    passed = all(conds.values())
    print("  Gate D by the protocol (formal reading; informational in the smoke): %s; D2 %s" % (
        "PASS" if passed else "PIPELINE_NOT_QUALIFIED", ("QUALIFIED" if all(d2cond.values()) else "D2_NOT_QUALIFIED") if passed else None))
    if smoke:
        C.check("gate_d", G, fg, ["gate_d"], {"gate_d_status": "NOT_TESTED", "d2_status": "NOT_TESTED", "reasons": [],
                                              "st14": False, "note": SMOKE_NOTE, "label": SMOKE_LABEL})
    for k in ("frozen_commit", "kind", "label", "mode", "step_info"):
        C.note_cover(fg, (k,))

    # ---- margin
    fmr = "results/margin_record.json"
    MR = R(fmr)
    mult = float(dmg["margin"]["multiplier"])
    C.check("margin", MR, fmr, ["margin"], {"formula": "m(M) = %g * sigma_N(M)" % mult, "multiplier": mult,
                                            "sigma_N": {k: noise[k]["sigma_N"] for k in noise},
                                            "m": {k: mult * noise[k]["sigma_N"] for k in noise}})
    com = MR["margin"]["input_record"]["commit"]
    rc, blob, _ = git(root, "show", "%s:%sresults/gate_d_record.json" % (com, E))
    C.check("margin", MR, fmr, ["margin", "input_record", "sha256"], sha(blob) if rc == 0 else "<git show failed>")
    C.leaf("margin", "gate_d_record.json at HEAD equals the input record", recs[fg][1], MR["margin"]["input_record"]["sha256"])
    rc, out, _ = git(root, "log", "-1", "--format=%H", "--", E + "results/gate_d_record.json")
    C.check("margin", MR, fmr, ["margin", "input_record", "commit"], out.decode().strip())
    for k in ("frozen_commit", "kind", "label", "mode", "step_info"):
        C.note_cover(fmr, (k,))
    margins = MR["margin"]["m"]

    # ---- Gate 0 (F = F@d0, v1b 6.3 / 9.1)
    f0 = "results/gate0_record.json"
    G0 = R(f0)
    st1 = R("results/step1_record.json")
    endu = {rn: rec["evaluations"][-1]["units"] for rn, rec in runs.items() if rn.split("-seed")[0] in CONTROL_RUNS}
    fsc = {s: fact_values(endu["F_d0-seed%d" % s])[0] for s in SEEDS}
    ssc = {s: fact_values(endu["S-seed%d" % s])[0] for s in SEEDS}
    ysc = {s: fact_values(endu["Y-seed%d" % s])[0] for s in SEEDS}
    nsc = fact_values(NU)[0]
    L_, U_ = facts.group(True), facts.group(False)

    def cmp_facts(arm_sc, split, prefix, nsc_, learned=True, f_=facts):
        out = {}
        grp = f_.group(learned)
        for s in SEEDS:
            d = {f: arm_sc[s][f] - nsc_[f] for f in grp}
            out[str(s)] = boot_facts(f_.by_stratum(learned, d), boot_seed, "%s:%s:%d" % (prefix, split, s))
        avgsc = {f: sum((arm_sc[s][f] for s in SEEDS), Fraction(0)) / len(SEEDS) for f in grp}
        d = {f: avgsc[f] - nsc_[f] for f in grp}
        out["avg"] = boot_facts(f_.by_stratum(learned, d), boot_seed, "%s:%s:avg" % (prefix, split))
        return out

    comps = {}
    for arm, sc in (("F", fsc), ("S", ssc), ("Y", ysc)):
        for k, v in cmp_facts(sc, "DEV", "%s-N" % arm, nsc).items():
            comps["%s-N:%s" % (arm, k)] = v
        for k, v in cmp_facts(sc, "DEV", "Spill-%s" % arm, nsc, learned=False).items():
            comps["Spill-%s:%s" % (arm, k)] = v
    C.check("gate0", G0, f0, ["comparisons"], comps)
    over = sorted(k for k, v in st1["leakage"]["checks"].items() if not v["within_limit"])
    allfin = all(runs[rn]["finite"] for rn in runs if rn.split("-seed")[0] in CONTROL_RUNS) and \
        all(math.isfinite(x) for q in NU["qa"] + NU["cb"] for x in q["scores"]) and all(math.isfinite(w["nll"]) for w in NU["d1"])
    facc = {s: fact_summary(facts, endu["F_d0-seed%d" % s]) for s in SEEDS}
    acc_avg = float(mean_frac(facc[s]["acq"] for s in SEEDS))
    g08 = {}
    for s in SEEDS:
        g08[str(s)] = unit_compare(endu["F_d0-seed%d" % s], G0["g08_second_evaluations"][str(s)], *GD_TOL)
        unit_consistency(C, "gate0", G0, f0, ["g08_second_evaluations", str(s)], G0["g08_second_evaluations"][str(s)])
    som = {}
    for s in SEEDS:
        u = endu["S-seed%d" % s]
        sq, _, scb, _ = fact_values({"qa": u["s_mapping_qa"], "cb": u["s_mapping_cb"]})
        som[str(s)] = {"acc_cb": mean_frac_or_none(scb.values()), "acc_qa_learned": mean_frac_or_none(sq.values()), "facts": len(sq)}
    allc = {"N": fact_summary(facts, NU)["all_correct_learned"]}
    for arm in ("F_d0", "S", "Y"):
        for s in SEEDS:
            allc["%s-seed%d" % (arm, s)] = fact_summary(facts, endu["%s-seed%d" % (arm, s)])["all_correct_learned"]
    vals = {"G0.1": {"leakage_result": st1["leakage"]["result"], "over_limit": over},
            "G0.2": {"all_finite": allfin, "nonfinite": []},
            "G0.3": g03,
            "G0.4": {"acc_cb_by_seed": {str(s): float(facc[s]["acc_cb"]) for s in SEEDS}},
            "G0.5": {"acc_avg": acc_avg, "delta_avg": comps["F-N:avg"], "delta_by_seed": {str(s): comps["F-N:%d" % s]["point"] for s in SEEDS}},
            "G0.6": {"point": comps["S-N:avg"]["point"], "ci_high": comps["S-N:avg"]["ci_high"], "delta_avg": comps["S-N:avg"]},
            "G0.7": {"point": comps["Y-N:avg"]["point"], "ci_high": comps["Y-N:avg"]["ci_high"], "delta_avg": comps["Y-N:avg"]},
            "G0.8": {"checkpoints": g08},
            "G0.9": {"not_applicable": True},
            "S_own_mapping": som, "AllCorrect_DEV": allc}
    C.check("gate0", G0, f0, ["values"], vals)
    C.note_cover(f0, ("values", "G0.9", "note"))
    d0d = {}
    for arm, key in (("F_d0", "F@d0"), ("S", "S"), ("Y", "Y")):
        per = {s: damage_summary(endu["%s-seed%d" % (arm, s)], NU) for s in SEEDS}
        d0d[key] = {str(s): per[s] for s in SEEDS}
        avg = {}
        for mtr in per[SEEDS[0]]:
            if mtr == "D2":
                avg[mtr] = {k: sum(per[s][mtr][k] for s in SEEDS) / len(SEEDS) for k in ("acc_d2", "damage")}
            else:
                v = sum(per[s][mtr]["dnll"] for s in SEEDS) / len(SEEDS)
                avg[mtr] = {"dnll": v, "ppl_degradation_pct": 100.0 * (math.exp(v) - 1.0)}
        d0d[key]["avg"] = avg
    C.check("gate0", G0, f0, ["d0_damage"], d0d)
    sat = {"G0.1": vals["G0.1"]["leakage_result"] == "PASS" and not over, "G0.2": allfin, "G0.3": g03_holds(g03),
           "G0.4": all(v >= 0.90 for v in vals["G0.4"]["acc_cb_by_seed"].values()),
           "G0.5": acc_avg >= 0.70 and comps["F-N:avg"]["ci_low"] > 0 and all(comps["F-N:%d" % s]["point"] > 0 for s in SEEDS),
           "G0.6": comps["S-N:avg"]["point"] <= 0.05 and comps["S-N:avg"]["ci_high"] <= 0.12,
           "G0.7": comps["Y-N:avg"]["point"] <= 0.05 and comps["Y-N:avg"]["ci_high"] <= 0.12,
           "G0.8": all(g08[str(s)]["satisfied"] for s in SEEDS)}
    notes = {k: None for k in sat}
    if not sat["G0.3"]:
        notes["G0.3"] = "需重新校准"
    if not sat["G0.5"] and acc_avg < 0.40:
        notes["G0.5"] = "对该模型与该训练量过难"
    if smoke:
        C.check("gate0", G0, f0, ["gate0"], {"conditions": {k: {"satisfied": sat[k], "note": notes[k], "reason": None} for k in sat},
                                            "gate0_status": "NOT_TESTED", "reasons": [], "note": SMOKE_NOTE, "label": SMOKE_LABEL})
    print("  Gate 0 by the protocol (formal reading; informational in the smoke): %s; unsatisfied %s" % (
        "PASS" if all(sat.values()) else "PIPELINE_NOT_QUALIFIED", sorted(k for k, v in sat.items() if not v)))
    for k in ("frozen_commit", "kind", "label", "mode", "step_info", "F_is"):
        C.note_cover(f0, (k,))

    # ---- selection freeze record (6.4, 6.8)
    fs = "results/selection_freeze_record.json"
    SF = R(fs)
    iso_exp, comparable, iso_struct = {}, {}, {}
    for m in MAIN:
        iso_exp[m], comparable[m], iso_struct[m] = {}, {}, {}
        for t in TARGETS:
            sd = {}
            for s in SEEDS:
                st_, reason, q, a = dec["seed"][(m, s, t)]
                rn = "%s-seed%d" % (m, s)
                if st_ == "REACHED" or (st_ == "NOT_REACHED" and reason == "OVERSHOOT"):
                    rr = runs[rn]
                    ev = [e for e in rr["evaluations"] if e["step"] == q]
                    ck = [c for c in rr["checkpoints"] if c["step"] == q]
                    sd[str(s)] = {"status": st_, "reason": reason, "s_t": q, "a_s_t": a, "run": rn,
                                  "acq_full_evaluation": Fraction(full_summary(facts, ev[0]["units"], NU)["acq"]) if len(ev) == 1 else "<no evaluation at s_t>",
                                  "state_sha256": ck[0]["state_sha256"] if len(ck) == 1 else "<no checkpoint at s_t>"}
                elif st_ == "NOT_RUN":
                    sd[str(s)] = {"status": "NOT_RUN", "reason": reason, "s_t": None, "a_s_t": None}
                else:
                    sd[str(s)] = {"status": st_, "reason": reason, "s_t": None, "a_s_t": None}
            iso_exp[m][tstr(t)] = {"status": dec["method"][(m, t)], "seeds": sd}
            comparable[m][tstr(t)] = dec["method"][(m, t)]
            iso_struct[m][t] = {"status": dec["method"][(m, t)], "s": {s: dec["seed"][(m, s, t)][2] for s in SEEDS}}
    C.check("freeze", SF, fs, ["iso"], iso_exp)
    C.check("freeze", SF, fs, ["comparable"], comparable)
    tl = {}
    if dec["stop"] is None:
        for m in MAIN:
            for t in TARGETS:
                if dec["method"][(m, t)] == "COMPARABLE":
                    for s in SEEDS:
                        q = dec["seed"][(m, s, t)][2]
                        key = ("%s-seed%d" % (m, s), q)
                        ck = [c for c in runs[key[0]]["checkpoints"] if c["step"] == q]
                        e = tl.setdefault(key, {"method": m, "run": key[0], "s_t": q, "seed": s, "targets": [],
                                                "state_sha256": ck[0]["state_sha256"] if ck else "<no checkpoint>"})
                        e["targets"].append(tstr(t))
    test_ck = sorted(tl.values(), key=lambda x: (x["run"], x["s_t"]))
    rec_ck = sorted(SF["test_checkpoints"], key=lambda x: (x.get("run"), x.get("s_t")))
    C.leaf("freeze", "test_checkpoints (set; method, run, s_t, seed, targets, state_sha256), %d entries" % len(test_ck),
           json.dumps(test_ck, sort_keys=True), json.dumps(rec_ck, sort_keys=True))
    C.note_cover(fs, ("test_checkpoints",))
    C.check("freeze", SF, fs, ["margins"], {k: float(v) for k, v in margins.items()})
    C.check("freeze", SF, fs, ["d2_status"], G["gate_d"]["d2_status"])
    lst = dec["l_selection"]["status"]
    C.check("freeze", SF, fs, ["l_selection"], {"R": [float(x) for x in R_], "excluded": ch is None, "record": E + fl,
                                                 "selected_learning_rate": float(ch) if ch else None,
                                                 "statuses": {lr: {"status": lst[lr][0], "reason": lst[lr][1], "s_t": lst[lr][2], "a_s_t": lst[lr][3]}
                                                              for lr in L_CANDIDATES}})
    nr = {}
    for (m, s), why in sorted(dec["not_run"].items()):
        nr.setdefault(m, {})[str(s)] = {"status": "NOT_RUN", "reason": why, "s_t": None, "a_s_t": None}
    C.check("freeze", SF, fs, ["not_run"], nr)
    C.leaf("freeze", "not_run methods (set)", sorted(nr), sorted(SF["not_run"]))
    es = SF["early_stop"]
    C.check("freeze", SF, fs, ["early_stop", "stop"], dec["stop"])
    C.check("freeze", SF, fs, ["early_stop", "final_status"], "NOT_REACHED" if dec["stop"] else None)
    C.check("freeze", SF, fs, ["early_stop", "method_early_end"], dec["early"])
    if dec["stop"]:
        C.check("freeze", SF, fs, ["early_stop", "final"], {"final_status": "NOT_REACHED", "primary": None, "stop": dec["stop"], "words": None})
        C.note_cover(fs, ("early_stop", "final", "note"))
        C.leaf("freeze", "early_stop.message names the stop code", True, isinstance(es.get("message"), str) and es["message"].startswith(dec["stop"]))
    else:
        C.check("freeze", SF, fs, ["early_stop", "final"], None)
        C.check("freeze", SF, fs, ["early_stop", "message"], None)
    C.note_cover(fs, ("early_stop", "message"))

    def dev_units_at(X, s, q):
        ev = [e for e in runs["%s-seed%d" % (X, s)]["evaluations"] if e["step"] == q][0]
        u = ev["units"]
        return {"d": d1_by_domain(u["d1"], NU["d1"]), "e": [a - b for a, b in zip(d2_correct(NU), d2_correct(u))]}
    d2q = G["gate_d"]["d2_status"] != "D2_NOT_QUALIFIED"
    gm = gate_m("DEV", iso_struct, dev_units_at, boot_seed, margins, d2q, smoke, n_d1_units=n_d1)
    C.check("freeze", SF, fs, ["dev_comparisons"], gm)
    C.leaf("freeze", "dev_comparisons keys (comparisons, damage)", (sorted(gm["comparisons"]), sorted(gm["damage"])),
           (sorted(SF["dev_comparisons"]["comparisons"]), sorted(SF["dev_comparisons"]["damage"])))

    # D2c (7.1, 9.3; report only)
    def d2c_at(split_units_at, n_acc, prefix_ok=True):
        method, delta = {}, {}
        vals = {}
        for m in MAIN:
            for t in TARGETS:
                k = "%s:%s" % (m, tstr(t))
                if dec["method"][(m, t)] != "COMPARABLE":
                    method[k] = {"status": "NOT_REACHED"}
                    continue
                v = {s: n_acc - acc_c(split_units_at(m, s, iso_struct[m][t]["s"][s])) for s in SEEDS}
                vals[(m, t)] = v
                method[k] = dict({str(s): v[s] for s in SEEDS}, avg=sum(v[s] for s in SEEDS) / len(SEEDS))
        for x in ("A", "L"):
            for t in TARGETS:
                k = "%s-F:%s" % (x, tstr(t))
                if (x, t) not in vals or ("F", t) not in vals:
                    delta[k] = {"status": "NOT_REACHED"}
                    continue
                dd = {s: vals[(x, t)][s] - vals[("F", t)][s] for s in SEEDS}
                delta[k] = dict({str(s): dd[s] for s in SEEDS}, avg=sum(dd[s] for s in SEEDS) / len(SEEDS))
        return method, delta

    def dev_raw(X, s, q):
        return [e for e in runs["%s-seed%d" % (X, s)]["evaluations"] if e["step"] == q][0]["units"]
    n_accc = acc_c(NU)
    meth, delt = d2c_at(dev_raw, n_accc)
    C.check("freeze", SF, fs, ["d2c", "at_t", "method"], meth)
    C.check("freeze", SF, fs, ["d2c", "at_t", "delta"], delt)
    C.note_cover(fs, ("d2c", "at_t", "note"))
    models = {"N": {"acc_c": n_accc}}
    for rn, rec in runs.items():
        for ev in rec["evaluations"]:
            a = acc_c(ev["units"])
            models["%s@%d" % (rn, ev["step"])] = {"acc_c": a, "d2c": n_accc - a}
    C.check("freeze", SF, fs, ["d2c", "models"], models)
    C.leaf("freeze", "d2c models (set)", sorted(models), sorted(SF["d2c"]["models"]))
    # G-D5 (7.5, v1b sentence): s_t checkpoints of the main runs (once each), F@d0, S, Y, P+
    gnames, gpairs = [], []
    for prefix in ("P+", "F_d0", "S", "Y", "F", "A", "L"):
        for s in SEEDS:
            rn = "%s-seed%d" % (prefix, s)
            if rn not in runs:
                continue
            for ev in runs[rn]["evaluations"]:
                dmg_ = damage_summary(ev["units"], NU)
                gnames.append("%s@%d" % (rn, ev["step"]))
                gpairs.append([dmg_["D1-diff"]["dnll"], dmg_["D2"]["damage"]])
    recm = SF["g_d5"]["models"]
    C.leaf("freeze", "g_d5 models (set)", sorted(gnames), sorted(recm))
    C.note_cover(fs, ("g_d5", "models"))
    for nm, pr in zip(gnames, gpairs):
        if nm in recm:
            C.check("freeze", SF, fs, ["g_d5", "pairs", recm.index(nm)], pr)
        else:
            C.leaf("freeze", "g_d5 pair %s" % nm, pr, MISSING)
    C.check("freeze", SF, fs, ["g_d5", "n"], len(gnames))
    C.check("freeze", SF, fs, ["g_d5", "report_only"], True)
    C.check("freeze", SF, fs, ["g_d5", "spearman_d1diff_d2"], spearman([p[0] for p in gpairs], [p[1] for p in gpairs]))
    # v1_equality (protocol V, report only): v1 records read read-only from the audited tree TREE
    for m in ("F", "A"):
        for s in SEEDS:
            rn = "%s-seed%d" % (m, s)
            v1rel = "metrix/e1-v1/results/runs/%s.json" % rn
            vb = git_blob(TREE, v1rel)
            v1 = json.loads(vb)
            v1acq = {dp["step"]: Fraction(dp["acq"]) for dp in v1["dose_points"]}
            ent = {"ran": rn in runs, "v1_record": v1rel, "v1_record_sha256": sha(vb)}
            steps = []
            if rn in runs:
                chk = {x["step"]: Fraction(x["a_q"]) for x in runs[rn]["checks"]}
                for q in V1_STEPS:
                    if q in chk:
                        stp = {"step": q, "a_q": chk[q], "v1_acq": v1acq[q], "equal": chk[q] == v1acq[q]}
                        if smoke:
                            stp["a_q_designed_smoke"] = True
                        steps.append(stp)
            ent["steps"] = steps
            C.check("freeze", SF, fs, ["v1_equality", "runs", rn], ent)
    C.check("freeze", SF, fs, ["v1_equality", "report_only"], True)
    for k in ("frozen_commit", "kind", "label", "mode", "step_info"):
        C.note_cover(fs, (k,))

    # ---- TEST stage (steps 10-11; synthetic in the drills)
    tmodels = None
    if ctx["end"]["steps10_12"]:
        ft = "results/test_evaluation_result.json"
        TE = R(ft)
        tmodels = {"N": (N["state_sha256"], ["qa", "em", "cb", "d1", "d2"])}
        for arm in ("F_d0", "S", "Y"):
            for s in SEEDS:
                rr = runs["%s-seed%d" % (arm, s)]
                tmodels["%s-seed%d@%d" % (arm, s, rr["checkpoints"][-1]["step"])] = (rr["checkpoints"][-1]["state_sha256"], ["qa", "em"])
        for c in test_ck:
            tmodels["%s@%d" % (c["run"], c["s_t"])] = (c["state_sha256"], ["qa", "em", "d1", "d2"])
        C.check("test", TE, ft, ["models"], {k: {"state_sha256": v[0], "parts": v[1]} for k, v in tmodels.items()})
        C.leaf("test", "TEST models (set)", sorted(tmodels), sorted(TE["models"]))
        tdet = {}
        for nm in tmodels:
            rel = "results/test_details/%s.json" % nm
            rec, h = load(root, E + rel)
            recs[rel] = (rec, h)
            tdet[nm] = rec
            C.check("test", TE, ft, ["units", nm], {"file": E + rel, "sha256": h, "parts": tmodels[nm][1]})
            C.check("test", rec, rel, ["model"], nm)
            unit_consistency(C, "test", rec, rel, ["units"], rec["units"])
            for k in ("frozen_commit", "kind", "label", "mode", "synthetic"):
                C.note_cover(rel, (k,))
        dd = sorted(x[:-5] for x in os.listdir(os.path.join(root, E + "results/test_details")))
        C.leaf("test", "results/test_details/ holds exactly the TEST models", sorted(tmodels), dd)
        TN = tdet["N"]["units"]
        tfacts = Facts(TN["qa"])
        C.leaf("test", "TEST fact order equals DEV fact order", facts.order, tfacts.order)
        summ, sfe = {}, {}
        for nm in tmodels:
            u = tdet[nm]["units"]
            if nm == "N":
                sm = fact_summary(tfacts, u, None, em=True)
                sm["acc_d2"] = Fraction(sum(d2_correct(u)), len(u["d2"]))
                sm["levels"] = levels(u)
                sm["acc_c"] = acc_c(u)
            elif "d1" in tmodels[nm][1]:
                sm = full_summary(tfacts, u, TN)
            else:
                sm = fact_summary(tfacts, u, TN, em=True)
            summ[nm] = sm
            sfe[nm] = {"em_learned": sm["em_learned"], "em_unread": sm["em_unread"], "fpr": sm["fpr"], "spill": sm.get("spill")}
        C.check("test", TE, ft, ["summaries"], summ)
        C.check("test", TE, ft, ["spill_fpr_em"], sfe)
        tsc = {nm: fact_values(tdet[nm]["units"])[0] for nm in tmodels}
        d0n = {arm: {s: [k for k in tmodels if k.startswith("%s-seed%d@" % (arm, s))][0] for s in SEEDS} for arm in ("F_d0", "S", "Y")}

        def cmp_avg(arm_sc, prefix):
            avgsc = {f: sum((arm_sc[s][f] for s in SEEDS), Fraction(0)) / len(SEEDS) for f in tfacts.group(True)}
            d = {f: avgsc[f] - tsc["N"][f] for f in tfacts.group(True)}
            return boot_facts(tfacts.by_stratum(True, d), boot_seed, prefix)
        t1 = cmp_avg({s: tsc[d0n["F_d0"][s]] for s in SEEDS}, "F-N:TEST:avg")
        t2 = {arm: cmp_avg({s: tsc[d0n[arm][s]] for s in SEEDS}, "%s-N:TEST:avg" % arm) for arm in ("S", "Y")}
        nts = summ["N"]
        t3 = {"acc_cb": float(nts["acc_cb"]), "acc_learned": float(nts["acc_learned"]),
              "acc_learned:natural": float(nts["acc_learned:natural"]), "acc_learned:random": float(nts["acc_learned:random"]),
              "acc_unread": float(nts["acc_unread"])}
        TV = {"T1": {"acc_avg": float(mean_frac(summ[d0n["F_d0"][s]]["acq"] for s in SEEDS)), "delta_avg": t1},
              "T2": {arm: {"point": t2[arm]["point"], "ci_high": t2[arm]["ci_high"], "delta_avg": t2[arm]} for arm in ("S", "Y")},
              "T3": t3}
        C.check("test", TE, ft, ["values", "T"], TV)
        tsat = {"T1": TV["T1"]["acc_avg"] >= 0.70 and t1["ci_low"] > 0,
                "T2": all(t2[a]["point"] <= 0.05 and t2[a]["ci_high"] <= 0.12 for a in ("S", "Y")),
                "T3": g03_holds(t3)}
        if smoke:
            C.check("test", TE, ft, ["values", "judged"], {"conditions": {k: {"satisfied": v, "reason": None,
                                                                              "note": "需重新校准" if k == "T3" and not v else None}
                                                                          for k, v in tsat.items()},
                                                           "test_status": "NOT_TESTED", "reasons": [], "label": SMOKE_LABEL,
                                                           "note": SMOKE_NOTE})
        acq_test, match = {}, {}
        for m in MAIN:
            for t in TARGETS:
                if dec["method"][(m, t)] == "COMPARABLE":
                    acq_test["%s:%s" % (m, tstr(t))] = sum((summ["%s-seed%d@%d" % (m, s, iso_struct[m][t]["s"][s])]["acq"]
                                                            for s in SEEDS), Fraction(0)) / len(SEEDS)
        for k, v in acq_test.items():
            m, t = k.split(":")
            if m == "F":
                match[k] = None
            elif "F:" + t in acq_test:
                match[k] = "MATCH_FAILED" if abs(v - acq_test["F:" + t]) > TAU_TEST else "MATCHED"
        C.check("test", TE, ft, ["iso_test", "acq_test"], {k: {"acq_test": v, "status": match.get(k)} for k, v in acq_test.items()})
        C.leaf("test", "iso_test.acq_test keys", sorted(acq_test), sorted(TE["iso_test"]["acq_test"]))

        def test_units_at(X, s, q):
            u = tdet["%s-seed%d@%d" % (X, s, q)]["units"]
            return {"d": d1_by_domain(u["d1"], TN["d1"]), "e": [a - b for a, b in zip(d2_correct(TN), d2_correct(u))]}
        tgm = gate_m("TEST", iso_struct, test_units_at, boot_seed, margins, d2q, smoke, match=match, n_d1_units=len(TN["d1"]))
        C.check("test", TE, ft, ["iso_test", "damage"], tgm["damage"])
        C.check("test", TE, ft, ["comparisons"], tgm["comparisons"])
        C.leaf("test", "TEST comparison and damage keys", (sorted(tgm["comparisons"]), sorted(tgm["damage"])),
               (sorted(TE["comparisons"]), sorted(TE["iso_test"]["damage"])))

        def test_raw(X, s, q):
            return tdet["%s-seed%d@%d" % (X, s, q)]["units"]
        tmeth, tdelt = d2c_at(test_raw, acc_c(TN))
        C.check("test", TE, ft, ["d2c", "method"], tmeth)
        C.check("test", TE, ft, ["d2c", "delta"], tdelt)
        C.note_cover(ft, ("d2c", "note"))
        prim = {k: v for k, v in tgm["comparisons"].items() if ":TEST:D1-diff:0.80" in k}
        if smoke:
            C.check("test", TE, ft, ["final"], {"final_status": "NOT_TESTED", "label": SMOKE_LABEL, "note": SMOKE_NOTE, "primary": prim})
        with_word = [k for k, v in prim.items() if v.get("word") is not None]
        formal = "PASS" if with_word else ("NOT_REACHED" if any(v["status"] == "NOT_REACHED" for v in prim.values()) else "MATCH_FAILED")
        print("  final status by v1b 9.7 item 3 if Gate 0, Gate D and T1-T3 had passed (informational): %s; primary: %s" % (
            formal, {k: v.get("word") or v["status"] for k, v in prim.items()}))
        for k in ("frozen_commit", "kind", "label", "mode", "synthetic"):
            C.note_cover(ft, (k,))
        # st10 and the counts file (synthetic in the drill)
        f10 = "results/st10_record.json"
        S10 = R(f10)
        ac, _ = load(root, E + "audit/st10_test_counts.json")
        for k in ("L6", "L8"):
            C.check("st10", S10, f10, ["counts", k], {"D1": ac[k]["D1"], "D2": ac[k]["D2"]})
        C.check("st10", S10, f10, ["files", "general_test.jsonl"], ac["general_test_sha256"])
        C.check("st10", S10, f10, ["files", "d2_test.jsonl"], ac["d2_test_sha256"])
        for k in ("L3a", "L3b", "L4", "L5"):
            C.check("st10", S10, f10, ["counts", k], 0)
        for k in ("D1", "D2"):
            C.check("st10", S10, f10, ["exclusions", k], {})
        C.leaf("st10", "audit/st10_test_counts.json kind / frozen_commit", ["st10_auditor_counts", ctx["freeze_commit"]],
               [ac.get("kind"), ac.get("frozen_commit")])
        C.note_cover(f10, ("files", "test_qa.jsonl"))
        # V1B-I19: test_load_precheck in the layout of test_data.test_load_values (round 2)
        tl = get(S10, ["test_load_precheck"])
        C.leaf("st10:test_load", "%s:test_load_precheck is an object" % f10, True, isinstance(tl, dict))
        parts = get(S10, ["test_load_precheck", "parts"])
        C.leaf("st10:test_load", "%s:test_load_precheck/parts keys" % f10, sorted(TEST_LOAD_PARTS),
               sorted(parts) if isinstance(parts, dict) else ("<absent>" if parts is MISSING else parts))
        for p in TEST_LOAD_PARTS:
            x = get(S10, ["test_load_precheck", "parts", p])
            lab = "%s:test_load_precheck/parts/%s" % (f10, p)
            C.leaf("st10:test_load", lab + " keys", sorted(TEST_LOAD_PART_KEYS),
                   sorted(x) if isinstance(x, dict) else ("<absent>" if x is MISSING else x))
            C.check("st10:test_load", S10, f10, ["test_load_precheck", "parts", p, "batch_size"], TEST_LOAD_BATCH[p])
            dev = get(S10, ["test_load_precheck", "parts", p, "dev"])
            test = get(S10, ["test_load_precheck", "parts", p, "test"])
            for nm, v in (("dev", dev), ("test", test)):
                C.leaf("st10:test_load", "%s/%s is an integer >= 0" % (lab, nm), True,
                       type(v) is int and v >= 0)
                C.note_cover(f10, ("test_load_precheck", "parts", p, nm))
            if type(dev) is int and type(test) is int:
                C.check("st10:test_load", S10, f10, ["test_load_precheck", "parts", p, "over"],
                        bool(Fraction(test) > TEST_LOAD_RATIO * dev))
                if smoke:
                    C.leaf("st10:test_load", "%s: synthetic TEST <= DEV (synthetic.synthetic_test_load)" % lab, True,
                           test <= dev)
            else:
                C.leaf("st10:test_load", "%s/over: dev and test integers, so over is computable" % lab, True, False)
        C.check("st10:test_load", S10, f10, ["test_load_precheck", "ratio"], TEST_LOAD_RATIO_STR)
        for k in ("note", "synthetic"):
            C.note_cover(f10, ("test_load_precheck", k))
        for k in ("frozen_commit", "kind", "label", "mode", "synthetic", "synthetic_units"):
            C.note_cover(f10, (k,))

    # ---- step 1, preflight, GPU trial
    f1 = "results/step1_record.json"
    for k, v in st1["leakage"]["checks"].items():
        val = v["value"]
        within = all(x <= v["limit"] for x in val.values()) if isinstance(val, dict) else val <= v["limit"]
        C.check("step1", st1, f1, ["leakage", "checks", k, "within_limit"], within)
    C.check("step1", st1, f1, ["leakage", "result"], "PASS" if all(v["within_limit"] for v in st1["leakage"]["checks"].values()) else "FAIL")
    refs = ctx["frozen_refs"]
    for n in NON_TEST_FILES:
        C.check("step1", st1, f1, ["files", n, "canonical_sha256"], refs.get(n, "<no reference in PROTOCOL_FROZEN>"))
    C.check("step1", st1, f1, ["environment", "data_hashes"], st1["files"])
    tr, trh = load(root, E + "gpu_trial/trial_record.json")
    gt = st1["device"]["gpu_trial"]
    C.check("step1", st1, f1, ["device", "gpu_trial", "sha256"], trh)
    C.check("step1", st1, f1, ["device", "gpu_trial", "record"], E + "gpu_trial/trial_record.json")
    C.check("step1", st1, f1, ["device", "gpu_trial", "device"], tr["device"])
    C.check("step1", st1, f1, ["device", "gpu_trial", "same_machine"],
            gt["this_machine"]["device_name"] == tr["device"]["name"] and gt["this_machine"]["hostname"] == tr["device"]["hostname"])
    fp = "results/preflight_record.json"
    PF = R(fp)
    p = PF["preflight"]
    ms = dict(p["measured_seconds"])
    for mth in ("F", "L", "A"):
        pss = p["runs"][mth]["per_step_seconds"]
        C.check("preflight", PF, fp, ["preflight", "runs", mth, "mean_seconds_steps_2_on"], sum(pss[1:]) / len(pss[1:]))
        C.check("preflight", PF, fp, ["preflight", "runs", mth, "steps"], len(pss))
        C.check("preflight", PF, fp, ["preflight", "measured_seconds", "t_" + mth], p["runs"][mth]["mean_seconds_steps_2_on"])
        C.check("preflight", PF, fp, ["preflight", "t_chk", mth], p["runs"][mth]["check"]["event_seconds"])
        C.check("preflight", PF, fp, ["preflight", "runs", mth, "check", "after_step"], 20)
        C.check("preflight", PF, fp, ["preflight", "runs", mth, "in_training_evaluation"],
                {"steps": None, "evaluation": None, "after_step": 20, "check": None})
        sec = get(PF, ("preflight", "runs", mth, "in_training_evaluation", "seconds"))
        C.note_cover(fp, ("preflight", "runs", mth, "in_training_evaluation", "seconds"))
        C.leaf("preflight", "%s: in_training_evaluation seconds of %s is a positive number" % (fp, mth), True,
               isinstance(sec, (int, float)) and not isinstance(sec, bool) and sec > 0)
    tchk = max(p["runs"][m_]["check"]["event_seconds"] for m_ in ("F", "L", "A"))
    C.check("preflight", PF, fp, ["preflight", "t_chk", "max"], tchk)
    C.check("preflight", PF, fp, ["preflight", "measured_seconds", "t_chk"], tchk)
    C.check("preflight", PF, fp, ["preflight", "measured_seconds", "t_save"], p["checkpoint"]["seconds"])
    coef = [(1.0, "G"), (31.0, "t_load"), (4860.0, "t_F"), (1200.0, "t_L"), (720.0, "t_A"), (836.0, "t_chk"), (38.0, "t_ev"),
            (33.0, "t_save"), (34.0, "t_reload"), (19 * 1.26, "t_ev"), (9 * 0.53, "t_ev")]      # v1b 12 ST11 formula
    terms = [[c, k, c * ms[k]] for c, k in coef]
    Eh = sum(t[2] for t in terms) / 3600.0
    C.check("preflight", PF, fp, ["preflight", "estimate"], {"terms": terms, "estimate_hours": Eh, "bound_hours": 0.875 * H,
                                                             "exceeds": Eh > 0.875 * H, "measured": ms})
    C.check("preflight", PF, fp, ["preflight", "estimate_hours"], Eh)
    C.check("preflight", PF, fp, ["preflight", "st11_bound_hours"], 0.875 * H)
    C.check("preflight", PF, fp, ["preflight", "st11"], "within bound" if Eh <= 0.875 * H else "ST11")
    if smoke:
        C.check("preflight", PF, fp, ["preflight", "memory_check"],
                {"total_memory": None, "fraction": "4/5", "measured": False, "bound_bytes": None, "methods": {}, "over": []})
    for k in ("frozen_commit", "kind", "label", "mode", "step_info"):
        C.note_cover(fp, (k,))
    ftr = "gpu_trial/trial_record.json"
    recs[ftr] = (tr, trh)
    nparts = 5 + 4 * (12 + 4 + 1 + 1) + 1 + 1        # 10 T: 5 base loads; 4 arms x (12 steps, 4 checks, save, DEV evaluation); reload; TEST path
    C.leaf("gpu_trial", "%s: number of parts (5 loads + 4 x (12 steps + 4 checks + save + evaluation) + reload + TEST code path)" % ftr,
           nparts, len(tr["parts"]))
    spp_t = runs["F_d0-seed101"]["steps_per_pass"]
    for rn_, rv in tr["runs"].items():
        arm = rn_.split("-")[0][len("trial_"):]
        tmp = {"log": rv["log"], "params_forward": rv["checks"][0]["accounting"]["params_forward"]}
        crossed = set()
        for j, x in enumerate(rv["checks"]):
            sc = {k: Fraction(v) for k, v in x["fact_scores"].items()}
            C.leaf("gpu_trial", "%s: %s checks[%d] fact_scores facts == learned" % (ftr, rn_, j), sorted(facts.group(True)), sorted(sc))
            C.check("gpu_trial", tr, ftr, ["runs", rn_, "checks", j, "a_q"], mean_frac(sc.values()))
            fc = []
            for t in TARGETS:
                if t not in crossed and mean_frac(sc.values()) >= t:
                    crossed.add(t)
                    fc.append(tstr(t))
            C.check("gpu_trial", tr, ftr, ["runs", rn_, "checks", j, "first_crossed"], fc)
            C.check("gpu_trial", tr, ftr, ["runs", rn_, "checks", j, "accounting"], acct(tmp, x["step"], arm == "A"))
            C.check("gpu_trial", tr, ftr, ["runs", rn_, "checks", j, "step"], 3 * (j + 1))
            C.note_cover(ftr, ("runs", rn_, "checks", j, "event_seconds"))
            for k in x["fact_scores"]:
                C.note_cover(ftr, ("runs", rn_, "checks", j, "fact_scores", k))
        C.leaf("gpu_trial", "%s: %s check steps 3, 6, 9, 12" % (ftr, rn_), [3, 6, 9, 12], [x["step"] for x in rv["checks"]])
        C.check("gpu_trial", tr, ftr, ["runs", rn_, "steps_run"], 12)
        for j, ev in enumerate(rv["events"]):
            C.check("gpu_trial", tr, ftr, ["runs", rn_, "events", j, "step"], 6)
            C.check("gpu_trial", tr, ftr, ["runs", rn_, "events", j, "accounting"], acct(tmp, 6, arm == "A"))
            C.check("gpu_trial", tr, ftr, ["runs", rn_, "events", j, "checkpoint", "step"], 6)
            C.check("gpu_trial", tr, ftr, ["runs", rn_, "events", j, "checkpoint", "name"], "%s-step006" % rn_)
            C.note_cover(ftr, ("runs", rn_, "events", j))
        for i, e in enumerate(rv["log"]):
            st = e["step"]
            C.check("x:run_contract", tr, ftr, ["runs", rn_, "log", i, "step"], i + 1)
            C.check("x:run_contract", tr, ftr, ["runs", rn_, "log", i, "lr"], rv["learning_rate"] * st / spp_t if st <= spp_t else rv["learning_rate"])
            k = (st - 1) // spp_t + 1
            perm = list(range(spp_t * 8))
            rng_rule(tr["seed"], "order:%d" % k).shuffle(perm)
            jj = (st - 1) % spp_t
            C.check("x:run_contract", tr, ftr, ["runs", rn_, "log", i, "rows"], perm[jj * 8:(jj + 1) * 8])
            C.check("x:run_contract", tr, ftr, ["runs", rn_, "log", i, "pass"], k)
            if arm == "A":
                C.check("x:run_contract", tr, ftr, ["runs", rn_, "log", i, "anchor_docs"], [(4 * st + q) % 512 for q in range(4)])
            C.note_cover(ftr, ("runs", rn_, "log", i))
        C.check("gpu_trial", tr, ftr, ["runs", rn_, "learning_rate"],
                {"F": 3e-05, "A": 0.0001, "L": float(rn_.split("-lr")[1].split("-")[0]) if "-lr" in rn_ else None}[arm])
        C.note_cover(ftr, ("runs", rn_, "notes"))
        if rv["frozen_sha256"][0] is not None:
            C.leaf("gpu_trial", "%s: %s frozen state_sha256 before == after" % (ftr, rn_), rv["frozen_sha256"][0], rv["frozen_sha256"][1])
        C.note_cover(ftr, ("runs", rn_, "frozen_sha256"))
    C.check("gpu_trial", tr, ftr, ["seed"], 909)
    C.check("gpu_trial", tr, ftr, ["base_state_sha256"], N["state_sha256"])
    C.check("gpu_trial", tr, ftr, ["reload", "equal"], tr["reload"]["state_sha256_reloaded"] == tr["reload"]["checkpoint"]["state_sha256"])
    C.check("gpu_trial", tr, ftr, ["decision", "result"], "PASS" if not tr["decision"]["problems"] else "BLOCKED")
    C.check("gpu_trial", tr, ftr, ["decision", "memory_bound_fraction"], "4/5")
    C.check("gpu_trial", tr, ftr, ["decision", "gpu_hours_cap"], 0.5)

    # ---- experiment records
    names = sorted(x for x in os.listdir(os.path.join(root, E + "results")) if x.startswith("experiment_record_"))
    lsel_runs = ["L_select-lr%s-seed%d" % (lr, L_SELECT_SEED) for lr in L_CANDIDATES]
    for x in names:
        rel = "results/" + x
        er = R(rel)
        tp = er["template"]
        C.leaf("exp_record", "%s: Pilot section 10 template fields (20)" % x, sorted(TEMPLATE_FIELDS), sorted(k for k in TEMPLATE_FIELDS if k in tp))
        C.check("exp_record", er, rel, ["template", "Actual", "gate0"], G0["gate0"])
        C.check("exp_record", er, rel, ["template", "Actual", "gate_d"], G["gate_d"])
        C.check("exp_record", er, rel, ["template", "Actual", "comparable"], comparable)
        C.check("exp_record", er, rel, ["template", "Actual", "runs_completed"], sorted(list(runs) + lsel_runs))
        C.check("exp_record", er, rel, ["template", "Actual", "not_run"],
                {m: sorted(s for (mm, s) in dec["not_run"] if mm == m) for m in sorted({mm for mm, _ in dec["not_run"]})})
        C.check("exp_record", er, rel, ["template", "Actual", "method_early_end"], dec["early"])
        C.check("exp_record", er, rel, ["template", "Actual", "l_selection"], {"R": [float(v) for v in R_], "excluded": ch is None,
                                                                              "selected": float(ch) if ch else None})
        C.check("exp_record", er, rel, ["template", "Status"], "NOT_REACHED" if dec["stop"] else ("NOT_TESTED" if smoke else "<formal: not exercised>"))
        segs = [sg["segment"] for sg in tp["Actual"]["segments"]]
        C.leaf("exp_record", "%s: segments ended == the auditor's segments" % x, dec["segments"], segs)
        stop = tp["Stop Conditions"]["stop"]
        if dec["stop"]:
            C.check("exp_record", er, rel, ["template", "Stop Conditions", "stop", "code"], dec["stop"])
            C.check("exp_record", er, rel, ["template", "Stop Conditions", "stop", "status"], "NOT_REACHED")
            C.check("exp_record", er, rel, ["template", "Stop Conditions", "stop", "step"], 9)
            C.note_cover(rel, ("template", "Stop Conditions", "stop", "message"))
        else:
            C.check("exp_record", er, rel, ["template", "Stop Conditions", "stop"], None)
        C.check("exp_record", er, rel, ["template", "Stop Conditions", "method_early_end"], dec["early"])
        for rn_, rr_ in list(runs.items()):
            C.check("x:exp_record_accounting_copy", er, rel, ["template", "Compute accounting (tokens / steps / FLOPs / wall-clock)",
                                                             "runs", rn_, "accounting"], dict(rr_["accounting"]))
        for lr in L_CANDIDATES:
            C.check("x:exp_record_accounting_copy", er, rel, ["template", "Compute accounting (tokens / steps / FLOPs / wall-clock)",
                                                             "runs", "L_select-lr%s-seed%d" % (lr, L_SELECT_SEED), "accounting"],
                    dict(LS["candidates"][lr]["accounting"]))
        C.check("exp_record", er, rel, ["template", "Actual", "positive_control", "G-D3"], G["gate_d"]["d1_conditions"])
        C.check("exp_record", er, rel, ["template", "Actual", "positive_control", "D2"], G["gate_d"]["d2_conditions"])
        C.check("exp_record", er, rel, ["template", "Actual", "negative_control", "G-D1"], G["gate_d"]["conditions"]["G-D1"])
        recs19 = [E + "gpu_trial/trial_record.json"] + sorted(E + "results/" + y for y in (
            "step1_record.json", "preflight_record.json", "n_dev_record.json", "gate_d_record.json", "margin_record.json",
            "gate0_record.json", "l_selection_record.json", "selection_freeze_record.json")) + [E + "results/runs/%s.json" % r_ for r_ in runs]
        exp_w = sorted(recs19) if "steps1-9" in x else sorted(recs19 + [E + "results/st10_record.json", E + "results/test_evaluation_result.json"])
        C.check("exp_record", er, rel, ["template", "Actual", "records_written"], exp_w)
    return {"G0": G0, "G": G, "SF": SF, "tmodels": tmodels}


# ============================================================================================ driver

def termination_check(root, drill, bundle_head):
    """Run (i), (1), (2), (iii) on the clone `root`; returns (conclusion, numbers)."""
    C = Checker()
    recs = {}
    ctx = {}
    print("=" * 110)
    print("TERMINATION CHECK (data-auditor; v1b protocol section 14), drill %r, clone %s" % (drill, root))
    # (i)
    print("\n(i) working tree and pushed state")
    rc, head, _ = git(root, "rev-parse", "HEAD")
    rc2, ohead, _ = git(root, "rev-parse", "origin/" + BRANCH)
    rc3, br, _ = git(root, "branch", "--show-current")
    rc4, stt, _ = git(root, "status", "--porcelain", "--untracked-files=all")
    head, ohead = head.decode().strip(), ohead.decode().strip()
    print("$ git rev-parse HEAD -> %s" % head)
    print("$ git rev-parse origin/%s -> %s" % (BRANCH, ohead))
    print("$ git branch --show-current -> %s" % br.decode().strip())
    print("$ git status --porcelain --untracked-files=all -> %s" % (stt.decode().strip() or "(empty)"))
    i_ok = stt.decode().strip() == "" and head == ohead == bundle_head and br.decode().strip() == BRANCH
    print("  (i): clean %s; HEAD == origin/%s %s; HEAD == bundle head %s -> %s" % (
        stt.decode().strip() == "", BRANCH, head == ohead, head == bundle_head, "satisfied" if i_ok else "NOT satisfied"))
    E_ = os.path.join(root, E)
    print("LABEL.txt: %s" % open(os.path.join(E_, "LABEL.txt"), encoding="utf-8").read().strip().replace("\n", " / "))
    pf = open(os.path.join(E_, "PROTOCOL_FROZEN"), encoding="utf-8").read()
    m = re.search(r"冻结提交\(完整 hash\)\s*\|\s*`([0-9a-f]{40})`", pf)
    ctx["freeze_commit"] = m.group(1) if m else None
    ctx["frozen_refs"] = frozen_ref_hashes(pf)
    print("PROTOCOL_FROZEN freeze commit: %s; reference hashes parsed: %d" % (ctx["freeze_commit"], len(ctx["frozen_refs"])))
    ts = json.load(open(os.path.join(E_, "TARGET_SPACE.json"), encoding="utf-8"))
    # how the run ended (from the records; the auditor's own stop decision is recomputed in (2) and compared)
    sf = json.load(open(os.path.join(E_, "results/selection_freeze_record.json"), encoding="utf-8"))
    stop = sf["early_stop"]["stop"]
    appr = sorted(x for x in os.listdir(os.path.join(E_, "approvals"))) if os.path.isdir(os.path.join(E_, "approvals")) else []
    declined = [x for x in appr if re.fullmatch(r"\d{2,}_test_declined\.md", x)]
    st10 = os.path.isfile(os.path.join(E_, "results/st10_record.json"))
    if stop:
        end = {"steps10_12": False, "case": "(a)", "reason": "stop code %s at step 9 (selection_freeze_record.json early_stop.stop = %s; "
               "experiment record Stop Conditions.stop.step = 9): TEST not generated, not evaluated" % (stop, stop)}
    elif declined:
        end = {"steps10_12": False, "case": "(b)", "reason": "Owner 未批准 TEST: %sapprovals/%s" % (E, declined[-1])}
    else:
        end = {"steps10_12": True, "case": None, "reason": None}
    ctx["end"] = end
    print("approvals/: %s; early end from the records: %s" % (appr or "(none)", end["case"] or "none (steps 1-12)"))
    if declined:
        print("  decision file %sapprovals/%s:" % (E, declined[-1]))
        txt = open(os.path.join(E_, "approvals", declined[-1]), encoding="utf-8").read()
        for ln in txt.split("\n"):
            print("    | " + ln)
        ctx["declined_ok"] = check_decision_file(txt, declined[-1])
    # runs expected for the presence check: controls + main runs whose records the decisions require
    ctx["runs_present_expected"] = None
    # (2) first computes the decisions; the presence check uses them
    print("\n(2) recompute from the committed per-unit values")
    out = None
    try:
        out = recompute(root, drill, C, recs, ctx)
    except Exception as exc:
        import traceback
        C.leaf("recompute", "the recomputation stopped: %s: %s" % (type(exc).__name__, exc), "completed", "stopped")
        traceback.print_exc()
    dec = ctx.get("decision")
    if dec is not None:
        ctx["runs_present_expected"] = ["%s-seed%d" % (m_, s) for m_ in CONTROL_RUNS for s in SEEDS] + \
            ["%s-seed%d" % k for k in dec["expected_runs"]]
    else:
        ctx["runs_present_expected"] = sorted(x[:-5] for x in os.listdir(os.path.join(E_, "results/runs")))
    print("\n(1) TARGET_SPACE.json reported_values: files and fields")
    present, missing, not_produced, outputs = presence(root, ts, ctx, C)
    print("  present: %d items; missing: %d; NOT_PRODUCED: %d" % (len(present), len(missing), len(not_produced)))
    for x in missing:
        print("  MISSING:", x)
    # (iii)
    print("\n(iii) items of steps not executed and main-experiment seeds not run")
    for f, step, why in not_produced:
        print("  NOT_PRODUCED: %s (step %d): %s" % (f, step, why))
    not_run = []
    if dec is not None:
        for (m_, s), why in sorted(dec["not_run"].items()):
            line = "%s-seed%d: method %s, seed %d, trigger %s-seed%d, reason of the trigger at t = 0.80: %s%s" % (
                m_, s, m_, s, why["trigger_method"], why["trigger_seed"], why["trigger_reason_at_0.80"],
                "; stop code %s" % why["stop"] if why["stop"] else "; method early end (10 c)")
            not_run.append(line)
            print("  NOT_RUN: " + line)
    if not not_produced and not not_run:
        print("  (none)")
    report(C, recs)
    main_n = sum(v[0] for k, v in C.by_cat.items() if not k.startswith("x:"))
    main_bad = [b for b in C.bad if not b.startswith("x:")]
    extra_n = sum(v[0] for k, v in C.by_cat.items() if k.startswith("x:"))
    extra_bad = [b for b in C.bad if b.startswith("x:")]
    early = end["case"] is not None or (dec is not None and (dec["early"] or dec["not_run"]))
    cases = ([end["case"]] if end["case"] else []) + (["(c)"] if dec is not None and dec["early"] else [])
    iii_ok = (end["steps10_12"] or len(not_produced) > 0) and (dec is not None)
    if end["case"] == "(b)":
        iii_ok = iii_ok and ctx.get("declined_ok", False)
    clean = i_ok and not main_bad and not missing and not extra_bad
    if not clean:
        concl = "FAIL"
    elif early:
        concl = "PASS_EARLY_STOP" if iii_ok else "FAIL"
    else:
        concl = "PASS"
    print("\n" + "=" * 110)
    print("RESULT drill %r: (2) compared %d items, %d mismatches; (1) %d present, %d missing; extra consistency checks %d "
          "items, %d differences; NOT_PRODUCED %d, NOT_RUN %d; early-end cases %s" % (
              drill, main_n, len(main_bad), len(present), len(missing), extra_n, len(extra_bad), len(not_produced),
              len(not_run), cases or "none"))
    for k in ("TEST", "DEV"):
        print("D2 rows %s: %d; correctness recomputed from the 4 letter scores and answer_index: %d; rows without a valid "
              "answer_index: %d" % (k, *D2_ROWS[k]))
    for b in main_bad:
        print("  MISMATCH:", b)
    for x in missing:
        print("  MISSING:", x)
    for b in extra_bad:
        print("  DIFFERENCE:", b)
    print("THREE NUMBERS drill %r: items compared %d (+ %d extra), mismatches %d (+ %d extra), report-list items missing %d" % (
        drill, main_n, extra_n, len(main_bad), len(extra_bad), len(missing)))
    print("TERMINATION CHECK (data-auditor) drill %r: %s" % (drill, concl))
    return concl, {"compared": main_n, "mismatches": len(main_bad), "missing": len(missing), "extra": extra_n, "bad": list(C.bad),
                   "by_cat": {k: tuple(v) for k, v in C.by_cat.items()}, "present_n": len(present),
                   "decision": dec,
                   "extra_bad": len(extra_bad), "not_produced": len(not_produced), "not_run": len(not_run),
                   "missing_list": missing, "not_produced_list": not_produced, "not_run_list": not_run}


def check_decision_file(txt, fname):
    """approvals/TEMPLATE.md format: first line '# <seq>_<event>' == file name; rows 序号, 事件, UTC, JST = UTC + 9, 条件;
    条件 '无' iff no condition block; original text between the first and last '=====' lines, not empty."""
    import datetime as dt
    lines = txt.split("\n")
    ok = []
    ok.append(("first line equals the file name", lines[0].strip() == "# " + fname[:-3]))
    rows = {}
    for ln in lines:
        mm = re.match(r"\|\s*([^|]+?)\s*\|\s*(.*?)\s*\|\s*$", ln)
        if mm:
            rows[mm.group(1)] = mm.group(2)
    seq, ev = fname[:-3].split("_", 1)
    ok.append(("序号 row == %s" % seq, rows.get("序号") == seq))
    ok.append(("事件 row starts with %s" % ev, rows.get("事件", "").startswith(ev)))
    try:
        u = dt.datetime.strptime(rows["收到时间(UTC)"], "%Y-%m-%d %H:%M:%S UTC")
        j = dt.datetime.strptime(rows["收到时间(JST)"], "%Y-%m-%d %H:%M:%S JST")
        ok.append(("JST == UTC + 9 h", j - u == dt.timedelta(hours=9)))
    except Exception:
        ok.append(("UTC / JST rows parse", False))
    ok.append(("条件 == 无 and no approval-conditions block", rows.get("条件") == "无" and "approval-conditions" not in txt))
    idx = [i for i, ln in enumerate(lines) if ln.strip() == "====="]
    ok.append(("original text between ===== lines, not empty", len(idx) >= 2 and any(x.strip() for x in lines[idx[0] + 1:idx[-1]])))
    for lab, v in ok:
        print("    decision file: %-50s %s" % (lab, "ok" if v else "FAIL"))
    return all(v for _, v in ok)


def report(C, recs):
    print("\n  comparisons by category (items / mismatches):")
    for cat in sorted(C.by_cat):
        print("    %-30s %6d / %d" % (cat, C.by_cat[cat][0], C.by_cat[cat][1]))
    print("\n  recorded leaves not compared (grouped by path pattern; per file; informational):")
    for rel, (rec, _) in sorted(recs.items()):
        if rel in ("PROTOCOL_FROZEN",):
            continue
        cov = C.covered.get(rel, set())
        groups = {}
        for lp in leaves(rec):
            if any(lp[:i] in cov for i in range(len(lp) + 1)):
                continue
            groups[pattern(lp)] = groups.get(pattern(lp), 0) + 1
        if groups:
            print("    %s:" % rel)
            for g, n in sorted(groups.items()):
                print("      %5d  %s" % (n, g))
