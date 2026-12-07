"""data-auditor, METRIX-E2B staged tree round 2, R4: the new rule replayed on the SB2 check sequences and on the
METRIX-E2 formal F-stage1-101 / 202 records (original message C item 4 (5)(6) with the T of ruling item 2; the numbers
in protocol 13 "expected" and 11.4), with my own replay (da_e2b_r2_lib.replay, written from protocol 6.2 / 6.3).

Convention (also stated in the Executor's stdout part 4): a step whose value is not recorded and which lies between two
recorded values < 4/5 is taken as < 4/5 (an unrecorded coarse step before a recorded coarse value < T as < T).
In addition (information, not a protocol number): which unrecorded steps could be >= 4/5 if each per-step change is
only bounded by the SB2-measured per-step extremes.

Run: python3 -I -B /home/user/OpenMythos/metrix/e2b/audit/da_e2b_r2_d_replay.py
"""
import json
import sys
from fractions import Fraction as Fr

sys.path.insert(0, "/home/user/OpenMythos/metrix/e2b/audit")
import da_e2b_r2_lib as L  # noqa: E402


def main():
    L.header("R4 (data-auditor, E2B r2): replay of the E2B rule (T 2/5, 1/5) on SB2 and on METRIX-E2 F-stage1-101 / 202")
    prot = L.tree_text("metrix/e2b/METRIX_E2B_PROTOCOL.md").decode()
    exe = L.exec_stdout()
    sb2, runs = L.sb2_runs()

    # measured per-step extremes in SB2 (units of 1/240)
    appr, allz = [], []
    for r in runs:
        ps = sorted((c["step"], c["a"]) for c in r["checks"] if c["kind"] == "check_target")
        first = next(s for s, a in ps if a >= L.STOP) if any(a >= L.STOP for _, a in ps) else None
        for (s0, a0), (s1, a1) in zip(ps, ps[1:]):
            d = int((a1 - a0) * 240)
            allz.append(d)
            if first is not None and s1 <= first:
                appr.append(d)
    print(f"SB2 per-step changes (1/240): before and at the first a >= 0.80 (n {len(appr)}): max rise {max(appr)}, max drop {-min(appr)}; "
          f"whole per-step zone (n {len(allz)}): max rise {max(allz)}, max drop {-min(allz)}")
    ext = {"approach": (max(appr), -min(appr)), "whole": (max(allz), -min(allz))}
    print()

    # ---------------------------------------------------------------- SB2
    print("== SB2 runs under the E2B rule ==")
    equal7 = []
    caveat = []
    for r in runs:
        st = r["stage"]
        t = L.T[L.STAGE_NO[st]]
        known = L.sb2_target_by_step(r)
        br = L.replay(r["a0"], t, L.SMAX[st], known)
        if len(br) != 1:
            L.FAILS.append(f"{r['run']}: {len(br)} branches")
        b = br[0]
        rec = r["rec_first"]
        sw = b["switch"]
        how = (f"a0 {L.f4(r['a0'])} >= T {L.f4(t)}: per-step from step 1" if sw == 0 else
               f"coarse check {b['coarse']} (step {sw}, a {L.f4(known[sw])} >= T {L.f4(t)}): per-step from step {sw + 1}")
        print(f"  {r['run']:<14} SB2 switch {r['rec_switch']:>3} (a >= 0.70); new: {how}")
        if rec["at"] == "per_step":
            ok = b["s_star"] == rec["step"] and b["value"] == Fr(rec["a"])
            equal7.append(ok)
            print(f"      s* {b['s_star']}, stop value {L.f4(b['value'])}; SB2 first a >= 0.80 {rec['step']} ({L.f4(Fr(rec['a']))}): {'EQUAL' if ok else 'DIFFERENT'}")
            unrec = b["unrecorded_below"]
            print(f"      unrecorded per-step steps taken as < 0.80 (convention): {len(unrec)}" + (f", {unrec[0]}..{unrec[-1]}" if unrec else ""))
            for k, (up, down) in ext.items():
                could = [u for u in unrec if L.feasible_at_least(known, u, up, down) >= 192]
                print(f"      information, per-step extremes '{k}' (+{up}/-{down}): unrecorded steps that could be >= 0.80: {could if could else 'none'}")
                if k == "approach" and could:
                    caveat.append(f"{r['run']} {could}")
            L.cmp(f"{r['run']}: new s*, stop value == SB2", (b["s_star"], str(b["value"])), (rec["step"], rec["a"]), "sb2_result.json first_080")
        else:
            c = b["s_star_candidates"]
            print(f"      SB2 crossed 0.80 at its coarse check of step {rec['step']} ({L.f4(Fr(rec['a']))}); new rule: per-step zone {sw + 1}..; "
                  f"s* not in the record: candidates {c[0]}..{c[-1]} with the convention (recorded {sorted(q for q in known if sw < q < rec['step'])} < 0.80), "
                  f"{sw + 1}..{rec['step']} without it; no equality asserted")
    L.cmp("the 7 SB2 per-step runs: s* and stop value equal under the new rule", (len(equal7), all(equal7)), (7, True), "ruling item 6")
    if caveat:
        L.NOTES.append("the 7 SB2 equalities (ruling item 6) hold with the convention that SB2's unrecorded steps between recorded values < 0.80 "
                       "are < 0.80 (the Executor's stdout part 4 says so for every run); bounded only by SB2's per-step extremes before the first "
                       f"a >= 0.80, an earlier crossing at an unrecorded step is not excluded for: {'; '.join(caveat)}. The record cannot settle it; "
                       "C item 4 (5) replays the recorded sequence, so its assertion is about the record.")
    switch = {}
    for r in runs:
        b = L.replay(r["a0"], L.T[L.STAGE_NO[r["stage"]]], L.SMAX[r["stage"]], L.sb2_target_by_step(r))[0]
        switch[r["run"]] = (b["switch"], b["coarse"])
    L.cmp("F-seq-707, A-seq-707: switch step and coarse-check number", (switch["F-seq-707"], switch["A-seq-707"]), ((30, 5), (30, 5)), "Executor stdout part 4")
    L.has("Executor stdout F-seq-707", exe, "F-seq-707      SB2 switch  48 (a >= 0.70); new coarse check 5 (step 30, a 0.2667 >= T 0.2000): per step from step 31", "Executor stdout")
    L.has("Executor stdout A-seq-707", exe, "A-seq-707      SB2 switch  48 (a >= 0.70); new coarse check 5 (step 30, a 0.4833 >= T 0.2000): per step from step 31", "Executor stdout")
    L.has("Executor stdout all 7 equal", exe, "the 7 SB2 runs with per-step values at their first a >= 0.80: s* and stop value under the new rule equal SB2's: True", "Executor stdout")
    L.has("protocol 11.4 ST25 (SB2 F-seq s* range)", prot, "本协议下 SB2 的 s\\* 在第 31–48 步之间")

    # ---------------------------------------------------------------- METRIX-E2 formal
    print()
    print("== METRIX-E2 formal F-stage1-101 / 202 under the E2B rule (stage 1, T 2/5, S_max 160) ==")
    feas = {}
    for nm in ("F-stage1-101", "F-stage1-202"):
        d, cs = L.e2_formal(nm)
        known = {s: a1 for s, a1, _ in cs}
        a0 = Fr(d["start"]["a0"])
        print(f"  {nm}: a0 {L.f4(a0)}; recorded " + " ".join(f"{s}:{L.f4(a)}" for s, a in sorted(known.items())) +
              f"; E2 stop {d['stop']['status']}/{d['stop']['reason']} at {d['stop']['stop_step']}")
        br = L.replay(a0, L.T[1], 160, known)
        brx = L.replay(a0, L.T[1], 160, known, bracket=False)
        outs = sorted({b["outcome"] for b in br})
        sws = [b["switch"] for b in br]
        cands = sorted({q for b in br for q in b["s_star_candidates"]})
        candx = sorted({q for b in brx for q in b["s_star_candidates"]})
        vals = [known[q] for q in cands if q in known]
        print(f"      switch at one of {sws} (unrecorded coarse step(s) {[q for q in sws if q not in known]}); without the convention {[b['switch'] for b in brx]}")
        print(f"      outcomes {outs}; s* candidates {cands} (without the coarse convention: {candx}); recorded value at the candidates {[L.f4(v) for v in vals]}")
        # robustness: no unrecorded coarse step can reach 0.80, and which unrecorded per-step steps could be >= 0.80
        for k, (up, down) in ext.items():
            cj = [q for q in range(6, max(sws) + 1, 6) if q not in known and L.feasible_at_least(known | {0: a0}, q, up, down) >= 192]
            last = max(cands)
            could = [u for u in range(1, last) if u not in known and L.feasible_at_least(known | {0: a0}, u, up, down) >= 192]
            print(f"      information, per-step extremes '{k}' (+{up}/-{down}): unrecorded coarse-zone steps (<= {max(sws)}) that could be >= 0.80: {cj if cj else 'none'}; "
                  f"unrecorded steps before {last} that could be >= 0.80: {could if could else 'none'}")
            feas[(nm, k)] = (cj, could)
        if nm == "F-stage1-202":
            L.cmp("F-stage1-202: outcome, s* set, switch candidates", (outs, cands, sws), (["REACHED"], [67, 68, 69], [30, 36]), "protocol 11.4 / Executor stdout part 4")
            L.cmp("F-stage1-202: stop value range bounds (recorded)", (L.f4(L.STOP), L.f4(max(vals))), ("0.8000", "0.8708"), "Executor stdout part 4")
        else:
            L.cmp("F-stage1-101: outcome, s* set, switch candidates", (outs, cands, sws), (["REACHED"], [64, 65, 66], [30, 36]), "Executor stdout part 4")
    L.has("protocol 11.4 ST23 (202)", prot, "METRIX-E2 正式运行的 F-stage1-202(OVERSHOOT)按本协议的规则为 REACHED(s\\* ∈ {67, 68, 69},第 S 节脚本第 4 部分)")
    L.has("Executor stdout 202", exe, "s* in 67..69 (last recorded below 0.80: step 66, 0.7833; first recorded >= 0.80: step 69, 0.8708); COARSE_JUMP impossible (every recorded value up to step 66 is < 0.80); status REACHED (no overshoot limit), stop value in [0.80, 0.8708]", "Executor stdout")
    L.has("Executor stdout 101", exe, "s* in 64..66 (last recorded below 0.80: step 63, 0.7625; first recorded >= 0.80: step 66, 0.8208)", "Executor stdout")
    w = feas[("F-stage1-202", "whole")]
    a_ = feas[("F-stage1-202", "approach")]
    L.NOTES.append("E2 F-stage1-202: s* in {67, 68, 69} holds under the convention that unrecorded steps between two recorded values "
                   "< 0.80 are < 0.80 (the Executor's stdout part 4 states it as 'last recorded below 0.80: step 66'); protocol 11.4 writes the "
                   f"set without that condition. Bounding each unrecorded step only by SB2's per-step extremes: with those measured up to the first "
                   f"a >= 0.80 (+{ext['approach'][0]}/-{ext['approach'][1]}) the unrecorded steps that could be >= 0.80 are {a_[1]} (inside the set); with "
                   f"the whole-zone extremes (+{ext['whole'][0]}/-{ext['whole'][1]}) also {[u for u in w[1] if u < 67]}. REACHED does not depend on the "
                   f"convention (no unrecorded coarse-zone step can reach 0.80 under either bound: {a_[0] or 'none'} / {w[0] or 'none'}).")
    L.NOTES.append("SB2 F-seq-707 / A-seq-707: with the convention s* is in 43..48; protocol 11.4 (ST25 row) and the Executor's stdout write the "
                   "wider 31..48 (the whole per-step zone up to SB2's crossing): consistent, only less narrow.")


if __name__ == "__main__":
    L.run_main(main)
