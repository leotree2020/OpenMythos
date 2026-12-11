"""SANDBOX：不是证据

SB9 (metrix/sandbox/sb9/OWNER_MESSAGE.md part B): the GROW feasibility scan. One run, GPU time <= 60 minutes, four
units in this order (UNITS = the configurations of part B, grow.CONFIGS):
  G1  injection layer {0},            learning rate 1e-3
  G2  injection layer {0},            learning rate 1e-2
  G3  injection layers {0, 7, 14, 21}, learning rate 1e-3
  G4  injection layers {0, 7, 14, 21}, learning rate 1e-2
Each: stage 1 of the GROW recipe (grow.py; seed 101: E2B's F-stage1 stream, 8 batch-1 facts per step) from zero tables
on N (loaded once at the start of G1, its state_sha256 checked against E2B's N record; kept for every unit: GROW never
changes it); a scan every 6 steps scoring batch 1 only (its 240 questions; E2B's per-step check of the target batch,
evaluate.acquisition_check; timed as "check_scan"); the first scan with Acq1 >= 0.80 stops (SCAN_REACHED, the reach
step), at most 120 steps (NEVER); no finer check. Then the A6 records (rows updated, non-zero fraction, trigger rate on
the D1 DEV text), E2B's full DEV evaluation (evaluate.evaluate_model, pipeline.EVAL_PARTS: Acq1, D1-diff against N's
DEV units), and N's state_sha256 again (A5 a). The tables are not saved. A layer number beyond the model's stops the
run (grow.LayerOutOfRange; the real model has 28 layers: 0, 7, 14, 21 exist).
The selection rule (sb9_analysis.select, written in the code): qualified = reached 0.80 within 120 steps and
D1-diff <= +0.0555; the qualified configuration with the fewest steps to reach is selected (ties: the lower number);
none: NO_CONFIG (SB10 and SB11 are not run; the verdict is GROW_FAIL); a selection that depends on an undecided
configuration: INCOMPLETE. The first line of sb9_result.json and of sb9_summary.md names the selected configuration
(or NO_CONFIG / INCOMPLETE).
Limits (sb4_limits.Guard with sb9_estimate.FIRST_ESTIMATE; metrix/CLAUDE.md 11 b): the GPU clock starts right before
the first model load; a unit that would start at 55 minutes or later is NOT_RUN (and every unit after it); no
operation starts that would end after 60 minutes by 1.5 x the largest time of its kind so far (the first estimates
before that); the unit in progress is then CUT; watchdog at 62 minutes (exit 4); memory above 0.80 of the device:
exit 3. The results are written after every unit. DEV and TRAIN-side sources only; no TEST file is generated or read
(sb4_data's TEST guard, installed first).

  python metrix/sandbox/sb9/run_sb9.py --inputs DIR --work DIR                            the A100 run (CUDA only)
  python metrix/sandbox/sb9/run_sb9.py --inputs DIR --work DIR --smoke                    CPU smoke
  python metrix/sandbox/sb9/run_sb9.py --inputs DIR --work DIR --smoke --sim-clock hard   CPU smoke, simulated clock
  python metrix/sandbox/sb9/run_sb9.py --inputs DIR --work DIR --smoke --sim-clock soft   (60-min / 55-min rule)

--inputs: SB3's non-TEST inputs, SB4's inputs and qwen_model/ (A100: config + weights; smoke: config.json only).
--work: outside the repository (the A100 run writes E2B's non-TEST data to <work>/data).
Smoke: the random smoke model with 28 layers and SB3's synthetic data; N measured here (the smoke reference); designed
check values and D1-diff (SMOKE_DESIGN, SMOKE_D1; the measured ones kept beside them). Outputs (each starts with
"SANDBOX：不是证据"): metrix/sandbox/sb9/results/sb9_result.json and sb9_summary.md (A100; refused if either exists),
smoke/, smoke_timelimit/<hard|soft>/.
Exit: 0 complete or ended by the time rules; 3 memory rule; 4 watchdog; 1 any other stop.
"""
import argparse
import sys
import traceback
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import grow_run as GR                                   # noqa: E402  (installs the TEST guard first)
import grow as G                                        # noqa: E402
import sb9_analysis as AN                               # noqa: E402
import sb9_estimate as EST                              # noqa: E402

R6, R4, SD, LM, TR, T = GR.R6, GR.R4, GR.SD, GR.LM, GR.TR, GR.T
torch = GR.torch
ImplementationFail = GR.ImplementationFail
OWNER_REL = "metrix/sandbox/sb9/OWNER_MESSAGE.md"
RESULTS_DIR, SMOKE_DIR, SIM_DIR = HERE / "results", HERE / "smoke", HERE / "smoke_timelimit"
RESULT_JSON, SUMMARY_MD = AN.RESULT_JSON, AN.SUMMARY_MD
SEED = 101
UNITS = tuple(n for n, _, _ in G.CONFIGS)
SIM_NOTE = ("SMOKE — CPU smoke run with a simulated GPU clock (every operation advances it by "
            "sb9_estimate.SIM_COSTS['sb9']['%s']); designed check values; not a result")
CODE_DIRS = (HERE, R6.HERE, R6.SB4_DIR)                 # the code SB9 runs (recorded; SB10 compares)
F = Fraction


class ScanSchedule:
    """Part B's scan, in the interface of metrix_e2b.train.CheckSchedule (train.checks_after_step drives it): a check
    of the target batch only (kind FINE: pipeline.check_groups gives batch 1 for target Acq1) at every step q with
    q % 6 == 0, q <= 120; the first with Acq1 >= 4/5 stops (SCAN_REACHED: no other-batch scoring, no stop event);
    120 steps without one: NEVER."""

    def __init__(self, every=AN.SCAN_EVERY, s_max=AN.S_MAX, stop_level=AN.STOP):
        self.every, self.s_max, self.stop_level = every, s_max, stop_level
        self.switch_step = None
        self.s_star = None
        self.outcome = None
        self.stopped = False
        self.checks = []

    def kind(self, q):
        if self.stopped or q < 1 or q > self.s_max:
            return None
        return T.FINE if q % self.every == 0 else None

    def record(self, q, kind, a):
        if self.stopped or kind is None or kind != self.kind(q):
            raise ImplementationFail("scan %r at step %d is not a scan of the schedule" % (kind, q))
        if type(a) is not Fraction:
            raise ImplementationFail("scan value %r at step %d is not exact" % (a, q))
        self.checks.append((q, kind, a))
        if a >= self.stop_level:
            self.s_star, self.outcome, self.stopped = q, AN.SCAN_REACHED, True

    def after_step(self, s):
        if not self.stopped and s >= self.s_max:
            self.outcome, self.stopped = AN.NEVER, True


def check_plan(contract):
    GR.check_plan(contract)
    if UNITS != EST.ORDER["sb9"]:
        raise ImplementationFail("the unit order differs from sb9_estimate.ORDER['sb9']")
    if (AN.S_MAX, AN.SCAN_EVERY, AN.STOP, AN.D1_MAX) != (120, 6, F(4, 5), F("0.0555")):
        raise ImplementationFail("the scan / selection constants are not part B's")
    return True


def unit_config(ctx, out, cfg):
    """One configuration (module docstring)."""
    c, g = ctx.contract, ctx.guard
    name = cfg["name"]
    R6.new_entry(out, name, g)
    spec = G.grow_spec(c, 1, SEED, cfg["lr"], run="SB9-%s" % name, steps=AN.S_MAX)
    out.update({"config": {"name": name, "number": cfg["number"], "layers": list(cfg["layers"]), "lr": cfg["lr"]},
                "seed": SEED, "number": 1, "stage": spec.stage, "parts": [list(p) for p in spec.parts],
                "learning_rate": spec.learning_rate, "weight_decay": spec.weight_decay, "warmup_steps": 0,
                "s_max": spec.steps, "target": spec.target,
                "scan": {"every": AN.SCAN_EVERY, "batch": "batch1", "stop": AN.STOP, "kind": "check_scan"},
                "checks": [], "log": [], "outcome": None, "reach_step": None, "steps_run": 0, "stop_step": None,
                "tables": None, "stats": None, "evaluation": None, "n_check": None})
    op = LM.operation(g, ctx.memory, out["seconds"], out["memory"])
    holder, progress = {}, {}
    try:
        torch.manual_seed(SEED)                         # nothing in the training draws from it (E2B's streams)
        GR.get_base(ctx, op, out)
        holder["grow"] = grow = GR.attach(ctx, cfg["layers"], out)
        res = GR.train(ctx, grow, spec, ScanSchedule(), op, out, progress, names={T.FINE: "check_scan"})
        out["reach_step"] = res["s_star"] if res["outcome"] == AN.SCAN_REACHED else None
        out["parts_done"].append("train")
        ctx.log("%s: %s at step %d" % (name, res["outcome"], res["stop_step"]))
        GR.grow_stats(ctx, grow, res["rows_updated"], op, out)
        R6.part_evaluation(ctx, grow, out, op)
        if ctx.shared.get("smoke_d1") is not None:
            out["d1_diff_designed"] = ctx.shared["smoke_d1"][name]
        GR.check_n(ctx, op, out)
        out["status"], out["end"] = GR.DONE, "%s at step %d; evaluated" % (res["outcome"], res["stop_step"])
    except Exception as e:
        GR.fault(out, e)
        if "train" not in out["parts_done"]:
            TR.keep_progress(out, progress)
        raise
    finally:
        GR.release(ctx, holder)
        R6.close_entry(ctx, out, {})


# ------------------------------------------------------------------------------------------------ smoke designs

SMOKE_DESIGN = {           # designed batch-1 values (numerators over 100) per configuration, as functions of q
    "SB9-G1": {"batch1": lambda q: 30 if q < 12 else 80, "batch2": lambda q: 10},
    "SB9-G2": {"batch1": lambda q: 80, "batch2": lambda q: 10},
    "SB9-G3": {"batch1": lambda q: 30, "batch2": lambda q: 10},
    "SB9-G4": {"batch1": lambda q: 30 if q < 6 else 80, "batch2": lambda q: 10},
}
SMOKE_D1 = {"G1": 0.0100, "G2": 0.0800, "G3": 0.0100, "G4": 0.0100}     # designed D1-diff the rule reads (smoke)
SMOKE_PATHS = {"G1": "scan 6 (0.30), 12 (0.80): reach 12; D1 +0.0100: qualified",
               "G2": "scan 6 (0.80): reach 6; D1 +0.0800 > +0.0555: not qualified",
               "G3": "0.30 at every scan: NEVER at step 120 (the cap)",
               "G4": "scan 6 (0.80): reach 6; D1 +0.0100: qualified -> selected (6 < 12)"}


def sim_design(rows):
    """Designed values of a simulated-clock smoke from {config: reach step}: 0.30 before it, 0.80 from it."""
    return {"SB9-%s" % n: {"batch1": (lambda r: lambda q: 80 if r is not None and q >= r else 30)(reach),
                           "batch2": lambda q: 10} for n, reach in rows.items()}


# ------------------------------------------------------------------------------------------------ main

def main(argv=None):
    ap = argparse.ArgumentParser(prog="run_sb9.py")
    ap.add_argument("--inputs", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--sim-clock", choices=tuple(EST.SIM_COSTS["sb9"]), help="smoke only: the simulated GPU clock")
    a = ap.parse_args(argv)
    st = GR.setup(a, OWNER_REL, "SB9", RESULTS_DIR, SMOKE_DIR, SIM_DIR, (RESULT_JSON, SUMMARY_MD), SIM_NOTE)
    check_plan(st["contract"])
    smoke, sim, note, out_dir = st["smoke"], st["sim"], st["note"], st["out_dir"]
    res = GR.run_record(st, "SB9 (OWNER_MESSAGE.md A, B): the GROW feasibility scan, G1-G4, stage 1, seed 101",
                        CODE_DIRS, EST.FIRST_ESTIMATE)
    res["notes"] = ["values on DEV only; no TEST file is generated or read (sb4_data TEST guard)",
                    "N is loaded once (state_sha256 checked against E2B's N record) and checked again after every "
                    "configuration; the tables are not saved",
                    "D1 damage against E2B's N DEV units; N's reference values (D2', GSM8K, IFEval) are SB4's N "
                    "(n_reference; SB9 measures none of them)"]
    load_base, n_sha, n_acq1, n_units, n_src, model_rec = GR.base_loader(st)
    res["model"] = model_rec
    res["n_source"] = n_src
    res["records_read"] = R6.records_sha256(R6.RECORDS_READ)
    if sim:
        clock = LM.SimClock(EST.SIM_COSTS["sb9"][sim])
        guard = LM.Guard(EST.FIRST_ESTIMATE, "SB9", now=clock.now, sim=clock, watchdog=False)
        res["sim_costs"], res["sim_expected"] = EST.SIM_COSTS["sb9"][sim], EST.SIM_EXPECT["sb9"][sim]
    else:
        guard = LM.Guard(EST.FIRST_ESTIMATE, "SB9")
    memory = LM.Memory(st["device"])
    clock_state = {"stopped": False}

    def write(intervals=None, stopped=False):
        if not (stopped or clock_state["stopped"]):
            res["gpu_seconds"] = guard.seconds()
        clock_state["stopped"] = clock_state["stopped"] or stopped
        res["written_utc"] = R4.utc()
        res["memory_peaks"] = memory.peaks
        res["test_guard_refused"] = list(SD._GUARD["refused"])
        return AN.write_outputs(res, out_dir, note, intervals)

    ctx = GR.make_context(st, guard, memory, load_base, n_units, n_acq1, n_sha, write)
    res["n_reference"] = GR.n_reference(ctx, st, res)
    if smoke:
        if sim:
            ctx.designer = R6.designer_of(sim_design(EST.sim_rows("sb9", sim)))
            ctx.shared["smoke_d1"] = {n: 0.0100 for n in UNITS}
            res["smoke_design"] = {"scenario": sim, "reach steps": EST.sim_rows("sb9", sim), "d1_diff": 0.0100}
        else:
            ctx.designer = R6.designer_of(SMOKE_DESIGN)
            ctx.shared["smoke_d1"] = dict(SMOKE_D1)
            res["smoke_design"] = SMOKE_PATHS
    R4.log("batch 1: %d facts (scan: %d questions); configurations %s; D1 windows %d" % (
        len(st["batches"]["batch1"]), sum(1 for q in GR.E.smoke_subset(st["rows"], st["mode"], st["ev"])[
            "dev_qa.jsonl"] if q["fact_id"] in set(st["eval_batches"]["batch1"])),
        ", ".join("%s %s lr %g" % (n, list(x), lr) for n, x, lr in G.CONFIGS), len(GR.d1_windows(ctx))))
    units = [(n, (lambda c_: lambda cx, o: unit_config(cx, o, c_))(G.CONFIG[n])) for n in UNITS]
    code = 1
    try:
        guard.start()
        res["gpu_clock_started_utc"] = R4.utc()
        R4.log("GPU clock started")
        res["end_reason"] = R6.run_units(ctx, res["units"], units)
        code = 0
    except LM.MemoryLimit as e:
        res["end_reason"], code = "memory limit: %s" % e, 3
    except Exception as e:                       # noqa: BLE001 -- recorded, then shown below
        res["end_reason"], code = "error: %s: %s" % (type(e).__name__, e), 1
        res["traceback"] = traceback.format_exc()
    finally:
        R6.finish(res, guard, write, AN.intervals, code, "SB9")
        sel = AN.analyze(res)["selection"]
        R4.log("selection: %s %s (%s)" % (sel["word"], sel["selected"] or "", sel["why"]))
        R4.log("written %s and %s (GPU clock stopped at %.0f s)" % (R4.shown(out_dir / RESULT_JSON),
                                                                    R4.shown(out_dir / SUMMARY_MD),
                                                                    res["gpu_seconds"]))
    R4.log("end: %s; GPU clock %.0f s; exit %d" % (res["end_reason"], res["gpu_seconds"], code))
    if "traceback" in res:
        print(res["traceback"], file=sys.stderr, flush=True)
    return code


if __name__ == "__main__":
    sys.exit(main())
