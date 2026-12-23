"""SANDBOX：不是证据

SB11 (metrix/sandbox/sb11/OWNER_MESSAGE.md part D; the verdict of part E: sb11_analysis.py): on the same machine right
after SB10, from SB10's result (metrix/sandbox/sb10/results/sb10_result.json, committed and pushed first; read only)
and SB10's table files (<SB10's work>/tables, read only). One run, GPU time <= 60 minutes, two units in this order
(UNITS = sb9_estimate.ORDER["sb11"]):
  GROW-101, GROW-202   N (loaded once; its state_sha256 checked against E2B's N record and SB10's) with new tables
                       of SB9's selected layers. SB10's table file of the seed (for_sb11.seeds.<seed>.tables_file):
                       it does not exist -> the seed is TABLES_MISSING (missing; INVALID unless something fails). Its
                       sha256 (a timed operation) must equal SB10's record; it is loaded into the tables (a timed
                       operation) and their tables_sha256 must equal SB10's record; then one scoring of both batches
                       at SB10's stop step, whose Acq1, Acq2 and every fact's Score must equal SB10's end-point check
                       (measured values). Any of the three not equal -> TABLES_MISMATCH (the seed is missing). Then
                       GROW stage 2 on those tables (grow.train_stage_grow: a new RowAdam -- SB10 saved no optimizer
                       state --, constant learning rate, no warmup; 8 batch-2 + 4 batch-1 sentences per step, E2B
                       F-rep4's streams): coarse every 6 steps, a check of batch 2 every 3 steps after Acq2 >= 0.20,
                       the first Acq2 >= 0.80 stops, S_max 200; a_0 = the Acq2 of that scoring (a_0 >= 0.80: 0 steps,
                       ZERO_STEPS, the end is SB10's tables). At the stop (REACHED: s*; COARSE_JUMP: that coarse step;
                       NEVER: step 200, one scoring of both batches) the A6 records are taken and the model is measured
                       (run_sb6.measure: E2B's full DEV evaluation, D2' method 4, GSM8K 200, IFEval 150), then N's
                       state_sha256 is checked again.
A seed whose SB10 stage 1 did not end its training (CUT, NOT_RUN, ...) has no stop step: its unit is NOT_RUN.
Limits as SB9 / SB10 (sb4_limits.Guard with sb9_estimate.FIRST_ESTIMATE; 55-minute rule per unit, 60-minute rule per
operation, watchdog 62 minutes, memory 0.80). The results and the verdict are written after every unit; the first line
of sb11_result.json and of sb11_summary.md gives the verdict word. DEV and TRAIN-side sources only; no TEST file is
generated or read.

  python metrix/sandbox/sb11/run_sb11.py --inputs DIR --work DIR                            the A100 run (CUDA only)
  python metrix/sandbox/sb11/run_sb11.py --inputs DIR --work DIR --smoke                    CPU smoke
  python metrix/sandbox/sb11/run_sb11.py --inputs DIR --work DIR --smoke --sim-clock hard   CPU smoke, simulated clock
  python metrix/sandbox/sb11/run_sb11.py --inputs DIR --work DIR --smoke --sim-clock soft   (60-min / 55-min rule)

--work: SB11's own directory outside the repository (RUN_ON_A100.md: $WORK/sb11; SB11 writes no table file).
--sb10-result: SB10's result (default: A100 metrix/sandbox/sb10/results/sb10_result.json, committed and pushed as it
is, the same device, the same code of sb9/, sb10/, sb6/, sb4/; smoke metrix/sandbox/sb10/smoke/sb10_result.json).
Smoke: SB10's smoke result and table files; designed check values (SMOKE_DESIGN). Outputs smoke/,
smoke_timelimit/<hard|soft>/ (A100: results/, refused if either file exists).
Exit: 0 complete or ended by the rules; 3 memory rule; 4 watchdog; 1 any other stop.
"""
import argparse
import socket
import sys
import traceback
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
SB9_DIR = HERE.parent / "sb9"
SB10_DIR = HERE.parent / "sb10"
for _p in (HERE, SB9_DIR, SB10_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import grow_run as GR                                   # noqa: E402  (installs the TEST guard first)
import grow as G                                        # noqa: E402
import sb9_estimate as EST                              # noqa: E402
import sb10_analysis as AN10                            # noqa: E402
import sb11_analysis as AN                              # noqa: E402

R6, R4, SD, LM, TR, T, DT, P = GR.R6, GR.R4, GR.SD, GR.LM, GR.TR, GR.T, GR.DT, GR.P
AN6 = R6.AN
torch = GR.torch
ImplementationFail = GR.ImplementationFail
OWNER_REL = "metrix/sandbox/sb11/OWNER_MESSAGE.md"
RESULTS_DIR, SMOKE_DIR, SIM_DIR = HERE / "results", HERE / "smoke", HERE / "smoke_timelimit"
RESULT_JSON, SUMMARY_MD = AN.RESULT_JSON, AN.SUMMARY_MD
SB10_RESULT = SB10_DIR / "results" / AN10.RESULT_JSON
SB10_SMOKE = SB10_DIR / "smoke" / AN10.RESULT_JSON
SEEDS = AN.SEEDS
UNITS = tuple("GROW-%d" % s for s in SEEDS)
TABLES_MISSING, TABLES_MISMATCH, ZERO_STEPS = AN.TABLES_MISSING, AN.TABLES_MISMATCH, TR.ZERO_STEPS
SIM_NOTE = ("SMOKE — CPU smoke run with a simulated GPU clock (every operation advances it by "
            "sb9_estimate.SIM_COSTS['sb11']['%s']); designed check values; not a result")
CODE_DIRS = (HERE, SB10_DIR, SB9_DIR, R6.HERE, R6.SB4_DIR)
SB10_CODE = (SB10_DIR, SB9_DIR, R6.HERE, R6.SB4_DIR)    # what SB10 ran; must be unchanged
F = Fraction


def check_plan(contract):
    GR.check_plan(contract)
    if UNITS != EST.ORDER["sb11"] or ZERO_STEPS != AN.ZERO_STEPS:
        raise ImplementationFail("the unit order / names differ from sb9_estimate.ORDER['sb11'] / sb11_analysis")
    ch = DT.check_rule(contract, 2)
    s2 = G.grow_spec(contract, 2, SEEDS[0], 1e-3)
    if (ch.coarse, ch.fine, ch.threshold[2], ch.stop_level, s2.steps, s2.target, tuple(s2.parts)) != \
            (6, 3, F(1, 5), F(4, 5), 200, "Acq2", (("stage2", 8), ("replay", 4))):
        raise ImplementationFail("stage 2's rule is not coarse 6 / every 3 steps after 0.20 / stop 0.80 / S_max 200 "
                                 "with 8 batch-2 + 4 batch-1 sentences")
    return True


def sb10_summary(sb10):
    rec = sb10["record"]
    return {"path": GR.shown_path(sb10["path"]), "sha256": sb10["sha256"], "code_commit": rec.get("code_commit"),
            "host": rec.get("host"), "device": rec.get("device"), "started_utc": rec.get("started_utc"),
            "end_reason": rec.get("end_reason"), "config": rec["for_sb11"]["config"],
            "same_host": rec.get("host") == socket.gethostname()}


def compare_end(end, want):
    """The scoring of both batches with SB10's loaded tables against SB10's end-point check: the measured Acq1, Acq2
    and every fact's Score (run_sb7.replay_compare's rule). Returns the record (equal: all equal)."""
    got_a, want_a = R6.measured_values(end), R6.measured_values(want)
    got_s = {f: F(v) for f, v in end["scores"].items()}
    want_s = {f: F(v) for f, v in want["scores"].items()}
    differ = sorted(f for f in set(got_s) | set(want_s) if got_s.get(f) != want_s.get(f))
    out = {"step": end["step"], "sb10_step": want["step"], "acq1": got_a[0], "acq2": got_a[1],
           "sb10_acq1": F(want_a[0]), "sb10_acq2": F(want_a[1]), "facts": len(got_s), "differing_facts": differ}
    out["equal"] = (end["step"] == want["step"] and F(got_a[0]) == F(want_a[0]) and F(got_a[1]) == F(want_a[1])
                    and not differ)
    return out


def load_sb10_tables(ctx, op, out, grow, tf):
    """SB10's table file into `grow`: the file's sha256 (a timed operation) against SB10's record, then the load (a
    timed operation) and the tables_sha256 against SB10's record. Returns (equal, the record)."""
    path = tf["path"]
    rec = {"path": path, "sb10_sha256": tf.get("sha256"), "sb10_tables_sha256": tf.get("tables_sha256"),
           "sb10_bytes": tf.get("bytes"), "bytes": Path(path).stat().st_size, "sha256": None, "tables_sha256": None,
           "tables_sha256_equal": None}
    with op("hash_file", "%s: sha256 of %s" % (out["name"], path)) as t:
        rec["sha256"] = G.file_sha256(path)
    rec["hash_seconds"] = t["seconds"]
    rec["sha256_equal"] = rec["sha256"] == tf.get("sha256")
    if not rec["sha256_equal"]:
        return False, rec
    with op("load_tables", "%s: load the tables %s" % (out["name"], path)) as t:
        rec["tables_sha256"] = G.load_tables(grow, path)
        T._sync(ctx.device)
    rec["load_seconds"] = t["seconds"]
    rec["tables_sha256_equal"] = rec["tables_sha256"] == tf.get("tables_sha256")
    return rec["tables_sha256_equal"], rec


def unit_seed(ctx, out, seed):
    """One seed (module docstring)."""
    c, g = ctx.contract, ctx.guard
    cfg = ctx.shared["config"]
    name = "GROW-%d" % seed
    R6.new_entry(out, name, g)
    s10 = ctx.shared["sb10"]["for_sb11"]["seeds"].get(str(seed)) or {}
    out["seed"] = seed
    if not s10.get("trained_to_stop") or s10.get("stop_step") is None or s10.get("end_check") is None:
        out["status"], out["end"] = R6.NOT_RUN, "SB10's GROW-s1-%d is %s without a finished stage 1: no stop step" % (
            seed, s10.get("status"))
        return
    tf = s10.get("tables_file") or {}
    stop1 = s10["stop_step"]
    out["stage1"] = st1 = {"sb10_unit": s10.get("name"), "sb10_outcome": s10.get("outcome"), "step": stop1,
                           "sb10_tables_file": tf or None, "tables_file": None, "end_check": None, "compare": None}
    if not tf.get("path") or not Path(tf["path"]).is_file():
        out["status"] = TABLES_MISSING
        out["end"] = "SB10's table file %s does not exist: the seed is missing (INVALID unless something fails)" % (
            tf.get("path"),)
        return
    spec1 = G.grow_spec(c, 1, seed, cfg["lr"], run="GROW-s1-%d" % seed, steps=stop1)
    spec2 = G.grow_spec(c, 2, seed, cfg["lr"], run="GROW-s2-%d" % seed)
    rule2 = DT.check_rule(c, 2)
    out.update({"config": {k: cfg[k] for k in ("name", "number", "layers", "lr")}, "number": 2, "stage": spec2.stage,
                "parts": [list(p) for p in spec2.parts], "learning_rate": spec2.learning_rate,
                "weight_decay": spec2.weight_decay, "warmup_steps": 0, "s_max": spec2.steps, "target": spec2.target,
                "rule": R6.rule_record(rule2), "start": None, "checks": [], "log": [], "outcome": None,
                "steps_run": 0, "s_star": None, "stop_step": None, "switch_step": None, "end_check": None,
                "tables": None, "stats": None, "evaluation": None, "d2prime": None, "n_check": None})
    op = LM.operation(g, ctx.memory, out["seconds"], out["memory"])
    holder, progress = {}, {}
    try:
        torch.manual_seed(seed)                         # nothing in the training draws from it (E2B's streams)
        GR.get_base(ctx, op, out)
        holder["grow"] = grow = GR.attach(ctx, cfg["layers"], out)
        equal, st1["tables_file"] = load_sb10_tables(ctx, op, out, grow, tf)
        if not equal:
            out["status"] = TABLES_MISMATCH
            out["end"] = "SB10's table file %s: %s differs from SB10's record: the seed is missing (INVALID unless " \
                         "something fails)" % (tf["path"], "the file's sha256" if not st1["tables_file"]["sha256_equal"]
                                               else "the loaded tables_sha256")
            return
        rec = R6.score_both(ctx, spec1, grow, stop1, op, out)
        end1 = R6.end_record(rec, stop1, "SB10's tables (loaded): scoring of both batches", [T.COARSE])
        st1["end_check"] = end1
        st1["compare"] = cmp = compare_end(end1, s10["end_check"])
        out["parts_done"].append("stage1")
        ctx.log("%s: SB10's tables at step %d: Acq1 %s, Acq2 %s (SB10: %s, %s); %d facts, %d differ: %s" % (
            name, stop1, cmp["acq1"], cmp["acq2"], cmp["sb10_acq1"], cmp["sb10_acq2"], cmp["facts"],
            len(cmp["differing_facts"]), "EQUAL" if cmp["equal"] else "NOT EQUAL"))
        if not cmp["equal"]:
            out["status"] = TABLES_MISMATCH
            out["end"] = "the scoring with SB10's tables differs from SB10's end-point check: the seed is missing " \
                         "(INVALID unless something fails)"
            return
        a0 = end1["acq2"]
        out["start"] = {"from": "SB10's tables (step %d)" % stop1, "a0": a0,
                        "a0_from": "the Acq2 of that scoring" + (" (designed: smoke)" if "acq2_measured" in end1
                                                                 else "")}
        if a0 >= rule2.stop_level:
            # E2B protocol 6.3 item 5 (as SB7): 0 steps; the end is SB10's tables
            out.update(outcome=ZERO_STEPS, s_star=0, stop_step=0, steps_run=0, stop_value=a0,
                       end_check=dict(end1, step=0, note="SB10's tables'"),
                       end_detail="a_0 = %s >= 4/5: 0 steps" % a0, rows_updated={str(x): 0 for x in grow.layers})
            rows_updated = out["rows_updated"]
        else:
            sched = T.CheckSchedule(rule2, 2, spec2.steps, a0)
            res = GR.train(ctx, grow, spec2, sched, op, out, progress)
            rows_updated = res["rows_updated"]
            out["end_check"] = R6.stage_end(ctx, spec2, grow, res, op, out)
            out["stop_value"] = out["end_check"]["acq2"]
            out["end_detail"] = R6.outcome_text(res, spec2)
        out["parts_done"].append("train")
        ctx.log("%s: stage 2 %s; end point step %d: Acq1 %s, Acq2 %s" % (
            name, out["end_detail"], out["stop_step"], out["end_check"]["acq1"], out["end_check"]["acq2"]))
        GR.grow_stats(ctx, grow, rows_updated, op, out)
        R6.measure(ctx, grow, out, op)
        GR.check_n(ctx, op, out)
        out["status"], out["end"] = GR.DONE, "%s; measured at stage-2 step %d" % (out["end_detail"],
                                                                                 out["stop_step"])
    except Exception as e:
        GR.fault(out, e)
        if "stage1" in out["parts_done"] and "train" not in out["parts_done"]:
            TR.keep_progress(out, progress)
        raise
    finally:
        GR.release(ctx, holder)
        R6.close_entry(ctx, out, {})


# ------------------------------------------------------------------------------------------------ smoke designs

SMOKE_DESIGN = {           # designed check values (numerators over 100) per check run and batch, as functions of q
    "GROW-s1-101": {"batch1": lambda q: 80, "batch2": lambda q: 10},
    "GROW-s1-202": {"batch1": lambda q: 85, "batch2": lambda q: 25},
    "GROW-s2-101": {"batch2": lambda q: 10 if q < 6 else {6: 28, 9: 50, 12: 60}.get(q, 80), "batch1": lambda q: 85},
    "GROW-s2-202": {"batch2": lambda q: 50 if q < 6 else 80, "batch1": lambda q: 85},
}
SMOKE_PATHS = {
    "GROW-101": "SB10's tables at its stop step; a_0 (Acq2 of their scoring) 0.10; coarse 6 (0.28 >= 0.20: every 3 "
                "steps from 9); 9 (0.50), 12 (0.60), 15 (0.80): REACHED s* 15; batch 1 scored at 15 (0.85)",
    "GROW-202": "SB10's tables at its stop step; a_0 0.25 >= 0.20: every 3 steps from step 3; 3 (0.50), 6 (0.80): "
                "REACHED s* 6; batch 1 scored at 6 (0.85)",
}


def sim_design(rows):
    """Designed values of a simulated-clock smoke from {unit: (switch, s*)}: a_0 0.10; Acq2 0.10 before the switch,
    0.50 from it, 0.80 at s*; batch 1 0.85."""
    design = {}
    for unit, (sw, ss) in rows.items():
        seed = int(unit.rsplit("-", 1)[1])
        design["GROW-s1-%d" % seed] = {"batch1": lambda q: 80, "batch2": lambda q: 10}
        design["GROW-s2-%d" % seed] = {"batch2": (lambda sw_, ss_: lambda q: 10 if q < sw_ else (
            80 if q >= ss_ else 50))(sw, ss), "batch1": lambda q: 85}
    return design


# ------------------------------------------------------------------------------------------------ main

def main(argv=None):
    ap = argparse.ArgumentParser(prog="run_sb11.py")
    ap.add_argument("--inputs", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--sb10-result", help="SB10's result (default: see the module docstring)")
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--sim-clock", choices=tuple(EST.SIM_COSTS["sb11"]), help="smoke only: the simulated GPU clock")
    a = ap.parse_args(argv)
    st = GR.setup(a, OWNER_REL, "SB11", RESULTS_DIR, SMOKE_DIR, SIM_DIR, (RESULT_JSON, SUMMARY_MD), SIM_NOTE)
    check_plan(st["contract"])
    smoke, sim, note, out_dir = st["smoke"], st["sim"], st["note"], st["out_dir"]
    sb10 = GR.read_previous(a.sb10_result or (SB10_SMOKE if smoke else SB10_RESULT), smoke, st["device_rec"]["name"],
                            "SB10", "for_sb11", SB10_CODE)
    rec10 = sb10["record"]
    cfg = dict(G.CONFIG[rec10["for_sb11"]["config"]["name"]])
    if list(cfg["layers"]) != list(rec10["for_sb11"]["config"]["layers"]) or cfg["lr"] != \
            rec10["for_sb11"]["config"]["lr"]:
        raise SystemExit("REFUSED: SB10's configuration %r is not part B's" % (rec10["for_sb11"]["config"],))
    res = GR.run_record(st, "SB11 (OWNER_MESSAGE.md D, E): SB10's tables, GROW stage 2 of configuration %s, seeds 101 "
                            "and 202; the verdict" % cfg["name"], CODE_DIRS, EST.FIRST_ESTIMATE)
    res["config"] = {k: cfg[k] for k in ("name", "number", "layers", "lr")}
    res["sb10"] = sb10_summary(sb10)
    res["sb9"] = {"path": (rec10.get("sb9") or {}).get("path"), "sha256": (rec10.get("sb9") or {}).get("sha256"),
                  "selection": (rec10.get("sb9") or {}).get("selection")}
    res["notes"] = ["values on DEV, GSM8K train and IFEval only; no TEST file is generated or read (sb4_data TEST "
                    "guard)", "SB10's table files are read only (file sha256, tables_sha256 and the scoring of both "
                    "batches compared with SB10's record); SB11 writes no table file",
                    "N's reference values are SB10's n_reference (SB4's N); D1 damage against E2B's N DEV units",
                    "the verdict (OWNER_MESSAGE.md E) is computed by sb11_analysis.verdict from SB10's stage-1 "
                    "models and SB11's stage-2 models"]
    load_base, n_sha, n_acq1, n_units, n_src, model_rec = GR.base_loader(st)
    res["model"] = model_rec
    res["records_read"] = R6.records_sha256(R6.RECORDS_READ)
    if smoke:
        n_sha = rec10["n"]["state_sha256"]
        n_acq1 = AN6.frac(rec10["n"]["acq1"])
        n_units = AN6.n_units_full(rec10["n_reference"])
        n_src = "the smoke model (SB10's smoke: %s)" % res["sb10"]["path"]
    elif rec10["n"]["state_sha256"] != n_sha:
        raise SystemExit("REFUSED: SB10's N state_sha256 differs from E2B's N record")
    res["n"] = {"acq1": n_acq1, "state_sha256": n_sha, "source": n_src}
    res["n_reference"] = rec10["n_reference"]
    if sim:
        clock = LM.SimClock(EST.SIM_COSTS["sb11"][sim])
        guard = LM.Guard(EST.FIRST_ESTIMATE, "SB11", now=clock.now, sim=clock, watchdog=False)
        res["sim_costs"], res["sim_expected"] = EST.SIM_COSTS["sb11"][sim], EST.SIM_EXPECT["sb11"][sim]
    else:
        guard = LM.Guard(EST.FIRST_ESTIMATE, "SB11")
    memory = LM.Memory(st["device"])
    clock_state = {"stopped": False}

    def write(intervals=None, stopped=False):
        if not (stopped or clock_state["stopped"]):
            res["gpu_seconds"] = guard.seconds()
        clock_state["stopped"] = clock_state["stopped"] or stopped
        res["written_utc"] = R4.utc()
        res["memory_peaks"] = memory.peaks
        res["test_guard_refused"] = list(SD._GUARD["refused"])
        return AN.write_outputs(res, rec10, out_dir, note, intervals)

    ctx = GR.make_context(st, guard, memory, load_base, n_units, n_acq1, n_sha, write)
    ctx.shared["config"] = cfg
    ctx.shared["sb10"] = rec10
    if smoke:
        if sim:
            rows = EST.sim_rows("sb11", sim)
            ctx.designer = R6.designer_of(sim_design(rows))
            res["smoke_design"] = {"scenario": sim, "units (switch, s*)": rows}
        else:
            ctx.designer = R6.designer_of(SMOKE_DESIGN)
            res["smoke_design"] = SMOKE_PATHS
    R4.log("SB10's result %s (sha256 %s…): configuration %s; stop steps %s; table files %s" % (
        res["sb10"]["path"], sb10["sha256"][:16], cfg["name"],
        {s: e.get("stop_step") for s, e in rec10["for_sb11"]["seeds"].items()},
        {s: (e.get("tables_file") or {}).get("path") for s, e in rec10["for_sb11"]["seeds"].items()}))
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
        R6.finish(res, guard, write, AN.intervals, code, "SB11")
        an = AN.analyze(res, rec10)
        R4.log("verdict: %s%s" % (an["verdict"]["word"], "" if not an["verdict"]["listed"] else " (%s)" % "; ".join(
            an["verdict"]["listed"])))
        R4.log("written %s and %s (GPU clock stopped at %.0f s)" % (R4.shown(out_dir / RESULT_JSON),
                                                                    R4.shown(out_dir / SUMMARY_MD),
                                                                    res["gpu_seconds"]))
    R4.log("end: %s; GPU clock %.0f s; exit %d" % (res["end_reason"], res["gpu_seconds"], code))
    if "traceback" in res:
        print(res["traceback"], file=sys.stderr, flush=True)
    return code


if __name__ == "__main__":
    sys.exit(main())
