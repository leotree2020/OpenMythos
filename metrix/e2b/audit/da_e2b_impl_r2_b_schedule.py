"""data-auditor, METRIX-E2B implementation work commit 1, round 2, items D3 and D4.

D3  replay of the check rule (protocol 6.1-6.3; ruling message part A: T = 2/5 for stage 1 and 1/5 for stages 2, 3;
    S_max stage 1 160, F-seq 120, A-seq 120, F-rep1 150, F-rep4 200, F-cons 60) over every run record of the three
    repositories (smoke, drill normal, drill st23_coarse_jump), each in a fresh clone of its bundle. Two replays per run:
      (R1) from the recorded a_0 and the recorded check values (the record's own numbers), and
      (R2) from scratch, from the designed values of E2B-I1 (the smoke / drill trajectories; not the record), so a
           record that left out or added a check cannot pass by construction;
    plus direct structural assertions on the recorded check list, the GPU-trial schedules (forced per-step checks at
    7-11, protocol 12 segment T) and Z (30 steps, coarse checks at 6, 12, 18 only).
D4  Score groups (protocol 6.1, ruling P1): the Scores of every check are exactly the facts of the batches it scored
    (each batch its own group); counts per check kind; the end check has both batches' values and Scores; the a_0 of
    stages 2 and 3 is the target batch's value of the starting run's end check.

Round 2: copied from my round-1 script da_e2b_impl_r1_b_schedule.py; changed: the inputs are the regenerated bundles
(lib input set r2; set r1 = the round-1 bundles, run by da_e2b_impl_r2_e_preflight.py for the sensitivity check) and
the preflight checks are checked key by key, Score by Score and value by value (item D7).

Own code only (da_e2b_impl_r2_lib.py); standard library + git; no model weights; no TEST data.

  python3 -B -I metrix/e2b/audit/da_e2b_impl_r2_b_schedule.py
"""
import sys
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import da_e2b_impl_r2_lib as L  # noqa: E402

RULING_T = {1: Fraction(2, 5), 2: Fraction(1, 5), 3: Fraction(1, 5)}
RULING_SMAX = {"F-stage1": 160, "A-stage1": 160, "F-seq.stage2": 120, "F-rep4.stage2": 200, "F-rep1.stage2": 150,
               "A-seq.stage2": 120, "F-cons.stage3": 60}
KEY_STAGE = {"F-stage1": "F-stage1", "A-stage1": "A-stage1", "F-seq": "F-seq.stage2", "F-rep4": "F-rep4.stage2",
             "F-rep1": "F-rep1.stage2", "F-cons": "F-cons.stage3", "A-seq": "A-seq.stage2"}
START_OF = {"F-seq": "F-stage1", "F-rep4": "F-stage1", "F-rep1": "F-stage1", "F-cons": "F-seq", "A-seq": "A-stage1",
            "Z": "F-stage1"}
FORMAL = {"coarse": 240, "fine": 120, "other": 120}


def batches_of(n_dev, split_manifest):
    """The facts evaluated (smoke reduction) per batch, from N's DEV per-question rows, in facts.jsonl order."""
    seen = {r["fact_id"] for r in n_dev["units"]["qa"]}
    q_per_fact = {}
    for r in n_dev["units"]["qa"]:
        q_per_fact[r["fact_id"]] = q_per_fact.get(r["fact_id"], 0) + 1
    return ({"batch1": [f for f in split_manifest["batches"]["batch1"] if f in seen],
             "batch2": [f for f in split_manifest["batches"]["batch2"] if f in seen]}, q_per_fact)


def score_groups(C, where, c, want, B, qpf, measured_key=True):
    """D4: the check's Scores are exactly the facts of the batches it scored; each Score is k / (questions of f)."""
    exp_ids = [f for b in want for f in B[b]]
    C.eq("%s Score facts == facts of %s" % (where, "+".join(want)), sorted(c["scores"]), sorted(exp_ids))
    C.eq("%s Score count" % where, len(c["scores"]), sum(len(B[b]) for b in want))
    C.ok("%s every Score is k / (questions of the fact)" % where,
         all((L.fr(v) * qpf[f]).denominator == 1 and 0 <= L.fr(v) <= 1 for f, v in c["scores"].items() if f in qpf))
    for b in want:
        # designed checks (E2B-I1) keep the measured value in acq<n>_measured; Z is not designed (its acq<n> is measured)
        k = "acq%s_measured" % b[-1] if measured_key else "acq%s" % b[-1]
        C.exact("%s %s = mean of the %s Scores" % (where, k, b), L.mean_over(c["scores"], B[b]), c.get(k))
    for b in ("batch1", "batch2"):
        if b not in want:
            C.ok("%s holds no %s value" % (where, b), "acq%s" % b[-1] not in c and "acq%s_measured" % b[-1] not in c)


def structural(C, rn, r, T, smax, tb):
    """D3 direct assertions on the recorded check list (independent of any replay)."""
    ch = r["checks"]
    key = "acq%s" % tb[-1]
    a0 = L.fr(r["start"]["a0"])
    co = [c for c in ch if c["check_kind"] == "coarse"]
    fi = [c for c in ch if c["check_kind"] == "fine"]
    ot = [c for c in ch if c["check_kind"] == "other"]
    C.ok("%s: coarse checks only at multiples of 6 (%s)" % (rn, [c["step"] for c in co]),
         all(c["step"] % 6 == 0 for c in co))
    C.ok("%s: every coarse check scores both batches" % rn, all(c["batches"] == ["batch1", "batch2"] for c in co))
    C.ok("%s: per-step checks score only the target batch %s" % (rn, tb), all(c["batches"] == [tb] for c in fi))
    if fi:
        last_coarse = max([c["step"] for c in co], default=0)
        first_fine = fi[0]["step"]
        C.ok("%s: no coarse check after the switch (last coarse %d, first per-step %d)" % (rn, last_coarse, first_fine),
             last_coarse < first_fine)
        C.eq("%s: one per-step check per step from %d to %d" % (rn, first_fine, fi[-1]["step"]),
             [c["step"] for c in fi], list(range(first_fine, fi[-1]["step"] + 1)))
        if a0 >= T:
            C.eq("%s: a0 %s >= T %s -> per-step from step 1, no coarse check" % (rn, a0, T), (first_fine, len(co)),
                 (1, 0))
        else:
            sw = co[-1]
            C.ok("%s: switch coarse check at %d has T <= a = %s < 4/5" % (rn, sw["step"], sw[key]),
                 T <= L.fr(sw[key]) < L.STOP)
            C.ok("%s: every earlier coarse check < T" % rn, all(L.fr(c[key]) < T for c in co[:-1]))
            C.eq("%s: per-step checks start the step after the switch" % rn, first_fine, sw["step"] + 1)
            C.eq("%s: coarse checks are 6, 12, ... up to the switch" % rn, [c["step"] for c in co],
                 list(range(6, sw["step"] + 1, 6)))
        reached = [c for c in fi if L.fr(c[key]) >= L.STOP]
        if reached:
            s = reached[0]["step"]
            C.eq("%s: the first per-step a >= 4/5 is the last per-step check (s* = %d)" % (rn, s), fi[-1]["step"], s)
            C.eq("%s: s* is followed by exactly one other-batch scoring at s*" % rn,
                 [(c["step"], c["batches"]) for c in ot], [(s, [L.OTHER[tb]])])
            C.eq("%s: the other-batch scoring is the last event" % rn, ch[-1]["check_kind"], "other")
            C.eq("%s: stop.s_star / stop_step" % rn, (r["stop"]["s_star"], r["stop"]["stop_step"]), (s, s))
        else:
            C.eq("%s: no per-step a >= 4/5 -> NEVER at S_max %d" % (rn, smax),
                 (r["stop"]["reason"], fi[-1]["step"], ot), ("NEVER", smax, []))
    else:
        if co and L.fr(co[-1][key]) >= L.STOP:
            C.ok("%s: the last coarse check a = %s >= 4/5 -> COARSE_JUMP at %d" % (rn, co[-1][key], co[-1]["step"]),
                 r["stop"]["reason"] == "COARSE_JUMP" and r["stop"]["stop_step"] == co[-1]["step"] and not ot)
            C.ok("%s: every earlier coarse check < T" % rn, all(L.fr(c[key]) < T for c in co[:-1]))
        elif a0 >= L.STOP:
            C.eq("%s: a0 >= 4/5 -> 0 steps" % rn, (ch, r["stop"]["stop_step"]), ([], 0))
        else:
            C.eq("%s: never in the per-step zone -> NEVER at S_max" % rn, (r["stop"]["reason"],
                                                                         r["stop"]["stop_step"]), ("NEVER", smax))
    C.ok("%s: stop step %s <= S_max %d" % (rn, r["stop"]["stop_step"], smax), r["stop"]["stop_step"] <= smax)


def run_repo(name, AS, SPLIT, tally):
    L.banner("REPOSITORY %s" % name)
    root = L.fresh_clone(name)
    f = L.clone_facts(root)
    print("  clone %s: HEAD %s ; commits %d ; status %r" % (root, f["head"], f["commits"], f["status"]))
    C = L.Cmp(name)
    load = lambda rel: L.load(root / rel)  # noqa: E731
    n_dev = load("metrix/e2b/results/n_dev_record.json")
    B, qpf = batches_of(n_dev, SPLIT)
    print("  per-batch Score count in this repository (smoke reduction eval_units = 2, from N's DEV units): batch1 %d "
          "%s ; batch2 %d %s ; questions per fact %s" % (len(B["batch1"]), B["batch1"], len(B["batch2"]), B["batch2"],
                                                         sorted(set(qpf.values()))))
    print("  expected Score counts per check here: coarse %d (= %d + %d), per-step %d (target batch), other-batch %d ; "
          "formal sizes (protocol 6.1): coarse 240, per-step 120, other 120" % (
              len(B["batch1"]) + len(B["batch2"]), len(B["batch1"]), len(B["batch2"]), len(B["batch1"]),
              len(B["batch2"])))
    T = L.thresholds(AS)
    C.group("frozen T and S_max")
    for k in (1, 2, 3):
        C.exact("T stage %d (ARM_SPACE acquisition_check.fine_threshold) == ruling" % k, RULING_T[k], T[k])
    for st, v in RULING_SMAX.items():
        C.eq("S_max %s (ARM_SPACE stages) == ruling" % st, v, AS["stages"][st]["S_max"])
    C.eq("Z fixed checks (ARM_SPACE references.Z.checks) and '30 steps' in references.Z.what",
         (AS["references"]["Z"]["checks"], "learning rate 0 for 30 steps" in AS["references"]["Z"]["what"]),
         ([6, 12, 18], True))
    files = sorted(p.name for p in (root / "metrix/e2b/results/runs").glob("*.json"))
    recs = {fn[:-5]: load("metrix/e2b/results/runs/" + fn) for fn in files}
    print("  run records: %d (%s)" % (len(recs), ", ".join(sorted(recs))))
    kinds = {}
    for rn in sorted(recs, key=lambda x: (x.rsplit("-", 1)[0], x)):
        r = recs[rn]
        arm, seed = rn.rsplit("-", 1)
        seed = int(seed)
        C.group("run %s" % rn)
        if arm == "Z":
            C.eq("%s: steps_run 30" % rn, r["stop"]["steps_run"], 30)
            C.eq("%s: checks = coarse at 6, 12, 18 only, both batches" % rn,
                 [(c["step"], c["check_kind"], c["batches"]) for c in r["checks"]],
                 [(q, "coarse", ["batch1", "batch2"]) for q in (6, 12, 18)])
            C.eq("%s: log steps 1..30 at lr 0" % rn, [(lg["step"], lg["lr"]) for lg in r["log"]],
                 [(q, 0.0) for q in range(1, 31)])
            for c in r["checks"]:
                score_groups(C, "%s step %d coarse" % (rn, c["step"]), c, ["batch1", "batch2"], B, qpf, False)
                kinds.setdefault("Z coarse", []).append(len(c["scores"]))
            s = recs["F-stage1-%d" % seed]
            ss = s["stop"]["s_star"]
            ref = {}
            for c in s["checks"]:
                if c["step"] == ss and c["check_kind"] in ("fine", "other"):
                    ref.update(c["scores"])
            C.ok("%s: Z Scores compared group-wise with F-stage1-%d end check (step %s), all equal" % (rn, seed, ss),
                 all(c["scores"] == ref for c in r["checks"]))
            print("  %-13s Z: 30 steps, coarse at %s, Score counts %s" % (rn, [c["step"] for c in r["checks"]],
                                                                       [len(c["scores"]) for c in r["checks"]]))
            continue
        stage = KEY_STAGE[arm]
        num = L.STAGE_NUMBER[stage]
        tname, tb = L.TARGET[num]
        key = "acq%s" % tb[-1]
        smax = AS["stages"][stage]["S_max"]
        C.eq("%s: record s_max == frozen %d" % (rn, smax), (r["s_max"], r["stop"]["s_max"]), (smax, smax))
        C.exact("%s: record threshold == T" % rn, T[num], r["stop"]["threshold"])
        a0 = L.fr(r["start"]["a0"])
        # D4: a0 of stages 2 and 3
        if num > 1:
            srn = "%s-%d" % (START_OF[arm], seed)
            s = recs[srn]
            ss = s["stop"]["s_star"]
            ec = {}
            for c in s["checks"]:
                if c["step"] == ss and c["check_kind"] in ("fine", "other"):
                    ec[c["batches"][0]] = c
            C.ok("%s: start run %s end check has both batches (per-step %s + other %s)" % (
                rn, srn, ec.get(L.TARGET[L.STAGE_NUMBER[KEY_STAGE[START_OF[arm]]]][1], {}).get("batches"),
                ec.get(L.OTHER[L.TARGET[L.STAGE_NUMBER[KEY_STAGE[START_OF[arm]]]][1]], {}).get("batches")),
                set(ec) == {"batch1", "batch2"})
            C.exact("%s: a0 = %s of %s end check (step %s, batch %s)" % (rn, tname, srn, ss, tb), L.fr(ec[tb][key]), a0)
            C.exact("%s: a0 = %s of %s stop.end_check" % (rn, tname, srn), L.fr(s["stop"]["end_check"][key]), a0)
        else:
            C.exact("%s: stage-1 a0 = designed value at q = 0" % rn, L.designed(name, stage, seed, 0)[0], a0)
        # R1: from the record's own values
        byq = {(c["step"], c["check_kind"]): c for c in r["checks"]}
        rp1 = L.replay(a0, lambda q, k: L.fr(byq[(q, k)][key]), smax, T[num])
        # R2: from scratch, from the designed values (independent of the record)
        rp2 = L.replay(a0, lambda q, k: L.designed(name, stage, seed, q)[0 if tb == "batch1" else 1], smax, T[num])
        ev = [(c["step"], c["check_kind"]) for c in r["checks"]]
        C.eq("%s: events == R1 replay" % rn, ev, rp1["events"])
        C.eq("%s: events == R2 replay (designed values)" % rn, ev, rp2["events"])
        so = r["stop"]
        for k in ("stop_step", "status", "reason", "switch_step", "s_star", "outcome"):
            C.eq("%s: stop.%s == R1" % (rn, k), so[k], rp1[k])
            C.eq("%s: stop.%s == R2" % (rn, k), so[k], rp2[k])
        C.eq("%s: steps_run == stop step" % rn, so["steps_run"], rp1["stop_step"])
        C.eq("%s: log has stop-step steps" % rn, len(r["log"]), rp1["stop_step"])
        structural(C, rn, r, T[num], smax, tb)
        # D4: groups
        for c in r["checks"]:
            want = {"coarse": ["batch1", "batch2"], "fine": [tb], "other": [L.OTHER[tb]]}[c["check_kind"]]
            C.eq("%s step %d %s batches" % (rn, c["step"], c["check_kind"]), c["batches"], want)
            score_groups(C, "%s step %d %s" % (rn, c["step"], c["check_kind"]), c, want, B, qpf)
            kinds.setdefault(c["check_kind"], []).append(len(c["scores"]))
        # D4: the end check
        ecr = so["end_check"]
        if rp1["outcome"] == "REACHED":
            f_, o_ = byq[(rp1["s_star"], "fine")], byq[(rp1["s_star"], "other")]
            both = dict(f_["scores"])
            both.update(o_["scores"])
            C.ok("%s: end check (per-step + other at s* %d) holds both batches' values and Scores (%d)" % (
                rn, rp1["s_star"], len(both)), sorted(both) == sorted(B["batch1"] + B["batch2"]) and
                key in f_ and "acq%s" % L.OTHER[tb][-1] in o_)
            C.eq("%s: stop.end_check composition" % rn, (ecr["check_kind"], ecr["composed_of"], ecr["step"]),
                 ("end-point", ["fine", "other"], rp1["s_star"]))
            C.exact("%s: end_check acq%s = per-step value" % (rn, tb[-1]), L.fr(f_[key]), ecr[key])
            C.exact("%s: end_check acq%s = other-batch value" % (rn, L.OTHER[tb][-1]),
                    L.fr(o_["acq%s" % L.OTHER[tb][-1]]), ecr["acq%s" % L.OTHER[tb][-1]])
        elif rp1["outcome"] == "COARSE_JUMP":
            c_ = byq[(rp1["stop_step"], "coarse")]
            C.ok("%s: end check = the COARSE_JUMP coarse check at %d, both batches' values and Scores" % (
                rn, rp1["stop_step"]), sorted(c_["scores"]) == sorted(B["batch1"] + B["batch2"]) and "acq1" in c_
                and "acq2" in c_)
            C.eq("%s: stop.end_check composition" % rn, (ecr["check_kind"], ecr["composed_of"], ecr["step"]),
                 ("coarse", ["coarse"], rp1["stop_step"]))
            C.exact("%s: end_check acq1" % rn, L.fr(c_["acq1"]), ecr["acq1"])
            C.exact("%s: end_check acq2" % rn, L.fr(c_["acq2"]), ecr["acq2"])
        print("  %-13s a0 %-8s T %-4s S_max %3d | coarse %s | per-step %s | other %s | switch %s | %s %s stop %s s* %s"
              " | R1 %s R2 %s" % (
                  rn, a0, T[num], smax, [c["step"] for c in r["checks"] if c["check_kind"] == "coarse"],
                  _rng([c["step"] for c in r["checks"] if c["check_kind"] == "fine"]),
                  [c["step"] for c in r["checks"] if c["check_kind"] == "other"], so["switch_step"], so["status"],
                  so["reason"] or "", so["stop_step"], so["s_star"], "=" if ev == rp1["events"] else "!=",
                  "=" if ev == rp2["events"] else "!="))
    # GPU trial (forced schedule) and preflight checks: D3 schedule of segment T, D4 groups
    C.group("GPU trial schedule (segment T) and preflight checks")
    t = load("metrix/e2b/gpu_trial/trial_record.json")
    for rn, r in t["runs"].items():
        if rn == "trial-F-stage1-E1":
            C.eq("%s: no checks" % rn, r["checks"], [])
            continue
        stage = r["stage"]
        exp = [(6, "coarse"), (12, "coarse")] if stage == "Z" else \
            [(6, "coarse")] + [(q, "fine") for q in range(7, 12)] + [(12, "coarse")]
        C.eq("%s: trial checks (coarse 6, 12; forced per-step 7-11; Z coarse only)" % rn,
             [(c["step"], c["check_kind"]) for c in r["checks"]], exp)
        tb = None if stage == "Z" else L.TARGET[L.STAGE_NUMBER[stage]][1]
        for c in r["checks"]:
            want = ["batch1", "batch2"] if c["check_kind"] == "coarse" else [tb]
            C.eq("%s step %d batches" % (rn, c["step"]), c["batches"], want)
            C.eq("%s step %d Score facts" % (rn, c["step"]), sorted(c["scores"]), sorted(f for b in want for f in B[b]))
            kinds.setdefault("trial " + c["check_kind"], []).append(len(c["scores"]))
    C.group("preflight checks (protocol 12 segment 1 step 2)")
    pf = load("metrix/e2b/results/preflight_record.json")["preflight"]
    C.eq("preflight runs", ["A", "F"], sorted(pf["runs"]))
    for m, r in sorted(pf["runs"].items()):
        C.eq("preflight %s: one coarse and one per-step check after step 20" % m,
             [(20, "coarse"), (20, "fine")], [(c["step"], c["check_kind"]) for c in r["checks"]])
        for c in r["checks"]:
            want = ["batch1", "batch2"] if c["check_kind"] == "coarse" else ["batch1"]
            where = "preflight %s step %d %s" % (m, c["step"], c["check_kind"])
            C.eq("%s batches" % where, want, c["batches"])
            print("  %s: keys %s" % (where, sorted(c)))
            C.eq("%s keys: values only of the batches scored" % where,
                 ["acq%s" % b[-1] for b in want], sorted(k for k in c if k.startswith("acq")))
            # protocol 12: every segment's records include every check's batches, values and Scores; protocol 14:
            # the per-unit values include the per-fact Scores of every check
            if C.ok("%s: per-fact Scores recorded (protocol 12 / 14)" % where, "scores" in c,
                    "no 'scores' in the check; its values %s are not recomputable" % {
                        k: c.get(k) for k in ("acq1", "acq2")}):
                score_groups(C, where, c, want, B, qpf, measured_key=False)
            kinds.setdefault("preflight " + c["check_kind"], []).append(len(c.get("scores", {})))
    print("  trial runs: %s" % ", ".join("%s %s" % (rn, [(c["step"], c["check_kind"][0]) for c in r["checks"]])
                                         for rn, r in t["runs"].items() if rn in ("trial-F-stage1", "trial-Z")))
    print("  Score counts per check kind (value: number of checks): %s" % {
        k: {n: v.count(n) for n in sorted(set(v))} for k, v in sorted(kinds.items())})
    c, m, s = C.summary()
    tally[name] = (c, m, s)
    REPOS[name] = C
    return m == 0 and s == 0


def _rng(v):
    return "%d..%d (%d)" % (v[0], v[-1], len(v)) if v else "[]"


REPOS = {}


def run_all():
    """D3 / D4 on the three repositories of the current input set (L.SET); returns (res, tally, Cmp per repo)."""
    AS = L.frozen_json("ARM_SPACE.json")
    SPLIT = L.frozen_json("SPLIT_MANIFEST.json")
    print("frozen (freeze commit %s): T %s ; S_max %s ; Z %s" % (
        L.FREEZE, {k: str(v) for k, v in L.thresholds(AS).items()},
        {k: v["S_max"] for k, v in AS["stages"].items()}, AS["references"]["Z"]))
    print("input set %s: bundles %s" % (L.SET, {k: str(v.relative_to(L.REPO)) for k, v in L.BUNDLES.items()}))
    tally = {}
    REPOS.clear()
    res = {name: run_repo(name, AS, SPLIT, tally) for name in ("smoke", "normal", "st23_coarse_jump")}
    return res, tally


def main():
    ok = L.header("da_e2b_impl_r2_b_schedule.py (items D3, D4)")
    res, tally = run_all()
    L.banner("D3 / D4 RESULT")
    for name, good in res.items():
        c, m, s = tally[name]
        print("  %-18s compared %d, mismatches %d, missing %d: %s" % (name, c, m, s, "一致" if good else "不一致"))
    print("  repository HEAD / staged tree as expected: %s" % ok)
    print("RESULT D3+D4: %s" % ("PASS" if all(res.values()) and ok else "BLOCK"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
