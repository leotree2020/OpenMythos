"""SANDBOX：不是证据

SKEL-2 (metrix/skeleton/OWNER_MESSAGE_2.md parts A, B; the difference as OWNER_MESSAGE_2_RULING.md defines it): the
weights DIRECT trains (full parameters; E2B's F-rep4 as SB16 replays it) minus N's, as a file that is hung on N and
taken off again bit for bit (skel_delta.py: the int32 difference of the bit patterns). One run, GPU time <= 60
minutes, the units in this order (UNITS):
  1. DELTA-101   (i)    N is loaded fresh (at the run's first load its state_sha256 is checked against E2B's N
                        record) and trained by SB16's own replay (run_sb16.replay: sb16_train.direct_specs / train_f,
                        no checks) to the stop steps SB16 recorded for the seed; one scoring of both batches (E2B's
                        coarse check); its Acq1, Acq2 and every fact's Score must equal SB16's end-point scoring of
                        DIRECT-<seed>. Not equal: the unit is REPLAY_MISMATCH and stops (B1);
                 (ii)   the trained model's state_sha256 (recorded; beside it whether it is SB16's replayed one);
                        a second N is loaded, its state_sha256 computed (it must be N's record) and the difference
                        made (DeltaModule.between); the second N is dropped;
                 (iii)  the difference is saved to <work>/modules/<run start>/DELTA-<seed>.pt (shell: kind
                        "delta_bits", N's state_sha256, the trained state_sha256, the training data hashes) and the
                        file's sha256 and bytes recorded;
                 (iv)   the difference is taken off the trained model in place; state_sha256 must be N's;
                 (v)    the in-memory difference is dropped and the file opened by the one entry of the modes
                        (skel_modes.open_mode("module", module_file=...): the file's kind picks the loader; N's
                        state_sha256 is computed again and compared with the file's; hung on); state_sha256 must be
                        the trained one of (ii) and the file read the file saved;
                 (vi)   hung on: E2B's full DEV evaluation (skel_modes.part_evaluation, the evaluation code of the
                        three modes); Acq1, Acq2 and every fact's Score must equal SB16's full DEV evaluation of
                        DIRECT-<seed> (recorded beside: whether every evaluation unit -- QA, D1, D2 -- is equal);
                 (vii)  the session is closed (the difference taken off); state_sha256 must again be N's.
                 A check that does not hold: the unit is CHECK_FAILED and stops there. The four rulers are not
                 measured again: SB16's values of the same model are quoted in the summary;
  2. DELTA-202   the same, seed 202;
  3. MODES       as SKEL-1 (run_skel.unit_modes; report only): N loaded fresh; mode=base and mode=rag opened by the
                 same entry, the DEV-QA part of the same evaluation code; Acq1, Acq2, the unread accuracy and every
                 fact's Score against E2B's N DEV record (base) and E2B's RAG DEV record (rag).
The verdict (B3) is skel2_analysis.verdict: DELTA_OK / DELTA_FAIL / INVALID.

What is read of SB16 (metrix/sandbox/sb16/results/sb16_result.json, read only, as committed; run_skel.read_sb16:
label, committed as it is, the code SB16 ran is this checkout's, for_sb17 consistent; check_sb16_rulers; SB16's device
full name is recorded beside this run's, not refused): per seed the two stop steps, the end-point scoring (Acq1,
Acq2, the Scores), the replayed state_sha256 and the full DEV evaluation (summary and units). A seed that SB16 did
not finish with an equal replay: the run refuses to start.

Limits (sb4_limits.Guard with skel2_estimate.FIRST_ESTIMATE; metrix/CLAUDE.md 11 b): the GPU clock starts right
before the first model load; a unit that would start at 55 minutes or later is NOT_RUN; no operation starts that
would end after 60 minutes by 1.5 x the largest time of its kind so far (the first estimates before that); the unit
in progress is then CUT (what it finished stays) and the later ones NOT_RUN; watchdog at 62 minutes (exit 4); memory
above 0.80 of the device: exit 3. The results are written after every unit. DEV and TRAIN-side sources only; no TEST
file is generated or read (sb4_data's TEST guard, installed first). Disk: the A100 run refuses to start unless --work
has 2 x E2B's checkpoint size + 1 GB free (two difference files).

  python metrix/skeleton/run_skel2.py --inputs DIR --work DIR             the A100 run (CUDA only)
  python metrix/skeleton/run_skel2.py --inputs DIR --work DIR --smoke     CPU smoke (random small model)

--inputs, --work: as run_skel.py. Smoke: the random smoke model and SB3's synthetic data; SB16's committed smoke
result is the reference (its designed stop steps 9 + 7 and 8 + 6, its measured scoring and evaluation).
Outputs (each starts with "SANDBOX：不是证据"): metrix/skeleton/results/2/skel2_result.json and skel2_summary.md (A100;
refused if either exists), smoke/2/.
Exit: 0 complete or ended by the time rules; 3 memory rule; 4 watchdog; 1 any other stop.
"""
import argparse
import gc
import shutil
import socket
import sys
import traceback
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
SANDBOX = HERE.parent / "sandbox"
for _p in (HERE, SANDBOX / "sb17", SANDBOX / "sb16", SANDBOX / "sb6"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import sb6_data as SDD                                  # noqa: E402  (puts sb4, sb3 and metrix/e2b/src on sys.path)
SD = SDD.SD
SD.install_test_guard()                                 # before anything else is read
import run_sb6 as R6                                    # noqa: E402  (shared setup, context, checks, units)
import run_sb16 as R16                                  # noqa: E402  (DIRECT's replay; the record pieces)
import run_sb17 as R17                                  # noqa: E402  (the checks of SB16's result)
import run_skel as RS1                                  # noqa: E402  (SKEL-1: read_sb16, the MODES unit, references)
import sb4_limits as LM                                 # noqa: E402
import sb6_analysis as AN6                              # noqa: E402
import sb16_analysis as AN16                            # noqa: E402
import sb16_train as CT                                 # noqa: E402
import sb17_analysis as AN17                            # noqa: E402
import skel2_analysis as AN                             # noqa: E402
import skel2_estimate as EST                            # noqa: E402
import skel_delta as DL                                 # noqa: E402
import skel_modes as MO                                 # noqa: E402
import skel_module as SM                                # noqa: E402
import torch                                            # noqa: E402
from metrix_e2b import data as D                        # noqa: E402
from metrix_e2b import pipeline as P                    # noqa: E402
from metrix_e2b import train as T                       # noqa: E402
from metrix_e2b.errors import ImplementationFail        # noqa: E402

R4 = R6.R4
REPO = SD.REPO_ROOT
OWNER_REL = "metrix/skeleton/OWNER_MESSAGE_2.md"
RULING_REL = "metrix/skeleton/OWNER_MESSAGE_2_RULING.md"
LABEL = "SKEL-2"
RESULTS_DIR, SMOKE_DIR = HERE / "results" / "2", HERE / "smoke" / "2"
RESULT_JSON, SUMMARY_MD = AN.RESULT_JSON, AN.SUMMARY_MD
SEEDS = CT.SEEDS
UNITS = tuple("DELTA-%d" % s for s in SEEDS) + ("MODES",)
CODE_DIRS = RS1.CODE_DIRS                               # the record's code_sha256: skeleton, sb17, sb16, sb6, sb4
CODE_PATHS = RS1.CODE_PATHS
RECORDS_READ = RS1.RECORDS_READ                         # E2B's N and RAG DEV records, SB4's result (read only)
DONE, CUT, NOT_RUN, ERROR, MEMORY_STOP = R6.DONE, R6.CUT, R6.NOT_RUN, R6.ERROR, R6.MEMORY_STOP
REPLAY_MISMATCH, CHECK_FAILED = "REPLAY_MISMATCH", "CHECK_FAILED"
DELTA_BYTES = EST.CHECKPOINT_BYTES                      # about one float32 checkpoint: 4 bytes per value
DISK_MARGIN = 10 ** 9
F = Fraction


class CheckFailed(Exception):
    """A check of B1 does not hold on the model of this run: the unit stops there."""


def check_plan(contract):
    CT.check_plan(contract)
    if UNITS != EST.ORDER:
        raise ImplementationFail("the unit order differs from skel2_estimate.ORDER")
    if set(AN.CHECK_KEYS) != {"replay_equal", "detached_equals_n", "reattached_equals_trained",
                              "attached_eval_equals_sb16"}:
        raise ImplementationFail("the verdict's items are not the four of OWNER_MESSAGE_2.md B3")
    if DL.FILE_KIND != "delta_bits" or MO.LOADERS.keys() != {SM.FILE_KIND, DL.FILE_KIND}:
        raise ImplementationFail("mode=module does not dispatch on the kinds skel_lora_module and delta_bits")
    return True


# ------------------------------------------------------------------------------------------------ SB16's record

def sb16_references(rec16):
    """{seed: what this run reads of SB16's DIRECT-<seed>} (module docstring); the lacks [(seed, why)]."""
    refs, lacks = {}, []
    units = AN16.seed_entries(rec16)
    for seed in SEEDS:
        u = units.get(seed)
        if u is None or u.get("status") != DONE or (u.get("compare") or {}).get("equal") is not True:
            lacks.append((seed, "DIRECT-%d is %s with an equal replay: %s" % (
                seed, (u or {}).get("status"), ((u or {}).get("compare") or {}).get("equal"))))
            continue
        try:
            end, ev = u["end_check"], u["evaluation"]
            a1, a2 = R6.measured_values(end)
            refs[seed] = {
                "seed": seed, "stop1": u["e2b"]["stop1"], "stop2": u["e2b"]["stop2"],
                "state_sha256": (u.get("state_sha256") or {}).get("replay"),
                "end": {"step": end["step"], "acq1": F(a1), "acq2": F(a2),
                        "scores": {f: F(v) for f, v in end["scores"].items()}},
                "evaluation": {"acq1": F(ev["summary"]["acq1"]), "acq2": F(ev["summary"]["acq2"]),
                               "scores": {f: F(v) for f, v in ev["units"]["scores"].items()},
                               "units": AN6._plain(ev["units"])}}
            if [s["steps_run"] for s in u["stages"]] != [refs[seed]["stop1"], refs[seed]["stop2"]] or \
                    end["step"] != refs[seed]["stop2"]:
                raise ValueError("the stages ran %r steps" % ([s["steps_run"] for s in u["stages"]],))
        except (KeyError, TypeError, ValueError) as e:
            refs.pop(seed, None)
            lacks.append((seed, "%s: %s" % (type(e).__name__, e)))
    return refs, lacks


def compare_scores(acq1, acq2, scores, want, step=None):
    """This run's Acq1, Acq2 and per-fact Scores against SB16's (`want`: {"acq1", "acq2", "scores"[, "step"]}).
    "equal": the two values and every fact's Score equal (and the step, where given)."""
    got = {f: F(v) for f, v in scores.items()}
    ws = {f: F(v) for f, v in want["scores"].items()}
    differ = sorted(f for f in set(got) | set(ws) if got.get(f) != ws.get(f))
    out = {"acq1": F(acq1), "acq2": F(acq2), "sb16_acq1": F(want["acq1"]), "sb16_acq2": F(want["acq2"]),
           "facts": len(got), "sb16_facts": len(ws), "differing_facts": differ,
           "differences": {f: {"this_run": got.get(f), "sb16": ws.get(f)} for f in differ}}
    if step is not None:
        out.update(step=step, sb16_step=want["step"])
    out["equal"] = (out["acq1"] == out["sb16_acq1"] and out["acq2"] == out["sb16_acq2"] and not differ and
                    (step is None or step == want["step"]))
    return out


# ------------------------------------------------------------------------------------------------ one seed

def delta_path(ctx, seed):
    return ctx.shared["module_dir"] / ("DELTA-%d.pt" % seed)


def unit_delta(ctx, out, seed):
    """Units 1 and 2 (module docstring)."""
    g = ctx.guard
    name = "DELTA-%d" % seed
    R6.new_entry(out, name, g)
    ref = ctx.shared["sb16"][seed]
    out.update({"seed": seed, "arm": "DELTA (bit-pattern difference of DIRECT's weights and N's)", "way": "replay",
                "sb16": {k: ref[k] for k in ("stop1", "stop2", "state_sha256")}, "stages": [], "steps_run": 0,
                "stop_step": ref["stop2"], "end_check": None, "compare": None,
                "hashes": {"n_record": ctx.n_sha}, "checks": {k: None for k in AN.CHECK_KEYS}, "delta_file": None,
                "mode": None, "evaluation": None, "eval_compare": None})
    checks, h = out["checks"], out["hashes"]
    op = LM.operation(g, ctx.memory, out["seconds"], out["memory"])
    holder, progress = {}, {1: {}, 2: {}}

    def sha_of(model, key, what):
        with op("state_sha", "%s state_sha256 %s" % (name, what)):
            h[key] = T.state_sha256(model)
        return h[key]

    def hold(key, ok, what):
        checks[key] = bool(ok) if checks[key] is None else (checks[key] and bool(ok))
        if not ok:
            raise CheckFailed(what)

    try:
        torch.manual_seed(seed)                         # nothing in the training draws from it (E2B's streams)
        # (i) the replay and its scoring
        model, spec2 = R16.replay(ctx, op, out, ref, holder, progress)
        out["steps_run"] = sum(s["steps_run"] for s in out["stages"])
        out["parts_done"].append("train")
        rec = R6.score_both(ctx, spec2, model, ref["stop2"], op, out)
        out["end_check"] = end = R6.end_record(rec, ref["stop2"], "replay: scoring of both batches", [T.COARSE])
        a1, a2 = R6.measured_values(end)
        out["compare"] = cmp = compare_scores(a1, a2, end["scores"], ref["end"], step=end["step"])
        out["parts_done"].append("compare")
        ctx.log("%s: after %d + %d steps: Acq1 %s, Acq2 %s (SB16: %s, %s); %d facts, %d differ: %s" % (
            name, ref["stop1"], ref["stop2"], cmp["acq1"], cmp["acq2"], cmp["sb16_acq1"], cmp["sb16_acq2"],
            cmp["facts"], len(cmp["differing_facts"]), "EQUAL" if cmp["equal"] else "NOT EQUAL"))
        checks["replay_equal"] = cmp["equal"]
        if not cmp["equal"]:
            out["status"] = REPLAY_MISMATCH
            out["end"] = ("the replay's scoring differs from SB16's end-point scoring (Acq1 %s vs %s, Acq2 %s vs "
                          "%s, %d facts differ): the seed stops here (B1)" % (
                              cmp["acq1"], cmp["sb16_acq1"], cmp["acq2"], cmp["sb16_acq2"],
                              len(cmp["differing_facts"])))
            return
        # (ii) the trained state, a second N, the difference
        model.requires_grad_(False)
        trained = sha_of(model, "trained", "of the trained model")
        h["trained_equals_sb16"] = None if ref["state_sha256"] is None else trained == ref["state_sha256"]
        with op("load", "%s load of a second N (for the difference)" % name):
            holder["n"] = n2 = ctx.load_base()
            T._sync(ctx.device)
        h["n_equal"] = sha_of(n2, "n", "of the second N") == ctx.n_sha
        if not h["n_equal"]:
            raise ImplementationFail("the second N has state_sha256 %s, N's record %s" % (h["n"], ctx.n_sha))
        with op("delta_make", "%s difference trained - N (bit patterns)" % name):
            module = DL.DeltaModule.between(model, n2)
            T._sync(ctx.device)
        holder.pop("n")
        n2 = None
        gc.collect()
        if torch.device(ctx.device).type == "cuda":
            torch.cuda.empty_cache()
        info = {"tensors": len(module.names()), "values": module.n_parameters(), "changed_values": module.n_changed(),
                "aliases": dict(module.aliases)}
        ctx.shared["delta_shape"].update({k: info[k] for k in ("tensors", "values", "aliases")})
        out["parts_done"].append("difference")
        # (iii) the file
        with op("save", "%s difference file" % name):
            saved = DL.save_delta(
                module, delta_path(ctx, seed), h["n"], trained, ctx.shared["base_model"],
                dict(ctx.shared["train_data"], seed=seed, streams="E2B rng_rule streams of the seed: %s" % ", ".join(
                    "%s (%s)" % (s["stage"], "/".join(p[0] for p in s["parts"])) for s in out["stages"])),
                {"task": LABEL, "seed": seed, "code_commit": ctx.shared["code_commit"],
                 "recipe": "DIRECT = E2B F-rep4, replayed without checks to SB16's stop steps (run_sb16.replay)",
                 "stages": [{k: R4.plain(s[k]) for k in ("run", "stage", "steps", "steps_run", "learning_rate",
                                                         "weight_decay", "warmup_steps")} for s in out["stages"]]})
        with op("hash_file", "%s sha256 of the difference file" % name):
            saved["sha256"] = SM.file_sha256(saved["path"])
        out["delta_file"] = dict(saved, kind=DL.FILE_KIND, **info)
        out["parts_done"].append("save")
        ctx.log("%s: difference saved: %s (%d bytes, sha256 %s; %d values in %d tensors, %d changed)" % (
            name, saved["path"], saved["bytes"], saved["sha256"], info["values"], info["tensors"],
            info["changed_values"]))
        # (iv) taken off: N
        module.adopt(model)                             # the trained model is N + the difference
        with op("delta_apply", "%s difference taken off the trained model" % name):
            module.detach()
            T._sync(ctx.device)
        module = None
        gc.collect()
        h["detached_equal"] = sha_of(model, "detached", "after the difference is taken off") == ctx.n_sha
        hold("detached_equals_n", h["detached_equal"],
             "after the difference is taken off the state_sha256 is %s, N's record %s" % (h["detached"], ctx.n_sha))
        # (v) the file read back by the modes' entry, hung on: the trained model
        try:
            with op("reload", "%s mode=module: difference file read, N's state_sha256 checked, hung on" % name):
                session = MO.open_mode(MO.MODULE, model, module_file=saved["path"])
                T._sync(ctx.device)
        except SM.ModuleRefused as e:
            h["reattached_equal"] = False
            hold("reattached_equals_trained", False, "the difference file is refused: %s" % e)
        with session:
            mrec = session.module_record
            h["reattached_equal"] = sha_of(model, "reattached", "with the difference of the file hung on") == trained
            same_file = (mrec["sha256"] == saved["sha256"] and mrec["kind"] == DL.FILE_KIND and
                         mrec["trained_state_sha256"] == trained)
            out["delta_file"]["reloaded"] = {k: mrec[k] for k in ("sha256", "bytes", "kind", "base_state_sha256_now",
                                                                  "trained_state_sha256", "module_state_sha256")}
            hold("reattached_equals_trained", h["reattached_equal"] and same_file,
                 "with the difference of the file hung on the state_sha256 is %s, the trained model's %s (the file "
                 "read is the file saved: %s)" % (h["reattached"], trained, same_file))
            out["parts_done"].append("reattach")
            # (vi) hung on: the full DEV evaluation against SB16's
            model.eval()
            out["mode"] = session.record()
            MO.part_evaluation(ctx, session, out, op)
            summ, units = out["evaluation"]["summary"], out["evaluation"]["units"]
            out["eval_compare"] = ec = compare_scores(summ["acq1"], summ["acq2"], units["scores"], ref["evaluation"])
            ec["all_units_equal"] = AN6._plain(units) == ref["evaluation"]["units"]
            ctx.log("%s: hung on: Acq1 %s, Acq2 %s (SB16: %s, %s); %d facts, %d differ: %s; every evaluation unit "
                    "equal to SB16's: %s" % (name, ec["acq1"], ec["acq2"], ec["sb16_acq1"], ec["sb16_acq2"],
                                            ec["facts"], len(ec["differing_facts"]),
                                            "EQUAL" if ec["equal"] else "NOT EQUAL", ec["all_units_equal"]))
            hold("attached_eval_equals_sb16", ec["equal"],
                 "the DEV evaluation with the difference hung on differs from SB16's (%d facts)" % len(
                     ec["differing_facts"]))
            # (vii) closed: taken off again
            with op("delta_apply", "%s session closed: difference taken off" % name):
                session.close()
                T._sync(ctx.device)
        h["closed_equal"] = sha_of(model, "closed", "after the session is closed") == ctx.n_sha
        hold("detached_equals_n", h["closed_equal"],
             "after the session is closed the state_sha256 is %s, N's record %s" % (h["closed"], ctx.n_sha))
        h["closed_without_module"] = SM.attached_module(model) is None
        out["status"], out["end"] = DONE, ("replay equal to SB16's; difference saved, taken off (N), read back and "
                                           "hung on (trained), evaluated (equal to SB16's), taken off (N)")
    except CheckFailed as e:
        out["status"], out["end"] = CHECK_FAILED, "check failed: %s" % e
        ctx.log("%s: CHECK FAILED: %s" % (name, e))
    except LM.TimeLimit as e:
        out["status"], out["end"] = CUT, "time limit: %s" % e
        if "train" not in out["parts_done"]:
            for n, st in enumerate(out["stages"], 1):
                st["steps_run"] = progress[n].get("trained", st["steps_run"])
            out["steps_run"] = sum(s["steps_run"] for s in out["stages"])
        raise
    except LM.MemoryLimit as e:
        out["status"], out["end"] = MEMORY_STOP, "memory limit: %s" % e
        raise
    except Exception as e:
        out["status"], out["end"] = ERROR, "%s: %s" % (type(e).__name__, e)
        raise
    finally:
        R6.close_entry(ctx, out, holder)


# ------------------------------------------------------------------------------------------------ main

def check_disk(work, smoke):
    """Before the run: --work holds the two difference files (2 x E2B's checkpoint bytes + 1 GB) on the A100."""
    free = shutil.disk_usage(work).free
    need = None if smoke else len(SEEDS) * DELTA_BYTES + DISK_MARGIN
    if need is not None and free < need:
        raise SystemExit("REFUSED: %s has %d bytes free; the two difference files need %d (2 x %d + %d)" % (
            work, free, need, DELTA_BYTES, DISK_MARGIN))
    return {"dir": str(work), "free_bytes": free, "needed_bytes": need,
            "note": "smoke: the smoke model's files are small; not checked" if smoke else
            "2 x E2B's checkpoint bytes + 1 GB"}


def plan_record(contract):
    return {"seeds": list(SEEDS), "units": list(UNITS),
            "configuration": "E2B F (frozen): learning rate %s, weight decay %s, warmup %d (DIRECT, as SB16)" % (
                contract.lr["F"], contract.weight_decay["F"], contract.warmup),
            "direct": {"arm": CT.DIRECT_ARM, "stages": dict(CT.DIRECT_STAGES),
                       "parts": {n: [list(p) for p in v] for n, v in CT.DIRECT_PARTS.items()}},
            "checks": {k: t for k, t in AN.CHECKS}, "evaluation_parts": list(P.EVAL_PARTS), "modes": list(MO.MODES),
            "module_kinds": sorted(MO.LOADERS)}


def finish(res, guard, write, code):
    """After the units: the clock stopped, the results written (SKEL-2 computes no intervals)."""
    guard.stop_watchdog()
    res["gpu_seconds"] = guard.seconds()
    res["gpu_clock_stopped_utc"] = R4.utc()
    res["exit_code"] = code
    res["ended_utc"] = R4.utc()
    return write(stopped=True)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="run_skel2.py")
    ap.add_argument("--inputs", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--smoke", action="store_true")
    a = ap.parse_args(argv)
    a.sim_clock = None
    st = R6.common_setup(a, OWNER_REL, LABEL, RESULTS_DIR, SMOKE_DIR, None, (RESULT_JSON, SUMMARY_MD), "%s")
    refs = R4.check_approval(st["smoke"], RULING_REL)
    R4.log("Owner ruling %s committed in %s" % (RULING_REL, ", ".join(refs)))
    contract = st["contract"]
    check_plan(contract)
    smoke, out_dir, note = st["smoke"], st["out_dir"], st["note"]
    disk = check_disk(st["work"], smoke)
    sb16 = RS1.read_sb16(R17.SB16_SMOKE if smoke else R17.SB16_RESULT, smoke)
    rec16 = sb16["record"]
    refs16, lacks = sb16_references(rec16)
    if lacks:
        raise SystemExit("REFUSED: SB16's result lacks what SKEL-2 reads: %s" % "; ".join(
            "seed %d: %s" % x for x in lacks))
    res = R16.start_record(st, "SKEL-2 (OWNER_MESSAGE_2.md A, B; OWNER_MESSAGE_2_RULING.md): DIRECT replayed to "
                               "SB16's stop steps, seeds 101 and 202; the bit-pattern difference to N saved, taken "
                               "off, read back and hung on; state_sha256 checks; the DEV evaluation with the "
                               "difference hung on against SB16's; the three modes' entry", LABEL, CODE_DIRS,
                           EST.FIRST_ESTIMATE)
    res["code_status"] = R4.git("status", "--porcelain", "--", *CODE_PATHS).stdout
    res["plan"] = plan_record(contract)
    shape = {}
    res["delta"] = {"kind": DL.FILE_KIND, "format": DL.FILE_FORMAT, "form": DL.FORM,
                    "attach": "bits += d in place (int32, wrapping)", "detach": "bits -= d in place (int32, wrapping)",
                    "n_copy_kept": False, "shape": shape}
    res["disk"] = disk
    res["sb16"] = R17.sb16_summary(sb16)
    res["sb16"]["same_device"] = (rec16.get("device") or {}).get("name") == st["device_rec"]["name"]
    res["sb16"]["same_host"] = rec16.get("host") == socket.gethostname()
    res["notes"] = ["values on DEV only; no TEST file is generated or read (sb4_data TEST guard)",
                    "the training is SB16's DIRECT replay (run_sb16.replay), not a training step written here",
                    "the four rulers are not measured again: SB16's values of the same model are quoted",
                    "the verdict (OWNER_MESSAGE_2.md B3) is computed by skel2_analysis.verdict; the MODES unit is "
                    "report only"]
    load_base, n_sha, n_acq1, n_units, n_src, model_rec = R6.base_loader(st)
    res["model"] = model_rec
    AN17.allow_rag_record()                      # E2B's RAG DEV record (the MODES unit's reference; read only)
    res["records_read"] = R6.records_sha256(RECORDS_READ)
    if smoke:
        n_sha = rec16["n"]["state_sha256"]
        n_units = AN6.n_units_full(rec16["n_reference"])
        n_src = "the smoke model (SB16's smoke: %s)" % res["sb16"]["path"]
        res["n_reference"] = rec16["n_reference"]
    res["n"] = {"state_sha256": n_sha, "source": n_src, "acq1": n_acq1}
    guard = LM.Guard(EST.FIRST_ESTIMATE, LABEL)
    memory = LM.Memory(st["device"])
    clock_state = {"stopped": False}

    def write(stopped=False):
        if not (stopped or clock_state["stopped"]):
            res["gpu_seconds"] = guard.seconds()
        clock_state["stopped"] = clock_state["stopped"] or stopped
        res["written_utc"] = R4.utc()
        res["memory_peaks"] = memory.peaks
        res["test_guard_refused"] = list(SD._GUARD["refused"])
        return AN.write_outputs(res, rec16, out_dir, note)

    ctx = R6.make_context(st, guard, memory, load_base, n_units, n_acq1, n_sha, write)
    if not smoke:
        res["n_reference"] = R6.n_reference_sb4(R6.SB4_RESULT, ctx.d2_items, st["g_rows"], st["i_rows"])
    res["rulers"] = R16.ruler_identity(st, ctx, res["n_reference"])
    R17.check_sb16_rulers(rec16, res["rulers"], n_sha, smoke)
    b_rows = {k: D.batch_rows(st["rows"]["train_F.jsonl"], v) for k, v in st["batches"].items()}
    stamp = res["started_utc"].replace("-", "").replace(":", "")
    ctx.shared.update(sb16=refs16, delta_shape=shape, code_commit=res["code_commit"],
                      module_dir=st["work"] / "modules" / stamp,
                      train_data=SM.train_data_record(b_rows, st["seqs"]),
                      base_model={"smoke": "the random smoke model"} if smoke else {
                          "repo": "Qwen/Qwen3-1.7B", "revision": st["fz"].data_manifest["model"]["revision"]})
    res["train_data"] = ctx.shared["train_data"]
    ctx.shared["mode_references"] = RS1.references_smoke(ctx, rec16) if smoke else RS1.references_formal()
    R4.log("SB16's result %s (sha256 %s…; commit %s; device %s; same device as this run: %s): code, rulers and N "
           "equal to this run's; %s" % (
               res["sb16"]["path"], sb16["sha256"][:16], rec16.get("code_commit"),
               (rec16.get("device") or {}).get("name"), res["sb16"]["same_device"], "; ".join(
                   "seed %d: stop steps %d + %d, end point Acq1 %s, Acq2 %s (%d facts), trained state_sha256 %s" % (
                       s, r["stop1"], r["stop2"], r["end"]["acq1"], r["end"]["acq2"], len(r["end"]["scores"]),
                       r["state_sha256"]) for s, r in refs16.items())))
    R4.log("difference: kind %s; %s; no copy of N kept; free disk in --work %d bytes (needed: %s)" % (
        DL.FILE_KIND, DL.FORM, disk["free_bytes"], disk["needed_bytes"]))
    units = [("DELTA-%d" % s, (lambda s_: lambda c, o: unit_delta(c, o, s_))(s)) for s in SEEDS]
    units.append(("MODES", RS1.unit_modes))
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
        an = finish(res, guard, write, code)
        v = an["verdict"]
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
