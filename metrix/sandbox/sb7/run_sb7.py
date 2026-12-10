"""SANDBOX：不是证据

SB7 (metrix/sandbox/sb7/OWNER_MESSAGE.md part C2, OWNER_MESSAGE_PATCH.md items 2 and 3; the verdict of part D:
sb7_analysis.py): on the same machine right after SB6, from SB6's result (metrix/sandbox/sb6/results/sb6_result.json,
committed and pushed first; read only) and SB6's work directory (its materials file and stage-1 model files, read
only). One run, GPU time <= 60 minutes, three units in this order (UNITS = sb6_estimate.ORDER["sb7"]):
  1. materials     SB6's materials file (for_sb7.materials.file) exists: it is read (a timed operation) and its
                   sha256 must equal SB6's record (for_sb7.materials.sha256) -- source "SB6's file". It does not
                   exist: N (loaded fresh; its state_sha256 checked) generates the review materials again with SB6's
                   code and plan (run_sb6.make_materials) into <work>/sb7_materials.json, whose sha256 must equal
                   SB6's -- source "regenerated". Not equal (either source): this unit is MATERIALS_MISMATCH and the
                   run stops (every later unit NOT_RUN; the verdict INVALID unless a measured value already fails);
  2. DIET-101      the stage-1 model of seed 101 at SB6's stop step. SB6's model file (for_sb7.seeds.101.checkpoint)
                   exists -- source "checkpoint": its sha256 (a timed operation) must equal SB6's record, then it is
                   loaded (E2B's train.reload_checkpoint: N's architecture, the state dict strict) and its
                   state_sha256 must equal SB6's record; not equal: the seed is CHECKPOINT_MISMATCH and stops (its
                   stage 2 is missing: INVALID unless something fails). It does not exist -- source "replay": from N,
                   DIET stage 1 without checks to SB6's stop step (the same streams, review items and learning rates:
                   nothing depends on the checks). Then one scoring of both batches; its Acq1, Acq2 and every fact's
                   Score must equal SB6's end-point check (measured values); not equal: CHECKPOINT_MISMATCH /
                   REPLAY_MISMATCH, the seed stops. Then DIET stage 2 (sb6_train: a new optimizer and its own warmup;
                   8 batch-2 + 4 batch-1 sentences of E2B F-rep4 + the same 6 review items per step): coarse every 6
                   steps, a check of batch 2 every 3 steps after Acq2 >= 0.20, the first Acq2 >= 0.80 stops, S_max
                   200; a_0 = the Acq2 of that scoring (a_0 >= 0.80: 0 steps, the end is the stage-1 model). At the
                   stop (REACHED: s*; COARSE_JUMP: that coarse step; NEVER: step 200, one scoring of both batches)
                   the model is measured as in SB6 (run_sb6.measure: E2B's full DEV evaluation, D2' method 4, GSM8K
                   200, IFEval 150);
  3. DIET-202      the same, seed 202.
A seed whose SB6 stage 1 did not end its training (CUT, NOT_RUN, ...) has no stop step: its unit is NOT_RUN.
Limits as SB6 (sb4_limits.Guard with sb6_estimate.FIRST_ESTIMATE; 55-minute rule before each unit, the 60-minute rule
before each operation, watchdog at 62 minutes, memory 0.80). The results and the verdict are written after every unit;
the first line of sb7_result.json and of sb7_summary.md gives the verdict word (sb7_analysis). DEV and TRAIN-side
sources only; no TEST file is generated or read (sb4_data's TEST guard, installed first).

  python metrix/sandbox/sb7/run_sb7.py --inputs DIR --work DIR                            the A100 run (CUDA only)
  python metrix/sandbox/sb7/run_sb7.py --inputs DIR --work DIR --smoke                    CPU smoke
  python metrix/sandbox/sb7/run_sb7.py --inputs DIR --work DIR --smoke --sim-clock hard   CPU smoke, simulated clock
  python metrix/sandbox/sb7/run_sb7.py --inputs DIR --work DIR --smoke --sim-clock soft   (60-min / 55-min rule)

--inputs: as run_sb6.py (SB6's input directory); --work: a directory of SB7's own outside the repository
(RUN_ON_A100.md: $WORK/sb7). --sb6-result: SB6's result (default: A100
metrix/sandbox/sb6/results/sb6_result.json, which must be committed and pushed as it is; smoke
metrix/sandbox/sb6/smoke/sb6_result.json). The A100 run refuses an SB6 result that is a smoke output, comes from
another device type, or whose plan of the materials differs from this run's.
Smoke: SB6's smoke result (its smoke model, materials, stop steps); designed check values (SMOKE_DESIGN: the stage-2
start values and checks); outputs smoke/, smoke_timelimit/<hard|soft>/ (A100: results/, refused if it exists).
Exit: 0 complete or ended by the rules; 3 memory rule; 4 watchdog; 1 any other stop.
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
SB6_DIR = HERE.parent / "sb6"
for _p in (HERE, SB6_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import sb6_data as SDD                                  # noqa: E402  (puts sb4, sb3 and metrix/e2b/src on sys.path)
SD = SDD.SD
SD.install_test_guard()                                 # before anything else is read
import run_sb6 as R6                                    # noqa: E402
import sb3_train as TR                                  # noqa: E402
import sb4_limits as LM                                 # noqa: E402
import sb6_analysis as AN6                              # noqa: E402
import sb6_estimate as EST                              # noqa: E402
import sb6_train as DT                                  # noqa: E402
import sb7_analysis as AN                               # noqa: E402
import torch                                            # noqa: E402
from metrix_e2b import train as T                       # noqa: E402
from metrix_e2b.errors import ImplementationFail        # noqa: E402

R4 = R6.R4
REPO = SD.REPO_ROOT
OWNER_REL = "metrix/sandbox/sb7/OWNER_MESSAGE.md"
RESULTS_DIR, SMOKE_DIR, SIM_DIR = HERE / "results", HERE / "smoke", HERE / "smoke_timelimit"
RESULT_JSON, SUMMARY_MD = AN.RESULT_JSON, AN.SUMMARY_MD
SB6_RESULT = SB6_DIR / "results" / "sb6_result.json"
SB6_SMOKE = SB6_DIR / "smoke" / "sb6_result.json"
MATERIALS_FILE = "sb7_materials.json"
RECORDS_READ = R6.RECORDS_READ + tuple(AN.AN5.E2B_RUNS / ("%s.json" % n) for n in AN.E2B_REP4)   # read only
SEEDS = R6.SEEDS
UNITS = ("materials",) + tuple("DIET-%d" % s for s in SEEDS)
MATERIALS_MISMATCH, REPLAY_MISMATCH, CHECKPOINT_MISMATCH = (AN.MATERIALS_MISMATCH, AN.REPLAY_MISMATCH,
                                                           AN.CHECKPOINT_MISMATCH)
FROM_FILE, REGENERATED = AN.FROM_FILE, AN.REGENERATED       # the materials' source
CHECKPOINT, REPLAY = AN.CHECKPOINT, AN.REPLAY               # the stage-1 model's source
DONE, CUT, NOT_RUN, ERROR, MEMORY_STOP = R6.DONE, R6.CUT, R6.NOT_RUN, R6.ERROR, R6.MEMORY_STOP
ZERO_STEPS = TR.ZERO_STEPS
SIM_NOTE = ("SMOKE — CPU smoke run with a simulated GPU clock (every operation advances it by "
            "sb6_estimate.SIM_COSTS['sb7']['%s']); designed check values; not a result")
F = Fraction


def check_plan(contract):
    R6.check_plan(contract)
    if UNITS != EST.ORDER["sb7"]:
        raise ImplementationFail("the unit order differs from sb6_estimate.ORDER['sb7']")
    rule = DT.check_rule(contract, 2)
    if (rule.coarse, rule.fine, rule.threshold[2], rule.stop_level, DT.S_MAX[2]) != (6, 3, F(1, 5), F(4, 5), 200):
        raise ImplementationFail("stage 2's rule is not coarse 6 / every 3 after 0.20 / stop 0.80 / S_max 200")
    return True


# ------------------------------------------------------------------------------------------------ SB6's record

def committed_as_is(rel):
    """The working-tree file equals its blob in HEAD and in origin/metrix-e2 (SB6's result committed and pushed)."""
    here = (REPO / rel).read_bytes()
    for ref in ("HEAD", "origin/%s" % R4.BRANCH):
        got = subprocess.run(["git", "-C", str(REPO), "cat-file", "blob", "%s:%s" % (ref, rel)], capture_output=True)
        if got.returncode != 0 or got.stdout != here:
            return False, ref
    return True, None


def read_sb6(path, smoke, plan, device_name):
    """SB6's result (read only) with the checks of the module docstring. Returns {"path", "sha256", "record"}."""
    path = Path(path).resolve()
    if not path.exists():
        raise SystemExit("REFUSED: SB6's result %s does not exist (run SB6 first)" % R4.shown(path))
    raw = path.read_bytes()
    rec = json.loads(raw.decode("utf-8"))
    if rec.get("label") != SD.SANDBOX_LABEL or "for_sb7" not in rec:
        raise SystemExit("REFUSED: %s is not an SB6 result" % R4.shown(path))
    if bool(rec.get("smoke")) != bool(smoke):
        raise SystemExit("REFUSED: %s is %s, this run is %s" % (
            R4.shown(path), "a smoke output" if rec.get("smoke") else "an A100 result", "a smoke" if smoke else
            "the A100 run"))
    if not smoke:
        try:
            rel = str(path.relative_to(REPO))
        except ValueError:
            raise SystemExit("REFUSED: %s is outside the repository" % path)
        ok, ref = committed_as_is(rel)
        if not ok:
            raise SystemExit("REFUSED: %s is not committed as it is in %s (commit and push SB6's results first)" % (
                rel, ref))
        if (rec.get("device") or {}).get("name") != device_name:
            raise SystemExit("REFUSED: SB6 ran on %r, this machine has %r (the same machine: OWNER_MESSAGE.md C)" % (
                (rec.get("device") or {}).get("name"), device_name))
    now = {"%s/%s" % (q.parent.name, q.name): hashlib.sha256(q.read_bytes()).hexdigest()
           for d in (SB6_DIR, R6.SB4_DIR) for q in sorted(d.glob("*.py")) if not q.name.startswith("test_")}
    differ = sorted(k for k, v in now.items() if (rec.get("code_sha256") or {}).get(k) != v)
    if differ:
        raise SystemExit("REFUSED: SB6 ran other code than this run's in %s" % ", ".join(differ))
    f7 = rec["for_sb7"]
    if f7.get("smoke") != rec.get("smoke"):
        raise SystemExit("REFUSED: %s: for_sb7 does not match the record" % R4.shown(path))
    want = {"sources": plan["sources"], "generation": plan["generation"], "per_step": plan["per_step"],
            "order_purposes": plan["order_purposes"], "order_seed": plan["order_seed"]}
    got = {k: f7["materials_plan"].get(k) for k in want}
    if R4.plain(got) != R4.plain(want):
        diff = sorted(k for k in want if R4.plain(got[k]) != R4.plain(want[k]))
        raise SystemExit("REFUSED: the plan of the materials differs from SB6's in %s" % ", ".join(diff))
    return {"path": path, "sha256": hashlib.sha256(raw).hexdigest(), "record": rec}


def sb6_summary(sb6):
    rec, f7 = sb6["record"], sb6["record"]["for_sb7"]
    try:
        shown = str(sb6["path"].relative_to(REPO))
    except ValueError:
        shown = str(sb6["path"])
    return {"path": shown, "sha256": sb6["sha256"], "code_commit": rec.get("code_commit"),
            "host": rec.get("host"), "device": rec.get("device"), "end_reason": rec.get("end_reason"),
            "gpu_seconds": rec.get("gpu_seconds"), "materials": f7["materials"],
            "seeds": {s: {k: v for k, v in e.items() if k != "end_check"} for s, e in f7["seeds"].items()}}


# ------------------------------------------------------------------------------------------------ units

def materials_from_file(ctx, out, op, path):
    """SB6's materials file (OWNER_MESSAGE_PATCH.md item 2): its bytes and sha256 (one timed operation), the record
    parsed only after the sha256. Returns (data, sha256, record or None)."""
    with op("read_materials", "materials: read %s" % path):
        data = Path(path).read_bytes()
        sha = hashlib.sha256(data).hexdigest()
        rec = SDD.parse_materials(data, path) if sha == ctx.shared["sb6"]["for_sb7"]["materials"]["sha256"] else None
    return data, sha, rec


def unit_materials(ctx, out):
    """Unit 1 (module docstring)."""
    g = ctx.guard
    R6.new_entry(out, "materials", g)
    op = LM.operation(g, ctx.memory, out["seconds"], out["memory"])
    want = ctx.shared["sb6"]["for_sb7"]["materials"]
    try:
        if want.get("status") != DONE or not want.get("sha256"):
            raise R6.StopRun("SB6's materials are %s: nothing to compare (INVALID)" % want.get("status"))
        f6 = want.get("file")
        out["sb6_file"] = {"path": f6, "exists": bool(f6) and Path(f6).is_file()}
        if out["sb6_file"]["exists"]:
            out["source"] = FROM_FILE
            data, sha, rec = materials_from_file(ctx, out, op, f6)
            path = Path(f6)
        else:
            out["source"] = REGENERATED
            torch.manual_seed(SDD.SEED)
            data, sha, rec = R6.make_materials(ctx, out, op)
            path = ctx.materials["path"]
            R6.write_materials(path, data)
        R4.log("materials: source %s (%s)" % (out["source"], path))
        out["materials"] = {"file": str(path), "sha256": sha, "bytes": len(data)}
        if rec is not None:
            out["materials"] = R6.materials_summary(data, sha, rec, path)
        pools = SDD.pool_sha256(rec) if rec is not None else {}
        out["sb6_materials"] = {"sha256": want["sha256"], "equal": sha == want["sha256"],
                                "pools_equal": {p: pools[p] == (want.get("pool_sha256") or {}).get(p)
                                                for p in pools}}
        if sha != want["sha256"]:
            out["status"] = MATERIALS_MISMATCH
            out["end"] = "the %s materials have sha256 %s, SB6's %s%s" % (
                "read" if out["source"] == FROM_FILE else "regenerated", sha, want["sha256"],
                "" if not pools else " (pools equal: %s)" % out["sb6_materials"]["pools_equal"])
            raise R6.StopRun("INVALID: %s" % out["end"])
        R6.set_review(ctx, rec)
        out["status"], out["end"] = DONE, "materials (%s) equal to SB6's (sha256 %s)" % (out["source"], sha)
        R4.log("materials: %s" % out["end"])
    except R6.StopRun:
        if out["status"] is None:
            out["status"], out["end"] = NOT_RUN, "SB6's materials are missing"
        raise
    except LM.TimeLimit as e:
        out["status"], out["end"] = CUT, "time limit: %s" % e
        raise
    except LM.MemoryLimit as e:
        out["status"], out["end"] = MEMORY_STOP, "memory limit: %s" % e
        raise
    except Exception as e:
        out["status"], out["end"] = ERROR, "%s: %s" % (type(e).__name__, e)
        raise
    finally:
        R6.close_entry(ctx, out, {})


def fractions_of(scores):
    return {f: F(v) for f, v in scores.items()}


def replay_compare(end, want):
    """SB7's scoring of both batches after the replay against SB6's end-point check: the measured Acq1, Acq2 and every
    fact's Score. Returns the comparison record (equal: all equal)."""
    got_a, want_a = R6.measured_values(end), R6.measured_values(want)
    got_s, want_s = fractions_of(end["scores"]), fractions_of(want["scores"])
    differ = sorted(f for f in set(got_s) | set(want_s) if got_s.get(f) != want_s.get(f))
    out = {"step": end["step"], "sb6_step": want["step"], "acq1": got_a[0], "acq2": got_a[1],
           "sb6_acq1": F(want_a[0]), "sb6_acq2": F(want_a[1]), "facts": len(got_s), "differing_facts": differ}
    out["equal"] = (end["step"] == want["step"] and F(got_a[0]) == F(want_a[0]) and F(got_a[1]) == F(want_a[1])
                    and not differ)
    return out


def load_stage1(ctx, op, out, ck):
    """OWNER_MESSAGE_PATCH.md item 3: SB6's stage-1 model from its file. The file's sha256 (a timed operation) must
    equal SB6's record; then the model is loaded (E2B's train.reload_checkpoint: a fresh N from load_base, the state
    dict loaded strict; a timed operation) and its state_sha256 must equal SB6's record. Returns (model or None if a
    hash differs, the record)."""
    path = ck["path"]
    rec = {"path": path, "sb6_sha256": ck.get("sha256"), "sb6_state_sha256": ck.get("state_sha256"),
           "sb6_bytes": ck.get("bytes"), "bytes": Path(path).stat().st_size, "sha256": None, "state_sha256": None}
    with op("hash_file", "%s: sha256 of %s" % (out["name"], path)) as t:
        rec["sha256"] = R6.file_sha256(path)
    rec["hash_seconds"] = t["seconds"]
    rec["sha256_equal"] = rec["sha256"] == ck.get("sha256")
    if not rec["sha256_equal"]:
        return None, rec
    with op("reload", "%s: load the stage-1 model %s" % (out["name"], path)) as t:
        model, sha = T.reload_checkpoint(path, ctx.load_base)
        T._sync(ctx.device)
    rec["reload_seconds"] = t["seconds"]
    rec["state_sha256"] = sha
    rec["state_sha256_equal"] = sha == ck.get("state_sha256")
    if not rec["state_sha256_equal"]:
        del model
        return None, rec
    return model, rec


def replay_stage1(ctx, op, out, spec1, stop1, progress, holder):
    """Without SB6's model file: from N, DIET stage 1 without checks to SB6's stop step (module docstring); the record
    in out["stage1"]["replay"]. Returns the model (also in holder)."""
    rec = {"steps": stop1, "parts": [list(p) for p in spec1.parts], "log": [], "steps_run": 0}
    out["stage1"]["replay"] = rec
    holder["model"] = model = R6.load_n(ctx, op, out)
    res1 = DT.train_stage_diet(model, ctx.seqs, spec1, ctx.contract, ctx.mode, ctx.device, None, None,
                               review=ctx.review, checks=False, op=op, log_fn=lambda e: rec["log"].append(e),
                               streams_n=len(ctx.seqs["batch1"]), progress=progress)
    rec["steps_run"] = res1["steps_run"]
    rec["step_seconds"] = TR.step_stats(res1["log"])
    if res1["steps_run"] != stop1 or res1["outcome"] is not None:
        raise ImplementationFail("%s: the replay ran %d steps (outcome %r), SB6's stop is step %d" % (
            out["name"], res1["steps_run"], res1["outcome"], stop1))
    return model


def unit_seed(ctx, out, seed):
    """Units 2 and 3 (module docstring)."""
    c, g = ctx.contract, ctx.guard
    name = "DIET-%d" % seed
    R6.new_entry(out, name, g)
    s6 = ctx.shared["sb6"]["for_sb7"]["seeds"].get(str(seed)) or {}
    if ctx.review is None:
        out["status"], out["end"] = NOT_RUN, "no review materials (the materials unit did not finish)"
        return
    if not s6.get("trained_to_stop") or s6.get("stop_step") is None or s6.get("end_check") is None:
        out["status"], out["end"] = NOT_RUN, "SB6's DIET-s1-%d is %s without a finished stage 1: no stop step" % (
            seed, s6.get("status"))
        return
    stop1 = s6["stop_step"]
    spec1 = DT.stage_spec(c, 1, seed, run="DIET-s1-%d" % seed, steps=stop1)
    spec2 = DT.stage_spec(c, 2, seed, run="DIET-s2-%d" % seed)
    rule2 = DT.check_rule(c, 2)
    ck = s6.get("checkpoint") or {}
    source = CHECKPOINT if ck.get("path") and Path(ck["path"]).is_file() else REPLAY
    out.update({"seed": seed, "number": 2, "stage": spec2.stage, "parts": [list(p) for p in spec2.parts],
                "learning_rate": spec2.learning_rate, "weight_decay": spec2.weight_decay, "warmup_steps": c.warmup,
                "s_max": spec2.steps, "target": spec2.target, "rule": R6.rule_record(rule2),
                "review_per_step": dict(SDD.PER_STEP), "extra_weight": DT.EXTRA_WEIGHT,
                "stage1": {"source": source, "sb6_unit": s6.get("name"), "sb6_outcome": s6.get("outcome"),
                           "step": stop1, "sb6_checkpoint": ck.get("path"), "checkpoint": None, "replay": None,
                           "end_check": None, "compare": None},
                "start": None, "checks": [], "log": [], "outcome": None, "steps_run": 0, "s_star": None,
                "stop_step": None, "switch_step": None, "end_check": None, "evaluation": None, "d2prime": None})
    op = LM.operation(g, ctx.memory, out["seconds"], out["memory"])
    holder, progress = {}, {"replay": {}, "stage2": {}}
    st1 = out["stage1"]
    try:
        torch.manual_seed(seed)                         # nothing in the training draws from it (E2B's streams)
        if source == CHECKPOINT:
            model, st1["checkpoint"] = load_stage1(ctx, op, out, ck)
            if model is None:
                crec = st1["checkpoint"]
                out["status"] = CHECKPOINT_MISMATCH
                out["end"] = "SB6's stage-1 model file %s: %s differs from SB6's record: the seed stops (INVALID)" % (
                    ck["path"], "the file's sha256" if not crec["sha256_equal"] else "the loaded state_sha256")
                return
            holder["model"] = model
        else:
            model = replay_stage1(ctx, op, out, spec1, stop1, progress["replay"], holder)
        rec = R6.score_both(ctx, spec1, model, stop1, op, out)
        end1 = R6.end_record(rec, stop1, "stage-1 model (%s): scoring of both batches" % source, [T.COARSE])
        st1["end_check"] = end1
        st1["compare"] = cmp = replay_compare(end1, s6["end_check"])
        out["parts_done"].append("stage1")
        ctx.log("%s: stage-1 model at step %d (%s): Acq1 %s, Acq2 %s (SB6: %s, %s); %d facts, %d differ: %s" % (
            name, stop1, source, cmp["acq1"], cmp["acq2"], cmp["sb6_acq1"], cmp["sb6_acq2"], cmp["facts"],
            len(cmp["differing_facts"]), "EQUAL" if cmp["equal"] else "NOT EQUAL"))
        if not cmp["equal"]:
            out["status"] = CHECKPOINT_MISMATCH if source == CHECKPOINT else REPLAY_MISMATCH
            out["end"] = "the stage-1 model's scoring (%s) differs from SB6's end-point check: the seed stops " \
                         "(INVALID)" % source
            return
        a0 = end1["acq2"]
        out["start"] = {"from": "the stage-1 model (step %d; %s)" % (stop1, source), "a0": a0,
                        "a0_from": "the Acq2 of the stage-1 model's scoring" + (" (designed: smoke)" if
                                                                               "acq2_measured" in end1 else "")}
        model.train()
        if a0 >= rule2.stop_level:
            # E2B protocol 6.3 item 5: 0 steps; the end is the stage-1 model
            out.update(outcome=ZERO_STEPS, s_star=0, stop_step=0, steps_run=0, stop_value=a0,
                       end_check=dict(end1, step=0, note="the stage-1 model's"),
                       end_detail="a_0 = %s >= 4/5: 0 steps" % a0)
        else:
            R6.train_with_checks(ctx, spec2, model, a0, rule2, op, out, progress["stage2"])
        out["parts_done"].append("train")
        ctx.log("%s: stage 2 %s; end point step %d: Acq1 %s, Acq2 %s" % (
            name, out["end_detail"], out["stop_step"], out["end_check"]["acq1"], out["end_check"]["acq2"]))
        R6.measure(ctx, model, out, op)
        out["status"], out["end"] = DONE, "%s; measured at stage-2 step %d" % (out["end_detail"], out["stop_step"])
    except LM.TimeLimit as e:
        out["status"], out["end"] = CUT, "time limit: %s" % e
        if "stage1" not in out["parts_done"]:
            if st1["replay"] is not None:
                st1["replay"]["steps_run"] = progress["replay"].get("trained", 0)
        elif "train" not in out["parts_done"]:
            TR.keep_progress(out, progress["stage2"])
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

SMOKE_DESIGN = {           # designed check values (numerators over 100) per check run and batch, as functions of q
    "DIET-s1-101": {"batch1": lambda q: 80, "batch2": lambda q: 10},
    "DIET-s1-202": {"batch1": lambda q: 85, "batch2": lambda q: 25},
    "DIET-s2-101": {"batch2": lambda q: 10 if q < 6 else {6: 28, 9: 50, 12: 60}.get(q, 80), "batch1": lambda q: 85},
    "DIET-s2-202": {"batch2": lambda q: 50 if q < 6 else 80, "batch1": lambda q: 85},
}
SMOKE_PATHS = {
    "DIET-101": "the stage-1 model at SB6's stop step (SB6's file, else replay); a_0 (Acq2 of its scoring) 0.10; "
                "coarse 6 (0.28 >= 0.20: every 3 steps from 9); 9 (0.50), 12 (0.60), 15 (0.80): REACHED s* 15; "
                "batch 1 scored at 15 (0.85)",
    "DIET-202": "the stage-1 model at SB6's stop step (SB6's file, else replay); a_0 0.25 >= 0.20: every 3 steps "
                "from step 3; 3 (0.50), 6 (0.80): REACHED s* 6; batch 1 scored at 6 (0.85)",
}


def sim_design(rows):
    """Designed values of a simulated-clock smoke from {unit: (SB6's stop step, switch, s*)} (sb6_estimate.SIM_ROWS):
    a_0 0.10; Acq2 0.10 before the switch, 0.50 from it, 0.80 at s*; batch 1 0.85."""
    design = {}
    for unit, (_, sw, ss) in rows.items():
        seed = int(unit.rsplit("-", 1)[1])
        design["DIET-s1-%d" % seed] = {"batch1": lambda q: 80, "batch2": lambda q: 10}
        design["DIET-s2-%d" % seed] = {"batch2": (lambda sw_, ss_: lambda q: 10 if q < sw_ else (
            80 if q >= ss_ else 50))(sw, ss), "batch1": lambda q: 85}
    return design


# ------------------------------------------------------------------------------------------------ main

def main(argv=None):
    ap = argparse.ArgumentParser(prog="run_sb7.py")
    ap.add_argument("--inputs", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--sb6-result", help="SB6's result (default: see the module docstring)")
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--sim-clock", choices=tuple(EST.SIM_COSTS["sb7"]), help="smoke only: the simulated GPU clock")
    a = ap.parse_args(argv)
    st = R6.common_setup(a, OWNER_REL, "SB7", RESULTS_DIR, SMOKE_DIR, SIM_DIR, (RESULT_JSON, SUMMARY_MD), SIM_NOTE)
    st["materials_file"] = MATERIALS_FILE
    check_plan(st["contract"])
    smoke, sim, note, out_dir = st["smoke"], st["sim"], st["note"], st["out_dir"]
    res = R6.run_record(st, "SB7 (OWNER_MESSAGE.md C2, D; OWNER_MESSAGE_PATCH.md items 2, 3): SB6's materials, "
                            "SB6's stage-1 models, DIET stage 2, seeds 101 and 202; the verdict", "SB7",
                        (HERE, SB6_DIR, R6.SB4_DIR))
    plan = res["materials_plan"]
    sb6 = read_sb6(a.sb6_result or (SB6_SMOKE if smoke else SB6_RESULT), smoke, plan, st["device_rec"]["name"])
    rec6 = sb6["record"]
    res["sb6"] = sb6_summary(sb6)
    res["sb6"]["same_host"] = rec6.get("host") == socket.gethostname()
    res["notes"] = ["values on DEV, GSM8K train and IFEval only; no TEST file is generated or read (sb4_data TEST "
                    "guard)", "the materials: SB6's file if it exists (units[0].source), else regenerated outside the "
                    "repository; their sha256 is compared with SB6's (OWNER_MESSAGE_PATCH.md item 2)",
                    "the stage-1 models: SB6's files if they exist (units[i].stage1.source; file sha256 and "
                    "state_sha256 compared with SB6's), else replayed (OWNER_MESSAGE_PATCH.md item 3); SB7 writes no "
                    "model file",
                    "N's reference values are SB6's n_reference (SB4's N); D1 damage against E2B's N DEV units",
                    "the verdict (OWNER_MESSAGE.md D) is computed by sb7_analysis.verdict from SB6's stage-1 "
                    "models and SB7's stage-2 models"]
    load_base, n_sha, _, n_units, n_src, model_rec = R6.base_loader(st)
    res["model"] = model_rec
    res["records_read"] = R6.records_sha256(RECORDS_READ)
    if smoke:
        n_sha = rec6["n"]["state_sha256"]
        n_units = AN6.n_units_full(rec6["n_reference"])
        n_src = "the smoke model (SB6's smoke: %s)" % res["sb6"]["path"]
    elif rec6["n"]["state_sha256"] != n_sha:
        raise SystemExit("REFUSED: SB6's N state_sha256 differs from E2B's N record")
    res["n"] = {"state_sha256": n_sha, "source": n_src}
    res["n_reference"] = rec6["n_reference"]
    if sim:
        clock = LM.SimClock(EST.SIM_COSTS["sb7"][sim])
        guard = LM.Guard(EST.FIRST_ESTIMATE, "SB7", now=clock.now, sim=clock, watchdog=False)
        res["sim_costs"], res["sim_expected"] = EST.SIM_COSTS["sb7"][sim], EST.SIM_EXPECT["sb7"][sim]
    else:
        guard = LM.Guard(EST.FIRST_ESTIMATE, "SB7")
    memory = LM.Memory(st["device"])
    clock_state = {"stopped": False}

    def write(intervals=None, stopped=False):
        if not (stopped or clock_state["stopped"]):
            res["gpu_seconds"] = guard.seconds()
        clock_state["stopped"] = clock_state["stopped"] or stopped
        res["written_utc"] = R4.utc()
        res["memory_peaks"] = memory.peaks
        res["test_guard_refused"] = list(SD._GUARD["refused"])
        return AN.write_outputs(res, rec6, out_dir, note, intervals)

    ctx = R6.make_context(st, guard, memory, load_base, n_units, None, n_sha, write)
    ctx.shared["sb6"] = rec6
    if smoke:
        if sim:
            rows = EST.sim_rows("sb7", sim)
            ctx.designer = R6.designer_of(sim_design(rows))
            res["smoke_design"] = {"scenario": sim, "units (SB6's stop step, switch, s*)": rows}
        else:
            ctx.designer = R6.designer_of(SMOKE_DESIGN)
            res["smoke_design"] = SMOKE_PATHS
    R4.log("SB6's result %s (sha256 %s…): materials sha256 %s…; stop steps %s; model files %s" % (
        res["sb6"]["path"], sb6["sha256"][:16], (rec6["for_sb7"]["materials"].get("sha256") or "—")[:16],
        {s: e.get("stop_step") for s, e in rec6["for_sb7"]["seeds"].items()},
        {s: (e.get("checkpoint") or {}).get("path") for s, e in rec6["for_sb7"]["seeds"].items()}))
    units = [("materials", unit_materials)] + [("DIET-%d" % s, (lambda s_: lambda c, o: unit_seed(c, o, s_))(s))
                                               for s in SEEDS]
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
        R6.finish(res, guard, write, lambda r: AN.intervals(r), code, "SB7")
        an = AN.analyze(res, rec6)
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
