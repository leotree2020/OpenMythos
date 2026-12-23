"""SANDBOX：不是证据

SKEL-1 (metrix/skeleton/OWNER_MESSAGE.md; Owner approval 2026-12-19): DIRECT's recipe trained into an attachable
module (LoRA; skel_module.py), the base model N never written. One run, GPU time <= 60 minutes, the units in this
order (UNITS):
  1. MODULE-101   N loaded fresh (at the first load its state_sha256 is checked against E2B's N record). The probe
                  (PROBE: the logits of the first 4 batch-1 and first 4 batch-2 training sentences, float32, no
                  autocast, no gradient) is taken on N. A module with B = 0 (A from the seed) is hung on: the probe
                  must be bitwise equal to N's (A1: zero module), and N's state_sha256 equal to N's record (A1:
                  attached). Stage 1 (E2B's F-stage1 stream, 8 batch-1 sentences per step) and stage 2 (E2B's
                  F-rep4.stage2 streams, 4 batch-2 + 4 batch-1 replay sentences per step) train the module's tensors
                  only, with E2B's frozen checks and stop rule (skel_train.py; stage 1 NEVER: no stage 2, as E2B;
                  stage 2 with a_0 >= 4/5: 0 steps). After the training N's state_sha256 must again be N's record
                  (A1: trained). The module is saved to <work>/modules/<run start>/MODULE-<seed>.pt (the file's
                  sha256 recorded), taken off (the probe must be bitwise N's: A1: detached), and opened again from
                  its file by the one entry of the modes (skel_modes.open_mode("module", module_file=...): N's
                  state_sha256 is computed and compared with the file's; the probe must be bitwise the one of the
                  trained module before it was saved). Then the four rulers through the same entry
                  (skel_modes.measure): E2B's full DEV evaluation, D2' (method 4 plain, 700 D2 DEV items), GSM8K
                  (SB4's 200 train rows), IFEval (SB4's 150 prompts). An A1 check that fails: the unit is
                  A1_MISMATCH (not measured; missing for the verdict);
  2. MODULE-202   the same, seed 202;
  3. MODES        report only (not in the verdict): N loaded fresh; mode=base and mode=rag opened by the same
                  entry, each with the DEV-QA part of the same evaluation code; Acq1, Acq2, the unread accuracy and
                  every fact's Score against E2B's N DEV record (base) and E2B's RAG DEV record (rag).
--only 101 | 202: only that seed's unit (202: followed by MODES); the outputs go to results/only<seed>/. The verdict
needs both seeds: skel_analysis.py --merge puts the units of two such runs (or of a run that was cut and a later
--only run) into one result (results/merged/). Each run is one SANDBOX run with its own 60-minute GPU clock.

The verdict (B2) is skel_analysis.verdict: this run's MODULE units against SB16's DIRECT
(metrix/sandbox/sb16/results/sb16_result.json, read only, as committed; run_sb17.read_sb16's checks -- label,
committed as it is, the code SB16 ran is this checkout's, for_sb17 consistent -- and check_sb16_rulers; SB16's
device full name is recorded beside this run's (sb16.same_device), not refused).
N's reference values are SB4's N (run_sb6.n_reference_sb4), as SB16's; D1 damage against E2B's N DEV units.

Limits (sb4_limits.Guard with skel_estimate.FIRST_ESTIMATE; metrix/CLAUDE.md 11 b): the GPU clock starts right
before the first model load; a unit that would start at 55 minutes or later is NOT_RUN; no operation starts that
would end after 60 minutes by 1.5 x the largest time of its kind so far (the first estimates before that); the unit
in progress is then CUT (what it finished stays) and the later ones NOT_RUN; watchdog at 62 minutes (exit 4); memory
above 0.80 of the device: exit 3. The results are written after every unit. DEV and TRAIN-side sources only; no TEST
file is generated or read (sb4_data's TEST guard, installed first).

  python metrix/skeleton/run_skel.py --inputs DIR --work DIR                the A100 run (CUDA only), both seeds
  python metrix/skeleton/run_skel.py --inputs DIR --work DIR --only 202     one seed (see above)
  python metrix/skeleton/run_skel.py --inputs DIR --work DIR --smoke        CPU smoke (random small model)

--inputs, --work: as run_sb16.py. Smoke: the random smoke model and SB3's synthetic data; SB16's committed smoke
result is the DIRECT side and N's reference (as SB17's smoke); designed check values (SMOKE_DESIGN).
--config FILE: the module configuration (CONFIGS; default module_config.json = SKEL-1, nothing else changes).
module_config_1b.json = SKEL-1b (OWNER_MESSAGE_1B.md): the learning rate 3 x F's instead of 10 x, everything else
SKEL-1's; its outputs go to results/1b/ (results/1b/only<seed>/ with --only; smoke/1b/), so SKEL-1's results are
never in its way; the Owner message checked is OWNER_MESSAGE_1B.md. A file that is not in CONFIGS is refused. The
result records the configuration file's path and sha256 (module_config.file, .file_sha256).
Outputs (each starts with "SANDBOX：不是证据"): metrix/skeleton/results/skel_result.json and skel_summary.md (A100;
refused if either exists), smoke/.
Exit: 0 complete or ended by the time rules; 3 memory rule; 4 watchdog; 1 any other stop.
"""
import argparse
import hashlib
import json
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
import run_sb16 as R16                                  # noqa: E402  (the record pieces and the rulers' identity)
import run_sb17 as R17                                  # noqa: E402  (the checks of SB16's result)
import sb3_train as TR                                  # noqa: E402
import sb4_limits as LM                                 # noqa: E402
import sb6_analysis as AN6                              # noqa: E402
import sb17_analysis as AN17                            # noqa: E402
import skel_analysis as AN                              # noqa: E402
import skel_estimate as EST                             # noqa: E402
import skel_modes as MO                                 # noqa: E402
import skel_module as SM                                # noqa: E402
import skel_train as ST                                 # noqa: E402
import torch                                            # noqa: E402
from metrix_e2b import data as D                        # noqa: E402
from metrix_e2b import pipeline as P                    # noqa: E402
from metrix_e2b import rag as RG                        # noqa: E402
from metrix_e2b import train as T                       # noqa: E402
from metrix_e2b.errors import ImplementationFail        # noqa: E402

R4 = R6.R4
REPO = SD.REPO_ROOT
OWNER_REL = "metrix/skeleton/OWNER_MESSAGE.md"
RESULTS_DIR, SMOKE_DIR = HERE / "results", HERE / "smoke"
# The configuration files run_skel.py accepts (--config), by file name in metrix/skeleton/: the task, the
# sub-directory of results/ and smoke/ its outputs go to (None: SKEL-1's own places), the Owner message checked before
# the run, the learning-rate multiple the task fixes (check_plan refuses a file with another), and the words about it.
CONFIGS = {
    "module_config.json": {"task": "SKEL-1", "sub": None, "owner": OWNER_REL, "lr_multiple": ST.LR_MULTIPLE,
                           "lr_word": "unverified default",
                           "lr_note": "UNVERIFIED DEFAULT (OWNER_MESSAGE.md A2)", "purpose": "", "summary_note": None},
    "module_config_1b.json": {"task": "SKEL-1b", "sub": "1b", "owner": "metrix/skeleton/OWNER_MESSAGE_1B.md",
                              "lr_multiple": 3, "lr_word": "unverified trial value",
                              "lr_note": "UNVERIFIED TRIAL VALUE (OWNER_MESSAGE_1B.md item 1)",
                              "purpose": "SKEL-1b (OWNER_MESSAGE_1B.md): SKEL-1 again with one change, the module's "
                                         "learning rate 3 x F's instead of 10 x. As SKEL-1: ",
                              "summary_note": "SKEL-1b（依据 metrix/skeleton/OWNER_MESSAGE_1B.md）：与 SKEL-1 只差一处，"
                                              "配置文件 metrix/skeleton/module_config_1b.json，模块学习率为 F 的 3 倍"
                                              "（SKEL-1 为 10 倍；3 倍是未验证的尝试值）。标题与「依据」一行由未改动的 "
                                              "skel_analysis.py 写出，仍是 SKEL-1 的文字；判定规则与阈值不变"},
}
RESULT_JSON, SUMMARY_MD = AN.RESULT_JSON, AN.SUMMARY_MD
SEEDS = ST.SEEDS
UNITS = tuple("MODULE-%d" % s for s in SEEDS) + ("MODES",)
CODE_DIRS = (HERE, SANDBOX / "sb17") + R16.CODE_DIRS    # the record's code_sha256: skeleton, sb17, sb16, sb6, sb4
CODE_PATHS = ("metrix/skeleton", "metrix/sandbox/sb17", "metrix/sandbox/sb16", "metrix/sandbox/sb6",
              "metrix/sandbox/sb4", "metrix/sandbox/sb3", "metrix/e2b/src")
RAG_PATH = SD.E2B_RESULTS / AN17.RAG_RECORD
RECORDS_READ = R6.RECORDS_READ + (RAG_PATH,)            # read only
DONE, CUT, NOT_RUN, ERROR, MEMORY_STOP = R6.DONE, R6.CUT, R6.NOT_RUN, R6.ERROR, R6.MEMORY_STOP
A1_MISMATCH = "A1_MISMATCH"
PROBE = {"batch1": 4, "batch2": 4}
PROBE_TEXT = "the first 4 batch-1 and first 4 batch-2 training sentences; logits in float32, no autocast"
F = Fraction


class A1Mismatch(Exception):
    """An attach / detach property of A1 does not hold on the model of this run."""


def config_of(path):
    """(the resolved path, its CONFIGS entry) of --config (None: SKEL-1's module_config.json); a file that is not
    one of CONFIGS in metrix/skeleton/ is refused."""
    p = SM.CONFIG_FILE if path is None else Path(path).resolve()
    if p.parent != HERE or p.name not in CONFIGS or not p.is_file():
        raise SystemExit("REFUSED: --config %s is not one of %s in metrix/skeleton/" % (path, ", ".join(CONFIGS)))
    return p, CONFIGS[p.name]


def out_dirs(sub, only):
    """(results directory, smoke directory) of a configuration's sub-directory and --only."""
    parts = ([sub] if sub else []) + (["only%d" % only] if only else [])
    return RESULTS_DIR.joinpath(*parts), SMOKE_DIR.joinpath(*parts)


def check_plan(contract, cfg, lr_multiple=ST.LR_MULTIPLE):
    ST.check_plan(contract, cfg, lr_multiple)
    if (R6.D2PRIME.number, R6.D2PRIME.name) != (4, "plain"):
        raise ImplementationFail("D2' is not method 4 plain")
    if UNITS != EST.ORDER:
        raise ImplementationFail("the unit order differs from skel_estimate.ORDER")
    return True


# ------------------------------------------------------------------------------------------------ the probe

def probe(ctx, base):
    """The logits of PROBE on `base` as it is now (with or without a module hung on): float32, no autocast, no
    gradient, evaluation mode. Returns a tensor on the device."""
    seqs = [ctx.seqs[b][i] for b, n in PROBE.items() for i in range(n)]
    ids, mask = T.pad_right(seqs, ctx.contract.v1b.training.endoftext_id, ctx.device)
    base.eval()
    with torch.no_grad():
        return base(input_ids=ids, attention_mask=mask).logits.float()


def tensor_sha256(t):
    return hashlib.sha256(t.detach().cpu().contiguous().numpy().tobytes()).hexdigest()


def _a1(out, key, ok, what):
    out["a1"][key] = bool(ok)
    if not ok:
        raise A1Mismatch(what)


# ------------------------------------------------------------------------------------------------ the stages

def outcome_text(rec):
    if rec["outcome"] == T.REACHED:
        return "REACHED: s* = %d (per-step checks after step %d)" % (rec["s_star"], rec["switch_step"])
    if rec["outcome"] == T.COARSE_JUMP:
        return "COARSE_JUMP: the coarse check of step %d had a >= 4/5 (stop there)" % rec["stop_step"]
    if rec["outcome"] == TR.ZERO_STEPS:
        return "ZERO_STEPS: a_0 >= 4/5, no step trained"
    return "NEVER: S_max %d without a check with a >= 4/5 (end point at step %d)" % (rec["s_max"], rec["stop_step"])


def run_stage(ctx, base, module, number, seed, a0, a0_from, prev_end, op, out, progress):
    """One stage of the module's training (skel_train.train_stage_module with E2B's checks); its record is appended
    to out["stages"] before it starts. `prev_end`: the end-point check of the stage before (stage 2 with 0 steps
    keeps it)."""
    c, cfg = ctx.contract, ctx.shared["cfg"]
    spec = ST.stage_spec(c, number, seed, cfg)
    rec = {"name": "%s %s" % (out["name"], spec.stage), "run": spec.run, "number": number, "stage": spec.stage,
           "e2b_stage": ST.STAGES[number], "parts": [list(p) for p in spec.parts],
           "learning_rate": spec.learning_rate, "weight_decay": spec.weight_decay, "warmup_steps": c.warmup,
           "s_max": spec.steps, "target": spec.target, "rule": R6.rule_record(c.checks),
           "start": {"a0": a0, "a0_from": a0_from}, "checks": [], "log": [], "outcome": None, "steps_run": 0,
           "s_star": None, "stop_step": None, "switch_step": None, "end_check": None}
    out["stages"].append(rec)
    if a0 >= c.checks.stop_level:
        end = prev_end
        if end is None:
            end = R6.end_record(R6.score_both(ctx, spec, base, 0, op, rec), 0, "both-batch scoring at step 0",
                                [T.COARSE])
        rec.update(outcome=TR.ZERO_STEPS, stop_step=0, end_check=end, step_seconds={"n": 0},
                   sentences=ST.sentences(spec.parts, 0))
    else:
        progress[number] = prog = {}
        try:
            res = ST.train_stage_module(base, module, ctx.seqs, spec, c, ctx.mode, ctx.device, a0,
                                        R6.check_handler(ctx, spec, op, rec), op=op, log_fn=rec["log"].append,
                                        streams_n=len(ctx.seqs["batch1"]), progress=prog)
        except BaseException:
            TR.keep_progress(rec, prog)
            rec["sentences"] = ST.sentences(spec.parts, rec["steps_run"])
            raise
        rec.update({k: res[k] for k in ("outcome", "s_star", "stop_step", "switch_step", "fact_tokens",
                                        "wall_seconds", "trainable", "steps_run", "base_parameters")})
        rec["step_seconds"] = TR.step_stats(res["log"])
        rec["sentences"] = ST.sentences(spec.parts, res["steps_run"])
        rec["end_check"] = R6.stage_end(ctx, spec, base, res, op, rec)
    rec["stop_value"] = rec["end_check"][TR.TARGET_KEY[spec.target]]
    rec["end_detail"] = outcome_text(rec)
    ctx.log("%s: %s; end point step %d: Acq1 %s, Acq2 %s (GPU clock %.0f s)" % (
        rec["name"], rec["end_detail"], rec["stop_step"], rec["end_check"]["acq1"], rec["end_check"]["acq2"],
        ctx.guard.seconds()))
    return rec


def train_module(ctx, base, module, seed, op, out, progress):
    """Stage 1, then stage 2 unless stage 1 is NEVER (as E2B: a stage 2 starts from a stage-1 stop)."""
    a0, a0_from = R6.a0_stage1(ctx)
    st1 = run_stage(ctx, base, module, 1, seed, a0, a0_from, None, op, out, progress)
    if st1["outcome"] == T.NEVER:
        out["stage2"] = "not trained: stage 1 is NEVER (E2B trains stage 2 only from a stage-1 stop)"
        return st1
    out["stage2"] = "trained from the module at the end of stage 1"
    return run_stage(ctx, base, module, 2, seed, st1["end_check"]["acq2"],
                     "the Acq2 of stage 1's end-point check%s" % (" (designed: smoke)" if ctx.designer else ""),
                     st1["end_check"], op, out, progress)


# ------------------------------------------------------------------------------------------------ one seed

def module_path(ctx, seed):
    return ctx.shared["module_dir"] / ("MODULE-%d.pt" % seed)


def unit_module(ctx, out, seed):
    """Units 1 and 2 (module docstring)."""
    g, cfg = ctx.guard, ctx.shared["cfg"]
    name = "MODULE-%d" % seed
    R6.new_entry(out, name, g)
    out.update({"seed": seed, "arm": "MODULE (LoRA rank %d; DIRECT's recipe)" % cfg.rank, "stages": [],
                "stage2": None, "steps_run": 0, "stop_step": None, "end_check": None, "trainable": None,
                "a1": {"probe": PROBE_TEXT, "base_state_sha256": {"record": ctx.n_sha}}, "module_file": None,
                "mode": None, "evaluation": None, "d2prime": None})
    a1, sha = out["a1"], out["a1"]["base_state_sha256"]
    op = LM.operation(g, ctx.memory, out["seconds"], out["memory"])
    holder, progress = {}, {}

    def base_sha(key, what):
        with op("state_sha", "%s state_sha256 of N %s" % (name, what)):
            sha[key] = T.state_sha256(base)
        sha[key + "_equal"] = sha[key] == ctx.n_sha
        if not sha[key + "_equal"]:
            raise A1Mismatch("N's state_sha256 %s is %s, N's record %s" % (what, sha[key], ctx.n_sha))

    try:
        torch.manual_seed(seed)                         # nothing in the training draws from it (E2B's streams)
        holder["model"] = base = R6.load_n(ctx, op, out)
        sha["loaded_equals_record"] = True if "n_state_sha256_checked" in out else None
        with op("probe", "%s probe of N" % name):
            ref = probe(ctx, base)
        a1["probe_sha256_n"] = tensor_sha256(ref)
        module = SM.LoraModule.for_base(base, cfg)
        module.init_a(seed)
        out["trainable"] = module.n_parameters()
        ctx.shared["module_shape"].update(matrices=len(module.paths()), parameters=module.n_parameters())
        module.attach(base)
        with op("probe", "%s probe with the zero module hung on" % name):
            z = probe(ctx, base)
        _a1(out, "zero_module_logits_equal", module.is_zero() and torch.equal(ref, z),
            "with the zero module hung on the probe logits are not bitwise N's")
        base_sha("attached", "with the module hung on, before the training")
        z = None
        last = train_module(ctx, base, module, seed, op, out, progress)
        out["steps_run"] = sum(s["steps_run"] for s in out["stages"])
        out["stop_step"], out["end_check"] = last["stop_step"], last["end_check"]
        out["parts_done"].append("train")
        base_sha("trained", "after the training")
        with op("probe", "%s probe with the trained module" % name):
            trained = probe(ctx, base)
        a1["probe_sha256_module"] = tensor_sha256(trained)
        a1["module_changes_logits"] = not torch.equal(ref, trained)
        with op("save", "%s module file" % name):
            out["module_file"] = SM.save_module(
                module, module_path(ctx, seed), sha["trained"], ctx.shared["base_model"],
                dict(ctx.shared["train_data"], seed=seed, streams="E2B rng_rule streams of the seed: %s" % ", ".join(
                    "%s (%s)" % (s["stage"], "/".join(p[0] for p in s["parts"])) for s in out["stages"])),
                {"task": ctx.shared.get("task", "SKEL-1"), "seed": seed, "code_commit": ctx.shared["code_commit"],
                 "config_file_sha256": ctx.shared["cfg_sha256"],
                 "stages": [{k: R4.plain(s[k]) for k in ("stage", "e2b_stage", "outcome", "steps_run", "stop_step",
                                                         "s_star", "learning_rate", "weight_decay", "warmup_steps")}
                            for s in out["stages"]]})
        out["parts_done"].append("save")
        ctx.log("%s: module saved: %s (%d bytes, sha256 %s)" % (name, out["module_file"]["path"],
                                                               out["module_file"]["bytes"],
                                                               out["module_file"]["sha256"]))
        module.detach()
        with op("probe", "%s probe after the module is taken off" % name):
            d = probe(ctx, base)
        _a1(out, "detached_logits_equal", torch.equal(ref, d),
            "after the module is taken off the probe logits are not bitwise N's")
        module = d = None
        with op("verify_base", "%s mode=module: module file read, N's state_sha256 checked, hung on" % name):
            session = MO.open_mode(MO.MODULE, base, module_file=out["module_file"]["path"])
        sha["detached"] = session.module_record["base_state_sha256_now"]
        sha["detached_equal"] = sha["detached"] == ctx.n_sha
        with session:
            with op("probe", "%s probe with the module of the file" % name):
                r = probe(ctx, base)
            _a1(out, "reloaded_logits_equal", torch.equal(trained, r) and
                session.module_record["sha256"] == out["module_file"]["sha256"],
                "the module read from its file does not give the trained module's probe logits")
            trained = r = ref = None
            out["parts_done"].append("a1")
            MO.measure(ctx, session, out, op)
        out["a1"]["closed_without_module"] = SM.attached_module(base) is None
        out["status"], out["end"] = DONE, "%s; module saved, reloaded and measured at step %s" % (
            "; ".join(s["end_detail"] for s in out["stages"]), "+".join(str(s["steps_run"]) for s in out["stages"]))
    except A1Mismatch as e:
        out["status"], out["end"] = A1_MISMATCH, "A1: %s" % e
        ctx.log("%s: A1 MISMATCH: %s" % (name, e))
    except LM.TimeLimit as e:
        out["status"], out["end"] = CUT, "time limit: %s" % e
        out["steps_run"] = sum(s["steps_run"] for s in out["stages"])
        raise
    except LM.MemoryLimit as e:
        out["status"], out["end"] = MEMORY_STOP, "memory limit: %s" % e
        raise
    except Exception as e:
        out["status"], out["end"] = ERROR, "%s: %s" % (type(e).__name__, e)
        raise
    finally:
        m = SM.attached_module(holder.get("model")) if holder.get("model") is not None else None
        if m is not None:
            m.detach()
        R6.close_entry(ctx, out, holder)


# ------------------------------------------------------------------------------------------------ the modes

def mode_reference(ctx, mode):
    """What a mode's DEV-QA values are compared with (module docstring unit 3), or None."""
    return (ctx.shared["mode_references"] or {}).get(mode)


def references_formal():
    """E2B's N and RAG DEV records (read only): Acq1, Acq2, the unread accuracy and every fact's Score."""
    out = {}
    AN17.allow_rag_record()
    for mode, path, kind in ((MO.BASE, AN6.N_RECORD, "n_dev"), (MO.RAG, RAG_PATH, "rag_dev")):
        rec = json.loads(Path(path).read_text(encoding="utf-8"))
        if rec.get("kind") != kind or rec.get("mode") != "formal":
            raise SystemExit("REFUSED: %s is not E2B's formal %s record" % (AN6.rel(path), kind))
        out[mode] = {"source": AN6.rel(path), "acq1": F(rec["summary"]["acq1"]), "acq2": F(rec["summary"]["acq2"]),
                     "acc_unread": F(rec["summary"]["acc_unread"]),
                     "scores": {f: F(v) for f, v in rec["units"]["scores"].items()}}
    return out


def references_smoke(ctx, rec16):
    """Smoke: base against the smoke model's evaluation in SB16's smoke (the same model and data); rag against
    E2B's own rag.evaluate / rag.summary on the smoke model (made here, before the clock)."""
    n = rec16["n_reference"]
    out = {MO.BASE: {"source": "the smoke model in SB16's smoke (n_reference)",
                     "acq1": F(n["summary"]["acq1"]), "acq2": F(n["summary"]["acq2"]),
                     "acc_unread": F(n["summary"]["acc_unread"]),
                     "scores": {f: F(v) for f, v in n["units"]["scores"].items()}}}
    c = ctx.contract
    model = ctx.load_base()
    ev = RG.evaluate(model, ctx.tok, ctx.rows, c.v1b.evaluation, c.rag, ctx.mode, ctx.device)
    summ, scores = RG.summary(ctx.facts, ev, ctx.eval_batches, c.v1b.statistics.strata)
    out[MO.RAG] = {"source": "metrix_e2b.rag.evaluate on the smoke model (this run, before the clock)",
                   "acq1": summ["acq1"], "acq2": summ["acq2"], "acc_unread": summ["acc_unread"],
                   "scores": {f: F(v) for f, v in scores.items()}}
    return out


def unit_modes(ctx, out):
    """Unit 3 (module docstring)."""
    g = ctx.guard
    R6.new_entry(out, "MODES", g)
    out.update({"modes": {}, "note": "report only: not in the verdict; mode=module is run by the MODULE units"})
    op = LM.operation(g, ctx.memory, out["seconds"], out["memory"])
    holder = {}
    try:
        holder["model"] = base = R6.load_n(ctx, op, out)
        for mode in (MO.BASE, MO.RAG):
            sub = {"name": "MODES mode=%s" % mode, "parts_done": [], "stop_step": None}
            kw = {"train_f": ctx.rows["train_F.jsonl"], "rag": ctx.contract.rag} if mode == MO.RAG else {}
            with MO.open_mode(mode, base, **kw) as session:
                MO.part_evaluation(ctx, session, sub, op, parts=MO.QA_ONLY, kind="evaluation_qa")
                rec = {"mode": session.record(), "seconds": sub["evaluation"]["seconds"]}
            summ, scores = sub["evaluation"]["summary"], sub["evaluation"]["units"]["scores"]
            rec["summary"] = {k: summ[k] for k in ("acq1", "acq2", "acc_unread")}
            rec["scores"] = scores
            ref = mode_reference(ctx, mode)
            if ref is None:
                rec.update(reference=None, equal=None)
            else:
                got = {f: F(v) for f, v in scores.items()}
                differ = sorted(f for f in set(got) | set(ref["scores"]) if got.get(f) != ref["scores"].get(f))
                rec["reference"] = {k: ref[k] for k in ("source", "acq1", "acq2", "acc_unread")}
                rec["differing_facts"] = differ
                rec["equal"] = not differ and all(F(rec["summary"][k]) == ref[k] for k in ("acq1", "acq2",
                                                                                           "acc_unread"))
            out["modes"][mode] = rec
            out["parts_done"].append(mode)
            ctx.log("MODES mode=%s: Acq1 %s, Acq2 %s, unread %s; reference %s" % (
                mode, summ["acq1"], summ["acq2"], summ["acc_unread"],
                "none" if ref is None else ("EQUAL" if rec["equal"] else "NOT EQUAL (%d facts differ)" %
                                            len(rec["differing_facts"]))))
        eq = [m["equal"] for m in out["modes"].values()]
        out["status"], out["end"] = DONE, "mode=base and mode=rag evaluated (DEV-QA); against the references: %s" % (
            ", ".join("%s %s" % (k, {True: "equal", False: "NOT EQUAL", None: "no reference"}[m["equal"]])
                      for k, m in out["modes"].items()))
        out["all_equal"] = None if None in eq else all(eq)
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
        R6.close_entry(ctx, out, holder)


# ------------------------------------------------------------------------------------------------ smoke

SMOKE_DESIGN = {            # designed check values (numerators over 100) per stage run and batch, by the step q
    "MODULE-s1-101": {"batch1": lambda q: 30 if q < 12 else (50 if q < 15 else 80), "batch2": lambda q: 10},
    "MODULE-s2-101": {"batch1": lambda q: 80, "batch2": lambda q: 30 if q < 7 else (50 if q < 8 else 85)},
    "MODULE-s1-202": {"batch1": lambda q: 30 if q < 12 else 85, "batch2": lambda q: 25},
    "MODULE-s2-202": {"batch1": lambda q: 85, "batch2": lambda q: 50 if q < 3 else 80},
}
SMOKE_PATHS = {
    "MODULE-101": "stage 1: a_0 0.20; coarse 6 (0.30), coarse 12 (0.50 >= 0.40: per step from 13); 13, 14 (0.50); 15 "
                  "(0.80): REACHED s* 15; batch 2 scored at 15 (0.10). stage 2: a_0 0.10; coarse 6 (0.30 >= 0.20: "
                  "per step from 7); 7 (0.50); 8 (0.85): REACHED s* 8; batch 1 scored at 8 (0.80)",
    "MODULE-202": "stage 1: a_0 0.20; coarse 6 (0.30), coarse 12 (0.85 >= 0.80): COARSE_JUMP at 12 (batch 2 0.25). "
                  "stage 2: a_0 0.25 >= 0.20: per step from 1; 1, 2 (0.50); 3 (0.80): REACHED s* 3; batch 1 scored "
                  "at 3 (0.85)",
}
SMOKE_EXPECT = {"MODULE-101": ((T.REACHED, 12, 15), (T.REACHED, 6, 8)),      # per stage: outcome, switch, stop step
                "MODULE-202": ((T.COARSE_JUMP, None, 12), (T.REACHED, 0, 3))}


# ------------------------------------------------------------------------------------------------ SB16's record

def read_sb16(path, smoke):
    """run_sb17.read_sb16's checks of SB16's result except the same-device refusal (module docstring)."""
    path = Path(path).resolve()
    if not path.exists():
        raise SystemExit("REFUSED: SB16's result %s does not exist" % R4.shown(path))
    own = (json.loads(path.read_text(encoding="utf-8")).get("device") or {}).get("name")
    return R17.read_sb16(path, smoke, own)


def plan_record(contract, cfg, lr_word="unverified default"):
    return {"seeds": list(SEEDS), "units": list(UNITS),
            "configuration": "E2B F (frozen): weight decay %s, warmup %d, AdamW, gradient clipping %s; the module's "
                             "learning rate %s = %s x F's %s (%s)" % (
                                 contract.weight_decay["F"], contract.warmup,
                                 contract.v1b.training.grad_clip_norm, ST.module_lr(contract, cfg), cfg.lr_multiple,
                                 contract.lr["F"], lr_word.upper()),
            "stages": {n: {"name": ST.STAGE_NAME[n], "e2b_stage": ST.STAGES[n],
                           "parts": [list(p) for p in ST.PARTS[n]], "s_max": ST.S_MAX[n]} for n in (1, 2)},
            "checks": R6.rule_record(contract.checks), "probe": PROBE_TEXT,
            "d2prime": {"number": R6.D2PRIME.number, "name": R6.D2PRIME.name},
            "evaluation_parts": list(P.EVAL_PARTS), "modes": list(MO.MODES)}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="run_skel.py")
    ap.add_argument("--inputs", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--only", type=int, choices=SEEDS, help="run only this seed's unit (202: then MODES)")
    ap.add_argument("--config", help="the module configuration file (default: module_config.json; see CONFIGS)")
    a = ap.parse_args(argv)
    a.sim_clock = None
    cfg_path, task = config_of(a.config)
    label = task["task"]
    results_dir, smoke_dir = out_dirs(task["sub"], a.only)
    st = R6.common_setup(a, task["owner"], label, results_dir, smoke_dir, None, (RESULT_JSON, SUMMARY_MD), "%s")
    cfg, cfg_sha = SM.load_config(cfg_path)
    contract = st["contract"]
    check_plan(contract, cfg, task["lr_multiple"])
    smoke, out_dir = st["smoke"], st["out_dir"]
    note = "；".join(x for x in (st["note"], task["summary_note"]) if x) or None
    sb16 = read_sb16(R17.SB16_SMOKE if smoke else R17.SB16_RESULT, smoke)
    rec16 = sb16["record"]
    res = R16.start_record(st, task["purpose"] +
                           "SKEL-1 (OWNER_MESSAGE.md A, B): DIRECT's recipe trained into a LoRA module on the "
                           "frozen N, seeds 101 and 202; attach / detach checks; the module's four rulers; the "
                           "verdict against SB16's DIRECT; the three modes' entry", label, CODE_DIRS,
                           EST.FIRST_ESTIMATE)
    res["code_status"] = R4.git("status", "--porcelain", "--", *CODE_PATHS).stdout
    res["plan"] = plan_record(contract, cfg, task["lr_word"])
    res["only"] = a.only
    shape = {}
    res["module_config"] = dict(cfg.record(), file="metrix/skeleton/%s" % cfg_path.name, file_sha256=cfg_sha,
                                learning_rate=ST.module_lr(contract, cfg), learning_rate_F=contract.lr["F"],
                                learning_rate_note=task["lr_note"], shape=shape)
    res["sb16"] = R17.sb16_summary(sb16)
    res["sb16"]["same_device"] = (rec16.get("device") or {}).get("name") == st["device_rec"]["name"]
    res["sb16"]["same_host"] = rec16.get("host") == socket.gethostname()
    res["notes"] = ["values on DEV, GSM8K train and IFEval only; no TEST file is generated or read (sb4_data TEST "
                    "guard)", "N's reference values (D2', GSM8K, IFEval) are SB4's N (n_reference; the same as "
                    "SB16's); D1 damage against E2B's N DEV units",
                    "the base model N is never written: only the module's tensors are trained (skel_train.py)",
                    "the module's learning rate (%s x F's) is an %s" % (cfg.lr_multiple, task["lr_word"]),
                    "the verdict (OWNER_MESSAGE.md B2) is computed by skel_analysis.verdict from SB16's units "
                    "(DIRECT) and this run's MODULE units; the MODES unit is report only"]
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
    guard = LM.Guard(EST.FIRST_ESTIMATE, label)
    memory = LM.Memory(st["device"])
    clock_state = {"stopped": False}

    def write(intervals=None, stopped=False):
        if not (stopped or clock_state["stopped"]):
            res["gpu_seconds"] = guard.seconds()
        clock_state["stopped"] = clock_state["stopped"] or stopped
        res["written_utc"] = R4.utc()
        res["memory_peaks"] = memory.peaks
        res["test_guard_refused"] = list(SD._GUARD["refused"])
        res["module_config"].update(matrices=shape.get("matrices"), parameters=shape.get("parameters"))
        return AN.write_outputs(res, rec16, out_dir, note, intervals)

    ctx = R6.make_context(st, guard, memory, load_base, n_units, n_acq1, n_sha, write)
    if not smoke:
        res["n_reference"] = R6.n_reference_sb4(R6.SB4_RESULT, ctx.d2_items, st["g_rows"], st["i_rows"])
    res["rulers"] = R16.ruler_identity(st, ctx, res["n_reference"])
    R17.check_sb16_rulers(rec16, res["rulers"], n_sha, smoke)
    b_rows = {k: D.batch_rows(st["rows"]["train_F.jsonl"], v) for k, v in st["batches"].items()}
    stamp = res["started_utc"].replace("-", "").replace(":", "")
    ctx.shared.update(cfg=cfg, cfg_sha256=cfg_sha, task=label, module_shape=shape, code_commit=res["code_commit"],
                      module_dir=st["work"] / "modules" / stamp,
                      train_data=SM.train_data_record(b_rows, st["seqs"]),
                      base_model={"smoke": "the random smoke model"} if smoke else {
                          "repo": "Qwen/Qwen3-1.7B", "revision": st["fz"].data_manifest["model"]["revision"]})
    res["train_data"] = ctx.shared["train_data"]
    if smoke:
        ctx.designer = R6.designer_of(SMOKE_DESIGN)
        ctx.a0_designed = R6.SMOKE_A0
        res["smoke_design"] = dict(SMOKE_PATHS)
        ctx.shared["mode_references"] = references_smoke(ctx, rec16)
    else:
        ctx.shared["mode_references"] = references_formal()
    R4.log("SB16's result %s (sha256 %s…; commit %s; device %s; same device as this run: %s): code, rulers and N "
           "equal to this run's" % (res["sb16"]["path"], sb16["sha256"][:16], rec16.get("code_commit"),
                                    (rec16.get("device") or {}).get("name"), res["sb16"]["same_device"]))
    R4.log("module: rank %d, alpha %s, targets %s; learning rate %s (%s x F's %s: %s)%s" % (
        cfg.rank, cfg.alpha, ",".join(cfg.targets), ST.module_lr(contract, cfg), cfg.lr_multiple, contract.lr["F"],
        task["lr_word"], "" if a.config is None else "; configuration metrix/skeleton/%s (sha256 %s)" % (
            cfg_path.name, cfg_sha)))
    seeds = (a.only,) if a.only else SEEDS
    units = [("MODULE-%d" % s, (lambda s_: lambda c, o: unit_module(c, o, s_))(s)) for s in seeds]
    if a.only != SEEDS[0]:
        units.append(("MODES", unit_modes))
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
        R6.finish(res, guard, write, AN.intervals, code, label)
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
