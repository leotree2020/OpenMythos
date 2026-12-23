"""Part E (protocol 6.3-6.9, section 10 'segments and early stop' a-g, ST21, ST22; TARGET_SPACE.json iso, l_selection):
the data-auditor's own decision program (decide_rev2 and its helpers, copied VERBATIM below from
metrix/e1-v1b/audit/da_rev2_r1_b_stoprules.py lines 136-179 and 279-380, written by the data-auditor for revision 2;
sha256 of those line ranges printed at run time) applied to
  E1. the (q, a_q) sequences of the smoke run (results/runs/<run>.json checks; results/l_selection_record.json),
      compared item by item with the smoke repository's results/selection_freeze_record.json and
      results/l_selection_record.json (exact fractions; state_sha256 and the full-evaluation Acq from the run records);
  E2. the ten scenarios of Implementation Task Order part 2 item 1 (designs as in metrix/e1-v1b/tests/test_scenarios.py,
      read only, not imported; re-expressed here as plain curves), with the auditor's decision per scenario compared
      with the assertions of that test file (expected values transcribed below with the test function they come from).
Input of every decision: only the sequences (q, a_q). data-auditor; independent; standard library only."""
import hashlib
import json
import os
import sys
from fractions import Fraction as Fr

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from da_impl_wc1_r2_lib import (TREE, V1B, git_text, header, Tally, clone_dirs, repo_json, frac)  # noqa: E402

SWITCH, T70, T80, TAU = Fr("0.50"), Fr("0.70"), Fr("0.80"), Fr("0.05")
TS = (T70, T80)
COARSE, FINE, SMAX = 15, 3, 240
SEEDS = (101, 202, 303)


# =============================================================================================
# VERBATIM COPY of da_rev2_r1_b_stoprules.py lines 136-179 (the data-auditor's own code)
def run_schedule(curve):
    """Produce the check sequence a correct implementation would record, for a curve step -> a."""
    seq, q, fine = [], COARSE, False
    while True:
        a = curve(q)
        seq.append((q, a))
        if a >= T80 or q == SMAX:
            return seq
        if not fine and a >= SWITCH:
            fine = True
        q += FINE if fine else COARSE


def validate(seq):
    """Check a recorded sequence against protocol 6.3: coarse 15 until first a >= 0.50 (q0), then +3;
    stop after the first a >= 0.80 or after the check at 240. Returns (ok, q0, stop, msg)."""
    q_exp, fine, q0 = COARSE, False, None
    for i, item in enumerate(seq):
        q, a = item[0], item[1]            # extra fields (if any) are ignored
        if q != q_exp:
            return False, q0, None, "check %d at step %d, expected %d" % (i, q, q_exp)
        last = (a >= T80) or (q == SMAX)
        if last and i != len(seq) - 1:
            return False, q0, None, "checks continue after the stop at step %d" % q
        if not fine and a >= SWITCH:
            fine, q0 = True, q
        q_exp = q + (FINE if fine else COARSE)
    q, a = seq[-1][0], seq[-1][1]
    if not (a >= T80 or q == SMAX):
        return False, q0, q, "INCOMPLETE: last check step %d < 240 without a_q >= 0.80 (not NEVER; other stop codes)" % q
    return True, q0, q, "ok"


def seed_status(seq, t):
    """protocol 6.4 items 1-4 for one run and one t."""
    for item in seq:
        q, a = item[0], item[1]            # extra fields (if any) are ignored
        if a >= t:
            if a - t > TAU:
                return ("NOT_REACHED", "OVERSHOOT", q, a)
            return ("REACHED", None, q, a)
    return ("NOT_REACHED", "NEVER", None, None)




# =============================================================================================
# VERBATIM COPY of da_rev2_r1_b_stoprules.py lines 279-380 (the data-auditor's own code)
# ---------------------------------------------------------------------------------------------
# decide_rev2: the revision-1 program rewritten to the corrected text of tree 93958045
def decide_rev2(l_sel, main):
    """Same inputs as decide_rev1. Changes (each tied to the audited text):
    - 6.4 item 5 / 10 c (revision 2 item 1): after a method early end the method state at every t is decided by the
      general rule '3 seeds REACHED at t -> comparable'; a seed NOT_RUN counts as not REACHED at every t.
      (No special case for the early end: 0.80 is NOT_REACHED because the trigger seed is NOT_REACHED there.)
    - 6.8 item 2 / 9.6 / TARGET_SPACE segments.ST21 (item 4c): ST21 -> the A seeds and the L seeds are NOT_RUN,
      except that with L EXCLUDED the L seeds stay NOT_REACHED, reason EXCLUDED.
    - 6.4 item 5 / 6.9: L EXCLUDED -> each L seed NOT_REACHED (EXCLUDED) at every t.
    The termination-check class is computed separately (term_classes) because it also needs the Owner TEST decision."""
    out = {"runs": {}, "seed": {}, "method": {}, "not_run": {}, "stop_code": None, "segments_run": []}
    lst = {}
    for lr in ("1e-4", "3e-4"):
        out["runs"]["Lsel-" + lr] = validate(l_sel[lr])
        lst[lr] = seed_status(l_sel[lr], T80)
    R = [lr for lr in ("1e-4", "3e-4") if lst[lr][0] == "REACHED"]
    l_choice = "3e-4" if len(R) == 2 else (R[0] if R else "EXCLUDED")
    out["l_selection"] = {"status": lst, "R": R, "choice": l_choice}
    out["segments_run"].append("3")
    early = {}

    def set_not_run(m, s, why):
        out["not_run"][(m, s)] = why
        for t in TS:
            out["seed"][(m, s, t)] = ("NOT_RUN", why, None, None)

    def run_method(m):
        early[m] = None
        for s in SEEDS:
            if early[m] is not None:                                  # 10 c: remaining seeds not run
                set_not_run(m, s, "10 c: method early end, trigger %s-%d at 0.80 %s" % early[m])
                continue
            seq = main[(m, s)]
            out["runs"]["%s-%d" % (m, s)] = validate(seq)
            for t in TS:
                out["seed"][(m, s, t)] = seed_status(seq, t)
            st80 = out["seed"][(m, s, T80)]
            if st80[0] != "REACHED":
                early[m] = (m, s, st80[1])

    def mark_excluded():
        for s in SEEDS:
            for t in TS:
                out["seed"][("L", s, t)] = ("NOT_REACHED", "EXCLUDED", None, None)

    def comparable(m, t):                                             # 6.4 item 5 (and 9.6)
        return all(out["seed"][(m, s, t)][0] == "REACHED" for s in SEEDS)

    run_method("F"); out["segments_run"].append("4")
    if not comparable("F", T80):                                      # 10 d, ST21
        out["stop_code"] = "ST21"
        why = "ST21 (stop code ST21; F not comparable at 0.80; trigger %s-%d %s)" % early["F"]
        for s in SEEDS:
            set_not_run("A", s, why)
        if l_choice == "EXCLUDED":
            mark_excluded()
        else:
            for s in SEEDS:
                set_not_run("L", s, why)
    else:
        run_method("A"); out["segments_run"].append("5")
        if l_choice != "EXCLUDED":
            run_method("L"); out["segments_run"].append("6")
        else:
            mark_excluded(); out["segments_run"].append("6 skipped (L EXCLUDED)")
        if not comparable("A", T80) and not comparable("L", T80):     # 10 e, ST22
            out["stop_code"] = "ST22"
    out["segments_run"].append("7")
    for m in ("F", "A", "L"):
        for t in TS:
            if comparable(m, t):
                out["method"][(m, t)] = "COMPARABLE"
            else:
                why = ["%s-%d %s" % (m, s, out["seed"][(m, s, t)][0] if out["seed"][(m, s, t)][0] == "NOT_RUN"
                                      else out["seed"][(m, s, t)][1]) for s in SEEDS if out["seed"][(m, s, t)][0] != "REACHED"]
                out["method"][(m, t)] = "NOT_REACHED(%s)" % ", ".join(why)
    # DEV comparisons X-F at t (6.8 item 5, 9.3): both methods comparable at t
    out["dev_comparisons"] = ["%s-F@%s" % (x, t) for x in ("A", "L") for t in TS
                              if out["method"][(x, t)] == "COMPARABLE" and out["method"][("F", t)] == "COMPARABLE"]
    # TEST list (6.8 items 4, 6)
    tl = set()
    if out["stop_code"] is None:
        for m in ("F", "A", "L"):
            for t in TS:
                if out["method"][(m, t)] == "COMPARABLE":
                    for s in SEEDS:
                        tl.add((m, s, out["seed"][(m, s, t)][2]))
    out["test_list"] = sorted(tl)
    fam = {}
    for x in ("A", "L"):
        if out["stop_code"] is not None:
            fam[x] = "NOT_REACHED (stop code)"
        elif out["method"][(x, T80)] == "COMPARABLE" and out["method"][("F", T80)] == "COMPARABLE":
            fam[x] = "to TEST (conclusion word or MATCH_FAILED decided on TEST)"
        else:
            fam[x] = "NOT_REACHED"
    out["family"] = fam
    out["final"] = "NOT_REACHED (%s)" % out["stop_code"] if out["stop_code"] else "decided on TEST (9.7 item 3)"
    out["early"] = early
    return out



# =============================================================================================
# below: new code of this round (data-auditor)
header("da_impl_wc1_r2_e_iso.py")
T = Tally()
HERE = os.path.dirname(os.path.abspath(__file__))
old = open(os.path.join(HERE, "da_rev2_r1_b_stoprules.py"), encoding="utf-8").read().split("\n")
me = open(os.path.abspath(__file__), encoding="utf-8").read()
m1 = "# VERBATIM COPY of da_rev2_r1_b_stoprules.py lines 136-179 (the data-auditor's own code)\n"
m2 = "\n\n\n# =============================================================================================\n# VERBATIM COPY of da_rev2_r1_b_stoprules.py lines 279-380 (the data-auditor's own code)\n"
c1 = me[me.index(m1) + len(m1):me.index(m2)]
c2 = me[me.index(m2) + len(m2):me.index("\n\n\n# =============================================================================================\n# below: new code")]
print("== E0. the decision program is the auditor's revision-2 program, copied verbatim")
T.eq("lines 136-179 of da_rev2_r1_b_stoprules.py (sha256 %s)" % hashlib.sha256("\n".join(old[135:179]).encode()).hexdigest()[:16],
     c1, "\n".join(old[135:179]), width=90)
T.eq("lines 279-380 of da_rev2_r1_b_stoprules.py (sha256 %s)" % hashlib.sha256("\n".join(old[278:380]).encode()).hexdigest()[:16],
     c2, "\n".join(old[278:380]), width=90)
print()

LRK = {"1e-4": "0.0001", "3e-4": "0.0003"}
TL = {T70: "0.70", T80: "0.80"}


def targets_of(out, m, s, q):
    return sorted(TL[t] for t in TS if out["method"][(m, t)] == "COMPARABLE" and out["seed"][(m, s, t)][2] == q)


# =============================================================================================
print("== E1. smoke: the auditor's decisions from the recorded (q, a_q) vs the smoke records")
d = clone_dirs()
S = d["smoke"]
lsr = repo_json(S, V1B + "/results/l_selection_record.json")
sfr = repo_json(S, V1B + "/results/selection_freeze_record.json")
runs = {}
for m in ("F", "A", "L"):
    for s in SEEDS:
        runs[(m, s)] = repo_json(S, V1B + "/results/runs/%s-seed%d.json" % (m, s))
l_sel = {lr: [(c["step"], frac(c["a_q"])) for c in lsr["candidates"][LRK[lr]]["checks"]] for lr in ("1e-4", "3e-4")}
main = {k: [(c["step"], frac(c["a_q"])) for c in v["checks"]] for k, v in runs.items()}
out = decide_rev2(l_sel, main)
print("  auditor: L selection %s; stop code %s; segments %s; not_run %s" % (
    {lr: out["l_selection"]["status"][lr] for lr in l_sel}, out["stop_code"], out["segments_run"], out["not_run"]))
for (m, s, t), v in sorted(out["seed"].items(), key=lambda x: (x[0][0], x[0][1], x[0][2])):
    print("    %s-seed%d t=%s: %s %s s_t=%s a=%s" % (m, s, TL[t], v[0], v[1], v[2], v[3]))
print("  auditor: methods %s" % {"%s@%s" % (m, TL[t]): v for (m, t), v in out["method"].items()})
print("  auditor: TEST list %d %s" % (len(out["test_list"]), out["test_list"]))
print()
print(" E1a. L selection: l_selection_record.json and selection_freeze_record.json l_selection")
for lr in ("1e-4", "3e-4"):
    st, reason, q, a = out["l_selection"]["status"][lr]
    rec = lsr["candidates"][LRK[lr]]["status_0.80"]
    T.eq("  l_selection_record candidates[%s].status_0.80 (status, reason, s_t, a_s_t)" % LRK[lr],
         (st, reason, q, a), (rec["status"], rec["reason"], rec["s_t"], frac(rec["a_s_t"]) if rec["a_s_t"] is not None else None))
    rec2 = sfr["l_selection"]["statuses"][LRK[lr]]
    T.eq("  selection_freeze l_selection.statuses[%s]" % LRK[lr], (st, reason, q, a),
         (rec2["status"], rec2["reason"], rec2["s_t"], frac(rec2["a_s_t"]) if rec2["a_s_t"] is not None else None))
R = [LRK[x] for x in out["l_selection"]["R"]]
choice = out["l_selection"]["choice"]
T.eq("  l_selection_record selection.R", R, lsr["selection"]["R"])
T.eq("  l_selection_record selection.selected_learning_rate / status",
     (None if choice == "EXCLUDED" else float(LRK[choice]), "EXCLUDED" if choice == "EXCLUDED" else "SELECTED"),
     (lsr["selection"]["selected_learning_rate"], lsr["selection"]["status"]))
T.eq("  selection_freeze l_selection R / selected / excluded",
     ([float(x) for x in R], None if choice == "EXCLUDED" else float(LRK[choice]), choice == "EXCLUDED"),
     (sfr["l_selection"]["R"], sfr["l_selection"]["selected_learning_rate"], sfr["l_selection"]["excluded"]))
T.eq("  L main runs used the selected learning rate", {runs[("L", s)]["learning_rate"] for s in SEEDS},
     {float(LRK[choice])})
print(" E1b. iso per (method, seed, t)")
for m in ("F", "A", "L"):
    for t in TS:
        node = sfr["iso"][m][TL[t]]
        for s in SEEDS:
            st, reason, q, a = out["seed"][(m, s, t)]
            r = node["seeds"][str(s)]
            T.eq("  iso %s %s seed %d (status, reason, s_t, a_s_t)" % (m, TL[t], s), (st, reason, q, a),
                 (r["status"], r["reason"], r["s_t"], frac(r["a_s_t"]) if r["a_s_t"] is not None else None))
            ck = [c for c in runs[(m, s)]["checkpoints"] if c["step"] == q]
            ev = [e for e in runs[(m, s)]["evaluations"] if e["step"] == q]
            T.eq("  iso %s %s seed %d state_sha256 == run record checkpoint at s_t" % (m, TL[t], s),
                 ck[0]["state_sha256"] if len(ck) == 1 else None, r["state_sha256"])
            T.eq("  iso %s %s seed %d acq_full_evaluation == run record s_t evaluation summary.acq" % (m, TL[t], s),
                 frac(ev[0]["summary"]["acq"]) if len(ev) == 1 else None, frac(r["acq_full_evaluation"]))
            T.eq("  iso %s %s seed %d run name" % (m, TL[t], s), "%s-seed%d" % (m, s), r["run"])
        T.eq("  iso %s %s method status" % (m, TL[t]), out["method"][(m, t)], node["status"])
        T.eq("  comparable[%s][%s]" % (m, TL[t]), out["method"][(m, t)], sfr["comparable"][m][TL[t]])
print(" E1c. s_t events of the run records (one checkpoint + one full DEV evaluation per first-crossing check)")
for (m, s), rec in sorted(runs.items()):
    mine = {}
    for t in TS:
        st = out["seed"][(m, s, t)]
        if st[2] is not None:
            mine.setdefault(st[2], []).append(TL[t])
    T.eq("  %s-seed%d s_t events {step: targets}" % (m, s), mine,
         {e["step"]: e["targets"] for e in rec["evaluations"] if e["kind"] == "s_t"})
    T.eq("  %s-seed%d checkpoints at the s_t steps only" % (m, s), sorted(mine), sorted(c["step"] for c in rec["checkpoints"]))
print(" E1d. TEST list, NOT_RUN, early stop")
mine_tl = sorted((m, "%s-seed%d" % (m, s), s, q, targets_of(out, m, s, q),
                  [c for c in runs[(m, s)]["checkpoints"] if c["step"] == q][0]["state_sha256"]) for m, s, q in out["test_list"])
theirs_tl = sorted((x["method"], x["run"], x["seed"], x["s_t"], x["targets"], x["state_sha256"]) for x in sfr["test_checkpoints"])
T.eq("  test_checkpoints (method, run, seed, s_t, targets, state_sha256), %d entries" % len(mine_tl), mine_tl, theirs_tl)
T.eq("  test_checkpoints without duplicates", len(theirs_tl), len(set((x[1], x[3]) for x in theirs_tl)))
T.eq("  not_run", out["not_run"], sfr["not_run"])
T.eq("  early_stop.stop / method_early_end", (out["stop_code"], [k for k, v in out["early"].items() if v]),
     (sfr["early_stop"]["stop"], sfr["early_stop"]["method_early_end"]))
log = git_text(TREE, V1B + "/reports/impl/wc1_smoke.txt")
seg = [ln.split("segment ")[1].split(" ended")[0] for ln in log.split("\n") if "] segment " in ln and " ended" in ln]
T.eq("  segments ended in wc1_smoke.txt", seg, ["1", "2"] + [x for x in out["segments_run"]])
print()


# =============================================================================================
print("== E2. the ten scenarios (Task Order part 2 item 1; designs of tests/test_scenarios.py, read only)")
tsrc = git_text(TREE, V1B + "/tests/test_scenarios.py")


def lin(c=0):
    return lambda q: Fr(min(480, 6 * q + c), 480)


def const(v):
    return lambda q: Fr(v)


def table(points, after=None):
    def a(q):
        if q in points:
            return Fr(points[q])
        if after is None:
            raise KeyError("no designed a_q for check step %d" % q)
        return after(q)
    return a


def ramp_then(q_jump, value, c=0):
    return lambda q: Fr(value) if q >= q_jump else lin(c)(q)


def scen(design):
    full = {"F": {s: lin(0) for s in SEEDS}, "A": {s: lin(3) for s in SEEDS}, "L": {s: lin(6) for s in SEEDS},
            "L_select": {"1e-4": lin(6), "3e-4": lin(9)}}
    for m, by in design.items():
        full[m] = {**full[m], **by}
    l_sel = {lr: run_schedule(full["L_select"][lr]) for lr in ("1e-4", "3e-4")}
    main = {(m, s): run_schedule(full[m][s]) for m in ("F", "A", "L") for s in SEEDS}
    o = decide_rev2(l_sel, main)
    o["main_seq"] = main
    o["segments"] = ["1", "2"] + o["segments_run"]
    o["trained"] = [k for k in o["runs"]]
    return o


def show(o):
    print("    L selection %s -> %s; stop %s; segments %s; trained (non-L-selection) %s" % (
        {lr: o["l_selection"]["status"][lr][:2] for lr in ("1e-4", "3e-4")}, o["l_selection"]["choice"], o["stop_code"],
        o["segments"], [k for k in o["trained"] if not k.startswith("Lsel")]))
    for m in ("F", "A", "L"):
        print("    %s: %s" % (m, "; ".join("%d %s" % (s, " / ".join(
            "%s %s%s" % (TL[t], o["seed"][(m, s, t)][0], "" if o["seed"][(m, s, t)][0] == "REACHED" and o["seed"][(m, s, t)][1] is None
                          else "(%s)" % (o["seed"][(m, s, t)][1] if o["seed"][(m, s, t)][0] != "NOT_RUN" else "NOT_RUN")) +
            ("" if o["seed"][(m, s, t)][2] is None else " s=%d a=%s" % (o["seed"][(m, s, t)][2], o["seed"][(m, s, t)][3]))
            for t in TS)) for s in SEEDS)))
        print("       method: 0.70 %s, 0.80 %s" % (o["method"][(m, T70)], o["method"][(m, T80)]))
    tl = o["test_list"]
    print("    TEST list %d: %s" % (len(tl), ["%s-%d@%d%s" % (m, s, q, targets_of(o, m, s, q)) for m, s, q in tl]))
    print("    early ends %s; not_run %s" % ({k: v for k, v in o["early"].items() if v}, sorted(o["not_run"])))


def st(o, m, t, s):
    v = o["seed"][(m, s, t)]
    return v


def assert_line(fn, fragment):
    """the transcribed expectation must come from the test function named (its text contains the fragment)."""
    i = tsrc.index("def %s(" % fn)
    j = tsrc.find("\ndef ", i + 1)
    return fragment in tsrc[i:j if j > 0 else len(tsrc)]


ALL7 = ["1", "2", "3", "4", "5", "6", "7"]
SC = []


def check(n, fn, o, items):
    print("  scenario %d (%s)" % (n, fn))
    show(o)
    for lab, mine, exp, frag in items:
        T.true("    [test text] %s" % frag[:80], assert_line(fn, frag), width=96)
        T.eq("    %s" % lab, mine, exp, width=96)
    SC.append((n, fn, o["stop_code"], len(o["test_list"]), o["segments"]))
    print()


# 1
o = scen({})
check(1, "test_scenario_01_f_three_seeds_reached", o, [
    ("stop / segments", (o["stop_code"], o["segments"]), (None, ALL7), 'stop is None and segments(r) == ["1", "2", "3", "4", "5", "6", "7"]'),
    ("trained", o["trained"], ["Lsel-1e-4", "Lsel-3e-4"] + ["%s-%d" % (m, s) for m in ("F", "A", "L") for s in SEEDS],
     'r.trained == ["L_select-lr0.0001-seed404", "L_select-lr0.0003-seed404"] + ['),
    ("L selection: SELECTED 3e-4, R both", (o["l_selection"]["choice"], o["l_selection"]["R"]), ("3e-4", ["1e-4", "3e-4"]),
     'lsel["selected_learning_rate"] == 3e-4 and lsel["R"] == ["0.0001", "0.0003"]'),
    ("all (method, t) comparable", all(v == "COMPARABLE" for v in o["method"].values()), True,
     'all(status(r, m, t) == ISO.COMPARABLE for m in ("F", "A", "L") for t in ("0.70", "0.80"))'),
    ("F 101 at 0.70", st(o, "F", T70, 101), ("REACHED", None, 57, Fr(342, 480)), '"s_t": 57, "a_s_t": F_(342, 480)'),
    ("F 101 at 0.80", st(o, "F", T80, 101), ("REACHED", None, 66, Fr(396, 480)), '"s_t": 66, "a_s_t": F_(396, 480)'),
    ("TEST list 18, not_run {}, no early end", (len(o["test_list"]), o["not_run"], [k for k, v in o["early"].items() if v]),
     (18, {}, []), 'len(rec["test_checkpoints"]) == 18 and rec["early_stop"]["stop"] is None and rec["not_run"] == {}'),
    ("F 101 check steps", [q for q, _ in o["main_seq"][("F", 101)]], [15, 30, 45, 48, 51, 54, 57, 60, 63, 66],
     '== [15, 30, 45, 48, 51, 54, 57, 60, 63, 66]'),
    ("F 101 q0", validate(o["main_seq"][("F", 101)])[1], 45, '["result"].q0 == 45'),
])
# 2
o = scen({"F": {101: const("1/4")}})
check(2, "test_scenario_02_f_first_seed_never", o, [
    ("stop ST21, final NOT_REACHED", (o["stop_code"], o["final"]), ("ST21", "NOT_REACHED (ST21)"),
     'stop.stop == "ST21" and stop.status == "NOT_REACHED"'),
    ("segments", o["segments"], ["1", "2", "3", "4", "7"], 'segments(r) == ["1", "2", "3", "4", "7"]'),
    ("trained (non-L-selection)", [k for k in o["trained"] if not k.startswith("Lsel")], ["F-101"], '== ["F-seed101"]'),
    ("F 101 checks coarse to 240", [q for q, _ in o["main_seq"][("F", 101)]], list(range(15, 241, 15)), "list(range(15, 241, 15))"),
    ("F 101 at 0.80 / 0.70: NEVER", (st(o, "F", T80, 101)[1], st(o, "F", T70, 101)[1]), ("NEVER", "NEVER"),
     'seed(r, "F", "0.80", 101)["reason"] == ISO.NEVER and seed(r, "F", "0.70", 101)["reason"] == ISO.NEVER'),
    ("early end F 101 NEVER", o["early"]["F"], ("F", 101, "NEVER"), '"reason_at_0.80": ISO.NEVER, "not_run": [202, 303]'),
    ("NOT_RUN: F 202, 303 (10 c), A and L (ST21)", sorted((m, s, "ST21" in why) for (m, s), why in o["not_run"].items()),
     sorted([("F", 202, False), ("F", 303, False)] + [(m, s, True) for m in ("A", "L") for s in SEEDS]),
     'st["reason"]["stop"] == (None if m == "F" else "ST21")'),
    ("TEST list empty", o["test_list"], [], 'rec["test_checkpoints"] == [] and rec["early_stop"]["stop"] == "ST21"'),
])
# 3
o = scen({"F": {303: ramp_then(60, "0.86")}})
check(3, "test_scenario_03_f_last_seed_overshoot_with_all_reached_at_070", o, [
    ("stop ST21 / segments", (o["stop_code"], o["segments"]), ("ST21", ["1", "2", "3", "4", "7"]),
     'stop.stop == "ST21" and segments(r) == ["1", "2", "3", "4", "7"]'),
    ("F 303 at 0.70", st(o, "F", T70, 303), ("REACHED", None, 57, Fr(342, 480)), '"status": ISO.REACHED, "reason": None, "s_t": 57, "a_s_t": F_(342, 480)'),
    ("F 303 at 0.80", st(o, "F", T80, 303), ("NOT_REACHED", "OVERSHOOT", 60, Fr(86, 100)), '"reason": ISO.OVERSHOOT, "s_t": 60,'),
    ("F: 0.70 COMPARABLE, 0.80 not", (o["method"][("F", T70)], o["method"][("F", T80)].split("(")[0]), ("COMPARABLE", "NOT_REACHED"),
     'status(r, "F", "0.70") == ISO.COMPARABLE and status(r, "F", "0.80") == ISO.NOT_REACHED'),
    ("early end F 303 OVERSHOOT, no F seed NOT_RUN; A, L NOT_RUN",
     (o["early"]["F"], sorted({m for m, _ in o["not_run"]})), (("F", 303, "OVERSHOOT"), ["A", "L"]),
     '"F" not in r.not_run and sorted(r.not_run) == ["A", "L"]'),
    ("TEST list empty although F comparable at 0.70 (D2-1)", o["test_list"], [],
     'rec["test_checkpoints"] == [] and rec["comparable"]["F"] == {"0.70": "COMPARABLE", "0.80": "NOT_REACHED"}'),
    ("F 303 s_t events [(57, 0.70), (60, 0.80)]", sorted({(st(o, "F", t, 303)[2], TL[t]) for t in TS}), [(57, "0.70"), (60, "0.80")],
     '== [(57, ["0.70"]), (60, ["0.80"])]'),
])
# 4
o = scen({"A": {202: ramp_then(57, "0.90", 3)}})
check(4, "test_scenario_04_a_middle_seed_overshoot", o, [
    ("no stop / segments", (o["stop_code"], o["segments"]), (None, ALL7), 'stop is None and segments(r) == ["1", "2", "3", "4", "5", "6", "7"]'),
    ("A 202 OVERSHOOT at 0.80 and 0.70", (st(o, "A", T80, 202)[1], st(o, "A", T70, 202)[1]), ("OVERSHOOT", "OVERSHOOT"),
     'seed(r, "A", "0.80", 202)["reason"] == ISO.OVERSHOOT and seed(r, "A", "0.70", 202)["reason"] == ISO.OVERSHOOT'),
    ("A 303 NOT_RUN, not trained", (st(o, "A", T80, 303)[0], "A-303" in o["trained"]), ("NOT_RUN", False),
     'seed(r, "A", "0.80", 303)["status"] == ISO.NOT_RUN and "A-seed303" not in r.trained'),
    ("A not comparable at both t; L comparable at 0.80",
     (o["method"][("A", T70)].split("(")[0], o["method"][("A", T80)].split("(")[0], o["method"][("L", T80)]),
     ("NOT_REACHED", "NOT_REACHED", "COMPARABLE"), 'status(r, "L", "0.80") == ISO.COMPARABLE'),
    ("TEST list: F and L, 12", (sorted({m for m, _, _ in o["test_list"]}), len(o["test_list"])), (["F", "L"], 12),
     'len(rec["test_checkpoints"]) == 12 and list(rec["not_run"]) == ["A"]'),
    ("NOT_RUN A 303, trigger seed 202", (sorted(o["not_run"]), "A-202" in list(o["not_run"].values())[0]),
     ([("A", 303)], True), 'rec["not_run"]["A"]["303"]["reason"]["trigger_seed"] == 202'),
])
# 5
o = scen({"L_select": {"1e-4": const("0.3"), "3e-4": table({15: "0.2", 30: "0.55", 33: "0.91"})}})
check(5, "test_scenario_05_l_excluded", o, [
    ("no stop / segments (6 skipped)", (o["stop_code"], o["segments"]),
     (None, ["1", "2", "3", "4", "5", "6 skipped (L EXCLUDED)", "7"]), 'segments(r) == ["1", "2", "3", "4", "5", "6 skipped", "7"]'),
    ("EXCLUDED, R empty", (o["l_selection"]["choice"], o["l_selection"]["R"]), ("EXCLUDED", []),
     'lsel["selection"]["status"] == "EXCLUDED" and lsel["selection"]["R"] == []'),
    ("1e-4 NEVER, 3e-4 OVERSHOOT", (o["l_selection"]["status"]["1e-4"][1], o["l_selection"]["status"]["3e-4"][1]),
     ("NEVER", "OVERSHOOT"), 'lsel["candidates"]["0.0003"]["status_0.80"]["reason"] == ISO.OVERSHOOT'),
    ("no L main run", [k for k in o["trained"] if k.startswith("L-")], [], 'not any(n.startswith("L-") for n in r.trained)'),
    ("L seeds NOT_REACHED (EXCLUDED) at both t", {st(o, "L", t, s)[:2] for t in TS for s in SEEDS}, {("NOT_REACHED", "EXCLUDED")},
     'seed(r, "L", t, s) == ISO.excluded_status()'),
    ("TEST list methods F, A; no stop; not_run {}", (sorted({m for m, _, _ in o["test_list"]}), o["stop_code"], o["not_run"]),
     (["A", "F"], None, {}), 'rec["early_stop"]["stop"] is None and rec["not_run"] == {}'),
])
# 6
o = scen({"A": {101: const("0.6")}, "L_select": {"1e-4": const("0.3"), "3e-4": const("0.4")}})
check(6, "test_scenario_06_a_not_comparable_and_l_excluded_st22", o, [
    ("stop ST22, final NOT_REACHED", (o["stop_code"], o["final"]), ("ST22", "NOT_REACHED (ST22)"),
     'stop.stop == "ST22" and stop.status == "NOT_REACHED"'),
    ("segments (6 skipped)", o["segments"], ["1", "2", "3", "4", "5", "6 skipped (L EXCLUDED)", "7"],
     'segments(r) == ["1", "2", "3", "4", "5", "6 skipped", "7"]'),
    ("trained", [k for k in o["trained"] if not k.startswith("Lsel")], ["F-101", "F-202", "F-303", "A-101"],
     '== ["F-seed%d" % s for s in SEEDS] + ["A-seed101"]'),
    ("A 101 NEVER at both t", (st(o, "A", T80, 101)[1], st(o, "A", T70, 101)[1]), ("NEVER", "NEVER"),
     'seed(r, "A", "0.80", 101)["reason"] == ISO.NEVER'),
    ("F comparable at both t", (o["method"][("F", T70)], o["method"][("F", T80)]), ("COMPARABLE", "COMPARABLE"),
     'status(r, "F", "0.70") == status(r, "F", "0.80") == ISO.COMPARABLE'),
    ("TEST list empty", o["test_list"], [], 'rec["test_checkpoints"] == [] and rec["early_stop"]["stop"] == "ST22"'),
    ("NOT_RUN: A 202, 303; L not NOT_RUN", sorted(o["not_run"]), [("A", 202), ("A", 303)],
     'sorted(rec["not_run"]["A"]) == ["202", "303"] and "L" not in rec["not_run"]'),
])
# 7
o = scen({"F": {202: table({15: "0.1", 30: "0.3", 45: "0.55"}, after=const("0.75"))}})
check(7, "test_scenario_07_f_not_comparable_st21", o, [
    ("stop ST21 / segments", (o["stop_code"], o["segments"]), ("ST21", ["1", "2", "3", "4", "7"]),
     'stop.stop == "ST21" and segments(r) == ["1", "2", "3", "4", "7"]'),
    ("F 202 at 0.70: REACHED s=48 a=3/4 (overshoot exactly 0.05)", st(o, "F", T70, 202), ("REACHED", None, 48, Fr(3, 4)),
     '"s_t": 48, "a_s_t": F_(3, 4)'),
    ("F 202 at 0.80 NEVER; ran to 240", (st(o, "F", T80, 202)[1], o["main_seq"][("F", 202)][-1][0]), ("NEVER", 240),
     'r.runs["F-seed202"]["checks"][-1]["step"] == 240'),
    ("F 303 NOT_RUN", st(o, "F", T70, 303)[0], "NOT_RUN", 'seed(r, "F", "0.70", 303)["status"] == ISO.NOT_RUN'),
    ("F not comparable at both t", (o["method"][("F", T70)].split("(")[0], o["method"][("F", T80)].split("(")[0]),
     ("NOT_REACHED", "NOT_REACHED"), 'status(r, "F", "0.70") == status(r, "F", "0.80") == ISO.NOT_REACHED'),
    ("A, L seeds NOT_RUN with ST21", all("ST21" in o["not_run"][(m, s)] for m in ("A", "L") for s in SEEDS), True,
     'all(seed(r, m, "0.80", s)["reason"]["stop"] == "ST21" for m in ("A", "L") for s in SEEDS)'),
    ("TEST list empty", o["test_list"], [], 'freeze(r)["test_checkpoints"] == []'),
])
# 8
o = scen({"F": {101: table({15: "0.2", 30: "0.72", 33: "0.78", 36: "0.82"}),
                202: table({15: "0.2", 30: "0.76", 33: "0.79", 36: "0.81"})}})
check(8, "test_scenario_08_a_coarse_check_crosses_070", o, [
    ("no stop / segments", (o["stop_code"], o["segments"]), (None, ALL7), 'stop is None and segments(r) == ["1", "2", "3", "4", "5", "6", "7"]'),
    ("F 101 q0 = 30 (a coarse check)", validate(o["main_seq"][("F", 101)])[1], 30, 'r.runs["F-seed101"]["result"].q0 == 30'),
    ("F 101 at 0.70 REACHED at the coarse check 30", st(o, "F", T70, 101), ("REACHED", None, 30, Fr(72, 100)),
     '"s_t": 30, "a_s_t": F_(72, 100)'),
    ("F 202 at 0.70 OVERSHOOT at the coarse check 30", st(o, "F", T70, 202), ("NOT_REACHED", "OVERSHOOT", 30, Fr(76, 100)),
     '"a_s_t": F_(76, 100)'),
    ("F 202 at 0.80 REACHED s=36", st(o, "F", T80, 202), ("REACHED", None, 36, Fr(81, 100)), '"s_t": 36, "a_s_t": F_(81, 100)'),
    ("F: 0.70 not comparable, 0.80 comparable", (o["method"][("F", T70)].split("(")[0], o["method"][("F", T80)]),
     ("NOT_REACHED", "COMPARABLE"), 'status(r, "F", "0.70") == ISO.NOT_REACHED and status(r, "F", "0.80") == ISO.COMPARABLE'),
    ("F 303 trained, no early end", ("F-303" in o["trained"], [k for k, v in o["early"].items() if v]), (True, []),
     '"F-seed303" in r.trained and r.early_end == []'),
    ("F TEST entries: three, targets [0.80]", [targets_of(o, m, s, q) for m, s, q in o["test_list"] if m == "F"], [["0.80"]] * 3,
     '== [["0.80"]] * 3'),
])
# 9
o = scen({"F": {101: table({15: "0.2", 30: "0.4", 45: "0.6", 48: "0.66", 51: "0.81"})},
          "A": {303: table({15: "0.2", 30: "0.4", 45: "0.6", 48: "0.66", 51: "0.86"})}})
check(9, "test_scenario_09_one_check_crosses_070_and_080", o, [
    ("no stop / segments", (o["stop_code"], o["segments"]), (None, ALL7), 'stop is None and segments(r) == ["1", "2", "3", "4", "5", "6", "7"]'),
    ("F 101 at 0.70: OVERSHOOT s=51", st(o, "F", T70, 101), ("NOT_REACHED", "OVERSHOOT", 51, Fr(81, 100)),
     '"reason": ISO.OVERSHOOT, "s_t": 51,'),
    ("F 101 at 0.80: REACHED s=51", st(o, "F", T80, 101), ("REACHED", None, 51, Fr(81, 100)), '"s_t": 51, "a_s_t": F_(81, 100)}'),
    ("F 101: one s_t event at 51 for both t", sorted({st(o, "F", t, 101)[2] for t in TS}), [51], '== [(51, ["0.70", "0.80"])]'),
    ("A 303 OVERSHOOT at both t; early end A 303, nothing NOT_RUN",
     (st(o, "A", T80, 303)[1], st(o, "A", T70, 303)[1], o["early"]["A"], o["not_run"]),
     ("OVERSHOOT", "OVERSHOOT", ("A", 303, "OVERSHOOT"), {}), '"reason_at_0.80": ISO.OVERSHOOT, "not_run": []'),
    ("F 0.70 not / 0.80 comparable; A 0.80 not; L 0.80 comparable",
     (o["method"][("F", T70)].split("(")[0], o["method"][("F", T80)], o["method"][("A", T80)].split("(")[0], o["method"][("L", T80)]),
     ("NOT_REACHED", "COMPARABLE", "NOT_REACHED", "COMPARABLE"), 'status(r, "A", "0.80") == ISO.NOT_REACHED and status(r, "L", "0.80") == ISO.COMPARABLE'),
    ("F TEST entries {(101, 51), (202, 66), (303, 66)}", sorted((s, q) for m, s, q in o["test_list"] if m == "F"),
     [(101, 51), (202, 66), (303, 66)], '{("F-seed101", 51), ("F-seed202", 66),'),
])
# 10
o = scen({"F": {101: lambda q: Fr(q, 300)}})
check(10, "test_scenario_10_reached_only_at_the_last_check_at_s_max", o, [
    ("no stop", o["stop_code"], None, "assert stop is None"),
    ("F 101 checks: coarse 15..150, fine 153..240", [q for q, _ in o["main_seq"][("F", 101)]],
     list(range(15, 151, 15)) + list(range(153, 241, 3)), "list(range(15, 151, 15)) + list(range(153, 241, 3))"),
    ("40 checks <= 76", (len(o["main_seq"][("F", 101)]), len(o["main_seq"][("F", 101)]) <= 1 + (240 - 15) // 3), (40, True),
     "len(checks) == 40 <= ISO.check_steps_upper_bound(r.contract.iso) == 76"),
    ("F 101 at 0.70 REACHED s=210 a=7/10", st(o, "F", T70, 101), ("REACHED", None, 210, Fr(7, 10)), '"s_t": 210, "a_s_t": F_(7, 10)'),
    ("F 101 at 0.80 REACHED s=240 a=8/10", st(o, "F", T80, 101), ("REACHED", None, 240, Fr(8, 10)), '"s_t": 240, "a_s_t": F_(8, 10)'),
    ("stop step 240", validate(o["main_seq"][("F", 101)])[2], 240, '["result"].stop_step == 240'),
    ("F comparable at 0.80; (F-101, 240) in the TEST list", (o["method"][("F", T80)], ("F", 101, 240) in o["test_list"]),
     ("COMPARABLE", True), '("F-seed101", 240) in {'),
])
print("  summary (scenario, test, auditor's stop code, TEST list size, segments):")
for x in SC:
    print("    %2d %-62s %-5s %2d %s" % (x[0], x[1], x[2], x[3], x[4]))
nfun = len([ln for ln in tsrc.split("\n") if ln.startswith("def test_scenario_")])
T.eq("test functions test_scenario_* in the test file", nfun, 10, width=96)
T.summary("PART E")
