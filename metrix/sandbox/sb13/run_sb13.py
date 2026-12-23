"""SANDBOX：不是证据

SB13 (metrix/sandbox/sb13/OWNER_MESSAGE.md part C): GROW2 stage 1 of the configuration SB12 selected, seeds 101 and
202. One run, GPU time <= 60 minutes, two units in this order (UNITS = sb12_estimate.ORDER["sb13"]):
  GROW2-s1-101, GROW2-s1-202  from zero tables with the stage-1 dictionary on N (loaded once, its state_sha256
                              checked against E2B's N record, kept: GROW2 never changes it), the GROW2 recipe
                              (metrix/sandbox/sb12/grow2.py) with the selected injection layers and learning rate;
                              E2B's check and stop rule with the fine interval 3 (OWNER_MESSAGE_PATCH.md item 1:
                              coarse every 6 steps; after Acq1 >= 0.40 a check of batch 1 every 3 steps, the
                              first >= 0.80 stops; no stop between check steps) with at most 240 steps; a_0 = N's
                              Acq1 of E2B's N record.
At each stop (REACHED: s*; COARSE_JUMP: that coarse step; NEVER: step 240, one scoring of both batches) the end point is
recorded (Acq1, Acq2, every scored fact's Score: SB14 compares), the A3 records are taken, the tables and the
dictionary are saved in one file outside the repository (<work>/tables/GROW2-s1-<seed>-stepNNN.pt; never
overwritten) and the file's sha256 computed (both timed operations), then the model is measured (run_sb6.measure:
E2B's full DEV evaluation, D2' method 4, GSM8K 200, IFEval 150; SB4's items and rules) and N's state_sha256 checked
again.
SB12's result is read first (A100: metrix/sandbox/sb12/results/sb12_result.json, committed and pushed as it is, the
same device, the same code of sb12/, sb9/, sb6/, sb4/): its selection must be SELECTED (NO_CONFIG: SB13 is not run,
part B; INCOMPLETE: not run, the Owner decides), and the dictionaries built here must be SB12's (sha256). The run
refuses to start if <work>/tables already holds a file or (A100) the free disk of <work> is below 2 x the tables'
bytes + 1 GB.
Limits as SB12 (sb4_limits.Guard with sb12_estimate.FIRST_ESTIMATE; 55-minute rule per unit, 60-minute rule per
operation, watchdog 62 minutes, memory 0.80). DEV and TRAIN-side sources only; no TEST file is generated or read.

  python metrix/sandbox/sb13/run_sb13.py --inputs DIR --work DIR                            the A100 run (CUDA only)
  python metrix/sandbox/sb13/run_sb13.py --inputs DIR --work DIR --smoke                    CPU smoke
  python metrix/sandbox/sb13/run_sb13.py --inputs DIR --work DIR --smoke --sim-clock hard   CPU smoke, simulated clock
  python metrix/sandbox/sb13/run_sb13.py --inputs DIR --work DIR --smoke --sim-clock soft   (60-min / 55-min rule)

--work: outside the repository (RUN_ON_A100.md: $WORK/sb13; the table files go to <work>/tables, which SB14 reads: the
directory is not deleted or moved after SB13). --sb12-result: SB12's result (default: A100 results/, smoke
metrix/sandbox/sb12/smoke/sb12_result.json).
Smoke: SB12's smoke selection, the random 28-layer smoke model, synthetic data; designed check values (SMOKE_DESIGN).
Outputs (each starts with "SANDBOX：不是证据"): metrix/sandbox/sb13/results/sb13_result.json and sb13_summary.md (A100;
refused if either exists), smoke/, smoke_timelimit/<hard|soft>/.
Exit: 0 complete or ended by the time rules; 3 memory rule; 4 watchdog; 1 any other stop.
"""
import argparse
import dataclasses
import shutil
import sys
import traceback
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
SB12_DIR = HERE.parent / "sb12"
for _p in (HERE, SB12_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import grow2_run as GR2                                 # noqa: E402  (installs the TEST guard first)
import grow2 as G2                                      # noqa: E402
import sb12_analysis as AN12                            # noqa: E402
import sb12_estimate as EST                             # noqa: E402
import sb13_analysis as AN                              # noqa: E402

GR = GR2.GR
R6, R4, SD, LM, TR, T, DT = GR.R6, GR.R4, GR.SD, GR.LM, GR.TR, GR.T, GR.DT
torch = GR.torch
ImplementationFail = GR.ImplementationFail
OWNER_REL = "metrix/sandbox/sb13/OWNER_MESSAGE.md"
RESULTS_DIR, SMOKE_DIR, SIM_DIR = HERE / "results", HERE / "smoke", HERE / "smoke_timelimit"
RESULT_JSON, SUMMARY_MD = AN.RESULT_JSON, AN.SUMMARY_MD
SB12_RESULT = SB12_DIR / "results" / AN12.RESULT_JSON
SB12_SMOKE = SB12_DIR / "smoke" / AN12.RESULT_JSON
SEEDS = AN.SEEDS
UNITS = tuple("GROW2-s1-%d" % s for s in SEEDS)
TABLES_DIR = "tables"
DISK_MARGIN = 10 ** 9
SIM_NOTE = ("SMOKE — CPU smoke run with a simulated GPU clock (every operation advances it by "
            "sb12_estimate.SIM_COSTS['sb13']['%s']); designed check values; not a result")
SB12_CODE = GR2.SHARED_CODE                             # what SB12 ran (sb12, sb9, sb6, sb4); must be unchanged
CODE_DIRS = (HERE,) + SB12_CODE
F = Fraction
STAGE1_FINE = 3            # OWNER_MESSAGE_PATCH.md item 1: after Acq1 >= 0.40 a check every 3 steps (E2B: every step)


def stage1_rule(contract):
    """SB13's stage-1 check rule: E2B's (coarse 6, threshold 0.40, stop 0.80) with the fine interval STAGE1_FINE."""
    return dataclasses.replace(contract.checks, fine=STAGE1_FINE)


def check_plan(contract):
    GR2.check_plan(contract)
    if UNITS != EST.ORDER["sb13"]:
        raise ImplementationFail("the unit order differs from sb12_estimate.ORDER['sb13']")
    ch = stage1_rule(contract)
    s1 = G2.grow2_spec(contract, 1, SEEDS[0], 1e-2)
    if (ch.coarse, ch.fine, ch.threshold[1], ch.stop_level, s1.steps) != (6, 3, F(2, 5), F(4, 5), 240):
        raise ImplementationFail("stage 1's rule is not coarse 6 / every 3 steps after 0.40 / stop 0.80 / at most "
                                 "240")
    if STAGE1_FINE != EST.FINE[1] or ch.fine != DT.check_rule(contract, 2).fine:
        raise ImplementationFail("stage 1's fine interval is not the estimate's or not SB14's stage-2 interval")
    return True


def outcome_text(res, spec):
    """run_sb6.outcome_text with the first finer check at the switch step + STAGE1_FINE (run_sb6's text takes E2B's
    stage-1 interval 1)."""
    if res["outcome"] == T.REACHED:
        return "REACHED: s* = %d (a check every %d steps from step %d)" % (
            res["s_star"], STAGE1_FINE, res["switch_step"] + STAGE1_FINE)
    return R6.outcome_text(res, spec)


def selected_config(sb12, dict_record):
    """SB12's selection (for_sb13): SELECTED with a configuration of part B, and SB12's dictionaries are this run's;
    else the run is refused."""
    f = sb12["record"]["for_sb13"]
    sel = f["selection"]
    if sel.get("word") == AN12.NO_CONFIG:
        raise SystemExit("REFUSED: SB12 selected no configuration (NO_CONFIG): SB13 and SB14 are not run "
                         "(OWNER_MESSAGE.md B; the verdict is GROW2_FAIL: RUN_ON_A100.md, the NO_CONFIG wrap-up)")
    if sel.get("word") != AN12.SELECTED:
        raise SystemExit("REFUSED: SB12's selection is %s (%s): SB13 is not run; report to the Owner" % (
            sel.get("word"), sel.get("why")))
    c = sel["config"]
    want = G2.CONFIG.get(c.get("name"))
    shown = None if want is None else (want["layers"] if want["layers"] == G2.ALL else list(want["layers"]))
    if want is None or shown != c["layers"] or want["lr"] != c["lr"]:
        raise SystemExit("REFUSED: SB12's selected configuration %r is not one of part B's" % (c,))
    for k in ("stage1", "stage2"):
        if (f.get("dictionary_sha256") or {}).get(k) != dict_record[k]["dictionary_sha256"]:
            raise SystemExit("REFUSED: the %s dictionary built here differs from SB12's (sha256)" % k)
    return dict(want, reach=c.get("reach"), d1_diff=c.get("d1_diff"))


def check_tables_dir(work, smoke, n_layers, hidden, rows):
    """Before the run: <work>/tables holds no file; on the A100 the free disk holds both seeds' tables + 1 GB."""
    d = Path(work) / TABLES_DIR
    if d.exists() and any(d.iterdir()):
        raise SystemExit("REFUSED: %s already holds files (table files are never overwritten; use a new --work)" % d)
    free = shutil.disk_usage(work).free
    each = G2.table_bytes(n_layers, hidden, rows)
    need = None if smoke else len(SEEDS) * each + DISK_MARGIN
    if need is not None and free < need:
        raise SystemExit("REFUSED: %s has %d bytes free; the two table files need %d (2 x %d + %d)" % (
            work, free, need, each, DISK_MARGIN))
    return {"dir": str(d), "free_bytes": free, "needed_bytes": need, "table_bytes": each,
            "note": "smoke: not checked" if smoke else "2 x the tables' float32 bytes + 1 GB"}


def save_tables(ctx, grow, run, step, op, out):
    """C: the tables and the dictionary at the stop saved to <work>/tables (grow2.save_tables; never overwritten),
    then the file's sha256 (read back); both timed operations. Returns the record for SB14."""
    with op("save_tables", "%s: save the tables and the dictionary at step %d" % (out["name"], step)) as t:
        rec = G2.save_tables(grow, run, step, ctx.shared["tables_dir"])
        T._sync(ctx.device)
    with op("hash_file", "%s: sha256 of %s" % (out["name"], rec["path"])) as th:
        sha = G2.file_sha256(rec["path"])
    out_rec = {"path": rec["path"], "sha256": sha, "tables_sha256": rec["tables_sha256"],
               "dictionary_sha256": rec["dictionary_sha256"], "keys": rec["keys"], "bytes": rec["bytes"],
               "step": step, "layers": list(grow.layers), "save_seconds": t["seconds"], "hash_seconds": th["seconds"]}
    ctx.log("%s: tables and dictionary saved: %s (%d bytes, sha256 %s, tables_sha256 %s, %d keys; %.1f s + %.1f s)" % (
        out["name"], rec["path"], rec["bytes"], sha, rec["tables_sha256"], rec["keys"], t["seconds"], th["seconds"]))
    return out_rec


def unit_seed(ctx, out, seed):
    """One seed (module docstring)."""
    c, g = ctx.contract, ctx.guard
    cfg = ctx.shared["config"]
    name = "GROW2-s1-%d" % seed
    R6.new_entry(out, name, g)
    spec = G2.grow2_spec(c, 1, seed, cfg["lr"], run=name)
    a0, a0_from = R6.a0_stage1(ctx)
    out.update({"config": GR2.config_record(cfg, ctx.shared["n_layers"]), "seed": seed, "number": 1,
                "stage": spec.stage, "parts": [list(p) for p in spec.parts], "learning_rate": spec.learning_rate,
                "weight_decay": spec.weight_decay, "warmup_steps": 0, "s_max": spec.steps, "target": spec.target,
                "rule": R6.rule_record(stage1_rule(c)),
                "start": {"from": "N + zero tables", "a0": a0, "a0_from": a0_from},
                "checks": [], "log": [], "outcome": None, "steps_run": 0, "s_star": None, "stop_step": None,
                "switch_step": None, "end_check": None, "tables": None, "stats": None, "tables_file": None,
                "evaluation": None, "d2prime": None, "n_check": None})
    op = LM.operation(g, ctx.memory, out["seconds"], out["memory"])
    holder, progress = {}, {}
    try:
        torch.manual_seed(seed)                         # nothing in the training draws from it (E2B's streams)
        GR.get_base(ctx, op, out)
        holder["grow"] = grow = GR2.attach(ctx, G2.config_layers(cfg, ctx.shared["n_layers"]), 1, out)
        sched = T.CheckSchedule(stage1_rule(c), 1, spec.steps, a0)
        res = GR.train(ctx, grow, spec, sched, op, out, progress)
        out["parts_done"].append("train")
        out["end_check"] = R6.stage_end(ctx, spec, grow, res, op, out)
        out["stop_value"] = out["end_check"]["acq1"]
        out["end_detail"] = outcome_text(res, spec)
        ctx.log("%s: %s; end point step %d: Acq1 %s, Acq2 %s" % (name, out["end_detail"], out["stop_step"],
                                                                 out["end_check"]["acq1"], out["end_check"]["acq2"]))
        GR2.grow_stats(ctx, grow, res["rows_updated"], 1, op, out)
        out["tables_file"] = save_tables(ctx, grow, name, out["stop_step"], op, out)
        out["parts_done"].append("save")
        R6.measure(ctx, grow, out, op)
        GR.check_n(ctx, op, out)
        out["status"], out["end"] = GR.DONE, "%s; measured at step %d" % (out["end_detail"], out["stop_step"])
    except Exception as e:
        GR.fault(out, e)
        if "train" not in out["parts_done"]:
            TR.keep_progress(out, progress)
        raise
    finally:
        GR.release(ctx, holder)
        R6.close_entry(ctx, out, {})


# ------------------------------------------------------------------------------------------------ smoke designs

SMOKE_DESIGN = {           # designed check values (numerators over 100) per unit and batch, as functions of q
    "GROW2-s1-101": {"batch1": lambda q: 30 if q < 12 else (50 if q < 14 else 80),
                     "batch2": lambda q: 10},
    "GROW2-s1-202": {"batch1": lambda q: 30 if q < 12 else 85, "batch2": lambda q: 10},
}
SMOKE_PATHS = {
    "GROW2-s1-101": "a_0 0.20; coarse 6 (0.30), coarse 12 (0.50 >= 0.40: a check every 3 steps from 15); the "
                    "designed value is 0.80 from step 14, no check and no stop at 14; check 15 (0.80): REACHED "
                    "s* 15; batch 2 scored at 15 (0.10)",
    "GROW2-s1-202": "a_0 0.20; coarse 6 (0.30), coarse 12 (0.85 >= 0.80): COARSE_JUMP at 12",
}


def sim_design(rows):
    """Designed values of a simulated-clock smoke from {unit: (switch, s*)}: Acq1 0.30 before the switch, 0.50 from
    it, 0.80 at s*; batch 2 0.10."""
    return {name: {"batch1": (lambda sw_, ss_: lambda q: 30 if q < sw_ else (80 if q >= ss_ else 50))(sw, ss),
                   "batch2": lambda q: 10} for name, (sw, ss) in rows.items()}


# ------------------------------------------------------------------------------------------------ main

def main(argv=None):
    ap = argparse.ArgumentParser(prog="run_sb13.py")
    ap.add_argument("--inputs", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--sb12-result", help="SB12's result (default: see the module docstring)")
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--sim-clock", choices=tuple(EST.SIM_COSTS["sb13"]), help="smoke only: the simulated GPU clock")
    a = ap.parse_args(argv)
    st = GR2.setup(a, OWNER_REL, "SB13", RESULTS_DIR, SMOKE_DIR, SIM_DIR, (RESULT_JSON, SUMMARY_MD), SIM_NOTE)
    check_plan(st["contract"])
    smoke, sim, note, out_dir = st["smoke"], st["sim"], st["note"], st["out_dir"]
    sb12 = GR.read_previous(a.sb12_result or (SB12_SMOKE if smoke else SB12_RESULT), smoke, st["device_rec"]["name"],
                            "SB12", "for_sb13", SB12_CODE)
    cfg = selected_config(sb12, st["dict_record"])
    res = GR2.run_record(st, "SB13 (OWNER_MESSAGE.md C): GROW2 stage 1 of SB12's selected configuration %s, seeds "
                             "101 and 202" % cfg["name"], CODE_DIRS, EST.FIRST_ESTIMATE)
    res["config"] = GR2.config_record(cfg, st["n_layers"])
    res["stage1_rule"] = dict(R6.rule_record(stage1_rule(st["contract"])), check_interval=STAGE1_FINE, s_max=240,
                              source="OWNER_MESSAGE_PATCH.md item 1: after Acq1 >= 0.40 a check of batch 1 every 3 "
                                     "steps (E2B's rule: every step); no stop between check steps")
    res["sb12"] = {"path": GR.shown_path(sb12["path"]), "sha256": sb12["sha256"],
                   "code_commit": sb12["record"].get("code_commit"), "host": sb12["record"].get("host"),
                   "device": sb12["record"].get("device"), "selection": sb12["record"]["for_sb13"]["selection"]}
    load_base, n_sha, n_acq1, n_units, n_src, model_rec = GR.base_loader(st)
    res["disk"] = check_tables_dir(st["work"], smoke, len(res["config"]["layers_resolved"]), GR.hidden_size(st),
                                   len(st["dict"][1]))
    res["notes"] = ["values on DEV, GSM8K train and IFEval only; no TEST file is generated or read (sb4_data TEST "
                    "guard)", "each seed's tables and dictionary at its stop are saved in one file outside the "
                    "repository (<work>/tables; for_sb14.seeds.<seed>.tables_file: path, file sha256, tables_sha256, "
                    "dictionary_sha256, bytes); SB14 loads them; the directory is not deleted or moved after SB13",
                    "N's reference values (D2', GSM8K, IFEval) are SB4's N (n_reference); D1 damage against E2B's N "
                    "DEV units"]
    res["model"] = model_rec
    res["n_source"] = n_src
    res["records_read"] = R6.records_sha256(R6.RECORDS_READ)
    if sim:
        clock = LM.SimClock(EST.SIM_COSTS["sb13"][sim])
        guard = LM.Guard(EST.FIRST_ESTIMATE, "SB13", now=clock.now, sim=clock, watchdog=False)
        res["sim_costs"], res["sim_expected"] = EST.SIM_COSTS["sb13"][sim], EST.SIM_EXPECT["sb13"][sim]
    else:
        guard = LM.Guard(EST.FIRST_ESTIMATE, "SB13")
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
    ctx.shared["config"] = cfg
    ctx.shared["n_layers"] = st["n_layers"]
    ctx.shared["tables_dir"] = st["work"] / TABLES_DIR
    res["n_reference"] = GR.n_reference(ctx, st, res)
    res["trigger"] = GR2.trigger_record(ctx, st)
    if smoke:
        if sim:
            rows = EST.sim_rows("sb13", sim)
            ctx.designer = R6.designer_of(sim_design(rows))
            res["smoke_design"] = {"scenario": sim, "units (switch, s*)": rows}
        else:
            ctx.designer = R6.designer_of(SMOKE_DESIGN)
            res["smoke_design"] = SMOKE_PATHS
        ctx.a0_designed = F(1, 5)
    R4.log("SB12's selection %s (layers %s, lr %g); stage 1 a_0 = %s; D2 DEV items %d; GSM8K %d, IFEval %d" % (
        cfg["name"], G2.shown_layers(cfg["layers"]), cfg["lr"], ctx.a0_designed or ctx.n_acq1, len(ctx.d2_items),
        len(st["g_rows"]), len(st["i_rows"])))
    units = [(n, (lambda s_: lambda cx, o: unit_seed(cx, o, s_))(s)) for n, s in zip(UNITS, SEEDS)]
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
        R6.finish(res, guard, write, AN.intervals, code, "SB13")
        R4.log("written %s and %s (GPU clock stopped at %.0f s)" % (R4.shown(out_dir / RESULT_JSON),
                                                                    R4.shown(out_dir / SUMMARY_MD),
                                                                    res["gpu_seconds"]))
    R4.log("end: %s; GPU clock %.0f s; exit %d" % (res["end_reason"], res["gpu_seconds"], code))
    if "traceback" in res:
        print(res["traceback"], file=sys.stderr, flush=True)
    return code


if __name__ == "__main__":
    sys.exit(main())
