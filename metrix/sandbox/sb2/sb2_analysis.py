"""SANDBOX：不是证据

SB2 analysis (metrix/sandbox/sb2/OWNER_MESSAGE.md: the preparation task, part B item 6, as revised by the script
revision task, part A item 3), computed from the run entries of sb2_train.run_all:

- the per-step series of a run: the target value at the switch step scored alone (the 240 questions of the target
  batch) and at every per-step check after it (a_0 at step 0 when the stage started at a_0 >= 0.70); it ends 12 steps
  after the first a >= 0.80 (or at S_max);
- Delta_k(p) = a(p + k) - a(p) over the per-step series, given for k = 1 and 3 in two segments by the start step p
  (revision A3): APPROACH ("a 在 [0.70, 0.80) 起步"): p before the first a >= 0.80 and 0.70 <= a(p) < 0.80; AFTER
  ("a >= 0.80 之后"): p at or after the first a >= 0.80 (the 12 steps after it, whatever a does there). An increment
  that starts before the first a >= 0.80 at a(p) < 0.70 (a fell back after the switch, or the switch step scored alone
  below 0.70) is in neither segment and is listed apart. Per segment: every value, maximum, median, minimum. Over the
  whole series (kept in the JSON): every Delta1, the maximum Delta_k for k = 1..6;
- all runs pooled: Delta1 and Delta3 of each segment and of the whole per-step series: the values with their counts,
  the maximum, the 95th percentile (nearest rank: the ceil(0.95 n)-th smallest value, exact) and the median;
- the per-step first a >= 0.80 of every run (the stop value of "check every step, stop at the first >= 0.80"; flagged
  when it fell on a coarse check, i.e. a jumped from < 0.70 to >= 0.80 within 6 steps and the first step with
  a >= 0.80 is not known), and the a 12 steps after it (the end of the run);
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

LEVEL = TR.SNAP                             # 0.80
SWITCH = TR.SWITCH                          # 0.70
SEGMENTS = ("approach", "after")
SEGMENT_NAMES = {"approach": "[0.70, 0.80) 起步", "after": "≥ 0.80 之后", "all": "整个逐步区"}
SEGMENT_KS = (1, 3)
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


def increments(series, k, starts=None):
    """[(q, a(q) - a(q - k))] over the per-step series, for the start steps q - k in `starts` (None: all)."""
    a = dict(series)
    return [(q, a[q] - a[q - k]) for q, _ in series if q - k in a and (starts is None or q - k in starts)]


def stats(vals):
    """max / median / min (exact) and the count of a list of Fractions."""
    return {"n": len(vals), "max": max(vals) if vals else None, "min": min(vals) if vals else None,
            "median": Fraction(statistics.median(vals)) if vals else None}


def deltas(series, kmax=6):
    """Whole series: Delta1 values [(q, a(q) - a(q - 1))], their max / median / min (exact), and the max Delta_k for
    k = 1..kmax."""
    d1 = increments(series, 1)
    vals = [d for _, d in d1]
    dk = {}
    for k in range(1, kmax + 1):
        ks = [d for _, d in increments(series, k)]
        dk[k] = max(ks) if ks else None
    s = stats(vals)
    return {"delta1": d1, "delta1_max": s["max"], "delta1_median": s["median"], "delta1_min": s["min"],
            "delta_k_max": dk, "delta3_max": dk.get(3), "n_delta1": len(vals)}


def segment_starts(series, first_step):
    """{"approach", "after", "neither"}: the start steps p of the per-step series in each (module docstring);
    first_step: the step of the first a >= 0.80 (None: never)."""
    out = {"approach": set(), "after": set(), "neither": set()}
    for p, a in series:
        if first_step is not None and p >= first_step:
            out["after"].add(p)
        elif SWITCH <= a < LEVEL:
            out["approach"].add(p)
        else:
            out["neither"].add(p)
    return out


def segments(series, first_step):
    """{segment: {"delta1": [(q, d)], "delta1_stats", "delta3": [...], "delta3_stats"}} for the two segments, and
    "neither": the Delta1 that start in neither."""
    starts = segment_starts(series, first_step)
    out = {}
    for seg in SEGMENTS:
        out[seg] = {}
        for k in SEGMENT_KS:
            inc = increments(series, k, starts[seg])
            out[seg]["delta%d" % k] = inc
            out[seg]["delta%d_stats" % k] = stats([d for _, d in inc])
    out["neither"] = {"delta1": increments(series, 1, starts["neither"])}
    return out


def percentile_95(vals):
    """Nearest rank: the ceil(0.95 n)-th smallest value (exact; None for no value)."""
    if not vals:
        return None
    return sorted(vals)[(95 * len(vals) + 99) // 100 - 1]


def distribution(vals):
    """{"n", "counts": [(value, count)] ascending, "max", "p95", "median"}."""
    counts = {}
    for v in vals:
        counts[v] = counts.get(v, 0) + 1
    s = stats(vals)
    return {"n": len(vals), "counts": sorted(counts.items()), "max": s["max"], "p95": percentile_95(vals),
            "median": s["median"]}


def pooled(analyses):
    """All runs pooled (module docstring): {segment or "all": {"delta1": distribution, "delta3": distribution}}."""
    out = {}
    for seg in SEGMENTS + ("all",):
        out[seg] = {}
        for k in SEGMENT_KS:
            vals = []
            for a in analyses:
                if "segments" not in a:
                    continue
                inc = increments(a["series"], k) if seg == "all" else a["segments"][seg]["delta%d" % k]
                vals += [d for _, d in inc]
            out[seg]["delta%d" % k] = distribution(vals)
    out["runs"] = [a["run"] for a in analyses if "segments" in a]
    return out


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
    first = run.get("first_080")
    out = {"run": run["run"], "status": run["status"], "series": series, "deltas": deltas(series),
           "segments": segments(series, None if first is None else first["step"]),
           "first_080": first, "after_080": run.get("after_080"),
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
    return {"runs": analyses, "pooled": pooled(analyses),
            "matching": matching(runs, [a for a in analyses if "e2_rule" in a], contract),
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


def x240(v):
    """An increment in questions out of 240 ('+4'); the exact fraction when it is not a multiple of 1/240."""
    n = v * 240
    return "%+d" % n if n.denominator == 1 else str(v)


def first_cell(f):
    if f is None:
        return "—"
    where = {"coarse": "（粗检，真正的第一步未知）", "start": "（起点 a₀）"}.get(f["at"], "")
    return "第 %d 步 %s%s" % (f["step"], f4(f["a"]), where)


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
          "a ≥ 0.70 后每 1 步只对目标批 240 问句打分；目标批的 a 第一次 ≥ 0.80 之后再训练 %d 步（每步检查）即停，"
          "或到 S_max 为止。" % TR.AFTER, ""]
    L += ["## 运行", "", "| # | 运行 | 状态 | 起点（a₀） | 转逐步 | 逐步检查下第一次 ≥ 0.80 的那一步的 a | "
          "0.80 之后第 %d 步的 a | 步数 | 检查次数 | GPU 秒 | 显存峰值（reserved，GB） |" % TR.AFTER,
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for i, r in enumerate(res.get("runs", []), 1):
        st = r.get("start", {})
        f12 = r.get("after_080")
        peak = max((v["max_memory_reserved"] for v in (r.get("memory") or {}).values()), default=None)
        L.append("| %d | %s | %s | %s（%s） | %s | %s | %s | %s | %s | %s | %s |" % (
            i, r["run"], r.get("status"),
            st.get("from") + ("" if st.get("step") is None else " 第 %d 步" % st["step"]), f4(st.get("a0")),
            "—" if r.get("switch_step") is None else r["switch_step"], first_cell(r.get("first_080")),
            "—" if f12 is None else "第 %d 步 %s" % (f12["step"], f4(f12["a"])),
            r.get("steps_run", "—"), len(r.get("checks", [])),
            "%.0f" % r["gpu_seconds"] if "gpu_seconds" in r else "—",
            "%.1f" % (peak / 1e9) if peak else "—"))
    ends = [(r["run"], r["end"]) for r in res.get("runs", []) if r.get("end")]
    L += [""] + ["- %s：%s" % e for e in ends]
    L += ["", "## 逐步区的增量（分两段）", "",
          "段按增量的起步步 p 划分：「[0.70, 0.80) 起步」= p 在第一次 ≥ 0.80 之前且 0.70 ≤ a(p) < 0.80；"
          "「≥ 0.80 之后」= p 在第一次 ≥ 0.80 那一步或之后（之后的 %d 步，不论 a 是否回落）。Δ1 = a(p+1) − a(p)，"
          "Δ3 = a(p+3) − a(p)。" % TR.AFTER, "",
          "| 运行 | 段 | Δ1 个数 | Δ1 最大 | Δ1 中位数 | Δ1 最小 | Δ3 个数 | Δ3 最大 | Δ3 中位数 | Δ3 最小 |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for a in an["runs"]:
        if "segments" not in a:
            continue
        for seg in SEGMENTS:
            s1, s3 = a["segments"][seg]["delta1_stats"], a["segments"][seg]["delta3_stats"]
            L.append("| %s | %s | %d | %s | %s | %s | %d | %s | %s | %s |" % (
                a["run"], SEGMENT_NAMES[seg], s1["n"], f4(s1["max"]), f4(s1["median"]), f4(s1["min"]), s3["n"],
                f4(s3["max"]), f4(s3["median"]), f4(s3["min"])))
    L += ["", "Δ1 的全部取值（终点步：增量×240）："]
    for a in an["runs"]:
        sg = a.get("segments")
        if not sg or not a["deltas"]["delta1"]:
            continue
        parts = ["%s：%s" % (SEGMENT_NAMES[seg], " ".join("%d:%s" % (q, x240(v)) for q, v in sg[seg]["delta1"]) or "—")
                 for seg in SEGMENTS]
        if sg["neither"]["delta1"]:
            parts.append("起步 < 0.70（两段都不计）：%s" % " ".join(
                "%d:%s" % (q, x240(v)) for q, v in sg["neither"]["delta1"]))
        L.append("- %s：%s" % (a["run"], "；".join(parts)))
    po = an.get("pooled") or {}
    L += ["", "## 全部运行合并的增量分布", "",
          "合并的运行：%s。第 95 百分位取最近秩（第 ⌈0.95 n⌉ 小的值）。" % ("、".join(po.get("runs", [])) or "无"), "",
          "| 增量 | 段 | 个数 | 最大 | 第 95 百分位 | 中位数 | 取值（增量×240：次数） |", "|---|---|---|---|---|---|---|"]
    for k in SEGMENT_KS:
        for seg in SEGMENTS + ("all",):
            d = po.get(seg, {}).get("delta%d" % k)
            if d is None:
                continue
            L.append("| Δ%d | %s | %d | %s | %s | %s | %s |" % (
                k, SEGMENT_NAMES[seg], d["n"], f4(d["max"]), f4(d["p95"]), f4(d["median"]),
                " ".join("%s：%d" % (x240(v), c) for v, c in d["counts"]) or "—"))
    L += ["", "各运行逐步检查下第一次 ≥ 0.80 的那一步的 a：%s" % ("；".join(
        "%s %s" % (a["run"], first_cell(a.get("first_080"))) for a in an["runs"] if "segments" in a) or "无")]
    L += ["", "## 停止规则", "",
          "| 运行 | 逐步、第一次 ≥ 0.80 的停止值 | 原规则（E2 冻结容差） | 原规则（每 3 步、容差 0.05） | 候选规则（≥ 0.70 后每 1 步、容差 0.10） |"
          " 原规则中假定 < 0.80 的未测检查步 |", "|---|---|---|---|---|---|"]
    for a in an["runs"]:
        if "e2_rule" not in a:
            continue
        cr = a["candidate_rule"]
        L.append("| %s | %s | %s（τ = %s） | %s | %s | %s |" % (
            a["run"], "—" if cr.get("s_star") is None else first_cell(
                {"step": cr["s_star"], "a": cr["a"], "at": cr.get("at")}),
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
          "单种子运行（种子 707、808、909）。"]
    return "\n".join(L) + "\n"
