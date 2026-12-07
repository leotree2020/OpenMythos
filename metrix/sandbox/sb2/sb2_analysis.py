"""SANDBOX：不是证据

SB2 analysis (metrix/sandbox/sb2/OWNER_MESSAGE.md, part B item 6), computed from the run entries of sb2_train.run_all:

- the per-step series of a run: the target value at the switch step scored alone (the 240 questions of the target
  batch) and at every per-step check after it (a_0 at step 0 when the stage started at a_0 >= 0.70);
- Delta1: a(q) - a(q - 1) over the per-step series, every value, its maximum and median; Delta_k maximum for k = 1..6
  (Delta3: any three consecutive steps);
- the per-step first a >= 0.80 (the stop value of "check every step, stop at the first >= 0.80"; flagged when it fell
  on a coarse check, i.e. a jumped from < 0.70 to >= 0.80 within 6 steps and the first step with a >= 0.80 is not
  known);
- the original rule simulated on the measured values with metrix_e2.train.CheckSchedule (stage 1 every 12 steps until
  a >= 1/2, then every 3; stages 2, 3 every 3 from step 3; stop at the first check >= 0.80): OVERSHOOT with the E2
  frozen tolerance of the stage (1/20 stage 1, 1/10 stages 2, 3) and with 0.05 for every stage (the message's
  "每 3 步、容差 0.05"). A check step of that schedule that SB2 did not measure lies in the coarse zone (before the
  first a >= 0.70, between two measured values < 0.70) and is taken as below 0.80 (listed); a check step after the
  last measured step: UNDETERMINED;
- the candidate rule (a >= 0.70: every step; tolerance 0.10; before 0.70 the SB2 coarse interval of 6): its stop is
  the per-step first a >= 0.80;
- matching: Acq2 at each rule's stop of F-rep4, F-rep1, A-seq minus F-seq's (|difference| <= 0.05: within the E2
  matching tolerance; one seed, DEV, not TEST);
- supplementary: for a check every k steps (k = 1, 2, 3, 6) at each phase of the per-step series, the stop value and
  the share of phases with a - 0.80 above 0.05 and above 0.10;
- the seconds of every check by kind, the memory peaks.
"""
import statistics
from fractions import Fraction

import sb2_data as SD                       # noqa: F401  (puts metrix/e2/src on sys.path)
import sb2_train as TR
from metrix_e2 import train as T

LEVEL = Fraction(4, 5)
TAU_LITERAL = Fraction(1, 20)
TAU_CANDIDATE = Fraction(1, 10)
PHASE_INTERVALS = (1, 2, 3, 6)
UNDETERMINED, START_ABOVE = "UNDETERMINED", "START_AT_OR_ABOVE_0.80"


def target_key(run):
    return "acq%s" % run["target_batch"][-1]


def measured(run):
    """{step: a} of the checks the schedule read (coarse: the 480-question value; per-step: the 240-question value),
    and {step: a} of the target scored alone at the switch step."""
    key, vals, alone = target_key(run), {}, {}
    for c in run.get("checks", []):
        if c["kind"] == "check_full":
            vals[c["step"]] = c[key]
        elif c["kind"] == "check_target":
            if "switch_rescore" in c.get("events", []):
                alone[c["step"]] = c[key]
            else:
                vals[c["step"]] = c[key]
    return vals, alone


def per_step_series(run):
    """[(q, a)] of the per-step zone (module docstring)."""
    sw = run.get("switch_step")
    if sw is None:
        return []
    vals, alone = measured(run)
    out = [(0, run["start"]["a0"])] if sw == 0 else [(sw, alone.get(sw, vals.get(sw)))]
    out += sorted((q, a) for q, a in vals.items() if q > sw)
    for (q0, _), (q1, _) in zip(out, out[1:]):
        if q1 != q0 + 1:
            raise ValueError("%s: the per-step series has a gap between steps %d and %d" % (run["run"], q0, q1))
    return out


def fl(x):
    return None if x is None else float(x)


def deltas(series, kmax=6):
    """Delta1 values [(q, a(q) - a(q - 1))], their max / median (exact), and the max Delta_k for k = 1..kmax."""
    a = dict(series)
    d1 = [(q, a[q] - a[q - 1]) for q, _ in series if q - 1 in a]
    vals = [d for _, d in d1]
    dk = {}
    for k in range(1, kmax + 1):
        ks = [a[q] - a[q - k] for q in a if q - k in a]
        dk[k] = max(ks) if ks else None
    return {"delta1": d1, "delta1_max": max(vals) if vals else None,
            "delta1_median": Fraction(statistics.median(vals)) if vals else None,
            "delta1_min": min(vals) if vals else None, "delta_k_max": dk, "delta3_max": dk.get(3),
            "n_delta1": len(vals)}


def e2_rule(run, checks, tau):
    """The original rule (module docstring) on run's measured values: {s_star, a, outcome, assumed_below_080,
    checks}."""
    a0, number, s_max = run["start"]["a0"], run["number"], run["s_max"]
    if number != 1 and a0 >= LEVEL:
        return {"s_star": 0, "a": a0, "outcome": START_ABOVE, "assumed_below_080": [], "checks": []}
    vals, _ = measured(run)
    last = max(vals) if vals else 0
    sw = run.get("switch_step")
    sch = T.CheckSchedule(checks, number, s_max, a0, tau)
    assumed = []
    for q in range(1, s_max + 1):
        if not sch.is_check(q):
            continue
        if q in vals:
            sch.record(q, vals[q])
        elif q < last and (sw is None or q < sw):
            assumed.append(q)            # coarse zone, between measured values below 0.70: taken as below 0.80
        else:
            return {"s_star": None, "a": None, "outcome": UNDETERMINED, "assumed_below_080": assumed,
                    "checks": sch.checks, "unmeasured_check": q}
        if sch.stopped:
            break
    if not sch.stopped:
        return {"s_star": None, "a": None, "outcome": UNDETERMINED, "assumed_below_080": assumed,
                "checks": sch.checks}
    a = dict(sch.checks)[sch.s_star] if sch.s_star is not None else None
    return {"s_star": sch.s_star, "a": a, "outcome": sch.outcome, "assumed_below_080": assumed, "checks": sch.checks}


def candidate_rule(run):
    f = run.get("first_080")
    if f is None:
        return {"s_star": None, "a": None, "outcome": T.NEVER if run.get("status") == TR.DONE else UNDETERMINED}
    return {"s_star": f["step"], "a": f["a"], "at": f["at"],
            "outcome": T.OVERSHOOT if f["a"] - LEVEL > TAU_CANDIDATE else T.REACHED}


def phases(series):
    """Supplementary (module docstring): {k: {"stops": [(phase, step, a)], "over_0.05", "over_0.10",
    "undetermined"}}; None when the series starts at or above 0.80."""
    if not series or series[0][1] >= LEVEL:
        return None
    out = {}
    for k in PHASE_INTERVALS:
        stops, over5, over10, und = [], 0, 0, 0
        for ph in range(k):
            hit = next(((q, a) for q, a in series if q % k == ph and a >= LEVEL), None)
            if hit is None:
                und += 1
                stops.append((ph, None, None))
                continue
            stops.append((ph, hit[0], hit[1]))
            over5 += hit[1] - LEVEL > TAU_LITERAL
            over10 += hit[1] - LEVEL > TAU_CANDIDATE
        out[k] = {"stops": stops, "phases": k, "over_0.05": over5, "over_0.10": over10, "undetermined": und}
    return out


def value_at(run, step, key):
    """The value of `key` (acq1 / acq2) measured at `step` (any check kind), else None."""
    for c in run.get("checks", []):
        if c["step"] == step and key in c:
            return c[key]
    if step == 0:
        return run["start"]["a0"] if target_key(run) == key else None
    return None


def analyze_run(run, contract):
    if run.get("status") in (None, TR.NOT_RUN):
        return {"run": run["run"], "status": run.get("status")}
    tau_e2 = contract.stages[run["stage"]].tau_os
    series = per_step_series(run)
    out = {"run": run["run"], "status": run["status"], "series": series, "deltas": deltas(series),
           "first_080": run.get("first_080"), "first_092": run.get("first_092"),
           "e2_rule": e2_rule(run, contract.checks, tau_e2),
           "e2_rule_literal": e2_rule(run, contract.checks, TAU_LITERAL),
           "candidate_rule": candidate_rule(run), "tau_e2": tau_e2, "phases": phases(series)}
    out["e2_rule"]["tau"], out["e2_rule_literal"]["tau"] = tau_e2, TAU_LITERAL
    out["candidate_rule"]["tau"] = TAU_CANDIDATE
    return out


def matching(runs, analyses, contract):
    """{rule: {X: {"x", "f_seq", "difference", "within_0.05"}}} for X in the E2 matching arms."""
    by = {r["run"].rsplit("-", 1)[0]: r for r in runs if r["run"].endswith("-707")}
    an = {a["run"].rsplit("-", 1)[0]: a for a in analyses if a["run"].endswith("-707")}
    tol = contract.metrics.match_tol
    out = {}
    for rule in ("e2_rule", "candidate_rule"):
        out[rule] = {}
        ref = an.get("F-seq", {}).get(rule)
        for x in contract.metrics.match_arms:
            got = an.get(x, {}).get(rule)
            row = {"x": None, "f_seq": None, "difference": None, "within_0.05": None}
            if ref and got and ref.get("s_star") is not None and got.get("s_star") is not None:
                vx = value_at(by[x], got["s_star"], "acq2")
                vf = value_at(by["F-seq"], ref["s_star"], "acq2")
                row.update(x=vx, f_seq=vf, x_step=got["s_star"], f_seq_step=ref["s_star"])
                if vx is not None and vf is not None:
                    row["difference"] = vx - vf
                    row["within_0.05"] = abs(vx - vf) <= tol
            out[rule][x] = row
    return out


def check_seconds(runs):
    by = {}
    for r in runs:
        for c in r.get("checks", []):
            by.setdefault(c["kind"], []).append(c["seconds"])
    return {k: {"n": len(v), "mean": statistics.mean(v), "median": statistics.median(v), "max": max(v)}
            for k, v in sorted(by.items())}


def step_seconds(runs):
    by = {}
    for r in runs:
        for e in r.get("log", []):
            by.setdefault(r["method"], []).append(e["seconds"])
    return {k: {"n": len(v), "mean": statistics.mean(v), "median": statistics.median(v), "max": max(v)}
            for k, v in sorted(by.items())}


def analyze(res, contract):
    runs = res.get("runs", [])
    analyses = [analyze_run(r, contract) for r in runs]
    return {"runs": analyses, "matching": matching(runs, [a for a in analyses if "e2_rule" in a], contract),
            "check_seconds": check_seconds(runs), "step_seconds": step_seconds(runs)}


# ------------------------------------------------------------------------------------------------------ summary

def f4(x):
    if x is None:
        return "—"
    return "%.4f" % float(x)


def fx(x):
    if x is None:
        return "—"
    return "%.4f (%s)" % (float(x), x) if isinstance(x, Fraction) else "%.4f" % x


def rule_cell(r):
    if r is None:
        return "—"
    if r.get("s_star") is None:
        return r["outcome"]
    return "%s：第 %d 步 %s" % (r["outcome"], r["s_star"], f4(r["a"]))


def summary_md(res, an, smoke_note=None):
    L = [SD.SANDBOX_LABEL, ""]
    if smoke_note:
        L += ["**%s**" % smoke_note, ""]
    L += ["# SB2 结果摘要（%s）" % ("冒烟" if smoke_note else "A100"), "",
          "- 结束原因：%s；GPU 时钟 %.0f 秒（%s UTC 写出）；设备：%s" % (
              res.get("end_reason") or "尚未结束（运行中的中间写出）", res.get("gpu_seconds") or 0,
              res.get("written_utc"), (res.get("device") or {}).get("name")),
          "- 数据：%s" % res.get("data_note", "—"),
          "- a = 该阶段目标批的学习量（阶段 1、3：Acq1；阶段 2：Acq2），DEV，单种子；粗检每 6 步对 480 问句打分；"
          "a ≥ 0.70 后每 1 步只对目标批 240 问句打分；到 a ≥ 0.92 或 S_max 为止。", ""]
    L += ["## 运行", "", "| # | 运行 | 状态 | 起点（a₀） | 转逐步 | 第一次 ≥ 0.80 | 第一次 ≥ 0.92 | 步数 | 检查次数 | GPU 秒 |"
          " 显存峰值（reserved，GB） |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for i, r in enumerate(res.get("runs", []), 1):
        st = r.get("start", {})
        f8, f9 = r.get("first_080"), r.get("first_092")
        peak = max((v["max_memory_reserved"] for v in (r.get("memory") or {}).values()), default=None)
        L.append("| %d | %s | %s | %s（%s） | %s | %s | %s | %s | %s | %s | %s |" % (
            i, r["run"], r.get("status"),
            st.get("from") + ("" if st.get("step") is None else " 第 %d 步" % st["step"]), f4(st.get("a0")),
            "—" if r.get("switch_step") is None else r["switch_step"],
            "—" if f8 is None else "第 %d 步 %s%s" % (f8["step"], f4(f8["a"]), "（粗检）" if f8["at"] == "coarse" else ""),
            "—" if f9 is None else "第 %d 步 %s" % (f9["step"], f4(f9["a"])),
            r.get("steps_run", "—"), len(r.get("checks", [])),
            "%.0f" % r["gpu_seconds"] if "gpu_seconds" in r else "—",
            "%.1f" % (peak / 1e9) if peak else "—"))
    ends = [(r["run"], r["end"]) for r in res.get("runs", []) if r.get("end")]
    L += [""] + ["- %s：%s" % e for e in ends]
    L += ["", "## 逐步区的每步增量", "",
          "| 运行 | 逐步区（步） | Δ1 个数 | Δ1 最大 | Δ1 中位数 | Δ1 最小 | Δ3 最大 | Δ2 / Δ6 最大 |", "|---|---|---|---|---|---|---|---|"]
    for a in an["runs"]:
        if "deltas" not in a:
            continue
        d, s = a["deltas"], a["series"]
        L.append("| %s | %s | %d | %s | %s | %s | %s | %s / %s |" % (
            a["run"], "%d–%d" % (s[0][0], s[-1][0]) if s else "—", d["n_delta1"], f4(d["delta1_max"]),
            f4(d["delta1_median"]), f4(d["delta1_min"]), f4(d["delta3_max"]), f4(d["delta_k_max"].get(2)),
            f4(d["delta_k_max"].get(6))))
    L += ["", "Δ1 的全部取值（步：增量×240）："]
    for a in an["runs"]:
        if a.get("deltas", {}).get("delta1"):
            L.append("- %s：%s" % (a["run"], " ".join("%d:%+d" % (q, round(v * 240)) for q, v in a["deltas"]["delta1"])))
    L += ["", "## 停止规则", "",
          "| 运行 | 逐步、第一次 ≥ 0.80 的停止值 | 原规则（E2 冻结容差） | 原规则（每 3 步、容差 0.05） | 候选规则（≥ 0.70 后每 1 步、容差 0.10） |"
          " 原规则中假定 < 0.80 的未测检查步 |", "|---|---|---|---|---|---|"]
    for a in an["runs"]:
        if "e2_rule" not in a:
            continue
        cr = a["candidate_rule"]
        L.append("| %s | %s | %s（τ = %s） | %s | %s | %s |" % (
            a["run"], "—" if cr.get("s_star") is None else "第 %d 步 %s%s" % (
                cr["s_star"], f4(cr["a"]), "（粗检，真正的第一步未知）" if cr.get("at") == "coarse" else ""),
            rule_cell(a["e2_rule"]), a["tau_e2"], rule_cell(a["e2_rule_literal"]), rule_cell(cr),
            ", ".join(str(q) for q in a["e2_rule"]["assumed_below_080"]) or "无"))
    L += ["", "## 匹配（停止时 Acq2 与 F-seq 之差；容差 0.05；单种子、DEV）", "",
          "| 规则 | X | X 的 Acq2（步） | F-seq 的 Acq2（步） | 差 | ≤ 0.05 |", "|---|---|---|---|---|---|"]
    for rule, label in (("e2_rule", "原规则（每 3 步）"), ("candidate_rule", "候选规则（逐步）")):
        for x, row in an["matching"][rule].items():
            L.append("| %s | %s | %s | %s | %s | %s |" % (
                label, x, "—" if row["x"] is None else "%s（%d）" % (f4(row["x"]), row["x_step"]),
                "—" if row["f_seq"] is None else "%s（%d）" % (f4(row["f_seq"]), row["f_seq_step"]),
                "—" if row["difference"] is None else "%+.4f" % float(row["difference"]),
                "—" if row["within_0.05"] is None else ("是" if row["within_0.05"] else "否")))
    L += ["", "## 补充：每 k 步检查、各相位的停止值（逐步区序列上模拟）", "",
          "| 运行 | k | 相位数 | 超 0.05 | 超 0.10 | 未定 | 各相位停止值 |", "|---|---|---|---|---|---|---|"]
    for a in an["runs"]:
        for k, p in sorted((a.get("phases") or {}).items()):
            L.append("| %s | %d | %d | %d | %d | %d | %s |" % (
                a["run"], k, p["phases"], p["over_0.05"], p["over_0.10"], p["undetermined"],
                " ".join("%d→%s" % (ph, "—" if q is None else "%d:%s" % (q, f4(v))) for ph, q, v in p["stops"])))
    L += ["", "## 时间与显存", "", "| 检查种类 | 次数 | 平均秒 | 中位秒 | 最大秒 |", "|---|---|---|---|---|"]
    names = {"check_full": "粗检（480 问句）", "check_target": "目标批（240 问句）", "check_other": "另一批（240 问句，0.80 处）"}
    for k, v in an["check_seconds"].items():
        L.append("| %s | %d | %.2f | %.2f | %.2f |" % (names.get(k, k), v["n"], v["mean"], v["median"], v["max"]))
    for k, v in an["step_seconds"].items():
        L.append("| 训练步 %s | %d | %.3f | %.3f | %.3f |" % (k, v["n"], v["mean"], v["median"], v["max"]))
    mem = res.get("memory_peaks") or {}
    if mem:
        L += ["", "| 操作种类 | max_memory_reserved（GB） | max_memory_allocated（GB） |", "|---|---|---|"]
        for k, v in sorted(mem.items()):
            L.append("| %s | %.2f | %.2f |" % (k, v["max_memory_reserved"] / 1e9, v["max_memory_allocated"] / 1e9))
    else:
        L += ["", "显存：CPU 运行，未测。"]
    sw = [(r["run"], r["switch_rescore"]) for r in res.get("runs", []) if r.get("switch_rescore")]
    if sw:
        L += ["", "转逐步那一步，目标批在 480 问句中打分与单独打分的比较："]
        for name, x in sw:
            L.append("- %s 第 %d 步：%s vs %s；判定不同的问句 %d / %d；分数最大差 %.3g" % (
                name, x["step"], f4(x["a_within_480"]), f4(x["a_alone"]), x["judgments_differ"], x["questions"],
                x["max_abs_score_difference"]))
    L += ["", "注：SANDBOX 结果不参与任何 Gate，不进入任何正式结论（metrix/CLAUDE.md 第 11 节 b 款）；全部为 DEV、"
          "种子 707 / 808 各一次。"]
    return "\n".join(L) + "\n"
