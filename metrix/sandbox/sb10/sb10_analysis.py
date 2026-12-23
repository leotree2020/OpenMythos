"""SANDBOX：不是证据

SB10 analysis (metrix/sandbox/sb10/OWNER_MESSAGE.md part C; the verdict is SB11's, sb11_analysis.py), from the
entries run_sb10.py writes: per seed (101, 202) the GROW stage 1 of SB9's selected configuration from zero tables
(E2B's frozen check and stop rule), its end point (REACHED: s*; COARSE_JUMP: that coarse step; NEVER: step 160), the
table file saved outside the repository (path, file sha256, tables_sha256, bytes), the A6 records, the rulers of the
model at the stop (sb6_analysis.model_values: Acq1, Acq2, D1-diff, the drops of D2', GSM8K, IFEval against SB4's N),
their intervals (after the GPU clock stopped), N's state_sha256 after the training; and for_sb11, what SB11 reads.

  python metrix/sandbox/sb10/sb10_analysis.py metrix/sandbox/sb10/results/sb10_result.json
      recomputes the analysis and the intervals from the JSON and compares them with the stored ones (PASS if equal)
"""
import json
import os
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
for _p in (_HERE, _HERE.parent / "sb9", _HERE.parent / "sb6"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import grow as G                            # noqa: E402  (puts sb6, sb4, sb3 and metrix/e2b/src on sys.path)
import sb6_analysis as AN6                  # noqa: E402

SD = G.SD
RESULT_JSON, SUMMARY_MD = "sb10_result.json", "sb10_summary.md"
SEEDS = (101, 202)
f4 = AN6.f4


def seed_entries(res):
    return [u for u in res.get("units", []) if str(u.get("name", "")).startswith("GROW-s1-")]


def seed_row(u, nref):
    ec = u.get("end_check") or {}
    st = u.get("stats") or {}
    return {"name": u.get("name"), "seed": u.get("seed"), "status": u.get("status"), "end": u.get("end"),
            "outcome": u.get("outcome"), "a0": AN6.frac((u.get("start") or {}).get("a0")),
            "switch_step": u.get("switch_step"), "s_star": u.get("s_star"), "stop_step": u.get("stop_step"),
            "steps": u.get("steps_run"),
            "end_check": {k: AN6.frac(ec.get(k)) for k in ("acq1", "acq2")} if ec else None,
            "values": AN6.model_values(u, nref) if u.get("status") is not None else None,
            "tables": st.get("tables"), "trigger": st.get("trigger"), "tables_file": u.get("tables_file"),
            "n_check": u.get("n_check"), "step_seconds": u.get("step_seconds"), "gpu_seconds": u.get("gpu_seconds"),
            "memory_peak_reserved": AN6.peak_reserved(u), "parts_done": u.get("parts_done")}


def analyze(res):
    nref = res.get("n_reference")
    rows = [seed_row(u, nref) for u in seed_entries(res)] if nref else []
    return {"config": res.get("config"), "seeds": rows, "stage1_preview": AN6.stage_preview(rows),
            "seconds_by_kind": AN6.seconds_by_kind(res.get("units", [])),
            "n": AN6.n_values(nref) if nref else None}


def intervals(res):
    out = {}
    for u in seed_entries(res):
        if u.get("evaluation") or u.get("d2prime") or u.get("gsm8k"):
            out[u["name"]] = AN6.model_intervals(u, res, ("SB10", u["name"]))
    return out


def for_sb11(res):
    """What SB11 reads (OWNER_MESSAGE.md D): the configuration; per seed the stop step, the end-point check (Acq1,
    Acq2, every scored fact's Score) and the table file (path, file sha256, tables_sha256, bytes, layers)."""
    seeds = {}
    for u in seed_entries(res):
        tf = u.get("tables_file")
        seeds[str(u["name"]).rsplit("-", 1)[1]] = {
            "name": u.get("name"), "status": u.get("status"), "outcome": u.get("outcome"), "s_star": u.get("s_star"),
            "stop_step": u.get("stop_step"), "switch_step": u.get("switch_step"), "end_check": u.get("end_check"),
            "trained_to_stop": "train" in (u.get("parts_done") or []),
            "tables_file": None if not tf else {k: tf.get(k) for k in ("path", "sha256", "tables_sha256", "bytes",
                                                                       "step", "layers")}}
    return {"config": res.get("config"), "seeds": seeds, "code_commit": res.get("code_commit"),
            "smoke": res.get("smoke")}


# ------------------------------------------------------------------------------------------------ outputs

def write_atomic(path, text):
    tmp = Path(str(path) + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def first_line():
    return '{"label": "%s",' % SD.SANDBOX_LABEL


def result_text(res, an):
    """The result JSON; its first line is first_line() (the label first, as SB9's and SB11's)."""
    body = {k: v for k, v in res.items() if k != "label"}
    body["analysis"] = an
    body["for_sb11"] = for_sb11(res)
    rest = json.dumps(AN6._plain(body), ensure_ascii=False, indent=1)
    text = first_line() + "\n" + rest[1:].lstrip("\n") + "\n"
    json.loads(text)
    return text


def write_outputs(res, out_dir, note, ivs=None):
    out_dir.mkdir(parents=True, exist_ok=True)
    an = analyze(res)
    if ivs is not None:
        an["intervals"] = ivs
    write_atomic(out_dir / RESULT_JSON, result_text(res, an))
    write_atomic(out_dir / SUMMARY_MD, summary_md(res, an, note))
    return an


def _pct(x):
    return "—" if x is None else "%.4f%%" % (100 * x)


def summary_md(res, an, note=None):
    cfg = res.get("config") or {}
    L = ["%s · SB10：GROW 阶段 1（配置 %s）" % (SD.SANDBOX_LABEL, cfg.get("name")), ""]
    if note:
        L += ["**%s**" % note, ""]
    L += ["# SB10 摘要：GROW 阶段 1（选中配置，种子 101 与 202）", "",
          "依据：metrix/sandbox/sb10/OWNER_MESSAGE.md（C 部分）；判定在 SB11（sb11_analysis.py）。只用 TRAIN 与 DEV，"
          "不生成、不读取任何 TEST。", "",
          "- 运行：%s；主机 %s；设备 %s；提交 %s" % (res.get("started_utc"), res.get("host"),
                                            (res.get("device") or {}).get("name"), res.get("code_commit")),
          "- 配置（SB9 选中）：%s，层 %s，lr %s；SB9 的结果 `%s`（sha256 `%s…`）" % (
              cfg.get("name"), cfg.get("layers"), cfg.get("lr"), (res.get("sb9") or {}).get("path"),
              ((res.get("sb9") or {}).get("sha256") or "")[:16]),
          "- GPU 时钟：%.0f 秒；结束原因：%s；退出码 %s" % (res.get("gpu_seconds") or 0.0, res.get("end_reason"),
                                                  res.get("exit_code")),
          "- TEST 守卫拒绝的路径：%s" % (res.get("test_guard_refused") or "无"), "",
          "## 每个种子的阶段 1", "",
          "| 模型 | 状态 | a₀ | 结果 | 转逐步 | s* | 停止步 | 终点 Acq1 / Acq2（检查） | 表文件（sha256 / 字节） | "
          "每步秒数（均值/最大） | GPU 秒 | 显存峰值 reserved |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in an["seeds"]:
        ec, ss, tf = r["end_check"] or {}, r["step_seconds"] or {}, r["tables_file"] or {}
        L.append("| %s | %s | %s | %s | %s | %s | %s | %s / %s | %s | %s / %s | %.0f | %s |" % (
            r["name"], r["status"], f4(r["a0"]), r["outcome"], r["switch_step"], r["s_star"], r["stop_step"],
            f4(ec.get("acq1")), f4(ec.get("acq2")),
            "—" if not tf else "`%s` `%s…` / %s" % (tf.get("path"), (tf.get("sha256") or "")[:16], tf.get("bytes")),
            f4(ss.get("mean")), f4(ss.get("max")), r["gpu_seconds"] or 0.0,
            "—" if r["memory_peak_reserved"] is None else "%.1f GB" % (r["memory_peak_reserved"] / 1e9)))
    for r in an["seeds"]:
        if r["status"] not in (None, "DONE"):
            L += ["", "- %s：%s" % (r["name"], r["end"])]
    L += ["", "## 表与触发率（A6）", "", "| 模型 | 层 | 被更新的行 | 非零行 | 非零行比例 | 触发次数 / 位置数（D1 DEV 文本） | 触发率 |",
          "|---|---|---|---|---|---|---|"]
    for r in an["seeds"]:
        tb, tg = r["tables"] or {}, r["trigger"] or {}
        for k, x in tb.items():
            p = (tg.get("per_layer") or {}).get(k) or {}
            L.append("| %s | %s | %s | %s | %s | %s / %s | %s |" % (r["name"], k, x["rows_updated"], x["nonzero_rows"],
                                                                 _pct(x["nonzero_fraction"]), p.get("hits"),
                                                                 tg.get("positions"), _pct(p.get("rate"))))
        if tg:
            a = tg["any_layer"]
            L.append("| %s | 任一层 | | | | %s / %s | %s |" % (r["name"], a["hits"], tg["positions"], _pct(a["rate"])))
    nref = res.get("n_reference") or {}
    ivs = an.get("intervals") or {}
    L += ["", "## 阶段 1 终点的全部尺子（相对 N；区间为与 N 之差的 95% 区间）", "",
          "N 的参照：%s。" % nref.get("source")]
    L += [""] + AN6.ruler_table([("GROW 阶段 1 %s" % r["name"], r["values"]) for r in an["seeds"]], nref,
                                {"GROW 阶段 1 %s" % k: v for k, v in ivs.items()})
    pv = an["stage1_preview"]
    L += ["", "阶段 1 终点对照门槛（只读；判定在 SB11）：" + "；".join(
        "%s 每种子 %s、均值 %s（%s）" % (k, [None if v is None else round(float(v), 4) for v in x["per_seed"]],
                                   None if x["mean"] is None else round(float(x["mean"]), 4), x["threshold"])
        for k, x in pv.items())]
    L += ["", "## 各类操作的 GPU 秒数", "", ", ".join("%s %.1f" % kv for kv in sorted(an["seconds_by_kind"].items()))]
    return "\n".join(L) + "\n"


def main(argv=None):
    SD.install_test_guard()
    argv = sys.argv[1:] if argv is None else argv
    print(SD.SANDBOX_LABEL)
    text = Path(argv[0]).read_text(encoding="utf-8")
    res = json.loads(text)
    stored = res.pop("analysis")
    stored_f = res.pop("for_sb11", None)
    got = analyze(res)
    if "intervals" in stored:
        got["intervals"] = intervals(res)
    same = AN6._plain(got) == AN6._plain(stored) and AN6._plain(for_sb11(res)) == stored_f
    line1 = text.split("\n", 1)[0] == first_line()
    print("first line: %s" % text.split("\n", 1)[0])
    print("analysis and for_sb11 recomputed from %s: %s" % (argv[0], "equal to the stored ones" if same else
                                                            "DIFFERENT"))
    same = same and line1
    print("RESULT: %s" % ("PASS" if same else "FAIL"))
    return 0 if same else 1


if __name__ == "__main__":
    sys.exit(main())
