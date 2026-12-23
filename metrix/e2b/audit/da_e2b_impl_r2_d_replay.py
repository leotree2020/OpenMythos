"""data-auditor, METRIX-E2B implementation work commit 1, round 2, item D6: my own replay of the E2B check rule
(protocol 6.2-6.3; T stage 1 2/5, stages 2 and 3 1/5; S_max from ARM_SPACE.json at the freeze commit) on

  - the SB2 records  metrix/sandbox/sb2/results/sb2_result.json (SANDBOX, not evidence; used only as a trajectory), and
  - the METRIX-E2 formal record  metrix/e2/results/runs/F-stage1-202.json,

compared item by item with the Executor's test output metrix/e2b/reports/impl/wc1_pytest.txt (test_5_sb2_replay and
test_6_e2_formal_f_stage1_202_replay).

The records hold the target value only at some steps (SB2: a coarse check every 6 steps, per-step checks from SB2's own
switch; E2: every 12 steps, every 3 after a >= 0.50). Assumption (stated by the caller, applied the same way to T): an
unrecorded value whose nearest recorded neighbours (a_0 counts as recorded at step 0) are both below 0.80 is below
0.80, and if both are below T it is below T; otherwise it is unknown and both branches are followed. A coarse value at
step q and a per-step value at step q are the same number (same parameters, same batch group; protocol 6.1 P1).
The replay enumerates every schedule the record allows: (switch step, outcome, s* or stop step, stop value if
recorded).

Round 2: copied from my round-1 script da_e2b_impl_r1_d_replay.py; unchanged except the lib (round 2) and this line;
the input is the regenerated metrix/e2b/reports/impl/wc1_pytest.txt (pytest on tree 49680a37).

Own code only (da_e2b_impl_r2_lib.py); standard library + git; no model weights; no TEST data.

  python3 -B -I metrix/e2b/audit/da_e2b_impl_r2_d_replay.py
"""
import json
import re
import sys
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import da_e2b_impl_r2_lib as L  # noqa: E402

SB2 = L.REPO / "metrix/sandbox/sb2/results/sb2_result.json"
E2REC = L.REPO / "metrix/e2/results/runs/F-stage1-202.json"
PYTEST = L.REPO / "metrix/e2b/reports/impl/wc1_pytest.txt"
LT, MID, HI = "<T", "T..0.80", ">=0.80"


class Traj:
    """The recorded target values of a run: step -> Fraction (a_0 at step 0)."""

    def __init__(self, a0, values, T):
        self.v = dict(values)
        self.v[0] = a0
        self.T = T
        self.steps = sorted(self.v)

    def classes(self, q):
        """The possible classes of the target value at step q (a known value has exactly one)."""
        if q in self.v:
            x = self.v[q]
            return [(LT if x < self.T else MID if x < L.STOP else HI, x)]
        prev = max(s for s in self.steps if s < q)
        nxt = [s for s in self.steps if s > q]
        if not nxt:
            return [(LT, None), (MID, None), (HI, None)]
        hi = max(self.v[prev], self.v[nxt[0]])
        if hi < self.T:
            return [(LT, None)]
        if hi < L.STOP:
            return [(LT, None), (MID, None)]
        return [(LT, None), (MID, None), (HI, None)]


def schedules(tr, s_max, T):
    """Every schedule of protocol 6.2-6.3 the trajectory allows: dicts with switch, outcome, stop step, stop value,
    unrecorded per-step steps."""
    out = []

    def go(q, per_step, switch, unrec):
        if per_step:
            while q < s_max:
                q += 1
                cl = tr.classes(q)
                if len(cl) == 1:
                    c, x = cl[0]
                    if c == HI:
                        out.append({"switch": switch, "outcome": "REACHED", "s_star": q, "stop_value": x,
                                    "unrecorded": unrec})
                        return
                    continue
                if any(c == HI for c, _ in cl):
                    out.append({"switch": switch, "outcome": "REACHED", "s_star": q, "stop_value": None,
                                "unrecorded": unrec})
                unrec += 1
            out.append({"switch": switch, "outcome": "NEVER", "s_star": None, "stop_value": None, "unrecorded": unrec})
            return
        while q < s_max:
            q += 1
            if q % 6:
                continue
            for c, x in tr.classes(q):
                if c == HI:
                    out.append({"switch": None, "outcome": "COARSE_JUMP", "s_star": None, "stop_step": q,
                                "stop_value": x, "unrecorded": 0})
                elif c == MID:
                    go(q, True, q, 0)
            if not any(c == LT for c, _ in tr.classes(q)):
                return  # no branch stays in the coarse zone
            # the branch 'below T' goes on with the next coarse check
        out.append({"switch": None, "outcome": "NEVER", "s_star": None, "stop_value": None, "unrecorded": 0})

    a0 = tr.v[0]
    if a0 >= L.STOP:
        return [{"switch": None, "outcome": "REACHED", "s_star": 0, "stop_value": a0, "unrecorded": 0}]
    if a0 >= T:
        go(0, True, 0, 0)
    else:
        go(0, False, None, 0)
    return out


def parse_test5(text):
    """The per-run lines of test_5 in wc1_pytest.txt."""
    res = {}
    for line in text.splitlines():
        m = re.match(r"^\s+([AF]-[a-z0-9]+-\d{3})\s+switch (at coarse check (\d+) \(step (\d+)\)|at the start)", line)
        if not m:
            continue
        run = m.group(1)
        d = {"line": line.strip(), "switch": int(m.group(4)) if m.group(4) else 0}
        ms = re.search(r"s\* (\d+), stop value (\d+/\d+|\d+)", line)
        if ms:
            d["s_star"] = int(ms.group(1))
            d["stop_value"] = Fraction(ms.group(2))
        mr = re.search(r"s\* under E2B in (\d+)\.\.(\d+)", line)
        if mr:
            d["s_star_range"] = (int(mr.group(1)), int(mr.group(2)))
        mu = re.search(r"without a record \(between recorded values below 0\.80\): (\d+)", line)
        if mu:
            d["unrecorded"] = int(mu.group(1))
        meq = re.search(r"equal to SB2's \(step (\d+), (\d+/\d+|\d+)\)", line)
        if meq:
            d["sb2"] = (int(meq.group(1)), Fraction(meq.group(2)))
        res[run] = d
    m7 = re.search(r"s\* and stop value equal SB2's: (\d+) / (\d+)", text)
    return res, (int(m7.group(1)), int(m7.group(2))) if m7 else None


def main():
    ok_head = L.header("da_e2b_impl_r2_d_replay.py (item D6)")
    C = L.Cmp("D6")
    AS = L.frozen_json("ARM_SPACE.json")
    T = L.thresholds(AS)
    smax = {k: v["S_max"] for k, v in AS["stages"].items()}
    print("frozen T %s ; S_max %s" % ({k: str(v) for k, v in T.items()}, smax))
    for p in (SB2, E2REC, PYTEST):
        print("  input %s sha256 %s" % (p.relative_to(L.REPO), L.sha256_file(p)))
    text = PYTEST.read_text(encoding="utf-8")
    t5, seven = parse_test5(text)
    print("  test_5 lines parsed: %d runs ; 'equal SB2's' summary: %s" % (len(t5), seven))

    L.banner("D6a SB2 replay (SANDBOX records: a trajectory only, not evidence)")
    sb2 = L.load(SB2)
    C.group("D6a SB2 replay")
    n_equal = n_cmp = 0
    for r in sb2["runs"]:
        run, stage = r["run"], r["stage"]
        num = L.STAGE_NUMBER[stage]
        tkey = "acq1" if L.TARGET[num][1] == "batch1" else "acq2"
        vals = {}
        for c in r["checks"]:
            if c["kind"] in ("check_full", "check_target") and c.get(tkey) is not None:
                x = Fraction(c[tkey])
                if c["step"] in vals and vals[c["step"]] != x:
                    C.ok("%s step %d: coarse and per-step target values equal" % (run, c["step"]), False)
                vals[c["step"]] = x
        a0 = Fraction(r["start"]["a0"])
        tr = Traj(a0, vals, T[num])
        sch = schedules(tr, smax[stage], T[num])
        sw = sorted({s["switch"] for s in sch}, key=lambda x: (x is None, x))
        outs = sorted({s["outcome"] for s in sch})
        sst = sorted({s["s_star"] for s in sch if s["s_star"] is not None})
        print("  %-13s %-14s a0 %-7s T %-4s S_max %3d | SB2 switch %s, first >= 0.80 %s | mine: switch %s, outcomes %s,"
              " s* %s, schedules %d" % (run, stage, a0, T[num], smax[stage], r["switch_step"], r["first_080"], sw, outs,
                                        sst if len(sst) <= 3 else "%d..%d" % (sst[0], sst[-1]), len(sch)))
        p = t5.get(run)
        if p is None:
            C.ok("%s: a test_5 line exists" % run, False)
            continue
        print("    test_5: %s" % p["line"])
        C.eq("%s: switch step (mine) == test_5" % run, sw, [p["switch"]])
        C.eq("%s: outcome REACHED in every schedule" % run, outs, ["REACHED"])
        if "s_star" in p:
            C.eq("%s: s* (mine) == test_5" % run, sst, [p["s_star"]])
            sv = sorted({s["stop_value"] for s in sch}, key=str)
            C.eq("%s: stop value (mine) == test_5" % run, sv, [p["stop_value"]])
            C.eq("%s: unrecorded per-step steps (mine) == test_5" % run, sorted({s["unrecorded"] for s in sch}),
                 [p["unrecorded"]])
            fo = r["first_080"]
            same = fo["at"] == "per_step" and (sst, sv) == ([fo["step"]], [Fraction(fo["a"])])
            C.ok("%s: s* and stop value == SB2's first per-step a >= 0.80 (%s, %s)" % (run, fo["step"], fo["a"]), same)
            C.eq("%s: test_5's 'equal to SB2's' pair == SB2 record" % run, p.get("sb2"),
                 (fo["step"], Fraction(fo["a"])))
            n_cmp += 1
            n_equal += 1 if same else 0
            print("    mine: switch %s, s* %s, stop value %s (%s), unrecorded %s ; SB2 first >= 0.80 at %s %s: %s" % (
                sw[0], sst[0], sv[0], float(sv[0]), sch[0]["unrecorded"], fo["step"], fo["a"],
                "equal" if same else "NOT equal"))
        else:
            C.eq("%s: s* range (mine) == test_5" % run, (sst[0], sst[-1]), p["s_star_range"])
            C.eq("%s: SB2 crossed 0.80 at a coarse check (no per-step value to compare)" % run, r["first_080"]["at"],
                 "coarse")
            print("    mine: switch %s only; s* in %d..%d (not recorded): only the switch coarse check is compared" % (
                sw[0], sst[0], sst[-1]))
        if run == "F-cons-707":
            print("    note: F-cons-707 starts in SB2 from F-seq-707 at step 48; under E2B F-seq-707's s* is in 43..48, "
                  "so this replay applies the rule to the SB2 trajectory (as test_5 does), it is not a prediction")
    C.eq("7 runs with a per-step first a >= 0.80: s* and stop value equal SB2's (mine)", (n_equal, n_cmp), (7, 7))
    C.eq("test_5 summary 'n / 7'", seven, (n_equal, n_cmp))

    L.banner("D6b METRIX-E2 formal F-stage1-202 replay")
    e2 = L.load(E2REC)
    C.group("D6b E2 F-stage1-202 replay")
    a0 = Fraction(e2["start"]["a0"])
    vals = {c["step"]: Fraction(c["acq1"]) for c in e2["checks"]}
    print("  record: a0 %s ; checks %s" % (a0, [(q, str(v)) for q, v in sorted(vals.items())]))
    tr = Traj(a0, vals, T[1])
    sch = schedules(tr, smax["F-stage1"], T[1])
    for s in sch:
        print("    schedule: %s" % {k: (str(v) if isinstance(v, Fraction) else v) for k, v in s.items()})
    sw = sorted({s["switch"] for s in sch})
    sst = sorted({s["s_star"] for s in sch if s["s_star"] is not None})
    outs = sorted({s["outcome"] for s in sch})
    sv69 = {str(s["stop_value"]) for s in sch if s["s_star"] == 69}
    svo = {s["stop_value"] for s in sch if s["s_star"] != 69}
    print("  mine: a0 %s < T %s ; switch at %s ; per-step from %s ; s* %s ; outcomes %s ; COARSE_JUMP possible: %s ; "
          "schedules %d ; stop value at s* 69: %s ; other s*: %s" % (
              a0, T[1], sw, [x + 1 for x in sw], sst, outs, "COARSE_JUMP" in outs, len(sch), sv69, svo))
    seg = text[text.index("test_6_e2_formal_f_stage1_202_replay ____"):]
    seg = seg[:seg.index("schedules the record allows")+40]
    print("  test_6 output:")
    for line in seg.splitlines()[2:]:
        print("    | " + line)
    C.ok("a0 < T", a0 < T[1])
    C.eq("switch options (mine) == test_6 'coarse check 5 (step 30) or 6 (step 36)'", sw, [30, 36])
    C.ok("test_6 states the switch at step 30 or 36", "coarse check 5 (step 30) or 6 (step 36)" in seg)
    C.eq("s* range (mine) == test_6 [67, 68, 69]", sst, [67, 68, 69])
    C.ok("test_6 states s* in [67, 68, 69]", "s* in [67, 68, 69]" in seg)
    C.eq("outcome: REACHED only (COARSE_JUMP impossible)", outs, ["REACHED"])
    C.ok("test_6 states COARSE_JUMP impossible", "COARSE_JUMP impossible" in seg)
    C.eq("number of schedules (mine) == test_6", len(sch), int(re.search(r"schedules the record allows: (\d+)",
                                                                         seg).group(1)))
    C.eq("stop value if s* = 69 is 209/240", sv69, {"209/240"})
    C.ok("test_6 states stop value 209/240 if s* = 69", "stop value 209/240 if s* = 69" in seg)
    C.eq("stop value for s* 67, 68 unrecorded", svo, {None})
    C.ok("test_6 states the stop value for the other s* as unrecorded (round-2 wording: no upper bound)",
         "otherwise unrecorded (>= 0.80; the record bounds it no further)" in seg)
    c, m, s = C.summary()
    L.banner("D6 RESULT")
    good = m == 0 and s == 0 and ok_head
    print("  D6: %s (compared %d, mismatches %d, missing %d)" % ("一致" if good else "不一致", c, m, s))
    print("RESULT D6: %s" % ("PASS" if good else "BLOCK"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
