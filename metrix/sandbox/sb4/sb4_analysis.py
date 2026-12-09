"""SANDBOX：不是证据

SB4 analysis (metrix/sandbox/sb4/OWNER_MESSAGE.md part A items 5 and 7), from the model entries run_sb4.py writes:

- the table: rows N, F, A, R-T; columns Acq1, D1-diff, D2 (the current D2: acc_d2), the median letter mass, D2' (the
  accuracy with the selected scoring, if one was selected), GSM8K, IFEval strict and loose; for F, A, R-T each value
  with its difference from N (this run's N) and the 95% interval of the difference; for every model the 95% interval
  of the GSM8K, IFEval, D2 and D2' accuracies and of the median letter mass (interval_of);
- the reproducibility checks (part A item 5): F and A against their E2B formal records (metrix/e2b/results/runs/
  F-stage1-101.json, A-stage1-101.json: the state_sha256 at the end, every evaluation unit, Acq1 / Acq2 / acc_d2 / D1 /
  D2 of the summary), R-T against SB3's R-T-s1 (metrix/sandbox/sb3/results/sb3_result.json: its evaluation units and
  summary); N's D2 scores against E2B's N record (metrix/e2b/results/n_dev_record.json). A difference is shown, never a
  stop;
- the times of every evaluation per model (GPU clock seconds per operation kind).

Intervals (all 95% percentile intervals, 10,000 replicates, E2B's bootstrap seed, metrix_e2b.stats functions; purposes
'SB4:<what>:<model>-N' for a difference, 'SB4:<what>:<model>' for a value):
  Acq1 difference       stats.paired_fact_bootstrap over the batch-1 facts (stratified by stratum, E2B section 8);
  D1-diff difference    stats.d1_bootstrap over the D1 windows of the D1-diff domains (per-window NLL difference);
  per-item accuracies   stats.d2_bootstrap over the per-item 0/1 values (a value) or their paired differences (D2,
                        D2', GSM8K, IFEval strict / loose; GSM8K / IFEval over the items both models have);
  median letter mass    sb4_eval.median_bootstrap (items resampled in pairs).
They are computed once the GPU clock has stopped (run_sb4.py; CPU work only) and can be recomputed from the JSON:

  python metrix/sandbox/sb4/sb4_analysis.py metrix/sandbox/sb4/results/sb4_result.json     (prints PASS when equal)
"""
import json
import math
import statistics
import sys
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace

import sb4_data as SD
import sb4_eval as EV
from metrix_e2b import stats as S

MODEL_ORDER = ("N", "F", "A", "R-T")
E2B_RUNS = SD.E2B_RESULTS / "runs"
N_RECORD = SD.E2B_RESULTS / "n_dev_record.json"
SB3_RESULT = SD.SB3_DIR / "results" / "sb3_result.json"
REFERENCES = {"F": ("e2b", "F-stage1-101"), "A": ("e2b", "A-stage1-101"), "R-T": ("sb3", "R-T-s1")}
SUMMARY_EXACT = ("acq1", "acq2", "acc_d2", "acc_unread")
SUMMARY_D1 = ("D1-all", "D1-diff", "D1-same")
COLUMNS = (("acq1", "Acq1"), ("d1_diff", "D1-diff（ΔNLL）"), ("d2", "D2 现行（acc_d2）"),
           ("mass", "字母概率之和中位数"), ("d2prime", "D2'"), ("gsm8k", "GSM8K"),
           ("ifeval_strict", "IFEval strict"), ("ifeval_loose", "IFEval loose"))


def rel(path):
    try:
        return str(Path(path).resolve().relative_to(SD.REPO_ROOT))
    except ValueError:
        return str(path)


def frac(x):
    if x is None or isinstance(x, (Fraction, float)):
        return x
    return Fraction(x)


def stats_of(res):
    st = res["statistics"]
    return SimpleNamespace(n_boot=st["n_boot"], bootstrap_seed=st["bootstrap_seed"], strata=tuple(st["strata"]))


def by_name(res):
    return {m["name"]: m for m in res.get("models", [])}


# ------------------------------------------------------------------------------------------------ per-item values

def ev_units(m):
    return (m.get("evaluation") or {}).get("units")


def acq1_scores(m):
    u = ev_units(m)
    return None if u is None else {f: Fraction(v) for f, v in u["scores"].items()}


def d2_correct(m):
    u = ev_units(m)
    return None if u is None else S.item_correct(u["d2"])


def masses(m):
    return m.get("letter_mass")


def d2prime_correct(m):
    d = m.get("d2prime")
    return None if not d or not d.get("rows") else [1 if r["correct"] else 0 for r in d["rows"]]


def gen_values(m, part, key):
    """{item id: 0/1} of the GSM8K rows ('correct') or IFEval rows ('strict' / 'loose') done."""
    d = m.get(part)
    if not d or not d.get("rows"):
        return None
    idk = "row" if part == "gsm8k" else "key"
    return {r[idk]: 1 if r[key] else 0 for r in d["rows"]}


def paired(a, b):
    """Two {item: value} dicts -> (values of a, values of b) over the items both have, in a's order."""
    keys = [k for k in a if k in b]
    return [a[k] for k in keys], [b[k] for k in keys]


# ------------------------------------------------------------------------------------------------ point values

def point_values(res, m):
    """The table values of one model (None where the part was not done)."""
    ev = m.get("evaluation") or {}
    summ = ev.get("summary") or {}
    out = {"acq1": frac(summ.get("acq1")), "d1_diff": None, "d2": frac(summ.get("acc_d2")), "mass": None,
           "d2prime": None, "gsm8k": None, "ifeval_strict": None, "ifeval_loose": None}
    if "damage" in summ:
        out["d1_diff"] = summ["damage"]["D1-diff"]["dnll"]
    elif summ and m["name"] == "N":
        out["d1_diff"] = 0.0
    if masses(m):
        out["mass"] = statistics.median(masses(m))
    c = d2prime_correct(m)
    if c:
        out["d2prime"] = Fraction(sum(c), len(c))
    for col, part, key in (("gsm8k", "gsm8k", "correct"), ("ifeval_strict", "ifeval", "strict"),
                           ("ifeval_loose", "ifeval", "loose")):
        v = gen_values(m, part, key)
        if v:
            out[col] = Fraction(sum(v.values()), len(v))
    return out


def counts(m):
    """Number of items behind each per-item value (a CUT model may have fewer)."""
    return {"d2": len(d2_correct(m) or []), "mass": len(masses(m) or []), "d2prime": len(d2prime_correct(m) or []),
            "gsm8k": len(gen_values(m, "gsm8k", "correct") or {}), "ifeval": len(gen_values(m, "ifeval", "strict")
                                                                              or {})}


# ------------------------------------------------------------------------------------------------ intervals

def intervals(res):
    """Every interval of the table (module docstring). CPU only."""
    st, ci = stats_of(res), EV.CI
    models = by_name(res)
    n = models.get("N")
    out = {}
    facts = res["eval_facts"]
    b1, stratum = facts["batch1"], facts["stratum"]
    doms = tuple(res["d1_diff_domains"])
    for name in MODEL_ORDER:
        m = models.get(name)
        if m is None:
            continue
        iv = {"value": {}, "diff": {}}
        for col, vals in (("d2", d2_correct(m)), ("d2prime", d2prime_correct(m))):
            if vals:
                iv["value"][col] = EV.mean_interval(vals, st, "SB4:%s:%s" % (col, name))
        if masses(m):
            iv["value"]["mass"] = EV.median_bootstrap(masses(m), None, st, "SB4:letter-mass-median:%s" % name)
        for col, part, key in (("gsm8k", "gsm8k", "correct"), ("ifeval_strict", "ifeval", "strict"),
                               ("ifeval_loose", "ifeval", "loose")):
            v = gen_values(m, part, key)
            if v:
                iv["value"][col] = EV.mean_interval(list(v.values()), st, "SB4:%s:%s" % (col, name))
        if name != "N" and n is not None:
            purpose = "SB4:%%s:%s-N" % name
            sx, sn = acq1_scores(m), acq1_scores(n)
            if sx and sn:
                iv["diff"]["acq1"] = S.paired_fact_bootstrap(sx, sn, b1, stratum, st, purpose % "Acq1", ci)
            ux, un = ev_units(m), ev_units(n)
            if ux and un:
                delta = S.window_damage(ux["d1"], un["d1"])
                iv["diff"]["d1_diff"] = S.d1_bootstrap(delta, [w["domain"] for w in ux["d1"]], doms, st,
                                                       purpose % "D1-diff", ci)
            for col, fx, fn in (("d2", d2_correct(m), d2_correct(n)),
                                ("d2prime", d2prime_correct(m), d2prime_correct(n))):
                if fx and fn and len(fx) == len(fn):
                    iv["diff"][col] = EV.mean_interval([a - b for a, b in zip(fx, fn)], st, purpose % col)
            if masses(m) and masses(n) and len(masses(m)) == len(masses(n)):
                iv["diff"]["mass"] = EV.median_bootstrap(masses(m), masses(n), st, purpose % "letter-mass-median")
            for col, part, key in (("gsm8k", "gsm8k", "correct"), ("ifeval_strict", "ifeval", "strict"),
                                   ("ifeval_loose", "ifeval", "loose")):
                vx, vn = gen_values(m, part, key), gen_values(n, part, key)
                if vx and vn:
                    a, b = paired(vx, vn)
                    if a:
                        iv["diff"][col] = EV.mean_interval([x - y for x, y in zip(a, b)], st, purpose % col)
                        iv["diff"][col]["paired_items"] = len(a)
        out[name] = iv
    return out


# ------------------------------------------------------------------------------------------------ reproducibility

def _eq(a, b):
    return (a + 0.0) == (b + 0.0)


def compare_units(units, ref):
    """Per part (qa, d1, d2): the rows compared, how many differ (any score / NLL not bitwise equal, or the row's
    identity or judgement differs) and the largest absolute difference."""
    out = {}
    for part, key in (("qa", "scores"), ("d1", "nll"), ("d2", "scores")):
        a, b = units.get(part), ref.get(part)
        if a is None or b is None:
            out[part] = {"compared": False}
            continue
        if len(a) != len(b):
            out[part] = {"rows": len(a), "ref_rows": len(b), "unequal": None, "max_abs_diff": None,
                         "problem": "different number of rows"}
            continue
        unequal, worst = 0, 0.0
        for x, y in zip(a, b):
            xs = x[key] if isinstance(x[key], list) else [x[key]]
            ys = y[key] if isinstance(y[key], list) else [y[key]]
            same_id = all(x.get(k) == y.get(k) for k in ("fact_id", "template_id", "doc_id", "item", "correct",
                                                        "prediction"))
            eq = same_id and len(xs) == len(ys) and all(_eq(p, q) for p, q in zip(xs, ys))
            worst = max([worst] + [abs(p - q) for p, q in zip(xs, ys)])
            unequal += 0 if eq else 1
        out[part] = {"rows": len(a), "unequal": unequal, "max_abs_diff": worst}
    return out


def summary_values(summ):
    out = {k: frac(summ.get(k)) for k in SUMMARY_EXACT}
    dmg = summ.get("damage") or {}
    for k in SUMMARY_D1:
        out[k] = dmg.get(k, {}).get("dnll")
    out["D2"] = dmg.get("D2", {}).get("damage")
    return out


def compare_summary(summ, ref):
    a, b = summary_values(summ), summary_values(ref)
    out = {}
    for k in a:
        if a[k] is None or b[k] is None:
            out[k] = {"value": a[k], "reference": b[k], "equal": None}
        else:
            out[k] = {"value": a[k], "reference": b[k], "equal": a[k] == b[k], "difference": float(a[k] - b[k])}
    return out


_REF = {}


def reference(name):
    """The record SB4's `name` is compared with: {source, summary, units, state_sha256 (E2B only), s_star}."""
    if name in _REF:
        return _REF[name]
    kind, run = REFERENCES[name]
    if kind == "e2b":
        p = E2B_RUNS / ("%s.json" % run)
        rec = json.loads(p.read_text(encoding="utf-8"))
        out = {"source": rel(p), "run": run, "summary": rec["evaluation"]["summary"],
               "units": rec["evaluation"]["units"], "state_sha256": rec["end"]["state_sha256"],
               "s_star": rec["stop"]["s_star"], "step": rec["evaluation"]["step"]}
    else:
        rec = json.loads(SB3_RESULT.read_text(encoding="utf-8"))
        r = next(x for x in rec["runs"] if x["run"] == run)
        out = {"source": "%s (run %s)" % (rel(SB3_RESULT), run), "run": run, "summary": r["evaluation"]["summary"],
               "units": r["evaluation"]["units"], "state_sha256": None, "s_star": r["s_star"],
               "step": r["evaluation"]["step"]}
    _REF[name] = out
    return out


def reproducibility(res):
    """Part A item 5 (module docstring); smoke: not compared (the smoke model is not the run's model)."""
    if res.get("smoke"):
        return {"compared": False, "why": "smoke run: the smoke model has no reference record"}
    out = {}
    models = by_name(res)
    n = models.get("N")
    if n is not None and n.get("diag_vs_record"):
        out["N"] = {"source": rel(N_RECORD), "d2_scores": n["diag_vs_record"]}
        if ev_units(n):
            rec = json.loads(N_RECORD.read_text(encoding="utf-8"))
            out["N"]["units"] = compare_units(ev_units(n), rec["units"])
            out["N"]["summary"] = {k: {"value": frac(n["evaluation"]["summary"].get(k)),
                                       "reference": frac(rec["summary"].get(k)),
                                       "equal": frac(n["evaluation"]["summary"].get(k)) == frac(rec["summary"].get(k))}
                                   for k in ("acq1", "acq2", "acc_d2", "acc_unread")}
    for name in ("F", "A", "R-T"):
        m = models.get(name)
        if m is None or not ev_units(m):
            continue
        ref = reference(name)
        got = {"source": ref["source"], "reference_step": ref["step"], "steps": m.get("steps_run"),
               "units": compare_units(ev_units(m), ref["units"]),
               "summary": compare_summary(m["evaluation"]["summary"], ref["summary"])}
        if ref["state_sha256"] is not None:
            got["state_sha256"] = {"value": m.get("state_sha256"), "reference": ref["state_sha256"],
                                   "equal": m.get("state_sha256") == ref["state_sha256"]}
        got["all_equal"] = (all(v.get("unequal") == 0 for v in got["units"].values()) and
                            all(v["equal"] for v in got["summary"].values() if v["equal"] is not None) and
                            got.get("state_sha256", {}).get("equal", True))
        out[name] = got
    return out


# ------------------------------------------------------------------------------------------------ the analysis

def analyze(res, with_intervals=False):
    """The table rows, their differences from N and the reproducibility checks; with_intervals: also intervals(res)."""
    models = by_name(res)
    rows = []
    for name in MODEL_ORDER:
        m = models.get(name)
        if m is None:
            continue
        rows.append({"model": name, "status": m.get("status"), "values": point_values(res, m), "items": counts(m),
                     "seconds": m.get("seconds", {}), "gpu_seconds": m.get("gpu_seconds")})
    n = next((r for r in rows if r["model"] == "N"), None)
    for r in rows:
        r["diff"] = {}
        if n is not None and r["model"] != "N":
            for k, v in r["values"].items():
                nv = n["values"].get(k)
                r["diff"][k] = None if v is None or nv is None else v - nv
    out = {"rows": rows, "reproducibility": reproducibility(res)}
    if with_intervals:
        out["intervals"] = intervals(res)
    return out


# ------------------------------------------------------------------------------------------------ the summary

def f4(x):
    if x is None:
        return "—"
    return "%.4f" % float(x)


def fq(x):
    if x is None:
        return "—"
    if isinstance(x, Fraction):
        return "%s（%.4f）" % (x, float(x)) if x.denominator != 1 else str(x)
    return f4(x)


def sgn(x):
    return "—" if x is None else "%+.4f" % float(x)


def ci_txt(iv, g=False):
    if not iv:
        return ""
    return (" [%+.4g, %+.4g]" if g else " [%+.4f, %+.4f]") % (iv["ci_low"], iv["ci_high"])


def ci_val(iv, g=False):
    if not iv:
        return ""
    return (" [%.4g, %.4g]" if g else " [%.4f, %.4f]") % (iv["ci_low"], iv["ci_high"])


def cell(row, col, iv):
    """N: the value [its interval]; others: the value; Δ from N [interval] (D1-diff: ΔNLL [interval]). The letter
    mass with 4 significant digits (it can be near 0)."""
    v = row["values"].get(col)
    if v is None:
        return "—"
    if col == "d1_diff" and row["model"] == "N":
        return "0（参照）"
    g = col == "mass"
    txt = fq(v) if isinstance(v, Fraction) else ("%.4g" % v if g else f4(v))
    if row["model"] == "N":
        return txt + ci_val((iv or {}).get("value", {}).get(col), g)
    d = row["diff"].get(col)
    if col == "d1_diff":
        return "%s%s" % (f4(v), ci_txt((iv or {}).get("diff", {}).get(col)))
    return "%s；Δ %s%s" % (txt, ("%+.4g" % d) if g and d is not None else sgn(d),
                          ci_txt((iv or {}).get("diff", {}).get(col), g))


def gen_stats(m, part):
    d = (m or {}).get(part) or {}
    rows = d.get("rows") or []
    if not rows:
        return None
    n_new = sorted(r["n_new"] for r in rows)
    out = {"n": len(rows), "tokens_mean": sum(n_new) / len(n_new), "tokens_median": statistics.median(n_new),
           "tokens_max": n_new[-1], "truncated": sum(1 for r in rows if r["truncated"]),
           "seconds": d.get("seconds")}
    if part == "gsm8k":
        out["no_number"] = sum(1 for r in rows if r["pred"] is None)
    return out


def summary_md(res, an, note=None):
    L = [SD.SANDBOX_LABEL, ""]
    if note:
        L += ["**%s**" % note, ""]
    models = by_name(res)
    iv_all = an.get("intervals") or {}
    L += ["# SB4 结果摘要（%s）" % ("冒烟" if note else "A100"), "",
          "- 结束原因：%s；GPU 时钟 %.0f 秒（%s UTC 写出）；设备：%s" % (
              res.get("end_reason") or "尚未结束（运行中的中间写出）", res.get("gpu_seconds") or 0,
              res.get("written_utc"), (res.get("device") or {}).get("name")),
          "- 数据：%s" % res.get("data_note", "—"),
          "- 全部为 DEV（E2 数据）与 GSM8K 的 train 划分、IFEval；种子 101；不打开任何 TEST 文件。差值均为「该模型 − "
          "本次运行的 N」；区间为 95%% bootstrap 区间（%s）。" % (
              "已计算" if iv_all else "尚未计算：GPU 时钟停止后计算"), ""]
    L += ["## 总表", "", "| 模型 | 状态 | " + " | ".join(t for _, t in COLUMNS) + " |",
          "|---|---|" + "---|" * len(COLUMNS)]
    for r in an["rows"]:
        iv = iv_all.get(r["model"])
        L.append("| %s | %s | %s |" % (r["model"], r["status"], " | ".join(cell(r, c, iv) for c, _ in COLUMNS)))
    L += ["", "N 行为数值及其区间；其余行为「数值；Δ 相对 N [区间]」，D1-diff 列为相对 N 的 ΔNLL [区间]（越大越差）。"
          "Acq1 区间按事实分层重抽样（E2B 第 8 节）；D2、D2'、GSM8K、IFEval 为逐条配对差的重抽样；字母概率之和为"
          "中位数之差（逐条配对重抽样）。"]
    sel = (res.get("a2") or {}).get("selected")
    L += ["", "D2'：%s" % ("方式 %d %s（%s）" % (sel["number"], sel["name"], sel["description"]) if sel else
                          "未设（%s）" % ((res.get("a2") or {}).get("selection_note") or "尚未选定"))]
    # A1
    n = models.get("N") or {}
    diag = n.get("diag") or {}
    L += ["", "## 第 1 项：D2 的诊断（N，D2 DEV %s 条）" % diag.get("n", "—"), ""]
    if diag:
        lm = diag["letter_mass"]
        L += ["- 四个字母 token 的概率之和：中位数 %.3g，第 10 百分位 %.3g，第 90 百分位 %.3g（均值 %.3g，最小 %.3g，"
              "最大 %.3g）" % (lm["median"], lm["p10"], lm["p90"], lm["mean"], lm["min"], lm["max"]),
              "- 打分位置上概率最高的 token 为四个字母之一的条数：%d / %d" % (diag["top_is_a_letter"], diag["n"]),
              "- N 的 acc_d2：%s；%s" % (fq(frac(diag["acc"])), n.get("diag_check_note", "—")), "",
              "| 名次 | token（解码） | id | 条数 |", "|---|---|---|---|"]
        for i, t in enumerate(diag["top_tokens"], 1):
            L.append("| %d | `%s` | %d | %d |" % (i, json.dumps(t["token"], ensure_ascii=False)[1:-1], t["id"],
                                                 t["count"]))
    # A2
    a2 = res.get("a2") or {}
    L += ["", "## 第 2 项：候选打分方式（N，D2 DEV 前 %s 条）" % a2.get("items", "—"), "",
          "| 序号 | 方式 | 构造 | 字母概率之和中位数 | N 的准确率 | 每条耗时（秒） |", "|---|---|---|---|---|---|"]
    for x in a2.get("methods", []):
        s = x.get("summary")
        L.append("| %d | %s | %s | %s | %s | %s |" % (
            x["number"], x["name"], x["description"], "—" if not s else "%.4g" % s["letter_mass"]["median"],
            "—" if not s else fq(frac(s["acc"])), "—" if x.get("seconds_per_item") is None else
            "%.4f" % x["seconds_per_item"]))
    L += ["", "选定规则（写死）：字母概率之和中位数 ≥ 0.5 的方式中 N 的准确率最高者；并列取序号小的；没有则不设 D2'。"]
    # reproducibility
    rp = an.get("reproducibility") or {}
    L += ["", "## 复现核对（第 5 项）", ""]
    if rp.get("compared") is False:
        L.append("- %s" % rp["why"])
    for name in ("N", "F", "A", "R-T"):
        x = rp.get(name)
        if not x:
            continue
        if name == "N":
            d = x["d2_scores"]
            L.append("- N：第 1 项的 D2 打分与 %s 逐条比较：%d 条中 %d 条不等（最大绝对差 %s）；acc_d2 %s，记录 %s" % (
                x["source"], d["items"], d["unequal"], d["max_abs_diff"], fq(frac(d["acc_d2"])),
                fq(frac(d["acc_d2_record"]))))
            if "units" in x:
                L.append("  - N 的完整 DEV 评测与记录：%s；%s" % (
                    "；".join("%s %s / %s 不等" % (p, v.get("unequal"), v.get("rows")) for p, v in x["units"].items()),
                    "；".join("%s %s" % (k, "相等" if v["equal"] else "不等（%s 对 %s）" % (v["value"], v["reference"]))
                             for k, v in x["summary"].items())))
            continue
        L.append("- %s（%s 步）对 %s（第 %s 步）：%s" % (name, x["steps"], x["source"], x["reference_step"],
                                                 "全部相等" if x["all_equal"] else "**有差异（见下）**"))
        if "state_sha256" in x:
            L.append("  - 训练结束的 state_sha256：%s" % ("相等" if x["state_sha256"]["equal"] else "不等（%s… 对 %s…）" % (
                str(x["state_sha256"]["value"])[:12], x["state_sha256"]["reference"][:12])))
        L.append("  - 评测单元：%s" % "；".join("%s %s / %s 不等（最大绝对差 %s）" % (
            p, v.get("unequal"), v.get("rows"), v.get("max_abs_diff")) for p, v in x["units"].items()))
        L.append("  - 摘要：%s" % "；".join("%s %s" % (k, "相等" if v["equal"] else (
            "—" if v["equal"] is None else "差 %+.6g" % v["difference"])) for k, v in x["summary"].items()))
    # timings
    L += ["", "## 耗时（GPU 时钟秒，按模型与操作种类）", "", "| 模型 | 操作种类 | 秒 |", "|---|---|---|"]
    for r in an["rows"]:
        for k, v in sorted((r.get("seconds") or {}).items()):
            L.append("| %s | %s | %.1f |" % (r["model"], k, v))
    L += ["", "| 模型 | 评测 | 条数 | 生成 token 数（均值 / 中位数 / 最大） | 截断（达 512） | 无数字可抽取 | 秒 |",
          "|---|---|---|---|---|---|---|"]
    for name in MODEL_ORDER:
        for part in ("gsm8k", "ifeval"):
            g = gen_stats(models.get(name), part)
            if g:
                L.append("| %s | %s | %d | %.1f / %s / %d | %d | %s | %s |" % (
                    name, "GSM8K" if part == "gsm8k" else "IFEval", g["n"], g["tokens_mean"], g["tokens_median"],
                    g["tokens_max"], g["truncated"], g.get("no_number", "—"),
                    "—" if g["seconds"] is None else "%.1f" % g["seconds"]))
    L += [""] + ["- %s：%s" % (m["name"], m.get("end")) for m in res.get("models", []) if m.get("end")]
    L += ["", "注：SB4 用到的 IFEval 条目以后只能划入 DEV。SANDBOX 结果不参与任何 Gate，不进入任何正式结论"
          "（metrix/CLAUDE.md 第 11 节 b 款）。"]
    return "\n".join(L) + "\n"


# ------------------------------------------------------------------------------------------------ recompute

def _close(a, b):
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_close(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_close(x, y) for x, y in zip(a, b))
    if isinstance(a, float) or isinstance(b, float):
        return math.isclose(float(a), float(b), rel_tol=0, abs_tol=0)
    return a == b


def main(argv=None):
    """Recompute the intervals of a written sb4_result.json and compare with the stored ones (equal: PASS)."""
    a = list(sys.argv[1:] if argv is None else argv)
    if len(a) != 1:
        raise SystemExit("usage: sb4_analysis.py RESULT_JSON")
    SD.install_test_guard()
    print(SD.SANDBOX_LABEL)
    res = json.loads(Path(a[0]).read_text(encoding="utf-8"))
    stored = (res.get("analysis") or {}).get("intervals")
    got = json.loads(json.dumps(intervals(res), default=str))
    if stored is None:
        print("the file holds no intervals (the run ended before they were computed); recomputed:")
        print(json.dumps(got, ensure_ascii=False, indent=1))
        print("RESULT: RECOMPUTED")
        return 0
    ok = _close(got, stored)
    print("intervals recomputed from %s: %s" % (a[0], "equal to the stored ones" if ok else "DIFFERENT"))
    print("RESULT: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
