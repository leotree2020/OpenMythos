"""SANDBOX：不是证据

SB3 (metrix/sandbox/sb3/OWNER_MESSAGE.md, Owner approval 2026-12-08): can learning new facts while mixing in plain text
and plain question-answer items keep both the D1 and the D2 damage low? Three recipes (M-KL, R-TQ, R-T), stage 1
(batch 1) and stage 2 (batch 2, no replay), seed 101, DEV only; measured numbers for the E3 protocol. An exploratory
sandbox run (metrix/CLAUDE.md section 11 b): no protocol, no Gate, not evidence.

  python metrix/sandbox/sb3/run_sb3.py --inputs DIR --work DIR                            the A100 run (CUDA only)
  python metrix/sandbox/sb3/run_sb3.py --inputs DIR --work DIR --smoke                    CPU smoke, all 6 runs
  python metrix/sandbox/sb3/run_sb3.py --inputs DIR --work DIR --smoke --sim-clock hard   CPU smoke, simulated clock
  python metrix/sandbox/sb3/run_sb3.py --inputs DIR --work DIR --smoke --sim-clock soft   (60-min / 55-min rule)

--inputs: the non-TEST inputs (sb3_data.py fetch) and qwen_model/ (the A100 run: config + weights; the smoke:
config.json only). --work: outside the repository; the A100 run writes the generated data to <work>/data. Nothing is
written to disk but the data and the results (the stage-1 models are kept in CPU memory).

Order: the TEST guard (sb3_data.install_test_guard) first; the Owner message committed (A100: also in
origin/metrix-e2); the E2B frozen files and contract (frozen_e2.load, contract_e2.load; the plan checked against them,
sb3_train.check_plan); determinism as E2B (compute.set_determinism); A100: the E2B device check (compute.check_device
in formal mode: NVIDIA A100, >= 79 GiB, the library versions), else refused; the data (A100: the E2B non-TEST files
generated and checked against the E2B reference hashes and E2B step 1's hashes, sb3_data.prepare_data_dir; the QA
items, sb3_data.prepare_qa; N's DEV units and Acq1 from metrix/e2b/results/n_dev_record.json; smoke:
sb3_data.synthetic_data and N evaluated on the smoke model); the GPU clock starts; the six runs (sb3_train.run_all).
The results are rewritten after every run and at the end.

Outputs (both start with "SANDBOX：不是证据"): metrix/sandbox/sb3/results/sb3_result.json and sb3_summary.md (A100;
refused if either exists), smoke/ (smoke), smoke_timelimit/<hard|soft>/ (smoke with --sim-clock).
Exit: 0 complete or ended by the time rules (normal end); 3 stopped by the memory rule; 4 the watchdog (60 + 2 minutes);
1 any other stop.
"""
import argparse
import hashlib
import json
import os
import platform
import socket
import subprocess
import sys
import time
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import sb3_data as SD                                   # noqa: E402  (puts metrix/e2b/src on sys.path)

SD.install_test_guard()

import sb3_train as TR                                  # noqa: E402
import sb3_analysis as AN                               # noqa: E402
import estimate_gpu_time as EST                         # noqa: E402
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

REPO = SD.REPO_ROOT
OWNER_REL = "metrix/sandbox/sb3/OWNER_MESSAGE.md"
BRANCH = "metrix-e2"
N_RECORD = REPO / "metrix" / "e2b" / "results" / "n_dev_record.json"
RESULTS_DIR, SMOKE_DIR, SIM_DIR = HERE / "results", HERE / "smoke", HERE / "smoke_timelimit"
RESULT_JSON, SUMMARY_MD = "sb3_result.json", "sb3_summary.md"
SMOKE_EVAL_UNITS = 1000                    # smoke: every synthetic unit is evaluated (evaluate.smoke_subset)
SMOKE_NOTE = "SMOKE — CPU smoke run: random small model, synthetic data, designed check values; not a result"
SIM_NOTE = ("SMOKE — CPU smoke run with a simulated GPU clock (every operation advances it by "
            "estimate_gpu_time.SIM_COSTS; designed values follow the scenario '%s' of run_sb3.sim_rows); tests the "
            "55 / 60-minute rules; not a result")


def shown(path):
    try:
        return Path(path).resolve().relative_to(REPO)
    except ValueError:
        return path


def utc():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def log(msg):
    print("[%s] %s" % (utc(), msg), flush=True)


def git(*args):
    return subprocess.run(["git", "-C", str(REPO)] + list(args), capture_output=True, text=True)


def plain(obj):
    """JSON-ready copy: exact fractions as 'p/q' strings, tuples as lists."""
    if isinstance(obj, Fraction):
        return str(obj)
    if isinstance(obj, dict):
        return {str(k): plain(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [plain(v) for v in obj]
    return obj


def check_approval(smoke):
    """metrix/CLAUDE.md 11 b: the Owner message is committed before the run (A100: also in origin/metrix-e2) and the
    working-tree file is the committed one."""
    here = (REPO / OWNER_REL).read_bytes()
    refs = ["HEAD"] + ([] if smoke else ["origin/%s" % BRANCH])
    for ref in refs:
        got = subprocess.run(["git", "-C", str(REPO), "cat-file", "blob", "%s:%s" % (ref, OWNER_REL)],
                             capture_output=True)
        if got.returncode != 0 or got.stdout != here:
            raise SystemExit("REFUSED: %s is not committed as it is in %s (metrix/CLAUDE.md 11 b)" % (OWNER_REL, ref))
    return refs


def outside_repo(path):
    p = Path(path).resolve()
    return p != REPO and REPO not in p.parents


def n_formal():
    """N's DEV record of E2B (read only): the D1 / D2 units (the damage reference), Acq1 (stage 1's a_0) and the
    state_sha256 (checked against the loaded model at the first load)."""
    rec = json.loads(N_RECORD.read_text(encoding="utf-8"))
    if rec.get("kind") != "n_dev" or rec.get("mode") != "formal":
        raise SystemExit("REFUSED: %s is not E2B's formal N DEV record" % shown(N_RECORD))
    units = {"d1": rec["units"]["d1"], "d2": rec["units"]["d2"]}
    return (units, Fraction(rec["summary"]["acq1"]), rec["state_sha256"],
            "%s summary (E2B formal, state_sha256 %s...)" % (shown(N_RECORD), rec["state_sha256"][:12]))


# ------------------------------------------------------------------------------------------------ smoke designs

F = Fraction
SMOKE_A0 = F(1, 5)                         # stage 1's designed a_0 (N's measured Acq1 recorded beside it)
SMOKE_DESIGN = {           # designed check values (numerators over 100) per run and batch, as functions of q
    "M-KL-s1": {"batch1": lambda q: 20 + 3 * q, "batch2": lambda q: 10},
    "R-TQ-s1": {"batch1": lambda q: 30 if q < 12 else 85, "batch2": lambda q: 15},
    "R-T-s1": {"batch1": lambda q: 45 + 5 * (q - 6) if q < 11 else 81, "batch2": lambda q: 25},
    "M-KL-s2": {"batch2": lambda q: 10 + 3 * q, "batch1": lambda q: 80 - q},
    "R-TQ-s2": {"batch2": lambda q: 15 + 5 * q, "batch1": lambda q: 85 - 2 * q},
    "R-T-s2": {"batch2": lambda q: 25 + 10 * q, "batch1": lambda q: 81 - q},
}
SMOKE_PATHS = {
    "M-KL-s1": "coarse 6 (0.38), coarse 12 (0.56 >= 0.40: per-step from 13), first >= 0.80 at 20: REACHED, s* 20",
    "R-TQ-s1": "coarse 6 (0.30), coarse 12 (0.85 >= 0.80): COARSE_JUMP at 12 (stop, evaluation, snapshot)",
    "R-T-s1": "coarse 6 (0.45 >= 0.40: per-step from 7), first >= 0.80 at 11: REACHED, s* 11",
    "M-KL-s2": "a_0 0.10 (M-KL-s1's end check); coarse 6 (0.28 >= 0.20: per-step from 7); s* 24",
    "R-TQ-s2": "a_0 0.15 (R-TQ-s1's coarse-jump check); coarse 6 (0.45): per-step from 7; s* 13",
    "R-T-s2": "a_0 0.25 >= 0.20: per-step from step 1; s* 6",
}


def designer_of(design):
    def designed(run, step, batch):
        return F(design[run][batch](step), 100)
    return designed


def sim_design(rows):
    """Designed values of the simulated-clock smoke from {run: (stage number, switch, s*)}: the target below the
    threshold before the switch, between the threshold and 0.80 from the switch, 0.80 at s*; the other batch
    constant (stage 1: 0.10, so a stage 2 starts at a_0 = 0.10)."""
    design = {}
    for name, (number, sw, ss) in rows.items():
        tgt, oth = ("batch1", "batch2") if number == 1 else ("batch2", "batch1")
        low, mid = (30, 50) if number == 1 else (10, 30)
        design[name] = {tgt: (lambda sw_, ss_, lo, mi: lambda q: lo if q < sw_ else (mi if q < ss_ else 80))(
            sw, ss, low, mid), oth: (lambda v: lambda q: v)(10 if number == 1 else 70)}
    return design


def sim_rows(name):
    """{run: (stage number, switch, s*)} of a simulated-clock scenario. hard: estimate_gpu_time's LATEST (every s* at
    S_max): with SIM_COSTS, R-T-s1 meets the 60-minute stop (CUT) and every stage 2 is NOT_RUN. soft: M-KL-s1 and
    R-TQ-s1 at S_max, R-T-s1 short (switch 12, s* 30): R-T-s1 ends after 55 minutes, so no stage 2 starts."""
    latest = {r[0]: (r[2], r[3], r[4]) for r in EST.scenario_rows("LATEST")}
    if name == "hard":
        return latest
    expected = {r[0]: (r[2], r[3], r[4]) for r in EST.scenario_rows("EXPECTED")}
    out = dict(expected)
    out.update({"M-KL-s1": latest["M-KL-s1"], "R-TQ-s1": latest["R-TQ-s1"], "R-T-s1": (1, 12, 30)})
    return out


SIM_SCENARIOS = ("hard", "soft")


# ------------------------------------------------------------------------------------------------------ outputs

def write_atomic(path, text):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def write_outputs(res, out_dir, note):
    out_dir.mkdir(parents=True, exist_ok=True)
    an = AN.analyze(res)
    body = dict(label=SD.SANDBOX_LABEL, **{k: v for k, v in res.items() if k != "label"})
    body["analysis"] = an
    write_atomic(out_dir / RESULT_JSON, json.dumps(plain(body), ensure_ascii=False, indent=1) + "\n")
    write_atomic(out_dir / SUMMARY_MD, AN.summary_md(res, an, note))


# ------------------------------------------------------------------------------------------------------ main

def main(argv=None):
    ap = argparse.ArgumentParser(prog="run_sb3.py")
    ap.add_argument("--inputs", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--sim-clock", choices=SIM_SCENARIOS, help="smoke only: the simulated GPU clock")
    a = ap.parse_args(argv)
    print(SD.SANDBOX_LABEL, flush=True)
    smoke, sim = a.smoke, a.sim_clock
    if sim and not smoke:
        raise SystemExit("REFUSED: --sim-clock is for the smoke run only")
    note = (SIM_NOTE % sim if sim else SMOKE_NOTE) if smoke else None
    if note:
        print(note, flush=True)
    out_dir = (SIM_DIR / sim if sim else SMOKE_DIR) if smoke else RESULTS_DIR
    if not smoke and any((out_dir / n).exists() for n in (RESULT_JSON, SUMMARY_MD)):
        raise SystemExit("REFUSED: %s already holds SB3 results (existing records are never overwritten)" % out_dir)
    if not outside_repo(a.work):
        raise SystemExit("REFUSED: --work %s is inside the repository" % a.work)
    refs = check_approval(smoke)
    log("Owner message %s committed in %s" % (OWNER_REL, ", ".join(refs)))
    work, inputs = Path(a.work).resolve(), Path(a.inputs).resolve()
    work.mkdir(parents=True, exist_ok=True)
    fz = FE.load(REPO)
    contract = CE.load(fz)
    TR.check_plan(contract)
    determinism = CP.set_determinism(contract)
    if smoke:
        device, device_rec, mode = "cpu", {"name": "cpu (smoke)", "total_memory": None}, M.smoke_mode(SMOKE_EVAL_UNITS)
    else:
        if not torch.cuda.is_available():
            raise SystemExit("REFUSED: the SB3 run trains on the GPU only (use --smoke on the CPU)")
        info = CP.check_device(fz, contract, M.FORMAL_MODE)      # ST8 of E2B: NVIDIA A100, >= 79 GiB, libraries
        device, device_rec, mode = "cuda", {"name": info["name"], "total_memory": info["total_memory"]}, M.FORMAL_MODE
    log("device %s" % device_rec["name"])
    ev = contract.v1b.evaluation
    res = {"smoke": note, "purpose": "SB3 (OWNER_MESSAGE.md): learning new facts with plain text and plain QA items "
           "mixed in -- D1 and D2 damage, retention; measured numbers for the E3 protocol",
           "started_utc": utc(), "command": sys.argv, "host": socket.gethostname(),
           "python": platform.python_version(), "torch": torch.__version__,
           "code_commit": git("rev-parse", "HEAD").stdout.strip(),
           "code_status_sb3": git("status", "--porcelain", "--", "metrix/sandbox/sb3").stdout,
           "code_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(HERE.glob("*.py"))},
           "frozen_e2b": {"protocol_frozen": fz.record.version, "freeze_commit": fz.record.commit},
           "determinism": determinism, "device": device_rec, "mode": mode.name,
           "plan": {"runs": [r.__dict__ for r in TR.RUNS],
                    "recipes": {k: r.__dict__ for k, r in TR.RECIPES.items()},
                    "stage_keys": {"%s%d" % k: v for k, v in TR.STAGE_KEY.items()},
                    "stages": {k: {"method": s.method, "parts": s.parts, "target": s.target, "s_max": s.s_max}
                               for k, s in contract.stages.items() if k in TR.STAGE_KEY.values()},
                    "checks": {"coarse": contract.checks.coarse, "threshold": contract.checks.threshold,
                               "stop_level": contract.checks.stop_level},
                    "learning_rate": contract.lr, "weight_decay": contract.weight_decay,
                    "anchor_lambda": contract.anchor_lambda, "extra_weight": TR.EXTRA_WEIGHT,
                    "batch": contract.batch, "warmup": contract.warmup, "seed": TR.SEED,
                    "stream_purposes": contract.streams.purposes, "evaluation_parts": list(P.EVAL_PARTS)},
           "limits": {"soft_seconds": TR.SOFT_SECONDS, "hard_seconds": TR.HARD_SECONDS,
                      "watchdog_seconds": TR.HARD_SECONDS + TR.WATCHDOG_GRACE,
                      "memory_fraction": TR.MEMORY_FRACTION, "estimate_safety": TR.SAFETY,
                      "default_estimates": TR.DEFAULT_ESTIMATE},
           "notes": ["values on DEV only; seed 101; no TEST file is generated or read (sb3_data TEST guard)",
                     "the stage-1 models are kept in CPU memory (no checkpoint on disk)",
                     "baselines are not rerun: E2B formal records F-stage1-101, A-stage1-101, F-seq-101, A-seq-101"],
           "runs": [], "end_reason": None, "exit_code": None}
    tr = contract.v1b.training
    tok = SD.load_tokenizer(fz, inputs)
    if smoke:
        rows, batches, qa_rows = SD.synthetic_data(fz, tok, tr.anchor_n_docs)
        qa = SD.prepare_qa_smoke(fz, tok, ev, rows, qa_rows)
        res["data_note"] = "合成数据（冒烟）：每批 %d 条 learned fact" % len(batches["batch1"])
        res["data"] = {"synthetic": True, "rows": {k: len(v) for k, v in rows.items()}}
    else:
        prep = SD.prepare_data_dir(fz, inputs, work / "data", log)
        rows = SD.load_rows(work / "data")
        batches = D.batches(fz, rows["facts.jsonl"])
        qa = SD.prepare_qa(fz, tok, ev, inputs, rows)
        res["data_note"] = ("E2B 非 TEST 文件（TRAIN、DEV），哈希等于 E2B 冻结的参考值与 E2B 第 1 步记录（%s）；批 1 / "
                            "批 2 sha256 %s… / %s…" % (prep["step1"]["record"], prep["batches"]["batch1"][:12],
                                                     prep["batches"]["batch2"][:12]))
        res["data"] = {"synthetic": False, "dir": str(work / "data"), "checked": prep}
    res["qa"] = dict(qa["info"])
    log("QA items: %d (%s); excluded %s" % (len(qa["items"]), qa["info"]["source"], qa["info"]["excluded"]))
    eval_rows = E.smoke_subset(rows, mode, ev)
    keep = {f["fact_id"] for f in eval_rows["facts.jsonl"]}
    eval_batches = {k: [f for f in v if f in keep] for k, v in batches.items()}
    b_rows = {k: D.batch_rows(rows["train_F.jsonl"], v) for k, v in batches.items()}
    seqs = T.encode_batches(tok, b_rows, tr.endoftext_id)
    if not smoke and any(len(v) != contract.streams.rows for v in seqs.values()):
        raise SystemExit("REFUSED: %r training sentences per batch" % ({k: len(v) for k, v in seqs.items()},))
    res["batches"] = {b: {"facts": len(v), "evaluated_facts": len(eval_batches[b]), "training_sentences": len(seqs[b])}
                      for b, v in batches.items()}
    # models and N
    if smoke:
        cfg, smoke_rec = MD.smoke_config(fz, inputs)
        res["model"] = {"smoke_model": smoke_rec}

        def load_base():
            return MD.smoke_model(cfg, device)
        n_model = load_base()
        n_sha = T.state_sha256(n_model)
        n_ev = E.evaluate_model(n_model, tok, rows, fz.v1b.templates, ev, mode, device, parts=P.EVAL_PARTS)
        del n_model
        n_units = {"d1": n_ev["d1"], "d2": n_ev["d2"]}
        n_sum = P.eval_summary(contract, eval_rows["facts.jsonl"], eval_batches, n_ev)[0]
        n_acq1 = n_sum["acq1"]
        n_src = "N = the smoke model, evaluated here"
        n_vals = {k: n_sum[k] for k in ("acq1", "acq2", "acc_unread", "acc_d2", "acc_c")}
        designer = designer_of(sim_design(sim_rows(sim)) if sim else SMOKE_DESIGN)
        a0_designed = (F(30, 100) if sim else SMOKE_A0)
        res["smoke_design"] = ({"scenario": sim, "runs (stage, switch, s*)": sim_rows(sim)} if sim
                               else SMOKE_PATHS)
    else:
        mdir = MD.model_dir(inputs)
        res["model"] = {"files_sha256": MD.check_model_dir(fz, mdir, weights=True),
                        "revision": fz.data_manifest["model"]["revision"]}

        def load_base():
            return T.load_model(mdir, device)
        n_units, n_acq1, n_sha, n_src = n_formal()
        n_vals = None
        designer, a0_designed = None, None
    res["n"] = {"acq1": n_acq1, "state_sha256": n_sha, "source": n_src}
    if n_vals is not None:
        res["n"]["smoke_values"] = n_vals
    if sim:
        clock = TR.SimClock(EST.SIM_COSTS)
        guard = TR.Guard(now=clock.now, sim=clock, watchdog=False)
        res["sim_costs"] = EST.SIM_COSTS
    else:
        guard = TR.Guard()
    memory = TR.Memory(device)

    def write():
        res["gpu_seconds"] = guard.seconds()
        res["written_utc"] = utc()
        res["memory_peaks"] = memory.peaks
        res["test_guard_refused"] = list(SD._GUARD["refused"])
        write_outputs(res, out_dir, note)

    ctx = TR.Context(contract=contract, mode=mode, tok=tok, rows=rows, templates=fz.v1b.templates,
                     facts=eval_rows["facts.jsonl"], eval_batches=eval_batches, seqs=seqs,
                     anchors=[r["ids"] for r in rows["anchor_text.jsonl"]],
                     qa={"seqs": qa["seqs"], "order": qa["order"]}, device=device, guard=guard, memory=memory,
                     load_base=load_base, n_eval=n_units, n_acq1=n_acq1, n_source=n_src, n_sha=n_sha,
                     designer=designer, a0_designed=a0_designed, verify_snapshots=smoke, log=log, write=write)
    log("batch 1: %d facts, batch 2: %d facts; stage 1 a_0 = %s (%s)" % (
        len(batches["batch1"]), len(batches["batch2"]), a0_designed if a0_designed is not None else n_acq1, n_src))
    code = 1
    try:
        guard.start()
        res["gpu_clock_started_utc"] = utc()
        log("GPU clock started")
        res["end_reason"] = TR.run_all(ctx, res["runs"])
        code = 0
    except TR.MemoryLimit as e:
        res["end_reason"], code = "memory limit: %s" % e, 3
    except Exception as e:                       # noqa: BLE001 -- recorded, then shown below
        res["end_reason"], code = "error: %s: %s" % (type(e).__name__, e), 1
        import traceback
        res["traceback"] = traceback.format_exc()
    finally:
        guard.stop_watchdog()
        res["exit_code"] = code
        res["ended_utc"] = utc()
        write()
        log("written %s and %s" % (shown(out_dir / RESULT_JSON), shown(out_dir / SUMMARY_MD)))
    log("end: %s; GPU clock %.0f s; exit %d" % (res["end_reason"], res["gpu_seconds"], code))
    if "traceback" in res:
        print(res["traceback"], file=sys.stderr, flush=True)
    return code


if __name__ == "__main__":
    sys.exit(main())
