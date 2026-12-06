"""SANDBOX：不是证据

SB1 (metrix/sandbox/sb1/OWNER_MESSAGE.md, Owner approval 2026-12-06 10:34 JST): does the first batch get forgotten
when two batches of facts are learned one after the other, by how much, and how do F-seq, F-replay and A-seq differ.
An exploratory sandbox run (metrix/CLAUDE.md section 11 b): no protocol, no Gate, not evidence.

  python metrix/sandbox/sb1/run_sb1.py --inputs DIR --work DIR           the A100 run (CUDA only)
  python metrix/sandbox/sb1/run_sb1.py --inputs DIR --work DIR --smoke   CPU smoke: smoke model, synthetic data

--inputs: the v1b inputs (RUNBOOK_A100_V1B.md section 3.4: qwen_tokenizer/, parcae_tokenizer/, anchor_source/,
d2_source/ (only the DEV parquet is opened), qwen_model/; the smoke run needs only qwen_tokenizer/ and
qwen_model/config.json). --work: outside the repository; the A100 run writes the generated data to <work>/data (no
checkpoint is written anywhere).

Order of the run: the Owner message committed (and, on the A100, in origin/metrix-e2); the v1b frozen files and
contract (metrix_e1v1b.frozen.load, contract.load); determinism as v1b (compute.set_determinism); the data (A100: the
v1b non-TEST data generated and checked against the v1b reference hashes, sb1_data.prepare_data_dir; smoke:
sb1_data.synthetic_data); the batch split (A100: equal to the committed batches/sb1_batches.json); the GPU clock
starts; N (the base model) evaluated once on DEV (the reference of every damage value); the arms F-seq, F-replay,
A-seq (sb1_train.run_arm), the results rewritten after N and after every arm.

Outputs (both start with "SANDBOX：不是证据"): A100 run metrix/sandbox/sb1/results/sb1_result.json and sb1_summary.md
(refused if either exists: existing records are never overwritten); smoke run metrix/sandbox/sb1/smoke/ (same names).
Exit: 0 complete or ended by the time limit (normal end); 3 stopped by the memory rule; 1 any other stop; results
written in every case once N's evaluation exists.
"""
import argparse
import json
import platform
import socket
import subprocess
import sys
import time
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import sb1_data as SD                                   # noqa: E402  (puts metrix/e1-v1b/src on sys.path)
import sb1_train as TR                                  # noqa: E402
import torch                                            # noqa: E402
from metrix_e1v1b import compute as CP                  # noqa: E402
from metrix_e1v1b import contract as C                  # noqa: E402
from metrix_e1v1b import evaluate as E                  # noqa: E402
from metrix_e1v1b import frozen as FZ                   # noqa: E402
from metrix_e1v1b import mode as M                      # noqa: E402
from metrix_e1v1b import models as MD                   # noqa: E402
from metrix_e1v1b import train as T                     # noqa: E402
from metrix_e1v1b.pipeline import eval_summary          # noqa: E402

REPO = SD.REPO_ROOT
OWNER_REL = "metrix/sandbox/sb1/OWNER_MESSAGE.md"
BRANCH = "metrix-e2"
RESULTS_DIR = HERE / "results"
SMOKE_DIR = HERE / "smoke"
RESULT_JSON, SUMMARY_MD = "sb1_result.json", "sb1_summary.md"
SMOKE_NOTE = "SMOKE — CPU smoke run: random small model, synthetic data, designed check values; not a result"
MOMENTS = (("stage1_end", "阶段 1 结束"), ("stage2_reach", "阶段 2 首次到达 0.80（未到达：步数上限）"),
           ("stage2_end", "阶段 2 结束"))


def shown(path):
    """A path for the log: relative to the repository when inside it (the output directories), else as given."""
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
    """metrix/CLAUDE.md 11 b: the Owner message is committed before the run (the A100 run: also in origin/metrix-e2),
    and the working-tree file is the committed one."""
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


def smoke_designer(n):
    """Smoke only: designed check values over a batch of n facts (the random model learns nothing, so the measured
    values would never take the paths of the schedule). 'reach': min(n, q) / n (0.50 at the coarse check q = n / 2,
    >= 0.80 at a fine check); 'never': min(n, q // 2) / n (stays below 0.80 up to the smoke S_max 24 = 0.75). The
    other batch: 0 in stage 1; in stage 2 the stage-1 end value (F-replay) or that value minus (q // 4) / n."""
    design = {"F-seq": ("reach", "reach"), "F-replay": ("never", "reach"), "A-seq": ("reach", "never")}

    def curve(kind, q):
        return Fraction(min(n, q if kind == "reach" else q // 2), n)

    def designed(arm, stage, q, stage1_acq1):
        if stage == 1:
            return curve(design[arm][0], q), Fraction(0)
        a1 = stage1_acq1[0] if arm == "F-replay" else max(Fraction(0), stage1_acq1[0] - Fraction(q // 4, n))
        return a1, curve(design[arm][1], q)
    return designed, {k: list(v) for k, v in design.items()}


# ------------------------------------------------------------------------------------------------------ outputs

def check_at(arm, stage, step):
    for c in arm["checks"]:
        if c["stage"] == stage and c["step"] == step:
            return c
    return None


def moment_rows(arm):
    """{moment: (evaluation, check at its step)} of an arm."""
    out = {}
    for ev in arm.get("evaluations", []):
        for mom in ev["moments"]:
            out[mom] = (ev, check_at(arm, ev["stage"], ev["step"]))
    return out


def fmt(x, digits=4):
    if x is None:
        return "—"
    if isinstance(x, Fraction):
        return "%.*f (%s)" % (digits, float(x), x)
    return "%.*f" % (digits, x)


def moment_label(key, arm, ev):
    """The moment of a row, with whether its stage reached Acq >= 0.80 (stages[...]["reached_step"])."""
    st = arm.get("stages", {})
    if key == "stage1_end":
        r = st.get("1", {}).get("reached_step")
        return "阶段 1 结束（%s）" % ("第 %d 步到达 0.80" % r if r is not None else "未到达 0.80，步数上限")
    if key == "stage2_reach":
        r = st.get("2", {}).get("reached_step")
        return ("阶段 2 首次到达 0.80" if r is not None else
                "阶段 2 未到达 0.80（步数上限；与阶段 2 结束为同一次评测）")
    return "阶段 2 结束" + ("（到达后再 %d 步）" % (ev["step"] - st["2"]["reached_step"])
                         if st.get("2", {}).get("reached_step") is not None else "")


def summary_md(res):
    lines = [SD.SANDBOX_LABEL, ""]
    if res.get("smoke"):
        lines += ["**%s**" % SMOKE_NOTE, ""]
    lines += ["# SB1 结果摘要（%s）" % ("冒烟" if res.get("smoke") else "A100"), "",
              "- 结束原因：%s；GPU 时钟 %.0f 秒（%s UTC 写出）；设备：%s" % (
                  res.get("end_reason") or "尚未结束（运行中的中间写出）", res.get("gpu_seconds") or 0,
                  res.get("written_utc"), res.get("device", {}).get("name")),
              "- 批 1 / 批 2：各 %s 条 learned fact（sha256 %s / %s）" % (
                  res["batches"]["batch1"]["n"], res["batches"]["batch1"]["sha256"][:12],
                  res["batches"]["batch2"]["sha256"][:12]),
              "- Acq1、Acq2：该时刻那次检查的值（检查与完整评测在同一步）；保留率 = 该时刻 Acq1 ÷ 阶段 1 结束时 Acq1；"
              "D1-diff = dNLL（相对 N，books、c4、wikitext）；D2 = Acc_D2(N) − Acc_D2(θ)（v1b 7.1）", ""]
    n = res.get("n_evaluation")
    lines += ["| arm | 时刻 | 阶段/步 | Acq1 | Acq2 | 保留率 | D1-diff | D2 |", "|---|---|---|---|---|---|---|---|"]
    if n:
        lines.append("| N | 训练前 | — | %s | %s | — | 0 | 0 |" % (fmt(n["acq1"]), fmt(n["acq2"])))
    for arm in res.get("arms", []):
        rows = moment_rows(arm)
        base = rows.get("stage1_end", (None, None))[1]
        for key, label in MOMENTS:
            if key not in rows:
                lines.append("| %s | %s | — | — | — | — | — | — |" % (arm["arm"], label))
                continue
            ev, ch = rows[key]
            label = moment_label(key, arm, ev)
            ret = None
            if ch is not None and base is not None and base["acq1"] != 0:
                ret = ch["acq1"] / base["acq1"]
            dmg = ev["summary"]["damage"]
            lines.append("| %s | %s | %d/%d | %s | %s | %s | %.5f | %s |" % (
                arm["arm"], label, ev["stage"], ev["step"], fmt(ch["acq1"]) if ch else "—",
                fmt(ch["acq2"]) if ch else "—", fmt(ret), dmg["D1-diff"]["dnll"], fmt(dmg["D2"]["damage"])))
    lines += ["", "| arm | 结束 | 阶段 1 步数 | 阶段 1 秒 | 阶段 2 步数 | 阶段 2 秒 | GPU 秒 | max_memory_reserved |",
              "|---|---|---|---|---|---|---|---|"]
    for arm in res.get("arms", []):
        st = arm.get("stages", {})
        mem = (arm.get("memory") or {}).get("max_memory_reserved")
        lines.append("| %s | %s | %s | %s | %s | %s | %.0f | %s |" % (
            arm["arm"], arm.get("ended"), st.get("1", {}).get("steps", "—"),
            "%.0f" % st["1"]["stage_seconds"] if "stage_seconds" in st.get("1", {}) else "—",
            st.get("2", {}).get("steps", "—"),
            "%.0f" % st["2"]["stage_seconds"] if "stage_seconds" in st.get("2", {}) else "—",
            arm.get("gpu_seconds") or 0, mem if mem is not None else "—"))
    return "\n".join(lines) + "\n"


def write_outputs(res, out_dir):
    out_dir.mkdir(parents=True, exist_ok=True)
    body = dict(label=SD.SANDBOX_LABEL, **{k: v for k, v in res.items() if k != "label"})
    (out_dir / RESULT_JSON).write_text(json.dumps(plain(body), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (out_dir / SUMMARY_MD).write_text(summary_md(res), encoding="utf-8")


# ------------------------------------------------------------------------------------------------------ main

def main(argv=None):
    ap = argparse.ArgumentParser(prog="run_sb1.py")
    ap.add_argument("--inputs", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--smoke", action="store_true")
    a = ap.parse_args(argv)
    print(SD.SANDBOX_LABEL, flush=True)
    smoke = a.smoke
    if smoke:
        print(SMOKE_NOTE, flush=True)
    out_dir = SMOKE_DIR if smoke else RESULTS_DIR
    if not smoke and any((out_dir / n).exists() for n in (RESULT_JSON, SUMMARY_MD)):
        raise SystemExit("REFUSED: %s already holds SB1 results (existing records are never overwritten)" % out_dir)
    if not outside_repo(a.work):
        raise SystemExit("REFUSED: --work %s is inside the repository" % a.work)
    refs = check_approval(smoke)
    log("Owner message %s committed in %s" % (OWNER_REL, ", ".join(refs)))
    work, inputs = Path(a.work).resolve(), Path(a.inputs).resolve()
    work.mkdir(parents=True, exist_ok=True)
    fz = FZ.load(REPO)
    contract = C.load(fz)
    determinism = CP.set_determinism(contract)
    if smoke:
        device, plan, eval_mode = "cpu", TR.SMOKE_PLAN, M.smoke_mode(1)
    else:
        if not torch.cuda.is_available():
            raise SystemExit("REFUSED: the SB1 run trains on the GPU only (use --smoke on the CPU)")
        device, plan, eval_mode = "cuda", TR.formal_plan(contract), M.FORMAL_MODE
    res = {"smoke": SMOKE_NOTE if smoke else None, "purpose": "SB1 (OWNER_MESSAGE.md): forgetting of batch 1 when "
           "batch 2 is learned next; F-seq, F-replay, A-seq; seed 707", "started_utc": utc(),
           "command": sys.argv, "host": socket.gethostname(), "python": platform.python_version(),
           "torch": torch.__version__, "code_commit": git("rev-parse", "HEAD").stdout.strip(),
           "code_status_sb1": git("status", "--porcelain", "--", "metrix/sandbox/sb1").stdout,
           "frozen_v1b": {"protocol_frozen": fz.record.version, "freeze_commit": fz.record.commit},
           "determinism": determinism, "plan": plan.__dict__,
           "limits": {"soft_seconds": TR.SOFT_SECONDS, "hard_seconds": TR.HARD_SECONDS,
                      "memory_fraction": TR.MEMORY_FRACTION, "estimate_safety": TR.SAFETY},
           "notes": ["warmup: the v1b contract's %d steps in each stage (two passes of a batch's 120 sentences at "
                     "batch 8)" % plan.warmup,
                     "F-replay stage 2: batch 8 = 4 sentences of batch 2 + 4 of batch 1 (a pass through batch 2 takes "
                     "30 steps instead of 15)",
                     "A-seq: the KL base is N in both stages; the anchor schedule restarts with each stage's steps",
                     "no checkpoint is written; every arm starts from the base weights loaded afresh"],
           "arms": [], "end_reason": None, "exit_code": None}
    # data
    if smoke:
        tok = SD.load_tokenizer(fz, inputs)
        rows = SD.synthetic_data(fz, tok, contract.training.anchor_n_docs)
        per_batch = SD.SMOKE_LEARNED_PER_CELL * len(fz.data_manifest["facts"]["relations"])   # 2 strata, 2 batches
        res["data"] = {"synthetic": True, "rows": {k: len(v) for k, v in rows.items()}}
    else:
        hashes = SD.prepare_data_dir(fz, inputs, work / "data", log)
        rows = SD.load_rows(work / "data")
        tok = SD.load_tokenizer(fz, inputs)
        per_batch = 120
        res["data"] = {"synthetic": False, "dir": str(work / "data"), "sha256_v1b_reference_checked": hashes}
    facts = rows["facts.jsonl"]
    split = SD.split_batches(facts, expect_per_batch=per_batch)
    brec = SD.batch_record(facts, split)
    if not smoke:
        SD.check_against_committed(brec)
        log("batches equal the committed %s" % SD.BATCHES_FILE.relative_to(REPO))
    res["batches"] = {b: {k: brec[b][k] for k in ("n", "sha256", "by_stratum", "by_relation")} for b in split}
    learned = set(split["batch1"]) | set(split["batch2"])
    questions = [q for q in rows["dev_qa.jsonl"] if q["fact_id"] in learned]
    log("batch 1: %d facts, batch 2: %d facts; %d DEV-QA questions per check" % (
        len(split["batch1"]), len(split["batch2"]), len(questions)))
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
    guard = TR.Guard()
    designer, design = smoke_designer(per_batch) if smoke else (None, None)
    if design:
        res["smoke_design"] = design
    code = 1
    try:
        guard.start()
        res["gpu_clock_started_utc"] = utc()
        TR.reset_peaks(device)
        if device == "cuda":
            info = CP.device_info()
            res["device"] = {"name": info["name"], "total_memory": info["total_memory"]}
        else:
            res["device"] = {"name": "cpu (smoke)", "total_memory": None}
        log("device %s; GPU clock started" % res["device"]["name"])
        t0 = time.perf_counter()
        n_model = load_base()
        guard.observe("load", time.perf_counter() - t0)
        t0 = time.perf_counter()
        n_ev = E.evaluate_model(n_model, tok, rows, fz.templates, contract.evaluation, eval_mode, device, split="dev",
                                parts=E.DEV_PARTS, batch_size=plan.eval_batch_size)
        n_sec = time.perf_counter() - t0
        guard.observe("eval", n_sec)
        guard.check_memory("N evaluation")
        n_summary, n_fs = eval_summary(contract, facts, n_ev, None)
        a1, a2 = TR.acq_by_batch(n_ev["qa"], split)
        res["n_evaluation"] = {"acq1": a1, "acq2": a2, "seconds": n_sec, "summary": n_summary,
                               "memory": TR.memory_peaks(device)}
        log("N: Acq1 %s, Acq2 %s, Acq %s; D1-all level %.4f; Acc_D2 %s; %.1f s" % (
            a1, a2, n_summary["acq"], n_summary["levels"]["D1-all"], n_summary["acc_d2"], n_sec))
        del n_model

        def write_partial():
            """An intermediate write (end_reason still None): the GPU clock and the time of this write."""
            res["gpu_seconds"] = guard.seconds()
            res["written_utc"] = utc()
            write_outputs(res, out_dir)

        write_partial()
        ctx = TR.ArmContext(contract=contract, plan=plan, tok=tok, rows=rows, batches=split, device=device,
                            guard=guard, load_base=load_base, eval_mode=eval_mode, templates=fz.templates,
                            n_eval=n_ev, n_fs=n_fs, designer=designer,
                            summarize=lambda ev: eval_summary(contract, facts, ev, (n_ev, n_fs))[0], log=log,
                            learned_questions=questions)
        for name, mcode, replay in TR.ARMS:
            arm = {}
            res["arms"].append(arm)
            try:
                TR.run_arm(ctx, name, mcode, replay, arm)
                log("%s done: GPU %.0f s (clock %.0f s)" % (name, arm["gpu_seconds"], guard.seconds()))
            finally:
                write_partial()
        res["end_reason"], code = "complete: three arms", 0
    except TR.TimeLimit as e:
        res["end_reason"], code = "time limit (normal end): %s" % e, 0
    except TR.MemoryLimit as e:
        res["end_reason"], code = "memory limit: %s" % e, 3
    except Exception as e:                       # noqa: BLE001 -- recorded, then re-raised below
        res["end_reason"], code = "error: %s: %s" % (type(e).__name__, e), 1
        import traceback
        res["traceback"] = traceback.format_exc()
    finally:
        res["gpu_seconds"] = guard.seconds()
        res["gpu_peak_reserved_seen"] = guard.peak_reserved
        res["ended_utc"] = res["written_utc"] = utc()
        res["exit_code"] = code
        if "n_evaluation" in res:
            write_outputs(res, out_dir)
            log("written %s and %s" % (shown(out_dir / RESULT_JSON), shown(out_dir / SUMMARY_MD)))
    log("end: %s; GPU clock %.0f s; exit %d" % (res["end_reason"], res["gpu_seconds"], code))
    if "traceback" in res:
        print(res["traceback"], file=sys.stderr, flush=True)
    return code


if __name__ == "__main__":
    sys.exit(main())
