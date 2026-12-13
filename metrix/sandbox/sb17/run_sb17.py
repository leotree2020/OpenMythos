"""SANDBOX：不是证据

SB17 (metrix/sandbox/sb17/OWNER_MESSAGE.md parts A2, C; the verdict of part D: sb17_analysis.py; Owner approval
2026-12-13): CONS, on the same machine after SB16, and the verdict against SB16's DIRECT. One run, GPU time <= 60
minutes, two units in this order (UNITS = sb16_estimate.ORDER["sb17"]):
  1. CONS-101   N (loaded fresh; at the first load its state_sha256 is checked against E2B's N record) is trained
                once with E2B's frozen configuration F (sb16_train.cons_spec / train_f): each step 12 sentences = 6
                batch-1 sentences + 6 batch-2 sentences, from E2B's own streams of the seed (purposes
                'e2:stage1:order:<k>' and 'e2:stage2:order:<k>', taken 6 at a time; sb16_train's docstring). Checks
                (sb16_train.cons_schedule = E2B's CheckSchedule reading min(Acq1, Acq2)): every check scores BOTH
                batches (E2B's coarse check; operation kind check_coarse); a check every 6 steps; after the first of
                them with min(Acq1, Acq2) >= 0.40 a check every 3 steps; the first check with Acq1 >= 0.80 and
                Acq2 >= 0.80 stops (REACHED at a 3-step check, COARSE_JUMP at a 6-step check); cap 300 steps: without
                such a check the end point is step 300 (NEVER; step 300 has a check, which is the end point's
                scoring). a_0 = min(N's Acq1, N's Acq2) of E2B's N DEV record (11/48 and 61/240). At the end point
                the four rulers (run_sb6.measure): E2B's full DEV evaluation, D2' (method 4 plain), GSM8K 200,
                IFEval 150;
  2. CONS-202   the same, seed 202.
Before anything runs, SB16's result is read (read_sb16; C2) and the run REFUSES unless: the file exists, is an SB16
result (label, for_sb17) of the same kind (A100 / smoke); A100: it is inside the repository and committed as it is
in HEAD and in origin/metrix-e2, and its device full name equals this machine's; the code it ran (the non-test .py of
sb16/, sb6/, sb4/, and sb3/, metrix_e2b/) has the sha256 of this run's files; its for_sb17 equals the one recomputed
from its units; its N state_sha256 equals E2B's N record; its rulers' identity (the evaluated facts, the D2 items and
D2' method, the GSM8K rows, the IFEval keys, the generation settings, the inputs' sha256, N's reference values)
equals this run's (run_sb16.ruler_identity). A DIRECT seed that SB16 recorded as missing does not stop SB17: CONS is
measured and the verdict lists what is missing (INVALID unless a measured item already makes CONS_WORSE hold).
SB17 reads nothing of SB16's work directory.

Limits as SB16 (sb4_limits.Guard with sb16_estimate.FIRST_ESTIMATE; the 55-minute rule before each unit, the
60-minute rule before each operation, watchdog at 62 minutes, memory 0.80). The results and the verdict are written
after every unit; the first line of sb17_result.json and of sb17_summary.md gives the verdict word. DEV and
TRAIN-side sources only; no TEST file is generated or read (sb4_data's TEST guard, installed first).

  python metrix/sandbox/sb17/run_sb17.py --inputs DIR --work DIR                            the A100 run (CUDA only)
  python metrix/sandbox/sb17/run_sb17.py --inputs DIR --work DIR --smoke                    CPU smoke
  python metrix/sandbox/sb17/run_sb17.py --inputs DIR --work DIR --smoke --sim-clock hard   CPU smoke, simulated clock
  python metrix/sandbox/sb17/run_sb17.py --inputs DIR --work DIR --smoke --sim-clock soft   (60-min / 55-min rule)

--inputs: as run_sb16.py; --work: a directory of SB17's own outside the repository. --sb16-result: SB16's result
(default: A100 metrix/sandbox/sb16/results/sb16_result.json; smoke metrix/sandbox/sb16/smoke/sb16_result.json).
Smoke: SB16's smoke result (its smoke model's N reference); designed check values (SMOKE_DESIGN; a_0 designed 0.20);
outputs smoke/, smoke_timelimit/<hard|soft>/ (A100: results/, refused if it exists).
Exit: 0 complete or ended by the time rules; 3 memory rule; 4 watchdog; 1 any other stop.
"""
import argparse
import hashlib
import json
import socket
import subprocess
import sys
import traceback
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
SB16_DIR = HERE.parent / "sb16"
SB6_DIR = HERE.parent / "sb6"
for _p in (HERE, SB16_DIR, SB6_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import sb6_data as SDD                                  # noqa: E402  (puts sb4, sb3 and metrix/e2b/src on sys.path)
SD = SDD.SD
SD.install_test_guard()                                 # before anything else is read
import run_sb6 as R6                                    # noqa: E402
import run_sb16 as R16                                  # noqa: E402  (the shared record pieces and ruler identity)
import sb3_train as TR                                  # noqa: E402
import sb4_limits as LM                                 # noqa: E402
import sb6_analysis as AN6                              # noqa: E402
import sb16_analysis as AN16                            # noqa: E402
import sb16_estimate as EST                             # noqa: E402
import sb16_train as CT                                 # noqa: E402
import sb17_analysis as AN                              # noqa: E402
import torch                                            # noqa: E402
from metrix_e2b import train as T                       # noqa: E402
from metrix_e2b.errors import ImplementationFail        # noqa: E402

R4 = R6.R4
REPO = SD.REPO_ROOT
OWNER_REL = "metrix/sandbox/sb17/OWNER_MESSAGE.md"
RESULTS_DIR, SMOKE_DIR, SIM_DIR = HERE / "results", HERE / "smoke", HERE / "smoke_timelimit"
RESULT_JSON, SUMMARY_MD = AN.RESULT_JSON, AN.SUMMARY_MD
SB16_RESULT = SB16_DIR / "results" / AN16.RESULT_JSON
SB16_SMOKE = SB16_DIR / "smoke" / AN16.RESULT_JSON
SEEDS = CT.SEEDS
UNITS = tuple("CONS-%d" % s for s in SEEDS)
CODE_DIRS = (HERE,) + R16.CODE_DIRS                     # run_record's code_sha256: sb17, sb16, sb6, sb4
RECORDS_READ = R6.RECORDS_READ + (AN.SB7_RESULT, SD.E2B_RESULTS / AN.RAG_RECORD) + tuple(
    AN.AN7.AN5.E2B_RUNS / ("%s.json" % n) for n in AN.E2B_SEQ)                                # read only
DONE, CUT, NOT_RUN, ERROR, MEMORY_STOP = R6.DONE, R6.CUT, R6.NOT_RUN, R6.ERROR, R6.MEMORY_STOP
SIM_NOTE = ("SMOKE — CPU smoke run with a simulated GPU clock (every operation advances it by "
            "sb16_estimate.SIM_COSTS['sb17']['%s']); designed check values; not a result")
F = Fraction


def check_plan(contract):
    R16.check_plan(contract)
    if UNITS != EST.ORDER["sb17"]:
        raise ImplementationFail("the unit order differs from sb16_estimate.ORDER['sb17']")
    rule = CT.cons_rule(contract)
    if (rule.coarse, rule.fine, rule.threshold[CT.CONS_NUMBER], rule.stop_level, CT.CONS_S_MAX) != \
            (6, 3, F(2, 5), F(4, 5), 300):
        raise ImplementationFail("CONS's rule is not coarse 6 / every 3 after 0.40 / stop 0.80 / cap 300")
    return True


# ------------------------------------------------------------------------------------------------ SB16's record

def committed_as_is(rel):
    """The working-tree file equals its blob in HEAD and in origin/metrix-e2 (SB16's result committed and pushed)."""
    here = (REPO / rel).read_bytes()
    for ref in ("HEAD", "origin/%s" % R4.BRANCH):
        got = subprocess.run(["git", "-C", str(REPO), "cat-file", "blob", "%s:%s" % (ref, rel)], capture_output=True)
        if got.returncode != 0 or got.stdout != here:
            return False, ref
    return True, None


def code_now():
    """The sha256 of the code SB16 ran, as this run's files have it (the keys of SB16's code_sha256)."""
    now = {"%s/%s" % (q.parent.name, q.name): hashlib.sha256(q.read_bytes()).hexdigest()
           for d in R16.CODE_DIRS for q in sorted(d.glob("*.py")) if not q.name.startswith("test_")}
    now.update(R16.code_sha256_extra())
    return now


def read_sb16(path, smoke, device_name, committed=committed_as_is):
    """SB16's result (read only) with the checks of the module docstring that need no data (the rulers' identity and
    N's state_sha256 are compared in check_sb16_rulers once this run's are known). Returns {"path", "sha256",
    "record"}; raises SystemExit("REFUSED: ...")."""
    path = Path(path).resolve()
    if not path.exists():
        raise SystemExit("REFUSED: SB16's result %s does not exist (run SB16 first)" % R4.shown(path))
    raw = path.read_bytes()
    rec = json.loads(raw.decode("utf-8"))
    if rec.get("label") != SD.SANDBOX_LABEL or "for_sb17" not in rec or "rulers" not in rec:
        raise SystemExit("REFUSED: %s is not an SB16 result" % R4.shown(path))
    if bool(rec.get("smoke")) != bool(smoke):
        raise SystemExit("REFUSED: %s is %s, this run is %s" % (
            R4.shown(path), "a smoke output" if rec.get("smoke") else "an A100 result", "a smoke" if smoke else
            "the A100 run"))
    if not smoke:
        try:
            rel = str(path.relative_to(REPO))
        except ValueError:
            raise SystemExit("REFUSED: %s is outside the repository" % path)
        ok, ref = committed(rel)
        if not ok:
            raise SystemExit("REFUSED: %s is not committed as it is in %s (commit and push SB16's results first)" % (
                rel, ref))
        if (rec.get("device") or {}).get("name") != device_name:
            raise SystemExit("REFUSED: SB16 ran on %r, this machine has %r (the same device full name: "
                             "OWNER_MESSAGE.md C2)" % ((rec.get("device") or {}).get("name"), device_name))
    now = code_now()
    differ = sorted(k for k, v in now.items() if (rec.get("code_sha256") or {}).get(k) != v)
    if differ:
        raise SystemExit("REFUSED: SB16 ran other code than this run's in %s" % ", ".join(differ))
    if AN6._plain(AN16.for_sb17(rec)) != AN6._plain(rec["for_sb17"]):
        raise SystemExit("REFUSED: %s: for_sb17 does not match the record's units" % R4.shown(path))
    return {"path": path, "sha256": hashlib.sha256(raw).hexdigest(), "record": rec}


def check_sb16_rulers(rec16, rulers, n_sha, smoke):
    """C2: SB16's rulers are this run's (every key of run_sb16.ruler_identity) and its N is E2B's N."""
    got, want = AN6._plain(rec16.get("rulers") or {}), AN6._plain(rulers)
    differ = sorted(k for k in set(got) | set(want) if got.get(k) != want.get(k))
    if differ:
        raise SystemExit("REFUSED: SB16's rulers differ from this run's in %s" % ", ".join(differ))
    if not smoke and (rec16.get("n") or {}).get("state_sha256") != n_sha:
        raise SystemExit("REFUSED: SB16's N state_sha256 differs from E2B's N record")
    return True


def sb16_summary(sb16):
    rec = sb16["record"]
    try:
        shown = str(sb16["path"].relative_to(REPO))
    except ValueError:
        shown = str(sb16["path"])
    return {"path": shown, "sha256": sb16["sha256"], "code_commit": rec.get("code_commit"), "host": rec.get("host"),
            "device": rec.get("device"), "end_reason": rec.get("end_reason"), "exit_code": rec.get("exit_code"),
            "gpu_seconds": rec.get("gpu_seconds"), "way": rec.get("direct_way"),
            "seeds": rec["for_sb17"]["seeds"]}


# ------------------------------------------------------------------------------------------------ the unit

def n_start(smoke):
    """a_0 = min(N's Acq1, N's Acq2) (E2B's N DEV record; exact). Smoke: designed (SMOKE_A0)."""
    if smoke:
        return {"a0": SMOKE_A0, "a0_from": "designed (smoke)"}
    rec = json.loads(AN6.N_RECORD.read_text(encoding="utf-8"))
    if rec.get("kind") != "n_dev" or rec.get("mode") != "formal":
        raise SystemExit("REFUSED: %s is not E2B's formal N DEV record" % AN6.rel(AN6.N_RECORD))
    a1, a2 = F(rec["summary"]["acq1"]), F(rec["summary"]["acq2"])
    return {"a0": min(a1, a2), "n_acq1": a1, "n_acq2": a2,
            "a0_from": "min(Acq1, Acq2) of %s" % AN6.rel(AN6.N_RECORD)}


def check_handler(ctx, spec, op, out):
    """CONS's check (A2): whatever the schedule's kind (a 6-step or a 3-step check), BOTH batches are scored (E2B's
    coarse check: sb3_train.acquisition_check with pipeline.check_groups(COARSE)), one timed operation."""
    g = ctx.guard

    def on_check(event):
        s, kind = event["step"], event["check_kind"]
        with op(CT.CHECK_KIND, "%s check at step %d (%s; both batches)" % (out["name"], s, kind)) as t:
            rec = TR.acquisition_check(ctx, spec, dict(event, check_kind=T.COARSE))
        rec["schedule_kind"] = "every %d steps" % (CT.CONS_COARSE if kind == T.COARSE else CT.CONS_FINE)
        rec["check_seconds"] = t["seconds"]
        rec["gpu_seconds"] = g.seconds()
        for k in ("real_seconds", "memory"):
            if k in t:
                rec[k] = t[k]
        ctx.log("%s step %d check (%s): Acq1 %s, Acq2 %s (%.2f s; GPU clock %.0f s)" % (
            out["name"], s, rec["schedule_kind"], rec["acq1"], rec["acq2"], t["seconds"], g.seconds()))
        out["checks"].append(dict(TR.public_check(rec), step=s))
        return rec
    return on_check


def outcome_text(res):
    if res["outcome"] == T.REACHED:
        return "REACHED: s* = %d (a check every 3 steps from step %d)" % (res["s_star"],
                                                                         res["switch_step"] + CT.CONS_FINE)
    if res["outcome"] == T.COARSE_JUMP:
        return "COARSE_JUMP: the 6-step check of step %d had Acq1 >= 4/5 and Acq2 >= 4/5 (stop there)" % \
            res["stop_step"]
    return "NEVER: the cap %d without a check with Acq1 >= 4/5 and Acq2 >= 4/5 (the point is step %d)" % (
        CT.CONS_S_MAX, res["stop_step"])


def unit_seed(ctx, out, seed):
    """Units 1 and 2 (module docstring)."""
    c, g = ctx.contract, ctx.guard
    name = "CONS-%d" % seed
    R6.new_entry(out, name, g)
    spec = CT.cons_spec(c, seed, run=name)
    rule = CT.cons_rule(c)
    start = ctx.shared["start"]
    out.update({"seed": seed, "arm": "CONS", "stage": spec.stage, "parts": [list(p) for p in spec.parts],
                "learning_rate": spec.learning_rate, "weight_decay": spec.weight_decay, "warmup_steps": c.warmup,
                "s_max": spec.steps, "rule": dict(R6.rule_record(rule), reads="min(Acq1, Acq2)",
                                                 threshold=rule.threshold[CT.CONS_NUMBER]),
                "start": dict(start, **{"from": "N"}), "checks": [], "log": [], "outcome": None, "steps_run": 0,
                "s_star": None, "stop_step": None, "switch_step": None, "sentences": CT.sentences(spec.parts, 0),
                "end_check": None, "evaluation": None, "d2prime": None})
    op = LM.operation(g, ctx.memory, out["seconds"], out["memory"])
    holder, progress = {}, {}
    try:
        torch.manual_seed(seed)                         # nothing in the training draws from it (E2B's streams)
        holder["model"] = model = R6.load_n(ctx, op, out)
        sched = CT.cons_schedule(c, start["a0"])
        res = CT.train_f(model, ctx.seqs, spec, c, ctx.mode, ctx.device, sched=sched,
                         on_check=check_handler(ctx, spec, op, out), op=op, step_kind=CT.STEP_KIND["CONS"],
                         log_fn=lambda e: out["log"].append(e), streams_n=len(ctx.seqs["batch1"]), progress=progress)
        out.update({k: res[k] for k in ("outcome", "s_star", "stop_step", "switch_step", "fact_tokens",
                                        "wall_seconds", "trainable", "steps_run")})
        out["step_seconds"] = TR.step_stats(res["log"])
        out["sentences"] = CT.sentences(spec.parts, res["steps_run"])
        last = res["checks"][-1]                        # train_f: the stop step's both-batch check
        out["end_check"] = R6.end_record(last, res["stop_step"], "the stop step's check (both batches; %s)" %
                                         last["schedule_kind"], [T.COARSE])
        out["stop_value"] = CT.cons_value(last)
        out["end_detail"] = outcome_text(res)
        out["parts_done"].append("train")
        ctx.log("%s: %s; end point step %d: Acq1 %s, Acq2 %s; %d sentences" % (
            name, out["end_detail"], out["stop_step"], out["end_check"]["acq1"], out["end_check"]["acq2"],
            out["sentences"]["sentences"]))
        R6.measure(ctx, model, out, op)
        out["status"], out["end"] = DONE, "%s; measured at step %d" % (out["end_detail"], out["stop_step"])
    except LM.TimeLimit as e:
        out["status"], out["end"] = CUT, "time limit: %s" % e
        if "train" not in out["parts_done"]:
            TR.keep_progress(out, progress)
            out["sentences"] = CT.sentences(spec.parts, out["steps_run"])
        raise
    except LM.MemoryLimit as e:
        out["status"], out["end"] = MEMORY_STOP, "memory limit: %s" % e
        raise
    except Exception as e:
        out["status"], out["end"] = ERROR, "%s: %s" % (type(e).__name__, e)
        raise
    finally:
        R6.close_entry(ctx, out, holder)


# ------------------------------------------------------------------------------------------------ smoke designs

SMOKE_A0 = F(1, 5)
SMOKE_DESIGN = {           # designed check values (numerators over 100) per unit and batch, as functions of the step
    "CONS-101": {"batch1": lambda q: 30 if q < 12 else (50 if q == 12 else 85),
                 "batch2": lambda q: 50 if q < 12 else {12: 45, 15: 60}.get(q, 80)},
    "CONS-202": {"batch1": lambda q: 30 if q < 12 else 85, "batch2": lambda q: 30 if q < 12 else 80},
}
SMOKE_PATHS = {
    "CONS-101": "a_0 0.20; 6-step check 6 (Acq1 0.30, Acq2 0.50: min 0.30 < 0.40, only one batch at 0.40: no "
                "switch); 12 (0.50, 0.45: min 0.45 >= 0.40: every 3 steps from 15); 15 (0.85, 0.60: only one batch "
                "at 0.80: no stop); 18 (0.85, 0.80): REACHED s* 18",
    "CONS-202": "a_0 0.20; 6-step check 6 (0.30, 0.30); 12 (0.85, 0.80: both >= 0.80): COARSE_JUMP at 12",
}
SMOKE_EXPECT = {"CONS-101": (T.REACHED, 12, 18, 4), "CONS-202": (T.COARSE_JUMP, None, 12, 2)}   # outcome, switch,
#                                                                                                stop step, checks


def check_smoke_design():
    """The designed paths are the simulated ones of sb16_estimate (SIM_ROWS['sb17']: (switch, stop step))."""
    rows = {u: (sw, st) for u, (_, sw, st, _) in SMOKE_EXPECT.items()}
    if rows != EST.SIM_ROWS["sb17"]:
        raise ImplementationFail("the smoke design differs from sb16_estimate.SIM_ROWS['sb17']")


# ------------------------------------------------------------------------------------------------ main

def main(argv=None):
    ap = argparse.ArgumentParser(prog="run_sb17.py")
    ap.add_argument("--inputs", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--sb16-result", help="SB16's result (default: see the module docstring)")
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--sim-clock", choices=tuple(EST.SIM_COSTS["sb17"]), help="smoke only: the simulated GPU clock")
    a = ap.parse_args(argv)
    st = R6.common_setup(a, OWNER_REL, "SB17", RESULTS_DIR, SMOKE_DIR, SIM_DIR, (RESULT_JSON, SUMMARY_MD), SIM_NOTE)
    check_plan(st["contract"])
    check_smoke_design()
    smoke, sim, note, out_dir = st["smoke"], st["sim"], st["note"], st["out_dir"]
    sb16 = read_sb16(a.sb16_result or (SB16_SMOKE if smoke else SB16_RESULT), smoke, st["device_rec"]["name"])
    rec16 = sb16["record"]
    res = R16.start_record(st, "SB17 (OWNER_MESSAGE.md A2, C, D): CONS = from N one training of 6 batch-1 + 6 "
                               "batch-2 sentences per step to the stop of A2, seeds 101 and 202; its four rulers; "
                               "the verdict against SB16's DIRECT", "SB17", CODE_DIRS, EST.FIRST_ESTIMATE)
    res["sb16"] = sb16_summary(sb16)
    res["sb16"]["same_host"] = rec16.get("host") == socket.gethostname()
    res["notes"] = ["values on DEV, GSM8K train and IFEval only; no TEST file is generated or read (sb4_data TEST "
                    "guard)", "N's reference values (D2', GSM8K, IFEval) are SB4's N (n_reference; the same as "
                    "SB16's); D1 damage against E2B's N DEV units",
                    "every CONS check scores both batches; the schedule reads min(Acq1, Acq2)",
                    "the verdict (OWNER_MESSAGE.md D) is computed by sb17_analysis.verdict from SB16's units "
                    "(DIRECT) and this run's units (CONS); SB16's work directory is not read"]
    load_base, n_sha, n_acq1, n_units, n_src, model_rec = R6.base_loader(st)
    res["model"] = model_rec
    AN.allow_rag_record()                        # the RAG DEV record of the side-by-side table (read only)
    res["records_read"] = R6.records_sha256(RECORDS_READ)
    start = n_start(smoke)
    if smoke:
        n_sha = rec16["n"]["state_sha256"]
        n_units = AN6.n_units_full(rec16["n_reference"])
        n_src = "the smoke model (SB16's smoke: %s)" % res["sb16"]["path"]
        res["n_reference"] = rec16["n_reference"]
    res["n"] = {"state_sha256": n_sha, "source": n_src, "acq1": start.get("n_acq1"), "acq2": start.get("n_acq2")}
    if sim:
        clock = LM.SimClock(EST.SIM_COSTS["sb17"][sim])
        guard = LM.Guard(EST.FIRST_ESTIMATE, "SB17", now=clock.now, sim=clock, watchdog=False)
        res["sim_costs"], res["sim_expected"] = EST.SIM_COSTS["sb17"][sim], EST.SIM_EXPECT["sb17"][sim]
    else:
        guard = LM.Guard(EST.FIRST_ESTIMATE, "SB17")
    memory = LM.Memory(st["device"])
    clock_state = {"stopped": False}

    def write(intervals=None, stopped=False):
        if not (stopped or clock_state["stopped"]):
            res["gpu_seconds"] = guard.seconds()
        clock_state["stopped"] = clock_state["stopped"] or stopped
        res["written_utc"] = R4.utc()
        res["memory_peaks"] = memory.peaks
        res["test_guard_refused"] = list(SD._GUARD["refused"])
        return AN.write_outputs(res, rec16, out_dir, note, intervals)

    ctx = R6.make_context(st, guard, memory, load_base, n_units, n_acq1, n_sha, write)
    if not smoke:
        res["n_reference"] = R6.n_reference_sb4(R6.SB4_RESULT, ctx.d2_items, st["g_rows"], st["i_rows"])
    res["rulers"] = R16.ruler_identity(st, ctx, res["n_reference"])
    check_sb16_rulers(rec16, res["rulers"], n_sha, smoke)
    ctx.shared["start"] = start
    if smoke:
        ctx.designer = R6.designer_of(SMOKE_DESIGN)
        res["smoke_design"] = dict(SMOKE_PATHS, scenario=sim)
    R4.log("SB16's result %s (sha256 %s…; commit %s; device %s): code, rulers and N equal to this run's; DIRECT "
           "seeds: %s" % (res["sb16"]["path"], sb16["sha256"][:16], rec16.get("code_commit"),
                          (rec16.get("device") or {}).get("name"),
                          "; ".join("%s %s (stops %s / %s)" % (s, e.get("status"), e.get("stop1"), e.get("stop2"))
                                    for s, e in rec16["for_sb17"]["seeds"].items())))
    R4.log("CONS: a_0 = %s (%s)" % (start["a0"], start["a0_from"]))
    units = [("CONS-%d" % s, (lambda s_: lambda c, o: unit_seed(c, o, s_))(s)) for s in SEEDS]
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
        R6.finish(res, guard, write, AN.intervals, code, "SB17")
        v = AN.analyze(res, rec16)["verdict"]
        R4.log("verdict: %s%s" % (v["word"], "" if not v["listed"] else " (%s)" % "; ".join(v["listed"])))
        R4.log("written %s and %s (GPU clock stopped at %.0f s)" % (R4.shown(out_dir / RESULT_JSON),
                                                                    R4.shown(out_dir / SUMMARY_MD),
                                                                    res["gpu_seconds"]))
    R4.log("end: %s; GPU clock %.0f s; exit %d" % (res["end_reason"], res["gpu_seconds"], code))
    if "traceback" in res:
        print(res["traceback"], file=sys.stderr, flush=True)
    return code


if __name__ == "__main__":
    sys.exit(main())
