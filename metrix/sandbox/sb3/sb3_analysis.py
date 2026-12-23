"""SANDBOX：不是证据

SB3 analysis (metrix/sandbox/sb3/OWNER_MESSAGE.md, part C item 3), from the run entries of sb3_train.run_all and the
E2B formal records of seed 101 (read only):

- per run: status, outcome, s*, steps, the stop value (the target at the end-point check), seconds per step, the
  memory peak (max_memory_reserved over every operation of the run), GPU seconds;
- at the stop (the full DEV evaluation; pipeline.eval_summary of E2B, damage relative to N's DEV units): Acq1, Acq2,
  unread, D1-all, D1-diff, D1-same (and every D1 domain in the JSON), D2 damage, D2c, acc_d2;
- side by side with the baselines (E2B formal, seed 101, DEV; not rerun, part A item 4): stage 1 against F-stage1-101
  and A-stage1-101, stage 2 against F-seq-101 and A-seq-101 (metrix/e2b/results/runs/<run>.json: stop and
  evaluation.summary); N's DEV values (metrix/e2b/results/n_dev_record.json summary);
- stage-2 retention of batch 1 = Acq1 at the stage-1 stop - Acq1 at the stage-2 stop (both from the full DEV
  evaluations; the baselines the same from their records);
- R-TQ: a D2 accuracy above N's (D2 damage < 0) is flagged on its own (训练同类题会抬高 D2，不能读作「没有损伤」);
- M-KL (the second Owner message of OWNER_MESSAGE.md, part A item 3): the means of KL_text and KL_ans over the 10
  steps up to the stop (the last 10 steps of the run's log, the stop step included; all of them when fewer).
Nothing here reads a TEST file (the files read are the ones above; sb3_data's TEST guard refuses the rest).
"""
import json
import statistics
from fractions import Fraction

import sb3_data as SD
import sb3_train as TR

RUNS_DIR = SD.REPO_ROOT / "metrix" / "e2b" / "results" / "runs"
N_RECORD = SD.REPO_ROOT / "metrix" / "e2b" / "results" / "n_dev_record.json"
BASELINES = {("F", 1): "F-stage1-101", ("A", 1): "A-stage1-101", ("F", 2): "F-seq-101", ("A", 2): "A-seq-101"}
BASELINE_NAMES = {"F": "F（E2B 正式，种子 101）", "A": "A（E2B 正式，种子 101）"}
VALUE_KEYS = ("acq1", "acq2", "acc_unread", "D1-all", "D1-diff", "D1-same", "D2", "d2c", "acc_d2")
D1_MAIN = ("D1-all", "D1-diff", "D1-same")
RTQ_FLAG = "R-TQ 的 D2 高于 N（D2 损伤 < 0）：在同类题上训练会抬高 D2，不能读作「没有损伤」"
KL_LAST = 10                                # M-KL: the steps up to the stop whose KL_text / KL_ans are averaged


def frac(x):
    """An exact value from the records ('p/q' strings in JSON, Fraction in memory); floats stay floats."""
    if x is None or isinstance(x, (Fraction, float)):
        return x
    if isinstance(x, int):
        return Fraction(x)
    return Fraction(x)


def rel(path):
    return str(path.relative_to(SD.REPO_ROOT))


def values_of(summary):
    """The reported values of one evaluation summary (pipeline.eval_summary with N)."""
    dmg = summary["damage"]
    out = {"acq1": frac(summary["acq1"]), "acq2": frac(summary["acq2"]), "acc_unread": frac(summary["acc_unread"]),
           "D2": dmg["D2"]["damage"], "d2c": summary.get("d2c"), "acc_d2": frac(summary["acc_d2"]),
           "acc_c": summary.get("acc_c")}
    for k in D1_MAIN:
        out[k] = dmg[k]["dnll"]
    out["d1_domains"] = {k: v["dnll"] for k, v in sorted(dmg.items()) if k.startswith("D1-") and k not in D1_MAIN}
    return out


def n_values(path=N_RECORD, run_n=None):
    """N's DEV values: E2B's formal N record (its state_sha256 must equal the one the run checked), or in the smoke
    run the smoke model's own values (run_n["smoke_values"]; the damage of the smoke runs is relative to it)."""
    zero = {"D1-all": 0.0, "D1-diff": 0.0, "D1-same": 0.0, "D2": 0.0, "d2c": 0.0}
    if run_n and run_n.get("smoke_values"):
        s = run_n["smoke_values"]
        return dict(source="the smoke model (evaluated in this run)", state_sha256=run_n.get("state_sha256"),
                    acq1=frac(s["acq1"]), acq2=frac(s["acq2"]), acc_unread=frac(s["acc_unread"]),
                    acc_d2=frac(s["acc_d2"]), acc_c=s["acc_c"], **zero)
    rec = json.loads(path.read_text(encoding="utf-8"))
    if rec.get("kind") != "n_dev" or rec.get("mode") != "formal":
        raise ValueError("%s is not E2B's formal N DEV record" % rel(path))
    if run_n and run_n.get("state_sha256") not in (None, rec["state_sha256"]):
        raise ValueError("the run's N state_sha256 differs from %s" % rel(path))
    s = rec["summary"]
    return dict(source=rel(path), state_sha256=rec["state_sha256"], acq1=frac(s["acq1"]), acq2=frac(s["acq2"]),
                acc_unread=frac(s["acc_unread"]), acc_d2=frac(s["acc_d2"]), acc_c=s["acc_c"], **zero)


def baseline(name, runs_dir=RUNS_DIR):
    """One E2B formal seed-101 run record: its stop and the summary of its full DEV evaluation."""
    path = runs_dir / ("%s.json" % name)
    rec = json.loads(path.read_text(encoding="utf-8"))
    if rec.get("kind") != "run" or rec.get("mode") != "formal" or rec.get("seed") != 101 or rec.get("run") != name:
        raise ValueError("%s is not the E2B formal record of %s" % (rel(path), name))
    st, ev = rec["stop"], rec["evaluation"]
    secs = [e["step_seconds"] for e in rec.get("log", []) if "step_seconds" in e]
    return {"run": name, "source": rel(path), "outcome": st["outcome"], "s_star": st["s_star"],
            "stop_step": st["stop_step"], "steps": st["steps_run"], "switch_step": st["switch_step"],
            "stop_value": frac(st["a_stop"]), "learning_rate": rec.get("learning_rate"),
            "step_seconds_mean": statistics.mean(secs) if secs else None,
            "evaluation_seconds": (rec.get("timing") or {}).get("evaluation"),
            "values": values_of(ev["summary"])}


def peak_reserved(run):
    return max((v["max_memory_reserved"] for v in (run.get("memory") or {}).values()), default=None)


def kl_last(run, n=KL_LAST):
    """M-KL: the means of the logged kl_text and kl_ans over the last n steps of the log (the steps up to the stop,
    the stop step included); None for a run without such steps (another recipe, not run, 0 steps)."""
    tail = [e for e in run.get("log") or [] if "kl_ans" in e][-n:]
    if not tail:
        return None
    return {"steps": [tail[0]["step"], tail[-1]["step"]], "n": len(tail),
            "kl_text": statistics.mean(e["kl_text"] for e in tail), "kl_ans": statistics.mean(e["kl_ans"] for e in tail)}


def run_row(run):
    ev = run.get("evaluation")
    return {"run": run["run"], "recipe": run.get("recipe"), "number": run.get("number"), "status": run.get("status"),
            "outcome": run.get("outcome"), "s_star": run.get("s_star"), "stop_step": run.get("stop_step"),
            "steps": run.get("steps_run"), "switch_step": run.get("switch_step"),
            "stop_value": frac(run.get("stop_value")), "a0": frac((run.get("start") or {}).get("a0")),
            "step_seconds": run.get("step_seconds"), "memory_peak_reserved": peak_reserved(run),
            "gpu_seconds": run.get("gpu_seconds"), "end": run.get("end"), "kl_last10": kl_last(run),
            "values": None if not ev else values_of(ev["summary"])}


def analyze(res, runs_dir=RUNS_DIR, n_path=N_RECORD):
    runs = res.get("runs", [])
    rows = [run_row(r) for r in runs]
    by = {r["run"]: r for r in rows}
    base = {"%s%d" % k: baseline(v, runs_dir) for k, v in BASELINES.items()}
    n = n_values(n_path, res.get("n"))
    retention = {}
    for name in TR.RECIPES:
        a, b = by.get("%s-s1" % name), by.get("%s-s2" % name)
        if a and b and a["values"] and b["values"]:
            retention[name] = {"stage1_acq1": a["values"]["acq1"], "stage2_acq1": b["values"]["acq1"],
                               "retention": a["values"]["acq1"] - b["values"]["acq1"]}
        else:
            retention[name] = {"stage1_acq1": a["values"]["acq1"] if a and a["values"] else None,
                               "stage2_acq1": None, "retention": None,
                               "why": "stage 2 has no evaluation (%s)" % (b["status"] if b else "absent")}
    for cfg in ("F", "A"):
        s1, s2 = base["%s1" % cfg], base["%s2" % cfg]
        retention["baseline_%s" % cfg] = {"stage1_acq1": s1["values"]["acq1"], "stage2_acq1": s2["values"]["acq1"],
                                          "retention": s1["values"]["acq1"] - s2["values"]["acq1"],
                                          "runs": [s1["run"], s2["run"]]}
    flags = []
    for r in rows:
        if r["recipe"] == "R-TQ" and r["values"] and r["values"]["acc_d2"] > n["acc_d2"]:
            flags.append({"run": r["run"], "acc_d2": r["values"]["acc_d2"], "acc_d2_N": n["acc_d2"],
                          "D2": r["values"]["D2"], "flag": RTQ_FLAG})
    return {"rows": rows, "baselines": base, "n": n, "retention": retention, "rtq_d2_flags": flags,
            "seconds_by_kind": seconds_by_kind(runs)}


def seconds_by_kind(runs):
    out = {}
    for r in runs:
        for k, v in (r.get("seconds") or {}).items():
            out[k] = out.get(k, 0.0) + v
    return out


# ------------------------------------------------------------------------------------------------------ summary

def f4(x):
    return "—" if x is None else "%.4f" % float(x)


def fq(x):
    """An exact value as decimal and fraction."""
    if x is None:
        return "—"
    return "%.4f（%s）" % (float(x), x) if isinstance(x, Fraction) else "%.4f" % x


def value_cells(v):
    if not v:
        return ["—"] * len(VALUE_KEYS)
    return [f4(v[k]) if k not in ("acq1", "acq2", "acc_unread", "acc_d2") else fq(v[k]) for k in VALUE_KEYS]


def gb(x):
    return "—" if x is None else "%.1f" % (x / 1e9)


def kl_cell(k):
    return "—" if not k else "%.4g / %.4g（第 %d–%d 步）" % (k["kl_text"], k["kl_ans"], k["steps"][0], k["steps"][1])


def summary_md(res, an, smoke_note=None):
    L = [SD.SANDBOX_LABEL, ""]
    if smoke_note:
        L += ["**%s**" % smoke_note, ""]
    qa = res.get("qa") or {}
    L += ["# SB3 结果摘要（%s）" % ("冒烟" if smoke_note else "A100"), "",
          "- 结束原因：%s；GPU 时钟 %.0f 秒（%s UTC 写出）；设备：%s" % (
              res.get("end_reason") or "尚未结束（运行中的中间写出）", res.get("gpu_seconds") or 0,
              res.get("written_utc"), (res.get("device") or {}).get("name")),
          "- 数据：%s" % res.get("data_note", "—"),
          "- 问答项：%s；%s 条；来源 sha256 %s；顺序：%s" % (qa.get("source", "—"), qa.get("items", "—"),
                                                 qa.get("source_sha256", "—"), qa.get("order_rule", "—")),
          "- 全部为 DEV、单种子（101）。停止规则为 E2B 冻结规则（粗检每 6 步；阶段 1 Acq1 ≥ 0.40、阶段 2 Acq2 ≥ 0.20 "
          "后逐步；第一次 ≥ 0.80 即停；S_max 160 / 120）。损伤均相对 N（%s）。" % an["n"]["source"], ""]
    L += ["## 运行", "",
          "| # | 运行 | 状态 | 结果 | 起点 a₀ | 转逐步 | s* | 步数 | 停止值 | 每步秒（均值 / 最大） | 显存峰值 reserved GB | GPU 秒 "
          "| M-KL：KL_text / KL_ans（停止处前 10 步均值） |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for i, r in enumerate(an["rows"], 1):
        ss = r.get("step_seconds") or {}
        L.append("| %d | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            i, r["run"], r["status"], r["outcome"] or "—", fq(r["a0"]),
            "—" if r["switch_step"] is None else r["switch_step"], "—" if r["s_star"] is None else r["s_star"],
            "—" if r["steps"] is None else r["steps"], fq(r["stop_value"]),
            "—" if not ss.get("n") else "%.3f / %.3f" % (ss["mean"], ss["max"]), gb(r["memory_peak_reserved"]),
            "—" if r["gpu_seconds"] is None else "%.0f" % r["gpu_seconds"], kl_cell(r["kl_last10"])))
    L += ["", "M-KL 的损失 = 事实损失 + λ ×（KL_text + KL_ans）：KL_text 为 4 段普通文本上 A 的 KL（位置 t ≥ 2 的 token "
          "平均），KL_ans 为 4 个问答提示各自在预测答案字母的那个位置上的 KL 的平均；最后一列为两者在停止处前 %d 步"
          "（含停止的那一步；不足 %d 步取全部）的平均，括号内为步的范围。" % (KL_LAST, KL_LAST)]
    L += [""] + ["- %s：%s" % (r["run"], r["end"]) for r in an["rows"] if r.get("end")]
    head = "| 模型 | 来源 | s*（步数） | 停止值 | Acq1 | Acq2 | unread | D1-all | D1-diff | D1-same | D2 损伤 | D2c | acc_d2 |"
    sep = "|---|---|---|---|---|---|---|---|---|---|---|---|---|"
    n = an["n"]
    for number, title in ((1, "阶段 1（学批 1）停止处，与基准并排（DEV）"), (2, "阶段 2（顺序学批 2，不复习）停止处，与基准并排（DEV）")):
        L += ["", "## %s" % title, "", head, sep]
        if number == 1:
            L.append("| N | %s | — | — | %s |" % (n["source"], " | ".join(value_cells(n))))
        for cfg in ("F", "A"):
            b = an["baselines"]["%s%d" % (cfg, number)]
            L.append("| %s %s | %s | %s（%s） | %s | %s |" % (
                BASELINE_NAMES[cfg], b["run"], b["source"], b["s_star"], b["steps"], fq(b["stop_value"]),
                " | ".join(value_cells(b["values"]))))
        for r in an["rows"]:
            if r["number"] == number:
                L.append("| SB3 %s | %s | %s（%s） | %s | %s |" % (
                    r["run"], r["status"], "—" if r["s_star"] is None else r["s_star"],
                    "—" if r["steps"] is None else r["steps"], fq(r["stop_value"]),
                    " | ".join(value_cells(r["values"]))))
    L += ["", "D1 列为 ΔNLL（相对 N，越大越差）；D2 损伤 = N 的 acc_d2 − 该模型的 acc_d2（越大越差）；D2c 为报告项。"
          "s* 为空而有停止值者为 COARSE_JUMP（粗检时已 ≥ 0.80）。"]
    L += ["", "## 阶段 2 的批 1 保持量（阶段 1 停止处 Acq1 − 阶段 2 停止处 Acq1）", "",
          "| 配方 | 阶段 1 停止处 Acq1 | 阶段 2 停止处 Acq1 | 保持量（下降） |", "|---|---|---|---|"]
    for k, v in an["retention"].items():
        label = {"baseline_F": "基准 F（F-stage1-101 → F-seq-101）",
                 "baseline_A": "基准 A（A-stage1-101 → A-seq-101）"}.get(k, k)
        L.append("| %s | %s | %s | %s |" % (label, fq(v["stage1_acq1"]), fq(v["stage2_acq1"]),
                                           fq(v["retention"]) if v["retention"] is not None else
                                           "—（%s）" % v.get("why", "")))
    L += ["", "## R-TQ 的 D2", ""]
    if an["rtq_d2_flags"]:
        for f in an["rtq_d2_flags"]:
            L.append("- **%s：acc_d2 %s > N 的 %s（D2 损伤 %s）。%s**" % (
                f["run"], fq(f["acc_d2"]), fq(f["acc_d2_N"]), f4(f["D2"]), f["flag"]))
    else:
        L.append("- R-TQ 没有 acc_d2 高于 N 的评测（或尚无评测）。注意：R-TQ 在与 D2 同格式的 MMLU 题上训练，即使 D2 "
                 "损伤低，也不能直接读作「没有损伤」。")
    L += ["", "## 时间与显存", "", "| 操作种类 | 合计秒 |", "|---|---|"]
    for k, v in sorted(an["seconds_by_kind"].items()):
        L.append("| %s | %.1f |" % (k, v))
    mem = res.get("memory_peaks") or {}
    if mem:
        L += ["", "| 操作种类 | max_memory_reserved（GB） | max_memory_allocated（GB） |", "|---|---|---|"]
        for k, v in sorted(mem.items()):
            L.append("| %s | %.2f | %.2f |" % (k, v["max_memory_reserved"] / 1e9, v["max_memory_allocated"] / 1e9))
    else:
        L += ["", "显存：CPU 运行，未测。"]
    L += ["", "注：SANDBOX 结果不参与任何 Gate，不进入任何正式结论（metrix/CLAUDE.md 第 11 节 b 款）；基准未重跑，取自 "
          "E2B 正式记录（种子 101，DEV）。"]
    return "\n".join(L) + "\n"
