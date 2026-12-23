"""SANDBOX：不是证据

SB12 (metrix/sandbox/sb12/OWNER_MESSAGE.md part B): the GROW2 scan. One run, GPU time <= 60 minutes, seven units in
this order (UNITS = the configurations of part B, grow2.CONFIGS):
  H1  every decoder layer,            learning rate 1e-2
  H2  every decoder layer,            learning rate 3e-3
  H3  every decoder layer,            learning rate 3e-2
  H4  injection layers {0, 7, 14, 21}, learning rate 1e-2
  H5  injection layers {0, 7, 14, 21}, learning rate 3e-2
  H6  injection layer {0},            learning rate 1e-2
  H7  injection layer {0},            learning rate 3e-2
Each: stage 1 of the GROW2 recipe (grow2.py; seed 101: E2B's F-stage1 stream, 8 batch-1 facts per step) from zero
tables with the stage-1 dictionary on N (loaded once at the start of H1, its state_sha256 checked against E2B's N
record; kept for every unit: GROW2 never changes it); a scan every 12 steps scoring batch 1 only (its 240 questions;
E2B's per-step check of the target batch; timed as "check_scan"); the first scan with Acq1 >= 0.80 stops
(SCAN_REACHED, the reach step), at most 240 steps (NEVER); no finer check. Then the A3 records (grow_stats), E2B's
full DEV evaluation (evaluate.evaluate_model, pipeline.EVAL_PARTS: Acq1, D1-diff against N's DEV units), and N's
state_sha256 again (A4 a). The tables are not saved.
Before the GPU clock: the dictionaries of both stages are built from the TRAIN sentences and the anchor documents
(grow2.build); a fact left without a key refuses the run (part G); the trigger rates of both dictionaries on the D1
DEV text, the GSM8K prompts and the IFEval prompts are computed on the CPU and written into the result.
The selection rule (sb12_analysis.select, written in the code): qualified = reached 0.80 within 240 steps and
D1-diff <= +0.0555; the qualified configuration with the fewest steps to reach is selected (ties: the lower number);
all seven with a result and none qualified: NO_CONFIG (SB13 and SB14 are not run; the verdict is GROW2_FAIL); a
configuration without a result: the selection is made among the others if one qualified (the missing ones listed),
else INCOMPLETE. The first line of sb12_result.json and of sb12_summary.md names the selected configuration (or
NO_CONFIG / INCOMPLETE).
Limits (sb4_limits.Guard with sb12_estimate.FIRST_ESTIMATE; metrix/CLAUDE.md 11 b): the GPU clock starts right before
the first model load; a unit that would start at 55 minutes or later is NOT_RUN (and every unit after it); no
operation starts that would end after 60 minutes by 1.5 x the largest time of its kind so far (the first estimates
before that); the unit in progress is then CUT; watchdog at 62 minutes (exit 4); memory above 0.80 of the device:
exit 3. The results are written after every unit. DEV and TRAIN-side sources only; no TEST file is generated or read
(sb4_data's TEST guard, installed first).

  python metrix/sandbox/sb12/run_sb12.py --inputs DIR --work DIR                            the A100 run (CUDA only)
  python metrix/sandbox/sb12/run_sb12.py --inputs DIR --work DIR --smoke                    CPU smoke
  python metrix/sandbox/sb12/run_sb12.py --inputs DIR --work DIR --smoke --sim-clock hard   CPU smoke, simulated clock
  python metrix/sandbox/sb12/run_sb12.py --inputs DIR --work DIR --smoke --sim-clock soft   (60-min / 55-min rule)

--inputs: SB3's non-TEST inputs, SB4's inputs and qwen_model/ (A100: config + weights; smoke: config.json only).
--work: outside the repository (the A100 run writes E2B's non-TEST data to <work>/data).
Smoke: the random smoke model with 28 layers and SB3's synthetic data; N measured here (the smoke reference); designed
check values and D1-diff (SMOKE_DESIGN, SMOKE_D1; the measured ones kept beside them). Outputs (each starts with
"SANDBOX：不是证据"): metrix/sandbox/sb12/results/sb12_result.json and sb12_summary.md (A100; refused if either exists),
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

import grow2_run as GR2                                 # noqa: E402  (installs the TEST guard first)
import grow2 as G2                                      # noqa: E402
import run_sb9 as RUN9                                  # noqa: E402  (SB9's ScanSchedule, read only)
import sb12_analysis as AN                              # noqa: E402
import sb12_estimate as EST                             # noqa: E402

GR = GR2.GR
R6, R4, SD, LM, TR, T = GR.R6, GR.R4, GR.SD, GR.LM, GR.TR, GR.T
torch = GR.torch
ImplementationFail = GR.ImplementationFail
OWNER_REL = "metrix/sandbox/sb12/OWNER_MESSAGE.md"
RESULTS_DIR, SMOKE_DIR, SIM_DIR = HERE / "results", HERE / "smoke", HERE / "smoke_timelimit"
RESULT_JSON, SUMMARY_MD = AN.RESULT_JSON, AN.SUMMARY_MD
SEED = 101
UNITS = tuple(n for n, _, _ in G2.CONFIGS)
SIM_NOTE = ("SMOKE — CPU smoke run with a simulated GPU clock (every operation advances it by "
            "sb12_estimate.SIM_COSTS['sb12']['%s']); designed check values; not a result")
CODE_DIRS = GR2.SHARED_CODE                             # the code SB12 runs (recorded; SB13 compares)
F = Fraction


def scan_schedule():
    """Part B's scan: SB9's ScanSchedule with a scan every 12 steps and at most 240 steps."""
    return RUN9.ScanSchedule(every=AN.SCAN_EVERY, s_max=AN.S_MAX, stop_level=AN.STOP)


def check_plan(contract):
    GR2.check_plan(contract)
    if UNITS != EST.ORDER["sb12"]:
        raise ImplementationFail("the unit order differs from sb12_estimate.ORDER['sb12']")
    if (AN.S_MAX, AN.SCAN_EVERY, AN.STOP, AN.D1_MAX, G2.S_MAX) != (240, 12, F(4, 5), F("0.0555"), 240):
        raise ImplementationFail("the scan / selection constants are not part B's")
    if (AN.SCAN_REACHED, AN.NEVER) != (RUN9.AN.SCAN_REACHED, RUN9.AN.NEVER):
        raise ImplementationFail("the scan's outcome names differ from SB9's ScanSchedule")
    return True


def unit_config(ctx, out, cfg):
    """One configuration (module docstring)."""
    c, g = ctx.contract, ctx.guard
    name = cfg["name"]
    R6.new_entry(out, name, g)
    layers = G2.config_layers(cfg, ctx.shared["n_layers"])
    spec = G2.grow2_spec(c, 1, SEED, cfg["lr"], run="SB12-%s" % name, steps=AN.S_MAX)
    out.update({"config": GR2.config_record(cfg, ctx.shared["n_layers"]),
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
        holder["grow"] = grow = GR2.attach(ctx, layers, 1, out)
        res = GR.train(ctx, grow, spec, scan_schedule(), op, out, progress, names={T.FINE: "check_scan"})
        out["reach_step"] = res["s_star"] if res["outcome"] == AN.SCAN_REACHED else None
        out["parts_done"].append("train")
        ctx.log("%s: %s at step %d" % (name, res["outcome"], res["stop_step"]))
        GR2.grow_stats(ctx, grow, res["rows_updated"], 1, op, out)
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

def _reach(r):
    return {"batch1": (lambda q: 80 if r is not None and q >= r else 30), "batch2": lambda q: 10}


SMOKE_REACH = {"H1": 24, "H2": 12, "H3": None, "H4": 12, "H5": 12, "H6": 36, "H7": 24}   # designed reach steps
SMOKE_DESIGN = {"SB12-%s" % n: _reach(r) for n, r in SMOKE_REACH.items()}
SMOKE_D1 = {"H1": 0.0100, "H2": 0.0800, "H3": 0.0100, "H4": 0.0100, "H5": 0.0100, "H6": 0.0100, "H7": 0.0100}
SMOKE_PATHS = {"H1": "scan 12 (0.30), 24 (0.80): reach 24; D1 +0.0100: qualified",
               "H2": "scan 12 (0.80): reach 12; D1 +0.0800 > +0.0555: not qualified",
               "H3": "0.30 at every scan: NEVER at step 240 (the cap)",
               "H4": "scan 12 (0.80): reach 12; D1 +0.0100: qualified -> selected (12 is the fewest; H4 < H5)",
               "H5": "scan 12 (0.80): reach 12; D1 +0.0100: qualified (the tie with H4: the lower number wins)",
               "H6": "scan 12, 24 (0.30), 36 (0.80): reach 36; D1 +0.0100: qualified",
               "H7": "scan 12 (0.30), 24 (0.80): reach 24; D1 +0.0100: qualified"}


def sim_design(rows):
    """Designed values of a simulated-clock smoke from {config: reach step}: 0.30 before it, 0.80 from it."""
    return {"SB12-%s" % n: _reach(reach) for n, reach in rows.items()}


# ------------------------------------------------------------------------------------------------ main

def main(argv=None):
    ap = argparse.ArgumentParser(prog="run_sb12.py")
    ap.add_argument("--inputs", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--sim-clock", choices=tuple(EST.SIM_COSTS["sb12"]), help="smoke only: the simulated GPU clock")
    a = ap.parse_args(argv)
    st = GR2.setup(a, OWNER_REL, "SB12", RESULTS_DIR, SMOKE_DIR, SIM_DIR, (RESULT_JSON, SUMMARY_MD), SIM_NOTE)
    check_plan(st["contract"])
    smoke, sim, note, out_dir = st["smoke"], st["sim"], st["note"], st["out_dir"]
    res = GR2.run_record(st, "SB12 (OWNER_MESSAGE.md A, B): the GROW2 scan, H1-H7, stage 1, seed 101", CODE_DIRS,
                         EST.FIRST_ESTIMATE)
    res["notes"] = ["values on DEV only; no TEST file is generated or read (sb4_data TEST guard)",
                    "N is loaded once (state_sha256 checked against E2B's N record) and checked again after every "
                    "configuration; the tables are not saved",
                    "D1 damage against E2B's N DEV units; N's reference values (D2', GSM8K, IFEval) are SB4's N "
                    "(n_reference; SB12 measures none of them)"]
    load_base, n_sha, n_acq1, n_units, n_src, model_rec = GR.base_loader(st)
    res["model"] = model_rec
    res["n_source"] = n_src
    res["records_read"] = R6.records_sha256(R6.RECORDS_READ)
    if sim:
        clock = LM.SimClock(EST.SIM_COSTS["sb12"][sim])
        guard = LM.Guard(EST.FIRST_ESTIMATE, "SB12", now=clock.now, sim=clock, watchdog=False)
        res["sim_costs"], res["sim_expected"] = EST.SIM_COSTS["sb12"][sim], EST.SIM_EXPECT["sb12"][sim]
    else:
        guard = LM.Guard(EST.FIRST_ESTIMATE, "SB12")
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

    ctx = GR2.make_context(st, guard, memory, load_base, n_units, n_acq1, n_sha, write)
    ctx.shared["n_layers"] = st["n_layers"]
    res["n_reference"] = GR.n_reference(ctx, st, res)
    res["trigger"] = GR2.trigger_record(ctx, st)
    if smoke:
        if sim:
            ctx.designer = R6.designer_of(sim_design(EST.sim_rows("sb12", sim)))
            ctx.shared["smoke_d1"] = {n: 0.0100 for n in UNITS}
            res["smoke_design"] = {"scenario": sim, "reach steps": EST.sim_rows("sb12", sim), "d1_diff": 0.0100}
        else:
            ctx.designer = R6.designer_of(SMOKE_DESIGN)
            ctx.shared["smoke_d1"] = dict(SMOKE_D1)
            res["smoke_design"] = SMOKE_PATHS
    R4.log("batch 1: %d facts; model layers %d; configurations %s; D1 windows %d; trigger rate of the stage-1 "
           "dictionary: D1 %.4f, GSM8K %.4f, IFEval %.4f" % (
               len(st["batches"]["batch1"]), st["n_layers"],
               ", ".join("%s %s lr %g" % (n, G2.shown_layers(x), lr) for n, x, lr in G2.CONFIGS),
               len(GR.d1_windows(ctx)), *[res["trigger"]["stage1"][k]["rate"] or 0.0
                                          for k in ("d1_dev", "gsm8k_prompts", "ifeval_prompts")]))
    units = [(n, (lambda c_: lambda cx, o: unit_config(cx, o, c_))(G2.CONFIG[n])) for n in UNITS]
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
        R6.finish(res, guard, write, AN.intervals, code, "SB12")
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
