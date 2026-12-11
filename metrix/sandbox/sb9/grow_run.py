"""SANDBOX：不是证据

What run_sb9.py, run_sb10.py and run_sb11.py share (metrix/sandbox/sb9/OWNER_MESSAGE.md parts B-D, F): the setup
before the GPU clock (run_sb6.common_setup without SB6's review materials: the arguments, the Owner message committed,
E2B's frozen files and contract, determinism, the device, E2B's non-TEST data, SB4's GSM8K / IFEval samples and
checker), N (loaded once per run and kept: GROW never changes it; its state_sha256 checked at the first load against
E2B's N record and again after every training), the check handler, the A6 records, the run record. The units, their
measurements (run_sb6.measure: E2B's full DEV evaluation, D2' method 4, GSM8K 200, IFEval 150) and the time rules
(sb4_limits.Guard: 55-minute rule per unit, 60-minute rule per operation, watchdog 62 minutes; memory 0.80) are
SB6's code, reused unchanged.

Smoke: the random smoke model of E2B (models.smoke_config) with the real model's number of layers (28, read from the
pinned config.json), so that the injection layers 0, 7, 14, 21 of G3 / G4 exist; SB3's synthetic data. No real
weight is loaded on the CPU.
"""
import gc
import hashlib
import json
import platform
import socket
import sys
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
SANDBOX = HERE.parent
for _p in (HERE, SANDBOX / "sb6", SANDBOX / "sb4"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import grow as G                                        # noqa: E402  (puts sb6, sb4, sb3 and metrix/e2b/src on sys.path)
SD = G.SD
SD.install_test_guard()                                 # before anything else is read
import run_sb6 as R6                                    # noqa: E402  (SB6's run helpers, read only)
import sb3_data as SD3                                  # noqa: E402
import sb3_train as TR                                  # noqa: E402
import sb4_eval as EV                                   # noqa: E402
import sb4_limits as LM                                 # noqa: E402
import sb6_train as DT                                  # noqa: E402
import torch                                            # noqa: E402
from metrix_e2b import compute as CP                    # noqa: E402
from metrix_e2b import contract_e2 as CE                # noqa: E402
from metrix_e2b import data as D                        # noqa: E402
from metrix_e2b import evaluate as E                    # noqa: E402
from metrix_e2b import frozen_e2 as FE                  # noqa: E402
from metrix_e2b import mode as M                        # noqa: E402
from metrix_e2b import models as MD                     # noqa: E402
from metrix_e2b import pipeline as P                    # noqa: E402
from metrix_e2b import train as T                       # noqa: E402
from metrix_e2b.errors import ImplementationFail        # noqa: E402

R4 = R6.R4
REPO = SD.REPO_ROOT
DONE, CUT, NOT_RUN, ERROR, MEMORY_STOP = R6.DONE, R6.CUT, R6.NOT_RUN, R6.ERROR, R6.MEMORY_STOP
SMOKE_EVAL_UNITS = R6.SMOKE_EVAL_UNITS
SMOKE_NOTE = "SMOKE — CPU smoke run: random small model (28 layers), synthetic data, designed check values; not a result"
SB4_RESULT = R6.SB4_RESULT
RAG_RECORD = "rag_dev_record.json"                     # E2B's RAG DEV record (kind rag_dev): the side-by-side row only
F = Fraction


def allow_rag_record():
    """The summaries put E2B's RAG DEV record beside the GROW models (part E5). sb4_data's TEST guard allows only the
    files of RESULTS_ALLOWED under metrix/e2b/results; this process adds exactly the RAG DEV record (a DEV record:
    its kind is checked on reading), without changing sb4_data.py. Every TEST file name stays refused."""
    if RAG_RECORD not in SD.RESULTS_ALLOWED:
        SD.RESULTS_ALLOWED = frozenset(SD.RESULTS_ALLOWED | {RAG_RECORD})
    return SD.RESULTS_ALLOWED


def read_rag():
    """E2B's RAG DEV record (read only): Acq1, Acq2 and the source. E2B protocol 7 (RAG): its D1 and D2 damage is 0
    by definition (no parameter changes; D1 / D2 inputs are not retrieved) and is not measured."""
    allow_rag_record()
    path = SD.E2B_RESULTS / RAG_RECORD
    raw = path.read_bytes()
    rec = json.loads(raw.decode("utf-8"))
    if rec.get("kind") != "rag_dev" or rec.get("mode") != "formal":
        raise SystemExit("REFUSED: %s is not E2B's formal RAG DEV record" % R4.shown(path))
    s = rec["summary"]
    return {"acq1": F(s["acq1"]), "acq2": F(s["acq2"]), "acc_unread": F(s["acc_unread"]),
            "source": str(R4.shown(path)), "sha256": hashlib.sha256(raw).hexdigest(),
            "damage": "0 by definition, not measured (metrix/e2b/METRIX_E2B_PROTOCOL.md, RAG: D1, D2 damage = 0)"}


# ------------------------------------------------------------------------------------------------ setup

def check_plan(contract):
    G.check_plan(contract)
    return True


def setup(a, owner_rel, label, results_dir, smoke_dir, sim_dir, result_names, sim_note):
    """run_sb6.common_setup without the review materials (module docstring). Returns the state dict."""
    print(SD.SANDBOX_LABEL, flush=True)
    smoke, sim = a.smoke, a.sim_clock
    if sim and not smoke:
        raise SystemExit("REFUSED: --sim-clock is for the smoke run only")
    note = (sim_note % sim if sim else SMOKE_NOTE) if smoke else None
    if note:
        print(note, flush=True)
    out_dir = (sim_dir / sim if sim else smoke_dir) if smoke else results_dir
    if not smoke and any((out_dir / n).exists() for n in result_names):
        raise SystemExit("REFUSED: %s already holds %s results (existing records are never overwritten)" % (
            out_dir, label))
    if not R4.outside_repo(a.work):
        raise SystemExit("REFUSED: --work %s is inside the repository" % a.work)
    refs = R4.check_approval(smoke, owner_rel)
    R4.log("Owner message %s committed in %s" % (owner_rel, ", ".join(refs)))
    work, inputs = Path(a.work).resolve(), Path(a.inputs).resolve()
    work.mkdir(parents=True, exist_ok=True)
    fz = FE.load(REPO)
    contract = CE.load(fz)
    check_plan(contract)
    determinism = CP.set_determinism(contract)
    if smoke:
        device, device_rec, mode = "cpu", {"name": "cpu (smoke)", "total_memory": None}, M.smoke_mode(SMOKE_EVAL_UNITS)
    else:
        if not torch.cuda.is_available():
            raise SystemExit("REFUSED: the %s run uses the GPU only (use --smoke on the CPU)" % label)
        info = CP.check_device(fz, contract, M.FORMAL_MODE)
        device, device_rec, mode = "cuda", {"name": info["name"], "total_memory": info["total_memory"]}, M.FORMAL_MODE
    R4.log("device %s" % device_rec["name"])
    ev = contract.v1b.evaluation
    new_inputs = SD.check_new_inputs(inputs)
    checker = SD.load_checker(inputs)
    tr = contract.v1b.training
    tok = SD3.load_tokenizer(fz, inputs)
    if smoke:
        rows, batches, _ = SD3.synthetic_data(fz, tok, tr.anchor_n_docs)
        data_rec = {"synthetic": True, "rows": {k: len(v) for k, v in rows.items()}}
        data_note = "合成数据（冒烟）：每批 %d 条 learned fact；GSM8K、IFEval 为真实来源" % len(batches["batch1"])
    else:
        prep = SD3.prepare_data_dir(fz, inputs, work / "data", R4.log)
        rows = SD3.load_rows(work / "data")
        batches = D.batches(fz, rows["facts.jsonl"])
        data_rec = {"synthetic": False, "dir": str(work / "data"), "checked": prep}
        data_note = ("E2B 非 TEST 文件（TRAIN、DEV），哈希等于 E2B 冻结的参考值与 E2B 第 1 步记录（%s）；批 1 / 批 2 "
                     "sha256 %s… / %s…" % (prep["step1"]["record"], prep["batches"]["batch1"][:12],
                                         prep["batches"]["batch2"][:12]))
    eval_rows = E.smoke_subset(rows, mode, ev)
    keep = {f["fact_id"] for f in eval_rows["facts.jsonl"]}
    eval_batches = {k: [f for f in v if f in keep] for k, v in batches.items()}
    b_rows = {k: D.batch_rows(rows["train_F.jsonl"], v) for k, v in batches.items()}
    seqs = T.encode_batches(tok, b_rows, tr.endoftext_id)
    if not smoke and any(len(v) != contract.streams.rows for v in seqs.values()):
        raise SystemExit("REFUSED: %r training sentences per batch" % ({k: len(v) for k, v in seqs.items()},))
    gsm_all, ife_all = SD.read_gsm8k(inputs), SD.read_ifeval(inputs)
    g_rows = SD.gsm8k_sample(gsm_all, R4.SMOKE_GSM8K_N if smoke else SD.GSM8K_N)
    i_rows = SD.ifeval_sample(ife_all, R4.SMOKE_IFEVAL_N if smoke else SD.IFEVAL_N)
    gen = {"gsm8k": {"rows": g_rows, "contexts": [EV.gsm8k_context(tok, r) for r in g_rows]},
           "ifeval": {"rows": i_rows, "contexts": [EV.ifeval_context(tok, r) for r in i_rows]}}
    gen_batch, max_new = (R4.SMOKE_GEN_BATCH, R4.SMOKE_MAX_NEW) if smoke else (EV.GEN_BATCH, EV.MAX_NEW_TOKENS)
    return dict(smoke=smoke, sim=sim, note=note, out_dir=out_dir, work=work, inputs=inputs, fz=fz, contract=contract,
                determinism=determinism, device=device, device_rec=device_rec, mode=mode, ev=ev,
                new_inputs=new_inputs, checker=checker, tok=tok, rows=rows, batches=batches, data_rec=data_rec,
                data_note=data_note, eval_rows=eval_rows, eval_batches=eval_batches, seqs=seqs, gen=gen,
                gen_batch=gen_batch, max_new=max_new, g_rows=g_rows, i_rows=i_rows)


def smoke_config(fz, inputs):
    """E2B's smoke configuration with the real model's number of layers (module docstring)."""
    from transformers import AutoConfig
    cfg, rec = MD.smoke_config(fz, inputs)
    real = AutoConfig.from_pretrained(str(MD.model_dir(inputs)), local_files_only=True)
    cfg.num_hidden_layers = int(real.num_hidden_layers)
    rec = dict(rec, overrides=dict(rec["overrides"], num_hidden_layers=cfg.num_hidden_layers),
               note="E2B's smoke overrides, then num_hidden_layers = the pinned config's (%d)" % cfg.num_hidden_layers)
    return cfg, rec


def hidden_size(st):
    """The hidden size of the model the run loads (smoke: the smoke configuration; A100: the pinned config.json),
    read before the GPU clock (the tables' bytes)."""
    if st["smoke"]:
        return int(smoke_config(st["fz"], st["inputs"])[0].hidden_size)
    return int(json.loads((MD.model_dir(st["inputs"]) / "config.json").read_text(encoding="utf-8"))["hidden_size"])


def base_loader(st):
    """(load_base, N's state_sha256, N's Acq1, N's units, source, model record): run_sb6.base_loader with the
    28-layer smoke model."""
    if not st["smoke"]:
        return R6.base_loader(st)
    cfg, smoke_rec = smoke_config(st["fz"], st["inputs"])
    device = st["device"]

    def load_base():
        return MD.smoke_model(cfg, device)
    return load_base, None, None, None, "N = the smoke model (measured here)", {"smoke_model": smoke_rec}


def make_context(st, guard, memory, load_base, n_units, n_acq1, n_sha, write):
    return R6.Context(contract=st["contract"], mode=st["mode"], tok=st["tok"], rows=st["rows"],
                      templates=st["fz"].v1b.templates, facts=st["eval_rows"]["facts.jsonl"],
                      eval_batches=st["eval_batches"], seqs=st["seqs"], device=st["device"], guard=guard,
                      memory=memory, load_base=load_base, n_units=n_units, n_acq1=n_acq1, n_sha=n_sha, ev=st["ev"],
                      dp=EV.d2_params(st["fz"]), d2_items=st["eval_rows"]["d2_dev.jsonl"], gen=st["gen"],
                      gen_batch=st["gen_batch"], max_new=st["max_new"], checker=st["checker"], materials={},
                      write=write)


def d1_windows(ctx):
    """The plain text of E2B's D1 DEV evaluation (the windows evaluate_model scores: smoke_subset of
    general_dev.jsonl)."""
    return E.smoke_subset(ctx.rows, ctx.mode, ctx.ev)["general_dev.jsonl"]


# ------------------------------------------------------------------------------------------------ N and the tables

def get_base(ctx, op, out):
    """N, loaded at the run's first use (its state_sha256 checked against N's record: run_sb6.load_n) and kept."""
    if ctx.shared.get("base") is None:
        ctx.shared["base"] = R6.load_n(ctx, op, out)
    return ctx.shared["base"]


def attach(ctx, layers, out):
    """New zero tables on N for `layers` (B: a layer number beyond the model's stops the run)."""
    grow = G.GrowModel(ctx.shared["base"], layers)
    out["tables"] = {"layers": list(layers), "rows": grow.rows, "hidden": grow.hidden,
                     "bytes": G.table_bytes(layers, grow.hidden)}
    return grow


def release(ctx, holder):
    """Close the GrowModel (hooks removed, tables freed) and its optimizer; N stays."""
    res = holder.pop("res", None)
    if res is not None and res.get("optimizer") is not None:
        res["optimizer"].free()
        res["optimizer"] = None
    grow = holder.pop("grow", None)
    if grow is not None:
        grow.close()
    del grow, res
    holder.clear()
    gc.collect()
    if torch.device(ctx.device).type == "cuda":
        torch.cuda.empty_cache()


def check_n(ctx, op, out):
    """A5 (a) on the run: N's state_sha256 after the training equals N's record (a timed operation)."""
    with op("state_sha_n", "%s: state_sha256 of N after the training" % out["name"]) as t:
        sha = T.state_sha256(ctx.shared["base"])
    out["n_check"] = {"state_sha256": sha, "equal": sha == ctx.n_sha, "seconds": t["seconds"]}
    out["parts_done"].append("n_check")
    if sha != ctx.n_sha:
        raise ImplementationFail("%s: N's state_sha256 is %s after the training, N's record %s" % (
            out["name"], sha, ctx.n_sha))
    ctx.log("%s: N's state_sha256 unchanged (%.1f s)" % (out["name"], t["seconds"]))


def grow_stats(ctx, grow, rows_updated, op, out):
    """A6: rows updated, non-zero fraction, trigger rate on the D1 DEV text (a timed operation)."""
    with op("grow_stats", "%s: table statistics and trigger rate" % out["name"]) as t:
        st = G.stats(grow, d1_windows(ctx), ctx.ev.endoftext_id, ctx.device, rows_updated)
    st["op_seconds"] = t["seconds"]
    out["stats"] = st
    out["parts_done"].append("stats")
    tr = st["trigger"]["any_layer"]
    ctx.log("%s: rows updated %s; non-zero %s; trigger rate (any layer) %d / %d = %.4f (%.1f s)" % (
        out["name"], {k: v["rows_updated"] for k, v in st["tables"].items()},
        {k: v["nonzero_rows"] for k, v in st["tables"].items()}, tr["hits"], st["trigger"]["positions"],
        tr["rate"] or 0.0, t["seconds"]))
    return st


def check_handler(ctx, spec, op, out, names=None):
    """run_sb6.check_handler with the operation kind of each check kind taken from `names` (SB9: its scan)."""
    g = ctx.guard
    names = names or {}

    def on_event(event):
        s = event["step"]
        if event["kind"] == "check":
            kind = event["check_kind"]
            okind = names.get(kind, "check_%s" % kind)
            with op(okind, "%s %s check at step %d" % (out["name"], okind, s)) as t:
                rec = TR.acquisition_check(ctx, spec, event)
            rec["check_seconds"] = t["seconds"]
            rec["gpu_seconds"] = g.seconds()
            for k in ("real_seconds", "memory"):
                if k in t:
                    rec[k] = t[k]
            ctx.log("%s step %d %s: %s (%.2f s; GPU clock %.0f s)" % (
                out["name"], s, okind, ", ".join("%s %s" % (k, rec[k]) for k in ("acq1", "acq2") if k in rec),
                t["seconds"], g.seconds()))
            out["checks"].append(dict(TR.public_check(rec), step=s, op_kind=okind))
            return rec
        if event["kind"] == "stop":
            return {}
        raise ImplementationFail("%s: unexpected event %r" % (out["name"], event["kind"]))
    return on_event


def stage_fields(res):
    return {k: res[k] for k in ("outcome", "s_star", "stop_step", "switch_step", "fact_tokens", "wall_seconds",
                                "trainable", "steps_run", "rows_updated", "learning_rate")}


def train(ctx, grow, spec, sched, op, out, progress, names=None):
    """One GROW stage with checks (grow.train_stage_grow); the stage's fields into `out`; the optimizer freed after
    the stage. Returns the stage result."""
    res = G.train_stage_grow(grow, ctx.seqs, spec, ctx.contract, ctx.mode, ctx.device, sched,
                             check_handler(ctx, spec, op, out, names), op=op, log_fn=lambda e: out["log"].append(e),
                             streams_n=len(ctx.seqs["batch1"]), progress=progress)
    res["optimizer"].free()
    res["optimizer"] = None
    out.update(stage_fields(res))
    out["step_seconds"] = TR.step_stats(res["log"])
    return res


def fault(out, e):
    """The status of a unit ended by an exception (run_sb6's convention)."""
    if isinstance(e, LM.TimeLimit):
        out["status"], out["end"] = CUT, "time limit: %s" % e
    elif isinstance(e, LM.MemoryLimit):
        out["status"], out["end"] = MEMORY_STOP, "memory limit: %s" % e
    else:
        out["status"], out["end"] = ERROR, "%s: %s" % (type(e).__name__, e)


# ------------------------------------------------------------------------------------------------ the run record

def plan_record(contract):
    tr = contract.v1b.training
    return {"recipe": {"rows": G.ROWS, "ngrams": list(G.NGRAMS), "position_0": "not addressed",
                       "hash": {"P": G.HASH_P, "A": G.HASH_A, "B": G.HASH_B, "C": G.HASH_C,
                                "rule": "h = C; for v in (layer, n, tokens...): h = (h*A + v + 1) mod P; "
                                        "row = ((h*B) mod P) mod 2^18"},
                       "injection": "forward pre-hook on model.layers[L]: the layer's input residual stream + the "
                                    "sum of the hit rows (no-grad: torch.where(inj != 0, h + inj, h))",
                       "table_dtype": "float32", "init": "zeros",
                       "optimizer": "RowAdam (torch.optim.SparseAdam's update on the hit rows), betas %s, eps %s, "
                                    "no weight decay, constant learning rate, no warmup" % (list(tr.betas), tr.eps),
                       "grad_clip_norm": tr.grad_clip_norm, "loss": "train.token_ce (F)",
                       "stage_parts": {"1": [list(p) for p in DT.STAGE_PARTS[1]],
                                       "2": [list(p) for p in DT.STAGE_PARTS[2]]}},
            "configs": [{"name": n, "layers": list(x), "lr": lr} for n, x, lr in G.CONFIGS],
            "checks": R6.rule_record(contract.checks), "stage2_checks": R6.rule_record(DT.check_rule(contract, 2)),
            "d2prime": {"number": R6.D2PRIME.number, "name": R6.D2PRIME.name},
            "evaluation_parts": list(P.EVAL_PARTS)}


def code_sha256(dirs):
    return {"%s/%s" % (p.parent.name, p.name): hashlib.sha256(p.read_bytes()).hexdigest()
            for d in dirs for p in sorted(Path(d).glob("*.py"))}


def run_record(st, purpose, here_dirs, first_estimate):
    contract = st["contract"]
    fz = st["fz"]
    return {"smoke": st["note"], "purpose": purpose, "started_utc": R4.utc(), "command": sys.argv,
            "host": socket.gethostname(), "python": platform.python_version(), "torch": torch.__version__,
            "code_commit": R4.git("rev-parse", "HEAD").stdout.strip(),
            "code_status": R4.git("status", "--porcelain", "--", *["metrix/sandbox/%s" % Path(d).name
                                                                   for d in here_dirs]).stdout,
            "code_sha256": code_sha256(here_dirs),
            "frozen_e2b": {"protocol_frozen": fz.record.version, "freeze_commit": fz.record.commit},
            "determinism": st["determinism"], "device": st["device_rec"], "mode": st["mode"].name,
            "new_inputs": {"sha256": st["new_inputs"], "gsm8k": SD.GSM8K, "ifeval": SD.IFEVAL,
                           "checker": SD.CHECKER, "punkt_tab": SD.PUNKT_TAB, "langdetect_seed": SD.LANGDETECT_SEED,
                           "checker_libraries": SD.checker_versions()},
            "statistics": {"n_boot": contract.v1b.statistics.n_boot,
                           "bootstrap_seed": contract.v1b.statistics.bootstrap_seed,
                           "strata": list(contract.v1b.statistics.strata), "ci": list(EV.CI)},
            "eval_facts": {"batch1": st["eval_batches"]["batch1"], "batch2": st["eval_batches"]["batch2"],
                           "stratum": {f["fact_id"]: f["stratum"] for f in st["eval_rows"]["facts.jsonl"]}},
            "d1_diff_domains": list(R6.AN.S.metric_domains("D1-diff", st["ev"])),
            "data_note": st["data_note"], "data": st["data_rec"],
            "generation_eval": {"max_new_tokens": st["max_new"], "batch": st["gen_batch"],
                                "gsm8k_rows": [r["row"] for r in st["g_rows"]],
                                "ifeval_keys": [r["key"] for r in st["i_rows"]],
                                "decoding": "greedy, thinking off (SB4's)"},
            "plan": plan_record(contract),
            "limits": {"soft_seconds": LM.SOFT_SECONDS, "hard_seconds": LM.HARD_SECONDS,
                       "watchdog_seconds": LM.HARD_SECONDS + LM.WATCHDOG_GRACE,
                       "memory_fraction": TR.MEMORY_FRACTION, "estimate_safety": LM.SAFETY,
                       "first_estimates": dict(first_estimate)},
            "units": [], "end_reason": None, "exit_code": None}


def n_reference(ctx, st, res):
    """N's reference values: A100 SB4's N (run_sb6.n_reference_sb4, the same items and method); smoke: the smoke
    model measured here (run_sb6.n_reference_smoke). Sets ctx.n_units / n_acq1 / n_sha in the smoke."""
    if st["smoke"]:
        ctx.n_sha = T.state_sha256(ctx.load_base())
        ref = R6.n_reference_smoke(ctx)
        ctx.n_acq1 = ref["summary"]["acq1"]
        res["n"] = {"acq1": ctx.n_acq1, "state_sha256": ctx.n_sha, "source": "the smoke model (measured here)"}
        return ref
    res["n"] = {"acq1": ctx.n_acq1, "state_sha256": ctx.n_sha, "source": res.get("n_source")}
    ref = R6.n_reference_sb4(SB4_RESULT, ctx.d2_items, st["g_rows"], st["i_rows"])
    R4.log("N's reference (SB4): D2' %s, GSM8K %s, IFEval loose %s" % (
        ref["d2prime"]["acc"], ref["gsm8k"]["acc"], ref["ifeval_loose"]["acc"]))
    return ref


def committed_as_is(rel):
    """The working-tree file equals its blob in HEAD and in origin/metrix-e2 (committed and pushed)."""
    import subprocess
    here = (REPO / rel).read_bytes()
    for ref in ("HEAD", "origin/%s" % R4.BRANCH):
        got = subprocess.run(["git", "-C", str(REPO), "cat-file", "blob", "%s:%s" % (ref, rel)], capture_output=True)
        if got.returncode != 0 or got.stdout != here:
            return False, ref
    return True, None


def read_previous(path, smoke, device_name, label, key, code_dirs):
    """An earlier run's result (SB9's for SB10, SB10's for SB11), read only: it exists, is a result of the same kind
    (smoke / A100) with the hand-over section `key`; on the A100 it is committed and pushed as it is and ran on the same
    device; the code of `code_dirs` it ran (code_sha256, test files aside) equals this run's. Returns {path, sha256,
    record}."""
    path = Path(path).resolve()
    if not path.exists():
        raise SystemExit("REFUSED: %s's result %s does not exist (run %s first)" % (label, R4.shown(path), label))
    raw = path.read_bytes()
    rec = json.loads(raw.decode("utf-8"))
    if rec.get("label") != SD.SANDBOX_LABEL or key not in rec:
        raise SystemExit("REFUSED: %s is not a %s result" % (R4.shown(path), label))
    if bool(rec.get("smoke")) != bool(smoke):
        raise SystemExit("REFUSED: %s is %s, this run is %s" % (
            R4.shown(path), "a smoke output" if rec.get("smoke") else "an A100 result",
            "a smoke" if smoke else "the A100 run"))
    if not smoke:
        try:
            rel = str(path.relative_to(REPO))
        except ValueError:
            raise SystemExit("REFUSED: %s is outside the repository" % path)
        ok, ref = committed_as_is(rel)
        if not ok:
            raise SystemExit("REFUSED: %s is not committed as it is in %s (commit and push %s's results first)" % (
                rel, ref, label))
        if (rec.get("device") or {}).get("name") != device_name:
            raise SystemExit("REFUSED: %s ran on %r, this machine has %r (the same machine)" % (
                label, (rec.get("device") or {}).get("name"), device_name))
    now = {k: v for k, v in code_sha256(code_dirs).items() if not k.split("/")[1].startswith("test_")}
    differ = sorted(k for k, v in now.items() if (rec.get("code_sha256") or {}).get(k) != v)
    if differ:
        raise SystemExit("REFUSED: %s ran other code than this run's in %s" % (label, ", ".join(differ)))
    return {"path": path, "sha256": hashlib.sha256(raw).hexdigest(), "record": rec}


def shown_path(p):
    try:
        return str(Path(p).resolve().relative_to(REPO))
    except ValueError:
        return str(p)
