"""SANDBOX：不是证据

SB9 analysis and the selection rule of metrix/sandbox/sb9/OWNER_MESSAGE.md part B (hard-coded here: select). Reads
the entries run_sb9.py writes. Nothing here reads a TEST file (sb4_data's TEST guard).

Per configuration (G1-G4; stage 1, seed 101, from zero tables): the scan (batch 1 scored every 6 steps; the first
Acq1 >= 0.80 stops, cap 120 steps), then E2B's full DEV evaluation (Acq1, D1-diff against N's DEV units), the A6
records (rows updated, non-zero fraction, trigger rate) and N's state_sha256.

The selection rule (part B; select):
  qualified  = reached 0.80 within 120 steps (a scan with Acq1 >= 4/5; reach step = that scan's step) and D1-diff of
               the full evaluation <= +0.0555;
  selected   = the qualified configuration with the fewest steps to reach; ties: the lower configuration number;
  NO_CONFIG  = every configuration decided and none qualified: SB10 and SB11 are not run, the verdict is GROW_FAIL.
  Not covered by part B, chosen here (reported): a configuration whose outcome is not known (its training or its
  evaluation cut by the time rules, NOT_RUN, an error) is undecided. If an undecided configuration could still beat
  or replace the best qualified one (its reach step, or the earliest step it could still reach -- the scan step after
  its last recorded scan -- is smaller, or equal with a lower number), or if none qualified while one is undecided,
  the selection is INCOMPLETE: SB10 does not run and the Owner decides.
Smoke: the D1-diff the rule reads is designed (run_sb9.SMOKE_D1; the measured value beside it), as the check values.

  python metrix/sandbox/sb9/sb9_analysis.py metrix/sandbox/sb9/results/sb9_result.json
      recomputes the analysis and the selection from the JSON and compares them with the stored ones (PASS if equal)
"""
import json
import os
import sys
from fractions import Fraction
from pathlib import Path

_HERE = Path(__file__).resolve().parent
for _p in (_HERE, _HERE.parent / "sb6"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import grow as G                            # noqa: E402  (puts sb6, sb4, sb3 and metrix/e2b/src on sys.path)
import sb6_analysis as AN6                  # noqa: E402

SD = G.SD
RESULT_JSON, SUMMARY_MD = "sb9_result.json", "sb9_summary.md"
SELECTED, NO_CONFIG, INCOMPLETE = "SELECTED", "NO_CONFIG", "INCOMPLETE"
SCAN_REACHED, NEVER = "SCAN_REACHED", "NEVER"
S_MAX = 120                                 # part B: at most 120 steps
SCAN_EVERY = 6                              # part B: batch 1 scored every 6 steps
D1_MAX = Fraction("0.0555")                 # part B: D1-diff <= +0.0555
STOP = Fraction(4, 5)                       # part B: the first Acq1 >= 0.80 stops
f4 = AN6.f4


# ------------------------------------------------------------------------------------------------ the rule

def config_row(cfg, u):
    """The selection's view of one configuration (part B): {name, number, layers, lr, decided, qualified, reach,
    d1_diff, earliest, why}. `u`: its unit entry or None."""
    row = {"name": cfg["name"], "number": cfg["number"], "layers": list(cfg["layers"]), "lr": cfg["lr"],
           "status": (u or {}).get("status"), "outcome": None, "reach": None, "d1_diff": None,
           "d1_diff_measured": None, "decided": False, "qualified": None, "earliest": None, "why": None}
    if u is None:
        row.update(earliest=SCAN_EVERY, why="无记录")
        return row
    trained = "train" in (u.get("parts_done") or [])
    row["outcome"] = u.get("outcome") if trained else None
    ev = u.get("evaluation") or {}
    d1 = (((ev.get("summary") or {}).get("damage") or {}).get("D1-diff") or {}).get("dnll")
    row["d1_diff_measured"] = d1
    row["d1_diff"] = u["d1_diff_designed"] if "d1_diff_designed" in u else d1
    if trained and row["outcome"] == NEVER:
        row.update(decided=True, qualified=False, why="%d 步内未达到 0.80" % S_MAX)
    elif trained and row["outcome"] == SCAN_REACHED:
        row["reach"] = u.get("reach_step")
        if row["d1_diff"] is None:
            row.update(why="第 %s 步达到 0.80，但完整评测缺失（%s）" % (row["reach"], u.get("end")))
        else:
            ok = row["d1_diff"] <= float(D1_MAX)
            row.update(decided=True, qualified=ok, why="第 %d 步达到 0.80；D1-diff %+.4f %s +%.4f" % (
                row["reach"], row["d1_diff"], "≤" if ok else ">", float(D1_MAX)))
    else:
        scans = [c["step"] for c in (u.get("checks") or [])]
        row["earliest"] = (max(scans) if scans else 0) + SCAN_EVERY
        row["why"] = "训练未到停止（%s；%s；已打分到第 %s 步）" % (u.get("status"), u.get("end"),
                                                       max(scans) if scans else 0)
    return row


def select(units, configs=None):
    """Part B's selection over the unit entries (module docstring). Returns {"word", "selected", "config", "rows",
    "why"}."""
    configs = configs or [G.CONFIG[n] for n, _, _ in G.CONFIGS]
    by = {u.get("name"): u for u in units}
    rows = [config_row(c, by.get(c["name"])) for c in configs]
    qual = [r for r in rows if r["decided"] and r["qualified"]]
    open_ = [r for r in rows if not r["decided"]]
    best = min(qual, key=lambda r: (r["reach"], r["number"])) if qual else None
    if best is None:
        if open_:
            return {"word": INCOMPLETE, "selected": None, "config": None, "rows": rows,
                    "why": "没有合格配置，但 %s 未定（%s）" % (", ".join(r["name"] for r in open_),
                                                   "; ".join("%s：%s" % (r["name"], r["why"]) for r in open_))}
        return {"word": NO_CONFIG, "selected": None, "config": None, "rows": rows,
                "why": "四个配置都不合格：%s" % "; ".join("%s：%s" % (r["name"], r["why"]) for r in rows)}
    rivals = []
    for r in open_:
        k = r["reach"] if r["reach"] is not None else r["earliest"]
        if (k, r["number"]) < (best["reach"], best["number"]):
            rivals.append(r)
    if rivals:
        return {"word": INCOMPLETE, "selected": None, "config": None, "rows": rows,
                "why": "%s 合格（第 %d 步），但 %s 未定且可能更早或同步编号更小（%s）" % (
                    best["name"], best["reach"], ", ".join(r["name"] for r in rivals),
                    "; ".join("%s：%s" % (r["name"], r["why"]) for r in rivals))}
    cfg = G.CONFIG[best["name"]]
    return {"word": SELECTED, "selected": best["name"], "rows": rows,
            "config": {"name": cfg["name"], "number": cfg["number"], "layers": list(cfg["layers"]), "lr": cfg["lr"],
                       "reach": best["reach"], "d1_diff": best["d1_diff"]},
            "why": "合格：%s；选到达步数最少者（并列取编号小的）：%s（第 %d 步）" % (
                ", ".join("%s（第 %d 步）" % (r["name"], r["reach"]) for r in sorted(qual, key=lambda r: r["number"])),
                best["name"], best["reach"])}


# ------------------------------------------------------------------------------------------------ analysis

def config_units(res):
    names = {n for n, _, _ in G.CONFIGS}
    return [u for u in res.get("units", []) if u.get("name") in names]


def unit_row(u, nref):
    st = u.get("stats") or {}
    return {"name": u.get("name"), "status": u.get("status"), "end": u.get("end"), "outcome": u.get("outcome"),
            "reach_step": u.get("reach_step"), "steps": u.get("steps_run"),
            "scans": [[c["step"], c.get("acq1")] for c in u.get("checks") or []],
            "values": AN6.model_values(u, nref) if nref and u.get("status") is not None else None,
            "tables": st.get("tables"), "trigger": st.get("trigger"),
            "n_check": u.get("n_check"), "step_seconds": u.get("step_seconds"), "gpu_seconds": u.get("gpu_seconds"),
            "memory_peak_reserved": AN6.peak_reserved(u), "parts_done": u.get("parts_done")}


def analyze(res):
    nref = res.get("n_reference")
    units = config_units(res)
    sel = select(units)
    return {"selection": sel, "configs": [unit_row(u, nref) for u in units],
            "seconds_by_kind": AN6.seconds_by_kind(res.get("units", [])),
            "n": AN6.n_values(nref) if nref else None}


def for_sb10(res, an):
    """What SB10 reads: the selection (word, configuration), the code commit, smoke or not."""
    return {"selection": {k: an["selection"][k] for k in ("word", "selected", "config", "why")},
            "code_commit": res.get("code_commit"), "smoke": res.get("smoke")}


def intervals(res):
    out = {}
    for u in config_units(res):
        if u.get("evaluation"):
            out[u["name"]] = AN6.model_intervals(u, res, ("SB9", u["name"]))
    return out


# ------------------------------------------------------------------------------------------------ outputs

def first_line(sel):
    return '{"label": "%s", "selected": "%s",' % (SD.SANDBOX_LABEL, sel["selected"] or sel["word"])


def result_text(res, an):
    body = {k: v for k, v in res.items() if k not in ("label", "selected")}
    body["analysis"] = an
    body["for_sb10"] = for_sb10(res, an)
    rest = json.dumps(AN6._plain(body), ensure_ascii=False, indent=1)
    text = first_line(an["selection"]) + "\n" + rest[1:].lstrip("\n") + "\n"
    json.loads(text)
    return text


def write_atomic(path, text):
    tmp = Path(str(path) + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def write_outputs(res, out_dir, note, ivs=None):
    out_dir.mkdir(parents=True, exist_ok=True)
    an = analyze(res)
    if ivs is not None:
        an["intervals"] = ivs
    write_atomic(out_dir / RESULT_JSON, result_text(res, an))
    write_atomic(out_dir / SUMMARY_MD, summary_md(res, an, note))
    return an


def headline(sel):
    if sel["word"] == SELECTED:
        c = sel["config"]
        return "选中：%s（层 %s，lr %g；第 %d 步达到 0.80）" % (c["name"], c["layers"], c["lr"], c["reach"])
    if sel["word"] == NO_CONFIG:
        return "选中：NO_CONFIG（无合格配置：SB10、SB11 不运行，判定 GROW_FAIL）"
    return "选中：INCOMPLETE（选择未定：SB10 不运行，报告 Owner）"


def _pct(x):
    return "—" if x is None else "%.4f%%" % (100 * x)


def summary_md(res, an, note=None):
    sel = an["selection"]
    L = ["%s · %s" % (SD.SANDBOX_LABEL, headline(sel)), ""]
    if note:
        L += ["**%s**" % note, ""]
    L += ["# SB9 摘要：GROW 可行性扫描（阶段 1，种子 101）", "",
          "依据：metrix/sandbox/sb9/OWNER_MESSAGE.md（A、B 部分）；选择规则写死在 sb9_analysis.py。只用 TRAIN 与 DEV，"
          "不生成、不读取任何 TEST。表不保存。", "",
          "- 运行：%s；主机 %s；设备 %s；提交 %s" % (res.get("started_utc"), res.get("host"),
                                            (res.get("device") or {}).get("name"), res.get("code_commit")),
          "- GPU 时钟：%.0f 秒；结束原因：%s；退出码 %s" % (res.get("gpu_seconds") or 0.0, res.get("end_reason"),
                                                  res.get("exit_code")),
          "- TEST 守卫拒绝的路径：%s" % (res.get("test_guard_refused") or "无"), "",
          "## 选择：%s" % sel["word"], "", sel["why"], "",
          "| 配置 | 层 | lr | 状态 | 结果 | 到达步 | D1-diff（规则读的值） | D1-diff（实测） | 已定 | 合格 | 说明 |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in sel["rows"]:
        L.append("| %s | %s | %g | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            r["name"], r["layers"], r["lr"], r["status"], r["outcome"], r["reach"],
            "—" if r["d1_diff"] is None else "%+.4f" % r["d1_diff"],
            "—" if r["d1_diff_measured"] is None else "%+.4f" % r["d1_diff_measured"], r["decided"],
            r["qualified"], r["why"]))
    L += ["", "## 各配置的扫描、评测、表与触发率", "",
          "| 配置 | 扫描（步：Acq1） | 训练步数 | 终点 Acq1 / Acq2（完整评测） | 被更新的行（每层） | 非零行比例（每层） | "
          "触发率（任一层；D1 DEV 文本） | N 的 state_sha256 不变 | 每步秒数（均值/最大） | GPU 秒 | 显存峰值 reserved |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in an["configs"]:
        v = r["values"] or {}
        tb = r["tables"] or {}
        tg = (r["trigger"] or {}).get("any_layer") or {}
        ss = r["step_seconds"] or {}
        L.append("| %s | %s | %s | %s / %s | %s | %s | %s | %s | %s / %s | %.0f | %s |" % (
            r["name"], ", ".join("%s：%s" % (s, f4(a)) for s, a in r["scans"]) or "—", r["steps"],
            f4(v.get("acq1")), f4(v.get("acq2")),
            ", ".join("%s：%s" % (k, x["rows_updated"]) for k, x in tb.items()) or "—",
            ", ".join("%s：%s" % (k, _pct(x["nonzero_fraction"])) for k, x in tb.items()) or "—",
            "—" if not tg else "%d / %d = %s" % (tg["hits"], (r["trigger"] or {}).get("positions"), _pct(tg["rate"])),
            (r["n_check"] or {}).get("equal"), f4(ss.get("mean")), f4(ss.get("max")), r["gpu_seconds"] or 0.0,
            "—" if r["memory_peak_reserved"] is None else "%.1f GB" % (r["memory_peak_reserved"] / 1e9)))
    ivs = an.get("intervals") or {}
    if ivs:
        L += ["", "## D1-diff 与 Acq1 的区间（相对 N；95% 区间）", ""]
        for name, iv in ivs.items():
            d = iv.get("diff") or {}
            L.append("- %s：Acq1 差%s；D1-diff%s" % (name, AN6.ci_txt(d.get("acq1")), AN6.ci_txt(d.get("d1_diff"))))
    L += ["", "## 各类操作的 GPU 秒数", "", ", ".join("%s %.1f" % kv for kv in sorted(an["seconds_by_kind"].items()))]
    return "\n".join(L) + "\n"


# ------------------------------------------------------------------------------------------------------ command

def main(argv=None):
    SD.install_test_guard()
    argv = sys.argv[1:] if argv is None else argv
    print(SD.SANDBOX_LABEL)
    text = Path(argv[0]).read_text(encoding="utf-8")
    res = json.loads(text)
    stored = res.pop("analysis")
    res.pop("for_sb10", None)
    got = analyze(res)
    if "intervals" in stored:
        got["intervals"] = intervals(res)
    same = AN6._plain(got) == AN6._plain(stored)
    line1 = text.split("\n", 1)[0] == first_line(stored["selection"])
    print("first line: %s" % text.split("\n", 1)[0])
    print("selection recomputed: %s %s (stored: %s %s)" % (got["selection"]["word"], got["selection"]["selected"],
                                                          stored["selection"]["word"], stored["selection"]["selected"]))
    print("analysis recomputed from %s: %s" % (argv[0], "equal to the stored one" if same else "DIFFERENT"))
    ok = same and line1
    print("RESULT: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
