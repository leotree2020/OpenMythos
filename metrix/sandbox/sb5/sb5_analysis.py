"""SANDBOX：不是证据

SB5 analysis (metrix/sandbox/sb5/OWNER_MESSAGE.md part B item 4), from the run entries run_sb5.py writes and records
read only (E2B formal: metrix/e2b/results/runs/<run>.json and n_dev_record.json; SB3: metrix/sandbox/sb3/results/
sb3_result.json; SB4: the values run_sb5.py copied from sb4_result.json into res["sb4"]):

- per run: status, outcome, a_0 and where it comes from, the switch to per-step checks, s*, steps, the stop value,
  the end-point Acq1 / Acq2, seconds per step, the memory peak, GPU seconds;
- stage 2 side by side with E2B's F-seq, F-rep4 and A-seq at seeds 101 and 202 (DEV): the retention of batch 1 as E2B
  defines it (protocol 10.1, metrics.values): R = Acq1 of the stage-2 end (its full DEV evaluation), rho = (R - c) /
  (Acq1 of the stage-1 end - c) with c = N's Acq1 (metrics.rho; UNDEFINED when the denominator <= 0), and the drop
  (stage-1 Acq1 - R); Acq2; D1-all and D1-diff (delta NLL against N); D2 damage (N's acc_d2 - the model's); D2'
  (the accuracy with SB4's selected scoring and its damage against N's D2' accuracy of SB4; the baselines have none:
  "—"); switch and s* (steps);
- the stage-1 Acq1 of R-T-s1-101 is that of its one scoring of both batches at step 90 (it has no full evaluation:
  OWNER_MESSAGE.md B2 (1) / B3); in every E2B formal record the end-point check and the full evaluation give the same
  Acq1 and Acq2 (evaluation.full_minus_check_report_only = 0), which the stage-1 rows show for R-T-s1-202;
- stage 1 side by side: N, E2B F-stage1 / A-stage1 at 101 and 202, SB3 R-T-s1 (seed 101, s* 90), SB4 R-T (seed 101,
  90 steps, no checks), and SB5's two stage-1 runs;
- reproducibility (A100 only): R-T-s1-101's Acq1 / Acq2 at step 90 against SB3 R-T-s1's end-point check (the same
  recipe, seed, data and 90 steps; SB3's checks change no parameter and no random stream) and SB4 R-T's evaluation.
Nothing here reads a TEST file (the files read are the ones above; sb4_data's TEST guard refuses the rest).

  python metrix/sandbox/sb5/sb5_analysis.py metrix/sandbox/sb5/results/sb5_result.json
      recomputes the analysis from the JSON and compares it with the stored one (PASS when equal)
"""
import json
import sys
from fractions import Fraction
from pathlib import Path

_SB4 = str(Path(__file__).resolve().parent.parent / "sb4")
if _SB4 not in sys.path:                    # run as a script (RUN_ON_A100.md section 4), only sb5/ is on sys.path
    sys.path.insert(0, _SB4)

import sb4_data as SD                       # noqa: E402  (puts sb3 and metrix/e2b/src on sys.path)
import sb3_analysis as AN3                  # noqa: E402
from metrix_e2b import metrics as MT        # noqa: E402

E2B_RUNS = SD.E2B_RESULTS / "runs"
N_RECORD = SD.E2B_RESULTS / "n_dev_record.json"
SB3_RESULT = SD.SB3_DIR / "results" / "sb3_result.json"
BASELINES = {101: ("F-seq-101", "F-rep4-101", "A-seq-101"), 202: ("F-seq-202", "F-rep4-202", "A-seq-202")}
STAGE1_BASELINES = ("F-stage1-101", "F-stage1-202", "A-stage1-101", "A-stage1-202")
STAGE1_OF = {"F-seq": "F-stage1", "F-rep4": "F-stage1", "A-seq": "A-stage1"}
SB3_STAGE1 = "R-T-s1"
VALUE_KEYS = ("acq1", "acq2", "acc_unread", "D1-all", "D1-diff", "D1-same", "D2", "d2c", "acc_d2")
frac, rel, values_of = AN3.frac, AN3.rel, AN3.values_of


# ------------------------------------------------------------------------------------------------ records

def n_formal():
    """N's DEV record of E2B (read only): the D1 / D2 units (the damage reference), Acq1 (stage 1's a_0 and c of rho),
    the state_sha256 (checked at the first load) and its source."""
    rec = json.loads(N_RECORD.read_text(encoding="utf-8"))
    if rec.get("kind") != "n_dev" or rec.get("mode") != "formal":
        raise SystemExit("REFUSED: %s is not E2B's formal N DEV record" % rel(N_RECORD))
    units = {"d1": rec["units"]["d1"], "d2": rec["units"]["d2"]}
    return (units, Fraction(rec["summary"]["acq1"]), rec["state_sha256"],
            "%s summary (E2B formal, state_sha256 %s...)" % (rel(N_RECORD), rec["state_sha256"][:12]))


def records():
    """The committed records the analysis reads (their sha256 go into the result: run_sb5.main)."""
    names = STAGE1_BASELINES + tuple(n for s in BASELINES.values() for n in s)
    return [N_RECORD] + [E2B_RUNS / ("%s.json" % n) for n in names] + [SB3_RESULT]


_CACHE = {}


def e2b_run(name):
    """One E2B formal run record (any seed): its stop, start and the summary of its full DEV evaluation."""
    if name in _CACHE:
        return _CACHE[name]
    path = E2B_RUNS / ("%s.json" % name)
    rec = json.loads(path.read_text(encoding="utf-8"))
    if rec.get("kind") != "run" or rec.get("mode") != "formal" or rec.get("run") != name:
        raise ValueError("%s is not the E2B formal record of %s" % (rel(path), name))
    st, ev = rec["stop"], rec["evaluation"]
    out = {"run": name, "source": rel(path), "seed": rec["seed"], "outcome": st["outcome"], "s_star": st["s_star"],
           "stop_step": st["stop_step"], "steps": st["steps_run"], "switch_step": st["switch_step"],
           "stop_value": frac(st["a_stop"]), "a0": frac((rec.get("start") or {}).get("a0")),
           "end_check": {k: frac(st["end_check"][k]) for k in ("acq1", "acq2")},
           "full_minus_check": ev.get("full_minus_check_report_only"), "values": values_of(ev["summary"])}
    _CACHE[name] = out
    return out


def sb3_run(name, path=SB3_RESULT):
    """One run of SB3's A100 result (read only): seed, switch, s*, steps, the end-point check and the evaluation."""
    key = ("sb3", name, str(path))
    if key in _CACHE:
        return _CACHE[key]
    rec = json.loads(path.read_text(encoding="utf-8"))
    if rec.get("smoke"):
        raise ValueError("%s is a smoke output" % rel(path))
    r = next(x for x in rec["runs"] if x["run"] == name)
    ev = r.get("evaluation")
    out = {"run": name, "source": "%s (run %s)" % (rel(path), name), "seed": r.get("seed"), "outcome": r["outcome"],
           "s_star": r["s_star"], "steps": r.get("steps_run"), "switch_step": r.get("switch_step"),
           "stop_value": frac(r.get("stop_value")),
           "end_check": {k: frac(r["end_check"][k]) for k in ("acq1", "acq2")},
           "values": values_of(ev["summary"]) if ev else None}
    _CACHE[key] = out
    return out


def n_values(res):
    """N's DEV values (E2B's formal N record; smoke: the smoke model's own values) and N's D2' accuracy (SB4's N, the
    same items and method; None when SB4 has none)."""
    out = AN3.n_values(N_RECORD, res.get("n"))
    out["d2prime_acc"] = frac(((res.get("sb4") or {}).get("n") or {}).get("d2prime_acc"))
    return out


# ------------------------------------------------------------------------------------------------ rows

def peak_reserved(run):
    return max((v["max_memory_reserved"] for v in (run.get("memory") or {}).values()), default=None)


def end_values(run):
    """Acq1 / Acq2 at the run's end point: the end-point check (with checks), the both-batch scoring (run 1)."""
    ec = run.get("end_check") or {}
    return {k: frac(ec.get(k)) for k in ("acq1", "acq2")} if ec else None


def run_row(run):
    ev = run.get("evaluation")
    d2p = run.get("d2prime") or {}
    return {"run": run["run"], "number": run.get("number"), "seed": run.get("seed"), "stage_key": run.get("stage_key"),
            "checks_on": run.get("checks_on"), "status": run.get("status"), "outcome": run.get("outcome"),
            "start": (run.get("start") or {}).get("from"), "start_step": (run.get("start") or {}).get("step"),
            "a0": frac((run.get("start") or {}).get("a0")), "switch_step": run.get("switch_step"),
            "s_star": run.get("s_star"), "stop_step": run.get("stop_step"), "steps": run.get("steps_run"),
            "stop_value": frac(run.get("stop_value")), "end_check": end_values(run),
            "step_seconds": run.get("step_seconds"), "memory_peak_reserved": peak_reserved(run),
            "gpu_seconds": run.get("gpu_seconds"), "end": run.get("end"),
            "values": values_of(ev["summary"]) if ev else None,
            "d2prime_acc": frac(d2p.get("acc")), "d2prime_method": d2p.get("name")}


def retention(end_acq1, stage1_acq1, c):
    """E2B 10.1: R, rho (metrics.rho) and the drop (stage-1 Acq1 - R); None where a value is missing."""
    if end_acq1 is None or stage1_acq1 is None:
        return {"R": end_acq1, "stage1_acq1": stage1_acq1, "rho": None, "drop": None}
    r = MT.rho(end_acq1, stage1_acq1, c)
    return {"R": end_acq1, "stage1_acq1": stage1_acq1, "drop": stage1_acq1 - end_acq1,
            "rho": r["value"], "rho_float": r.get("float"), "rho_denominator": r["denominator"]}


def d2prime_damage(acc, n_acc):
    return None if acc is None or n_acc is None else n_acc - acc


def stage2_rows(res, rows, n):
    """SB5's stage-2 runs: the stage-1 Acq1 is the start's (run 1: its step-90 scoring; run 3: its evaluation; a
    ZERO_STEPS stage 2 ends at the start model, R = the start's Acq1)."""
    by = {r["run"]: r for r in rows}
    out = []
    for r in rows:
        if r["number"] != 2:
            continue
        up = by.get(r["start"])
        s1 = None
        if up is not None:
            s1 = up["values"]["acq1"] if up["values"] else (up["end_check"] or {}).get("acq1")
        end = r["values"]["acq1"] if r["values"] else None
        if r["outcome"] == "ZERO_STEPS" and end is None:
            end = s1
        row = {"model": "SB5 %s" % r["run"], "run": r["run"], "seed": r["seed"], "source": "this run",
               "status": r["status"], "stage1": r["start"], "switch_step": r["switch_step"], "s_star": r["s_star"],
               "steps": r["steps"], "values": r["values"], "d2prime_acc": r["d2prime_acc"],
               "d2prime_damage": d2prime_damage(r["d2prime_acc"], n["d2prime_acc"])}
        row.update(retention(end, s1, n["acq1"]))
        row["stage1_from"] = None if up is None else (
            "full DEV evaluation of %s" % up["run"] if up["values"] else
            "both-batch scoring of %s at step %s" % (up["run"], up["steps"]))
        out.append(row)
    return out


def baseline_rows(n):
    """E2B's F-seq, F-rep4, A-seq at seeds 101 and 202 (formal records; R and rho as metrics.values)."""
    out = []
    for seed in sorted(BASELINES):
        for name in BASELINES[seed]:
            b = e2b_run(name)
            s1 = e2b_run("%s-%d" % (STAGE1_OF[name.rsplit("-", 1)[0]], seed))
            row = {"model": "E2B %s" % name, "run": name, "seed": seed, "source": b["source"], "status": "DONE",
                   "stage1": s1["run"], "switch_step": b["switch_step"], "s_star": b["s_star"], "steps": b["steps"],
                   "values": b["values"], "d2prime_acc": None, "d2prime_damage": None,
                   "stage1_from": "full DEV evaluation of %s" % s1["run"]}
            row.update(retention(b["values"]["acq1"], s1["values"]["acq1"], n["acq1"]))
            out.append(row)
    return out


def stage1_rows(res, rows, n):
    out = [{"model": "N", "source": n["source"], "seed": None, "s_star": None, "steps": None,
            "values": {k: n[k] for k in VALUE_KEYS}, "d2prime_acc": n["d2prime_acc"], "d2prime_damage": None}]
    for name in STAGE1_BASELINES:
        b = e2b_run(name)
        out.append({"model": "E2B %s" % name, "source": b["source"], "seed": b["seed"], "s_star": b["s_star"],
                    "steps": b["steps"], "values": b["values"], "d2prime_acc": None, "d2prime_damage": None})
    if not res.get("smoke"):
        s3 = sb3_run(SB3_STAGE1)
        out.append({"model": "SB3 %s" % SB3_STAGE1, "source": s3["source"], "seed": s3["seed"], "s_star": s3["s_star"],
                    "steps": s3["steps"], "values": s3["values"], "d2prime_acc": None, "d2prime_damage": None})
    rt = (res.get("sb4") or {}).get("rt")
    if rt:
        vals = rt.get("values") or {}
        out.append({"model": "SB4 R-T", "source": (res.get("sb4") or {}).get("source"), "seed": rt.get("seed"),
                    "s_star": None, "steps": rt.get("steps"), "values": {k: frac(vals.get(k)) for k in VALUE_KEYS},
                    "d2prime_acc": frac(rt.get("d2prime_acc")),
                    "d2prime_damage": d2prime_damage(frac(rt.get("d2prime_acc")), n["d2prime_acc"])})
    for r in rows:
        if r["number"] != 1:
            continue
        v = r["values"]
        if v is None and r["end_check"]:
            v = {k: None for k in VALUE_KEYS}
            v.update(r["end_check"])
        out.append({"model": "SB5 %s" % r["run"], "source": "this run" + ("" if r["values"] else
                                                                          "（第 %s 步两批打分，无完整评测）" % r["steps"]),
                    "seed": r["seed"], "s_star": r["s_star"], "steps": r["steps"], "values": v, "status": r["status"],
                    "d2prime_acc": r["d2prime_acc"],
                    "d2prime_damage": d2prime_damage(r["d2prime_acc"], n["d2prime_acc"])})
    return out


def reproducibility(res, rows):
    """A100: R-T-s1-101 at step 90 against SB3 R-T-s1's end-point check and SB4 R-T's evaluation (Acq1, Acq2)."""
    if res.get("smoke"):
        return {"compared": False, "why": "smoke run: the smoke model has no reference record"}
    r1 = next((r for r in rows if r["run"] == "R-T-s1-101"), None)
    if r1 is None or not r1["end_check"]:
        return {"compared": False, "why": "R-T-s1-101 has no step-%s scoring" % (r1 or {}).get("steps")}
    out = {"compared": True, "steps": r1["steps"]}
    s3 = sb3_run(SB3_STAGE1)
    out["sb3"] = {"source": s3["source"], "step": s3["s_star"],
                  "values": {k: {"value": r1["end_check"][k], "reference": s3["end_check"][k],
                                 "equal": r1["end_check"][k] == s3["end_check"][k]} for k in ("acq1", "acq2")}}
    rt = (res.get("sb4") or {}).get("rt")
    if rt and rt.get("values"):
        out["sb4"] = {"source": (res.get("sb4") or {}).get("source"), "steps": rt.get("steps"),
                      "values": {k: {"value": r1["end_check"][k], "reference": frac(rt["values"][k]),
                                     "equal": r1["end_check"][k] == frac(rt["values"][k])} for k in ("acq1", "acq2")}}
    out["all_equal"] = all(v["equal"] for part in ("sb3", "sb4") if part in out for v in out[part]["values"].values())
    return out


def seconds_by_kind(runs):
    out = {}
    for r in runs:
        for k, v in (r.get("seconds") or {}).items():
            out[k] = out.get(k, 0.0) + v
    return out


def analyze(res):
    rows = [run_row(r) for r in res.get("runs", [])]
    n = n_values(res)
    return {"rows": rows, "n": n, "stage2": stage2_rows(res, rows, n), "baselines": baseline_rows(n),
            "stage1": stage1_rows(res, rows, n), "reproducibility": reproducibility(res, rows),
            "seconds_by_kind": seconds_by_kind(res.get("runs", []))}


# ------------------------------------------------------------------------------------------------------ summary

def f4(x):
    return "—" if x is None else "%.4f" % float(x)


def fq(x):
    """An exact value as decimal and fraction."""
    if x is None:
        return "—"
    return "%.4f（%s）" % (float(x), x) if isinstance(x, Fraction) else "%.4f" % x


def rho_cell(r):
    if r.get("rho") is None:
        return "—"
    if r["rho"] == MT.UNDEFINED:
        return "UNDEFINED（分母 %s）" % r["rho_denominator"]
    return fq(r["rho"])


def d2p_cell(acc, dmg):
    if acc is None:
        return "—"
    return "%s；损伤 %s" % (fq(acc), f4(dmg))


def steps_cell(r):
    s = r.get("s_star")
    return "%s（%s）" % ("—" if s is None else s, "—" if r.get("steps") is None else r["steps"])


def v(row, k):
    vals = row.get("values") or {}
    x = vals.get(k)
    return fq(x) if k in ("acq1", "acq2", "acc_d2") else f4(x)


def gb(x):
    return "—" if x is None else "%.1f" % (x / 1e9)


def summary_md(res, an, note=None):
    L = [SD.SANDBOX_LABEL, ""]
    if note:
        L += ["**%s**" % note, ""]
    n = an["n"]
    d2 = res.get("d2prime") or {}
    L += ["# SB5 结果摘要（%s）" % ("冒烟" if note else "A100"), "",
          "- 结束原因：%s；GPU 时钟 %.0f 秒（%s UTC 写出）；设备：%s" % (
              res.get("end_reason") or "尚未结束（运行中的中间写出）", res.get("gpu_seconds") or 0,
              res.get("written_utc"), (res.get("device") or {}).get("name")),
          "- 数据：%s" % res.get("data_note", "—"),
          "- D2'：%s（来源 %s）" % (("方法 %s %s" % (d2.get("number"), d2.get("name"))) if d2.get("status") == "selected"
                                 else d2.get("status", "—"), d2.get("source", "—")),
          "- 全部为 DEV。配方 R-T（F 的配置；每步 8 句事实 + 4 段普通文本，交叉熵，加权 1.0）。停止规则为 E2B 冻结规则（粗检每 "
          "6 步；阶段 1 Acq1 ≥ 0.40、阶段 2 Acq2 ≥ 0.20 后逐步；第一次 ≥ 0.80 即停；S_max：阶段 1 160、F-seq 120、"
          "F-rep4 200）。损伤均相对 N（%s）。基准不重跑（E2B 正式记录）。" % n["source"], ""]
    L += ["## 运行", "",
          "| # | 运行 | 种子 | 状态 | 结果 | 起点 | a₀ | 转逐步 | s* | 步数 | 停止值 | 终点 Acq1 / Acq2 | 每步秒（均值 / 最大） "
          "| 显存峰值 reserved GB | GPU 秒 |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for i, r in enumerate(an["rows"], 1):
        ss = r.get("step_seconds") or {}
        ec = r.get("end_check")
        L.append("| %d | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            i, r["run"], r["seed"], r["status"], r["outcome"] or "—",
            "—" if not r["start"] else ("%s 第 %s 步" % (r["start"], r["start_step"]) if r["start_step"] is not None
                                       else r["start"]),
            fq(r["a0"]), "—" if r["switch_step"] is None else r["switch_step"],
            "—" if r["s_star"] is None else r["s_star"], "—" if r["steps"] is None else r["steps"], fq(r["stop_value"]),
            "—" if not ec else "%s / %s" % (fq(ec["acq1"]), fq(ec["acq2"])),
            "—" if not ss.get("n") else "%.3f / %.3f" % (ss["mean"], ss["max"]), gb(r["memory_peak_reserved"]),
            "—" if r["gpu_seconds"] is None else "%.0f" % r["gpu_seconds"]))
    L += [""] + ["- %s：%s" % (r["run"], r["end"]) for r in an["rows"] if r.get("end")]
    head = ("| 模型 | 阶段 1 起点（Acq1） | R = 终点 Acq1 | ρ | 下降（阶段 1 Acq1 − R） | Acq2 | D1-all | D1-diff | D2 损伤 "
            "| D2'（acc；损伤） | 转逐步 | s*（步数） |")
    L += ["", "## 阶段 2：批 1 的保持与 E2B 基准并排（DEV）", "", head, "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for seed in sorted(BASELINES):
        for r in [x for x in an["baselines"] if x["seed"] == seed] + [x for x in an["stage2"] if x["seed"] == seed]:
            L.append("| %s | %s（%s） | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
                r["model"] + ("" if r.get("status") in (None, "DONE") else "（%s）" % r["status"]), r["stage1"] or "—",
                fq(r["stage1_acq1"]), fq(r["R"]), rho_cell(r), fq(r["drop"]), v(r, "acq2"), v(r, "D1-all"),
                v(r, "D1-diff"), v(r, "D2"), d2p_cell(r["d2prime_acc"], r["d2prime_damage"]),
                "—" if r["switch_step"] is None else r["switch_step"], steps_cell(r)))
    L += ["", "R、ρ 按 E2B 协议 10.1（metrics.values / metrics.rho）：R = 阶段 2 终点完整评测的 Acq1；ρ = (R − c) / (阶段 1 "
          "终点 Acq1 − c)，c = N 的 Acq1（%s）；分母 ≤ 0 为 UNDEFINED。R-T-s2-101 与 R-T-rep4-s2-101 的阶段 1 Acq1 取 "
          "R-T-s1-101 第 90 步的两批打分（该运行按 B2 (1) 不做检查、不做完整评测）；E2B 正式记录中终点检查与完整评测的 "
          "Acq1 / Acq2 全部相等（full_minus_check_report_only = 0）。D1 列为 ΔNLL（相对 N，越大越差）；D2 损伤 = N 的 "
          "acc_d2 − 该模型的 acc_d2；D2' 损伤 = N 的 D2' 准确率（SB4 的 N：%s）− 该模型的 D2' 准确率；基准没有 D2' 打分（—）。"
          % (fq(n["acq1"]), fq(n["d2prime_acc"]))]
    head1 = "| 模型 | 来源 | 种子 | s*（步数） | Acq1 | Acq2 | D1-all | D1-diff | D2 损伤 | acc_d2 | D2'（acc；损伤） |"
    L += ["", "## 阶段 1（学批 1）并排（DEV）", "", head1, "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in an["stage1"]:
        L.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            r["model"] + ("" if r.get("status") in (None, "DONE") else "（%s）" % r["status"]), r["source"],
            "—" if r["seed"] is None else r["seed"], "—" if r["model"] == "N" else steps_cell(r), v(r, "acq1"),
            v(r, "acq2"), v(r, "D1-all"), v(r, "D1-diff"), v(r, "D2"), v(r, "acc_d2"),
            d2p_cell(r["d2prime_acc"], r["d2prime_damage"])))
    rp = an["reproducibility"]
    L += ["", "## 可复现性：R-T-s1-101 第 90 步", ""]
    if not rp.get("compared"):
        L.append("- 未比较：%s" % rp.get("why"))
    else:
        for part, title in (("sb3", "SB3 R-T-s1 的终点检查（第 %s 步）"), ("sb4", "SB4 R-T 的完整评测（%s 步）")):
            if part in rp:
                x = rp[part]
                L.append("- 与 %s（%s）：%s" % (title % (x.get("step") or x.get("steps")), x["source"], "；".join(
                    "%s %s vs %s（%s）" % (k, fq(c["value"]), fq(c["reference"]), "相等" if c["equal"] else "不等")
                    for k, c in x["values"].items())))
        L.append("- 全部相等：%s" % ("是" if rp["all_equal"] else "否"))
    sk = an["seconds_by_kind"]
    L += ["", "## GPU 时间（按操作类别，秒）", "", "| 类别 | 秒 |", "|---|---|"]
    L += ["| %s | %.1f |" % (k, sk[k]) for k in sorted(sk)]
    L += ["", "SANDBOX：不是证据。结果不参与任何 Gate，不进入任何正式结论（metrix/CLAUDE.md 第 11 节 b 款）。", ""]
    return "\n".join(L)


# ------------------------------------------------------------------------------------------------------ CLI

def _plain(obj):
    return json.loads(json.dumps(obj, default=str, ensure_ascii=False))


def main(argv=None):
    """Recompute the analysis of a written sb5_result.json and compare it with the stored one (equal: PASS)."""
    a = list(sys.argv[1:] if argv is None else argv)
    if len(a) != 1:
        raise SystemExit("usage: sb5_analysis.py RESULT_JSON")
    SD.install_test_guard()
    print(SD.SANDBOX_LABEL)
    res = json.loads(Path(a[0]).read_text(encoding="utf-8"))
    stored = res.get("analysis")
    got = _plain(_strings(analyze(res)))
    ok = stored is not None and got == _plain(stored)
    print("analysis recomputed from %s: %s" % (a[0], "equal to the stored one" if ok else "DIFFERENT"))
    print("RESULT: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def _strings(obj):
    """As the run writes it (run_sb4.plain): exact fractions as 'p/q' strings."""
    if isinstance(obj, Fraction):
        return str(obj)
    if isinstance(obj, dict):
        return {str(k): _strings(x) for k, x in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_strings(x) for x in obj]
    return obj


if __name__ == "__main__":
    sys.exit(main())
