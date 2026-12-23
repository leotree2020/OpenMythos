"""SANDBOX：不是证据

SB12 analysis and the selection rule of metrix/sandbox/sb12/OWNER_MESSAGE.md part B (hard-coded here: select). Reads
the entries run_sb12.py writes. Nothing here reads a TEST file (sb4_data's TEST guard).

Per configuration (H1-H7; GROW2 stage 1, seed 101, from zero tables): the scan (batch 1 scored every 12 steps; the
first Acq1 >= 0.80 stops, cap 240 steps), then E2B's full DEV evaluation (Acq1, D1-diff against N's DEV units), the
A3 records (the rows' norms against the residual stream's, the trigger rates) and N's state_sha256.

The selection rule (part B item 3; select):
  qualified  = reached 0.80 within 240 steps (a scan with Acq1 >= 4/5; reach step = that scan's step) and D1-diff of
               the full evaluation <= +0.0555;
  a configuration has a result (is decided) when its training ended at its stop and, if it reached, its full
               evaluation gave the D1-diff; NEVER (240 steps without 0.80) is a result (not qualified);
  SELECTED   = the qualified configuration with the fewest steps to reach; ties: the lower configuration number.
               Chosen among the configurations that have a result; those without one are listed (not_run);
  NO_CONFIG  = all seven have a result and none qualified: the verdict is GROW2_FAIL, SB13 and SB14 are not run;
  INCOMPLETE = some configuration has no result and none qualified: stop and report.
  Not covered by part B, chosen here (reported): a configuration without a result for any other reason than the time
  rules (an error, the memory rule) is treated the same way as one the time rules left without a result.
Smoke: the D1-diff the rule reads is designed (run_sb12.SMOKE_D1; the measured value beside it), as the check values.

  python metrix/sandbox/sb12/sb12_analysis.py metrix/sandbox/sb12/results/sb12_result.json
      recomputes the analysis and the selection from the JSON and compares them with the stored ones (PASS if equal)
"""
import json
import os
import sys
from fractions import Fraction
from pathlib import Path

_HERE = Path(__file__).resolve().parent
for _p in (_HERE, _HERE.parent / "sb9", _HERE.parent / "sb6"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import grow2 as G2                          # noqa: E402  (puts sb9, sb6, sb4, sb3 and metrix/e2b/src on sys.path)
import sb6_analysis as AN6                  # noqa: E402

SD = G2.SD
RESULT_JSON, SUMMARY_MD = "sb12_result.json", "sb12_summary.md"
SELECTED, NO_CONFIG, INCOMPLETE = "SELECTED", "NO_CONFIG", "INCOMPLETE"
SCAN_REACHED, NEVER = "SCAN_REACHED", "NEVER"
S_MAX = 240                                 # part B: at most 240 steps
SCAN_EVERY = 12                             # part B: batch 1 scored every 12 steps
D1_MAX = Fraction("0.0555")                 # part B: D1-diff <= +0.0555
STOP = Fraction(4, 5)                       # part B: the first Acq1 >= 0.80 stops
f4 = AN6.f4


# ------------------------------------------------------------------------------------------------ the rule

def config_row(cfg, u):
    """The selection's view of one configuration: {name, number, layers, lr, decided, qualified, reach, d1_diff,
    why}. `u`: its unit entry or None."""
    row = {"name": cfg["name"], "number": cfg["number"],
           "layers": cfg["layers"] if cfg["layers"] == G2.ALL else list(cfg["layers"]), "lr": cfg["lr"],
           "status": (u or {}).get("status"), "outcome": None, "reach": None, "d1_diff": None,
           "d1_diff_measured": None, "decided": False, "qualified": None, "why": None}
    if u is None:
        row["why"] = "无记录"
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
            row.update(why="第 %s 步达到 0.80，但完整评测缺失（%s；%s）" % (row["reach"], u.get("status"), u.get("end")))
        else:
            ok = row["d1_diff"] <= float(D1_MAX)
            row.update(decided=True, qualified=ok, why="第 %d 步达到 0.80；D1-diff %+.4f %s +%.4f" % (
                row["reach"], row["d1_diff"], "≤" if ok else ">", float(D1_MAX)))
    else:
        scans = [c["step"] for c in (u.get("checks") or [])]
        row["why"] = "没有结果（%s；%s；已打分到第 %s 步）" % (u.get("status"), u.get("end"), max(scans) if scans else 0)
    return row


def select(units, configs=None):
    """Part B item 3 over the unit entries (module docstring). Returns {"word", "selected", "config", "rows",
    "not_run", "why"}."""
    configs = configs or [G2.CONFIG[n] for n, _, _ in G2.CONFIGS]
    by = {u.get("name"): u for u in units}
    rows = [config_row(c, by.get(c["name"])) for c in configs]
    qual = [r for r in rows if r["decided"] and r["qualified"]]
    open_ = [r for r in rows if not r["decided"]]
    not_run = [r["name"] for r in open_]
    if not qual:
        if open_:
            return {"word": INCOMPLETE, "selected": None, "config": None, "rows": rows, "not_run": not_run,
                    "why": "没有合格配置，且 %s 没有结果（%s）" % (", ".join(not_run), "; ".join(
                        "%s：%s" % (r["name"], r["why"]) for r in open_))}
        return {"word": NO_CONFIG, "selected": None, "config": None, "rows": rows, "not_run": [],
                "why": "七个配置都有结果且都不合格：%s" % "; ".join("%s：%s" % (r["name"], r["why"]) for r in rows)}
    best = min(qual, key=lambda r: (r["reach"], r["number"]))
    why = "合格：%s；选到达步数最少者（并列取编号小的）：%s（第 %d 步）" % (
        ", ".join("%s（第 %d 步）" % (r["name"], r["reach"]) for r in sorted(qual, key=lambda r: r["number"])),
        best["name"], best["reach"])
    if open_:
        why += "。没有结果、未参与选择的配置：%s（%s）" % (", ".join(not_run), "; ".join(
            "%s：%s" % (r["name"], r["why"]) for r in open_))
    return {"word": SELECTED, "selected": best["name"], "rows": rows, "not_run": not_run,
            "config": {"name": best["name"], "number": best["number"], "layers": best["layers"], "lr": best["lr"],
                       "reach": best["reach"], "d1_diff": best["d1_diff"]}, "why": why}


# ------------------------------------------------------------------------------------------------ analysis

def config_units(res):
    names = {n for n, _, _ in G2.CONFIGS}
    return [u for u in res.get("units", []) if u.get("name") in names]


def a3_row(st):
    """A3 after a training in one row: the range over the layers of the non-zero rows and of the row / residual
    ratios, and the trigger rates."""
    if not st:
        return None
    tb = st["tables"]
    ratios = [v["ratio_nonzero_rows"] for v in tb.values() if v["ratio_nonzero_rows"] is not None]
    return {"layers": len(tb), "rows": next(iter(tb.values()))["rows"],
            "rows_updated": [min(v["rows_updated"] or 0 for v in tb.values()),
                             max(v["rows_updated"] or 0 for v in tb.values())],
            "nonzero_rows": [min(v["nonzero_rows"] for v in tb.values()), max(v["nonzero_rows"] for v in tb.values())],
            "ratio_nonzero_rows": [min(ratios), max(ratios)] if ratios else None,
            "ratio_all_rows": [min(v["ratio_all_rows"] for v in tb.values()),
                               max(v["ratio_all_rows"] for v in tb.values())],
            "trigger": {k: {"hits": v["hits"], "positions": v["positions"], "rate": v["rate"]}
                        for k, v in st["trigger"].items()}}


def unit_row(u, nref):
    return {"name": u.get("name"), "status": u.get("status"), "end": u.get("end"), "outcome": u.get("outcome"),
            "reach_step": u.get("reach_step"), "steps": u.get("steps_run"),
            "scans": [[c["step"], c.get("acq1")] for c in u.get("checks") or []],
            "values": AN6.model_values(u, nref) if nref and u.get("status") is not None else None,
            "a3": a3_row(u.get("stats")), "tables": (u.get("stats") or {}).get("tables"),
            "n_check": u.get("n_check"), "step_seconds": u.get("step_seconds"), "gpu_seconds": u.get("gpu_seconds"),
            "memory_peak_reserved": AN6.peak_reserved(u), "parts_done": u.get("parts_done")}


def analyze(res):
    nref = res.get("n_reference")
    units = config_units(res)
    return {"selection": select(units), "configs": [unit_row(u, nref) for u in units],
            "seconds_by_kind": AN6.seconds_by_kind(res.get("units", [])),
            "n": AN6.n_values(nref) if nref else None}


def for_sb13(res, an):
    """What SB13 reads: the selection (word, configuration, the configurations without a result), the code commit,
    smoke or not."""
    return {"selection": {k: an["selection"][k] for k in ("word", "selected", "config", "not_run", "why")},
            "code_commit": res.get("code_commit"), "smoke": res.get("smoke"),
            "dictionary_sha256": {k: ((res.get("dictionary") or {}).get(k) or {}).get("dictionary_sha256")
                                  for k in ("stage1", "stage2")}}


def intervals(res):
    out = {}
    for u in config_units(res):
        if u.get("evaluation"):
            out[u["name"]] = AN6.model_intervals(u, res, ("SB12", u["name"]))
    return out


# ------------------------------------------------------------------------------------------------ outputs

def first_line(sel):
    return '{"label": "%s", "selected": "%s",' % (SD.SANDBOX_LABEL, sel["selected"] or sel["word"])


def result_text(res, an):
    body = {k: v for k, v in res.items() if k not in ("label", "selected")}
    body["analysis"] = an
    body["for_sb13"] = for_sb13(res, an)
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
        return "选中：%s（层 %s，lr %g；第 %d 步达到 0.80）" % (c["name"], _layers(c["layers"]), c["lr"], c["reach"])
    if sel["word"] == NO_CONFIG:
        return "选中：NO_CONFIG（无合格配置：SB13、SB14 不运行，判定 GROW2_FAIL）"
    return "选中：INCOMPLETE（有配置没有结果且无合格配置：SB13 不运行，报告 Owner）"


def _layers(x):
    return "全部层" if x == G2.ALL else str(x)


def _pct(x):
    return "—" if x is None else "%.4f%%" % (100 * x)


def _rng(v, fmt="%s"):
    if not v:
        return "—"
    return fmt % v[0] if v[0] == v[1] else "%s – %s" % (fmt % v[0], fmt % v[1])


def _dist(d):
    return "%s / %s / %s（0 个键的事实 %s 条，共 %s 条）" % (d["min"], d["median"], d["max"], d["zero_facts"], d["facts"])


def dictionary_lines(rec, trigger=None):
    """A3's records that need no model (the dictionary; the trigger rates of both stages' dictionaries)."""
    if not rec:
        return ["（字典记录缺失）"]
    L = ["| 阶段 | 训练句 | 候选 n-gram（二元 / 三元） | 被 (a) 排除 | 被 (b) 排除 | 其中两类都中 | 字典键数（二元 / 三元） | "
         "每条事实留下的键数 最小 / 中位 / 最大 | 同上，去掉以句末 <|endoftext|> 结尾的 n-gram |",
         "|---|---|---|---|---|---|---|---|---|"]
    for k, name in (("stage1", "阶段 1（批 1）"), ("stage2", "阶段 2（批 1 + 批 2）")):
        s = rec[k]
        L.append("| %s | %d | %d（%d / %d） | %d | %d | %d | %d（%d / %d） | %s | %s |" % (
            name, s["sentences"], s["candidates"]["all"], s["candidates"]["bigrams"], s["candidates"]["trigrams"],
            s["excluded_a_anchor"], s["excluded_b_common"], s["excluded_by_both"], s["keys"]["all"],
            s["keys"]["bigrams"], s["keys"]["trigrams"], _dist(s["keys_per_fact"]),
            _dist(s["trainable_keys_per_fact"])))
    a = rec["anchor"]
    L += ["", "(a) anchor_text.jsonl：%d 篇文档，%d 个 token，%d 个不同的 n-gram（重新分词与文件中存的 ids 相同的文档数：%s）；"
          "(b) 出现于 ≥ %d 条事实的 n-gram：%d 个；阶段 2 新增键 %d 个；阶段 1 字典是阶段 2 字典的前缀：%s。" % (
              a["documents"], a["tokens"], a["ngrams"], a.get("reencoded_equal_to_stored_ids"), rec["common_facts"],
              rec["common_ngrams"], rec["stage2_new_keys"], rec["stage1_is_prefix_of_stage2"])]
    if trigger:
        L += ["", "触发率（命中字典键的位置 / 全部位置；只由字典决定，与训练无关）：", "",
              "| 字典 | D1 DEV 评测文本 | GSM8K 200 题的提示 | IFEval 150 条的提示 |", "|---|---|---|---|"]
        for k, name in (("stage1", "阶段 1"), ("stage2", "阶段 2")):
            t = trigger[k]
            L.append("| %s | %s | %s | %s |" % (name, *["%d / %d = %s" % (t[x]["hits"], t[x]["positions"],
                                                                         _pct(t[x]["rate"]))
                                                        for x in ("d1_dev", "gsm8k_prompts", "ifeval_prompts")]))
    return L


def summary_md(res, an, note=None):
    sel = an["selection"]
    L = ["%s · %s" % (SD.SANDBOX_LABEL, headline(sel)), ""]
    if note:
        L += ["**%s**" % note, ""]
    L += ["# SB12 摘要：GROW2 扫描（阶段 1，种子 101）", "",
          "依据：metrix/sandbox/sb12/OWNER_MESSAGE.md（A、B 部分）；选择规则写死在 sb12_analysis.py。只用 TRAIN 与 DEV，"
          "不生成、不读取任何 TEST。表不保存。", "",
          "- 运行：%s；主机 %s；设备 %s；提交 %s" % (res.get("started_utc"), res.get("host"),
                                            (res.get("device") or {}).get("name"), res.get("code_commit")),
          "- GPU 时钟：%.0f 秒；结束原因：%s；退出码 %s" % (res.get("gpu_seconds") or 0.0, res.get("end_reason"),
                                                  res.get("exit_code")),
          "- 模型的 decoder 层数：%s（「全部层」= 0 至 %s）" % (res.get("model_layers"),
                                                   None if res.get("model_layers") is None else
                                                   res["model_layers"] - 1),
          "- TEST 守卫拒绝的路径：%s" % (res.get("test_guard_refused") or "无"), "",
          "## 选择：%s" % sel["word"], "", sel["why"], "",
          "| 配置 | 层 | lr | 状态 | 结果 | 到达步 | D1-diff（规则读的值） | D1-diff（实测） | 有结果 | 合格 | 说明 |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in sel["rows"]:
        L.append("| %s | %s | %g | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            r["name"], _layers(r["layers"]), r["lr"], r["status"], r["outcome"], r["reach"],
            "—" if r["d1_diff"] is None else "%+.4f" % r["d1_diff"],
            "—" if r["d1_diff_measured"] is None else "%+.4f" % r["d1_diff_measured"], r["decided"],
            r["qualified"], r["why"]))
    L += ["", "## 字典（A3 中不依赖模型的记录）", ""] + dictionary_lines(res.get("dictionary"), res.get("trigger"))
    L += ["", "## 各配置的扫描、评测与 A3 记录", "",
          "| 配置 | 扫描（步：Acq1） | 训练步数 | 终点 Acq1 / Acq2（完整评测） | 被更新的行（各层最小 – 最大） | 非零行（各层最小 – 最大）/ 字典行数 | "
          "行的平均 L2 / 同层输入残差流平均 L2（非零行；各层最小 – 最大） | 同上（全部行） | N 的 state_sha256 不变 | "
          "每步秒数（均值/最大） | GPU 秒 | 显存峰值 reserved |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in an["configs"]:
        v, a3, ss = r["values"] or {}, r["a3"] or {}, r["step_seconds"] or {}
        L.append("| %s | %s | %s | %s / %s | %s | %s / %s | %s | %s | %s | %s / %s | %.0f | %s |" % (
            r["name"], ", ".join("%s：%s" % (s, f4(a)) for s, a in r["scans"]) or "—", r["steps"],
            f4(v.get("acq1")), f4(v.get("acq2")), _rng(a3.get("rows_updated")), _rng(a3.get("nonzero_rows")),
            a3.get("rows", "—"), _rng(a3.get("ratio_nonzero_rows"), "%.4f"), _rng(a3.get("ratio_all_rows"), "%.4f"),
            (r["n_check"] or {}).get("equal"), f4(ss.get("mean")), f4(ss.get("max")), r["gpu_seconds"] or 0.0,
            "—" if r["memory_peak_reserved"] is None else "%.1f GB" % (r["memory_peak_reserved"] / 1e9)))
    L += ["", "各层的行范数与残差流范数（每层一行）见 sb12_result.json 的 units[].stats.tables。"]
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
    stored_f = res.pop("for_sb13", None)
    got = analyze(res)
    if "intervals" in stored:
        got["intervals"] = intervals(res)
    same = AN6._plain(got) == AN6._plain(stored) and AN6._plain(for_sb13(res, got)) == stored_f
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
