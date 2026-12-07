"""SANDBOX：不是证据

SB2 (metrix/sandbox/sb2/OWNER_MESSAGE.md: the preparation task and the script revision task, Owner approvals
2026-12-07): near the target, how much does the learning quantity a rise per training step? Measured to set the check
interval and the tolerance of the next protocol version. An exploratory sandbox run (metrix/CLAUDE.md section 11 b):
no protocol, no Gate, not evidence.

  python metrix/sandbox/sb2/run_sb2.py --inputs DIR --work DIR                       the A100 run (CUDA only)
  python metrix/sandbox/sb2/run_sb2.py --inputs DIR --work DIR --smoke               CPU smoke, all 9 runs
  python metrix/sandbox/sb2/run_sb2.py --inputs DIR --work DIR --smoke --sim-clock   CPU smoke, simulated clock

--inputs: the non-TEST inputs (sb2_data.py fetch: qwen_tokenizer/, parcae_tokenizer/, anchor_source/, d2_source/ with
only the MMLU validation parquet) and qwen_model/ (the A100 run: config + weights; the smoke: config.json only).
--work: outside the repository; the A100 run writes the generated data to <work>/data. No checkpoint is written
anywhere (the start models of stages 2 and 3 are kept in CPU memory).

Order: the Owner message committed (A100: also in origin/metrix-e2); the E2 frozen files and contract
(metrix_e2.frozen_e2.load, contract_e2.load; the run plan checked against them, sb2_train.check_plan); determinism as E2
(compute.set_determinism); A100: the device check of E2 (compute.check_device in formal mode: NVIDIA A100, >= 79 GiB,
the library versions), else refused; the data (A100: the E2 non-TEST files generated and checked against the E2
reference hashes and E2 step 1's hashes, sb2_data.prepare_data_dir; smoke: sb2_data.synthetic_data); the GPU clock
starts; the nine runs (sb2_train.run_all). The results are rewritten after every run and at the end.

Outputs (both start with "SANDBOX：不是证据"): metrix/sandbox/sb2/results/sb2_result.json and sb2_summary.md (A100;
refused if either exists), smoke/ (smoke), smoke_timelimit/ (smoke with --sim-clock).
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

import sb2_data as SD                                   # noqa: E402  (puts metrix/e2/src on sys.path)
import sb2_train as TR                                  # noqa: E402
import sb2_analysis as AN                               # noqa: E402
import estimate_gpu_time as EST                         # noqa: E402
import torch                                            # noqa: E402
from metrix_e2 import compute as CP                     # noqa: E402
from metrix_e2 import contract_e2 as CE                 # noqa: E402
from metrix_e2 import data as D                         # noqa: E402
from metrix_e2 import evaluate as E                     # noqa: E402
from metrix_e2 import frozen_e2 as FE                   # noqa: E402
from metrix_e2 import mode as M                         # noqa: E402
from metrix_e2 import models as MD                      # noqa: E402
from metrix_e2 import train as T                        # noqa: E402

REPO = SD.REPO_ROOT
OWNER_REL = "metrix/sandbox/sb2/OWNER_MESSAGE.md"
BRANCH = "metrix-e2"
N_RECORD = REPO / "metrix" / "e2" / "results" / "n_dev_record.json"
RESULTS_DIR, SMOKE_DIR, SIM_DIR = HERE / "results", HERE / "smoke", HERE / "smoke_timelimit"
RESULT_JSON, SUMMARY_MD = "sb2_result.json", "sb2_summary.md"
SMOKE_NOTE = "SMOKE — CPU smoke run: random small model, synthetic data, designed check values; not a result"
SIM_NOTE = ("SMOKE — CPU smoke run with a simulated GPU clock (every operation advances it by the planning cost of "
            "estimate_gpu_time.COSTS; designed values follow estimate_gpu_time.SIM, the slow case: F-rep4 never "
            "reaches 0.80); tests the 55 / 60-minute rules; not a result")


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


def n_values_formal():
    """Stage 1's a_0: N's Acq1 (and Acq2) of E2's segment-1 DEV evaluation (read only)."""
    rec = json.loads(N_RECORD.read_text(encoding="utf-8"))
    if rec.get("kind") != "n_dev" or rec.get("mode") != "formal":
        raise SystemExit("REFUSED: %s is not E2's formal N DEV record" % shown(N_RECORD))
    vals = {"batch1": Fraction(rec["summary"]["acq1"]), "batch2": Fraction(rec["summary"]["acq2"])}
    return vals, "%s summary (E2 formal, state_sha256 %s...)" % (shown(N_RECORD), rec["state_sha256"][:12])


# ------------------------------------------------------------------------------------------------ smoke designs

SMOKE_N = {"batch1": 64, "batch2": 40}
SMOKE_DESIGN = {           # numerators over 240 of the designed check values, per run and batch, as functions of q
    "F-stage1-707": {"batch1": lambda q: min(236, 64 + 4 * q), "batch2": lambda q: 40},
    "F-seq-707": {"batch2": lambda q: min(232, 40 + 6 * q), "batch1": lambda q: 192 - q // 2},
    "F-cons-707": {"batch1": lambda q: min(236, 179 + 4 * q), "batch2": lambda q: 196 - q},
    "F-rep4-707": {"batch2": lambda q: min(160, 40 + q), "batch1": lambda q: 192 - q // 10},
    "F-rep1-707": {"batch2": lambda q: 40 + q if q <= 132 else 172 + (q - 132) // 2, "batch1": lambda q: 192 - q // 6},
    "F-stage1-808": {"batch1": lambda q: 64 + 5 * q if q <= 18 else 196 + (q - 24), "batch2": lambda q: 40},
    "A-stage1-707": {"batch1": lambda q: min(236, 64 + 3 * q), "batch2": lambda q: 40},
    "A-seq-707": {"batch2": lambda q: min(236, 40 + 8 * q), "batch1": lambda q: 193 - q // 3},
    "F-stage1-909": {"batch1": lambda q: 64 + 4 * q if q <= 32 else (188 if q == 33 else min(236, 160 + q)),
                     "batch2": lambda q: 40},
}
SMOKE_PATHS = {
    "F-stage1-707": "coarse -> switch at 30 -> first 0.80 at 32 (snapshot) -> 12 steps after it: end at 44",
    "F-seq-707": "starts from F-stage1-707 step 32; switch at 24 -> first 0.80 at 26 (snapshot) -> end at 38",
    "F-cons-707": "a_0 = 179/240 >= 0.70: per-step checks from step 1; first 0.80 at 4; end at 16",
    "F-rep4-707": "never 0.70: coarse checks to S_max 300",
    "F-rep1-707": "switch at 132, first 0.80 at 172: S_max 180 comes 8 steps after it (per-step checks to 180)",
    "F-stage1-808": "a jumps from 154/240 at 18 to 196/240 at 24: switch and first 0.80 on one coarse check; end at 36",
    "A-stage1-707": "arm A; switch at 36, first 0.80 at 43 (snapshot), end at 55",
    "A-seq-707": "arm A from A-stage1-707 step 43; switch at 18, first 0.80 at 19, end at 31",
    "F-stage1-909": "switch at 30, first 0.80 at 32, a falls back to 188/240 at 33 (the run goes on): end at 44",
}


def interp(points, q):
    """floor of the piecewise-linear function through integer points [(q, value)] (constant after the last)."""
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        if x0 <= q <= x1:
            return y0 + (y1 - y0) * (q - x0) // (x1 - x0)
    return points[-1][1]


def sim_design(scenario=EST.SIM):
    """Designed values of the simulated-clock smoke from an estimate_gpu_time scenario (default SIM; module docstring
    of that file): the target passes 160 at c0 - 6, 170 (>= 0.70) at c0, 192 (0.80) at f80 and 204 at the end
    (f80 + 12 or S_max); a run that never reaches 0.80 rises to 190 at S_max. The other batch is constant (40 in
    stage 1, 150 in stages 2, 3)."""
    starts = {r.name: r.start for r in TR.RUNS}
    stage_of = {r.name: r.stage for r in TR.RUNS}
    design = {}
    for row in scenario:
        name, method, number, s_max, c0, f80, _ = row
        end = EST.end_step(row)
        tgt = "batch2" if number == 2 else "batch1"
        oth = "batch1" if tgt == "batch2" else "batch2"
        if starts[name] is None:
            a0 = SMOKE_N[tgt]
        else:
            up = starts[name]
            a0 = 40 if CE.STAGE_NUMBER[stage_of[up]] == 1 else 150
        pts = [(0, a0)] + ([(c0 - 6, 160)] if c0 - 6 > 0 else []) + [(c0, 170)]
        pts += [(s_max, 190)] if f80 is None else [(f80, 192), (end, 204)]
        design[name] = {tgt: (lambda p: lambda q: interp(p, q))(pts), oth: (lambda v: lambda q: v)(
            40 if number == 1 else 150)}
    return design


def designer_of(design):
    def designed(run, step, batch):
        return Fraction(design[run][batch](step), 240)
    return designed


# ------------------------------------------------------------------------------------------------------ outputs

def write_atomic(path, text):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def write_outputs(res, contract, out_dir, note):
    out_dir.mkdir(parents=True, exist_ok=True)
    an = AN.analyze(res, contract)
    body = dict(label=SD.SANDBOX_LABEL, **{k: v for k, v in res.items() if k != "label"})
    body["analysis"] = an
    write_atomic(out_dir / RESULT_JSON, json.dumps(plain(body), ensure_ascii=False, indent=1) + "\n")
    write_atomic(out_dir / SUMMARY_MD, AN.summary_md(res, an, note))


# ------------------------------------------------------------------------------------------------------ main

def main(argv=None):
    ap = argparse.ArgumentParser(prog="run_sb2.py")
    ap.add_argument("--inputs", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--sim-clock", action="store_true", help="smoke only: the simulated GPU clock")
    a = ap.parse_args(argv)
    print(SD.SANDBOX_LABEL, flush=True)
    smoke, sim = a.smoke, a.sim_clock
    if sim and not smoke:
        raise SystemExit("REFUSED: --sim-clock is for the smoke run only")
    note = (SIM_NOTE if sim else SMOKE_NOTE) if smoke else None
    if note:
        print(note, flush=True)
    out_dir = (SIM_DIR if sim else SMOKE_DIR) if smoke else RESULTS_DIR
    if not smoke and any((out_dir / n).exists() for n in (RESULT_JSON, SUMMARY_MD)):
        raise SystemExit("REFUSED: %s already holds SB2 results (existing records are never overwritten)" % out_dir)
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
        device, device_rec = "cpu", {"name": "cpu (smoke)", "total_memory": None}
    else:
        if not torch.cuda.is_available():
            raise SystemExit("REFUSED: the SB2 run trains on the GPU only (use --smoke on the CPU)")
        info = CP.check_device(fz, contract, M.FORMAL_MODE)      # ST8 of E2: NVIDIA A100, >= 79 GiB, libraries
        device, device_rec = "cuda", {"name": info["name"], "total_memory": info["total_memory"]}
    log("device %s" % device_rec["name"])
    res = {"smoke": note, "purpose": "SB2 (OWNER_MESSAGE.md): the rise of the learning quantity per step near the "
           "target, to set the check interval and the tolerance of the next protocol version",
           "started_utc": utc(), "command": sys.argv, "host": socket.gethostname(),
           "python": platform.python_version(), "torch": torch.__version__,
           "code_commit": git("rev-parse", "HEAD").stdout.strip(),
           "code_status_sb2": git("status", "--porcelain", "--", "metrix/sandbox/sb2").stdout,
           "code_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(HERE.glob("*.py"))},
           "frozen_e2": {"protocol_frozen": fz.record.version, "freeze_commit": fz.record.commit},
           "determinism": determinism, "device": device_rec,
           "plan": {"runs": [r.__dict__ for r in TR.RUNS], "coarse": TR.COARSE, "switch": TR.SWITCH,
                    "first_level": TR.SNAP, "steps_after_first_level": TR.AFTER,
                    "stages": {k: {"method": s.method, "parts": s.parts, "target": s.target, "s_max": s.s_max,
                                   "tau_e2": s.tau_os} for k, s in contract.stages.items()},
                    "learning_rate": contract.lr, "weight_decay": contract.weight_decay,
                    "anchor_lambda": contract.anchor_lambda, "batch": contract.batch, "warmup": contract.warmup,
                    "stream_purposes": contract.streams.purposes, "qa_batch_size": E.part_batch_sizes()["qa"]},
           "limits": {"soft_seconds": TR.SOFT_SECONDS, "hard_seconds": TR.HARD_SECONDS,
                      "watchdog_seconds": TR.HARD_SECONDS + TR.WATCHDOG_GRACE,
                      "memory_fraction": TR.MEMORY_FRACTION, "estimate_safety": TR.SAFETY,
                      "default_estimates": TR.DEFAULT_ESTIMATE},
           "notes": ["values on DEV (learned facts of the two E2 batches); seeds 707, 808, 909 (not the formal 101, "
                     "202, 303); no TEST file is generated or read",
                     "the start models of stages 2 and 3 are kept in CPU memory (no checkpoint on disk)",
                     "coarse checks score the 480 questions once; per-step checks score only the target batch's 240"],
           "runs": [], "end_reason": None, "exit_code": None}
    # data
    tr = contract.v1b.training
    if smoke:
        tok = SD.load_tokenizer(fz, inputs)
        rows, batches = SD.synthetic_data(fz, tok, tr.anchor_n_docs)
        res["data_note"] = "合成数据（冒烟）：每批 %d 条 learned fact" % len(batches["batch1"])
        res["data"] = {"synthetic": True, "rows": {k: len(v) for k, v in rows.items()}}
        n_vals = {b: Fraction(v, 240) for b, v in SMOKE_N.items()}
        n_src = "designed (smoke)"
        designer = designer_of(sim_design() if sim else SMOKE_DESIGN)
        res["smoke_design"] = ("estimate_gpu_time.SIM (the slow case)" if sim else SMOKE_PATHS)
    else:
        prep = SD.prepare_data_dir(fz, inputs, work / "data", log)
        rows = SD.load_rows(work / "data")
        tok = SD.load_tokenizer(fz, inputs)
        batches = D.batches(fz, rows["facts.jsonl"])
        res["data_note"] = ("E2 非 TEST 文件（TRAIN、DEV），哈希等于 E2 冻结的参考值与 E2 第 1 步记录（%s）；批 1 / 批 2 "
                            "sha256 %s… / %s…" % (prep["step1"]["record"], prep["batches"]["batch1"][:12],
                                                  prep["batches"]["batch2"][:12]))
        res["data"] = {"synthetic": False, "dir": str(work / "data"), "checked": prep}
        n_vals, n_src = n_values_formal()
        designer = None
    questions = SD.batch_questions(rows["dev_qa.jsonl"], batches)
    b_rows = {k: D.batch_rows(rows["train_F.jsonl"], v) for k, v in batches.items()}
    seqs = T.encode_batches(tok, b_rows, tr.endoftext_id)
    if not smoke:
        want = {"batch1": 240, "batch2": 240, "learned": 480}
        got = {k: len(v) for k, v in questions.items()}
        if got != want or any(len(v) != contract.streams.rows for v in seqs.values()):
            raise SystemExit("REFUSED: %r questions, %r training sentences per batch" % (
                got, {k: len(v) for k, v in seqs.items()}))
    res["batches"] = {b: {"facts": len(v), "questions": len(questions[b]), "training_sentences": len(seqs[b])}
                      for b, v in batches.items()}
    res["n_values"] = {"values": n_vals, "source": n_src}
    log("batch 1: %d facts, batch 2: %d facts; %d DEV-QA questions per coarse check, %d per per-step check; stage 1 "
        "a_0 = %s (%s)" % (len(batches["batch1"]), len(batches["batch2"]), len(questions["learned"]),
                           len(questions["batch1"]), n_vals["batch1"], n_src))
    # models
    if smoke:
        cfg, smoke_rec = MD.smoke_config(fz, inputs)
        res["model"] = {"smoke_model": smoke_rec}

        def load_base():
            return MD.smoke_model(cfg, device)
    else:
        mdir = MD.model_dir(inputs)
        res["model"] = {"files_sha256": MD.check_model_dir(fz, mdir, weights=True),
                        "revision": fz.data_manifest["model"]["revision"]}

        def load_base():
            return T.load_model(mdir, device)
    if sim:
        clock = TR.SimClock(EST.COSTS)
        guard = TR.Guard(now=clock.now, sim=clock, watchdog=False)
        res["sim_costs"] = EST.COSTS
    else:
        guard = TR.Guard()
    memory = TR.Memory(device)

    def write():
        res["gpu_seconds"] = guard.seconds()
        res["written_utc"] = utc()
        res["memory_peaks"] = memory.peaks
        write_outputs(res, contract, out_dir, note)

    ctx = TR.Context(contract=contract, tok=tok, rows=rows, batches=batches, questions=questions, seqs=seqs,
                     anchors=[r["ids"] for r in rows["anchor_text.jsonl"]], device=device, guard=guard,
                     memory=memory, load_base=load_base, n_values=n_vals, n_source=n_src,
                     qa_batch_size=E.part_batch_sizes()["qa"], designer=designer, verify_snapshots=smoke, log=log,
                     write=write)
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
