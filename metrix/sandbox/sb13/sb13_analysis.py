"""SANDBOX：不是证据

SB13 analysis (metrix/sandbox/sb13/OWNER_MESSAGE.md part C; the verdict is SB14's, sb14_analysis.py), from the
entries run_sb13.py writes: per seed (101, 202) the GROW2 stage 1 of SB12's selected configuration from zero tables
(E2B's check and stop rule, at most 240 steps), its end point (REACHED: s*; COARSE_JUMP: that coarse step; NEVER:
step 240), the file of the tables and the dictionary saved outside the repository (path, file sha256, tables_sha256,
dictionary_sha256, keys, bytes), the A3 records, the rulers of the model at the stop (sb6_analysis.model_values:
Acq1, Acq2, D1-diff, the drops of D2', GSM8K, IFEval against SB4's N), their intervals (after the GPU clock stopped),
N's state_sha256 after the training; and for_sb14, what SB14 reads.

  python metrix/sandbox/sb13/sb13_analysis.py metrix/sandbox/sb13/results/sb13_result.json
      recomputes the analysis and the intervals from the JSON and compares them with the stored ones (PASS if equal)
"""
import json
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
for _p in (_HERE, _HERE.parent / "sb12"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import sb12_analysis as AN12                # noqa: E402  (puts sb9, sb6, sb4, sb3 and metrix/e2b/src on sys.path)

AN6, SD = AN12.AN6, AN12.SD
RESULT_JSON, SUMMARY_MD = "sb13_result.json", "sb13_summary.md"
SEEDS = (101, 202)
PREFIX = "GROW2-s1-"
f4 = AN6.f4
TABLE_KEYS = ("path", "sha256", "tables_sha256", "dictionary_sha256", "keys", "bytes", "step", "layers")


def seed_entries(res):
    return [u for u in res.get("units", []) if str(u.get("name", "")).startswith(PREFIX)]


def seed_row(u, nref):
    ec = u.get("end_check") or {}
    st = u.get("stats") or {}
    return {"name": u.get("name"), "seed": u.get("seed"), "status": u.get("status"), "end": u.get("end"),
            "outcome": u.get("outcome"), "a0": AN6.frac((u.get("start") or {}).get("a0")),
            "switch_step": u.get("switch_step"), "s_star": u.get("s_star"), "stop_step": u.get("stop_step"),
            "steps": u.get("steps_run"),
            "end_check": {k: AN6.frac(ec.get(k)) for k in ("acq1", "acq2")} if ec else None,
            "values": AN6.model_values(u, nref) if u.get("status") is not None else None,
            "a3": AN12.a3_row(st), "tables": st.get("tables"), "tables_file": u.get("tables_file"),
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
            out[u["name"]] = AN6.model_intervals(u, res, ("SB13", u["name"]))
    return out


def for_sb14(res):
    """What SB14 reads (OWNER_MESSAGE.md D): the configuration; the dictionaries' sha256; per seed the stop step, the
    end-point check (Acq1, Acq2, every scored fact's Score) and the file of the tables and the dictionary."""
    seeds = {}
    for u in seed_entries(res):
        tf = u.get("tables_file")
        seeds[str(u["name"]).rsplit("-", 1)[1]] = {
            "name": u.get("name"), "status": u.get("status"), "outcome": u.get("outcome"), "s_star": u.get("s_star"),
            "stop_step": u.get("stop_step"), "switch_step": u.get("switch_step"), "end_check": u.get("end_check"),
            "trained_to_stop": "train" in (u.get("parts_done") or []),
            "tables_file": None if not tf else {k: tf.get(k) for k in TABLE_KEYS}}
    return {"config": res.get("config"), "seeds": seeds, "code_commit": res.get("code_commit"),
            "smoke": res.get("smoke"),
            "dictionary_sha256": {k: ((res.get("dictionary") or {}).get(k) or {}).get("dictionary_sha256")
                                  for k in ("stage1", "stage2")},
            "sb12": {k: (res.get("sb12") or {}).get(k) for k in ("path", "sha256", "code_commit", "selection")}}


# ------------------------------------------------------------------------------------------------ outputs

write_atomic = AN12.write_atomic


def first_line():
    return '{"label": "%s",' % SD.SANDBOX_LABEL


def result_text(res, an):
    """The result JSON; its first line is first_line() (the label first, as SB12's and SB14's)."""
    body = {k: v for k, v in res.items() if k != "label"}
    body["analysis"] = an
    body["for_sb14"] = for_sb14(res)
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


def a3_table(rows):
    """A3 after a training, one row per model: (label, a3_row, per-layer tables or None)."""
    L = ["| 模型 | 注入层数 | 字典行数 | 被更新的行（各层最小 – 最大） | 非零行（各层最小 – 最大） | 行的平均 L2 / 同层输入残差流平均 L2"
         "（非零行；各层最小 – 最大） | 同上（全部行） | 触发率 D1 DEV 文本 | GSM8K 提示 | IFEval 提示 |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for label, a3 in rows:
        a3 = a3 or {}
        tg = a3.get("trigger") or {}
        L.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            label, a3.get("layers", "—"), a3.get("rows", "—"), AN12._rng(a3.get("rows_updated")),
            AN12._rng(a3.get("nonzero_rows")), AN12._rng(a3.get("ratio_nonzero_rows"), "%.4f"),
            AN12._rng(a3.get("ratio_all_rows"), "%.4f"),
            *[AN12._pct((tg.get(k) or {}).get("rate")) for k in ("d1_dev", "gsm8k_prompts", "ifeval_prompts")]))
    return L


def rule_text(res):
    """The stage-1 check rule of the result (run_sb13.py: stage1_rule; every unit's own record compared)."""
    r = res.get("stage1_rule")
    if not r:
        return "结果文件中没有记录"
    keys = ("coarse", "fine", "threshold", "stop_level")
    same = all({k: u["rule"].get(k) for k in keys} == {k: r.get(k) for k in keys}
               for u in res.get("units") or [] if u.get("rule"))
    return ("粗检每 %s 步；Acq1 ≥ %s 之后每 %s 步检查一次（检查间隔 %s，只对批 1 打分；检查步之间不停止）；第一次 Acq1 ≥ %s "
            "即停；上限 240 步%s" % (r["coarse"], f4((r["threshold"] or {}).get("1", (r["threshold"] or {}).get(1))),
                               r["fine"], r["fine"], f4(r["stop_level"]), "" if same else "（有单元记录的规则与此不同）"))


def summary_md(res, an, note=None):
    cfg = res.get("config") or {}
    L = ["%s · SB13：GROW2 阶段 1（配置 %s）" % (SD.SANDBOX_LABEL, cfg.get("name")), ""]
    if note:
        L += ["**%s**" % note, ""]
    L += ["# SB13 摘要：GROW2 阶段 1（选中配置，种子 101 与 202）", "",
          "依据：metrix/sandbox/sb13/OWNER_MESSAGE.md（C 部分）；判定在 SB14（sb14_analysis.py）。只用 TRAIN 与 DEV，"
          "不生成、不读取任何 TEST。", "",
          "- 运行：%s；主机 %s；设备 %s；提交 %s" % (res.get("started_utc"), res.get("host"),
                                            (res.get("device") or {}).get("name"), res.get("code_commit")),
          "- 配置（SB12 选中）：%s，层 %s，lr %s；SB12 的结果 `%s`（sha256 `%s…`）" % (
              cfg.get("name"), AN12._layers(cfg.get("layers")), cfg.get("lr"), (res.get("sb12") or {}).get("path"),
              ((res.get("sb12") or {}).get("sha256") or "")[:16]),
          "- GPU 时钟：%.0f 秒；结束原因：%s；退出码 %s" % (res.get("gpu_seconds") or 0.0, res.get("end_reason"),
                                                  res.get("exit_code")),
          "- TEST 守卫拒绝的路径：%s" % (res.get("test_guard_refused") or "无"),
          "- 检查规则（OWNER_MESSAGE_PATCH.md 第 1 项）：%s" % rule_text(res), "",
          "## 每个种子的阶段 1", "",
          "| 模型 | 状态 | a₀ | 结果 | 转细检（之后每 3 步检查） | s* | 停止步 | 终点 Acq1 / Acq2（检查） | 表与字典的文件（sha256 / 字节 / 键数） | "
          "每步秒数（均值/最大） | GPU 秒 | 显存峰值 reserved |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in an["seeds"]:
        ec, ss, tf = r["end_check"] or {}, r["step_seconds"] or {}, r["tables_file"] or {}
        L.append("| %s | %s | %s | %s | %s | %s | %s | %s / %s | %s | %s / %s | %.0f | %s |" % (
            r["name"], r["status"], f4(r["a0"]), r["outcome"], r["switch_step"], r["s_star"], r["stop_step"],
            f4(ec.get("acq1")), f4(ec.get("acq2")),
            "—" if not tf else "`%s` `%s…` / %s / %s" % (tf.get("path"), (tf.get("sha256") or "")[:16],
                                                        tf.get("bytes"), tf.get("keys")),
            f4(ss.get("mean")), f4(ss.get("max")), r["gpu_seconds"] or 0.0,
            "—" if r["memory_peak_reserved"] is None else "%.1f GB" % (r["memory_peak_reserved"] / 1e9)))
    for r in an["seeds"]:
        if r["status"] not in (None, "DONE"):
            L += ["", "- %s：%s" % (r["name"], r["end"])]
    L += ["", "## 字典（A3 中不依赖模型的记录）", ""] + AN12.dictionary_lines(res.get("dictionary"), res.get("trigger"))
    L += ["", "## 训练后的表（A3）", ""] + a3_table([(r["name"], r["a3"]) for r in an["seeds"]])
    L += ["", "各层的行范数与残差流范数（每层一行）见 sb13_result.json 的 units[].stats.tables。"]
    nref = res.get("n_reference") or {}
    ivs = an.get("intervals") or {}
    L += ["", "## 阶段 1 终点的全部尺子（相对 N；区间为与 N 之差的 95% 区间）", "",
          "N 的参照：%s。" % nref.get("source")]
    L += [""] + AN6.ruler_table([("GROW2 阶段 1 %s" % r["name"], r["values"]) for r in an["seeds"]], nref,
                                {"GROW2 阶段 1 %s" % k: v for k, v in ivs.items()})
    pv = an["stage1_preview"]
    L += ["", "阶段 1 终点对照门槛（只读；判定在 SB14）：" + "；".join(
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
    stored_f = res.pop("for_sb14", None)
    got = analyze(res)
    if "intervals" in stored:
        got["intervals"] = intervals(res)
    same = AN6._plain(got) == AN6._plain(stored) and AN6._plain(for_sb14(res)) == stored_f
    line1 = text.split("\n", 1)[0] == first_line()
    print("first line: %s" % text.split("\n", 1)[0])
    print("analysis and for_sb14 recomputed from %s: %s" % (argv[0], "equal to the stored ones" if same else
                                                            "DIFFERENT"))
    same = same and line1
    print("RESULT: %s" % ("PASS" if same else "FAIL"))
    return 0 if same else 1


if __name__ == "__main__":
    sys.exit(main())
