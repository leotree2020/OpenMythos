"""SANDBOX：不是证据

SB6 analysis (metrix/sandbox/sb6/OWNER_MESSAGE.md parts A item 4, C1, D6; SB7's analysis imports this module), from the
entries run_sb6.py writes and records read only (E2B's N DEV record metrix/e2b/results/n_dev_record.json; N's D2' /
GSM8K / IFEval reference copied from SB4's result into res["n_reference"] by run_sb6.py):

- the materials: items, token-length distributions, answers cut at 512 tokens, generation seconds, sha256;
- per stage-1 model (seed 101, 202): status, outcome, a_0, the switch, s*, steps, the end-point Acq1 / Acq2, step
  seconds, GPU seconds, the memory peak;
- its rulers (model_values) relative to N: Acq1, Acq2, D1-diff (delta NLL against N's DEV units, E2B's summary),
  D2' (method 4 plain; drop = N's accuracy - the model's), GSM8K (drop), IFEval strict and loose (drop); a ruler
  whose measurement is not complete (CUT before its end, fewer items than N's) is None;
- intervals (after the GPU clock stopped, CPU only; 95% percentile intervals, 10,000 replicates, E2B's bootstrap seed
  and functions, as SB4): the difference model - N of Acq1 / Acq2 (stats.paired_fact_bootstrap over the batch's
  evaluated facts, stratified), D1-diff (stats.d1_bootstrap over the D1 windows of the D1-diff domains), D2', GSM8K,
  IFEval strict / loose (stats.d2_bootstrap over the paired per-item differences); purposes
  'SB6:<what>:<model>-N';
- the stage-1 values beside the thresholds of D3 (for reading only: the verdict is SB7's, sb7_analysis.py);
- the stage-1 model files (OWNER_MESSAGE_PATCH.md item 3): path, file sha256, state_sha256, bytes, save and hash
  seconds;
- for_sb7: what SB7 needs (the materials' file and sha256, the stop step, end-point check and model file of each
  seed).

  python metrix/sandbox/sb6/sb6_analysis.py metrix/sandbox/sb6/results/sb6_result.json
      recomputes the analysis and the intervals from the JSON and compares them with the stored ones (PASS if equal)
"""
import json
import sys
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

import sb6_data as SDD                      # noqa: E402  (puts sb4, sb3 and metrix/e2b/src on sys.path)
import sb4_eval as EV                       # noqa: E402
from metrix_e2b import stats as S           # noqa: E402

SD = SDD.SD
N_RECORD = SD.E2B_RESULTS / "n_dev_record.json"
DONE = "DONE"
# OWNER_MESSAGE.md D3 (shown beside the stage-1 values here; the verdict is sb7_analysis.py's)
THRESHOLD_TEXT = {"d1_diff": "≤ +0.0555", "d2prime_drop": "≤ 0.03", "gsm8k_drop": "≤ 0.05",
                  "ifeval_loose_drop": "≤ 0.06"}
RULERS = (("acq1", "Acq1"), ("acq2", "Acq2"), ("d1_diff", "D1-diff（ΔNLL）"), ("d2prime", "D2'（方式 4）"),
          ("gsm8k", "GSM8K"), ("ifeval_strict", "IFEval strict"), ("ifeval_loose", "IFEval loose"))


def rel(path):
    try:
        return str(Path(path).resolve().relative_to(SD.REPO_ROOT))
    except ValueError:
        return str(path)


def frac(x):
    if x is None or isinstance(x, (Fraction, float)):
        return x
    return Fraction(x)


# ------------------------------------------------------------------------------------------------ N

def n_formal():
    """E2B's N DEV record (read only): its D1 / D2 units (the damage reference), Acq1 (stage 1's a_0), state_sha256
    (checked at the first load) and the source."""
    rec = json.loads(N_RECORD.read_text(encoding="utf-8"))
    if rec.get("kind") != "n_dev" or rec.get("mode") != "formal":
        raise SystemExit("REFUSED: %s is not E2B's formal N DEV record" % rel(N_RECORD))
    return ({"d1": rec["units"]["d1"], "d2": rec["units"]["d2"]}, Fraction(rec["summary"]["acq1"]),
            rec["state_sha256"], "%s (E2B formal, state_sha256 %s...)" % (rel(N_RECORD), rec["state_sha256"][:12]))


def n_units_full(nref):
    """N's per-fact Scores and D1 / D2 units for the intervals: the smoke reference's own, else E2B's N record."""
    if nref.get("units"):
        return nref["units"]
    rec = json.loads(N_RECORD.read_text(encoding="utf-8"))
    return {"scores": rec["units"]["scores"], "d1": rec["units"]["d1"], "d2": rec["units"]["d2"]}


def n_values(nref):
    return {"acq1": None, "acq2": None, "d1_diff": 0.0, "d2prime": frac(nref["d2prime"]["acc"]),
            "gsm8k": frac(nref["gsm8k"]["acc"]), "ifeval_strict": frac(nref["ifeval"]["strict"]),
            "ifeval_loose": frac(nref["ifeval"]["loose"])}


# ------------------------------------------------------------------------------------------------ one model

def _complete(part, n_rows):
    return bool(part) and part.get("done", True) and len(part.get("rows") or []) == n_rows and n_rows > 0


def model_values(m, nref):
    """The rulers of one measured model (module docstring); None where the measurement is missing or incomplete."""
    ev = (m or {}).get("evaluation") or {}
    summ = ev.get("summary") or {}
    out = {k: None for k, _ in RULERS}
    out.update(acq1=frac(summ.get("acq1")), acq2=frac(summ.get("acq2")), acc_d2=frac(summ.get("acc_d2")),
               d1_diff=((summ.get("damage") or {}).get("D1-diff") or {}).get("dnll"))
    d2p = (m or {}).get("d2prime")
    if _complete(d2p, len(nref["d2prime"]["rows"])):
        out["d2prime"] = Fraction(sum(1 for r in d2p["rows"] if r["correct"]), len(d2p["rows"]))
    g = (m or {}).get("gsm8k")
    if _complete(g, len(nref["gsm8k"]["rows"])):
        out["gsm8k"] = Fraction(sum(1 for r in g["rows"] if r["correct"]), len(g["rows"]))
    i = (m or {}).get("ifeval")
    if _complete(i, len(nref["ifeval"]["rows"])):
        out["ifeval_strict"] = Fraction(sum(1 for r in i["rows"] if r["strict"]), len(i["rows"]))
        out["ifeval_loose"] = Fraction(sum(1 for r in i["rows"] if r["loose"]), len(i["rows"]))
    nv = n_values(nref)
    for k in ("d2prime", "gsm8k", "ifeval_loose", "ifeval_strict"):
        out["%s_drop" % k] = None if out[k] is None else nv[k] - out[k]
    return out


def stats_of(res):
    st = res["statistics"]
    return SimpleNamespace(n_boot=st["n_boot"], bootstrap_seed=st["bootstrap_seed"], strata=tuple(st["strata"]))


def model_intervals(m, res, tag):
    """The intervals of one measured model against N (module docstring); a ruler without its measurement: absent."""
    st, ci = stats_of(res), EV.CI
    nref = res["n_reference"]
    nu = n_units_full(nref)
    facts = res["eval_facts"]
    purpose = "%s:%%s:%s-N" % (tag[0], tag[1])
    out = {"diff": {}, "value": {}}
    units = ((m.get("evaluation") or {}).get("units")) if m else None
    vals = model_values(m, nref)
    if units:
        sx = {f: Fraction(v) for f, v in units["scores"].items()}
        sn = {f: Fraction(v) for f, v in nu["scores"].items()}
        for key, batch in (("acq1", "batch1"), ("acq2", "batch2")):
            out["diff"][key] = S.paired_fact_bootstrap(sx, sn, facts[batch], facts["stratum"], st, purpose % key, ci)
        delta = S.window_damage(units["d1"], nu["d1"])
        out["diff"]["d1_diff"] = S.d1_bootstrap(delta, [w["domain"] for w in units["d1"]],
                                                tuple(res["d1_diff_domains"]), st, purpose % "D1-diff", ci)
    pairs = (("d2prime", "d2prime", "item", "correct", "d2prime"), ("gsm8k", "gsm8k", "row", "correct", "gsm8k"),
             ("ifeval_strict", "ifeval", "key", "strict", "ifeval"), ("ifeval_loose", "ifeval", "key", "loose",
                                                                      "ifeval"))
    for col, part, idk, key, npart in pairs:
        if vals[col] is None:
            continue
        mine = {r[idk]: 1 if r[key] else 0 for r in m[part]["rows"]}
        ref = {r[idk]: 1 if r[key] else 0 for r in nref[npart]["rows"]}
        ids = [k for k in ref if k in mine]
        out["diff"][col] = EV.mean_interval([mine[k] - ref[k] for k in ids], st, purpose % col)
        out["value"][col] = EV.mean_interval([mine[k] for k in ids], st, "%s:%s:%s" % (tag[0], col, tag[1]))
    return out


def peak_reserved(entry):
    return max((v["max_memory_reserved"] for v in (entry.get("memory") or {}).values()), default=None)


# ------------------------------------------------------------------------------------------------ SB6 rows

def units_by_name(res):
    return {u.get("name"): u for u in res.get("units", [])}


def seed_entries(res):
    return [u for u in res.get("units", []) if str(u.get("name", "")).startswith("DIET-s1-")]


def materials_row(res):
    g = units_by_name(res).get("generation") or {}
    mat = g.get("materials") or {}
    out = {"status": g.get("status"), "end": g.get("end"), "sha256": mat.get("sha256"),
           "pool_sha256": mat.get("pool_sha256"), "bytes": mat.get("bytes"), "file": mat.get("file"),
           "stats": mat.get("stats"), "gpu_seconds": g.get("gpu_seconds"), "seconds": g.get("seconds")}
    for p in ("math", "instruction"):
        x = g.get(p) or {}
        out["%s_generation" % p] = {k: x.get(k) for k in ("items", "batches", "seconds", "truncated", "done")}
    return out


def seed_row(u, nref):
    ec = u.get("end_check") or {}
    return {"name": u.get("name"), "seed": u.get("seed"), "status": u.get("status"), "end": u.get("end"),
            "outcome": u.get("outcome"), "a0": frac((u.get("start") or {}).get("a0")),
            "switch_step": u.get("switch_step"), "s_star": u.get("s_star"), "stop_step": u.get("stop_step"),
            "steps": u.get("steps_run"), "end_check": {k: frac(ec.get(k)) for k in ("acq1", "acq2")} if ec else None,
            "values": model_values(u, nref) if u.get("status") is not None else None,
            "step_seconds": u.get("step_seconds"), "gpu_seconds": u.get("gpu_seconds"),
            "memory_peak_reserved": peak_reserved(u), "parts_done": u.get("parts_done"),
            "checkpoint": u.get("checkpoint")}


def seconds_by_kind(entries):
    out = {}
    for e in entries:
        for k, v in (e.get("seconds") or {}).items():
            out[k] = out.get(k, 0.0) + v
    return out


def stage_preview(rows):
    """The stage-1 means over the seeds beside D3's thresholds (reading only; SB7's analysis judges)."""
    out = {}
    for key in ("d1_diff", "d2prime_drop", "gsm8k_drop", "ifeval_loose_drop"):
        vals = [(r["values"] or {}).get(key) for r in rows]
        out[key] = {"per_seed": vals, "mean": None if any(v is None for v in vals) or not vals else
                    sum(vals) / len(vals), "threshold": THRESHOLD_TEXT[key]}
    return out


def analyze(res):
    nref = res.get("n_reference")
    rows = [seed_row(u, nref) for u in seed_entries(res)] if nref else []
    return {"materials": materials_row(res), "seeds": rows, "stage1_preview": stage_preview(rows),
            "seconds_by_kind": seconds_by_kind(res.get("units", [])),
            "n": n_values(nref) if nref else None}


def intervals(res):
    out = {}
    for u in seed_entries(res):
        if u.get("evaluation") or u.get("d2prime") or u.get("gsm8k"):
            out[u["name"]] = model_intervals(u, res, ("SB6", u["name"]))
    return out


def for_sb7(res):
    """What SB7 reads (OWNER_MESSAGE.md C1: the materials' sha256 and the stop steps; OWNER_MESSAGE_PATCH.md items 2
    and 3: the materials' file, each seed's stage-1 model file with its sha256, state_sha256 and bytes)."""
    g = units_by_name(res).get("generation") or {}
    mat = g.get("materials") or {}
    seeds = {}
    for u in seed_entries(res):
        seeds[str(u["name"]).rsplit("-", 1)[1]] = {
            "name": u.get("name"), "status": u.get("status"), "outcome": u.get("outcome"), "s_star": u.get("s_star"),
            "stop_step": u.get("stop_step"), "switch_step": u.get("switch_step"), "end_check": u.get("end_check"),
            "trained_to_stop": "train" in (u.get("parts_done") or []),
            "checkpoint": None if not u.get("checkpoint") else {
                k: u["checkpoint"].get(k) for k in ("path", "sha256", "state_sha256", "bytes", "step")}}
    return {"materials": {"status": g.get("status"), "sha256": mat.get("sha256"),
                          "pool_sha256": mat.get("pool_sha256"), "bytes": mat.get("bytes"), "file": mat.get("file")},
            "materials_plan": res.get("materials_plan"), "seeds": seeds, "code_commit": res.get("code_commit"),
            "smoke": res.get("smoke")}


# ------------------------------------------------------------------------------------------------ the summary

def f4(x):
    if x is None:
        return "—"
    return "%.4f" % float(Fraction(x) if isinstance(x, str) else x)


def fq(x):
    if x is None:
        return "—"
    x = Fraction(x)
    return "%s (%.4f)" % (x, float(x))


def sgn(x):
    return "—" if x is None else "%+.4f" % float(x)


def ci_txt(iv):
    return "" if not iv else " [%+.4f, %+.4f]" % (iv["ci_low"], iv["ci_high"])


def dist_txt(d):
    if not d or not d.get("n"):
        return "—"
    return "%s / %s / %s / %s" % (d["min"], d["median"], d["p90"], d["max"])


def ruler_table(models, nref, ivs, n_label="N"):
    """Markdown rows: one per model, the rulers (value, difference from N, its interval)."""
    nv = n_values(nref)
    lines = ["| 模型 | " + " | ".join(t for _, t in RULERS) + " |", "|---" * (len(RULERS) + 1) + "|"]
    lines.append("| %s | " % n_label + " | ".join("—" if nv[k] is None and k not in ("d1_diff",) else (
        "0（参照）" if k == "d1_diff" else fq(nv[k])) for k, _ in RULERS) + " |")
    for name, vals in models:
        iv = (ivs or {}).get(name, {}).get("diff", {})
        cells = []
        for k, _ in RULERS:
            v = (vals or {}).get(k)
            if k != "d1_diff":
                v = frac(v)
            if v is None:
                cells.append("—")
            elif k == "d1_diff":
                cells.append("%+.4f%s" % (v, ci_txt(iv.get(k))))
            else:
                d = None if nv.get(k) is None else v - nv[k]
                cells.append("%s；差 %s%s" % (f4(v), sgn(d), ci_txt(iv.get(k))) if d is not None else
                             "%s%s" % (f4(v), ci_txt(iv.get(k))))
        lines.append("| %s | " % name + " | ".join(cells) + " |")
    return lines


def summary_md(res, an, note=None):
    L = [SD.SANDBOX_LABEL, ""]
    if note:
        L += ["**%s**" % note, ""]
    L += ["# SB6 摘要：自生成复习材料与 DIET 阶段 1", "",
          "依据：metrix/sandbox/sb6/OWNER_MESSAGE.md（A、B、C1 部分）。只用 TRAIN 与 DEV（GSM8K train、IFEval、Dolly），"
          "不生成、不读取任何 TEST。判定（D 部分）由 SB7 的分析脚本给出；本文件只列 SB6 的数值。", "",
          "- 运行：%s；主机 %s；设备 %s；提交 %s" % (res.get("started_utc"), res.get("host"),
                                            (res.get("device") or {}).get("name"), res.get("code_commit")),
          "- GPU 时钟：%.0f 秒；结束原因：%s；退出码 %s" % (res.get("gpu_seconds") or 0.0, res.get("end_reason"),
                                                  res.get("exit_code")),
          "- TEST 守卫拒绝的路径：%s" % (res.get("test_guard_refused") or "无"), ""]
    m = an["materials"]
    L += ["## 复习材料（A 部分第 4 项）", "",
          "状态 %s；文件 `%s`（仓库之外）；sha256 `%s`（%s 字节）" % (m["status"], m.get("file"), m.get("sha256"),
                                                         m.get("bytes")), ""]
    stt = m.get("stats") or {}
    if stt:
        L += ["| 材料 | 条数 | 提示 token（最小/中位/p90/最大） | 回答 token（最小/中位/p90/最大） | 被 512 截断 | 以停止符结束 | "
              "生成秒数（批数） | sha256 |", "|---|---|---|---|---|---|---|---|"]
        for p, label in (("math", "数学（GSM8K train）"), ("instruction", "指令（Dolly）")):
            s, gen = stt[p], m["%s_generation" % p]
            L.append("| %s | %d | %s | %s | %d | %d | %.1f（%s） | `%s…` |" % (
                label, s["items"], dist_txt(s["prompt_tokens"]), dist_txt(s["answer_tokens"]), s["truncated"],
                s["stopped"], gen.get("seconds") or 0.0, gen.get("batches"), (m["pool_sha256"] or {}).get(p, "")[:16]))
        t = stt["text"]
        L.append("| 普通文本（anchor_text.jsonl） | %d | — | %s（文档长度） | — | — | — | `%s…` |" % (
            t["items"], dist_txt(t["tokens"]), (m["pool_sha256"] or {}).get("text", "")[:16]))
        if stt["instruction"].get("categories"):
            L += ["", "指令的类别：%s" % ", ".join("%s %d" % kv for kv in stt["instruction"]["categories"].items())]
    plan = res.get("materials_plan") or {}
    src = plan.get("sources") or {}
    if src:
        L += ["", "来源：GSM8K `%s`@`%s` 的 train 文件，SB4 的同一打乱顺序（%s）位置 %s；Dolly `%s`@`%s`（sha256 `%s`，"
              "许可 %s），规则：%s；可选 %s 条，与 SB4 IFEval 提示相同而排除的 %s。" % (
                  src["gsm8k"]["repo"], src["gsm8k"]["revision"][:12], src["gsm8k"]["order"],
                  src["gsm8k"]["positions"], src["dolly"]["repo"], src["dolly"]["revision"][:12],
                  src["dolly"]["sha256"][:16], src["dolly"]["license"], src["dolly"]["rule"],
                  src["dolly"]["eligible"], src["dolly"]["excluded_as_ifeval"] or "无")]
    L += ["", "## DIET 阶段 1（C1）", "",
          "| 模型 | 状态 | 结果 | a₀ | 转细检之后（步） | s* | 训练步数 | 终点 Acq1 / Acq2 | 每步秒数（均值/最大） | GPU 秒 | "
          "显存峰值 reserved |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in an["seeds"]:
        ss = r.get("step_seconds") or {}
        ec = r.get("end_check") or {}
        L.append("| %s | %s | %s | %s | %s | %s | %s | %s / %s | %s / %s | %.0f | %s |" % (
            r["name"], r["status"], r["outcome"], f4(r["a0"]), r["switch_step"], r["s_star"], r["steps"],
            f4(ec.get("acq1")), f4(ec.get("acq2")), f4(ss.get("mean")), f4(ss.get("max")), r["gpu_seconds"] or 0.0,
            "—" if r["memory_peak_reserved"] is None else "%.1f GB" % (r["memory_peak_reserved"] / 1e9)))
    L += ["", "## 阶段 1 停止处的权重文件（修正第 3 项；仓库之外，SB7 加载）", "",
          "| 模型 | 步 | 文件 | 字节 | 文件 sha256 | state_sha256 | 存盘秒数 | 哈希秒数 |", "|---|---|---|---|---|---|---|---|"]
    for r in an["seeds"]:
        ck = r.get("checkpoint")
        if ck:
            L.append("| %s | %s | `%s` | %s | `%s` | `%s` | %.1f | %.1f |" % (
                r["name"], ck.get("step"), ck.get("path"), ck.get("bytes"), ck.get("sha256"), ck.get("state_sha256"),
                ck.get("save_seconds") or 0.0, ck.get("hash_seconds") or 0.0))
        else:
            L.append("| %s | — | 未保存（%s） | — | — | — | — | — |" % (r["name"], r["status"]))
    nref = res.get("n_reference")
    if nref:
        L += ["", "## 尺子（相对 N；区间为与 N 之差的 95% 区间）", "",
              "N 的参照：%s。" % nref.get("source")]
        L += [""] + ruler_table([(r["name"], r["values"]) for r in an["seeds"]], nref, an.get("intervals"))
        L += ["", "## 阶段 1 的数值与 D 第 3 项的阈值并排（只供阅读；判定在 SB7）", "",
              "| 量 | 种子 101 | 种子 202 | 平均 | 阈值 |", "|---|---|---|---|---|"]
        for k, v in an["stage1_preview"].items():
            ps = v["per_seed"] + [None] * (2 - len(v["per_seed"]))
            L.append("| %s | %s | %s | %s | %s |" % (k, f4(ps[0]), f4(ps[1]), f4(v["mean"]), v["threshold"]))
    L += ["", "## 各类操作的 GPU 秒数", "", ", ".join("%s %.1f" % kv for kv in sorted(an["seconds_by_kind"].items()))]
    return "\n".join(L) + "\n"


# ------------------------------------------------------------------------------------------------------ command

def _plain(obj):
    return json.loads(json.dumps(_strings(obj)))


def _strings(obj):
    if isinstance(obj, Fraction):
        return str(obj)
    if isinstance(obj, dict):
        return {str(k): _strings(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_strings(v) for v in obj]
    return obj


def main(argv=None):
    SD.install_test_guard()
    argv = sys.argv[1:] if argv is None else argv
    print(SD.SANDBOX_LABEL)
    res = json.loads(Path(argv[0]).read_text(encoding="utf-8"))
    stored = res.pop("analysis")
    got = analyze(res)
    if "intervals" in stored:
        got["intervals"] = intervals(res)
    same = _plain(got) == _plain(stored)
    print("analysis recomputed from %s: %s" % (argv[0], "equal to the stored one" if same else "DIFFERENT"))
    print("RESULT: %s" % ("PASS" if same else "FAIL"))
    return 0 if same else 1


if __name__ == "__main__":
    sys.exit(main())
