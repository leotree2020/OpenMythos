"""METRIX E2 trial memory patch, part C item 4 (Owner message metrix/e2/tasks/E2_TRIAL_MEMORY_PATCH_OWNER_MESSAGE.md): how
much t_chk (and t_ev) may grow before ST11 (E > 0.875 x H = 9.625 h) triggers. Only reads committed files; no GPU.

  python st11_margin.py <repository root>

E is compute.st11_estimate (protocol 13 with ARM_SPACE.json's upper counts). Two sets of constants:
  (a) v1b's measured preflight constants (metrix/e1-v1b/results/preflight_record.json: preflight.measured_seconds),
      the basis of protocol 13 and of H;
  (b) the same with the constants the E2 GPU trial measured where it has one (metrix/e2/gpu_trial/trial_record.json:
      t_F, t_A = the mean seconds of the trial's training steps 2-12 of F and A, which include the per-step peak
      synchronisation; t_chk = the largest check; t_ev = the largest full DEV evaluation (qa, d1, d2; the preflight's
      t_ev is N's evaluation with the TRAIN closed book, so this is low by the closed-book part); t_save = the largest
      forced save; t_reload = the largest reload; t_load = the largest base load after the first; G stays v1b's) --
      an indication for the trial host only; ST11 uses the constants step 2 measures on the formal run's host.
For each: E, the margin to the bound, the t_chk at which ST11 triggers (the others fixed), the t_ev at which it
triggers (the others fixed), and the per-release cost c at which the patch's added releases alone would trigger it
(29 more releases per check: 30 batches each followed by one, the one after the check removed; 98 more per N
evaluation of step 2: 102 batches, the four after the parts removed -- t_ev's factor is 56.62).
"""
import json
import statistics
import sys
from pathlib import Path

REPO = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(REPO / "metrix" / "e2" / "src"))
from metrix_e2 import compute as CP, contract_e2 as CE, evaluate as E, frozen_e2 as FE   # noqa: E402


def coefficients(fz, c, measured):
    _, est = CP.st11_estimate(fz, c, measured)
    out = {}
    for _, _, q, _, val in est["terms"]:
        out[q] = out.get(q, 0.0) + val / float(measured[q])
    return out


def report(fz, c, name, measured, extra_chk, extra_ev):
    e, est = CP.st11_estimate(fz, c, measured)
    co = coefficients(fz, c, measured)
    margin = (est["bound_hours"] - e) * 3600.0
    print("== %s" % name)
    print("   constants: %s" % json.dumps({k: round(float(v), 4) for k, v in sorted(measured.items())}, sort_keys=True))
    print("   E = %.4f h; ST11 bound %.3f h; margin %.1f s (%.4f h)" % (e, est["bound_hours"], margin, margin / 3600))
    print("   t_chk coefficient %d: ST11 triggers when t_chk > %.4f s, i.e. +%.4f s (+%.1f%%) over %.4f s" % (
        co["t_chk"], measured["t_chk"] + margin / co["t_chk"], margin / co["t_chk"],
        100 * margin / co["t_chk"] / measured["t_chk"], measured["t_chk"]))
    print("   t_ev coefficient %.4f: ST11 triggers when t_ev > %.2f s, i.e. +%.2f s over %.2f s" % (
        co["t_ev"], measured["t_ev"] + margin / co["t_ev"], margin / co["t_ev"], measured["t_ev"]))
    per = co["t_chk"] * extra_chk + co["t_ev"] * extra_ev
    print("   added releases: %d per check, %d per N evaluation -> %.0f s of E per second of one release; ST11 "
          "triggers at %.1f ms per release (the other constants as above)" % (extra_chk, extra_ev, per,
                                                                              1000 * margin / per))
    return e, margin


def main():
    fz = FE.load()
    c = CE.load(fz)
    v1b = json.loads((REPO / "metrix/e1-v1b/results/preflight_record.json").read_bytes())["preflight"]["measured_seconds"]
    measured_a = {k: v1b[k] for k in CP.MEASURED}
    bs = E.part_batch_sizes(E.BATCH_SIZE)
    # formal batch counts (DEV rows: 640 questions x 4 candidates, 240 learned facts x 4 candidates, 400 D1 windows,
    # 700 D2 items; the check: 480 learned questions x 4)
    n_check = -(-480 * 4 // bs["qa"])
    n_eval = -(-640 * 4 // bs["qa"]) + -(-240 * 4 // bs["cb"]) + -(-400 // bs["d1"]) + -(-700 // bs["d2"])
    extra_chk, extra_ev = n_check - 1, n_eval - 4
    print("batches: check %d, N evaluation (qa, cb, d1, d2) %d; releases a35dff1: check 2, N evaluation 5; "
          "patched: check 1 + %d, N evaluation 1 + %d" % (n_check, n_eval, n_check, n_eval))
    report(fz, c, "(a) v1b preflight constants (protocol 13)", measured_a, extra_chk, extra_ev)
    rec = json.loads((REPO / "metrix/e2/gpu_trial/trial_record.json").read_bytes())
    P = rec["parts"]

    def secs(part, pre=None):
        return [p["seconds"] for p in P if p["part"] == part and (pre is None or str(p["arm"]).startswith(pre))]
    steps = {m: [p["seconds"] for p in P if p["part"] == "training step" and str(p["arm"]).startswith("trial-" + m)
                 and p["step"] > 1] for m in ("F", "A")}
    measured_b = dict(measured_a, t_F=statistics.mean(steps["F"]), t_A=statistics.mean(steps["A"]),
                      t_chk=max(secs("check")), t_ev=max(secs("full DEV evaluation")), t_save=max(secs("forced save")),
                      t_reload=max(secs("reload")), t_load=max(secs("base load")[1:]))
    report(fz, c, "(b) E2 trial host constants where measured (indication only; G = v1b's)", measured_b, extra_chk,
           extra_ev)
    print("trial host: %s (%s); the trial's checks %.2f-%.2f s, full DEV evaluations %s s" % (
        rec["device"]["hostname"], rec["device"]["name"], min(secs("check")), max(secs("check")),
        [round(x, 1) for x in secs("full DEV evaluation")]))


if __name__ == "__main__":
    main()
